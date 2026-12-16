"""One call to Claude Code in print mode, with its transcript and token use saved."""
import json
import os
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

# The agent may edit files in its own folder, and run only tests and harness scripts.
COMMANDS = ("python -m pytest:*", "python .harness/scripts/*")
AGENT_TOOLS = ["Read", "Edit", "Write", "Glob", "Grep", "Skill", "Agent", "Bash"]
EDITOR_TOOLS = ["Read", "Edit", "Write", "Glob", "Grep"]
READ_TOOLS = ["Read", "Glob", "Grep"]
TOKEN_KEYS = {"input": "inputTokens", "output": "outputTokens",
              "cache_read": "cacheReadInputTokens", "cache_write": "cacheCreationInputTokens"}


class StopExperiment(Exception):
    """Usage limit, sign-in problem or spending cap: stop cleanly. Finished runs are kept."""


class LimitHit(Exception):
    """The plan's usage limit cut a call short. The step is thrown away and repeated later."""


class Budget:
    """Tracks spending and the plan's limits, as Claude Code reports them after each call."""

    def __init__(self, cap, week_cap=1.0, session_cap=0.9):
        self.cap, self.spent, self.lock = cap, 0.0, threading.Lock()
        self.week_cap, self.session_cap, self.windows = week_cap, session_cap, {}

    def see(self, limits):
        with self.lock:
            for info in limits:
                for name, window in ((info or {}).get("unifiedWindows") or {}).items():
                    old = self.windows.get(name)
                    if not old or (window["resetsAt"], window["utilization"]) > (old["resetsAt"], old["utilization"]):
                        self.windows[name] = window

    def add(self, usd):
        with self.lock:
            self.spent += usd

    def check(self):
        if self.spent >= self.cap:
            raise StopExperiment(f"Spending cap reached (${self.spent:.2f} of ${self.cap:.2f})")
        week = self.windows.get("seven_day")
        if week and week["resetsAt"] > time.time() and week["utilization"] >= self.week_cap:
            raise StopExperiment(f"Weekly cap reached ({week['utilization']:.0%} of the plan's week)")
        session = self.windows.get("five_hour")
        if session and session["utilization"] >= self.session_cap:
            self.wait(session["resetsAt"])

    def wait(self, until):
        if until > time.time():
            print(f"  session limit near: waiting until {time.strftime('%H:%M', time.localtime(until + 90))}", flush=True)
        while time.time() < until + 90:
            time.sleep(min(60, max(1, until + 90 - time.time())))


def finished(folder):
    """True if this folder already holds a complete model call."""
    log = Path(folder) / "transcript.jsonl"
    return log.exists() and any(e.get("type") == "result" and not _broken(e) for e in read_events(log))


def _broken(result):
    """Running out of turns or budget is a real outcome of a run. Any other error is not."""
    return bool(result.get("is_error")) and not result.get("subtype", "").startswith("error_max")


def call(prompt, cwd, out, model, tools, budget, per_call_usd, effort, fake=None, timeout=1800):
    """Run once and return a record. `out` is the folder for transcript.jsonl."""
    out = Path(out)
    if finished(out):  # the model finished, but we stopped before saving: never run it twice
        return record_of(out, model, budget)
    budget.check()
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    tools = list(tools)
    if os.name == "nt" and "Bash" in tools:
        tools.append("PowerShell")
    allowed = [t for t in tools if t not in ("Bash", "PowerShell")]
    allowed += [f"{shell}({c})" for shell in ("Bash", "PowerShell") if shell in tools for c in COMMANDS]
    if fake:
        cmd = [sys.executable, str(Path(__file__).parent / "fake_claude.py")]
        env.update({f"FAKE_{k.upper()}": str(v) for k, v in fake.items()})
    else:
        exe = shutil.which("claude")
        if not exe:
            raise StopExperiment("Claude Code was not found on PATH")
        cmd = [exe]
    cmd += ["-p", "--model", model, *(["--effort", effort] if effort else []), "--output-format", "stream-json", "--verbose",
            "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence",
            "--permission-mode", "acceptEdits", "--max-budget-usd", str(per_call_usd),
            "--tools", ",".join(tools), "--allowedTools", ",".join(allowed)]
    timed_out = False
    with open(out / "transcript.jsonl", "w", encoding="utf-8") as log, \
            open(out / "stderr.txt", "w", encoding="utf-8") as err:
        proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=log, stderr=err,
                                text=True, encoding="utf-8")
        try:
            proc.communicate(prompt, timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
            else:
                proc.kill()
            proc.communicate()
    return record_of(out, model, budget, timed_out)


def record_of(out, model, budget, timed_out=False):
    events = read_events(out / "transcript.jsonl")
    result = next((e for e in reversed(events) if e.get("type") == "result"), None)
    if result is None and not timed_out:
        detail = (out / "stderr.txt").read_text(encoding="utf-8")[-500:]
        raise StopExperiment(f"Claude Code gave no result: {detail}")
    result = result or {}
    cost = result.get("total_cost_usd") or 0.0
    budget.add(cost)
    subtype = "timeout" if timed_out else result.get("subtype", "")
    limits = [e.get("rate_limit_info") for e in events if e.get("type") == "rate_limit_event"][-2:]
    budget.see(limits)
    if _broken(result):
        if "limit" in str(result.get("result")).lower():
            raise LimitHit(str(result.get("result"))[:200])
        raise StopExperiment(f"Claude Code stopped: {str(result.get('result') or subtype)[:300]}")
    usage = result.get("modelUsage") or {}
    return {
        "model": model, "models_used": sorted(usage), "outcome": subtype, "cost_usd": cost,
        "turns": result.get("num_turns", 0), "seconds": round(result.get("duration_ms", 0) / 1000, 1),
        "tokens": {k: sum(m.get(v, 0) for m in usage.values()) for k, v in TOKEN_KEYS.items()},
        "denied": len(result.get("permission_denials") or []),
        "limits": limits,
        "text": result.get("result") or "",
    }


def read_events(path):
    events = []
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def trace(path, limit=40_000):
    """Readable summary of a transcript: what the model said, called and got back."""
    parts = []
    for event in read_events(path):
        message = event.get("message")  # some system events carry plain text here
        content = message.get("content") if isinstance(message, dict) else None
        if event.get("type") not in ("assistant", "user") or not isinstance(content, list):
            continue
        for block in content:
            if block.get("type") == "text":
                parts.append(f"{event['type'].upper()}: {block['text'][:1500]}")
            elif block.get("type") == "tool_use":
                parts.append(f"CALL {block['name']}: {json.dumps(block['input'], ensure_ascii=False)[:700]}")
            elif block.get("type") == "tool_result":
                body = block.get("content")
                if isinstance(body, list):
                    body = " ".join(b.get("text", "") for b in body if isinstance(b, dict))
                parts.append(f"RESULT: {str(body)[:500]}")
    text = "\n\n".join(parts)
    if len(text) > limit:
        text = text[: limit // 2] + "\n\n[... middle cut ...]\n\n" + text[-limit // 2:]
    return text
