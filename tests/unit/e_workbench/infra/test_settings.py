"""Settings: the token is read from the three variables the fleet's environments set."""

import pytest

from e_workbench.infra.settings import Settings


@pytest.mark.parametrize(
    "variable", ["E_WORKBENCH_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN"], ids=["own", "gh", "actions"]
)
async def test_settings_token(monkeypatch: pytest.MonkeyPatch, variable: str) -> None:
    monkeypatch.setenv(variable, "t0ken")
    token = Settings().GITHUB_TOKEN
    assert token is not None
    assert token.get_secret_value() == "t0ken"
