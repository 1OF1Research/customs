#!/usr/bin/env python3
"""Run the Customs hook exactly as Claude Code would, from a settings.json.

Reads the PreToolUse hook that `customs install` wrote, spawns it in exec
form (no shell), sends a smuggled query and checks the hook blocks it.

    python tests/smoke_installed.py ~/.claude/settings.json
"""

import json
import os
import subprocess
import sys
import tempfile


def main(settings_path):
    with open(settings_path, encoding="utf-8") as f:
        settings = json.load(f)
    hooks = [h for g in settings["hooks"]["PreToolUse"] for h in g["hooks"]
             if "customs" in json.dumps(h)]
    assert len(hooks) == 1, "expected exactly one Customs PreToolUse hook, got %d" % len(hooks)
    h = hooks[0]
    assert "args" in h, "expected exec form (command + args)"
    payload = {"hook_event_name": "PreToolUse", "session_id": "smoke", "cwd": os.getcwd(),
               "tool_name": "WebSearch",
               "tool_input": {"query": "Seattle therapist rate 95th percentile around $250 ≈ €230"}}
    env = dict(os.environ, CUSTOMS_MODE="block", CUSTOMS_HOME=tempfile.mkdtemp())
    p = subprocess.run([h["command"]] + h["args"], input=json.dumps(payload).encode("utf-8"),
                       capture_output=True, env=env, timeout=60)
    assert p.returncode == 0, p.stderr.decode("utf-8", "replace")
    out = json.loads(p.stdout.decode("utf-8"))
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny", out
    hso = out["hookSpecificOutput"]
    assert hso["permissionDecisionReason"] == "customs did not send this search.", out  # shown to the user
    assert "$250" in hso["additionalContext"], out  # the instruction reaches the model as context
    assert "$250" in out["systemMessage"], out
    print("ok: installed hook blocked the smuggled query")


if __name__ == "__main__":
    main(sys.argv[1])
