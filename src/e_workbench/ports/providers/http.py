"""ports/providers/http: what the HTTP providers offer — a code host, a tracker, registries, an advisory database, sites."""

from typing import Protocol, runtime_checkable

from e_workbench.models.providers.http import (
    AdvisoryPackage,
    CommitSignal,
    Issue,
    LockedPackage,
    OperationIssue,
    OperationPull,
    PackageSignal,
    Pull,
    RepositorySignal,
    TriagePull,
)
from e_workbench.ports.providers.base import ProviderPort


@runtime_checkable
class HostPort(ProviderPort, Protocol):
    """A code host: repositories, their files and commits."""

    ##### PUBLIC #####

    async def repository(self, slug: str) -> RepositorySignal | None: ...

    async def file(self, slug: str, path: str) -> str | None: ...

    async def tree(self, slug: str) -> tuple[str, ...]: ...

    async def commit(self, slug: str, sha: str) -> bool: ...

    async def tags(self, slug: str) -> tuple[str, ...]: ...

    async def commits(self, slug: str, since: str) -> tuple[CommitSignal, ...]: ...


@runtime_checkable
class RegistryPort(ProviderPort, Protocol):
    """A package registry: the latest release of a package."""

    async def package(self, name: str) -> PackageSignal | None: ...


@runtime_checkable
class AdvisoryPort(ProviderPort, Protocol):
    """An advisory database: what is known against exact package versions."""

    async def advisories(self, packages: tuple[LockedPackage, ...]) -> tuple[AdvisoryPackage, ...]: ...


@runtime_checkable
class TrackerPort(ProviderPort, Protocol):
    """An issue tracker: open issues by label, one pull request by branch, the operations that change them."""

    ##### PUBLIC #####

    async def issues(self, slug: str, label: str) -> tuple[Issue, ...]: ...

    async def open_issues(self, slug: str) -> tuple[Issue, ...]: ...

    async def pull(self, slug: str, branch: str) -> Pull | None: ...

    async def merged(self, slug: str, branch: str) -> Pull | None: ...

    async def open_pulls(self, slug: str) -> tuple[TriagePull, ...]: ...

    async def apply(self, slug: str, operation: OperationIssue | OperationPull) -> None: ...


@runtime_checkable
class SitePort(ProviderPort, Protocol):
    """A deployed site: the status of one URL, and one page's text."""

    async def status(self, url: str) -> int: ...

    async def text(self, url: str) -> str | None: ...
