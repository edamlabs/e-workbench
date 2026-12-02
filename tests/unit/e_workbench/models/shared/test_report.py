"""The report aggregate: its verdict is the most severe finding."""

from datetime import datetime

import pytest

from e_workbench.models.logic import Verdict
from e_workbench.models.shared.report import FindingReport, Report


@pytest.mark.parametrize(
    ("verdicts", "expected"),
    [((), Verdict.OK), ((Verdict.WATCH, Verdict.ACT, Verdict.OK), Verdict.ACT)],
    ids=["empty", "most-severe"],
)
async def test_report_verdict(now: datetime, verdicts: tuple[Verdict, ...], expected: Verdict) -> None:
    findings = tuple(
        FindingReport(key=str(i), module="m", subject="s", check="c", verdict=v, detail="d")
        for i, v in enumerate(verdicts)
    )
    assert Report(repo="r", module="m", generated=now, findings=findings).verdict is expected
