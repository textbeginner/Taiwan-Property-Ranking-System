# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Taiwan Property Ranking System - A real estate investment analysis and property ranking system for Taiwan.

**Goal**: Identify undervalued properties from multiple property listing platforms by comparing asking prices against ML-predicted market values.

**Version**: v0.2.0 (Multi-Source Architecture)

**Predecessor**: Inherits data and knowledge from `Predict House Price DEPRECATED`, but all code will be rewritten.

---

## Multi-Source Platform Convention

> **IMPORTANT**: When this documentation or the developer mentions "591 Houses" or
> "591.com.tw", it refers to ALL property listing platforms that the system collects
> data from. The project has expanded from single-source to multi-source architecture.

### Active Listing Platforms

| Platform | URL | Priority | Status |
|----------|-----|----------|--------|
| 591房屋 | 591.com.tw | PRIMARY | Active |
| 樂屋網 | rakuya.com.tw | HIGH | Active |
| 樂居 | leju.com.tw | HIGH | Cloudflare Blocked |
| 5168比價王 | houseprice.tw | MEDIUM | Active |
| 好房網 | housefun.com.tw | MEDIUM | Active |

### Excluded Platforms

Single-company platforms (信義房屋, 永慶房屋, etc.) are excluded due to limited data diversity.

### Platform Reliability Scores (for Price Reconciliation)

| Platform | Base Score | Notes |
|----------|------------|-------|
| 591 | 0.90 | Primary, most comprehensive data |
| rakuya | 0.85 | Multi-agent aggregator |
| leju | 0.80 | Analytics platform |
| houseprice | 0.75 | Price comparison focus |
| housefun | 0.70 | Media platform |

---

## Data Sources

| Source | Location | Description |
|--------|----------|-------------|
| Government Real Price Data | `data/raw/government_real_estate/` | 41 quarters (2016-2026), Taoyuan City |
| Multi-Platform Listings DB | `data/listings_multi.db` | SQLite - all platform source listings |
| Canonical Properties DB | `data/canonical_properties.db` | Deduplicated/merged properties |
| 591 Listings DB (Legacy) | `data/listings_591.db` | SQLite - 591 only (deprecated) |
| Sinyi Index | `data/external/sinyi_index.csv` | Housing price index |
| Geocode Cache | `data/geocode_cache.db` | Address geocoding cache |

## Critical Constants

```python
PING_TO_SQM = 3.30579      # 1坪 = 3.30579 m²
WAN = 10000                 # 1萬 = 10,000 TWD

# Price calculation (Taiwan standard - DO NOT deduct parking)
price_per_ping = (total_price / WAN) / (building_area / PING_TO_SQM)

# Urgency thresholds (days on market)
FRESH = 7       # New listing
NORMAL = 30     # Normal sales period
AGING = 60      # Getting anxious
STALE = 90+     # Desperate seller

# Quality grades (for kernel regression estimates)
QUALITY_A = {"n_eff": 30, "span_days": 180}  # Highly reliable
QUALITY_B = {"n_eff": 15, "span_days": 90}   # Reliable
QUALITY_C = {"n_eff": 5, "span_days": 30}    # Reference only
```

## Core Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  Multi-Source Data Collection Layer                         │
│  ┌───────────────────────────────────────────────────────┐  │
│  │ IPropertyScraper Interface                             │  │
│  │ ├── Scraper591    (Primary)                           │  │
│  │ ├── ScraperRakuya (High Priority)                     │  │
│  │ ├── ScraperLeju   (High Priority)                     │  │
│  │ └── ScraperHousePrice / ScraperHouseFun (Medium)      │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  Cross-Platform Deduplication Engine                        │
│  ├── PropertyFingerprint (Tier 1/2/3 matching)             │
│  ├── CommunityNameMatcher (fuzzy community matching)        │
│  ├── AddressResolver (address inference)                    │
│  ├── CrossPlatformPriceReconciler (Bayesian fusion)        │
│  └── InferenceAuditTrail (transparency logging)            │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  LvrFilter: Remove non-market transactions                  │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  ML Layer:                                                  │
│  - Stacking Ensemble (XGBoost + LightGBM + CatBoost)       │
│  - Multi-Scope Estimator (Nadaraya-Watson Kernel)          │
│  - Bayesian Prior → Posterior → Residual Calibration       │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  Investment Analysis: Bargaining + Tax + ROI               │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│  Ranking: 9-scope weighted composite score                 │
└─────────────────────────────────────────────────────────────┘
```

## Data Processing Rules

### LvrFilter (MUST apply first)
Filter special transactions that don't reflect true market prices:
- 親友/親屬/配偶/二親等 (family transactions)
- 員工/職工 (employee transactions)
- 法拍/急售 (foreclosure/distress sales)
- 政府/公有 (government transactions)

Expected removal rate: 0.5% - 3%

### ROC Date Conversion
```python
# 民國 → 西元: 1141203 = ROC 114/12/03 → 2025-12-03
# Valid ROC year range: 80-120 (1991-2031)
western_year = roc_year + 1911
```

### Chinese Floor Parsing
- "四層" → 4
- "十一層" → 11
- "地下二層" → -2

## ML Model Specifications

### Stacking Ensemble
- Base models: XGBoost, LightGBM, CatBoost
- Meta-learner: Ridge Regression (alpha=1.0)
- Training: 5-fold OOF predictions to avoid leakage

### Multi-Scope Estimator (6 scopes)
1. ML_ENSEMBLE (weight: 0.25) - Global ML model
2. COMMUNITY (weight: 0.20) - Same community
3. RADIUS_100M (weight: 0.15) - 100m radius
4. RADIUS_300M (weight: 0.15) - 300m radius
5. RADIUS_500M (weight: 0.10) - 500m radius
6. ROAD_SECTION (weight: 0.15) - Same road

### Kernel Regression Parameters
- Area bandwidth: 10 坪
- Age bandwidth: 10 years
- Floor bandwidth: 3 floors
- Recency half-life: 365 days
- Bootstrap threshold: n_eff >= 15

## Investment Analysis

### Taiwan Property Tax (房地合一稅 2.0)
| Holding Period | Tax Rate |
|---------------|----------|
| < 1 year | 45% |
| < 2 years | 35% |
| < 5 years | 20% |
| < 10 years | 15% |
| > 10 years | 0% |

### Rental Yield Standards
- >= 5%: Excellent
- >= 3%: Good
- >= 2%: Acceptable (needs appreciation)
- < 2%: Not recommended

## Multi-Source Scraper Config

### IPropertyScraper Interface

All platform scrapers must implement:
```python
class IPropertyScraper(Protocol):
    def search_listings(self, region, filters) -> List[RawListing]
    def get_detail(self, listing_id) -> RawListingDetail
    def get_platform_name(self) -> str
```

### 591 Scraper Config (Reference Implementation)

```python
BASE_URL = "https://sale.591.com.tw"
BFF_SEARCH_URL = "https://bff-house.591.com.tw/v1/web/sale/list"
BFF_DETAIL_URL = "https://bff.591.com.tw/v1/house/sale/detail"

# Rate limiting
base_delay_search = 3.0  # seconds
base_delay_detail = 5.0  # seconds
jitter_factor = 0.2      # ±20% randomization
```

### Property Fingerprint (Cross-Platform Deduplication)

Three-tier fingerprint matching system:

```python
# Tier 1: Strong match (95%+ confidence) - auto merge
strong_hash = SHA256(normalized_address|area_±0.5|floor|total_floors|rooms)[:16]

# Tier 2: Medium match (85-94%) - verify with community
medium_hash = SHA256(normalized_address|area_±2.0|floor_±1)[:16]

# Tier 3: Weak match (70-84%) - flag for review
weak_hash = SHA256(district|area_±5.0|building_type)[:16]
```

### Cross-Platform Price Reconciliation

Extends BayesianScopeFusion methodology for multi-source price conflicts:

```python
# Variance thresholds
VARIANCE_THRESHOLDS = {
    "consistent": 0.03,     # <3% - prices agree
    "minor_variance": 0.08, # 3-8% - minor discrepancy
    "significant": 0.15,    # 8-15% - needs investigation
    "conflict": float('inf'), # >15% - problematic
}

# Reconciliation uses precision-weighted Bayesian fusion
# Higher platform reliability = higher precision = more weight
reconciled_price = Σ(price_i × precision_i) / Σ(precision_i)
```

## Ranking Formula

```python
# Price difference percentage
diff_pct = (asking_price - predicted_price) / predicted_price * 100
# Negative = potential good deal

# Composite score (weighted average across available scopes)
composite = Σ(weight_i × pct_i) / Σ(weight_i)

# Consistency check
inconsistent = std(all_scope_percentages) > 15%
```

## Directory Structure

```
Taiwan Property Ranking System/
├── data/
│   ├── raw/government_real_estate/  # 41 quarters
│   ├── external/sinyi_index.csv
│   ├── processed/                   # Generated
│   ├── listings_multi.db            # Multi-platform source listings
│   ├── canonical_properties.db      # Deduplicated properties
│   ├── listings_591.db              # Legacy (deprecated)
│   └── geocode_cache.db
├── docs/
│   ├── UI_UX_DESIGN_PLAN.md         # UI/UX specifications
│   └── design-tokens/               # Extracted design tokens
│       ├── typography.md
│       ├── colors.md
│       ├── spacing.md
│       └── animation.md
├── .claude/skills/                  # Reference encyclopedia
│   └── property-ranking-knowledge/
│       └── agents/                  # Domain-specific references
├── src/
│   ├── scrapers/                    # Multi-platform scrapers
│   │   ├── base.py                  # IPropertyScraper interface
│   │   ├── scraper_591.py
│   │   ├── scraper_rakuya.py
│   │   └── ...
│   ├── dedup/                       # Cross-platform deduplication
│   │   ├── fingerprint.py
│   │   ├── price_reconciler.py
│   │   └── audit_trail.py
│   └── ...                          # To be developed
├── tests/                           # To be developed
├── models/                          # Trained models
├── PROJECT_KNOWLEDGE_BASE.md        # Authoritative algorithms & specs
├── CODE_TEMPLATES.md                # Implementation templates
├── FROZEN_FEATURES.md               # Deferred features
└── CLAUDE.md                        # This file
```

## Knowledge Base

For detailed algorithms, code templates, and implementation specifics, see:
- **PROJECT_KNOWLEDGE_BASE.md** - Authoritative source for all algorithms and specifications
- **CODE_TEMPLATES.md** - Complete code templates for implementation
- **FROZEN_FEATURES.md** - Deferred features (taxes, ROI, flip profits)

## Reference Encyclopedia (agents/)

**DESCRIPTIVE** - External knowledge collections, NOT part of project plan.

Use for guidance, not prescription. Developers pick what helps.

| Domain | Path | Use For |
|--------|------|---------|
| ML/Statistics | `agents/ml-statistics/` | Algorithm references |
| Software Engineering | `agents/software-engineering/` | Code practice references |
| Data Engineering | `agents/data-engineering/` | Pipeline references |
| Taiwan Domain | `agents/taiwan-domain/` | Taiwan-specific knowledge |
| Advanced ML | `agents/advanced-ml/` | Advanced technique references |
| Cross-disciplinary | `agents/cross-disciplinary/` | Cross-disciplinary references |

### Skill Navigation

- **Reference index**: `.claude/skills/property-ranking-knowledge/SKILL.md`
- **Commands**: `/lookup-knowledge`, `/list-agents`, `/deep-dive`

---

## Dependencies Check System

**CRITICAL**: This project uses a dependency tracking system in `.deps/`.

### Before ANY Development Session

1. The system automatically runs `/deps-check` at session start (via hooks)
2. Review any warnings or pending updates
3. Address dependency issues before proceeding

### When Modifying Files

After editing tracked files, be aware of dependencies:

| File Changed | May Require Updates To |
|--------------|------------------------|
| PROJECT_KNOWLEDGE_BASE.md | CLAUDE.md (constants), CODE_TEMPLATES.md (algorithms) |
| CLAUDE.md | Verify consistency with PROJECT_KNOWLEDGE_BASE.md |
| CODE_TEMPLATES.md | Verify matches PROJECT_KNOWLEDGE_BASE.md algorithms |
| src/*.py (future) | Update specs if behavior changes |

### Parameters That Must Stay Synchronized

These values must match across all locations:

| Parameter | Value | Locations |
|-----------|-------|-----------|
| PING_TO_SQM | 3.30579 | PKB Section 6, CLAUDE.md |
| WAN | 10000 | PKB Section 6, CLAUDE.md |
| QUALITY_A | n_eff=30, span=180 | PKB Section 3.3.5, CLAUDE.md |
| QUALITY_B | n_eff=15, span=90 | PKB Section 3.3.5, CLAUDE.md |
| QUALITY_C | n_eff=5, span=30 | PKB Section 3.3.5, CLAUDE.md |
| URGENCY | 7/30/60/90 days | PKB Section 6, CLAUDE.md |

### When Creating New Files

After creating any new file:

1. Check if it matches auto_tracking patterns in `.deps/DEPENDENCIES.yaml`
2. If trackable, suggest adding with `/deps-update`
3. Identify dependencies (which specs does it implement?)
4. Update the graph with `/deps-visualize`

### Before Ending Session

1. The system automatically runs `/deps-check` at session end
2. Ensure no unresolved dependency issues
3. Update `.deps/DEPENDENCIES.yaml` if new dependencies were created

### Quick Commands

| Command | Purpose |
|---------|---------|
| `/deps-check` | Full dependency validation |
| `/deps-status` | Quick status summary |
| `/deps-update` | Add new files/relationships |
| `/deps-visualize` | Regenerate dependency graph |
| `/deps-scan` | Find untracked files |

### Key Files

| File | Purpose |
|------|---------|
| `.deps/DEPENDENCIES.yaml` | Central manifest (source of truth) |
| `.deps/DEPENDENCY_GRAPH.md` | Visual representation (Mermaid) |
| `.deps/PENDING_UPDATES.md` | Changes needing attention |
| `.deps/README.md` | Full system documentation |

---

## Quality Assurance Framework

### Code Review Requirements

| Change Type | Reviewers Required | Approval Authority |
|-------------|-------------------|--------------------|
| Standard (bug fix, docs) | 1 peer | Peer approval |
| Normal (new feature) | 1 peer + Tech Lead | Tech Lead |
| Significant (architecture) | 2 peers + Tech Lead | ADR + Tech Lead |
| ML Model Changes | ML peer + Tech Lead | ML Lead |

### Code Review Checklist (Taiwan Property Specific)

**Business Logic:**
- [ ] PING_TO_SQM = 3.30579 used consistently
- [ ] WAN = 10000 for all price calculations
- [ ] Quality grades match spec (A: n_eff≥30, B: ≥15, C: ≥5, D: <5)
- [ ] Urgency tiers: FRESH(7d), NORMAL(30d), AGING(60d), STALE(90d+)
- [ ] diff_pct formula: (asking - predicted) / predicted × 100
- [ ] No parking price deduction (Taiwan standard)

**ML-Specific:**
- [ ] LvrFilter applied before ML processing
- [ ] No time leakage in ML code (use prediction_date parameter)
- [ ] No datetime.now() in src/ml/ files
- [ ] Training/test split respects temporal order

### Testing Requirements

| Component | Coverage Target | Framework | Enforcement |
|-----------|----------------|-----------|-------------|
| Python Overall | ≥80% | pytest-cov | CI blocks merge |
| Python ML Core | ≥85% | pytest-cov | CI blocks merge |
| Python Deduplication | ≥90% | pytest-cov | CI blocks merge |
| TypeScript Overall | ≥70% | vitest | CI blocks merge |
| TypeScript Stores | ≥80% | vitest | CI blocks merge |
| E2E Critical Paths | 100% | Playwright | Manual review |

### Performance Targets

| Endpoint | p95 Latency | Alert Threshold |
|----------|-------------|-----------------|
| GET /properties/{id}/predictions | <200ms | >500ms |
| GET /properties/search | <500ms | >1000ms |
| Batch 5000 predictions | <5min | >10min |

### Pre-Commit Hooks (Mandatory)

All commits must pass pre-commit hooks. Run `pre-commit install` on setup.

```bash
# Hook categories:
# - Ruff (lint + format)
# - Mypy (type checking)
# - Bandit (security)
# - ESLint + TypeScript
# - Critical constant verification
# - No datetime.now() in ML code
```

### Standards Documents

| Document | Purpose |
|----------|---------|
| `docs/CODING_STANDARDS.md` | Hard & soft coding standards |
| `docs/QA_FRAMEWORK.md` | DoD, DoR, ATP templates |
| `docs/TESTING_STRATEGY.md` | Test pyramid, ML tests |
| `.pre-commit-config.yaml` | Pre-commit hook config |
| `.github/workflows/ci.yml` | CI/CD pipeline |

### Definition of Done (Quick Reference)

**All Components:**
- [ ] Code reviewed and approved
- [ ] All tests passing (unit, integration)
- [ ] Coverage thresholds met
- [ ] No linting errors
- [ ] Documentation updated

**ML Models (Additional):**
- [ ] MAPE < 15% on holdout
- [ ] No time leakage verified
- [ ] Model artifacts versioned
- [ ] 5-fold CV completed

**API Endpoints (Additional):**
- [ ] OpenAPI docs generated
- [ ] p95 latency verified
- [ ] Rate limiting tested
- [ ] Error responses validated
