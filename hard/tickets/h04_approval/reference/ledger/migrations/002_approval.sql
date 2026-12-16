ALTER TABLE workspaces ADD COLUMN approval_limit INTEGER;
ALTER TABLE expenses ADD COLUMN status TEXT NOT NULL DEFAULT 'approved';
