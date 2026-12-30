# -*- coding: utf-8 -*-
"""
check_site_consistency.py — サイトの「不変条件」を自動検査するリンター
================================================================================
目的: ルールが増えても破綻しないよう、"人間が手で守る前提"をやめて
      "コードが自動で守る"形にする。公開(sync)前に実行し、ミスをライブ前に止める。

新しいルールができたら → この中に検査を1個足すだけ（＝拡張の入口）。

検査内容:
  🚨 SYNC禁忌ファイルが SYNC_FILES に混入していないか（過去の巻き戻し事故の自動防止）
  各 guide-*.html（週次/自動生成を除く）について:
    - kinsho-v1 免責があるか（error）
    - 10ボタンナビがあるか（warning）
    - SYNC_FILES に登録されているか（error: sync されない）
    - sitemap.xml に登録されているか（warning）
    - guides.html にカードがあるか（warning: 一覧から辿れない）
  guides.html のリンク切れ（存在しない guide を指していないか）（error）

exit code: error があれば 1、無ければ 0（CI/フックで分岐できる）

使い方:
  python check_site_consistency.py            # 検査して結果表示
  python check_site_consistency.py --quiet    # エラー時のみ詳細表示
"""
import ast
import fnmatch
import os
import re
import subprocess
import sys
import datetime
import glob

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SD = os.path.dirname(os.path.abspath(__file__))

# SYNC禁忌（CLAUDE.md準拠）: これらが SYNC_FILES に入っていたら巻き戻し事故 → error
SYNC_FORBIDDEN = {
    "index.html", "calendar.html", "charts.html", "vix.html",
    "market-health.html", "hot-assets.html", "sitemap.xml",
    "signals-log.json", "signals-log.csv", "track-record.html",
    "guide-nikkei-watch.html",   # 🆕 2026-12-15 観察日誌（demo-watch.yml が GitHub 側で書き直す）
    "research-list.html",   # 🆕 2026-10-07 検証中リスト（technical-alerts が track-record.html と一緒に生成）
    "political-feed.html", "political-feed.json",
    "youtube-summary.html", "youtube-summary-data.json",
    "fundamental-context.json", "weekly-levels.json", "weekly-zone-plan.md",
    "article-ideas.md", "daily-preview.md", "political-digest.md",
    "compliance-scan.md", "weekly-strategy-context.json",
    "signal-lab-tracker.json",  # 前向きトラッカー状態（routineがGitHub側でupdate/commit。SEEDはsignal_lab_tracker.py内）
    "signals-log-backtest.json",  # 日足リプレイ出力（ローカル/週次再生成の派生データ・大容量。ローカルpush禁止）
    "jp-rankings.json",  # 値上がり/値下がりランキング（jp-rankings.yml が GitHub 側で毎朝生成・コミット。ローカルpush禁止）
    "jp-margin.json",  # 信用残ウォッチ（jp-rankings.yml が build_jp_margin.py で生成・コミット。ローカルpush禁止）
    "jp-highs.json",  # 高値・安値の更新銘柄（jp-rankings.yml が build_jp_highs.py で生成・コミット。日ごとの件数の履歴を持つ＝ローカルpush禁止）
    "jp-rank-news.json",  # 🆕 2026-11-10 ランキングの銘柄の下のニュース（jp-rankings.yml と jp-highs.yml が build_rank_news.py で生成・コミット。ローカルpush禁止）
    "news-ticker.json",  # ⚡最新ニュース・ライブフィード（news-ticker.yml が毎時GitHub側で生成・コミット。ローカルpush禁止）
    "market-health-history.json",  # 市場健康度の日次履歴（update-market-news.yml が GitHub側で生成・コミット。ローカルpush禁止）
    "economic-events.json",  # 経済指標＋市場休場（monthly-calendar-reminder.yml が GitHub側で
                             # generate_market_holidays.py と sync_economic_events.py で生成・コミット。
                             # 元データは generate_market_news.py の ECONOMIC_EVENTS_2026＝そちらを編集する）
    "earnings-calendar.json",  # 決算予定（同ワークフローが build_earnings_calendar.py で
                               # Nasdaq API + yfinance から生成・コミット。ローカルpush禁止）
    "public-data.json",  # ページに出す為替・金・原油（update-market-news.yml が build_public_data.py で生成・コミット）
    "touraku-history.json",  # 騰落レシオの日次履歴（update-market-news.yml が GitHub側で生成・コミット。ローカルpush禁止）
    "edinet-holdings.json",  # 大量保有報告書の新着（edinet-holdings.yml が平日GitHub側で生成・コミット。ローカルpush禁止）
    "edinet-yuho.json",  # 話題の企業の有報本文（edinet-yuho.yml が平日GitHub側で生成・コミット。routine company-weekly-auto が読む。ローカルpush禁止）
    "guide-new-books.html",  # 投資本新刊ウォッチ（routine book-watch-weekly が毎週土曜GitHub側で更新。ローカルpush禁止）
    "idea-inbox.md",  # 研究アイデア受信箱 drafts/idea-inbox.md（routine idea-scout-weekly が毎週日曜GitHub側で追記。照合はbasename）
    # 🆕 2026-07-07 進化ループのローカル専用ファイル（非公開研究＝公開リポへ流出させない）
    "DOCTRINE.md", "hypothesis_queue.md", "_doctrine_check.py", "_hypothesis_registry.json",
    # 🆕 2026-07-31 アーカイブ2種（basename でも止める＝research/ プレフィックス無しで
    # 書かれた場合の保険。ディレクトリ規則は上の検査1の research/ 分岐が担う）
    "DOCTRINE_ARCHIVE.md", "hypothesis_queue_archive.md",
    # 🆕 2026-09-26 研究ラボの出力（GitHub の Actions が生成・前向きの判定の履歴を持つ＝ローカルから push 禁止。
    #   古い版で上書きすると積み上げた前向きの判定が消える）。オーナー指示で Claude が追加。
    "exit-lab.json", "exit-lab.md",            # 出口の相性ラボ（exit-lab.yml・日曜）
    # 🆕 2026-11-17 毎日の新しい方法（method-lab.yml が毎晩作る／routine が毎朝 research_rotation.py で書く。
    #   試した形の一覧・前向き・入れ替えの履歴を持つ＝古い版で上書きすると同じ形を二度試し、外した記録が消える）
    "method-lab.json", "method-lab.md", "method-lab-registry.json",
    "method-writing-notes.md",   # drafts/ の書き方の改善メモ（routine が毎朝書き足す・照合は basename）
    "exit-wall-lab.json", "exit-wall-lab.md",  # 出口の壁ラボ（exit-research.yml・日曜）
    "stop-lab.json", "stop-lab.md",            # 損切りラボ（exit-research.yml・日曜）
    "regime-lab.json", "regime-lab.md",        # 環境の相性ラボ（regime-lab.yml・手動）
    # 🆕 2026-09-26 シグナルの環境の統計（env-profile.yml・月1。月ごとの履歴を持つ＝古い版で上書きすると変化が追えなくなる）
    "signal-env-profile.md", "signal-env-profile.json", "signal-env-profile-history.json",
    # 🆕 2026-09-27 新しい柱・第1波（pillar-lab.yml・手動。事前登録 PILLAR_PREREG.md の指紋付きの結果）
    "pillar-lab.json", "pillar-lab.md",
    "pillar-lab-jp.json", "pillar-lab-jp.md",   # 第2波・日本株（pillar-lab-jp.yml・手動）
    "trend-lab.json", "trend-lab.md",           # トレンドの見方の比べ比べ（trend-lab.yml・手動）
    "combo-lab.json", "combo-lab.md",           # 組み合わせの相性ラボ（combo-lab.yml・手動）
    "exit-ind-lab.json", "exit-ind-lab.md",     # 出口の指標ラボ E1（exit-ind-lab.yml・手動）
    "exit-ind-lab-4h.json", "exit-ind-lab-4h.md",   # 🆕 2026-10-01 M7 腕A 4時間足で同じ総当たり（exit-ind-lab-4h.yml・手動）
    "stop-entry-lab.json", "stop-entry-lab.md",     # 🆕 2026-10-24 SE 損切りの線まで待って同じ向きに指値で入る（stop-entry-lab.yml・手動）
    "combo-forward.json", "combo-forward.md",   # 🆕 2026-09-27 前向きの観察（combo-forward.yml・月1。区切りの記録を持つ）
    "yori-lab.json", "yori-lab.md",             # 🆕 2026-09-28 J4 寄り付きラボ（yori-lab.yml・手動。銘柄名は出さない）
    "yori-forward.json", "yori-forward.md",     # 🆕 2026-09-28 J4F 寄り付きの前向き（yori-forward.yml・平日。積み上げた取引と判定を持つ）
    "london-lab.json", "london-lab.md",         # 🆕 2026-09-30 L1・L2 ロンドン時間のドルの流れ（london-lab.yml・手動。検証済みリストの元にもなる）
    "london-hold-lab.json", "london-hold-lab.md",   # 🆕 2026-09-30 L4 ロンドン時間に入って長めに持つ（london-hold-lab.yml・手動）
    "hold-lab.json", "hold-lab.md",             # 🆕 2026-10-05 R1 持ち方の研究（hold-lab.yml・手動。ビットコインと株価指数）
    "buy-lab.json", "buy-lab.md",               # 🆕 2026-10-05 R2 余剰資金の入れ方（buy-lab.yml・手動。一括・分ける・下がったら買う）
    "calendar-lab.json", "calendar-lab.md",     # 🆕 2026-10-05 R3 株価指数の時間の癖（calendar-lab.yml・手動。月末月初・日中のモメンタム）
    "calendar-forward.json", "calendar-forward.md",   # 🆕 2026-10-05 R3F 月末月初の前向きの観察（calendar-forward.yml・月1。取引の記録を持つ）
    "wb-forward.json", "wb-forward.md",   # 🆕 2026-12-16 夜 WBF ポンド豪ドルの前の週の高値・安値ブレイクの前向き（wb-forward.yml・週1。積み上げた記録を持つ）
    "sw2-forward.json", "sw2-forward.md",   # 🆕 2026-12-18 SW2F シグナル研究の幕引きで残った95区画の前向き（sw2-forward.yml・積み上げた記録）
    "nasdaq-night-forward.json", "nasdaq-night-forward.md",   # 🆕 2026-12-19 NYNF ナスダックの夜だけ持つ形の前向き（nasdaq-night-forward.yml・週1・積み上げた記録）
    "london-us-forward.json", "london-us-forward.md",   # 🆕 2026-12-19 LN3F 米国だけ上げの日の日経の買い（3％の損切り付き）の前向き（london-us-forward.yml・週1・積み上げた記録）
    "both-down-forward.json", "both-down-forward.md",   # 🆕 2026-12-19 LN4F 両方下げの日の日経の買い（3％の損切り付き）の前向き（both-down-forward.yml・週1・積み上げた記録）
    "london-only-forward.json", "london-only-forward.md",   # 🆕 2026-12-19 LN5F ロンドンだけ上げの日の日経の売り（3％の損切り付き）の前向き（london-only-forward.yml・週1・積み上げた記録）
    "rebalance-forward.json", "rebalance-forward.md",   # 🆕 2026-12-18 R12F 月末の年金のリバランスの逆の前向き（rebalance-forward.yml・月1・積み上げた記録）
    "rebalance-stop-forward.json", "rebalance-stop-forward.md",   # 🆕 2026-12-19 R12S 上の損切り付き（rebalance-stop-forward.yml・月1・積み上げた記録）
    "bond-month-forward.json", "bond-month-forward.md",   # 🆕 2026-12-23 BF1F 月末の米国債の前向き（bond-month-forward.yml・月1・積み上げた記録）
    "carry-stop-forward.json", "carry-stop-forward.md",   # 🆕 2026-12-19 CIS 金利の高い通貨と株価指数を持つ形の損切り付き（carry-stop-forward.yml・月1・積み上げた記録）
    "carry-index-forward.json", "carry-index-forward.md",   # 🆕 2026-12-16 CIF 金利の高い通貨と株価指数を持つ形の前向き（carry-index-forward.yml・月1。積み上げた記録を持つ）
    "fx-month-end-lab.json", "fx-month-end-lab.md",   # 🆕 2026-10-05 R4 月末の値決め前の為替ヘッジ（fx-month-end-lab.yml・手動）
    "holiday-lab.json", "holiday-lab.md",       # 🆕 2026-10-05 R5 日本の祝日の前の日（holiday-lab.yml・手動）
    "r4-window-lab.json", "r4-window-lab.md",   # 🆕 2026-10-05 夜 R4 腕C 正確なロンドンの窓（r4-window-lab.yml・手動）。腕B の r4-armb.* は手元の成果なので入れない
    "fx-confirm-lab.json", "fx-confirm-lab.md", # 🆕 2026-10-08 XC X の候補を昔の期間で確かめる（fx-confirm-lab.yml・手動）
    "fx-clock-lab.json", "fx-clock-lab.md",     # 🆕 2026-10-07 X 為替の時計の癖（fx-clock-lab.yml・手動）
    "intl-tom-lab.json", "intl-tom-lab.md",     # 🆕 2026-10-05 深夜 R6 ほかの国の月末月初（intl-tom-lab.yml・手動）
    "highs-trap-lab.json", "highs-trap-lab.md", # 🆕 2026-10-06 J10 高値更新の翌朝の罠（highs-trap-lab.yml・手動。銘柄名は出さない）
    "highs-trap-forward.json", "highs-trap-forward.md",   # 🆕 2026-10-06 J10F 罠の目印の前向き（highs-trap-forward.yml・平日。積み上げた取引と判定を持つ）
    "index-open-lab.json", "index-open-lab.md",   # 🆕 2026-10-06 R7 株価指数の朝の窓・夜の上げ（index-open-lab.yml・手動）
    "night-history-lab.json", "night-history-lab.md",   # 🆕 2026-10-08 R8 日経平均の夜の上げを昔の時代で（night-history-lab.yml・手動）
    "short-side-lab.json", "short-side-lab.md",   # 🆕 2026-10-08 J30 目印の付いた株を寄りで売る（short-side-lab.yml・手動）
    "auction-lab.json", "auction-lab.md",   # 🆕 2026-10-08 J31 板寄せどうしで数え直す（auction-lab.yml・手動）
    "stop-short-lab.json", "stop-short-lab.md",   # 🆕 2026-10-08 J32 J31 の売りに損切り（stop-short-lab.yml・手動）
    "auction-forward.json", "auction-forward.md",   # 🆕 2026-10-08 J31F 空売りの前向き（auction-forward.yml・平日）
    "size-short-lab.json", "size-short-lab.md",   # 🆕 2026-10-08 J33 建玉の大きさ（size-short-lab.yml・手動）
    "market-adj-lab.json", "market-adj-lab.md",   # 🆕 2026-10-08 J34 相場全体を差し引く（market-adj-lab.yml・手動）
    "hedge-short-lab.json", "hedge-short-lab.md",   # 🆕 2026-10-08 J35 1321.T で打ち消す（hedge-short-lab.yml・手動）
    "taishaku-lab.json", "taishaku-lab.md",   # 🆕 2026-10-08 J36 貸借銘柄だけ（taishaku-lab.yml・手動）
    "size-tai-lab.json", "size-tai-lab.md",   # 🆕 2026-10-08 J37 貸借銘柄だけの建玉の大きさ（size-tai-lab.yml・手動）
    "b-split-lab.json", "b-split-lab.md",     # 🆕 2026-10-08 J38 目印B を区切りで分ける（b-split-lab.yml・手動）
    "size-w6-lab.json", "size-w6-lab.md",     # 🆕 2026-10-08 J39 窓 +6% 以上だけの建玉の大きさ（size-w6-lab.yml・手動）
    "sq-week-lab.json", "sq-week-lab.md",     # 🆕 2026-10-08 R9 SQ週（sq-week-lab.yml・手動）
    "short-limits.json", "short-limits.md",   # 🆕 2026-10-08 J40 売り禁・規制の前向き記録（short-limits.yml）
    "tom-basket-lab.json", "tom-basket-lab.md",   # 🆕 2026-10-08 J41 月末月初の個別株の籠（tom-basket-lab.yml・手動）
    "momentum-lab.json", "momentum-lab.md",       # 🆕 2026-10-08 J42 日本株の数か月単位のモメンタム（momentum-lab.yml・手動）
    "highs-shape-lab.json", "highs-shape-lab.md",   # 🆕 2026-10-27 J48 上場来高値の「形」（highs-shape-lab.yml・手動）
    "highs-shape-forward.json", "highs-shape-forward.md",   # 🆕 2026-10-27 J48F 急騰型の罠と下げの前向き（highs-shape-forward.yml・週1。判定を持つ）
    "highs-entry-lab.json", "highs-entry-lab.md",   # 🆕 2026-10-28 J49 上場来高値の罠の見分け・押し目の深さ・手じまい（highs-entry-lab.yml・手動）
    "highs-entry-forward.json", "highs-entry-forward.md",   # 🆕 2026-10-28 J49F 罠の目印の前向き（highs-entry-forward.yml・週1。判定を持つ）
    "tdnet-events.csv", "tdnet-days.json",       # 🆕 2026-10-27 TDnet の開示の種類（tdnet-events.yml・平日。約1か月しか残らない＝古い版で上書きすると戻せない）
    "highs-tdnet.csv", "highs-tdnet.md",         # 🆕 2026-10-27 台帳のケース×その前30日の開示（tdnet-events.yml）
    "disclosure-timing-forward.csv", "disclosure-timing-forward.json",   # 🆕 2026-11-17 J52F 入るタイミングの前向き（tdnet-reaction.yml の中。1回だけの判定を持つ）
    "trade-journal.json",   # 🆕 2026-11-24 OJ オーナーの裁量の取引の記録（クラウドのセッションが trade_journal.py で足す・30件ごとの判定を固定して持つ＝古い版で上書きすると記録と判定が消える）
    "tdnet-reaction.csv", "tdnet-reaction-days.json", "tdnet-reaction-trend.json",   # 🆕 2026-11-10 J51 開示→次の丸1日の値動き（tdnet-reaction.yml・平日・試験。送った日の記録と1回だけの判定を持つ＝古い版で上書きすると同じメールが2通・判定が消える）
    "momentum-forward.json", "momentum-forward.md",   # 🆕 2026-10-08 J42F 一番上げた10銘柄の前向き（momentum-forward.yml・月1）
    "tsmom-lab.json", "tsmom-lab.md",             # 🆕 2026-10-08 夜 R11 株価指数・商品と為替の時系列モメンタム（tsmom-lab.yml・手動）
    "sq-morning-lab.json", "sq-morning-lab.md",   # 🆕 2026-10-09 J43 SQの日の朝は特別か（sq-morning-lab.yml・手動）
    "highs-ledger.csv", "highs-ledger.md",         # 🆕 2026-10-09 J44 高値更新の台帳（jp-highs.yml の中で highs_ledger.py が毎日書く）
    "lunch-gap-lab.json", "lunch-gap-lab.md",     # 🆕 2026-10-08 R10 昼休みの窓（lunch-gap-lab.yml・手動）
    "lunch-gap-forward.json", "lunch-gap-forward.md",   # 🆕 2026-10-08 R10F 昼休みの窓の前向き（lunch-gap-forward.yml・平日）
    "sc2-lab.json", "sc2-lab.md",   # 🆕 2026-12-06 SC2 手法2をオーナーの説明どおりに昔の5分足で1回だけ（sc2-lab.yml・手動。check の件数と1回だけの判定を持つ）
    "sc-lab.json", "sc-lab.md",   # 🆕 2026-12-05 SC1 手法2を昔の5分足で1回だけ（sc-lab.yml・手動。check の件数と1回だけの判定を持つ）
    "nikkei-random-lab.json", "nikkei-random-lab.md",   # 🆕 2026-12-07 NR1 日経225にでたらめに入る（nikkei-random-lab.yml・手動。check の件数と1回だけの判定を持つ）
    "nikkei-width-lab.json", "nikkei-width-lab.md",   # 🆕 2026-12-07 NR2（日経225にでたらめに入る・幅を25通りに）
    "nikkei-dow-lab.json", "nikkei-dow-lab.md",       # 🆕 2026-12-07 NR4（日経225・前の晩のNYダウの逆の向きで東京時間に入る）
    "nikkei-entry-search4.json", "nikkei-entry-search4.md",   # 🆕 2026-12-11 NR8（日経225・まだ使っていない材料〔前の日の後場と引け前・キリのいい数字・その日の平均値と高値安値の順・前日比・週と金曜〕の入口 444通りから全期間で候補5つ→前向き NR8F で確かめる）
    "nikkei-entry-search5.json", "nikkei-entry-search5.md",   # 🆕 2026-12-12 NR9（日経225・その日の引けに入り次の東証の日に出る＝1晩だけ持つ入口 210通りから全期間で候補5つ→前向き NR9F で確かめる・週末と連休はまたがない）
    "nikkei-overnight-lab.json", "nikkei-overnight-lab.md",   # 🆕 2026-12-13 NR10（日経225先物・日中の引けで買い翌朝 8:45 の寄りで売る夜の買い・先物の費用 1点・平日の晩・1回だけの判定を持つ）
    "nikkei-overnight-stop-lab.json", "nikkei-overnight-stop-lab.md",   # 🆕 2026-12-13 NR11（NR10 の夜持ちに夜間立会の間だけ効く損切りを7段階・曜日ごと）
    "nikkei-overnight-size-lab.json", "nikkei-overnight-size-lab.md",   # 🆕 2026-12-13 NR12（NR10F の8通りを100万円から回す・読むだけ）
    "gold-night-lab.json", "gold-night-lab.md",   # 🆕 2026-12-15 GN1（金の時間帯の癖：アジアの時間の買い・ロンドンの値決めの間の売り・1回だけの判定の記録）
    "vol-size-lab.json", "vol-size-lab.md",       # 🆕 2026-12-15 VM1（日経先物の夜持ちで値動きの大きさに合わせて枚数を変える・1回だけの判定の記録）
    "split-search-lab.json", "split-search-lab.md",   # 🆕 2026-12-15 SR1（①⑤⑥の細分化の総当たり・1回だけの判定の記録）
    "sr1-gold-spread.json", "sr1-gold-spread.md",
    "week-break-lab.json", "week-break-lab.md",
    "cme-gap-lab.json", "cme-gap-lab.md",             # 🆕 2026-12-16 CG1（BTC の CME の窓・1回だけの判定の記録）       # 🆕 2026-12-16 WB1（前の週の高値・安値ブレイク・1回だけの判定の記録）     # 🆕 2026-12-16 SR1-G の ✅ の売り買いの差の確かめ（読むだけ）
    "ichimoku-lab.json", "ichimoku-lab.md", "ic2-lab.json", "ic2-lab.md", "nikkei-oc-lab.json", "nikkei-oc-lab.md", "nikkei-oc-forward.json", "nikkei-oc-forward.md",       # 🆕 2026-12-17 IC1（一目均衡表×ドル円5分足・1回だけの判定の記録）
    "n225-review-lab.json", "n225-review-lab.md",   # 🆕 2026-12-15 IR1（日経225 の定期入れ替え・1回だけの判定の記録）
    "rebalance-lab.json", "rebalance-lab.md",     # 🆕 2026-12-18 R12（月末の年金のリバランスの逆・1回だけの判定の記録）
    "vix-turn-lab.json", "vix-turn-lab.md",       # 🆕 2026-12-18 R13（恐怖のピークを越えたら買う・1回だけの判定の記録）
    "nt-ratio-lab.json", "nt-ratio-lab.md",       # 🆕 2026-12-15 NT1（日経と TOPIX の ETF の比の行き過ぎの戻り・1回だけの判定の記録）
    "weekly-reversal-lab.json", "weekly-reversal-lab.md",   # 🆕 2026-12-15 WR1（日本株の1週間の逆張り・1回だけの判定の記録）
    "weekly-reversal-forward.json", "weekly-reversal-forward.md",   # 🆕 2026-12-15 WR1F（上げた株は次の週に弱いか・前向きの週ごとの記録と判定）
    "intraday-disclosure-forward.json", "intraday-disclosure-forward.csv",   # 🆕 2026-12-15 DC1F（場中の業績修正のあと引けまで・前向きの記録と判定）
    "nikkei-entry-search3.json", "nikkei-entry-search3.md",   # 🆕 2026-12-10 NR7（日経225・NR5／NR6 で使っていない材料〔日本の暦・前場と後場・前の日の値幅と今朝の位置・荒さ〕の入口 504通り・関門 0.05÷15）
    "nikkei-portfolio-lab.json", "nikkei-portfolio-lab.md",   # 🆕 2026-12-11 NP1（日経の検証中の4つの手法をまとめて100万円から回す・読むだけ・nikkei-portfolio-lab.yml・手動）
    "nikkei-entry-search2.json", "nikkei-entry-search2.md",   # 🆕 2026-12-10 NR6（日経225・NR5 で使っていない材料〔暦・前の日の形・トレンドの位置・ほかの市場〕の入口 912通り）
    "nikkei-entry-search.json", "nikkei-entry-search.md",   # 🆕 2026-12-10 NR5（日経225・東京時間に1日1回の入口 828通りを 2021〜24 で選び 2025〜26 で確かめる）
    "nikkei-nr8-forward.json", "nikkei-nr8-forward.md",   # 🆕 2026-12-12 NR8F（日経の入口の候補5つの前向き＝積み上げた判定を持つ）
    "nikkei-nr9-forward.json", "nikkei-nr9-forward.md",   # 🆕 2026-12-12 NR9F（日経の1晩だけ持つ入口の候補5つの前向き＝積み上げた判定を持つ）
    "nikkei-nr10-forward.json", "nikkei-nr10-forward.md",   # 🆕 2026-12-13 NR10F（日経先物の引けで買い翌朝 8:45 の寄りで売る・前向き＝積み上げた判定を持つ）
    "nikkei-streak-forward.json", "nikkei-streak-forward.md",   # 🆕 2026-12-10 NR6F（3日続けて上げた翌朝に日経を売る・前向き＝積み上げた判定を持つ）
    "nikkei-nyup-forward.json", "nikkei-nyup-forward.md",   # 🆕 2026-12-10 NR5F（NYが大きく上げた翌朝に日経を売る・前向き＝積み上げた判定を持つ）
    "nikkei-edge-lab.json", "nikkei-edge-lab.md",     # 🆕 2026-12-07 NR3（日経225・入る理由を足す〔朝の向き・直近30分〕と指値）
    "oj6-forward.json", "oj6-forward.md",   # 🆕 2026-12-01 OJ6F 決まりの紙 v6 の押し目の前向き（oj6-forward.yml・火〜土の朝。数えた日と取引と判定を持つ）
    "fx-value-lab.json", "fx-value-lab.md",       # 🆕 2026-10-10 F2 為替の割安と経済の勢い（fx-value-lab.yml・手動）
    "fund-combo-lab.json", "fund-combo-lab.md",   # 🆕 2026-10-10 F3 ファンダの向き×トレンド×オシレーター（fund-combo-lab.yml・手動）
    "highs-trap-small.json", "highs-trap-small.md",   # 🆕 2026-10-06 J11 J10 の目印を約400銘柄の外で（highs-trap-small.yml・手動）
    "lows-trap-lab.json", "lows-trap-lab.md",         # 🆕 2026-10-06 J12 安値更新の翌朝（lows-trap-lab.yml・手動）
    "gap-lab.json", "gap-lab.md",                     # 🆕 2026-10-06 J13 窓を開けて寄った株（gap-lab.yml・手動）
    "gap-forward.json", "gap-forward.md",             # 🆕 2026-10-06 J13F 窓の戻し・前向き（gap-forward.yml・平日）
    "gap-history-lab.json", "gap-history-lab.md",     # 🆕 2026-10-07 J14 窓の戻しを昔の期間で（gap-history-lab.yml・手動）
    "gap-split-lab.json", "gap-split-lab.md",         # 🆕 2026-10-07 J15 その銘柄だけの窓か相場全体の窓か（gap-split-lab.yml・手動）
    "prevday-lab.json", "prevday-lab.md",             # 🆕 2026-10-07 J16 前の日に大きく動いた株の翌朝（prevday-lab.yml・手動）
    "prevgap-lab.json", "prevgap-lab.md",             # 🆕 2026-10-07 J17 前の日の上げ×その銘柄だけの窓（prevgap-lab.yml・手動）
    "third-period-lab.json", "third-period-lab.md",   # 🆕 2026-10-07 J18 目印を2006〜2016年で確かめる（third-period-lab.yml・手動）
    "bounce-cost-lab.json", "bounce-cost-lab.md",     # 🆕 2026-10-07 J19 安く寄った株の戻りを銘柄ごとの費用で（bounce-cost-lab.yml・手動）
    "prevgap-forward.json", "prevgap-forward.md",   # 🆕 2026-10-07 J17F 寄りで買わない目印の前向き（prevgap-forward.yml・平日）
    "tvsurge-forward.json", "tvsurge-forward.md",   # 🆕 2026-10-07 夜 J26F 目印C 前の日の売買代金の急増の前向き（tvsurge-forward.yml・平日）
    "main-field-lab.json", "main-field-lab.md",       # 🆕 2026-10-07 J20 主戦場を翌朝の寄りで買うと（main-field-lab.yml・手動）
    "landmine-lab.json", "landmine-lab.md",           # 🆕 2026-10-07 J21 主戦場から地雷を外すと（landmine-lab.yml・手動）
    "open30-lab.json", "open30-lab.md",               # 🆕 2026-10-07 J22 9:00〜9:30 に上がった株・下がった株の法則（open30-lab.yml・手動）
    "jp-prob-model.json", "jp-prob-lab.md",   # 🆕 2026-12-30 J60 上がる・下がる確率の重みと答え合わせ（jp-prob-lab.yml）
    "open30-follow-lab.json", "open30-follow-lab.md",   # 🆕 2026-12-20 J58 9:30までの動き→前場・大引けまで続くか（open30-follow-lab.yml・手動）
    "open30-follow-lab-r.json", "open30-follow-lab-r.md",   # 🆕 2026-12-20 夜 J58R 保管庫120日での数え直し（open30-follow-r.yml）
    "open30-prev-lab.json", "open30-prev-lab.md",   # 🆕 2026-12-21 夜 J58P J58 の過去データを前の日の売買代金で割って（open30-prev-lab.yml・手動）
    "open30-vol-lab.json", "open30-vol-lab.md",   # 🆕 2026-12-21 夜 J58V J58 の過去データで出来高がふだんの何倍か（open30-vol-lab.yml・手動）
    "jp-5m-archive.json",                              # 🆕 2026-12-20 日本株の5分足の保管庫の状態（jp-5m-archive.yml・数だけ）
    "dip-lab.json", "dip-lab.md",                     # 🆕 2026-10-07 J23 寄りのあとの急落は何％で反転するか（dip-lab.yml・手動）
    "cost-recount-lab.json", "cost-recount-lab.md",   # 🆕 2026-10-07 J24 J19・J23 の費用の数え直し（cost-recount-lab.yml・手動）
    "market-dip-lab.json", "market-dip-lab.md",       # 🆕 2026-10-07 J25 相場全体が安く寄った朝の深い下げ（market-dip-lab.yml・手動）
    "market-dip-forward.json", "market-dip-forward.md",   # 🆕 2026-10-07 J25F 同・前向き（market-dip-forward.yml・平日）
    "open30-history-lab.json", "open30-history-lab.md",   # 🆕 2026-10-07 夜 J26 J22 の目印を昔の2つの時代で（open30-history-lab.yml・手動）
    "open5-skip-lab.json", "open5-skip-lab.md",   # 🆕 2026-10-07 夜 J27 最初の5分のあと足を1本空けても戻るか（open5-skip-lab.yml・手動）
    "spread-lab.json", "spread-lab.md",   # 🆕 2026-10-07 夜 J28 売り買いの差の見積もりを日足と5分足で比べる（spread-lab.yml・手動）
    "bounce-range-lab.json", "bounce-range-lab.md",   # 🆕 2026-10-07 夜 J29 安く寄った株の戻りを費用に幅を持たせて数え直す（bounce-range-lab.yml・手動）
    "verified-list.md",                         # 🆕 2026-09-28 検証済みリスト（verified_list.py が前向きの記録から組み立てる）
    "promotion-list.md",                        # 🆕 2026-09-30 昇格リスト（promotion_list.py が記録から組み立てる・research-lists.yml／yori-forward.yml）
    "signals-recent.json",                      # 🆕 2026-09-30 AT3 直近7日の4時間足の合図の写し（technical-alerts.yml が build_signals_recent.py で書く）
    "box-lab.json", "box-lab.md",               # 🆕 2026-09-27 S1 時間帯の箱の抜け（box-lab.yml・手動。スキャルピング本の整理から）
    "event-dir-lab.json", "event-dir-lab.md",   # 🆕 2026-09-27 S2 重要な発表のあとの向き（event-dir-lab.yml・手動。B2 の続き）
    "round-lab.json", "round-lab.md",           # 🆕 2026-09-28 S3 キリの良い値（round-lab.yml・手動。スキャルピング本の最後の候補）
    "candle-lab.json", "candle-lab.md",         # 🆕 2026-09-27 C1 シグナルの直前の足の形（candle-lab.yml・手動。FX本100冊の下調べから）
    "pattern-lab.json", "pattern-lab.md",       # 🆕 2026-09-28 C2 チャートパターン（pattern-lab.yml・手動。FX本100冊の最後の候補）
}

errors = []
warnings = []

# 🛡️ 2026-07-05: sync_to_github.py スタブ上書き事故の再発防止。
# GitHub側の sync_to_github.py は publish_article のクラウド用スタブ＝本物ではない。
# リモートから取り込むと本物（全SYNC_FILESリスト+staleガード）が消える（実際に起きた→OneDrive版履歴で復旧）。
# 2026-07-08 修正: クラウド環境（GITHUB_ACTIONS_RUN=true または スタブ判定）では
#   スタブは「想定どおり」のため、エラーではなく警告に留めSYNC_FILES系チェックをスキップ。
#   ローカル環境でスタブ化していた場合だけエラー（事故防止のガードを維持）。
_stg = os.path.join(SD, "sync_to_github.py")
_is_cloud_stub = False
if os.path.exists(_stg):
    _stg_src = open(_stg, encoding="utf-8", errors="replace").read()
    _is_stub = os.path.getsize(_stg) < 20000 or "staleness" not in _stg_src
    _in_cloud = (os.environ.get("GITHUB_ACTIONS_RUN") == "true"
                 or "sync stub for cloud" in _stg_src)
    if _is_stub and _in_cloud:
        _is_cloud_stub = True
        warnings.append("sync_to_github.py はクラウド用スタブ（想定どおり）→ SYNC_FILES 系チェックをスキップ")
    elif _is_stub:
        errors.append("🚨 sync_to_github.py がスタブ/破損の疑い（<20KB or staleガード無し）"
                      "→ リモートの616Bスタブで上書きした可能性。OneDriveバージョン履歴から復元すること")


def _in_git_worktree():
    """このチェックが git リポジトリの中で走っているか。

    🔑 ローカルPCの作業フォルダは git リポジトリではない（CLAUDE.md「作業フォルダ」）。
    クラウド側（GitHub Actions / routine / Claude セッション）は必ずリポジトリ内で走る。
    guides.html の鮮度が保証されるのはリポジトリ内だけなので、「カードが無い」を
    **error に格上げしてよいのはリポジトリ内のときだけ**（ローカルは記事ミラーが先に来て
    カードが後から届くため、error にすると sync が止まって人を困らせる）。
    """
    try:
        r = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"],
                           cwd=os.path.dirname(os.path.abspath(__file__)),
                           capture_output=True, text=True, timeout=20)
        return r.returncode == 0 and r.stdout.strip() == "true"
    except Exception:
        return False


def _read(p):
    with open(os.path.join(SD, p), encoding="utf-8") as f:
        return f.read()


def _exists(p):
    return os.path.exists(os.path.join(SD, p))


def get_sync_files():
    """sync_to_github.py の SYNC_FILES を正規表現で抽出（importせず安全に）。
    sync_to_github.py はローカル専用（GitHub 未追跡）なので、リモート(routine)実行時は不在。
    クラウドスタブ（_is_cloud_stub=True）の場合も None を返してスキップ（偽陽性防止）。"""
    if not _exists("sync_to_github.py"):
        return None
    if _is_cloud_stub:
        return None
    s = _read("sync_to_github.py")
    m = re.search(r"SYNC_FILES\s*=\s*\[(.*?)\n\]", s, re.S)
    if not m:
        warnings.append("sync_to_github.py の SYNC_FILES ブロックを解析できない → SYNC_FILESチェックをスキップ")
        return None
    return set(re.findall(r'"([^"]+)"', m.group(1)))


def check_economic_events(today=None):
    """経済カレンダーの決定論検査（2026-07-02 の日付誤り事故=CPI 7/10等の再発防止）。
    誤りやすいのは「パターン外挿で足した未来の日付」。機械で検査できる不変条件だけ見る:
      雇用統計=金曜 / high・mid指標が土日は疑わしい / FOMC結果=公式日程（FOMC_OFFICIAL）±1日 / ECB=木曜が通例。
    年ごとの表（ECONOMIC_EVENTS_<年>）をぜんぶ見る＝年は表の名前で決まる。"""
    import datetime as dt
    if not _exists("generate_market_news.py"):
        return
    tables = _economic_event_tables()
    if not tables:
        warnings.append("ECONOMIC_EVENTS_<年> の表が解析できない → カレンダー日付検査をスキップ")
        return
    today = today or dt.date.today()            # today を渡せるのはテスト用（年またぎを固定の日付で確かめる）
    # 🆕 2026-11-12 年またぎ: 今年の表が無い＝カレンダーも発表前のメールも黙る。翌年の表は10月から催促する
    #    （米労働省・FRB・日銀・ECB・英中銀は、例年この時期までに翌年の日程を出している）
    #    ⚠️ error にはしない＝ここで止めると関係のない記事の公開まで全部止まる。先詰まりは月次メールと automation-health §⑬ も見ている
    if today.year not in tables:
        warnings.append(f"🚨 カレンダー: ECONOMIC_EVENTS_{today.year} の表が無い（今年の経済指標が1件も出ない・発表前のメールも黙る）"
                        f"→ generate_market_news.py に公式の日程で作る")
    elif today.month >= 10 and today.year + 1 not in tables:
        warnings.append(f"カレンダー: ECONOMIC_EVENTS_{today.year + 1} の表がまだ無い（年が変わると経済指標が空になる）"
                        f"→ 各国の公式の日程で確かめて作る（曜日や前の年から推測しない）")
    for year in sorted(tables):
        fomc_official = FOMC_OFFICIAL.get(year)
        if fomc_official is None and year >= today.year and any("FOMC" in r[4] and "結果" in r[4] for r in tables[year]):
            warnings.append(f"カレンダー: {year}年のFOMCの公式日程が check_site_consistency.py の FOMC_OFFICIAL に無い"
                            f"＝FOMC の日付を点検できない（federalreserve.gov の日程を足す）")
        for mo_s, dy_s, region, imp, name in tables[year]:
            mo, dy = int(mo_s), int(dy_s)
            try:
                d = dt.date(year, mo, dy)
                wd = d.weekday()
            except ValueError:
                warnings.append(f"カレンダー: {year}/{mo}/{dy}「{name}」＝存在しない日付")
                continue
            if d < today:
                continue  # 過去分は表示済み＝修正不能。検査は未来の日付のみ（警告ノイズ防止）
            if "中国" in name and "PMI" in name:
                continue  # 中国国家統計局PMIは月末公表＝土日もあり得る（正当な例外）
            if "雇用統計" in name and region == "us" and wd != 4:   # 英雇用統計（ONS）は火曜が通例＝金曜の決まりは米だけ
                warnings.append(f"カレンダー: {year}/{mo}/{dy}「{name}」が金曜でない（米雇用統計は原則金曜）＝要確認")
            elif wd >= 5 and "休場" not in name:
                warnings.append(f"カレンダー: {year}/{mo}/{dy}「{name}」が{'土日'[wd - 5]}曜＝日付要確認")
            if "FOMC" in name and "結果" in name and fomc_official is not None:
                near = any(abs((d - dt.date(year, om, od)).days) <= 1 for om, od in fomc_official)
                if not near:
                    warnings.append(f"カレンダー: {year}/{mo}/{dy}「{name}」が公式FOMC日程(±1日)と不一致＝要確認")
            if "ECB" in name and wd != 3:
                warnings.append(f"カレンダー: {year}/{mo}/{dy}「{name}」が木曜でない（ECB理事会は木曜が通例）＝要確認")


# FOMC の決定日（federalreserve.gov/monetarypolicy/fomccalendars.htm・米東部の日付）。年ごとに1行足す
FOMC_OFFICIAL = {
    2026: {(1, 28), (3, 18), (4, 29), (6, 17), (7, 29), (9, 16), (10, 28), (12, 9)},
    2027: {(1, 27), (3, 17), (4, 28), (6, 9), (7, 28), (9, 15), (10, 27), (12, 8)},   # 2026-11-12 に公式で確かめた
}


def _economic_event_tables():
    """generate_market_news.py の年ごとの表「ECONOMIC_EVENTS_<4桁の年> = [...]」を {年: [(月, 日, 国, 重要度, 名前), ...]} で返す。
    🚨 2026-11-12 まで "ECONOMIC_EVENTS_2026" と dt.date(2026, …) が直に書いてあり、翌年の表を作っても点検されなかった。"""
    out = {}
    for t in re.finditer(r"^ECONOMIC_EVENTS_(\d{4})\s*=\s*\[(.*?)\n\]", _read("generate_market_news.py"), re.S | re.M):
        out[int(t.group(1))] = re.findall(r'\(\s*(\d+),\s*(\d+),\s*"(\w+)",\s*"(\w+)",\s*"([^"]+)"', t.group(2))
    return out


def check_sync_forbidden(sync_files):
    """SYNC禁忌の判定（3層: 個別禁忌リスト / `_`プレフィックス / research/ ディレクトリ）。

    2026-07-31 に main() から切り出しただけで判定内容は不変＝回帰テスト
    `_test_sync_research_guard.py` がここを直接呼べるようにするため。
    """
    for f in sorted(sync_files):
        base = os.path.basename(f)
        if base in SYNC_FORBIDDEN or f in SYNC_FORBIDDEN or re.match(r"technical-alerts-history.*\.json$", base):
            errors.append(f"🚨 SYNC禁忌ファイルが SYNC_FILES に混入: {f}（ローカルpushで巻き戻し事故の恐れ）")
        elif base.startswith("_") and f.replace("\\", "/") != PAGES_CONFIG:
            # 🆕 2026-07-07: 「_プレフィックス＝ローカル専用（非公開研究/個人データ）」規約をコードで強制
            #   例外は Pages の設定 _config.yml だけ（Jekyll がリポジトリ直下のこの名前しか読まない）
            errors.append(f"🚨 ローカル専用（_プレフィックス）ファイルが SYNC_FILES に混入: {f}（非公開研究の流出防止）")
        elif re.match(r"(?i)(detailed)?statement.*\.html?$", base):
            # 🆕 2026-09-27: MT4 の口座履歴（Statement.htm）＝名前・口座番号・全取引が入った個人の記録。
            #   投資スタイル診断（style_diagnosis.py）の入力で、置き場所は research/ の下。名前で止める保険
            errors.append(f"🚨 MT4 の口座履歴が SYNC_FILES に混入: {f}（個人の取引記録の流出防止）")
        elif f.replace("\\", "/").startswith("drafts/") and base.startswith("draft-"):
            # 🆕 2026-10-04: 下書き（drafts/draft-*.html）はルーティンが GitHub 側で作る非公開の置き場。
            #   10/2 の研究日誌が下書きのパスのまま publish_article に通し、SYNC_FILES に入った
            errors.append(f"🚨 下書き（drafts/draft-*）が SYNC_FILES に混入: {f}（公開物ではない・GitHub 側で生成）")
        elif f.replace("\\", "/").startswith(("yutai-edinet/", "po-edinet/")):
            # 🆕 2026-09-30: 株主優待の有報あつめ（yutai-edinet.yml が GitHub 側で積み上げる）。
            #   古い版で上書きすると取り終えた日・読んだ有報の記録が消える＝ローカルから push しない
            errors.append(f"🚨 GitHub 側で生成する yutai-edinet/・po-edinet/ が SYNC_FILES に混入: {f}（巻き戻し事故の恐れ）")
        elif f.replace("\\", "/").startswith(("fx-bars/", "fx-new/")) or base.endswith(".bi5"):
            # 🆕 2026-10-07: 為替の値段の置き場（fx_bars.py・Dukascopy の1時間足）。actions/cache と artifact だけに置く
            errors.append(f"🚨 為替の値段の置き場（fx-bars/・*.bi5）が SYNC_FILES に混入: {f}（actions/cache だけに置く）")
        elif f.replace("\\", "/").startswith("jp-bars/") or base.endswith(".npz"):
            # 🆕 2026-10-06 夜: 研究ラボ共通の値段の置き場（jp_bars.py）。actions/cache と artifact だけに置く＝
            #   銘柄ごとの値段の大きなファイル。リポジトリに入れると Pages で配信されてしまう
            errors.append(f"🚨 値段の置き場（jp-bars/・*.npz）が SYNC_FILES に混入: {f}（actions/cache だけに置く）")
        elif f.replace("\\", "/").startswith("research/"):
            # 🆕 2026-07-31: 「research/ 配下は丸ごとローカル専用」をディレクトリ単位で強制。
            # 列挙式（SYNC_FORBIDDEN に1件ずつ足す）は足し忘れが穴になる＝実測で research/ の
            # 非アンダースコア .md 13件のうち登録済みは2件だけだった（非公開仮説の全文147KB＝
            # hypothesis_queue_archive.md すら未登録）。境界は実態と一致する＝SYNC_FILES 全件に
            # research/ 配下は1件も無い（誤検知率は `_test_sync_research_guard.py` が毎回実測）。
            errors.append(f"🚨 research/ 配下（非公開研究）が SYNC_FILES に混入: {f}（公開リポへの流出防止）")


def check_liquid_in_markdown(sync_files):
    """同期する .md に Liquid 構文（波括弧2連・波括弧＋％）が無いか検査する。

    🔴 2026-08-05 の実事故: GitHub Pages(Jekyll) は **.md を Liquid テンプレートとして解釈**する。
       SESSION_HANDOFF.md に「f-string の波括弧は二重」と説明するため波括弧を2つ並べて書いただけで
       閉じられない Liquid タグとみなされ、**Pages のビルドが12時間全失敗**した
       （duration=0 の即失敗・エラー本文は "Page build failed." だけで原因が出ない）。
       ライブは古いビルドを配信し続けるので**訪問者に破損は見えず**、health-check も
       「最終更新の日付が今日か」しか見ないため**緑のまま**＝人力では気づけない壊れ方をする。

    判定は「Jekyll が .md を読むか」で段階を変える:
       読む   → **実際にビルドが落ちる**ので error
       読まない（_config.yml の exclude に "*.md"。2026-10-12〜。旧＝.nojekyll）→ 潜在リスクとして warning
    """
    md = [f for f in sync_files if f.lower().endswith(".md")]
    md_skipped = _exists(".nojekyll") or (
        _exists(PAGES_CONFIG) and "*.md" in _pages_excludes(_read(PAGES_CONFIG)))
    for f in sorted(md):
        if not _exists(f):
            continue
        body = _read(f)
        hits = body.count("{" + "{") + body.count("{" + "%")
        if not hits:
            continue
        msg = (f"{f}: Liquid 構文（波括弧2連 等）が {hits}箇所。"
               f"Jekyll がテンプレートとして解釈しビルドが落ちる")
        if md_skipped:
            warnings.append(msg + "（Jekyll は .md を読まないので現状は無害）")
        else:
            errors.append("🚨 " + msg + f"（{PAGES_CONFIG} の exclude に \"*.md\" が無い＝ライブ更新が止まる）")


# 🛡️ 2026-10-12: サイト（GitHub Pages）に載せないもの。
#   .nojekyll で Jekyll を止めていた間（2026-08-05〜10-12）は、リポジトリの全ファイルが
#   marketwatch-jp.com でそのまま配信され、my-trades.json・memory/*.md・CLAUDE.md・全コードが誰でも開けた
#   （robots.txt は検索に載せないだけで、URL を知っていれば読める）。
#   Jekyll に戻して _config.yml の exclude で外す。exclude したものは Jekyll が読みもしない＝
#   .md の Liquid 事故（2026-08-05）も起きない。ここでは一覧の抜けを止める。
PAGES_CONFIG = "_config.yml"
PAGES_MUST_EXCLUDE = ("*.md", "*.py", "drafts/", "tests/", "my-trades.json", "my-trades.csv")
_PAGE_REF = re.compile(r"""(?:href|src)\s*=\s*["']([^"'#?]+)""", re.I)
_SITE_HOSTS = ("https://marketwatch-jp.com/", "http://marketwatch-jp.com/", "https://www.marketwatch-jp.com/")


def _pages_excludes(text):
    """_config.yml の `exclude:` の並びを取り出す（PyYAML に頼らない・この形だけ読む）。"""
    out, inside = [], False
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if not line[0].isspace() and not line.startswith("-"):
            inside = line.split("#", 1)[0].strip() == "exclude:"
            continue
        m = re.match(r"""\s*-\s*(?:"([^"]*)"|'([^']*)'|([^\s#]+))""", line)
        if inside and m:
            out.append(next(g for g in m.groups() if g is not None))
    return out


def _pages_excluded(path, patterns):
    """Jekyll と同じ決め方：パターンに合う（`*` は `/` もまたぐ）か、パターンで始まる。"""
    return any(fnmatch.fnmatchcase(path, p) or path.startswith(p) for p in patterns)


def _site_path(url):
    """ページ内のリンク先を、サイト直下からのパスにする（外のサイト・mailto などは None）。"""
    u = url.strip()
    for host in _SITE_HOSTS:
        if u.startswith(host):
            return u[len(host):]
    if u.startswith("//") or re.match(r"[A-Za-z][A-Za-z0-9+.\-]*:", u):
        return None
    u = u.lstrip("/")
    return u[2:] if u.startswith("./") else u


def check_pages_exclude():
    """サイトにリポジトリの中身を丸ごと載せていないか・載せないファイルへリンクしていないか。"""
    if _exists(".nojekyll"):
        errors.append("🚨 .nojekyll がある＝Jekyll が止まり _config.yml の exclude が効かない。"
                      "リポジトリの全ファイル（my-trades.json・memory/*.md・CLAUDE.md・全コード）が"
                      "marketwatch-jp.com で誰でも開ける→ .nojekyll を消す")
    if not _exists(PAGES_CONFIG):
        errors.append(f"🚨 {PAGES_CONFIG} が無い＝サイトに載せないファイルの一覧が無い"
                      "（個人の記録・手順書・コードがサイトで配信される）")
        return
    ex = _pages_excludes(_read(PAGES_CONFIG))
    missing = [p for p in PAGES_MUST_EXCLUDE if p not in ex]
    if missing:
        errors.append(f"🚨 {PAGES_CONFIG} の exclude に {missing} が無い＝サイトで誰でも開ける")
    bad = []
    for fp in sorted(glob.glob(os.path.join(SD, "*.html"))):
        name = os.path.basename(fp)
        if name.startswith("_"):
            continue
        with open(fp, encoding="utf-8", errors="replace") as fh:
            body = fh.read()
        for url in _PAGE_REF.findall(body):
            path = _site_path(url)
            if path and _pages_excluded(path, ex):
                bad.append(f"{name} → {path}")
    if bad:
        errors.append(f"🚨 公開ページが、サイトに載せないファイルを指している（リンク切れ）{len(bad)}件: "
                      + "、".join(bad[:8]))


# 🛡️ 2026-10-12: CDN から読むスクリプトには改ざん防止の印（integrity＝SRI）を付ける。
#   配信元が乗っ取られて中身が差し替わっても、印と合わなければブラウザは実行しない。
#   値は配信元の公表値（cdnjs は https://api.cdnjs.com/libraries/<名前>/<版>?fields=sri）と照合して入れる。
#   jsdelivr の「元に無い .min.js」（その場で縮めた版）は中身が変わりうる＝印が外れてグラフが消えるので使わない。
_CDN_SCRIPT = re.compile(r"""<script\b[^>]*\bsrc\s*=\s*["']https://(?:cdnjs\.cloudflare\.com|cdn\.jsdelivr\.net|unpkg\.com)/[^"']+["'][^>]*>""", re.I)


PREREG_HEAD_DATE = re.compile(r"(\d{4}-\d{2}-\d{2})[^）]{0,12}登録")
PREREG_AUDIT_FP = re.compile(r"点検の指紋 `([0-9a-f]{12})`")
PREREG_HEADING = re.compile(r"^(#{2,3}) [^\n]*", re.M)
PREREG_RESULT = re.compile(r"^[ \t]*(?:[-*][ \t]+)?\*\*結果（|^#{2,6}[ \t]*結果", re.M)


def _audit_passed(rec):
    """点検の記録が「通った」か＝error 無し・warning は全部理由つき（古い形の記録は中身から判断）"""
    if rec.get("passed") is not None:
        return bool(rec["passed"])
    w = rec.get("waivers") or {}
    return int(rec.get("errors", 0)) == 0 and all(
        str(w.get(f.get("check"), "")).strip() for f in rec.get("findings", []) if f.get("level") == "warning")


def check_prereg_audit(text=None, root=None, go_live=None):
    """🆕 2026-11-27 検算の関門：使い始めの日より後の登録で、結果を書いた所には点検の指紋が要る。
    結果の印＝行頭の「**結果（」（箇条書きの「- **結果（」も）・「### 結果」の見出し。その結果を決める登録の日付＝
    結果より前で一番近い「## 」か「### 」の見出しの日付（〜登録）。「## 」が変わると日付は引き継がない。
    日付が go_live 以降なら、結果から次の見出しまでに 点検の指紋 `12文字` が要る。記録（recheck/audits.json・前の記録も）に無い・
    その点検が通っていない（error がある・warning に理由が無い）→ error。日付の無い所・使い始めの日より前はさかのぼらない。
    ID の重複（B4・M6・ST）は関係ない＝指紋で引く（2026-11-27 全体の読み直しで、箇条書き・### の段・「・夜 登録」の抜け道を塞いだ）"""
    import recheck_status as RS
    root = root or SD
    gl = go_live or RS.GO_LIVE
    if text is None:
        p = os.path.join(root, "PILLAR_PREREG.md")
        if not os.path.exists(p):
            return
        with open(p, encoding="utf-8") as f:
            text = f.read()
    heads = [(m.start(), len(m.group(1)), m.group(0)) for m in PREREG_HEADING.finditer(text)]
    starts = [h[0] for h in heads]
    cur_date, cur_name, hi = None, "", 0
    for m in PREREG_RESULT.finditer(text):
        p = m.start()
        while hi < len(heads) and heads[hi][0] <= p:
            _, lvl, line = heads[hi]
            d = PREREG_HEAD_DATE.search(line)
            if lvl == 2:
                cur_date, cur_name = (d.group(1) if d else None), line
            elif d:
                cur_date, cur_name = d.group(1), line
            hi += 1
        if not cur_date or cur_date < gl:
            continue
        end = next((s for s in starts if s > p), len(text))
        name = cur_name.lstrip("#").strip()[:40]
        fps = PREREG_AUDIT_FP.findall(text[p:end])
        if not fps:
            errors.append(f"🚨 PILLAR_PREREG「{name}」: 結果があるのに点検の指紋が無い"
                          "（run は result_audit.gate を通してから結果を書き、結果の行に 点検の指紋 `12文字` を書く）")
            continue
        for fp in fps:
            rec = RS.audit_by_fingerprint(fp, root)
            if rec is None:
                errors.append(f"🚨 PILLAR_PREREG「{name}」: 点検の指紋 {fp} の記録が recheck/audits.json に見つからない")
            elif not _audit_passed(rec):
                errors.append(f"🚨 PILLAR_PREREG「{name}」: 点検の指紋 {fp} の点検が通っていない"
                              "（error がある・warning に理由が無い）＝結果を書いてはいけない")


def check_cdn_integrity():
    """生成スクリプト（.py）は error・ページ（.html）は warning（生成物は次の再生成で直る）。"""
    for fp in sorted(glob.glob(os.path.join(SD, "*.py")) + glob.glob(os.path.join(SD, "*.html"))):
        name = os.path.basename(fp)
        if name.startswith("_") or name == os.path.basename(__file__):
            continue
        with open(fp, encoding="utf-8", errors="replace") as fh:
            bare = [t for t in _CDN_SCRIPT.findall(fh.read()) if "integrity=" not in t]
        if not bare:
            continue
        msg = f"{name}: CDN のスクリプトに integrity（改ざん防止の印）が無い {len(bare)}件"
        if name.endswith(".py"):
            errors.append("🚨 " + msg)
        else:
            warnings.append(msg)


def check_series_numbering():
    """連番シリーズ（AIシグナル研究日誌）の回番号を検査する。

    🚨 2026-09-06 事故＝ `guide-signal-lab-089.html`（9/4公開・N=287）に 9/6 の実行が
       別記事を上書きし、公開済み本文が消えた。カードは9/4版のままで誰も気づかなかった。
       → 「番号の重複」と「ファイル名の番号 ≠ タイトルの #番号」を機械で見張る。
    """
    seen = {}
    for path in sorted(glob.glob(os.path.join(SD, "guide-signal-lab-*.html"))):
        name = os.path.basename(path)
        m = re.search(r"-(\d+)\.html$", name)
        if not m:
            continue
        file_no = int(m.group(1))
        text = _read(name)
        tm = re.search(r"<title>(.*?)</title>", text, re.S)
        title = re.sub(r"\s+", " ", tm.group(1)).strip() if tm else ""
        nm = re.search(r"#0*(\d+)", title)
        if not nm:
            warnings.append(f"{name}: タイトルに回番号(#NN)が無い＝番号の取り違えを検知できない")
        elif int(nm.group(1)) != file_no:
            errors.append(f"🚨 {name}: ファイル名の番号({file_no})とタイトルの #{nm.group(1)} が不一致"
                          f"（番号の取り違え/上書き公開の疑い）")
        seen.setdefault(file_no, []).append(name)
    for no, files in sorted(seen.items()):
        if len(files) > 1:
            errors.append(f"🚨 回番号 #{no} が重複: {', '.join(files)}")


def check_card_dates(guides_html, gen_py="generate_market_news.py"):
    """記事一覧のカードと記事本体の食い違いを検査する（2026-10-04 新設・#115 上書き公開事故の再発防止）。

    🚨 2026-10-02 事故＝研究日誌が publish_article を**下書きのパス**（drafts/draft-signal-lab-115.html）に
       通したため上書きゲートが下書き同士を比べて素通りし、10/1 公開の #115 が別の記事で上書きされた。
       一覧には「下書きを指すカード」と「中身と違う題名・日付のカード」が残った。
       → ①カード・更新履歴が drafts/ を指していないか ②カードの日付＝記事の datePublished か を見る。
       ②は導入時に全484枚で実測し、食い違いは #115 の1枚だけ（誤検知0）。
    """
    for href, body in re.findall(r'<a class="article-card" href="([^"]+)">(.*?)</a>', guides_html, re.S):
        h = href.replace("\\", "/")
        if h.startswith("drafts/"):
            errors.append(f"🚨 記事一覧のカードが下書きを指している: {href}"
                          f"（drafts/ は非公開の置き場＝読者に noindex の下書きが出る）")
            continue
        if "/" in h or h.startswith("#") or not h.endswith(".html") or not _exists(h):
            continue  # 外部リンク・欄内リンク・リンク切れ（別の検査）は対象外
        cm = re.search(r'<time datetime="(\d{4}-\d{2}-\d{2})"', body)
        am = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', _read(h))
        if cm and am and cm.group(1) != am.group(1):
            errors.append(f"🚨 {h}: 一覧のカードの日付({cm.group(1)})と記事の公開日({am.group(1)})が違う"
                          f"（公開済みの記事が別の記事で上書きされた疑い）")
    if _exists(gen_py):
        for m in re.finditer(r'href="(drafts/[^"]+)"', _read(gen_py)):
            errors.append(f"🚨 {gen_py} の更新履歴が下書きを指している: {m.group(1)}（トップに下書きへのリンクが出る）")


def check_us_monthly_indicators(today=None):
    """米CPI・米雇用統計が「今日以降の各月にちょうど1件」あるかを見る（2026-09-11 新設）。

    🚨 なぜ曜日で検査しないか＝**この事故は曜日の思い込みが原因だった**。
       2026-09-11(金) が正しい発表日なのに「CPI は火〜木」と決めつけて 9/10(木) と書いていた。
       曜日ルールを足すと、正しい金曜の日付を誤りとして弾き、誤った木曜を通してしまう。
       機械で見てよいのは「欠落・重複」と「対象月の翌月の中旬という粗い窓」だけ。
       **日付そのものは BLS の公式スケジュールで人/エージェントが確認する**（一覧の先頭に明記）。
    """
    import datetime as dt
    if not _exists("generate_market_news.py"):
        return
    tables = _economic_event_tables()
    if not tables:
        return                      # 解析不能は check_economic_events 側が既に警告する
    today = today or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    # 今年の表は今月から12月まで・翌年より先の表は1月から12月まで見る（米労働省は翌年の全部の月を秋に出す）
    for year in sorted(y for y in tables if y >= today.year):
        first_month = today.month if year == today.year else 1
        for label, pat in (("米CPI", r"^米CPI"), ("米雇用統計", r"^米雇用統計")):
            by_month = {}
            for mo, dy, _c, _i, name in tables[year]:
                if re.match(pat, name):
                    by_month.setdefault(int(mo), []).append((int(dy), name))
            for mo in range(first_month, 13):
                got = by_month.get(mo, [])
                if not got:
                    warnings.append(f"カレンダー: {year}/{mo}月に「{label}」が無い（毎月1回の指標＝抜け落ちの疑い）")
                elif len(got) > 1:
                    warnings.append(f"カレンダー: {year}/{mo}月の「{label}」が {len(got)} 件（{got}）＝重複の疑い")
            # CPI は「対象月の翌月の中旬」に出る。粗い窓から外れたら要確認（曜日は見ない）
            if label == "米CPI":
                for mo, got in by_month.items():
                    for dy, name in got:
                        if mo >= first_month and not (8 <= dy <= 16):
                            warnings.append(f"カレンダー: {year}/{mo}/{dy}「{name}」が中旬(8〜16日)から外れる＝BLS公式で要確認")


def check_tools_strip(guides_html, gen_py="generate_market_news.py"):
    """記事一覧の「🧮 計算ツール」欄のカードが、トップページの「🧮 計算ツール」の並びにもあるか（2026-09-27 新設）。
    🚨 トップの並びは generate_market_news.py の生成テンプレに直に書かれていて publish_article.py は触らない。
       投資のクセ診断を公開したとき、記事一覧にだけ入りトップの並びに無かった（オーナーがスマホで気づいた）。"""
    m = re.search(r'<div class="category-section" id="cat-tools"[^>]*>(.*?)(?=<div class="category-section"|\Z)', guides_html, re.S)
    if not m or not _exists(gen_py):
        return
    cards = re.findall(r'<a class="article-card" href="([^"]+)"', m.group(1))
    with open(gen_py, encoding="utf-8") as fh:
        gen = fh.read()
    strip = re.search(r'<div id="tools"[^>]*>(.*?)</div>', gen, re.S)
    have = set(re.findall(r'href="([^"]+)"', strip.group(1))) if strip else set()
    for href in cards:
        if href not in have:
            errors.append(f"🚨 計算ツール {href} が記事一覧にはあるが、トップページの「🧮 計算ツール」の並び"
                          f"（{gen_py} の <div id=\"tools\">）に無い → ボタンを1つ足す")


JQUANTS_KEY_OK_WORKFLOWS = {"security-watch.yml"}   # 鍵の値が紛れていないかを照合するだけ（J-Quants は呼ばない）
# 🆕 2026-11-20 J-Quants の数で数えた研究の結果（手元の research/jq-results/ だけに置く・相談メモ⑪ の C・D）
JQ_PRIVATE_RESULTS = {"f1-early-lab.json", "f1g-forward.json", "highs-fund-lab.json", "highs-value-lab.json",
                      "j52-timing-lab.json", "j52-history.json", "j9-yutai-lab.json", "nb1-forward.json"}
JQ_OWN_AGGREGATE_WORDS = ("自社集計", "当サイトが集計", "当サイトの集計", "当サイトが数え", "独自に集計", "独自集計")
# 🆕 2026-11-21 7月の記事が J-Quants の日足・財務で数えた件数（⑥・相談メモ⑪ の G）
JQ_OLD_AGGREGATE_MARKERS = ("506万行", "4,987銘柄", "4.5万件", "4.5万観測", "1,285回")


def check_jquants_public(sync_files):
    """🆕 2026-11-20 J-Quants から来た数字や判定をサイトに出さない（弁護士の相談メモ⑪・オーナー「A と B から直す」）。
    J-Quants の案内（https://jpx-jquants.com/ja/help/usage）では、データや分析結果をサイトで第三者に見せること・
    続けて配信することが ×。旧版は騰落レシオ（健康度ページ・出典 J-Quants）と赤字・黒字の印（値上がり率ランキング）を
    毎日出していた。手元の研究（_ 始まり・research/）で使うのは本人の分析なので見ない。"""
    # ① GitHub 側（Actions）で J-Quants の鍵を渡さない＝公開物を作る場所で J-Quants を呼ばない
    for p in sorted(glob.glob(os.path.join(SD, ".github", "workflows", "*.yml"))):
        name = os.path.basename(p)
        if name in JQUANTS_KEY_OK_WORKFLOWS:
            continue
        if "secrets.JQUANTS_API_KEY" in _read(os.path.join(".github", "workflows", name)):
            errors.append(f"🚨 .github/workflows/{name} が J-Quants の鍵（JQUANTS_API_KEY）を渡している"
                          "（GitHub 側で J-Quants を呼ぶとサイトに出る＝J-Quants の案内で ×。手元の研究だけで使う）")
    # ② GitHub に送る .py が J-Quants の API を呼ばない（_ 始まりと research/ は手元専用＝送られない）
    if sync_files is None:
        sync_files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(SD, "*.py")))
    for f in sync_files:
        base = os.path.basename(f)
        if (f.endswith(".py") and not base.startswith("_") and not f.startswith(("tests/", "research/"))
                and base != "check_site_consistency.py" and _exists(f) and "api.jquants.com" in _read(f)):
            errors.append(f"🚨 {f} が J-Quants の API を呼んでいる（GitHub に送るコードは公開物を作る＝J-Quants の案内で ×）")
    # ③ 公開の jp-stock-info.json に赤字・黒字の印（J-Quants の財務から決めた印）を戻さない
    if _exists("jp-stock-info.json") and '"akaji"' in _read("jp-stock-info.json"):
        errors.append("🚨 jp-stock-info.json に赤字・黒字の印（akaji）がある（J-Quants 由来＝公開しない。"
                      "手元専用の research/jp-akaji.json に置く＝make_jp_stock_info.py）")
    # ④ 🆕 2026-11-20（オーナー「C と D も外す」）J-Quants の数で数えた研究の結果を、リポジトリ直下に置かない・送らない・
    #    検証済みリスト／研究の地図／組み立て直しのワークフローから読まない（置き場は手元の research/jq-results/）
    for name in sorted(JQ_PRIVATE_RESULTS):
        if _exists(name):
            errors.append(f"🚨 {name} がリポジトリ直下にある（J-Quants の数で数えた研究の結果＝公開しない。research/jq-results/ へ）")
        if sync_files and name in sync_files:
            errors.append(f"🚨 {name} が SYNC_FILES にある（J-Quants の数で数えた研究の結果は GitHub に送らない）")
        for reader in ("verified_list.py", "research_map.py", "promotion_list.py", "disclosure_timing_forward.py",
                       os.path.join(".github", "workflows", "research-lists.yml")):
            if _exists(reader) and (f'"{name}"' in _read(reader) or f"'{name}'" in _read(reader)):
                errors.append(f"🚨 {reader} が {name} を読む（J-Quants の数で数えた研究の結果をサイトに出さない）")
    # ⑤ 🆕 2026-11-21（オーナー「E も直す」）記事に「J-Quants のデータで当サイトが数えた」結果を載せない。
    #    旧版の guide-jp-value-vs-zombie.html は末尾に「JPX／J-Quants にもとづく自社集計」と書いていた（論文の話に書き直した）。
    #    J-Quants という名前を出すだけの記事（データの入手先の説明など）は止めない＝自社の集計の言葉と一緒のときだけ
    for p in sorted(glob.glob(os.path.join(SD, "guide-*.html"))):
        name = os.path.basename(p)
        html = _read(name)
        if "J-Quants" in html and any(w in html for w in JQ_OWN_AGGREGATE_WORDS):
            errors.append(f"🚨 {name} に J-Quants と自社の集計の言葉が一緒にある（J-Quants のデータで数えた結果を"
                          "記事に載せない＝J-Quants の案内で ×。公開の論文や公的な資料の話にする）")
    # ⑥ 🆕 2026-11-21（オーナー「E と同じく書き直す」＝相談メモ⑪ の G）7月の記事（巨匠シリーズ #1〜#5・セリングクライマックス）は
    #    J-Quants の日足・財務で数えた件数を題名・本文・一覧のカードに書いていた（「J-Quants」と書いていない＝⑤では見つからない）。
    #    論文の話に書き直したので、その件数の言葉が記事・一覧・更新履歴（generate_market_news.py）に戻らないようにする
    for name in sorted(os.path.basename(p) for p in glob.glob(os.path.join(SD, "guide-*.html"))) + ["guides.html", "generate_market_news.py"]:
        if not _exists(name):
            continue
        hits = [w for w in JQ_OLD_AGGREGATE_MARKERS if w in _read(name)]
        if hits:
            errors.append(f"🚨 {name} に J-Quants で数えた件数の言葉がある（{'・'.join(hits)}）＝7月の記事の自社集計"
                          "（J-Quants の案内で ×。論文の結果の話にする・見本＝guide-graham-001.html）")


LISTS_WORKFLOW = os.path.join(".github", "workflows", "research-lists.yml")


def _push_paths(text):
    """ワークフローの on.push.paths に並んだ名前（コメントの行は数えない・並びが終わったらそこまで）"""
    out, inside = [], False
    for line in text.splitlines():
        body = line.strip()
        if not inside:
            inside = bool(re.match(r"paths:\s*(#.*)?$", body))
            continue
        if not body or body.startswith("#"):
            continue
        m = re.match(r"""-\s+(?:'([^']*)'|"([^"]*)"|([^\s#]+))""", body)
        if not m:
            break
        out.append(m.group(1) or m.group(2) or m.group(3))
    return out


def check_lists_trigger(sync_files):
    """🆕 2026-11-25 手元で数えて送る研究の記録が、検証済みリストを作り直すワークフローのきっかけに入っているか（オーナー「知らせる」）。
    記録10本（SB・KT1・KT2・OJ〜OJ3 など）が on.push.paths に無く、mw sync で送ってもリストが作り直されていなかった。
    見るのは「verified_list.py が読み、かつ手元から送る」記録だけ＝GitHub 側で作る記録は、それぞれのワークフローが作り直す。
    warning は件数が多くて埋もれるので error（クラウドは送る一覧が分からないので main が呼ばない＝自動公開は止めない）。"""
    paths = _push_paths(_read(LISTS_WORKFLOW)) if _exists(LISTS_WORKFLOW) else []
    if not paths:
        errors.append("🚨 .github/workflows/research-lists.yml の on.push.paths が読めない"
                      "＝記録を送っても検証済みリストが作り直されない")
        return
    records = set(re.findall(r'"([\w.\-]+\.json)"', _read("verified_list.py"))) & set(sync_files)
    for name in sorted(records):
        if not any(fnmatch.fnmatchcase(name, p) for p in paths):
            errors.append(f"🚨 {name} は手元から送る研究の記録なのに .github/workflows/research-lists.yml の on.push.paths に無い"
                          f"（送っても検証済みリストが作り直されない）→ paths に `- '{name}'` を1行足す")


def check_site_name(sync_files):
    """サイト名の変更の取りこぼし（2026-11-05）。記事と静的ページは apply_site_frame が毎回直すが、
    生成スクリプトに旧名が残るとコアページが旧名で作られ続ける＝スクリプト側だけ error にする。"""
    from apply_site_frame import OLD_SITE_NAME, SITE_NAME, STATIC_PAGES, rename_site
    keep = {"apply_site_frame.py", "apply_logo.py", "check_plain_japanese.py", "check_site_consistency.py"}
    if sync_files is None:  # クラウド（sync_to_github.py が読めない）＝リポジトリ直下の .py を全部見る（2026-11-05 クラウドで止まった）
        sync_files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(SD, "*.py")))
    for f in sync_files:
        if f.endswith(".py") and f not in keep and not f.startswith("tests/") and _exists(f):
            text = _read(f)
            if rename_site(text) != text:
                errors.append(f"🚨 {f} に旧サイト名「{OLD_SITE_NAME}」が残っている（「{SITE_NAME}」へ。"
                              "案内で旧名を書くときは「旧名 …」の形に）")
    guides = [os.path.basename(p) for p in glob.glob(os.path.join(SD, "guide-*.html"))]
    left = [p for p in guides + STATIC_PAGES if _exists(p) and rename_site(_read(p)) != _read(p)]
    if left:
        warnings.append(f"旧サイト名が残る記事・静的ページ {len(left)} 本"
                        "（次の update-market-news の apply_site_frame.py --all で直る）")


def check_ga4_tag():
    """公開ページに GA4 のタグがあるか（2026-12-08 新設）。検証中リストと YouTube 要約にタグが無く、
    アクセスを数えていなかった＝アクセスの増減を正しく読めない。タグの単一の真実は apply_site_frame.GA4_TAG。
    生成ページは次の生成で直るので warning にとどめる（Google の所有確認のファイル google*.html は除く）。"""
    from apply_site_frame import GA4_MEASUREMENT_ID
    miss = [os.path.basename(p) for p in sorted(glob.glob(os.path.join(SD, "*.html")))
            if not re.match(r"google[0-9a-f]+\.html$", os.path.basename(p))
            and GA4_MEASUREMENT_ID not in _read(os.path.basename(p))]
    if miss:
        warnings.append(f"GA4 のタグが無いページ {len(miss)} 本（アクセスが数えられていない）: {', '.join(miss[:10])}"
                        "＝生成ページなら生成スクリプトの <head> に apply_site_frame.GA4_TAG を入れる")


# 2026-12-24 オーナー「曜日の誤りを直す」: 記事の「9月18日（木）」が暦と合っているか
_WEEKDAY_RE = re.compile(
    r"(?:(20\d\d)\s?[年/-]\s?)?(?<!\d)(\d{1,2})\s?(?:月|/|-)\s?(\d{1,2})\s?日?(?:</[a-z]+>)?\s?[（(]([月火水木金土日])(?=[）)・、曜祝])")


def weekday_errors(html):
    """曜日が暦と合わない日付。年の無い日付は、公開日にいちばん近い年と公開した年のどちらかに合えば良しとする。"""
    pub = re.search(r'"datePublished":\s*"(\d{4})-(\d\d)-(\d\d)', html)
    if not pub:
        return []
    base, out = datetime.date(*map(int, pub.groups())), []
    for m in _WEEKDAY_RE.finditer(html):
        years = [int(m[1])] if m[1] else [base.year - 1, base.year, base.year + 1]
        days = []
        for y in years:
            try:
                days.append(datetime.date(y, int(m[2]), int(m[3])))
            except ValueError:
                pass
        if not days:
            continue
        near = min(days, key=lambda d: abs(d - base))
        ok = {"月火水木金土日"[d.weekday()] for d in days if d == near or d.year == base.year}
        if m[4] not in ok:
            out.append(re.sub(r"<[^>]+>", "", m[0]) + f"）→ 暦では{'月火水木金土日'[near.weekday()]}")
    return out


def check_weekdays():
    for p in sorted(glob.glob(os.path.join(SD, "guide-news-*.html")) + glob.glob(os.path.join(SD, "guide-weekly-*.html"))
                    + glob.glob(os.path.join(SD, "guide-preview-*.html"))):
        name = os.path.basename(p)
        bad = weekday_errors(_read(name))
        if bad:
            warnings.append(f"{name}: 日付と曜日が合わない {len(bad)}件（{bad[0]}）→ 日付と曜日のどちらが誤りか確かめて直す")


# 2026-12-24 オーナー「自動の記事から直す」: 値段のページ（Yahoo など）を出典にした数字を、これからの記事に載せない
PRICE_SOURCE_SINCE = "2026-12-25"
_PRICE_SOURCE_RE = re.compile(
    r"weekly-levels\.json|yfinance|出典[^<。]{0,60}(?:Yahoo!?\s*Finance|Yahoo!?ファイナンス|Investing\.com|TradingView)")


def price_source_hits(html):
    """記事が 2026-12-25 以降の公開なら、値段のページを出典にした箇所を返す（それより前の記事は空）。"""
    m = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', html)
    if not m or m.group(1) < PRICE_SOURCE_SINCE:
        return []
    return _PRICE_SOURCE_RE.findall(re.sub(r"</?(?:b|strong|a|span)\b[^>]*>", "", html))


def check_price_sources():
    for p in sorted(glob.glob(os.path.join(SD, "guide-*.html"))):
        name = os.path.basename(p)
        hits = price_source_hits(_read(name))
        if hits:
            errors.append(f"{name}: 値段のページを出典にした数字がある（{hits[0][:40]}）→ 数字を外すか、報道・公式の出典に替える"
                          "（drafts/NEWS_DAILY_GUIDE.md・COMPANY_GUIDE.md §0）")


def check_guides_sections(guides_html):
    """guides.html: data-category を宣言した欄と、カードのバッジが一致するか（2026-09-26 新設）。
    🚨 旧 publish_article は入れる欄が無いと記事一覧の先頭（🧮 計算ツール欄）へ黙って入れており、
       東証・詐欺・企業・エントリーの47枚が1か月溜まった。公開側はカテゴリゲートで止めるようにしたが、
       手作業の編集など publish_article を通らない紛れ込みもここで捕まえる。
       「解説」のように複数の欄で使うバッジがあるので、宣言した欄だけを見る（宣言の無い欄は混在を許す）。"""
    tags = list(re.finditer(r'<div class="category-section"[^>]*>', guides_html))
    bounds = [m.start() for m in tags] + [len(guides_html)]
    secs, home = [], {}
    for i, m in enumerate(tags):
        sid = re.search(r'\bid="([^"]+)"', m.group(0))
        sid = sid.group(1) if sid else f"欄{i + 1}"
        dc = re.search(r'\sdata-category="([^"]+)"', m.group(0))
        dc = dc.group(1) if dc else None
        cards = re.findall(r'<a class="article-card" href="([^"]+)">\s*<span class="article-badge [^"]*">([^<]*)</span>',
                           guides_html[m.start():bounds[i + 1]])
        secs.append((sid, dc, cards))
        if dc:
            if dc in home:
                errors.append(f"🚨 guides.html: data-category「{dc}」が #{home[dc]} と #{sid} の2か所で宣言されている")
            home.setdefault(dc, sid)
    for sid, dc, cards in secs:
        for href, badge in cards:
            if badge == dc:
                continue
            if dc is not None or badge in home:
                where = f"欄 #{sid}" + (f"（{dc}）" if dc else "")
                to = f"#{home[badge]} へ移す" if badge in home else "正しい欄へ移す（無ければ欄を作る）"
                errors.append(f"🚨 guides.html: 「{badge}」のカード {href} が {where} に紛れ込んでいる → {to}")


# 🆕 2026-11-17 図（SVG）の文字の重なり・研究日誌の表の枠（オーナー「図解の文字が重なってて見づらい」
#   「このリストの文字がごちゃごちゃしていて見づらい…確認する担当者がいたのにどうして」）。
#   #152 の図の文字がローソク足と RSI の線に重なったまま、固定の検査（文字どうしの重なりしか見ない）と
#   Opus のコンプラ・品質レーン（図の見た目は見ない）を全部通って公開された。判定は svg_layout_check.py。
#   この日より後に公開した記事は error（公開の経路＝finalize_signal_lab・publish_article も同じ検査で止める）。
#   前の記事は直すのは任意＝件数を1行の warning にまとめる（鳴りっぱなしで他の警告を見なくなるのを防ぐ）。
SVG_LAYOUT_SINCE = "2026-11-18"


def check_svg_layout(guide_files):
    try:
        import svg_layout_check as slc
    except Exception as e:
        warnings.append(f"図の重なり検査を実行できない（{type(e).__name__}: {str(e)[:60]}）")
        return
    old_files = old_warns = 0
    for gf in guide_files:
        html = _read(gf)
        if "<svg" in html:
            ws = slc.layout_check(html)
            if ws:
                m = re.search(r'"datePublished"\s*:\s*"(\d{4}-\d{2}-\d{2})', html)
                if m and m.group(1) >= SVG_LAYOUT_SINCE:
                    errors.append(f"{gf}: 図の文字が線・図形に重なっている {len(ws)}件（{ws[0][:70]}…）"
                                  f" → `python svg_layout_check.py {gf}` で一覧・文字を空いている場所へ動かす")
                else:
                    old_files += 1
                    old_warns += len(ws)
        # 研究日誌の前向きトラッカー表は枠つき（signal_lab_tracker.wrap_table）で出す＝素の表に戻っていないか
        if gf.startswith("guide-signal-lab-") and re.search(
                r"<table>(?:(?!</table>).)*?前向き現在値\(平均R\)", html, re.S) and 'class="mw-tracker"' not in html:
            warnings.append(f"{gf}: 前向きトラッカー表に枠（mw-tracker）が無い＝余白・区切り線の無い素の表"
                            f" → `python apply_tracker_table_style.py --apply`")
    if old_files:
        warnings.append(f"図の文字の重なり（{SVG_LAYOUT_SINCE} より前の記事）: {old_files}本・{old_warns}件"
                        f"＝直すのは任意。一覧＝`python svg_layout_check.py --all`")


# 🆕 2026-12-11 送るテストが import するコードも送る一覧にあるか（check_test_imports）。
# わざと送らない（手元でも GitHub でも同じで、手元では直さない）ものは、ここに「ファイル名: 理由」で書く
TEST_IMPORT_NOT_SENT_OK = {
    "sync_to_github.py": "手元の本物は送らない（GitHub 側はスタブ・auto_pull も触らない）",
}
_LOADERS = {"spec_from_file_location", "run_path", "run", "call", "check_call", "check_output", "Popen"}


def _imported_files(rel):
    """rel（リポジトリからの相対パス）が読み込むリポジトリ内の .py（相対パスの集合）。ast で読むだけ＝実行しない。
    数えるもの＝import／from … import／importlib.import_module("x")・__import__("x")／
    spec_from_file_location・run_path・subprocess の引数に書かれた "x.py"。
    名前は「同じフォルダの x.py」と「リポジトリ直下の x.py」の両方で探す（テストは直下を sys.path に入れて読む）。"""
    import warnings as _pywarnings   # 名前 warnings はこのファイルでは警告の並び（リスト）
    try:
        with _pywarnings.catch_warnings():
            _pywarnings.simplefilter("ignore")   # 読む相手の文字列の書き方の警告（SyntaxWarning）を mw check に出さない
            tree = ast.parse(_read(rel))
    except (OSError, SyntaxError, ValueError, UnicodeDecodeError):
        return set()
    names, files = set(), set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            names.add(n.module.split(".")[0])
        elif isinstance(n, ast.Call):
            fn = n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")
            if fn in ("import_module", "__import__") and n.args and isinstance(n.args[0], ast.Constant) \
                    and isinstance(n.args[0].value, str):
                names.add(n.args[0].value.split(".")[0])
            elif fn in _LOADERS:
                for c in ast.walk(n):
                    if isinstance(c, ast.Constant) and isinstance(c.value, str) \
                            and re.fullmatch(r"[A-Za-z0-9_\-]+\.py", c.value):
                        files.add(c.value)
    here = os.path.dirname(rel)
    out = set()
    for f in files | {nm + ".py" for nm in names}:
        for cand in ({os.path.join(here, f), f} if here else {f}):
            cand = cand.replace(os.sep, "/")
            if cand != rel and os.path.isfile(os.path.join(SD, cand)):
                out.add(cand)
    return out


def check_test_imports(sync_files):
    """🆕 2026-12-11 手元から送るテストが読み込む手元のコードも、送る一覧（SYNC_FILES）にあるか（手元からの報告）。
    11/27 の送り（866952b）にテスト2本だけが入り、対の promotion_list.py・screen_judge.py が入らず、main で約2週間
    落ちたままだった（#539）。12/11 の手元の点検で同じ形（テストは登録・テストが import するコードは未登録）が
    12本（コード13本）見つかった。いまは中身が main と同じで害は無いが、手元でコードを直すとテストだけが届く。
    テストから読み込みをたどり（たどった先のコードが読み込むものもたどる）、手元にある .py で一覧に無いものを error にする。
    _ 始まり（手元専用）・research/ は見ない。warning は件数が多くて埋もれるので error（クラウドは一覧が分からないので
    main が呼ばない＝自動公開は止めない）。"""
    sync = {f.replace("\\", "/") for f in sync_files}
    start = sorted(f for f in sync if f.startswith("tests/") and f.endswith(".py") and _exists(f))
    came_from, todo = {}, [(t, t) for t in start]
    seen = set(start)
    while todo:
        rel, test = todo.pop()
        for dep in sorted(_imported_files(rel)):
            base = dep.rsplit("/", 1)[-1]
            if dep in seen or base.startswith("_") or dep.startswith("research/"):
                continue
            seen.add(dep)
            came_from[dep] = (test, rel)
            todo.append((dep, test))
    for dep in sorted(came_from):
        if dep in sync or dep in TEST_IMPORT_NOT_SENT_OK:
            continue
        test, via = came_from[dep]
        path = test if via == test else f"{test} → {via}"
        errors.append(f"🚨 {dep} が SYNC_FILES に無い（送るテスト {path} が読み込む）＝手元でこのコードを直すとテストだけが"
                      f"届き、GitHub の Tests が落ちる（11/27 #539 と同じ形）→ sync_to_github.py の SYNC_FILES に \"{dep}\" を足す"
                      f"（足したら auto_pull.py → mw sync --dry-run を1回。わざと送らないなら check_site_consistency.py の"
                      f" TEST_IMPORT_NOT_SENT_OK に理由と一緒に書く）")


def check_forward_has_stop():
    """🆕 2026-12-19 オーナー「すべてのことに言えますが、損切りは必ず入れてください」＝この日から登録する前向きの道具には損切りを必ず入れる。
    *_forward.py のうち REGISTERED が 2026-12-19 以後のものに STOP＝正の数が無ければ error。売り買いをしない目印は NO_TRADE = True と書く"""
    for p in sorted(os.path.basename(x) for x in glob.glob(os.path.join(SD, "*_forward.py"))):
        s = _read(p)
        m = re.search(r'^REGISTERED\b[^=\n]*= *"(\d{4}-\d\d-\d\d)"', s, re.M)
        if not m or m.group(1) < "2026-12-19" or re.search(r"^NO_TRADE = True", s, re.M):
            continue
        k = re.search(r"^STOP\b[^=\n]*= *(\d+(?:\.\d+)?)", s, re.M)
        if not k or float(k.group(1)) <= 0:
            errors.append(f"🚨 {p} に損切り（STOP = 正の数）が無い＝どの手法にも損切りを入れる決まり（PILLAR_PREREG.md「損切りは必ず入れる」・2026-12-19 オーナー）")


def check_verified_list():
    """🆕 2026-12-24 オーナー「検証したものはすべて検証済みリストに登録」＝数え終わったのに verified_list.py に名前が無い検証は error"""
    import verified_list as V
    for x in V.unlisted_studies(_read("RESEARCH_LABS.md")):
        errors.append(f"🚨 数え終わった {x} が検証済みリストに無い＝verified_list.py の OLD_RESULTS（日本株の有料データなら PRIVATE_DONE に名前だけ）に1行足す")


def check_forward_limit():
    """🆕 2026-12-19 オーナー「上限を30種類までに決めましょう」＝動いている前向きが上限を超えたら error（成績の悪い順に終える）"""
    try:
        import growth_yardstick as G
        n, top = G.kinds(G.pool(SD)), G.LIMIT
    except Exception as e:  # noqa: BLE001
        warnings.append(f"前向きの種類の数を数えられない（{type(e).__name__}: {e}）")
        return
    if n > top:
        errors.append(f"🚨 動いている前向きが {n}種類＝上限 {top}種類を超えた。`python growth_yardstick.py` の「今日終えるもの」を終える（PILLAR_PREREG.md「前向きの上限は30種類」）")


def main():
    quiet = "--quiet" in sys.argv
    sync_files = get_sync_files()
    sync_known = sync_files is not None  # sync_to_github.py を読めた = ローカル実行

    # 1. 🚨 SYNC禁忌チェック（最重要：巻き戻し事故防止。push直前のローカル実行でのみ意味がある）
    if sync_known:
        check_sync_forbidden(sync_files)
        check_liquid_in_markdown(sync_files)
        check_lists_trigger(sync_files)   # 🆕 2026-11-25 送る記録がリストのきっかけに入っているか
        check_test_imports(sync_files)    # 🆕 2026-12-11 送るテストが読み込むコードも送る一覧にあるか
    # 1b. 🛡️ サイトに載せないファイル（手元でもクラウドでも同じ＝_config.yml と .nojekyll はリポジトリにある）
    check_pages_exclude()
    check_cdn_integrity()
    check_forward_has_stop()   # 🆕 2026-12-19 前向きには損切りを必ず入れる
    check_verified_list()   # 🆕 2026-12-24 数え終わった検証は全部リストに載せる
    check_forward_limit()   # 🆕 2026-12-19 前向きは30種類まで
    check_prereg_audit()   # 🆕 2026-11-27 検算の関門：新しい登録の結果には点検の指紋

    # 2. 各 guide-*.html（週次/自動生成を除く）の整合性
    guides_html = _read("guides.html") if _exists("guides.html") else ""
    guide_files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(SD, "guide-*.html")))
    # 自動生成記事（テンプレは generate_*.py 側で管理。個別の登録チェック対象外）
    AUTO_PREFIXES = ("guide-weekly-", "guide-auto-", "guide-monthly-report-")
    # クラウド routine が GitHub 側で公開・管理する記事シリーズ。ローカルに無い／SYNC_FILES 非登録が
    # 正常なので、ローカル publish 向けの検査（SYNC_FILES登録・リンク切れ・ナビ）は誤検知になる→除外。
    # カードの巻き戻し検知は check_automation_health.py §③（毎朝の番人）が別途担保する。
    # 🆕 2026-09-23: tse/scam/company の3レーンを追加（いずれも routine が GitHub 側で公開。
    #    ミラー取り込み後に「SYNC_FILES 未登録」53件の誤検知が出て発覚）。
    CLOUD_PREFIXES = ("guide-news-", "guide-signal-lab-", "guide-proverb-",
                      "guide-tse-", "guide-scam-", "guide-company-")
    # 接頭辞を持たないクラウド公開記事（autodraft の投資心理＝guide-survivorship-bias 等・総目次）は
    # 名前で判別できない→**台帳で判別**する。台帳＝リモートのクラウドスタブ sync_to_github.py の
    # SYNC_FILES（publish_article.py が公開のたびに追記）を `_pull_mirror.py` が取り込み時に
    # `_cloud_ledger.txt` へ書き出したもの。ミラーと同時に更新されるので、ミラーで入ってきた記事は
    # 必ず台帳にも載る（名前の手書き列挙は足し忘れが穴になるのでしない）。
    cloud_ledger = set()
    if _exists("_cloud_ledger.txt"):
        cloud_ledger = {l.strip() for l in _read("_cloud_ledger.txt").splitlines()
                        if l.strip() and not l.startswith("#")}
    checked = 0
    for gf in guide_files:
        html = _read(gf)
        # 🆕 2026-08-01: 免責検査だけは**除外の前**に置く。
        # AUTO_PREFIXES の continue が SYNC登録/リンク切れ/ナビの誤検知を避けるために置かれていたが、
        # その巻き添えで免責検査まで飛んでおり、`guide-weekly-2026-05-25` と
        # `guide-auto-us_cpi-2026-05-14` の**免責ゼロを1本も検知できていなかった**（法務棚卸しで発覚）。
        # 免責は生成レーンを問わない全記事共通の不変条件＝除外の対象ではない。
        # 誤検知率は実測ゼロ（278本中、未設置は上記2本のみ＝いずれも真の欠落）。
        if 'data-disclaimer="kinsho-v1"' not in html:
            errors.append(f"{gf}: kinsho-v1 免責が無い")
        if gf.startswith(AUTO_PREFIXES):
            continue
        checked += 1
        if 'id="mw-mobile-fit"' not in html:
            warnings.append(f"{gf}: スマホ横はみ出し防止CSS(mw-mobile-fit)が無い → `python fix_mobile_overflow.py`")
        # ↑上に戻るボタン（2026-07-21）: 静的記事は apply_back_to_top.py で注入。
        # クラウド生成記事はテンプレが GitHub 側管理＝ローカル検査すると誤検知になるため対象外。
        if not gf.startswith(CLOUD_PREFIXES) and 'id="mw-back-to-top"' not in html:
            warnings.append(f"{gf}: 「↑上に戻る」ボタン(mw-back-to-top)が無い → `python apply_back_to_top.py`")
        # 免責の三層（2026-09-22 追加）: 上部バナー／本文末／フッターの3箇所に kinsho-v1 が要る。
        # 🚨 これが無いと気づけなかった実害: 2026-09-22 に雛形流用で作った記事4本が2層のまま
        #    check_guide_draft.py を GREEN で通過した（あちらは層数を数えていない）。
        #    さらに棚卸ししたところ、既存 247本が3層未満だった。
        # 🔑 判定はクラス名ではなく**位置**で行う（時期とレーンでマークアップが違い、
        #    クラス名で見ると「あるのに無い」と誤判定する）。修正は `python apply_disclaimer.py --apply`。
        # 🆕 2026-09-23: CLOUD_PREFIXES の除外を外した。免責は生成レーンを問わない不変条件
        #    （上の kinsho-v1 有無と同じ理屈）で、apply_disclaimer.py はクラウド記事も対象にしている。
        #    クラウド記事で欠けていたら直す先は GitHub 側のテンプレ＝ここで気づけないと直せない。
        _k = 'data-disclaimer="kinsho-v1"'
        _a = html.find("<article")
        _ae = html.find("</article>")
        if _a < 0 or _ae < 0:
            _a, _ae = html.find("<main"), html.find("</main>")
        _h1 = html.find("<h1", _a) if _a >= 0 else -1
        _f, _fe = html.find("<footer"), html.find("</footer>")
        _got = {"上部バナー": False, "本文末": False, "フッター": False}
        _i = html.find(_k)
        while _i >= 0:
            if _a >= 0 and _h1 > _a and _a < _i < _h1:
                _got["上部バナー"] = True
            elif _a >= 0 and _ae > _a and _a < _i < _ae:
                _got["本文末"] = True
            elif _f >= 0 and _fe > _f and _f < _i < _fe:
                _got["フッター"] = True
            _i = html.find(_k, _i + 1)
        _lack = [k for k, v in _got.items() if not v]
        if _lack:
            warnings.append(f"{gf}: 免責が三層でない（欠け: {'・'.join(_lack)}）"
                            f" → `python apply_disclaimer.py --apply`")
        # SYNC_FORBIDDEN（guide-new-books.html 等）は登録してはいけない側＝未登録が正しい
        if (sync_known and gf not in sync_files and not gf.startswith(CLOUD_PREFIXES)
                and gf not in cloud_ledger and gf not in SYNC_FORBIDDEN):
            errors.append(f"{gf}: SYNC_FILES に未登録（sync されずライブに出ない）")
        # sitemap.xml は generate_market_news.py が全guideを自動収集して再生成するため、
        # 個別チェック不要（漏れない設計）。ここでは検査しない。
        if f'href="{gf}"' not in guides_html:
            # noindex ページ（重複統合で一覧から外した旧版・ゲート保留中の記事）はカード不要
            if '<meta name="robots" content="noindex' not in html:
                # 🚨 2026-09-17 格上げ: これは「一覧から辿れない」だけの話ではない。
                #    ルートに置かれた記事は**その時点で公開されている**（URLで読め、
                #    build_sitemap_xml が sitemap に載せ、apply_series_nav が前後ナビで繋ぐ）。
                #    カードが無く noindex も無い＝**公開するつもりが無いのに公開状態**。
                #    実例: #097 はコンプラゲートで🚩エスカレ中だったのに finalize 済みの版が
                #    ルートに残り、sitemap に載り、#096/#099 の前後ナビから到達できた。
                #    44件ある warning に埋もれて12日気づかなかったので error にする。
                #    直し方＝公開するなら publish_article.py でカードを作る／
                #    保留するなら noindex を付ける（どちらかに倒す）。
                msg = (f"{gf}: guides.html にカードが無いのに noindex も無い"
                       f"＝**公開するつもりが無いのに公開状態**（sitemap・前後ナビからも辿れる）。"
                       f"公開するなら publish_article.py、保留なら noindex を付ける")
                (errors if _in_git_worktree() else warnings).append(msg)

    # 3. guides.html のリンク切れ（指している guide が実在するか）
    #    ※ guide-weekly-* / guide-auto-* は GitHub 側で自動生成されローカルに無いのが正常 → 除外
    for ref in sorted(set(re.findall(r'href="(guide-[^"]+\.html)"', guides_html))):
        if ref.startswith(("guide-weekly-", "guide-auto-") + CLOUD_PREFIXES):
            continue
        if ref in SYNC_FORBIDDEN:
            continue  # routine管理ページ（guide-new-books.html 等）＝ローカルに無いのが正常
        if not _exists(ref):
            errors.append(f"guides.html のリンク切れ: {ref} が存在しない（autopublish公開記事ならリモートから取り込み＝reconcile）")

    # 4. ナビ10ボタン整合性：nav を持つ生成スクリプト(.py)・静的/手動HTMLが10リンク全部を含むか。
    #    自動生成済みの過去記事(guide-weekly-*/guide-monthly-report-*/guide-auto-*)は出力なので除外。
    #    ナビの正は生成スクリプト側で担保する＝ソースを検査してドリフトを根元で捕まえる。
    # 🆕 2026-08-10: holdings.html（大量保有報告書）を追加＝11ボタン標準
    NAV_LINKS = ["index.html", "political-feed.html", "track-record.html", "calendar.html",
                 "guides.html", "guide-investment-books.html", "holdings.html",
                 "market-health.html", "hot-assets.html", "charts.html", "youtube-summary.html"]
    for src in sorted(glob.glob(os.path.join(SD, "*.py")) + glob.glob(os.path.join(SD, "*.html"))):
        name = os.path.basename(src)
        if name.startswith(("guide-weekly-", "guide-monthly-report-", "guide-auto-") + CLOUD_PREFIXES):
            continue
        # 機械生成HTML出力（index等＝SYNC禁忌・preview）はローカルが陳腐化するので除外。
        # ナビの正は生成スクリプト(.py)側で担保→そちらを検査することで根元のドリフトを捕まえる。
        if name in SYNC_FORBIDDEN or name == "preview.html":
            continue
        # 公開ページでないものを除外（2026-07-26）＝warningが恒久的に消えず、鳴りっぱなしで
        # 他の警告まで見なくなるのを防ぐ。①`_`プレフィックス＝ローカル専用（SYNC禁止と同じ境界）
        # ②`apply_*.py`＝ナビ「断片」を注入する冪等ツールで、自分が10ボタンを持つ理由が無い。
        # 実測(13件中の内訳)＝除外対象は _draft004/_draft005/_preview_health/_pub003/_pub006/
        # apply_books_nav_scripts.py の6件。除外で失う検査は `_gmn_remote.py`/`_guides_remote.html`
        # （リモートのローカル写し＝検査対象として意図されたものではない）だけ。
        if name.startswith("_") or (name.startswith("apply_") and name.endswith(".py")):
            continue
        navhrefs = set(re.findall(r'class="nav-btn[^"]*"\s+href="([^"]+)"', _read(name)))
        if not navhrefs:
            continue  # ナビを持たないファイルは対象外
        missing = [l for l in NAV_LINKS if l not in navhrefs]
        if missing:
            warnings.append(f"{name}: ナビに不足リンク {missing}（10ボタン未満）")

    # 4b. ナビCSSの標準形検査（2026-07-21 新設）：guide-*.html の .nav-bar に max-width が
    #     無いと広い画面でボタンが 8+2 に崩れる（旧クラウドテンプレの自己増殖事故）。
    #     修正は python apply_nav_css.py／公開経路は publish_article.py が自動正規化。
    for src in sorted(glob.glob(os.path.join(SD, "guide-*.html"))):
        name = os.path.basename(src)
        if name in SYNC_FORBIDDEN:
            continue
        h = _read(name)
        m = re.search(r"\.nav-bar\{display:flex[^}]*\}", h)
        if m and "max-width" not in m.group(0):
            warnings.append(f"{name}: ナビCSSに max-width 欠落（8+2崩れ）→ python apply_nav_css.py")

    # 5. 経済カレンダーの日付検査（2026-07-02 新設）
    check_economic_events()

    # 6. 連番シリーズの回番号検査（2026-09-08 新設・#089 上書き公開事故の再発防止）
    check_series_numbering()

    # 7. 米月次指標の欠落・重複検査（2026-09-11 新設・米CPI 日付誤りの再発防止）
    check_us_monthly_indicators()

    # 8. guides.html の欄とカードの対応（2026-09-26 新設・計算ツール欄への紛れ込み47枚の再発防止）
    check_guides_sections(guides_html)

    # 9. 計算ツールがトップの並びにもあるか（2026-09-27 新設・クセ診断がトップに出ていなかった）
    check_tools_strip(guides_html)

    # 10. カードと記事の食い違い・下書きへのリンク（2026-10-04 新設・#115 上書き公開事故の再発防止）
    check_card_dates(guides_html)

    # 11. 旧サイト名の残り（2026-11-05 新設・サイト名の変更）
    check_site_name(sync_files)
    check_ga4_tag()   # 🆕 2026-12-08 アクセスを数えるタグの抜け
    check_jquants_public(sync_files)   # 🆕 2026-11-20 J-Quants から来た数字や判定をサイトに出さない

    check_weekdays()   # 🆕 2026-12-24 日付と曜日の食い違い
    check_price_sources()   # 🆕 2026-12-24 値段のページ（Yahoo など）を出典にした新しい記事

    # 12. 図の文字の重なり・研究日誌の表の枠（2026-11-17 新設・#152 の図と表の再発防止）
    check_svg_layout(guide_files)

    # 出力
    print("🔍 サイト整合性チェック（check_site_consistency.py）")
    sf_disp = (f"{len(sync_files)} 件" if sync_known
               else "ローカル専用のためスキップ（sync_to_github.py がリモートに無い＝正常）")
    print(f"  検査した guide記事: {checked} 件（自動生成記事を除く） / SYNC_FILES: {sf_disp}")
    if warnings and not quiet:
        print(f"\n⚠️  警告 {len(warnings)} 件:")
        for w in warnings:
            print("   -", w)
    if errors:
        print(f"\n❌ エラー {len(errors)} 件（要修正）:")
        for e in errors:
            print("   -", e)
        print("\n結果: ❌ NG（エラーあり。sync 前に修正してください）")
        sys.exit(1)
    else:
        tail = f"・警告 {len(warnings)} 件" if warnings else ""
        print(f"\n結果: ✅ OK（エラーなし{tail}）")
        sys.exit(0)


if __name__ == "__main__":
    main()
