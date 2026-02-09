#!/usr/bin/env python3
"""
Dependencies Check System - Main Validation Script
Validates consistency between documented dependencies and actual files.

Usage:
    python deps_check.py                    # Full validation
    python deps_check.py --status           # Quick status summary
    python deps_check.py --scan-untracked   # Find untracked files
    python deps_check.py --file <path>      # Check specific file
    python deps_check.py --session-start    # Session start check
    python deps_check.py --session-end      # Session end check
    python deps_check.py --help             # Show help
"""

import argparse
import sys
import re
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from deps_utils import (
    get_project_root,
    get_deps_dir,
    load_dependencies,
    find_node_by_path,
    find_dependent_files,
    find_dependencies,
    get_parameter_locations,
    should_ignore_file,
    get_trackable_pattern,
    path_to_id,
    print_header,
    print_success,
    print_warning,
    print_error,
    print_info,
)


def check_file_exists(deps: dict) -> list[dict]:
    """Check all referenced files exist."""
    issues = []
    project_root = get_project_root()

    for node in deps.get("nodes", []):
        file_path = project_root / node["path"]
        exists = file_path.exists() or file_path.is_dir()

        if not exists:
            # Determine severity based on type
            is_future = "src/" in node["path"] or "tests/" in node["path"]
            severity = "info" if is_future else "warning"

            issues.append({
                "type": "missing_file",
                "severity": severity,
                "node_id": node["id"],
                "path": node["path"],
                "message": f"File not found: {node['path']}"
            })

    return issues


def check_parameter_consistency(deps: dict) -> list[dict]:
    """Check parameters are consistent across all locations."""
    issues = []
    project_root = get_project_root()

    for param_name, param_info in deps.get("parameters", {}).items():
        expected_value = param_info["value"]
        locations = param_info.get("locations", [])

        values_found = {}

        for location in locations:
            file_path = project_root / location["file"]

            if not file_path.exists():
                # File doesn't exist yet (future code)
                continue

            try:
                content = file_path.read_text(encoding="utf-8")

                # Try to find the parameter value in the file
                # This is a simplified check - could be enhanced
                if isinstance(expected_value, (int, float)):
                    # Look for the numeric value
                    pattern = rf"{param_name}\s*[=:]\s*({re.escape(str(expected_value))})"
                    match = re.search(pattern, content, re.IGNORECASE)
                    if match:
                        values_found[location["file"]] = expected_value
                    else:
                        # Try to find any value for this parameter
                        pattern2 = rf"{param_name}\s*[=:]\s*([\d.]+)"
                        match2 = re.search(pattern2, content, re.IGNORECASE)
                        if match2:
                            values_found[location["file"]] = float(match2.group(1))
                elif isinstance(expected_value, dict):
                    # For complex values, just check if the parameter name exists
                    if param_name.lower() in content.lower():
                        values_found[location["file"]] = "found"
                else:
                    # String value
                    if str(expected_value) in content:
                        values_found[location["file"]] = expected_value

            except Exception as e:
                issues.append({
                    "type": "read_error",
                    "severity": "error",
                    "param": param_name,
                    "path": location["file"],
                    "message": f"Error reading {location['file']}: {e}"
                })

        # Check for mismatches
        unique_values = set(str(v) for v in values_found.values())
        if len(unique_values) > 1:
            issues.append({
                "type": "param_mismatch",
                "severity": "warning",
                "param": param_name,
                "expected": expected_value,
                "found": values_found,
                "message": f"Parameter {param_name} has inconsistent values"
            })

    return issues


def check_circular_dependencies(deps: dict) -> list[dict]:
    """Check for circular dependencies."""
    issues = []

    # Build adjacency list
    graph = {}
    for node in deps.get("nodes", []):
        graph[node["id"]] = []

    for edge in deps.get("edges", []):
        if edge["from"] in graph:
            graph[edge["from"]].append(edge["to"])

    # DFS to detect cycles
    visited = set()
    rec_stack = set()
    cycle_path = []

    def dfs(node_id: str, path: list) -> bool:
        visited.add(node_id)
        rec_stack.add(node_id)
        path.append(node_id)

        for neighbor in graph.get(node_id, []):
            if neighbor not in visited:
                if dfs(neighbor, path):
                    return True
            elif neighbor in rec_stack:
                # Found cycle
                cycle_start = path.index(neighbor)
                cycle_path.extend(path[cycle_start:])
                cycle_path.append(neighbor)
                return True

        path.pop()
        rec_stack.remove(node_id)
        return False

    for node_id in graph:
        if node_id not in visited:
            if dfs(node_id, []):
                issues.append({
                    "type": "circular_dependency",
                    "severity": "error",
                    "cycle": cycle_path.copy(),
                    "message": f"Circular dependency detected: {' -> '.join(cycle_path)}"
                })
                cycle_path.clear()

    return issues


def scan_untracked_files(deps: dict) -> list[dict]:
    """Find files that should be tracked but aren't."""
    untracked = []
    project_root = get_project_root()

    # Get already tracked paths
    tracked_paths = {node["path"] for node in deps.get("nodes", [])}

    # Get patterns from auto_tracking
    patterns = deps.get("auto_tracking", {}).get("patterns", [])

    if not deps.get("auto_tracking", {}).get("enabled", False):
        return untracked

    for pattern_config in patterns:
        pattern = pattern_config["pattern"]

        # Find matching files
        for file_path in project_root.glob(pattern):
            if file_path.is_file():
                relative_path = file_path.relative_to(project_root).as_posix()

                # Skip if already tracked
                if relative_path in tracked_paths:
                    continue

                # Skip if should be ignored
                if should_ignore_file(relative_path, deps):
                    continue

                untracked.append({
                    "path": relative_path,
                    "suggested_type": pattern_config.get("type", "implementation"),
                    "suggested_edges": pattern_config.get("suggest_edges_to", []),
                    "suggested_id": path_to_id(relative_path)
                })

    return untracked


def check_specific_file(file_path: str, deps: dict) -> dict:
    """Check dependencies for a specific file."""
    project_root = get_project_root()

    # Normalize path
    if Path(file_path).is_absolute():
        try:
            file_path = Path(file_path).relative_to(project_root).as_posix()
        except ValueError:
            pass

    result = {
        "file": file_path,
        "is_tracked": False,
        "node": None,
        "dependents": [],
        "dependencies": [],
        "parameters": []
    }

    # Find node
    node = find_node_by_path(file_path, deps)
    if node:
        result["is_tracked"] = True
        result["node"] = node

        # Find dependents (files that depend on this file)
        result["dependents"] = find_dependent_files(file_path, deps)

        # Find dependencies (files this file depends on)
        result["dependencies"] = find_dependencies(file_path, deps)

    # Find parameters in this file
    for param_name, param_info in deps.get("parameters", {}).items():
        for location in param_info.get("locations", []):
            if location["file"] == file_path:
                result["parameters"].append({
                    "name": param_name,
                    "value": param_info["value"],
                    "location": location
                })

    return result


def generate_report(issues: list, verbose: bool = False) -> str:
    """Generate human-readable report."""
    lines = []

    if not issues:
        lines.append("")
        lines.append("All dependencies validated successfully!")
        lines.append("")
        return "\n".join(lines)

    # Group by severity
    errors = [i for i in issues if i.get("severity") == "error"]
    warnings = [i for i in issues if i.get("severity") == "warning"]
    info = [i for i in issues if i.get("severity") == "info"]

    lines.append("")
    lines.append("Dependency Check Results")
    lines.append("-" * 40)

    if errors:
        lines.append("")
        lines.append(f"ERRORS ({len(errors)}):")
        for issue in errors:
            lines.append(f"  [{issue['type']}] {issue['message']}")

    if warnings:
        lines.append("")
        lines.append(f"WARNINGS ({len(warnings)}):")
        for issue in warnings:
            lines.append(f"  [{issue['type']}] {issue['message']}")

    if info and verbose:
        lines.append("")
        lines.append(f"INFO ({len(info)}):")
        for issue in info:
            lines.append(f"  [{issue['type']}] {issue['message']}")

    lines.append("")
    lines.append(f"Summary: {len(errors)} errors, {len(warnings)} warnings, {len(info)} info")
    lines.append("")

    return "\n".join(lines)


def print_status_summary(deps: dict) -> None:
    """Print a quick status summary."""
    print_header("Dependencies Status")

    nodes = deps.get("nodes", [])
    edges = deps.get("edges", [])
    params = deps.get("parameters", {})

    print_info(f"Tracked nodes: {len(nodes)}")
    print_info(f"Tracked edges: {len(edges)}")
    print_info(f"Tracked parameters: {len(params)}")

    # Quick validation
    issues = []
    issues.extend(check_file_exists(deps))
    issues.extend(check_parameter_consistency(deps))

    errors = [i for i in issues if i.get("severity") == "error"]
    warnings = [i for i in issues if i.get("severity") == "warning"]

    if errors:
        print_error(f"Errors: {len(errors)}")
    else:
        print_success("No errors")

    if warnings:
        print_warning(f"Warnings: {len(warnings)}")
    else:
        print_success("No warnings")


def print_file_check(file_path: str, deps: dict) -> None:
    """Print dependency check for a specific file."""
    result = check_specific_file(file_path, deps)

    print_header(f"File: {result['file']}")

    if not result["is_tracked"]:
        print_warning("This file is not tracked in DEPENDENCIES.yaml")

        # Check if it matches a trackable pattern
        pattern = get_trackable_pattern(result["file"], deps)
        if pattern:
            print_info(f"Matches pattern: {pattern['pattern']}")
            print_info("Consider adding it with /deps-update")
        return

    node = result["node"]
    print_info(f"Node ID: {node['id']}")
    print_info(f"Type: {node['type']}")
    print_info(f"Description: {node.get('description', 'N/A')}")

    if result["dependents"]:
        print("")
        print_info("Files that depend on this file:")
        for dep in result["dependents"]:
            edge = dep["edge"]
            print_info(f"  {dep['node']['path']} ({edge['type']})")
            print_info(f"    Reason: {edge.get('description', 'N/A')}")

    if result["dependencies"]:
        print("")
        print_info("Files this file depends on:")
        for dep in result["dependencies"]:
            edge = dep["edge"]
            print_info(f"  {dep['node']['path']} ({edge['type']})")

    if result["parameters"]:
        print("")
        print_info("Parameters in this file:")
        for param in result["parameters"]:
            print_info(f"  {param['name']} = {param['value']}")


def print_untracked_files(deps: dict) -> None:
    """Print untracked files that should be considered for tracking."""
    print_header("Untracked Files")

    untracked = scan_untracked_files(deps)

    if not untracked:
        print_success("No untracked files found matching auto_tracking patterns")
        return

    print_warning(f"Found {len(untracked)} untracked file(s):")
    print("")

    for item in untracked:
        print_info(f"  {item['path']}")
        print_info(f"    Suggested ID: {item['suggested_id']}")
        print_info(f"    Suggested type: {item['suggested_type']}")
        if item["suggested_edges"]:
            print_info(f"    Suggested edges to: {', '.join(item['suggested_edges'])}")
        print("")

    print_info("Use /deps-update to add these files to tracking")


def session_start_check(deps: dict) -> None:
    """Run checks at session start."""
    print_header("Session Start - Dependency Check")

    # Check for pending updates
    pending_file = get_deps_dir() / "PENDING_UPDATES.md"
    if pending_file.exists():
        content = pending_file.read_text(encoding="utf-8")
        if "## Pending Updates" in content and "Status: Pending" in content:
            print_warning("There are pending dependency updates from previous sessions")
            print_info("Run /deps-status to see details")
            return

    # Quick validation
    issues = []
    issues.extend(check_file_exists(deps))
    issues.extend(check_parameter_consistency(deps))

    errors = [i for i in issues if i.get("severity") == "error"]
    warnings = [i for i in issues if i.get("severity") == "warning"]

    if errors or warnings:
        print_warning("Dependency issues detected:")
        for issue in errors + warnings:
            severity = "ERROR" if issue["severity"] == "error" else "WARNING"
            print_info(f"  [{severity}] {issue['message']}")
    else:
        print_success("All dependencies are consistent")


def session_end_check(deps: dict) -> None:
    """Run checks at session end."""
    print_header("Session End - Final Dependency Check")

    # Full validation
    issues = []
    issues.extend(check_file_exists(deps))
    issues.extend(check_parameter_consistency(deps))
    issues.extend(check_circular_dependencies(deps))

    errors = [i for i in issues if i.get("severity") == "error"]
    warnings = [i for i in issues if i.get("severity") == "warning"]

    if errors:
        print_error(f"Session ending with {len(errors)} error(s)")
        for issue in errors:
            print_info(f"  {issue['message']}")
    elif warnings:
        print_warning(f"Session ending with {len(warnings)} warning(s)")
        print_info("Consider addressing these before next session")
    else:
        print_success("All dependencies validated - session complete")


def main():
    parser = argparse.ArgumentParser(
        description="Dependencies Check System - Validation Script",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python deps_check.py                    Full validation
  python deps_check.py --status           Quick status summary
  python deps_check.py --scan-untracked   Find untracked files
  python deps_check.py --file README.md   Check specific file
        """
    )

    parser.add_argument(
        "--status", "-s",
        action="store_true",
        help="Show quick status summary"
    )
    parser.add_argument(
        "--scan-untracked",
        action="store_true",
        help="Scan for untracked files"
    )
    parser.add_argument(
        "--file", "-f",
        type=str,
        help="Check dependencies for a specific file"
    )
    parser.add_argument(
        "--session-start",
        action="store_true",
        help="Run session start checks"
    )
    parser.add_argument(
        "--session-end",
        action="store_true",
        help="Run session end checks"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Show verbose output including info messages"
    )

    args = parser.parse_args()

    try:
        deps = load_dependencies()
    except FileNotFoundError as e:
        print_error(f"Error: {e}")
        sys.exit(1)

    # Handle different modes
    if args.status:
        print_status_summary(deps)
    elif args.scan_untracked:
        print_untracked_files(deps)
    elif args.file:
        print_file_check(args.file, deps)
    elif args.session_start:
        session_start_check(deps)
    elif args.session_end:
        session_end_check(deps)
    else:
        # Full validation
        print_header("Full Dependency Validation")

        all_issues = []
        all_issues.extend(check_file_exists(deps))
        all_issues.extend(check_parameter_consistency(deps))
        all_issues.extend(check_circular_dependencies(deps))

        report = generate_report(all_issues, verbose=args.verbose)
        print(report)

        # Exit with error code if critical issues found
        errors = [i for i in all_issues if i.get("severity") == "error"]
        sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
