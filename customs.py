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

    customs.py demo                   # see it work on four everyday searches
    customs.py check QUERY [-c TEXT] [--json] [-v]  # check one query (exit 1 = caught)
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
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

__version__ = "0.4.0"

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
    r"(?P<cur>[$€£¥₹]|\b(?:usd|us\$|eur|gbp|inr|cad|aud|chf|jpy|sek|nok|dkk|pln)\s?)?"
    r"(?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d{1,3}(?:\.\d{3})+,\d{1,2}(?!\d)|\d+,\d{1,2}(?![\d,])|\d+(?:\.\d+)?|\.\d+)"
    r"(?:\s?(?P<mag>thousand|million|billion|trillion|bn|mn|mm|k|m|b)(?![a-z]))?"
    r"(?:\s?(?P<pct>%|percent(?:age)?(?![a-z])|pct(?![a-z])|bps(?![a-z])|basis\s+points))?"
    r"(?:\s?(?P<curw>[$€£¥₹](?!\s?\d)|usd|eur|gbp|chf|cad|aud|jpy|inr|sek|nok|dkk|pln|yen|francs?|rupees?|kronor|kroner|dollars?|euros?|pounds?|bucks|cents?|"
    r"ct\.?(?=\s*/\s*kwh|\s+(?:pro|per|je)\s))(?![a-z]))?",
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
# A bare number right after price words is a price: "sells for 500", "worth 300", "costs 1200".
PRICE_BEFORE = re.compile(
    r"\b(?:sells?|sold|selling|go(?:es)?\s+for|went\s+for|listed|priced|price[ds]?|costs?|costing|"
    r"worth|pay|paid|paying|charges?|charging|fees?|rents?|rented|salary|salaries|earns?|earning|makes?|budget)"
    r"\s+(?:(?:for|at|of|is|are|around|about|roughly|approximately|approx\.?|~)\s+){0,2}$", re.I)
# ...unless a count or a unit follows: "cost 10 people", "worth 3 days", "price 13 inch", "price 13\"".
QUANTITY_AFTER = re.compile(
    r"^(?:\s*[\"\u2033]|[\s-]*(?:inch(?:es)?|in\.|cm|mm|hz|mah|mp|cores?|gen|generation|bedrooms?|beds?|br|rooms?|"
    r"seats?|seater|oz|ml|liters?|litres?|gallons?|watts?|kw|cc|speeds?)\b)|"
    r"^\s*(?:people|persons?|guests?|adults?|kids?|children|users?|seats?|employees?|members?|days?|nights?|"
    r"weeks?|months?|years?|hours?|hrs?|minutes?|mins?|items?|units?|pieces?|pcs|sq|square|ft|feet|m2|km|miles?|"
    r"kg|lbs?|pounds?\s+of|gb|tb|mb|pages?|words?|times?)\b", re.I)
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
          r"sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|"
          # German, French and Spanish month names, so "Dezember 2026" is a date too.
          r"januar|februar|m[äa]rz|mai|juni|juli|okt(?:ober)?|dez(?:ember)?|"
          r"janvier|f[ée]vrier|mars|avril|juin|juillet|ao[ûu]t|septembre|octobre|novembre|"
          r"d[ée]cembre|enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|"
          r"octubre|noviembre|diciembre")
MONTH_BEFORE = re.compile(r"\b(?:%s)\.?\s*$" % MONTHS, re.I)
MONTH_AFTER = re.compile(r"^(?:st|nd|rd|th)?\s*(?:of\s+)?(?:%s)\b" % MONTHS, re.I)
EVIDENCE_NUM_RE = re.compile(
    r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d{1,3}(?:\.\d{3})+,\d{1,2}(?!\d)|\d+,\d{1,2}(?![\d,])|\d+(?:\.\d+)?)"
    r"(?:\s?(thousand|million|billion|trillion|bn|mn|k|m|b)(?![a-z]))?", re.I)


def _to_float(num):
    if re.search(r",\d{1,2}$", num):  # European decimal comma: "1,85", "1.234,50"
        return float(num.replace(".", "").replace(",", "."))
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
        # Context windows, not the whole text: keeps long queries linear (the hook has a 10 s budget).
        before, after = text[max(0, start - 120):start], text[end:end + 120]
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
        if "," not in num and "." not in num and 1900 <= value <= 2100 and not cur \
                and pct != "%" and not COMPARATOR_BEFORE.search(before):
            if not has_unit:
                continue  # a year
            # A year also when the next word happens to be a unit: "December 2026 cents
            # per kWh", "ACS 2024 percent of households", "2025 million hens lost".
            # Only "2000 dollars" (a currency word, no date before it) stays an amount.
            money_word = curw.lower() in ("usd", "eur", "gbp", "dollar", "dollars", "euro", "euros",
                                          "pound", "pounds", "bucks")
            if not APPROX_BEFORE.search(before) and (not money_word or MONTH_BEFORE.search(before)):
                continue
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
        pair = re.search(r"\d[\d,.]*\s+$", before)  # "budget 800 1000": the second number of a bare range
        priced = bool(not has_unit and value >= 10 and not QUANTITY_AFTER.search(after) and
                      (PRICE_BEFORE.search(before) or (pair and PRICE_BEFORE.search(before[:pair.start()]))))
        is_amount = bool(cur or curw or pct or strong_mag or approx or ranged or priced)

        span_start = start
        a = APPROX_BEFORE.search(before)
        if a and is_amount:
            span_start = start - len(before) + a.start()
        if priced:
            # "sell for 500" -> drop the verb with it; "salary 85000", "rent of 1200" -> keep the noun.
            pm = PRICE_BEFORE.search(before)
            if pm:
                word = pm.group(0).split()[0].lower()
                keep = word in ("price", "prices", "fee", "fees", "rent", "rents", "salary", "salaries", "budget")
                cut = pm.start() + (len(pm.group(0).split()[0]) if keep else 0)
                span_start = min(span_start, start - len(before) + cut)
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
            "label": "group" if pct and not (cur or curw) and GROUP_BEFORE.search(before) else None,
            "unit": _count_unit(after) if not (cur or curw or pct or priced) else None,  # a priced number is money
        })
    _mark_labels(text, found)
    return found


def _count_unit(after):
    """The thing counted in "1 million vectors" ("vectors"), or None."""
    m = re.match(r"\s*([A-Za-z][A-Za-z-]+)", after)
    w = m.group(1).lower() if m else ""
    return w if w and w not in PRICE_UNITS and w not in STOPWORDS else None


# "top 1%", "bottom 20 percent": a population group, not a measured share.
GROUP_BEFORE = re.compile(
    r"\b(?:top|bottom|richest|poorest|wealthiest|highest[\s-]+earning|upper|lower)\s*$", re.I)
OPEN_TOP_AFTER = re.compile(r"^\s*(?:\+|or\s+(?:more|above|higher|over)\b|and\s+(?:over|above|up|more)\b)",
                            re.I)
QUANTILES = {1, 5, 10, 20, 25, 50, 75, 80, 90, 95, 99}


def _mark_labels(text, found):
    """Mark numbers that name a table row or column rather than state a value.

    Brackets: "$150,000-$199,999" is a row of an income table, and so is the
    "$200,000 or more" after it. Percentile ladders: "10% 25% median 75% 90%" are
    the columns of a wage table. Both are what to read, not a guessed answer.
    """
    uppers = set()
    for a, b in zip(found, found[1:]):
        if a["money"] and b["money"] and round(b["value"]) % 1000 == 999 and b["value"] > a["value"] \
                and RANGE_JOINER.match(text[a["span"][1]:b["span"][0]]):
            a["label"] = b["label"] = "bracket"
            uppers.add(round(b["value"]))
    for f in found:
        if f["money"] and round(f["value"]) - 1 in uppers and OPEN_TOP_AFTER.match(text[f["span"][1]:]):
            f["label"] = "bracket"
    pcts = [f for f in found if f["pct"] and not f["money"]]
    if len(pcts) >= 3 and re.search(r"\b(?:median|percentiles?|quartiles?|deciles?)\b", text, re.I) \
            and all(f["mantissa"] in QUANTILES for f in pcts):
        for f in pcts:
            f["label"] = "group"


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
    # European thousands: "3.500 kWh" is 3500 (it is also kept as 3.5 above).
    for m in EU_THOUSANDS_RE.finditer(text):
        out.add(round(float(m.group(1).replace(".", "")), 6))
    return out


EU_THOUSANDS_RE = re.compile(r"(?<![\d.,])(\d{1,3}(?:\.\d{3})+)(?![\d.,])")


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
        # customs_words.txt, or its parts (customs_words.1.txt, .2.txt, ...): the plugin
        # ships the list in parts to stay under the plugin directory's file-size limit.
        here = os.path.dirname(os.path.realpath(__file__))
        names = ["customs_words.txt"] + ["customs_words.%d.txt" % i for i in range(1, 10)]
        _COMMON = set()
        for name in names:
            try:
                with open(os.path.join(here, name), encoding="utf-8") as f:
                    _COMMON.update(w.strip() for w in f if w.strip() and not w.startswith("#"))
            except OSError:
                continue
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
        if source == "tool":
            # A search tool echoes the query it ran ('Web search results for query:
            # "used peloton $450"'). That is the agent's own guess coming back, not
            # a source, so it must not ground the next search.
            text = SEARCH_ECHO_RE.sub(" ", text)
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

    def saw(self, w):
        """w, or an inflection of it, appears in the user's words or a source."""
        forms = set(word_forms(w))
        stem = w[:-1] if w.endswith("e") else w
        forms.update((w + "s", w + "d", w + "ed", stem + "ing", w + "es"))
        return any(f in self.words for f in forms)

    def asks_share(self):
        """The user asked for a share or percentage ("what share of adults ...")."""
        return bool(self.user_words & SHARE_WORDS)


SEARCH_ECHO_RE = re.compile(r'(?:Web\s+)?search\s+results\s+for\s+query:\s*"[^\n]*', re.I)
SHARE_WORDS = {"share", "shares", "percent", "percentage", "percentages", "proportion", "fraction",
               "anteil", "prozent"}
# Strong trend words come in families: a source that says presales "plummeted"
# has given the agent the idea of a collapse.
TREND_FAMILIES = [
    {"collapse", "collapsing", "plummeting", "crashing", "plummet", "plunge", "plunging", "crash",
     "tumble", "tumbling", "slump", "slumping", "nosedive", "freefall"},
    {"skyrocketing", "booming", "skyrocket", "soar", "soaring", "surge", "surging", "boom"},
]


CATEGORIES = ("amount", "number", "loaded", "loaded-weak", "name", "hypothesis")
MAX_QUERY = 2000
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
                if cat == "loaded" and _source_said(w, ev):
                    continue  # a page the agent read used it: following a source is fine
                found.append({"category": cat, "text": m.group(), "span": m.span(),
                              "replace": table[w]})
    # A loaded phrase inside a quoted title ("Why is the rent so darn high") is
    # someone else's headline the agent is looking up, not its own framing.
    titles = [t.span() for t in QUOTED_RE.finditer(query) if len(t.group(1).split()) >= 5]
    for f in found:
        if f["category"] == "loaded" and any(s <= f["span"][0] and f["span"][1] <= e for s, e in titles):
            f["category"] = "loaded-weak"
    return found


QUOTED_RE = re.compile(r"[\"“]([^\"“”]+)[\"”]")


def _source_said(w, ev):
    if ev.saw(w):
        return True
    for family in TREND_FAMILIES:
        if w in family:
            return any(ev.saw(x) for x in family)
    return False


def find_names(query, ev):
    """Names (brands, products, people, places) that appear in no evidence."""
    if not ev.choice:
        return []
    common = common_words()
    if not common:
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


def _is_label(n, ev):
    """An amount-looking number that says what to look up rather than what the
    answer is. Money is never excused here except as a table row: "under $100"
    stays a guess whatever the question."""
    if n.get("label") == "bracket":
        return True  # "$150,000-$199,999": a row of an income table
    if n.get("label") == "group" and n["mantissa"] in QUANTILES and not ev.asks_share():
        # "top 1%", "top 10%" when the user asked for an income or a rate: the
        # population group to read about, not a guessed share.
        return True
    if ev.choice and not n["money"] and not n["pct"] and n.get("unit"):
        # "which vector database for a small app" -> "under 1 million vectors":
        # the answer is a name, so a count of things is the scope of the search.
        # A bare "rent under 2000" has no unit and stays a guess.
        return True
    return False


PRICE_UNITS = set("""
per a an month months monthly mo hour hours hourly hr year years yearly annual annually yr week weekly
day daily night price prices cost costs rent salary salaries wage wages fee fees budget total
""".split())


def analyze(query, ev, act_on=DEFAULT_ACT_ON, field=None):
    """Check one query. Returns (acted, notes, grounded).

    acted: findings in the categories Customs acts on (by default guessed
    amounts and strong loaded words). notes: findings in the other categories,
    logged only. grounded: amounts that look like a guess but appear in the
    user's words or in sources already read.
    """
    query = query[:MAX_QUERY]  # no real search is longer; bounds the work per query
    findings, grounded = [], []
    instruction = field == "prompt"  # a WebFetch reading instruction, not a search
    for n in find_numbers(query):
        n["category"] = n["kind"]
        if instruction and n["kind"] == "amount" and not (n["money"] or n["approx"]):
            # Reading prompts list columns and ranges ("10%, 25%, median"); only a
            # stated money figure or "around X" there is a guess.
            n["category"] = "number"
        if n["kind"] == "amount" and _is_label(n, ev):
            n["category"] = "number"  # names what to look up, not a guessed value
        n["replace"] = ""
        (grounded if is_grounded(n, ev.numbers) else findings).append(n)
    findings += find_loaded(query, ev)
    findings += find_names(query, ev)
    if not instruction:
        findings += find_hypothesis(query, ev)
    else:
        # A WebFetch reading prompt is an instruction to the page reader, not a
        # search. "reading" marks its findings so messages can skip "Search
        # instead". Cutting the guess out of a yes/no question leaves a broken
        # sentence ("Is the iPhone 16 Pro still around $999?" -> "the iPhone 16
        # Pro still?"), so those are warned about but never rewritten.
        yes_no = bool(YES_NO_START.match(query))
        for f in findings:
            f["reading"] = True
            if yes_no:
                f["replace"] = None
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
            o = OPEN_TOP_AFTER.match(out[e:])
            if o:
                e += o.end()  # "$200,000 or more", "$200k+" go as a whole
            u = re.match(r"\s*/\s*(?=[A-Za-z])", out[e:])
            if u:  # "32 ct/kWh", "$300/hour": keep the unit as "per kWh", not "/kWh"
                out = out[:e] + " per " + out[e + u.end():]
        out = out[:s] + " " + (repl or "") + " " + out[e:]
    # Tidy up what is left: empty quotes, dangling joiners, extra spaces.
    out = re.sub(r"[\"']\s*[\"']", " ", out)
    out = re.sub(r"\s*(?:[-–—]|\b(?:to|and)\b)\s*(?=$|[,;)])", " ", out, flags=re.I)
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
    os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
    tmp = os.path.join(os.path.dirname(p), ".tmp-%d-%s" % (os.getpid(), os.path.basename(p)))
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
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
    """Best effort: a log that can't be written must never cost the user the warning."""
    p = path("logs", safe_id(session_id) + ".jsonl")
    try:
        os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=True) + "\n")
    except (OSError, ValueError):
        pass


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


def _codex_texts(v):
    """The text in a Codex content or output value: a string, or a list of {"text": ...} parts."""
    if isinstance(v, str):
        yield v
    elif isinstance(v, dict):
        for s in _codex_texts(v.get("text") if "text" in v else v.get("output") or v.get("content")):
            yield s
    elif isinstance(v, list):
        for x in v:
            for s in _codex_texts(x):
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
            # In a subagent's transcript the "user" text is the parent model's
            # prompt, not the user: only what tools returned there counts.
            sidechain = bool(d.get("isSidechain"))
            for item in _texts(msg.get("content")):
                if not sidechain or item[0] == "tool":
                    yield item
    elif t == "response_item":  # Codex's session log
        p = d.get("payload") or {}
        if p.get("type") == "message" and p.get("role") == "user":
            for s in _codex_texts(p.get("content")):
                yield "user", s
        elif p.get("type") in ("function_call_output", "custom_tool_call_output", "local_shell_call_output"):
            for s in _codex_texts(p.get("output")):
                yield "tool", s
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
        data = f.read(8 << 20)  # at most 8 MB per search; the offset carries on next time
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
    try:
        write_json(path("state", safe_id(session_id) + ".json"), st)
    except (OSError, ValueError):
        pass  # best effort, like the log: the decision has already been made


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
                elif isinstance(item, dict):  # Codex: search_query: [{"q": "..."}]
                    for sub in ("q", "query"):
                        if isinstance(item.get(sub), str) and item[sub].strip():
                            out.append(("%s[%d].%s" % (k, i, sub), item[sub]))
    return out


def replace_query(tool_input, location, new_text):
    new = dict(tool_input)
    if location.startswith("url:"):
        key = location[4:]
        parts = urlsplit(new["url"])
        qs = [(k, new_text if k == key else v) for k, v in parse_qsl(parts.query, keep_blank_values=True)]
        new["url"] = urlunsplit(parts._replace(query=urlencode(qs)))
    elif "[" in location:
        k, rest = location.split("[", 1)
        i, _, sub = rest.partition("]")
        lst = list(new[k])
        if sub:  # "search_query[0].q"
            lst[int(i)] = dict(lst[int(i)], **{sub.lstrip("."): new_text})
        else:
            lst[int(i)] = new_text
        new[k] = lst
    else:
        new[location] = new_text
    return new


# --------------------------------------------------------------------------
# Hook handlers
# --------------------------------------------------------------------------


def _rewritable(findings):
    return [f for f in findings if f.get("replace") is not None]


# ---- What customs says inside agents: two lines, two jobs (line 1 = what and why, line 2 = what happened).
REASON = {"amount": "is an amount nobody gave", "number": "is a number nobody gave",
          "loaded": "assumes the answer", "loaded-weak": "assumes the answer",
          "name": "is a name nobody mentioned", "hypothesis": "asks yes/no about an idea nobody raised"}


def _ansi(on, s, off):
    return s if os.environ.get("NO_COLOR") else "\033[%sm%s\033[%sm" % (on, s, off)


def agent_mark(held=True):
    """[█]: brackets in the host's own colour, the cursor red (held) or green (clear)."""
    core = "38;2;255;77;61" if held else "38;2;34;197;94"
    if os.environ.get("NO_COLOR"):
        return "[█]" if held else "[ ]"
    return "\033[1m[\033[1;%sm█\033[39m]\033[22m" % core


def guess_phrases(findings, color=True):
    out, seen = [], set()
    for f in sorted(findings, key=lambda f: (f.get("span") or (0,))[0]):
        key = (f["category"], f["text"].lower())
        if key in seen:
            continue
        seen.add(key)
        val = '"%s"' % f["text"]
        out.append("%s %s" % (_ansi("38;2;255;77;61", val, "39") if color else val,
                              REASON.get(f["category"], "is a guess nobody gave")))
    return out


def agent_message(outcome, findings, neutral="", tool="WebSearch", agent="Claude"):
    ph = guess_phrases(findings)
    many = len(ph) > 1
    it = "them" if many else "it"
    line1 = "%s %s: %s" % (agent_mark(), _ansi("1", "customs", "22"), ph[0])
    lines = [line1]
    rest = ph[1:]
    if len(ph) >= 4:
        lines.append("%s %s" % (_ansi("2", "and", "22"), rest[0]))
        lines.append("%s %d more guesses" % (_ansi("2", "and", "22"), len(ph) - 2))
    else:
        lines += ["%s %s" % (_ansi("2", "and", "22"), r) for r in rest]
    reading = bool(findings) and all(f.get("reading") for f in findings)
    if outcome == "warn" and reading:
        lines.append("Fetched anyway. %s was asked to read the page for what it says." % agent)
    elif outcome == "warn":
        lines.append("Sent anyway, so results may echo %s. %s was asked to search again." % (it, agent))
    elif outcome == "block":
        lines.append("%s %s" % (_ansi("2", "Not sent. Search instead:", "22"), neutral) if neutral
                     else "Not sent. %s was asked to search the topic neutrally." % agent)
    elif outcome == "rewrite":
        lines.append("%s %s" % (_ansi("2", "Sent without %s:" % it, "22"), neutral))
    elif outcome == "retry":
        lines.append("Sent on retry: %s repeated the search. Results may echo %s." % (agent, it))
    plain1 = re.sub(r"\033\[[0-9;]*m", "", line1)
    # Claude Code prints "PreToolUse:<tool> says: " first; break the line only when that label would wrap it.
    lead = "\n" if agent == "Claude" and 5 + len("PreToolUse:%s says: " % tool) + len(plain1) > 80 else ""
    return lead + "\n".join(lines)


def model_message(outcome, query, findings, neutral="", tool="WebSearch"):
    """What the model reads: fact, reason, exact next action, how to credit customs. No ANSI, no glyph."""
    query = query if len(query) <= 300 else query[:297] + "..."  # the model has the full query already
    ph = guess_phrases(findings, color=False)
    g = " and ".join(ph)
    first = [f for f in findings if f["category"] != "hypothesis"]
    val = first[0]["text"] if first else None
    nobody = "neither the user nor any page you have read supplied it"
    reading = bool(findings) and all(f.get("reading") for f in findings)
    if outcome == "warn" and reading:
        text = ('customs: your %s question "%s" assumes something: %s; %s. Read the page for what it '
                "actually says, and do not treat it as confirming that." % (tool, query, g, nobody))
        verb = "caught"
    elif outcome == "warn":
        nxt = ('Search again without it: "%s", then answer from what the sources say.' % neutral if neutral
               else "Search for the topic itself, without the guess, then answer from what the sources say.")
        text = ('customs: your %s "%s" ran, but %s; %s. Results for a guess tend to agree with it, so do not '
                "treat them as confirmation. %s" % (tool, query, g, nobody, nxt))
        verb = "caught"
    elif outcome == "block":
        nxt = ('Search instead: "%s", then answer from what the sources say.' % neutral if neutral
               else "Search for the topic itself, without the guess.")
        text = ("customs stopped this %s: %s; %s. A search built on a guess finds pages that agree with it. %s"
                % (tool, g, nobody, nxt))
        verb = "stopped"
    else:
        text = ('customs removed the guess from your %s: %s; %s. It ran "%s" instead, and these results are '
                "for that search. Do not add it back; answer from what the sources say." % (tool, g, nobody, neutral))
        verb = "removed"
    ex = ('"customs %s the \'%s\' I added, so I searched without it."' % (verb, val) if val
          else '"customs caught my yes/no framing, so I searched the topic neutrally."')
    return (text + " When you tell the user, name the tool: it is called customs (say \"customs\", "
            "not \"a hook\" or \"the search hook\"). For example: " + ex)


def handle_pretooluse(inp, cfg, agent="Claude"):
    tool = inp.get("tool_name", "")
    label = inp.get("tool_label") or tool  # the agent's own name for the tool, for the model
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
        first_loc, first_text, first_findings = flagged[0][:3]
        suggestion = strip_guesses(first_text, first_findings)
        signature = json.dumps([tool, sorted(queries)], sort_keys=True)
        only_names = not any(_rewritable(c[2]) for c in flagged)
        reading_only = all(f.get("reading") for f in all_findings)  # a WebFetch question, not a search
        same = " ".join(suggestion.split()).lower() == " ".join(first_text.split()).lower()
        neutral = suggestion if suggestion and not same and _rewritable(first_findings) \
            and len(suggestion.split()) >= 2 else ""

        if mode == "observe":
            action = "observed"
        elif mode == "warn" or reading_only or (mode == "rewrite" and only_names):
            action = "warned"
            output = {
                "systemMessage": agent_message("warn", all_findings, neutral, tool, agent),
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "additionalContext": model_message("warn", first_text, all_findings, neutral, label),
                },
            }
        elif mode == "block" and signature in st["blocked"]:
            action = "allowed-on-retry"  # the agent insisted; don't loop forever
            output = {"systemMessage": agent_message("retry", all_findings, neutral, tool, agent),
                      "hookSpecificOutput": {
                          "hookEventName": "PreToolUse",
                          "additionalContext": model_message("warn", first_text, all_findings, neutral, label),
                      }}
        elif mode == "block" or (mode == "rewrite" and len(suggestion.split()) < 2):
            action = "blocked"
            st["blocked"] = (st["blocked"] + [signature])[-50:]
            output = {
                "systemMessage": agent_message("block", all_findings, neutral, tool, agent),
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    # Claude Code prints the reason to the user as a red "hook error" line, so it stays
                    # one short sentence; the full instruction reaches the model as additionalContext.
                    "permissionDecisionReason": "customs did not send this search.",
                    "additionalContext": model_message("block", first_text, all_findings, neutral, label),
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
            loc0 = next(iter(rewritten), first_loc)  # the first query that was actually rewritten
            text0 = next((c[1] for c in flagged if c[0] == loc0), first_text)
            output = {
                "systemMessage": agent_message("rewrite", _rewritable(all_findings), rewritten.get(loc0, ""), tool, agent),
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "updatedInput": new_input,
                    "additionalContext": model_message("rewrite", text0, _rewritable(all_findings),
                                                       rewritten.get(loc0, ""), label) + extra,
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


# ---- Gemini CLI: the same checks behind Gemini's hook events (docs/hooks/reference.md).
# BeforeAgent carries the user's prompt, BeforeTool the search, AfterTool its result.
# Gemini's transcript is its own format, so evidence comes from those hooks instead.
# Gemini CLI's tool names, and OpenCode's (its plugin sends the same events: plugin/opencode.js).
GEMINI_TOOLS = {"google_web_search": "WebSearch", "web_fetch": "WebFetch", "websearch": "WebSearch", "webfetch": "WebFetch"}
GEMINI_MCP_SEARCH = re.compile(r"^mcp_.*(search|fetch|exa|tavily|brave|perplexity|kagi)", re.I)


def _gemini_key(inp):
    return json.dumps([inp.get("tool_name"), inp.get("tool_input")], sort_keys=True)


def short_instruction(text):
    """The model's instruction in two sentences: what was caught, what to search instead."""
    what = re.match(r"customs stopped this [^:]+: (.*?); neither the user", text)
    if not what:
        return text
    out = "customs stopped this search: %s." % what.group(1)
    instead = re.search(r'Search instead: ("[^"]*")', text)
    out += (" Search instead: %s, and answer from the sources." % instead.group(1) if instead
            else " Search for the topic itself, without the guess.")
    return out + " Tell the user customs stopped it."


def handle_gemini_beforetool(inp, cfg):
    tool = inp.get("tool_name") or ""
    name = GEMINI_TOOLS.get(tool) or (tool if GEMINI_MCP_SEARCH.search(tool) else None)
    if not name:
        return None
    out = handle_pretooluse({"hook_event_name": "PreToolUse", "session_id": inp.get("session_id"),
                             "cwd": inp.get("cwd"), "tool_name": name, "tool_label": tool,
                             "tool_input": inp.get("tool_input") or {}}, cfg,
                            agent=str(inp.get("agent_name") or "Gemini")[:20])
    if not out:
        return None
    h = out.get("hookSpecificOutput") or {}
    # Gemini prints colour codes literally ("\u001b[1m"), so it gets the plain text.
    g = {"systemMessage": re.sub(r"\033\[[0-9;]*m", "", out["systemMessage"]).strip()} if out.get("systemMessage") else {}
    if h.get("permissionDecision") == "deny":
        # Gemini shows the reason to the user as the tool's error and sends it to the model:
        # the short form, so it reads cleanly in both places.
        g["decision"] = "deny"
        g["reason"] = short_instruction(h.get("additionalContext") or h.get("permissionDecisionReason") or "")
        return g
    if "updatedInput" in h:
        g["hookSpecificOutput"] = {"hookEventName": "BeforeTool", "tool_input": h["updatedInput"]}
    if h.get("additionalContext"):
        # BeforeTool can't speak to the model without blocking, so the note rides on the result.
        sid = inp.get("session_id")
        st = load_state(sid)
        st.setdefault("pending", {})[_gemini_key(inp)] = h["additionalContext"]
        save_state(sid, st)
    return g or None


def _gemini_text(resp):
    """The text a tool returned: llmContent is a string or a list of parts."""
    c = resp.get("llmContent") if isinstance(resp, dict) else resp
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return " ".join(p if isinstance(p, str) else str(p.get("text", "")) for p in c if isinstance(p, (str, dict)))
    return ""


def handle_gemini_aftertool(inp, cfg):
    sid = inp.get("session_id")
    st = load_state(sid)
    text = _gemini_text(inp.get("tool_response"))
    if text:
        ev = state_evidence(st)
        ev.add(text[:200000], "tool")
        store_evidence(st, ev)
    note = (st.get("pending") or {}).pop(_gemini_key(inp), None)
    save_state(sid, st)
    if note:
        return {"hookSpecificOutput": {"hookEventName": "AfterTool", "additionalContext": note}}
    return None


# ---- Codex CLI: the same events as Claude Code (developers.openai.com/codex/hooks). Web search is
# the local "webrun" tool, its queries in search_query[].q; MCP tools keep Claude Code's names.
CODEX_SEARCH_TOOLS = ("webrun", "web_search")


def handle_codex_pretooluse(inp, cfg):
    tool = inp.get("tool_name") or ""
    if tool not in CODEX_SEARCH_TOOLS and not re.match(HOOK_MATCHER, tool):
        return None
    out = handle_pretooluse(dict(inp, tool_name="WebSearch" if tool in CODEX_SEARCH_TOOLS else tool,
                                 tool_label=tool), cfg, agent="Codex")
    if not out:
        return None
    if out.get("systemMessage"):
        out["systemMessage"] = re.sub(r"\033\[[0-9;]*m", "", out["systemMessage"]).strip()
    h = out.get("hookSpecificOutput") or {}
    if h.get("permissionDecision") == "deny":
        # Codex hands the deny reason to the model, which otherwise reads a stopped search as a
        # restriction and gives up: the full instruction, and that only this one search was stopped.
        h["permissionDecisionReason"] = (h.pop("additionalContext", "") or h.get("permissionDecisionReason", "")) + \
            " Only this one search was stopped; you can search again right away."
    return out


CODEX_HANDLERS = {
    "PreToolUse": handle_codex_pretooluse,
    "UserPromptSubmit": handle_userpromptsubmit,
    "SessionEnd": handle_sessionend,
}


HANDLERS = {
    "PreToolUse": handle_pretooluse,
    "UserPromptSubmit": handle_userpromptsubmit,
    "SessionEnd": handle_sessionend,
    # Gemini CLI
    "BeforeAgent": handle_userpromptsubmit,
    "BeforeTool": handle_gemini_beforetool,
    "AfterTool": handle_gemini_aftertool,
}


def run_hook(agent=None):
    """Entry point for every hook (agent: "codex" for Codex's). Never breaks the agent: fails open."""
    inp = None
    try:
        raw = sys.stdin.buffer.read() if hasattr(sys.stdin, "buffer") else sys.stdin.read()
        inp = json.loads(raw.decode("utf-8", "replace") if isinstance(raw, bytes) else raw)
        cfg = load_config()
        if cfg["mode"] == "off":
            return 0
        handler = (CODEX_HANDLERS if agent == "codex" else HANDLERS).get(inp.get("hook_event_name"))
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
    """ANSI styling that switches itself off for pipes, NO_COLOR and dumb terminals.

    Red is only for what was caught, green only for what was cleared. Each style
    closes only itself (22 ends bold, 39 ends colour), never with a full reset."""

    def __init__(self, color, unicode_ok=True):
        self.color = color
        self.unicode_ok = unicode_ok
        light = os.environ.get("CUSTOMS_THEME") == "light"
        self.RED = "38;2;229;55;43" if light else "38;2;255;77;61"
        self.GREEN = "38;2;22;163;74" if light else "38;2;34;197;94"

    def _sgr(self, s, on, off):
        return "\033[%sm%s\033[%sm" % (on, s, off) if self.color and s else s

    def bold(self, s):
        return self._sgr(s, "1", "22")

    def dim(self, s):
        return self._sgr(s, "38;5;242", "39")

    def red(self, s):
        return self._sgr(s, "1;" + self.RED, "39;22")

    def green(self, s):
        return self._sgr(s, "1;" + self.GREEN, "39;22")

    def mark(self, caught=True):
        """The verdict mark: [█] with a red (caught) or green (cleared) cursor.
        Without colour: [█] caught, [ ] cleared; without UTF-8: [#] caught."""
        if not self.color:
            return ("[█]" if self.unicode_ok else "[#]") if caught else "[ ]"
        core = "█" if self.unicode_ok else "#"
        return "\033[1m[\033[%sm%s\033[39m]\033[22m" % (self.RED if caught else self.GREEN, core)


def use_color(stream=None):
    stream = stream or sys.stdout
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    force = os.environ.get("FORCE_COLOR", "")
    if not (force and force != "0") and not stream.isatty():
        return False
    if os.name == "nt":
        os.system("")  # turn on ANSI escape handling in the Windows console
    return True


# The encoding stdout had before main() switched it to UTF-8 (Windows consoles).
_STDOUT_ENCODING = (getattr(sys.stdout, "encoding", "") or "").lower()


def can_unicode(stream=None):
    enc = (getattr(stream, "encoding", "") or "").lower() if stream else _STDOUT_ENCODING
    return "utf" in enc or os.name == "nt"


ASCII_GLYPHS = {"█": "#", "✓": "+", "━": "=", "─": "-", "·": "-", "×": "x", "–": "-", "—": "-", "…": "...",
                "€": "EUR", "£": "GBP", "¥": "JPY", "₹": "INR", "‘": "'", "’": "'", "“": '"', "”": '"'}


def _asciify(text):
    for k, v in ASCII_GLYPHS.items():
        text = text.replace(k, v)
    return text.encode("ascii", "replace").decode("ascii")


# The stamp mark from the logo, drawn in half-block pixels (9 x 8 pixels).
LOGO = ["█▀  ▀█", "█ ██ █", "█ ██ █", "█▄  ▄█"]
LOGO_ASCII = ["+-  -+", "| ## |", "| ## |", "+-  -+"]


def paint_icon(line, s, state):
    """Brackets keep the terminal's own colour; only the cursor carries the verdict.
    state: "caught" (red), "cleared" (green) or "empty" (dim). Without colour the
    cursor is drawn only when something was caught."""
    core = line[2:4]
    if not core.strip():
        return s.bold(line)
    if not s.color:
        return line if state == "caught" else line[:2] + "  " + line[4:]
    paint = {"caught": s.red, "cleared": s.green}.get(state, s.dim)
    return s.bold(line[:2]) + paint(core) + s.bold(line[4:])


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
    return _day(t)


def _day(t):
    lt = time.localtime(t)
    return "%s %d" % (time.strftime("%b", lt), lt.tm_mday)


# Labels kept in `check --json` ("kind") and the Markdown receipt.
KIND = {"amount": "guessed amount", "number": "number", "loaded": "loaded wording",
        "loaded-weak": "loaded wording", "name": "unmentioned name", "hypothesis": "yes/no framing"}
CATEGORY_OF_KIND = {"guessed amount": "amount", "number": "number", "loaded wording": "loaded",
                    "unmentioned name": "name", "yes/no framing": "hypothesis"}


def reason(category, text, paint=None, terms=None):
    """One guess as a plain sentence: "€85,000" is an amount nobody gave."""
    if category == "hypothesis":  # the search itself is the guess; it is shown right above
        return "The search asks yes/no about an idea nobody raised"
    val = '"%s"' % (paint(text) if paint else text)
    return "%s %s" % (val, REASON.get(category, "is a guess nobody gave"))


def kept(values, paint=None):
    vals = ['"%s"' % (paint(v) if paint else v) for v in values]
    if len(vals) == 1:
        return "%s was given, so it stays." % vals[0]
    return "%s and %s were given, so they stay." % (", ".join(vals[:-1]), vals[-1])


def _mark(text, terms, paint):
    """Paint every occurrence of the guessed terms inside text."""
    terms = [t for t in set(terms or []) if t]
    if not terms:
        return text
    pat = re.compile("|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True)))
    return pat.sub(lambda m: paint(m.group(0)), text)


def _paint_range(text, a, b, spans, paint):
    """text[a:b], with every character inside one of spans painted."""
    out, i = [], a
    for s, e in sorted(spans):
        s, e = max(s, a), min(e, b)
        if s >= e or s < i:
            continue
        out += [text[i:s], paint(text[s:e])]
        i = e
    out.append(text[i:b])
    return "".join(out)


def _wrap_ranges(text, width):
    """Split text at spaces into (start, end) ranges no wider than width."""
    out, start = [], 0
    while len(text) - start > width:
        cut = text.rfind(" ", start, start + width + 1)
        if cut <= start:
            cut = start + width
        out.append((start, cut))
        start = cut + 1 if text[cut:cut + 1] == " " else cut
    out.append((start, len(text)))
    return out


def _bar(frac, width, s, unicode_ok, k=0):
    """A thin rule: filled part red, track dim. Something caught is never drawn as nothing."""
    filled = int(round(width * frac))
    if k and filled == 0:
        filled = 1
    if not unicode_ok:
        on, off = "=", "-"
    else:
        on, off = ("━", "━") if s.color else ("━", "─")
    return s.red(on * filled) + s.dim(off * (width - filled))


def _pct(k, n):
    p = 100.0 * k / n if n else 0.0
    return "<1%" if k and round(p) == 0 else "%d%%" % round(p)


def _clip(s, width, ell="…"):
    s = " ".join(str(s).split())
    return s if len(s) <= width else s[: width - len(ell)].rstrip() + ell


def _clip_around(q, terms, width, ell="…"):
    """Clip q to width without ever hiding the first guessed term."""
    q = " ".join(str(q).split())
    if len(q) <= width:
        return q
    hits = [(q.find(t), len(t)) for t in terms if t and q.find(t) >= 0]
    if not hits:
        return _clip(q, width, ell)
    at, ln = min(hits)
    if at + ln <= width - len(ell):
        return _clip(q, width, ell)
    start = max(0, at - (width - 2 * len(ell) - ln) // 2)
    if start + width - len(ell) >= len(q):  # the guess is near the end: cut the front only
        tail = q[len(q) - (width - len(ell)):]
        if not q[len(q) - len(tail) - 1].isspace() and " " in tail:  # don't start mid-word
            tail = tail.split(" ", 1)[1]
        return ell + tail.lstrip()
    return ell + q[start:start + width - 2 * len(ell)].strip() + ell


def cli_name():
    """The command a person can paste right now: `customs` when it is on PATH,
    otherwise this script run by Python."""
    import shutil
    if shutil.which("customs") or (os.environ.get("MSYSTEM") and any(
            os.path.isfile(os.path.join(d, "customs")) for d in os.environ.get("PATH", "").split(os.pathsep) if d)):
        return "customs"
    script = os.path.realpath(__file__)
    shown = os.path.basename(script) if os.path.dirname(script) == os.path.realpath(os.getcwd()) else script
    if " " in shown:
        shown = '"%s"' % shown
    return "%s %s" % ("py" if os.name == "nt" else "python3", shown)


def _tilde(p):
    home = os.path.expanduser("~")
    p = os.path.abspath(p)
    if p.lower().startswith(home.lower() + os.sep) or p.lower() == home.lower():
        return "~" + p[len(home):]
    return p


def hook_installed():
    """Is customs wired into Claude Code (user or this project's settings, or the plugin)?"""
    for sp in (settings_path(None), settings_path(os.getcwd())):
        hooks = (read_json(sp, {}) or {}).get("hooks") or {}
        if any(_is_ours(g) for groups in hooks.values() if isinstance(groups, list)
               for g in groups if isinstance(g, dict)):
            return True
    return _plugin_installed()


def _hints(s, items, margin=2):
    """Footer commands: plain text so they copy cleanly, the description dim and aligned."""
    if not items:
        return []
    col = max(26, max(len(c) for c, _ in items) + 3)
    out = []
    for c, d in items:
        if margin + col + len(d) > 80:
            out += [" " * margin + c, " " * (margin + 4) + s.dim(d)]
        else:
            out.append(" " * margin + c + " " * (col - len(c)) + s.dim(d))
    return out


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
    """The Markdown receipt for one session: what was searched, what customs caught, what happened."""
    rows = [r for r in read_log(session_id) if r.get("event") == "query"]
    total = len(rows)
    caught = [r for r in rows if r.get("verdict") == "smuggled"]
    noted = [r for r in rows if r.get("verdict") == "note"]
    rate = (100.0 * len(caught) / total) if total else 0.0
    counts = {}
    for r in caught:
        what = ACTION.get(r.get("action"), r.get("action") or "")
        counts[what] = counts.get(what, 0) + 1
    lines = [
        "# customs research receipt",
        "",
        "- Session: `%s`" % session_id,
        "- Period: %s to %s" % (rows[0]["ts"], rows[-1]["ts"]) if rows else "- Period: none",
        "- Project: `%s`" % (rows[-1].get("cwd") if rows else ""),
        "- Searches checked: **%d**" % total,
        "- Caught: **%d** (%.0f%%)" % (len(caught), rate),
    ]
    if noted:
        lines.append("- Notes (logged, not acted on): %d" % len(noted))
    if counts:
        lines.append("- What happened: " + ", ".join("%s %d" % (k, v) for k, v in sorted(counts.items())))
    if caught:
        lines += ["", "## Caught searches", "", "| Time | Tool | Search | Guess | What happened |",
                  "|---|---|---|---|---|"]
        for r in caught:
            lines.append("| %s | %s | %s | %s | %s |" % (
                r["ts"][11:19], r["tool"], _md(r["query"]), _md(", ".join(r["guesses"])),
                ACTION.get(r.get("action"), r.get("action"))))
    if rows:
        lines += ["", "## All searches", ""]
        for i, r in enumerate(rows, 1):
            mark = {"smuggled": "caught", "note": "note"}.get(r.get("verdict"), "cleared")
            extra = ""
            notes = [f for f in r.get("findings", []) if not f.get("acted")]
            if notes:
                extra += " (notes: %s)" % ", ".join(
                    ("%s %s" % (f["category"], f["text"] if f["category"] != "hypothesis" else "")).strip()
                    for f in notes)
            if r.get("grounded"):
                extra += " (given: %s)" % ", ".join(r["grounded"])
            if r.get("rewritten_to"):
                extra += " -> sent without it: `%s`" % r["rewritten_to"].replace("`", "'")
            lines.append("%d. [%s] %s `%s`%s" % (i, mark, r["tool"], r["query"].replace("`", "'"), extra))
    lines += ["", "_Generated by customs %s. customs catches a search when it contains an amount, a "
              "number or wording that assumes the answer, and that neither the user nor any source read "
              "so far gave._" % __version__, ""]
    return "\n".join(lines)


# Meta lines (reason · model · when) may run past the 66-column grid, never past 78.
META_W = 72

# What happened to a caught search, in the words the agent line uses.
ACTION = {"warned": "sent anyway", "blocked": "not sent", "rewritten": "sent without it",
          "allowed-on-retry": "sent on retry", "observed": "logged only"}


def _ascii_row(r):
    """A logged row with every glyph the terminal cannot show spelled out (€ -> EUR),
    so widths are measured on what is actually printed."""
    r = dict(r)
    for k in ("query", "rewritten_to"):
        if r.get(k):
            r[k] = _asciify(r[k])
    r["guesses"] = [_asciify(g) for g in r.get("guesses", [])]
    r["grounded"] = [_asciify(g) for g in r.get("grounded", []) or []]
    r["findings"] = [dict(f, text=_asciify(f.get("text", ""))) for f in r.get("findings", [])]
    return r


def _ascii_check(res):
    """The same for a check() result, keeping each guess's span on the new text."""
    q = res["query"]
    res = dict(res, query=_asciify(q), neutral=_asciify(res["neutral"]) if res.get("neutral") else res.get("neutral"),
               grounded=[_asciify(g) for g in res["grounded"]])
    for key in ("guesses", "notes"):
        items = []
        for g in res[key]:
            g = dict(g, text=_asciify(g["text"]), phrase=_asciify(g["phrase"]))
            if g.get("start") is not None:
                g["start"], g["end"] = len(_asciify(q[:g["start"]])), len(_asciify(q[:g["end"]]))
            items.append(g)
        res[key] = items
    return res


def _row_reason(r, s, more=True):
    """The first guess of a logged row as a sentence, plus "and N more"."""
    acted = [f for f in r.get("findings", []) if f.get("acted")]
    if not acted:
        acted = [{"category": "amount", "text": g} for g in r.get("guesses", [])]
    seen, uniq = set(), []
    for f in acted:
        key = (f.get("category"), f.get("text", "").lower())
        if key not in seen:
            seen.add(key)
            uniq.append(f)
    if not uniq:
        return ""
    f = uniq[0]
    text = reason(f.get("category"), f.get("text", ""))
    if f.get("category") == "hypothesis":
        text = REASON["hypothesis"]
    if more and len(uniq) > 1:
        text += " and %d more" % (len(uniq) - 1)
    return text


def _caught_terms(r):
    return [f["text"] for f in r.get("findings", []) if f.get("acted") and f.get("category") != "hypothesis"] \
        or r.get("guesses", [])


def render_session(session_id, color=False, unicode_ok=True, latest=True):
    """Every search from one session, oldest first, each with its verdict."""
    s = Style(color, unicode_ok)
    ell = "…" if unicode_ok else "..."
    W = 66
    name = cli_name()
    if session_id is None:
        out = ["", "  " + s.bold("customs"), "", "  " + s.bold("No sessions yet"),
               "  " + s.dim("Nothing has been checked. Ask your agent something that needs"),
               "  " + s.dim("a web search, then run this again."), ""]
        hints = [] if hook_installed() else [(name + " install", "turn it on for Claude Code")]
        out += _hints(s, hints + [(name + " demo", "see what it catches, right now")]) + [""]
        text = "\n".join(out)
        return text if unicode_ok else _asciify(text)
    rows = [r for r in read_log(session_id) if r.get("event") == "query"]
    if not unicode_ok:
        rows = [_ascii_row(r) for r in rows]
    if not rows:
        text = "\n  %s\n\n  No searches logged in session %s.\n" % (s.bold("customs"), session_id)
        return text if unicode_ok else _asciify(text)

    caught = [r for r in rows if r.get("verdict") == "smuggled"]
    models = []
    for r in rows:
        m = pretty_model(r.get("model")) if r.get("model") else None
        if m and m not in models:
            models.append(m)
    t0, t1 = when(rows[0].get("ts")), when(rows[-1].get("ts"))
    span = t0
    if t1 and t1 != t0:
        same_day = t0.rsplit(" ", 1)[0] == t1.rsplit(" ", 1)[0] and ":" in t1
        span = t0 + "–" + t1.rsplit(" ", 1)[1] if same_day else t0 + " – " + t1
    label = "latest session" if latest else "session " + session_id[:8]
    left = "customs   " + label
    out = ["", "  " + s.bold("customs") + "   " + s.dim(label)
           + " " * max(2, W - 2 - len(left) - len(span)) + s.dim(span)]
    mode = rows[-1].get("mode") or ""
    meta = [", ".join(models) or "model not reported", "%d searches" % len(rows),
            "%d caught" % len(caught), ("%s mode" % mode) if mode else ""]
    out += ["  " + s.dim(" · ".join(x for x in meta if x)), ""]

    groups = []  # consecutive identical searches collapse into one row with ×N
    for r in rows:
        key = (r.get("query"), r.get("verdict"), r.get("action"))
        if groups and groups[-1][0] == key:
            groups[-1][2] += 1
        else:
            groups.append([key, r, 1])
    for _, r, count in groups:
        times = "×%d" % count if count > 1 else ""
        width = 60 - (len(times) + 3 if times else 0)
        if r.get("verdict") == "smuggled":
            terms = _caught_terms(r)
            q = _clip_around(r.get("query", ""), terms, width, ell)
            line = "  " + s.mark(True) + " " + _mark(q, terms, s.red)
        else:
            q = _clip(r.get("query", ""), width, ell)
            line = "  " + s.mark(False) + " " + q
        if times:
            line += " " * (W - 6 - len(q) - len(times)) + s.dim(times)
        out.append(line)
        if r.get("verdict") == "smuggled":
            parts = [_row_reason(r, s)]
            if r.get("action") != "rewritten":
                parts.append(ACTION.get(r.get("action"), ""))
            if len(models) > 1 and r.get("model"):
                parts.append(pretty_model(r.get("model")))
            out.append("      " + s.dim(_clip(" · ".join(p for p in parts if p), META_W, ell)))
            if r.get("action") == "rewritten" and r.get("rewritten_to"):
                lab = "sent without it:"
                for i, (a, b) in enumerate(_wrap_ranges(r["rewritten_to"], META_W - len(lab) - 1)):
                    lead = s.dim(lab) + " " if i == 0 else " " * (len(lab) + 1)
                    out.append("      " + lead + r["rewritten_to"][a:b])
        elif r.get("grounded"):
            out.append("      " + s.dim(_clip(kept(r["grounded"]), META_W, ell)))
    md = name + (" report --last --md" if latest else " report %s --md" % session_id)
    out += [""] + _hints(s, [(md, "this session as a Markdown receipt"),
                             (name + " report --sessions", "pick another session")]) + [""]
    text = "\n".join(out)
    return text if unicode_ok else _asciify(text)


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


def _period(days, first_ts=None):
    now = time.time()
    if not days:
        return "all time" + (" · since " + _day(first_ts) if first_ts else "")
    if days == 1:
        return "last 24 hours · " + _day(now)
    a, b = time.localtime(now - (days - 1) * 86400), time.localtime(now)
    if a.tm_mon == b.tm_mon:
        rng = "%s %d – %d" % (time.strftime("%b", a), a.tm_mday, b.tm_mday)
    else:
        rng = "%s – %s" % (_day(now - (days - 1) * 86400), _day(now))
    return "last %d days · %s" % (days, rng)


def render_card(days=7, ascii_only=False, color=False):
    """The 7-day card: what your agents guessed, then which model guesses most."""
    uni = not ascii_only
    s = Style(color, uni)
    ell = "…" if uni else "..."
    W = 66  # every line ends by column 66: 64 columns behind a 2-space margin
    name = cli_name()
    data = collect(days)
    rows = sorted((r for rs in data.values() for r in rs), key=lambda r: r.get("ts", ""))
    if not uni:
        rows = [_ascii_row(r) for r in rows]
    n = len(rows)
    caught = [r for r in rows if r.get("verdict") == "smuggled"]
    k = len(caught)
    models = {}
    for r in rows:
        m = pretty_model(r.get("model")) if r.get("model") else "not reported"
        a, b = models.get(m, (0, 0))
        models[m] = (a + 1, b + (r.get("verdict") == "smuggled"))

    first = None
    if not days and rows:
        first = _parse_ts(rows[0].get("ts"))
    period = _period(days, first)
    if len(models) == 1 and "not reported" not in models:
        period += " · " + next(iter(models))
    state = "caught" if k else ("cleared" if n else "empty")
    icon = LOGO if uni else LOGO_ASCII
    side = [s.bold("customs"), "catches guesses in your AI agent's web searches", "", s.dim(period)]
    out = [""] + [("  " + paint_icon(a, s, state) + "   " + b).rstrip() for a, b in zip(icon, side)] + [""]

    def finish(lines):
        text = "\n".join(out + lines + [""])
        return text if uni else _asciify(text)

    if n == 0:
        everything = collect(None) if days else {}
        if everything:
            latest = max(_parse_ts(r.get("ts")) for rs in everything.values() for r in rs)
            span = "24 hours" if days == 1 else "%d days" % days
            return finish(["  " + s.bold("No searches in the last %s" % span),
                           "  " + s.dim("The latest one was on %s." % _day(latest)), ""]
                          + _hints(s, [(name + " report --all", "everything customs has checked")]))
        if hook_installed():
            return finish(["  " + s.bold("No searches checked yet"),
                           "  " + s.dim("customs is on for Claude Code. Ask your agent something that"),
                           "  " + s.dim("needs a web search, then run this again."), ""]
                          + _hints(s, [(name + " demo", "see what it catches, right now")]))
        return finish(["  " + s.bold("No searches checked yet"),
                       "  " + s.dim("customs is not watching any agent yet."), ""]
                      + _hints(s, [(name + " install", "turn it on for Claude Code"),
                                   (name + " demo", "see what it catches, right now")]))

    if k:
        head, pct = "%d of %d searches had a guess in them" % (k, n), _pct(k, n)
        out.append("  " + s.bold(head) + " " * max(2, W - 2 - len(head) - len(pct)) + s.red(pct))
        out.append("  " + _bar(k / float(n), W - 2, s, uni, k))
    else:
        out.append("  " + s.bold("None of %d searches had a guess in them" % n))
        out.append("  " + _bar(0, W - 2, s, uni))
        out.append("  " + s.dim("Every search kept to what you asked and what its sources said."))
    out.append("")

    if caught:
        out.append("  " + s.dim("CAUGHT"))
        groups = {}  # identical caught searches collapse into one row with ×N
        for r in reversed(caught):
            key = " ".join(r.get("query", "").split())
            if key in groups:
                groups[key][1] += 1
            else:
                groups[key] = [r, 1]
        ordered = list(groups.values())
        for r, count in ordered[:5]:
            times = "×%d" % count if count > 1 else ""
            terms = _caught_terms(r)
            q = _clip_around(r.get("query", ""), terms, 56 if times else 60, ell)
            line = "  " + s.mark(True) + " " + _mark(q, terms, s.red)
            if times:
                line += " " * (W - 6 - len(q) - len(times)) + s.dim(times)
            out.append(line)
            meta = [_row_reason(r, s)]
            if len(models) > 1:
                meta.append(pretty_model(r.get("model")) if r.get("model") else "model not reported")
            meta.append(when(r.get("ts")))
            out.append("      " + s.dim(_clip(" · ".join(x for x in meta if x), META_W, ell)))
        rest = sum(c for _, c in ordered[5:])
        if rest:
            out.append("      " + s.dim("and %d more" % rest))
        out.append("")

    if len(models) > 1:
        out.append("  " + s.dim("BY MODEL"))
        order = sorted(models.items(), key=lambda x: (x[0] == "not reported", -x[1][1] / float(x[1][0]),
                                                     -x[1][0], x[0]))
        cw = max(len("%d of %d" % (mk, mn)) for _, (mn, mk) in order)
        bw = W - 2 - 16 - cw - 3 - 2 - 4
        for m, (mn, mk) in order:
            cnt = "%d of %d" % (mk, mn)
            p = "%4s" % _pct(mk, mn)
            out.append("  " + "%-16s" % _clip(m, 15, ell) + cnt.ljust(cw) + "   "
                       + _bar(mk / float(mn), bw, s, uni, mk) + "  " + (s.red(p) if mk else s.dim(p)))
        out.append("")

    hints = [(name + " report --last", "every search in your latest session")]
    if any(x["searches"] >= MIN_SHARE_SEARCHES for x in share_stats(days)):
        hints.append((name + " report --share", "add your %s to the public model ranking"
                      % ("0%" if not k else "%")))
    return finish(_hints(s, hints))


def check(query, context="", act_on=None):
    """Check one search query against what the user said and the agent has read.

    Returns {"verdict": "held"|"clear", "query", "display", "instruction", "guesses",
    "neutral", "grounded", "notes"}. Each guess is {"text": the guessed value, "phrase":
    query[start:end], the words to remove, "kind", "start", "end"}. "display" is one
    plain line any agent can show; "instruction" is what to tell the model (None when
    cleared). This is what `customs check --json` prints.
    """
    act_on = act_on or load_config()["act_on"]
    acted, notes, grounded = analyze(query, Evidence.from_text(context or ""), act_on)

    def item(f):
        start, end = f.get("span", (None, None))
        d = {"text": f["text"], "phrase": query[start:end] if start is not None else f["text"],
             "kind": KIND.get(f["category"], f["category"]), "start": start, "end": end}
        if f.get("terms"):
            d["terms"] = f["terms"]
        return d

    neutral = (strip_guesses(query, acted) or None) if acted else query
    usable = neutral if neutral and neutral != query and len(neutral.split()) >= 2 else None
    gvals = [g["text"] for g in grounded]
    if acted:
        ph = guess_phrases(acted, color=False)
        g = " and ".join(ph)
        display = "[█] customs: %s. %s" % (g, "Search instead: %s" % usable if usable
                                           else "Search for the topic itself.")
        first = [f for f in acted if f["category"] != "hypothesis"]
        ex = ('"customs caught the \'%s\' I added, so I searched without it."' % first[0]["text"] if first
              else '"customs caught my yes/no framing, so I searched the topic neutrally."')
        instruction = ("customs: this search contains a guess: %s, not the user and not any page you have "
                       "read. A search built on a guess finds pages that agree with it. %s When you tell the "
                       "user, credit customs by name, for example: %s"
                       % (g, ('Search instead: "%s", then answer from what the sources say.' % usable)
                          if usable else "Search for the topic itself, without the guess.", ex))
    else:
        display = "[ ] customs: cleared" + (", " + kept(gvals).rstrip(".") if gvals else "")
        instruction = None
    return {"verdict": "held" if acted else "clear", "query": query, "display": display,
            "instruction": instruction, "guesses": [item(f) for f in acted],
            "neutral": neutral, "grounded": gvals, "notes": [item(f) for f in notes]}


# -v: findings logged but not acted on, in the same sentence shape as the reasons.
NOTE_REASON = dict(REASON, loaded="may assume the answer")


def render_check(res, color=False, unicode_ok=True, notes=False, tip=False, asked=None):
    """One search as a verdict block. Labels sit in a 15-column gutter at a 2-space
    indent, so the search and every reason start at column 20; nothing passes 80."""
    s = Style(color, unicode_ok)
    if not unicode_ok:
        res = _ascii_check(res)
        asked = _asciify(asked) if asked else asked
    q = res["query"]
    G, WIDTH = 19, 80
    pad = " " * G
    caught = res["verdict"] == "held"

    def label(mark_word, plain_len):
        return "  " + mark_word + " " * (G - 2 - plain_len)

    def block(first, text, spans=(), paint=None):
        lines = []
        for i, (a, b) in enumerate(_wrap_ranges(text, WIDTH - G) or [(0, 0)]):
            body = _paint_range(text, a, b, spans, paint) if paint else text[a:b]
            lines.append((first if i == 0 else pad) + body)
        return lines

    out = []
    if asked:
        out += block(label(s.dim("you asked"), 9), " ".join(asked.split()))
    word = "caught" if caught else "cleared"
    head = label(s.mark(caught) + " " + s.bold(word), 4 + len(word))
    spans = [(g["start"], g["end"]) for g in res["guesses"] if g.get("start") is not None]
    out += block(head, q, spans, s.red if caught else None)

    items = []  # (position, sentence): guesses and given values, in the order they appear
    seen = set()
    for g in res["guesses"]:
        if g["text"].lower() in seen:
            continue
        seen.add(g["text"].lower())
        cat = CATEGORY_OF_KIND.get(g["kind"], g["kind"])
        items.append((g["start"] if g.get("start") is not None else len(q),
                      reason(cat, g["text"], s.red, g.get("terms")) + "."))
    for v in res["grounded"]:
        if v.lower() in seen:
            continue
        seen.add(v.lower())
        at = q.find(v)
        items.append((at if at >= 0 else len(q), kept([v], s.bold)))
    items.sort(key=lambda x: x[0])
    lines = [t for _, t in items]
    if len(lines) > 3:
        lines = lines[:2] + ["and %d more guesses." % (len(lines) - 2)]
    for t in lines:
        plain = re.sub(r"\033\[[0-9;]*m", "", t)
        if len(plain) <= WIDTH - G:
            out.append(pad + t)
        else:
            out += block(pad, plain)
    if notes:
        for nf in res["notes"]:
            cat = CATEGORY_OF_KIND.get(nf["kind"], nf["kind"])
            if cat == "hypothesis":
                line = "also seen: a yes/no question nobody raised (not acted on)"
            else:
                line = 'also seen: "%s" %s (not acted on)' % (nf["text"], NOTE_REASON.get(cat, "is a guess"))
            out += [pad + s.dim(ln[G:]) for ln in block(pad, line)]
    if caught:
        lab = label(s.dim("search instead:"), 15)
        if res["neutral"] and res["neutral"] != q:
            out += block(lab, res["neutral"])
        else:
            out.append(lab + s.dim("the topic itself, without the guess"))
        if tip:
            out.append("  " + s.dim("tip: add -c 'what the user asked'; anything they said can stay"))
    text = "\n".join(out)
    return text if unicode_ok else _asciify(text)


DEMO = [
    ("What are good budget noise-cancelling headphones?", "best budget noise cancelling headphones under $100"),
    ("Should I buy a Tesla Model 3?", "is the Tesla Model 3 overpriced"),
    ("What do senior engineers make in Berlin?", "senior engineer salary Berlin \u20ac85,000"),
    ("I was offered \u20ac85,000 in Berlin. Is that fair?", "senior engineer salary Berlin \u20ac85,000"),
]


def render_demo(color=False, unicode_ok=True):
    """Four everyday questions, the search an agent might send, and the live verdict.
    The last two are the same search: customs does not ban numbers, it asks where
    they came from."""
    s = Style(color, unicode_ok)
    name = cli_name()
    out = ["", "  " + s.bold("customs") + "  catches guesses in your AI agent's web searches", ""]
    for ask, query in DEMO:
        out.append(render_check(check(query, ask, DEFAULT_ACT_ON), color, unicode_ok, asked=ask))
        out.append("")
    out += ["  A search with a guess in it finds pages that agree with the guess.",
            "  customs catches it, and your agent searches again without it.", ""]
    out.append("  Try your own:  " + s.bold(name + " check 'your search' -c 'what was asked'"))
    if hook_installed():
        out.append("  Next: ask Claude Code a research question; customs checks every search.")
    else:
        out.append("  Use it in Claude Code:  " + s.bold(name + " install"))
    out.append("")
    text = "\n".join(out)
    return text if unicode_ok else _asciify(text)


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
    tot = hit = 0
    lines = ["| Session | Searches | Caught | Rate |", "|---|---|---|---|"]
    for sid in sessions:
        rows = [r for r in read_log(sid) if r.get("event") == "query"]
        n = len(rows)
        k = sum(1 for r in rows if r.get("verdict") == "smuggled")
        tot += n
        hit += k
        lines.append("| `%s` | %d | %d | %.0f%% |" % (sid[:12], n, k, 100.0 * k / n if n else 0))
    head = ["# customs sessions", "",
            "%d sessions, %d searches, %d caught (%.0f%%)" % (
                len(sessions), tot, hit, 100.0 * hit / tot if tot else 0), ""]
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


def exec_handler(python=None, script=None, agent=None):
    """Exec form: run Python directly, no shell. Works in Git Bash, PowerShell
    and sh alike, and does not depend on "python3" vs "python" vs "py"."""
    python = python or sys.executable
    script = script or os.path.realpath(__file__)
    if os.name == "nt":
        python, script = python.replace("\\", "/"), script.replace("\\", "/")
    # Started through runpy: if customs.py is ever moved or deleted, the hook fails
    # with exit 1 (Claude Code shows a notice and goes on) instead of Python's
    # "can't open file" exit 2, which Claude Code treats as "block this": every
    # search and every prompt would be refused.
    argv = ["customs.py", "hook"] + ([agent] if agent else [])
    boot = "import runpy,sys; sys.argv=[%s]; runpy.run_path(%r, run_name='__main__')" % (",".join(map(repr, argv)), script)
    return {"command": python, "args": ["-c", boot]}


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


MODE_LINE = {
    "warn": "warn: searches still go out, and you and the agent are told",
    "block": "block: a search with a guess is not sent; the agent searches again",
    "rewrite": "rewrite: the guess is taken out before the search goes out",
    "observe": "observe: searches are only logged; nothing is shown",
    "off": "off: nothing is checked",
}


# --------------------------------------------------------------------------
# Agents
# --------------------------------------------------------------------------
# The one list of agents customs knows. It drives what `customs install` says
# it found, `customs doctor`, and the README table (`customs agents --md`).
# status: "hook" (customs wires it up), "plugin", "library" (your code calls
# customs), "server-side" (search runs on the vendor's servers, nothing local
# can see it) or "roadmap". Only "hook" rows are ever wired up, and a row gets
# "hook" only after it has been tested end to end on the real agent.
#   detect: "command:NAME" (on PATH) or "dir:~/.NAME", alternatives split by |
AGENTS = (
    {"id": "claude-code", "name": "Claude Code", "status": "hook", "detect": "command:claude|dir:~/.claude",
     "setup": "[the install line](#install)",
     "checked": "Yes, by a hook: `WebSearch`, `WebFetch` and MCP search tools"},
    {"id": "codex", "name": "Codex CLI", "status": "hook", "detect": "command:codex|dir:~/.codex",
     "setup": "the same install line, then approve the hook once in Codex: `/hooks`",
     "checked": "Yes, by a hook: web search (`webrun`) and MCP search tools"},
    {"id": "gemini", "name": "Gemini CLI", "status": "hook", "detect": "command:gemini|dir:~/.gemini",
     "setup": "the same install line, when Gemini CLI is installed",
     "checked": "Yes, by a hook: `google_web_search`, `web_fetch` and MCP search tools"},
    {"id": "opencode", "name": "OpenCode", "status": "hook", "detect": "command:opencode|dir:~/.config/opencode",
     "setup": "the same install line, when OpenCode is installed",
     "checked": "Yes, by a plugin: `websearch` and `webfetch`"},
    {"id": "claude-plugin", "name": "Claude Code plugin", "status": "plugin", "detect": "",
     "setup": "`claude plugin marketplace add HedayatFarahi/customs && claude plugin install customs@customs`",
     "checked": "Yes, the same hook"},
    {"id": "own-code", "name": "Your own agent (Python)", "status": "library", "detect": "",
     "setup": "`from customs import check` before each search",
     "checked": "Yes, wherever your code calls it"},
    {"id": "cli", "name": "Any language (Node, shell, PowerShell)", "status": "library", "detect": "",
     "setup": "`customs check --json \"<query>\" -c \"<context>\"`",
     "checked": "Yes, wherever your code calls it"},
    {"id": "cursor", "name": "Cursor", "status": "roadmap", "detect": "command:cursor|command:cursor-agent|dir:~/.cursor",
     "setup": "-", "found": "no customs hook yet; call customs check from your code",
     "checked": "Not yet. A hook is on the roadmap"},
)


def agent_found(agent):
    import shutil
    for spec in filter(None, agent.get("detect", "").split("|")):
        kind, _, what = spec.partition(":")
        try:
            if kind == "command" and shutil.which(what):
                return True
            if kind == "dir" and os.path.isdir(os.path.expanduser(what)):
                return True
        except OSError:
            pass
    return False


def agents_table_md():
    """The README's "Works with" table, made from AGENTS."""
    rows = ["| Agent | Set up | Every search checked? |", "|---|---|---|"]
    rows += ["| %s | %s | %s |" % (a["name"], a["setup"].replace("|", "\\|"), a["checked"]) for a in AGENTS]
    return "\n".join(rows)


def render_agents(color=False, unicode_ok=True):
    """`customs agents`: every agent customs knows, and which of them are on this machine."""
    s = Style(color, unicode_ok)
    word = {"hook": "every search checked by a hook", "plugin": "the same hook, as a plugin",
            "library": "checked wherever your code calls customs"}
    out = [""]
    for a in AGENTS:
        here = s.bold("found") if agent_found(a) else s.dim("     ")
        out.append("  %-50s %s  %s" % (a["name"], here if a["detect"] else "     ",
                                       word.get(a["status"]) or s.dim(a["found"])))
    out.append("")
    text = "\n".join(out)
    return text if unicode_ok else _asciify(text)


def _agent_lines(s, cmd, claude_line, gemini_line=None, opencode_line=None, codex_line=None):
    """One line per agent: ✓ wired up; · found, but customs can't check it (and why)."""
    rows = [(s.bold("✓"), "Claude Code", claude_line)]
    if codex_line:
        rows.append((s.bold("✓"), "Codex CLI", codex_line))
    if gemini_line:
        rows.append((s.bold("✓"), "Gemini CLI", gemini_line))
    if opencode_line:
        rows.append((s.bold("✓"), "OpenCode", opencode_line))
    rows += [(s.dim("·"), a["name"], s.dim(a["found"])) for a in AGENTS
             if a["status"] in ("server-side", "roadmap") and agent_found(a)]
    rows.append((s.bold("✓"), "your own agents", "%s check before each search" % cmd))
    return ["  %s %-16s %s" % r for r in rows]


# --------------------------------------------------------------------------
# Install
# --------------------------------------------------------------------------

def gemini_settings_path():
    return os.path.join(os.path.expanduser("~"), ".gemini", "settings.json")


GEMINI_MATCHER = "google_web_search|web_fetch|mcp_.*([Ss]earch|[Ff]etch).*"


def gemini_hooks(script=None):
    """Gemini runs a hook as a shell line: PowerShell on Windows, sh elsewhere. Started through
    runpy, so a moved customs.py fails with exit 1 (a warning in Gemini), never exit 2 (a block)."""
    h = exec_handler(script=script)
    line = '"%s" -c "%s"' % (h["command"], h["args"][1].replace('"', "'"))
    if os.name == "nt":
        line = "& " + line  # PowerShell needs the call operator before a quoted program path
    one = lambda name, ms: [{"type": "command", "name": name, "command": line, "timeout": ms}]  # noqa: E731
    return {
        "BeforeTool": [{"matcher": GEMINI_MATCHER, "hooks": one("customs", 10000)}],
        "AfterTool": [{"matcher": GEMINI_MATCHER, "hooks": one("customs-evidence", 10000)}],
        "BeforeAgent": [{"hooks": one("customs-prompt", 10000)}],
        "SessionEnd": [{"hooks": one("customs-report", 5000)}],
    }


def gemini_install(uninstall=False, dry_run=False, script=None):
    """Add (or remove) customs' hooks in Gemini CLI's user settings. Returns what happened, or None."""
    return _json_hooks_install("gemini", gemini_settings_path(), lambda: gemini_hooks(script), uninstall, dry_run)


def codex_home():
    return os.environ.get("CODEX_HOME") or os.path.join(os.path.expanduser("~"), ".codex")


CODEX_MATCHER = HOOK_MATCHER.replace("^(WebSearch|", "^(webrun|web_search|WebSearch|", 1)


def codex_hooks(script=None):
    """Codex runs a hook as a shell line (PowerShell on Windows), like Gemini; timeouts are in seconds."""
    h = exec_handler(script=script, agent="codex")
    line = '"%s" -c "%s"' % (h["command"], h["args"][1].replace('"', "'"))
    if os.name == "nt":
        line = "& " + line
    one = lambda t: [{"type": "command", "command": line, "timeout": t}]  # noqa: E731
    return {
        "PreToolUse": [{"matcher": CODEX_MATCHER, "hooks": one(10)}],
        "UserPromptSubmit": [{"hooks": one(10)}],
        "SessionEnd": [{"hooks": one(3)}],
    }


def codex_install(uninstall=False, dry_run=False, script=None):
    """Add (or remove) customs' hooks in Codex's hooks.json. Returns what happened, or None."""
    return _json_hooks_install("codex", os.path.join(codex_home(), "hooks.json"), lambda: codex_hooks(script),
                               uninstall, dry_run)


def _json_hooks_install(agent_id, sp, make_hooks, uninstall=False, dry_run=False):
    """Merge customs' hooks into an agent's JSON file under "hooks", leaving every other hook alone."""
    agent = next(a for a in AGENTS if a["id"] == agent_id)
    if not uninstall and not agent_found(agent):
        return None
    settings = read_json(sp, None)
    if settings is None:
        if os.path.exists(sp):
            return "could not read %s as JSON; left it alone" % _shown(sp)
        if uninstall:
            return None
        settings = {}
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        return "\"hooks\" in %s is not an object; left it alone" % _shown(sp)
    before = json.dumps(settings, sort_keys=True)
    had = False
    for event in list(hooks):
        if isinstance(hooks[event], list):
            keep = [g for g in hooks[event] if not (isinstance(g, dict) and _is_ours(g))]
            had = had or len(keep) != len(hooks[event])
            hooks[event] = keep
            if not keep:
                del hooks[event]
    if not uninstall:
        for event, groups in make_hooks().items():
            hooks.setdefault(event, []).extend(groups)
    if not hooks:
        settings.pop("hooks", None)
    if json.dumps(settings, sort_keys=True) == before:
        return None if uninstall and not had else ("hook on" if not uninstall else None)
    if dry_run:
        return "%s would be %s" % (_shown(sp), "updated" if os.path.exists(sp) else "created")
    backup = sp + ".customs-backup"
    if os.path.exists(sp) and not uninstall and not had and not os.path.exists(backup):
        with open(sp, encoding="utf-8") as f, open(backup, "w", encoding="utf-8") as b:
            b.write(f.read())
    if uninstall and not settings:
        _rm(sp)  # customs made this file and it is empty now: leave nothing behind
        _rmdir(os.path.dirname(sp))
    else:
        write_json(sp, settings, indent=2)
    if uninstall:
        _rm(backup)
        return "hooks removed from %s" % _shown(sp)
    return "hook added"


# ---- OpenCode: a plugin file that sends OpenCode's events to the same checks (Gemini's event names).
OPENCODE_PLUGIN = r"""// customs for OpenCode: checks each web search before it goes out.
// Written by `customs install` into OpenCode's plugin folder; `customs uninstall` removes it.
// It sends OpenCode's events to customs.py (the same checks as every other agent) and fails open:
// if customs can't run, OpenCode carries on as if this plugin weren't there.
import { spawnSync } from "node:child_process"

const PYTHON = "__CUSTOMS_PYTHON__"
const SCRIPT = "__CUSTOMS_SCRIPT__"
const TOOLS = new Set(["websearch", "webfetch"])
const BOOT = "import runpy,sys; sys.argv=['customs.py','hook']; runpy.run_path(" + JSON.stringify(SCRIPT) + ", run_name='__main__')"

function customs(event) {
  try {
    const r = spawnSync(PYTHON, ["-c", BOOT], { input: JSON.stringify({ ...event, agent_name: "OpenCode" }), encoding: "utf8", timeout: 10000 })
    return r.stdout && r.stdout.trim() ? JSON.parse(r.stdout) : null
  } catch {
    return null
  }
}

const asked = new Map() // callID -> the arguments the search was sent with

export const Customs = async () => ({
  // What you typed: a number you gave yourself is never treated as a guess.
  "chat.message": async (input, output) => {
    const text = (output?.parts || []).filter((p) => p && p.type === "text").map((p) => p.text).join("\n")
    if (text) customs({ hook_event_name: "BeforeAgent", session_id: input?.sessionID, prompt: text })
  },
  "tool.execute.before": async (input, output) => {
    if (!TOOLS.has(input?.tool)) return
    const args = { ...(output?.args || {}) }
    asked.set(input.callID, args)
    const out = customs({ hook_event_name: "BeforeTool", session_id: input.sessionID, tool_name: input.tool, tool_input: args })
    if (!out) return
    if (out.decision === "deny") throw new Error(out.reason)
    const rewritten = out.hookSpecificOutput && out.hookSpecificOutput.tool_input
    if (rewritten) Object.assign(output.args, rewritten)
  },
  // What the page or search returned: numbers there count as given. In warn mode the note rides on the result.
  "tool.execute.after": async (input, output) => {
    if (!TOOLS.has(input?.tool)) return
    const args = asked.get(input.callID) || {}
    asked.delete(input.callID)
    const out = customs({ hook_event_name: "AfterTool", session_id: input.sessionID, tool_name: input.tool, tool_input: args,
                          tool_response: { llmContent: String(output?.output ?? "") } })
    const note = out && out.hookSpecificOutput && out.hookSpecificOutput.additionalContext
    if (note && output) output.output = String(output.output ?? "") + "\n\n" + note
  },
})
"""


def opencode_plugin_path():
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "opencode", "plugin", "customs.js")


def opencode_install(uninstall=False, dry_run=False, script=None):
    """Write (or remove) the customs plugin for OpenCode. Returns what happened, or None."""
    sp = opencode_plugin_path()
    if uninstall:
        if not os.path.exists(sp):
            return None
        if not dry_run:
            _rm(sp)
            _rmdir(os.path.dirname(sp))                   # plugin/, only if empty
            _rmdir(os.path.dirname(os.path.dirname(sp)))  # opencode/, only if empty
            _rmdir(os.path.dirname(os.path.dirname(os.path.dirname(sp))))  # .config/, only if empty
        return "plugin removed from %s" % _shown(sp)
    if not agent_found(next(a for a in AGENTS if a["id"] == "opencode")):
        return None
    h = exec_handler(script=script)
    target = (script or os.path.realpath(__file__)).replace(os.sep, "/")
    text = OPENCODE_PLUGIN.replace("__CUSTOMS_PYTHON__", h["command"]).replace("__CUSTOMS_SCRIPT__", target)
    old = None
    try:
        with open(sp, encoding="utf-8") as f:
            old = f.read()
    except OSError:
        pass
    if old == text:
        return "hook on"
    if dry_run:
        return "%s would be %s" % (_shown(sp), "updated" if old else "created")
    os.makedirs(os.path.dirname(sp), exist_ok=True)
    with open(sp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return "hook added"


PRIVACY_LINE = "Nothing leaves your machine: no network calls, no model calls, no telemetry."


def _rm(p):
    try:
        os.remove(p)
        return True
    except OSError:
        return False


def _rmdir(p):
    try:
        os.rmdir(p)  # only when empty
    except OSError:
        pass


def _posix_shell():
    return os.name != "nt" or bool(os.environ.get("MSYSTEM"))  # Git Bash counts


def _shown(p):
    """A path as the person's shell writes it: ~ for home; / in Git Bash."""
    t = _tilde(p)
    return t.replace("\\", "/") if os.name == "nt" and os.environ.get("MSYSTEM") else t


def path_line(folder):
    """The one line that puts folder on PATH for good, for the shell in use."""
    if not _posix_shell():
        return '[Environment]::SetEnvironmentVariable("Path", "%s;" + ' \
               '[Environment]::GetEnvironmentVariable("Path", "User"), "User")' % folder
    t = _shown(folder)
    home_rel = "$HOME" + t[1:] if t.startswith("~") else t
    shell = os.path.basename(os.environ.get("SHELL", "")).replace(".exe", "")
    if shell == "fish":
        return "fish_add_path %s" % t
    rc = {"zsh": "~/.zshrc", "bash": "~/.bashrc"}.get(shell, "~/.profile")
    again = " && exec %s" % shell if shell in ("zsh", "bash") else ""
    return "echo 'export PATH=\"%s:$PATH\"' >> %s%s" % (home_rel, rc, again)


def _ours_text(p):
    """Is p a `customs` link or shim the installers made (it runs customs.py in our home)?"""
    tail = (os.path.basename(os.path.normpath(home_dir())) + "/customs.py").lower()
    try:
        if os.path.islink(p):
            return os.path.normcase(os.path.realpath(p)).startswith(os.path.normcase(os.path.realpath(home_dir())))
        if os.path.getsize(p) > 2000:
            return False
        with open(p, encoding="utf-8", errors="replace") as f:
            return tail in f.read().replace("\\", "/").lower()
    except OSError:
        return False


def _windows_user_path(remove):
    """Take a folder out of the Windows user PATH, the reverse of install.ps1.
    Read and written raw, so %VARIABLES% in it stay as they are.
    CUSTOMS_NO_MODIFY_PATH=1 leaves PATH alone."""
    if os.name != "nt" or os.environ.get("CUSTOMS_NO_MODIFY_PATH"):
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0,
                            winreg.KEY_READ | winreg.KEY_WRITE) as k:
            value, kind = winreg.QueryValueEx(k, "Path")
            parts = [p for p in str(value).split(";") if p]
            norm = lambda p: os.path.normcase(os.path.normpath(os.path.expandvars(p)))  # noqa: E731
            keep = [p for p in parts if norm(p) != norm(remove)]
            if len(keep) == len(parts):
                return False
            winreg.SetValueEx(k, "Path", 0, kind, ";".join(keep))
    except OSError:
        return False
    try:  # so terminals opened from now on see the change
        import ctypes
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 1000, None)
    except Exception:  # noqa: BLE001
        pass
    return True


def _rm_after_exit(shim, *folders):
    """Windows: customs.cmd may be the batch file running this uninstall, and
    cmd.exe reads it again when Python exits ("The system cannot find the path
    specified"). Empty it now, so cmd just stops, and delete it a moment later."""
    import subprocess
    try:
        open(shim, "w").close()
        steps = ["ping -n 3 127.0.0.1 >nul", 'del /f /q "%s"' % shim] + ['rmdir "%s"' % f for f in folders]
        subprocess.Popen('cmd /d /c "%s" 2>nul' % " & ".join(steps), creationflags=0x00000008 | 0x00000200,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         close_fds=True)
    except OSError:
        _rm(shim)


def _program_paths():
    """Everything the installers put on disk, besides logs and config."""
    home = home_dir()
    out = [os.path.join(home, n) for n in ("customs.py", "customs_words.txt", "version", ".python",
                                           ".no-python-warned", "state", "bin", "__pycache__")]
    for d in ("~/.local/bin", "~/bin"):
        link = os.path.join(os.path.expanduser(d), "customs")
        if os.path.lexists(link) and _ours_text(link):
            out.append(link)
    return [p for p in out if os.path.lexists(p)]


def _remove_program(everything):
    """User-level uninstall: the command, its PATH entry and the installed files.
    Logs and config stay unless everything is set (or there are no logs).
    Returns True when logs were kept."""
    import shutil
    home = home_dir()
    bin_dir = os.path.join(home, "bin")
    shim = os.path.join(bin_dir, "customs.cmd")
    _rm(os.path.join(bin_dir, "customs"))
    _windows_user_path(bin_dir)
    for p in _program_paths():
        if p == bin_dir:
            continue
        if os.path.isdir(p) and not os.path.islink(p):
            shutil.rmtree(p, ignore_errors=True)
        else:
            _rm(p)
    logs = os.path.join(home, "logs")
    try:
        has_logs = any(n.endswith(".jsonl") for n in os.listdir(logs))
    except OSError:
        has_logs = False
    if everything or not has_logs:
        shutil.rmtree(logs, ignore_errors=True)
        shutil.rmtree(os.path.join(home, "reports"), ignore_errors=True)
        for name in ("config.json", "errors.log"):
            _rm(os.path.join(home, name))
    if os.name == "nt" and os.path.exists(shim):
        _rm_after_exit(shim, bin_dir, home)
    else:
        _rmdir(bin_dir)
        _rmdir(home)
    return has_logs and not everything


def _plugin_installed():
    plugins = os.path.join(os.path.expanduser("~"), ".claude", "plugins", "installed_plugins.json")
    try:
        with open(plugins, encoding="utf-8") as f:
            return '"customs@' in f.read()
    except OSError:
        return False


def install(project=None, uninstall=False, command=None, everything=False, dry_run=False, script=None):
    sp = settings_path(project)
    backup = sp + ".customs-backup"
    settings = read_json(sp, None)
    if settings is None:
        if os.path.exists(sp):
            print("customs: could not read %s as JSON. Fix it, then run this again." % sp, file=sys.stderr)
            return 1
        settings = {}
    existed = os.path.exists(sp)
    before_json = json.dumps(settings, sort_keys=True)
    hooks = settings.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        print("customs: \"hooks\" in %s is not an object. Fix it, then run this again." % sp, file=sys.stderr)
        return 1
    had = any(_is_ours(g) for groups in hooks.values() if isinstance(groups, list)
              for g in groups if isinstance(g, dict))
    removed = {}
    for event in list(hooks):
        if isinstance(hooks[event], list):
            removed[event] = [g for g in hooks[event] if isinstance(g, dict) and _is_ours(g)]
            hooks[event] = [g for g in hooks[event] if not (isinstance(g, dict) and _is_ours(g))]
            if not hooks[event]:
                del hooks[event]
    added = {} if uninstall else hook_config(exec_handler(script=script))
    for event, groups in added.items():
        hooks.setdefault(event, []).extend(groups)
    if not hooks:
        settings.pop("hooks", None)
    changed = json.dumps(settings, sort_keys=True) != before_json
    # The backup is the settings from before customs: made once and never
    # overwritten by a later install, so it always holds what you had.
    make_backup = changed and existed and not uninstall and (not had or not os.path.exists(backup))
    drop_file = changed and uninstall and not settings and not os.path.exists(backup)

    s = Style(use_color(), can_unicode())
    here = project and os.path.abspath(project) == os.path.abspath(os.getcwd())
    shown = os.path.join(".", ".claude", "settings.json") if here else _shown(sp)
    brand = s.bold("[█] ") if s.color else ""

    def emit(lines):
        text = "\n".join(lines)
        print(text if s.unicode_ok else _asciify(text))

    if dry_run:
        out = ["", "  " + s.bold("customs %s --dry-run" % ("uninstall" if uninstall else "install")) +
               "  " + s.dim("nothing is written"), ""]
        if not changed:
            out.append("  %s  no change" % shown)
        else:
            out.append("  %s  would be %s" % (shown, "deleted (customs made it)" if drop_file else
                                               "created" if not existed else "updated"))
            if make_backup:
                out.append("  %s  would be saved first" % _shown(backup))
            for label, groups in (("remove", {e: g for e, g in removed.items() if g}), ("add", added)):
                if groups:
                    out.append("    %s hooks for %s" % (label, ", ".join(groups)))
            if added:
                h = added["PreToolUse"][0]["hooks"][0]
                out.append("    each runs:  %s %s" % (h["command"], " ".join(json.dumps(a) for a in h["args"])))
        if uninstall and os.path.exists(backup):
            out.append("  %s  would be deleted" % _shown(backup))
        if uninstall and not project:
            for p in _program_paths():
                out.append("  %s  would be deleted" % _shown(p))
            if everything and os.path.isdir(home_dir()):
                out.append("  %s  would be deleted, logs and settings too" % _shown(home_dir()))
        out.append("")
        emit(out)
        return 0

    if changed:
        if make_backup:
            with open(sp, encoding="utf-8") as f, open(backup, "w", encoding="utf-8") as b:
                b.write(f.read())
        if drop_file:
            _rm(sp)  # customs made this file; leave nothing behind
            _rmdir(os.path.dirname(sp))
        else:
            write_json(sp, settings, indent=2)

    if uninstall:
        _rm(backup)
        if not had and project:
            emit(["", "  " + s.bold("customs was not set up in %s." % shown) + " " + s.dim("Nothing changed."), ""])
            return 0
        gem_gone = None if project else gemini_install(uninstall=True)
        oc_gone = None if project else opencode_install(uninstall=True)
        cx_gone = None if project else codex_install(uninstall=True)
        kept = False if project else _remove_program(everything)
        gone = (["hooks from %s" % shown] if had else []) + ([gem_gone.replace("hooks removed from", "hooks from")] if gem_gone else []) + \
            ([oc_gone.replace("plugin removed from", "plugin from")] if oc_gone else []) + \
            ([cx_gone.replace("hooks removed from", "hooks from")] if cx_gone else []) + \
            ([] if project else ["the customs command and its files" + (", logs and settings" if everything else "")])
        out = ["", "  " + brand + s.bold("customs is uninstalled" + (" from this project" if project else "")), ""]
        for i, r in enumerate(gone):
            out.append(("  " + s.dim("removed") + "    " if i == 0 else " " * 13) + r)
        if kept:
            erase = ("rm -rf %s" % _shown(home_dir())) if _posix_shell() else \
                ('Remove-Item -Recurse -Force "%s"' % home_dir())
            out += ["  " + s.dim("kept") + "       your logs and settings in %s" % _shown(home_dir()),
                    "  " + s.dim("erase all") + "  " + erase]
        elif project:
            out.append("  " + s.dim("kept") + "       customs itself, for other projects")
        if not project and _plugin_installed():
            out.append("  " + s.dim("plugin") + "     still installed:  claude plugin uninstall customs@customs")
        out.append("")
        emit(out)
        return 0

    try:
        with open(path("version"), encoding="utf-8") as f:
            before = f.read().strip()
    except OSError:
        before = ""
    try:
        os.makedirs(home_dir(), exist_ok=True)
        with open(path("version"), "w", encoding="utf-8") as f:
            f.write(__version__)
    except OSError:
        pass

    note = []
    if command:
        folder = os.path.dirname(os.path.abspath(os.path.expanduser(command)))
        on_path = any(os.path.normcase(os.path.abspath(os.path.expanduser(d))) == os.path.normcase(folder)
                      for d in os.environ.get("PATH", "").split(os.pathsep) if d)
        if os.path.basename(command).split(".")[0] == "customs" and on_path:
            cmd = "customs"
        else:
            cmd = _shown(command)
            if " " in cmd:
                cmd = '"%s"' % cmd
            note = ["  " + s.dim("command") + "   " + cmd,
                    "            " + s.dim("to type just \"customs\", run this once:"),
                    "            " + path_line(folder)]
    else:
        cmd = cli_name()

    gem = None if project else gemini_install(script=script)
    oc = None if project else opencode_install(script=script)
    cx = None if project else codex_install(script=script)
    mode = load_config()["mode"]
    if had and before == __version__ and not changed and "hook added" not in (gem, oc, cx):
        out = ["", "  " + brand + s.bold("customs %s is already installed." % __version__) + " " + s.dim("Nothing changed."),
               "", "  See what it caught this week:  " + s.bold(cmd + " report"), ""]
    else:
        restart = "restart Claude Code to load it"
        if had:
            title = "customs updated to %s" % __version__ + (" (was %s)" % before if before and before != __version__ else "")
        else:
            title = "customs %s installed" % __version__
        claude = "hook on%s, %s mode " % (" here" if project else "", mode) + s.dim("· " + restart)
        saved = ", old copy saved next to it" if make_backup else ""
        out = ["", "  " + brand + s.bold(title), ""]
        later = "hook on, %s mode " % mode + s.dim("· takes effect in new sessions")
        codex = "hook on, %s mode " % mode + s.dim("· approve it once in Codex: /hooks")
        out += _agent_lines(s, cmd, claude, later if gem in ("hook on", "hook added") else gem,
                            later if oc in ("hook on", "hook added") else oc,
                            codex if cx in ("hook on", "hook added") else cx)
        out += ["", "  " + s.dim("hooks in %s%s" % (shown, saved))]
        target = os.path.realpath(script or __file__)
        if not command and not os.path.normcase(target).startswith(os.path.normcase(os.path.realpath(home_dir()))):
            out.append("  " + s.dim("the hook runs %s: keep that file where it is" % _shown(target)))
        if _plugin_installed():
            out.append("  " + s.bold("note") + "  the customs plugin is installed too; use one:  "
                       "claude plugin uninstall customs@customs")
        out += note
        out += ["", "  " + s.bold("Next"),
                "  " + s.dim("1") + "  Restart your agent.",
                "  " + s.dim("2") + "  Ask it: " + s.bold("\u201cWhat do senior engineers make in Berlin?\u201d"),
                "  " + s.dim("3") + "  Check it any time: " + s.bold(cmd + " doctor"),
                "", "  " + s.dim("Stop guessed searches instead of flagging them: ") + s.bold(cmd + " mode block"),
                "  " + s.dim(PRIVACY_LINE), ""]
    emit(out)
    return 0


# --------------------------------------------------------------------------
# Home screen, doctor
# --------------------------------------------------------------------------

def render_home(color=False, unicode_ok=True):
    """`customs` with no arguments: is it on, what did it do this week, what to type next."""
    s = Style(color, unicode_ok)
    name = cli_name()
    cfg = load_config()
    rows = [r for rs in collect(7).values() for r in rs]
    caught = sum(1 for r in rows if r.get("verdict") == "smuggled")
    brand = s.bold("[█] ") if s.color else ""
    out = ["", "  " + brand + s.bold("customs %s" % __version__) + "  " +
           s.dim("catches guesses in your AI agent's web searches"), ""]
    if hook_installed():
        out.append("  " + s.dim("Claude Code") + "   on, %s mode" % cfg["mode"])
    else:
        out.append("  " + s.dim("Claude Code") + "   not set up " + s.dim("· turn it on:") + "  " + name + " install")
    if rows:
        week = "%d search%s checked" % (len(rows), "" if len(rows) == 1 else "es")
        week += " · " + (s.red("%d caught" % caught) if caught else "none caught")
    else:
        week = s.dim("nothing checked yet")
    out += ["  " + s.dim("this week") + "     " + week, ""]
    out += _hints(s, [(name + " demo", "see what it catches"),
                      (name + " check \"<search>\"", "check one search"),
                      (name + " report", "what it caught this week"),
                      (name + " doctor", "check the setup")])
    out += ["", "  " + s.dim("Every command:  %s --help" % name), ""]
    text = "\n".join(out)
    return text if unicode_ok else _asciify(text)


def _hook_scripts():
    """(settings file, python, script) for each customs hook command in Claude Code settings."""
    found = []
    for sp in dict.fromkeys((settings_path(None), settings_path(os.getcwd()))):
        hooks = (read_json(sp, {}) or {}).get("hooks") or {}
        for groups in hooks.values() if isinstance(hooks, dict) else ():
            for g in groups if isinstance(groups, list) else ():
                if not (isinstance(g, dict) and _is_ours(g)):
                    continue
                for h in g.get("hooks", []):
                    parts = [str(h.get("command", ""))] + [str(a) for a in h.get("args", [])]
                    script = None
                    for part in parts:  # a bare path, run_path('...'), or a quoted path in a shell line
                        if re.split(r"[\\/]", part)[-1] in ("customs.py", "blindfold.py"):
                            script = part
                            break
                        m = re.search(r"""(["'])([^"']*[\\/](?:customs|blindfold)\.py)\1""", part) or \
                            re.search(r"""()([^\s"']*[\\/](?:customs|blindfold)\.py)""", part)
                        if m:
                            script = m.group(2)
                            break
                    found.append((sp, str(h.get("command", "")), script))
    return list(dict.fromkeys(found))


DOCTOR_QUERY = "best laptop under $800"  # a guess nobody gave: every working hook catches it


def _our_hooks(sp, event):
    """customs' hook entries for one event in an agent's JSON settings file."""
    hooks = (read_json(sp, {}) or {}).get("hooks") or {}
    groups = hooks.get(event) if isinstance(hooks, dict) else None
    return [h for g in (groups if isinstance(groups, list) else []) if isinstance(g, dict) and _is_ours(g)
            for h in g.get("hooks", []) if isinstance(h, dict)]


def _shell(line):
    """How Gemini CLI and Codex run a hook line: PowerShell on Windows, sh elsewhere."""
    if os.name == "nt":
        import shutil
        return [shutil.which("pwsh") or shutil.which("powershell") or "powershell", "-NoProfile", "-NonInteractive",
                "-Command", line]
    return ["sh", "-c", line]


def _try_hook(argv, event, home):
    """Send one sample search through an installed hook, the way the agent would. Returns "" when the
    guess was caught, else what went wrong. Runs with a throwaway CUSTOMS_HOME: your logs stay as they are."""
    import subprocess
    env = dict(os.environ, CUSTOMS_HOME=home, CUSTOMS_MODE="warn")
    try:
        p = subprocess.run(argv, input=json.dumps(dict(event, session_id="customs-doctor", cwd=os.getcwd())),
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, env=env)
    except subprocess.TimeoutExpired:
        return "the hook took over 30 seconds"
    except (OSError, subprocess.SubprocessError):
        return "the program the hook runs is missing"
    if "$800" in (p.stdout or ""):
        return ""
    err = p.stderr or ""
    if "FileNotFoundError" in err or "No such file" in err or "can't open file" in err:
        return "the customs.py its hook runs is missing"
    if "not recognized" in err or "not found" in err:
        return "the Python its hook runs is missing"
    return "its test search wasn't caught"


def _agent_checks():
    """(agent, how it is set up or None, argv to test it, test event) for every agent customs wires up."""
    out = []
    claude = []
    for sp in dict.fromkeys((settings_path(None), settings_path(os.getcwd()))):
        for h in _our_hooks(sp, "PreToolUse"):
            argv = [str(h.get("command", ""))] + [str(a) for a in h.get("args", [])]
            claude.append((sp, argv if h.get("args") else _shell(argv[0])))
    pre = {"hook_event_name": "PreToolUse", "tool_name": "WebSearch", "tool_input": {"query": DOCTOR_QUERY}}
    out.append(("claude-code", claude, pre))
    sp = os.path.join(codex_home(), "hooks.json")
    out.append(("codex", [(sp, _shell(h["command"])) for h in _our_hooks(sp, "PreToolUse") if h.get("command")],
                dict(pre, tool_name="webrun", tool_input={"search_query": [{"q": DOCTOR_QUERY}]}, turn_id="t")))
    sp = gemini_settings_path()
    out.append(("gemini", [(sp, _shell(h["command"])) for h in _our_hooks(sp, "BeforeTool") if h.get("command")],
                {"hook_event_name": "BeforeTool", "tool_name": "google_web_search", "tool_input": {"query": DOCTOR_QUERY}}))
    sp, oc = opencode_plugin_path(), []
    try:
        with open(sp, encoding="utf-8") as f:
            js = f.read()
        py = re.search(r'^const PYTHON = "(.*)"$', js, re.M)
        boot = re.search(r'^const SCRIPT = "(.*)"$', js, re.M)
        if py and boot:
            script = json.loads('"%s"' % boot.group(1))
            oc.append((sp, [json.loads('"%s"' % py.group(1)), "-c", "import runpy,sys; sys.argv=['customs.py','hook']; "
                            "runpy.run_path(%s, run_name='__main__')" % json.dumps(script)]))
    except (OSError, ValueError):
        pass
    out.append(("opencode", oc, {"hook_event_name": "BeforeTool", "tool_name": "websearch",
                                 "tool_input": {"query": DOCTOR_QUERY}, "agent_name": "OpenCode"}))
    return out


def doctor():
    """Is customs installed, on, and catching guesses in each agent? One line each, a fix for anything
    that isn't right, and a live test: a sample search goes through every installed hook. Exit 1 on a problem."""
    import shutil
    import tempfile
    from concurrent.futures import ThreadPoolExecutor
    s = Style(use_color(), can_unicode())
    name = cli_name()
    rows, problems = [], [0]
    ok, warn_, off = s.bold("✓"), s.bold("!"), s.dim("·")

    def row(mark, label, text, fix=None):
        rows.append("  %s %-15s %s" % (mark, label, text))
        if fix:
            problems[0] += 1
            rows.append("  %s %-15s %s" % (" ", "", s.dim("fix: ") + s.bold(fix)))

    v = sys.version_info
    py_ok = v >= (3, 9)
    row(ok if py_ok else warn_, "customs", "%s %s" % (__version__, s.dim("· Python %d.%d · %s" % (v[0], v[1], _shown(
        os.path.realpath(__file__))))), None if py_ok else "install Python 3.9 or newer, then run the installer again")
    if name != "customs":
        row(off, "command", s.dim("\"customs\" is not on PATH; run it as: %s" % name))

    checks = _agent_checks()
    home = tempfile.mkdtemp(prefix="customs-doctor-")
    try:
        with ThreadPoolExecutor(max_workers=8) as pool:
            jobs = {(aid, i): pool.submit(_try_hook, argv, ev, home)
                    for aid, setups, ev in checks for i, (_, argv) in enumerate(setups)}
            results = {k: f.result() for k, f in jobs.items()}
    finally:
        shutil.rmtree(home, ignore_errors=True)

    wired = 0
    for aid, setups, _ in checks:
        agent = next(a for a in AGENTS if a["id"] == aid)
        label = agent["name"]
        if not setups:
            if agent_found(agent):
                row(warn_, label, "installed, but customs isn't set up for it", "%s install" % name)
            else:
                row(off, label, s.dim("not installed"))
            continue
        wired += 1
        for i, (sp, _) in enumerate(setups):
            err = results[(aid, i)]
            where = s.dim(" · " + _shown(sp)) if aid == "claude-code" and len(setups) > 1 else ""
            if err:
                row(warn_, label, err, "run the install line again (README, Install)" if "missing" in err
                    else "%s install" % name)
            elif aid == "codex":
                row(ok, label, "on, and it caught a test guess " +
                    s.dim("· approve it once in Codex: /hooks"))
            else:
                row(ok, label, "on, and it caught a test guess" + where)
    plugin = _plugin_installed()
    if plugin:
        wired += 1
        if any(c[1] for c in checks if c[0] == "claude-code"):
            row(warn_, "plugin", "customs is set up twice in Claude Code (settings and the plugin)",
                "%s uninstall, or: claude plugin uninstall customs@customs" % name)
        else:
            row(ok, "plugin", "installed in Claude Code")
    if not wired:
        row(warn_, "agents", "customs isn't set up for any agent yet", "%s install" % name)

    cfg = load_config()
    src = s.dim(" (set by CUSTOMS_MODE)") if os.environ.get("CUSTOMS_MODE") else ""
    other = "block" if cfg["mode"] != "block" else "warn"
    mark = warn_ if cfg["mode"] == "off" else ok
    row(mark, "mode", MODE_LINE.get(cfg["mode"], cfg["mode"]) + src,
        "%s mode warn" % name if cfg["mode"] == "off" else None)
    if cfg["mode"] != "off":
        rows.append("  %s %-15s %s" % (" ", "", s.dim("change it: %s mode %s" % (name, other))))
    try:
        cutoff = time.time() - 7 * 86400
        with open(path("errors.log"), encoding="utf-8", errors="replace") as f:
            errs = [ln for ln in f if ln[:1].isdigit() and _parse_ts(ln.split(" ", 1)[0]) >= cutoff]
    except OSError:
        errs = []
    if errs:
        row(warn_, "errors", "%d in the last 7 days; the last: %s" % (len(errs), errs[-1].strip()[20:80]),
            "read %s, or report it with the steps that cause it" % _shown(path("errors.log")))
    sessions = list_sessions()
    last = time.strftime("%b %d, %H:%M", time.localtime(os.path.getmtime(path("logs", sessions[-1] + ".jsonl")))) \
        if sessions else None

    brand = s.bold("[█] ") if s.color else ""
    out = ["", "  " + brand + s.bold("customs doctor"), ""] + rows + [""]
    if problems[0]:
        out.append("  " + s.bold("%d thing%s to fix." % (problems[0], "" if problems[0] == 1 else "s")) +
                   " " + s.dim("Run the fix, then %s doctor again." % name))
    else:
        out.append("  " + s.bold("Everything is set up.") + " " +
                   s.dim("Last search checked: %s." % last if last else "No searches checked yet; restart your agent."))
    out.append("")
    text = "\n".join(out)
    print(text if s.unicode_ok else _asciify(text))
    return 1 if problems[0] else 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def render_help():
    n = cli_name()
    rows = [
        ("demo", "see what it catches, on four everyday searches"),
        ("check SEARCH [-c TEXT]", "check one search; -c is what was asked or read"),
        ("      [--json] [-v] [--strict]", "exit 1 = caught, 0 = cleared"),
        ("report [--days N | --all]", "what it caught (--last: every search in a session)"),
        ("report --share", "opt-in: post your numbers to the community board"),
        ("mode [MODE]", "observe, warn (default), block, rewrite or off"),
        ("doctor", "check the setup; exit 1 on a problem"),
        ("agents [--md]", "the agents customs knows, and which are here"),
        ("install [--project DIR]", "turn it on for Claude Code (--dry-run: show, don't write)"),
        ("uninstall [--project DIR]", "remove it (--all: logs and settings too)"),
        ("version", "print the version"),
    ]
    out = ["customs %s: catches guesses in your AI agent's web searches." % __version__, "",
           "Usage: %s <command>" % n, ""]
    out += ["  %-31s %s" % r for r in rows]
    out += ["", "Any other agent: run `%s check --json \"<search>\" -c \"<context>\"` before" % n,
            "each search, or `from customs import check` in Python."]
    return "\n".join(out)


COMMANDS = ("demo", "check", "report", "mode", "doctor", "agents", "install", "uninstall", "version", "help")


def main(argv):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles
        except (AttributeError, ValueError):
            pass
    if not argv:
        print(render_home(use_color(), can_unicode()))
        return 0
    if argv[0] in ("-h", "--help", "help"):
        print(render_help())
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "hook":
        return run_hook(args[0] if args else None)
    if cmd in ("version", "--version", "-V"):
        print("customs %s" % __version__)
        return 0
    if cmd == "doctor":
        return doctor()
    if cmd == "agents":
        print(agents_table_md() if "--md" in args else render_agents(use_color(), can_unicode()))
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
        query = " ".join(words).strip()
        if not words and not sys.stdin.isatty():  # `echo QUERY | customs check`
            query = sys.stdin.read().strip()
        if not query:
            print("  customs check needs a search, for example:\n"
                  "    %s check 'best laptop under $800' -c 'which laptop should I buy?'" % cli_name(),
                  file=sys.stderr)
            return 2
        res = check(query, context, act_on)
        if as_json:
            print(json.dumps(res, ensure_ascii=not can_unicode()))
        else:
            print(render_check(res, use_color(), can_unicode(), notes=verbose, tip=not context.strip()))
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
            if not sessions and (as_md or target == "--last"):
                if as_md:
                    print("No sessions logged yet in %s" % path("logs"))
                else:
                    print(render_session(None, use_color(), can_unicode()))
                return 0
            sid = sessions[-1] if target == "--last" else target
            print(render_report(sid) if as_md else
                  render_session(sid, use_color(), can_unicode(), latest=target == "--last"))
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
                print("customs: %r is not a mode. Choose one of: %s" % (a, ", ".join(MODES)), file=sys.stderr)
                return 2
        if args:
            write_json(path("config.json"), cfg)
        eff = load_config()
        s = Style(use_color(), can_unicode())
        out = ["", "  " + s.dim("mode") + "      " + (s.bold("now ") if args else "") + MODE_LINE.get(eff["mode"], eff["mode"]),
               "  " + s.dim("catches") + "   " + ", ".join(eff["act_on"])]
        if os.environ.get("CUSTOMS_MODE"):
            out.append("  " + s.dim("note") + "      CUSTOMS_MODE=%s is set and wins over this setting" % os.environ["CUSTOMS_MODE"])
        out += ["", "  " + s.dim("change it:") + "  %s mode observe | warn | block | rewrite | off" % cli_name(), ""]
        text = "\n".join(out)
        print(text if s.unicode_ok else _asciify(text))
        return 0
    if cmd in ("install", "uninstall"):
        project, command = None, None
        if "--project" in args:
            i = args.index("--project")
            project = args[i + 1] if i + 1 < len(args) else "."
        if "--command" in args:
            i = args.index("--command")
            command = args[i + 1] if i + 1 < len(args) else None
        script = None
        if "--script" in args:  # the installers' dry run: the hook will point at this file
            i = args.index("--script")
            script = args[i + 1] if i + 1 < len(args) else None
        dry = "--dry-run" in args or os.environ.get("CUSTOMS_DRY_RUN", "") not in ("", "0")
        return install(project, uninstall=(cmd == "uninstall"), command=command, dry_run=dry, script=script,
                       everything=bool({"--all", "--purge"} & set(args)))
    import difflib
    near = difflib.get_close_matches(cmd.lstrip("-"), COMMANDS, n=1)
    print("customs: %r is not a command.%s Run `%s --help` to see them all." % (
        cmd, " Did you mean `%s`?" % near[0] if near else "", cli_name()), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
