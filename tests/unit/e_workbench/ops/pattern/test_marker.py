"""The escalation marker: written into a body, read back from it."""

import pytest

from e_workbench.ops.pattern.marker import MarkerPattern


@pytest.mark.parametrize("key", ["deps:dep:archived", "security:pin:a/b@" + "c" * 40])
async def test_marker_roundtrip(key: str) -> None:
    assert MarkerPattern.read(f"head\n{MarkerPattern.render(key)}\ntail") == key


async def test_marker_absent() -> None:
    assert MarkerPattern.read("no marker here") is None
