# Regular harness vs Harness²

An AI coding agent is a model plus a **harness**: the instructions, tools, memory and helpers
around it. This repo asks whether an agent that rewrites its own harness for each task
(Harness², [Google Cloud AI Research and Northwestern, 2026](https://arxiv.org/abs/2610.14224))
beats a fixed harness given the same number of tries.

**Verdict: inconclusive.** On 15 hard tickets with Claude Haiku 4.5, both scored 0.80 at the same number
of agent runs, and Harness² cost about 1.5 times as much. The true difference could be up to about 7
points either way. The whole project ran on one laptop and one Claude Pro plan, and used about $67 of
tokens at API prices. The plan's usage limit is the main reason the test could not be larger.

- [The result](results/deciding-test.md), with setup, costs and limits
- [Recommendations](results/recommendations.md): what to use for light, hard and failing tasks
- [Beginner's guide](docs/BEGINNERS-GUIDE.md): what was done and why, with no background needed
- [Architecture](docs/ARCHITECTURE.md): how the pieces fit together
- [The earlier pilot](results/pilot.md)
- [LinkedIn carousel](docs/media/Harness2-vs-trying-again-carousel.pdf) (8 pages, PDF)

## What is compared

| Setup | What happens for each ticket | Agent runs |
|---|---|---|
| A | Regular harness, one run | 1 |
| B | Harness²: reference run, two edited harnesses tried, the best edits merged, final run | 4 |
| C | Regular harness four times, a judge picks one | 4 |

C matters most. B gets four runs, so beating A could just mean it had more tries.

**The rule, fixed before any real run:** B wins only if the 95% interval of its average gain over C,
compared ticket by ticket, is above zero. Below 15 tickets the report refuses to name a winner. The full
rule is in [hard/PLAN.md](hard/PLAN.md).

## How it is scored

Agents fix tickets in a small expense tracker (`app/`). Each ticket has hidden tests. "Goal" checks
fail before the ticket is solved, and "keep" checks catch anything that broke.

`score = share of goal checks passed × share of keep checks passed`

`python bench/score.py` proves the tickets are fair: the untouched app scores 0 and a reference
solution scores 1 on every ticket. Editors and judges never see scores or hidden tests.

## Run it

You need Python with Flask and pytest, and Claude Code signed in.

```
python -m pytest bench -q                                      # free tests, about 4 minutes
python bench/run.py --work ../work-fake --max-usd 5 --fake 0.3 0.8   # free rehearsal
python bench/run.py --work ../work-t1 --max-usd 4 --tickets t1_summary   # one real ticket
python bench/report.py ../work-t1
```

That uses the pilot's easy tickets. For the deciding test, set the environment variable `BENCH_SUITE` to
`hard` and add `--paired --agent claude-haiku-4-5`. The full test used about $61 at API prices.

`--max-usd` counts tokens at API prices. On a Claude plan it is a measure of usage, not a bill. The
run stops starting new calls at that total, and the same command continues where it stopped.

## Limits of this version

- It is a small reimplementation from the paper, not Google's code.
- The harness has seven of the paper's eight parts. The middleware plugin is left out, because it
  would let a model write code that runs on its own on your computer.
- Every ticket starts fresh. The paper's library of lessons from earlier tasks is not included.
- All tickets use one small app, so a result says little about other kinds of work.
- The agent can only edit files in its own folder and run tests and harness scripts. Those still run
  code it wrote, so this is a limit on tools and not a full sandbox.

## Where things are

- `app/`: the expense tracker
- `bench/tickets/`: the pilot's tickets, hidden tests and reference solutions
- `hard/`: the larger app and tickets of the deciding test (set `BENCH_SUITE=hard` to use them)
- `results/`: what the real runs showed
- `bench/harness_base/`: the regular harness
- `bench/prompts/`: what the Harness² editors and the judge are told
- `bench/run.py`, `bench/report.py`: the experiment and its report
- `docs/`: the beginner's guide and the architecture
- `lessons/`: a hands-on exercise with the app
