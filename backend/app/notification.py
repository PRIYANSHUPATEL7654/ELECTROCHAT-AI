"""Local notification lifecycle preview; deliberately performs no external delivery."""

from datetime import datetime, timezone

from sqlalchemy import select

from .models import OutboxEvent


def preview_pending_events(db, *, limit: int = 50) -> list[OutboxEvent]:
    events = list(
        db.scalars(
            select(OutboxEvent)
            .where(OutboxEvent.status == "pending")
            .order_by(OutboxEvent.created_at.asc())
            .limit(limit)
        ).all()
    )
    now = datetime.now(timezone.utc)
    for event in events:
        event.attempts += 1
        event.status = "previewed"
        event.processed_at = now
    db.commit()
    for event in events:
        db.refresh(event)
    return events
