import argparse
import random
from datetime import date, timedelta

from sqlalchemy.orm import Session

from chainflux.db.models import (
    Base,
    CustomerOrder,
    InventoryRecord,
    Product,
    PurchaseOrder,
    Shipment,
    Supplier,
    SupplierPerformance,
    Warehouse,
)

CATEGORIES = ("Mobiles", "Laptops", "Accessories", "Appliances", "Networking")
WAREHOUSE_LOCATIONS = (
    ("WH-MUM", "Mumbai Distribution Hub", "Mumbai", "Maharashtra"),
    ("WH-DEL", "Delhi Distribution Hub", "Delhi", "Delhi"),
    ("WH-BLR", "Bengaluru Distribution Hub", "Bengaluru", "Karnataka"),
    ("WH-HYD", "Hyderabad Distribution Hub", "Hyderabad", "Telangana"),
    ("WH-KOL", "Kolkata Distribution Hub", "Kolkata", "West Bengal"),
)


def generate_novamart(
    session: Session,
    *,
    seed: int = 42,
    products_count: int = 500,
    suppliers_count: int = 30,
    warehouses_count: int = 5,
    orders_count: int = 100_000,
    purchase_orders_count: int = 20_000,
    inventory_count: int = 50_000,
    shipments_count: int = 10_000,
    performance_count: int = 5_000,
) -> dict[str, int]:
    rng = random.Random(seed)
    Base.metadata.create_all(bind=session.get_bind())

    for i in range(warehouses_count):
        code, name, city, state = WAREHOUSE_LOCATIONS[i % len(WAREHOUSE_LOCATIONS)]
        session.add(
            Warehouse(
                code=code,
                name=name,
                city=city,
                state=state,
                storage_capacity=50000 + i * 10000,
                warehouse_type="regional",
            )
        )
    session.flush()

    for i in range(suppliers_count):
        lead = 4 + i % 18
        session.add(
            Supplier(
                name=f"NovaMart Supplier {i + 1:02d}",
                code=f"SUP-{i + 1:03d}",
                city=("Mumbai", "Delhi", "Bengaluru", "Chennai")[i % 4],
                contact_email=f"procurement{i + 1:03d}@supplier.invalid",
                category=CATEGORIES[i % len(CATEGORIES)],
                average_lead_time=lead,
                minimum_order_value=25000 + (i % 5) * 10000,
                payment_terms=("Net 30", "Net 45", "Net 60")[i % 3],
                reliability_score=0.75 + (i % 20) * 0.01,
            )
        )
    session.flush()

    products: list[Product] = []
    for i in range(products_count):
        category = CATEGORIES[i % len(CATEGORIES)]
        cost = 500 + (i * 137 % 45000)
        products.append(
            Product(
                sku=f"NM-{i + 1:06d}",
                name=f"{category} Product {i + 1}",
                category=category,
                subcategory=f"{category} Line {i % 8 + 1}",
                brand=("NovaTech", "CircuitOne", "MetroWave")[i % 3],
                unit_cost=cost,
                selling_price=cost * (1.15 + (i % 5) * 0.05),
                weight=0.2 + (i % 20) * 0.1,
                volume=0.001 + (i % 12) * 0.002,
                minimum_order_quantity=1 + i % 10,
                lead_time_days=3 + i % 21,
            )
        )
    session.add_all(products)
    session.flush()
    warehouses = session.query(Warehouse).all()
    suppliers = session.query(Supplier).all()

    start = date.today() - timedelta(days=730)
    order_batch: list[CustomerOrder] = []
    for i in range(orders_count):
        product = products[(i * 37) % len(products)]
        warehouse = warehouses[(i * 13) % len(warehouses)]
        day = i % 730
        order_date = start + timedelta(days=day)
        weekday_factor = 1.25 if order_date.weekday() < 5 else 0.8
        seasonal = 1.15 if order_date.month in (10, 11, 12) else 1.0
        base = 1 + (i * 17 % 8)
        requested = max(1, int(base * weekday_factor * seasonal * rng.uniform(0.65, 1.35)))
        cancelled = 1 if rng.random() < 0.03 else 0
        fulfilled = max(0, requested - cancelled)
        price = float(product.selling_price)
        order_batch.append(
            CustomerOrder(
                order_reference=f"ORD-{i + 1:09d}",
                product_id=product.id,
                warehouse_id=warehouse.id,
                order_date=order_date,
                requested_quantity=requested,
                fulfilled_quantity=fulfilled,
                cancelled_quantity=cancelled,
                order_status="cancelled" if cancelled == requested else "fulfilled",
                unit_selling_price=price,
                revenue=price * fulfilled,
            )
        )
        if len(order_batch) == 5000:
            session.add_all(order_batch)
            session.flush()
            order_batch.clear()
    if order_batch:
        session.add_all(order_batch)

    purchase_batch: list[PurchaseOrder] = []
    for i in range(purchase_orders_count):
        supplier = suppliers[i % len(suppliers)]
        product = products[(i * 29) % len(products)]
        warehouse = warehouses[(i * 7) % len(warehouses)]
        order_date = start + timedelta(days=i % 730)
        lead = int(supplier.average_lead_time) + rng.randint(-2, 4)
        lead = max(1, lead)
        expected = order_date + timedelta(days=lead)
        delay = rng.choice((0, 0, 0, 2, 5, 9))
        actual = expected + timedelta(days=delay)
        received = rng.randint(8, 40) * 10
        purchase_batch.append(
            PurchaseOrder(
                purchase_order_reference=f"PO-{i + 1:09d}",
                supplier_id=supplier.id,
                warehouse_id=warehouse.id,
                product_id=product.id,
                order_date=order_date,
                expected_delivery_date=expected,
                actual_delivery_date=actual if i < purchase_orders_count * 0.8 else None,
                ordered_quantity=received,
                received_quantity=received if i < purchase_orders_count * 0.8 else 0,
                unit_purchase_cost=float(product.unit_cost) * rng.uniform(0.95, 1.08),
                status="received" if i < purchase_orders_count * 0.8 else "open",
            )
        )
        if len(purchase_batch) == 5000:
            session.add_all(purchase_batch)
            session.flush()
            purchase_batch.clear()
    if purchase_batch:
        session.add_all(purchase_batch)

    open_pos = (
        session.query(PurchaseOrder).filter(PurchaseOrder.status == "open").limit(10000).all()
    )
    inventory_batch: list[InventoryRecord] = []
    pairs: set[tuple[str, str]] = set()
    for i in range(inventory_count):
        product = products[i % len(products)]
        warehouse = warehouses[(i // len(products)) % len(warehouses)]
        key = (product.id, warehouse.id)
        if key in pairs:
            continue
        pairs.add(key)
        available = rng.choice(
            (0, rng.randint(0, 40), rng.randint(40, 500), rng.randint(500, 2000))
        )
        reserved = rng.randint(0, min(30, available))
        in_transit = rng.randint(0, 300)
        inventory_batch.append(
            InventoryRecord(
                product_id=product.id,
                warehouse_id=warehouse.id,
                available_quantity=available,
                reserved_quantity=reserved,
                in_transit_quantity=in_transit,
                reorder_point=rng.randint(20, 120),
                safety_stock=rng.randint(10, 80),
            )
        )
    session.add_all(inventory_batch)
    session.flush()

    shipment_batch: list[Shipment] = []
    for i in range(shipments_count):
        supplier = suppliers[i % len(suppliers)]
        warehouse = warehouses[(i * 11) % len(warehouses)]
        po = open_pos[i % len(open_pos)] if open_pos else None
        dispatch = start + timedelta(days=i % 730)
        expected = dispatch + timedelta(days=int(supplier.average_lead_time))
        delay = rng.choice((0, 0, 1, 3, 7))
        shipment_batch.append(
            Shipment(
                purchase_order_id=po.id if po else None,
                supplier_id=supplier.id,
                origin=f"{supplier.city}, India",
                destination_warehouse_id=warehouse.id,
                dispatch_date=dispatch,
                expected_arrival=expected,
                actual_arrival=expected + timedelta(days=delay),
                status="delivered",
                delay_duration=delay,
                transportation_cost=rng.randint(800, 12000),
            )
        )
    session.add_all(shipment_batch)

    performance_batch: list[SupplierPerformance] = []
    for i in range(performance_count):
        supplier = suppliers[i % len(suppliers)]
        evaluated = rng.randint(20, 200)
        on_time = int(evaluated * float(supplier.reliability_score) * rng.uniform(0.9, 1.0))
        on_time = min(evaluated, max(0, on_time))
        received = rng.randint(evaluated * 10, evaluated * 20)
        defective = int(received * rng.uniform(0.001, 0.04))
        performance_batch.append(
            SupplierPerformance(
                supplier_id=supplier.id,
                observation_date=start + timedelta(days=i % 730),
                orders_evaluated=evaluated,
                orders_delivered_on_time=on_time,
                defective_quantity=defective,
                total_received_quantity=received,
                average_delivery_delay=float(rng.choice((0, 1, 2, 4, 7))),
                quality_score=min(1.0, 1 - defective / max(received, 1)),
            )
        )
    session.add_all(performance_batch)
    session.commit()
    return {
        "products": products_count,
        "suppliers": suppliers_count,
        "warehouses": warehouses_count,
        "customer_orders": orders_count,
        "purchase_orders": purchase_orders_count,
        "inventory_records": len(inventory_batch),
        "shipments": shipments_count,
        "supplier_performance": performance_count,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate reproducible NovaMart data")
    parser.add_argument("--database-url")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--orders", type=int, default=100_000)
    parser.add_argument("--purchase-orders", type=int, default=20_000)
    parser.add_argument("--sqlite", default="sqlite:///./chainflux.db")
    args = parser.parse_args()
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    url = args.database_url or args.sqlite
    engine = create_engine(url)
    with sessionmaker(bind=engine)() as session:
        counts = generate_novamart(
            session,
            seed=args.seed,
            orders_count=args.orders,
            purchase_orders_count=args.purchase_orders,
        )
    print(counts)
