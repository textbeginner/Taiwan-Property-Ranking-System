# 台灣房地產價格預測與投資分析系統 - 知識庫

> 本文件整理自舊專案的所有關鍵知識、演算法、邏輯和最佳實踐，以便未來輕鬆開發新的房屋排名專案。

---

## 目錄

1. [專案概述與核心哲學](#一專案概述與核心哲學)
2. [數據收集系統](#二數據收集系統)
3. [機器學習系統](#三機器學習系統)
4. [投資分析系統](#四投資分析系統)
5. [排名系統](#五排名系統)
6. [關鍵公式與閾值](#六關鍵公式與閾值)
7. [代碼模板](#七代碼模板)
8. [注意事項與最佳實踐](#八注意事項與最佳實踐)

---

## 一、專案概述與核心哲學

### 1.1 系統目標

構建一個完整的台灣房地產投資分析系統，包含：
- **數據收集**：591房屋爬蟲 + 實價登錄處理
- **價格預測**：多模型集成 + 多範圍估計
- **投資分析**：議價策略 + 投報率計算
- **物件排名**：識別低於行情的優質標的

### 1.2 投資哲學 (ceca框架)



**急迫度分類 (listing_age_days)：**
| 天數 | 分類 | 策略 |
|------|------|------|
| < 7天 | 新上架 (FRESH) | 好物件要果斷，用斡旋金 |
| 7-30天 | 正常銷售期 (NORMAL) | 標準議價 |
| 30-60天 | 開始著急 (AGING) | 加大議價空間 |
| > 60天 | 急售可能 (STALE) | 大膽出價，用要約書試探 |

### 1.3 技術架構概覽

```
┌─────────────────────────────────────────────────────────────┐
│                     數據收集層                               │
│  ┌──────────────┐  ┌──────────────────────────────────────┐ │
│  │ 591爬蟲      │  │ 實價登錄處理 (LvrFilter)              │ │
│  │ - curl_cffi  │  │ - 中文樓層解析                        │ │
│  │ - Playwright │  │ - 民國日期轉換                        │ │
│  │ - SQLite     │  │ - 特殊交易過濾                        │ │
│  └──────────────┘  └──────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                     機器學習層                               │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ Stacking Ensemble: XGBoost + LightGBM + CatBoost       │ │
│  │ Meta-learner: Ridge Regression                          │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ Multi-Scope Estimator: Nadaraya-Watson Kernel Regression│ │
│  │ 6種預測範圍：ML模型/社區/50m/100m/300m/500m路段            │ │
│  └────────────────────────────────────────────────────────┘ │
│  ┌────────────────────────────────────────────────────────┐ │
│  │ 貝葉斯系統：先驗 → 後驗調整 → 殘差校準                   │ │
│  └────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────┐
│                     投資分析層                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ 議價率估計   │  │ 出價策略     │  │ 投資計算器       │  │
│  │ (Bargaining) │  │ (Bidding)    │  │ (Tax + ROI)      │  │
│  └──────────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## 二、數據收集系統

### 2.1 591爬蟲架構

#### 2.1.1 API端點和配置

```python
# 核心URL配置
BASE_URL = "https://sale.591.com.tw"
BFF_SEARCH_URL = "https://bff-house.591.com.tw/v1/web/sale/list"
BFF_DETAIL_URL = "https://bff.591.com.tw/v1/house/sale/detail"

# 城市代碼
CITY_CODES = {
    "台北市": 1, "新北市": 3, "桃園市": 6,
    "台中市": 8, "台南市": 15, "高雄市": 17,
}

# 桃園市區域代碼
TAOYUAN_DISTRICT_CODES = {
    "桃園區": 73, "中壢區": 67, "平鎮區": 68, "蘆竹區": 79,
    "八德區": 71, "龜山區": 74, "大溪區": 69, "楊梅區": 75,
    "大園區": 70, "觀音區": 78, "新屋區": 76, "龍潭區": 72,
}

# 預設篩選條件
DEFAULT_FILTERS = {
    "shType": "list",
    "regionid": 6,                  # 桃園市
    "section": "73,67,68,79",       # 桃園區, 中壢區, 平鎮區, 蘆竹區
    "price": "100$_1000$",          # 100萬–1000萬
    "shape": 2,                     # 大樓
    "pattern": "3,4,5",             # 3-5房
    "parking": "1,2",               # 平面/機械車位
}
```

#### 2.1.2 速率限制和反爬蟲策略

```python
RATE_LIMIT_CONFIG = {
    "base_delay_search": 3.0,       # 搜尋頁間隔秒數
    "base_delay_detail": 5.0,       # 詳細頁間隔秒數
    "jitter_factor": 0.2,           # ±20% 隨機化
    "max_delay": 30.0,              # 最大延遲
    "cooldown_after_session": 300,  # 達到最大頁數後冷卻5分鐘
    "backoff_base": 60,             # 指數退避基數
    "backoff_max": 3600,            # 最大退避1小時
}

# User-Agent 輪換池
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
]
```

#### 2.1.3 物業指紋 (property_fingerprint)

用於跨廣告追蹤同一物件（不同仲介刊登、下架重刊等情況）：

```python
@property
def property_fingerprint(self) -> str:
    """計算物業指紋用於重複檢測

    Hash = SHA256(address|area|floor|total_floors|rooms)[:16]
    兩個廣告有相同指紋 = 大概率是同一物件
    """
    parts = (
        self.address.strip(),
        f"{self.area_ping:.1f}" if self.area_ping else "",
        str(self.floor or ""),
        str(self.total_floors or ""),
        str(self.rooms or ""),
    )
    normalized = "|".join(parts).lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
```

#### 2.1.4 真實上架日期推論演算法

**核心邏輯：** 物件的「真實上架日期」= 該物件所有廣告中最早的 `first_seen`

```python
"""
演算法:
    true_origin_date = MIN(first_seen)
        across ALL listings with the same property_fingerprint
        (including inactive / delisted listings)

範例:
    1. 物件 "x" 由仲介 "a" 於 2024/01/01 刊登，
       後由仲介 "b" 於 2024/02/03 重刊
       → 廣告 "b" 的真實上架日期 = 2024/01/01

    2. 物件 "x" 於 2020/03/01 刊登，2020/06/01 下架，
       2020/06/08 重刊
       → 重刊廣告的真實上架日期 = 2020/03/01
"""

# 急迫度分類
def urgency_bucket(true_listing_age_days: int) -> int:
    """
    0 = 新上架 (<7天)
    1 = 正常 (7-30天)
    2 = 開始著急 (30-60天)
    3 = 急售 (60-90天)
    4 = 非常急 (90+天)
    """
    if days < 7: return 0
    elif days < 30: return 1
    elif days < 60: return 2
    elif days < 90: return 3
    else: return 4
```

### 2.2 實價登錄處理

#### 2.2.1 欄位映射 (中文→英文)

```python
_COLUMN_MAPPING = {
    "鄉鎮市區": "district",
    "交易標的": "transaction_type",
    "土地位置建物門牌": "address",
    "土地移轉總面積平方公尺": "land_area",
    "交易年月日": "transaction_date",
    "總樓層數": "total_floors",
    "建物移轉總面積平方公尺": "building_area",
    "建物型態": "building_type",
    "主要用途": "usage",
    "建築完成年月": "completion_date",
    "建物現況格局-房": "rooms",
    "建物現況格局-廳": "halls",
    "建物現況格局-衛": "bathrooms",
    "有無管理組織": "has_management",
    "電梯": "has_elevator",
    "總價元": "total_price",
    "單價元平方公尺": "unit_price",
    "車位類別": "parking_type",
    "車位移轉總面積平方公尺": "parking_area",
    "車位總價元": "parking_price",
    "移轉層次": "floor",
    "備註": "notes",
}
```

#### 2.2.2 民國日期轉換

```python
def _roc_to_datetime(x):
    """民國日期 → 西元日期

    格式: 1141203 = 民國114年12月3日 → 2025-12-03
    有效民國年範圍: 80-120 (1991-2031)
    """
    s = str(int(x)) if pd.notna(x) else ""
    if len(s) >= 7:
        roc_year = int(s[:3])
        if 80 <= roc_year <= 120:
            return f"{roc_year + 1911}{s[3:5]}{s[5:7]}"
    return None
```

#### 2.2.3 中文樓層解析

```python
_CHINESE_DIGITS = {
    "零": 0, "一": 1, "二": 2, "三": 3, "四": 4,
    "五": 5, "六": 6, "七": 7, "八": 8, "九": 9,
    "十": 10, "百": 100,
}

def _chinese_floor_to_int(text: str) -> int | None:
    """中文樓層 → 數字

    範例:
        "四層" → 4
        "十一層" → 11
        "地下二層" → -2
    """
    text = text.strip().replace("層", "")

    is_basement = text.startswith("地下")
    if is_basement:
        text = text.replace("地下", "")

    # 解析中文數字...
    result = parse_chinese_numeral(text)
    return -result if is_basement else result
```

#### 2.2.4 價格計算 (萬/坪)

```python
# 台灣標準計算方式 (實價登錄)
PING_TO_SQM = 3.30579  # 1坪 = 3.30579平方公尺
WAN = 10000            # 1萬 = 10,000元

# 重要：台灣實務中：
# - 總價 包含 車位價格
# - 總面積 包含 車位坪數
# - 這是台灣所有房仲和投資者使用的標準算法
# - 不要扣除車位！

df["area_ping"] = df["building_area"] / PING_TO_SQM
df["price_per_ping"] = (df["total_price"] / WAN) / df["area_ping"]
```

#### 2.2.5 特殊交易過濾 (LvrFilter)

**極重要：** 必須在任何其他處理之前執行！

```python
class LvrFilter:
    """過濾不反映真實市場價格的特殊交易

    排除類型:
    - 親友交易 (親友、親屬、配偶)
    - 員工交易 (員工、職工)
    - 共有人交易 (共有人)
    - 法拍/急售 (法拍、急售、銀行)
    - 政府交易 (政府、公有)
    """

    EXCLUDE_KEYWORDS = [
        "親友", "親屬", "配偶", "二親等",
        "員工", "職工",
        "共有人",
        "法拍", "急售",
        "政府", "公有",
    ]

    def apply_all_filters(self, df: pd.DataFrame) -> pd.DataFrame:
        """應用所有過濾器

        預期移除比例: 0.5% - 3%
        如果移除比例 < 0.5%，警告檢查備註欄位
        """
        if "notes" not in df.columns and "備註" not in df.columns:
            return df

        notes_col = "notes" if "notes" in df.columns else "備註"
        mask = ~df[notes_col].str.contains(
            "|".join(self.EXCLUDE_KEYWORDS),
            na=False, case=False
        )
        return df[mask]
```

---

## 三、機器學習系統

### 3.1 Stacking Ensemble 架構

#### 3.1.1 基礎模型配置

```python
class StackingEnsemble:
    """
    組合 XGBoost, LightGBM, CatBoost 使用元學習器

    訓練流程:
    1. 生成 Out-of-Fold (OOF) 預測
    2. 用 OOF 預測訓練元學習器
    3. 在完整訓練集上重訓基礎模型
    """

    def __init__(
        self,
        use_gpu: bool = True,
        meta_learner: str = "ridge",  # ridge/linear/lasso
        n_folds: int = 5,
        random_state: int = 42,
        use_temporal_cv: bool = False,  # 時序CV防止洩露
    ):
        self.base_models = {
            "xgboost": XGBoostTrainer(...),
            "lightgbm": LightGBMTrainer(...),
            "catboost": CatBoostTrainer(...),
        }

        # 元學習器配置
        if meta_learner == "ridge":
            self.meta_learner = Ridge(alpha=1.0)
        elif meta_learner == "lasso":
            self.meta_learner = Lasso(alpha=0.01)
        else:
            self.meta_learner = LinearRegression()
```

#### 3.1.2 OOF預測流程

```python
def _generate_oof_predictions(self, X, y, X_val, y_val, base_params):
    """生成 Out-of-Fold 預測用於元學習器訓練

    防止洩露:
    - 使用 KFold 或 TimeSeriesSplit
    - 每個樣本的預測來自未見過該樣本的模型
    """
    n_samples = len(X)
    n_models = 3
    oof_preds = np.zeros((n_samples, n_models))

    if self.use_temporal_cv:
        # 時序資料用 TimeSeriesSplit
        kfold = TimeSeriesSplit(n_splits=self.n_folds)
    else:
        kfold = KFold(n_splits=self.n_folds, shuffle=True)

    for fold_idx, (train_idx, val_idx) in enumerate(kfold.split(X)):
        for model_idx, model_name in enumerate(["xgboost", "lightgbm", "catboost"]):
            # 訓練 fold 模型
            model.fit(X[train_idx], y[train_idx], X[val_idx], y[val_idx])
            # 預測 validation fold
            oof_preds[val_idx, model_idx] = model.predict(X[val_idx])

    return oof_preds
```

#### 3.1.3 預測流程

```python
def predict(self, X):
    """最終預測 = 元學習器(基礎模型預測)"""
    base_preds = np.column_stack([
        self.base_models["xgboost"].predict(X),
        self.base_models["lightgbm"].predict(X),
        self.base_models["catboost"].predict(X),
    ])
    return self.meta_learner.predict(base_preds)

def predict_with_details(self, X):
    """返回詳細預測包含模型一致性分數"""
    xgb_pred = self.base_models["xgboost"].predict(X)
    lgb_pred = self.base_models["lightgbm"].predict(X)
    cat_pred = self.base_models["catboost"].predict(X)

    ensemble_pred = self.meta_learner.predict(
        np.column_stack([xgb_pred, lgb_pred, cat_pred])
    )

    # 模型一致性 = 1 - 變異係數
    std_preds = np.std([xgb_pred, lgb_pred, cat_pred], axis=0)
    mean_preds = np.mean([xgb_pred, lgb_pred, cat_pred], axis=0)
    agreement = 1 - np.mean(std_preds / mean_preds)

    return {
        "ensemble": ensemble_pred,
        "xgboost": xgb_pred,
        "lightgbm": lgb_pred,
        "catboost": cat_pred,
        "model_agreement": agreement,
    }
```

### 3.2 特徵工程 (51個特徵)

#### 3.2.1 數值特徵

```python
NUMERIC_FEATURES = [
    "building_area",      # 建物面積 (平方公尺)
    "main_area",          # 主建物面積
    "auxiliary_area",     # 附屬建物面積
    "balcony_area",       # 陽台面積
    "land_area",          # 土地面積
    "building_age",       # 屋齡
    "floor",              # 樓層
    "total_floors",       # 總樓層
    "rooms",              # 房數
    "halls",              # 廳數
    "bathrooms",          # 衛浴數
    "common_area_ratio",  # 公設比
]
```

#### 3.2.2 類別特徵

```python
CATEGORICAL_FEATURES = [
    "district",           # 鄉鎮市區 (Target encoding)
    "building_type",      # 建物型態 (大樓/華廈/公寓/透天)
    "parking_type",       # 車位類別
    "use_zone",           # 使用分區
]
```

#### 3.2.3 工程特徵

```python
# 比率特徵
"floor_ratio" = floor / total_floors           # 樓層比
"main_area_ratio" = main_area / building_area  # 主建物比
"room_density" = rooms / building_area * 100   # 每100坪房數
"bathroom_ratio" = bathrooms / rooms           # 衛浴比

# 位置特徵
"is_top_floor" = (floor == total_floors)       # 頂樓
"is_ground_floor" = (floor == 1)               # 一樓
"is_high_floor" = (floor >= 10) & (total >= 12) # 高樓層

# 互動特徵 (Phase 4.8)
"age_district_interaction" = building_age * district_encoded
# 舊公寓在精華區有都更潛力 → 非線性價格關係

"floor_total_interaction" = floor_ratio * total_floors
# 8/15 (中層) vs 8/30 (高樓低層) 不同價值

# 都更潛力 (Norvig)
"urban_renewal_potential" = (building_age > 40) & (land_area > 100) & (total_floors <= 5)
```

#### 3.2.4 市場動量特徵

```python
# 近期平均價 (防止時間洩露：只用訓練資料)
"district_avg_3m"       # 近3月該區平均單價
"district_avg_6m"       # 近6月該區平均單價
"district_avg_12m"      # 近12月該區平均單價
"district_type_avg_3m"  # 近3月該區同類型平均

# 價格趨勢
"price_trend" = (district_avg_3m / district_avg_6m) - 1
# > 0 表示上漲趨勢，< 0 表示下跌趨勢

"price_trend_signal":
    0 = 下跌 (trend < -3%)
    1 = 穩定 (±3%)
    2 = 上漲 (trend > +3%)
```

#### 3.2.5 季節性與政策信號

```python
# 季節性 (使用三角函數編碼避免不連續)
"month_sin" = sin(2π * month / 12)
"month_cos" = cos(2π * month / 12)
"quarter_sin" = sin(2π * quarter / 4)
"quarter_cos" = cos(2π * quarter / 4)

# 政策信號
"policy_cooling_signal"  # 打房政策期間 = 1
"policy_heating_signal"  # 鬆綁政策期間 = 1
"active_policy_count"    # 活躍政策數量
```

#### 3.2.6 PCA 壓縮 (Han)

```python
# 將5個相關的面積特徵壓縮為2個主成分
pca_cols = ["building_area", "main_area", "land_area",
            "auxiliary_area", "balcony_area"]

pca = PCA(n_components=2)
df["area_pca_1"] = pca.transform(...)[:, 0]
df["area_pca_2"] = pca.transform(...)[:, 1]
```

### 3.3 多範圍估計器 (Nadaraya-Watson核回歸)

#### 3.3.1 六種預測範圍

```python
class PredictionScope(Enum):
    ML_ENSEMBLE = "ml_ensemble"      # ML模型 (全域)
    COMMUNITY = "community"          # 社區模式
    RADIUS_100M = "radius_100m"      # 半徑 100m
    RADIUS_300M = "radius_300m"      # 半徑 300m
    RADIUS_500M = "radius_500m"      # 半徑 500m
    ROAD_SECTION = "road_section"    # 路段模式
```

#### 3.3.2 核權重計算

```python
def _compute_kernel_weights(self, target: dict, candidates: pd.DataFrame) -> np.ndarray:
    """計算多特徵高斯乘積核權重

    w_i = K_area × K_age × K_floor × K_rooms × K_recency
          × M_type × M_elevator × M_parking

    每個 K 是 exp(-Δ²/(2h²))，使用領域知識設定帶寬
    帶寬自適應 (Abramson 1982): h_local = h_ref × (n/100)^(-0.2)
    """
    weights = np.ones(n)

    # 自適應帶寬縮放
    adapt_factor = max((n / 100) ** (-0.2), 0.5)

    # 數值特徵的高斯核
    for feature in ["area_ping", "building_age", "floor", "rooms"]:
        h = bandwidth[feature] * adapt_factor
        delta = candidates[feature] - target[feature]
        kernel = np.exp(-(delta ** 2) / (2 * h ** 2))
        weights *= kernel

    # 時間衰減核 (指數)
    half_life = 365  # 天
    days_ago = (now - candidates["_parsed_date"]).dt.days
    recency_kernel = np.exp(-0.693 * days_ago / half_life)
    weights *= recency_kernel

    # 類別特徵乘數
    # 電梯匹配: 1.3, 不匹配: 1.0
    # 車位匹配: 1.2, 不匹配: 1.0

    # 歸一化
    return weights / weights.sum()
```

#### 3.3.3 置信區間 (兩層法)

```python
def _estimate_with_ci(self, prices, weights, scope, ...):
    """計算點估計和兩層置信區間

    點估計: Nadaraya-Watson 加權平均
    Tier 1 (n_eff >= 15): 加權 Bootstrap CI + PI
    Tier 2 (n_eff < 15): 加權 t-分佈 CI + PI (小樣本校正)
    """
    # 點估計
    point = np.average(prices, weights=weights)

    # Kish 有效樣本量
    n_eff = kish_effective_n(weights)

    threshold = 15
    if n_eff >= threshold:
        ci_method = "bootstrap"
        ci_80 = bootstrap_ci(prices, weights, alpha=0.20)
        ci_90 = bootstrap_ci(prices, weights, alpha=0.10)
        # 預測區間 = CI ± weighted_std
        pi_80 = (ci_80[0] - w_std * 0.5, ci_80[1] + w_std * 0.5)
        pi_90 = (ci_90[0] - w_std * 0.7, ci_90[1] + w_std * 0.7)
    else:
        ci_method = "t_distribution"
        ci_80 = t_distribution_ci(prices, weights, alpha=0.20, df=n_eff-1)
        ci_90 = t_distribution_ci(prices, weights, alpha=0.10, df=n_eff-1)
        # PI: 用 sqrt(1 + 1/n_eff) 擴展
        pi_factor = np.sqrt(1 + 1 / n_eff)
```

#### 3.3.4 Kish 有效樣本量

```python
def kish_effective_n(weights: np.ndarray) -> float:
    """Kish 有效樣本量: (Σw)² / Σ(w²)

    用於處理不等權重 — 若所有權重相等，n_eff = n
    """
    w_sum = weights.sum()
    w_sq_sum = (weights ** 2).sum()
    return w_sum ** 2 / w_sq_sum
```

#### 3.3.5 品質等級

```python
def _quality_grade(n_eff: float, temporal_span_days: int) -> str:
    """根據 n_eff 和時間跨度分配品質等級

    A: 高度可靠 (n_eff >= 30, span >= 180)
    B: 可靠 (n_eff >= 15, span >= 90)
    C: 參考用 (n_eff >= 5, span >= 30)
    D: 資料不足
    """
    thresholds = {
        "A": {"n_eff": 30, "span_days": 180},
        "B": {"n_eff": 15, "span_days": 90},
        "C": {"n_eff": 5, "span_days": 30},
    }
    for grade in ("A", "B", "C"):
        if n_eff >= thresholds[grade]["n_eff"] and \
           temporal_span_days >= thresholds[grade]["span_days"]:
            return grade
    return "D"
```

### 3.4 貝葉斯系統

#### 3.4.1 先驗分佈設計

```python
# 區域 + 建物類型 的先驗分佈
# 來源: 歷史實價登錄數據的分區統計

prior_mean = district_type_historical_mean
prior_std = district_type_historical_std

# 先驗可信度隨數據量調整
prior_confidence = min(n_historical / 100, 1.0)
```

#### 3.4.2 自適應加權 (Sigmoid調度)

```python
def adaptive_weight(n_samples: int, transition_point: int = 50) -> float:
    """Sigmoid 調度器: 數據少時依賴先驗，數據多時依賴 likelihood

    weight = 1 / (1 + exp(-(n - transition_point) / 10))

    n < 30: 主要用先驗
    n ~ 50: 平衡
    n > 70: 主要用 likelihood
    """
    return 1 / (1 + np.exp(-(n_samples - transition_point) / 10))
```

#### 3.4.3 後驗調整

```python
# 後驗 = 先驗權重 × 先驗 + likelihood權重 × ML預測
posterior = (1 - w) * prior_mean + w * ml_prediction

# 後驗不確定性
posterior_var = (1 - w)**2 * prior_var + w**2 * prediction_var
```

#### 3.4.4 殘差校準

```python
def residual_calibration(predictions, actuals, features):
    """殘差校準: 學習系統性偏差

    1. 計算殘差 = actual - predicted
    2. 用輕量模型學習殘差與特徵的關係
    3. 調整預測: final = predicted + residual_correction
    """
    residuals = actuals - predictions
    residual_model = Ridge(alpha=1.0)
    residual_model.fit(features, residuals)

    corrections = residual_model.predict(features)
    calibrated = predictions + corrections
    return calibrated
```

---

## 四、投資分析系統

### 4.1 議價率估計

#### 4.1.1 靜態基礎率

```python
# 台灣房市平均議價空間 (基於歷史數據)
BASE_BARGAINING_RATE = {
    "大樓": 0.08,   # 8%
    "華廈": 0.10,   # 10%
    "公寓": 0.12,   # 12%
    "透天": 0.10,   # 10%
}
```

#### 4.1.2 動態調整因子

```python
# 上架時間調整
URGENCY_DISCOUNTS = {
    "FRESH": 0.00,     # < 7天: 無折扣
    "NORMAL": 0.03,    # 7-30天: +3%
    "AGING": 0.07,     # 30-60天: +7%
    "STALE": 0.12,     # > 60天: +12%
}

# 市場溫度調整
MARKET_ADJUSTMENTS = {
    "ICE_COLD": 0.08,   # 買方天堂
    "COOL": 0.05,       # 買方市場
    "BALANCED": 0.02,   # 中性
    "WARM": -0.02,      # 賣方優勢
    "HOT": -0.05,       # 賣方市場
}

# 仲介數量調整 (越多仲介 = 屋主越急)
AGENT_BONUS = {
    1: 0.00,   # 正常獨家
    2: 0.02,   # 測試市場
    3: 0.04,   # 廣泛撒網
    4+: 0.06,  # 非常急
}

# 降價次數調整
price_drop_bonus = min(price_drop_count * 0.015, 0.06)
# 每次降價 +1.5%，最多 +6%
```

### 4.2 出價策略

#### 4.2.1 談判策略選擇

```python
class NegotiationTactic(Enum):
    EARNEST_MONEY = "斡旋金"       # 誠意金，表達購買決心
    LETTER_OF_INTENT = "要約書"    # 不付錢，試探性出價
    STANDARD = "一般議價"          # 標準議價流程

def select_tactic(urgency: UrgencyBucket, is_good_deal: bool) -> NegotiationTactic:
    """
    ceca: "好房子可能7天內就被搶走，看到值得的物件要果斷出手。"

    - 新上架 + 好價格 → 斡旋金 (速度取勝)
    - 老物件 → 要約書 (低承諾試探)
    - 其他 → 標準議價
    """
    if urgency == FRESH and is_good_deal:
        return EARNEST_MONEY
    elif urgency == STALE:
        return LETTER_OF_INTENT
    elif is_good_deal and urgency == NORMAL:
        return EARNEST_MONEY
    else:
        return STANDARD
```

#### 4.2.2 出價範圍計算

```python
def compute_strategy(asking_price, predicted_price, listing_age_days,
                     price_drop_count, agent_count, market_temperature):
    """
    bid_base = predicted_price (ML模型預測)
    total_discount = urgency + price_drops + agents + market

    bid_low = bid_base * (1 - total_discount - 0.05)  # 額外5%空間
    bid_high = bid_base * (1 - total_discount * 0.3)
    recommended = bid_base * (1 - total_discount)

    安全限制:
    - bid_low >= asking * 0.70  (不低於開價70%)
    - bid_high <= asking * 0.98 (不高於開價98%)
    """
```

### 4.3 投資計算器

#### 4.3.1 台灣稅務規則 (房地合一稅2.0)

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
DEFAULT_MORTGAGE_RATE = 0.021   # 房貸利率 2.1%
DEFAULT_DOWN_PAYMENT_PCT = 0.30 # 自備款 30%
```

#### 4.3.2 租賃投報率計算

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

#### 4.3.3 翻轉邊際利潤計算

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

### 4.4 市場溫度計

```python
# 五信號加權評分
MARKET_SIGNALS = {
    "price_momentum": 0.25,      # 價格動量 (3m vs 6m)
    "transaction_volume": 0.20,  # 交易量變化
    "listing_inventory": 0.20,   # 待售庫存
    "days_on_market": 0.20,      # 平均銷售天數
    "price_reduction_rate": 0.15 # 降價比例
}

# 溫度分類
TEMPERATURE_LEVELS = {
    "ICE_COLD": (0.0, 0.2),   # 冰凍 - 買方大優勢
    "COOL": (0.2, 0.4),       # 冷靜 - 買方市場
    "BALANCED": (0.4, 0.6),   # 平衡
    "WARM": (0.6, 0.8),       # 溫熱 - 賣方優勢
    "HOT": (0.8, 1.0),        # 過熱 - 賣方市場
}
```

---

## 五、排名系統

### 5.1 差價百分比計算

```python
def calculate_price_diff_pct(asking_price: float, predicted_price: float) -> float:
    """計算開價與預測價的差異百分比

    公式: (asking - predicted) / predicted * 100

    負值 = 開價低於行情 (潛在好標的)
    正值 = 開價高於行情 (需要議價)

    例如:
    - 開價 1000萬，預測 1100萬 → -9.1% (便宜!)
    - 開價 1200萬，預測 1000萬 → +20% (貴)
    """
    if predicted_price <= 0:
        return float('inf')
    return (asking_price - predicted_price) / predicted_price * 100
```

### 5.2 六模式加權排名

```python
# 各預測模式的權重
SCOPE_WEIGHTS = {
    "ML_ENSEMBLE": 0.25,     # ML模型 (全域)
    "COMMUNITY": 0.20,       # 社區模式
    "RADIUS_100M": 0.15,     # 半徑 100m
    "RADIUS_300M": 0.15,     # 半徑 300m
    "RADIUS_500M": 0.10,     # 半徑 500m
    "ROAD_SECTION": 0.15,    # 路段模式
}
```

### 5.3 綜合排名演算法

```python
@dataclass
class CompositeRanking:
    listing_id: str

    # 各模式的排名和百分比
    rank_ml: Optional[int] = None
    pct_ml: Optional[float] = None
    rank_community: Optional[int] = None
    pct_community: Optional[float] = None
    # ... 其他模式

    # 綜合分數 (加權平均)
    composite_score: float = 0.0

    # 一致性分數 (標準差)
    consistency_score: float = 0.0
    is_inconsistent: bool = False  # std > 15%

def compute_composite_score(rankings: dict) -> float:
    """計算加權綜合分數

    1. 收集所有可用模式的差價百分比
    2. 按權重計算加權平均
    3. 權重正規化 (僅用可用模式)
    """
    total_weight = 0
    weighted_sum = 0

    for scope, weight in SCOPE_WEIGHTS.items():
        pct = rankings.get(f"pct_{scope}")
        if pct is not None:
            weighted_sum += pct * weight
            total_weight += weight

    if total_weight > 0:
        return weighted_sum / total_weight
    return float('inf')
```

### 5.4 異常檢測 (一致性分數)

```python
def compute_consistency_score(rankings: dict) -> tuple[float, bool]:
    """計算預測一致性

    收集所有模式的差價百分比，計算標準差
    標準差 > 15% 表示模式間預測不一致

    可能原因:
    - 物件特殊 (非典型)
    - 某模式數據不足
    - 需要人工審查
    """
    percentages = []
    for scope in SCOPE_WEIGHTS.keys():
        pct = rankings.get(f"pct_{scope}")
        if pct is not None:
            percentages.append(pct)

    if len(percentages) < 2:
        return 0.0, False

    std = np.std(percentages)
    is_inconsistent = std > 15.0

    return std, is_inconsistent
```

### 5.5 報告生成格式

```markdown
# 591房屋廣告排名報告

生成時間: 2026-02-06 14:30:00
總廣告數: 279
可預測廣告數: 278

## 各模式預測統計
| 模式 | 可預測數 | 平均差價% |
|------|----------|-----------|
| ML模型 | 278 | -5.2% |
| 社區模式 | 45 | -3.8% |
| ...

## Top 10 綜合排名
| 排名 | ID | 地址 | 開價 | 預測價 | 差價% | 一致性 |
|------|-----|------|------|--------|-------|--------|
| 1 | xxx | ... | 980萬 | 1150萬 | -14.8% | 穩定 |
| 2 | xxx | ... | 850萬 | 960萬 | -11.5% | ⚠不一致 |
```

---

## 六、關鍵公式與閾值

### 6.1 數學公式彙總

```
# 價格計算
price_per_ping = (total_price / 10000) / (building_area / 3.30579)

# Nadaraya-Watson 核回歸
ŷ = Σ(w_i × y_i) / Σ(w_i)
w_i = Π_j K_j(x_i^j, x^j)  # 乘積核

# 高斯核
K(x, x') = exp(-‖x - x'‖² / (2h²))

# 時間衰減核
K_time(t) = exp(-0.693 × days_ago / half_life)

# Kish 有效樣本量
n_eff = (Σw)² / Σ(w²)

# 加權標準差 (Bessel校正)
s² = Σ w_i(y_i - ȳ)² / (1 - Σw_i²)

# Bootstrap 置信區間
CI_α = [percentile(α/2), percentile(1-α/2)]

# t-分佈置信區間
CI_α = ȳ ± t_{α/2, df=n_eff-1} × (s / √n_eff)

# 預測區間 (Bootstrap)
PI = CI ± weighted_std × factor

# 預測區間 (t-分佈)
PI = CI × √(1 + 1/n_eff)

# Sigmoid 自適應權重
w = 1 / (1 + exp(-(n - 50) / 10))

# 差價百分比
diff_pct = (asking - predicted) / predicted × 100

# 綜合分數
composite = Σ(weight_i × pct_i) / Σ(weight_i)

# 投報率
yield = (annual_rent / total_investment) × 100

# 房地合一稅
tax = max(taxable_profit × rate, 0)

# 回本期
breakeven_months = initial_outlay / monthly_net_cashflow
```

### 6.2 閾值和參數彙總

```python
# 資料品質
PRICE_PER_PING_MIN = 1      # 萬/坪
PRICE_PER_PING_MAX = 500    # 萬/坪
BUILDING_AGE_MAX = 100      # 年
FLOOR_MAX = 99

# 特徵工程
PING_TO_SQM = 3.30579
WAN = 10000

# 核回歸
BANDWIDTH_AREA = 10.0       # 坪
BANDWIDTH_AGE = 10.0        # 年
BANDWIDTH_FLOOR = 3.0       # 層
RECENCY_HALF_LIFE = 365     # 天
DENSITY_ADAPTATION_EXP = -0.2
DENSITY_REFERENCE_N = 100

# 置信區間
BOOTSTRAP_THRESHOLD_N_EFF = 15
BOOTSTRAP_N_RESAMPLES = 2000
MAX_TRANSACTION_AGE_MONTHS = 24

# 品質等級
QUALITY_A = {"n_eff": 30, "span_days": 180}
QUALITY_B = {"n_eff": 15, "span_days": 90}
QUALITY_C = {"n_eff": 5, "span_days": 30}

# 投資分析
URGENCY_THRESHOLD_FRESH = 7     # 天
URGENCY_THRESHOLD_NORMAL = 30   # 天
URGENCY_THRESHOLD_AGING = 60    # 天

YIELD_EXCELLENT = 5.0   # %
YIELD_GOOD = 3.0        # %
YIELD_ACCEPTABLE = 2.0  # %

# 排名
CONSISTENCY_THRESHOLD = 15.0  # % 標準差
```

---

## 七、代碼模板

### 7.1 數據載入模板

```python
from pathlib import Path
import pandas as pd
from data_collection.lvr_filter import LvrFilter

def load_and_preprocess_data(data_dir: str) -> pd.DataFrame:
    """完整的數據載入和預處理流程"""

    # 1. 載入 CSV (實價登錄格式)
    csv_files = list(Path(data_dir).glob("**/*_lvr_land_a.csv"))
    dfs = []
    for f in csv_files:
        df = pd.read_csv(f, encoding="utf-8-sig", skiprows=[1])
        df["_source_season"] = f.parent.name
        dfs.append(df)
    data = pd.concat(dfs, ignore_index=True)

    # 2. 去重 (用編號欄位)
    data = data.drop_duplicates(subset=["編號"], keep="last")

    # 3. LvrFilter 過濾特殊交易 (必須第一步!)
    lvr_filter = LvrFilter()
    data = lvr_filter.apply_all_filters(data)

    # 4. 欄位映射
    data = data.rename(columns=COLUMN_MAPPING)

    # 5. 日期轉換
    data["transaction_date"] = data["transaction_date"].apply(roc_to_datetime)
    data["transaction_date"] = pd.to_datetime(data["transaction_date"])

    # 6. 價格計算
    data["area_ping"] = data["building_area"] / 3.30579
    data["price_per_ping"] = (data["total_price"] / 10000) / data["area_ping"]

    # 7. 樓層解析
    data["floor"] = data["floor"].apply(chinese_floor_to_int)
    data["total_floors"] = data["total_floors"].apply(chinese_floor_to_int)

    # 8. 屋齡計算
    current_year = datetime.now().year
    data["building_age"] = current_year - (data["completion_year"] + 1911)

    return data
```

### 7.2 Stacking Ensemble 模板

```python
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
import xgboost as xgb
import lightgbm as lgb
import catboost as cb
import numpy as np

class StackingEnsemble:
    def __init__(self, n_folds=5):
        self.n_folds = n_folds
        self.base_models = {}
        self.meta_learner = Ridge(alpha=1.0)

    def fit(self, X, y):
        # Step 1: OOF 預測
        oof_preds = np.zeros((len(X), 3))
        kfold = KFold(n_splits=self.n_folds, shuffle=True, random_state=42)

        for fold_idx, (train_idx, val_idx) in enumerate(kfold.split(X)):
            X_train, X_val = X[train_idx], X[val_idx]
            y_train, y_val = y[train_idx], y[val_idx]

            # XGBoost
            xgb_model = xgb.XGBRegressor(...)
            xgb_model.fit(X_train, y_train, eval_set=[(X_val, y_val)])
            oof_preds[val_idx, 0] = xgb_model.predict(X_val)

            # LightGBM
            lgb_model = lgb.LGBMRegressor(...)
            lgb_model.fit(X_train, y_train, eval_set=[(X_val, y_val)])
            oof_preds[val_idx, 1] = lgb_model.predict(X_val)

            # CatBoost
            cb_model = cb.CatBoostRegressor(...)
            cb_model.fit(X_train, y_train, eval_set=(X_val, y_val))
            oof_preds[val_idx, 2] = cb_model.predict(X_val)

        # Step 2: 訓練元學習器
        self.meta_learner.fit(oof_preds, y)

        # Step 3: 全資料重訓基礎模型
        self.base_models["xgb"] = xgb.XGBRegressor(...).fit(X, y)
        self.base_models["lgb"] = lgb.LGBMRegressor(...).fit(X, y)
        self.base_models["cb"] = cb.CatBoostRegressor(...).fit(X, y)

        return self

    def predict(self, X):
        base_preds = np.column_stack([
            self.base_models["xgb"].predict(X),
            self.base_models["lgb"].predict(X),
            self.base_models["cb"].predict(X),
        ])
        return self.meta_learner.predict(base_preds)
```

### 7.3 Multi-Scope Estimator 模板

```python
import numpy as np
from scipy import stats

class MultiScopeEstimator:
    def __init__(self, transaction_df):
        self.df = transaction_df
        self._build_indexes()

    def estimate(self, target: dict, scope: str):
        # 1. 篩選候選交易
        candidates = self._filter_by_scope(target, scope)
        if len(candidates) < 2:
            return None

        # 2. 計算核權重
        weights = self._compute_kernel_weights(target, candidates)

        # 3. 點估計
        prices = candidates["price_per_ping"].values
        point = np.average(prices, weights=weights)

        # 4. 置信區間
        n_eff = self._kish_effective_n(weights)
        if n_eff >= 15:
            ci = self._bootstrap_ci(prices, weights)
        else:
            ci = self._t_distribution_ci(prices, weights, n_eff)

        return {
            "point_estimate": point,
            "confidence_interval": ci,
            "n_effective": n_eff,
            "quality_grade": self._quality_grade(n_eff),
        }

    def _compute_kernel_weights(self, target, candidates):
        weights = np.ones(len(candidates))

        # 面積核
        h = 10.0
        delta = candidates["area_ping"] - target["area_ping"]
        weights *= np.exp(-(delta ** 2) / (2 * h ** 2))

        # 屋齡核
        h = 10.0
        delta = candidates["building_age"] - target["building_age"]
        weights *= np.exp(-(delta ** 2) / (2 * h ** 2))

        # 時間衰減
        half_life = 365
        days_ago = (pd.Timestamp.now() - candidates["transaction_date"]).dt.days
        weights *= np.exp(-0.693 * days_ago / half_life)

        return weights / weights.sum()

    @staticmethod
    def _kish_effective_n(weights):
        return weights.sum() ** 2 / (weights ** 2).sum()

    def _bootstrap_ci(self, prices, weights, alpha=0.10, n_boot=2000):
        w_norm = weights / weights.sum()
        boot_means = []
        for _ in range(n_boot):
            idx = np.random.choice(len(prices), size=len(prices), replace=True, p=w_norm)
            boot_means.append(np.average(prices[idx], weights=w_norm[idx]))
        return (np.percentile(boot_means, alpha/2*100),
                np.percentile(boot_means, (1-alpha/2)*100))

    def _t_distribution_ci(self, prices, weights, n_eff, alpha=0.10):
        point = np.average(prices, weights=weights)
        w_std = np.sqrt(np.average((prices - point)**2, weights=weights))
        se = w_std / np.sqrt(n_eff)
        t_crit = stats.t.ppf(1 - alpha/2, df=max(n_eff-1, 1))
        return (point - t_crit * se, point + t_crit * se)
```

### 7.4 排名引擎模板

```python
from dataclasses import dataclass
from typing import Optional, List
import numpy as np

@dataclass
class RankingResult:
    listing_id: str
    asking_price: float
    predicted_price: float
    price_diff_pct: float
    composite_score: float
    consistency_score: float
    is_inconsistent: bool
    rank: int

class RankingEngine:
    WEIGHTS = {
        "ml_ensemble": 0.25,
        "community": 0.20,
        "radius_100m": 0.15,
        "radius_300m": 0.15,
        "radius_500m": 0.10,
        "road_section": 0.15,
    }

    def compute_ranking(self, listings: List[dict], predictions: dict) -> List[RankingResult]:
        results = []

        for listing in listings:
            lid = listing["id"]
            asking = listing["price_total"]

            # 收集各模式預測
            pcts = {}
            for scope, weight in self.WEIGHTS.items():
                pred = predictions.get(scope, {}).get(lid)
                if pred:
                    pct = (asking - pred) / pred * 100
                    pcts[scope] = pct

            if not pcts:
                continue

            # 計算綜合分數
            composite = self._weighted_average(pcts)

            # 計算一致性
            consistency, is_inconsistent = self._consistency_check(pcts)

            results.append(RankingResult(
                listing_id=lid,
                asking_price=asking,
                predicted_price=np.mean(list(predictions.values())),
                price_diff_pct=composite,
                composite_score=composite,
                consistency_score=consistency,
                is_inconsistent=is_inconsistent,
                rank=0,
            ))

        # 排序 (差價百分比越低越好)
        results.sort(key=lambda x: x.composite_score)
        for i, r in enumerate(results):
            r.rank = i + 1

        return results

    def _weighted_average(self, pcts: dict) -> float:
        total_w = sum(self.WEIGHTS[k] for k in pcts)
        return sum(pcts[k] * self.WEIGHTS[k] for k in pcts) / total_w

    def _consistency_check(self, pcts: dict) -> tuple:
        if len(pcts) < 2:
            return 0.0, False
        std = np.std(list(pcts.values()))
        return std, std > 15.0
```

---

## 八、注意事項與最佳實踐

### 8.1 時間洩露防護

```python
"""
時間洩露是房地產ML最常見的錯誤！

❌ 錯誤做法:
- 用所有歷史數據計算特徵
- 用未來交易訓練模型
- Market momentum 用測試集時間範圍的數據

✅ 正確做法:
- Walk-forward validation
- 特徵只用「截至預測時點」的歷史數據
- OOF 預測用 TimeSeriesSplit (而非 KFold)
"""

# Walk-forward 驗證範例
def walk_forward_cv(df, train_months=24, test_months=3):
    df = df.sort_values("transaction_date")

    for end_idx in range(train_months, len(df), test_months):
        train = df.iloc[:end_idx]
        test = df.iloc[end_idx:end_idx + test_months]

        # 重新擬合特徵工程 (只用 train 數據)
        feature_engine.fit(train)

        # 訓練模型
        model.fit(train)

        # 預測
        predictions = model.predict(test)
```

### 8.2 領域知識嵌入

```python
"""
台灣房地產特有規則：

1. 價格計算：
   - 總價包含車位
   - 使用「萬/坪」單位
   - 不要扣除車位單獨計算

2. 樓層偏好：
   - 4樓忌諱 (諧音「死」)
   - 頂樓加價/減價取決於建物類型
   - 一樓店面價格完全不同

3. 特殊交易過濾：
   - 親友交易價格失真
   - 法拍價格偏低
   - 必須在建模前排除

4. 季節性：
   - 農曆7月鬼月交易量低
   - 年底/年初交易活躍

5. 政策影響：
   - 房地合一稅
   - 打房政策
   - 利率變動
"""
```

### 8.3 可擴展性設計

```python
"""
模組化架構：

data_collection/
    scraper/          # 591爬蟲
    lvr_filter.py     # 實價登錄過濾

ml/
    config/           # 配置文件
    ensemble/         # 集成模型
    bayesian/         # 貝葉斯系統
    spatial/          # 空間特徵
    investment/       # 投資分析

app/
    services/         # 業務邏輯
    callbacks/        # UI回調
    assets/           # 靜態資源

擴展新城市：
1. 添加城市代碼和區域代碼
2. 下載該城市的實價登錄數據
3. 調整 LvrFilter (如有城市特定規則)
4. 重新訓練模型

擴展新特徵：
1. 在 feature_engine.py 添加特徵計算
2. 在 config 添加特徵配置
3. 驗證無時間洩露
4. 測試特徵重要性
"""
```

### 8.4 常見錯誤和解決方案

```python
"""
1. LvrFilter 移除 0 筆記錄
   原因：備註欄位名稱不匹配
   解決：檢查 "備註" vs "notes" 欄位名

2. 價格預測偏差大
   原因：特殊交易未過濾
   解決：確保 LvrFilter 在預處理第一步

3. 社區模式/半徑模式返回 0 筆
   原因：缺少地理座標或社區名稱
   解決：先執行 detail backfill 或地址推論

4. 模型一致性分數低
   原因：數據不足或物件特殊
   解決：使用更多預測模式，標記需人工審查

5. 時序CV效能比隨機CV差
   原因：時序CV更真實，隨機CV有洩露
   解決：這是正常的！使用時序CV的指標
"""
```

---

## 附錄：參考資源

1. **PTT home-sale 版 ceca 文章** - 投資哲學來源
2. **內政部實價登錄** - https://plvr.land.moi.gov.tw/
3. **591房屋** - https://www.591.com.tw/
4. **Nadaraya-Watson 原始論文** - Nadaraya (1964), Watson (1964)
5. **Abramson 自適應帶寬** - Abramson (1982)
6. **房地合一稅2.0** - 財政部稅務入口網

---

*文件生成時間：2026-02-06*
*專案版本：v1.0.4*
