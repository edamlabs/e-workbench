"""The conventional-commit breaking marker: `type!:` or `type(scope)!:`."""

import re
from typing import Final

BREAKING: Final = re.compile(r"^\w+(?:\([^)]*\))?!:")


class BreakingPattern:
    """Whether a commit subject declares a breaking change."""

    @staticmethod
    def match(subject: str) -> bool:
        """Whether the subject opens with the breaking marker."""
        return BREAKING.match(subject) is not None
