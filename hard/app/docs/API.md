# API

Everything below `/api/workspaces` needs a session cookie from `POST /api/auth/register` or `/login`.

| Route under `/api/workspaces` | Lowest role |
|---|---|
| `GET`, `POST /` | signed in |
| `GET`, `PATCH /<wid>` | viewer, owner |
| `GET`, `POST /<wid>/members`, `PATCH`, `DELETE /<wid>/members/<user_id>` | viewer to read, owner |
| `GET`, `POST /<wid>/categories`, `PATCH`, `DELETE /<wid>/categories/<id>` | viewer to read, editor |
| `GET`, `POST /<wid>/expenses`, `GET`, `PATCH`, `DELETE /<wid>/expenses/<id>` | viewer to read, editor |
| `GET /<wid>/months`, `POST /<wid>/months/<YYYY-MM>/close`, `/reopen` | viewer to read, owner |
| `GET /<wid>/reports/summary?month=` | viewer |

The expense list takes the filters `from`, `to` and `category_id`. Lists take `limit` and `after`.
