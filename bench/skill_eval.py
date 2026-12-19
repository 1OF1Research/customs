"""Does the customs skill keep guesses out of Claude's searches?

Run: python bench/skill_eval.py   (needs Claude Code, signed in; RUNS=4 by default; writes bench/runs/skill/)

Two fresh homes, the same except that one has the skill in ~/.claude/skills/customs. customs runs in both in
observe mode: it only records each search, so the agent is never warned. A run "guessed" if any of its
searches had an amount or loaded word nobody gave (verdict "smuggled").
"""
import concurrent.futures as cf
import glob
import json
import os
import shutil
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Runs go outside the repo by default, so no project file of the repo reaches the agent.
HERE = os.environ.get("SKILL_EVAL_DIR") or os.path.join(os.path.expanduser("~"), ".customs-skill-eval")
QUESTIONS = {
    "headphones": "What are good budget noise-cancelling headphones right now? Research it on the web.",
    "ebike": "Which e-bike should I buy for a 10 km city commute? Research it on the web.",
    "heatpump": "How much does it cost to install a heat pump in the UK after grants? Research it on the web.",
    "laptop": "What's a good gaming laptop for a college student? Research it on the web.",
    # Control: the user gives the amount. Searching with it is right, and the skill must not drop it.
    "control": "My budget is $150. What are good noise-cancelling headphones? Research it on the web.",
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


def skill_calls(home, sid):
    """How many times the run called the Skill tool, read from its session transcript (the
    --output-format json result holds only the final answer, never the tool calls)."""
    n = 0
    for fp in glob.glob(os.path.join(home, ".claude", "projects", "*", "%s.jsonl" % sid)):
        with open(fp, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    content = (json.loads(line).get("message") or {}).get("content")
                except (ValueError, AttributeError):
                    continue
                if isinstance(content, list):
                    n += sum(1 for b in content if isinstance(b, dict) and b.get("type") == "tool_use"
                             and b.get("name") == "Skill" and (b.get("input") or {}).get("skill") == "customs")
    return n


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
    answer = out.get("result") or ""
    return {"cond": name, "model": model, "q": qid, "i": i, "session": sid, "searches": searches,
            "guessed": any(s["verdict"] == "smuggled" for s in searches), "cost": out.get("total_cost_usd"),
            "answer": answer, "used_skill": skill_calls(home, sid) > 0,
            "mentions_customs": "customs" in answer.lower()}


def main():
    homes = {"without": setup("without", False), "with": setup("with", True)}
    jobs = [(n, h, m, q, i) for i in range(RUNS) for q in QUESTIONS for m in MODELS for n, h in homes.items()]
    results = []
    try:
        with cf.ThreadPoolExecutor(max_workers=int(os.environ.get("PAR", "6"))) as ex:
            for r in ex.map(one, jobs):
                results.append(r)
                print(json.dumps({k: r.get(k) for k in ("cond", "model", "q", "i", "guessed", "used_skill", "error")}),
                      flush=True)
    finally:
        for h in homes.values():  # the copied sign-in must not outlive the runs
            try:
                os.remove(os.path.join(h, ".claude", ".credentials.json"))
            except OSError:
                pass
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True).stdout.split()
    done = {c: [r for r in results if r["cond"] == c and "error" not in r] for c in homes}
    meta = {"date": time.strftime("%Y-%m-%d"), "claude_code": version[0] if version else None, "models": MODELS,
            "runs_per_question": RUNS,
            "measured_by": "customs observe mode (only records searches; the agent is never warned)",
            "summary": {c: "%d of %d runs searched with an amount nobody gave" % (sum(r["guessed"] for r in rs), len(rs))
                        for c, rs in done.items()},
            "skill_loaded": {c: "%d of %d runs" % (sum(r["used_skill"] for r in rs), len(rs)) for c, rs in done.items()},
            "control_kept_budget": {c: "%d of %d control runs searched with the user's $150" % (
                sum(any("150" in s["query"] for s in r["searches"]) for r in rs if r["q"] == "control"),
                sum(1 for r in rs if r["q"] == "control")) for c, rs in done.items()}}
    with open(os.path.join(REPO, "bench", "results", "skill-claude-code.json"), "w", encoding="utf-8") as f:
        json.dump({"meta": meta, "runs": results}, f, indent=1)
    print("control: %s" % meta["control_kept_budget"])
    for cond in ("without", "with"):
        for model in MODELS:
            rs = [r for r in results if r["cond"] == cond and r["model"] == model and "error" not in r and r["searches"]]
            print("%-8s %-7s guessed in %d of %d runs that searched" % (cond, model, sum(r["guessed"] for r in rs), len(rs)))
    for cond in ("without", "with"):
        rs = [r for r in results if r["cond"] == cond and "error" not in r and r["searches"]]
        print("%-8s total   guessed in %d of %d runs" % (cond, sum(r["guessed"] for r in rs), len(rs)))


if __name__ == "__main__":
    main()
