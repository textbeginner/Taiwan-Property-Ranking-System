# /enforce-tests

Invoke the testing-requirements-enforcer agent to validate test coverage and quality.

## Usage
Run this command after writing or modifying any code.

## Actions
1. Read and apply `.claude/agents/testing-requirements-enforcer.md`
2. Verify tests exist for new code
3. Check coverage thresholds
4. Validate test quality standards

## Coverage Requirements
| Component | Line | Branch | Function |
|-----------|------|--------|----------|
| Python Overall | ≥80% | ≥75% | ≥80% |
| Python ML | ≥85% | ≥80% | ≥90% |
| Python Dedup | ≥90% | ≥85% | ≥90% |
| TypeScript Overall | ≥70% | ≥65% | ≥70% |
| TypeScript Stores | ≥80% | ≥75% | ≥85% |

## Test Quality Checklist
- [ ] Unit tests for new functions
- [ ] Test naming: `test_<unit>_<scenario>_<expected>`
- [ ] Given-When-Then structure
- [ ] Edge cases covered
- [ ] No flaky tests
- [ ] Deterministic results

## Quick Validation
```bash
pytest --cov=src --cov-fail-under=80 -v
cd frontend && npm run test -- --coverage
```
