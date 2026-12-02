"""The crates.io driver on the wire."""

import pytest
from pytest_httpserver import HTTPServer

from e_workbench.providers.drivers.http.crates import CratesDriver


@pytest.mark.parametrize(
    ("stable", "version"), [("0.30.1", "0.30.1"), (None, "0.31.0-rc1")], ids=["stable", "prerelease-only"]
)
async def test_crates_package(httpserver: HTTPServer, crates: CratesDriver, stable: str | None, version: str) -> None:
    httpserver.expect_request("/crates/pyo3", headers={"User-Agent": "e-workbench-test"}).respond_with_json(
        {
            "crate": {"max_stable_version": stable, "newest_version": "0.31.0-rc1"},
            "versions": [
                {"num": "0.31.0-rc1", "created_at": "2026-10-20T00:00:00Z", "yanked": True, "license": "MIT"},
                {
                    "num": "0.30.1",
                    "created_at": "2026-10-14T21:19:37Z",
                    "yanked": False,
                    "license": "MIT OR Apache-2.0",
                },
            ],
        }
    )
    signal = await crates.package("pyo3")
    assert signal is not None
    assert (signal.version, signal.status) == (version, "active")


async def test_crates_absent(httpserver: HTTPServer, crates: CratesDriver) -> None:
    httpserver.expect_request("/crates/x").respond_with_data("", status=404)
    assert await crates.package("x") is None
