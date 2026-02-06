# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Taiwan Property Ranking System - A real estate investment analysis and property ranking system for Taiwan.

**Goal**: Identify undervalued properties from 591.com.tw listings by comparing asking prices against ML-predicted market values.

**Version**: v0.1.0 (Development)

**Predecessor**: Inherits data and knowledge from `Predict House Price DEPRECATED`, but all code will be rewritten.

## Data Sources

| Source | Location | Description |
|--------|----------|-------------|
| Government Real Price Data | `data/raw/government_real_estate/` | 41 quarters (2016-2026), Taoyuan City |
| 591 Listings DB | `data/listings_591.db` | SQLite database of scraped listings |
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
┌─────────────────────────────────────────────────────────┐
│  Data Collection: 591 Scraper + LvrFilter              │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│  ML Layer:                                              │
│  - Stacking Ensemble (XGBoost + LightGBM + CatBoost)   │
│  - Multi-Scope Estimator (Nadaraya-Watson Kernel)      │
│  - Bayesian Prior → Posterior → Residual Calibration   │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│  Investment Analysis: Bargaining + Tax + ROI           │
└─────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────┐
│  Ranking: 6-scope weighted composite score             │
└─────────────────────────────────────────────────────────┘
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

## 591 Scraper Config

```python
BASE_URL = "https://sale.591.com.tw"
BFF_SEARCH_URL = "https://bff-house.591.com.tw/v1/web/sale/list"
BFF_DETAIL_URL = "https://bff.591.com.tw/v1/house/sale/detail"

# Rate limiting
base_delay_search = 3.0  # seconds
base_delay_detail = 5.0  # seconds
jitter_factor = 0.2      # ±20% randomization
```

### Property Fingerprint
For cross-listing deduplication:
```python
fingerprint = SHA256(address|area|floor|total_floors|rooms)[:16]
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
│   ├── listings_591.db
│   └── geocode_cache.db
├── docs/PROJECT_KNOWLEDGE_BASE.md   # Full algorithm details
├── src/                             # To be developed
├── tests/                           # To be developed
├── models/                          # Trained models
└── CLAUDE.md
```

## Knowledge Base

For detailed algorithms, code templates, and implementation specifics, see:
`docs/PROJECT_KNOWLEDGE_BASE.md`
