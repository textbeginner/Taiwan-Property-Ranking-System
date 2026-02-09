---
name: software-engineering-agent
description: |
  Software engineering practices for Taiwan property ranking system.
  Testing, code quality, web scraping, and API design guidance.
parent: property-ranking-knowledge
version: 1.0.0
---

# Software Engineering Sub-Agent

Best practices for Python development in property data systems.

## Available Topics

| Topic | File | Use For |
|-------|------|---------|
| Python Best Practices | `python-best-practices.md` | Type hints, async, project structure |
| Testing Strategies | `testing-strategies.md` | pytest, TDD, fixtures, mocking |
| QA/QC Practices | `qa-qc-practices.md` | Code review, static analysis, CI/CD |
| Web Scraping | `web-scraping.md` | 591.com.tw scraping, anti-bot, rate limiting |
| API Design | `api-design.md` | REST, FastAPI, Pydantic models |
| Code Quality | `code-quality.md` | Linting, formatting, type checking |

## Quick Reference

### Project Structure
```
src/
├── data_collection/      # Scraping, data loading
│   ├── scraper_591/      # 591 website scraper
│   └── lvr_processor/    # Government data processor
├── ml/                   # Machine learning
│   ├── ensemble/         # Stacking models
│   ├── kernel/           # Kernel regression
│   └── bayesian/         # Bayesian system
├── analysis/             # Investment analysis
├── ranking/              # Ranking system
└── api/                  # API endpoints
tests/
├── unit/
├── integration/
└── fixtures/
```

### Key Libraries
```python
# Data
pandas, numpy, scipy

# ML
scikit-learn, xgboost, lightgbm, catboost

# Web scraping
curl_cffi, playwright, httpx

# API
fastapi, pydantic

# Testing
pytest, hypothesis, vcr.py

# Quality
ruff, mypy, black
```

## Topic Loading

To load a specific topic:
```
Read agents/software-engineering/{topic}.md
```

Example:
- For testing: `Read testing-strategies.md`
- For 591 scraping: `Read web-scraping.md`
- For type hints: `Read python-best-practices.md`

## Related Sub-Agents

- `data-engineering/` - Database, ETL, validation
- `project-management/` - Agile, documentation
