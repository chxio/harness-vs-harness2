# What I would do, based on this PoC

**Start simple and add effort only when the agent fails.** These are practical suggestions from a small
test, not proven rules.

| Situation | Suggestion | What we saw | Strength |
|---|---|---|---|
| Light daily tasks | Regular harness, one try | All three ways scored 100% on 5 easy tickets. One try cost $0.01 and Harness² $0.50 | Fair, but only 5 tickets |
| The agent keeps failing | Try a newer model first | On the same 6 hard tickets, the average single try went from 78% (Haiku 4.5) to 99% (Haiku 5.5). Cost per try fell from $0.44 to $0.03 | Good signal, but not a planned comparison |
| Still hard, and it matters | Run it a few times and pick the best | Best of 4 beat one try by 8 points (95% interval: 4 to 12) | The clearest result |
| All of that falls short | Then test Harness² | It matched best of 4 at 80% and cost about 1.5 times as much | Inconclusive |

## Does the choice matter for light daily work?

In this test, no. The plain setup already solved everything, so Harness² only added cost. A task is
"light" here if one good try usually gets it right.

## When Harness² could still be worth it

We did not test these, so treat them as ideas:

- **Many similar tasks.** The full method saves lessons and reuses them. This version started fresh each
  time.
- **No newer model is available,** for example because of company rules.

## Before you rely on this

- Have a pass or fail check for your own tasks. Without one you cannot tell which setup is better.
- The 99% comes from 18 runs and the 78% from 6, all on one app.
- Details: [deciding test](deciding-test.md) and [pilot](pilot.md).
