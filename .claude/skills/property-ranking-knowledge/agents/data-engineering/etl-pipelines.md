# ETL Pipelines

Data extraction, transformation, and loading patterns for property data.

## Pipeline Architecture

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│  Extract    │────▶│  Validate   │────▶│  Transform  │────▶│    Load     │
│             │     │             │     │             │     │             │
│ - Scraping  │     │ - Schema    │     │ - Clean     │     │ - Upsert    │
│ - CSV read  │     │ - Types     │     │ - Derive    │     │ - Index     │
│ - API call  │     │ - Ranges    │     │ - Encode    │     │ - Verify    │
└─────────────┘     └─────────────┘     └─────────────┘     └─────────────┘
```

## Extract: Government Data (實價登錄)

```python
from pathlib import Path
import pandas as pd

def extract_lvr_data(data_dir: Path) -> pd.DataFrame:
    """
    Extract government real estate transaction data.

    File naming convention:
    - {season}_lvr_land_a.csv (e.g., 113S1_lvr_land_a.csv = 2024 Q1)
    - Row 1: Headers, Row 2: Column descriptions (skip)
    """
    csv_files = list(data_dir.glob("**/*_lvr_land_a.csv"))

    dfs = []
    for f in csv_files:
        # Extract season from parent folder or filename
        season = f.parent.name or f.stem.split("_")[0]

        df = pd.read_csv(
            f,
            encoding="utf-8-sig",
            skiprows=[1],  # Skip description row
            low_memory=False,
        )

        df["_source_file"] = str(f)
        df["_source_season"] = season

        dfs.append(df)

    if not dfs:
        raise ValueError(f"No LVR files found in {data_dir}")

    combined = pd.concat(dfs, ignore_index=True)

    # Deduplicate by ID, keeping latest
    combined = combined.drop_duplicates(subset=["編號"], keep="last")

    return combined
```

## Transform: LVR Data Cleaning

```python
# Column mapping (Chinese → English)
COLUMN_MAPPING = {
    "鄉鎮市區": "district",
    "交易標的": "transaction_type",
    "土地位置建物門牌": "address",
    "土地移轉總面積平方公尺": "land_area",
    "交易年月日": "transaction_date",
    "總樓層數": "total_floors",
    "建物移轉總面積平方公尺": "building_area",
    "建物型態": "building_type",
    "主要用途": "usage",
    "建築完成年月": "completion_date",
    "建物現況格局-房": "rooms",
    "建物現況格局-廳": "halls",
    "建物現況格局-衛": "bathrooms",
    "有無管理組織": "has_management",
    "電梯": "has_elevator",
    "總價元": "total_price",
    "單價元平方公尺": "unit_price",
    "車位類別": "parking_type",
    "車位移轉總面積平方公尺": "parking_area",
    "車位總價元": "parking_price",
    "移轉層次": "floor",
    "備註": "notes",
}


class LvrTransformer:
    """Transform raw LVR data to clean format."""

    PING_TO_SQM = 3.30579
    WAN = 10000

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        """Main transformation pipeline."""
        df = df.copy()

        # 1. Filter special transactions FIRST
        df = self._filter_special_transactions(df)

        # 2. Rename columns
        df = df.rename(columns=COLUMN_MAPPING)

        # 3. Parse dates
        df["transaction_date"] = df["transaction_date"].apply(self._roc_to_date)

        # 4. Parse floors
        df["floor"] = df["floor"].apply(self._parse_floor)
        df["total_floors"] = df["total_floors"].apply(self._parse_floor)

        # 5. Calculate derived fields
        df["area_ping"] = df["building_area"] / self.PING_TO_SQM
        df["price_wan"] = df["total_price"] / self.WAN
        df["price_per_ping"] = df["price_wan"] / df["area_ping"]

        # 6. Calculate building age
        df["completion_year"] = df["completion_date"].apply(self._extract_year)
        df["building_age_at_transaction"] = (
            df["transaction_date"].dt.year - (df["completion_year"] + 1911)
        )

        # 7. Clean categorical
        df["has_elevator"] = df["has_elevator"].map({"有": 1, "無": 0})
        df["has_management"] = df["has_management"].map({"有": 1, "無": 0})

        return df

    def _filter_special_transactions(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Filter non-market transactions.

        CRITICAL: Must be done FIRST before any other processing.
        """
        exclude_keywords = [
            "親友", "親屬", "配偶", "二親等",  # Family
            "員工", "職工",                      # Employee
            "共有人",                            # Co-owner
            "法拍", "急售",                      # Auction
            "政府", "公有",                      # Government
        ]

        notes_col = "備註" if "備註" in df.columns else "notes"

        if notes_col not in df.columns:
            return df

        pattern = "|".join(exclude_keywords)
        mask = ~df[notes_col].str.contains(pattern, na=False, case=False)

        removed = len(df) - mask.sum()
        pct = removed / len(df) * 100 if len(df) > 0 else 0

        if pct < 0.5:
            print(f"Warning: Only {pct:.2f}% filtered - check notes column")

        return df[mask]

    def _roc_to_date(self, x) -> pd.Timestamp:
        """Convert ROC date (1141203) to datetime."""
        s = str(int(x)) if pd.notna(x) else ""
        if len(s) >= 7:
            roc_year = int(s[:3])
            if 80 <= roc_year <= 120:
                return pd.Timestamp(f"{roc_year + 1911}-{s[3:5]}-{s[5:7]}")
        return pd.NaT

    def _parse_floor(self, x) -> int:
        """Parse Chinese floor text."""
        if pd.isna(x):
            return None

        text = str(x).strip().replace("層", "")

        # Handle basement
        is_basement = text.startswith("地下")
        if is_basement:
            text = text.replace("地下", "")

        # Parse Chinese numerals
        floor = self._chinese_to_int(text)

        return -floor if is_basement else floor

    def _chinese_to_int(self, text: str) -> int:
        """Convert Chinese numeral to int."""
        digits = {
            "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
            "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
            "十": 10,
        }

        if not text:
            return 0

        result = 0
        temp = 0

        for char in text:
            if char in digits:
                if char == "十":
                    temp = max(temp, 1) * 10
                else:
                    temp = digits[char]
            else:
                result += temp
                temp = 0

        return result + temp

    def _extract_year(self, x) -> int:
        """Extract ROC year from completion date."""
        s = str(int(x)) if pd.notna(x) else ""
        if len(s) >= 3:
            return int(s[:3])
        return None
```

## Load: Database Insert

```python
import sqlite3
from typing import Iterator

def load_to_database(
    conn: sqlite3.Connection,
    df: pd.DataFrame,
    table: str,
    batch_size: int = 1000,
) -> int:
    """
    Load DataFrame to SQLite with batching.

    Returns number of rows loaded.
    """
    total = 0

    # Convert to records
    records = df.to_dict("records")

    # Process in batches
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]

        if not batch:
            continue

        columns = batch[0].keys()
        placeholders = ",".join("?" for _ in columns)
        column_str = ",".join(columns)

        sql = f"""
        INSERT OR REPLACE INTO {table} ({column_str})
        VALUES ({placeholders})
        """

        values = [
            tuple(r.get(c) for c in columns)
            for r in batch
        ]

        with conn:
            conn.executemany(sql, values)

        total += len(batch)

    return total


def load_incremental(
    conn: sqlite3.Connection,
    df: pd.DataFrame,
    table: str,
    id_column: str = "id",
) -> dict:
    """
    Incremental load with change detection.

    Returns: {"inserted": n, "updated": n, "unchanged": n}
    """
    stats = {"inserted": 0, "updated": 0, "unchanged": 0}

    for _, row in df.iterrows():
        record = row.to_dict()
        record_id = record[id_column]

        # Check if exists
        cursor = conn.execute(
            f"SELECT * FROM {table} WHERE {id_column} = ?",
            (record_id,)
        )
        existing = cursor.fetchone()

        if existing is None:
            # Insert new
            columns = ",".join(record.keys())
            placeholders = ",".join("?" for _ in record)
            conn.execute(
                f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
                tuple(record.values())
            )
            stats["inserted"] += 1

        elif dict(existing) != record:
            # Update changed
            set_clause = ",".join(f"{k}=?" for k in record.keys())
            conn.execute(
                f"UPDATE {table} SET {set_clause} WHERE {id_column} = ?",
                (*record.values(), record_id)
            )
            stats["updated"] += 1

        else:
            stats["unchanged"] += 1

    conn.commit()
    return stats
```

## Complete Pipeline

```python
from dataclasses import dataclass
from pathlib import Path
import logging

@dataclass
class PipelineConfig:
    raw_data_dir: Path
    database_path: Path
    batch_size: int = 1000


class LvrPipeline:
    """Complete ETL pipeline for LVR data."""

    def __init__(self, config: PipelineConfig):
        self.config = config
        self.transformer = LvrTransformer()
        self.logger = logging.getLogger(__name__)

    def run(self) -> dict:
        """Execute full pipeline."""
        stats = {"extracted": 0, "transformed": 0, "loaded": 0, "errors": 0}

        try:
            # Extract
            self.logger.info("Extracting from %s", self.config.raw_data_dir)
            raw_df = extract_lvr_data(self.config.raw_data_dir)
            stats["extracted"] = len(raw_df)
            self.logger.info("Extracted %d records", stats["extracted"])

            # Transform
            self.logger.info("Transforming data")
            clean_df = self.transformer.transform(raw_df)
            stats["transformed"] = len(clean_df)
            self.logger.info("Transformed %d records", stats["transformed"])

            # Load
            self.logger.info("Loading to database")
            conn = sqlite3.connect(self.config.database_path)
            stats["loaded"] = load_to_database(
                conn, clean_df, "transactions",
                batch_size=self.config.batch_size
            )
            conn.close()
            self.logger.info("Loaded %d records", stats["loaded"])

        except Exception as e:
            stats["errors"] += 1
            self.logger.error("Pipeline failed: %s", e)
            raise

        return stats


# Usage
if __name__ == "__main__":
    config = PipelineConfig(
        raw_data_dir=Path("data/raw/lvr"),
        database_path=Path("data/properties.db"),
    )
    pipeline = LvrPipeline(config)
    result = pipeline.run()
    print(result)
```

## Scheduling

```python
import schedule
import time

def run_daily_pipeline():
    """Run ETL pipeline daily."""
    config = PipelineConfig(...)
    pipeline = LvrPipeline(config)
    pipeline.run()


# Schedule daily at 2 AM
schedule.every().day.at("02:00").do(run_daily_pipeline)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## Related Topics

- `data-validation.md` - Schema validation
- `incremental-updates.md` - Change detection
- `database-design.md` - Storage patterns
