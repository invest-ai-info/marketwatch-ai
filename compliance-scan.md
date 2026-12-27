# ⚖️ コンプライアンス巡回レポート（基準日 2026-12-27 09:03 JST）

> **内部監査メモ（非公開）** — 金商法（無登録投資助言業リスク）・景表法・Google AdSense ポリシーの観点から、公開中の guide-*.html を自己点検したもの。法的アドバイスではありません。GitHub の最新（origin/main c6a0741）を取り出して確認した。

## サマリー

| 区分 | 件数 | 内訳 |
|---|---|---|
| 🔴 黒（要修正） | 0 | なし |
| 🟡 グレー（要検討） | 42 | auto-indicator 16件（文言＋免責）＋ guide-weekly（戦略）14件・guide-weekly-review 12件（免責の不足のみ） |
| 🟢 白（問題なし） | 7 | news 12/21・12/22 の2件＋個別銘柄5件（obic-2026-12・asics-2026-12・advantest・tel・nvidia） |
| 今回スキャン | 49 | 全 guide-auto-*（36件）と guide-weekly 系の kinsho-v1 を grep／新規 news・個別銘柄7本を本文 grep |

**最優先**: 前回と同じテンプレート。今週の増加は weekly-2026-12-28 の1件のみ。auto-indicator は新規なし（16件のまま）。

## 引き継ぎ確認（今回 grep で確認）

grep 条件: `data-disclaimer="kinsho-v1"` の件数／meta の「トレード戦略を解説」／「プロの基本」。いずれも今回 grep で残っていることを確認した。

| ファイル | kinsho-v1（標準3） | 「トレード戦略を解説」 | 「プロの基本」 | 連続 |
|---|---|---|---|---|
| guide-auto-boj-2026-10-30.html | 1 | 1 | 1 | **8回目** |
| guide-auto-fomc-2026-11-04.html | 1 | 1 | 1 | **8回目** |
| guide-auto-jp_gdp-2026-11-14.html | 1 | 1 | 1 | **6回目** |
| guide-auto-us_cpi-2026-10-14.html | 1 | 1 | 1 | **11回目** |
| guide-auto-us_cpi-2026-11-12.html | 1 | 1 | 1 | **6回目** |
| guide-auto-us_cpi-2026-12-10.html | 1 | 1 | 1 | **2回目** |
| guide-auto-us_gdp-2026-10-30.html | 1 | 1 | 1 | **8回目** |
| guide-auto-us_jobs-2026-10-02.html | 1 | 1 | 1 | **10回目** |
| guide-auto-us_jobs-2026-11-06.html | 1 | 1 | 1 | **7回目** |
| guide-auto-us_jobs-2026-12-04.html | 1 | 1 | 1 | **3回目** |
| guide-auto-us_pce-2026-09-26.html | 1 | 1 | 1 | **9回目** |
| guide-auto-us_pce-2026-10-31.html | 1 | 1 | 1 | **8回目** |
| guide-auto-us_pce-2026-11-26.html | 1 | 1 | 1 | **4回目** |
| guide-auto-fomc-2026-12-16.html | 1 | 1 | 1 | **2回目** |
| guide-auto-boj-2026-12-19.html | 1 | 1 | 1 | **1回目** |
| guide-auto-us_pce-2026-12-19.html | 1 | 1 | 1 | **1回目** |

- 2026-09-19 以前の auto-indicator 20件は kinsho-v1=3 だが、2文言は同じく残っている。kinsho-v1 の不足は 09-26 以降の生成分から。
- 「プロの基本」の例: guide-auto-us_pce-2026-12-19.html 170行目付近（発表直後の行動を読者に促す言い回し）。
- **guide-weekly（戦略）14件**: 2026-09-28〜12-28 の毎週分。kinsho-v1=1（footer のみ）。「トレード戦略を解説」「プロの基本」は無い。12-28 が新規。
- **guide-weekly-review 12件**: 09-21, 09-28, 10-05, 10-19, 10-26, 11-02, 11-09, 11-16, 11-23, 11-30, 12-07, 12-14。kinsho-v1=1。前回は計上していなかったが、今回の grep で同じ状態と確認したためグレーに加えた。

### 指摘と修正案（共通）
1. **免責の不足（金商法・無登録投資助言の防止）**: 冒頭・本文末の kinsho-v1 が無く footer の1か所のみ。→ `auto_indicator_preview.py`／`auto_weekly_strategy.py`／`auto_weekly_review.py` のテンプレートで3か所に配置。
2. **meta「トレード戦略を解説」**（auto-indicator のみ）: 個別の売買手法を示す助言に読めるおそれ。→「市場反応の見方を解説」等へ。
3. **「確認するのがプロの基本」**（auto-indicator のみ）: 読者に行動を促す断定的な言い回し。→「確認する考え方もあります」等へ。
- 「必ず」「確実」「一択」等の断定、特定銘柄の売買推奨、利益保証の表現は見つからなかった。

## 白（今回確認）

| ファイル | kinsho-v1 | 所見 | 判定 |
|---|---|---|---|
| guide-news-2026-12-21-nikkei-3day-61k.html | 3 | 「売買推奨ではありません」を明記・断定語なし | 🟢 |
| guide-news-2026-12-22-chip-export-bill-nikkei.html | 3 | 同上 | 🟢 |
| guide-company-4684-obic-2026-12.html | 3 | 「売買推奨や投資助言ではありません」あり・断定語なし | 🟢 |
| guide-company-7936-asics-2026-12.html | 3 | 同上 | 🟢 |
| guide-company-6857-advantest.html | 3 | 「買い時かどうかの結論は書きません」は否定文で問題なし | 🟢 |
| guide-company-8035-tel.html | 3 | 同上 | 🟢 |
| guide-company-nvda-nvidia.html | 3 | 同上 | 🟢 |

## 優先修正ロードマップ

| 優先 | 対象 | 修正 | 効果 |
|---|---|---|---|
| 最高 | `auto_indicator_preview.py` | kinsho-v1 を3か所／meta と「プロの基本」の言い換え | 16件が解決・増加が止まる |
| 高 | `auto_weekly_strategy.py`・`auto_weekly_review.py` | kinsho-v1 を3か所に配置 | 26件が解決・毎週の増加が止まる |
| 中 | 既存の生成済み42件 | テンプレート修正後に一括で再生成または置換 | 既存分の解消 |

※これは自動監査メモ。最終判断と修正は人間が行う。これは法的アドバイスではない。
