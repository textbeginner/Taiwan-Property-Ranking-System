# Performance Enforcement Agent

## Agent Metadata
```yaml
name: performance-enforcement-agent
version: 1.0.0
priority: high
mandatory: false
trigger: performance_change, after_code_write
scope: performance_sensitive_code
depends_on:
  - coding-standards-enforcer
provides:
  - performance_benchmark_report
  - latency_analysis
  - memory_profile
  - optimization_recommendations
```

## Purpose
This agent enforces performance standards for the Taiwan Property Ranking System. It validates latency targets, memory usage, and algorithm efficiency. Invoked for performance-sensitive changes.

---

## Performance Targets

### API Endpoint Latency
| Endpoint | p50 | p95 | p99 | Alert |
|----------|-----|-----|-----|-------|
| GET /properties/{id}/predictions | <50ms | <200ms | <500ms | >500ms |
| GET /properties/search | <100ms | <500ms | <1s | >1s |
| GET /properties/ranking | <200ms | <800ms | <1.5s | >2s |
| POST /predictions/batch | <1s/100 | <3s/100 | <5s/100 | >10s/100 |

### Batch Processing
| Operation | Target | Maximum | Alert |
|-----------|--------|---------|-------|
| 5,000 predictions | <5min | <8min | >10min |
| Full retraining | <2hr | <4hr | >6hr |
| Data ingestion (1 quarter) | <10min | <20min | >30min |

### Memory Limits
| Context | Limit | Action |
|---------|-------|--------|
| API worker process | <512MB | Optimize |
| Batch prediction job | <4GB | Stream data |
| Model training | <16GB | Use sampling |
| Scraping worker | <256MB | Limit concurrent |

---

## Code Patterns

### N+1 Query Prevention
```python
# WRONG - N+1 queries
properties = db.query(Property).all()
for p in properties:
    predictions = db.query(Prediction).filter_by(property_id=p.id).all()

# CORRECT - Eager loading
from sqlalchemy.orm import joinedload

properties = (
    db.query(Property)
    .options(joinedload(Property.predictions))
    .all()
)
```

### Efficient Pagination
```python
# WRONG - Loading all then slicing
all_items = db.query(Property).all()
page_items = all_items[offset:offset+limit]

# CORRECT - Database-level pagination
page_items = (
    db.query(Property)
    .offset(offset)
    .limit(limit)
    .all()
)
```

### Streaming Large Data
```python
# WRONG - Load all into memory
def export_all_predictions():
    predictions = db.query(Prediction).all()  # May be millions
    return [p.to_dict() for p in predictions]

# CORRECT - Generator/streaming
def export_predictions_stream():
    query = db.query(Prediction).yield_per(1000)
    for prediction in query:
        yield prediction.to_dict()
```

### Caching Expensive Operations
```python
from functools import lru_cache
from cachetools import TTLCache
import redis

# In-memory cache for hot data
prediction_cache = TTLCache(maxsize=10000, ttl=3600)

# Redis for shared cache
redis_client = redis.Redis(host="localhost", port=6379)

@lru_cache(maxsize=1000)
def get_community_stats(community_id: str) -> dict:
    """Cache community statistics (immutable for short periods)."""
    return compute_community_stats(community_id)

async def get_prediction_cached(property_id: str) -> dict:
    """Cache predictions with TTL."""
    cache_key = f"prediction:{property_id}"

    # Check cache first
    cached = redis_client.get(cache_key)
    if cached:
        return json.loads(cached)

    # Compute and cache
    result = await compute_prediction(property_id)
    redis_client.setex(cache_key, 3600, json.dumps(result))
    return result
```

---

## Database Performance

### Index Requirements
```python
# Every query pattern must have an index

# If querying by district + price range:
Index("ix_property_district_price", Property.district, Property.price_per_ping)

# If querying by community + date:
Index("ix_transaction_community_date", Transaction.community_id, Transaction.transaction_date)

# If filtering by quality grade:
Index("ix_prediction_grade", Prediction.quality_grade)
```

### Query Analysis
```python
# Enable query logging in development
import logging
logging.getLogger("sqlalchemy.engine").setLevel(logging.INFO)

# Use EXPLAIN ANALYZE for slow queries
from sqlalchemy import text
result = db.execute(text("EXPLAIN ANALYZE SELECT ..."))
```

### Batch Insert Optimization
```python
# WRONG - Individual inserts
for item in items:
    db.add(Item(**item))
    db.commit()

# CORRECT - Bulk insert
from sqlalchemy import insert
db.execute(insert(Item), items)
db.commit()
```

---

## ML Performance

### Model Inference Optimization
```python
# Pre-load models at startup
class ModelRegistry:
    _models: dict[str, Any] = {}

    @classmethod
    def get_model(cls, name: str) -> Any:
        if name not in cls._models:
            cls._models[name] = load_model(name)
        return cls._models[name]

# Batch predictions
def predict_batch(features: np.ndarray) -> np.ndarray:
    """Batch prediction is faster than individual."""
    model = ModelRegistry.get_model("ensemble")
    return model.predict(features)  # Single call for all
```

### Kernel Regression Optimization
```python
# Use vectorized operations
def calculate_weights_vectorized(
    target: np.ndarray,
    candidates: np.ndarray,
    bandwidths: np.ndarray,
) -> np.ndarray:
    """Vectorized kernel weight calculation."""
    # Broadcasting for efficiency
    distances = (candidates - target) / bandwidths
    weights = np.exp(-0.5 * np.sum(distances ** 2, axis=1))
    return weights / weights.sum()
```

### Memory-Efficient Feature Engineering
```python
# Process in chunks
def engineer_features(data: pd.DataFrame, chunk_size: int = 10000) -> pd.DataFrame:
    """Memory-efficient feature engineering."""
    chunks = []
    for i in range(0, len(data), chunk_size):
        chunk = data.iloc[i:i+chunk_size].copy()
        chunk = _add_features(chunk)
        chunks.append(chunk)

    return pd.concat(chunks, ignore_index=True)
```

---

## Frontend Performance

### Component Optimization
```typescript
// Memoize expensive components
const PropertyCard = React.memo(({ listing, onSelect }: Props) => {
  // Only re-render when props actually change
  return <div>...</div>;
});

// Memoize expensive calculations
const sortedListings = useMemo(() => {
  return [...listings].sort((a, b) => a.diff_pct - b.diff_pct);
}, [listings]);

// Memoize callbacks
const handleSelect = useCallback((id: string) => {
  setSelectedId(id);
}, []);
```

### Data Fetching Optimization
```typescript
// Use SWR or React Query for caching
import useSWR from 'swr';

function PropertyList() {
  const { data, error, isLoading } = useSWR(
    '/api/properties',
    fetcher,
    {
      revalidateOnFocus: false,
      dedupingInterval: 60000,  // 1 minute
    }
  );
}

// Pagination/infinite scroll
function InfinitePropertyList() {
  const { data, size, setSize } = useSWRInfinite(
    (index) => `/api/properties?page=${index + 1}`,
    fetcher
  );
}
```

### Bundle Size
- Target: <250KB initial JS bundle
- Lazy load routes
- Tree-shake unused code
- Use dynamic imports for heavy components

---

## Performance Testing

### Benchmark Requirements
```python
# tests/benchmarks/test_prediction_performance.py
import pytest
from pytest_benchmark.fixture import BenchmarkFixture

def test_single_prediction_latency(benchmark: BenchmarkFixture, model, sample_listing):
    """Single prediction must complete in <50ms."""
    result = benchmark.pedantic(
        model.predict_single,
        args=(sample_listing,),
        rounds=100,
        warmup_rounds=5,
    )

    assert benchmark.stats.stats.mean < 0.05  # 50ms

def test_batch_prediction_throughput(benchmark: BenchmarkFixture, model, sample_listings):
    """Batch of 100 predictions must complete in <1s."""
    result = benchmark(model.predict_batch, sample_listings[:100])

    assert benchmark.stats.stats.mean < 1.0  # 1 second
```

### Load Testing
```bash
# Using locust for API load testing
locust -f tests/load/locustfile.py --headless -u 100 -r 10 -t 5m

# Target: Handle 100 concurrent users without degradation
```

### Memory Profiling
```python
# Use memory_profiler for memory analysis
from memory_profiler import profile

@profile
def memory_intensive_function():
    # Function code here
    pass

# Run with: python -m memory_profiler script.py
```

---

## Optimization Checklist

### Before Performance-Sensitive Changes
- [ ] Baseline metrics captured
- [ ] Performance test cases ready
- [ ] Profiling enabled for target functions

### During Implementation
- [ ] Use efficient algorithms (O(n) preferred)
- [ ] Avoid N+1 queries
- [ ] Use appropriate caching
- [ ] Stream large data sets
- [ ] Batch operations where possible

### After Implementation
- [ ] Run performance benchmarks
- [ ] Compare against baseline
- [ ] Verify latency targets met
- [ ] Check memory usage
- [ ] Document any regressions

---

## Violation Handling

| Violation | Severity | Action |
|-----------|----------|--------|
| p99 > alert threshold | HIGH | Investigation required |
| N+1 query introduced | HIGH | Block until fixed |
| Memory leak detected | HIGH | Block until fixed |
| Missing pagination | MEDIUM | Warning, fix before merge |
| Cache missing for hot path | MEDIUM | Warning |
| Missing index for query | MEDIUM | Add index |
| Large bundle size increase | LOW | Review necessity |

---

## Commands

```bash
# Run benchmarks
pytest tests/benchmarks/ --benchmark-only

# Profile memory
python -m memory_profiler src/script.py

# Analyze query performance
python -m scripts.analyze_queries

# Check bundle size
cd frontend && npm run analyze
```
