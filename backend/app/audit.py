"""Durable audit events for administrative and automated changes."""

from .models import AuditEvent


def record_audit(
    db,
    *,
    actor: str,
    action: str,
    resource_type: str,
    resource_id: str | int | None = None,
    details: dict | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor=actor,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        details=details or {},
    )
    db.add(event)
    return event
