"""The commands end to end: fleet listing, dry runs and published runs."""

import asyncio
import json
from pathlib import Path

import pytest
from pytest_httpserver import HTTPServer

from e_workbench.cli.commands import run as run_command
from e_workbench.infra.settings import Settings
from e_workbench.models.shared.fleet import ModuleFleet


@pytest.fixture(autouse=True)
def local(monkeypatch: pytest.MonkeyPatch, local_settings: Settings) -> None:
    monkeypatch.setattr(run_command, "st", local_settings)


async def test_run_dry(world: HTTPServer, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    await asyncio.to_thread(run_command.run, "project", report_dir=tmp_path / "reports")
    reports = {path.stem: json.loads(path.read_bytes()) for path in (tmp_path / "reports").glob("*.json")}
    assert {name: [f["verdict"] for f in r["findings"]] for name, r in reports.items()} == {
        "deps": ["ok", "escalate"],
        "security": ["escalate"],
        "drift": ["ok", "ok"],
        "upstream": ["ok"],
    }
    assert not [request for request, _ in world.log if request.method == "POST" and request.path.endswith("/issues")]
    assert "edamlabs/project" in capsys.readouterr().out


async def test_run_publish(world: HTTPServer) -> None:
    await asyncio.to_thread(run_command.run, "project", module=(ModuleFleet.SECURITY,), publish=True)
    created = [
        request.get_json() for request, _ in world.log if request.method == "POST" and request.path.endswith("/issues")
    ]
    assert sorted(issue["labels"][0] for issue in created) == ["e-workbench", "e-workbench-escalation"]
    assert not [request for request, _ in world.log if request.path.startswith("/querybatch")]
