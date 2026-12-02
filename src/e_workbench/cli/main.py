"""The e-workbench entry point: configure logging once, then dispatch the command."""

import sys

from e_workbench.cli.app import build
from e_workbench.infra.logger import ConfigLogger
from e_workbench.infra.settings import settings as st


def main() -> None:
    """Entry point: configure logging once, then dispatch the command."""
    ConfigLogger.setup(st.ENV, st.LOG_LEVEL)
    build()(sys.argv[1:])
