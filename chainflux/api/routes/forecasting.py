from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from chainflux.api.deps import DbSession
from chainflux.db.models import (
    CustomerOrder,
    ForecastResult,
    ForecastRun,
    InventoryRecord,
)
from chainflux.forecasting.engine import evaluate_candidates

router = APIRouter(prefix="/api/v1/forecasting", tags=["forecasting"])


@router.get("/overview")
def overview(db: DbSession) -> dict:
    products = int(
        db.scalar(
            select(func.count()).select_from(ForecastResult).distinct(ForecastResult.product_id)
        )
        or 0
    )
    latest = db.scalars(
        select(ForecastRun).order_by(ForecastRun.started_at.desc()).limit(1)
    ).first()
    return {
        "forecast_coverage": products,
        "latest_run_status": latest.status if latest else "none",
        "latest_horizon_days": latest.horizon_days if latest else None,
    }


@router.post("/run")
def run_forecast(
    db: DbSession,
    horizon: int = Query(30, ge=7, le=90),
    product_id: Optional[str] = None,
    warehouse_id: Optional[str] = None,
) -> dict:
    today = date.today()
    training_start = today - timedelta(days=365)
    run = ForecastRun(
        horizon_days=horizon,
        status="running",
        model_selection="evaluating-candidates",
        training_start=training_start,
        training_end=today - timedelta(days=horizon),
        evaluation_start=today - timedelta(days=horizon),
        evaluation_end=today,
    )
    db.add(run)
    db.flush()

    inventory_query = select(InventoryRecord)
    if product_id:
        inventory_query = inventory_query.where(InventoryRecord.product_id == product_id)
    if warehouse_id:
        inventory_query = inventory_query.where(InventoryRecord.warehouse_id == warehouse_id)
    inventory_rows = db.scalars(inventory_query.limit(500)).all()
    try:
        for inventory in inventory_rows:
            rows = db.execute(
                select(CustomerOrder.order_date, func.sum(CustomerOrder.fulfilled_quantity))
                .where(
                    CustomerOrder.product_id == inventory.product_id,
                    CustomerOrder.warehouse_id == inventory.warehouse_id,
                    CustomerOrder.order_date >= training_start,
                )
                .group_by(CustomerOrder.order_date)
                .order_by(CustomerOrder.order_date)
            ).all()
            values = [float(quantity or 0) for _, quantity in rows]
            if not values:
                continue
            selected, metrics, predictions = evaluate_candidates(values, horizon)
            run.model_selection = selected
            for i, prediction in enumerate(predictions):
                db.add(
                    ForecastResult(
                        run_id=run.id,
                        product_id=inventory.product_id,
                        warehouse_id=inventory.warehouse_id,
                        forecast_date=today + timedelta(days=i + 1),
                        predicted_demand=prediction,
                        model_name=selected,
                        model_version="1.0",
                        uncertainty_status="unavailable",
                    )
                )
        run.status = "completed"
        run.completed_at = __import__("datetime").datetime.utcnow()
        db.commit()
        return {
            "run_id": run.id,
            "status": run.status,
            "horizon_days": horizon,
            "selected_model": run.model_selection,
        }
    except Exception as exc:
        db.rollback()
        run.status = "failed"
        run.error = str(exc)
        db.add(run)
        db.commit()
        return {"run_id": run.id, "status": run.status, "error": run.error}


@router.get("/runs")
def runs(
    db: DbSession, page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100)
) -> dict:
    query = select(ForecastRun).order_by(ForecastRun.started_at.desc())
    total = len(db.scalars(query).all())
    rows = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "items": [
            {
                "id": r.id,
                "horizon_days": r.horizon_days,
                "status": r.status,
                "model_selection": r.model_selection,
                "started_at": r.started_at.isoformat(),
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
                "error": r.error,
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/results")
def results(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    product_id: Optional[str] = None,
    warehouse_id: Optional[str] = None,
) -> dict:
    query = select(ForecastResult)
    if product_id:
        query = query.where(ForecastResult.product_id == product_id)
    if warehouse_id:
        query = query.where(ForecastResult.warehouse_id == warehouse_id)
    total = len(db.scalars(query).all())
    rows = db.scalars(
        query.order_by(ForecastResult.forecast_date).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "items": [
            {
                "id": r.id,
                "run_id": r.run_id,
                "product_id": r.product_id,
                "warehouse_id": r.warehouse_id,
                "forecast_date": r.forecast_date.isoformat(),
                "predicted_demand": float(r.predicted_demand),
                "model_name": r.model_name,
                "model_version": r.model_version,
                "uncertainty_status": r.uncertainty_status,
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
