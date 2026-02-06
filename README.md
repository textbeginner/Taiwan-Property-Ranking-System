# Taiwan Property Ranking System

台灣房地產投資分析與物件排名系統

## 專案狀態
開發中

## 前身專案
本專案繼承自 `Predict House Price DEPRECATED` 的資料和知識，
但 App、UI/UX 和代碼實作將全部重新開發。

## 資料來源
- 政府實價登錄 (2016-2026，桃園市，41 季度)
- 591 房屋廣告
- 信義房屋指數

## 核心功能 (計劃中)
- 房價預測 (Stacking Ensemble: XGBoost + LightGBM + CatBoost)
- 多範圍估計器 (Nadaraya-Watson 核回歸)
- 投資分析 (議價策略 + 投報率計算)
- 物件排名 (識別低於行情的優質標的)

## 目錄結構
```
Taiwan Property Ranking System/
├── data/
│   ├── raw/government_real_estate/  # 政府實價登錄原始資料
│   ├── external/                    # 外部資料 (信義指數)
│   ├── processed/                   # 處理後資料 (待生成)
│   ├── listings_591.db              # 591 房屋廣告資料庫
│   └── geocode_cache.db             # 地理編碼快取
├── docs/
│   └── PROJECT_KNOWLEDGE_BASE.md    # 專案知識庫
├── src/                             # 源代碼 (待開發)
├── tests/                           # 測試 (待開發)
├── models/                          # 訓練模型 (待開發)
├── CLAUDE.md                        # Claude Code 配置
└── README.md                        # 本文件
```

## 詳細文檔
詳見 `docs/PROJECT_KNOWLEDGE_BASE.md`

## 建立日期
2026-02-06
