"""The run's resources: one client, every driver bound to it."""

import pytest

from e_workbench.cli.lifespan import lifespan
from e_workbench.infra.settings import Settings
from e_workbench.providers.drivers.compute.workspace import WorkspaceDriver
from e_workbench.providers.drivers.http.github import GithubDriver


@pytest.mark.parametrize("token", [None, "t0ken"], ids=["anonymous", "authenticated"])
async def test_lifespan(token: str | None) -> None:
    async with lifespan(Settings(GITHUB_TOKEN=token)) as runtime:
        assert isinstance(runtime.github, GithubDriver)
        assert set(runtime.registries) == {"pypi.org", "crates.io"}
        assert isinstance(runtime.workspace, WorkspaceDriver)
