# /enforce-api

Run API contract enforcement checks.

## Usage
```
/enforce-api [--check-breaking] [--validate-schemas] [--openapi]
```

## API Contract Checks

### 1. OpenAPI Spec Validation
```bash
# Validate OpenAPI spec
python -m src.api.validation.openapi_check

# Generate spec
python -m src.api.main --export-openapi docs/openapi.json
```

### 2. Breaking Change Detection
```bash
# Check for breaking changes against main
python -m src.api.validation.breaking_changes --base main --head HEAD
```

Breaking changes require:
- Major version increment
- Migration guide
- 12 months deprecation notice

### 3. Request/Response Schema Validation
- [ ] All endpoints have Pydantic response models
- [ ] All request bodies validated
- [ ] Error responses properly documented
- [ ] Examples included in schemas

### 4. Endpoint Standards
- [ ] RESTful naming (plural nouns, kebab-case)
- [ ] Proper HTTP methods used
- [ ] Standard status codes
- [ ] Pagination for list endpoints

### 5. Security Requirements
- [ ] Authentication on all endpoints
- [ ] Authorization checks present
- [ ] Rate limiting configured
- [ ] Input validation complete

---

## Endpoint Checklist

For each new/modified endpoint:

```markdown
## Endpoint: GET /properties/{id}/predictions

### Implementation
- [ ] Response model defined (PredictionResponse)
- [ ] Request validation (path params, query params)
- [ ] Error responses documented (400, 401, 404, 422)
- [ ] Authentication applied (@Depends(get_current_user))
- [ ] Rate limiting applied (@limiter.limit)

### Documentation
- [ ] Summary provided
- [ ] Description complete
- [ ] Examples in schema
- [ ] OpenAPI tags assigned

### Testing
- [ ] Happy path test (200)
- [ ] Validation error test (400/422)
- [ ] Auth test (401)
- [ ] Not found test (404)
- [ ] Rate limit test (429)
- [ ] Schema validation test
```

---

## Quick Commands

```bash
# Full API validation
python -m src.api.validation.full_check

# Breaking changes only
python -m src.api.validation.breaking_changes --base main

# OpenAPI generation
python -m src.api.main --export-openapi docs/openapi.json

# API tests
pytest tests/api -v --cov=src/api --cov-fail-under=85
```

---

## Blocking Violations

- Breaking change without version bump (CRITICAL)
- Missing response model (HIGH)
- Missing error responses (HIGH)
- Missing authentication (HIGH)
- Endpoint without documentation (MEDIUM)

---

## Status Code Reference

| Code | Usage |
|------|-------|
| 200 | Success (GET, PUT, PATCH) |
| 201 | Created (POST) |
| 204 | No Content (DELETE) |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 422 | Unprocessable Entity |
| 429 | Rate Limited |
| 500 | Server Error |

---

## Agent Reference
This command invokes: `api-contract-enforcement-agent`
