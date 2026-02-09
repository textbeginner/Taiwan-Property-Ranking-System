# Data Visualization

Charts, maps, and visual analytics for property data.

## Plotly Charts

### Price Distribution
```python
import plotly.express as px
import plotly.graph_objects as go

def plot_price_distribution(df, district=None):
    """Histogram of price per ping."""
    data = df if district is None else df[df["district"] == district]

    fig = px.histogram(
        data,
        x="price_per_ping",
        nbins=50,
        title=f"Price Distribution {f'- {district}' if district else ''}",
        labels={"price_per_ping": "Price (萬/坪)"},
        color_discrete_sequence=["#1E88E5"],
    )

    fig.add_vline(
        x=data["price_per_ping"].median(),
        line_dash="dash",
        annotation_text="Median",
    )

    return fig
```

### Multi-Scope Comparison
```python
def plot_scope_comparison(predictions: dict, asking_price: float):
    """Bar chart comparing predictions across scopes."""

    scopes = list(predictions.keys())
    values = [predictions[s]["point"] for s in scopes]
    errors = [(predictions[s]["ci_upper"] - predictions[s]["ci_lower"]) / 2 for s in scopes]

    fig = go.Figure()

    # Predictions bars
    fig.add_trace(go.Bar(
        x=scopes,
        y=values,
        error_y=dict(type="data", array=errors),
        name="Predicted",
        marker_color="#1E88E5",
    ))

    # Asking price line
    fig.add_hline(
        y=asking_price,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Asking: {asking_price:.0f}",
    )

    fig.update_layout(
        title="Multi-Scope Price Comparison",
        yaxis_title="Price (萬/坪)",
        showlegend=True,
    )

    return fig
```

### Price Trend Over Time
```python
def plot_price_trend(df, district: str):
    """Line chart of price trend by district."""

    monthly = df.groupby([
        df["transaction_date"].dt.to_period("M"),
        "district"
    ])["price_per_ping"].agg(["mean", "std", "count"]).reset_index()

    fig = px.line(
        monthly[monthly["district"] == district],
        x="transaction_date",
        y="mean",
        error_y="std",
        title=f"Price Trend - {district}",
        labels={"mean": "Avg Price (萬/坪)", "transaction_date": "Month"},
    )

    return fig
```

### Scatter with Trendline
```python
def plot_age_price_relationship(df):
    """Scatter plot of building age vs price."""

    fig = px.scatter(
        df,
        x="building_age",
        y="price_per_ping",
        color="building_type",
        trendline="lowess",
        title="Building Age vs Price",
        labels={
            "building_age": "Building Age (years)",
            "price_per_ping": "Price (萬/坪)",
        },
        opacity=0.6,
    )

    return fig
```

## Property Maps

### Folium Choropleth
```python
import folium
from folium.plugins import HeatMap

def create_price_heatmap(df, center=(24.99, 121.30)):
    """Create price heatmap using Folium."""

    m = folium.Map(
        location=center,
        zoom_start=13,
        tiles="cartodbpositron",
    )

    # Prepare heatmap data
    heat_data = [
        [row["lat"], row["lon"], row["price_per_ping"]]
        for _, row in df.iterrows()
        if pd.notna(row["lat"])
    ]

    HeatMap(
        heat_data,
        radius=15,
        blur=10,
        gradient={0.4: "blue", 0.65: "lime", 1: "red"},
    ).add_to(m)

    return m


def create_listing_map(listings, center=(24.99, 121.30)):
    """Map with clickable listing markers."""

    m = folium.Map(location=center, zoom_start=14)

    for listing in listings:
        if pd.isna(listing.get("lat")):
            continue

        # Color by price difference
        diff = listing.get("diff_pct", 0)
        if diff < -10:
            color = "green"
        elif diff < 0:
            color = "lightgreen"
        elif diff < 10:
            color = "orange"
        else:
            color = "red"

        popup_html = f"""
        <b>{listing['address'][:30]}</b><br>
        Asking: {listing['asking_price']:.0f}萬<br>
        Predicted: {listing['predicted_price']:.0f}萬<br>
        Diff: {diff:.1f}%
        """

        folium.CircleMarker(
            location=[listing["lat"], listing["lon"]],
            radius=8,
            color=color,
            fill=True,
            popup=folium.Popup(popup_html, max_width=200),
        ).add_to(m)

    return m
```

### Streamlit Map Integration
```python
import streamlit as st
from streamlit_folium import st_folium

def display_map(listings):
    """Display interactive map in Streamlit."""

    m = create_listing_map(listings)

    # Display with click events
    map_data = st_folium(
        m,
        width=800,
        height=500,
        returned_objects=["last_object_clicked"],
    )

    # Handle click
    if map_data["last_object_clicked"]:
        lat = map_data["last_object_clicked"]["lat"]
        lon = map_data["last_object_clicked"]["lng"]
        st.write(f"Clicked: {lat:.4f}, {lon:.4f}")
```

## Chart Components

### Gauge Chart (Quality Grade)
```python
def plot_quality_gauge(n_eff: float, max_n: float = 50):
    """Gauge showing prediction quality."""

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=n_eff,
        title={"text": "Effective Sample Size"},
        gauge={
            "axis": {"range": [0, max_n]},
            "bar": {"color": "#1E88E5"},
            "steps": [
                {"range": [0, 5], "color": "#FF5252"},
                {"range": [5, 15], "color": "#FFC107"},
                {"range": [15, 30], "color": "#8BC34A"},
                {"range": [30, max_n], "color": "#4CAF50"},
            ],
            "threshold": {
                "line": {"color": "black", "width": 2},
                "thickness": 0.75,
                "value": 15,
            },
        },
    ))

    return fig
```

### Confidence Interval Plot
```python
def plot_prediction_ci(result: dict):
    """Visualize prediction with confidence interval."""

    fig = go.Figure()

    # Prediction interval (wider)
    fig.add_trace(go.Scatter(
        x=[result["pi_lower"], result["pi_upper"]],
        y=[0, 0],
        mode="lines",
        line=dict(color="lightblue", width=20),
        name="Prediction Interval",
    ))

    # Confidence interval (narrower)
    fig.add_trace(go.Scatter(
        x=[result["ci_lower"], result["ci_upper"]],
        y=[0, 0],
        mode="lines",
        line=dict(color="steelblue", width=30),
        name="Confidence Interval",
    ))

    # Point estimate
    fig.add_trace(go.Scatter(
        x=[result["point"]],
        y=[0],
        mode="markers",
        marker=dict(color="red", size=15),
        name="Estimate",
    ))

    fig.update_layout(
        title="Price Prediction with Uncertainty",
        xaxis_title="Price (萬/坪)",
        yaxis=dict(visible=False),
        showlegend=True,
        height=200,
    )

    return fig
```

### Ranking Comparison
```python
def plot_ranking_comparison(df, top_n=20):
    """Compare rankings across scopes."""

    top = df.nsmallest(top_n, "composite_score")

    fig = go.Figure()

    scopes = ["ml", "community", "radius_100m", "road"]
    colors = ["#1E88E5", "#43A047", "#FB8C00", "#8E24AA"]

    for scope, color in zip(scopes, colors):
        col = f"diff_{scope}"
        if col in top.columns:
            fig.add_trace(go.Bar(
                name=scope,
                x=top["address"].str[:20],
                y=top[col],
                marker_color=color,
            ))

    fig.add_hline(y=0, line_dash="dash", line_color="black")

    fig.update_layout(
        title=f"Top {top_n} Properties - Scope Comparison",
        xaxis_title="Property",
        yaxis_title="Diff from Market (%)",
        barmode="group",
        xaxis_tickangle=-45,
    )

    return fig
```

## Export Options

### Save Charts
```python
import plotly.io as pio

def save_chart(fig, filename: str, format: str = "html"):
    """Save chart to file."""
    if format == "html":
        fig.write_html(filename)
    elif format == "png":
        fig.write_image(filename, width=1200, height=800)
    elif format == "pdf":
        fig.write_image(filename, format="pdf")
```

### Dashboard PDF Report
```python
from fpdf import FPDF

def generate_pdf_report(listings, charts):
    """Generate PDF report with charts."""

    pdf = FPDF()
    pdf.add_page()

    # Title
    pdf.set_font("Arial", "B", 16)
    pdf.cell(0, 10, "Property Ranking Report", ln=True)

    # Summary metrics
    pdf.set_font("Arial", "", 12)
    pdf.cell(0, 10, f"Total Listings: {len(listings)}", ln=True)

    # Add charts as images
    for i, chart in enumerate(charts):
        chart.write_image(f"temp_chart_{i}.png")
        pdf.image(f"temp_chart_{i}.png", w=180)

    pdf.output("report.pdf")
```

## Related Topics

- `dashboard-design.md` - Layout and components
- `user-experience.md` - Interaction design
