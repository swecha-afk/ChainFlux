import uuid
from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.utcnow()


def new_uuid() -> str:
    return str(uuid.uuid4())


class Product(Base):
    __tablename__ = "products"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    sku: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(80), index=True)
    subcategory: Mapped[str] = mapped_column(String(80))
    brand: Mapped[str] = mapped_column(String(80))
    unit_cost: Mapped[float] = mapped_column(Numeric(12, 2))
    selling_price: Mapped[float] = mapped_column(Numeric(12, 2))
    weight: Mapped[float] = mapped_column(Numeric(12, 3), default=0)
    volume: Mapped[float] = mapped_column(Numeric(12, 3), default=0)
    lifecycle_status: Mapped[str] = mapped_column(String(20), default="active")
    minimum_order_quantity: Mapped[int] = mapped_column(Integer, default=1)
    lead_time_days: Mapped[int] = mapped_column(Integer, default=7)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow)

    inventory: Mapped[list["InventoryRecord"]] = relationship(back_populates="product")

    __table_args__ = (
        CheckConstraint("unit_cost >= 0", name="ck_product_cost_nonnegative"),
        CheckConstraint("selling_price >= 0", name="ck_product_price_nonnegative"),
    )


class Supplier(Base):
    __tablename__ = "suppliers"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    name: Mapped[str] = mapped_column(String(200))
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    country: Mapped[str] = mapped_column(String(80), default="India")
    city: Mapped[str] = mapped_column(String(80))
    contact_email: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(80))
    average_lead_time: Mapped[int] = mapped_column(Integer)
    minimum_order_value: Mapped[float] = mapped_column(Numeric(12, 2), default=0)
    payment_terms: Mapped[str] = mapped_column(String(40))
    reliability_score: Mapped[float] = mapped_column(Numeric(5, 4))
    active: Mapped[bool] = mapped_column(default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Warehouse(Base):
    __tablename__ = "warehouses"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    code: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    city: Mapped[str] = mapped_column(String(80))
    state: Mapped[str] = mapped_column(String(80))
    country: Mapped[str] = mapped_column(String(80), default="India")
    storage_capacity: Mapped[float] = mapped_column(Numeric(14, 2))
    warehouse_type: Mapped[str] = mapped_column(String(40))
    operating_status: Mapped[str] = mapped_column(String(20), default="operating")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class CustomerOrder(Base):
    __tablename__ = "customer_orders"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    order_reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), index=True)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), index=True)
    order_date: Mapped[date] = mapped_column(Date, index=True)
    requested_quantity: Mapped[int] = mapped_column(Integer)
    fulfilled_quantity: Mapped[int] = mapped_column(Integer)
    cancelled_quantity: Mapped[int] = mapped_column(Integer, default=0)
    order_status: Mapped[str] = mapped_column(String(20))
    unit_selling_price: Mapped[float] = mapped_column(Numeric(12, 2))
    revenue: Mapped[float] = mapped_column(Numeric(14, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    __table_args__ = (
        CheckConstraint("requested_quantity >= 0", name="ck_order_requested_nonnegative"),
        CheckConstraint("fulfilled_quantity >= 0", name="ck_order_fulfilled_nonnegative"),
        CheckConstraint("cancelled_quantity >= 0", name="ck_order_cancelled_nonnegative"),
    )


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    purchase_order_reference: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), index=True)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), index=True)
    order_date: Mapped[date] = mapped_column(Date)
    expected_delivery_date: Mapped[date] = mapped_column(Date)
    actual_delivery_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    ordered_quantity: Mapped[int] = mapped_column(Integer)
    received_quantity: Mapped[int] = mapped_column(Integer, default=0)
    unit_purchase_cost: Mapped[float] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(20), index=True)

    __table_args__ = (
        CheckConstraint("ordered_quantity >= 0", name="ck_po_ordered_nonnegative"),
        CheckConstraint("received_quantity >= 0", name="ck_po_received_nonnegative"),
    )


class InventoryRecord(Base):
    __tablename__ = "inventory_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), index=True)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), index=True)
    available_quantity: Mapped[int] = mapped_column(Integer)
    reserved_quantity: Mapped[int] = mapped_column(Integer, default=0)
    in_transit_quantity: Mapped[int] = mapped_column(Integer, default=0)
    reorder_point: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    safety_stock: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    last_updated: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    product: Mapped[Product] = relationship(back_populates="inventory")

    __table_args__ = (
        CheckConstraint("available_quantity >= 0", name="ck_inventory_available_nonnegative"),
        CheckConstraint("reserved_quantity >= 0", name="ck_inventory_reserved_nonnegative"),
        CheckConstraint("in_transit_quantity >= 0", name="ck_inventory_transit_nonnegative"),
        Index("ix_inventory_product_warehouse", "product_id", "warehouse_id", unique=True),
    )


class Shipment(Base):
    __tablename__ = "shipments"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    purchase_order_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("purchase_orders.id"), nullable=True
    )
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), index=True)
    origin: Mapped[str] = mapped_column(String(200))
    destination_warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), index=True)
    dispatch_date: Mapped[date] = mapped_column(Date)
    expected_arrival: Mapped[date] = mapped_column(Date)
    actual_arrival: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), index=True)
    delay_duration: Mapped[int] = mapped_column(Integer, default=0)
    transportation_cost: Mapped[float] = mapped_column(Numeric(12, 2), default=0)


class SupplierPerformance(Base):
    __tablename__ = "supplier_performance"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    supplier_id: Mapped[str] = mapped_column(ForeignKey("suppliers.id"), index=True)
    observation_date: Mapped[date] = mapped_column(Date, index=True)
    orders_evaluated: Mapped[int] = mapped_column(Integer)
    orders_delivered_on_time: Mapped[int] = mapped_column(Integer)
    defective_quantity: Mapped[int] = mapped_column(Integer)
    total_received_quantity: Mapped[int] = mapped_column(Integer)
    average_delivery_delay: Mapped[float] = mapped_column(Numeric(8, 2))
    quality_score: Mapped[float] = mapped_column(Numeric(5, 4))

    __table_args__ = (
        CheckConstraint("orders_evaluated >= 0", name="ck_supplier_perf_orders_nonnegative"),
        CheckConstraint(
            "orders_delivered_on_time <= orders_evaluated", name="ck_supplier_perf_on_time"
        ),
        CheckConstraint(
            "defective_quantity <= total_received_quantity", name="ck_supplier_perf_defective"
        ),
    )


class ForecastRun(Base):
    __tablename__ = "forecast_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    horizon_days: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(20), default="pending", index=True)
    model_selection: Mapped[str] = mapped_column(String(100))
    training_start: Mapped[date] = mapped_column(Date)
    training_end: Mapped[date] = mapped_column(Date)
    evaluation_start: Mapped[date] = mapped_column(Date)
    evaluation_end: Mapped[date] = mapped_column(Date)
    started_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    seed: Mapped[int] = mapped_column(Integer, default=42)


class ForecastResult(Base):
    __tablename__ = "forecast_results"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    run_id: Mapped[str] = mapped_column(ForeignKey("forecast_runs.id"), index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), index=True)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), index=True)
    forecast_date: Mapped[date] = mapped_column(Date, index=True)
    predicted_demand: Mapped[float] = mapped_column(Numeric(14, 4))
    model_name: Mapped[str] = mapped_column(String(100))
    model_version: Mapped[str] = mapped_column(String(30))
    uncertainty_status: Mapped[str] = mapped_column(String(40), default="unavailable")
    generated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    __table_args__ = (
        CheckConstraint("predicted_demand >= 0", name="ck_forecast_demand_nonnegative"),
    )


class InventoryRecommendation(Base):
    __tablename__ = "inventory_recommendations"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid)
    product_id: Mapped[str] = mapped_column(ForeignKey("products.id"), index=True)
    warehouse_id: Mapped[str] = mapped_column(ForeignKey("warehouses.id"), index=True)
    suggested_quantity: Mapped[int] = mapped_column(Integer)
    reorder_point: Mapped[int] = mapped_column(Integer)
    safety_stock: Mapped[int] = mapped_column(Integer)
    calculation_version: Mapped[str] = mapped_column(String(30), default="inventory-v1")
    supporting_inputs: Mapped[str] = mapped_column(Text)
    explanation: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="pending_review", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
