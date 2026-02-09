# Units Conversion

Essential unit conversions for Taiwan property data.

## Area Units

### 坪 (Ping) ↔ Square Meters
```python
# Authoritative conversion factor
PING_TO_SQM = 3.30579

def ping_to_sqm(ping: float) -> float:
    """Convert 坪 to square meters."""
    return ping * PING_TO_SQM

def sqm_to_ping(sqm: float) -> float:
    """Convert square meters to 坪."""
    return sqm / PING_TO_SQM

# Examples
# 30坪 = 99.17 m²
# 100 m² = 30.25坪
```

### Common Area Sizes
| Ping (坪) | m² | Description |
|-----------|-----|-------------|
| 10 | 33 | Small studio |
| 20 | 66 | 1-2 bedroom |
| 30 | 99 | 2-3 bedroom |
| 40 | 132 | 3-4 bedroom |
| 50 | 165 | Large apartment |
| 60+ | 198+ | Luxury/house |

### Land vs Building Area
```python
# Government data has multiple area fields:
# - 土地移轉總面積 (land transfer area)
# - 建物移轉總面積 (building transfer area)
# - 主建物面積 (main building area)
# - 附屬建物面積 (accessory area)
# - 陽台面積 (balcony area)

def calculate_total_building_area(row):
    """Sum all building area components."""
    return (
        row.get("主建物面積", 0) +
        row.get("附屬建物面積", 0) +
        row.get("陽台面積", 0)
    )
```

## Currency Units

### 萬 (Wan) = 10,000 TWD
```python
WAN = 10_000

def wan_to_twd(wan: float) -> float:
    """Convert 萬 to TWD."""
    return wan * WAN

def twd_to_wan(twd: float) -> float:
    """Convert TWD to 萬."""
    return twd / WAN

# Examples
# 850萬 = 8,500,000 TWD
# 5,000,000 TWD = 500萬
```

### Price Per Ping
```python
def price_per_ping(total_price_wan: float, area_ping: float) -> float:
    """
    Calculate price per ping (in 萬/坪).

    This is the standard unit for comparing property values.
    """
    if area_ping <= 0:
        raise ValueError("Area must be positive")
    return total_price_wan / area_ping

# Example
# 850萬 / 30坪 = 28.33萬/坪
```

### Price Per Square Meter
```python
def price_per_sqm(total_price_wan: float, area_ping: float) -> float:
    """
    Calculate price per square meter (in 萬/m²).

    Less commonly used in Taiwan but useful for international comparison.
    """
    area_sqm = ping_to_sqm(area_ping)
    return total_price_wan / area_sqm

# Example
# 850萬 / 99.17m² = 8.57萬/m²
```

## Date Conversions

### ROC (民國) to Western Calendar
```python
ROC_OFFSET = 1911

def roc_to_western_year(roc_year: int) -> int:
    """Convert ROC year to Western year."""
    return roc_year + ROC_OFFSET

def western_to_roc_year(western_year: int) -> int:
    """Convert Western year to ROC year."""
    return western_year - ROC_OFFSET

# Examples
# 民國113年 = 2024年
# 2024年 = 民國113年
```

### Parsing ROC Dates
```python
import re
from datetime import date

def parse_roc_date(date_str: str) -> date | None:
    """
    Parse various ROC date formats.

    Formats:
    - "1130115" (YYYMMDD, no separators)
    - "113/01/15" (YYY/MM/DD)
    - "113年01月15日"
    - "1130100" (day=00 means unknown day)
    """
    if not date_str or date_str.strip() == "":
        return None

    # Remove common separators and characters
    clean = re.sub(r"[年月日/\-\s]", "", str(date_str))

    if len(clean) == 7:  # YYYMMDD
        roc_year = int(clean[:3])
        month = int(clean[3:5])
        day = int(clean[5:7])

        # Handle day=0 (unknown day)
        if day == 0:
            day = 1

        western_year = roc_year + ROC_OFFSET

        try:
            return date(western_year, month, day)
        except ValueError:
            return None

    return None


def parse_roc_year_month(ym_str: str) -> tuple[int, int] | None:
    """
    Parse year-month format (e.g., "11301" for 民國113年1月).

    Common in government file naming.
    """
    if len(ym_str) == 5:
        roc_year = int(ym_str[:3])
        month = int(ym_str[3:5])
        return (roc_year + ROC_OFFSET, month)
    return None
```

### Building Age Calculation
```python
from datetime import date

def calculate_building_age(
    construction_date: date,
    reference_date: date | None = None
) -> float:
    """
    Calculate building age in years.

    IMPORTANT: Age should be calculated at prediction time,
    not data loading time.
    """
    if reference_date is None:
        reference_date = date.today()

    days = (reference_date - construction_date).days
    years = days / 365.25  # Account for leap years

    return max(0, years)  # Never negative


# Example usage in prediction
def prepare_features(listing, transactions):
    """Prepare features with dynamic age calculation."""
    prediction_date = date.today()

    listing["building_age"] = calculate_building_age(
        listing["construction_date"],
        prediction_date
    )

    for txn in transactions:
        txn["building_age"] = calculate_building_age(
            txn["construction_date"],
            txn["transaction_date"]  # Age at transaction time
        )
```

## Floor Notation

### Floor Parsing
```python
def parse_floor(floor_str: str) -> tuple[int, int] | None:
    """
    Parse floor notation.

    Formats:
    - "5" → (5, None)
    - "5,6" → (5, None) - multi-floor
    - "B1" or "地下1" → (-1, None)
    - "5/12" → (5, 12) - floor 5 of 12
    """
    if not floor_str:
        return None

    # Basement
    if floor_str.startswith("B") or "地下" in floor_str:
        num = re.search(r"\d+", floor_str)
        if num:
            return (-int(num.group()), None)
        return (-1, None)

    # With total floors
    if "/" in floor_str:
        parts = floor_str.split("/")
        return (int(parts[0]), int(parts[1]))

    # Simple floor
    num = re.search(r"\d+", floor_str)
    if num:
        return (int(num.group()), None)

    return None


def floor_to_ratio(floor: int, total_floors: int) -> float:
    """
    Convert floor to ratio (0-1) for normalization.

    Higher floors generally command premium.
    """
    if total_floors <= 0:
        return 0.5

    return floor / total_floors
```

## Complete Conversion Example

```python
def convert_government_record(raw_row: dict) -> dict:
    """
    Convert raw government data record to standard format.
    """
    # Parse date
    txn_date = parse_roc_date(raw_row.get("交易年月日", ""))

    # Parse construction date for age
    construction_date = parse_roc_date(raw_row.get("建築完成年月", ""))

    # Calculate age at transaction time
    if construction_date and txn_date:
        building_age = calculate_building_age(construction_date, txn_date)
    else:
        building_age = None

    # Convert area (already in 坪 in most datasets)
    area_ping = float(raw_row.get("建物移轉總面積平方公尺", 0)) / PING_TO_SQM

    # Convert price (in 萬)
    total_price = float(raw_row.get("總價元", 0)) / WAN

    # Calculate price per ping
    if area_ping > 0:
        price_per_ping = total_price / area_ping
    else:
        price_per_ping = None

    return {
        "transaction_date": txn_date,
        "area_ping": area_ping,
        "total_price_wan": total_price,
        "price_per_ping": price_per_ping,
        "building_age": building_age,
        "floor": parse_floor(raw_row.get("移轉層次", "")),
    }
```

## Common Pitfalls

1. **Area field confusion**: Multiple area fields, use correct one
2. **ROC year 0-padding**: "113" vs "0113" in different sources
3. **Day=0 handling**: Some dates have unknown day
4. **Leap years**: Use 365.25 for age calculation
5. **Price includes parking**: Never subtract parking from total

## Related Topics

- `government-data-basics.md` - Field definitions
- `../data-engineering/etl-pipelines.md` - Data transformation
