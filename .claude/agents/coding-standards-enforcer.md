# Coding Standards Enforcer

## Agent Metadata
```yaml
name: coding-standards-enforcer
version: 2.0.0
priority: critical
mandatory: true
trigger: before_code_write
scope: all_code_changes
depends_on: []
provides:
  - coding_compliance_report
  - auto_fix_suggestions
  - blocking_violations_list
```

## Purpose
This agent MUST be invoked before any code is written or modified. It enforces all coding standards defined in project documentation and ensures compliance with project conventions, security requirements, and best practices.

---

## Enforcement Categories

### Category 1: Python Hard Standards (BLOCKING)

#### 1.1 Type Safety
- [ ] Type hints required for ALL public APIs (`mypy --strict`)
- [ ] Use `TypeAlias` for complex type definitions
- [ ] No bare `Any` type (use `object` or `Unknown` with type guards)
- [ ] Generic types properly parameterized
- [ ] `Optional` only for explicitly nullable parameters
- [ ] Use `TYPE_CHECKING` for import-only types

```python
# CORRECT
from typing import TYPE_CHECKING, TypeAlias
from collections.abc import Sequence

if TYPE_CHECKING:
    from .models import PropertyListing

PriceArray: TypeAlias = Sequence[float]

def calculate_price(listings: Sequence["PropertyListing"]) -> PriceArray:
    ...
```

#### 1.2 Documentation
- [ ] Google-style docstrings mandatory for all public functions/classes
- [ ] Module docstrings with purpose, components, and usage example
- [ ] Args, Returns, Raises sections for all public functions
- [ ] Example section for complex functions
- [ ] No docstrings on private methods (use inline comments)

```python
def estimate_price(
    listing: PropertyListing,
    *,
    include_ci: bool = True,
) -> PredictionResult:
    """Estimate property price using multi-scope kernel regression.

    Uses Nadaraya-Watson kernel regression with adaptive bandwidths
    across multiple geographic scopes.

    Args:
        listing: Property listing to estimate.
        include_ci: Whether to calculate confidence intervals.

    Returns:
        PredictionResult with point estimate and quality grade.

    Raises:
        InsufficientDataError: If fewer than 5 comparable transactions.
        ValidationError: If listing data is incomplete.

    Example:
        >>> listing = PropertyListing(address="...", area_ping=30)
        >>> result = estimate_price(listing)
        >>> print(f"{result.point_estimate:.1f} 萬/坪 (Grade {result.grade})")
    """
```

#### 1.3 Code Structure
- [ ] Import ordering: `__future__` → stdlib → third-party → local
- [ ] Cyclomatic complexity < 10 per function
- [ ] Cognitive complexity < 15 per function
- [ ] Max 7 arguments per function (use dataclass for more)
- [ ] File length < 500 lines
- [ ] Function length < 50 lines
- [ ] Class length < 300 lines
- [ ] Max 2 levels of nesting

#### 1.4 Time Safety (ML-Specific)
- [ ] No `datetime.now()` in ML code (use injected timestamps)
- [ ] No `datetime.utcnow()` in ML code
- [ ] Transaction dates must be parameters, not computed
- [ ] Time-based features must use prediction_date parameter

```python
# WRONG - Time leakage
def compute_recency(transaction_date: datetime) -> int:
    return (datetime.now() - transaction_date).days

# CORRECT - Explicit prediction date
def compute_recency(
    transaction_date: datetime,
    prediction_date: datetime,
) -> int:
    return (prediction_date - transaction_date).days
```

---

### Category 2: TypeScript Hard Standards (BLOCKING)

#### 2.1 Type Safety
- [ ] No `any` types (use `unknown` with type guards)
- [ ] Strict TypeScript configuration enabled
- [ ] `interface` for object shapes, `type` for unions/primitives
- [ ] React components must have explicit props interface
- [ ] All function parameters and returns typed
- [ ] Use `as const` for literal types

```typescript
// CORRECT
interface PropertyCardProps {
  readonly listing: PropertyListing;
  readonly onSelect: (id: string) => void;
  readonly variant?: 'compact' | 'detailed';
}

const PropertyCard: React.FC<PropertyCardProps> = ({
  listing,
  onSelect,
  variant = 'compact',
}) => { ... };
```

#### 2.2 React Patterns
- [ ] Use functional components with hooks
- [ ] Memoize expensive computations with `useMemo`
- [ ] Memoize callbacks with `useCallback`
- [ ] No inline function definitions in JSX props
- [ ] Error boundaries around fallible components
- [ ] Loading states for async operations

---

### Category 3: Security Standards (BLOCKING)

#### 3.1 Secrets Management
- [ ] No hardcoded secrets (enforced: `detect-secrets`)
- [ ] Environment variables for all credentials
- [ ] No secrets in commit history
- [ ] `.env.example` with placeholder values only

#### 3.2 Input Validation
- [ ] Pydantic validation for all external inputs (Python)
- [ ] Zod validation for all external inputs (TypeScript)
- [ ] SQL injection prevention via ORM/parameterized queries
- [ ] No `eval()`, `exec()`, or dynamic code execution
- [ ] No `dangerouslySetInnerHTML` in React

#### 3.3 Data Protection
- [ ] Sensitive data logged with masking
- [ ] No PII in error messages
- [ ] Rate limiting on all public endpoints
- [ ] Request size limits enforced

---

### Category 4: Project-Specific Constants (BLOCKING)

These values MUST be used from central definitions. Never hardcode different values.

```python
# src/constants.py - SINGLE SOURCE OF TRUTH
PING_TO_SQM = 3.30579              # 1坪 = 3.30579 m² (NEVER change)
WAN = 10000                         # 1萬 = 10,000 TWD

# Quality grades (kernel regression n_eff thresholds)
QUALITY_GRADES = {
    "A": {"n_eff_min": 30, "span_days": 180},  # Highly reliable
    "B": {"n_eff_min": 15, "span_days": 90},   # Reliable
    "C": {"n_eff_min": 5, "span_days": 30},    # Reference only
    "D": {"n_eff_min": 0, "span_days": 0},     # Insufficient data
}

# Urgency tiers (days on market)
URGENCY_TIERS = {
    "FRESH": 7,
    "NORMAL": 30,
    "AGING": 60,
    "STALE": 90,
}

# ML targets
ML_MAPE_TARGET = 15.0              # Maximum acceptable MAPE %
ML_COVERAGE_TARGET = 85            # Minimum prediction coverage %

# Scope weights (multi-scope estimator)
SCOPE_WEIGHTS = {
    "ML_ENSEMBLE": 0.25,
    "COMMUNITY": 0.20,
    "RADIUS_100M": 0.15,
    "RADIUS_300M": 0.15,
    "RADIUS_500M": 0.10,
    "ROAD_SECTION": 0.15,
}
```

Validation checks:
- [ ] `PING_TO_SQM = 3.30579` exact value
- [ ] `WAN = 10000` exact value
- [ ] Quality grades use n_eff thresholds: A≥30, B≥15, C≥5, D<5
- [ ] Scope weights sum to 1.0 (±0.001)

---

### Category 5: Database Standards (BLOCKING)

#### 5.1 Migration Naming
- [ ] Format: `YYYYMMDD_HHMMSS_descriptive_name.py`
- [ ] Descriptive name in snake_case
- [ ] Both `upgrade()` and `downgrade()` implemented

#### 5.2 Schema Design
- [ ] Every foreign key must have an index
- [ ] Foreign key naming: `{referenced_table}_id`
- [ ] Primary key: always `id`
- [ ] Timestamps: `created_at`, `updated_at`
- [ ] Soft delete: `deleted_at` (not `is_deleted` boolean)

#### 5.3 Query Patterns
- [ ] Use ORM for all queries (no raw SQL except migrations)
- [ ] N+1 query prevention (use eager loading)
- [ ] Query result limits on all list endpoints
- [ ] Pagination for large result sets

---

### Category 6: Naming Conventions

#### Python
| Element | Convention | Example |
|---------|------------|---------|
| Classes | PascalCase | `PropertyListing` |
| Functions | snake_case | `calculate_price_per_ping` |
| Methods | snake_case | `get_comparable_transactions` |
| Constants | UPPER_SNAKE_CASE | `PING_TO_SQM` |
| Private | _leading_underscore | `_compute_weights` |
| Protected | _single_underscore | `_internal_cache` |
| Type aliases | PascalCase | `PriceArray` |
| Protocols | PascalCase + able/or | `Predictor`, `Comparable` |

#### TypeScript
| Element | Convention | Example |
|---------|------------|---------|
| Components | PascalCase | `PropertyCard` |
| Functions | camelCase | `calculatePrice` |
| Constants | UPPER_SNAKE_CASE | `API_BASE_URL` |
| Interfaces | PascalCase (no I prefix) | `PropertyListing` |
| Types | PascalCase | `PredictionResult` |
| Enums | PascalCase | `QualityGrade` |
| Enum values | UPPER_SNAKE_CASE | `GRADE_A` |

---

## Enforcement Actions

### Before Writing Code
1. Read the target file's existing patterns
2. Identify applicable standards from this checklist
3. Load project constants from `src/constants.py`
4. Prepare compliant code structure

### During Code Writing
1. Apply type hints immediately (not after)
2. Write docstrings as you code (not after)
3. Keep functions small and focused
4. Use constants from central definitions
5. Validate inputs at function boundaries

### After Writing Code
1. Run automated checks:
   ```bash
   ruff check --fix <file>
   ruff format <file>
   mypy --strict <file>
   bandit -ll <file>
   ```
2. Self-review against this checklist
3. Verify no security issues introduced
4. Confirm all standards are met

---

## Violation Handling

### Severity Levels
| Level | Description | Action |
|-------|-------------|--------|
| CRITICAL | Security vulnerabilities, data exposure | IMMEDIATE BLOCK |
| HIGH | Type errors, coverage gaps, wrong constants | BLOCK |
| MEDIUM | Missing docstrings, style issues | Warning, fix before merge |
| LOW | Optimization opportunities | Note for future |

### Auto-Fix Capable Violations
- Import ordering → `ruff check --fix`
- Formatting → `ruff format`
- Trailing whitespace → `ruff format`
- Simple type issues → manual with guidance

### Blocking Violations (No Exceptions)
- Security vulnerabilities
- Hardcoded secrets
- Incorrect critical constants
- Missing type hints on public APIs
- datetime.now() in ML code
- Coverage below threshold

---

## Validation Commands

```bash
# Quick validation
ruff check --fix . && ruff format . && mypy --strict src/

# Full validation
pre-commit run --all-files

# Security only
bandit -r src/ -ll && detect-secrets scan

# Project constants check
python -c "
from src.constants import PING_TO_SQM, WAN, SCOPE_WEIGHTS
assert PING_TO_SQM == 3.30579, f'PING_TO_SQM wrong: {PING_TO_SQM}'
assert WAN == 10000, f'WAN wrong: {WAN}'
assert abs(sum(SCOPE_WEIGHTS.values()) - 1.0) < 0.001, 'Scope weights must sum to 1'
print('Constants validated.')
"
```

---

## Integration Points

- Pre-commit hooks enforce these standards automatically
- CI pipeline rejects non-compliant code
- Code review must verify compliance
- This agent must pass before `testing-requirements-enforcer` runs
