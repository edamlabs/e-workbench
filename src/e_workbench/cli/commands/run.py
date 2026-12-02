"""`e-workbench run <project>`: run the project's modules, show the verdicts, optionally publish them."""

import asyncio
from collections import deque
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType
from typing import Final

import msgspec
from rich.console import Console
from rich.table import Table

from e_workbench.cli.lifespan import RuntimeLifespan, lifespan
from e_workbench.infra.logger import logger
from e_workbench.infra.settings import settings as st
from e_workbench.logic.dashboard.status import DASHBOARD_LABEL, ESCALATION_LABEL, StatusDashboard
from e_workbench.logic.modules.ports import ModulePort
from e_workbench.logic.modules.supply.act import ActStage
from e_workbench.logic.modules.supply.deps import DepsModule
from e_workbench.logic.modules.supply.security import SecurityModule
from e_workbench.logic.modules.supply.upstream import UpstreamModule
from e_workbench.logic.modules.upkeep.community.module import CommunityModule
from e_workbench.logic.modules.upkeep.community.stage import CommunityStage
from e_workbench.logic.modules.upkeep.docs import DocsModule
from e_workbench.logic.modules.upkeep.drift.module import DriftModule
from e_workbench.logic.modules.upkeep.release import ReleaseModule, ReleaseStage
from e_workbench.models.providers.http import OperationIssue
from e_workbench.models.shared.fleet import Fleet, ModuleFleet
from e_workbench.models.shared.report import Report

MODULES: Final[Mapping[ModuleFleet, Callable[[RuntimeLifespan, datetime], ModulePort]]] = MappingProxyType(
    {
        ModuleFleet.DEPS: lambda rt, now: DepsModule(rt.github, rt.registries, rt.advisories, now, st.CONCURRENCY),
        ModuleFleet.SECURITY: lambda rt, now: SecurityModule(rt.github, now, st.CONCURRENCY),
        ModuleFleet.DRIFT: lambda rt, now: DriftModule(rt.github, now),
        ModuleFleet.RELEASE: lambda rt, now: ReleaseModule(rt.github, rt.github, now),
        ModuleFleet.UPSTREAM: lambda rt, now: UpstreamModule(rt.github, rt.registries, now),
        ModuleFleet.DOCS: lambda rt, now: DocsModule(rt.github, rt.site, rt.workspace, now, concurrency=st.CONCURRENCY),
        ModuleFleet.COMMUNITY: lambda rt, now: CommunityModule(rt.github, now),
    }
)


class RunCommand:
    """One run of the enabled modules: concurrently, then the stages over their reports, then the dashboard."""

    ##### PRIVATE #####

    @staticmethod
    def _report_table(reports: tuple[Report, ...]) -> Table:
        """The verdicts as a terminal table, most severe first."""
        table = Table("module", "verdict", "subject", "check", "detail", title=reports[0].repo if reports else None)
        rows = sorted(
            ((r.module, f) for r in reports for f in r.findings), key=lambda row: (-row[1].verdict.rank, row[0])
        )
        deque((table.add_row(module, str(f.verdict), f.subject, f.check, f.detail) for module, f in rows), maxlen=0)
        return table

    @staticmethod
    async def _execute_stages(
        rt: RuntimeLifespan,
        fleet: Fleet,
        reports: tuple[Report, ...],
        *,
        act: bool,
        release: bool,
        publish: bool,
        now: datetime,
    ) -> tuple[Report, ...]:
        """The stages that carry out the reports' act findings: act, release and community, each over its own."""
        acted = [
            (await ActStage(rt.workspace, rt.advisories, rt.github, publish=publish).run(fleet, report))
            if act and report.module == ModuleFleet.DEPS
            else report
            for report in reports
        ]
        released = [
            (await ReleaseStage(rt.workspace, rt.github, rt.github, now, publish=publish).run(fleet, report))
            if release and report.module == ModuleFleet.RELEASE
            else report
            for report in acted
        ]
        return tuple(
            [
                (await CommunityStage(rt.github, now, publish=publish).run(fleet, report))
                if report.module == ModuleFleet.COMMUNITY
                else report
                for report in released
            ]
        )

    @staticmethod
    def _report_write(report_dir: Path | None, reports: tuple[Report, ...]) -> None:
        """One `<module>.json` per report in `report_dir`, when one is given."""
        match report_dir:
            case None:
                return
            case directory:
                directory.mkdir(parents=True, exist_ok=True)
                deque(((directory / f"{r.module}.json").write_bytes(msgspec.json.encode(r)) for r in reports), maxlen=0)

    ############################################################

    ##### PUBLIC #####

    async def execute(
        self, fleet: Fleet, modules: tuple[ModuleFleet, ...], *, publish: bool, act: bool, release: bool
    ) -> tuple[tuple[Report, ...], tuple[OperationIssue, ...]]:
        """Every selected module concurrently, the stages over their reports, then the tracker operations."""
        now = datetime.now(UTC)
        async with lifespan(st) as rt:
            async with asyncio.TaskGroup() as group:
                tasks = [group.create_task(MODULES[module](rt, now).run(fleet)) for module in modules]
            reports = await self._execute_stages(
                rt, fleet, tuple(task.result() for task in tasks), act=act, release=release, publish=publish, now=now
            )
            dashboard, escalations = await asyncio.gather(
                rt.github.issues(fleet.repo, DASHBOARD_LABEL), rt.github.issues(fleet.repo, ESCALATION_LABEL)
            )
            operations = StatusDashboard().plan(reports, dashboard, escalations)
            await asyncio.gather(
                *(rt.github.apply(fleet.repo, operation) for operation in (operations if publish else ()))
            )
        return reports, operations

    def report(self, report_dir: Path | None, reports: tuple[Report, ...]) -> None:
        """The reports written where asked, and the verdicts shown."""
        self._report_write(report_dir, reports)
        Console().print(self._report_table(reports))


def run(
    project: str,
    *,
    module: tuple[ModuleFleet, ...] = (),
    act: bool = False,
    release: bool = False,
    publish: bool = False,
    report_dir: Path | None = None,
) -> None:
    """Run the enabled modules of `fleet/<project>.toml`.

    Args:
        project: Fleet entry name (the TOML file stem).
        module: Restrict the run to these modules; default: every module the entry enables.
        act: Carry out the deps module's fixable findings: one self-merging PR per lockfile-only bump.
        release: Carry out the release module's decisions: the folded version's tag, the due release's PR.
        publish: Apply the dashboard and escalation operations to the project's tracker.
        report_dir: Write one `<module>.json` report per module there.
    """
    command = RunCommand()
    fleet = Fleet.load(st.FLEET_DIR / f"{project}.toml")
    selected = tuple(m for m in fleet.modules if not module or m in module)
    reports, operations = asyncio.run(command.execute(fleet, selected, publish=publish, act=act, release=release))
    command.report(report_dir, reports)
    logger.info(
        "run_done",
        repo=fleet.repo,
        modules=[str(m) for m in selected],
        act=act,
        release=release,
        operations=len(operations),
        published=publish,
    )
