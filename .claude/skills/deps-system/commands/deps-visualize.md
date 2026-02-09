---
name: deps-visualize
description: "Regenerate the dependency graph visualization. Creates Mermaid diagrams in DEPENDENCY_GRAPH.md showing file relationships and parameter synchronization."
---

# Dependency Visualize Command

Regenerate the Mermaid visualization from DEPENDENCIES.yaml.

## Steps

1. **Run the visualization script**:
   ```bash
   python .deps/scripts/deps_visualize.py
   ```

2. **Confirm completion**:
   - Report that DEPENDENCY_GRAPH.md has been updated
   - Show counts (nodes, edges, parameters)

3. **Optionally show the graph**:
   - Read `.deps/DEPENDENCY_GRAPH.md` and display key sections
   - The Mermaid diagrams will render in GitHub/VS Code

## When to Use

- After adding or modifying entries in DEPENDENCIES.yaml
- When the graph seems out of date
- To verify the current dependency structure visually

## Output

The generated file includes:

1. **Document Dependencies Graph**
   - Shows relationships between specifications, configurations, and docs
   - Color-coded by type

2. **Parameter Synchronization Graphs**
   - Shows which files share each synchronized parameter
   - Helps identify what needs updating when a parameter changes

3. **Summary Table**
   - Text-based list of all edges for reference

## Viewing the Graph

The Mermaid diagrams in DEPENDENCY_GRAPH.md can be viewed:
- In GitHub (renders automatically)
- In VS Code with Mermaid extension
- At https://mermaid.live/ (copy/paste)

## Example Output

```
DEPENDENCY GRAPH GENERATED

Written to: .deps/DEPENDENCY_GRAPH.md
Nodes: 9
Edges: 7
Parameters: 9

Graph includes:
- Document dependencies diagram
- Parameter sync diagrams for: PING_TO_SQM, WAN, QUALITY_GRADES, URGENCY_*
- Summary table
```
