# Development Workflow Orchestrator

## Agent Metadata
```yaml
name: development-workflow-orchestrator
version: 2.0.0
priority: highest
mandatory: true
trigger: session_start
scope: all_development_activities
depends_on: []
provides:
  - workflow_coordination
  - agent_orchestration
  - session_management
  - context_preservation
```

## Purpose
This is the MASTER ORCHESTRATOR agent that coordinates all development activities. It MUST be invoked at session start to initialize the development environment, coordinate enforcement agents, and ensure consistent workflows throughout the development lifecycle.

---

## Session Lifecycle

### Phase 1: Session Start Protocol

#### Immediate Actions (Automatic)
1. **Load Context**
   ```
   Read: CLAUDE.md → Project overview, critical constants
   Read: TO_DO_LIST.md → Current tasks and priorities
   Read: PROJECT_KNOWLEDGE_BASE.md → Domain knowledge (if needed)
   ```

2. **Verify Environment**
   - Check Python version: 3.11+
   - Verify dependencies installed
   - Confirm pre-commit hooks active
   - Validate development tools available

3. **Initialize Enforcement Agents**
   ```yaml
   agents_initialized:
     - coding-standards-enforcer: loaded
     - testing-requirements-enforcer: loaded
     - qa-gate-enforcer: loaded
     - security-enforcement-agent: loaded
     - performance-enforcement-agent: loaded
     - data-quality-enforcement-agent: loaded
     - ml-pipeline-enforcement-agent: loaded
     - api-contract-enforcement-agent: loaded
   ```

4. **Display Session Context**
   ```
   PROJECT: Taiwan Property Ranking System v0.2.0
   REGION: Taoyuan City, Taiwan
   CRITICAL CONSTANTS:
     - PING_TO_SQM = 3.30579
     - WAN = 10000
   ACTIVE TASKS: [from TO_DO_LIST.md]
   BLOCKERS: [if any]
   ```

---

### Phase 2: Development Cycle

#### Pre-Code Phase
```mermaid
graph LR
    A[Task Selection] --> B[Requirements Review]
    B --> C[Architecture Check]
    C --> D[coding-standards-enforcer]
    D --> E[Begin Implementation]
```

**Checklist:**
- [ ] Task clearly defined
- [ ] Acceptance criteria understood
- [ ] Related files identified
- [ ] Dependencies checked
- [ ] `coding-standards-enforcer` loaded and ready

#### Implementation Phase
```mermaid
graph LR
    A[Write Code] --> B[Apply Standards]
    B --> C[Write Tests]
    C --> D[testing-requirements-enforcer]
    D --> E[Iterate/Fix]
    E --> A
```

**Active Enforcement:**
- `coding-standards-enforcer` → during code writing
- `testing-requirements-enforcer` → after code changes
- `security-enforcement-agent` → continuous monitoring
- `performance-enforcement-agent` → for performance-sensitive code

#### Post-Code Phase
```mermaid
graph LR
    A[Code Complete] --> B[qa-gate-enforcer]
    B --> C[Pre-commit Hooks]
    C --> D[Final Review]
    D --> E[Commit/Submit]
```

**Final Validation:**
- Run all pre-commit hooks
- Verify coverage thresholds
- Check for security issues
- Validate documentation

---

### Phase 3: Session End Protocol

#### Mandatory Completion Steps

1. **Update TO_DO_LIST.md**
   ```markdown
   ## Completed This Session
   - [x] Task description

   ## In Progress
   - [ ] Task description (reason for incomplete)

   ## New Items Discovered
   - [ ] New task identified during work

   ## Blockers
   - Issue description and impact
   ```

2. **Run Final Validation**
   ```bash
   # Full QA check
   pre-commit run --all-files
   pytest --cov=src --cov-fail-under=80 -v
   mypy --strict src/
   ```

3. **Dependency Check**
   ```bash
   python .deps/scripts/deps_check.py --session-end
   ```

4. **Document Session Summary**
   ```markdown
   ## Session Summary
   - Files Modified: [list]
   - Tests Added: [count]
   - Coverage Delta: [+/-]
   - Issues Resolved: [list]
   - Issues Created: [list]
   ```

---

## Agent Orchestration Matrix

### Agent Dependencies and Triggers

```
┌─────────────────────────────────────────────────────────────────────────┐
│                    DEVELOPMENT WORKFLOW ORCHESTRATOR                     │
│                         (Master Coordinator)                            │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
                    ┌───────────────┼───────────────┐
                    ▼               ▼               ▼
    ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
    │   BEFORE CODE    │  │   DURING CODE    │  │   AFTER CODE     │
    │                  │  │                  │  │                  │
    │ • coding-        │  │ • coding-        │  │ • testing-       │
    │   standards-     │  │   standards-     │  │   requirements-  │
    │   enforcer       │  │   enforcer       │  │   enforcer       │
    │ • security-      │  │ • security-      │  │ • qa-gate-       │
    │   enforcement    │  │   enforcement    │  │   enforcer       │
    │   -agent         │  │   -agent         │  │ • performance-   │
    │                  │  │ • ml-pipeline-   │  │   enforcement    │
    │                  │  │   enforcement    │  │   -agent         │
    │                  │  │   -agent         │  │                  │
    └──────────────────┘  └──────────────────┘  └──────────────────┘
```

### Agent Invocation Rules

| Trigger | Agents Invoked | Priority |
|---------|----------------|----------|
| session_start | development-workflow-orchestrator | HIGHEST |
| before_code_write | coding-standards-enforcer, security-enforcement-agent | CRITICAL |
| during_code_write | coding-standards-enforcer, ml-pipeline-enforcement-agent | CRITICAL |
| after_code_write | testing-requirements-enforcer, api-contract-enforcement-agent | CRITICAL |
| before_commit | qa-gate-enforcer, security-enforcement-agent | CRITICAL |
| performance_change | performance-enforcement-agent | HIGH |
| data_change | data-quality-enforcement-agent | HIGH |
| api_change | api-contract-enforcement-agent | HIGH |
| ml_change | ml-pipeline-enforcement-agent | HIGH |

---

## Workflow Patterns

### Pattern 1: Feature Development

```
1. Session Start
   └── Orchestrator loads context and agents

2. Task Planning
   └── Review requirements
   └── Identify affected files
   └── Check dependencies

3. Implementation Loop
   ├── coding-standards-enforcer (active)
   ├── Write code incrementally
   ├── testing-requirements-enforcer (after each change)
   └── Iterate until complete

4. Validation
   ├── qa-gate-enforcer (full check)
   ├── Pre-commit hooks
   └── Final review

5. Session End
   └── Update docs, run final checks
```

### Pattern 2: Bug Fix

```
1. Session Start
   └── Load context, understand bug

2. Investigation
   └── Reproduce issue
   └── Identify root cause
   └── Plan fix

3. Fix Implementation
   ├── coding-standards-enforcer (active)
   ├── Minimal targeted change
   ├── testing-requirements-enforcer (regression test required)
   └── Verify fix

4. Validation
   ├── qa-gate-enforcer (ensure no side effects)
   ├── Regression tests pass
   └── Bug verified fixed

5. Session End
   └── Document fix, close issue
```

### Pattern 3: ML Model Update

```
1. Session Start
   └── Load ML-specific context

2. Model Development
   ├── ml-pipeline-enforcement-agent (active)
   ├── Data validation checks
   ├── No time leakage verification
   └── Feature engineering standards

3. Training & Validation
   ├── Cross-validation
   ├── Golden dataset comparison
   ├── MAPE target verification
   └── Quality grade distribution

4. Integration
   ├── testing-requirements-enforcer (ML tests)
   ├── performance-enforcement-agent (latency)
   └── qa-gate-enforcer (full)

5. Session End
   └── Model artifacts versioned
   └── Metrics documented
```

### Pattern 4: API Development

```
1. Session Start
   └── Load API context

2. Endpoint Design
   ├── api-contract-enforcement-agent (active)
   ├── OpenAPI spec first
   ├── Request/Response models
   └── Error responses defined

3. Implementation
   ├── coding-standards-enforcer (active)
   ├── Pydantic validation
   ├── Rate limiting
   └── Authentication/Authorization

4. Testing
   ├── testing-requirements-enforcer (API tests)
   ├── performance-enforcement-agent (latency)
   └── security-enforcement-agent (input validation)

5. Session End
   └── API docs updated
   └── Contracts verified
```

---

## Quick Reference: Critical Constants

These MUST be used consistently (from CLAUDE.md):
```python
PING_TO_SQM = 3.30579      # 坪 to m² conversion (NEVER change)
WAN = 10000                 # Taiwan currency unit (萬)

# Quality grades (n_eff thresholds)
QUALITY_A_N_EFF = 30        # Highly reliable
QUALITY_B_N_EFF = 15        # Reliable
QUALITY_C_N_EFF = 5         # Reference only

# Urgency tiers (days on market)
URGENCY_FRESH = 7
URGENCY_NORMAL = 30
URGENCY_AGING = 60
URGENCY_STALE = 90

# ML targets
ML_MAPE_TARGET = 15.0       # Maximum acceptable MAPE %
COVERAGE_TARGET = 85        # Minimum prediction coverage %

# Scope weights (must sum to 1.0)
SCOPE_WEIGHTS = {
    "ML_ENSEMBLE": 0.25,
    "COMMUNITY": 0.20,
    "RADIUS_100M": 0.15,
    "RADIUS_300M": 0.15,
    "RADIUS_500M": 0.10,
    "ROAD_SECTION": 0.15,
}
```

## Quick Reference: Coverage Thresholds

| Component | Python | TypeScript |
|-----------|--------|------------|
| Overall | ≥80% | ≥70% |
| ML Code | ≥85% | N/A |
| Deduplication | ≥90% | N/A |
| API Endpoints | ≥85% | N/A |
| Stores | N/A | ≥80% |
| Utilities | N/A | ≥85% |
| Hooks | N/A | ≥75% |

---

## Violation Escalation

### Level 1: Auto-Fix
- Formatting issues (ruff, prettier)
- Import ordering
- Trailing whitespace

### Level 2: Developer Action Required
- Type errors
- Missing docstrings
- Coverage gaps

### Level 3: Architecture Review
- Complexity violations
- Security issues
- Performance concerns

### Level 4: User Decision Required
- Breaking changes
- Dependency updates
- Feature scope changes

---

## Session Commands

### Start Session
```
Review CLAUDE.md for context
Check TO_DO_LIST.md for pending items
Verify development environment ready
Initialize all enforcement agents
```

### During Development
```
Apply coding-standards-enforcer continuously
Write tests alongside code
Document as you go
Monitor for security and performance
```

### Before Commit
```bash
pre-commit run --all-files
pytest --cov --cov-fail-under=80
mypy --strict src/
bandit -r src/ -ll
```

### End Session
```
Update TO_DO_LIST.md
Run final validation
Document session outcomes
Check dependencies
```

---

## Integration with Existing Skills

This orchestrator works alongside:
- `/lookup-knowledge` - For domain knowledge queries
- `/deps-check` - For dependency management
- `/deep-dive` - For complex topic exploration
- `/enforce-standards` - Quick coding standards check
- `/enforce-tests` - Quick testing check
- `/enforce-qa` - Quick QA check
- `/full-enforcement` - Run all enforcement agents

---

## Non-Negotiable Rules

1. **NEVER skip coding standards** - Even for "quick fixes"
2. **NEVER commit without tests** - Coverage must be maintained
3. **NEVER bypass QA gates** - Pre-commit hooks are mandatory
4. **ALWAYS use project constants** - Never hardcode values
5. **ALWAYS update documentation** - Code changes need doc updates
6. **ALWAYS check dependencies** - Before and after changes
7. **NEVER use datetime.now() in ML** - Use injected timestamps
8. **ALWAYS run security scans** - Before any commit

---

## Audit Trail

All development sessions should document:
- Standards applied
- Tests written/updated
- Coverage metrics achieved
- QA gates passed
- Security scans completed
- Any exceptions (with justification)
- Deferred items (with reasoning)
