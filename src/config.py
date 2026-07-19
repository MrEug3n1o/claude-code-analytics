"""Application configuration loaded from environment variables."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for ingest and dashboard."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    num_users: int = 80
    num_sessions: int = 2000
    days: int = 60
    seed: int = 42

    raw_data_dir: Path = Path("data/raw")
    warehouse_path: Path = Path("data/warehouse/analytics.duckdb")
    telemetry_file: str = "telemetry_logs.jsonl"
    employees_file: str = "employees.csv"

    project_root: Path = Path(__file__).resolve().parent.parent

    @property
    def telemetry_path(self) -> Path:
        """Path to the raw telemetry JSONL file."""
        return self.raw_data_dir / self.telemetry_file

    @property
    def employees_path(self) -> Path:
        """Path to the employees CSV dimension file."""
        return self.raw_data_dir / self.employees_file

    @property
    def schema_sql_path(self) -> Path:
        """Path to warehouse DDL SQL."""
        return self.project_root / "sql" / "schema.sql"

    @property
    def views_sql_path(self) -> Path:
        """Path to analytical view SQL."""
        return self.project_root / "sql" / "views.sql"


def get_settings() -> Settings:
    """Load settings from environment and optional ``.env`` file."""
    return Settings()
