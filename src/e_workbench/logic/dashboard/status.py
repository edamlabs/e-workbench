"""The single status issue and one issue per escalated incident, planned as operations, never applied here.

The dashboard is rewritten in place on every run. An escalation issue carries its finding key in a marker,
so the next run updates it while the finding persists and closes it once the finding is gone.
"""

from collections.abc import Iterable
from types import MappingProxyType
from typing import Final

from e_workbench.logic.dashboard.bank import DashboardText
from e_workbench.logic.dashboard.ports import DashboardPort
from e_workbench.models.logic import Verdict
from e_workbench.models.providers.http import CloseIssue, CreateIssue, Issue, OperationIssue, PinIssue, UpdateIssue
from e_workbench.models.shared.report import FindingReport, Report
from e_workbench.ops.pattern.marker import MarkerPattern

DASHBOARD_LABEL: Final = "e-workbench"
ESCALATION_LABEL: Final = "e-workbench-escalation"
TITLE: Final = "e-workbench · maintenance status"
ICONS: Final = MappingProxyType({Verdict.OK: "🟢", Verdict.WATCH: "🔵", Verdict.ACT: "🟡", Verdict.ESCALATE: "🔴"})


class StatusDashboard(DashboardPort):
    """Renders the status issue and plans the escalation issues of one repository."""

    __slots__ = ()

    ##### PRIVATE #####

    @staticmethod
    def _render_section(report: Report) -> str:
        """One module: its verdict, then one row per finding, most severe first."""
        rows = "".join(
            DashboardText.ROW.render(
                icon=ICONS[f.verdict], verdict=f.verdict, subject=f.subject, check=f.check, detail=f.detail
            )
            for f in sorted(report.findings, key=lambda f: (-f.verdict.rank, f.subject, f.check))
        )
        return DashboardText.SECTION.render(
            module=report.module, icon=ICONS[report.verdict], verdict=report.verdict, rows=rows
        )

    @staticmethod
    def _plan_body(finding: FindingReport) -> str:
        """An escalation issue: the finding, its evidence, and the marker that ties it to its key."""
        evidence = DashboardText.EVIDENCE.render(url=finding.url) if finding.url else ""
        return DashboardText.ESCALATION.render(
            marker=MarkerPattern.render(finding.key),
            subject=finding.subject,
            module=finding.module,
            check=finding.check,
            detail=finding.detail,
            evidence=evidence,
        )

    @staticmethod
    def _plan_title(finding: FindingReport) -> str:
        """An escalation issue's title: the subject and the check."""
        return DashboardText.TITLE.render(subject=finding.subject, check=finding.check)

    @staticmethod
    def _plan_duplicates(duplicates: Iterable[Issue], kept: Issue) -> tuple[OperationIssue, ...]:
        """Close every duplicate of a kept issue: the system converges even after a double creation."""
        return tuple(CloseIssue(issue.number, DashboardText.DUPLICATE.render(kept=kept.number)) for issue in duplicates)

    def _plan_dashboard(self, reports: Iterable[Report], current: tuple[Issue, ...]) -> tuple[OperationIssue, ...]:
        """Rewrite the status issue (the oldest one, duplicates closed), or open it on the first run.

        The status issue is planned pinned on every run; the adapter skips one that already is. A first run
        creates it and cannot know its number: the pin lands on the next run.
        """
        body = self.render(reports)
        match sorted(current, key=lambda issue: issue.number):
            case [kept, *duplicates]:
                rewrite = (UpdateIssue(kept.number, TITLE, body),) if kept.body != body else ()
                return (*rewrite, PinIssue(kept.number), *self._plan_duplicates(duplicates, kept))
            case _:
                return (CreateIssue(TITLE, body, (DASHBOARD_LABEL,)),)

    def _plan_escalations(self, reports: tuple[Report, ...], current: tuple[Issue, ...]) -> tuple[OperationIssue, ...]:
        """Open new incidents, refresh lasting ones, close cleared ones and duplicates of any incident."""
        wanted = {f.key: f for r in reports for f in r.findings if f.verdict is Verdict.ESCALATE}
        marked = sorted(
            ((key, issue) for issue in current if (key := MarkerPattern.read(issue.body)) is not None),
            key=lambda pair: pair[1].number,
        )
        existing = dict(reversed(marked))
        ran = {r.module for r in reports}
        opened = tuple(
            CreateIssue(self._plan_title(f), self._plan_body(f), (ESCALATION_LABEL,))
            for key, f in sorted(wanted.items())
            if key not in existing
        )
        refreshed = tuple(
            UpdateIssue(existing[key].number, self._plan_title(f), body)
            for key, f in sorted(wanted.items())
            if key in existing and existing[key].body != (body := self._plan_body(f))
        )
        closed = tuple(
            CloseIssue(issue.number, DashboardText.CLEARED.body)
            for key, issue in sorted(existing.items())
            if key not in wanted and key.split(":", 1)[0] in ran
        )
        duplicates = tuple(
            operation
            for key, issue in marked
            if existing[key] is not issue
            for operation in self._plan_duplicates((issue,), existing[key])
        )
        return opened + refreshed + closed + duplicates

    ############################################################

    ##### PUBLIC #####

    def render(self, reports: Iterable[Report]) -> str:
        """The status issue body: one section per module, in module order."""
        ordered = sorted(reports, key=lambda r: r.module)
        stamp = max((r.generated for r in ordered), default=None)
        head = DashboardText.HEAD.render(repo=ordered[0].repo, stamp=f"{stamp:%Y-%m-%d %H:%M}") if ordered else ""
        return head + DashboardText.LEGEND.body + "\n".join(self._render_section(r) for r in ordered)

    def plan(
        self, reports: tuple[Report, ...], dashboard: tuple[Issue, ...], escalations: tuple[Issue, ...]
    ) -> tuple[OperationIssue, ...]:
        """Every tracker operation this run calls for: the dashboard first, then the incidents."""
        return self._plan_dashboard(reports, dashboard) + self._plan_escalations(reports, escalations)
