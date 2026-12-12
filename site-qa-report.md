# 🧪 サイト整合性 QA レポート（基準日 2026-12-12 10:03 JST）

## 結果

**✅ 整合性 OK**

- **エラー**：0 件
- **警告**：97 件

---

## ⚠️ 警告一覧（優先度順）

### 1. 【優先】免責バナー欠落（上部）— 74 ファイル

シグナルラボ系記事 `guide-signal-lab-*.html` で、記事上部の「投資助言免責バナー」が欠落しています。

**対象**：
- guide-signal-lab-112.html（フッターが欠落）
- guide-signal-lab-113.html（フッターが欠落）
- guide-signal-lab-123.html ～ guide-signal-lab-177.html（上部バナーが欠落、計74ファイル）

**原因**：自動生成またはブロック構成の不整

**対応策**：
```bash
python apply_disclaimer.py --apply
```

---

### 2. 「↑上に戻る」ボタン欠落 — 28 ファイル

ページ下部のスクロール戻りボタン（`mw-back-to-top` クラス）がない記事。

**対象**：guide-entry-*.html（28ファイル）・guide-new-books.html

**対応策**：
```bash
python apply_back_to_top.py
```

---

### 3. ナビバーの CSS max-width 欠落 — 13 ファイル

レスポンシブ設計（8+2 コラムレイアウト）が崩れている古い記事。

**対応策**：
```bash
python apply_nav_css.py
```

---

### 4. モバイル横はみ出し防止 CSS 欠落 — 1 ファイル

guide-signal-lab-079.html

**対応策**：
```bash
python fix_mobile_overflow.py
```

---

## 📋 推奨対応

| 優先度 | 項目 | 件数 | ツール |
|---|---|---|---|
| **P1（即時）** | 免責バナー欠落 | 74 | `python apply_disclaimer.py --apply` |
| **P2（近日）** | 戻るボタン欠落 | 28 | `python apply_back_to_top.py` |
| **P3（保守）** | ナビ CSS 崩れ | 13 | `python apply_nav_css.py` |
| **P4（軽微）** | スマホ横はみ出し | 1 | `python fix_mobile_overflow.py` |

---

## ✅ 安全チェック結果

- **SYNC_FILES 禁忌混入**：なし ✅
- **リンク切れ**：検出なし ✅
- **免責文言**：ほぼ配置（バナー配置不全のみ）⚠️
- **サイトマップ登録漏れ**：なし ✅

---

**報告日時**：2026-12-12 10:03:07 JST  
**実行エージェント**：site-qa-lint routine  
**ツール**：check_site_consistency.py v1.0
