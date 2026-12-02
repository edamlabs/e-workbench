"""What a module run found: the findings of one module on one repository, and their aggregate verdict.

Serves 2 entities: cli, logic.
"""

from dataclasses import dataclass
from datetime import datetime

from e_workbench.models.logic import Verdict


@dataclass(frozen=True, kw_only=True, slots=True)
class FindingReport:
    """One observed fact and the verdict it earns; `key` identifies the incident across runs."""

    key: str
    module: str
    subject: str
    check: str
    verdict: Verdict
    detail: str
    url: str | None = None

    @staticmethod
    def key_of(module: str, *parts: str | int | None) -> str:
        """The key of an incident: the module, then what singles the finding out, colon-joined."""
        return ":".join(str(part) for part in (module, *parts))


@dataclass(frozen=True, kw_only=True, slots=True)
class Report:
    """One module on one repository: its findings and when they were observed."""

    repo: str
    module: str
    generated: datetime
    findings: tuple[FindingReport, ...] = ()

    @property
    def verdict(self) -> Verdict:
        """The most severe verdict among the findings; OK when there are none."""
        return max((finding.verdict for finding in self.findings), key=lambda verdict: verdict.rank, default=Verdict.OK)
