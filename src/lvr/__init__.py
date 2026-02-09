"""
LVR (Land Value Registration) Module

Handles Taiwan government real estate transaction data:
- ROC date conversion (民國 → 西元)
- LVR filtering (non-arm's-length transactions)
- Government data loading and validation
"""

from src.lvr.date_converter import (
    ROC_OFFSET,
    convert_roc_date_to_gregorian,
    convert_roc_year_to_gregorian,
    parse_roc_period,
    format_gregorian_date,
)
from src.lvr.filter import (
    LvrFilter,
    LvrFilterResult,
    FilterReason,
    FILTER_KEYWORDS,
)
from src.lvr.loader import (
    LvrDataLoader,
    LvrTransaction,
    LvrLoadResult,
)

__all__ = [
    # Date conversion
    "ROC_OFFSET",
    "convert_roc_date_to_gregorian",
    "convert_roc_year_to_gregorian",
    "parse_roc_period",
    "format_gregorian_date",
    # Filtering
    "LvrFilter",
    "LvrFilterResult",
    "FilterReason",
    "FILTER_KEYWORDS",
    # Loading
    "LvrDataLoader",
    "LvrTransaction",
    "LvrLoadResult",
]
