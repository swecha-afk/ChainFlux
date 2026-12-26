import math
from typing import Optional

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from chainflux.api.deps import DbSession
from chainflux.db.models import (
    CustomerOrder,
    InventoryRecommendation,
    InventoryRecord,
    Product,
)
from chainflux.inventory.engine import (
    abc_xyz,
    inventory_position,
    reorder_point,
    replenishment_quantity,
    risk_classification,
    safety_stock,
)

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


class ScenarioRequest(BaseModel):
    product_id: str
    warehouse_id: str
    demand_variation: float = Field(1.0, ge=0)
    lead_time_days: float = Field(7, ge=0)
    service_level: float = Field(0.95)
    current_stock: Optional[int] = Field(None, ge=0)


@router.get("/overview")
def overview(db: DbSession) -> dict:
    rows = db.scalars(select(InventoryRecord)).all()
    inventory_value = sum(
        r.available_quantity
        * float(db.scalar(select(Product.unit_cost).where(Product.id == r.product_id)) or 0)
        for r in rows
    )
    risks = {"critical": 0, "high": 0, "moderate": 0, "healthy": 0, "overstock": 0}
    for r in rows:
        risk = risk_classification(
            None, r.available_quantity - r.reserved_quantity, r.reorder_point or 0
        )
        risks[risk] += 1
    return {
        "total_inventory_value": inventory_value,
        "total_skus": len({r.product_id for r in rows}),
        "risk_distribution": risks,
    }


@router.get("/positions")
def positions(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    warehouse_id: Optional[str] = None,
) -> dict:
    query = select(InventoryRecord)
    if warehouse_id:
        query = query.where(InventoryRecord.warehouse_id == warehouse_id)
    total = len(db.scalars(query).all())
    rows = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    items = []
    for r in rows:
        position = inventory_position(
            r.available_quantity, r.reserved_quantity, r.in_transit_quantity
        )
        items.append(
            {
                "product_id": r.product_id,
                "warehouse_id": r.warehouse_id,
                "available_quantity": r.available_quantity,
                "reserved_quantity": r.reserved_quantity,
                "in_transit_quantity": r.in_transit_quantity,
                "inventory_position": position,
                "reorder_point": r.reorder_point,
                "safety_stock": r.safety_stock,
            }
        )
    return {"items": items, "total": total, "page": page, "page_size": page_size}


@router.post("/replenishment/run")
def run_replenishment(db: DbSession) -> dict:
    created = 0
    for r in db.scalars(select(InventoryRecord).limit(500)).all():
        demand_rows = (
            db.execute(
                select(CustomerOrder.fulfilled_quantity)
                .where(
                    CustomerOrder.product_id == r.product_id,
                    CustomerOrder.warehouse_id == r.warehouse_id,
                )
                .order_by(CustomerOrder.order_date.desc())
                .limit(90)
            )
            .scalars()
            .all()
        )
        demand = [float(v) for v in demand_rows]
        ss = safety_stock(demand, float(r.reorder_point or 7), service_level=0.95)
        ss_value = ss["value"] if ss["available"] else float(r.safety_stock or 0)
        average_daily = sum(demand) / len(demand) if demand else 0.0
        lead_demand = average_daily * float(r.reorder_point or 7)
        rp = reorder_point(lead_demand, ss_value)
        position = inventory_position(
            r.available_quantity, r.reserved_quantity, r.in_transit_quantity
        )
        target = rp + average_daily * 14
        quantity = replenishment_quantity(position, target, 1, 1)
        risk = risk_classification(None, position, rp)
        if quantity <= 0:
            continue
        product = db.scalar(select(Product).where(Product.id == r.product_id))
        moq = product.minimum_order_quantity if product else 1
        quantity = max(quantity, moq)
        recommendation = InventoryRecommendation(
            product_id=r.product_id,
            warehouse_id=r.warehouse_id,
            suggested_quantity=quantity,
            reorder_point=int(math.ceil(rp)),
            safety_stock=int(math.ceil(ss_value)),
            supporting_inputs=f'{{"position":{position},"average_daily_demand":{average_daily:.4f},"lead_demand":{lead_demand:.4f}}}',
            explanation=f"Deterministic order-up-to policy; risk classification: {risk}.",
        )
        db.add(recommendation)
        created += 1
    db.commit()
    return {"created": created}


@router.get("/recommendations")
def recommendations(
    db: DbSession, page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100)
) -> dict:
    query = select(InventoryRecommendation).order_by(InventoryRecommendation.created_at.desc())
    total = len(db.scalars(query).all())
    rows = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "items": [
            {
                "id": r.id,
                "product_id": r.product_id,
                "warehouse_id": r.warehouse_id,
                "suggested_quantity": r.suggested_quantity,
                "reorder_point": r.reorder_point,
                "safety_stock": r.safety_stock,
                "explanation": r.explanation,
                "status": r.status,
                "created_at": r.created_at.isoformat(),
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/recommendations/{recommendation_id}/approve")
def approve(db: DbSession, recommendation_id: str) -> dict:
    row = db.get(InventoryRecommendation, recommendation_id)
    if not row:
        return {"error": "Recommendation not found"}
    row.status = "approved"
    db.commit()
    return {"id": row.id, "status": row.status}


@router.post("/recommendations/{recommendation_id}/reject")
def reject(db: DbSession, recommendation_id: str) -> dict:
    row = db.get(InventoryRecommendation, recommendation_id)
    if not row:
        return {"error": "Recommendation not found"}
    row.status = "rejected"
    db.commit()
    return {"id": row.id, "status": row.status}


@router.post("/scenarios/run")
def scenario(db: DbSession, request: ScenarioRequest) -> dict:
    r = db.scalar(
        select(InventoryRecord).where(
            InventoryRecord.product_id == request.product_id,
            InventoryRecord.warehouse_id == request.warehouse_id,
        )
    )
    if not r:
        return {"error": "Inventory record not found"}
    demand_rows = (
        db.execute(
            select(CustomerOrder.fulfilled_quantity)
            .where(
                CustomerOrder.product_id == request.product_id,
                CustomerOrder.warehouse_id == request.warehouse_id,
            )
            .limit(90)
        )
        .scalars()
        .all()
    )
    demand = [float(v) * request.demand_variation for v in demand_rows]
    ss = safety_stock(demand, request.lead_time_days, service_level=request.service_level)
    ss_value = ss["value"] if ss["available"] else 0.0
    average = sum(demand) / len(demand) if demand else 0.0
    rp = reorder_point(average * request.lead_time_days, ss_value)
    stock = request.current_stock if request.current_stock is not None else r.available_quantity
    position = inventory_position(stock, r.reserved_quantity, r.in_transit_quantity)
    target = rp + average * 14
    quantity = replenishment_quantity(position, target)
    projected_risk = risk_classification(None, position, rp)
    return {
        "actual_inventory": r.available_quantity,
        "forecast_inventory": position,
        "simulated_inventory": position,
        "safety_stock": ss_value,
        "reorder_point": rp,
        "safety_stock_available": ss["available"],
        "projected_risk": projected_risk,
        "suggested_quantity": quantity,
    }


@router.get("/abc-xyz")
def classification(db: DbSession) -> dict:
    rows = []
    for product in db.scalars(select(Product).limit(500)).all():
        usage = (
            db.execute(
                select(func.sum(CustomerOrder.fulfilled_quantity)).where(
                    CustomerOrder.product_id == product.id
                )
            ).scalar()
            or 0
        )
        annual_value = float(usage) * float(product.unit_cost)
        demand = (
            db.execute(
                select(CustomerOrder.fulfilled_quantity)
                .where(CustomerOrder.product_id == product.id)
                .limit(730)
            )
            .scalars()
            .all()
        )
        mean = sum(demand) / len(demand) if demand else 0.0
        import statistics

        std = statistics.pstdev(demand) if len(demand) > 1 else 0.0
        rows.append(
            {
                "product_id": product.id,
                "annual_usage_value": annual_value,
                "demand_mean": float(mean),
                "demand_std": float(std),
            }
        )
    return {"items": abc_xyz(rows)}
