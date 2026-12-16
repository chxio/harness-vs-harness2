CREATE TABLE budgets (
    workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    category_id INTEGER NOT NULL REFERENCES categories(id),
    month TEXT NOT NULL,
    amount_paise INTEGER,
    PRIMARY KEY (category_id, month)
);
