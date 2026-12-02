"""Configuration contract: every value comes from the environment (`E_WORKBENCH_*`), validated once."""

from datetime import timedelta
from pathlib import Path

from pydantic import AliasChoices, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from e_workbench.models.infra import EnvSettings


class Settings(BaseSettings):
    """The engine's settings: credentials, endpoints and limits."""

    model_config = SettingsConfigDict(env_prefix="E_WORKBENCH_", frozen=True)

    GITHUB_TOKEN: SecretStr | None = Field(
        default=None, validation_alias=AliasChoices("E_WORKBENCH_GITHUB_TOKEN", "GH_TOKEN", "GITHUB_TOKEN")
    )
    ENV: EnvSettings = EnvSettings.DEV
    LOG_LEVEL: str = "INFO"
    FLEET_DIR: Path = Path("fleet")
    GITHUB_API: str = "https://api.github.com"
    PYPI_URL: str = "https://pypi.org"
    CRATES_API: str = "https://crates.io/api/v1"
    OSV_API: str = "https://api.osv.dev/v1"
    USER_AGENT: str = "e-workbench (+https://github.com/edamlabs/e-workbench)"
    HTTP_TIMEOUT: timedelta = timedelta(seconds=30)
    CONCURRENCY: int = 8
    WORK_DIR: Path = Path(".workspaces")
    GIT_REMOTE: str = "https://github.com/{slug}.git"
    ACT_TIMEOUT: timedelta = timedelta(minutes=10)


settings = Settings()
