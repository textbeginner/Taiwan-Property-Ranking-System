# Game Theory

Strategic interaction in property transactions.

## Why Game Theory

### Multi-Party Interactions
Property transactions involve strategic players:
- Buyer vs seller negotiations
- Competing buyers (auctions)
- Developer vs existing residents
- Landlord vs tenant

### Key Concepts
- **Nash Equilibrium**: No player can improve by changing strategy alone
- **Information asymmetry**: Who knows what
- **Signaling**: Actions that reveal private information
- **Mechanism design**: Designing rules to achieve outcomes

## Negotiation Games

### Bargaining Model
```python
def rubinstein_bargaining(buyer_value, seller_cost, discount_buyer=0.9,
                          discount_seller=0.9, max_rounds=10):
    """
    Rubinstein alternating offers bargaining model.

    Players alternate making offers with time discount.
    More patient player gets better deal.
    """
    surplus = buyer_value - seller_cost

    if surplus <= 0:
        return {"deal": False, "reason": "No gains from trade"}

    # Theoretical equilibrium shares
    d1, d2 = discount_buyer, discount_seller
    buyer_share = (1 - d2) / (1 - d1 * d2)
    seller_share = d2 * (1 - d1) / (1 - d1 * d2)

    equilibrium_price = seller_cost + seller_share * surplus

    return {
        "deal": True,
        "equilibrium_price": equilibrium_price,
        "buyer_surplus": buyer_value - equilibrium_price,
        "seller_surplus": equilibrium_price - seller_cost,
        "patient_wins": "seller" if d2 > d1 else "buyer"
    }


def simulate_bargaining(buyer_value, seller_cost, strategies):
    """
    Simulate bargaining with different strategies.
    """
    offers = []
    current_price = None

    for round_num, (player, strategy) in enumerate(strategies):
        if player == "buyer":
            # Buyer makes offer
            if strategy == "aggressive":
                offer = seller_cost + 0.3 * (buyer_value - seller_cost)
            elif strategy == "fair":
                offer = (buyer_value + seller_cost) / 2
            else:  # conceding
                offer = buyer_value - 0.2 * (buyer_value - seller_cost)

            offers.append(("buyer", offer))
            current_price = offer

        else:  # seller
            # Seller responds
            if strategy == "aggressive":
                counter = buyer_value - 0.2 * (buyer_value - seller_cost)
            elif strategy == "fair":
                counter = (buyer_value + seller_cost) / 2
            else:  # conceding
                counter = seller_cost + 0.3 * (buyer_value - seller_cost)

            offers.append(("seller", counter))
            current_price = counter

    return offers
```

### BATNA Analysis
```python
def batna_power_analysis(buyer_alternatives, seller_alternatives,
                          property_value):
    """
    Best Alternative to Negotiated Agreement.

    Stronger BATNA = more negotiating power.
    """
    # Buyer's BATNA: Best alternative property
    buyer_batna = max(buyer_alternatives) if buyer_alternatives else 0

    # Seller's BATNA: Next best offer or rental income
    seller_batna = max(seller_alternatives) if seller_alternatives else 0

    # Zone of Possible Agreement
    zopa = {
        "exists": buyer_batna > seller_batna,
        "buyer_max": property_value,  # Max they'd pay
        "seller_min": seller_batna,    # Min they'd accept
        "range": property_value - seller_batna if buyer_batna > seller_batna else 0
    }

    power = {
        "buyer_power": (property_value - buyer_batna) / property_value,
        "seller_power": seller_batna / property_value,
        "who_has_power": "buyer" if buyer_batna > seller_batna * 1.1 else "seller"
    }

    return zopa, power
```

## Auction Theory

### Common Auction Formats
```python
def auction_strategies():
    """
    Optimal strategies for different auction types.
    """
    return {
        "english": {
            "description": "Ascending price, highest wins",
            "strategy": "Bid up to your value minus epsilon",
            "taiwan_usage": "Not common for properties",
            "winner_curse": "Low (you see other bids)"
        },
        "sealed_first_price": {
            "description": "One sealed bid, highest wins, pays bid",
            "strategy": "Shade bid below value (bid less than willing to pay)",
            "optimal_shade": "Depends on number of bidders, risk aversion",
            "winner_curse": "Moderate"
        },
        "sealed_second_price": {
            "description": "Highest wins, pays second-highest bid",
            "strategy": "Bid exactly your value (dominant strategy)",
            "taiwan_usage": "Rarely used",
            "winner_curse": "Low"
        },
        "foreclosure": {
            "description": "Legal auction with minimum price",
            "taiwan_note": "法拍 often below market",
            "strategy": "Research property thoroughly, bid value minus risk"
        }
    }


def optimal_sealed_bid(my_value, n_bidders, risk_aversion=0.5):
    """
    Optimal bid shading for first-price sealed auction.

    With n bidders from uniform [0, V]:
    Optimal bid = value × (n-1)/n for risk-neutral
    """
    risk_neutral_bid = my_value * (n_bidders - 1) / n_bidders

    # Risk-averse bid higher (less shade)
    # Risk-loving bid lower (more shade)
    shade_adjustment = 1 - risk_aversion * 0.2

    optimal_bid = my_value * (1 - (1 / n_bidders) * shade_adjustment)

    return {
        "my_value": my_value,
        "risk_neutral_bid": risk_neutral_bid,
        "adjusted_bid": optimal_bid,
        "expected_surplus": my_value - optimal_bid
    }
```

### Winner's Curse
```python
def winners_curse_analysis(estimated_value, n_bidders, estimation_noise=0.1):
    """
    Winner's curse: Winner likely overestimated value.

    When value is uncertain and bidders have noisy estimates,
    the highest bidder probably had the most optimistic error.
    """
    # Simulate bidder estimates
    np.random.seed(42)
    true_value = estimated_value
    estimates = true_value * (1 + np.random.normal(0, estimation_noise, n_bidders))

    # Winning bid (highest estimate)
    winning_bid = max(estimates)
    winner_error = (winning_bid - true_value) / true_value

    # Curse magnitude increases with:
    # - Number of bidders
    # - Uncertainty in value
    expected_curse = estimation_noise * (np.log(n_bidders) / np.log(2))

    return {
        "true_value": true_value,
        "winning_bid": winning_bid,
        "overpayment": winning_bid - true_value,
        "winner_error_pct": winner_error * 100,
        "expected_curse": expected_curse,
        "recommendation": (
            f"Shade bid by {expected_curse:.1%} to avoid curse"
        )
    }
```

## Information Asymmetry

### Signaling
```python
def property_signals():
    """
    Signals that convey information in property markets.
    """
    return {
        "seller_signals": {
            "renovation": {
                "signal": "Property is valuable",
                "cost": "Renovation expense",
                "credible_if": "Cost < Value increase × Prob(sale)"
            },
            "long_listing": {
                "signal": "Negative (something wrong?)",
                "counter": "Staged open houses to seem popular"
            },
            "price_reduction": {
                "signal": "Seller motivated, possibly desperate",
                "strategic": "Avoid early reductions"
            }
        },
        "buyer_signals": {
            "pre_approval": {
                "signal": "Serious buyer, can close",
                "value": "Seller prefers certain deal"
            },
            "cash_offer": {
                "signal": "No financing risk",
                "premium": "Often accepted at slight discount to financed"
            },
            "quick_close": {
                "signal": "Buyer is flexible, motivated",
                "value": "Saves seller carrying costs"
            }
        }
    }
```

### Screening
```python
def screening_mechanisms():
    """
    How parties screen for hidden information.
    """
    return {
        "seller_screens_buyers": {
            "earnest_money": "Serious buyers put money down",
            "proof_of_funds": "Verify ability to pay",
            "references": "Previous transaction history"
        },
        "buyer_screens_sellers": {
            "inspection_contingency": "Reveals hidden defects",
            "price_history": "Reveals seller motivation",
            "time_on_market": "Reveals demand"
        },
        "landlord_screens_tenants": {
            "credit_check": "Payment ability/history",
            "income_verification": "Stability",
            "references": "Previous landlord feedback"
        }
    }
```

### Adverse Selection
```python
def adverse_selection_market():
    """
    Akerlof's 'Market for Lemons' in property context.

    Sellers know more about property quality than buyers.
    """
    return {
        "problem": {
            "description": "Good properties withdraw, bad stay",
            "mechanism": "Buyers discount due to uncertainty",
            "result": "Average quality and prices fall"
        },
        "mitigations": {
            "inspections": "Professional quality verification",
            "warranties": "Seller guarantees (costly for bad sellers)",
            "reputation": "Agent reputation stakes on quality",
            "實價登錄": "Price transparency reduces info asymmetry"
        },
        "remaining_issues": {
            "hidden_defects": "Not caught by inspection",
            "neighborhood_knowledge": "Seller knows future developments",
            "legal_issues": "Disputes not in public record"
        }
    }
```

## Strategic Commitment

### Pre-Commitment Tactics
```python
def commitment_strategies():
    """
    Irreversible actions that change game dynamics.
    """
    return {
        "buyer_commitments": {
            "sell_current_home": "Signals must buy soon (weakness?)",
            "public_announcement": "Pride prevents backing down",
            "deposit_non_refundable": "Reduces bargaining leverage but shows seriousness"
        },
        "seller_commitments": {
            "improvement_investment": "Signals confidence in value",
            "listing_expiration": "Creates urgency (if credible)",
            "other_offers": "Real deadline changes negotiation"
        },
        "developer_commitments": {
            "public_timeline": "Creates accountability",
            "pre_sales": "Commits to completion",
            "bond_posting": "Financial guarantee"
        }
    }
```

## Multi-Party Games

### Buyer Competition
```python
def competing_buyers_equilibrium(n_buyers, property_value_distribution):
    """
    Equilibrium with multiple competing buyers.
    """
    # Each buyer's strategy depends on competition
    # More buyers → more aggressive bidding

    strategies = []
    for i in range(n_buyers):
        # Probability of winning with bid b
        # Increases with b, decreases with n

        strategy = {
            "bidder": i,
            "optimal_bid_ratio": 1 - 1 / (n_buyers + 1),  # Fraction of value
            "expected_profit": property_value_distribution["mean"] / (n_buyers ** 2)
        }
        strategies.append(strategy)

    seller_expected = property_value_distribution["mean"] * (n_buyers - 1) / n_buyers

    return {
        "buyer_strategies": strategies,
        "seller_expected_price": seller_expected,
        "competition_premium": seller_expected / property_value_distribution["mean"] - 1
    }
```

### Developer-Community Game
```python
def development_negotiation(developer_profit, community_impact,
                             zoning_probability):
    """
    Game between developer and community.
    """
    # Payoffs
    payoffs = {
        "approve_no_concessions": {
            "developer": developer_profit,
            "community": -community_impact
        },
        "approve_with_concessions": {
            "developer": developer_profit * 0.7,  # Reduced profit
            "community": 0  # Compensated
        },
        "reject": {
            "developer": 0,
            "community": 0
        }
    }

    # Nash equilibrium depends on threat credibility
    if zoning_probability > 0.7:  # Developer likely to get approval anyway
        equilibrium = "approve_no_concessions"
        community_leverage = "low"
    else:
        equilibrium = "approve_with_concessions"
        community_leverage = "high"

    return payoffs, equilibrium, community_leverage
```

## Common Pitfalls

1. **Assuming Rationality**: Real players are behavioral
2. **Ignoring Repeated Games**: Reputation matters
3. **Information Assumptions**: Who knows what matters
4. **Equilibrium Multiplicity**: Many games have multiple equilibria
5. **Computation Limits**: Players may not find optimal strategies

## Related Topics

- `behavioral-economics.md` - Bounded rationality in games
- `systems-thinking.md` - Strategic dynamics
- `../advanced-ml/reinforcement-learning.md` - Learning strategies
