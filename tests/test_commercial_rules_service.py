import sqlite3

import pytest

from app.services import commercial_rules_service as rules


@pytest.fixture
def commercial_db():
    connection = sqlite3.connect(":memory:")
    connection.execute(
        "CREATE TABLE clients (id INTEGER PRIMARY KEY, is_active INTEGER NOT NULL)"
    )
    connection.execute(
        """CREATE TABLE financial_operations (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            status TEXT,
            total REAL
        )"""
    )
    connection.execute(
        """CREATE TABLE fidelity_applications (
            id INTEGER PRIMARY KEY,
            client_id INTEGER,
            financial_operation_id INTEGER,
            benefit_type TEXT,
            benefit_value REAL,
            discount_amount REAL
        )"""
    )
    connection.execute("INSERT INTO clients (id, is_active) VALUES (1, 1), (2, 0)")
    connection.execute(
        "INSERT INTO financial_operations (client_id, status, total) VALUES "
        "(1, 'CLOSED', 150), (1, 'CLOSED', 250), (1, 'OPEN', 999)"
    )
    connection.commit()
    yield connection
    connection.close()


def _settings(monkeypatch, **overrides):
    values = {
        rules.FIDELITY_ENABLED: "1",
        rules.FIDELITY_BENEFIT_TYPE: rules.BENEFIT_PERCENTAGE,
        rules.FIDELITY_BENEFIT_VALUE: "10",
        rules.FIDELITY_MIN_PURCHASE: "100",
        rules.FIDELITY_MIN_OPERATIONS: "2",
        rules.FIDELITY_MIN_TOTAL_SPEND: "300",
        rules.FIDELITY_MAX_USES_PER_CLIENT: "1",
        rules.FIDELITY_MIN_PURCHASE_ENABLED: "1",
        rules.FIDELITY_MIN_OPERATIONS_ENABLED: "1",
        rules.FIDELITY_MIN_TOTAL_SPEND_ENABLED: "1",
        rules.FIDELITY_MAX_USES_ENABLED: "1",
    }
    values.update(overrides)
    monkeypatch.setattr(
        rules,
        "get_setting",
        lambda key, default=None: values.get(key, default),
    )


def test_fidelity_eligibility_requires_all_enabled_conditions(
    monkeypatch, commercial_db
):
    _settings(monkeypatch)

    assert rules.get_fidelity_eligibility(
        1, purchase_amount=100, connection=commercial_db
    )
    assert not rules.get_fidelity_eligibility(
        1, purchase_amount=99.99, connection=commercial_db
    )
    assert not rules.get_fidelity_eligibility(
        2, purchase_amount=100, connection=commercial_db
    )
    assert not rules.get_fidelity_eligibility(
        999, purchase_amount=100, connection=commercial_db
    )
    assert not rules.get_fidelity_eligibility(
        None, purchase_amount=100, connection=commercial_db
    )


def test_fidelity_max_uses_blocks_after_recorded_application(
    monkeypatch, commercial_db
):
    _settings(monkeypatch)
    commercial_db.execute(
        """INSERT INTO fidelity_applications
           (client_id, financial_operation_id, benefit_type, benefit_value, discount_amount)
           VALUES (1, 1, 'PERCENTAGE', 10, 10)"""
    )
    commercial_db.commit()

    assert not rules.get_fidelity_eligibility(
        1, purchase_amount=200, connection=commercial_db
    )


def test_fidelity_disabled_never_qualifies_or_calculates_benefit(
    monkeypatch, commercial_db
):
    _settings(monkeypatch, **{rules.FIDELITY_ENABLED: "0"})

    assert not rules.get_fidelity_eligibility(
        1, purchase_amount=200, connection=commercial_db
    )
    assert rules.calculate_fidelity_benefit(200) == 0


@pytest.mark.parametrize(
    ("benefit_type", "benefit_value", "subtotal", "expected"),
    [
        (rules.BENEFIT_PERCENTAGE, "10", 250, 25),
        (rules.BENEFIT_PERCENTAGE, "150", 200, 200),
        (rules.BENEFIT_FIXED, "40", 250, 40),
        (rules.BENEFIT_FIXED, "500", 250, 250),
        (rules.BENEFIT_FIXED, "40", 0, 0),
    ],
)
def test_fidelity_benefit_calculation(
    monkeypatch, benefit_type, benefit_value, subtotal, expected
):
    _settings(
        monkeypatch,
        **{
            rules.FIDELITY_BENEFIT_TYPE: benefit_type,
            rules.FIDELITY_BENEFIT_VALUE: benefit_value,
        },
    )

    assert rules.calculate_fidelity_benefit(subtotal) == pytest.approx(expected)
