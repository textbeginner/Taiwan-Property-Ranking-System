# 台灣房地產價格預測與投資分析系統 - 知識庫

> 本文件整理自舊專案的所有關鍵知識、演算法、邏輯和最佳實踐，以便未來輕鬆開發新的房屋排名專案。
>
> **版本**: v1.2.0 (2026-02-08) - 代碼模板遷移重構版

---

## 相關文件 (Related Documents)

| 檔案 | 內容 | 狀態 |
|-----|------|------|
| **本文件** | 核心系統規格、演算法、架構設計 | 主文件（精簡版） |
| [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) | 完整代碼模板（9大類別、22+模板） | 代碼參考（v1.2.0 擴充版） |
| [FROZEN_FEATURES.md](./FROZEN_FEATURES.md) | 凍結功能 (稅務、投報率、翻轉利潤) | 暫不開發 |

> ⚠️ **修改注意**：修改任一檔案時，請確認相關檔案的交叉引用是否需要同步更新。
> 詳見 [CODE_TEMPLATES.md 同步版本表](./CODE_TEMPLATES.md#同步版本表)。

---

---

## 目錄

1. [專案概述與核心哲學](#一專案概述與核心哲學)
2. [數據收集系統](#二數據收集系統)
3. [機器學習系統](#三機器學習系統)
   - 3.2.4 市場動量特徵（含進階趨勢特徵）
4. [投資分析系統](#四投資分析系統)
   - 4.3 凍結功能 → [FROZEN_FEATURES.md](./FROZEN_FEATURES.md)
5. [排名系統](#五排名系統)
   - 5.6 進階排名模式（風險調整、投資者偏好）
6. [關鍵公式與閾值](#六關鍵公式與閾值)
7. [代碼模板](#七代碼模板) → [CODE_TEMPLATES.md](./CODE_TEMPLATES.md)
8. [注意事項與最佳實踐](#八注意事項與最佳實踐)

---

## 快速參考索引 (Quick Reference Index)

| 概念 | 權威定義位置 | 相關章節 |
|-----|-------------|---------|
| original_construction_year | 2.2.6 | 3.2.1, 3.3.5, 3.4.1 |
| prediction_date | 2.2.6 | 3.3.5, 4.1 |
| PredictionScope (9種範圍) | 3.3.1 | 5.2 |
| SCOPE_WEIGHTS | 5.2 | 5.6 |
| n_eff (有效樣本量) | 3.3.7 | 3.3.6, 5.4 |
| 急迫度分類 (ListingUrgencyTier) | 4.1.2 | 2.3.1, 5.6 |
| 品質等級 (A/B/C/D) | 3.3.8 | 5.1, 5.4 |
| property_fingerprint | 2.1.3 | 2.1.4, 3.1.2 |
| CommunityNameMatcher | 2.1.A | CODE_TEMPLATES 1.2 |
| AddressResolver | 2.1.B | CODE_TEMPLATES 1.3 |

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
│  │ [已優化] 9種預測範圍 + ML增強 + 空間Kriging + 貝葉斯融合 │ │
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

**[已完成] 591 資料品質處理系統**

針對 591 房屋廣告的模糊/缺漏/錯誤資料，設計以下完整解決方案：

#### 2.1.A 社區名稱模糊匹配系統 (CommunityNameMatcher)

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 1.2

**問題範例**：
- 591: "世紀三星二期"
- 實價登錄: "世紀三星大廈第二期"

**解決方案**：使用 `recordlinkage` + `rapidfuzz` 組合的多層次匹配

```python
from rapidfuzz import fuzz, process
import recordlinkage

class CommunityNameMatcher:
    """
    社區名稱模糊匹配系統

    匹配流程：
    Step 1: Blocking - 按行政區+首字分組，縮小搜索範圍
    Step 2: Compare - 多維相似度計算
    Step 3: Classify - 閾值判斷 + 信心分數
    Step 4: Validate - 地址交叉驗證
    """

    SIMILARITY_WEIGHTS = {
        "jaro_winkler": 0.3,      # 字符相似度
        "token_set_ratio": 0.3,   # 詞組集合比例
        "partial_ratio": 0.2,     # 部分匹配
        "phonetic_match": 0.2,    # 音似匹配 (處理錯字)
    }

    # 匹配閾值
    AUTO_MATCH_THRESHOLD = 0.85    # 自動匹配
    REVIEW_THRESHOLD = 0.70        # 需人工確認
    NO_MATCH_THRESHOLD = 0.70      # 低於此視為無匹配

    def match(self, query_name: str, candidates: list, district: str) -> MatchResult:
        """
        執行社區名稱匹配

        Args:
            query_name: 591上的社區名稱
            candidates: 實價登錄的社區名稱列表
            district: 行政區（用於blocking）

        Returns:
            MatchResult: 包含匹配結果和信心分數
        """
        # Step 1: Blocking - 縮小搜索範圍
        blocked_candidates = self._block_by_district_and_prefix(
            query_name, candidates, district
        )

        # Step 2: Compare - 計算加權相似度
        scores = []
        for candidate in blocked_candidates:
            score = self._weighted_similarity(query_name, candidate)
            scores.append((candidate, score))

        # 排序取最佳
        scores.sort(key=lambda x: x[1], reverse=True)

        # Step 3: Classify - 判斷匹配結果
        if scores and scores[0][1] >= self.AUTO_MATCH_THRESHOLD:
            return MatchResult(
                matched_name=scores[0][0],
                confidence=scores[0][1],
                validation_status="auto_matched"
            )
        elif scores and scores[0][1] >= self.REVIEW_THRESHOLD:
            return MatchResult(
                matched_name=scores[0][0],
                confidence=scores[0][1],
                validation_status="needs_review"
            )
        else:
            return MatchResult(
                matched_name=None,
                confidence=0.0,
                validation_status="no_match"
            )

    def _weighted_similarity(self, a: str, b: str) -> float:
        """加權相似度計算"""
        jw = fuzz.jaro_winkler_similarity(a, b)
        tsr = fuzz.token_set_ratio(a, b) / 100
        pr = fuzz.partial_ratio(a, b) / 100
        ph = self._phonetic_similarity(a, b)

        return (
            jw * self.SIMILARITY_WEIGHTS["jaro_winkler"] +
            tsr * self.SIMILARITY_WEIGHTS["token_set_ratio"] +
            pr * self.SIMILARITY_WEIGHTS["partial_ratio"] +
            ph * self.SIMILARITY_WEIGHTS["phonetic_match"]
        )

    def _block_by_district_and_prefix(
        self, query: str, candidates: list, district: str
    ) -> list:
        """Blocking: 按行政區和首字分組減少比較次數"""
        # 篩選同行政區
        same_district = [c for c in candidates if c.get("district") == district]

        # 進一步按首字分組（若結果太多）
        if len(same_district) > 100:
            first_char = query[0] if query else ""
            same_district = [
                c for c in same_district
                if c.get("name", "").startswith(first_char)
            ]

        return same_district

    def _phonetic_similarity(self, a: str, b: str) -> float:
        """音似匹配（處理同音錯字）"""
        # 可使用 pypinyin 進行拼音比較
        # 簡化版：忽略此項
        return 0.5
```

#### 2.1.B 地址補全系統 (AddressResolver)

**問題範例**：
- 591 地址: "桃園市平鎮區明德北路"（缺門牌）
- 實際地址: "桃園市平鎮區明德北路11號"

**解決方案**：多策略地址解析與補全

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 1.4
>
> 多層次地址解析系統，依序嘗試社區查詢、地理編碼、路段匹配、鄰近交易推論四種策略。
> 支援交叉驗證提升信心度，信心度 < 0.7 時標記需人工審查。

#### 2.1.C 社區名稱映射資料庫設計

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 8.1
>
> 包含 community_name_mapping 表（591→實價登錄映射）和 communities 主表（權威名稱來源）。
> 支援自動/手動驗證標記，含完整索引設計。

**處理流程：**
```
591 廣告進入 → CommunityNameMatcher 匹配
                      ↓
              查詢 community_name_mapping
                      ↓
        [找到] → 使用 canonical_name
        [未找到] → 模糊匹配 communities 表
                      ↓
              [confidence >= 0.85] → 自動建立映射
              [confidence 0.70-0.85] → 標記待確認
              [confidence < 0.70] → 標記無社區/新社區
```


#### 2.1.1 API端點和配置

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 7.1
>
> 包含591爬蟲核心URL配置、城市代碼對照表（6都）、桃園市區域代碼（12區）、預設篩選條件。

#### 2.1.2 速率限制和反爬蟲策略

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 7.2
>
> 包含速率限制配置（基礎延遲、隨機抖動、指數退避）和 User-Agent 輪換池。

#### 2.1.3 物業指紋 (property_fingerprint) - 多層優化版

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 1.4
>
> **實作位置**: `src/deduplication.py` - DeduplicationEngine 類別

用於跨廣告追蹤同一物件（不同仲介刊登、下架重刊等情況）。

**實作狀態 (2026-02-09)**:
- ✅ 三層指紋系統已實作 (strong/medium/weak hash)
- ✅ 地址正規化已實作 (normalize_address 函數)
- ✅ 價格調和已實作 (Bayesian weighted averaging)
- ✅ 正規物件表已實作 (CanonicalProperty 模型)
- ✅ 測試通過: 61 筆物件成功去重與合併

**[已優化] 分層指紋系統 (Tiered Fingerprinting)**

減少偽陽性：強化地址正規化、考慮更多特徵
減少偽陰性：分層容錯機制

```python
import hashlib
import re
from dataclasses import dataclass

@dataclass
class PropertyFingerprint:
    """
    強化版物業指紋

    優化策略：
    1. 分層指紋 (Tiered Fingerprinting) - 不同精確度層級
    2. 模糊匹配容錯 - 處理資料誤差
    3. 時間窗口去重 - 避免長期重複
    4. 信心分數 - 量化匹配可靠度
    """
    strong_hash: str      # Tier 1: 強指紋（精確匹配）
    medium_hash: str      # Tier 2: 中等指紋（允許樓層誤差）
    weak_hash: str        # Tier 3: 弱指紋（允許面積誤差）
    normalized_address: str
    confidence: float

class PropertyFingerprintGenerator:
    """
    多層次物業指紋生成器

    與專案其他部分的連動：
    - 排名系統：使用指紋去除重複物件
    - 真實上架日期：追蹤同物件最早刊登時間
    - 價格追蹤：監控同物件價格變化
    - 訓練資料：排除同 fingerprint 避免洩露
    """

    # 地址正規化規則
    ADDRESS_NORMALIZATIONS = [
        (r'[一二三四五六七八九十]+樓', ''),      # 移除樓層文字
        (r'[０-９]', lambda m: chr(ord(m.group(0)) - 0xFEE0)),  # 全形轉半形
        (r'\s+', ''),                           # 移除空白
        (r'[,，、]', ''),                        # 移除標點
        (r'號$', ''),                            # 移除尾部的「號」
    ]

    def generate(self, listing: dict) -> PropertyFingerprint:
        """生成多層指紋"""
        # 地址正規化
        addr = self._normalize_address(listing.get("address", ""))

        # 面積處理
        area = round(listing.get("area_ping", 0), 0)      # 整數坪
        area_fuzzy = round(listing.get("area_ping", 0) / 5) * 5  # 5坪區間

        # 樓層處理
        floor = listing.get("floor") or 0
        total_floors = listing.get("total_floors") or 0
        rooms = listing.get("rooms") or 0

        # 社區（若有）
        community = self._normalize_community(listing.get("community", ""))

        # Tier 1: 強指紋（精確匹配）
        strong_parts = [addr, f"{area:.0f}", f"{floor}", f"{total_floors}", f"{rooms}", community]
        strong_hash = self._hash("|".join(strong_parts))

        # Tier 2: 中等指紋（允許樓層±2誤差）
        medium_parts = [addr, f"{area:.0f}", f"{floor // 3}", f"{total_floors}", f"{rooms}"]
        medium_hash = self._hash("|".join(medium_parts))

        # Tier 3: 弱指紋（允許面積±5坪誤差）
        weak_parts = [addr, f"{area_fuzzy:.0f}", f"{total_floors}", f"{rooms}"]
        weak_hash = self._hash("|".join(weak_parts))

        # 計算信心分數
        confidence = self._compute_confidence(listing)

        return PropertyFingerprint(
            strong_hash=strong_hash,
            medium_hash=medium_hash,
            weak_hash=weak_hash,
            normalized_address=addr,
            confidence=confidence,
        )

    def _compute_confidence(self, listing: dict) -> float:
        """
        計算指紋信心度

        完整資訊 = 1.0
        缺少社區 = -0.1
        缺少樓層 = -0.15
        地址模糊 = -0.2
        缺少面積 = -0.2
        """
        score = 1.0
        if not listing.get("community"): score -= 0.1
        if not listing.get("floor"): score -= 0.15
        if not listing.get("address") or len(listing.get("address", "")) < 10: score -= 0.2
        if not listing.get("area_ping"): score -= 0.2
        return max(score, 0.3)

    def _normalize_address(self, address: str) -> str:
        """地址正規化"""
        for pattern, replacement in self.ADDRESS_NORMALIZATIONS:
            if callable(replacement):
                address = re.sub(pattern, replacement, address)
            else:
                address = re.sub(pattern, replacement, address)
        return address.lower().strip()

    def _hash(self, text: str) -> str:
        """生成16字元哈希"""
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]

    def match(self, fp1: PropertyFingerprint, fp2: PropertyFingerprint) -> dict:
        """
        比較兩個指紋，返回匹配結果

        Returns:
            {
                "is_match": bool,
                "match_tier": "strong" | "medium" | "weak" | None,
                "confidence": float,
            }
        """
        if fp1.strong_hash == fp2.strong_hash:
            return {"is_match": True, "match_tier": "strong",
                    "confidence": min(fp1.confidence, fp2.confidence)}

        if fp1.medium_hash == fp2.medium_hash:
            return {"is_match": True, "match_tier": "medium",
                    "confidence": min(fp1.confidence, fp2.confidence) * 0.85}

        if fp1.weak_hash == fp2.weak_hash:
            return {"is_match": True, "match_tier": "weak",
                    "confidence": min(fp1.confidence, fp2.confidence) * 0.70}

        return {"is_match": False, "match_tier": None, "confidence": 0.0}
```

**資料庫設計：**

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 8.2
>
> property_fingerprints 表設計，支援三層指紋索引（strong/medium/weak）快速查詢匹配。

#### 2.1.4 真實上架日期推論演算法

**核心邏輯：** 物件的「真實上架日期」= 該物件所有廣告中最早的 `first_seen`

**演算法**:
```
true_origin_date = MIN(first_seen)
    across ALL listings with the same property_fingerprint
    (including inactive / delisted listings)
```

**急迫度分類**:

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 1.8
>
> 提供 `urgency_bucket` (int版本，用於排序) 和 `urgency_tier` (Enum版本，用於UI顯示)。
> 將上架天數分為5級：FRESH(<7天)、NORMAL(7-30天)、AGING(30-60天)、STALE(60-90天)、VERY_STALE(90+天)。
>
> **⚠️ 重要**: 此值不用於房價預測ML訓練！僅用於UI顯示、投資分析和排名排序。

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

```
**[已確認] LvrFilter 應用範圍說明**

✅ 適用：政府實價登錄歷年交易資料
   - 目的：移除非市場交易（親友、法拍、政府交易等）
   - 時機：ETL 管線的第一步，在任何特徵工程之前
   - 理由：這些交易價格不反映真實市場價值，會污染訓練資料

❌ 不適用：591 房屋廣告資料
   - 591 是「開價」而非「成交價」
   - 591 沒有「備註」欄位記錄交易性質
   - 591 資料的過濾邏輯完全不同（例如：過濾無效廣告、過期廣告）

程式碼位置建議：
- LvrFilter 放在 data_collection/lvr/ 目錄
- 591 過濾器放在 data_collection/scraper_591/ 目錄
- 命名清晰區分：LvrTransactionFilter vs Listing591Filter
```

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 1.5
>
> LvrFilter 類別：過濾親友、員工、法拍、政府等非市場交易。預期移除比例 0.5%-3%。

#### 2.2.6 原始建造年份推導（重要！）

**問題說明：** 實價登錄記錄的屋齡是「交易時屋齡」，非當前屋齡！

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 1.7
>
> `derive_original_construction_year` 函數：在ETL階段從 completion_date 或交易日期-屋齡推導原始建造年份。
> 儲存 original_construction_year (整數) 和 construction_year_source ('explicit'/'derived')。

**屋齡計算原則（重要！）：**
- ❌ 錯誤：直接使用交易時屋齡
- ❌ 錯誤：使用 `datetime.now()` 系統時間
- ✅ 正確：訓練時用 `transaction_date.year - original_construction_year`
- ✅ 正確：預測時用 `prediction_date.year - original_construction_year`

**資料庫設計：**

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 8.3
>
> transactions 表擴展欄位，新增 original_construction_year 和 construction_year_source。

### 2.3 三層過濾架構

**[已完成規劃]** 過濾系統分為三層，各有不同用途：

```
三層過濾架構:
├── Layer 1: ML訓練資料過濾 (LvrFilter擴展)
│   ├── 現有：親友交易、法拍、政府交易
│   └── 新增：違建/增建、合建分屋、畸零地、單獨車位
│
├── Layer 2: 591廣告預測前過濾 (Listing591Filter)
│   ├── 排除：頂樓、純工業用、純商業用
│   ├── 標記：一樓（需特殊處理）
│   └── 決策：住商用 → 建議排除或建立獨立模型
│
└── Layer 3: 使用者篩選器 (UserFilters)
    ├── 核心篩選：價差%、行政區、價格區間
    ├── 投資篩選：急迫度、一致性、趨勢方向
    └── 便利篩選：捷運距離、學區、屋齡
```

#### 2.3.1 使用者篩選器分類 (App UI 核心功能)

| 分類 | 預設區間 | 自訂輸入 | UI層級 | 說明 |
|-----|---------|---------|-------|------|
| **預測模式** | 綜合預測(5種) / 個別範圍(9種) | Radio + Chips/Dropdown | Tier 0 | 排名計算基準 (見5.6.3) |
| **價差篩選** | 極低(<-20%), 低(-20%~-10%), 偏低(-10%~-5%), 合理(±5%), 偏高(5%~10%), 高(10%~20%), 極高(>20%) | ✓ 上下界百分比 | Tier 1 | 核心投資指標 |
| **急迫度** | 新上架(FRESH/新鮮), 正常(NORMAL/一般), 老化中(AGING/滯銷中), 滯銷(STALE/長期滯銷), 極滯銷(VERY_STALE/超長期滯銷) | - | Tier 2 | 議價策略依據 |
| **捷運距離** | <300m, 300-500m, 500-800m, 800-1200m, >1200m | ✓ 距離範圍(公尺) | Tier 3 | 交通便利性 |
| **樓層排除** | 排除頂樓、排除一樓 | - | Tier 3 | 規避特殊物件 |
| **品質等級** | 只顯示A/B級預測 | - | Tier 3 | 信心度過濾 |
| **趨勢方向** | 強漲(>5%), 漲(0~5%), 持平(±1%), 跌(-5~0%), 強跌(<-5%) | ✓ 年化百分比範圍 | Tier 2 | 投資偏好 |
| **屋齡區間** | 新屋(0-5), 次新(6-10), 新古(11-20), 老屋(21-30), 老舊(31+) | ✓ 年數範圍 | Tier 3 | 物件條件 |
| **價格區間** | 300-500萬, 500-800萬, 800-1200萬, 1200-2000萬, 2000萬+ | ✓ 價格範圍(萬) | Tier 1 | 預算過濾 |

> **自訂輸入規格**: 標記 ✓ 的類別支援使用者手動輸入上下界範圍，系統驗證輸入合理性後動態套用篩選。

#### 2.3.2 Layer 2: 591廣告預測前過濾

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 1.6
>
> Listing591Filter：591廣告預測前過濾器，排除頂樓/工業/商業用，標記一樓需特殊處理。

### 2.4 多來源資料擴展架構 (Multi-Source Data Expansion Architecture)

> **重要**: 當文件中提到「591房屋」或「591.com.tw」時，指的是系統所收集的**所有房產平台資料**。
> 本專案已從單一來源擴展為多來源架構。

#### 2.4.1 平台來源配置

**現有/計畫來源**:

| 來源 | URL | 優先度 | 狀態 | 基礎可靠度分數 |
|------|-----|--------|------|----------------|
| **591房屋** | 591.com.tw | PRIMARY | ✅ Active | 0.90 |
| **樂屋網** | rakuya.com.tw | HIGH | ✅ Active | 0.85 |
| **樂居** | leju.com.tw | HIGH | ⚠️ Cloudflare Blocked | 0.80 |
| **5168比價王** | houseprice.tw | MEDIUM | ✅ Active | 0.75 |
| **好房網** | housefun.com.tw | MEDIUM | ✅ Active | 0.70 |
| **政府實價登錄** | - | PRIMARY | ✅ Active | 1.00 (官方資料) |

**實作狀態 (2026-02-09)**:
- 591房屋: API-based (curl_cffi with TLS fingerprinting)
- 樂屋網: httpx + BeautifulSoup, Playwright fallback
- 樂居: Cloudflare保護，需curl_cffi TLS指紋規避
- 5168比價王: httpx + BeautifulSoup
- 好房網: httpx + BeautifulSoup

**排除平台** (單一公司限制): 信義房屋、中信房屋、永慶房屋、台灣房屋、住商不動產、有巢氏房屋、東森房屋

#### 2.4.2 IPropertyScraper 介面定義

```python
from abc import ABC, abstractmethod
from typing import List, Optional, Protocol
from dataclasses import dataclass
from datetime import datetime

@dataclass
class RawListing:
    """原始平台刊登資料 (未正規化)"""
    source_platform: str
    source_listing_id: str
    raw_address: str
    raw_community: Optional[str]
    asking_price_wan: float
    building_area_ping: float
    building_age_years: Optional[int]
    floor: Optional[int]
    total_floors: Optional[int]
    rooms: Optional[int]
    raw_data_json: str  # 保留完整原始資料
    scraped_at: datetime

class IPropertyScraper(Protocol):
    """所有平台爬蟲必須實作此介面"""

    def search_listings(
        self,
        region: str,
        filters: dict,
        max_pages: int = 10
    ) -> List[RawListing]:
        """搜尋物件列表"""
        ...

    def get_detail(self, listing_id: str) -> Optional[RawListing]:
        """取得物件詳細資訊"""
        ...

    def get_platform_name(self) -> str:
        """回傳平台名稱 (用於 source_platform)"""
        ...

    def get_base_reliability(self) -> float:
        """回傳平台基礎可靠度分數 (0.0-1.0)"""
        ...
```

#### 2.4.3 統一物件資料結構 (UnifiedListing)

```python
@dataclass
class UnifiedListing:
    """統一物件資料結構 (跨平台整合後)"""

    # === 身份識別 ===
    canonical_id: str               # 系統分配的唯一 ID
    strong_hash: str                # Tier 1 指紋 (高信心匹配)
    medium_hash: str                # Tier 2 指紋 (中等匹配)
    weak_hash: str                  # Tier 3 指紋 (弱匹配)

    # === 推論欄位 (附信心度) ===
    inferred_address: str           # 推論地址
    address_confidence: float       # 地址信心度 (0.0-1.0)
    inferred_community: str         # 推論社區
    community_confidence: float     # 社區信心度 (0.0-1.0)

    # === 價格資訊 (跨平台調和) ===
    reconciled_price_wan: float     # 調和價格 (萬)
    reconciled_price_std: float     # 價格標準差
    price_confidence: str           # "HIGH" / "MEDIUM" / "LOW" / "CONFLICT"
    price_variance_pct: float       # 來源間差異百分比

    # === 物件基本資訊 ===
    building_area_ping: float
    building_age_years: int
    floor: int
    total_floors: int
    rooms: int
    building_type: str

    # === 來源追蹤 ===
    source_count: int               # 來源數量
    source_platforms: List[str]     # 例: ["591", "rakuya", "leju"]
    earliest_first_seen: datetime   # 最早上架日期 (跨平台)
    true_listing_age_days: int      # 真實上架天數

    # === 來源詳細資料 ===
    source_listings: List["SourceListing"]  # 所有原始來源
```

#### 2.4.4 跨平台去重策略 (Cross-Platform Deduplication)

**三層指紋匹配系統**:

```python
class PropertyFingerprint:
    """三層指紋產生器"""

    @staticmethod
    def generate_strong_hash(
        normalized_address: str,
        area_ping: float,
        floor: int,
        total_floors: int,
        rooms: int
    ) -> str:
        """
        Tier 1: 強匹配 (95%+ 信心度) - 自動合併

        容差:
        - 地址: 完全正規化匹配
        - 面積: ±0.5 坪
        - 樓層: 完全匹配
        - 房數: 完全匹配
        """
        area_bucket = round(area_ping * 2) / 2  # 0.5坪精度
        key = f"{normalized_address}|{area_bucket}|{floor}|{total_floors}|{rooms}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    @staticmethod
    def generate_medium_hash(
        normalized_address: str,
        area_ping: float,
        floor: int
    ) -> str:
        """
        Tier 2: 中等匹配 (85-94%) - 需社區驗證

        容差:
        - 地址: 正規化匹配
        - 面積: ±2.0 坪
        - 樓層: ±1 層
        """
        area_bucket = round(area_ping / 2) * 2  # 2坪精度
        floor_bucket = round(floor / 2) * 2     # 2層精度
        key = f"{normalized_address}|{area_bucket}|{floor_bucket}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    @staticmethod
    def generate_weak_hash(
        district: str,
        area_ping: float,
        building_type: str
    ) -> str:
        """
        Tier 3: 弱匹配 (70-84%) - 標記需人工審核

        容差:
        - 行政區: 相同
        - 面積: ±5.0 坪
        - 建物類型: 相同
        """
        area_bucket = round(area_ping / 5) * 5  # 5坪精度
        key = f"{district}|{area_bucket}|{building_type}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]
```

**去重流程**:

```
新物件到達
    ↓
產生三層指紋 (Tier 1/2/3)
    ↓
搜尋現有 Canonical Properties
    ↓
┌──────────────────────────────────────┐
│ Tier 1 匹配 (strong_hash)?           │
│   YES → 自動合併 (95%+ 信心度)       │
│   NO  → 繼續                          │
├──────────────────────────────────────┤
│ Tier 2 匹配 (medium_hash)?           │
│   YES → 用社區匹配驗證               │
│         合併條件: 組合信心度 > 85%   │
│   NO  → 繼續                          │
├──────────────────────────────────────┤
│ Tier 3 匹配 (weak_hash)?             │
│   YES → 標記需人工審核 (70-84%)      │
│   NO  → 建立新 Canonical Property    │
└──────────────────────────────────────┘
```

#### 2.4.5 跨平台價格調和系統 (CrossPlatformPriceReconciler)

> **擴展自**: BayesianScopeFusion 方法論 (Section 3.3.4)

**設計原理**: 運用貝葉斯精度加權融合處理多來源價格差異

```python
class PlatformReliability:
    """平台可靠度評估器"""

    BASE_SCORES = {
        "591": 0.90,
        "rakuya": 0.85,
        "leju": 0.80,
        "houseprice": 0.75,
        "housefun": 0.70,
    }

    def compute_dynamic_score(
        self,
        platform: str,
        listing: SourceListing
    ) -> float:
        """根據物件品質指標動態調整可靠度"""
        base = self.BASE_SCORES.get(platform, 0.50)

        # 完整資訊加分
        if listing.has_complete_address:
            base += 0.05
        if listing.has_photos:
            base += 0.03
        if listing.agent_verified:
            base += 0.05

        # 過期資料扣分
        if listing.days_since_update > 30:
            base -= 0.10

        return min(1.0, max(0.0, base))


class CrossPlatformPriceReconciler:
    """
    跨平台價格調和器

    使用貝葉斯精度加權融合進行價格調和
    擴展自 BayesianScopeFusion (Section 3.3.4)
    """

    VARIANCE_THRESHOLDS = {
        "consistent": 0.03,      # <3% 差異 - 價格一致
        "minor_variance": 0.08,  # 3-8% - 小差異
        "significant": 0.15,     # 8-15% - 需調查
        "conflict": float('inf'), # >15% - 嚴重衝突
    }

    def __init__(self):
        self.platform_reliability = PlatformReliability()

    def reconcile(
        self,
        source_listings: List[SourceListing]
    ) -> ReconciliationResult:
        """
        調和多來源價格

        步驟:
        1. 計算每個來源的平台調整精度
        2. 應用精度加權融合 (類似 BayesianScopeFusion)
        3. 計算調和價格與信賴區間
        4. 超過閾值時標記異常
        """
        prices = []
        precisions = []

        for listing in source_listings:
            price = listing.asking_price_wan
            reliability = self.platform_reliability.compute_dynamic_score(
                listing.source_platform, listing
            )

            # 將可靠度轉換為精度 (高可靠度 = 高精度)
            base_variance = self._estimate_platform_variance(
                listing.source_platform
            )
            adjusted_variance = base_variance / reliability
            precision = 1.0 / adjusted_variance

            prices.append(price)
            precisions.append(precision)

        # 貝葉斯精度加權融合
        total_precision = sum(precisions)
        reconciled_price = sum(
            p * w for p, w in zip(prices, precisions)
        ) / total_precision
        reconciled_std = np.sqrt(1.0 / total_precision)

        # 分析差異
        price_array = np.array(prices)
        variance_pct = (
            (price_array.max() - price_array.min()) / reconciled_price
        )

        # 判定調和狀態
        if variance_pct <= self.VARIANCE_THRESHOLDS["consistent"]:
            status = "CONSISTENT"
            confidence = "HIGH"
        elif variance_pct <= self.VARIANCE_THRESHOLDS["minor_variance"]:
            status = "MINOR_VARIANCE"
            confidence = "MEDIUM"
        elif variance_pct <= self.VARIANCE_THRESHOLDS["significant"]:
            status = "SIGNIFICANT_VARIANCE"
            confidence = "LOW"
            self._flag_for_review(source_listings, "price_discrepancy")
        else:
            status = "CONFLICT"
            confidence = "UNRELIABLE"
            self._flag_all_as_problematic(source_listings)

        return ReconciliationResult(
            reconciled_price=reconciled_price,
            reconciled_std=reconciled_std,
            confidence_90_ci=(
                reconciled_price - 1.645 * reconciled_std,
                reconciled_price + 1.645 * reconciled_std
            ),
            variance_pct=variance_pct,
            status=status,
            confidence_level=confidence,
            source_weights={
                s.source_platform: p / total_precision
                for s, p in zip(source_listings, precisions)
            },
            audit_trail=self._generate_audit_trail(
                source_listings, prices, precisions
            )
        )

    def detect_anomalies(
        self,
        source_listings: List[SourceListing],
        reconciled_price: float
    ) -> List[PriceAnomaly]:
        """
        使用穩健統計 (MAD) 偵測價格異常

        Modified Z-score 公式:
        z = 0.6745 × (x - median) / MAD
        閾值: |z| > 2.5 視為異常
        """
        prices = [s.asking_price_wan for s in source_listings]
        median_price = np.median(prices)
        mad = np.median(np.abs(np.array(prices) - median_price))

        anomalies = []
        for listing, price in zip(source_listings, prices):
            if mad > 0:
                modified_z = 0.6745 * (price - median_price) / mad
            else:
                modified_z = 0

            if abs(modified_z) > 2.5:
                anomalies.append(PriceAnomaly(
                    listing=listing,
                    price=price,
                    deviation_pct=(price - reconciled_price) / reconciled_price,
                    modified_z_score=modified_z,
                    likely_causes=self._infer_anomaly_cause(listing, modified_z)
                ))

        return anomalies

    def _infer_anomaly_cause(
        self,
        listing: SourceListing,
        z_score: float
    ) -> List[str]:
        """推論價格異常可能原因"""
        causes = []

        if z_score > 2.5:
            # 價格高於共識
            if listing.days_since_update > 60:
                causes.append("價格可能未更新 (stale price)")
            if not listing.has_complete_address:
                causes.append("地址不完整，可能是不同物件")
        elif z_score < -2.5:
            # 價格低於共識
            causes.append("可能已降價 (possible price drop)")
            causes.append("可能為特殊交易條件 (special terms)")

        return causes if causes else ["原因不明 (unknown)"]
```

#### 2.4.6 推論稽核追蹤系統 (InferenceAuditTrail)

```python
@dataclass
class InferenceRecord:
    """單筆推論記錄"""
    canonical_id: str
    inference_type: str  # 'address', 'community', 'date', 'merge', 'price'
    input_data: dict
    output_value: Any
    confidence: float
    strategy_used: str
    alternatives_considered: List[dict]
    created_at: datetime

class InferenceAuditTrail:
    """
    推論透明度系統

    記錄所有自動推論決策，供使用者審核
    """

    def log_address_inference(
        self,
        canonical_id: str,
        raw_addresses: List[str],
        inferred_address: str,
        confidence: float,
        strategy: str,
        alternatives: List[dict]
    ) -> InferenceRecord:
        """記錄地址推論"""
        return self._log(
            canonical_id=canonical_id,
            inference_type="address",
            input_data={"raw_addresses": raw_addresses},
            output_value=inferred_address,
            confidence=confidence,
            strategy_used=strategy,
            alternatives_considered=alternatives
        )

    def log_price_reconciliation(
        self,
        canonical_id: str,
        source_prices: List[dict],
        reconciled_price: float,
        confidence: str,
        weights: dict
    ) -> InferenceRecord:
        """記錄價格調和"""
        return self._log(
            canonical_id=canonical_id,
            inference_type="price",
            input_data={"source_prices": source_prices},
            output_value=reconciled_price,
            confidence=self._confidence_to_float(confidence),
            strategy_used="bayesian_precision_weighted",
            alternatives_considered=[
                {"method": "simple_average", "value": np.mean([p["price"] for p in source_prices])},
                {"method": "median", "value": np.median([p["price"] for p in source_prices])},
            ]
        )
```

#### 2.4.7 資料庫結構擴展

```sql
-- 來源物件表 (保留所有原始資料)
CREATE TABLE source_listings (
    id INTEGER PRIMARY KEY,
    canonical_id TEXT,
    source_platform TEXT NOT NULL,
    source_listing_id TEXT NOT NULL,
    raw_address TEXT,
    raw_community TEXT,
    asking_price_wan REAL,
    building_area_ping REAL,
    floor INTEGER,
    total_floors INTEGER,
    rooms INTEGER,
    first_seen_at TIMESTAMP,
    last_seen_at TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE,
    raw_data_json TEXT,
    UNIQUE(source_platform, source_listing_id)
);

-- 標準化物件表 (去重後)
CREATE TABLE canonical_properties (
    canonical_id TEXT PRIMARY KEY,
    strong_hash TEXT NOT NULL,
    medium_hash TEXT NOT NULL,
    weak_hash TEXT NOT NULL,
    inferred_address TEXT,
    address_confidence REAL,
    inferred_community TEXT,
    community_confidence REAL,
    reconciled_price_wan REAL,
    reconciled_price_std REAL,
    price_confidence TEXT,  -- HIGH/MEDIUM/LOW/CONFLICT
    source_count INTEGER DEFAULT 1,
    earliest_first_seen TIMESTAMP,
    true_listing_age_days INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 推論稽核追蹤表 (透明度)
CREATE TABLE inference_audit_trail (
    id INTEGER PRIMARY KEY,
    canonical_id TEXT,
    inference_type TEXT,  -- 'address', 'community', 'date', 'merge', 'price'
    input_data_json TEXT,
    output_value TEXT,
    confidence REAL,
    strategy_used TEXT,
    alternatives_json TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 索引優化
CREATE INDEX idx_source_listings_canonical ON source_listings(canonical_id);
CREATE INDEX idx_source_listings_platform ON source_listings(source_platform);
CREATE INDEX idx_canonical_strong_hash ON canonical_properties(strong_hash);
CREATE INDEX idx_canonical_medium_hash ON canonical_properties(medium_hash);
CREATE INDEX idx_audit_canonical ON inference_audit_trail(canonical_id);
```

> **Reference**: USER_REQUIREMENTS_ANALYSIS.md Section 8.3 詳細規格
> **Reference**: CLAUDE.md Multi-Source Platform Convention

---

## 三、機器學習系統

**[已優化]** ML架構經研究後確認為合適選擇，並進行以下強化：
1. **Purged TimeSeriesSplit**: 防止時間洩露（purge_days=30, embargo_days=7）
2. **CatBoost 不確定性估計**: 使用 RMSEWithUncertainty 或 PosteriorSampling
3. **同物件排除**: 訓練時排除與測試集相同 property_fingerprint 的交易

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

#### 3.1.2 Purged TimeSeriesSplit（防止時間洩露）

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 2.2

```python
class PurgedTimeSeriesSplit:
    """
    帶有 purging 和 embargoing 的時序分割

    標準 TimeSeriesSplit 無法防止時間洩露，因為:
    1. 特徵可能包含未來資訊（如滾動平均）
    2. 同物件重複交易可能洩露標籤

    參數:
    - purge_days: 測試集前的淨化天數（防止特徵洩露）
    - embargo_days: 測試集後的禁止天數（防止標籤洩露）
    """

    def __init__(self, n_splits=5, purge_days=30, embargo_days=7):
        self.n_splits = n_splits
        self.purge_days = purge_days
        self.embargo_days = embargo_days

    def split(self, X, y=None, dates=None, property_ids=None):
        """
        生成時序分割，帶有淨化和禁止期

        dates: 每筆交易的日期（必須提供）
        property_ids: 物件指紋（用於排除重複物件）
        """
        n_samples = len(X)
        indices = np.arange(n_samples)

        # 按日期排序
        sorted_idx = np.argsort(dates)
        fold_size = n_samples // (self.n_splits + 1)

        for fold in range(self.n_splits):
            test_start = (fold + 1) * fold_size
            test_end = (fold + 2) * fold_size if fold < self.n_splits - 1 else n_samples

            test_idx = sorted_idx[test_start:test_end]
            test_dates = dates[test_idx]

            # 訓練集：測試集最早日期之前
            earliest_test_date = test_dates.min()
            purge_cutoff = earliest_test_date - pd.Timedelta(days=self.purge_days)

            train_mask = dates[sorted_idx[:test_start]] < purge_cutoff
            train_idx = sorted_idx[:test_start][train_mask]

            # 排除同物件交易（防止標籤洩露）
            if property_ids is not None:
                test_properties = set(property_ids[test_idx])
                train_mask = ~np.isin(property_ids[train_idx], list(test_properties))
                train_idx = train_idx[train_mask]

            yield train_idx, test_idx
```

#### 3.1.3 OOF預測流程

```python
def _generate_oof_predictions(self, X, y, dates, property_ids, base_params):
    """生成 Out-of-Fold 預測用於元學習器訓練

    防止洩露（強化版）:
    1. 使用 PurgedTimeSeriesSplit（非標準 TimeSeriesSplit）
    2. purge_days=30 移除測試前30天數據
    3. 排除同物件交易
    4. 每個樣本的預測來自未見過該樣本的模型
    """
    n_samples = len(X)
    n_models = 3
    oof_preds = np.zeros((n_samples, n_models))

    if self.use_temporal_cv:
        # 使用 Purged 版本防止時間洩露
        kfold = PurgedTimeSeriesSplit(
            n_splits=self.n_folds,
            purge_days=30,
            embargo_days=7
        )
        split_args = {"dates": dates, "property_ids": property_ids}
    else:
        kfold = KFold(n_splits=self.n_folds, shuffle=True)
        split_args = {}

    for fold_idx, (train_idx, val_idx) in enumerate(kfold.split(X, **split_args)):
        for model_idx, model_name in enumerate(["xgboost", "lightgbm", "catboost"]):
            model = self.base_models[model_name]
            model.fit(X[train_idx], y[train_idx], X[val_idx], y[val_idx])
            oof_preds[val_idx, model_idx] = model.predict(X[val_idx])

    return oof_preds
```

#### 3.1.4 CatBoost 不確定性估計

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 2.3

```python
class CatBoostWithUncertainty:
    """
    使用 CatBoost 內建不確定性估計

    CatBoost 支援兩種不確定性估計方法:
    1. RMSEWithUncertainty: 同時預測均值和變異數
    2. PosteriorSampling: 基於貝葉斯後驗採樣

    不確定性分解:
    - data_uncertainty: 資料本身的不確定性（無法通過更多數據減少）
    - knowledge_uncertainty: 模型知識的不確定性（可通過更多數據減少）
    """

    def __init__(self, method="rmse_uncertainty"):
        self.method = method

        if method == "rmse_uncertainty":
            self.model = CatBoostRegressor(
                loss_function="RMSEWithUncertainty",
                posterior_sampling=False,
            )
        elif method == "posterior_sampling":
            self.model = CatBoostRegressor(
                loss_function="RMSE",
                posterior_sampling=True,
                langevin=True,  # 使用 Langevin 動態採樣
            )

    def predict_with_uncertainty(self, X):
        """返回預測值和不確定性估計"""
        if self.method == "rmse_uncertainty":
            # 輸出: [mean, variance]
            preds = self.model.predict(X)
            return {
                "mean": preds[:, 0],
                "variance": preds[:, 1],
                "std": np.sqrt(preds[:, 1]),
            }
        else:
            # 後驗採樣: 多次預測取統計量
            virtual_ensembles = self.model.virtual_ensembles_predict(
                X, prediction_type="TotalUncertainty"
            )
            return {
                "mean": virtual_ensembles[:, 0],
                "knowledge_uncertainty": virtual_ensembles[:, 1],
                "data_uncertainty": virtual_ensembles[:, 2],
            }
```

#### 3.1.5 預測流程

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
    """返回詳細預測包含模型一致性分數和不確定性"""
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

    # CatBoost 不確定性（若啟用）
    catboost_uncertainty = None
    if hasattr(self.base_models["catboost"], "predict_with_uncertainty"):
        catboost_uncertainty = self.base_models["catboost"].predict_with_uncertainty(X)

    return {
        "ensemble": ensemble_pred,
        "xgboost": xgb_pred,
        "lightgbm": lgb_pred,
        "catboost": cat_pred,
        "catboost_uncertainty": catboost_uncertainty,
        "model_agreement": agreement,
    }
```

### 3.2 特徵工程 (51個特徵)

#### 3.2.1 數值特徵

**[已優化]** 屋齡特徵強化：

```python
NUMERIC_FEATURES = [
    "building_area",      # 建物面積 (平方公尺)
    "main_area",          # 主建物面積
    "auxiliary_area",     # 附屬建物面積
    "balcony_area",       # 陽台面積
    "land_area",          # 土地面積
    "building_age",       # 屋齡（計算方式見下方說明）
    "floor",              # 樓層
    "total_floors",       # 總樓層
    "rooms",              # 房數
    "halls",              # 廳數
    "bathrooms",          # 衛浴數
    "common_area_ratio",  # 公設比
]

**[已研究] 屋齡特徵完善度評估：★★★★☆ (4/5)**

現有特徵覆蓋基礎、非線性、類別效應；建議新增以下3個特徵以達 5/5：

| 優先級 | 特徵 | 公式 | 理由 |
|-------|-----|------|------|
| **P1** | `is_post_2003` | `completion_year >= 2003` | 921地震後建築法規變更，結構安全性提升 |
| **P2** | `is_shin_gu_wu` | `10 <= age <= 20` | 新古屋市場溢價（折舊緩、仍有現代設施） |
| **P3** | `age_building_type` | `age × type_encoded` | 不同建物類型折舊曲線不同（透天折舊慢）|

**不建議新增**：Spline特徵（梯度提升樹已能學習非線性）、都更潛力（台灣都更極慢）、翻新指標（無資料來源）

**[研究結論] 特徵工程最終建議**

經深入研究後，針對ML模型品質提升進行以下評估：

| 特徵 | 建議 | 理由 | 預期SHAP重要性 |
|-----|------|------|---------------|
| `is_post_2003` | ✓ 保留 | 921地震後建築法規變更，結構安全性提升 | 中-高 |
| `is_shin_gu_wu` | ✓ 保留 | 新古屋(10-20年)市場溢價確實存在，台灣房市特有現象 | 中 |
| `age_building_type` | ✓ 保留 | 透天/公寓/大樓折舊曲線不同，交互項能捕捉此效應 | 中 |
| `floor_4_penalty` | ✗ 刪除 | 現代購房者忌諱減少，SHAP驗證後若<1%則移除 | 低 |
| `urban_renewal_potential` | ✗ 已刪除 | 都更極慢(10-30年)，投資價值低 | - |

**待定特徵（需驗證數據可用性）**:

| 特徵 | 條件 | 說明 |
|-----|------|------|
| `is_corner_unit` | 591資料有此欄位 | 邊間通常溢價3-5% |
| `parking_type_interaction` | 車位類型完整 | 平面/機械車位與總價的交互效應 |

**最終決策**:
1. 保留現有3個建議特徵 (`is_post_2003`, `is_shin_gu_wu`, `age_building_type`)
2. 刪除 `floor_4_penalty` (現代購房者忌諱已減少)
3. 待SHAP分析後再決定是否新增 `is_corner_unit` 和 `parking_type_interaction`

> **驗證計劃**: 訓練後使用SHAP分析所有特徵重要性，移除重要性<1%的特徵以減少過擬合風險。

# 屋齡相關特徵（強化版）
AGE_FEATURES = [
    "building_age",           # 基礎屋齡
    "building_age_squared",   # 非線性效應：age^2
    "building_age_log",       # 遞減邊際效應：log1p(age)
    "is_new_building",        # 全新房標記：age <= 5
    "age_category",           # 類別編碼（見下方定義）
]

# 台灣市場標準屋齡分類
AGE_CATEGORIES = {
    "new": (0, 10),           # 新屋
    "slightly_old": (11, 20), # 新古屋
    "old": (21, 30),          # 老屋
    "very_old": (31, 40),     # 老舊
    "aged": (41, 50),         # 高齡
    "ancient": (51, float('inf'))  # 超高齡
}

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 2.4
>
> `compute_age_features` 和 `encode_community` 函數。
> 計算屋齡衍生特徵（squared, log, category）和時序安全的社區 Target Encoding。
```

#### 3.2.2 類別特徵

**[已優化]** 新增社區作為高基數類別特徵：

```python
CATEGORICAL_FEATURES = [
    "district",           # 鄉鎮市區 (Target encoding)
    "building_type",      # 建物型態 (大樓/華廈/公寓/透天，One-hot)
    "parking_type",       # 車位類別 (Target encoding)
    "use_zone",           # 使用分區 (Target encoding)
    "community",          # 社區名稱 (Target encoding，新增)
]
```

**社區編碼注意事項**:
- 使用 Target Encoding（高基數類別）
- 交易數 < 5 的社區降級為區域平均
- 使用時序 Target Encoding 防止洩露
- 空值處理為 "Unknown" 類別

**屋齡分類說明**（已在 3.2.1 實現）：
- 0-10年：新屋
- 11-20年：新古屋
- 21-30年：老屋
- 31-40年：老舊
- 41-50年：高齡
- 51年以上：超高齡

**時間因素處理**（已在 2.2.6 實現）：
- 使用 `original_construction_year` 計算屋齡
- 訓練時：`transaction_date.year - original_construction_year`
- 預測時：`prediction_date.year - original_construction_year`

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
"age_district_interaction" = building_age * district_encoded  # 保留
# 精華區老屋仍有投資價值（都更潛力、土地增值等）
# 此交互特徵可捕捉區位對屋齡價值的調節效應

"floor_total_interaction" = floor_ratio * total_floors
# 8/15 (中層) vs 8/30 (高樓低層) 不同價值

# [已刪除] urban_renewal_potential
# 理由: 台灣都更極為緩慢（10-30年），投資價值低
# 且都更潛力在整體房地產中極為稀少
```

#### 3.2.4 市場動量特徵

**[已優化]** 保留連續價格趨勢數值：

```python
# 近期平均價 (防止時間洩露：只用訓練資料)
"district_avg_3m"       # 近3月該區平均單價
"district_avg_6m"       # 近6月該區平均單價
"district_avg_12m"      # 近12月該區平均單價
"district_type_avg_3m"  # 近3月該區同類型平均

# 價格趨勢（保留連續數值，不壓縮為類別）
"price_trend" = (district_avg_3m / district_avg_6m) - 1
# > 0 表示上漲趨勢，< 0 表示下跌趨勢
# 保留原始數值以支援未來ML訓練和統計分析

"price_trend_3m_12m" = (district_avg_3m / district_avg_12m) - 1  # 新增
# 捕捉更長期的趨勢變化

# [已刪除] price_trend_signal (類別版本)
# 理由: 壓縮為離散類別會損失資訊，連續數值更適合ML訓練
```

#### 3.2.5 季節性與政策信號

**[已研究]** 季節性編碼建議：維持當前三角函數

```python
# 季節性（維持三角函數編碼）
# 理由: 房地產季節性單純（年度週期為主），高階Fourier易過擬合
"month_sin" = sin(2π * month / 12)
"month_cos" = cos(2π * month / 12)
"quarter_sin" = sin(2π * quarter / 4)
"quarter_cos" = cos(2π * quarter / 4)

# 政策信號（暫時保留，使用SHAP驗證重要性）
# 建議:
# 1. 暫時保留於訓練中
# 2. 訓練後使用 SHAP 分析重要性
# 3. 若重要性 < 1%，考慮刪除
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

**[已優化]** 多範圍估計器經研究後進行以下強化：
1. **擴展為9種預測模式**: 增加30m、50m、200m半徑範圍
2. **ML增強本地預測**: 結合全域ML與本地核回歸
3. **空間Kriging**: 用於半徑模式的空間自相關建模
4. **貝葉斯範圍融合**: 根據各範圍精度自動加權組合

**時間因素處理原則**（重要！）:
- 所有預測必須使用 `prediction_date` 參數（使用者使用App的時間）
- 屋齡計算: `prediction_date.year - original_construction_year`
- 交易新近度: `prediction_date - transaction_date`
- 不可使用 `datetime.now()` 或系統時間

#### 3.3.1 九種預測範圍

```python
class PredictionScope(Enum):
    ML_ENSEMBLE = "ml_ensemble"      # ML模型 (全域)
    COMMUNITY = "community"          # 社區模式
    RADIUS_30M = "radius_30m"        # 半徑 30m（新增）
    RADIUS_50M = "radius_50m"        # 半徑 50m（新增）
    RADIUS_100M = "radius_100m"      # 半徑 100m
    RADIUS_200M = "radius_200m"      # 半徑 200m（新增）
    RADIUS_300M = "radius_300m"      # 半徑 300m
    RADIUS_500M = "radius_500m"      # 半徑 500m
    ROAD_SECTION = "road_section"    # 路段模式
```

#### 3.3.2 ML增強的本地範圍預測

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 3.3
>
> MLEnhancedMultiScopeEstimator：結合全域ML預測與本地核加權殘差調整。
> 公式：final = ML預測 + Σ(w_i × 殘差_i)

#### 3.3.3 空間Kriging估計器

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 3.4
>
> SpatialKrigingEstimator：基於Kriging的空間估計，捕捉空間自相關性，提供原則性不確定性估計。
> 適用於半徑模式（100m-500m）和數據密集區域。

#### 3.3.4 貝葉斯範圍融合

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 4.3

```python
class BayesianScopeFusion:
    """
    多範圍預測的貝葉斯融合

    核心思想:
    每個範圍提供 likelihood（以精度加權）
    高精度（低變異數）範圍自動獲得高權重

    公式:
    fused_precision = Σ(scope_precision_i)
    fused_mean = Σ(scope_precision_i × scope_mean_i) / fused_precision

    其中 precision = 1 / variance
    """

    def fuse(self, scope_predictions: dict) -> dict:
        """
        融合多範圍預測

        參數:
        scope_predictions = {
            "community": {"mean": 50.0, "std": 5.0, "n_eff": 12},
            "radius_100m": {"mean": 48.0, "std": 3.0, "n_eff": 25},
            ...
        }
        """
        precisions = {}
        weighted_means = {}

        for scope, pred in scope_predictions.items():
            if pred["n_eff"] < 3:  # 跳過樣本不足的範圍
                continue

            precision = 1 / (pred["std"] ** 2)
            precisions[scope] = precision
            weighted_means[scope] = precision * pred["mean"]

        total_precision = sum(precisions.values())
        fused_mean = sum(weighted_means.values()) / total_precision
        fused_std = np.sqrt(1 / total_precision)

        return {
            "fused_mean": fused_mean,
            "fused_std": fused_std,
            "scope_weights": {s: p/total_precision for s, p in precisions.items()},
        }
```

#### 3.3.5 時間感知的核權重計算

**[已優化]** 核權重計算已強化時間因素處理：
1. **prediction_date**: 必須使用使用者App使用時間（非系統時間）
2. **屋齡核**: 使用預測時屋齡（prediction_date.year - original_construction_year）
3. **建造年代核**: 考慮相似年代建築特性
4. **交易新近度**: prediction_date - transaction_date

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 3.5
>
> TemporallyAwareKernel：考量交易新近度、預測時屋齡、建造年代相似度三個時間維度。
> 包含自適應帶寬縮放和類別特徵乘數。重要：使用 prediction_date 而非 datetime.now()!

#### 3.3.6 置信區間 (兩層法)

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

#### 3.3.7 Kish 有效樣本量

```python
def kish_effective_n(weights: np.ndarray) -> float:
    """Kish 有效樣本量: (Σw)² / Σ(w²)

    用於處理不等權重 — 若所有權重相等，n_eff = n
    """
    w_sum = weights.sum()
    w_sq_sum = (weights ** 2).sum()
    return w_sum ** 2 / w_sq_sum
```

#### 3.3.8 品質等級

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

**[已優化]** 貝葉斯系統強化：時間感知先驗、階層式結構、區域增長率

#### 3.4.1 時間感知的先驗分佈

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 4.1

```python
class TemporalBayesianEstimator:
    """
    時間感知的貝葉斯估計器

    改進:
    1. 區域特定增長率（從數據學習）
    2. 時間衰減的歷史統計
    3. 預測時間點感知的先驗選擇
    """

    def __init__(self, half_life_days=730):  # 2年半衰期
        self.half_life_days = half_life_days
        self.district_growth_rates = {}

    def compute_district_growth_rates(self, transaction_df):
        """從歷史數據估計各區年增長率"""
        for district in transaction_df["district"].unique():
            district_data = transaction_df[transaction_df["district"] == district]

            if len(district_data) < 20:
                self.district_growth_rates[district] = 0.03  # 預設3%
                continue

            # 對數線性回歸
            X = (district_data["transaction_date"] - district_data["transaction_date"].min()).dt.days.values.reshape(-1, 1)
            y = np.log(district_data["price_per_ping"].values)

            model = LinearRegression()
            model.fit(X, y)

            # 年化增長率，限制在 [-10%, +15%]
            annual_rate = np.exp(model.coef_[0] * 365) - 1
            self.district_growth_rates[district] = np.clip(annual_rate, -0.10, 0.15)

    def compute_time_adjusted_prior(
        self, district, building_type, prediction_date, transaction_df
    ):
        """
        時間調整的先驗

        1. 使用時間衰減加權計算歷史統計
        2. 根據中位數交易日期與預測日期的差異調整
        3. 使用區域增長率外推
        """
        # 篩選相關交易
        mask = (transaction_df["district"] == district) & \
               (transaction_df["building_type"] == building_type)
        relevant = transaction_df[mask]

        if len(relevant) < 5:
            # 降級為區域級先驗
            relevant = transaction_df[transaction_df["district"] == district]

        # 時間衰減加權
        days_ago = (prediction_date - relevant["transaction_date"]).dt.days
        weights = np.exp(-0.693 * days_ago / self.half_life_days)

        # 加權統計
        weighted_mean = np.average(relevant["price_per_ping"], weights=weights)
        weighted_var = np.average(
            (relevant["price_per_ping"] - weighted_mean) ** 2, weights=weights
        )

        # 時間外推調整
        median_transaction_date = relevant["transaction_date"].median()
        years_forward = (prediction_date - median_transaction_date).days / 365
        growth_rate = self.district_growth_rates.get(district, 0.03)
        time_adjusted_mean = weighted_mean * (1 + growth_rate) ** years_forward

        return {
            "prior_mean": time_adjusted_mean,
            "prior_std": np.sqrt(weighted_var),
            "growth_rate": growth_rate,
            "years_forward": years_forward,
        }
```

#### 3.4.2 階層式先驗結構

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 4.2

```python
"""
先驗階層結構:

Level 1: 城市級（最弱先驗）
    ↓
Level 2: 區域級
    ↓
Level 3: 區域+建物類型
    ↓
Level 4: 社區級（最強先驗）

每層向上一層收縮（shrinkage），防止過度擬合
"""

class HierarchicalPrior:
    def __init__(self, shrinkage_strength=0.3):
        self.shrinkage = shrinkage_strength

    def compute_shrunk_prior(self, level_stats, parent_stats):
        """
        向父層收縮的先驗

        shrunk_mean = (1 - λ) × local_mean + λ × parent_mean

        λ（收縮強度）隨本地樣本量減少而增加
        """
        local_n = level_stats["n"]
        adaptive_shrinkage = self.shrinkage * (1 / (1 + local_n / 20))

        shrunk_mean = (
            (1 - adaptive_shrinkage) * level_stats["mean"] +
            adaptive_shrinkage * parent_stats["mean"]
        )

        # 變異數也收縮
        shrunk_var = (
            (1 - adaptive_shrinkage) * level_stats["var"] +
            adaptive_shrinkage * parent_stats["var"]
        )

        return {"mean": shrunk_mean, "var": shrunk_var}
```

#### 3.4.3 自適應加權 (Sigmoid調度)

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

#### 3.4.4 後驗調整

```python
def compute_posterior(prior, likelihood, n_samples):
    """
    貝葉斯後驗計算

    posterior = prior_weight × prior + likelihood_weight × likelihood
    """
    w = adaptive_weight(n_samples)

    # 後驗均值
    posterior_mean = (1 - w) * prior["mean"] + w * likelihood["mean"]

    # 後驗變異數（考慮兩者的不確定性）
    posterior_var = (1 - w)**2 * prior["var"] + w**2 * likelihood["var"]

    return {
        "mean": posterior_mean,
        "std": np.sqrt(posterior_var),
        "prior_weight": 1 - w,
        "likelihood_weight": w,
    }
```

#### 3.4.5 殘差校準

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

#### 4.1.2 投資分析層（與價格預測分離）

**[架構重構]** 價格預測與投資分析分離：

```
新架構:

第一層: 純價格預測（無調整因子）
├── 多範圍核回歸估計
├── ML集成預測
├── 貝葉斯融合
└── 輸出: 預測價格 + 信賴區間

第二層: 投資分析（獨立）
├── 急迫度分類（僅供顯示和篩選）
├── 本地價格趨勢（定量計算）
├── 仲介資訊（僅供參考）
├── 價格差異分析
└── 輸出: 投資建議 + 議價提示
```

**A. 上架急迫度分類（僅供顯示，不調整價格）**

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.1
>
> ListingUrgencyTier 枚舉和 classify_urgency 函數：根據真實上架天數分類物件急迫度。
> 重要：此分類僅供UI顯示和篩選，不應影響預測價格！

**B. 本地價格趨勢（定量計算）**

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.2
>
> LocalMarketTrend 資料類別和 calculate_local_market_trend 函數：使用時間衰減加權線性回歸
> 計算年化趨勢百分比（取代舊版類別式市場溫度）。trend_value 正值=上漲，負值=下跌。

**C. 仲介數量（僅供參考，不調整價格）**

```python
@dataclass
class AgentInfo:
    """
    仲介資訊 - 僅供參考

    重要: 仲介數量不是可靠的急售指標！
    只有真實上架日期才能預測賣家急迫度
    """
    agent_count: int
    note: str

def get_agent_info(agent_count: int) -> AgentInfo:
    """獲取仲介資訊（僅供參考）"""
    if agent_count == 1:
        note = "獨家代理"
    elif agent_count <= 3:
        note = "多家代理"
    else:
        note = f"{agent_count}家仲介刊登，參考資訊"

    return AgentInfo(agent_count, note)
```

**D. 降價次數（整合至投資分析）**

```python
# 降價次數作為投資分析參考，非價格調整因子
def analyze_price_drops(price_drop_count: int, drop_amounts: list) -> dict:
    """分析降價歷史"""
    return {
        "drop_count": price_drop_count,
        "total_drop_pct": sum(drop_amounts) / initial_price if drop_amounts else 0,
        "negotiation_hint": (
            "多次降價，議價意願高" if price_drop_count >= 3
            else "有降價紀錄" if price_drop_count >= 1
            else "尚未降價"
        ),
    }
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

**[已優化]** 使用多範圍預測，移除硬性安全限制：

```python
def compute_bid_strategy(
    asking_price: float,
    scope_predictions: dict,  # 多範圍預測結果
    fused_prediction: dict,   # 貝葉斯融合預測
    urgency_info: ListingUrgencyInfo,
    local_trend: LocalMarketTrend,
) -> BidStrategy:
    """
    基於多範圍預測計算出價策略

    bid_base = fused_prediction["mean"] (貝葉斯融合預測)

    輸出多範圍比較:
    - ML預測: scope_predictions["ml_ensemble"]
    - 社區預測: scope_predictions["community"]
    - 100m預測: scope_predictions["radius_100m"]
    - ...等9種範圍預測
    - 融合預測: fused_prediction["fused_mean"]
    """
    bid_base = fused_prediction["fused_mean"]
    uncertainty = fused_prediction["fused_std"]

    # 基於不確定性計算出價範圍
    bid_low = bid_base - 1.5 * uncertainty   # 保守出價
    bid_high = bid_base - 0.3 * uncertainty  # 積極出價
    recommended = bid_base - 0.8 * uncertainty  # 建議出價

    # [已移除] 硬性安全限制
    # 改為提醒但不限制
    warnings = []
    if bid_low < asking_price * 0.70:
        warnings.append("提醒: 出價低於開價70%，可能被視為無誠意")
    if bid_high > asking_price * 0.98:
        warnings.append("提醒: 出價接近開價，議價空間有限")
    """
```

### 4.3 投資計算器（凍結功能）

> **[凍結]** 以下功能與專案主要目標（物件排名）較無關，暫不開發。
> **參見獨立檔案**: [FROZEN_FEATURES.md](./FROZEN_FEATURES.md)
>
> 包含：
> - 4.3.1 台灣稅務規則 (房地合一稅2.0)
> - 4.3.2 租賃投報率計算
> - 4.3.3 翻轉邊際利潤計算

### 4.4 本地市場趨勢分析

**[已重構]** 改為定量的本地價格趨勢計算（參見 4.1.2 LocalMarketTrend）

**[已研究] 市場趨勢的多維度應用價值**

市場趨勢在專案中有以下延伸應用：

#### A. ML 訓練強化

**[已完成規劃]** 趨勢特徵整合至 `LocalMarketTrend` 資料結構

| 特徵 | 公式 | 用途 | 最低樣本 |
|-----|------|------|---------|
| `price_trend` | (mean_3m - mean_6m) / mean_6m | 短期趨勢 | n_eff ≥ 5 |
| `price_trend_3m_12m` | (mean_3m - mean_12m) / mean_12m | 長期趨勢 | n_eff ≥ 5 |
| `momentum_acceleration` | (trend_3m - trend_6m) / Δt | 偵測趨勢反轉 | n_eff ≥ 8 |
| `trend_consistency` | 1.0 - min(CV, 1.0) | 排名信心加權 | n_eff ≥ 5 |
| `cross_district_rank` | (trend - min) / (max - min) | ML正規化特徵 | 全區計算 |

```python
# CV = std(滾動趨勢) / |mean_trend|
# 整合至 LocalMarketTrend.to_feature_dict() 方法
```

#### B. 排名系統強化（最具價值！）

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.3
>
> TrendAdjustedRanking 類別：根據本地價格趨勢調整排名分數。
> 核心邏輯：上漲區域的便宜物件更有價值（增值潛力），下跌區域需謹慎。

#### C. 價格預測強化

- 在貝葉斯先驗調整中已使用區域增長率
- 建議：動態帶寬調整（市場波動大時加寬帶寬）
- 建議：趨勢外推限制（避免過度外推，限制在±10%/年）

#### D. 趨勢穩定性指標（用於排名信心調整）

```python
def compute_trend_stability(lat, lon, radius_m, transaction_df, prediction_date) -> float:
    """
    穩定趨勢 = 高信心排名
    波動趨勢 = 低信心排名（標記需審慎）

    Returns: 穩定性分數 0.0-1.0
    """
    # 計算滾動趨勢的標準差
    # 低標準差 = 穩定趨勢 = 高分
    pass
```

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.4
>
> MarketTrendAnalyzer 類別：本地市場趨勢分析器（定量版），取代舊版類別式市場溫度。
> 包含 analyze() 方法返回連續數值趨勢，以及 get_negotiation_hint() 提供議價建議。

---

## 五、排名系統

**[已研究優化]** 新增統一投資分數與多種排名模式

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

### 5.2 九模式加權排名

**[已完成整合]** 貝葉斯融合已完成整合，採用 Strategy + Factory 模式

#### 5.2 統一預測引擎 (UnifiedPredictionEngine)

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 5.3
>
> 完整實作包含：IPredictionStrategy/IFusionStrategy/IRankingStrategy 介面、
> ScopePrediction/FusedPrediction/UnifiedPredictionResult 資料類別、
> MLEnsembleStrategy/KernelRegressionStrategy 策略實作、
> BayesianFusionStrategy 融合策略、PredictionEngineFactory 工廠、
> PredictionEngine 核心引擎及品質指標計算。

**架構決策：** 採用 Strategy + Factory 模式
- 穩健性：各策略獨立可測試
- 可擴展：新增預測模式無需修改引擎
- 易維護：職責明確分離
- 解耦：策略間無直接依賴

#### 5.2.1 整合排名引擎 (IntegratedRankingEngine)

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 5.4
>
> IntegratedRankingEngine 類別：整合貝葉斯融合的排名引擎，使用 PredictionEngine 取得預測，
> 計算差價百分比並依信心度調整分數，最後按 adjusted_diff_pct 排序（負值=便宜，排前面）。

#### 5.2.2 基礎權重配置（Fallback用）

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 7.3
>
> SCOPE_WEIGHTS 字典：9種預測模式的基礎權重配置，僅作為 Fallback。
> 建議優先使用 BayesianFusionStrategy（根據精度自動調整權重）。

#### 5.2.3 排名系統ML整合

**[已完成]** 採用方案C：貝葉斯模型平均

- 實現位置: Section 3.3.4 `BayesianScopeFusion`
- 整合位置: Section 5.2 `BayesianFusionStrategy`
- 優點: 根據各模式不確定性自動加權，高精度模式自動獲得高權重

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

### 5.4 異常檢測與一致性分數

**[已優化]** 顯示所有預測，標示不一致，並解釋可能原因

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 5.5
>
> INCONSISTENCY_REASONS 常數和 compute_consistency_score 函數：
> 分析預測一致性，判斷不一致類型（high_local_variance、scope_disagreement、ml_vs_local、low_data），
> 並提供使用者可理解的解釋和建議。閾值：std > 15% 視為不一致。

### 5.5 報告生成格式

**[已完成] 雙軌報告架構**

報告輸出分為三層，支援不同使用場景：
- **Layer 1: Core Data Layer (JSON)** - 結構化數據，供所有前端消費
- **Layer 2: Developer Report (Excel)** - 人類可讀格式，包含除錯資訊
- **Layer 3: App Integration API (REST/GeoJSON)** - App 消費格式，支援地圖顯示

#### 5.5.1 核心資料模型

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 5.6
>
> RankingDataModel 核心資料類別（Layer 1 - Source of Truth）：
> 包含 metadata、listings、statistics、scope_summaries 屬性，
> 以及 to_json()、to_developer_excel()、to_geojson() 輸出方法。

#### 5.5.2 Excel 報告生成器

```python
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows

class ExcelReportGenerator:
    """
    專業級 Excel 報告生成器

    功能：
    - 條件格式（顏色標記好/壞物件）
    - 超連結（直接開啟591頁面）
    - 多工作表（摘要、詳細、統計）
    - 凍結標題列 + 自動欄寬
    """

    def generate(self, rankings: list, output_path: str, prediction_date: datetime) -> str:
        wb = Workbook()

        # 工作表 1: 摘要統計
        ws_summary = wb.active
        ws_summary.title = "摘要"
        self._build_summary_sheet(ws_summary, rankings, prediction_date)

        # 工作表 2: Top 50 推薦
        ws_top = wb.create_sheet("Top 50 推薦")
        self._build_ranking_sheet(ws_top, rankings[:50], include_links=True)

        # 工作表 3: 完整清單
        ws_full = wb.create_sheet("完整清單")
        self._build_ranking_sheet(ws_full, rankings, include_links=True)

        # 工作表 4: 需審視物件
        ws_inconsistent = wb.create_sheet("需審視物件")
        inconsistent = [r for r in rankings if r.get("is_inconsistent")]
        self._build_ranking_sheet(ws_inconsistent, inconsistent, include_links=True)

        wb.save(output_path)
        return output_path

    def _build_ranking_sheet(self, ws, rankings, include_links=True):
        headers = ["排名", "591連結", "地址", "社區", "坪數", "開價(萬)",
                   "預測價(萬)", "差價%", "一致性", "急迫度", "本地趨勢", "品質等級"]

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="4472C4")

        for row_idx, r in enumerate(rankings, 2):
            ws.cell(row=row_idx, column=1, value=r.get("rank"))

            if include_links and r.get("url"):
                cell = ws.cell(row=row_idx, column=2, value="開啟591")
                cell.hyperlink = r["url"]
                cell.font = Font(color="0563C1", underline="single")

            ws.cell(row=row_idx, column=3, value=r.get("address", ""))
            ws.cell(row=row_idx, column=4, value=r.get("community", ""))
            ws.cell(row=row_idx, column=5, value=r.get("area_ping", 0))
            ws.cell(row=row_idx, column=6, value=r.get("asking_price", 0))
            ws.cell(row=row_idx, column=7, value=r.get("predicted_price", 0))

            # 差價% - 條件格式
            diff_cell = ws.cell(row=row_idx, column=8, value=r.get("diff_pct", 0))
            diff_val = r.get("diff_pct", 0)
            if diff_val < -10:
                diff_cell.fill = PatternFill("solid", fgColor="92D050")  # 深綠
            elif diff_val < 0:
                diff_cell.fill = PatternFill("solid", fgColor="C6EFCE")  # 淺綠
            elif diff_val > 10:
                diff_cell.fill = PatternFill("solid", fgColor="FF6B6B")  # 紅

            consistency = "✓ 穩定" if not r.get("is_inconsistent") else "⚠ 不一致"
            ws.cell(row=row_idx, column=9, value=consistency)
            ws.cell(row=row_idx, column=10, value=r.get("urgency_label", ""))
            ws.cell(row=row_idx, column=11, value=f"{r.get('local_trend', 0):.1f}%/年")
            ws.cell(row=row_idx, column=12, value=r.get("quality_grade", ""))

        ws.freeze_panes = "A2"
```

#### 5.5.3 App 整合 API

```python
from fastapi import FastAPI, Query

app = FastAPI()

@app.get("/api/rankings")
async def get_rankings(
    district: str = None,
    min_score: float = None,
    limit: int = Query(default=50, le=100),
):
    """Rankings API - 供 App 前端使用"""
    data = load_latest_ranking()
    filtered = apply_filters(data, district, min_score)
    return paginate(filtered, limit)

@app.get("/api/map/geojson")
async def get_map_data():
    """GeoJSON API - 供互動地圖使用"""
    data = load_latest_ranking()
    return data.to_geojson()
```

#### 5.5.4 Markdown 報告（保留用於 Git 追蹤）

```markdown
# 591房屋廣告排名報告

生成時間: 2026-02-06 14:30:00
預測時間點: 2026-02-06（用於屋齡計算）
總廣告數: 279
可預測廣告數: 278

## 各模式預測統計
| 模式 | 可預測數 | 平均n_eff | 平均差價% | 差價std |
|------|----------|-----------|-----------|---------|
| ML模型 | 278 | - | -5.2% | 8.3% |
| 社區模式 | 45 | 18.5 | -3.8% | 6.2% |
| 30m | 89 | 8.2 | -4.1% | 9.5% |
| 50m | 156 | 12.3 | -4.5% | 7.8% |
| 100m | 234 | 22.1 | -5.0% | 6.9% |
| 200m | 267 | 35.4 | -5.1% | 6.5% |
| 300m | 274 | 48.2 | -5.3% | 6.1% |
| 500m | 278 | 72.5 | -5.4% | 5.8% |
| 路段 | 178 | 25.6 | -4.8% | 7.2% |
| 融合預測 | 278 | - | -4.9% | 5.5% |

## Top 10 綜合排名（增強版）
| 排名 | 591連結 | 地址 | 社區 | 坪數 | 單價(萬/坪) | 開價(萬) | ML預測 | 社區預測 | 100m預測 | 融合預測 | 差價% | 一致性 | 真實上架日 | 急迫度 | 本地趨勢 |
|------|---------|------|------|------|-------------|----------|--------|----------|----------|----------|-------|--------|------------|--------|----------|
| 1 | [連結](url) | 中壢區XX路 | XX社區 | 35坪 | 28.0 | 980 | 1150 | 1120 | 1180 | 1150 | -14.8% | ✓穩定 | 2024/01/15 | 滯銷 | +3.2%/年 |
| 2 | [連結](url) | ... | ... | 42坪 | 25.5 | 1070 | 1180 | - | 1220 | 1195 | -10.5% | ⚠不一致 | 2024/02/01 | 老化 | +2.1%/年 |

## 不一致物件詳細說明
### 物件 #2 (ID: xxx)
- **不一致類型**: scope_disagreement（不同範圍預測差異大）
- **可能原因**:
  - 社區與周邊價格落差
  - 物件特殊（頂樓、一樓、特殊格局）
  - 數據不足導致某些模式不可靠
- **建議**: 參考多個模式，取較保守估計
```

### 5.6 預測與排名系統完整參考

> **重要概念**: 9種預測範圍 (Section 3.3.1) 直接產生 9種對應排名方式。
> 每種預測範圍 → 計算 diff_pct → 依 diff_pct 排序 = 該範圍的排名

---

#### 5.6.1 核心對照表: 9種預測範圍 ↔ 9種排名方式

##### Layer 1: 9種預測範圍 (9 Prediction Scopes)

來源: Section 3.3.1 `PredictionScope` Enum

| # | Scope Code | 預測範圍 | Data Source | Min n_eff | 適用場景 |
|---|------------|----------|-------------|-----------|----------|
| 1 | ML_ENSEMBLE | ML模型預測 | 全域訓練資料 | N/A | 全市比較基準 |
| 2 | COMMUNITY | 社區模式 | 同社區交易 | 5 | 大型社區分析 |
| 3 | RADIUS_30M | 30m半徑 | 30m內交易 | 3 | 同棟/鄰棟比較 |
| 4 | RADIUS_50M | 50m半徑 | 50m內交易 | 5 | 緊鄰物件比較 |
| 5 | RADIUS_100M | 100m半徑 | 100m內交易 | 8 | 標準本地分析 |
| 6 | RADIUS_200M | 200m半徑 | 200m內交易 | 12 | 鄰里分析 |
| 7 | RADIUS_300M | 300m半徑 | 300m內交易 | 15 | 小區域分析 |
| 8 | RADIUS_500M | 500m半徑 | 500m內交易 | 20 | 區域分析 |
| 9 | ROAD_SECTION | 路段模式 | 同路段交易 | 5 | 商圈/主幹道分析 |

##### Layer 2: 9種對應排名方式 (9 Scope-Based Rankings)

**排名公式**: `diff_pct = (asking_price - scope_predicted_price) / scope_predicted_price × 100`
**排序規則**: `diff_pct ASC` (最負值 = 最便宜 = 排名 #1)

| # | 排名方式 | Ranking Method | 公式 | 使用時機 |
|---|----------|----------------|------|----------|
| 1 | ML模型排名 | ML Ranking | (開價 - ML預測) / ML預測 × 100 | 全域比較，無本地資料時 |
| 2 | 社區排名 | Community Ranking | (開價 - 社區預測) / 社區預測 × 100 | 比較同社區物件 |
| 3 | 30m排名 | Radius 30m Ranking | (開價 - 30m預測) / 30m預測 × 100 | 同棟比較（資料稀少） |
| 4 | 50m排名 | Radius 50m Ranking | (開價 - 50m預測) / 50m預測 × 100 | 緊鄰比較 |
| 5 | 100m排名 | Radius 100m Ranking | (開價 - 100m預測) / 100m預測 × 100 | **標準推薦模式** |
| 6 | 200m排名 | Radius 200m Ranking | (開價 - 200m預測) / 200m預測 × 100 | 鄰里比較 |
| 7 | 300m排名 | Radius 300m Ranking | (開價 - 300m預測) / 300m預測 × 100 | 擴展區域比較 |
| 8 | 500m排名 | Radius 500m Ranking | (開價 - 500m預測) / 500m預測 × 100 | 區域行情比較 |
| 9 | 路段排名 | Road Section Ranking | (開價 - 路段預測) / 路段預測 × 100 | 同路段比較 |

---

#### 5.6.2 進階組合排名 (Additional Combined Rankings)

這些排名模式結合多個預測範圍，使用不同策略：

| 代碼 | 組合方式 | 公式 | 目標使用者 | 預設 |
|------|----------|------|------------|------|
| A | 統一投資分數 | 0.50×diff + 0.25×trend + 0.15×urgency + 0.10×consistency | 平衡型（預設） | ✓ |
| B | 貝葉斯融合 | 精度加權融合所有可用範圍 | 資料導向型 | |
| C | 安全邊際 | (mean - 1.0×std - 開價) / 開價 | 保守型 | |
| D | 快速成交 | urgency × (-diff_pct) | 積極型 | |
| E | 趨勢調整 | diff_pct × (1 + local_trend) | 成長型 | |

##### 統一投資分數實作 (建議預設)

```python
def compute_unified_investment_score(
    price_diff_pct: float,    # 價差百分比 (負值=便宜)
    trend_value: float,       # 本地趨勢 (年化%)
    urgency_score: float,     # 急迫度分數 (0-1)
    consistency_score: float, # 多範圍一致性分數 (0-1)
) -> float:
    # 正規化到 0-100 分
    norm_price = max(0, min(100, 50 - price_diff_pct * 2))  # -25% → 100分
    norm_trend = max(0, min(100, 50 + trend_value * 5))     # +10% → 100分
    return (0.50 * norm_price + 0.25 * norm_trend +
            0.15 * urgency_score * 100 + 0.10 * consistency_score * 100)
```

---

#### 5.6.3 使用者預測模式選擇 (User Prediction Mode Selection)

系統提供 **兩種預測模式**，使用者可於 UI 自由切換：

| 模式 | 說明 | 選擇方式 | 排名基準 |
|------|------|----------|----------|
| **Mode A: 個別範圍預測** | 使用單一範圍的預測價格 | Dropdown 選擇9種之一 | 該範圍的 diff_pct |
| **Mode B: 綜合預測 (預設)** | 融合多範圍的組合預測 | Chip buttons 選擇5種之一 | 組合方法的 score/diff |

**UI 行為邏輯**:

| 動作 | 實作 |
|------|------|
| **預設模式** | 綜合預測 → 統一投資分數 (A) |
| **模式切換** | Radio buttons: [● 綜合預測] [○ 個別範圍] |
| **綜合預測選擇** | 5 chips: [統一投資分數✓] [貝葉斯融合] [安全邊際] [快速成交] [趨勢調整] |
| **個別範圍選擇** | Dropdown: ML模型 / 社區 / 30m~500m半徑 / 路段 |
| **物件詳情頁** | 顯示所有14種排名 (9個別 + 5綜合) |

> **UI Mockup**: See USER_REQUIREMENTS_ANALYSIS.md Section 3 Need #4

---

#### 5.6.4 風險調整排名 (進階)

| 模式 | 公式 | 用途 |
|-----|------|------|
| 安全邊際排名 | `(mean - 0.67×std - 開價) / 開價` | 保守投資者優先 |
| VaR過濾 | `VaR_95 = mean - 1.645×std` | 僅顯示 VaR_95 > 開價 |
| 信心加權 | `score × consistency` | 穩定預測優先 |

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 7.4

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

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 7.5
>
> 系統所有閾值參數彙總，包含：
> - 資料品質（價格範圍、屋齡上限）
> - 核回歸帶寬與衰減參數
> - Bootstrap 置信區間設定
> - 品質等級門檻（A/B/C）
> - 急迫度與投報率閾值
> - 一致性檢測閾值

---

## 七、代碼模板

> **參見獨立檔案**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md)
>
> 包含九大類別模板（v1.2.0 重構版）：
> 1. 數據處理模板（1.1-1.8）
> 2. ML模型模板（2.1-2.4）
> 3. 估計器模板（3.1-3.5）
> 4. 貝葉斯系統模板（4.1-4.2）
> 5. 排名系統模板（5.1-5.6）
> 6. 驗證工具模板（6.1-6.2）
> 7. 配置模板（7.1-7.5）
> 8. 資料庫Schema模板（8.1-8.3）
> 9. 投資分析模板（9.1-9.4）

---

## 八、注意事項與最佳實踐

### 8.1 時間洩露防護

**[已驗證]** 以下論述經專業驗證為正確，並新增自動檢查工具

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

#### 8.1.1 時間洩露自動檢查工具 (TemporalLeakageChecker)

> **完整模板**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 6.1

```python
class TemporalLeakageChecker:
    """
    時間洩露自動檢測工具

    在每次訓練前執行，確保無洩露
    """

    # 特徵回溯期配置（天數）
    FEATURE_LOOKBACK = {
        "district_avg_3m": 90,
        "district_avg_6m": 180,
        "district_avg_12m": 365,
        "price_trend": 180,
        "price_trend_3m_12m": 365,
    }

    def check_leakage(
        self,
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
        feature_columns: list,
        date_column: str = "transaction_date"
    ) -> dict:
        """
        檢測潛在時間洩露

        Returns:
            {
                "has_leakage": bool,
                "violations": list,
                "recommendations": list,
            }
        """
        violations = []

        # 1. 檢查日期順序
        train_max = train_df[date_column].max()
        test_min = test_df[date_column].min()

        if train_max >= test_min:
            violations.append({
                "type": "date_overlap",
                "message": f"訓練集最新日期 ({train_max}) >= 測試集最早日期 ({test_min})",
                "severity": "critical"
            })

        # 2. 檢查 purge gap
        gap_days = (test_min - train_max).days
        max_lookback = max(self.FEATURE_LOOKBACK.values())

        if gap_days < max_lookback:
            violations.append({
                "type": "insufficient_purge",
                "message": f"Purge gap ({gap_days}天) < 最長特徵回溯期 ({max_lookback}天)",
                "severity": "warning"
            })

        # 3. 檢查同物件洩露
        if "property_fingerprint" in train_df.columns:
            test_fps = set(test_df["property_fingerprint"])
            train_fps = set(train_df["property_fingerprint"])
            overlap = test_fps & train_fps

            if overlap:
                violations.append({
                    "type": "property_leakage",
                    "message": f"發現 {len(overlap)} 個物件同時存在於訓練/測試集",
                    "severity": "critical"
                })

        return {
            "has_leakage": any(v["severity"] == "critical" for v in violations),
            "violations": violations,
            "recommendations": self._generate_recommendations(violations),
        }

    def _generate_recommendations(self, violations: list) -> list:
        """根據違規生成建議"""
        recommendations = []

        for v in violations:
            if v["type"] == "date_overlap":
                recommendations.append(
                    "使用 PurgedTimeSeriesSplit 確保時間順序正確"
                )
            elif v["type"] == "insufficient_purge":
                recommendations.append(
                    f"增加 purge_days 至 {max(self.FEATURE_LOOKBACK.values())} 天"
                )
            elif v["type"] == "property_leakage":
                recommendations.append(
                    "在 PurgedTimeSeriesSplit 中啟用 property_fingerprint 排除"
                )

        return recommendations

# 建議的 Purge 參數配置
RECOMMENDED_PURGE_CONFIG = {
    "purge_days": 90,        # >= 最長特徵回溯期
    "embargo_days": 14,      # 考慮成交週期（台灣平均30-60天）
    "n_splits": 5,           # 5-fold 時序分割
    "min_train_size": 1000,  # 最小訓練集大小
}
```

**使用方式**：
```python
# 在訓練前執行檢查
checker = TemporalLeakageChecker()
result = checker.check_leakage(train_df, test_df, feature_columns)

if result["has_leakage"]:
    raise ValueError(f"發現時間洩露！{result['violations']}")
else:
    print("✓ 無時間洩露問題")
    if result["violations"]:
        print(f"⚠ 警告：{result['recommendations']}")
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
   - 4樓忌諱 (諧音「死」) (但現代人較沒有注重這一點)
   - 頂樓加價/減價取決於建物類型
   - 一樓店面價格完全不同

3. 特殊交易過濾：
   - 親友交易價格失真
   - 法拍價格偏低
   - 必須在建模前排除

4. 季節性：
   - 農曆7月鬼月交易量低 (這點影響很小)
   - 年底/年初交易活躍 (這點不一定)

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

### 內政部不動產資訊平台資料處理原則

**資料位置**: `E:\Claude code Project\Taiwan Property Ranking System\內政部不動產資訊平台報告和指標`

**使用原則**:
1. 務必先閱讀目錄檔案，了解資料結構
2. 僅在需要時查閱特定章節
3. 避免一次讀取全部內容以節省上下文空間
4. 建議使用 Grep 工具定位特定資訊

> ⚠️ **注意**: 資料龐大，請勿全量讀取！依需求查閱即可。


---

*文件生成時間：2026-02-07*
*專案版本：v1.1.0*

**v1.1.0 變更摘要** (2026-02-07):
- 處理4個開發者詢問（過濾系統、屋齡特徵、排名系統、內政部資料）
- 新增 Section 2.3 三層過濾架構
- 新增 Section 5.6 統一投資分數
- 新增屋齡特徵建議（is_post_2003, is_shin_gu_wu, age_building_type）
- 精簡內政部資料處理指引
- 擴展 CODE_TEMPLATES.md（新增6個模板類別）
- 修正章節編號（3.3.3-3.3.8, 5.2.3）
- 新增10處 CODE_TEMPLATES.md 交叉引用

**v1.2.0 變更摘要** (2026-02-08):
- 新增 Section 九：使用者介面與互動系統
- 新增 9.1 收藏夾與CRM系統規格
- 新增 9.2 通知與警報系統規格
- 新增 9.3 資料/應用狀態顯示規格
- 新增 9.4 離線架構規格
- 新增 9.5 地圖視覺化規格
- 基於使用者需求分析新增 (USER_REQUIREMENTS_ANALYSIS.md)

---

## 九、使用者介面與互動系統

> **相關文件**: [USER_REQUIREMENTS_ANALYSIS.md](./USER_REQUIREMENTS_ANALYSIS.md) - 完整使用者需求分析

### 9.1 收藏夾與CRM系統

#### 9.1.1 收藏物件資料模型

**FavoriteProperty 資料結構摘要**:

| 欄位類別 | 欄位 | 說明 |
|---------|------|------|
| 識別 | listing_id, property_fingerprint | 物件識別與跨廣告追蹤 |
| 時間 | saved_at, last_viewed_at, last_updated_at | 追蹤時間戳記 |
| 使用者 | rating (1-5), notes, tags[] | 評分、筆記、自訂標籤 |
| 價格追蹤 | initial/current_asking_price, price_history[], price_drop_count | 價格變化歷史 |
| CRM | deal_stage (6階段), contact_history[], next_follow_up | 銷售流程追蹤 |
| ROI | target_purchase_price, predicted_resale_price | 投資計算基礎 |
| 通知 | alert_on_price_drop, alert_threshold_pct (預設3%) | 降價警報 |

**DealStage 階段**: TRACKING → CONTACTED → VISITED → NEGOTIATING → PURCHASED/REJECTED

> **完整代碼**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.1 - FavoriteProperty 完整實現

#### 9.1.2 收藏夾資料庫Schema

**資料表**: favorites (主表), favorite_tags, price_history, contact_records

> **完整SQL Schema**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.1.2 - 收藏夾資料庫完整結構

#### 9.1.3 收藏夾UI功能清單

| 功能 | 說明 | 優先級 |
|-----|------|-------|
| 星級評分 | 點擊設定1-5星 | P0 |
| 快速標籤 | 彩色標籤chips（可自訂） | P0 |
| 富文本筆記 | Markdown編輯器 | P1 |
| 階段切換 | 拖放或下拉選單切換階段 | P1 |
| 聯繫紀錄 | 新增/編輯聯繫記錄 | P1 |
| 跟進提醒 | 設定下次跟進日期 | P1 |
| 價格追蹤圖表 | 價格歷史折線圖 | P1 |
| ROI計算器 | 輸入目標價計算ROI | P2 |
| 批量操作 | 批量刪除/導出/標籤 | P2 |
| 地圖檢視 | 僅顯示收藏物件的地圖 | P1 |

---

### 9.2 通知與警報系統

#### 9.2.1 警報系統摘要

**AlertType 類型**: NEW_LISTING, PRICE_DROP, MARKET_TREND, FOLLOW_UP, DEAL_EXPIRED
**AlertPriority**: HIGH (立即), MEDIUM (摘要), LOW (僅記錄)

**預設警報規則**:

| 規則ID | 類型 | 觸發條件 | 優先級 | 通知方式 |
|--------|------|---------|--------|----------|
| new_undervalued | NEW_LISTING | diff_pct ≤ -10%, A/B品質, FRESH/NORMAL | HIGH | push, in_app |
| price_drop | PRICE_DROP | 降價 ≥ 3% | HIGH | push, in_app |
| market_trend | MARKET_TREND | 趨勢變化 ≥ 2% | LOW | in_app (每週) |
| follow_up | FOLLOW_UP | 設定的跟進日期 | MEDIUM | push, in_app |

**頻率控制**: 同類警報最小間隔30分鐘，每日上限20則，安靜時段22:00-08:00

> **完整代碼**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.2 - AlertRule 完整實現

---

### 9.3 資料與應用狀態顯示

#### 9.3.1 資料狀態摘要

**DataFreshness**: FRESH (1小時內) → RECENT (24小時內) → STALE (>24小時) → ERROR

| 資料來源 | 更新頻率 | 新鮮閾值 | 近期閾值 |
|---------|---------|---------|---------|
| 591房屋廣告 | 每1-2小時 | 60分鐘 | 24小時 |
| 實價登錄 | 每季 | 7天 | 30天 |
| ML模型 | 每月 | 30天 | 90天 |
| 預測結果 | 每次爬取後 | 2小時 | 24小時 |
    "ml_model": {
        "display_name": "ML預測模型",
        "update_frequency": "每月或資料更新後",
        "freshness_thresholds": {
            "fresh": 43200,   # 30天內 = 新鮮
            "recent": 129600, # 90天內 = 近期
        },
    },
    "predictions": {
        "display_name": "預測結果",
        "update_frequency": "每次資料更新後",
        "freshness_thresholds": {
            "fresh": 120,     # 2小時內 = 新鮮
            "recent": 1440,   # 24小時內 = 近期
| 地理編碼快取 | 持續更新 | 7天 | 30天 |

#### 9.3.2 應用狀態定義

**AppState**: IDLE → LOADING_DATA → CALCULATING → UPDATING_MAP → SYNCING → FILTERING → EXPORTING → ERROR

**進度顯示**: `"{message} ({current}/{total}) {pct}%" + ETA`

> **完整代碼**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.3 - AppStatus 完整實現

---

### 9.4 離線架構

#### 9.4.1 離線配置摘要

| 配置項 | 預設值 | 說明 |
|-------|-------|------|
| cache_favorites | true | 快取所有收藏 |
| cache_recent_views | 50 | 快取最近查看 |
| cache_map_tiles | true | 快取地圖圖磚 |
| auto_sync_interval | 30分鐘 | 同步間隔 |
| max_cache_size | 500MB | 總快取上限 |
| conflict_resolution | server_wins_price | 衝突策略 |

**離線可用**: 查看收藏、查看快取、新增筆記、更新評分、聯繫記錄
**離線不可**: 搜尋新物件、即時篩選、價格更新、新通知

**資料表**: cache_metadata, cached_listings, pending_sync, map_tile_cache

> **完整SQL Schema**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.4 - 離線資料庫完整結構

---

### 9.5 地圖視覺化規格

#### 9.5.1 地圖技術選型

**建議**: **Leaflet + OpenStreetMap** 搭配台灣NLSC圖磚（免費無限制）

| 選項 | 成本 | 備註 |
|-----|-----|-----|
| Leaflet + OSM | 免費 | **建議採用** |
| Leaflet + NLSC | 免費 | 台灣資料更完整 |
| Mapbox GL JS | 50K次/月免費 | 美觀但有限額 |
| Google Maps | $200免費額度 | 最佳地理編碼 |

#### 9.5.2 地圖標記視覺規格

| 排名區間 | 顏色 | 大小 | 透明度 | 特效 |
|---------|------|------|-------|------|
| Top 5 | #FFD700 金色 | XL | 1.0 | pulse脈動 |
| 6-20 | #4CAF50 綠色 | L | 0.9 | - |
| 21-50 | #8BC34A 淺綠 | M | 0.8 | - |
| 51-100 | #FFC107 黃色 | S | 0.7 | - |
| 其他 | #9E9E9E 灰色 | XS | 0.5 | - |

**diff_pct顏色映射**: 深綠(<-15%) → 綠(-15~-10%) → 淺綠(-10~-5%) → 黃綠(-5~0%) → 黃(0~5%) → 橙(5~10%) → 紅(10~15%) → 深紅(>15%)
        "icon": "circle",
    },
    "top_51_100": {
        "color": "#FFC107",        # 黃色
        "size": "small",
        "opacity": 0.7,
        "animation": None,
        "icon": "circle",
    },
    "rest": {
        "color": "#9E9E9E",        # 灰色
        "size": "tiny",
#### 9.5.3 地圖互動功能

| 功能 | 優先級 | 說明 |
|-----|-------|------|
| 標記點擊/彈窗 | P0 | 顯示物件簡介 |
| 縮放聚合 | P0 | Cluster標記 |
| 圖例面板 | P0 | 顏色含義說明 |
| 篩選同步 | P0 | 條件即時反映 |
| 區域著色 | P1 | 按區diff_pct著色 |
| 收藏標記 | P1 | 收藏物件特殊標記 |
| 導航按鈕 | P1 | 開啟外部地圖導航 |

**導航URL生成**: 免費方案使用URL Scheme開啟外部地圖App (Google Maps, Apple Maps, geo URI)

> **完整代碼**: [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) Section 9.5 - 地圖視覺化完整實現

---

### 9.6 相關文件參考

| 文件 | 內容 |
|-----|------|
| [USER_REQUIREMENTS_ANALYSIS.md](./USER_REQUIREMENTS_ANALYSIS.md) | 完整使用者需求分析、優先級框架 |
| [CODE_TEMPLATES.md](./CODE_TEMPLATES.md) | 程式碼模板（包含UI相關） |
| `.claude/skills/property-ranking-knowledge/agents/ui-ux-visualization/` | UI/UX設計參考資料 |
