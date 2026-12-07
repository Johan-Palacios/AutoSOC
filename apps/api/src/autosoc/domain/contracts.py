"""Versioned ports for the AutoSOC modular core."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Mapping, Protocol, Sequence
from uuid import UUID


class Severity(StrEnum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class Alert:
    id: UUID
    organization_id: UUID
    correlation_id: UUID
    original_severity: Severity
    effective_severity: Severity
    priority: str
    evidence_refs: tuple[UUID, ...]


@dataclass(frozen=True)
class Analysis:
    alert_id: UUID
    suggested_severity: Severity
    evidence_refs: tuple[UUID, ...]
    requires_human_review: bool


def validate_analysis(alert: Alert, analysis: Analysis) -> None:
    if analysis.alert_id != alert.id:
        raise ValueError("analysis alert does not match")
    if not set(analysis.evidence_refs).issubset(alert.evidence_refs):
        raise ValueError("analysis references unavailable evidence")


class ModelGateway(Protocol):
    async def analyze(self, alert: Alert, deadline: datetime) -> Analysis: ...


class EventBus(Protocol):
    async def publish(self, event: Mapping[str, object]) -> UUID: ...


class Connector(Protocol):
    async def health(self) -> bool: ...
    async def read(self, cursor: str | None) -> Sequence[Mapping[str, object]]: ...


class AgentRegistry(Protocol):
    async def get(
        self, agent_id: UUID, organization_id: UUID
    ) -> Mapping[str, object] | None: ...


class PolicyEngine(Protocol):
    def allowed(
        self, principal: UUID, permission: str, organization_id: UUID, resource_id: UUID
    ) -> bool: ...


class IncidentEngine(Protocol):
    async def create(self, alert: Alert) -> UUID: ...


class NotificationProvider(Protocol):
    async def send(self, notification_id: UUID, message: str) -> str: ...


class KnowledgeProvider(Protocol):
    async def search(
        self, organization_id: UUID, query: str
    ) -> Sequence[Mapping[str, object]]: ...
