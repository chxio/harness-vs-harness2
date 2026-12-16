"""Turn results.json into a comparison. The rule is in hard/PLAN.md, fixed before the deciding test."""
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import stdev

MIN_TICKETS = 15
TIE = 0.05


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs)


# 97.5% points of Student's t, by degrees of freedom (number of tickets minus 1).
T = [0, 12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228, 2.201, 2.179, 2.160, 2.145,
     2.131, 2.120, 2.110, 2.101, 2.093, 2.086, 2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045]


def compare(results, one, two):
    """Average gain of `one` over `two`, paired by ticket, with a 95% t interval over tickets."""
    by = {(r["ticket"], r["rep"], r["arm"]): r["score"] for r in results}
    gains = defaultdict(list)
    for (ticket, rep, arm), value in by.items():
        if arm == one and (ticket, rep, two) in by:
            gains[ticket].append(value - by[ticket, rep, two])
    per_ticket = [mean(v) for v in gains.values()]
    if len(per_ticket) < 2:
        return None
    half = T[min(len(per_ticket) - 1, len(T) - 1)] * stdev(per_ticket) / len(per_ticket) ** 0.5
    gain = mean(per_ticket)
    return {"gain": gain, "low": gain - half, "high": gain + half, "tickets": len(per_ticket)}


def verdict(c):
    if c is None:
        return "No paired results yet."
    if c["tickets"] < MIN_TICKETS:
        return f"Too early: {c['tickets']} tickets are too few to name a winner."
    if c["low"] > 0:
        return "Harness^2 wins at equal agent runs."
    if c["high"] < 0:
        return "The regular harness with 4 tries wins at equal agent runs."
    if c["low"] >= -TIE and c["high"] <= TIE:
        return "Practical tie at equal agent runs: any real difference is under 5 points."
    return "Inconclusive at equal agent runs: the interval is too wide to call a winner or a tie."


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
            lines.append(f"| {name} | {mean(r['score'] for r in rows):.2f} | {sum(r['full_pass'] for r in rows):g} of "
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
