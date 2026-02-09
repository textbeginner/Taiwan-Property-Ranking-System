# Feature Engineering

Feature design for Taiwan property price prediction models.

## Feature Categories

### 1. Numeric Features (Direct)
```python
NUMERIC_FEATURES = [
    "building_area",      # 建物面積 (sqm)
    "main_area",          # 主建物面積
    "auxiliary_area",     # 附屬建物面積
    "balcony_area",       # 陽台面積
    "land_area",          # 土地面積
    "building_age",       # 屋齡 (at prediction time!)
    "floor",              # 樓層
    "total_floors",       # 總樓層
    "rooms",              # 房數
    "halls",              # 廳數
    "bathrooms",          # 衛浴數
    "common_area_ratio",  # 公設比
]
```

### 2. Categorical Features
```python
CATEGORICAL_FEATURES = [
    "district",           # 鄉鎮市區
    "building_type",      # 建物型態 (大樓/華廈/公寓/透天)
    "parking_type",       # 車位類別
    "use_zone",           # 使用分區
]
```

### 3. Engineered Ratio Features
```python
# Floor position
df["floor_ratio"] = df["floor"] / df["total_floors"]

# Area composition
df["main_area_ratio"] = df["main_area"] / df["building_area"]

# Room density
df["room_density"] = df["rooms"] / (df["building_area"] / PING_TO_SQM) * 100

# Bathroom adequacy
df["bathroom_ratio"] = df["bathrooms"] / df["rooms"]
```

### 4. Binary Indicator Features
```python
# Floor position indicators
df["is_top_floor"] = (df["floor"] == df["total_floors"]).astype(int)
df["is_ground_floor"] = (df["floor"] == 1).astype(int)
df["is_high_floor"] = ((df["floor"] >= 10) & (df["total_floors"] >= 12)).astype(int)

# Building characteristics
df["has_elevator"] = df["has_elevator"].map({"有": 1, "無": 0})
df["has_management"] = df["has_management"].map({"有": 1, "無": 0})
```

## Building Age Handling

**Critical**: Building age is among the most important features in Taiwan real estate.

### Age Calculation
```python
def calculate_true_building_age(row, prediction_date: datetime):
    """
    Calculate building age at prediction time.

    CRITICAL: Real estate records show age at TRANSACTION time,
    not current time. Must recalculate for predictions.

    Example:
    - Record from 2020: age = 20 years
    - Today is 2025
    - True current age = 20 + 5 = 25 years
    """
    completion_year = row["completion_year"]  # ROC year
    completion_year_western = completion_year + 1911

    age_at_prediction = prediction_date.year - completion_year_western
    return max(0, age_at_prediction)
```

### Age Feature Engineering
```python
# Quadratic term for non-linear effects
df["building_age_squared"] = df["building_age"] ** 2

# Age buckets (Taiwan market categories)
df["age_bucket"] = pd.cut(
    df["building_age"],
    bins=[0, 10, 20, 30, 40, 50, float("inf")],
    labels=["new", "recent", "mature", "old", "very_old", "ancient"]
)

# New building premium
df["is_new_building"] = (df["building_age"] <= 5).astype(int)
```

## Categorical Encoding

### Target Encoding (High Cardinality)
```python
from category_encoders import TargetEncoder

# For district (many unique values)
def temporal_target_encoding(train_df, test_df, column="district"):
    """
    Target encoding with temporal awareness.
    ONLY use training data to fit encoder.
    """
    encoder = TargetEncoder(cols=[column], smoothing=1.0)

    # Fit on training data only
    encoder.fit(train_df[[column]], train_df["price_per_ping"])

    # Transform both
    train_encoded = encoder.transform(train_df[[column]])
    test_encoded = encoder.transform(test_df[[column]])

    return train_encoded, test_encoded
```

### One-Hot Encoding (Low Cardinality)
```python
# For building type (4 categories)
building_type_dummies = pd.get_dummies(
    df["building_type"],
    prefix="type",
    drop_first=True  # Avoid multicollinearity
)
```

## Interaction Features

```python
# Floor × Total floors interaction
# Captures: 8/15 (mid-rise) vs 8/30 (high-rise low floor) are different
df["floor_total_interaction"] = df["floor_ratio"] * df["total_floors"]

# Age × Area interaction
# Older buildings often have different area patterns
df["age_area_interaction"] = df["building_age"] * df["building_area"]

# Room × Area interaction
# Same rooms in different sizes = different value
df["room_area_interaction"] = df["rooms"] * df["building_area"]
```

## Market Momentum Features

```python
def add_market_features(df: pd.DataFrame, reference_df: pd.DataFrame):
    """
    Add market trend features.

    CRITICAL: Only use past data to compute these!
    """
    df = df.sort_values("transaction_date")

    for i, row in df.iterrows():
        # Only use transactions BEFORE current date
        past = reference_df[reference_df["transaction_date"] < row["transaction_date"]]
        district_past = past[past["district"] == row["district"]]

        # 3-month average
        past_3m = district_past[
            district_past["transaction_date"] >= row["transaction_date"] - pd.Timedelta(days=90)
        ]
        df.loc[i, "district_avg_3m"] = past_3m["price_per_ping"].mean()

        # 6-month average
        past_6m = district_past[
            district_past["transaction_date"] >= row["transaction_date"] - pd.Timedelta(days=180)
        ]
        df.loc[i, "district_avg_6m"] = past_6m["price_per_ping"].mean()

        # Price trend
        if pd.notna(df.loc[i, "district_avg_3m"]) and pd.notna(df.loc[i, "district_avg_6m"]):
            df.loc[i, "price_trend"] = (
                df.loc[i, "district_avg_3m"] / df.loc[i, "district_avg_6m"] - 1
            )

    return df
```

## Seasonality Features

```python
# Cyclical encoding (avoids discontinuity at year boundary)
df["month_sin"] = np.sin(2 * np.pi * df["transaction_date"].dt.month / 12)
df["month_cos"] = np.cos(2 * np.pi * df["transaction_date"].dt.month / 12)

df["quarter_sin"] = np.sin(2 * np.pi * df["transaction_date"].dt.quarter / 4)
df["quarter_cos"] = np.cos(2 * np.pi * df["transaction_date"].dt.quarter / 4)
```

## PCA for Correlated Features

```python
from sklearn.decomposition import PCA

# Area features are highly correlated
area_cols = ["building_area", "main_area", "land_area", "auxiliary_area", "balcony_area"]

# Standardize first
scaler = StandardScaler()
area_scaled = scaler.fit_transform(df[area_cols])

# Reduce to 2 components (typically captures 90%+ variance)
pca = PCA(n_components=2)
area_pca = pca.fit_transform(area_scaled)

df["area_pca_1"] = area_pca[:, 0]  # Overall size
df["area_pca_2"] = area_pca[:, 1]  # Area composition
```

## Missing Value Handling

```python
def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Strategy for missing values in property data.
    """
    # Numeric: Median imputation with indicator
    for col in NUMERIC_FEATURES:
        if df[col].isna().any():
            df[f"{col}_missing"] = df[col].isna().astype(int)
            df[col] = df[col].fillna(df[col].median())

    # Categorical: Mode or "Unknown"
    for col in CATEGORICAL_FEATURES:
        df[col] = df[col].fillna("Unknown")

    # Parking: No parking is meaningful
    df["parking_type"] = df["parking_type"].fillna("無車位")

    return df
```

## Feature Selection

```python
def select_features(X, y, n_features: int = 30):
    """
    Select top features using mutual information.
    """
    from sklearn.feature_selection import mutual_info_regression

    mi_scores = mutual_info_regression(X, y, random_state=42)
    mi_df = pd.DataFrame({
        "feature": X.columns,
        "mi_score": mi_scores
    }).sort_values("mi_score", ascending=False)

    top_features = mi_df.head(n_features)["feature"].tolist()

    return top_features, mi_df
```

## Feature Pipeline

```python
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer

def create_feature_pipeline():
    """
    Complete feature transformation pipeline.
    """
    numeric_transformer = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical_transformer = Pipeline([
        ("imputer", SimpleImputer(strategy="constant", fill_value="Unknown")),
        ("encoder", TargetEncoder()),
    ])

    preprocessor = ColumnTransformer([
        ("numeric", numeric_transformer, NUMERIC_FEATURES),
        ("categorical", categorical_transformer, CATEGORICAL_FEATURES),
    ])

    return preprocessor
```

## Common Pitfalls

1. **Age at Wrong Time**
   - Must calculate age at prediction time, not transaction time
   - Store building completion year, calculate age dynamically

2. **Future Data Leakage**
   - Market averages must only use past data
   - Target encoding must fit on training only

3. **Ignoring Feature Interactions**
   - Floor ratio × total floors captures building type
   - Age × area captures era-specific patterns

4. **Over-engineering**
   - Don't add features without validation
   - Feature importance should justify inclusion

## Related Topics

- `time-series-validation.md` - Temporal feature safety
- `gradient-boosting.md` - Feature importance analysis
