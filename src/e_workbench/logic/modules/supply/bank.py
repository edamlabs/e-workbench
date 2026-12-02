"""logic/modules/supply/bank: the words the act stage writes in the pull requests it opens."""

from enum import Enum
from typing import Final

from e_workbench.models.logic import Language, Text

VERSION: Final = 1


class ActText(Text, Enum):
    """The act stage's words, as a maintainer reads them in the pull request."""

    PULL = (
        (
            "{marker}\n"
            "`{package}` carries {count} {noun}: {listed}.\n\n"
            "Lockfile-only {bump}:\n{bumps}\n"
            "_Opened by e-workbench; it merges itself when every required check passes._\n"
        ),
        Language.EN,
        "The body of a bump pull request: the evidence, the bumps and the marker tying it to its finding key.",
    )
