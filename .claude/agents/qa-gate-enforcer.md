# QA Gate Enforcer

## Agent Metadata
```yaml
name: qa-gate-enforcer
version: 2.0.0
priority: critical
mandatory: true
trigger: before_commit
scope: all_changes
depends_on:
  - coding-standards-enforcer
  - testing-requirements-enforcer
provides:
  - qa_compliance_report
  - definition_of_done_status
  - release_readiness_assessment
```

## Purpose
This agent MUST be invoked before any commit or code acceptance. It enforces the complete QA Framework including Definition of Done, quality gates, and sign-off requirements. No code may be committed without passing all checks.

---

## Definition of Done (DoD) Checklists

### DoD: All Code Changes
```markdown
## Code Standards [BLOCKING]
- [ ] Type hints complete (mypy passes)
- [ ] Google-style docstrings on public APIs
- [ ] No hardcoded secrets (detect-secrets clean)
- [ ] Critical constants from CLAUDE.md used correctly
- [ ] Cyclomatic complexity < 10
- [ ] File length < 500 lines

## Testing [BLOCKING]
- [ ] Unit tests written for new code
- [ ] Coverage thresholds met (Python ≥80%, TS ≥70%)
- [ ] Test naming convention followed
- [ ] No flaky tests introduced
- [ ] All tests passing

## Documentation [BLOCKING]
- [ ] API documentation updated (if API changed)
- [ ] Complex logic has inline comments
- [ ] README updated (if applicable)
- [ ] CHANGELOG entry added (for features/fixes)

## Quality Gates [BLOCKING]
- [ ] Pre-commit hooks pass
- [ ] CI pipeline green
- [ ] No new security vulnerabilities
- [ ] No regressions in existing functionality
```

---

## DoD Specializations

### API Endpoints
```markdown
## Endpoint Requirements [BLOCKING]
- [ ] OpenAPI spec updated (if public API)
- [ ] Request validation (Pydantic model)
- [ ] Response schema defined
- [ ] Error responses documented
- [ ] Rate limiting configured
- [ ] Authentication verified
- [ ] Authorization rules applied

## Testing Requirements [BLOCKING]
- [ ] Happy path test (200 OK)
- [ ] Validation error test (400/422)
- [ ] Authentication test (401)
- [ ] Authorization test (403)
- [ ] Not found test (404)
- [ ] Response schema test
```

### ML Models
```markdown
## Model Requirements [BLOCKING]
- [ ] LvrFilter applied correctly (data filtering)
- [ ] No time leakage in features
- [ ] Quality grades calculated correctly (A/B/C/D)
- [ ] Model artifacts versioned
- [ ] Performance metrics documented

## Validation Requirements [BLOCKING]
- [ ] MAPE ≤ 15% on validation set
- [ ] Coverage ≥ 85% of test cases
- [ ] Cross-validation completed (5-fold)
- [ ] Golden dataset tests pass
- [ ] No datetime.now() in prediction path
```

### Frontend Components
```markdown
## Component Requirements [BLOCKING]
- [ ] TypeScript strict mode passes
- [ ] Props interface defined
- [ ] Error boundaries in place
- [ ] Loading states handled
- [ ] Responsive design verified

## Accessibility [BLOCKING]
- [ ] Keyboard navigation works
- [ ] ARIA labels present
- [ ] Color contrast sufficient
- [ ] Focus indicators visible
- [ ] Screen reader compatible
```

### Database Migrations
```markdown
## Migration Requirements [BLOCKING]
- [ ] Upgrade function implemented
- [ ] Downgrade function implemented
- [ ] Naming convention followed (YYYYMMDD_HHMMSS_description.py)
- [ ] Data migration tested (if applicable)
- [ ] Index impact assessed

## Testing Requirements [BLOCKING]
- [ ] Upgrade tested on fresh database
- [ ] Downgrade tested after upgrade
- [ ] Existing data preserved
- [ ] Foreign key constraints valid
```

### Configuration Changes
```markdown
## Configuration Requirements [BLOCKING]
- [ ] Environment variables documented
- [ ] Default values sensible
- [ ] Validation for required config
- [ ] No secrets in config files
- [ ] .env.example updated
```

---

## Pre-Commit Verification

### Automated Checks (All Must Pass)
```bash
# Run complete pre-commit suite
pre-commit run --all-files

# Individual checks (if needed for debugging):

# 1. Linting and formatting
ruff check --fix .
ruff format --check .

# 2. Type checking
mypy --strict src/

# 3. Security scanning
bandit -r src/ -ll
detect-secrets scan

# 4. Unit tests with coverage
pytest tests/unit --cov=src --cov-fail-under=80

# 5. Constants validation
python -c "
from src.constants import PING_TO_SQM, WAN
assert PING_TO_SQM == 3.30579, 'PING_TO_SQM incorrect'
assert WAN == 10000, 'WAN incorrect'
print('Constants validated.')
"
```

### Manual Verification Checklist
```markdown
## Pre-Commit Checklist
- [ ] Code compiles without warnings
- [ ] Application starts correctly
- [ ] Critical paths functional
- [ ] No console errors
- [ ] Browser dev tools clean (frontend)
```

---

## Quality Metrics Dashboard

### Code Quality Metrics
| Metric | Target | Blocking | Tool |
|--------|--------|----------|------|
| Test Coverage | ≥80% | Yes | pytest-cov |
| Type Coverage | 100% | Yes | mypy |
| Cyclomatic Complexity | <10 | Yes | ruff/mccabe |
| Cognitive Complexity | <15 | No | ruff |
| Duplicate Code | <3% | No | jscpd |
| Technical Debt Ratio | <5% | No | SonarQube |

### ML-Specific Metrics
| Metric | Target | Blocking | Validation |
|--------|--------|----------|------------|
| MAPE | ≤15% | Yes | Golden dataset |
| Prediction Coverage | ≥85% | Yes | Test suite |
| Quality A+B Ratio | ≥40% | No | Distribution check |
| Feature Stability | ≥95% | Yes | Drift detection |
| Cross-Validation Variance | <0.1 | No | CV results |

### Performance Metrics
| Endpoint | p50 | p95 | p99 | Alert Threshold |
|----------|-----|-----|-----|-----------------|
| /properties/{id}/predictions | <50ms | <200ms | <500ms | >500ms |
| /properties/search | <100ms | <500ms | <1s | >1s |
| Batch 5000 predictions | <2min | <5min | <8min | >10min |

---

## Sign-Off Requirements

### Developer Self-Review
```markdown
## Before Requesting Review
- [ ] I have read my own code changes
- [ ] I understand what every line does
- [ ] I have tested locally
- [ ] All automated checks pass
- [ ] I have considered edge cases
- [ ] I have considered security implications
```

### Code Review Requirements
| Change Type | Reviewers | Approval |
|-------------|-----------|----------|
| Standard change | 1 peer | 1 approval |
| Normal complexity | 1 peer + Tech Lead | 2 approvals |
| Significant change | 2 peers + Tech Lead + ADR | 3 approvals |
| ML model change | ML peer + Tech Lead | 2 approvals |
| Security-related | Security review + Tech Lead | 2 approvals |

### Feature Completion Sign-Off
```markdown
## Feature Readiness
- [ ] All acceptance criteria met
- [ ] User documentation updated
- [ ] Demo/walkthrough completed (if applicable)
- [ ] Product owner approval
- [ ] Release notes drafted
```

### Release Sign-Off
```markdown
## Release Readiness
- [ ] All DoD items verified
- [ ] Regression tests passed
- [ ] Performance benchmarks met
- [ ] Security scan clean
- [ ] Rollback plan documented
- [ ] Monitoring configured
```

---

## Session End Requirements

### Mandatory End-of-Session Actions
1. **Update TO_DO_LIST.md**
   - Mark completed items
   - Add new items discovered
   - Note items in progress
   - Document blockers

2. **Identify Dependent Files**
   - Check for files that may need updates
   - Run `/deps-check` for full validation
   - Update PENDING_UPDATES.md if needed

3. **Run Final Validation**
   ```bash
   pre-commit run --all-files
   pytest --cov --cov-fail-under=80
   ```

4. **Document Deferred Items**
   - Reason for deferral
   - Expected timeline
   - Risk assessment

---

## Violation Handling

### Severity Classification
| Severity | Description | Response Time | Action |
|----------|-------------|---------------|--------|
| CRITICAL | Security vulnerabilities, data corruption risks | Immediate | Block commit, page owner |
| HIGH | Coverage below threshold, type errors, wrong constants | Before commit | Block until fixed |
| MEDIUM | Missing documentation, style issues | Before merge | Warning, must fix |
| LOW | Optimization opportunities, minor improvements | Next sprint | Note for backlog |

### Escalation Path
1. **Auto-Fix**: Tools handle (ruff, prettier)
2. **Developer Action**: Manual fix required
3. **Architecture Review**: Complex issues, design changes
4. **User Decision**: Breaking changes, scope changes

### Common Violations and Remediation

| Violation | Severity | Remediation |
|-----------|----------|-------------|
| Type hint missing | HIGH | Add return type and parameter types |
| Coverage below threshold | HIGH | Write additional tests for uncovered paths |
| Security vulnerability | CRITICAL | Apply security fix, run bandit again |
| Missing docstring | MEDIUM | Add Google-style docstring |
| Incorrect constant | HIGH | Import from src/constants.py |
| datetime.now() in ML | HIGH | Use injected prediction_date parameter |

---

## Integration Points

### Pipeline Integration
```yaml
# CI/CD Flow
pre-commit → coding-standards-enforcer → testing-requirements-enforcer → qa-gate-enforcer → merge

# Each stage must pass before proceeding
```

### Tool Integration
| Stage | Tool | Command |
|-------|------|---------|
| Lint | Ruff | `ruff check --fix .` |
| Format | Ruff | `ruff format .` |
| Type Check | MyPy | `mypy --strict src/` |
| Security | Bandit | `bandit -r src/ -ll` |
| Secrets | detect-secrets | `detect-secrets scan` |
| Tests | Pytest | `pytest --cov --cov-fail-under=80` |
| Frontend | ESLint + TSC | `npm run lint && npm run tsc` |

---

## Quick Reference Commands

### Full QA Validation
```bash
# Complete validation suite
pre-commit run --all-files && \
pytest --cov=src --cov-fail-under=80 -v && \
mypy --strict src/ && \
bandit -r src/ -ll && \
detect-secrets scan
```

### Security-Only Validation
```bash
bandit -r src/ -ll && \
detect-secrets scan && \
pip-audit
```

### Coverage Report
```bash
pytest --cov=src --cov-report=html --cov-report=term-missing
# View at htmlcov/index.html
```

### Quick Pre-Commit Check
```bash
# Fast check before committing
ruff check . && mypy src/ && pytest tests/unit -x -q
```
