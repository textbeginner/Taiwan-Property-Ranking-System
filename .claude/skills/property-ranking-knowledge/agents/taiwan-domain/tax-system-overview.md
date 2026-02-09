# Tax System Overview

Reference table for Taiwan property taxes affecting investment analysis.

## 房地合一稅 2.0 (Integrated Housing and Land Tax)

### Rate Table (Effective July 2021)
```python
HOUSE_LAND_TAX_RATES = {
    # Holding period: tax rate on capital gains
    "< 1 year": 0.45,      # 45%
    "1-2 years": 0.35,     # 35%
    "2-5 years": 0.20,     # 20%
    "5-10 years": 0.15,    # 15%
    "> 10 years": 0.00,    # 0% (exempt)
}


def calculate_capital_gains_tax(
    purchase_price: float,
    sale_price: float,
    holding_years: float,
    is_self_use: bool = False
) -> float:
    """
    Calculate capital gains tax on property sale.

    Note: This is a simplified calculation.
    Actual tax may vary based on specific circumstances.
    """
    gain = sale_price - purchase_price

    if gain <= 0:
        return 0.0  # No tax on loss

    # Determine rate based on holding period
    if holding_years < 1:
        rate = 0.45
    elif holding_years < 2:
        rate = 0.35
    elif holding_years < 5:
        rate = 0.20
    elif holding_years < 10:
        rate = 0.15
    else:
        rate = 0.00

    # Self-use exemption (simplified)
    if is_self_use and holding_years >= 6:
        # 自用住宅優惠: 4萬 exemption, 10% rate on remainder
        exemption = 4_000_000  # 400萬
        taxable = max(0, gain - exemption)
        rate = 0.10

    return gain * rate
```

### ROI Impact
```python
def calculate_net_roi(
    purchase_price: float,
    sale_price: float,
    holding_years: float,
    annual_costs: float = 0
) -> dict:
    """
    Calculate net ROI after taxes.
    """
    gross_gain = sale_price - purchase_price
    total_costs = annual_costs * holding_years
    tax = calculate_capital_gains_tax(purchase_price, sale_price, holding_years)

    net_gain = gross_gain - total_costs - tax
    net_roi = net_gain / purchase_price
    annualized_roi = (1 + net_roi) ** (1 / holding_years) - 1

    return {
        "gross_gain": gross_gain,
        "tax": tax,
        "net_gain": net_gain,
        "net_roi": net_roi,
        "annualized_roi": annualized_roi,
        "effective_tax_rate": tax / gross_gain if gross_gain > 0 else 0
    }
```

## Annual Property Taxes

### 房屋稅 (House Tax)
```python
HOUSE_TAX_RATES = {
    # Residential
    "self_use": 0.012,           # 1.2% (自住)
    "non_self_use_1": 0.015,     # 1.5% (非自住, 1st property)
    "non_self_use_2": 0.020,     # 2.0% (非自住, 2nd property)
    "non_self_use_3plus": 0.036, # 3.6% (非自住, 3+ properties)

    # Commercial
    "commercial": 0.030,         # 3.0%
    "commercial_self_use": 0.020, # 2.0%
}

# Note: Applied to assessed value (公告現值), not market value
# Assessed value is typically 50-70% of market value
```

### 地價稅 (Land Value Tax)
```python
LAND_TAX_RATES = {
    "self_use": 0.002,    # 0.2% (自用住宅)
    "general": 0.010,     # 1.0% (一般)
    "progressive": [      # Progressive rates for non-self-use
        (0, 0.010),       # 0-1x starting value: 1%
        (5, 0.015),       # 1-5x: 1.5%
        (10, 0.025),      # 5-10x: 2.5%
        (float('inf'), 0.055)  # 10x+: 5.5%
    ]
}

# Note: Applied to 公告地價 (announced land value)
# Updated every 2 years
```

## Transaction Costs

### Standard Fees
```python
TRANSACTION_COSTS = {
    # Buyer typically pays
    "deed_tax": 0.06,           # 契稅 6% (on building value)
    "stamp_tax": 0.001,         # 印花稅 0.1%
    "registration_fee": 0.001,  # 登記規費 0.1%
    "agent_fee_buyer": 0.01,    # 仲介費 ~1% (negotiable)

    # Seller typically pays
    "agent_fee_seller": 0.04,   # 仲介費 ~4% (negotiable)
    "land_value_increment": "varies",  # 土地增值稅 (varies by holding)
}


def estimate_buyer_costs(purchase_price: float) -> dict:
    """
    Estimate total buyer-side transaction costs.

    Note: Simplified estimate, actual may vary.
    """
    # Assume 60% of price is building, 40% is land
    building_portion = purchase_price * 0.6

    costs = {
        "deed_tax": building_portion * 0.06,
        "stamp_tax": purchase_price * 0.001,
        "registration": purchase_price * 0.001,
        "agent_fee": purchase_price * 0.01,  # Typical buyer side
    }
    costs["total"] = sum(costs.values())
    costs["total_percentage"] = costs["total"] / purchase_price

    return costs


def estimate_seller_costs(
    sale_price: float,
    purchase_price: float,
    holding_years: float
) -> dict:
    """
    Estimate total seller-side costs.
    """
    costs = {
        "agent_fee": sale_price * 0.04,
        "capital_gains_tax": calculate_capital_gains_tax(
            purchase_price, sale_price, holding_years
        ),
        # Land value increment tax varies significantly
        # Would need specific land value data
    }
    costs["total"] = sum(costs.values())

    return costs
```

## Investment Calculation Example

```python
def analyze_investment(
    purchase_price_wan: float,
    expected_sale_wan: float,
    holding_years: float,
    annual_rent_wan: float = 0,
    annual_costs_wan: float = 0
) -> dict:
    """
    Complete investment analysis including taxes.
    """
    # Convert to TWD for calculations
    purchase = purchase_price_wan * WAN
    sale = expected_sale_wan * WAN
    rent = annual_rent_wan * WAN
    costs = annual_costs_wan * WAN

    # Buyer costs at purchase
    buyer_costs = estimate_buyer_costs(purchase)

    # Seller costs at sale
    seller_costs = estimate_seller_costs(sale, purchase, holding_years)

    # Cash flows
    initial_outflow = purchase + buyer_costs["total"]
    annual_net_rent = rent - costs  # Before income tax
    final_inflow = sale - seller_costs["total"]

    # Total return
    total_rent = annual_net_rent * holding_years
    net_gain = final_inflow - initial_outflow + total_rent

    # Annualized return
    total_return = net_gain / initial_outflow
    annualized = (1 + total_return) ** (1 / holding_years) - 1

    return {
        "initial_investment": initial_outflow / WAN,
        "transaction_costs": buyer_costs["total"] / WAN,
        "total_rent_income": total_rent / WAN,
        "sale_proceeds": final_inflow / WAN,
        "capital_gains_tax": seller_costs["capital_gains_tax"] / WAN,
        "net_gain": net_gain / WAN,
        "total_roi": total_return,
        "annualized_roi": annualized,
    }
```

## Important Notes

### What This Reference DOES NOT Cover
- Specific tax planning strategies
- Legal tax avoidance methods
- Individual situation variations
- Latest tax law amendments
- Municipal-specific variations

### Consult Professionals For
- Actual tax calculations
- Tax optimization strategies
- Complex transaction structures
- Corporate vs individual taxation
- Foreign investor considerations

## Common Pitfalls

1. **Rate changes**: Tax rates change; verify current rates
2. **Assessed vs market value**: Taxes use assessed value
3. **Self-use requirements**: Strict criteria for self-use rates
4. **Holding period calculation**: From registration date
5. **Multiple properties**: Progressive rates may apply

## Related Topics

- `units-conversion.md` - Price and date conversions
- `../ml-statistics/ranking-algorithms.md` - ROI in scoring
