"""Durable local event ledger; delivery integrations are intentionally separate."""

from .models import OutboxEvent


def enqueue_event(
    db,
    *,
    event_type: str,
    aggregate_type: str,
    aggregate_id: str | int | None = None,
    payload: dict | None = None,
) -> OutboxEvent:
    event = OutboxEvent(
        event_type=event_type,
        aggregate_type=aggregate_type,
        aggregate_id=str(aggregate_id) if aggregate_id is not None else None,
        payload=payload or {},
        status="pending",
        attempts=0,
    )
    db.add(event)
    return event
