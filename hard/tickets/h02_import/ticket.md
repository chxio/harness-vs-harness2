# Import expenses from CSV

Add `POST /<wid>/expenses/import` with `csv` (the file's text) and an optional `dry_run` (true or
false). The first row names the columns `date`, `description`, `category` and `amount`, in any order
and any case. Files saved by Excel start with a byte order mark. Skip empty lines. Categories are
given by name.

- If the four columns are not exactly these, the field error for `csv` is `invalid_header`. More than
  1000 expenses is `too_long`.
- A row with the same date, description, category and amount as an expense that already exists, or as
  an earlier row, is skipped. Descriptions that differ only in upper and lower case are the same.
- If any row is wrong, import nothing and answer 400 with
  `{"error": {"code": "import_failed", "lines": {"3": {"amount": "invalid_amount"}}}}`. Report every
  bad row and every bad column, with the line number where the row starts in the file. Use the same
  codes as for a single expense. A date in a closed month is `month_closed`.
- Otherwise answer 200 with `{"created": 2, "skipped": 1}`. A dry run answers exactly the same but
  saves nothing.
