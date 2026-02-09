# CLAUDE.md

## Overview
**Taiwan Property Ranking System** - ML-based real estate investment analysis identifying undervalued properties by comparing asking prices vs predicted market values.

| Attribute | Value |
|-----------|-------|
| Version | v0.2.0 (Multi-Source) |
| Predecessor | `Predict House Price DEPRECATED` |
| Region | Taoyuan City, Taiwan |

---

## Critical Constants (MUST USE)

```python
PING_TO_SQM = 3.30579              # 1坪 = 3.30579 m²
WAN = 10000                         # 1萬 = 10,000 TWD
price_per_ping = (total_price / WAN) / (building_area / PING_TO_SQM)  # NO parking deduction

# Urgency (days on market)
URGENCY = {"FRESH": 7, "NORMAL": 30, "AGING": 60, "STALE": 90}

# Quality grades (kernel regression)
QUALITY = {
    "A": {"n_eff": 30, "span_days": 180},  # Highly reliable
    "B": {"n_eff": 15, "span_days": 90},   # Reliable
    "C": {"n_eff": 5, "span_days": 30},    # Reference only
}

# ROC→Western: roc_year + 1911 (valid: 80-120 → 1991-2031)
```

---

## Platforms

| Platform | URL | Priority | Score | Status |
|----------|-----|----------|-------|--------|
| 591房屋 | 591.com.tw | PRIMARY | 0.90 | Active |
| 樂屋網 | rakuya.com.tw | HIGH | 0.85 | Active |
| 樂居 | leju.com.tw | HIGH | 0.80 | Blocked |
| 5168比價王 | houseprice.tw | MEDIUM | 0.75 | Active |
| 好房網 | housefun.com.tw | MEDIUM | 0.70 | Active |

> "591 Houses" references ALL platforms (multi-source architecture).
> Single-company platforms (信義/永慶房屋) excluded.

---

## Data Sources

| Source | Location |
|--------|----------|
| Government Real Price | `data/raw/government_real_estate/` (41 quarters, 2016-2026) |
| Multi-Platform Listings | `data/listings_multi.db` |
| Canonical Properties | `data/canonical_properties.db` (deduplicated) |
| Sinyi Index | `data/external/sinyi_index.csv` |
| Geocode Cache | `data/geocode_cache.db` |
| Legacy 591 | `data/listings_591.db` (deprecated) |

---

## Architecture

```
Multi-Source Scrapers (IPropertyScraper) → Deduplication Engine → LvrFilter → ML Layer → Investment Analysis → Ranking
```

**Deduplication Engine**: PropertyFingerprint (3-tier), CommunityNameMatcher, AddressResolver, CrossPlatformPriceReconciler (Bayesian), InferenceAuditTrail

**ML Layer**: Stacking Ensemble (XGB+LGBM+CatBoost) + Multi-Scope Kernel Estimator + Bayesian Calibration

---

## ML Specifications

### Stacking Ensemble
- Base: XGBoost, LightGBM, CatBoost
- Meta: Ridge Regression (α=1.0), 5-fold OOF

### Multi-Scope Estimator (6 scopes)
| Scope | Weight |
|-------|--------|
| ML_ENSEMBLE | 0.25 |
| COMMUNITY | 0.20 |
| RADIUS_100M | 0.15 |
| RADIUS_300M | 0.15 |
| RADIUS_500M | 0.10 |
| ROAD_SECTION | 0.15 |

### Kernel Bandwidths
Area: 10坪 | Age: 10yr | Floor: 3 | Recency: 365d half-life | Bootstrap: n_eff≥15

---

## Data Processing

### LvrFilter (APPLY FIRST)
Remove: 親友/親屬/配偶/二親等, 員工/職工, 法拍/急售, 政府/公有 (expect 0.5-3% removal)

### Fingerprint Matching
| Tier | Confidence | Action | Hash Components |
|------|------------|--------|-----------------|
| 1 | 95%+ | Auto-merge | addr\|area±0.5\|floor\|total_floors\|rooms |
| 2 | 85-94% | Verify | addr\|area±2.0\|floor±1 |
| 3 | 70-84% | Review | district\|area±5.0\|type |

### Price Reconciliation
```python
VARIANCE = {"consistent": 0.03, "minor": 0.08, "significant": 0.15, "conflict": inf}
reconciled = Σ(price_i × precision_i) / Σ(precision_i)  # Bayesian fusion
```

---

## Investment

### Taiwan Property Tax 2.0
| Hold | Rate |
|------|------|
| <1y | 45% |
| <2y | 35% |
| <5y | 20% |
| <10y | 15% |
| 10y+ | 0% |

### Rental Yield
≥5%: Excellent | ≥3%: Good | ≥2%: Acceptable | <2%: Not recommended

---

## Ranking

```python
diff_pct = (asking - predicted) / predicted * 100  # Negative = good deal
composite = Σ(weight_i × pct_i) / Σ(weight_i)
inconsistent = std(all_scope_pcts) > 15%
```

---

## Scraper Config

```python
# 591 Reference
BASE_URL = "https://sale.591.com.tw"
BFF_SEARCH = "https://bff-house.591.com.tw/v1/web/sale/list"
BFF_DETAIL = "https://bff.591.com.tw/v1/house/sale/detail"
DELAY = {"search": 3.0, "detail": 5.0, "jitter": 0.2}
```

---

## Directory Structure

```
├── data/{raw/,processed/,external/,*.db}
├── docs/{UI_UX_DESIGN_PLAN.md,design-tokens/}
├── src/{scrapers/,dedup/,...}
├── .claude/skills/property-ranking-knowledge/agents/
├── PROJECT_KNOWLEDGE_BASE.md  # Authoritative algorithms
├── CODE_TEMPLATES.md          # Implementation templates
├── FROZEN_FEATURES.md         # Deferred features
└── CLAUDE.md
```

---

## Knowledge Base

| Document | Purpose |
|----------|---------|
| PROJECT_KNOWLEDGE_BASE.md | Authoritative algorithms & specs |
| CODE_TEMPLATES.md | Implementation templates |
| FROZEN_FEATURES.md | Deferred features |

**Reference Encyclopedia**: `.claude/skills/property-ranking-knowledge/agents/` (ML, SWE, Data, Taiwan domain)
**Commands**: `/lookup-knowledge`, `/list-agents`, `/deep-dive`

---

## Dependencies

**System**: `.deps/` tracks file dependencies.

| Command | Purpose |
|---------|---------|
| `/deps-check` | Full validation |
| `/deps-status` | Quick status |
| `/deps-update` | Add files |
| `/deps-visualize` | Regenerate graph |

**Synced Parameters**: PING_TO_SQM, WAN, QUALITY grades, URGENCY tiers across PKB & CLAUDE.md

---

## QA Framework

### Code Review
Standard: 1 peer | Normal: 1+TL | Significant: 2+TL+ADR | ML: ML peer+TL

### Checklist
- [ ] PING_TO_SQM=3.30579, WAN=10000 consistent
- [ ] Quality grades: A≥30, B≥15, C≥5, D<5
- [ ] diff_pct: (asking-predicted)/predicted×100
- [ ] No parking deduction, no datetime.now() in ML

### Coverage
Python: ≥80% (ML:85%, Dedup:90%) | TS: ≥70% (Stores:80%) | E2E: 100% critical

### Performance
| Endpoint | p95 | Alert |
|----------|-----|-------|
| /properties/{id}/predictions | <200ms | >500ms |
| /properties/search | <500ms | >1s |
| Batch 5000 | <5min | >10min |

---

## Enforcement Agent System

**CRITICAL**: The enforcement agent system uses a **two-tier collaborative architecture**. All agents work together, not in conflict.

### Agent Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    CORE AGENTS (Always Run - ALL Code)                  │
│  These 5 agents run for EVERY code change, regardless of scope          │
├─────────────────────────────────────────────────────────────────────────┤
│  1. development-workflow-orchestrator  → Session Start                  │
│  2. coding-standards-enforcer          → Before Code Write              │
│  3. security-enforcement-agent         → Before Code Write + Commit     │
│  4. testing-requirements-enforcer      → After Code Write               │
│  5. qa-gate-enforcer                   → Before Commit                  │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                                    ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                 CONDITIONAL AGENTS (Run Based on Scope)                 │
│  These 4 agents run ADDITIONALLY when you modify their scope            │
├─────────────────────────────────────────────────────────────────────────┤
│  6. ml-pipeline-enforcement-agent      → src/ml/** changes              │
│  7. data-quality-enforcement-agent     → src/data_collection/** changes │
│  8. api-contract-enforcement-agent     → src/api/** changes             │
│  9. performance-enforcement-agent      → Performance-sensitive code     │
└─────────────────────────────────────────────────────────────────────────┘
```

### Tier 1: Core Agents (Mandatory for ALL Code)

| Agent | Priority | Trigger | Purpose |
|-------|----------|---------|---------|
| `development-workflow-orchestrator` | HIGHEST | session_start | Master coordinator for all development |
| `coding-standards-enforcer` | CRITICAL | before_code_write | Type hints, docstrings, complexity |
| `security-enforcement-agent` | CRITICAL | before_code_write, before_commit | OWASP Top 10, secrets, auth |
| `testing-requirements-enforcer` | CRITICAL | after_code_write | Coverage, test pyramid, flaky tests |
| `qa-gate-enforcer` | CRITICAL | before_commit | Definition of Done, final validation |

### Tier 2: Conditional Agents (Scope-Based)

| Agent | Priority | Scope | When to Run |
|-------|----------|-------|-------------|
| `ml-pipeline-enforcement-agent` | HIGH | `src/ml/**` | Modifying ML models, features, training |
| `data-quality-enforcement-agent` | HIGH | `src/data_collection/**`, `src/preprocessing/**` | Modifying scrapers, data processing |
| `api-contract-enforcement-agent` | HIGH | `src/api/**` | Modifying API endpoints, schemas |
| `performance-enforcement-agent` | HIGH | All `src/**` | Adding latency-sensitive code |

### How They Work Together (Example Flow)

```
Developer modifies: src/ml/ensemble.py

Execution Order:
1. [CORE] coding-standards-enforcer     → Check types, docs, complexity
2. [CORE] security-enforcement-agent    → Check for security issues
3. [COND] ml-pipeline-enforcement-agent → Check for datetime.now(), time leakage
4. [CORE] testing-requirements-enforcer → Verify 85% ML coverage
5. [CORE] qa-gate-enforcer              → Final DoD checklist
```

### Enforcement Rules
- **COLLABORATIVE**: Agents complement each other, they don't conflict
- **ADDITIVE**: Conditional agents ADD checks on top of core agents
- **BLOCKING**: All applicable agents must pass before code is accepted
- **NO EXCEPTIONS**: Even "quick fixes" must comply
- **AUDIT TRAIL**: All violations must be documented

### Agent Locations
```
.claude/agents/
├── development-workflow-orchestrator.md  # [CORE] Master orchestrator
├── coding-standards-enforcer.md          # [CORE] Coding standards
├── security-enforcement-agent.md         # [CORE] Security (OWASP)
├── testing-requirements-enforcer.md      # [CORE] Testing requirements
├── qa-gate-enforcer.md                   # [CORE] QA gates
├── ml-pipeline-enforcement-agent.md      # [COND] ML pipeline
├── data-quality-enforcement-agent.md     # [COND] Data quality
├── api-contract-enforcement-agent.md     # [COND] API contracts
└── performance-enforcement-agent.md      # [COND] Performance
```

### Quick Enforcement Commands
```bash
# Full enforcement (all 8 phases)
/full-enforcement

# Scope-specific enforcement
/enforce-standards    # Coding standards only
/enforce-security     # Security scan only
/enforce-ml           # ML pipeline only
/enforce-api          # API contract only
/enforce-tests        # Testing requirements only
/enforce-qa           # QA gates only

# Manual validation commands
pre-commit run --all-files && pytest --cov --cov-fail-under=80
mypy --strict src/ && cd frontend && npx tsc --noEmit
bandit -r src/ -ll && detect-secrets scan
```

### 8-Phase Enforcement Pipeline

| Phase | Agent | Focus |
|-------|-------|-------|
| 1 | security-enforcement-agent | OWASP, secrets, auth |
| 2 | coding-standards-enforcer | Types, docs, complexity |
| 3 | data-quality-enforcement-agent | LvrFilter, dedup (if applicable) |
| 4 | ml-pipeline-enforcement-agent | Time leakage, models (if applicable) |
| 5 | api-contract-enforcement-agent | OpenAPI, schemas (if applicable) |
| 6 | performance-enforcement-agent | Latency, N+1 (if applicable) |
| 7 | testing-requirements-enforcer | Coverage, test pyramid |
| 8 | qa-gate-enforcer | DoD, pre-commit, sign-off |

---

## Session Requirements

### Standards
- All code must conform to QA Framework
- All changes require tests meeting coverage targets
- Pre-commit hooks mandatory
- **Mandatory enforcement agents must be followed**

### Session Start Protocol (MANDATORY)
1. Load `development-workflow-orchestrator` agent
2. Review `CLAUDE.md` for context and constants
3. Check `TO_DO_LIST.md` for pending items
4. Verify enforcement agents are active

### During Development (MANDATORY)
1. Invoke `coding-standards-enforcer` before writing code
2. Apply all coding standards continuously
3. Write tests alongside code (not after)
4. Invoke `testing-requirements-enforcer` after code changes

### Session End Protocol (MANDATORY)
1. Invoke `qa-gate-enforcer` for final validation
2. Run full pre-commit validation
3. Update `TO_DO_LIST.md` (completed/new/in-progress/blockers)
4. Identify & update dependent files (see Dependencies)
5. Optimize large files if needed
6. Document any deferred items with justification
