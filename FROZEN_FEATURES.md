# 凍結功能參考

> 本文件包含 PROJECT_KNOWLEDGE_BASE.md 中標記為「凍結」的功能規格。
> 這些功能與專案主要目標（物件排名）較無關，暫不開發。
> 未來如需啟用，可參考此規格。

---

## 文件關聯 (Document References)

| 類型 | 檔案 | 說明 |
|-----|------|------|
| **主文件** | [PROJECT_KNOWLEDGE_BASE.md](./PROJECT_KNOWLEDGE_BASE.md) | 完整系統規格與設計說明 |
| **相關檔案** | [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) | 代碼模板參考 |

### 主文件相關章節

| 凍結功能 | 相關主文件章節 | 啟用前置條件 |
|---------|---------------|-------------|
| 4.3.1 房地合一稅 | Section 4.2 出價策略 | 需整合至投資報告 |
| 4.3.2 租賃投報率 | Section 4.4 市場趨勢分析 | 需租金數據來源 |
| 4.3.3 翻轉利潤 | Section 4.1 議價率估計 | 需歷史成交追蹤 |

### 啟用功能指南

⚠️ **啟用凍結功能時，請確認**：
1. 將本檔案相關內容移回主文件 Section 4.3
2. 更新主文件目錄中的「凍結功能」標記
3. 確認與 Section 6.2 閾值參數一致
4. 新增對應的代碼模板至 [CODE_TEMPLATES.md](./CODE_TEMPLATES.md)

---

## 4.3.1 台灣稅務規則 (房地合一稅2.0)

**狀態**: [凍結] 稅務與專案主要功能較無關

```python
# 本國個人稅率 (2021年7月起)
class HoldingPeriodTax(Enum):
    UNDER_1Y  = (1,   0.45, "短期交易重稅")      # 45%
    UNDER_2Y  = (2,   0.35, "短期持有高稅率")    # 35%
    UNDER_5Y  = (5,   0.20, "中期持有一般稅率")  # 20%
    UNDER_10Y = (10,  0.15, "長期持有低稅率")    # 15%
    OVER_10Y  = (999, 0.00, "超長期持有免稅")    # 0%

# 交易成本
BUYER_AGENT_FEE_PCT = 0.02      # 買方仲介費 2%
SELLER_AGENT_FEE_PCT = 0.04     # 賣方仲介費 4%
SCRIVENER_FEE = 2.0             # 代書費 ~2萬
DEFAULT_MORTGAGE_RATE = 0.026   # 房貸利率 2.6%
DEFAULT_DOWN_PAYMENT_PCT = 0.20 # 自備款 20%
```

---

## 4.3.2 租賃投報率計算

**狀態**: [凍結] 此項目與專案主要功能較無關

```python
def rental_yield(total_price, monthly_rent, management_fee=0.3, vacancy_rate=0.05):
    """計算租賃投報率

    毛投報率 = 年租金 / 總投入成本
    淨投報率 = (年租金 - 管理費 - 空置損失) / 總投入成本

    評估標準 (ceca):
    >= 5%: 優秀
    >= 3%: 理想
    >= 2%: 可接受 (需有增值預期)
    <  2%: 不建議
    """
    annual_rent = monthly_rent * 12
    effective_rent = annual_rent * (1 - vacancy_rate)
    annual_expenses = management_fee * 12
    net_annual = effective_rent - annual_expenses

    total_investment = total_price * 1.02 + 2.0  # 加仲介費和代書費

    gross_yield = (annual_rent / total_investment) * 100
    net_yield = (net_annual / total_investment) * 100
```

---

## 4.3.3 翻轉邊際利潤計算

**狀態**: [凍結] 此項目與專案主要功能較無關

```python
def flip_margin(purchase_price, projected_sale, holding_years, renovation_cost=0):
    """計算翻轉利潤

    ceca: "政府打房政策會創造結構性轉變，傳統短炒越來越難。"

    成本項目:
    - 買方仲介費 (購入時)
    - 賣方仲介費 (出售時)
    - 裝修成本
    - 代書費 x 2
    - 房地合一稅 (基於持有年限)

    taxable_profit = 出售價 - 購入價 - 所有成本
    capital_gains_tax = max(taxable_profit * tax_rate, 0)
    net_profit = gross_profit - total_costs
    """
```

---

## 版本與維護資訊

| 項目 | 內容 |
|-----|------|
| 來源 | [PROJECT_KNOWLEDGE_BASE.md](./PROJECT_KNOWLEDGE_BASE.md) Section 4.3.1-4.3.3 |
| 提取日期 | 2026-02-07 |
| 狀態 | 凍結（暫不開發） |

**變更歷程**：
- 2026-02-07: 初始版本，從主文件分離以優化可維護性

**解凍條件**：
- 專案主要功能（物件排名）達到穩定狀態
- 使用者明確需求投資回報分析功能

---

← 返回 [PROJECT_KNOWLEDGE_BASE.md](./PROJECT_KNOWLEDGE_BASE.md)
