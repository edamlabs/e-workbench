"""models/infra: what the cross-cutting infra and its readers share."""

from enum import StrEnum, auto


class EnvSettings(StrEnum):
    """Log rendering: flat text for a terminal, JSON for CI and machines."""

    DEV = auto()
    PROD = auto()
