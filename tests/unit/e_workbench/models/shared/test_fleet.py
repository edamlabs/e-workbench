"""Fleet entry loading."""

from pathlib import Path

import msgspec
import pytest

from e_workbench.models.shared.fleet import Fleet, KindFleet, ModuleFleet


async def test_fleet_load(tmp_path: Path) -> None:
    entry = tmp_path / "x.toml"
    entry.write_text(
        'repo = "edamlabs/x"\nkind = "service"\nfamily = "eager"\nmodules = ["security"]\n', encoding="utf-8"
    )
    fleet = Fleet.load(entry)
    assert (fleet.kind, fleet.modules, fleet.deps.watch, fleet.security.paths) == (
        KindFleet.SERVICE,
        (ModuleFleet.SECURITY,),
        (),
        (".github/workflows",),
    )


async def test_fleet_load_invalid(tmp_path: Path) -> None:
    entry = tmp_path / "x.toml"
    entry.write_text('repo = "edamlabs/x"\nkind = "desktop"\nfamily = "eager"\nmodules = []\n', encoding="utf-8")
    with pytest.raises(msgspec.ValidationError):
        Fleet.load(entry)


FLEET_ENTRIES = tuple(sorted(Path("fleet").glob("*.toml")))


@pytest.mark.parametrize("entry", FLEET_ENTRIES, ids=[path.stem for path in FLEET_ENTRIES])
async def test_fleet_entries_valid(entry: Path) -> None:
    assert Fleet.load(entry).repo == f"edamlabs/{entry.stem}"
