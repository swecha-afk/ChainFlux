# ChainFlux

ChainFlux is a deterministic supply-chain intelligence platform for the fictional NovaMart enterprise.

## Prerequisites

- Python 3.13 (project declaration)
- Node.js and npm
- PostgreSQL for production
- SQLite is supported for local development and tests

## Backend setup

```bash
python3 -m pip install -e ".[dev]"
cp .env.example .env
export DATABASE_URL=sqlite:///./chainflux.db
alembic upgrade head
python3 -m chainflux.data.generator --orders 10000 --purchase-orders 2000
chainflux-api
```

PostgreSQL:

```bash
export DATABASE_URL='postgresql+psycopg://user:password@127.0.0.1:5432/chainflux'
alembic upgrade head
```

## Frontend

```bash
cd apps/web
npm install
npm run dev
```

Set `VITE_API_BASE_URL` to the backend URL when needed.

## Verification

```bash
python3 -m pytest tests/backend -q
python3 -m ruff check chainflux tests
cd apps/web && npm run build
```

## Implemented status

Phase 1 navigation and health remain intact. Phase 2 provides SQLAlchemy models, SQLite/PostgreSQL configuration, Alembic, reproducible NovaMart generation, and database-backed APIs. Phase 3 provides chronological naive/seasonal/moving-average/exponential/trend/Croston candidates and persisted forecast runs/results. Phase 4 provides deterministic inventory positions, safety stock, reorder points, replenishment recommendations, scenario simulations, and recommendation approval/rejection.
