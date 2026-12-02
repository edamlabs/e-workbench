"""The site driver on the wire: statuses, page texts, absence as None."""

import pytest
import wreq
from pytest_httpserver import HTTPServer

from e_workbench.providers.drivers.http.site import SiteDriver


@pytest.fixture
def site(client: wreq.Client, base: str) -> SiteDriver:
    return SiteDriver(client, "e-workbench-test")


async def test_status(httpserver: HTTPServer, site: SiteDriver) -> None:
    httpserver.expect_request("/x").respond_with_data("", status=404)
    httpserver.expect_request("/y").respond_with_data("ok")
    assert await site.status(httpserver.url_for("/x")) == 404
    assert await site.status(httpserver.url_for("/y")) == 200


async def test_text(httpserver: HTTPServer, site: SiteDriver) -> None:
    httpserver.expect_request("/page").respond_with_data("hello")
    httpserver.expect_request("/gone").respond_with_data("", status=410)
    assert await site.text(httpserver.url_for("/page")) == "hello"
    assert await site.text(httpserver.url_for("/gone")) is None


async def test_text_server_error(httpserver: HTTPServer, site: SiteDriver) -> None:
    httpserver.expect_request("/boom").respond_with_data("boom", status=500)
    with pytest.raises(wreq.StatusError):
        await site.text(httpserver.url_for("/boom"))


async def test_health(site: SiteDriver) -> None:
    async with site as entered:
        assert await entered.health() is True
