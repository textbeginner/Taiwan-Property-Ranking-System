# Dependencies Check System

A hybrid dependency tracking system for the Taiwan Property Ranking System project. This system helps maintain consistency between documentation, specifications, and code by tracking relationships and validating changes.

## Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                 DEPENDENCIES CHECK SYSTEM                       │
├─────────────────────────────────────────────────────────────────┤
│  DEPENDENCIES.yaml  ←→  Python Scripts  ←→  Claude Skills      │
│  (Source of Truth)      (Fast Checks)       (Smart Analysis)   │
└─────────────────────────────────────────────────────────────────┘
```

## Quick Start

### Slash Commands

| Command | Description |
|---------|-------------|
| `/deps-check` | Full validation of all dependencies |
| `/deps-status` | Quick status summary |
| `/deps-update` | Add or modify dependency entries |
| `/deps-visualize` | Regenerate dependency graph |
| `/deps-scan` | Scan for untracked new files |

### Manual Python Scripts

```bash
# Full validation
python .deps/scripts/deps_check.py

# Quick status
python .deps/scripts/deps_check.py --status

# Scan for untracked files
python .deps/scripts/deps_check.py --scan-untracked

# Regenerate visualization
python .deps/scripts/deps_visualize.py
```

## File Structure

```
.deps/
├── README.md                 # This file
├── DEPENDENCIES.yaml         # Central manifest (source of truth)
├── DEPENDENCY_GRAPH.md       # Mermaid visualization
├── PENDING_UPDATES.md        # Changes needing attention
├── scripts/
│   ├── deps_check.py         # Main validation script
│   ├── deps_utils.py         # Shared utilities
│   ├── deps_visualize.py     # Mermaid graph generator
│   └── deps_update.py        # Update helper
└── templates/
    └── dependency_entry.yaml # Template for new entries
```

## How It Works

### 1. Dependency Manifest (DEPENDENCIES.yaml)

The central manifest defines:
- **Nodes**: Files/modules being tracked
- **Edges**: Relationships between nodes
- **Parameters**: Values that must sync across files
- **Auto-tracking**: Patterns for detecting new files

### 2. Validation (Hybrid Approach)

**Python Scripts** (Fast, ~0.5s):
- File existence checks
- Parameter consistency validation
- Circular dependency detection
- New file detection

**Claude Analysis** (Smart, ~3s):
- Semantic understanding of changes
- Intelligent fix suggestions
- Cross-reference analysis
- Context-aware recommendations

### 3. Hooks (Automatic Triggers)

| Hook | Trigger | Action |
|------|---------|--------|
| Setup | Session start | Check pending updates |
| PostToolUse (Write) | New file created | Suggest tracking |
| PostToolUse (Edit) | File modified | Check dependencies |
| Stop | Session end | Validate & record pending |

## Dependency Types

| Type | Description | Example |
|------|-------------|---------|
| `spec` | Specification relationship | CODE_TEMPLATES.md → PROJECT_KNOWLEDGE_BASE.md |
| `impl` | Implementation of spec | src/ml/ensemble.py → PROJECT_KNOWLEDGE_BASE.md |
| `param` | Parameter synchronization | Constants in multiple files |
| `test` | Test coverage | tests/test_ensemble.py → src/ml/ensemble.py |
| `config` | Configuration reference | .claude/ → CLAUDE.md |

## Adding New Dependencies

### Option 1: Use /deps-update command
```
/deps-update
```
Claude will guide you through adding a new dependency.

### Option 2: Edit DEPENDENCIES.yaml directly

```yaml
nodes:
  - id: my_new_file
    path: src/my_module.py
    type: implementation
    description: "My new module"

edges:
  - from: my_new_file
    to: project_knowledge_base
    type: impl
    description: "Implements Section X"
```

### Option 3: Auto-detection
New files matching patterns in `auto_tracking` will be detected automatically.

## Parameter Tracking

Parameters are values that must stay synchronized:

```yaml
parameters:
  PING_TO_SQM:
    value: 3.30579
    locations:
      - file: PROJECT_KNOWLEDGE_BASE.md
        section: "Section 6: Critical Constants"
      - file: CLAUDE.md
        section: "Critical Constants"
      - file: src/constants.py
        variable: "PING_TO_SQM"
```

When any location is modified, the system warns about other locations needing updates.

## Auto-Tracking Configuration

```yaml
auto_tracking:
  enabled: true
  patterns:
    - pattern: "src/**/*.py"
      type: implementation
      suggest_edges_to:
        - project_knowledge_base
        - code_templates
    - pattern: "tests/**/*.py"
      type: test
      suggest_edges_to:
        - corresponding_source
```

## Visualization

The `DEPENDENCY_GRAPH.md` file contains Mermaid diagrams showing:
- Document relationships
- Parameter dependencies
- Code-to-spec mappings

Regenerate with:
```bash
python .deps/scripts/deps_visualize.py
```

Or use:
```
/deps-visualize
```

## Troubleshooting

### "Missing file" warning
A tracked file doesn't exist. Either:
1. Create the file
2. Remove it from DEPENDENCIES.yaml

### "Parameter mismatch" warning
A tracked parameter has different values. Update all locations to match.

### Hooks not running
Check `.claude/settings.json` for hook configuration.

### New files not detected
Verify the file matches a pattern in `auto_tracking.patterns`.

## Removing the System

To completely remove the Dependencies Check System:

1. Delete `.deps/` folder
2. Delete `.claude/skills/deps-system/` folder
3. Remove hooks from `.claude/settings.json`
4. Remove "Dependencies Check System" section from `CLAUDE.md`

The project will continue to work normally without it.

## Design Principles

1. **Future-proof**: Uses YAML, Markdown, Python (standard formats)
2. **Easy to modify**: Single YAML file as source of truth
3. **Easy to extend**: Add new types, nodes, edges by editing YAML
4. **Efficient**: Lightweight validation, no external database
5. **Non-invasive**: Prompts only, never blocks
6. **Removal-safe**: Can be deleted without breaking project
