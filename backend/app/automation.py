"""Local automation primitives and an opt-in scheduler."""

import asyncio
import time
from datetime import datetime, timezone

from .database import SessionLocal
from .models import AutomationJob, Product
from .audit import record_audit
from .outbox import enqueue_event
from .config import settings
from sqlalchemy import select


def execute_low_stock_monitor(
    db,
    max_attempts: int | None = None,
    retry_backoff_seconds: float | None = None,
) -> AutomationJob:
    """Create one durable low-stock job run.

    The operation is read-only against products and writes only its own job
    record, so repeated scheduler ticks are safe and auditable.
    """
    max_attempts = max(1, max_attempts or settings.automation_max_attempts)
    retry_backoff_seconds = max(
        0.0,
        settings.automation_retry_backoff_seconds
        if retry_backoff_seconds is None
        else retry_backoff_seconds,
    )
    now = datetime.now(timezone.utc)
    attempts = 0
    last_error = ""
    alerts = []
    completed = False

    while attempts < max_attempts:
        attempts += 1
        try:
            products = list(db.scalars(select(Product).where(Product.stock <= Product.low_stock_threshold)).all())
            alerts = [
                {
                    "product_id": product.id,
                    "product_name": product.name,
                    "stock": product.stock,
                    "threshold": product.low_stock_threshold or 5,
                }
                for product in products
            ]
            completed = True
            break
        except Exception as exc:
            db.rollback()
            last_error = str(exc)[:240]
            if attempts < max_attempts and retry_backoff_seconds:
                time.sleep(retry_backoff_seconds * attempts)

    job = AutomationJob(
        job_type="low_stock_monitor",
        status="completed" if completed else "failed",
        payload={
            "threshold_source": "product.low_stock_threshold",
            "max_attempts": max_attempts,
        },
        result=(
            {"alerts": alerts, "alert_count": len(alerts)}
            if completed
            else {"error": last_error}
        ),
        attempts=attempts,
        completed_at=now,
    )
    db.add(job)
    db.flush()
    record_audit(
        db,
        actor="system",
        action="automation_completed" if job.status == "completed" else "automation_failed",
        resource_type="automation_job",
        resource_id=job.id,
        details={"job_type": job.job_type, "status": job.status},
    )
    enqueue_event(
        db,
        event_type="automation.low_stock.completed" if job.status == "completed" else "automation.low_stock.failed",
        aggregate_type="automation_job",
        aggregate_id=job.id,
        payload={"status": job.status, "attempts": job.attempts},
    )
    db.commit()
    db.refresh(job)
    return job


async def scheduler_loop(stop_event: asyncio.Event, interval_seconds: int) -> None:
    while not stop_event.is_set():
        db = SessionLocal()
        try:
            execute_low_stock_monitor(db)
        finally:
            db.close()
        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_seconds)
        except asyncio.TimeoutError:
            continue
