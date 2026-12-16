# Large expenses need approval

- A workspace gets a setting `approval_limit`: an amount or `null`, at first `null`. Owners change it
  like the other settings. Changing it does not touch existing expenses.
- Every expense gets a `status`: `approved`, `pending` or `rejected`. A new expense above the limit is
  `pending`, any other is `approved`. Existing expenses are `approved`.
- `POST /<wid>/expenses/<id>/approve` and `/reject`, with `version`, answer with the expense. Only
  owners may decide, and not on an expense they created (`own_expense`, 403) unless they are the only
  owner. If it is not pending, answer `not_pending` (409).
- Raising the amount of an approved expense to above the limit makes it `pending` again. Editing a
  pending or rejected expense in any way decides its status again, as if it were new. Other edits
  keep the status.
- Only approved expenses count in the summary. The expense list gets a `status` filter.
- A month with pending expenses cannot be closed: `pending_expenses` (409).
