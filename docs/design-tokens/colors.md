# Color Design Tokens

**Version**: 1.0.0
**Last Updated**: 2026-02-09
**Parent Document**: [UI_UX_DESIGN_PLAN.md](../UI_UX_DESIGN_PLAN.md)

---

## Core Semantic Palette

```css
:root {
  /* ===== PRIMARY - Professional Blue (trust, reliability) ===== */
  --primary: 221.2 83.2% 53.3%;        /* #3B82F6 */
  --primary-foreground: 210 40% 98%;   /* White text on primary */

  /* ===== SECONDARY - Neutral Gray ===== */
  --secondary: 210 40% 96.1%;
  --secondary-foreground: 222.2 47.4% 11.2%;

  /* ===== BACKGROUND & SURFACE ===== */
  --background: 0 0% 100%;             /* White */
  --foreground: 222.2 84% 4.9%;        /* Near black */
  --card: 0 0% 100%;
  --card-foreground: 222.2 84% 4.9%;

  /* ===== MUTED (subtle backgrounds) ===== */
  --muted: 210 40% 96.1%;              /* Light gray */
  --muted-foreground: 215.4 16.3% 46.9%; /* Medium gray text */

  /* ===== BORDER & INPUT ===== */
  --border: 214.3 31.8% 91.4%;
  --input: 214.3 31.8% 91.4%;
  --ring: 221.2 83.2% 53.3%;           /* Focus ring = primary */

  /* ===== SEMANTIC STATUS COLORS ===== */
  --success: 142.1 76.2% 36.3%;        /* #22C55E - Green */
  --success-muted: 142.1 76.2% 94%;

  --warning: 38 92% 50%;               /* #F59E0B - Amber */
  --warning-muted: 38 92% 95%;

  --destructive: 0 84.2% 60.2%;        /* #EF4444 - Red */
  --destructive-muted: 0 84.2% 95%;

  --info: 199 89% 48%;                 /* #0EA5E9 - Sky blue */
  --info-muted: 199 89% 95%;

  /* ===== BORDER RADIUS ===== */
  --radius: 0.75rem;                   /* 12px - Apple "Liquid Glass" */
}
```

---

## Dark Mode

```css
.dark {
  --background: 222.2 84% 4.9%;
  --foreground: 210 40% 98%;
  --card: 222.2 84% 6.9%;
  --card-foreground: 210 40% 98%;
  --muted: 217.2 32.6% 17.5%;
  --muted-foreground: 215 20.2% 65.1%;
  --border: 217.2 32.6% 17.5%;

  /* Glass effect in dark mode */
  --glass-bg: rgba(30, 30, 30, 0.72);
  --glass-border: rgba(255, 255, 255, 0.08);
}
```

---

## Investment-Specific Colors

| Purpose | Light Mode | Dark Mode | Use Case |
|---------|------------|-----------|----------|
| **Below Market** | `#22C55E` (green) | `#4ADE80` | Good deal, positive diff_pct |
| **At Market** | `#F59E0B` (amber) | `#FBBF24` | Fair price, neutral |
| **Above Market** | `#EF4444` (red) | `#F87171` | Poor deal, negative |
| **High Confidence** | `#3B82F6` (blue) | `#60A5FA` | ML prediction reliable |
| **Low Confidence** | `#9CA3AF` (gray) | `#6B7280` | ML prediction uncertain |

---

## Pipeline Status Colors (CRM)

```css
:root {
  --pipeline-tracking: 199 89% 48%;      /* Blue - 追蹤中 */
  --pipeline-contacted: 262 83% 58%;     /* Purple - 已聯繫 */
  --pipeline-negotiating: 38 92% 50%;    /* Amber - 議價中 */
  --pipeline-purchased: 142.1 76.2% 36.3%; /* Green - 已購買 */
  --pipeline-abandoned: 220 9% 46%;      /* Gray - 已捨棄 */
}
```

---

## Listing Urgency Tier Colors

Based on true listing age (days since first seen via property_fingerprint):

```css
:root {
  /* 5 Urgency Tiers - Aligned with PROJECT_KNOWLEDGE_BASE 4.1.2 */
  --urgency-fresh: 142.1 76.2% 36.3%;    /* Green #22C55E - < 7 days */
  --urgency-normal: 217 91% 60%;         /* Blue #3B82F6 - 7-30 days */
  --urgency-aging: 38 92% 50%;           /* Amber #F59E0B - 30-60 days */
  --urgency-stale: 25 95% 53%;           /* Orange #F97316 - 60-90 days */
  --urgency-very-stale: 0 84% 60%;       /* Red #EF4444 - > 90 days */
}
```

| Tier | Days | Label | Color | Badge |
|------|------|-------|-------|-------|
| FRESH | < 7 | 新上架 | Green | New |
| NORMAL | 7-30 | 正常期 | Blue | - |
| AGING | 30-60 | 老化中 | Amber | Clock |
| STALE | 60-90 | 滯銷中 | Orange | Warning |
| VERY_STALE | > 90 | 長期滯銷 | Red | Alert |

---

## Ranking Score Gradient

```css
:root {
  --rank-excellent: 142.1 76.2% 36.3%; /* 90-100: Deep Green */
  --rank-good: 142.1 60% 50%;          /* 70-89: Light Green */
  --rank-moderate: 38 92% 50%;         /* 50-69: Amber */
  --rank-poor: 25 95% 53%;             /* 30-49: Orange */
  --rank-bad: 0 84.2% 60.2%;           /* 0-29: Red */
}
```

---

## Map Choropleth Colors (Price per 坪)

```css
/* Sequential blue scale for price heat maps */
:root {
  --choropleth-1: #DBEAFE; /* Lowest quartile */
  --choropleth-2: #93C5FD; /* Q2 */
  --choropleth-3: #60A5FA; /* Q3 */
  --choropleth-4: #3B82F6; /* Q4 */
  --choropleth-5: #1D4ED8; /* Highest quartile */
}
```

---

## Multi-Source Platform Colors

```css
:root {
  /* Platform badge colors */
  --source-591: 221.2 83.2% 53.3%;     /* Primary Blue */
  --source-rakuya: 142.1 76.2% 36.3%;  /* Green */
  --source-leju: 262 83% 58%;          /* Purple */
  --source-houseprice: 38 92% 50%;     /* Amber */
  --source-housefun: 199 89% 48%;      /* Sky Blue */
}
```

---

## Liquid Glass Effects

```css
:root {
  /* Frosted glass backgrounds */
  --glass-bg: rgba(255, 255, 255, 0.72);
  --glass-border: rgba(255, 255, 255, 0.18);
  --glass-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);

  /* Elevation levels */
  --elevation-1: 0 1px 2px rgba(0, 0, 0, 0.05);
  --elevation-2: 0 4px 12px rgba(0, 0, 0, 0.08);
  --elevation-3: 0 8px 24px rgba(0, 0, 0, 0.12);
  --elevation-overlay: 0 16px 48px rgba(0, 0, 0, 0.16);
}
```

---

*Design Token Reference - Colors*
*Related: [typography.md](./typography.md) | [spacing.md](./spacing.md) | [animation.md](./animation.md)*
