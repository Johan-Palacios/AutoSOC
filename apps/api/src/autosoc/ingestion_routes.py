"""Authenticated, versioned F01 alert ingestion endpoint."""

from typing import Annotated
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import BaseModel, ConfigDict

from .domain.events import EventEnvelope
from .persistence.ingestion import ingest_event
from .security.authorization import AuthorizationDenied, decision
from .security.operational import AuthorizedOperation, authorized

router = APIRouter(prefix="/api/v1", tags=["event-ingestion"])


class IngestReceiptResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: UUID
    state: Literal["accepted"]
    request_id: UUID


@router.post(
    "/events",
    status_code=202,
    response_model=IngestReceiptResponse,
    summary="Accept a versioned alert event",
    operation_id="ingestAlertEvent",
)
def ingest(
    event: EventEnvelope,
    request: Request,
    response: Response,
    idempotency_key: Annotated[
        str, Header(alias="Idempotency-Key", min_length=1, max_length=128)
    ],
    operation: Annotated[
        AuthorizedOperation,
        Depends(authorized("alerts:ingest", service_only=True), scope="function"),
    ],
):
    if any(ord(char) < 33 or ord(char) == 127 for char in idempotency_key):
        raise AuthorizationDenied(422, "invalid_idempotency_key")
    retry_after = request.app.state.ingest_limiter.retry_after(operation.actor.id)
    if retry_after is not None:
        error = AuthorizationDenied(429, "ingest_rate_limit")
        error.retry_after = retry_after
        raise error
    result = ingest_event(operation.db, operation.actor, event, idempotency_key)
    decision(
        operation.db,
        operation.actor,
        "alert.duplicate" if result.duplicate else "alert.ingested",
        operation.correlation,
        resource=result.alert_id,
        details={
            "event_id": str(event.event_id),
            "case_id": str(result.case_id),
            "duplicate": result.duplicate,
        },
    )
    if result.duplicate:
        response.headers["Idempotent-Replay"] = "true"
    return {
        "id": str(result.alert_id),
        "state": "accepted",
        "request_id": str(operation.correlation),
    }


def openapi_security(app, schema):
    operation = schema["paths"]["/api/v1/events"]["post"]
    operation["security"] = [{"HTTPBearer": []}]
    operation["x-required-permission"] = "alerts:ingest"
    operation["x-identity-type"] = "registered-service"
    operation["x-organization-scope"] = "service-and-source-registration"
    operation["x-idempotency-key"] = "required"
    operation["x-max-request-bytes"] = app.state.settings.ingest_max_bytes
