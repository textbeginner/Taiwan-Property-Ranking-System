# Dependency Graph

> Auto-generated visualization of project dependencies.
> Last updated: 2026-02-08 17:13
> Regenerate with: `/deps-visualize` or `python .deps/scripts/deps_visualize.py`

---

## Document Dependencies

Shows relationships between specification documents, configuration, and documentation.

```mermaid
graph TD
    subgraph "Core Specifications"
        project_knowledge_base["PROJECT KNOWLEDGE BASE<br/><i>Master specification document </i>"]
        code_templates["CODE TEMPLATES<br/><i>Implementation code templates </i>"]
        frozen_features["FROZEN FEATURES<br/><i>Deferred features documentatio</i>"]
    end
    subgraph "Configuration"
        claude_md["CLAUDE<br/><i>Claude Code guidance file - pr</i>"]
        skill_property_knowledge["SKILL<br/><i>Reference encyclopedia skill -</i>"]
    end
    subgraph "Documentation"
        readme["README<br/><i>Project overview and quick sta</i>"]
        agent_ml_statistics["AGENT<br/><i>ML/Statistics knowledge domain</i>"]
        agent_software_engineering["AGENT<br/><i>Software engineering knowledge</i>"]
        agent_data_engineering["AGENT<br/><i>Data engineering knowledge dom</i>"]
        agent_taiwan_domain["AGENT<br/><i>Taiwan-specific knowledge doma</i>"]
    end

    %% Dependencies
    code_templates -->|"Templates imple"| project_knowledge_base
    claude_md -->|"CLAUDE.md constants "| project_knowledge_base
    frozen_features -->|"Frozen features"| project_knowledge_base
    readme -->|"README summariz"| claude_md
    skill_property_knowledge -->|"Skill provides "| project_knowledge_base
    agent_ml_statistics -->|"Provides ML/sta"| project_knowledge_base
    agent_taiwan_domain -->|"Provides Taiwan"| project_knowledge_base

    %% Styling
    style project_knowledge_base fill:#e3f2fd,stroke:#1976d2
    style code_templates fill:#e3f2fd,stroke:#1976d2
    style frozen_features fill:#e3f2fd,stroke:#1976d2
    style claude_md fill:#f3e5f5,stroke:#7b1fa2
    style readme fill:#e8f5e9,stroke:#388e3c
    style skill_property_knowledge fill:#f3e5f5,stroke:#7b1fa2
    style agent_ml_statistics fill:#e8f5e9,stroke:#388e3c
    style agent_software_engineering fill:#e8f5e9,stroke:#388e3c
    style agent_data_engineering fill:#e8f5e9,stroke:#388e3c
    style agent_taiwan_domain fill:#e8f5e9,stroke:#388e3c
```

---

## Parameter Synchronization

Shows which files share synchronized parameters.

```mermaid
graph LR
    subgraph "PING_TO_SQM = 3.30579"
        PPINGTOSQM_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 6: Critical "]
        PPINGTOSQM_1["CLAUDE.md<br/>Critical Constants"]
    end
    PPINGTOSQM_0 <-->|sync| PPINGTOSQM_1
```

```mermaid
graph LR
    subgraph "WAN = 10000"
        PWAN_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 6: Critical "]
        PWAN_1["CLAUDE.md<br/>Critical Constants"]
    end
    PWAN_0 <-->|sync| PWAN_1
```

```mermaid
graph LR
    subgraph "URGENCY_FRESH = 7"
        PURGENCYFRESH_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 6: Critical "]
        PURGENCYFRESH_1["CLAUDE.md<br/>Critical Constants"]
    end
    PURGENCYFRESH_0 <-->|sync| PURGENCYFRESH_1
```

```mermaid
graph LR
    subgraph "URGENCY_NORMAL = 30"
        PURGENCYNORMAL_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 6: Critical "]
        PURGENCYNORMAL_1["CLAUDE.md<br/>Critical Constants"]
    end
    PURGENCYNORMAL_0 <-->|sync| PURGENCYNORMAL_1
```

```mermaid
graph LR
    subgraph "URGENCY_AGING = 60"
        PURGENCYAGING_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 6: Critical "]
        PURGENCYAGING_1["CLAUDE.md<br/>Critical Constants"]
    end
    PURGENCYAGING_0 <-->|sync| PURGENCYAGING_1
```

```mermaid
graph LR
    subgraph "URGENCY_STALE = 90"
        PURGENCYSTALE_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 6: Critical "]
        PURGENCYSTALE_1["CLAUDE.md<br/>Critical Constants"]
    end
    PURGENCYSTALE_0 <-->|sync| PURGENCYSTALE_1
```

```mermaid
graph LR
    subgraph "QUALITY_GRADE_A = complex"
        PQUALITYGRADEA_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 3.3.5: Quali"]
        PQUALITYGRADEA_1["CLAUDE.md<br/>Critical Constants"]
    end
    PQUALITYGRADEA_0 <-->|sync| PQUALITYGRADEA_1
```

```mermaid
graph LR
    subgraph "QUALITY_GRADE_B = complex"
        PQUALITYGRADEB_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 3.3.5: Quali"]
        PQUALITYGRADEB_1["CLAUDE.md<br/>Critical Constants"]
    end
    PQUALITYGRADEB_0 <-->|sync| PQUALITYGRADEB_1
```

```mermaid
graph LR
    subgraph "QUALITY_GRADE_C = complex"
        PQUALITYGRADEC_0["PROJECT_KNOWLEDGE_BASE.md<br/>Section 3.3.5: Quali"]
        PQUALITYGRADEC_1["CLAUDE.md<br/>Critical Constants"]
    end
    PQUALITYGRADEC_0 <-->|sync| PQUALITYGRADEC_1
```

---

## Dependency Summary Table

| Source | Target | Type | Description |
|--------|--------|------|-------------|
| CODE_TEMPLATES.md | PROJECT_KNOWLEDGE_BASE.md | spec | Templates implement algorithms defined i |
| CLAUDE.md | PROJECT_KNOWLEDGE_BASE.md | param | CLAUDE.md constants and architecture mus |
| FROZEN_FEATURES.md | PROJECT_KNOWLEDGE_BASE.md | spec | Frozen features extracted from knowledge |
| README.md | CLAUDE.md | spec | README summarizes project info from CLAU |
| SKILL.md | PROJECT_KNOWLEDGE_BASE.md | spec | Skill provides reference for knowledge b |
| AGENT.md | PROJECT_KNOWLEDGE_BASE.md | spec | Provides ML/statistics reference for Sec |
| AGENT.md | PROJECT_KNOWLEDGE_BASE.md | spec | Provides Taiwan-specific reference for d |

---

## Legend

| Color | Meaning |
|-------|---------|
| Blue | Core specification |
| Purple | Configuration |
| Green | Documentation |
| Orange | Implementation |

| Arrow | Meaning |
|-------|---------|
| Solid | Active dependency |
| Dashed | Implementation/Test link |

---

## Regeneration

This file is auto-generated. To regenerate after modifying DEPENDENCIES.yaml:

```bash
python .deps/scripts/deps_visualize.py
```

Or use the Claude command:
```
/deps-visualize
```