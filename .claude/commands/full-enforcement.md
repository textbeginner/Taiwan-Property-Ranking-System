# /full-enforcement

Run the complete enforcement pipeline with all mandatory agents.

## Usage
Run this command for comprehensive validation before any significant code change or commit.

```
/full-enforcement [--scope all|python|frontend|ml|api]
```

## Enforcement Sequence

### Phase 1: Security Enforcement (CRITICAL)
Invoke `security-enforcement-agent`:
- OWASP Top 10 compliance check
- Secrets detection scan
- Input validation verification
- Authentication/authorization audit

### Phase 2: Coding Standards Enforcement (CRITICAL)
Invoke `coding-standards-enforcer`:
- Type hints validation (mypy --strict)
- Docstring verification (Google style)
- Import ordering (isort)
- Complexity checks (cyclomatic < 10)
- Project constants validation
- Naming conventions

### Phase 3: Data Quality Enforcement (For Data Changes)
Invoke `data-quality-enforcement-agent`:
- LvrFilter application verification
- Data validation rules
- Deduplication metrics
- Data drift detection

### Phase 4: ML Pipeline Enforcement (For ML Changes)
Invoke `ml-pipeline-enforcement-agent`:
- Time leakage detection
- Feature engineering standards
- Model validation requirements
- Golden dataset regression check

### Phase 5: API Contract Enforcement (For API Changes)
Invoke `api-contract-enforcement-agent`:
- OpenAPI spec compliance
- Request/response schema validation
- Breaking change detection
- Rate limiting verification

### Phase 6: Performance Enforcement (For Performance-Sensitive Code)
Invoke `performance-enforcement-agent`:
- Latency target verification
- N+1 query detection
- Memory usage check
- Caching validation

### Phase 7: Testing Requirements Enforcement (CRITICAL)
Invoke `testing-requirements-enforcer`:
- Coverage threshold verification (Python ≥80%, TS ≥70%)
- Test quality validation
- Test pyramid balance (70/20/10)
- ML-specific test requirements

### Phase 8: QA Gate Enforcement (CRITICAL)
Invoke `qa-gate-enforcer`:
- Full Definition of Done checklist
- Pre-commit hooks execution
- All quality gates verification
- Sign-off requirements

---

## Complete Validation Commands

```bash
# ============================================
# PHASE 1: Security
# ============================================
bandit -r src/ -ll
detect-secrets scan
pip-audit

# ============================================
# PHASE 2: Coding Standards
# ============================================
ruff check --fix .
ruff format .
mypy --strict src/

# Validate project constants
python -c "
from src.constants import PING_TO_SQM, WAN, SCOPE_WEIGHTS
assert PING_TO_SQM == 3.30579, 'PING_TO_SQM incorrect'
assert WAN == 10000, 'WAN incorrect'
assert abs(sum(SCOPE_WEIGHTS.values()) - 1.0) < 0.001, 'Scope weights must sum to 1'
print('Constants validated.')
"

# ============================================
# PHASE 3: Data Quality (if data changes)
# ============================================
python -m src.data_collection.validate --input data/raw/

# ============================================
# PHASE 4: ML Pipeline (if ML changes)
# ============================================
# Check for time leakage
python -m src.ml.validation.time_leakage_check src/ml/

# Golden dataset validation
python -m src.ml.validation.golden_dataset --model models/latest

# ============================================
# PHASE 5: API Contract (if API changes)
# ============================================
python -m src.api.validation.openapi_check
python -m src.api.validation.breaking_changes --base main --head HEAD

# ============================================
# PHASE 6: Performance (if performance-sensitive)
# ============================================
pytest tests/benchmarks/ --benchmark-only

# ============================================
# PHASE 7: Testing
# ============================================
# Python tests with coverage
pytest --cov=src --cov-fail-under=80 -v

# ML-specific tests
pytest tests/ml -v --cov=src/ml --cov-fail-under=85

# TypeScript tests
cd frontend && npm run test -- --coverage

# ============================================
# PHASE 8: QA Gate
# ============================================
pre-commit run --all-files

# TypeScript type check
cd frontend && npx tsc --noEmit && npm run lint
```

---

## Blocking Violations (CRITICAL)

The following will **IMMEDIATELY BLOCK** code acceptance:

| Category | Violation | Remediation |
|----------|-----------|-------------|
| Security | Hardcoded secrets | Remove and rotate secrets |
| Security | SQL injection vulnerability | Use ORM/parameterized queries |
| Security | Missing authentication | Add auth middleware |
| Code | Type errors | Fix type annotations |
| Code | Incorrect PING_TO_SQM/WAN | Import from constants.py |
| Code | Coverage below threshold | Add missing tests |
| ML | datetime.now() in ML code | Use injected prediction_date |
| ML | LvrFilter not applied | Apply LvrFilter first |
| ML | MAPE > 20% | Investigate model issues |
| API | Breaking change without version | Increment major version |

---

## High Priority Violations

Must be fixed before merge:

| Category | Violation | Remediation |
|----------|-----------|-------------|
| Code | Missing docstrings on public APIs | Add Google-style docstrings |
| Code | Cyclomatic complexity > 10 | Refactor into smaller functions |
| Testing | Flaky test introduced | Fix or remove flaky test |
| Testing | No tests for new code | Add comprehensive tests |
| ML | Golden dataset regression | Investigate prediction changes |
| Performance | N+1 query introduced | Use eager loading |
| API | Missing error responses | Document all error cases |

---

## Non-Blocking Warnings

Should be addressed but won't block:

- Minor style issues (auto-fixable by ruff)
- Documentation improvements
- Optimization opportunities
- Missing example in schema
- Test coverage above threshold but below ideal

---

## Quick Commands

```bash
# Full enforcement (all phases)
/full-enforcement

# Python-only enforcement
/full-enforcement --scope python

# ML-specific enforcement
/full-enforcement --scope ml

# API-specific enforcement
/full-enforcement --scope api

# Frontend-only enforcement
/full-enforcement --scope frontend
```

---

## Integration with CI/CD

This command's checks are mirrored in the CI pipeline:
- All phases run automatically on PR
- Blocking violations fail the build
- Quality report generated as artifact
- Coverage reports uploaded to Codecov

---

## Related Commands

- `/enforce-standards` - Coding standards only
- `/enforce-tests` - Testing requirements only
- `/enforce-qa` - QA gates only
- `/enforce-security` - Security scan only
