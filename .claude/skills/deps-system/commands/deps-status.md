---
name: deps-status
description: "Quick dependency status summary. Shows tracked nodes, edges, and any pending updates. Faster than full deps-check."
---

# Dependency Status Command

Provide a quick summary of the dependency tracking system state.

## Steps

1. **Run quick status check**:
   ```bash
   python .deps/scripts/deps_check.py --status
   ```

2. **Read PENDING_UPDATES.md**:
   - Check `.deps/PENDING_UPDATES.md` for any pending items
   - Report if there are unresolved updates from previous sessions

3. **Summarize for user**:
   - Number of tracked nodes
   - Number of tracked edges
   - Number of tracked parameters
   - Any pending updates
   - Quick health check (errors/warnings)

## Output Format

```
DEPENDENCY STATUS

Tracking:
  Nodes: X files tracked
  Edges: Y relationships defined
  Parameters: Z synchronized values

Health:
  Errors: 0
  Warnings: 0

Pending Updates: None (or list items)

Last Updated: YYYY-MM-DD
```

## When to Use

- At the start of a session to quickly assess state
- When you just want counts, not full validation
- To check if there are pending updates from previous work

## Related Commands

- `/deps-check` - Full validation (slower but more thorough)
- `/deps-scan` - Find untracked files
