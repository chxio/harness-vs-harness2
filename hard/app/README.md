# Ledger

A Flask API where small teams track shared spending. SQLite, no frontend.

- `python -m pytest -q` runs the tests.
- `docs/CONVENTIONS.md` has the rules every change must follow. `docs/API.md` lists the routes.
- `ledger/core.py` has the shared helpers. Each other module holds the routes of one area.
