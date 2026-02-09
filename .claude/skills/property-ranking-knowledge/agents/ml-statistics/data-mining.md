# Data Mining

Pattern discovery and anomaly detection for property market analysis.

## Overview

Data mining complements ML prediction by:
- Discovering hidden patterns in transaction data
- Detecting price anomalies and outliers
- Identifying market segments
- Finding temporal patterns

## Anomaly Detection

### Isolation Forest for Price Outliers

```python
from sklearn.ensemble import IsolationForest

def detect_price_anomalies(df: pd.DataFrame, contamination: float = 0.05) -> pd.DataFrame:
    """
    Detect unusual transactions using Isolation Forest.

    Args:
        contamination: Expected proportion of anomalies (5% default)

    Returns:
        DataFrame with anomaly flag and score
    """
    features = ["price_per_ping", "building_area", "building_age",
                "floor", "total_floors", "rooms"]

    X = df[features].dropna()

    iso_forest = IsolationForest(
        n_estimators=100,
        contamination=contamination,
        random_state=42,
    )

    df.loc[X.index, "anomaly_flag"] = iso_forest.fit_predict(X)
    df.loc[X.index, "anomaly_score"] = iso_forest.decision_function(X)

    # -1 = anomaly, 1 = normal
    df["is_anomaly"] = df["anomaly_flag"] == -1

    return df
```

### Local Outlier Factor (LOF)

```python
from sklearn.neighbors import LocalOutlierFactor

def detect_local_outliers(df: pd.DataFrame, n_neighbors: int = 20) -> pd.DataFrame:
    """
    LOF: Detects outliers relative to local neighborhood.

    Better than Isolation Forest when:
    - Density varies across dataset
    - Outliers are contextual (e.g., cheap in expensive area)
    """
    features = ["price_per_ping", "lat", "lon", "building_area", "building_age"]
    X = df[features].dropna()

    lof = LocalOutlierFactor(n_neighbors=n_neighbors)

    df.loc[X.index, "lof_flag"] = lof.fit_predict(X)
    df.loc[X.index, "lof_score"] = lof.negative_outlier_factor_

    df["is_local_outlier"] = df["lof_flag"] == -1

    return df
```

### Anomaly Categories

```python
def categorize_anomaly(row: pd.Series, district_stats: dict) -> str:
    """
    Categorize why a transaction is anomalous.
    """
    district = row["district"]
    stats = district_stats[district]

    price_z = (row["price_per_ping"] - stats["mean"]) / stats["std"]

    if price_z > 3:
        return "EXTREMELY_HIGH_PRICE"
    elif price_z < -3:
        return "EXTREMELY_LOW_PRICE"
    elif row["building_age"] > 50 and price_z > 1:
        return "OLD_BUT_EXPENSIVE"
    elif row["building_age"] < 5 and price_z < -1:
        return "NEW_BUT_CHEAP"
    elif row["floor"] == row["total_floors"] and price_z < 0:
        return "TOP_FLOOR_UNDERPRICED"
    else:
        return "OTHER_ANOMALY"
```

## Clustering for Market Segmentation

### K-Means Clustering

```python
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

def segment_market(df: pd.DataFrame, n_clusters: int = 5) -> pd.DataFrame:
    """
    Segment properties into market clusters.

    Useful for:
    - Understanding market segments
    - Comparing within-segment pricing
    - Tailoring analysis to segment
    """
    features = ["price_per_ping", "building_area", "building_age",
                "floor_ratio", "rooms"]

    X = df[features].dropna()

    # Standardize features
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # Cluster
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    df.loc[X.index, "cluster"] = kmeans.fit_predict(X_scaled)

    # Describe clusters
    cluster_stats = df.groupby("cluster")[features].agg(["mean", "std", "count"])

    return df, cluster_stats
```

### DBSCAN for Spatial Clustering

```python
from sklearn.cluster import DBSCAN

def spatial_clusters(df: pd.DataFrame, eps_meters: float = 500,
                     min_samples: int = 10) -> pd.DataFrame:
    """
    DBSCAN clustering based on geographic location.

    Discovers natural neighborhood boundaries without predefined count.
    """
    # Convert lat/lon to approximate meters
    coords = df[["lat", "lon"]].values

    # eps in degrees (approximate for Taiwan latitude)
    eps_deg = eps_meters / 111000  # ~111km per degree

    dbscan = DBSCAN(eps=eps_deg, min_samples=min_samples, metric="haversine")

    # DBSCAN expects radians for haversine
    coords_rad = np.radians(coords)
    df["spatial_cluster"] = dbscan.fit_predict(coords_rad)

    # -1 = noise (not in any cluster)
    df["is_spatial_noise"] = df["spatial_cluster"] == -1

    return df
```

## Temporal Pattern Mining

### Price Trend Detection

```python
def detect_price_trends(df: pd.DataFrame, window: int = 90) -> pd.DataFrame:
    """
    Detect price trends per district over time.
    """
    df = df.sort_values("transaction_date")

    trends = []

    for district in df["district"].unique():
        district_df = df[df["district"] == district].copy()

        if len(district_df) < window:
            continue

        # Rolling regression slope
        for i in range(window, len(district_df)):
            window_df = district_df.iloc[i-window:i]

            # Days since start
            x = (window_df["transaction_date"] - window_df["transaction_date"].min()).dt.days
            y = window_df["price_per_ping"]

            if len(x) > 1:
                slope, _, _, _, _ = stats.linregress(x, y)

                trends.append({
                    "district": district,
                    "date": district_df.iloc[i]["transaction_date"],
                    "price_trend_slope": slope,  # Price change per day
                    "price_trend_monthly": slope * 30,  # Per month
                })

    return pd.DataFrame(trends)
```

### Seasonality Analysis

```python
def analyze_seasonality(df: pd.DataFrame) -> dict:
    """
    Detect seasonal patterns in transaction volume and price.
    """
    df["month"] = df["transaction_date"].dt.month
    df["quarter"] = df["transaction_date"].dt.quarter

    monthly_stats = df.groupby("month").agg({
        "price_per_ping": ["mean", "std", "count"],
    }).droplevel(0, axis=1)

    quarterly_stats = df.groupby("quarter").agg({
        "price_per_ping": ["mean", "std", "count"],
    }).droplevel(0, axis=1)

    # Volume patterns
    peak_month = monthly_stats["count"].idxmax()
    low_month = monthly_stats["count"].idxmin()

    # Price patterns
    high_price_month = monthly_stats["mean"].idxmax()
    low_price_month = monthly_stats["mean"].idxmin()

    return {
        "monthly_stats": monthly_stats,
        "quarterly_stats": quarterly_stats,
        "peak_volume_month": peak_month,
        "low_volume_month": low_month,
        "high_price_month": high_price_month,
        "low_price_month": low_price_month,
    }
```

## Association Rule Mining

### Property Feature Associations

```python
from mlxtend.frequent_patterns import apriori, association_rules

def find_feature_associations(df: pd.DataFrame, min_support: float = 0.1) -> pd.DataFrame:
    """
    Find frequent co-occurring property features.

    Example findings:
    - High floor + elevator → higher price
    - Old building + ground floor → specific buyer segment
    """
    # Discretize continuous features
    df_binary = pd.DataFrame()

    df_binary["is_new"] = df["building_age"] <= 10
    df_binary["is_old"] = df["building_age"] > 30
    df_binary["is_large"] = df["building_area"] > df["building_area"].median()
    df_binary["is_high_floor"] = df["floor"] >= 10
    df_binary["is_top_floor"] = df["floor"] == df["total_floors"]
    df_binary["has_elevator"] = df["has_elevator"] == 1
    df_binary["is_expensive"] = df["price_per_ping"] > df["price_per_ping"].quantile(0.75)
    df_binary["is_cheap"] = df["price_per_ping"] < df["price_per_ping"].quantile(0.25)

    # Find frequent itemsets
    frequent = apriori(df_binary, min_support=min_support, use_colnames=True)

    # Generate rules
    rules = association_rules(frequent, metric="lift", min_threshold=1.5)

    return rules.sort_values("lift", ascending=False)
```

## Price Prediction Residual Analysis

```python
def analyze_prediction_residuals(y_true: np.ndarray, y_pred: np.ndarray,
                                  features: pd.DataFrame) -> dict:
    """
    Analyze prediction errors to find systematic patterns.

    Useful for:
    - Finding features model struggles with
    - Identifying data quality issues
    - Discovering missing features
    """
    residuals = y_true - y_pred

    # Overall stats
    analysis = {
        "mean_residual": np.mean(residuals),
        "std_residual": np.std(residuals),
        "skewness": stats.skew(residuals),
    }

    # Residuals by feature bins
    for col in features.columns:
        if features[col].dtype in ["int64", "float64"]:
            bins = pd.qcut(features[col], q=5, duplicates="drop")
            bin_residuals = pd.DataFrame({
                "residual": residuals,
                "bin": bins
            }).groupby("bin")["residual"].agg(["mean", "std"])

            analysis[f"residuals_by_{col}"] = bin_residuals

    return analysis
```

## Pattern-Based Alerts

```python
def generate_market_alerts(df: pd.DataFrame,
                           trend_df: pd.DataFrame) -> list[dict]:
    """
    Generate alerts based on detected patterns.
    """
    alerts = []

    # Price spike alert
    for district in df["district"].unique():
        district_trends = trend_df[trend_df["district"] == district]
        if len(district_trends) > 0:
            recent_trend = district_trends.iloc[-1]["price_trend_monthly"]
            if recent_trend > 0.5:  # > 0.5萬/坪 per month increase
                alerts.append({
                    "type": "PRICE_SPIKE",
                    "district": district,
                    "trend": recent_trend,
                    "message": f"{district} prices rising rapidly: +{recent_trend:.2f}萬/坪 per month"
                })

    # Anomaly cluster alert
    anomalies = df[df["is_anomaly"] == True]
    anomaly_counts = anomalies.groupby("district").size()
    for district, count in anomaly_counts.items():
        if count > 5:
            alerts.append({
                "type": "ANOMALY_CLUSTER",
                "district": district,
                "count": count,
                "message": f"High anomaly count in {district}: {count} unusual transactions"
            })

    return alerts
```

## Common Pitfalls

1. **Ignoring Feature Scaling**
   - Clustering/outlier detection sensitive to scale
   - Always standardize before distance-based methods

2. **Overfitting Patterns**
   - Small samples can show spurious patterns
   - Validate patterns on holdout data

3. **Temporal Leakage in Mining**
   - Patterns found on full data may not hold in future
   - Use temporal splits for validation

4. **Ignoring Spatial Autocorrelation**
   - Nearby properties are not independent
   - Use spatial-aware methods when appropriate

## Related Topics

- `ranking-algorithms.md` - Using patterns for ranking
- `confidence-intervals.md` - Uncertainty in pattern estimates
- `feature-engineering.md` - Creating features from patterns
