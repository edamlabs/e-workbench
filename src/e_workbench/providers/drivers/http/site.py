"""A deployed documentation site, probed over HTTP."""

from http import HTTPStatus
from typing import ClassVar

import wreq

from e_workbench.models.providers.base import Nature, ProviderSpec
from e_workbench.ports.providers.http import SitePort
from e_workbench.providers.drivers.http.base import HttpDriver


class SiteDriver(HttpDriver, SitePort):
    """One HTTP client for documentation sites: statuses and page texts, absence as None."""

    spec: ClassVar[ProviderSpec] = ProviderSpec(name="site", nature=Nature.DRIVER, capability="site")

    def __init__(self, client: wreq.Client, user_agent: str) -> None:
        super().__init__(client, "", {"User-Agent": user_agent})

    ############################################################

    ##### PUBLIC #####

    async def health(self) -> bool:
        """Always: a site has no root of its own, only the run's client, which the lifespan keeps open."""
        return True

    async def status(self, url: str) -> int:
        """The final status of one URL, redirects followed."""
        response = await self._client.get(url, headers=self._headers)
        return response.status.as_int()

    async def text(self, url: str) -> str | None:
        """One page as text; None when the site answers 404 or 410."""
        response = await self._client.get(url, headers=self._headers)
        match response.status.as_int():
            case HTTPStatus.NOT_FOUND | HTTPStatus.GONE:
                return None
            case _:
                response.raise_for_status()
                return await response.text()
