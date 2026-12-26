import pytest
from chainflux.inventory.engine import (
    inventory_position,
    replenishment_quantity,
    risk_classification,
    safety_stock,
)


def test_inventory_position_does_not_double_count() -> None:
    assert inventory_position(100, 20, 30, 10) == 100


def test_negative_inventory_is_rejected() -> None:
    with pytest.raises(ValueError):
        inventory_position(-1, 0, 0)


def test_safety_stock_is_available_with_history() -> None:
    result = safety_stock([10, 12, 11, 13], lead_time_days=7)
    assert result["available"] is True
    assert result["value"] is not None


def test_replenishment_respects_moq_and_multiple() -> None:
    assert replenishment_quantity(20, 60, minimum_order_quantity=10, order_multiple=5) == 40


def test_risk_rules_are_deterministic() -> None:
    assert risk_classification(2, 10, 20) == "critical"
    assert risk_classification(60, 500, 100) == "healthy"
