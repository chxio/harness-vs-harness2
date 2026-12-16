CREATE TABLE expense_shares (
    expense_id INTEGER NOT NULL REFERENCES expenses(id),
    position INTEGER NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id),
    weight INTEGER NOT NULL,
    PRIMARY KEY (expense_id, position)
);
