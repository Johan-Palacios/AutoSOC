"""Strict F01 event envelope subset for authorized synthetic alert ingestion."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class EventSource(ContractModel):
    id: UUID
    kind: str = Field(min_length=1, max_length=80, pattern=r"^[a-z][a-z0-9._-]*$")
    external_id: str = Field(min_length=1, max_length=256)

    @field_validator("external_id")
    @classmethod
    def external_id_is_printable(cls, value: str) -> str:
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("invalid external identifier")
        return value


class AlertPayload(ContractModel):
    alert_id: UUID
    source_rule_id: str = Field(min_length=1, max_length=128)
    source_level: int = Field(ge=0, le=1000)
    normalized_severity: Literal["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
    title: str = Field(min_length=1, max_length=256)
    references: list[UUID] = Field(max_length=100)
    asset_id: UUID | None = None


class EventEnvelope(ContractModel):
    event_id: UUID
    type: Literal["alert.created"]
    schema_version: Literal["1.0"]
    occurred_at: datetime
    received_at: datetime
    organization_id: UUID
    source: EventSource
    correlation_id: UUID
    causation_id: UUID | None = None
    priority: Literal["P0", "P1", "P2", "P3"]
    payload: AlertPayload
    evidence_refs: list[UUID] = Field(max_length=100)

    @field_validator("occurred_at", "received_at")
    @classmethod
    def timestamps_have_offsets(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value
