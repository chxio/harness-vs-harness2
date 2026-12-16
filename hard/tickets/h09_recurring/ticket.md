# Recurring expenses

- `POST /<wid>/recurring` with `description`, `amount`, `category_id`, `day` (1 to 31), `start` (a month such
  as `2026-01`) and an optional `end` month. An end before the start is the field error `invalid_month`.
  Answer with the saved item and its `id`.
- `GET /<wid>/recurring` is a normal list. `DELETE /<wid>/recurring/<id>` stops it and keeps its expenses.
- `POST /<wid>/recurring/run` creates every expense that is due from the start month up to and including
  today, and answers `{"created": 3}`. The person who runs it is the creator. In a month that is too
  short, use its last day.
- Running it again never creates the same month twice, even if that expense was edited or deleted.
- Leave out closed months. If such a month is reopened, the next run creates the expense.
- Leave out items whose category has been deleted.
