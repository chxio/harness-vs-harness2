# Spending over time

Add `GET /<wid>/reports/trend` with `from`, `to` (days) and `by` (`week`, `month` or `quarter`), all required.
It returns `items`, oldest first, one for each week (Monday to Sunday), calendar month or calendar
quarter that the range touches, also when nothing was spent. Each has:

- `start` and `end`: the first and last day, cut to the range at both ends
- `total` and `count`
- `change`: the change in percent from the period before it in the answer, with one decimal, rounded
  half away from zero, such as `"12.5"` or `"-100.0"`. It is `null` for the first period and when the
  period before had no spending.

If `to` is before `from`, the field error for `to` is `invalid_date`. More than 120 periods is `too_long`
for `to`.
