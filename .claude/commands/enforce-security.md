# /enforce-security

Run security-focused enforcement checks.

## Usage
```
/enforce-security [--fix] [--strict]
```

## Security Checks

### 1. Secrets Detection
```bash
# Scan for hardcoded secrets
detect-secrets scan --all-files

# Check against baseline
detect-secrets audit .secrets.baseline
```

### 2. Vulnerability Scanning
```bash
# Python code security
bandit -r src/ -ll -f json -o bandit-report.json

# Dependency vulnerabilities
pip-audit --strict
```

### 3. OWASP Top 10 Validation

#### A01: Access Control
- [ ] Every endpoint has authentication
- [ ] Authorization checks in place
- [ ] No direct object reference vulnerabilities

#### A02: Cryptography
- [ ] Passwords use bcrypt/argon2
- [ ] No weak hashing (MD5, SHA1)
- [ ] TLS for data in transit

#### A03: Injection Prevention
- [ ] ORM used for all database queries
- [ ] No string interpolation in SQL
- [ ] No eval() or exec()

#### A04: Secure Design
- [ ] Rate limiting on auth endpoints
- [ ] Account lockout after failures
- [ ] Secure session management

#### A05: Configuration
- [ ] Debug mode disabled
- [ ] No default credentials
- [ ] CORS properly configured

### 4. Input Validation
- [ ] Pydantic models for all requests
- [ ] Zod schemas for frontend
- [ ] File upload validation

---

## Quick Commands

```bash
# Full security scan
bandit -r src/ -ll && detect-secrets scan && pip-audit

# Security with auto-report
bandit -r src/ -f html -o security-report.html

# Check specific file
bandit -r src/api/endpoints.py -ll
```

---

## Blocking Violations

- Hardcoded secrets (CRITICAL)
- SQL injection vulnerability (CRITICAL)
- Known vulnerable dependency with CVE (HIGH)
- Missing authentication (HIGH)
- Weak cryptography (HIGH)

---

## Agent Reference
This command invokes: `security-enforcement-agent`
