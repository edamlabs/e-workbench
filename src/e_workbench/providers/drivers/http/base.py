"""providers/drivers/http/base: what every HTTP driver shares — the run's client, an API root, the lifecycle."""

from collections.abc import Mapping
from http import HTTPStatus
from types import TracebackType
from typing import Self

import wreq

from e_workbench.ports.providers.base import ProviderPort


class HttpDriver(ProviderPort):
    """One API behind the run's client: the lifespan owns the client, so entering and leaving hold nothing."""

    def __init__(self, client: wreq.Client, api: str, headers: Mapping[str, str]) -> None:
        self._client = client
        self._api = api.rstrip("/")
        self._headers = dict(headers)

    ##### PUBLIC #####

    async def __aenter__(self) -> Self:
        """The driver, ready: its client is already open."""
        return self

    async def __aexit__(
        self, exc_type: type[BaseException] | None, exc: BaseException | None, tb: TracebackType | None
    ) -> None:
        """Nothing to release: the client belongs to the lifespan."""

    async def health(self) -> bool:
        """Whether the API root answers without a server error."""
        response = await self._client.get(self._api, headers=self._headers)
        return response.status.as_int() < HTTPStatus.INTERNAL_SERVER_ERROR
