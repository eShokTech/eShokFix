-- C4: datos de cierre físico del corte de caja.
-- Se conservan como fotografía histórica y no se recalculan después.
ALTER TABLE cash_cuts ADD COLUMN opening_cash REAL NOT NULL DEFAULT 0;
ALTER TABLE cash_cuts ADD COLUMN expected_cash REAL NOT NULL DEFAULT 0;
ALTER TABLE cash_cuts ADD COLUMN counted_cash REAL;
ALTER TABLE cash_cuts ADD COLUMN cash_difference REAL;
ALTER TABLE cash_cuts ADD COLUMN cash_currency_code TEXT NOT NULL DEFAULT 'MXN';
