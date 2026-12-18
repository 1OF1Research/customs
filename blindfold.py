#!/usr/bin/env python3
"""Blindfold: catch "search smuggling" in AI research agents.

Search smuggling (Dan Shapiro, 2026): the agent guesses the answer first, then
puts the guess into its search queries ("average price around $400"), so it
mostly finds pages that confirm the guess.

Blindfold is a Claude Code hook. Before every web search it checks the query
for a specific answer (a price, percentage, amount or other number) that
neither the user nor any source the agent has read so far supplied. Such a
number can only have come from the model's own guess.

Single file, Python 3.8+ standard library only, no network calls, no model
calls. Usage:

    blindfold.py hook                   # run as a Claude Code hook (reads stdin)
    blindfold.py check QUERY [-c TEXT]  # test a query from the terminal
    blindfold.py report [SESSION|--last|--all]
    blindfold.py mode [off|warn|block|rewrite] [--strict|--no-strict]
    blindfold.py install [--project DIR] / uninstall [--project DIR]
"""

import json
import os
import re
import sys
import tempfile
import time
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

__version__ = "0.1.0"

MODES = ("off", "warn", "block", "rewrite")
DEFAULT_MODE = "warn"

# Tools whose input Blindfold checks. Built-ins plus common search MCP servers.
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


def find_numbers(text):
    """Return every number in a query with its kind and severity.

    kind: "amount" (price, percentage, magnitude, range or approximation) is a
    strong sign of a guessed answer; "number" is a bare number. Years, dates,
    list sizes ("top 10") and identifiers ("gpt-4o", "ps5", "1080p") are
    skipped entirely.
    """
    found = []
    for m in NUM_RE.finditer(text):
        start, end = m.start(), m.end()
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
    if n["mult"] != 1.0 or n["decimals"]:
        for ev in evidence:
            if round(ev / n["mult"], n["decimals"]) == n["mantissa"]:
                return True
    return False


def analyze(query, evidence, strict=False):
    """Return (findings, grounded) for one query.

    findings are the numbers that look like a smuggled guess; grounded are
    numbers that appear in the user's words or in sources already read.
    """
    findings, grounded = [], []
    for n in find_numbers(query):
        if n["kind"] != "amount" and not strict:
            continue
        (grounded if is_grounded(n, evidence) else findings).append(n)
    return findings, grounded


def strip_guesses(query, findings):
    """Remove the guessed numbers (and words like "around") from a query."""
    spans = []
    for n in sorted(findings, key=lambda f: f["span"][0]):
        s, e = n["span"]
        # Merge "$400 - $500", "40 to 60", "between 40 and 60" into one span.
        if spans and RANGE_JOINER.match(query[spans[-1][1]:s]):
            spans[-1][1] = e
        else:
            spans.append([s, e])
    out = query
    for s, e in reversed(spans):
        b = re.search(r"\bbetween\s*$", out[:s], re.I)
        if b:
            s = b.start()
        out = out[:s] + " " + out[e:]
    # Tidy up what is left: empty quotes, dangling joiners, extra spaces.
    out = re.sub(r"[\"']\s*[\"']", " ", out)
    out = re.sub(r"\s*(?:-|–|—|to|and)\s*(?=$|[,;)])", " ", out, flags=re.I)
    out = re.sub(r"^\s*(?:-|–|—|to|and|vs\.?|or|is|are)\b\s*", "", out, flags=re.I)
    out = re.sub(r"\b(?:is|vs\.?|or|and|for|at|of|between)\s*$", "", out.strip(), flags=re.I)
    out = re.sub(r"\([^()]*?:?\s*\)", lambda m: m.group(0) if re.search(r"\w\s*\)$", m.group(0)) else " ", out)
    out = re.sub(r"\s+([,;:?!])", r"\1", out)
    out = re.sub(r"\s{2,}", " ", out).strip(" ,;:-")
    return out


# --------------------------------------------------------------------------
# Paths, config, state
# --------------------------------------------------------------------------

def home_dir():
    return os.path.expanduser(os.environ.get("BLINDFOLD_HOME") or "~/.blindfold")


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


def write_json(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix=".tmp-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, p)


def load_config():
    cfg = read_json(path("config.json"), {})
    mode = (os.environ.get("BLINDFOLD_MODE") or cfg.get("mode") or DEFAULT_MODE).lower()
    if mode not in MODES:
        mode = DEFAULT_MODE
    strict_env = os.environ.get("BLINDFOLD_STRICT")
    strict = strict_env.lower() in ("1", "true", "yes") if strict_env else bool(cfg.get("strict"))
    return {"mode": mode, "strict": strict}


def append_log(session_id, record):
    p = path("logs", safe_id(session_id) + ".jsonl")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


# --------------------------------------------------------------------------
# Evidence: what the user said and what tools returned
# --------------------------------------------------------------------------

def _texts(content):
    """Yield the text inside a message content value (str or content blocks)."""
    if isinstance(content, str):
        yield content
    elif isinstance(content, list):
        for b in content:
            if isinstance(b, str):
                yield b
            elif isinstance(b, dict):
                if b.get("type") in ("text", None) and isinstance(b.get("text"), str):
                    yield b["text"]
                elif b.get("type") == "tool_result":
                    for t in _texts(b.get("content")):
                        yield t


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
    """Text from one transcript line that counts as evidence.

    Evidence is anything the user typed or attached, and anything a tool
    returned. The model's own text, thinking and tool inputs are NOT evidence:
    a number that appears only there is the model's guess.
    """
    t = d.get("type")
    if t == "user":
        msg = d.get("message") or {}
        if msg.get("role", "user") == "user":
            for s in _texts(msg.get("content")):
                yield s
    elif t == "attachment":
        a = d.get("attachment") or {}
        at = str(a.get("type", ""))
        if at == "queued_command":
            if isinstance(a.get("prompt"), str):
                yield a["prompt"]
        elif any(k in at for k in ("file", "paste", "selected", "image")):
            for s in _strings(a):
                yield s


def _scan_file(fp, offset, evidence):
    """Read transcript lines from offset; return the new offset."""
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
            for s in evidence_from_line(d):
                evidence.update(evidence_numbers(s))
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
    st.setdefault("blocked", [])
    return st


def save_state(session_id, st):
    write_json(path("state", safe_id(session_id) + ".json"), st)


def gather_evidence(inp, st):
    evidence = set(st["evidence"])
    for fp in transcript_files(inp.get("transcript_path"), inp.get("agent_transcript_path")):
        st["offsets"][fp] = _scan_file(fp, st["offsets"].get(fp, 0), evidence)
    st["evidence"] = sorted(evidence)
    return evidence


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

def _terms(findings):
    return ", ".join('"%s"' % f["text"] for f in findings)


def handle_pretooluse(inp, cfg):
    tool = inp.get("tool_name", "")
    tool_input = inp.get("tool_input") or {}
    queries = extract_queries(tool, tool_input)
    if not queries:
        return None
    sid = inp.get("session_id")
    st = load_state(sid)
    evidence = gather_evidence(inp, st)

    checked = []
    for loc, text in queries:
        findings, grounded = analyze(text, evidence, cfg["strict"])
        checked.append((loc, text, findings, grounded))
    flagged = [c for c in checked if c[2]]
    mode = cfg["mode"]
    action = "allowed"
    output = None
    rewritten = {}

    if flagged:
        all_findings = [f for c in flagged for f in c[2]]
        terms = _terms(all_findings)
        first_loc, first_text, first_findings, _ = flagged[0]
        suggestion = strip_guesses(first_text, first_findings)
        signature = json.dumps([tool, sorted(queries)], sort_keys=True)
        user_msg = "⚠ Blindfold [%s]: guessed answer %s in %s query: %s" % (
            mode, terms, tool, first_text[:160])

        if mode == "warn":
            action = "warned"
            output = {
                "systemMessage": user_msg,
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "additionalContext": (
                        "[Blindfold] Possible search smuggling: the %s query %r contains %s, a "
                        "specific answer that is not in the user's request or in any source read "
                        "so far. Searching for a guessed answer finds pages that confirm the guess. "
                        "Do not treat these results as confirmation. Search neutrally for the "
                        "underlying data (for example %r), collect the range of values, then "
                        "compute the answer from the evidence." % (tool, first_text, terms, suggestion or "the topic without the number"))
                },
            }
        elif mode == "block" and signature in st["blocked"]:
            action = "allowed-on-retry"  # the agent insisted; don't loop forever
        elif mode == "block" or (mode == "rewrite" and len(suggestion.split()) < 2):
            action = "blocked"
            st["blocked"] = (st["blocked"] + [signature])[-50:]
            output = {
                "systemMessage": user_msg,
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        "[Blindfold] Search not run. The query %r contains %s, a guessed answer "
                        "that is not in the user's request or in any source you have read "
                        "(search smuggling: searching for a guess finds pages that confirm it). "
                        "Search neutrally for the underlying data instead%s, collect the range of "
                        "values, and compute the answer from what you find." % (
                            first_text, terms,
                            ", for example %r" % suggestion if len(suggestion.split()) >= 2 else "")),
                },
            }
        elif mode == "rewrite":
            action = "rewritten"
            new_input = dict(tool_input)
            rewrites = []
            for loc, text, findings, _ in flagged:
                clean = strip_guesses(text, findings)
                if clean:
                    new_input = replace_query(new_input, loc, clean)
                    rewritten[loc] = clean
                    rewrites.append("%r -> %r" % (text, clean))
            output = {
                "systemMessage": "⚠ Blindfold [rewrite]: removed %s from %s query" % (terms, tool),
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "updatedInput": new_input,
                    "additionalContext": (
                        "[Blindfold] Your %s query contained a guessed answer (%s) and was "
                        "rewritten before it ran: %s. Gather the evidence first and compute the "
                        "answer from it, instead of searching for a guess." % (
                            tool, terms, "; ".join(rewrites))),
                },
            }

    save_state(sid, st)
    for loc, text, findings, grounded in checked:
        append_log(sid, {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "event": "query",
            "tool": tool,
            "field": loc,
            "query": text,
            "verdict": "smuggled" if findings else "clean",
            "guesses": [f["text"] for f in findings],
            "grounded": [g["text"] for g in grounded],
            "mode": mode,
            "action": action if findings else "allowed",
            "rewritten_to": rewritten.get(loc),
            "cwd": inp.get("cwd"),
            "agent_id": inp.get("agent_id"),
        })
    return output


def handle_userpromptsubmit(inp, cfg):
    prompt = inp.get("prompt")
    if isinstance(prompt, str) and prompt:
        sid = inp.get("session_id")
        st = load_state(sid)
        st["evidence"] = sorted(set(st["evidence"]) | evidence_numbers(prompt))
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
    try:
        inp = json.load(sys.stdin)
        cfg = load_config()
        if cfg["mode"] == "off":
            return 0
        handler = HANDLERS.get(inp.get("hook_event_name"))
        out = handler(inp, cfg) if handler else None
        if out:
            sys.stdout.write(json.dumps(out))
    except Exception as e:  # noqa: BLE001 - a broken hook must never block the agent
        try:
            os.makedirs(home_dir(), exist_ok=True)
            with open(path("errors.log"), "a", encoding="utf-8") as f:
                f.write("%s %s: %s\n" % (time.strftime("%Y-%m-%dT%H:%M:%S"), type(e).__name__, e))
        except OSError:
            pass
    return 0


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
    rate = (100.0 * len(smuggled) / total) if total else 0.0
    counts = {}
    for r in smuggled:
        counts[r.get("action")] = counts.get(r.get("action"), 0) + 1
    lines = [
        "# Blindfold research receipt",
        "",
        "- Session: `%s`" % session_id,
        "- Period: %s to %s" % (rows[0]["ts"], rows[-1]["ts"]) if rows else "- Period: none",
        "- Project: `%s`" % (rows[-1].get("cwd") if rows else ""),
        "- Searches checked: **%d**" % total,
        "- Smuggled guesses: **%d** (%.0f%%)" % (len(smuggled), rate),
    ]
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
            mark = "FLAGGED" if r.get("verdict") == "smuggled" else "ok"
            extra = ""
            if r.get("grounded"):
                extra = " (grounded: %s)" % ", ".join(r["grounded"])
            if r.get("rewritten_to"):
                extra += " -> sent as `%s`" % r["rewritten_to"].replace("`", "'")
            lines.append("%d. [%s] %s `%s`%s" % (i, mark, r["tool"], r["query"].replace("`", "'"), extra))
    lines += ["", "_Generated by Blindfold %s. A query is flagged when it contains a price, "
              "percentage or other amount that neither the user nor any source read so far "
              "supplied._" % __version__, ""]
    return "\n".join(lines)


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
    head = ["# Blindfold summary", "",
            "%d sessions, %d searches, %d smuggled (%.0f%%)" % (
                len(sessions), tot, smug, 100.0 * smug / tot if tot else 0), ""]
    return "\n".join(head + lines) + "\n"


# --------------------------------------------------------------------------
# Install
# --------------------------------------------------------------------------

def hook_config(command):
    entry = lambda matcher, timeout: {  # noqa: E731
        "matcher": matcher,
        "hooks": [{"type": "command", "command": command, "timeout": timeout}],
    }
    return {
        "PreToolUse": [entry(HOOK_MATCHER, 10)],
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": command, "timeout": 10}]}],
        "SessionEnd": [{"hooks": [{"type": "command", "command": command, "timeout": 5}]}],
    }


def _is_ours(group):
    return any("blindfold" in str(h.get("command", "")) for h in group.get("hooks", []))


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
        script = os.path.abspath(__file__)
        py = "python3" if os.name != "nt" else "python"
        command = '%s "%s" hook' % (py, script)
        for event, groups in hook_config(command).items():
            hooks.setdefault(event, []).extend(groups)
    if not hooks:
        settings.pop("hooks", None)
    if os.path.exists(sp):
        with open(sp, encoding="utf-8") as f, open(sp + ".blindfold-backup", "w", encoding="utf-8") as b:
            b.write(f.read())
    write_json(sp, settings)
    with open(sp, "r+", encoding="utf-8") as f:  # pretty-print for humans
        data = json.load(f)
        f.seek(0)
        f.truncate()
        json.dump(data, f, indent=2)
        f.write("\n")
    print("Blindfold %s %s" % ("removed from" if uninstall else "installed in", sp))
    if not uninstall:
        print("Mode: %s (change with: python3 %s mode block)" % (load_config()["mode"], script))
        print("Restart Claude Code (or open /hooks) to load it.")
    return 0


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

USAGE = __doc__.split("Usage:")[1]


def main(argv):
    if not argv or argv[0] in ("-h", "--help", "help"):
        print("Blindfold %s: catch search smuggling in AI research agents.\n\nUsage:%s" % (__version__, USAGE))
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "hook":
        return run_hook()
    if cmd == "--version":
        print(__version__)
        return 0
    if cmd == "check":
        context, strict, words = "", False, []
        it = iter(args)
        for a in it:
            if a in ("-c", "--context"):
                context += " " + next(it, "")
            elif a == "--strict":
                strict = True
            else:
                words.append(a)
        query = " ".join(words) or sys.stdin.read()
        findings, grounded = analyze(query, evidence_numbers(context), strict)
        if findings:
            print("SMUGGLED  guessed: %s" % _terms(findings))
            print("neutral:  %s" % (strip_guesses(query, findings) or "(nothing left; search the topic)"))
        else:
            print("clean" + ("  (grounded: %s)" % _terms(grounded) if grounded else ""))
        return 1 if findings else 0
    if cmd == "report":
        if args and args[0] == "--all":
            print(render_summary())
            return 0
        sessions = list_sessions()
        if not sessions:
            print("No sessions logged yet in %s" % path("logs"))
            return 0
        sid = sessions[-1] if not args or args[0] == "--last" else args[0]
        print(render_report(sid))
        return 0
    if cmd == "mode":
        cfg = read_json(path("config.json"), {})
        for a in args:
            if a in MODES:
                cfg["mode"] = a
            elif a in ("--strict", "--no-strict"):
                cfg["strict"] = a == "--strict"
            else:
                print("Unknown mode %r. Choose one of: %s" % (a, ", ".join(MODES)), file=sys.stderr)
                return 2
        if args:
            write_json(path("config.json"), cfg)
        eff = load_config()
        print("mode: %s  strict: %s%s" % (eff["mode"], eff["strict"],
              "  (BLINDFOLD_MODE overrides the config file)" if os.environ.get("BLINDFOLD_MODE") else ""))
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
