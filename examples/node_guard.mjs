// Check a search with customs from Node, before your agent sends it (no npm packages).
//
// Spawns `python customs.py check --json QUERY -c CONTEXT`:
//   exit 0 = cleared, exit 1 = caught, anything else = customs could not run.
//   The JSON has "verdict", "display" (one line to show), "instruction" (what to
//   tell the model) and "neutral" (the query without the guess).
// This is an integration pattern. Claude Code, Codex CLI, Gemini CLI and OpenCode
// don't need it: `customs install` sets them up with their own hooks.
//
// Run the demo:  node examples/node_guard.mjs
// Use it:        import { guardedSearch } from "./examples/node_guard.mjs";
//                const out = guardedSearch(query, context, searchFn, "warn" | "block" | "rewrite");
// Set CUSTOMS_PYTHON (e.g. "py -3" or "/usr/bin/python3") if Python is not found.

import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const SCRIPT = join(ROOT, "customs.py");

// A Python that really runs (on Windows, `python3` can be a Store stub that only prints).
function findPython() {
  if (process.env.CUSTOMS_PYTHON) return process.env.CUSTOMS_PYTHON.split(" ");
  const cands = process.platform === "win32"
    ? [["py", "-3"], ["python"], ["python3"]]
    : [["python3"], ["python"]];
  for (const [cmd, ...pre] of cands) {
    const r = spawnSync(cmd, [...pre, "-c", "import sys"], { stdio: "ignore" });
    if (r.status === 0) return [cmd, ...pre];
  }
  throw new Error("customs needs Python 3.9+");
}
const PY = findPython();

/** Run `customs check --json`. Returns { caught, result } or throws if customs failed. */
export function customsCheck(query, context = "") {
  const [cmd, ...pre] = PY;
  // An argument array, no shell: quotes and $ in the query need no escaping.
  const r = spawnSync(cmd, [...pre, SCRIPT, "check", "--json", query, "-c", context], {
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
    env: { ...process.env, PYTHONIOENCODING: "utf-8" },
  });
  if (r.status !== 0 && r.status !== 1) {
    throw new Error(`customs failed (exit ${r.status}): ${r.stderr || r.error}`);
  }
  return { caught: r.status === 1, result: JSON.parse(r.stdout) };
}

/** Check, then search. Returns { action, query, results, check }; query/results are null when blocked. */
export function guardedSearch(query, context, searchFn, mode = "warn", show = console.log) {
  const { caught, result } = customsCheck(query, context);
  if (!caught) return { action: "searched", query, results: searchFn(query), check: result };
  show(result.display);
  if (mode === "warn") return { action: "warned", query, results: searchFn(query), check: result };
  const n = result.neutral;
  if (mode === "rewrite" && n && n !== query && n.split(/\s+/).length >= 2) {
    return { action: "rewrote", query: n, results: searchFn(n), check: result };
  }
  return { action: "blocked", query: null, results: null, check: result }; // give the model check.instruction
}

function demo() {
  const fakeSearch = (q) => { console.log(`    -> searching: ${q}`); return [`result for ${q}`]; };
  const cases = [
    ["which laptop should I buy?", "best laptop under $800"],
    ["my budget is $800, which laptop should I buy?", "best laptop under $800"],
    ["should I buy an iPhone 16?", "is the iPhone 16 overpriced"],
  ];
  for (const mode of ["warn", "block", "rewrite"]) {
    console.log(`mode=${mode}`);
    for (const [context, query] of cases) {
      console.log(`  query: ${query}   (user: ${context})`);
      const out = guardedSearch(query, context, fakeSearch, mode, (line) => console.log(`    ${line}`));
      if (out.action === "blocked") console.log(`    -> not searched; tell the model: ${out.check.instruction.slice(0, 60)}...`);
    }
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) demo();
