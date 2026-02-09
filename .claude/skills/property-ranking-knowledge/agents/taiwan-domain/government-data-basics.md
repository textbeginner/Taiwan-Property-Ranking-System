# Government Data Basics

Essential technical reference for 實價登錄 (Real Price Registration) data.

## Data Source

### 內政部不動產交易實價查詢服務網
- URL: https://plvr.land.moi.gov.tw/
- Updates: Monthly
- Format: CSV with Chinese headers
- Encoding: UTF-8 (may need handling)

### File Structure
```
lvr_landcsv/
├── a_lvr_land_a.csv    # 臺北市 (Taipei City)
├── b_lvr_land_a.csv    # 臺中市 (Taichung City)
├── c_lvr_land_a.csv    # 基隆市 (Keelung City)
├── ...
└── x_lvr_land_a.csv    # Different regions
```

## Key Field Mappings

### Essential Fields
```python
FIELD_MAPPINGS = {
    # Transaction info
    "鄉鎮市區": "district",
    "交易標的": "transaction_type",
    "土地位置建物門牌": "address",
    "交易年月日": "transaction_date",  # ROC format

    # Price
    "總價元": "total_price",           # In TWD
    "單價元平方公尺": "price_per_sqm",  # In TWD/m²

    # Area
    "土地移轉總面積平方公尺": "land_area_sqm",
    "建物移轉總面積平方公尺": "building_area_sqm",
    "主建物面積": "main_building_area",
    "附屬建物面積": "accessory_area",
    "陽台面積": "balcony_area",

    # Building info
    "建物型態": "building_type",
    "移轉層次": "floor",
    "總樓層數": "total_floors",
    "建築完成年月": "construction_date",  # ROC format

    # Other
    "車位總價元": "parking_price",
    "車位個數": "parking_count",
    "備註": "notes",
}
```

### Transaction Types
```python
TRANSACTION_TYPES = {
    "房地(土地+建物)": "building_with_land",
    "房地(土地+建物)+車位": "building_with_land_parking",
    "建物": "building_only",
    "土地": "land_only",
    "車位": "parking_only",
}

# For property analysis, typically filter to:
INCLUDE_TYPES = ["房地(土地+建物)", "房地(土地+建物)+車位"]
```

### Building Types
```python
BUILDING_TYPES = {
    "住宅大樓(11層含以上有電梯)": "high_rise",
    "華廈(10層含以下有電梯)": "mid_rise",
    "公寓(5樓含以下無電梯)": "apartment",
    "套房(1房1廳1衛)": "studio",
    "透天厝": "townhouse",
    "店面(店鋪)": "shop",
    "辦公商業大樓": "office",
    "其他": "other",
}
```

## LvrFilter: Special Transaction Filtering

### Why Filter?
Special transactions don't represent market prices:
- Family transfers (親等)
- Foreclosures (法拍)
- Special relationships (特殊關係)

### Filter Keywords
```python
class LvrFilter:
    """
    CRITICAL: Apply this filter FIRST before any processing.
    """

    EXCLUDE_KEYWORDS = [
        # Family/related party
        "親友", "親屬", "特殊關係", "關係人",
        "二親等", "三親等", "四親等", "五親等", "六親等",

        # Foreclosure/legal
        "法拍", "拍賣", "法院", "強制執行",

        # Government/special
        "公有", "國有", "市有", "區有",
        "都市更新", "重劃", "徵收",

        # Other non-market
        "急售", "瑕疵", "事故", "海砂", "輻射",
        "地上權", "使用權",
        "預售", "毛胚",
    ]

    @classmethod
    def filter(cls, df, notes_column="備註"):
        """
        Remove special transactions.

        Returns filtered DataFrame.
        """
        mask = df[notes_column].fillna("").apply(
            lambda x: not any(kw in x for kw in cls.EXCLUDE_KEYWORDS)
        )
        return df[mask].copy()


# Usage
df_clean = LvrFilter.filter(df_raw)
```

### Additional Filters
```python
def apply_quality_filters(df):
    """Apply additional data quality filters."""

    # Remove extreme outliers
    df = df[df["total_price"] > 100_000]  # > 10萬
    df = df[df["total_price"] < 1_000_000_000]  # < 10億

    # Remove tiny/huge areas
    df = df[df["building_area_sqm"] > 10]  # > ~3坪
    df = df[df["building_area_sqm"] < 1000]  # < ~300坪

    # Remove old missing data
    df = df[df["transaction_date"].notna()]

    return df
```

## Address Parsing

### Address Structure
```
臺北市信義區信義路五段7號5樓

Components:
- 縣市: 臺北市
- 區: 信義區
- 路/街: 信義路
- 段: 五段
- 號: 7號
- 樓: 5樓
```

### Parsing Patterns
```python
import re

def parse_address(address: str) -> dict:
    """
    Parse Taiwan address into components.

    Note: This is complex and may need refinement.
    """
    result = {
        "city": None,
        "district": None,
        "road": None,
        "section": None,
        "number": None,
        "floor": None,
    }

    if not address:
        return result

    # City (縣市)
    city_match = re.match(r"^([\u4e00-\u9fff]{2,3}[市縣])", address)
    if city_match:
        result["city"] = city_match.group(1)

    # District (區/鎮/鄉)
    district_match = re.search(r"([^\s市縣]{1,4}[區鎮鄉市])", address)
    if district_match:
        result["district"] = district_match.group(1)

    # Road (路/街/大道)
    road_match = re.search(r"([\u4e00-\u9fff]+[路街道])", address)
    if road_match:
        result["road"] = road_match.group(1)

    # Section (段)
    section_match = re.search(r"([一二三四五六七八九十]+段)", address)
    if section_match:
        result["section"] = section_match.group(1)

    # Number (號)
    number_match = re.search(r"(\d+號)", address)
    if number_match:
        result["number"] = number_match.group(1)

    # Floor (樓)
    floor_match = re.search(r"(\d+樓|地下\d+樓|B\d+)", address)
    if floor_match:
        result["floor"] = floor_match.group(1)

    return result
```

## Data Loading Example

```python
import pandas as pd
from pathlib import Path

def load_lvr_data(data_dir: Path, city_code: str = "a") -> pd.DataFrame:
    """
    Load and clean 實價登錄 data for a city.

    city_code: 'a' = Taipei, 'b' = Taichung, etc.
    """
    file_path = data_dir / f"{city_code}_lvr_land_a.csv"

    # Load with proper encoding
    df = pd.read_csv(
        file_path,
        encoding="utf-8",
        dtype=str,  # Load as string first
        low_memory=False
    )

    # Skip header rows (some files have multiple header rows)
    if "交易年月日" not in df.columns:
        df.columns = df.iloc[0]
        df = df.iloc[1:]

    # Apply LvrFilter FIRST
    df = LvrFilter.filter(df)

    # Convert numeric fields
    numeric_fields = ["總價元", "建物移轉總面積平方公尺", "單價元平方公尺"]
    for field in numeric_fields:
        if field in df.columns:
            df[field] = pd.to_numeric(df[field], errors="coerce")

    # Parse dates
    df["transaction_date"] = df["交易年月日"].apply(parse_roc_date)

    # Calculate derived fields
    df["area_ping"] = df["建物移轉總面積平方公尺"] / PING_TO_SQM
    df["total_price_wan"] = df["總價元"] / WAN
    df["price_per_ping"] = df["total_price_wan"] / df["area_ping"]

    return df
```

## Parking Price Handling

### IMPORTANT: Never Subtract Parking
```python
# WRONG: Subtracting parking price
# price_excl_parking = total_price - parking_price  # DON'T DO THIS

# RIGHT: Use total price as-is
# The 實價登錄 total_price is the authoritative transaction price

# Why?
# 1. Parking value varies widely (not always separable)
# 2. Creates inconsistency with listings that don't itemize
# 3. Historical practice shows including parking is standard
```

### Parking Indicators
```python
def has_parking(row) -> bool:
    """Check if transaction includes parking."""
    return (
        row.get("車位個數", 0) > 0 or
        row.get("車位總價元", 0) > 0 or
        "車位" in str(row.get("交易標的", ""))
    )
```

## Common Pitfalls

1. **Filter order**: Apply LvrFilter BEFORE any other processing
2. **Header rows**: Some files have extra header rows
3. **Encoding**: Usually UTF-8 but check for BOM
4. **Empty values**: Many fields may be empty/null
5. **Price units**: Raw data in TWD, convert to 萬 for analysis

## Related Topics

- `units-conversion.md` - Unit conversion details
- `../data-engineering/etl-pipelines.md` - Full ETL implementation
- `../data-engineering/data-validation.md` - Validation rules
