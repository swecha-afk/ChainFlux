"""Liveness endpoint.

The response reports the API process only. Database and Redis are reported as
not configured because they are not installed or connected.
"""

from fastapi import APIRouter, Request

from chainflux.api.deps import SettingsDep
from chainflux.api.schemas.health import HealthChecks, HealthDependencies, HealthResponse
from chainflux.core.config import Settings

router = APIRouter(tags=["health"])


def build_health(settings: Settings) -> HealthResponse:
    from chainflux.db.session import database_health

    engine = getattr(build_health, "_engine", None)
    database_status = database_health(engine) if engine is not None else "not_configured"
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.api_version,
        environment=settings.environment,
        checks=HealthChecks(api="ok"),
        dependencies=HealthDependencies(database=database_status, redis="not_configured"),
    )


@router.get("/health", response_model=HealthResponse)
def health(request: Request, settings: SettingsDep) -> HealthResponse:
    engine = getattr(request.app.state, "db_engine", None)
    build_health._engine = engine
    return build_health(settings)
