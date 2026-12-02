"""GitHub REST: the code host (repositories, files, commits) and the tracker (issues) of the fleet."""

import asyncio
from collections.abc import Buffer
from datetime import datetime
from http import HTTPStatus
from typing import ClassVar, Final, assert_never
from urllib.parse import quote

import msgspec
import wreq

from e_workbench.models.providers.base import Nature, ProviderSpec
from e_workbench.models.providers.http import (
    AutomergePull,
    CloseIssue,
    CommentIssue,
    CommitSignal,
    CreateIssue,
    CreatePull,
    Issue,
    Json,
    LabelIssue,
    OperationIssue,
    OperationPull,
    PinIssue,
    Pull,
    RepositorySignal,
    TriagePull,
    UpdateIssue,
    UpdatePull,
)
from e_workbench.ports.providers.http import HostPort, TrackerPort
from e_workbench.providers.drivers.http.base import HttpDriver
from e_workbench.providers.drivers.http.wires import (
    GithubBranchWire,
    GithubCompareWire,
    GithubGraphqlWire,
    GithubIssueWire,
    GithubMarkWire,
    GithubNodeWire,
    GithubPinWire,
    GithubPullWire,
    GithubRefWire,
    GithubRepositoryWire,
    GithubTreeWire,
    GithubTriageWire,
)

API_VERSION: Final = "2022-11-28"
JSON: Final = "application/vnd.github+json"
RAW: Final = "application/vnd.github.raw+json"
ABSENT: Final = frozenset({HTTPStatus.NOT_FOUND, HTTPStatus.UNPROCESSABLE_ENTITY})
### A merged act PR is a squash: the branch is e-workbench's, its one commit is the whole change.
AUTOMERGE: Final = (
    "mutation($node: ID!) {"
    " enablePullRequestAutoMerge(input: {pullRequestId: $node, mergeMethod: SQUASH}) { clientMutationId }"
    " }"
)
### Pinning lives only in GraphQL; a repository holds at most three pinned issues.
PINNED: Final = (
    "query($owner: String!, $name: String!, $number: Int!) {"
    " repository(owner: $owner, name: $name) {"
    " issue(number: $number) { id }"
    " pinnedIssues(first: 3) { nodes { issue { number } } }"
    " } }"
)
PIN: Final = "mutation($id: ID!) { pinIssue(input: {issueId: $id}) { issue { number } } }"
### A renamed or transferred repository answers 301/307 with its new API location; followed once.
MOVED: Final = frozenset(
    {HTTPStatus.MOVED_PERMANENTLY, HTTPStatus.FOUND, HTTPStatus.TEMPORARY_REDIRECT, HTTPStatus.PERMANENT_REDIRECT}
)
### GitHub intermittently answers an issue listing with an empty 200 (measured: 2 in 16 reads); reads are united.
LISTING_READS: Final = 3


class GithubDriver(HttpDriver, HostPort, TrackerPort):
    """One GitHub API client: authenticated when a token is given, 404 read as absence, any other error raised."""

    spec: ClassVar[ProviderSpec] = ProviderSpec(name="github", nature=Nature.DRIVER, capability="host")

    def __init__(self, client: wreq.Client, api: str, token: str | None, user_agent: str) -> None:
        super().__init__(
            client,
            api,
            {"X-GitHub-Api-Version": API_VERSION, "User-Agent": user_agent}
            | ({"Authorization": f"Bearer {token}"} if token else {}),
        )

    ##### PRIVATE #####

    async def _common_get(self, path: str, accept: str = JSON) -> wreq.Response | None:
        """GET an API path; None when the resource does not exist."""
        return await self._common_fetch(f"{self._api}{path}", accept, follow=True)

    async def _common_fetch(self, url: str, accept: str, *, follow: bool) -> wreq.Response | None:
        """GET a URL, following one redirect of a moved repository; None on absence, any other error raised."""
        response = await self._client.get(url, headers=self._headers | {"Accept": accept})
        match response.status.as_int(), response.headers.get("location"):
            case status, _ if status in ABSENT:
                return None
            case status, location if status in MOVED and follow and location is not None:
                return await self._common_fetch(bytes(location).decode(), accept, follow=False)
            case status, _ if status in MOVED:
                message = f"GitHub redirected twice from {url}: a moved repository is followed once"
                raise ValueError(message)
            case _:
                response.raise_for_status()
                return response

    async def _common_send(self, method: wreq.Method, path: str, payload: Json) -> wreq.Response:
        """A write to the API; any non-2xx raises."""
        response = await self._client.request(
            method, f"{self._api}{path}", headers=self._headers | {"Accept": JSON}, json=payload
        )
        response.raise_for_status()
        return response

    async def _common_graphql[D](self, query: str, variables: Json, data: type[D]) -> D:
        """One GraphQL call decoded as its data; GitHub answers errors in a 200, so the errors array is the failure."""
        response = await self._client.post(
            f"{self._api}/graphql", headers=self._headers, json={"query": query, "variables": variables}
        )
        response.raise_for_status()
        payload = msgspec.json.decode(await response.bytes(), type=GithubGraphqlWire)
        match payload.errors:
            case [first, *_]:
                message = f"GitHub GraphQL: {first.message}"
                raise ValueError(message)
            case _:
                return msgspec.json.decode(payload.data, type=data)

    @staticmethod
    def _common_moment(value: str | None) -> datetime | None:
        """A timestamp as GitHub writes it; None when it has none."""
        return datetime.fromisoformat(value) if value else None

    @staticmethod
    def _common_pull(item: GithubPullWire) -> Pull:
        """The engine's pull request out of one listing item."""
        return Pull(
            number=item.number,
            node=item.node_id,
            branch=item.head.ref,
            body=item.body or "",
            automerge=item.auto_merge is not None,
            url=item.html_url,
            merge_sha=item.merge_commit_sha,
        )

    async def _apply_automerge(self, node: str) -> None:
        """Squash auto-merge on one pull request: it merges itself when every required check passes."""
        await self._common_graphql(AUTOMERGE, {"node": node}, msgspec.Raw)

    async def _apply_base(self, slug: str) -> str:
        """The base of a new pull request: REST demands it, and the default branch is the only honest answer."""
        match await self._common_get(f"/repos/{slug}"):
            case None:
                message = f"cannot open a pull request: repository {slug} not found"
                raise ValueError(message)
            case response:
                return msgspec.json.decode(await response.bytes(), type=GithubBranchWire).default_branch

    async def _apply_pin(self, slug: str, number: int) -> None:
        """Pin one issue, unless it already is: the pinned state lives only in GraphQL."""
        owner, name = slug.split("/", 1)
        data = await self._common_graphql(PINNED, {"owner": owner, "name": name, "number": number}, GithubPinWire)
        match data.repository.issue:
            case None:
                message = f"cannot pin: issue {slug}#{number} not found"
                raise ValueError(message)
            case issue:
                pinned = frozenset(node.issue.number for node in data.repository.pinned_issues.nodes)
                match number in pinned:
                    case True:
                        return
                    case _:
                        await self._common_graphql(PIN, {"id": issue.id}, msgspec.Raw)

    @staticmethod
    def _common_issue(item: GithubIssueWire) -> Issue:
        """The engine's issue out of one listing item."""
        return Issue(
            number=item.number,
            title=item.title,
            body=item.body or "",
            author=item.user.login,
            association=item.author_association,
            labels=tuple(label.name for label in item.labels),
            updated=datetime.fromisoformat(item.updated_at),
        )

    @staticmethod
    def _common_issues(body: Buffer) -> tuple[Issue, ...]:
        """The issues of a listing, pull requests excluded."""
        items = msgspec.json.decode(body, type=list[msgspec.Raw])
        return tuple(
            GithubDriver._common_issue(msgspec.json.decode(item, type=GithubIssueWire))
            for item in items
            if msgspec.json.decode(item, type=GithubMarkWire).pull_request is None
        )

    @staticmethod
    def _open_pulls_build(item: GithubTriageWire) -> TriagePull:
        """The engine's triage pull out of one listing item."""
        return TriagePull(
            number=item.number,
            author=item.user.login,
            association=item.author_association,
            labels=tuple(label.name for label in item.labels),
            updated=datetime.fromisoformat(item.updated_at),
            draft=item.draft,
        )

    async def _issues_page(self, slug: str, label: str) -> tuple[Issue, ...]:
        """One read of the open issues carrying a label, pull requests excluded."""
        match await self._common_get(f"/repos/{slug}/issues?labels={quote(label)}&state=open&per_page=100"):
            case None:
                return ()
            case response:
                return self._common_issues(await response.bytes())

    ############################################################

    ##### PUBLIC #####

    async def repository(self, slug: str) -> RepositorySignal | None:
        """Archived flag and last push of a repository; None when it does not exist."""
        match await self._common_get(f"/repos/{slug}"):
            case None:
                return None
            case response:
                data = msgspec.json.decode(await response.bytes(), type=GithubRepositoryWire)
                moved = data.full_name if data.full_name.lower() != slug.lower() else None
                return RepositorySignal(slug, data.archived, self._common_moment(data.pushed_at), moved)

    async def file(self, slug: str, path: str) -> str | None:
        """Raw content of a file on the default branch; None when absent."""
        match await self._common_get(f"/repos/{slug}/contents/{quote(path)}", RAW):
            case None:
                return None
            case response:
                return await response.text()

    async def tree(self, slug: str) -> tuple[str, ...]:
        """Every file path of the default branch, in one recursive git-tree call; empty for an unknown repository."""
        match await self._common_get(f"/repos/{slug}/git/trees/HEAD?recursive=1"):
            case None:
                return ()
            case response:
                tree = msgspec.json.decode(await response.bytes(), type=GithubTreeWire).tree
                return tuple(entry.path for entry in tree if entry.type == "blob")

    async def commit(self, slug: str, sha: str) -> bool:
        """Whether a commit exists in a repository."""
        return await self._common_get(f"/repos/{slug}/commits/{sha}") is not None

    async def tags(self, slug: str) -> tuple[str, ...]:
        """Every `v*` tag of a repository; empty for an unknown repository."""
        match await self._common_get(f"/repos/{slug}/git/matching-refs/tags/v?per_page=100"):
            case None:
                return ()
            case response:
                refs = msgspec.json.decode(await response.bytes(), type=list[GithubRefWire])
                return tuple(ref.ref.removeprefix("refs/tags/") for ref in refs)

    async def commits(self, slug: str, since: str) -> tuple[CommitSignal, ...]:
        """The commits between a reference and HEAD, oldest first; empty when the reference is HEAD."""
        match await self._common_get(f"/repos/{slug}/compare/{quote(since, safe='')}...HEAD"):
            case None:
                return ()
            case response:
                compare = msgspec.json.decode(await response.bytes(), type=GithubCompareWire)
                return tuple(
                    CommitSignal(
                        item.commit.message.split("\n", 1)[0], datetime.fromisoformat(item.commit.committer.date)
                    )
                    for item in compare.commits
                )

    async def open_issues(self, slug: str) -> tuple[Issue, ...]:
        """Every open issue of a repository, pull requests excluded."""
        match await self._common_get(f"/repos/{slug}/issues?state=open&per_page=100"):
            case None:
                return ()
            case response:
                return self._common_issues(await response.bytes())

    async def open_pulls(self, slug: str) -> tuple[TriagePull, ...]:
        """Every open pull request of a repository, drafts included."""
        match await self._common_get(f"/repos/{slug}/pulls?state=open&per_page=100"):
            case None:
                return ()
            case response:
                items = msgspec.json.decode(await response.bytes(), type=list[GithubTriageWire])
                return tuple(self._open_pulls_build(item) for item in items)

    async def issues(self, slug: str, label: str) -> tuple[Issue, ...]:
        """Open issues carrying a label, by number: the union of LISTING_READS reads, never one empty answer."""
        pages = [await self._issues_page(slug, label) for _ in range(LISTING_READS)]
        return tuple(sorted({issue.number: issue for page in pages for issue in page}.values(), key=lambda i: i.number))

    async def pull(self, slug: str, branch: str) -> Pull | None:
        """The open pull request of one head branch; None when the branch has no open pull request."""
        owner = slug.split("/", 1)[0]
        match await self._common_get(f"/repos/{slug}/pulls?state=open&head={quote(f'{owner}:{branch}', safe=':/')}"):
            case None:
                return None
            case response:
                items = msgspec.json.decode(await response.bytes(), type=list[GithubPullWire])
                return next((self._common_pull(item) for item in items), None)

    async def merged(self, slug: str, branch: str) -> Pull | None:
        """The merged pull request of one head branch, its merge commit included; None when it never merged."""
        owner = slug.split("/", 1)[0]
        match await self._common_get(f"/repos/{slug}/pulls?state=closed&head={quote(f'{owner}:{branch}', safe=':/')}"):
            case None:
                return None
            case response:
                items = msgspec.json.decode(await response.bytes(), type=list[GithubPullWire])
                return next((self._common_pull(item) for item in items if item.merged_at), None)

    async def apply(self, slug: str, operation: OperationIssue | OperationPull) -> None:
        """Carry out one planned tracker operation."""
        match operation:
            case CreateIssue(title=title, body=body, labels=labels):
                await self._common_send(
                    wreq.Method.POST, f"/repos/{slug}/issues", {"title": title, "body": body, "labels": list(labels)}
                )
            case UpdateIssue(number=number, title=title, body=body):
                await self._common_send(
                    wreq.Method.PATCH, f"/repos/{slug}/issues/{number}", {"title": title, "body": body}
                )
            case CloseIssue(number=number, comment=comment):
                await self._common_send(wreq.Method.POST, f"/repos/{slug}/issues/{number}/comments", {"body": comment})
                await self._common_send(
                    wreq.Method.PATCH,
                    f"/repos/{slug}/issues/{number}",
                    {"state": "closed", "state_reason": "completed"},
                )
            case PinIssue(number=number):
                await self._apply_pin(slug, number)
            case LabelIssue(number=number, add=add, remove=remove):
                match add:
                    case ():
                        pass
                    case labels:
                        await self._common_send(
                            wreq.Method.POST, f"/repos/{slug}/issues/{number}/labels", {"labels": list(labels)}
                        )
                await asyncio.gather(
                    *(
                        self._common_send(wreq.Method.DELETE, f"/repos/{slug}/issues/{number}/labels/{quote(name)}", {})
                        for name in remove
                    )
                )
            case CommentIssue(number=number, body=body):
                await self._common_send(wreq.Method.POST, f"/repos/{slug}/issues/{number}/comments", {"body": body})
            case CreatePull(branch=branch, title=title, body=body):
                response = await self._common_send(
                    wreq.Method.POST,
                    f"/repos/{slug}/pulls",
                    {"title": title, "head": branch, "base": await self._apply_base(slug), "body": body},
                )
                await self._apply_automerge(msgspec.json.decode(await response.bytes(), type=GithubNodeWire).node_id)
            case UpdatePull(number=number, body=body):
                await self._common_send(wreq.Method.PATCH, f"/repos/{slug}/pulls/{number}", {"body": body})
            case AutomergePull(node=node):
                await self._apply_automerge(node)
            case unreachable:
                assert_never(unreachable)
