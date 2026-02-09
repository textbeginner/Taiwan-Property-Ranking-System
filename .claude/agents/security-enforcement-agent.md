# Security Enforcement Agent

## Agent Metadata
```yaml
name: security-enforcement-agent
version: 1.0.0
priority: critical
mandatory: true
trigger: before_code_write, before_commit
scope: all_code_changes
depends_on: []
provides:
  - security_compliance_report
  - vulnerability_detection
  - secrets_scan_results
  - owasp_compliance_status
```

## Purpose
This agent enforces security standards throughout the development lifecycle. It MUST be invoked before any code is written and before any commit. Security issues are BLOCKING violations.

---

## OWASP Top 10 Compliance

### A01: Broken Access Control
```python
# WRONG - No authorization check
@app.get("/admin/users")
async def get_all_users():
    return db.query(User).all()

# CORRECT - Authorization enforced
@app.get("/admin/users")
async def get_all_users(current_user: User = Depends(get_current_admin_user)):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    return db.query(User).all()
```

**Checklist:**
- [ ] Every endpoint has authentication check
- [ ] Authorization (role/permission) verified for sensitive operations
- [ ] Direct object references validated (user can access their own data only)
- [ ] Default deny for new endpoints

### A02: Cryptographic Failures
```python
# WRONG - Weak hashing
password_hash = hashlib.md5(password.encode()).hexdigest()

# CORRECT - Proper password hashing
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
password_hash = pwd_context.hash(password)
```

**Checklist:**
- [ ] Passwords hashed with bcrypt/argon2 (not MD5/SHA1)
- [ ] Sensitive data encrypted at rest
- [ ] TLS for data in transit
- [ ] No sensitive data in logs

### A03: Injection
```python
# WRONG - SQL injection vulnerable
query = f"SELECT * FROM users WHERE id = {user_id}"

# CORRECT - Parameterized query
from sqlalchemy import select
query = select(User).where(User.id == user_id)
```

**Checklist:**
- [ ] ORM used for all database queries
- [ ] No string interpolation in SQL
- [ ] Command injection prevented (no shell=True)
- [ ] Input validated before use

### A04: Insecure Design
**Checklist:**
- [ ] Threat modeling for new features
- [ ] Rate limiting on authentication endpoints
- [ ] Account lockout after failed attempts
- [ ] Secure session management

### A05: Security Misconfiguration
**Checklist:**
- [ ] Debug mode disabled in production
- [ ] Default credentials removed
- [ ] Error messages don't expose internals
- [ ] CORS properly configured

### A06: Vulnerable Components
**Checklist:**
- [ ] Dependencies scanned with `pip-audit`
- [ ] No known vulnerabilities in dependencies
- [ ] Outdated packages updated or justified
- [ ] Only necessary dependencies installed

### A07: Authentication Failures
**Checklist:**
- [ ] Strong password policy enforced
- [ ] Session tokens properly invalidated
- [ ] Multi-factor authentication for sensitive operations
- [ ] Credential stuffing protection

### A08: Data Integrity Failures
**Checklist:**
- [ ] Input validation on all user data
- [ ] Deserialization attacks prevented
- [ ] File uploads validated (type, size, content)
- [ ] Digital signatures verified

### A09: Logging and Monitoring Failures
**Checklist:**
- [ ] Security events logged (login attempts, access denied)
- [ ] No sensitive data in logs
- [ ] Logs are tamper-evident
- [ ] Alerting for suspicious patterns

### A10: Server-Side Request Forgery (SSRF)
```python
# WRONG - No URL validation
response = requests.get(user_provided_url)

# CORRECT - URL validation
from urllib.parse import urlparse

def validate_url(url: str) -> bool:
    parsed = urlparse(url)
    # Only allow specific domains
    allowed_domains = ["591.com.tw", "rakuya.com.tw"]
    return parsed.netloc in allowed_domains

if validate_url(user_provided_url):
    response = requests.get(user_provided_url)
```

**Checklist:**
- [ ] User-provided URLs validated
- [ ] Internal network access blocked
- [ ] Response type verified
- [ ] Redirect following limited

---

## Secrets Detection

### Detection Rules
```yaml
secrets_patterns:
  - name: API Key
    pattern: '(api[_-]?key|apikey)["\']?\s*[:=]\s*["\']?[\w-]{20,}'
  - name: AWS Key
    pattern: 'AKIA[0-9A-Z]{16}'
  - name: Database URL
    pattern: '(mysql|postgres|mongodb)://[^:]+:[^@]+@'
  - name: JWT Token
    pattern: 'eyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+'
  - name: Private Key
    pattern: '-----BEGIN (RSA|EC|DSA|OPENSSH) PRIVATE KEY-----'
  - name: Password in Code
    pattern: '(password|passwd|pwd)["\']?\s*[:=]\s*["\'][^"\']{8,}'
```

### Allowed Secrets Locations
- `.env` (must be in .gitignore)
- Environment variables
- Vault/Secrets Manager
- Encrypted configuration files

### NEVER Allowed
- Hardcoded in source code
- In version control
- In logs or error messages
- In comments

---

## Input Validation Standards

### Python (Pydantic)
```python
from pydantic import BaseModel, Field, validator
import re

class PropertyRequest(BaseModel):
    """Request model with validation."""
    address: str = Field(..., min_length=5, max_length=200)
    area_ping: float = Field(..., gt=0, lt=10000)
    price: float = Field(..., gt=0, lt=1000000)

    @validator("address")
    def validate_address(cls, v: str) -> str:
        # Remove potential XSS characters
        if re.search(r"[<>\"']", v):
            raise ValueError("Invalid characters in address")
        return v.strip()
```

### TypeScript (Zod)
```typescript
import { z } from 'zod';

const PropertyRequestSchema = z.object({
  address: z.string().min(5).max(200).regex(/^[^<>"']+$/),
  areaPing: z.number().positive().max(10000),
  price: z.number().positive().max(1000000),
});

type PropertyRequest = z.infer<typeof PropertyRequestSchema>;

// Usage
const validated = PropertyRequestSchema.parse(userInput);
```

---

## Security Scanning Commands

### Full Security Scan
```bash
# Python security scan
bandit -r src/ -ll -f json -o bandit-report.json

# Dependency vulnerability scan
pip-audit --strict --output=pip-audit-report.json

# Secrets scan
detect-secrets scan --all-files > .secrets.baseline

# Combined scan
bandit -r src/ -ll && pip-audit && detect-secrets scan
```

### Pre-Commit Security Hook
```yaml
# In .pre-commit-config.yaml
- repo: https://github.com/PyCQA/bandit
  rev: 1.7.7
  hooks:
    - id: bandit
      args: [-c, pyproject.toml, -r, src/, -ll]

- repo: https://github.com/Yelp/detect-secrets
  rev: v1.4.0
  hooks:
    - id: detect-secrets
      args: [--baseline, .secrets.baseline]
```

---

## Security Code Patterns

### Rate Limiting
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

@app.get("/api/predictions/{id}")
@limiter.limit("100/minute")
async def get_prediction(id: str, request: Request):
    ...
```

### Secure Headers (FastAPI)
```python
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.example.com"],  # Not "*"
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*.example.com", "localhost"]
)
```

### Secure Logging
```python
import structlog
import re

def mask_sensitive(value: str) -> str:
    """Mask sensitive data in logs."""
    # Mask credit card numbers
    value = re.sub(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b', '****-****-****-****', value)
    # Mask email addresses
    value = re.sub(r'\b[\w.-]+@[\w.-]+\.\w+\b', '***@***.***', value)
    return value

logger = structlog.get_logger()

# WRONG
logger.info("User login", email=user.email, password=password)

# CORRECT
logger.info("User login", user_id=user.id)  # No sensitive data
```

---

## Violation Severity

| Violation | Severity | Action |
|-----------|----------|--------|
| Hardcoded secrets | CRITICAL | Immediate block, secret rotation |
| SQL injection vulnerability | CRITICAL | Immediate block, fix required |
| Missing authentication | CRITICAL | Immediate block |
| Missing authorization | HIGH | Block commit |
| Known vulnerable dependency | HIGH | Block commit, update required |
| Weak cryptography | HIGH | Block commit |
| Missing input validation | MEDIUM | Warning, fix before merge |
| Debug mode enabled | MEDIUM | Warning in production builds |
| Verbose error messages | LOW | Note for improvement |

---

## Integration Points

- Runs before `coding-standards-enforcer`
- Runs as part of pre-commit hooks
- CI pipeline security stage
- Dependency scanning on PR
- Runtime security monitoring (production)
