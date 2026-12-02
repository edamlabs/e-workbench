"""models/providers/http: what the HTTP providers exchange — tracker issues and pulls, lockfile packages and advisories, host signals."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum, auto

type Json = str | int | float | bool | Sequence[Json] | Mapping[str, Json] | None


@dataclass(frozen=True, slots=True)
class Issue:
    """An open issue as the tracker returns it.

    The triage fields default to the least-privilege values (an insider's, unlabeled, epoch-old issue):
    a construction that omits them is one the community module never touches, while the tracker always
    supplies the real ones.
    """

    number: int
    title: str
    body: str
    author: str | None = None
    association: str = "MEMBER"
    labels: tuple[str, ...] = ()
    updated: datetime = datetime(1970, 1, 1, tzinfo=UTC)


@dataclass(frozen=True, slots=True)
class CreateIssue:
    """Open a new issue."""

    title: str
    body: str
    labels: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class UpdateIssue:
    """Rewrite an open issue in place."""

    number: int
    title: str
    body: str


@dataclass(frozen=True, slots=True)
class CloseIssue:
    """Close an issue whose incident is over, with the reason."""

    number: int
    comment: str


@dataclass(frozen=True, slots=True)
class PinIssue:
    """Pin an issue to its repository; applying it to a pinned issue changes nothing."""

    number: int


@dataclass(frozen=True, slots=True)
class LabelIssue:
    """Add and remove labels on one issue."""

    number: int
    add: tuple[str, ...] = ()
    remove: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class CommentIssue:
    """Leave one comment on one issue or pull request."""

    number: int
    body: str


type OperationIssue = CreateIssue | UpdateIssue | CloseIssue | PinIssue | LabelIssue | CommentIssue


@dataclass(frozen=True, slots=True)
class Pull:
    """An open pull request as the tracker returns it; `merge_sha` is set once it has merged."""

    number: int
    node: str
    branch: str
    body: str
    automerge: bool
    url: str
    merge_sha: str | None = None


@dataclass(frozen=True, slots=True)
class CreatePull:
    """Open a pull request from a pushed branch, and enable its auto-merge in the same breath."""

    branch: str
    title: str
    body: str


@dataclass(frozen=True, slots=True)
class UpdatePull:
    """Rewrite the body of an open pull request."""

    number: int
    body: str


@dataclass(frozen=True, slots=True)
class AutomergePull:
    """Enable auto-merge on an open pull request that lacks it."""

    node: str


@dataclass(frozen=True, slots=True)
class TriagePull:
    """An open pull request as the community module reads it: who opened it, and how idle it is."""

    number: int
    author: str
    association: str
    labels: tuple[str, ...]
    updated: datetime
    draft: bool


type OperationPull = CreatePull | UpdatePull | AutomergePull


class EcosystemPackage(StrEnum):
    """OSV ecosystem names."""

    PYPI = "PyPI"
    CRATES = "crates.io"


class KindPackage(StrEnum):
    """What an advisory says about a package."""

    VULNERABILITY = auto()
    UNMAINTAINED = auto()


@dataclass(frozen=True, slots=True)
class LockedPackage:
    """One registry package at the exact version a lockfile pins."""

    ecosystem: EcosystemPackage
    name: str
    version: str


@dataclass(frozen=True, slots=True)
class AdvisoryPackage:
    """An advisory affecting a locked package; `fixed` is the first version without it, when one exists."""

    id: str
    package: LockedPackage
    kind: KindPackage
    summary: str
    fixed: str | None


@dataclass(frozen=True, slots=True)
class RepositorySignal:
    """A source repository as its host reports it."""

    slug: str
    archived: bool
    pushed_at: datetime | None
    moved_to: str | None = None


@dataclass(frozen=True, slots=True)
class PackageSignal:
    """The latest release of a package as its registry reports it; `newest` includes prereleases."""

    name: str
    version: str
    released_at: datetime | None
    status: str
    license: str | None
    yanked: bool
    newest: str


@dataclass(frozen=True, slots=True)
class CommitSignal:
    """One commit as its host reports it: the subject line and the moment it landed."""

    subject: str
    committed: datetime
