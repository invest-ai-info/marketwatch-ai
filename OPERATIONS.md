# 運用の詳しい記録（OPERATIONS.md）

2026-10-08 に CLAUDE.md から「SYNC_FILES の禁忌」と「保守ツール / 運用CLI」の2節をそのまま移した（CLAUDE.md が上限 32KB を大きく超え、すべてのセッションと予約の頭に読み込まれて、10/8 朝の signal-lab-daily が文脈あふれで止まったため）。CLAUDE.md には要点だけを残している。ここを直したら、CLAUDE.md の要点と食い違わないかも見る。

## 🔄 SYNC_FILES の禁忌（重要・事故防止）

### ⚠️ 絶対に SYNC_FILES に含めないファイル

- 🆕 **`research/` 配下は丸ごとローカル専用**（2026-07-31・非公開研究）: `check_sync_forbidden` が**ディレクトリ単位**で error 停止＝**個別登録は不要**（経緯は SESSION_HANDOFF 同日節）
- **HTML 6 コアページ**: `index.html` / `calendar.html` / `charts.html` / `vix.html` / `market-health.html` / `hot-assets.html`
- **SEO 自動生成（2026-06-01 追加）**: `sitemap.xml`（`generate_market_news.py` の `build_sitemap_xml` が**全 guide-*.html を自動収集**して再生成、update-market-news が commit）。ローカルから push すると再生成版を一時的に巻き戻すため禁止。**記事追加時の手動 sitemap 編集も不要になった**（自動で全記事が載る）
- **workflow 管理ファイル**: `signals-log.json` / `technical-alerts-history*.json` / `track-record.html`
- **political 系**: `political-feed.html` / `political-feed.json`
- **YouTube 系**: `youtube-summary.html` / `youtube-summary-data.json`
- **ファンダ・ブリーフィング**: `fundamental-context.json`（予約エージェント routine `fundamental-briefing` が 1日2回 GitHub 側で生成・コミット。`generate_technical_alerts.py` と `generate_market_news.py` が読む。ローカルから push すると routine の最新版を巻き戻すため禁止）。🆕 2026-10-08 夜 朝のメール（`morning_brief.py`）は任意の欄 `currencies`（6通貨の強い/弱い傾向）・`asia_watch`（中国・豪州の気になるニュース）があれば出す＝10/8 22:05 にオーナーが予約の指示に足した。🆕 同日夜 **ロンドン前（平日 13:30〜15:00・遅れ〜16:00）／NY前（18:30〜20:00・遅れ〜21:00）の確認メール＝`session-brief.yml`（`session_brief.py`）**：「まもなく」メールと同じ5本の完了に相乗り＋cron 保険・1日1時間帯1通（actions/cache の印）・中身＝今夜の指標と発表直後の倍率・通貨の強弱（24時間／今日の東京時間・欧州時間／約5日）・AIの通貨ごとの見立て・英欧／米国の見出し（`asia_news.py --set`）・点検表の決まりと研究の注意（`NOTES`＝結果が変わったら直す）。🆕 2026-10-09 **3通（朝・まもなく・ロンドン前／NY前）は文字＋色付き HTML の2本立て＝`mail_html.py`**（オーナー「見づらいので色を…銘柄コードを青、銘柄名を水色」。文字の本文はそのまま・HTML は見た目だけ＝本文の形を変えたら `tests/test_mail_html.py` も回す・Gmail の約102KB の切れ目に注意）。同日 朝のメールの一番上に**「今日の要点」**（`morning_brief.summary_section`＝下の各欄から数字を拾うだけ）・日本株の C と B候補は**1つの一覧**（`jp_markers.merged`＝それぞれ上位15の和〔同日夜 25→15〕・同じ銘柄は1回）。同日夜 **東証の休み（平日の祝日・年末年始）は日本株の欄を出さない**（`morning_brief.tse_closed`＝economic-events.json の日本市場休場〔country JP〕＋土日・12/31〜1/3。休場の一覧は東証が2028年まで（同日夜に足した・春分と秋分は2027年2月の官報で確かめる））・研究から分かっていることは週の最初の取引日だけ（`week_first_session`）・連休明けも前の取引日の一覧なら使う（`jp_markers.fresh`）。中身の確認は `morning-mail-preview.yml` の kind=london／ny・色付きの見た目は成果物 mail-preview（API で作った予約はエージェントから書き換えられない＝指示を変えるときはオーナーが https://claude.ai/code/routines/trig_01M7uY1H8uR6tEwF1CJ7jXzV で）
- **週次ゾーン系**: `weekly-levels.json`（Actions `weekly-levels.yml` が**土曜 10:17 JST（＋土曜昼・日曜朝の保険）**に `compute_levels.py` で生成。2026-10-04 に日曜17時から前倒し＝実行が毎週21〜23時台にずれ込み、日曜夕方の routine 2本に間に合わず週次戦略が4週連続 verified=false だった）/ `weekly-zone-plan.md`（予約エージェント routine `weekly-zone-plan` が日曜 20:00 JST に生成、`weekly-zone-email.yml` がメール配信元として読む）。**どちらも GitHub 側で生成・コミットされるため、ローカルから push すると最新版を巻き戻す（fundamental-context.json と同じ事故）**
- **内部メモ系（2026-05-31・非公開・GitHub側生成）**: `article-ideas.md`(routine `article-idea-scout`,毎日07:30・記事ネタ)／`daily-preview.md`(`daily-market-preview`,21:00・翌日指標)／`political-digest.md`(`political-digest`,22:00・政治要約)／`compliance-scan.md`(`compliance-patrol`,日曜09:00・法務巡回)。**4件とも routine が main へコミット＝ローカルから push 禁止**
- **週次戦略コンテキスト（2026-06-01）**: `weekly-strategy-context.json`（routine `weekly-strategy-brief` `trig_01StownkcHrYyRbMMpVxVy2Z`、日曜 18:30 JST＝多エージェント起案→検証エージェントが全数値を weekly-levels.json と照合＋compliance→`verified:true/false` 付き生成）。`auto_weekly_strategy.py` が **verified=trueのみ**読んで週次戦略記事を描画（無ければプレースホルダ）。**routine が main へコミット＝push 禁止**
- **QAレポート（2026-06-01 追加）**: `site-qa-report.md`（routine `site-qa-lint` `trig_01Ph7pZ1WpjL8mZn7gXj5TEm`、土曜 10:00 JST。`check_site_consistency.py` を実行した整合性チェック結果）。**routine が main へ生成・コミットするため、ローカルから push 禁止**
- **指標結果速報（2026-06-05 追加）**: `indicator-result.json`（routine が重要指標の発表後に WebSearch で実数値・市場反応を生成・コミット。`generate_market_news.py` の `build_indicator_preview_banner` が読み、トップの注目指標バナーを「プレビュー→結果速報」に刷り替える）。**routine が GitHub 側で生成・コミットするため、ローカルから push 禁止**（SYNC_FILES に入れない）
- **パニック反発スキャン（2026-06-03 追加）**: `panic-scan.md`（GitHub Actions `panic-scan.yml`、毎日 7:27 JST。`panic_bounce_scan.py` が非FX9資産の「投げ売り＝反発候補」を出力）。**Actions が GitHub 側で生成・コミットするため、ローカルから push 禁止**（ローカル実行時に同名ファイルができるが SYNC_FILES に入れない）。前向き検証データ蓄積用の非公開メモ
- **記事下書き＋完全自動公開（2026-06-06 下書き／07-05 無人公開化）**: `drafts/draft-*.html` / `drafts/REVIEW.md`（routine `autodraft-article` `trig_01VpreEMybEJCmFiU5TS7Vet`、毎日 05:30 JST が心理＆リスク管理シリーズ下書きを生成）＋公開routine `autodraft-publish`（毎日 08:40 JST が最古の未公開下書きを仕上げ公開）。**routine が GitHub 側で生成＝SYNC_FILES に入れない**（下書きは `noindex,nofollow`＋robots.txt `/drafts/` Disallow＝**2026-08-01 にようやく実装**。それ以前は robots.txt に Disallow が無く 78本が実際にクロール可能だった＝下記「robots.txt の Disallow」節）。公開ゲート＝`check_guide_draft.py`（固定・編集禁止＝noindex/kinsho-v1/ナビ10/TODO/売買推奨NG/SVGはみ出し）exit0 → Opusコンプラ+品質(QUALITY_RUBRIC)白（🟡軽微はOpus修正→再ゲート→独立Opus確認）→ publish_article.py＋push。🔴黒/要協議/赤は REVIEW.md に🚩エスカレ。**例外＝`AUTODRAFT_GUIDE.md`／`AUTOPUBLISH_GUIDE.md`／`BOOKWATCH_GUIDE.md`は人間編集＝SYNC入り**。手順書=`drafts/AUTOPUBLISH_GUIDE.md`
- **研究アイデア受信箱（2026-07-07）**: `drafts/idea-inbox.md`（routine `idea-scout-weekly`、毎週日曜 14:00 JST＝WebSearchで検証可能な新手法・論文を最大3件・事前登録形式で**追記のみ**・重複回避は `drafts/idea-tested-slugs.txt`(SYNC入り)と照合）。**routine が GitHub側で追記＝SYNC外**（登録済・照合basename）。ローカル進化ループ（`mw evolve`／`research/DOCTRINE.md`）の①INTAKE
- **投資本 新刊ウォッチ（2026-07-05）**: `guide-new-books.html`（routine `book-watch-weekly`、毎週土曜 11:00 JST＝WebSearchで直近30日の投資系新刊を2ソース照合→中立紹介を最新40冊まで積み上げ）。**routine が GitHub側で更新＝SYNC外**（check_site_consistency の SYNC_FORBIDDEN 登録済）。手順書=`drafts/BOOKWATCH_GUIDE.md`（SYNC入り）
- **週次トレード自己レビュー（2026-06-06）**: `my-trade-review.md`（routine `weekly-trade-review` `trig_01LgSjdK2is5m6oP7ta1mh7z`、毎週土曜 12:00 JST が `my-trades.json` を分析＝敗因/遵守度/改善点の非公開メモ）。**GitHub側生成＝SYNC外**。読む対象＝`my-trades.json`／`MY_TRADING_RULES.md`(発注前チェックリスト・SYNC入り)／`economic-events.json`。本人の自己点検
- **シグナル研究日誌・日次研究会＋自動公開（2026-06-11 / 06-13 自動公開化）**: `signal-lab-ledger.md`（台帳）/ `drafts/draft-signal-lab-*.html` / `drafts/labnotes/lab-*-analysis.md` / `drafts/labnotes/lab-*-claims.json`（routine `signal-lab-daily` `trig_01V4A37Xow1vx2QAAvYwzR57`、毎朝 06:10 JST＝NY引け後。投資3視点で勝率改善仮説を**1日1本だけ**signals-logで反実仮想検証→下書き＋labnotes＋claims.json＋台帳を生成）。**routine が GitHub 側で生成＝SYNC_FILES に入れない**。自動公開ゲート＝①`signal_lab_verify.py`（**SYNC入りの固定コード＝独立オラクル・routine/agentは編集禁止・実行前に `git checkout` で確定版へ**。claims.jsonの全k/nをsignals-logから独立再計算して突合＝捏造不可＋『30秒まとめ』%完全性＋SVG＋**未対応フィルタキーは即赤**）exit0 → ②Opusコンプラ白なら自動公開（🟡軽微はOpus自己修正[表現軟化・免責のみ・数値/SVG不変]→数値再検証→別の独立Opusが白確認／🔴黒・要協議・検証赤・未対応次元は REVIEW.md に🚩エスカレ）。filterキー＝ticker/group/direction/trend/tf/signal/signals_all(コンボ=全シグナル同時発火・2026-07-19)/reversal_long/blocked/tier/env(環境警戒A-D・2026-07-19)/regime(RISK_ON等・2026-07-19)/rsi_band・ma_pos・macd_side(指標ステート・2026-07-20)/news(注目度0/1-2/3+・Q24・2026-07-23)/regime4(Q34・2026-07-27)/fired_before・fired_from(IS/FWD期間分離・2026-08-12＝IS/FWD比較記事は期間をclaimsで宣言必須。詳細はSIGNAL_LAB_SOP)/family・adx_band・vix_band・asset_class(環境の相性ラボ regime_lab.py の候補の前向き追跡用・2026-09-26・エンジンのメール照合には未対応)/fbias(ファンダの見立てとシグナルの向き＝aligned/mismatch・signal_env_profile.py の「傾向あり」の前向き追跡用・2026-09-26・メール照合には未対応)/cs_align(通貨の強弱とシグナルの向き＝aligned/against・FX本100冊の候補の前向き追跡用・2026-09-28以降の発火のみ・2026-09-27・メール照合には未対応)。groupには拡張ユニバース5キーあり(metal_x/energy_x/rates/crypto_x/index_x=1d拡張8銘柄・Q23・2026-07-23＝既存groupと非重複・トラッカーは拡張group仮説のみ凍結迂回)。⚠️`--category`＝「AIシグナル研究日誌」(絵文字なし・🧪は--emoji)。記事番号は台帳管理。**エンジン・発火条件・固定オラクルには絶対触れない。人間の役割＝エスカレ回のレビューのみ**
- **X(SNS)投稿ドラフト（2026-06-13）**: `drafts/sns/<YYYY-MM-DD>.md`（routine `sns-post-daily` `trig_01VkDY4djA8WAAZavhgu3j4M`、毎日 07:00/19:00 JST＝cron `0 10,22 * * *` UTC・JST時刻で朝/晩出し分け。@rx009898 が手動コピペするX投稿文を生成。価格=Yahoo／地合い=fundamental-context.json／イベント=economic-events.json・280字以内・免責短縮版）。**GitHub側生成＝SYNC外**。⚠️X API自動投稿はしない（無料枠2026-02廃止＝コピペ専用）。`/drafts/` は robots.txt Disallow 済（2026-08-01〜。下記「robots.txt の Disallow」節）
- **シリーズ自動公開レーン（1日1本・キュー駆動。2026-08-31 に一覧化）**: 手順書＋題材キューは **SYNC入り（人が編集）**、台帳と記事は **GitHub側生成**。
  - ~~`proverb-daily-auto`~~ ＝投資格言。**2026-09-05 に #50「全48回 総目次」で完結し、routine は削除済み**（2026-09-10 に `list_triggers` で不在を確認）。手順書 `drafts/PROVERB_GUIDE.md`／台帳 `drafts/proverb/PROVERB_LEDGER.md`／記事 `guide-proverb-*.html` は**残す**が、**`check_automation_health.py` の `QUEUE_LANES` からは外した**（2026-09-17＝畳んだレーンを見張ると毎朝必ず赤くなり番人の信用が落ちる。**レーンを足したら登録・畳んだら解除**が対の手順）（48本は公開中・前後ナビの並びにも使う）。📌 和の相場格言は44本でほぼ汲み尽くし、2度の枯渇を経て総集編で締めた＝**キュー駆動のレーンは「畳み方」を先に決めておく**という前例
  - `tse-daily-auto` `trig_01HbSi32JHhWEhoUK2erQhJr`（毎日 11:37 JST・model=claude-sonnet-5。**2026-08-31 新設＝格言の後継**）＝東証のしくみ。手順書 `drafts/TSE_GUIDE.md`（題材18件）／台帳 `drafts/tse/TSE_LEDGER.md`／記事 `guide-tse-*.html`。🚨 **このレーンだけの絶対条件＝制度の数値は一次情報（jpx.co.jp / fsa.go.jp / e-Gov）を実際に開いて確かめ、本文に確認日を書く。届かなければ書かずにエスカレ**
  - 🔁 **`company-daily-auto` `trig_01ERd5oZBggR1LaxF6c2BXw3`（毎日 10:23 JST・エージェント作成＝プロンプトと時刻をエージェントが直せる・2026-10-04 新設）**＝毎朝、**リポジトリ付きの専用セッション `session_0193RuD1wE9JzE6VKK4pMa3U`（「📊 数字で見る企業（毎日の専用セッション）」）を起こす**型（🚨 エージェントが作る「毎回新しいセッション」型のルーティンはリポジトリも add_repo も無く動けない＝2026-10-04 に試験で確認。オーナーの画面操作なしで最後まで動かすためにこの型にした）＝オーナー指示「最低でも1日1本以上…必ず1本以上は上げてください」で週1本→**毎日1本以上**。候補が消えても書かずに終わらず `COMPANY_GUIDE.md` §2-1 の7「代わりの順」で必ず1本（§0 の禁止・中3営業日・一次情報の線は下げない）。作業は origin/main の git worktree（/tmp/co-pub）で行う。候補は `edinet-yuho.json` の `cooled: true`（中3営業日を満たす）が先頭に並ぶ（`build_edinet_yuho.pick_candidates`・旧版は話題の真っ最中の15社だけで10/3に日本株が全滅した）。番人＝LEDGER_WATCH 2日。旧 `company-weekly-auto` `trig_017X6e1WvUm2FBvyegzFkAUh`（毎週土曜 14:23 JST・オーナー作成＝エージェントからは止められない）は、手順書の先頭の指示で**次の起動時に自分を止める**
  - （旧）`company-weekly-auto` `trig_017X6e1WvUm2FBvyegzFkAUh`（**毎週土曜 14:23 JST**・model=claude-sonnet-5。**2026-08-31 新設**）＝数字で見る、話題の企業。手順書 `drafts/COMPANY_GUIDE.md`／台帳 `drafts/company/COMPANY_LEDGER.md`／記事 `guide-company-*.html`。🔑 **このレーンだけキューを持たない**＝題材を機械的に選ぶので**構造的に枯渇しない**（**日本株**＝`jp-rankings.json` で直近14日に gainers/losers/hot へ2回以上／**海外株**＝`earnings-calendar.json` の `us` で決算発表から2営業日〜14日、無ければ直近15〜60日のニュース記事で主役だった海外企業）。**台帳の最新1件と違うほうを毎週の第1候補にして日米を交互に回す**（2026-08-31 オーナー指示「海外の企業も日本株に大きく影響を与えるので記事にしてほしい」）。🆕 **既刊とかぶってもよい——むしろ「続報」にする**（同オーナー指示「前回と今回じゃ状況が違う／むしろあの後どうなったのかも気になる」）＝既刊がある会社は §1⓪「前回の記事のその後」を必須にする。🚨 **⓪で既刊から引くのは事実・数字・公開日だけ**（評価語は引用しない＝いまのゲートで禁じた表現を再生産しないため。「前回の見立てが当たった/外れた」も書かない＝的中率の主張になる）。本レーン内のローテーションだけ90日あける（大きな動きがあれば例外可）。その代わり残量では止まったことを検知できないため、`check_automation_health.py` の **`LEDGER_WATCH`（台帳の最終更新が10日超で警告）**で見張る。🚨 **絶対条件＝①目標株価を書かない ②買い/売り/保有を推奨しない ③割安・割高と断定しない ④将来を予測しない ⑤証券会社名を列挙しない ⑥急騰急落の当日・翌日に書かない**。「将来性」は結論ではなく **上がる材料／下がる材料を対で並べるだけ**（オーナー指示 2026-08-31。重み付けも結論の文も書かない）。⚠️ **ニュースレーンと題材が衝突する**（デイリーニュースも個別銘柄を扱う）ので、直近14日の `guide-news-*.html` と `NEWS_LEDGER.md` を見て同じ会社ならその週は見送る手順を両方の手順書に入れてある
  - 投資詐欺は手順書 `drafts/SCAM_GUIDE.md`／台帳 `drafts/scam/SCAM_LEDGER.md`／記事 `guide-scam-*.html`（2026-08-13 新設・格言の枯渇を受けて発足）
  - 🆕 `entry-daily-auto`（毎日 12:23 JST・2026-09-25 新設）＝エントリー方法の研究。手順書 `drafts/ENTRY_GUIDE.md`（題材26件・SYNC入り）／台帳 `drafts/entry/ENTRY_LEDGER.md`／記事 `guide-entry-*.html`（GitHub側生成＝SYNC外）。**広告なし**（`DENY_PREFIX`）。🚨 論文の数字は実際に見た出典（要旨・公式PDF）からだけ書き、確かめられない数字は書かない。全25回＋総まとめで完結＝完結したら `QUEUE_LANES` から外して routine を止める
  - 🚨 **レーンを増やしたら、必ず `check_automation_health.py` の `QUEUE_LANES` に登録すること。**§⑤は「キュー枯渇による静かな停止」を捕まえる番人なのに、2026-08-31 まで **autodraft の1本しか見ておらず**、投資格言5日連続・投資詐欺7日連続の枯渇を誰も知らないまま放置していた（ルーティン自身は毎日きちんと台帳へ「🚩補充依頼」を書いていた）。🆕 **もう1つ＝guides.html に `data-category="<--category と同じ名前>"` 付きの空の欄とジャンプ欄の1行を先に作る**（無いと publish_article のカテゴリゲートで1本目が止まる。2026-09-26〜）
- **デイリーニュース記事 完全自動公開（2026-06-15→06-17 クラウド化）**: クラウドルーティン **`news-daily-auto`（`trig_01WZ9maArFYwaxyq99KJLJBi`、毎日 17:40 JST＝cron `40 8 * * *` UTC）**が手順書 `drafts/NEWS_DAILY_GUIDE.md` に従い最重要ニュースを「話題性×影響×付加価値」でスコア→**1本だけ**中立整理→**Opus自動公開ゲート（signal-lab方式＝決定論チェック[免責三層/禁止語/銘柄推奨無し/出典2系統]→🟢白は `publish_article.py --category "今日のニュース"`＋push／🟡軽微はOpus自己修正→別Opus確認／🔴黒・要協議・事実未確定はエスカレ）**で公開。公開物＝`guide-news-<YYYY-MM-DD>-<slug>.html`（通常記事）＋`guides.html`「今日のニュース」カード＋`drafts/news/NEWS_LEDGER.md`（GitHub側生成＝SYNC禁忌）。**薄い日は見送り**（合計9/15未満等）。個別銘柄は「買い/売り」と読ませないフラット整理厳守。⚠️旧ローカル `news-daily` は無効化済（二重公開防止でクラウド一本化）。手順書 `NEWS_DAILY_GUIDE.md`＝人編集＝**SYNC入り**・`drafts/news/*`はSYNC外。クラウドroutineは `RemoteTrigger`（list/get/run/create/update）で管理

- **⚡最新ニュース・ライブフィード（2026-07-09／08-06 ソース拡張）**: `news-ticker.json`（Actions `news-ticker.yml`、毎時37分＝`build_news_ticker.py` が固定媒体+公的機関+トピック横断検索（**単一の真実は `FEEDS`**）から最新24件を時刻降順で生成・`feed_health` 付き＝automation-health §⑦ がソース停止を検知。index.html がJSで閲覧時fetch）。**Actions が GitHub側で生成＝ローカルから push 禁止**（SYNC_FORBIDDEN 登録済）

- **話題の企業の有報本文（2026-09-02）**: `edinet-yuho.json`（Actions `edinet-yuho.yml`、平日 19:40 JST＝`build_edinet_yuho.py` が `EDINET_API_KEY` で jp-rankings 由来の候補企業の有報「事業等のリスク」等と主要指標を取得。routine `company-weekly-auto` はこれを読むだけ＝クラウド routine は Secrets を読めないので API を直接叩かない）。**Actions が GitHub側で生成＝ローカルから push 禁止**（SYNC_FORBIDDEN 登録済）
- **研究ラボの出力（2026-09-26）**: `*-lab.json`／`*-lab.md`／`*-forward.json`／`*-forward.md`（一覧は `RESEARCH_LABS.md`）・`signal-env-profile*`・`verified-list.md`・`promotion-list.md`（Actions が生成・**前向きの判定の履歴を持つ**＝古い版で上書きすると積み上げた判定が消える）。**正しい一覧は `check_site_consistency.py` の `SYNC_FORBIDDEN`**（ラボを足したらそこに2つ足す）
- **日本株ランキング（2026-06-20）**: `jp-rankings.json`（Actions `jp-rankings.yml`、夕 16:40/17:10 JST＝クローズ後・朝実行はcron遅延で廃止。`build_jp_rankings.py` が Yahoo価格で値上がり/値下がりトップ20生成→`generate_market_news.py` の `build_jp_rankings_section` が hot-assets 最上段に描画）。🆕 同じジョブの `jp-highs.json`（高値・安値の更新銘柄・日ごとの件数の履歴あり）も同じ扱い。**Actions が GitHub側で生成＝ローカルから push 禁止**。※`jp-stock-info.json`（赤字黒字/名前/業種の静的）と `build_jp_rankings.py` は SYNC入り＝ローカルで `make_jp_stock_info.py` で四半期更新して push

**理由**: これらは cron / 予約エージェントが GitHub 側で生成・push するファイル。ローカルから push すると古いファイルで上書きされ、**ライブページが過去日付に巻き戻る事故**（実例: 2026-04-24）。

HTML を即座に反映したい場合は GitHub Actions の "Run workflow" で手動 trigger。

### SYNC_FILES に含めるもの
- Python スクリプト（`generate_*.py` など）
- GitHub Workflow（`.github/workflows/*.yml`）
- `robots.txt`, 個別 guide-*.html（※`sitemap.xml` は **SYNC禁忌へ移動**＝下記参照。generate_market_news.py が全guideを自動収集して再生成するため、ローカルから push しない）
- `economic-events.json`, `my-trades.json`
- Claude Code 設定（`.claude/agents/*.md`）
- ドキュメント（CLAUDE.md, SESSION_HANDOFF.md, memory/*.md）

### 🤖 robots.txt の Disallow（2026-08-01 実装）

**手で編集しても消える**＝`build_robots_txt()`（`generate_market_news.py`）が毎回の update-market-news で再生成→commit するため。**変更は必ず `build_robots_txt()` に書く**（手動編集が7分で消えた実例＝SESSION_ARCHIVE【2026-08-06 退避】）。

遮断＝`/drafts/`（下書き+REVIEW.md+labnotes/news/proverb/sns）・`/memory/`（投資家プロファイル）・`/*.md$`（routine が増やすので個別列挙しない）。`Allow: /` と併存可（**より具体的な規則が勝つ**）・.md へのサイト内リンク0件・sitemap にも不掲載。

⚠️ **非公開化ではない**＝行儀の良いクローラにしか効かず `raw.githubusercontent.com` 経由の露出（2026-07-26）は塞げない。恒久策＝下書きを public に置かない、は未着手

---


## 🛠️ 保守ツール / 運用CLI（2026-06-01 新設）

**設計思想：ルールが増えても破綻しないよう「人間が手で守る」を「コードが自動で守る」に置き換える。新ルールはチェックを1個足す形で拡張する。**

| ツール | 役割 |
|---|---|
| **`mw.py`**（司令塔CLI） | `python mw.py check / publish / sync / trigger <wf> / status [wf] / routines`。スクリプト名を覚えずに運用できる単一入口 |
| **`check_site_consistency.py`**（リンター） | サイト不変条件を自動検査：**🆕公開保留のはずの記事がルートに残っていないか（カード無し＆noindex無し＝error）**／**🆕連番シリーズの回番号（重複・ファイル名とタイトルの #番号の不一致）**／**🚨SYNC禁忌の混入（巻き戻し事故防止）**／免責 kinsho-v1／10ボタンナビ／SYNC_FILES・sitemap・guidesカード登録／リンク切れ。errorで exit 1。**新ルールはここに検査を追加** |
| **`publish_article.py`** | 記事公開の②〜⑤を1コマンド・冪等（`mw publish` が内部で使用）。🆕**上書きゲート**＝git の HEAD 版と `datePublished` が違えば「公開済み記事を別記事で上書き」と判断して中止（`--allow-overwrite` で解除）。2026-09-06 に #089 が消えた事故の再発防止。🆕**置き場所ゲート**＝直下以外（drafts/ の下書きなど）は中止・上書きゲートは **origin/main とも比べる**（2026-10-04 #115 事故＝下書きのパスを通してゲートが素通り）。点検側は §10（カードの日付＝記事の公開日・drafts/ を指すカード）。🆕**カテゴリゲート**＝入れる欄が決まらなければ書き込む前に中止（旧版は記事一覧の先頭＝計算ツール欄へ黙って入れ、47枚が紛れた。2026-09-26）。点検側は `check_site_consistency` §8 が data-category の欄への紛れ込みを error |
| **`apply_logo.py`** 🆕 | サイトロゴ（案C・favicon+ヘッダーSVG）を全HTML+生成スクリプト9本へ冪等適用（2026-07-04導入済み。ロゴ変更時はSVG定数を編集して `--apply`） |
| **`apply_series_nav.py`** 🆕 | 連続シリーズ記事の末尾に「前の記事／次の記事」ボタンを冪等に敷く（2026-09-05 読者要望）。対象＝signal-lab / proverb / scam / tse / news（2026-09-09 時点 242本）。並び順は記事の `datePublished`（同日はファイル名）＝人が順番を管理しない。ただし **signal-lab だけ `"order": "number"`＝ファイル名の回番号順**（読者は #88→#89→#90 と番号で辿るため。2026-09-06 の上書き公開事故で公開日と番号が食い違った）。**update-market-news.yml が毎回 `--apply` して commit** ＝新記事が出ると「1つ前の記事の“次の記事”」も自動で貼り替わる。⚠️ 手で前後リンクを書かない（必ず腐る）。🆕 **noindex の記事は並びに入れない**（2026-09-17＝🚩エスカレ中の #097 へ #096「次」/#099「前」から到達できた） |
| **`sync_economic_events.py`**（月次同期） | 年ごとの表 `ECONOMIC_EVENTS_<年>`（2026・2027。🆕 2026-11-12＝**表の名前の年がそのまま日付の年**・ある表はぜんぶ読む。次の年は `ECONOMIC_EVENTS_2028 = [...]` を書き足すだけで、カレンダー・見張り3本・`mw check` まで効く。日付は各国の公式で確かめる＝公式が未発表の分は入れない。テスト `tests/test_economic_calendar_year_rollover.py`）→ `economic-events.json` を毎月25日に生成。**警告が鳴るかどうかはここが全て**＝`RULES` に規則が無い指標は生成されず、環境警戒スコアの対象外になる。🚨 **2026-09-17 大改修**: 英・ユーロ・中国・日本の12種を追加（それまで ⚠️未分類が22件あり、BOE は手で足した6月・7月の2件が再生産されず8月以降消えていた＝9/17の無警告の原因）。🚨 **影響銘柄は `AUD_PAIRS`/`JPY_CROSS`/`CN_SET`/`JP_SET` に集約**（中国指標に豪ドルが、日銀に円クロスが入っていなかった実害を受けて。オーナー指示「中国の指標も豪ドル系に効く」）。⚠️ 現地時刻＋tz で書く＝夏時間は zoneinfo に任せ、JST を手計算しない。⚠️ `json_pattern` は緩くしない（`r"日銀"` が日銀短観まで拾い、誤った食い違い警告と二重登録を生んだ）。🆕 **2026-11-14 種類ごとの先詰まり**＝月次メール（`monthly_calendar_reminder.py` の `kind_runway`）が `RULES` の種類ごとに台帳の最後の登録日を見て、**先の登録が無い種類・もうすぐ尽きる種類を「あなたがやること」に1件で出す**（それまでは全体の残り日数しか見ず、米・英・ユーロ圏が先まで入っていれば中国や日本が空でも「対応不要」と出た）。物差し＝まだ登録の無い次の発表が75日より近い（月1回の種類＝最後の登録日まで45日以内／年8回の会合＝29日以内／四半期に1回＝登録が残るうちは鳴らさない）。間隔は `RULES` の `every_days`（書かなければ月1回＝早めに鳴る側）。文面の見本は `python monthly_calendar_reminder.py --no-email`。テスト `tests/test_calendar_kind_runway.py`|
| **`verify_au_calendar.py`** 🆕 | **豪州**の発表日を一次情報と突合（2026-11-12 オーナー決定・豪州の指標をカレンダーに足した同じ日）。豪中銀の会合日程（rba.gov.au・2日間の会合の**2日目**が発表日）と、豪統計局の雇用統計・CPI のページの「Future releases」（abs.gov.au）を読む。落とす条件＝公式に無い日付を載せている／**21日以内の公式の発表が `economic-events.json` に無い**（＝発表の前にカレンダーが黙る。英・ユーロ圏の見張りより厳しくした）／取得・読み取りができない。先の未登録は ℹ️ だけ。時刻は見ていない（RULES の現地時刻＝豪中銀 14:30・豪統計局 11:30）。`verify-calendar.yml` が米・英ユーロ圏と同じステップで回す。テスト＝`tests/test_verify_au_calendar.py`（通信しない）。**年が変わったら** `ECONOMIC_EVENTS_2027` に豪州の行も作る（無いと1月の発表の21日前から Issue が立つ＝それが合図） |
| **`verify_uk_eu_calendar.py`** 🆕 | **英・ユーロ圏**の発表日を一次情報と突合（2026-09-17 オーナー指摘「今日の英指標が載っていない」＝**英中銀の政策金利発表が1件も入っていなかった**。監視18銘柄のGBP/EUR ペアと ^FTSE を直接動かすのに穴だった）。取得先＝英中銀 MPC日程／ECB 理事会日程／ONS 各速報の Next release。🚨 **BOE の表は年を書かない**（「Thursday 5 November」だけ）＝見出しの年を拾う。🚨 **ECB は日付行と説明行が別**＝次行を見て「(Day 2)」だけ採る（2日目が発表日）。⚠️ **ONS が確定公表するのは次回1件だけ**＝先の月を勝手に埋めない。⚠️ **検証するのは日付のみ・時刻は未検証**（JST換算式は economic-events.json の note 側）。⚠️ 未登録の指摘は `HORIZON`（460日）まで＝ECBの2028年分まで毎週鳴らさない |
| **`verify_economic_calendar.py`** 🆕 | 米指標の発表日を**一次情報（BLS 公式スケジュール）と突き合わせる**（2026-09-11 の CPI 日付誤りの恒久対策）。🚨 **曜日ルールは足さない**＝正しい金曜(9/11)を弾いて誤った木曜(9/10)を通してしまう。日付の正しさは推測では決まらない。⚠️ **解析6件未満・今日以降の比較0件も失敗扱い**（「検証できなかった」を「問題なし」と取り違えない）。`verify-calendar.yml` が週1で実行 |
| **`check_plain_japanese.py`** 🆕 | 研究日誌の「やさしい日本語」検査（2026-09-23 オーナー指示「記号をなくし、初心者にもわかる日本語で」）。記号（≤ × →）・N=・R・プログラム用の名前・英字の略語・専門用語・用語の初出説明を見る。**signal-lab-daily が 8-1 の前と 8-4 i のあとに実行**（赤は言葉だけ直して最大5回→だめならエスカレ）。規則は `RULES` が単一の真実・人が読む版は QUALITY_RUBRIC「やさしい日本語」節。⚠️ 表見出しの IS/FWD は日本語つきなら残す（verify の期間取り違え検査の目印）。テスト＝`_test_plain_japanese.py` |
| **`apply_site_frame.py`** 🆕 | サイト共通の枠を冪等に敷く（2026-09-23）。①`<style data-mw-frame>`（ナビ6+5・広告余白）②解説記事のヘッダーを標準形へ（`<h1>`入りの表紙ヘッダーは残す）③ナビを11ボタンへ（置換分は `nav-bar mwf-nav`＝ページ側CSSに依らず同じ見た目）。⚠️ 本文・記事メタ行には触らない |
| **`inject_ads.py`** | A8.net のアフィリエイト広告を記事末へ冪等注入し、**記事ごとの候補から1つをランダム表示**する（`CREATIVES`＝素材の唯一の定義／`POOLS`＝記事→候補。`mw-ads.js` は CREATIVES から自動生成＝直接編集禁止）。🚨 **2026-09-10 に設計上の欠陥を修正**＝旧方式は PC/SP 両方を HTML に置き CSS で隠していたが、ブラウザは `display:none` の `<img>` も読むため**見えていない側の1x1計測gifまで毎回飛び、表示回数が実測で約2倍**になっていた（Chromium 実測）。新方式は選ばれた1つだけを JS で描画＝表示した分だけ計測。JS無効は `<noscript>` で候補の先頭を1つ。**「広告」ラベル必須**（景表法ステマ規制・2023-10-01 施行）。⚠️ **本文に推奨文・煽り文言を足さない**（金商法の誇大広告／投資勧誘に寄せない）。既存＝DMM株・DMM CFD・JFX株式会社（22記事）。移行は `--replace` |
| **routine `site-qa-lint`** | 土曜10:00 JST にリンターを自動実行→`site-qa-report.md` に報告（人が気づく前に検知） |
| **routine `failure-mail-patrol`** 🆕 | 毎朝 08:57 JST（`trig_01BYipEtVEsakf4bSFMe5sEc`・2026-09-28 オーナー依頼「1日1回失敗メールを巡回」）＝**`failure_patrol.py`** で直近26時間の失敗した実行を集め（ワークフロー×ブランチ・そのあと成功したか・失敗した段階・見張り番の🚨行と§④のコミットが PR 経由か）、1件ずつ原因と状態を確かめて報告（通知＝スマホ・メール）。小さく確かな直しだけ PR→検査→マージ（1回2件まで・ゲート不可）。手順書＝`drafts/FAILURE_PATROL_GUIDE.md`（SYNC入り）。🚨 **予約エージェントのリポジトリとコネクタは claude.ai のルーティン編集画面で付ける**（`create_trigger` には項目が無い＝付けないと `api.github.com` でもこのリポジトリは 403。試運転2回で判明し、同日オーナーがリポジトリと Gmail を付けた）。`mcp__github__*` は無いことがある＝`api.github.com` を curl で読む（認証はプロキシが付ける）。**ログは読まない**（2026-09-28 オーナー判断「原因がわかって直せればよい」）＝原因は失敗した段階の名前＋手元で再現（鍵が要る段階は再現せず、そのあと成功したかで判断）。**repo にファイルを書かない** |
| **`auto_pull.py`** 🆕 | **手元の Claude Code の起動時に、手元を GitHub の最新へ自動でそろえる**（2026-09-26・オーナー指示「研究はとても大事なので作って」。手元専用＝クラウドでは何もしない）。GitHub の ZIP を1回取るだけ＝API 不使用。手元で書き換えていないファイルだけ更新／**手元で書き換えたファイルは触らず「手元だけ変更＝送ればよい」「両方で変更＝統合が必要」を見分ける**（判定は前回そろえた版の指紋＝`_auto_pull_state.json`・時刻では決めない。2026-10-09〜 手元の版が前回そろえた版より新しい「GitHub に一度あった版」と同じなら控えを残して最新にする＝送ったあとにクラウドが直した場合。照合だけ API＋raw）／GitHub 側で作るデータ（SYNC禁忌）は控えを残して最新に／`_cloud_ledger.txt` も更新。**触らない**＝`research/`・`_`始まり・`sync_to_github.py`・`mw.py`・`.sync-cache.json`。設定は `python auto_pull.py --install-hook`（`.claude/settings.local.json` の SessionStart）。`--help` は使い方だけ（知らない指定も取り込まずに止まる）。テスト＝`tests/test_auto_pull.py` |
| **`_reconcile.py`** 🆕 | ローカルと本番の差を**向き付き**で出す（ローカル専用・既定dry-run・`--apply`で取り込み・上書き前バックアップ）。このリポジトリは routine が**本番へ直接書く**ので**ローカルは構造的に遅れる**。L(ローカル)/R(本番)/B(`.sync-cache.json` の remote_sha＝前回sync時点) の3shaで「取り込み候補」と「ローカルが新しい」を判別。🚨 **時刻の新しさは正しさではない**ので、取り込む前に本番側のコミットとパッチを見せ、**追加0・削除のみ＝巻き戻しの疑い**に目印を付ける（`--patch` で中身も表示）。⚠️ 記事ミラーの遅行は従来どおり `_pull_mirror.py`（`guide-*.html` のクラウドレーン専用）|
| **`style_diagnosis.py`** 🆕 | **投資スタイル診断**（2026-09-27 オーナー依頼「自分にどんなスタイルが合っているか」）。MT4 の口座履歴（Statement.htm）を読み、保有時間（スキャルピング／デイトレ／スイング／長め）ごとに**費用込み・ロットに左右されない物差し（1日の値動きATRの何倍か）**で数え、**値動きの大きさ・流れの向き・前半後半のどれでもプラスか**まで見て ◯△▽✕？ を出す（判定の決まりは定数に固定）。🚨 **口座履歴は個人の記録＝入力も出力も `research/` の下**（出力は既定で `research/style-diagnosis/`）。`check_site_consistency` が `Statement*.htm` の SYNC 混入を error で止める。手元で `python style_diagnosis.py research/Statement.htm`（値段は Yahoo＝手元から）。テスト＝`tests/test_style_diagnosis.py` |
| **自動売買 AT1〜AT4・LP ドル円5分足の繰り返し** 🆕 | ⏸️ 2026-10-01 夜から保留（手元の EA・タスクは止めてある）。中身・決まり・結果は **`RESEARCH_LABS.md`** の「保留中の自動売買」節（2026-10-08 に CLAUDE.md から移した）。🚨 EA（MQL4/MQL5）は手元の `research/ea/` だけ＝リポジトリに入れない |
| **`_doctrine_check.py`＋`mw evolve`** 🆕 | 投資研究の進化ループの番人（ローカル専用・**固定オラクル扱い＝安易に緩めない**）。`research/DOCTRINE.md`（検証済み知識台帳）の数値を出典と機械突合＋事前登録簿ハッシュ＋仮説キュー状態表示。読み方はDOCTRINE冒頭のプロトコル参照（毎回全文Readしない） |

- **記事公開は `python mw.py publish --file ... --category ... --emoji ... --card-title ... --desc ...`** で ②〜⑤→整合性チェック→sync→workflow起動まで一気通貫（`--dry-run` で確認）。
- **sync 前に `python mw.py check`** を習慣に（特に SYNC禁忌の混入を自動で止められる）。
- 🆕 **手元のセッションは起動時に `[auto_pull]` の行が文脈に入る**（auto_pull.py の結果）。**⚠️「まだ GitHub に送っていないファイル」が出ていたら、ほかの作業の前に片付ける**：「手元だけ変更」→ `mw check` → `mw sync`／「両方で変更」→ `_auto_pull_conflicts/<ファイル>`（GitHub 側の版）と手元の版を統合してから sync（`--force` で押し切らない）。取得に失敗した回は、送る前に `python auto_pull.py` をやり直す
- 🆕 **手元専用の回帰テスト（`_test_*.py`・31本）は週1回まとめて動く**（2026-11-12・`_run_local_tests.py`＝手元専用／予約＝タスク スケジューラ `MarketWatch_LocalTests`・毎週日曜 06:45・PC が切れていたら次に点いたとき）。`_` 始まりは GitHub に無く Actions では動かないので、だれも動かさないと本体を直したときにテストだけ取り残される（11/12 に31本中8本が古くなっていた＝どれも本体は正しかった）。**通らないものがあると ①フォルダに「回帰テスト_要確認.txt」が出る ②起動時に `[local_tests]` の行が文脈に入る**（全部通っていれば何も出ない・10日より長く動いていないときも1行出る）。その行が出ていたら、ほかの作業の前に原因を調べる：本体の意図した変更にテストが追いついていないだけならテストを今の形に合わせる／本体が壊れていれば本体を直す → `python -X utf8 _run_local_tests.py` で確かめる（全部通ると知らせは自動で消える）。落ちたものは1回だけ単独でやり直してから「通らない」に数える。フックの設定＝`.claude/settings.local.json` の SessionStart

---

---

## 🛡️ コードが強制しているルール一覧（2026-10-08 に SESSION_HANDOFF から移した）（"覚える"でなく"コードで強制"）

> 設計思想（CLAUDE.md／auto-memory `feedback_rules_as_code`）＝**人が手で守るルールを、コードが自動で守る形へ**。
> 新ルールは「文書に書いて記憶で守る」より「**チェックを1個足す**」。私が記憶で守るルール数をゼロに近づける。
> 文書が長くなったら、必須ルールはコードへ移して文書から消し、古い履歴はアーカイブする（このスリム化もその一環）。

| 強制しているルール | 受け皿コード（単一の真実） | 効果 |
|---|---|---|
| SYNC禁忌ファイルを誤って push しない | `check_site_consistency.py` の `SYNC_FORBIDDEN`（`mw check`） | 巻き戻し事故を push 前に **error 停止** |
| **ドキュメントの文字でライブが止まるのを防止** 🆕8/5 → 🔁10/12 | `_config.yml` の `exclude`（`"*.md"` を Jekyll に読ませない）＋ `check_site_consistency.py` の `check_liquid_in_markdown` | Jekyll は .md を Liquid として解釈する。手順書に波括弧2連を書いただけで**Pages ビルドが12時間全失敗**（`duration=0` の即失敗・本文は "Page build failed." のみ）。**ライブは古いビルドを配信し続け health-check も緑**＝人力では気づけない。8/5 は `.nojekyll` で Jekyll を丸ごと止めたが、10/12 にそれが**リポジトリの全ファイルを配信していた**（下の行）と分かり、exclude に置き換えた。検査は「Jekyll が .md を読むか」で error/warning を切替 |
| **個人の記録・手順書・コードをサイトで配信しない** 🆕10/12 | `_config.yml` の `exclude` ＋ `check_site_consistency.py` の `check_pages_exclude`（テスト `tests/test_pages_exclude.py`） | `.nojekyll` の間（8/5〜10/12）は `marketwatch-jp.com/my-trades.json`・`/memory/01_profile.md`・`/CLAUDE.md`・全 `.py` が誰でも開けた（robots.txt は検索に載せないだけ）。exclude＝`*.md`・`*.py`・`drafts/`・`tests/`・`yutai-edinet/`・`my-trades.*`。検査が error にするもの＝①`.nojekyll` が戻った ②必須の除外が抜けた ③公開ページが外したファイルへリンクしている（10/12 に研究日誌 #33・#44 の関連記事が下書きを指していた）。⚠️ GitHub 上（リポジトリが公開）からは今も読める＝非公開化はオーナー判断待ち |
| **朝の戦術メモは送れた日だけ「送信済み」の印を置く・不達を知らせる** 🆕12/3 | `.github/workflows/indicator-digest.yml`（時間帯の外の回は最初のジョブで終了・`Mark as sent` は `sent=1` の回だけ）＋`send_indicator_digest.py`（送れたときだけ `sent=1`）＋`check_automation_health.py` の `eval_digest_sent`（cache の `indicator-digest-sent-<日付>` が無い日を Issue 化）。テスト `tests/test_indicator_digest_marker.py` | 12/3 の不達（20時間遅れの cron が 01:13 JST に送らず印だけ置き、06:05 の本番が飛んだ）の再発を防ぐ。routine の push に加えて5本の完了にも相乗り（06:40〜10:00 の予備）＝routine が遅れた・止まった日も届く |
| **週1回のセキュリティ点検** 🆕10/12 | GitHub 側＝`security_watch.py`（`security-watch.yml`・月曜 07:47 JST・要確認のときだけ Gmail）／PC 側＝**自動の点検は置かない**（ノートン任せ・オーナー判断） | GitHub 側＝巻き戻し防止の ruleset（2リポジトリ）・知らない相手の書き込み・共同編集者の追加・直近8日に足された行の秘密の値（Secrets の鍵そのものとも照合）・サイトで個人の記録が開けないか・知らない配信元のスクリプト・ドメインの向き先。⚠️ 公開リポジトリ＝**ログは項目名と件数だけ**（中身はメールだけ・鍵は先頭4文字）。🚨 PC 側の試作（Python から PowerShell を `-EncodedCommand` で呼んでウイルス対策の一覧を読む）は**ノートンの振る舞い検知 IDP.HELU.PSE94 に攻撃と判定され、python.exe の入り口が消えた**（10/12 15:29）＝手元の自動処理で Python から暗号化した PowerShell を呼ばない。PC はオーナーが頼んだときに Claude が読むだけで点検する |
| **CDN のスクリプトに改ざん防止の印** 🆕10/12 | `integrity`（SRI）＋ `crossorigin="anonymous"`・`check_site_consistency.py` の `check_cdn_integrity`（生成スクリプトは error・ページは warning・テスト `tests/test_cdn_integrity.py`） | 値は配信元の公表値と照合して入れる（cdnjs＝`https://api.cdnjs.com/libraries/<名前>/<版>?fields=sri`）。Chart.js 4.4.1・annotation 3.0.1。⚠️ jsdelivr の「元に無い .min.js」（その場で縮めた版）は中身が変わりうる＝印が外れてグラフが消えるので使わない（track-record・generate_stock_chart は 4.4.0 の jsdelivr から cdnjs の 4.4.1 へ） |
| **新記事が旧テンプレ/旧色で公開されるのを防止** 🆕8/5 | `check_guide_draft.py` 検査9（判定は `apply_brand_color` の RULES/TOKENS を流用＝**色の知識を複製しない**） | ①Phase1の役割に旧色が残る ②ブランド色が1つも無い（＝既存と構造が違うテンプレ）の2条件で公開ブロック。`guide-signal-lab-060` はクラウドが**CSS変数式の別テンプレ**で出したため既存ルールが1つも当たらず、60本中1本だけ未適用だった。**誤検知率を全295本で実測＝0本**（真陽性1のみ） |
| **ロゴのラスタ画像が旧色で取り残されるのを防止** 🆕8/5 | `make_favicons.py`（`favicon.svg` を**単一の真実**として Pillow で描き直す。cairosvg 等の依存は足さない） | `apply_logo.py` はHTML内のインラインSVGしか直せず、**favicon-32/192・apple-touch-icon・ico は旧色のまま残る**（SVG対応ブラウザだけ新色という食い違い）。旧SVGで描き起こして現物と照合＝画素の96〜99.6%が一致することを実測してから配色を変えた。⚠️ロゴを変えたら `apply_logo.py --apply` と**両方**回す |
| **コミット連打で Pages のビルド上限を叩かない** 🆕8/5 | `sync_to_github.py --batch`（Git Data API で blob/tree→**1コミット**。テキストは tree に content 直埋め・バイナリのみ blob 化） | Contents API は**1ファイル＝1コミット**なので 257件の sync がビルド連打になる（実測 JST04時台48件/05時台11件/06時台25件・目安は10回/時）。一括なら**内容一致251件は tree 取得1回で通信ゼロ判定**＝往復も激減。staleness ガードと `--force` の意味は逐次版と同一 |
| 公開前に main を取り込む（reconcile） | `publish_article.py` 内蔵 reconcile | ローカル公開での巻き戻しを防止 |
| **ローカルが古い状態での sync 巻き戻し防止** 🆕 | `sync_to_github.py` の staleness ガード（remote_sha baseline 比較） | 前回 sync 後に GitHub 側が更新されたファイルの push を **🚫中止**（意図的なら `--force`） |
| **公開記事が guides.html カードから消えていないか** 🆕 | `check_automation_health.py` §③（`automation-health.yml` 毎朝09:30 JST） | 巻き戻し（local-drift）を **翌朝 Issue で即検知** |
| **同一 workflow の同時実行レース防止** 🆕 | `update-market-news.yml` の `concurrency`（cancel-in-progress: true） | push(on:push)＋手動trigger の二重起動を新しい方に一本化＝失敗run・誤アラートを根絶 |
| kinsho-v1 免責 / 10ボタンナビ / リンク切れ / SYNC_FILES登録 | `check_site_consistency.py`（`mw check`／土曜 `site-qa-lint`） | 不変条件を push 前に検査・exit 1 |
| 研究日誌の数値捏造防止 | `signal_lab_verify.py`（固定オラクル・編集禁止） | claims.json を signals-log から独立再計算して突合 |
| 更新履歴の整列・最新5件 | `generate_market_news.py` の `_history_items` | 手で削らない（日付降順・自動整列） |
| **発注前ルールの遵守を数値監視** 🆕 | `_trade_discipline_check.py`（`mw discipline`・週次 /loop） | 指標持ち越し/指数重ね張り/SL未設定/損切りずらし/JP✕を **EVダメージ順に可視化** |
| **相関ポジ合算リスク2%・実スリッページ** 🆕7/5 | 同上 R6/SLP（フォーム任意3欄=口座残高/リスク額/予定価格の入力分から自動判定） | 同テーマ×同方向の同時保有を横断検出し合算%で2%判定（金銀・FXも対象＝指数限定R3の一般化）。前向き検証の群割当は登録時5ルール固定＝R6は参考枠 |
| **公開日のUTC日付ミス防止** 🆕7/6 | `signal_lab_verify.py` の `date_check()`（再監査は `SIGNAL_LAB_SKIP_DATE_CHECK=1`） | datePublished/公開表記≠JST今日なら**赤=公開ブロック**（#031が7/5付けで公開された事故の再発防止） |
| **似スラッグの重複記事防止** 🆕7/6 | `check_guide_draft.py` 検査7 スラッグ重複検査（トークン集合の同一/包含） | ⑫⑬型の「語順違い/部分一致スラッグの同一主題」自動公開を**RED=人間エスカレ**（82記事総当たりで誤検知ゼロ） |
| **研究台帳の数値転記ミス・改竄・肥大化防止** 🆕7/7 | `_doctrine_check.py`（`mw evolve`・固定オラクル扱い） | DOCTRINEのアンカー**全件**（件数は書かない＝古びる）を出典JSON/mdと突合＋事前登録簿SHA256＋サイズ予算＋§1構造検査で**error停止**。予算は7/31に30/36KBへ改定＝上の(d)節が根拠。⚠️prose は**部分一致**なので、退避時は必ず前後で `_doctrine_check.py` を回す（偽陽性通過の実例あり） |
| **自動生成レーンの投資助言化を防止** 🆕8/1 | **`compliance_gate.py`**＝禁止語の単一の真実（SYNC対象）。**3レーン全部**が import＝`auto_weekly_review`／`generate_monthly_report`／`auto_weekly_strategy`（テスト=**`_test_weekly_review_gate.py` 18件＋`_test_compliance_gate.py` 31件**） | 禁止語に触れた生成文は不採用→次モデル→全滅なら決定論テンプレへ。**LLMの自己申告に頼らずコードで止める**（プロンプト修正だけでは再発する）。⚠️**8/1夕方の追加調査で、同じ穴が月次・週次戦略にも在ると判明**＝weekly-review を直した時点では塞がっていなかった。良性マスク（`BENIGN_PHRASES`＝「注目すべき」等）で週次戦略の誤検知を 1/10→0/10 に実測 |
| **免責(kinsho-v1)の全レーン検査** 🆕8/1 | `check_site_consistency.py` の免責検査を `AUTO_PREFIXES` の `continue` **より前**へ移動 | 除外が SYNC登録/リンク切れの誤検知回避のために置かれ、**巻き添えで免責検査まで飛んでいた**＝免責ゼロ2本を1本も検知できず。免責は生成レーンを問わない共通不変条件。誤検知は実測ゼロ（278本中、未設置は真に2本） |
| **銘柄チャートを記事に埋め込む** 🆕8/1 | `_gen_stock_panel.py`（テスト=**`_test_gen_stock_panel.py` 30件**） | 座標は全て計算（目分量のSVGは必ず破綻）。**10倍超の値動きは自動で対数軸**／軸に負の株価を出さない／x軸右端は必ず最終足／**最終足の出来高が未確定なら描かず注記**（決算日の出来高が中央値の2.9%＝Yahooの未確定値で「急騰は薄商い」と逆の示唆になる事故を防止）／トレンドライン・目標株価・売買示唆は描かない |
| **「登録したが走らない設計」の防止** 🆕7/31 | `_precheck_feasibility.py`（`control`＝同日対照が必要本数取れるか／`dim`＝使う次元が対象ログに在るか。テスト=**`_test_precheck_feasibility.py` 13件**）＋`mw evolve` の次候補に欠落欄を併記 | 必須欄チェックは**欄が埋まっているか**しか見ておらず、**埋めた設計が実行可能かは見ていない**。Q10（19銘柄に `min_ctl=30`＝理論上限18）と Q24（BTログの `news_count` 保有0.0%）を1本ずつ失って追加。⚠️**独立warningは足さず、提案するその場で欠落を出す**＝鳴りっぱなしを1本も増やさない設計 |
| **非公開研究（research/）の公開リポ流出防止** 🆕7/31 | `check_site_consistency.py` 検査1 `check_sync_forbidden`＝**ディレクトリ単位**の規則（テスト=**`_test_sync_research_guard.py` 22件**） | 列挙式は足し忘れが穴になる＝実測で research/ の非アンダースコア .md **13件中 登録済みは2件だけ**（`hypothesis_queue_archive.md`＝非公開仮説の全文147KB すら未登録）。境界は実態と一致（SYNC_FILES に research/ 配下は皆無）＝**誤検知率は全件でテストが毎回実測** |
| **非公開研究ファイルの公開リポ流出防止** 🆕7/7 | `check_site_consistency.py`＝SYNC_FORBIDDEN追加＋**`_`プレフィックス=ローカル専用規約** | DOCTRINE/queue/`_jp_*`等が SYNC_FILES に混入したら**error停止**（REDテスト7ケース済） |
| **公開記事への下書き残骸混入防止** 🆕7/7 | `signal_lab_verify.py` date_check の残骸検査 | 「下書き中」が本文に残っていたら**赤=公開ブロック**（#032実例の再発防止） |
| **休場中の発火を勝率に含めない** 🆕7/11 | エンジン=`generate_technical_alerts.py`週末閉場ガード（土07:00〜月06:00 JST・BTC除外・発火スキップ）＋集計=`is_weekend_closed_fire`（track-record/週次/月次の3本に同一定義複製） | 塩漬けデータ発火（実測214件・勝率33% vs 全体41.6%＝週明けギャップでSL直撃の測定アーティファクト）を源流と集計の両方で遮断。生ログは不変・ページに除外注記あり |
| **ローカル公開の日付事故防止** 🆕7/22 | `publish_article.py` の `check_date_gate`（免除は `--allow-backdate`・テスト=`_test_publish_date_gate.py` 5件） | 公開日≠JST今日なら **🚫 exit 1 で公開停止**（7/15事故の恒久対策・signal-lab date_check と同型） |
| **自動公開レーンの「静かな停止」検知** 🆕7/26 | `check_automation_health.py` §⑤（`automation-health.yml` 毎朝09:30 JST・テスト=`_test_topic_queue.py` 12件） | autodraft の未公開 topic が5件未満で **Issue**。①②は「走ったか」しか見ないのでキュー枯渇による仕様どおりの停止を捕まえられなかった（7/20〜24 に5日連続スキップを誰も検知できなかった実例）|
| **routine の成果が作業ブランチに置き去り・1日2回の回の抜け** 🆕10/18 | `check_automation_health.py` §⑮（`claude/...` にだけある routine の題名のコミット・PR の付いたブランチは除く）＋§②b（`ROUTINE_COUNT_CHECKS`＝ブリーフィングは直近26時間に2回）＋§⑤の「完結の手前」（総まとめ `series-index` が残りにあれば補充を求めず台帳の鮮度で見る）・テスト=`tests/test_health_series_watch.py` 20件 | 予約のセッションは作業ブランチで始まり、そこへ push すると「実行は成功」なのに main に何も届かない。ブリーフィングの 15:00 の回が 10/14〜10/18 に6回、研究日誌 #124（10/12）がこれで消えていた（10/12 は出力の上限と誤診）。鮮度15時間の行は朝の回だけで緑だった |
| **Gemini の出力が空（ジョブは成功・AI の欄だけ空）** 🆕10/24 | `check_automation_health.py` §⑯（`youtube-summary-data.json` の最新の `generated_at` が37時間より古い・0件／`political-feed.json` の直近2回の取り込みがどちらも1件も日本語化されていない＝両方なら Gemini API そのものを疑う）・テスト=`tests/test_health_gemini_output.py` 12件＋提供終了モデルを候補に戻さない `tests/test_gemini_retired_models.py` | AI Studio の前払いクレジットが 10/20 夜に尽き、全スクリプトが失敗を握り潰して AI の欄を空のまま出した＝ワークフローは全部 success のまま4日（YouTube 要約はライブで「合計 0 本」）。補充は AI Studio でしかできない＝見張りは「早く気づく」ため。補充後、止まっていた間の敗因・勝因分析は手動の `retry-ai-analysis.yml`（`evaluate_signal_outcomes.py --retry-failed-ai`）を1回回して直す |
| **配信前の動画を推測で要約しない** 🆕11/15 | `generate_youtube_summary.py` の `not_ready_for_summary`・`summarized_before_ready`＋共通の部品 `gemini_youtube.py`（テスト=`tests/test_youtube_live_and_analyze.py` 17件） | 生配信の予約・配信中は長さ0で、Gemini は中身を見ずに題名から推測した要約を書いていた（11/15 に4件・及川さんの生配信は実際と合わない 1.05〜1.06 の値段まで）。録画ができてから要約・前に長さ0で作った要約は外して作り直す・生配信の公開の時刻は実際に始まった時刻・**要約は画質を下げて読む道を先に使う**（ふつうの画質の道は1時間超の動画で中身と合わない要約を書いた＝及川さんの生配信で「ドル円のロングで利益」・動画では「ドル円は手を出さない方がよい」）・前の道で作った長い動画の要約は窓の中で1回だけ作り直す（`needs_resummary`・`summary_engine`・`lowres_tried`）。**動画1本の分析＝手動の `youtube-analyze.yml`**（`analyze_youtube_video.py`・結果はジョブのまとめと成果物だけ＝サイトに載せない・コミットしない） |
| **事前登録した仮説の「登録漏れ」検知** 🆕7/27 | `check_automation_health.py` §⑥（同 09:30 JST・`check_tracker_registration`） | コード側の宣言（`SEED`＋register定数）と実体（`signal-lab-tracker.json`）を突合し、**idもfilterも不在**なら **Issue**。7/27 に Q35の3件が「SEEDに足しただけ＝一度も登録されず」なのに台帳が「観測開始」と書いていた事故の恒久対策。**filter重複による正常スキップ（`metal_all_1d`等4件）は誤検知しない**ことを実データで確認済み |
| **エスカレした研究日誌が「直せなくなる」のを防止** 🆕8/11 | `signal_lab_verify.py` の **基準時刻凍結**（claims.json の `"asof"` ／ CLI `--asof`。打ち切りは `outcome_resolved_at`＝決済確定時刻。テスト=**`_test_asof_freeze.py` 16件**）。**使い方の正は `SIGLAB_ESCALATION_RECOVERY.md`** | 🚩が付いた回は**後日ライブログが進むと永久にREDで直せなかった**（#065 0/6・#067 は当日夕方に 11/11→2/11）。凍結で **#065 6/6・#067 11/11 に完全再現**を実測。⚠️捏造不可は不変＝数字は実ログとの完全一致が必要で asof は断面を選べるだけ。しかも **asof の日付は記事の公開日と一致必須**。⚠️`fired_at` で切ると誤り |
| **エスカレの滞留検知** 🆕8/11 | `check_automation_health.py` §⑧（`ESCALATION_STALE_DAYS=1`・テスト=**`_test_escalation_backlog.py` 13件**） | 「走ったが人間待ちで止まっている」形は①②③⑤の全部の死角だった＝オーナーが**目視**で気づくまで #065 が2日滞留。解決判定は公開実体（`guide-<target>.html` の有無）。🚩当日は鳴らさない（ゲートが働いた正常系） |
| **やりかけの仮説を増やしすぎない（WIP上限）** 🆕8/11 | `_doctrine_check.py` の `QUEUE_WARN_N/QUEUE_ERR_N`＝**12本で黄信号・16本で error**（`check_queue_wip`・テスト10件。**根拠と閾値の単一ソースは同ファイルの定数コメント**） | 旧・キューのバイト予算(36KB)を置換。要点＝36KBは「1.3KB/本」前提だったが、証拠要件を入れた **7/26以降**のブロックは平均7.8KB／以前は1.6KB＝**厚く書くほど罰せられる**逆向きの予算だった（較正が1日ずれていた）。error は**1本閉じるまで新規登録しない**WIP上限。⚠️`declutter_audit.py` の表からキューを外した（二次側が一次側と食い違う対処を出すため） |
| **事前登録の「空欄のまま登録済み」防止** 🆕7/26 | `_doctrine_check.py` の `REQUIRED_Q_FIELDS`＋`_q_field_gaps`（回帰テスト=**`_test_doctrine_registry.py` 23件**・実キュー31件でE2E確認） | 新Qは 登録日/ルール素案/検証設計/**対照**/主要評価指標/合格基準/**検出力** が埋まるまで **error＝登録簿に載せない**。SHA256は登録"後"の改竄しか見ておらず、テンプレのまま登録される穴があった。既存Qには遡及しない |
| **取り直せないスナップショットの欠測検知** 🆕7/28 | `_doctrine_check.py --agenda`（`mw evolve`）の心拍鮮度＋`_jp_earnings_cal_logger.py` の追記/冪等 | 決算カレンダーは**翌営業日1日分・履歴なし＝走らなかった日は永久欠測**。3日沈黙で ⚠️。**automation-health は GitHub 側でローカル専用ロガーを見られない**ため番人をここに置いた。BOM有無/沈黙/正常の3分岐を実測（BOMで例外→握り潰し→**番人が黙る**壊れ方を実際に踏んで修正済み） |
| **実在しない記事へのリンク公開を防止** 🆕7/30 | `publish_article.py` の `check_link_gate`（判定は `check_guide_draft.internal_link_check` に一本化＝基準の単一ソース。テスト=**`_test_guide_link_check.py` 20件＋`_test_publish_link_gate.py` 7件**） | 参照先が実ファイルとして存在しなければ **🚫 exit 1 で公開停止**（免除は `--allow-missing-links`）。Search Console の404の恒久対策。**要点は「全レーンが通る関門に置く」**＝`check_guide_draft` 側だけでは news/proverb レーンが素通りする。併せて `CLOUD_GENERATED` でSYNC禁忌ページを除外しないと**ナビ経由で全記事RED**（実測217/217→5件） |
| **ローカルミラーの遅行を解消** 🆕7/31 | `_pull_mirror.py`（ローカル専用・冪等・dry-run既定） | クラウドが公開/更新した記事を取り込む。**内容ハッシュ(git blob sha)で比較**するので「ローカルに在るが古い」も検出。取り込み内容＝リモートと同一なので **sync は「⏭️内容変更なし」でスキップ＝無駄なコミットが出ない**。`guide-new-books.html` は SYNC_FORBIDDEN のため除外。⚠️これを怠ると `mw check`・404監査・FPテストが**揃って誤検知**する（7/31 に3回） |
| sitemap 全記事網羅 | `generate_market_news.py` の `build_sitemap_xml`＋`is_noindex_slug`（除外の単一ソース） | 全 guide を自動収集・手動編集不要。未掲載＝noindex 対象の意図的除外（7/31 実測で55本中54本が該当＝**不具合ではない**）。⚠️新記事公開時は sync 後に **workflow を手動 trigger**（下記の push 順序） |
| **「Run failed」の誤判定を防ぐ** 🆕8/8 | `judge_runs`（`check_automation_health.py`・テスト16件） | 8/6の失敗11件は**10件がcancelled・失敗step0**＋1件が GitHub の `Service Unavailable`＝コード起因ゼロ。旧番人は直近1件の`!=success`判定＝**誤Issueの時限爆弾**。新＝cancelled除外・閾値内にsuccess 0なら異常。⚠️`signal-workflows`群は`signals-log.json`共有＝**分割禁止**（詳細=auto-memory `reference_actions_failure_triage`） |
| **tickerフィードの停止検知** 🆕8/6 | `build_news_ticker.py` の `feed_health`＋§⑦（閾値=`FEEDS`の`stale_days`・テスト27件） | workflow緑のまま特定フィードだけ死ぬ形（8/1 Bloomberg型）を捕捉。同日ソース10→18本（公的機関+トピック横断・バッジは実発行元）。トピック検索は監視外＝誤検知ゼロ方針 |
| **図（SVG）の文字を線・ローソク足・棒に重ねない** 🆕11/17 | `svg_layout_check.py`（文字の箱×線・折れ線・パス・塗った図形。細い目盛り線・背景・棒の中の文字・半透明の帯・縁取りの文字は数えない）を `finalize_signal_lab.py`・`publish_article.py`（図の重なりゲート）・`check_site_consistency.py` §12 が呼ぶ（テスト `tests/test_svg_layout_check.py`） | #152 の図の文字がローソク足と RSI の線に重なったまま公開された（固定の検査は文字どうししか見ず、Opus のレーンは図の見た目を見ない）。11/18 以降の記事は **公開前に停止**（[直せる]＝文字を動かして再実行）。それより前の記事（250本・854件）も 11/17 夜に全部直した＝`--all` は 0件・`mw check` の警告行なし（再発したら同じ警告1行が出る） |
| **研究日誌の前向きトラッカー表を素の表で出さない** 🆕11/17 | `signal_lab_tracker.wrap_table`（枠＋CSS を出力に含める）＋ `apply_tracker_table_style.py`（過去110本）＋ `check_site_consistency.py` §12 の警告（テスト `tests/test_tracker_table.py`） | 10/17 に `--into` へ切り替えたとき枠 `tracker-wrap` が抜け、#128〜#152 の表が余白・区切り線なしで「ごちゃごちゃして見づらい」状態だった |

🆕＝2026-06-20 追加（B＝カバレッジ番人 ／ C＝sync staleness ガード）。新ルールはこの表に1行＋チェック1個で増やす。

---

---

## 🔎 個別株の数字の確かめ方（2026-10-24 オーナー決定）

**決まり**：日本の個別株の数字（株価・出来高・財務・決算・信用残）を確かめるときは、**手元のセッションで J-Quants と決算短信を先に見る**。Web 検索の要約やニュースの数字は、それで確かめてから使う。

**きっかけ**：『AIに9割まかせる株式投資』の検証動画（`memory/06_video_book_notes.md`）で、AI の答えの数字が合っていても出典がブログや X だった（SNS が元だと誤りに気づけない）。J-Quants は JPX 公式のデータで、このプロジェクトはスタンダード契約（2016-10〜の10年分）を持っている。

**順番**
1. **J-Quants（手元のセッションだけ）**：日足のレイク `_jq_daily_lake/`（`_jp_jquants_daily_lake.py` の `load_lake()`・調整後の値段・上場をやめた銘柄も込み）／財務の控え `_jq_fins_cache`（開示日 `DiscDate`・`DiscTime` つき）／上場銘柄の一覧（`equities/master`・`mw screen`）／信用残のレイク（`_jp_jquants_margin_lake.py`）。どれも `_` 始まりの手元専用。キーは手元の `market-news-config.json` の `jquants_api_key`
2. **決算短信・有価証券報告書**（TDnet・EDINET・会社の IR）：J-Quants に無いもの（売上原価＝粗利益率、自社株買い、会社の説明・見通しの文章）はここで見る
3. **ニュースサイト・ブログ・SNS**：補助だけ。使ったら出典にそう書く

**クラウドのセッションでは**：J-Quants に届かない（接続が遮断・キーも無い）。決算短信を一次情報として使い、J-Quants での確かめが要るものは CLAUDE.md の「クラウドで頼まれたことが手元向きなら」に従って手元のセッションへ渡す（貼れる指示文）。どちらで確かめた数字かを答えに書く

**限界**：財務の控えは毎月1日に取り直す（契約の窓が動くと昔の数字が同じデータで出ないことがある＝2026-10-14 にわかった）／日本株だけ（米国株などは SEC の提出書類・会社の IR）／過去の数字は将来を約束しない

---

## 📸 朝の板の答え合わせの決まり（2026-11-21 に SESSION_HANDOFF の同名の節から移した・中身は変えていない）
> 毎朝の記録（`j10b_records.py add`）の前に読む。**新しい教訓はこの節の「過ぎた日の教訓」に足す**。その日の記録・J10b／J46 の件数は今までどおり SESSION_HANDOFF の「📸 朝の板の答え合わせ」節に書く

- **過ぎた日の教訓**：10/22 **TOPIX に一本化**（オーナー決定・点検表⑤と `jp_markers.py`）／10/23 **目印は寄り値で確定**（8:59 の気配で付けた目印は仮と伝える）・J46 の記録はこの日から／10/27 9:30 の画面が無い日は Yahoo で代える＝**9:50 より後に取る**（5分足は約16分遅れ）／10/28 8:59 の板が前半8銘柄だけ＝記録8件・9:00 過ぎの特別気配は寄り値の目安にならない／11/2 **S高の気配は J46 に数えない**（両側に数量があっても・決まりの例示「S高・S安の特別気配」どおり）・寄り値の目安にもならない（ミスミ +17.8→+1.8%）／11/5 **Yahoo の 1306 の前日終値が狂う日がある**＝全体の窓は 1348・1475・2557 とも比べ、合わなければ3つの中央値（11/6 は合った＝5分足の 15:20 と引けで確かめた）／11/6 **全面安の朝は 8:59 の気配が全体の窓へ寄っていく**（深い気配は戻し、浅い気配は下げて寄る）＝前の日に上げた B候補は 8:59 に B でなくても寄りで B になりやすい（9銘柄中7）。全体の窓（1306）は CME の日経先物の窓の 85% ほどだった（−6.6% → −5.63%・1日だけ）／11/9 **CME の日経先物だけでは TOPIX の窓を読めない**＝11/5・11/9 は日経より TOPIX が強く、TOPIX の窓は CME の窓の2〜3倍（+0.86→+1.71%・+0.74→+2.06%）＝仮置きは上にも広く取り、ぎりぎりの銘柄は寄り値で決める（点検表どおり TOPIX 先物の値が画面にあれば見当が良くなる）。Yahoo の **1321 の前日終値も狂う日がある**（11/9 は 602.5・5分足の 15:20 は 597.7）＝日経の窓は ^N225 の始値で確かめる／11/10 **クラウドから大阪の TOPIX 先物は取れない**（株探・日経・nikkei225jp・investing・Yahoo!ファイナンスは通信の決まりで遮断＝web-fetch も同じ・JPX のサイトは前日の清算値の CSV だけ・CME の円建て TOPIX 先物 TPY=F は出来高ほぼ0）→ 代わりに **1306 を板の一覧に足してもらう案**をオーナーに提案（8:59 の気配と始値・9:30 が画面で読める）→ **11/10 朝から 1306 が出来高急増の一覧の21番目に入った**＝8:59 の全体の窓を画面で直接読める（市況の画面では「21-40」のタブ＝9:30 は Yahoo で代える。1-20 に入れてもらえば画面だけでそろう）／11/11 **1306 を市況の1番目に入れたら、20番目の銘柄が「21-40」のタブへ押し出された**（一覧が21銘柄＝1-20 のタブには20しか入らない）＝その1銘柄は Yahoo で代える（21-40 のタブも1枚あれば画面だけでそろう）。1306 の 8:59 の気配は2日続けて寄り値に近かった（+2.15→+1.99%・−0.11→−0.10%）／11/16 いちばん早い 08:59:05 の画面の2つ（ヤクルト・横浜ゴム）が寄りで向きごと入れ替わった（11/17 は遅い 08:59:27 の画面でも1つ入れ替わった）／11/18 **半導体の大きい気配は寄りでそろって縮んだ**（イビデン +17.6→+7.1%＝10.5 ポイント・ミネベアミツミ +7.1→+2.6%）＝8:59 で A なのは確かでも、窓の大きさは当てにしない。08:59:00 の画面の2つ（ダイフク・ナブテスコ）は向きごと入れ替わって寄りで A になった／11/19 **株式分割の朝は、画面の前日終値が分割前のまま**（キーエンス 1→5・73,610）＝÷倍率で測る。**8:59 の窓の向きが寄りで入れ替わったのが19のうち8**（どの時刻の画面にも）・8:59 の A 4 のうち寄りで残ったのは2＝8:59 の気配で「目印なし＝買ってよい」とは決めない（点検表どおり）／11/20 **全面安の朝（1306 −1.99%）にまた気配が全体の窓へ寄った**（19のうち17・11/6 と同じ）＝深い気配は戻して、浅い気配は下げて寄る。8:59 で全体より高かった3つ（TOPPAN +4.07%・任天堂・ARCHION）は寄りで向きごと入れ替わり、8:59 の A 5 のうち寄りで残ったのは任天堂だけ＝**全面安の朝の 8:59 の A は特に当てにしない**（大きさも向きも）。上場来高値の一覧に TOB 中の株（チャーム・ケア）や1日1千万円前後の薄い株（東京自働機械）が入る＝目印が付いても形だけ／11/24 **連休明けの全面高の朝（1306 +1.50%）は全面安の朝の裏返し**＝大きい気配は寄りで縮み（三井金属 +19.4→+8.0%＝496件で3番目の縮み・メイコー・住友金属鉱山も4〜5ポイント）、全体より低い気配は上へ動いて寄った（東京計器 −2.3→+4.8%・川崎重工・任天堂の3つは向きごと入れ替わった）。8:59 の A 11 のうち寄りで残ったのは9（外れたのは TOPPAN とぎりぎりのジーエヌアイ）・新しく A になったのは3（TOWA・東京計器・ダイフク）。**連休をまたぐと画面の一覧が前の週のまま残ることがある**（出来高急増も上場来高値も 11/20 の朝の一覧だった）＝J46 は「送ってもらった 8:59 の板の銘柄」が対象なので記録はそのまま使う。8:59 の時点で一覧が古いと気づいたら、9:30 の画面まで入れ替えないよう伝える（入れ替えると Yahoo で代えることになる）。上場来高値の事例帳は、サイトの一覧のうち画面に無い銘柄を Yahoo（9:50 より後）で埋める／11/25 **一つの分野（半導体・機械）だけが深く売られた朝**（前夜の米国の AI・半導体株安・1306 −0.86%）＝深い気配は寄りで縮んだ（フジクラ −17.4→−12.4%・三井住友トラスト −7.3→−2.0%）が、**8:59 で浅かった同じ分野の株は寄りで深くなった**（野村マイクロ −0.8→−4.6%・ミネベアミツミ −1.1→−4.6%＝515件で広がりの1番目と2番目）＝売られている分野の株は、8:59 の気配が浅くても寄りの窓を当てにしない。全体より少し低い気配だった守りの株（長谷工・ソフトバンク・SOMPO・INPEX）は向きごと入れ替わって寄りで A に＝8:59 の A 2 は残り、新しい A が4（1日だけ）／11/26 **前の日に深く売られた分野が戻る朝（1306 +0.56%）**＝**8:59 の全体比 +4.58 の B（テルモ +5.13%）が寄りで +0.93 に縮んで外れた**（3.64 ポイント）＝全体比が大きくても B・A は寄り値で決める（11/18 の「窓の大きさは当てにしない」と同じ）。**成行の売りが買いの約3倍の −10% の気配（荏原）は寄りで −0.8% まで戻った**（9.23 ポイント＝534件で9番目の縮み・サイトの TDnet のデータに開示なし）。8:59 の A・B 8 のうち寄りで残ったのは4・向きが入れ替わった3つはどれも下から上（前の日に上げた守りの株）。上場来高値の一覧（守りの株30）は寄りのあと 9:30 までにそろって下げた（お金が売られた分野へ戻った・事例帳）／11/27 **米国が感謝祭で休場の朝（1306 +0.61%・8:59 の気配 +0.49%）＝8:59 の大きい気配が上も下も寄りで縮んだ**（参天 −4.91→−0.10%＝553件で43番目の縮み・ニデック +5.02→+1.60%・日本製鋼所・イビデン・ニコン・群馬銀行も2〜3ポイント）＝**8:59 の A 7 のうち寄りで残ったのは TOWA だけ**（残った割合は 11/19 から数えていちばん低い・11/20 は5のうち1）。外れた6の寄り→9:30 平均 ±0.00%・残った TOWA は −1.94%。向きが入れ替わった3つはまた下から上（11/26 と同じ）。寄り前の注文がとても多かったキユーピー（J46 の比率 72%）は寄りで安く、9:30 までに +1.37% 戻した（1日だけ）。上場来高値の一覧（守りの株）は 11/26 と逆に、全体より低く寄って 9:30 までに買われた（事例帳）／11/30 **全面高の朝（1306 +1.47%）に、8:59 の大きい気配が寄りで大きく縮んだ**（中部電力 +10.90→+2.03%＝572件で10番目・ローツェ +10.38→+2.68%＝16番目・キユーピー −5.00→−0.82%＝気配の上が 4.14% 空いていた＝11/26 の荏原と同じ形）＝その日の縮みの平均 +1.95 ポイントは30日のうち2番目。**寄り前の注文がとても多く見えても（J46 の比率 35.6%）、その気配は寄りまで残るとは限らない**＝中部電力は 8:59 に 2,729.5円以上の買いが成行と合わせて約140万株見えていたのに、2,511.5円で寄って 9:30 までの出来高は約109万株＝寄りまでに買いの多くが取り消された（理由のニュースも見つからなかった）。**8:59 の A 4 は寄りで全部外れ、B 6 は全部残った**（前の日に上げた半導体の B は残り、前の日に上げていない A は消えた・境目と見た KOKUSAI・東京計器は寄りで広がった）＝境目かどうかも寄り値で決める（1日だけ）。全体より低い気配は上へ動いて寄った（下から上へ向きが入れ替わったのが4＝11/24 と同じ）。寄り→9:30 は19のうち上げ2つだけ（平均 −1.02%・1306 −0.12%）。上場来高値の守りの20は低く寄って売られた（11/26 と同じ向き・事例帳）／12/1 **指数の入れ替え（MSCI の定期見直し・11/30 の引けで反映）の翌朝**＝出来高急増の一覧は前の日の引けの機械的な売買で並んだ大型株になった（C 3＝阪急阪神 9.1・大東建託 9.0・ANA 6.5倍）。全体はほぼ横ばい（1306 −0.07%）で、8:59 の深い気配は寄りで縮み（大東建託 −7.39→−1.85%＝591件で31番目の縮み・武田・阪急阪神も2.6ポイント）、寄りのあと 9:30 まで19のうち17が上げた（平均 +1.03%・1306 −0.10%・C 3 は +1.91%＝目印の逆向き・1日だけ）。**8:59 の A 4 は寄りで全部外れた**（11/30 に続いて2日続けて・寄りで新しい A なし）＝8:59 の A は寄り値で決め直す（点検表どおり）。指数の入れ替えでふくらんだ売買代金の C が、ふだんの C と同じに効くかは分からない（J26 の外・数えるなら登録から）＝次の指数の入れ替えの翌朝（MSCI は四半期ごと・2／5／8／11月の末ごろ）も同じ形になるか見る／12/2 **8:59 に気配の値段で大きな売り買いが並んでいても、寄りまでに消えることがある（11/30 の中部電力に続いて2度目）**＝古河電工は 08:59:16 に +19.09%（2,525円）で売り買い各約1.6万百株・成行の買いが売りの5.5倍だったのに +7.08%（2,270円）で寄った（12.02 ポイント＝610件で3番目の縮み・開示なし）＝8:59 の気配の注文の量は寄り値の手がかりにしない。8:59 の A 5 のうち寄りで残ったのは全体比の大きい2つ（+18.33・+2.28）・外れた3は +1.26〜+1.65（11/30 は全体比 +9.54 の中部電力も外れた＝大きければ残るとも言えない）。**8:59 の B は 11/30（6）と 12/2（3）で全部残った**（前の日に +5% 以上上げた株の高い気配は寄りまで残りやすい・2日だけ）。A・B の6つは寄り→9:30 +1.92%・目印なし13 は +0.11%（目印の逆・1日だけ・12/1 の C に続いて2日続けて逆）。Yahoo の **2557 の前日終値が前日の始値より低く、窓が +1.79% と外れた**（1306 +0.80・1475 +0.82）＝全体の窓は 1306・1475・1348 で確かめる／12/3 **8:59 の深い下の気配も、寄りまでに大きく戻ることがある**（日本ペイント −9.99→−2.05%＝629件で16番目の縮み・1,315円で売りと買いの気配が同じ値段・成行の売りが買いの2.3倍・開示なし＝11/26 の荏原と同じ形）＝上の向きの 11/30 中部電力・12/2 古河電工と合わせ、8:59 の大きい気配は上でも下でも寄り値の目安にしない。**8:59 で全体比 +1.05 のぎりぎりの B（トライアル）は寄りで +0.35 になって外れた**（11/30・12/2 と全部残ってきた B が初めて外れた＝B も寄り値で決める・ぎりぎりは買わない側）・全体比 +4.33 のシンフォニアも寄りでは +1.08 まで縮んだ（ぎりぎりで B）。8:59 の A 3 のうち寄りで残ったのは全体比の大きい東京瓦斯（+6.67→+4.73）だけ。**8:59 で全体より低かった日本製鋼所（−2.35）が寄りで A（+1.20）になった**（下から上の入れ替わり）。半導体・電線が寄りのあと大きく上げ（古河電工 +8.02%・シンフォニア +7.54%・フジクラ +5.82%・イビデン +5.41%）、A と B の3つは +2.27%・目印なし16 は +1.48%（12/1・12/2 に続いて3日続けて目印の逆向き・1日ずつ・判定ではない）。この朝は 2557 の前日終値も筋が通っていた（+0.38%）／12/4 **8:59 に気配の値段で大きな売り買いが並ぶ形が、同じ古河電工でまた寄りまでに崩れた**（+8.98→+2.60%＝6.39 ポイント・648件で25番目の縮み・成行の買いが売りの3.7倍＝12/2 の +19.09→+7.08% に続いて2度目・11/30 の中部電力と合わせて3度目）＝気配の注文の量は寄り値の手がかりにしない（12/2 と同じ）。ただし全体比は +2.83 で B のまま＝**8:59 の B は 11/30 からの4日で13のうち12が寄りでも B**（外れたのは 12/3 のぎりぎり +1.05 の1つ・11/26 のテルモ +4.58→+0.93 も外れた＝B も寄り値で決めるのは変えない）。**全体が少し安い朝（1306 −0.24%）に、8:59 で浅かった気配が寄りで深くなった**（広がり11・縮み8＝縮みの平均 +0.69 ポイントは34日のうち27番目・日産 −0.81→−2.30%・MS&AD +0.01→−1.47%＝648件で広がりの27・28番目・上から下への入れ替わり3）＝11/25 の「浅い気配が寄りで深くなる」に近い（11/25 は一つの分野だけが売られた朝・今朝は分野がばらばら）。B 2 の寄り→9:30 は −1.21%・目印なし17 は −0.13%（12/1〜12/3 の逆向きのあと、4日目で目印の向き・1日だけ）／12/7 **8:59 の気配が寄りで縮まずに広がった朝**（1306 +0.58%・8:59 の気配 +0.50%＝寄り値に近い）＝広がり11・縮み8・その日の縮みの平均 +0.24 ポイントは35日のうち34番目。**大きい気配は縮んだが**（イビデン +5.89→+1.65%＝667件で58番目の縮み・富士通 +6.55→+3.08%＝80番目）、**8:59 で浅かった上の気配は寄りでさらに高くなった**（古河電工 +0.70→+2.25%＝667件で広がりの25番目・マネーフォワード +2.07→+3.14%＝50番目・日本精工 −0.30→+1.32%＝54番目・向きの入れ替わり2つはどちらも下から上）＝J10b の「縮みやすい」は平均の話で、浅い気配は寄りで広がることもある。**8:59 の A 7 のうち寄りで残ったのは6**（外れたのはフジクラ +1.25→−0.52 だけ・8:59 に「外れてもおかしくない」と伝えたぎりぎりの3つのうち2つ〔マネーフォワード +1.57→+2.56・三井金属 +1.74→+1.76〕は残った）＋**寄りで新しい A 2**（古河電工 +0.20→+1.67・ベイカレント +0.74→+1.45）＝ぎりぎりかどうかも寄り値で決める（点検表どおり）。8:59 の B（富士通 全体比 +6.05→+2.49）は寄りでも B＝11/30 から 8:59 の B は14のうち13が寄りでも B。金曜に深く売られた電線・半導体・非鉄は高く寄ったあと 9:30 までに売り直された（古河電工 −6.26%・フジクラ −5.26%・住友電工 −4.78%・三井金属 −3.54%）＝寄りの A 8 の寄り→9:30 は平均 −2.10%・B 1 は −0.67%・目印なし10 は −1.09%（1306 −0.15%・12/4 に続いて目印の向き・1日ずつ）。メタプラネットの 8:59 の深い気配 −11.07% はほとんど縮まずに寄った（−10.71%＝12/3 の日本ペイントのようには戻らなかった）／12/8 **AI・半導体が売られた朝（前夜の米ナスダック約 −1.7%・1306 −1.10%・8:59 の気配 −0.97%）に、8:59 の深い気配が寄りで大きく戻った**＝**SWCC の S安の気配 −20.39%（1,562円・成行の売りが買いの6.2倍・開示もニュースも見つからず）が −4.08% で寄った（16.31 ポイント＝686件で1番目の縮み・11/2 ミスミの S高 16.05 を抜いた）**・イビデン −7.45→−3.45%・FOOD&LIFE −6.00→−2.28%・野村総研 −4.28→−1.41%・東北電力 −3.47→−0.69%＝縮みの平均（1円刻みのランドを除く）+1.80 ポイントは36日のうち3番目＝**S安・S高の気配は、成行が片側に何倍も偏っていても寄り値の目安にしない**。逆に、全体より高かった守りの株の気配は寄りでさらに高くなった（東宝 全体比 +1.57→+2.49・ジンズ +2.05→+2.54・すかいらーく +0.98→+1.42＝全体比が離れた5のうち3）。**8:59 の A・B 4 のうち寄りで残ったのは3**（外れたのは全体比 +2.97 で最も大きかった TIS＝+2.01→−0.11% と向きごと入れ替わって +0.99・ぎりぎりで外れた＝大きければ残るとは言えない〔11/30 の中部電力と同じ〕）・**8:59 にぎりぎり +0.98 で「買わない側に倒す」としたすかいらーくは寄りで A**＝倒した向きが合った。8:59 の B（ジンズ）は残り、11/30 から 8:59 の B は15のうち14が寄りでも B。寄りのあと 9:30 までに、深く売られた AI・半導体・電線は買い戻され（浜松ホトニクス +3.33%・SWCC +3.24%・イビデン +3.00%・大阪チタニウム +2.60%）、高く寄った守りの株は売られた＝**A 3 −1.34%・B 1 −1.00%・目印なし（ランドを除く14）+0.42%**（1306 +0.42%・12/4・12/7 に続いて3日続けて目印の向き・1日ずつ）。11/25（一つの分野が売られた朝）は「浅い気配が寄りで深くなる」だったが、今朝はそれが日本電気（−0.25→−1.19%）など一部だけ。**9円の株（ランド）は1円刻み＝1つで約11%動く**＝8:59 の中値 8.5円→寄り 8円で J10b の「広がり」の1番目になったのは刻みのせい（窓の数字は形だけ）。Yahoo の 2557 の窓がまた外れた（−2.01%・1306 −1.10・1475 −1.09・1348 −1.01）／12/9 **前の日に大きく上げた半導体が売り戻された朝（1306 −0.66%）に、8:59 の深い気配は寄りで縮んだが（SWCC −6.35→−2.03%・SCREEN −8.01→−3.97%）、8:59 で浅かった同じ分野の株は寄りで深くなった（ディスコ −2.12→−3.99%＝705件で広がりの19番目・レーザーテック −2.48→−2.76%）＝11/25 と同じ形（2度目）**＝売られている分野の株は、8:59 の気配が浅くても寄りの窓を当てにしない。**8:59 の A 5 のうち寄りで残ったのは2**（横浜ゴムは全体比 +5.49→−0.17 と向きごと入れ替わった＝3.82 ポイント・出光 +3.45→+0.70・J.フロント +2.80→+0.26）＝全体比が大きくても外れる（11/30 中部電力・12/8 TIS と同じ）。**8:59 にぎりぎり +0.85 で買わない側に倒した TIS は寄りで A（+2.13）**＝12/8 のすかいらーくに続いて2日続けて倒した向きが合った（同じくぎりぎりの塩野義 +0.86 は外れた）。成行の買いが売りの9.5倍の +12.95% の気配（ジンズ）は +9.87% で寄って A のまま・9:30 までに −2.99%。ランドは 12/8 と同じ数字（中値 8.5円→寄り 8円→9:30 9円）＝1円刻みの株の窓は形だけ。Yahoo の 2557 の窓が3度目の外れ（+0.18%・1306 −0.66・1475 −0.69・1348 −0.44）
- 🆕 **J46 寄り前の売買代金の多さは「寄りで買わない」目印になるか**（10/22 オーナー「寄り付き前の売買代金の多さで罠になるかそうでないかも検証してください」・`PILLAR_PREREG.md`「J46」）：過去の板寄せの出来高はどこにも無い（Yahoo の分足は最初の足が 9:05・始値も公式と違う）ので**前向きだけ**。8:59 の板の（成行＋最良気配の数量）の売り買いの平均×100株×中値 ÷ 前の日より前の20営業日の平均売買代金＝`pre_tv` を同じ記録に足す。**10/23 から・1000件で1回だけ**（日ごとに上位3分の1と下位3分の1の寄り→9:30 を比べる）。10/22 の分は読むためだけ（判定に入れない）。⏸️ **J46R（RSS 版）は保留**（10/22 オーナー決定・再開の手順は【2026-10-24 退避】）
- ✋ **11/12 オーナー決定：朝の板の流れは自動化しない**（「朝の寄り付きの動きも見たいので、自動化にしなくて大丈夫です」）＝8:59 の板と 9:30 の市況の画面をオーナーが送り、セッションが読む形を続ける。RSS（J46R）・画面の自動読み取り・Yahoo を標準にする案は出さない（オーナーから言われたときだけ）
- 次の朝も同じ流れ（8:59 の板 → 9:30 過ぎの市況）で届いたら `j10b_records.py add` で足す。**10/23 からは J46 の欄も**＝先に `python j10b_records.py basetv --date <今日> <コード…>` でふだんの売買代金（円）を出し、`add` に `--ask-qty --bid-qty --mkt-sell --mkt-buy`（画面の百株のまま）と `--base-tv` を足す。片側だけの気配（S高・S安）は数量を渡さない。画面の 9:30 が無い（9:35 より後）日は Yahoo で代える（9:50 より後に取る・10/27 追記）。クラウドの入れ物に `yfinance` が無ければ（`basetv` が ModuleNotFoundError）先に `pip install yfinance`

## 🔍 検算の関門（2026-11-27・研究の数字の間違いを見つける仕組み）

| 部品 | やること | 止める所 |
|---|---|---|
| `result_audit.py` | ありえない数字の点検（A1〜A10・G1）。損益の合計・平均・勝率は出さない。閾値は `LIMITS` の1か所・較正は `recheck/CALIBRATION.md` | error なら結果を書かない（`gate`）／warning は理由を1行 |
| `recount_compare.py` | 別の書き方での数え直しを1件ずつ突き合わせ（手順・担当への指示文は `recheck/RECOUNT_GUIDE.md`） | 一致100%で `recheck/records.json` に記録 |
| `mutate_check.py` | わざと壊してテストが気づくか | 止めない（登録に数を書く） |
| `recheck_status.py` | 記録の読み書き・`GO_LIVE`（2026-11-27）・`is_waiting`・`promoted_waiting` | — |

- 止める所：`mw check`（`check_prereg_audit`＝新しい登録の結果に点検の指紋）・`verified_list.py`／`promotion_list.py`／`research_map.py`／成績ページ／週の振り返り（🔍 数え直し待ち）・`generate_technical_alerts.load_promoted_hypotheses`（メールの絞り）・`screen_judge.apply_mt5`（総当たりの MT5 段）・`_doctrine_check.py` 9番（DOCTRINE の新しい ✅🏅）・見張り番 ⑥b
- 使い始めの日より前の登録・昇格はさかのぼらない（`rl_tf_adx_strong`・OJ5 は例外のまま。洗い直しは設計書 5.6 の順）
- 記録の2ファイルは値段を含まない＝手元から送る（`_config.yml` でサイトには出さない）。取引の一覧（値段つき）は `research/recheck/<研究>/` の手元だけ

## 📎 CLAUDE.md から移した詳しい説明（2026-10-08・CLAUDE.md を目安 32KB に収めるため。中身は変えていない）

### サイト構成の表：research-list.html の行（全文）

| **research-list.html** 🆕 | 📋 検証中リスト（2026-10-07 オーナー「検証中のものはすべて検証中リストに入れてサイトに公開・日本株・FX で分けて」）＝研究の地図と同じデータを **🇯🇵 日本株／💱 為替（FX）／📈 株価指数・先物／🪙 金・銀・原油・ビットコイン／🧭 すべての市場に共通** に仕分けて並べる（前向きの検証・研究中・4時間足の仮説を市場ごとの表に）。`research_map.build_list_page`（仮説の市場＝`market_of`・前向きの検証＝`collect_studies` の `cat`）。**新しい前向きを足したら `collect_studies` に `cat` 付きで1件足す**。トップの研究の帯・地図のタブ・sitemap からリンク。SYNC禁忌。🆕 **見込みなしで止める決まり（2026-10-07 オーナー「見込みがないと思ったら検証済みリストに移動」・PREREG 同名節）**＝仮説はトラッカーが毎日自動で ⏹見込みなし（`status=retired`＝N≥300 で良い側の端が 0.10R 未満／60日以上で最初の判定まで2年超）・前向きの腕は `verified_list.RETIRED` に1行（根拠＝結果の出たほかの検証だけ）→ 一覧から外れ、検証済みリストと各市場の最後「⏹ 検証済みリストへ移したもの」へ | technical-alerts.yml（`generate_track_record_page.py` が track-record.html と同じ回に書く） |

### 自動化の表：jp-highs.yml の行（全文）

| **jp-highs.yml** 🆕 | **jp-rankings の完了**（`workflow_run`）＝同じ営業日の一覧があれば数秒で終わる | **高値・安値の更新銘柄**（2026-10-06 オーナー依頼・同日夕に安値・同日夜に**東証の全上場 約3,700銘柄**へ＝`build_jp_highs.py`→`jp-highs.json`→hot-assets「🏔️ 高値・安値更新」。対象の一覧は JPX「東証上場銘柄一覧」を毎回取る・1回13〜15分のためランキングから分けた・**一覧が変わったときだけ** update-market-news を workflow_dispatch で頼む（相乗りだと何も変わらない回まで AI を使う）。高値と安値は同じ関数（`side`）で判定。年初来＝1〜3月は前の年の1月から／上場来は Yahoo の記録が上場の週からある銘柄（月足の最初のバーが月の途中）だけ言い切る＝「上場来」＝東証に上場してからの記録・2022年以降に始まる記録は JPX の新規上場の上場日（前後10日）で確かめたものだけ・年初来の期間の途中から記録が始まり上場も確かめられない銘柄は数えない（Yahoo の記録が途中から急に始まる銘柄がある）。見分け方の点検と本番と同じ計算の試しは `jp-highs-audit.yml`（手動・ブランチ指定でマージ前に試せる）。テスト `tests/test_build_jp_highs.py`・鮮度は automation-health §⑫c） |

### トレード分析チーム・サイト運営チーム（全文）

### 🤖 トレード分析チーム（Claude Code カスタム subagent、2026-05-27 構築）

**目的**: トレード成績向上のため、テクニカル × ファンダ × リスク管理の 3 視点で意思決定を支援。サイト運営の自動化とは別目的の組織。

| Agent | 配置 | 役割 | モデル |
|---|---|---|---|
| **technical-analyst** | `.claude/agents/technical-analyst.md` | チャート / シグナル / ATR / RSI / MACD / BB / MA / 出来高 | Sonnet |
| **fundamental-analyst** | `.claude/agents/fundamental-analyst.md` | 経済指標 / 決算 / 地政学 / 政治発言 / 金融政策 | Sonnet |
| **risk-manager** ⭐ | `.claude/agents/risk-manager.md` | 統合判断・規律遵守の門番。SL/TP/ロット算出、過信防止 | **Opus** |

#### 想定ワークフロー
technical-analyst と fundamental-analyst を**同一メッセージ内で並列**に呼ぶ → 両方の結果をテキストで risk-manager に渡して統合判断（🟢条件成立／🟡グレー／🔴見送り推奨＋SL/TP/ロット）→ ユーザーが最終判断。

⚠️ 自動委譲のトリガー語は各 agent の `description` が唯一の真実（Claude Code が自動ロード）。**ここに書き写さない**＝二重管理を避ける。明示呼び出し例＝「risk-manager に聞いて、今 GC=F に入っていい？」

#### 設計原則
1. **投資助言ではなく参考分析** — 各 agent は出力に必ず明記
2. **N=6 戦 6 勝の罠に注意** — 直近実績は小サンプル、risk-manager が過信を抑える
3. **規律の門番は妥協しない** — 金曜大引け・環境警戒 D・反転検知ありは無条件見送り
4. **サイト公開しない** — agent 出力はユーザー個人向け（無登録投資助言業リスク回避）
5. **連携はテキスト経由** — メインがテキストを橋渡し（subagent 間の直接通信なし）

---

### 🌐 サイト運営チーム（Claude Code カスタム subagent、2026-05-28 構築）

**目的**: marketwatch-jp.com のクオリティ向上。記事執筆・法務監査・SEO/UX の 3 観点で並列に動かし、サイト規模拡大と検索流入増を加速させる。

| Agent | 配置 | 役割 | モデル |
|---|---|---|---|
| **content-writer** | `.claude/agents/content-writer.md` | 解説記事の執筆・編集、個別銘柄解説、速報記事、見出し作成 | Sonnet |
| **compliance-reviewer** ⭐ | `.claude/agents/compliance-reviewer.md` | 法務監査（金商法・景表法・AdSense）、無登録投資助言業リスク判定、黒/グレー/白 3 段階評価 | **Opus** |
| **seo-ux-strategist** | `.claude/agents/seo-ux-strategist.md` | SEO（メタタグ・構造化データ・sitemap）、ナビバー・内部リンク、Core Web Vitals、モバイル最適化 | Sonnet |

#### 想定ワークフロー
content-writer と seo-ux-strategist を**同一メッセージ内で並列**に呼ぶ → 両方の結果をテキストで compliance-reviewer に渡す（断定表現／個別銘柄推奨該当性／黒・グレー・白判定＋修正案）→ 統合して**8ステップルール**で公開。

⚠️ 自動委譲のトリガー語は各 agent の `description` が唯一の真実（Claude Code が自動ロード）。**ここに書き写さない**。明示呼び出し例＝「compliance-reviewer に新記事 AMD を事前チェック頼んで」

#### 設計原則
1. **投資助言ではなく情報提供** — content-writer は断定表現を避ける、compliance-reviewer が事後監査
2. **黒/グレー/白の 3 段階評価** — compliance-reviewer は曖昧な「リスクあり」ではなく明確な判定
3. **SEO はホワイトハットのみ** — リンクファーム・隠しテキスト等は禁止
4. **8 ステップルール厳守** — 新記事追加時は必ず CLAUDE.md の 8 ステップに従う
5. **触ってはいけないファイルを認識** — 6 コア HTML + political-feed.html + track-record.html 等は cron 管理

---


### cron の遅れの実測の表（2026-09-17）

**このリポジトリの実績**（予定時刻からの遅れ）:

| ワークフロー | 予定 | 中央値 | 90%tile | 最大 |
|---|---|---|---|---|
| automation-health | 00:30 UTC | **+221分** | +294分 | +666分 |
| health-check | 00:00/11:00 UTC | +160分 | +325分 | +617分 |
| technical-alerts-1d | 21:20 UTC | +59分 | +125分 | +485分 |
| news-ticker（毎時） | :37 | +34分 | +55分 | +60分 |
| jp-rankings（9/8〜25） | 07:40 UTC | **約+5h10m** | — | +6h51m |
