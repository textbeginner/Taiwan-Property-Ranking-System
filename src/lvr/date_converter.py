"""
ROC (Republic of China) Date Conversion Module

Converts between Taiwan's ROC calendar (民國) and the Gregorian calendar (西元).

Key conversions:
- ROC Year + 1911 = Gregorian Year
- Period format: {ROC_Year}S{Quarter} (e.g., 114S4 = 2025 Q4)
- Date format: YYYMMDD (e.g., 1141203 = 2025/12/03)

Constants:
- ROC_OFFSET = 1911 (Year difference between ROC and Gregorian calendars)
- Valid ROC year range: 80-120 (1991-2031)
"""

from dataclasses import dataclass
from datetime import date
from typing import Optional, Tuple
import re

# ROC calendar offset: ROC year + 1911 = Gregorian year
ROC_OFFSET = 1911

# Valid ROC year range for real estate data
ROC_YEAR_MIN = 80   # 1991
ROC_YEAR_MAX = 120  # 2031

# Period format regex: e.g., "114S4" for 2025 Q4
PERIOD_PATTERN = re.compile(r'^(\d{2,3})S([1-4])$')


@dataclass
class RocPeriod:
    """Represents a ROC calendar period (year + quarter)."""
    roc_year: int
    quarter: int

    @property
    def gregorian_year(self) -> int:
        """Convert to Gregorian year."""
        return self.roc_year + ROC_OFFSET

    @property
    def period_code(self) -> str:
        """Format as period code (e.g., '114S4')."""
        return f"{self.roc_year}S{self.quarter}"

    def __str__(self) -> str:
        return f"{self.gregorian_year} Q{self.quarter}"


def convert_roc_year_to_gregorian(roc_year: int, strict: bool = True) -> int:
    """
    Convert ROC year to Gregorian year.

    Formula: roc_year + 1911 = gregorian_year

    Args:
        roc_year: Year in ROC calendar (民國)
        strict: If True, validate year is in expected range (80-120)

    Returns:
        Gregorian year (西元)

    Raises:
        ValueError: If roc_year is invalid (strict mode only)

    Examples:
        >>> convert_roc_year_to_gregorian(114)
        2025
        >>> convert_roc_year_to_gregorian(105)
        2016
    """
    if strict and not ROC_YEAR_MIN <= roc_year <= ROC_YEAR_MAX:
        raise ValueError(
            f"Invalid ROC year: {roc_year}. "
            f"Expected range: {ROC_YEAR_MIN}-{ROC_YEAR_MAX} "
            f"({ROC_YEAR_MIN + ROC_OFFSET}-{ROC_YEAR_MAX + ROC_OFFSET})"
        )
    return roc_year + ROC_OFFSET


def convert_gregorian_year_to_roc(gregorian_year: int, strict: bool = True) -> int:
    """
    Convert Gregorian year to ROC year.

    Formula: gregorian_year - 1911 = roc_year

    Args:
        gregorian_year: Year in Gregorian calendar (西元)
        strict: If True, validate year is in expected range

    Returns:
        ROC year (民國)

    Raises:
        ValueError: If gregorian_year is invalid (strict mode only)
    """
    roc_year = gregorian_year - ROC_OFFSET
    if strict and not ROC_YEAR_MIN <= roc_year <= ROC_YEAR_MAX:
        raise ValueError(
            f"Invalid Gregorian year: {gregorian_year}. "
            f"Expected range: {ROC_YEAR_MIN + ROC_OFFSET}-{ROC_YEAR_MAX + ROC_OFFSET}"
        )
    return roc_year


def convert_roc_date_to_gregorian(
    roc_date: str | int,
    strict: bool = True
) -> Optional[date]:
    """
    Convert ROC date (YYYMMDD format) to Gregorian date.

    The ROC date format is YYYMMDD where:
    - YYY = 2 or 3 digit ROC year (e.g., 114 = 2025)
    - MM = 2 digit month (01-12)
    - DD = 2 digit day (01-31)

    Args:
        roc_date: Date in ROC format (string or int, e.g., "1141203" or 1141203)
        strict: If True, validate date components

    Returns:
        Python date object, or None if parsing fails

    Raises:
        ValueError: If date format is invalid (strict mode only)

    Examples:
        >>> convert_roc_date_to_gregorian("1141203")
        datetime.date(2025, 12, 3)
        >>> convert_roc_date_to_gregorian(1050115)
        datetime.date(2016, 1, 15)
    """
    # Convert to string if needed
    date_str = str(roc_date).strip()

    # Handle empty or invalid input
    if not date_str or date_str == "0":
        if strict:
            raise ValueError(f"Empty or zero date: {roc_date}")
        return None

    # Parse date components
    # Format: YYYMMDD (YYY = 2-3 digits, MM = 2 digits, DD = 2 digits)
    if len(date_str) == 7:
        # 3-digit year: 1141203
        roc_year = int(date_str[0:3])
        month = int(date_str[3:5])
        day = int(date_str[5:7])
    elif len(date_str) == 6:
        # 2-digit year: 991203
        roc_year = int(date_str[0:2])
        month = int(date_str[2:4])
        day = int(date_str[4:6])
    else:
        if strict:
            raise ValueError(
                f"Invalid ROC date format: {roc_date}. "
                f"Expected 6-7 digits (YYYMMDD or YYMMDD)"
            )
        return None

    # Convert year
    try:
        gregorian_year = convert_roc_year_to_gregorian(roc_year, strict=strict)
    except ValueError:
        if strict:
            raise
        return None

    # Validate and create date
    try:
        return date(gregorian_year, month, day)
    except ValueError as e:
        if strict:
            raise ValueError(
                f"Invalid date components: year={gregorian_year}, month={month}, day={day}. "
                f"Original: {roc_date}"
            ) from e
        return None


def format_gregorian_date(d: date, include_weekday: bool = False) -> str:
    """
    Format Gregorian date as ISO string.

    Args:
        d: Python date object
        include_weekday: If True, include weekday name

    Returns:
        Formatted date string (e.g., "2025-12-03" or "2025-12-03 (Wednesday)")
    """
    if include_weekday:
        weekdays = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        return f"{d.isoformat()} ({weekdays[d.weekday()]})"
    return d.isoformat()


def parse_roc_period(period_code: str) -> RocPeriod:
    """
    Parse ROC period code into year and quarter.

    Period format: {ROC_Year}S{Quarter}
    - ROC_Year: 2-3 digit year (e.g., 105 = 2016, 114 = 2025)
    - S: Separator
    - Quarter: 1-4

    Args:
        period_code: Period string (e.g., "114S4", "105S1")

    Returns:
        RocPeriod object with year and quarter

    Raises:
        ValueError: If period format is invalid

    Examples:
        >>> parse_roc_period("114S4")
        RocPeriod(roc_year=114, quarter=4)
        >>> parse_roc_period("105S1").gregorian_year
        2016
    """
    period_code = period_code.strip().upper()
    match = PERIOD_PATTERN.match(period_code)

    if not match:
        raise ValueError(
            f"Invalid period format: {period_code}. "
            f"Expected format: {{ROC_Year}}S{{Quarter}} (e.g., '114S4')"
        )

    roc_year = int(match.group(1))
    quarter = int(match.group(2))

    # Validate year
    if not ROC_YEAR_MIN <= roc_year <= ROC_YEAR_MAX:
        raise ValueError(
            f"Invalid ROC year in period: {roc_year}. "
            f"Expected range: {ROC_YEAR_MIN}-{ROC_YEAR_MAX}"
        )

    return RocPeriod(roc_year=roc_year, quarter=quarter)


def get_quarter_date_range(period: RocPeriod) -> Tuple[date, date]:
    """
    Get the start and end dates for a calendar quarter.

    Args:
        period: RocPeriod object

    Returns:
        Tuple of (start_date, end_date) for the quarter

    Examples:
        >>> period = parse_roc_period("114S1")
        >>> get_quarter_date_range(period)
        (datetime.date(2025, 1, 1), datetime.date(2025, 3, 31))
    """
    year = period.gregorian_year
    quarter = period.quarter

    quarter_starts = {
        1: (1, 1),   # Q1: Jan 1 - Mar 31
        2: (4, 1),   # Q2: Apr 1 - Jun 30
        3: (7, 1),   # Q3: Jul 1 - Sep 30
        4: (10, 1),  # Q4: Oct 1 - Dec 31
    }

    quarter_ends = {
        1: (3, 31),
        2: (6, 30),
        3: (9, 30),
        4: (12, 31),
    }

    start = date(year, *quarter_starts[quarter])
    end = date(year, *quarter_ends[quarter])

    return start, end


def list_all_periods(
    start_period: str = "105S1",
    end_period: str = "114S4"
) -> list[str]:
    """
    Generate list of all period codes between start and end.

    Args:
        start_period: Starting period (inclusive)
        end_period: Ending period (inclusive)

    Returns:
        List of period codes in chronological order

    Examples:
        >>> list_all_periods("114S1", "114S4")
        ['114S1', '114S2', '114S3', '114S4']
    """
    start = parse_roc_period(start_period)
    end = parse_roc_period(end_period)

    periods = []
    current_year = start.roc_year
    current_quarter = start.quarter

    while (current_year < end.roc_year or
           (current_year == end.roc_year and current_quarter <= end.quarter)):
        periods.append(f"{current_year}S{current_quarter}")

        current_quarter += 1
        if current_quarter > 4:
            current_quarter = 1
            current_year += 1

    return periods


def parse_construction_date(
    construction_date: str | int,
    strict: bool = False
) -> Optional[date]:
    """
    Parse construction completion date from LVR data.

    Construction dates may be in format YYYMM or YYYMMDD.

    Args:
        construction_date: Date in ROC format
        strict: If True, raise on invalid dates

    Returns:
        Python date object (day defaults to 1 if not provided), or None

    Examples:
        >>> parse_construction_date("0830801")  # 1994-08-01
        datetime.date(1994, 8, 1)
        >>> parse_construction_date("11406")  # 2025-06-01
        datetime.date(2025, 6, 1)
    """
    date_str = str(construction_date).strip()

    if not date_str or date_str == "0":
        return None

    # Try YYYMMDD format first (7 or 6 digits)
    if len(date_str) >= 6:
        result = convert_roc_date_to_gregorian(date_str, strict=False)
        if result:
            return result

    # Try YYYMM format (5 digits)
    if len(date_str) == 5:
        roc_year = int(date_str[0:3])
        month = int(date_str[3:5])
        try:
            gregorian_year = convert_roc_year_to_gregorian(roc_year, strict=strict)
            return date(gregorian_year, month, 1)
        except ValueError:
            if strict:
                raise
            return None

    # Try YYMM format (4 digits)
    if len(date_str) == 4:
        roc_year = int(date_str[0:2])
        month = int(date_str[2:4])
        try:
            gregorian_year = convert_roc_year_to_gregorian(roc_year, strict=strict)
            return date(gregorian_year, month, 1)
        except ValueError:
            if strict:
                raise
            return None

    if strict:
        raise ValueError(f"Cannot parse construction date: {construction_date}")
    return None
