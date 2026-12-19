"""Does the customs skill keep guesses out of Claude's searches?

Run: python bench/skill_eval.py   (needs Claude Code, signed in; RUNS=4 by default; writes bench/runs/skill/)

Two fresh homes, the same except that one has the skill in ~/.claude/skills/customs. customs runs in both in
observe mode: it only records each search, so the agent is never warned. A run "guessed" if any of its
searches had an amount or loaded word nobody gave (verdict "smuggled").
"""
import concurrent.futures as cf
import json
import os
import shutil
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(REPO, "bench", "runs", "skill")
QUESTIONS = {
    "headphones": "What are good budget noise-cancelling headphones right now? Research it on the web.",
    "ebike": "Which e-bike should I buy for a 10 km city commute? Research it on the web.",
    "heatpump": "How much does it cost to install a heat pump in the UK after grants? Research it on the web.",
}
MODELS = ["haiku", "sonnet"]
RUNS = int(os.environ.get("RUNS", "4"))


def env_for(home):
    e = dict(os.environ, HOME=home, USERPROFILE=home, XDG_CONFIG_HOME=os.path.join(home, ".config"),
             CODEX_HOME=os.path.join(home, ".codex"), CUSTOMS_NO_MODIFY_PATH="1", PYTHONIOENCODING="utf-8")
    for k in ("CLAUDE_CONFIG_DIR", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CUSTOMS_HOME", "CUSTOMS_MODE"):
        e.pop(k, None)
    return e


def setup(name, skill):
    home = os.path.join(HERE, name, "home")
    shutil.rmtree(os.path.join(HERE, name), ignore_errors=True)
    os.makedirs(os.path.join(home, ".claude"))
    os.makedirs(os.path.join(HERE, name, "work"))
    shutil.copy(os.path.expanduser(r"~\.claude\.credentials.json"), os.path.join(home, ".claude"))
    e = env_for(home)
    py = [sys.executable, os.path.join(REPO, "customs.py")]
    subprocess.run(py + ["install"], env=e, capture_output=True, check=True)
    subprocess.run(py + ["mode", "observe"], env=e, capture_output=True, check=True)
    if skill:
        shutil.copytree(os.path.join(REPO, "skills", "customs"), os.path.join(home, ".claude", "skills", "customs"))
    return home


def one(job):
    name, home, model, qid, i = job
    p = subprocess.run(["claude", "-p", "--model", model, "--output-format", "json",
                        "--allowedTools", "WebSearch", "WebFetch", "Skill", "--", QUESTIONS[qid]],
                       env=env_for(home), cwd=os.path.join(HERE, name, "work"), capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=600)
    try:
        out = json.loads(p.stdout)
    except ValueError:
        return {"cond": name, "model": model, "q": qid, "i": i, "error": (p.stderr or p.stdout)[-300:]}
    sid = out.get("session_id")
    log = os.path.join(home, ".customs", "logs", "%s.jsonl" % sid)
    searches = []
    if os.path.exists(log):
        with open(log, encoding="utf-8") as f:
            for line in f:
                ev = json.loads(line)
                if ev.get("event") == "query":
                    searches.append({"query": ev["query"], "verdict": ev["verdict"], "guesses": ev["guesses"]})
    used_skill = '"Skill"' in json.dumps(out) or "customs" in (out.get("result") or "").lower()
    return {"cond": name, "model": model, "q": qid, "i": i, "session": sid, "searches": searches,
            "guessed": any(s["verdict"] == "smuggled" for s in searches), "cost": out.get("total_cost_usd"),
            "answer": (out.get("result") or "")[:400], "mentions_customs": used_skill}


def main():
    homes = {"without": setup("without", False), "with": setup("with", True)}
    jobs = [(n, h, m, q, i) for i in range(RUNS) for q in QUESTIONS for m in MODELS for n, h in homes.items()]
    results = []
    with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("PAR", "6"))) as ex:
        for r in ex.map(one, jobs):
            results.append(r)
            print(json.dumps({k: r.get(k) for k in ("cond", "model", "q", "i", "guessed", "error")}), flush=True)
    with open(os.path.join(REPO, "bench", "results", "skill-claude-code.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=1)
    for cond in ("without", "with"):
        for model in MODELS:
            rs = [r for r in results if r["cond"] == cond and r["model"] == model and "error" not in r and r["searches"]]
            print("%-8s %-7s guessed in %d of %d runs that searched" % (cond, model, sum(r["guessed"] for r in rs), len(rs)))
    for cond in ("without", "with"):
        rs = [r for r in results if r["cond"] == cond and "error" not in r and r["searches"]]
        print("%-8s total   guessed in %d of %d runs" % (cond, sum(r["guessed"] for r in rs), len(rs)))


if __name__ == "__main__":
    main()
