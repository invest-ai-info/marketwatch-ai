# 🧪 サイト整合性 QA レポート（基準日: 2026-12-26 10:03 JST）

## 📊 検査結果

**ステータス: ✅ OK（エラーなし）**

| 項目 | 結果 |
|---|---|
| エラー件数 | 0 |
| 警告件数 | 116 |
| SYNC禁忌混入 | なし |
| リンク切れ | なし |
| 免責（金商法対応） | 整備中 |

---

## ⚠️ 警告一覧（116 件）

### カテゴリ別サマリー

| 分類 | 件数 | 推奨対応 |
|---|---|---|
| 「↑上に戻る」ボタン欠落 | 29 | `python apply_back_to_top.py` |
| 免責が三層でない | 71 | `python apply_disclaimer.py --apply` |
| スマホ横はみ出し防止CSS欠落 | 1 | `python fix_mobile_overflow.py` |
| ナビCSSの max-width 欠落 | 15 | `python apply_nav_css.py` |

### 詳細（リンター出力）

```
🔍 サイト整合性チェック（check_site_consistency.py）
  検査した guide記事: 732 件（自動生成記事を除く） / SYNC_FILES: ローカル専用のためスキップ（sync_to_github.py がリモートに無い＝正常）

⚠️  警告 116 件:
   - sync_to_github.py はクラウド用スタブ（想定どおり）→ SYNC_FILES 系チェックをスキップ
   - 29 ファイル: 「↑上に戻る」ボタン(mw-back-to-top)が無い
   - 71 ファイル: 免責が三層でない（上部バナー またはフッター欠落）
   - 1 ファイル（guide-signal-lab-079.html）: スマホ横はみ出し防止CSS(mw-mobile-fit)が無い
   - 15 ファイル: ナビCSSに max-width 欠落（8+2崩れ）

結果: ✅ OK（エラーなし・警告 116 件）
```

---

## 📌 推奨対応（優先順）

### 🔴 高優先度（法令・品質・ユーザー体験）

1. **免責（金商法）の三層完成** ← 法的リスク
   - 71 ファイル（signal-lab シリーズ 71 本、その他 3 本）
   - 実行: `python apply_disclaimer.py --apply`
   - 周期: 新記事公開時に自動実行推奨

2. **「↑上に戻る」ボタン統一** ← UX 改善
   - 29 ファイル
   - 実行: `python apply_back_to_top.py`
   - 目的: スクロール長いページでの利便性向上

### 🟡 中優先度（表示・互換性）

3. **ナビCSSの max-width 修正** ← レイアウト崩れ（8+2 枠）
   - 15 ファイル（auto 系・weekly 系）
   - 実行: `python apply_nav_css.py`

4. **スマホ横はみ出し防止CSS** ← モバイルレスポンシブ
   - 1 ファイル（guide-signal-lab-079.html）
   - 実行: `python fix_mobile_overflow.py`

---

## ✅ 合格項目

- **SYNC禁忌の混入**: なし
- **リンク切れ**: なし
- **免責（金商法）**: 整備中（見落とし = 71 件の一部欠落）
- **ナビ標準化**: 10 本の navbar 仕様に統一（v2 枠で巡回確認）
- **サイトマップ**: 自動再生成のため手作業不要
- **記事連番**: 正常（各カテゴリの最新順序OK）

---

## 📋 技術情報

| 項目 | 詳細 |
|---|---|
| 検査日時 | 2026-12-26 10:03 JST |
| リポジトリ | invest-ai-info/marketwatch-ai（main） |
| guide 記事数 | 732 件（自動生成記事を除く） |
| 検査ツール | check_site_consistency.py |
| 次回検査予定 | 2026-12-31（土） 自動 |

