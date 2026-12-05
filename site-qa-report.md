# 🧪 サイト整合性 QA レポート

**基準日**: 2026-12-05 (JST)  
**チェック実行時刻**: 2026-12-05 10:03:06 JST

---

## 📊 チェック結果

✅ **OK**  
**エラー**: 0 件  
**警告**: 90 件

---

## ✅ 合格項目

- ✔️ SYNC_FILES 禁忌混入: **なし**（sync_to_github.py はクラウド用スタブ・想定通り）
- ✔️ 自動生成ファイル: **整合性 OK**
- ✔️ リンク検査: **正常**
- ✔️ エラーレベル（即修正が必要な問題）: **0 件**

---

## ⚠️ 警告詳細（90 件）

### 1. 免責が三層でない（上部バナー欠落）（58 件）
🔴 **最優先**: 金商法コンプラ対応  
対象: `guide-signal-lab-{112,113,123-170}.html`  
推奨: `python apply_disclaimer.py --apply`

### 2. 「↑上に戻る」ボタン欠落（28 件）
対象: `guide-entry-*.html`（エントリーシリーズ）、`guide-new-books.html`  
推奨: `python apply_back_to_top.py`

### 3. ナビゲーション CSS max-width 欠落（13 件）
対象: 自動生成記事（`guide-auto-*`, `guide-weekly-*` シリーズ）  
推奨: `python apply_nav_css.py`

### 4. スマホ横はみ出し防止 CSS 欠落（1 件）
対象: `guide-signal-lab-079.html`  
推奨: `python fix_mobile_overflow.py`

---

## 📌 優先度別対応

| 優先度 | 分類 | 件数 | ツール |
|---|---|---|---|
| 🔴 高 | 免責バナー（金商法） | 58 | `apply_disclaimer.py --apply` |
| 🟡 中 | ナビ CSS | 13 | `apply_nav_css.py` |
| 🟡 中 | back-to-top ボタン | 28 | `apply_back_to_top.py` |
| 🟢 低 | スマホ CSS | 1 | `fix_mobile_overflow.py` |

---

## 📋 推奨実行順序

1. **`python apply_disclaimer.py --apply`** ← 58 件（法的要件・最優先）
2. **`python apply_back_to_top.py`** ← 28 件（UX・読了分加点）
3. **`python apply_nav_css.py`** ← 13 件（見た目統一）
4. **`python fix_mobile_overflow.py`** ← 1 件（モバイル対応）

---

## ✅ まとめ

**結果**: OK（エラーなし）  
**警告件数**: 90 件（前週 83 件 → 今週 90 件 / +7件増加）  
**最優先対応**: 免責バナー 58 件（金商法コンプラ・三層構成の上部バナー欠落）  
**推奨**: 自動修正ツールで順次対応。すべて機械修正可能な形式上の問題

---

## 📝 トレンド

- **警告の推移**: +7件（83 → 90件）
- **主な増加要因**: signal-lab 記事の拡充（#112～#170）に伴う免責バナー欠落検出
- **エラー**: 0 件を継続（健全な状態）
