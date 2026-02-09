# Data Validation

Schema validation with Pydantic and Pandera for property data quality.

## Pydantic Models

### Property Listing Validation

```python
from pydantic import BaseModel, Field, validator, model_validator
from typing import Optional
from datetime import datetime
from enum import Enum

class BuildingType(str, Enum):
    APARTMENT = "大樓"
    MANSION = "華廈"
    WALK_UP = "公寓"
    TOWNHOUSE = "透天"


class PropertyListing(BaseModel):
    """Validated property listing from 591."""

    id: str = Field(..., min_length=1)
    address: str = Field(..., min_length=5)
    district: str = Field(..., min_length=2)

    # Pricing
    asking_price: float = Field(..., gt=0, le=100000, description="Price in 萬")
    price_per_ping: Optional[float] = Field(None, gt=0, le=500)

    # Property details
    area_ping: float = Field(..., gt=0, le=1000, description="Area in ping")
    floor: Optional[int] = Field(None, ge=-5, le=100)
    total_floors: Optional[int] = Field(None, ge=1, le=100)
    rooms: Optional[int] = Field(None, ge=0, le=20)
    building_age: Optional[int] = Field(None, ge=0, le=100)
    building_type: Optional[BuildingType] = None

    # Location
    lat: Optional[float] = Field(None, ge=20, le=26)
    lon: Optional[float] = Field(None, ge=118, le=123)

    # Metadata
    first_seen: datetime = Field(default_factory=datetime.now)

    @validator("price_per_ping", pre=True, always=True)
    def calculate_price_per_ping(cls, v, values):
        """Calculate price per ping if not provided."""
        if v is None and "asking_price" in values and "area_ping" in values:
            return values["asking_price"] / values["area_ping"]
        return v

    @model_validator(mode="after")
    def validate_floor_relationship(self):
        """Floor must not exceed total floors."""
        if self.floor and self.total_floors:
            if self.floor > self.total_floors:
                raise ValueError(
                    f"floor ({self.floor}) cannot exceed total_floors ({self.total_floors})"
                )
        return self

    class Config:
        use_enum_values = True


class Transaction(BaseModel):
    """Validated transaction from 實價登錄."""

    id: str
    transaction_date: datetime
    address: str = Field(..., min_length=5)
    district: str

    # Pricing (MUST include parking)
    total_price: float = Field(..., gt=0, description="Total price in 萬 (with parking)")
    price_per_ping: float = Field(..., gt=1, le=500)

    # Property
    area_ping: float = Field(..., gt=0, le=1000)
    floor: Optional[int] = Field(None, ge=-5, le=100)
    total_floors: Optional[int] = Field(None, ge=1, le=100)
    completion_year: Optional[int] = Field(None, ge=50, le=120, description="ROC year")

    # Derived
    building_age_at_transaction: Optional[int] = None

    @validator("completion_year")
    def validate_roc_year(cls, v):
        """Validate ROC year range (50-120 = 1961-2031)."""
        if v is not None and not (50 <= v <= 120):
            raise ValueError(f"Invalid ROC year: {v}")
        return v
```

### Validation Usage

```python
from pydantic import ValidationError

def validate_listing(data: dict) -> PropertyListing:
    """Validate and parse listing data."""
    try:
        return PropertyListing(**data)
    except ValidationError as e:
        # Log validation errors
        for error in e.errors():
            field = ".".join(str(x) for x in error["loc"])
            print(f"Validation error in {field}: {error['msg']}")
        raise


# Batch validation
def validate_listings(data_list: list[dict]) -> tuple[list[PropertyListing], list[dict]]:
    """Validate batch of listings, separating valid from invalid."""
    valid = []
    invalid = []

    for data in data_list:
        try:
            valid.append(PropertyListing(**data))
        except ValidationError as e:
            invalid.append({"data": data, "errors": e.errors()})

    return valid, invalid
```

## Pandera DataFrame Validation

### Schema Definition

```python
import pandera as pa
from pandera import Column, Check, Index

transaction_schema = pa.DataFrameSchema(
    columns={
        "id": Column(str, nullable=False, unique=True),
        "transaction_date": Column("datetime64[ns]", nullable=False),
        "district": Column(str, nullable=False),

        "total_price": Column(
            float,
            nullable=False,
            checks=[
                Check.greater_than(0),
                Check.less_than_or_equal_to(100000),
            ]
        ),

        "price_per_ping": Column(
            float,
            nullable=False,
            checks=[
                Check.greater_than(1),
                Check.less_than_or_equal_to(500),
            ]
        ),

        "area_ping": Column(
            float,
            nullable=False,
            checks=[
                Check.greater_than(0),
                Check.less_than_or_equal_to(1000),
            ]
        ),

        "floor": Column(
            "Int64",  # Nullable integer
            nullable=True,
            checks=[
                Check.greater_than_or_equal_to(-5),
                Check.less_than_or_equal_to(100),
            ]
        ),

        "total_floors": Column(
            "Int64",
            nullable=True,
            checks=[
                Check.greater_than_or_equal_to(1),
                Check.less_than_or_equal_to(100),
            ]
        ),

        "building_age": Column(
            "Int64",
            nullable=True,
            checks=[
                Check.greater_than_or_equal_to(0),
                Check.less_than_or_equal_to(100),
            ]
        ),

        "lat": Column(
            float,
            nullable=True,
            checks=[
                Check.in_range(20, 26),
            ]
        ),

        "lon": Column(
            float,
            nullable=True,
            checks=[
                Check.in_range(118, 123),
            ]
        ),
    },

    # DataFrame-level checks
    checks=[
        # Floor <= total_floors
        Check(
            lambda df: df["floor"].fillna(0) <= df["total_floors"].fillna(100),
            error="floor cannot exceed total_floors"
        ),

        # Price per ping consistency
        Check(
            lambda df: abs(
                df["price_per_ping"] - df["total_price"] / df["area_ping"]
            ) < 0.1,
            error="price_per_ping inconsistent with total_price/area_ping"
        ),
    ],

    # Allow extra columns
    strict=False,
)


# Usage
def validate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Validate DataFrame against schema."""
    try:
        validated = transaction_schema.validate(df, lazy=True)
        return validated
    except pa.errors.SchemaErrors as e:
        print(f"Validation failed with {len(e.failure_cases)} errors:")
        print(e.failure_cases)
        raise
```

### Statistical Validation

```python
import pandera as pa

statistical_checks = pa.DataFrameSchema(
    columns={
        "price_per_ping": Column(
            float,
            checks=[
                # Statistical checks
                Check(
                    lambda s: s.mean() > 20,
                    error="Mean price too low - possible data issue"
                ),
                Check(
                    lambda s: s.std() < s.mean() * 2,
                    error="Price variance too high"
                ),
            ]
        ),
    }
)


def check_distribution(df: pd.DataFrame, column: str) -> dict:
    """Check distribution statistics."""
    series = df[column].dropna()

    return {
        "count": len(series),
        "mean": series.mean(),
        "std": series.std(),
        "min": series.min(),
        "max": series.max(),
        "q25": series.quantile(0.25),
        "q75": series.quantile(0.75),
        "iqr": series.quantile(0.75) - series.quantile(0.25),
        "outliers": (
            (series < series.quantile(0.01)) |
            (series > series.quantile(0.99))
        ).sum(),
    }
```

## Data Quality Checks

```python
from dataclasses import dataclass
from typing import Callable

@dataclass
class QualityCheck:
    name: str
    check_fn: Callable[[pd.DataFrame], bool]
    severity: str  # "error", "warning", "info"
    description: str


QUALITY_CHECKS = [
    QualityCheck(
        name="no_null_ids",
        check_fn=lambda df: df["id"].notna().all(),
        severity="error",
        description="All records must have ID",
    ),
    QualityCheck(
        name="valid_price_range",
        check_fn=lambda df: df["price_per_ping"].between(1, 500).all(),
        severity="error",
        description="Price per ping must be 1-500",
    ),
    QualityCheck(
        name="recent_transactions",
        check_fn=lambda df: (
            df["transaction_date"].max() > pd.Timestamp.now() - pd.Timedelta(days=90)
        ),
        severity="warning",
        description="Data should include recent transactions",
    ),
    QualityCheck(
        name="district_coverage",
        check_fn=lambda df: df["district"].nunique() >= 5,
        severity="info",
        description="Should cover multiple districts",
    ),
]


def run_quality_checks(df: pd.DataFrame) -> list[dict]:
    """Run all quality checks and return results."""
    results = []

    for check in QUALITY_CHECKS:
        try:
            passed = check.check_fn(df)
            results.append({
                "name": check.name,
                "passed": passed,
                "severity": check.severity,
                "description": check.description,
            })
        except Exception as e:
            results.append({
                "name": check.name,
                "passed": False,
                "severity": "error",
                "description": f"Check failed: {e}",
            })

    return results


def generate_quality_report(df: pd.DataFrame) -> str:
    """Generate markdown quality report."""
    results = run_quality_checks(df)

    report = "# Data Quality Report\n\n"

    # Summary
    passed = sum(1 for r in results if r["passed"])
    total = len(results)
    report += f"**Summary**: {passed}/{total} checks passed\n\n"

    # Details
    report += "## Check Results\n\n"
    report += "| Check | Status | Severity |\n|-------|--------|----------|\n"

    for r in results:
        status = "✓" if r["passed"] else "✗"
        report += f"| {r['name']} | {status} | {r['severity']} |\n"

    return report
```

## Validation Pipeline Integration

```python
class ValidatedPipeline:
    """ETL pipeline with integrated validation."""

    def __init__(self, config):
        self.config = config

    def extract(self) -> pd.DataFrame:
        raw_df = extract_lvr_data(self.config.raw_data_dir)
        return raw_df

    def validate_raw(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate raw data before transformation."""
        # Check required columns exist
        required = ["編號", "總價元", "建物移轉總面積平方公尺"]
        missing = set(required) - set(df.columns)
        if missing:
            raise ValueError(f"Missing columns: {missing}")

        return df

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        transformer = LvrTransformer()
        return transformer.transform(df)

    def validate_clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """Validate cleaned data."""
        validated = transaction_schema.validate(df)

        # Run quality checks
        results = run_quality_checks(validated)
        errors = [r for r in results if not r["passed"] and r["severity"] == "error"]

        if errors:
            raise ValueError(f"Quality checks failed: {errors}")

        return validated

    def load(self, df: pd.DataFrame) -> int:
        conn = sqlite3.connect(self.config.database_path)
        count = load_to_database(conn, df, "transactions")
        conn.close()
        return count

    def run(self) -> dict:
        """Run full validated pipeline."""
        raw_df = self.extract()
        raw_df = self.validate_raw(raw_df)

        clean_df = self.transform(raw_df)
        clean_df = self.validate_clean(clean_df)

        count = self.load(clean_df)

        return {
            "extracted": len(raw_df),
            "loaded": count,
        }
```

## Related Topics

- `etl-pipelines.md` - Complete ETL patterns
- `database-design.md` - Schema definitions
