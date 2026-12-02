"""The workflow `uses:` pins of a repository: an action locked to a full commit SHA."""

import re
from typing import Final

PIN: Final = re.compile(r"uses:\s*['\"]?([\w.-]+/[\w.-]+)(?:/[^@\s'\"]*)?@([0-9a-f]{40})\b")


class PinPattern:
    """Action references pinned to a commit in workflow text."""

    @staticmethod
    def findall(text: str) -> list[tuple[str, str]]:
        """Every `(owner/repo, sha)` pinned in a workflow text."""
        return PIN.findall(text)
