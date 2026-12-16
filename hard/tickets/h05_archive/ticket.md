# Archive a workspace

Owners can archive a workspace with `POST /<wid>/archive` and bring it back with
`POST /<wid>/unarchive`. Both answer with the workspace, which gets a new field `archived` (true or
false).

An archived workspace can be read but nothing in it can be changed: answer `archived` (409). People
whose role is too low for a change still get `forbidden`. The list of workspaces leaves archived ones
out, and `?archived=true` lists only those.
