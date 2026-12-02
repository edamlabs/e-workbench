"""The hidden marker an escalation issue carries: its finding key in an HTML comment."""

import re
from typing import Final

MARKER: Final = re.compile(r"<!-- e-workbench:key=(\S+) -->")


class MarkerPattern:
    """Writes and reads the finding key an escalation issue carries."""

    @staticmethod
    def render(key: str) -> str:
        """The marker line of a finding key."""
        return f"<!-- e-workbench:key={key} -->"

    @staticmethod
    def read(body: str) -> str | None:
        """The finding key a body carries; None when it has no marker."""
        return found[1] if (found := MARKER.search(body)) else None
