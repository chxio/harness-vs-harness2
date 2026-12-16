# The past of an expense

- `GET /<wid>/expenses/<id>/history` is a normal list of everything that happened to the expense: `id`,
  `action`, `user_id`, `at` and `changes`, as stored in the audit log. It also works for deleted expenses.
- `GET /<wid>/expenses/<id>?at=2026-06-01T10:00:00Z` answers with the expense as it was at that moment,
  including changes made in that same second, with the `version` it had. It also works for expenses
  that are deleted now. If it did not exist yet or was already deleted at that moment, answer
  `not_found`. Another format is the field error `invalid_time` for `at`.
