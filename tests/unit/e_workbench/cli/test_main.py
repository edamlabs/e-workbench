"""The entry point: the console script and `python -m e_workbench` both list the fleet."""

import json
import runpy
import sys

import pytest

from e_workbench.cli.commands import fleet as fleet_command
from e_workbench.cli.main import main
from e_workbench.infra.settings import Settings


@pytest.fixture(autouse=True)
def local(monkeypatch: pytest.MonkeyPatch, local_settings: Settings) -> None:
    monkeypatch.setattr(fleet_command, "st", local_settings)


async def test_main(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["e-workbench", "fleet"])
    with pytest.raises(SystemExit) as exited:
        main()
    assert exited.value.code == 0
    assert json.loads(capsys.readouterr().out) == ["project"]


async def test_module_entry(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["e-workbench", "fleet"])
    with pytest.raises(SystemExit):
        runpy.run_module("e_workbench", run_name="__main__")
    assert json.loads(capsys.readouterr().out) == ["project"]
