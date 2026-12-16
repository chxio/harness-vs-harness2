# Plan for the deciding test

Written and committed before its first run. Nothing below changes once it starts.

**Question.** With the same number of agent runs, does Harness² solve tickets better than trying the
regular harness four times and letting a judge pick?

**Setup**

- 16 tickets (`h01` to `h16`) on one Flask app, once each. All of them count, whatever they score.
- Agent: Claude Haiku 4.5. Editor and judge: Claude Sonnet 5.5.
- For each ticket: one regular run is shared. Harness² (B) uses it as its reference, then two probes
  and the final run. C adds three more regular runs and a judge. So B and C have 4 agent runs each.
- A, one regular run, is the average of the four regular runs.

**Why Haiku 4.5.** The newer Haiku 5.5 scored 0.96 or more on every regular run of `h01` to `h06`, which
leaves nothing to improve. Haiku 4.5 was tried once on those six tickets and scored between 0.67 and
0.89. Those trial runs do not count here. `h07` to
`h16` were not tried with any model.

**Score.** Share of goal checks passed times share of keep checks passed, per ticket.

**Rule.** Take B minus C for each ticket, and the 95% t interval of the average over tickets.

| Interval | Verdict |
|---|---|
| All above 0 | Harness² wins |
| All below 0 | The regular harness with 4 tries wins |
| Crosses 0, inside -0.05 to +0.05 | Practical tie |
| Anything else | Inconclusive |

Fewer than 15 finished tickets means no verdict. B minus A, C minus A and cost are reported too, but
do not decide the winner.

**Stopping.** The run ends after 16 tickets, or when the plan's weekly usage reaches 56%. Tickets run in
order, and results are not used to decide when to stop.
