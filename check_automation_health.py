# -*- coding: utf-8 -*-
"""
check_automation_health.py — 裏方の自動化（GitHub Actions / 予約エージェント routine）が
「ちゃんと走っているか」を点検する番人。health-check.yml は公開6ページの死活を見るが、
こちらはその死角＝シグナル/政治フィード/ファンダ/パニックスキャン/研究日誌等の沈黙の失敗を検知する。

5方式（誤検知を避けるため）:
  ① Actions ワークフロー … Actions API で「直近の実行が成功か＋実行が新しいか」を見る
     （commit-on-change なジョブでもファイル鮮度に惑わされない）
  ② クラウド routine     … 毎回再生成する出力ファイルの最終コミット時刻で鮮度を見る
  ③ 公開記事カバレッジ   … guide-signal-lab-* / guide-news-* が guides.html にカードとして
     載っているかをリポジトリ状態で照合（local-drift 巻き戻し事故の早期検知＝B「カバレッジ番人」）
  ④ 固定ゲートの不変条件 … ゲート/リンターを routine が書き換えて通過する自己承認を検知
  ⑤ topicキューの残量    … autodraft の未公開 topic 本数を数える。①②は「走ったか」しか見ないので、
     キューが尽きて仕様どおり静かに停止する枯渇（2026-07-20〜24 の実例）を捕まえられない

判定: critical/warn が1件でも異常なら exit 1（workflow が Issue を立てる）。info のみ/全正常なら exit 0。
実行: GitHub Actions（automation-health.yml）／ローカルでも可。
"""
import os
import re
import sys
import json
import datetime as dt

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
try:  # Norton等のHTTPSスキャン対策（ローカル実行用。Actionsでは無くても可）
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass

import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))

# ① Actions ワークフロー: (ラベル, ワークフローyml, 直近実行の許容経過[時間], 重大度)
WORKFLOW_CHECKS = [
    # ⚠️ ここの max_h は「cron が来なかった」を見る②専用の閾値であって、故障検知の閾値ではない。
    #    judge_runs の①（cancelled を除いた直近の実質結果が failure なら即異常）が本物の故障を
    #    経過時間と無関係に拾うので、**max_h を上げても故障検知は一切弱まらない**。
    #    ⇒ max_h は「正常運用で観測されうる最大の空き」より必ず大きく取ること。
    #
    # 2026-08-30 再較正: 毎時系4本が実測と乖離し、automation-health が連日 exit 1 して
    #   issue #4 を鳴らし続けていた（8/27・8/28・8/29×4・8/30。中身はすべて②の誤検知で、
    #   当該ワークフローは直近100 run すべて success）。鳴りっぱなしは本物の異常
    #   （⑩ JQUANTS_API_KEY 未登録・⑪ force-push）を埋もれさせるので実測で置き直した。
    #   直近100回の成功実行の間隔（2026-08-22〜08-30 実測）:
    #     technical-alerts     median 0.5h / p90 4.3h / MAX 12.6h  （旧閾値 6h）
    #     technical-alerts-1h  median 1.0h /            MAX 13.3h  （旧閾値 5h）
    #     political-alerts     median 0.9h /            MAX 16.9h  （旧閾値 4h）
    #     news-ticker          median 1.0h / p90 2.8h / MAX 10.9h  （旧閾値 5h）
    #   閾値は jp-rankings と同じ流儀＝**実測MAX + 5h**（＝観測済みの最悪ケースに余裕を足す）。
    #   ⚠️ 元に戻さないこと。旧値は「1時間ごとの cron が来る」前提だが、GitHub は日常的に
    #      10〜17時間まとめて実行を作らない（skipped でも cancelled でもなく run 自体が無い）。
    ("テクニカルアラート(4H)",  "technical-alerts.yml",    18, "critical"),
    ("1Hシグナル収集",          "technical-alerts-1h.yml", 18, "warn"),
    ("政治発言フィード",        "political-alerts.yml",    22, "critical"),
    ("市況ニュース生成",        "update-market-news.yml",  15, "warn"),
    ("最新ニュース・ティッカー", "news-ticker.yml",         16, "warn"),
    ("パニック反発スキャン",    "panic-scan.yml",          27, "warn"),
    # 🆕 2026-08-29 追加。hot-assets 最上段の日本株ランキング（と信用残）を作る唯一のジョブなのに
    #    監視対象外だった＝止まってもライブが古いまま誰も気づけない口。閾値は実測で置いた:
    #    直近30runの日跨ぎ間隔は 24〜25h（1日2回・cronの滑りは30〜45分）。8/27 は1日まるごと
    #    スキップされて 33.5h あいた＝**その形を捕まえる**ために 30h（正常の最大25hに5hの余裕）。
    ("日本株ランキング",        "jp-rankings.yml",         30, "warn"),
    # 🆕 2026-10-06 夜: 高値・安値の更新銘柄（全銘柄）をランキングから分けた。ランキングの完了で毎回起動する＝同じ 30h
    ("日本株の高値・安値",      "jp-highs.yml",            30, "warn"),
    # 🆕 2026-09-02 追加。「数字で見る、話題の企業」の日本株が読む有報本文（edinet-yuho.json）を作る唯一の
    #    ジョブ。平日1回（19:40 JST）なので、jp-rankings と同じ流儀で「1回まるごと飛んだ形」を捕まえる。
    #    金曜→月曜の空きが正常でも約72h あるため、そこに余裕5h を足して 80h。
    ("EDINET有報（話題の企業）", "edinet-yuho.yml",        80, "warn"),
    ("経済カレンダー検証",       "verify-calendar.yml",   200, "warn"),   # 月曜07:10＋毎月25日
    ("EDINET大量保有",          "edinet-holdings.yml",     80, "warn"),   # 同じ平日1回・同日に登録（監視漏れだった）
    # 🆕 低頻度ジョブ（2026-07 追加）。7/1 に monthly-report が取りこぼされ6月レポート未生成の事故で、
    #    週次/月次が監視対象外＝盲点と判明。正常運用で誤検知しないよう余裕を持たせた閾値。
    #    max_h は「1回まるごとスキップされたら検知」水準：週次=10日 / 月次=35日。
    # 🆕 2026-08-30 追加。**監視の穴だった**＝週次振り返り/週次投資戦略/週次ゾーンメールの3本すべての
    #    土台になる水準計算なのに、ここだけリストに無かった。しかも下流の weekly-strategy.yml は
    #    中身が空でも success で終わる（verified=false・scenarios=[] を書いて正常終了する）ので、
    #    **どこからも異常に見えない**。issue #3（2026-06-21）が2か月開いたままだったのはこれが理由で、
    #    2026-08-30 に同じ形で再発しているのを実測した（cron 17:00/18:00 JST の2本立てなのに
    #    GitHub が両方とも実行を作らず、18:30 の routine が levels stale 168h で verified=false）。
    #    実測（直近28回・2026-05-30〜08-30）: 週次の間隔は中央値 168.0h / 最大 170.3h
    #    ＝cron遅延の寄与は最大 +2.3h しかない。192h(8日) なら余裕 21.7h で、日曜が丸ごと飛んだ場合に
    #    **火曜朝の定期チェック(09:30)で検知**できる（24*10=240h だと木曜まで気づけない）。
    #    ⚠️ 日曜当日に気づきたいなら、この閾値ではなく automation-health 自体を日曜夜にも回す必要がある。
    # 🆕 2026-09-17: 朝の指標ダイジェスト。平日朝だけなので週末をまたぐ 80h で見る。
    #    🚨 これが黙って止まると「指標を知らせる仕組みがある」という前提だけが残って一番危ない。
    # 🆕 2026-09-17: 指標メール2本。黙って止まると「知らせる仕組みがある」前提だけが残って危ない。
    #    ⚠️ digest は routine の push に相乗りする設計なので、**routine が止まると道連れ**。
    #       cron の保険もあるので 80h（週末をまたぐ平日朝の間隔）で見る。
    #    🆕 2026-12-03〜 digest は5本の完了にも相乗りする（1日約65回起動）＝ここは「走ったか」しか見ないので
    #       ほぼ常に緑。**送れたかは ⑭ の「朝の戦術メモの送信」**（送れた日だけ置く cache の印）で見る。
    ("朝の指標ダイジェスト",    "indicator-digest.yml",    80,      "warn"),
    #    alert は毎時。該当が無い日でも「走った」記録は残るので 6h で見る。
    ("発表前アラート",          "indicator-alert.yml",     6,       "warn"),
    ("ロンドン前・NY前のメール", "session-brief.yml",      6,       "warn"),   # 🆕 2026-10-08 夜 相乗り（1日約65回）＋cron 保険
    ("週次レベル計算",          "weekly-levels.yml",       24 * 8,  "warn"),
    ("週次振り返り",            "weekly-review.yml",       24 * 10, "warn"),
    ("週次投資戦略",            "weekly-strategy.yml",     24 * 10, "warn"),
    # 🆕 2026-08-16 追加。8/2・8/9・8/16 と3週連続で失敗していたのに、監視対象外だったので
    #    誰も気づけなかった（原因＝Gmailアプリパスワードの失効。⑨で毎朝直接確かめる）。
    ("週次ゾーンメール",        "weekly-zone-email.yml",   24 * 10, "warn"),
    # 🆕 2026-10-12: 週1セキュリティ点検（月曜朝・読むだけ・要確認のときだけメール）。security_watch.py
    ("週1セキュリティ点検",     "security-watch.yml",      24 * 9,  "warn"),
    # 🆕 2026-10-27: 警察庁の詐欺の統計の見張り（月2回・3日と18日）。Kindle の本の数字の更新を知らせる。npa_stats_watch.py
    ("警察庁の詐欺の統計の見張り（月2）", "npa-stats-watch.yml", 24 * 20, "warn"),
    # 🆕 2026-09-24: 出口の相性ラボ（週1・日曜早朝）。研究日誌が exit-lab.json を読むので、
    #    止まると日誌が古い表を読み続ける。⚠️ 新設直後は「実行履歴なし」になる＝マージ後に1回手動実行する。
    ("出口の相性ラボ",          "exit-lab.yml",            24 * 8,  "warn"),
    # 🆕 2026-11-17 毎日の新しい方法（毎晩＋routine の push のあと）。止まると次の朝の研究日誌に新しい方法が無い
    ("毎日の新しい方法（method-lab）", "method-lab.yml",     30,      "warn"),
    ("出口の研究（壁・損切り・出し直し）", "exit-research.yml", 24 * 8, "warn"),   # 🆕 2026-09-26 週1・前向きを積み上げる
    ("シグナルの環境の統計（月1）", "env-profile.yml", 24 * 35, "warn"),   # 🆕 2026-09-26 月1・同じ物差しで数え直す
    # 🔁 2026-12-15 組み合わせの前向きの観察（combo-forward.yml）は研究の入れ替えで終了＝schedule を外したので見張らない
    ("月末月初の前向きの観察（月1）", "calendar-forward.yml", 24 * 35, "warn"),   # 🆕 2026-10-05 R3F 月1・36回ごとの見張り
    ("ポンド豪ドルの前の週の高値・安値ブレイクの前向き・WBF（週1）", "wb-forward.yml", 24 * 10, "warn"),   # 🆕 2026-12-16 夜 WBF 毎週土曜
    # 🔁 2026-12-19 金利の高い通貨と株価指数を持つ形（CIF）は研究の入れ替えで終了＝schedule を外したので見張らない
    ("シグナルの95区画の前向き・SW2F（毎日）", "sw2-forward.yml", 48, "warn"),   # 🆕 2026-12-18 SW2F 毎日・30回で判定
    ("ナスダックの夜だけ持つ形の前向き・NYNF（週1）", "nasdaq-night-forward.yml", 24 * 9, "warn"),   # 🆕 2026-12-19 NYNF 土曜（＋日曜の保険）・750回で判定
    ("ロンドンが下げ・米国が上げの日の日経の買いの前向き・LN3F（週1）", "london-us-forward.yml", 24 * 9, "warn"),   # 🆕 2026-12-19 LN3F 土曜（＋日曜の保険）・150回で判定
    ("ロンドンも米国も下げの日の日経の買いの前向き・LN4F（週1）", "both-down-forward.yml", 24 * 9, "warn"),   # 🆕 2026-12-19 LN4F 土曜（＋日曜の保険）・300回で判定
    ("ロンドンだけ上げの日の日経の売りの前向き・LN5F（週1）", "london-only-forward.yml", 24 * 9, "warn"),   # 🆕 2026-12-19 LN5F 土曜（＋日曜の保険）・150回で判定
    ("月末の年金のリバランスの逆（損切り付き）の前向き・R12S（月1）", "rebalance-stop-forward.yml", 24 * 35, "warn"),   # 🆕 2026-12-19 R12F の戻し
    ("月末の米国債の前向き・BF1F（月1）", "bond-month-forward.yml", 24 * 35, "warn"),   # 🆕 2026-12-23 BF1F 月末の米国債の前向き
    ("金利の高い通貨と株価指数を持つ形（損切り付き）の前向き・CIS（月1）", "carry-stop-forward.yml", 24 * 35, "warn"),   # 🆕 2026-12-19 CIF の戻し
    # 🔁 2026-12-19 月末のリバランスの逆（R12F）は研究の入れ替えで終了＝schedule を外したので見張らない
    # 🔁 2026-12-15 一番上げた10銘柄の前向き（momentum-forward.yml・J42F）は研究の入れ替えで終了＝schedule を外したので見張らない
    # 🔁 2026-12-18 上場来高値の急騰型の前向き（highs-shape-forward.yml・J48F）は研究の入れ替えで最後の腕を終えた＝schedule を外したので見張らない
    # ("上場来高値の急騰型の前向き（週1）", "highs-shape-forward.yml", 24 * 9, "warn"),   # 🆕 2026-10-27 J48F 週1・台帳を読むだけ
    # 🔁 2026-12-17 上場来高値の罠の目印の前向き（highs-entry-forward.yml・J49F）は研究の入れ替えで最後の腕を終えた＝schedule を外したので見張らない
    # ("上場来高値の罠の目印の前向き（週1）", "highs-entry-forward.yml", 24 * 9, "warn"),   # 🆕 2026-10-28 J49F 週1・台帳＋Yahoo の日足
    # 🆕 2026-10-27 TDnet は約1か月しか残らない＝止まると取りこぼす（週末をはさむので96時間）
    ("TDnet の開示の蓄積（平日）", "tdnet-events.yml", 24 * 4, "warn"),
    # 🆕 2026-11-10 J51 試験：開示→次の丸1日の値動きのメール（平日 17:07／19:43／23:13 JST・週末をはさむので96時間）
    ("TDnet 開示→次の日の値動きメール（試験・平日）", "tdnet-reaction.yml", 24 * 4, "warn"),
    # 🆕 2026-09-28 平日。5分足は約60日しか取れない＝長く止まると数えられない日が出る（週末をはさむので96時間）
    ("寄り付きの前向き（平日）", "yori-forward.yml", 24 * 4, "warn"),
    # 🆕 2026-10-06 J10F。B 組は一覧を写せなかった日を数え直せない・5分足は約60日まで（週末をはさむので96時間）
    ("高値更新の翌朝の罠・前向き（平日）", "highs-trap-forward.yml", 24 * 4, "warn"),
    # 🆕 2026-10-06 夜 J13F。5分足は約60日まで＝長く止まると数えられない朝が出る（週末をはさむので96時間）
    ("窓の戻しの前向き（平日）", "gap-forward.yml", 24 * 4, "warn"),
    # 🆕 2026-10-07 J17F。点検表に入れた「寄りで買わない」目印の前向き・5分足は約60日まで（週末をはさむので96時間）
    # 🔁 2026-12-15 「寄りで買わない」目印の前向き（prevgap-forward.yml・J17F）は研究の入れ替えで終了＝schedule を外したので見張らない
    # 🔁 2026-12-16 前の日の売買代金の急増の目印の前向き（tvsurge-forward.yml・J26F）は研究の入れ替えで終了＝schedule を外したので見張らない
    # 🔁 2026-12-15 空売りの前向き（auction-forward.yml・J31F）は研究の入れ替えで終了＝schedule を外したので見張らない
    # 🔁 2026-12-17 昼休みの窓の前向き（lunch-gap-forward.yml・R10F）は研究の入れ替えで最後の腕を終えた＝schedule を外したので見張らない
    # ("昼休みの窓の前向き・株価指数（平日）", "lunch-gap-forward.yml", 24 * 4, "warn"),   # 🆕 2026-10-08 R10F
    ("NYが大きく上げた翌朝の売りの前向き・日経（平日）", "nikkei-nyup-forward.yml", 24 * 4, "warn"),
    ("3日続けて上げた翌朝の売りの前向き・日経（平日）", "nikkei-streak-forward.yml", 24 * 4, "warn"),   # 🆕 2026-12-10 NR6F（週末をはさむので96時間）   # 🆕 2026-12-10 NR5F（週末をはさむので96時間）
    ("日経の入口の候補5つの前向き・NR8F（平日）", "nikkei-nr8-forward.yml", 24 * 4, "warn"),   # 🆕 2026-12-12 NR8F（週末をはさむので96時間）
    ("日経の1晩だけ持つ入口の候補5つの前向き・NR9F（平日）", "nikkei-nr9-forward.yml", 24 * 4, "warn"),   # 🆕 2026-12-12 NR9F（週末をはさむので96時間）
    ("日経先物の引けで買い翌朝の寄りで売る前向き・NR10F（火〜土）", "nikkei-nr10-forward.yml", 24 * 4, "warn"),   # 🆕 2026-12-13 NR10F（土曜→火曜をはさむので96時間）
    ("日経の寄り→大引けの買い（窓+1％超・前の日の昼が下げ）の前向き・NR13F（平日の夕方）", "nikkei-oc-forward.yml", 24 * 4, "warn"),   # 🆕 2026-12-17 NR13F（週末をはさむので96時間）
    # ⏹ 2026-12-02 OJ6F（oj6-forward.yml）の見張りを外した＝オーナー「OJ6F を止める」で自動の実行を止めた
    # 🔁 2026-12-15 相場全体が安く寄った朝の前向き（market-dip-forward.yml・J25F）は研究の入れ替えで終了＝schedule を外したので見張らない
    # 🔁 2026-12-19 上げた株は次の週に弱いか（weekly-reversal-forward.yml・WR1F）は研究の入れ替えで終了＝schedule を外したので見張らない
    # 🆕 2026-09-30 1日3回。株主優待の有報あつめ（J9 の下ごしらえ）。止まると6月の新しい有報を取りこぼす
    ("株主優待の有報あつめ", "yutai-edinet.yml", 24 * 2, "warn"),
    ("月次成績レポート",        "monthly-report.yml",      24 * 35, "warn"),
    ("月次バックアップ",        "monthly-backup.yml",      24 * 35, "warn"),
    ("月次カレンダー補充",      "monthly-calendar-reminder.yml", 24 * 35, "warn"),
    # 🆕 2026-12-11 tests/ を全部回す（tests.yml）。11/27〜12/10 に main でテスト2本が落ちたまま誰も気づかなかった
    #    （invest-ai-info/marketwatch-ai#539）。毎日1回の schedule＋コード変更の push で回る＝72時間あれば必ず1回は来る。
    #    PR の赤は作業中なので数えない＝下の WORKFLOW_BRANCH で main の実行だけを見る
    ("テストを全部回す（main）", "tests.yml",               24 * 3,  "warn"),
]

# ①のうち、決まったブランチの実行だけを見るワークフロー（ワークフロー yml → ブランチ）。
# 無い行は全ブランチの実行を見る（ふつうのワークフローは main でしか動かない）。
WORKFLOW_BRANCH = {
    "tests.yml": "main",   # PR（作業中のブランチ）の赤を「故障」に数えない
}

# ② クラウド routine: (ラベル, 毎回再生成される出力ファイル, 許容経過[時間], 重大度)
ROUTINE_FILE_CHECKS = [
    ("市況ファンダ・ブリーフィング", "fundamental-context.json", 15, "warn"),
    # 🔁 2026-10-18: 旧 drafts/REVIEW.md の鮮度で見ていたが、日誌の予約は REVIEW.md を毎回は書かず
    #    （10/18 の #127 は書かなかった）、新刊ウォッチの予約も同じファイルを書き換える。そのため
    #    10/16・10/17 に日誌が2日止まったのにこの行は緑のままだった。**公開そのもの**＝いちばん新しい
    #    号の guide-signal-lab-NNN.html がいつ足されたかで見る（* を含む path は check_file が解決する）。
    # ⏹️ 2026-12-18 オーナー「外して止める」で研究日誌の予約（signal-lab-daily）を止めた
    # 🔁 2026-12-19 オーナー「自動売買の研究にして毎日記事を」で再開（AUTOTRADE_LAB_SOP.md）＝見張りを戻した
    ("研究日誌（自動売買の研究）",  "guide-signal-lab-*.html",  28, "info"),
    ("記事ネタ発掘",                "article-ideas.md",         28, "info"),
    # 🆕 2026-07-04: signal-lab-daily が draft は公開するのに tracker.json のコミットだけ漏らす事故が
    #    7/3・7/4 に連続発生（REVIEW.md は更新されるため上の監視では見えない盲点）。毎朝 06:10 の
    #    routine が毎回 commit する前提＝26h で「1回漏れ」を当日の本チェック(09:30)で検知できる。
    # ⏹️ 2026-12-18 研究日誌の予約を止めたので tracker も毎日は書かれない＝見張らない（再開したら戻す）
    # 🔁 2026-12-19 再開＝自動売買の研究日誌も公開の前に tracker を update してコミットする（finalize の検査が求める）
    ("シグナル前向きトラッカー",    "signal-lab-tracker.json",  26, "warn"),
    # 🆕 2026-07-07: 進化ループ①INTAKE（idea-scout-weekly・毎週日曜14:00）。週次＝閾値10日で「1回漏れ」検知。
    #    autodraft-articleのpushレース沈黙が鮮度監視をすり抜けた前例（7/4-7/5）への横展開＝専用行で監視。
    ("週次アイデアスカウト",        "drafts/idea-inbox.md",     240, "info"),
]

# ②b 1日に何回も動く routine は「回数」で見る: (ラベル, 出力ファイル, 窓[時間], 窓の中の最少回数, 重大度)
# 🆕 2026-10-18: ブリーフィングは 06:00 と 15:00 JST の1日2回なのに、15:00 の回が 10/14〜10/17 の
#    4日続けて何も残さなかった。上の鮮度（15時間）は朝の回だけで満たせるので、見張り番は毎日緑だった
#    （この見張り番は 09:30 JST に1日1回＝朝の回のあと）。2回の間隔は 9時間と15時間なので、どの時刻に
#    見ても直近26時間には必ず2回ぶんの時刻が入る＝1回しか無ければどちらかが抜けている。
ROUTINE_COUNT_CHECKS = [
    ("市況ファンダ・ブリーフィング（1日2回）", "fundamental-context.json", 26, 2, "warn"),
]

# ②c 手元で数えて送る前向きの記録: (ラベル, 記録, 何日で鳴らすか, いつから見張るか)
# 🆕 2026-10-18 F1GF＝J-Quants のデータが手元にしかないので、Actions ではなく手元で月1回数えて `mw sync` で送る。
#    動かし忘れた月は数えない決まり（PILLAR_PREREG.md「F1GF」）＝届かないことに早く気づく必要がある。最初の判定日 11/2 の分が
#    届くはずの 12/5 から見る（`since` より前は鳴らさない＝LEDGER_WATCH と同じ考え方・同じ関数）
LOCAL_FORWARD_WATCH = [
    # 🔁 2026-11-20 F1GF（f1g-forward.json）の見張りを外した＝J-Quants の数の記録は送らない（手元の research/jq-results/ だけ・相談メモ⑪ の C）
]

# ④ 固定ゲートの不変条件: ゲート/リンターを routine が書き換えて通過する「自己承認」を検知する。
#    2026-07-09 に autopublish が check_site_consistency.py のクラウドスタブ分岐を独自実装へ
#    書き換えて commit した実例（routine プロンプトの編集禁止指示だけでは防げなかった）への対策。
#    オーナー決定（2026-07-09）＝routine によるゲート編集は等価修正でも完全禁止・赤はエスカレのみ。
#    許可 author はオーナー（ローカル sync）と github-actions[bot] のみ。それ以外は warn（Issue化）。
GATE_FILES = [
    "check_site_consistency.py",
    "check_guide_draft.py",
    "signal_lab_verify.py",
    "publish_article.py",
    # 🆕 2026-09-24: 研究日誌「出口の相性」回の数字の照合（exit-lab.json と突き合わせる固定オラクル）
    "exit_lab_verify.py",
    # 🆕 2026-11-17: 図の文字と線・図形の重なり（finalize_signal_lab・publish_article・mw check が呼ぶ）
    "svg_layout_check.py",
    # 🆕 2026-11-17: 毎日の新しい方法の数字の照合と、1つ入れて1つ外す決まり（routine は編集しない）
    "method_lab_verify.py",
    "research_rotation.py",
]
GATE_WINDOW_H = 26  # 毎日09:30実行＋cron滑りをカバー（>24h。稀に同じ違反を2日連続報告するのは許容）

SEV = {"critical": "🔴", "warn": "🟡", "info": "⚪"}


def get_cfg():
    owner = os.environ.get("GH_OWNER")
    repo = os.environ.get("GH_REPO")
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not (owner and repo and token):
        try:
            with open(os.path.join(ROOT, "market-news-config.json"), encoding="utf-8-sig") as f:
                c = json.load(f)
            owner = owner or c.get("github_owner")
            repo = repo or c.get("github_repo")
            token = token or c.get("github_token")
        except Exception:
            pass
    return owner, repo, token


def api(url, token):
    req = urllib.request.Request(url, headers={
        "Authorization": f"token {token}",
        "User-Agent": "automation-healthcheck",
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def api_raw(url, token):
    """ファイル内容を生テキストで取得（contents API + raw media type）。サイズ上限/Base64不要。"""
    req = urllib.request.Request(url, headers={
        "Authorization": f"token {token}",
        "User-Agent": "automation-healthcheck",
        "Accept": "application/vnd.github.raw",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def age_hours(iso, now):
    ts = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (now - ts).total_seconds() / 3600.0


def judge_runs(runs, max_h, now):
    """純関数（テスト対象）＝実行履歴から健全性を判定する。

    ⚠️ 2026-08-08 改定: **cancelled を failure と同一視しない**。
       旧実装は直近1件だけを見て `conclusion != "success"` なら異常としていたが、
       `cancelled` の大半は **concurrency による意図的な取り下げ**（`signal-workflows` 群の
       3重cron冗長化や `cancel-in-progress: true` の後勝ち）であって、故障ではない。
       実測（2026-08-06）: 失敗扱いの非Pages run 11件のうち **10件が job=cancelled・失敗stepゼロ**、
       残り1件も GitHub 側の "Service Unavailable"（アクション取得の一時障害）だった。
       この設計のまま cancelled が直近に来た朝があれば、番人は**故障していないのに Issue を立てる**。

       新方式: ①cancelled は判定から除外して「直近の実質的な結果」を見る
               ②ただし **max_h 以内に success が1件も無ければ異常**（＝全部 cancelled で
                 詰まっている状態や、本当に走っていない状態は取り逃さない）
       戻り値: (ok, note)
    """
    if not runs:
        return False, "実行履歴なし"

    # 走行中（未完了）が最新なら OK 扱い（旧実装と同じ）
    newest = runs[0]
    if newest.get("status") != "completed":
        return True, f"実行中（{newest.get('status')}）"

    completed = [r for r in runs if r.get("status") == "completed"]
    succ = [r for r in completed if r.get("conclusion") == "success"]
    cancelled_recent = sum(1 for r in completed
                           if r.get("conclusion") == "cancelled" and age_hours(r["created_at"], now) <= max_h)

    def agetxt(r):
        a = age_hours(r["created_at"], now)
        return f"{a:.1f}h前" if a < 48 else f"{a/24:.1f}日前"

    # ① cancelled を除いた「実質的な直近の結果」が失敗なら異常
    substantive = [r for r in completed if r.get("conclusion") != "cancelled"]
    if substantive and substantive[0].get("conclusion") != "success":
        return False, f"直近実行が失敗（{substantive[0].get('conclusion')}・{agetxt(substantive[0])}）"

    # ② max_h 以内に success が1件も無ければ異常（全部 cancelled で詰まる形もここで捕まる）
    if not succ:
        return False, f"取得範囲内に成功実行なし（cancelled {cancelled_recent}件）"
    a = age_hours(succ[0]["created_at"], now)
    if a > max_h:
        extra = f"・直近{max_h}hに cancelled {cancelled_recent}件" if cancelled_recent else ""
        return False, f"{max_h}h以上成功していない（最後の成功 {agetxt(succ[0])}{extra}）"

    note = f"成功 {agetxt(succ[0])}"
    if cancelled_recent:
        # 故障ではないが、多発は輻輳/設計の兆候なので可視化はする（Issueにはしない）
        note += f"（別途 cancelled {cancelled_recent}件＝concurrencyによる取り下げ・故障ではない）"
    return True, note


def check_workflow(owner, repo, token, wf, max_h, now, branch=None):
    """直近の実行群から健全性を判定（判定則は judge_runs＝単一の真実）。branch を渡すとそのブランチの実行だけ見る。"""
    q = f"&branch={branch}" if branch else ""
    data = api(f"https://api.github.com/repos/{owner}/{repo}/actions/workflows/{wf}/runs?per_page=20{q}", token)
    return judge_runs(data.get("workflow_runs", []), max_h, now)


def latest_numbered(names, pattern):
    """純関数（テスト対象）＝ pattern（* を1つ含む）に合うファイルのうち、番号がいちばん大きいもの。
    番号は * の部分の数字で比べる（文字列で比べると 999 → 1000 で順番が崩れる）。無ければ None。"""
    head, _, tail = pattern.partition("*")
    best, best_n = None, -1
    for n in names:
        if not (n.startswith(head) and n.endswith(tail)):
            continue
        mid = n[len(head):len(n) - len(tail)] if tail else n[len(head):]
        if mid.isdigit() and int(mid) > best_n:
            best, best_n = n, int(mid)
    return best


def check_file(owner, repo, token, path, max_h, now):
    label, first = "", False
    if "*" in path:
        # 連番の記事（guide-signal-lab-NNN.html など）は、いちばん新しい号が**足された**日時で見る。
        # 最終コミットで見ると、公開の翌日に人が直しただけで「動いている」に見えてしまう（10/18 の #127 は
        # 公開の2時間後に PR #310 で直した）。号ごとのコミットは数本なので20本取れば最初の1本まで届く。
        path = latest_numbered(list_repo_root_files(owner, repo, token), path)
        if not path:
            return False, "対象のファイルが見つからない"
        label, first = f"・{path}", True
    data = api(f"https://api.github.com/repos/{owner}/{repo}/commits?path={path}"
               f"&per_page={20 if first else 1}", token)
    if not data:
        return False, "コミット履歴なし"
    a = age_hours(data[-1 if first else 0]["commit"]["committer"]["date"], now)
    agetxt = f"{a:.1f}h前" if a < 48 else f"{a/24:.1f}日前"
    if a > max_h:
        return False, f"{max_h}h以上更新なし（最終 {agetxt}{label}）"
    return True, f"更新 {agetxt}{label}"


def eval_run_count(commit_dates, now, window_h, min_n):
    """純関数（テスト対象）＝窓の中のコミット回数が足りているか。commit_dates は ISO の日時の並び。"""
    n = sum(1 for d in commit_dates if -1 <= age_hours(d, now) <= window_h)   # -1＝時計のずれの余裕
    if n < min_n:
        return False, f"直近{window_h}hの更新が {n} 回（{min_n} 回の予定）＝どれかの回が抜けている"
    return True, f"直近{window_h}hに {n} 回更新（{min_n} 回以上）"


def check_file_count(owner, repo, token, path, window_h, min_n, now):
    since = (now - dt.timedelta(hours=window_h)).strftime("%Y-%m-%dT%H:%M:%SZ")
    data = api(f"https://api.github.com/repos/{owner}/{repo}/commits?path={path}"
               f"&since={since}&per_page=20", token)
    return eval_run_count([c["commit"]["committer"]["date"] for c in data], now, window_h, min_n)


# ⑮ 作業ブランチへの置き去り（routine の成果が main に届いていない）
# 🆕 2026-10-18: 予約のセッションは作業ブランチ claude/... の上で始まる。エージェントがそのブランチへ
#    push して「コミット成功」と報告すると、**実行は成功・成果はサイトにもメールにも届かない**。
#    実例＝ファンダ・ブリーフィングの 15:00 の回が 10/14〜10/18 に6回（＋10/17 朝）、研究日誌 #124
#    （10/12・公開まで済ませたのに main に無く、翌日に別の題材が同じ #124 で出た）。10/12 は
#    「出力の上限で止まった」と誤診されていた＝**原因の名前で鳴らす**のがこの節の役目。
#    人のセッションの PR 作業も claude/... なので、routine が付けるコミットの題名だけを見る。
STRANDED_WINDOW_H = 26
STRANDED_MSG_PATTERNS = (
    r"fundamental-context\.json", r"signal-lab", r"signal lab", r"研究日誌", r"REVIEW\.md",
    r"auto-publish", r"SNS post draft", r"news (skip|escalate)", r"bookwatch", r"idea-scout",
)


def stranded_commits(branches, now, window_h=STRANDED_WINDOW_H, patterns=STRANDED_MSG_PATTERNS,
                     with_pr=()):
    """純関数（テスト対象）＝作業ブランチにだけあって main に無い、routine のコミットを拾う。

    branches は [(ブランチ名, [(コミット日時ISO, 題名), ...main に無い分])]。with_pr は PR が付いている
    ブランチ名（人のセッションの作業＝main にまだ無いのが正常なので鳴らさない）。
    戻り値は [(ブランチ名, 日時ISO, 題名)]（窓の中・claude/ で始まる・題名が routine の形のものだけ）。
    """
    pat = re.compile("|".join(patterns))
    out = []
    for name, commits in branches:
        if not name.startswith("claude/") or name in with_pr:
            continue
        for date, msg in commits:
            if age_hours(date, now) <= window_h and pat.search(msg):
                out.append((name, date, msg))
    return out


def check_stranded(owner, repo, token, now):
    names = []
    for page in range(1, 6):   # 作業ブランチは消されずに増える（10/18 で60本）＝100本を超えても見落とさない
        got = api(f"https://api.github.com/repos/{owner}/{repo}/branches?per_page=100&page={page}", token)
        names += [b["name"] for b in got if b.get("name", "").startswith("claude/")]
        if len(got) < 100:
            break
    branches = []
    for name in names:
        tip = api(f"https://api.github.com/repos/{owner}/{repo}/commits/{name}", token)
        if age_hours(tip["commit"]["committer"]["date"], now) > STRANDED_WINDOW_H:
            continue   # 先頭が窓より古いブランチは中身を見ない（API の呼び出しを減らす）
        cmp = api(f"https://api.github.com/repos/{owner}/{repo}/compare/main...{name}", token)
        branches.append((name, [(c["commit"]["committer"]["date"], c["commit"]["message"].splitlines()[0])
                                for c in cmp.get("commits", [])]))
    with_pr = set()
    for name in {n for n, _d, _m in stranded_commits(branches, now)}:
        if api(f"https://api.github.com/repos/{owner}/{repo}/pulls?head={owner}:{name}&state=all", token):
            with_pr.add(name)
    return stranded_commits(branches, now, with_pr=with_pr)


# ③ 公開記事カバレッジ（巻き戻し検知）の対象 prefix。新シリーズが増えたらここに足すだけ。
CARD_COVERAGE_PREFIXES = ("guide-signal-lab-", "guide-news-")


def list_repo_root_files(owner, repo, token):
    """リポジトリ直下のファイル名一覧を Git Trees API で取得（非recursive＝rootのみ・1000件制限なし）。"""
    data = api(f"https://api.github.com/repos/{owner}/{repo}/git/trees/main", token)
    return [t.get("path", "") for t in data.get("tree", []) if t.get("type") == "blob"]


def check_card_coverage(owner, repo, token):
    """公開済みの guide-signal-lab-* / guide-news-* が guides.html にカードとして載っているか
    をリポジトリ状態で照合する。載っていない＝local-drift で巻き戻された疑い（B「カバレッジ番人」）。
    ローカルの陳腐化に惑わされないよう、対象一覧も guides.html も GitHub 側の最新を読む。
    戻り値: (対象ファイル名のソート済みリスト, 未掲載ファイル名リスト)。"""
    root = list_repo_root_files(owner, repo, token)
    targets = sorted(n for n in root
                     if n.endswith(".html") and n.startswith(CARD_COVERAGE_PREFIXES))
    guides = api_raw(f"https://api.github.com/repos/{owner}/{repo}/contents/guides.html", token)
    missing = [n for n in targets if f'href="{n}"' not in guides]
    return targets, missing


def check_gate_immutability(owner, repo, token, now):
    """直近 GATE_WINDOW_H 時間に GATE_FILES を「オーナー／github-actions[bot] 以外」の author が
    変更した commit を列挙する（routine のゲート自己改変検知）。
    戻り値: [(path, sha7, author表示, 経過h), ...]（空＝違反なし）"""
    since = (now - dt.timedelta(hours=GATE_WINDOW_H)).strftime("%Y-%m-%dT%H:%M:%SZ")
    allowed = {owner.lower(), "github-actions[bot]", "web-flow"}  # web-flow=GitHub Web UI編集の committer
    hits = []
    for path in GATE_FILES:
        data = api(f"https://api.github.com/repos/{owner}/{repo}/commits?path={path}"
                   f"&since={since}&per_page=10", token)
        for cm in data:
            login = ((cm.get("author") or {}).get("login") or "").lower()
            name = cm.get("commit", {}).get("author", {}).get("name", "?")
            if login in allowed:
                continue
            a = age_hours(cm["commit"]["author"]["date"], now)
            hits.append((path, cm.get("sha", "")[:7], f"{name}(login={login or '不明'})", a))
    return hits


# ⑤ autodraft topicキューの残量。①②は「routine が走ったか」しか見ないので、キューが尽きて
#    手順書どおり「該当なし＝生成しない」で静かに止まる枯渇を検知できない（2026-07-20〜24 の実例＝
#    autopublish が5日連続スキップしても誰も気づかなかった）。未公開 topic の本数＝残り日数なので、
#    尽きる前に補充の締切を通知する。
QUEUE_GUIDE_PATH = "drafts/AUTODRAFT_GUIDE.md"
QUEUE_MIN_REMAIN = 5  # 未公開 topic がこれ未満なら warn（1日1本なので約5日前に通知）

# 🚨 2026-08-31 追加: 見ていたのは autodraft レーンだけだった。
#
# 同日に測ったら **投資格言は5日連続・投資詐欺は7日連続**、ルーティン自身が台帳に
# 「🚩キュー枯渇・補充依頼」を書き続けていたのに、誰も気づいていなかった。
# ⑤は「静かな停止を捕まえる」ために作った番人なのに、**見ている口が1つしかなかった**
# ＝新しい自動公開レーン（proverb 2026-08-06〜 / scam 2026-08-13〜）が増えたときに
# ここへ登録する手順が無かった。**レーンを増やしたら必ずこの表に足すこと。**
#
# ⚠️ 台帳（LEDGER）に載っている key は残量に数えない。ルーティン自身が
# 「LEDGER と guides.html のどちらにも未登録の最初の1件」を選ぶので、
# **台帳に載った時点でその回は選ばれない**（人間判断でクローズした格言、
# エスカレ中で公開できない手口が該当）。数に入れると、動かせない在庫が床を支えてしまう。
QUEUE_LANES = [
    # (レーン名, 手順書, guide- の後ろに付く接頭辞, 台帳, 床)
    # ⚠️ autodraft（心理＆リスク管理）は 2026-09-22 に全63回で**完結**し、見張りから外した。
    #    総目次＝guide-mindset-series-index.html。行動経済学とリスク管理の主要論点を出し切った判断。
    #    記事63本と手順書・台帳は読者向けに残す。routine（autodraft-article / autodraft-publish）は
    #    オーナーが claude.ai 側で停止する（エージェントからは http_api 作成のため無効化できない）。
    # ⚠️ proverb（投資格言）は 2026-09-05 に #50「全48回 総目次」で**完結**し routine も削除済み。
    #    レーンが無いのにキュー残量を見張ると**毎朝必ず赤くなる**＝番人の信用が落ちる
    #    （実際 9/5〜9/17 は「残り0件＝レーン停止中」を毎日鳴らし続けていた。停止は仕様どおり）。
    #    記事48本と手順書・台帳は読者向けに残すが、**見張りからは外す**。
    #    🔑 レーンを畳んだら QUEUE_LANES からも外すこと（足すときの登録と対になる手順）。
    # ⚠️ scam（投資詐欺）は 2026-09-22 に全20回で**完結**し、見張りから外した。
    #    総目次＝guide-scam-series-index.html。20題材すべて公開し #20 family-rules で結論まで到達。
    #    routine（scam-daily-auto）はオーナーが claude.ai 側で停止する。
    # 2026-08-31 新設。格言シリーズ（44本で汲み尽くし）の後継として日次枠を引き継ぐ
    # ⚠️ tse（東証のしくみ）は 2026-09-22 に全18回で**完結**し、見張りから外した。
    #    総目次＝guide-tse-series-index.html。個人投資家が日常でぶつかる制度は網羅した判断
    #    （空売り規制・大量保有報告書・清算決済など専門性の高い題材は残っているが、
    #      一次情報の確認コストに対して読者層が狭いため、company レーンへ力を移す方針）。
    #    routine（tse-daily-auto）はオーナーが claude.ai 側で停止する。
    # ⚠️ entry（エントリー方法の研究）は 2026-10-20 に #26「全25回 総まとめ」(series-index) で**完結**し、
    #    見張りから外した。総目次＝guide-entry-series-index.html。25の入り方すべてを研究の強さ・市場・
    #    反論の有無つきで紹介し終えた判断（上の3レーンと同じ畳み方）。
    #    記事26本と手順書・台帳は読者向けに残す。routine（entry-daily-auto）は 2026-10-20 に
    #    止めた（オーナー OK・エージェントが作った予約〔meta_mcp〕なので enabled=false にできた）。
]


# 🆕 2026-08-31: キューを持たないレーンは、上の QUEUE_LANES では見張れない。
#
# 「数字で見る、話題の企業」（週次）は題材を jp-rankings.json から機械的に選ぶ設計で、
# **キューが無い＝枯渇しない**のが売り。その代わり「止まったこと」を残量では検知できないので、
# **台帳の最終更新の鮮度**で見る。
# 🚨 レーンを足したら必ず何かで見張ること——2026-08-31 に格言5日・詐欺7日の枯渇を
# 誰も知らないまま放置した原因は「番人に登録する手順が無かった」ことだった。
#
# ⚠️ `since` より前は鳴らさない。ルーティンが初回に走る前から赤いと、番人の信用が落ちる。
LEDGER_WATCH = [
    # (レーン名, 台帳, 何日で鳴らすか, いつから見張るか)
    # 🔁 2026-10-04 週1本→毎日1本以上（オーナー指示）に合わせて 10日→2日
    ("company（数字で見る企業・毎日）", "drafts/company/COMPANY_LEDGER.md", 2, dt.date(2026, 10, 6)),
]


def escalation_state(total, remaining, held):
    """キューの内訳から「着手したのに出せていない」状態を判定する。

    held ＝ キューにあり台帳に名前があるが guides.html に無い＝**エスカレした題材**。
    戻り値: (状態, 公開数)。状態は "none" / "stalled"（公開0件）/ "piling"（滞留）/ "ok"。

    🔑 残量だけ見ると、エスカレのたびに held が増えて remaining が減るので
    「順調に消化している」ようにしか見えない（2026-09-01 tse で実際に起きた）。
    """
    published = total - len(remaining) - len(held)
    if not held:
        return "none", published
    if published == 0:
        return "stalled", published
    if len(held) >= 2:
        return "piling", published
    return "ok", published


def check_ledger_freshness(owner, repo, token, path, max_days, since, today):
    """台帳の最終コミットからの経過日数を返す。戻り値: (状態, 説明)。

    状態は "ok" / "stale" / "missing" / "waiting"（since 前で判定しない）。
    """
    if today < since:
        return "waiting", f"{since.isoformat()} から見張ります"
    url = (f"https://api.github.com/repos/{owner}/{repo}/commits"
           f"?path={path}&per_page=1")
    commits = json.loads(api_raw(url, token))
    if not commits:
        return "missing", f"{path} がまだありません（初回の実行が済んでいない可能性）"
    stamp = commits[0]["commit"]["committer"]["date"][:10]
    last = dt.date(int(stamp[:4]), int(stamp[5:7]), int(stamp[8:10]))
    age = (today - last).days
    if age > max_days:
        return "stale", f"{path} の最終更新が {stamp}（{age}日前・閾値{max_days}日）"
    return "ok", f"{path} の最終更新は {stamp}（{age}日前）"


# 🆕 2026-10-18: シリーズの最後の回（総まとめ）の key。全レーンが「最後は series-index」で終わる形。
#    これが残りに入っている＝**題材を足す段階ではなく、シリーズの終わり**。床を割っても補充を求めない
#    （entry が残り2本＝#25 と総まとめ で「キュー補充が必要」と鳴った。補充すると完結の設計が崩れる）。
SERIES_FINALE_KEY = "series-index"
SERIES_ENDING_LEDGER_DAYS = 2   # 終わりの手前で止まっていないかは台帳の鮮度で見る（毎日1本のレーン）


def queue_state(keys, remaining, held, floor, finale=SERIES_FINALE_KEY):
    """純関数（テスト対象）＝キューの残りから状態を決める。

    戻り値: "ok"（床以上）／"low"（床を割った＝補充が必要）／
            "ending"（床を割ったが、残りに総まとめが入っている＝シリーズの終わり・補充は要らない）／
            "done"（総まとめまで公開済み＝完結。QUEUE_LANES から外す番）。
    """
    if len(remaining) >= floor:
        return "ok"
    if finale in keys:
        if finale in remaining:
            return "ending"
        if finale not in held:
            return "done"
    return "low"


def check_topic_queue(owner, repo, token, path=QUEUE_GUIDE_PATH, prefix="", ledger=None):
    """手順書のキュー表から key を抽出し、guides.html に guide-<prefix><key>.html の
    カードが無いもの＝未公開の残りを数える。
    ローカルの陳腐化に惑わされないよう、どれも GitHub 側の最新を読む（③と同方針）。
    戻り値: (キューの全key, いま着手できるkeyのリスト, 台帳に載っていて数えないkeyのリスト)。"""
    md = api_raw(f"https://api.github.com/repos/{owner}/{repo}/contents/{path}", token)
    # 表の行「| 12 | 基礎知識 | `bonds-interest-rates` | …」から key だけを取る。
    # ⚠️ proverb / scam の表は key をバッククォートで囲っていないので任意にする
    keys = re.findall(r"^\|\s*\d+\s*\|[^|]*\|\s*`?([a-z0-9-]+)`?\s*\|", md, re.M)
    guides = api_raw(f"https://api.github.com/repos/{owner}/{repo}/contents/guides.html", token)
    unpublished = [k for k in keys if f'href="guide-{prefix}{k}.html"' not in guides]

    held = []
    if ledger and unpublished:
        try:
            text = api_raw(f"https://api.github.com/repos/{owner}/{repo}/contents/{ledger}", token)
            held = [k for k in unpublished if k in text]
        except Exception:
            held = []          # 台帳が読めないだけで番人を止めない（数は多めに出る）
    remaining = [k for k in unpublished if k not in held]
    return keys, remaining, held


# ⑥ 「宣言した仮説」がライブトラッカーに実在するか（＝事前登録の静かな失敗の検知）。
#    2026-07-27 の実バグが動機: Q35 の新規3件を `signal_lab_tracker.SEED` に足したが、SEED は
#    **トラッカー未作成時にしか使われない**（load_tracker は既存 JSON を返す）ため一度も登録されず、
#    同日のリモート tracker 51件に3件とも不在だった。SESSION_HANDOFF と DOCTRINE には
#    「7/27から観測開始」と書かれていたのに**実体が無かった**＝台帳が嘘をつく最悪の壊れ方。
#    ①②⑤は「routine が走ったか」しか見ず、③は公開記事、④はゲート改変しか見ないので誰も捕まえられない。
#    ここでは**宣言（コード側の SEED / register 定数）と実体（signal-lab-tracker.json）を突き合わせる**。
#    ⚠️ 重複スキップは正常系: apply_holdout_bootstrap は id か filter が既存と重なる宣言を意図的に
#    飛ばす（例 metal_all_1d は auto_group-metal と filter 同一）。よって**id と filter の両方が
#    不在のときだけ**「登録漏れ」と判定する＝恒久的な誤検知を出さない。
TRACKER_JSON_PATH = "signal-lab-tracker.json"


def declared_hypotheses(T):
    """`signal_lab_tracker` が宣言している仮説を全部集める（純関数・テスト対象）。

    ⚠️ 2026-08-11 修正: 旧実装は定数名を**ハードコードしたタプル**で列挙しており、
       同日追加した `REGISTER_2026_08_11`（Q24 news_zero_edge）が**検査から漏れていた**
       ＝「登録漏れを検知する番人」自身が新しい登録漏れを見逃す構造だった。
       日付つき register 定数は今後も増えるので、**名前の形で動的に拾う**。
       （§⑥の趣旨は「宣言と実体の突合」＝宣言の集め方が手作業だと趣旨が崩れる）
    """
    out = list(T.SEED)
    for name in sorted(dir(T)):
        if not re.fullmatch(r"[A-Z][A-Z_]*_\d{4}_\d{2}_\d{2}", name):
            continue
        v = getattr(T, name, None)
        if isinstance(v, dict):
            out += v.get("register", [])
    return out


def split_missing(absent, today_jst):
    """不在の宣言を「登録漏れ」と「反映待ち」に分ける（純関数・テスト対象）。

    🆕 2026-09-26: 宣言は main に入った後、翌朝の研究日誌 routine（signal-lab-daily 06:10 JST）の
    `update` で初めて tracker.json に入る。登録日が今日か昨日のものを即「登録漏れ」とすると、
    宣言を足した日に毎回誤警告が出る＝番人の信用が落ちる。1日だけ「反映待ち」として待つ。"""
    cut = (today_jst - dt.timedelta(days=1)).isoformat()
    missing = sorted({s["id"] for s in absent if (s.get("registered_at") or "") < cut})
    pending = sorted({s["id"] for s in absent if (s.get("registered_at") or "") >= cut})
    return missing, pending


def check_tracker_registration(owner, repo, token, today_jst=None):
    """コードで宣言した仮説が GitHub 側 tracker に実在するか。戻り値: (宣言総数, 欠落リスト, 反映待ちリスト)。"""
    import signal_lab_tracker as T

    declared = declared_hypotheses(T)

    live = json.loads(api_raw(
        f"https://api.github.com/repos/{owner}/{repo}/contents/{TRACKER_JSON_PATH}", token))
    live_ids = {h.get("id") for h in live.get("hypotheses", [])}
    live_filters = {T._filter_key(h["filter"]) for h in live.get("hypotheses", []) if h.get("filter")}

    absent = [s for s in declared
              if s["id"] not in live_ids and T._filter_key(s["filter"]) not in live_filters]
    if today_jst is None:
        today_jst = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    missing, pending = split_missing(absent, today_jst)
    return len(declared), missing, pending


# ⑥b 🆕 2026-11-27 検算の関門：自動で出た合格が「数え直し待ち」になっていないか（オーナー「待たせる」）
RECHECK_NEW_DAYS = 2   # 待ちが出た日から何日だけ Issue に出すか（そのあとは一覧の行だけ＝毎日の書き込みを増やさない）


def eval_recheck_waiting(tracker, records, screens, today, go_live):
    """→ ("new"|"waiting"|"none", 日本語1行, 研究の名前の一覧)。
    待ち＝tracker の promoted で promoted_at が使い始めの日以降・数え直しの記録（一致100%）が無いもの
    ＋総当たりの候補（stage=candidate・since が使い始めの日以降・記録無し）"""
    import recheck_status as RS
    recs = records if isinstance(records, dict) else {}
    items = []
    for h in (tracker or {}).get("hypotheses", []) or []:
        d = str(h.get("promoted_at") or "")[:10]
        if h.get("status") == "promoted" and d and d >= go_live and not RS.entry_ok(recs.get(RS.safe(h.get("id", "")))):
            items.append((h.get("id", "?"), d))
    for s in screens or []:
        for it in (s or {}).get("promoted", []) or []:
            d = str(it.get("since") or "")[:10]
            if it.get("stage") == "candidate" and d and d >= go_live and not RS.entry_ok(recs.get(RS.safe(it.get("id", "")))):
                items.append((it.get("id", "?"), d))
    if not items:
        return "none", "数え直し待ちの合格は無い", []
    t = dt.date.fromisoformat(str(today)[:10])
    fresh = [i for i, d in items if (t - dt.date.fromisoformat(d)).days <= RECHECK_NEW_DAYS]
    ids = [i for i, _ in items]
    note = (f"数え直し待ち {len(ids)} 件: {', '.join(ids)}"
            "（手元のセッションで recheck/RECOUNT_GUIDE.md の手順で数え直すまで、メールの絞りや次の段には使わない）")
    return ("new" if fresh else "waiting"), note, ids


# ⑦ ティッカー用フィードのソース単位の停止検知（2026-08-06 追加）。
#    ①は news-ticker.yml の実行成否しか見ないため、workflow が緑のまま特定フィードだけが
#    死ぬ形（URL変更・RSS廃止＝8/1 Bloomberg の壊れ方）を捕まえられない。
#    build_news_ticker.py が JSON に書く feed_health（フィード別の最終観測時刻）と、
#    FEEDS 側の閾値 stale_days を突き合わせる。閾値の単一の真実は FEEDS（ここに複製しない）。
#    トピック検索フィードは stale_days=None＝監視対象外（「静か」が正常＝誤検知ゼロ方針）。
TICKER_JSON_PATH = "news-ticker.json"


# ⑧ エスカレの滞留検知（2026-08-11 追加）。
#    動機＝実際に起きた見落とし: オーナーが「今日シグナル研究日誌が更新されていない」と**目視で**気づいた。
#    実体は routine 正常（06:29 下書き生成）で、公開ゲートの最終段（独立Opus）が 🔴否 →
#    07:02 に `drafts/REVIEW.md` へ 🚩 エスカレしていた。さらに #065 が 8/09 から**2日間放置**
#    （公開番号は #001〜#066 で **#065 だけ欠番**）。
#    ①②は「走ったか」、③は公開記事の掲載、④はゲート改変、⑤はキュー枯渇しか見ないので、
#    **「走ったが人間待ちで止まっている」形を誰も捕まえられなかった**。ここで塞ぐ。
#    ⚠️ 🚩 が出ること自体は正常（ゲートが働いた証拠）。異常なのは**放置され続けること**なので
#       閾値は日数で持つ＝当日中のエスカレでは鳴らさない（鳴りっぱなしにしない）。
REVIEW_PATH = "drafts/REVIEW.md"
# 🆕 2026-08-11 夜: 2日 → **1日**（オーナー決定）。理由＝signal-lab は放置すると救済コストが上がる。
#    基準時刻凍結（`signal_lab_verify.py --asof` / claims.json の "asof"）を入れたので
#    「日が変わると直せない」問題自体は解消したが、**asof を持たない旧claimsは依然として救済不能**で、
#    かつ 09:30 の本チェックは 06:10 生成の**翌朝**に鳴る＝1日にしないと最短でも2日放置になる。
ESCALATION_STALE_DAYS = 1
# 🚨 2026-09-17 大改修: 見出しの書式は**時期によって変わる**。実測（drafts/REVIEW.md）:
#     旧: `## 2026-08-11 | 🚩 独立Opus否・FWDデータ修正要 | signal-lab-067 | signal-lab-daily`
#     新: `## 2026-09-14 signal-lab #098: draft-signal-lab-098.html`
#     新: `2026-09-14 signal-lab: draft-signal-lab-098.html 🚩エスカレ中（…）`  ← `##` すら付かない
#   旧書式（パイプ3本）しか拾えない正規表現だったため、**2026-08-29 に書き手が書式を変えた時点で
#   §⑧ は何も見なくなり**、#097（9/13〜）と #098（9/14〜）が🚩エスカレ中なのに毎朝
#   「✅ 未解決の 🚩 は 0 件」と報告し続けていた。**番人が静かなのと、異常が無いのは違う。**
#   → 直し方＝「日付で始まる行」をすべて1件として拾い、対象（target）だけを書式ごとに取り出す。
#   ⚠️ 取り出せない🚩は**黙って捨てず「解析不能」として鳴らす**。ここが今回の再発防止の芯で、
#      次に書式が変わっても「0件＝問題なし」には落ちない（静かになったら人に知らせる）。

# 日付で始まる行＝1エントリの先頭。`## ` が付く節も、素のログ行も同じ扱いにする。
RE_ENTRY_HEAD = re.compile(r"^(?:#{1,6}[ \t]*)?(\d{4}-\d{2}-\d{2})\b[^\n]*$", re.M)
# 旧書式だけは「3列目＝対象」が確定情報なので、他の推測より優先して使う。
RE_OLD_PIPE = re.compile(r"^\d{4}-\d{2}-\d{2}\s*\|([^|\n]*)\|\s*([^|\n]+?)\s*\|")
# `draft-xxx.html` / `guide-xxx.html` が書かれていれば、それが対象の実体。
RE_ARTIFACT_FILE = re.compile(r"\b(?:draft|guide)-([a-z0-9][a-z0-9-]*?)\.html")
# 最後の手段＝行内の最初のケバブ語（`bid-ask-spread` `margin-trading` など記事キー）。
RE_KEBAB = re.compile(r"\b([a-z][a-z0-9]*(?:-[a-z0-9]+)+)\b")

# 見出し3列目（対象）の表記ゆれを実体スラッグへ寄せる。
# 2026-08-18 実測: signal-lab レーンは回によって `signal-lab-067`（スラッグ）と
# `signal-lab-daily #071`（ルーティン名＋番号）の2通りを書く。後者は
# `guide-signal-lab-daily #071.html` を探しに行って必ず不在＝**永久に滞留と誤検知**していた
# （#071 はライブ200＝実際には解決済みだったのに3日間鳴り続けた）。
RE_LAB_TARGET = re.compile(r"signal-lab\D*(\d{2,4})")
# 明示の解決マーク（書き手が見出しに残す）。実体判定が効かない回の保険。
RESOLVED_MARKS = ("[解消済み]", "[解決済み]", "解消済み", "解決済み")
# 「公開」という語が入っていても**公開していない**回。これを解決扱いにすると滞留を取りこぼす。
NOT_PUBLISHED_MARKS = ("公開せず", "未公開", "公開保留", "公開見送り", "公開できず", "公開を見送")
# ルーティン名と成果物ファイル名が食い違う対象。**表示名（ルーティン名）は変えず、実体照合だけ別名で行う**。
# 2026-08-19 実測: `book-watch-weekly` の成果物は `guide-new-books.html`（単一ソース＝drafts/BOOKWATCH_GUIDE.md）。
# 素のままだと `guide-book-watch-weekly.html` を探しに行って必ず不在＝**公開済みでも永久に滞留と誤検知**する
# （8/18 に新刊2冊を公開してライブ200なのに、8/19 も「4日放置」と鳴り続けていた）。
# ⚠️ ここは表記ゆれ（normalize_target）ではなく**別物の対応表**。ルーティン名は識別子として保つ。
TARGET_ARTIFACT = {"book-watch-weekly": "new-books"}


def normalize_target(tgt):
    """`signal-lab-daily #071` → `signal-lab-071`。それ以外は素通し。"""
    m = RE_LAB_TARGET.search(tgt or "")
    return f"signal-lab-{m.group(1)}" if m else (tgt or "").strip()


def extract_target(title):
    """見出し／ログ行1本から対象スラッグを取り出す純関数。取れなければ ""。

    優先順位は「確定情報 → 実体ファイル名 → 推測」の順:
      ① 旧パイプ書式の3列目（書き手が対象として書いた列＝最も確か）
      ② `signal-lab` + 番号（レーン名と番号の書き方が4通りあるので専用に処理）
      ③ `draft-xxx.html` / `guide-xxx.html`（成果物名がそのまま対象）
      ④ 行内の最初のケバブ語（`🚩要人間レビュー: bid-ask-spread` 等の素の記事キー）
    """
    title = (title or "").strip()
    m = RE_OLD_PIPE.match(title)
    if m:
        return normalize_target(m.group(2))
    m = RE_LAB_TARGET.search(title)
    if m:
        return f"signal-lab-{m.group(1)}"
    m = RE_ARTIFACT_FILE.search(title)
    if m:
        return normalize_target(m.group(1))
    m = RE_KEBAB.search(title)
    if m:
        return normalize_target(m.group(1))
    return ""


def iter_review_entries(review_md):
    """REVIEW.md を「日付で始まる行」ごとの塊に切り出す純関数。

    戻り値: [(日付, 見出し行（`#` を除いたもの）, 続く本文)]。
    `##` 節も素のログ行も同じ1件として扱う（書き手がどちらで書いても取りこぼさないため）。
    """
    heads = list(RE_ENTRY_HEAD.finditer(review_md))
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(review_md)
        out.append((m.group(1), m.group(0).lstrip("#").strip(), review_md[m.end():end]))
    return out


def eval_escalations(review_md, published, now, stale_days=ESCALATION_STALE_DAYS):
    """純関数（テスト対象）。戻り値: (滞留 [(target, 日付, 経過日)], 🚩総数, 未解決総数, 解析不能 [(日付, 見出し)])。

    解決の判定は**実体で**行う（宣言でなく成果物を見る＝③と同じ方針）:
      ① `guide-<target>.html`（TARGET_ARTIFACT に別名があればそれ）が公開済みなら解決
      ② 同じ target について、より新しい見出しが 🚩 なしで「公開」と言っていれば解決
    どちらも無ければ未解決。未解決のうち stale_days 以上経過したものだけを滞留として返す。
    ⚠️ 対象を取り出せなかった🚩は捨てずに「解析不能」として返す（黙って 0 件にしない）。
    """
    entries = [(d, title, extract_target(title)) for d, title, _body in iter_review_entries(review_md)]
    # target ごとの最新の「公開」見出し日
    published_head = {}
    for d, title, tgt in entries:
        if not tgt or "🚩" in title or "公開" not in title:
            continue
        if any(m in title for m in NOT_PUBLISHED_MARKS):
            continue
        published_head[tgt] = max(published_head.get(tgt, ""), d)
    flags = [(d, title, tgt) for d, title, tgt in entries if "🚩" in title]
    stale, unparsed, unresolved = [], [], 0
    seen = set()
    for d, title, tgt in flags:
        if not tgt:                              # 書式が変わって対象を取り出せない＝黙らせない
            unparsed.append((d, title[:80]))
            continue
        if tgt in seen:          # 同じ対象の複数エスカレは最新1件で代表させる
            continue
        seen.add(tgt)
        artifact = TARGET_ARTIFACT.get(tgt, tgt)
        if f"guide-{artifact}.html" in published or published_head.get(tgt, "") >= d:
            continue
        if any(m in title for m in RESOLVED_MARKS):   # 見出しに明示の解決マーク
            continue
        unresolved += 1
        try:
            age = (now.date() - dt.date.fromisoformat(d)).days
        except ValueError:
            continue
        if age >= stale_days:
            stale.append((tgt, d, age))
    stale.sort(key=lambda x: -x[2])
    return stale, len(flags), unresolved, unparsed


def check_escalation_backlog(owner, repo, token, now):
    """戻り値: (滞留リスト, 🚩総数, 未解決総数, 解析不能リスト)。実体＝リポジトリ直下の公開HTML一覧で判定。"""
    md = api_raw(f"https://api.github.com/repos/{owner}/{repo}/contents/{REVIEW_PATH}", token)
    published = set(list_repo_root_files(owner, repo, token))
    return eval_escalations(md, published, now)


def eval_ticker_feed_health(feeds, feed_health, now):
    """純関数（テスト対象）。戻り値: (停止 [(name, 経過日, 閾値日)], 観測開始前 [name], 監視対象数)。"""
    stale, pending, watched = [], [], 0
    for feed in feeds:
        days = feed.get("stale_days")
        if not days:
            continue
        watched += 1
        rec = feed_health.get(feed["name"]) or {}
        last = rec.get("last") or rec.get("first")
        if not last:
            pending.append(feed["name"])
            continue
        a = age_hours(last, now) / 24.0
        if a > days:
            stale.append((feed["name"], a, days))
    return stale, pending, watched


def check_smtp_auth():
    """Gmail アプリパスワードが生きているかを login だけで確かめる（メールは送らない）。

    戻り値 (ok, note): ok=True 正常 / False 認証失効 / None 判定不能（未設定・一時障害）。

    なぜ要るか＝2026-08-16 に実際に踏んだ穴。アプリパスワードが失効すると
    **メール送信の全レーンが同時に死ぬ**が、`generate_technical_alerts.py` /
    `fetch_political_news.py` / `panic_bounce_scan.py` / `monthly_calendar_reminder.py` は
    送信失敗を `except Exception` で握り潰して exit 0 のまま緑になる
    （シグナル記録を送信成否から切り離すための正しい設計なので、そちらは変えない）。
    唯一 `weekly-zone-email.yml` だけが赤くなるが**週1回＝最大7日気づけない**。
    実際 8/2 から3週間、誰も気づかなかった。ここで毎朝 login を試して24h以内に捕まえる。
    ⚠️ 送信はしない（毎朝メールが増えると読まれなくなる＝警報の価値が下がる）。
    """
    user = os.environ.get("GMAIL_USER")
    pw = os.environ.get("GMAIL_APP_PASSWORD")
    if not (user and pw):
        # ローカル実行では鍵を持たないのが正常。無いデータで判定しない。
        return None, "GMAIL_USER/GMAIL_APP_PASSWORD が未設定＝判定しない（ローカル実行では正常）"
    import smtplib
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as server:
            server.login(user, pw)
        return True, "アプリパスワードは有効（login のみ・送信なし）"
    except smtplib.SMTPAuthenticationError as e:
        detail = e.smtp_error.decode("utf-8", "replace") if isinstance(e.smtp_error, bytes) else str(e.smtp_error)
        return False, (f"Gmail が認証を拒否（{e.smtp_code} {detail[:120]}）"
                       f"＝アプリパスワードの失効/取り消しが濃厚。"
                       f"Google アカウント → セキュリティ → 2段階認証 → アプリパスワード を再発行し、"
                       f"リポジトリ Secrets の GMAIL_APP_PASSWORD を更新する（16桁・空白なし）。"
                       f"⚠️ この間、テクニカル/政治/パニックの各メールも同時に届いていない"
                       f"（それらは送信失敗を握り潰すため workflow は緑のまま）")
    except Exception as e:
        # 一時的なネットワーク/SMTP障害で毎朝 Issue を立てない（③〜⑧と同じ方針）
        return None, f"SMTP 到達を確認できず（一時障害の可能性・判定しない）: {type(e).__name__}: {str(e)[:80]}"


# ⑬ 経済指標カレンダーの先詰まり。①②は「ワークフローが走ったか」しか見ないので、
#    「走ったが中身が増えていない」を取り逃す。2026-08-30 に実際そうなっていた:
#    economic-events.json の指標が 2026-07-31 を最後に**2か月ゼロ**だったのに、
#    monthly-calendar-reminder.yml は「メールを送る」だけで success を返し続けていた。
#    実害はシグナル側で、8月は指標発表24時間前に出た113本のシグナルに
#    「🚫 重要指標まで X h」が付かなかった（うち12本は発表0.6時間前）。
#    いまは sync_economic_events.py が年ごとの表 ECONOMIC_EVENTS_<年> から自動生成するので
#    人手の転記は無いが、**その元表が尽きれば同じ形で静かに空になる**
#    （2027年の表は 2026-11-12 に作った。翌年の表が無いまま年が変われば実際に起きる）。だからデータ側で見る。
FORWARD_DAYS = 21      # 先を見る窓。月次補充(25日)＋cron滑りを跨いでも余裕がある長さ
# 判定は「枯れたか」＝0件かどうかで見る。2件等の下限は根拠が無く、
# 9月下旬のように元表が薄い時期を誤検知した（2026-08-30 の全日スイープで実測）。
# 健全なカレンダーなら21日窓に必ず雇用統計かCPIが入るので、0件は本当に異常。
FORWARD_MIN = 1


def judge_calendar_runway(events, now, forward_days=FORWARD_DAYS, min_count=FORWARD_MIN):
    """純関数（テスト対象）＝今後 forward_days 日に指標イベントが何件あるか。

    市場休場（category=market_holiday）は数えない。あれは
    generate_market_holidays.py が2027年（東証は2028年）まで自動補充しており、
    **これがあるせいで「イベントはある」ように見えてしまう**のが今回の見落としの正体。
    戻り値: (ok, 件数, 直近イベント名 or None)
    """
    horizon = now + dt.timedelta(days=forward_days)
    upcoming = []
    for e in events:
        if e.get("category") == "market_holiday":
            continue
        try:
            t = dt.datetime.fromisoformat(e["datetime"])
        except Exception:
            continue
        if now <= t <= horizon:
            upcoming.append((t, e.get("name", "")))
    upcoming.sort()
    nearest = upcoming[0][1] if upcoming else None
    return (len(upcoming) >= min_count, len(upcoming), nearest)


# ⑭ ワークフロー連鎖（workflow_run）が実際に効いているか。
#
# 🚨 2026-09-17 の発見: update-market-news は `paths: jp-rankings.json` で
#    「夕方更新を遅延ゼロで反映」と書かれていたが、**一度も発火していなかった**。
#    GitHub は `GITHUB_TOKEN` で押されたコミットからワークフローを起動しない仕様で、
#    その2ファイルを押しているのは Actions（jp-rankings.yml）だったため。
#    実測: push 起動 直近100件のうち jp-rankings 由来 0件。
#    → `workflow_run` に繋ぎ替えたが、**効いている保証は実行されるまで得られない**。
#    書いたつもりの繋ぎが黙って死んでいるのが今回の教訓なので、**繋ぎ自体を見張る**。
# 🆕 2026-09-25: jp-rankings.yml を routine の push（news-daily-auto の台帳／sns-post-daily）に相乗りさせた。
#    cron が約5時間遅れ、ランキングが毎日 21〜23時台にしか更新されていなかったため。
#    push 起動は「routine が定刻に push する」「その push がワークフローを起動する」の両方が要る＝同じく繋ぎを見張る。
CHAIN_HINT = {
    "workflow_run": "`workflows:` の名前が相手の `name:` と一致しているか確認",
    "push": "`paths:` と routine の書き込み先が一致しているか・routine が止まっていないか確認",
}
CHAIN_WATCH = [
    # (説明, ワークフロー, 何日以内にその event の起動があるべきか, いつから見張るか, event)
    ("ランキング→hot-assets 再描画", "update-market-news.yml", 3, dt.date(2026, 9, 19), "workflow_run"),
    ("routine の push→日本株ランキング", "jp-rankings.yml", 3, dt.date(2026, 9, 28), "push"),
    # 🆕 2026-10-06 夜: 高値・安値（jp-highs.yml）はランキングの完了（workflow_run）で起動する
    ("ランキング→高値・安値の更新銘柄", "jp-highs.yml", 3, dt.date(2026, 10, 8), "workflow_run"),
    # 🆕 2026-10-06 J10F：高値・安値の完了で一覧を写す（写せなかった日は数えられない）
    ("高値・安値→罠の目印の前向き（一覧を写す）", "highs-trap-forward.yml", 3, dt.date(2026, 10, 9), "workflow_run"),
    # 🆕 2026-10-27：高値・安値の完了で TDnet の開示をため、台帳のケースに付ける
    ("高値・安値→TDnet の開示を台帳に付ける", "tdnet-events.yml", 3, dt.date(2026, 10, 30), "workflow_run"),
    # 🆕 2026-11-17 J51：cron が8〜9時間遅れたので「Update Market News」の完了に相乗り（夕方に送るため）
    ("市況ニュースの更新→開示の値動きメール（J51）", "tdnet-reaction.yml", 3, dt.date(2026, 11, 19), "workflow_run"),
    # 🆕 2026-10-04: 発表前アラートを頻繁なワークフローの完了に相乗りさせた（cron だけでは1日4〜5回しか動かず、
    #    10/2 の米雇用統計の「まもなく」が届かなかった）。1日数十回起動するはずなので1日空いたら異常
    ("他のワークフローの完了→発表前アラート", "indicator-alert.yml", 1, dt.date(2026, 10, 5), "workflow_run"),
    ("他のワークフローの完了→ロンドン前・NY前のメール", "session-brief.yml", 1, dt.date(2026, 10, 9), "workflow_run"),   # 🆕 2026-10-08 夜
    # 🆕 2026-12-03：朝の戦術メモも routine の push に加えて同じ5本に相乗り（routine が遅れた・止まった日の予備）
    ("他のワークフローの完了→朝の戦術メモ（予備）", "indicator-digest.yml", 1, dt.date(2026, 12, 4), "workflow_run"),
]

# 🆕 2026-12-03 朝の【東京前の戦術メモ】が実際に送れたか。12/03 は実行が「成功」なのに1通も送られていなかった
#    （遅れた cron が送らずに印だけ置いた）＝①の「走ったか」では見えない。indicator-digest.yml は
#    **送れた回だけ** actions/cache に `indicator-digest-sent-<JSTの日付>` を置くので、それがあるかを見る。
#    朝の窓（4-10時）が終わる前は前日の分を見る。毎日送る（routine の push・相乗りとも土日も動く）。
DIGEST_SENT_PREFIX = "indicator-digest-sent-"
DIGEST_SENT_SINCE = dt.date(2026, 12, 3)
DIGEST_READY_HOUR_JST = 10


def eval_digest_sent(keys, now, since=DIGEST_SENT_SINCE):
    """keys＝cache のキー一覧。戻り値: (状態 ok/missing/waiting, 説明)。"""
    jst = now.astimezone(dt.timezone(dt.timedelta(hours=9)))
    day = jst.date() if jst.hour >= DIGEST_READY_HOUR_JST else jst.date() - dt.timedelta(days=1)
    if day < since:
        return "waiting", f"{since.isoformat()} の分から見張ります"
    if f"{DIGEST_SENT_PREFIX}{day.isoformat()}" in set(keys):
        return "ok", f"{day:%m/%d} の朝のメモは送信済み"
    return "missing", (f"{day:%m/%d} の朝のメモが送られていない（送れた回だけ置く印 {DIGEST_SENT_PREFIX}{day.isoformat()} が無い）"
                       "＝indicator-digest の実行記録で「Send」「Mark as sent」まで進んだ回があるか確かめる")


def check_digest_sent(owner, repo, token, now):
    data = api(f"https://api.github.com/repos/{owner}/{repo}/actions/caches"
               f"?key={DIGEST_SENT_PREFIX}&per_page=100", token)
    return eval_digest_sent([c.get("key", "") for c in data.get("actions_caches", [])], now)


def check_chain(owner, repo, token, wf, max_days, since, now, event="workflow_run"):
    """event（workflow_run / push）で起動した実績が直近にあるか。戻り値: (状態, 説明)。"""
    if now.astimezone(dt.timezone(dt.timedelta(hours=9))).date() < since:
        return "waiting", f"{since.isoformat()} から見張ります"
    data = api(f"https://api.github.com/repos/{owner}/{repo}/actions/workflows/{wf}"
               f"/runs?per_page=50&event={event}", token)
    runs = data.get("workflow_runs", [])
    if not runs:
        return "dead", (f"{event} 起動が1件も無い＝繋ぎが効いていない"
                        f"（{CHAIN_HINT.get(event, '')}）")
    a = age_hours(runs[0]["run_started_at"], now)
    if a > max_days * 24:
        return "stale", f"直近の {event} 起動が {a/24:.1f}日前（{max_days}日超）"
    return "ok", f"直近の {event} 起動は {a:.1f}h前"


# ⑫ 日本株ランキングの鮮度。①は「jp-rankings.yml が走ったか」しか見ないが、走っても
# 上流(Yahoo)がまだ当日の日足を返していない時刻に走ると、成功したまま前営業日の順位が残る
# （2026-08-29 実測: cron が 17時台→04:34 JST へずれた回が asof=2026-08-27 で完走）。
# 祝日カレンダーを持たずに判定するため、**上流自身の最終営業日**と突き合わせる。
JP_PROBE_TICKER = "7203.T"          # 流動性の高い代表銘柄（上流の営業日を知るためだけに使う）
JP_SETTLE_HOUR_JST = 15, 30         # 東京クローズ15:00＋余裕。これ以前の当日バーは未確定扱い
# 🆕 2026-11-06 夕方に作る一覧（jp-rankings.json → jp-highs.json）が当日分を書き終える目安。
#    実測: ランキング 17:52・高値安値 18:04〜18:15 JST（routine の 17:5x の push に相乗り・2本目は 19:1x）。
#    番人の cron は 09:30 JST だが実際は 15:47〜16:07 JST に走っており（11/4・11/5）、当日の足は確定（15:30〜）・
#    一覧はまだ前の営業日＝2日続けて「古い」と誤検知した。一覧にはこの時刻より前なら前の営業日を求める。
JP_LISTS_READY_JST = 20, 30


def latest_settled_trading_date(dates, now, ready=JP_SETTLE_HOUR_JST):
    """上流の日付列から「確定済みの最終営業日」を返す（純関数）。

    場中は当日の未確定バーが最後に来るので1本落とす。番人は 09:30 JST に走るため、
    この処理が無いと毎朝「当日 vs 前営業日」で必ず誤検知する。
    ready＝当日分を求め始める時刻（JST）。夕方に作る一覧は JP_LISTS_READY_JST を渡す（expected_list_date）。
    """
    if not dates:
        return None
    jst = now.astimezone(dt.timezone(dt.timedelta(hours=9)))
    h, m = ready
    if dates[-1] == jst.date().isoformat() and (jst.hour, jst.minute) < (h, m):
        return dates[-2] if len(dates) >= 2 else None
    return dates[-1]


def expected_list_date(dates, now):
    """純関数: 夕方に作る一覧（jp-rankings.json・jp-highs.json）に求める asof。
    当日の足が確定していても、一覧を作る回より前（JP_LISTS_READY_JST まで）は前の営業日でよい。"""
    return latest_settled_trading_date(dates, now, ready=JP_LISTS_READY_JST)


# 🆕 2026-12-20 日本株の5分足の保管庫（jp-5m-archive.yml）。Yahoo は60日しか持たない＝止まって約55営業日たつと古い朝が消え始める。
#     平日に毎回足すので、確定した営業日より M5_ARCHIVE_LAG_MAX 営業日以上遅れたら知らせる（失う前に気づくため）
M5_ARCHIVE_LAG_MAX = 3


def m5_archive_lag(dates, last_day, settled):
    """純関数: 保管庫の最後の日が、確定した営業日から何営業日遅れているか（読めなければ None）"""
    if not last_day or not settled or settled not in dates:
        return None
    return sum(1 for d in dates if last_day < d <= settled)


def fetch_jp_trading_dates(ticker=JP_PROBE_TICKER):
    """Yahoo chart から直近1か月の日足の日付列（JST・昇順）を取る。キー不要。"""
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
           f"?range=1mo&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        d = json.load(r)["chart"]["result"][0]
    q = d["indicators"]["quote"][0]
    jstz = dt.timezone(dt.timedelta(hours=9))
    return [dt.datetime.fromtimestamp(t, jstz).date().isoformat()
            for t, c in zip(d.get("timestamp", []), q.get("close", [])) if c is not None]


# ⑫b 信用残（jp-margin.json）の鮮度。jp-rankings.yml の信用残ステップは `|| echo "…(non-fatal)"` なので、
# 取得に失敗してもワークフローは緑のまま＝①では見えない。
# 実例（2026-09-28）: JPX が Excel を .xls → .xlsx に変え、build_jp_margin.py が「❌ mtdaily リンクが index に
# 無い」で止まった。サイトの信用残は 9/24 のまま残り、ログを読むまで誰も気づかなかった。
# JPX は「前の営業日の申込み現在」の残高を次の営業日に出す＝ 09:30 JST の点検時、正常なら
# 確定最終営業日より 1 営業日遅れ。公表時刻のずれで1回取りこぼしても鳴らないよう、2 営業日遅れまでは正常とする。
MARGIN_LAG_MAX = 2


def margin_lag_days(asof, trading_dates, settled):
    """純関数（テスト対象）: 信用残の asof が確定最終営業日から何営業日遅れているか。

    営業日は上流（Yahoo）の日付列で数える＝祝日カレンダーを持たない（⑫と同じ流儀）。
    asof より後で settled 以前の営業日の数を返す。判定できないときは None。
    """
    if not asof or not settled or not trading_dates:
        return None
    return sum(1 for d in trading_dates if asof < d <= settled)


FORCE_PUSH_WINDOW_H = 30   # 09:30 JST の日次点検が1回飛んでも取りこぼさない幅


def eval_force_push(events, now, window_h=FORCE_PUSH_WINDOW_H):
    """純関数（テスト対象）＝ref アクティビティから main の巻き戻しを拾う。

    なぜ要るか＝2026-08-29 に実際に踏んだ穴。8/25 時点の古い作業コピーを持った
    クラウドのルーティンが main へ force-push し、**299コミット（3.5日分）が消えた**
    （6コアHTMLの再生成・news-ticker・公開記事・signals-log 追記がまとめて巻き戻り）。
    厄介なのは、消えたあとも全ワークフローが緑のままだったこと：
      - 各ジョブは checkout → 生成 → push で完結するので、巻き戻った土台の上でも成功する
      - health-check.yml の「最終更新が今日か」も、巻き戻り直後の再生成で**今日の日付に戻る**
        ＝日付だけ見ていると正常に見える（実際 8/29 12:47 の再生成で緑に戻った）
    つまり既存の番人はどれも履歴の巻き戻りを見ていない。ここで ref の force_push を直接見る。
    """
    hits = []
    for e in events:
        if e.get("activity_type") != "force_push":
            continue
        age = age_hours(e["timestamp"], now)
        if age <= window_h:
            hits.append({
                "at": e["timestamp"],
                "age_h": round(age, 1),
                "actor": (e.get("actor") or {}).get("login", "?"),
                "before": (e.get("before") or "")[:8],
                "after": (e.get("after") or "")[:8],
            })
    return hits


def check_force_push(owner, repo, token, now):
    ev = api(f"https://api.github.com/repos/{owner}/{repo}/activity"
             f"?ref=refs/heads/main&activity_type=force_push&per_page=20", token)
    return eval_force_push(ev, now)


# ⑯ Gemini の出力が空（ジョブは成功・AI の欄だけ空）
# 🆕 2026-10-24: Gemini（AI Studio）の前払いクレジットが 10/20 夜に尽き、API は全部
#    「429 Your prepayment credits are depleted」を返すようになった。各スクリプトは失敗を握り潰して
#    AI の欄を空のまま出すので、**ワークフローは全部 success のまま4日続いた**（①は「走ったか」しか見ない）。
#    YouTube 要約はライブで「合計 0 本」、政治発言は英語の見出しのまま、テクニカルアラートの AI 解説・
#    敗因/勝因分析と index の AI 判断カードも空だった。補充は AI Studio でしかできない＝この節は「早く気づく」ため。
#    見るのは小さい2つのファイルだけ（signals-log.json は 46MB あって毎朝読むには重い）:
#      - youtube-summary-data.json の generated_at（要約を書けたときだけ付く）。実測（2026-05-30〜10-20・
#        275回）で次の要約までの空きは最大 31.6h（8/26→8/27）＝実測MAX + 5h で 37h
#      - political-feed.json の title_ja（日本語化）。5か月 442件のうち訳されなかったのはクレジット切れ後の
#        18件だけ。取り込み1回ぶんは1回の呼び出しでまとめて訳す＝一時的な失敗は回ごとに起きるので、
#        「直近2回の取り込みがどちらも1件も訳されていない」で鳴らす（10/21 02:21・06:44 の2回で当日の朝に気づけた）
GEMINI_YT_MAX_H = 37
GEMINI_PF_BATCHES = 2


def _ts(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))


def _agetxt(a):
    return f"{a:.1f}h前" if a < 48 else f"{a/24:.1f}日前"


def eval_youtube_summary(data, now, max_h=GEMINI_YT_MAX_H):
    """純関数（テスト対象）＝YouTube 要約を Gemini が書けているか。戻り値 (ok, note)。

    generated_at は要約を書けた動画にだけ付き、saved_at は実行のたびに書かれる。
    saved_at が新しいのに generated_at が古い＝**実行は動いているのに Gemini が書けていない**（10/21〜の形）。"""
    data = data or {}
    videos = data.get("videos") or []
    stamps = [v["generated_at"] for v in videos if v.get("generated_at")]
    saved = data.get("saved_at") or ""
    ran = ""
    if saved:
        sa = age_hours(saved, now)
        ran = (f"実行は動いている（最終保存 {_agetxt(sa)}）のに要約が書けていない＝Gemini 側" if sa <= max_h
               else f"実行そのものが止まっている（最終保存 {_agetxt(sa)}）")
    if not stamps:
        return False, f"要約 0 件＝ライブの youtube-summary.html は「合計 0 本」。{ran}"
    a = age_hours(max(stamps, key=_ts), now)
    if a > max_h:
        return False, f"{max_h}h以上新しい要約なし（最後 {_agetxt(a)}・残り {len(videos)} 件）。{ran}"
    return True, f"最新の要約 {_agetxt(a)}（{len(videos)} 件）"


def eval_political_translation(items, batches=GEMINI_PF_BATCHES):
    """純関数（テスト対象）＝政治発言フィードの直近の取り込みを Gemini が日本語化できているか。戻り値 (ok, note)。

    同じ fetched_at の項目を1回の取り込みとして数え、直近 batches 回が**どれも1件も**訳されていなければ鳴らす。"""
    by = {}
    for it in items or []:
        t = it.get("fetched_at") or ""
        if t:
            by.setdefault(t, []).append(bool((it.get("title_ja") or "").strip()))
    recent = sorted(by, key=_ts, reverse=True)[:batches]
    if len(recent) < batches:
        return True, f"判定に足りない（取り込み {len(recent)} 回）"
    n = sum(len(by[t]) for t in recent)
    ja = sum(sum(by[t]) for t in recent)
    if ja == 0:
        return False, (f"直近{batches}回の取り込み {n} 件がどれも日本語化されていない（最後 {recent[0][:16]}）"
                       f"＝英語の見出しのまま・一言コメントなしで公開とメールに出ている")
    return True, f"直近{batches}回の取り込み {n} 件中 {ja} 件を日本語化"


def main():
    owner, repo, token = get_cfg()
    if not (owner and repo and token):
        print("❌ owner/repo/token を取得できません（env か market-news-config.json）")
        sys.exit(2)

    now = dt.datetime.now(dt.timezone.utc)
    jst = now.astimezone(dt.timezone(dt.timedelta(hours=9)))
    body = [f"# 🩺 自動化ヘルスチェック（{jst:%Y-%m-%d %H:%M} JST）", ""]
    bad = []  # (label, severity)

    body.append("### ① GitHub Actions ワークフロー")
    for label, wf, max_h, sev in WORKFLOW_CHECKS:
        try:
            ok, note = check_workflow(owner, repo, token, wf, max_h, now, WORKFLOW_BRANCH.get(wf))
        except Exception as e:
            ok, note = False, f"確認失敗 {e}"
        body.append(f"- {'✅' if ok else '🚨'} {SEV[sev]} {label}: {note}")
        if not ok:
            bad.append((label, sev))

    body.append("")
    body.append("### ② 予約エージェント routine（出力ファイルの鮮度）")
    for label, path, max_h, sev in ROUTINE_FILE_CHECKS:
        try:
            ok, note = check_file(owner, repo, token, path, max_h, now)
        except Exception as e:
            ok, note = False, f"確認失敗 {e}"
        body.append(f"- {'✅' if ok else '🚨'} {SEV[sev]} {label}: {note}")
        if not ok:
            bad.append((label, sev))
    for label, path, window_h, min_n, sev in ROUTINE_COUNT_CHECKS:
        try:
            ok, note = check_file_count(owner, repo, token, path, window_h, min_n, now)
        except Exception as e:
            ok, note = False, f"確認失敗 {e}"
        body.append(f"- {'✅' if ok else '🚨'} {SEV[sev]} {label}: {note}")
        if not ok:
            bad.append((label, sev))
    for label, path, max_days, since in LOCAL_FORWARD_WATCH:
        try:
            st, detail = check_ledger_freshness(owner, repo, token, path, max_days, since, dt.date.today())
        except Exception as e:
            body.append(f"- 🚨 ⚪ {label}: 確認失敗 {e}")
            continue
        if st in ("ok", "waiting"):
            body.append(f"- ✅ {'🟢' if st == 'ok' else '⚪'} {label}: {detail}")
        else:
            body.append(f"- 🚨 🟡 {label}: {detail}＝手元で月1回数えて送る記録が届いていない（動かし忘れた月は数えない決まり）")
            bad.append((label, "warn"))

    body.append("")
    body.append("### ③ 公開記事カバレッジ（guides.html カードの巻き戻し検知）")
    try:
        targets, missing = check_card_coverage(owner, repo, token)
        if not targets:
            body.append("- ⚪ 対象記事（guide-signal-lab-* / guide-news-*）がまだ無い")
        elif missing:
            # ⚠️ 2026-09-17 文言修正: 旧文言は「巻き戻しの疑い」だけを示していたが、
            #    実際に起きたのは**もう一つの、より危ない壊れ方**だった＝コンプラゲートで
            #    🚩エスカレ中の #097 が finalize 済みのままルートに置かれ、カードだけ無い状態。
            #    カードが無い＝非公開ではない（URLで読め、sitemap に載り、前後ナビも繋ぐ）。
            #    診断名が片方しか無いと、正しく鳴っていても人が読み違える。
            body.append(f"- 🚨 🟡 {len(missing)}/{len(targets)} 件が guides.html に未掲載"
                        f"（①カードの巻き戻し ②公開保留のはずの記事がルートに残っている"
                        f"——②なら sitemap と前後ナビから読めてしまう）: " + ", ".join(missing))
            bad.append(("guides.htmlカード欠落", "warn"))
        else:
            body.append(f"- ✅ 🟢 公開記事 {len(targets)} 件すべてが guides.html に掲載済み")
    except Exception as e:
        # API一時エラーで毎朝Issueを立てないよう、確認失敗自体は info 扱い（記録のみ・誤検知回避）
        body.append(f"- 🚨 ⚪ カバレッジ確認失敗: {e}")

    body.append("")
    body.append("### ④ 固定ゲートの不変条件（routineによるゲート編集＝自己承認の検知）")
    try:
        hits = check_gate_immutability(owner, repo, token, now)
        if hits:
            for path, sha, who, a in hits:
                agetxt = f"{a:.1f}h前" if a < 48 else f"{a/24:.1f}日前"
                body.append(f"- 🚨 🟡 {path} が {who} により変更されている（{sha}・{agetxt}）"
                            f"＝routineのゲート編集は完全禁止（オーナー決定 2026-07-09）。差分を確認し、"
                            f"正なら人間がローカルから採用、不正なら revert")
            bad.append(("固定ゲートのroutine改変", "warn"))
        else:
            body.append(f"- ✅ 🟢 直近{GATE_WINDOW_H}hのゲート変更はオーナー/Actionsのみ"
                        f"（対象{len(GATE_FILES)}本）")
    except Exception as e:
        # ③と同じ方針: API一時エラー自体では Issue を立てない（記録のみ）
        body.append(f"- 🚨 ⚪ ゲート不変条件の確認失敗: {e}")

    body.append("")
    body.append("### ⑤ 自動公開レーンのキュー残量（枯渇＝静かな停止）")
    for lane, path, prefix, ledger, floor in QUEUE_LANES:
        try:
            keys, remaining, held = check_topic_queue(owner, repo, token, path, prefix, ledger)
            total = len(keys)
            hold = f"／台帳に載っていて数えない {len(held)}件（{', '.join(held)}）" if held else ""
            qstate = queue_state(keys, remaining, held, floor) if total else ""
            if not total:
                body.append(f"- 🚨 ⚪ {lane}: キューを解析できない（{path} の表形式を確認）")
            elif qstate == "ending":
                # シリーズの終わり＝補充は要らない。その代わり「終わりの手前で止まる」を台帳の鮮度で見る
                st, detail = check_ledger_freshness(owner, repo, token, ledger,
                                                    SERIES_ENDING_LEDGER_DAYS,
                                                    dt.date(2000, 1, 1), dt.date.today())
                if st == "ok":
                    body.append(f"- ✅ 🟢 {lane}: 完結まで残り {len(remaining)}/{total} 回"
                                f"（{', '.join(remaining)}＝最後は総まとめ・補充は不要）{hold}")
                else:
                    body.append(f"- 🚨 🟡 {lane}: 完結まで残り {len(remaining)}/{total} 回なのに"
                                f"{detail}＝終わりの手前で止まっている可能性{hold}")
                    bad.append((f"{lane} 完結の手前で停止の疑い", "warn"))
            elif qstate == "done":
                body.append(f"- ✅ ⚪ {lane}: 総まとめまで公開済み＝**完結**。QUEUE_LANES から外し、"
                            f"routine を止める番（上のコメントの畳み方）{hold}")
            elif qstate == "low":
                nokori = ", ".join(remaining) if remaining else "なし＝レーン停止中"
                body.append(f"- 🚨 🟡 {lane}: いま着手できる残りが {len(remaining)}/{total} 件"
                            f"（閾値 {floor}）{hold}＝キュー補充が必要。"
                            f"{path} の表に行を追加する。残り: {nokori}")
                bad.append((f"{lane} キュー枯渇", "warn"))
            else:
                body.append(f"- ✅ 🟢 {lane}: いま着手できる残り {len(remaining)}/{total} 件"
                            f"（閾値 {floor} 以上）{hold}")

            # 🆕 2026-09-01: 残量が足りていても「出ていない」ことがある。
            #
            # held ＝ キューにあり台帳に名前があるが guides.html に載っていない
            #      ＝ **着手したのに公開できなかった（エスカレした）題材**。
            # 残量だけ見ていると、エスカレのたびに held が増えて remaining が減るので
            # 「順調に消化している」ようにしか見えない。
            # 🚨 実例＝2026-09-01、tse レーンは jpx.co.jp の経路遮断で初回からエスカレしたのに
            #    番人は 🟢17/18 と表示した。このままなら **18日かけて全題材を食い潰し、
            #    記事は1本も出ず、最後に出る警告は「キュー枯渇」という誤診**になっていた。
            # 🔑 だから「在庫があるか」ではなく **「実際に出ているか」** を見る。
            state, published = escalation_state(total, remaining, held)
            if state != "none":
                names = ", ".join(held[:5]) + ("…" if len(held) > 5 else "")
                if state == "stalled":
                    body.append(f"- 🚨 🔴 {lane}: **1本も公開できていない**のにエスカレが"
                                f"{len(held)}件（{names}）＝書けない理由が続いている。"
                                f"台帳の停止理由を読むこと（経路遮断なら許可リスト、"
                                f"bot判定なら出典の振り替え）")
                    bad.append((f"{lane} 公開0件のままエスカレ継続", "warn"))
                elif state == "piling":
                    body.append(f"- 🚨 🟡 {lane}: エスカレが{len(held)}件たまっている（{names}）"
                                f"＝公開{published}件。同じ理由で止まっていないか台帳を読むこと")
                    bad.append((f"{lane} エスカレ滞留{len(held)}件", "warn"))
        except Exception as e:
            # ③④と同じ方針: API一時エラー自体では Issue を立てない（記録のみ）
            body.append(f"- 🚨 ⚪ {lane}: キュー残量の確認失敗: {e}")
    for lane, path, max_days, since in LEDGER_WATCH:
        try:
            state, detail = check_ledger_freshness(
                owner, repo, token, path, max_days, since, dt.date.today())
            if state == "ok":
                body.append(f"- ✅ 🟢 {lane}: {detail}")
            elif state == "waiting":
                body.append(f"- ✅ ⚪ {lane}: {detail}")
            else:
                body.append(f"- 🚨 🟡 {lane}: {detail}＝レーンが止まっている可能性")
                bad.append((f"{lane} 停止の疑い", "warn"))
        except Exception as e:
            body.append(f"- 🚨 ⚪ {lane}: 台帳の鮮度確認に失敗: {e}")

    body.append("")
    body.append("### ⑥ 事前登録した仮説がトラッカーに実在するか（登録漏れ＝台帳が嘘をつく壊れ方）")
    try:
        total, missing, pending = check_tracker_registration(owner, repo, token)
        if pending:
            body.append(f"- ⚪ 反映待ち {len(pending)} 件（登録日が今日か昨日＝翌朝の研究日誌 routine の update で入る）: "
                        + ", ".join(pending))
        if missing:
            body.append(f"- 🚨 🟡 宣言 {total} 件のうち **{len(missing)} 件が tracker に不在**"
                        f"（id も filter も無い＝重複スキップではない登録漏れ）: " + ", ".join(missing)
                        + "。`signal_lab_tracker.py` の SEED に足しただけになっていないか確認する"
                          "（SEEDはトラッカー未作成時にしか使われない＝2026-07-27 の実バグ）")
            bad.append(("トラッカー登録漏れ", "warn"))
        elif not pending:
            body.append(f"- ✅ 🟢 宣言 {total} 件すべてが tracker に実在（または filter 重複で正常スキップ）")
    except Exception as e:
        # ③④⑤と同じ方針: API/import の一時エラー自体では Issue を立てない（記録のみ）
        body.append(f"- 🚨 ⚪ トラッカー登録の突合失敗: {e}")

    body.append("")
    body.append("### ⑥b 自動で出た合格の数え直し待ち（🆕 2026-11-27 検算の関門）")
    try:
        import recheck_status as RS

        def _get(path):
            try:
                return json.loads(api_raw(f"https://api.github.com/repos/{owner}/{repo}/contents/{path}", token))
            except Exception:
                return None
        tracker = _get(TRACKER_JSON_PATH)
        screens = [x for x in (_get("m6-screen.json"), _get("m7-screen.json")) if x]
        today_s = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
        level, note, _ids = eval_recheck_waiting(tracker, _get("recheck/records.json") or {}, screens, today_s, RS.GO_LIVE)
        if level == "new":
            body.append(f"- 🔍 🟡 {note}")
            bad.append(("数え直し待ち", "warn"))
        elif level == "waiting":
            body.append(f"- ⚪ {note}")
        else:
            body.append(f"- ✅ 🟢 {note}")
    except Exception as e:
        body.append(f"- ⚪ 数え直し待ちの確かめ失敗: {e}")

    body.append("")
    body.append("### ⑦ ティッカー用フィードの停止検知（①はworkflow成否しか見ない死角＝ソース単位で見る）")
    try:
        import build_news_ticker as B
        data = json.loads(api_raw(
            f"https://api.github.com/repos/{owner}/{repo}/contents/{TICKER_JSON_PATH}", token))
        fh = data.get("feed_health")
        if fh is None:
            body.append("- ⚪ feed_health が未生成（旧版JSON＝次回の毎時実行から記録開始）")
        else:
            stale, pending, watched = eval_ticker_feed_health(B.FEEDS, fh, now)
            if stale:
                det = ", ".join(f"{n}（{a:.0f}日無音/閾値{d}日）" for n, a, d in stale)
                body.append(f"- 🚨 🟡 記事が途絶えたフィード {len(stale)}/{watched} 本: {det}。"
                            f"URL変更/RSS廃止を疑い、実測プローブ→FEEDS を削除/差し替え"
                            f"（8/1 Bloomberg・8/6 プローブと同じ手順）")
                bad.append(("tickerフィード停止", "warn"))
            else:
                note = f"（観測開始前 {len(pending)} 本）" if pending else ""
                body.append(f"- ✅ 🟢 監視対象 {watched} 本すべて閾値内{note}")
    except Exception as e:
        # ③〜⑥と同じ方針: API/import の一時エラー自体では Issue を立てない（記録のみ）
        body.append(f"- 🚨 ⚪ フィード鮮度の確認失敗: {e}")

    body.append("")
    body.append("### ⑧ エスカレの滞留（走ったが人間待ちで止まっている＝①②③⑤の死角）")
    try:
        stale, flags, unresolved, unparsed = check_escalation_backlog(owner, repo, token, now)
        if unparsed:
            # 🚨 2026-09-17 追加: 対象を取り出せない🚩は**必ず鳴らす**。ここを黙って捨てたせいで
            #    「0件＝問題なし」に見えていたのが今回の見落としの正体。書式が次に変わっても
            #    静かにならないよう、解析不能そのものを異常として扱う。
            det = ", ".join(f"{d}「{t}」" for d, t in unparsed[:5])
            body.append(f"- 🚨 🟡 対象を特定できない 🚩 が {len(unparsed)} 件: {det}。"
                        f"{REVIEW_PATH} の見出し書式が変わった可能性が高い。"
                        f"extract_target() に書式を1つ足して tests/test_escalation_parsing.py を更新すること")
            bad.append(("エスカレ見出しの解析不能", "warn"))
        if stale:
            det = ", ".join(f"{t}（{d}・{a}日放置）" for t, d, a in stale)
            body.append(f"- 🚨 🟡 未対応の 🚩 が {len(stale)} 件（{ESCALATION_STALE_DAYS}日以上）: {det}。"
                        f"{REVIEW_PATH} の該当節に修正指示が具体値まで書かれている。"
                        f"⚠️ signal-lab を後日直すときは **必ず基準時刻を凍結する**："
                        f"`python signal_lab_verify.py <draft> <claims> --asof <生成時刻ISO8601>`"
                        f"（claims.json に \"asof\" があればそちらが優先）。"
                        f"凍結しないとライブログが進んだぶん k/n がずれ、正しい下書きでも RED になる"
                        f"（2026-08-11 に #065 が 0/6 → 凍結して 6/6 緑を実測）。"
                        f"asof は記事の公開日と同じJST日付でなければ RED＝都合のよい断面は選べない")
            bad.append(("エスカレ滞留", "warn"))
        else:
            body.append(f"- ✅ 🟢 未対応の 🚩 は {unresolved} 件"
                        f"（いずれも{ESCALATION_STALE_DAYS}日未満・🚩通算{flags}件）")
        # ⚠️ 🚩通算が 0 件は「平和」ではなく「読めていない」疑い（REVIEW.md には必ず過去の🚩がある）。
        if flags == 0:
            body.append(f"- 🚨 🟡 {REVIEW_PATH} から 🚩 を1件も読み取れなかった"
                        f"（過去の🚩は消えないので 0 件は解析漏れを疑う）")
            bad.append(("エスカレ🚩の読み取り0件", "warn"))
    except Exception as e:
        body.append(f"- 🚨 ⚪ エスカレ滞留の確認失敗: {e}")

    body.append("")
    body.append("### ⑨ Gmailアプリパスワードの死活（メール全レーンの共通の急所）")
    ok, note = check_smtp_auth()
    if ok is None:
        body.append(f"- ⚪ {note}")
    elif ok:
        body.append(f"- ✅ 🟢 {note}")
    else:
        body.append(f"- 🚨 🔴 {note}")
        bad.append(("Gmail認証失効", "critical"))

    body.append("")
    body.append("### ⑩ 市場健康度の履歴（系列別の取得停止）")
    try:
        import build_health_history as BHH
        data = json.loads(api_raw(
            f"https://api.github.com/repos/{owner}/{repo}/contents/market-health-history.json", token))
        stale, pending, watched, overdue = BHH.eval_series_health(
            data.get("health") or {}, now)
        if stale:
            det = ", ".join(f"{n}（{a}日取得なし/閾値{d}日）" for n, a, d in stale)
            body.append(f"- 🚨 🟡 取得が止まっている系列 {len(stale)}/{watched}: {det}。"
                        f"build_health_history.py の該当 fetch を実測プローブし、"
                        f"URL変更なら差し替え・恒久停止なら系列を落とす。"
                        f"⚠️ **代替の別指標を同じ名前で入れない**"
                        f"（発表元ごとに区分が違う＝2026-08-19 に CNN と alternative.me で実測）")
            bad.append(("健康度履歴の停止", "warn"))
        # 「観測開始前」は新設初日を赤くしないための猶予。猶予を過ぎても一度も取れて
        # いない系列は、放っておくと永久に🟢のまま隠れる（2026-08-29 に touraku_ratio で
        # 7日間そうなっていた＝実害）。ここで別枠にして必ず自己申告させる。
        if overdue:
            parts = []
            for n, a, g in overdue:
                meta = BHH.SERIES_META.get(n) or {}
                hint = meta.get("pending_hint")
                parts.append(f"{meta.get('label', n)}（新設から{a}日・猶予{g}日・一度も取得できていない）"
                             + (f"＝{hint}" if hint else ""))
            body.append(f"- 🚨 🟡 一度も取れていない系列 {len(overdue)}/{watched}: "
                        + " / ".join(parts)
                        + "。**ライブは該当指標を「取得不可」表示のまま**＝新設時の設定漏れ"
                          "（APIキー未登録・URL誤り）を先に疑う。恒久停止なら系列ごと落とす")
            bad.append(("健康度履歴の未開始", "warn"))
        # 🆕 2026-12-23 政策金利（BIS）＝止まるとページの金利差の表から数字が消える
        if BHH.fresh_policy(data, now.astimezone(BHH.JST).date()) is None:
            body.append(f"- 🚨 🟡 政策金利（BIS）が取れていない、または{BHH.POLICY_STALE_DAYS}日以上古い。"
                        "ページは「取得できていません」の表示。build_health_history.py の POLICY_URL を確かめる")
            bad.append(("政策金利の停止", "warn"))
        if not stale and not overdue:
            note = f"（観測開始前 {len(pending)} 本）" if pending else ""
            body.append(f"- ✅ 🟢 監視 {watched} 系列すべて閾値内{note}")
    except Exception as e:
        # ③〜⑧と同じ方針: API/import の一時エラー自体では Issue を立てない（記録のみ）
        body.append(f"- 🚨 ⚪ 健康度履歴の確認失敗: {e}")

    body.append("")
    body.append("### ⑪ main の巻き戻し（force-push）")
    try:
        hits = check_force_push(owner, repo, token, now)
        if hits:
            det = ", ".join(f"{h['at']}（{h['actor']}・{h['before']}→{h['after']}・{h['age_h']}h前）"
                            for h in hits)
            body.append(f"- 🚨 🔴 直近{FORCE_PUSH_WINDOW_H}時間に main の force-push が {len(hits)}件: {det}。"
                        f"**消えたコミットは GitHub 側にしばらく残る**＝まず退避する: "
                        f"before の完全SHA に branch を立てる"
                        f"（POST /repos/{owner}/{repo}/git/refs に "
                        f'{{"ref":"refs/heads/rescue-YYYYMMDD","sha":"<before の完全SHA>"}}）。'
                        f"退避後は before を土台に巻き戻り後のコミットを cherry-pick し、"
                        f"`git merge --no-commit -s ours` + `git read-tree -u --reset` で"
                        f"**fast-forward の1コミット**にして push する"
                        f"（force を force で上書きしない＝二重に履歴を壊さない）。"
                        f"⚠️ データ系（signals-log 等）は行数の多い側＝巻き戻り前を採用する。"
                        f"恒久対策は main の ruleset に non_fast_forward を入れること"
                        f"（Settings → Rules → Rulesets → Block force pushes）")
            bad.append(("mainの巻き戻し", "critical"))
        else:
            body.append(f"- ✅ 🟢 直近{FORCE_PUSH_WINDOW_H}時間に main の force-push なし")
    except Exception as e:
        # ③〜⑧と同じ方針: API の一時エラー自体では Issue を立てない（記録のみ）
        body.append(f"- 🚨 ⚪ force-push の確認失敗: {e}")

    body.append("")
    body.append("### ⑫ 日本株ランキング・信用残の鮮度（①はworkflow成否しか見ない死角＝データ側で見る）")
    jp_dates = None
    try:
        rank = json.loads(api_raw(
            f"https://api.github.com/repos/{owner}/{repo}/contents/jp-rankings.json", token))
        jp_dates = fetch_jp_trading_dates()
        settled = expected_list_date(jp_dates, now)          # 夕方に作る一覧＝作る回より前は前の営業日でよい
        asof = rank.get("asof") or ""
        if settled and asof and asof < settled:
            body.append(f"- 🚨 🟡 日本株ランキングが古い: jp-rankings.json の asof={asof} / "
                        f"求める営業日={settled}（上流の確定最終営業日・夕方の作成 {JP_LISTS_READY_JST[0]}:{JP_LISTS_READY_JST[1]:02d} JST より前は前の営業日）。**ライブ hot-assets は前の営業日の"
                        f"順位を出したまま**。build_jp_rankings.py は多数派の営業日しか書かない"
                        f"（2026-08-29 のガード）ので、上流が追いつけば次の回で自動的に直る。"
                        f"2日以上続くなら cron の実行時刻が上流の公開前にずれていないかを見る")
            bad.append(("日本株ランキングの鮮度", "warn"))
        elif settled and asof:
            body.append(f"- ✅ 🟢 asof={asof}（求める営業日と一致）")
        else:
            body.append(f"- ⚪ 判定不能（asof={asof or 'なし'} / 上流={settled or 'なし'}）")
    except Exception as e:
        # ③〜⑧と同じ方針: API/ネットワークの一時エラー自体では Issue を立てない（記録のみ）
        body.append(f"- 🚨 ⚪ 日本株ランキングの鮮度確認に失敗: {e}")
    try:
        mg = json.loads(api_raw(
            f"https://api.github.com/repos/{owner}/{repo}/contents/jp-margin.json", token))
        dates = jp_dates or fetch_jp_trading_dates()
        m_settled = latest_settled_trading_date(dates, now)
        m_asof = mg.get("asof") or ""
        lag = margin_lag_days(m_asof, dates, m_settled)
        if lag is None:
            body.append(f"- ⚪ 信用残: 判定不能（asof={m_asof or 'なし'} / 上流={m_settled or 'なし'}）")
        elif lag > MARGIN_LAG_MAX:
            body.append(f"- 🚨 🟡 信用残が古い: jp-margin.json の asof={m_asof}（確定最終営業日 {m_settled} から"
                        f" {lag} 営業日遅れ・正常は1）。**hot-assets の「信用残ウォッチ」が古い残高を出したまま**。"
                        f"jp-rankings.yml の信用残ステップは失敗しても緑（non-fatal）なので、ログの"
                        f"「Build JP margin balance」を見る。2026-09-28 の実例＝JPX の Excel の形式変更"
                        f"（.xls→.xlsx）で build_jp_margin.py がリンクを見つけられなかった")
            bad.append(("信用残の鮮度", "warn"))
        else:
            body.append(f"- ✅ 🟢 信用残 asof={m_asof}（確定最終営業日から {lag} 営業日遅れ・{MARGIN_LAG_MAX} まで正常）")
    except Exception as e:
        body.append(f"- 🚨 ⚪ 信用残の鮮度確認に失敗: {e}")
    # ⑫c 高値・安値の更新銘柄（jp-highs.json・2026-10-06〜）。ランキングの完了で jp-highs.yml が作る（全銘柄で約15分）。
    #     ①は「走ったか」しか見ないので、ランキングと同じく「上流の確定最終営業日」と突き合わせる（正常なら一致する）
    try:
        hi = json.loads(api_raw(
            f"https://api.github.com/repos/{owner}/{repo}/contents/jp-highs.json", token))
        dates = jp_dates or fetch_jp_trading_dates()
        h_settled = expected_list_date(dates, now)            # ランキングと同じ（夕方に作る一覧）
        h_asof = hi.get("asof") or ""
        if h_settled and h_asof and h_asof < h_settled:
            body.append(f"- 🚨 🟡 高値・安値の更新銘柄が古い: jp-highs.json の asof={h_asof} / 求める営業日={h_settled}。"
                        f"**hot-assets の「高値・安値の更新銘柄」が前の営業日の一覧のまま**。jp-highs.yml（ランキングの完了で起動）の"
                        f"ログ「Build JP new highs and lows」を見る（JPX の一覧が取れない・Yahoo の混雑で取得8割未満など）")
            bad.append(("高値・安値の更新銘柄の鮮度", "warn"))
        elif h_settled and h_asof:
            body.append(f"- ✅ 🟢 高値・安値の更新銘柄 asof={h_asof}（求める営業日と一致）")
        else:
            body.append(f"- ⚪ 高値・安値の更新銘柄: 判定不能（asof={h_asof or 'なし'} / 上流={h_settled or 'なし'}）")
        # 🆕 2026-10-09 J44 高値更新の台帳（highs_ledger.py が jp-highs と同じ回に書く）＝一覧より古ければ台帳だけ止まっている
        try:
            led = api_raw(f"https://api.github.com/repos/{owner}/{repo}/contents/highs-ledger.md", token)
            m = re.search(r"ケース [\d,]+件（[\d-]+〜(\d{4}-\d{2}-\d{2})・", led or "")
            l_last = m.group(1) if m else ""
            if h_asof and l_last and l_last < h_asof:
                body.append(f"- 🚨 🟡 高値更新の台帳（J44）が止まっている: 最新のケース {l_last} / jp-highs.json {h_asof}。"
                            f"jp-highs.yml のログで「高値更新の台帳を更新できず」を探す（highs_ledger.py）")
                bad.append(("高値更新の台帳の鮮度", "warn"))
            elif l_last:
                body.append(f"- ✅ 🟢 高値更新の台帳（J44）最新のケース {l_last}")
            else:
                body.append("- ⚪ 高値更新の台帳（J44）: まだ無いか読めない（2026-10-09 夜の初回より前なら正常）")
        except Exception as e:  # noqa: BLE001
            body.append(f"- ⚪ 高値更新の台帳（J44）の確認に失敗: {e}")
    except Exception as e:
        body.append(f"- 🚨 ⚪ 高値・安値の更新銘柄の鮮度確認に失敗: {e}")

    # ⑫d 🆕 2026-12-20 日本株の5分足の保管庫（jp-5m-archive.json＝数だけ。値段は actions/cache）
    try:
        st = json.loads(api_raw(f"https://api.github.com/repos/{owner}/{repo}/contents/jp-5m-archive.json", token))
        dates = jp_dates or fetch_jp_trading_dates()
        settled = latest_settled_trading_date(dates, now, ready=JP_LISTS_READY_JST)
        lag = m5_archive_lag(dates, st.get("last_day"), settled)
        if lag is not None and lag >= M5_ARCHIVE_LAG_MAX:
            body.append(f"- 🚨 🟡 5分足の保管庫が止まっている: 最後の日 {st.get('last_day')}（確定した営業日から {lag} 営業日遅れ）。"
                        f"jp-5m-archive.yml のログを見る（約55営業日止まると古い朝が Yahoo から消えて戻らない）")
            bad.append(("5分足の保管庫の鮮度", "warn"))
        else:
            body.append(f"- ✅ 🟢 5分足の保管庫 {st.get('n_days')}日（{st.get('first_day')}〜{st.get('last_day')}）")
    except Exception as e:  # noqa: BLE001
        body.append(f"- ⚪ 5分足の保管庫の確認に失敗（2026-12-21 の初回より前なら正常）: {e}")

    body.append("")
    body.append("### ⑬ カレンダーの先詰まり（①②はworkflow成否しか見ない死角＝中身で見る）")
    try:
        cal = json.loads(api_raw(
            f"https://api.github.com/repos/{owner}/{repo}/contents/economic-events.json", token))
        ok_cal, n_cal, nearest = judge_calendar_runway(cal.get("events", []), now)
        if ok_cal:
            body.append(f"- ✅ 🟢 今後{FORWARD_DAYS}日に指標 {n_cal} 件（直近: {nearest}）")
        else:
            body.append(
                f"- 🚨 🟡 今後{FORWARD_DAYS}日の経済指標が {n_cal} 件（閾値 {FORWARD_MIN} 以上）"
                f"＝カレンダーが尽きかけている。**シグナルの「🚫 重要指標まで X h」が出なくなる**"
                f"（2026-08 に2か月ゼロで113本のシグナルが無警告だった事故と同じ形）。"
                f"直し方＝generate_market_news.py の年ごとの表 ECONOMIC_EVENTS_<年> に翌月以降を追記し"
                f"（翌年の表が無ければ ECONOMIC_EVENTS_<翌年> = [...] を作る・日付は公式で確かめる）、"
                f"monthly-calendar-reminder.yml を手動実行する（sync_economic_events.py が"
                f"そこから economic-events.json を生成する）。⚠️ economic-events.json を直接"
                f"編集しても次回の生成対象にはならない。市場休場は別枠で自動補充されるので"
                f"**「イベントはある」ように見えても指標はゼロになりうる**")
            bad.append(("経済指標カレンダーの先詰まり", "warn"))
    except Exception as e:
        body.append(f"- 🚨 ⚪ 経済指標カレンダーの確認に失敗: {e}")

    # 決算予定も同じ形で腐る。2026-08-30 実測: build_earnings_calendar.py が
    # **どのワークフローからも呼ばれておらず**、earnings-calendar.json が
    # updated=2026-06-26 のまま（US 9/20件・JP は20件すべて過去日）で
    # calendar.html に描画され続けていた。いまは monthly-calendar-reminder.yml が
    # 毎月呼ぶが、上流（Nasdaq API / yfinance）が黙って空を返せば同じ形になる。
    try:
        ec = json.loads(api_raw(
            f"https://api.github.com/repos/{owner}/{repo}/contents/earnings-calendar.json", token))
        today = now.astimezone(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
        fut_us = [x for x in ec.get("us", []) if x.get("date", "") >= today]
        fut_jp = [x for x in ec.get("jp", []) if x.get("date", "") >= today]
        if not fut_us or not fut_jp:
            body.append(
                f"- 🚨 🟡 決算予定に未来分が無い（米 {len(fut_us)} 件 / 日 {len(fut_jp)} 件・"
                f"updated={ec.get('updated')}）＝calendar.html が過去の決算を出し続ける。"
                f"直し方＝monthly-calendar-reminder.yml を手動実行"
                f"（build_earnings_calendar.py が Nasdaq API と yfinance の2系統で取る）。"
                f"両方0なら上流の障害、片方だけなら該当国のソースを疑う")
            bad.append(("決算予定の先詰まり", "warn"))
        else:
            body.append(f"- ✅ 🟢 決算予定の未来分: 米 {len(fut_us)} 件 / 日 {len(fut_jp)} 件"
                        f"（updated={ec.get('updated')}）")
    except Exception as e:
        body.append(f"- 🚨 ⚪ 決算予定の確認に失敗: {e}")

    body.append("")

    body.append("### ⑭ ワークフロー連鎖が効いているか（書いたつもりの繋ぎが黙って死ぬ）")
    for label, wf, max_days, since, event in CHAIN_WATCH:
        try:
            st, msg = check_chain(owner, repo, token, wf, max_days, since, now, event)
        except Exception as e:
            body.append(f"- ⚪ {label}: 判定不可（{type(e).__name__}）")
            continue
        if st == "ok":
            body.append(f"- ✅ 🟢 {label}: {msg}")
        elif st == "waiting":
            body.append(f"- ⚪ {label}: {msg}")
        else:
            body.append(f"- 🚨 🟡 {label}: {msg}")
            bad.append((f"{label} の連鎖", "warn"))
    # 🆕 2026-12-03 起動しても送れていない日（実行は「成功」に見える死角）
    try:
        st, msg = check_digest_sent(owner, repo, token, now)
        if st == "ok":
            body.append(f"- ✅ 🟢 朝の戦術メモの送信: {msg}")
        elif st == "waiting":
            body.append(f"- ⚪ 朝の戦術メモの送信: {msg}")
        else:
            body.append(f"- 🚨 🟡 朝の戦術メモの送信: {msg}")
            bad.append(("朝の戦術メモが送られていない", "warn"))
    except Exception as e:
        body.append(f"- ⚪ 朝の戦術メモの送信: 判定不可（{type(e).__name__}）")
    body.append("")

    body.append("### ⑮ 作業ブランチへの置き去り（routine の成果が main に届いていない＝①②は「実行は成功」に見える死角）")
    try:
        hits = check_stranded(owner, repo, token, now)
        if hits:
            for name, date, msg in hits[:10]:
                body.append(f"- 🚨 🟡 `{name}` にだけある（{age_hours(date, now):.1f}h前）: {msg}"
                            f"＝main に届いていない。予約の指示の push 先が `HEAD:main` か確かめる")
            bad.append((f"routine の成果が作業ブランチに{len(hits)}件", "warn"))
        else:
            body.append(f"- ✅ 🟢 直近{STRANDED_WINDOW_H}hに作業ブランチへ置き去りの routine コミットなし")
    except Exception as e:
        # ③④と同じ方針: API一時エラー自体では Issue を立てない（記録のみ）
        body.append(f"- 🚨 ⚪ 作業ブランチの確認失敗: {e}")
    body.append("")

    body.append("### ⑯ Gemini の出力が空か（ジョブは成功・AI の欄だけ空＝①は「走ったか」しか見ない死角）")
    gem_bad = 0
    for label, path, judge in (
        ("YouTube 要約", "youtube-summary-data.json", lambda d: eval_youtube_summary(d, now)),
        ("政治発言の日本語化", "political-feed.json", eval_political_translation),
    ):
        try:
            ok, note = judge(json.loads(api_raw(
                f"https://api.github.com/repos/{owner}/{repo}/contents/{path}", token)))
        except Exception as e:
            # ③〜⑮と同じ方針: API の一時エラー自体では Issue を立てない（記録のみ）
            body.append(f"- 🚨 ⚪ {label}の確認に失敗: {e}")
            continue
        if ok:
            body.append(f"- ✅ 🟢 {label}: {note}")
        else:
            gem_bad += 1
            body.append(f"- 🚨 🟡 {label}: {note}")
            bad.append((f"{label}（Gemini）", "warn"))
    if gem_bad == 2:
        body.append("- 🔑 両方とも空＝個々のスクリプトではなく **Gemini API そのもの**（前払いクレジット切れ・キーの失効）を疑う。"
                    "ジョブのログで `prepayment credits are depleted` を探し、AI Studio（https://ai.studio/projects）で残高を確かめる。"
                    "テクニカルアラートの AI 解説・敗因/勝因分析・index の AI 判断・週次/月次の AI 欄も同時に止まっている")
    elif gem_bad:
        body.append("- 🔑 片方だけ＝そのスクリプトの使うモデルを疑う（ログの `404 ... no longer available` は提供終了。"
                    "https://ai.google.dev/gemini-api/docs/deprecations で後継を確かめる）")
    body.append("")

    serious =[l for l, s in bad if s in ("critical", "warn")]
    if bad:
        body.insert(1, f"## 🚨 {len(bad)}件に異常: " + " / ".join(l for l, _ in bad) + "\n")
    else:
        body.insert(1, "## ✅ すべての自動化が正常稼働\n")
    out = "\n".join(body)
    print(out)
    with open(os.path.join(ROOT, "automation_health_report.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(out)
    sys.exit(1 if serious else 0)


if __name__ == "__main__":
    main()
