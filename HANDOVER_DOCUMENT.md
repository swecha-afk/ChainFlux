# ChainFlux Project Handoff Document

**Document purpose:** This document explains the current state of the ChainFlux repository for the next developer or team. It covers the product vision, implemented functionality, architecture, verification status, operational instructions, known limitations, and the recommended sequence for future work.

**Current status:** The repository contains a working Phase 1 foundation plus core implementations for data foundation, demand forecasting, and inventory intelligence. Some original acceptance-target features remain incomplete, especially full-scale validation, PostgreSQL runtime verification, supplier/procurement/risk workflows, and AI agent functionality.

## 1. Product Overview

ChainFlux is an enterprise supply-chain intelligence platform for a fictional Indian electronics retailer named NovaMart.

The proposed product will help a supply-chain team:

- Predict future product demand.
- Understand inventory positions across warehouses.
- Detect stockout and overstock risk.
- Generate traceable replenishment recommendations.
- Evaluate supplier delivery and quality performance.
- Optimise procurement within inventory and supplier constraints.
- Simulate disruptions across the supply network.
- Use future AI agents to organise deterministic evidence and present recommendations.

The platform is not a purchasing automation system. In the implemented inventory workflow, approval is only a status update on a recommendation. It does not create or submit purchase orders and does not execute external business actions.

## 2. Product Principles

The implementation follows these rules:

- Never present fabricated or random metrics as business outcomes.
- Distinguish observed records, synthetic records, calculated values, and model predictions.
- Keep calculations reproducible.
- Prevent future information from leaking into forecasting evaluation.
- Store forecast and inventory assumptions so results are traceable.
- Clearly mark unavailable uncertainty or insufficient history.
- Never silently invent a supplier or procurement source.
- Keep API responses typed and database-backed.
- Preserve existing navigation and the established dark enterprise UI style.

## 3. Implementation Status Summary

| Area | Status | Summary |
|---|---|---|
| Phase 1 foundation | Complete | React/Vite shell, FastAPI health API, navigation, settings, tests |
| Phase 2 data foundation | Core implementation complete | SQLAlchemy models, SQLite/PostgreSQL configuration, Alembic, NovaMart generator, database APIs |
| Phase 3 forecasting | Core implementation complete | Six model functions, chronological holdout, metrics, persisted runs/results |
| Phase 4 inventory intelligence | Core implementation complete | Position, safety stock, reorder point, replenishment, scenarios, recommendations |
| Supplier intelligence | Not implemented | No supplier risk or delivery scoring API beyond source records |
| Procurement optimisation | Not implemented | No constrained mathematical optimisation |
| Risk & simulation lab | Not implemented | No network simulation or disruption propagation |
| AI decision workspace | Not implemented | No LangGraph or Gemini agent workflow |

## 4. Work Completed

### 4.1 Phase 1

The original foundation remains available:

- React 19, TypeScript, Vite, and Tailwind CSS frontend.
- FastAPI backend.
- Pydantic settings and environment configuration.
- Hash-based section navigation.
- Phase 1 health endpoint.
- Consistent JSON error contract.
- Responsive midnight-navy interface.
- Existing sidebar, top bar, and section view conventions.

The frontend sections are:

- Command Center
- Demand Intelligence
- Inventory Intelligence
- Supplier Intelligence
- Procurement Studio
- Risk & Simulation Lab
- AI Decision Workspace

### 4.2 Database Foundation

The backend now supports SQLAlchemy through a configurable database URL.

- SQLite is the lightweight default.
- PostgreSQL is supported using `postgresql+psycopg` URLs.
- The SQLAlchemy engine is created from environment settings.
- Sessions use a session factory and explicit cleanup/rollback behavior.
- PostgreSQL gets pool configuration; SQLite gets the required thread configuration.
- Alembic is present and includes an initial migration.
- Test applications can create an isolated test schema.

Primary database modules:

- `chainflux/db/models.py`
- `chainflux/db/session.py`
- `chainflux/db/__init__.py`
- `alembic/env.py`
- `alembic/versions/20261226_001_initial_schema.py`

### 4.3 NovaMart Relational Data Model

The repository includes SQLAlchemy models for:

- Products
- Suppliers
- Warehouses
- Customer orders
- Purchase orders
- Inventory records
- Shipments
- Supplier performance observations
- Forecast runs
- Forecast results
- Inventory recommendations

Database integrity includes:

- Primary keys
- Foreign keys
- Unique SKU and supplier codes
- Unique warehouse codes
- Unique order and purchase-order references
- Unique product/warehouse inventory pairs
- Non-negative quantity constraints
- Supplier on-time and defective-quantity constraints
- Forecast demand constraints

The synthetic generator is implemented in `chainflux/data/generator.py`.

It supports:

- Configurable random seed.
- Configurable order volume.
- Configurable purchase-order volume.
- Configurable data-volume parameters.
- Consistent generated warehouse, supplier, product, inventory, shipment, and performance records.
- Batch insertion for the main generated collections.
- Reproducible default seed `42`.
- PostgreSQL or SQLite engine selection.

### 4.4 Database APIs

The FastAPI application now exposes:

- `GET /health`
- `GET /api/v1/data/summary`
- `GET /api/v1/products`
- `GET /api/v1/suppliers`
- `GET /api/v1/warehouses`
- `GET /api/v1/inventory`

Additional forecast and inventory routes are described below.

API responses are JSON contracts with pagination fields where supported. Query limits are available for database-heavy collection endpoints.

### 4.5 Demand Forecasting

The forecasting module is in `chainflux/forecasting/engine.py`.

Implemented model methods:

- Naive forecast
- Seasonal naive forecast
- Configurable moving average
- Exponential smoothing
- Linear trend forecast
- Croston-style intermittent-demand forecast
- Insufficient-history fallback to naive forecasting

Model evaluation uses chronological holdout data rather than random splitting.

For a candidate evaluation:

1. The latest horizon is separated from earlier observations.
2. Earlier observations form training input.
3. The holdout observations form the evaluation target.
4. Candidate models produce forecast values.
5. MAE, RMSE, WAPE, sMAPE, and bias are calculated.
6. The model with the lowest MAE is selected.

The implementation stores:

- Forecast run ID
- Horizon
- Status
- Model selection
- Training/evaluation boundaries
- Start/completion timestamps
- Failure information
- Product and warehouse forecast results
- Forecast date
- Predicted demand
- Model name/version
- Uncertainty status

Forecast uncertainty is explicitly marked unavailable because the implemented simple statistical methods do not supply guaranteed confidence intervals.

Forecast API routes:

- `GET /api/v1/forecasting/overview`
- `POST /api/v1/forecasting/run`
- `GET /api/v1/forecasting/runs`
- `GET /api/v1/forecasting/results`

### 4.6 Inventory Intelligence

The inventory engine is in `chainflux/inventory/engine.py`.

Implemented calculations:

- Inventory position
- Safety stock
- Reorder point
- Replenishment quantity
- Risk classification
- Scenario simulation
- ABC/XYZ segmentation

The inventory position formula used in the code is:

```text
Inventory Position =
Available Quantity + In-transit Quantity
- Reserved Quantity - Open Backorders
```

Open backorders currently default to zero because no backorder table or value is present in the core data model. The formula supports a future backorder input.

The safety-stock implementation uses configured Z values for 90%, 95%, 97%, and 99% service levels. It incorporates demand standard deviation and, where provided, lead-time variability.

The reorder-point formula is:

```text
Reorder Point = Expected Lead-time Demand + Safety Stock
```

Replenishment uses an order-up-to policy:

```text
Raw quantity = Target position - current inventory position
Final quantity = max(minimum order quantity, rounded-up multiple)
```

Risk categories are deterministic:

- Critical: days of cover is 3 or fewer.
- High: position is 50% or less of reorder point.
- Moderate: position is at or below reorder point.
- Overstock: days of cover exceeds 90.
- Healthy: no more severe rule applies.

Inventory API routes:

- `GET /api/v1/inventory/overview`
- `GET /api/v1/inventory/positions`
- `POST /api/v1/inventory/replenishment/run`
- `GET /api/v1/inventory/recommendations`
- `POST /api/v1/inventory/recommendations/{recommendation_id}/approve`
- `POST /api/v1/inventory/recommendations/{recommendation_id}/reject`
- `POST /api/v1/inventory/scenarios/run`
- `GET /api/v1/inventory/abc-xyz`

Approval and rejection only update the recommendation record. They do not mutate inventory or create purchase orders.

### 4.7 Frontend Integration

The frontend contains API-backed views for:

- NovaMart data summary
- Demand forecast overview and run
- Forecast result table
- Inventory overview
- Replenishment recommendation generation
- Loading and error states

The frontend does not show synthetic forecast or business metrics while backend data is unavailable.

`apps/web/src/api/client.ts` is the shared API access layer and supports the backend base URL through `VITE_API_BASE_URL`.

## 5. Repository Map

### Backend

```text
chainflux/
  api/
    app.py
    deps.py
    errors.py
    routes/
      data.py
      forecasting.py
      health.py
      inventory.py
  core/
    config.py
    logging.py
  data/
    generator.py
  db/
    models.py
    session.py
  forecasting/
    engine.py
  inventory/
    engine.py
  domain/
    sections.py
    workspace.py
```

### Frontend

```text
apps/web/src/
  App.tsx
  components/
    EngineViews.tsx
    HealthPanel.tsx
    SectionView.tsx
    Sidebar.tsx
    TopBar.tsx
  api/client.ts
  sections.ts
  index.css
```

### Tests

```text
tests/backend/
  test_foundation.py
  test_health.py
  test_forecasting.py
  test_inventory.py
```

## 6. Setup Instructions

### Backend requirements

- The project declares Python `>=3.13,<3.14`.
- The implementation was verified on the available environment where only Python 3.9 was initially accessible.
- PostgreSQL is required for a production PostgreSQL deployment.
- SQLite is used for local and automated verification.

Install dependencies:

```bash
cd /path/to/ChainFlux-main
python3 -m pip install -e ".[dev]"
```

Configure SQLite locally:

```bash
cp .env.example .env
export DATABASE_URL=sqlite:///./chainflux.db
```

Run migration:

```bash
alembic upgrade head
```

Generate test/smaller NovaMart data:

```bash
python3 -m chainflux.data.generator \
  --orders 10000 \
  --purchase-orders 2000
```

Start the backend:

```bash
chainflux-api
```

### PostgreSQL setup

Configure an environment variable rather than committing credentials:

```bash
export DATABASE_URL='postgresql+psycopg://user:password@127.0.0.1:5432/chainflux'
alembic upgrade head
```

PostgreSQL runtime testing remains outstanding in this handoff environment.

### Frontend setup

```bash
cd apps/web
npm install
npm run dev
```

Optional frontend backend URL:

```bash
export VITE_API_BASE_URL=http://127.0.0.1:8000
```

## 7. Verification Results

Actual verification performed in this implementation:

| Check | Result |
|---|---|
| Backend pytest suite | 17 tests passed |
| Ruff lint | Passed |
| Frontend production build | Passed |
| Vite build | Passed |
| SQLite Alembic migration | Passed |
| Seeded API summary | Passed |
| Forecast run smoke test | Passed |
| Inventory replenishment smoke test | Passed |
| PostgreSQL migration/runtime | Not verified |
| Full 100,000-order generation | Not run |
| Frontend test framework | Not present |

The smoke-test SQLite database contained:

- 500 products
- 30 suppliers
- 5 warehouses
- 1,000 customer orders
- 200 purchase orders
- 2,500 inventory records
- 100 shipments
- 100 supplier performance observations

These are reduced smoke-test quantities, not a successful run of the full target-volume dataset.

## 8. Known Limitations

The following items are not complete or not fully verified:

1. PostgreSQL runtime verification is outstanding.
2. Full target-volume generation was not executed.
3. The migration is a functional initial schema migration, but the migration history may need a proper isolated PostgreSQL test and revision review.
4. The data generator may need stronger validation and incremental reseeding guarantees at full scale.
5. CSV ingestion and ingestion-run tracking are not implemented.
6. There are no dedicated product, supplier, warehouse, or order detail endpoints beyond the available collection endpoints.
7. The customer-order and purchase-order APIs are not yet implemented as documented in the original target.
8. The supplier performance API and UI are incomplete.
9. Forecast results do not include an evaluation metrics table or explicit model-comparison persistence.
10. Historical-actual versus forecast chart data is not a complete interactive frontend chart.
11. Forecast runs are synchronous from the API perspective.
12. Inventory runs are synchronous and process a limited record set.
13. Inventory position does not currently receive supplier lead-time history or backorders from a dedicated model.
14. Safety-stock fallback behavior is explicit but may need richer data-quality diagnostics.
15. Inventory value is calculated dynamically using product cost.
16. ABC/XYZ is implemented for a limited product query but can require better pagination and persistence.
17. Replenishment does not fully implement supplier constraints, warehouse capacity, order-multiple values from products/supplier relationships, or infeasibility reporting.
18. No procurement optimisation engine is present.
19. No supplier risk prediction engine is present.
20. No network simulation engine is present.
21. No LangGraph or Gemini integration is present.
22. No frontend test framework is currently configured.
23. No deployment container, CI workflow, or production service configuration is included.
24. The repository is not currently confirmed as a Git repository in the working environment.
25. The codebase declares Python 3.13 while the machine used for verification did not provide that interpreter; compatibility fixes were used for temporary Python 3.9 verification.

## 9. Recommended Future Implementation Sequence

Continue in this order rather than starting with UI or AI features.

### Phase A: Stabilise the Data Foundation

1. Add a real PostgreSQL instance or Docker Compose setup.
2. Verify migrations against PostgreSQL.
3. Improve Alembic revisions if schema evolution is needed.
4. Add database constraints for date relationships and purchase/shipment consistency.
5. Add dedicated repositories instead of direct route queries where appropriate.
6. Add ingestion-run tracking.
7. Add CSV import validation for products, inventory, orders, and purchase orders.
8. Add data-quality endpoints.
9. Add duplicate, missing-value, negative quantity, and referential-integrity reporting.
10. Run the full target dataset and record actual record counts.

### Phase B: Complete Forecasting

1. Persist actual-versus-predicted evaluation rows per candidate.
2. Store model metrics for every forecast run.
3. Add model comparison APIs.
4. Add missing-date and zero-demand series handling.
5. Improve intermittent-demand identification.
6. Add real seasonal modelling or a justified library-backed model.
7. Add promotion and category data if causal features become available.
8. Add rolling-origin evaluation rather than only a final holdout.
9. Add background execution if target-scale run duration requires it.
10. Add frontend charts that clearly distinguish actual and forecast values.

### Phase C: Complete Supplier Intelligence

1. Calculate supplier on-time percentage.
2. Calculate quality defect rate.
3. Calculate average and percentile delay.
4. Create a supplier risk classification model based on observable performance.
5. Add supplier detail endpoints.
6. Display supplier performance history in the frontend.
7. Link supplier performance to purchase orders and shipments.

### Phase D: Complete Inventory Intelligence

1. Add projected stockout-date calculations.
2. Add available, forecast, and simulated inventory visualisation.
3. Add days-of-cover calculations.
4. Add inventory turnover and slow/dead stock indicators.
5. Implement a complete supplier constraint model.
6. Implement warehouse capacity constraints.
7. Add order-multiple and MOQ enforcement consistently.
8. Add infeasibility reasons to replenishment responses.
9. Add end-to-end recommendation lifecycle and expiration.
10. Test approval/rejection transaction behavior.

### Phase E: Procurement Optimisation

1. Define the deterministic optimisation objective.
2. Define procurement constraints.
3. Decide whether to use linear or mixed-integer optimisation.
4. Use forecasts, cost, MOQ, order multiple, capacity, and supplier constraints.
5. Add infeasible and bounded-solution status.
6. Record optimiser version and inputs.
7. Keep purchase execution manual and external to the optimiser.

### Phase F: Risk and Simulation

1. Create a supply-network graph model.
2. Model warehouses, suppliers, products, and transport edges.
3. Add disruption scenarios.
4. Propagate delays and capacity loss deterministically.
5. Return baseline and scenario comparisons.
6. Never present simulated outcomes as observed results.

### Phase G: AI Agent Workflow

1. Introduce LangGraph only after deterministic engines have stable APIs.
2. Pass engine evidence into agent state.
3. Require agent output to cite model and data provenance.
4. Return uncertainty and limitations explicitly.
5. Add action gates.
6. Do not allow agents to execute real procurement automatically.
7. Add tests that prevent unsupported or fabricated recommendations.

## 10. Suggested Handoff Tasks

The next developer should begin with:

1. Configure a PostgreSQL database.
2. Run migrations and generation against PostgreSQL.
3. Add integration tests for the database-backed APIs.
4. Complete missing data-quality endpoints.
5. Improve test coverage for:
   - No forecast leakage
   - Missing forecast history
   - Zero demand
   - Supplier lead-time variability
   - Negative inventory inputs
   - Recommendation infeasibility
   - Scenario isolation
6. Expand the frontend forecast and inventory tables.
7. Establish CI for backend tests, lint, frontend build, and migrations.

## 11. Acceptance Standard for Future Changes

Do not mark a feature complete until:

- Backend logic is independently tested.
- API contracts are typed.
- Database writes are transactional.
- Rejection and failure paths are tested.
- The frontend has loading, empty, error, and success states.
- Documentation is updated.
- No fabricated metrics or AI behavior are introduced.
- Any unavailable PostgreSQL or external-service validation is explicitly reported.

## 12. Core Commands

Backend tests:

```bash
python3 -m pytest tests/backend -q
```

Backend lint:

```bash
python3 -m ruff check chainflux tests
```

Migration:

```bash
alembic upgrade head
```

Migration rollback:

```bash
alembic downgrade -1
```

Generate data:

```bash
python3 -m chainflux.data.generator --orders 10000 --purchase-orders 2000
```

Start backend:

```bash
chainflux-api
```

Start frontend:

```bash
cd apps/web
npm run dev
```

Frontend build:

```bash
cd apps/web
npm run build
```

## 13. Final Handoff Statement

ChainFlux has progressed beyond a static foundation into a working modular monolith containing database-backed data, forecasting logic, and deterministic inventory calculations.

The strongest next step is to make the existing core reliable at PostgreSQL production scale and complete missing ingestion and supplier data workflows before beginning procurement optimisation or agentic functionality.
