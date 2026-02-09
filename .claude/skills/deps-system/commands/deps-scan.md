---
name: deps-scan
description: "Scan for untracked files that match auto_tracking patterns. Use to find new files that should be added to dependency tracking."
---

# Dependency Scan Command

Find files in the project that should be tracked but aren't.

## Steps

1. **Run the scan**:
   ```bash
   python .deps/scripts/deps_check.py --scan-untracked
   ```

2. **Report findings**:
   - List each untracked file
   - Show suggested node ID
   - Show suggested type
   - Show suggested edges

3. **For each file found**, offer to:
   - Add it to tracking with `/deps-update`
   - Skip it (and optionally add to ignore list)

## What Gets Scanned

Based on patterns in DEPENDENCIES.yaml `auto_tracking` section:

| Pattern | Type | Auto-Suggested Edges |
|---------|------|---------------------|
| `src/**/*.py` | implementation | → project_knowledge_base, code_templates |
| `tests/**/*.py` | test | → corresponding src/ file |
| `docs/**/*.md` | documentation | → project_knowledge_base |
| `*.md` (root) | documentation | → claude_md |
| `.claude/**/*.md` | configuration | → claude_md |

## Ignored Files

These are never suggested (from `auto_tracking.ignore`):
- `__pycache__/`, `*.pyc`, `*.pyo`
- `node_modules/`
- `.git/`, `.venv/`
- `data/**`
- `models/**/*.joblib`, `*.pkl`
- `*.db`, `*.db-wal`, `*.db-shm`
- `.deps/**` (the tracking system itself)

## Example Output

```
UNTRACKED FILES

Found 2 untracked file(s):

  src/scraper/main.py
    Suggested ID: src_scraper_main
    Suggested type: implementation
    Suggested edges to: project_knowledge_base, code_templates

  tests/test_scraper.py
    Suggested ID: tests_test_scraper
    Suggested type: test
    Suggested edges to: corresponding_source

Use /deps-update to add these files to tracking
```

## After Scanning

If untracked files are found:
1. Ask user which ones to add
2. Use `/deps-update` for each approved file
3. Regenerate the graph with `/deps-visualize`
