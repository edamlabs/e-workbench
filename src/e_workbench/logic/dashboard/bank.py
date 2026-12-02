"""logic/dashboard/bank: every text the status issue and the escalation issues speak, one member each."""

from enum import Enum
from typing import Final

from e_workbench.models.logic import Language, Text

VERSION: Final = 1


class DashboardText(Text, Enum):
    """The dashboard's words: what a person reads in the tracker; edited here, reviewed as code."""

    HEAD = (
        "Maintenance status of **{repo}**, last run {stamp} UTC.\n\n",
        Language.EN,
        "The status issue's opening line: the repository and the last run.",
    )
    LEGEND = (
        "🟢 ok · 🔵 watch · 🟡 act · 🔴 escalate (one issue per incident)\n\n",
        Language.EN,
        "The verdict icons, read once at the top of the status issue.",
    )
    SECTION = (
        "### {module} · {icon} {verdict}\n\n| Verdict | Subject | Check | Detail |\n|---|---|---|---|\n{rows}",
        Language.EN,
        "One module's section: its verdict, then the table of its findings.",
    )
    ROW = (
        "| {icon} {verdict} | {subject} | {check} | {detail} |\n",
        Language.EN,
        "One finding of a section's table.",
    )
    ESCALATION = (
        (
            "{marker}\n**{subject}** · `{module}` · {check}\n\n{detail}\n{evidence}\n"
            "_Opened by e-workbench; it closes itself when the finding clears._\n"
        ),
        Language.EN,
        "The body of an escalation issue: the finding, its evidence and the marker that ties it to its key.",
    )
    EVIDENCE = ("\n**Evidence:** {url}\n", Language.EN, "The evidence link of an escalation, when the finding has one.")
    TITLE = (
        "e-workbench · {subject}: {check}",
        Language.EN,
        "The title of an escalation issue.",
    )
    DUPLICATE = ("e-workbench: duplicate of #{kept}.", Language.EN, "The comment that closes a duplicate issue.")
    CLEARED = (
        "e-workbench: the finding cleared on the last run.",
        Language.EN,
        "The comment that closes an escalation whose finding is gone.",
    )
