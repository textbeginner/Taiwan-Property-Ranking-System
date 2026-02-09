-- Taiwan Property Ranking System - Multi-Platform Database Schema
-- Version: 1.0.0
-- Description: Schema for storing property listings from multiple platforms
--              with support for deduplication, confidence tracking, and audit trails.

-- =============================================================================
-- Source Listings Table
-- Stores raw listings from each platform before deduplication
-- =============================================================================

CREATE TABLE IF NOT EXISTS source_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_id TEXT,                      -- FK to canonical_properties (null until merged)
    source_platform TEXT NOT NULL,          -- "591", "rakuya", "leju", "houseprice", "housefun"
    source_listing_id TEXT NOT NULL,        -- Platform-specific listing ID

    -- Raw values from platform
    raw_address TEXT,
    raw_community TEXT,
    district TEXT,
    asking_price_wan REAL NOT NULL,         -- Price in 萬 (10,000 TWD)
    building_area_ping REAL NOT NULL,       -- Area in 坪
    floor INTEGER,
    total_floors INTEGER,
    rooms INTEGER,
    halls INTEGER,
    bathrooms INTEGER,
    building_age_years INTEGER,
    building_type TEXT,                     -- "公寓", "電梯大樓", "透天厝", "別墅", "套房", "其他"

    -- Geolocation
    lat REAL,
    lon REAL,

    -- Data quality indicators
    has_photos BOOLEAN DEFAULT FALSE,
    photo_count INTEGER DEFAULT 0,
    agent_verified BOOLEAN DEFAULT FALSE,
    has_complete_address BOOLEAN DEFAULT FALSE,
    has_floor_plan BOOLEAN DEFAULT FALSE,
    listing_url TEXT,
    agent_name TEXT,

    -- NEW: Listing details
    listing_title TEXT,                         -- 廣告標題
    cover_photo_url TEXT,                       -- 封面照片URL

    -- NEW: Agent company details (for inference)
    agent_company TEXT,                         -- 公司品牌 (e.g., "永慶不動產")
    agent_brokerage TEXT,                       -- 經紀業 (licensed brokerage)
    agent_branch TEXT,                          -- 分公司/加盟店
    agent_phone TEXT,                           -- 聯絡電話

    -- NEW: Parking information
    has_parking BOOLEAN,                        -- 是否有車位
    parking_type TEXT,                          -- 車位類型 (坡道平面, 機械式, etc.)
    parking_price_wan REAL,                     -- 車位價格 (萬)

    -- NEW: Property description
    property_description TEXT,                  -- 屋況特色介紹

    -- Field availability bitmap (for fast missing data queries)
    -- Bits 0-9: original fields, 10-15: new fields
    -- Bit 0: address, 1: community, 2: area, 3: floor, 4: total_floors,
    -- 5: rooms, 6: building_age, 7: lat/lon, 8: building_type, 9: agent_info
    -- 10: listing_title, 11: cover_photo, 12: agent_company_details,
    -- 13: parking_info, 14: property_description, 15: agent_phone
    field_availability_mask INTEGER DEFAULT 0,

    -- Data freshness tracking
    platform_updated_at TIMESTAMP,
    days_since_platform_update INTEGER,

    -- Tracking
    first_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,

    -- Raw data preservation (complete original response)
    raw_data_json TEXT NOT NULL,

    -- Price per ping (derived)
    price_per_ping REAL,

    -- Fingerprints for deduplication
    strong_hash TEXT,                       -- Tier 1: 95%+ confidence match
    medium_hash TEXT,                       -- Tier 2: 85-94% confidence match
    weak_hash TEXT,                         -- Tier 3: 70-84% confidence match

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(source_platform, source_listing_id)
);

-- Indexes for source_listings
CREATE INDEX IF NOT EXISTS idx_source_platform ON source_listings(source_platform);
CREATE INDEX IF NOT EXISTS idx_source_listing_id ON source_listings(source_listing_id);
CREATE INDEX IF NOT EXISTS idx_canonical_id ON source_listings(canonical_id);
CREATE INDEX IF NOT EXISTS idx_strong_hash ON source_listings(strong_hash);
CREATE INDEX IF NOT EXISTS idx_medium_hash ON source_listings(medium_hash);
CREATE INDEX IF NOT EXISTS idx_weak_hash ON source_listings(weak_hash);
CREATE INDEX IF NOT EXISTS idx_district ON source_listings(district);
CREATE INDEX IF NOT EXISTS idx_first_seen ON source_listings(first_seen_at);
CREATE INDEX IF NOT EXISTS idx_is_active ON source_listings(is_active);
CREATE INDEX IF NOT EXISTS idx_price_range ON source_listings(asking_price_wan);
CREATE INDEX IF NOT EXISTS idx_area_range ON source_listings(building_area_ping);


-- =============================================================================
-- Canonical Properties Table
-- Deduplicated/merged properties combining data from multiple sources
-- =============================================================================

CREATE TABLE IF NOT EXISTS canonical_properties (
    canonical_id TEXT PRIMARY KEY,

    -- Fingerprint tiers
    strong_hash TEXT NOT NULL,
    medium_hash TEXT NOT NULL,
    weak_hash TEXT NOT NULL,

    -- Inferred address with confidence
    inferred_address TEXT,
    address_confidence REAL,                -- 0.0 to 1.0
    address_source_method TEXT,             -- 'direct', 'geocode', 'community_lookup', 'cross_validated'

    -- Inferred community with confidence
    inferred_community TEXT,
    community_confidence REAL,
    community_match_type TEXT,              -- 'exact', 'fuzzy_high', 'fuzzy_medium'

    -- District
    district TEXT,

    -- Reconciled price with full uncertainty
    reconciled_price_wan REAL,
    reconciled_price_std REAL,              -- Standard deviation
    price_confidence TEXT,                  -- 'HIGH', 'MEDIUM', 'LOW', 'CONFLICT'
    price_variance_pct REAL,                -- Variance as percentage
    price_source_weights_json TEXT,         -- JSON of platform weights used

    -- Property attributes with individual confidences
    building_area_ping REAL,
    building_area_confidence REAL,

    floor INTEGER,
    floor_confidence REAL,

    total_floors INTEGER,
    total_floors_confidence REAL,

    rooms INTEGER,
    rooms_confidence REAL,

    halls INTEGER,
    bathrooms INTEGER,

    building_age_years INTEGER,
    building_age_confidence REAL,
    building_age_source TEXT,               -- 'explicit', 'derived', 'estimated'

    building_type TEXT,
    building_type_confidence REAL,

    -- Geolocation
    lat REAL,
    lon REAL,
    geolocation_confidence REAL,

    -- Overall data completeness metrics
    field_completeness_score REAL,          -- 0.0 to 1.0
    data_quality_grade TEXT,                -- 'A', 'B', 'C', 'D'

    -- Source tracking
    source_count INTEGER DEFAULT 1,
    source_platforms_json TEXT,             -- JSON array: ["591", "rakuya"]
    earliest_first_seen TIMESTAMP,
    true_listing_age_days INTEGER,

    -- Listing urgency
    urgency_tier TEXT,                      -- 'fresh', 'normal', 'aging', 'stale', 'very_stale'

    -- ML readiness
    ml_ready BOOLEAN DEFAULT FALSE,
    ml_feature_availability_score REAL,

    -- Best listing URL (from highest reliability source)
    best_listing_url TEXT,

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_reconciliation_at TIMESTAMP
);

-- Indexes for canonical_properties
CREATE INDEX IF NOT EXISTS idx_cp_strong_hash ON canonical_properties(strong_hash);
CREATE INDEX IF NOT EXISTS idx_cp_medium_hash ON canonical_properties(medium_hash);
CREATE INDEX IF NOT EXISTS idx_cp_weak_hash ON canonical_properties(weak_hash);
CREATE INDEX IF NOT EXISTS idx_cp_district ON canonical_properties(district);
CREATE INDEX IF NOT EXISTS idx_cp_price ON canonical_properties(reconciled_price_wan);
CREATE INDEX IF NOT EXISTS idx_cp_quality_grade ON canonical_properties(data_quality_grade);
CREATE INDEX IF NOT EXISTS idx_cp_ml_ready ON canonical_properties(ml_ready);
CREATE INDEX IF NOT EXISTS idx_cp_urgency ON canonical_properties(urgency_tier);


-- =============================================================================
-- Field Confidences Table
-- Per-field confidence tracking for ML features
-- =============================================================================

CREATE TABLE IF NOT EXISTS field_confidences (
    canonical_id TEXT NOT NULL,
    field_name TEXT NOT NULL,
    value TEXT,
    confidence REAL,                        -- 0.0 to 1.0
    source_platforms TEXT,                  -- Comma-separated list
    inference_method TEXT,                  -- 'direct', 'inferred', 'reconciled', 'imputed'
    inferred_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (canonical_id, field_name),
    FOREIGN KEY (canonical_id) REFERENCES canonical_properties(canonical_id)
);

CREATE INDEX IF NOT EXISTS idx_fc_canonical_id ON field_confidences(canonical_id);


-- =============================================================================
-- Inference Audit Trail Table
-- Tracks all inference decisions for transparency
-- =============================================================================

CREATE TABLE IF NOT EXISTS inference_audit_trail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_id TEXT,
    source_listing_id INTEGER,              -- FK to source_listings.id
    inference_type TEXT NOT NULL,           -- 'address', 'community', 'date', 'merge', 'price', 'imputation'
    input_data_json TEXT,                   -- Original input data
    output_value TEXT,                      -- Final decision
    confidence REAL,
    strategy_used TEXT,                     -- Method applied
    alternatives_json TEXT,                 -- Other options considered with scores
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (canonical_id) REFERENCES canonical_properties(canonical_id),
    FOREIGN KEY (source_listing_id) REFERENCES source_listings(id)
);

CREATE INDEX IF NOT EXISTS idx_iat_canonical_id ON inference_audit_trail(canonical_id);
CREATE INDEX IF NOT EXISTS idx_iat_inference_type ON inference_audit_trail(inference_type);
CREATE INDEX IF NOT EXISTS idx_iat_created_at ON inference_audit_trail(created_at);


-- =============================================================================
-- Community Name Mapping Table
-- Maps platform-specific names to canonical community names
-- =============================================================================

CREATE TABLE IF NOT EXISTS community_name_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name TEXT NOT NULL,              -- Platform's community name (e.g., "世紀三星二期")
    source_platform TEXT NOT NULL,          -- "591", "rakuya", etc.
    canonical_name TEXT,                    -- Standardized name (e.g., "世紀三星大廈")
    district TEXT,
    match_confidence REAL,                  -- 0.0 to 1.0
    match_method TEXT,                      -- 'exact', 'fuzzy', 'manual'
    validated_by TEXT,                      -- 'auto' or 'manual'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(source_name, source_platform)
);

CREATE INDEX IF NOT EXISTS idx_cnm_source_name ON community_name_mapping(source_name);
CREATE INDEX IF NOT EXISTS idx_cnm_canonical_name ON community_name_mapping(canonical_name);
CREATE INDEX IF NOT EXISTS idx_cnm_district ON community_name_mapping(district);


-- =============================================================================
-- Agent Company Tables (for company-based inference)
-- =============================================================================

-- Licensed real estate brokerages (經紀業)
CREATE TABLE IF NOT EXISTS agent_brokerages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    brokerage_name TEXT NOT NULL UNIQUE,        -- 經紀業名稱
    license_number TEXT,                         -- 營業執照號碼
    normalized_name TEXT,                        -- 標準化名稱 (for matching)

    -- Statistics for inference
    total_listings_count INTEGER DEFAULT 0,
    active_listings_count INTEGER DEFAULT 0,
    avg_price_per_ping REAL,
    primary_districts_json TEXT,                 -- JSON array of main operating districts

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_brokerage_normalized ON agent_brokerages(normalized_name);


-- Real estate company brands (公司品牌)
CREATE TABLE IF NOT EXISTS agent_companies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    company_name TEXT NOT NULL,                  -- 公司品牌名稱
    normalized_name TEXT,                        -- 標準化名稱
    brokerage_id INTEGER,                        -- FK to agent_brokerages

    -- Brand type
    brand_type TEXT,                             -- 'franchise', 'direct', 'independent'
    is_franchise BOOLEAN DEFAULT FALSE,          -- 是否為加盟店系統

    -- Statistics
    total_listings_count INTEGER DEFAULT 0,
    branch_count INTEGER DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(company_name, brokerage_id),
    FOREIGN KEY (brokerage_id) REFERENCES agent_brokerages(id)
);

CREATE INDEX IF NOT EXISTS idx_company_normalized ON agent_companies(normalized_name);


-- Branch offices (分公司/加盟店)
CREATE TABLE IF NOT EXISTS agent_branches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    branch_name TEXT NOT NULL,                   -- 分公司/加盟店名稱
    normalized_name TEXT,                        -- 標準化名稱
    company_id INTEGER,                          -- FK to agent_companies

    -- Location
    district TEXT,
    address TEXT,
    phone TEXT,

    -- Statistics
    total_listings_count INTEGER DEFAULT 0,
    active_listings_count INTEGER DEFAULT 0,
    agent_count INTEGER DEFAULT 0,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (company_id) REFERENCES agent_companies(id)
);

CREATE INDEX IF NOT EXISTS idx_branch_normalized ON agent_branches(normalized_name);
CREATE INDEX IF NOT EXISTS idx_branch_district ON agent_branches(district);


-- Individual real estate agents
CREATE TABLE IF NOT EXISTS agents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_name TEXT NOT NULL,
    normalized_name TEXT,
    branch_id INTEGER,                           -- FK to agent_branches

    -- Contact info
    phone TEXT,
    phone_normalized TEXT,                       -- Digits only for matching

    -- Platform presence
    platforms_json TEXT,                         -- JSON: {"591": "agent_id", "rakuya": "agent_id"}

    -- Verification status
    is_verified BOOLEAN DEFAULT FALSE,

    -- Statistics
    total_listings_count INTEGER DEFAULT 0,
    active_listings_count INTEGER DEFAULT 0,
    avg_price_per_ping REAL,
    primary_district TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (branch_id) REFERENCES agent_branches(id)
);

CREATE INDEX IF NOT EXISTS idx_agent_normalized ON agents(normalized_name);
CREATE INDEX IF NOT EXISTS idx_agent_phone ON agents(phone_normalized);


-- Mapping raw agent/company strings to canonical entities
CREATE TABLE IF NOT EXISTS agent_company_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_platform TEXT NOT NULL,
    source_text TEXT NOT NULL,                   -- Raw text from platform
    field_type TEXT NOT NULL,                    -- 'company', 'brokerage', 'branch', 'agent'

    -- Matched entity
    brokerage_id INTEGER,
    company_id INTEGER,
    branch_id INTEGER,
    agent_id INTEGER,

    -- Matching metadata
    match_confidence REAL,
    match_method TEXT,                           -- 'exact', 'fuzzy', 'phone_match', 'manual'
    validated_by TEXT,                           -- 'auto', 'manual'

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(source_platform, source_text, field_type),
    FOREIGN KEY (brokerage_id) REFERENCES agent_brokerages(id),
    FOREIGN KEY (company_id) REFERENCES agent_companies(id),
    FOREIGN KEY (branch_id) REFERENCES agent_branches(id),
    FOREIGN KEY (agent_id) REFERENCES agents(id)
);

CREATE INDEX IF NOT EXISTS idx_agent_mapping_source ON agent_company_mapping(source_platform, source_text);


-- =============================================================================
-- Communities Master Table
-- Authoritative community information
-- =============================================================================

CREATE TABLE IF NOT EXISTS communities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_name TEXT UNIQUE NOT NULL,
    district TEXT,
    address_sample TEXT,                    -- Sample address for reference
    lat REAL,
    lon REAL,
    building_count INTEGER,
    completion_year_range TEXT,             -- e.g., "2015-2018"
    transaction_count INTEGER,              -- From LVR data
    avg_price_per_ping REAL,                -- Historical average
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_com_district ON communities(district);
CREATE INDEX IF NOT EXISTS idx_com_canonical_name ON communities(canonical_name);


-- =============================================================================
-- Price History Table
-- Tracks price changes for listings over time
-- =============================================================================

CREATE TABLE IF NOT EXISTS price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_listing_id INTEGER NOT NULL,
    recorded_price_wan REAL NOT NULL,
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    price_change_wan REAL,                  -- Change from previous record
    price_change_pct REAL,                  -- Percentage change

    FOREIGN KEY (source_listing_id) REFERENCES source_listings(id)
);

CREATE INDEX IF NOT EXISTS idx_ph_source_listing ON price_history(source_listing_id);
CREATE INDEX IF NOT EXISTS idx_ph_recorded_at ON price_history(recorded_at);


-- =============================================================================
-- Scraping Sessions Table
-- Tracks scraping activity for monitoring
-- =============================================================================

CREATE TABLE IF NOT EXISTS scraping_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT NOT NULL,
    region TEXT,
    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    status TEXT,                            -- 'running', 'completed', 'failed', 'partial'
    listings_scraped INTEGER DEFAULT 0,
    listings_new INTEGER DEFAULT 0,
    listings_updated INTEGER DEFAULT 0,
    errors_count INTEGER DEFAULT 0,
    error_details_json TEXT
);

CREATE INDEX IF NOT EXISTS idx_ss_platform ON scraping_sessions(platform);
CREATE INDEX IF NOT EXISTS idx_ss_started_at ON scraping_sessions(started_at);


-- =============================================================================
-- Platform-Specific Extended Fields Table
-- For flexible schema - stores fields unique to specific platforms
-- =============================================================================

CREATE TABLE IF NOT EXISTS source_listing_extended_fields (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_listing_id INTEGER NOT NULL,
    field_name TEXT NOT NULL,
    field_value TEXT,
    field_type TEXT,                        -- 'string', 'number', 'boolean', 'json'
    platform_specific BOOLEAN DEFAULT TRUE,

    UNIQUE(source_listing_id, field_name),
    FOREIGN KEY (source_listing_id) REFERENCES source_listings(id)
);

CREATE INDEX IF NOT EXISTS idx_slef_source_listing ON source_listing_extended_fields(source_listing_id);
CREATE INDEX IF NOT EXISTS idx_slef_field_name ON source_listing_extended_fields(field_name);


-- =============================================================================
-- Triggers
-- =============================================================================

-- Auto-update updated_at on source_listings changes
CREATE TRIGGER IF NOT EXISTS update_source_listings_timestamp
AFTER UPDATE ON source_listings
BEGIN
    UPDATE source_listings SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id;
END;

-- Auto-update updated_at on canonical_properties changes
CREATE TRIGGER IF NOT EXISTS update_canonical_properties_timestamp
AFTER UPDATE ON canonical_properties
BEGIN
    UPDATE canonical_properties SET updated_at = CURRENT_TIMESTAMP WHERE canonical_id = NEW.canonical_id;
END;

-- Auto-calculate price_per_ping on insert/update
CREATE TRIGGER IF NOT EXISTS calculate_price_per_ping_insert
AFTER INSERT ON source_listings
WHEN NEW.building_area_ping > 0
BEGIN
    UPDATE source_listings
    SET price_per_ping = NEW.asking_price_wan / NEW.building_area_ping
    WHERE id = NEW.id;
END;

CREATE TRIGGER IF NOT EXISTS calculate_price_per_ping_update
AFTER UPDATE OF asking_price_wan, building_area_ping ON source_listings
WHEN NEW.building_area_ping > 0
BEGIN
    UPDATE source_listings
    SET price_per_ping = NEW.asking_price_wan / NEW.building_area_ping
    WHERE id = NEW.id;
END;


-- =============================================================================
-- Views
-- =============================================================================

-- Active listings with all details
CREATE VIEW IF NOT EXISTS v_active_listings AS
SELECT
    sl.*,
    cp.reconciled_price_wan,
    cp.data_quality_grade,
    cp.urgency_tier,
    cp.source_count,
    cp.ml_ready
FROM source_listings sl
LEFT JOIN canonical_properties cp ON sl.canonical_id = cp.canonical_id
WHERE sl.is_active = TRUE;

-- Platform statistics
CREATE VIEW IF NOT EXISTS v_platform_stats AS
SELECT
    source_platform,
    COUNT(*) as total_listings,
    SUM(CASE WHEN is_active = TRUE THEN 1 ELSE 0 END) as active_listings,
    AVG(asking_price_wan) as avg_price,
    AVG(building_area_ping) as avg_area,
    AVG(price_per_ping) as avg_price_per_ping,
    MIN(first_seen_at) as earliest_listing,
    MAX(last_seen_at) as latest_update
FROM source_listings
GROUP BY source_platform;

-- Field availability by platform
CREATE VIEW IF NOT EXISTS v_field_availability AS
SELECT
    source_platform,
    COUNT(*) as total,
    SUM(CASE WHEN raw_address != '' THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as address_pct,
    SUM(CASE WHEN raw_community IS NOT NULL THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as community_pct,
    SUM(CASE WHEN floor IS NOT NULL THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as floor_pct,
    SUM(CASE WHEN rooms IS NOT NULL THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as rooms_pct,
    SUM(CASE WHEN building_age_years IS NOT NULL THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as age_pct,
    SUM(CASE WHEN lat IS NOT NULL AND lon IS NOT NULL THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as geo_pct
FROM source_listings
WHERE is_active = TRUE
GROUP BY source_platform;
