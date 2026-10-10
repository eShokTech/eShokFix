from datetime import datetime, timedelta

import pytest

from app.database.database import get_connection
from app.models.financial_operation import FinancialOperation
from app.models.promotion import Promotion
from app.services import financial_service, promotion_service


@pytest.fixture(autouse=True)
def clean_promotion_data():
    connection = get_connection()
    try:
        connection.execute("DELETE FROM promotion_applications")
        connection.execute("DELETE FROM promotions")
        connection.commit()
    finally:
        connection.close()
    yield


def test_promotion_requires_registered_client():
    connection = get_connection()
    try:
        cursor = connection.execute(
            "INSERT INTO clients (name, is_active) VALUES (?, 1)",
            ("Cliente activo",),
        )
        client_id = cursor.lastrowid
        connection.commit()
    finally:
        connection.close()

    promotion_id = promotion_service.create_promotion(
        Promotion(name="5 visitas", benefit_type="PERCENTAGE", benefit_value=5,
                  min_completed_operations=1)
    )
    assert promotion_id

    # Las promociones directas no aplican requisitos de Fidelidad.
    # Sí requieren que el cliente esté registrado y activo.
    assert promotion_service.get_eligible_promotions(-1) == []
    eligible = promotion_service.get_eligible_promotions(client_id)
    assert [item.id for item in eligible] == [promotion_id]


def test_client_behavior_uses_closed_financial_operations():
    connection = get_connection()
    try:
        client_id = connection.execute(
            "INSERT INTO clients (name, is_active) VALUES (?, 1)",
            ("Cliente",),
        ).lastrowid
        connection.commit()

        financial_service.create_operation(
            FinancialOperation(
                operation_type="VENTA",
                client_id=client_id,
                subtotal=100,
                total=100,
                final_payment=100,
                total_paid=100,
            ),
            connection,
        )
        operation = financial_service.create_operation(
            FinancialOperation(
                operation_type="VENTA",
                client_id=client_id,
                subtotal=250,
                total=250,
                final_payment=250,
                total_paid=250,
            ),
            connection,
        )
        financial_service.close_operation(operation.id, connection=connection)
        connection.commit()
    finally:
        connection.close()

    behavior = promotion_service.get_client_behavior(client_id)
    assert behavior.completed_operations == 1
    assert behavior.total_spend == 250
    assert behavior.normal_sales == 1
    assert behavior.repair_operations == 0


def test_eligible_promotion_and_historical_snapshot():
    client_id = None
    connection = get_connection()
    try:
        client_id = connection.execute(
            "INSERT INTO clients (name, is_active) VALUES (?, 1)",
            ("Cliente fiel",),
        ).lastrowid
        connection.commit()
    finally:
        connection.close()

    promotion_id = promotion_service.create_promotion(
        Promotion(
            name="Cliente fiel 10%",
            description="Beneficio por relación con el taller",
            benefit_type="PERCENTAGE",
            benefit_value=10,
            min_purchase_amount=100,
            min_completed_operations=2,
            max_uses_per_client=1,
        )
    )
    promotion = promotion_service.get_promotion(promotion_id)

    connection = get_connection()
    try:
        for total in (150, 200):
            operation = financial_service.create_operation(
                FinancialOperation(
                    operation_type="VENTA",
                    client_id=client_id,
                    subtotal=total,
                    total=total,
                    final_payment=total,
                    total_paid=total,
                ),
                connection,
            )
            financial_service.close_operation(operation.id, connection=connection)

        eligible = promotion_service.get_eligible_promotions(
            client_id,
            purchase_amount=300,
            connection=connection,
        )
        assert [item.id for item in eligible] == [promotion_id]

        discount = promotion_service.calculate_discount(promotion, 300)
        assert discount == 30

        operation = financial_service.create_operation(
            FinancialOperation(
                operation_type="VENTA",
                client_id=client_id,
                subtotal=300,
                discount=discount,
                total=270,
                final_payment=270,
                total_paid=270,
            ),
            connection,
        )
        financial_service.close_operation(operation.id, connection=connection)

        promotion_service.record_promotion_application(
            promotion_id,
            client_id,
            operation.id,
            discount,
            connection=connection,
        )
        connection.commit()

        row = connection.execute(
            """
            SELECT promotion_name, benefit_type, benefit_value, discount_amount
            FROM promotion_applications
            WHERE financial_operation_id = ?
            """,
            (operation.id,),
        ).fetchone()
        assert row == ("Cliente fiel 10%", "PERCENTAGE", 10, 30)

        updated = promotion
        updated.name = "Otro nombre"
        updated.benefit_value = 25
        assert promotion_service.update_promotion(updated, connection=connection)

        historical = connection.execute(
            """
            SELECT promotion_name, benefit_value, discount_amount
            FROM promotion_applications
            WHERE financial_operation_id = ?
            """,
            (operation.id,),
        ).fetchone()
        assert historical == ("Cliente fiel 10%", 10, 30)
    finally:
        connection.close()


def test_promotion_dates_are_respected():
    today = datetime.now().date()
    client_id = None
    connection = get_connection()
    try:
        client_id = connection.execute(
            "INSERT INTO clients (name, is_active) VALUES (?, 1)",
            ("Cliente",),
        ).lastrowid
        connection.commit()
    finally:
        connection.close()

    promotion_service.create_promotion(
        Promotion(
            name="Temporal",
            benefit_type="FIXED",
            benefit_value=50,
            valid_from=(today + timedelta(days=1)).isoformat(),
        )
    )

    assert promotion_service.get_eligible_promotions(client_id) == []
