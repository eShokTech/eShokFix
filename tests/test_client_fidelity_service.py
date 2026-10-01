from app.database.database import get_connection
from app.models.financial_operation import FinancialOperation
from app.models.promotion import Promotion
from app.services import financial_service, promotion_service
from app.services.client_fidelity_service import get_client_promotion_history


def test_client_promotion_history_preserves_historical_snapshot():
    connection = get_connection()
    try:
        client_id = connection.execute(
            "INSERT INTO clients (name, is_active) VALUES (?, 1)",
            ("Cliente historial",),
        ).lastrowid
        connection.commit()
    finally:
        connection.close()

    promotion_id = promotion_service.create_promotion(
        Promotion(
            name="Primera visita 10%",
            benefit_type="PERCENTAGE",
            benefit_value=10,
        )
    )

    connection = get_connection()
    try:
        operation = financial_service.create_operation(
            FinancialOperation(
                operation_type="VENTA",
                client_id=client_id,
                subtotal=200,
                discount=20,
                total=180,
                final_payment=180,
                total_paid=180,
            ),
            connection,
        )
        financial_service.close_operation(
            operation.id,
            connection=connection,
        )

        promotion_service.record_promotion_application(
            promotion_id,
            client_id,
            operation.id,
            20,
            connection=connection,
        )
        connection.commit()
    finally:
        connection.close()

    history = get_client_promotion_history(client_id)

    assert len(history) == 1
    assert history[0].promotion_id == promotion_id
    assert history[0].financial_operation_id == operation.id
    assert history[0].promotion_name == "Primera visita 10%"
    assert history[0].benefit_type == "PERCENTAGE"
    assert history[0].benefit_value == 10
    assert history[0].discount_amount == 20


def test_client_promotion_history_is_empty_for_client_without_benefits():
    connection = get_connection()
    try:
        client_id = connection.execute(
            "INSERT INTO clients (name, is_active) VALUES (?, 1)",
            ("Cliente sin beneficios",),
        ).lastrowid
        connection.commit()
    finally:
        connection.close()

    assert get_client_promotion_history(client_id) == []
