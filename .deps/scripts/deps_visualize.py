#!/usr/bin/env python3
"""
Dependencies Check System - Visualization Script
Generates Mermaid diagrams from DEPENDENCIES.yaml.

Usage:
    python deps_visualize.py              # Regenerate DEPENDENCY_GRAPH.md
    python deps_visualize.py --stdout     # Print to stdout instead of file
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from deps_utils import (
    get_project_root,
    get_deps_dir,
    load_dependencies,
    print_header,
    print_success,
    print_info,
)


def generate_document_graph(deps: dict) -> str:
    """Generate Mermaid graph for document dependencies."""
    lines = []
    lines.append("```mermaid")
    lines.append("graph TD")

    # Group nodes by type
    specs = []
    configs = []
    docs = []
    impl = []

    for node in deps.get("nodes", []):
        node_type = node.get("type", "documentation")
        if node_type == "specification":
            specs.append(node)
        elif node_type == "configuration":
            configs.append(node)
        elif node_type == "implementation":
            impl.append(node)
        else:
            docs.append(node)

    # Add subgraphs
    if specs:
        lines.append('    subgraph "Core Specifications"')
        for node in specs:
            label = node["path"].replace(".md", "").replace("_", " ")
            desc = node.get("description", "")[:30]
            lines.append(f'        {node["id"]}["{label}<br/><i>{desc}</i>"]')
        lines.append("    end")

    if configs:
        lines.append('    subgraph "Configuration"')
        for node in configs:
            label = Path(node["path"]).name.replace(".md", "")
            desc = node.get("description", "")[:30]
            lines.append(f'        {node["id"]}["{label}<br/><i>{desc}</i>"]')
        lines.append("    end")

    if docs:
        lines.append('    subgraph "Documentation"')
        for node in docs:
            label = Path(node["path"]).name.replace(".md", "")
            desc = node.get("description", "")[:30]
            lines.append(f'        {node["id"]}["{label}<br/><i>{desc}</i>"]')
        lines.append("    end")

    if impl:
        lines.append('    subgraph "Source Code"')
        for node in impl:
            label = node["path"]
            lines.append(f'        {node["id"]}["{label}"]')
        lines.append("    end")

    # Add edges
    lines.append("")
    lines.append("    %% Dependencies")

    for edge in deps.get("edges", []):
        edge_type = edge.get("type", "spec")
        desc = edge.get("description", "")[:20]

        # Use different arrow styles based on type
        if edge_type == "impl":
            arrow = "-.->|implements|"
        elif edge_type == "param":
            arrow = f'-->|"{desc}"|'
        elif edge_type == "test":
            arrow = "-.->|tests|"
        else:
            arrow = f'-->|"{desc[:15]}"|'

        lines.append(f"    {edge['from']} {arrow} {edge['to']}")

    # Add styling
    lines.append("")
    lines.append("    %% Styling")

    colors = {
        "specification": "#e3f2fd,stroke:#1976d2",
        "configuration": "#f3e5f5,stroke:#7b1fa2",
        "documentation": "#e8f5e9,stroke:#388e3c",
        "implementation": "#fff3e0,stroke:#f57c00",
    }

    for node in deps.get("nodes", []):
        node_type = node.get("type", "documentation")
        if node_type in colors:
            lines.append(f"    style {node['id']} fill:{colors[node_type]}")

    lines.append("```")

    return "\n".join(lines)


def generate_parameter_graph(deps: dict) -> str:
    """Generate Mermaid graph for parameter synchronization."""
    lines = []

    params = deps.get("parameters", {})
    if not params:
        return ""

    lines.append("## Parameter Synchronization")
    lines.append("")
    lines.append("Shows which files share synchronized parameters.")
    lines.append("")

    # Group parameters by number of locations
    for param_name, param_info in params.items():
        locations = param_info.get("locations", [])
        if len(locations) < 2:
            continue

        value = param_info.get("value", "")
        if isinstance(value, dict):
            value_str = "complex"
        else:
            value_str = str(value)

        lines.append("```mermaid")
        lines.append("graph LR")
        lines.append(f'    subgraph "{param_name} = {value_str}"')

        for i, loc in enumerate(locations):
            file_name = Path(loc["file"]).name
            section = loc.get("section", loc.get("variable", ""))[:20]
            node_id = f"P{param_name.replace('_', '')}_{i}"
            lines.append(f'        {node_id}["{file_name}<br/>{section}"]')

        lines.append("    end")

        # Add sync edges between all pairs
        for i in range(len(locations)):
            for j in range(i + 1, len(locations)):
                node_i = f"P{param_name.replace('_', '')}_{i}"
                node_j = f"P{param_name.replace('_', '')}_{j}"
                lines.append(f'    {node_i} <-->|sync| {node_j}')

        lines.append("```")
        lines.append("")

    return "\n".join(lines)


def generate_summary_table(deps: dict) -> str:
    """Generate a summary table of all dependencies."""
    lines = []
    lines.append("## Dependency Summary Table")
    lines.append("")
    lines.append("| Source | Target | Type | Description |")
    lines.append("|--------|--------|------|-------------|")

    for edge in deps.get("edges", []):
        source_node = next(
            (n for n in deps.get("nodes", []) if n["id"] == edge["from"]),
            {"path": edge["from"]}
        )
        target_node = next(
            (n for n in deps.get("nodes", []) if n["id"] == edge["to"]),
            {"path": edge["to"]}
        )

        source_name = Path(source_node.get("path", edge["from"])).name
        target_name = Path(target_node.get("path", edge["to"])).name
        edge_type = edge.get("type", "spec")
        description = edge.get("description", "")[:40]

        lines.append(f"| {source_name} | {target_name} | {edge_type} | {description} |")

    lines.append("")
    return "\n".join(lines)


def generate_full_graph(deps: dict) -> str:
    """Generate the complete DEPENDENCY_GRAPH.md content."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    lines = []
    lines.append("# Dependency Graph")
    lines.append("")
    lines.append("> Auto-generated visualization of project dependencies.")
    lines.append(f"> Last updated: {timestamp}")
    lines.append("> Regenerate with: `/deps-visualize` or `python .deps/scripts/deps_visualize.py`")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Document Dependencies")
    lines.append("")
    lines.append("Shows relationships between specification documents, configuration, and documentation.")
    lines.append("")
    lines.append(generate_document_graph(deps))
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(generate_parameter_graph(deps))
    lines.append("---")
    lines.append("")
    lines.append(generate_summary_table(deps))
    lines.append("---")
    lines.append("")
    lines.append("## Legend")
    lines.append("")
    lines.append("| Color | Meaning |")
    lines.append("|-------|---------|")
    lines.append("| Blue | Core specification |")
    lines.append("| Purple | Configuration |")
    lines.append("| Green | Documentation |")
    lines.append("| Orange | Implementation |")
    lines.append("")
    lines.append("| Arrow | Meaning |")
    lines.append("|-------|---------|")
    lines.append("| Solid | Active dependency |")
    lines.append("| Dashed | Implementation/Test link |")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## Regeneration")
    lines.append("")
    lines.append("This file is auto-generated. To regenerate after modifying DEPENDENCIES.yaml:")
    lines.append("")
    lines.append("```bash")
    lines.append("python .deps/scripts/deps_visualize.py")
    lines.append("```")
    lines.append("")
    lines.append("Or use the Claude command:")
    lines.append("```")
    lines.append("/deps-visualize")
    lines.append("```")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Generate Mermaid visualization from DEPENDENCIES.yaml"
    )

    parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print to stdout instead of writing to file"
    )

    args = parser.parse_args()

    try:
        deps = load_dependencies()
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)

    content = generate_full_graph(deps)

    if args.stdout:
        print(content)
    else:
        output_file = get_deps_dir() / "DEPENDENCY_GRAPH.md"
        output_file.write_text(content, encoding="utf-8")

        print_header("Dependency Graph Generated")
        print_success(f"Written to: {output_file}")
        print_info(f"Nodes: {len(deps.get('nodes', []))}")
        print_info(f"Edges: {len(deps.get('edges', []))}")
        print_info(f"Parameters: {len(deps.get('parameters', {}))}")


if __name__ == "__main__":
    main()
