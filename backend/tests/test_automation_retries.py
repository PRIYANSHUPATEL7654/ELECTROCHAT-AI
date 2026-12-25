"""Dependency-free automation retry behavior checks."""

import os
import tempfile
from pathlib import Path


class FakeResult:
    def __init__(self, products):
        self.products = products

    def all(self):
        return self.products


class FakeSession:
    def __init__(self, failures):
        self.failures = failures
        self.rollback_count = 0
        self.saved = None

    def scalars(self, _statement):
        if self.failures:
            self.failures -= 1
            raise RuntimeError("temporary monitor failure")
        return FakeResult([])

    def rollback(self):
        self.rollback_count += 1

    def add(self, job):
        self.saved = job

    def flush(self):
        self.saved.id = 1

    def commit(self):
        return None

    def refresh(self, _job):
        return None


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="electrochat-automation-") as directory:
        os.environ["DATABASE_URL"] = f"sqlite:///{(Path(directory) / 'automation.db').as_posix()}"
        from app import automation

        original_audit = automation.record_audit
        automation.record_audit = lambda *args, **kwargs: None
        try:
            recovered = FakeSession(failures=2)
            recovered_job = automation.execute_low_stock_monitor(
                recovered,
                max_attempts=3,
                retry_backoff_seconds=0,
            )
            assert recovered_job.status == "completed"
            assert recovered_job.attempts == 3
            assert recovered.rollback_count == 2

            exhausted = FakeSession(failures=5)
            exhausted_job = automation.execute_low_stock_monitor(
                exhausted,
                max_attempts=3,
                retry_backoff_seconds=0,
            )
            assert exhausted_job.status == "failed"
            assert exhausted_job.attempts == 3
            assert exhausted.rollback_count == 3
        finally:
            automation.record_audit = original_audit

    print("AUTOMATION_RETRY PASS")


if __name__ == "__main__":
    main()
