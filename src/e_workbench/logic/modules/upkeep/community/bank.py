"""logic/modules/upkeep/community/bank: the labels the triage writes, who counts as an insider, and every word it says."""

from enum import Enum
from typing import Final

from e_workbench.models.logic import Language, Text

VERSION: Final = 1
MODULE: Final = "community"
COMMUNITY: Final = "community"
STALE: Final = "stale"
REPRO: Final = "needs-repro"
### Everyone else writes to the repository with commit rights; triage is for the rest.
INSIDERS: Final = frozenset({"OWNER", "MEMBER", "COLLABORATOR"})
### Measured 2026-10-27: an app-authenticated actor (the engine's own status issues, Renovate) answers as
### CONTRIBUTOR or NONE, never as a bot. Its login suffix is the record that says what it is.
AUTOMATION: Final = "[bot]"


class CommunityText(Text, Enum):
    """The triage's words, as a stranger reads them in the tracker."""

    REPRO_ASK = (
        (
            "e-workbench here, the maintenance engine of this organisation. This issue has no reproduction yet: "
            "a minimal snippet with its input and the expected versus observed output is what lets anyone pick "
            "it up. Added, it moves; without it, it will go stale like every unreproducible report."
        ),
        Language.EN,
        "The comment that asks an issue without a body for its reproduction.",
    )
    STALE_WARN = (
        (
            "e-workbench here: no activity for a while, so this goes stale. It closes in {close} days without a "
            "reply; anything new reopens the conversation and drops the label."
        ),
        Language.EN,
        "The warning posted when an item has been idle past the stale age.",
    )
    STALE_CLOSE = (
        "e-workbench: closed after {idle} days without activity, stale warning unanswered.",
        Language.EN,
        "The comment that closes an item idle past the warning.",
    )
