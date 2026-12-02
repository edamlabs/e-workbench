"""models/logic: what only the business reads — the verdict ladder, and the shape of a semantic bank's member."""

from enum import StrEnum, auto
from typing import NamedTuple


class Language(StrEnum):
    """The human language a text is written in: a bank keys its members by it."""

    EN = auto()


class Text(NamedTuple):
    """A bank member: a template of human text, its language and what it is for."""

    body: str
    language: Language
    description: str

    def render(self, **slots: str | int) -> str:
        """The body with its `{slots}` filled."""
        return self.body.format(**slots)


class Verdict(StrEnum):
    """Ladder of a finding: ok, watch (dashboard only), act (deterministic action), escalate (an issue)."""

    OK = auto()
    WATCH = auto()
    ACT = auto()
    ESCALATE = auto()

    @property
    def rank(self) -> int:
        """Position on the ladder; the declaration order is the severity order."""
        return tuple(Verdict).index(self)
