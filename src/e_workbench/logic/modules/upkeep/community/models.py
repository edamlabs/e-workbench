"""logic/modules/upkeep/community/models: what a triage decides — the kind of item and the task it earns."""

from dataclasses import dataclass
from enum import StrEnum, auto

from e_workbench.models.providers.http import OperationIssue


class KindCommunity(StrEnum):
    """What a triaged item is: an issue, whose missing body asks for a reproduction, or a pull request."""

    ISSUE = auto()
    PULL = auto()


@dataclass(frozen=True, slots=True)
class TaskCommunity:
    """One triage decision: the item it concerns, the operations it earns, and the row it becomes."""

    kind: KindCommunity
    number: int
    ops: tuple[OperationIssue, ...]
    detail: str
