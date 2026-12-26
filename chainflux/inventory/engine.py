import math
import statistics
from typing import Optional

Z_BY_SERVICE_LEVEL = {0.90: 1.28, 0.95: 1.65, 0.97: 1.88, 0.99: 2.33}


def safety_stock(
    demand_history: list[float],
    lead_time_days: float,
    lead_time_history: Optional[list[float]] = None,
    service_level: float = 0.95,
) -> dict:
    if not demand_history or lead_time_days <= 0 or service_level not in Z_BY_SERVICE_LEVEL:
        return {
            "available": False,
            "value": None,
            "reason": "Insufficient history or unsupported service level",
        }
    z = Z_BY_SERVICE_LEVEL[service_level]
    avg_demand = statistics.mean(demand_history)
    demand_std = statistics.pstdev(demand_history) if len(demand_history) > 1 else 0.0
    lead_std = (
        statistics.pstdev(lead_time_history)
        if lead_time_history and len(lead_time_history) > 1
        else 0.0
    )
    value = z * math.sqrt(lead_time_days * demand_std**2 + avg_demand**2 * lead_std**2)
    return {"available": True, "value": max(0.0, value), "reason": None}


def reorder_point(expected_lead_time_demand: float, safety_stock_value: float) -> float:
    return max(0.0, expected_lead_time_demand + safety_stock_value)


def inventory_position(
    available: int, reserved: int, in_transit: int, open_backorders: int = 0
) -> int:
    if min(available, reserved, in_transit, open_backorders) < 0:
        raise ValueError("Inventory quantities cannot be negative")
    position = available + in_transit - reserved - open_backorders
    return max(0, position)


def replenishment_quantity(
    current_position: int,
    target_position: float,
    minimum_order_quantity: int = 1,
    order_multiple: int = 1,
) -> int:
    if (
        current_position < 0
        or target_position < 0
        or minimum_order_quantity < 1
        or order_multiple < 1
    ):
        raise ValueError("Invalid replenishment parameters")
    raw = max(0, math.ceil(target_position) - current_position)
    raw = max(raw, minimum_order_quantity)
    return max(minimum_order_quantity, math.ceil(raw / order_multiple) * order_multiple)


def risk_classification(
    days_of_cover: Optional[float], inventory_position_value: int, reorder_point_value: float
) -> str:
    if days_of_cover is not None and days_of_cover < 0:
        raise ValueError("Days of cover cannot be negative")
    if days_of_cover is not None and days_of_cover <= 3:
        return "critical"
    if inventory_position_value <= reorder_point_value * 0.5:
        return "high"
    if inventory_position_value <= reorder_point_value:
        return "moderate"
    if days_of_cover is not None and days_of_cover > 90:
        return "overstock"
    return "healthy"


def abc_xyz(values: list[dict]) -> list[dict]:
    positive = [row for row in values if row["annual_usage_value"] >= 0]
    positive.sort(key=lambda row: row["annual_usage_value"], reverse=True)
    total = sum(row["annual_usage_value"] for row in positive)
    cumulative = 0.0
    for row in positive:
        cumulative += row["annual_usage_value"]
        share = cumulative / total if total else 0.0
        row["abc"] = "A" if share <= 0.8 else ("B" if share <= 0.95 else "C")
        mean = row.get("demand_mean", 0.0)
        std = row.get("demand_std", 0.0)
        cv = std / mean if mean > 0 else None
        if cv is None:
            row["xyz"] = "Z"
        elif cv < 0.25:
            row["xyz"] = "X"
        elif cv < 0.75:
            row["xyz"] = "Y"
        else:
            row["xyz"] = "Z"
        row["segment"] = f"{row['abc']}{row['xyz']}"
    return positive
