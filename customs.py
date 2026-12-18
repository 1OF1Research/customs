#!/usr/bin/env python3
# customs: https://github.com/HedayatFarahi/customs
# Copyright 2026 Hedayat Farahi and contributors
# SPDX-License-Identifier: Apache-2.0
"""Customs: catch "search smuggling" in AI research agents.

Search smuggling (Dan Shapiro, 2026): the agent guesses the answer first, then
puts the guess into its search queries ("average price around $400"), so it
mostly finds pages that confirm the guess.

Before a web search goes out, Customs checks the query for a guessed answer:
an amount (price, percentage, magnitude), a name (brand, product) or loaded
wording ("overpriced", "why is X so expensive") that neither the user nor any
source the agent has read so far supplied. Such a term can only have come
from the model itself.

Use it from any agent: `customs.py check QUERY -c CONTEXT` (exit 1 = held,
--json for machines) or `from customs import check`. In Claude Code it runs
as a hook on every search.

One Python file (plus an optional word list), standard library only, no
network calls, no model calls. Usage:

    customs.py demo                   # see it work on five everyday searches
    customs.py check QUERY [-c TEXT] [--json] [-v]  # check one query (exit 1 = held)
    customs.py hook                   # run as a Claude Code hook (reads stdin)
    customs.py report [--days N|--all] [--ascii]  # shareable summary
    customs.py report --last | SESSION [--md] | --sessions # every search in a session
    customs.py report --share [--model NAME]        # opt-in: post your % to the community board
    customs.py mode [off|observe|warn|block|rewrite] [--strict|--no-strict]
                      [--act-on=amount,loaded,name,loaded-weak,hypothesis,number]
    customs.py install [--project DIR] / uninstall [--project DIR]
"""

import json
import os
import re
import sys
import tempfile
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

__version__ = "0.3.0"

MODES = ("off", "observe", "warn", "block", "rewrite")
DEFAULT_MODE = "warn"

# Tools whose input Customs checks. Built-ins plus common search MCP servers.
HOOK_MATCHER = (
    "^(WebSearch|WebFetch|mcp__.*([Ss]earch|[Rr]esearch|[Ff]etch|[Pp]erplexity|"
    "[Tt]avily|[Ee]xa|[Bb]rave|[Ss]erp|[Kk]agi|[Gg]oogle|[Bb]ing).*)$"
)
QUERY_KEYS = ("query", "q", "search_query", "searchQuery", "search", "queries",
              "question", "keywords", "objective")
URL_QUERY_PARAMS = ("q", "query", "search", "search_query", "p", "k", "text", "wd")


# --------------------------------------------------------------------------
# Number detection
# --------------------------------------------------------------------------

CURRENCY_SYMBOLS = "$€£¥₹"
NUM_RE = re.compile(
    r"(?P<cur>[$€£¥₹]|\b(?:usd|us\$|eur|gbp|inr|cad|aud|chf)\s?)?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)"
    r"(?:\s?(?P<mag>thousand|million|billion|trillion|bn|mn|mm|k|m|b)(?![a-z]))?"
    r"(?:\s?(?P<pct>%|percent(?:age)?(?![a-z])|pct(?![a-z])|bps(?![a-z])|basis\s+points))?"
    r"(?:\s?(?P<curw>usd|eur|gbp|dollars?|euros?|pounds?|bucks|cents?)(?![a-z]))?",
    re.I,
)
MAGNITUDE = {"thousand": 1e3, "k": 1e3, "million": 1e6, "mn": 1e6, "mm": 1e6, "m": 1e6,
             "billion": 1e9, "bn": 1e9, "b": 1e9, "trillion": 1e12}
APPROX_BEFORE = re.compile(
    r"(?:\b(?:around|about|approx(?:\.|imately)?|roughly|circa|ca\.|nearly|almost|under|over|"
    r"below|above|less\s+than|more\s+than|fewer\s+than|greater\s+than|higher\s+than|"
    r"lower\s+than|at\s+least|at\s+most|up\s+to|upwards\s+of|cheaper\s+than|"
    r"more\s+expensive\s+than|no\s+more\s+than|est\.?|estimated|expected|predicted|likely)|"
    r"[~≈<>]=?)\s*$",
    re.I,
)
# A subset of APPROX_BEFORE that turns a year-like number into an amount ("under 2000").
COMPARATOR_BEFORE = re.compile(
    r"(?:\b(?:under|over|below|above|less\s+than|more\s+than|cheaper\s+than|"
    r"more\s+expensive\s+than|at\s+least|at\s+most|up\s+to|no\s+more\s+than)|[<>]=?)\s*$",
    re.I,
)
RANGE_BEFORE = re.compile(r"(?:\d\s*[%kKmMbB]?\s*(?:-|–|—|to)|\bbetween\s+\S+\s+and)\s*$")
RANGE_AFTER = re.compile(r"^\s*(?:-|–|—|to)\s*[$€£¥₹]?\d")
BETWEEN_BEFORE = re.compile(r"\bbetween\s*[$€£¥₹]?$", re.I)
BETWEEN_AFTER = re.compile(r"^\s*and\s*[$€£¥₹]?\d", re.I)
RANGE_JOINER = re.compile(r"^\s*(?:-|–|—|to|and)\s*$", re.I)
COUNT_BEFORE = re.compile(r"\b(?:top|best|first|last|leading|biggest|largest|worst)[\s-]*$", re.I)
COUNT_AFTER = re.compile(
    r"^\s*(?:best|top|ways|tips|things|reasons|examples|alternatives|options|steps|ideas|"
    r"picks|questions|mistakes|tools|of\s+the)\b", re.I)
MONTHS = (r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|"
          r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?")
MONTH_BEFORE = re.compile(r"\b(?:%s)\.?\s*$" % MONTHS, re.I)
MONTH_AFTER = re.compile(r"^(?:st|nd|rd|th)?\s*(?:of\s+)?(?:%s)\b" % MONTHS, re.I)
EVIDENCE_NUM_RE = re.compile(
    r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"
    r"(?:\s?(thousand|million|billion|trillion|bn|mn|k|m|b)(?![a-z]))?", re.I)


def _to_float(num):
    return float(num.replace(",", ""))


CODE_RE = re.compile(r"(?<![\w.$€£¥₹])\d+(?:-\d+)+(?![\w%])")


def _code_spans(text):
    """Spans of hyphenated codes ("21-1013", "555-0100") that are not ranges."""
    spans = []
    for m in CODE_RE.finditer(text):
        parts = m.group().split("-")
        a, b = int(parts[0]), int(parts[-1])
        plausible_range = len(parts) == 2 and 0 < a < b <= 10 * a and \
            abs(len(parts[0]) - len(parts[1])) <= 1
        if not plausible_range:
            spans.append(m.span())
    return spans


def find_numbers(text):
    """Return every number in a query with its kind and severity.

    kind: "amount" (price, percentage, magnitude, range or approximation) is a
    strong sign of a guessed answer; "number" is a bare number. Years, dates,
    list sizes ("top 10") and identifiers ("gpt-4o", "ps5", "1080p") are
    skipped entirely.
    """
    found = []
    codes = _code_spans(text)
    for m in NUM_RE.finditer(text):
        start, end = m.start(), m.end()
        if any(s <= m.start("num") < e for s, e in codes):
            continue  # an ID or code, not an amount
        num = m.group("num")
        cur = (m.group("cur") or "").strip()
        mag = (m.group("mag") or "").lower()
        pct = m.group("pct") or ""
        curw = m.group("curw") or ""
        before, after = text[:start], text[end:]
        num_start = m.start("num")

        # Identifiers: digits glued to letters or part of versions/times.
        prev = text[num_start - 1] if num_start > 0 else ""
        prev2 = text[num_start - 2] if num_start > 1 else ""
        nxt = after[:1]
        if not cur:
            if prev.isalnum() or prev == "_":
                continue
            if prev in "-./:" and (prev2.isalpha() or (prev in ".:" and prev2.isdigit())):
                continue
        if nxt and (nxt.isalnum() or nxt == "_"):
            continue
        if nxt in ".:" and after[1:2].isdigit():
            continue

        has_unit = bool(cur or curw or pct or mag)
        value = _to_float(num)
        if not has_unit and "," not in num and "." not in num and 1900 <= value <= 2100:
            if not COMPARATOR_BEFORE.search(before):
                continue  # a year
        if not has_unit and (MONTH_BEFORE.search(before) or MONTH_AFTER.search(after)):
            continue  # a date
        if not has_unit and (COUNT_BEFORE.search(before) or COUNT_AFTER.search(after)):
            continue  # a list size

        mult = MAGNITUDE.get(mag, 1.0)
        # Single-letter magnitudes ("5m") are only trusted next to a currency.
        strong_mag = mag in ("thousand", "million", "billion", "trillion", "bn", "mn") or \
            (mag and (cur or curw))
        approx = bool(APPROX_BEFORE.search(before))
        ranged = bool(RANGE_BEFORE.search(before) or RANGE_AFTER.search(after) or
                      (BETWEEN_BEFORE.search(before) and BETWEEN_AFTER.search(after)))
        is_amount = bool(cur or curw or pct or strong_mag or approx or ranged)

        span_start = start
        a = APPROX_BEFORE.search(before)
        if a and is_amount:
            span_start = a.start()
        decimals = len(num.split(".")[1]) if "." in num else 0
        found.append({
            "text": text[start:end].strip(),
            "span": (span_start, end),
            "value": value * mult,
            "mantissa": value,
            "mult": mult,
            "decimals": decimals,
            "kind": "amount" if is_amount else "number",
            "pct": bool(pct),
            "money": bool(cur or curw),
            "approx": approx,
        })
    return found


def evidence_numbers(text):
    """All numeric values that appear in a piece of evidence text."""
    out = set()
    for m in EVIDENCE_NUM_RE.finditer(text):
        try:
            v = _to_float(m.group(1))
        except ValueError:
            continue
        out.add(round(v, 6))
        mag = (m.group(2) or "").lower()
        if mag:
            out.add(round(v * MAGNITUDE.get(mag, 1.0), 6))
    return out


def is_grounded(n, evidence):
    """True if a query number matches a number the user or a source supplied.

    A query "$1.2M" matches evidence "1,234,567": evidence is rounded to the
    precision the query used.
    """
    if round(n["value"], 6) in evidence or round(n["mantissa"], 6) in evidence:
        return True
    # "top 5%" restates "95th percentile"; "bottom 10%" restates "10th".
    if n.get("pct") and 0 < n["mantissa"] < 100 and round(100 - n["mantissa"], 6) in evidence:
        return True
    if n["mult"] != 1.0 or n["decimals"]:
        for ev in evidence:
            if round(ev / n["mult"], n["decimals"]) == n["mantissa"]:
                return True
    return False


# --------------------------------------------------------------------------
# Words: guessed names and loaded framing
# --------------------------------------------------------------------------

WORD_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:[-.'&+][A-Za-z0-9]+)*\+*")

# Function words and words that describe *what kind of data* is wanted. These
# never carry a guessed answer.
STOPWORDS = set("""
a an the and or but nor of in on at to for from by with without into onto over under about
as is are was were be been being do does did done has have had having can could will would
shall should may might must not no yes it its this that these those there their them they
he she his her we our you your i me my what which who whom whose when where why how than
then so such too very just also only both each either neither any all some more most less
least much many few vs versus via per etc eg ie e g i e
""".split())

SEARCH_VOCAB = set("""
price prices pricing cost costs fee fees rate rates rent rents salary salaries wage wages pay
average median mean typical percentile percentiles quartile distribution range ranges data
dataset statistics statistic stats survey surveys report reports study studies research
analysis estimate estimates benchmark benchmarks index trend trends forecast forecasts market
size share growth revenue valuation comparison compare review reviews rating ratings
alternative alternatives option options list guide overview official documentation docs
tutorial example examples pdf csv api apis saas crm erp llm llms ai ml seo b2b b2c smb sme
roi kpi faq ceo cto cfo hr ui ux sql nosql gpu gpus cpu cpus ram ssd tv ev evs suv mba phd
ipo vc msrp yoy cagr tam arr mrr ltv cac nps oss gdp cpi usd eur gbp inflation adjusted
nominal real hourly monthly annual annually yearly weekly daily latest current recent
today historical history dataset datasets methodology meta systematic peer reviewed
percent percentage reddit wikipedia online app apps software tool tools vendor vendors
provider providers company companies brand brands product products model models
""".split())

# Places where data is found, not answers. Searching *where* to look is fine.
SOURCES = set("""
reddit wikipedia quora youtube twitter linkedin facebook github stackoverflow stackexchange
hackernews hn medium substack gartner forrester idc statista mckinsey bcg bain deloitte pwc
kpmg accenture cbinsights crunchbase pitchbook g2 capterra trustpilot glassdoor indeed
payscale levels.fyi levelsfyi bls census oecd eurostat imf worldbank fred sec edgar pubmed
arxiv ssrn nber nih cdc who fda medicare medicaid cms google scholar bing duckduckgo kbb
edmunds zillow redfin zumper rentcafe apartments.com craigslist ebay nerdwallet investopedia
bloomberg reuters wsj ft nytimes techcrunch forbes cnbc verge wired hbr economist guardian
bbc npr axios statcan ons abs destatis insee cochrane jstor semantic scholar
""".split())

PLACES = set("""
usa us america american uk britain british england london europe european eu germany german
france french spain spanish italy italian canada canadian mexico brazil india indian china
chinese japan japanese korea korean australia australian singapore netherlands dutch sweden
switzerland swiss ireland israel uae dubai africa asia latam emea apac nyc sf la dc
alabama alaska arizona arkansas california colorado connecticut delaware florida georgia
hawaii idaho illinois indiana iowa kansas kentucky louisiana maine maryland massachusetts
michigan minnesota mississippi missouri montana nebraska nevada hampshire jersey mexico
york carolina dakota ohio oklahoma oregon pennsylvania rhode tennessee texas utah vermont
virginia washington wisconsin wyoming seattle portland austin dallas houston chicago boston
atlanta miami denver phoenix philadelphia detroit minneapolis nashville francisco angeles
diego jose sacramento vegas toronto vancouver montreal berlin munich paris madrid barcelona
rome milan amsterdam stockholm zurich dublin tokyo osaka seoul shanghai beijing shenzhen
bangalore mumbai delhi sydney melbourne
""".split())

# Loaded words assume an answer. Strong ones are acted on; weak ones are logged.
# The value is the neutral word used by rewrite mode ("" removes the word).
LOADED_STRONG = {
    "overpriced": "price", "underpriced": "price", "ripoff": "price", "rip-off": "price",
    "overvalued": "valuation", "undervalued": "valuation",
    "overrated": "reviews", "underrated": "reviews", "overhyped": "reviews",
    "scam": "reviews", "scams": "reviews", "fraud": "reviews", "fraudulent": "reviews",
    "sucks": "reviews", "terrible": "reviews", "awful": "reviews", "useless": "reviews",
    "worthless": "reviews", "disaster": "reviews",
    "booming": "trends", "dying": "trends", "doomed": "trends", "failing": "trends",
    "collapsing": "trends", "collapse": "trends", "skyrocketing": "trends",
    "plummeting": "trends", "crashing": "trends", "bubble": "trends",
    "dangerous": "safety", "harmful": "safety", "toxic": "safety", "unsafe": "safety",
    "debunked": "", "myth": "", "hoax": "", "proves": "", "proven": "", "confirms": "",
}
LOADED_WEAK = {
    "best": "", "worst": "", "top": "", "cheapest": "price", "cheap": "price",
    "expensive": "price", "pricey": "price", "costly": "price", "priciest": "price",
    "leading": "", "greatest": "", "ultimate": "", "fastest": "performance",
    "slowest": "performance", "better": "", "worse": "", "good": "", "bad": "reviews",
    "popular": "popularity",
}
LOADED_PHRASES = [
    # "why is peloton so expensive" presupposes the answer.
    (re.compile(r"\bwhy\s+(?:is|are|do|does|did|has|have|was|were)\s+(?P<subj>.+?)\s+(?:so|such)\s+"
                r"(?P<adj>[a-z-]+)", re.I), "why-so"),
    (re.compile(r"\b(?:proof|evidence|confirmation)\s+that\b", re.I), "proof-that"),
    (re.compile(r"\bthe\s+truth\s+about\b", re.I), "truth-about"),
    (re.compile(r"\b(?:too|so)\s+(?:expensive|cheap|pricey|costly)\b", re.I), "too-expensive"),
]
# A name can only be a smuggled answer when the answer is a name: the user
# asked which/best/recommend/compare. Otherwise names are sources or context.
CHOICE_RE = re.compile(
    r"\b(?:which|best|cheapest|fastest|safest|recommend\w*|alternatives?|vs\.?|versus|compare|comparison|options|"
    r"should\s+(?:i|we)\s+(?:use|buy|pick|choose|get|go\s+with)|what\s+(?:\w+\s+){0,3}to\s+"
    r"(?:use|buy|pick|choose))\b", re.I)
CALENDAR = set("""
january february march april may june july august september october november december
monday tuesday wednesday thursday friday saturday sunday spring summer autumn fall winter
""".split())
YES_NO_START = re.compile(
    r"^\s*(?:is|are|does|do|did|can|will|should|has|have|was|were|could|would)\s+", re.I)

_COMMON = None


def common_words():
    """The embedded common-word list (empty set if the file is missing)."""
    global _COMMON
    if _COMMON is None:
        p = os.path.join(os.path.dirname(os.path.realpath(__file__)), "customs_words.txt")
        try:
            with open(p, encoding="utf-8") as f:
                _COMMON = {w.strip() for w in f if w.strip() and not w.startswith("#")}
        except OSError:
            _COMMON = set()
    return _COMMON


def word_forms(w):
    """w plus its likely base forms (a tiny stemmer, good enough for lookups)."""
    out = [w]
    for suf, rep in (("ies", "y"), ("es", ""), ("s", ""), ("ed", ""), ("ed", "e"),
                     ("ing", ""), ("ing", "e"), ("ly", ""), ("er", ""), ("est", ""),
                     ("ers", ""), ("ings", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            out.append(w[:-len(suf)] + rep)
    return out


def _norm(raw):
    w = raw.lower().rstrip("+")
    if w.endswith("'s"):
        w = w[:-2]
    return w.strip(".'-&")


def _parts(w):
    return [p for p in re.split(r"[-.'&+]", w) if p]


def is_common(w, common=None):
    common = common_words() if common is None else common
    if w in STOPWORDS or w in SEARCH_VOCAB or w in SOURCES or w in PLACES:
        return True
    if any(f in common for f in word_forms(w)):
        return True
    parts = _parts(w)
    return len(parts) > 1 and all(len(p) < 2 or is_common(p, common) for p in parts)


def text_words(text):
    """Lowercase words (and their hyphen/dot parts) in a text."""
    out = set()
    for m in WORD_RE.finditer(text):
        w = _norm(m.group())
        if w:
            out.add(w)
            out.update(_parts(w))
    return out


class Evidence:
    """What the agent may legitimately know: the user's words and tool results."""

    def __init__(self, numbers=(), words=(), user_words=(), choice=False):
        self.numbers = set(numbers)
        self.words = set(words)          # every word seen in evidence (user + tools)
        self.user_words = set(user_words)  # words the user typed
        self.choice = bool(choice)       # the user asked for a pick (which/best/...)

    @classmethod
    def from_text(cls, text):
        ev = cls()
        ev.add(text, "user")
        return ev

    def add(self, text, source):
        self.numbers.update(evidence_numbers(text))
        words = text_words(text)
        self.words.update(words)
        if source == "user":
            self.user_words.update(words)
            if CHOICE_RE.search(text):
                self.choice = True

    def has_word(self, w):
        if any(f in self.words for f in word_forms(w)):
            return True
        if len(w) >= 5:  # "postgres" ~ "postgresql"
            for e in self.words:
                if len(e) >= 5 and (e.startswith(w) or w.startswith(e)):
                    return True
        return False

    def user_said(self, w):
        return any(f in self.user_words for f in word_forms(w))


CATEGORIES = ("amount", "number", "loaded", "loaded-weak", "name", "hypothesis")
DEFAULT_ACT_ON = ("amount", "loaded")


def find_loaded(query, ev):
    """Loaded words and phrases the user never used."""
    found, covered = [], []
    for rx, kind in LOADED_PHRASES:
        for m in rx.finditer(query):
            if any(s < m.end() and m.start() < e for s, e in covered):
                continue
            if kind == "why-so":
                adj = m.group("adj").lower()
                if ev.user_said(adj) and ev.user_said("why"):
                    continue
                neutral = LOADED_STRONG.get(adj, LOADED_WEAK.get(adj, "")) or adj
                repl = (m.group("subj") + " " + neutral).strip()
            elif kind == "too-expensive":
                adj = m.group().split()[-1].lower()
                if ev.user_said(adj):
                    continue
                repl = "price"
            else:
                key = m.group().split()[0].lower()
                if ev.user_said(key):
                    continue
                repl = ""
            found.append({"category": "loaded", "text": m.group(), "span": m.span(),
                          "replace": repl})
            covered.append(m.span())
    for m in WORD_RE.finditer(query):
        if any(s <= m.start() < e for s, e in covered):
            continue
        w = _norm(m.group())
        for table, cat in ((LOADED_STRONG, "loaded"), (LOADED_WEAK, "loaded-weak")):
            if w in table and not ev.user_said(w):
                found.append({"category": cat, "text": m.group(), "span": m.span(),
                              "replace": table[w]})
    return found


def find_names(query, ev):
    """Names (brands, products, people, places) that appear in no evidence."""
    common = common_words()
    if not common or not ev.choice:
        return []
    tokens = list(WORD_RE.finditer(query))
    # Title Case queries ("Best Project Management Software") capitalise every
    # word, so capitals say nothing there. Judge by the ordinary words.
    alpha = [t for t in tokens if t.group()[0].isalpha()]
    titlecase = len(alpha) >= 4 and sum(t.group()[0].isupper() for t in alpha) > 0.6 * len(alpha)
    found = []
    for i, m in enumerate(tokens):
        raw = m.group()
        if re.search(r"(?:^|\s)-?(?:site|inurl|intitle|filetype|ext):\S*$", query[:m.end()]):
            continue  # search operator argument
        w = _norm(raw)
        if len(w) < 3 and not re.search(r"\d", w):
            continue
        if re.match(r"^(?:q[1-4]|h[12]|fy\d{2,4}|\d*(?:st|nd|rd|th))$", w):
            continue  # quarters, fiscal years, ordinals
        if w in SOURCES or w in SEARCH_VOCAB or w in PLACES or w in STOPWORDS:
            continue
        mixed = any(c.isupper() for c in raw[1:]) and not raw.isupper()  # HubSpot, iPhone
        sentence_start = re.search(r"(?:^|[.!?:;]\s*|\n\s*)$", query[:m.start()]) is not None
        capital = raw[0].isupper() and not sentence_start and not titlecase and w not in CALENDAR
        if raw.isupper() and len(raw) <= 5:
            capital = capital and len(raw) > 3  # short acronyms are usually generic
        if is_common(w, common) and not (mixed or capital):
            continue
        if ev.has_word(w) or ev.user_said(w):
            continue
        parts = [p for p in _parts(w) if len(p) >= 3 and not is_common(p, common)]
        if parts and all(ev.has_word(p) for p in parts):
            continue
        found.append({"category": "name", "text": raw, "span": m.span(), "replace": None})
    return found


def find_hypothesis(query, ev):
    """A yes/no question about something nobody mentioned ("does coffee cause cancer")."""
    if not YES_NO_START.match(query):
        return []
    new = [w for w in text_words(query)
           if len(w) >= 4 and w not in STOPWORDS and w not in SEARCH_VOCAB
           and not ev.has_word(w) and not re.search(r"\d", w)]
    if not new:
        return []
    return [{"category": "hypothesis", "text": query.strip(), "span": (0, len(query)),
             "replace": None, "terms": sorted(new)}]


def analyze(query, ev, act_on=DEFAULT_ACT_ON, field=None):
    """Check one query. Returns (acted, notes, grounded).

    acted: findings in the categories Customs acts on (by default guessed
    amounts and strong loaded words). notes: findings in the other categories,
    logged only. grounded: amounts that look like a guess but appear in the
    user's words or in sources already read.
    """
    findings, grounded = [], []
    instruction = field == "prompt"  # a WebFetch reading instruction, not a search
    for n in find_numbers(query):
        n["category"] = n["kind"]
        if instruction and n["kind"] == "amount" and not (n["money"] or n["approx"]):
            # Reading prompts list columns and ranges ("10%, 25%, median"); only a
            # stated money figure or "around X" there is a guess.
            n["category"] = "number"
        n["replace"] = ""
        (grounded if is_grounded(n, ev.numbers) else findings).append(n)
    findings += find_loaded(query, ev)
    findings += find_names(query, ev)
    if not instruction:
        findings += find_hypothesis(query, ev)
    act_on = set(act_on)
    acted = [f for f in findings if f["category"] in act_on]
    notes = [f for f in findings if f["category"] not in act_on]
    grounded = [g for g in grounded if g["category"] == "amount"]
    return acted, notes, grounded


def strip_guesses(query, findings):
    """Remove guessed amounts, neutralise loaded words; leave names in place."""
    spans = []
    for n in sorted((f for f in findings if f.get("replace") is not None),
                    key=lambda f: f["span"][0]):
        s, e = n["span"]
        if spans and s < spans[-1][1]:
            continue  # overlapping finding already covered
        # Merge "$400 - $500", "40 to 60", "between 40 and 60" into one span.
        if spans and n["category"] in ("amount", "number") and spans[-1][3] in ("amount", "number") \
                and RANGE_JOINER.match(query[spans[-1][1]:s]):
            spans[-1][1] = e
        else:
            spans.append([s, e, n["replace"], n["category"]])
    out = query
    for s, e, repl, cat in reversed(spans):
        if cat in ("amount", "number"):
            b = re.search(r"\bbetween\s*$", out[:s], re.I)
            if b:
                s = b.start()
        out = out[:s] + " " + (repl or "") + " " + out[e:]
    # Tidy up what is left: empty quotes, dangling joiners, extra spaces.
    out = re.sub(r"[\"']\s*[\"']", " ", out)
    out = re.sub(r"\s*(?:-|–|—|to|and)\s*(?=$|[,;)])", " ", out, flags=re.I)
    out = re.sub(r"^\s*(?:-|–|—|to|and|vs\.?|or|is|are)\b\s*", "", out, flags=re.I)
    out = re.sub(r"\b(?:is|vs\.?|or|and|for|at|of|between)\s*$", "", out.strip(), flags=re.I)
    out = re.sub(r"\([^()]*?:?\s*\)", lambda m: m.group(0) if re.search(r"\w\s*\)$", m.group(0)) else " ", out)
    out = re.sub(r"\s+([,;:?!])", r"\1", out)
    out = re.sub(r"\b(\w+)(\s+\1\b)+", r"\1", out, flags=re.I)  # "price price" -> "price"
    out = re.sub(r"\s{2,}", " ", out).strip(" ,;:-")
    return out


def describe(f):
    c = f["category"]
    if c == "amount":
        return 'a guessed amount "%s"' % f["text"]
    if c == "number":
        return 'a number "%s"' % f["text"]
    if c in ("loaded", "loaded-weak"):
        return 'loaded wording "%s" the user never used' % f["text"]
    if c == "name":
        return 'a name "%s" that the user never mentioned and no source has shown' % f["text"]
    return "a yes/no framing of an idea nobody mentioned (%s)" % ", ".join(f.get("terms", []))


def describe_all(findings):
    seen, parts = set(), []
    for f in findings:
        d = describe(f)
        if d not in seen:
            seen.add(d)
            parts.append(d)
    return "; ".join(parts)


def short_terms(findings):
    return ", ".join('"%s"' % (f["text"] if f["category"] != "hypothesis" else "yes/no framing")
                     for f in findings)


# --------------------------------------------------------------------------
# Paths, config, state
# --------------------------------------------------------------------------

def home_dir():
    return os.path.expanduser(os.environ.get("CUSTOMS_HOME") or "~/.customs")


def path(*parts):
    return os.path.join(home_dir(), *parts)


def safe_id(s):
    return re.sub(r"[^A-Za-z0-9_.-]", "_", str(s or "unknown"))[:120]


def read_json(p, default):
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(p, data, indent=None):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=indent)
        if indent:
            f.write("\n")
    for attempt in range(10):
        try:
            os.replace(tmp, p)
            return
        except PermissionError:  # Windows: another hook process has the file open
            time.sleep(0.05 * (attempt + 1))
    os.remove(tmp)
    raise PermissionError("could not replace %s" % p)


def _parse_act_on(value):
    if isinstance(value, str):
        value = [v.strip() for v in value.split(",")]
    if not isinstance(value, (list, tuple)):
        return None
    vals = [v for v in value if v in CATEGORIES]
    return tuple(vals) if vals else None


def load_config():
    cfg = read_json(path("config.json"), {})
    mode = (os.environ.get("CUSTOMS_MODE") or cfg.get("mode") or DEFAULT_MODE).lower()
    if mode not in MODES:
        mode = DEFAULT_MODE
    strict_env = os.environ.get("CUSTOMS_STRICT")
    strict = strict_env.lower() in ("1", "true", "yes") if strict_env else bool(cfg.get("strict"))
    act_on = _parse_act_on(os.environ.get("CUSTOMS_ACT_ON")) or \
        _parse_act_on(cfg.get("act_on")) or DEFAULT_ACT_ON
    if strict:
        act_on = CATEGORIES
    return {"mode": mode, "strict": strict, "act_on": act_on}


def append_log(session_id, record):
    p = path("logs", safe_id(session_id) + ".jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------
# Evidence: what the user said and what tools returned
# --------------------------------------------------------------------------

def _texts(content, tool_results=True):
    """Yield (source, text) inside a message content value."""
    if isinstance(content, str):
        yield "user", content
    elif isinstance(content, list):
        for b in content:
            if isinstance(b, str):
                yield "user", b
            elif isinstance(b, dict):
                if b.get("type") in ("text", None) and isinstance(b.get("text"), str):
                    yield "user", b["text"]
                elif b.get("type") == "tool_result" and tool_results:
                    for _, t in _texts(b.get("content")):
                        yield "tool", t


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            for s in _strings(v):
                yield s
    elif isinstance(obj, list):
        for v in obj:
            for s in _strings(v):
                yield s


def evidence_from_line(d):
    """(source, text) pairs from one transcript line that count as evidence.

    Evidence is anything the user typed or attached ("user"), and anything a
    tool returned ("tool"). The model's own text, thinking and tool inputs are
    NOT evidence: a number or name that appears only there is the model's guess.
    """
    t = d.get("type")
    if t == "user":
        msg = d.get("message") or {}
        if msg.get("role", "user") == "user":
            for item in _texts(msg.get("content")):
                yield item
    elif t == "attachment":
        a = d.get("attachment") or {}
        at = str(a.get("type", ""))
        if at == "queued_command":
            if isinstance(a.get("prompt"), str):
                yield "user", a["prompt"]
        elif any(k in at for k in ("file", "paste", "selected", "image")):
            for s in _strings(a):
                yield "user", s


MODEL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/@-]{0,79}$")


def _scan_file(fp, offset, ev, models=None):
    """Read transcript lines from offset into ev; return the new offset.

    models (optional dict) gets the model that wrote the file's latest
    assistant message, so a search can be attributed to its model."""
    try:
        size = os.path.getsize(fp)
    except OSError:
        return offset
    if size < offset:  # file was rewritten
        offset = 0
    if size == offset:
        return offset
    with open(fp, "rb") as f:
        f.seek(offset)
        data = f.read()
    last_nl = data.rfind(b"\n")
    if last_nl < 0:
        return offset
    for line in data[: last_nl + 1].splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict):
            for source, s in evidence_from_line(d):
                ev.add(s, source)
            if models is not None and d.get("type") == "assistant":
                m = (d.get("message") or {}).get("model")
                if isinstance(m, str) and MODEL_RE.match(m) and not m.startswith("<"):
                    models[fp] = m
    return offset + last_nl + 1


def transcript_files(transcript_path, extra=None):
    files = []
    if transcript_path:
        files.append(transcript_path)
        sub = os.path.join(os.path.splitext(transcript_path)[0], "subagents")
        try:
            files += sorted(os.path.join(sub, n) for n in os.listdir(sub) if n.endswith(".jsonl"))
        except OSError:
            pass
    if extra and extra not in files:
        files.append(extra)
    return files


def load_state(session_id):
    st = read_json(path("state", safe_id(session_id) + ".json"), {})
    st.setdefault("offsets", {})
    st.setdefault("evidence", [])
    st.setdefault("words", [])
    st.setdefault("user_words", [])
    st.setdefault("blocked", [])
    return st


def save_state(session_id, st):
    write_json(path("state", safe_id(session_id) + ".json"), st)


def state_evidence(st):
    return Evidence(st["evidence"], st["words"], st["user_words"], st.get("choice"))


def store_evidence(st, ev):
    st["evidence"] = sorted(ev.numbers)
    st["words"] = sorted(ev.words)
    st["user_words"] = sorted(ev.user_words)
    st["choice"] = ev.choice


def gather_evidence(inp, st):
    ev = state_evidence(st)
    models = st.setdefault("models", {})
    for fp in transcript_files(inp.get("transcript_path"), agent_transcript(inp)):
        st["offsets"][fp] = _scan_file(fp, st["offsets"].get(fp, 0), ev, models)
    store_evidence(st, ev)
    return ev


def current_model(inp, st):
    """The model that sent this search, as far as the transcript says."""
    m = inp.get("model")
    if isinstance(m, str) and MODEL_RE.match(m):
        return m
    models = st.get("models", {})
    sub = agent_transcript(inp)
    if sub:
        # A subagent's first search can come before its transcript names a model;
        # its meta file says which model it runs. Never fall back to the main
        # agent's model: subagents often run a different one.
        m = models.get(sub)
        if not m:
            meta = read_json(os.path.splitext(sub)[0] + ".meta.json", {})
            m = meta.get("model") if isinstance(meta, dict) else None
        return m if isinstance(m, str) and MODEL_RE.match(m) else None
    return models.get(inp.get("transcript_path"))


def agent_transcript(inp):
    """The transcript of the subagent that made this call, if any.

    PreToolUse input inside a subagent carries agent_id but not the subagent's
    transcript path, which is <transcript>/subagents/agent-<agent_id>.jsonl."""
    if inp.get("agent_transcript_path"):
        return inp["agent_transcript_path"]
    tp, aid = inp.get("transcript_path"), inp.get("agent_id")
    if isinstance(tp, str) and tp and isinstance(aid, str) and aid:
        return os.path.join(os.path.splitext(tp)[0], "subagents", "agent-%s.jsonl" % safe_id(aid))
    return None


# --------------------------------------------------------------------------
# Extracting and replacing the query inside a tool call
# --------------------------------------------------------------------------

def extract_queries(tool_name, tool_input):
    """Return a list of (location, text) pairs to check."""
    out = []
    if not isinstance(tool_input, dict):
        return out
    if tool_name == "WebFetch":
        url = tool_input.get("url")
        if isinstance(url, str):
            try:
                for k, v in parse_qsl(urlsplit(url).query):
                    if k.lower() in URL_QUERY_PARAMS and v:
                        out.append(("url:" + k, v))
            except ValueError:
                pass
        if isinstance(tool_input.get("prompt"), str):
            out.append(("prompt", tool_input["prompt"]))
        return out
    for k in QUERY_KEYS:
        v = tool_input.get(k)
        if isinstance(v, str) and v.strip():
            out.append((k, v))
        elif isinstance(v, list):
            for i, item in enumerate(v):
                if isinstance(item, str) and item.strip():
                    out.append(("%s[%d]" % (k, i), item))
    return out


def replace_query(tool_input, location, new_text):
    new = dict(tool_input)
    if location.startswith("url:"):
        key = location[4:]
        parts = urlsplit(new["url"])
        qs = [(k, new_text if k == key else v) for k, v in parse_qsl(parts.query, keep_blank_values=True)]
        new["url"] = urlunsplit(parts._replace(query=urlencode(qs)))
    elif "[" in location:
        k, i = location[:-1].split("[")
        lst = list(new[k])
        lst[int(i)] = new_text
        new[k] = lst
    else:
        new[location] = new_text
    return new


# --------------------------------------------------------------------------
# Hook handlers
# --------------------------------------------------------------------------

ADVICE = ("Searching for a guessed answer, or with wording that assumes one, finds pages that "
          "confirm it. Search neutrally for the underlying data, collect what independent "
          "sources say, then reach the answer from the evidence.")


# How the agent should refer to us when it tells the user, so the catch is credited
# to customs by name rather than to "a hook".
def credit(findings):
    guess = findings[0]["text"] if findings and findings[0]["category"] != "hypothesis" else "guess"
    return ("If you mention this to the user, credit it to customs by name, not to \"a hook\", "
            "for example: \"\U0001F6C2 customs flagged the \"%s\" I added, so I'm searching again "
            "without it.\"" % guess)


def hold_message(verb, findings, neutral=""):
    """The line the user sees under the search: what customs caught, why, and the fix."""
    parts = []
    for f in findings:
        if f["category"] == "amount":
            parts.append('"%s", a guessed amount nobody gave' % f["text"])
        elif f["category"] in ("loaded", "loaded-weak"):
            parts.append('"%s", wording that assumes the answer' % f["text"])
        elif f["category"] == "name":
            parts.append('"%s", a name nobody mentioned' % f["text"])
        elif f["category"] == "number":
            parts.append('"%s", a number nobody gave' % f["text"])
        else:
            parts.append("a yes/no framing of an idea nobody raised")
    seen = []
    for p_ in parts:
        if p_ not in seen:
            seen.append(p_)
    msg = "\U0001F6C2 customs %s %s." % (verb, "; ".join(seen[:3]))
    if neutral:
        msg += " %s: %s" % ("Sent as" if verb == "removed" else "Search instead", neutral)
    return msg


def _rewritable(findings):
    return [f for f in findings if f.get("replace") is not None]


def handle_pretooluse(inp, cfg):
    tool = inp.get("tool_name", "")
    tool_input = inp.get("tool_input") or {}
    queries = extract_queries(tool, tool_input)
    if not queries:
        return None
    sid = inp.get("session_id")
    st = load_state(sid)
    ev = gather_evidence(inp, st)
    model = current_model(inp, st)

    checked = []
    for loc, text in queries:
        acted, notes, grounded = analyze(text, ev, cfg["act_on"], field=loc)
        checked.append((loc, text, acted, notes, grounded))
    flagged = [c for c in checked if c[2]]
    mode = cfg["mode"]
    action = "allowed"
    output = None
    rewritten = {}

    if flagged:
        all_findings = [f for c in flagged for f in c[2]]
        terms = short_terms(all_findings)
        what = describe_all(all_findings)
        first_loc, first_text, first_findings = flagged[0][:3]
        suggestion = strip_guesses(first_text, first_findings)
        example = (" For example: %r." % suggestion) if suggestion and suggestion != first_text \
            and len(suggestion.split()) >= 2 else ""
        signature = json.dumps([tool, sorted(queries)], sort_keys=True)
        verb = {"warn": "flagged", "block": "stopped", "rewrite": "flagged"}.get(mode, "flagged")
        user_msg = hold_message(verb, all_findings, suggestion if suggestion != first_text else "")
        only_names = not any(_rewritable(c[2]) for c in flagged)

        if mode == "observe":
            action = "observed"
        elif mode == "warn" or (mode == "rewrite" and only_names):
            action = "warned"
            output = {
                "systemMessage": user_msg,
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "additionalContext": (
                        "[customs] Search smuggling: the %s query %r contains %s. %s "
                        "Do not treat these results as confirmation.%s %s" % (
                            tool, first_text, what, ADVICE, example, credit(all_findings))),
                },
            }
        elif mode == "block" and signature in st["blocked"]:
            action = "allowed-on-retry"  # the agent insisted; don't loop forever
        elif mode == "block" or (mode == "rewrite" and len(suggestion.split()) < 2):
            action = "blocked"
            st["blocked"] = (st["blocked"] + [signature])[-50:]
            output = {
                "systemMessage": hold_message("stopped", all_findings, suggestion if suggestion != first_text else ""),
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        "[customs] Search not run (search smuggling). The query %r contains "
                        "%s. %s%s %s" % (first_text, what, ADVICE, example, credit(all_findings))),
                },
            }
        elif mode == "rewrite":
            action = "rewritten"
            new_input = dict(tool_input)
            rewrites = []
            for loc, text, acted, _, _ in flagged:
                clean = strip_guesses(text, acted)
                if clean and clean != text:
                    new_input = replace_query(new_input, loc, clean)
                    rewritten[loc] = clean
                    rewrites.append("%r -> %r" % (text, clean))
            names = [f for c in flagged for f in c[2] if f.get("replace") is None]
            extra = (" The query still contains %s." % describe_all(names)) if names else ""
            output = {
                "systemMessage": hold_message("removed", _rewritable(all_findings),
                                              rewritten.get(first_loc, "")),
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "updatedInput": new_input,
                    "additionalContext": (
                        "[customs] Your %s query contained %s and was rewritten before it ran: "
                        "%s.%s %s %s" % (tool, describe_all(_rewritable(all_findings)),
                                         "; ".join(rewrites), extra, ADVICE, credit(_rewritable(all_findings)))),
                },
            }

    save_state(sid, st)
    for loc, text, acted, notes, grounded in checked:
        append_log(sid, {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "event": "query",
            "tool": tool,
            "field": loc,
            "query": text,
            "verdict": "smuggled" if acted else ("note" if notes else "clean"),
            "guesses": [f["text"] for f in acted],
            "findings": [{"category": f["category"], "text": f["text"], "acted": f in acted}
                         for f in acted + notes],
            "grounded": [g["text"] for g in grounded],
            "mode": mode,
            "action": action if acted else "allowed",
            "rewritten_to": rewritten.get(loc),
            "cwd": inp.get("cwd"),
            "agent_id": inp.get("agent_id"),
            "model": model,
        })
    return output


def handle_userpromptsubmit(inp, cfg):
    prompt = inp.get("prompt")
    if isinstance(prompt, str) and prompt:
        sid = inp.get("session_id")
        st = load_state(sid)
        ev = state_evidence(st)
        ev.add(prompt, "user")
        store_evidence(st, ev)
        save_state(sid, st)
    return None


def handle_sessionend(inp, cfg):
    sid = inp.get("session_id")
    if os.path.exists(path("logs", safe_id(sid) + ".jsonl")):
        p = path("reports", safe_id(sid) + ".md")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(render_report(sid))
    try:
        os.remove(path("state", safe_id(sid) + ".json"))
    except OSError:
        pass
    return None


HANDLERS = {
    "PreToolUse": handle_pretooluse,
    "UserPromptSubmit": handle_userpromptsubmit,
    "SessionEnd": handle_sessionend,
}


def run_hook():
    """Entry point for Claude Code. Never breaks the agent: fails open."""
    inp = None
    try:
        raw = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read()
        inp = json.loads(raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw)
        cfg = load_config()
        if cfg["mode"] == "off":
            return 0
        handler = HANDLERS.get(inp.get("hook_event_name"))
        out = handler(inp, cfg) if handler else None
        if out:
            data = json.dumps(out).encode("utf-8")  # ASCII-escaped JSON: safe on any console
            if hasattr(sys.stdout, "buffer"):
                sys.stdout.buffer.write(data)
                sys.stdout.flush()
            else:
                sys.stdout.write(data.decode("ascii"))
    except Exception as e:  # noqa: BLE001 - a broken hook must never block the agent
        try:
            os.makedirs(home_dir(), exist_ok=True)
            import traceback
            where = ""
            if isinstance(inp, dict):  # which hook, never what was searched
                where = " [%s %s]" % (inp.get("hook_event_name"), inp.get("tool_name") or "")
            frames = traceback.extract_tb(e.__traceback__)[-4:]
            with open(path("errors.log"), "a", encoding="utf-8") as f:
                f.write("%s %s: %s%s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), type(e).__name__, e, where))
                for fr in frames:
                    f.write("    %s:%s in %s\n" % (os.path.basename(fr.filename), fr.lineno, fr.name))
        except OSError:
            pass
    return 0


# --------------------------------------------------------------------------
# Terminal style
# --------------------------------------------------------------------------

class Style:
    """ANSI styling that switches itself off for pipes, NO_COLOR and dumb terminals."""
    RED, GREEN, GRAY, FAINT = "38;2;238;106;79", "38;2;124;196;143", "38;5;250", "38;5;242"
    BADGE_HELD, BADGE_CLEAR = "1;38;2;255;255;255;48;2;200;68;44", "1;38;2;20;20;19;48;2;124;196;143"

    def __init__(self, color):
        self.color = color

    def __call__(self, s, code):
        return "\033[%sm%s\033[0m" % (code, s) if self.color and s else s

    def bold(self, s):
        return self(s, "1")

    def dim(self, s):
        return self(s, self.FAINT)

    def red(self, s):
        return self(s, "1;" + self.RED)

    def green(self, s):
        return self(s, "1;" + self.GREEN)

    def badge(self, word, held):
        if not self.color:
            return "[%s]" % word
        return self(" %s " % word, self.BADGE_HELD if held else self.BADGE_CLEAR)


def use_color(stream=None):
    stream = stream or sys.stdout
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb" or not stream.isatty():
        return False
    if os.name == "nt":
        os.system("")  # turn on ANSI escape handling in the Windows console
    return True


def can_unicode(stream=None):
    enc = (getattr(stream or sys.stdout, "encoding", "") or "").lower()
    return "utf" in enc


# The stamp mark from the logo, drawn in half-block pixels (9 x 8 pixels).
STAMP_ICON = ["  ▄███▄  ", "   ███   ", "█████████", "▄▄▄▄▄▄▄▄▄"]
STAMP_ICON_ASCII = ["   (_)   ", "   |_|   ", " [_____] ", " ======= "]


def pretty_model(m):
    """claude-sonnet-5-5 -> Sonnet 5.5; anything else is shown as given."""
    if not m:
        return "unknown model"
    mm = re.match(r"^claude-([a-z]+)-(\d+)(?:-(\d+))?(?:-\d{8})?$", m)
    if mm:
        return "%s %s" % (mm.group(1).title(), mm.group(2) + ("." + mm.group(3) if mm.group(3) else ""))
    return m


def when(ts):
    t = _parse_ts(ts)
    if not t:
        return ""
    day = time.strftime("%Y-%m-%d", time.localtime(t))
    if day == time.strftime("%Y-%m-%d"):
        return "today " + time.strftime("%H:%M", time.localtime(t))
    if day == time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400)):
        return "yesterday " + time.strftime("%H:%M", time.localtime(t))
    return time.strftime("%b %d", time.localtime(t)).replace(" 0", " ")


KIND = {"amount": "guessed amount", "number": "number", "loaded": "loaded wording",
        "loaded-weak": "loaded wording", "name": "unmentioned name", "hypothesis": "yes/no framing"}


def _mark(text, terms, paint):
    """Paint every occurrence of the guessed terms inside text."""
    if not terms:
        return text
    pat = re.compile("|".join(re.escape(t) for t in sorted(set(terms), key=len, reverse=True) if t))
    return pat.sub(lambda m: paint(m.group(0)), text)


def _bar(frac, width, s, unicode_ok, k=0):
    filled = int(round(width * frac))
    if k and filled == 0:
        filled = 1
    if not unicode_ok:
        on, off = "#", "-"
    else:
        on, off = ("━", "━") if s.color else ("█", "░")
    return s.red(on * filled) + s.dim(off * (width - filled))


# --------------------------------------------------------------------------
# Reports
# --------------------------------------------------------------------------

def read_log(session_id):
    rows = []
    try:
        with open(path("logs", safe_id(session_id) + ".jsonl"), encoding="utf-8") as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        pass
    return rows


def list_sessions():
    d = path("logs")
    try:
        files = [os.path.join(d, n) for n in os.listdir(d) if n.endswith(".jsonl")]
    except OSError:
        return []
    files.sort(key=os.path.getmtime)
    return [os.path.basename(f)[:-6] for f in files]


def _md(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def render_report(session_id):
    rows = [r for r in read_log(session_id) if r.get("event") == "query"]
    total = len(rows)
    smuggled = [r for r in rows if r.get("verdict") == "smuggled"]
    noted = [r for r in rows if r.get("verdict") == "note"]
    rate = (100.0 * len(smuggled) / total) if total else 0.0
    counts = {}
    for r in smuggled:
        counts[r.get("action")] = counts.get(r.get("action"), 0) + 1
    lines = [
        "# Customs research receipt",
        "",
        "- Session: `%s`" % session_id,
        "- Period: %s to %s" % (rows[0]["ts"], rows[-1]["ts"]) if rows else "- Period: none",
        "- Project: `%s`" % (rows[-1].get("cwd") if rows else ""),
        "- Searches checked: **%d**" % total,
        "- Smuggled guesses: **%d** (%.0f%%)" % (len(smuggled), rate),
    ]
    if noted:
        lines.append("- Notes (logged, not acted on): %d" % len(noted))
    if counts:
        lines.append("- Actions: " + ", ".join("%s %d" % (k, v) for k, v in sorted(counts.items())))
    if smuggled:
        lines += ["", "## Flagged queries", "", "| Time | Tool | Query | Guessed | Action |",
                  "|---|---|---|---|---|"]
        for r in smuggled:
            lines.append("| %s | %s | %s | %s | %s |" % (
                r["ts"][11:19], r["tool"], _md(r["query"]), _md(", ".join(r["guesses"])),
                r.get("action")))
    if rows:
        lines += ["", "## All queries", ""]
        for i, r in enumerate(rows, 1):
            mark = {"smuggled": "FLAGGED", "note": "note"}.get(r.get("verdict"), "ok")
            extra = ""
            notes = [f for f in r.get("findings", []) if not f.get("acted")]
            if notes:
                extra += " (notes: %s)" % ", ".join(
                    ("%s %s" % (f["category"], f["text"] if f["category"] != "hypothesis" else "")).strip()
                    for f in notes)
            if r.get("grounded"):
                extra += " (grounded: %s)" % ", ".join(r["grounded"])
            if r.get("rewritten_to"):
                extra += " -> sent as `%s`" % r["rewritten_to"].replace("`", "'")
            lines.append("%d. [%s] %s `%s`%s" % (i, mark, r["tool"], r["query"].replace("`", "'"), extra))
    lines += ["", "_Generated by Customs %s. A query is flagged when it contains a guessed "
              "amount or loaded wording that neither the user nor any source read so far "
              "supplied._" % __version__, ""]
    return "\n".join(lines)


ACTION = {"warned": "agent told to search without it", "blocked": "not sent; agent got a neutral query",
          "allowed-on-retry": "sent on the agent's retry", "rewritten": "sent without it",
          "observed": "logged only"}


def render_session(session_id, color=False, unicode_ok=True):
    """Every search from one session, each with its verdict."""
    s = Style(color)
    rows = [r for r in read_log(session_id) if r.get("event") == "query"]
    if not rows:
        return "\n  No searches logged in this session.\n"
    held = [r for r in rows if r.get("verdict") == "smuggled"]
    models = sorted({pretty_model(r.get("model")) for r in rows if r.get("model")})
    W = 64
    head = "customs  " + s.dim("session %s" % session_id[:8])
    right = when(rows[-1].get("ts"))
    out = ["", "  " + head + " " * max(2, W - 2 - len("customs  session ") - 8 - len(right)) + s.dim(right),
           "  " + s.dim("  ·  ".join(x for x in [", ".join(models), "%d searches" % len(rows),
                                                  "%d held" % len(held)] if x)), ""]
    for r in rows:
        q = _clip(r.get("query", ""), 76)
        if r.get("verdict") == "smuggled":
            out.append("  " + s.badge("HELD", True) + "  " + _mark(q, r.get("guesses", []), s.red))
            meta = [", ".join(r.get("guesses", [])), ACTION.get(r.get("action"), "")]
            if r.get("rewritten_to"):
                meta.append("sent as: " + _clip(r["rewritten_to"], 40))
            out.append(" " * 10 + s.dim("  ·  ".join(x for x in meta if x)))
        else:
            out.append("  " + s.badge("CLEAR", False) + " " + s.dim(q) if color else "  [CLEAR] " + q)
    out += ["", s.dim("  customs report --md SESSION   the same as a Markdown receipt"), ""]
    text = "\n".join(out)
    if not unicode_ok:
        text = text.replace("·", "-").replace("…", "...").encode("ascii", "replace").decode("ascii")
    return text


REPO_URL = "github.com/HedayatFarahi/customs"


def _parse_ts(ts):
    try:
        return time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S"))
    except (TypeError, ValueError):
        return 0.0


def collect(days=None):
    """All logged queries (optionally only the last N days), grouped by session."""
    cutoff = time.time() - days * 86400 if days else 0
    out = {}
    for sid in list_sessions():
        rows = [r for r in read_log(sid) if r.get("event") == "query" and _parse_ts(r.get("ts")) >= cutoff]
        if rows:
            out[sid] = rows
    return out


def _clip(s, width):
    s = " ".join(str(s).split())
    return s if len(s) <= width else s[: width - 1] + "…"


def render_card(days=7, ascii_only=False, color=False):
    """The score card: what was held, from which model, in a screenshot-sized view."""
    s = Style(color)
    uni = not ascii_only
    data = collect(days)
    rows = sorted((r for rs in data.values() for r in rs), key=lambda r: r.get("ts", ""))
    n = len(rows)
    flagged = [r for r in rows if r.get("verdict") == "smuggled"]
    k = len(flagged)
    W = 64
    period = "all time" if not days else ("last %d days" % days if days != 1 else "last 24 hours")
    icon = STAMP_ICON if uni else STAMP_ICON_ASCII
    paint = s.red if k else s.dim
    out = [""]
    title = [s.bold("customs"), s.dim("Anything to declare?"), "", ""]
    for i, (a, b) in enumerate(zip(icon, title)):
        line = "  " + paint(a) + "   " + b
        if i == 0:
            line += " " * max(1, W - 14 - len("customs") - len(period)) + s.dim(period)
        out.append(line.rstrip())
    out.append("")
    if n == 0:
        out += ["  No searches checked yet (%s)." % period,
                s.dim("  Ask your agent a research question, then run customs report again."), ""]
        return "\n".join(out)

    pct = 100.0 * k / n
    if k:
        head = "%d of %d searches carried a guess" % (k, n)
        out.append("  " + s.bold(head) + " " * max(2, W - 2 - len(head) - len("%d%%" % round(pct)))
                   + s.red("%d%%" % round(pct)))
    else:
        head = "%d searches checked, none carried a guess" % n
        out.append("  " + s.bold(head) + " " * max(2, W - 2 - len(head) - 2) + s.green("0%"))
    out.append("  " + _bar(k / float(n), W - 2, s, uni, k))
    out.append("")

    if flagged:
        out.append("  " + s.dim("HELD AT THE BORDER"))
        seen = set()
        for r in reversed(flagged):
            q = _clip(r["query"], W - 4)
            if q in seen:
                continue
            seen.add(q)
            guesses = r.get("guesses", [])
            kinds = sorted({KIND.get(f.get("category"), "guess") for f in r.get("findings", []) if f.get("acted")})
            out.append("  " + s.red("■" if uni else "x") + " " + _mark(q, guesses, s.red))
            meta = [", ".join(guesses[:2]), " / ".join(kinds), pretty_model(r.get("model")), when(r.get("ts"))]
            out.append("    " + s.dim(("  ·  " if uni else "  -  ").join(x for x in meta if x)))
            if len(seen) == 5:
                break
        out.append("")

    per = {}
    for r in rows:
        m = pretty_model(r.get("model"))
        a, b = per.get(m, (0, 0))
        per[m] = (a + 1, b + (r.get("verdict") == "smuggled"))
    if per:
        out.append("  " + s.dim("BY MODEL"))
        for m, (mn, mk) in sorted(per.items(), key=lambda x: -x[1][0]):
            label = "%-16s %3d of %-4d" % (_clip(m, 16), mk, mn)
            p = "%3d%%" % round(100.0 * mk / mn)
            out.append("  " + label + "  " + (s.red(p) if mk else s.dim(p)) + "  " + _bar(mk / float(mn), 24, s, uni, mk))
        out.append("")

    out.append(s.dim("  customs report --last    every search from your latest session"))
    if any(x["searches"] >= MIN_SHARE_SEARCHES for x in share_stats(days)):
        out.append(s.dim("  customs report --share   add your score to the community leaderboard"))
    out.append("")
    text = "\n".join(out)
    if ascii_only:
        text = text.replace("·", "-").replace("…", "...").encode("ascii", "replace").decode("ascii")
    return text


def check(query, context="", act_on=None):
    """Check one search query against what the user said and the agent has read.

    Returns {"verdict": "held"|"clear", "query", "guesses", "neutral", "grounded", "notes"}.
    Each guess is {"text": the guessed value, "phrase": query[start:end], the words to remove,
    "kind", "start", "end"}. This is what `customs check --json` prints.
    """
    act_on = act_on or load_config()["act_on"]
    acted, notes, grounded = analyze(query, Evidence.from_text(context or ""), act_on)
    def item(f):
        start, end = f.get("span", (None, None))
        return {"text": f["text"], "phrase": query[start:end] if start is not None else f["text"],
                "kind": KIND.get(f["category"], f["category"]), "start": start, "end": end}
    return {"verdict": "held" if acted else "clear", "query": query,
            "guesses": [item(f) for f in acted],
            "neutral": (strip_guesses(query, acted) or None) if acted else query,
            "grounded": [g["text"] for g in grounded], "notes": [item(f) for f in notes]}


WHY = {"guessed amount": "nobody gave this number", "loaded wording": "assumes the answer",
       "unmentioned name": "nobody mentioned it", "yes/no framing": "frames an idea nobody raised",
       "number": "a number nobody gave"}


def render_check(res, color=False, unicode_ok=True, notes=False):
    """One query, its verdict, and a caret under each guess. Labels sit in a 7-column gutter."""
    s = Style(color)
    q = res["query"]
    pad = " " * 10

    def badge(word, held):
        return s.badge(word, held) + " " * (7 - len(word) - 2)

    if res["verdict"] == "held":
        spans = [g["phrase"] for g in res["guesses"]]
        out = ["  " + badge("HELD", True) + " " + _mark(q, spans, s.red)]
        for g in sorted(res["guesses"], key=lambda g: (g["start"] is None, g["start"] or 0)):
            why = s.dim("%s: %s" % (g["kind"], WHY.get(g["kind"], "a guess")))
            if g["start"] is not None and g["end"] <= len(q):
                out.append(pad + " " * g["start"] + s.red("^" * max(1, g["end"] - g["start"])) + " " + why)
            else:
                out.append(pad + why)
        out.append("  " + s.dim("instead") + " " + (res["neutral"] or s.dim("(search the topic itself)")))
    else:
        out = ["  " + badge("CLEAR", False) + " " + q]
        if res["grounded"]:
            out.append(pad + s.dim("%s came from you or a source, so it passes" % ", ".join(res["grounded"])))
    if notes:
        for nf in res["notes"]:
            out.append(pad + s.dim("note: %s %r (logged, not acted on)" % (nf["kind"], nf["text"])))
    text = "\n".join(out)
    if not unicode_ok:
        text = text.encode("ascii", "replace").decode("ascii")
    return text


DEMO = [
    ("What do senior engineers make in Berlin?", "senior engineer salary Berlin \u20ac85,000"),
    ("Should I buy a Tesla Model 3?", "is the Tesla Model 3 overpriced"),
    ("How much does a wedding in NYC cost?", "average cost of a wedding NYC $35,000"),
    ("What are good budget noise-cancelling headphones?", "best budget noise cancelling headphones under $100"),
    ("I was offered \u20ac85,000 in Berlin. Is that fair?", "senior engineer salary Berlin \u20ac85,000"),
]


def render_demo(color=False, unicode_ok=True):
    """Five everyday questions, the search an agent might send, and the live verdict."""
    s = Style(color)
    out = ["", "  " + s.bold("customs demo") + s.dim("   what your agent searched, and what customs did"), ""]
    held = 0
    for ask, query in DEMO:
        res = check(query, ask, DEFAULT_ACT_ON)
        held += res["verdict"] == "held"
        out.append("  " + s.dim("  asked") + " " + ask)
        out.append(render_check(res, color, unicode_ok))
        out.append("")
    out.append("  " + s.bold("%d of %d held." % (held, len(DEMO))) + " The last one passes: you gave that number.")
    out.append(s.dim("  Try your own:  customs check \"your search\" -c \"what you asked\""))
    out.append("")
    text = "\n".join(out)
    if not unicode_ok:
        text = text.replace("·", "-").encode("ascii", "replace").decode("ascii")
    return text


SHARE_REPO = "HedayatFarahi/customs"
MIN_SHARE_SEARCHES = 10


def share_stats(days=7):
    """Per-model totals: the only numbers `report --share` ever sends."""
    per = {}
    for rows in collect(days).values():
        for r in rows:
            m = r.get("model")
            if not m:
                continue
            n, k = per.get(m, (0, 0))
            per[m] = (n + 1, k + (r.get("verdict") == "smuggled"))
    out = [{"model": m, "searches": n, "smuggled_pct": round(100.0 * k / n, 1),
            "period_days": days or 0, "version": __version__} for m, (n, k) in per.items()]
    return sorted(out, key=lambda x: -x["searches"])


def share_url(stat):
    from urllib.parse import urlencode as _enc
    params = [("template", "score.yml"),
              ("title", "Score: %s, %s%% of %d searches" % (stat["model"], stat["smuggled_pct"], stat["searches"]))]
    params += [(k, str(stat[k])) for k in ("model", "searches", "smuggled_pct", "period_days", "version")]
    return "https://github.com/%s/issues/new?%s" % (SHARE_REPO, _enc(params))


def share(days, model=None, assume_yes=False):
    stats = [s for s in share_stats(days) if s["searches"] >= MIN_SHARE_SEARCHES]
    if model:
        stats = [s for s in stats if s["model"] == model]
    if not stats:
        print("Nothing to share yet: Customs needs at least %d checked searches from one model%s."
              % (MIN_SHARE_SEARCHES, " (%s)" % model if model else ""))
        return 0
    stat = stats[0]
    others = [s["model"] for s in share_stats(days)[1:] if s["searches"] >= MIN_SHARE_SEARCHES and s != stat]
    period = "all time" if not days else "last %d days" % days
    print("Share my score. Only these numbers are sent, as a public GitHub issue under your account:\n")
    print("  model:     %s" % stat["model"])
    print("  searches:  %d" % stat["searches"])
    print("  smuggled:  %s%%" % stat["smuggled_pct"])
    print("  period:    %s" % period)
    print("  version:   %s\n" % stat["version"])
    print("Your queries, prompts and answers never leave your machine.")
    if others and not model:
        print("Other models you can share instead: %s (use --model NAME)" % ", ".join(others))
    url = share_url(stat)
    if sys.stdin.isatty() and sys.stdout.isatty() and not assume_yes:
        try:
            ok = input("\nOpen GitHub to review and post it? [y/N] ").strip().lower() in ("y", "yes")
        except EOFError:
            ok = False
        if not ok:
            print("Nothing was shared.")
            return 0
        import webbrowser
        webbrowser.open(url)
        print("Opened your browser. Nothing is posted until you click Create on GitHub.")
    print("\nReview and post it here:\n%s" % url)
    return 0


def render_summary():
    sessions = list_sessions()
    tot = smug = 0
    lines = ["| Session | Searches | Smuggled | Rate |", "|---|---|---|---|"]
    for s in sessions:
        rows = [r for r in read_log(s) if r.get("event") == "query"]
        n = len(rows)
        k = sum(1 for r in rows if r.get("verdict") == "smuggled")
        tot += n
        smug += k
        lines.append("| `%s` | %d | %d | %.0f%% |" % (s[:12], n, k, 100.0 * k / n if n else 0))
    head = ["# Customs summary", "",
            "%d sessions, %d searches, %d smuggled (%.0f%%)" % (
                len(sessions), tot, smug, 100.0 * smug / tot if tot else 0), ""]
    return "\n".join(head + lines) + "\n"


# --------------------------------------------------------------------------
# Install
# --------------------------------------------------------------------------

PLUGIN_COMMAND = 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/run.sh" hook'


def hook_config(handler):
    """Hook groups for settings.json. handler: the command fields of each hook."""
    def h(timeout):
        return dict(handler, type="command", timeout=timeout)
    return {
        "PreToolUse": [{"matcher": HOOK_MATCHER, "hooks": [h(10)]}],
        "UserPromptSubmit": [{"hooks": [h(10)]}],
        "SessionEnd": [{"hooks": [h(5)]}],
    }


def exec_handler(python=None, script=None):
    """Exec form: run Python directly, no shell. Works in Git Bash, PowerShell
    and sh alike, and does not depend on "python3" vs "python" vs "py"."""
    python = python or sys.executable
    script = script or os.path.realpath(__file__)
    if os.name == "nt":
        python, script = python.replace("\\", "/"), script.replace("\\", "/")
    return {"command": python, "args": [script, "hook"]}


def _is_ours(group):
    """A hook group that runs this script (or its earlier name, blindfold.py).

    Matched on the script's file name, not on the word "customs" anywhere:
    install and uninstall remove what this matches, and another tool's hook
    must never be removed by accident."""
    for h in group.get("hooks", []):
        parts = [str(h.get("command", ""))] + [str(a) for a in h.get("args", [])]
        for part in parts:
            for token in re.split(r"[\s\"']+", part):
                if re.split(r"[\\/]", token)[-1] in ("customs.py", "blindfold.py"):
                    return True
    return False


def settings_path(project):
    if project:
        return os.path.join(os.path.abspath(project), ".claude", "settings.json")
    return os.path.join(os.path.expanduser("~"), ".claude", "settings.json")


def install(project=None, uninstall=False):
    sp = settings_path(project)
    settings = read_json(sp, None)
    if settings is None:
        if os.path.exists(sp):
            print("Could not parse %s; fix it and retry." % sp, file=sys.stderr)
            return 1
        settings = {}
    hooks = settings.setdefault("hooks", {})
    for event in list(hooks):
        hooks[event] = [g for g in hooks[event] if not _is_ours(g)]
        if not hooks[event]:
            del hooks[event]
    if not uninstall:
        for event, groups in hook_config(exec_handler()).items():
            hooks.setdefault(event, []).extend(groups)
    if not hooks:
        settings.pop("hooks", None)
    if os.path.exists(sp):
        with open(sp, encoding="utf-8") as f, open(sp + ".customs-backup", "w", encoding="utf-8") as b:
            b.write(f.read())
    write_json(sp, settings, indent=2)
    print("Customs %s %s" % ("removed from" if uninstall else "installed in", sp))
    if not uninstall:
        print("Mode: %s (change with: customs mode block)" % load_config()["mode"])
        print("Restart Claude Code to load it. Every web search is now checked before it goes out.")
    return 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

USAGE = __doc__.split("Usage:")[1]


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles
        except (AttributeError, ValueError):
            pass
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("Customs %s: catch search smuggling in AI research agents.\n\nUsage:%s" % (__version__, USAGE))
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "hook":
        return run_hook()
    if cmd == "--version":
        print(__version__)
        return 0
    if cmd == "check":
        context, act_on, words, as_json, verbose = "", load_config()["act_on"], [], False, False
        it = iter(args)
        for a in it:
            if a in ("-c", "--context"):
                context += " " + next(it, "")
            elif a == "--strict":
                act_on = CATEGORIES
            elif a == "--json":
                as_json = True
            elif a in ("-v", "--verbose"):
                verbose = True
            else:
                words.append(a)
        query = " ".join(words) or sys.stdin.read().strip()
        res = check(query, context, act_on)
        if as_json:
            print(json.dumps(res, ensure_ascii=not can_unicode()))
        else:
            print(render_check(res, use_color(), can_unicode(), notes=verbose))
        return 1 if res["verdict"] == "held" else 0
    if cmd == "demo":
        print(render_demo(use_color(), can_unicode()))
        return 0
    if cmd == "report":
        days, ascii_only, target = 7, False, None
        do_share, share_model, assume_yes, as_md = False, None, False, False
        it = iter(args)
        for a in it:
            if a == "--days":
                days = int(next(it, "7"))
            elif a == "--all":
                days = None
            elif a == "--ascii":
                ascii_only = True
            elif a == "--sessions":
                print(render_summary())
                return 0
            elif a == "--share":
                do_share = True
            elif a == "--model":
                share_model = next(it, None)
            elif a == "--yes":
                assume_yes = True
            elif a == "--md":
                as_md = True
            else:
                target = a
        if do_share:
            return share(days, share_model, assume_yes)
        if as_md and not target:
            target = "--last"
        if target:  # one session's full receipt
            sessions = list_sessions()
            if not sessions:
                print("No sessions logged yet in %s" % path("logs"))
                return 0
            sid = sessions[-1] if target == "--last" else target
            print(render_report(sid) if as_md else render_session(sid, use_color(), can_unicode()))
            return 0
        if not can_unicode():
            ascii_only = True
        print(render_card(days, ascii_only, use_color()))
        return 0
    if cmd == "mode":
        cfg = read_json(path("config.json"), {})
        for a in args:
            if a in MODES:
                cfg["mode"] = a
            elif a in ("--strict", "--no-strict"):
                cfg["strict"] = a == "--strict"
            elif a.startswith("--act-on="):
                cats = _parse_act_on(a.split("=", 1)[1])
                if not cats:
                    print("Categories: %s" % ", ".join(CATEGORIES), file=sys.stderr)
                    return 2
                cfg["act_on"] = list(cats)
            else:
                print("Unknown mode %r. Choose one of: %s" % (a, ", ".join(MODES)), file=sys.stderr)
                return 2
        if args:
            write_json(path("config.json"), cfg)
        eff = load_config()
        print("mode: %s  acts on: %s%s" % (eff["mode"], ",".join(eff["act_on"]),
              "  (CUSTOMS_MODE overrides the config file)" if os.environ.get("CUSTOMS_MODE") else ""))
        return 0
    if cmd in ("install", "uninstall"):
        project = None
        if "--project" in args:
            i = args.index("--project")
            project = args[i + 1] if i + 1 < len(args) else "."
        return install(project, uninstall=(cmd == "uninstall"))
    print("Unknown command %r. Run with --help." % cmd, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
