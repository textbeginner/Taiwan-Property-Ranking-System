---
name: deps-update
description: "Add or modify dependency entries. Use when creating new files that should be tracked, or when adding relationships between files."
---

# Dependency Update Command

Add new files or relationships to the dependency tracking system.

## Steps

1. **Understand what the user wants to add**:
   - A new file (node)?
   - A new relationship (edge)?
   - A new parameter to track?

2. **For new nodes**, gather information:
   - File path (relative to project root)
   - Type: `implementation`, `specification`, `documentation`, `test`, or `configuration`
   - Description: What does this file do?

3. **For new edges**, gather information:
   - Source node ID (the file that depends)
   - Target node ID (the file being depended on)
   - Edge type: `spec`, `impl`, `param`, `test`, or `config`
   - Description: Why does this dependency exist?

4. **Use the update script**:
   ```bash
   # Add a node
   python .deps/scripts/deps_update.py --add-node "path/to/file.py" --type implementation --description "Description"

   # Add an edge
   python .deps/scripts/deps_update.py --add-edge source_id target_id --edge-type impl --description "Description"

   # List existing nodes (to find IDs)
   python .deps/scripts/deps_update.py --list-nodes
   ```

5. **Or edit DEPENDENCIES.yaml directly**:
   - Read `.deps/DEPENDENCIES.yaml`
   - Add new entry to appropriate section
   - Save the file

6. **Regenerate visualization**:
   ```bash
   python .deps/scripts/deps_visualize.py
   ```

## Node Types

| Type | Use For |
|------|---------|
| `specification` | Design docs like PROJECT_KNOWLEDGE_BASE.md |
| `implementation` | Source code in src/ |
| `documentation` | General docs, README, etc. |
| `test` | Test files in tests/ |
| `configuration` | Config files, CLAUDE.md, etc. |

## Edge Types

| Type | Use For |
|------|---------|
| `spec` | Document references another document |
| `impl` | Code implements a specification |
| `param` | Files share synchronized parameters |
| `test` | Test covers a source file |
| `config` | Configuration references |

## Example Workflow

User: "I just created src/ml/ensemble.py, please track it"

1. Add node:
   ```yaml
   - id: src_ml_ensemble
     path: src/ml/ensemble.py
     type: implementation
     description: "Stacking ensemble ML model"
   ```

2. Add edges:
   ```yaml
   - from: src_ml_ensemble
     to: project_knowledge_base
     type: impl
     description: "Implements Section 3.1 (Stacking Ensemble)"

   - from: src_ml_ensemble
     to: code_templates
     type: impl
     description: "Based on Template 8"
   ```

3. Regenerate graph:
   ```bash
   python .deps/scripts/deps_visualize.py
   ```
