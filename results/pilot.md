# Pilot: 5 tickets, once each (16 December 2026)

Agent: Claude Haiku 5.5. Editor and judge: Claude Sonnet 5.5.

| Setup | Average score | Fully solved | API-price cost per ticket |
|---|---|---|---|
| A: regular, 1 run | 1.00 | 5 of 5 | $0.01 |
| B: Harness² | 1.00 | 5 of 5 | $0.50 |
| C: regular, best of 4 | 1.00 | 5 of 5 | $0.16 |

**This does not show which harness is better.** The regular harness solved 29 of its 30 single runs
perfectly, so there was no room for Harness² to score higher. It does show that on tickets this
easy, Harness² costs about three times as much as C and adds nothing to the score.

What else we learned:

- The method runs as designed. The editors changed the harness every time, and 0 of 10 edited
  candidates scored below their reference run.
- The one imperfect run missed the `tag` filter on ticket 1. The judge in C did not pick it.
- No transcript mentions the hidden tests.

One problem along the way: the log reader crashed on runs where Claude Code had refused a shell
command. Their finished transcripts were recovered and scored, not run again, because repeating only
those runs could have skewed the comparison.

**Next:** tickets hard enough that the regular harness often falls short.
