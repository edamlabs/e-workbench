"""The community stage: planned operations applied when publishing, marked as planned on a dry run."""

from datetime import datetime

from e_workbench.logic.modules.upkeep.community.module import CommunityModule
from e_workbench.logic.modules.upkeep.community.stage import CommunityStage
from e_workbench.models.providers.http import Issue, LabelIssue
from e_workbench.models.shared.fleet import Fleet
from tests.unit.e_workbench.logic.modules.conftest import FakeTracker


async def test_stage_applies(
    community_module: CommunityModule, tracker: FakeTracker, fleet: Fleet, now: datetime, outsider: Issue
) -> None:
    tracker.open_issues_list = [outsider]
    report = await community_module.run(fleet)
    stage = CommunityStage(tracker, now, publish=True)
    (finding, _) = (await stage.run(fleet, report)).findings
    assert finding.detail == "labeled community · applied"
    assert tracker.applied == [LabelIssue(3, add=("community",))]


async def test_stage_dry(
    community_module: CommunityModule, tracker: FakeTracker, fleet: Fleet, now: datetime, outsider: Issue
) -> None:
    tracker.open_issues_list = [outsider]
    report = await community_module.run(fleet)
    stage = CommunityStage(tracker, now, publish=False)
    (finding, _) = (await stage.run(fleet, report)).findings
    assert finding.detail == "labeled community · planned (dry run)"
    assert tracker.applied == []
