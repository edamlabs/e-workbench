"""Branch slugs: unsafe runs collapse to one dash, the ends are trimmed."""

import pytest

from e_workbench.ops.pattern.branch import BranchPattern


@pytest.mark.parametrize(
    ("key", "slug"),
    [("deps:advisory:vulnerability:urllib3@1.26.0", "deps-advisory-vulnerability-urllib3-1-26-0"), (":x:", "x")],
    ids=["advisory", "trimmed"],
)
async def test_branch_slug(key: str, slug: str) -> None:
    assert BranchPattern.slug(key) == slug
