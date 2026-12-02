"""crates.io: the latest stable release of a crate; crates.io has no project status markers, every crate is active."""

from datetime import datetime
from http import HTTPStatus
from typing import ClassVar

import msgspec
import wreq

from e_workbench.models.providers.base import Nature, ProviderSpec
from e_workbench.models.providers.http import PackageSignal
from e_workbench.ports.providers.http import RegistryPort
from e_workbench.providers.drivers.http.base import HttpDriver
from e_workbench.providers.drivers.http.wires import CratesWire


class CratesDriver(HttpDriver, RegistryPort):
    """One crates.io client; its API refuses requests without a User-Agent."""

    spec: ClassVar[ProviderSpec] = ProviderSpec(name="crates", nature=Nature.DRIVER, capability="registry")

    def __init__(self, client: wreq.Client, api: str, user_agent: str) -> None:
        super().__init__(client, api, {"User-Agent": user_agent, "Accept": "application/json"})

    ############################################################

    ##### PUBLIC #####

    async def package(self, name: str) -> PackageSignal | None:
        """The latest stable version, its publication time, license and yanked flag; None when the crate is unknown."""
        response = await self._client.get(f"{self._api}/crates/{name}", headers=self._headers)
        match response.status.as_int():
            case HTTPStatus.NOT_FOUND:
                return None
            case _:
                response.raise_for_status()
        data = msgspec.json.decode(await response.bytes(), type=CratesWire)
        version = data.crate.max_stable_version or data.crate.newest_version
        entry = next(item for item in data.versions if item.num == version)
        return PackageSignal(
            name=name,
            version=version,
            released_at=datetime.fromisoformat(entry.created_at),
            status="active",
            license=entry.license,
            yanked=entry.yanked,
            newest=data.crate.newest_version,
        )
