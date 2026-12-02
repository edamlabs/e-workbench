"""logic/modules/upkeep/drift/models: the identity a manifest declares, read from its TOML into typed tables."""

import tomllib

from pydantic import BaseModel, ConfigDict

type Scalar = str | int | float | bool | None


class IdentityDrift(BaseModel):
    """The `edamlabs` table of a manifest: what the project says it ships (`kind`) and is (`family`)."""

    model_config = ConfigDict(frozen=True)

    kind: Scalar = None
    family: Scalar = None

    @property
    def declared(self) -> bool:
        """Whether the table declares any identity field."""
        return self.kind is not None or self.family is not None


class MetadataDrift(BaseModel):
    """A Cargo `metadata` table: where `edamlabs` lives."""

    model_config = ConfigDict(frozen=True)

    edamlabs: IdentityDrift = IdentityDrift()


class SectionDrift(BaseModel):
    """A Cargo `package` or `workspace` table."""

    model_config = ConfigDict(frozen=True)

    metadata: MetadataDrift = MetadataDrift()


class ToolDrift(BaseModel):
    """The `[tool]` table of a pyproject."""

    model_config = ConfigDict(frozen=True)

    edamlabs: IdentityDrift = IdentityDrift()


class PyprojectDrift(BaseModel):
    """`pyproject.toml`: the identity lives in `[tool.edamlabs]`."""

    model_config = ConfigDict(frozen=True)

    tool: ToolDrift = ToolDrift()

    @classmethod
    def read(cls, text: str) -> IdentityDrift:
        """The identity a pyproject declares."""
        return cls.model_validate(tomllib.loads(text)).tool.edamlabs


class CargoDrift(BaseModel):
    """`Cargo.toml`: the identity lives in `[package.metadata.edamlabs]`, or `[workspace.metadata.edamlabs]`."""

    model_config = ConfigDict(frozen=True)

    package: SectionDrift = SectionDrift()
    workspace: SectionDrift = SectionDrift()

    @classmethod
    def read(cls, text: str) -> IdentityDrift:
        """The identity a Cargo manifest declares: the package's, else the workspace's."""
        manifest = cls.model_validate(tomllib.loads(text))
        return next(
            (
                table
                for table in (manifest.package.metadata.edamlabs, manifest.workspace.metadata.edamlabs)
                if table.declared
            ),
            IdentityDrift(),
        )
