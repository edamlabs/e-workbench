"""Keep-a-Changelog documents: the unreleased section, the latest version, the release fold."""

from pathlib import Path

import pytest

from e_workbench.ops.parser.changelog import ChangelogParser


@pytest.fixture
def curated(resources: Path) -> ChangelogParser:
    return ChangelogParser((resources / "changelog-unreleased.md").read_text(encoding="utf-8"))


@pytest.fixture
def exhausted(resources: Path) -> ChangelogParser:
    return ChangelogParser((resources / "changelog-empty.md").read_text(encoding="utf-8"))


async def test_unreleased_curated(curated: ChangelogParser) -> None:
    section = curated.unreleased()
    assert "### Added" in section
    assert "- A new endpoint." in section
    assert not [line for line in section if line.startswith("## [")]


async def test_unreleased_exhausted(exhausted: ChangelogParser) -> None:
    assert exhausted.unreleased() == ()


async def test_unreleased_absent() -> None:
    bare = ChangelogParser("# Changelog\n\nSome prose.\n")
    assert bare.unreleased() == ()
    assert bare.sections() == frozenset()


async def test_sections(curated: ChangelogParser) -> None:
    assert curated.sections() == frozenset({"Added", "Fixed"})


async def test_latest(exhausted: ChangelogParser) -> None:
    """Both date styles parse: `-` in the bindings, `—` in the eager series."""
    assert exhausted.latest() == "0.1.1"


async def test_latest_none() -> None:
    assert ChangelogParser("# Changelog\n\n## [Unreleased]\n").latest() is None


async def test_fold_curated(curated: ChangelogParser, resources: Path) -> None:
    """The curated notes become the body, byte for byte the fold of e-serde's release workflow."""
    folded = curated.fold("0.2.0", "2026-11-02", ("ignored: the notes are already curated",))
    assert folded == (resources / "changelog-folded-curated.md").read_text(encoding="utf-8")


async def test_fold_commits(exhausted: ChangelogParser, resources: Path) -> None:
    """With no curated notes, the commit subjects become the body."""
    folded = exhausted.fold("0.2.0", "2026-11-02", ("fix: a real bug", "docs: the readme"))
    assert folded == (resources / "changelog-folded-commits.md").read_text(encoding="utf-8")


async def test_fold_absent_unreleased() -> None:
    with pytest.raises(ValueError, match=r"no ## \[Unreleased\]"):
        ChangelogParser("# Changelog\n").fold("0.2.0", "2026-11-02", ())
