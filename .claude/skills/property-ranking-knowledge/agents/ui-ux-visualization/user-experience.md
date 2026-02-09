# User Experience

Interaction patterns and UX design for property ranking applications.

## Core UX Principles

### For Property Investors

1. **Speed to Decision**: Show key metrics immediately
2. **Trust Through Transparency**: Explain predictions
3. **Actionable Output**: Clear next steps
4. **Mobile-First**: Field usability

## Information Hierarchy

### Primary (Always Visible)
- Asking price vs predicted price
- Difference percentage
- Quality grade
- Address

### Secondary (On Demand)
- Multi-scope predictions
- Comparable transactions
- Confidence intervals
- Price history

### Tertiary (Deep Dive)
- Model details
- Raw transaction data
- Technical metrics

## Interaction Patterns

### Search & Filter Flow
```
┌─────────────────────────────────────────────┐
│  Location Search                            │
│  [桃園市                    ▼] [Search]     │
├─────────────────────────────────────────────┤
│  Quick Filters                              │
│  [Price: 300-1000萬] [Age: <30yr] [3房+]    │
├─────────────────────────────────────────────┤
│  Results: 156 listings                      │
│  Sort: [Best Deals ▼]                       │
└─────────────────────────────────────────────┘
```

### Property Card
```
┌─────────────────────────────────────────────┐
│ 🏠 桃園市桃園區中正路100號                   │
│ 30坪 | 5F/12F | 15年 | 3房2廳                │
├─────────────────────────────────────────────┤
│  Asking    Predicted    Diff                │
│  850萬     920萬       -7.6% 🟢             │
├─────────────────────────────────────────────┤
│  Quality: A    Consistency: ✓               │
│  [View Details] [Save] [Compare]            │
└─────────────────────────────────────────────┘
```

### Prediction Detail
```
┌─────────────────────────────────────────────┐
│ Multi-Scope Predictions                     │
├─────────────────────────────────────────────┤
│ ML Model    ████████████████  55.2萬 (A)    │
│ Community   ████████████      52.0萬 (B)    │
│ 100m Radius ███████████████   54.5萬 (A)    │
│ Road Section████████████      51.8萬 (B)    │
├─────────────────────────────────────────────┤
│ Composite: 53.8萬/坪                        │
│ Range: 49.2 - 58.4萬 (90% CI)               │
│                                             │
│ ⚠️ Community prediction lower than others   │
│    Possible: building-specific factors      │
└─────────────────────────────────────────────┘
```

## Feedback Mechanisms

### Loading States
```python
import streamlit as st

# Spinner for quick operations
with st.spinner("Loading predictions..."):
    result = model.predict(listing)

# Progress bar for batch operations
progress = st.progress(0)
for i, listing in enumerate(listings):
    process(listing)
    progress.progress((i + 1) / len(listings))
```

### Error Messages
```python
# Contextual errors
if n_eff < 5:
    st.warning(
        "⚠️ **Limited Data**\n\n"
        "Only 4 comparable transactions found. "
        "Prediction may be less reliable. "
        "Consider looking at nearby areas."
    )

# Actionable errors
if not listings:
    st.info(
        "No listings match your criteria.\n\n"
        "**Suggestions:**\n"
        "- Expand your price range\n"
        "- Include more districts\n"
        "- Adjust building age filter"
    )
```

### Success States
```python
def show_good_deal_celebration(listing):
    """Highlight exceptional opportunities."""
    if listing["diff_pct"] < -15:
        st.balloons()
        st.success(
            f"🎉 **Exceptional Find!**\n\n"
            f"This property is {abs(listing['diff_pct']):.0f}% below market. "
            f"High consistency across all prediction methods."
        )
```

## Responsive Design

### Mobile Optimization
```python
import streamlit as st

# Detect screen width (approximate)
def get_layout():
    # Use columns for desktop, stack for mobile
    return st.columns(1) if st.session_state.get("mobile") else st.columns(3)

# Mobile-friendly tables
def show_mobile_ranking(listings):
    for listing in listings:
        with st.expander(f"{listing['address'][:25]}... | {listing['diff_pct']:.1f}%"):
            st.write(f"**Asking:** {listing['asking_price']:.0f}萬")
            st.write(f"**Predicted:** {listing['predicted_price']:.0f}萬")
            st.write(f"**Quality:** {listing['quality_grade']}")
```

## Accessibility

### Color Considerations
```python
# Colorblind-safe palette
COLORS = {
    "good": "#2E7D32",     # Green
    "neutral": "#F57C00",  # Orange
    "bad": "#C62828",      # Red
}

# Always pair color with icon/text
def status_indicator(diff_pct):
    if diff_pct < -5:
        return "🟢 Good Deal"
    elif diff_pct < 5:
        return "🟡 Fair Price"
    else:
        return "🔴 Above Market"
```

### Screen Reader Support
```python
# Descriptive labels
st.metric(
    label="Price Difference",
    value=f"{diff_pct:.1f}%",
    help="Difference between asking price and predicted market value. Negative = below market.",
)

# Alt text for charts
fig.update_layout(
    title="Price Distribution",
    meta={"description": "Histogram showing price per ping distribution for selected district"},
)
```

## Performance Perception

### Optimistic Updates
```python
# Show immediately, update after
placeholder = st.empty()
placeholder.info("Prediction: calculating...")

result = model.predict(listing)  # Actual calculation

placeholder.success(f"Prediction: {result['price']:.1f}萬/坪")
```

### Skeleton Loading
```python
def show_listing_skeleton():
    """Show placeholder while loading."""
    with st.container():
        st.markdown("▓" * 30)  # Title placeholder
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("▓" * 15)
        with col2:
            st.markdown("▓" * 15)
```

## User Flows

### First-Time User
```
1. Landing page with example prediction
2. "Try it yourself" CTA
3. Simple form (address only)
4. Show results with explanations
5. Prompt to explore more features
```

### Power User
```
1. Quick filters sidebar
2. Batch analysis tools
3. Export options
4. Saved searches
5. Custom thresholds
```

### Decision Support
```
1. Show listing
2. Explain why it's ranked here
3. Compare to similar properties
4. Suggest negotiation strategy
5. Save/share/export
```

## Onboarding

### Feature Discovery
```python
def show_first_time_hints():
    """Show hints for new users."""
    if not st.session_state.get("seen_hints"):
        st.info(
            "💡 **Tip:** Click on any property to see detailed "
            "predictions from multiple estimation methods."
        )

        if st.button("Got it!"):
            st.session_state.seen_hints = True
```

### Progressive Complexity
```python
# Simple mode (default)
with st.expander("Advanced Options", expanded=False):
    show_weight_sliders = st.checkbox("Customize scope weights")
    show_raw_data = st.checkbox("Show raw transaction data")

    if show_weight_sliders:
        ml_weight = st.slider("ML Weight", 0.0, 1.0, 0.25)
        # ... other weights
```

## Analytics

### Track User Actions
```python
import streamlit as st
from datetime import datetime

def log_action(action: str, details: dict = None):
    """Log user action for analytics."""
    if "action_log" not in st.session_state:
        st.session_state.action_log = []

    st.session_state.action_log.append({
        "action": action,
        "timestamp": datetime.now().isoformat(),
        "details": details or {},
    })


# Usage
log_action("search", {"district": "桃園區", "results": 45})
log_action("view_detail", {"listing_id": "abc123"})
```

## Related Topics

- `dashboard-design.md` - Implementation patterns
- `data-visualization.md` - Chart design
