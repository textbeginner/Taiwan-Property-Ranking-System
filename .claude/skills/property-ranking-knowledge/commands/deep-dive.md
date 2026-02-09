---
name: deep-dive
description: Load full content of a specific reference agent topic
arguments:
  - name: agent
    description: Agent name (e.g., ml-statistics, data-engineering)
    required: true
  - name: topic
    description: Topic file name (without .md extension)
    required: true
---

# Deep Dive: $ARGUMENTS

Load the full content for in-depth reference.

> **Note**: For data quality topics (community matching, address resolution, fingerprinting, data validation),
> refer to `PROJECT_KNOWLEDGE_BASE.md` Sections 2.1.A, 2.1.B, 2.1.3, and 2.2.5.

## Valid Paths

### Reference Agents (agents/)

#### ml-statistics
- ensemble-methods
- gradient-boosting
- kernel-regression
- bayesian-statistics
- time-series-validation
- feature-engineering
- confidence-intervals
- ranking-algorithms
- data-mining

#### software-engineering
- python-best-practices
- testing-strategies
- qa-qc-practices
- web-scraping
- api-design
- code-quality

#### data-engineering
- database-design
- etl-pipelines
- data-validation
- geospatial-processing
- incremental-updates

#### ui-ux-visualization
- dashboard-design
- data-visualization
- user-experience

#### project-management
- agile-workflows
- documentation-practices
- code-organization

#### advanced-ml
- gaussian-processes
- spatial-statistics
- causal-inference
- quantile-regression
- survival-analysis
- reinforcement-learning

#### cross-disciplinary
- physics-spatial-methods
- network-science
- complexity-theory
- systems-thinking
- behavioral-economics
- game-theory

#### taiwan-domain
- units-conversion
- government-data-basics
- tax-system-overview

## Action

Parse the arguments and read the topic file:

If arguments = "ml-statistics kernel-regression":
```
Read agents/ml-statistics/kernel-regression.md
```

If arguments = "taiwan-domain units-conversion":
```
Read agents/taiwan-domain/units-conversion.md
```

## Related Commands

- `/list-agents` - See all available agents
- `/lookup-knowledge <query>` - Search by concept
