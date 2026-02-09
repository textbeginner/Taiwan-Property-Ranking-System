---
name: deps-system
description: "Dependencies Check System - Track and validate relationships between project files, documentation, and code. Use this skill before making changes to understand dependencies, after changes to verify consistency, or when you need to understand the project structure."
---

# Dependencies Check System

This skill provides dependency tracking and validation for the Taiwan Property Ranking System project.

## Overview

The Dependencies Check System tracks:
- **Document relationships** (which docs depend on which)
- **Parameter synchronization** (constants that must match across files)
- **Code-to-spec mapping** (which code implements which specification)
- **New file detection** (automatic tracking of new files)

## Available Commands

| Command | When to Use |
|---------|-------------|
| `/deps-check` | Before/after making changes, to validate all dependencies |
| `/deps-status` | Quick summary of current dependency state |
| `/deps-update` | Adding new files or relationships to tracking |
| `/deps-visualize` | Regenerate the Mermaid dependency graph |
| `/deps-scan` | Find files that should be tracked but aren't |

## Key Files

- `.deps/DEPENDENCIES.yaml` - Central manifest (source of truth)
- `.deps/DEPENDENCY_GRAPH.md` - Visual representation (Mermaid)
- `.deps/PENDING_UPDATES.md` - Changes needing attention
- `.deps/scripts/` - Python validation scripts

## Workflow Integration

### Before Development Session
1. Run `/deps-check` to see current state
2. Review `.deps/PENDING_UPDATES.md` for any pending items

### When Modifying Files
1. After editing a tracked file, Claude should note dependent files
2. Parameters like `PING_TO_SQM` must be updated in all locations

### After Creating New Files
1. System will suggest tracking new files matching patterns
2. Use `/deps-update` to add them with appropriate edges

### Before Ending Session
1. Run `/deps-check` for final validation
2. Ensure no unresolved dependency issues

## Critical Dependencies in This Project

| File Changed | May Need Updates |
|--------------|------------------|
| PROJECT_KNOWLEDGE_BASE.md | CLAUDE.md, CODE_TEMPLATES.md, future src/ |
| CLAUDE.md | Verify matches PROJECT_KNOWLEDGE_BASE.md |
| CODE_TEMPLATES.md | Verify matches PROJECT_KNOWLEDGE_BASE.md algorithms |
| src/*.py (future) | May need spec updates if behavior changes |

## Parameters to Keep Synchronized

| Parameter | Value | Locations |
|-----------|-------|-----------|
| PING_TO_SQM | 3.30579 | PKB, CLAUDE.md, src/constants.py |
| WAN | 10000 | PKB, CLAUDE.md |
| Quality Grades | A/B/C | PKB Section 3.3.5, CLAUDE.md |
| Urgency Thresholds | 7/30/60/90 | PKB Section 6, CLAUDE.md |
