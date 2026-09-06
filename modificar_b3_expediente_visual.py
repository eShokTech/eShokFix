from pathlib import Path


FILE = Path("app/views/expediente_view.py")

text = FILE.read_text(encoding="utf-8")


# ==============================================================
# 1. AGREGAR ESTILO PARA EL ID DEL CLIENTE
# ==============================================================

old = '''            QLabel#sectionTitle {
                color: #292934;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#fieldLabel {
'''

new = '''            QLabel#sectionTitle {
                color: #292934;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#sectionId {
                color: #292934;
                font-size: 15px;
                font-weight: 700;
                font-style: italic;
            }

            QLabel#fieldLabel {
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró el bloque de estilos de sectionTitle."
    )

text = text.replace(old, new, 1)


# ==============================================================
# 2. HERO: SEPARAR EQUIPO E ID DEL EQUIPO
# ==============================================================

old = '''        # Equipo
        device_layout = QVBoxLayout()
        device_layout.setSpacing(2)

        device_caption = QLabel("EQUIPO")
        device_caption.setObjectName("heroCaption")

        self.device_label = QLabel("-")
        self.device_label.setObjectName("heroDevice")
        self.device_label.setWordWrap(True)

        device_layout.addWidget(device_caption)
        device_layout.addWidget(self.device_label)

        hero_layout.addLayout(device_layout, 1)

        # Servicio
'''

new = '''        # Equipo
        device_layout = QVBoxLayout()
        device_layout.setSpacing(2)

        device_caption = QLabel("EQUIPO")
        device_caption.setObjectName("heroCaption")

        self.device_label = QLabel("-")
        self.device_label.setObjectName("heroDevice")
        self.device_label.setWordWrap(True)

        device_layout.addWidget(device_caption)
        device_layout.addWidget(self.device_label)

        hero_layout.addLayout(device_layout, 1)

        # ID del equipo
        device_id_layout = QVBoxLayout()
        device_id_layout.setSpacing(2)

        device_id_caption = QLabel("ID EQUIPO")
        device_id_caption.setObjectName("heroCaption")

        self.device_id_label = QLabel("-")
        self.device_id_label.setObjectName("heroDevice")

        device_id_layout.addWidget(device_id_caption)
        device_id_layout.addWidget(self.device_id_label)

        hero_layout.addLayout(device_id_layout)

        # Servicio
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró el bloque HERO de EQUIPO."
    )

text = text.replace(old, new, 1)


# ==============================================================
# 3. CLIENTE: CREAR TITULO + ID EN LA MISMA LINEA
# ==============================================================

old = '''        # Cliente
        client_card = self.create_card("CLIENTE")
        client_layout = client_card.layout()

        self.client_name = self.create_field(
'''

new = '''        # Cliente
        client_card = self.create_card("CLIENTE")
        client_layout = client_card.layout()

        client_title_layout = QHBoxLayout()
        client_title_layout.setSpacing(8)

        client_title_layout.addWidget(
            self.section_label("CLIENTE")
        )

        self.client_id_label = QLabel("-")
        self.client_id_label.setObjectName("sectionId")

        client_title_layout.addWidget(
            self.client_id_label
        )

        client_title_layout.addStretch()

        self.client_name = self.create_field(
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró el bloque CLIENTE."
    )

text = text.replace(old, new, 1)


# ==============================================================
# 4. CLIENTE: USAR EL TITULO CON ID
# ==============================================================

old = '''        client_layout.addWidget(
            self.section_label("CLIENTE")
        )

        client_layout.addLayout(client_row)
'''

new = '''        client_layout.addLayout(
            client_title_layout
        )

        client_layout.addLayout(client_row)
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró el titulo actual de CLIENTE."
    )

text = text.replace(old, new, 1)


# ==============================================================
# 5. EQUIPO: ELIMINAR EQ DEL CAMPO MARCA / MODELO
# ==============================================================

old = '''            if brand_model:
                self.brand_model[1].setText(
                    f"{code} · {brand_model}"
                )
            else:
                self.brand_model[1].setText(
                    f"{code} · Sin marca / modelo"
                )
'''

new = '''            if brand_model:
                self.brand_model[1].setText(
                    brand_model
                )
            else:
                self.brand_model[1].setText(
                    "Sin marca / modelo"
                )
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró el bloque de Marca / Modelo."
    )

text = text.replace(old, new, 1)


# ==============================================================
# 6. CLIENTE: ELIMINAR CL DEL NOMBRE
# ==============================================================

old = '''            self.client_name[1].setText(
                f"{client_code} · {client_name}"
            )

            self.client_phone[1].setText(
'''

new = '''            self.client_id_label.setText(
                client_code
            )

            self.client_name[1].setText(
                client_name
            )

            self.client_phone[1].setText(
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró el bloque del nombre del cliente."
    )

text = text.replace(old, new, 1)


# ==============================================================
# 7. CLIENTE SIN CLIENTE
# ==============================================================

old = '''        else:
            self.client_name[1].setText(
                "Sin cliente"
            )

            self.client_phone[1].setText("-")
            self.client_email[1].setText("-")
'''

new = '''        else:
            self.client_id_label.setText("-")

            self.client_name[1].setText(
                "Sin cliente"
            )

            self.client_phone[1].setText("-")
            self.client_email[1].setText("-")
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró el bloque de cliente inexistente."
    )

text = text.replace(old, new, 1)


# ==============================================================
# 8. HERO: SEPARAR EL ID DEL EQUIPO
# ==============================================================

old = '''        if device:
            code = format_device_code(
                device.client_device_number
            )

            brand = (device.brand or "").strip()
            model = (device.model or "").strip()

            device_name = " ".join(
                part
                for part in [brand, model]
                if part
            )

            if device_name:
                self.device_label.setText(
                    f"{code} · {device_name}"
                )
            else:
                self.device_label.setText(
                    f"{code} · Equipo sin identificar"
                )
        else:
            self.device_label.setText(
                "Equipo sin identificar"
            )
'''

new = '''        if device:
            code = format_device_code(
                device.client_device_number
            )

            brand = (device.brand or "").strip()
            model = (device.model or "").strip()

            device_name = " ".join(
                part
                for part in [brand, model]
                if part
            )

            self.device_id_label.setText(
                code
            )

            if device_name:
                self.device_label.setText(
                    device_name
                )
            else:
                self.device_label.setText(
                    "Equipo sin identificar"
                )
        else:
            self.device_id_label.setText("-")

            self.device_label.setText(
                "Equipo sin identificar"
            )
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró el bloque de carga del HERO."
    )

text = text.replace(old, new, 1)


# ==============================================================
# 9. SERVICIO: TOMAR SOLO EL NOMBRE ANTES DE ":"
# ==============================================================

old = '''        # Si no existe una etiqueta explícita, tomamos
        # la primera línea como nombre del servicio.
        first_line = text.splitlines()[0].strip()

        if first_line:
            return first_line

        return "Sin servicio especificado"
'''

new = '''        # Si no existe una etiqueta explícita, tomamos
        # la primera línea como nombre del servicio.
        first_line = text.splitlines()[0].strip()

        if ":" in first_line:
            service_name = first_line.split(":", 1)[0].strip()

            if service_name:
                return service_name

        if first_line:
            return first_line

        return "Sin servicio especificado"
'''

if old not in text:
    raise SystemExit(
        "ERROR: No se encontró la lógica de extract_service_name."
    )

text = text.replace(old, new, 1)


# ==============================================================
# GUARDAR
# ==============================================================

FILE.write_text(text, encoding="utf-8")

print("B3.4 aplicado correctamente.")
print("Archivo modificado:", FILE)