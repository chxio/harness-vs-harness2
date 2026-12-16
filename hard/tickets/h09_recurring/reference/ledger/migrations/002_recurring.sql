CREATE TABLE recurring (
    id INTEGER PRIMARY KEY,
    workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    category_id INTEGER NOT NULL REFERENCES categories(id),
    description TEXT NOT NULL,
    amount_paise INTEGER NOT NULL,
    day INTEGER NOT NULL,
    start TEXT NOT NULL,
    "end" TEXT,
    deleted_at TEXT
);
CREATE TABLE recurring_done (
    recurring_id INTEGER NOT NULL REFERENCES recurring(id),
    month TEXT NOT NULL,
    PRIMARY KEY (recurring_id, month)
);
