"""In-memory mock for DMF import/export submit + execution status polling."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any


TERMINAL_FAIL = {"Failed", "Canceled", "PartiallySucceeded"}
BATCH_TERMINAL_OK = {"Ended"}
BATCH_TERMINAL_FAIL = {"Error", "Canceled"}


@dataclass
class MockExecution:
    execution_id: str
    scenario: str
    operation: str
    status: str = "Executing"
    created_at: float = field(default_factory=time.time)


@dataclass
class MockBatchJob:
    batch_job_id: str
    scenario: str
    status: str = "Waiting"


class MockBackend:
    def __init__(self) -> None:
        self._executions: dict[str, MockExecution] = {}
        self._batch: dict[str, MockBatchJob] = {}

    def start(self, *, operation: str, scenario: str) -> dict[str, Any]:
        execution_id = f"dmf-{uuid.uuid4().hex[:12]}"
        exe = MockExecution(execution_id=execution_id, scenario=scenario, operation=operation)
        if scenario.endswith("-fail"):
            exe.status = "Failed"
        else:
            exe.status = "Succeeded"
        self._executions[execution_id] = exe
        return {"executionId": execution_id, "value": execution_id}

    def status(self, execution_id: str) -> dict[str, Any]:
        exe = self._executions.get(execution_id)
        if not exe:
            return {"value": "Unknown", "executionId": execution_id}
        return {"value": exe.status, "executionId": execution_id}

    def poll_terminal(self, execution_id: str, *, attempts: int, interval: float) -> dict[str, Any]:
        for _ in range(attempts):
            payload = self.status(execution_id)
            st = payload["value"]
            if st not in ("Executing", "NotRun", "Unknown"):
                return {"executionId": execution_id, "status": st}
            time.sleep(interval)
        return {"executionId": execution_id, "status": "Unknown"}

    def queue_batch(self, *, batch_job_id: str, scenario: str) -> dict[str, Any]:
        job = MockBatchJob(batch_job_id=batch_job_id, scenario=scenario)
        if scenario.endswith("-fail"):
            job.status = "Error"
        else:
            job.status = "Ended"
        self._batch[batch_job_id] = job
        return {"IsSuccess": True, "Batch JobId": batch_job_id, "reponseMessage": "mock queued"}

    def batch_status(self, batch_job_id: str) -> dict[str, Any]:
        job = self._batch.get(batch_job_id)
        if not job:
            return {"Status": "Error", "BatchJobId": batch_job_id}
        return {"Status": job.status, "BatchJobId": batch_job_id}