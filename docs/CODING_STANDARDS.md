# Taiwan Property Ranking System
# Coding and Development Standards

**Version**: 1.0.0
**Date**: 2026-02-09
**Status**: Active

---

## Overview

This document establishes comprehensive coding standards for the Taiwan Property Ranking System, covering both **Hard Standards** (automated enforcement) and **Soft Standards** (code review enforcement).

---

## Part 1: Hard Standards (Automated Enforcement)

Hard standards are enforced automatically through pre-commit hooks, CI/CD pipeline, and IDE integration.

### 1.1 Python Standards

#### 1.1.1 Type Hints Requirements

**Rule**: All public APIs must have complete type annotations.

```python
# REQUIRED for all public functions/methods
def calculate_price_diff(
    asking_price: float,
    predicted_price: float,
) -> float:
    """Calculate price difference percentage."""
    if predicted_price == 0:
        return 0.0
    return ((asking_price - predicted_price) / predicted_price) * 100

# REQUIRED for class definitions
class PropertyFingerprint:
    address: str
    area_ping: float
    floor: int
    total_floors: int

    def __init__(
        self,
        address: str,
        area_ping: float,
        floor: int,
        total_floors: int
    ) -> None:
        self.address = address
        self.area_ping = area_ping
        self.floor = floor
        self.total_floors = total_floors
```

**Enforcement**: mypy --strict

#### 1.1.2 Docstring Requirements (Google Style)

**Rule**: All public modules, classes, functions, and methods must have Google-style docstrings.

```python
def get_urgency_tier(days_on_market: int) -> str:
    """Determine urgency tier based on days on market.

    Args:
        days_on_market: Number of days the property has been listed.

    Returns:
        Urgency tier string: 'fresh', 'normal', 'aging', 'stale', or 'very_stale'.

    Raises:
        ValueError: If days_on_market is negative.

    Example:
        >>> get_urgency_tier(5)
        'fresh'
        >>> get_urgency_tier(45)
        'aging'
    """
    if days_on_market < 0:
        raise ValueError("days_on_market cannot be negative")
    if days_on_market < 7:
        return 'fresh'
    if days_on_market < 30:
        return 'normal'
    if days_on_market < 60:
        return 'aging'
    if days_on_market < 90:
        return 'stale'
    return 'very_stale'
```

**Enforcement**: pydocstyle with Google convention

#### 1.1.3 Import Ordering

**Rule**: Imports must follow standard ordering: stdlib, third-party, local.

```python
# Standard library
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any

# Third-party
import pandas as pd
import numpy as np
from sqlalchemy import Column, Integer, String
from pydantic import BaseModel, Field

# Local imports
from src.database.models import Property
from src.utils.constants import PING_TO_SQM, WAN
```

**Enforcement**: ruff (isort rules)

#### 1.1.4 Complexity Limits

| Metric | Limit | Enforcement |
|--------|-------|-------------|
| Cyclomatic Complexity | < 10 per function | ruff (mccabe) |
| Max Arguments | ≤ 7 per function | ruff (pylint) |
| Max Branches | ≤ 12 per function | ruff (pylint) |
| Max Statements | ≤ 50 per function | ruff (pylint) |
| File Length | < 500 lines | custom hook |

#### 1.1.5 Test Coverage Thresholds

| Component | Minimum Coverage |
|-----------|-----------------|
| Python Overall | 80% |
| Python ML Core | 85% |
| Python Deduplication | 90% |

**Enforcement**: pytest-cov --fail-under

### 1.2 TypeScript Standards

#### 1.2.1 No `any` Types

**Rule**: The `any` type is forbidden. Use `unknown` with type guards.

```typescript
// BAD - Forbidden
function processData(data: any): void { }

// GOOD - Use unknown with type guards
function processData(data: unknown): void {
  if (isProperty(data)) {
    // data is now typed as Property
  }
}

function isProperty(value: unknown): value is Property {
  return (
    typeof value === 'object' &&
    value !== null &&
    'id' in value &&
    'askingPriceWan' in value
  );
}
```

**Enforcement**: ESLint @typescript-eslint/no-explicit-any

#### 1.2.2 Strict TypeScript Configuration

Required compiler options:

```json
{
  "compilerOptions": {
    "strict": true,
    "strictNullChecks": true,
    "strictFunctionTypes": true,
    "strictBindCallApply": true,
    "strictPropertyInitialization": true,
    "noImplicitAny": true,
    "noImplicitThis": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "noUncheckedIndexedAccess": true,
    "noImplicitReturns": true
  }
}
```

#### 1.2.3 Interface vs Type

**Rule**: Use `interface` for object shapes, `type` for unions/primitives.

```typescript
// GOOD - Interface for object shapes
interface Property {
  id: string;
  askingPriceWan: number;
  predictedPriceWan: number;
  district: string;
}

// GOOD - Type for unions
type UrgencyTier = 'fresh' | 'normal' | 'aging' | 'stale' | 'very_stale';

// GOOD - Type for primitives
type PropertyId = string;
```

**Enforcement**: ESLint @typescript-eslint/consistent-type-definitions

#### 1.2.4 Frontend Coverage Thresholds

| Component | Minimum Coverage |
|-----------|-----------------|
| TypeScript Overall | 70% |
| TypeScript Stores | 80% |
| TypeScript Utilities | 85% |

**Enforcement**: vitest --coverage

### 1.3 Security Standards

#### 1.3.1 No Hardcoded Secrets

**Rule**: No API keys, passwords, or secrets in code.

```python
# BAD - Hardcoded secret
API_KEY = "sk-1234567890abcdef"

# GOOD - Environment variable
import os
API_KEY = os.environ.get("API_KEY")

# GOOD - Configuration file (not committed)
from src.config import settings
API_KEY = settings.api_key
```

**Enforcement**: detect-secrets pre-commit hook

#### 1.3.2 Input Validation

**Python (Pydantic)**:

```python
from pydantic import BaseModel, Field, validator

class PropertyFilter(BaseModel):
    """Validated property filter parameters."""

    district: Optional[str] = Field(None, pattern=r'^[\u4e00-\u9fa5]+區$')
    min_price: Optional[float] = Field(None, ge=0, le=100000)
    max_price: Optional[float] = Field(None, ge=0, le=100000)
    min_area: Optional[float] = Field(None, ge=0, le=1000)
    max_area: Optional[float] = Field(None, ge=0, le=1000)

    @validator('max_price')
    def max_price_greater_than_min(cls, v, values):
        if v is not None and values.get('min_price') is not None:
            if v < values['min_price']:
                raise ValueError('max_price must be >= min_price')
        return v
```

**TypeScript (Zod)**:

```typescript
import { z } from 'zod'

export const PropertyFilterSchema = z.object({
  districts: z.array(z.string()).default([]),
  priceRange: z.object({
    min: z.number().min(0).max(100000).nullable(),
    max: z.number().min(0).max(100000).nullable(),
  }),
  areaRange: z.object({
    min: z.number().min(0).max(1000).nullable(),
    max: z.number().min(0).max(1000).nullable(),
  }),
})

export type PropertyFilter = z.infer<typeof PropertyFilterSchema>
```

#### 1.3.3 SQL Injection Prevention

**Rule**: Always use parameterized queries with SQLAlchemy ORM.

```python
# BAD - SQL injection vulnerable
def search_properties_bad(district: str):
    query = f"SELECT * FROM properties WHERE district = '{district}'"
    return session.execute(text(query))

# GOOD - ORM query
def search_properties_good(district: str):
    stmt = select(Property).where(Property.district == district)
    return session.execute(stmt).scalars().all()

# GOOD - Parameterized raw SQL (if ORM not possible)
def search_properties_raw(district: str):
    query = text("SELECT * FROM properties WHERE district = :district")
    return session.execute(query, {"district": district})
```

**Enforcement**: bandit security scan

#### 1.3.4 XSS Prevention

**Rule**: Never use dangerouslySetInnerHTML without sanitization.

```typescript
// BAD - XSS vulnerable
function PropertyTitle({ title }: { title: string }) {
  return <div dangerouslySetInnerHTML={{ __html: title }} />
}

// GOOD - Automatic escaping
function PropertyTitle({ title }: { title: string }) {
  return <div>{title}</div>
}

// GOOD - If HTML needed, sanitize first
import DOMPurify from 'dompurify'

function PropertyDescription({ html }: { html: string }) {
  const sanitized = DOMPurify.sanitize(html, {
    ALLOWED_TAGS: ['b', 'i', 'em', 'strong', 'br'],
    ALLOWED_ATTR: [],
  })
  return <div dangerouslySetInnerHTML={{ __html: sanitized }} />
}
```

**Enforcement**: ESLint react/no-danger

### 1.4 Database Standards

#### 1.4.1 Migration Naming Convention

**Pattern**: `YYYYMMDD_HHMMSS_descriptive_name.py`

```
migrations/
  20250209_143022_create_properties_table.py
  20250209_153045_add_price_prediction_columns.py
  20250210_091532_create_canonical_properties_table.py
```

**Enforcement**: custom pre-commit hook

#### 1.4.2 Index Requirements

**Rule**: Every foreign key must have a corresponding index.

```python
class Listing(Base):
    __tablename__ = 'listings'

    id = Column(Integer, primary_key=True)
    property_id = Column(Integer, ForeignKey('properties.id'), nullable=False, index=True)
    source_platform = Column(String(50), nullable=False, index=True)
    district = Column(String(20), nullable=False, index=True)

    # Composite index for common queries
    __table_args__ = (
        Index('ix_listings_district_created', 'district', 'created_at'),
    )
```

#### 1.4.3 Foreign Key Naming

**Pattern**: `{referenced_table}_id`

```python
# Correct
property_id = Column(Integer, ForeignKey('properties.id'))
listing_id = Column(Integer, ForeignKey('listings.id'))
canonical_property_id = Column(Integer, ForeignKey('canonical_properties.id'))

# Incorrect
prop_id = Column(Integer, ForeignKey('properties.id'))  # WRONG
property = Column(Integer, ForeignKey('properties.id'))  # WRONG
```

---

## Part 2: Soft Standards (Code Review Enforced)

Soft standards are enforced through code review. Reviewers should verify compliance before approving PRs.

### 2.1 Code Organization

#### 2.1.1 Single Responsibility Principle (SRP)

Each module, class, and function should have one clear purpose.

```python
# BAD - Multiple responsibilities
class PropertyService:
    def fetch_from_591(self): ...
    def parse_html(self): ...
    def save_to_db(self): ...
    def calculate_price(self): ...
    def send_notification(self): ...

# GOOD - Single responsibility
class Scraper591:
    """Fetches listings from 591.com.tw"""
    def fetch_listings(self, filters: PropertyFilter) -> list[RawListing]: ...

class PropertyParser:
    """Parses raw HTML into structured data"""
    def parse(self, html: str) -> PropertyData: ...

class PropertyRepository:
    """Persists property data to database"""
    def save(self, property: Property) -> None: ...

class PriceCalculator:
    """Calculates price predictions"""
    def predict(self, property: Property) -> PricePrediction: ...
```

#### 2.1.2 DRY (Don't Repeat Yourself)

**Guideline**: If you write similar code 3+ times, extract to a shared utility.

```python
# BAD - Repeated logic
def get_urgency_from_listing(listing):
    days = (datetime.now() - listing.first_seen).days
    if days < 7: return 'fresh'
    if days < 30: return 'normal'
    # ...

def get_urgency_from_property(property):
    days = property.days_on_market
    if days < 7: return 'fresh'
    if days < 30: return 'normal'
    # ...

# GOOD - Shared utility
def get_urgency_tier(days_on_market: int) -> UrgencyTier:
    """Shared urgency calculation."""
    if days_on_market < 7: return UrgencyTier.FRESH
    if days_on_market < 30: return UrgencyTier.NORMAL
    if days_on_market < 60: return UrgencyTier.AGING
    if days_on_market < 90: return UrgencyTier.STALE
    return UrgencyTier.VERY_STALE
```

#### 2.1.3 KISS (Keep It Simple, Stupid)

**Guideline**: Prefer straightforward solutions over clever ones.

```typescript
// BAD - Overly clever
const getActiveFilters = (filters: FilterState) =>
  Object.entries(filters)
    .filter(([_, v]) => Array.isArray(v) ? v.length > 0 : v !== null)
    .reduce((acc, [k, v]) => ({ ...acc, [k]: v }), {})

// GOOD - Clear and readable
function getActiveFilters(filters: FilterState): Partial<FilterState> {
  const active: Partial<FilterState> = {}

  if (filters.districts.length > 0) {
    active.districts = filters.districts
  }
  if (filters.priceRange.min !== null || filters.priceRange.max !== null) {
    active.priceRange = filters.priceRange
  }
  // ... explicit checks for each filter

  return active
}
```

### 2.2 Naming Conventions

#### Python

| Type | Convention | Example |
|------|------------|---------|
| Classes | PascalCase | `PropertyFingerprint` |
| Functions/Variables | snake_case | `calculate_price_diff` |
| Constants | UPPER_SNAKE_CASE | `PING_TO_SQM` |
| Private | _leading_underscore | `_internal_helper` |
| Module | snake_case | `property_service.py` |

#### TypeScript

| Type | Convention | Example |
|------|------------|---------|
| Components | PascalCase | `PropertyCard` |
| Functions/Variables | camelCase | `calculatePriceDiff` |
| Constants | UPPER_SNAKE_CASE | `PING_TO_SQM` |
| Interfaces | PascalCase | `Property` |
| Types | PascalCase | `UrgencyTier` |
| Files (Components) | PascalCase.tsx | `PropertyCard.tsx` |
| Files (Utilities) | camelCase.ts | `utils.ts` |

### 2.3 Documentation Standards

#### 2.3.1 When to Comment

**DO comment**:
- Complex algorithms or business logic
- Non-obvious workarounds
- Taiwan-specific domain knowledge
- Why something is done (not what)

**DON'T comment**:
- Self-explanatory code
- What the code does (should be clear from names)
- Obvious type annotations

```python
# BAD - Obvious comment
# Loop through properties
for property in properties:
    ...

# GOOD - Explains WHY
# Taiwan standard: Include parking in total price, not deduct
# Reference: 內政部實價登錄規範
price_per_ping = total_price / building_area

# GOOD - Domain knowledge
# 民國 → 西元: ROC year 114 = 2025 AD
western_year = roc_year + 1911
```

#### 2.3.2 API Documentation

Use OpenAPI/Swagger for REST APIs:

```python
from fastapi import FastAPI, Query
from pydantic import BaseModel

class PropertyResponse(BaseModel):
    """Property data response model."""
    id: str
    title: str
    asking_price_wan: float
    predicted_price_wan: float

    class Config:
        json_schema_extra = {
            "example": {
                "id": "591-12345",
                "title": "桃園區中正路三房",
                "asking_price_wan": 1200,
                "predicted_price_wan": 1150,
            }
        }

@app.get("/properties", response_model=list[PropertyResponse])
async def list_properties(
    district: str = Query(None, description="Filter by district (e.g., 桃園區)"),
    min_price: float = Query(None, ge=0, description="Minimum price in 萬"),
):
    """
    List properties with optional filters.

    Returns a list of properties matching the specified criteria.
    """
    ...
```

### 2.4 Testing Philosophy

#### 2.4.1 Test Naming Convention

**Pattern**: `test_<unit>_<scenario>_<expected_result>`

```python
# Python
def test_get_urgency_tier_fresh_when_less_than_7_days():
    assert get_urgency_tier(5) == UrgencyTier.FRESH

def test_calculate_price_diff_returns_zero_when_predicted_is_zero():
    assert calculate_price_diff(1000, 0) == 0

def test_property_fingerprint_matches_identical_properties():
    ...
```

```typescript
// TypeScript
describe('getUrgencyTier', () => {
  it('returns fresh when days on market is less than 7', () => {
    expect(getUrgencyTier(5)).toBe('fresh')
  })

  it('returns stale when days on market is between 60 and 90', () => {
    expect(getUrgencyTier(75)).toBe('stale')
  })
})
```

#### 2.4.2 Given-When-Then Structure

```python
def test_property_filtering_by_district():
    # Given: Properties from different districts
    properties = [
        Property(id="1", district="桃園區", ...),
        Property(id="2", district="中壢區", ...),
        Property(id="3", district="桃園區", ...),
    ]
    filter_state = FilterState(districts=["桃園區"])

    # When: Applying the filter
    filtered = apply_filters(properties, filter_state)

    # Then: Only 桃園區 properties returned
    assert len(filtered) == 2
    assert all(p.district == "桃園區" for p in filtered)
```

#### 2.4.3 Mock Usage Guidelines

**When to mock**:
- External APIs (591.com.tw, geocoding)
- Database connections in unit tests
- Time-dependent operations
- Random number generation

**When NOT to mock**:
- Simple utility functions
- Data transformations
- Pure business logic

### 2.5 Architecture Standards

#### 2.5.1 Layer Separation

```
┌─────────────────────────────────────────────────┐
│  Presentation Layer (React Frontend)            │
│  - Components, Hooks, Stores                    │
└────────────────────┬────────────────────────────┘
                     │ HTTP/REST
┌────────────────────┴────────────────────────────┐
│  API Layer (FastAPI)                            │
│  - Routes, Request Validation, Response DTOs    │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────┐
│  Service Layer                                  │
│  - Business Logic, Use Cases, Orchestration     │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────┐
│  Domain Layer                                   │
│  - Entities, Value Objects, Domain Services     │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────┴────────────────────────────┐
│  Infrastructure Layer                           │
│  - Repositories, External APIs, Database        │
└─────────────────────────────────────────────────┘
```

#### 2.5.2 Error Handling Patterns

**Python**:

```python
# Domain-specific exceptions
class PropertyError(Exception):
    """Base exception for property-related errors."""
    pass

class PropertyNotFoundError(PropertyError):
    def __init__(self, property_id: str):
        self.property_id = property_id
        super().__init__(f"Property not found: {property_id}")

class PredictionError(PropertyError):
    def __init__(self, property_id: str, reason: str):
        self.property_id = property_id
        self.reason = reason
        super().__init__(f"Failed to predict for {property_id}: {reason}")

# API error handling
from fastapi import HTTPException, status

@app.get("/properties/{property_id}")
async def get_property(property_id: str):
    try:
        return property_service.get_property(property_id)
    except PropertyNotFoundError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
```

**TypeScript**:

```typescript
// Custom error types
class ApiError extends Error {
  constructor(
    message: string,
    public statusCode: number,
    public code: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

// Error handling in hooks
function useProperty(id: string) {
  return useQuery({
    queryKey: ['property', id],
    queryFn: () => fetchProperty(id),
    retry: (failureCount, error) => {
      if (error instanceof ApiError && error.statusCode === 404) {
        return false // Don't retry 404s
      }
      return failureCount < 3
    },
  })
}
```

---

## Part 3: Taiwan Property-Specific Standards

### 3.1 Critical Constants

These values must be consistent across all code:

```python
# Unit conversions
PING_TO_SQM = 3.30579      # 1坪 = 3.30579 m²
WAN = 10000                 # 1萬 = 10,000 TWD

# Price calculation (Taiwan standard - NO parking deduction)
price_per_ping = (total_price / WAN) / (building_area / PING_TO_SQM)

# Quality grades (n_eff thresholds)
QUALITY_A = 30  # n_eff >= 30 - Highly reliable
QUALITY_B = 15  # n_eff >= 15 - Reliable
QUALITY_C = 5   # n_eff >= 5  - Reference only
QUALITY_D = 0   # n_eff < 5   - Insufficient data

# Urgency tiers (days on market)
URGENCY_FRESH = 7       # New listing
URGENCY_NORMAL = 30     # Normal sales period
URGENCY_AGING = 60      # Getting anxious
URGENCY_STALE = 90      # Desperate seller
```

### 3.2 Price Differential Formula

```python
# Investment opportunity calculation
diff_pct = (asking_price - predicted_price) / predicted_price * 100

# Interpretation:
# Negative = below market value (potential good deal)
# Positive = above market value (overpriced)
# Example: diff_pct = -10% means asking is 10% below predicted
```

### 3.3 ML-Specific Requirements

1. **LvrFilter**: Must be applied before any ML processing
2. **No Time Leakage**: Use `prediction_date` parameter, never `datetime.now()`
3. **5-fold OOF**: Use out-of-fold predictions for meta-learner training
4. **Temporal CV**: Training data must be before test data

---

## Part 4: Quick Reference

### Code Review Checklist

**General**:
- [ ] Code follows naming conventions
- [ ] Functions/classes have docstrings
- [ ] No hardcoded secrets
- [ ] Error handling is appropriate
- [ ] Tests cover new functionality

**Taiwan Property Specific**:
- [ ] PING_TO_SQM = 3.30579 used consistently
- [ ] WAN = 10000 for all price calculations
- [ ] Quality grades: A (n_eff≥30), B (≥15), C (≥5), D (<5)
- [ ] Urgency tiers: FRESH(7d), NORMAL(30d), AGING(60d), STALE(90d+)
- [ ] diff_pct = (asking - predicted) / predicted × 100
- [ ] No parking price deduction (Taiwan standard)

**ML-Specific**:
- [ ] LvrFilter applied before processing
- [ ] No time leakage (prediction_date parameter)
- [ ] Training/test split respects temporal order

### Command Reference

```bash
# Python quality checks
ruff check src/                    # Linting
ruff format src/                   # Formatting
mypy src/ --strict                 # Type checking
bandit -r src/                     # Security scan
pytest tests/ --cov=src            # Tests with coverage

# TypeScript quality checks
pnpm lint                          # ESLint
pnpm tsc --noEmit                  # Type checking
pnpm test -- --coverage            # Tests with coverage

# Pre-commit (all checks)
pre-commit run --all-files
```

---

*Last Updated: 2026-02-09*
