# Invite people by link

- `POST /<wid>/invites` with `email` and `role`, for owners. The answer has `id`, `email`, `role`, `expires_at`
  and a secret `token`. The token is shown only here, and the database must not contain it.
  Inviting a member is `already_member` (409). The person may not have an account yet.
- `GET /<wid>/invites`, for owners, is a normal list of the open ones, without tokens.
  `DELETE /<wid>/invites/<id>` withdraws one.
- `POST /api/invites/accept` with `token`: the signed-in person joins with that role, and the answer is
  the workspace. An unknown, used, withdrawn or expired token, or one for another email address, is
  always `invalid_invite` (404).
- An invite works for 7 days. At `expires_at` it no longer works and is no longer open.
- A new invite for the same address replaces the open one.
