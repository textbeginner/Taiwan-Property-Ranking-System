---
name: property-ranking-knowledge
description: |
  Reference encyclopedia for Taiwan Property Ranking System development.
  Contains domain-specific knowledge collections for guidance.
  Trigger phrases: "I need help with", "how to implement", "best practices for", "knowledge about"
version: 3.0.0
author: Taiwan Property Ranking System
license: MIT
---

# Property Ranking Knowledge System

Reference encyclopedia with domain-specific knowledge collections.

> **Note**: All project specifications are now consolidated in `PROJECT_KNOWLEDGE_BASE.md`.
> This folder contains only reference materials for guidance.

## Quick Navigation

### Reference Encyclopedia (agents/) - Optional

| Domain | Path | Use For |
|--------|------|---------|
| **ML/Statistics** | `agents/ml-statistics/` | Algorithm references |
| **Software Eng** | `agents/software-engineering/` | Code practice references |
| **Data Eng** | `agents/data-engineering/` | Pipeline references |
| **UI/UX** | `agents/ui-ux-visualization/` | UI pattern references |
| **Project Mgmt** | `agents/project-management/` | Process references |
| **Advanced ML** | `agents/advanced-ml/` | Advanced technique references |
| **Innovation** | `agents/cross-disciplinary/` | Cross-disciplinary references |
| **Taiwan Domain** | `agents/taiwan-domain/` | Taiwan-specific references |

## How to Use

**Optional - load when needed for guidance:**
```
Read agents/{domain}/AGENT.md
Read agents/{domain}/{topic}.md
```

## Token Efficiency

This architecture uses hierarchical on-demand loading:

```
Query → SKILL.md (~150 tokens)
      → AGENT.md (~200 tokens)
      → topic.md (~500-2000 tokens)

Total per query: ~350-2350 tokens
vs. Loading everything: 50,000+ tokens
Savings: 90%+
```

## Reference Encyclopedia (agents/)

### High Priority (Core Development)

1. **ml-statistics/** - Machine learning and statistical methods
   - Stacking ensemble (XGBoost, LightGBM, CatBoost)
   - Nadaraya-Watson kernel regression
   - Bayesian prior-posterior systems
   - Time series validation
   - Ranking algorithms

2. **software-engineering/** - Code quality and practices
   - Python best practices (type hints, async)
   - Testing strategies (pytest, TDD)
   - QA/QC practices
   - Web scraping (591.com.tw)
   - API design

3. **data-engineering/** - Data infrastructure
   - Database design (SQLite)
   - ETL pipelines
   - Data validation (Pydantic, Pandera)
   - Geospatial processing

### Medium Priority (Enhancement)

4. **ui-ux-visualization/** - User interface
   - Dashboard design (Streamlit, Gradio)
   - Data visualization (Plotly, Folium)
   - User experience patterns

5. **project-management/** - Process optimization
   - Agile workflows
   - Documentation practices
   - Code organization

6. **advanced-ml/** - Advanced techniques (divergent)
   - Gaussian processes
   - Spatial statistics (Kriging)
   - Causal inference
   - Survival analysis

7. **cross-disciplinary/** - Innovation (divergent)
   - Physics-inspired methods
   - Network science
   - Behavioral economics
   - Game theory

### Low Priority (Essential Only)

8. **taiwan-domain/** - Taiwan-specific (minimal)
   - Units conversion (坪, 萬, ROC dates)
   - Government data basics (實價登錄)
   - Tax system overview (房地合一稅)

## Commands

- `/lookup-knowledge {query}` - Search across agents
- `/list-agents` - Show all available agents
- `/deep-dive {agent} {topic}` - Load full topic content

## Related Files

- `PROJECT_KNOWLEDGE_BASE.md` - Authoritative project algorithms and specifications
- `CODE_TEMPLATES.md` - Complete code templates
- `CLAUDE.md` - System constants and architecture
- `requirements.txt` - Python dependencies
