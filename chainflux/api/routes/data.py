from typing import Optional

from fastapi import APIRouter, Query
from sqlalchemy import func, or_, select

from chainflux.api.deps import DbSession
from chainflux.api.schemas.data import DataSummary
from chainflux.db.models import (
    CustomerOrder,
    InventoryRecord,
    Product,
    PurchaseOrder,
    Shipment,
    Supplier,
    SupplierPerformance,
    Warehouse,
)

router = APIRouter(prefix="/api/v1", tags=["data"])


@router.get("/data/summary", response_model=DataSummary)
def data_summary(db: DbSession) -> DataSummary:
    def count(model: type) -> int:
        return int(db.scalar(select(func.count()).select_from(model)) or 0)

    return DataSummary(
        products=count(Product),
        suppliers=count(Supplier),
        warehouses=count(Warehouse),
        customer_orders=count(CustomerOrder),
        purchase_orders=count(PurchaseOrder),
        inventory_records=count(InventoryRecord),
        shipments=count(Shipment),
        supplier_performance=count(SupplierPerformance),
    )


@router.get("/products")
def products(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    category: Optional[str] = None,
    search: Optional[str] = None,
) -> dict:
    query = select(Product)
    if category:
        query = query.where(Product.category == category)
    if search:
        query = query.where(
            or_(Product.name.ilike(f"%{search}%"), Product.sku.ilike(f"%{search}%"))
        )
    total = len(db.scalars(query).all())
    rows = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "items": [
            {
                "id": r.id,
                "sku": r.sku,
                "name": r.name,
                "category": r.category,
                "unit_cost": float(r.unit_cost),
                "selling_price": float(r.selling_price),
                "lifecycle_status": r.lifecycle_status,
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/suppliers")
def suppliers(
    db: DbSession, page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100)
) -> dict:
    query = select(Supplier)
    total = len(db.scalars(query).all())
    rows = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "items": [
            {
                "id": r.id,
                "name": r.name,
                "code": r.code,
                "city": r.city,
                "average_lead_time": r.average_lead_time,
                "reliability_score": float(r.reliability_score),
                "active": r.active,
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.get("/warehouses")
def warehouses(db: DbSession) -> dict:
    rows = db.scalars(select(Warehouse)).all()
    return {
        "items": [
            {
                "id": r.id,
                "code": r.code,
                "name": r.name,
                "city": r.city,
                "state": r.state,
                "storage_capacity": float(r.storage_capacity),
                "operating_status": r.operating_status,
            }
            for r in rows
        ],
        "total": len(rows),
        "page": 1,
        "page_size": max(len(rows), 1),
    }


@router.get("/inventory")
def inventory(
    db: DbSession,
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    warehouse_id: Optional[str] = None,
    product_id: Optional[str] = None,
) -> dict:
    query = select(InventoryRecord)
    if warehouse_id:
        query = query.where(InventoryRecord.warehouse_id == warehouse_id)
    if product_id:
        query = query.where(InventoryRecord.product_id == product_id)
    total = len(db.scalars(query).all())
    rows = db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "items": [
            {
                "id": r.id,
                "product_id": r.product_id,
                "warehouse_id": r.warehouse_id,
                "available_quantity": r.available_quantity,
                "reserved_quantity": r.reserved_quantity,
                "in_transit_quantity": r.in_transit_quantity,
                "reorder_point": r.reorder_point,
                "safety_stock": r.safety_stock,
            }
            for r in rows
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    }
