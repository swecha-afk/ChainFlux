from pydantic import BaseModel


class PaginatedResponse(BaseModel):
    items: list[dict]
    total: int
    page: int
    page_size: int


class DataSummary(BaseModel):
    products: int
    suppliers: int
    warehouses: int
    customer_orders: int
    purchase_orders: int
    inventory_records: int
    shipments: int
    supplier_performance: int
