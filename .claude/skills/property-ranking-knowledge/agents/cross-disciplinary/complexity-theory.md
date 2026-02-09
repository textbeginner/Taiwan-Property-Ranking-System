# Complexity Theory

Applying complexity science to property market dynamics.

## Why Complexity Theory

### Markets as Complex Systems
Property markets exhibit:
- **Emergence**: Aggregate patterns from individual decisions
- **Non-linearity**: Small causes, large effects
- **Feedback loops**: Prices affect demand which affects prices
- **Phase transitions**: Sudden market regime changes
- **Power laws**: Extreme events more common than expected

## Emergence and Self-Organization

### Price Patterns from Local Rules
```python
class AgentBasedMarket:
    """
    Simple agent-based model showing emergent price patterns.
    """

    def __init__(self, n_buyers=100, n_sellers=50, n_properties=200):
        self.buyers = self._init_buyers(n_buyers)
        self.sellers = self._init_sellers(n_sellers)
        self.properties = self._init_properties(n_properties)

    def _init_buyers(self, n):
        return [
            {
                "budget": np.random.lognormal(mean=7, sigma=0.5),
                "location_pref": np.random.randn(2),
                "active": True
            }
            for _ in range(n)
        ]

    def step(self):
        """One simulation step."""
        # Buyers observe prices and form expectations
        for buyer in self.buyers:
            if buyer["active"]:
                self._buyer_decision(buyer)

        # Sellers adjust prices based on interest
        for seller in self.sellers:
            self._seller_adjustment(seller)

    def _buyer_decision(self, buyer):
        """Buyer decides whether to buy based on local info."""
        # Find affordable properties
        affordable = [
            p for p in self.properties
            if p["asking_price"] <= buyer["budget"] and not p["sold"]
        ]

        if affordable:
            # Simple heuristic: buy if price below recent average
            recent_prices = self._get_recent_prices()
            for prop in affordable:
                if prop["asking_price"] < 0.95 * np.mean(recent_prices):
                    self._complete_transaction(buyer, prop)
                    break

    def _seller_adjustment(self, seller):
        """Seller adjusts price based on market signals."""
        for prop in seller["properties"]:
            if not prop["sold"]:
                days_listed = prop["days_on_market"]

                if days_listed > 60:
                    # Reduce price if not selling
                    prop["asking_price"] *= 0.98
                elif days_listed < 7 and prop["n_views"] > 5:
                    # Increase price if lots of interest
                    prop["asking_price"] *= 1.02
```

### Schelling Segregation Model for Neighborhoods
```python
class SchellingProperty:
    """
    Schelling-like model for neighborhood price segregation.

    Similar properties cluster together, creating price zones.
    """

    def __init__(self, grid_size=50):
        self.grid_size = grid_size
        self.grid = np.random.choice(
            ["luxury", "mid", "budget", "empty"],
            size=(grid_size, grid_size),
            p=[0.2, 0.3, 0.3, 0.2]
        )

    def similarity(self, x, y):
        """Fraction of similar neighbors."""
        property_type = self.grid[x, y]
        if property_type == "empty":
            return 1.0

        neighbors = self._get_neighbors(x, y)
        similar = sum(1 for n in neighbors if n == property_type)

        return similar / max(len(neighbors), 1)

    def step(self, threshold=0.4):
        """Move unhappy properties to empty spots."""
        # Find unhappy properties
        unhappy = []
        empty = []

        for x in range(self.grid_size):
            for y in range(self.grid_size):
                if self.grid[x, y] == "empty":
                    empty.append((x, y))
                elif self.similarity(x, y) < threshold:
                    unhappy.append((x, y))

        # Random swaps
        np.random.shuffle(unhappy)
        np.random.shuffle(empty)

        for (ux, uy), (ex, ey) in zip(unhappy, empty):
            self.grid[ux, uy], self.grid[ex, ey] = \
                self.grid[ex, ey], self.grid[ux, uy]

        return len(unhappy)
```

## Phase Transitions

### Market Regime Detection
```python
from scipy.ndimage import uniform_filter1d

def detect_market_regimes(price_series, window=30):
    """
    Detect phase transitions in market behavior.

    - Bull market: sustained upward trend
    - Bear market: sustained downward trend
    - Volatile: high variance, no trend
    - Stable: low variance, no trend
    """
    returns = np.diff(np.log(price_series))

    # Smoothed statistics
    mean_return = uniform_filter1d(returns, size=window)
    volatility = uniform_filter1d(np.abs(returns), size=window)

    regimes = []
    for m, v in zip(mean_return, volatility):
        if m > 0.01 and v < 0.02:
            regimes.append("bull")
        elif m < -0.01 and v < 0.02:
            regimes.append("bear")
        elif v > 0.03:
            regimes.append("volatile")
        else:
            regimes.append("stable")

    return regimes


def regime_transition_probability(regimes):
    """
    Compute transition probabilities between regimes.
    """
    from collections import Counter

    transitions = Counter()
    regime_counts = Counter()

    for i in range(len(regimes) - 1):
        current = regimes[i]
        next_regime = regimes[i + 1]
        transitions[(current, next_regime)] += 1
        regime_counts[current] += 1

    # Transition matrix
    regime_names = list(set(regimes))
    n = len(regime_names)
    trans_matrix = np.zeros((n, n))

    for i, from_regime in enumerate(regime_names):
        for j, to_regime in enumerate(regime_names):
            if regime_counts[from_regime] > 0:
                trans_matrix[i, j] = (
                    transitions[(from_regime, to_regime)] /
                    regime_counts[from_regime]
                )

    return pd.DataFrame(
        trans_matrix,
        index=regime_names,
        columns=regime_names
    )
```

### Critical Points
```python
def detect_critical_point(price_series, transaction_volume):
    """
    Detect approaching critical points (market crashes/bubbles).

    Near critical points:
    - Variance increases (critical slowing)
    - Autocorrelation increases
    - Recovery time increases
    """
    window = 60

    # Rolling variance
    variance = pd.Series(price_series).rolling(window).var()

    # Rolling autocorrelation at lag 1
    autocorr = pd.Series(price_series).rolling(window).apply(
        lambda x: x.autocorr(lag=1), raw=False
    )

    # Indicators of approaching critical point
    warning_signals = {
        "variance_increasing": variance.diff().iloc[-10:].mean() > 0,
        "high_autocorr": autocorr.iloc[-1] > 0.8,
        "low_volume": transaction_volume.iloc[-30:].mean() < transaction_volume.mean() * 0.5
    }

    risk_score = sum(warning_signals.values()) / len(warning_signals)

    return warning_signals, risk_score
```

## Power Laws and Fat Tails

### Price Change Distribution
```python
import powerlaw

def analyze_price_tails(price_changes):
    """
    Analyze tail behavior of price changes.

    Property markets often show fat tails (extreme events
    more common than Gaussian).
    """
    # Fit power law
    fit = powerlaw.Fit(np.abs(price_changes[price_changes != 0]))

    # Compare to alternatives
    R_lognormal, p_lognormal = fit.distribution_compare('power_law', 'lognormal')
    R_exponential, p_exponential = fit.distribution_compare('power_law', 'exponential')

    return {
        "alpha": fit.power_law.alpha,  # Power law exponent
        "xmin": fit.power_law.xmin,    # Minimum for power law
        "vs_lognormal": {"R": R_lognormal, "p": p_lognormal},
        "vs_exponential": {"R": R_exponential, "p": p_exponential}
    }


def value_at_risk_fat_tails(returns, confidence=0.95):
    """
    Compute VaR accounting for fat tails.
    """
    from scipy.stats import t, norm

    # Gaussian VaR (underestimates risk)
    gaussian_var = norm.ppf(1 - confidence) * returns.std()

    # Student-t VaR (accounts for fat tails)
    # Fit t-distribution
    params = t.fit(returns)
    t_var = t.ppf(1 - confidence, *params)

    # Historical VaR
    historical_var = np.percentile(returns, (1 - confidence) * 100)

    return {
        "gaussian": gaussian_var,
        "student_t": t_var,
        "historical": historical_var,
        "fat_tail_adjustment": t_var / gaussian_var
    }
```

## Feedback Loops

### Price-Demand Feedback
```python
def simulate_price_feedback(initial_price, demand_elasticity=-0.5,
                            supply_elasticity=0.3, n_periods=100):
    """
    Simulate price dynamics with feedback.

    Price up → Demand down → Supply up → Price down → ...
    """
    prices = [initial_price]
    demands = [100]  # Base demand
    supplies = [100]  # Base supply

    for t in range(1, n_periods):
        # Price change from supply-demand imbalance
        imbalance = (demands[-1] - supplies[-1]) / 100
        price_change = 0.1 * imbalance

        new_price = prices[-1] * (1 + price_change)
        prices.append(new_price)

        # Demand responds to price
        price_change_from_initial = (new_price - initial_price) / initial_price
        new_demand = 100 * (1 + demand_elasticity * price_change_from_initial)
        demands.append(max(0, new_demand))

        # Supply responds to price (with lag)
        if t > 2:
            lagged_price_change = (prices[-3] - initial_price) / initial_price
            new_supply = 100 * (1 + supply_elasticity * lagged_price_change)
            supplies.append(max(0, new_supply))
        else:
            supplies.append(100)

    return prices, demands, supplies


def detect_feedback_strength(price_series, demand_proxy):
    """
    Estimate feedback loop strength using Granger causality.
    """
    from statsmodels.tsa.stattools import grangercausalitytests

    data = pd.DataFrame({
        "price": price_series,
        "demand": demand_proxy
    }).dropna()

    # Price → Demand
    result_p2d = grangercausalitytests(
        data[["demand", "price"]], maxlag=4, verbose=False
    )

    # Demand → Price
    result_d2p = grangercausalitytests(
        data[["price", "demand"]], maxlag=4, verbose=False
    )

    return {
        "price_causes_demand": min(
            result_p2d[lag][0]["ssr_ftest"][1]
            for lag in result_p2d
        ),
        "demand_causes_price": min(
            result_d2p[lag][0]["ssr_ftest"][1]
            for lag in result_d2p
        )
    }
```

## Scaling Laws

### City Size and Price
```python
def analyze_urban_scaling(cities_data):
    """
    Analyze if property prices follow urban scaling laws.

    Many urban quantities scale with population:
    Y ~ N^β

    β > 1: superlinear (prices, income)
    β < 1: sublinear (infrastructure)
    β = 1: linear
    """
    log_pop = np.log(cities_data["population"])
    log_price = np.log(cities_data["avg_price_per_ping"])

    # Linear regression in log-log space
    from sklearn.linear_model import LinearRegression

    model = LinearRegression()
    model.fit(log_pop.values.reshape(-1, 1), log_price.values)

    beta = model.coef_[0]

    return {
        "scaling_exponent": beta,
        "superlinear": beta > 1.05,
        "interpretation": (
            "Prices grow faster than population"
            if beta > 1 else "Prices grow slower than population"
        )
    }
```

## Common Pitfalls

1. **Overfitting Patterns**: Seeing complexity that isn't there
2. **Model Validation**: Complex models hard to validate
3. **Parameter Sensitivity**: Emergent behavior depends on parameters
4. **Prediction Limits**: Complex systems inherently unpredictable
5. **Causation**: Correlation in complex systems ≠ causation

## Related Topics

- `network-science.md` - Network structure of markets
- `systems-thinking.md` - System dynamics
- `behavioral-economics.md` - Human behavior in complex systems
