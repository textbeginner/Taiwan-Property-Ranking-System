# /enforce-qa

Invoke the qa-gate-enforcer agent to validate all QA gates before commit.

## Usage
Run this command before any commit or code acceptance.

## Actions
1. Read and apply `.claude/agents/qa-gate-enforcer.md`
2. Run full DoD checklist
3. Execute pre-commit hooks
4. Verify all quality gates pass

## Definition of Done Checklist
### Code Standards
- [ ] Code reviewed
- [ ] All public APIs have docstrings
- [ ] No hardcoded secrets
- [ ] Critical constants correct

### Testing
- [ ] Coverage thresholds met
- [ ] Test naming follows convention
- [ ] No flaky tests

### Documentation
- [ ] API documentation updated
- [ ] Complex logic commented
- [ ] README updated if needed

### Quality Gates
- [ ] Pre-commit hooks pass
- [ ] CI pipeline green
- [ ] No security vulnerabilities

## Quick Validation
```bash
pre-commit run --all-files
pytest --cov --cov-fail-under=80
mypy --strict src/
bandit -r src/ -ll
detect-secrets scan
```
