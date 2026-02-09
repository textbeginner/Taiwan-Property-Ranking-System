# /enforce-standards

Invoke the coding-standards-enforcer agent to validate code against all project standards.

## Usage
Run this command before writing or modifying any code.

## Actions
1. Read and apply `.claude/agents/coding-standards-enforcer.md`
2. Verify target file's existing patterns
3. Prepare compliant code structure
4. Check all critical constants from CLAUDE.md

## Enforcement Checklist
- [ ] Type hints for all public APIs
- [ ] Google-style docstrings
- [ ] Import ordering: stdlib → third-party → local
- [ ] Cyclomatic complexity < 10
- [ ] Max 7 arguments per function
- [ ] File length < 500 lines
- [ ] No hardcoded secrets
- [ ] Project constants used correctly (PING_TO_SQM, WAN, etc.)

## Quick Validation
```bash
ruff check --fix .
mypy --strict src/
bandit -r src/ -ll
```
