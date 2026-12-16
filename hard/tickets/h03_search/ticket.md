# Search expenses

Add `GET /<wid>/expenses/search?q=...`, a normal list of expenses. `q` holds terms separated by
spaces, and an expense must match all of them:

- `lunch` or `"team lunch"`: the description contains this text, in any case
- `cat:food` or `cat:"Eating out"`: the category has this name, in any case. With several `cat:` terms,
  any one of them is enough.
- `amount:100`, `amount:>100`, `amount:<=99.50`, `amount:100..250`: also `>=` and `<`. A range includes
  both ends.
- `on:2026-06-01`, `on:2026-06` for a whole month, `on:2026-05..2026-06-10` for a range. Either end
  of a date range can be left out.
- `by:me` or `by:asha@example.com`: who created it

A `-` in front of any term means "does not match". Each `-cat:` term excludes that category. Anything
else with a colon, a bad value, a missing closing quote or an empty `q` is the field error
`invalid_query` for `q`. A category or person that does not exist simply matches nothing.
