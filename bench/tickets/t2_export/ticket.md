# Export expenses to CSV

Add `GET /api/expenses/export.csv`. It downloads a file named `expenses.csv` with the expenses
that the list shows for the same filters, in the same order.

Columns, with a header row: `date,description,category,amount,tags`. Put several tags in one
cell, separated by a space. Add an "Export CSV" link to the page that uses the current filters.
