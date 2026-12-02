"""Logging: events on stderr, flat in DEV, JSON in PROD, filtered below the level."""

import pytest
import structlog

from e_workbench.infra.logger import ConfigLogger
from e_workbench.models.infra import EnvSettings


@pytest.mark.parametrize("env", list(EnvSettings), ids=[str(e) for e in EnvSettings])
async def test_setup_logger(env: EnvSettings, capsys: pytest.CaptureFixture[str]) -> None:
    ConfigLogger.setup(env, "info")
    structlog.get_logger().info("probe_event", answer=42)
    structlog.get_logger().debug("filtered_event")
    err = capsys.readouterr().err
    assert "probe_event" in err
    assert "filtered_event" not in err
    structlog.reset_defaults()
