-- ============================================================
-- eShokFix - Migración 005
-- Agregar moneda propia a cada expediente
-- ============================================================

ALTER TABLE service_orders
ADD COLUMN currency_code TEXT NOT NULL DEFAULT 'MXN';

-- ============================================================
-- FIN DE MIGRACIÓN 005
-- ============================================================