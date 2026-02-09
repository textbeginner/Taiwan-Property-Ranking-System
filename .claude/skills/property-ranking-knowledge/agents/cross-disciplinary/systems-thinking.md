# Systems Thinking

Understanding property markets as interconnected systems.

## Why Systems Thinking

### Markets as Systems
Property markets are not isolated:
- Connected to labor markets, interest rates, policy
- Multiple stakeholders with different goals
- Time delays between cause and effect
- Unintended consequences of interventions

### Key Concepts
- **Stocks and flows**: Inventory, transactions
- **Feedback loops**: Reinforcing and balancing
- **Delays**: Policy effects take time
- **Non-linearity**: Thresholds and tipping points

## Causal Loop Diagrams

### Basic Market Dynamics
```
Price ─────(+)───→ Supply
  ↑                  │
  │                  │
  │                  ↓
  └────(-)─── Demand
```

```python
def visualize_causal_loop():
    """
    Property market causal loop diagram.

    (+) = same direction (price up → supply up)
    (-) = opposite direction (price up → demand down)

    Balancing loop (B): Price → Supply → Price (negative overall)
    Reinforcing loop (R): Price → Expectations → Price (positive overall)
    """
    loops = {
        "B1: Market Equilibrium": [
            ("Price", "Supply", "+"),
            ("Supply", "Price", "-")
        ],
        "B2: Demand Response": [
            ("Price", "Demand", "-"),
            ("Demand", "Price", "+")
        ],
        "R1: Speculation": [
            ("Price", "Price Expectations", "+"),
            ("Price Expectations", "Investment Demand", "+"),
            ("Investment Demand", "Price", "+")
        ],
        "R2: Development Spiral": [
            ("Price", "New Construction", "+"),
            ("New Construction", "Amenities", "+"),
            ("Amenities", "Price", "+")
        ]
    }
    return loops
```

### Stock-Flow Diagram
```python
class PropertyMarketStock:
    """
    Stock-flow model of property market.

    Stock: Housing inventory
    Inflow: New construction
    Outflow: Demolition, conversion
    """

    def __init__(self, initial_stock=100000):
        self.stock = initial_stock
        self.price = 50.0  # Price per ping
        self.history = []

    def step(self, dt=1):
        """Simulate one time step (month)."""
        # Inflows
        construction_rate = self._construction_decision()
        inflow = construction_rate * dt

        # Outflows
        demolition_rate = 0.001 * self.stock  # 0.1% per month
        outflow = demolition_rate * dt

        # Update stock
        self.stock += inflow - outflow

        # Price adjusts to stock level
        equilibrium_stock = 100000
        stock_ratio = self.stock / equilibrium_stock
        self.price *= 1 - 0.1 * (stock_ratio - 1)  # Price decreases if oversupply

        self.history.append({
            "stock": self.stock,
            "price": self.price,
            "construction": inflow,
            "demolition": outflow
        })

    def _construction_decision(self):
        """Developers decide construction based on profitability."""
        construction_cost = 35.0  # Per ping
        profit_margin = (self.price - construction_cost) / construction_cost

        if profit_margin > 0.3:
            return 500  # High construction
        elif profit_margin > 0.1:
            return 200  # Moderate
        else:
            return 50   # Low
```

## Feedback Loop Analysis

### Reinforcing Loops (R)
```python
def analyze_reinforcing_loops():
    """
    Reinforcing loops amplify change (exponential growth/decay).

    R1: Speculation Loop
    - Higher prices → Higher expectations → More buying → Higher prices

    R2: Gentrification Loop
    - Higher prices → Better amenities → Attract wealthy → Higher prices

    R3: Distress Loop
    - Lower prices → Foreclosures → Forced sales → Lower prices
    """
    return {
        "speculation": {
            "trigger": "Initial price increase",
            "mechanism": "Expectations extrapolation",
            "result": "Bubble formation",
            "limit": "Eventually hits affordability ceiling"
        },
        "gentrification": {
            "trigger": "Neighborhood improvement",
            "mechanism": "Amenity investment",
            "result": "Price appreciation",
            "limit": "Displacement reduces workforce"
        },
        "distress": {
            "trigger": "Economic shock",
            "mechanism": "Forced sales",
            "result": "Price collapse",
            "limit": "Investors enter at bottom"
        }
    }
```

### Balancing Loops (B)
```python
def analyze_balancing_loops():
    """
    Balancing loops resist change (seek equilibrium).

    B1: Supply Response
    - Higher prices → More construction → More supply → Lower prices

    B2: Demand Response
    - Higher prices → Less affordability → Less demand → Lower prices

    B3: Rental Arbitrage
    - High buy price → Rent more attractive → Less buyers → Lower prices
    """
    return {
        "supply_response": {
            "delay": "2-3 years (construction time)",
            "strength": "Moderate (land constraints)",
            "policy_lever": "Zoning, permits"
        },
        "demand_response": {
            "delay": "Months (behavioral)",
            "strength": "High in price-sensitive segments",
            "policy_lever": "Interest rates, taxes"
        },
        "rental_arbitrage": {
            "delay": "Months",
            "strength": "Depends on rental market",
            "policy_lever": "Rental regulations"
        }
    }
```

## Delays and Oscillation

### Construction Lag
```python
def simulate_with_delay(price_elasticity=0.5, construction_delay=24):
    """
    Simulate market with construction delay.

    Delay can cause oscillation (boom-bust cycles).
    """
    n_months = 120
    prices = [50.0]
    supply = [100000]
    construction_pipeline = [0] * construction_delay

    for t in range(1, n_months):
        # Current supply (including delayed construction)
        new_units = construction_pipeline.pop(0)
        current_supply = supply[-1] + new_units

        # Price based on supply
        equilibrium = 100000
        price = prices[-1] * (1 - 0.01 * (current_supply - equilibrium) / equilibrium)
        prices.append(max(10, price))

        # Construction decision (based on current price, delivered later)
        construction_cost = 35.0
        if prices[-1] > construction_cost * 1.3:
            new_construction = 500
        else:
            new_construction = 50

        construction_pipeline.append(new_construction)
        supply.append(current_supply)

    return prices, supply


def detect_oscillation(prices):
    """Detect boom-bust cycles."""
    from scipy.signal import find_peaks

    peaks, _ = find_peaks(prices, distance=12)
    troughs, _ = find_peaks(-np.array(prices), distance=12)

    if len(peaks) > 2 and len(troughs) > 2:
        cycle_length = np.mean(np.diff(peaks))
        amplitude = np.mean([prices[p] for p in peaks]) - np.mean([prices[t] for t in troughs])

        return {
            "oscillating": True,
            "cycle_months": cycle_length,
            "amplitude": amplitude
        }

    return {"oscillating": False}
```

## Leverage Points

### Donella Meadows' Leverage Points
```python
def property_market_leverage_points():
    """
    Leverage points for intervening in property markets.
    (Ordered from weak to powerful)
    """
    return [
        # 12. Constants/parameters (weak)
        {"level": 12, "example": "Property tax rate", "difficulty": "Easy"},

        # 11. Buffer sizes
        {"level": 11, "example": "Housing reserve fund", "difficulty": "Easy"},

        # 10. Stock-flow structure
        {"level": 10, "example": "Zoning (affects construction)", "difficulty": "Medium"},

        # 9. Delays
        {"level": 9, "example": "Permit approval time", "difficulty": "Medium"},

        # 8. Balancing feedback
        {"level": 8, "example": "Vacancy tax (discourages hoarding)", "difficulty": "Medium"},

        # 7. Reinforcing feedback
        {"level": 7, "example": "Capital gains tax (reduces speculation)", "difficulty": "Hard"},

        # 6. Information flows
        {"level": 6, "example": "Price transparency (實價登錄)", "difficulty": "Medium"},

        # 5. Rules of the system
        {"level": 5, "example": "Ownership laws, rent control", "difficulty": "Hard"},

        # 4. Self-organization
        {"level": 4, "example": "Community land trusts", "difficulty": "Hard"},

        # 3. Goals of the system
        {"level": 3, "example": "Housing as right vs commodity", "difficulty": "Very Hard"},

        # 2. Paradigm
        {"level": 2, "example": "View of property ownership", "difficulty": "Very Hard"},

        # 1. Transcending paradigms (most powerful)
        {"level": 1, "example": "Questioning all models", "difficulty": "Extreme"}
    ]
```

## Mental Models

### Stakeholder Perspectives
```python
def stakeholder_mental_models():
    """
    Different stakeholders have different mental models.
    """
    return {
        "homeowner": {
            "goal": "Wealth preservation and growth",
            "price_preference": "High and rising",
            "policy_view": "Protect property values"
        },
        "renter": {
            "goal": "Affordable housing",
            "price_preference": "Low and stable",
            "policy_view": "Rent control, more supply"
        },
        "developer": {
            "goal": "Profit from construction",
            "price_preference": "High enough for profit",
            "policy_view": "Less regulation, faster permits"
        },
        "investor": {
            "goal": "Return on investment",
            "price_preference": "Appreciation potential",
            "policy_view": "Stable regulatory environment"
        },
        "government": {
            "goal": "Social stability, revenue",
            "price_preference": "Stable, accessible",
            "policy_view": "Balance multiple interests"
        }
    }
```

### Ladder of Inference
```python
def ladder_of_inference_price():
    """
    How investors move from data to action.

    Be aware of biases at each level.
    """
    return {
        1: "Observable data: Price dropped 5%",
        2: "Selected data: Focus on recent transactions",
        3: "Meaning: This is a buyer's market",
        4: "Assumptions: Prices will drop further",
        5: "Conclusions: Wait to buy",
        6: "Beliefs: The market is predictable",
        7: "Actions: Delay purchase",

        "feedback": "Actions affect market, changing data"
    }
```

## System Archetypes

### Limits to Growth
```python
def limits_to_growth_pattern():
    """
    Growth slows as it approaches carrying capacity.

    Property example: Price growth limited by affordability.
    """
    def simulate(initial=50, growth_rate=0.1, capacity=100, n_periods=50):
        values = [initial]

        for _ in range(n_periods):
            current = values[-1]
            # Logistic growth
            growth = growth_rate * current * (1 - current / capacity)
            values.append(current + growth)

        return values

    return {
        "pattern": simulate(),
        "property_example": "Price appreciation slows as affordability falls",
        "intervention": "Increase capacity (income growth, lending)"
    }
```

### Shifting the Burden
```python
def shifting_burden_pattern():
    """
    Quick fix diverts attention from fundamental solution.

    Property example: Low rates vs building more housing.
    """
    return {
        "symptom": "Housing unaffordable",
        "quick_fix": "Lower interest rates",
        "side_effect": "Prices rise further",
        "fundamental_solution": "Increase housing supply",
        "delayed_effect": "Supply takes years to build",

        "lesson": "Quick fixes can make problem worse"
    }
```

## Common Pitfalls

1. **Linear Thinking**: Expecting proportional cause-effect
2. **Ignoring Delays**: Underestimating time lags
3. **Missing Feedback**: Not seeing circular causation
4. **Boundary Errors**: Drawing system boundaries wrong
5. **Static Analysis**: Ignoring dynamic behavior

## Related Topics

- `complexity-theory.md` - Emergent behavior
- `behavioral-economics.md` - Human elements
- `../ml-statistics/time-series-validation.md` - Temporal dynamics
