"""Free tests for the experiment code: python -m pytest bench -q"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import harness as hz
from report import compare, verdict
from score import selfcheck


def run(work, *extra):
    return subprocess.run([sys.executable, str(Path(__file__).parent / "run.py"), "--work", str(work), "--max-usd", "5",
                           "--tickets", "t1_summary", "t3_privacy", *extra], capture_output=True, text=True)


def test_tickets_are_fair():
    assert selfcheck()


def test_pipeline_runs_and_resumes(tmp_path):
    work = tmp_path / "w"
    first = run(work, "--fake", "0", "1")
    assert first.returncode == 0, first.stderr
    data = json.loads((work / "results.json").read_text())["results"]
    assert {r["arm"]: r["score"] for r in data} == {"A": 0, "B": 1, "C": 0}
    assert {r["arm"]: r["agent_runs"] for r in data} == {"A": 1, "B": 4, "C": 4}
    assert not (work / "t1_summary-r1-B" / "compose" / "harness" / "evil.sh").exists()
    again = run(work, "--fake", "0", "1")
    assert "turns" not in again.stdout and "6 of 6 finished" in again.stdout
    assert run(work, "--fake", "0", "0.5").returncode == 2  # a different setup cannot mix


def test_paired_run_shares_the_first_try(tmp_path):
    work = tmp_path / "w"
    res = run(work, "--fake", "0", "1", "--paired")
    assert res.returncode == 0 and "2 of 2 finished" in res.stdout, res.stderr
    data = json.loads((work / "results.json").read_text())["results"]
    assert {r["arm"]: (r["score"], r["agent_runs"]) for r in data} == {"A": (0, 1), "B": (1, 4), "C": (0, 4)}
    assert len(list(work.glob("*/*/evidence"))) == 2 * 7


def test_finished_run_is_recovered_not_repeated(tmp_path):
    work = tmp_path / "w"
    run(work, "--fake", "1", "1", "--arms", "A")
    step = work / "t1_summary-r1-A" / "run1"
    (step / "done.json").unlink()
    log = step / "transcript.jsonl"
    log.write_text('{"type": "system", "subtype": "permission_denied", "message": "plain text"}\n' + log.read_text())
    marked = log.read_text()
    assert run(work, "--fake", "1", "1", "--arms", "A").returncode == 0
    assert log.read_text() == marked
    assert json.loads((step / "done.json").read_text())["score"]["score"] == 1


def test_judges_never_see_scores(tmp_path):
    work = tmp_path / "w"
    run(work, "--fake", "1", "1")
    desks = list(work.glob("*/*/desk"))
    assert desks
    for desk in desks:
        for file in (f for f in desk.rglob("*") if f.is_file()):
            assert file.name not in ("done.json", "hidden_test.py")
            assert "test_goal_" not in file.read_text(encoding="utf-8", errors="replace")


def test_cap_stops_and_keeps_work(tmp_path):
    work = tmp_path / "w"
    res = run(work, "--fake", "0", "1", "--max-usd", "0.03", "--jobs", "1")
    assert res.returncode == 3 and "Spending cap" in res.stdout
    assert run(work, "--fake", "0", "1").returncode == 0


def test_harness_cannot_gain_power(tmp_path):
    src = tmp_path / "src"
    (src / "subagents").mkdir(parents=True)
    (src / "subagents" / "x.md").write_text(
        "---\nname: x\ndescription: d\nmodel: opus\npermissionMode: bypassPermissions\nhooks:\n  Stop: y\n---\nhi")
    (src / "settings.json").write_text("{}")
    assert hz.normalise(src, tmp_path / "out") == ["settings.json"]
    assert (tmp_path / "out/subagents/x.md").read_text() == "---\nname: x\ndescription: d\n---\nhi"


def test_verdict_rule():
    def rows(gain, n):
        return [{"ticket": i, "rep": 1, "arm": a, "score": .5 + (gain if a == "B" else 0)} for i in range(n) for a in "BC"]
    wide = rows(0, 16)
    for r in wide:
        r["score"] += (.3 if r["ticket"] % 2 else -.3) if r["arm"] == "B" else 0
    assert "Inconclusive" in verdict(compare(wide, "B", "C"))
    assert "Too early" in verdict(compare(rows(.5, 5), "B", "C"))
    assert "regular harness with 4 tries wins" in verdict(compare(rows(-.1, 16), "B", "C"))
    assert "Harness^2 wins" in verdict(compare(rows(.1, 20), "B", "C"))
    assert "Practical tie" in verdict(compare(rows(0, 20), "B", "C"))
