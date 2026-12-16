CREATE TABLE recurring (
    id INTEGER PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
    day_of_month INTEGER NOT NULL,
    start_date TEXT NOT NULL,
    end_date TEXT,
    deleted_at TEXT
);

CREATE TABLE recurring_runs (
    recurring_id INTEGER NOT NULL REFERENCES recurring(id),
    month TEXT NOT NULL,
    PRIMARY KEY (recurring_id, month)
);
