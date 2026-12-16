"""Run the experiment.

  A  regular harness, one run
  B  Harness^2: reference run, two edited candidates, then the composed harness (4 runs)
  C  regular harness, 4 runs, a selector picks one (same number of runs as B)

Every finished step is saved, so running the same command again continues where it stopped.
"""
import argparse
import difflib
import hashlib
import json
import random
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import harness as hz
from model import AGENT_TOOLS, EDITOR_TOOLS, READ_TOOLS, Budget, LimitHit, StopExperiment, call, finished, trace
from score import APP, IGNORE, ROOT, SUITE, TICKETS, score, ticket_ids

PROMPTS = ROOT / "bench" / "prompts"
BASE = ROOT / "bench" / "harness_base"
LEAK_WORDS = ("hidden_test", "bench/tickets", "bench\\\\tickets", "hard/tickets", "hard\\\\tickets", "test_hidden")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def make_diff(before, after):
    def files(root):
        return {p.relative_to(root).as_posix(): p for p in Path(root).rglob("*") if p.is_file()
                and p.suffix in (".py", ".sql", ".html", ".js", ".css", ".md", ".txt")
                and not {".claude", ".harness", "__pycache__", ".pytest_cache"} & set(p.relative_to(root).parts)
                and p.name != "CLAUDE.md"}
    old, new, out = files(before), files(after), []
    for name in sorted(old.keys() | new.keys()):
        a = read(old[name]).splitlines(True) if name in old else []
        b = new[name].read_text(encoding="utf-8", errors="replace").splitlines(True) if name in new else []
        out += difflib.unified_diff(a, b, f"a/{name}", f"b/{name}")
    return "".join(line if line.endswith("\n") else line + "\n" for line in out)


class Unit:
    """One ticket, one repeat, one setup."""

    def __init__(self, args, budget, ticket, rep, arm):
        self.args, self.budget, self.ticket, self.rep, self.arm = args, budget, ticket, rep, arm
        self.dir = args.work / f"{ticket}-r{rep}-{arm}"
        self.records = []

    def step(self, name, build):
        """Run a step once. `build(folder)` returns its record. A saved step is reused."""
        folder = self.dir / name
        done = folder / "done.json"
        if done.exists():
            record = json.loads(read(done))
            self.budget.add(record["cost_usd"])
        else:
            if folder.exists() and not (finished(folder) and (folder / "app").is_dir()):
                shutil.rmtree(folder)
            folder.mkdir(parents=True, exist_ok=True)
            try:
                record = {"step": name, **build(folder)}
            except LimitHit as exc:
                print(f"  {self.dir.name}/{name}: {exc}", flush=True)
                self.budget.wait((self.budget.windows.get("five_hour") or {}).get("resetsAt", time.time() + 1800))
                shutil.rmtree(folder)
                return self.step(name, build)
            self.budget.see(record["limits"])
            done.write_text(json.dumps(record, indent=1), encoding="utf-8")
            print(f"  {self.dir.name}/{name}: {record['outcome']}, {record['turns']} turns, "
                  f"${record['cost_usd']:.3f}, total ${self.budget.spent:.2f}", flush=True)
        self.records.append(record)
        return folder

    def ask(self, prompt, cwd, out, model, tools, cap):
        fake = None
        if self.args.fake:
            seed = f"{self.dir.name}/{out.name}/{self.args.seed}"
            fake = {"ticket": self.ticket, "seed": seed, "p_base": self.args.fake[0], "p_improved": self.args.fake[1]}
        effort = self.args.agent_effort if tools is AGENT_TOOLS else None
        return call(prompt, cwd, out, model, tools, self.budget, cap, effort, fake)

    def agent(self, name, harness):
        def build(folder):
            space = folder / "app"
            if not finished(folder):
                shutil.copytree(APP, space, ignore=IGNORE)
                hz.install(harness, space)
            record = self.ask(f"Solve this ticket.\n\n{read(TICKETS / self.ticket / 'ticket.md')}",
                              space, folder, self.args.agent, AGENT_TOOLS, self.args.agent_cap)
            evidence = folder / "evidence"
            evidence.mkdir(exist_ok=True)
            (evidence / "trace.md").write_text(trace(folder / "transcript.jsonl"), encoding="utf-8")
            (evidence / "diff.patch").write_text(make_diff(APP, space), encoding="utf-8")
            try:
                tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=space,
                                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
                output = tests.stdout[-6000:]
            except subprocess.TimeoutExpired:
                output = "The tests did not finish within 5 minutes."
            (evidence / "tests.txt").write_text(output, encoding="utf-8")
            raw = read(folder / "transcript.jsonl")
            record["leak"] = any(word in raw for word in LEAK_WORDS)
            # Scored now for later analysis. Never shown to the editor, composer or selector.
            record["score"] = score(space, self.ticket)
            return record
        return self.step(name, build)

    def desk(self, folder, runs):
        """Folder where an editor or selector works. It holds no scores and no hidden tests."""
        desk = folder / "desk"
        desk.mkdir()
        shutil.copy(TICKETS / self.ticket / "ticket.md", desk)
        shutil.copytree(APP, desk / "app", ignore=IGNORE)
        for label, run in runs.items():
            shutil.copytree(run / "evidence", desk / "evidence" / label)
        return desk

    def edit(self, name, prompt, runs, candidates=None):
        def build(folder):
            desk = self.desk(folder, runs)
            shutil.copytree(BASE, desk / "harness", ignore=IGNORE)
            for label, source in (candidates or {}).items():
                shutil.copytree(source / "harness", desk / f"candidate_{label}")
            text = read(PROMPTS / "_shared.md") + "\n" + read(PROMPTS / f"{prompt}.md")
            record = self.ask(text, desk, folder, self.args.editor, EDITOR_TOOLS, self.args.editor_cap)
            record["dropped"] = hz.normalise(desk / "harness", folder / "harness")
            (folder / "harness.patch").write_text(harness_diff(BASE, folder / "harness"), encoding="utf-8")
            record["changed"] = bool(read(folder / "harness.patch"))
            return record
        return self.step(name, build)

    def select(self, runs):
        """A judge sees the runs in random order, without scores, and picks one."""
        order = runs[:]
        random.Random(f"{self.args.seed}{self.ticket}{self.rep}").shuffle(order)

        def build(folder):
            desk = self.desk(folder, {f"run{i}": r for i, r in enumerate(order, 1)})
            record = self.ask(read(PROMPTS / "select.md"), desk, folder, self.args.editor, READ_TOOLS,
                              self.args.editor_cap)
            tail = record["text"].rsplit("CHOICE:", 1)
            digit = tail[1].strip(" *`")[:1] if len(tail) == 2 else ""
            record["parsed"] = digit in ("1", "2", "3", "4") and digit != ""
            record["picked"] = order[int(digit) - 1 if record["parsed"] else 0].name
            return record
        self.step("select", build)

    def run(self):
        return self.run_paired() if self.arm == "paired" else [self.run_alone()]

    def run_paired(self):
        """All three setups for one ticket, sharing the first regular run.

        B and C both start from run1, so luck in the first try cannot favour either. A is the
        average of the four regular runs, a steadier estimate of "one regular run" than one try.
        """
        row = {"ticket": self.ticket, "rep": self.rep, "picked": None}

        def summary(arm, steps, final, **extra):
            used = [r for r in self.records if r["step"] in steps]
            single = [r for r in used if "score" in r]
            return {**row, "arm": arm, **final["score"], "cost_usd": sum(r["cost_usd"] for r in used),
                    "agent_cost_usd": sum(r["cost_usd"] for r in single), "seconds": sum(r["seconds"] for r in used),
                    "tokens": {k: sum(r["tokens"][k] for r in used) for k in used[0]["tokens"]},
                    "agent_runs": len(single), "run_scores": {r["step"]: r["score"]["score"] for r in single},
                    "leak": any(r["leak"] for r in single), **extra}

        first = self.agent("run1", BASE)
        edits = {k: self.edit(f"edit-{k}", k, {"reference": first}) for k in ("invariant", "domain")}
        probes = {k: self.agent(f"probe-{k}", edits[k] / "harness") for k in edits}
        composed = self.edit("compose", "compose", {"reference": first, **probes}, edits)
        self.agent("final", composed / "harness")
        runs = [first] + [self.agent(f"run{i}", BASE) for i in range(2, 5)]
        self.select(runs)
        by = {r["step"]: r for r in self.records}
        regular = ["run1", "run2", "run3", "run4"]
        a = summary("A", regular, by["run1"])
        for key in ("score", "goal", "keep", "full_pass"):
            a[key] = sum(by[r]["score"][key] for r in regular) / 4
        for key in ("cost_usd", "agent_cost_usd", "seconds", "agent_runs"):
            a[key] /= 4
        b_steps = ["run1", "edit-invariant", "edit-domain", "probe-invariant", "probe-domain", "compose", "final"]
        b = summary("B", b_steps, by["final"])
        b["run_scores"]["reference"] = b["run_scores"].pop("run1")
        picked = by["select"]["picked"]
        return [a, b, summary("C", [*regular, "select"], by[picked], picked=picked)]

    def run_alone(self):
        chosen = None
        if self.arm == "A":
            final = self.agent("run1", BASE)
        elif self.arm == "B":
            ref = self.agent("reference", BASE)
            edits = {k: self.edit(f"edit-{k}", k, {"reference": ref}) for k in ("invariant", "domain")}
            probes = {k: self.agent(f"probe-{k}", edits[k] / "harness") for k in edits}
            composed = self.edit("compose", "compose", {"reference": ref, **probes}, edits)
            final = self.agent("final", composed / "harness")
        else:
            runs = [self.agent(f"run{i}", BASE) for i in range(1, 5)]
            self.select(runs)
            chosen = self.records[-1]["picked"]
            final = self.dir / chosen
        record = json.loads(read(final / "done.json"))
        return {
            "ticket": self.ticket, "rep": self.rep, "arm": self.arm, **record["score"], "picked": chosen,
            "cost_usd": sum(r["cost_usd"] for r in self.records),
            "agent_cost_usd": sum(r["cost_usd"] for r in self.records if "score" in r),
            "tokens": {k: sum(r["tokens"][k] for r in self.records) for k in record["tokens"]},
            "seconds": sum(r["seconds"] for r in self.records),
            "agent_runs": sum("score" in r for r in self.records),
            "run_scores": {r["step"]: r["score"]["score"] for r in self.records if "score" in r},
            "leak": any(r.get("leak") for r in self.records),
        }


def harness_diff(a, b):
    out = []
    names = {p.relative_to(r).as_posix() for r in (a, b) for p in Path(r).rglob("*")
             if p.is_file() and "__pycache__" not in p.parts}
    for name in sorted(names):
        old, new = ((read(r / name).splitlines(True) if (r / name).exists() else []) for r in (Path(a), Path(b)))
        out += difflib.unified_diff(old, new, f"a/{name}", f"b/{name}")
    return "".join(line if line.endswith("\n") else line + "\n" for line in out)


def fingerprint(args):
    """Identifies everything that could change a result, so two different setups never mix."""
    digest = hashlib.sha256()
    for folder in (APP, ROOT / "bench", *([ROOT / SUITE] if (ROOT / SUITE).is_dir() else [])):
        for file in sorted(p for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                           and ".pytest_cache" not in p.parts and p.name not in ("report.py", "test_bench.py")):
            digest.update(file.relative_to(ROOT).as_posix().encode() + file.read_bytes().replace(b"\r\n", b"\n"))
    return {"suite": SUITE, "agent_effort": args.agent_effort, "code": digest.hexdigest()[:16], "agent": args.agent, "editor": args.editor,
            "seed": args.seed, "fake": args.fake, "caps": [args.agent_cap, args.editor_cap]}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--work", type=Path, required=True, help="folder for all runs, outside this repo")
    p.add_argument("--tickets", nargs="+", default=ticket_ids(), choices=ticket_ids())
    p.add_argument("--arms", nargs="+", default=["A", "B", "C"], choices=["A", "B", "C"])
    p.add_argument("--paired", action="store_true", help="the deciding test: all setups share the first regular run")
    p.add_argument("--reps", type=int, default=1)
    p.add_argument("--agent", default="claude-haiku-5-5")
    p.add_argument("--editor", default="claude-sonnet-5-5")
    p.add_argument("--agent-cap", type=float, default=1.0, help="most one agent run may use, in API-price dollars")
    p.add_argument("--editor-cap", type=float, default=1.5)
    p.add_argument("--max-usd", type=float, required=True, help="stop starting new calls at this total")
    p.add_argument("--agent-effort", choices=["low", "medium", "high"], help="default: the model's own default")
    p.add_argument("--week-cap", type=float, default=0.5, help="stop when the plan's week is this full, 0 to 1")
    p.add_argument("--jobs", type=int, default=2)
    p.add_argument("--seed", default="1")
    p.add_argument("--accept-code-change", metavar="REASON",
                   help="continue an old --work folder after a fix that cannot change results; the reason is logged")
    p.add_argument("--fake", type=float, nargs=2, metavar=("P_BASE", "P_IMPROVED"), help="use the free fake model")
    args = p.parse_args()
    args.work = args.work.resolve()
    if args.work.is_relative_to(ROOT):
        p.error("--work must be outside the repo, so agents cannot come across the hidden tests")
    args.work.mkdir(parents=True, exist_ok=True)
    config, now = args.work / "config.json", fingerprint(args)
    if config.exists():
        old = json.loads(read(config))
        now["code_changes"] = old.pop("code_changes", [])
        same = {k: v for k, v in now.items() if k != "code_changes"}
        if args.accept_code_change and {**old, "code": same["code"]} == same and old != same:
            now["code_changes"].append({"from": old["code"], "reason": args.accept_code_change})
        elif old != same:
            p.error("this --work folder holds runs from a different setup; use a new folder")
    config.write_text(json.dumps(now, indent=1), encoding="utf-8")

    budget, results, stopped = Budget(args.max_usd, args.week_cap), [], None
    units = [Unit(args, budget, t, r, a) for r in range(1, args.reps + 1) for t in args.tickets
             for a in (["paired"] if args.paired else args.arms)]
    with ThreadPoolExecutor(args.jobs) as pool:
        futures = [pool.submit(u.run) for u in units]
        for unit, future in zip(units, futures):
            try:
                results.extend(future.result())
            except StopExperiment as exc:
                stopped = stopped or str(exc)
                for other in futures:
                    other.cancel()
            except BaseException as exc:  # includes cancelled futures
                if not stopped:
                    raise
    (args.work / "results.json").write_text(json.dumps({"config": now, "stopped": stopped, "results": results},
                                                       indent=1), encoding="utf-8")
    print(f"{len(results) // (3 if args.paired else 1)} of {len(units)} finished. API-price total ${budget.spent:.2f}.")
    if stopped:
        print("STOPPED:", stopped)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
