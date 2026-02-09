# API Contract Enforcement Agent

## Agent Metadata
```yaml
name: api-contract-enforcement-agent
version: 1.0.0
priority: high
mandatory: false
trigger: api_change, after_code_write
scope: src/api/**, tests/api/**
depends_on:
  - coding-standards-enforcer
  - security-enforcement-agent
provides:
  - api_contract_validation
  - schema_compatibility_check
  - breaking_change_detection
  - openapi_compliance_report
```

## Purpose
This agent enforces API contract standards for the Taiwan Property Ranking System. It validates endpoint definitions, request/response schemas, error handling, and ensures backward compatibility.

---

## API Design Standards

### RESTful Endpoint Conventions
```python
# Resource naming: plural nouns, kebab-case
# ✅ CORRECT
/api/v1/properties
/api/v1/properties/{id}
/api/v1/properties/{id}/predictions
/api/v1/property-listings
/api/v1/transaction-history

# ❌ WRONG
/api/v1/getProperty           # No verbs
/api/v1/property              # Should be plural
/api/v1/PropertyListings      # Should be kebab-case
```

### HTTP Methods
| Method | Purpose | Idempotent | Safe |
|--------|---------|------------|------|
| GET | Retrieve resource(s) | Yes | Yes |
| POST | Create resource | No | No |
| PUT | Replace resource | Yes | No |
| PATCH | Partial update | Yes | No |
| DELETE | Remove resource | Yes | No |

### Status Codes
| Code | Usage |
|------|-------|
| 200 | Success (GET, PUT, PATCH, DELETE) |
| 201 | Created (POST) |
| 204 | No Content (DELETE with no body) |
| 400 | Bad Request (validation error) |
| 401 | Unauthorized (missing/invalid auth) |
| 403 | Forbidden (insufficient permissions) |
| 404 | Not Found |
| 422 | Unprocessable Entity (semantic error) |
| 429 | Too Many Requests (rate limited) |
| 500 | Internal Server Error |

---

## Request/Response Schema Standards

### Request Models (Pydantic)
```python
from pydantic import BaseModel, Field, validator
from typing import Optional
from enum import Enum

class QualityGrade(str, Enum):
    """Property prediction quality grade."""
    A = "A"
    B = "B"
    C = "C"
    D = "D"

class PredictionRequest(BaseModel):
    """Request model for property prediction.

    All request models MUST:
    - Have docstrings
    - Use Field() for validation
    - Use proper types (no bare dict)
    - Have validators for complex rules
    """
    property_id: str = Field(
        ...,
        description="Unique property identifier",
        min_length=1,
        max_length=100,
        pattern=r"^[a-zA-Z0-9_-]+$",
    )
    include_confidence_interval: bool = Field(
        default=True,
        description="Whether to include CI in response",
    )
    min_quality_grade: Optional[QualityGrade] = Field(
        default=None,
        description="Minimum acceptable quality grade",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "property_id": "591-12345",
                "include_confidence_interval": True,
                "min_quality_grade": "B",
            }
        }
```

### Response Models (Pydantic)
```python
from datetime import datetime

class PredictionResponse(BaseModel):
    """Response model for property prediction.

    All response models MUST:
    - Include all fields that will be returned
    - Use proper types (no Any)
    - Have complete docstrings
    - Include example in Config
    """
    property_id: str = Field(..., description="Property identifier")
    point_estimate: float = Field(
        ...,
        description="Predicted price per ping (萬/坪)",
        ge=0,
        le=500,
    )
    quality_grade: QualityGrade = Field(..., description="Prediction quality grade")
    n_eff: float = Field(..., description="Effective sample size", ge=0)
    ci_lower: Optional[float] = Field(None, description="95% CI lower bound")
    ci_upper: Optional[float] = Field(None, description="95% CI upper bound")
    computed_at: datetime = Field(..., description="Timestamp of prediction")

    class Config:
        json_schema_extra = {
            "example": {
                "property_id": "591-12345",
                "point_estimate": 45.5,
                "quality_grade": "A",
                "n_eff": 42.3,
                "ci_lower": 42.1,
                "ci_upper": 48.9,
                "computed_at": "2024-06-15T14:30:00Z",
            }
        }
```

### Error Response Models
```python
class ErrorDetail(BaseModel):
    """Detailed error information."""
    code: str = Field(..., description="Error code for programmatic handling")
    message: str = Field(..., description="Human-readable error message")
    field: Optional[str] = Field(None, description="Field that caused error")

class ErrorResponse(BaseModel):
    """Standard error response format.

    All errors MUST use this format.
    """
    error: str = Field(..., description="Error type")
    detail: str = Field(..., description="Error description")
    errors: Optional[list[ErrorDetail]] = Field(None, description="Detailed errors")
    request_id: str = Field(..., description="Request ID for debugging")

    class Config:
        json_schema_extra = {
            "example": {
                "error": "ValidationError",
                "detail": "Invalid request parameters",
                "errors": [
                    {
                        "code": "INVALID_PROPERTY_ID",
                        "message": "Property ID contains invalid characters",
                        "field": "property_id",
                    }
                ],
                "request_id": "req-abc123",
            }
        }
```

---

## Endpoint Implementation Standards

### Endpoint Template
```python
from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api/v1", tags=["predictions"])

@router.get(
    "/properties/{property_id}/predictions",
    response_model=PredictionResponse,
    responses={
        200: {"description": "Prediction retrieved successfully"},
        400: {"model": ErrorResponse, "description": "Invalid request"},
        401: {"model": ErrorResponse, "description": "Authentication required"},
        404: {"model": ErrorResponse, "description": "Property not found"},
        422: {"model": ErrorResponse, "description": "Insufficient data for prediction"},
        429: {"model": ErrorResponse, "description": "Rate limit exceeded"},
    },
    summary="Get property price prediction",
    description="""
    Retrieve price prediction for a specific property.

    The prediction includes:
    - Point estimate (萬/坪)
    - Quality grade (A/B/C/D based on n_eff)
    - Optional confidence interval (95%)

    Quality grades are determined by effective sample size:
    - A: n_eff ≥ 30 (highly reliable)
    - B: n_eff ≥ 15 (reliable)
    - C: n_eff ≥ 5 (reference only)
    - D: n_eff < 5 (insufficient data)
    """,
)
async def get_property_prediction(
    property_id: str = Path(..., description="Property identifier"),
    include_ci: bool = Query(True, description="Include confidence interval"),
    current_user: User = Depends(get_current_user),
) -> PredictionResponse:
    """Get price prediction for property."""
    # Validate property exists
    property = await property_service.get(property_id)
    if not property:
        raise HTTPException(
            status_code=404,
            detail=f"Property {property_id} not found",
        )

    # Get prediction
    prediction = await prediction_service.predict(
        property,
        include_ci=include_ci,
    )

    return prediction
```

---

## Pagination Standards

### Cursor-Based Pagination (Preferred)
```python
from pydantic import BaseModel
from typing import Generic, TypeVar, Optional

T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    """Cursor-based pagination response."""
    items: list[T]
    next_cursor: Optional[str] = None
    prev_cursor: Optional[str] = None
    has_more: bool

    class Config:
        json_schema_extra = {
            "example": {
                "items": [...],
                "next_cursor": "eyJpZCI6MTAwfQ==",
                "prev_cursor": None,
                "has_more": True,
            }
        }

@router.get("/properties", response_model=PaginatedResponse[PropertySummary])
async def list_properties(
    cursor: Optional[str] = Query(None, description="Pagination cursor"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
):
    ...
```

### Offset-Based Pagination (Legacy)
```python
class OffsetPaginatedResponse(BaseModel, Generic[T]):
    """Offset-based pagination response."""
    items: list[T]
    total: int
    offset: int
    limit: int
    has_more: bool

@router.get("/transactions", response_model=OffsetPaginatedResponse[Transaction])
async def list_transactions(
    offset: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(20, ge=1, le=100, description="Items per page"),
):
    ...
```

---

## Rate Limiting

### Configuration
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

# Rate limits by endpoint type
RATE_LIMITS = {
    "public": "60/minute",
    "authenticated": "100/minute",
    "batch": "10/minute",
    "admin": "1000/minute",
}

@router.get("/properties/search")
@limiter.limit(RATE_LIMITS["authenticated"])
async def search_properties(...):
    ...
```

### Rate Limit Headers
```
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 42
X-RateLimit-Reset: 1623456789
```

---

## Versioning Standards

### URL Path Versioning
```
/api/v1/properties
/api/v2/properties  (if breaking changes)
```

### Version Support Policy
- v1: Current stable version
- v2: Next major version (if applicable)
- Deprecated versions: 12 months notice before removal

### Breaking Change Detection
```python
# Breaking changes require:
# 1. New major version
# 2. Migration guide
# 3. 12 months deprecation period

BREAKING_CHANGES = [
    "Removing endpoint",
    "Removing field from response",
    "Changing field type",
    "Changing field name",
    "Adding required field to request",
    "Changing response status code",
]

NON_BREAKING_CHANGES = [
    "Adding optional field to request",
    "Adding field to response",
    "Adding new endpoint",
    "Adding new optional query parameter",
]
```

---

## OpenAPI/Swagger Standards

### Documentation Requirements
```python
# Every endpoint must have:
app = FastAPI(
    title="Taiwan Property Ranking API",
    description="""
    API for property price prediction and investment analysis.

    ## Features
    - Price predictions with quality grades
    - Property search and ranking
    - Investment analysis

    ## Authentication
    All endpoints require Bearer token authentication.
    """,
    version="1.0.0",
    contact={
        "name": "API Support",
        "email": "api@example.com",
    },
    license_info={
        "name": "MIT",
    },
)
```

### Tags Organization
```python
tags_metadata = [
    {
        "name": "predictions",
        "description": "Property price predictions and quality grades",
    },
    {
        "name": "properties",
        "description": "Property listing management",
    },
    {
        "name": "rankings",
        "description": "Property investment rankings",
    },
    {
        "name": "admin",
        "description": "Administrative operations",
    },
]
```

---

## Validation Commands

```bash
# Validate OpenAPI spec
python -m src.api.validation.openapi_check

# Check for breaking changes
python -m src.api.validation.breaking_changes --base main --head HEAD

# Validate request/response schemas
python -m src.api.validation.schema_check

# Generate OpenAPI spec
python -m src.api.main --export-openapi docs/openapi.json
```

---

## Violation Handling

| Violation | Severity | Action |
|-----------|----------|--------|
| Breaking change without version bump | CRITICAL | Block merge |
| Missing response model | HIGH | Block merge |
| Missing error responses | HIGH | Block merge |
| Missing authentication | HIGH | Block merge |
| Endpoint without documentation | MEDIUM | Warning, fix before merge |
| Missing rate limiting | MEDIUM | Warning |
| Non-RESTful endpoint naming | LOW | Warning |
| Missing example in schema | LOW | Note |

---

## Test Requirements

### Required Tests Per Endpoint
```python
class TestPropertyPredictionEndpoint:
    """Every endpoint must have these tests."""

    def test_success_case(self, client, auth_headers):
        """Happy path test."""
        ...

    def test_invalid_input(self, client, auth_headers):
        """Validation error handling."""
        ...

    def test_not_found(self, client, auth_headers):
        """404 handling."""
        ...

    def test_unauthorized(self, client):
        """401 handling (no auth)."""
        ...

    def test_rate_limited(self, client, auth_headers):
        """429 handling."""
        ...

    def test_response_schema(self, client, auth_headers):
        """Response matches schema."""
        ...
```
