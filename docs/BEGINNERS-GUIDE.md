# Beginner's guide

What this project did, in plain words. No coding background needed.

## The idea in one minute

An AI coding agent is like a new employee. The **model** is their brain. The **harness** is everything
around them: the instructions, the checklists, the tools and the notes on their desk.

- A **regular harness** is written once by a person. Every task gets the same desk.
- **Harness²** ("harness squared") is a research idea from Google and Northwestern University. For each
  task, an AI looks at a first attempt, rewrites the instructions, and tries again.

**The question:** is rewriting the instructions better than simply trying again a few times?

**The answer here:** we could not tell them apart. Both scored 80%, and rewriting cost more.

## How we tested it

1. **We built a small web app** for tracking a team's shared expenses.
2. **We wrote tickets,** which are small jobs such as "let people import expenses from a spreadsheet".
3. **We wrote hidden tests** for each ticket. Think of an exam whose answer sheet the student never sees.
4. **We let the AI solve each ticket in three ways:**

| Way | Like a student who... |
|---|---|
| A: one try | hands in the first attempt |
| B: Harness² | gets better study notes after each attempt, then hands in the last one |
| C: best of 4 | writes four attempts, and a teacher without the answer sheet picks one |

B and C both get four attempts. That makes it fair. Comparing B with A alone would not be, because
B had more practice.

5. **We wrote down the rule for winning before starting,** so nobody could bend it later.

## What happened

| Day | What we learned |
|---|---|
| 16 Dec, morning | The first 5 tickets were too easy. All three ways scored 100%, so the test told us nothing |
| 16 Dec, midday | Harder tickets were still too easy for the newest small model, Haiku 5.5 |
| 16 Dec, afternoon | An older model, Haiku 4.5, made real mistakes. Now there was something to measure |
| 16 to 17 Dec | The deciding test ran for about 28 hours, mostly waiting for usage limits to reset |

| Way | Average score | Cost per ticket |
|---|---|---|
| A: one try | 72% | $0.38 |
| B: Harness² | 80% | $2.54 |
| C: best of 4 | 80% | $1.70 |

## Why the verdict is "inconclusive"

Imagine two batsmen who both average 50 over 15 innings. You cannot say who is better. You also cannot
say they are exactly equal, because 15 innings is not many.

It is the same here. The averages match, but with 15 tickets the real gap could be up to about 7 points
in either direction. Our rule for a proven tie was 5 points or less. About 25 to 35 tickets could
settle it.

We stopped at 15 because the project ran on one Claude Pro subscription, and its weekly limit was the
budget. The laptop itself was fast enough.

## What we can still say

- **Trying four times beat trying once,** by about 8 points. This is the clearest finding.
- **Rewriting the instructions was less steady.** It helped a lot on some tickets and hurt on others.
- **It cost more** for the same average score.

## Words you will see

| Word | Meaning |
|---|---|
| Agent | An AI that takes steps by itself, such as reading files and changing code |
| Harness | Everything around the model that guides it |
| Ticket | One small job to do on the app |
| Hidden test | An automatic check that the agent cannot see |
| Token | A small piece of text. AI use is priced by the number of tokens |
| Baseline | The simple method that a new idea has to beat |
| 95% interval | The range where the true value probably lies. A narrow range means more certainty |
| Inconclusive | The data does not settle the question |

## Try it yourself, for free

You need Python. In the project folder, run:

```
pip install flask pytest
python bench/score.py
```

This checks the pilot's five tickets. "Untouched" is the app before anyone works on it, and it scores 0.
"Reference" is a correct solution, and it scores 1. It uses no AI and costs nothing.

Next, try [lesson 1](../lessons/1-the-app-and-its-tests.md), where you find a real bug in the small app.
Then read [the architecture](ARCHITECTURE.md) to see how the pieces connect.
