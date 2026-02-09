# Incremental Updates

Change detection and delta processing for property data systems.

## Update Patterns

### Full Refresh vs Incremental

| Pattern | Use Case | Pros | Cons |
|---------|----------|------|------|
| Full Refresh | Small data, simple | Simple, no drift | Slow, wasteful |
| Incremental | Large data, frequent | Fast, efficient | Complex logic |
| Hybrid | Mixed workloads | Balanced | Most complex |

## Change Detection

### Hash-Based Detection

```python
import hashlib
from typing import Optional

def compute_record_hash(record: dict, columns: list[str]) -> str:
    """
    Compute hash of record for change detection.

    Only includes specified columns to ignore metadata changes.
    """
    values = [str(record.get(c, "")) for c in columns]
    content = "|".join(values)
    return hashlib.sha256(content.encode()).hexdigest()[:16]


class ChangeDetector:
    """Detect changes between old and new data."""

    HASH_COLUMNS = [
        "address", "total_price", "building_area", "floor",
        "total_floors", "rooms", "building_age",
    ]

    def __init__(self, conn):
        self.conn = conn

    def get_existing_hashes(self, table: str) -> dict[str, str]:
        """Get id -> hash mapping for existing records."""
        cursor = self.conn.execute(
            f"SELECT id, content_hash FROM {table}"
        )
        return {row["id"]: row["content_hash"] for row in cursor}

    def detect_changes(
        self,
        new_records: list[dict],
        table: str,
    ) -> dict[str, list[dict]]:
        """
        Detect inserts, updates, and deletes.

        Returns: {"insert": [...], "update": [...], "delete": [...]}
        """
        existing = self.get_existing_hashes(table)
        new_ids = set()

        result = {"insert": [], "update": [], "delete": []}

        for record in new_records:
            record_id = record["id"]
            new_ids.add(record_id)

            new_hash = compute_record_hash(record, self.HASH_COLUMNS)
            record["content_hash"] = new_hash

            if record_id not in existing:
                result["insert"].append(record)
            elif existing[record_id] != new_hash:
                result["update"].append(record)
            # else: unchanged, skip

        # Detect deletes
        deleted_ids = set(existing.keys()) - new_ids
        result["delete"] = [{"id": id} for id in deleted_ids]

        return result
```

### Timestamp-Based Detection

```python
from datetime import datetime

class TimestampTracker:
    """Track updates using timestamps."""

    def __init__(self, conn):
        self.conn = conn

    def get_last_update(self, table: str) -> Optional[datetime]:
        """Get timestamp of most recent record."""
        cursor = self.conn.execute(
            f"SELECT MAX(updated_at) FROM {table}"
        )
        result = cursor.fetchone()[0]
        return datetime.fromisoformat(result) if result else None

    def get_new_records(
        self,
        source_df,
        since: datetime,
        date_column: str = "transaction_date",
    ):
        """Get records newer than timestamp."""
        return source_df[source_df[date_column] > since]
```

## Incremental Load Strategies

### Upsert Pattern

```python
def upsert_records(
    conn,
    table: str,
    records: list[dict],
    key_columns: list[str] = ["id"],
):
    """
    Insert or update records based on key.

    Uses SQLite's INSERT OR REPLACE.
    """
    if not records:
        return 0

    columns = list(records[0].keys())
    placeholders = ",".join("?" for _ in columns)
    column_str = ",".join(columns)

    sql = f"INSERT OR REPLACE INTO {table} ({column_str}) VALUES ({placeholders})"

    with conn:
        conn.executemany(sql, [
            tuple(r[c] for c in columns) for r in records
        ])

    return len(records)
```

### Merge Pattern

```python
def merge_records(
    conn,
    table: str,
    records: list[dict],
    key_column: str = "id",
    update_columns: list[str] = None,
):
    """
    Merge new records with existing, updating only specified columns.
    """
    if not records:
        return {"inserted": 0, "updated": 0}

    stats = {"inserted": 0, "updated": 0}

    for record in records:
        key_value = record[key_column]

        # Check existence
        cursor = conn.execute(
            f"SELECT 1 FROM {table} WHERE {key_column} = ?",
            (key_value,)
        )

        if cursor.fetchone():
            # Update
            if update_columns:
                set_clause = ",".join(f"{c}=?" for c in update_columns)
                values = [record[c] for c in update_columns]
                conn.execute(
                    f"UPDATE {table} SET {set_clause} WHERE {key_column} = ?",
                    (*values, key_value)
                )
            stats["updated"] += 1
        else:
            # Insert
            columns = ",".join(record.keys())
            placeholders = ",".join("?" for _ in record)
            conn.execute(
                f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
                tuple(record.values())
            )
            stats["inserted"] += 1

    conn.commit()
    return stats
```

## 591 Listing Updates

### Active Listing Tracking

```python
from datetime import datetime, timedelta

class ListingTracker:
    """Track 591 listing lifecycle."""

    def __init__(self, conn):
        self.conn = conn

    def update_from_scrape(self, scraped_listings: list[dict]) -> dict:
        """
        Update database from scrape results.

        1. Mark seen listings as active, update last_seen
        2. Mark unseen listings as inactive (delisted)
        3. Insert new listings
        """
        stats = {"new": 0, "updated": 0, "delisted": 0}
        scraped_ids = {l["id"] for l in scraped_listings}
        now = datetime.now().isoformat()

        # Get currently active listings
        cursor = self.conn.execute(
            "SELECT id FROM listings WHERE is_active = 1"
        )
        active_ids = {row["id"] for row in cursor}

        # Process scraped listings
        for listing in scraped_listings:
            listing_id = listing["id"]
            listing["last_seen"] = now

            if listing_id in active_ids:
                # Update existing
                self._update_listing(listing)
                stats["updated"] += 1
            else:
                # New listing
                listing["first_seen"] = now
                listing["is_active"] = 1
                self._insert_listing(listing)
                stats["new"] += 1

        # Mark delisted (not in scraped but was active)
        delisted_ids = active_ids - scraped_ids
        if delisted_ids:
            placeholders = ",".join("?" for _ in delisted_ids)
            self.conn.execute(
                f"""UPDATE listings
                    SET is_active = 0, delisted_at = ?
                    WHERE id IN ({placeholders})""",
                (now, *delisted_ids)
            )
            stats["delisted"] = len(delisted_ids)

        self.conn.commit()
        return stats

    def _update_listing(self, listing: dict):
        """Update existing listing."""
        self.conn.execute(
            """UPDATE listings
               SET asking_price = ?, last_seen = ?
               WHERE id = ?""",
            (listing["asking_price"], listing["last_seen"], listing["id"])
        )

    def _insert_listing(self, listing: dict):
        """Insert new listing."""
        columns = ",".join(listing.keys())
        placeholders = ",".join("?" for _ in listing)
        self.conn.execute(
            f"INSERT INTO listings ({columns}) VALUES ({placeholders})",
            tuple(listing.values())
        )
```

### Price History Tracking

```python
class PriceHistoryTracker:
    """Track price changes over time."""

    def __init__(self, conn):
        self.conn = conn
        self._ensure_table()

    def _ensure_table(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                listing_id TEXT NOT NULL,
                price REAL NOT NULL,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (listing_id) REFERENCES listings(id)
            )
        """)
        self.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_price_history_listing "
            "ON price_history(listing_id, recorded_at)"
        )

    def record_price(self, listing_id: str, price: float):
        """Record current price if changed."""
        # Get last recorded price
        cursor = self.conn.execute(
            """SELECT price FROM price_history
               WHERE listing_id = ?
               ORDER BY recorded_at DESC LIMIT 1""",
            (listing_id,)
        )
        row = cursor.fetchone()

        if row is None or row["price"] != price:
            self.conn.execute(
                "INSERT INTO price_history (listing_id, price) VALUES (?, ?)",
                (listing_id, price)
            )
            return True

        return False

    def get_price_drops(self, listing_id: str) -> list[dict]:
        """Get price drop history."""
        cursor = self.conn.execute(
            """SELECT price, recorded_at FROM price_history
               WHERE listing_id = ?
               ORDER BY recorded_at""",
            (listing_id,)
        )

        history = [dict(row) for row in cursor]
        drops = []

        for i in range(1, len(history)):
            if history[i]["price"] < history[i-1]["price"]:
                drops.append({
                    "from_price": history[i-1]["price"],
                    "to_price": history[i]["price"],
                    "drop_pct": (history[i-1]["price"] - history[i]["price"]) / history[i-1]["price"] * 100,
                    "date": history[i]["recorded_at"],
                })

        return drops

    def count_price_drops(self, listing_id: str) -> int:
        """Count number of price reductions."""
        return len(self.get_price_drops(listing_id))
```

## Scheduled Updates

```python
import schedule
import time
from datetime import datetime

class UpdateScheduler:
    """Schedule periodic data updates."""

    def __init__(self, config):
        self.config = config
        self.scraper = Scraper591(config.scraper)
        self.tracker = ListingTracker(config.db_conn)

    def run_scrape_update(self):
        """Run scrape and update database."""
        print(f"Starting scrape at {datetime.now()}")

        try:
            listings = list(self.scraper.search_listings())
            stats = self.tracker.update_from_scrape(listings)
            print(f"Scrape complete: {stats}")

        except Exception as e:
            print(f"Scrape failed: {e}")

    def run_lvr_update(self):
        """Check for new LVR data and process."""
        print(f"Checking LVR updates at {datetime.now()}")

        # Check for new quarterly files
        # Process if found
        pass

    def start(self):
        """Start scheduler."""
        # Scrape every 6 hours
        schedule.every(6).hours.do(self.run_scrape_update)

        # Check LVR quarterly
        schedule.every().day.at("03:00").do(self.run_lvr_update)

        print("Scheduler started")
        while True:
            schedule.run_pending()
            time.sleep(60)
```

## Related Topics

- `etl-pipelines.md` - Complete ETL patterns
- `database-design.md` - Schema for tracking
