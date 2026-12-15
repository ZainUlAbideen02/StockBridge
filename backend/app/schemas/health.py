from typing import Literal

from pydantic import BaseModel, Field


class DependencyStatus(BaseModel):
    """Connection status for an external dependency."""

    status: Literal["connected", "unavailable", "not_configured"]
    detail: str | None = Field(
        default=None,
        description="Human-readable diagnostic message when the dependency is not connected.",
    )


class HealthResponse(BaseModel):
    """Response model for GET /health."""

    status: Literal["ok", "degraded"]
    service: str
    version: str
    environment: str
    database: DependencyStatus
