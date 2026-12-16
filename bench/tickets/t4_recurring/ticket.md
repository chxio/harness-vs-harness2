# Recurring monthly expenses

Rent and subscriptions repeat every month. Add these routes:

- `POST /api/recurring` with `description`, `category`, `amount`, `day_of_month` (1 to 31) and
  `start_date`, plus an optional `end_date`. Returns 201 and the saved item with its `id`. A wrong
  day gives the error code `invalid_day`. An end before the start gives `invalid_date`.
- `GET /api/recurring` returns `{"recurring": [...]}`, oldest first.
- `DELETE /api/recurring/<id>` stops it and returns 204. Expenses already created stay.
- `POST /api/recurring/run` with `{"through": "2026-03-31"}` creates every expense due from the
  start date up to and including that day, and returns `{"created": <number>}`.

Running it twice must never create the same month's expense twice, even if the person has
edited or deleted that expense. In a month that is too short, use its last day. No UI needed.
