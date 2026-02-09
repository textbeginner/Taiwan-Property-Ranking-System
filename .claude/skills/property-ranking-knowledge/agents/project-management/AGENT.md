---
name: project-management-agent
description: |
  Project management practices for property ranking system development.
  Agile workflows, documentation, and code organization.
parent: property-ranking-knowledge
version: 1.0.0
---

# Project Management Sub-Agent

Development process and organization for the property ranking project.

## Available Topics

| Topic | File | Use For |
|-------|------|---------|
| Agile Workflows | `agile-workflows.md` | Sprint planning, Kanban, estimation |
| Documentation | `documentation-practices.md` | ADRs, docstrings, README templates |
| Code Organization | `code-organization.md` | Project structure, modules, naming |

## Quick Reference

### Development Phases
```
Phase 1: Data Foundation
├── 591 scraper implementation
├── LVR data processor
└── SQLite database setup

Phase 2: ML Pipeline
├── Stacking ensemble
├── Kernel regression
└── Bayesian system

Phase 3: Ranking System
├── Multi-scope predictions
├── Composite scoring
└── Quality grading

Phase 4: Interface
├── API endpoints
├── Dashboard UI
└── Reports
```

### Key Files
```
PROJECT_KNOWLEDGE_BASE.md  # Authoritative algorithms
CLAUDE.md                  # System constants
requirements.txt           # Dependencies
pyproject.toml            # Project config
```

### Definition of Done
- [ ] Code complete and reviewed
- [ ] Tests passing (>80% coverage)
- [ ] Documentation updated
- [ ] No new linting errors
- [ ] Performance acceptable

## Topic Loading

To load a specific topic:
```
Read agents/project-management/{topic}.md
```

## Related Sub-Agents

- `software-engineering/` - Code quality, testing
- `data-engineering/` - Data pipeline design
