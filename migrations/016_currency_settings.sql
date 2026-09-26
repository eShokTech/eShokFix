-- C4/D1: catálogo/configuración base de monedas.
-- El catálogo vive en código; aquí solo se guardan preferencias iniciales.

INSERT INTO app_settings (key, value)
VALUES ('main_currency_code', 'MXN')
ON CONFLICT(key) DO NOTHING;

INSERT INTO app_settings (key, value)
VALUES ('enabled_currency_codes', '["MXN", "USD"]')
ON CONFLICT(key) DO NOTHING;
