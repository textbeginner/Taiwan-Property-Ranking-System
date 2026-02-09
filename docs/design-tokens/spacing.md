# Spacing Design Tokens

**Version**: 1.0.0
**Last Updated**: 2026-02-09
**Parent Document**: [UI_UX_DESIGN_PLAN.md](../UI_UX_DESIGN_PLAN.md)

---

## Base 4px Spacing Scale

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

---

## Component Spacing Guidelines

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

---

## Layout Grid System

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

---

## Breakpoints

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

## Responsive Breakpoint Strategy

| Breakpoint | Width | Device | Adaptation |
|------------|-------|--------|------------|
| sm | < 640px | Mobile | Single column, bottom sheets |
| md | 640-767px | Mobile landscape | 2 columns where possible |
| lg | 768-1023px | Tablet | Collapsible sidebar |
| xl | 1024-1279px | Desktop | Full sidebar |
| 2xl | >= 1280px | Large desktop | Extended content area |

---

## Touch Target Sizes

```css
@media (max-width: 768px) {
  /* Larger touch targets for mobile */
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

---

## Whitespace Strategy

| Relationship | Spacing |
|--------------|---------|
| Related items | 8px |
| Grouped sections | 16px |
| Distinct sections | 24px |
| Major page divisions | 32px |

---

## Tailwind CSS Implementation

```javascript
// tailwind.config.js
module.exports = {
  theme: {
    spacing: {
      '0': '0',
      'px': '1px',
      '0.5': '0.125rem',
      '1': '0.25rem',
      '1.5': '0.375rem',
      '2': '0.5rem',
      '2.5': '0.625rem',
      '3': '0.75rem',
      '4': '1rem',
      '5': '1.25rem',
      '6': '1.5rem',
      '8': '2rem',
      '10': '2.5rem',
      '12': '3rem',
      '16': '4rem',
      '20': '5rem',
      '24': '6rem',
    },
    screens: {
      'sm': '640px',
      'md': '768px',
      'lg': '1024px',
      'xl': '1280px',
      '2xl': '1536px',
    },
  },
}
```

---

*Design Token Reference - Spacing*
*Related: [typography.md](./typography.md) | [colors.md](./colors.md) | [animation.md](./animation.md)*
