ALTER TABLE financial_operations ADD COLUMN notes TEXT NOT NULL DEFAULT '';
CREATE INDEX IF NOT EXISTS idx_financial_operations_notes ON financial_operations(notes);
