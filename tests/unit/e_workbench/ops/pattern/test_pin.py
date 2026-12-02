"""Workflow pins: an action locked to a full commit SHA."""

from e_workbench.ops.pattern.pin import PinPattern

SHA = "a" * 40


async def test_pin_findall() -> None:
    text = f"- uses: actions/checkout@{SHA}\n- uses: owner/repo/sub/path@{SHA}\n- uses: actions/cache@v4\n"
    assert PinPattern.findall(text) == [("actions/checkout", SHA), ("owner/repo", SHA)]
