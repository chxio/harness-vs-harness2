# Lesson 1: the app and its tests

**How a web app fits together.** When you press "Add expense":

1. `static/app.js` in the browser sends a request: `POST /api/expenses`.
2. `expenses.py` on the server checks who you are, checks the input, and saves a row.
3. SQLite stores that row in a file.
4. The server answers with JSON, and the browser redraws the table.

The browser part is the *frontend*. The rest is the *backend*. The list of requests the backend
accepts is the *API*.

**What a good test does.** It sets something up, does one thing, and checks the result. Open
`app/tests/test_app.py` and read `test_list_filters`: it adds two expenses, filters, and checks that
only the right one comes back.

**Why the app has bugs.** Its 8 tests all pass, yet the totals are wrong when you filter. Passing
tests only prove what they check. That is why each ticket has hidden tests that look harder.

## Try this

1. In `app/`, run `pip install -r requirements.txt`, then `python run.py`.
2. Open http://127.0.0.1:5000, create an account and add an expense for yesterday and one for today.
3. Set both "From" and "To" to today and press Apply. The total does not match the list.
4. Find the cause in `expenses_app/reports.py`. Hint: which filters does the `grand` query use?

Do not fix it here. It is ticket 1, and the agents need to find it too.
