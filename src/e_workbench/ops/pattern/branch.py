"""A branch name made of a finding's key: every run of characters git refs dislike collapses to one dash."""

import re
from typing import Final

UNSAFE: Final = re.compile(r"[^A-Za-z0-9_-]+")


class BranchPattern:
    """The slug of a key as a branch name."""

    @staticmethod
    def slug(key: str) -> str:
        """The key with unsafe runs turned into dashes, trimmed of dashes."""
        return UNSAFE.sub("-", key).strip("-")
