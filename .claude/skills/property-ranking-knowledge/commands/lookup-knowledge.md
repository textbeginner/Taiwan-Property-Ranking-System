---
name: lookup-knowledge
description: Quick lookup of property ranking knowledge by topic
arguments:
  - name: query
    description: Topic or concept to look up
    required: true
---

# Knowledge Lookup

Search property ranking knowledge base for: **$ARGUMENTS**

## How to Use This

Based on the query, identify the most relevant agent topic.

> **Note**: For data quality topics (community matching, address resolution, fingerprinting, data validation),
> refer to `PROJECT_KNOWLEDGE_BASE.md` Sections 2.1.A, 2.1.B, 2.1.3, and 2.2.5.

### Routing Guide

| Query Contains | Agent | Likely Topics |
|---------------|-------|---------------|
| ensemble, stacking, XGBoost, LightGBM, CatBoost | ml-statistics | ensemble-methods.md, gradient-boosting.md |
| kernel, Nadaraya, bandwidth, scope | ml-statistics | kernel-regression.md |
| Bayesian, prior, posterior, credible | ml-statistics | bayesian-statistics.md |
| bootstrap, confidence, n_eff, Kish | ml-statistics | confidence-intervals.md |
| time series, walk-forward, leakage | ml-statistics | time-series-validation.md |
| feature, encoding, engineering | ml-statistics | feature-engineering.md |
| ranking, scoring, composite | ml-statistics | ranking-algorithms.md |
| testing, pytest, TDD | software-engineering | testing-strategies.md |
| scraping, 591, rate limit | software-engineering | web-scraping.md |
| API, FastAPI, endpoint | software-engineering | api-design.md |
| database, SQLite, index | data-engineering | database-design.md |
| ETL, pipeline, transform | data-engineering | etl-pipelines.md |
| validation, Pydantic | data-engineering | data-validation.md |
| geospatial, Haversine, coordinates | data-engineering | geospatial-processing.md |
| dashboard, Streamlit | ui-ux-visualization | dashboard-design.md |
| Plotly, chart, visualization | ui-ux-visualization | data-visualization.md |
| Kanban, sprint, agile | project-management | agile-workflows.md |
| documentation, ADR | project-management | documentation-practices.md |
| Gaussian process, GP | advanced-ml | gaussian-processes.md |
| Kriging, spatial stats | advanced-ml | spatial-statistics.md |
| causal, treatment effect | advanced-ml | causal-inference.md |
| quantile, distribution | advanced-ml | quantile-regression.md |
| survival, time-on-market | advanced-ml | survival-analysis.md |
| RL, reinforcement, bidding | advanced-ml | reinforcement-learning.md |
| heat diffusion, wave, physics | cross-disciplinary | physics-spatial-methods.md |
| network, graph, centrality | cross-disciplinary | network-science.md |
| complexity, phase transition | cross-disciplinary | complexity-theory.md |
| systems, feedback loop | cross-disciplinary | systems-thinking.md |
| behavioral, bias, anchoring | cross-disciplinary | behavioral-economics.md |
| game theory, negotiation, auction | cross-disciplinary | game-theory.md |
| 坪, 萬, ROC, units | taiwan-domain | units-conversion.md |
| 實價登錄, LVR, filter | taiwan-domain | government-data-basics.md |
| 房地合一, tax | taiwan-domain | tax-system-overview.md |

## Action

Read the identified topic file:
```
Read agents/{agent}/{topic}.md
```

If query is ambiguous, read the AGENT.md first for navigation.
