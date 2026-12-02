"""The lifecycle every HTTP driver shares: entered and left without a resource of its own, healthy while the API answers."""

import pytest
from pytest_httpserver import HTTPServer

from e_workbench.providers.drivers.http.base import HttpDriver


@pytest.mark.parametrize("name", ["github", "osv", "pypi", "crates"])
async def test_lifecycle(request: pytest.FixtureRequest, name: str) -> None:
    driver: HttpDriver = request.getfixturevalue(name)
    async with driver as entered:
        assert entered is driver


@pytest.mark.parametrize(("status", "healthy"), [(200, True), (404, True), (503, False)], ids=["ok", "no-root", "down"])
@pytest.mark.parametrize("name", ["github", "osv", "pypi", "crates"])
async def test_health(
    request: pytest.FixtureRequest, httpserver: HTTPServer, name: str, status: int, healthy: bool
) -> None:
    driver: HttpDriver = request.getfixturevalue(name)
    httpserver.expect_request("/").respond_with_data("", status=status)
    assert await driver.health() is healthy
