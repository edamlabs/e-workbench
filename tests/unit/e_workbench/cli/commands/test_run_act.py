"""The act stage end to end: a vulnerable lockfile in a bare remote, a fake uv on PATH, a tracker on the wire."""

import asyncio
import json
from pathlib import Path

import pytest
from pytest_httpserver import HTTPServer

from e_workbench.cli.commands import run as run_command
from e_workbench.infra.settings import Settings
from e_workbench.models.shared.fleet import ModuleFleet
from tests.unit.e_workbench.cli.conftest import BRANCH, heads


@pytest.fixture(autouse=True)
def local(monkeypatch: pytest.MonkeyPatch, act_settings: Settings) -> None:
    monkeypatch.setattr(run_command, "st", act_settings)


async def test_run_act_publish(
    act_world: HTTPServer, origin: Path, fake_uv: None, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    await asyncio.to_thread(
        run_command.run, "project", module=(ModuleFleet.DEPS,), act=True, publish=True, report_dir=tmp_path / "reports"
    )
    assert f"refs/heads/{BRANCH}" in heads(origin)
    created = [
        request.get_json()
        for request, _ in act_world.log
        if request.method == "POST" and request.path.endswith("/pulls")
    ]
    assert [(pull["head"], pull["base"], pull["title"]) for pull in created] == [
        (BRANCH, "main", "fix(deps): urllib3 1.26.0 → 2.5.0")
    ]
    graphql = [request.get_json() for request, _ in act_world.log if request.path == "/graphql"]
    assert graphql
    assert "enablePullRequestAutoMerge" in graphql[0]["query"]
    (report,) = [json.loads(path.read_bytes()) for path in (tmp_path / "reports").glob("*.json")]
    (finding,) = [found for found in report["findings"] if found["key"].startswith("deps:advisory")]
    assert finding["verdict"] == "act"
    assert finding["detail"].endswith("[PR #5](https://gh/edamlabs/project/pull/5)")
    dashboard = next(
        request.get_json()
        for request, _ in act_world.log
        if request.method == "POST"
        and request.path.endswith("/issues")
        and request.get_json()["labels"] == ["e-workbench"]
    )
    assert "[PR #5](https://gh/edamlabs/project/pull/5)" in dashboard["body"]
    assert "edamlabs/project" in capsys.readouterr().out


async def test_run_act_dry(act_world: HTTPServer, origin: Path, fake_uv: None, tmp_path: Path) -> None:
    await asyncio.to_thread(
        run_command.run, "project", module=(ModuleFleet.DEPS,), act=True, report_dir=tmp_path / "reports"
    )
    assert f"refs/heads/{BRANCH}" not in heads(origin)
    assert not [request for request, _ in act_world.log if request.path.endswith("/pulls")]
    assert not [
        request for request, _ in act_world.log if request.method == "POST" and request.path.endswith("/issues")
    ]
    (report,) = [json.loads(path.read_bytes()) for path in (tmp_path / "reports").glob("*.json")]
    (finding,) = [found for found in report["findings"] if found["key"].startswith("deps:advisory")]
    assert finding["verdict"] == "act"
    assert finding["detail"].endswith("bump verified (dry run)")
