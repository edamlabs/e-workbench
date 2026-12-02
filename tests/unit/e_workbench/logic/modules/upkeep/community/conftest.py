"""The community module over the fake tracker, and a stranger's issue."""

from datetime import datetime, timedelta

import pytest

from e_workbench.logic.modules.upkeep.community.module import CommunityModule
from e_workbench.models.providers.http import Issue
from tests.unit.e_workbench.logic.modules.conftest import FakeTracker


@pytest.fixture
def community_module(tracker: FakeTracker, now: datetime) -> CommunityModule:
    return CommunityModule(tracker, now)


@pytest.fixture
def outsider(now: datetime) -> Issue:
    """A third-party issue, fresh and with a reproduction: only the community label is missing."""
    return Issue(3, "a bug", "repro inside", author="stranger", association="NONE", updated=now - timedelta(days=1))
