"""HTTP routes."""

from fastapi import APIRouter

from chainflux.api.routes.data import router as data_router
from chainflux.api.routes.forecasting import router as forecasting_router
from chainflux.api.routes.health import router as health_router
from chainflux.api.routes.inventory import router as inventory_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(data_router)
api_router.include_router(forecasting_router)
api_router.include_router(inventory_router)
