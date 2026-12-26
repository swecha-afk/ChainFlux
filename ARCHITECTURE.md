# ChainFlux Architecture

## Modules

- `chainflux/api`: FastAPI application, routes, schemas, exception handling.
- `chainflux/core`: environment configuration and logging.
- `chainflux/db`: SQLAlchemy engine, session lifecycle, and relational models.
- `chainflux/data`: reproducible NovaMart synthetic data generation.
- `chainflux/forecasting`: demand models, chronological evaluation, and metrics.
- `chainflux/inventory`: inventory positions, safety stock, reorder policy, risk, and scenarios.

## Database relationships

```mermaid
erDiagram
  PRODUCT ||--o{ CUSTOMER_ORDER : has
  WAREHOUSE ||--o{ CUSTOMER_ORDER : receives
  PRODUCT ||--o{ INVENTORY_RECORD : stocked_as
  WAREHOUSE ||--o{ INVENTORY_RECORD : holds
  SUPPLIER ||--o{ PURCHASE_ORDER : fulfills
  PRODUCT ||--o{ PURCHASE_ORDER : procures
  WAREHOUSE ||--o{ PURCHASE_ORDER : receives
  PURCHASE_ORDER ||--o{ SHIPMENT : ships
  SUPPLIER ||--o{ SUPPLIER_PERFORMANCE : measured_by
  FORECAST_RUN ||--o{ FORECAST_RESULT : produces
  PRODUCT ||--o{ INVENTORY_RECOMMENDATION : has
  WAREHOUSE ||--o{ INVENTORY_RECOMMENDATION : receives
```

Database connections are session-managed and migrations are controlled through Alembic. Test applications use isolated SQLite databases and `create_all`.
