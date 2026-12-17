# Deciding test: regular harness vs Harness² (16 to 17 December 2026)

**Verdict under the rule fixed in advance: inconclusive, with no measurable advantage for Harness².**
At the same number of agent runs, both scored 0.80. Harness² cost about 1.5 times as much.

The plan is [hard/PLAN.md](../hard/PLAN.md). It was pushed before the first run. Agent: Claude Haiku 4.5.
Editor and judge: Claude Sonnet 5.5. Every run's score: [deciding-test.csv](deciding-test.csv).

| Setup | Average score | API-price cost per ticket | Agent and editor minutes |
|---|---|---|---|
| A: regular, 1 run | 0.72 | $0.38 | 3.1 |
| B: Harness², 4 runs | 0.80 | $2.54 | 18.3 |
| C: regular, best of 4 | 0.80 | $1.70 | 12.8 |

| Comparison | Average difference | 95% interval |
|---|---|---|
| **B minus C (decides)** | **+0.00** | **-0.07 to +0.07** |
| B minus A | +0.08 | -0.00 to +0.17 |
| C minus A | +0.08 | +0.04 to +0.12 |

Ticket by ticket, Harness² scored higher on 5, lower on 4 and the same on 6.

| Ticket | A | B | C |
|---|---|---|---|
| h01 split | 0.66 | 0.94 | 0.81 |
| h02 import | 0.74 | 0.89 | 0.83 |
| h03 search | 0.80 | 0.71 | 0.79 |
| h04 approval | 0.79 | 0.84 | 0.84 |
| h05 archive | 0.82 | 0.86 | 0.86 |
| h06 tree | 0.00 | 0.00 | 0.00 |
| h07 restore | 0.73 | 1.00 | 0.83 |
| h08 comments | 0.93 | 0.93 | 1.00 |
| h09 recurring | 0.73 | 0.93 | 0.93 |
| h10 bulk | 0.79 | 0.92 | 0.92 |
| h11 merge | 0.65 | 0.83 | 0.83 |
| h12 invites | 0.82 | 0.71 | 0.86 |
| h13 budgets | 0.79 | 0.53 | 0.82 |
| h14 currency | 0.78 | 0.93 | 0.73 |
| h15 trend | 0.69 | 0.94 | 0.89 |

## What this shows

- **Four tries beat one.** C over A is the one difference whose interval is clear of zero. It was a
  secondary comparison, so treat it as strong evidence and not as the planned verdict.
- **Rewriting the harness did not measurably beat simply trying again.** If Harness² has an edge here,
  the data puts it at about 7 points at most. A disadvantage of up to 7 points is just as possible.
- **Harness² swings more.** It gained up to 20 points (h14) and lost up to 29 (h13). Of the 30 edited
  candidates, 10 scored below the run they were meant to improve.

It is not a proven tie. That needs the whole interval within 5 points either way. With differences
this variable, that would take roughly 25 to 35 tickets, if the true difference is near zero.

## What to know before relying on it

- **Ticket 16 does not count.** 15 tickets finished. `h16` stopped two steps short at the usage cap.
- **The cap was raised once.** The plan said 56% of the weekly limit. At 14 finished tickets it was raised
  to 60%, before anyone had opened the scores.
- **`h06` scored 0 everywhere because of one mistake.** The agent's code refused `parent_id: null`, which the
  ticket allows. The hidden test uses `null` in its setup, so every check failed. The check is correct but
  too harsh. With a softer setup, B minus C is +0.01 (-0.06 to +0.08). Without `h06` it is +0.00
  (-0.07 to +0.07). The conclusion is the same.
