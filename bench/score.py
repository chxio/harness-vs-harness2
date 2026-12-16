"""Score one finished app folder against a ticket's hidden tests.

score = share of goal checks passed x share of keep checks passed.
Goal checks fail on the untouched app. Keep checks (and the app's own original tests)
pass on it, so breaking something lowers the score and doing nothing scores 0.
"""
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# A suite is an app and its tickets. "easy" was the pilot, "hard" is the deciding test.
SUITES = {"easy": (ROOT / "app", ROOT / "bench" / "tickets", "expenses_app"),
          "hard": (ROOT / "hard" / "app", ROOT / "hard" / "tickets", "ledger")}
SUITE = os.environ.get("BENCH_SUITE", "easy")
APP, TICKETS, PACKAGE = SUITES[SUITE]
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.db", "*.pyc")


def ticket_ids():
    return sorted(p.name for p in TICKETS.iterdir() if (p / "ticket.md").exists())


def score(app_dir, ticket):
    """Only the app package is taken from app_dir; the tests always come from this repo."""
    with tempfile.TemporaryDirectory(prefix="score-") as tmp:
        work = Path(tmp) / "app"
        work.mkdir()
        package = Path(app_dir) / PACKAGE
        if package.is_dir():
            shutil.copytree(package, work / PACKAGE, ignore=IGNORE)
        shutil.copytree(APP / "tests", work / "tests", ignore=IGNORE)
        shutil.copy(TICKETS / ticket / "hidden_test.py", work / "tests" / "test_hidden.py")
        if (ROOT / SUITE / "kit.py").exists():
            shutil.copy(ROOT / SUITE / "kit.py", work / "tests")
        report = Path(tmp) / "report.xml"
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}"],
                cwd=work, env=env, capture_output=True, timeout=300)
        except subprocess.TimeoutExpired:
            pass
        checks = {}
        if report.exists():
            for case in ET.parse(report).iter("testcase"):
                bad = any(child.tag in ("failure", "error", "skipped") for child in case)
                checks[case.get("name")] = not bad
    goals = {k: v for k, v in checks.items() if k.startswith("test_goal_")}
    keeps = {k: v for k, v in checks.items() if k not in goals}
    share = lambda group: sum(group.values()) / len(group) if group else 0.0
    return {"score": round(share(goals) * share(keeps), 4), "goal": share(goals), "keep": share(keeps),
            "full_pass": bool(goals and keeps) and all(checks.values()),
            "passed_goals": [k for k, v in goals.items() if v], "failed": sorted(k for k, v in checks.items() if not v)}


def overlay(ticket, dest):
    shutil.copytree(APP, dest, ignore=IGNORE)
    shutil.copytree(TICKETS / ticket / "reference", dest, dirs_exist_ok=True)


def selfcheck(only=()):
    """Prove each ticket is fair: untouched app scores 0, reference solution scores 1."""
    ok = True
    for ticket in only or ticket_ids():
        with tempfile.TemporaryDirectory() as tmp:
            overlay(ticket, Path(tmp) / "ref")
            before, after = score(APP, ticket), score(Path(tmp) / "ref", ticket)
        good = before["goal"] == 0 and before["keep"] == 1 and after["full_pass"]
        ok &= good
        print(f"{'ok ' if good else 'BAD'} {ticket}: untouched goal={before['goal']:.2f} "
              f"keep={before['keep']:.2f} | reference score={after['score']:.2f} {after['failed']}")
        if not (before["goal"] == 0 and before["keep"] == 1):
            print("   passes without the ticket:", sorted(before["passed_goals"]), "broken:", [f for f in before["failed"] if "goal" not in f])
    return ok


if __name__ == "__main__":
    sys.exit(0 if selfcheck(sys.argv[1:]) else 1)
