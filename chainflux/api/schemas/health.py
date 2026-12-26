"""HTTP error contracts."""

from typing import Any, Optional

from pydantic import BaseModel, Field


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Optional[list[dict[str, Any]]] = None


class ErrorResponse(BaseModel):
    error: ErrorBody


class HealthChecks(BaseModel):
    api: str = Field(description="Process check. This does not probe external services.")


class HealthDependencies(BaseModel):
    database: str = Field(description="configured database connection status.")
    redis: str = Field(description="not_configured until Redis is introduced.")


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    environment: str
    checks: HealthChecks
    dependencies: HealthDependencies
