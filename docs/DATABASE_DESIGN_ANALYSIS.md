# Taiwan Property Ranking System - Database Design Analysis

## Executive Summary

This document provides a comprehensive analysis of the database design for the Taiwan Property Ranking System, evaluating it against best practices for **maintainability**, **flexibility**, **debuggability**, and **scalability**. The current design follows a multi-tier architecture with source data preservation, canonical entity resolution, and extensive audit trails.

---

## Current Architecture Overview

### Core Design Philosophy
```
┌─────────────────────────────────────────────────────────────────┐
│                    DATA FLOW ARCHITECTURE                        │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  [Platform APIs]     [Platform APIs]     [Platform APIs]        │
│       ↓                    ↓                   ↓                 │
│   ┌────────────────────────────────────────────────┐            │
│   │           SOURCE LISTINGS (Raw Data)           │  ← Layer 1 │
│   │  - Preserves original data exactly             │            │
│   │  - Platform-specific IDs                       │            │
│   │  - Field availability bitmask                  │            │
│   └────────────────────────────────────────────────┘            │
│                          ↓                                       │
│   ┌────────────────────────────────────────────────┐            │
│   │         CANONICAL PROPERTIES (Merged)          │  ← Layer 2 │
│   │  - Deduplicated entities                       │            │
│   │  - Confidence scores per field                 │            │
│   │  - Cross-platform reconciliation               │            │
│   └────────────────────────────────────────────────┘            │
│                          ↓                                       │
│   ┌────────────────────────────────────────────────┐            │
│   │          INFERENCE AUDIT TRAIL                 │  ← Layer 3 │
│   │  - All decisions logged                        │            │
│   │  - Reproducible pipelines                      │            │
│   └────────────────────────────────────────────────┘            │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Table Relationships
```
┌───────────────────┐        ┌───────────────────────┐
│  source_listings  │───────>│  canonical_properties │
└───────────────────┘        └───────────────────────┘
         │                             │
         ↓                             ↓
┌───────────────────┐        ┌───────────────────────┐
│   price_history   │        │   field_confidences   │
└───────────────────┘        └───────────────────────┘
         │
         ↓
┌────────────────────────────────────┐
│      inference_audit_trail         │
└────────────────────────────────────┘

┌───────────────────┐        ┌───────────────────────┐
│ agent_brokerages  │<───────│    agent_companies    │
└───────────────────┘        └───────────────────────┘
                                      │
                                      ↓
                             ┌───────────────────────┐
                             │    agent_branches     │
                             └───────────────────────┘
                                      │
                                      ↓
                             ┌───────────────────────┐
                             │        agents         │
                             └───────────────────────┘
```

---

## 1. Maintainability Analysis (易維護性)

### Current Strengths

| Aspect | Implementation | Rating |
|--------|---------------|--------|
| **Naming Conventions** | Consistent snake_case, clear table/column names | ★★★★★ |
| **Schema Documentation** | Inline comments explaining purpose | ★★★★☆ |
| **Trigger Usage** | Auto-timestamp, auto-calculation triggers | ★★★★★ |
| **Data Preservation** | `raw_data_json` preserves original responses | ★★★★★ |
| **Soft Deletes** | `is_active` flag instead of hard deletes | ★★★★★ |

### Recommendations for Improved Maintainability

#### 1.1 Schema Versioning
```sql
-- Add schema version tracking
CREATE TABLE IF NOT EXISTS schema_versions (
    version INTEGER PRIMARY KEY,
    description TEXT NOT NULL,
    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    checksum TEXT  -- SHA256 of migration SQL
);

-- Current version
INSERT INTO schema_versions (version, description)
VALUES (1, 'Initial schema with source listings and canonical properties');
```

#### 1.2 Data Type Standardization
```sql
-- Consider adding CHECK constraints for enum-like fields
ALTER TABLE source_listings ADD CONSTRAINT chk_building_type
CHECK (building_type IN ('公寓', '電梯大樓', '透天厝', '別墅', '套房', '其他'));

ALTER TABLE canonical_properties ADD CONSTRAINT chk_price_confidence
CHECK (price_confidence IN ('HIGH', 'MEDIUM', 'LOW', 'CONFLICT'));
```

#### 1.3 Centralized Configuration Table
```sql
-- For maintainable configuration values
CREATE TABLE IF NOT EXISTS system_config (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    data_type TEXT DEFAULT 'string',  -- 'string', 'integer', 'float', 'json'
    description TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Example configurations
INSERT INTO system_config (key, value, description) VALUES
('dedup_strong_threshold', '0.95', 'Minimum confidence for strong hash match'),
('dedup_medium_threshold', '0.85', 'Minimum confidence for medium hash match'),
('stale_listing_days', '90', 'Days after which listing is considered stale'),
('ml_min_completeness', '0.7', 'Minimum field completeness for ML readiness');
```

---

## 2. Flexibility Analysis (彈性)

### Current Strengths

| Aspect | Implementation | Rating |
|--------|---------------|--------|
| **Extended Fields Table** | `source_listing_extended_fields` for platform-specific data | ★★★★★ |
| **JSON Preservation** | Multiple `*_json` columns for complex data | ★★★★☆ |
| **Confidence Tracking** | Per-field confidence in `field_confidences` | ★★★★★ |
| **Mapping Tables** | `community_name_mapping`, `agent_company_mapping` | ★★★★★ |

### Recommendations for Enhanced Flexibility

#### 2.1 Generic Tagging System
```sql
-- Allow arbitrary tagging for any entity
CREATE TABLE IF NOT EXISTS entity_tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_type TEXT NOT NULL,  -- 'source_listing', 'canonical_property', 'agent'
    entity_id TEXT NOT NULL,    -- ID of the tagged entity
    tag_category TEXT NOT NULL, -- 'quality', 'feature', 'status', 'user_defined'
    tag_name TEXT NOT NULL,
    tag_value TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(entity_type, entity_id, tag_category, tag_name)
);

CREATE INDEX idx_entity_tags_lookup ON entity_tags(entity_type, entity_id);
CREATE INDEX idx_entity_tags_category ON entity_tags(tag_category, tag_name);

-- Example usage:
-- Tag a listing as 'suspicious'
-- INSERT INTO entity_tags VALUES (NULL, 'source_listing', '12345', 'quality', 'suspicious', 'true', CURRENT_TIMESTAMP);
```

#### 2.2 Pluggable Data Source Interface
```sql
-- Abstract data source registration
CREATE TABLE IF NOT EXISTS data_sources (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT UNIQUE NOT NULL,  -- 'sinyi', 'yungching', etc.
    source_type TEXT NOT NULL,         -- 'scraper', 'api', 'manual', 'import'

    -- Configuration
    config_json TEXT,                  -- Platform-specific settings
    field_mapping_json TEXT,           -- Maps source fields to standard fields

    -- Status
    is_active BOOLEAN DEFAULT TRUE,
    reliability_score REAL DEFAULT 0.8,

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Track which fields each source provides
CREATE TABLE IF NOT EXISTS source_field_capabilities (
    source_id INTEGER NOT NULL,
    field_name TEXT NOT NULL,
    availability_rate REAL,            -- Historical availability (0.0 to 1.0)
    data_quality_score REAL,           -- Quality of data when available
    last_verified TIMESTAMP,

    PRIMARY KEY (source_id, field_name),
    FOREIGN KEY (source_id) REFERENCES data_sources(id)
);
```

#### 2.3 Feature Flag System
```sql
-- Enable/disable features without code changes
CREATE TABLE IF NOT EXISTS feature_flags (
    flag_name TEXT PRIMARY KEY,
    is_enabled BOOLEAN DEFAULT FALSE,
    rollout_percentage REAL DEFAULT 100.0,  -- For gradual rollouts
    config_json TEXT,                        -- Feature-specific config
    description TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Examples:
INSERT INTO feature_flags (flag_name, is_enabled, description) VALUES
('use_agent_company_inference', TRUE, 'Enable agent company-based deduplication'),
('enable_photo_analysis', FALSE, 'Use ML to analyze listing photos'),
('use_new_fingerprint_algo', FALSE, 'Use v2 fingerprint algorithm');
```

---

## 3. Debuggability Analysis (易除錯)

### Current Strengths

| Aspect | Implementation | Rating |
|--------|---------------|--------|
| **Audit Trail** | `inference_audit_trail` logs all decisions | ★★★★★ |
| **Raw Data Preservation** | Complete original responses stored | ★★★★★ |
| **Timestamp Tracking** | `created_at`, `updated_at`, `first_seen_at`, `last_seen_at` | ★★★★★ |
| **Field Availability Mask** | Bitmask for quick field presence check | ★★★★☆ |

### Recommendations for Enhanced Debuggability

#### 3.1 Comprehensive Event Logging
```sql
-- System-wide event log for debugging
CREATE TABLE IF NOT EXISTS event_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    event_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    event_type TEXT NOT NULL,          -- 'scrape', 'dedup', 'inference', 'error', 'warning'
    event_category TEXT,               -- 'data_quality', 'performance', 'business_logic'

    -- Context
    source_platform TEXT,
    source_listing_id TEXT,
    canonical_id TEXT,

    -- Event details
    message TEXT NOT NULL,
    details_json TEXT,                 -- Structured additional info

    -- For error tracking
    error_code TEXT,
    stack_trace TEXT,

    -- Session tracking
    session_id TEXT,                   -- Link to scraping_sessions
    correlation_id TEXT                -- For tracing related events
);

CREATE INDEX idx_event_log_time ON event_log(event_time);
CREATE INDEX idx_event_log_type ON event_log(event_type);
CREATE INDEX idx_event_log_correlation ON event_log(correlation_id);
CREATE INDEX idx_event_log_listing ON event_log(source_listing_id);
```

#### 3.2 Data Lineage Tracking
```sql
-- Track the complete history of how data was transformed
CREATE TABLE IF NOT EXISTS data_lineage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- What changed
    target_table TEXT NOT NULL,
    target_id TEXT NOT NULL,
    field_name TEXT NOT NULL,

    -- Change details
    old_value TEXT,
    new_value TEXT,
    change_type TEXT,                  -- 'create', 'update', 'derive', 'infer', 'correct'

    -- Why it changed
    change_reason TEXT,
    change_source TEXT,                -- 'scraper', 'reconciliation', 'manual', 'inference'
    change_confidence REAL,

    -- Traceability
    source_table TEXT,
    source_id TEXT,
    transformation_rule TEXT,

    -- Timing
    changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    changed_by TEXT                    -- 'system', 'user:xxx'
);

CREATE INDEX idx_lineage_target ON data_lineage(target_table, target_id);
CREATE INDEX idx_lineage_time ON data_lineage(changed_at);
```

#### 3.3 Debug Views
```sql
-- Quick debugging view for recent issues
CREATE VIEW IF NOT EXISTS v_recent_data_issues AS
SELECT
    el.event_time,
    el.event_type,
    el.source_platform,
    el.source_listing_id,
    el.message,
    sl.raw_address,
    sl.asking_price_wan,
    sl.listing_url
FROM event_log el
LEFT JOIN source_listings sl ON el.source_listing_id = sl.source_listing_id
WHERE el.event_type IN ('error', 'warning')
  AND el.event_time > datetime('now', '-24 hours')
ORDER BY el.event_time DESC;

-- Listings with data quality concerns
CREATE VIEW IF NOT EXISTS v_data_quality_concerns AS
SELECT
    source_platform,
    source_listing_id,
    listing_url,
    asking_price_wan,
    building_area_ping,
    price_per_ping,
    CASE
        WHEN price_per_ping > 200 THEN 'VERY_HIGH_PRICE'
        WHEN price_per_ping < 5 THEN 'SUSPICIOUS_LOW_PRICE'
        WHEN building_area_ping < 3 THEN 'VERY_SMALL_AREA'
        WHEN building_area_ping > 500 THEN 'VERY_LARGE_AREA'
        WHEN floor > total_floors THEN 'FLOOR_EXCEEDS_TOTAL'
        WHEN rooms > 20 THEN 'UNUSUAL_ROOM_COUNT'
        ELSE 'OK'
    END as concern_type,
    created_at
FROM source_listings
WHERE
    price_per_ping > 200
    OR price_per_ping < 5
    OR building_area_ping < 3
    OR building_area_ping > 500
    OR floor > total_floors
    OR rooms > 20;
```

---

## 4. Scalability Analysis (可擴展性)

### Current Strengths

| Aspect | Implementation | Rating |
|--------|---------------|--------|
| **Index Coverage** | Comprehensive indexes on key columns | ★★★★★ |
| **Partitionable Design** | `source_platform` suitable for partitioning | ★★★★☆ |
| **Computed Columns** | Trigger-based derived values | ★★★★☆ |
| **Compact Bitmask** | Field availability as integer bitmask | ★★★★★ |

### SQLite-Specific Scalability Considerations

SQLite is excellent for this project because:
1. **Single-user/single-machine workload** - No concurrent writes from multiple servers
2. **Read-heavy patterns** - Scrapers write, analysis reads
3. **Moderate data volume** - Estimated 100K-1M listings total
4. **Zero administration** - No database server to manage

### Recommendations for Scalability

#### 4.1 Table Partitioning Strategy (Future PostgreSQL Migration)
```sql
-- If migrating to PostgreSQL for multi-user scenarios:

-- Partition source_listings by platform
CREATE TABLE source_listings_partitioned (
    LIKE source_listings INCLUDING ALL
) PARTITION BY LIST (source_platform);

CREATE TABLE source_listings_591 PARTITION OF source_listings_partitioned
    FOR VALUES IN ('591');
CREATE TABLE source_listings_rakuya PARTITION OF source_listings_partitioned
    FOR VALUES IN ('rakuya');
-- etc.

-- Partition price_history by time
CREATE TABLE price_history_partitioned (
    LIKE price_history INCLUDING ALL
) PARTITION BY RANGE (recorded_at);

CREATE TABLE price_history_2024 PARTITION OF price_history_partitioned
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
```

#### 4.2 Archival Strategy
```sql
-- Move old inactive listings to archive
CREATE TABLE IF NOT EXISTS source_listings_archive (
    LIKE source_listings,
    archived_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    archive_reason TEXT
);

-- Procedure to archive old data (manual or scheduled)
-- SQLite doesn't have procedures, implement in application code:
--
-- INSERT INTO source_listings_archive
-- SELECT *, CURRENT_TIMESTAMP, 'inactive_over_180_days'
-- FROM source_listings
-- WHERE is_active = FALSE
--   AND last_seen_at < datetime('now', '-180 days');
--
-- DELETE FROM source_listings
-- WHERE is_active = FALSE
--   AND last_seen_at < datetime('now', '-180 days');
```

#### 4.3 Materialized Views (Application-Level for SQLite)
```sql
-- Create summary tables that are refreshed periodically

-- Platform daily statistics (refresh daily)
CREATE TABLE IF NOT EXISTS stats_platform_daily (
    stat_date DATE NOT NULL,
    source_platform TEXT NOT NULL,

    -- Counts
    total_listings INTEGER,
    new_listings INTEGER,
    updated_listings INTEGER,
    deactivated_listings INTEGER,

    -- Prices
    avg_price_wan REAL,
    median_price_wan REAL,
    avg_price_per_ping REAL,

    -- Data quality
    avg_field_completeness REAL,
    high_quality_pct REAL,

    PRIMARY KEY (stat_date, source_platform)
);

-- District statistics (refresh daily)
CREATE TABLE IF NOT EXISTS stats_district_daily (
    stat_date DATE NOT NULL,
    district TEXT NOT NULL,

    total_listings INTEGER,
    avg_price_per_ping REAL,
    avg_building_age REAL,

    PRIMARY KEY (stat_date, district)
);
```

#### 4.4 Query Optimization Helpers
```sql
-- Covering indexes for common query patterns

-- Common search pattern: district + price range + active
CREATE INDEX IF NOT EXISTS idx_search_district_price
ON source_listings(district, asking_price_wan, is_active);

-- Common search pattern: platform + date range
CREATE INDEX IF NOT EXISTS idx_search_platform_date
ON source_listings(source_platform, last_seen_at, is_active);

-- Deduplication queries
CREATE INDEX IF NOT EXISTS idx_dedup_fingerprints
ON source_listings(strong_hash, medium_hash, weak_hash, is_active);
```

---

## 5. Agent Company Inference Design (房仲公司推論)

### Hierarchy Model
```
┌─────────────────────────────────────────────────────────────────┐
│                    AGENT COMPANY HIERARCHY                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │               BROKERAGE (經紀業)                         │    │
│  │  Example: "永慶房產集團"                                 │    │
│  │  - Licensed entity                                       │    │
│  │  - Regulatory registration                               │    │
│  └─────────────────────────────────────────────────────────┘    │
│                           │                                      │
│                           ↓                                      │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │               COMPANY (公司品牌)                         │    │
│  │  Example: "永慶不動產", "有巢氏房屋"                    │    │
│  │  - Brand identity                                        │    │
│  │  - Franchise vs direct                                   │    │
│  └─────────────────────────────────────────────────────────┘    │
│                           │                                      │
│                           ↓                                      │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │               BRANCH (分公司/加盟店)                     │    │
│  │  Example: "永慶不動產桃園中正加盟店"                    │    │
│  │  - Physical location                                     │    │
│  │  - Regional coverage                                     │    │
│  └─────────────────────────────────────────────────────────┘    │
│                           │                                      │
│                           ↓                                      │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │               AGENT (經紀人)                             │    │
│  │  Example: "王大明"                                       │    │
│  │  - Individual practitioner                               │    │
│  │  - Contact information                                   │    │
│  └─────────────────────────────────────────────────────────┘    │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### Inference Use Cases

| Use Case | How Agent Data Helps | Confidence Boost |
|----------|---------------------|------------------|
| **Same Agent, Multiple Listings** | If same agent lists property on 591 and Rakuya | +30% match confidence |
| **Same Branch, Similar Properties** | Properties in same branch's coverage area | +15% match confidence |
| **Phone Number Matching** | Same contact phone across platforms | +40% match confidence |
| **Pricing Pattern Analysis** | Agents have consistent pricing strategies | Helps detect duplicates with price changes |

### Implementation Query Examples
```sql
-- Find potential duplicates via same agent phone
SELECT
    sl1.id as listing1_id,
    sl2.id as listing2_id,
    sl1.source_platform as platform1,
    sl2.source_platform as platform2,
    sl1.agent_phone,
    sl1.raw_address,
    sl2.raw_address,
    sl1.asking_price_wan,
    sl2.asking_price_wan
FROM source_listings sl1
JOIN source_listings sl2
    ON sl1.agent_phone = sl2.agent_phone
    AND sl1.id < sl2.id  -- Avoid duplicates
    AND sl1.source_platform != sl2.source_platform
    AND sl1.is_active = TRUE
    AND sl2.is_active = TRUE
WHERE sl1.agent_phone IS NOT NULL
  AND ABS(sl1.asking_price_wan - sl2.asking_price_wan) / sl1.asking_price_wan < 0.1;  -- Within 10% price
```

---

## 6. Recommended Schema Enhancements Summary

### Priority 1: Essential (Implement Now)
1. ✅ **Already Implemented** - Agent company tables hierarchy
2. ✅ **Already Implemented** - New fields (listing_title, cover_photo_url, parking, etc.)
3. Add `event_log` table for system-wide debugging
4. Add `schema_versions` table for migration tracking

### Priority 2: High Value (Implement Soon)
1. Add `data_lineage` table for complete audit trail
2. Add `entity_tags` for flexible categorization
3. Create materialized summary tables for performance

### Priority 3: Future Enhancements
1. Add `feature_flags` for configuration flexibility
2. Implement partitioning strategy for PostgreSQL migration
3. Add archival system for old data

---

## 7. Performance Benchmarks (SQLite)

### Expected Query Performance

| Query Type | Expected Time | Current Indexes |
|------------|---------------|-----------------|
| Single listing lookup by ID | < 1ms | ✅ PK index |
| District search (active) | < 50ms | ✅ Composite index |
| Fingerprint deduplication | < 100ms | ✅ Hash indexes |
| Full-text address search | 200-500ms | ❌ Consider FTS5 |
| Agent phone matching | < 100ms | ✅ Phone index |

### Recommended FTS5 Index for Address Search
```sql
-- Create FTS5 virtual table for fast address searching
CREATE VIRTUAL TABLE IF NOT EXISTS source_listings_fts USING fts5(
    source_listing_id,
    raw_address,
    raw_community,
    listing_title,
    content=source_listings,
    content_rowid=id
);

-- Triggers to keep FTS in sync
CREATE TRIGGER source_listings_ai AFTER INSERT ON source_listings BEGIN
  INSERT INTO source_listings_fts(rowid, source_listing_id, raw_address, raw_community, listing_title)
  VALUES (new.id, new.source_listing_id, new.raw_address, new.raw_community, new.listing_title);
END;

-- Usage:
-- SELECT * FROM source_listings_fts WHERE source_listings_fts MATCH '中正路';
```

---

## 8. Conclusion

The current database design is **well-architected** for the Taiwan Property Ranking System's requirements. Key strengths include:

1. **Raw Data Preservation** - The `raw_data_json` field ensures no data loss
2. **Tiered Fingerprinting** - Three-tier hash system enables flexible deduplication
3. **Confidence Tracking** - Per-field confidence supports ML pipelines
4. **Audit Trail** - Complete decision history for debugging
5. **Extensibility** - Extended fields table handles platform-specific data

The recommended enhancements focus on:
- **Better debugging** through comprehensive event logging
- **Better flexibility** through tagging and feature flags
- **Better scalability** through summary tables and archival

This design should scale well to **1M+ listings** while maintaining sub-second query performance for common operations.

---

*Document Version: 1.0*
*Last Updated: 2025-02-09*
*Author: Claude Code Assistant*
