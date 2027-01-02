from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class TelemetryEvent(BaseModel):
    """One bounded host-metrics sample sent by a TRACEFORGE agent."""

    model_config = ConfigDict(extra="forbid")

    type: Literal["host_metrics"]
    schema_version: Literal[1] = 1
    agent_id: str = Field(min_length=1, max_length=128)
    hostname: str = Field(min_length=1, max_length=255)
    timestamp: datetime
    sequence: int = Field(ge=0)
    cpu_percent: float = Field(ge=0, le=100, allow_inf_nan=False)
    memory_percent: float = Field(ge=0, le=100, allow_inf_nan=False)
    memory_used_mb: float = Field(ge=0, allow_inf_nan=False)
    memory_total_mb: float = Field(gt=0, allow_inf_nan=False)
    process_count: int = Field(ge=0)
    network_bytes_sent: int = Field(ge=0)
    network_bytes_received: int = Field(ge=0)
