"""Semantic versions: the successor of one, the latest of a set."""

import pytest

from e_workbench.ops.parser.semver import LevelParser, SemverParser


@pytest.mark.parametrize(
    ("text", "level", "expected"),
    [
        ("v1.4.2", LevelParser.PATCH, "1.4.3"),
        ("1.4.2", LevelParser.MINOR, "1.5.0"),
        ("v0.1.0", LevelParser.PATCH, "0.1.1"),
        ("v1.3.1.post3", LevelParser.PATCH, "1.3.2"),
    ],
    ids=["patch-tag", "minor", "patch-zero", "post-release"],
)
async def test_bump(text: str, level: LevelParser, expected: str) -> None:
    assert SemverParser(text).bump(level) == expected


@pytest.mark.parametrize(
    ("texts", "expected"),
    [
        ((), None),
        (("v0.1.0", "v1.4.2", "v1.3.1.post3"), "v1.4.2"),
        (("0.1.0", "0.2.0"), "0.2.0"),
        (("garbage", "v1.0.0"), "v1.0.0"),
        (("garbage", "junk"), None),
    ],
    ids=["empty", "tags", "headings", "one-parses", "none-parse"],
)
async def test_latest(texts: tuple[str, ...], expected: str | None) -> None:
    assert SemverParser.latest(texts) == expected
