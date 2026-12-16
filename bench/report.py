"""Turn results.json into a comparison. The rule was fixed before any real run:
Harness^2 (B) wins only if the 95% interval of its average gain over C is above zero."""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

MIN_TICKETS = 15


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


def compare(results, one, two, draws=10_000):
    """Average gain of `one` over `two`, paired by ticket and repeat, resampling whole tickets."""
    by = {(r["ticket"], r["rep"], r["arm"]): r["score"] for r in results}
    gains = defaultdict(list)
    for (ticket, rep, arm), value in by.items():
        if arm == one and (ticket, rep, two) in by:
            gains[ticket].append(value - by[ticket, rep, two])
    per_ticket = [mean(v) for v in gains.values()]
    if not per_ticket:
        return None
    rng = random.Random(0)
    sims = sorted(mean(rng.choices(per_ticket, k=len(per_ticket))) for _ in range(draws))
    return {"gain": mean(per_ticket), "low": sims[int(draws * .025)], "high": sims[int(draws * .975) - 1],
            "tickets": len(per_ticket)}


def verdict(c):
    if c is None:
        return "No paired results yet."
    if c["tickets"] < MIN_TICKETS:
        return f"Pilot only: {c['tickets']} tickets are too few to name a winner."
    if c["low"] > 0:
        return "Harness^2 wins at equal agent runs."
    if c["high"] < 0:
        return "The regular harness with 4 tries wins at equal agent runs."
    return "No clear difference at equal agent runs."


def render(data):
    results, lines = data["results"], []
    if data["config"]["fake"]:
        lines.append("FAKE MODEL: these numbers test the plumbing only.\n")
    names = {"A": "A regular, 1 run", "B": "B Harness^2", "C": "C regular, best of 4"}
    lines += ["| Setup | Score | Fully solved | Agent runs | API-price cost | Agent minutes |",
              "|---|---|---|---|---|---|"]
    for arm, name in names.items():
        rows = [r for r in results if r["arm"] == arm]
        if rows:
            lines.append(f"| {name} | {mean(r['score'] for r in rows):.2f} | {sum(r['full_pass'] for r in rows)} of "
                         f"{len(rows)} | {mean(r['agent_runs'] for r in rows):.0f} | "
                         f"${mean(r['cost_usd'] for r in rows):.2f} | {mean(r['seconds'] for r in rows) / 60:.1f} |")
    lines += ["", "| Ticket | Repeat | A | B | C |", "|---|---|---|---|---|"]
    by = {(r["ticket"], r["rep"], r["arm"]): r for r in results}
    for ticket, rep in sorted({k[:2] for k in by}):
        cells = [f"{by[ticket, rep, a]['score']:.2f}" if (ticket, rep, a) in by else "-" for a in "ABC"]
        lines.append(f"| {ticket} | {rep} | " + " | ".join(cells) + " |")
    lines.append("")
    for one, two in (("B", "C"), ("B", "A"), ("C", "A")):
        c = compare(results, one, two)
        if c:
            lines.append(f"- {one} minus {two}: {c['gain']:+.2f} (95% interval {c['low']:+.2f} to {c['high']:+.2f})")
    steps = [r["run_scores"] for r in results if r["arm"] == "B"]
    if steps:
        worse = sum(s[k] < s["reference"] for s in steps for k in ("probe-invariant", "probe-domain"))
        lines.append(f"- Edited candidates that scored below their reference run: {worse} of {2 * len(steps)}")
        lines.append(f"- Final below reference: {sum(s['final'] < s['reference'] for s in steps)} of {len(steps)}")
    if any(r["leak"] for r in results):
        lines.append("- WARNING: a transcript mentions the hidden tests. Check it before trusting that result.")
    if data["stopped"]:
        lines.append(f"- Incomplete: {data['stopped']}")
    lines += ["", "**" + verdict(compare(results, "B", "C")) + "**"]
    return "\n".join(lines)


if __name__ == "__main__":
    print(render(json.loads((Path(sys.argv[1]) / "results.json").read_text(encoding="utf-8"))))
