"""`e-workbench fleet`: the entries of the fleet directory as a JSON list."""

import json

import pytest

from e_workbench.cli.commands import fleet as fleet_command
from e_workbench.infra.settings import Settings


@pytest.fixture(autouse=True)
def local(monkeypatch: pytest.MonkeyPatch, local_settings: Settings) -> None:
    monkeypatch.setattr(fleet_command, "st", local_settings)


async def test_fleet(capsys: pytest.CaptureFixture[str]) -> None:
    fleet_command.fleet()
    assert json.loads(capsys.readouterr().out) == ["project"]
