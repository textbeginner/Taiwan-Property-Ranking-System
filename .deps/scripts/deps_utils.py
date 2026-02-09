#!/usr/bin/env python3
"""
Dependencies Check System - Shared Utilities
Provides common functions for dependency validation scripts.
"""

import re
import yaml
from pathlib import Path
from typing import Any
from datetime import datetime


def get_project_root() -> Path:
    """Get the project root directory."""
    # .deps/scripts/deps_utils.py -> project root
    return Path(__file__).parent.parent.parent


def get_deps_dir() -> Path:
    """Get the .deps directory."""
    return get_project_root() / ".deps"


def load_dependencies() -> dict:
    """Load DEPENDENCIES.yaml."""
    deps_file = get_deps_dir() / "DEPENDENCIES.yaml"
    if not deps_file.exists():
        raise FileNotFoundError(f"DEPENDENCIES.yaml not found at {deps_file}")

    with open(deps_file, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def save_dependencies(deps: dict) -> None:
    """Save DEPENDENCIES.yaml."""
    deps_file = get_deps_dir() / "DEPENDENCIES.yaml"
    deps["last_updated"] = datetime.now().strftime("%Y-%m-%d")

    with open(deps_file, "w", encoding="utf-8") as f:
        yaml.dump(deps, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


def path_to_id(file_path: str) -> str:
    """Convert a file path to a node ID."""
    # src/ml/ensemble.py -> src_ml_ensemble
    path = Path(file_path)
    name = path.stem  # Remove extension
    parts = list(path.parts[:-1]) + [name]  # Include parent dirs
    return "_".join(parts).replace("-", "_").replace(".", "_")


def id_to_path(node_id: str, deps: dict) -> str | None:
    """Look up file path from node ID."""
    for node in deps.get("nodes", []):
        if node["id"] == node_id:
            return node["path"]
    return None


def find_node_by_path(file_path: str, deps: dict) -> dict | None:
    """Find a node by its file path."""
    # Normalize path
    normalized = Path(file_path).as_posix()
    for node in deps.get("nodes", []):
        if Path(node["path"]).as_posix() == normalized:
            return node
    return None


def find_edges_from(node_id: str, deps: dict) -> list[dict]:
    """Find all edges where node_id is the source."""
    return [e for e in deps.get("edges", []) if e["from"] == node_id]


def find_edges_to(node_id: str, deps: dict) -> list[dict]:
    """Find all edges where node_id is the target."""
    return [e for e in deps.get("edges", []) if e["to"] == node_id]


def find_dependent_files(file_path: str, deps: dict) -> list[dict]:
    """Find files that depend on the given file."""
    node = find_node_by_path(file_path, deps)
    if not node:
        return []

    dependents = []
    for edge in find_edges_to(node["id"], deps):
        source_node = next(
            (n for n in deps.get("nodes", []) if n["id"] == edge["from"]), None
        )
        if source_node:
            dependents.append(
                {
                    "node": source_node,
                    "edge": edge,
                }
            )
    return dependents


def find_dependencies(file_path: str, deps: dict) -> list[dict]:
    """Find files that the given file depends on."""
    node = find_node_by_path(file_path, deps)
    if not node:
        return []

    dependencies = []
    for edge in find_edges_from(node["id"], deps):
        target_node = next(
            (n for n in deps.get("nodes", []) if n["id"] == edge["to"]), None
        )
        if target_node:
            dependencies.append(
                {
                    "node": target_node,
                    "edge": edge,
                }
            )
    return dependencies


def get_parameter_locations(param_name: str, deps: dict) -> list[dict]:
    """Get all locations where a parameter is defined."""
    params = deps.get("parameters", {})
    if param_name in params:
        return params[param_name].get("locations", [])
    return []


def extract_python_imports(content: str) -> list[str]:
    """Extract import statements from Python code."""
    imports = []

    # Match 'import X' and 'from X import Y'
    import_pattern = r"^(?:from\s+(\S+)|import\s+(\S+))"

    for line in content.split("\n"):
        line = line.strip()
        match = re.match(import_pattern, line)
        if match:
            module = match.group(1) or match.group(2)
            if module:
                # Get top-level module
                imports.append(module.split(".")[0])

    return list(set(imports))


def extract_markdown_references(content: str) -> list[str]:
    """Extract file references from markdown content."""
    references = []

    # Match [text](path) links
    link_pattern = r"\[([^\]]+)\]\(([^)]+)\)"
    for match in re.finditer(link_pattern, content):
        path = match.group(2)
        if not path.startswith("http") and not path.startswith("#"):
            references.append(path)

    return references


def should_ignore_file(file_path: str, deps: dict) -> bool:
    """Check if a file should be ignored based on auto_tracking.ignore patterns."""
    ignore_patterns = deps.get("auto_tracking", {}).get("ignore", [])

    path = Path(file_path)

    for pattern in ignore_patterns:
        # Convert glob pattern to regex
        if path.match(pattern):
            return True
        # Also check with ** prefix for nested patterns
        if "**" in pattern:
            regex = pattern.replace("**", ".*").replace("*", "[^/]*")
            if re.match(regex, str(path)):
                return True

    return False


def get_trackable_pattern(file_path: str, deps: dict) -> dict | None:
    """Get the auto_tracking pattern that matches this file."""
    patterns = deps.get("auto_tracking", {}).get("patterns", [])

    path = Path(file_path)

    for pattern_config in patterns:
        pattern = pattern_config["pattern"]
        if path.match(pattern):
            return pattern_config

    return None


def format_timestamp(dt: datetime = None) -> str:
    """Format a datetime for display."""
    if dt is None:
        dt = datetime.now()
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def parse_timestamp(ts_str: str) -> datetime:
    """Parse a timestamp string."""
    return datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")


def print_header(title: str, char: str = "=") -> None:
    """Print a formatted header."""
    print()
    print(char * 60)
    print(f"  {title}")
    print(char * 60)


def print_success(message: str) -> None:
    """Print a success message."""
    print(f"  {message}")


def print_warning(message: str) -> None:
    """Print a warning message."""
    print(f"  {message}")


def print_error(message: str) -> None:
    """Print an error message."""
    print(f"  {message}")


def print_info(message: str) -> None:
    """Print an info message."""
    print(f"  {message}")


# Color codes for terminal output (optional, degrades gracefully)
class Colors:
    """ANSI color codes for terminal output."""

    RESET = "\033[0m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    BOLD = "\033[1m"

    @classmethod
    def disable(cls):
        """Disable colors (for non-terminal output)."""
        cls.RESET = ""
        cls.GREEN = ""
        cls.YELLOW = ""
        cls.RED = ""
        cls.BLUE = ""
        cls.BOLD = ""


def colorize(text: str, color: str) -> str:
    """Apply color to text."""
    return f"{color}{text}{Colors.RESET}"


if __name__ == "__main__":
    # Quick test
    print("Dependencies Check System - Utilities")
    print(f"Project root: {get_project_root()}")
    print(f"Deps dir: {get_deps_dir()}")

    try:
        deps = load_dependencies()
        print(f"Loaded {len(deps.get('nodes', []))} nodes")
        print(f"Loaded {len(deps.get('edges', []))} edges")
        print(f"Loaded {len(deps.get('parameters', {}))} parameters")
    except FileNotFoundError as e:
        print(f"Error: {e}")
