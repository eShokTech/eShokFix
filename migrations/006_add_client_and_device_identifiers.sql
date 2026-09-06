-- B1: Identificadores visibles y estado de clientes/equipos

ALTER TABLE clients
ADD COLUMN client_number INTEGER;

ALTER TABLE clients
ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1;

ALTER TABLE devices
ADD COLUMN client_device_number INTEGER;

ALTER TABLE devices
ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1;


-- Asignar números visibles permanentes a los clientes existentes.
-- Se utiliza el ID interno únicamente para establecer la numeración inicial.
UPDATE clients
SET client_number = (
    SELECT COUNT(*)
    FROM clients AS c2
    WHERE c2.id <= clients.id
);


-- Asignar EQ1, EQ2, EQ3... dentro de cada cliente.
-- La numeración queda determinada por el ID interno actual,
-- pero posteriormente será persistida en client_device_number.
UPDATE devices
SET client_device_number = (
    SELECT COUNT(*)
    FROM devices AS d2
    WHERE d2.client_id = devices.client_id
      AND d2.id <= devices.id
);


-- Evita que un mismo número visible se repita dentro de un cliente.
CREATE UNIQUE INDEX IF NOT EXISTS
idx_devices_client_device_number
ON devices(client_id, client_device_number);


-- Evita que dos clientes tengan el mismo número visible.
CREATE UNIQUE INDEX IF NOT EXISTS
idx_clients_client_number
ON clients(client_number);