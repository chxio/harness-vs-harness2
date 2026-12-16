# API

All routes except register and login need a session cookie.

| Route | What it does |
|---|---|
| `POST /api/auth/register`, `/login`, `/logout` | Accounts |
| `GET /api/expenses` | List. Filters: `from`, `to`, `category`, `tag` |
| `POST /api/expenses` | Create |
| `GET`, `PATCH`, `DELETE /api/expenses/<id>` | One expense |
| `PUT /api/expenses/<id>/tags` | Replace its tags |
| `GET /api/expenses/<id>/history` | Its audit history, also after deletion |
| `GET /api/reports/summary` | Totals. Filters: `from`, `to`, `category` |
