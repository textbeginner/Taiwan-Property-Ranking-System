---
name: deps-check
description: "Full dependency validation. Checks file existence, parameter consistency, and circular dependencies. Use before/after making changes to tracked files."
---

# Dependency Check Command

Perform a comprehensive validation of all project dependencies.

## Steps

1. **Run Python validation script**:
   ```bash
   python .deps/scripts/deps_check.py
   ```

2. **Read the output** and report results to user:
   - Errors (must be fixed)
   - Warnings (should be addressed)
   - Info (FYI, especially about future files)

3. **If issues found**, provide specific guidance:
   - Which files need updating
   - What changes are needed
   - Offer to make the updates

4. **Read DEPENDENCIES.yaml** to understand context:
   - Read `.deps/DEPENDENCIES.yaml` for the full dependency graph
   - Check `edges` section for relationships
   - Check `parameters` section for synchronized values

## What Gets Checked

### File Existence
- All nodes in DEPENDENCIES.yaml should have existing files
- Future code files (src/) are marked as "info" not errors

### Parameter Consistency
These parameters must match across all locations:
- `PING_TO_SQM = 3.30579`
- `WAN = 10000`
- `QUALITY_GRADE_A = {n_eff: 30, span_days: 180}`
- `QUALITY_GRADE_B = {n_eff: 15, span_days: 90}`
- `QUALITY_GRADE_C = {n_eff: 5, span_days: 30}`
- `URGENCY_FRESH = 7`
- `URGENCY_NORMAL = 30`
- `URGENCY_AGING = 60`
- `URGENCY_STALE = 90`

### Circular Dependencies
- No file should depend on itself through a chain of dependencies

## Output Format

Present results clearly:

```
DEPENDENCY CHECK RESULTS

ERRORS (must fix):
  [type] Description of issue

WARNINGS (should address):
  [type] Description of issue

Summary: X errors, Y warnings

Recommendations:
- Specific action item 1
- Specific action item 2
```

## After Reporting

If there are issues:
1. Ask user if they want help fixing them
2. For parameter mismatches, offer to update all locations
3. For missing files, suggest either creating them or removing from tracking
