"""Environment-driven configuration."""

from __future__ import annotations

import os


def use_mock() -> bool:
    return os.getenv("D365DMF_USE_MOCK", "1").strip().lower() not in ("0", "false", "no")


def environment_url() -> str:
    return os.getenv("D365_ENVIRONMENT_URL", "https://mock.operations.dynamics.com").rstrip("/")