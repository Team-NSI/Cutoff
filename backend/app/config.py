"""Centralized application settings and project-relative filesystem paths."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="CUTOFF_", env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8", extra="ignore",
    )

    app_name: str = "CutOff Rehearse"
    app_version: str = "0.1.0"
    environment: str = "development"
    api_prefix: str = Field(default="/api/v1", pattern=r"^/[^/]+(?:/[^/]+)*$")
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    debug: bool = False
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000",
                               "http://localhost:5173", "http://127.0.0.1:5173"]
    project_root: Path = PROJECT_ROOT
    raw_data_dir: Path = Path("data/raw")
    processed_data_dir: Path = Path("data/processed")
    scenario_dir: Path = Path("data/scenarios")
    results_dir: Path = Path("data/results")
    dataset_manifest_path: Path = Path("data/manifest.json")
    preprocessing_config_path: Path = Path("data/scenarios/hannes_2025_preprocessing.config.json")
    default_study_region: str = "Pirkanmaa"
    initial_development_area: str = "Pirkkala"
    metric_crs: str = "EPSG:3067"
    geographic_crs: str = "EPSG:4326"

    @model_validator(mode="after")
    def resolve_paths(self) -> "Settings":
        """Anchor relative roots to the source tree and data paths to that root."""
        root = self.project_root.expanduser()
        self.project_root = (PROJECT_ROOT / root).resolve()
        for name in ("raw_data_dir", "processed_data_dir", "scenario_dir",
                     "results_dir", "dataset_manifest_path", "preprocessing_config_path"):
            path = getattr(self, name).expanduser()
            setattr(self, name, (self.project_root / path).resolve())
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
