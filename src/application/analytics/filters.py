"""Shared dashboard filters and SQL clause builders."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class FilterParams:
    """Shared dashboard / query filters."""

    start_date: date | None = None
    end_date: date | None = None
    practice: str | None = None
    level: str | None = None


def build_filter_sql(
    alias: str,
    filters: FilterParams,
    *,
    date_column: str = "event_timestamp",
    practice_column: str | None = "practice",
    level_column: str | None = "level",
    practice_alias: str | None = None,
    level_alias: str | None = None,
    extra_clauses: list[str] | None = None,
) -> tuple[str, list[Any]]:
    """Build a parameterized WHERE clause for date/practice/level filters.

    Args:
        alias: Table alias used for the date column (and practice/level unless overridden).
        filters: Active dashboard filters.
        date_column: Column name cast to DATE for range filtering.
        practice_column: Practice column name, or None to skip practice filtering.
        level_column: Level column name, or None to skip level filtering.
        practice_alias: Optional alias for practice (defaults to ``alias``).
        level_alias: Optional alias for level (defaults to ``alias``).
        extra_clauses: Additional SQL predicates ANDed into the result.

    Returns:
        A ``(where_sql, params)`` pair suitable for DuckDB parameterized queries.
    """
    clauses: list[str] = list(extra_clauses or [])
    if not clauses:
        clauses.append("1=1")
    params: list[Any] = []

    if filters.start_date is not None:
        clauses.append(f"CAST({alias}.{date_column} AS DATE) >= ?")
        params.append(filters.start_date)
    if filters.end_date is not None:
        clauses.append(f"CAST({alias}.{date_column} AS DATE) <= ?")
        params.append(filters.end_date)

    p_alias = practice_alias or alias
    l_alias = level_alias or alias
    if practice_column is not None and filters.practice:
        clauses.append(f"{p_alias}.{practice_column} = ?")
        params.append(filters.practice)
    if level_column is not None and filters.level:
        clauses.append(f"{l_alias}.{level_column} = ?")
        params.append(filters.level)

    return " AND ".join(clauses), params
