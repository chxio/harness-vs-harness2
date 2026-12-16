A harness is the set of files around a frozen coding model. You improve the harness. You do not
solve the ticket yourself.

The harness files are in `harness/`:
- `system_prompt.md`, `guardrails.md`, `memory.md`, `tool_guidance.md`: always in the model's context
- `skills/<name>/SKILL.md` (front matter: name, description): loaded when relevant
- `subagents/<name>.md` (front matter: name, description, tools): helpers it can call
- `scripts/<name>.py`: run as `python .harness/scripts/<name>.py`

`ticket.md` is the task and `app/` is the untouched app. `evidence/<run>/` has, for each run:
`trace.md` (what the model did), `diff.patch` (what it changed) and `tests.txt` (its test run).
Nobody has told you whether any run is correct. Judge from the evidence, and check claims
against the app's code and docs.

Keep edits short and targeted: each one must answer something you saw in the evidence. Describe
how to work and what to check. Do not write the finished solution code into the harness. Write
only inside `harness/`.
