# Monthly budgets with carry-over

- `PUT /<wid>/budgets` with `category_id`, `month` and `amount`, for editors, answers with those three. The
  budget applies to that month and every later month until another one is set. `null` as amount ends
  it from that month on.
- `GET /<wid>/budgets?month=2026-06` (default: the current month) returns `items`, by category name, for
  every category with a budget in that month: `category_id`, `budget`, `carried`, `spent` and `left`.
- `left` is budget plus carried minus spent, and can be negative. What is left at the end of a month is
  carried into the next one. Overspending is not carried: the next month then starts with zero.
- Nothing is carried into a month from before the budget began or from before a break.
