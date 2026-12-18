"""DMF package client — mock by default."""

from __future__ import annotations

from d365dmf_ctm.config import use_mock
from d365dmf_ctm.mock_backend import MockBackend

_MOCK = MockBackend()


class D365DmfClient:
    def start_import(self, *, scenario: str) -> dict:
        if not use_mock():
            raise NotImplementedError("Live F&O client: use Postman or Application Integrator plugin")
        return _MOCK.start(operation="Import", scenario=scenario)

    def start_export(self, *, scenario: str) -> dict:
        if not use_mock():
            raise NotImplementedError("Live F&O client: use Postman or Application Integrator plugin")
        return _MOCK.start(operation="Export", scenario=scenario)

    def get_execution_status(self, execution_id: str) -> dict:
        if not use_mock():
            raise NotImplementedError("Live F&O client: use Postman or Application Integrator plugin")
        return _MOCK.status(execution_id)

    def poll_until_terminal(
        self, execution_id: str, *, poll_interval_sec: float = 0.01, max_attempts: int = 5
    ) -> dict:
        if not use_mock():
            raise NotImplementedError("Live F&O client: use Postman or Application Integrator plugin")
        return _MOCK.poll_terminal(
            execution_id, interval=poll_interval_sec, attempts=max_attempts
        )

    def queue_batch_job(self, *, batch_job_id: str, scenario: str) -> dict:
        if not use_mock():
            raise NotImplementedError("Live F&O client: use Postman or D365BATCH plugin")
        return _MOCK.queue_batch(batch_job_id=batch_job_id, scenario=scenario)

    def get_batch_status(self, batch_job_id: str) -> dict:
        if not use_mock():
            raise NotImplementedError("Live F&O client: use Postman or D365BATCH plugin")
        return _MOCK.batch_status(batch_job_id)