"""The absolute HTTP links of a Markdown page: inline links and autolinks."""

import re
from typing import Final

LINK: Final = re.compile(r"\]\((https?://[^)#\s]+)|<(https?://[^>\s]+)>")


class LinkPattern:
    """The URLs a Markdown text points to."""

    @staticmethod
    def findall(text: str) -> list[tuple[str, str]]:
        """Every `(inline link, autolink)` pair of a text, one side empty."""
        return LINK.findall(text)
