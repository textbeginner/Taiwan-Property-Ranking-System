# Database Design

SQLite optimization and schema design for property data systems.

## Why SQLite?

| Feature | SQLite | PostgreSQL |
|---------|--------|------------|
| Setup | Zero config | Server required |
| Deployment | Single file | Separate service |
| Concurrency | Read-heavy OK | Full ACID |
| Performance | Fast for < 10GB | Better for large |
| Backup | Copy file | pg_dump |

**SQLite is ideal for**: Single-user analysis, prototyping, embedded apps

## Schema Design

### Core Tables

```sql
-- Property listings from 591
CREATE TABLE listings (
    id TEXT PRIMARY KEY,
    fingerprint TEXT NOT NULL,  -- For duplicate detection
    address TEXT NOT NULL,
    district TEXT NOT NULL,
    lat REAL,
    lon REAL,

    -- Pricing
    asking_price REAL NOT NULL,  -- 萬
    price_per_ping REAL,

    -- Property details
    area_ping REAL NOT NULL,
    floor INTEGER,
    total_floors INTEGER,
    rooms INTEGER,
    halls INTEGER,
    bathrooms INTEGER,
    building_age INTEGER,
    building_type TEXT,

    -- Parking
    has_parking INTEGER DEFAULT 0,
    parking_type TEXT,
    parking_price REAL,

    -- Metadata
    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active INTEGER DEFAULT 1,

    -- Indexes defined below
    UNIQUE(id)
);

-- Government transaction data (實價登錄)
CREATE TABLE transactions (
    id TEXT PRIMARY KEY,
    transaction_date DATE NOT NULL,
    address TEXT NOT NULL,
    district TEXT NOT NULL,
    lat REAL,
    lon REAL,

    -- Pricing
    total_price REAL NOT NULL,    -- 萬
    price_per_ping REAL NOT NULL,

    -- Property details
    building_area REAL NOT NULL,   -- sqm
    area_ping REAL NOT NULL,       -- calculated
    floor INTEGER,
    total_floors INTEGER,
    rooms INTEGER,
    building_age INTEGER,          -- At transaction time!
    completion_year INTEGER,       -- ROC year
    building_type TEXT,

    -- Metadata
    source_file TEXT,
    imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Filtering flags
    is_special_transaction INTEGER DEFAULT 0,

    UNIQUE(id)
);

-- Predictions cache
CREATE TABLE predictions (
    listing_id TEXT PRIMARY KEY REFERENCES listings(id),
    predicted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- ML prediction
    ml_prediction REAL,
    ml_ci_lower REAL,
    ml_ci_upper REAL,

    -- Kernel predictions
    community_prediction REAL,
    radius_100m_prediction REAL,
    radius_300m_prediction REAL,
    road_prediction REAL,

    -- Composite
    composite_prediction REAL,
    consistency_score REAL,

    -- Quality
    quality_grade TEXT,
    n_eff REAL
);
```

### Indexing Strategy

```sql
-- Spatial queries
CREATE INDEX idx_transactions_location ON transactions(district, lat, lon);
CREATE INDEX idx_listings_location ON listings(district, lat, lon);

-- Time-based queries
CREATE INDEX idx_transactions_date ON transactions(transaction_date DESC);
CREATE INDEX idx_listings_first_seen ON listings(first_seen DESC);

-- Fingerprint for duplicate detection
CREATE INDEX idx_listings_fingerprint ON listings(fingerprint);

-- Active listings query
CREATE INDEX idx_listings_active ON listings(is_active, district);

-- Covering index for common query
CREATE INDEX idx_transactions_covering ON transactions(
    district, transaction_date, price_per_ping, area_ping, building_age
);
```

## SQLite Optimization

### Connection Settings

```python
import sqlite3

def get_connection(db_path: str) -> sqlite3.Connection:
    """Optimized SQLite connection."""
    conn = sqlite3.connect(db_path)

    # Enable WAL mode for better concurrency
    conn.execute("PRAGMA journal_mode=WAL")

    # Larger cache for better read performance
    conn.execute("PRAGMA cache_size=-64000")  # 64MB

    # Memory-mapped I/O
    conn.execute("PRAGMA mmap_size=268435456")  # 256MB

    # Relaxed sync for faster writes (risky if power loss)
    conn.execute("PRAGMA synchronous=NORMAL")

    # Foreign keys
    conn.execute("PRAGMA foreign_keys=ON")

    # Use Row factory
    conn.row_factory = sqlite3.Row

    return conn
```

### Write Optimization

```python
def batch_insert(conn: sqlite3.Connection, table: str, records: list[dict]):
    """Batch insert with transaction."""
    if not records:
        return

    columns = records[0].keys()
    placeholders = ",".join("?" for _ in columns)
    column_str = ",".join(columns)

    sql = f"INSERT OR REPLACE INTO {table} ({column_str}) VALUES ({placeholders})"

    # Single transaction for all inserts
    with conn:
        conn.executemany(sql, [
            tuple(r[c] for c in columns) for r in records
        ])
```

### Query Optimization

```python
def find_comparable_transactions(
    conn: sqlite3.Connection,
    lat: float,
    lon: float,
    radius_km: float = 0.5,
    max_age_months: int = 24,
) -> list[dict]:
    """
    Find transactions within radius with covering index.

    Uses bounding box for initial filter, then precise distance.
    """
    # Approximate degrees for bounding box
    lat_delta = radius_km / 111.0
    lon_delta = radius_km / (111.0 * cos(radians(lat)))

    sql = """
    SELECT *,
           -- Haversine distance
           6371 * 2 * ASIN(SQRT(
               POWER(SIN((lat - ?) * PI() / 180 / 2), 2) +
               COS(? * PI() / 180) * COS(lat * PI() / 180) *
               POWER(SIN((lon - ?) * PI() / 180 / 2), 2)
           )) as distance_km
    FROM transactions
    WHERE lat BETWEEN ? AND ?
      AND lon BETWEEN ? AND ?
      AND transaction_date >= date('now', ? || ' months')
    HAVING distance_km <= ?
    ORDER BY transaction_date DESC
    """

    cursor = conn.execute(sql, (
        lat, lat, lon,
        lat - lat_delta, lat + lat_delta,
        lon - lon_delta, lon + lon_delta,
        f"-{max_age_months}",
        radius_km,
    ))

    return [dict(row) for row in cursor.fetchall()]
```

## Data Access Patterns

### Repository Pattern

```python
from dataclasses import dataclass
from typing import Optional
import sqlite3

@dataclass
class Transaction:
    id: str
    transaction_date: str
    address: str
    price_per_ping: float
    area_ping: float
    building_age: int


class TransactionRepository:
    """Repository for transaction data access."""

    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn

    def get_by_id(self, id: str) -> Optional[Transaction]:
        cursor = self.conn.execute(
            "SELECT * FROM transactions WHERE id = ?", (id,)
        )
        row = cursor.fetchone()
        return Transaction(**dict(row)) if row else None

    def find_by_district(
        self, district: str, limit: int = 100
    ) -> list[Transaction]:
        cursor = self.conn.execute(
            """SELECT * FROM transactions
               WHERE district = ?
               ORDER BY transaction_date DESC
               LIMIT ?""",
            (district, limit)
        )
        return [Transaction(**dict(row)) for row in cursor.fetchall()]

    def find_recent(self, days: int = 90) -> list[Transaction]:
        cursor = self.conn.execute(
            """SELECT * FROM transactions
               WHERE transaction_date >= date('now', ? || ' days')
               ORDER BY transaction_date DESC""",
            (f"-{days}",)
        )
        return [Transaction(**dict(row)) for row in cursor.fetchall()]
```

## Migration Strategy

```python
# migrations/001_initial.sql
-- Initial schema

CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ... initial tables ...

INSERT INTO schema_version (version) VALUES (1);


# migrations/002_add_predictions.sql
-- Add predictions table

CREATE TABLE IF NOT EXISTS predictions (
    listing_id TEXT PRIMARY KEY,
    -- ... fields ...
);

CREATE INDEX IF NOT EXISTS idx_predictions_quality
ON predictions(quality_grade);

INSERT INTO schema_version (version) VALUES (2);


# Python migrator
def migrate(conn: sqlite3.Connection, migrations_dir: Path):
    """Apply pending migrations."""
    # Get current version
    try:
        cursor = conn.execute(
            "SELECT MAX(version) FROM schema_version"
        )
        current = cursor.fetchone()[0] or 0
    except sqlite3.OperationalError:
        current = 0

    # Apply new migrations
    for migration_file in sorted(migrations_dir.glob("*.sql")):
        version = int(migration_file.stem.split("_")[0])
        if version > current:
            sql = migration_file.read_text()
            conn.executescript(sql)
            print(f"Applied migration {version}")
```

## Backup and Recovery

```python
import shutil
from datetime import datetime

def backup_database(db_path: str, backup_dir: str) -> str:
    """Create timestamped backup."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{backup_dir}/backup_{timestamp}.db"

    # Use SQLite backup API (handles WAL correctly)
    source = sqlite3.connect(db_path)
    dest = sqlite3.connect(backup_path)

    with dest:
        source.backup(dest)

    source.close()
    dest.close()

    return backup_path


def vacuum_database(conn: sqlite3.Connection):
    """Reclaim space and optimize."""
    conn.execute("VACUUM")
    conn.execute("ANALYZE")
```

## Related Topics

- `etl-pipelines.md` - Data loading patterns
- `data-validation.md` - Schema validation
