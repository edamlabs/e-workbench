"""The breaking marker of a conventional commit subject."""

import pytest

from e_workbench.ops.pattern.breaking import BreakingPattern


@pytest.mark.parametrize(
    ("subject", "breaking"),
    [("feat!: drop it", True), ("fix(api)!: rename", True), ("fix: a bug", False), ("feat: ! later", False)],
    ids=["bare", "scoped", "plain", "late-bang"],
)
async def test_breaking_match(subject: str, breaking: bool) -> None:
    assert BreakingPattern.match(subject) is breaking
