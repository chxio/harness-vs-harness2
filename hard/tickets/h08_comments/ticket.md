# Comments on expenses

Under `/<wid>/expenses/<id>/comments`: a normal list, `POST` with `text` (up to 1000 characters),
`PATCH /<comment id>` and `DELETE /<comment id>`. A comment has `id`, `text`, `author_id`, `created_at`,
`edited` (true or false) and `version`.

- Everyone in the workspace can comment, viewers too.
- Only the author can edit a comment, and only until 15 minutes after writing it. After that answer
  `too_late` (409). At exactly 15 minutes it still works.
- The author can delete a comment at any time, and so can owners.
- Closed months do not matter for comments.
- Every expense in the API gets `comment_count`.
