# Taiwan Property Ranking System
# Quality Assurance Framework

**Version**: 1.0.0
**Date**: 2026-02-09
**Status**: Active

---

## Overview

This document defines the Quality Assurance (QA) framework for the Taiwan Property Ranking System, including:
- Definition of Done (DoD)
- Definition of Ready (DoR)
- Phase Gate Review Templates
- Acceptance Test Procedures (ATP)
- Review and Sign-off Protocols

---

## 1. Definition of Done (DoD)

### 1.1 Global DoD (All Items)

Every completed item must satisfy:

**Code Standards**:
- [ ] Code reviewed by at least 1 peer
- [ ] No TODO/FIXME comments without linked issue
- [ ] All functions have docstrings (Python) or JSDoc (TypeScript)
- [ ] No hardcoded secrets or credentials
- [ ] Critical constants use centralized definitions (PING_TO_SQM, WAN, etc.)

**Testing Standards**:
- [ ] Unit tests cover happy path and edge cases
- [ ] Test names follow convention: `test_<function>_<scenario>_<expected>`
- [ ] No flaky tests (run 3x to verify)
- [ ] Mocks/stubs used appropriately

**Documentation Standards**:
- [ ] Public APIs documented
- [ ] Complex logic has inline comments
- [ ] README updated if user-facing changes

**Quality Gates**:
- [ ] Pre-commit hooks pass
- [ ] CI pipeline passes
- [ ] No critical/high security issues

---

### 1.2 API Endpoints DoD

```markdown
## DoD Checklist - API Endpoint

**Endpoint**: `[METHOD] /api/v1/[path]`
**Phase**: [X]
**Developer**: @handle

### Functional Requirements
- [ ] Endpoint returns correct data structure
- [ ] All query parameters validated
- [ ] Proper HTTP status codes (200, 201, 400, 401, 404, 500)
- [ ] Error responses include meaningful messages

### Non-Functional Requirements
- [ ] Pydantic model for request/response
- [ ] Rate limiting configured
- [ ] OpenAPI documentation auto-generated
- [ ] p95 latency < 200ms (read) / < 500ms (write)

### Testing
- [ ] Unit tests for business logic
- [ ] Integration tests with database
- [ ] Edge case handling verified

### Security
- [ ] Input sanitization complete
- [ ] SQL injection prevention verified
- [ ] Authentication/authorization (if required)

### Documentation
- [ ] API documentation in OpenAPI spec
- [ ] Example requests/responses provided
```

---

### 1.3 ML Models DoD

```markdown
## DoD Checklist - ML Model

**Model**: [Model Name]
**Phase**: [X]
**Developer**: @handle

### Data Requirements
- [ ] LvrFilter applied before any data processing
- [ ] No time leakage (prediction_date parameter used)
- [ ] Training/test split respects temporal order
- [ ] Feature set versioned with hash

### Model Quality
- [ ] MAPE < 15% on holdout test set
- [ ] MAE ≤ 10萬/坪 on holdout test set
- [ ] 5-fold OOF predictions for meta-learner
- [ ] Calibration check for confidence intervals

### Quality Grades
- [ ] Grade A: n_eff ≥ 30 (correctly assigned)
- [ ] Grade B: n_eff ≥ 15 (correctly assigned)
- [ ] Grade C: n_eff ≥ 5 (correctly assigned)
- [ ] Grade D: n_eff < 5 (correctly assigned)

### Artifacts
- [ ] Model artifacts serialized with metadata
- [ ] Model version documented
- [ ] Training parameters logged

### Testing
- [ ] Accuracy tests pass
- [ ] Regression tests pass (golden dataset)
- [ ] Cross-validation verified
- [ ] Feature importance stable
```

---

### 1.4 Frontend Components DoD

```markdown
## DoD Checklist - Frontend Component

**Component**: [ComponentName]
**Phase**: [X]
**Developer**: @handle

### Type Safety
- [ ] No `any` types in component or props
- [ ] All props have TypeScript interfaces
- [ ] Strict null checks handled

### Functionality
- [ ] Component renders correctly
- [ ] All interactive elements functional
- [ ] Loading state implemented
- [ ] Error state implemented
- [ ] Empty state implemented

### Accessibility (WCAG 2.1 AA)
- [ ] Keyboard navigation functional
- [ ] Screen reader compatible
- [ ] Color contrast meets AA (4.5:1 text, 3:1 UI)
- [ ] Focus indicators visible

### Responsiveness
- [ ] Works on 320px (mobile)
- [ ] Works on 768px (tablet)
- [ ] Works on 1920px (desktop)

### Testing
- [ ] Unit tests with @testing-library/react
- [ ] Coverage > 70%
- [ ] Visual regression (if applicable)

### Performance
- [ ] No unnecessary re-renders
- [ ] Large lists virtualized
- [ ] Images optimized
```

---

### 1.5 Database Migrations DoD

```markdown
## DoD Checklist - Database Migration

**Migration**: [YYYYMMDD_HHMMSS_description]
**Phase**: [X]
**Developer**: @handle

### Migration Quality
- [ ] UP migration tested and verified
- [ ] DOWN migration tested and verified
- [ ] No data loss during migration
- [ ] Idempotent (can run multiple times safely)

### Schema Changes
- [ ] Required indexes created
- [ ] Foreign keys properly defined
- [ ] Column types appropriate
- [ ] Default values set where needed

### Performance
- [ ] Migration completes < 5 minutes
- [ ] No table locks on large tables
- [ ] Backfill strategy for existing data

### Safety
- [ ] Backup verified before production
- [ ] Rollback procedure documented
- [ ] Tested on copy of production data
```

---

## 2. Definition of Ready (DoR)

### 2.1 User Story DoR

A user story is ready for development when:

**Clarity**:
- [ ] Story follows format: "As a [user], I want [goal] so that [benefit]"
- [ ] Acceptance criteria are specific and testable
- [ ] No ambiguous requirements
- [ ] Edge cases identified and documented

**Dependencies**:
- [ ] All blocking dependencies completed
- [ ] Required data/APIs available
- [ ] Third-party services accessible
- [ ] Design assets provided (if applicable)

**Estimation**:
- [ ] Story sized and estimated
- [ ] Fits within single sprint (≤ 1 week)
- [ ] Implementation approach discussed
- [ ] Risks identified

**Assets**:
- [ ] UI mockups available (if applicable)
- [ ] API contracts defined (if applicable)
- [ ] Test data available
- [ ] Environment configured

---

### 2.2 Phase DoR

A phase is ready to start when:

```markdown
## Phase Readiness Checklist

**Phase**: [X] - [Name]
**Target Start**: YYYY-MM-DD

### Prerequisites
- [ ] Previous phase gate review passed
- [ ] All blocking dependencies resolved
- [ ] Team capacity confirmed
- [ ] Required tools/environments ready

### Documentation
- [ ] User stories refined and estimated
- [ ] Technical design reviewed
- [ ] API contracts agreed
- [ ] Test plan documented

### Resources
- [ ] Team members assigned (DRI identified)
- [ ] External dependencies coordinated
- [ ] Budget/resources approved
- [ ] Stakeholder sign-off obtained
```

---

## 3. Phase Gate Review Templates

### 3.1 Phase Gate Review Checklist

```markdown
## Phase Gate Review

**Phase**: [X] - [Name]
**Review Date**: YYYY-MM-DD
**Reviewers**: [@handle1, @handle2, @handle3]

---

### 1. Deliverables Verification

| Deliverable | Status | Evidence |
|-------------|--------|----------|
| D[X].1: [Description] | ✅/❌/🔄 | [Link to PR/commit] |
| D[X].2: [Description] | ✅/❌/🔄 | [Link to PR/commit] |
| D[X].3: [Description] | ✅/❌/🔄 | [Link to PR/commit] |

**All deliverables complete**: ☐ Yes / ☐ No (explain)

---

### 2. Acceptance Criteria

| Criterion | Target | Actual | Pass |
|-----------|--------|--------|------|
| [Criterion 1] | [Value] | [Value] | ✅/❌ |
| [Criterion 2] | [Value] | [Value] | ✅/❌ |
| [Criterion 3] | [Value] | [Value] | ✅/❌ |

**All acceptance criteria met**: ☐ Yes / ☐ No (explain)

---

### 3. Code Quality Gates

| Check | Status | Notes |
|-------|--------|-------|
| All Python code passes `ruff check` | ☐ | |
| All Python code passes `mypy --strict` | ☐ | |
| All TypeScript code passes `pnpm lint` | ☐ | |
| All TypeScript code passes `pnpm tsc` | ☐ | |
| Test coverage ≥ [X]% | ☐ | Actual: [X]% |
| No critical security issues | ☐ | |

---

### 4. Documentation Gates

| Document | Status | Notes |
|----------|--------|-------|
| API documentation updated | ☐ | |
| README updated (if needed) | ☐ | |
| CLAUDE.md updated (if architecture changed) | ☐ | |
| Code comments adequate | ☐ | |

---

### 5. Testing Gates

| Test Type | Status | Notes |
|-----------|--------|-------|
| Unit tests passing | ☐ | |
| Integration tests passing | ☐ | |
| E2E tests passing (if applicable) | ☐ | |
| Performance benchmarks met | ☐ | |

---

### 6. Risk Assessment

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| [Risk 1] | H/M/L | H/M/L | [Action] |
| [Risk 2] | H/M/L | H/M/L | [Action] |

---

### 7. Technical Debt

| Item | Severity | Remediation Plan | Target Date |
|------|----------|------------------|-------------|
| [Debt item] | H/M/L | [Plan] | YYYY-MM-DD |

---

### 8. Gate Decision

**Decision**: ☐ PASS / ☐ CONDITIONAL PASS / ☐ FAIL

**Conditions/Action Items** (if conditional):
1. [Action item]
2. [Action item]

**Blockers** (if fail):
1. [Blocker]
2. [Blocker]

---

### 9. Approvals

| Role | Name | Signature | Date |
|------|------|-----------|------|
| Tech Lead | | | |
| QA Lead | | | |
| PM | | | |
```

---

### 3.2 MVP Release Gate Checklist

```markdown
## MVP Release Gate Review

**Date**: YYYY-MM-DD
**Version**: v1.0.0

---

### Phase Completion

| Phase | Status | Gate Review Date | Approver |
|-------|--------|------------------|----------|
| Phase 0: Foundation | ✅/❌ | | |
| Phase 1: ML Integration | ✅/❌ | | |
| Phase 2: API Layer | ✅/❌ | | |
| Phase 3: Frontend Integration | ✅/❌ | | |
| Phase 4: Map Visualization | ✅/❌ | | |

---

### Critical Metrics

| Metric | Target | Actual | Pass |
|--------|--------|--------|------|
| ML MAPE | < 15% | | ✅/❌ |
| API p95 Latency | < 200ms | | ✅/❌ |
| Frontend LCP | < 2.5s | | ✅/❌ |
| Test Coverage (Python) | ≥ 80% | | ✅/❌ |
| Test Coverage (Frontend) | ≥ 70% | | ✅/❌ |

---

### Security Checklist

- [ ] Security scan completed (bandit, npm audit)
- [ ] No critical/high vulnerabilities
- [ ] Secrets properly managed (env vars, not in code)
- [ ] Input validation on all user inputs
- [ ] SQL injection prevention verified

---

### Performance Checklist

- [ ] Load tested (100 concurrent users)
- [ ] Map renders 500+ markers smoothly
- [ ] Batch prediction < 5 minutes for 5000 properties
- [ ] Database queries optimized (p95 < 50ms)

---

### Documentation Checklist

- [ ] User documentation complete
- [ ] API documentation complete
- [ ] Deployment guide complete
- [ ] Runbook for common issues

---

### Release Decision

**Decision**: ☐ RELEASE / ☐ CONDITIONAL RELEASE / ☐ HOLD

**Approvals**:
| Role | Name | Signature | Date |
|------|------|-----------|------|
| Tech Lead | | | |
| QA Lead | | | |
| PM | | | |
| Stakeholder | | | |
```

---

## 4. Acceptance Test Procedures (ATP)

### 4.1 ATP Template

```markdown
## Acceptance Test Procedure

**Feature**: [Feature Name]
**Phase**: [X]
**Version**: [X.X.X]
**Test Date**: YYYY-MM-DD
**Tester**: @handle

---

### 1. Test Environment

- [ ] Test database reset to known state
- [ ] Mock services configured
- [ ] Test user accounts created
- [ ] Environment variables set

**Environment Details**:
- Backend URL: [URL]
- Frontend URL: [URL]
- Database: [connection string]

---

### 2. Prerequisites

- [ ] [Prerequisite 1]
- [ ] [Prerequisite 2]
- [ ] [Prerequisite 3]

---

### 3. Test Cases

#### TC-001: [Test Case Title]

| Field | Value |
|-------|-------|
| Priority | P0/P1/P2 |
| Type | Functional/Performance/Security |
| Automated | Yes/No |

**Preconditions**:
- [Precondition 1]
- [Precondition 2]

**Steps**:
1. [Step 1]
2. [Step 2]
3. [Step 3]

**Expected Result**:
- [Expected result 1]
- [Expected result 2]

**Actual Result**:
- [Fill in during test]

**Status**: ✅ Pass / ❌ Fail / ⏭️ Skipped

**Notes**:
- [Any observations]

---

#### TC-002: [Test Case Title]

[Repeat structure for each test case]

---

### 4. Performance Tests

| Test | Metric | Target | Actual | Pass |
|------|--------|--------|--------|------|
| API Response Time | p95 latency | < 200ms | | ✅/❌ |
| Page Load | LCP | < 2.5s | | ✅/❌ |
| Concurrent Users | Throughput | 100 req/s | | ✅/❌ |

---

### 5. Edge Cases Tested

- [ ] Empty data set
- [ ] Maximum values (1000+ properties)
- [ ] Invalid input (negative prices, null values)
- [ ] Concurrent access
- [ ] Network timeout
- [ ] Database connection failure

---

### 6. Test Summary

| Category | Total | Passed | Failed | Skipped |
|----------|-------|--------|--------|---------|
| Functional | | | | |
| Performance | | | | |
| Security | | | | |
| Edge Cases | | | | |
| **Total** | | | | |

**Pass Rate**: [X]%

---

### 7. Issues Found

| Issue ID | Description | Severity | Status |
|----------|-------------|----------|--------|
| [Link] | [Description] | Critical/High/Medium/Low | Open/Fixed |

---

### 8. Sign-off

**Test Result**: ☐ PASS / ☐ FAIL

**Signatures**:
| Role | Name | Signature | Date |
|------|------|-----------|------|
| Tester | | | |
| Developer | | | |
| QA Lead | | | |
```

---

### 4.2 ML Model ATP

```markdown
## Acceptance Test Procedure - ML Model

**Model**: [Model Name]
**Version**: [X.X.X]
**Test Date**: YYYY-MM-DD
**Tester**: @handle

---

### 1. Data Validation

| Check | Status | Notes |
|-------|--------|-------|
| LvrFilter applied | ☐ | |
| No time leakage | ☐ | |
| Training data size | ☐ | [N] samples |
| Test data size | ☐ | [N] samples |
| Temporal split correct | ☐ | Train: [date], Test: [date] |

---

### 2. Accuracy Metrics

| Metric | Target | Actual | Pass |
|--------|--------|--------|------|
| MAPE | < 15% | | ✅/❌ |
| MAE | ≤ 10萬/坪 | | ✅/❌ |
| RMSE | [TBD] | | ✅/❌ |
| R² | > 0.8 | | ✅/❌ |

---

### 3. Scope Predictions

| Scope | Valid | Quality Distribution |
|-------|-------|---------------------|
| ML_ENSEMBLE | ☐ | A: [X]%, B: [X]%, C: [X]%, D: [X]% |
| COMMUNITY | ☐ | A: [X]%, B: [X]%, C: [X]%, D: [X]% |
| RADIUS_100M | ☐ | A: [X]%, B: [X]%, C: [X]%, D: [X]% |
| RADIUS_300M | ☐ | A: [X]%, B: [X]%, C: [X]%, D: [X]% |
| RADIUS_500M | ☐ | A: [X]%, B: [X]%, C: [X]%, D: [X]% |
| ROAD_SECTION | ☐ | A: [X]%, B: [X]%, C: [X]%, D: [X]% |

---

### 4. Confidence Interval Calibration

| CI Level | Expected Coverage | Actual Coverage | Pass |
|----------|-------------------|-----------------|------|
| 80% | 80% ± 3% | | ✅/❌ |
| 90% | 90% ± 3% | | ✅/❌ |

---

### 5. Golden Dataset Regression

| Property ID | Expected Price | Actual Price | Deviation | Pass |
|-------------|----------------|--------------|-----------|------|
| [ID 1] | [X] 萬/坪 | [X] 萬/坪 | [X]% | ✅/❌ |
| [ID 2] | [X] 萬/坪 | [X] 萬/坪 | [X]% | ✅/❌ |
| [ID 3] | [X] 萬/坪 | [X] 萬/坪 | [X]% | ✅/❌ |

---

### 6. Performance

| Metric | Target | Actual | Pass |
|--------|--------|--------|------|
| Batch prediction (5000) | < 5 min | | ✅/❌ |
| Single prediction | < 100ms | | ✅/❌ |
| Memory usage | < 2GB | | ✅/❌ |

---

### 7. Sign-off

**ML Model Acceptance**: ☐ PASS / ☐ FAIL

| Role | Name | Signature | Date |
|------|------|-----------|------|
| ML Engineer | | | |
| Tech Lead | | | |
```

---

## 5. Review and Sign-off Protocols

### 5.1 Code Review Matrix

| Change Type | Required Reviewers | Approval Authority |
|-------------|-------------------|-------------------|
| Bug fix (minor) | 1 peer | Peer |
| Bug fix (critical) | 1 peer + Tech Lead | Tech Lead |
| New feature | 1 peer + Tech Lead | Tech Lead |
| Architecture change | 2 peers + Tech Lead | ADR + Tech Lead |
| ML model change | ML peer + Tech Lead | ML Lead |
| Security change | Security + Tech Lead | Security Lead |
| Database migration | DBA + Tech Lead | Tech Lead |

### 5.2 Escalation Path

```
Level 1: Self-Resolution (0-4 hours)
  └─► Developer attempts to resolve independently

Level 2: Peer Consultation (4-8 hours)
  └─► Consult with team member or pair program

Level 3: Tech Lead Escalation (8-24 hours)
  └─► Tech Lead involvement for technical decisions
  └─► Document decision in ADR if architectural impact

Level 4: Cross-Team/Stakeholder (24-48 hours)
  └─► PM notification for timeline impact
  └─► Stakeholder involvement for requirement changes

Level 5: Emergency (Immediate)
  └─► Production issues, security vulnerabilities
  └─► Direct escalation to Tech Lead + PM
  └─► Incident report required
```

### 5.3 Sign-off Matrix

| Artifact | Reviewer 1 | Reviewer 2 | Final Approver |
|----------|------------|------------|----------------|
| Code PR | Peer Dev | Tech Lead (if significant) | Tech Lead |
| API Design | Backend Lead | Frontend Lead | Tech Lead |
| ML Model | ML Eng 2 | Data Scientist | ML Lead |
| UI Component | Frontend Lead | UX Designer | Tech Lead |
| Database Migration | DBA/DevOps | Backend Lead | Tech Lead |
| Security Change | Security Eng | Tech Lead | Security Lead |
| Phase Gate | QA Lead | Tech Lead | PM |
| MVP Release | All Leads | PM | Stakeholder |

---

## 6. Defect Management

### 6.1 Severity Classification

| Severity | Definition | Examples |
|----------|------------|----------|
| **Critical** | System down, data loss, security breach | Database corruption, authentication bypass |
| **High** | Major feature broken, no workaround | ML predictions fail, API returns errors |
| **Medium** | Feature degraded, workaround exists | Slow performance, UI glitch |
| **Low** | Minor issue, cosmetic | Typo, alignment issue |

### 6.2 SLA by Severity

| Severity | Response Time | Resolution Time |
|----------|---------------|-----------------|
| Critical | 1 hour | 4 hours |
| High | 4 hours | 24 hours |
| Medium | 24 hours | 1 week |
| Low | 1 week | Next sprint |

### 6.3 Bug Report Template

```markdown
## Bug Report

**ID**: BUG-[XXX]
**Title**: [Short description]
**Reporter**: @handle
**Date**: YYYY-MM-DD
**Severity**: Critical/High/Medium/Low

### Environment
- OS: [e.g., Windows 11]
- Browser: [e.g., Chrome 120]
- Version: [e.g., v1.0.0]

### Steps to Reproduce
1. [Step 1]
2. [Step 2]
3. [Step 3]

### Expected Behavior
[What should happen]

### Actual Behavior
[What actually happens]

### Screenshots/Logs
[Attach evidence]

### Impact
[Who is affected, business impact]

### Workaround
[If any]
```

---

## 7. Metrics and Reporting

### 7.1 Quality Metrics Dashboard

| Metric | Target | Formula | Frequency |
|--------|--------|---------|-----------|
| Defect Density | < 5/KLOC | Defects / KLOC | Weekly |
| Escape Rate | < 10% | Prod bugs / Total bugs | Per Release |
| Test Coverage (Python) | ≥ 80% | Covered lines / Total lines | Per Commit |
| Test Coverage (Frontend) | ≥ 70% | Covered lines / Total lines | Per Commit |
| MTTR (Mean Time to Resolve) | < 2 days (High) | Avg resolution time | Weekly |
| Bug Reopen Rate | < 5% | Reopened / Closed | Weekly |
| Phase Gate Pass Rate | 100% | Passed / Attempted | Per Phase |

### 7.2 Quality Report Template

```markdown
## Weekly Quality Report

**Week**: YYYY-WW
**Author**: @handle
**Date**: YYYY-MM-DD

### Summary
[High-level summary of quality status]

### Metrics

| Metric | Target | Actual | Trend | Status |
|--------|--------|--------|-------|--------|
| Test Coverage (Python) | 80% | | ↑/↓/→ | ✅/⚠️/❌ |
| Test Coverage (Frontend) | 70% | | ↑/↓/→ | ✅/⚠️/❌ |
| Open Critical Bugs | 0 | | ↑/↓/→ | ✅/⚠️/❌ |
| Open High Bugs | < 5 | | ↑/↓/→ | ✅/⚠️/❌ |

### Testing Activity

| Test Type | Run | Passed | Failed | Skipped |
|-----------|-----|--------|--------|---------|
| Unit | | | | |
| Integration | | | | |
| E2E | | | | |

### Issues

**New Issues**:
- [Issue 1]
- [Issue 2]

**Resolved Issues**:
- [Issue 1]
- [Issue 2]

### Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| [Risk 1] | | |

### Action Items

- [ ] [Action 1] - @owner - Due: YYYY-MM-DD
- [ ] [Action 2] - @owner - Due: YYYY-MM-DD
```

---

## 8. Continuous Improvement

### 8.1 Retrospective Template

```markdown
## Phase Retrospective

**Phase**: [X] - [Name]
**Date**: YYYY-MM-DD
**Participants**: [@handle1, @handle2, ...]

### What Went Well
- [Item 1]
- [Item 2]

### What Could Be Improved
- [Item 1]
- [Item 2]

### Action Items
| Action | Owner | Due Date | Status |
|--------|-------|----------|--------|
| [Action 1] | @handle | YYYY-MM-DD | Open |
| [Action 2] | @handle | YYYY-MM-DD | Open |

### Lessons Learned
- [Lesson 1]
- [Lesson 2]
```

### 8.2 Process Improvement Cycle

```
      ┌─────────────────┐
      │     PLAN        │
      │ Identify issues │
      │ Define metrics  │
      └────────┬────────┘
               │
      ┌────────▼────────┐
      │      DO         │
      │ Implement       │
      │ changes         │
      └────────┬────────┘
               │
      ┌────────▼────────┐
      │     CHECK       │
      │ Measure results │
      │ Compare to goals│
      └────────┬────────┘
               │
      ┌────────▼────────┐
      │      ACT        │
      │ Standardize or  │
      │ adjust approach │
      └────────┬────────┘
               │
               └──────────► (Repeat)
```

---

*Last Updated: 2026-02-09*
