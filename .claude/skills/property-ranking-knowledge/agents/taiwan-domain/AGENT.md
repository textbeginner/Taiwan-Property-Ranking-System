---
name: taiwan-domain-agent
description: |
  Essential Taiwan-specific knowledge for property analysis.
  Units, government data, and tax basics only.
parent: property-ranking-knowledge
version: 1.0.0
---

# Taiwan Domain Sub-Agent

**Essential technical references only.** Detailed market analysis and
investment strategies are left to developers.

## Available Topics

| Topic | File | Use For |
|-------|------|---------|
| Units Conversion | `units-conversion.md` | 坪↔m², 萬, ROC dates |
| Government Data | `government-data-basics.md` | 實價登錄 fields, LvrFilter |
| Tax Overview | `tax-system-overview.md` | 房地合一稅 rates reference |

## Quick Reference

### Critical Constants
```python
PING_TO_SQM = 3.30579      # 1坪 = 3.30579 m²
WAN = 10_000               # 1萬 = 10,000
ROC_OFFSET = 1911          # Western = ROC + 1911
```

### Data Processing Order
```
1. Apply LvrFilter FIRST (remove special transactions)
2. Parse dates (ROC → Western)
3. Convert units (坪, 萬)
4. Calculate derived features (age, price/ping)
```

### Common Pitfalls
- **Price includes parking** - Never subtract
- **Building age at prediction time** - Recalculate for each prediction
- **Address parsing** - Complex, use regex carefully

## What's NOT Here

This sub-agent intentionally excludes:
- Market analysis and predictions
- Investment strategies and recommendations
- Negotiation tactics
- Neighborhood-specific knowledge
- MRT station impact analysis

These require current market knowledge and developer judgment.

## Topic Loading

To load a specific topic:
```
Read agents/taiwan-domain/{topic}.md
```

## Related Sub-Agents

- `data-engineering/` - ETL patterns for Taiwan data
- `ml-statistics/` - Algorithms for price prediction
