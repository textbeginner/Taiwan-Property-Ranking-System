# Taiwan Property Ranking System
# Comprehensive UI/UX Design Plan

**Version**: 1.1.0
**Date**: 2026-02-09
**Status**: Design Complete - Ready for Implementation
**Alignment**: Synchronized with PROJECT_KNOWLEDGE_BASE.md and USER_REQUIREMENTS_ANALYSIS.md
**Target User**: Professional Taiwanese Real Estate Investor (Taoyuan City)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Design Philosophy & Principles](#2-design-philosophy--principles)
3. [Typography System](#3-typography-system)
4. [Color System](#4-color-system)
5. [Spacing & Layout System](#5-spacing--layout-system)
6. [Component Specifications](#6-component-specifications)
7. [Screen Layouts](#7-screen-layouts)
8. [Animation & Transitions](#8-animation--transitions)
9. [State Handling](#9-state-handling)
10. [Mobile Responsiveness](#10-mobile-responsiveness)
11. [Accessibility](#11-accessibility)
12. [Technology Stack](#12-technology-stack)
13. [Implementation Roadmap](#13-implementation-roadmap)
14. [References](#14-references)

---
(開發者： 請以非常專業的UI/UX和美術和設計心理學和設計師的視角，深入的研究並分析，那些可被收縮和展開的UI/UX介面，真的有必要嗎? 是否有更好的方式能展示？ 但同時仍能保持介面的整潔、布局的邏輯合理、視覺動向、美術構圖...等等。並且只有在真的非常必要的時候，才使用可收縮和展開的ui/ux設計，並且在使用可收縮和展開設計時，也要專業的考慮各種觀點角度的細節)


## 1. Executive Summary

### 1.1 Purpose

This document establishes the complete visual and interaction design system for the Taiwan Property Ranking System - a professional ML-powered real estate investment tool. The design follows **Apple Human Interface Guidelines (2025 "Liquid Glass")** principles optimized for data-intensive professional workflows.

### 1.2 User Profile

| Aspect | Details |
|--------|---------|
| **User Type** | Professional real estate investor |
| **Expertise** | Advanced - needs professional tools, not simplified consumer UI |
| **Geographic Focus** | Taoyuan City (桃園市) - 12 districts |
| **Investment Strategy** | Buy low-priced used houses, renovate, resell |
| **Decision Speed** | Must act fast - good deals disappear in 7 days |
| **Risk Tolerance** | Calculated risk-taker - needs confidence intervals, quality grades |

### 1.3 Core Value Proposition

The UI/UX must enable:
- **Faster deal identification**: Reduce time from 591 listing to purchase decision
- **Higher profit margins**: Find properties with maximum spread between purchase and resale
- **Reduced risk**: Transparent prediction logic to validate investment decisions
- **Operational efficiency**: Pre-computed data for instant analysis during active use

### 1.4 Design System Summary

| System | Choice | Rationale |
|--------|--------|-----------|
| **Design Language** | Apple HIG 2025 "Liquid Glass" | Modern, professional, depth-focused |
| **Typography** | Inter + Noto Sans TC | Optimal data readability + Chinese support |
| **Color Base** | Professional Blue (#3B82F6) | Trust, reliability, data visualization |
| **Spacing** | 4px base unit | Consistent, scalable grid system |
| **Components** | shadcn/ui | Accessible, customizable, Tailwind-based |

---

## 2. Design Philosophy & Principles

### 2.1 Apple HIG Core Principles Applied

| Principle | Description | Application |
|-----------|-------------|-------------|
| **Clarity** | Every element should be easy to understand | Typography hierarchy establishes information importance; ample white space reduces cognitive load |
| **Deference** | UI should defer to content | Content-first design; UI elements support rather than compete with property data |
| **Depth** | Layered visual hierarchy | Layered card system with subtle shadows; elevation indicates interactivity |
| **Consistency** | Predictable interaction patterns | Unified design tokens; same actions produce same results |

### 2.2 2025 "Liquid Glass" Aesthetic

Apple's 2025 design language update introduces:

```css
/* Frosted glass backgrounds */
--glass-bg: rgba(255, 255, 255, 0.72);
--glass-border: rgba(255, 255, 255, 0.18);
--glass-shadow: 0 8px 32px rgba(0, 0, 0, 0.08);

/* Elevation levels */
--elevation-1: 0 1px 2px rgba(0, 0, 0, 0.05);
--elevation-2: 0 4px 12px rgba(0, 0, 0, 0.08);
--elevation-3: 0 8px 24px rgba(0, 0, 0, 0.12);
--elevation-overlay: 0 16px 48px rgba(0, 0, 0, 0.16);
```

**Key Characteristics**:
- Translucent backgrounds with blur effects
- Fluid, spring-based animations (200-300ms)
- Rounded corners aligned with hardware (12px radius)
- Subtle shadows for depth perception

### 2.3 Cognitive Psychology Integration

Professional investment decisions require careful cognitive consideration:

| Psychology Principle | Challenge | UI Solution |
|---------------------|-----------|-------------|
| **Hick's Law** | More choices = longer decisions | Progressive disclosure; show advanced filters on demand |
| **Anchoring Bias** | First info shapes judgment | Display ML prediction FIRST, then asking price |
| **Loss Aversion** | Fear of missing out drives action | Highlight "opportunities missed" for delayed decisions |
| **Cognitive Load** | Limited working memory | Maximum 7±2 options per category; smart presets |
| **F/Z Pattern** | Natural eye scanning | KPIs top-left; primary actions on right |

### 2.4 Professional Tool Design Principles

Unlike consumer real estate apps, this is a **professional investment tool**:

| Consumer App | Professional Tool (This System) |
|--------------|--------------------------------|
| Simplified filters | 14+ stackable filter types |
| Single ranking | 14 ranking methods (9 individual + 5 combined) |
| Hidden algorithms | Full prediction transparency with audit trail |
| Basic bookmarking | CRM-level pipeline tracking |
| Pretty visuals | Data density with progressive disclosure |

### 2.5 Collapsible UI Guidelines (開發者註釋 #1 回應)

> **研究結論**: 可折疊 UI 應謹慎使用。關鍵資訊不應被隱藏。

#### 使用場景分析

| 現有模式 | 建議替代方案 | 理由 |
|----------|--------------|------|
| 可折疊預測面板 | **Tab 介面** | 關鍵決策資料不應隱藏 |
| 可折疊進階篩選 | **保留** (漸進式揭露) | Power user 功能，適合隱藏 |
| 可折疊地圖圖層 | **保留** (標準地圖 UX) | 預期的地圖交互模式 |
| 可折疊物件詳情 | **Modal/Drawer** | 點擊查看詳情更符合預期 |

#### 設計原則

**適合使用可折疊的情境**:
1. 次要/進階設定 (篩選、偏好)
2. 選擇性補充資訊
3. 行動裝置空間限制

**不適合使用可折疊的情境**:
1. 主要決策資訊 (預測價格、差價分析)
2. 比較工作流程 (需並排檢視)
3. 頻繁存取的資訊

#### 替代模式建議

| 替代模式 | 適用場景 | 優勢 |
|----------|----------|------|
| **Tabs** | 相關但不同視角的資訊 | 內容清晰分類，快速切換 |
| **Split Panels** | 主從資料關係 | 同時顯示關聯資訊 |
| **Drawers** | 詳細資訊/表單 | 不遮擋主內容，易於關閉 |
| **Tooltips** | 補充說明 | 不佔用空間，按需顯示 |
| **Progressive Disclosure** | 進階功能 | 簡化初始介面，保留完整功能 |

---

## 3. Typography System

### 3.1 Font Stack

```css
:root {
  /* Primary sans-serif for UI and content */
  --font-sans: "Inter", "Noto Sans TC", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;

  /* Monospace for numeric data */
  --font-mono: "JetBrains Mono", "SF Mono", Consolas, monospace;
}
```

**Rationale**:
- **Inter**: Exceptional readability at small sizes; great for data-heavy interfaces
- **Noto Sans TC**: Perfect Traditional Chinese character support with consistent weight
- **JetBrains Mono**: Clear numeric distinction (0 vs O, 1 vs l)

### 3.2 Typography Scale

| Token | Size | Weight | Line Height | Letter Spacing | Use Case |
|-------|------|--------|-------------|----------------|----------|
| `display-lg` | 36px / 2.25rem | 700 | 1.1 | -0.02em | Hero metrics, main KPIs |
| `display-md` | 30px / 1.875rem | 600 | 1.2 | -0.015em | Section headers |
| `heading-lg` | 24px / 1.5rem | 600 | 1.25 | -0.01em | Card titles, page headers |
| `heading-md` | 20px / 1.25rem | 600 | 1.3 | -0.01em | Subsection headers |
| `heading-sm` | 16px / 1rem | 600 | 1.4 | 0 | Component headers |
| `body-lg` | 16px / 1rem | 400 | 1.5 | 0 | Primary content |
| `body-md` | 14px / 0.875rem | 400 | 1.5 | 0 | Secondary content, table cells |
| `body-sm` | 12px / 0.75rem | 400 | 1.4 | 0.01em | Captions, helper text |
| `label` | 12px / 0.75rem | 500 | 1.2 | 0.02em | Form labels, badges |
| `mono-md` | 14px / 0.875rem | 400 | 1.4 | 0 | Prices, numeric data |
| `mono-sm` | 12px / 0.75rem | 400 | 1.4 | 0 | Small numeric values |

### 3.3 Taiwan-Specific Typography Rules

#### Currency Display (萬 = 10,000 TWD)
```css
.price-display {
  font-family: var(--font-mono);
  font-size: 1.5rem;
  font-weight: 600;
  font-feature-settings: "tnum" 1; /* Tabular numbers for alignment */
}
.price-unit {
  font-family: var(--font-sans);
  font-size: 0.875rem;
  font-weight: 400;
  margin-left: 0.25rem;
}
/* Example: 1,250 萬 */
```

#### Area Display (坪 = 3.30579 m²)
```css
.area-display {
  font-family: var(--font-mono);
  font-size: 1rem;
  font-weight: 500;
}
/* Example: 32.5 坪 */
```

#### Unit Price Display (萬/坪)
```css
.unit-price {
  font-family: var(--font-mono);
  font-size: 0.875rem;
}
/* Example: 38.5 萬/坪 */
```

#### Mixed Content Rules
- Minimum 1.5x line-height for Chinese/English mixed text
- District names (區) use 600 weight
- ROC dates (民國) shown with Western dates (西元) in parentheses

---

## 4. Color System

### 4.1 Core Semantic Palette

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

### 4.2 Dark Mode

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

### 4.3 Investment-Specific Colors

| Purpose | Light Mode | Dark Mode | Use Case |
|---------|------------|-----------|----------|
| **Below Market** | `#22C55E` (green) | `#4ADE80` | Good deal, positive diff_pct |
| **At Market** | `#F59E0B` (amber) | `#FBBF24` | Fair price, neutral |
| **Above Market** | `#EF4444` (red) | `#F87171` | Poor deal, negative |
| **High Confidence** | `#3B82F6` (blue) | `#60A5FA` | ML prediction reliable |
| **Low Confidence** | `#9CA3AF` (gray) | `#6B7280` | ML prediction uncertain |

### 4.4 Pipeline Status Colors (CRM)

```css
:root {
  --pipeline-tracking: 199 89% 48%;      /* Blue - 追蹤中 */
  --pipeline-contacted: 262 83% 58%;     /* Purple - 已聯繫 */
  --pipeline-negotiating: 38 92% 50%;    /* Amber - 議價中 */
  --pipeline-purchased: 142.1 76.2% 36.3%; /* Green - 已購買 */
  --pipeline-abandoned: 220 9% 46%;      /* Gray - 已捨棄 */
}
```

### 4.4.1 Listing Urgency Tier Colors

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
| FRESH | < 7 | 新上架 | Green | 🆕 |
| NORMAL | 7-30 | 正常期 | Blue | - |
| AGING | 30-60 | 老化中 | Amber | ⏰ |
| STALE | 60-90 | 滯銷中 | Orange | ⚠️ |
| VERY_STALE | > 90 | 長期滯銷 | Red | 🔴 |

### 4.5 Ranking Score Gradient

```css
:root {
  --rank-excellent: 142.1 76.2% 36.3%; /* 90-100: Deep Green */
  --rank-good: 142.1 60% 50%;          /* 70-89: Light Green */
  --rank-moderate: 38 92% 50%;         /* 50-69: Amber */
  --rank-poor: 25 95% 53%;             /* 30-49: Orange */
  --rank-bad: 0 84.2% 60.2%;           /* 0-29: Red */
}
```

### 4.6 Map Choropleth Colors (Price per 坪)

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

## 5. Spacing & Layout System

### 5.1 Base 4px Spacing Scale

```css
:root {
  --spacing-0: 0;
  --spacing-px: 1px;
  --spacing-0.5: 0.125rem;  /* 2px */
  --spacing-1: 0.25rem;     /* 4px */
  --spacing-1.5: 0.375rem;  /* 6px */
  --spacing-2: 0.5rem;      /* 8px */
  --spacing-2.5: 0.625rem;  /* 10px */
  --spacing-3: 0.75rem;     /* 12px */
  --spacing-4: 1rem;        /* 16px */
  --spacing-5: 1.25rem;     /* 20px */
  --spacing-6: 1.5rem;      /* 24px */
  --spacing-8: 2rem;        /* 32px */
  --spacing-10: 2.5rem;     /* 40px */
  --spacing-12: 3rem;       /* 48px */
  --spacing-16: 4rem;       /* 64px */
  --spacing-20: 5rem;       /* 80px */
  --spacing-24: 6rem;       /* 96px */
}
```

### 5.2 Component Spacing Guidelines

| Context | Padding | Gap | Margin |
|---------|---------|-----|--------|
| **Page Container** | 24px | - | - |
| **Card** | 16-24px | - | 16px bottom |
| **Card Header** | 16-24px | 8px | - |
| **Card Content** | 16-24px | 16px | - |
| **Table Cell** | 8-16px | - | - |
| **Button** | 8px v / 16px h | 8px icon | - |
| **Form Field** | - | - | 16px bottom |
| **Filter Chips** | 6px v / 12px h | 8px | - |
| **Section Gap** | - | 24-32px | - |
| **Sidebar Items** | 16px | 4px | - |

### 5.3 Layout Grid System

```css
/* Desktop (1440px+) */
.container-desktop {
  max-width: 1400px;
  margin: 0 auto;
  padding: 0 24px;
}

/* 12-Column Grid */
.grid-12 {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: 16px;
}

/* Sidebar Layout */
.layout-with-sidebar {
  display: grid;
  grid-template-columns: 280px 1fr;
  gap: 24px;
}

/* Map Split View */
.layout-map-split {
  display: grid;
  grid-template-columns: 1fr 320px;
  gap: 0;
}
```

### 5.4 Breakpoints

```css
:root {
  --breakpoint-sm: 640px;   /* Mobile landscape */
  --breakpoint-md: 768px;   /* Tablet portrait */
  --breakpoint-lg: 1024px;  /* Tablet landscape / Small desktop */
  --breakpoint-xl: 1280px;  /* Desktop */
  --breakpoint-2xl: 1536px; /* Large desktop */
}
```

---

## 6. Component Specifications

### 6.1 Property Card

**Purpose**: Primary content display for individual property listings

**Variants**:
- `default`: Standard card with image
- `compact`: Minimal card for list views
- `expanded`: Full details with prediction breakdown

**Data Sources**:
| Field | Source | Description |
|-------|--------|-------------|
| 591 Ad Title | 591 Scraper | Original listing title (truncate at 25 chars) |
| Inferred Address | AddressResolver | Geocoded/matched real address |
| Inferred Community | CommunityNameMatcher | Fuzzy-matched community name |
| True Listing Age | property_fingerprint | Days since earliest matching listing |
| Predicted Unit Price | ML Pipeline | `predicted_price / area_ping` |

**Structure**:
```
┌─────────────────────────────────────────────┐
│ [Image/Placeholder 16:10]                    │
├─────────────────────────────────────────────┤
│ 【591標題】精裝3房近中壢車站...  [🕒 45天]  │
│ [District Badge]             [Score: 92]    │
├─────────────────────────────────────────────┤
│ 🏠 推論地址: 桃園市中壢區環北路123號5樓     │
│ 🏢 推論社區: 世紀三星大廈第二期             │
│ [32.5坪] [15年屋齡] [5F/12F] [3房2廳]      │
├─────────────────────────────────────────────┤
│ 開價: 1,250萬           單價: 38.5萬/坪    │
│ ML預測: 1,320萬         預測單價: 40.6萬/坪│
│ 差價: -70萬 (-5.6%) ✓ 低於行情             │
│ 品質: [A] 高信心                            │
├─────────────────────────────────────────────┤
│ [♡ 收藏] [📍 地圖] [📊 詳情] [📞 聯繫]     │
└─────────────────────────────────────────────┘
```

**Title Handling**:
| Rule | Value |
|------|-------|
| Max display | 25 Chinese characters |
| Overflow | Truncate with "..." |
| Tooltip | Show full title on hover |
| Empty | Display "（無標題）" |

**Address Confidence Indicator**:
| Confidence | Display |
|------------|---------|
| ≥ 0.85 | 🏠 推論地址: [address] |
| 0.70-0.85 | 🏠 推論地址: [address] ⚠️ |
| < 0.70 | 📍 原始地址: [591 address] |

**Listing Age Badge Colors**:
| Days | Color | Label |
|------|-------|-------|
| < 7 | Green | 🆕 [n]天 |
| 7-30 | Blue | 🕒 [n]天 |
| 30-60 | Amber | ⏰ [n]天 |
| 60-90 | Orange | ⚠️ [n]天 |
| > 90 | Red | 🔴 [n]天 |

**Specifications**:
| Property | Value |
|----------|-------|
| Border radius | 12px (`--radius`) |
| Border | 1px `--border` |
| Shadow (rest) | `--elevation-1` (0 1px 2px rgba(0,0,0,0.05)) |
| Shadow (hover) | `--elevation-2` (0 4px 12px rgba(0,0,0,0.08)) |
| Padding | 16px |
| Image ratio | 16:10 |
| Transition | 200ms ease-out |

**States**:
- **Default**: Standard appearance
- **Hover**: Elevated shadow, translateY(-2px)
- **Selected**: Primary border, background tint
- **Favorite**: Filled heart icon, subtle background glow

### 6.2 Filter Panel

**Purpose**: Stackable multi-filter system with 14+ filter types

**Filter Types**:

| # | Filter | UI Type | Options | Custom Input |
|---|--------|---------|---------|--------------|
| 1 | District | Multi-select | 12 Taoyuan districts | - |
| 2 | Price Range | Slider + presets | 300-500萬, 500-800萬, etc. | ✅ Min/Max 萬 |
| 3 | Area Range | Slider + presets | 10-20坪, 20-30坪, etc. | ✅ Min/Max 坪 |
| 4 | Building Age | Slider + presets | 0-10年, 11-20年, etc. | ✅ Min/Max years |
| 5 | Building Type | Chips | 大樓, 華廈, 公寓, 透天 | - |
| 6 | Floor Range | Toggles | Exclude top/ground | - |
| 7 | MRT Distance | Slider | <300m, 300-800m, >800m | ✅ Max meters |
| 8 | Quality Grade | Checkboxes | A, B, C | - |
| 9 | Urgency Tier | Chips | FRESH, NORMAL, AGING, STALE, VERY_STALE | - |
| 10 | Ranking Method | Dropdown | 14 methods | - |
| 11 | Listing Age | Chips | <7天, 7-30天, 30-60天, etc. | ✅ Min/Max days |
| 12 | Room Count | Chips | 1房, 2房, 3房, 4房, 5房+ | ✅ Min/Max |
| 13 | Unit Price | Slider | <30萬/坪, 30-40萬/坪, etc. | ✅ Min/Max |
| 14 | Price Diff | Chips | <-20%, -20~-10%, etc. | ✅ Min/Max % |

**Design Principle**: All numeric filters support BOTH preset chips AND custom min/max input

**Preset Chips**:
```
┌─────────────────────────────────────────────┐
│ 快速篩選:                                   │
│ [首購族推薦] [投資高潛力] [低總價物件]       │
│ [新屋首選] [中古翻新] [+ 自訂]               │
└─────────────────────────────────────────────┘
```

### 6.3 Ranking Selector

**Purpose**: Switch between 14 ranking methods (9 individual + 5 combined)

**Mode A - Individual Scopes (9)**:
| # | Scope | Description | Min n_eff |
|---|-------|-------------|-----------|
| 1 | ML_ENSEMBLE | Global ML model | N/A |
| 2 | COMMUNITY | Same community | 5 |
| 3 | RADIUS_30M | 30m radius | 3 |
| 4 | RADIUS_50M | 50m radius | 3 |
| 5 | RADIUS_100M | 100m radius | 5 |
| 6 | RADIUS_300M | 300m radius | 10 |
| 7 | RADIUS_500M | 500m radius | 20 |
| 8 | ROAD_SECTION | Road section | 5 |
| 9 | (Reserved) | Future expansion | - |

**Mode B - Combined Methods (5)**:
| Code | Method | Formula | User Profile |
|------|--------|---------|--------------|
| A | 統一投資分數 | 0.50×diff + 0.25×trend + 0.15×urgency + 0.10×consistency | 平衡型 (Default) |
| B | 貝葉斯融合 | Precision-weighted fusion | 資料導向型 |
| C | 安全邊際 | mean - 1.0×std | 保守型 |
| D | 快速成交 | urgency × (-diff_pct) | 積極型 |
| E | 趨勢調整 | diff_pct × (1 + local_trend) | 成長型 |

**UI Layout**:
```
┌─────────────────────────────────────────────┐
│ 排名方式                              [?]   │
├─────────────────────────────────────────────┤
│ [● 綜合預測] [○ 個別範圍]                   │
│                                             │
│ ─── 綜合預測模式選擇 ───                    │
│ [✓統一投資分數(預設)] [貝葉斯融合]          │
│ [安全邊際] [快速成交] [趨勢調整]            │
│                                             │
│ ─── 或選擇個別範圍 ───                      │
│ Dropdown: [ML模型 ▾]                        │
└─────────────────────────────────────────────┘
```

### 6.4 Prediction Transparency Panel

**Purpose**: Show ML prediction breakdown with full audit trail, featuring professional data visualizations

---

#### 6.4.1 Collapsed View (Summary)

```
┌─────────────────────────────────────────────────────────┐
│ ML價格預測 (Machine Learning Prediction)    [展開 ▼]   │
├─────────────────────────────────────────────────────────┤
│ 預測總價: 1,320 萬     │  預測單價: 40.6 萬/坪         │
│ 總價 CI: 1,280-1,360萬 │  單價 CI: 39.4-41.8 萬/坪     │
├─────────────────────────────────────────────────────────┤
│ 與開價差異: -70萬 (-5.6%) ✓ 低於行情                   │
│ 品質等級: [A] 高信心  │  一致性: 92%                   │
└─────────────────────────────────────────────────────────┘
```

---

#### 6.4.2 Expanded View with Data Visualizations

**Tab Structure**:
```
[📊 預測摘要] [📈 範圍比較] [🎯 價格定位] [📍 可比交易] [📉 趨勢分析]
```

---

##### Tab 1: 預測摘要 (Prediction Summary)

```
┌─────────────────────────────────────────────────────────┐
│ Step 1: 特徵萃取 (Feature Extraction)                   │
│   屋齡: 15年    建坪: 35.2坪    樓層: 7/12 (0.58)      │
│   行政區: 中壢區    社區: 世紀三星第二期                │
├─────────────────────────────────────────────────────────┤
│ Step 2: ML Ensemble 預測                                │
│   ┌───────────────────────────────────────────────┐    │
│   │ XGBoost     ████████████████░░ 48.2萬/坪      │    │
│   │ LightGBM    █████████████████░ 49.1萬/坪      │    │
│   │ CatBoost    ███████████████░░░ 47.8萬/坪      │    │
│   │ Meta-Ridge  ████████████████░░ 48.4萬/坪 ★    │    │
│   └───────────────────────────────────────────────┘    │
│                                                         │
│ Step 3: 最終結論                                        │
│   ┌────────────────────────────────────────────────┐   │
│   │ 預測總價: 1,672萬   預測單價: 47.5萬/坪        │   │
│   │ 開價: 1,480萬       開價單價: 42.0萬/坪        │   │
│   │ 差異: -192萬 (-11.5%)  ✓ 顯著低於行情          │   │
│   │ 品質: [A]   一致性: 92%   推薦: ⭐⭐⭐⭐⭐      │   │
│   └────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

---

##### Tab 2: 📈 多範圍預測比較圖 (Multi-Scope Comparison Chart)

**Chart Type**: Horizontal Bar Chart with Confidence Intervals

```
ML預測各範圍比較 (萬/坪)
                              預測值 ± CI      n_eff  品質
    ┌──────────────────────────────────────────────────┐
    │ ML模型    ████████████████████░ 48.4 ± 2.1       - │
    │ 社區模式  ████████████████░░░░░ 46.5 ± 3.2      18 [B]│
    │ 30m半徑   ███████████████░░░░░░ 45.8 ± 4.1       6 [C]│
    │ 50m半徑   ████████████████░░░░░ 46.2 ± 3.5      12 [B]│
    │ 100m半徑  ████████████████████░ 47.2 ± 1.8      32 [A]│
    │ 200m半徑  █████████████████████ 47.8 ± 1.5      48 [A]│
    │ 300m半徑  █████████████████████ 48.0 ± 1.3      67 [A]│
    │ 500m半徑  █████████████████████ 48.5 ± 1.2      95 [A]│
    │ 路段模式  ████████████████████░ 47.8 ± 2.0      24 [B]│
    │─────────────────────────────────────────────────│
    │ 🎯 融合預測 ████████████████████░ 47.5 ± 1.4    ★  │
    └──────────────────────────────────────────────────┘
              40   42   44   46   48   50   52 (萬/坪)

    ▲ 開價位置: 42.0萬/坪 (低於所有預測範圍)

    圖例: █ 點估計  ░ 90% CI  [A/B/C] 品質等級
```

---

##### Tab 3: 🎯 價格定位圖 (Price Position Indicator)

**Chart Type**: Bullet/Gauge Chart

```
開價在預測分佈中的位置 (Price Position in Prediction Distribution)

    ◄─────────────────────────────────────────────────────►
    │                                                       │
    │    [────────90% CI─────────]                         │
    │         [───50% CI───]                                │
    │    ░░░░░░▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓░░░░░░                      │
    │    ▲                        ▲                         │
    │ 開價42萬/坪             預測47.5萬/坪                  │
    │                                                       │
    └───────────────────────────────────────────────────────┘
    40萬/坪              47.5萬/坪                  55萬/坪

    判定結果:
    ┌────────────────────────────────────────────────────┐
    │ ✓ 開價 42.0萬/坪 位於90% CI下界 (44.1萬/坪) 之下   │
    │ → 結論: 顯著低於行情 (Significantly Below Market)   │
    │ → 差異: -5.5萬/坪 (-11.5%)                          │
    │ → 投資建議: ⭐⭐⭐⭐⭐ 強力推薦                       │
    └────────────────────────────────────────────────────┘
```

---

##### Tab 4: 📍 周邊可比交易分佈圖 (Comparable Transactions Scatter)

**Chart Type**: Scatter Plot with Distance

```
周邊可比交易分佈 (Comparable Sales Distribution)

單價(萬/坪)
  52 │                                   ●(300m,2025-08)
  50 │              ●(100m,2025-11)  ●(同路段,2025-09)
  48 │    ●(同社區)       ▲ 目標預測 47.5萬/坪
  46 │  ●(50m)  ●(100m)
  44 │ ●(30m)
  42 │ ─ ─ ─ ─ ─ ─ ─ 開價 42.0萬/坪 ─ ─ ─ ─ ─ ─
  40 │
     └───────────────────────────────────────────────→
       0    30   50  100       200      300      500 (m)

圖例: ● 近期成交  ▲ 預測值  ─ 開價線  ┄ 趨勢線

可比交易明細:
┌──────────────────────────────────────────────────────┐
│ # │ 位置      │ 樓層  │ 單價    │ 成交日    │ 相似度 │
├──────────────────────────────────────────────────────┤
│ 1 │ 同社區    │ 3F    │ 47.2萬/坪│ 2025-10-15│ 95%    │
│ 2 │ 50m內     │ 5F    │ 46.8萬/坪│ 2025-09-20│ 89%    │
│ 3 │ 100m內    │ 8F    │ 48.1萬/坪│ 2025-11-01│ 85%    │
│ 4 │ 同路段    │ 6F    │ 49.2萬/坪│ 2025-09-15│ 82%    │
│ 5 │ 300m內    │ 10F   │ 50.5萬/坪│ 2025-08-20│ 78%    │
└──────────────────────────────────────────────────────┘
```

---

##### Tab 5: 📉 價格趨勢分析 (Price Trend Analysis)

**Chart Type**: Sparkline + Area Chart

```
本地價格趨勢 (Local Price Trend - 12 Months)

萬/坪
  50 │               ╭────────╮
  48 │          ╱────╯        ╲────
  46 │     ╱────╯                     +3.2%/年
  44 │ ────╯                           ↗ 上漲中
  42 │
     └──────────────────────────────────→
       -12月   -9月   -6月   -3月   現在

趨勢統計:
┌──────────────────────────────────────────────┐
│ 近3月均價: 48.2萬/坪  │  近6月均價: 47.5萬/坪 │
│ 近12月均價: 46.8萬/坪 │  趨勢: +3.2%/年 ↗    │
│ 趨勢穩定性: 92%       │  建議: 趨勢向好       │
└──────────────────────────────────────────────┘
```

---

##### Tab 6: 貝葉斯融合權重圖 (Bayesian Fusion Weights)

**Chart Type**: Donut Chart

```
各範圍貝葉斯融合權重 (Precision-Weighted Fusion)

              ╭──────────────────╮
             ╱   100m半徑 35%    ╲
            ╱ ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓ ╲
           │ 300m半徑 │  ML模型  │
           │   28%    │   22%    │
            ╲ ░░░░░░░░│░░░░░░░░ ╱
             ╲  社區 15%        ╱
              ╰──────────────────╯

融合結果: 47.5 萬/坪 (CI: 44.1-50.9)
融合置信度: A級 (高精度範圍主導)

權重計算邏輯:
• 高精度(低std)範圍 → 高權重
• 100m+300m範圍資料充足 → 主導融合結果
```

---

#### 6.4.3 Technical Footer

```
┌─────────────────────────────────────────────────────────┐
│ 模型資訊                                                │
│ 版本: v2.3.1 │ 訓練資料: 45,678筆 │ 更新: 2026-02-08   │
│ 預測時間點: 2026-02-09 (用於屋齡計算)                   │
└─────────────────────────────────────────────────────────┘
```

### 6.5 Favorites Pipeline (CRM Kanban)

**Purpose**: Track properties through investment pipeline stages

**Stages** (5 stages):
| Stage | Color | Description | Icon |
|-------|-------|-------------|------|
| 追蹤中 | Blue `#0EA5E9` | Initial interest, monitoring | 👁️ |
| 已聯繫 | Purple `#8B5CF6` | Agent contacted | 📞 |
| 議價中 | Amber `#F59E0B` | In negotiation | 💬 |
| 已購買 | Green `#22C55E` | Deal closed | ✓ |
| 已捨棄 | Gray `#6B7280` | Abandoned/Passed | ✗ |

**Stage Transition Rules**:
| From | Can Move To |
|------|-------------|
| 追蹤中 | 已聯繫, 已捨棄 |
| 已聯繫 | 議價中, 已捨棄 |
| 議價中 | 已購買, 已捨棄 |
| 已購買 | (Final state) |
| 已捨棄 | 追蹤中 (reactivate) |

**Kanban Layout** (5 columns):
```
┌─────────┬─────────┬─────────┬─────────┬─────────┐
│ 追蹤中  │ 已聯繫  │ 議價中  │ 已購買  │ 已捨棄  │
│ (12)    │ (3)     │ (2)     │ (1)     │ (5)     │
├─────────┼─────────┼─────────┼─────────┼─────────┤
│ [Card]  │ [Card]  │ [Card]  │ [Card]  │ [Card]  │
│ [Card]  │ [Card]  │ [Card]  │         │ [Card]  │
│ [Card]  │         │         │         │ [Card]  │
│ ...     │         │         │         │ ...     │
│ Drag &  │         │         │         │         │
│ Drop    │         │         │         │         │
└─────────┴─────────┴─────────┴─────────┴─────────┘
```

**已捨棄 Stage Specifics**:
- Cards displayed with reduced opacity (0.6)
- Strikethrough on price display
- "Reason" field required: dropdown with options
  - 價格過高 (Price too high)
  - 屋況不佳 (Poor condition)
  - 地段不理想 (Location not ideal)
  - 已售出 (Already sold)
  - 其他 (Other) + text input

**Features**:
- Drag-and-drop between columns
- Card shows: Address, price, diff_pct, last activity
- Notes and rating per property
- Contact history log
- Follow-up reminders

### 6.6 Data Table

**Purpose**: Sortable, filterable property list with inline actions

**Features**:
- Sortable columns with arrow indicators
- Inline filters per column
- Zebra striping: `bg-muted/50` on odd rows
- Hover row highlight
- Sticky header
- Bulk selection with checkbox
- Pagination: 10/20/50/100 per page

**Column Configuration**:
| Column | Width | Sortable | Filterable |
|--------|-------|----------|------------|
| Checkbox | 40px | - | - |
| Address | flex | ✓ | ✓ |
| District | 100px | ✓ | ✓ |
| Score | 80px | ✓ | ✓ |
| Price (萬) | 100px | ✓ | ✓ |
| Area (坪) | 80px | ✓ | ✓ |
| Unit Price | 100px | ✓ | ✓ |
| Age (年) | 60px | ✓ | ✓ |
| Diff % | 80px | ✓ | ✓ |
| Actions | 100px | - | - |

### 6.7 Map View

**Purpose**: Interactive property map with Leaflet/OpenStreetMap supporting simultaneous display of all interactive elements

---

#### 6.7.1 Core Features

| Feature | Description |
|---------|-------------|
| Marker clustering | Auto-group overlapping markers |
| Click | Property info popup |
| Hover | Quick tooltip (address, price, score) |
| Layers | Markers, Heat map, Choropleth, Districts |
| District boundaries | Toggleable overlay |
| Navigation | "Return to selection" button |

---

#### 6.7.2 Marker Styles by Ranking

| Score | Size | Color | Z-Index | Animation |
|-------|------|-------|---------|-----------|
| 90-100 | XL (32px) | Gold `#FFD700` | 1000 | Pulse |
| 70-89 | L (24px) | Green `#22C55E` | 900 | None |
| 50-69 | M (20px) | Amber `#F59E0B` | 800 | None |
| 30-49 | S (16px) | Orange `#F97316` | 700 | None |
| 0-29 | XS (12px) | Gray outline | 600 | None |

---

#### 6.7.3 Layer Priority System (Overlay Conflict Resolution)

**Problem**: Multiple interactive elements can overlap/conflict on map

**Solution 1 - Z-Index Layer Hierarchy**:
```
Priority (highest to lowest):
┌─────────────────────────────────────────────┐
│ 1. Selected property marker      z:1100     │ ← Always on top
│ 2. Popups/Tooltips               z:1050     │
│ 3. Top 10 ranked markers (gold)  z:1000     │
│ 4. Other filtered markers        z:600-900  │
│ 5. Cluster circles               z:500      │
│ 6. Price heatmap                 z:400      │
│ 7. Comparable transaction dots   z:300      │
│ 8. District boundaries           z:200      │
│ 9. Base map tiles                z:100      │
└─────────────────────────────────────────────┘
```

**Solution 2 - Smart Clustering**:
| Zoom Level | Behavior |
|------------|----------|
| < 12 | City view: Show only cluster circles with count |
| 12-14 | District view: Show top 20 markers + clusters |
| 15-16 | Neighborhood view: Show all markers, expand clusters |
| > 16 | Street view: Full detail, no clustering |

**Cluster Appearance**:
```
   ╭───────╮
  ╱         ╲
 │    42     │   ← Count badge
  ╲         ╱
   ╰───────╯
   [avg: 38.5萬/坪]  ← Cluster tooltip shows average unit price
```

**Solution 3 - Toggle Controls**:
```
(開發者: 請再深入研究，除了價格熱力圖這些，還有哪些有意義的圖層，能給予使用者更多有價值有意義的資訊? 例如以廣告刊登時間長短而顯示不同顏色的圖層...等等)

┌────────────────────────┐
│ 圖層控制 (Layers)      │
├────────────────────────┤
│ ☑ 物件標記 Markers     │
│ ☑ 群集顯示 Clusters    │
│ ☐ 價格熱力圖 Heatmap   │
│ ☐ 行政區邊界 Districts │
│ ☐ 可比交易 Comparables │
│ ☐ 捷運站緩衝區 MRT     │
└────────────────────────┘
```

**Mutual Exclusion Rules**:
| Layer A | Layer B | Rule |
|---------|---------|------|
| Markers | Heatmap | Can coexist (heatmap below) |
| Clusters | Individual markers | Mutually exclusive per area |
| Districts | Choropleth | Mutually exclusive |
| MRT buffers | Markers | Can coexist (buffers below) |

**Solution 4 - Adaptive Display**:
| Marker Count | Strategy |
|--------------|----------|
| < 50 | Show all individual markers |
| 50-200 | Show top 50 + cluster remaining |
| 200-500 | Show top 20 + aggressive clustering |
| > 500 | Heatmap mode recommended |

**Solution 5 - Conflict Detection & Resolution**:
```typescript
// Overlap detection algorithm
if (markersOverlap(markerA, markerB, threshold: 20px)) {
  if (markerA.score > markerB.score) {
    markerB.offset = calculateOffset(markerA, markerB);
  } else {
    markerA.offset = calculateOffset(markerB, markerA);
  }
}
```

**Visual Conflict Resolution**:
| Situation | Resolution |
|-----------|------------|
| 2 markers overlap | Offset lower-ranked marker by 15px |
| 3+ markers overlap | Create mini-cluster |
| Label overlaps marker | Show label on hover only |
| Popup overlaps cluster | Auto-pan map to create space |

---

#### 6.7.4 Interactive Element Display Priority

**All Displayable Elements**:
| Element | Default | Can Coexist | Interaction |
|---------|---------|-------------|-------------|
| Property markers | ON | All | Click: popup, Hover: tooltip |
| Cluster circles | ON | Markers | Click: zoom in |
| District polygons | OFF | All | Click: filter to district |
| MRT station markers | OFF | All | Click: show nearby properties |
| MRT buffer circles | OFF | All | Visual only |
| Comparable transactions | OFF | All | Click: show details |
| Heatmap | OFF | Markers | Visual only |
| Selected property | Always | All | Highlighted, always on top |

---

#### 6.7.5 Performance Optimization

| Properties Count | Strategy |
|------------------|----------|
| < 100 | Full render, no optimization |
| 100-500 | Canvas renderer, clustering |
| 500-1000 | Viewport culling, aggressive clustering |
| > 1000 | Heatmap default, load markers on zoom |

**Viewport Culling**: Only render markers within visible bounds + 20% buffer

---

#### 6.7.6 Additional Value Layers (開發者註釋 #2 回應)

> **研究結論**: 除價格熱力圖外，新增以下有意義的圖層提供投資者更多價值

**新增圖層優先級**:

| 圖層 | 優先度 | 價值 | 視覺呈現 |
|------|--------|------|----------|
| 上架天數熱力圖 | P1 | 顯示滯銷區域 | Amber→Red 漸層 |
| 降價強度圖 | P1 | 賣方動機區域 | Green (降價多) 漸層 |
| 預測信心度圖 | P2 | 資料可靠度區域 | 透明度變化 |
| 交易活躍度 | P2 | 熱區 vs 冷區 | 氣泡大小 |
| 多來源覆蓋圖 | P2 | 平台重疊區域 | 斜線圖案 |

##### 上架天數圖層 (Listing Age Layer)

顯示區域內物件的新鮮度分佈:

```
顏色編碼:
┌────────────────────────────────────────┐
│ 🟢 Green  (< 7 天)  : 新鮮上架         │
│ 🔵 Blue   (7-30 天) : 正常期           │
│ 🟡 Amber  (30-60 天): 老化中           │
│ 🟠 Orange (60-90 天): 滯銷中           │
│ 🔴 Red    (> 90 天) : 長期滯銷         │
└────────────────────────────────────────┘

投資價值: 高滯銷區域 = 議價空間大
```

##### 降價歷史圖層 (Price Drop Layer)

顯示物件降價頻率與幅度:

```
視覺編碼:
┌────────────────────────────────────────┐
│ 深綠色: 區域內多數物件已降價 ≥10%      │
│ 淺綠色: 區域內部分物件已降價 5-10%     │
│ 灰色:   無明顯降價                     │
└────────────────────────────────────────┘

投資價值: 降價區域 = 賣方急售信號
```

##### 多來源覆蓋圖層 (Multi-Source Coverage Layer)

顯示跨平台物件驗證狀態:

```
標記樣式:
┌────────────────────────────────────────┐
│ ○ 單一來源: 普通標記                   │
│ ◎ 雙來源:   雙環標記                   │
│ ⊕ 三來源+: 三環標記 + "verified" 徽章 │
└────────────────────────────────────────┘

投資價值: 多來源 = 價格更可靠，資訊更完整
```

##### 預測信心度圖層 (Prediction Confidence Layer)

顯示 ML 預測可靠度分佈:

```
透明度編碼:
┌────────────────────────────────────────┐
│ 100% 不透明: Quality A (n_eff ≥ 30)    │
│ 70% 透明度:  Quality B (n_eff ≥ 15)    │
│ 40% 透明度:  Quality C (n_eff ≥ 5)     │
│ 虛線邊框:    Quality D (資料不足)      │
└────────────────────────────────────────┘

投資價值: 高信心區域 = 預測可信賴
```

##### 圖層控制面板 (更新版)

```
┌────────────────────────────────────────┐
│ 圖層控制 (Layers)                      │
├────────────────────────────────────────┤
│ ─── 基本圖層 ───                       │
│ ☑ 物件標記 Markers                     │
│ ☑ 群集顯示 Clusters                    │
│ ☐ 行政區邊界 Districts                 │
│                                        │
│ ─── 價值分析圖層 ───                   │
│ ☐ 價格熱力圖 Price Heatmap             │
│ ☐ 上架天數圖 Listing Age               │
│ ☐ 降價強度圖 Price Drops               │
│ ☐ 多來源覆蓋 Multi-Source              │
│                                        │
│ ─── 技術分析圖層 ───                   │
│ ☐ 預測信心度 Confidence                │
│ ☐ 可比交易 Comparables                 │
│ ☐ 捷運站緩衝區 MRT                     │
└────────────────────────────────────────┘
```

---

### 6.8 Multi-Source Display Components (多來源顯示元件)

> **目的**: 清楚呈現跨平台整合的物件資訊，提供來源透明度

#### 6.8.1 Multi-Source Property Card (多來源物件卡片)

**元件名稱**: `MultiSourcePropertyCard.tsx`

**特色功能**:
- 來源徽章顯示所有平台
- 推論資料附信心度指示器
- 價格差異顯示 (當來源不一致)
- 「查看所有來源」可展開區塊

**卡片結構**:
```
┌─────────────────────────────────────────────────┐
│ [591] [樂屋] [樂居]               [🕒 45天]     │  ← 來源徽章
├─────────────────────────────────────────────────┤
│ 【推論地址】桃園市中壢區環北路123號             │
│ 信心度: 92% ✓                                   │  ← 信心度指示
│ 🏢 推論社區: 世紀三星大廈第二期                 │
├─────────────────────────────────────────────────┤
│ [32.5坪] [15年屋齡] [5F/12F] [3房2廳]           │
├─────────────────────────────────────────────────┤
│ 調和開價: 1,245萬                               │
│ 信心區間: 1,220-1,270萬 (3來源一致)             │
│ ML預測: 1,320萬  差價: -5.6% ✓                  │
├─────────────────────────────────────────────────┤
│ [♡ 收藏] [📍 地圖] [📊 詳情] [查看來源 (3)]     │
└─────────────────────────────────────────────────┘
```

**來源徽章樣式**:
```css
.source-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 9999px;
  font-size: 12px;
  font-weight: 500;
}

.source-badge-591 {
  background: hsl(var(--primary) / 0.1);
  color: hsl(var(--primary));
}

.source-badge-rakuya {
  background: hsl(142 76% 36% / 0.1);
  color: hsl(142 76% 36%);
}

.source-badge-leju {
  background: hsl(262 83% 58% / 0.1);
  color: hsl(262 83% 58%);
}
```

**信心度顯示規則**:
| 信心度範圍 | 顯示 | 圖示 |
|------------|------|------|
| ≥ 90% | 92% ✓ (綠色) | CheckCircle |
| 75-89% | 82% (藍色) | Info |
| 60-74% | 68% ⚠️ (黃色) | AlertTriangle |
| < 60% | 55% ⚠️ (紅色) | AlertCircle |

#### 6.8.2 Price Reconciliation Display (價格調和顯示)

**一致性高時** (差異 < 3%):
```
┌─────────────────────────────────────────────────────┐
│ 統計推論價格 (Reconciled Price)                      │
├─────────────────────────────────────────────────────┤
│ 推論開價: 1,245 萬  信心區間: 1,220-1,270 萬        │
│ 信心度: 高 (3來源一致)  ✓                           │
│                                                     │
│ 來源權重分佈:                                        │
│ ├── 591: 42%  (1,250萬)                             │
│ ├── 樂屋: 35% (1,240萬)                             │
│ └── 樂居: 23% (1,245萬)                             │
│                                                     │
│ [查看推論過程] [查看原始價格]                        │
└─────────────────────────────────────────────────────┘
```

**發生衝突時** (差異 > 15%):
```
┌─────────────────────────────────────────────────────┐
│ ⚠️ 價格差異過大 - 需注意                            │
├─────────────────────────────────────────────────────┤
│ 各平台報價:                                          │
│ ├── 591:  1,350萬 (↑ 偏高)  ⚠️ 可能未更新          │
│ ├── 樂屋: 1,180萬                                   │
│ └── 樂居: 1,200萬                                   │
│                                                     │
│ 差異: 14.4%  狀態: 需調查                           │
│ 可能原因: 591價格可能未更新                          │
│                                                     │
│ [標記為需確認] [查看詳情]                            │
└─────────────────────────────────────────────────────┘
```

---

### 6.9 Inference Transparency Panel (推論透明度面板)

**元件名稱**: `InferenceTransparencyPanel.tsx`

**目的**: 提供完整的推論稽核追蹤，讓使用者理解系統如何做出決策

**Tab 結構**:
```
[📍 地址推論] [🏢 社區匹配] [🔗 來源合併] [📅 上架日期] [💰 價格調和]
```

#### Tab 1: 地址推論 (Address Inference)

```
┌─────────────────────────────────────────────────────┐
│ 地址推論過程 (Address Inference Process)             │
├─────────────────────────────────────────────────────┤
│ 使用策略: GPS + 門牌比對 (Strategy: GPS + Address)   │
│ 信心度: 92%                                          │
│                                                     │
│ 輸入資料:                                            │
│ ├── 591: "中壢環北路近火車站"                        │
│ ├── 樂屋: "桃園市中壢區環北路123號5樓"               │
│ └── 樂居: "環北路123號"                              │
│                                                     │
│ 推論結果: 桃園市中壢區環北路123號5樓                  │
│                                                     │
│ 考慮的替代方案:                                      │
│ ├── 環北路121號 (相似度: 85%, 距離: 50m)            │
│ └── 環北路125號 (相似度: 82%, 距離: 30m)            │
└─────────────────────────────────────────────────────┘
```

#### Tab 2: 社區匹配 (Community Match)

```
┌─────────────────────────────────────────────────────┐
│ 社區名稱匹配 (Community Name Matching)               │
├─────────────────────────────────────────────────────┤
│ 使用策略: 模糊字串比對 + 地理驗證                     │
│ 信心度: 88%                                          │
│                                                     │
│ 候選社區 (按相似度排序):                             │
│ ├── [✓] 世紀三星大廈第二期 (相似度: 95%)            │
│ ├── [ ] 世紀三星大廈第一期 (相似度: 78%)            │
│ └── [ ] 世紀三星大廈 (相似度: 72%)                  │
│                                                     │
│ 匹配依據:                                            │
│ • 樂屋原始社區名: "世紀三星第二期"                   │
│ • 591原始社區名: "世紀三星"                          │
│ • GPS座標落於社區範圍內: ✓                          │
└─────────────────────────────────────────────────────┘
```

#### Tab 3: 來源合併 (Source Merge)

```
┌─────────────────────────────────────────────────────┐
│ 跨平台合併過程 (Cross-Platform Merge)                │
├─────────────────────────────────────────────────────┤
│ 合併策略: Tier 1 強匹配 (Strong Hash Match)          │
│ 匹配信心度: 97%                                      │
│                                                     │
│ 指紋比對結果:                                        │
│ ├── strong_hash: a1b2c3d4 (完全匹配)                │
│ ├── 面積差異: 0.3坪 (容差內 ±0.5坪)                 │
│ └── 樓層: 完全匹配 (5F/12F)                         │
│                                                     │
│ 合併的來源:                                          │
│ ├── 591 #12345 (首次: 2026-01-15)                   │
│ ├── 樂屋 #R789 (首次: 2026-01-18)                   │
│ └── 樂居 #L456 (首次: 2026-01-20)                   │
│                                                     │
│ 結論: 3個平台確認為同一物件                          │
└─────────────────────────────────────────────────────┘
```

#### Tab 4: 價格調和 (Price Reconciliation)

```
┌─────────────────────────────────────────────────────┐
│ 價格調和過程 (Price Reconciliation Process)          │
├─────────────────────────────────────────────────────┤
│ 使用策略: 貝葉斯精度加權融合                          │
│ 調和狀態: CONSISTENT (差異 2.8%)                     │
│                                                     │
│ 來源價格與權重:                                      │
│ ┌────────────────────────────────────────────────┐  │
│ │ 平台   │ 報價   │ 可靠度 │ 權重  │ 貢獻      │  │
│ ├────────────────────────────────────────────────┤  │
│ │ 591    │ 1,250萬│ 0.92   │ 42%   │ 525萬    │  │
│ │ 樂屋   │ 1,240萬│ 0.87   │ 35%   │ 434萬    │  │
│ │ 樂居   │ 1,245萬│ 0.82   │ 23%   │ 286萬    │  │
│ ├────────────────────────────────────────────────┤  │
│ │ 調和結果│ 1,245萬│        │       │          │  │
│ └────────────────────────────────────────────────┘  │
│                                                     │
│ 異常偵測: 無異常                                     │
│ 90% 信賴區間: 1,220 - 1,270 萬                      │
└─────────────────────────────────────────────────────┘
```

---

### 6.10 Multi-Source Map Markers (多來源地圖標記)

**目的**: 在地圖上清楚顯示多來源物件，避免重複標記

#### 6.10.1 Merged Property Marker (合併物件標記)

當多個來源指向同一物件時:
- 顯示單一標記 (非重複)
- 標記有「堆疊」視覺效果 (多環)
- Popup 顯示來源數量與平台
- 點擊展開所有來源詳情

**標記樣式**:
```
單一來源:        雙來源:          三來源+:
    ○               ◎                ⊕
  (普通)         (雙環)          (三環+驗證)
```

```css
/* 多來源標記樣式 */
.marker-single-source {
  border: 2px solid var(--primary);
  background: white;
}

.marker-dual-source {
  border: 2px solid var(--primary);
  box-shadow: 0 0 0 3px var(--primary-muted);
  background: white;
}

.marker-multi-source {
  border: 2px solid var(--success);
  box-shadow:
    0 0 0 3px var(--success-muted),
    0 0 0 6px var(--success-muted);
  background: white;
}

.marker-multi-source::after {
  content: "✓";
  position: absolute;
  top: -8px;
  right: -8px;
  background: var(--success);
  color: white;
  border-radius: 50%;
  width: 16px;
  height: 16px;
  font-size: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}
```

#### 6.10.2 Source-Specific Popup (來源詳情彈出框)

```
┌─────────────────────────────────────────────┐
│ 桃園市中壢區環北路123號                       │
│ 來源: 591, 樂屋, 樂居 (3個平台)              │
├─────────────────────────────────────────────┤
│ 調和開價: 1,245萬  信心: 高                  │
│ ML預測: 1,320萬  差價: -5.6%                │
├─────────────────────────────────────────────┤
│ 各平台詳情:                                  │
│ ├── 591:  1,250萬  更新: 2天前               │
│ ├── 樂屋: 1,240萬  更新: 5天前               │
│ └── 樂居: 1,245萬  更新: 3天前               │
├─────────────────────────────────────────────┤
│ [查看詳情] [加入收藏] [開啟導航]              │
└─────────────────────────────────────────────┘
```

#### 6.10.3 Filter by Source Platform

新增篩選選項:
```
┌────────────────────────────────────┐
│ 來源平台篩選                        │
├────────────────────────────────────┤
│ ☑ 全部來源                         │
│ ☐ 僅多來源驗證物件 (2+平台)         │
│ ☐ 僅 591                           │
│ ☐ 僅 樂屋                          │
│ ☐ 僅 樂居                          │
└────────────────────────────────────┘
```

---

## 7. Screen Layouts

### 7.0 Language Guidelines (中英雙語規範)
(開發者：提醒一下，中英語雙語規範，是針對整體UI/UX介面的規範，而不僅是針對小部分章節的規範)

**Primary Language**: Traditional Chinese (繁體中文)
**Secondary Language**: English (for technical terms)

#### Bilingual Technical Terms Table

| Chinese Primary | English Assist | Context |
|-----------------|----------------|---------|
| 預測價格 | (Predicted Price) | Card, Panel |
| 預測單價 | (Predicted Unit Price) | Price displays |
| 信賴區間 | (Confidence Interval, CI) | Panel details |
| 有效樣本量 | (Effective Sample Size, n_eff) | Technical breakdown |
| 貝葉斯融合 | (Bayesian Fusion) | Ranking selector |
| 一致性分數 | (Consistency Score) | Quality indicators |
| 每坪單價 | (Unit Price per Ping, 萬/坪) | All price displays |
| 急迫度 | (Listing Urgency) | Filter/status |
| 品質等級 | (Quality Grade) | A/B/C/D indicators |
| 投資分數 | (Investment Score) | Ranking display |
| 價差百分比 | (Price Difference %) | Deal indicators |
| 機器學習模型 | (ML Model) | Technical panels |
| 推論地址 | (Inferred Address) | Property card |
| 推論社區 | (Inferred Community) | Property card |
| 真實上架天數 | (True Listing Age) | Urgency badge |
| 安全邊際 | (Safety Margin) | Ranking method |

##### 多來源相關術語 (開發者註釋 #3 回應 - 擴展)

> **說明**: 以下術語適用於整體 UI/UX 介面，非僅特定章節

| Chinese Primary | English Assist | Context |
|-----------------|----------------|---------|
| 多來源合併 | (Multi-Source Merged) | Property attribution badge |
| 去重合併 | (Deduplicated) | Cross-platform merge indicator |
| 推論價格 | (Reconciled Price) | Price reconciliation result |
| 價格調和 | (Price Reconciliation) | Cross-platform price fusion |
| 信心度 | (Confidence Score) | Match quality indicator |
| 原始來源 | (Source Platforms) | Platform list display |
| 首次上架日 | (True First Listing Date) | Origin tracking |
| 價格變異 | (Price Variance) | Cross-platform price diff |
| 來源權重 | (Source Weight) | Platform reliability weight |
| 稽核追蹤 | (Audit Trail) | Inference transparency |
| 匹配策略 | (Matching Strategy) | Deduplication method |
| 異常偵測 | (Anomaly Detection) | Price outlier detection |
| 調和狀態 | (Reconciliation Status) | CONSISTENT/CONFLICT |
| 平台可靠度 | (Platform Reliability) | Reliability scoring |

#### Display Format Rules

| Context | Format | Example |
|---------|--------|---------|
| Headers | 中文 only | 價格預測 |
| Technical labels | 中文 (English) | 信賴區間 (CI) |
| Tooltips | 中文：English explanation | 信賴區間：Confidence Interval, shows prediction uncertainty |
| Help text | Full bilingual | 品質等級 (Quality Grade): A=高信心 (High confidence)... |
| Charts | 中文 primary, English axis labels OK | Y軸: 單價 (萬/坪) |

#### Typography for Bilingual Content

```css
/* English terms in Chinese context */
.term-bilingual {
  font-weight: 500;
}
.term-english {
  font-size: 0.85em;
  color: var(--muted-foreground);
  font-family: var(--font-sans);
}
/* Example: 信賴區間 (CI) */
```

---

### 7.0.1 Layout Design Principles (Professional UX Analysis)

**F-Pattern Reading Flow**:
```
┌─────────────────────────────────────────────┐
│ LOGO ━━━━━ NAV ━━━━━━━━━━━━━ ACTIONS       │ ← Primary scan line
├─────────────────────────────────────────────┤
│ KPI ─── KPI ─── KPI ─── KPI                │ ← Secondary scan
├────────┬────────────────────────────────────┤
│        │ CONTENT                            │
│ SIDE   │ ▼                                  │ ← Vertical scan
│ NAV    │ ▼                                  │
│        │ ▼                                  │
└────────┴────────────────────────────────────┘
```

**Visual Hierarchy**:
| Level | Element | Size | Weight | Use |
|-------|---------|------|--------|-----|
| 1 | Page title | 30px | 600 | Single per page |
| 2 | Section header | 24px | 600 | Major sections |
| 3 | Card title | 20px | 600 | Property name |
| 4 | Data label | 14px | 500 | Field names |
| 5 | Data value | 16px | 400 | Field values |

**Whitespace Strategy**:
| Relationship | Spacing |
|--------------|---------|
| Related items | 8px |
| Grouped sections | 16px |
| Distinct sections | 24px |
| Major page divisions | 32px |

---

### 7.1 Dashboard (Home)

```
┌──────────────────────────────────────────────────────────┐
│ [Logo] Taiwan Property Ranking       [🔔] [Search] [User]│
├──────────┬───────────────────────────────────────────────┤
│          │                                               │
│ SIDEBAR  │  ┌────┐ ┌────┐ ┌────┐ ┌────┐                 │
│ 280px    │  │KPI1│ │KPI2│ │KPI3│ │KPI4│                 │
│          │  │總數│ │均價│ │熱區│ │新增│                 │
│ • 首頁   │  └────┘ └────┘ └────┘ └────┘                 │
│ • 搜尋   │                                               │
│ • 地圖   │  ┌─────────────────┐ ┌─────────────────┐     │
│ • 收藏   │  │                 │ │                 │     │
│ • 設定   │  │  TREND CHART    │ │  QUICK FILTER   │     │
│          │  │                 │ │  [Presets]      │     │
│          │  └─────────────────┘ └─────────────────┘     │
│          │                                               │
│          │  ┌───────────────────────────────────────┐   │
│          │  │ TOP RANKED PROPERTIES                 →   │
│          │  │ [Card] [Card] [Card] [Card] [Card]   │   │
│          │  └───────────────────────────────────────┘   │
│          │                                               │
│          │  ┌───────────────────────────────────────┐   │
│          │  │ RECENT ACTIVITY                       │   │
│          │  │ [Table with recent changes]           │   │
│          │  └───────────────────────────────────────┘   │
└──────────┴───────────────────────────────────────────────┘
```

### 7.2 Search/Browse

```
┌──────────────────────────────────────────────────────────┐
│ [← Back] 物件搜尋                     [Map View Toggle]  │
├──────────────────────────────────────────────────────────┤
│ FILTER BAR (Collapsible)                                 │
│ ┌──────────────────────────────────────────────────────┐ │
│ │ [District▼] [Price▼] [Area▼] [Age▼] [Type▼] [+More] │ │
│ │ Active: 桃園區, 中壢區 | 800-1500萬 | 25-40坪 [Clear] │ │
│ └──────────────────────────────────────────────────────┘ │
├──────────────────────────────────────────────────────────┤
│ RANKING: ●統一投資分數 ○投資潛力 │ SORT:[分數▼] │ 1,234 │
├──────────────────────────────────────────────────────────┤
│ ┌──────────────────────────────────────────────────────┐ │
│ │ [□] │ Property          │ Score │ Price │ Area │ ♡  │ │
│ │─────┼───────────────────┼───────┼───────┼──────┼────│ │
│ │ [□] │ 中壢區環北路123號 │  92   │1,250萬│ 32坪 │ ♡  │ │
│ │ [□] │ 桃園區中正路456號 │  88   │ 980萬 │ 28坪 │ ○  │ │
│ │ [□] │ 平鎮區南京路789號 │  85   │1,100萬│ 35坪 │ ♡  │ │
│ │ ... │                   │       │       │      │    │ │
│ └──────────────────────────────────────────────────────┘ │
│ [< Prev] Page 1 of 25 [Next >]           [10▼] per page  │
└──────────────────────────────────────────────────────────┘
```

### 7.3 Map View

```
┌──────────────────────────────────────────────────────────┐
│ [← Back] 地圖瀏覽                      [List View Toggle]│
├──────────────────────────────────────────────────────────┤
│                                              ┌──────────┐│
│                                              │ LAYERS   ││
│                                              │ ☑ Markers││
│              MAP CANVAS                      │ ☐ Heat   ││
│            (Leaflet/OSM)                     │ ☐ Choro  ││
│                                              │ ☑ Cluster││
│          [Taoyuan Districts]                 └──────────┘│
│                                                          │
│   [🔍 Search this area]                                  │
│                                              ┌──────────┐│
│                                              │ MINI     ││
│                                              │ FILTER   ││
│                                              │ [Price▼] ││
├──────────────────────────────────────────────┴──────────┤│
│ PROPERTY SIDEBAR (320px)                    [Collapse →]││
│ ┌──────────────────────────────────────────────────────┐││
│ │ Selected: 桃園區中正路123號                          │││
│ │ ┌──────────────────────────────────────────────────┐│││
│ │ │ [Property Card - Expanded]                       ││││
│ │ │ [ML Prediction Summary]                          ││││
│ │ │ [Actions: ♡ Favorite, 📍 Navigate, 📞 Contact]   ││││
│ │ └──────────────────────────────────────────────────┘│││
│ └──────────────────────────────────────────────────────┘││
└──────────────────────────────────────────────────────────┘
```

### 7.4 Property Detail

```
┌──────────────────────────────────────────────────────────┐
│ [← Back to Results]                   [♡] [Share] [Print]│
├──────────────────────────────────────────────────────────┤
│ HERO SECTION                                             │
│ ┌────────────────────────────────────┬──────────────────┐│
│ │                                    │   KEY METRICS    ││
│ │    [Image Gallery / Street View]   │   Score: 92/100  ││
│ │                                    │   總價: 1,250萬  ││
│ │                                    │   單價: 38.5萬/坪││
│ │                                    │   [Add to 收藏]  ││
│ └────────────────────────────────────┴──────────────────┘│
├──────────────────────────────────────────────────────────┤
│ TABS: [基本資訊] [ML預測] [歷史趨勢] [周邊比較] [筆記]   │
├──────────────────────────────────────────────────────────┤
│ TAB CONTENT                                              │
│ ┌──────────────────────────────────────────────────────┐ │
│ │ 地址: 桃園市桃園區中正路123號4樓                      │ │
│ │ 建物類型: 電梯大樓  |  樓層: 4F/12F  |  屋齡: 15年   │ │
│ │ 建坪: 32.5坪  |  主建物: 24.8坪  |  公設比: 31.2%    │ │
│ │ 格局: 3房2廳2衛  |  朝向: 南  |  車位: 坡道平面       │ │
│ └──────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

### 7.5 Favorites/Pipeline

```
┌──────────────────────────────────────────────────────────┐
│ [← Back] 我的收藏                   [View: Kanban | List]│
├──────────────────────────────────────────────────────────┤
│ SUMMARY BAR                                              │
│ ┌──────────────────────────────────────────────────────┐ │
│ │ 總計: 23 物件 | 追蹤:12 | 聯繫:3 | 議價:2 | 購買:1 | 捨棄:5 │ │
│ └──────────────────────────────────────────────────────┘ │
├──────────────────────────────────────────────────────────┤
│ KANBAN VIEW (5 columns)                                  │
│ ┌─────────┬─────────┬─────────┬─────────┬─────────┐     │
│ │ 追蹤中  │ 已聯繫  │ 議價中  │ 已購買  │ 已捨棄  │     │
│ │ (12)    │ (3)     │ (2)     │ (1)     │ (5)     │     │
│ ├─────────┼─────────┼─────────┼─────────┼─────────┤     │
│ │ [Card]  │ [Card]  │ [Card]  │ [Card]  │ [Card]  │     │
│ │ [Card]  │ [Card]  │ [Card]  │         │ [Card]  │     │
│ │ Drag &  │         │         │         │ ...     │     │
│ │ Drop    │         │         │         │         │     │
│ └─────────┴─────────┴─────────┴─────────┴─────────┘     │
├──────────────────────────────────────────────────────────┤
│ NOTES PANEL (Expandable)                                 │
│ ┌──────────────────────────────────────────────────────┐ │
│ │ Selected: 桃園區中正路123號                          │ │
│ │ Notes: [Add note input...]                          │ │
│ │ History: 2026-02-08 - 已電聯屋主，報價1,200萬        │ │
│ └──────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

---

## 8. Animation & Transitions

### 8.1 Timing Functions

```css
:root {
  /* Standard easing */
  --ease-default: cubic-bezier(0.4, 0, 0.2, 1);
  --ease-in: cubic-bezier(0.4, 0, 1, 1);
  --ease-out: cubic-bezier(0, 0, 0.2, 1);
  --ease-in-out: cubic-bezier(0.4, 0, 0.2, 1);

  /* Spring-like for "Liquid Glass" feel */
  --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
  --ease-bounce: cubic-bezier(0.68, -0.55, 0.265, 1.55);

  /* Durations */
  --duration-instant: 75ms;
  --duration-fast: 150ms;
  --duration-normal: 200ms;
  --duration-slow: 300ms;
  --duration-slower: 500ms;
}
```

### 8.2 Interaction Animations

| Interaction | Duration | Easing | Properties |
|-------------|----------|--------|------------|
| Button hover | 150ms | ease-out | background, border-color |
| Button press | 75ms | ease-in | scale(0.98), opacity |
| Card hover | 200ms | ease-out | shadow, translateY(-2px) |
| Dropdown open | 200ms | ease-spring | opacity, scaleY |
| Modal open | 300ms | ease-spring | opacity, scale |
| Sidebar collapse | 200ms | ease-in-out | width |
| Tab switch | 150ms | ease-out | opacity (crossfade) |
| Filter chip add | 200ms | ease-spring | opacity, scale |
| Loading spinner | 1000ms | linear | rotation |
| Skeleton pulse | 1500ms | ease-in-out | opacity |
| Toast enter | 300ms | ease-spring | translateY, opacity |
| Toast exit | 200ms | ease-in | translateY, opacity |

### 8.3 Micro-interactions

```css
/* Button press feedback */
.button:active {
  transform: scale(0.98);
  transition: transform var(--duration-instant) var(--ease-in);
}

/* Card hover lift */
.card:hover {
  transform: translateY(-2px);
  box-shadow: var(--elevation-2);
  transition: all var(--duration-normal) var(--ease-out);
}

/* Favorite heart animation */
@keyframes heartBeat {
  0%, 100% { transform: scale(1); }
  25% { transform: scale(1.2); }
  50% { transform: scale(0.95); }
  75% { transform: scale(1.1); }
}
.favorite-added {
  animation: heartBeat 400ms var(--ease-spring);
}

/* Loading skeleton shimmer */
@keyframes shimmer {
  0% { background-position: -200% 0; }
  100% { background-position: 200% 0; }
}
.skeleton {
  background: linear-gradient(90deg,
    hsl(var(--muted)) 25%,
    hsl(var(--muted-foreground) / 0.1) 50%,
    hsl(var(--muted)) 75%
  );
  background-size: 200% 100%;
  animation: shimmer 1.5s infinite;
}
```

### 8.4 Reduced Motion Support

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
  }
}
```

---

## 9. State Handling

### 9.1 Empty States

| Context | Icon | Title | Description | Action |
|---------|------|-------|-------------|--------|
| No search results | SearchX | 找不到符合條件的物件 | 嘗試調整篩選條件或擴大搜尋範圍 | 清除篩選 |
| Empty favorites | Heart | 尚未收藏任何物件 | 瀏覽物件並點擊愛心加入收藏 | 開始瀏覽 |
| No data available | Database | 資料載入中或暫無資料 | 請稍後再試或檢查網路連線 | 重新載入 |
| Offline mode | WifiOff | 目前為離線模式 | 部分功能可能無法使用 | 重新連線 |

### 9.2 Loading States

**Skeleton Patterns**:
- Match component structure with gray placeholder shapes
- Pulse animation (1.5s, ease-in-out)
- Preserve layout to prevent content shift

**Status Indicators**:
| State | Icon | Text | Color |
|-------|------|------|-------|
| LOADING | Loader2 (spinning) | 載入中... | muted-foreground |
| CALCULATING | Calculator | ML計算中... | primary |
| SYNCING | RefreshCw (spinning) | 同步中... | info |
| OFFLINE | WifiOff | 離線模式 | warning |
| READY | Check | 就緒 | success |

### 9.3 Error States

| Type | Icon | Color | Actions |
|------|------|-------|---------|
| Network error | WifiOff | warning | 重試, 離線模式 |
| Server error | ServerCrash | destructive | 重試, 回報問題 |
| Validation | AlertTriangle | warning | (inline field errors) |
| Not found | FileQuestion | muted | 返回列表 |
| Permission | Lock | destructive | 登入, 返回 |

### 9.4 Toast Notifications

```typescript
// Success
toast.success('物件已加入收藏');

// Error with action
toast.error('儲存失敗', {
  description: '請檢查網路連線後重試',
  action: { label: '重試', onClick: handleRetry },
});

// Loading promise
toast.promise(saveData(), {
  loading: '儲存中...',
  success: '儲存成功',
  error: '儲存失敗',
});
```

---

## 10. Mobile Responsiveness

### 10.1 Breakpoint Strategy

| Breakpoint | Width | Device | Adaptation |
|------------|-------|--------|------------|
| sm | < 640px | Mobile | Single column, bottom sheets |
| md | 640-767px | Mobile landscape | 2 columns where possible |
| lg | 768-1023px | Tablet | Collapsible sidebar |
| xl | 1024-1279px | Desktop | Full sidebar |
| 2xl | ≥ 1280px | Large desktop | Extended content area |

### 10.2 Component Adaptations

| Component | Desktop | Mobile |
|-----------|---------|--------|
| Sidebar | Fixed 280px | Bottom drawer |
| Data Table | Full table | Card list |
| Filter Panel | Horizontal bar | Bottom sheet |
| Property Cards | Grid 4-col | Stack 1-col |
| Map View | Split (map + sidebar) | Full + swipe sheet |
| Charts | Full size | Simplified/mini |
| Kanban | 4 columns | Vertical stack |

### 10.3 Touch Optimizations

```css
@media (max-width: 768px) {
  /* Larger touch targets */
  .button, .chip, .icon-button {
    min-height: 44px;
    min-width: 44px;
  }

  .table-row {
    min-height: 56px;
  }

  /* Increased tap area */
  .card {
    padding: var(--spacing-4);
  }
}
```

**Gestures**:
- Swipe left on card: Quick actions (favorite, remove)
- Swipe down on drawer: Dismiss
- Pull to refresh on lists

### 10.4 Offline Mode & Auto-Save System (開發者註釋 #4 回應)

> **研究結論**: 完整的自動儲存策略可顯著提升使用者體驗

#### 10.4.1 Auto-Save 行為規範

**完整自動儲存清單**:

| 資料類型 | 觸發時機 | 儲存位置 | 同步策略 |
|----------|----------|----------|----------|
| 篩選偏好 | 變更後 2s (debounced) | Local + Cloud | Overwrite |
| 地圖狀態 (中心、縮放、圖層) | 變更後 2s (debounced) | Local | Session-based |
| 排序偏好 | 立即 | Local | Persist |
| 瀏覽過的物件 (最近 50 筆) | 瀏覽時 | Local + Cloud | Append |
| 捲動位置 | 捲動時 (debounced) | Session | 返回時恢復 |
| 收藏/Pipeline | 立即 | Cloud (必要) | Conflict: server wins |
| 筆記 | 變更後 2s (debounced) | Cloud + Offline buffer | Conflict: merge |
| 比較清單 | Session | Local | 關閉時清除 |
| 搜尋歷史 | 搜尋後 | Local | 保留最近 20 筆 |
| 列表展示偏好 (卡片/表格) | 變更時 | Local | Persist |
| 每頁顯示數量 | 變更時 | Local | Persist |
| 暗色模式偏好 | 變更時 | Local + Cloud | Sync |
| 語言偏好 | 變更時 | Local + Cloud | Sync |
| 通知設定 | 變更時 | Cloud | - |

#### 10.4.2 使用者行為追蹤 (UX 優化)

**可追蹤的操作行為**:

| 行為 | 用途 | 隱私考量 |
|------|------|----------|
| 物件瀏覽時間 | 個人化推薦 | 本地處理，不上傳 |
| 篩選組合頻率 | 智慧篩選預設 | 匿名統計可上傳 |
| 常用行政區 | 預設區域設定 | 本地處理 |
| 價格範圍偏好 | 智慧預設 | 本地處理 |
| 收藏物件特徵 | 相似物件推薦 | 本地 ML |
| 捨棄原因 | 負面偏好學習 | 本地處理 |

#### 10.4.3 狀態恢復機制

```typescript
// Session 恢復邏輯
interface SessionState {
  filters: FilterState;
  mapState: MapState;
  scrollPosition: number;
  activeTab: string;
  expandedCards: string[];
  sortOrder: SortState;
  displayMode: 'card' | 'table';
}

// 恢復優先級
// 1. URL 參數 (可分享連結)
// 2. Session Storage (當前 tab)
// 3. Local Storage (跨 session)
// 4. 使用者偏好設定 (Cloud)
// 5. 系統預設值
```

#### 10.4.4 Cached Data

**離線可用資料**:
- Favorite properties with full prediction data
- Recently viewed properties (last 50)
- Map tiles for Taoyuan (pre-downloaded)
- Search index for cached properties
- 使用者設定和偏好
- 所有本地儲存的行為記錄

**Sync Strategy**:
- Auto-sync when connection restored
- Conflict resolution: server wins for prices
- Local edits (notes, ratings) sync to cloud
- Background sync with exponential backoff

**UI Indicators**:
- Persistent banner: "離線模式 - 部分功能受限"
- Grayed-out unavailable actions
- "Pending sync" badges on queued items
- Auto-save indicator: ☁️ Saved / 🔄 Saving...

---

## 11. Accessibility

### 11.1 WCAG 2.1 AA Compliance

| Requirement | Target | Implementation |
|-------------|--------|----------------|
| Color contrast | 4.5:1 (normal), 3:1 (large) | All text meets ratio |
| Focus indicators | Visible on all interactive | 2px solid ring |
| Keyboard navigation | Full functionality | Tab order, skip links |
| Screen reader | Proper ARIA labels | Semantic HTML + ARIA |
| Motion sensitivity | Respect preferences | prefers-reduced-motion |

### 11.2 Focus Management

```css
/* Visible focus rings */
:focus-visible {
  outline: 2px solid hsl(var(--ring));
  outline-offset: 2px;
}

/* Skip link */
.skip-link {
  position: absolute;
  left: -9999px;
}
.skip-link:focus {
  left: 50%;
  transform: translateX(-50%);
  top: var(--spacing-4);
  z-index: 100;
}
```

### 11.3 ARIA Labels

```tsx
// Price display with context
<span aria-label={`總價 ${price} 萬元新台幣`}>
  <span aria-hidden="true">{price} 萬</span>
</span>

// Sortable table header
<th
  scope="col"
  aria-sort={sorting === 'asc' ? 'ascending' : 'descending'}
>
  <Button aria-label={`排序依據 ${columnName}`}>
    {columnName} <SortIcon />
  </Button>
</th>
```

### 11.4 Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Ctrl+K` | Open search |
| `Ctrl+F` | Toggle filters |
| `Ctrl+M` | Toggle map view |
| `Esc` | Close modal/drawer |
| `J/K` | Navigate list (vim-style) |
| `Enter` | Select/open item |
| `F` | Toggle favorite |

### 11.5 Taiwan-Specific Accessibility

- Support Traditional Chinese screen readers
- 坪/萬 units read correctly by assistive tech
- District names available in romanized forms

---

## 12. Technology Stack

### 12.1 Recommended Stack

| Layer | Technology | Rationale |
|-------|------------|-----------|
| **MVP Frontend** | Streamlit | Rapid Python-native prototyping |
| **Production Frontend** | Next.js 14+ / React 19 | Scalable, TypeScript, App Router |
| **Component Library** | shadcn/ui | Accessible, customizable, Tailwind |
| **Charts** | Plotly.js / Recharts | Interactive data visualization |
| **Maps** | Leaflet + OpenStreetMap | Free, unlimited, Taiwan NLSC tiles |
| **State Management** | TanStack Query + Zustand | Server + client state |
| **Styling** | Tailwind CSS 4 | Utility-first, design tokens |
| **Animation** | Framer Motion | Declarative, gesture support |

### 12.2 Free Tools (Cost Requirement) - 開發者註釋 #5 回應

> **研究結論**: 現有技術棧確認為最佳選擇，額外推薦以下免費高評價工具

**基礎免費工具**:

| Category | Tool | Cost |
|----------|------|------|
| Maps | Leaflet + OpenStreetMap | Free |
| Navigation | URL schemes (`geo:lat,lng`) | Free |
| Notifications | Web Push API | Free |
| Offline | Service Worker + IndexedDB | Free |
| Tiles | Taiwan NLSC | Free |

**推薦新增工具** (免費、高評價):

| Tool | Purpose | Why Add | Stars/Rating |
|------|---------|---------|--------------|
| **TanStack Table** | 複雜資料表格 | 排序/篩選/分頁內建，優於自製 | 26k+ ⭐ |
| **React Hook Form + Zod** | 表單驗證 | 類型安全、高效能 | 42k+ ⭐ |
| **date-fns** | 日期處理 | 輕量、tree-shakeable | 35k+ ⭐ |
| **Dexie.js** | IndexedDB 包裝 | 離線模式必備 | 11k+ ⭐ |
| **Workbox** | PWA 工具 | Service Worker 管理 | 12k+ ⭐ |
| **nuqs** | URL 狀態管理 | 可分享篩選連結 | 4k+ ⭐ |
| **usehooks-ts** | React Hooks 合集 | useDebounce, useLocalStorage 等 | 6k+ ⭐ |
| **cmdk** | 命令面板 | Spotlight-style 搜尋 | 9k+ ⭐ |
| **vaul** | Drawer 組件 | 行動裝置友善抽屜 | 6k+ ⭐ |

**技術棧驗證總結**:

| 層級 | 選擇 | 狀態 | 備註 |
|------|------|------|------|
| UI Framework | Next.js 14+ / React 19 | ✅ 確認 | App Router 最佳實踐 |
| Component Library | shadcn/ui | ✅ 確認 | 可客製、Accessible |
| Styling | Tailwind CSS 4 | ✅ 確認 | Design tokens 內建 |
| State | TanStack Query + Zustand | ✅ 確認 | Server + Client 分離 |
| Charts | Plotly.js / Recharts | ✅ 確認 | 互動式資料視覺化 |
| Maps | Leaflet + OSM | ✅ 確認 | 免費、無限制 |
| Animation | Framer Motion | ✅ 確認 | 聲明式、手勢支援 |
| Form | React Hook Form + Zod | ✅ 新增 | 類型安全驗證 |
| Table | TanStack Table | ✅ 新增 | 專業資料表格 |
| Offline | Dexie.js + Workbox | ✅ 新增 | PWA 完整支援 |

### 12.3 shadcn/ui Components

Pre-built components to use:
- Button, Card, Badge, Chip
- Table (TanStack Table integration)
- Form, Input, Select, Slider, Checkbox
- Dialog, Sheet, Popover, Tooltip
- Tabs, Accordion, Collapsible
- Toast (sonner)
- Command (search)
- Charts (built-in)

---

## 13. Implementation Roadmap

### Phase 1: Streamlit MVP
- [ ] Basic layout with st.columns
- [ ] Data tables with st.dataframe
- [ ] Simple filters with st.selectbox/slider
- [ ] Folium map integration
- [ ] Session state for favorites

### Phase 2: Design System Setup
- [ ] Configure Tailwind CSS 4
- [ ] Define CSS variables (design tokens)
- [ ] Set up shadcn/ui
- [ ] Create typography and color utilities

### Phase 3: Core Components
- [ ] PropertyCard (all variants)
- [ ] FilterPanel (14+ filters)
- [ ] RankingSelector
- [ ] DataTable with TanStack Table
- [ ] MapView with React-Leaflet

### Phase 4: Advanced Features
- [ ] PredictionTransparencyPanel (6 tabs with charts)
- [ ] FavoritesPipeline (5-stage Kanban)
- [ ] Offline mode with service workers
- [ ] Notifications system

### Phase 5: Polish & Testing
- [ ] Accessibility audit (WCAG 2.1 AA)
- [ ] Performance optimization
- [ ] Responsive testing (all breakpoints)
- [ ] User acceptance testing

---

## 14. References

### Apple Human Interface Guidelines
- [Typography](https://developer.apple.com/design/human-interface-guidelines/typography)
- [Color](https://developer.apple.com/design/human-interface-guidelines/color)
- [Layout](https://developer.apple.com/design/human-interface-guidelines/layout)

### Dashboard UI/UX
- [Dashboard Design Principles - UXPin](https://www.uxpin.com/studio/blog/dashboard-design-principles/)
- [Data Tables UX - Pencil & Paper](https://www.pencilandpaper.io/articles/ux-pattern-analysis-enterprise-data-tables)

### Map UI Patterns
- [Map UI Patterns](https://mapuipatterns.com/)
- [Cluster Markers](https://mapuipatterns.com/cluster-marker/)

### Component Libraries
- [shadcn/ui](https://ui.shadcn.com/)
- [Tailwind CSS](https://tailwindcss.com/)

### Cognitive Psychology
- [Cognitive Psychology for UX - UXPin](https://www.uxpin.com/studio/blog/cognitive-psychology-for-ux-design/)
- [NN/G Psychology Study Guide](https://www.nngroup.com/articles/psychology-study-guide/)

---

*Document Version: 1.1.0*
*Created: 2026-02-09*
*Last Updated: 2026-02-09*
*Related Documents: [USER_REQUIREMENTS_ANALYSIS.md](../USER_REQUIREMENTS_ANALYSIS.md), [PROJECT_KNOWLEDGE_BASE.md](../PROJECT_KNOWLEDGE_BASE.md)*
