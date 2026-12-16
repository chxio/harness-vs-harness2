# Conventions

Every change must follow these rules, whether or not the ticket repeats them.

## Data

1. **Money** is whole paise in the database and a string with two decimals in the API (`"12.50"`).
   Never use floats. When an amount is divided, every part is rounded down to a whole paisa and the
   paise left over go one each to the first parts in the list.
2. **Deleting is soft**: set `deleted_at`. Deleted rows never appear in lists, totals or exports, and
   their routes answer `not_found`.
3. **Schema changes** go in a new file in `migrations/`. Never edit an existing one.
4. **Text** is stored through `core.text`, which trims it, collapses spaces and normalises Unicode.
   Names that must be unique are compared without regard to case.
5. **Dates**: ranges include both ends. "Today" always means today in the workspace's time zone. Take
   the time from `core.now()`, never from the system clock.

## Access

6. **Outsiders** get `not_found` (404) for everything in a workspace, the same as if it did not exist.
   Members whose role is too low get `forbidden` (403). Viewers read, editors also write, and owners
   also manage members, months and workspace settings.
7. An id in a request body that belongs to another workspace, or is deleted, is invalid input: the
   field error `not_found`, status 400.

## Writes

8. **Every route that changes data** uses `@write`, which handles the commit, the rollback and the
   `Idempotency-Key` header. Views never commit.
9. **Invalid input** is reported all at once: error code `invalid`, with one entry in `fields` for each
   bad field. Unknown fields are errors too. `core.read_body` does this.
10. **Versions**: rows that can be edited have a `version`. An edit must send the version it saw. If it
    is out of date, answer `conflict` (409). Every change to the row adds 1.
11. **Closed months**: nothing may add, change, move or remove an expense in a closed month, nor move
    one into it. Answer `month_closed` (409).
12. **Audit**: every created, changed or deleted row gets one `core.audit` entry, named
    `<thing>.<verb>`, such as `expense.update`. An edit that changes nothing writes no audit entry and
    no event, and keeps the version.
13. **Events**: other systems follow expenses through the outbox. Every audit entry about an expense
    also gets a `core.emit` event with the same name.
14. A request that fails leaves nothing behind.

## Reading

15. **Lists** return `{"items": [...], "next": <cursor or null>}`, newest first, through `core.paginate`.
