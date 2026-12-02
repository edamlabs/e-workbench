"""logic/modules/ports: what the runner asks of a module (a fleet entry in, a report out) and of a stage (a report in)."""

from typing import Protocol, runtime_checkable

from e_workbench.models.shared.fleet import Fleet
from e_workbench.models.shared.report import Report


@runtime_checkable
class ModulePort(Protocol):
    """Any module: a fleet entry in, a report out."""

    async def run(self, fleet: Fleet) -> Report:
        """The module's report for one fleet entry."""
        ...


@runtime_checkable
class StagePort(Protocol):
    """Any stage: a fleet entry and the report a module made of it in, the report with its findings carried out."""

    async def run(self, fleet: Fleet, report: Report) -> Report:
        """The report with the stage's decisions carried out."""
        ...
