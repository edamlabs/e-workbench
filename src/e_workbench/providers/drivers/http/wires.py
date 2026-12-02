"""providers/drivers/http/wires: the JSON each API answers, decoded once at the border into typed Structs."""

from collections.abc import Mapping

import msgspec


class Wire(msgspec.Struct, frozen=True):
    """Base of every wire: the API's own fields only, the rest of the document is ignored."""


##### CRATES #####


class CrateWire(Wire, frozen=True):
    """The crate block of a crates.io answer."""

    newest_version: str
    max_stable_version: str | None = None


class CrateVersionWire(Wire, frozen=True):
    """One published version of a crate."""

    num: str
    created_at: str
    yanked: bool
    license: str | None = None


class CratesWire(Wire, frozen=True):
    """`/crates/<name>`: the crate and every version."""

    crate: CrateWire
    versions: tuple[CrateVersionWire, ...]


##### PYPI #####


class PypiInfoWire(Wire, frozen=True):
    """The `info` block of a PyPI release document."""

    version: str
    license_expression: str | None = None
    license: str | None = None
    yanked: bool | None = None


class PypiFileWire(Wire, frozen=True):
    """One file of the latest release: its upload time."""

    upload_time_iso_8601: str


class PypiReleaseFileWire(Wire, frozen=True):
    """One file of any release: whether it is yanked."""

    yanked: bool | None = None


class PypiWire(Wire, frozen=True):
    """`/pypi/<name>/json`: the latest release and the files of every release."""

    info: PypiInfoWire
    urls: tuple[PypiFileWire, ...]
    releases: Mapping[str, tuple[PypiReleaseFileWire, ...]] = msgspec.field(default_factory=dict)


class PypiStatusWire(Wire, frozen=True):
    """The PEP 792 project status marker."""

    status: str = "active"


class PypiSimpleWire(Wire, frozen=True):
    """`/simple/<name>/` as JSON: the project status marker, when the index carries one."""

    project_status: PypiStatusWire | None = msgspec.field(name="project-status", default=None)


##### OSV #####


class OsvIdWire(Wire, frozen=True):
    """One advisory id of a batch answer."""

    id: str


class OsvResultWire(Wire, frozen=True):
    """The advisories found against one queried package."""

    vulns: tuple[OsvIdWire, ...] = ()


class OsvBatchWire(Wire, frozen=True):
    """`/querybatch`: one result per query, in order."""

    results: tuple[OsvResultWire, ...]


class OsvPackageWire(Wire, frozen=True):
    """The package an advisory concerns."""

    name: str | None = None
    ecosystem: str | None = None


class OsvRangeWire(Wire, frozen=True):
    """One range of an advisory: events such as `{"introduced": "0"}` then `{"fixed": "1.2"}`."""

    events: tuple[Mapping[str, str], ...] = ()


class OsvDatabaseWire(Wire, frozen=True):
    """The database-specific block: RustSec marks an unmaintained notice as informational."""

    informational: str | None = None


class OsvAffectedWire(Wire, frozen=True):
    """One affected package of an advisory, with its ranges."""

    package: OsvPackageWire = OsvPackageWire()
    ranges: tuple[OsvRangeWire, ...] = ()
    database_specific: OsvDatabaseWire | None = None


class OsvDetailWire(Wire, frozen=True):
    """`/vulns/<id>`: one advisory."""

    id: str
    summary: str | None = None
    details: str | None = None
    withdrawn: str | None = None
    affected: tuple[OsvAffectedWire, ...] = ()


##### GITHUB #####


class GithubUserWire(Wire, frozen=True):
    """The author of an issue or a pull request."""

    login: str


class GithubLabelWire(Wire, frozen=True):
    """One label."""

    name: str


class GithubRepositoryWire(Wire, frozen=True):
    """`/repos/<slug>`: the canonical name, archive flag, last push and default branch."""

    full_name: str
    archived: bool
    pushed_at: str | None = None
    default_branch: str | None = None


class GithubBranchWire(Wire, frozen=True):
    """The default branch of a repository."""

    default_branch: str


class GithubEntryWire(Wire, frozen=True):
    """One entry of a git tree."""

    path: str
    type: str


class GithubTreeWire(Wire, frozen=True):
    """`/git/trees/HEAD`: every entry."""

    tree: tuple[GithubEntryWire, ...]


class GithubRefWire(Wire, frozen=True):
    """One matching ref."""

    ref: str


class GithubCommitterWire(Wire, frozen=True):
    """The committer of a commit: when."""

    date: str


class GithubCommitBodyWire(Wire, frozen=True):
    """The commit itself: its message and committer."""

    message: str
    committer: GithubCommitterWire


class GithubCommitWire(Wire, frozen=True):
    """One commit of a comparison."""

    commit: GithubCommitBodyWire


class GithubCompareWire(Wire, frozen=True):
    """`/compare/<a>...HEAD`: the commits between."""

    commits: tuple[GithubCommitWire, ...] = ()


class GithubMarkWire(Wire, frozen=True):
    """What tells a pull request from an issue in an issues listing: only a pull request has this key."""

    pull_request: Mapping[str, msgspec.Raw] | None = None


class GithubIssueWire(Wire, frozen=True):
    """One issue of an issues listing."""

    number: int
    title: str
    user: GithubUserWire
    author_association: str
    labels: tuple[GithubLabelWire, ...]
    updated_at: str
    body: str | None = None


class GithubHeadWire(Wire, frozen=True):
    """The head of a pull request: its branch."""

    ref: str


class GithubPullWire(Wire, frozen=True):
    """One pull request as the pulls listing returns it, for the operations that carry it."""

    number: int
    node_id: str
    head: GithubHeadWire
    html_url: str
    body: str | None = None
    auto_merge: Mapping[str, msgspec.Raw] | None = None
    merge_commit_sha: str | None = None
    merged_at: str | None = None


class GithubTriageWire(Wire, frozen=True):
    """One pull request as the pulls listing returns it, for the community triage."""

    number: int
    user: GithubUserWire
    author_association: str
    labels: tuple[GithubLabelWire, ...]
    updated_at: str
    draft: bool


class GithubNodeWire(Wire, frozen=True):
    """A created pull request: its GraphQL node id."""

    node_id: str


class GithubErrorWire(Wire, frozen=True):
    """One GraphQL error."""

    message: str


class GithubGraphqlWire(Wire, frozen=True):
    """A GraphQL answer: GitHub reports errors in a 200, beside data that may be null; the data stays raw until read."""

    data: msgspec.Raw = msgspec.Raw(b"null")
    errors: tuple[GithubErrorWire, ...] | None = None


class GithubIssueIdWire(Wire, frozen=True):
    """An issue's GraphQL id."""

    id: str


class GithubPinnedIssueWire(Wire, frozen=True):
    """The number of a pinned issue."""

    number: int


class GithubPinnedNodeWire(Wire, frozen=True):
    """One pinned issue of a repository."""

    issue: GithubPinnedIssueWire


class GithubPinnedWire(Wire, frozen=True):
    """The pinned issues of a repository."""

    nodes: tuple[GithubPinnedNodeWire, ...]


class GithubPinRepositoryWire(Wire, frozen=True, rename={"pinned_issues": "pinnedIssues"}):
    """The repository block of the pin query: the issue asked for and what is pinned."""

    issue: GithubIssueIdWire | None
    pinned_issues: GithubPinnedWire


class GithubPinWire(Wire, frozen=True):
    """The data of the pin query."""

    repository: GithubPinRepositoryWire
