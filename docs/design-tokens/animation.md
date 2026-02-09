# Animation Design Tokens

**Version**: 1.0.0
**Last Updated**: 2026-02-09
**Parent Document**: [UI_UX_DESIGN_PLAN.md](../UI_UX_DESIGN_PLAN.md)

---

## Timing Functions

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

---

## Interaction Animations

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

---

## Micro-interactions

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

---

## State Transition Animations

```css
/* Modal / Dialog */
.modal-enter {
  animation: modalEnter var(--duration-slow) var(--ease-spring);
}

@keyframes modalEnter {
  from {
    opacity: 0;
    transform: scale(0.95) translateY(-10px);
  }
  to {
    opacity: 1;
    transform: scale(1) translateY(0);
  }
}

.modal-exit {
  animation: modalExit var(--duration-normal) var(--ease-in);
}

@keyframes modalExit {
  from {
    opacity: 1;
    transform: scale(1);
  }
  to {
    opacity: 0;
    transform: scale(0.95);
  }
}

/* Drawer / Sheet */
.drawer-enter {
  animation: drawerSlideIn var(--duration-slow) var(--ease-out);
}

@keyframes drawerSlideIn {
  from {
    transform: translateX(100%);
  }
  to {
    transform: translateX(0);
  }
}

/* Accordion expand */
.accordion-content {
  animation: accordionExpand var(--duration-normal) var(--ease-out);
}

@keyframes accordionExpand {
  from {
    opacity: 0;
    height: 0;
  }
  to {
    opacity: 1;
    height: auto;
  }
}
```

---

## Loading States

```css
/* Spinner */
@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.spinner {
  animation: spin 1s linear infinite;
}

/* Pulse (for loading indicators) */
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.loading-pulse {
  animation: pulse 2s ease-in-out infinite;
}

/* Progress bar */
@keyframes progressIndeterminate {
  0% { transform: translateX(-100%); }
  100% { transform: translateX(100%); }
}

.progress-indeterminate::after {
  animation: progressIndeterminate 1.5s ease-in-out infinite;
}
```

---

## Map Marker Animations

```css
/* Pulsing marker for top-ranked properties */
@keyframes markerPulse {
  0%, 100% {
    box-shadow: 0 0 0 0 rgba(59, 130, 246, 0.7);
  }
  50% {
    box-shadow: 0 0 0 10px rgba(59, 130, 246, 0);
  }
}

.marker-top-ranked {
  animation: markerPulse 2s ease-in-out infinite;
}

/* Marker pop-in when loaded */
@keyframes markerPopIn {
  from {
    transform: scale(0);
    opacity: 0;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}

.marker-enter {
  animation: markerPopIn var(--duration-normal) var(--ease-spring);
}
```

---

## Reduced Motion Support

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

## Framer Motion Variants

```typescript
// Common animation variants for Framer Motion

export const fadeIn = {
  initial: { opacity: 0 },
  animate: { opacity: 1 },
  exit: { opacity: 0 },
  transition: { duration: 0.2 }
};

export const slideUp = {
  initial: { opacity: 0, y: 20 },
  animate: { opacity: 1, y: 0 },
  exit: { opacity: 0, y: 20 },
  transition: { duration: 0.3, ease: [0.34, 1.56, 0.64, 1] }
};

export const scaleIn = {
  initial: { opacity: 0, scale: 0.95 },
  animate: { opacity: 1, scale: 1 },
  exit: { opacity: 0, scale: 0.95 },
  transition: { duration: 0.2, ease: [0.34, 1.56, 0.64, 1] }
};

export const staggerChildren = {
  animate: {
    transition: {
      staggerChildren: 0.05
    }
  }
};
```

---

*Design Token Reference - Animation*
*Related: [typography.md](./typography.md) | [colors.md](./colors.md) | [spacing.md](./spacing.md)*
