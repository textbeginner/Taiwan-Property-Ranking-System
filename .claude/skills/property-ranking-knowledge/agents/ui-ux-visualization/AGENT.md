---
name: ui-ux-visualization-agent
description: |
  UI/UX and data visualization guidance for property ranking interfaces.
  Dashboard design, charts, maps, and user experience patterns.
parent: property-ranking-knowledge
version: 1.0.0
---

# UI/UX Visualization Sub-Agent

User interface and data visualization for property ranking systems.

## Available Topics

| Topic | File | Use For |
|-------|------|---------|
| Dashboard Design | `dashboard-design.md` | Streamlit, Gradio, layout patterns |
| Data Visualization | `data-visualization.md` | Plotly, charts, property maps |
| User Experience | `user-experience.md` | Interaction patterns, feedback |

## Quick Reference

### Recommended Stack
```
Prototyping: Streamlit (fastest to build)
ML-focused:  Gradio (model interaction)
Production:  React + FastAPI (scalable)
```

### Key Visualizations for Property Data
1. **Price Map**: Folium/Mapbox with price heatmap
2. **Comparison Chart**: Multi-scope prediction bars
3. **Trend Line**: Historical price trends
4. **Distribution**: Price histogram by district
5. **Ranking Table**: Sortable property list

### Design Principles
- **Data Density**: Show key metrics at a glance
- **Progressive Disclosure**: Details on demand
- **Actionable**: Clear next steps for users
- **Responsive**: Mobile-friendly for field use

## Topic Loading

To load a specific topic:
```
Read agents/ui-ux-visualization/{topic}.md
```

## Related Sub-Agents

- `data-engineering/` - Data for visualizations
- `ml-statistics/` - Model outputs to display
