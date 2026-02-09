# Typography Design Tokens

**Version**: 1.0.0
**Last Updated**: 2026-02-09
**Parent Document**: [UI_UX_DESIGN_PLAN.md](../UI_UX_DESIGN_PLAN.md)

---

## Font Stack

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

---

## Typography Scale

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

---

## Taiwan-Specific Typography Rules

### Currency Display (萬 = 10,000 TWD)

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

### Area Display (坪 = 3.30579 m²)

```css
.area-display {
  font-family: var(--font-mono);
  font-size: 1rem;
  font-weight: 500;
}

/* Example: 32.5 坪 */
```

### Unit Price Display (萬/坪)

```css
.unit-price {
  font-family: var(--font-mono);
  font-size: 0.875rem;
}

/* Example: 38.5 萬/坪 */
```

### Mixed Content Rules

- Minimum 1.5x line-height for Chinese/English mixed text
- District names (區) use 600 weight
- ROC dates (民國) shown with Western dates (西元) in parentheses

---

## Tailwind CSS Implementation

```javascript
// tailwind.config.js
module.exports = {
  theme: {
    fontFamily: {
      sans: ['Inter', 'Noto Sans TC', '-apple-system', 'BlinkMacSystemFont', 'Segoe UI', 'sans-serif'],
      mono: ['JetBrains Mono', 'SF Mono', 'Consolas', 'monospace'],
    },
    fontSize: {
      'display-lg': ['2.25rem', { lineHeight: '1.1', letterSpacing: '-0.02em', fontWeight: '700' }],
      'display-md': ['1.875rem', { lineHeight: '1.2', letterSpacing: '-0.015em', fontWeight: '600' }],
      'heading-lg': ['1.5rem', { lineHeight: '1.25', letterSpacing: '-0.01em', fontWeight: '600' }],
      'heading-md': ['1.25rem', { lineHeight: '1.3', letterSpacing: '-0.01em', fontWeight: '600' }],
      'heading-sm': ['1rem', { lineHeight: '1.4', fontWeight: '600' }],
      'body-lg': ['1rem', { lineHeight: '1.5' }],
      'body-md': ['0.875rem', { lineHeight: '1.5' }],
      'body-sm': ['0.75rem', { lineHeight: '1.4', letterSpacing: '0.01em' }],
      'label': ['0.75rem', { lineHeight: '1.2', letterSpacing: '0.02em', fontWeight: '500' }],
    },
  },
}
```

---

*Design Token Reference - Typography*
*Related: [colors.md](./colors.md) | [spacing.md](./spacing.md) | [animation.md](./animation.md)*
