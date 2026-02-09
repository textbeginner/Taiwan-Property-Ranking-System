# Dashboard Design

Building interactive dashboards for property ranking with Streamlit and Gradio.

## Streamlit Quick Start

### Basic Layout
```python
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="Property Ranking System",
    page_icon="🏠",
    layout="wide",
)

# Sidebar for filters
with st.sidebar:
    st.header("Filters")
    district = st.selectbox("District", ["All", "桃園區", "中壢區", "平鎮區"])
    price_range = st.slider("Price Range (萬)", 100, 2000, (300, 1000))
    max_age = st.slider("Max Building Age", 0, 50, 30)

# Main content
st.title("🏠 Property Ranking Dashboard")

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("Total Listings", "279", "+12")
with col2:
    st.metric("Avg Diff %", "-5.2%", "-1.3%")
with col3:
    st.metric("Good Deals", "23", "+5")

# Property table
st.subheader("Top Opportunities")
st.dataframe(
    filtered_df[["address", "asking_price", "predicted_price", "diff_pct"]],
    use_container_width=True,
)
```

### Multi-Page App
```python
# pages/1_Search.py
import streamlit as st

st.title("Property Search")

# Search form
with st.form("search_form"):
    address = st.text_input("Address")
    area = st.number_input("Area (ping)", min_value=10.0, max_value=200.0)
    submitted = st.form_submit_button("Predict Price")

if submitted:
    result = predict_price(address, area)
    st.success(f"Predicted: {result['price']:.1f} 萬/坪")


# pages/2_Rankings.py
import streamlit as st

st.title("Property Rankings")
# ... ranking display


# pages/3_Analysis.py
import streamlit as st

st.title("Market Analysis")
# ... charts and analysis
```

### Session State
```python
import streamlit as st

# Initialize state
if "predictions" not in st.session_state:
    st.session_state.predictions = []

# Add to state
def save_prediction(result):
    st.session_state.predictions.append(result)

# Use state
st.write(f"Saved predictions: {len(st.session_state.predictions)}")
```

## Gradio for ML Interfaces

### Prediction Interface
```python
import gradio as gr

def predict_property(address, area, floor, age):
    """Prediction function for Gradio interface."""
    result = model.predict({
        "address": address,
        "area_ping": area,
        "floor": floor,
        "building_age": age,
    })
    return {
        "Predicted Price": f"{result['price']:.1f} 萬/坪",
        "Confidence": result["quality_grade"],
        "Range": f"{result['ci_lower']:.1f} - {result['ci_upper']:.1f}",
    }


# Create interface
demo = gr.Interface(
    fn=predict_property,
    inputs=[
        gr.Textbox(label="Address", placeholder="桃園市桃園區..."),
        gr.Slider(10, 100, value=30, label="Area (ping)"),
        gr.Slider(1, 30, value=5, label="Floor"),
        gr.Slider(0, 50, value=10, label="Building Age"),
    ],
    outputs=[
        gr.Label(label="Predicted Price"),
        gr.Label(label="Confidence"),
        gr.Label(label="Price Range"),
    ],
    title="Property Price Predictor",
    description="Enter property details to get price prediction",
)

demo.launch()
```

### Comparison Interface
```python
import gradio as gr

def compare_scopes(listing_id):
    """Compare predictions across scopes."""
    predictions = get_all_predictions(listing_id)

    # Format for display
    data = [
        [scope, f"{pred['price']:.1f}", pred['quality']]
        for scope, pred in predictions.items()
    ]

    return data


demo = gr.Interface(
    fn=compare_scopes,
    inputs=gr.Textbox(label="Listing ID"),
    outputs=gr.Dataframe(
        headers=["Scope", "Prediction", "Quality"],
        label="Scope Comparison"
    ),
)
```

## Layout Patterns

### Property Detail View
```python
import streamlit as st

def show_property_detail(listing):
    """Display single property details."""

    # Header
    st.header(listing["address"])

    # Key metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Asking", f"{listing['asking_price']:.0f}萬")
    with col2:
        st.metric("Predicted", f"{listing['predicted_price']:.0f}萬")
    with col3:
        delta = listing['diff_pct']
        st.metric("Diff", f"{delta:.1f}%", delta_color="inverse")
    with col4:
        st.metric("Quality", listing['quality_grade'])

    # Tabs for detail sections
    tab1, tab2, tab3 = st.tabs(["Predictions", "Comparables", "History"])

    with tab1:
        # Multi-scope predictions
        for scope, pred in listing['predictions'].items():
            st.write(f"**{scope}**: {pred['price']:.1f} ± {pred['std']:.1f}")

    with tab2:
        # Comparable transactions
        st.dataframe(listing['comparables'])

    with tab3:
        # Price history chart
        st.line_chart(listing['price_history'])
```

### Ranking List View
```python
import streamlit as st

def show_ranking_list(rankings):
    """Display ranked properties list."""

    st.subheader("Property Rankings")

    # Filters
    col1, col2 = st.columns(2)
    with col1:
        sort_by = st.selectbox("Sort by", ["Composite", "ML", "Community"])
    with col2:
        show_inconsistent = st.checkbox("Show inconsistent", value=False)

    # Ranking cards
    for i, listing in enumerate(rankings):
        if not show_inconsistent and listing['is_inconsistent']:
            continue

        with st.container():
            col1, col2, col3 = st.columns([3, 1, 1])

            with col1:
                st.markdown(f"**#{i+1}** {listing['address'][:40]}...")
                st.caption(f"{listing['area_ping']:.0f}坪 | {listing['building_age']}年")

            with col2:
                st.metric("Price", f"{listing['asking_price']:.0f}萬")

            with col3:
                color = "🟢" if listing['diff_pct'] < -5 else "🟡" if listing['diff_pct'] < 5 else "🔴"
                st.write(f"{color} {listing['diff_pct']:.1f}%")

            st.divider()
```

## Caching for Performance

```python
import streamlit as st
from datetime import timedelta

@st.cache_data(ttl=timedelta(hours=1))
def load_listings():
    """Cache listings for 1 hour."""
    return db.get_all_listings()


@st.cache_resource
def load_model():
    """Cache ML model (doesn't expire)."""
    return StackingEnsemble.load("model.pkl")


# Use cached resources
listings = load_listings()
model = load_model()
```

## Error Handling

```python
import streamlit as st

def safe_predict(listing):
    """Prediction with error handling."""
    try:
        with st.spinner("Calculating prediction..."):
            result = model.predict(listing)
        return result
    except InsufficientDataError:
        st.warning("Not enough data for reliable prediction")
        return None
    except Exception as e:
        st.error(f"Prediction failed: {e}")
        return None
```

## Deployment

### Streamlit Cloud
```toml
# .streamlit/config.toml
[theme]
primaryColor = "#1E88E5"
backgroundColor = "#FFFFFF"
secondaryBackgroundColor = "#F5F5F5"

[server]
maxUploadSize = 50
```

### Docker
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8501

CMD ["streamlit", "run", "app.py", "--server.port=8501"]
```

## Related Topics

- `data-visualization.md` - Charts and maps
- `user-experience.md` - Interaction patterns
