"""ports/providers/compute: what the compute providers offer — a checkout where tools run and verified changes push."""

from typing import Protocol, runtime_checkable

from e_workbench.models.providers.compute import RunOutcome
from e_workbench.ports.providers.base import ProviderPort


@runtime_checkable
class WorkspacePort(ProviderPort, Protocol):
    """A checkout of the target repository: tools run in it, verified changes commit and push."""

    ##### PUBLIC #####

    async def checkout(self, slug: str) -> None: ...

    async def run(self, argv: tuple[str, ...]) -> RunOutcome: ...

    async def read(self, path: str) -> str | None: ...

    async def write(self, path: str, text: str) -> None: ...

    async def commit(self, branch: str, message: str) -> bool: ...

    async def push(self, branch: str) -> None: ...

    async def tag(self, name: str, rev: str) -> None: ...

    async def restore(self) -> None: ...
