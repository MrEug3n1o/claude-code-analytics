"""Ingest pipeline: raw files → validated entities → DuckDB warehouse."""

from __future__ import annotations

import logging
import sys

from src.config import Settings, get_settings
from src.domain.models import IngestReport, TelemetryEvent
from src.infrastructure.duckdb_store import DuckDBStore
from src.infrastructure.readers import count_batches, iter_telemetry_events, read_employees

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger(__name__)


class IngestPipeline:
    """Orchestrates idempotent load of telemetry into the warehouse."""

    def __init__(self, settings: Settings | None = None) -> None:
        """Initialize with optional settings override for tests."""
        self.settings = settings or get_settings()

    def run(self) -> IngestReport:
        """Validate raw files, rebuild tables, load data, and apply views."""
        settings = self.settings
        report = IngestReport()

        if not settings.telemetry_path.exists():
            raise FileNotFoundError(
                f"Telemetry file missing: {settings.telemetry_path}. "
                "Generate data first or set RAW_DATA_DIR."
            )
        if not settings.employees_path.exists():
            raise FileNotFoundError(f"Employees file missing: {settings.employees_path}.")

        report.batches_read = count_batches(settings.telemetry_path)
        employees = read_employees(settings.employees_path)
        report.employees_loaded = len(employees)

        valid_events: list[TelemetryEvent] = []
        for event, is_valid in iter_telemetry_events(settings.telemetry_path):
            report.events_parsed += 1
            if is_valid and event is not None:
                valid_events.append(event)
                report.events_valid += 1
            else:
                report.events_invalid += 1

        with DuckDBStore(
            settings.warehouse_path,
            settings.schema_sql_path,
            settings.views_sql_path,
        ) as store:
            store.reset_tables()
            store.replace_employees(employees)
            store.replace_events(valid_events)
            store.apply_views()

        logger.info(
            "Ingest complete: batches=%s valid_events=%s invalid=%s employees=%s → %s",
            report.batches_read,
            report.events_valid,
            report.events_invalid,
            report.employees_loaded,
            settings.warehouse_path,
        )
        return report


def main() -> None:
    """CLI entrypoint for ``python -m src.application.ingest``."""
    try:
        report = IngestPipeline().run()
    except Exception as exc:  # noqa: BLE001 - CLI boundary
        logger.error("Ingest failed: %s", exc)
        sys.exit(1)

    print(
        f"Ingested {report.events_valid} events "
        f"({report.events_invalid} invalid) from {report.batches_read} batches; "
        f"{report.employees_loaded} employees."
    )


if __name__ == "__main__":
    main()
