"""logic/modules/upkeep/community/plan: the triage plan of one repository, decided from who wrote and how idle."""

from datetime import datetime

from e_workbench.logic.modules.upkeep.community.bank import AUTOMATION, COMMUNITY, INSIDERS, REPRO, STALE, CommunityText
from e_workbench.logic.modules.upkeep.community.models import KindCommunity, TaskCommunity
from e_workbench.models.providers.http import CloseIssue, CommentIssue, Issue, LabelIssue, OperationIssue, TriagePull
from e_workbench.models.shared.fleet import CommunityFleet


class TriagePlan:
    """The triage plan of one repository's open items, decided from who wrote them and how idle they are."""

    __slots__ = ("_now", "_settings")

    def __init__(self, settings: CommunityFleet, now: datetime) -> None:
        self._settings = settings
        self._now = now

    ##### PRIVATE #####

    @staticmethod
    def _decide_face(item: Issue | TriagePull) -> tuple[KindCommunity, str]:
        """What the item is and the body its reproduction check reads."""
        ### Only an issue has a body to reproduce in: a pull request is triaged for idleness alone.
        match item:
            case Issue(body=body):
                return KindCommunity.ISSUE, body
            case _:
                return KindCommunity.PULL, ""

    def _decide_idle(
        self, number: int, labels: tuple[str, ...], updated: datetime
    ) -> tuple[str, tuple[OperationIssue, ...]]:
        """The stale lifecycle as its detail and operations: warn past the stale age, close past the warning,
        unmark on new activity; no detail and no operations while it is neither idle enough nor marked."""
        idle = (self._now - updated).days
        match STALE in labels, idle:
            case False, _ if idle > self._settings.stale_days:
                return "marked stale", (
                    LabelIssue(number, add=(STALE,)),
                    CommentIssue(number, CommunityText.STALE_WARN.render(close=self._settings.close_days)),
                )
            case True, _ if idle > self._settings.stale_days + self._settings.close_days:
                return "closed stale", (CloseIssue(number, CommunityText.STALE_CLOSE.render(idle=idle)),)
            case True, _ if idle <= self._settings.stale_days:
                return "unmarked stale", (LabelIssue(number, remove=(STALE,)),)
            ### Marked and idle between the two ages: the warning stands, nothing to say again.
            case _:
                return "", ()

    def _decide_item(self, item: Issue | TriagePull) -> TaskCommunity | None:
        """One open item: the operations its state earns, or None when the engine has nothing to say."""
        match item:
            ### A draft is work its author marked unfinished: it stays counted, it is not spoken about.
            case TriagePull(draft=True):
                return None
            case _ if not TriagePlan.outsider(item):
                return None
        kind, body = self._decide_face(item)
        rows = (
            ("labeled community", () if COMMUNITY in item.labels else (LabelIssue(item.number, add=(COMMUNITY,)),)),
            (
                "asked for a reproduction",
                (CommentIssue(item.number, CommunityText.REPRO_ASK.body), LabelIssue(item.number, add=(REPRO,)))
                if kind is KindCommunity.ISSUE and not body.strip() and REPRO not in item.labels
                else (),
            ),
            self._decide_idle(item.number, item.labels, item.updated),
        )
        ops = tuple(operation for _, row_ops in rows for operation in row_ops)
        detail = "; ".join(part for part, row_ops in rows if row_ops)
        return TaskCommunity(kind, item.number, ops, detail) if ops else None

    ############################################################

    ##### PUBLIC #####

    @staticmethod
    def outsider(item: Issue | TriagePull) -> bool:
        """Whether a stranger owns the conversation: insiders write with commit rights, and automation answers
        as CONTRIBUTOR or NONE, which is why the login and not the association is the record of what it is."""
        return item.association not in INSIDERS and not (item.author or "").endswith(AUTOMATION)

    @classmethod
    def decide(
        cls, issues: tuple[Issue, ...], pulls: tuple[TriagePull, ...], settings: CommunityFleet, now: datetime
    ) -> tuple[TaskCommunity, ...]:
        """Every triage decision of one repository's open items: the issues, then the pull requests."""
        plan = cls(settings, now)
        return tuple(task for task in (plan._decide_item(item) for item in (*issues, *pulls)) if task is not None)
