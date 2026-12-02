"""PyPI: the latest release from the JSON API and the PEP 792 project status from the simple index."""

import asyncio
from datetime import datetime
from http import HTTPStatus
from typing import ClassVar, Final

import msgspec
import wreq
from packaging.version import Version

from e_workbench.models.providers.base import Nature, ProviderSpec
from e_workbench.models.providers.http import PackageSignal
from e_workbench.ports.providers.http import RegistryPort
from e_workbench.providers.drivers.http.base import HttpDriver
from e_workbench.providers.drivers.http.wires import PypiSimpleWire, PypiWire

SIMPLE_JSON: Final = "application/vnd.pypi.simple.v1+json"


class PypiDriver(HttpDriver, RegistryPort):
    """One PyPI client: release metadata and project status of a package; None when the project does not exist."""

    spec: ClassVar[ProviderSpec] = ProviderSpec(name="pypi", nature=Nature.DRIVER, capability="registry")

    def __init__(self, client: wreq.Client, url: str, user_agent: str) -> None:
        super().__init__(client, url, {"User-Agent": user_agent})

    ##### PRIVATE #####

    async def _package_json[W: msgspec.Struct](
        self, path: str, wire: type[W], accept: str = "application/json"
    ) -> W | None:
        """A JSON document of the index decoded as its wire; None on 404."""
        response = await self._client.get(f"{self._api}{path}", headers=self._headers | {"Accept": accept})
        match response.status.as_int():
            case HTTPStatus.NOT_FOUND:
                return None
            case _:
                response.raise_for_status()
                return msgspec.json.decode(await response.bytes(), type=wire)

    @staticmethod
    def _package_newest(release: PypiWire) -> str:
        """The newest release of any kind, prereleases included; yanked versions only when all are."""
        live = [version for version, files in release.releases.items() if any(not file.yanked for file in files)]
        versions = live or list(release.releases)
        return max(versions, key=Version) if versions else release.info.version

    ############################################################

    ##### PUBLIC #####

    async def package(self, name: str) -> PackageSignal | None:
        """The latest release, its upload time, license, yanked flag and the project's PEP 792 status."""
        try:
            release, simple = await asyncio.gather(
                self._package_json(f"/pypi/{name}/json", PypiWire),
                self._package_json(f"/simple/{name}/", PypiSimpleWire, SIMPLE_JSON),
            )
        except msgspec.ValidationError as error:
            message = f"unexpected PyPI JSON for {name}: {error}"
            raise ValueError(message) from error
        match release:
            case None:
                return None
            case wire:
                info = wire.info
                uploads = [entry.upload_time_iso_8601 for entry in wire.urls]
                marker = simple.project_status if simple else None
                return PackageSignal(
                    name=name,
                    version=info.version,
                    released_at=datetime.fromisoformat(min(uploads)) if uploads else None,
                    status=marker.status if marker else "active",
                    license=info.license_expression or info.license or None,
                    yanked=bool(info.yanked),
                    newest=self._package_newest(wire),
                )
