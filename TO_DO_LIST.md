# Taiwan Property Ranking System
# Professional Project Management & Development Plan (TO-DO LIST)

**Version**: 1.0.0
**Date**: 2026-02-09
**Status**: Active Development
**Methodology**: Hybrid Agile-Waterfall with Phase Gates

---

## Executive Summary

This document provides a comprehensive project management plan for the Taiwan Property Ranking System - a professional ML-powered real estate investment tool. The plan includes:

- **10 Development Phases** with clear deliverables and acceptance criteria
- **8-Category Testing Strategy** with specific test cases
- **Quality Assurance Framework** with Definition of Done for each component type
- **Error Prevention & Detection Mechanisms**
- **CI/CD Pipeline Design**
- **Metrics and KPIs** for measuring success

### Current Status Assessment

| Component | Completion | Status |
|-----------|------------|--------|
| Multi-Platform Scrapers | 90% | 5 platforms integrated |
| Database Layer (SQLAlchemy) | 95% | Full schema complete |
| Deduplication Engine | 85% | 3-tier fingerprinting working |
| Feature Engineering | **95%** | 51+ feature pipeline implemented |
| ML Model Integration | **95%** | ✅ Core implementation complete |
| API Layer | **95%** | ✅ FastAPI implementation complete |
| Frontend Framework | **100%** | ✅ React 19 + TypeScript complete |
| Frontend-Backend Integration | **100%** | ✅ React Query + API client complete |
| Frontend Components | 90% | shadcn/ui + StatusDashboard complete |
| Map Visualization | **95%** | ✅ React-Leaflet + Clustering complete |

---

## Project Management Addendum

### Risk Register

| ID | Risk | Prob | Impact | Score | Mitigation | Owner | Status |
|----|------|------|--------|-------|------------|-------|--------|
| R001 | Cloudflare blocking Leju scraper | 0.8 | 0.6 | 0.48 | Research bypass techniques, implement residential proxies, consider alternative data sources | Backend | Active |
| R002 | ML model MAPE exceeds 15% target | 0.5 | 0.8 | 0.40 | Early validation on holdout set, iterative hyperparameter tuning, ensemble diversity | ML Eng | Monitoring |
| R003 | Frontend test coverage below 70% | 0.7 | 0.5 | 0.35 | Establish testing culture, CI enforcement, component testing templates | Frontend | Active |
| R004 | 591 API structure changes break scraper | 0.4 | 0.9 | 0.36 | Monitor page structure changes, implement graceful degradation, alert on scrape failures | Backend | Monitoring |
| R005 | Database migration issues | 0.3 | 0.8 | 0.24 | Always create down migrations, backup before deploy, test on staging first | DevOps | Monitoring |
| R006 | Quality Grade D rate exceeds 40% | 0.3 | 0.7 | 0.21 | Increase data collection frequency, improve geocoding accuracy, expand comparable radius | ML Eng | Pending |
| R007 | API latency exceeds p95 200ms target | 0.4 | 0.5 | 0.20 | Pre-computation pipeline, database indexing, response caching | Backend | Pending |

### RACI Matrix

| Phase | DRI (Responsible) | Accountable | Consulted | Informed |
|-------|-------------------|-------------|-----------|----------|
| Phase 0: Foundation | Backend Engineer | Tech Lead | DevOps, ML Eng | PM |
| Phase 1: ML Integration | ML Engineer | Tech Lead | Data Scientist, Backend | PM |
| Phase 2: API Layer | Backend Engineer | Tech Lead | Frontend, ML Eng | PM |
| Phase 3: Frontend Integration | Frontend Engineer | Tech Lead | Backend, UX | PM |
| Phase 4: Map Visualization | Frontend Engineer | Tech Lead | UX, Backend | PM |
| Phase 5: CRM Pipeline | Full Stack | Tech Lead | UX | PM |
| Phase 6-10: Post-MVP | Varies | Tech Lead | Cross-functional | PM |

### Progress Tracking Legend

| Symbol | Status | Notes |
|--------|--------|-------|
| ⬜ | Not Started | Task not yet begun |
| 🔄 | In Progress | Add: `@assignee`, `est: Xh`, `actual: Yh` |
| 🔵 | Under Review | Code complete, awaiting review |
| ✅ | Completed | All acceptance criteria met |
| ❌ | Blocked | Add: blocker description |
| ⏸️ | On Hold | Add: reason for hold |

### Phase Dependencies (DAG)

```mermaid
graph TD
    P0[Phase 0: Foundation] --> P1[Phase 1: ML Integration]
    P1 --> P2[Phase 2: API Layer]
    P2 --> P3[Phase 3: Frontend Integration]
    P2 --> P4[Phase 4: Map Visualization]
    P3 --> MVP{MVP Release Gate}
    P4 --> MVP
    MVP --> P5[Phase 5: CRM]
    MVP --> P6[Phase 6: Reasoning]
    MVP --> P7[Phase 7: Pre-Computation]
    P5 --> P8[Phase 8: Alerts]
    P7 --> P8
    P8 --> P9[Phase 9: Export & PWA]
    P9 --> P10[Phase 10: Advanced]
    P10 --> PROD{Production Release}
```

### Quality Metrics Dashboard

| Metric | Target | Current | Status | Trend |
|--------|--------|---------|--------|-------|
| Python Test Coverage | ≥80% | 0% | ❌ Not Met | - |
| Frontend Test Coverage | ≥70% | 0% | ❌ Not Met | - |
| ML Model MAPE | <15% | TBD | ⬜ Pending | - |
| API p95 Latency | <200ms | TBD | ⬜ Pending | - |
| Quality Grade A Rate | >30% | TBD | ⬜ Pending | - |
| Defect Escape Rate | <10% | TBD | ⬜ Pending | - |
| Pre-commit Pass Rate | 100% | TBD | ⬜ Pending | - |
| CI Pipeline Pass Rate | >95% | TBD | ⬜ Pending | - |

### Standards Documents Reference

| Document | Purpose | Location |
|----------|---------|----------|
| CODING_STANDARDS.md | Hard & soft coding standards, enforcement | `docs/CODING_STANDARDS.md` |
| QA_FRAMEWORK.md | DoD, DoR, ATP templates, review guidelines | `docs/QA_FRAMEWORK.md` |
| TESTING_STRATEGY.md | Test pyramid, ML tests, coverage targets | `docs/TESTING_STRATEGY.md` |
| .pre-commit-config.yaml | Pre-commit hooks configuration | `.pre-commit-config.yaml` |
| CI/CD Pipeline | GitHub Actions workflow | `.github/workflows/ci.yml` |

---

## 1. Project Management Methodology

### 1.1 Hybrid Approach: Modified Scrum with Phase Gates

```
Phase Gates (Waterfall elements):
├── Phase 0: Foundation Stabilization ──► Gate Review
├── Phase 1: ML Integration ────────────► Gate Review (MVP Critical)
├── Phase 2: API Layer ─────────────────► Gate Review
├── Phase 3: Frontend Integration ──────► Gate Review
├── Phase 4: Map Visualization ─────────► Gate Review
│   └── [MVP RELEASE GATE]
├── Phase 5: CRM Pipeline ──────────────► Gate Review
├── Phase 6: Reasoning Display ─────────► Gate Review
├── Phase 7: Pre-Computation ───────────► Gate Review
├── Phase 8: Alerts & Notifications ────► Gate Review
├── Phase 9: Export & Field Operations ─► Gate Review
└── Phase 10: Advanced Features ────────► Production Release

Within Each Phase (Agile elements):
├── 1-week sprints
├── Daily standup (15 min)
├── Continuous integration
└── Sprint retrospectives
```

### 1.2 Priority Tier Alignment (from USER_REQUIREMENTS_ANALYSIS.md)

| Tier | Description | Phases |
|------|-------------|--------|
| **Tier 0 (MVP Core)** | Multi-scope prediction, filters, list, map | Phases 1-4 |
| **Tier 1 (Essential)** | CRM pipeline, reasoning, pre-computation | Phases 5-7 |
| **Tier 2 (High Priority)** | Alerts, export, price history | Phases 8-9 |
| **Tier 2.5 (Field Ops)** | Offline mode, mobile UI, one-tap nav | Phase 9 |
| **Tier 3 (Future)** | Multi-city, renovation estimator | Phase 10+ |

---

## 2. Development Phases TO-DO

### Phase 0: Foundation Stabilization ✅ COMPLETED
**Duration**: 1-2 weeks | **Effort**: Medium | **Priority**: Pre-MVP
**Completion Date**: 2026-02-10

#### TO-DO Checklist
- [x] **D0.1**: Government LVR data pipeline validation ✅
  - [x] Verify ROC date conversion (民國 → 西元) - All tests pass
  - [x] Confirm LvrFilter removes non-market transactions - Working correctly
  - [x] LVR data loading infrastructure validated
- [x] **D0.2**: Scraper reliability improvements ✅
  - [x] All 5 scrapers importable without errors (591, Rakuya, HouseFun, HousePrice, Leju)
  - [x] Rate limiter with exponential backoff implemented
  - [x] Circuit breaker pattern implemented
  - [x] BeautifulSoup type annotation issues fixed
- [x] **D0.3**: Database integrity verification ✅
  - [x] Deduplication engine validated (fingerprinting, price reconciliation)
  - [x] Database models verified (SourceListing, CanonicalProperty, PriceHistory)
  - [x] Field completeness scoring implemented

#### Acceptance Criteria
- [x] All 5 scrapers can be imported without errors ✅
- [x] LVR pipeline functional with correct date conversion ✅
- [x] Deduplication produces consistent fingerprints ✅
- [ ] Minimum 5,000 canonical properties in database (Current: 86 - requires scraping)

#### Validation Test Suite
- `tests/test_phase0_validation.py` - 45 tests covering all D0.x requirements
  - TestD01LvrDateConverter: 8 tests
  - TestD01LvrFilter: 7 tests
  - TestD01LvrLoader: 2 tests
  - TestD02ScraperImports: 7 tests
  - TestD02ScraperConfiguration: 3 tests
  - TestD02RawListingDataClass: 3 tests
  - TestD03DeduplicationEngine: 4 tests
  - TestD03DatabaseModels: 3 tests
  - TestD03DataValidation: 3 tests
  - TestPhase0Integration: 2 tests
  - TestPhase0Summary: 3 tests

#### Critical Files
- `src/scrapers/platforms/*.py` - Scraper implementations (all 5 working)
- `src/database/models.py` - SQLAlchemy ORM models
- `src/deduplication.py` - Deduplication engine
- `src/lvr/*.py` - LVR data pipeline (loader, filter, date_converter)

---

### Phase 1: ML Integration ✅ SUBSTANTIALLY COMPLETE
**Duration**: 4-6 weeks | **Effort**: XL | **Priority**: MVP Core
**Completion Date**: 2026-02-10

Core ML infrastructure is **fully implemented**. All 51 tests pass.

#### TO-DO Checklist

##### Week 1-2: Feature Engineering Pipeline
- [x] **D1.1**: Implement 51-feature pipeline (`src/ml/features.py`) ✅
  - [x] Age-related features (7): age categories, is_new_building, is_shin_gu_wu, is_post_2003, age_squared, age_log
  - [x] Building type encoding (one-hot): is_apartment_building, is_apartment, is_townhouse, is_villa, is_studio, is_huasha
  - [x] Floor features: floor_ratio, is_ground_floor, is_top_floor, is_high_floor
  - [x] Area features: area_per_room, main_area_ratio, room_density
  - [x] Location features: district encoding, community target encoding
  - [x] Market features: price_trend, price_trend_3m_12m, district averages
  - [x] Seasonal features: trigonometric month/quarter encoding
  - [x] Feature versioning with hash

##### Week 2-3: Stacking Ensemble
- [x] **D1.2**: Build ensemble models (`src/ml/ensemble.py`) ✅
  - [x] XGBoost base model with hyperparameter tuning
  - [x] LightGBM base model with hyperparameter tuning
  - [x] CatBoost base model with uncertainty estimates
  - [x] Ridge meta-learner
  - [x] PurgedTimeSeriesSplit (5-fold OOF with purge/embargo)
  - [x] Model serialization with save/load methods

##### Week 3-4: Multi-Scope Estimator
- [x] **D1.3**: Implement 9 prediction scopes (`src/ml/multi_scope.py`) ✅
  - [x] ML_ENSEMBLE scope (global model)
  - [x] COMMUNITY scope (same building/community)
  - [x] RADIUS_30M scope
  - [x] RADIUS_50M scope
  - [x] RADIUS_100M scope
  - [x] RADIUS_200M scope
  - [x] RADIUS_300M scope
  - [x] RADIUS_500M scope
  - [x] ROAD_SECTION scope
  - [x] Nadaraya-Watson kernel regression with TemporallyAwareKernel
  - [x] Kish effective sample size (n_eff) calculation

##### Week 4-5: Bayesian Fusion Engine
- [x] **D1.4**: Bayesian fusion (`src/ml/bayesian_fusion.py`) ✅
  - [x] HierarchicalPrior with 4-level shrinkage
  - [x] TemporalBayesianEstimator with district growth rates
  - [x] ResidualCalibrator for systematic bias correction
  - [x] BayesianScopeFusion with precision weighting
  - [x] Confidence intervals (80%, 90%) and prediction intervals
  - [x] Inconsistency detection

##### Week 5-6: Prediction Pipeline
- [x] **D1.5**: Pipeline orchestration (`src/ml/pipeline.py`) ✅
  - [x] MLPipeline class with train/predict methods
  - [x] Batch prediction (predict_batch) for all listings
  - [x] Incremental update support (predict_incremental)
  - [x] SQLite-based PredictionCache with TTL
  - [x] Quality grade assignment (A: n_eff≥30, B: n_eff≥15, C: n_eff≥5, D: n_eff<5)
  - [x] compute_price_differential formula

#### Validation Test Suite
- `tests/test_phase1_ml_validation.py` - **51 tests** covering all D1.x requirements
  - TestD11FeatureEngineer: 3 tests
  - TestD11AgeFeatures: 6 tests
  - TestD11FloorFeatures: 4 tests
  - TestD11BuildingTypeEncoding: 1 test
  - TestD11SeasonalFeatures: 2 tests
  - TestD11FeatureVersioning: 2 tests
  - TestD12StackingEnsemble: 5 tests
  - TestD13MultiScopeEstimator: 5 tests
  - TestD14BayesianFusion: 4 tests
  - TestD14QualityGrades: 4 tests
  - TestD15PipelineOrchestration: 5 tests
  - TestD15PredictionCache: 2 tests
  - TestPhase1Integration: 3 tests
  - TestPhase1Summary: 5 tests

#### Critical Files (Implemented)
- `src/ml/__init__.py` - Module exports (~115 lines)
- `src/ml/features.py` - 51-feature engineering (~819 lines)
- `src/ml/ensemble.py` - Stacking ensemble (~830 lines)
- `src/ml/multi_scope.py` - 9 prediction scopes (~907 lines)
- `src/ml/bayesian_fusion.py` - Bayesian fusion engine (~1124 lines)
- `src/ml/pipeline.py` - ML pipeline orchestration (~915 lines)

#### Acceptance Criteria
- [ ] ML model achieves **MAPE < 15%** on holdout test set (⏳ Requires training data)
- [x] All 9 prediction scopes generate valid predictions ✅
- [x] Bayesian fusion produces calibrated confidence intervals (80%, 90%) ✅
- [ ] Batch prediction for 5,000 properties completes in < 5 minutes (⏳ Requires data)
- [x] Quality grades correctly assigned: ✅
  - Grade A: n_eff ≥ 30
  - Grade B: n_eff ≥ 15
  - Grade C: n_eff ≥ 5
  - Grade D: n_eff < 5

#### Minor Gaps (Non-blocking)
- MRT distance feature: Requires external MRT station coordinate data
- listing_age feature: Data exists in DB (true_listing_age_days), integration pending

#### Key Formulas (from PROJECT_KNOWLEDGE_BASE.md)
```python
# Price differential calculation (implemented in compute_price_differential)
diff_pct = (asking_price - predicted_price) / predicted_price * 100

# Constants (defined in src/ml/features.py)
PING_TO_SQM = 3.30579
WAN = 10000

# Urgency tiers
FRESH = 7 days, NORMAL = 30 days, AGING = 60 days, STALE = 90+ days
```

---

### Phase 2: API Layer ✅ SUBSTANTIALLY COMPLETE
**Duration**: 2-3 weeks | **Effort**: Large | **Priority**: MVP Core
**Completion Date**: 2026-02-10

Core API infrastructure is **fully implemented**. All endpoints operational.

#### TO-DO Checklist
- [x] **D2.1**: FastAPI Application Structure (`src/api/main.py`) ✅
  - [x] CORS configuration for frontend (configurable dev/prod origins)
  - [x] Error handling middleware (global exception handling)
  - [x] Request logging with request_id (X-Request-ID header)
  - [x] Rate limiting middleware (100 req/min per IP)

- [x] **D2.2**: Property Endpoints (`src/api/routes/properties.py`) ✅
  - [x] `GET /api/v1/properties` - List with filters, pagination, sorting
  - [x] `GET /api/v1/properties/{id}` - Property detail with predictions
  - [x] `GET /api/v1/properties/{id}/predictions` - All 9 scope predictions
  - [x] `GET /api/v1/properties/{id}/comparables` - Comparable transactions

- [x] **D2.3**: Search & Ranking Endpoints (`src/api/routes/search.py`) ✅
  - [x] `POST /api/v1/properties/search` - Complex filter query
  - [x] `GET /api/v1/rankings/{method}` - Pre-computed rankings (5 methods)
  - [x] `GET /api/v1/rankings/scope/{scope}` - Individual scope rankings
  - [x] `GET /api/v1/districts` - District statistics
  - [x] `GET /api/v1/statistics` - Market summary statistics

- [x] **D2.4**: Status & Health Endpoints (`src/api/routes/status.py`) ✅
  - [x] `GET /api/v1/status` - Data freshness, scrape status
  - [x] `GET /api/v1/health` - System health check
  - [x] `GET /api/v1/model-info` - ML model version, training date
  - [x] `GET /api/v1/system` - System information
  - [x] `GET /api/v1/scraping` - Scraping session history

#### Acceptance Criteria
- [x] All endpoints return correct data structure matching frontend types ✅
- [ ] Response time < 200ms for cached predictions (p95) (⏳ Requires load testing)
- [ ] Filter queries execute in < 500ms (⏳ Requires load testing)
- [ ] API handles 100 concurrent requests without degradation (⏳ Requires load testing)
- [x] OpenAPI documentation auto-generated (`/docs`, `/redoc`) ✅

#### Critical Files (Implemented)
- `src/api/__init__.py` - Module initialization
- `src/api/main.py` - FastAPI application setup (~115 lines)
- `src/api/schemas.py` - Pydantic models for API (~580 lines)
- `src/api/dependencies.py` - Dependency injection (~285 lines)
- `src/api/middleware.py` - Middleware configuration (~200 lines)
- `src/api/routes/__init__.py` - Route module initialization
- `src/api/routes/properties.py` - Property endpoints (~550 lines)
- `src/api/routes/search.py` - Search & ranking endpoints (~350 lines)
- `src/api/routes/status.py` - Status & health endpoints (~290 lines)
- `src/api/services/property_service.py` - Property query service (~250 lines)
- `src/api/services/prediction_service.py` - Prediction service (~300 lines)

#### API Architecture
```
src/api/
├── __init__.py              # Module exports
├── main.py                  # FastAPI app factory, lifespan management
├── schemas.py               # Pydantic request/response models
├── dependencies.py          # DI for DB, ML pipeline, rate limiting
├── middleware.py            # CORS, logging, error handling, rate limit
├── routes/
│   ├── __init__.py
│   ├── properties.py        # Property CRUD endpoints
│   ├── search.py            # Search, ranking, statistics
│   └── status.py            # Health, status, model info
└── services/
    ├── __init__.py
    ├── property_service.py  # Property query business logic
    └── prediction_service.py # ML prediction orchestration
```

#### Running the API
```bash
# Development mode with auto-reload
uvicorn src.api.main:app --reload --port 8000

# Production mode
uvicorn src.api.main:app --host 0.0.0.0 --port 8000 --workers 4

# API documentation available at:
# - Swagger UI: http://localhost:8000/docs
# - ReDoc: http://localhost:8000/redoc
# - OpenAPI JSON: http://localhost:8000/openapi.json
```

---

### Phase 3: Frontend-Backend Integration ✅ COMPLETED
**Duration**: 2-3 weeks | **Effort**: Large | **Priority**: MVP Core
**Completion Date**: 2026-02-10

#### TO-DO Checklist
- [x] **D3.1**: API Client Layer (`frontend/src/api/client.ts`) ✅
  - [x] Axios wrapper with error handling (ApiError class)
  - [x] React Query integration for caching (@tanstack/react-query)
  - [x] Type-safe API calls using generated types
  - [x] Request/response interceptors with request ID tracking

- [x] **D3.2**: Replace Mock Data ✅
  - [x] Update propertyStore to fetch from API (useSearchProperties hook)
  - [x] Implement loading states (skeleton UI in PropertyCardSkeleton)
  - [x] Implement error states (ErrorDisplay component)
  - [x] Add refresh/polling for new listings (refetchProperties)

- [x] **D3.3**: Real Prediction Display ✅
  - [x] Connect PredictionPanel to real API data (usePropertyPredictions hook)
  - [x] Display all 9 scope predictions with confidence intervals
  - [x] Show comparable transactions from backend
  - [x] Display Bayesian fusion weights

- [x] **D3.4**: Status Dashboard (`frontend/src/components/status/StatusDashboard.tsx`) ✅
  - [x] Data freshness indicators (useDataFreshness hook)
  - [x] Last scrape timestamps (platform status display)
  - [x] Model version display (useModelInfo hook)
  - [x] Platform status indicators (StatusIndicator component)

#### Critical Files (Implemented)
- `frontend/src/api/client.ts` - Axios wrapper with error handling (~180 lines)
- `frontend/src/api/endpoints.ts` - API endpoint functions (~400 lines)
- `frontend/src/api/hooks.ts` - React Query hooks (~410 lines)
- `frontend/src/api/index.ts` - Module exports
- `frontend/src/components/status/StatusDashboard.tsx` - Status dashboard (~380 lines)
- `frontend/.env` - Environment configuration (API URL, timeout)
- `frontend/src/App.tsx` - Updated with API integration, dual-mode support

#### Acceptance Criteria
- [x] Frontend displays real property data from API ✅
- [x] Filters trigger API calls and update results ✅
- [x] Prediction details show real ML predictions ✅
- [x] Loading states and error handling functional ✅
- [x] No TypeScript errors (`npm run build` passes) ✅

---

### Phase 4: Map Visualization ✅ SUBSTANTIALLY COMPLETE
**Duration**: 2-3 weeks | **Effort**: Large | **Priority**: MVP Core
**Completion Date**: 2026-02-10

Core map visualization is **fully implemented**. All components operational.

#### TO-DO Checklist
- [x] **D4.1**: Map Framework Setup (`frontend/src/components/map/MapView.tsx`) ✅
  - [x] React-Leaflet integration with MapContainer
  - [x] CartoDB light tiles (with NLSC/OSM fallback ready)
  - [x] OpenStreetMap attribution
  - [x] Viewport bounds restricted to Taoyuan area

- [x] **D4.2**: Property Markers (`frontend/src/components/map/PropertyMarker.tsx`) ✅
  - [x] Marker size by rank (#1-5: XL 32px, #6-20: L 28px, #21-50: M 24px, etc.)
  - [x] Color coding by diff_pct (green=below market, amber=at market, red=above)
  - [x] Pulse animation for top 5 opportunities (CSS animation)
  - [x] Click to select property and view details
  - [x] Hover tooltip with property summary (price, diff, area)

- [x] **D4.3**: Clustering ✅
  - [x] MarkerCluster implementation (leaflet.markercluster)
  - [x] Expand on zoom (spiderfyOnMaxZoom)
  - [x] Cluster summary on hover (property count, avg diff, price range)
  - [x] Custom cluster icons with color-coded avg diff

- [x] **D4.4**: District Choropleth ✅
  - [x] GeoJSON for Taoyuan 13 districts (simplified boundaries)
  - [x] Color by average diff_pct (gradient scale)
  - [x] Toggle overlay on/off via layer controls
  - [x] Hover effects with district statistics

- [x] **D4.5**: Map-List Synchronization ✅
  - [x] Selected property highlighted on map (glow effect + zoom)
  - [x] Filter changes update map markers (via property store)
  - [x] Fly to selected property animation
  - [x] Mobile-friendly map controls
  - [x] Layer controls panel (markers, clusters, districts)
  - [x] Map legend with color/size guide

#### Critical Files (Implemented)
- `frontend/src/components/map/MapView.tsx` - Main map container (~230 lines)
- `frontend/src/components/map/PropertyMarker.tsx` - Custom markers with icons (~200 lines)
- `frontend/src/components/map/MarkerCluster.tsx` - Clustering wrapper (~220 lines)
- `frontend/src/components/map/DistrictLayer.tsx` - Choropleth GeoJSON layer (~170 lines)
- `frontend/src/components/map/MapControls.tsx` - Layer toggle controls (~150 lines)
- `frontend/src/components/map/MapLegend.tsx` - Legend panel (~120 lines)
- `frontend/src/components/map/index.ts` - Module exports
- `frontend/src/stores/mapStore.ts` - Map state management (~80 lines)

#### Acceptance Criteria
- [x] Map renders markers smoothly ✅
- [x] Clustering works at low zoom levels ✅
- [x] District boundaries display correctly ✅
- [x] Map syncs with filter/sort state ✅
- [x] Top 5 opportunities have pulse animation ✅

#### Minor Gaps (Non-blocking)
- MRT station buffer circles: Requires MRT coordinate data
- Full Taoyuan district GeoJSON: Using simplified boundaries (production needs accurate boundaries)
- Heatmap layer: Placeholder in config, implementation pending

---

### Phase 5: CRM Pipeline
**Duration**: 2-3 weeks | **Effort**: Large | **Priority**: Tier 1

#### TO-DO Checklist
- [ ] **D5.1**: Pipeline Data Models
  - [ ] FavoriteProperty table with stages
  - [ ] ContactHistory table
  - [ ] Notes and ratings storage

- [ ] **D5.2**: Pipeline API Endpoints
  - [ ] `GET /api/v1/pipeline` - All pipeline items
  - [ ] `POST /api/v1/pipeline` - Add property to pipeline
  - [ ] `PUT /api/v1/pipeline/{id}/stage` - Move between stages
  - [ ] `POST /api/v1/pipeline/{id}/contact` - Log contact history

- [ ] **D5.3**: Kanban UI Component
  - [ ] 5 columns: 追蹤中, 已聯繫, 議價中, 已購買, 已捨棄
  - [ ] Drag-and-drop between stages (React DnD)
  - [ ] Property cards in each column
  - [ ] Visual indicators (color, opacity for abandoned)

- [ ] **D5.4**: Property Notes & Rating
  - [ ] 5-star rating system
  - [ ] Rich text notes
  - [ ] Follow-up date picker
  - [ ] Contact log with timestamps

#### Acceptance Criteria
- [ ] Properties can be added to pipeline
- [ ] Drag-and-drop stage changes persist
- [ ] Contact history logs correctly
- [ ] Notes and ratings save/load properly

---

### Phase 6: Reasoning Display
**Duration**: 1-2 weeks | **Effort**: Medium | **Priority**: Tier 1

#### TO-DO Checklist
- [ ] **D6.1**: Reasoning API
  - [ ] `GET /api/v1/properties/{id}/reasoning`
  - [ ] Step 1: Feature extraction summary
  - [ ] Step 2: ML ensemble breakdown (XGB, LGB, CatBoost, Ridge)
  - [ ] Step 3: Multi-scope estimation details
  - [ ] Step 4: Bayesian fusion weights
  - [ ] Step 5: Final output with confidence

- [ ] **D6.2**: Reasoning UI Component (`frontend/src/components/property/ReasoningPanel.tsx`)
  - [ ] Collapsible steps with expand/collapse all
  - [ ] Visual weight chart for Bayesian fusion (donut chart)
  - [ ] Comparable transactions list with distance/similarity
  - [ ] Inconsistency explanations when scopes disagree

#### Acceptance Criteria
- [ ] All 5 reasoning steps displayed correctly
- [ ] Bayesian fusion weights shown as donut chart
- [ ] Comparable transactions listed with similarity scores

---

### Phase 7: Pre-Computation Pipeline
**Duration**: 1-2 weeks | **Effort**: Medium | **Priority**: Tier 1

#### TO-DO Checklist
- [ ] **D7.1**: Scheduled Scraping
  - [ ] Cron/APScheduler for hourly scraping
  - [ ] Platform rotation to avoid detection
  - [ ] Error notification system (email/Slack)
  - [ ] Rate limiting respect

- [ ] **D7.2**: Prediction Batch Job
  - [ ] Run after each scrape completion
  - [ ] Update all ML predictions
  - [ ] Compute all 5 combined rankings
  - [ ] Store in SQLite cache

- [ ] **D7.3**: GeoJSON Pre-rendering
  - [ ] Pre-generate map GeoJSON
  - [ ] District aggregations
  - [ ] Marker data cache

- [ ] **D7.4**: Status Monitoring
  - [ ] Data freshness tracking
  - [ ] Alert on stale data (>2 hours)
  - [ ] Dashboard display

#### Acceptance Criteria
- [ ] Scraping runs automatically every 1-2 hours
- [ ] Predictions update within 10 minutes of scrape completion
- [ ] Frontend always displays pre-computed data (instant load)

---

### Phase 8: Alerts & Notifications
**Duration**: 2-3 weeks | **Effort**: Large | **Priority**: Tier 2

#### TO-DO Checklist
- [ ] **D8.1**: Alert Criteria Engine
  - [ ] Price drop detection on saved properties
  - [ ] New listings matching saved filters
  - [ ] Market trend change detection
  - [ ] Quality grade improvement alerts

- [ ] **D8.2**: Notification Storage
  - [ ] Alert queue in database
  - [ ] Read/unread status
  - [ ] Alert history with timestamps
  - [ ] Alert preferences per user

- [ ] **D8.3**: Web Push Integration
  - [ ] Service Worker setup
  - [ ] Push notification API
  - [ ] Browser permission handling
  - [ ] Notification click handling

- [ ] **D8.4**: Alert Center UI
  - [ ] Notification bell with unread count
  - [ ] Alert list/dropdown
  - [ ] Settings for alert types
  - [ ] One-click navigation to property

#### Acceptance Criteria
- [ ] Price drop alerts trigger within 5 minutes
- [ ] New listing alerts for matching criteria
- [ ] Users can configure alert preferences
- [ ] Push notifications work on desktop browsers

---

### Phase 9: Export & Field Operations
**Duration**: 2-3 weeks | **Effort**: Large | **Priority**: Tier 2/2.5

#### TO-DO Checklist
- [ ] **D9.1**: Excel/CSV Export
  - [ ] Export filtered property list
  - [ ] Include all 9 scope predictions
  - [ ] Include reasoning summary
  - [ ] Batch export favorites

- [ ] **D9.2**: PDF Property Report
  - [ ] Professional layout
  - [ ] All prediction details
  - [ ] Comparable transactions
  - [ ] Charts and visualizations

- [ ] **D9.3**: Progressive Web App (PWA)
  - [ ] Service Worker for offline
  - [ ] Cache favorites and recent views
  - [ ] Cache map tiles for Taoyuan
  - [ ] Offline property viewing

- [ ] **D9.4**: One-Tap Navigation
  - [ ] URL scheme to Google Maps
  - [ ] Address copy to clipboard
  - [ ] Share property link

#### Acceptance Criteria
- [ ] Excel export includes all 9 scope predictions
- [ ] PDF reports generate correctly with charts
- [ ] PWA works offline for cached properties
- [ ] Navigation opens Google Maps with property location

---

### Phase 10: Advanced Features
**Duration**: 3-4 weeks | **Effort**: XL | **Priority**: Tier 2+

#### TO-DO Checklist
- [ ] **D10.1**: Negotiation Advisor
  - [ ] Suggested bid range (low/recommended/high)
  - [ ] Urgency-adjusted tactics
  - [ ] Price drop history integration
  - [ ] 斡旋金 vs 要約書 recommendation

- [ ] **D10.2**: Price History Tracking
  - [ ] Historical price chart per property
  - [ ] Days since last change
  - [ ] Total drop percentage
  - [ ] Sparkline in property cards

- [ ] **D10.3**: Comparable Transaction Display
  - [ ] List top 10 influencing transactions
  - [ ] Distance and similarity scores
  - [ ] Map overlay with comparable markers
  - [ ] Transaction details popup

- [ ] **D10.4**: Mobile Responsive Optimization
  - [ ] Touch-friendly interactions (44x44px targets)
  - [ ] Optimized map controls for touch
  - [ ] Swipe gestures for actions
  - [ ] Bottom sheet for filters (mobile)

#### Acceptance Criteria
- [ ] Negotiation advisor provides actionable recommendations
- [ ] Price history displays correctly with trend lines
- [ ] Comparables show on map overlay
- [ ] Mobile UI is fully functional at 320px-768px

---

## 3. Comprehensive Testing Strategy

### 3.1 Testing Pyramid

```
                    ┌──────────────┐
                    │   E2E Tests  │  (Playwright)
                   ┌┴──────────────┴┐
                   │ Integration    │  (API + Database)
                  ┌┴────────────────┴┐
                  │  Component Tests │  (React Testing Library)
                 ┌┴──────────────────┴┐
                 │    Unit Tests      │  (pytest + vitest)
                └────────────────────┘
```

### 3.2 Existing Tests (13 files)

| Test File | Coverage | Status |
|-----------|----------|--------|
| `test_591_scraper.py` | 591 platform scraping | ✅ Exists |
| `test_rakuya_scraper.py` | Rakuya platform | ✅ Exists |
| `test_leju_scraper.py` | LeJu platform | ✅ Exists |
| `test_houseprice_scraper.py` | HousePrice platform | ✅ Exists |
| `test_housefun_scraper.py` | HouseFun platform | ✅ Exists |
| `test_deduplication.py` | Cross-platform deduplication | ✅ Exists |
| `test_features.py` | Feature engineering | ✅ Exists |
| `test_data_validation.py` | Data validation | ✅ Exists |
| `test_data_pipeline.py` | Pipeline orchestration | ✅ Exists |
| `test_phase0_validation.py` | Phase 0 Foundation validation (45 tests) | ✅ Complete |
| `test_phase1_ml_validation.py` | Phase 1 ML Integration validation (51 tests) | ✅ NEW |
| `tests/unit/test_lvr.py` | LVR data pipeline | ✅ Exists |

### 3.3 Required New Tests TO-DO

#### Unit Tests (Python - pytest) - Priority HIGH

- [ ] Create `tests/unit/test_inference_unit.py`
  - [ ] `test_jaro_winkler_similarity()` - String similarity scoring
  - [ ] `test_community_name_matching()` - Fuzzy community matching
  - [ ] `test_address_resolution()` - Address parsing and normalization
  - [ ] `test_building_age_inference()` - Age calculation from construction year
  - [ ] `test_audit_trail_logging()` - Transparency logging

- [ ] Create `tests/unit/test_rate_limiter_unit.py`
  - [ ] `test_rate_limit_config_defaults()`
  - [ ] `test_rate_limit_jitter_range()`
  - [ ] `test_circuit_breaker_open_threshold()`
  - [ ] `test_circuit_breaker_half_open()`
  - [ ] `test_circuit_breaker_recovery()`

- [ ] Create `tests/unit/test_database_models_unit.py`
  - [ ] `test_source_listing_validation()`
  - [ ] `test_canonical_property_creation()`
  - [ ] `test_field_confidence_tracking()`
  - [ ] `test_inference_audit_trail_storage()`
  - [ ] `test_unique_constraint_enforcement()`

- [ ] Create `tests/unit/test_ml_features_unit.py`
  - [ ] `test_age_category_boundaries()`
  - [ ] `test_floor_ratio_calculation()`
  - [ ] `test_is_new_building_flag()`
  - [ ] `test_is_shin_gu_wu_flag()` (10-20 year buildings)
  - [ ] `test_is_post_2003_seismic_code()`

#### Unit Tests (TypeScript - vitest)

- [ ] Create `frontend/tests/stores/propertyStore.test.ts`
  - [ ] `test_setProperties_updates_state()`
  - [ ] `test_toggleFavorite_adds_removes()`
  - [ ] `test_setFilters_updates_correctly()`
  - [ ] `test_resetFilters_to_defaults()`
  - [ ] `test_setRankingConfig_modes()`

- [ ] Create `frontend/tests/lib/utils.test.ts`
  - [ ] `test_formatPercentage()`
  - [ ] `test_formatCurrency()`
  - [ ] `test_cn_classname_merging()`
  - [ ] `test_urgency_tier_calculation()`

- [ ] Create `frontend/tests/components/PropertyCard.test.tsx`
  - [ ] `test_renders_property_data()`
  - [ ] `test_favorite_toggle()`
  - [ ] `test_price_diff_display()`
  - [ ] `test_quality_badge_display()`

- [ ] Create `frontend/tests/components/FilterPanel.test.tsx`
  - [ ] `test_district_filter_selection()`
  - [ ] `test_price_range_slider()`
  - [ ] `test_filter_reset()`

#### ML Model Tests

- [ ] Create `tests/ml/test_model_accuracy.py`
  - [ ] `test_ensemble_mape_threshold()` - MAPE < 15%
  - [ ] `test_xgboost_component_accuracy()`
  - [ ] `test_lightgbm_component_accuracy()`
  - [ ] `test_catboost_component_accuracy()`
  - [ ] `test_stacking_improvement_over_base()`

- [ ] Create `tests/ml/test_prediction_regression.py`
  - [ ] `test_golden_dataset_predictions()` - Known properties with known prices
  - [ ] `test_prediction_stability_over_retraining()`
  - [ ] `test_prediction_consistency_across_scopes()`
  - [ ] `test_no_negative_predictions()`

- [ ] Create `tests/ml/test_cross_validation.py`
  - [ ] `test_5fold_cv_stability()`
  - [ ] `test_temporal_cv_no_leakage()` - Train on past, test on future
  - [ ] `test_geographic_cv_by_district()`

- [ ] Create `tests/ml/test_ranking_ab.py`
  - [ ] `test_ranking_method_consistency()`
  - [ ] `test_scope_weight_variations()`
  - [ ] `test_bayesian_fusion_vs_simple_average()`

#### Data Quality Tests

- [ ] Create `tests/quality/test_field_availability.py`
  - [ ] `test_mandatory_field_presence()` - price, area, address
  - [ ] `test_field_availability_by_platform()`
  - [ ] `test_ml_readiness_threshold()` - 51 features available

- [ ] Create `tests/quality/test_price_outliers.py`
  - [ ] `test_iqr_outlier_detection()`
  - [ ] `test_price_per_ping_outliers()`
  - [ ] `test_outlier_flagging_not_removal()`

- [ ] Create `tests/quality/test_deduplication_accuracy.py`
  - [ ] `test_strong_match_precision()` - > 98%
  - [ ] `test_medium_match_precision()` - > 92%
  - [ ] `test_weak_match_precision()` - > 85%
  - [ ] `test_false_positive_rate()` - < 5%

- [ ] Create `tests/quality/test_cross_platform.py`
  - [ ] `test_price_variance_thresholds()`
  - [ ] `test_consistent_price_detection()` - < 3% variance
  - [ ] `test_conflict_detection()` - > 15% variance

#### E2E Tests (Playwright)

- [ ] Create `frontend/tests/e2e/property-discovery.spec.ts`
  - [ ] `test_search_and_filter_properties()`
  - [ ] `test_apply_multiple_filters()`
  - [ ] `test_sort_by_ranking()`

- [ ] Create `frontend/tests/e2e/property-analysis.spec.ts`
  - [ ] `test_view_prediction_details()`
  - [ ] `test_scope_breakdown_display()`
  - [ ] `test_comparable_transactions_list()`

- [ ] Create `frontend/tests/e2e/favorites.spec.ts`
  - [ ] `test_add_remove_favorites()`
  - [ ] `test_favorites_persist()`

- [ ] Create `frontend/tests/e2e/view-modes.spec.ts`
  - [ ] `test_switch_between_grid_list_map()`
  - [ ] `test_map_marker_interaction()`

### 3.4 Coverage Targets

| Category | Target | Tool |
|----------|--------|------|
| Python Overall | ≥ 80% | pytest-cov |
| Python ML Core | ≥ 85% | pytest-cov |
| Python Deduplication | ≥ 90% | pytest-cov |
| TypeScript Overall | ≥ 70% | vitest coverage |
| TypeScript Stores | ≥ 80% | vitest coverage |

---

## 4. Quality Assurance Framework

### 4.1 Definition of Done by Component Type

#### API Endpoints
- [ ] All acceptance criteria from spec met
- [ ] Input validation with Pydantic models
- [ ] Proper HTTP status codes (400, 401, 404, 500)
- [ ] Rate limiting implemented
- [ ] OpenAPI documentation generated
- [ ] p95 latency < 200ms

#### ML Models
- [ ] LvrFilter applied before processing
- [ ] No time leakage (prediction_date parameter used)
- [ ] Feature set hash versioned
- [ ] MAE ≤ 10% on holdout set
- [ ] 5-fold OOF predictions for meta-learner
- [ ] Model artifacts versioned with metadata

#### Frontend Components
- [ ] No `any` types (strict TypeScript)
- [ ] All props have TypeScript interfaces
- [ ] WCAG 2.1 AA accessible
- [ ] Works on 320px-1920px viewports
- [ ] Loading/error/empty states implemented
- [ ] Unit tests with > 70% coverage

#### Database Migrations
- [ ] Down migration tested and verified
- [ ] No data loss during migration
- [ ] Required indexes created
- [ ] Migration completes within 5 minutes

### 4.2 Code Quality Standards TO-DO

#### Python Setup
- [ ] Configure `pyproject.toml` with:
  - [ ] ruff for linting
  - [ ] mypy --strict for type checking
  - [ ] bandit for security scanning
  - [ ] black for formatting

#### TypeScript Setup
- [ ] Configure `eslint.config.js` with:
  - [ ] @typescript-eslint/strict-type-checked
  - [ ] react-hooks/recommended
  - [ ] No explicit `any` rule

### 4.3 Code Review Checklist

**Business Logic (Taiwan Property Specific):**
- [ ] PING_TO_SQM = 3.30579 used consistently
- [ ] WAN = 10000 for price calculations
- [ ] Quality grades: A (n_eff≥30), B (n_eff≥15), C (n_eff≥5)
- [ ] Urgency tiers: FRESH(7d), NORMAL(30d), AGING(60d), STALE(90d+)
- [ ] diff_pct = (asking - predicted) / predicted × 100
- [ ] No parking price deduction (Taiwan standard)

**ML-Specific:**
- [ ] LvrFilter applied before any processing
- [ ] No time leakage (prediction_date parameter used)
- [ ] original_construction_year derived correctly
- [ ] Training/test split respects temporal order

---

## 5. Error Prevention & Detection

### 5.1 Type Safety Enforcement

**Python Runtime Validation (Pydantic):**
```python
class PropertyListing(BaseModel):
    id: str = Field(..., min_length=1)
    asking_price: float = Field(..., gt=0, le=100000)  # in WAN
    area_ping: float = Field(..., gt=0, le=1000)
```

**TypeScript Strict Mode:**
```json
{
  "compilerOptions": {
    "strict": true,
    "noImplicitAny": true,
    "strictNullChecks": true
  }
}
```

### 5.2 Alert Thresholds

| Metric | Warning | Critical | Action |
|--------|---------|----------|--------|
| Scrape Success Rate | < 95% | < 85% | Page oncall |
| Prediction MAE | > 10% | > 15% | Alert ML team |
| Data Freshness | > 12 hours | > 24 hours | Page oncall |
| API Latency (p95) | > 500ms | > 2000ms | Page oncall |
| Quality Grade D Rate | > 20% | > 40% | Model retraining |

### 5.3 Graceful Degradation

**Prediction Fallback Chain:**
```
ML_ENSEMBLE → COMMUNITY → RADIUS_300M → DISTRICT_MEDIAN → CITY_MEDIAN
```

Each scope attempts prediction; if n_eff < 5, fall back to next scope.

---

## 6. CI/CD Pipeline Design

### 6.1 GitHub Actions Workflow TO-DO

- [ ] Create `.github/workflows/ci.yml`:

```yaml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  lint-python:
    - ruff check src/
    - mypy src/ --strict
    - bandit -r src/

  lint-frontend:
    - pnpm lint
    - pnpm tsc --noEmit

  test-python:
    - pytest tests/ -v --cov=src --cov-report=xml

  test-frontend:
    - pnpm test -- --coverage

  ml-validation:
    - Verify PING_TO_SQM = 3.30579
    - Verify WAN = 10000
    - Check no datetime.now() in src/ml/
```

### 6.2 Deployment Stages

```
PR Created → Lint + Test → Code Review (2 approvals) → Merge to main
                                                            ↓
DEV (auto-deploy, 10 min) → STAGING (auto + E2E) → PRODUCTION (manual + canary)
```

### 6.3 Branch Protection Rules TO-DO

- [ ] Configure main branch protection:
  - [ ] Required reviews: 2
  - [ ] Required status checks: lint-python, lint-frontend, test-python, test-frontend, ml-validation
  - [ ] Enforce admins: true
  - [ ] Require linear history: true

---

## 7. Metrics & KPIs

### 7.1 Code Quality Metrics

| Metric | Target | Current |
|--------|--------|---------|
| Test Coverage (Python) | ≥ 80% | TBD |
| Test Coverage (Frontend) | ≥ 70% | TBD |
| Type Coverage | 100% for public APIs | TBD |
| Cyclomatic Complexity | < 10 per function | TBD |
| Code Duplication | < 3% | TBD |

### 7.2 Performance Benchmarks

| Component | Metric | Target |
|-----------|--------|--------|
| API - Prediction | p95 latency | < 200ms |
| API - Search | p95 latency | < 500ms |
| Frontend - LCP | Largest Contentful Paint | < 2.5s |
| Frontend - CLS | Cumulative Layout Shift | < 0.1 |
| Database - Query | p95 for common queries | < 50ms |

### 7.3 ML Model KPIs

| Metric | Target |
|--------|--------|
| Prediction Accuracy | 80% within 10% of actual sale price |
| Quality Grade A Rate | > 30% of predictions |
| Consistency Rate | > 70% (scope predictions agree) |
| Data Freshness | < 6 hours from listing to prediction |

---

## 8. Critical Files Reference

| File | Purpose |
|------|---------|
| `PROJECT_KNOWLEDGE_BASE.md` | Authoritative algorithms, ML specs, constants |
| `USER_REQUIREMENTS_ANALYSIS.md` | User needs, priority tiers, requirements |
| `docs/UI_UX_DESIGN_PLAN.md` | UI/UX specifications, component designs |
| `src/database/models.py` | SQLAlchemy ORM models |
| `src/database/schema.sql` | Database schema |
| `src/deduplication.py` | Deduplication engine |
| `src/features.py` | Feature engineering pipeline |
| `frontend/src/types/property.ts` | TypeScript interfaces |
| `frontend/src/stores/propertyStore.ts` | Zustand state management |
| `CLAUDE.md` | Claude Code configuration |

---

## 9. Verification Plan

### 9.1 How to Verify Each Phase

**Phase 0 (Foundation):**
```bash
# Run all scraper tests
pytest tests/test_*_scraper.py -v

# Verify database integrity
python -c "from src.database.models import CanonicalProperty; print(CanonicalProperty.query.count())"
```

**Phase 1 (ML Integration):**
```bash
# Run ML accuracy tests
pytest tests/ml/test_model_accuracy.py -v

# Verify prediction pipeline
python -c "from src.ml.pipeline import predict_all; results = predict_all(); print(f'MAPE: {results.mape:.2%}')"
```

**Phase 2 (API Layer):**
```bash
# Start API server
uvicorn src.api.main:app --reload

# Run API integration tests
pytest tests/integration/test_api_endpoints.py -v

# Manual verification
curl http://localhost:8000/api/v1/health
curl http://localhost:8000/api/v1/properties?limit=10
```

**Phase 3-4 (Frontend Integration & Map):**
```bash
# Start frontend
cd frontend && pnpm dev

# Run E2E tests
cd frontend && npx playwright test

# Manual verification
# Open http://localhost:5173
# Verify property cards display real data
# Verify map renders with markers
```

### 9.2 Full System Test

```bash
# 1. Start backend
uvicorn src.api.main:app --port 8000

# 2. Start frontend
cd frontend && pnpm dev

# 3. Run full test suite
pytest tests/ -v --cov=src

# 4. Run E2E tests
cd frontend && npx playwright test

# 5. Verify production readiness
# - Check all tests pass
# - Verify coverage > 80%
# - Confirm no critical security issues
```

---

## 10. Timeline Summary

| Phase | Duration | Cumulative | Status |
|-------|----------|------------|--------|
| Phase 0: Foundation | 1-2 weeks | 1-2 weeks | ✅ Completed (2026-02-10) |
| Phase 1: ML Integration | 4-6 weeks | 5-8 weeks | ✅ Core Complete (2026-02-10) |
| Phase 2: API Layer | 2-3 weeks | 7-11 weeks | ✅ Complete (2026-02-10) |
| Phase 3: Frontend Integration | 2-3 weeks | 9-14 weeks | ✅ Completed (2026-02-10) |
| Phase 4: Map Visualization | 2-3 weeks | 11-17 weeks | ✅ Complete (2026-02-10) |
| **MVP Release** | - | **~4 months** | 🔵 Ready for Testing |
| Phase 5: CRM Pipeline | 2-3 weeks | 13-20 weeks | ⬜ Not Started |
| Phase 6: Reasoning Display | 1-2 weeks | 14-22 weeks | ⬜ Not Started |
| Phase 7: Pre-Computation | 1-2 weeks | 15-24 weeks | ⬜ Not Started |
| Phase 8: Alerts | 2-3 weeks | 17-27 weeks | ⬜ Not Started |
| Phase 9: Export & PWA | 2-3 weeks | 19-30 weeks | ⬜ Not Started |
| Phase 10: Advanced | 3-4 weeks | 22-34 weeks | ⬜ Not Started |
| **Full Release** | - | **~8 months** | - |

---

## Quick Reference: Key Constants

```python
# Critical constants - must be consistent across all code
PING_TO_SQM = 3.30579
WAN = 10000

# Quality grades based on effective sample size (n_eff)
QUALITY_A = 30  # n_eff >= 30
QUALITY_B = 15  # n_eff >= 15
QUALITY_C = 5   # n_eff >= 5
QUALITY_D = 0   # n_eff < 5

# Urgency tiers based on listing age (days)
URGENCY_FRESH = 7
URGENCY_NORMAL = 30
URGENCY_AGING = 60
URGENCY_STALE = 90

# Price differential formula
diff_pct = (asking_price - predicted_price) / predicted_price * 100
# Negative = below market (good deal)
# Positive = above market (poor deal)
```

---

**Document Status**: Active Development Plan

**Legend:**
- ⬜ Not Started
- 🔄 In Progress
- ✅ Completed
- ❌ Blocked

---

*Last Updated: 2026-02-10 (Phase 4 Map Visualization marked complete - MVP Ready for Testing)*
