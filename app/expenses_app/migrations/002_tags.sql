CREATE TABLE expense_tags (
    expense_id INTEGER NOT NULL REFERENCES expenses(id),
    tag TEXT NOT NULL,
    PRIMARY KEY (expense_id, tag)
);
