-- 025: condiciones de garantía configurables por reparación y variante.
-- Las condiciones se copian al registro histórico al aplicar la garantía.

ALTER TABLE repair_types ADD COLUMN warranty_conditions TEXT NOT NULL DEFAULT '';
ALTER TABLE repair_type_variants ADD COLUMN warranty_conditions TEXT NOT NULL DEFAULT '';

UPDATE repair_types
SET warranty_conditions = CASE code
    WHEN 'CAMBIO_PANTALLA' THEN 'Cubre defectos relacionados directamente con la pantalla instalada. No cubre golpes, caídas, humedad, líquidos, presión, daño físico ni manipulación de terceros.'
    WHEN 'CAMBIO_BATERIA' THEN 'Cubre defectos relacionados directamente con la batería instalada. No cubre golpes, caídas, humedad, líquidos, daño físico ni manipulación de terceros.'
    WHEN 'CENTRO_CARGA' THEN 'Cubre fallas relacionadas directamente con el centro de carga instalado. No cubre golpes, humedad, líquidos, daño físico ni manipulación de terceros.'
    WHEN 'SOFTWARE' THEN 'Cubre fallas relacionadas con el servicio de software realizado. No cubre daños físicos, humedad, manipulación de terceros ni fallas ajenas al servicio realizado.'
    ELSE warranty_conditions
END
WHERE warranty_conditions = '';

UPDATE repair_type_variants
SET warranty_conditions = (
    SELECT warranty_conditions
    FROM repair_types
    WHERE repair_types.id = repair_type_variants.repair_type_id
)
WHERE warranty_conditions = '';
