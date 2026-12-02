"""The verdict ladder."""

from e_workbench.models.logic import Verdict


async def test_verdict_rank() -> None:
    assert [v.rank for v in (Verdict.OK, Verdict.WATCH, Verdict.ACT, Verdict.ESCALATE)] == [0, 1, 2, 3]
