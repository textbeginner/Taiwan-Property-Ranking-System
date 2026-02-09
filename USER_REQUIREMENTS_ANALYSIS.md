# Taiwan Property Ranking System - User Requirements Analysis
## Professional In-Depth Research Report

**Version**: 1.0.0
**Date**: 2026-02-08
**Target User**: Professional Taiwanese Real Estate Investor (Taoyuan Used House Renovation Expert)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [User Profile Deep Dive](#2-user-profile-deep-dive)
3. [Core Stated Needs Analysis](#3-core-stated-needs-analysis)
4. [Latent Needs Discovery](#4-latent-needs-discovery)
5. [Feature Gap Analysis](#5-feature-gap-analysis)
6. [UI/UX Requirements Matrix](#6-uiux-requirements-matrix)
7. [Technical Requirements Derived from Needs](#7-technical-requirements-derived-from-needs)
8. [Future Scalability Considerations](#8-future-scalability-considerations)
9. [Implementation Priority Framework](#9-implementation-priority-framework)
10. [Technology Recommendations](#10-technology-recommendations)

---

## 相關文件 (Related Documents)

| 檔案 | 內容 | 關聯 |
|-----|------|------|
| **本文件** | 使用者需求分析、UI/UX規格、優先級框架 | 主需求文件 |
| [PROJECT_KNOWLEDGE_BASE.md](./PROJECT_KNOWLEDGE_BASE.md) | 核心演算法、ML系統、排名邏輯 | 技術實現參考 |
| [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) | 完整代碼模板 | 開發實作參考 |
| [FROZEN_FEATURES.md](./FROZEN_FEATURES.md) | 凍結功能 (稅務、投報率等) | 暫不開發項目 |

---

## 1. Executive Summary

### 1.1 User Core Value Proposition
The user seeks a **competitive advantage tool** that identifies undervalued properties faster and more accurately than manual analysis, enabling:
- **Faster deal identification**: Reduce time from 591 listing to purchase decision
- **Higher profit margins**: Find properties with maximum spread between purchase and resale
- **Reduced risk**: Transparent prediction logic to validate investment decisions
- **Operational efficiency**: Pre-computed data for instant analysis during active use

### 1.2 Key Insight
The user is not just looking for a "property search tool" - they need a **professional investment decision support system** that mirrors their mental workflow but executes at scale.

---

## 2. User Profile Deep Dive

### 2.1 User Background Analysis

| Aspect | Details | Implications for App Design |
|--------|---------|----------------------------|
| **Expertise Level** | Professional real estate investor | Needs advanced features, not simplified consumer UI |
| **Geographic Focus** | Taoyuan City (桃園市) | Optimize data quality for Taoyuan; support 12 districts |
| **Investment Strategy** | Buy low-priced used houses, renovate, resell | Focus on price differential, not rental yield |
| **Decision Speed** | Must act fast on good deals | Real-time updates, mobile accessibility |
| **Risk Tolerance** | Calculated risk-taker | Needs confidence intervals, quality grades |

### 2.2 User's Mental Model (Investment Workflow)

```
1. DISCOVER: Scan 591 for new listings daily
      ↓
2. FILTER: Apply personal criteria (price, location, age, size)
      ↓
3. EVALUATE: Compare asking price vs. estimated market value
      ↓
4. INVESTIGATE: Check comparable sales, market trends
      ↓
5. DECIDE: Prioritize properties to visit/contact
      ↓
6. NEGOTIATE: Determine bid strategy based on urgency
      ↓
7. TRACK: Monitor saved properties for price drops
```

**App Design Goal**: Automate steps 1-5, enhance step 6, enable step 7.

---

## 3. Core Stated Needs Analysis

### Need #1: Below-Market-Value Property Discovery

**User Statement**: "Find 591 ads with predicted prices below market value"
> **Clarification**: "Below market value" refers to properties where the 591 asking price is lower than the predicted price calculated using historical government Land Value Registration (LVR) transaction data. This is NOT an officially published market price, but rather a statistically predicted price based on comparable transactions.

#### How Requirements:
| Requirement | Implementation |
|-------------|----------------|
| Calculate diff_pct | `(asking_price - predicted_price) / predicted_price × 100` |
| Highlight good deals | Negative diff_pct = below market (green highlighting) |
| Sort by value | Default sort by diff_pct ascending (most undervalued first) |

#### PROJECT_KNOWLEDGE_BASE.md Mapping:
- Section 5.1: `calculate_price_diff_pct()` function
- Section 5.2: 9-scope weighted ranking
- Section 5.6: Unified Investment Score

---

### Need #2: Interactive Map with Real-Time Data

**User Statement**: "Interactive map displaying various information in real-time"


#### How Requirements:
| Requirement | Implementation |
|-------------|----------------|
| Map library | Folium or Mapbox GL for interactive web maps |
| Real-time sync | WebSocket or polling for live updates |
| Interaction | **Hover**: Show simplified data tooltip (address, price, diff_pct) | **Click**: Open full property detail popup with all prediction data |
| Clustering | Cluster markers at low zoom, expand at high zoom |

#### Extended Map Features (研究完成)

| Feature | Description | Implementation | Priority | Data Source |
|---------|-------------|----------------|----------|-------------|
| **Heat Maps** | Price per ping density by area | Leaflet.heat plugin, gradient color | P1 | LVR transactions |
| **Choropleth** | Color districts by avg diff_pct | GeoJSON district polygons | P1 | Aggregated predictions |
| **Isochrone** | Distance rings (100m, 300m, 500m) from target | Circle overlay layers | P2 | Dynamic calculation |
| **Comparable Overlay** | Show LVR transactions influencing prediction | Marker clusters with transaction details | P1 | Kernel regression samples |
| **MRT Proximity** | Highlight properties within MRT walkable distance | Buffer zones around MRT stations | P2 | Static MRT coordinates |
| **School Districts** | Overlay school catchment areas | Polygon layers (toggle) | P3 | Government data |

> **Implementation Note**: Use Leaflet + OpenStreetMap (free, unlimited) with Taiwan NLSC tiles for better local coverage. See Section 10.1 for technology details.

---

### Need #3: Stackable Multiple Filter Conditions

**User Statement**: "Set multiple different filter conditions that can be stacked"


#### How Requirements (from PROJECT_KNOWLEDGE_BASE.md Section 2.3.1):

| Filter Category | Options | UI Type | Custom Input |
|----------------|---------|---------|--------------|
| **Price Differential** | <-20%, -20~-10%, -10~-5%, ±5%, +5~+10%, +10~+20%, >+20% | Multi-select chips | ✅ Min/Max % input |
| **Urgency Tier** | FRESH, NORMAL, AGING, STALE, VERY_STALE | Multi-select chips | - |
| **District** | 12 Taoyuan districts | Multi-select dropdown | - |
| **Price Range** | 300-500萬, 500-800萬, 800-1200萬, 1200-2000萬, 2000萬+ | Slider + presets | ✅ Min/Max 萬 input |
| **Building Age** | 0-10, 11-20, 21-30, 31-40, 41+ years | Slider + presets | ✅ Min/Max years input |
| **MRT Distance** | <300m, 300-500m, 500-800m, 800-1200m, >1200m | Slider | ✅ Max meters input |
| **Quality Grade** | A, B, C only | Checkboxes | - |
| **Floor Exclusion** | Exclude top floor, Exclude ground floor | Toggles | - |
| **Trend Direction** | Strong up, Up, Flat, Down, Strong down | Multi-select chips | - |
| **Room Count** | 1房, 2房, 3房, 4房, 5房+ | Multi-select chips | ✅ Min/Max rooms input |
| **Prediction Scope** | 9種預測範圍選擇 (see Section 3 Need #4) | Dropdown selector | - |
| **Listing Age** | <7天, 7-30天, 30-60天, 60-90天, >90天 | Multi-select chips | ✅ Min/Max days input |
| **Building Type** | 大樓, 華廈, 公寓, 透天 | Multi-select chips | - |
| **Area (坪)** | 10-20, 20-30, 30-40, 40-50, 50+ | Slider + presets | ✅ Min/Max 坪 input |
| **Unit Price (萬/坪)** | <30, 30-40, 40-50, 50-60, >60 | Slider + presets | ✅ Min/Max input |

> **Design Principle**: All numeric filters support both preset chips AND custom min/max text input for precise control.

---

### Need #4: Multiple Ranking Methods with Visual Differentiation

**User Statement**: "Display filtered data with multiple ranking methods; map shows different visual effects based on ranking"

#### How Requirements:

> **Core Architecture**: 系統提供 **兩種預測模式**，使用者可自由切換：
> - **Mode A (個別範圍)**: 9種預測範圍，各自產生對應排名
> - **Mode B (綜合預測)**: 5種組合方法，融合多範圍後產生統一排名
>
> **Technical Reference**: PROJECT_KNOWLEDGE_BASE.md Section 3.3.4 (BayesianScopeFusion) 及 Section 5.6.2 (5種進階組合排名)

**Core Formula**: `diff_pct = (asking - predicted) / predicted × 100` → Sort ASC (負值=便宜)

---

##### Mode A: 9種預測範圍與對應排名 (Individual Scope Predictions & Rankings)

使用者選擇單一預測範圍，系統基於該範圍的預測價格計算 diff_pct 並排名。

> **完整技術規格**: PROJECT_KNOWLEDGE_BASE.md Section 3.3.1 & 5.6.1

| # | Scope | 預測範圍 | Min n_eff | 適用場景 |
|---|-------|----------|-----------|----------|
| 1 | ML_ENSEMBLE | ML模型 | N/A | 全域比較基準 |
| 2 | COMMUNITY | 社區 | 5 | 大型社區分析 |
| 3-8 | RADIUS_30M~500M | 30m~500m半徑 | 3~20 | 本地鄰里分析 |
| 9 | ROAD_SECTION | 路段 | 5 | 商圈/主幹道分析 |

---

##### Mode B: 5種綜合預測與對應排名 (Combined Prediction Methods & Rankings)

使用者選擇組合方法，系統融合多個範圍的預測結果後產生統一預測價格和排名。

> **完整技術規格**: PROJECT_KNOWLEDGE_BASE.md Section 3.3.4 (BayesianScopeFusion) & Section 5.6.2

| Code | 組合方式 | Combined Method | Formula | 目標使用者 | 預設 |
|------|----------|-----------------|---------|------------|------|
| A | 統一投資分數 | Unified Investment Score | 0.50×diff + 0.25×trend + 0.15×urgency + 0.10×consistency | 平衡型 | ✓ |
| B | 貝葉斯融合 | Bayesian Fused | Precision-weighted fusion of all 9 scopes | 資料導向型 | |
| C | 安全邊際 | Safety Margin | (mean - 1.0×std - asking) / asking | 保守型 | |
| D | 快速成交 | Quick Flip | urgency × (-diff_pct) | 積極型 | |
| E | 趨勢調整 | Trend-Adjusted | diff_pct × (1 + local_trend) | 成長型 | |

---

##### UI Implementation: 預測模式切換器

```
┌─────────────────────────────────────────────────────────┐
│ 預測模式選擇                                             │
├─────────────────────────────────────────────────────────┤
│ [● 綜合預測] [○ 個別範圍]                               │
│                                                         │
│ ─── 綜合預測模式選擇 ───                                │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ [✓統一投資分數(預設)] [貝葉斯融合] [安全邊際]        │ │
│ │ [快速成交]           [趨勢調整]                     │ │
│ └─────────────────────────────────────────────────────┘ │
│                                                         │
│ ─── 或選擇個別範圍 ───                                  │
│ ┌─────────────────────────────────────────────────────┐ │
│ │ Dropdown: [ML模型 ▾]                                 │ │
│ │   ├── ML模型 (全域)                                  │ │
│ │   ├── 社區                                           │ │
│ │   ├── 30m半徑 ~ 500m半徑                            │ │
│ │   └── 路段                                           │ │
│ └─────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

**UI Behavior**:
1. **Default**: 綜合預測模式 → 統一投資分數 (Unified Investment Score)
2. **Mode Switch**: Radio buttons toggle between 綜合預測 / 個別範圍
3. **Combined Mode**: 5 chip buttons to select combination method
4. **Individual Mode**: Dropdown to select one of 9 scopes
5. **Comparison Panel**: Single property detail shows ALL predictions (9 scopes + 5 combined)

> **Reference**: PROJECT_KNOWLEDGE_BASE.md Section 3.3.1 & 5.6


> **Note**: The following visual specifications are **preliminary drafts only**. Final UI design should follow professional visual design standards during implementation phase. These are rough references, not binding specifications.

**Visual Effects for Map (Draft)**:
| Rank | Marker Size | Color | Opacity | Animation |
|------|-------------|-------|---------|-----------|
| #1-5 | Extra Large | Gold/Star | 100% | Pulse animation |
| #6-20 | Large | Green | 90% | None |
| #21-50 | Medium | Yellow-Green | 80% | None |
| #51-100 | Small | Yellow | 70% | None |
| #100+ | Tiny | Gray | 50% | None |

---

### Need #5: Transparent Backend Logic & Data Processing Flow

**User Statement**: "See detailed backend data for each UI element; clear understanding of how results are derived"


#### How Requirements:

**Transparency Features**:
| Feature | Implementation |
|---------|----------------|
| **Prediction Breakdown** | Show all 9 scope predictions with individual n_eff and quality grades |
| **Weight Visualization** | Bar chart showing how Bayesian fusion weighted each scope |
| **Comparable Transactions** | List actual transactions that influenced the prediction |
| **Confidence Interval Display** | Show 80% and 90% CI visually |
| **Inconsistency Explanation** | When scopes disagree, explain why (e.g., "Community price differs from area average") |

**UI Implementation**:
- **Expandable detail panels**: Click to see full calculation breakdown
- **Tooltip on every metric**: Hover to see formula and source
- **"Explain this prediction" button**: Natural language explanation of how the price was derived

---

### Need #6: Data Status & Update Timestamps

**User Statement**: "Clearly see status of each data type (last update time, quantity)"


#### How Requirements:

**Data Status Dashboard**:
| Data Type | Display Info |
|-----------|--------------|
| **591 Listings** | Last scrape: 2026-02-08 14:30 \| Active: 279 \| New today: 12 |
| **LVR Transactions** | Period: 114Q4 (2025 Oct-Dec) \| Count: 4,523 \| Next update: 2026-02-15 |
| **Geocode Cache** | Cached: 8,234 addresses \| Hit rate: 94% |
| **ML Model** | Trained: 2026-02-01 \| Training data: 45,678 transactions |
| **Predictions** | Computed: 2026-02-08 14:35 \| Stale: 0 |

**Status Indicators**:
- Green dot: Updated within 1 hour
- Yellow dot: Updated within 24 hours
- Red dot: Stale (>24 hours or failed update)

---

### Need #7: App Status & Progress Indicators

**User Statement**: "Clearly see current app status (map updating, waiting, calculating)"

#### How Requirements:

**Status Bar Component**:
```
┌─────────────────────────────────────────────────────────┐
│ Status: [●] Calculating predictions... (47/279)         │
│ [████████████░░░░░░░░░░░░░░░░] 17%   ETA: 2 min        │
└─────────────────────────────────────────────────────────┘
```

**Status States**:
| State | Visual | Meaning |
|-------|--------|---------|
| IDLE | Green dot | Ready for interaction |
| LOADING_DATA | Spinner | Fetching from database |
| CALCULATING | Progress bar | Running predictions |
| UPDATING_MAP | Map spinner | Rendering map updates |
| ERROR | Red exclamation | Operation failed (with error message) |
| SYNCING | Cloud icon | Syncing with 591 |

---

### Need #8: Step-by-Step Reasoning Logic Display

**User Statement**: "See step-by-step reasoning behind prediction/calculation"

#### How Requirements:

**Prediction Audit Trail**:
```
┌─────────────────────────────────────────────────────────┐
│ PREDICTION BREAKDOWN for 桃園市中壢區XX路XX號           │
├─────────────────────────────────────────────────────────┤
│ Step 1: Feature Extraction                              │
│   • Building age: 15 years (2026 - 2011)               │
│   • Area: 35.2 坪 (116.4 m²)                           │
│   • Floor: 7/12 (floor_ratio: 0.58)                    │
│   • District: 中壢區 (encoded: 0.847)                   │
│                                                         │
│ Step 2: ML Ensemble Prediction                          │
│   • XGBoost: 48.2 萬/坪                                 │
│   • LightGBM: 49.1 萬/坪                                │
│   • CatBoost: 47.8 萬/坪 (uncertainty: ±2.3)           │
│   • Meta-learner (Ridge): 48.4 萬/坪                    │
│                                                         │
│ Step 3: Multi-Scope Estimation                          │
│   • Community (世紀花園): 46.5 萬/坪 (n_eff: 18, Grade B)│
│   • 100m Radius: 47.2 萬/坪 (n_eff: 32, Grade A)        │
│   • 300m Radius: 48.0 萬/坪 (n_eff: 67, Grade A)        │
│   • Road Section: 47.8 萬/坪 (n_eff: 24, Grade B)       │
│                                                         │
│ Step 4: Bayesian Fusion                                 │
│   • Prior (district mean): 46.2 萬/坪                   │
│   • Posterior weight: 0.72 (high data availability)     │
│   • Fused prediction: 47.5 萬/坪                        │
│   • 90% CI: [44.1, 50.9] 萬/坪                          │
│                                                         │
│ Step 5: Final Output                                    │
│   • Predicted price: 47.5 萬/坪 × 35.2 坪 = 1,672 萬    │
│   • Asking price: 1,480 萬                              │
│   • Diff: -11.5% (Below Market) ✓                       │
│   • Quality: A (High confidence)                        │
│   • Consistency: ✓ (std across scopes: 0.78萬, <15%)    │
└─────────────────────────────────────────────────────────┘
```

---

### Need #9: Favorites/Bookmarking System

**User Statement**: "Bookmark 591 ads, rate (5 stars), add notes, track contact status, filter/rank favorites"

#### How Requirements:

**Favorites Data Model**:
```python
@dataclass
class FavoriteProperty:
    listing_id: str                    # 591 listing ID
    saved_at: datetime                 # When first saved
    last_viewed_at: datetime           # Last interaction
    rating: int                        # 1-5 stars
    notes: str                         # Free-text notes
    tags: list[str]                    # ["never_contacted", "contacted", "visited", "negotiating", "rejected", "purchased"]
    initial_asking_price: float        # Price when saved (track drops)
    current_asking_price: float        # Current price (auto-updated)
    price_drop_count: int              # Number of price drops
    alert_enabled: bool                # Price drop notifications
```

**Favorites UI Features**:
- Star rating with click-to-set
- Quick tags as colored chips
- Note editor with rich text
- Sort by: Date saved, Rating, Price drop, Last activity
- Filter by: Tags, Rating, Price change
- Map view of favorites only
- Export favorites to Excel/CSV

---

### Need #10: Pre-Computed Efficiency

**User Statement**: "Efficiency - pre-calculate during data updates, not during user interaction"

#### ML Training Policy (確認)

| Component | Retrain Frequency | Trigger | Notes |
|-----------|-------------------|---------|-------|
| **ML Model (XGBoost/LightGBM/CatBoost)** | Quarterly (~3 months) | New LVR data release | ⚠️ Time-consuming, avoid frequent retraining |
| **Kernel Regression (Multi-scope)** | Per 591 scrape | New listing data | Fast, can update frequently |
| **Bayesian Fusion** | Per 591 scrape | New predictions | Fast, can update frequently |
| **Ranking Calculations** | Per 591 scrape | New diff_pct values | Fast, can update frequently |
| **Filter Index** | Per 591 scrape | New/changed listings | Fast, can update frequently |

> **Key Principle**: ML training is expensive (hours). Only retrain when new government LVR quarterly data is released. All other calculations (kernel regression, ranking, etc.) can run after each 591 scrape.

#### How Requirements:

**Pre-Computation Pipeline**:
```
591 Scrape (Every 1-2 hours)
    ↓
Data Validation & Enrichment
    ↓
Feature Engineering (batch)
    ↓
ML Predictions (batch all listings)
    ↓
Multi-Scope Calculations (batch)
    ↓
Bayesian Fusion (batch)
    ↓
Ranking Computation (all methods)
    ↓
Store Results in SQLite/Redis
    ↓
App reads from cache (instant)
```

**Cached Data Structure**:
| Table | Contents | Refresh Frequency |
|-------|----------|-------------------|
| `listing_predictions` | All 9-scope predictions per listing | On data update |
| `ranking_cache` | Pre-sorted ranking lists by method | On data update |
| `filter_index` | Inverted index for fast filtering | On data update |
| `map_geojson` | Pre-rendered GeoJSON for map | On data update |

---

## 4. Latent Needs Discovery

Based on professional investor workflow, these **unstated but likely needs** are identified:

### 4.1 Alert & Notification System

**Need**: Real-time alerts when new undervalued properties appear

**Rationale**: "好房子可能7天內就被搶走" (Good properties may be taken within 7 days) - per ceca investment philosophy

**Features**:
- Push notifications for new listings matching criteria
- Price drop alerts for saved properties
- Daily digest email with top opportunities
- Configurable alert thresholds

---

### 4.2 Historical Price Tracking

**Need**: Track price changes over time for any property

**Rationale**: Multiple price drops indicate motivated seller; supports negotiation strategy

**Features**:
- Price history chart per listing
- Days since last price change
- Total drop percentage since first listing
- Comparison to market trend

---

### 4.3 Comparable Transaction Analysis (詳細說明)

**What It Is**: A feature that shows the user the actual historical LVR (實價登錄) transactions that the ML/kernel prediction algorithm used to calculate the predicted price for a specific 591 listing.

**Why It Matters**:

| Benefit | Explanation |
|---------|-------------|
| **Transparency** | User can verify that the prediction is based on relevant, similar properties |
| **Validation** | Identifies if prediction was influenced by appropriate comparables (same building type, similar age, nearby location) |
| **Anomaly Detection** | Highlights if any comparable is an outlier (unusually high/low price) that may skew prediction |
| **Negotiation Support** | Provides concrete evidence for price discussions with sellers ("nearby units sold for X") |
| **Trust Building** | User understands HOW the system arrived at the predicted price |

**Features**:
- List of 5-10 most similar transactions used in prediction
- For each comparable: Distance (meters), Time (days ago), Similarity score (0-100%)
- Transaction price (萬/坪) vs. current prediction
- Highlight outliers that may skew prediction (marked in orange/red)
- Map overlay showing comparable locations relative to target property

**Example Display**:
```
┌─────────────────────────────────────────────────────────────┐
│ Comparable Transactions for: 桃園市中壢區XX路XX號            │
├─────────────────────────────────────────────────────────────┤
│ #1 同社區 3F/12F   32坪   47.2萬/坪   2025-10-15   95% 相似度 │
│ #2 50m內  5F/10F   28坪   46.8萬/坪   2025-09-20   89% 相似度 │
│ #3 100m內 8F/15F   35坪   48.1萬/坪   2025-11-01   85% 相似度 │
│ ⚠️ #4 100m內 1F    42坪   39.5萬/坪   2025-08-10   72% 相似度 │
│    (Outlier: Ground floor typically lower price)            │
└─────────────────────────────────────────────────────────────┘
```

---

### 4.4 Negotiation Strategy Advisor

**Need**: Recommended bid strategy based on analysis

**Rationale**: User mentioned urgency tiers affect negotiation approach (斡旋金 vs 要約書)

**Features** (from PROJECT_KNOWLEDGE_BASE.md Section 4.2):
- Suggested bid range (low/recommended/high)
- Tactic recommendation (斡旋金/要約書/標準議價)
- Urgency-adjusted negotiation tips
- Price drop history integration

---

### 4.5 Investment Portfolio Dashboard

**Need**: Overview of all saved/purchased properties

**Rationale**: Professional investors manage multiple deals simultaneously

**Features**:
- Pipeline view: Tracking → Contacted → Negotiating → Purchased
- Investment summary statistics
- Performance tracking (if purchase price is entered)
- Calendar integration for viewings

---

### 4.6 Data Export & Reporting

**Need**: Export analysis to Excel/PDF for offline review or sharing

**Rationale**: May need to share with partners, present to contractors

**Features**:
- Export filtered list to Excel
- Detailed property report PDF
- Batch export for favorites
- Include prediction breakdown in export

---

### 4.7 Agent/Broker Information

**Need**: Track which agents are listing which properties

**Rationale**: Build relationships with agents who list good deals

**Features**:
- Agent name and contact per listing
- Count of listings per agent
- Agent's average diff_pct (are their listings typically above or below market?)

---

### 4.8-4.10 Frozen Features
> **[FROZEN]** 以下功能暫不開發，未來可能重新評估：
> - 4.8 裝修成本估算器
> - 4.9 Mobile Field App（目前以桌面版為主）
> - 4.10 多城市擴展（目前僅支援桃園市）

---

## 5. Feature Gap Analysis

### 5.1 Currently Specified vs. User Needs

| User Need | PROJECT_KNOWLEDGE_BASE.md Status | Gap |
|-----------|----------------------------------|-----|
| Below-market discovery | ✅ Fully specified (Section 5) | None |
| Interactive map | ⚠️ Mentioned but not detailed | Need map spec |
| Stackable filters | ✅ Specified (Section 2.3.1) | UI implementation details needed |
| Multiple ranking methods | ✅ Specified (Section 5.6) | None |
| Backend transparency | ⚠️ Data model exists; UI not specified | Need transparency UI spec |
| Data status display | ❌ Not specified | Full spec needed |
| App status indicators | ❌ Not specified | Full spec needed |
| Step-by-step reasoning | ⚠️ Data available; display not specified | Need UI spec |
| Favorites system | ❌ Not specified | Full spec needed |
| Pre-computation | ⚠️ Implied but not detailed | Need pipeline spec |

### 5.2 Recommended Additions to PROJECT_KNOWLEDGE_BASE.md

1. **Section 6.5**: UI Component Specifications
2. **Section 6.6**: Status & Notification System
3. **Section 6.7**: Favorites & Bookmarking System
4. **Section 6.8**: Pre-Computation Pipeline Architecture
5. **Section 6.9**: Map Visualization Specifications

---

## 6. UI/UX Requirements Matrix

> **Note**: UI/UX specifications are preliminary. Detailed UI/UX design will be in a separate document.



### 6.1 Screen Hierarchy

```
┌─────────────────────────────────────────────────────────┐
│ MAIN NAVIGATION                                         │
├─────────────────────────────────────────────────────────┤
│ Dashboard │ Search │ Map │ Favorites │ Settings        │
└─────────────────────────────────────────────────────────┘

Dashboard
├── Summary Statistics (KPIs)
├── Top 10 Opportunities (Quick List)
├── Data Status Panel
└── Recent Activity

Search/Filter
├── Filter Panel (Left Sidebar)
│   ├── Price Differential Filter
│   ├── District Multi-Select
│   ├── Price Range Slider
│   ├── Building Age Slider
│   ├── Urgency Tier Filter
│   ├── Quality Grade Filter
│   └── Advanced Filters (Expandable)
├── Results List (Center)
│   ├── Sort Selector
│   ├── Ranking Method Selector
│   └── Paginated Property Cards
└── Quick Stats (Right Sidebar)

Map View
├── Interactive Map (Main Area)
│   ├── Property Markers (color-coded by rank)
│   ├── District Boundaries (optional)
│   └── Heat Map Toggle
├── Mini Filter Bar (Top)
├── Legend Panel
└── Clicked Property Popup

Property Detail (Modal or Page)
├── Header (Address, Community, Key Metrics)
├── Prediction Breakdown Tab
├── Comparable Transactions Tab
├── Price History Tab
├── Negotiation Advisor Tab
└── Action Bar (Save, Share, Contact)

Favorites
├── Filter Bar
├── View Toggle (List/Map/Pipeline)
├── Property Cards with Notes/Ratings
└── Bulk Actions (Export, Delete)

Settings
├── Notification Preferences
├── Default Filters
├── Display Preferences
└── Account/API Settings
```

### 6.2 Key UI Components

| Component | Purpose | Priority |
|-----------|---------|----------|
| **PropertyCard** | Display single property with key metrics | P0 |
| **FilterPanel** | Stackable filter controls | P0 |
| **RankingSelector** | Switch between ranking methods | P0 |
| **MapView** | Interactive property map | P0 |
| **PredictionBreakdown** | Multi-scope prediction display | P0 |
| **StatusBar** | App status and progress | P0 |
| **DataStatusPanel** | Data freshness indicators | P1 |
| **FavoriteManager** | Bookmark, rate, tag properties | P1 |
| **AlertCenter** | Notification preferences and history | P1 |
| **ReasoningPanel** | Step-by-step calculation display | P1 |
| **NegotiationAdvisor** | Bid strategy suggestions | P2 |
| **ExportDialog** | Excel/PDF export options | P2 |

---

## 7. Technical Requirements Derived from Needs

### 7.1 Performance Requirements

| Requirement | Target | Rationale |
|-------------|--------|-----------|
| Initial load time | <3 seconds | User expects fast startup |
| Filter application | <500ms | Real-time feel for filter changes |
| Map marker rendering | <1 second for 500 markers | Smooth map experience |
| Search results | <1 second | Quick keyword search |
| Prediction lookup | <100ms | Pre-computed, cached |

### 7.2 Data Architecture Requirements

| Requirement | Implementation |
|-------------|----------------|
| Pre-computed predictions | Store in SQLite with indexed lookup |
| Fast filtering | Inverted index for common filters |
| Map data | Pre-rendered GeoJSON cache |
| Favorites sync | Local SQLite + optional cloud backup |

### 7.3 Real-Time Requirements

| Feature | Update Frequency | Technology |
|---------|------------------|------------|
| 591 listing sync | Every 1-2 hours | Background scheduler |
| Prediction refresh | After each sync | Batch processing |
| Price drop detection | On sync | Comparison with previous state |
| Alert dispatch | Immediately on trigger | Push notification system |

---

## 8. Future Scalability Considerations

### 8.1-8.2 Frozen Expansion Features
> **[FROZEN]** 以下擴展功能暫不開發：
> - 8.1 Geographic Expansion（目前僅桃園市）
> - 8.2 Multi-user Support（目前單一使用者系統）

### 8.3 Data Source Expansion Plan (研究完成 2026-02-08)

> **[已完成研究]** 台灣主要房屋買賣網站平台調查完成，排除特定房屋公司平台。

**Current Sources**:
| Source | Type | Status | Data |
|--------|------|--------|------|
| **591房屋交易網** | Aggregator | ✅ Primary | Asking prices, property details |
| **Government LVR** | Transaction Data | ✅ Primary | Historical transaction prices (training data) |

**Expansion Candidates (獨立/綜合平台)**:
| Source | URL | Priority | Type | Value |
|--------|-----|----------|------|-------|
| **樂屋網** | rakuya.com.tw | HIGH | Aggregator | Multi-agent aggregation, excellent coverage |
| **樂居** | leju.com.tw | HIGH | Analytics/Listings | Strong price analytics + listings |
| **5168實價登錄比價王** | houseprice.tw | MEDIUM | Price Comparison | Price data focus, free |
| **好房網** | housefun.com.tw | MEDIUM | Media Platform | TVBS media group |
| **房屋王** | housetube.tw | LOW | Aggregator | Smaller coverage, free |
| **買購網** | mygonews.com | LOW | News/Listings | Real estate news + listings |
| **內政部不動產API** | - | HIGH | Official API | Faster LVR data access |

**Excluded Platforms (特定公司平台)**:
| Platform | Exclusion Reason |
|----------|------------------|
| 信義房屋, 中信房屋, 永慶房屋, 台灣房屋, 住商不動產, 有巢氏房屋, 東森房屋 | 單一公司平台，資訊多樣性有限 |

**Architecture**: Pluggable scraper interface with unified `Listing` schema and fingerprint-based deduplication.

> **Reference**: See PROJECT_KNOWLEDGE_BASE.md Section 2.4 for detailed implementation.

---

## 9. Implementation Priority Framework

### 9.1 Priority Tiers (Updated Based on User Feedback)

**User Preferences Confirmed**:
- Map: All use cases equally important (clusters, neighborhood comparison, field navigation)
- Pipeline: Detailed CRM-like tracking required
- Alerts: All trigger types needed (new listings, price drops, market trends)
- Transparency: Both summary AND full technical breakdown needed
- ROI Calculation: Simple (Predicted resale - Purchase price), no renovation cost complexity
- Offline Mode: Essential for field work
- Integrations: Free tools only (Leaflet/OpenStreetMap recommended over Google Maps to avoid API costs)

#### Tier 0: MVP Core (Must Have)
1. Multi-scope price prediction engine
2. Stackable filter system
3. Property list view with ranking
4. **Full-featured interactive map** (clusters, comparison, mobile-ready)
5. Prediction breakdown display (summary + expandable full technical)
6. Data status indicators
7. App status/progress indicators

#### Tier 1: Essential Features (Should Have)
8. **Detailed CRM-like favorites/pipeline tracking**
   - Contact history
   - Follow-up reminders
   - Deal stages (Tracking → Contacted → Negotiating → Purchased/Rejected)
   - Projected ROI calculation
9. Step-by-step reasoning panel (dual mode: summary + full breakdown)
10. Pre-computation pipeline
11. Multiple ranking methods selector
12. Map marker visual differentiation by rank

#### Tier 2: Enhanced Features (High Priority based on user feedback)
13. **Full notification/alert system**
    - New listings matching criteria
    - Price drops on saved properties
    - Market trend change digests
14. Negotiation advisor
15. Excel/PDF export
16. Price history tracking
17. Comparable transaction display
18. Mobile responsive design (for field use)

#### Tier 2.5: Field Operations (User-Critical)
19. **Offline mode for field visits** (cached favorites, map tiles)
20. Mobile-optimized UI for touch interaction
21. One-tap navigation to property (URL scheme to maps app)

#### Tier 3: Future Expansion
22. Multi-city support
23. Renovation cost estimator
24. Portfolio dashboard
25. Agent analytics

### 9.2 Development Phases Recommendation

| Phase | Duration | Deliverables |
|-------|----------|--------------|
| **Phase 1** | 4-6 weeks | Tier 0 (Core prediction + basic UI) |
| **Phase 2** | 3-4 weeks | Tier 1 (Favorites, reasoning, pre-computation) |
| **Phase 3** | 3-4 weeks | Tier 2 (Alerts, export, enhanced UX) |
| **Phase 4** | Ongoing | Tier 3 (Expansion features) |

---

## 10. Technology Recommendations (Cost-Optimized)

### 10.1 Map Technology (Free Options)

| Option | Cost | Pros | Cons |
|--------|------|------|------|
| **Leaflet + OpenStreetMap (Recommended)** | Free | Open source, no API limits, full control | Slightly less polished than Google |
| **Mapbox GL JS** | Free tier: 50,000 loads/month | Beautiful maps, good mobile performance | May exceed free tier with heavy use |
| **Google Maps JavaScript API** | $200 free credit/month (~28,000 loads) | Best geocoding, familiar UI | Costs if exceeding free tier |

**Recommendation**: Use **Leaflet + OpenStreetMap** for map display (completely free, unlimited), with Taiwan NLSC (National Land Surveying and Mapping Center) tiles for better Taiwan street data.

### 10.2 Navigation Integration (Free)

| Option | Implementation | Cost |
|--------|----------------|------|
| **Open with Google Maps (Recommended)** | `geo:lat,lng` URL scheme | Free (opens user's Google Maps app) |
| **Open with Apple Maps** | `maps://` URL scheme | Free (iOS only) |
| **OpenRouteService** | API for directions | Free tier: 2,000 requests/day |

**Recommendation**: Use URL schemes to open the user's default map app for navigation. This is free and works on all devices.

### 10.3 Offline Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   OFFLINE STRATEGY                       │
├─────────────────────────────────────────────────────────┤
│ Cached Data (SQLite local DB):                          │
│ • All favorite properties with full prediction data     │
│ • Recently viewed properties (last 50)                  │
│ • Map tiles for Taoyuan (pre-downloaded)                │
│ • Search index for cached properties                    │
│                                                         │
│ Requires Connection:                                    │
│ • New listing search                                    │
│ • Real-time filtering of non-cached data                │
│ • Price updates and alerts                              │
│                                                         │
│ Sync Strategy:                                          │
│ • Auto-sync when connection restored                    │
│ • Conflict resolution: server wins for prices           │
│ • Local edits (notes, ratings) sync to cloud            │
└─────────────────────────────────────────────────────────┘
```

### 10.4 Full Technology Stack Recommendation

| Component | Technology | Rationale |
|-----------|------------|-----------|
| **Frontend** | Streamlit (MVP) → React (if scaling) | Rapid development, Python-native |
| **Map Library** | Folium (Streamlit) / Leaflet (React) | Free, open source |
| **Map Tiles** | OpenStreetMap + Taiwan NLSC | Free, good Taiwan coverage |
| **Database** | SQLite (local) + PostgreSQL (if cloud) | Simple, powerful |
| **Caching** | Redis or SQLite FTS | Fast filtering |
| **Offline** | Service Worker + IndexedDB (web) | Progressive Web App (PWA) |
| **Notifications** | Web Push API (free) | No third-party service needed |

---

## Summary: Complete User Needs Checklist

### Core Investment Workflow Needs (All Essential)
- [ ] Multi-scope price prediction with confidence intervals
- [ ] Below-market-value property discovery and ranking
- [ ] Stackable multi-filter system (10+ filter types)
- [ ] Interactive map with rank-based visual differentiation
- [ ] Dual-view: synchronized list + map display
- [ ] Multiple ranking method selection
- [ ] Pre-computed predictions for instant performance

### Transparency & Trust Needs (All Essential)
- [ ] Summary prediction breakdown (always visible)
- [ ] Full technical breakdown (expandable)
- [ ] Step-by-step reasoning audit trail
- [ ] Data status dashboard (last update, counts, freshness)
- [ ] App status indicators (loading, calculating, error states)
- [ ] Inconsistency explanations when predictions disagree

### Pipeline & Tracking Needs (CRM-Level)
- [ ] Favorites with 5-star ratings
- [ ] Rich notes per property
- [ ] Pipeline stages (Tracking → Contacted → Negotiating → Purchased/Rejected)
- [ ] Contact history tracking
- [ ] Follow-up reminders/calendar
- [ ] Simple ROI calculation (Predicted - Purchase)

### Alert & Notification Needs (All Types)
- [ ] New listing alerts matching criteria
- [ ] Price drop alerts for saved properties
- [ ] Market trend change digests (weekly)
- [ ] Configurable alert thresholds

### Field Operations Needs
- [ ] Mobile responsive UI
- [ ] Offline mode (cached favorites + map tiles)
- [ ] One-tap navigation to property
- [ ] Quick property lookup by address

### Export & Integration Needs
- [ ] Excel export with full prediction data
- [ ] PDF property report generation
- [ ] Free map integration (Leaflet + OpenStreetMap)
- [ ] URL-based navigation app launch

---

**Document Prepared For**: Taiwan Property Ranking System Development

**Confirmed User Preferences**:
1. All map use cases equally important
2. Detailed CRM-like pipeline tracking
3. All alert types needed
4. Both summary + full technical transparency
5. Simple ROI (no renovation cost complexity)
6. Offline mode essential for field work
7. Free tools only (no paid APIs)

---

*Document Version: 1.0.0*
*Created: 2026-02-08*
*Related Document: PROJECT_KNOWLEDGE_BASE.md*
