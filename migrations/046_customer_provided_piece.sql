-- Record whether the repair used a piece supplied by the customer.
-- This is separate from the labor warranty and is printed on the receipt.
ALTER TABLE service_orders
ADD COLUMN customer_provided_piece INTEGER NOT NULL DEFAULT 0;
