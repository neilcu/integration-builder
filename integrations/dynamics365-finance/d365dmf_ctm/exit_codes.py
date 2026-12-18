"""Exit codes aligned with Sapiens / Control-M agent wrapper conventions."""

from enum import IntEnum


class CtmExitCode(IntEnum):
    OK = 0
    SOFT_FAIL = 1
    USAGE = 2
    ERROR = 3