# 代碼模板參考

> 本文件包含 PROJECT_KNOWLEDGE_BASE.md 中提取的完整代碼模板。
> 這些模板為快速實作提供參考，詳細說明請參見主文件的對應章節。

---

## 文件關聯 (Document References)

| 類型 | 檔案 | 說明 |
|-----|------|------|
| **主文件** | [PROJECT_KNOWLEDGE_BASE.md](./PROJECT_KNOWLEDGE_BASE.md) | 完整系統規格與設計說明 |
| **相關檔案** | [FROZEN_FEATURES.md](./FROZEN_FEATURES.md) | 凍結功能規格 |

### 章節對應表

| 本文件模板 | 主文件詳細說明 | 依賴章節 |
|-----------|---------------|---------|
| 1. 數據處理模板 | Section 2 數據收集系統 | 2.1-2.3 |
| 2. ML模型模板 | Section 3.1 Stacking Ensemble | 3.2 特徵工程 |
| 3. 估計器模板 | Section 3.3 多範圍估計器 | 3.3-3.4 貝葉斯系統 |
| 4. 貝葉斯系統模板 | Section 3.4 貝葉斯系統 | 3.3.4 融合 |
| 5. 排名系統模板 | Section 5 排名系統 | 5.2 預測模式權重 |
| 6. 驗證工具模板 | Section 8 注意事項 | 8.1 時間洩露防護 |
| 7. 配置模板 | Section 2.1, 6.2 | 全系統配置 |
| 8. 資料庫Schema模板 | Section 2.1 | 數據存儲設計 |
| 9. 投資分析模板 | Section 4 投資分析系統 | 4.1-4.4 |

### 同步版本表

| 模板章節 | PKB對應章節 | 最後同步 |
|---------|------------|----------|
| 1.4 AddressResolver | 2.1.B | v1.2.0 |
| 1.5 LvrFilter | 2.2.5 | v1.2.0 |
| 1.6 Listing591Filter | 2.3.2 | v1.2.0 |
| 1.7 derive_original_construction_year | 2.2.6 | v1.2.0 |
| 1.8 urgency_bucket | 2.1.4 | v1.2.0 |
| 3.3 MLEnhancedMultiScopeEstimator | 3.3.2 | v1.2.0 |
| 3.4 SpatialKrigingEstimator | 3.3.3 | v1.2.0 |
| 3.5 TemporallyAwareKernel | 3.3.5 | v1.2.0 |
| 5.3 UnifiedPredictionEngine | 5.2 | v1.2.0 |
| 5.4 IntegratedRankingEngine | 5.2.1 | v1.2.0 |
| 5.5 InconsistencyDetection | 5.4 | v1.2.0 |
| 5.6 RankingDataModel | 5.5.1 | v1.2.0 |
| 9.1 ListingUrgencyTier | 4.1.2 | v1.2.0 |
| 9.2 LocalMarketTrend | 4.1.2 | v1.2.0 |
| 9.3 TrendAdjustedRanking | 4.4 | v1.2.0 |

### 修改注意事項

> **同步更新要求**：修改本檔案的模板時，請確認：
> 1. 主文件對應章節的邏輯說明是否需要同步更新
> 2. 閾值參數是否與 Section 7.5 一致
> 3. 資料結構是否與 Section 5.6 核心資料模型一致

---

## 1. 數據處理模板

### 1.1 數據載入模板

**對應章節**: Section 2.2 實價登錄處理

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

    # 8. 屋齡計算 (使用 original_construction_year)
    data["building_age"] = data["transaction_date"].dt.year - data["original_construction_year"]

    return data
```

### 1.2 社區名稱匹配器 (CommunityNameMatcher)

**對應章節**: Section 2.1.A

```python
from rapidfuzz import fuzz
from dataclasses import dataclass

@dataclass
class MatchResult:
    matched_name: str
    confidence: float
    validation_status: str  # auto_matched, needs_review, no_match

class CommunityNameMatcher:
    """社區名稱模糊匹配系統"""

    SIMILARITY_WEIGHTS = {
        "jaro_winkler": 0.3,
        "token_set_ratio": 0.3,
        "partial_ratio": 0.2,
        "phonetic_match": 0.2,
    }

    AUTO_MATCH_THRESHOLD = 0.85
    REVIEW_THRESHOLD = 0.70

    def match(self, query_name: str, candidates: list, district: str) -> MatchResult:
        blocked = self._block_by_district_and_prefix(query_name, candidates, district)
        scores = [(c, self._weighted_similarity(query_name, c)) for c in blocked]
        scores.sort(key=lambda x: x[1], reverse=True)

        if scores and scores[0][1] >= self.AUTO_MATCH_THRESHOLD:
            return MatchResult(scores[0][0], scores[0][1], "auto_matched")
        elif scores and scores[0][1] >= self.REVIEW_THRESHOLD:
            return MatchResult(scores[0][0], scores[0][1], "needs_review")
        return MatchResult(None, 0.0, "no_match")

    def _weighted_similarity(self, a: str, b: str) -> float:
        jw = fuzz.jaro_winkler_similarity(a, b)
        tsr = fuzz.token_set_ratio(a, b) / 100
        pr = fuzz.partial_ratio(a, b) / 100
        return jw * 0.3 + tsr * 0.3 + pr * 0.2 + 0.5 * 0.2  # phonetic placeholder
```

### 1.3 物業指紋生成器 (PropertyFingerprintGenerator)

**對應章節**: Section 2.1.3

```python
import hashlib
import re
from dataclasses import dataclass

@dataclass
class PropertyFingerprint:
    strong_hash: str   # Tier 1: 精確匹配
    medium_hash: str   # Tier 2: 允許樓層誤差
    weak_hash: str     # Tier 3: 允許面積誤差
    normalized_address: str
    confidence: float

class PropertyFingerprintGenerator:
    """多層次物業指紋生成器"""

    def generate(self, listing: dict) -> PropertyFingerprint:
        addr = self._normalize_address(listing.get("address", ""))
        area = round(listing.get("area_ping", 0), 0)
        area_fuzzy = round(listing.get("area_ping", 0) / 5) * 5
        floor = listing.get("floor") or 0
        total_floors = listing.get("total_floors") or 0
        rooms = listing.get("rooms") or 0
        community = listing.get("community", "")

        strong = self._hash(f"{addr}|{area}|{floor}|{total_floors}|{rooms}|{community}")
        medium = self._hash(f"{addr}|{area}|{floor // 3}|{total_floors}|{rooms}")
        weak = self._hash(f"{addr}|{area_fuzzy}|{total_floors}|{rooms}")

        return PropertyFingerprint(strong, medium, weak, addr, self._compute_confidence(listing))

    def _hash(self, text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]

    def _normalize_address(self, address: str) -> str:
        address = re.sub(r'[一二三四五六七八九十]+樓', '', address)
        address = re.sub(r'\s+', '', address)
        return address.lower().strip()

    def _compute_confidence(self, listing: dict) -> float:
        score = 1.0
        if not listing.get("community"): score -= 0.1
        if not listing.get("floor"): score -= 0.15
        if not listing.get("address") or len(listing.get("address", "")) < 10: score -= 0.2
        if not listing.get("area_ping"): score -= 0.2
        return max(score, 0.3)
```

### 1.4 地址補全系統 (AddressResolver)

**對應章節**: Section 2.1.B
**依賴**: Section 1.2 CommunityNameMatcher

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class AddressResult:
    address: Optional[str]
    confidence: float
    strategy: str
    status: str = "resolved"

class AddressResolver:
    """
    多層次地址解析與補全系統

    策略優先順序：
    1. community_lookup - 從社區名稱查實價登錄
    2. geocode_reverse - 地理編碼反推
    3. road_segment_match - 路段模糊匹配
    4. nearby_transaction - 鄰近交易推論
    """

    RESOLUTION_STRATEGIES = [
        "community_lookup",
        "geocode_reverse",
        "road_segment_match",
        "nearby_transaction",
    ]

    def __init__(self, community_repo=None):
        self.community_repo = community_repo

    def resolve_address(self, listing: dict) -> AddressResult:
        """
        多策略地址解析

        驗證：
        - 交叉驗證：至少2種策略結果一致
        - 信心分數：根據匹配程度 0.0-1.0
        - 若信心 < 0.7，標記為 "needs_manual_review"
        """
        results = []

        for strategy in self.RESOLUTION_STRATEGIES:
            result = self._apply_strategy(strategy, listing)
            if result and result.confidence > 0.5:
                results.append(result)

        return self._cross_validate_and_select(results)

    def _apply_strategy(self, strategy: str, listing: dict) -> Optional[AddressResult]:
        """執行單一策略"""
        if strategy == "community_lookup":
            return self._resolve_by_community(listing)
        elif strategy == "geocode_reverse":
            return self._resolve_by_geocode(listing)
        elif strategy == "road_segment_match":
            return self._resolve_by_road_match(listing)
        elif strategy == "nearby_transaction":
            return self._resolve_by_nearby(listing)
        return None

    def _resolve_by_community(self, listing: dict) -> Optional[AddressResult]:
        """從社區名稱查詢完整地址"""
        community_name = listing.get("community")
        if not community_name or not self.community_repo:
            return None

        community = self.community_repo.find_by_name(community_name)
        if community and community.sample_address:
            return AddressResult(
                address=community.sample_address,
                confidence=0.85,
                strategy="community_lookup"
            )
        return None

    def _resolve_by_geocode(self, listing: dict) -> Optional[AddressResult]:
        """從經緯度反向地理編碼"""
        lat, lon = listing.get("lat"), listing.get("lon")
        if not lat or not lon:
            return None
        # 實作地理編碼邏輯
        return None

    def _resolve_by_road_match(self, listing: dict) -> Optional[AddressResult]:
        """路段模糊匹配"""
        # 實作路段匹配邏輯
        return None

    def _resolve_by_nearby(self, listing: dict) -> Optional[AddressResult]:
        """從鄰近交易推論"""
        # 實作鄰近推論邏輯
        return None

    def _cross_validate_and_select(self, results: list) -> AddressResult:
        """交叉驗證多策略結果"""
        if not results:
            return AddressResult(
                address=None,
                confidence=0.0,
                strategy="none",
                status="no_resolution"
            )

        if len(results) >= 2:
            if self._addresses_match(results[0].address, results[1].address):
                return AddressResult(
                    address=results[0].address,
                    confidence=min(results[0].confidence + 0.1, 1.0),
                    strategy="cross_validated"
                )

        best = max(results, key=lambda r: r.confidence)
        if best.confidence < 0.7:
            best.status = "needs_manual_review"
        return best

    def _addresses_match(self, addr1: str, addr2: str) -> bool:
        """檢查兩個地址是否匹配"""
        if not addr1 or not addr2:
            return False
        # 簡化比較
        return addr1.replace(" ", "") == addr2.replace(" ", "")
```

### 1.5 特殊交易過濾器 (LvrFilter)

**對應章節**: Section 2.2.5
**依賴**: 無

```python
import pandas as pd

class LvrFilter:
    """
    過濾不反映真實市場價格的特殊交易

    排除類型:
    - 親友交易 (親友、親屬、配偶)
    - 員工交易 (員工、職工)
    - 共有人交易 (共有人)
    - 法拍/急售 (法拍、急售、銀行)
    - 政府交易 (政府、公有)

    適用：政府實價登錄歷年交易資料
    不適用：591 房屋廣告資料
    """

    EXCLUDE_KEYWORDS = [
        "親友", "親屬", "配偶", "二親等",
        "員工", "職工",
        "共有人",
        "法拍", "急售",
        "政府", "公有",
    ]

    def apply_all_filters(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        應用所有過濾器

        預期移除比例: 0.5% - 3%
        如果移除比例 < 0.5%，警告檢查備註欄位
        """
        if "notes" not in df.columns and "備註" not in df.columns:
            return df

        notes_col = "notes" if "notes" in df.columns else "備註"
        original_count = len(df)

        mask = ~df[notes_col].str.contains(
            "|".join(self.EXCLUDE_KEYWORDS),
            na=False, case=False
        )
        filtered_df = df[mask]

        removed_count = original_count - len(filtered_df)
        removed_pct = removed_count / original_count * 100 if original_count > 0 else 0

        if removed_pct < 0.5:
            print(f"警告：僅移除 {removed_pct:.2f}% 記錄，請檢查備註欄位名稱")

        return filtered_df
```

### 1.6 591廣告過濾器 (Listing591Filter)

**對應章節**: Section 2.3.2
**依賴**: 無

```python
class Listing591Filter:
    """
    591廣告預測前過濾器

    注意：此過濾器用於591廣告，非實價登錄資料
    """

    EXCLUDE_CRITERIA = {
        "top_floor": True,           # 排除頂樓（價格行為特殊）
        "industrial_only": True,     # 排除純工業用
        "commercial_only": True,     # 排除純商業用
    }

    MARK_FOR_SPECIAL = {
        "ground_floor": True,        # 標記一樓（需特殊處理）
        "mixed_commercial": True,    # 標記住商用（視配置決定）
    }

    def filter(self, listing: dict) -> dict:
        """
        返回過濾結果與標記

        Returns:
            {"action": "exclude"|"mark"|"include", "reason"|"flag": str}
        """
        if listing.get("is_top_floor"):
            return {"action": "exclude", "reason": "top_floor"}
        if listing.get("usage") == "工業用":
            return {"action": "exclude", "reason": "industrial"}
        if listing.get("usage") == "商業用":
            return {"action": "exclude", "reason": "commercial"}
        if listing.get("floor") == 1:
            return {"action": "mark", "flag": "ground_floor"}
        return {"action": "include"}

    def filter_batch(self, listings: list) -> tuple:
        """
        批次過濾

        Returns:
            (included_listings, excluded_listings, marked_listings)
        """
        included, excluded, marked = [], [], []
        for listing in listings:
            result = self.filter(listing)
            if result["action"] == "exclude":
                excluded.append((listing, result["reason"]))
            elif result["action"] == "mark":
                marked.append((listing, result["flag"]))
                included.append(listing)
            else:
                included.append(listing)
        return included, excluded, marked
```

### 1.7 原始建造年份推導

**對應章節**: Section 2.2.6
**依賴**: 無

```python
import pandas as pd

def derive_original_construction_year(df: pd.DataFrame) -> pd.DataFrame:
    """
    在ETL階段推導並儲存原始建造年份

    問題範例:
    - 實價登錄: 2020/01/01, 屋齡=20年
    - 使用者查詢時間: 2025/01/01
    - 錯誤做法: 直接使用 20年 作為屋齡
    - 正確做法: 推導 original_construction_year = 2020 - 20 = 2000
    - 預測時屋齡: 2025 - 2000 = 25年

    優先順序:
    1. 使用明確的 completion_date（建築完成年月）
    2. 從 transaction_year - building_age_at_transaction 計算

    儲存欄位:
    - original_construction_year: 西元年（整數）
    - construction_year_source: 'explicit' 或 'derived'
    """
    df = df.copy()

    # 初始化欄位
    df["original_construction_year"] = None
    df["construction_year_source"] = None

    # 方法1: 從建築完成年月直接取得
    if "completion_date" in df.columns:
        explicit_mask = df["completion_date"].notna()
        df.loc[explicit_mask, "original_construction_year"] = (
            df.loc[explicit_mask, "completion_date"].dt.year
        )
        df.loc[explicit_mask, "construction_year_source"] = "explicit"

    # 方法2: 從交易日期和屋齡推算
    derived_mask = df["original_construction_year"].isna()
    if derived_mask.any() and "building_age" in df.columns:
        transaction_year = df.loc[derived_mask, "transaction_date"].dt.year
        age_at_transaction = df.loc[derived_mask, "building_age"]
        df.loc[derived_mask, "original_construction_year"] = (
            transaction_year - age_at_transaction
        )
        df.loc[derived_mask, "construction_year_source"] = "derived"

    return df


def calculate_age_at_prediction(original_construction_year: int, prediction_date) -> int:
    """
    計算預測時的屋齡

    訓練時: 使用交易年份
    預測時: 使用預測年份
    """
    return prediction_date.year - original_construction_year
```

### 1.8 急迫度分類

**對應章節**: Section 2.1.4
**依賴**: Section 9.1 ListingUrgencyTier

```python
def urgency_bucket(true_listing_age_days: int) -> int:
    """
    數值版本 - 用於排序和比較（非房價預測ML特徵！）

    注意：此值不用於房價預測模型訓練！
    僅用於：
    1. UI 排序顯示
    2. 投資分析層的議價策略建議
    3. 排名系統的加權因子

    數值意義：數字越大代表越滯銷
    0 = 新上架 (<7天) - FRESH
    1 = 正常 (7-30天) - NORMAL
    2 = 開始著急 (30-60天) - AGING
    3 = 急售 (60-90天) - STALE
    4 = 非常急 (90+天) - VERY_STALE
    """
    if true_listing_age_days < 7:
        return 0
    elif true_listing_age_days < 30:
        return 1
    elif true_listing_age_days < 60:
        return 2
    elif true_listing_age_days < 90:
        return 3
    else:
        return 4


def urgency_to_label(bucket: int) -> str:
    """將急迫度數值轉換為標籤"""
    labels = {
        0: "新鮮",
        1: "一般",
        2: "滯銷中",
        3: "長期滯銷",
        4: "超長期滯銷",
    }
    return labels.get(bucket, "未知")
```

---

## 2. ML模型模板

### 2.1 Stacking Ensemble 模板

**對應章節**: Section 3.1 Stacking Ensemble 架構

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
        oof_preds = np.zeros((len(X), 3))
        kfold = KFold(n_splits=self.n_folds, shuffle=True, random_state=42)

        for fold_idx, (train_idx, val_idx) in enumerate(kfold.split(X)):
            X_train, X_val = X[train_idx], X[val_idx]
            y_train, y_val = y[train_idx], y[val_idx]

            # 基礎模型訓練
            xgb_model = xgb.XGBRegressor(n_estimators=100, learning_rate=0.1)
            xgb_model.fit(X_train, y_train, eval_set=[(X_val, y_val)], verbose=False)
            oof_preds[val_idx, 0] = xgb_model.predict(X_val)

            lgb_model = lgb.LGBMRegressor(n_estimators=100, learning_rate=0.1)
            lgb_model.fit(X_train, y_train, eval_set=[(X_val, y_val)])
            oof_preds[val_idx, 1] = lgb_model.predict(X_val)

            cb_model = cb.CatBoostRegressor(iterations=100, learning_rate=0.1, verbose=False)
            cb_model.fit(X_train, y_train, eval_set=(X_val, y_val))
            oof_preds[val_idx, 2] = cb_model.predict(X_val)

        self.meta_learner.fit(oof_preds, y)
        self.base_models["xgb"] = xgb.XGBRegressor().fit(X, y)
        self.base_models["lgb"] = lgb.LGBMRegressor().fit(X, y)
        self.base_models["cb"] = cb.CatBoostRegressor(verbose=False).fit(X, y)
        return self

    def predict(self, X):
        base_preds = np.column_stack([
            self.base_models["xgb"].predict(X),
            self.base_models["lgb"].predict(X),
            self.base_models["cb"].predict(X),
        ])
        return self.meta_learner.predict(base_preds)
```

### 2.2 Purged TimeSeriesSplit 模板

**對應章節**: Section 3.1.2

```python
import numpy as np
import pandas as pd

class PurgedTimeSeriesSplit:
    """帶有 purging 和 embargoing 的時序分割"""

    def __init__(self, n_splits=5, purge_days=30, embargo_days=7):
        self.n_splits = n_splits
        self.purge_days = purge_days
        self.embargo_days = embargo_days

    def split(self, X, y=None, dates=None, property_ids=None):
        n_samples = len(X)
        sorted_idx = np.argsort(dates)
        fold_size = n_samples // (self.n_splits + 1)

        for fold in range(self.n_splits):
            test_start = (fold + 1) * fold_size
            test_end = (fold + 2) * fold_size if fold < self.n_splits - 1 else n_samples
            test_idx = sorted_idx[test_start:test_end]

            earliest_test_date = dates[test_idx].min()
            purge_cutoff = earliest_test_date - pd.Timedelta(days=self.purge_days)
            train_mask = dates[sorted_idx[:test_start]] < purge_cutoff
            train_idx = sorted_idx[:test_start][train_mask]

            if property_ids is not None:
                test_properties = set(property_ids[test_idx])
                train_mask = ~np.isin(property_ids[train_idx], list(test_properties))
                train_idx = train_idx[train_mask]

            yield train_idx, test_idx
```

### 2.3 CatBoost 不確定性估計模板

**對應章節**: Section 3.1.4

```python
from catboost import CatBoostRegressor
import numpy as np

class CatBoostWithUncertainty:
    """使用 CatBoost 內建不確定性估計"""

    def __init__(self, method="rmse_uncertainty"):
        self.method = method
        if method == "rmse_uncertainty":
            self.model = CatBoostRegressor(loss_function="RMSEWithUncertainty", verbose=False)
        else:
            self.model = CatBoostRegressor(loss_function="RMSE", posterior_sampling=True, verbose=False)

    def fit(self, X, y, eval_set=None):
        self.model.fit(X, y, eval_set=eval_set)
        return self

    def predict_with_uncertainty(self, X):
        if self.method == "rmse_uncertainty":
            preds = self.model.predict(X)
            return {"mean": preds[:, 0], "variance": preds[:, 1], "std": np.sqrt(preds[:, 1])}
        else:
            virtual = self.model.virtual_ensembles_predict(X, prediction_type="TotalUncertainty")
            return {"mean": virtual[:, 0], "knowledge_uncertainty": virtual[:, 1], "data_uncertainty": virtual[:, 2]}
```

### 2.4 特徵工程函數

**對應章節**: Section 3.2.1, 3.2.2
**依賴**: Section 1.7 derive_original_construction_year

```python
import numpy as np
import pandas as pd

# 台灣市場標準屋齡分類
AGE_CATEGORIES = {
    "new": (0, 10),           # 新屋
    "slightly_old": (11, 20), # 新古屋
    "old": (21, 30),          # 老屋
    "very_old": (31, 40),     # 老舊
    "aged": (41, 50),         # 高齡
    "ancient": (51, float('inf'))  # 超高齡
}

def compute_age_features(df: pd.DataFrame, prediction_date) -> dict:
    """
    計算屋齡特徵

    重要：使用 original_construction_year，非交易時屋齡！
    - 訓練時: age = transaction_date.year - original_construction_year
    - 預測時: age = prediction_date.year - original_construction_year
    """
    age = prediction_date.year - df["original_construction_year"]

    return {
        "building_age": age,
        "building_age_squared": age ** 2,
        "building_age_log": np.log1p(age),
        "is_new_building": (age <= 5).astype(int),
        "is_post_2003": (df["original_construction_year"] >= 2003).astype(int),
        "is_shin_gu_wu": ((age >= 10) & (age <= 20)).astype(int),
        "age_category": pd.cut(age, bins=[0, 10, 20, 30, 40, 50, 999],
                               labels=[0, 1, 2, 3, 4, 5]),
    }


def encode_community(df: pd.DataFrame, target_col: str = "price_per_ping") -> pd.DataFrame:
    """
    社區 Target Encoding（防止時間洩露版本）

    對每筆交易，只用該日期之前的同社區交易計算平均價
    """
    df = df.sort_values("transaction_date").copy()

    # 計算展開式 target mean
    community_means = df.groupby("community")[target_col].expanding().mean()
    community_means = community_means.shift(1)  # 排除當前交易

    # 交易數不足時使用區域平均
    community_counts = df.groupby("community").cumcount()

    # 計算區域歷史平均（需事先計算）
    district_means = df.groupby("district")[target_col].expanding().mean().shift(1)

    df["community_encoded"] = np.where(
        community_counts >= 5,
        community_means.values,
        district_means.values
    )

    return df
```

---

## 3. 估計器模板

### 3.1 Multi-Scope Estimator 模板

**對應章節**: Section 3.3 多範圍估計器

```python
import numpy as np
from scipy import stats

class MultiScopeEstimator:
    def __init__(self, transaction_df):
        self.df = transaction_df
        self._build_indexes()

    def estimate(self, target: dict, scope: str, prediction_date):
        candidates = self._filter_by_scope(target, scope)
        if len(candidates) < 2:
            return None

        weights = self._compute_kernel_weights(target, candidates, prediction_date)
        prices = candidates["price_per_ping"].values
        point = np.average(prices, weights=weights)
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
            "std": np.sqrt(np.average((prices - point)**2, weights=weights)),
        }

    def _compute_kernel_weights(self, target, candidates, prediction_date):
        weights = np.ones(len(candidates))
        # 面積核
        delta = candidates["area_ping"] - target["area_ping"]
        weights *= np.exp(-(delta ** 2) / (2 * 10.0 ** 2))
        # 屋齡核 (使用預測時屋齡)
        target_age = prediction_date.year - target["original_construction_year"]
        cand_ages = prediction_date.year - candidates["original_construction_year"]
        weights *= np.exp(-((cand_ages - target_age) ** 2) / (2 * 10.0 ** 2))
        # 時間衰減
        days_ago = (prediction_date - candidates["transaction_date"]).dt.days
        weights *= np.exp(-0.693 * days_ago / 365)
        return weights / weights.sum()

    @staticmethod
    def _kish_effective_n(weights):
        return weights.sum() ** 2 / (weights ** 2).sum()

    def _bootstrap_ci(self, prices, weights, alpha=0.10, n_boot=2000):
        w_norm = weights / weights.sum()
        boot_means = [np.average(np.random.choice(prices, size=len(prices), replace=True, p=w_norm), weights=w_norm)
                      for _ in range(n_boot)]
        return (np.percentile(boot_means, alpha/2*100), np.percentile(boot_means, (1-alpha/2)*100))

    def _t_distribution_ci(self, prices, weights, n_eff, alpha=0.10):
        point = np.average(prices, weights=weights)
        w_std = np.sqrt(np.average((prices - point)**2, weights=weights))
        se = w_std / np.sqrt(n_eff)
        t_crit = stats.t.ppf(1 - alpha/2, df=max(n_eff-1, 1))
        return (point - t_crit * se, point + t_crit * se)

    def _quality_grade(self, n_eff):
        if n_eff >= 30: return "A"
        elif n_eff >= 15: return "B"
        elif n_eff >= 5: return "C"
        return "D"
```

### 3.2 貝葉斯範圍融合模板

**對應章節**: Section 3.3.4

```python
import numpy as np

class BayesianScopeFusion:
    """多範圍預測的貝葉斯融合"""

    def fuse(self, scope_predictions: dict) -> dict:
        """
        scope_predictions = {
            "community": {"mean": 50.0, "std": 5.0, "n_eff": 12},
            "radius_100m": {"mean": 48.0, "std": 3.0, "n_eff": 25},
            ...
        }
        """
        precisions = {}
        weighted_means = {}

        for scope, pred in scope_predictions.items():
            if pred and pred.get("n_eff", 0) >= 3:
                precision = 1 / (pred["std"] ** 2)
                precisions[scope] = precision
                weighted_means[scope] = precision * pred["mean"]

        if not precisions:
            return {"fused_mean": 0, "fused_std": float("inf"), "scope_weights": {}}

        total_precision = sum(precisions.values())
        fused_mean = sum(weighted_means.values()) / total_precision
        fused_std = np.sqrt(1 / total_precision)

        return {
            "fused_mean": fused_mean,
            "fused_std": fused_std,
            "scope_weights": {s: p / total_precision for s, p in precisions.items()},
        }
```

### 3.3 ML增強估計器 (MLEnhancedMultiScopeEstimator)

**對應章節**: Section 3.3.2
**依賴**: Section 3.1 MultiScopeEstimator

```python
import numpy as np

class MLEnhancedMultiScopeEstimator:
    """
    結合ML預測與本地核回歸的多範圍估計器

    核心思想:
    1. 使用全域ML作為先驗均值（捕捉全域特徵關係）
    2. 計算本地核加權殘差（捕捉本地特殊性）
    3. 應用貝葉斯更新調整預測

    公式:
    final_prediction = global_ml_prediction + local_residual_adjustment

    其中 local_residual_adjustment = Σ(w_i × (actual_i - ml_pred_i))
    w_i 為核權重
    """

    def __init__(self, ml_model, kernel_estimator):
        self.ml_model = ml_model
        self.kernel_estimator = kernel_estimator

    def predict(self, target: dict, candidates, prediction_date) -> dict:
        # 1. 全域ML預測
        ml_pred = self.ml_model.predict(target["features"].reshape(1, -1))[0]

        # 2. 計算本地殘差
        candidate_ml_preds = self.ml_model.predict(candidates["features"].values)
        residuals = candidates["price_per_ping"].values - candidate_ml_preds

        # 3. 核加權殘差調整
        weights = self.kernel_estimator._compute_kernel_weights(
            target, candidates, prediction_date
        )
        local_adjustment = np.average(residuals, weights=weights)

        # 4. 計算有效樣本量
        n_eff = self.kernel_estimator._kish_effective_n(weights)

        return {
            "prediction": ml_pred + local_adjustment,
            "ml_component": ml_pred,
            "local_adjustment": local_adjustment,
            "n_eff": n_eff,
            "weights": weights,
        }
```

### 3.4 空間Kriging估計器 (SpatialKrigingEstimator)

**對應章節**: Section 3.3.3
**依賴**: 無

```python
import numpy as np

class SpatialKrigingEstimator:
    """
    基於 Kriging 的空間估計器（用於半徑模式）

    優勢:
    - 捕捉空間自相關性（Tobler第一定律）
    - 提供原則性的不確定性估計（kriging variance）
    - 考慮變異函數結構（nugget, sill, range）

    適用場景:
    - 半徑模式（100m-500m）
    - 數據較密集區域
    """

    def __init__(self, variogram_model: str = "spherical"):
        self.variogram_model = variogram_model
        self.variogram_params = None

    def fit(self, coords, prices, transaction_dates, prediction_date):
        """擬合變異函數，考慮時間衰減"""
        # 時間衰減加權
        days_ago = (prediction_date - transaction_dates).dt.days
        time_weights = np.exp(-0.693 * days_ago / 365)

        # 計算經驗變異函數
        self.variogram_params = self._fit_variogram(
            coords, prices, weights=time_weights
        )

    def predict(self, target_coords) -> dict:
        """Kriging預測，返回均值和變異數"""
        if self.variogram_params is None:
            raise ValueError("Must call fit() before predict()")

        # 簡化的Kriging實作
        kriging_mean = self._compute_kriging_mean(target_coords)
        kriging_variance = self._compute_kriging_variance(target_coords)

        return {
            "mean": kriging_mean,
            "variance": kriging_variance,
            "std": np.sqrt(kriging_variance),
        }

    def _fit_variogram(self, coords, prices, weights):
        """擬合經驗變異函數"""
        # 簡化實作
        return {"nugget": 0.1, "sill": 1.0, "range": 500}

    def _compute_kriging_mean(self, target_coords):
        """計算Kriging均值"""
        return 0.0  # 佔位符

    def _compute_kriging_variance(self, target_coords):
        """計算Kriging變異數"""
        return 1.0  # 佔位符
```

### 3.5 時間感知核權重 (TemporallyAwareKernel)

**對應章節**: Section 3.3.5
**依賴**: 無

```python
import numpy as np
import pandas as pd
from datetime import datetime

# 核回歸帶寬配置
BANDWIDTH = {
    "area_ping": 10.0,
    "floor": 3.0,
    "rooms": 2.0,
}

class TemporallyAwareKernel:
    """
    時間感知的核權重計算

    考量三個時間維度:
    1. 交易新近度: prediction_date - transaction_date（數據多舊？）
    2. 預測時屋齡: prediction_date.year - original_construction_year
    3. 建造年代相似度: |candidate_construction_year - target_construction_year|

    重要: 使用 prediction_date 而非 datetime.now()!
    """

    def __init__(self, half_life_days: int = 365, age_bandwidth: float = 10.0, era_bandwidth: float = 10.0):
        self.half_life_days = half_life_days
        self.age_bandwidth = age_bandwidth
        self.era_bandwidth = era_bandwidth

    def compute_kernel_weights(
        self, target: dict, candidates: pd.DataFrame, prediction_date: datetime
    ) -> np.ndarray:
        """計算時間感知的核權重"""
        n = len(candidates)
        weights = np.ones(n)

        # 自適應帶寬縮放
        adapt_factor = max((n / 100) ** (-0.2), 0.5)

        # 1. 交易新近度衰減（指數）
        transaction_age_days = (prediction_date - candidates["transaction_date"]).dt.days
        recency_kernel = np.exp(-0.693 * transaction_age_days / self.half_life_days)
        weights *= recency_kernel

        # 2. 屋齡核（在預測時間點計算！非交易時間點）
        # 重要：使用 original_construction_year，非交易時屋齡
        target_age_at_pred = prediction_date.year - target["original_construction_year"]
        candidate_ages_at_pred = prediction_date.year - candidates["original_construction_year"]
        age_diff = candidate_ages_at_pred - target_age_at_pred
        age_kernel = np.exp(-(age_diff ** 2) / (2 * (self.age_bandwidth * adapt_factor) ** 2))
        weights *= age_kernel

        # 3. 建造年代核（相似年代建築可能有相似特性）
        era_diff = candidates["original_construction_year"] - target["original_construction_year"]
        era_kernel = np.exp(-(era_diff ** 2) / (2 * self.era_bandwidth ** 2))
        weights *= era_kernel

        # 4. 其他數值特徵的高斯核
        for feature in ["area_ping", "floor", "rooms"]:
            if feature in candidates.columns and feature in target:
                h = BANDWIDTH.get(feature, 5.0) * adapt_factor
                delta = candidates[feature] - target[feature]
                kernel = np.exp(-(delta ** 2) / (2 * h ** 2))
                weights *= kernel

        # 5. 類別特徵乘數
        if "has_elevator" in candidates.columns and "has_elevator" in target:
            elevator_match = (candidates["has_elevator"] == target["has_elevator"]).astype(float)
            weights *= np.where(elevator_match, 1.3, 1.0)

        if "parking_type" in candidates.columns and "parking_type" in target:
            parking_match = (candidates["parking_type"] == target["parking_type"]).astype(float)
            weights *= np.where(parking_match, 1.2, 1.0)

        # 歸一化
        return weights / weights.sum()
```

---

## 4. 貝葉斯系統模板

### 4.1 時間感知先驗模板

**對應章節**: Section 3.4.1

```python
import numpy as np
from sklearn.linear_model import LinearRegression

class TemporalBayesianEstimator:
    """時間感知的貝葉斯估計器"""

    def __init__(self, half_life_days=730):
        self.half_life_days = half_life_days
        self.district_growth_rates = {}

    def compute_district_growth_rates(self, transaction_df):
        for district in transaction_df["district"].unique():
            district_data = transaction_df[transaction_df["district"] == district]
            if len(district_data) < 20:
                self.district_growth_rates[district] = 0.03
                continue
            X = (district_data["transaction_date"] - district_data["transaction_date"].min()).dt.days.values.reshape(-1, 1)
            y = np.log(district_data["price_per_ping"].values)
            model = LinearRegression().fit(X, y)
            annual_rate = np.exp(model.coef_[0] * 365) - 1
            self.district_growth_rates[district] = np.clip(annual_rate, -0.10, 0.15)

    def compute_time_adjusted_prior(self, district, building_type, prediction_date, transaction_df):
        mask = (transaction_df["district"] == district) & (transaction_df["building_type"] == building_type)
        relevant = transaction_df[mask]
        if len(relevant) < 5:
            relevant = transaction_df[transaction_df["district"] == district]

        days_ago = (prediction_date - relevant["transaction_date"]).dt.days
        weights = np.exp(-0.693 * days_ago / self.half_life_days)
        weighted_mean = np.average(relevant["price_per_ping"], weights=weights)
        weighted_var = np.average((relevant["price_per_ping"] - weighted_mean) ** 2, weights=weights)

        median_date = relevant["transaction_date"].median()
        years_forward = (prediction_date - median_date).days / 365
        growth_rate = self.district_growth_rates.get(district, 0.03)
        time_adjusted_mean = weighted_mean * (1 + growth_rate) ** years_forward

        return {"prior_mean": time_adjusted_mean, "prior_std": np.sqrt(weighted_var), "growth_rate": growth_rate}
```

### 4.2 階層式先驗模板

**對應章節**: Section 3.4.2

```python
class HierarchicalPrior:
    """階層式先驗結構"""

    def __init__(self, shrinkage_strength=0.3):
        self.shrinkage = shrinkage_strength

    def compute_shrunk_prior(self, level_stats, parent_stats):
        local_n = level_stats["n"]
        adaptive_shrinkage = self.shrinkage * (1 / (1 + local_n / 20))
        shrunk_mean = (1 - adaptive_shrinkage) * level_stats["mean"] + adaptive_shrinkage * parent_stats["mean"]
        shrunk_var = (1 - adaptive_shrinkage) * level_stats["var"] + adaptive_shrinkage * parent_stats["var"]
        return {"mean": shrunk_mean, "var": shrunk_var}
```

---

## 5. 排名系統模板

### 5.1 排名引擎模板

**對應章節**: Section 5 排名系統

```python
from dataclasses import dataclass
from typing import List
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
        "ml_ensemble": 0.20, "community": 0.15, "radius_30m": 0.05,
        "radius_50m": 0.08, "radius_100m": 0.12, "radius_200m": 0.10,
        "radius_300m": 0.10, "radius_500m": 0.08, "road_section": 0.12,
    }

    def compute_ranking(self, listings: List[dict], predictions: dict) -> List[RankingResult]:
        results = []
        for listing in listings:
            lid = listing["id"]
            asking = listing["price_total"]
            pcts = {scope: (asking - predictions[scope][lid]) / predictions[scope][lid] * 100
                    for scope in self.WEIGHTS if scope in predictions and lid in predictions[scope]}
            if not pcts:
                continue
            composite = self._weighted_average(pcts)
            consistency, is_inconsistent = self._consistency_check(pcts)
            results.append(RankingResult(lid, asking, np.mean(list(predictions.values())),
                                         composite, composite, consistency, is_inconsistent, 0))
        results.sort(key=lambda x: x.composite_score)
        for i, r in enumerate(results):
            r.rank = i + 1
        return results

    def _weighted_average(self, pcts: dict) -> float:
        total_w = sum(self.WEIGHTS[k] for k in pcts if k in self.WEIGHTS)
        return sum(pcts[k] * self.WEIGHTS.get(k, 0) for k in pcts) / total_w if total_w > 0 else 0

    def _consistency_check(self, pcts: dict) -> tuple:
        if len(pcts) < 2:
            return 0.0, False
        std = np.std(list(pcts.values()))
        return std, std > 15.0
```

### 5.2 統一投資分數模板

**對應章節**: Section 5.6.0

```python
def compute_unified_investment_score(
    price_diff_pct: float,
    trend_value: float,
    urgency_score: float,
    consistency_score: float,
) -> float:
    """
    統一投資分數 - 綜合多維度的單一排名指標

    公式:
    unified_score = 0.50 × norm(price_diff) +
                    0.25 × norm(trend) +
                    0.15 × urgency_score +
                    0.10 × consistency_score
    """
    norm_price = max(0, min(100, 50 - price_diff_pct * 2))
    norm_trend = max(0, min(100, 50 + trend_value * 5))
    urgency = urgency_score * 100
    consistency = consistency_score * 100
    return 0.50 * norm_price + 0.25 * norm_trend + 0.15 * urgency + 0.10 * consistency
```

### 5.3 統一預測引擎 (UnifiedPredictionEngine)

**對應章節**: Section 5.2
**依賴**: Section 3.1, 3.2, 5.4

```python
from abc import ABC, abstractmethod
from typing import Protocol
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import numpy as np

class PredictionScope(Enum):
    ML_ENSEMBLE = "ml_ensemble"
    COMMUNITY = "community"
    RADIUS_30M = "radius_30m"
    RADIUS_50M = "radius_50m"
    RADIUS_100M = "radius_100m"
    RADIUS_200M = "radius_200m"
    RADIUS_300M = "radius_300m"
    RADIUS_500M = "radius_500m"
    ROAD_SECTION = "road_section"


# === 介面定義 (contracts.py) ===
class IPredictionStrategy(Protocol):
    """預測策略介面"""
    def predict(self, target: dict, date: datetime) -> "ScopePrediction":
        ...

class IFusionStrategy(Protocol):
    """融合策略介面"""
    def fuse(self, predictions: dict) -> "FusedPrediction":
        ...

class IRankingStrategy(Protocol):
    """排名策略介面"""
    def compute_score(self, diff_pct: float, quality: dict) -> float:
        ...


@dataclass
class ScopePrediction:
    """單一範圍的預測結果"""
    scope: str
    mean: float
    std: float
    n_eff: float
    metadata: dict = None


@dataclass
class FusedPrediction:
    """融合後的預測結果"""
    mean: float
    std: float
    weights: dict


@dataclass
class UnifiedPredictionResult:
    """統一預測結果"""
    fused: FusedPrediction
    scopes: dict  # dict[str, ScopePrediction]
    quality_grade: str  # A/B/C/D
    consistency_score: float
    prediction_date: datetime


# === 策略實作 (strategies/) ===
class MLEnsembleStrategy:
    """ML 集成預測策略"""
    def __init__(self, model):
        self.model = model

    def predict(self, target: dict, date: datetime) -> ScopePrediction:
        result = self.model.predict_with_details(target["features"])
        return ScopePrediction(
            scope="ML_ENSEMBLE",
            mean=result["ensemble"],
            std=self._estimate_std(result),
            n_eff=float("inf"),
            metadata={"model_agreement": result.get("model_agreement")}
        )

    def _estimate_std(self, result: dict) -> float:
        preds = [result.get("xgboost", 0), result.get("lightgbm", 0), result.get("catboost", 0)]
        return np.std(preds) if any(preds) else 10.0


class KernelRegressionStrategy:
    """核回歸預測策略"""
    def __init__(self, estimator, scope: PredictionScope):
        self.estimator = estimator
        self.scope = scope

    def predict(self, target: dict, date: datetime) -> ScopePrediction:
        result = self.estimator.estimate(target, self.scope.value, date)
        if not result or result.get("n_effective", 0) < 3:
            return None
        return ScopePrediction(
            scope=self.scope.name,
            mean=result["point_estimate"],
            std=result.get("std", 10),
            n_eff=result["n_effective"],
            metadata={"quality_grade": result.get("quality_grade")}
        )


class BayesianFusionStrategy:
    """貝葉斯融合策略 - 精度加權"""
    def fuse(self, predictions: dict) -> FusedPrediction:
        precisions = {}
        for scope, pred in predictions.items():
            if pred and pred.n_eff >= 3:
                precisions[scope] = 1 / (pred.std ** 2)

        if not precisions:
            first_pred = next(iter(predictions.values()))
            return FusedPrediction(mean=first_pred.mean, std=first_pred.std, weights={})

        total_precision = sum(precisions.values())
        fused_mean = sum(
            precisions[s] * predictions[s].mean
            for s in precisions
        ) / total_precision

        return FusedPrediction(
            mean=fused_mean,
            std=np.sqrt(1 / total_precision),
            weights={s: p / total_precision for s, p in precisions.items()},
        )


class ConfidenceAdjustedRankingStrategy:
    """信心度調整排名策略"""
    GRADE_FACTORS = {"A": 1.0, "B": 0.9, "C": 0.75, "D": 0.5}

    def compute_score(self, diff_pct: float, quality: dict) -> float:
        grade = quality.get("grade", "C")
        consistency = quality.get("consistency", 0.5)
        factor = self.GRADE_FACTORS.get(grade, 0.5) * (0.5 + 0.5 * consistency)
        return diff_pct * factor


# === 工廠 (factory.py) ===
class PredictionEngineFactory:
    """預測引擎工廠 - 根據配置組裝引擎"""

    @staticmethod
    def create_default(estimator, ml_model) -> "PredictionEngine":
        """創建預設配置的預測引擎"""
        strategies = [
            MLEnsembleStrategy(ml_model),
            KernelRegressionStrategy(estimator, PredictionScope.COMMUNITY),
            KernelRegressionStrategy(estimator, PredictionScope.RADIUS_30M),
            KernelRegressionStrategy(estimator, PredictionScope.RADIUS_50M),
            KernelRegressionStrategy(estimator, PredictionScope.RADIUS_100M),
            KernelRegressionStrategy(estimator, PredictionScope.RADIUS_200M),
            KernelRegressionStrategy(estimator, PredictionScope.RADIUS_300M),
            KernelRegressionStrategy(estimator, PredictionScope.RADIUS_500M),
            KernelRegressionStrategy(estimator, PredictionScope.ROAD_SECTION),
        ]
        fusion = BayesianFusionStrategy()
        ranking = ConfidenceAdjustedRankingStrategy()
        return PredictionEngine(strategies, fusion, ranking)

    @staticmethod
    def create_minimal(estimator, ml_model) -> "PredictionEngine":
        """創建最小配置（快速原型/測試用）"""
        strategies = [
            MLEnsembleStrategy(ml_model),
            KernelRegressionStrategy(estimator, PredictionScope.RADIUS_300M),
        ]
        return PredictionEngine(strategies, BayesianFusionStrategy(), ConfidenceAdjustedRankingStrategy())


# === 引擎核心 (engine.py) ===
@dataclass
class PredictionEngine:
    """
    預測引擎 - 組合策略執行預測

    職責：執行策略、收集結果、調用融合、計算品質
    """
    strategies: list
    fusion_strategy: IFusionStrategy
    ranking_strategy: IRankingStrategy

    def predict(self, target: dict, date: datetime) -> UnifiedPredictionResult:
        """執行預測"""
        scope_predictions = {}
        for strategy in self.strategies:
            result = strategy.predict(target, date)
            if result:
                scope_predictions[result.scope] = result

        fused = self.fusion_strategy.fuse(scope_predictions)
        quality = self._compute_quality_metrics(scope_predictions)

        return UnifiedPredictionResult(
            fused=fused,
            scopes=scope_predictions,
            quality_grade=quality["grade"],
            consistency_score=quality["consistency"],
            prediction_date=date,
        )

    def _compute_quality_metrics(self, scope_predictions: dict) -> dict:
        """計算預測品質指標"""
        means = [p.mean for p in scope_predictions.values()]
        n_effs = [p.n_eff for p in scope_predictions.values() if p.n_eff < float("inf")]

        if len(means) >= 2:
            cv = np.std(means) / np.mean(means)
            consistency = max(0, 1 - cv)
        else:
            consistency = 0.5

        avg_n_eff = np.mean(n_effs) if n_effs else 0

        if avg_n_eff >= 30 and consistency >= 0.85: grade = "A"
        elif avg_n_eff >= 15 and consistency >= 0.70: grade = "B"
        elif avg_n_eff >= 5 and consistency >= 0.50: grade = "C"
        else: grade = "D"

        return {"grade": grade, "consistency": consistency, "avg_n_eff": avg_n_eff}
```

### 5.4 整合排名引擎 (IntegratedRankingEngine)

**對應章節**: Section 5.2.1
**依賴**: Section 5.3 UnifiedPredictionEngine

```python
from datetime import datetime
from typing import List

class IntegratedRankingEngine:
    """
    整合貝葉斯融合的排名引擎

    改進點：
    1. 使用融合預測而非固定權重平均
    2. 利用 scope_weights 了解哪些範圍貢獻最多
    3. 信心度調整排名分數
    """

    def __init__(self, prediction_engine):
        self.predictor = prediction_engine

    def compute_rankings(
        self,
        listings: List[dict],
        prediction_date: datetime
    ) -> List[dict]:
        """
        計算貝葉斯融合驅動的排名

        Returns: 排序後的排名結果列表
        """
        results = []

        for listing in listings:
            pred = self.predictor.predict(
                target=listing,
                date=prediction_date
            )

            asking = listing["price_total"]
            diff_pct = (asking - pred.fused.mean) / pred.fused.mean * 100

            quality = {"grade": pred.quality_grade, "consistency": pred.consistency_score}
            adjusted_diff_pct = self.predictor.ranking_strategy.compute_score(diff_pct, quality)

            results.append({
                "listing_id": listing["id"],
                "asking_price": asking,
                "fused_prediction": pred.fused.mean,
                "fused_std": pred.fused.std,
                "diff_pct": diff_pct,
                "adjusted_diff_pct": adjusted_diff_pct,
                "quality_grade": pred.quality_grade,
                "consistency_score": pred.consistency_score,
                "scope_weights": pred.fused.weights,
                "is_inconsistent": pred.consistency_score < 0.70,
            })

        results.sort(key=lambda x: x["adjusted_diff_pct"])

        for i, r in enumerate(results):
            r["rank"] = i + 1

        return results
```

### 5.5 不一致性檢測系統

**對應章節**: Section 5.4
**依賴**: Section 7.3 SCOPE_WEIGHTS

```python
import numpy as np

# 不一致原因分類（用於向使用者解釋）
INCONSISTENCY_REASONS = {
    "high_local_variance": {
        "description": "本地價格差異大",
        "possible_causes": [
            "區域內物件差異大（新舊混合）",
            "近期有特殊交易（親友、法拍）",
            "捷運站或重大建設影響部分物件",
        ],
        "suggestion": "建議現場勘查確認實際狀況"
    },
    "scope_disagreement": {
        "description": "不同範圍預測差異大",
        "possible_causes": [
            "社區與周邊價格落差",
            "物件特殊（頂樓、一樓、特殊格局）",
            "數據不足導致某些模式不可靠",
        ],
        "suggestion": "參考多個模式，取較保守估計"
    },
    "ml_vs_local": {
        "description": "ML與本地統計差異大",
        "possible_causes": [
            "物件非典型（ML特徵匹配差）",
            "本地市場有特殊因素",
            "需更多本地數據確認",
        ],
        "suggestion": "優先信任本地數據，ML作為參考"
    },
    "low_data": {
        "description": "部分模式數據不足",
        "possible_causes": [
            "新開發區域交易較少",
            "特殊物件類型（如透天）較少比較對象",
        ],
        "suggestion": "依賴數據較充足的模式"
    },
}


def compute_consistency_score(rankings: dict, scope_weights: dict) -> dict:
    """
    計算預測一致性並解釋不一致原因

    輸出:
    - std: 標準差
    - is_inconsistent: 是否不一致（std > 15%）
    - inconsistency_type: 不一致類型
    - explanation: 解釋（顯示給使用者）
    """
    percentages = {}
    for scope in scope_weights.keys():
        pct = rankings.get(f"pct_{scope}")
        n_eff = rankings.get(f"n_eff_{scope}", 0)
        if pct is not None:
            percentages[scope] = {"pct": pct, "n_eff": n_eff}

    if len(percentages) < 2:
        return {"std": 0.0, "is_inconsistent": False}

    values = [p["pct"] for p in percentages.values()]
    std = np.std(values)
    is_inconsistent = std > 15.0

    inconsistency_type = None
    if is_inconsistent:
        ml_pct = percentages.get("ML_ENSEMBLE", {}).get("pct")
        local_pcts = [p["pct"] for s, p in percentages.items()
                      if s.startswith("RADIUS")]

        if ml_pct and local_pcts and abs(ml_pct - np.mean(local_pcts)) > 20:
            inconsistency_type = "ml_vs_local"
        elif local_pcts and np.std(local_pcts) > 10:
            inconsistency_type = "scope_disagreement"
        elif any(p["n_eff"] < 5 for p in percentages.values()):
            inconsistency_type = "low_data"
        else:
            inconsistency_type = "high_local_variance"

    return {
        "std": std,
        "is_inconsistent": is_inconsistent,
        "inconsistency_type": inconsistency_type,
        "explanation": INCONSISTENCY_REASONS.get(inconsistency_type, {})
    }
```

### 5.6 排名資料模型 (RankingDataModel)

**對應章節**: Section 5.5.1
**依賴**: 無

```python
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional
from datetime import datetime

@dataclass
class RankingMetadata:
    prediction_date: datetime
    total_listings: int
    predictable_listings: int
    generation_time: datetime


@dataclass
class RankedListing:
    listing_id: str
    rank: int
    address: str
    community: Optional[str]
    area_ping: float
    asking_price: float
    predicted_price: float
    diff_pct: float
    quality_grade: str
    consistency_score: float
    is_inconsistent: bool
    urgency_label: str
    local_trend: float
    lat: Optional[float] = None
    lon: Optional[float] = None
    url: Optional[str] = None


@dataclass
class RankingStatistics:
    avg_diff_pct: float
    median_diff_pct: float
    std_diff_pct: float
    count_by_grade: Dict[str, int]


@dataclass
class ScopeSummary:
    scope_name: str
    predictable_count: int
    avg_n_eff: float
    avg_diff_pct: float
    std_diff_pct: float


@dataclass
class RankingDataModel:
    """
    核心資料模型（Layer 1）- Source of Truth

    所有報告和 API 都從這裡轉換
    """
    metadata: RankingMetadata
    listings: List[RankedListing]
    statistics: RankingStatistics
    scope_summaries: Dict[str, ScopeSummary]

    def to_json(self) -> dict:
        """輸出 JSON（供 App 使用）"""
        return {
            "metadata": asdict(self.metadata),
            "listings": [asdict(l) for l in self.listings],
            "statistics": asdict(self.statistics),
        }

    def to_geojson(self) -> dict:
        """輸出 GeoJSON（供地圖使用）"""
        return {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [l.lon, l.lat]},
                    "properties": {
                        "listing_id": l.listing_id,
                        "diff_pct": l.diff_pct,
                        "quality_grade": l.quality_grade,
                        "rank": l.rank,
                    }
                }
                for l in self.listings if l.lat and l.lon
            ]
        }

    def get_top_n(self, n: int = 50) -> List[RankedListing]:
        """取得前 N 名"""
        return self.listings[:n]

    def filter_by_grade(self, grades: List[str]) -> List[RankedListing]:
        """按品質等級過濾"""
        return [l for l in self.listings if l.quality_grade in grades]
```

---

## 6. 驗證工具模板

### 6.1 時間洩露檢查器模板

**對應章節**: Section 8.1.1

```python
import pandas as pd

class TemporalLeakageChecker:
    """時間洩露自動檢測工具"""

    FEATURE_LOOKBACK = {
        "district_avg_3m": 90, "district_avg_6m": 180,
        "district_avg_12m": 365, "price_trend": 180,
    }

    def check_leakage(self, train_df, test_df, date_column="transaction_date"):
        violations = []
        train_max = train_df[date_column].max()
        test_min = test_df[date_column].min()

        if train_max >= test_min:
            violations.append({"type": "date_overlap", "severity": "critical",
                               "message": f"訓練集最新日期 ({train_max}) >= 測試集最早日期 ({test_min})"})

        gap_days = (test_min - train_max).days
        if gap_days < max(self.FEATURE_LOOKBACK.values()):
            violations.append({"type": "insufficient_purge", "severity": "warning",
                               "message": f"Purge gap ({gap_days}天) < 最長特徵回溯期"})

        if "property_fingerprint" in train_df.columns:
            overlap = set(test_df["property_fingerprint"]) & set(train_df["property_fingerprint"])
            if overlap:
                violations.append({"type": "property_leakage", "severity": "critical",
                                   "message": f"發現 {len(overlap)} 個物件同時存在於訓練/測試集"})

        return {
            "has_leakage": any(v["severity"] == "critical" for v in violations),
            "violations": violations,
        }
```

### 6.2 Walk-forward 驗證

**對應章節**: Section 8.1
**依賴**: Section 6.1 TemporalLeakageChecker

```python
def walk_forward_cv(df, train_months=24, test_months=3, feature_engine=None, model=None):
    """
    Walk-forward 驗證範例

    防止時間洩露的正確做法:
    - 特徵只用「截至預測時點」的歷史數據
    - OOF 預測用 TimeSeriesSplit（而非 KFold）
    """
    df = df.sort_values("transaction_date")
    results = []

    for end_idx in range(train_months, len(df), test_months):
        train = df.iloc[:end_idx]
        test = df.iloc[end_idx:end_idx + test_months]

        if len(test) == 0:
            continue

        # 重新擬合特徵工程（只用 train 數據）
        if feature_engine:
            feature_engine.fit(train)
            train_features = feature_engine.transform(train)
            test_features = feature_engine.transform(test)
        else:
            train_features = train
            test_features = test

        # 訓練模型
        if model:
            model.fit(train_features, train["price_per_ping"])
            predictions = model.predict(test_features)

            results.append({
                "fold": end_idx,
                "train_size": len(train),
                "test_size": len(test),
                "predictions": predictions,
                "actuals": test["price_per_ping"].values,
            })

    return results
```

---

## 7. 配置模板

### 7.1 API端點與城市代碼

**對應章節**: Section 2.1.1
**依賴**: 無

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

### 7.2 速率限制配置

**對應章節**: Section 2.1.2
**依賴**: 無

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

### 7.3 預測範圍權重

**對應章節**: Section 5.2.2
**依賴**: 無

```python
# 各預測模式的基礎權重（9種模式）- 僅作為 Fallback
# 正式使用時請使用 BayesianFusionStrategy 自動計算權重
SCOPE_WEIGHTS = {
    "ML_ENSEMBLE": 0.20,     # ML模型（全域）
    "COMMUNITY": 0.15,       # 社區模式
    "RADIUS_30M": 0.05,      # 半徑 30m
    "RADIUS_50M": 0.08,      # 半徑 50m
    "RADIUS_100M": 0.12,     # 半徑 100m
    "RADIUS_200M": 0.10,     # 半徑 200m
    "RADIUS_300M": 0.10,     # 半徑 300m
    "RADIUS_500M": 0.08,     # 半徑 500m
    "ROAD_SECTION": 0.12,    # 路段模式
}

# 建議: 優先使用貝葉斯融合（根據精度自動調整權重）
# 參見 Section 3.2 BayesianScopeFusion
```

### 7.4 投資者偏好權重

**對應章節**: Section 5.6.2
**依賴**: 無

```python
INVESTOR_WEIGHTS = {
    "value":        {"price": 0.60, "trend": 0.20, "yield": 0.15, "risk": 0.05},
    "growth":       {"price": 0.30, "trend": 0.40, "yield": 0.10, "risk": 0.20},
    "income":       {"price": 0.25, "trend": 0.15, "yield": 0.50, "risk": 0.10},
    "conservative": {"price": 0.40, "trend": 0.10, "yield": 0.20, "risk": 0.30},
}
```

### 7.5 系統閾值參數

**對應章節**: Section 6.2
**依賴**: 無

```python
# 資料品質閾值
PRICE_PER_PING_MIN = 1      # 萬/坪
PRICE_PER_PING_MAX = 500    # 萬/坪
BUILDING_AGE_MAX = 100      # 年
FLOOR_MAX = 99

# 特徵工程常數
PING_TO_SQM = 3.30579
WAN = 10000

# 核回歸參數
BANDWIDTH_AREA = 10.0       # 坪
BANDWIDTH_AGE = 10.0        # 年
BANDWIDTH_FLOOR = 3.0       # 層
RECENCY_HALF_LIFE = 365     # 天
DENSITY_ADAPTATION_EXP = -0.2
DENSITY_REFERENCE_N = 100

# 置信區間參數
BOOTSTRAP_THRESHOLD_N_EFF = 15
BOOTSTRAP_N_RESAMPLES = 2000
MAX_TRANSACTION_AGE_MONTHS = 24

# 品質等級閾值
QUALITY_A = {"n_eff": 30, "span_days": 180}
QUALITY_B = {"n_eff": 15, "span_days": 90}
QUALITY_C = {"n_eff": 5, "span_days": 30}

# 投資分析閾值
URGENCY_THRESHOLD_FRESH = 7     # 天
URGENCY_THRESHOLD_NORMAL = 30   # 天
URGENCY_THRESHOLD_AGING = 60    # 天
URGENCY_THRESHOLD_STALE = 90    # 天

YIELD_EXCELLENT = 5.0   # %
YIELD_GOOD = 3.0        # %
YIELD_ACCEPTABLE = 2.0  # %

# 排名閾值
CONSISTENCY_THRESHOLD = 15.0  # % 標準差

# Purge 配置
RECOMMENDED_PURGE_CONFIG = {
    "purge_days": 90,
    "embargo_days": 14,
    "n_splits": 5,
    "min_train_size": 1000,
}
```

---

## 8. 資料庫Schema模板

### 8.1 社區名稱映射表

**對應章節**: Section 2.1.C
**依賴**: 無

```sql
-- 社區名稱映射表（591→實價登錄）
CREATE TABLE community_name_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_name VARCHAR(100) NOT NULL,      -- 591上的名稱
    source_type VARCHAR(20) DEFAULT '591',  -- 來源類型
    canonical_name VARCHAR(100) NOT NULL,   -- 實價登錄正確名稱
    district VARCHAR(20) NOT NULL,          -- 行政區
    match_confidence FLOAT,                 -- 匹配信心度
    match_method VARCHAR(30),               -- 匹配方法
    validated_by VARCHAR(50),               -- 驗證方式: 'auto'/'manual'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(source_name, source_type)
);

CREATE INDEX idx_community_source ON community_name_mapping(source_name);
CREATE INDEX idx_community_canonical ON community_name_mapping(canonical_name);
CREATE INDEX idx_community_district ON community_name_mapping(district);

-- 社區資訊主表（從實價登錄建立，作為正確名稱的權威來源）
CREATE TABLE communities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    canonical_name VARCHAR(100) NOT NULL UNIQUE,
    district VARCHAR(20) NOT NULL,
    address_sample VARCHAR(200),            -- 代表性地址
    lat FLOAT,
    lon FLOAT,
    building_count INTEGER,                 -- 棟數
    completion_year_range VARCHAR(20),      -- 建造年份範圍
    transaction_count INTEGER,              -- 交易筆數
    avg_price_per_ping FLOAT,               -- 平均單價
    last_updated TIMESTAMP
);

CREATE INDEX idx_communities_district ON communities(district);
CREATE INDEX idx_communities_name ON communities(canonical_name);
```

### 8.2 物業指紋表

**對應章節**: Section 2.1.3
**依賴**: Section 1.3 PropertyFingerprintGenerator

```sql
-- 物業指紋表
CREATE TABLE property_fingerprints (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL,
    strong_hash VARCHAR(16) NOT NULL,
    medium_hash VARCHAR(16) NOT NULL,
    weak_hash VARCHAR(16) NOT NULL,
    normalized_address VARCHAR(200),
    confidence FLOAT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (listing_id) REFERENCES listings(id)
);

CREATE INDEX idx_fp_strong ON property_fingerprints(strong_hash);
CREATE INDEX idx_fp_medium ON property_fingerprints(medium_hash);
CREATE INDEX idx_fp_weak ON property_fingerprints(weak_hash);
```

### 8.3 交易表擴展

**對應章節**: Section 2.2.6
**依賴**: Section 1.7 derive_original_construction_year

```sql
-- 新增欄位至 transactions 表
ALTER TABLE transactions ADD COLUMN original_construction_year INTEGER;
ALTER TABLE transactions ADD COLUMN construction_year_source VARCHAR(20);
-- 值: 'explicit'（來自完工日期）或 'derived'（從屋齡推算）

-- 索引優化
CREATE INDEX idx_construction_year ON transactions(original_construction_year);
```

---

## 9. 投資分析模板

### 9.1 急迫度分類系統 (ListingUrgencyTier)

**對應章節**: Section 4.1.2
**依賴**: 無

```python
from enum import Enum
from dataclasses import dataclass
from datetime import datetime

class ListingUrgencyTier(Enum):
    """
    上架急迫度分類 - 僅供UI顯示和篩選

    重要: 此分類不應影響預測價格！
    僅作為投資分析層的參考資訊

    中英對照表:
    | Code       | 簡稱       | 完整說明       | 天數範圍 |
    |------------|-----------|---------------|---------|
    | FRESH      | 新鮮      | 新上架         | < 7天   |
    | NORMAL     | 一般      | 正常銷售期     | 7-30天  |
    | AGING      | 滯銷中    | 開始著急       | 30-60天 |
    | STALE      | 長期滯銷  | 急售可能       | 60-90天 |
    | VERY_STALE | 超長期滯銷 | 非常急        | 90+天   |
    """
    FRESH = ("fresh", "新鮮", "新上架", "好物件要果斷，用斡旋金")
    NORMAL = ("normal", "一般", "正常銷售期", "標準議價")
    AGING = ("aging", "滯銷中", "開始著急", "加大議價空間")
    STALE = ("stale", "長期滯銷", "急售可能", "大膽出價，用要約書試探")
    VERY_STALE = ("very_stale", "超長期滯銷", "非常急", "可能有隱藏問題，謹慎評估")

    def __init__(self, code, label_short, label_long, strategy):
        self.code = code
        self.label_short = label_short
        self.label_long = label_long
        self.strategy = strategy


@dataclass
class ListingUrgencyInfo:
    tier: ListingUrgencyTier
    days_on_market: int
    true_listing_date: datetime
    negotiation_hint: str


def classify_urgency(days_on_market: int, true_listing_date: datetime = None) -> ListingUrgencyInfo:
    """分類急迫度（用於顯示，非價格調整）"""
    if days_on_market < 7:
        tier = ListingUrgencyTier.FRESH
        hint = "新上架，賣方議價意願可能較低"
    elif days_on_market < 30:
        tier = ListingUrgencyTier.NORMAL
        hint = "正常上架期間"
    elif days_on_market < 60:
        tier = ListingUrgencyTier.AGING
        hint = "上架超過一個月，可嘗試議價"
    elif days_on_market < 90:
        tier = ListingUrgencyTier.STALE
        hint = "滯銷物件，議價空間較大"
    else:
        tier = ListingUrgencyTier.VERY_STALE
        hint = "長期滯銷，可能急售或有隱藏問題"

    return ListingUrgencyInfo(tier, days_on_market, true_listing_date, hint)
```

### 9.2 本地市場趨勢分析 (LocalMarketTrend)

**對應章節**: Section 4.1.2
**依賴**: Section 3.1 MultiScopeEstimator (for kish_effective_n)

```python
from dataclasses import dataclass
import numpy as np
import pandas as pd
from datetime import datetime
from sklearn.linear_model import LinearRegression

@dataclass
class LocalMarketTrend:
    """定量市場趨勢指標（取代舊版類別式市場溫度）"""
    trend_value: float          # 連續值: 正=增值（年化%）
    trend_velocity: float       # 變化率（加速度）
    confidence: float           # 基於 n_eff 的信心度
    interpretation: str         # 文字說明


def kish_effective_n(weights: np.ndarray) -> float:
    """Kish 有效樣本量"""
    w_sum = weights.sum()
    w_sq_sum = (weights ** 2).sum()
    return w_sum ** 2 / w_sq_sum if w_sq_sum > 0 else 0


def filter_by_radius(df: pd.DataFrame, lat: float, lon: float, radius_m: int) -> pd.DataFrame:
    """按半徑過濾交易記錄（簡化版，使用歐氏距離近似）"""
    # 1度緯度 ≈ 111km, 1度經度 ≈ 111km * cos(lat)
    lat_deg = radius_m / 111000
    lon_deg = radius_m / (111000 * np.cos(np.radians(lat)))

    mask = (
        (df["lat"] >= lat - lat_deg) &
        (df["lat"] <= lat + lat_deg) &
        (df["lon"] >= lon - lon_deg) &
        (df["lon"] <= lon + lon_deg)
    )
    return df[mask]


def calculate_local_market_trend(
    lat: float, lon: float, radius_m: int,
    transaction_df: pd.DataFrame, prediction_date: datetime
) -> LocalMarketTrend:
    """
    計算本地價格趨勢（定量）

    方法:
    1. 篩選半徑內交易
    2. 時間衰減加權（新近交易權重高）
    3. 加權線性回歸估計趨勢斜率
    4. 年化趨勢百分比
    """
    nearby = filter_by_radius(transaction_df, lat, lon, radius_m)

    if len(nearby) < 5:
        return LocalMarketTrend(0.0, 0.0, 0.0, "數據不足")

    # 時間衰減加權
    days_ago = (prediction_date - nearby["transaction_date"]).dt.days
    weights = np.exp(-0.693 * days_ago / 365)

    # 加權線性回歸（對數價格 vs 時間）
    X = (nearby["transaction_date"] - prediction_date).dt.days.values.reshape(-1, 1)
    y = np.log(nearby["price_per_ping"].values)

    model = LinearRegression()
    model.fit(X, y, sample_weight=weights)

    # 年化趨勢
    daily_trend = model.coef_[0]
    annual_trend = (np.exp(daily_trend * 365) - 1) * 100

    # 信心度
    n_eff = kish_effective_n(weights)
    confidence = min(n_eff / 20, 1.0)

    # 解釋
    if annual_trend > 5:
        interp = f"本地價格趨勢強勁上漲（年增{annual_trend:.1f}%）"
    elif annual_trend > 0:
        interp = f"本地價格趨勢溫和上漲（年增{annual_trend:.1f}%）"
    elif annual_trend > -5:
        interp = f"本地價格趨勢持平或小跌（年變{annual_trend:.1f}%）"
    else:
        interp = f"本地價格趨勢明顯下跌（年跌{abs(annual_trend):.1f}%）"

    return LocalMarketTrend(annual_trend, 0.0, confidence, interp)


class MarketTrendAnalyzer:
    """本地市場趨勢分析器（定量版）"""

    def analyze(self, lat: float, lon: float, radius_m: int,
                transaction_df: pd.DataFrame, prediction_date: datetime) -> LocalMarketTrend:
        """返回定量趨勢分析結果"""
        return calculate_local_market_trend(lat, lon, radius_m, transaction_df, prediction_date)

    def get_negotiation_hint(self, trend: LocalMarketTrend) -> str:
        """根據趨勢提供議價建議"""
        if trend.trend_value > 5:
            return "市場上漲中，議價空間可能有限"
        elif trend.trend_value > 0:
            return "市場平穩上漲"
        elif trend.trend_value > -5:
            return "市場持平，有議價空間"
        else:
            return "市場下跌中，議價籌碼較多"
```

### 9.3 趨勢調整排名 (TrendAdjustedRanking)

**對應章節**: Section 4.4
**依賴**: Section 9.2 LocalMarketTrend

```python
class TrendAdjustedRanking:
    """
    趨勢調整排名系統

    核心邏輯：
    - 上漲區域的「便宜貨」更有價值（增值潛力）
    - 下跌區域的「便宜貨」可能是陷阱（持續下跌）
    """

    def compute_trend_adjusted_score(
        self,
        base_score: float,
        local_trend: "LocalMarketTrend",
        investor_preference: str = "balanced"
    ) -> dict:
        """
        趨勢調整分數

        投資者偏好：
        - "growth": 重視增值潛力，上漲區域加權更多
        - "value": 重視便宜，忽略趨勢
        - "balanced": 平衡考量
        """
        trend_multiplier = 1.0

        if investor_preference == "growth":
            if local_trend.trend_value > 5:
                trend_multiplier = 1.15
            elif local_trend.trend_value > 0:
                trend_multiplier = 1.05
            elif local_trend.trend_value > -5:
                trend_multiplier = 0.95
            else:
                trend_multiplier = 0.80

        elif investor_preference == "balanced":
            if local_trend.trend_value > 5:
                trend_multiplier = 1.08
            elif local_trend.trend_value < -5:
                trend_multiplier = 0.92

        # value 模式不調整
        adjusted_score = base_score * trend_multiplier

        return {
            "base_score": base_score,
            "adjusted_score": adjusted_score,
            "trend_impact": trend_multiplier - 1.0,
            "trend_warning": local_trend.trend_value < -5,
        }
```

### 9.4 市場趨勢特徵 (用於ML訓練)

**對應章節**: Section 4.4
**依賴**: Section 9.2 LocalMarketTrend

```python
import numpy as np

def compute_trend_features(local_trend: "LocalMarketTrend", transaction_df=None) -> dict:
    """
    趨勢特徵整合（用於 ML 訓練）

    | 特徵 | 公式 | 用途 | 最低樣本 |
    |-----|------|------|---------|
    | price_trend | (mean_3m - mean_6m) / mean_6m | 短期趨勢 | n_eff >= 5 |
    | momentum_acceleration | (trend_3m - trend_6m) / dt | 偵測趨勢反轉 | n_eff >= 8 |
    | trend_consistency | 1.0 - min(CV, 1.0) | 排名信心加權 | n_eff >= 5 |
    """
    features = {
        "price_trend": local_trend.trend_value / 100,  # 轉為小數
        "trend_velocity": local_trend.trend_velocity,
        "trend_confidence": local_trend.confidence,
    }

    # 趨勢一致性（若有滾動趨勢數據）
    if hasattr(local_trend, "rolling_trends") and local_trend.rolling_trends:
        cv = np.std(local_trend.rolling_trends) / abs(np.mean(local_trend.rolling_trends) + 1e-6)
        features["trend_consistency"] = 1.0 - min(cv, 1.0)
    else:
        features["trend_consistency"] = local_trend.confidence

    return features
```

---

## 版本與維護資訊

| 項目 | 內容 |
|-----|------|
| 來源 | [PROJECT_KNOWLEDGE_BASE.md](./PROJECT_KNOWLEDGE_BASE.md) |
| 版本 | v1.2.0 |
| 更新日期 | 2026-02-08 |
| 維護者 | 與主文件同步維護 |

**變更歷程**：
- 2026-02-08 v1.2.0: 大規模遷移，新增22個模板（Section 1.4-1.8, 2.4, 3.3-3.5, 5.3-5.6, 6.2, 7.1-7.5, 8.1-8.3, 9.1-9.4）
- 2026-02-07 v1.1.0: 擴展模板，新增貝葉斯系統、驗證工具、統一投資分數
- 2026-02-07 v1.0.0: 初始版本，從主文件分離

---

<- 返回 [PROJECT_KNOWLEDGE_BASE.md](./PROJECT_KNOWLEDGE_BASE.md)
