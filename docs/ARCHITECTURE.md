# Architecture

The experiment has four parts: an app with tickets, a runner, the model calls and a scorer.

```mermaid
flowchart LR
    T["Tickets"] --> R["Runner<br/>bench/run.py"]
    H["Regular harness<br/>bench/harness_base"] --> R
    R --> W["Fresh copy of the app<br/>for every run"]
    W --> A["Agent<br/>Claude Haiku 4.5"]
    A --> S["Scorer<br/>bench/score.py"]
    X["Hidden tests"] --> S
    S --> P["Report<br/>bench/report.py"]
```

The agent never sees the hidden tests. They join its finished code only inside the scorer.

## What happens to one ticket

```mermaid
flowchart TD
    R1["Run 1: regular harness"] --> E1["Editor writes harness A<br/>general habits"]
    R1 --> E2["Editor writes harness B<br/>app knowledge"]
    E1 --> P1["Run with A"]
    E2 --> P2["Run with B"]
    P1 --> C["Editor compares the 3 runs<br/>and merges the best edits"]
    P2 --> C
    R1 --> C
    C --> F["Final run<br/>= Harness² answer"]
    R1 --> J["Judge picks 1 of 4<br/>= best-of-4 answer"]
    N["Runs 2, 3, 4: regular harness"] --> J
```

Both sides share run 1 and get 4 agent runs in total, so neither has more tries or a luckier start.

## The harness

A harness is a folder of plain files. `bench/harness.py` installs it where Claude Code looks for it.

| File in the harness | Becomes | Purpose |
|---|---|---|
| `system_prompt.md`, `guardrails.md`, `memory.md`, `tool_guidance.md` | `CLAUDE.md` | Always read by the agent |
| `skills/` | `.claude/skills/` | Know-how, loaded when needed |
| `subagents/` | `.claude/agents/` | Helpers the agent can call |
| `scripts/` | `.harness/scripts/` | Small tools it can run |

The paper also has a middleware plugin. It is left out here because it would let a model write code
that runs on its own on the laptop.

## Files in `bench/`

| File | Job |
|---|---|
| `run.py` | Decides what runs, saves every finished step, and continues after a stop |
| `model.py` | Makes one Claude Code call and logs tokens, cost and plan usage |
| `harness.py` | Checks and installs a harness |
| `score.py` | Runs the hidden tests. Also proves each ticket is fair |
| `report.py` | Works out the averages, the intervals and the verdict |
| `fake_claude.py` | A free stand-in for the model, to test everything else |
| `prompts/` | The instructions for the editor and the judge |

## Design decisions

| Decision | Why |
|---|---|
| Compare with best of 4, not one try | Otherwise Harness² could win just by having more tries |
| Hidden tests, not a model's opinion | A test gives the same answer every time |
| Editors and judge never see scores | The method is meant to work without an answer key |
| The winner rule was pushed before the first run | Nobody can change the rule to suit the result |
| Every step is saved | Usage limits stop the run several times, and nothing is paid for twice |
| The runner watches the plan's limits | It waits for session resets and stops at a weekly cap |

## Safety

- The agent can edit files only in its own copy of the app, and run only tests and harness scripts.
- An edited harness is cleaned first. It cannot switch to a stronger model, add hooks or give itself
  more permissions.
- The tests still run code that the agent wrote, so this limits the tools but is not a full sandbox.

## How a score is made

`score = share of goal checks passed × share of keep checks passed`

- **Goal checks** fail before the ticket is solved. They show whether the work was done.
- **Keep checks** pass before it. They show whether anything broke.
