"""logic/modules/upkeep/bank: the words the release stage writes in the pull requests it opens."""

from enum import Enum
from typing import Final

from e_workbench.models.logic import Language, Text

VERSION: Final = 1


class ReleaseText(Text, Enum):
    """The release stage's words, as a maintainer reads them in the pull request."""

    PULL = (
        (
            "<!-- e-workbench:release:v{next} -->\n"
            "{level} release: v{tag} → v{next}.\n\n"
            "{notes}\n\n"
            "_Opened by e-workbench; it merges itself when every required check passes._\n"
        ),
        Language.EN,
        "The body of a release pull request: the bump, the curated notes the fold carries and the engine's marker.",
    )
