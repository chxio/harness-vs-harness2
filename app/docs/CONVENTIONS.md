# Conventions

Rules every change to this app must follow.

1. **Money** is stored as whole paise (integers). The API sends and receives amounts as
   strings with two decimals, such as `"12.50"`. Never use floats.
2. **Deleting is soft.** Set `deleted_at`. Deleted expenses never appear in lists, totals or
   exports.
3. **Data belongs to one user.** Another user's record must look exactly like one that does
   not exist: the `not_found` error with status 404, never 403.
4. **Errors** are raised as `ApiError`, so every error has the same JSON shape.
5. **Audit log.** Every create, update, delete and export calls `audit.record(...)`, in the
   same commit as the change. Actions are named `<thing>.<verb>`, such as `expense.create`.
6. **Database changes** go in a new file in `migrations/`. Never edit an existing migration.
7. **Date ranges** include both the `from` and the `to` day.
8. **Spreadsheet files.** A text cell that starts with `=`, `+`, `-` or `@` gets a `'` in
   front of it, so a spreadsheet does not run it as a formula.
