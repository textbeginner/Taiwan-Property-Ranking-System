# Agile Workflows

Agile development practices for solo and small team property system development.

## Kanban Board

### Board Structure
```
┌─────────────┬─────────────┬─────────────┬─────────────┐
│  Backlog    │  In Progress │  Review     │  Done       │
│  (Priority) │  (WIP: 2)   │  (WIP: 1)   │             │
├─────────────┼─────────────┼─────────────┼─────────────┤
│ [Feature]   │ [Task]      │ [Task]      │ [Task]      │
│ User auth   │ Implement   │ Review      │ Setup DB    │
│             │ 591 scraper │ ETL tests   │             │
├─────────────┼─────────────┼─────────────┼─────────────┤
│ [Bug]       │ [Feature]   │             │ [Feature]   │
│ Fix price   │ Kernel      │             │ LVR import  │
│ calc        │ regression  │             │             │
└─────────────┴─────────────┴─────────────┴─────────────┘
```

### WIP Limits
- **In Progress**: 2 items max
- **Review**: 1 item max
- **Reason**: Maintain focus, complete before starting new

## Task Breakdown

### Epic → Story → Task
```
EPIC: Property Price Prediction
├── STORY: Implement stacking ensemble
│   ├── TASK: Set up XGBoost trainer
│   ├── TASK: Set up LightGBM trainer
│   ├── TASK: Set up CatBoost trainer
│   ├── TASK: Implement OOF prediction
│   └── TASK: Implement meta-learner
├── STORY: Implement kernel regression
│   ├── TASK: Implement product kernel
│   ├── TASK: Add time decay
│   └── TASK: Add adaptive bandwidth
└── STORY: Implement Bayesian system
    ├── TASK: Design prior distribution
    ├── TASK: Implement sigmoid scheduler
    └── TASK: Add residual calibration
```

### Task Template
```markdown
## Task: [Name]

### Description
Brief description of what needs to be done.

### Acceptance Criteria
- [ ] Criterion 1
- [ ] Criterion 2
- [ ] Tests passing
- [ ] Documentation updated

### Technical Notes
Any implementation details or decisions.

### Dependencies
- Depends on: [other task]
- Blocks: [other task]
```

## Sprint Planning

### Sprint Cadence
- **Duration**: 2 weeks
- **Planning**: Monday morning
- **Review**: Friday afternoon
- **Retrospective**: After review

### Velocity Tracking
```python
# Simple velocity tracking
sprints = {
    "Sprint 1": {"planned": 20, "completed": 18},
    "Sprint 2": {"planned": 18, "completed": 17},
    "Sprint 3": {"planned": 17, "completed": 17},
}

avg_velocity = sum(s["completed"] for s in sprints.values()) / len(sprints)
# Use for next sprint planning
```

### Story Points
| Points | Effort | Example |
|--------|--------|---------|
| 1 | Hours | Fix typo, add logging |
| 2 | Half day | Add validation, simple refactor |
| 3 | 1 day | New utility function |
| 5 | 2-3 days | New feature component |
| 8 | 1 week | Major feature |
| 13 | 2 weeks | Epic-level work |

## Daily Workflow

### Morning Standup (Solo)
```markdown
## Daily Log - YYYY-MM-DD

### Yesterday
- Completed: [tasks]
- Learned: [insights]

### Today
- Focus: [main task]
- Secondary: [if time]

### Blockers
- [any blockers]
```

### Time Boxing
```
09:00 - 09:15  Planning / standup log
09:15 - 12:00  Deep work (primary task)
12:00 - 13:00  Lunch
13:00 - 15:00  Deep work (continued)
15:00 - 15:30  Review / documentation
15:30 - 17:00  Secondary tasks / reviews
17:00 - 17:30  End of day log
```

## Git Workflow

### Branch Strategy
```
main
├── develop (integration)
│   ├── feature/591-scraper
│   ├── feature/kernel-regression
│   └── bugfix/price-calculation
```

### Commit Messages
```
feat(scraper): implement 591 rate limiting

Add exponential backoff and jitter to prevent rate limiting.
Includes configurable base delays for search and detail pages.

Refs: #123
```

### PR Template
```markdown
## Summary
Brief description of changes.

## Changes
- Change 1
- Change 2

## Testing
- [ ] Unit tests added
- [ ] Integration tests pass
- [ ] Manual testing done

## Screenshots
(if UI changes)
```

## Risk Management

### Risk Register
| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| 591 blocks scraping | High | High | Rotate fingerprints, backup data |
| Model overfitting | Medium | High | Cross-validation, regularization |
| Data quality issues | Medium | Medium | Validation pipeline |
| Scope creep | Medium | Medium | Strict backlog prioritization |

### Contingency Planning
```python
# For each high-risk item
CONTINGENCIES = {
    "scraping_blocked": [
        "Rotate IP/fingerprint",
        "Reduce rate further",
        "Use cached data",
        "Manual collection as last resort",
    ],
    "model_underperforms": [
        "Review feature engineering",
        "Increase training data",
        "Try alternative algorithms",
        "Reduce complexity",
    ],
}
```

## Retrospective

### Format
```markdown
## Sprint N Retrospective

### What went well
- Item 1
- Item 2

### What could improve
- Item 1
- Item 2

### Action items
- [ ] Action 1 (Owner: X)
- [ ] Action 2 (Owner: Y)

### Metrics
- Velocity: X points
- Bugs found: N
- Cycle time: X days avg
```

### Continuous Improvement
- Review retro items at next planning
- Track action item completion
- Measure improvement over time

## Related Topics

- `documentation-practices.md` - Document as you go
- `code-organization.md` - Maintainable structure
