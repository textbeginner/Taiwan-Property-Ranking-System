# Python Best Practices

Modern Python development patterns for property data systems.

## Type Hints

### Basic Annotations
```python
from typing import Optional, Union
from datetime import datetime

def calculate_building_age(
    completion_year: int,
    prediction_date: Optional[datetime] = None
) -> int:
    """
    Calculate building age at prediction time.

    Args:
        completion_year: ROC year of building completion
        prediction_date: Date for age calculation (default: now)

    Returns:
        Building age in years
    """
    if prediction_date is None:
        prediction_date = datetime.now()

    western_year = completion_year + 1911
    return prediction_date.year - western_year
```

### Dataclasses
```python
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class PropertyListing:
    """Immutable property listing data."""
    id: str
    address: str
    asking_price: float  # in 萬
    area_ping: float

    # Optional fields with defaults
    floor: Optional[int] = None
    total_floors: Optional[int] = None
    building_age: Optional[int] = None

    # Computed fields
    price_per_ping: float = field(init=False)

    def __post_init__(self):
        self.price_per_ping = self.asking_price / self.area_ping if self.area_ping > 0 else 0


@dataclass(frozen=True)  # Immutable
class PredictionResult:
    """Prediction result with confidence interval."""
    point_estimate: float
    ci_lower: float
    ci_upper: float
    quality_grade: str
    n_eff: float
```

### Protocols and Generics
```python
from typing import Protocol, TypeVar, Generic
import numpy as np

# Protocol: structural typing
class Predictor(Protocol):
    def fit(self, X: np.ndarray, y: np.ndarray) -> "Predictor": ...
    def predict(self, X: np.ndarray) -> np.ndarray: ...

# Generic type
T = TypeVar("T")

class Repository(Generic[T]):
    def get(self, id: str) -> Optional[T]: ...
    def save(self, item: T) -> None: ...
    def list_all(self) -> list[T]: ...

# Usage
class ListingRepository(Repository[PropertyListing]):
    ...
```

## Async Patterns

### Async Web Scraping
```python
import asyncio
import httpx
from typing import AsyncGenerator

async def fetch_listing_details(
    session: httpx.AsyncClient,
    listing_ids: list[str],
    delay: float = 1.0
) -> AsyncGenerator[dict, None]:
    """
    Fetch listing details with rate limiting.

    Yields results as they complete.
    """
    for listing_id in listing_ids:
        try:
            response = await session.get(f"/api/listing/{listing_id}")
            response.raise_for_status()
            yield response.json()
        except httpx.HTTPError as e:
            yield {"id": listing_id, "error": str(e)}

        await asyncio.sleep(delay)


async def scrape_all_listings(listing_ids: list[str]) -> list[dict]:
    """Main scraping function."""
    async with httpx.AsyncClient() as client:
        results = []
        async for result in fetch_listing_details(client, listing_ids):
            results.append(result)
        return results


# Run async code
if __name__ == "__main__":
    results = asyncio.run(scrape_all_listings(["id1", "id2", "id3"]))
```

### Async with Semaphore
```python
import asyncio

async def bounded_fetch(
    session: httpx.AsyncClient,
    url: str,
    semaphore: asyncio.Semaphore
) -> dict:
    """Fetch with concurrency limit."""
    async with semaphore:
        response = await session.get(url)
        return response.json()


async def fetch_many(urls: list[str], max_concurrent: int = 5) -> list[dict]:
    """Fetch many URLs with bounded concurrency."""
    semaphore = asyncio.Semaphore(max_concurrent)

    async with httpx.AsyncClient() as client:
        tasks = [bounded_fetch(client, url, semaphore) for url in urls]
        return await asyncio.gather(*tasks, return_exceptions=True)
```

## Error Handling

### Custom Exceptions
```python
class PropertySystemError(Exception):
    """Base exception for property system."""
    pass


class ScrapingError(PropertySystemError):
    """Error during web scraping."""
    def __init__(self, url: str, status_code: int, message: str):
        self.url = url
        self.status_code = status_code
        super().__init__(f"Scraping failed for {url}: {status_code} - {message}")


class InsufficientDataError(PropertySystemError):
    """Not enough data for reliable estimation."""
    def __init__(self, scope: str, n_samples: int, min_required: int):
        self.scope = scope
        self.n_samples = n_samples
        super().__init__(
            f"Insufficient data in {scope}: {n_samples} samples (need {min_required})"
        )
```

### Result Pattern
```python
from dataclasses import dataclass
from typing import Generic, TypeVar, Union

T = TypeVar("T")
E = TypeVar("E", bound=Exception)

@dataclass
class Ok(Generic[T]):
    value: T

@dataclass
class Err(Generic[E]):
    error: E

Result = Union[Ok[T], Err[E]]

def estimate_price(listing: PropertyListing) -> Result[PredictionResult, InsufficientDataError]:
    """
    Estimate price with explicit error handling.
    """
    candidates = find_comparables(listing)

    if len(candidates) < 5:
        return Err(InsufficientDataError("local", len(candidates), 5))

    prediction = compute_prediction(candidates)
    return Ok(prediction)


# Usage
result = estimate_price(listing)
match result:
    case Ok(prediction):
        print(f"Estimated: {prediction.point_estimate}")
    case Err(error):
        print(f"Error: {error}")
```

## Context Managers

```python
from contextlib import contextmanager
from typing import Generator
import sqlite3

@contextmanager
def database_connection(db_path: str) -> Generator[sqlite3.Connection, None, None]:
    """Database connection context manager."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# Usage
with database_connection("properties.db") as conn:
    cursor = conn.execute("SELECT * FROM listings WHERE price < ?", (1000,))
    listings = cursor.fetchall()
```

## Configuration Management

### Pydantic Settings
```python
from pydantic_settings import BaseSettings
from pydantic import Field

class ScraperSettings(BaseSettings):
    """Scraper configuration from environment."""

    base_delay: float = Field(default=3.0, description="Base delay between requests")
    jitter_factor: float = Field(default=0.2, description="Random jitter ±%")
    max_retries: int = Field(default=3)
    timeout: float = Field(default=30.0)

    # Load from environment
    user_agent: str = Field(default="Mozilla/5.0...")

    class Config:
        env_prefix = "SCRAPER_"
        env_file = ".env"


class MLSettings(BaseSettings):
    """ML model configuration."""

    n_folds: int = Field(default=5)
    use_gpu: bool = Field(default=True)
    random_state: int = Field(default=42)

    class Config:
        env_prefix = "ML_"


# Usage
settings = ScraperSettings()
print(settings.base_delay)  # 3.0 or from SCRAPER_BASE_DELAY env var
```

## Logging

```python
import logging
import structlog

# Configure structlog
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.JSONRenderer(),
    ],
    logger_factory=structlog.stdlib.LoggerFactory(),
)

logger = structlog.get_logger(__name__)

def scrape_listing(listing_id: str) -> dict:
    """Scrape with structured logging."""
    logger.info("scraping_started", listing_id=listing_id)

    try:
        result = fetch_listing(listing_id)
        logger.info(
            "scraping_completed",
            listing_id=listing_id,
            price=result.get("price"),
        )
        return result
    except Exception as e:
        logger.error(
            "scraping_failed",
            listing_id=listing_id,
            error=str(e),
            exc_info=True,
        )
        raise
```

## Performance Tips

### Use __slots__
```python
class CompactListing:
    """Memory-efficient listing with __slots__."""
    __slots__ = ("id", "address", "price", "area")

    def __init__(self, id: str, address: str, price: float, area: float):
        self.id = id
        self.address = address
        self.price = price
        self.area = area
```

### Generators for Large Data
```python
from typing import Iterator

def process_large_csv(path: str, chunk_size: int = 10000) -> Iterator[pd.DataFrame]:
    """Process large CSV in chunks."""
    for chunk in pd.read_csv(path, chunksize=chunk_size):
        # Process each chunk
        processed = transform_chunk(chunk)
        yield processed


# Usage - memory efficient
for chunk in process_large_csv("large_data.csv"):
    save_to_database(chunk)
```

## Related Topics

- `testing-strategies.md` - Testing Python code
- `code-quality.md` - Linting and formatting
