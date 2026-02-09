# Data Quality Enforcement Agent

## Agent Metadata
```yaml
name: data-quality-enforcement-agent
version: 1.0.0
priority: high
mandatory: false
trigger: data_change, data_ingestion
scope: data_processing_code
depends_on:
  - coding-standards-enforcer
provides:
  - data_quality_report
  - validation_results
  - deduplication_metrics
  - data_drift_detection
```

## Purpose
This agent enforces data quality standards for the Taiwan Property Ranking System. It validates data ingestion, processing, and transformation pipelines to ensure data integrity and accuracy.

---

## Data Validation Standards

### LvrFilter Application (MANDATORY)

**LvrFilter MUST be applied FIRST to all transaction data.**

```python
from data_collection.lvr_filter import LvrFilter

# CORRECT - Apply LvrFilter first
def process_lvr_data(raw_data: pd.DataFrame) -> pd.DataFrame:
    """Process LVR data with proper filtering."""
    # Step 1: Apply LvrFilter FIRST
    lvr_filter = LvrFilter()
    filtered = lvr_filter.apply_all_filters(raw_data)

    # Step 2: Continue with other processing
    processed = _apply_transformations(filtered)
    return processed
```

**LvrFilter Removal Targets:**
| Pattern | Target Removal | Alert if Exceeds |
|---------|----------------|------------------|
| 親友/親屬/配偶/二親等 | 0.5-2% | >3% |
| 員工/職工 | 0.1-0.5% | >1% |
| 法拍/急售 | 0.1-0.3% | >0.5% |
| 政府/公有 | 0.01-0.1% | >0.2% |
| **Total** | **0.5-3%** | **>5%** |

### Schema Validation

```python
from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import date

class TransactionRecord(BaseModel):
    """Validated transaction record schema."""
    id: str
    address: str = Field(..., min_length=10)
    district: str
    transaction_date: date
    total_price: float = Field(..., gt=0)
    building_area: float = Field(..., gt=0)  # square meters
    floor: Optional[int] = Field(None, ge=1, le=100)
    total_floors: Optional[int] = Field(None, ge=1, le=100)
    building_age: Optional[int] = Field(None, ge=0, le=100)
    original_construction_year: Optional[int] = Field(None, ge=1950, le=2030)

    @validator("original_construction_year")
    def validate_construction_year(cls, v: int, values: dict) -> int:
        if v and values.get("transaction_date"):
            if v > values["transaction_date"].year:
                raise ValueError("Construction year cannot be after transaction date")
        return v

    @validator("floor")
    def validate_floor(cls, v: int, values: dict) -> int:
        if v and values.get("total_floors") and v > values["total_floors"]:
            raise ValueError("Floor cannot exceed total floors")
        return v
```

### Required Fields by Source

| Source | Required Fields | Optional Fields |
|--------|-----------------|-----------------|
| LVR (政府實價) | id, address, transaction_date, total_price, building_area | floor, total_floors, building_age |
| 591 Listings | listing_id, address, asking_price, area_ping, community | floor, rooms, parking |
| Rakuya | listing_id, address, asking_price, area_ping | community, building_type |

---

## Deduplication Standards

### PropertyFingerprint Matching

```python
from dataclasses import dataclass

@dataclass
class FingerprintMatch:
    """Fingerprint matching result."""
    tier: int
    confidence: float
    action: str
    matched_id: Optional[str]

# Tier Thresholds
FINGERPRINT_TIERS = {
    1: {"confidence": 0.95, "action": "auto_merge"},
    2: {"confidence": 0.85, "action": "verify"},
    3: {"confidence": 0.70, "action": "review"},
}

def match_fingerprint(listing: dict, candidates: list[dict]) -> FingerprintMatch:
    """Match listing against candidates with tiered confidence."""
    # Tier 1: Exact match
    tier1_hash = compute_strong_hash(listing)  # addr|area|floor|total_floors|rooms
    for candidate in candidates:
        if compute_strong_hash(candidate) == tier1_hash:
            return FingerprintMatch(tier=1, confidence=0.98, action="auto_merge", matched_id=candidate["id"])

    # Tier 2: Fuzzy match
    tier2_hash = compute_medium_hash(listing)  # addr|area±2|floor±1
    for candidate in candidates:
        if compute_medium_hash(candidate) == tier2_hash:
            return FingerprintMatch(tier=2, confidence=0.90, action="verify", matched_id=candidate["id"])

    # Tier 3: Broad match
    tier3_hash = compute_weak_hash(listing)  # district|area±5|type
    for candidate in candidates:
        if compute_weak_hash(candidate) == tier3_hash:
            return FingerprintMatch(tier=3, confidence=0.75, action="review", matched_id=candidate["id"])

    return FingerprintMatch(tier=0, confidence=0.0, action="no_match", matched_id=None)
```

### Deduplication Metrics Targets

| Metric | Target | Alert Threshold |
|--------|--------|-----------------|
| Duplicate detection rate | >95% | <90% |
| False positive rate | <2% | >5% |
| Tier 1 match rate | >60% | <50% |
| Manual review rate | <10% | >20% |

---

## Data Transformation Rules

### Unit Conversions (MANDATORY)

```python
# THESE CONSTANTS ARE NON-NEGOTIABLE
PING_TO_SQM = 3.30579  # 1坪 = 3.30579 m²
WAN = 10000            # 1萬 = 10,000 TWD

def calculate_price_per_ping(
    total_price: float,  # in 萬
    building_area: float,  # in m²
) -> float:
    """Calculate price per ping from total price and area.

    NOTE: No parking deduction - matches project specification.
    """
    area_ping = building_area / PING_TO_SQM
    return total_price / area_ping  # 萬/坪
```

### ROC Year Conversion

```python
def roc_to_western_year(roc_year: int) -> int:
    """Convert ROC year to Western calendar year.

    Args:
        roc_year: Year in ROC calendar (e.g., 113 for 2024)

    Returns:
        Western calendar year

    Raises:
        ValueError: If roc_year is outside valid range (80-120)
    """
    if not 80 <= roc_year <= 120:
        raise ValueError(f"ROC year {roc_year} outside valid range 80-120")
    return roc_year + 1911
```

### Address Normalization

```python
import re

def normalize_address(address: str) -> str:
    """Normalize Taiwan address format.

    Removes:
    - Floor indicators (一樓, 2F, etc.)
    - Whitespace
    - Full-width characters
    """
    # Remove floor indicators
    address = re.sub(r'[一二三四五六七八九十百]+[樓層]', '', address)
    address = re.sub(r'\d+[fFlLF層樓]', '', address)

    # Normalize whitespace
    address = re.sub(r'\s+', '', address)

    # Convert full-width to half-width numbers
    for i, full in enumerate('０１２３４５６７８９'):
        address = address.replace(full, str(i))

    return address.strip()
```

---

## Data Quality Metrics

### Completeness Checks

```python
def check_completeness(df: pd.DataFrame) -> dict:
    """Check data completeness metrics."""
    total_rows = len(df)

    completeness = {
        "address": (df["address"].notna() & (df["address"].str.len() > 10)).sum() / total_rows,
        "price": df["total_price"].notna().sum() / total_rows,
        "area": df["building_area"].notna().sum() / total_rows,
        "floor": df["floor"].notna().sum() / total_rows,
        "building_age": df["building_age"].notna().sum() / total_rows,
        "geocode": (df["lat"].notna() & df["lon"].notna()).sum() / total_rows,
    }

    return completeness

# Targets
COMPLETENESS_TARGETS = {
    "address": 0.99,
    "price": 0.99,
    "area": 0.99,
    "floor": 0.85,
    "building_age": 0.90,
    "geocode": 0.80,
}
```

### Value Range Checks

```python
def check_value_ranges(df: pd.DataFrame) -> dict:
    """Check if values are within expected ranges."""
    checks = {
        "price_per_ping_range": (
            (df["price_per_ping"] >= 10) & (df["price_per_ping"] <= 200)
        ).mean(),
        "area_range": (
            (df["area_ping"] >= 5) & (df["area_ping"] <= 200)
        ).mean(),
        "building_age_range": (
            (df["building_age"] >= 0) & (df["building_age"] <= 100)
        ).mean(),
        "floor_valid": (
            df["floor"].isna() | (df["floor"] <= df["total_floors"])
        ).mean(),
    }

    return checks

# Targets: All should be >0.99
```

### Consistency Checks

```python
def check_consistency(df: pd.DataFrame) -> dict:
    """Check data consistency."""
    checks = {
        # Price calculation consistency
        "price_consistency": (
            np.isclose(
                df["price_per_ping"],
                df["total_price"] / (df["building_area"] / PING_TO_SQM),
                rtol=0.001
            )
        ).mean(),

        # Date consistency
        "date_order": (
            df["transaction_date"] >= df["listing_date"]
        ).mean() if "listing_date" in df.columns else 1.0,

        # Geographic consistency
        "district_match": (
            df["address"].str.contains(df["district"], regex=False)
        ).mean(),
    }

    return checks
```

---

## Data Drift Detection

### Feature Distribution Monitoring

```python
from scipy import stats

def detect_drift(
    reference: pd.Series,
    current: pd.Series,
    threshold: float = 0.05,
) -> dict:
    """Detect distribution drift using KS test.

    Args:
        reference: Reference (training) distribution
        current: Current (production) distribution
        threshold: p-value threshold for drift detection

    Returns:
        Drift detection result
    """
    statistic, p_value = stats.ks_2samp(reference, current)

    return {
        "drift_detected": p_value < threshold,
        "ks_statistic": statistic,
        "p_value": p_value,
    }

# Monitor key features
MONITORED_FEATURES = [
    "price_per_ping",
    "building_age",
    "area_ping",
    "floor_ratio",  # floor / total_floors
]
```

### Drift Alert Thresholds

| Feature | Warning | Alert |
|---------|---------|-------|
| price_per_ping | p<0.1 | p<0.05 |
| building_age | p<0.1 | p<0.05 |
| area_ping | p<0.1 | p<0.05 |
| Quality grade distribution | >5% shift | >10% shift |

---

## Validation Commands

```bash
# Run data validation
python -m src.data_collection.validate --input data/raw/

# Check deduplication metrics
python -m src.dedup.metrics --db data/canonical_properties.db

# Detect data drift
python -m src.monitoring.drift_detection --reference data/reference.parquet

# Full data quality report
python -m src.data_collection.quality_report --output reports/data_quality.html
```

---

## Violation Handling

| Violation | Severity | Action |
|-----------|----------|--------|
| LvrFilter not applied | CRITICAL | Block processing |
| PING_TO_SQM wrong value | CRITICAL | Block processing |
| Deduplication rate <90% | HIGH | Investigation required |
| Completeness below target | HIGH | Warning, investigate |
| Data drift detected | MEDIUM | Alert, investigate |
| Value range violation | MEDIUM | Log and review |
| Consistency check failure | MEDIUM | Review and fix |
