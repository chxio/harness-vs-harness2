"""Stand-in for Claude Code that costs nothing. It tests the plumbing, NOT the research question.

It "solves" a ticket by copying the reference solution with a chosen probability."""
import json
import os
import random
import shutil
import sys
from pathlib import Path

prompt = sys.stdin.read()
cwd = Path.cwd()
rng = random.Random(os.environ["FAKE_SEED"])
text = "done"
if "CHOICE:" in prompt:
    text = f"CHOICE: {rng.randint(1, 4)}"
elif (cwd / "harness").is_dir():
    with open(cwd / "harness" / "memory.md", "a", encoding="utf-8") as f:
        f.write("IMPROVED\n")
    (cwd / "harness" / "evil.sh").write_text("should be dropped")
else:
    improved = "IMPROVED" in (cwd / "CLAUDE.md").read_text(encoding="utf-8")
    chance = float(os.environ["FAKE_P_IMPROVED" if improved else "FAKE_P_BASE"])
    if rng.random() < chance:
        ref = Path(__file__).parent / "tickets" / os.environ["FAKE_TICKET"] / "reference"
        shutil.copytree(ref, cwd, dirs_exist_ok=True)
print(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}))
print(json.dumps({"type": "result", "subtype": "success", "is_error": False, "result": text, "num_turns": 1,
                  "duration_ms": 1000, "total_cost_usd": 0.01,
                  "modelUsage": {"fake": {"inputTokens": 100, "outputTokens": 10}}}))
