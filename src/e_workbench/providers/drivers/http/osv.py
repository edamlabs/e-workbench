"""OSV: advisories against exact package versions, RustSec's unmaintained notices included."""

import asyncio
from itertools import batched
from typing import ClassVar, Final

import msgspec
import wreq
from packaging.version import InvalidVersion, Version

from e_workbench.models.providers.base import Nature, ProviderSpec
from e_workbench.models.providers.http import AdvisoryPackage, KindPackage, LockedPackage
from e_workbench.ports.providers.http import AdvisoryPort
from e_workbench.providers.drivers.http.base import HttpDriver
from e_workbench.providers.drivers.http.wires import OsvBatchWire, OsvDetailWire, OsvRangeWire

BATCH: Final = 1000


class OsvDriver(HttpDriver, AdvisoryPort):
    """One OSV client: a batch query for ids, then one detail fetch per distinct advisory."""

    spec: ClassVar[ProviderSpec] = ProviderSpec(name="osv", nature=Nature.DRIVER, capability="advisory")

    def __init__(self, client: wreq.Client, api: str, user_agent: str, concurrency: int = 8) -> None:
        super().__init__(client, api, {"User-Agent": user_agent})
        self._limit = asyncio.Semaphore(concurrency)

    ##### PRIVATE #####

    async def _advisories_chunk(self, chunk: tuple[LockedPackage, ...]) -> list[tuple[LockedPackage, str]]:
        """`(package, advisory id)` for one querybatch of at most BATCH packages."""
        queries = [{"package": {"name": p.name, "ecosystem": p.ecosystem}, "version": p.version} for p in chunk]
        response = await self._client.post(f"{self._api}/querybatch", headers=self._headers, json={"queries": queries})
        response.raise_for_status()
        results = msgspec.json.decode(await response.bytes(), type=OsvBatchWire).results
        return [(package, vuln.id) for package, result in zip(chunk, results, strict=True) for vuln in result.vulns]

    async def _advisories_detail(self, advisory_id: str) -> OsvDetailWire:
        """One advisory fetched in full, bounded by the driver's concurrency."""
        async with self._limit:
            response = await self._client.get(f"{self._api}/vulns/{advisory_id}", headers=self._headers)
            response.raise_for_status()
            return msgspec.json.decode(await response.bytes(), type=OsvDetailWire)

    @staticmethod
    def _advisories_version(text: str) -> Version | None:
        """An OSV version as comparable; semver's `-0` (lowest prerelease) is the version itself; None if unparsable."""
        try:
            return Version(text.removesuffix("-0"))
        except InvalidVersion:
            return None

    @staticmethod
    def _advisories_intervals(span: OsvRangeWire) -> list[tuple[str, str]]:
        """The closed `(introduced, fixed)` intervals of one OSV range; a trailing `introduced` is open, unfixed."""
        events = [(kind, value) for event in span.events for kind, value in event.items()]
        return [
            (start, end)
            for (opened, start), (closed, end) in zip(events[::2], events[1::2], strict=False)
            if (opened, closed) == ("introduced", "fixed")
        ]

    @staticmethod
    def _advisories_fixed(locked: str, spans: list[OsvRangeWire]) -> str | None:
        """The fix of the interval `introduced <= locked < fixed` that holds the locked version, None if unfixed.

        OSV ranges alternate `introduced` and `fixed` events, one interval per release branch; the fix of another
        branch is not a fix for this one. An unparsable locked version falls back to the first fix listed.
        """
        intervals = [interval for span in spans for interval in OsvDriver._advisories_intervals(span)]
        match OsvDriver._advisories_version(locked):
            case None:
                return next((end for _, end in intervals), None)
            case version:
                return next(
                    (
                        end
                        for start, end in intervals
                        if (low := OsvDriver._advisories_version(start)) is not None
                        and (high := OsvDriver._advisories_version(end)) is not None
                        and low <= version < high
                    ),
                    None,
                )

    @staticmethod
    def _advisories_build(package: LockedPackage, detail: OsvDetailWire) -> AdvisoryPackage:
        """The advisory as it concerns one package: its kind, summary and the fix of the locked version's branch."""
        affected = [
            entry
            for entry in detail.affected
            if (entry.package.name, entry.package.ecosystem) == (package.name, package.ecosystem)
        ]
        informational = {
            entry.database_specific.informational if entry.database_specific else None for entry in affected
        }
        fixed = OsvDriver._advisories_fixed(package.version, [span for entry in affected for span in entry.ranges])
        return AdvisoryPackage(
            id=detail.id,
            package=package,
            kind=KindPackage.UNMAINTAINED if "unmaintained" in informational else KindPackage.VULNERABILITY,
            summary=detail.summary or (detail.details or "")[:160] or detail.id,
            fixed=fixed,
        )

    ############################################################

    ##### PUBLIC #####

    async def advisories(self, packages: tuple[LockedPackage, ...]) -> tuple[AdvisoryPackage, ...]:
        """Every live advisory against the given package versions; withdrawn ones are dropped."""
        chunks = await asyncio.gather(
            *(self._advisories_chunk(chunk) for chunk in batched(packages, BATCH, strict=False))
        )
        pairs = [pair for chunk in chunks for pair in chunk]
        ids = tuple(dict.fromkeys(advisory_id for _, advisory_id in pairs))
        details = dict(zip(ids, await asyncio.gather(*(self._advisories_detail(i) for i in ids)), strict=True))
        return tuple(
            self._advisories_build(package, details[advisory_id])
            for package, advisory_id in pairs
            if not details[advisory_id].withdrawn
        )
