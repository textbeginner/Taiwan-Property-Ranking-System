# Behavioral Economics

Understanding human psychology in property markets.

## Why Behavioral Economics

### Beyond Rational Agents
Standard economics assumes:
- Perfect information
- Rational optimization
- Consistent preferences

Reality shows:
- Bounded rationality
- Emotional decisions
- Cognitive biases

## Key Biases in Property Markets

### Anchoring
```python
def anchoring_effect(asking_price, true_value):
    """
    Buyers anchor on asking price regardless of true value.

    Studies show:
    - High asking price → Higher final price
    - Even arbitrary anchors affect valuations
    """
    # Typical anchoring coefficient (from research)
    anchor_weight = 0.4

    # Perceived value influenced by anchor
    perceived_value = (
        anchor_weight * asking_price +
        (1 - anchor_weight) * true_value
    )

    return {
        "true_value": true_value,
        "asking_price": asking_price,
        "perceived_value": perceived_value,
        "anchor_premium": perceived_value - true_value
    }


def optimal_listing_strategy(true_value, market_conditions="normal"):
    """
    Optimal asking price accounting for anchoring.
    """
    strategies = {
        "hot_market": {
            "premium": 0.10,  # 10% above value
            "rationale": "Multiple bidders will anchor high"
        },
        "normal": {
            "premium": 0.05,  # 5% above
            "rationale": "Room for negotiation, still anchors"
        },
        "cold_market": {
            "premium": 0.02,  # 2% above or at value
            "rationale": "Need to attract interest"
        }
    }

    strategy = strategies[market_conditions]
    asking_price = true_value * (1 + strategy["premium"])

    return asking_price, strategy["rationale"]
```

### Loss Aversion
```python
def loss_aversion_pricing(purchase_price, current_value):
    """
    Sellers reluctant to sell below purchase price.

    Loss aversion coefficient ~2.5x means:
    $1 loss feels like $2.50 gain
    """
    loss_aversion_lambda = 2.5

    if current_value < purchase_price:
        # Loss domain: seller demands premium
        loss = purchase_price - current_value
        psychological_loss = loss * loss_aversion_lambda
        minimum_asking = purchase_price  # Won't sell at loss

        return {
            "willing_to_sell": False,
            "minimum_price": purchase_price,
            "psychological_barrier": psychological_loss,
            "recommendation": "May need to wait or accept loss"
        }
    else:
        # Gain domain: normal behavior
        return {
            "willing_to_sell": True,
            "minimum_price": current_value * 0.95,  # Small discount OK
            "gain": current_value - purchase_price
        }


def sticky_downward_prices(transactions_df):
    """
    Detect loss aversion causing sticky prices.

    When market declines, fewer transactions at loss.
    """
    # Add gain/loss indicator
    transactions_df["gain"] = (
        transactions_df["sale_price"] > transactions_df["purchase_price"]
    )

    # During declining markets, gain ratio should be lower
    # But if it stays high, indicates loss aversion
    market_return = transactions_df["price_change_pct"].mean()
    gain_ratio = transactions_df["gain"].mean()

    if market_return < 0 and gain_ratio > 0.7:
        return {
            "loss_aversion_detected": True,
            "market_return": market_return,
            "gain_ratio": gain_ratio,
            "interpretation": "Sellers refusing to realize losses"
        }

    return {"loss_aversion_detected": False}
```

### Mental Accounting
```python
def mental_accounting_effects():
    """
    People treat money differently based on source/purpose.
    """
    return {
        "house_money_effect": {
            "description": "Gains feel like 'free money', take more risk",
            "property_example": "After appreciation, willing to overpay for upgrade",
            "implication": "Rising markets see irrational upgrading"
        },
        "sunk_cost": {
            "description": "Factoring in irrecoverable costs",
            "property_example": "Renovation cost added to minimum sale price",
            "implication": "Sellers may overprice renovated homes"
        },
        "windfall": {
            "description": "Treat unexpected gains differently",
            "property_example": "Inheritance used for risky investment property",
            "implication": "Inherited wealth may distort prices"
        }
    }
```

## Heuristics

### Availability Heuristic
```python
def availability_bias_estimation(recent_prices, all_prices):
    """
    People overweight recent, memorable transactions.
    """
    # True average
    true_average = np.mean(all_prices)

    # Availability-biased estimate (overweight recent)
    recency_weights = np.exp(-np.arange(len(recent_prices)) / 10)
    recency_weights /= recency_weights.sum()
    biased_estimate = np.sum(recent_prices * recency_weights)

    return {
        "true_average": true_average,
        "biased_estimate": biased_estimate,
        "bias": biased_estimate - true_average,
        "correction": "Use full historical data, not just recent"
    }
```

### Representativeness Heuristic
```python
def representativeness_errors():
    """
    Judging probability by similarity to stereotypes.
    """
    return {
        "base_rate_neglect": {
            "example": "This area looks like an up-and-coming neighborhood",
            "error": "Ignoring that 80% of 'up-and-coming' areas don't appreciate",
            "correction": "Check historical base rates of gentrification"
        },
        "regression_to_mean_ignored": {
            "example": "This street had 20% returns last year, will continue",
            "error": "Extreme performance tends to normalize",
            "correction": "Expect reversion, especially after extremes"
        },
        "sample_size_neglect": {
            "example": "3 recent sales were high, area is hot",
            "error": "Small sample, could be outliers",
            "correction": "Require statistically significant sample"
        }
    }
```

## Prospect Theory

### Value Function
```python
import numpy as np
import matplotlib.pyplot as plt

def prospect_theory_value(x, alpha=0.88, beta=0.88, lambda_=2.25):
    """
    Kahneman-Tversky value function.

    v(x) = x^α        for x ≥ 0 (gains)
    v(x) = -λ(-x)^β   for x < 0 (losses)

    Key features:
    - Reference dependence
    - Diminishing sensitivity
    - Loss aversion (λ > 1)
    """
    if x >= 0:
        return x ** alpha
    else:
        return -lambda_ * ((-x) ** beta)


def plot_value_function():
    x = np.linspace(-100, 100, 1000)
    v = [prospect_theory_value(xi) for xi in x]

    plt.figure(figsize=(8, 6))
    plt.plot(x, v, 'b-', linewidth=2)
    plt.axhline(y=0, color='k', linestyle='-', linewidth=0.5)
    plt.axvline(x=0, color='k', linestyle='-', linewidth=0.5)
    plt.xlabel('Outcome (gain or loss from reference)')
    plt.ylabel('Psychological Value')
    plt.title('Prospect Theory Value Function')
    plt.grid(True, alpha=0.3)
    return plt
```

### Reference Point Effects
```python
def reference_point_analysis(listing):
    """
    Different reference points lead to different valuations.
    """
    references = {
        "purchase_price": {
            "value": listing["purchase_price"],
            "typical_user": "Current owner",
            "bias": "Loss aversion if current value below"
        },
        "neighbor_sale": {
            "value": listing["neighbor_price"],
            "typical_user": "Both parties",
            "bias": "Anchoring on possibly irrelevant comp"
        },
        "peak_price": {
            "value": listing["area_peak_price"],
            "typical_user": "Long-term owner",
            "bias": "Disappointed if below peak"
        },
        "rental_yield": {
            "value": listing["annual_rent"] * 20,  # 5% cap rate
            "typical_user": "Investor",
            "bias": "Ignores appreciation potential"
        }
    }

    return references
```

## Social Influences

### Herding Behavior
```python
def detect_herding(transaction_volume, price_changes):
    """
    Herding: Following the crowd regardless of fundamentals.

    Signs:
    - High volume during price extremes
    - Clustered buying/selling
    - Correlation with media coverage
    """
    # Correlation between volume and price momentum
    momentum = pd.Series(price_changes).rolling(30).mean()
    correlation = np.corrcoef(transaction_volume[30:], momentum[30:])[0, 1]

    if correlation > 0.5:
        herding = "Strong herding detected"
        recommendation = "Be contrarian when herding is extreme"
    elif correlation > 0.2:
        herding = "Moderate herding"
        recommendation = "Monitor sentiment indicators"
    else:
        herding = "No significant herding"
        recommendation = "Market appears fundamentally driven"

    return {
        "herding_level": herding,
        "volume_momentum_corr": correlation,
        "recommendation": recommendation
    }
```

### Information Cascades
```python
def information_cascade_example():
    """
    How cascades form and break.
    """
    return {
        "formation": {
            1: "First buyer buys based on private info",
            2: "Second buyer sees purchase, infers positive signal",
            3: "Third buyer follows regardless of own info",
            4: "Cascade: Everyone follows visible actions"
        },
        "property_examples": {
            "positive": "Neighborhood gets 'hot' label, everyone wants in",
            "negative": "Building gets 'bad investment' reputation"
        },
        "cascade_break": {
            "mechanism": "Strong contrary public information",
            "example": "Highly visible sale at 30% below expectation",
            "result": "Cascade reverses, everyone reconsiders"
        },
        "investment_implication": (
            "Early movers in cascade profit; "
            "late followers often lose"
        )
    }
```

## Practical Applications

### Debiasing Strategies
```python
def debiasing_checklist():
    """
    Checklist to reduce behavioral biases in property decisions.
    """
    return {
        "pre_commitment": [
            "Set maximum price before viewing",
            "Define walkaway criteria in advance",
            "Use automated valuation as anchor"
        ],
        "consider_opposite": [
            "List 3 reasons this is a bad deal",
            "Find 3 similar properties that failed",
            "Ask: What would make me regret this?"
        ],
        "slow_down": [
            "Wait 48 hours before making offer",
            "Sleep on any decision over X amount",
            "Get independent second opinion"
        ],
        "use_base_rates": [
            "Check historical appreciation rates",
            "Look at median time on market",
            "Review what % of similar deals worked out"
        ]
    }
```

### Negotiation Tactics
```python
def behavioral_negotiation_tactics():
    """
    Use behavioral insights in negotiation.
    """
    return {
        "for_buyers": {
            "anchor_low": "Make first offer to set anchor",
            "reference_shifting": "Emphasize comparable sales (lower ones)",
            "loss_framing": "Frame as 'seller loses if no deal'"
        },
        "for_sellers": {
            "anchor_high": "List high but not unreasonably",
            "create_scarcity": "Mention other interested buyers",
            "endowment_effect": "Help buyer imagine owning it"
        },
        "ethical_note": (
            "Use insights for fair deals, not exploitation. "
            "Long-term reputation matters."
        )
    }
```

## Common Pitfalls

1. **Overconfidence**: Believing we're immune to biases
2. **Fundamental Attribution**: Blaming others' biases, not our own
3. **Hindsight Bias**: "I knew it all along"
4. **Confirmation Bias**: Seeking confirming information
5. **Status Quo Bias**: Preferring inaction

## Related Topics

- `game-theory.md` - Strategic interaction
- `systems-thinking.md` - Feedback in behavior
- `../ml-statistics/bayesian-statistics.md` - Updating beliefs
