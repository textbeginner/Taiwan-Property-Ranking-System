# Taiwan Property Ranking System

## 專案概述
台灣房地產投資分析與物件排名系統

## 版本
v0.1.0 (開發中)

## 前身專案
本專案繼承自 `Predict House Price DEPRECATED` 的資料和知識，
但 App、UI/UX 和代碼實作將全部重新開發。

## 知識庫
詳見 `docs/PROJECT_KNOWLEDGE_BASE.md`

## 資料目錄
- `data/raw/government_real_estate/` - 政府實價登錄原始資料 (41 季度，2016-2026)
- `data/external/` - 外部資料 (信義指數等)
- `data/listings_591.db` - 591 房屋廣告資料庫
- `data/geocode_cache.db` - 地理編碼快取

## 目錄結構
- `data/` - 資料目錄
- `docs/` - 文件
- `src/` - 源代碼 (待開發)
- `tests/` - 測試 (待開發)
- `models/` - 訓練模型 (待開發)

## 核心功能 (計劃中)
1. **房價預測** - Stacking Ensemble (XGBoost + LightGBM + CatBoost)
2. **多範圍估計器** - Nadaraya-Watson 核回歸
3. **投資分析** - 議價策略 + 投報率計算
4. **物件排名** - 識別低於行情的優質標的

## 建立日期
2026-02-06
