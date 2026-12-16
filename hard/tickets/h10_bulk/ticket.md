# Change many expenses at once

Add `POST /<wid>/expenses/bulk` with `items`, a list like `[{"id": 12, "version": 3}]`, and one or more
of `description`, `category_id` and `spent_on`, which are set on all of them. It answers
`{"changed": 2}`, the number of expenses that really changed.

`items` needs 1 to 100 different expenses, otherwise the field error is `invalid_items`. If there is
nothing to set, answer `nothing_to_set` (400).

Either everything works or nothing changes. If some expenses cannot be changed, answer 409 with
`{"error": {"code": "bulk_failed", "items": {"12": "conflict"}}}`, listing every one with `not_found`,
`conflict` or `month_closed`. If several apply to one expense, use the first in that order.
