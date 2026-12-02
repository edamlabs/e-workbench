"""M5 · community: deterministic triage of third-party issues and pull requests.

A label marks what the engine has seen; an empty issue earns a request for the reproduction it lacks;
idleness past the fleet's age earns a warning, and idleness past the warning closes the item with a
message. Only a stranger is triaged: an insider writes with commit rights, automation (the engine's own
status issues, Renovate) is not a stranger, and a draft is work its author marked unfinished. The engine
never approves and never merges a third-party pull request: no such operation exists in its vocabulary.
"""

import asyncio
from datetime import datetime

from e_workbench.logic.modules.ports import ModulePort
from e_workbench.logic.modules.upkeep.community.bank import MODULE
from e_workbench.logic.modules.upkeep.community.plan import TriagePlan
from e_workbench.models.logic import Verdict
from e_workbench.models.shared.fleet import Fleet
from e_workbench.models.shared.report import FindingReport, Report
from e_workbench.ports.providers.http import TrackerPort


class CommunityModule(ModulePort):
    """The community report of one fleet entry: one triage row per item that needs one, and the count."""

    __slots__ = ("_now", "_tracker")

    def __init__(self, tracker: TrackerPort, now: datetime) -> None:
        self._tracker = tracker
        self._now = now

    ##### PUBLIC #####

    async def run(self, fleet: Fleet) -> Report:
        """Every open third-party issue and pull request, triaged by the records alone."""
        issues, pulls = await asyncio.gather(
            self._tracker.open_issues(fleet.repo), self._tracker.open_pulls(fleet.repo)
        )
        tasks = TriagePlan.decide(issues, pulls, fleet.community, self._now)
        third = sum(1 for item in (*issues, *pulls) if TriagePlan.outsider(item))
        summary = FindingReport(
            key=FindingReport.key_of(MODULE, "open"),
            module=MODULE,
            subject="community",
            check="open",
            verdict=Verdict.OK,
            detail=f"{third} open third-party items, {len(tasks)} needing triage",
        )
        findings = tuple(
            FindingReport(
                key=FindingReport.key_of(MODULE, task.kind, task.number),
                module=MODULE,
                subject=f"{task.kind} #{task.number}",
                check="triage",
                verdict=Verdict.ACT,
                detail=task.detail,
            )
            for task in tasks
        )
        return Report(repo=fleet.repo, module=MODULE, generated=self._now, findings=(*findings, summary))
