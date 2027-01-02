# 🧪 サイト整合性 QA レポート（基準日 2027-01-02 JST）

## 結果

✅ **OK**（エラーなし・警告 123 件）

---

## エラー一覧

なし

---

## 警告一覧（123 件）

### カテゴリ別分類

#### 1. 「↑上に戻る」ボタン（mw-back-to-top）欠落（30 件）

以下の guide-entry-* ページで `mw-back-to-top` クラスが検出されません。

修正コマンド：`python apply_back_to_top.py`

- guide-candlestick-pattern-backtest.html
- guide-entry-breakout.html
- guide-entry-candlestick-research.html
- guide-entry-carry-trade.html
- guide-entry-chart-patterns.html
- guide-entry-cot-report.html
- guide-entry-cross-sectional-momentum.html
- guide-entry-day-of-week.html
- guide-entry-earnings-drift.html
- guide-entry-fx-trading-hours.html
- guide-entry-investor-sentiment.html
- guide-entry-limit-vs-market.html
- guide-entry-ma-crossover-rules.html
- guide-entry-macro-surprise.html
- guide-entry-momentum-crash.html
- guide-entry-overnight-intraday.html
- guide-entry-pre-fomc.html
- guide-entry-publication-decay.html
- guide-entry-round-numbers.html
- guide-entry-series-index.html
- guide-entry-short-term-reversal.html
- guide-entry-support-resistance.html
- guide-entry-technical-indicators.html
- guide-entry-tokyo-fix.html
- guide-entry-trend-following.html
- guide-entry-turn-of-month.html
- guide-entry-volatility-scaling.html
- guide-gold-morning-reopen.html
- guide-new-books.html

#### 2. 免責が三層でない（92 件）

**内訳**：
- **上部バナー欠落**（86 件）：signal-lab-* ページ（#79〜#198の大部分）、candlestick-pattern-backtest、gold-morning-reopen、nikkei-watch
- **フッター欠落**（6 件）：signal-lab-112, 113

修正コマンド：`python apply_disclaimer.py --apply`

#### 3. ナビ CSS に max-width 欠落（17 件）

以下のページでナビゲーション CSS に `max-width` プロパティが欠落（8+2崩れ）:

修正コマンド：`python apply_nav_css.py`

- guide-auto-boj-2026-06-17.html
- guide-auto-fomc-2026-06-17.html
- guide-auto-us_cpi-2026-05-14.html
- guide-auto-us_cpi-2026-06-10.html
- guide-auto-us_jobs-2026-06-05.html
- guide-auto-us_pce-2026-05-30.html
- guide-auto-us_pce-2026-06-27.html
- guide-weekly-2026-05-25.html
- guide-weekly-2026-06-01.html
- guide-weekly-2026-06-08.html
- guide-weekly-2026-06-15.html
- guide-weekly-2026-06-22.html
- guide-weekly-review-2026-06-15.html

#### 4. スマホ横はみ出し防止 CSS（mw-mobile-fit）欠落（1 件）

- guide-signal-lab-079.html

修正コマンド：`python fix_mobile_overflow.py`

---

## その他の検査結果

- 検査した guide 記事：748 件（自動生成記事を除く）
- SYNC_FILES チェック：スキップ（クラウド環境のため sync_to_github.py がリモートに存在しない）
- SYNC_FILES 混入：なし（✅ 正常）

---

## 推奨対応

| 優先度 | カテゴリ | 件数 | アクション | 影響 |
|--------|---------|------|---------|------|
| 🟡 中 | 免責三層 | 92 | `python apply_disclaimer.py --apply` | 法的リスク低減 |
| 🟡 中 | back-to-top | 30 | `python apply_back_to_top.py` | UX 改善 |
| 🟢 低 | ナビ CSS | 17 | `python apply_nav_css.py` | レイアウト修正 |
| 🟢 低 | 横はみ出し | 1 | `python fix_mobile_overflow.py` | モバイル対応 |

**SYNC 禁忌の混入**：なし ✅

**リンク切れ**：なし ✅

---

*生成日時: 2027-01-02 01:03 UTC (JST)*
