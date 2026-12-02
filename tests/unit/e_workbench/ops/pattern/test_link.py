"""Markdown links: inline and autolinks, absolute HTTP only."""

from e_workbench.ops.pattern.link import LinkPattern


async def test_link_findall() -> None:
    text = "[a](https://x.dev/a#frag) and <https://y.dev/b> but [rel](docs/c.md)"
    assert LinkPattern.findall(text) == [("https://x.dev/a", ""), ("", "https://y.dev/b")]
