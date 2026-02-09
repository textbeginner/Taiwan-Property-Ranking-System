# Ranking Algorithms

Composite scoring and multi-scope ranking for property investment opportunities.

## Core Ranking Concept

**Goal**: Identify properties priced below market value across multiple estimation scopes.

```python
def calculate_price_diff_pct(asking_price: float, predicted_price: float) -> float:
    """
    Price difference percentage.

    Formula: (asking - predicted) / predicted * 100

    Interpretation:
    - Negative = Underpriced (opportunity)
    - Positive = Overpriced (need negotiation)

    Examples:
    - Asking 1000萬, Predicted 1100萬 → -9.1% (good deal!)
    - Asking 1200萬, Predicted 1000萬 → +20% (overpriced)
    """
    if predicted_price <= 0:
        return float('inf')
    return (asking_price - predicted_price) / predicted_price * 100
```

## Multi-Scope Weighting

Different scopes provide different perspectives:

```python
SCOPE_WEIGHTS = {
    "ML_ENSEMBLE": 0.25,     # ML model (global patterns)
    "COMMUNITY": 0.20,       # Same community (building-specific)
    "RADIUS_30M": 0.05,      # Very local
    "RADIUS_50M": 0.05,      # Very local
    "RADIUS_100M": 0.10,     # Local
    "RADIUS_200M": 0.05,     # Neighborhood
    "RADIUS_300M": 0.05,     # Neighborhood
    "RADIUS_500M": 0.05,     # Area
    "ROAD_SECTION": 0.15,    # Street-level
}
```

**Rationale**:
- ML captures global market patterns
- Community captures building-specific effects
- Radius scopes capture hyperlocal pricing
- Road section captures street-level effects

## Composite Score Calculation

```python
@dataclass
class CompositeRanking:
    listing_id: str

    # Per-scope results
    predictions: dict[str, float]      # scope -> predicted price
    diff_pcts: dict[str, float]        # scope -> diff %

    # Composite metrics
    composite_score: float = 0.0
    consistency_score: float = 0.0
    is_inconsistent: bool = False

def compute_composite_score(predictions: dict, asking_price: float) -> float:
    """
    Weighted average of price differences across scopes.

    Only uses scopes with valid predictions.
    Normalizes weights to sum to 1.0.
    """
    total_weight = 0.0
    weighted_sum = 0.0

    for scope, weight in SCOPE_WEIGHTS.items():
        if scope in predictions and predictions[scope] is not None:
            diff_pct = calculate_price_diff_pct(asking_price, predictions[scope])
            weighted_sum += diff_pct * weight
            total_weight += weight

    if total_weight > 0:
        return weighted_sum / total_weight
    return float('inf')  # No valid predictions
```

## Consistency Detection

**Purpose**: Flag properties where scopes disagree significantly.

```python
def compute_consistency_score(predictions: dict, asking_price: float) -> tuple:
    """
    Measure agreement across prediction scopes.

    High std = scopes disagree = investigate manually

    Returns: (std_deviation, is_inconsistent)
    """
    diff_pcts = []

    for scope in SCOPE_WEIGHTS.keys():
        if scope in predictions and predictions[scope] is not None:
            diff_pct = calculate_price_diff_pct(asking_price, predictions[scope])
            diff_pcts.append(diff_pct)

    if len(diff_pcts) < 2:
        return 0.0, False

    std = np.std(diff_pcts)
    is_inconsistent = std > 15.0  # Threshold: 15% std

    return std, is_inconsistent
```

### Inconsistency Causes

| Pattern | Likely Cause | Action |
|---------|--------------|--------|
| ML high, Local low | Atypical for area | Trust local |
| Community high, Others low | Community premium | Investigate building |
| Wide range across radii | Neighborhood boundary | Check zoning |
| Road high, Radius low | Road-specific effect | Check road conditions |

```python
def diagnose_inconsistency(predictions: dict) -> str:
    """
    Provide possible explanation for inconsistent predictions.
    """
    ml = predictions.get("ML_ENSEMBLE")
    community = predictions.get("COMMUNITY")
    local_avg = np.mean([predictions.get(f"RADIUS_{r}M")
                         for r in [30, 50, 100]
                         if predictions.get(f"RADIUS_{r}M")])

    if ml and local_avg and ml > local_avg * 1.15:
        return "Property may be atypical for immediate area. ML sees global patterns local comparables don't capture."

    if community and local_avg and community < local_avg * 0.85:
        return "Community may have negative factors (management issues, age, reputation) not reflected in nearby transactions."

    return "Multiple factors may be at play. Manual inspection recommended."
```

## Ranking with Multiple Criteria

```python
class PropertyRanker:
    def __init__(self, scope_weights: dict = SCOPE_WEIGHTS):
        self.scope_weights = scope_weights

    def rank_properties(self, listings: list[dict]) -> pd.DataFrame:
        """
        Rank properties by composite score (lower = better deal).
        """
        results = []

        for listing in listings:
            predictions = listing["predictions"]
            asking = listing["asking_price"]

            composite = compute_composite_score(predictions, asking)
            std, inconsistent = compute_consistency_score(predictions, asking)

            results.append({
                "listing_id": listing["id"],
                "address": listing["address"],
                "asking_price": asking,
                "composite_score": composite,
                "consistency_std": std,
                "is_inconsistent": inconsistent,
                **{f"pred_{k}": v for k, v in predictions.items()},
                **{f"diff_{k}": calculate_price_diff_pct(asking, v)
                   for k, v in predictions.items() if v},
            })

        df = pd.DataFrame(results)

        # Sort by composite score (negative = good deal)
        df = df.sort_values("composite_score")
        df["rank"] = range(1, len(df) + 1)

        return df

    def filter_top_opportunities(self, df: pd.DataFrame,
                                  max_diff_pct: float = -5.0,
                                  require_consistency: bool = True) -> pd.DataFrame:
        """
        Filter to top investment opportunities.

        Args:
            max_diff_pct: Maximum composite score (e.g., -5 = at least 5% below market)
            require_consistency: Only include consistent predictions
        """
        filtered = df[df["composite_score"] <= max_diff_pct]

        if require_consistency:
            filtered = filtered[~filtered["is_inconsistent"]]

        return filtered
```

## Scope-Specific Rankings

```python
def rank_by_scope(listings: list[dict], scope: str) -> pd.DataFrame:
    """
    Rank by single scope for comparison.
    """
    results = []

    for listing in listings:
        pred = listing["predictions"].get(scope)
        if pred is None:
            continue

        asking = listing["asking_price"]
        diff_pct = calculate_price_diff_pct(asking, pred)

        results.append({
            "listing_id": listing["id"],
            "asking_price": asking,
            "predicted_price": pred,
            "diff_pct": diff_pct,
        })

    df = pd.DataFrame(results)
    df = df.sort_values("diff_pct")
    df[f"rank_{scope}"] = range(1, len(df) + 1)

    return df
```

## Rank Stability Analysis

```python
def analyze_rank_stability(listing: dict) -> dict:
    """
    How stable is this property's rank across scopes?

    Stable rank = good opportunity regardless of method
    Unstable rank = opportunity depends on estimation method
    """
    predictions = listing["predictions"]
    asking = listing["asking_price"]

    diff_pcts = {k: calculate_price_diff_pct(asking, v)
                 for k, v in predictions.items() if v is not None}

    if len(diff_pcts) < 3:
        return {"stability": "insufficient_data"}

    # Would this be a "good deal" under each scope?
    good_deal_threshold = -5.0
    good_count = sum(1 for v in diff_pcts.values() if v <= good_deal_threshold)
    good_ratio = good_count / len(diff_pcts)

    if good_ratio >= 0.8:
        stability = "high"
        interpretation = "Good deal under most estimation methods"
    elif good_ratio >= 0.5:
        stability = "medium"
        interpretation = "Mixed signals across methods"
    else:
        stability = "low"
        interpretation = "Only appears good under specific methods"

    return {
        "stability": stability,
        "good_ratio": good_ratio,
        "interpretation": interpretation,
        "diff_pcts": diff_pcts,
    }
```

## Report Generation

```python
def generate_ranking_report(ranker: PropertyRanker, listings: list[dict],
                            top_n: int = 10) -> str:
    """
    Generate markdown ranking report.
    """
    df = ranker.rank_properties(listings)
    top = df.head(top_n)

    report = f"""# Property Ranking Report

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Total Listings: {len(df)}
Listings with Predictions: {df['composite_score'].notna().sum()}

## Scope Statistics

| Scope | Available | Avg Diff % |
|-------|-----------|------------|
"""

    for scope in SCOPE_WEIGHTS.keys():
        col = f"pred_{scope}"
        if col in df.columns:
            available = df[col].notna().sum()
            diff_col = f"diff_{scope}"
            avg_diff = df[diff_col].mean() if diff_col in df.columns else None
            report += f"| {scope} | {available} | {avg_diff:.1f}% |\n"

    report += f"""
## Top {top_n} Opportunities

| Rank | Address | Asking | Composite | Consistent |
|------|---------|--------|-----------|------------|
"""

    for _, row in top.iterrows():
        consistent = "Yes" if not row.get("is_inconsistent", True) else "No"
        report += f"| {row['rank']} | {row['address'][:30]} | {row['asking_price']:.0f}萬 | {row['composite_score']:.1f}% | {consistent} |\n"

    return report
```

## Common Pitfalls

1. **Ignoring Data Quality**
   - Some scopes may have low n_eff
   - Weight by quality grade when available

2. **Single-Scope Reliance**
   - Never rely on one scope alone
   - Multi-scope agreement increases confidence

3. **Ignoring Inconsistency**
   - Inconsistent predictions need investigation
   - Could indicate data issues or atypical property

4. **Static Weights**
   - Weights may need adjustment by area/property type
   - Consider adaptive weighting based on data availability

## Related Topics

- `kernel-regression.md` - Per-scope estimation
- `confidence-intervals.md` - Quality grading
- `data-mining.md` - Anomaly detection for listings
