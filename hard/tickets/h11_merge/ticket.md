# Merge two categories

Add `POST /<wid>/categories/<id>/merge` with `version` (of this category) and `into`, the id of another
category. All expenses of this category move to the other one, this category is deleted, and the
answer is the other category. Merging a category into itself is the field error `same_category`.

Deleted expenses move as well, so that nothing points to a deleted category, but for them this is
not a change anyone needs to hear about: no audit entry, no event and no new version.
