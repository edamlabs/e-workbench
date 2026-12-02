"""cli/lifespan: the composition root — one HTTP client for the run, the drivers opened on one stack and bound to ports."""

from collections.abc import AsyncGenerator, Mapping
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import dataclass
from types import MappingProxyType

import wreq

from e_workbench.infra.settings import Settings
from e_workbench.ports.providers.http import RegistryPort
from e_workbench.providers.drivers.compute.workspace import WorkspaceDriver
from e_workbench.providers.drivers.http.crates import CratesDriver
from e_workbench.providers.drivers.http.github import GithubDriver
from e_workbench.providers.drivers.http.osv import OsvDriver
from e_workbench.providers.drivers.http.pypi import PypiDriver
from e_workbench.providers.drivers.http.site import SiteDriver


@dataclass(frozen=True, slots=True)
class RuntimeLifespan:
    """The wired drivers of one run: the code host and tracker, the registries by host, the advisory database,
    and the workspace where the act stage solves bumps."""

    github: GithubDriver
    registries: Mapping[str, RegistryPort]
    advisories: OsvDriver
    workspace: WorkspaceDriver
    site: SiteDriver


@asynccontextmanager
async def lifespan(settings: Settings) -> AsyncGenerator[RuntimeLifespan]:
    """Open the HTTP client and every driver on one stack, bind them to the ports, close all when the run ends."""
    async with AsyncExitStack() as stack:
        client = wreq.Client(timeout=settings.HTTP_TIMEOUT)
        stack.callback(client.close)
        token = settings.GITHUB_TOKEN.get_secret_value() if settings.GITHUB_TOKEN else None
        github = await stack.enter_async_context(GithubDriver(client, settings.GITHUB_API, token, settings.USER_AGENT))
        pypi = await stack.enter_async_context(PypiDriver(client, settings.PYPI_URL, settings.USER_AGENT))
        crates = await stack.enter_async_context(CratesDriver(client, settings.CRATES_API, settings.USER_AGENT))
        advisories = await stack.enter_async_context(
            OsvDriver(client, settings.OSV_API, settings.USER_AGENT, settings.CONCURRENCY)
        )
        workspace = await stack.enter_async_context(
            WorkspaceDriver(settings.WORK_DIR, settings.GIT_REMOTE, token, settings.ACT_TIMEOUT)
        )
        site = await stack.enter_async_context(SiteDriver(client, settings.USER_AGENT))
        yield RuntimeLifespan(
            github=github,
            registries=MappingProxyType({"pypi.org": pypi, "crates.io": crates}),
            advisories=advisories,
            workspace=workspace,
            site=site,
        )
