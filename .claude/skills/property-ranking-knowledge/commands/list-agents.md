---
name: list-agents
description: Show all available reference agents with their topics
arguments: []
---

# Property Ranking Knowledge

## Architecture

**Reference Encyclopedia** - Optional guidance materials organized by domain.

> **Note**: All project specifications are in `PROJECT_KNOWLEDGE_BASE.md`.
> These agents provide supplementary reference material for guidance.

---

## Reference Encyclopedia (agents/)

**TYPE: DESCRIPTIVE** - External knowledge, optional reference

### 1. ML/Statistics (`agents/ml-statistics/`)
Core machine learning and statistical methods.

| Topic | Description |
|-------|-------------|
| ensemble-methods.md | Stacking, OOF predictions, meta-learner |
| gradient-boosting.md | XGBoost, LightGBM, CatBoost configs |
| kernel-regression.md | Nadaraya-Watson, bandwidth selection |
| bayesian-statistics.md | Prior/posterior, sigmoid scheduler |
| time-series-validation.md | Walk-forward, temporal leakage |
| feature-engineering.md | Numeric, categorical encoding |
| confidence-intervals.md | Bootstrap, Kish ESS, quality grades |
| ranking-algorithms.md | Composite scoring, weighting |
| data-mining.md | Anomaly detection, clustering |

### 2. Software Engineering (`agents/software-engineering/`)
Code quality and development practices.

| Topic | Description |
|-------|-------------|
| python-best-practices.md | Type hints, async, error handling |
| testing-strategies.md | pytest, TDD, mocking |
| qa-qc-practices.md | Code review, CI/CD |
| web-scraping.md | 591 scraping, rate limiting |
| api-design.md | FastAPI, Pydantic |
| code-quality.md | Ruff, MyPy, pre-commit |

### 3. Data Engineering (`agents/data-engineering/`)
Data pipeline and storage.

| Topic | Description |
|-------|-------------|
| database-design.md | SQLite, indexing, schema |
| etl-pipelines.md | LVR processing, transforms |
| data-validation.md | Pydantic, Pandera |
| geospatial-processing.md | Haversine, spatial indexing |
| incremental-updates.md | Change detection, upserts |

### 4. UI/UX Visualization (`agents/ui-ux-visualization/`)
User interface and visualization.

| Topic | Description |
|-------|-------------|
| dashboard-design.md | Streamlit, Gradio patterns |
| data-visualization.md | Plotly, Folium maps |
| user-experience.md | Interaction patterns |

### 5. Project Management (`agents/project-management/`)
Development process and organization.

| Topic | Description |
|-------|-------------|
| agile-workflows.md | Kanban, sprint planning |
| documentation-practices.md | ADRs, docstrings |
| code-organization.md | Project structure |

### 6. Advanced ML (`agents/advanced-ml/`)
Advanced/experimental methods.

| Topic | Description |
|-------|-------------|
| gaussian-processes.md | Principled uncertainty |
| spatial-statistics.md | Kriging, variograms |
| causal-inference.md | Treatment effects |
| quantile-regression.md | Full distribution |
| survival-analysis.md | Time-on-market |
| reinforcement-learning.md | Bidding strategies |

### 7. Cross-Disciplinary (`agents/cross-disciplinary/`)
Insights from other fields.

| Topic | Description |
|-------|-------------|
| physics-spatial-methods.md | Heat diffusion, waves |
| network-science.md | Graph methods |
| complexity-theory.md | Phase transitions |
| systems-thinking.md | Feedback loops |
| behavioral-economics.md | Buyer/seller psychology |
| game-theory.md | Negotiation, auctions |

### 8. Taiwan Domain (`agents/taiwan-domain/`)
Taiwan-specific essentials only.

| Topic | Description |
|-------|-------------|
| units-conversion.md | 坪, 萬, ROC dates |
| government-data-basics.md | 實價登錄, LvrFilter |
| tax-system-overview.md | 房地合一稅 rates |

## Usage

```
Read agents/{agent}/AGENT.md
Read agents/{agent}/{topic}.md
```

## Quick Start

For most common tasks:
- **Data quality**: Refer to `PROJECT_KNOWLEDGE_BASE.md` Sections 2.1 and 2.2
- **Price prediction**: Start with `agents/ml-statistics/ensemble-methods.md`
- **Data loading**: Start with `agents/taiwan-domain/government-data-basics.md`
- **API development**: Start with `agents/software-engineering/api-design.md`
