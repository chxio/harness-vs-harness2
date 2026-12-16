# Restore deleted expenses

- `GET /<wid>/trash` is a normal list of deleted expenses. Each also has `deleted_at`, as stored.
- `POST /<wid>/expenses/<id>/restore` brings one back (`expense.restore`) and answers with the expense.
  An expense that is not deleted is `not_deleted` (409).
- After 30 days (30 times 24 hours) a deleted expense leaves the trash for good: it is no longer
  listed, and restoring it is `too_old` (409). At exactly 30 days it can still be restored.
- If its category has been deleted, answer `category_gone` (409). The body can have a `category_id` to
  put the expense in another category instead.
