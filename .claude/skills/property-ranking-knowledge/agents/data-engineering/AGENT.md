---
name: data-engineering-agent
description: |
  Data engineering practices for Taiwan property ranking system.
  Database design, ETL pipelines, data validation, and geospatial processing.
parent: property-ranking-knowledge
version: 1.0.0
---

# Data Engineering Sub-Agent

Data infrastructure and pipeline design for property data systems.

## Available Topics

| Topic | File | Use For |
|-------|------|---------|
| Database Design | `database-design.md` | SQLite optimization, schema design, indexing |
| ETL Pipelines | `etl-pipelines.md` | Data extraction, transformation, loading |
| Data Validation | `data-validation.md` | Pydantic, Pandera, quality checks |
| Geospatial Processing | `geospatial-processing.md` | Coordinates, spatial queries, geocoding |
| Incremental Updates | `incremental-updates.md` | Change detection, delta processing |

## Quick Reference

### Data Flow
```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  591 Scraper    │────▶│  Raw Storage    │────▶│  Cleaned DB     │
│  實價登錄 CSV   │     │  (staging)      │     │  (production)   │
└─────────────────┘     └─────────────────┘     └─────────────────┘
         │                      │                      │
         ▼                      ▼                      ▼
    Extraction            Validation            Feature Store
    Rate limiting         Type checking         ML-ready data
    Deduplication         Range checks          Indexes
```

### Key Data Sources
```python
# 591.com.tw scraping
SCRAPER_TABLES = ["listings", "listing_history", "agents"]

# Government real estate data (實價登錄)
LVR_TABLES = ["transactions", "buildings", "land"]

# Derived data
DERIVED_TABLES = ["features", "predictions", "rankings"]
```

### Critical Processing Rules
1. **LvrFilter FIRST**: Always filter special transactions before any processing
2. **Price includes parking**: Never subtract parking from total price
3. **Age at prediction time**: Recalculate building age, don't use transaction-time age

## Topic Loading

To load a specific topic:
```
Read agents/data-engineering/{topic}.md
```

Example:
- For SQLite: `Read database-design.md`
- For ETL: `Read etl-pipelines.md`
- For Pydantic: `Read data-validation.md`

## Related Sub-Agents

- `software-engineering/` - Python patterns, testing
- `ml-statistics/` - Feature engineering
