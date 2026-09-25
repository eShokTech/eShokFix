import sqlite3
from pathlib import Path

from app.models.warranty_rule import WarrantyRule
from app.services import warranty_rule_service


MIGRATION = Path(__file__).resolve().parents[1] / "migrations" / "015_warranty_rules.sql"


def connection():
    conn = sqlite3.connect(":memory:")
    conn.executescript(MIGRATION.read_text(encoding="utf-8"))
    return conn


def test_default_rules_are_seeded():
    conn = connection()

    try:
        rules = warranty_rule_service.get_warranty_rules(connection=conn)

        assert len(rules) == 5
        assert rules[0].code == "PANTALLA"
        assert any(rule.code == "BATERIA" and rule.warranty_days == 90 for rule in rules)
        assert any(rule.code == "CENTRO_CARGA" and rule.warranty_days == 30 for rule in rules)
        assert any(rule.code == "SOFTWARE" and rule.warranty_days == 7 for rule in rules)
        assert any(rule.code == "DIAGNOSTICO" and not rule.applies_warranty for rule in rules)
    finally:
        conn.close()


def test_rule_resolution_uses_priority():
    conn = connection()

    try:
        rule = warranty_rule_service.resolve_warranty_rule(
            "Cambio de pantalla OLED con centro de carga",
            connection=conn,
        )

        assert rule is not None
        assert rule.code == "PANTALLA"
        assert rule.warranty_days == 90
    finally:
        conn.close()


def test_rule_can_be_customized():
    conn = connection()

    try:
        rule = next(
            rule
            for rule in warranty_rule_service.get_warranty_rules(connection=conn)
            if rule.code == "BATERIA"
        )

        rule.warranty_days = 120
        saved = warranty_rule_service.save_warranty_rule(rule, connection=conn)

        assert saved.warranty_days == 120

        resolved = warranty_rule_service.resolve_warranty_rule(
            "Reemplazo de bateria",
            connection=conn,
        )

        assert resolved is not None
        assert resolved.warranty_days == 120
    finally:
        conn.close()


def test_unmatched_service_uses_fallback():
    conn = connection()

    try:
        rule, days, applies = warranty_rule_service.resolve_warranty_for_service(
            "Limpieza interna",
            fallback_days=15,
            connection=conn,
        )

        assert rule is None
        assert days == 15
        assert applies is True
    finally:
        conn.close()


def test_rule_can_disable_warranty():
    conn = connection()

    try:
        rule = WarrantyRule(
            code="LIMPIEZA",
            name="Limpieza",
            match_terms="limpieza interna",
            warranty_days=0,
            applies_warranty=False,
            active=True,
            priority=5,
        )

        saved = warranty_rule_service.save_warranty_rule(rule, connection=conn)
        resolved = warranty_rule_service.resolve_warranty_for_service(
            "Limpieza interna",
            fallback_days=30,
            connection=conn,
        )

        assert saved.id is not None
        assert resolved[0].code == "LIMPIEZA"
        assert resolved[1] == 0
        assert resolved[2] is False
    finally:
        conn.close()
