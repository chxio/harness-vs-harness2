CREATE TABLE rates (
    workspace_id INTEGER NOT NULL REFERENCES workspaces(id),
    currency TEXT NOT NULL,
    date TEXT NOT NULL,
    micros INTEGER NOT NULL,
    PRIMARY KEY (workspace_id, currency, date)
);
ALTER TABLE expenses ADD COLUMN currency TEXT NOT NULL DEFAULT 'INR';
ALTER TABLE expenses ADD COLUMN rupees_paise INTEGER;
UPDATE expenses SET rupees_paise = amount_paise;
