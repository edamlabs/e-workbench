"""logic/dashboard/ports: what a dashboard is — it renders the status issue and plans the tracker's operations."""

from collections.abc import Iterable
from typing import Protocol, runtime_checkable

from e_workbench.models.providers.http import Issue, OperationIssue
from e_workbench.models.shared.report import Report


@runtime_checkable
class DashboardPort(Protocol):
    """A dashboard over the run's reports: the status issue's body and the operations that keep it true."""

    def render(self, reports: Iterable[Report]) -> str:
        """The status issue body."""
        ...

    def plan(
        self, reports: tuple[Report, ...], dashboard: tuple[Issue, ...], escalations: tuple[Issue, ...]
    ) -> tuple[OperationIssue, ...]:
        """Every tracker operation the reports call for."""
        ...
