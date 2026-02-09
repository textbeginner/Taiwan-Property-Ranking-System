#!/usr/bin/env python3
"""
Dependencies Check System - Update Helper Script
Helps add or modify dependency entries in DEPENDENCIES.yaml.

Usage:
    python deps_update.py --add-node <path>     # Add a new node
    python deps_update.py --add-edge <from> <to> # Add a new edge
    python deps_update.py --list-nodes          # List all nodes
    python deps_update.py --list-edges          # List all edges
    python deps_update.py --show-template       # Show entry templates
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
    save_dependencies,
    path_to_id,
    find_node_by_path,
    get_trackable_pattern,
    extract_python_imports,
    print_header,
    print_success,
    print_warning,
    print_error,
    print_info,
)


def list_nodes(deps: dict) -> None:
    """List all tracked nodes."""
    print_header("Tracked Nodes")

    nodes = deps.get("nodes", [])
    if not nodes:
        print_info("No nodes tracked yet")
        return

    # Group by type
    by_type = {}
    for node in nodes:
        node_type = node.get("type", "unknown")
        if node_type not in by_type:
            by_type[node_type] = []
        by_type[node_type].append(node)

    for node_type, type_nodes in sorted(by_type.items()):
        print(f"\n  {node_type.upper()} ({len(type_nodes)})")
        print("  " + "-" * 40)
        for node in type_nodes:
            print(f"    {node['id']}")
            print(f"      Path: {node['path']}")
            if node.get("description"):
                print(f"      Desc: {node['description'][:50]}")


def list_edges(deps: dict) -> None:
    """List all tracked edges."""
    print_header("Tracked Edges")

    edges = deps.get("edges", [])
    if not edges:
        print_info("No edges tracked yet")
        return

    # Group by type
    by_type = {}
    for edge in edges:
        edge_type = edge.get("type", "unknown")
        if edge_type not in by_type:
            by_type[edge_type] = []
        by_type[edge_type].append(edge)

    for edge_type, type_edges in sorted(by_type.items()):
        print(f"\n  {edge_type.upper()} ({len(type_edges)})")
        print("  " + "-" * 40)
        for edge in type_edges:
            print(f"    {edge['from']} -> {edge['to']}")
            if edge.get("description"):
                print(f"      {edge['description'][:50]}")


def add_node(file_path: str, deps: dict, node_type: str = None, description: str = None) -> dict:
    """Add a new node to DEPENDENCIES.yaml."""
    project_root = get_project_root()

    # Normalize path
    if Path(file_path).is_absolute():
        try:
            file_path = Path(file_path).relative_to(project_root).as_posix()
        except ValueError:
            pass

    # Check if already tracked
    existing = find_node_by_path(file_path, deps)
    if existing:
        print_warning(f"File already tracked as: {existing['id']}")
        return existing

    # Determine type from pattern if not provided
    if not node_type:
        pattern = get_trackable_pattern(file_path, deps)
        if pattern:
            node_type = pattern.get("type", "implementation")
        else:
            # Guess from path
            if file_path.endswith(".py"):
                if "test" in file_path.lower():
                    node_type = "test"
                else:
                    node_type = "implementation"
            elif file_path.endswith(".md"):
                if file_path.upper() == file_path or "CLAUDE" in file_path.upper():
                    node_type = "configuration"
                else:
                    node_type = "documentation"
            else:
                node_type = "documentation"

    # Generate node ID
    node_id = path_to_id(file_path)

    # Generate description if not provided
    if not description:
        file_full_path = project_root / file_path
        if file_full_path.exists():
            if file_path.endswith(".py"):
                try:
                    content = file_full_path.read_text(encoding="utf-8")
                    # Try to extract docstring
                    import re
                    docstring_match = re.search(r'"""([^"]+)"""', content)
                    if docstring_match:
                        description = docstring_match.group(1).strip()[:60]
                except Exception:
                    pass
            elif file_path.endswith(".md"):
                try:
                    content = file_full_path.read_text(encoding="utf-8")
                    # Get first non-empty line after title
                    lines = content.split("\n")
                    for line in lines[1:]:
                        line = line.strip()
                        if line and not line.startswith("#"):
                            description = line[:60]
                            break
                except Exception:
                    pass

        if not description:
            description = f"Auto-added: {Path(file_path).name}"

    # Create node
    new_node = {
        "id": node_id,
        "path": file_path,
        "type": node_type,
        "description": description
    }

    # Add to deps
    if "nodes" not in deps:
        deps["nodes"] = []
    deps["nodes"].append(new_node)

    print_success(f"Added node: {node_id}")
    print_info(f"  Path: {file_path}")
    print_info(f"  Type: {node_type}")
    print_info(f"  Description: {description}")

    return new_node


def add_edge(from_id: str, to_id: str, deps: dict, edge_type: str = None, description: str = None) -> dict:
    """Add a new edge to DEPENDENCIES.yaml."""

    # Validate nodes exist
    from_node = next((n for n in deps.get("nodes", []) if n["id"] == from_id), None)
    to_node = next((n for n in deps.get("nodes", []) if n["id"] == to_id), None)

    if not from_node:
        print_error(f"Source node not found: {from_id}")
        print_info("Available nodes:")
        for n in deps.get("nodes", []):
            print_info(f"  {n['id']}")
        return None

    if not to_node:
        print_error(f"Target node not found: {to_id}")
        print_info("Available nodes:")
        for n in deps.get("nodes", []):
            print_info(f"  {n['id']}")
        return None

    # Check if edge already exists
    existing = next(
        (e for e in deps.get("edges", []) if e["from"] == from_id and e["to"] == to_id),
        None
    )
    if existing:
        print_warning(f"Edge already exists: {from_id} -> {to_id}")
        return existing

    # Determine edge type if not provided
    if not edge_type:
        from_type = from_node.get("type", "")
        to_type = to_node.get("type", "")

        if from_type == "test":
            edge_type = "test"
        elif from_type == "implementation" and to_type == "specification":
            edge_type = "impl"
        elif from_type == "configuration":
            edge_type = "param"
        else:
            edge_type = "spec"

    # Generate description if not provided
    if not description:
        description = f"{from_node['path']} depends on {to_node['path']}"

    # Create edge
    new_edge = {
        "from": from_id,
        "to": to_id,
        "type": edge_type,
        "description": description
    }

    # Add to deps
    if "edges" not in deps:
        deps["edges"] = []
    deps["edges"].append(new_edge)

    print_success(f"Added edge: {from_id} -> {to_id}")
    print_info(f"  Type: {edge_type}")
    print_info(f"  Description: {description}")

    return new_edge


def suggest_edges_for_node(node: dict, deps: dict) -> list[dict]:
    """Suggest edges for a newly added node."""
    suggestions = []
    project_root = get_project_root()

    node_type = node.get("type", "")
    node_path = node["path"]

    # Get pattern-based suggestions
    pattern = get_trackable_pattern(node_path, deps)
    if pattern:
        for target_id in pattern.get("suggest_edges_to", []):
            if target_id == "corresponding_source":
                # For test files, find corresponding source
                if "test" in node_path.lower():
                    src_path = node_path.replace("tests/", "src/").replace("test_", "")
                    src_node = find_node_by_path(src_path, deps)
                    if src_node:
                        suggestions.append({
                            "from": node["id"],
                            "to": src_node["id"],
                            "type": "test",
                            "description": f"Tests {src_node['path']}"
                        })
            else:
                # Direct target
                target_node = next(
                    (n for n in deps.get("nodes", []) if n["id"] == target_id),
                    None
                )
                if target_node:
                    suggestions.append({
                        "from": node["id"],
                        "to": target_id,
                        "type": "impl" if node_type == "implementation" else "spec",
                        "description": f"Related to {target_node['path']}"
                    })

    # For Python files, analyze imports
    if node_path.endswith(".py"):
        file_path = project_root / node_path
        if file_path.exists():
            try:
                content = file_path.read_text(encoding="utf-8")
                imports = extract_python_imports(content)

                # Check if any imports match tracked nodes
                for imp in imports:
                    for other_node in deps.get("nodes", []):
                        if imp in other_node["path"]:
                            suggestions.append({
                                "from": node["id"],
                                "to": other_node["id"],
                                "type": "impl",
                                "description": f"Imports from {other_node['path']}"
                            })
            except Exception:
                pass

    return suggestions


def show_template() -> None:
    """Show template for adding dependencies."""
    print_header("Dependency Entry Templates")

    print("""
  NODE TEMPLATE:
  --------------
  - id: unique_snake_case_id
    path: relative/path/to/file.py
    type: implementation|specification|documentation|test|configuration
    description: "Brief description of what this file does"

  EDGE TEMPLATE:
  --------------
  - from: source_node_id
    to: target_node_id
    type: spec|impl|param|test|config
    description: "Why this dependency exists"

  PARAMETER TEMPLATE:
  -------------------
  PARAM_NAME:
    value: actual_value
    description: "What this parameter means"
    locations:
      - file: path/to/file1.md
        section: "Section Name"
      - file: path/to/file2.py
        variable: "VARIABLE_NAME"

  Edge Types:
  -----------
    spec   - Specification dependency (doc -> doc)
    impl   - Implementation of spec (code -> doc)
    param  - Parameter synchronization
    test   - Test coverage (test -> code)
    config - Configuration reference
    """)


def interactive_add_node(deps: dict) -> None:
    """Interactively add a node."""
    print_header("Add New Node")

    file_path = input("  File path (relative to project root): ").strip()
    if not file_path:
        print_error("File path is required")
        return

    node_type = input("  Type (implementation/specification/documentation/test/configuration) [auto]: ").strip()
    description = input("  Description [auto]: ").strip()

    node = add_node(
        file_path,
        deps,
        node_type=node_type if node_type else None,
        description=description if description else None
    )

    if node:
        # Suggest edges
        suggestions = suggest_edges_for_node(node, deps)
        if suggestions:
            print_info("\n  Suggested edges:")
            for i, sug in enumerate(suggestions):
                print_info(f"    {i+1}. {sug['from']} -> {sug['to']} ({sug['type']})")

            add_suggested = input("\n  Add suggested edges? (y/N/numbers): ").strip().lower()
            if add_suggested == "y":
                for sug in suggestions:
                    add_edge(sug["from"], sug["to"], deps, sug["type"], sug["description"])
            elif add_suggested and add_suggested != "n":
                try:
                    indices = [int(x.strip()) - 1 for x in add_suggested.split(",")]
                    for i in indices:
                        if 0 <= i < len(suggestions):
                            sug = suggestions[i]
                            add_edge(sug["from"], sug["to"], deps, sug["type"], sug["description"])
                except ValueError:
                    pass

        save_dependencies(deps)
        print_success("\n  Changes saved to DEPENDENCIES.yaml")


def main():
    parser = argparse.ArgumentParser(
        description="Dependencies Check System - Update Helper"
    )

    parser.add_argument(
        "--add-node",
        type=str,
        metavar="PATH",
        help="Add a new node for the specified file path"
    )
    parser.add_argument(
        "--add-edge",
        nargs=2,
        metavar=("FROM", "TO"),
        help="Add a new edge between two node IDs"
    )
    parser.add_argument(
        "--list-nodes",
        action="store_true",
        help="List all tracked nodes"
    )
    parser.add_argument(
        "--list-edges",
        action="store_true",
        help="List all tracked edges"
    )
    parser.add_argument(
        "--show-template",
        action="store_true",
        help="Show templates for adding entries"
    )
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Interactive mode for adding nodes"
    )
    parser.add_argument(
        "--type",
        type=str,
        help="Node type (for --add-node)"
    )
    parser.add_argument(
        "--description",
        type=str,
        help="Description (for --add-node or --add-edge)"
    )
    parser.add_argument(
        "--edge-type",
        type=str,
        help="Edge type (for --add-edge)"
    )

    args = parser.parse_args()

    if args.show_template:
        show_template()
        return

    try:
        deps = load_dependencies()
    except FileNotFoundError as e:
        print_error(f"Error: {e}")
        sys.exit(1)

    if args.list_nodes:
        list_nodes(deps)
    elif args.list_edges:
        list_edges(deps)
    elif args.add_node:
        node = add_node(args.add_node, deps, args.type, args.description)
        if node:
            save_dependencies(deps)
            print_success("Changes saved to DEPENDENCIES.yaml")
    elif args.add_edge:
        edge = add_edge(
            args.add_edge[0],
            args.add_edge[1],
            deps,
            args.edge_type,
            args.description
        )
        if edge:
            save_dependencies(deps)
            print_success("Changes saved to DEPENDENCIES.yaml")
    elif args.interactive:
        interactive_add_node(deps)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
