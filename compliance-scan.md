# ⚖️ コンプライアンス巡回レポート（基準日 2026-12-20 09:03 JST）

> **内部監査メモ（非公開）** — 金商法（無登録投資助言業リスク）・景表法・Google AdSense ポリシーの観点から、公開中の guide-*.html を自己点検したもの。法的アドバイスではありません。GitHub の最新（origin/main 6bca9d2）を取り出して確認した。

## サマリー

| 区分 | 件数 | 内訳 |
|---|---|---|
| 🔴 黒（要修正） | 0 | なし |
| 🟡 グレー（要検討） | 28 | auto-indicator 16件＋guide-weekly 12件（すべて同じ2テンプレートが原因） |
| 🟢 白（問題なし） | 9 | news 12/13〜12/18 の6件・signal-lab 179/183/185 の3件 |
| 今回スキャン | 37 | 全 guide-auto-*（36件の状態を grep）＋ guide-weekly 12件の kinsho-v1 ＋ 新規の白9件を本文確認 |

**最優先**: `auto_indicator_preview.py` と `auto_weekly_strategy.py` の2テンプレート（前回までと同じ。今週、auto-indicator は boj-12-19・us_pce-12-19 が増えて累計16件、weekly は 12-21 が増えて累計12件）。

## 引き継ぎ確認（今回 grep で確認）

grep 条件: `data-disclaimer="kinsho-v1"` の件数 / meta description の「トレード戦略を解説」 / 本文 line 169-170 の「プロの基本」。

| ファイル | kinsho-v1（標準3） | 「トレード戦略を解説」 | 「プロの基本」 | 連続 |
|---|---|---|---|---|
| guide-auto-us_cpi-2026-10-14.html | 1 | 1 | 1 | **11回目** |
| guide-auto-us_jobs-2026-10-02.html | 1 | 1 | 1 | **10回目** |
| guide-auto-us_pce-2026-09-26.html | 1 | 1 | 1 | **9回目** |
| guide-auto-boj-2026-10-30.html | 1 | 1 | 1 | **8回目** |
| guide-auto-fomc-2026-11-04.html | 1 | 1 | 1 | **8回目** |
| guide-auto-us_gdp-2026-10-30.html | 1 | 1 | 1 | **8回目** |
| guide-auto-us_pce-2026-10-31.html | 1 | 1 | 1 | **8回目** |
| guide-auto-us_jobs-2026-11-06.html | 1 | 1 | 1 | **7回目** |
| guide-auto-us_cpi-2026-11-12.html | 1 | 1 | 1 | **6回目** |
| guide-auto-jp_gdp-2026-11-14.html | 1 | 1 | 1 | **6回目** |
| guide-auto-us_pce-2026-11-26.html | 1 | 1 | 1 | **4回目** |
| guide-auto-us_jobs-2026-12-04.html | 1 | 1 | 1 | **3回目** |
| guide-auto-fomc-2026-12-16.html | 1 | 1 | 1 | **2回目** |
| guide-auto-us_cpi-2026-12-10.html | 1 | 1 | 1 | **2回目** |
| guide-auto-boj-2026-12-19.html | 1 | 1 | 1 | **1回目** |
| guide-auto-us_pce-2026-12-19.html | 1 | 1 | 1 | **1回目** |

- 本文の該当行: meta は line 11、「プロの基本」は line 169〜170（`5〜10分後の「セカンド・リアクション」を確認するのがプロの基本。`）。全16件で今回も残っていることを grep で確認した。
- 2026-09-19 以前に作られた auto-indicator（20件）は kinsho-v1=3 だが、上の2文言は同じように残っている（kinsho-v1 の欠落は 09-26 以降の生成分から）。
- **guide-weekly-2026-10-05〜12-21（12件）**: kinsho-v1=1（標準3に対し1のみ）。「トレード戦略を解説」「プロの基本」は無し。前回は 12-07 のみ引き継ぎ・12-14 を新規グレーとしていたが、grep で 10-05 以降の全週が同じ状態と確認したため、まとめて計上した。12-21 は新規。

### 指摘と修正案（共通）
1. **免責の不足（金商法・無登録投資助言の防止）**: 冒頭・本文末の kinsho-v1 が無く、footer の1か所のみ。→ テンプレートで3か所に配置。
2. **meta「トレード戦略を解説」**: 個別の売買手法を示す助言に読めるおそれ。→「市場反応の見方を解説」等へ。
3. **「確認するのがプロの基本」**: 読者に特定の行動を促す断定的な言い回し。→「確認する考え方もあります」等へ。
- 本文に「必ず」「確実」等の断定、特定銘柄の売買推奨、利益保証の表現は見つからなかった（グレー理由は上の3点に限る）。

## 白（今回新規に確認）

| ファイル | kinsho-v1 | 所見 | 判定 |
|---|---|---|---|
| guide-news-2026-12-13-triple-cb-hike-yen.html | 3 | 「売買推奨ではありません」「保証するものではありません」を明記・断定なし | 🟢 |
| guide-news-2026-12-14-tankan-mfg-di.html | 3 | 同上 | 🟢 |
| guide-news-2026-12-15-nvidia-china-chip-halt.html | 3 | 同上。個別銘柄に触れるが事実報道＋推奨でない旨あり | 🟢 |
| guide-news-2026-12-16-dow-erases-gains-fed-hike.html | 3 | 同上 | 🟢 |
| guide-news-2026-12-17-sox-broadcom-nikkei-rebound.html | 3 | 同上 | 🟢 |
| guide-news-2026-12-18-boj-hike-1-5.html | 3 | 同上 | 🟢 |
| guide-signal-lab-179.html | 3 | 「必ずデモ口座で」は注意喚起。免責に「勧誘・推奨ではない・将来保証しない」あり | 🟢 |
| guide-signal-lab-183.html | 3 | 同上 | 🟢 |
| guide-signal-lab-185.html | 3 | 同上 | 🟢 |

## 優先修正ロードマップ

| 優先 | 対象 | 修正 | 効果 |
|---|---|---|---|
| 最高 | `auto_indicator_preview.py` | kinsho-v1 を冒頭・本文末・footer の3か所／meta と「プロの基本」の言い換え | 16件が解決・毎回の増加が止まる |
| 高 | `auto_weekly_strategy.py` | kinsho-v1 を3か所に配置 | 12件が解決・毎週の増加が止まる |
| 中 | 既存の生成済み28件 | テンプレート修正後に一括で再生成または置換 | 既存分の解消 |

※これは自動監査メモ。最終判断と修正は人間が行う。これは法的アドバイスではない。
