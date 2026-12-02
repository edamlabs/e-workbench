"""cli/app: the command line's tree, built by one function: every command is registered here."""

from cyclopts import App

from e_workbench.cli.commands.fleet import fleet
from e_workbench.cli.commands.run import run


def build() -> App:
    """The e-workbench app with its commands."""
    app = App(name="e-workbench", help="Self-maintenance engine of EDamLabs projects.")
    app.command(fleet)
    app.command(run)
    return app
