"""logic/modules/upkeep/community/stage: the triage carried out — every planned operation applied when publishing."""

import asyncio
from dataclasses import replace
from datetime import datetime

from e_workbench.logic.modules.ports import StagePort
from e_workbench.logic.modules.upkeep.community.bank import MODULE
from e_workbench.logic.modules.upkeep.community.plan import TriagePlan
from e_workbench.models.shared.fleet import Fleet
from e_workbench.models.shared.report import FindingReport, Report
from e_workbench.ports.providers.http import TrackerPort


class CommunityStage(StagePort):
    """The triage carried out: every planned operation applied when publishing, and the rows saying so."""

    __slots__ = ("_now", "_publish", "_tracker")

    def __init__(self, tracker: TrackerPort, now: datetime, *, publish: bool = False) -> None:
        self._tracker = tracker
        self._now = now
        self._publish = publish

    ##### PUBLIC #####

    async def run(self, fleet: Fleet, report: Report) -> Report:
        """The community report with its triage rows carried out or marked as planned."""
        issues, pulls = await asyncio.gather(
            self._tracker.open_issues(fleet.repo), self._tracker.open_pulls(fleet.repo)
        )
        tasks = {
            FindingReport.key_of(MODULE, task.kind, task.number): task
            for task in TriagePlan.decide(issues, pulls, fleet.community, self._now)
        }
        planned = tuple(task.ops for task in tasks.values()) if self._publish else ()
        await asyncio.gather(*(self._tracker.apply(fleet.repo, operation) for ops in planned for operation in ops))
        suffix = " · applied" if self._publish else " · planned (dry run)"
        return replace(
            report,
            findings=tuple(
                replace(finding, detail=f"{finding.detail}{suffix}") if finding.key in tasks else finding
                for finding in report.findings
            ),
        )
