# Split an expense between members

Add `PUT /<wid>/expenses/<id>/split` with `version` and `shares`, a list like
`[{"user_id": 3, "weight": 2}, {"user_id": 5, "weight": 1}]`. Weights are whole numbers from 1 to
1000, and a person can appear once. An empty list removes the split. Anything wrong in `shares` is
the field error `invalid_shares`, except a person who is not in the workspace, which is `not_found`.
It counts as editing the expense (`expense.update`) and answers with the expense.

Every expense in the API gets a `split` field: `[{"user_id": 3, "amount": "6.67"}, ...]` in the order
the shares were sent, or `null`. If the expense amount changes later, the same weights apply to the
new amount.

Add `GET /<wid>/balances`, which returns `items` with `user_id`, `paid`, `owed` and `net`, by rising
`user_id`. The creator of an expense paid it. An expense without a split is owed by its creator. `net`
is paid minus owed. List all members, and also people who left but whose `net` is not zero.
