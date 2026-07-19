"""Analytics application package: named metrics behind AnalyticsService."""

from src.application.analytics.filters import FilterParams
from src.application.analytics.service import AnalyticsService

__all__ = ["AnalyticsService", "FilterParams"]
