# ⚖️ コンプライアンス巡回レポート（基準日 2026-11-29 09:03 JST）

> **内部監査メモ（非公開）** — 日本の金融商品取引法（無登録投資助言業リスク）・景品表示法・Google AdSense ポリシーの観点から、公開中の guide-*.html 記事を自己点検したものです。法的アドバイスではありません。

---

## サマリー

| 区分 | 今回 | 詳細 |
|------|------|------|
| 🔴 黒（要修正） | 0 | なし |
| 🟡 グレー（要検討） | 11 | 継続10件（8回目〜3回目）＋新規1件（guide-auto-us_pce-2026-11-26） |
| 🟢 白（問題なし） | 10 | newsシリーズ6件・signal-lab 163/164・companyサンプル8件・scamサンプル3件 |
| **今回スキャン合計** | **21** | 引き継ぎ再確認10件 + 新規スキャン11件 |

**⚠️ 最優先対応（累計11件・構造問題継続・緊急度↑↑↑）:**
- `auto_indicator_preview.py` テンプレートのグレー問題が累計 **11件に増加**（今週 guide-auto-us_pce-2026-11-26 が追加）。最古の us_cpi-10-14 が **8回連続未修正**に到達。対応コスト低（テンプレート3箇所のみ修正）・効果大（全件即解決）・放置コスト毎週増加中。

---

## 引き継ぎ確認

### 🟡 継続グループ（前回グレー10件 → 今回も未修正確認）

前回グレーとして報告した10件について、今回あらためて grep で文言の存在を確認した。

| ファイル名 | トレード戦略 | プロの基本 | kinsho-v1 | disclaimer-banner | 今回 |
|---|---|---|---|---|---|
| guide-auto-us_cpi-2026-10-14.html | 2 | 1 | 1 | 1 | **8回目** |
| guide-auto-us_jobs-2026-10-02.html | 2 | 1 | 1 | 1 | **7回目** |
| guide-auto-us_pce-2026-09-26.html | 2 | 1 | 1 | 1 | **6回目** |
| guide-auto-boj-2026-10-30.html | 2 | 1 | 1 | 1 | **5回目** |
| guide-auto-fomc-2026-11-04.html | 2 | 1 | 1 | 1 | **5回目** |
| guide-auto-us_gdp-2026-10-30.html | 2 | 1 | 1 | 1 | **5回目** |
| guide-auto-us_pce-2026-10-31.html | 2 | 1 | 1 | 1 | **5回目** |
| guide-auto-us_jobs-2026-11-06.html | 2 | 1 | 1 | 1 | **4回目** |
| guide-auto-us_cpi-2026-11-12.html | 2 | 1 | 1 | 1 | **3回目** |
| guide-auto-jp_gdp-2026-11-14.html | 2 | 1 | 1 | 1 | **3回目** |

**今回の grep 確認結果（2026-11-29 実施）:** 全10件、前回と同一の問題が継続。テンプレート未修正。

**代表的な問題文言（全件共通）:**
- `grep -n "トレード戦略"` → line 11: `{指標名}を事前プレビュー。注目ポイント・3シナリオ別の市場反応・トレード戦略を解説。`
- `grep -n "プロの基本"` → line 169-170: `5〜10分後の「セカンド・リアクション」を確認するのがプロの基本。`
- `grep -c 'data-disclaimer="kinsho-v1"'` → 1（標準3に対し1のみ）
- `grep -c 'disclaimer-banner'` → 1（標準3に対し1のみ）

---

## 新規スキャン

---

### 🟡 guide-auto-us_pce-2026-11-26.html（新規グレー・1回目）

今回新たに追加された guide-auto-us_pce-2026-11-26 は、テンプレートが未修正のまま生成されており、継続グループと同一の問題を抱えている。

| 観点 | 内容 |
|---|---|
| kinsho-v1 | 1（標準3に対し1のみ） |
| disclaimer-banner | 1（標準3に対し1のみ） |
| 問題文言① | line 11: `11/26発表の米PCE価格指数を事前プレビュー。注目ポイント・3シナリオ別の市場反応・トレード戦略を解説。` |
| 問題文言② | line 169: `5〜10分後の「セカンド・リアクション」を確認するのがプロの基本。` |

**評価: 🟡グレー（1回目）** 継続グループと同一のテンプレート問題。

---

### 🟢 newsシリーズ 2026-11-22〜11-28（6件）

| ファイル名 | kinsho-v1 | disclaimer-banner | 断定表現 | 判定 |
|---|---|---|---|---|
| guide-news-2026-11-22-usdjpy-160-boj-december.html | 3 | 3 | なし | 🟢白 |
| guide-news-2026-11-24-nikkei-rally-nvidia-ceo-return.html | 3 | 3 | なし | 🟢白 |
| guide-news-2026-11-25-nikkei-drop-sox-plunge-ai-capex.html | 3 | 3 | なし | 🟢白 |
| guide-news-2026-11-26-nikkei-rebound-kioxia-nvidia.html | 3 | 3 | なし | 🟢白 |
| guide-news-2026-11-27-nikkei-weekly-rebound-ai-semis.html | 3 | 3 | なし | 🟢白 |
| guide-news-2026-11-28-fed-december-hike-pce.html | 3 | 3 | なし | 🟢白 |

**所見:** 全6件白。newsシリーズの kinsho-v1=3・disclaimer-banner=3 の構造は定着している。

---

### 🟢 guide-signal-lab-163.html / guide-signal-lab-164.html

| ファイル | kinsho-v1 | disclaimer-banner | 断定表現 | 判定 |
|---|---|---|---|---|
| guide-signal-lab-163.html | 3 | 2 | なし | 🟢白 |
| guide-signal-lab-164.html | 3 | 2 | なし | 🟢白 |

**所見:** 両件とも disclaimer-banner=2（標準3より1少ない）はシリーズ共通パターン。記事内に「将来の投資成果を保証するものではありません。投資にはリスクが伴います。投資の判断は必ずご自身でお願いします。」（line 431/437）が明記されており実質的な免責は十分。将来利益保証・断定的投資推奨なし。研究結果の数字は「でたらめとの差」「過去の記録」と慎重に表現されている。

---

### 🟢 guide-company-*.html サンプルチェック（61件中8件確認）

| ファイル名 | kinsho-v1 | disclaimer-banner | 断定表現 | 判定 |
|---|---|---|---|---|
| guide-company-nvda-nvidia.html | 3 | 4 | なし | 🟢白 |
| guide-company-wmt-walmart.html | 3 | 4 | なし | 🟢白 |
| guide-company-ba-boeing.html | 3 | 4 | なし | 🟢白 |
| guide-company-avgo-broadcom.html | 3 | 4 | なし | 🟢白 |
| guide-company-jnj-jnj.html | 3 | 4 | なし | 🟢白 |
| guide-company-4519-chugai.html | 3 | 4 | なし | 🟢白 |
| guide-company-4568-daiichi-sankyo.html | 3 | 4 | なし | 🟢白 |
| guide-company-2801-kikkoman.html | 3 | 4 | なし | 🟢白 |

**所見:** 全8件白。companyシリーズは kinsho-v1=3・disclaimer-banner=4 と標準以上の構造で安定。日本株個別銘柄（医薬・食品）・海外銘柄いずれも「特定銘柄の売買推奨」「断定的将来予測」に読める表現なし。次回以降も残り53件を継続サンプリング。

---

### 🟢 guide-scam-*.html サンプルチェック（3件確認）

| ファイル名 | kinsho-v1 | disclaimer-banner | 判定 |
|---|---|---|---|
| guide-scam-account-lending.html | 3 | 4 | 🟢白 |
| guide-scam-ai-trading-tool.html | 3 | 4 | 🟢白 |
| guide-scam-crypto-scam.html | 3 | 4 | 🟢白 |

**所見:** 「必ず」の文言は全て詐欺の手口説明・警告文脈（例：`「必ず上がる」——正規の業者には言えない約束`）での引用であり、サイト自身による断定的投資推奨ではない。金融庁登録業者の確認を促す表現も適切。

---

## テンプレート修正案（guide-auto-*.html 共通・最優先）

**対象スクリプト:** `auto_indicator_preview.py`

| 箇所 | 現行 | 修正案 |
|---|---|---|
| meta description | `〜・トレード戦略を解説。` | `〜・3シナリオ別の市場反応を解説。` |
| 本文 line ~169 | `5〜10分後の「セカンド・リアクション」を確認するのがプロの基本。` | `5〜10分後の「セカンド・リアクション」を確認する参考手順の一例です。` |
| 免責 | kinsho-v1=1・disclaimer-banner=1 | kinsho-v1=3・disclaimer-banner=3（標準配置に追加） |

修正はテンプレート3箇所のみ。以降に生成される全 guide-auto-*.html に自動適用される。

---

## 🟢 白記事一覧（今回スキャン分）

newsシリーズ 11-22〜11-28（6件）、guide-signal-lab-163、guide-signal-lab-164、guide-company サンプル（8件）、guide-scam サンプル（3件）

---

※これは自動監査メモ。最終判断と修正は人間が行う。これは法的アドバイスではない。
