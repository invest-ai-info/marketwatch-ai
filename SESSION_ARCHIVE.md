# 📦 セッション履歴アーカイブ

SESSION_HANDOFF.md のスリム化（2026-06-20）で、2026-06-17 以前の履歴をここへ移動。
現行の引き継ぎ・絶対遵守ルール・アクティブな宿題は **SESSION_HANDOFF.md** を参照。
ここは「過去に何をやったか」を後から辿るための保管庫（検索用）。

---

## 📦【2026-12-18 夜 整理】SESSION_HANDOFF の大きさの上限（30KB）のために移した節（元の文のまま・クラウド）

## ☁️ 2026-12-17（クラウド）: NR13 日経平均の寄り→大引けの買いを細かく分けた総当たり（34,992通り）→ **1つ ✅**（窓 +1％超・前の日の昼が下げ・損切り0.5％）
- オーナー「日経平均をよりつきで買って引けで売るこのパターンをできるだけ細分化させて検証してみてください。」。`PILLAR_PREREG.md`「NR13」（指紋 `88b231152f81`）・`nikkei_oc_lab.py`・`nikkei-oc-lab.yml`・`tests/test_nikkei_oc_lab.py`
- 1321.T の日足（Yahoo の 2026-10-05・06 の 1/100 の値段は `unit_fix` でつなぐ）。2011〜2018で上位5つを選び 2019〜2026-11 で1回だけ確かめる。研究の入れ替えで R10F の F1 を終えた（次は J49F の T3F）
- 結果（Actions 50093115868）：✅ 窓 +1％超・前の日の昼が下げ・損切り0.5％＝2019〜26 126回 +0.179％・p 0.0035（1か月 約 +2,400円／100万円）。同じ仲間の3つもプラスだが関門に届かず ✕。ただ毎日は 0。→ オーナー「前向きを登録する」で **NR13F を登録**（`nikkei_oc_forward.py`・`nikkei-oc-forward.yml` 平日17:41/21:17・2026-12-18〜・50回か3年で判定）。入れ替えで J49F の T3F を終了＝J49F（highs-entry-forward）と R10F（lunch-gap-forward）は腕が全部終わったので schedule と見張りを外した（次は highs-shape-forward の F1）

## ☁️ 2026-12-17（クラウド）: IC2 一目均衡表×ほかの指標の総当たり（19,008通り）→ **5つとも ✕**（選ぶ期間でプラスは 18,964 中 6つだけ）
- オーナー「他のテクニカル指標と組み合わせて勝率の良いものを選んでください。なるべく細分化して成績の良いものだけ」→「Run IC2 as proposed」。`PILLAR_PREREG.md`「IC2」（指紋 `6b4f30435da5`）・`ic2_lab.py`・`ic2-lab.yml`・`tests/test_ic2_lab.py`
- 2010〜2019で勝率上位5つ（回数200以上・費用後プラス）を選び、2020〜2026-11 で1回だけ確かめる。研究の入れ替えで NR8F の A2 を終えた（次は R10F の F1）
- 結果（Actions 50081637827）：選んだ5つは確かめる期間で 4つマイナス・1つ +2.61pips（p 0.154）＝すべて ✕。勝率最高 71.1％の形も平均 −1.12pips。「ロンドン・買いだけ・ADX25超・1時間足の雲」の仲間は 2020〜だけプラス（円安期の向き）＝後から見た値・登録しない限り使わない

## ☁️ 2026-12-17（クラウド）: IC1 一目均衡表×ドル円5分足 → **3つとも ✕（費用前の力ほぼ0）**（オーナー「一目均衡表のルールに従って5分足でドル円で検証してみてください。」）
- 決まり＝`PILLAR_PREREG.md`「IC1」（テクニカルの区切りの例外）：三役好転（転換線＞基準線・終値＞雲・終値＞26本前）で買い／三役逆転で売り・次の足の始値・出口3つ（Q1 基準線／Q2 転換線と基準線／Q3 反対の三役のドテン）・週の最後の足で必ず出る・費用 max（Dukascopy の差・1.1pips）・2010-01〜2026-11（17年）・判定＝費用後 pips の両側 98.33％の幅の下限＞0 かつ前半・後半ともプラス
- 道具 `ichimoku_lab.py`（指紋 `abbe07876a18`）・`ichimoku-lab.yml`（手動・Dukascopy の1分足を年ごとに17台で取って actions/cache〔ic-bars-<年>-v1〕）・テスト `tests/test_ichimoku_lab.py`。出力 `ichimoku-lab.json`／`.md` は Actions が書く（SYNC禁忌）
- 研究の入れ替えで **R10F の F2（毎日、昼休みの動きと同じ向きに午後）** を終えた（100万円の物差しで1か月 −900円＝いちばん小さい・次は NR8F の A3）
- 事前の見込み＝M5-3（ドル円5分足 34,816通り・費用前の力ほぼ0）から ✅ は5％ほど
- ✅ **結果（12/17 18:39・check〔データの抜け 0％〕→ 回数を登録に書き足して invest-ai-info/marketwatch-ai#643 → run 1回）＝3つとも ✕ 費用後マイナス**：Q1 −1.16pips／回（48,545回）・Q2 −1.04（37,722回）・Q3 −1.09（23,312回）。**費用前は +0.02〜+0.17pips で0と区別できない**＝費用 約1.2pips がそのまま負け。前半も後半もマイナス・NY の時間帯がいちばん悪い・一つずつ（転換線と基準線・雲・遅行スパン）も費用前ほぼ0。前向きは登録しない（登録どおり終わり）。全文＝`PILLAR_PREREG.md`「IC1」・`ichimoku-lab.md`

## ✂️ 2026-12-16 夜（手元）: 損切りの幅さがし ST1 → **いまより利益が大きくなる幅は無し（✅ 0）**（オーナー「一番利益が大きくなる損切り幅を見つけてください。」）
- 古い期間で選び、新しい期間の実ティックで確かめた。夜持ち8本と S&P500＝「なし」がいちばん／昼休みと日足の3本＝選んだ幅が新しい期間で負けた。夜持ちは狭いほど減る。**5％ なら利益はほぼ同じで、大負け（−8.8％）だけ約 −5％ に止まる**。全文＝`PILLAR_PREREG.md`「ST1」・手元 `research/mt5/stop-width-result.md`
- 🚨 **夜持ちの多くは 2019〜2024年にほとんど利益が無い**（実際に近い費用で NR10 −747円・Q3 +529円・Q4 −1,304円／月）。月曜だけの形（デモの NR10F-Q2・A1）は 2020〜2024年も毎年プラス
- ✅ **番付の夜持ち9本を並べ直した**（12/16 夜・オーナー「並べ直す」・物差しの追記④）：費用 12.1円（同じ取引どうしの差で測った）・2019年から。1位 NR10F-Q2（月曜・+8,000円）・2位 NR9F-A1・4位 Q4（+6,800円・前は1位 +14,200円）・17位 NR10（①は△に）。道具 `nikkei_night_past.py`→`edge-local-records.json` の night。表に「2024年までだけなら」を足した。続きは次の行
- ✅ **番付の昼の8本も並べ直した**（12/16 夜・オーナー「昼の手法も並べ直す」・追記⑤）：費用 朝13.0円・昼11.2円・2019年から・数える日の線を 300本→200本（2019年の4割が落ちていた＝NR9F の5本も数え直した）。**R10F-F1・F2・NR8F-A2・A3 は0以下で番付から外れた**・NR6 は +4,900→+2,500円で①△・NR5 は約+400円。🔴 **この3本はデモからも外した**（同日オーナー「デモから外す」・12/17 から・登録の NP1D 追記②と NR8D の追記）＝12/16 21:31 にオーナーが MT5 を開き直し、新しい EA で動いていることを確かめた（建玉0・帳簿もそのまま）。紙の上の前向きは続ける。道具 `nikkei_day_past.py`。次に終える研究の先頭は R10F-F2
- デモの月曜の晩（命綱1％）：合わせて1か月 1％ +6,324円・5％ +7,619円・なし +7,935円。設定は変えていない

## 🧪 2026-12-16 夜（手元）: 番付の「実際の値段でまだ」の14本を MT5 のテスターで数えた → **13本 ◯・1本 ✕**（オーナー「MT5のテスターで検証してください。」）
- 実際のティック 2025-01〜2026-11・費用はテスター・1回だけ。全文＝`PILLAR_PREREG.md`「NR9-MT5」の結果と「RK-MT5」・手元 `research/mt5/nr9-mt5-result.md`・`rk-mt5-result.md`（別の書き方の数え直し `rk_recount.py` と全部一致）
- 上位＝月火水の夕方買い・木曜の夕方売り（NR10F-Q4）354回 +0.222％・t 3.03／月火水だけ（Q3）259回 +0.229％・t 2.66／窓0.5％超と逆（NR9F-A2）220回 +97点・t 1.89。**外れた＝ml-4518971c**（200日平均より下＋月の25日以降に買う・55回 −0.217R・費用の前からマイナス）
- 番付の③は J36-B（個別株の空売り＝業者に銘柄が無い）以外すべて済み。毎日の新しい方法（ml-*）にも③の欄と「少ないほうで比べる」を入れた（`growth_yardstick.method_month`）。幕内（前向きでもプラス）は0のまま
- ⚠️ 同じ期間から選んだ形の確かめ＝新しい証拠ではない。NR9 の5つは登録の決まりで「デモに観察の腕として足す候補」になった＝**足すかはオーナーが決める**（まだ何もしていない）
- もう一度使う道具＝`C:/mt5run/run_tester.py`（テスト専用の持ち運び MT5・稼働中のデモは止めない）と `research/mt5/RKListEA.mq5`（注文の一覧 CSV どおりに売買する EA・銘柄ごとに1回）

## 🆕 2026-12-16 夜 新しい手法の総当たり WB1・CG1（オーナー「おすすめ通りに登録して進めてください。」）
- **CG1（BTC の CME の窓・324通り）＝✕**：選ぶ期間（2017-12〜2021）で費用後プラスの形が1つも無く、5つ選べなかった（Dukascopy の BTC の売り買いの差が大きい年）。読むだけの勝率最高 61.6％（窓3％以上・1時間待つ・乗る・利確0.5倍・損切り1.5倍）も平均はマイナス。詳細 `PILLAR_PREREG.md`「CG1」・`cme-gap-lab.md`
- **WB1（前の週の高値・安値ブレイク・為替12ペア・1,728通り）＝✕**：選んだ5つ（どれもユーロドル／ユーロ円の「だまし」）は確かめる期間で全部差なしかマイナス。読むだけ＝勝率最高は「利幅0.25R・損切り1.0R」の形で約73％（ポンド豪ドルの順張り・ロンドンは2つの期間ともプラスだが偶然の範囲）。詳細 `PILLAR_PREREG.md`「WB1」・`week-break-lab.md`。為替の置き場（fx-bars-cache）は 2026-11 まで取り直した
- 研究の入れ替え（100万円の物差し）：NR8F の A5・A4 を終えた。BTC の置き場 `btc_bars.py`（btc-bars-cache.yml）を新設
- 🆕 **WBF（前向き）を登録**（オーナー「前向きの検証に登録して進めてください。」）：WB1 で読むだけ勝率の高かった「ポンド豪ドル・順張り・ロンドン・利幅0.25R・損切り1.0R」を、2026-12-21 の週からの前向きだけで判定（40回で1回・20回で平均0以下なら止める・1年に約11回）。`wb_forward.py`・`wb-forward.yml`（毎週土曜）・`PILLAR_PREREG.md`「WBF」。入れ替えで J49F の T1F を終えた（J49F を検証済みリストの目印の節に載せた）。**次の入れ替え候補＝J49F の T3F**

## 🆕 2026-12-16 SR1（①⑤⑥の細分化の総当たり）の結論＝残る形なし
- N（NT倍率 160通り）・W（日本株の1週間 72通り）は選んだ5つとも新しい期間で ✕。G（金の時間帯 1,668通り）は「UTC 22時に買い・1〜3時間」が ✅ に見えたが、そこは夏の NY の開き直し（日本時間の朝7時）。**買値（Dukascopy の ASK）で数え直すと全部 ✕**（入る足の差 中央値 1.66ドル・15分後は 0.54ドル）＝費用の見落とし。詳細は `PILLAR_PREREG.md`「SR1」・出力 `sr1-gold-spread.md`
- 入れ替えで J17F（前日の窓の前向き）を終えた。手元の MT5 の確かめ（指示文はオーナーに渡した）は判定に要らなくなった＝回すなら読むだけ

## 👀 2026-12-18 夕（クラウド）: 番付に入らない前向き9本を「👀 番付に入らない検証中」に表示（オーナー「残りの八本も表示してください」）
- `edge_ranking.watch_rows`＝終了していない前向きのうち番付の行に無いものを全部拾い、理由（目印／過去で費用後プラスと言えない／過去の数字が無い／番付の方法の中の決まり）と回数・判定の目安・始めた日を出す（途中の平均は出さない）。8本＋同日登録の R3F Q3S（夏の枚数減らし）で9本。同日入れ替えで終えた highs-shape F1 は出ない
- Q3S の登録で `NOT_LISTED` の1行が抜けて main の `test_every_forward_arm_has_a_place` が落ちていた→同じ PR で足した。テスト＝`tests/test_edge_ranking.py` の2本（全部の腕がどちらかに出る・表は回数だけ）

## 🤖 2026-12-16 午後（手元）: エッジ番付に「自動化の候補くらべ」を足した（オーナー「今まで検証したすべてのものをエッジ番付に登録…後で見返して自動売買に組み込むかどうかを確認するため…成績の悪いものは検証済みリストに」）
- 番付のタブの一番上＝**`edge_ranking.py`**（決まり＝`PILLAR_PREREG.md`の同名の節・文字の一覧は `python edge_ranking.py`）。過去の費用後の平均がプラスのものだけ25本を、①過去 ②数え直し ③実際の値段 ④前向き の4つの関門で並べる。**幕内（前向きでもプラス）は0**・十両5（3日続けて上げた翌朝の売り／月曜の夜持ち／貸借銘柄の空売り／平日の夜持ち／CI 金利差＋株価指数）・幕下20。下に「過去に弱かった場面」4つ
- 位も外れるのもコードが毎回決める。**新しい前向きを登録したら `CANDIDATES` か `NOT_LISTED` に1行**（`tests/test_edge_ranking.py` が足し忘れを止める）。MT5 で数え直したら `research/_export_edge_local.py` を回して `edge-local-records.json` を送る
- 外したもの＝**NR8F-A4・A5 は実際の値段でマイナス**（207回 −2.4円・294回 −14.4円）。前向きの記録はそのまま続く
- 検証済みリスト（`verified_list.py`）＝SR1 の金3つの理由を書き直し・表に入っていなかった昔の検証33件を「📚 そのほかの終わった検証」に足した。J-Quants で数えたもの・金先物ラボの3本は手元の `research/edge-ranking-private.md` だけ
- ✅ **CI の前向きを記録だけで登録＝CIF**（12/16 夕・オーナー「記録だけ始める」・注文は出さない）。最初に建てるのは 12/31 の終値・最初の記録は 2027-02-06 ごろ（`carry-index-forward.yml`・毎月6/9/12日）。36か月ごとの見張り・−35％ で止める。過去の273か月を誤差なしで再現。入れ替えで J26F（前の日の売買代金の急増の目印）を終了。🙋 入れ替えで外すときは**先にオーナーに確かめる**

## 🥇 2026-12-16（手元）: SR1 の金「休み明けに買う形」を MT5 の実ティックで確かめた → **3つとも ✕（差なし）・ここで終わり**
- 夏時間・日本の火〜金の朝7時・269日（実ティックは 2025-01-02 からだけ＝クラウドの約540回の半分）。1時間 勝率 50.2％・+0.0252％・t 1.69・p 0.0454／2時間 51.7％・+0.0444％・t 2.19・p 0.0141／3時間 57.2％・+0.0657％・t 2.49・p 0.0064＝**平均はプラスだが登録の線 p<0.0033 に届かない**。点検の指紋 `e912ae5a24c1`・`5bd9dfe0af02`・`eb75213fbd5b`。別の書き方の数え直しは 807件の時刻が全部一致・判定も同じ
- 入る瞬間のスプレッド＝中央値 0.28ドル・平均 0.49・上から10％ 1.12（ふだん 10:00 は 0.27）。Dukascopy（中央値 1.66・3つとも ✕＝`sr1-gold-spread.md`）よりずっと狭い。業者で差はあるが、どちらも ✕ なので登録どおり先へ進めない
- 業者の MT5 に金はある（`GOLD_USD`・サーバー NY+7・休みは夏も冬も 00:00〜01:00）。稼働中のデモを止めずにテスターを回すときは、テスト専用の持ち運び版 `C:\Users\info0\FX_AutoTest\MT5` を使う（台本 `C:/mt5run/run_sr1.py`）。全文＝手元の `research/sr1_mt5/sr1-mt5-result.md`
- ✅ `PILLAR_PREREG.md`「SR1」と `RESEARCH_LABS.md` の行にも結果を書いた（12/16 手元・クラウドの作業は不要）。記事＝`guide-gold-morning-reopen.html`

## 📅 2026-12-15 夜（クラウド）: エッジ番付の週1回の見直し（オーナー「エッジ番付も更新…成績の悪いエッジはどんどん検証済みにして外して…週に一回」）
- 決まり＝`PILLAR_PREREG.md`「週1回の番付の見直し」。**毎週土曜**（抜けたら次の朝）に `signal_lab_tracker.py update` の中で1回だけ＝採点中で**前向き30回以上**のうち、①1回あたりの損益（エッジ≤0／ゲート≥0）か ②同じ時期の全体との差（エッジ<0／ゲート>0）が逆のものを `retired`（理由 `weekly`・戻さない）。幕内・昇格の連続の途中・30回未満は外さない。routine の手順は変わらない（tracker をコミットするだけ）。手当て＝`python signal_lab_tracker.py weekly --date D`
- 載る場所＝番付のタブの上の箱「📅 週1回の番付の見直し」・引退の表の「外した理由（日）」・検証済みリスト（📅）・検証中リスト・月曜の週次レビュー「🏆 エッジ番付の変動」（📅🔄⏹⛔）。テスト＝`tests/test_tracker_weekly.py`
- **初回 12/15（`weekly --date 2026-12-15`）＝採点中28本 → 3本を検証済みへ → 25本**（順張り×ADX弱・ファンダの見立てと逆向き・同じ向き〔対照〕）。次は 12/19（土）。毎日の入れ替え（1日1本・20本で止まる）はそのまま
- ✅ 手元の `sync_to_github.py` の `SYNC_FILES` に `tests/test_tracker_weekly.py`・`tests/test_tracker_focus.py` を足した（12/15 夜・手元のセッション）。土曜の週次まとめの予約の指示にも ⑥ 番付の見直しを足した（その会話から）
- 🆕 **12/15 夜 成績のページ（シグナル品質トラッキング）から検証済みを外す**（オーナー「…検証済みのものは外して更新…成績も変わってくる」→「一覧を外す＋研究中の成績」）＝番付の「引退」の表と「いま検証中のこと」⑤の一覧をやめ、理由ごとの本数＋検証中リストへのリンクだけ。新しく **研究中の⚔️エッジに当てはまるシグナルの成績**（`signal_lab_tracker.active_union`・タブの前に1行＋番付のタブに時間足ごと・週ごとの移り変わり）。**表示だけ・判定に使わない・生き残りの偏りの断りつき**。12/15＝15本 1,262回 +0.011R → 13本 978回 +0.040R（同じ期間の全シグナル 5,259回 −0.017R）。全文＝PILLAR_PREREG「週1回の番付の見直し」の追加の節

## 🔁 2026-12-15（クラウド）: 研究の入れ替え＋新しい研究2つ（GN1 金の時間帯・VM1 枚数の調整）
- **オーナー決定（12/15）＝10/8 の「見る段階」は撤廃。新しい研究を1つ足したら、動いている古い研究を1つ終了する**（全文と終了の記録＝`PILLAR_PREREG.md`「研究の入れ替え」）。選び方＝🔁 12/16 夜から100万円の物差し（上の節）。対象にしないもの＝昇格リストの前向き・デモの元・残り1割以内・オーナーの手の記録・手元だけの研究・シグナル研究。終了＝`verified_list.RETIRED` に `lead` 付きで1行＋その研究だけの自動実行を止める。週1回（土曜）のまとめは続け、足した・終えた研究を入れる
- **12/15 に終えた2つ**：組み合わせの前向き（一目三役×ボリ下限・78日で決済 0件＝`combo-forward.yml` の schedule を外した）／J4F の形7（78回・判定まで約2.3年＝一覧から外しただけ）
- 🆕 **GN1 金（XAUUSD）の時間帯の癖**（`gold-night-lab.yml`・`gold_night_lab.py`）＝Q1 NY 19:00 買い→次のロンドン 10:30 の前／Q2 ロンドン 10:30 売り→15:00 の前・費用 0.30ドル・スワップの時刻をまたがない・2016〜2026年・片側 p<0.025。**オーナーに話した形（NY の午後に買う）から、スワップを払わない形に変えて登録した** → **結果（12-15・run 1回・各 2,816回）＝2つとも ✕**（Q1 費用後 +0.03ドル／晩・p 0.357／Q2 −0.28ドル／日）。前向きは登録しない・数え直さない。候補③〜⑥（場中の開示・指数の入れ替え・1週間の逆張り・NT倍率）は未登録
- 🆕 **観察日誌 `guide-nikkei-watch.html`**（12/15・オーナー「観察中の手法の結果と分析と改善も…公開して蓄積」）＝NR8D の3つと NR12D のデモの結果。平日 18:40 に手元から `demo-watch.json` → `demo-watch.yml` がページを書き直す。分析・改善の候補は `demo-watch-notes.json` に日付つきで足して sync。NP1D は note の日誌（手元 `research/ea/np1d_note.py`・15:25／18:30）
- 🆕 **VM1 値動きの大きさで枚数を変える**（`vol-size-lab.yml`・`vol_size_lab.py`）＝NR10 の夜持ちで重み min(2, 1.0％÷直近20晩の動き)・Q1 平日の晩ぜんぶ／Q2 月曜の晩だけ・残り α の片側 p<0.025。✅ でもデモ（NR12D）に使うかはオーナー → **結果（12-15・run 1回）＝2つとも ✕**（Q1 α −0.010％／晩・p 0.78／Q2 α +0.034％／晩・p 0.092）。枚数は変えない・数え直さない
- 🆕 **12-15 午後「すべて進めてください」＝候補③⑤⑥を登録（④は見送り）**：**NTR1** NT倍率の戻り（`nt-ratio-lab.yml`・1321 と 1306 の比が 2σ → 次の日の引けで逆向き・5営業日）／**WR1** 日本株の1週間の逆張り（`weekly-reversal-lab.yml`・先に jp-bars-cache・いま上場している銘柄だけ＝良く見える側にゆがむ）／**DC1F** 場中の業績修正のあと引けまで（前向き・`tdnet-reaction.yml` の中・12/16 以降・U 200件／D 100件）。**④ 日経225 の定期入れ替え**は、発表日・実施日・銘柄を日経の公式資料（indexes.nikkei.co.jp）で確かめられず（クラウドから届かない）登録していない＝手元で一覧を作ってから。**入れ替えで終了（3つ）**＝J4F 形3・J42F（`momentum-forward.yml` の schedule を外した）・J10F 腕A。**結果（12-15）＝NTR1 ✕ 差なし（138回・費用後 +0.022％／回）／WR1 Q1 ✕（+0.034％／週）・Q2 ✅ 上げた株（業種の中で上の10％）は次の週に弱い（+0.248％／週・t 4.77・1,215週）**。**夕方「進めてください」＝WR1 Q2 の数え直し 1,215週が100％一致（`recheck/records.json` WR1-Q2）→ 前向き WR1F を登録（`weekly-reversal-forward.yml`・毎週火曜・決める日 12/18 以降・104週で1回だけ・最初の記録は 2027年1月の初め・通る見込み2〜4割）・入れ替えで J25F を終了（`market-dip-forward.yml` の schedule を外した）**。**夜：④を手元で一覧にした（`n225-reviews.json`・定期見直し16回・公式資料と記事で突き合わせ済み）→ IR1 を登録（`n225-review-lab.yml`・check → run 1回）・入れ替えで J31F を終了（`auction-forward.yml` の schedule を外した＝J40 の記録も止まる）**。**IR1 の結果＝Q1 ✕ 差なし・Q2 ✕ 費用後マイナス**（run のあとで Yahoo の 1306 が 2026-03-30・31 だけ10分の1と判明＝直すと Q1 −2.68％・Q2 −2.33％で、どちらでも ✕。1306 を使う道具は1日の大きな跳ねを見張ること）。**深夜：オーナー「1〜6 を細分化して一番良い形を」→ SR1 を登録（`split-search-lab.yml`・金 2,016通り・日本株の1週間 72通り・NT 160通り・古い期間で5つずつ選び新しい期間で p<0.05÷15）・入れ替えで J17F を終了（`prevgap-forward.yml` の schedule を外した）**。NTR1 は check で2回止まって期間を直した・WR1 は点検用の日付の誤りで1回止まった（どれも損益を見る前・登録の文に記録）
- **進め方**：check（損益なし）→ 件数を登録の文に書き足す → run 1回。結果は `RESEARCH_LABS.md` の各行。候補③〜⑥（場中の開示の当日の動き・指数の入れ替え・日本株の1週間の逆張り・NT倍率）は未登録＝登録するなら同じ数だけ古い研究を終える

## 📉 2026-12-08: アクセス減・対策A invest-ai-info/marketwatch-ai#522（全文＝`SESSION_ARCHIVE.md`【2026-12-08 アクセス減】）
- ✅ 12/9 切り分け（手元・画面で読んだ）＝**検索の読者はほぼ Bing**（28日どうし bing/organic 1,487→834・google/organic 60→14）。減った分の約6割は **guide-nisa.html の Bing（507→82）**で、10/25ごろから下がり始めた＝改名・コアアップデートより前（10/23 の変更は枠の CSS だけ）。Google は1日あたり 表示 72.8→98.0・順位 16.2→16.3・クリック 0.93→0.46＝コアアップデートの形ではない。Direct 1,430→1,180（7秒→5秒）＝ロボット。数字の全文は ARCHIVE【2026-12-08 アクセス減】の「結果」
- 🙋 次＝**12/11 昼より後に Bing Webmaster Tools の検索パフォーマンスを読む**（12/9 にサインイン済み・取り込みに48時間）＝guide-nisa の検索語と順位の 10/25 前後。Bing のキーワードリサーチでは こどもNISA 33.9K が 新NISA 4.5K の約7.5倍（3か月の表示回数・数字は ARCHIVE 同節の「Bing Webmaster Tools」）。対策B は急がない（研究日誌・自動記事は前後とも検索の読者がほぼいない）＝12月のコアアップデートのあとに B2 から小さく。alternateName に旧名は入れない（論点⑫）
- ✅ 12/9 guide-nisa に **5章「2027年1月から：0〜17歳もつみたて投資枠（こどもNISA）」**を足して公開（題名【2026年12月更新・こどもNISA対応】・dateModified 12-09）。compliance-reviewer「直せば公開」→ 指摘どおり直した＝引き出しは「中学校に入る年の1月から」（大和総研・法令）・ジュニアNISA は過去形＋今ある口座は2024年から扱いが変わった注・既存の黒3件（「約9割」・「雪だるま式に開く」・末尾の時点）と小さな誤り（完全非課税→日本の税金なし・レバレッジ型）。①BWT で URL を送った（12/9 12:38・オーナーの了解で Claude が押した）。🙋 残り＝②12月下旬の令和9年度大綱のあとに決まった所だけ1行 ③5章の近くに口座開設の広告を置かない（弁護士相談③に追加の論点）

## 🔄 2026-11-17〜: シグナル研究は「毎日1つ新しい方法を入れて、いちばん悪いものを1つ外す」形（全文＝`SESSION_ARCHIVE.md`【2026-12-16 退避】・手順＝`SIGNAL_LAB_SOP.md`・決まり＝`PILLAR_PREREG.md`「毎日の新しい方法と入れ替え」）

## ⏱️ 2026-11-17 夜（クラウド）: J52「業績予想の修正のあと、どのタイミングで入ると勝ちやすいか」を登録（オーナー「次の日にもう値動きは決まってしまっているので…どのタイミングでエントリーすれば勝つ可能性が高いのかを調査してください」）
- 事前登録＝`PILLAR_PREREG.md`「J52」。過去10年は手元で 11/17 に1回数えた（結果は手元だけ＝J-Quants のデータを使うため公開しない・2026-11-21）。前向き **J52F**＝`disclosure_timing_forward.py`（tdnet-reaction.yml の中・2026-11-18 以降の開示・升ごとに300件・40日で1回だけ）
- ✅ **11/21 オーナー決定**：J52F の z の基準は、登録の文の食い違い（式どおり 3.18／括弧の「約3.4」）のうち**きびしい方の「約3.4」＝z 3.376**（両側 0.05/68・`disclosure_timing_forward.Z_NEED`・`PILLAR_PREREG.md`「J52」の補足）。決めた時点の記録はどの升も1件以下
- 全文は【2026-11-21 退避】

## 📰 2026-11-10（クラウド）: J51 TDnet の開示 → 次の丸1日の値動きのメール（試験）を始めた（オーナー「すべてを読んで、その次の日にどんな動きをしたのか追う」→「メディアの見出しはいりません。結果はメールだけで、とりあえずは試験的に」）
- `tdnet_reaction.py`＋`tdnet-reaction.yml`（夕方・Update Market News の完了に相乗り）→ 開示の日ごとに1通・台帳 `tdnet-reaction.csv`・傾向 `tdnet-reaction-trend.json`（次の日・1週間・1か月）。判定は升ごとに1回だけ（2027-02-15 以降・`PILLAR_PREREG.md`「J51」）。止めるときは schedule を外す。全文は【2026-11-12 退避②】・【2026-11-21 退避】

## 🏁 2026-11-05（クラウド）: 最終目標の確認・名前とデザインの見直し・収益の打ち手（オーナーと相談）
- **残っていること**：本のアフィリエイト（オーナーが楽天・Amazon の ID を教えてくれたら `inject_books.py` の先頭の2つに入れて実行→PR）／記事の手直しの次＝円キャリートレード／新トップ（`HOME_V2=1`・既定オフ）はオンの前に確認とコンプラ点検／有料メルマガは今の中身では黒＝弁護士論点④〜⑪を足す予定。決めたこと（最終目標・名前「時短投資ラボ」・デザインの見本）と GA4 の数字の全文は `SESSION_ARCHIVE.md`【2026-11-12 退避②】
- 🙋 オーナーの番：GA4 のオプトアウト アドオン（自分の閲覧を数えない）・楽天/Amazon の登録・（ドメイン移転は 11/7 オーナー判断で据え置き）

## 🔧 2026-10-18（クラウド）: 予約の成果が作業ブランチに置き去り＋見張り番の死角3つ＝見張り番 ②b・②・⑤・⑮ を直した。全文は `SESSION_ARCHIVE.md`【2026-10-24 退避】
- 🙋 **オーナーの番（10/20 時点の残り）**：signal-lab-daily と news-daily-auto の予約の指示に「作業ブランチへは push しない（`git push origin HEAD:main`）」の一文を足す（fundamental-briefing は 10/20 に貼り替え済み）
- 押し目指値ボード（オーナーの予約 `trig_01HEHqPc5Gf4exuDj1qpHDD3`・平日 16:40 JST）はリポジトリの外＝事前登録や前向きの記録には入っていない


## 📦【2026-12-16 退避】SESSION_HANDOFF の 🔄 節（毎日の新しい方法・手元の SYNC も済み）を元の文のまま移した（手元）

### 🔄 2026-11-17 夜（クラウド）: シグナル研究を「毎日1つ新しい方法を入れて、いちばん悪いものを1つ外す」形に変えた（オーナー「新しい方法を毎日探して新しい方法だけをシグナル研究で発表…成績の悪いものは一つ消す」「改善を繰り返し進化」）
- 毎晩 `method-lab.yml`（`method_lab.py`）が監視18銘柄の日足で毎日200通りを数え、過去の確かめ8つを全部通ったものを全部登録・登録した数だけ（少なくとも1つ）成績の悪いものを外す（`research_rotation.py`）。研究日誌は今日の新しい方法だけ（0件の日も過程を公開・数字の検査は固定の `method_lab_verify.py`）
- 🆕 12/14 研究日誌の一番最後に「おわりに：この方法を100万円で使っていたら？（過去の記録からの試算）」の節（オーナー「月に何ピップス・100万円でどのくらい増えるか・必ずデモ口座で・投資は自己責任」）＝`research_rotation.py` の `estimate_box`（`report --into` が関連カードの前に節ごと置く・目印 `MW:MONEY_ESTIMATE`）。2018年から・最近（2022年から）・いちばん悪かった年の3行（1回の損切り＝元手の1%）。ピップスは為替の売買がある方法だけ（`method_lab.py` の `confirm.fx_pips`・表示用で判定に使わない）。株価指数・ビットコインだけの日は「ピップスでは数えられない」と出る。SYNC に足すもの＝なし（既存ファイルだけ）。同日、過去の176本にも後から足した（`backfill_money_estimate.py`・対応表 `drafts/labnotes/money-estimate-backfill-map.json`・数字なし12本・答え＝**取れるだけ長い期間の合計÷月の数**〔オーナー「2年だったら24で割って」〕・シグナルの回は内訳に記事の日のあと／記事の日まで＝コンプラの黒1の直し：記事の日まで＋の63本のうち61本がそのあとは0以下）。1か月の売買は20回まで
- 決まりの元＝`PILLAR_PREREG.md`「毎日の新しい方法と入れ替え（2026-11-17）」・手順＝`SIGNAL_LAB_SOP.md`「毎日の新しい方法の回」・一覧＝`RESEARCH_LABS.md` の method-lab の行。**10/8・10/10 の「テクニカルの新しい登録はしない」はこの形に限ってやめた**
- 🙋 **手元の `sync_to_github.py` の `SYNC_FILES` に足す**：`method_lab.py`・`method_ideas.json`・`research_rotation.py`・`method_lab_verify.py`・`tests/test_method_lab.py`・`.github/workflows/method-lab.yml`（記録の `method-lab.json`・`method-lab.md`・`method-lab-registry.json` は SYNC禁忌）
- 戻し方：routine の指示の「追加⑤」を消す＋ `method-lab.yml` の schedule と push を外す。経緯（第1版〜3回目・試しの結果）の全文は【2026-11-21 退避】

---

## 📦【2026-12-15 入れ替え】SESSION_HANDOFF の 🕯️ 節（12/13 CK ろうそく足＝全部 ✕ で済み）を大きさの上限のために元の文のまま移した（クラウド）

### 🕯️ 2026-12-13（クラウド）: CK ろうそく足パターン61種（TA-Lib）×5分足＝登録・道具まで（全文＝`PILLAR_PREREG.md`「CK」・`RESEARCH_LABS.md` の candle5_lab の行）
- ✅ 結果＝**主（費用後）✕ ストップ**（12/13 手元で1回・指紋 `74f18877e40b`）＝回数の足りる146通りすべて B で費用後マイナス（最良 −0.57pips）。**副（費用前）**＝大引け坊主（売りの形）だけ両方の期間で確かめられた（売ると B −0.21・A −0.18pips＝少し戻る癖・スプレッドよりずっと小さい）。詳細＝RESEARCH_LABS の行・`research/candle5/`（手元）
- ✅ **CKH**（オーナー「ポンド円のみで1時間足で同じ検証を」・同じ決まり）＝**主 ✕ ストップ・副 0個**（最良 +2.02pips〔−1.68〜+5.71〕・幅が広く小さな力は見つけられない数）。詳細＝RESEARCH_LABS の candle1h_lab の行
- ✅ **CKX**（オーナー「損切りと利確のパターンを変えて検証してください ポンド円の1時間足で」・34形×順逆×損切り4×利確5＝1,360）＝**ストップ**（全部が多重検定で落ちた・出口を変えても平均は形なしの基準と同じく約−2pips）。詳細＝RESEARCH_LABS の candle1h_exit_lab の行
- ✅ **CKI**（オーナー「同じ検証を日経先物とダウ先物で」＝CKU と同じ・Dukascopy の CFD・m＝4,680）＝**日経・ダウとも1時間足・4時間足ともストップ**（全部が多重検定で落ちた）。詳細＝RESEARCH_LABS の candle_index_exit_lab の行
- ✅ **CKU**（オーナー「ドル円の1時間足と4時間足でも同じ検証を」＝CKX と同じ・m＝2,200）＝**1時間足・4時間足ともストップ**（全部が多重検定で落ちた）。詳細＝RESEARCH_LABS の candle_usdjpy_exit_lab の行

---

## 📦【2026-12-13 夕 CK】SESSION_HANDOFF の 🧪 節（12/11 tests.yml＝済み）を大きさの上限のために元の文のまま移した（クラウド）

### 🧪 2026-12-11（クラウド）: `tests/` を全部回す `tests.yml`＋送り漏れの見張り＝済み（全文＝ARCHIVE【2026-12-12 朝 NR9】）
- **決まり＝どのテストにも `__main__` の段を置き、ファイルの最後に**（見張り `tests/test_tests_layout.py`）。送るテストが読み込むコードが手元の SYNC_FILES に無ければ `mw check` が error（`check_test_imports`）＝新しい `.py`・テスト・ワークフローは手元の SYNC_FILES に足す

## 📦【2026-12-13 朝 NR10】SESSION_HANDOFF の 🎲 節の NP1 と NR8 の行を大きさの上限のために元の文のまま移した（クラウド）
### 🎲 2026-12-07〜12（クラウド）: 日経225の東京時間 NR1〜NR9（全文＝`PILLAR_PREREG.md`「NR1」〜「NR9F」・「NR8-MT5」・前の節の文は `SESSION_ARCHIVE.md`【2026-12-12 朝 NR8】）
- ✅ 12/11 NP1（オーナー「期待値がプラスの手法をまとめて100万円がいくらまで増えるか」）＝検証中の4つ（NR6 A・NR5 B・R10F C・R3 Q3 D）を1分足で：**ミニ1枚ずつ 428万円・複利1倍 173万円・複利3倍 599万円**（2021〜2026・費用 6円・読むだけ・`nikkei-portfolio-lab.md`）。判定は前向きだけ。MT5 の実ティック＝272万円・落ち込み 47％。**NP2＝D だけマイクロ1〜2枚に**：345万円・落ち込み 26→15.5％（実ティック 47→14％）。**NW1 曜日**＝差なし。**ND1 D に損切り 1〜5％**＝どれも良くならない（枚数を小さくするほうが効く）。**NT1 D なしの3つ**＝341万円・落ち込み 14.2％（実ティック 13.4％）。**SL1 損切りの位置**＝A・B は今のまま・命綱は C 1.5％/D 8％＋D はマイクロ（ミニは最悪 −157万円）。オーナー「はい、変えて」で決まりに入れた・D は口座 約230万円まで入らない（PILLAR「SL1」）。**NX1 決まりどおり2％**＝515万円・落ち込み 28.9％（1％＝218万円・15.6％）。**DV1 D の裏返しの売り**＝✕。**NF1 海外の投資家の売買**＝✕・**NS1 空売りの割合・JM1 信用残の増減**＝数え終わり（手元・前向き JM1F）。🤖 **NP1D＝4つの手法を MT5 のデモ口座で自動で回す**（12-14〜・100万円・1回2％・成績は判定しない・手元の `research/ea/NP1D_付け方.md`。取り付けはオーナー・**最初の週に注文・予約・再起動のあとを見る**・見直し 2027-03-12 か30回）
- ✅ 12/12 朝 NR8（まだ使っていない材料 444通り・2021〜26 の全部で候補を選び、確かめは前向き）＝偶然を超えた数 0・いちばん良い t 2.60 → 候補5つを **NR8F**（下の表）。過去と同じ強さでも通る見込みは 32／9／5／5／3％＝✕ で終わる見込みが高い

## 📦【2026-12-12 朝 NR9】SESSION_HANDOFF の 🧪 節（tests.yml・送り漏れの見張り）を大きさの上限のために元の文のまま移した（クラウド）
### 🧪 2026-12-11（クラウド）: `tests/` を全部回す Actions＝`tests.yml`（invest-ai-info/marketwatch-ai#544・#546・#547・#548）＋送り漏れの見張り（invest-ai-info/marketwatch-ai#552。全文＝ARCHIVE【2026-12-11 朝 テストを全部回す Actions】【2026-12-11 テストの段】【2026-12-11 昼 手元の確認の結果】）
- PR は全部・main への push は `.py`・`tests/`・ワークフローの変更だけ・毎日 04:43 JST。台本＝`tests/run_all.py`（pytest が要る）。main の赤は見張り番（main だけ）と失敗の巡回が拾う。`mw sync` は送れたら「Tests を見る」と出す
- **決まり＝どのテストにも `__main__` の段を置き、ファイルの最後に**（無かった21本は何も確かめずに成功していた・見張り `tests/test_tests_layout.py`）。ほかの決まり＝OPERATIONS.md「🛡️」の表
- ✅ 手元の確認（13:36 JST・main 982eadd）＝手元でも 202本 OK・`mw check` エラー0・`mw sync` の下見一致。#539 の `promotion_list.py`・`screen_judge.py` の「両方で変更」も片付いた。✅ 午後＝12本の対のコード13本も手元で登録（送信0・巻き戻しの止めも効く状態）＝手元の SYNC_FILES 462→484（足した22本）。直接 import の組は0
- 🆕 #552＝①`check_test_imports`：送るテストが読み込むコードが SYNC_FILES に無ければ手元の `mw check` で **error**（手元の点検で12本・コード13本）②`auto_pull` が `mw.py` の違いを知らせ GitHub 版を `_auto_pull_conflicts/mw.py` に置く（書き換えはしない）
- ✅ 夕方＝手元の残りも済んだ（#552 の取り込み・`mw check` エラー0〔読み込みの先をたどって36本見つかり全部登録〕・203本 OK・`mw.py` は GitHub と同じ・送信0）＝手元の SYNC_FILES 484→522。**巻き戻しの止めの穴も手元で塞いだ**（remote_sha が無いファイルは `_auto_pull_state.json` を基準・どちらにも無ければ中止・手元専用テスト `_test_sync_baseline_guard.py`）。全文＝ARCHIVE【2026-12-11 昼…】の追記2
- ✅ 夕方＝`tests/test_market_holidays.py` に手元の確かめ3つを足して送った（全文＝ARCHIVE【2026-12-12 朝 NR8】の 🧪 の行）

## 📦【2026-12-12 朝 NR8】SESSION_HANDOFF の 🎲 節を NR1〜NR8 に書き直す前の文（クラウド）
### 🎲 2026-12-07〜10（クラウド）: 日経225の東京時間の自動売買 NR1〜NR7（全文＝`PILLAR_PREREG.md`「NR1」〜「NR7」・前の節の文は `SESSION_ARCHIVE.md`【2026-12-10 深夜 NR7】）
- ✅ NR1〜NR5＝全部 ✕。NR5 の「NYが1％超上げた翌朝 9:00 に売り」は **NR5F 前向き**（下の表）
- ✅ NR6＝✅ 1つ：PS3ua-E5（前の3日とも東京時間が上げたら次の日 9:00 に売り・2025〜26 で38回 +199円／回・p 0.0046・数え直し一致・探す期間は弱い）→ **NR6F 前向き**（下の表）
- ✅ 12/11 NP1（オーナー「期待値がプラスの手法をまとめて100万円がいくらまで増えるか」）＝検証中の4つ（NR6 A・NR5 B・R10F C・R3 Q3 D）を1分足で：**ミニ1枚ずつ 428万円・複利1倍 173万円・複利3倍 599万円**（2021〜2026・費用 6円・読むだけ・`nikkei-portfolio-lab.md`）。判定は前向きだけ。MT5 の実ティック＝272万円・落ち込み 47％。**NP2＝D だけマイクロ1〜2枚に**：345万円・落ち込み 26→15.5％（実ティック 47→14％）。**NW1 曜日**＝差なし。**ND1 D に損切り 1〜5％**＝どれも良くならない（枚数を小さくするほうが効く）。**NT1 D なしの3つ**＝341万円・落ち込み 14.2％（実ティック 13.4％）。**SL1 損切りの位置**＝A・B は今のまま・命綱は C 1.5％/D 8％＋D はマイクロ（ミニは最悪 −157万円）。オーナー「はい、変えて」で決まりに入れた・D は口座 約230万円まで入らない（PILLAR「SL1」）。**NX1 決まりどおり2％**＝515万円・落ち込み 28.9％（1％＝218万円・15.6％）。**DV1 D の裏返しの売り**＝✕。**NF1 海外の投資家の売買**＝✕・**NS1 空売りの割合・JM1 信用残の増減**＝数え終わり（手元・前向き JM1F）。🤖 **NP1D＝4つの手法を MT5 のデモ口座で自動で回す**（12-14〜・100万円・1回2％・成績は判定しない・手元の `research/ea/NP1D_付け方.md`。取り付けはオーナー・**最初の週に注文・予約・再起動のあとを見る**・見直し 2027-03-12 か30回）
- ✅ 12/10 深夜 NR7（日本の暦・前場と後場・前の日の値幅と今朝の位置・荒さの504通り・確かめる期間は3回目＝関門 0.05÷15）＝**✕ 5つとも残らない**（いちばん良い p 0.41＝0.01 の関門でも通らない）。NR5〜NR7 の15回で 0.0033 を越えたものは0＝次に総当たりするなら前向きで確かめる形に
### 🧪 2026-12-11（クラウド）: `tests/` を全部回す Actions＝`tests.yml`（invest-ai-info/marketwatch-ai#544・#546・#547・#548）＋送り漏れの見張り（invest-ai-info/marketwatch-ai#552。全文＝ARCHIVE【2026-12-11 朝 テストを全部回す Actions】【2026-12-11 テストの段】【2026-12-11 昼 手元の確認の結果】）（この行だけ退避）
- ✅ 夕方＝`tests/test_market_holidays.py` に手元の確かめ3つを足して送った（12e3ca2・`--force` なし・Tests success・手元と GitHub は同じ版 blob 97bce35）＝⑥米国の早仕舞いが NYSE の形どおり〔2027-12-23 は無い〕⑦米英の休場が土日に無い⑧`economic-events.json` の実物に取り下げた日が無い。どれも0件なら落ちる・わざと誤りを入れて落ちることも確かめた。手元の SYNC_FILES 522→523。手元の 🙋 はこれで全部済み（手元だけの `test_highs_fund_lab.py`・`test_highs_value_lab.py` は送っていない）

## 📦【2026-12-11 昼 手元の確認の結果】tests.yml の手元での確かめ・送り漏れの見張り（クラウド・invest-ai-info/marketwatch-ai#552）
- **始まり**：朝の節の「手元のセッション用の指示文」を手元で回した結果を、オーナーがクラウドに貼った（2026-12-11 13:36 JST 時点・main 982eadd）
- **手元の報告（要点）**：
  - tests/ は 202本中 202本 OK（160秒・Windows／Python 3.12.10・pytest 9.1.1。GitHub より2本多い＝手元にしか無い `test_highs_fund_lab.py`・`test_highs_value_lab.py`）。部品は全部そろっていた（numpy 2.4.4・pandas 3.0.2・yfinance 1.3.0）。ノートンの警告なし。`mw check` エラー0（警告97件）。`mw sync` の下見 471件すべて一致・送信0。GitHub の Tests も main 982eadd で success
  - auto_pull：8本中7本一致・`DECLUTTER_REPORT.md` だけ手元が 11/15 の古い版（SYNC 外・そのまま）
  - オーナーの了承で：`promotion_list.py`・`screen_judge.py`・`inject_books.py`・`tests/test_inject_books.py`・`mw.py` を GitHub 版に合わせた（`mw.py` は auto_pull が触らない決まりのため `TESTS_REMINDER` が届かず、手元でだけ `test_run_all` が落ちていた）。送ったのは3本（1コミット 982eadd）＝`tests/test_youtube_live_and_analyze.py`（手元だけの3テストを差し込み 17→20・長い動画は最初の20分だけ読む）・`tests/test_auto_pull.py`（Windows でも LF のまま書く）・`tests/test_gemini_retired_models.py`（手元だけの古い写し `_*_remote.py` を見ない）。置き換えた版の控え＝手元の `_pull_backup/20261211-*-manual-*`
  - SYNC_FILES 462→471（足した9本＝`tests/run_all.py`・`tests/test_run_all.py`・`.github/workflows/tests.yml`・`promotion_list.py`・`screen_judge.py`・`tests/test_screen_judge.py`・送った3本）
  - 分かったこと：①11/27 の事故の原因と見られるもの＝手元の SYNC_FILES にテスト（`test_recheck_display.py`・`test_recheck_gate_live.py`）は登録済みで、対の `promotion_list.py`・`screen_judge.py` が未登録だった（今回登録）②同じ形がまだ12本（`test_ea_tools`→`build_signals_recent.py`／`test_highs_shape_lab`→`momentum_lab.py`／`test_j46_rss`→`j10b_records.py`／`test_jp_markers`→`jp_taishaku.py`・`send_indicator_digest.py`・`taishaku_lab.py`／`test_landmine_lab`→`highs_trap_lab.py`／`test_main_field_lab`→`prevday_lab.py`／`test_method_lab`→`svg_layout_check.py`／`test_sq_morning_lab`→`open30_lab.py`／`test_trade_fill`・`test_trade_v4`・`test_trade_v6`→`trade_twin.py`／`test_youtube_live_and_analyze`→`analyze_youtube_video.py`・`gemini_youtube.py`）。コードは今どれも main と一致＝実害なし③SYNC_FILES に足したばかりのファイルは巻き戻しの止めが効かない（`.sync-cache.json` に remote_sha が無い）＝足したら `auto_pull.py` → `mw sync --dry-run` を1回④クラウドで `mw.py` を直すと手元に自動では届かない
- **クラウドでやったこと（#552）**：
  - `check_site_consistency.py` の `check_test_imports`：SYNC_FILES にあるテストから読み込み（import／`importlib.import_module`／`spec_from_file_location`・subprocess の `"x.py"`）をたどり、その先のコードの読み込みもたどって、手元にある `.py` で SYNC_FILES に無いものを **error**（warning は97件に埋もれるため）。`_` 始まり・`research/` は見ない。わざと送らないもの＝`TEST_IMPORT_NOT_SENT_OK`（いまは `sync_to_github.py` だけ）。クラウドは一覧が分からないので呼ばない。テスト `tests/test_test_imports.py`（11件。本物のリポジトリで「13本だけ未登録・ほかは全部登録」とするとちょうど13本を挙げる＝読み込みの見落としが無いことの確かめ）
  - `auto_pull.py` の `mw_notice`：`mw.py` は書き換えないまま、GitHub の版と違えば「⚠️ mw.py が GitHub の版と違う」と向き（GitHub 側だけ新しい／手元だけ変更／両方／空白だけ）・GitHub にしか無い行・手元にしか無い行を出し、GitHub 版を `_auto_pull_conflicts/mw.py` に置く（下見では置かない・改行コードだけの違いは黙る・60分以内の起動時も知らせは残る）。テスト4件
  - OPERATIONS.md：🛡️ の表に「送るテストが読み込むコードも送る」・staleness ガードの行に「足したばかりのファイルには効かない」・auto_pull の行に mw.py の知らせ
  - 確かめ：このコンテナで `tests/run_all.py` 201本中 201本 OK（157秒）／pytest でも35件 OK／`check_site_consistency.py` エラーなし（警告96件）
- **決めたこと**：12本（コード13本）は**登録する**（✅ 午後に手元で済んだ＝下の追記）＝CLAUDE.md「SYNC に入れるもの：Python」どおり・どれも main と同じなので登録しても送るものは無い・テストとコードが一緒に動く。クラウドからは手元の SYNC_FILES を書けない（GitHub 側はスタブ）ので手元で足す
- ✅ **追記（午後・手元から）**：オーナーの了承で、12本の対のコード13本（`analyze_youtube_video.py`・`gemini_youtube.py`・`build_signals_recent.py`・`momentum_lab.py`・`j10b_records.py`・`jp_taishaku.py`・`send_indicator_digest.py`・`taishaku_lab.py`・`highs_trap_lab.py`・`prevday_lab.py`・`svg_layout_check.py`・`open30_lab.py`・`trade_twin.py`）を手元の SYNC_FILES に登録（471→484）。13本とも main（982eadd）と一致＝送信0・GitHub 側の変更なし・巻き戻しの止めも効く状態にした。「テストは登録・テストが直接 import するコードは未登録」の組は0。登録後も手元の tests/ 202本中 202本 OK・`mw check` エラー0。→ 上の「SYNC_FILES 462→471・足した9本」は「462→484・足した22本」と読む。この追記は #552 の取り込みより前（手元の tests/ が202本＝`tests/test_test_imports.py` がまだ無い）
- 🙋 **手元のセッション用の指示文（残りだけ）**（最初の指示文の手順2の13本は午後に済んだので、残りだけに書き直した。手元で未実施なら、そのまま貼る）：

```text
【目的】12/11 午後に手元で13本を SYNC_FILES に登録してもらった（471→484・送信0）。そのあとクラウドの #552（main 5d12cdd）が
入った＝「送るテストが読み込むコードも SYNC_FILES にあるか」の検査（check_site_consistency.py の check_test_imports・
手元の mw check で error）と、auto_pull が mw.py の違いを知らせる仕組み。この検査は直接の import だけでなく、読み込んだ
コードがさらに読み込むものもたどる（手元の点検は直接の import だけ）ので、残りが無いかを確かめる。今回 mw.py は直していない。
【変わったファイル】check_site_consistency.py・auto_pull.py・tests/test_test_imports.py（新）・tests/test_auto_pull.py・
OPERATIONS.md・SESSION_HANDOFF.md・SESSION_ARCHIVE.md（どれも auto_pull で届く）
【手順】
1. 起動時の [auto_pull] の行で、上のファイルが取り込まれたことを確かめる（「両方で変更」はいつもの決まりで片付ける）。
2. 手元の本物の sync_to_github.py の SYNC_FILES に tests/test_test_imports.py を足す（登録だけ）。tests/test_tests_layout.py が
   登録済みかも見る（無ければ足す）。足したら python auto_pull.py → python mw.py sync --dry-run を1回
   （送る 0件の見込み。1件でも送る予定に出たら送らずに名前を報告する）。
3. python mw.py check → エラー0か。「🚨 ○○ が SYNC_FILES に無い（送るテスト … → △△ が読み込む）」が出たら、名前と経路を
   報告する。ふつうのコードなら同じく足してよい（足したら 2 の auto_pull → dry-run をもう1回）。わざと手元だけに置いて
   いるものなら足さずに報告する（クラウドで TEST_IMPORT_NOT_SENT_OK に理由つきで書く）。
4. python tests/run_all.py → 「203本中 203本 OK」の見込み（GitHub の201本＋手元だけの2本）。落ちたら名前と出力の最後の数行。
5. 次の起動時の [auto_pull] の行に「⚠️ mw.py が GitHub の版と違う」が出ないこと（いまは同じ版のはず）。出たらその行を報告。
6. （任意・直さない）tests/test_market_holidays.py の手元にしか無い57行が何を確かめているかを1〜3行で報告する。
   GitHub 版は 10/08 の #287（東証の2028年の休場日）から変わっていない。
7. （オーナーの了承があれば）手元の sync_to_github.py の巻き戻しの止め：.sync-cache.json に remote_sha が無いファイルは、
   _auto_pull_state.json の "files" にある指紋（前回 auto_pull がそろえた GitHub の版）を代わりの基準にする。GitHub の
   今の版がその指紋と違えば、ほかの巻き戻しと同じく中止（--force で押し切れる）。どちらにも無ければ中止して
   「auto_pull.py → mw sync --dry-run を先に」と出す。手元でテストを足す（sync_to_github.py は送らない）。
【報告】1 の取り込み／2 で足した本数（test_tests_layout.py が登録済みだったか）と下見の件数／3 の mw check の結果
（出たエラーの名前と経路）／4 の最後の行／5／6（任意）／7（やったなら・テストの結果）
```

- ✅ **追記2（夕方・手元から）**：残りの手順1〜7は全部済んだ（GitHub へは何も送っていない）
  - 取り込み：起動時は #552 が未着だったので `auto_pull.py` を手で回した（main 5d12cdd・更新6・新規1・両方で変更なし）→ 25f186d の記録も取り込み済み
  - SYNC_FILES：`tests/test_test_imports.py`・`tests/test_tests_layout.py`（後者は未登録だった）を足して 484→486。`mw check` は最初 **エラー36件**（コードがさらに読み込むコード＝手元の点検の「直接 import」では見えなかった分）→ 36本とも GitHub と同じふつうのコード・SYNC禁忌でもない＝全部足して 486→522（`TEST_IMPORT_NOT_SENT_OK` に足すものは無し）。`auto_pull` → dry-run＝522本一致・送る0・中止0。`mw check` エラー0・警告97件
  - 36本の経路（送るテスト → 途中のコード：足したもの）：test_auto_pull（直接）：auto_pull／test_candle_lab → candle_lab：signal_env_profile／test_jp_markers（8本）：send_indicator_digest→asia_news・taishaku_lab→auction_lab・bounce_range_lab・stop_short_lab・stop_short_lab→short_side_lab・short_side_lab→bounce_cost_lab・cost_recount_lab・cost_recount_lab→dip_lab／test_kata2_lab（4本）：kata1_lab→oikawa_lab・oikawa_lab→r4_window_lab・r4_window_lab→fx_month_end_lab・hold_lab／test_pattern_lab → pattern_lab：combo_lab・trend_lab／test_sq_morning_lab（18本）：直接 tests/test_highs_trap_lab・test_highs_trap_lab→build_jp_highs・build_jp_highs→highs_entry_forward・jp_momentum・highs_entry_forward→highs_shape_forward・highs_trap_lab→pillar_lab・yori_lab・pillar_lab→exit_rule_backtest・yori_lab→jp_splits・sq_morning_lab→gap_lab・highs_trap_small・jp_bars・prevgap_lab・sq_week_lab・third_period_lab・jp_markers→morning_brief・morning_brief→fx_strength・mail_html／test_youtube_live_and_analyze → apply_site_frame：page_palette／test_yutai_edinet → build_yutai_edinet：build_edinet_yuho
  - 全テスト 203本中 203本 OK（173秒・手順7の直しの前も後も）。`mw.py` は GitHub と1バイトも違わず、`auto_pull.py --hook` を手で回して「⚠️ mw.py が…」は出なかった（実際の次の起動ではまだ見ていない）
  - 手順7（オーナー了承・手元の `sync_to_github.py` に入れた・送っていない）：remote_sha が無いファイルは `_auto_pull_state.json` の `files` の指紋を基準にし、GitHub の今の版と違えば中止・どちらにも無ければ中止して「auto_pull.py → mw sync --dry-run を先に」。`--force` で押し切れる・GitHub に無い新しいファイルは今までどおり送る・`--batch` と1本ずつで同じ。手元専用テスト `_test_sync_baseline_guard.py`（10件・直す前は5件落ち）。実物＝基準がどこにも無い `tests/test_market_holidays.py` を下見で試し、狙いどおり中止
  - 手順6：`tests/test_market_holidays.py` の手元にしか無い57行＝①東証の年末年始の休みが 12/31 と 1/1〜1/3 だけで 1/4 は取引日か②米国の早仕舞いが NYSE の決まりどおりか（2027-12-23 は無い）・日米英の休場日が土日に入っていないか③取り下げた日（RETRACTED）だけが消え、一覧と `economic-events.json` に残っていないか。GitHub 版に無いのは「米国の早仕舞い」「米英の土日」「`economic-events.json` の実物」の3つ
  - クラウドでやったこと：OPERATIONS.md の staleness ガードの行を「手元で対応済み」に書き換え／SESSION_HANDOFF の 🙋 を済みに
  - **決めたこと（手順6の3つ）＝足す**。いまの GitHub のデータで3つとも通る（米英の土日の休場0件・`economic-events.json` 356件に取り下げた日0件＝クラウドで確かめた）＝足しても Tests は赤くならない。早仕舞いは 2027-12-23 を一度まちがえて載せた（10/5 訂正）ので再発の見張りになる／`economic-events.json` は GitHub 側で毎日作り直す＝Tests の毎朝の回（04:43）がその実物を見張れる。書き方は手元で通っている確かめをそのまま使う（クラウドで書き直すより、NYSE の決まりを確かめ済みのものを活かす）
- 🙋 **手元のセッション用の指示文（test_market_holidays.py の3つを送る）**（手元で未実施なら、そのまま貼る）：

```text
【目的】tests/test_market_holidays.py の、手元にしか無い確かめのうち GitHub 版に無い3つ（①米国の早仕舞いが NYSE の決まりどおり
〔2027-12-23 は無い〕②米英の休場日が土日に入っていない ③取り下げた日〔RETRACTED〕が economic-events.json の実物に残っていない）を、
GitHub 版に足して送る（オーナー「必要なら送る」→ クラウドで必要と判断・2026-12-11）。GitHub の今のデータで3つとも通ることはクラウドで確かめた。
【手順】
1. 手元の tests/test_market_holidays.py を控えへ移す（例：_pull_backup\20261211-manual-market-holidays\test_market_holidays.py。
   tests\ の中には置かない＝_ 始まりの写しは test_gemini_retired_models が拾った前例がある）。
2. GitHub の main の版を同じ場所に置く（https://raw.githubusercontent.com/invest-ai-info/marketwatch-ai/main/tests/test_market_holidays.py。
   指紋＝blob 6bad86540394886e91c551f301e5b22782d13197＝10/08 の #287 から変わっていない版。違っていたら止めて報告）。
3. 手元の本物の sync_to_github.py の SYNC_FILES に tests/test_market_holidays.py を足す → python auto_pull.py → python mw.py sync --dry-run
   （手元と GitHub が同じになったので、ここで基準が記録される。送る 0件の見込み）。
4. 控えの版から、上の3つの確かめを GitHub 版に足す（GitHub 版にすでにある確かめ＝東証の1/4・RETRACTED の一覧は足さない）。
   新しい関数は __main__ の段より前に置く（段はファイルの最後＝tests/test_tests_layout.py）・助けの関数は _ で始める。
   冒頭の「確かめること」の並びに ⑥⑦⑧ として1行ずつ足す。
5. python tests/run_all.py test_market_holidays -j 1 → OK。続けて python tests/run_all.py（203本 OK の見込み）・python mw.py check（エラー0）。
6. python mw.py sync で送る（--force は使わない＝3 で基準ができているので、ふつうに通るはず。止まったら送らずに出た文を報告）。
   数分後に python mw.py status tests.yml → いちばん上が push・success か。
【報告】2 の指紋が合ったか／3 の下見の件数／足した確かめの関数名／5 の結果／6 の送った件数と Tests の結果
```

- ✅ **追記3（夕方・手元から）**：上の指示文を回した。旧版は `_pull_backup\20261211-manual-market-holidays\` へ・指紋 6bad865 は一致・SYNC_FILES 522→523・auto_pull（d34b8b7）→ 下見 送る0・基準（remote_sha）も記録。足した確かめ＝⑥`test_us_early_closes_follow_the_nyse_pattern`（助け `_nth_thursday_nov`・早仕舞いが0件なら落ちる）⑦`test_us_uk_holidays_are_not_on_weekends`（東証は①にある）⑧`test_events_file_has_no_retracted_entry`（`prune_retracted` で判定・休場が0件なら落ちる）。わざと誤り（2027-12-23 の早仕舞い／土曜の英国休場／取り下げた日の残り）を入れると3つとも落ちた。`run_all` 203本 OK（178秒）・`mw check` エラー0。送信＝1件（12e3ca2・`--force` なし）・Tests push success（run 48721580990）・GitHub と手元は同じ版（blob 97bce35）。クラウドで確かめ：main で `python tests/test_market_holidays.py` 8つとも OK。⑥は「載っている早仕舞いが正しい形か」を見る（載せ忘れは見ない）
## 📦【2026-12-11 退避 11/27 検算の関門】SESSION_HANDOFF の大きさの上限（30KB）のために元の文のまま移した（仕組みの説明は OPERATIONS.md「🔍 検算の関門」・最後の行の 🙋 は 12/11 の手元の報告で済んだ）
### 🔍 2026-11-27（手元）: 検算の関門＝研究の数字の間違いを見つける仕組みを作った（オーナー「間違いを見つける仕組みを作ってください」→「今後＋使用中を洗う」「案1（関門型）」「待たせる」）
- 設計書 `docs/superpowers/specs/2026-11-26-result-audit-design.md`・手順書 `docs/superpowers/plans/2026-11-27-result-audit.md`。道具＝`result_audit.py`（ありえない数字の点検・閾値は `LIMITS`・較正 `recheck/CALIBRATION.md`）・`recount_compare.py`（別の書き方での数え直しの突き合わせ・手順 `recheck/RECOUNT_GUIDE.md`）・`mutate_check.py`（わざと壊す）・`recheck_status.py`（記録の読み書き・`GO_LIVE` 2026-11-27）。記録＝`recheck/audits.json`・`recheck/records.json`（値段なし・送る）
- 関門：新しい登録の結果の行には `点検の指紋`（`mw check`）／合格側は数え直しの記録（一致100%）が無いうちは「🔍 数え直し待ち」＝リスト・地図・メールの絞り（`load_promoted_hypotheses`）・総当たりの MT5 段で使わない（今ある `rl_tf_adx_strong` は例外のまま）／DOCTRINE の新しい ✅・🏅 は `[recheck:研究]` が要る＝**固定オラクル `_doctrine_check.py` に9番の検査を足した（強める変更・設計書の承認＝オーナーの承認）**／見張り番 ⑥b（待ちが出た日から2日だけ Issue）
- ✅ 洗い直し①ADX・②目印C・B候補（J26・J16・J17）・③危険スコア（ゲート4条件＋🔪⚡⚠️の元＝Q13・Q14・Q22）・④決算ゲート（J6・📅?）・⑤（J21💣・J36〔貸借〕・J42 上がりすぎ・J49 罠の目印・前向き J10F・J13F・J17F・J26F・J31F）＝どれも数え直しと一致100%（J-Quants の分は記録も手元だけ）。直した誤り＝`landmine_lab.prev_more`・`jp_markers` のちょうど5倍の丸め／スクリーナーの連騰を研究と同じ陽線の数に／研究の日足の置き場に分割の直し（`_jp_daily_splits.py`・今日の途中の足は入れない）／Q14 の「新規」の判定が pandas 3 で働かず条件を満たす日を毎日数えていた（直して数え直しても判定は6本とも同じ・⚡の列も直した）／📅? の中心を翌営業日に（祝日も飛ばす）／⑤で直した誤り＝25日線の積み上げ和の NaN（`main_field_lab`）・上場来高値の偽の最高値と同じ高値の丸め（`highs_shape_lab`）・境目ちょうど ±10%（`highs_entry_lab`）。J49 の T1・T3 の ✅ は同じ。点検の道具は複数日の結果の幅を日数に合わせた（`result_audit.outcome_days`）
- 残り：J42F・J49F は確定した値がまだ無い（数える行が無い）／OJ5＝✕0と区別できない（198回・点検 error 0）。決めた読み・直した所は `PILLAR_PREREG.md` の各節の「追記（2026-11-27・検算の関門の洗い直し⑤…）」
- ✅ 12/10 夜 invest-ai-info/marketwatch-ai#539＝**作業7・8 の抜けを直した**（11/27 の送り `866952b` に `promotion_list.py`・`screen_judge.py` が無く、テスト2本が約2週間落ちていた→12/11 #544 で全部回す）。🥇 から数え直し待ちを外し 🔍 へ／`apply_mt5` は記録が無いと MT5 の段に進めない。🙋 手元＝`[auto_pull]` がこの2本を「両方で変更」と出したら GitHub 側を採る。全文＝ARCHIVE【2026-12-10 夜 作業7・8】


## 📦【2026-12-11 朝 テストを全部回す Actions】`tests.yml`・`tests/run_all.py`・見張り番・`mw sync` の一言（クラウド・invest-ai-info/marketwatch-ai#544・#547）
- **始まり**：12/10 夜の記録（#540）の「🙋 次の候補（未着手）：tests/ を全部回す Actions」から、提案のカードで始まったセッション。動機＝11/27 の手元からの送り（`866952b`）にテスト2本だけが入り、対の `promotion_list.py`・`screen_judge.py` が入らず、main で約2週間落ちたままだった（#539）。同じ時間に別のセッションも #545 を作っていた → #544 が先に入り、#545 は閉じて #544 を土台に #546・#548・#549 へ（全文＝下の【2026-12-11 テストの段】）
- **#544（squash `c30d250`）**：
  - `.github/workflows/tests.yml`：PR は全部回す／main への push は `**.py`・`tests/**`・`.github/workflows/**` が変わったときだけ（routine の生成データの push では回さない）／毎日 04:43 JST（テストの中に生成データ〔`guides.html`・`*-lab.json` など〕を読むものがあるため。08:57 の失敗の巡回・09:30 の見張り番より前）／手動。`contents: read`＝コミットも push もしない。Python 3.11・部品＝`numpy pandas yfinance openpyxl xlrd holidays certifi pandas_market_calendars pytest`。concurrency は ref ごと・cancel-in-progress
  - `tests/run_all.py`：1本ずつ別のプロセス・4本ずつ・1本の上限300秒。落ちた＝終わりのコードが 0 以外・時間切れ・1本も無い・名前が見つからない。`__main__` の節が無いファイルは pytest で回す（#548 のあとは安全策）。テストに Actions だけの変数（`GITHUB_*`・`RUNNER_*`・`ACTIONS_*`・`CI`）を渡さない＝`auto_pull.is_local_folder` が `GITHUB_ACTIONS=true` で False を返し `test_auto_pull` が CI でだけ落ちる／`test_youtube_live_and_analyze` が `GITHUB_STEP_SUMMARY` に書いてジョブのまとめを汚した。落ちたら `::error` の注記（`failure_patrol.py` はログではなく注記を読む）とジョブのまとめ
  - `check_automation_health.py`：WORKFLOW_CHECKS「テストを全部回す（main）」（72h・warn）＋ `WORKFLOW_BRANCH`（main の実行だけ＝作業中の PR の赤を故障に数えない）。`check_workflow(..., branch=None)`
  - `tests/test_run_all.py`・`OPERATIONS.md` の 🛡️ の表に1行・`drafts/FAILURE_PATROL_GUIDE.md` §2-4 の4（Tests の再現の仕方）・SESSION_HANDOFF
- **#547（squash `eec136e`）**：オーナー「最後に一言挟む変更も」＝`mw sync`（送れたときだけ・失敗と `--dry-run` では出さない）・`mw publish`・`mw deploy` の最後に「🧪 .py・tests/・ワークフローを送ったときは、数分後に `python mw.py status tests.yml` で Tests が success か見る（failure なら…送り漏れを疑う）」。`TESTS_REMINDER`・`_tests_reminder()`。送りそのもの（`sync_to_github.py`）は変えていない
- **確かめ**：このコンテナ（Python 3.11・CI と同じ部品・Actions の変数を付けて）199本 OK（142秒）／3.13・6本ずつも OK／通信を止めても OK（テストは通信に頼らない）／`git status` はきれい。GitHub＝#544 の PR の回 199本 OK（207秒）→ マージ後の main の push の回 199本 OK（181秒）／#547 の PR の回 200本 OK（台本 200本・pytest 0本・141秒）→ main 200本 OK（205秒）。`check_site_consistency.py` エラーなし（警告96件＝main と同じ）
- **途中で分かったこと・つまずき**：
  - 依頼文の「12/10 に196本全部通った」には、何も確かめていない21本が入っていた（pytest で552件。#548 で節を足した）。依頼文の部品の一覧に pytest が無かった（無いと15本が import で落ちる）
  - **PR が衝突（`mergeable_state`＝dirty）だと pull_request の Tests は起動しない**：#547 は待つ間に #546・#548・#549 が main に入って `OPERATIONS.md`・`SESSION_HANDOFF.md` が衝突し、Tests が作られないまま待ちの処理が20分の上限で止まった → main を取り込み（相手の文を残して一言を足す）で解いた。結果を待つ前に PR の `mergeable_state` を見る
  - 文書の大きさの確かめで `declutter_audit.py` を回したら `DECLUTTER_REPORT.md` の日付の1行が書き換わり、`git commit -a` で #544 に入った（中身は同じ・害なし）。確かめで回す道具が書くファイルに注意＝コミットはファイルを名指しで
  - 途中報告で pytest の件数を「512件」と言ったのは数え間違い（正しくは552件）
- 🙋 **手元のセッション用の指示文**（オーナーに渡したものを今の状態にまとめ直した。手元で未実施なら、そのまま貼る）：

```text
【目的】クラウドで GitHub に「tests/ のテストを全部回す Actions（tests.yml）」を足した（#544・#547、別のセッションの
#546・#548・#549。2026-12-11 朝）。手元の PC でも同じ確かめが回ること・取り込みと SYNC の登録が正しいことを確かめる。
読むだけの確認が中心＝テストやコードは書き換えない（落ちたら報告だけ）。
【変わったファイル】.github/workflows/tests.yml・tests/run_all.py・tests/test_run_all.py・tests/test_tests_layout.py（新）・
__main__ の節を足した約30本の tests/test_*.py・check_automation_health.py・mw.py・OPERATIONS.md・SESSION_HANDOFF.md・
SESSION_ARCHIVE.md・drafts/FAILURE_PATROL_GUIDE.md・DECLUTTER_REPORT.md（日付の1行だけ）
【手順】
1. 起動時の [auto_pull] の行で取り込みを確かめる。「両方で変更」は「手元にしか無い行」が0なら GitHub 側を採る・
   1以上なら統合してから送る（--force で押し切らない）。DECLUTTER_REPORT.md はどちらを採ってもよい。
   #539 の promotion_list.py・screen_judge.py が「両方で変更」のまま残っていたら同じ決まりで片付ける。
2. 部品：python -c "import numpy, pandas, yfinance, openpyxl, xlrd, holidays, certifi, pandas_market_calendars, pytest"
   足りないものだけ pip で入れる（pytest は20本が節の中で呼ぶので要る）。
3. python tests/run_all.py（最初の行は「台本 200本・pytest 0本」の見込み・最後の行が「✅ N本中 N本 OK」なら合格）。
   落ちたら python tests/run_all.py <名前> -j 1 で単独でも回し、名前と出力の最後の数行を報告する
   （GitHub の main では全部通っている＝手元だけで落ちるなら Windows や部品の版の違いを疑う）。
   ⚠️ ノートンが Python を止めたり警告を出したりしたら、すぐ止めて報告する（何度も試さない）。
4. 手元の本物の sync_to_github.py の SYNC_FILES に tests/run_all.py・tests/test_run_all.py・tests/test_tests_layout.py・
   .github/workflows/tests.yml があるか。無ければ今ある登録（例：tests/test_screen_judge.py）と同じ書き方で足す
   （手元専用＝これのために送らない）。そのあと python mw.py check でエラーが無いこと。
5. python mw.py status tests.yml → いちばん上が push・completed・success か。
6. 次に mw sync を使ったら、最後に「🧪 … Tests が success か見る」の1行が出るか見る（出たら 5 の行も）。
【報告】auto_pull の結果／入れた部品と版／run_all の最後の行（落ちたものは名前・単独で通ったか・出力の最後）／
SYNC_FILES の4本と mw check の結果／mw status tests.yml のいちばん上の行
```

## 📦【2026-12-11 テストの段】`python tests/x.py` で動いていなかったテストを直した（クラウド・invest-ai-info/marketwatch-ai#546・#548。#545 は閉じた）
- **流れ**：12/10 夜 オーナー「テストを全部回すワークフローも作って」→ このセッションで #545（`tests.yml`・pytest で全部）を作ったが、提案のカードから始まった別のセッションの **#544 が3分先に main に入った**（同じ `Tests`・`tests/run_all.py`・見張り番は main だけ）→ #545 は閉じて #544 を土台にした → オーナー「テスト10件も直して」→ #546 → 「21本も直して」→ #548
- **#545 で分かったが入れなかったこと**：Actions の中では `GITHUB_ACTIONS=true` で `auto_pull.is_local_folder` が必ず False を返すので `test_auto_pull` が CI でだけ落ちる → #544 の `run_all.py` が Actions だけの変数（`GITHUB_*`・`RUNNER_*`・`ACTIONS_*`・`CI`）をテストに渡さない作りで済んでいた
- **#546（10件）**：7本は `if __name__ == "__main__":` の段のあとに `test_` が足してあり、台本で動かすと段の `sys.exit` で止まって一度も動いていなかった（`run_all.py` も段のあるファイルは台本で回すので CI でも）。段をファイルの最後へ移しただけ（空行でない行の並びが同じことを機械で確かめた）
  - `test_build_jp_highs` 1・`test_highs_entry_lab` 2・`test_highs_shape_lab` 2・`test_main_field_lab` 1・`test_research_map` 2・`test_result_audit` 1・`test_yori_forward` 1。10件とも通る
- **#548（21本・552件）**：段が無く、台本で動かすと関数を作るだけで何も確かめずに成功で終わっていた（CI は pytest で回すので見えていた）
  - pytest の形の17本（`tmp_path`・`monkeypatch`・`approx`・`raises` などを使う）＝段で `sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))`：`test_home_v2`・`inject_books`・`oj6`・`oj6_forward`・`sc2_lab`・`sc_lab`・`series_break_lab`・`trade_fill`・`trade_journal`・`trade_methods`・`trade_v4`・`trade_v6`・`kata1_lab`・`s4_record`・`touraku_yahoo`・`trade_twin`・`yutai_edinet`
  - ふつうの4本＝`test_` を全部呼ぶ段（pytest なしで回る）：`test_broker_compare`・`exit_ind_lab`・`inject_ads_detect`・`kata2_lab`
  - もとから `pytest.main` を呼ぶ3本（`site_frame_v2`・`site_pages_v2`・`youtube_live_and_analyze`）にも `-p no:cacheprovider`＝`run_all.py` が台本で回すとリポジトリの一番上に `.pytest_cache` を書いていた（無視の一覧に入っているので害は無いが「読むだけ」と食い違う）
  - `tests/test_run_all.py`（#544）の「本物に pytest の形が1本はある」を「本物は全部台本として回る」に。pytest で回す道は、決まりを破ったファイルのための安全策として `run_all.py` に残す
- **見張り**＝`tests/test_tests_layout.py`（#546 で足し #548 で強めた）：段が無いファイル・段のあとに `test_` があるファイルを落とす。どちらも元の形に戻すと落ちることを確かめた
- **自分で作って直した誤り**：見張りの助けの関数を `tests_after_main` と名付けたら、pytest は「`test` で始まる名前」（`test_` でなくても）をテストに数えるので、pytest で直に回すと error になった。台本でも `run_all.py` でも見えない（#546 の CI は緑のまま）→ #548 で `_tests_after_main` に
- **確かめ**：Python 3.11（このコンテナで新しく作った環境）で `python tests/run_all.py` → 200本全部（台本 200本・pytest 0本）・`python -m pytest tests/` → 2,266件全部（error 0）・`.pytest_cache` を書かない。GitHub では #546 の回が緑、#548 の回は「台本 200本・pytest 0本・132秒・200本 OK」
- **決まり（いま）**：①どのテストにも段を置き、ファイルの一番最後に（pytest の形は段で上の `pytest.main`）②テストのファイルの中の助けの関数は `_` で始める。全文は `OPERATIONS.md` の 🛡️ の表の `tests.yml` の行（③④⑤）
- **手元への影響**：20本が段で `pytest.main` を呼ぶ＝`python tests/x.py` にも pytest が要る（`run_all.py` には前から要る）。次の起動の `auto_pull` で `tests/` の34本（#546・#548 の合計）と `tests.yml` が新しくなる。手元で同じファイルを直していて「両方で変更」と出たら GitHub 側を採る
- 🙋 候補（未着手）：②の助けの関数の名前は決まりだけで、見張る検査はまだ無い（`tests/test_tests_layout.py` に足せる）

## 📦【2026-12-10 深夜 NR7】SESSION_HANDOFF から退避（NR7 の結果を書くために、前の文を元のまま移した）
### 🎲 2026-12-07〜10（クラウド）: 日経225の東京時間の自動売買 NR1〜NR6（全文＝`PILLAR_PREREG.md`「NR1」〜「NR6」・前の節の文は `SESSION_ARCHIVE.md`【2026-12-10 夜 NR6】）
- ✅ NR1〜NR5＝全部 ✕。NR5 で残りかけた「NYが1％超上げた翌朝 9:00 に売り」は **NR5F 前向き**（下の表・12/11 から）
- ✅ 12/10 夜 NR6（NR5 で使っていない材料＝暦・前の日の東京の形・トレンドの位置・ほかの市場の912通り）＝**✅ 1つ：PS3ua-E5＝前の3日とも東京時間が上げたら次の日 9:00 に売り・損切り0.5%だけ・15時まで**（2025〜26 で38回・+199円／回・p 0.0046・別の書き方の数え直し 142/142 一致）。ただし探す期間は弱い（t 1.50・2023年はマイナス）・大きく下げた数日に支えられる。→ 12/10 夜 オーナー「デモで記録して」→ **NR6F 前向きを始めた**（下の表・12/11 から・50回で判定＝約2年半）

## 📦【2026-12-10 夜 作業7・8】検算の関門の「昇格リスト」と「MT5 の段」が抜けていたのを直した（クラウド・invest-ai-info/marketwatch-ai#539・squash `f8c6fe8`）
- **見つかったこと**：`main` で `tests/test_recheck_display.py`（`P.render(..., waiting=...)` で TypeError）と `tests/test_recheck_gate_live.py`（`J.apply_mt5(..., root=...)` で TypeError）が落ちていた。テストの側が正しい＝手順書 `docs/superpowers/plans/2026-11-27-result-audit.md` の作業7（`promotion_list.render`・`main`）と作業8（`screen_judge.apply_mt5`）のコードが無かった。`OPERATIONS.md`「🔍 検算の関門」の止める所の一覧には2つとも載っていた＝文書は正しく、コードだけが抜けていた
- **原因**：11/27 08:21 JST の手元からの送り（`866952b`「sync 32 files from local」）に、テスト2本・`verified_list.py`・`research_map.py`・`generate_technical_alerts.py` など作業7・8 のほかのファイルは入っていたが、**`promotion_list.py` と `screen_judge.py` が入っていなかった**（GitHub 上の最後の変更はそれぞれ 11/21・9/30 のまま）。手元で書いて送り漏れたのか、書かれなかったのかは GitHub からは分からない
- **気づくのが遅れた理由**：テストを全部回す Actions が無い（`research-lists.yml` が回すのは `tests/test_screen_judge.py` だけ）＝11/27〜12/10 の約2週間、落ちたまま誰も見ていなかった
- **直したこと**：
  - `promotion_list.render(plus, screens, now=None, waiting=(), root=None, go_live=None)`＝🥇 には数え直し待ちを外した残りだけ。待ちは 🥇 と 👀 の間の `## 🔍 数え直し待ち（数え直すまで合格として使わない・🥇 に上げない）`（文面は `verified_list` と同じ・待ちが無ければ節を出さない）。`main()` は `verified_list.split_waiting` で分けてから組み立てる（それまでは記録が無くても全部 🥇 に入る作り）。🔬 の候補は `is_waiting(item["id"], item["since"])` なら「・🔍 数え直し待ち」
  - `screen_judge.apply_mt5(rec, cid, r, dates, decided_on, root=None, go_live=None)`＝使い始めの日（11/27）以降の候補は、数え直しの記録が無ければ `SystemExit`（MT5 の段に進めない）。判定の数字（件数200・95％の幅・偽薬など）は変えていない。研究の名前は候補の `id`
  - 生成物（`promotion-list.md`・`verified-list.md`）は手で書いていない。`research-lists.yml` は `recheck/records.json` と `promotion_list.py` の変更で既に動く＝ワークフローの変更なし
- **確かめ**：`main` を取り込んだあと `tests/test_*.py` 全196本が通る・`check_site_consistency.py` エラーなし（警告95件＝`main` と同じ）。見本の数字で J9F（12/01 合格・記録なし）は 🔍 だけ、J4F（11/20＝使い始めより前）は 🥇、候補に印、を目で確かめた
- **いまの表示への影響**：無い。プラスは NR6-Q1 だけで、数え直しの記録（142/142 一致）があるので 🥇 のまま。待ち0件・`m6`/`m7` の候補0件
- **手元への影響**：新しい総当たりの候補は、別の書き方で数え直して `recheck/records.json` に記録してからでないと `apply_mt5` が止まる。🙋 次の手元の起動で `[auto_pull]` が `promotion_list.py`・`screen_judge.py` を「両方で変更」と出したら、GitHub 側（#539・テストが通る版）を採る（手元の古い版を `--force` で送らない）
- ✅ 12/11 次の候補だった「`tests/` を全部回す Actions」は invest-ai-info/marketwatch-ai#544 で入った（`tests.yml`＋`tests/run_all.py`・見張り番は main だけ）。そのとき分かった「`__main__` の段のあとに足したテスト10件（7本）が台本でも CI でも一度も動いていなかった」は #546 で直した（段を最後へ・`tests/test_tests_layout.py` が見張る）。段が無く `python tests/x.py` で何も確かめずに通っていた21本（552件）は #548 で段を足した（pytest の形の17本は `pytest.main`・ほかの4本は `test_` を全部呼ぶ段・見張りは段が無いファイルも落とす・もとから `pytest.main` の3本にも `-p no:cacheprovider`＝`.pytest_cache` を書かない）。同じ目的で作った #545 は #544 と重なったので閉じた

## 📦【2026-12-10 夜 J10b】SESSION_HANDOFF の「📸 朝の板の答え合わせ」から退避（判定済みの行・元の文のまま）
- **J10b ✅ 判定済み（11/13・20営業日・382件・登録どおり1回だけ・固定）**：|8:59 の窓| − |寄りの窓| の平均 **+1.13%**（95%の幅 +0.92〜+1.34%）→ **「8:59 の気配の窓は寄りまでに縮みやすい」**（`j10b_records.py status` が判定して `j10b-records.json` の `verdict` に固定）。読むだけ（問い2）＝気配の外の板が上だけ空いていた47件中24件が上へ・下だけ空いていた34件中17件が下へ＝**空いた向きは寄り→9:30 の向きの手がかりにならない**。内訳（日ごとの件数・Yahoo で代えた日）は `SESSION_ARCHIVE.md`。研究の地図・検証中リストからは判定が出たので自動で消える（`research_map.py`）。✅ **11/13 オーナー「両方とも進めてください」**＝①**点検表⑤に1行**（`MY_TRADING_RULES.md`「📏 8:59 の気配も、寄りでは前の日の終値の側へ縮みやすい」＝気配で付けた A・B は仮・寄りの前なら買わない側・寄り値を見られるなら決め直す）＋朝のメールの説明文（`jp_markers.GUIDE`）にも1行②**検証済みリストに新しい節「📏 気配・注文の動き方の問い」**（`verified_list.OBSERVE_SOURCES`＝J10b と、判定が出たら J46 も自動で載る・`research-lists.yml` は `j10b-records.json` の更新でも動く・テスト `tests/test_verified_list_observe.py`）。**J46 は続く**＝**622件・33営業日**（11/2 からは多くの日が1銘柄を外した19件＝日ごとの数は `j10b-records.json`）＝1000件まであと378件（1日19件で約20営業日＝年末年始の休みをはさんで1月中旬ごろ・判定は1回だけ・途中の平均は出さない）。8:59 の板（時刻入り）の中値を `--mid857` に入れる運用（10/13 から）。始値と 9:30 は 9:30 過ぎの「市況」の画面。作業用の値段はスクラッチだけ＝リポジトリには比率だけ

## 📦【2026-12-10 夜 NR6】SESSION_HANDOFF から退避（NR6 の結果を書くために、前の文を元のまま移した）
### 🎲 2026-12-07〜10（クラウド）: 日経225の東京時間の自動売買 NR1〜NR5＝全部 ✕（全文＝`PILLAR_PREREG.md`「NR1」〜「NR5」・`SESSION_ARCHIVE.md`【2026-12-07 NR4】）
- ✅ 12/10 NR5（勝てる入口の総当たり・1日1回・入口138×出口6＝828通りを 2021〜24 で選び 2025〜26 で1回確認）＝✕。探す期間で偶然を超えた候補 0。確かめる期間でもプラスは「前の晩のダウ／ナスダックが1％より上げた翌朝 9:00 に売り」の2つだけ（+28円・+20円／回・0と区別できない）。`nikkei-entry-search.md`
- ✅ 12/10 夜 オーナー「デモで粘り強く記録」→ **NR5F 前向きを始めた**（下の表・12/11 の東京から・腕ごとに100回で判定＝2〜3年）

## 📦【2026-12-10 退避】SESSION_HANDOFF の大きさの上限（30KB）のために移した節（元の文のまま）
## 🎲 2026-12-07（クラウド）: NR1〜NR4 日経225の東京時間に入ってすぐ入り直す＝でたらめ・幅25通り・入る理由・指値・前の晩のダウの逆のどれも ✕ 費用後マイナス（オーナー「でたらめにエントリー…検証して」→「幅を変えて」→「入る理由・費用を下げるを試して」→「ダウが上げたら売りのみ・下げたら買いのみ」）
- NR1（利確100・損切り50）＝費用前 ≒ 0・費用後 −6円／回（理屈どおり）。NR2（幅25通り）＝25通りとも ✕（最良 −3.0円／回）。NR3（9:30から・朝の向き／直近30分の向き／表裏 × 成行／指値）＝125とも ✕。**直近30分の向き・成行だけ費用前が基準より +0.5〜+8円**（利確300・損切り300 で費用後 +1.6円／回だが幅 −14〜+16・年ごとにばらばら）。朝の向きはほぼ効かない。**指値は逆選択で成行より悪い**（費用前が理屈の −5円より下）。読むだけ：いつも売り（−4.8円）はいつも買い（−6.0円）より良い（東京時間は下がりやすい？・年で入れ替わる）。NR4（ダウの逆）＝50とも ✕・ダウを見てもいつも売りとほぼ同じ（上げた翌日の売りは効くが、下げた翌日の買いは効かない）
- 数字＝`nikkei-random-lab.md`・`nikkei-width-lab.md`・`nikkei-edge-lab.md`・`nikkei-dow-lab.md`・登録＝`PILLAR_PREREG.md`「NR1」〜「NR4」。日経の1分足は 2021年から（2016〜2020 は値が止まる時間が多い）。全文は `SESSION_ARCHIVE.md`【2026-12-07 NR1】〜【NR4】
## 🌊 2026-11-11〜12（手元・クラウド）: 為替5分足の「オーナーの裁量の形」＝TB・FL・FLC ほか（FLM・FLH・FLX・FLP・FLK・FLW・FLS・FLT）とも数え終わってストップ（全文は `SESSION_ARCHIVE.md`【2026-11-12 退避】・【2026-11-12 退避②】・【2026-11-21 退避】・FL の細分化は `RESEARCH_LABS.md` の FLC の行）
- **データ**：7ペア（円の4つ＋ユーロドル・ポンドドル・豪ドル米ドル）の1分足（Dukascopy・2017-01〜2022-05）が手元の `C:\mt5run\duka_fx\<ペア>`（取り方＝`fx-min-fetch.yml` → `gold_bars.py pull --prefix fx-min-`）
- **PS**（人の心理が動く場所・クラウド）：**封の Dukascopy 1時間足 2012-01〜2024-10 は開けていない**（`PILLAR_PREREG.md`「PS」）
- **オーナーの好み**：結果は通貨×時間帯の勝率と期待値（pips）の表で（最初から付ける）。**まだのこと**：裁量そのものの成績を数える（MT4 の口座履歴を `style_diagnosis.py` で読む案＝オーナー「また後にして」）
## 🔧 2026-11-19（クラウド）: 株式分割・単位のずれで日本株の数字が狂うのを直した（キーエンス 6861 の 1→5 ほか）。全文は `SESSION_ARCHIVE.md`【2026-11-21 退避】
- **知っておくこと**＝Yahoo は分割を何か月も直さないことがある（しまむら 8227 は9か月）・値段の単位が10倍／100倍ずれる日もある＝日本株の日足・月足は `jp_splits.py` を通す（`RULE_VERSION` 7・決まりは `PILLAR_PREREG.md` 末尾「データの直し」・テスト `tests/test_jp_splits.py`）
（「知っておくこと」は OPERATIONS.md「🛡️ コードが強制しているルール一覧」に1行で残した）

## 📦【2026-12-08 アクセス減】アクセス数が減った原因の調べ（クラウド・オーナー「タイトルを変えてから減った…研究日誌の成果が上がらないのとデザインに問題があるのでは」）
- **前提**：GA4（10/8〜11/4）＝本当の読者は検索（約1,600セッション/28日）・「直接」1,431 は平均7秒＝ロボットの見込み（【2026-11-12 退避②】）。クラウドからは GA4・Search Console の今の数字は見られない
- **同じ時期に重なったこと**：11/5 全ページ改名（`<title>` の末尾）／11/5〜11/14 新しいトップ（本文 6,196字→2,962字・ページ内リンク 76→42）／**11/10〜11/24 Google 11月コアアップデート**（金融など YMYL で動いたという報告）／11/15 全ページの見た目をトップに／11/18 研究日誌を「毎日の新しい方法」に／11/21 J-Quants の結果を公開から外す／12月のコアアップデートが予告済み（12/8 時点で始まった発表は見当たらない）
- **変わっていないこと**：VIX の記事は本文・見出し・説明文・構造化データの見出しが改名前と同じ（変わったのは題名末尾のサイト名・og:site_name・author/publisher の名前・上の枠）／sitemap 572→676 件・消えたページ0／主な記事に noindex なし／記事は11月 約100本・12月 8日までに28本と出続けている
- **デザイン**：スマホ（幅390）で記事の題名の位置は改名前 743px（最初の画面の外）→ 今 369px。トップの最初の画面も見出し・数字・ボタンが入る＝検索の数を減らした線は弱い
- **研究日誌**：12/2〜12/8 の7本のうち6本が「月曜に安値近くで終わった株価指数を…」の言い換え。10文字の並びの共通割合＝#172 と #173 65%・#171 と #172 56%・#170 と #173 53%・#161 と #173 30%／#152・#140 と #173 は 3%。研究日誌の題名で検索する人はほぼいない＝成績そのものが検索の数を減らす線は弱いが、似た回の連続は Google の「量産」の評価に響きうる
- **自動記事**（10月〜・検索に出すもの）：ニュース66・企業66・研究日誌59・エントリー20 ほか＝サイトの約3分の1
- **計測**：GA4 のタグが無いのは research-list.html・youtube-summary.html の2本だけ（youtube は改名前から無い＝原因ではない）→ 対策Aで直した
- **切り分けのやり方（オーナーの番）**：① GA4「集客→トラフィック獲得」を 10/8〜11/4 と 11/10〜12/7 で比べ、チャネル（Organic Search／Direct）ごとに見る ② Search Console「検索パフォーマンス」を 10/8〜11/4 と 11/25〜12/7（11月の更新の後・12月の更新の前）で比べる（1日あたり・ページ／クエリのタブ）。読み方＝減ったのが Direct で数秒→ロボットが減っただけ／表示回数は同じでクリック率だけ下がった・旧名での検索だけ減った→改名／表示回数も掲載順位も解説記事全体で下がった→コアアップデート（対策B）／特定の記事だけ→その記事の手直し。自分の閲覧を数えないアドオンを入れたなら、そのぶん減って見える
- **対策B（未決・オーナーの判断）**：B1 研究日誌＝案1 毎日の記録は続け、ほぼ同じ回は noindex にして週1回の検索向けのまとめ／案2 同じ方法の条件違いは1つの記事に表で書き足す（1つの方法＝1ページ）／題名に検索の言葉（「株価指数」→「日経平均・S&P500」、「売られ過ぎ」→「RSI 30以下」・やさしい日本語の検査〔固定〕と両立するか先に確かめる）。B2 自動記事の棚卸し＝3か月ほぼ表示0の記事を noindex かまとめ（6月の AdSense の対応と同じ手順）。B3 「通じなかった」は他に無い材料＝「よく聞く〇〇は本当に勝てる？」の形（例 #157 RSI 30 で買う・1,490回）。デザインと名前は戻さない（12月の更新と重なると何が効いたか分からない）
- **結果（12/9 手元・GA4 と Search Console を画面で読んだ）**：
  - GA4 チャネル（10/8〜11/4 → 11/10〜12/7・セッション〔平均エンゲージメント時間〕）＝合計 3,166→2,120（49秒→33秒）／Direct 1,430→1,180（7秒→5秒）／Organic Search 1,630→889（1分24秒→1分10秒）／AI Assistant 69→11／Unassigned 26→11／Referral 19→12／Organic Social 1→18（t.co 1→17）
  - 参照元＝**bing/organic 1,487→834**（1分27秒→1分11秒）・google/organic 60→14・duckduckgo 37→23＝「Organic Search」の9割以上が Bing。Bing の入口で減った上位＝**guide-nisa 507→82**・(not set) 152→85・vix 48→18・index 75→48・guide-news-2026-10-26-boj-october-30-preview 18→1・guide-settlement-cycle 31→16・guide-news-2026-10-17-indonesia-msci-ihsg 13→0・guide-market-cap-float 12→2・guide-tse-trading-unit 15→6・guide-proverb-mikiri-senryo 12→3（増えた＝guide-bonds-interest-rates 97→120）。まとまりで＝guide-news 52本 113→70・guide-tse 73→33・guide-proverb 44→80・guide-signal-lab 0→2
  - Bing の週ごと（10/1 から7日ずつ）＝guide-nisa 154・139・168・127・75・54・34・22・8（10/24 まで1日 15〜33 → 11/14 から 1〜5）。guide-nisa を除いた Bing は1日あたり 10月 33〜42・**11/5 の週 41.1（改名の週も落ちていない）**・11/12 の週から 26.7・28.1・25.4・23.8。guide-nisa の 10/23 の変更＝枠の CSS とヘッダーのアイコンだけ（本文・題名・説明文は同じ）
  - Search Console（ウェブ・11/25〜12/7＝13日 と 10/8〜11/4＝28日）＝クリック 6 と 26（1日 0.46 と 0.93）・表示 1,274 と 2,037（1日 98.0 と 72.8）・CTR 0.5% と 1.3%・順位 16.3 と 16.2。後のクリック6は全部 charts.html（前 8）。3か月の合計クリック 61
  - Search Console 表示が減ったページ（前28日→後13日）＝guide-news-2026-10-08-topix-reform-nikkei-drop 139→0・guide-dow-theory 64→0・guide-company-5801-furukawa 56→0・guide-compound-sim 52→0・charts 113→29・guide-tse-market-segments 47→0・guide-stochastics 31→0・guide-tse-shareholder-voting 26→0・guide-news-2026-10-24-mega-earnings-week 21→0・guide-company-4689-lycorp 21→0。クエリ＝投資 複利 シミュレーション 18→0・ダウ理論とは 15→0・ダウ理論 14→0・ダウ 理論 と は 13→0・米国株 歴史 14→1・site:marketwatch-jp.com 11→0・cryptowealth 詐欺 11→0・ダウ理論 とは 7→0・東証プライムとは 6→0・ミシシッピ州 中間選挙 5→0（クエリの表に出るのは表示の約2〜3割・クリックは前1件だけ）。旧名の検索＝marketwatch 2→6・マーケットウォッチ 7→5（クリック0）
  - 読み方に当てはめると＝Direct はロボットが減った／改名は当たらない（改名の週に Bing は落ちていない・guide-nisa は改名前から下げ・旧名の検索は減っていない。Google の CTR はクリックが少なすぎて読めない）／コアアップデートも当たらない（Google の表示は増え順位は同じ・Google は検索の読者の 2〜4%）／**特定の記事だけ＝guide-nisa の Bing が当たる**＋Bing のほかのページも11月中ごろからゆるく約3割減（原因は Bing Webmaster Tools が無いと分からない）。研究日誌・自動記事は前後とも検索の読者がほぼいない＝減った原因ではない
- **guide-nisa（12/9 手元）**：Bing Webmaster Tools は未サインイン＝検索語と順位はまだ見られない。代わりに Bing の今の検索結果を1回だけ見た（前と比べられない目安）＝「新NISA 成長投資枠 使い分け」9位・「新NISA 完全ガイド」25位・「新NISA とは」「成長投資枠 とは」「つみたて投資枠 とは」「新NISA 1800万 使い切り」は上位45件に無い。上位の他社は題名に「2026年最新」「改正」。今の guide-nisa＝題名【2026年版】・最終更新 2026-05-04 のまま・本文 約5,900字・**こどもNISA（2027-01-01 開始・つみたて投資枠の商品・年60万円・保有600万円・18歳でつみたて投資枠へ移る＝大和総研の解説で確かめた）の話が無い**。手直し案＝①こどもNISA の節を**先に**足す（法律で決まっている・1/1 開始の前に調べる人が増える・金融庁の資料に当たる）。題名の年・説明文の「2024年スタート」・最終更新の日付もこのとき直す（中身を変えずに日付だけ新しくしない）②令和9年度の税制改正大綱（12月下旬の見込み）が出たら、決まった点だけ1行足す（金融庁の要望＝1,800万円の枠の当年中の復活など＝要望の段階で決まっていない）③直したら Bing Webmaster Tools で URL を送る。公開の前に compliance-reviewer。Bing の検索語が見られたら、足す節の言葉をそれに合わせる
- **Bing Webmaster Tools（12/9 12:30 手元・画面で読んだ）**：オーナーが 12/9 にサインイン（Search Console から取り込み・sitemap.xml＝12/9 取り込み・成功・URL 678）。**検索パフォーマンスは「48時間待って」で空**＝12/11 昼より後に読む（6か月分あるはず＝10/25 の前後を比べられる）。URL検査 guide-nisa＝インデックス登録に成功・発見 2026-05-20・**最終クロール 12/9 06:32＝こどもNISA の章を足す前の版**・SEO の問題なし・マークアップ2種類。キーワードリサーチ（国＝すべて・2026-09-09〜12-06 の表示回数）＝**こどもNISA 33.9K／新NISA 4.5K／nisa 53.8K**。こどもNISA の関連＝子供nisa 4.7K・楽天証券 こどもnisa 3.1K・こどもnisa いつから 2.6K・sbi証券 こどもnisa 2K・こどもnisa 金融庁 2K・子どもnisa 1.9K・こどもnisa 楽天証券 1.1K・こどもnisa 贈与税 1K・キャンペーン 746・ゆうちょ銀行 596（全46件）。新NISA の関連＝いつから 1.9K・わかりやすく 1.1K・新ニーサ 899・限度額 732・シミュレーション 724・成長投資枠 706・始め方 440。こどもNISA の上位10＝銀行・証券（みずほ・三菱UFJ×2・野村・楽天・SMBC日興・りそな）と専門サイト（kodomo-nisa.jp×2・gfs）。新NISA の上位10＝楽天×2・金融庁・政府広報・個人の解説サイト（「2027年はどう変わる」「2026年最新版」など）
- **対策A（12/8・invest-ai-info/marketwatch-ai#522）**：トップに「テーマ別に読む」18本／about.html に旧名の1行／GA4 のタグ2ページ＋`check_ga4_tag`。構造化データの alternateName に旧名を入れる案は取りやめた（弁護士論点⑫＝商標）
- SESSION_HANDOFF「🏁 2026-11-05」節の「残っていること」から済んだ1項目を移した（元の文）：／トップの前日比の誤り（Yahoo の日足の抜けで2日前比になる）＝11/5 に直っている（`choose_prev_close`・`tests/test_price_prev_close.py` 18件が通る＝11/12 に確かめた）
- 出典：Google 11月コアアップデートの期間＝Search Engine Roundtable・Rank Math の記事／12月の予告＝Search Engine Roundtable・Search Engine Journal（12/8 に調べた）

## 📦【2026-12-07 NR4】日経225：前の晩のNYダウが上げたら東京時間は売りだけ・下げたら買いだけ（SESSION_HANDOFF の同じ日の節の全文）
- オーナー「前日のニューヨークダウが上げて終わったときは東京時間で売りのみ、下げて終わったときは買いのみでエントリーするパターンを検証してください。いろんな利幅と損切りでお願いします」（いつも売り／いつも買いの報告のあと）
- 事前登録 `PILLAR_PREREG.md`「NR4」（道具 `nikkei_dow_lab.py`・指紋 `72df3a620c29`・PR #518）→ check（実行 47825150165・売りの日 750・買いの日 665・NYの休みで前の晩を使った日 37）→ 件数を登録に書き足す（PR #519）→ run（1回目は点検 A6 の理由が無く数える前に止まり、登録に先に書いた理由で2回目＝実行 47826547063・点検の指紋 `b23cffd6068a`）
- 見ないで決める＝売りの日の割合をダウの逆とそろえて（53.0%）でたらめに選ぶ期待値（売りが多いだけの得をダウの手柄にしないため・登録の前に決めた）
- 結果＝Q1 費用後・Q2 見ないで決めるとの差の50とも ✕。費用後の最良 利確200・損切り50 −3.7円／回。差は25通りともプラス（+0.1〜+6.1円）だが0と区別できない。ダウが上げた翌日は25通りとも売り＞買い・下げた翌日の買い＞売りは17通りだけ＝ダウを見てもいつも売りとほぼ同じ
- 図（クラウドの一時フォルダ・報告にだけ使った）＝幅25通りの表・4つの組み合わせ・6年の積み上げ・25通りの積み上げ・いつも売り／いつも買い／同じ向きとの比べ・買いの日の例2つ（2023-11-22・2023-11-28）

## 📦【2026-12-07 退避】SESSION_HANDOFF の大きさの上限（30KB）のために移した節
## 🏔️ 2026-10-28（クラウド）: J49 ＝ ✅ 2（T1・T3）・✕ 9・保留 1 → J49F で前向き（`highs-entry-forward.yml`）。全文は `SESSION_ARCHIVE.md`【2026-11-06 退避③】
- ✅ 11/21 オーナー決定：J49 の ✅ 2つ（T1・T3）を**自分用の朝のメールに参考の印**として載せた（`highs_entry_forward.mail_marks`・夕方の `build_jp_highs.py` が台帳の更新のあとに作る・サイトには出さない）


## 📦【2026-12-07 NR3】日経225で入る理由を足す・指値で費用を下げる（SESSION_HANDOFF の同じ日の節の全文）
- 依頼：NR2 の報告のあと、オーナー「そしたらその二つを試してみてください」（報告の次の2案＝①入る理由を足す ②費用を下げる〔指値〕）
- 道具＝`nikkei_edge_lab.py`（部品 `nikkei_width_lab.py`・`nikkei_random_lab.py`・3つ合わせた指紋 `eae36cfd3640`）・`nikkei-edge-lab.yml`（値段は NR1 の cache）・テスト `tests/test_nikkei_edge_lab.py` 11本（表裏・成行を 9:00 から回すと NR1・NR2 の流れと一致・作り物のでたらめな値動きで成行の費用前≒0／指値≒−5円）。PR 510（登録）・511（check の件数）
- 決まり：9:30 から。向き＝朝の向き（9:00 始値→9:29 終値）・直近30分の向き（今の足の始値と30本前）・表裏。注文＝成行（費用 6円）・指値（1分ごとに始値に置き直し、さらに5円抜けたら約定・約定した足の利確は数えない・手数料 1円）。幅25通り・すぐ入り直す・30分休む・15時は NR2 と同じ。5つの問い×25＝125・99.96％・日の引き直し 50,000回
- check（実行 47800626698）：1415日・A2 の形 0・1度に1つ ○・点検に通す取引 833,068・指値の待ち 平均 0.3〜0.5分 → run（実行 47801525739・A6 だけ先に書いた理由）・点検の指紋 `cfc6acbe97aa`
- 結果：5つとも ✕。Q1 朝・成行 最良 −4.5円／回（基準との費用前の差 −0.7〜+1.1）。Q2 直近・成行＝基準より費用前 +0.5〜+8.2円・利確300・損切り300 で費用後 +1.6円／回（幅 −14.1〜+16.3・2,749回・1日1.9回・半分が15時で手じまい・2025 −11.1／2024 +7.7）。Q3 表裏・指値＝費用前 −4.6〜−8.6円＝成行と同じかもっと悪い。Q4・Q5＝指値の不利さを向きで埋めきれない（Q5 最良 −1.3円／回）
- 読み：入る理由は「直近30分の向きに乗る」だけが効く兆し（続きやすさ）だが費用 6円を確かに超えない。指値は東京時間の日経が数分の単位で続きやすい側なので逆選択で不利。次に考えられること（登録はまだ）＝直近の向きを長く持つ形（1日1〜2回・15時まで）を別の期間・前向きで確かめる／指値は実際の約定（ティック・歩み値）でしか確かめられない

## 📦【2026-12-07 NR2】日経225にでたらめに入る・利確と損切りの幅を25通りに（SESSION_HANDOFF の同じ日の節の全文）
- 依頼：NR1 の報告のあと、オーナー「理角と尊厳の幅を変えて検証をしてください」（＝利確と損切りの打ち間違いと読んだ）
- 道具＝`nikkei_width_lab.py`（部品 `nikkei_random_lab.py`・2つ合わせた指紋 `2205872f52ef`）・`nikkei-width-lab.yml`（値段は NR1 の cache）・テスト `tests/test_nikkei_width_lab.py` 8本（幅を引数にした取引が NR1 と一致・100／50 の升が NR1 の5つの腕と一致・どの幅でも理屈どおり）。PR #507（登録と道具）・#508（件数）
- check（実行 47794285721）：利確100・損切り50 は 16,384回＝NR1 と同じ・A2 の形 0・1度に1つ ○ → run（実行 47794840508・A6 だけ理由）＝判定。**道具の確かめ＝100／50 の升は Q1 −5.97円・Q2 −5.69円で NR1 と一致**
- 結果（費用 6円／回・99.9%の幅・50の問い）：**Q1 いつも買い＝✕ マイナス 18・✕ 0と区別できない 7（広い幅で回数が少ない・点の数字は −5.0〜−9.7円／回）／Q2 表裏＝✕ マイナス 25**（いちばん良い 利確300・損切り100 −3.03円／回〔−5.38〜−0.59〕）
- 読むだけ：①Q2 の費用前は 利確＞損切りほどプラス（利確300・損切り100 で +2.97円／回・利確300・損切り50 で +2.43円）、損切り＞利確ほどマイナス（利確100・損切り300 で −2.78円）＝**値動きが続きやすい**形（でたらめの値動きなら全部0）。ただし費用 6円に届かず、費用0円でも最大 +3円。②Q1 いつも買いは費用前もほぼマイナス（損切りが広いほど悪い・2021年が特に悪い）＝東京時間の中は上がっていない（夜の上げは入らない＝R7）。③1日の負け（ミニ1枚）は 利確50・損切り50 の −1.28万円から 利確300・損切り100 の −1,282円まで＝回数（19.8回〜4.2回／日）で決まる。④利確50・損切り300 は利確の割合 88% でも −7.96円／回＝勝率が高くても儲からない。⑤表裏の200通りのうちプラスで終わった並びは、狭い幅で 0%・広い幅で最大 9%（利確300・損切り300）＝回数が少ないと運で勝つ並びが出る。⑥同じ足で両方は最大 0.81%（50／50）＝良いほうに読んでもマイナス
- 読み：幅を変えると「負け方」（回数・勝率・1回の大きさ）は変わるが、「負けるかどうか」は変わらない。日経225の東京時間には、利確を損切りより広くした向きにわずかな続きやすさがあるが、先物ミニの費用（1回 約6円）より小さい

## 📦【2026-12-07 NR1】日経225にでたらめに入る（SESSION_HANDOFF の同じ日の節の全文）
- 依頼：オーナー「日本株の完全自動売買は可能ですか」への答え（仕組みはある・足りないのは費用のあとも勝てる決まり）を受けて「日経平均先物で 東京時間のみで とりあえずでたらめにエントリーをしてみて 100円上がったら利確 50円下がったら損切り…さらに50円下がって損切りしたら一旦30分停止して、またエントリーを繰り返したらどうなるか検証してください」→「そのまま進めてください」
- 道具＝`nikkei_random_lab.py`（最後の指紋 `fa43abca969f`）・`nikkei-random-lab.yml`（手動・mode=check／run／diag・年ごとに Dukascopy の1分足を actions/cache 〔nkr-bars-<年>-v1〕に置く）・テスト `tests/test_nikkei_random_lab.py` 18本・`tests/test_nikkei_random_diag.py` 3本。PR #498（登録と道具）・#500（diag）・#501（追記①）・#502（件数）・#503（diag で点検の1件を見る）・#504（追記②）・#505（件数）
- 流れ：check① で足りない日 18.58%（上限2%）→ diag で値段の大きさは ^N225 と全年一致・2016〜17年は 9:00〜9:59 が止まる・2017-03〜2018-03 はほぼ動かない・2019年は午後が止まりがち → **追記①**＝「2%以下になるいちばん早い年の初め」＝2021-01-04（28／1443＝1.94%）→ run① が result_audit **A2（error）**で停止（結果は書かれず）→ 名指しの1件＝2024-10-10 の 9:00〜9:11 に値が止まっていた所（取引量0）で買い、9:12 に219円下で動き出して −4.51R → **追記②**＝入るのは値が動いた足の始値だけ → check③ → run②（A6 だけ理由を渡す＝2026年の回数は日経が約6.3万円で1分足の幅の中央40円のため）＝判定
- 結果（費用 6円／回・98.33%の幅）：Q1 いつも買い 16,384回・費用前 +0.001R・費用後 −0.119R（幅 −0.146〜−0.093・前半 −0.104／後半 −0.126）＝✕ 費用後マイナス／Q2 表裏 200通りの平均 費用前 +0.006R・費用後 −0.114R（−0.121〜−0.107）＝✕ 費用後マイナス・200通りすべてマイナスで終わった／Q3 休みあり−休みなしの費用前の差 +0.093R／日（−0.229〜+0.437）＝✕ 差なし（費用後は +1.48R／日＝1日の回数が 23.1→11.6 に減るため）
- 読むだけ：利確 30.3%（利確か損切りで終わった中では 32.5%＝理屈の 1/3 に近い）・いつも売り −0.097R・同じ足を利確と読む上限 −0.109R・費用0円で ±0・11円で −0.22R。ミニ1枚で1日 約 −6,900円・6年の合計 約 −978万円・いちばん深い落ち込み 約 −991万円・負けた日 61%（マイクロ1枚なら1/10）。2026年は1日25回（日経が高く1分足の幅が大きい）
- 読み：日経225の東京時間の 50〜100円の幅の値動きには、でたらめに入って取れる癖は無い（費用前 ≒ 0）。決まりの「やめどき（30分休む）」でも期待値は作れない。結果を決めるのは費用（1回 約6円）×回数＝完全自動にしても、入る理由（優位性）が無ければ費用の分だけ確実に負ける

## 📦【2026-12-10 SESSION_HANDOFF から退避】 💱 2026-11-16 昼（クラウド）: オーナーの FX の「型1」（クロス円がそろって東京時間の安値を割る → 戻り売り）を控えた＝**型の決まり・実例（11/16〜11/18）・口座の記録・悪い例は `memory/07_fx_setups.md`**。過去で KT1・KT2 として数えて ✕（上の節）。残り＝逆張りの型（未確認）。全文は【2026-11-21 退避】

## 📦【2026-12-07 SESSION_HANDOFF から退避】 💱 2026-11-17 夜（手元）: KT1（オーナーの型1）と KT2（一気版）を登録どおり1回ずつ数えた＝4つの腕とも ✕（ストップ・検証済みリストへ）。数字は `PILLAR_PREREG.md`「KT1」「KT2」・図解は手元の `research/oikawa/kata1-explain.html`・`kata2-explain.html`。全文は【2026-11-21 退避】

## 📦【2026-12-07 SESSION_HANDOFF から退避】 🔗 2026-11-10 夜（クラウド）: hot-assets のランキングの各銘柄の下に「値動きの原因になりそうなニュース」を出した（`build_rank_news.py` → `jp-rank-news.json`＝SYNC禁忌・AI 不使用・最大3本＋株探の一覧。Google ニュースはクラウドのセッションから届かない＝Actions からは届く）。全文は `SESSION_ARCHIVE.md`【2026-11-12 退避②】

## 📦【2026-12-07 SESSION_HANDOFF から退避】 🚀 モメンタム投資（10/8 夜〜）＝J42・R11 とも ✕ で**区切り済み**。残るのは J42F の前向きの記録だけ（下の一覧）。全文は `SESSION_ARCHIVE.md`【2026-10-18 退避】

## 📦【2026-12-07 SESSION_HANDOFF から退避】 🏔️ 2026-11-03（手元）: J47・J50 を1回ずつ数えた（結果は手元だけ＝日本株の財務〔J-Quants〕を使うため、データの利用条件で公開しない・2026-11-21〜。記録は手元の `research/jq-results/`）

## 📦 J10b・J46 の内訳（2026-12-03 に SESSION_HANDOFF「📸 朝の板の答え合わせ」節から移した）
- J10b（判定済み 11/13・382件）の内訳＝10/13〜11/13（10/13 16件・10/28 8件・11/12 と 11/13 は19件・ほかは20件・10/27 は始値と 9:30 を、11/9 は4銘柄を、11/11 は1銘柄を、**11/13 は19銘柄とも** Yahoo で代えた）。J46 の日ごとの件数＝11/2 はミスミ・11/6 は東京精密・11/9 は F&LC・11/10 は KOKUSAI〔S高の気配〕を外した19件・11/12・11/13・11/16・11/17・11/18・11/19・11/20・11/24・11/25・11/26・11/27・11/30・12/1・12/2・12/3・12/4・12/7 は19件・12/8 は SWCC〔S安の気配〕を外した18件・12/9 は19件・12/10 はエア・ウォーター〔S高の気配〕を外した18件・12/11 は19件・12/14 はりそな〔S安の気配〕を外した18件（J46 659件・35営業日・あと341件）

## 📦 2026-12-25 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/25 の1行の全文・最初からここに書いた）
- **12/25（金）＝ほぼ横ばいの朝（1306 8:59 の気配 +0.06%→寄り +0.10%・寄り→9:30 −0.27%・米英は休場）。一覧がいつもと違う**＝12/23 にサイトのランキングを外したため、楽天のランキングから拾った薄い小型株と ETF が中心（前の日の売買代金が10億円を超えたのはエスコンだけ・1億円以上は6）。8:59 の仮の A 3 のうち寄りで残ったのは2＝キャスター +3.85→+3.15・NFダウヘッジ有 +1.29→+1.19（ETF＝形だけ）。バッファローは +2.00→+0.97 でぎりぎり外れた（買わない側に倒す）。寄りで確定した目印は **A 2・B 0・C 7**（タカノ 25.2倍・ツクルバ 22.8・ジーネクスト 17.5・相模ゴム 14.5・メディシノバ 14.4・エスコン 13.5・表示灯 6.9。共栄セキュリティー 5.4倍は 9:30 まで寄らず）。5倍の手前＝ICDA 4.7・ティムコ 4.5。アートグリーン（名証）は Yahoo で売買代金が取れず C か分からない。**寄り→9:30 は18の平均 +0.40%（中央値 −0.05%・上げ5・下げ9・同じ4）・C 7 +1.52%・ほかの11 −0.31%・A 2 −0.50%**＝C は目印と逆（ジーネクスト +5.96%・メディシノバ +4.23%・ツクルバ +1.83%・タカノ +0.67%・表示灯 ±0%・エスコン −0.76%・相模ゴム −1.25%）・A は目印の向き（1日・少ない数）。**メディシノバ（前の日 −64%）は −3.09% の気配から −12.35% で寄った**（9.26 ポイントの広がり・70円台＝1円で約1.2%動く）。ダントーは −9.49→−1.46%（8.03 ポイントの縮み・売りと買いの次の気配が大きく空いた薄い板）。縮み14・広がり1・同じ3・平均 +0.39 ポイント。J54・J59 読むだけ＝9:30 までの売買代金はタカノがふだんの1日の 3.63倍・前の日の 14%で、メディシノバ 2.49倍・17%、エスコン 1.33倍・10%。記録18件（J10b 932件・49営業日／J46 828件／J53 169件／J54 112件／J59 74件・引けは未入力）＝共栄セキュリティーは寄らず記録なし・アートグリーンは値動きだけ（数量と売買代金の欄は空）・NFダウヘッジ有は板の数量が1株単位なので100で割って百株にそろえた。9:30 の値は 09:30:21 の画面（1〜12）と 09:30:35 の画面（13〜19・1306）。寄りの1回しか約定が無い株が多い（バッファロー・ダイケン・表示灯・COLY は最後の約定が 09:00:00）＝寄り→9:30 の ±0% は動かなかったのではなく売買が無かった。上場来高値の一覧（20）は `memory/05_highs_casebook.md`
- 🆕 **12/25 の引け**（オーナーの 15:30 の画面・同じ日の夕方に足した）：1306 は前日比 −0.41%（寄り→大引け −0.51%・9:30→大引け −0.24%）。出来高急増の18は寄り→大引け平均 +0.52%（中央値 −0.09%・上げ6・下げ10・変わらず2・前日比プラスで引けたのは8）＝**C 7 +2.06%（中央値 ±0%）・ほかの11 −0.46%・A 2 −0.71%**＝C は 9:30 に続いて平均では目印と逆だが、押し上げたのは3つだけ（ジーネクスト +8.51%〔高値引け〕・タカノ +5.37%・ツクルバ +3.05%）で、残りは メディシノバ ±0%・表示灯 −0.56%・エスコン −0.68%・相模ゴム −1.25%。A は キャスター −0.55%・NFダウヘッジ有 −0.86% で目印の向き（1日・少ない数）。朝の勢いが消えたのはメディシノバ＝9:30 の +4.23% から寄り値の 71円へ戻り、前日比 −12.35% で引けた。ダントーは 621円まで下げてから前の日と同じ 685円で引けた（9:30→大引け +3.95%）。下げたのは ティムコ −2.66%・COLY −1.75%。共栄セキュリティーは 9:30 より後に 2,860円で寄り 2,855円で引けた（記録なし）。大引けの板寄せが無かった株が多い（最後の約定が 13:14〜15:24＝NFダウヘッジ有・ICDA・キャスター・バッファロー・ダイケン・表示灯・タクミナ・アートグリーン・ティムコ）＝引けの値は最後に付いた値。18件とも close・mktclose を入れた（引けのある記録 J53 169件・J54 112件・J59 74件）。途中の平均は出さない

## 📦 2026-12-24 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/24 の1行の全文・最初からここに書いた）
- **12/24（木）＝全体が少し高い朝（1306 8:59 の気配 +0.62%→寄り +0.63%・寄り→9:30 +0.12%）に、8:59 の仮の A 8 のうち寄りで残ったのは伊勢化学だけ**（全体比 +1.19→+1.01＝ぎりぎり）。外れた7＝ハーモニック +2.95→+0.15・ナブテスコ +2.18→+0.73・カカクコム +1.39→+0.70・THK +1.32→+0.52・安川 +1.27→+0.62・古野電気 +1.10→−0.19・東洋エンジ +1.01→−0.31。「全体比 +2 以上は残りやすい」は 12/23 に続いて今朝の2つにも当てはまらなかった。寄りで確定した目印は **A 1・B 0・C 0**（B候補なし・前の日の売買代金の倍率の最大は東洋エンジの 2.9倍）。新しく A になった株は無し（手前＝野村マイクロ +0.92・ナブテスコ +0.73・QPS +0.71）。**日本オラクルは −9.29% の気配から −1.58% で寄った（7.71 ポイントの縮み）**＝8:59 の売り板が最良気配の次まで 7.4% 空いていた薄い板。オンコリス（12/23 −18.4%）は −14.62→−13.49% で寄り、9:27 に S安の 5,670。縮み15・広がり4・平均 +0.89 ポイント。**寄り→9:30 は19の平均 +0.01%（中央値 +0.13%・上げ11・下げ8）・A 1 −0.46%・ほかの18 +0.04%**＝目印の向き（1つだけ）。8:59 の仮の A 8 は +0.16%・ほかの11は −0.10%。ハーモニックは 6,415 で寄って 6,693 まで上げ、9:30 は 6,385 と寄り値の下。アストロスケール −3.13%。J54・J59 読むだけ＝9:30 までの売買代金はカカクコムがふだんの1日の 0.84倍・前の日の 35% で最大。記録19件（J10b 914件・48営業日／J46 811件／J53 152件／J54 95件／J59 57件・引けは未入力）。8:59 の画面は 08:59:01／:15／:27・2枚に写った4銘柄〔THK・日本オラクル・高島屋・霞ヶ関キャピタル〕は遅い方、9:30 の値は 09:30:20 の画面（1〜12）と 09:30:32 の画面（13〜19・1306）。最後の約定が 9:29 より前＝オンコリス 09:27:00・伊勢化学 09:28:48。上場来高値の一覧（20）は `memory/05_highs_casebook.md`
- 🆕 **12/24 の引け**（オーナーの 15:30 の画面・同じ日の夕方に足した）：1306 は前日比 +0.83%（寄り→大引け +0.19%・9:30→大引け +0.07%）。出来高急増の19は寄り→大引け平均 +1.23%（中央値 +1.23%・上げ14・下げ5・前日比プラスで引けたのは16）＝**A 1（伊勢化学）+0.58%・ほかの18 +1.27%**＝A はほかより弱い＝目印の向き（1つだけ・4,155 まで下げてから高値の 4,360 で引けた）。9:30→大引けは平均 +1.22%。**寄りで外れた7を含む 8:59 の仮の A 8 は寄り→大引け +2.37%（全部上げ・ハーモニックを除く7は +1.66%）・ほかの11は +0.41%**＝12/22（仮の A 6 +1.32%）と同じ向き・12/23（仮の A 5 −0.75%）とは逆（結果を見てからの分け方＝決まりは変えない）。**ハーモニックは 9:30 に寄り値の下（−0.47%）だったが、寄り→大引け +7.31%（6,415→6,884・前日比 +8.15%・売買代金 784億円）**＝12/23 に朝の +5.75% が引けで消えたのと反対の形。東洋エンジ +3.34%・安川 +2.71%・ナブテスコ +2.44%・京成 +2.18%（高値引け）。日本オラクルは寄り→大引け +1.79%（前日比 +0.18%）＝8:59 の −9.29% の気配は引けで消えた。オンコリスは S安の 5,670 のまま（−14.99%）。アストロスケール −3.04%。19件とも close・mktclose を入れた＝J53・J54・J59 の引けがそろった（引けのある記録 J53 152件・J54 95件・J59 57件）。途中の平均は出さない

## 📦 2026-12-23 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/23 の1行の全文・最初からここに書いた）
- **12/23（水）＝ほぼ横ばいの朝（1306 8:59 の気配 −0.08%→寄り −0.22%・寄り→9:30 +0.02%）に、8:59 の A 5 が寄りで全部外れた**＝全体比 ハーモニック・ドライブ +2.78→+0.58・日油 +2.43→+0.29・三菱電機 +1.83→−0.29・島津製作所 +1.57→−0.22・清水建設 +1.32→+0.14。「全体比 +2 以上は残りやすい」（12/11・12/15）も今朝の2つには当てはまらなかった。寄りで確定した目印は **A 0・B 0・C 1（アストロスケール 6.8倍）**、4.9倍の伊勢化学は「買わない」側に倒した（寄り→9:30 −0.72%）。新しく A になった株は無し。下の気配も 野村マイクロ −2.89→−0.64%・QPS −3.19→−2.25% と縮んだが、アクセルスペース・Synspective・IHI・FFRI は 0.6〜0.9 ポイント深く寄った（縮み13・広がり6・平均 +0.49 ポイント）。**寄り→9:30 は19の平均 +0.54%（中央値 ±0%・上げ9・下げ8・変わらず2）・C 1 +2.73%・ほかの18 +0.42%**（ハーモニック +5.75% を除く17は +0.11%）。C のアストロスケールは −5.26% で寄って戻した＝今朝の C は目印と逆（1日・1つだけ）。8:59 の仮の A 5 は +0.84%（ハーモニックを除く4は −0.39%）。J54・J59 読むだけ＝ハーモニックの 9:30 までの売買代金 134億円はふだんの1日の 1.00倍・前の日の 28% でどちらも最大。記録19件（J10b 895件・47営業日／J46 792件／J53 133件／J54 76件／J59 38件）。8:59 の画面は 08:59:01／:16／:30・2枚に写った4銘柄〔Synspective・三菱電機・日油・USS〕は遅い方、9:30 の値は 09:30:30 の画面（1〜12）と 09:30:46 の画面（13〜19・1306）。上場来高値の一覧（20）は `memory/05_highs_casebook.md`
- 🆕 **12/23 の引け**（オーナーの 15:30 の画面・同じ日の夕方に足した）：1306 は前日比 −0.68%（寄り→大引け −0.46%・9:30→大引け −0.49%）。出来高急増の19は寄り→大引け平均 +0.43%（中央値 −0.11%・上げ7・下げ10・変わらず2・前日比プラスで引けたのは7）＝**C 1（アストロスケール）+6.36%・ほかの18 +0.10%**＝C は 9:30 に続いて目印と逆（−5.26% で寄って前日比 +0.77% で引けた・1つだけ）。寄りで外れた 8:59 の仮の A 5 は寄り→大引け −0.75%（ほかの14は +0.85%）・9:30→大引け −1.52%（ほかの14は +0.41%）・前日比プラスで引けたのはハーモニックだけ＝12/22 の仮の A 6（寄り→大引け +1.32%）とは逆（結果を見てからの分け方＝決まりは変えない）。**朝の勢いが消えたのはハーモニック**＝9:30 の +5.75% から寄り→大引け +0.24%（9:30→大引け −5.21%・9:30 までの売買代金はふだんの1日分で19の中で最大）。安く寄って戻したのは アストロスケール・FFRI +3.82%・QPS +2.38%・IHI +1.70%。ヒロセ電機は寄り→大引け −2.60%（前日比 −3.57%）。19件とも close・mktclose を入れた＝J53・J54・J59 の引けがそろった（引けのある記録 J53 133件・J54 76件・J59 38件）。途中の平均は出さない

## 📦 2026-12-22 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/22 の1行の全文・最初からここに書いた）
- **12/22（火）＝ほぼ横ばいの朝（1306 8:59 の気配 +0.28%→寄り +0.24%・寄り→9:30 +0.36%）に、8:59 で上に離れていた気配がそろって縮み、8:59 の A 6（うち B 5）のうち寄りで残ったのは QPS だけ**＝古野電気 +2.83→+0.81%・東京計器 +2.18→−0.19%・ヒロセ電機 +2.41→+0.51%・スカパー +1.85→+0.24%・長谷工 +2.50→+0.99%（全体比 +0.75）が外れ、QPS +2.52→+1.63%（全体比 +1.39・12/21 +15.92%）が A・B で確定。下の気配も ルネサス −8.10→−3.91%（4.19 ポイント）・ふくおかFG −2.30→−0.33%・FFRI −1.02→±0% と縮んだ。反対に 8:59 で目印なしのジャパンエンジンは +0.46→+1.77%（全体比 +1.52）で新しく A（12/21 +4.77%＝+5% 未満なので B ではない・8:59 の注文は買い売りとも1千万円ほどの薄い板）。「+1 の手前」としたファナック（+0.78）は −1.07 で外れた（手前の成否は 12/15・12/18・12/21 が A に入り、12/17 の2つと今朝は入らず）。縮みの平均 +0.77 ポイントは46日のうち32番目（縮み12・広がり7）。**寄り→9:30 は A 2 +0.66%（QPS〔A＋B〕+3.05・ジャパンエンジン −1.74）・目印なし17 +0.93%**（19の平均 +0.91%・中央値 +0.92%・上げ13・1306 +0.36%・1日だけ）。8:59 の仮の A 6 は寄り→9:30 で全部上げ（平均 +2.26%・ほかの13は +0.28%）＝縮んで寄ったあとに買われた形だが、結果を見てからの分け方で1日だけ＝決まりは変えない。C なし（最大はハーモニック 3.6倍）。J46 読むだけ＝古野電気 52.1% が突出（→ +0.81% で寄って +2.75%）。記録19件（J10b 876件・46営業日／J46 773件／J53 114件／J54 57件／**J59 は今日が1日目で19件**）。8:59 の画面は 08:59:00／:16／:28・2枚に写った4銘柄〔東京計器・IHI・ふくおかFG・長谷工〕は遅い方、9:30 の値は 09:30:16 の画面（1〜12）と 09:30:31 の画面（13〜19・1306）。上場来高値の一覧（20）は `memory/05_highs_casebook.md`
- 🆕 **12/22 の引け**（オーナーの 15:30 の画面・同じ日の夕方に足した）：1306 は前日比 +0.29%（寄り→大引け +0.05%・9:30→大引け −0.31%）。出来高急増の19は寄り→大引け平均 +0.90%（中央値 +0.74%・前日比プラスで引けたのは10）＝**A 2 −1.18%（QPS〔A＋B〕+1.76%・ジャパンエンジン −4.11%）・目印なし17 +1.15%**（アストロスケール +12.24% を除く16は +0.45%）＝A は目印の向き（2つだけ・QPS は寄りより上で引けた）。9:30→大引けは A −1.84%・目印なし +0.19%（アストロスケールを除くと −0.35%）。朝の勢いは分かれた＝東京計器は 9:30 +3.61% から寄り→大引け −0.76%（9:30→大引け −4.21%）、アストロスケール（+8.85%）・古野電気（+1.12%）・FFRI（+1.05%）は 9:30 のあとも上げた。野村マイクロは寄り→大引け −7.29%（前日比 −8.13%）。8:59 の仮の A 6 は寄り→大引け +1.32%（9:30→大引け −0.91%）。19件とも close・mktclose を入れた＝J53・J54・J59 の引けがそろった（J54 57件・J59 19件）。途中の平均は出さない

## 📦 2026-12-21 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/21 の1行の全文・HANDOFF の目安 30KB を超えているので最初からここに書いた）
- **12/21（月）＝全体が約1%高い朝（1306 8:59 の気配 +1.05%→寄り +1.09%・寄り→9:30 +0.27%）に、8:59 の大きい気配は上も下も寄りで大きく縮んだ**＝野村マイクロ +16.96→+4.52%（12.44 ポイント＝857件で6番目の縮み・成行の買いが売りの4.2倍・J46 の比率 36.5%）・ルネサス −17.29→−9.40%（7.89 ポイント＝23番目・成行の売りが買いの3.8倍・S安の手前・12/18 に Aras 社の子会社化の開示で −8.0%・週末のニュースは見つからず）・KDDI −2.41→+0.07%。縮みの平均 +1.23 ポイントは45日のうち16番目（縮み12・広がり7）。**8:59 で全体より低かった気配が上へ動いて寄った**（全体比が下から上へ変わったのが3〔豊田通商 −0.76→+0.03・ENEOS −0.56→+0.78・日揮 −0.29→+0.53〕・上から下は清水建設 +0.37→−0.37 の1つ）＝11/24・11/30・12/10 の全面高の朝の形で、12/14・12/17 の「上から下」とは逆。全体比が0に近づいたのは19のうち11。**8:59 の A（野村マイクロ 全体比 +15.91）は寄りでも A（+3.43）**。**8:59 に「+1 の手前・寄り値で決める」としたハーモニック・ドライブ（C・全体比 +0.75）は寄りで +2.26 の A**（窓が広がった・1.54 ポイント）＝12/15 中国電力・12/18 デンカに続いて手前が寄りで A に入った（12/17 の2つは逆）＝手前は寄り値で決めるのを変えない。B候補なし＝B 0。寄り→9:30 は **A 2 −0.71%（野村マイクロ −0.23・ハーモニック〔A＋C〕−1.18）・目印なし17 +0.68%**（1306 +0.27%・1日だけ）。深く寄ったルネサスは寄り→9:30 +2.47%。J54 の朝の売買代金はふだんの1日の 73%（野村マイクロ）・65%（ルネサス）・62%（ハーモニック）・53%（ジーエヌアイ）が大きい（読むだけ・途中の平均は出さない）。8750・1803・8377・9433 は 8:59 の 08:59:29 の画面と 9:30 の 09:30:31〜34 の画面の値（売買代金が写っている方）。上場来高値の一覧（19）は全体が高い朝にまた13が全体より低く寄り（11/30・12/10・12/14・12/17 と同じ形）、寄り→9:30 の平均 +0.99%（1306 +0.27%）は ミクロン精密 +9.66%・NITTOKU +5.32%・網屋 +4.70% が持ち上げた形で、中央値は +0.07%（東京自働機械 売買代金130万円・岐阜造園 770万円など薄い株が入る＝形だけ・事例帳）。記録 J10b 857件（45営業日）・J46・J53 は 12/21 分 19件・J54 の朝の欄 19件。**同じ日の引け（15:30 の画面）**：1306 寄り→大引け +0.59%・9:30→大引け +0.32%。A 2 の寄り→大引け＝野村マイクロ −1.74%・ハーモニック（A＋C）+6.68%（9:30 の −1.18% から 9:30→大引け +7.96%）＝9:30 と大引けで見え方が逆になった（12/14 と同じ・1日だけ）。深く寄ったルネサスは寄り→大引け +6.18%（9:30→大引け +3.62%）。19件とも close・mktclose を入れた（J53・J54 の引け）。**同じ夕方に J59 を登録**（9:30 までの売買代金が前の日の何％か＝12/21 は読むだけで 4〜22％・前の日が「出来高急増」で大きいため 100％を超える株は出にくい）

## 📦 2026-12-18 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/18 の1行の全文・HANDOFF の目安 30KB を超えているので最初からここに書いた）
- **12/18（金）＝全体が少し高い朝（1306 +0.80%・8:59 の気配 +0.89%）に、8:59 で大きく離れていた気配は上も下もそろって前日終値の側へ縮んだ（日本取引所G +5.00→+1.66・TOPPAN +4.57→+1.74・いよぎん +2.81→+1.53・武田 −4.40→−0.74・ジーエヌアイ −10.66→−7.44）＝8:59 の A 3 は寄りで3つとも外れ、8:59 に「+1 の手前・寄り値で決める」としたデンカ（全体比 +0.99→+1.10）だけが寄りで A に入った（12/17 の日本オラクル・TIS とは逆・12/15 の中国電力と同じ）。日揮は −1.47→+0.79 と下の気配から上に寄った。B候補3（ハーモニック・安川・日揮）はどれも全体比 +1 に届かず B 0。寄り→9:30 は A 1 +0.72%（デンカ）・C 1 −5.55%（ジーエヌアイ＝2,487 で寄って 2,300 まで・9:30 は 2,349・前日比 −12.58%）・目印なし17 +0.85%（1306 +0.42%）＝A は 12/4 から11日続けて目印の向き（差 −0.13 ポイント＝ほぼ同じ）・C は目印の向き。目印なしでは B候補だったハーモニック +6.17%（6,065 で寄って 6,449 まで・前日比 +7.73%＝2日続けて大きく上げ）・IHI +3.32%・安川 +3.29%**：一覧＝`hot`（12/17）の20銘柄のうち上位19＋1306（20番目の三越伊勢丹の代わり）＝サイトの一覧と同じ（古くない）。前日終値は画面とサイトのデータで19とも一致。**8:59 の板が19銘柄そろった→記録19件・J46 も19件・J53 も19件（`--slot` 1〜19 と 1306 の4つの値）・J54 も19件（`--tv930`・今日から数える）**（S高・S安の気配なし）。画面は 08:59:00／:17／:31・:00 と :17 の両方に写った4銘柄〔高島屋・西武・安川・パーク24〕は :17（この17秒で中値が動いたのは安川 4139.5→4131.5・西武 3256→3270＝目印はどちらでも同じ）・西武〔3,270〕とシマノ〔20,915〕は売りと買いの気配が同じ値段＝それを中値。9:30 の値と売買代金は 09:30:16 の画面（1〜12）と 09:30:35 の画面（13〜19・1306＝売買代金まで写っている方）。**大和ハウスの寄り前の注文がふだんの1日の売買代金の 85.6%（成行が売り買いとも約130万株）**＝窓は ±0%（2,268 で寄って 9:30 は −0.44%・9:30 までの売買代金 69億円＝ふだんの約0.8倍）・理由は調べていない。件数＝J10b 838件（44営業日）・J46 735件（39営業日・あと265件）・J53 76件（4営業日・引けのある記録57件）・J54 19件（引けまでそろった0件）
- 🆕 **12/18 の引け**（オーナーの 15:30 の画面・同じ日の夕方に足した）：1306 は前日比 **+0.90%**（寄り→大引け +0.10%・9:30→大引け −0.32%）。出来高急増の19は寄り→大引け平均 **−0.38%**（前日比プラスで引けたのは19のうち16）＝**A 1 +0.16%（デンカ）・C 1 −12.02%（ジーエヌアイ＝2,487 で寄って 2,187 まで → 2,188・前日比 −18.57%）・目印なし17 +0.27%**（9:30→大引けは A −0.55%・C −6.85%・目印なし −0.54%）＝A・C とも目印の向き（A の差は小さい）。**9:30 に +6.17% だったハーモニックは 6,449 で頭を打ち、大引け 5,980（寄り→大引け −1.40%・前日比 +0.05%）**＝朝の勢いが引けまで続かなかった。J53 の `close`（19件）・J54 の `mktclose` を足した（読むだけ）＝**J54 は引けまでそろった記録 19件（1営業日・あと981件）**。途中の平均は出さない
- 上場来高値の一覧（20）は `memory/05_highs_casebook.md` の「2026-12-17 の一覧 → 12-18 朝」（サイトの一覧と同じ20・A 1〔エフアンドエム〕・B 0・C 1〔IC＝薄い株・形だけ〕・寄り→9:30 平均 −0.22%＝1306 より 0.64 ポイント弱い）

## 📦 2026-12-17 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/17 の1行の全文・HANDOFF の目安 30KB を超えているので最初からここに書いた）
- **12/17（木）＝全体が少し高い朝（1306 +0.76%・8:59 の気配 +0.75%＝寄り値とほぼ同じ）に、8:59 で上にあった気配は前日終値の側へ縮み、全体比はそろって下へずれた（全体比の符号が上から下へ変わったのが4・下から上は0）＝8:59 の A 3 のうち寄りで残ったのは2（ハーモニック・ドライブ〔B〕+4.56→+1.94・タイミー +1.44→+1.46）・サンリオ（+1.29→−0.30＝+2 未満）は外れた。8:59 に「+1 の手前・寄り値で決める」とした日本オラクル（+0.76→−0.34）・TIS（+0.65→−0.08）は寄りで全体より下＝12/15 の中国電力（+0.76→A）とは逆。寄り→9:30 は A 2 −0.05%・C 2 −1.43%（エア・ウォーター −2.75%）・目印なし15 +0.24%（1306 +0.45%）＝A は 12/4 から10日続けて目印の向き（差は小さい）**：一覧＝`hot`（12/16）の20銘柄のうち上位19＋1306（20番目のスギHD の代わり）＝サイトの一覧と同じ（古くない）。前日終値は画面とサイトのデータ・Yahoo の 12/16 の終値で19とも一致・始値は画面と Yahoo の日足で19とも一致。**8:59 の板が19銘柄そろった→記録19件・J46 も19件・J53 も19件（`--slot` 1〜19 と 1306 の4つの値）**（S高・S安の気配なし）。画面は 08:59:01／:14／:27・:14 と :27 の両方に写った4銘柄〔三菱UFJ・コナミ・日本航空・西武〕は :27（この13秒で中値が動いたのは三菱UFJ 2928.25→2929.75・コナミ 30245→30150〔窓 +0.18→−0.13%〕＝目印はどちらでも同じ）・パーク24〔1,804円〕・J.フロント〔2,868円〕・コナミ〔30,150円〕・日本オラクル〔10,765円〕は売りと買いの気配が同じ値段。9:30 の値は「1-20」のタブ2枚（09:30:25／09:30:38）に全部入った（2枚に写った銘柄は早い方・9:29 より前が最後の約定の銘柄はなし）。全体の窓＝**1306 +0.76%**（始値 396.9・前日終値 393.9・8:59 の中値 396.85・成行は売り 95,433・買い 60,264〔十株〕）・1306 は寄り→9:30 **+0.45%**（9:30 は 398.7）。全体比が0に近づいたのは12・離れたのは7／窓が縮んだのは13・広がったのは6＝縮みの平均 +0.54 ポイント（43日のうち37番目）・向きごと入れ替わったのは3（エア・ウォーター −1.02→+0.03%・高島屋 −0.45→+0.13%・J.フロント +0.39→−0.16%）・前日終値ちょうどで寄ったのは2（シャープ +1.00→±0・ソニーFG +0.32→±0）。縮み＝**ハーモニック +5.31→+2.70%（2.61＝819件で131番目）・日本航空 −3.06→−0.97%（2.09＝168番目・開示なし）**・サンリオ +2.04→+0.46%（1.57）・日本オラクル +1.51→+0.42%（1.08）・シャープ +1.00→±0.00%（1.00）・エア・ウォーター −1.02→+0.03%（0.99）・TIS +1.40→+0.68%（0.72）・三越伊勢丹 −1.98→−1.39%（0.59）・サンバイオ −1.50→−1.08%・高島屋 −0.45→+0.13%・ソニーFG +0.32→±0.00%・J.フロント +0.39→−0.16%・西武 −1.46→−1.38%／広がり＝**コナミ −0.13→−0.96%（0.83＝819件で広がりの89番目）・パーク24 −0.06→−0.83%（0.78＝101番目）**・いよぎん +0.60→+0.67%・タイミー +2.19→+2.22%・三菱UFJ +0.32→+0.34%・ビジョナル +0.01→+0.01%。**目印**＝8:59 の仮は A 3（ハーモニック +4.56〔B〕・タイミー +1.44・サンリオ +1.29）・B 1（ハーモニック 12/16 +14.85%・25日線 +22%・2日続けて上げ）・C 2（ビジョナル 5.6倍・エア・ウォーター 5.1倍〔ぎりぎり＝買わない側〕）・+1 の手前2（日本オラクル +0.76・TIS +0.65）→ **寄りで確定＝A 2（ハーモニック +1.94・タイミー +1.46）・B 1（ハーモニック）・C 2・寄りで新しい A なし**。B候補のシャープ（12/16 +7.91%）は全体比 −0.76・サンバイオ（+5.04%・12/15 に決算と上方修正）は −1.84 で B にならない。タイミーは 8:59 と寄りがほとんど同じ（+2.19→+2.22%）。エア・ウォーターは5日続けて 8:59 と寄りがずれた（12/10・12/14・12/15・12/16・今朝 −1.02→+0.03%＝向きごと入れ替わり）。**寄り→9:30**（19銘柄）＝平均 +0.03%（中央値 +0.05%）・上げ10・下げ9：上げ＝いよぎん +1.95%（2,927.5＝その時点の高値 2,928 の近く・12/15 に M&A と自社株買いの開示）・三菱UFJ +1.71%・コナミ +1.14%・サンバイオ +0.73%・三越伊勢丹 +0.52%・ソニーFG +0.43%・パーク24 +0.39%・ハーモニック +0.32%・TIS +0.26%・日本オラクル +0.05%／下げ＝**エア・ウォーター −2.75%（2,987 で寄って 3,010 まで → 9:30 は 2,905＝その時点の安値 2,904 の近く）**・日本航空 −1.36%（3,628＝安値 3,624 の近く＝深い気配が寄りで戻したあと売り直された）・高島屋 −1.02%・西武 −0.75%・タイミー −0.42%（1,705 まで上げて 1,652）・シャープ −0.22%・J.フロント −0.19%・ビジョナル −0.12%・サンリオ −0.04%。**A 2＝−0.05%（ハーモニック +0.32・タイミー −0.42）・C 2＝−1.43%・目印なし15＝+0.24%**。寄りで全体より高かった2は −0.05%・低かった17は +0.04%。9:30 で前日終値より上にいたのは19のうち9。**J46 読むだけ＝三越伊勢丹 24.7%（716件で39番目・買い側 51.2%＝売りと買いがほぼ同じ量→ −1.39% で寄って寄り→9:30 +0.52%）・ハーモニック 22.5%（42番目・買い側 58.8%→ +2.70% で寄って +0.32%）**・パーク24 10.1%（→ −0.83% で寄って +0.39%）・ほかは 2.1〜9.6%。J53 は記録だけ（途中の平均は出さない）。日本航空の深い気配と百貨店の続落（三越伊勢丹 12/16 −6.91%・高島屋 −4.03%・西武 −7.78%）の理由は検索では見つからず（百貨店の11月の免税売上が1〜3割減の報道だけ）。今朝の `fundamental-context.json` は RISK_OFF（米株安・AI の資金調達の不安・FRB の追加利上げ観測）。今日の指標＝9:30 豪雇用統計・21:00 英中銀・22:15 ECB／明日 8:30 全国CPI・12:00 日銀。J10b 819件・43営業日／J46 716件・38営業日（あと284件）／J53 57件・3営業日（あと943件・引けのある記録 38件）
- 上場来高値の一覧（10）は `memory/05_highs_casebook.md` の「2026-12-16 の一覧 → 12-17 朝」（サイトの一覧と同じ10・Yahoo で埋めた銘柄なし・9が全体より低く寄った・A 1〔artience〕・B 0・C 1〔エヌアイデイ＝薄い株・形だけ〕・寄り→9:30 平均 +0.82%＝1306 より 0.36 ポイント強い）
- 🆕 **12/17 の引け**（オーナーの 15:30 の画面・同じ日の夕方に足した）：1306 は前日比 **+1.73%**（寄り→大引け +0.96%・9:30→大引け +0.50%）。出来高急増の19は寄り→大引け平均 **+0.83%**（前日比プラスで引けたのは19のうち14）＝**A 2 +3.88%（ハーモニック +7.52%＝B・5,559 で寄って 5,977・前日比 +10.42%／タイミー +0.24%）・C 2 −1.77%（ビジョナル +1.48%／エア・ウォーター −5.02%＝9:30 にすでに −2.75%・前日比 −4.99%）・目印なし15 +0.76%**。J53 の `close` を19件とも足した（読むだけ）。同じ日にオーナーの依頼で **J54（朝 9:30 までの売買代金がふだんの何倍のとき、引けまで上げ続け・前日比プラスで引けるか）を登録**＝12/18 から数える・12/17 の19件は `early_tv` を埋めたが読むだけ（ふだんの 0.10〜0.87倍・いちばん多いのはハーモニック）。1日だけの読み：朝の多い3分の1（6）の 9:30→大引け +1.66%・少ない3分の1（6）+0.52%（多い組はハーモニック +7.17% の1つで上がった＝除いた5は +0.56%）・前日比プラスで引けたのは多い組6のうち4・少ない組6のうち5＝**1日では何も言えない**（判定は引けまでそろった1000件で1回だけ）

## 📦 2026-12-16 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/16 の1行の全文・HANDOFF の目安 30KB を超えているので最初からここに書いた）
- **12/16（水）＝全面安の朝（1306 −1.56%・8:59 の気配 −1.32%＝寄りはそれより 0.24 ポイント深かった）に、銀行と保険の深い気配（三菱UFJ −10.45%・みずほ −7.18%・東京海上 −4.24%）は寄りで大きく戻した（三菱UFJ は 5.38 ポイント縮んで −5.07%＝800件で44番目の縮み）。全体が気配より深く寄ったので全体比はそろって上へずれ、8:59 の A 7 のうち6が寄りでも A（外れたのは住友ファーマ +1.21→+0.86 だけ）、すかいらーく（+0.44→+1.23）が寄りで A に入った＝12/15 の「8:59 の全体比 +1.3 未満は寄りで外れる」は今朝はくり返さなかった（3のうち2が残った）。寄りで確定した A 6（カカクコム〔TOB 中〕を除く）は寄りのあと −1.15%（中央値 −0.53%・目印なし12 −0.26%・1306 −0.28%）＝A は 12/4 から9日続けて目印の向き。ただしタイミー（前日終値ちょうどで寄って −5.99%）の1つで決まった＝除いた5は −0.18%**：一覧＝`hot`（12/15）の20銘柄のうち上位19＋1306（20番目の三井海洋開発の代わり）＝サイトの一覧と同じ（古くない）。前日終値は画面とサイトのデータ・Yahoo の 12/15 の終値で19とも一致・始値は画面と Yahoo の日足で19とも一致。**8:59 の板が19銘柄そろった→記録19件・J46 も19件・J53 も19件（`--slot` 1〜19 と 1306 の4つの値）**（S高・S安の気配なし）。画面は 08:59:01／:15／:28・:15 と :28 の両方に写った4銘柄〔みずほ・東京海上・住友ファーマ・関電工〕は :28（この13秒で中値が動いたのはみずほ 6511.5→6521.5・住友ファーマ 1860.25→1862.0・関電工 5230→5232.5＝目印はどちらでも同じ）・神戸物産〔2,900.5円〕・住友ファーマ〔1,862.0円〕は売りと買いの気配が同じ値段。9:30 の値は「1-20」のタブ2枚（09:30:17／09:30:32）に全部入った（2枚に写った銘柄は早い方・9:29 より前が最後の約定の銘柄はなし）。全体の窓＝**1306 −1.56%**（始値 392.2・前日終値 398.4・8:59 の中値 393.15・成行は売り 42,070・買い 21,599〔十株〕）・1306 は寄り→9:30 **−0.28%**（9:30 は 391.1）。全体比が0に近づいたのは9・離れたのは10／窓が縮んだのは13・広がったのは6＝縮みの平均 +0.70 ポイント（42日のうち30番目）・向きごと入れ替わった銘柄はなし。縮み＝**三菱UFJ −10.45→−5.07%（5.38＝800件で44番目）・東京海上 −4.24→−1.66%（2.58）・みずほ −7.18→−4.98%（2.20）**・ビジョナル −10.00→−8.34%（1.66）・神戸物産 +1.59→+0.04%（1.56）・エア・ウォーター +1.79→+0.41%（1.38）・JR九州 −1.54→−0.74%（0.80）・すかいらーく −0.88→−0.32%（0.55）・ジーエヌアイ −3.88→−3.51%・丸紅 −1.63→−1.34%・中国電力 +0.46→+0.40%・東京電力 +0.27→+0.22%・タイミー −0.03→±0.00%／広がり＝**横浜FG −1.70→−3.16%（1.46＝800件で広がりの35番目）・パーク24 −0.99→−2.15%（1.16）**・住友ファーマ −0.11→−0.70%（0.59）・関電工 −1.33→−1.66%・かんぽ生命 −1.03→−1.13%・カカクコム −0.17→−0.19%。**目印**＝8:59 の仮は A 7（エア・ウォーター +3.11・神戸物産 +2.91・中国電力 +1.78・東京電力 +1.59・タイミー +1.29・住友ファーマ +1.21・カカクコム +1.15〔TOB 中＝形だけ〕）・B 0・C 0・+1 の手前なし → **寄りで確定＝A 7（エア・ウォーター +1.96・中国電力 +1.95・東京電力 +1.77・神戸物産 +1.59・タイミー +1.56・カカクコム +1.37〔形だけ〕・すかいらーく +1.23〔寄りで新しく〕）・B 0（前の日 +5% 以上が19に無い＝いちばん近いのは東京電力 12/15 +4.47%）・C 0**。神戸物産は窓が 1.56 ポイント縮んでも、全体が深く寄った分だけ A に残った。エア・ウォーターは4日続けて 8:59 と寄りが大きくずれた（12/10・12/14・12/15・今朝 +1.79→+0.41%）。**寄り→9:30**（19銘柄）＝平均 −0.53%（中央値 −0.49%）・上げ8・下げ11：上げ＝パーク24 +2.26%（寄りで −2.15% と深く寄った株）・みずほ +1.45%・東京海上 +1.27%・三菱UFJ +0.91%・神戸物産 +0.89%・横浜FG +0.83%・エア・ウォーター +0.37%・丸紅 +0.32%／下げ＝**タイミー −5.99%（1669 で寄って 1568 まで・9:30 は 1569）**・住友ファーマ −2.57%・ジーエヌアイ −2.54%・かんぽ生命 −2.00%・ビジョナル −1.66%・中国電力 −1.14%・関電工 −0.86%・JR九州 −0.56%・東京電力 −0.56%・すかいらーく −0.49%・カカクコム −0.03%。**A 6＝−1.15%（上げ2・下げ4）・カカクコム −0.03%・目印なし12＝−0.26%**。寄りで全体より高かった11は −1.07%・低かった8は +0.21%（J22 の向き・1日だけ）。9:30 で前日終値より上にいたのは19のうち3（神戸物産・エア・ウォーター・パーク24）。**J46 読むだけ＝すかいらーく 78.1%（697件で9番目・12/15 の 111.4%〔6番目〕に続いて2日続けて大きい・成行の売り 6,517・買い 5,802・最良気配 6,889／6,858〔百株〕＝売りと買いがほぼ同じ量→ −0.32% で寄って寄り→9:30 −0.49%）**・パーク24 26.4%（33番目→ −2.15% で寄って +2.26%）・三菱UFJ 18.0%（51番目・買い側 39.9%＝19のうちいちばん売りが多い→ 寄り→9:30 +0.91%）・東京海上 12.7%（→ +1.27%）・ビジョナル 12.5%（→ −1.66%）・みずほ 10.4%（→ +1.45%）・ほかは 2.9〜9.5%。J53 は記録だけ（途中の平均は出さない）。銀行・保険の下げとビジョナル −10% の理由は検索では見つからず（今朝の `fundamental-context.json` は米株安〔14日 1%超安〕・AI の資金調達の不安・日銀会合〔18日・0.25% 利上げの見方が大勢〕）。今日の指標＝8:50 貿易統計（11月分）・16:00 英 CPI（11月分）・22:30 米小売売上高（11月分）。J10b 800件・42営業日／J46 697件・37営業日（あと303件）／J53 38件・2営業日（あと962件）
- 上場来高値の一覧（19）は `memory/05_highs_casebook.md` の「2026-12-15 の一覧 → 12-16 朝」（サイトの一覧と同じ19・Yahoo で埋めた銘柄なし・A 14〔5つは前日終値ちょうどで寄っただけ・神田通信機は形だけ〕・B 2〔クレステックは形だけ〕・C 1・寄り→9:30 平均 −1.68%＝1306 より 1.40 ポイント弱い・キユーソー流通〔C 11.36倍・6日続けて上げ〕−8.02% を除くと −1.32%）
- 🆕 **12/16 の引け（オーナーの 15:30 の画面・夕方に足した＝J53 の `close` 19件〔寄りの窓は19件とも記録と一致〕・J10b・J46 の記録には入れない・読むだけ）**：出来高急増の19の寄り→大引けは平均 +0.95%（中央値 +1.07%・上げ12・下げ7）・1306 は寄り→大引け +0.43%（引け 393.9・前日比 −1.13%＝寄りの −1.56% から戻した）。**A 6（カカクコムを除く）−0.44%（タイミーを除いた5で +0.03%）・カカクコム（TOB 中）+0.27%・目印なし12 +1.70%＝9:30（A −1.15%）と同じく目印の向き・差は 2.14 ポイントに広がった**（12/14 は 9:30 と大引けで並びが逆・12/15 と今日は逆にならなかった・1日ずつ）。**寄りで全体より低かった8は寄り→大引け +2.98%・高かった11は −0.53%**（9:30 の +0.21%／−1.07% から差が広がった＝深く寄った株が引けまで戻し続けた）。銀行・保険の5は寄り→大引け +2.42%＝**三菱UFJ は 2,810.5 で寄って引け 2,920.5（寄り→大引け +3.91%・前日比 −1.35%＝8:59 の気配 −10.45% から約9ポイント戻した）**・みずほ +4.21%（前日比 −0.98%）・横浜FG +3.23%（前日比 −0.03%）・東京海上 +1.42%・かんぽ生命 −0.65%。いちばん上げたのはビジョナル（9:30 は寄りから −1.66% → 9:30→大引け +6.03%・寄り→大引け +4.26%・引け 9,781＝その日の高値・前日比 −4.44%）・ジーエヌアイ +2.65%（9:30→大引け +5.33%）・パーク24 +3.05%。下げ＝住友ファーマ −3.32%（8:59 の A から寄りで外れた株・前日比 −4.00%）・タイミー −2.76%（9:30 の −5.99% から +3.44% 戻した・前日比 −2.76%）・すかいらーく −1.49%（J46 が2日続けて大きかった株・引け 3,635・前日比 −1.81%）・神戸物産 −0.79%・かんぽ生命 −0.65%・中国電力 −0.61%・JR九州 −0.32%。9:30→大引けは平均 +1.50%（1306 +0.72%）。前日終値より上で引けたのは19のうち4（東京電力 +2.00%・エア・ウォーター +1.67%・パーク24 +0.84%・カカクコム +0.08%）。上場来高値の19の引けは事例帳の同じ節（12/15 の終値から平均 −1.29%・続伸2・横ばい7・だまし10・寄り→大引け −1.16%＝1306 より 1.59 ポイント弱い・クスリのアオキは2日続けて A で寄って崩れた）

## 📦 2026-12-15 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/15 の1行の全文・HANDOFF の目安 30KB を超えているので最初からここに書いた）
- **12/15（火）＝少し安い朝（1306 −0.27%・8:59 の気配 −0.34%）は縮みが小さかった（平均 +0.52 ポイント＝41日のうち36番目）が、8:59 の全体比が +1.3 未満の A 3（東京電力〔A＋B〕+1.07・エア・ウォーター +1.18・東北電力 +1.24）は寄りで全部外れ、+1.7 以上の A 3（住友不動産 +3.35・スクエニ +2.62・関西ペイント +1.74）は全部残った＋8:59 に「+1 の手前・寄り値で決める」とした中国電力（+0.76）が寄りで A（+1.56）。寄りで確定した A 4 は寄りのあとそろって下げた（平均 −1.41%・目印なし14 −0.34%・1306 −0.25%）＝A は 12/4 から8日続けて目印の向き。寄りで A から外れた3は寄りのあと上げた（東京電力 +2.07%・エア・ウォーター +1.50%・東北電力 +0.48%）**：一覧＝`hot`（12/14）の20銘柄のうち上位19＋1306（20番目のアストロスケールの代わり）＝サイトの一覧と同じ（古くない）。前日終値は画面とサイトのデータ・Yahoo の 12/14 の終値で19とも一致・始値は画面と Yahoo の日足で19とも一致。**8:59 の板が19銘柄そろった→記録19件・J46 も19件・J53 も19件（今日から・`--slot` 1〜19 と 1306 の4つの値）**（S高・S安の気配なし）。画面は 08:59:01／:17／:31・:17 と :31 の両方に写った4銘柄〔中国電力・東京海上・FOOD&LIFE・楽天銀行〕は :31（この14秒で中値が動いたのは東京海上 556.65→556.95・FOOD&LIFE 4825.5→4822.5・楽天銀行 3793.5→3796.5＝目印はどちらでも同じ）・富士通〔3,760円〕・エア・ウォーター〔2,885円〕は売りと買いの気配が同じ値段。9:30 の値は「1-20」のタブ2枚（09:30:23／09:30:35）に全部入った（2枚に写った銘柄は早い方・9:29 より前が最後の約定＝カカクコム 09:28:56〔TOB 中〕）。全体の窓＝**1306 −0.27%**（始値 400.3・前日終値 401.4・8:59 の中値 400.05＝寄り値に近い・成行は売り 63,804・買い 36,735〔十株〕）・1306 は寄り→9:30 **−0.25%**（9:30 は 399.3）。全体比が0に近づいたのは14・離れたのは5／窓が縮んだのは16・広がったのは3＝縮みの平均 +0.52 ポイント（41日のうち36番目）。縮み＝**住友不動産 +3.01→+1.02%（1.99＝781件で171番目）・長谷工 −2.46→−0.94%（1.51）・ANA −1.34→−0.03%（1.31）・スクエニ +2.28→+0.99%（1.30）**・日本航空 −1.83→−0.90%（0.94）・エア・ウォーター +0.84→−0.03%（0.80・向きごと入れ替わり）・FOOD&LIFE −2.14→−1.42%（0.72）・タイミー −0.64→+0.06%（0.58・向きごと入れ替わり）・すかいらーく −0.58→±0.00%（0.58）・東北電力 +0.90→+0.36%（0.54）・関西ペイント +1.40→+1.02%・楽天銀行 −3.15→−2.78%・IHI +0.39→+0.12%・東京海上 +0.28→±0.00%・東京電力 +0.74→+0.73%・カカクコム −0.04→−0.03%／広がり＝**中国電力 +0.42→+1.29%（0.87＝781件で広がりの81番目）**・北海道電力 +0.07→+0.59%（0.52）・富士通 −0.24→+0.50%（0.27・向きごと入れ替わり）。**目印**＝8:59 の仮は A 6（住友不動産 +3.35・スクエニ +2.62・関西ペイント +1.74・東北電力 +1.24・エア・ウォーター +1.18・東京電力 +1.07〔12/14 +7.93% の B も〕）＋C 1（カカクコム 5.7倍・TOB 中＝形だけ）＋+1 の手前2（中国電力 +0.76・IHI +0.73＝寄り値で決めると伝えた）→ **寄りで確定＝A 4（中国電力 +1.56・関西ペイント +1.30・住友不動産 +1.29・スクエニ +1.26）・B 0・C 1（カカクコム＝形だけ）**。**東京電力は寄りの全体比 +0.9995＝線の +1.00 にわずかに届かず A・B とも外れた**（寄りが1ティック〔0.1円〕高い 444.4円なら全体比 +1.02 で B）＝線の上か下かは1ティックで変わる。B候補のほか2つ（北海道電力 12/14 +5.38%・楽天銀行 +5.12%）は寄りの全体比 +0.87／−2.51 で B にならない。**寄り→9:30**（19銘柄）＝平均 −0.55%（中央値 −0.79%）・上げ5・下げ14：上げ＝東京電力 +2.07%・楽天銀行 +1.57%（寄りで −2.78% と深く寄った株）・エア・ウォーター +1.50%・東北電力 +0.48%・カカクコム +0.05%／下げ＝**IHI −2.42%・スクエニ −1.85%・東京海上 −1.75%・住友不動産 −1.63%・ANA −1.55%・関西ペイント −1.37%**・タイミー −1.28%・長谷工 −0.99%・日本航空 −0.93%・中国電力 −0.79%・富士通 −0.53%・北海道電力 −0.36%・FOOD&LIFE −0.35%・すかいらーく −0.27%。**A 4＝−1.41%（4つとも下げ・−0.79〜−1.85%）・C 1（カカクコム）+0.05%・目印なし14＝−0.34%**＝A は目印の向き（12/4 から8日続けて・1日ずつ）。寄りで全体より高かった15は −0.65%・低かった4は −0.18%（J22 の向き・1日だけ）。9:30 で前日終値より上にいたのは19のうち6。**J46 読むだけ＝すかいらーく 111.4%（J46 の678件で6番目の大きさ・成行の売り 8,970・買い 8,659・最良気配 9,446／9,450〔百株〕＝売りと買いがほぼ同じ量でぶつかった→前日終値ちょうど 3,712円で寄って寄り→9:30 −0.27%・9:30 までの売買代金 46.2億円＝ふだんの1日の76%）**・関西ペイント 15.6%（→ −1.37%）・東京海上 15.1%（→ −1.75%）・カカクコム 9.9%（→ +0.05%）・住友不動産 9.2%（→ −1.63%）・ほかは 2.6〜8.8%。J53 は記録だけ（途中の平均は出さない）。住友不動産・スクエニ・長谷工の気配の理由は検索では見つからず。今日の指標＝11:00 中国の月次経済指標（11月分）・16:00 英雇用統計・22:30 米 PPI（11月分）。J10b 781件・41営業日／J46 678件・36営業日（あと322件）／J53 19件・1営業日（あと981件）
- 上場来高値の一覧（11）は `memory/05_highs_casebook.md` の「2026-12-14 の一覧 → 12-15 朝」（サイトの一覧と同じ11・Yahoo で埋めた銘柄なし・A 5・B 0・C 3〔スバル興業は TOB＝形だけ〕・寄り→9:30 平均 +0.78%＝1306 より 1.03 ポイント強い・キユーソー流通〔C 10.40倍・J49 の T1〕+6.76% を除くと +0.18%）
- 🆕 **12/15 の引け（オーナーの 15:30 の画面・夕方に足した＝J53 の `close` 19件〔寄りの窓は19件とも記録と一致〕・J10b・J46 の記録には入れない・読むだけ）**：出来高急増の19の寄り→大引けは平均 −0.27%（中央値 −0.27%・上げ7・下げ12）・1306 は寄り→大引け −0.47%（引け 398.4・前日比 −0.75%）。**A 4（中国電力・関西ペイント・住友不動産・スクエニ）−1.40%・C 1（カカクコム・TOB 中）−0.05%・目印なし14 +0.04%＝9:30（A −1.41%）と同じく目印の向き**（12/14 は 9:30 と大引けで並びが逆になった・今日は逆にならなかった・1日ずつ）。A でいちばん下げたのはスクエニ（寄り→大引け −3.55%・3,779 で寄って引けは 3,645＝その日の安値の近く）・住友不動産 −1.58%・関西ペイント −0.33%・中国電力 −0.13%。**寄りで A から外れた3は寄り→大引け +2.16%**（東京電力 +3.71%〔引け 460.8・前日比 +4.47%＝12/11 の終値から2日で約 +12.8%〕・エア・ウォーター +2.69%・東北電力 +0.08%）。9:30→大引けは平均 +0.28%（1306 −0.23%）＝いちばん下げたのは楽天銀行（9:30 に +1.57% 戻したあと −2.63%・引けは前日比 −3.85%＝12/14 の +5.12% の大半を消した）・スクエニ −1.73%・IHI −0.69%（寄り→大引け −3.09%）／いちばん上げたのはタイミー（+2.77%・寄り→大引け +1.46%）・東京電力 +1.61%・日本航空 +1.27%。寄りで全体より高かった15も低かった4も寄り→大引け −0.27%（差なし）。前日終値より上で引けたのは19のうち7。すかいらーく（寄り前の注文が過去6番目の大きさ）は寄り値 3,712 → 引け 3,702（−0.27%）＝その日の値幅は 3,687〜3,751。上場来高値の11の引けは事例帳の同じ節（12/14 の終値から平均 +1.81%・続伸7・横ばい3・だまし1〔綜研化学〕・クスリのアオキは +4.98% で寄ってその日の安値で引けた）

## 📦 2026-12-14 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/14 の1行の全文・HANDOFF の目安 30KB を超えているので最初からここに書いた）
- **12/14（月）＝全体が +1% 高い朝（1306 +0.98%・8:59 の気配 +0.97%＝寄り値に近い）に、りそなの S安の気配 −20.98% が −3.04% で寄った（17.94 ポイント＝762件で2番目の縮み・1番は 12/10 エア・ウォーター 19.53・3番は 12/8 SWCC 16.31＝S高・S安の気配が寄りで崩れたのは1週間で3度目）。エア・ウォーターは +10.52→+2.27%（8.25 ポイント＝18番目）で全体比 +1.29 のぎりぎりの A に残り、タイミーは 8:59 −3.99% → 寄り +2.17% と向きごと入れ替わって B＋C になった。8:59 の A 2 のうち寄りで残ったのは1＋寄りで新しい B 1。寄りのあと A 1 +0.56%・B＋C 1 +0.91%・目印なし17 +0.80%（1306 +0.12%）**：一覧＝`hot`（12/11）の20銘柄のうち上位19＋1306（20番目のソニーFG の代わり）＝サイトの一覧と同じ（古くない）。前日終値は画面と Yahoo の 12/11 の終値で19とも一致。**8:59 の板が19銘柄そろった→記録19件・J46 は18件（りそな〔S安の気配〕を外した）**。画面は 08:59:01／:14／:28・:14 と :28 の両方に写った4銘柄〔富士通・ベイカレント・住友化学・ゼンショー〕は :28（この14秒で中値が動いたのはベイカレント −1.54→−1.80・住友化学 +1.04→+1.22・富士通 −2.01→−1.98 ポイント＝目印はどちらでも同じ）・ゆうちょ〔2,754円〕・しずおかFG〔2,840円〕・KADOKAWA〔3,670円〕・りそな〔1,506.5円〕は売りと買いの気配が同じ値段。9:30 の値は「1-20」のタブ2枚（09:30:22／09:30:38）に全部入った（2枚に写った銘柄は早い方・9:29 より前が最後の約定は無し）。全体の窓＝**1306 +0.98%**（始値 400.8・前日終値 396.9・8:59 の中値 400.75）・1306 は寄り→9:30 **+0.12%**（9:30 は 401.3）。全体比が0に近づいたのは12・離れたのは7／窓が縮んだのは13・広がったのは6＝縮みの平均 +1.90 ポイント（40日のうち4番目・りそなを除くと +1.00＝23番目）。縮み＝**りそな −20.98→−3.04%（17.94＝2番目）・エア・ウォーター +10.52→+2.27%（8.25＝18番目）**・ゼンショー +2.24→+0.08%（2.16＝155番目）・ANYCOLOR −2.09→±0.00%（2.09）・富士通 −1.98→−0.13%（1.86）・タイミー −3.99→+2.17%（1.83・向きごと入れ替わり）・ベイカレント −1.80→±0.00%（1.80）・良品計画 +1.06→+0.06%（1.00）・GMOペイメント +1.01→+0.18%（0.83）・しずおかFG +1.05→−0.37%（0.68）・積水ハウス +1.84→+1.30%（0.54）・住友化学 +1.22→+1.12%・トライアル +0.21→+0.14%／広がり＝**FOOD&LIFE +0.01→−1.07%（1.06＝762件で広がりの59番目）・KADOKAWA ±0.00→+0.82%（87番目）・三井住友FG −0.01→−0.67%（110番目）**・ジンズ +0.59→+0.92%・サイゼリヤ −0.06→+0.25%・ゆうちょ −1.29→−1.36%。**向きの入れ替わり5のうち4が上から下**（しずおかFG 全体比 +0.08→−1.36・GMOペイメント +0.04→−0.80・良品計画 +0.09→−0.92・ゼンショー +1.27→−0.90）・下から上はタイミー（−4.96→+1.18）だけ＝全面高の朝の「全体より低い気配が上へ」（11/24・11/30・12/10）と違う形。**目印**＝8:59 の仮は A 2（エア・ウォーター +9.55・ゼンショー +1.27）＋C 1（タイミー 6.94倍）＋ぎりぎり1（積水ハウス +0.87＝買わない側に倒した）→ **寄りで確定＝A 1（エア・ウォーター +1.29）・B＋C 1（タイミー＝12/11 +22.81%〔S高〕・全体比 +1.18・前日の売買代金 6.94倍）**。外れた＝ゼンショー（+1.27→−0.90）・積水ハウス（+0.87→+0.31＝倒した5回のうち A になったのは3〔12/8 すかいらーく・12/9 TIS・12/11 すかいらーく〕・外れたのは 12/9 塩野義と今朝）。8:59 に「B にならない」と伝えたタイミーが寄りで B（12/11 も 8:59 +9.85→寄り +21.22 と大きくずれた＝2日続けて）。**エア・ウォーターは3日続けて 8:59 と寄りが大きくずれた**（12/10 S高の気配 +21.71→+2.17・12/11 は 12/10 夕方の増資・売出しと伊藤忠との資本・業務提携の開示で −7.96% で寄った・12/14 +10.52→+2.27）。りそなは成行の売り 7,581・買い 1,976（百株）で、気配の上に 1,650円 3・1,716円 1,316 の売り＝寄りまでに売りの多くが取り消されたか、買いが入った（TDnet の記録・検索とも 12/12〜14 の開示や報道なし・12/11 は銀行株がそろって下げた〔りそな −5.57%・ゆうちょ −5.39%・三井住友FG −4.40%〕・今朝のほかの銀行の気配は全体比 −2.3〜+0.1）。**寄り→9:30**（19銘柄）＝平均 +0.79%・上げ16・下げ2（富士通 −0.43%・FOOD&LIFE −0.32%）・同じ1（トライアル）＝12/11 に売られた株が戻した（ベイカレント +2.52%・GMOペイメント +2.27%・ANYCOLOR +1.59%・りそな +1.57%・ジンズ +1.30%・サイゼリヤ +1.23%）。**A 1（エア・ウォーター）+0.56%・B＋C 1（タイミー）+0.91%・目印なし17 +0.80%**（上げ14・下げ2・同じ1）＝A は目印の向き（12/4 から7日続けて・1日ずつ・この朝は1銘柄だけ）・B＋C はわずかに逆（12/11 の ANYCOLOR に続いて）。J10b 762件・40営業日／J46 659件・35営業日（あと341件）
- 上場来高値の一覧（12）は `memory/05_highs_casebook.md` の「2026-12-11 の一覧 → 12-14 朝」（サイトの一覧と同じ12・Yahoo で埋めた銘柄なし・A 1 東名・B 1 スバル興業〔TOB 7,824円へのサヤ寄せ＝形だけ〕・C 1 エヌアイデイ〔0.3億円の薄い株＝形だけ〕・寄り→9:30 平均 +0.06%＝1306 より 0.07 ポイント弱い）
- 🆕 **12/14 の引け（オーナーの 15:30 の画面・夕方に足した＝J10b・J46 の記録には入れない・読むだけ）**：出来高急増の19の寄り→大引けは平均 +0.27%（中央値 +0.38%・上げ12・下げ7）・1306 は寄り→大引け +0.15%（引け 401.4・前日比 +1.13%）。**A 1（エア・ウォーター）+0.95%・B＋C 1（タイミー）−0.36%・目印なし17 +0.27%＝9:30 と並びが逆になった**（9:30 は A +0.56・B＋C +0.91・目印なし +0.80）＝研究の目印の数字は寄り→大引け（と 9:30・10:00）なので、9:30 の見え方だけで向きを決めない（1日だけ）。J31F の形（B・C を寄り成行で売り引け成行で買い戻す）ならタイミーは +0.36%（費用前）。9:30→大引けは平均 −0.51%（1306 +0.02%）＝朝に戻した株が売り直された（富士通 −4.17%・ベイカレント −3.28%・ANYCOLOR −2.84%・ゼンショー −2.65%）。いちばん上げたのは GMOペイメント（寄り→大引け +4.49%）、りそなは寄り値 1,848.5円がその日の安値で、引けは 1,900円（前日比 −0.34%＝8:59 の S安の気配 −20.98% からほぼ戻した）。富士通は寄り→大引け −4.58%（日経平均が大きく上げた日に、任天堂・フジクラなどとともに安かった。報道では NAND のスポット価格の下落が売り材料に挙げられていた＝富士通に直接の材料ではない）。寄りで全体より高かった4は +0.74%・低かった15は +0.15%（J22 の向きと逆・1日だけ）。上場来高値の12の引けは事例帳の同じ節

## 📦 2026-12-11 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/11 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/11（金）＝メジャーSQ と全面安が重なった朝（前夜の米国はダウ −1,586ドル・ナスダック約 −3%＝AI 投資の先行き不安と FRB の早めの追加利上げへの警戒・米11月の物価指数は予想どおり・1306 −2.51%）に、8:59 の気配が全体の窓へ寄った（全体比が0に近づいたのは19のうち14＝11/6・11/20 と同じ形）。決算の朝のタイミーは 8:59 +9.85% → 寄り +21.22%（11.37 ポイントの広がり＝743件で広がりの1番目）→ 9:27 に S高。8:59 の A・B 9 のうち寄りで残ったのは6＋寄りで新しい A 2＝A 7・B 1（ANYCOLOR・C も）。寄りのあと B＋C は +3.10%・A 7 は −0.47%・目印なし11 は −0.02%（1306 +0.35%）**：一覧＝`hot`（12/10）の20銘柄のうち18＋**8091 ニチモウ**（サイトの18番目は 8309 三井住友トラスト＝番号の入れ違いとみられる・20位の日本酸素は板に無い＝記録しない）＋1306。前日終値は画面とサイトのデータで18銘柄・ニチモウは Yahoo と一致・始値は画面と Yahoo の日足で18が一致（タイミーは Yahoo に今日の足がまだ無い）。**8:59 の板が19銘柄そろった→記録19件・J46 も19件**（S高・S安の気配なし）。画面は 08:59:01／:14／:27・:14 と :27 の両方に写った4銘柄〔出光・マキタ・ZOZO・すかいらーく〕は :27（この13秒で中値が動いたのは出光 +2.56・ZOZO +2.24・マキタ −1.19 ポイント＝深い気配はもう戻り、浅い気配はもう下げていた）・共立メンテナンス〔4,419円〕・ニチモウ〔2,340円〕は売りと買いの気配が同じ値段。9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方・9:29 より前が最後の約定＝タイミー 09:27:42〔S高〕・ニチモウ 09:17:49・カカクコム 09:29:54）。全体の窓＝**1306 −2.51%**（始値 399.5・前日終値 409.8・8:59 の気配 −2.38%＝寄り値に近かった・Yahoo は 1306／1475／1348 とも 12/10 の日足が無い＝5分足の 15:20 で 1475 約 −2.55%・1348 約 −2.40%）・1306 は寄り→9:30 **+0.35%**（9:30 は 400.9）。全体比が0に近づいたのは14・離れたのは5／窓が縮んだのは11・広がったのは8＝縮みの平均 +0.66 ポイント（39日のうち32番目・タイミーを除くと +1.33＝11番目）。縮み＝**ZOZO −7.71→−1.50%（6.21＝743件で30番目）・ベイカレント −10.00→−4.35%（5.65＝38番目）・出光 −6.23→−1.95%（4.28＝65番目）・KADOKAWA −5.55→−1.55%（4.00＝74番目）**・山崎製パン +2.91→+0.25%（2.66）・共立メンテナンス +2.10→−0.30%（1.80）・りそな −5.88→−4.21%（1.67）・FOOD&LIFE −5.86→−4.64%（1.22）・任天堂 −2.46→−1.66%（0.80）・サイバーエージェント −2.96→−2.44%・すかいらーく −1.38→−0.88%／広がり＝**タイミー +9.85→+21.22%（11.37＝743件で広がりの1番目・それまでの最大は1円刻みのランドを除くと 11/25 野村マイクロの 3.71・12/10 18:17 の中間決算〔営業益が実質48%増〕・8:59 の成行の買いが売りの2.6倍）・マキタ −1.18→−2.84%（1.66＝広がりの26番目）・五洋建設 −0.55→−2.12%（1.57＝30番目）・マツダ −0.52→−1.53%（1.01＝64番目）**・ニチモウ 0.00→−0.56%・QPS −3.40→−3.74%・ANYCOLOR −0.22→−0.44%・カカクコム +0.23→+0.24%／**向きが入れ替わったのは1＝共立メンテナンス（上から下）**。目印（寄り値で確定）＝**B＋C 1（ANYCOLOR 全体比 +2.07・12/10 +17.24%・売買代金 10.8倍＝10倍以上の強い C）・A 7（タイミー +23.73・山崎製パン +2.76・カカクコム +2.75〔TOB 中＝形だけ〕・共立メンテナンス +2.21・ニチモウ +1.96〔薄い株＝形だけ〕・すかいらーく +1.64・ZOZO +1.02）・C はほかに無し（いちばん大きいカカクコムで 2.5倍）**。B候補のもう1つ FOOD&LIFE（12/10 +5.66%）は寄りの全体比 −2.12 で B にならない。**8:59 に伝えた A・B 9 のうち寄りで残ったのは6**・外れた3＝マツダ +1.86→+0.99（ぎりぎり）・五洋建設 +1.83→+0.40・マキタ +1.20→−0.32＝どれも 8:59 の全体比 +2 未満（+2 以上の6は全部残った）。**8:59 にぎりぎり +0.996 で買わない側に倒したすかいらーくは寄りで A**（12/8 すかいらーく・12/9 TIS に続いて3度目）。寄りで新しい A は ZOZO（8:59 は全体比 −5.33）。寄り→9:30（費用前）＝**19のうち上げ9・下げ10・平均 −0.02%（中央値 −0.04%）**（1306 +0.35%）：上げ＝**ANYCOLOR +3.10%・QPS +3.07%**・五洋建設 +1.87%・サイバーエージェント +1.63%・タイミー +1.32%（9:27 に S高で止まった）・りそな +1.16%・出光 +1.11%・マツダ +1.00%・マキタ +0.19%／下げ＝**FOOD&LIFE −6.98%（9:30 は前日比 −11.30%・検索では理由は見つからず＝12/3 の11月の月次の下げとは別の日）**・すかいらーく −1.82%・山崎製パン −1.31%・KADOKAWA −1.28%・任天堂 −1.08%・共立メンテナンス −0.95%・ベイカレント −0.94%・ZOZO −0.34%・カカクコム −0.16%・ニチモウ −0.04%。**B＋C 1＝+3.10%（目印の逆）・A 7＝−0.47%（中央値 −0.34%）・目印なし11＝−0.02%（中央値 +1.00%）**＝A だけなら目印の向き（12/4 から6日続けて）・B＋C を入れた8は −0.03% で差なし（1日ずつの話で判定ではない）。9:30 で前日終値より上にいたのは19のうち3（ANYCOLOR・カカクコム・タイミー）。J46 読むだけ＝すかいらーく 52.2%（→ 9:30 −1.82%）・カカクコム 39.6%（→ −0.16%・TOB 中）・タイミー 35.4%（→ +1.32%・S高）・ANYCOLOR 35.3%（→ +3.10%）・マキタ 34.0%（→ +0.19%）・ZOZO 32.9%（→ −0.34%）・ほかは 9.1〜26.4%。上場来高値の23銘柄は事例帳へ（画面に20・残りの3〔オーバル・東名・東京自働機械〕は Yahoo で埋めた・前日終値はサイトの `jp-highs.json` と20とも一致・始値は Yahoo と20とも一致・A 11・B 1・C 0・21が全体より高く寄った・寄り→9:30 平均 −0.70%＝1306 より 1.05 ポイント弱い・エア・ウォーター −6.3%＝9:30 は前日比 −13.77%）

## 📦 2026-12-10 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/10 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/10（木）＝FOMC（0.25% の利上げ・2027年にあと2回の見通し）の翌朝の全面高（前夜の米国は SOX +3.29%・ナスダック +0.15%・1306 +1.01%）に、8:59 のストップ高の気配が寄りで崩れた（エア・ウォーター +21.71→+2.17%＝19.53 ポイント＝724件で1番目の縮み）。縮みの平均 +2.40 ポイントは38日のうち1番目（エア・ウォーターを除くと +1.45＝7番目）。8:59 の A 7 のうち寄りで残ったのは4・B 2 は両方外れた＝A 4・B 0・C 0。寄りのあと A 4 は −1.17%・目印なし15 は +0.80%（1306 +0.24%）**：一覧＝`hot`（12/9）の20銘柄のうち19＋1306（**20位のりそなは板に無い**＝記録しない）。前日終値は画面・サイトのデータ・Yahoo で19銘柄とも一致・始値は画面と Yahoo の日足で19とも一致（1306 も）。**8:59 の板が19銘柄そろった→記録19件・J46 は18件**（エア・ウォーターは S高の気配＝11/2 の決まりどおり数量を渡さない）。画面は 08:59:01／:14／:27・:14 と :27 の両方に写った4銘柄〔任天堂・KOKUSAI・メタプラネット・サイバーエージェント〕は :27（この13秒で中値が動いたのは任天堂 −0.11・サイバーエージェント −0.31 ポイント）・エア・ウォーター〔3,925円〕・デンカ〔2,999円〕・ブラザー〔4,760円〕・GNI〔2,353円〕は売りと買いの気配が同じ値段。9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方・9:29 より前が最後の約定＝ジンズ 09:29:22・エア・ウォーター 09:28:39）。全体の窓＝**1306 +1.01%**（始値 410.7・前日終値 406.6・8:59 の気配 +1.05%＝寄り値に近かった・1475 +0.80%・1348 +0.96%・2557 は Yahoo に今日の足がまだ無い）・1306 は寄り→9:30 **+0.24%**（9:30 は 411.7）。全体比が0に近づいたのは17・離れたのは2／窓が縮んだのは16・広がったのは3＝縮みの平均 +2.40 ポイント（38日のうち1番目）。縮み＝**エア・ウォーター +21.71→+2.17%（19.53＝724件で1番目・3,925円＝値幅の上限・08:59:01 の画面で成行の買い 829 百株が売り 119 百株の7倍・開示もニュースも見つからず・9:30 までの出来高は約15万株）・ブラザー +8.73→+1.51%（7.22＝21番目・理由は見つからず）・富士通 +6.01→+0.30%（5.71＝36番目・12/9 夕方にフィジカルAI の基盤の発表）・ANYCOLOR +16.98→+13.10%（3.88＝72番目・12/9 15:30 に決算と上方修正）**・KADOKAWA +2.95→+0.87%・ジンズ +2.51→+0.82%・デンカ +3.52→+1.90%・任天堂 −3.54→−2.03%・ゼンショー +1.60→+0.27%・ベイカレント −4.98→−4.03%・メタプラネット +9.33→+8.96%・日本電気 +0.89→+0.54%・サイバーエージェント −1.94→−1.65%・東洋水産 −0.93→−0.83%・KOKUSAI +3.52→+3.47%・DeNA −0.97→−0.94%／広がった3＝GNI +0.60→+0.98%・東急不動産 −0.44→+0.80%・Synspective −0.77→+1.12%／**向きが入れ替わったのは2＝どちらも下から上（東急不動産・Synspective）**＝11/24・11/30 の全面高の朝と同じ。目印（寄り値で確定）＝**A 4（ANYCOLOR 全体比 +12.10・メタプラネット +7.95・KOKUSAI +2.46・エア・ウォーター +1.16）・B 0・C 0（いちばん大きいゼンショーでも 2.8倍）**。B候補の5つ（東洋水産 12/9 +6.74%・任天堂 +6.01%・ジンズ +5.29%・KADOKAWA +5.24%・日本電気 +5.15%）は寄りの全体比 −1.83／−3.04／−0.19／−0.14／−0.47 で B にならない。**8:59 に伝えた A 7 のうち寄りで残ったのは4**・外れた3＝ブラザー +7.68→+0.50・富士通 +4.96→−0.71・デンカ +2.48→+0.89＝全体比が大きくても外れる（11/30 中部電力・12/8 TIS・12/9 横浜ゴムと同じ）。**8:59 の B 2 は寄りで両方外れた**（ジンズ +1.47→−0.19＝8:59 に「外れてもおかしくない」と伝えた・KADOKAWA +1.91→−0.14）＝11/30 から 8:59 の B は17のうち14が寄りでも B。8:59 に「寄りで B になりうる」と伝えた日本電気（全体比 −0.15）は −0.47 で B にならなかった。寄り→9:30（費用前）＝**19のうち上げ13・下げ6・平均 +0.39%（中央値 +0.60%）**（1306 +0.24%）：上げ＝**任天堂 +2.35%・ベイカレント +2.05%・GNI +1.99%・ブラザー +1.73%**・メタプラネット +1.37%・KADOKAWA +1.32%・ジンズ +1.21%・東洋水産 +0.87%・ゼンショー +0.69%・DeNA +0.60%・富士通 +0.49%・サイバーエージェント +0.16%・デンカ +0.03%／下げ＝**ANYCOLOR −3.35%（9:30 は前日比 +9.31%）・エア・ウォーター −1.37%・KOKUSAI −1.31%**・東急不動産 −0.71%・日本電気 −0.59%・Synspective −0.14%。**A 4＝−1.17%・目印なし15＝+0.80%（中央値 +0.69%）**＝目印の向き（12/4・12/7・12/8・12/9 に続いて5日続けて・1日ずつの話で判定ではない）。9:30 で前日終値より上にいたのは19のうち15。J46 読むだけ＝ANYCOLOR 75.8%（→ 9:30 −3.35%・決算の朝）・富士通 19.2%（→ +0.49%）・日本電気 15.9%（→ −0.59%）・デンカ 15.0%（→ +0.03%）・ジンズ 10.2%（→ +1.21%）・KADOKAWA 10.1%（→ +1.32%）・ほかは 1.6〜8.2%。上場来高値の18銘柄は事例帳へ（画面に全部そろった・前日終値はサイトの `jp-highs.json` と18とも一致・始値は Yahoo と18とも一致・A 0・B 0・C 0・15が全体より低く寄った・寄り→9:30 平均 −0.09%＝1306 より 0.33 ポイント弱い＝11/30 の全面高の朝と同じ向き）

## 📦 2026-12-09 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/9 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/9（水）＝12/8 に大きく上げた半導体が売り戻された朝（KOKUSAI 12/8 +11.88%・SBG +7.52%・ディスコ +5.51%・SCREEN +5.04%・前夜の米国は SOX −0.65%・ナスダック +0.84%・FOMC 12/8〜9 の最中・1306 −0.66%）に、8:59 の深い気配は寄りで縮んだが、8:59 で浅かった同じ分野の株は寄りで深くなった（ディスコ −2.12→−3.99%）＝11/25 と同じ形。8:59 の A 5 のうち寄りで残ったのは2（横浜ゴム 全体比 +5.49 は向きごと入れ替わって外れた）＋寄りで新しい A 1（8:59 にぎりぎり +0.85 で買わない側に倒した TIS）＝A 3・B 0・C 0。寄りのあと、低く寄った半導体・電線は買い戻され、A 3 は −0.23%・目印なし16 は +1.35%（ランドを除く15は +0.61%・1306 +0.12%）**：一覧＝`hot`（12/8）の20銘柄のうち19＋1306（**20位の信越化学は板に無い**＝記録しない）。前日終値は画面・サイトのデータ・Yahoo で19銘柄とも一致・始値は画面と Yahoo の日足で19とも一致（1306 も）。**8:59 の板が19銘柄そろった→記録19件・J46 も19件**（S高・S安の気配なし・ランドの最良気配の数量は画面で末尾が切れていた〔1,161,…／1,157,… 百株〕＝12/8 と同じく下3桁を切り捨てて数えた）。画面は 08:59:00／:15／:27・:15 と :27 の両方に写った4銘柄〔横浜ゴム・SWCC・J.フロント・マネーフォワード〕は :27（この12秒で4つとも中値が 0.2〜0.9 ポイント上がった）・SWCC〔1,842.5円〕とディスコ〔46,650円〕は売りと買いの気配が同じ値段。9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方・ランドの最後の約定は 09:19:40）。全体の窓＝**1306 −0.66%**（始値 406.9・前日終値 409.6・8:59 の気配 −0.84%・1475 −0.69%・1348 −0.44%＝筋が通っていた・**2557 は +0.18% と外れた**＝12/2・12/8 に続いて3度目）・1306 は寄り→9:30 **+0.12%**（9:30 は 407.4）。全体比が0に近づいたのは13・離れたのは6／窓が縮んだのは12・広がったのは7＝縮みの平均 +0.86 ポイント（37日のうち25番目・1円刻みのランドを除くと +1.21）。縮み＝**SWCC −6.35→−2.03%（4.32 ポイント＝705件で58番目）・SCREEN −8.01→−3.97%（4.04＝65番目）・横浜ゴム +4.65→−0.83%（3.82＝70番目・向きごと入れ替わった）・ジンズ +12.95→+9.87%（3.08＝100番目・8:59 は成行の買いが売りの9.5倍）・出光 +2.61→+0.04%（2.57＝124番目）**・メイコー −3.60→−1.22%・マネーフォワード −2.41→+0.07%・KOKUSAI −7.02→−5.34%・J.フロント +1.96→−0.39%・SBG −3.61→−3.27%・すかいらーく −0.32→−0.14%・FOOD&LIFE +0.71→+0.62%／広がった7＝**ランド −5.56→−11.11%（12/8 と同じ数字・8.5円→8円の1円刻み）・ディスコ −2.12→−3.99%（705件で広がりの19番目）・TIS +0.01→+1.47%（32番目）**・メタプラネット −1.15→−1.53%・ミネベアミツミ −0.81→−1.15%・レーザーテック −2.48→−2.76%・塩野義 +0.01→−0.23%／**向きが入れ替わったのは4＝上から下3（横浜ゴム・J.フロント・塩野義〔わずか〕）・下から上1（マネーフォワード）**。目印（寄り値で確定）＝**A 3（ジンズ 全体比 +10.53・TIS +2.13・FOOD&LIFE +1.28）・B 0・C 0（いちばん大きいミネベアミツミでも約3倍）**。B候補の4つ（KOKUSAI・SBG・ディスコ・SCREEN）は寄りの全体比 −4.68／−2.61／−3.33／−3.31 で B にならない。**8:59 に伝えた A 5 のうち寄りで残ったのは2（ジンズ・FOOD&LIFE）**・外れた3＝横浜ゴム +5.49→−0.17（12/8 +4.67% で B候補にわずかに届かない株）・出光 +3.45→+0.70・J.フロント +2.80→+0.26（12/8 の 15:30 に「不祥事・事故・調査」の区分の開示・中身は確かめていない）＝全体比が大きくても外れる（11/30 中部電力・12/8 TIS と同じ）。**8:59 にぎりぎり +0.85 で「買わない側に倒す」と伝えた TIS は寄りで A（+2.13）**＝12/8 のすかいらーくに続いて2日続けて倒した向きが合った・同じくぎりぎりの塩野義（+0.86）は +0.43 で外れた。8:59 で「外れてもおかしくない」と伝えた FOOD&LIFE は残った（+1.55→+1.28）。寄り→9:30（費用前）＝**19のうち上げ13・下げ6・平均 +1.10%（ランドの +12.50% を除く18は +0.47%・中央値 +0.45%）**（1306 +0.12%）：上げ＝ランド +12.50%（8円→9円＝12/8 と同じ）・**メイコー +5.95%（9:30 は前日比 +4.67%）・SWCC +2.75%・SBG +2.61%・FOOD&LIFE +2.22%**・横浜ゴム +1.41%・J.フロント +1.39%・ミネベアミツミ +1.34%・レーザーテック +0.81%・すかいらーく +0.45%・SCREEN +0.37%・ディスコ +0.20%・TIS +0.09%／下げ＝**ジンズ −2.99%（9:30 は前日比 +6.58%）・出光 −2.79%・メタプラネット −2.33%**・KOKUSAI −1.24%（前日比 −6.51%）・塩野義 −1.04%・マネーフォワード −0.73%。**A 3＝−0.23%・目印なし16＝+1.35%（ランドを除く15は +0.61%・中央値 +0.45%）**＝目印の向き（12/4・12/7・12/8 に続いて4日続けて・1日ずつの話で判定ではない）。J46 読むだけ＝ランド 105%（→ 9:30 +12.5%・1円刻み）・すかいらーく 45.6%（→ +0.45%）・ジンズ 37.5%（→ −2.99%）・ミネベアミツミ 24.0%（→ +1.34%）・ほかは 1.6〜9.6%。ジンズの +13% の理由は、サイトの TDnet のデータ（12/8 の開示なし）とニュース検索では見つからなかった（12/4 の引け後の開示〔サイトの TDnet のデータでは「その他」の区分〕のあと 12/7 に +7.79%）。上場来高値の18銘柄は事例帳へ（画面に全部そろった・前日終値はサイトの `jp-highs.json` と18とも一致・16は 12/7 の一覧にも入っていた守りの株・A 4・B 0・C 1〔神田通信機 70倍・薄い株〕・寄り→9:30 平均 +0.36%＝1306 より 0.24 ポイント強い・12/8 の朝の −1.31 ポイントから戻した）

## 📦 2026-12-08 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/8 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/8（火）＝AI・半導体が売られた朝（前夜の米ナスダック約 −1.7%・FOMC 12/8〜9 の前・1306 −1.10%）に、8:59 の深い気配が寄りで大きく戻った（縮み13・広がり6・縮みの平均 +1.41 ポイント＝36日のうち9番目／1円刻みのランドを除くと +1.80＝3番目）。SWCC の S安の気配 −20.39% は −4.08% で寄った（16.31 ポイント＝686件で1番目の縮み）。8:59 の A 3・B 1 のうち寄りで残ったのは3（TIS が外れた）＋寄りで新しい A 1（すかいらーく）＝A 3・B 1・C 0。寄りのあと深く売られた AI・半導体・電線は買い戻され、A・B の4は −1.26%・目印なし（ランドを除く14）は +0.42%（1306 +0.42%）**：一覧＝`hot`（12/7）の20銘柄のうち19＋1306（**20位のイオンは板に無い**＝記録しない）。前日終値は画面・サイトのデータ・Yahoo で19銘柄とも一致・始値は画面と Yahoo の日足で19とも一致（1306 も）。**8:59 の板が19銘柄そろった→記録19件・J46 は18件**（SWCC は S安の気配〔1,962円 − 値幅 400円＝1,562円〕で両側に数量があっても数えない＝11/2 の決まりどおり。ランドの最良気配の数量は画面で末尾が切れていた〔1,199,…／1,272,…百株〕＝前の日の売買代金から7桁と分かるので下3桁を切り捨てて数えた・誤差0.1%未満）。画面は 08:59:08／:23／:36・:23 と :36 の両方に写った4銘柄〔日本酸素・きんでん・SWCC・東北電力〕は :36（日本酸素はこの13秒で中値が 6,192→6,259.5＝+1.05 ポイント）・野村総研〔7,130円〕は売りと買いの気配が同じ値段。9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方・ランドの最後の約定は 09:24:26）。全体の窓＝**1306 −1.10%**（始値 404.7・前日終値 409.2・8:59 の気配 −0.97%＝寄り値に近い・1475 −1.09%・1348 −1.01%＝筋が通っていた・**2557 は −2.01% と外れた**＝12/2 と同じ）・1306 は寄り→9:30 **+0.42%**（9:30 は 406.4）。全体比が0に近づいたのは14・離れたのは5（ジンズ・東宝・すかいらーく＝全体より高かった守りの株が寄りでさらに高くなった・大阪チタニウム・ランド）。縮み＝**SWCC −20.39→−4.08%（16.31 ポイント＝686件で1番目・11/2 ミスミの S高 16.05 を抜いた・8:59 は成行の売りが買いの6.2倍〔1,652 対 265 百株〕・開示もニュースも見つからなかった）・イビデン −7.45→−3.45%（4.01＝64番目）・FOOD&LIFE −6.00→−2.28%（3.72＝72番目）・野村総研 −4.28→−1.41%（2.87＝101番目）・東北電力 −3.47→−0.69%（2.78＝105番目）・TIS +2.01→−0.11%（1.90＝155番目）**・きんでん −4.00→−2.79%・日本酸素 −2.29→−1.56%・トレンドマイクロ −2.36→−1.72%・日産 −1.43→−0.94%・メタプラネット +0.39→±0.00%・マネーフォワード −3.16→−2.98%・浜松ホトニクス −4.64→−4.54%／広がった6＝**ランド −5.56→−11.11%（686件で広がりの1番目＝9円の株の1円刻み〔8:59 の中値 8.5円→寄り 8円〕のせい）**・日本電気 −0.25→−1.19%・東宝 +0.60→+1.39%・大阪チタニウム −2.07→−2.64%・ジンズ +1.08→+1.45%・すかいらーく +0.01→+0.32%／**向きが入れ替わったのは TIS だけ（上から下）**。目印（寄り値で確定）＝**A 3（東宝 全体比 +2.49・すかいらーく +1.42・メタプラネット +1.10）・B 1（ジンズ +2.54＝12/7 +7.79%）・C 0（いちばん大きいメタプラネットでも約4倍）**。B候補のトレンドマイクロ（12/7 +6.06%）は寄りの全体比 −0.62・マネーフォワード（+5.47%）は −1.88 で B にならない。**8:59 に伝えた A 3・B 1 のうち寄りで残ったのは3**（外れたのは全体比がいちばん大きかった TIS +2.97→+0.99＝ぎりぎりで外れた）・**8:59 にぎりぎり +0.98 で「買わない側に倒す」と伝えたすかいらーくは寄りで A**（+1.42）・東宝（+1.57）とメタプラネット（+1.36）は「外れてもおかしくない」と伝えたが残った＝11/30 からの6日で 8:59 の B は15のうち14が寄りでも B。寄り→9:30（費用前）＝**19のうち上げ8・下げ11・平均 +0.70%（ランドの +12.50% を除く18は +0.04%・中央値 −0.45%）**（1306 +0.42%）：上げ＝ランド +12.50%（8円→9円）・**浜松ホトニクス +3.33%・SWCC +3.24%（9:30 は前日比 −0.97%）・イビデン +3.00%・大阪チタニウム +2.60%**・日本酸素 +0.95%・きんでん +0.41%・日本電気 +0.13%／下げ＝**マネーフォワード −2.67%（前日比 −5.57%）・東宝 −2.19%・トレンドマイクロ −2.12%（前日比 −3.80%）**・野村総研 −1.27%・すかいらーく −1.05%・ジンズ −1.00%・メタプラネット −0.79%・日産 −0.65%・東北電力 −0.57%・FOOD&LIFE −0.33%・TIS −0.24%。**A 3＝−1.34%（中央値 −1.05%）・B 1＝−1.00%・目印なし15＝+1.22%（ランドを除く14＝+0.42%）**＝目印の向き（12/4・12/7 に続いて3日続けて・1日ずつの話で判定ではない）。深く売られた AI・半導体・電線は寄りのあと買い戻され、全体より高く寄った守りの株（東宝・すかいらーく）と、前の日に上げて今朝安く寄った IT（マネーフォワード・トレンドマイクロ）は売られた。11/25（一つの分野が売られた朝）の「浅い気配が寄りで深くなる」は日本電気など一部だけ。J46 は 585件・31営業日（あと415件）。上場来高値（12/7 の一覧・44銘柄）は36が全体より高く寄り、寄り→9:30 は平均 −0.89%（1306 より 1.31 ポイント弱い・A 23 は −1.32%・目印なし19 は −0.35%）＝`memory/05_highs_casebook.md`。オーナーの画面の15位は東海リース（9761）で、サイトの一覧の吉野家（9861）の打ち間違いの可能性

## 📦 2026-12-07 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/7 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/7（月）＝全体が少し高い朝（1306 +0.58%）に、8:59 の気配が寄りで縮まずに広がった（広がり11・縮み8＝縮みの平均 +0.24 ポイントは35日のうち34番目）。8:59 の A 7 のうち6が寄りでも A・B 1（富士通）も残り、寄りで新しい A が2＝A 8・B 1・C 0。金曜に深く売られた電線・半導体・非鉄は高く寄ったあと売り直され、A 8 の寄り→9:30 は −2.10%・目印なし10 は −1.09%（1306 −0.15%）**：一覧＝`hot`（12/4）の20銘柄のうち19＋1306（**20位のニデックは板に無い**＝記録しない）。前日終値は画面・サイトのデータ・Yahoo で19銘柄とも一致・始値は画面と Yahoo の日足で19とも一致（1306 も）。**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:01／:16／:30・:16 と :30 の両方に写った4銘柄〔小野薬品・Synspective・古河電工・マネーフォワード〕は :30・FFRI〔7,700円〕と日本精工〔974.2円〕は売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 +0.58%**（始値 413.6・前日終値 411.2・8:59 の気配 +0.50%＝寄り値に近い・1475 +0.52%・1348 +0.64%＝筋が通っていた・2557 は Yahoo に 12/7 の足がまだ無い）・1306 は寄り→9:30 **−0.15%**（9:30 の 413.0 がそこまでの安値）。全体比が0に近づいたのは9・離れたのは10／窓が縮んだのは8・広がったのは11：縮み＝**イビデン +5.89→+1.65%（4.24 ポイント＝667件で58番目）・富士通 +6.55→+3.08%（3.47＝80番目・08:59:30 に成行の買いが売りの2.7倍〔4,064 対 1,499 百株〕）**・フジクラ +1.75→+0.06%（1.69）・FFRI +3.08→+2.01%（1.07）・小野薬品 −0.92→−0.02%（0.90）・住友電工 −0.86→+0.19%（0.66）・メタプラネット −11.07→−10.71%（0.36・成行の売りが買いの2.4倍）・JR西日本 −1.14→−0.85%（0.30）＝その日の縮みの平均 +0.24 ポイント（35日のうち34番目）／広がった11＝**古河電工 +0.70→+2.25%（667件で広がりの25番目）・マネーフォワード +2.07→+3.14%（50番目）・日本精工 −0.30→+1.32%（54番目）**・トレンドマイクロ +0.15→+1.06%・Synspective +2.53→+3.33%・ベイカレント +1.24→+2.03%・ソフトバンクグループ −0.11→−0.92%・東洋エンジニアリング +2.63→+3.24%・SHIFT +0.49→+1.02%・三井金属 +2.24→+2.34%・MS&AD +0.38→+0.39%／**向きが入れ替わったのは2・どちらも下から上（日本精工・住友電工）**＝全体が少し高い朝に、浅い上の気配の多くが寄りでさらに高くなった（大きい気配は縮んだ）。目印（寄り値で確定）＝**A 8（Synspective 全体比 +2.75・東洋エンジニアリング +2.66・マネーフォワード +2.56・三井金属 +1.76・古河電工 +1.67・ベイカレント +1.45・FFRI +1.42・イビデン +1.07）・B 1（富士通 +2.49＝12/4 +5.36%）・C 0（いちばん大きい SHIFT でも 3.2倍）**。B候補の SHIFT（12/4 +7.61%）は寄りの全体比 +0.44 で B にならない。**8:59 に伝えた A 7 のうち寄りで残ったのは6（外れたのはフジクラ +1.25→−0.52）・B 1 は残った**（8:59 に「外れてもおかしくない」と伝えたぎりぎりの3つのうち、マネーフォワード +1.57→+2.56・三井金属 +1.74→+1.76 は残った）＝11/30 からの5日で 8:59 の B は14のうち13が寄りでも B。寄りで新しい A は2（古河電工 +0.20→+1.67・ベイカレント +0.74→+1.45＝どちらも 8:59 は目印なし）。イビデンは全体比 +5.39→+1.07 のぎりぎりで A に残った。寄り→9:30（費用前）＝**19のうち上げ4・下げ15・平均 −1.49%・中央値 −1.18%**（1306 −0.15%）：上げ＝**マネーフォワード +4.43%（9:30 は前日比 +7.71%・理由は確かめていない）**・小野薬品 +1.96%・トレンドマイクロ +0.76%・JR西日本 +0.70%／下げ＝**古河電工 −6.26%（寄り 2,155円→9:30 2,020円＝前日比 −4.15%）・フジクラ −5.26%（前日比 −5.21%）・住友電工 −4.78%（前日比 −4.60%）**・Synspective −3.94%・三井金属 −3.54%・東洋エンジニアリング −3.09%・イビデン −2.67%・ソフトバンクグループ −1.40%・MS&AD −1.26%・FFRI −1.18%・メタプラネット −0.80%・富士通 −0.67%・日本精工 −0.66%・ベイカレント −0.53%・SHIFT −0.12%。**A 8＝−2.10%（中央値 −2.88%）・B 1＝−0.67%・目印なし10＝−1.09%（中央値 −0.73%）**＝目印の向き（12/4 に続いて2日続けて・1日ずつの話で判定ではない）。金曜に深く売られた電線3社（12/4 古河電工 −7.30%・フジクラ −4.99%・住友電工 −3.08%）は高く寄ったあと 9:30 までに前日終値より下へ売り直された。J46 の比率（読むだけ）がいちばん大きかったのはメタプラネット 19.7%（寄り→9:30 −0.80%）・Synspective 15.5%（−3.94%）・富士通 10.7%（−0.67%）。上場来高値の35（12/4 の一覧）は事例帳（`memory/05_highs_casebook.md`）

## 📦 2026-12-04 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/4 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/4（金）＝全体が少し安い朝（1306 −0.24%）に、8:59 の B 2 は寄りで2つとも残った（古河電工 +8.98→+2.60%＝6.39 ポイント・648件で25番目の縮み／東洋エンジニアリング +7.64→+3.64%＝3.99・63番目）。浅い気配の多くは寄りで深くなり（広がり11・縮み8）、B 2 の寄り→9:30 は −1.21%・目印なし17 は −0.13%（12/1〜12/3 の逆向きのあと、4日目で目印の向き・1日だけ）**：一覧＝`hot`（12/3）の20銘柄のうち19＋1306（**20位の Synspective は板に無い**＝記録しない）。前日終値は画面・サイトのデータ・Yahoo で19銘柄とも一致・始値は画面と Yahoo の日足で19とも一致（1306 も）。**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:00／:14／:26・:14 と :26 の両方に写った4銘柄〔マツダ・JR西日本・オンコリス・ファーストリテイリング〕は :26・アンリツ〔2,333.5円〕とファーストリテイリング〔78,050円〕は売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方・KLab は最後の約定 09:28:51）。全体の窓＝**1306 −0.24%**（8:59 の気配 −0.27%＝寄り値に近い・1475 −0.39%・1348 −0.26%・2557 −0.17%＝4つとも筋が通っていた）・1306 は寄り→9:30 **+0.05%**。全体比が0に近づいたのは10・離れたのは9／窓が縮んだのは8・広がったのは11：縮み＝**古河電工 +8.98→+2.60%（6.39 ポイント＝648件で25番目・08:59:00 に 2,478.0円の売り 11,959・2,477.5円の買い 11,278 百株が並び、成行の買いが売りの3.7倍〔10,315 対 2,756〕だったのに 2,332.5円で寄った＝12/2〔+19.09→+7.08%〕に続いて同じ銘柄で2度目・11/30 の中部電力と合わせて3度目）**・東洋エンジニアリング +7.64→+3.64%（3.99＝63番目）・アンリツ −2.91→−0.02%（2.89＝95番目・12/2 に売出しの開示）・小野薬品 −4.80→−2.52%（2.28）・JR西日本 −2.85→−0.84%（2.01）・オンコリス −5.35→−4.56%・良品計画 −0.80→−0.02%・武田 −2.04→−1.77%＝その日の縮みの平均 +0.69 ポイント（34日のうち27番目）／広がった11＝**日産 −0.81→−2.30%（648件で広がりの27番目）・MS&AD +0.01→−1.47%（28番目）**・東京瓦斯 −0.21→−1.02%・ジーエヌアイ −0.63→−1.39%・F&LC +0.04→−0.43%・KLab −2.00→−2.40%・メタプラネット −5.94→−6.25%・マツダ・ファーストリテイリング・東京電力・大阪チタ（−0.24→+0.27%）／**向きが入れ替わったのは4・上から下3（東京電力 +0.28→−0.40%・F&LC・MS&AD）・下から上1（大阪チタ）**＝全体が少し安い朝に、8:59 で前日終値の近くにいた気配の多くが下へ寄った。目印（寄り値で確定）＝**A 0・B 2（東洋エンジニアリング 全体比 +3.88＝12/3 +10.53%・古河電工 +2.83＝12/3 +7.90%）・C 0（いちばん大きい KLab でも 3.5倍）**。B候補5のうち KLab・ジーエヌアイ・オンコリスは安く寄った（全体比 −2.16・−1.16・−4.32）。**8:59 に伝えた B 2 は寄りで2つとも残った**＝11/30（6）・12/2（3）・12/3（2のうち1）と合わせて、11/30 からの4日で 8:59 の B は13のうち12が寄りでも B（外れたのは 12/3 のぎりぎり +1.05 の1つ・それより前の 11/26 にはテルモ +4.58→+0.93 も外れた）。8:59 の A は0・寄りでも新しい A は0。寄り→9:30（費用前）＝**19のうち上げ9・下げ9・同じ1（KLab）・平均 −0.24%・中央値 ±0.00%**（1306 +0.05%）：上げ＝ジーエヌアイ +2.43%・オンコリス +1.66%・F&LC +1.34%・メタプラネット +1.33%・アンリツ +1.10%・大阪チタ +0.74%・MS&AD +0.69%・古河電工 +0.56%・ファーストリテイリング +0.05%／下げ＝**東洋エンジニアリング −2.97%（寄りが高値の 2,219円・9:30 は前日比 +0.56%）**・小野薬品 −2.68%（9:30 は前日比 −5.13%）・東京瓦斯 −2.11%（12/3 の A・9:30 が安値＝2日続けて寄りのあと下げ）・JR西日本 −1.95%（9:30 が安値）・日産 −1.71%（前日比 −3.97%）・東京電力 −1.22%・マツダ −1.11%・武田 −0.55%・良品計画 −0.15%。**B 2＝−1.21%（東洋エンジニアリング −2.97・古河電工 +0.56）・目印なし17＝−0.13%（中央値 ±0.00%）**＝目印の向き（12/1 の C・12/2 の A と B・12/3 の A と B が逆向きだったあと・1日ずつの話で判定ではない）。寄りで深く安かった3つ（メタプラネット・オンコリス・ジーエヌアイ＝うち2つは 12/3 の B候補）は寄りのあと戻した。J46 の比率（読むだけ）がいちばん大きかったのはメタプラネット 19.7%（寄り→9:30 +1.33%）・東洋エンジニアリング 17.1%（−2.97%）・MS&AD 9.1%（+0.69%）。上場来高値の33（12/3 の一覧）は事例帳（`memory/05_highs_casebook.md`）

## 📦 2026-12-03 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/3 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/3（木）＝全体が少し高い朝（1306 +0.53%）に、日本ペイントの 8:59 の気配 −9.99% が寄りで −2.05% まで戻り（7.94 ポイント＝629件で16番目の縮み）、古河電工は 8:59 の −5.07% から −1.42% で寄って 9:30 までに +8.02%（前日比 +6.48%）。8:59 の A 3・B 2 はどちらも1つだけ残り（B が外れたのは 11/30 から数えて初めて）、寄りで新しい A が1つ（日本製鋼所＝向きごと入れ替わった）。A と B の3つの寄り→9:30 は +2.27%・目印なし16 は +1.48%（目印の逆向き・1日だけ）**：一覧＝`hot`（12/2）の20銘柄のうち19＋1306（**20位の神戸物産は板に無い**＝記録しない）。前日終値は画面・サイトのデータ・Yahoo で19銘柄とも一致・始値は画面と Yahoo の日足で19とも一致（1306 も）。**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:00／:16／:33・:16 と :33 の両方に写った4銘柄〔JR東日本・日本製鋼所・高島屋・竹内製作所〕は :33・JR東日本はその17秒で +1.21→+0.82%・トライアル〔4,005円〕と日本ペイント〔1,315円〕は売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 +0.53%**（8:59 の気配 +0.47%＝寄り値に近い・1475 +0.42%・1348 +0.61%・2557 +0.38%＝4つとも Yahoo の前日終値は筋が通っていた）・1306 は寄り→9:30 **+0.56%**。全体比が0に近づいたのは13・離れたのは6／窓が縮んだのは16・広がったのは3：**日本ペイント −9.99→−2.05%（7.94 ポイント＝629件で16番目の縮み・08:59:16 に 1,315円で売りと買いの気配が同じ値段・成行の売りが買いの2.3倍〔1,021 対 449 百株〕・サイトの TDnet のデータ〔12/2 23:10 まで〕に開示なし・Web でも材料は確かめられなかった＝11/26 の荏原〔−10%→−0.8%〕と同じ形）**・古河電工 −5.07→−1.42%（3.64＝71番目）・シンフォニア +4.80→+1.62%（3.18＝85番目）・東京瓦斯 +7.14→+5.26%（1.89）・高島屋 +1.73→+0.49%（1.24）・イビデン −2.65→−1.64%（1.01）・JR東日本・トライアル・竹内製作所（−0.49→±0.00＝前日終値ちょうど）・イオン・三菱自動車・積水ハウス・日本製鋼所・ワークマン・東京海上・ヤクルト（+0.01→±0.00）＝その日の縮みの平均 +1.07 ポイント（33日のうち19番目）／広がった3＝ミネベアミツミ +0.01→+0.68%（広がりの85番目）・日産 −0.91→−1.49%・フジクラ −0.01→−0.44%／**向きが入れ替わったのは2・下から上1（日本製鋼所 −1.88→+1.73%＝寄りで A）・上から下1（三菱自動車 +0.49→−0.11%）**（竹内製作所・ヤクルトは前日終値ちょうどで寄った）。目印（寄り値で確定）＝**A 2（東京瓦斯 +4.73・日本製鋼所 +1.20〔1348 で測ると +1.12〕）・B 1（シンフォニア +1.08＝きのう +6.55%・1348 で測ると +1.01＝ぎりぎり）・C 0（B候補2の 12/2 の売買代金はふだんの 2.7倍・2.2倍）**。**8:59 に伝えた A 3 のうち寄りで残ったのは東京瓦斯だけ**（高島屋 −0.05・イオン +0.67 は外れた）・**B 2 のうち残ったのはシンフォニアだけ**（トライアル +1.05→+0.35＝8:59 でぎりぎりだったもの・11/30〔6〕・12/2〔3〕と全部残ってきた B が初めて外れた）。寄り→9:30（費用前）＝**19のうち上げ12・下げ7・19の平均 +1.60%・中央値 +0.30%**（1306 +0.56%）：**半導体・電線が寄りのあと大きく上げた**（古河電工 +8.02%・シンフォニア +7.54%・フジクラ +5.82%・イビデン +5.41%・日本製鋼所 +2.37%・ミネベアミツミ +1.58%）／下げ＝東京瓦斯 −3.11%（寄りが高値の 7,565円・9:30 は前日比 +1.99%）・日産 −0.49%・高島屋 −0.42%・ワークマン −0.36%・JR東日本 −0.33%・東京海上 −0.03%・積水ハウス −0.03%。**A と B の3つ＝+2.27%（東京瓦斯 −3.11・日本製鋼所 +2.37・シンフォニア +7.54）・目印なし16＝+1.48%（中央値 +0.21%）**＝目印の逆向き（12/1 の C・12/2 の A と B に続いて3日続けて・1日ずつの話で判定ではない）。8:59 の A 3 の寄り→9:30 は高島屋 −0.42・イオン +0.08・東京瓦斯 −3.11。J46 の比率（読むだけ）がいちばん大きかったのは東京瓦斯 10.9%・ミネベアミツミ 10.8%・日産 10.8%。上場来高値の18（12/2 の一覧）は事例帳（`memory/05_highs_casebook.md`）

## 📦 2026-12-02 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/2 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/2（水）＝全体が少し高い朝（1306 +0.80%）に、古河電工の 8:59 の気配 +19.09% が寄りで +7.08% まで縮み（12.02 ポイント＝610件で3番目の縮み）、寄りのあと 9:30 までに +5.29% 上げた。8:59 の A 5 のうち寄りで残ったのは全体比の大きい2つだけ・B 3 は全部残り、A と B の6つは寄り→9:30 の平均 +1.92%（目印の逆向き・1日だけ）**：一覧＝`hot`（12/1）の20銘柄のうち19＋1306（**20位の東京計器は板に無い**＝記録しない）。前日終値は画面・サイトのデータ・Yahoo で19銘柄とも一致・始値は画面と Yahoo の日足で19とも一致（1306 も）。**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:01／:16／:29・:16 と :29 の両方に写った4銘柄〔ラクス・スギHD・大阪瓦斯・三菱自動車〕は :29・大阪瓦斯はその13秒で −1.62→−2.24%・東京瓦斯・KADOKAWA・大阪瓦斯・ユニオンツールは売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 +0.80%**（8:59 の気配 +0.77%＝寄り値に近い・1475 +0.82%・1348 +0.64%・2557 は Yahoo の前日終値 3,912 が前日の始値 3,916 より低く +1.79% と外れた＝使わない）・1306 は寄り→9:30 **−0.24%**。全体比が0に近づいたのは11・離れたのは8／窓が縮んだのは12・広がったのは7：**古河電工 +19.09→+7.08%（12.02 ポイント＝610件で3番目の縮み・8:59:16 に 2,525円の気配で売り 15,828・買い 15,662 百株が並び、成行の買いが売りの5.5倍〔15,566 対 2,812〕だったのに 2,270円で寄った＝11/30 の中部電力と同じく、寄りまでに気配の注文の多くが消えた・サイトの TDnet のデータに 12/1 の開示なし・Web でも材料は確かめられなかった）**・イビデン +7.37→+5.08%（2.29）・マネーフォワード −3.08→−1.22%（1.85）・東京瓦斯 +1.74→±0.00%（1.74＝前日終値ちょうどで寄った）・三菱自動車 +2.30→+0.69%（1.61）・オリンパス +2.03→−0.54%（1.49）・大阪瓦斯 −2.24→−0.80%（1.44）・京都FG +2.42→+1.14%（1.28）・KADOKAWA −1.99→−0.76%（1.23）・GS ユアサ +3.20→+2.02%（1.19）・Synspective +3.56→+2.80%＝その日の縮みの平均 +1.14 ポイント（32日のうち18番目）／広がった7＝**ミネベアミツミ +0.01→+1.60%（−1.59 ポイント＝610件で広がりの22番目）**・MARUWA +3.05→+4.50%（26番目）・ユニオンツール +1.50→+2.38%・J.フロント −1.08→−1.53%・霞ヶ関キャピタル・スギHD・ラクス／**向きが入れ替わったのは4・上から下が3（オリンパス・霞ヶ関キャピタル +0.08→−0.49%・ラクス +0.01→−0.16%）・下から上1（ニデック −0.82→+0.67%）**。目印（寄り値で確定）＝**A 3（古河電工 全体比 +6.27・MARUWA +3.69・ユニオンツール +1.58＝8:59 は +0.73 で、寄りで新しく A）・B 3（イビデン +4.27・Synspective +2.00・GS ユアサ +1.22＝1475 で +1.21・1348 で +1.38）・C 0（一覧の19の 12/1 の売買代金はふだんの 1.4〜2.6倍）**。ミネベアミツミは全体比 +0.80（1348 で測ると +0.96）＝A に近いが A でない。**8:59 に伝えた A 5 のうち寄りで残ったのは2（古河電工・MARUWA＝8:59 の全体比 +18.33・+2.28）・外れた3は全体比 +1.26〜+1.65 の小さい A（京都FG +1.65→+0.34・三菱自動車 +1.53→−0.11・オリンパス +1.26→−1.34）・境目と伝えた東京瓦斯（+0.97）は −0.80**（11/30 は全体比 +9.54 の中部電力も外れた＝大きければ残るとも言えない）。**8:59 の B 3 は全部残った**（11/30 の B 6 に続いて・前の日に +5% 以上上げた株の高い気配は寄りまで残りやすい・2日だけ）。寄り→9:30（費用前）＝**19のうち上げ9・下げ10・平均 +0.68%・中央値 −0.03%**（1306 −0.24%）。**A 3 は +1.91%（古河電工 +5.29・ユニオンツール +0.52・MARUWA −0.06）・B 3 は +1.92%（イビデン +4.37・GS ユアサ +0.94・Synspective +0.45）・目印なし13 は +0.11%＝目印の逆向き（1日だけ・12/1 の C 3 に続いて2日続けて逆）**。上げの上位は半導体・AI の部品（古河電工の光ファイバー・イビデンの基板）と、8:59 に深い気配から戻したマネーフォワード（−1.22% で寄って +2.98%）・ミネベアミツミ +2.06%。8:59 の A で外れた3は −0.21%。下げは東京瓦斯 −0.92%・スギHD −0.72%・京都FG −0.68%・J.フロント −0.60%・大阪瓦斯 −0.51%（12/1 にそろって +3.5% 前後上げたガス2社は 8:59 の気配が逆向きだったが、寄りのあとはどちらも下げた）。J46（読むだけ）＝寄り前の注文の比率がいちばん大きかったミネベアミツミ（34.5%＝2,815円の前後に売り買い各約1万百株・8:59 の窓 +0.01%）は +1.60% で寄って 9:30 まで +2.06%・2番目の三菱自動車（11.5%）は +0.07%・古河電工は 8.0%。**J10b 610件・J46 510件・27営業日**（1000件まであと490件）。上場来高値の8銘柄は `memory/05_highs_casebook.md`（12/1 の一覧 → 12/2 朝）

## 📦 2026-12-01 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 12/1 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **12/1（火）＝MSCI の定期見直し（11/30 の引けで反映）の翌朝・全体はほぼ横ばい（1306 −0.07%）に、8:59 の深い気配が寄りで縮み、寄りのあと 9:30 まで19のうち17が上げた**：一覧＝`hot`（11/30）の20銘柄のうち19＋1306（**20位の伊藤忠商事は板に無い**＝記録しない）。**一覧の上位は 11/30 の引けの MSCI の売買で売買代金がふくらんだ大型株**（阪急阪神 9.1倍・大東建託 9.0倍・ANA 6.5倍＝C・KDDI・武田・東京海上・ソフトバンクも 2〜3倍・MSCI の公表資料で 11/30 の終値で反映と確かめた・日本株のどれが入れ替わったかは確かめていない）。前日終値は画面・サイトのデータ・Yahoo で19銘柄とも一致・始値は画面と Yahoo の日足で19とも一致（1306 も）。**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:01／:14／:28・:14 と :28 の両方に写った4銘柄〔ヒューリック・大和・JPX・三菱HCキャピタル〕は :28・大和はその14秒で −1.26→−1.09%・ヒューリックは :28 で売りと買いの気配が同じ 1,951.5円）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 −0.07%**（8:59 の気配 −0.09%＝寄り値に近い・1348 −0.12%・1475 −0.02%・2557 +0.03%）・1306 は寄り→9:30 **−0.10%**。全体比が0に近づいたのは14・離れたのは4（ヒューリック −0.22→−1.00・ARCHION +0.67→−1.49・JR東日本 −0.69→−1.55・三菱HC −0.13→−0.16）・ほぼ同じ1（東京海上 −0.88）：**大東建託 −7.39→−1.85%（5.54 ポイント＝591件で31番目の縮み・8:59 の成行の売りが買いの3.4倍〔2,818 対 819 百株〕）**・武田 −2.85→−0.21%（2.64＝100番目）・阪急阪神 −3.20→−0.63%（2.58）・塩野義 +2.21→−0.18%（2.03）・日産 −3.92→−1.95%（1.97）・セブン&アイ +2.29→+0.51%（1.79）＝その日の縮みの平均 +0.98 ポイント（31日のうち19番目）／**向きが入れ替わったのは4・上から下が3（塩野義・アステラス +0.13→−0.10%・ARCHION +0.59→−1.56%）・下から上1（大和 −1.09→+0.43%）**。目印（寄り値で確定）＝**A 0・B 0（B候補が一覧に無い＝いちばん近いのは日産の 11/30 +4.46%）・C 3（阪急阪神 9.1倍・大東建託 9.0倍・ANA 6.5倍）**。**8:59 に伝えた A 4（セブン&アイ +2.38・塩野義 +2.30・JPX +1.62・京都FG +1.10〔境目〕）は寄りで全部外れた**（JPX +0.70・セブン&アイ +0.58・京都FG +0.39・塩野義 −0.11＝11/30 に続いて2日続けて全部外れた・寄りで新しく A になった銘柄なし）。寄り→9:30（費用前）＝**19のうち上げ17・下げ2（日産 −1.88%・大和 −0.11%）・19の平均 +1.03%**（中央値 +1.19%）＝C 3 **+1.91%**（阪急阪神 +2.39%・大東建託 +1.76%・ANA +1.58%＝目印の逆向き・1日だけ・判定は J26F）・目印なし16 **+0.87%**（中央値 +0.97%・東京海上 +2.69%・KDDI +2.59%・ARCHION +1.59%・アステラス +1.54%）・1306 −0.10%＝一覧の株は全体より約1.1ポイント強かった。11/30 に上げた株（阪急阪神 +3.48%・日本郵政 +3.69%）も下げた株（KDDI −1.31%・武田 −2.13%）も、寄りのあとそろって買われた。8:59 で A だったのに寄りで外れた4の寄り→9:30 平均 +0.62%（京都FG +1.19%・塩野義 +0.69%・JPX +0.48%・セブン&アイ +0.11%）。J46 読むだけ＝**大東建託 17.1%**（491件で27番目・→ 寄り −1.85%・9:30 +1.76%）・KDDI 12.2%（→ +2.59%）・武田 11.8%（→ +1.09%）・JPX 10.5%（→ +0.48%）・ほかの15は 3.3〜9.9%・いちばん少ないのは ARCHION 3.3%（→ +1.59%）。大東建託の 8:59 の −7.4% の理由は、サイトのデータ（TDnet の開示は 11/30〜12/1 朝に無し・ランキングのニュースは 11/30 まで）と検索では見つからなかった。上場来高値の14銘柄（11/30）は事例帳へ（**14銘柄とも画面に入った＝Yahoo で埋めた銘柄なし**・前日終値は14とも一致・始値は Yahoo の日足と13一致〔岐阜造園は Yahoo に今日の足なし〕・寄りは全体より高く5・低く9〔全体比 −1.40〜+1.37〕＝A 2〔野村総研 +1.37・東レ +1.00＝ぎりぎり・1475／2557 で測ると A でない〕・B 0〔B候補の TOA は −1.20% で寄った〕・C 0・**寄り→9:30 平均 +0.17%（14のうち8が上げ）＝1306 −0.10% より 0.26 ポイント強い**）

## 📦 2026-11-30 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/30 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **11/30（月）＝全面高の朝（1306 +1.47%）に、8:59 の大きい気配が寄りで大きく縮んだ（中部電力 +10.90→+2.03%＝572件で10番目の縮み・その日の縮みの平均 +1.95 ポイント＝30日のうち2番目）**：一覧＝`hot`（11/27）の20銘柄のうち19＋1306（**20位の参天製薬は板に無い**＝記録しない）・前日終値はサイトのデータと Yahoo で19銘柄とも一致・始値は画面と Yahoo で17銘柄一致（**キオクシアは Yahoo の最初の足が 9:05 で 8,895・東京計器は Yahoo 4,455**＝どちらも画面の値〔8,900・4,460〕で記録・1306 は一致）・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:00／:16／:29・:16 と :29 の両方に写った4銘柄〔川崎汽船・Synspective・ユニ・チャーム・神戸物産〕は :29・ユニ・チャームはその13秒で +4.85→+3.39% と動いていた・楽天銀行・メイコー・ユニ・チャーム・関電工は売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 +1.47%**（8:59 の気配 +1.36%＝寄り値に近い・1475 +1.47%・2557 +1.43%・1348 +1.68%）・1306 は寄り→9:30 **−0.12%**。全体比が0に近づいたのは16・離れたのは3（KOKUSAI・東京計器・神戸物産）：**中部電力 +10.90→+2.03%（8.87 ポイント＝572件で10番目）**・**ローツェ +10.38→+2.68%（7.70＝16番目）**・キオクシア +9.60→+5.33%（4.28＝53番目）・**キユーピー −5.00→−0.82%（4.17＝56番目・8:59 の売り気配 4,609円の次の売り注文は 4,800円＝上が 4.14% 空いていた・11/26 の荏原と同じ形）**・関電工 +6.72→+2.93%（3.79＝60番目）・メイコー +7.78→+4.04%・ユニ・チャーム +3.39→+1.16%・Synspective +3.78→+1.86%・セガサミー +3.05→+1.30%／広がった7＝KOKUSAI +3.08→+3.36%・東京計器 +2.95→+3.24%・楽天銀行 +0.27→+1.37%・川崎汽船 +0.43→+1.09%・荏原・京都FG・阪急阪神（この3つは下の向きの入れ替わり）／**向きが入れ替わったのは5・下から上が4（11/24・11/26・11/27 と同じ）**＝荏原 −1.45→+2.10%・京都FG −0.72→+1.51%・阪急阪神 −0.57→+0.83%・パワーエックス −1.53→+0.11%／上から下1＝神戸物産 +0.50→−0.22%（山崎製パンは −0.99→±0.00%）。目印（寄り値で確定）＝**A 0・B 6（キオクシア +3.86・メイコー +2.57・KOKUSAI +1.89・東京計器 +1.77・関電工 +1.46・ローツェ +1.21〔1348 で測ると +1.00＝ぎりぎり〕）・C 0（B候補9の 11/27 の売買代金はふだんの 1.1〜2.1倍）**。**8:59 に伝えた A 4（中部電力・Synspective・ユニ・チャーム・セガサミー）は寄りで全部外れ、B 6 は全部残った**（8:59 で「境目」と伝えた3のうち KOKUSAI・東京計器は寄りで広がって残り、セガサミーは外れた）＝前の日に上げた半導体の B は残り、前の日に上げていない A は消えた（1日だけ）。8:59 で低かった B候補3（楽天銀行・荏原・パワーエックス）は上へ動いたが B には届かず（いちばん近いのは荏原の全体比 +0.63）。Synspective の 11/27 は 768→806円＝+4.95%＝B候補にわずかに届かず。寄り→9:30（費用前）＝**19のうち上げは2つだけ（キオクシア +1.65%・関電工 +1.14%）・19の平均 −1.02%**＝B 6 **−0.79%**（中央値 −1.32%・KOKUSAI −3.07%・メイコー −1.84%・ローツェ −1.75%・東京計器 −0.90%）・目印なし13 **−1.12%**（中央値 −0.69%・楽天銀行 −3.34%・パワーエックス −2.72%・京都FG −1.26%・阪急阪神 −1.19%・荏原 −1.00%）・1306 −0.12%＝B が目印なしより 0.33 ポイント強かった（目印の逆向き・1日だけ・判定は J17F）。8:59 で A だったのに寄りで外れた4の寄り→9:30 平均 −0.92%（Synspective −1.95%・ユニ・チャーム −0.69%・中部電力 −0.64%・セガサミー −0.42%）。B候補9の平均 −1.31%。J46 読むだけ＝**中部電力 35.6%**（→ 寄り +2.03%・9:30 −0.64%・8:59 の成行の売り 3,735・買い 6,898〔百株〕・2,730.0円に売り 7,082・2,729.5円に買い 7,075＝**2,729.5円以上の買いが成行と合わせて約140万株見えていたのに、2,511.5円で寄って 9:30 までの出来高は約109万株**＝その買いが残っていれば寄りだけで140万株以上できたはず＝寄りまでに買いの多くが取り消された）・関電工 9.9%（→ +1.14%）・キユーピー 6.6%（→ −0.17%）・メイコー 5.9%（→ −1.84%）・ほかの15は 2.3〜5.4%・いちばん少ないのは KOKUSAI 2.3%（→ −3.07%）。中部電力 +10.9%・キユーピー −5.0% の 8:59 の気配の理由は、サイトのデータ（開示は 11/26 まで・ランキングのニュースは 11/27 まで）と検索では見つからなかった。上場来高値の20銘柄（11/27）は事例帳へ（**20銘柄とも画面に入った＝Yahoo で埋めた銘柄なし**・前日終値と始値は画面と Yahoo で20とも一致・寄りは全体より高く3・低く17〔全体比 −6.03〜+1.40〕＝A 1〔フォスター電機 +1.40〕・B 1〔オンコリス +1.09＝ぎりぎり〕・C 0・**寄り→9:30 平均 −0.72%（20のうち13が下げ）＝1306 −0.12% より 0.60 ポイント弱い**＝11/27 の朝〔平均 +0.62%〕の逆で 11/26 の朝〔−1.34%〕と同じ向き・高松コンストラクションは寄り −4.56%〔理由は見つからず〕・ハウス食品は一覧から外れた〔6日続いたのが止まった〕）

## 📦 2026-11-27 退避（その3・SESSION_HANDOFF の 11/17 夕の1節・元の文のまま。大きさの目安 30KB を超えるため）

### 🧹 2026-11-17 夕（クラウド）: 研究日誌の表の枠と図の文字の重なりを直した（`signal_lab_tracker.wrap_table`・新しい検査 `svg_layout_check.py` を finalize・`publish_article.py`・`mw check` に入れた・過去250本も0件に）。図の文字の置き方は `SIGNAL_LAB_SOP.md`。全文は【2026-11-21 退避】

## 📦 2026-11-27 退避（SESSION_HANDOFF の 11/15 の2節・元の文のまま。大きさの目安 30KB を超えるため）

### 🎬 2026-11-15 夕（クラウド）: YouTube の動画1本を Gemini で分析する手動ワークフロー＋生配信の推測要約を止めた（オーナー「この動画の内容の分析も」→「お願いします」）
- 動画1本を Gemini で分析＝`youtube-analyze.yml`（手動・URL と質問・サイトに載せない）。YouTube 要約は録画ができてから・画質を下げて読む道を先に（`gemini_youtube.py`・invest-ai-info/marketwatch-ai#396）
- 🙋 手元の `sync_to_github.py` の `SYNC_FILES` に `gemini_youtube.py`・`analyze_youtube_video.py`・`.github/workflows/youtube-analyze.yml`・`tests/test_youtube_live_and_analyze.py` を足す。全文は【2026-11-21 退避】

### 🎨 2026-11-15（クラウド）: すべてのページをトップの見た目にそろえた（オーナー「すべてのホームページのデザインをトップページのデザインに合わせて」）
- `apply_site_frame.py` の段階3＝記事以外の15ページ（`V2_PAGES`）もトップと同じヘッダー・ナビ・見た目に。戻し方＝`apply_site_frame.PAGES_V2_ON = False`（記事の枠は `FRAME_V2`）。テスト `tests/test_site_pages_v2.py`
- 🆕 **11/21 オーナー「暗い表示を足す」「部品の色をそろえる」**＝`page_palette.py`（暗い表示を持たない10ページ＝カレンダー・指標プレビュー・市場健康度・VIX・チャート・出来高急増・YouTube要約・運営者情報・お問い合わせ・プライバシー）。ページ自身の CSS の色をトップの色に置き換え、`body.dark` のときはトップの暗い色に（HTML に直接書かれた色も・グラフは白い地のまま）。元の CSS は書き換えず `</body>` の直前に `<style data-mw-palette>` を1つ（冪等）。戻す＝`page_palette.ON = False`（または環境変数 PALETTE=0）。テスト `tests/test_page_palette.py`。⚠️ HTML に直接 `color:…!important` を書くと暗い表示が効かない（市場健康度の金利の表は外した）。運営者情報・お問い合わせ・プライバシーには 🌙 が無い＝色だけ


## 📦 2026-11-27 退避（SESSION_HANDOFF の 11/15〜11/17 の3節・元の文のまま。大きさの目安 30KB を超えないため）

### 🛑 2026-11-17（クラウド・手元）: YouTube ショート動画は全部やめた・過去の動画も削除済み（手元のタスク・PC の動画・YouTube の8本・API の鍵）。**この仕組みを動かし直さない**。残したもの＝`yt_auto/*.py`・`speakers.json`・`logs/`（オーナー判断）。全文は【2026-11-21 退避】

### 🎬 2026-11-15 夕（クラウド）: YouTube の動画1本を Gemini で分析する手動ワークフロー（`youtube-analyze.yml`）＋生配信の推測要約を止めた。全文は `SESSION_ARCHIVE.md`【2026-11-27 退避】

### 🎨 2026-11-15（クラウド）: すべてのページをトップの見た目にそろえた（戻す＝`apply_site_frame.PAGES_V2_ON = False`・暗い表示は `page_palette.ON`）。全文は【2026-11-27 退避】

## 📦 2026-11-27 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/27 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **11/27（金）＝米国が感謝祭で休場の朝（11/26 の日経平均は +487円の 57,499円・後場はエヌビディアの出荷停止の報道で上げ幅を縮めた）に、8:59 の大きい気配が上も下も寄りで縮んだ（1306 +0.61%）**：一覧＝`hot`（11/26）の20銘柄のうち19＋1306（**20位の七十七銀行は板に無い**＝記録しない）・前日終値はサイトのデータと Yahoo で19銘柄とも一致・始値は画面と Yahoo で19銘柄とも一致（1306 も）・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:00／:14／:28・:14 と :28 の両方に写った4銘柄〔参天・ロート・大東建託・ニコン〕は :28・キユーピー・日本製鋼所・荏原・ロート・大東建託は売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 +0.61%**（8:59 の気配 +0.49%＝寄り値に近い・1348 +0.61%・1475 +0.46%・2557 は 9:51 まで約定なし）・1306 は寄り→9:30 **+0.23%**。全体比が0に近づいたのは16・離れたのは3（ロート・SHIFT・フジクラ）（|8:59|−|寄り| の平均 +1.19 ポイント＝29日のうち15番目）：**参天 −4.91→−0.10%（4.81 ポイント＝553件で43番目の縮み・サイトの TDnet のデータに開示なし）**・**ニデック +5.02→+1.60%（3.42 ポイント＝69番目）**・日本製鋼所 +3.87→+1.14%・イビデン +4.17→+1.50%・ニコン −2.99→−0.42%・群馬銀行 +3.01→+0.88%・三和HD +1.22→+0.12%／広がった＝フジクラ −0.78→−1.30%・SHIFT −0.11→−0.38%／**向きが入れ替わったのは3つ・どれも下から上（11/26 と同じ）**＝石油資源開発 −0.31→+1.02%・大東建託 −1.82→+0.82%・荏原 −0.54→+0.70%。目印（寄り値で確定）＝**A 1（TOWA 全体比 +1.75）・B 0（B候補2＝ソフトバンクG −1.70・SHIFT −0.99＝どちらも安く寄った）・C 0（11/26 の売買代金はふだんの 1.03〜2.84倍）**。**A の境目が3つ**＝ニデック +0.99・阪急阪神 +0.90・イビデン +0.89（1475 で測ると +1.14・+1.05・+1.04＝A）＝1306 と 1348 が +0.61% でそろい 1475 だけ +0.46%＝記録は 1306 で決めた（ぎりぎりは買わない側に倒すなら3つとも A 扱い）。**8:59 に伝えた A 7 のうち寄りで残ったのは TOWA だけ**（残った割合は 11/19 から数えていちばん低い・11/20 は5のうち1）＝8:59 に「縮んでも A に残る見込みが高い」と伝えたニデック・イビデンも外れ（日本製鋼所も 8:59 の全体比 +3.37 から +0.53）・阪急阪神とミネベアミツミは「外れる見込みが高い」と伝えたとおり・群馬銀行 +2.52→+0.27。日本製鋼所の 11/26 は 4,263→4,476円＝+4.996%＝B候補にわずかに届かず。寄り→9:30（費用前）＝A 1 **−1.94%**（TOWA）・目印なし18 **+0.14%**（中央値 −0.10%・石油資源開発 +2.0%・日本製鋼所 +1.4%・群馬銀行 +1.4%・キユーピー +1.4%・フジクラ +1.1%・ロート +1.1%／阪急阪神 −1.5%・ニコン −1.3%・ソフトバンクG −1.0%）・1306 +0.23%＝A が目印なしより 2.08 ポイント弱かった（目印の向き・1日だけ・判定は J17F）。1475 で A になる境目の3つも平均 −0.75%（阪急阪神 −1.5%・ニデック −0.7%・イビデン −0.0%）。8:59 で A だったのに寄りで外れた6の寄り→9:30 平均 ±0.00%（日本製鋼所 +1.4%・群馬銀行 +1.4%／阪急阪神 −1.5%・ニデック −0.7%・ミネベアミツミ −0.6%・イビデン −0.0%）。B候補2の寄り→9:30 平均 −0.69%（ソフトバンクG −1.0%・SHIFT −0.3%＝11/26 に上げた株は安く寄ってさらに下げた）。J46 読むだけ＝**キユーピー 72.0%**（→ 寄り −1.29%・9:30 +1.37%・8:59 の成行の売り 1,520 に買い 1,323・4,850円に売り買い 1,590 ずつ・ほかの18は 1.0〜9.4%・サイトの TDnet のデータに開示なし）・ロート 9.4%（→ +1.05%）・SHIFT 5.8%（→ −0.34%）・ニコン 4.5%（→ −1.28%）・いちばん少ないのはイビデン 1.0%（→ −0.04%）。上場来高値の27銘柄（11/26）は事例帳へ（画面は 1-20 のタブ＝上位20・21〜27位の7は Yahoo〔9:51 に取得・5分足の 9:25 の足の終値・特種東海製紙とスバル興業は 9:25 の足が無く 9:20 の足〕で埋めた・前日終値と始値は画面の20と Yahoo で一致・寄りは全体より高く4・低く23〔全体比 −1.90〜+1.16〕＝A 1〔綜研化学 +1.16〕・B 0〔B候補1＝SQUEEZE〕・C 0・**寄り→9:30 平均 +0.62%（27のうち20が上げ）＝1306 +0.23% より 0.39 ポイント強い**＝11/26 の朝〔平均 −1.34%・30のうち27が下げ〕と逆・ハウス食品は6日続けて一覧）

## 📦 2026-11-26 退避（SESSION_HANDOFF の 11/12 夜の1節・元の文のまま。大きさの目安 30KB を超えたため）

### 🧹 2026-11-12 夜（手元）: 文書・覚え書き・見張りを片付けた（`mw declutter`＝検出なし・古い節は【2026-11-12 退避②】・覚え書きの元の文は `research/memory_archive/`）
- **手元専用の回帰テスト（`_test_*.py`）31本のうち8本が古くなっていた**→ 今の本体に合わせて直し、31本とも通る（本体の不具合は無し）。🆕 週1回 `_run_local_tests.py` がまとめて動かす（予約 `MarketWatch_LocalTests`・日曜朝）＝落ちたら起動時の `[local_tests]` の行と「回帰テスト_要確認.txt」で知らせる


## 📦 2026-11-26 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/26 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **11/26（木）＝11/25 に深く売られた半導体・機械・ソフトバンクG（11/25 −14.8%）が戻り、11/25 に上げた守りの株が売られた朝（1306 +0.56%）**：一覧＝`hot`（11/25）の20銘柄のうち19＋1306（**20位のセコムは板に無い**＝記録しない・セコムは上場来高値の一覧にいる）・前日終値はサイトのデータと Yahoo で19銘柄とも一致・始値は画面と Yahoo で19銘柄とも一致（1306 も）・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:00／:13／:27・:13 と :27 の両方に写った4銘柄は :27・野村マイクロ・朝日インテック・SMC・GSユアサ・メルカリは売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 +0.56%**（8:59 の気配 +0.55%＝寄り値に近い・1348 +0.64%・1475 +0.80%・2557 +0.71%）・1306 は寄り→9:30 **+0.15%**。全体比が0に近づいたのは13・離れたのは6（|8:59|−|寄り| の平均 +1.21 ポイント＝28日のうち14番目）：**荏原 −10.00→−0.77%（9.23 ポイント＝534件で9番目の縮み・8:59 の成行の売り 2,594 に買い 911・サイトの TDnet のデータに 11/25 の開示なし）**・**テルモ +5.13→+1.48%（3.64 ポイント＝534件で60番目・8:59 の全体比 +4.58 の B が寄りで +0.93＝外れた）**・三菱瓦斯化学 +4.76→+2.79%・ロート +2.31→+0.42%・野村マイクロ +4.11→+2.42%・SMC +3.44→+1.77%・小野薬品 −1.45→−0.41%・セガサミー +1.75→+0.73%／広がった＝楽天銀行 −0.99→−1.90%・ユニオンツール +0.05→+0.43%（ARCHION・ソフトバンクG・GSユアサもわずかに）／**向きが入れ替わったのは3つ・どれも下から上（11/25 に上げた株）**＝メルカリ −1.82→+0.98%・朝日インテック −1.31→+0.77%・Synspective −0.98→+0.91%。目印（寄り値で確定）＝**A 4（全体比 三菱瓦斯化学 +2.24・野村マイクロ +1.86・ARCHION +1.43・SMC +1.22〔1475 で測ると +0.98＝ぎりぎり〕）・B 0（B候補3＝テルモ +0.93・ロート −0.14・小野薬品 −0.96）・C 0（11/25 の売買代金はふだんの 1.00〜2.21倍）**。8:59 に伝えた A・B 8 のうち寄りで残ったのは4（三菱瓦斯化学・野村マイクロ・SMC・ARCHION）＝外れたのはテルモ（B・8:59 に「寄りでも残りやすい」と伝えたが外れた）・ロート（B）・三井E&S・セガサミー（この3つは「外れるかも」と伝えたとおり）・ARCHION は「外れるかも」と伝えたが +1.25→+1.43 と広がって残った・A の手前の2つ（ソフトバンクG・GSユアサ）は寄りで +0.98・+0.97＝1 に届かず目印なし（ぎりぎり）。寄り→9:30（費用前）＝A 4 平均 **+0.21%**（中央値 +0.28%・三菱瓦斯化学 +1.1%・SMC +0.4%・野村マイクロ +0.2%／ARCHION −0.8%）・目印なし15 **+0.55%**（中央値 **−0.45%**・ソフトバンクG +6.9%・楽天銀行 +4.0%・ユニオンツール +3.7%・荏原 +2.0%／朝日インテック −2.5%・パル −2.2%・テルモ −2.1%・参天 −1.7%）・1306 +0.15%＝平均では A が目印なしより 0.34 ポイント弱かった（目印の向き）が、目印なしの平均は大きく上げた3つ（11/25 に深く売られた株）で決まり、中央値では A が上・1日だけ・判定は J17F。8:59 で A・B だったのに寄りで外れた4の寄り→9:30 平均 −0.74%。B候補3の寄り→9:30 平均 −0.89%（テルモ −2.1%・小野薬品 −1.2%／ロート +0.6%）。J46 読むだけ＝ロート 12.2%（→ 9:30 +0.6%）・荏原 9.7%（→ +2.0%）・テルモ 9.0%（→ −2.1%）・Synspective 9.0%（→ +1.4%）・いちばん少ないのはユニオンツール 2.0%（→ +3.7%）。上場来高値の30銘柄（11/25）は事例帳へ（画面は 1-20 のタブ＝上位20・21〜30位の10は Yahoo〔9:51 に取得・5分足の 9:25 の足の終値〕で埋めた・前日終値と始値は画面の20と Yahoo で一致・寄りは全体より高く14・低く16〔全体比 −1.58〜+1.55〕＝A 4・B 0〔B候補6〕・C 0・**寄り→9:30 平均 −1.34%（30のうち27が下げ）＝1306 +0.15% より 1.49 ポイント弱い**＝守りへ逃げたお金が、売られた分野へ戻った形・ハウス食品は5日続けて一覧）

## 📦 2026-11-25 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/25 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **11/25（水）＝前夜の米国の AI・半導体株安（エヌビディア反落）で、半導体・機械の株だけが深く安い朝（1306 −0.86%）**：一覧＝`hot`（11/24）の20銘柄のうち19＋1306（**20位の楽天銀行は板に無い**＝記録しない・11/24 の朝と違って一覧は入れ替わっていた）・前日終値はサイトのデータと Yahoo で19銘柄とも一致・始値は画面と Yahoo で19銘柄とも一致（1306 も）・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:01／:15／:29・:15 と :29 の両方に写った4銘柄は :29・ミネベアミツミ・ナブテスコ・三井住友トラスト・TOPPAN・武田薬品は売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 −0.86%**（8:59 の気配 −0.77%＝寄り値に近い・1348 −0.91%・1475 −0.77%・2557 −1.02%＝どれで測っても出来高急増の目印は同じ）・1306 は寄り→9:30 **+0.61%**。全体比が0に近づいたのは9・離れたのは10（|8:59|−|寄り| の平均 +0.81 ポイント＝27日のうち19番目）：**深い気配は寄りで縮んだ**＝三井住友トラスト −7.27→−1.97%（5.30 ポイント＝515件で30番目）・フジクラ −17.36→−12.41%・SMC −11.86→−7.81%・ナブテスコ −8.48→−6.38%・荏原 −5.71→−4.01%・TOWA −8.45→−6.89%／高い気配も縮んだ＝ユニ・チャーム +6.65→+1.95%／**8:59 で浅かった半導体は寄りで深くなった**＝野村マイクロ −0.84→−4.55%（−3.71 ポイント＝515件で**いちばん広がった**）・ミネベアミツミ −1.12→−4.60%（2番目）・大阪チタニウム −0.03→−1.95%／**向きが入れ替わったのは4つ・どれも下から上**＝長谷工 −0.13→+1.04%・ソフトバンク −0.65→+0.80%・SOMPO −0.64→+0.76%・INPEX −1.64→+0.61%。目印（寄り値で確定）＝**A 6（全体比 武田薬品 +2.98・ユニ・チャーム +2.81・長谷工 +1.90・ソフトバンク +1.66・SOMPO +1.61・INPEX +1.47）・B 0（B候補6＝SMC・野村マイクロ・ナブテスコ・クボタ・フジクラ・荏原はどれも全体より 0.15〜11.55 ポイント低く寄った）・C 0（11/24 の売買代金はふだんの 1.09〜1.94倍）**。8:59 に伝えた A 2 は2つとも寄りで残った（武田薬品は「外れるかも」と伝えたが +1.71→+2.98 と広がった）・A の手前の2つのうち長谷工は寄りで A に（大阪チタニウム +0.74→−1.09 はならず）・**寄りで新しく A になったのは4（長谷工・ソフトバンク・SOMPO・INPEX＝8:59 の全体比 +0.64・+0.12・+0.13・−0.87）**。寄り→9:30（費用前）＝A 6 平均 **+0.93%**（中央値 +1.01%・長谷工 +1.7%・武田薬品 +1.6%・ユニ・チャーム +1.1%・SOMPO +0.9%・INPEX +0.6%／ソフトバンク −0.4%）・目印なし13 **+0.04%**（中央値 +0.19%・SMC +2.4%・野村マイクロ +2.0%・TOPPAN +1.1%／荏原 −2.9%・川崎重工 −1.6%・フジクラ −0.9%・楽天G −0.9%）・1306 +0.61%＝A が目印なしより 0.89 ポイント強かった（目印の向きと逆）・1日だけ・判定は J17F。B候補6（前の日 +5% 以上が今朝安く寄った＝点検表の注意書き②の形）の寄り→9:30 平均 +0.18%。J46 読むだけ＝武田薬品 11.0%（→ 9:30 +1.6%）・ミネベアミツミ 10.6%（→ +0.2%）・SMC 9.9%（→ +2.4%）・ソフトバンク 9.2%（→ −0.4%）・いちばん少ないのは TOWA 3.0%（→ +0.3%）。上場来高値の8銘柄は事例帳へ（画面あり・サイトの `jp-highs.json`（11/24）の上場来の8とそろう・前日終値と始値は Yahoo と8とも一致・**8とも全体より高く寄った**（全体比 +1.04〜+3.91）＝A 7・B 1〔綜研化学＝前の日 +5.5%・全体比 +1.04＝ぎりぎり・1475 で測ると +0.96〕・C 0・寄り→9:30 平均 +0.45%＝1306 +0.61% よりやや弱い）

## 📦 2026-11-24 朝の板（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/24 の1行の全文・HANDOFF の目安 30KB に近いので最初からここに書いた）
- **11/24（火）＝連休明け（11/23 は休み）・11/20 の日経平均 −5.1% のあと、11/23 の米国株が急反発（S&P500 +4.7%・ナスダック +6.5%＝エヌビディアの CEO 復帰の報道）した全面高の朝**：⚠️ **画面の「出来高急増」は 11/20 の朝と同じ一覧のまま**（`hot`（11/19）の19銘柄＋1306・11/20 の `hot` と重なるのは7だけ＝連休で入れ替えが抜けた様子・8:59 の時点でオーナーに伝え、9:30 の画面まで入れ替えないよう頼んだ）＝J46 の対象は「送ってもらった 8:59 の板の銘柄」なので記録はそのまま。前日終値は19銘柄とも Yahoo の日足と一致・始値は画面と Yahoo で19銘柄とも一致（1306 も）・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・画面は 08:59:00／:15／:28・:15 と :28 の両方に写った4銘柄は :28・住友金属鉱山・ダイフク・ナブテスコは売りと買いの気配が同じ値段）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方・AIロボティクスは 9:29:56 の約定）。全体の窓＝**1306 +1.50%**（8:59 の気配 +1.70%＝寄り値に近い・1348 +1.43%・1475 +1.52%・2557 +0.88%＝2557 はまたずれた様子・1348 か 1475 で測っても目印は同じ）・1306 は寄り→9:30 **+1.02%**。全体比が0に近づいたのは13・離れたのは6（|8:59|−|寄り| の平均 +1.18 ポイント＝26日のうち14番目）＝**全面安の朝（11/6・11/20）の裏返し**：大きい気配は縮んだ＝**三井金属 +19.44→+7.99%（11.45 ポイント＝496件で3番目の縮み・上は 11/2 のミスミ 16.05〔S高の気配〕と 10/13 の 13.98）**・メイコー +12.50→+7.51%・住友金属鉱山 +10.26→+5.59%・TOPPAN +4.85→+1.30%（08:59:00 の画面）／低い気配は上へ動いた＝**東京計器 −2.27→+4.79%（08:59:00 の画面・7.06 ポイント）**・川崎重工 −0.25→+2.06%・任天堂 −0.01→+1.09%（向きが入れ替わったのはこの3つ）／広がった＝JX金属 +7.40→+8.49%・ダイフク +2.20→+3.39%・楽天銀行 +2.92→+3.45%。目印（寄り値で確定）＝**A 12（全体比 AIロボティクス +8.11・JX金属 +6.98・三井金属 +6.49・メイコー +6.01・三菱マテリアル +4.48・住友金属鉱山 +4.09・東京計器 +3.28・ナブテスコ +3.01・デクセリアルズ +2.28・楽天銀行 +1.95・ダイフク +1.89・TOWA +1.26）・B 0（B候補なし＝11/20 は19銘柄とも −1.75〜−13.31%）・C 0（11/20 の売買代金はふだんの 0.6〜2.3倍）**。8:59 に伝えた A 11 のうち寄りで残ったのは9（TOPPAN −0.21・ジーエヌアイ +0.89 は外れた＝ジーエヌアイは「外れるかも」と伝えたとおり）・ぎりぎりだった楽天銀行（+1.23）は +1.95 で残った・A の手前の4つのうちダイフクと TOWA は寄りで A に（ARCHION −0.37・ラクス +0.55 はならず）・**東京計器は 8:59 の全体比 −3.97 から寄りで A に**。寄り→9:30（費用前）＝A 12 平均 **+1.17%**（中央値 +0.51%・メイコー +7.8%・TOWA +3.3%・デクセリアルズ +2.8%・東京計器 +2.2%／AIロボティクス −2.4%・JX金属 −1.0%・三菱マテリアル −0.5%）・目印なし7 **+1.49%**（中央値 +0.57%・ジーエヌアイ +8.0%・TOPPAN +2.9%・川崎重工 +2.2%／任天堂 −2.5%・スクウェア・エニックス −0.9%）・1306 +1.02%＝全体が上げ続けた朝で、A と目印なしの差は −0.32 ポイント・1日だけ・判定は J17F。J46 読むだけ＝ARCHION 12.4%（→ 9:30 0.0%）・住友金属鉱山 10.3%（→ +0.0%）・任天堂 9.4%（→ −2.5%）・東京計器 9.2%（→ +2.2%）・いちばん少ないのはジーエヌアイ 2.1%（→ +8.0%）。**上場来高値の画面も 11/20 の朝の一覧のまま**（14のうち13が同じ・バンダイナムコの代わりに Solvvy）＝サイトの 11/20 の上場来は5（朝日インテック・山崎製パン・ハウス食品G・チャーム・ケア・Joshin）で、画面にあるのはハウス食品とチャーム・ケアだけ→残りの3つは Yahoo（9:50 より後・5分足の 9:25 の足の終値）で埋めて事例帳へ。画面の14（11/19 の一覧の2日目）は**全部が全体より低く寄った**（全体比 −0.68〜−2.72）・寄り→9:30 平均 −0.14%（1306 +1.02%）＝全面高の朝に守りの銘柄（外食・食品・玩具）が置いていかれた形

## 📦 2026-11-21 退避（SESSION_HANDOFF の 11/10〜11/19 の11節・元の文のまま。要点・残り・🙋 は SESSION_HANDOFF に短く残した）
## 🔧 2026-11-19（クラウド）: 株式分割の日に日本株ランキングの前日比・出来高の倍率が狂うのを直した（キーエンス 6861 の 1→5）
- 起きたこと＝11/18 の `jp-rankings.json` で値下がり1位にキーエンス −79.7%（本当は +1.5%）・人気急上昇に 3.9倍（本当は 0.8倍）。Yahoo の日足が**最後の1本だけ分割後の値**だった。トップの「業種の強弱」の電気機器も −0.03%（本当は +1.50%）に引きずられていた
- 直し＝新しい `jp_splits.py`（`&events=split` で分割を取り、Yahoo がまだ直していない切れ目より前の足を分割後の単位に直す・直し済みの形には何もしない）。使う所＝`build_jp_rankings.py`（前日比・相対出来高。分割の前後で直せない極端な前日比は一覧から外す）／`build_jp_highs.py`（日足・月足＝目印 C・B候補・上がりすぎた株・高値更新の台帳も同じ日足）／`highs_ledger.py`（次の日の始値）。`RULE_VERSION` 6→7。テスト＝`tests/test_jp_splits.py` ほか3本に追加。出来高急増の意味（出来高の倍率）は変えていない
- わかったこと＝**Yahoo は直さないまま何か月も放っておくことがある**（しまむら 8227 の 2026-02 の 1→3 は9か月たっても前の足が分割前のまま＝高値・安値の一覧で 2026年の年初来高値は出ようがなかった）。全上場の点検で、いま直す対象は キーエンス・しまむら（コタ 4923 の 1→1.05 は直し済みの足を誤って直す形だった＝呼値に乗らない値段なら止める確かめを足した）
- 🆕 **同日夕（オーナー「他に問題あるところも直して」）**＝①**hot-assets の「日本株 主要銘柄」（yfinance）にもキーエンスが1位で −79.70%** と出ていた（11/18 夜〜11/19 朝）→ `generate_market_news.fetch_hot_asset` も直す ②過去のランキングで**メイコー 6787（10/28 −47.8%・1→2）**も同じ形だった（`jp-rankings.json` 122版・`jp-highs.json` 35版を点検＝ほかは本物の値動き）③研究の共通の取り方 `yori_lab.fetch_chart`（前向きの記録・`jp_bars`）と `tdnet_reaction.py`（J51）にも当てた（`PILLAR_PREREG.md` 末尾「データの直し」・これまでの記録に3銘柄の分割をまたぐケースは無し＝書き換えない）④`jp_splits` に「10日のうちに逆向きに戻る切れ目は分割ではない」を足した（1321.T に Yahoo の偽の 100:1 の分割＝2日だけ 1/100）。Yahoo は 11/19 昼までにキーエンスを直した＝しまむらの日足だけが今も直っていない
- 🆕 **同日夜（オーナー「直してください」）**＝①**単位のずれ**（10倍・100倍・1000倍で、値幅制限を4倍に広げてもありえない動き。Yahoo の分割の倍率のほうが近ければその倍率＝ブルドックソース 2005 の9倍）を分割の情報なしでも直す（1306.T の 2026-03-30・31 だけ 1/10＝高値更新の台帳の TOPIX と比べる物差し・1321.T の 10-05・06 だけ 1/100）。最後の10暦日のずれが戻っていない銘柄はランキング・高値安値・hot-assets に出さない ②**倍率の小さい分割**は切れ目を Yahoo の日付の2取引日前〜その日に限る（直し済み21件の実測＝−1が13件・0が6件・−2が2件）。`PILLAR_PREREG.md` 末尾「データの直し」に追記
- 🆕 **同日夜・2回目（オーナー「直せるところは全部直してください」）**＝①分割の日付の前後の行って戻る誤り（三菱ケミカル 2005・ローツェ 2000）②2つの分割の倍率を掛け合わせた倍率 ③「ありえない」は足のあいだの平日の数だけ続けて動けるとして見る（Yahoo の月足の古い分は週足＝霞ヶ関キャピタル 2019 のストップ高4日を誤検出しかけた）・切れ目は7暦日以内の足のあいだだけ・2倍以上の分割は値幅制限の外の動きだけ（メイコーの月足の本物の −30% を誤検出しかけた）④月足は直した日足と突き合わせる `reconcile_monthly`（しまむらの月足も 2026-02 より前が3倍のまま）⑤yfinance で取るところ（`pillar_lab.fetch`・J1・`generate_stock_chart.py`）も生の値段で直してから配当の調整。`PILLAR_PREREG.md` 末尾に追記

## 💱 2026-11-17 夜（手元）: KT1 オーナーの型1 を登録どおり1回数えた → 2つの腕とも ✕（ストップ・検証済みリストへ）
- KT1-A（決めたとおり）＝**検定不能**（見た期間 169回・−0.91 pips・幅 −1.89〜+0.06・偽薬 p 0.660）／KT1-B（いつも3等分）＝**費用後マイナス**（251回・−0.72 pips・−1.26〜−0.18・p 0.840）。昔の期間も両方マイナス。読むだけ＝1発目だけで終わった取引はプラス・線で2発目まで入ると大きくマイナス。全文＝`PILLAR_PREREG.md`「KT1」の結果・読む版 `research/oikawa/kata1-result.md`・記録 `kata1-lab.json`。⚠️ `read_events` が発表の一覧の `scope` 列を読めずユーロ・ポンドの発表が落ちていたのを直してから数えた。起動時の `research_map.py` の食い違いは GitHub 側の版（200通り・`tested_ids`）を採った
- 🆕 図で説明するページ（同じ夜・オーナー「結果を画像で説明するページ作ってください」・記録から作る・数え直さない・判定しない）＝`research/oikawa/kata1-explain.html`（作る道具 `research/oikawa/kata1_page.py`・手元専用）：決まりの模式図・実際の5分足の例2つ（2025-06-24 1発目だけで利確／2026-03-16 線で2発目まで入って損切り）・平均と幅・合図ごとの積み上げと年ごとの合計（いちばん負けた年は2024年）・1発目だけ／2発目まで・出口ごと・通貨×時間帯ほかの色つきの表
- 🆕 **オーナーの指摘で KT2（一気版）を登録→1回数えた**：図解を見たオーナー「ブレイクしてから一気に…途中で押し目をつけずに…最高値最安値に到達したものに限る」＝KT1 は途中で戻ってから安値を更新した日も入れていた。確かめの答え＝押し目は陽線2本・起点は合図の足・押し目のあと安値を更新したら見送り・KT2 として登録→過去で1回。**結果＝2つとも ✕**（KT2-A 検定不能 138回 −0.59／KT2-B 0と区別できない 224回 −0.52・幅 −1.09〜+0.05）。`PILLAR_PREREG.md`「KT2」・`kata2_lab.py`（KT1 の道具の写しの入り方だけ差し替え）・図解 `research/oikawa/kata2-explain.html`（KT1 のページにも指摘と案内）。`kata1_lab.py` は名前（`TAG`・`HEADING`）を差し替えられる形にしただけ＝KT1 の出力は同じ（確かめ済み）

## 🔄 2026-11-17 夜（クラウド）: シグナル研究を「毎日1つ新しい方法を入れて、いちばん悪いものを1つ外す」形に変えた（オーナー「新しい方法を毎日探して新しい方法だけをシグナル研究で発表…成績の悪いものは一つ消す」「改善を繰り返し進化」）
- **10/8「見る段階」・10/10「テクニカルの新しい登録はしない」をこの形に限ってやめた**。事前登録＝`PILLAR_PREREG.md`「毎日の新しい方法と入れ替え（2026-11-17）」・手順＝`SIGNAL_LAB_SOP.md`「毎日の新しい方法の回」・一覧＝`RESEARCH_LABS.md` の method-lab の行
- **毎晩**（`method-lab.yml`・routine の push に相乗り＋cron 4本）：`method_lab.py` が監視18銘柄の日足（Yahoo・2000年ごろ〜）で48通り（考え方の一覧 `method_ideas.json` 2・研究中を1か所変えた形 10・部品の組み合わせ 36）を数え、探す期間（〜2017）・確かめる期間（2018〜）・偽薬・回数（年40以上）を満たした1つを `method-lab.json` に置く。研究中の新しい方法の前向きも数え直す
- **毎朝**（routine `signal-lab-daily`）：`research_rotation.py daily` が合格の日だけ登録し、研究中（tracker の採点中＋新しい方法）から前向き30回以上で「良く見積もった見込み」（95%の幅の良い側の端）がいちばん低いものを1つ外す（20本以下なら外さない・避けるはずが逆に勝っていたら逆向きで登録し直す）。研究日誌は今日の新しい方法だけ（数字の検査＝固定の `method_lab_verify.py`）
- 点検で2回動かした結果（捨てた）：1回目 24通りで合格3（いちばん良い＝株価指数×200日線より上×2日RSI 10未満×5日目に手じまい：探す 723回 +0.195R／確かめ 450回 +0.079R・偽薬との差 +0.022R）・2回目 48通りで合格0。11/17 時点で外れる順の先頭＝「選別ランク良（逆向き）」−0.170R・「株価指数の売りを避ける」（売りが逆に +0.138R＝外すと逆向きで登録し直す）・「逆張り買い×4時間足」−0.179R
- 🆕 **第2版（同じ夜・オーナー「偶然の合格が増えないようにできるだけ多くの過去検証を」「検証が悪かったものは不合格に」「合格は何件でも活かして」「増やした分、成績の悪いものを減らして」）**＝毎日200通り・過去の確かめ8つ（探す期間の多重検定 BH・時代3つ・銘柄の広がり・隣の値・別の市場22銘柄・確かめる期間 p<0.05 と前半後半・費用2倍・回数）を**全部通ったものを全部登録**（売買の7割以上がすでにある方法と重なるものは除く）・**登録した数だけ（少なくとも1つ）外す**（物差し＝新しい方法は2018年からの平均・仮説は登録後の平均）。第1版の 11/18 の候補は捨てた。試しの3日分（捨てた）＝全部通ったのは 0・0・1（株価指数×200日線より上×安値近くで引け×2日RSI 10未満×次の日に手じまい）。古典的な押し目買いは2018年以降で弱い。進化の親は系統ごとに1つまで（試しで1系統に偏ったため・合格の物差しは不変）。下書きに `<!-- MW:METHOD_CHECKS -->` が無くても `report --into` が過去の成績の表の後ろに足す
- 🆕 **11/17 夜（3回目）オーナー「登録ゼロでも過程を公開」「今まで通り画像付き」「書き方を日々進化」**＝0件の日も惜しかった方法を主役に必ず公開。図は道具が2枚（確かめで残った数の横棒・年ごとの縦棒＝固定の図の検査とやさしい日本語を必ず通る形・テストあり）＋担当がチャート風の図解を1枚。書き方は毎朝 `drafts/method-writing-notes.md`（routine が書き足す・SYNC禁忌）を読んでから書き、初心者の読者役（sonnet）の指摘で言葉を直し、公開後に気づきを1行足す（3回たまったら決まりへ）。差し込む箱に「これまでの歩み」
- 🙋 **手元の `sync_to_github.py` の `SYNC_FILES` に足す**：`method_lab.py`・`method_ideas.json`・`research_rotation.py`・`method_lab_verify.py`・`tests/test_method_lab.py`・`.github/workflows/method-lab.yml`（記録の `method-lab.json`・`method-lab.md`・`method-lab-registry.json` は SYNC禁忌）
- 戻し方：routine の指示の「追加⑤」を消す（題材選びが前の形に戻る）＋ `method-lab.yml` の schedule と push を外す。外したもの（`retire_reason=culled`）は検証済みリストに残る

## 🧹 2026-11-17 夕（クラウド）: 研究日誌の表が見づらい・図の文字が重なる→原因と直し（オーナー「確認する担当者がいたのにどうして」）
- **原因（表）**＝10/17 に表を道具で差し込む形（`--into`）にしたとき、手で付けていた枠 `tracker-wrap` が出力から抜け、#128〜#152 は余白・区切り線・見出しの色の無い素の表だった。**直し**＝`signal_lab_tracker.wrap_table` が枠と CSS ごと出す（状態は色分け）・過去110本は `apply_tracker_table_style.py --apply`（表の文字は不変を照合）。
- **原因（図）**＝#152 の図で「ここで買いのシグナル」がローソク足に、「RSIの30の線」が RSI の線に重なった。固定の検査は**文字どうし**しか見ず、Opus のコンプラ・品質レーンは**描いた図を見ない**（品質レーンは SVG を変えない決まり）＝担当の隙間。**直し**＝新しい検査 `svg_layout_check.py`（文字×線・図形）を finalize・`publish_article.py`・`mw check` §12 に入れた（11/18 以降の記事は公開前に停止・[直せる]）。#152 と #142〜#150 の重なりは直した（40〜42% の棒の数字が 43% の線に載る型が多い）。
- ✅ **それより前の記事も直した（11/17 夜）**＝250本・854件 → **0件**（`python svg_layout_check.py --all`）。`mw check` の警告1行も消えた。動かしたのは図の文字の位置が中心で、数字・言葉・データの形は不変。文字が自分の枠より長い所だけ枠（ラベルの箱・吹き出し）を広げ、場所が無い図は viewBox を広げた。わざと線を重ねた所（取り消し線・「×」）は線を文字の後ろに回して縁取り。多かった型の直し方は `SIGNAL_LAB_SOP.md`「図の文字の置き方」に足した。

## 🛑 2026-11-17（クラウド）: YouTube ショート動画は全部やめる・過去の動画も全部消す（オーナー「すべて停止して過去の動画もすべて削除してください」）
- **作っていたのは手元の PC だけ**＝Windows のタスク `MarketWatch_YT_Shorts`（毎朝 06:45）→ `yt_auto/run_all.py` → `yt_auto/out/YYYY-MM-DD/`（mp4・題名・説明文）。クラウドの予約・GitHub Actions には動画を作るものは無い（11/17 に予約32件・ワークフローを確認）。YouTube への投稿は手作業（API で試した1本 `1FTRZd4pNIY` は非公開で残っている可能性）
- ✅ **完了（2026-11-17・手元のセッション）**：①タスク `\MarketWatch_YT_Shorts` を登録解除（実際は**毎晩 20:30** 起動・最後の実行 11/16 20:30）②PC＝`yt_auto` の動画・音声・画像・台本 **96本・37.6MB** を削除（`out/` 24日分＝10/22〜11/16・`audio/`・`slides/`・`output.mp4` ほか。OneDrive のごみ箱に約30日残る）③YouTube＝チャンネル「マーケットウォッチAI」（@marketwatch-jp・ブランドアカウント。普段の表示チャンネル「ジュディーマリー」とは別）の **8本を完全に削除**（市況ショート4本＋下書き1本・CapCut の 5/8 ショート1本・2021年の料理動画と下書き2本＝オーナーが「8本ぜんぶ」を選択）。`1FTRZd4pNIY` は非公開ではなく**公開**で残っていた→削除済み ④API の鍵 `token.json`・`client_secret.json` を削除。Google 側の許可（プロジェクト `marketwatch-yt`）は本アカウント・ブランドアカウントとも一覧に無し（未審査アプリの許可は7日で切れる）。残したもの＝`yt_auto/*.py` 8本・`speakers.json`・`logs/`（オーナー判断）。VOICEVOX は自動起動していない（入ってはいる）。**この仕組みを動かし直さない**（SESSION_ARCHIVE の「YouTube自動化」節は過去の記録）

## 💱 2026-11-16 昼（クラウド）: オーナーの「理想の形」を控えた（オーナー「入り損ねましたが、理想の形が出たので記憶しておいてください」）
- 新しい控え `memory/07_fx_setups.md`（FX の型の控え・手で書く・候補で未確認）。**型1＝クロス円がそろって下げ東京時間の安値（水平線）を割る → 新安値から半分戻したら売り 3分の1 → 水平線まで戻ったら残り 3分の2 → 線を上に抜けて伸びそうなら損切り**。実例＝11/16 14:05〜14:35 のドル円（線 159.57 を割る → 14:25 に線の手前まで戻る → 159.374）。区切った TB（抜けで**すぐ**入る）・FL／FLC（流れに**すぐ**乗る）とは入り方が違う＝まだ数えていない。**11/16 オーナーの答え**＝半値＝新安値と水平線の真ん中で 3分の1・線まで来れば満玉・来なければ 3分の1 のまま・損切り＝足が水平線の上で確定したとき。利確＝本来は下げに弱いペアの下の日足ピボット（ユーロポンドがレンジを上に抜けた＝ユーロ円は下げに弱い・レンジの中なら強弱は不明）・ただしほかのクロス円が同じ5分足でそろって反発しやすい線（ピボット・とくに水平線か MA が重なるところ）に着いたら早めに利確（11/16 は 14:35 にドル円とポンド円が DS1 に着いた・ポンド円は約3 pips 手前→ユーロ円 約+20 pips・その後2つとも戻した）。売るペア＝16時より前はクロス円3つに3等分（東京市場の終わる前は一方的に動きにくい）・16時を過ぎてこの形ならポンド円だけ売ってユーロ円のピボットで利確（11/16 を3等分で数えると全体で約+17 pips・後から見た数字）。ユーロポンドがレンジでも、ドル円にはっきりトレンドが出ていればクロス円かドルストで入る。**まだ確認中**＝はっきりトレンドの決め方・クロス円とドルストの選び方・着いたとみる幅・重なりの幅とどの MA か・損切りの足。決まったら事前登録 → 手元の Dukascopy の1分足で1回
- 🆕 **11/17 夜 型1 を初めて入った**（オーナーの報告・`memory/07_fx_setups.md` の実例 11/17）：17:40〜18:00 にクロス円3つがそろって東京時間の安値（15:00）を割る → 18:25 の新安値 → ポンド円だけ（16時過ぎ＝型の 8）を 209.889 で 0.10 Lot 売り（下げの波の約57% 戻し）→ 線に 3.1 pips 届かず 3分の1 のまま → 19:02 に 209.760 で**早めに利確 +12.9 pips**（口座の記録）（ドル円の勢いが止まった・ユーロ円が直近安値に近い・ユーロポンドが逆〔18:45 に下に抜けてポンドが強い〕・ドルストの動きが悪い）。✅ **オーナーの答え（11/17）**＝言い違いの読み3か所は合っていた・**ユーロポンドが下に抜けた（ポンドが強い）日は本来ユーロ円を売る**（11/16 の形の鏡）・ユーロ円の戻りが 50% に届かず（波で 47%）、ポンド円が 50% 以上戻り（65%）ユーロポンドが安値の線で反発しそうだったので代わりにポンド円を売った（型の 8 に書いた）。✅ **追加の答え（11/17）**＝戻りは**下げの波のフィボナッチ 50%** で1発・ブレイクした線で2発・線の上で足が確定したら損切り（型の 3 を書き換えた）／本来のペア（下に強い方）の利確＝直近安値、またはクロス円がそろっていれば下に弱い方が直近安値に届いたとき／**クロス円3つが足並みをそろえていれば伸ばす・そろわなければ早めに利確**（11/17 はドル円が先に下げ止まった）。✅ **さらに（11/17）**＝そろう＝5分足で3つがそろって陰線で終わる・どれかが先に陽線に変わったら早めに利確（11/17 は 19:00 の足でドル円だけ陽線）／波の始まり＝東京時間の最安値を3つがそろって割った下げの始まり（起点の高値と読んだ）／ポンド円とユーロ円が同時にピボットで反発していればピボットを優先・そうでなければ直近安値。✅ **残りの答え（11/17）**＝波の始まり＝起点の高値で確認・ピボットはゾーン（近くに来れば着いた）・陽線陰線は足の確定を待つことが多い・損切りは5分足・ユーロポンドがレンジなら豪ドルのシリーズか、そろってブレイクしない限り順張りは見送り（最安値・最高値で逆張りを考える）・**大原則＝シリーズでそろっていなければ入らない**。**型1 の骨組みと数字がそろった**（11/17）＝線＝8:00〜15:00 の5分足の安値（15:00 の足まで）・割った＝確定した5分足の終値・同時＝最後の1つが割れた足で3つとも線の下・時間切れ＝新安値の足から30分で 50% に届かなければ見送り・ピボットのゾーン＝確定した足の実体で 5 pips（値はチャートで判断）。✅ **11/17 夜 事前登録 KT1 を確定**（`PILLAR_PREREG.md`「KT1」・オーナー「このままで確定してください」・⚠️ の案もそのまま）＝戻りは**線 → 新安値の 50%**（昼に「割る前の高値」と書いたのは読み違い・直した）・合図はロンドン時間の始まりの1時間前〜2時間後（冬 16:00〜19:00）・手じまいはロンドンの2時間後・**売りと買いの両方**・腕＝KT1-A 決めたとおり／KT1-B いつも3等分・ピボットの利確と代わりのペアは数えない（限界）。🆕 同じ夜に**値幅の条件**を足した＝線から新安値まで 20 pips 以上（60 pips 以上は様子を見ながら＝判定の外の案）・荒れすぎの日は入らない（案＝前の日までの20日の値幅の平均が過去1年の上位5%・米イランの 2026-04〜08 はとらえない＝確かめ中）。🆕 **計算の道具 `kata1_lab.py` を作った**（クラウド・値動きは見ていない・テスト `tests/test_kata1_lab.py` 18件・節の指紋 `71f9c795d78c`・検証済みリストに1行・単位 pips）。**次＝手元で `check` → `run` を1回**（オーナーに貼る指示文を渡した＝11/17 夜の返事）→ 記録 `kata1-lab.json` を送る → 結果を `PILLAR_PREREG.md`「KT1」と `RESEARCH_LABS.md` に書く。伸ばす条件の候補＝ポンド円・ユーロ円・ポンドドル・ユーロドルの4つがそろうとき
- 🆕 **11/18 夕方 型1 の2件目**（`memory/07_fx_setups.md` の実例 11/18）：16:00 の英CPI の足でポンドが売られた（ユーロポンドが上に抜けた＝本来の形）→ ポンド円だけ・3分の1 のまま・ピボット（WS2 209.63）の手前で早めに利確＝**口座の記録 209.901 → 209.747・+15.4 pips**（17:07:51）。同じ日に**11/17 夜の悪い例も実際に入っていた**と分かった（ポンドドル −9.0 pips・ユーロドル −6.5 pips＝合計 −15.5 pips・23:03:57 に手じまい）＝控えの「入っていない」を直し、型1 まわりの取引の表（4回・+12.8 pips・+359円）を作った。✅ **オーナーの答え（11/18）**＝ポンド円・ユーロ円・ユーロドル・ポンドドルの4つが同じ向きなら指標に関係なく強いとみる（ドル円が割っていなくてもよい）・本当はいちばん強いのと2番目の2つに入りたかったが抑えた＝控えの型1 に足した。**11/17 夜との違い**＝オーナーの指摘で確かめ直した＝11/17 夜はポンドドルとユーロドルだけがブレイクし、ポンド円とユーロ円はレンジの中で下げただけ（前の版の「4つとも下げた」は向きだけの粗い比べ方＝訂正）＝**そろった＝4つがそれぞれの線をブレイクしたこと**。**11/18 夜のオーナーの説明**＝ニューヨーク時間の線はロンドン時間の最高値・最安値／11/17 夜はドルスト2つがロンドン時間のレンジを割ったので「入ってみた」・クロス円はレンジの中でポンド円は MA の上＝入る要素なし／米指標は欧州の指標より大きく動きやすい・ロンドンはトレンド、ニューヨークはレンジで終わりやすい（控えの型1 に記入）。✅ **11/18 夜の答え**＝ロンドン時間＝冬 16:00〜19:00（夏 15:00〜18:00）・ニューヨーク時間はなるべくやらない（やるならレンジの逆張り）・MA はすべて見て 15MA がいちばん重要・MA に挟まれていればほぼ入らない・向かう先に邪魔な線が無いときに入る・4つの同時の幅は気にせず、いちばん下（上）に強いペアを狙う（控えの型1 に記入）。11/17 夜のユーロドルの線＝東京時間の安値（オーナー・ロンドン時間の安値は 19:05 から割れていた＝すぐ下のまだ割れていない線を使った＝✅ オーナー確認）。**11/17 夜の売りは「指標があるのを忘れてつい入った・本来は入らない」**（オーナー）＝規律の逸脱。「まもなく」メールは 22:11:35 に「あと18分」で送信済みだった（Actions の記録）。残り＝逆張りの型

## 🎬 2026-11-15 夕（クラウド）: YouTube の動画1本を Gemini で分析する手動ワークフロー＋生配信の推測要約を止めた（オーナー「この動画の内容の分析も」→「お願いします」）
- **動画の分析**＝`youtube-analyze.yml`（手動・URL と質問を入れる）→ `analyze_youtube_video.py`。GitHub の Secrets の Gemini のキーで動画を読み、時刻つきの分析をジョブのまとめと成果物に出す（サイトに載せない）。クラウドのセッションからは YouTube が確認画面へ回すので読めない＝この道を使う
- **YouTube 要約の不具合**：配信前・配信中（長さ0）の動画を要約していた＝題名からの推測（4件）→ 録画ができてから要約・前の4件は外して作り直す・要約は画質を下げて読む道を先に使う（ふつうの画質の道は1時間超で中身と合わない要約＝「ドル円のロングで利益」と書いた）・前の道の長い動画の要約は1回だけ作り直す（`gemini_youtube.py`・invest-ai-info/marketwatch-ai#396 と続きの PR）。🙋 手元の `sync_to_github.py` の `SYNC_FILES` に `gemini_youtube.py`・`analyze_youtube_video.py`・`.github/workflows/youtube-analyze.yml`・`tests/test_youtube_live_and_analyze.py` を足す（手元で直すとき用）

## 🎨 2026-11-15（クラウド）: すべてのページをトップの見た目にそろえた（オーナー「すべてのホームページのデザインをトップページのデザインに合わせて」）
- **何をしたか**：`apply_site_frame.py` の段階3＝記事以外の15ページ（`V2_PAGES`＝カレンダー・チャート・VIX・市場健康度・出来高急増・指標プレビュー・シグナル研究・検証中リスト・YouTube要約・政治発言＋解説記事の一覧・運営者情報・お問い合わせ・プライバシー・大量保有）に、トップと同じヘッダー（ロゴとサイト名の1行）・ナビ（6項目＋もっと見る）・共通の見た目（字・色・幅 1048px・フッター・メルマガの箱）。h1 の無い6ページは前のヘッダーのページ名と最終更新をナビの下の水色の帯（トップと同じ飾りの線）へ。記事は標準のひな形の663本だけ共通の見た目（独自の色の仕組みの38本は枠だけ）。生成スクリプト5本は書く前に `finish_page`。テスト `tests/test_site_pages_v2.py`
- **暗い表示**：前から暗い表示を持たないページ（カレンダー・市場健康度など＝🌙 を押しても中身は明るいまま）はヘッダーとナビも明るいまま（`has_own_dark`）。持つページは題名と表紙の箱をトップの暗い色に（記事の題名が紺で沈んでいたのも直った）
- **戻し方**：`apply_site_frame.PAGES_V2_ON = False` の1行（生成ページは次の生成・静的ページは次の `--all` で前の形）。記事の枠は前と同じ `FRAME_V2`
- 🙋 **残り（提案だけ）**：カレンダー・市場データのページに暗い表示を作る／ページの中の部品（カード・表・ボタン）の色をトップの色にそろえる（今は枠と共通部分だけ）

## 🌊 2026-11-11〜12（手元・クラウド）: 為替5分足の「オーナーの裁量の形」＝TB・FL・FLC とも数え終わってストップ（全文は `SESSION_ARCHIVE.md`【2026-11-12 退避】・【2026-11-12 退避②】）
- **TB 東京レンジの抜け（及川式・クラウドで登録→手元で1回）**＝両腕ストップ（腕A 767回 −1.67bp・腕B 678回 −0.29bp）。記録 `tokyo-break-lab.json`
- **値幅の地図・向きなしの物差し（登録なし・手元 `research/oikawa/move-map.md`・`bracket-baseline.md`）**＝10〜20pips の値幅は円のペアの 9時台・15〜17時台・21〜23時台にあるが、向きの当てが無ければどの利確・損切りの形でも1回につきスプレッドの分だけ負ける。費用の割合がいちばん小さい枠＝利確20／損切り20pips
- **FL 大きな流れに乗る（オーナー「初動は取らない。大きな流れが出たら乗る」・手元で1回）**＝6つともストップ（−0.007〜−0.077R・でたらめな足とほぼ同じ）。記録 `flow-lab.json`・道具 `research/oikawa/flow_lab.py`（全部の足の利確×損切りをまとめて出す `bracket_all` は使い回せる）
- **FL の細分化（FLC・FLM・FLH・FLX・FLP・FLK・FLW・FLS・FLT・11/12〜13・どれも PREREG に登録・全文＝`RESEARCH_LABS.md` の FLC の行）**＝細分化の表で1つだけ良く見えた「円の流れ×東京・ロンドン時間」は、昔の期間（2017-01〜2022-05）で 155回・47.7%・−0.63pips＝**ストップ**（FLC）。テスターの 100万円 → 143.6万円は選んだ期間の数字＝昔の期間は 94.6万円（FLM）。発表の手前で手じまう決まりを足しても昔はマイナス（FLH）。5つの通貨に広げても両方の期間でプラスの通貨はなし（FLX）。勝率60%以上の5マスに絞るとテスターは 150.4万円（**選んだ期間の数字**）／昔の期間は +0.74pips＝ほぼ±0（FLP・前向きの登録は返事なし＝していない）。🆕 **FLK・FLW・FLS（11/13・オーナー「通貨ペアで細分化」「待ちを1時間に」「損切りを10pipsに」・判定しない）**＝「円の流れ」は4ペアを同時に買うのではなく、いちばん動いた1ペアだけに入る（売りもある）。ユーロ豪ドル・ポンド豪ドルの値を取り、シリーズに足して9ペアごとに読んだ：合わせて 見た期間 −1.47／昔 −1.53pips・クロスの2つは両方の期間でマイナス・両方プラスはドル円だけ（手数料で消える）（`research/oikawa/flow-cross.md`）。入り直しの待ちを1時間にしても（FLW）、損切りを10pipsにしても（FLS）1回あたりは良くならない。5マスに当てても悪化（FLT）。**表は読むだけ＝決まりにしていない**。⚠️ MT5 のカレンダーは豪中銀の時刻が1時間遅いことがある＝時刻の元にしない
- **🇦🇺 サイトのカレンダーに豪州の指標を足した（11/12・オーナー「足す」）**＝豪中銀・豪雇用統計・豪CPI（`sync_economic_events.py` の RULES・豪ドルの4ペアに当てはめ）＋見張り `verify_au_calendar.py`（`verify-calendar.yml` の同じステップ）。2027年の表（`ECONOMIC_EVENTS_2027`）は同じ日に別のセッションが足した（その報告＝195行・台帳に入るのは 11/25 の月次の実行・中国・ISM・日本の4月より先は公式が未発表で未登録）
- **データ**：7ペア（円の4つ＋ユーロドル・ポンドドル・豪ドル米ドル）の1分足（Dukascopy・2017-01〜2022-05）が `C:\mt5run\duka_fx\<ペア>` にある（別の問いに使える）。取り方＝`fx-min-fetch.yml`（手動・16台・約2時間・1割ほど取りこぼす）→ `gold_bars.py pull --prefix fx-min-` → 足りない日は手元で `gold_bars.py fetch --symbol <ペア> --root C:/mt5run/duka_fx/<ペア>`（ある日は飛ばす・パスは `/` で書く）
- **同じ日のクラウド＝PS**（人の心理が動く場所10か所・Yahoo の1時間足2年で78升→目安超え0・**封の Dukascopy 1時間足 2012-01〜2024-10 は開けていない**・`PILLAR_PREREG.md`「PS」）
- **オーナーの好み**：結果は通貨×時間帯の勝率と期待値（pips）の表で（最初から付ける）。**まだのこと**：裁量そのものの成績を数える（`my-trades.json` は 6/4 の第23号まで・MT4 の口座履歴を `style_diagnosis.py` で読む案＝オーナー「また後にして」）

## ⏱️ 2026-11-17 夜（クラウド）: J52「業績予想の修正のあと、どのタイミングで入ると勝ちやすいか」を登録（オーナー「次の日にもう値動きは決まってしまっているので…どのタイミングでエントリーすれば勝つ可能性が高いのかを調査してください」）
- 事前登録＝`PILLAR_PREREG.md`「J52」（ab7f426・結果を見る前）：上方修正 U／下方修正 D × 入る E1〜E8（R の寄り・R の引け・R+1 の寄り・R+2 の引け・R+4 の引け・押し目／戻り待ち・R の 10:00・後場寄り）× 出る X0・X5・X20・TOPIX 比・費用 買い0.10%／売り0.20%
- **前向き J52F（Actions）**＝`disclosure_timing_forward.py`（tdnet-reaction.yml の中）・2026-11-18 以降の開示・升ごとに300件・40日で1回だけ・途中は件数だけ（J51 のメールの最後）
- ✅ **過去10年 J52（11/17 夜・手元で1回・済）**＝`research/disclosure_timing_lab.py`。🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）。J52F は J52 の結果を読まず、どの升も 0.05/34 の基準で判定（2026-11-21〜）
- ⚠️ **オーナーに確かめたいこと**：z の基準の数が登録の文と式で食い違う。J52「0.05/26（両側・約3.3）」は式なら 3.10（過去は きびしい方の 3.30 で数えた・結果は同じ）。J52F「0.05/34（両側・約3.4）」は式なら 3.18 で、`disclosure_timing_forward.py` の `judge` は 3.18 を使っている（約3.4 なら 0.05/68）。J52F が判定する前（300件・40日）にどちらにするか決めておく
- 知られていること（数え直さない）：目印A（その銘柄だけ高く寄った株は寄りから戻されやすい・J13〜J19）・J51 の最初の週は上方修正の次の日の動きのほとんどが窓（寄り→引け −0.4%）

## 📰 2026-11-10（クラウド）: J51 TDnet の開示 → 次の丸1日の値動きのメール（試験）を始めた（オーナー「すべてを読んで、その次の日にどんな動きをしたのか追う」→「メディアの見出しはいりません。結果はメールだけで、とりあえずは試験的に」）
- `tdnet_reaction.py`＋`tdnet-reaction.yml`（平日 17:07／19:43／23:13 JST・開示の日ごとに1通・AI は使わない）→ 台帳 `tdnet-reaction.csv`（コード・種類・数字だけ）。事前登録＝`PILLAR_PREREG.md`「J51」（読むだけ・判定しない）。最初の1通は 11/10 に送った。仕組みの全文は `SESSION_ARCHIVE.md`【2026-11-12 退避②】
- 🔧 **11/17 直した**：①cron が8〜9時間遅れ（17:07 の予定が翌1〜8時）②夜中はいちばん新しい日の日足が Yahoo で空＝メールが1日ずつ遅れ・11/13 の開示は 992社中11社しか測れず・11/9 の「1週間」が1日前の終値で埋まった → 日足が空なら meta（終値・高値・安値）で補う／いちばん新しい日が無ければ前の値で埋めず待つ／測れたのが8割未満の日は送らず測り直す（「【測り直し】」の件名）／埋め方の版 FILL_V=2 で埋めた値を消して埋め直す／「Update Market News」の完了に相乗り（夕方に送る・見張り番の繋ぎ §⑭ に登録）
- 🆕 **11/10 夜 オーナー「毎日蓄積して…次の日、1週間、1ヶ月…傾向を登録して蓄積」**＝1週間（5日目）・1か月（20日目）の引けをあとから埋め、種類23×期間3の傾向を `tdnet-reaction-trend.json` に毎回まとめ直す。**判定は升ごとに1回だけ**（11/11 以降の開示・2027-02-15 以降・100社・開示の日20日・69の升で割った基準・前半後半が同じ向き＝`PILLAR_PREREG.md`「J51」の追記）。最初の1週間が埋まるのは 11/16・1か月は 12/8 ごろ。止めるときは `tdnet-reaction.yml` の schedule を外す。知られている弱点の全文は `SESSION_ARCHIVE.md`【2026-11-12 退避②】

## 📦 2026-11-12 退避②（SESSION_HANDOFF の済んだ行と節・元の文のまま：11/11〜12 の FLC・FLM・FLH・FLX・豪州のカレンダーの行／11/10 夜のランキングのニュースの節／11/10 の J51 の仕組みの行／11/5 の節／10/18 の F1GF の行／10/10 の区切った行／9/26 夜（11）の節。残っている宿題は SESSION_HANDOFF に短く残した）
### 先頭の注意書き（2026-10-08 に軽くしたときのもの）
> 🧹 **2026-10-08 に 358KB → 約30KB に軽くした**（目安 30KB・`mw declutter`）。**10/7 夕より前の節は `SESSION_ARCHIVE.md` の【2026-10-08 退避】へ移した**（消していない・見出しのまま検索できる）。研究の結果の一覧＝`RESEARCH_LABS.md`（各ワークフローの行の「結果」）と `memory/03_initiatives.md`。「🛡️ コードが強制しているルール一覧」は `OPERATIONS.md` の最後へ移した。新しい節は**この下の一番上**に足し、古くなった節は同じ形で SESSION_ARCHIVE へ移す
### 🌊 2026-11-11〜12 の節から（FLC・FLM・FLH・FLX・豪州のカレンダーの行）
- **FL の細分化 → FLC（オーナー「通貨ごと・市場ごとに勝率と期待値で」→「昔のデータで確かめる」）**＝54マスで1つだけ上に抜けた「円の流れ×東京・ロンドン時間」（見たデータ 190回・61.1%・+4.35pips）は、見ていなかった Dukascopy 2017-01〜2022-05 で **155回・勝率 47.7%・−0.63pips〔−3.5〜+2.2〕・偽薬 p 0.276＝ストップ**（11/12 朝・PREREG「FLC」e4f6eaf・指紋 691e50a8dd55）。**細分化の表で1マスだけ良く見えた場所は、選んだ分だけ良く見えていた＝表は読むだけ・良く見えたマスは見ていない期間で1回確かめてから**。円の流れに乗る形は閉じた。記録 `flow-jpy-confirm.json`・道具 `research/oikawa/flow_jpy_confirm.py`（テスト6件）
- **FLM（MT5 のテスターで円に直した・11/12・判定しない・PREREG「FLM」a965784）**＝100万円 → 143.6万円（2022-06〜2026-11-11・実際のティック・手数料のあと）。ただし**候補を選んだ期間の数字**＝昔の期間に同じロットを当てると 94.6万円。EA の190回は Python と全部一致。テスターは設定ファイルを渡せば無人で回る（約2分半）。全文＝`RESEARCH_LABS.md` の FLC の行・読む版 `research/oikawa/flow-jpy-mt5.md`（手元）
- **FLH（1時間ごと＋重要な発表の手前で手じまい・11/12・判定しない・PREREG「FLH」9d8362a）**＝守りの決まり G4 と同じ「発表の60分前〜30分後は入らない・5分前に手じまい」を足すと、MT5 は 100万円 → 125.4万円（191回・58.1%・決まりなしは 143.6万円）／昔の期間は 95.0万円（145回・−0.64pips のまま）。1時間ごと（18マス）で、両方の期間ともプラスで手数料のあとも残るのは17時台だけ（年に約5回・偶然の目安 1.5マスの範囲）。NY の時間は両方の期間でマイナス。FLC のストップは変わらない。発表の日付＝MT5 の経済カレンダーから書き出せる（`research/ea/MW_CalDump.mq5`）。全文＝`RESEARCH_LABS.md` の FLC の行・読む版 `research/oikawa/flow-jpy-hours.md`（手元）。⚠️ あとで気づいたこと＝発表の一覧の豪中銀 103件のうち11件（2024年の4件と 2025-11 以降の7件）は時刻が1時間遅い（MT5 のカレンダーの誤り）。その日の豪ドル円の取引は窓の外の1回（2024-08-06 08:00）だけ＝FLH の数字は変わらない。一覧は登録どおり直していない
- **FLX（5つの通貨の流れ×1時間ごと・11/12・判定しない・PREREG「FLX」783d290）**＝通貨ごとの全体（発表の決まりあり）：見た期間＝円 285回・勝率51.2%・+0.45pips／ドル 190回・勝率48.4%・-0.84pips／ユーロ 281回・勝率48.8%・-0.74pips／ポンド 338回・勝率46.4%・-1.67pips／豪ドル 366回・勝率43.4%・-2.23pips／昔の期間＝円 247回・勝率46.6%・-0.73pips／ドル 104回・勝率50.0%・-0.45pips／ユーロ 513回・勝率45.4%・-1.97pips／ポンド 697回・勝率47.2%・-1.31pips／豪ドル 651回・勝率45.3%・-1.45pips。両方の期間でプラスの通貨＝なし。通貨×時刻 90マスのうち両方15回以上 35・両方プラス 4（偶然の目安 約8.8）・手数料のあとも残る 2。円は FLH と同じ取引。判定しない・良いマスだけの決まりは作らない。くわしくは RESEARCH_LABS.md の FLC の行・読む版 `research/oikawa/flow-cur-hours.md`（手元）
- **🇦🇺 サイトのカレンダーに豪州の指標を足した（11/12・FLH で気づいた→オーナー「足す」）**＝監視18銘柄のうち4つが豪ドルのペアなのに豪州が1つも無く、豪中銀の前でも環境警戒が鳴らなかった。`generate_market_news.py` の `ECONOMIC_EVENTS_2026` に5行（豪中銀 11/3・12/8／豪雇用統計 11/19・12/17／豪CPI 11/25）＋国旗・国名・説明、`sync_economic_events.py` の RULES に3つ（豪中銀＝シドニー 14:30・critical／豪雇用統計・豪CPI＝11:30・high／当てはめ＝豪ドルの4ペア・国 AU）、月次メールの頼み方にも豪州。日付＝豪中銀の公式日程と豪統計局の「Future releases」で確かめた。`economic-events.json` は SYNC禁忌なので `monthly-calendar-reminder.yml` を手動起動して入れた（main b0477e9・4件）。テスト `tests/test_sync_economic_events_au.py`。**2027年の表を作るとき**＝豪中銀 2/9・3/23・5/4・6/22・8/10・9/28・11/2・12/14／豪雇用統計 1/21／豪CPI 1/6・1/27（公式）。**見張りも足した（同日・オーナー「足す」）**＝`verify_au_calendar.py`（豪中銀の日程・豪統計局の Future releases と突合。誤登録／21日以内の未登録／読み取れない で Issue）を `verify-calendar.yml` の同じステップに追加・テスト `tests/test_verify_au_calendar.py`。⚠️ MT5 のカレンダーは豪中銀の時刻が1時間遅いことがある＝時刻の元にしない
- **データ**：円の4ペアの1分足（Dukascopy・2017-01〜2022-05）が `C:\mt5run\duka_fx` にある（別の問いに使える）。取り方＝`fx-min-fetch.yml`（手動・16台・約3時間・約6%が通信の失敗）→ `gold_bars.py pull --prefix fx-min-` → 足りない日は手元で `gold_bars.py fetch --symbol <ペア> --root C:\mt5run\duka_fx\<ペア>`（ある日は飛ばす）
### 🔗 2026-11-10 夜（クラウド）: hot-assets のランキングの各銘柄の下に「値動きの原因になりそうなニュース」（オーナー「なぜこのランキングに表示されるほど値動きをしたのか調べるのを時間を短縮するために…3つくらいリンクを…文字も小さく」）
- `build_rank_news.py`（jp-rankings.yml と jp-highs.yml の中・失敗しても止めない）→ `jp-rank-news.json`（SYNC禁忌）→ `generate_market_news.py` が値上がり率・値下がり率・人気急上昇（各20）と上場来高値・上場来安値（それぞれ売買代金の大きい30・安値は 11/10 夜 オーナー「上場来安値でもお願いします」）の各銘柄の行の下に小さい文字で出す。中身＝📄TDnet の開示（2取引日前の15:00〜その日の15:30・大事な種類を先に・最大2本）→ 📰Google ニュースの見出し（社名入り）→ 足りなければ引け後の開示。合わせて最大3本＋🔎株探のニュース一覧。AI 不使用。テスト `tests/test_build_rank_news.py`
- ⚠️ Google ニュースはクラウドのセッションから届かない（Actions からは届く）。断られた日は TDnet だけになり、次の回にもう一度引く
### 📰 2026-11-10 の J51 の節から（仕組みと最初の1通の行）
- `tdnet_reaction.py`＋`tdnet-reaction.yml`（平日 17:07／19:43／23:13 JST・開示の日ごとに1通・反応の日の 16:30 より後）。その日の開示を全件（ETF 等を除く）表題で種類分け→同じ会社・同じ日を1社に→開示の直前の値段（引け後＝終値・場中＝直前の5分足・寄り前＝前の日の終値）→ 次の丸1日の引けを TOPIX（1306）と比べる。台帳 `tdnet-reaction.csv` はコード・種類・数字だけ（表題と会社名はメールだけ）。事前登録＝`PILLAR_PREREG.md`「J51」（読むだけ・判定しない）
- 🆕 **11/10 夜 オーナー「毎日蓄積して…次の日、1週間、1ヶ月…傾向を登録して蓄積」**＝1週間（5日目）・1か月（20日目）の引けと1週間の途中の高値・安値をあとから埋め、種類23×期間3の傾向を `tdnet-reaction-trend.json` に毎回まとめ直す・メールの最後に「これまでの傾向」。**判定は升ごとに1回だけ**（11/11 以降の開示・2027-02-15 以降・100社・開示の日20日・69の升で割った基準・前半後半が同じ向き＝`PILLAR_PREREG.md`「J51」の追記）。最初の1週間が埋まるのは 11/16（11/9 の開示）・1か月は 12/8 ごろ。知られている弱点：種類は表題の言葉だけ（転換社債の転換価額の調整も「増資・売出し」になる＝`tdnet_events.TAGS` は J44 と共通なので触っていない）・メディアだけの材料（11/9 の昭文社 +34% など）は理由が見えない。止めるときは `tdnet-reaction.yml` の schedule を外す
- **AI は使わない＝トークン0**（全文を AI で読むと1日 約390万字＝11/9 の 567件から30件を抜いて測った・表題と会社名だけなら約2万字）。11/9 の試しで 567件→307社・測れた298社・約4分40秒・メールの HTML 約43KB
- ✅ 最初の1通＝11/9 の開示 → 11/10（11/10 18:25 に手動の起動で送った・307社・測れた298社）。
### 🏁 2026-11-05（クラウド）: 最終目標の確認・名前とデザインの見直し・収益の打ち手（オーナーと相談）
- **最終目標（オーナー決定）**＝人の作業を大きく減らし、投資に使う時間を短くする（①システムトレードで資産を増やす ②情報を集めて整理し、人は売買の決断だけ）。CLAUDE.md 冒頭と `memory/03_initiatives.md` の先頭に記録
- **収益**：有料メルマガ（戦術メモ）は今の中身では無登録投資助言業＝黒（コンプラ点検・弁護士論点④〜⑪を足す予定）。GA4（10/8〜11/4）＝本当の読者は検索（約1,600セッション/28日）・直接の1,431は7秒＝ロボットの見込み・AI 経由は約50/月だが長く読む（日経とTOPIX 2分44秒）。A8 は累計210クリック・成果0（人のクリックは28日で16人ほど）
- **本のアフィリエイト**＝`inject_books.py`（ID が空なら何もしない・投資本28冊＋guide-nisa の枠・invest-ai-info/marketwatch-ai#365）。**オーナーが楽天・Amazon に登録して ID を教えてくれたら**、先頭の2つに入れて実行→PR
- **記事の手直し（AI に引用される記事から）**：日経平均とTOPIX を事実確認して更新（#366・#367・TOPIX＝東証3市場・第2段階の見直し・日経のウエート上限10%）。次は円キャリートレード
- **名前**：11/5 手元で**「時短投資ラボ」に決定・全ページ改名**（J-PlatPat の同名・似た読み0件。弁護士論点⑫は残す）。単一の真実＝`apply_site_frame.py` の `SITE_NAME`。ドメインは据え置き＝移転は別作業。**デザイン**：仮の名前「投資の検証室」で見本（非公開の Artifact https://claude.ai/artifact/LV4DCqRcbHuB7L4m3HfqHu ）。オーナーの感想＝もっと色を使って明るく → 直して同じリンクで更新。→ 見出しB で進める。段階1＝`HOME_V2=1` で新トップ（既定オフ）。オンの前に確認とコンプラ点検
- **トップの前日比の誤り**（Yahoo の日足の抜けで2日前比＝11/5 の金 +5.20% は実際 +1.8%）＝直す作業のカードを出した（未着手）
### 🔧 2026-10-18 の節から（F1GF の最初の判定日の行）
- ✅ **11/3 F1GF 最初の判定日 11/2 を固めた**（11/3 07:42 毎朝のタスクで自動）。🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
### 🧭 2026-10-10 の節から（区切った行）
- ⓪ **Q17 A1 資産成長の確かめの期間の再実行＝10/18 オーナー決定で区切り**（判定日8本＝ブロック13で正しく判定できない）。経緯は `SESSION_ARCHIVE.md`【2026-10-18 退避②】。**Q11 ズールーの前向きは続く**（formation 3本凍結・解決0本・区切り＝12本∧N≥500≒2027-09下旬）
- **F2 為替の割安と経済の勢い＝3つとも ✕→区切った**（費用とスワップ後 −0.13%/月・`fx-value-lab.md`・全文は【2026-10-24 退避】）
- **F3 ファンダの向き×トレンド×オシレーター（4時間足・360通り）＝上位3つとも消えた→区切った**（費用の前でほぼ0・ファンダの向きを足してもテクニカルの入口は費用に勝てない・`fund-combo-lab.md`・全文は【2026-10-24 退避】）
- **OK 及川式の通貨の強弱＝2つの腕とも ✕→区切った**（費用の前からほぼ0・`oikawa-lab.json`・全文は【2026-10-24 退避】）
- **XC1（ECB の値決め前のユーロドル売り）＝10/18 オーナー決定で区切り**（実際の往復の費用 中央値 1.55pips・`verified_list.CLOSED` で検証済みリストへ）。経緯は【2026-10-18 退避②】
### 🎯 2026-09-26 夜（11）: 一番の目標＝「投資の成績を上げる」（オーナー決定）＋新しい柱の候補
- オーナーの言葉＝「シグナル研究を主軸に置くからには成績を上げなければ読者の信用を失う。**今後は投資の成績を上げることを一番の目標に**」「**大手と同じことをしてもしょうがない**。新しい柱が見つかるかもしれない」→ CLAUDE.md 冒頭と memory/03 の先頭に記録
- 観察中のメールの確認を予約＝`trig_01NL2pYc3vSfqZg1wmztY9a2`（9/27 日 11:43 JST）・`trig_016H8xhd83fv97DdTjjm7CFi`（9/28 月 15:13 JST）。見るもの＝tracker に5本が入ったか／4Hの実行記録の「👀 観察中の候補のメール: ON — 2 件」／signals-log の `watch_hit`／Gmail の件名「観察中」。⚠️ **日曜は週末の休場で BTC-USD しか走らない＝0通でも正常**。本当の確認は月曜
- **なぜ新しい柱が要るか**＝今の合図は教科書の指標（RSI・MACD 等）＝誰もが見ている→「でたらめな入口」と差が無い（夜（9））。勝ち筋は ①ほかの人が記録していない情報 ②海外の大手が相手にしない日本特有の小さな歪み ③負けを減らす、のどれか
- **候補**（データは GitHub の履歴に過去分が全部残っている＝`git log -- <file>` で遡れる。クラウドは Yahoo に届かないので値動きとの突き合わせは手元か Actions）:
  - A1 AIのファンダの見立てと**逆向き**のシグナル＝`fundamental-context.json`（5/29〜・1日2回・8資産）。既に 1,296件で不一致の勝率 49.3%／一致 42.8%（前半後半とも同じ向き・まだ偶然の範囲）→前向き追跡は登録済み（約4か月）。次の一歩＝見立てそのものが翌日〜1週間の値動きの逆指標か
  - A2 政治発言の速報の**あと、値動きは続くか戻るか**＝`political-feed.json`（履歴を全部たどって重複を除くと356件・うち重要（HIGH）は**29件だけ**＝すべてホワイトハウス公式・対象は「全資産」）。速報メールで飛び乗るかの判断に直結するが、**件数が少なく銘柄も特定できない＝いまは溜める段階**
  - A3 投資系 YouTube の強気・弱気の偏り（逆指標か）＝`youtube-summary-data.json`（5/18〜）。強弱の点数が無い＝要約から付け直しが要る・日数が短い＝溜める段階
  - A4 信用残（日々公表銘柄）＝`jp-margin.json`（6/24〜・JPX）。買い残が膨らんだ銘柄はその後弱いか（日本の個人の偏り）
  - A5 大量保有報告（5%超）の**提出のあと**の株価＝`edinet-holdings.json`（8/10〜）。EDINET は日付指定で過去分を取れる＋手元に約3,700銘柄の日足キャッシュ（罠シリーズ）
  - B1 **ゴトー日の仲値（ドル円）**＝5・10日の 9:55 に向けたドル買いとその後の戻り（東京仲値の学術研究あり）。必要なのはドル円の1時間足だけ
  - B2 **重要指標・中銀会合の前後**の値動き（米国の「FOMC前の上昇」の研究がある）。`economic-events.json` の日時＋1時間足。9/17 の英中銀の実損と同じ場面＝「負けを減らす」にも効く
  - B3 権利付き最終日・配当落ち（3月・9月末）の前後。まずは指数で
  - B4 **日本の個人のFXの偏りを逆に使う**＝くりっく365（東京金融取引所）が通貨ペアごとの売り買い別の建玉を公表（2006年〜・過去データのCSVあり＝売り買い別まで遡れるかは要確認）。円のペア4つ＋米ドルのペアに直結・海外勢は見ていない
- **進め方の決まり**＝どれも**結果を見る前に**事前登録（research/DOCTRINE）→探索と確かめの期間を分ける→でたらめな入口（偽薬）と比べる→残ったものだけ前向き登録。日本株の候補（A4・A5・B3）は**統計だけ**＝該当銘柄の一覧を出さない（個別の売買合図になる＝コンプラ黒）
- ✅ **オーナー決定（9/26 夜）＝第1波の3つ（A1・B1＋B2・B4）を 9/27 からまとめて進める**。日曜 11:43 の予約（`trig_01NL2pYc3vSfqZg1wmztY9a2`）がメールの確認に続けて着手する（結果を見る前の事前登録→Actions の手動実行1回か手元へ指示文）
- 選んだ理由（提案時）：おすすめの第1波＝**A1**（このサイトにしか無い・兆しが既にある・シグナルを待たず見立てと値動きを直接比べれば早い）／**B1＋B2**（ドル円などの1時間足だけで両方できる・先行研究あり・9/17 のような負けを減らす）／**B4**（日本特有・円のペアに直結）。第2波＝A5・A4・B3（日本株の読者向け）／A2・A3（溜まるのを待つ）。⚠️ B1 は2013年までのデータの研究・B2 は「近年は弱まった」という報告もある＝**今も残っているかを確かめるのが仕事**

## 📦 2026-11-12 退避（SESSION_HANDOFF の 11/11 の FL・TB の節と 11/3 の J47・J50 の節・元の文のまま。どれも数え終わっている）
### 🌊 2026-11-11 夕（手元）: FL 大きな流れに乗る＝6つともストップ／値幅の地図と向きなしの物差し（TB のあと・オーナー「チャートから10〜20pips取れる場所を」「入口・利確・損切りの最も効率のいい方法を」「どうしたら勝てる方法を探せるか」「初動は取らない。大きな流れが出たら乗れる場所を」）
- **値幅の地図・物差し（登録なし・向きなし＝手元 `research/oikawa/move-map.md`・`bracket-baseline.md`）**：値幅は円のペアの 9時台・15〜17時台・21〜23時台にある（ポンド円は次の1時間に片側15pips 以上が 82〜89%）。買いと売りを平均すると、利確×損切りの8つの形は**どれも1回あたりスプレッド1回分の負け**（−0.9〜−1.9pips）＝出口の形では期待値は変わらない。損切りを1とした費用は 20／20 で −0.05〜−0.09・15／7.5 で −0.13〜−0.22＝狭い損切りほど割高
- **FL（`PILLAR_PREREG.md`「FL」379376c・区切りの例外＝区切りを2回伝えたうえでのオーナーの直接の依頼・試した数 +6）**：通貨のシリーズが全部そろって直前1時間・4時間・1日に大きく動いている足の次の足で、いちばん動いたペアに成行で乗る・利確20／損切り20pips・4時間で手じまい。**6つとも残らず**（−0.007〜−0.077R・でたらめな足の −0.065〜−0.071R とほぼ同じ・後半は6つともマイナス）。数字は `RESEARCH_LABS.md` の FL の行。道具＝手元 `research/oikawa/flow_lab.py`（テスト9件）・記録 `flow-lab.json`
- **FL の細分化（オーナー「通貨ごと・市場ごとに勝率と期待値で」・読むための表＝判定しない・手元 `research/oikawa/flow-breakdown.md`・道具 `flow_breakdown.py`＝登録の記録と同じ取引を分け直すだけ）**：通貨×時間帯の54マス（回数50以上）のうち、0より上に偶然の幅を超えたのは**1マスだけ＝円の流れ×東京時間（1時間の流れ・大きい）99回・勝率63%・+4.9pips〔+1.2〜+8.6〕・前半 +3.8／後半 +6.4**。円の流れは東京・ロンドン時間で +1.4〜+4.9pips（1〜4時間の流れの4つの腕とも）・NY時間は −2.7〜−5.1pips と逆。中身は円が弱い流れの側（60%・+4.1）に寄る＝2022〜24年の円安に乗っただけの疑いあり。豪ドル・ユーロの流れはどの長さでもマイナス・1時間の流れのNY時間は −2.0pips・2025〜26年は全体でマイナス。**候補は円×東京・ロンドン時間の1つだけ＝見ていない昔のデータ（Dukascopy）で確かめるまで決まりにしない**（→ オーナー「昔のデータで確かめる」＝下の FLC）
- **FLC（円の流れ×東京・ロンドン時間を昔の期間で確かめた・2026-11-12 朝・手元で1回・PREREG「FLC」e4f6eaf・指紋 691e50a8dd55）＝ストップ「0と区別できない」**：155回・勝率 47.7%・期待値 −0.63pips〔−3.5〜+2.2〕（−0.032R）・偽薬 p 0.276（偽薬の平均 −1.41pips）・前半 −2.62pips（65回）／後半 +0.80pips（90回）・利確65／損切り69／時間切れ21・東京 93回 −0.66／ロンドン 62回 −0.59・円が強い流れ 91回 +1.73／円が弱い流れ 64回 −4.00・NY 時間 106回 −0.72。見たデータ（MT5 2022-06〜）の 190回・61.1%・+4.35pips は、見ていなかった Dukascopy 2017-01〜2022-05 では消えた＝**細分化の表で1マスだけ良く見えた場所は、選んだ分だけ良く見えていた**。円の流れに乗る形はここで閉じる（FL・FLC とも検証済みリストへ）。道具 `research/oikawa/flow_jpy_confirm.py`（insample／check／run・テスト6件）・記録 `flow-jpy-confirm.json`・読む版 `research/oikawa/flow-jpy-confirm.md`（手元）。データ取り＝`fx-min-fetch.yml`（手動・16台・4ペア×5.4年で約3時間・約6%が通信の失敗）→ `gold_bars.py pull --prefix fx-min-` → 足りない日は手元で `gold_bars.py fetch --symbol <ペア> --root C:\mt5run\duka_fx\<ペア>`（ある日は飛ばす）。1分足は `C:\mt5run\duka_fx` に残してある（円の4ペア・2017-01〜2022-05・別の問いに使える）
- 「どうしたら勝てる方法を探せるか」への答え（提案だけ・オーナーは「また後で」）＝①裁量の実取引を MT4 の口座履歴から数える（`style_diagnosis.py research/Statement.htm`・Statement はまだ無い）②数える前の関門をコードに（誰が損をしてくれるか／費用の2倍／見分けられる大きさ／見ていないデータ）③広さがあり持つだけで減らない場所へ ④目標の置き直し（月利20%＝1回 +0.5R が要る）。試行台帳の集計＝約40.9万通りのうち 96% が5分足の値段だけ・2回確かめて残ったのは「避ける」型だけ
- ⚠️ 手元とクラウドが同じ時間に動いた：クラウドが PS を登録・マージ（#389）したので、手元の sync が「両方で変更」で止まった → `_auto_pull_conflicts/` の GitHub の版に手元の FL を足して統合（消えた行0を確かめた）→ `PYTHONUTF8=1 python sync_to_github.py --force` で3ファイルだけ送った

### 🎯 2026-11-11（クラウド）: TB オーナーの裁量の決まり（及川式）を機械の決まりにして登録（オーナー「FXで月利20%以上」→ 記録では為替で費用後プラスは0本・総当たりは数を増やすほど関門が上がる → 裁量の決まりを数える）
- 決まり（オーナーの言葉＋確認の答え4つ）＝通貨のシリーズ全部が同じ足の終値で東京時間のレンジ（09:00〜14:55）の外に出たら（15:00〜16:55）、いちばん動いたペアで、抜けた線への指値で入る・利確は直近高値・損切りは終値が内側に戻ったら・20:00 で手じまう（腕A）／内側に戻ったら逆に入る・利確は真ん中（腕B）。事前登録＝`PILLAR_PREREG.md`「TB」・道具 `tokyo_break_lab.py`・テスト `tests/test_tokyo_break_lab.py`（作り物の値だけ）
- ⏳ **手元で1回**：`python tokyo_break_lab.py check --dir C:\mt5run` → `run` → `tokyo-break-lab.json` を `mw sync`（research-lists.yml が検証済みリストへ）。腕B の損切り（もう一度レンジの外に出たら）はオーナーの答えに無い＝鏡で置いた
- ✅ **11/11 手元で1回数えた＝両腕ストップ**（クラウドのブランチは PR が無く未マージだった→手元からマージ b9775ce・`sync_to_github.py` に `tokyo-break-lab.json` を1行足して送った ba72599）。check＝7ペア 2022-06-01〜2026-09-24・1,126日・スプレッド中央値 1.1〜1.5pips（spread_ok 全部 true）・合図 1,465（JPY189／USD136／EUR377／GBP438／AUD325）。腕A 767回 −1.67bp（幅 −2.26〜−1.08・偽薬 p 0.9965・勝率15.8%・利確121／損切り646）／腕B 678回 −0.29bp（幅 −1.43〜+0.84・偽薬 p 0.002・前半 +0.45／後半 −1.24）。数字は `RESEARCH_LABS.md` の同じ行
- 🆕 同日 **PS**（オーナー「チャートを見て人間の心理を動かしそうな場所を探してください」）＝場所10×終わり方×1・4・8本の78升を直近約2年の1時間足で数えた → **目安を超えた升0・候補なし・封（Dukascopy 2012-01〜2024-10）は開けていない**（`PILLAR_PREREG.md`「PS」の結果）。向きはどれも「来た向きに少し続く」・大きさは費用と同じ
- 裁量の取引記録（`my-trades.json`）は 6/4 の第23号まで＝それ以降の分を足すと裁量そのものの成績を数えられる（手元向き）

### 🏔️ 2026-11-03（手元）: J47・J50 を1回ずつ数えた（`research/J47_RUN_PROMPT.md` のとおり）
- 🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）

## 📦 2026-11-10 退避②（SESSION_HANDOFF の 11/6 の節・元の文のまま。直した見張り番は 11/6 16:07 に緑）
### 🔧 2026-11-06（クラウド）: 見張り番の誤検知2つと止まったフィードを直した（オーナー「問題があれば直してください」・invest-ai-info/marketwatch-ai#377）
- ⑫・⑫c（一覧の鮮度）＝番人が実際は 16時前後に走り、確定した当日の足と夕方（17:52・18:15）に作る前の一覧を比べて 11/4・11/5 に誤検知 → 一覧には 20:30 JST より前なら前の営業日を求める（`expected_list_date`・`tests/test_health_jp_lists.py`）。信用残 ⑫b は変えない
- ⑦ CoinDesk JP（10/20 から0件）＝**NADA NEWS に改名** → `nadanews.com/feed/` に差し替え（Actions の実行で9件を確かめた）
- テスト：`test_site_frame_v2.py` を本番の設定（FRAME_V2 オン）で記事が変わらないかを見る形に／`test_exit_ind_lab.py` を直接実行でも読めるように
- ✅ 11/6 16:07 の番人で ⑦・⑫・⑫c とも緑。⚠️ 同じ回の **④「check_site_consistency.py が Claude により変更」は正しい変更**（dc55e2b・#372 をオーナーがマージ・クラウドで検査が止まる不具合を直す2行）＝**revert しない**。26時間の窓を過ぎる次の回で消える

## 📦 2026-11-21 退避②（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/20 の1行・元の文のまま）
- **11/20（金）＝前夜の米国株安（S&P500 −2.0%・ナスダック −2.3%・SOX −2.4%）で全面安の朝**：一覧＝`hot`（11/19）の20銘柄のうち19＋1306（**20位のキオクシアは板に無い**＝7日続けて20位が抜けた・記録しない）・前日終値はサイトのデータと19銘柄とも一致・始値は画面と Yahoo で19銘柄とも一致・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・08:59:16 と :29 の両方に写った4銘柄は :29）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 −1.99%**（8:59 の気配 −2.18%＝寄り値に近い・1348 −1.75%・1475 −2.02%・2557 −1.82%＝どれで測っても目印は同じ）・1306 は寄り→9:30 +0.05%。**8:59 の気配が全体の窓へ近づいたのは17・離れたのは2**（三菱マテリアル・住友金属鉱山）（|8:59|−|寄り| の平均 +1.23 ポイント＝25日のうち12番目）＝**11/6 の「全面安の朝は気配が全体の窓へ寄っていく」がもう一度**：深い気配はそろって戻して寄った（三井金属 −8.84→−4.64%・TOWA −9.59→−5.85%・ナブテスコ −7.57→−4.03%・Aiロボティクス −6.32→−3.55%）・浅い気配は下げて寄った（ラクス −1.08→−2.89%）／**8:59 で全体より高かった3つは向きごと入れ替わった**＝TOPPAN +4.07→−1.99%（6.06 ポイント＝477件で13番目・08:59:01 のいちばん早い画面・材料になるニュースは見つからない）・任天堂 +0.97→−0.63%・ARCHION +0.18→−1.42%。目印（寄り値で確定）＝**A 1（任天堂 全体比 +1.36）・B 0（B候補3＝TOWA・メイコー・デクセリアルズはどれも全体より 1.6〜3.9 ポイント低く寄った）・C 0**。8:59 に伝えた A 5 のうち寄りで残ったのは任天堂だけ（TOPPAN +6.25→0.00・ARCHION +2.35→+0.57・スクウェア・エニックス +1.11→+0.64・ラクス +1.09→−0.90）・寄りで新しく A になったものなし。寄り→9:30（費用前）＝任天堂 −1.12%・目印なし18 平均 −1.73%（中央値 −1.82%・上げは TOWA +1.1% とスクウェア・エニックス +0.4% だけ・三井金属 −4.9%・メイコー −4.1%）・1306 +0.05%＝**全体より低く寄った14は平均 −2.05%・高く寄った5は −0.68%**（全体の窓より深く寄った株が 9:30 までさらに売られた朝）・1日だけ・判定は J17F。J46 読むだけ＝ラクス 12.5%（→ 9:30 −1.8%）・住友金属鉱山 9.4%（→ −2.9%）・TOPPAN 9.2%（→ −0.3%）・任天堂 8.1%（→ −1.1%）・いちばん少ないのはジーエヌアイ 2.8%（→ −0.1%）。上場来高値の14銘柄は事例帳へ（画面あり・11/19 の上場来は14・前日終値はサイトの `jp-highs.json` と14とも一致・始値は Yahoo と14とも一致・14のうち11が全体より高く寄った・A 1〔チャーム・ケア＝**TOB 中〔1株 1,970円〕で値が張り付いている＝形だけ**〕・B 1〔東京自働機械＝前の日 +6.9%・全体比 +1.64・**1日の売買代金1千万円前後の薄い株で寄りが 9:17＝形だけ**〕・C 0・サイゼリヤは全体比 +0.99＝A のぎりぎり手前で寄り→9:30 −2.1%＝14でいちばん弱い・寄り→9:30 平均 +0.26%＝1306 +0.05% よりやや強かった＝3日続けて）

## 📦 2026-11-20 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/19 の1行・元の文のまま）
- **11/19（木）＝キーエンスの5分割の朝**：一覧＝`hot`（11/18）の20銘柄のうち19＋1306（**20位の JX金属は板に無い**＝6日続けて20位が抜けた・記録しない）・前日終値と始値は画面と Yahoo で19銘柄とも一致（**キーエンスは画面の前日終値が分割前の 73,610 のまま＝÷5 の 14,722 で測った**・MarketSpeed の前日比は取引所の基準値段 14,720 から＝どちらでも目印は同じ）・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・08:59:15 と :27 の両方に写った4銘柄は :27）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 −0.40%**（8:59 の気配 −0.31%＝寄り値に近い・1348 −0.67%・1475 −0.51%・2557 は Yahoo に今日の値なし＝2つの中央値 −0.59% でも目印は同じ）・1306 は寄り→9:30 +0.20%。8:59 の気配が全体の窓へ近づいたのは14・離れたのは4・ほぼ同じ1（|8:59|−|寄り| の平均 +0.93 ポイント＝24日のうち14番目）：**大きい気配がまた寄りで縮んだ**＝富士電機 +7.70→+1.19%（6.51 ポイント＝458件で17番目）・J.フロント +5.97→+1.64%・レゾナック −5.00→−0.04%（08:59:00 の画面・寄りのあと 9:30 までに −5.3%）／**窓の向きが寄りで入れ替わったのが19のうち8**＝キーエンス +1.53→−1.30%・レーザーテック −1.64→+0.95%・千葉銀行 +0.40→−1.98%・Aiロボティクス +0.11→−1.09%・明治HD +0.48→−0.17%・マネーフォワード −0.07→+0.73%・デクセリアルズ +0.17→−0.29%・オープンハウス −1.14→+0.01%（08:59:00・:15・:27 のどの画面にもあった）。目印（寄り値で確定）＝**A 4（全体比 J.フロント +2.03・富士電機 +1.59・レーザーテック +1.35・マネーフォワード +1.13）・B 0（B候補が一覧に無い＝レーザーテックは前の日 +4.96% でわずかに届かず）・C 2（Aiロボティクス 6.8倍・楽天銀行 6.5倍）**。8:59 に伝えた A 4 のうち寄りで残ったのは富士電機と J.フロントだけ（キーエンス・任天堂は外れた）・A の手前の2つ（明治HD・千葉銀行）は A にならず・**寄りで新しく A になったのはレーザーテックとマネーフォワード**。寄り→9:30（費用前）＝目印6 平均 **−1.46%**（中央値 −0.98%・A 4 は +0.40%＝J.フロント +2.8%・レーザーテック +0.8%・マネーフォワード +0.0%・富士電機 −2.0%／C 2 は Aiロボティクス −7.7%・楽天銀行 −2.7%）・目印なし13 −1.12%（中央値 +0.62%＝データセクション −14.7%〔11/16 の大幅な下方修正の続き〕とレゾナック −5.3% が引き下げた）・1306 +0.20%＝1日だけ・判定は J17F。J46 読むだけ＝楽天銀行 11.2%（→ 9:30 −2.7%）・Aiロボティクス 10.9%（→ −7.7%）・任天堂 8.0%（→ +2.3%）・ほかは 0.5〜6.4%（データセクション 0.5% が最少）。上場来高値の9銘柄は事例帳へ（画面あり・11/18 の上場来は9だけ・前日終値はサイトの `jp-highs.json` と9とも一致・外食と食品が6・A 0・B 0・C 1〔綜研化学 6.6倍・B候補だが全体より低く寄った〕・寄り→9:30 平均 +0.89%＝1306 より強かった＝2日続けて）。⚠️ キーエンスの分割で `jp-rankings.json`（11/18）の値下がり率1位が −79.7%・出来高急増に 3.9倍で入った（Yahoo の日足の最後の1本だけ分割後の値）＝直す作業は別のタスクとして提案した（11/19）

## 📦 2026-11-19 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/18 の1行・元の文のまま）
- **11/18（水）＝NVIDIA の決算の翌朝**：一覧＝`hot`（11/17）の20銘柄のうち19＋1306（**20位の横浜ゴムは板に無い**＝5日続けて20位が抜けた・記録しない）・前日終値と始値は画面と Yahoo で19銘柄とも一致・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・08:59:16 と :27 の両方に写った4銘柄は :27）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 +0.10%**（8:59 の気配 +0.09%＝寄り値に近い・1348 +0.35%・1475 +0.03%・2557 +0.13%＝3つの中央値 +0.13% でも目印は同じ）・1306 は寄り→9:30 −0.15%。8:59 の気配が全体の窓へ近づいたのは12・離れたのは6・ほぼ同じ1（|8:59|−|寄り| の平均 +1.54 ポイント＝23日のうち5番目に大きい）：**半導体の大きい気配が寄りでそろって縮んだ**＝イビデン +17.6→+7.1%（10.5 ポイント＝これまでの439件で3番目の縮み・上は 11/2 のミスミ〔S高の気配〕16.1 と 10/13 の 14.0）・ミネベアミツミ +7.1→+2.6%・アドバンテスト +8.9→+6.0%・デクセリアルズ +6.4→+3.8%・フェローテック +6.2→+4.4%（キオクシアだけ +5.5→+6.1%）／**いちばん早い 08:59:00 の画面の2つが寄りで向きごと入れ替わった**＝ダイフク −2.6→+1.6%・ナブテスコ −1.6→+2.0%（明治HD も +0.8→−0.2%）／深い気配は戻した＝朝日インテック −7.0→−1.6%・アシックス −2.6→−0.4%。目印（寄り値で確定）＝**A 12（イビデン +7.02%・キオクシア +5.96%・アドバンテスト +5.86%・フェローテック +4.33%・デクセリアルズ +3.73%・堀場 +2.69%・ミネベアミツミ +2.52%・THK +2.12%・TOPPAN +2.08%・ナブテスコ +1.94%・三井海洋開発 +1.75%・ダイフク +1.49%）・B 0（B候補が一覧に無い）・C 0**。8:59 に伝えた A 8 は全部残った・A の手前の3つのうち堀場と三井海洋開発は寄りで A に（明治HD は外れた）・**ダイフクとナブテスコは 8:59 の全体比 −2.6%・−1.6% から寄りで A に変わった**。寄り→9:30（費用前）＝目印12 平均 **−1.62%**（上げはフェローテック +0.1% だけ・イビデン −2.4%・ナブテスコ −2.3%・堀場 −2.1%・TOPPAN −2.1%）・目印なし7 **+0.50%**・1306 −0.15%＝1日だけ・判定は J17F。J46 読むだけ＝明治HD 11.9%（→ 9:30 +1.1%）・アシックス 9.9%（→ +1.4%）・ナブテスコ 7.5%（→ −2.3%）・クレディセゾン 7.3%・ほかは 1〜7%（キオクシア 1.3% が最少）。上場来高値の19銘柄は事例帳へ（画面あり・11/17 の上場来は19だけ・前日終値はサイトの `jp-highs.json` と19とも一致・食品と外食が14・**18が全体より低く寄った**・A 0・B 0・C 1〔岐阜造園 131倍＝積水ハウスの公開買付け〕・寄り→9:30 平均 +0.60%＝1306 より強かった＝11/17 と逆）

## 📦 2026-11-18 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/17 の1行・元の文のまま）
- **11/17（火）**：一覧＝`hot`（11/16）の20銘柄のうち19＋1306（**20位のシンフォニアテクノロジーは板に無い**＝4日続けて20位が抜けた・記録しない）・前日終値と始値は画面と Yahoo で19銘柄とも一致・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・08:59:14 と :27 の両方に写った4銘柄は :27）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 −0.71%**（8:59 の気配 −0.64%＝寄り値に近い・1348 −0.44%・1475 −0.62%・2557 −1.73%＝Yahoo の 2557 の前日終値が狂っている様子〔前の日 −0.15%・ほかは −1.1%〕）・1306 は寄り→9:30 −0.76%。8:59 の気配が全体の窓へ近づいたのは9・離れたのは4・ほぼ同じ6（|8:59|−|寄り| の平均 +0.48 ポイント）：**寄りで向きごと入れ替わった3つ**＝GMO-PG +2.6→−0.5%（08:59:01・注文が薄い〔成行 41／98〕）・TOPPAN +0.8→−0.4%・**クレディセゾン −1.0→+1.9%（いちばん遅い 08:59:27 の画面でも入れ替わった＝画面の時刻だけでは見分けられない・寄り前の注文がふだんの1日の 47%）**／深い気配は戻した＝ナブテスコ −7.7→−2.6%・メルカリ −4.2→−3.3%・堀場 −2.3→−1.4%。目印（寄り値で確定）＝**A 3（クレディセゾン +2.60%・ヤクルト +1.48%・ニトリ +1.44%）・B 2（クレディセゾン・ニトリ）・C 1（TOYO TIRE 5.3倍・11/16 11:00 の決算と増配）**。8:59 に伝えた A 4 のうち残ったのは2（ニトリ〔B も〕・ヤクルト）・GMO-PG と TOPPAN は外れた・**B候補のクレディセゾンが 8:59 の全体比 −0.34% から寄りで B に変わった**（デンカ・ラウンドワン・ユニオンツール・日本マイクロニクスに続いて5件目）・B まであと 0.34 ポイントだったアシックスは寄りでも B にならず（+0.71%）。寄り→9:30（費用前）＝目印4 平均 −0.37%（ニトリ −2.1%・TOYO TIRE −0.2%・クレディセゾン +0.2%・ヤクルト +0.7%）・目印なし15 −0.62%・1306 −0.76%＝1日だけ・判定は J17F。J46 読むだけ＝クレディセゾン 47%（これまでで大きい方・8:59 と寄りで向きが入れ替わった）・ナブテスコ 10.7%・TOYO TIRE 10.1%・アシックス 9.1%（→ 9:30 −1.8%）・ほかは 2〜8%。上場来高値の20銘柄は事例帳へ（画面あり・前日終値はサイトの `jp-highs.json` と20とも一致・外食と食品が9・16が全体より高く寄った・A 8・B 1〔トリドール〕・C 0・寄り→9:30 は19が下げて平均 −1.34%＝1306 より弱かった＝11/16 と逆）

## 📦 2026-11-17 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/16 の1行・元の文のまま）
- **11/16（月）**：一覧＝`hot`（11/13）の20銘柄のうち19＋1306（**20位のテルモは板に無い**＝3日続けて20位が抜けた・記録しない）・前日終値は画面とデータで19銘柄とも一致・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・08:59:22 と :36 の両方に写った4銘柄は :36）・9:30 の値は「1-20」のタブ2枚に全部入った（2枚に写った銘柄は早い方・始値は Yahoo の日足とも一致）。全体の窓＝**1306 +0.26%**（8:59 の気配 +0.37%＝SQ の日を除いて寄り値に近い・1348 +0.22%・1475 +0.29%・2557 +0.15%＝3つの中央値 +0.22% でも目印は同じ）・1306 は寄りのあと下げて 9:30 −0.36%。11/12〜11/13 の決算の翌朝（8:50 に日本の GDP）。8:59 の気配が全体の窓へ近づいたのは9・離れたのは2・ほぼ同じ8（|8:59|−|寄り| の平均 +0.40 ポイント）：**いちばん早い 08:59:05 の画面の2つが寄りで向きごと入れ替わった**＝ヤクルト −2.4→+0.7%（C 5.8倍・寄り前の注文がふだんの1日の 95%）・横浜ゴム +2.4→−0.8%（C 5.7倍）／縮んだ：高砂熱学 +5.0→+2.9%・ロート +2.2→+0.8%・川崎重工 +1.4→+0.3%／離れた：日本マイクロニクス −0.8→+1.8%（:22 と :36 の間でも動いていた）・メルカリ +1.6→+2.0%。目印（寄り値で確定）＝**A 3（高砂熱学 +2.62%・メルカリ +1.71%・日本マイクロニクス +1.56%）・B 2（高砂熱学・日本マイクロニクス）・C 2（ヤクルト 5.8倍・横浜ゴム 5.7倍）**。8:59 に伝えた A 5つのうち残ったのは2（高砂熱学〔B も〕・メルカリ）・横浜ゴムは A が外れて C だけ・ロートと川崎重工は外れた・**B候補の日本マイクロニクスが 8:59 の全体比 −1.17% から寄りで B に変わった**（デンカ・ラウンドワン・ユニオンツールに続いて4件目）・A の手前の楽天銀行（+0.90%）は寄りでも A にならず（+0.79%）。寄り→9:30（費用前）＝目印5 平均 −1.82%（メルカリ −5.5%・日本マイクロニクス −4.3%・横浜ゴム +0.3%・ヤクルト +0.2%・高砂熱学 +0.2%）・目印なし14 −0.11%・1306 −0.36%＝1日だけ・判定は J17F。J46 読むだけ＝ヤクルト 95%（これまでの282件で5番目の大きさ・売りと買いの成行がほぼ同じ量）→ 8:59 −2.39% の気配から +0.72% で寄って 9:30 +0.2%・アシックス 40%（11/13 −14.3%）→ +0.02% で寄って 9:30 +3.5%・ほかは 3〜14%。上場来高値の20銘柄は事例帳へ（画面あり・前日終値はサイトの `jp-highs.json` と20とも一致・A 4〔ダイワボウ・セグエ＝B も・山岡家・タチエス〕・C 0・9が全体より低く寄った・寄り→9:30 平均 +0.65%＝1306 より強かった）

## 📦 2026-11-16 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/13 の1行・元の文のまま）
- **11/13（金）＝11月のオプションSQの日**：一覧＝`hot`（11/12）の20銘柄のうち19＋1306（**20位のダイフクは板に無い**＝2日続けて20位が抜けた・記録しない）・前日終値は画面と Yahoo で19銘柄とも一致・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件・08:59:17 と :29 の両方に写った4銘柄は :29）。**オーナーが 9:30 の画面を取れなかった（「9時半のデータはちょっと取れないのでお願いします」）→ 19銘柄とも始値＝Yahoo の日足・9:30＝5分足の 9:25 の足の終値で代えた**（9:52 に取得・Yahoo の気配情報の始値とも同じ・1分足も最初が 9:05 で寄りの足そのものは確かめられない）。全体の窓＝**1306 +0.87%**（8:59 の気配 +0.64%＝4日目は 0.23 ポイント上に外れた・1348 +0.92%・1475 +0.86%・2557 +1.11%＝3つの中央値 +0.92% でも目印は同じ）・1306 は寄りのあと下げて 9:30 −0.41%。**SQ の朝は 8:59 の気配が寄りで大きく動いた**（全体の窓へ近づいた8・離れた7・ほぼ同じ4）：阪急阪神 +1.9→−0.2%・ブリヂストン +1.9→−0.5%・レゾナック +4.0→+1.3%・東洋エンジ −1.7→−0.1%（縮んだ）／ユニオンツール +0.5→+3.4%・スクエニ 0.0→+1.1%・DOWA −0.5→−1.7%（離れた）。目印（寄り値で確定）＝**A 2（メイコー +3.54%・ユニオンツール +2.49%）・B 0・C 1（阪急阪神 5.2倍）**。8:59 に伝えた4つのうち A が残ったのはメイコーだけ（**B のレゾナックは全体比 +0.40% にしぼんで A も B も外れた**・阪急阪神は安く寄った〔C は残る〕・ぎりぎりのブリヂストンも安く寄った）・**ユニオンツールは 8:59 の全体比 −0.14% から寄りで A に変わった**（8:59 では拾えない）・B候補4つ（DOWA・スクエニ・JT・三菱マテ）は寄りでも B にならず・A の手前の3つ（石油資源・楽天銀行・光通信）も A にならず。寄り→9:30（費用前）＝目印3 平均 +0.74%（メイコー +1.1%・ユニオンツール +0.8%・阪急阪神 +0.4%）・目印なし16 −0.18%・1306 −0.41%＝1日だけ・判定は J17F。J46 読むだけ＝**阪急阪神の寄り前の注文がふだんの1日の 142%**（これまで最大の 11/10 JT 139% を超えた・前の日に野村絢氏の1.47%取得と MSCI の11月の見直しでの除外の報道）→ 8:59 +1.94% の気配から −0.24% で寄って 9:30 +0.37%。ほかは 2〜12%。上場来高値の20銘柄は事例帳へ（画面が無い＝サイトの `jp-highs.json` の上場来23のうち売買代金の多い20を Yahoo で数えた・A 1〔やまみ＝B・C も〕・C 3・13が全体より低く寄った・スバル興業は 9:35 まで売買なし）

## 📦 2026-11-13 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/12 の1行・元の文のまま）
- **11/12（木）**：一覧＝`hot`（11/11）の20銘柄のうち19＋1306（**20位の三井E&S は板にも市況にも無い**＝記録しない）・前日終値と始値は画面と Yahoo で19銘柄とも一致（上場来高値の20も）・**8:59 の板が19銘柄そろった→記録19件**（S高・S安の気配なし＝J46 も19件）・9:30 の値は「1-20」のタブ1枚に全部入った（2枚に写った銘柄は早い方）。全体の窓＝**1306 +0.31%**（8:59 の気配 +0.33%＝**3日続けて寄り値に近かった**・1475 +0.17%・1348 +0.34%・2557 +0.53%＝3つの中央値 +0.34% でも目印は同じ）。11/10〜11/11 の決算の朝。8:59 の気配が全体の窓へ近づいたのは10・離れたのは5・ほぼ同じ4（**大きい上げの気配は大きく縮んだ**：SWCC +10.8→+2.3%・オムロン +5.9→+1.4%・サントリーBF +5.2→+2.9%・大成建設 +3.9→+1.1%・クラレ −3.6→−0.5%／**0近辺から上へ離れた**：武蔵精密 +0.0→+2.3%〔:15 と :28 の間でも動いていた〕・ラウンドワン +0.7→+2.3%）。目印（寄り値で確定）＝**A 8（サントリーBF +2.56%・SWCC +2.01%・ラウンドワン +2.01%・武蔵精密 +1.99%・アルバック +1.73%・三井化学 +1.45%・アズビル +1.40%・オムロン +1.10%）・B 2（アズビル・ラウンドワン）・C 0**（最大は日清食品 4.5倍）。8:59 に伝えた A 8つのうち残ったのは6（大成建設 +0.82%・コスモ +0.39% が外れた）・B のアズビルは残り、**B候補のラウンドワンが寄りで B に変わった**（8:59 の全体比 +0.4% から）。寄り→9:30（費用前）＝目印8 平均 −0.47%（SWCC −3.4%・武蔵精密 −1.8%・アルバック −1.4%・三井化学 +2.2%）・目印なし11 +0.61%・1306 +0.02%＝1日だけ・判定は J17F。J46 読むだけ＝最大は SWCC 13.1%（飛び抜けた銘柄なし）。上場来高値の20銘柄は事例帳へ（A 2〔フォスター電機＝B も・大栄環境〕・C 3〔藤倉コンポジット 10.3倍・サンテック 8.1倍・共和コーポ 6.3倍〕・14が全体より低く寄った・**共和コーポは前の日に記録から −15.7% で引け、今朝 −10.0% で寄って 9:30 −6.2%**）。⚠️ **11/13（金）は11月のオプションSQの日**（第2金曜日）＝8:59 の気配はいつも以上に当てにしない（点検表⑤）

## 📦 2026-11-12 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/11 の1行・元の文のまま）
- **11/11（水）**：一覧＝`hot`（11/10）の20銘柄＋1306・前日終値は画面とデータで20銘柄とも一致・**8:59 の板が20銘柄そろった→記録20件**（S高・S安の気配なし＝J46 も20件）。9:30 の市況の画面は 1306 が1番目に入り20番目の日産化学が「21-40」へ押し出された＝**日産化学は Yahoo**（日足の始値・5分足 9:25 の足の終値・9:51 に取得・前日終値は画面と一致）。全体の窓＝**1306 −0.10%**（1475 −0.12%・1348 −0.05%・2557 −0.43%＝3つの中央値 −0.12%＝目印は変わらない）。11/10 の場中に決算を出した銘柄が多い朝（住友鉱〔減損〕・フジクラ・SUBARU・東レ・太平洋セメント・三井海洋〔上方修正〕ほか）。8:59 の気配が全体の窓へはっきり近づいたのは12・離れたのは4・ほぼ同じ4（深い気配は戻した：住友鉱 −9.3→−7.0%・フジクラ −6.1→−4.5%・オープンハウス −3.0→0.0%・味の素 −3.0→−1.5%・メイコー −1.6→+0.4%・五洋 −1.4→+0.4%／浅い上げの気配はしぼんだ：名村 +1.3→−0.8%・日産化学 +1.5→0.0%・川崎重 +0.7→−0.1%／離れた：太平洋セメント +1.8→+3.6%）。目印（寄り値で確定）＝**A 1（太平洋セメント +3.73%）・B 1（東レ +2.37%）・C 2（JT 10.0倍・三井海洋開発 5.4倍）**。8:59 に伝えた A 3つのうち残ったのは太平洋セメントだけ（名村・日産化学は外れた）・B の東レは残った・B候補の5つは寄りでも B にならなかった（全体がほぼ0の朝）。寄り→9:30（費用前）＝目印4 平均 +2.03%（三井海洋 +3.9%・東レ +3.7%・JT +1.1%・太平洋 −0.6%）・目印なし16 +0.53%・1306 +0.51%＝1日だけ・判定は J17F。J46 読むだけ＝最大は東レ 16%（飛び抜けた銘柄なし）。上場来高値の15銘柄は事例帳へ（A 1〔IIJ〕・B 1〔東京インキ・ぎりぎり〕・C 1〔チャームケア＝TOB に張り付き〕・9つが全体より低く寄った）

## 📦 2026-11-11 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/10 の1行・元の文のまま）
- **11/10（火）**：一覧＝`hot`（11/9）の20銘柄・前日終値と始値は Yahoo と32銘柄（上場来高値の12も）とも一致・**8:59 の板が20銘柄＋1306 そろった→記録20件**（KOKUSAI は S高の気配 5,576＝J46 から外した＝J46 は19件）・9:30 の値は2枚に写った銘柄は早い方。全体の窓＝**1306 +1.99%**（1475 +2.02%・2557 +1.81%・1348 +1.75%）＝**1306 の 8:59 の気配 +2.15% は寄り値に近かった**（初めて画面で読めた・1日だけ）。8:59 の気配が全体の窓へ近づいたのは11・離れたのは9（深い気配は戻した：オープンハウス −10.0→−2.1%・ライオン −5.6→−1.6%・JT −3.2→0.0%／浅い上げの気配はかえって下げて寄った：サンリオ +0.3→−1.6%・DeNA +0.2→−0.9%・F&LC +1.4→+0.1%）。KOKUSAI の S高の気配 +14.4% は寄り +13.1% と近かった（ミスミ・F&LC の日とは違う）。目印（寄り値で確定）＝**A 4（古河電工 +8.0%・KOKUSAI +11.1%・TOWA +5.9%・デンカ +1.5%）・B 1（TOWA）・C 3（三井化学 6.2倍・ライオン 5.5倍・デンカ 5.2倍）**。8:59 に伝えた A 3つ・B 1つはそのまま残り、**デンカは 8:59 の全体比 −1.1% から寄りで A に変わった**（8:59 では拾えない）。寄り→9:30（費用前）＝A 4 平均 −0.75%（古河 −3.9%）・目印なし14 +0.93%・1306 −0.07%＝1日だけ・判定は J17F。J46 読むだけ＝**JT の寄り前の注文がふだんの1日の 139%**（11/6・11/9 と2日続けて S安〔比例配分〕のあとの最初の寄り・これまで最大の 11/5 栗田 43% の3倍）→ 前日比 0.00% で寄り 9:30 +1.5%。上場来高値の12銘柄は事例帳へ（12とも全体より低く寄った）

## 📦 2026-11-10 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/9 の1行・元の文のまま）
- **11/9（月）**：一覧＝`hot`（11/6）の20銘柄・前日終値は Yahoo と26銘柄（上場来高値の6も）とも一致・始値は画面の21銘柄が一致（F&LC は Yahoo にまだ無し）・**8:59 の板が20銘柄そろった→記録20件**（:15 と :27 の両方に写った4銘柄は :27・**F&LC は S高 6,092 の気配＝J46 から外した**＝J46 は19件）。9:30 の画面は一覧の5〜20番目だけ＝**BIPROGY・ローム・三菱重工・日東紡は Yahoo**（日足の始値と5分足 9:25 の足の終値・9:51 に取得）。全体の窓＝**1306 +2.06%**（前日終値は5分足の 15:20 と合う・1475 と 2557 +1.88%・1348 +1.57%）・日経 +0.92%（^N225）＝8:59 の仮置き「+0.3〜+1.2%」（CME 08:45 +0.74%）より上に外れた。**8:59 の気配は全体の窓へ寄っていった**（縮んだ16・広がった4）：芝浦メカ +14.4→+6.4%・BIPROGY +10.0→+3.2%・シンフォニア +8.9→+1.7%・ヤマハ +6.4→+1.4%・ソニー −3.0→+1.5%（売り成行の多い板でも高く寄った）・F&LC は S高の気配 +19.6→+13.7%（9:30 は寄り値から −5.1%）。目印（寄り値で確定）＝**B 0・C 0（最大は BIPROGY 4.8倍）・A 7（三菱重工・F&LC・芝浦メカ・ヤマハ発・BIPROGY +1.17%・JFE +1.15%・参天 +0.98%〔3つの投信の中央値 +1.88% で測ると +1.16%＝ぎりぎりは買わない側に倒した〕）**。8:59 に「ほぼ確実」と伝えた A 7つのうち残ったのは5（シンフォニア・ヤマハが外れた）・「見込み」の4つとぎりぎりのトヨタは全部外れた。寄り→9:30（費用前）＝A 7 平均 0.00%（参天 +2.2%・三菱重工 −1.6%・F&LC −5.1%）／ほか13 +0.97%／1306 +1.11%＝1日だけ・判定は J17F。上場来高値の6銘柄は事例帳へ

## 📦 2026-11-09 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/6 の1行・元の文のまま）
- **11/6（金）＝全面安の朝**：一覧＝`hot`（11/5）の20銘柄・前日終値は Yahoo と40銘柄（上場来高値の20も）とも一致・始値は37銘柄が一致（栗田・東京精密は画面だけ・JT は寄らず）・**8:59 の板が20銘柄そろった→記録20件**（08:59:15 と :28 の両方に写った4銘柄は :28・**東京精密は S安の特別気配 9,635＝J46 から外した**＝J46 は19件・9:30 の値は2枚に写った銘柄は早い方）。昨夜のナスダック −5%・ダウ −1,800ドル・CME の日経先物は 08:54 に −6.6%。全体の窓＝**1306 −5.63%**（1475 −5.58%・1348 −5.09%・2557 −5.27%）・1321 −6.30%＝8:59 の仮置き「−3.5〜−5.5%」より少し深く外れた。**8:59 の気配は全体の窓へ寄っていった**（縮んだ14・広がった6）：深い気配は戻して寄り（三菱地所 −10.0→−2.8%・トヨタ −5.7→−0.9%・千代田化工 −9.7→−4.4%・住友林業 −11.5→−6.4%・芝浦メカ −19.3→−12.9%）、浅い気配は下げて寄った（三井化学 −2.0→−4.2%・ヒロセ −2.7→−4.6%・AGC −2.2→−3.6%・関西ペイント −0.9→−2.3%）。**B候補9銘柄のうち7つが全体より 1% 以上ましに寄って B**（8:59 の気配で B だったのは日本航空と住友ゴムだけ＝ほかの5つは寄りで B に変わった）。目印（寄り値で確定）＝**B 7（トヨタ・JR九州〔この2つは C と重なる〕・日本航空・三菱地所・エムスリー・住友ゴム・三菱自）・A 7（東洋水産・関西ペイント・AGC・DeNA・三井化学・千代田化工 +1.26%・ヒロセ +1.04%〔中央値 −5.27% で測ると 1% 未満＝ぎりぎりは買わない側に倒した〕）・C 2**＝14銘柄。8:59 に「ほぼ確実」「見込み」と伝えた A・B の7つは7つとも残った。寄り→9:30（費用前）＝目印14 平均 −0.07%（B 7 +0.24%・A だけの7 −0.37%・三井化学 −3.1%）／ほか6 +2.66%（東京精密 +6.8%・栗田 +4.2%＝深く下げて寄った株が戻した）／1306 +0.36%（1475 も +0.36%）＝1日だけ・判定は J17F。上場来高値の20銘柄は事例帳へ（B 12・A 6・寄り→9:30 平均 −0.69%＝1306 +0.36% のあいだに売られた）

## 📦 2026-11-06 退避③（SESSION_HANDOFF の 10/28 の節・元の文のまま。J49F は動いている・J50 は 11/3 に済み）
## 🏔️ 2026-10-28（クラウド）: 上場来高値の罠・押し目・手じまい J49 を登録 → Actions で1回＝**✅ 2（T1・T3）・✕ 9・保留 1**＋割安さの J50 を登録（手元の番）（オーナー「罠や騙しを高い確率で見つけてください。…どこまで押したときに買った方が勝率が高くなるのか…どのくらい割安になったら買うべきなのか」）
- **J49**（`PILLAR_PREREG.md`「J49」・invest-ai-info/marketwatch-ai#352・#353・`highs-entry-lab.md`）：**T1 急騰の重なり3つ以上＝✅**（罠 50／48／41% vs 24〜25%）・**T3 5本以内に終値 −10%＝✅**（罠 45／47／45% vs 24〜27%）＝罠の割合は約2倍だが「3つの時代そろって50%以上」には届かない。T2 翌日の崩れ＝✕・T4（T1 かつ T2）＝保留（45／36／20件）。**押し目で買う P1〜P4・手じまい X1〜X4＝8つとも ✕**（期待値はほぼ同じ・深く押すほど罠が増える・手じまいの幅は勝率と負け方の形だけを変える）。読むだけ：売買代金10倍以上は罠 43〜49%・期待値 −5% 前後（3つの時代とも）
- **次**：①✅ の2つは **J49F で前向きに確かめる（10/28 オーナー「登録してください」）**＝`highs-entry-forward.yml`（土曜 08:37 JST）・台帳の 10/8 以降のケース＋Yahoo の日足・問いごとに目印ありの結果が100件で1回だけ判定（10/28 時点 ケース105・急騰の重なり6・5日以内の下げ12・判定は 2027 年の秋〜冬の見込み）②J50 は下の行 ③朝のメールに「参考の印」として載せるかはオーナーの返事待ち
- ✅ 11/3 手元：J50 の run 済み（上の 11/3 の節）

## 📦 2026-11-06 退避②（SESSION_HANDOFF の 10/14 の節・元の文のまま。11/3 の F1GF の確認は自動で済んだ）
## 🧪 2026-10-14（手元）: J-Quants をスタンダード（月3,300円・2016-10〜）に → F1 を昔の時代で1回→ 10/18 に F1GF を登録。全文は `SESSION_ARCHIVE.md`【2026-10-24 退避】（`_jq_fins_cache` の窓が毎月ずれる件・手元の置き場も）。個別株の数字の確かめ方＝`OPERATIONS.md`「個別株の数字の確かめ方」（10/24）
- 寄り付きの記録（H1〜H6）の本検定＝6つとも ✕ で区切り（10/24・全文は `SESSION_ARCHIVE.md`【2026-10-27 退避③】）
- ⚠️ **10/23 12:47 の予約 `jp-open-final-2026-10-23` は走っていなかった**＝PowerShell の実行の確認待ちのまま 10/24 11:24 に打ち切り（一覧の状態は「成功」に見える）。手元の予約は無人だと PowerShell の確認で止まる（10/24 の J9 の回も 11:25 から止まったまま）＝11/3 の F1GF の確認も同じになる見込み・許可の設定はオーナー判断

## 📦 2026-11-06 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/5 の1行・元の文のまま）
- **11/5（木）**：一覧＝`hot`（11/4）の20銘柄・前日終値と始値は Yahoo と36銘柄（上場来高値の16も）とも一致・**8:59 の板が20銘柄そろった→記録20件**（08:59:18 と :33 の両方に写った4銘柄は :33・S高 S安なし＝J46 も20件・9:30 の値は2枚に写った銘柄は早い方）。⚠️ **Yahoo の 1306 の前日終値 414.0 がほかの TOPIX 連動の投信と合わない**（11/4 は 1348・1475 が約 −0.9% なのに 1306 だけ +0.24%・1306 の5分足の 15:20 は 409.0）→ **全体の窓は 1348・1475・2557 の中央値 +1.71%**（1306 のままだと +0.99%＝A が1つから5つに増える）・1321 +0.66%。8:59 の仮置き「0〜+0.9%」（CME の日経先物 +0.86%）より上に外れた＝半導体が売られて日経より TOPIX が強い朝。**8:59 の気配は今日も寄りで縮んだ**（縮んだ12・広がった8）：**栗田工業 −9.7→0.0%**（寄り前の注文はふだんの1日の 43%）・住友電工 −9.2→−2.6%・CKD −8.6→−2.3%・三菱重工 −3.9→−0.3%・IHI +4.8→+2.1%＝8:59 に「A の見込み」と伝えた IHI は全体比 +0.38% で外れ、「B の見込み」の日本酸素も +2.75→+1.10% で B にならなかった（残ったのは丸紅だけ）。逆に広がったのはフェローテック −5.5→−7.2%・SBI新生 +1.1→+2.5% など。目印（寄り値で確定）＝**B 0・A 1（丸紅 全体比 +3.46%）・C 3（栗田・三井化学・ヤマト）**＝4銘柄。寄り→9:30（費用前）＝目印4 平均 +1.60%（ヤマト +6.1%・三井化学 −2.1%）／ほか16 +0.24%＝1日だけ・判定は J17F。上場来高値の16銘柄は事例帳へ

## 📦 2026-11-05 退避③（SESSION_HANDOFF の 10/27 と 10/24 の節・元の文のまま）
## 🏔️ 2026-10-27（クラウド）: 上場来高値の「形」J48 を登録 → Actions で1回＝**6つとも ✕**（オーナー「上場来高値更新の銘柄をチャート分析して、どんな形状が高値を更新し続けるのか、財務状況はどうなのかを調査して、銘柄を選別できるように研究してください」）
- **J48＝6つとも ✕**（形では平均は分かれない・`highs-shape-lab.md`）。詳細と読むだけの表（急騰型は罠 40〜47%）は `SESSION_ARCHIVE.md`【2026-10-28 退避②】
- 🔧 10/28（クラウド）: `research_map.py` の J48F の文言を分数なしに直した（「0/100件」→「0件・100件そろったら」＝`check_plain_japanese.py` の分数の表記で `tests/test_research_map.py` が落ちていた）。**手元は auto_pull で取り込んでから編集**（手元の古い版を `mw sync` すると戻る）
- ✅ TDnet の開示の蓄積（`tdnet-events.yml`・`highs-tdnet.csv`）を始めた・**J47 は手元の番**（11/1 の取り直しのあと・`research/J47_RUN_PROMPT.md`・11/2 朝に知らせの予約）。詳細は【2026-10-28 退避②】
- 今日の20銘柄（10/26 の一覧）の形・材料・財務・10/27 の値動き＝事例帳（`memory/05_highs_casebook.md`）。**オービックが 10/27 15:30 に上方修正・増配**＝10/28 の反応が「上方修正のあとの高値」の1件目
## 🚨 2026-10-24（クラウド）: Gemini の前払いクレジット切れ（10/20 夜〜10/24 午前）＝✅ 10/24 にクレジットが戻り、敗因・勝因の74件もやり直し済み。全文は `SESSION_ARCHIVE.md`【2026-10-27 退避②】
- 残り：後継のモデル（3.8 Flash・3.5 Flash-Lite＝2.5 の2.5〜6倍の値段）を入れるかはオーナー判断待ち。見張り番 §⑯ が YouTube 要約・政治発言の翻訳の止まりを毎朝見る

## 📦 2026-11-05 退避②（SESSION_HANDOFF の 10/20 と 10/17 の節・元の文のまま）
## 🧪 2026-10-20（手元）: YouTube の手法（九条・浅見・リオン全10）＝**どれも ✕ で区切り済み**。全文は `SESSION_ARCHIVE.md`【2026-10-24 退避】（KJ・KJG・AS・RH・RV の数字・まとめの置き場・字幕が取れない時の道）
- 動画を Gemini に見せる道具に、1本だけ見る・内容のまとめ・ログに出す指定を足した（10/24・`yt_method_notes.py --channel - --ids <ID> --kind summary --echo`・invest-ai-info/marketwatch-ai#330）。学んだことの控え＝`memory/06_video_book_notes.md`
## 🛠️ 2026-10-17 研究日誌の予約が朝に止まる件＝✅ 10/18 朝 #127 公開まで進んだ（出力の上限 64,000・表は道具で差し込む）。全文は `SESSION_ARCHIVE.md`【2026-10-18 退避③】

## 📦 2026-11-05 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/4 の1行・元の文のまま）
- **11/4（水）**：一覧＝`hot`（11/2・11/3 は休場）の20銘柄・前日終値と始値は Yahoo と36銘柄（上場来高値の16も）とも一致・**8:59 の板が20銘柄そろった→記録20件**（08:59:19 と :33 の両方に写った4銘柄は :33 を使った・S高 S安の気配なし＝J46 も20件・9:30 の値は2枚に写った銘柄は早い方）。全体の窓＝**1306 +0.41%**（1321 −0.15%）＝8:59 の仮置き「−0.5〜+0.3%」（CME の日経先物と S&P 先物から置いた）より上に外れた。**8:59 の気配は今日も寄りで縮んだ**（縮んだ16・広がった4）：パナソニック +4.4→+0.8%・大東建託 +2.1→0.0%＝**8:59 で「ほぼ確実な B」と伝えた2つがどちらも B にならなかった**・アルプス +7.0→+2.1%・住友商事 +6.1→+2.4%・大塚商会 −5.2→−1.5%・ジーエヌアイ −7.1→−4.0%。逆に広がったのは SBI新生銀行 −0.3→+1.3%（全体比 +0.84%＝目印にならず）など。目印（寄り値で確定）＝**B 0・A 4（住友商事・アルプス・住友化学〔C と重なる〕・マキタ）・C 2（中国電力・住友化学）**＝5銘柄。コカ・コーラBJH（B候補）は全体比 +0.94% でぎりぎり B にならず。8:59 の「ほぼ確実な A」4つは4つとも残った。寄り→9:30（費用前）＝目印5 平均 −1.33%（住友商事 −2.6%・中国電力 −1.8%）／ほか15 +0.02%＝1日だけ・判定は J17F。上場来高値の16銘柄は事例帳へ（宝HD が B で寄りから +5.7%＝研究の向きと逆の1件）

## 📦 2026-11-04 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 11/2 の1行・元の文のまま）
- **11/2（月）**：一覧＝`hot`（10/30）の20銘柄・始値は Yahoo と40銘柄（上場来高値の20も）とも一致・**8:59 の板が20銘柄そろった→記録20件**（08:59:17 と :30 の両方に写った4銘柄は :30 を使った）。全体の窓＝**1306 −0.55%**（1321 −0.84%・8:59 の仮置き「0〜−0.9%」の中）。**8:59 の気配は今日も寄りで縮んだ**（縮んだ15・広がった4・同じ1）：**ミスミは S高の気配 +17.8%（10/30 15:00 決算と上方修正）から +1.8% で寄った**・住友重機 +2.0→−1.8%・クラフティア −2.6→0.0%（薄い板）。逆に寄りで広がって目印になったのはオリエンタルランド −0.2→+1.0%（B）・トライアル +0.1→+1.0%（A）。目印（寄り値で確定）＝**B 2（コナミ・オリエンタルランド）・A 5（関電工〔C と重なる〕・きんでん・村田・ミスミ・トライアル）・C 1**＝7銘柄。8:59 の「ほぼ確実な A・B」6つのうち残ったのは4（住友重機・中部電力が外れた）。寄り→9:30（費用前）＝目印7 平均 +0.38%（きんでん +1.9%・コナミ −1.6%）／ほか13 +0.36%＝1日だけ・判定は J17F。10/30 に決算で −15% 前後下げたジーエヌアイは −3.2% で寄って 9:30 +5.8%・Synspective は −4.4% で寄って −3.2%（理由は確かめられず）。上場来高値の20銘柄は事例帳へ

## 📦 2026-11-03 退避（SESSION_HANDOFF「🏔️ 2026-10-26（クラウド）」節と「🏔️ 2026-10-28（クラウド）」節の J50 の1行・元の文のまま。J47・J50 は 11/3 に run 済み）

## 🏔️ 2026-10-26（クラウド）: 上場来高値のその後を追う＋財務で分ける J47 を登録（オーナー「上場来高値の銘柄は今後伸び続ける可能性があると思うので、その後を追っていってください。財務状況やニュースなどでどんな銘柄が上がって、どの銘柄が罠になるのかを調査してください」）
- **追跡（済み・Actions が毎日）**：J44 の台帳に 20・60・120取引日あとの TOPIX（1306）と比べた差（±5／±10／±15％で続伸・だまし）といちばん深い下げを足した（`highs_ledger.py`・`PILLAR_PREREG.md`「J44」の追記）。最初に埋まるのは 20取引日あと 11/6・60取引日 2027-01-07・120取引日 2027-04-07（10/8 のケース）
- **J47（登録済み・手元の番）**：上場来高値の60営業日後を、その日より前の開示だけで Q1 上方修正／Q2 増益率／Q3 赤字／Q4 決算の直後 に分けて比べる（J-Quants の10年分・P1 2017-01〜2021-06／P2 2021-07〜2026-07・両方で予想の向き＝✅）。🆕 10/26 手元で道具（`research/highs_fund_lab.py`・テスト13本）を作り check 済み（数は RESEARCH_LABS の J47 の行）。**11/1 の取り直しのあと `fetch`→`check`→`run` 1回**（オーナー了承 10/26＝補足の読み方のまま・貼る指示文＝`research/J47_RUN_PROMPT.md`）。要約 `highs-fund-lab.json` は結果のあと手元の SYNC_FILES・`research-lists.yml`・`verified_list.SOURCES` に足す

（10/28 の節から）
- 🆕 10/28 手元：**J50 の道具と check 済み**（`research/highs_value_lab.py`・テスト11本・損益なし）＝押し目 P1 872・P2 978、V3 は両期間とも保留の見込み（23／5・25／6）。**run は J47 の run（11/1 の取り直しのあと）の直後に1回**→ `highs-value-lab.json` を SYNC_FILES に足して mw sync（数は RESEARCH_LABS の J50 の行）

## 📦 2026-11-02 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/30 の1行・元の文のまま）
- **10/30（金）**：一覧＝`hot`（10/29）の20銘柄・始値は Yahoo と27銘柄（上場来高値の7も）とも一致・**8:59 の板が20銘柄そろった→記録20件**。全体の窓＝**1306 −0.24%**（1321 −1.19%＝今日も割れた・8:59 の仮置き「0〜−0.9%」の中）。**8:59 の気配は寄りで縮んだ**（縮んだ10・広がった5・同じ5）：**+6% の気配が寄りでほぼ 0 に消えた2銘柄**＝豊田合成 +6.2→+0.1%・小糸 +6.4→−0.2%（寄り前の注文はふだんの1日の 15%・12%）。豊田合成は 9:30 までに +5.6%＝気配の値段まで戻った。逆に寄りで広がって目印になったのは Synspective +0.4→+2.3%（B）・ツルハ +0.7→+1.6%（A）。目印（寄り値で確定）＝**B 1（Synspective）・A 2（ツルハ・日立）・C 12**（10倍以上はマクドナルド・伊勢化学・カカクコム）＝15銘柄。8:59 の「ほぼ確実な A」3つのうち残ったのは日立だけ。寄り→9:30（費用前）＝目印15 平均 +1.20%（A・B の3つ +1.32%・マクドナルド +4.8%・MARUWA −3.6%）／ほか5 +1.46%（1306 は +0.10%＝寄りのあと20銘柄そろって全体より強かった）＝1日だけ・判定は J17F。上場来高値の7銘柄は事例帳へ

## 📦 2026-10-30 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/29 の1行・元の文のまま）
- **10/29（木）**：一覧＝`hot`（10/28）の20銘柄・始値は Yahoo と40銘柄とも一致・**8:59 の板が20銘柄そろった→記録20件**。全体の窓＝**1306 −0.02%**（1321 +0.66%）。⚠️ 8:59 に CME の日経先物から TOPIX を +0.4% と仮置きしたのは外れた＝**仮置きは「0〜日経先物の窓」の幅で示す**。**8:59 の気配は寄りで大きく縮んだ**（縮んだ14・広がった4・同じ2：日本特殊陶業 +3.5→+0.7%・キヤノン +1.5→−0.2%・小糸 −5.3→−2.5%）。逆に**ほぼ 0 の気配から高く寄った2銘柄が目印になった**（インフロニア −0.03→+2.17%・MARUWA 0.00→+1.85%＝寄り前の注文がふだんの売買代金の 48%・34%＝読むだけ）。目印（寄り値で確定）＝**B 2（キオクシア・MARUWA）・A 3（データセクション〔C と重なる〕・インフロニア・ヒューリック〔全体比 +1.06%＝ぎりぎり〕）・C 2（データセクション・さくら）**＝6銘柄。8:59 の仮の A・B 7のうち寄り値で残ったのは3。寄り→9:30（費用前）＝目印6 平均 −0.75%（キオクシア +3.4%・データセクション −5.8%）／ほか14 −0.82%＝1日だけ・判定は J17F。⚠️ さくら（C・前日 +17%）は jp-highs の取得漏れ（約70銘柄）で朝のメールの一覧に無かった→直す提案タスクを出した。神戸物産は寄り前の注文がふだんの1日の 159%（開示なし）。上場来高値の20銘柄は事例帳へ（安く寄った10銘柄がそろってさらに下げた）

## 📦 2026-10-29 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/28 の1行・元の文のまま）
- **10/28（水）**：一覧＝`hot`（10/27）の20銘柄・始値は Yahoo と40銘柄（上場来高値の20も）とも一致。⚠️ **8:59 の板は前半8銘柄だけ**（後半12は 9:00:07〜9:00:21＝寄ったあと／特別気配）→ **記録は8件**。全体の窓＝**1306 +0.69%**（1321 +1.52%）。**8:59 の気配は今日は寄りで縮まなかった**（縮んだ2・広がった3〔山崎製パン −3.7→−5.0%〕・同じ2〔MARUWA は S高の 54,000 で寄った〕）。9:00 過ぎの特別気配は寄りでさらに同じ向きへ（イビデン +1.7→+4.7%・キヤノン −1.4→−4.9%）＝寄り値の目安にならない。目印（寄り値で確定）＝**A 5・B 2（イビデン・アンリツ）・C 1（データセクション＝8:59 では B 候補→寄りで窓が縮んで外れた）**。寄り→9:30＝目印8 平均 +1.14%（データセクション +8.6% を除くと +0.08%）／ほか12 +0.37%＝1日だけ・判定は J17F。オービック（10/27 引け後に上方修正・増配）＝窓 −0.5% で寄り・9:30 +2.5%・場中 6,094 で上場来高値を更新。上場来高値の20銘柄は事例帳へ

## 📦 2026-10-28 退避②（SESSION_HANDOFF「🏔️ 2026-10-27（クラウド）」節の済んだ4行・元の文のまま。J48F の行は前向きの一覧の表に残っている）
- **J48**（`PILLAR_PREREG.md`「J48」・テクニカルの区切りの例外・invest-ai-info/marketwatch-ai#344・`highs-shape-lab.md`）：記録上の最高値（売買代金1億円以上・60本あけ・E1 3,760／E2 4,356／E3 3,046件）を次の日の寄りで買い60本持った「同じ日の全銘柄の平均と比べた差」。**じわじわ・25日線 +20%以上・その日 +10%以上・引けの強さ・1年以上ぶりの更新＝✕ 見えない**／**上場1年未満＝✕ 逆向き**（E1 で +8.7%。中央値は E2・E3 で低い＝大当たりが平均を押し上げる形・生き残りのゆがみが一番強い所）。じわじわは E3 だけ +3.0%（2つの時代は見えない）（check・補足は RESEARCH_LABS の J48 の行）
- **読むだけ（判定しない・3つの時代とも同じ向き）**：急騰型（25日線 +20%以上・その日 +10%以上）は**平均はほぼ同じでも、罠（全体比 −10%以下）が 40〜47%（ふつうは 17〜25%）・60本の間のいちばん深い下げの中央値が −17〜−24%（ふつうは −7〜−12%）**＝当たれば大きいが、損切りを置く取引では不利になりやすい（売買代金3倍以上・値幅が広がっている株も罠 31〜35%）。上場来高値の株全体は60本で平均 +0.6〜+1.7%・中央値 −0.1〜−1.9%（全体とほぼ同じ）・60本の間に再び記録を更新したのは 89〜93%
- ✅ **残りの2つも進めた（オーナー「残りも二つとも進めてください」）**：①**TDnet の開示の蓄積**＝`tdnet-events.yml`（高値・安値の更新のあと）が開示一覧を毎日ため、種類（決算・業績修正・自社株買い・M&A・提携・増配・大株主・株主総会など）を付け、業績修正と差異は PDF の表から向き（10/27 の試し：約1か月 5,736件・種類つき 2,335件・修正の向きは約9割で読めた）。台帳のケースに 15:30 までの30暦日の種類を付ける（`highs-tdnet.csv`・読むだけ・`PILLAR_PREREG.md`「J44」の 10/27 の追記）。TDnet は約1か月しか残らない＝止まると取りこぼす（見張り番あり）②**J47** は手元の番のまま（11/1 の取り直しのあと・`research/J47_RUN_PROMPT.md`）。受け口＝`verified_list.SOURCES` と `research-lists.yml` に `highs-fund-lab.json` を先に登録。11/2 朝にこのセッションへ知らせの予約
- ✅ **J48F を登録（オーナー「登録して進めてください」）**：急騰型（25日線 +20%以上かその日 +10%以上）とふつうの形の、F1 罠（台帳の `ex60` ≦ −10%）の割合・F2 いちばん深い下げ（`min60`）の中央値の差を J44 の台帳の 10/8 以降のケースだけで（週1・台帳を読むだけ）。急騰型の60取引日あとが100件そろった週に1回だけ判定（10/27 時点 急騰型18・ふつう39）。判定の前は件数だけ

## 📦 2026-10-28 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/27 の1行・元の文のまま）
- **10/27（火）**：8:59 の板は入れ替える前の一覧（10/23 の上位20）、市況は入れ替えた一覧（10/26 の上位20）で 9:39〜9:41＝登録どおりの 9:30 が無い → **オーナー「1でお願いします」**＝旧20銘柄を始値＝Yahoo の日足・9:30＝Yahoo の5分足の 9:25 の足の終値で代えて20件足した（`PILLAR_PREREG.md` J46 の 10/27 追記＝値を見たあとで決めたと明記）。⚠️ **Yahoo の5分足は約16分遅れ**＝9:45 に取った値は 9:25 の足が途中で18銘柄が確定値と違った（オーナーへの1回目の答えの寄り→9:30 は途中の値だった→訂正済み）＝**9:50 より後に取る**。全体の窓＝**1306 +0.72%**（1321 +1.54%）・1306 の寄り→9:30 −0.26%。8:59→寄り：オービック −14.0%→−4.2%・三菱地所 −10.0%→−3.8%（2社とも TDnet に開示なし）・ダイフク −3.4%→+0.8%・三井不 +1.1%→−2.0%・積水 +0.6%→−1.2%（不動産は寄りの直前に崩れた）。新しい一覧の目印（寄り値で確定）＝**B 2（データセクション・三井海洋開発〔全体比 +1.13%＝ぎりぎり〕）・A 9**・C 0。寄り→9:30（費用前）＝目印の11銘柄 平均 −0.08%／ほか9銘柄 −0.03%＝1日だけ・判定は J17F。上場来高値20銘柄は事例帳へ（安く寄った4銘柄がそろって戻した）

## 📦 2026-10-27 退避④（SESSION_HANDOFF「🏔️ 2026-10-26」節の済んだ2行・元の文のまま）
- **読むだけ（台帳 10/8〜10/23・上場来の5日後174件）**：だましが多かったのは上場から1年未満（6件中5件）・25日線 +20％以上（48％）・その日 +10％以上（平均 −4.4％）＝事例帳の目安と同じ向き。財務で分けた数は無い（赤字の印は25件だけ）
- **次の候補（オーナーの返事待ち）**：TDnet の開示一覧（買収・提携・自社株買い・業績修正などの見出し）を Actions で毎日ためて、台帳のケースに「その前30日の開示」を付ける（クラウドからは届かない＝Actions の probe から）

## 📦 2026-10-27 退避③（SESSION_HANDOFF「🧪 2026-10-14（手元）」節の済んだ1行・元の文のまま）
- **寄り付きの記録（H1〜H6）の本検定＝6つとも ✕**（10/24 13:21 手元で1回・`jp_open_analysis.py`・78営業日／3,432行・2026-06-29〜10-23・BH-FDR α=0.1 で通過0・q 0.90〜0.96）。予想と同じ向きの H1 −0.22%・H6 +0.24% も幅がゼロをまたぐ／H2・H3 は予想と逆向き／H4・H5 はほぼ0。前向きに持ち込む目印なし＝区切り（記録そのものは J46 のために毎朝続く）。記録＝`research/jp-open-final.md`（手元専用・送らない）・`RESEARCH_LABS.md` に1行

## 📦 2026-10-27 退避②（SESSION_HANDOFF の済んだ1節＝10/24 Gemini のクレジット切れ・見出しも元のまま）
## 🚨 2026-10-24（クラウド）: Gemini の前払いクレジット切れ＝AI の欄が 10/20 夜から全部空（ワークフローは全部 success）
- **原因**：AI Studio の前払いクレジットが **10/20 19:30〜21:45 JST の間に尽きた**。API は全部 `429 Your prepayment credits are depleted`。各スクリプトは失敗を握り潰すので誰も気づかなかった。🙋 **補充はオーナーの番**（https://ai.studio/projects ・コードでは直せない）
- **止まったもの（最後の成功 → 最初の失敗）**：YouTube 要約（10/20 16:15 → 10/21 14:31・10/23 にライブ「合計 0 本」）／4H シグナルの AI 解説（10/20 15:28 → 22:44・以後 87本すべて空・うち14本は解説なしでメール）／敗因・勝因分析（50件・24件が「AI 分析失敗」のまま＝決着の瞬間に1回だけ分析する作り → 下の「やり直し」で直す）／政治発言の日本語化と一言コメント（10/20 16:44 → 10/21 02:21・18件が英語のまま・HIGH 3件）／index の AI 判断カード4枚とニュースの AI コメント（10/20 19:32 → 21:44）。まだ走っていないもの＝週次戦略 10/25・月次カレンダー 10/25・週次振り返り 10/26・月次レポート 11/1（どれも AI 欄を外す／決まった文に落ちるだけで止まらない）
- **見張り番 §⑯**（`check_automation_health.py`・テスト `tests/test_health_gemini_output.py` 12件）：YouTube 要約の最新 `generated_at` が37時間より古い・0件（実測の最大の空き31.6時間＋5）／政治発言の直近2回の取り込みがどちらも1件も訳されていない（5か月442件で誤検知0）。両方なら「Gemini API そのもの」と書く。補充して直るまで毎朝 Issue が立つ
- **敗因・勝因分析のやり直し**（10/24 クラウド）：`evaluate_signal_outcomes.py --retry-failed-ai`＋手動のワークフロー `retry-ai-analysis.yml`（`{"error"}` の欄だけ・古い順に上限200件・直せた分だけ差し替えて `retried_at` を残す・続けて5件失敗で打ち切り・1件も直らなければ赤で何も書かない・`dry_run` で数えるだけ）。テスト `tests/test_retry_failed_ai.py` 12件。✅ **10/24 午前にクレジットが戻った**（11:27 の YouTube 要約に `generated_at` が付いた）→ 11:38 に1回回して **74件（敗因50・勝因24）すべて差し替え・残りの失敗0件**（06daf26）。track-record の「未分類」3か所→0・件数の見出し（勝因2184・SL 2981）は変わらず。カテゴリに「A / B」と複数を並べる答えは前からのくせ（月10〜23%）で、今回は勝因が24件中9件
- **提供終了のモデルを外した**：`gemini-2.0-flash`・`-lite`（2026-06-01 終了）を10ファイル16か所から外した（同じ段の 2.5 に置き換え・重複は消す）＝6/1 から実際に使っていたのは 2.5 なので**2.5 が通る間は動きは同じ**（lite が失敗したときに 2.5-flash へ落ちる段が戻るだけ＝元は 2.0-flash が担っていた段）。戻さないテスト `tests/test_gemini_retired_models.py`。後継（3.8 Flash・3.5 Flash-Lite）は 2.5 の2.5〜6倍の値段のため**まだ入れていない**（オーナー判断待ち）

## 📦 2026-10-27 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/26 の1行・元の文のまま）
- **10/26（月）**：「出来高急増」＝`jp-rankings.json` の `hot`（10/23）の20銘柄と同じ（前日終値も一致）・始値は Yahoo の日足と20銘柄とも一致。全体の窓＝**1306 −0.02%**（1321 −0.57%）。**8:59 の気配は今日も寄りで大きく縮んだ**（SHIFT +7.1%→+2.6%・野村マイクロ −7.9%→−1.7%・ローム −3.5%→−0.3%・三菱地所 +3.0%→+0.7%・積水ハウス +2.6%→+0.8%・住友不 +2.0%→+0.2%）。向きが変わったのはソニーG（−0.5%→+0.3%）・SMC（+1.4%→−0.1%）・オービック（0.0%→+0.6%）。目印＝寄り値で **A 2（SHIFT 全体比 +2.62%・三井不 +1.32%）**・B 0（候補のデータセクション〔前日 +24.4%〕・メルカリ〔+7.3%〕はどちらも安く寄った）・C 0。8:59 の気配では A の候補だった三菱地所・積水・住友不・SMC は寄りでしぼんで外れた。寄り→9:30（費用前）＝SHIFT −2.5%・三井不 −0.6%（A の2銘柄の平均 −1.58%）・ほかの18銘柄 +0.93%（10銘柄が上げ）＝1日だけ・判定は J17F。問い2の形（読むだけ）：上が空いた野村マイクロ −1.6%（下へ）／下が空いた積水ハウス +0.03%・SWCC +3.4%（上へ）＝3つとも空いた向きと逆。J46 は2日目（板の時刻 08:59:01〜08:59:52）。2枚に写った銘柄は、板は遅い方・9:30 の値は 9:30 に近い方（早い方）。上場来高値の20銘柄は事例帳（`memory/05_highs_casebook.md`）へ

## 📦 2026-10-26 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/23 の1行と、済んだ 10/23 のオーナー依頼の1行・元の文のまま）
- **10/23（金）**：「出来高急増」＝`jp-rankings.json` の `hot`（10/22）の20銘柄と同じ（前日終値も一致）・始値は Yahoo の日足と20銘柄とも一致。前の夜の米国＝SOX −6.7%・ナスダック100先物 −3.1%。全体の窓＝**1306 −0.67%**（1321 −1.98%＝今日も TOPIX と日経が割れた）。**8:59 の気配は寄りで大きく動いた**（東洋水産 +12.5%→+2.7%・太陽誘電 −12.4%→−6.9%・ジャパンエンジン −7.5%→−3.7%・FFRI −6.6%→−3.0%・GMO-PG −3.4%→+0.4%）。逆に寄りで広がった・向きが変わったのは東京応化（−0.5%→−3.9%）・スギ（−0.6%→+2.1%）・ベイカレント（−1.0%→+1.9%）・トレンドマイクロ（−1.4%→+1.0%）。目印＝寄り値で **B 2（SHIFT・トレンドマイクロ）・A 9**（GMO-PG は全体比 +1.01%＝ぎりぎりで A）・C 0。⚠️ **8:59 の気配では『B ではない』と伝えたトレンドマイクロが寄り値で B になった**（8:59 の気配で付けた目印は寄り値で4銘柄増えた＝スギ・ベイカレント・GMO-PG・トレンドマイクロ）。寄り→9:30（費用前）＝SHIFT −4.8%（寄り +9.0%）・A・B の11銘柄の平均 −0.62%（7銘柄が下げ）・ほかの9銘柄 −2.34%（8銘柄が下げ・安く寄った半導体と電子部品がさらに下げた）＝1日だけ・判定は J17F。問い2の形（読むだけ）：上が空いた5銘柄は5つとも下げ（FFRI −4.8%・大阪チタ −3.1%・ジャパンエンジン −2.0%・GMO-PG −1.1%・太陽誘電 −0.6%）／下が空いた3銘柄＝NEC −2.7%・東洋水産 −0.4%（下へ）・コカBJH +0.8%（上へ）。**J46 の記録は今日から**（20件・板の時刻 08:59:01〜08:59:32・2枚に写った4銘柄は遅い方）
- 🆕 **10/23 オーナー「朝来るメールのABCの意味を毎回簡単でいいので説明文を」**＝朝の指標メールの「寄りで買わない目印」の節の最初に A・B・C のかんたんな説明を毎回のせた（`jp_markers.GUIDE`・一覧が無い／古い朝も・点検表⑤が変わったら一緒に直す）

## 📦 2026-10-26 退避②（SESSION_HANDOFF の済んだ1節＝10/24 SE・見出しも元のまま）
## 🧪 2026-10-24（クラウド＋手元）: SE 損切りの線まで待って同じ向きに指値で入る（区切りの例外）＝**日足・4時間足・5分足とも ✕＝この形の問いは閉じた**
- オーナー「今までのテクニカルの検証を、まず損切りラインを確認して、そのラインに到達したときにエントリーする形にしたら」→ 確かめ「例外で1回だけ」「同じ向きに指値」「4時間足・日足・5分足」。事前登録 `PILLAR_PREREG.md`「SE」（afff631）・道具 `stop_entry_lab.py`・`stop-entry-lab.yml`（invest-ai-info/marketwatch-ai#337）
- **結果（10/24・1回）**：日足 20,040回 −0.053R〔−0.107〜+0.001〕＝差なし（偽薬 −0.042・p 0.19）／4時間足 14,871回 −0.058R〔−0.103〜−0.013〕＝費用後マイナス（偽薬 −0.072・p 0.14）。約定は合図の57%（でたらめな値動きで先に −1.5ATR に届く割合 2÷3.5 と同じ）・利確41%（つり合う43〜44%）・100合図あたり 日足 −3.0R（成行 −2.0R）／4時間足 −3.3R（成行 −3.6R）・売りが悪い（約 −0.10R）・入口60のうちプラスは日足2・4時間足1（読むだけ）＝**損切りの線まで押したことに、戻りの力は無い**。検証済みリストへ（`verified_list.SOURCES`）
- ✅ **5分足（10/24 手元・1回）も ✕**（M5 の入口32・8ペア・実スプレッド・`research/loop/se_lab.py`・テスト `test_se_lab.py` 8本＝日足の見本 `se_trade` と素直な計算の両方と一致）：合図 2,444,041 → 窓の決まり（NY17時の切り替わり・週末・末尾）で外して 1,831,145 → 約定 1,104,042（60%）。**−0.267R〔−0.328〜−0.206〕＝費用後マイナス**（偽薬 −0.265・p 0.064・前半 −0.240／後半 −0.293）。費用前 −0.007R・費用÷1R 0.26・利確30%（つり合う43%）。100合図あたり −16.1R（成行 −26.6R）＝約定しない4割を0と数える分だけ浅いだけで、1回あたりは成行（−0.266）と同じ。記録 `se-m5-lab.json`（送った）・試行台帳に SE-M5 を1行
- **3つの足とも有効なし＝損切りの線まで待って入っても、これまでの入口は費用に勝てない。この形の問いはここで閉じる**（検証済みリストに3行＝1d・4h・5m）

<!-- SESSION_HANDOFF スリム化（2026-10-24）で退避 -->

## 📦 2026-10-24 退避（SESSION_HANDOFF の完了した節＝10/20 YouTube の手法・10/18 予約の置き去り・10/14 F1、10/10 の F2・F3・OK の行、朝の板の 10/22 と J46R の詳細・元の文のまま）

## 🧪 2026-10-20（手元）: YouTube の手法（九条・浅見・リオン全10）（区切りの例外）＝**どれも ✕**
- **KJ 九条式**：15分足 −0.074R〔−0.133〜−0.015〕・1時間足 +0.016R〔0またぎ〕。まとめ `research/kujo/kujo-notes.md`・`PILLAR_PREREG.md`「KJ」（81ee232）
- **KJG 九条式を金で**（オーナー「MT4で金の先物の検証できませんか」→ MT4 の GOLD_USD は足が1〜2年・スプレッド記録なしで不可 → Dukascopy の XAUUSD 1分足・5年に短縮）：15分足 393回 +0.017R〔−0.134〜+0.168〕・偽薬 p 0.24＝0と区別できない／1時間足 102回＝検定不能。金のスプレッド中央値 0.40ドル（BigBoss の控え 0.24）。取得＝根の `gold_bars.py`＋Actions `gold-bars-fetch.yml`（16台で約35分・手元は1分に約16件しか取れない）・`PILLAR_PREREG.md`「KJG」（b0437e6＋追記 d661306）
- **AS 浅見式**（@zeropuro-asami66・長い動画42本中36本の字幕）：移動平均の束の縮み→トレンドラインの実体抜け（5分足・8ペア）＝AS-A −0.056R〔−0.115〜+0.003〕・AS-B −0.034R〔0またぎ〕。費用前 +0.04〜0.07R・費用 約0.1R・偽薬（−0.41R）よりは良い。まとめ `research/asami/asami-notes.md`・`PILLAR_PREREG.md`「AS」（461cf18）。字幕を取れていない6本（YouTube の止め5本・字幕なし1本）が残り
- **RH リオン式**（@fxism-rion・FXism 所属・動画43本全部）：看板の「高値付近からのショート」＝1時間足の目立つ高値（前12本・後ろ6本）を0.5×ATR 以内だけ超えて12本以内に終値で戻されたら売る（安値は鏡）・損切り掃いた先＋0.2×ATR・利確1R・為替8ペア＋金＝**RH-A 8,483回 −0.173R〔−0.199〜−0.147〕・RH-B（東京時間）1,654回 −0.175R＝どちらも費用後マイナス**。費用前 −0.004R／−0.014R＝**抜けそこないの向きに情報なし**・1回の費用 約0.17R（損切りが 1時間足 ATR の約0.57倍と狭い）。売り（看板）も金も同じ。まとめ `research/rion/rion-notes.md`・`PILLAR_PREREG.md`「RH」（238dd7f＋追記 791b1cc＝check の件数で RH-B の向きの絞りを外した・目立つ高値を超える時は1時間足ミドルが約9割上向き＝看板は逆張り）
- **RV リオン式の残り9つ＋通貨ごとの期待値**（オーナー「この動画で紹介しているすべての手法を試して、通貨ごとに期待値を分けて」）＝1時間足ミドルの抜けと戻り・リバースタッチ・ヒゲハント・トレンドフォローフィニッシュ・安値切り上げ・75SMA・ソーサー・フラッグ（4時間足ミドル）・ダブルトップ＝**9つとも費用後マイナス（−0.08〜−0.22R）・通貨ごとの81マスも残った0**（最良 RV7 ポンド円 +0.010R・181回・0と区別できない）。費用前はどれもほぼ0。刻む出口は勝率 51〜56% に上がるが平均は悪化。表 `research/rion/rv-result.md`・`PILLAR_PREREG.md`「RV」（bbcec30＋追記 2f2f14d＝入る前の損切りの確かめを出る側の値に直して数え直し）
- **字幕が取れない時の道**：手元の回線は YouTube の字幕取得を止められた（43本とも IpBlocked・ブラウザからも 429）→ 根の `yt_method_notes.py`＋Actions `yt-method-notes.yml`（手動・4台・artifact 1日）で **Gemini 2.5 Flash に動画そのものを見せてメモ**（画面の移動平均の設定まで読める・43本で約2.8ドル・約15分）。取り込みは `python yt_method_notes.py pull <run_id> <保存先>`
- `mw sync --dry-run` が引数を捨てて本当に送っていた → `mw.py` の `cmd_sync` で引数を渡すように直した

## 🔧 2026-10-18（クラウド）: 予約の成果が作業ブランチに置き去り＋見張り番の死角3つ（オーナー「今週の作業をまとめて」→「順番に解決していってください」）

- **原因（確定）**：予約のセッションは作業ブランチ `claude/...` で始まり、エージェントがそこへ push すると**実行は成功・成果は main に届かない**。ブリーフィングは 10/14〜10/18 に6回（`claude/beautiful-johnson-*`）、研究日誌は 10/12 の #124（`claude/relaxed-galileo-5dcczh`）＝10/12 は出力の上限ではなかった（翌日に別の題材が同じ #124 で出て、ADX の回は 10/14 に #125 で出直した＝記事の欠けはない）
- 🙋 **オーナーの番（予約の指示は API で作られていて、エージェントからは書き換えられない）**：①**fundamental-briefing**（https://claude.ai/code/routines/trig_01M7uY1H8uR6tEwF1CJ7jXzV ）の【コミット】の段を `git push origin HEAD:main`＋「作業ブランチへは push しない」＋「最後に `git log -1 origin/main -- fundamental-context.json` で入ったか確かめる」に貼り替える（文面は PR の本文）②念のため **signal-lab-daily**（PUSH-MAIN は書いてあるが 10/12 に外れた）と **news-daily-auto**（素の `git push origin main`）にも同じ一文を足す
- **見張り番（`check_automation_health.py`・テスト `tests/test_health_series_watch.py` 20件）**：②b ブリーフィングを「直近26時間に2回」で見る（旧の鮮度15時間は朝の回だけで緑だった・過去1週間で試すと 10/15 から毎日鳴る）／**⑮ 作業ブランチへの置き去り**＝`claude/...` にだけある routine の題名のコミット（PR の付いたブランチは除く）を原因の名前で鳴らす／② 研究日誌は**いちばん新しい guide-signal-lab-NNN.html が足された日時**で見る（旧 `drafts/REVIEW.md` は日誌が毎回は書かず・直下の `REVIEW.md` に書く日もあり・新刊ウォッチも書き換えるので 10/16・17 の停止に緑だった）／⑤ エントリー方法の研究は**残りに総まとめ（series-index）が入っていれば「完結の手前」**＝補充を求めず、台帳が2日止まったら鳴らす
- **10/20 の確認**：①ブリーフィングは 10/20 09:03 にオーナーが貼り替え → 09:56・15:06 の回は main に入った ✅（10/19 朝・午後と 10/20 朝の3回は何も残っていない＝原因不明）②entry は 10/20 の #26 で完結し、QUEUE_LANES からは予約自身が外した（routine は 10/20 に止めた）③🚨 **研究日誌が 10/19・10/20 とも #128 を作業ブランチにだけ公開**（`claude/relaxed-galileo-4082na`・`-84ju7f`・題材は別々）＝⑮ が2日とも知らせた。2本は戻さない（オーナー決定・次の回が改めて #128）。signal-lab-daily の指示にも同じ一文を足すのがオーナーの番
- **10/18 夕 オーナー決定（続き）**：グレアムの年数＝直近10年／**F1GF グレアムの守りの前向きを登録**（毎月最初の東証の営業日・2026-11-02〜・1年後の値が出た判定日24本で1回だけ判定＝最短 2029-10ごろ・手元で月1回数えて `f1g-forward.json` を送る・見張り ②c は 12/5〜）／XC1・Q17 A1 は区切り。✅ **手元の番＝10/18 夜に済**（10/29 にクラウドから確認の予約あり）：
  - ① `GRAHAM_YEARS=10`・`graham_score` が `years_used` を返す・`mw screen` に「年」の列（`_jp_graham_now.py` を毎朝スクリーナーの前に回す＝7/2 から止まっていた）。テスト `_test_graham_years.py` 6件
  - ② `_jp_fins_monthly.py`・`fetch_summary` に5年の切りは無し（トヨタ10会計年度で確認）。ページ送りだけ足した
  - ③ `research/f1g_forward.py`（freeze／update／auto／dist）。毎朝 07:40 の `_research_trackers_daily.py` が今月の財務の取り直しのあとに組を固める（最初＝11/3 朝に 11/2 の組）。1年後の値は生の終値×調整係数（分割の偽の暴落を防ぐ）。テスト `_test_f1g_forward.py` 11件。前の月の分布の控え `research/f1g-dist-2026-10-01.json`
  - ④ `f1-early-lab.json`（`f1_early_lab.py export`）を送った ⑤ Q17 の補遺・DOCTRINE の行を区切りに ⑥ SYNC_FILES に2本（`f1g-forward.json` は 11/4 まで無くても失敗に数えない＝`SYNC_NOT_YET`）
  - **残り（11/3 以降）**：固まったのを確かめて `mw sync`／years_used と点の分布を前の月と比べる
- **押し目指値ボード**（10/15 にオーナーが作った予約 `trig_01HEHqPc5Gf4exuDj1qpHDD3`・平日 16:40 JST）：ボード（artifact BHK1Ejbkb6YXT95NPVBLvb）の `daily_orders.py` で大引けから押し目買いの指値と点数を出してメール。**リポジトリの外**・事前登録や前向きの記録には入っていない

## 🧪 2026-10-14（手元）: J-Quants をスタンダードに → F1 を昔の時代（2016-10〜2021-06）で1回

- **契約**：オーナーが J-Quants をスタンダード（月3,300円）に変更。値段・財務は **2016-10-14〜**（10年の繰り上がり）。信用残のレイクは同日から取り込み開始（信用残 2016-10〜2026-10 は取れた・日々公表と空売りは明朝 05:47 の定時が続き）
- **F1 の結果**（`PILLAR_PREREG.md`「F1」cfbc7c3＋補足 b06f2d7・`research/f1_early_lab.py`・結果 `research/f1-early-result.md`＝手元専用）：🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
- **わかったこと（大事）**：`_jq_fins_cache` は毎月1日に取り直され、ライトの窓が毎月ずれていた（一番古い開示 7月 2021-07 → いま 2021-10-01）＝**7月の数字はもう同じデータでは出ない**。7月の道具といまの道具は同じデータで小数4桁まで一致・7月の形に組み直すと A1 は完全一致（補足）。**ズールーは窓が3か月ずれるだけで +2.69〜+0.70 と動く＝もろい**
- ✅ **11/1 の財務の取り直しからスタンダードの10年分が入る件＝10/18 オーナー決定「10年分にして続けて」**：グレアムの「全部の年で黒字」「一番古い年より利益が増えた」は**直近10会計年度まで**（上限10・満たない会社は持っている年数で・`years_used` を残す）。決まりの全文は `PILLAR_PREREG.md` F1 の「決定（2026-10-18）」。これまでの数（1〜4年の形）は数え直さない。道具の直しは 10/18 夜に済（上の節）
- 置き場（手元・`_` 始まり＝送らない）：`_jq_daily_lake_early/`（1,151営業日）・`_jq_fins_early/`（4,136社＝上場をやめた会社も入る）・`_jq_fins_repro_bydate/`（2021-07〜09・組み直しは `research/f1_repro_fins.py`）

- **10/13 の持ち越し**（10/13 の節は SESSION_ARCHIVE【2026-10-14 退避】へ）：①寄り付きの記録（H1〜H6）の本検定は **10/23 に1回だけ**（`jp_open_analysis.py` に78営業日のゲートを足した・予約 `jp-open-final-2026-10-23`）②**XC1 のオメガの費用＝オーナーの MT5 ログイン待ち**（`research/fx-clock/xc1_cost_omega.py`・この業者の Python の過去のティックは買値が +0.3pips＝費用はテスターで測る）③及川デイトレ大百科の MR・MS はどちらも ✕＝本の移動平均の入り方は区切り

- **F2 為替の割安と経済の勢い＝3つとも ✕ 見えない→区切った**（`PILLAR_PREREG.md`「F2」＋追記・`fx_value_lab.py`・`fx-value-lab.md`・PR #296・#297）：8通貨を V（BIS の実質実効為替レートの5年の変化）／E（物価の前年比・失業率の12か月の変化）／VE で並べ月1回入れ替え。費用とスワップ後 V −0.13%/月（幅 −0.49〜+0.32・p 0.19）・E −0.13%（p 0.20）・VE −0.13%（p 0.11）。昔はほぼ0・最近はマイナス。V はスワップ抜きなら +0.12%＝割安な通貨は低金利でスワップに食われる。⚠️ 数えたのは 209/272 か月＝BIS の日本の政策金利が量的緩和の時期に空欄で、登録どおり外れた（判定が変わるには欠けた月が毎月 +1.9% 以上必要）。登録の約束どおり数え直さない。検証済みリストへ

- **F3 ファンダの向き×トレンド×オシレーター（4時間足・360通り）＝上位3つとも確かめで消えた→区切った**（オーナー「蓄積系は時間がかかるので、すぐに検証できる方法で」「ファンダで方向性を確認して、トレンド系とオシレーター系の全組み合わせ」・`PILLAR_PREREG.md`「F3」・`fund_combo_lab.py`・`fund-combo-lab.md`・PR #299）：為替12ペアの Dukascopy 4時間足（2004〜2026・売値と買値つき）・ファンダの向き6×相性ラボのトレンド10×オシレーター6・いまの出口＋金曜 UTC 04:00 の手じまい。合図 182,647件・費用 平均 0.044R・ファンダなしの平均 −0.04〜−0.06R＝**費用の前でほぼ0**。金利差（F1）の向きだけ損が +0.03R ほど減る（多くはスワップ）がマイナスのまま。前半後半ともプラスは4つ／360（偶然の範囲）。**ファンダの向きを足しても、テクニカルの入口は費用に勝てない**

- **OK 及川式の通貨の強弱＝2つの腕とも ✕ 費用後マイナス→区切った**（10/10 夜 手元の MT5 の5分足で1回だけ数えた・PR #301・`PILLAR_PREREG.md`「OK」・`oikawa_lab.py`・`oikawa-lab.json`）：2022-06〜2026-09・7ペアともスプレッドの単位は正常。腕A（ドル円とユーロポンドで強い方に入る）16.2万回・費用後 −0.89bp（幅 −0.91〜−0.86）・偽薬 p 0.94・**費用前 −0.02bp＝ほぼ0**・1回の費用 0.87bp・勝率 37%。腕B（豪ドルのシリーズ）7.4万回・費用後 −1.70bp・偽薬 p 0.85・費用前 −0.01bp・費用 1.69bp。前半後半・ペアごと・買い売り・15分持っても同じ＝**5分足の強弱の向きには、費用の前から先行きの力が無い**

- **10/22（木）**：「出来高急増」＝`jp-rankings.json` の `hot`（10/21）の20銘柄と同じ（前日終値も一致）・始値は Yahoo の日足と20銘柄とも一致。全体の窓＝1306 +0.14%（1321 −0.31%＝TOPIX と日経が逆向き）。**8:59 の安い気配は今日も寄りで縮んだ**（スギ −5.1%→−1.0%・パナソニック −3.1%→−1.3%・MonotaRO −3.0%→+0.1%・シスメックス −2.3%→−1.1%・東宝 −1.7%→+0.2%）。逆に寄りで広がったのはイビデン（+0.1%→+0.9%）・朝日インテック（+0.4%→+0.9%）・ソニーFG（+0.7%→+1.0%）。目印＝寄り値では A・B・C とも0（8:59 の気配では B 伊勢化学〔前の日 +7.9%・気配 +1.4%〕と A ソニーFG〔ぎりぎり〕→ 寄りで全体比 +0.6%・+0.8% にしぼんで外れた）。寄り→9:30（費用前）は伊勢化学 −1.2%・ソニーFG +1.2%・20銘柄の平均 +0.08%（11銘柄が上げ）。問い2の形（読むだけ）：上が空いた4銘柄＝東宝 +1.3%・HOYA +2.0%（上へ）／コカBJH −0.3%・パナソニック −0.2%（下へ）。⚠️ 日経（1321）で測るとソニーFG は全体比 +1.3%（A）・伊勢化学 +1.1%（B）＝**TOPIX と日経が割れた朝は、代わりの物差しで目印が変わる**。研究の「全体の窓」は全銘柄の窓の中央値（J15）＝TOPIX の方が近いので、これまでどおり 1306 で付けた → **10/22 オーナー決定「トピックスに一本化」＝点検表⑤（`MY_TRADING_RULES.md`）と朝のメールの文（`jp_markers.py`）を TOPIX に直した**

- （J46 の行の後半・J46R の部分）🆕 **J46R＝RSS で約400銘柄を自動に記録する版**（同日・オーナー「指示文作ってください」）＝クラウドが `j46_rss.py`・テスト・`PILLAR_PREREG.md` J46 の追記を用意し、手元のセッション向けの指示文を渡した（Excel の RSS の表・取り込みの道具 `research/rss/_rss_capture.py`・タスクスケジューラ）。⏸️ **J46R は保留（10/22 オーナー決定＝画面の J46 だけ続ける）**：手元の PC に Excel（デスクトップ版）が無く、RSS は Excel 専用のアドイン＝Google スプレッドシートでは動かない。記録は1件も無い。残したもの＝`research/rss/_rss_capture.py`（表づくり・取り込み・変換。テスト済み）・表 `j46_rss.xlsx`（400銘柄×16項目）・タスク `MarketWatch_J46R_*`（**無効**）。項目名は説明書 2026/9/19 版で確定（特別気配の印＝`特別売気配フラグ`・`特別買気配フラグ` が「S」）。再開するなら：Excel を入れる → pywin32 → `--dry-run` → 数量の単位を板と見比べて `rss_config.json` の qty_unit → タスクを有効に → 試運転 → diag → start・`j46-rss.json` を SYNC_FILES に戻す

---

<!-- SESSION_HANDOFF スリム化（2026-10-23）で退避 -->

## 📦 2026-10-23 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/20 の1行・元の文のまま）

- **10/20（火）**：「出来高急増」＝`jp-rankings.json` の `hot`（10/19）の20銘柄と同じ（前日終値も20銘柄一致）。全体の窓＝1306 の日足 −0.21%（1321 −0.38%）。**8:59 の気配は今日も深すぎた**（三菱地所 −8.6%→寄り −0.3%・ベイカレント −7.0%→−2.1%・住友電工 −2.9%→−0.4%・SHIFT −3.7%→−2.1%）。逆に寄りで深くなったのは太陽誘電（−1.3%→−2.5%）・芝浦メカ（+0.4%→−1.0%）。目印＝C 1（SHIFT）・A 1（MARUWA・全体比 +1.04%＝ぎりぎり）・B 0（B候補の東宝は +1.0% の気配が寄り +0.1% にしぼんで外れた）。寄り→9:30（費用前）は目印の2銘柄とも下げ（SHIFT −1.4%・MARUWA −2.3%）。問い2の形（読むだけ）：ミネベア（気配の上が空き）寄り→9:30 −0.1%・MARUWA（下が空き）−2.3%。⚠️ Yahoo の**1分足**は今日の最初の足が 9:04〜9:05 で、前の日の最後の足も公式の終値と違った＝**始値の確かめは日足（`interval=1d`）で**（日足は画面と20銘柄とも一致）

---

<!-- SESSION_HANDOFF スリム化（2026-10-22）で退避 -->

## 📦 2026-10-22 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/19 の1行・元の文のまま）

- **10/19（月）**：「出来高急増」＝サイトの `jp-rankings.json` の `hot`（10/16）の20銘柄と同じ。始値は **Yahoo の chart API（`query1.finance.yahoo.com/v8/finance/chart/<code>.T`・約20分遅れ）と20銘柄とも一致**＝画面の読み違いの確かめに使える（QPS・ユニオンツールは 9:05 の足で寄った）。CME の日経先物は 8:53 に金曜比 −2.1% だったが、**実際の寄りは日経 −0.77%・TOPIX（1306）−1.03%**＝8:59 の気配も全体に深すぎた（野村総研 −10.0%→寄り −1.7%・シスメックス −7.0%→−1.2%・SHIFT −3.4%→+1.9%・ユニオンツール −9.3%→−5.9%）。寄り値と TOPIX の窓で付けた目印＝A 8・B 2（SHIFT・日油）・良品計画はぎりぎり（全体比 +0.94%）。寄り→9:30（費用前・全体を引かない）は A・B の10銘柄で平均 −0.10%（7銘柄が下げ）、ほかの10銘柄は +0.69%（8銘柄が上げ）。B の SHIFT は +2.3%＝逆向き（1日だけ・決まりは変えない）。日経は寄りのあと 9:17 に寄り値比 −1.3%

---

<!-- SESSION_HANDOFF スリム化（2026-10-20）で退避 -->

## 📦 2026-10-20 退避（SESSION_HANDOFF「📸 朝の板の答え合わせ」節の 10/14 の2行・元の文のまま）

- **10/14 の気づき（1日だけ・決まりにしない）**：①8:59 の気配が寄りで大きく縮んだのは、安い気配で**上の板が空いていた株**（クレディセゾン −5.9%→−1.0%・大塚商会 −3.8%→0.0%・トレンドマイクロ −3.4%→−0.1%・ジンズ −1.2%→+0.2%）＝10/13 の大塚・CKD と同じ形（J10b の問い1・2で数える）②「寄りで買わない」目印の5銘柄（竹内 B∩C・ローツェ C・古野電気 A・MonotaRO A・シグマ光機 C）が寄り→9:30 でそろって上げた（+0.9〜+11.5%）。前向きも途中は B（J17F +1.49%・14回）・C（J26F +0.69%・102回）が逆向き＝**判定は250営業日で1回だけ・点検表は変えない**とオーナーに伝えた ③サイバー関連の高値更新組が翌朝に崩れた（436A・GSE・FFRI）＝`memory/05_highs_casebook.md` に追記
- **10/14 朝に取り下げた提案**：「高値の連続更新の回数」を新しく登録して数える案（J45）＝10/10 の決定（テクニカルの新しい登録はしない）と食い違うため。連続更新の手がかりは台帳（J44）と事例帳で読む

---

<!-- SESSION_HANDOFF スリム化（2026-10-19）で退避 -->

## 📦 2026-10-19 退避（SESSION_HANDOFF の済んだ1節・見出しは元のまま）

## ✅ 2026-10-18（クラウド）: main で落ちていたテスト2件＝どちらもテストの誤り（直しは #312・重なった #313 は閉じた）
- **結果**：`python -m pytest -q tests/` で **1048件通過・失敗3件**（3件は任意パッケージが無いだけ）。関数・ワークフロー・データは変えていない
- ① `test_ea_tools::test_workflow_and_sync`：10/7 に `research-list.html` が `git add` の行の間に入った → 隣どうしでなく**同じ行に両方あるか**で見る
- ② `test_jp_markers::test_one_merged_list`：東証の年始の休みは 1/1〜1/3・**2027-01-04（月）が大発会** → 12/30 の一覧は 1/4 の朝は使える・1/5 の朝は使えない（`jp_markers.fresh` と `economic-events.json` は正しい）
- 残る3件（fx_clock・holiday・pillar_lab_jp の休日の件）は `pip install holidays pandas_market_calendars` で通る（`exchange_calendars` ではない）
- **教訓**：PR を出す前に `git fetch origin main`＝同じ日に別のセッションが同じ直しを先に入れていた

---

<!-- SESSION_HANDOFF スリム化（2026-10-18 夜）で退避③ -->

## 📦 2026-10-18 退避③（SESSION_HANDOFF の済んだ1節・見出しは元のまま）

## 🛠️ 2026-10-17 研究日誌の予約（signal-lab-daily）が朝に止まる件（オーナー「原因調べてください」→「順番に進めてください」）
- **原因**：下書きを1回の返答で丸ごと書き、出力の上限 32,000トークンを超えて4回やり直して止まる（10/17 は記録で確定・10/16 も同じ段階で止まりコミット0。⚠️ 10/12 は別の原因＝作業ブランチへの置き去り・上の 10/18 の節）。下書きに貼るトラッカー表が73本・約4万字（約1.6万トークン）あった。10/8 は別の原因（CLAUDE.md のあふれ・直し済み）。この予約は失敗してもメールが来ない設定
- **直し方**：①環境変数 `CLAUDE_CODE_MAX_OUTPUT_TOKENS=64000` を環境「Default」に保存済み（10/17 オーナー・新しいセッションから効く＝予約は毎回新しいセッション）②`signal_lab_tracker.py table --html --into <下書き>` で表を道具で差し込む（目印 `<!-- MW:TRACKER_TABLE -->`・SIGNAL_LAB_SOP.md に書いた）③記事の表は ✅昇格・🟡蓄積中と終わって7日以内だけ（約3万字）・ほかは件数とエッジ番付へのリンク。テスト `tests/test_tracker_table.py`
- **次に見ること**：翌朝 06:10 の回が下書き→公開まで進むか（signal-lab-tracker.json の朝のコミット・見張り番 Issue #6 の「研究日誌」行）→ ✅ **10/18 朝 #127 公開まで進んだ**（書き手が表を6行に削った件は PR #310 で直した）

---

<!-- SESSION_HANDOFF スリム化（2026-10-18 夕）で退避② -->

## 📦 2026-10-18 退避②（SESSION_HANDOFF「🧭 2026-10-10」節の、10/18 にオーナーが決めた3行の元の文）

- **⓪ 資産成長（手元の Q17 A1）の確かめの期間の再実行**＝手元のセッション向け（指示文は 10/10 のクラウドの返答）。⚠️ 7/20 は「確かめの期間の formation が6本＜ブロックの長さ L=13 で判定不能」→「10月ごろ formation 10本で再実行」と書いたが、**10本でも L=13 より短い**。手元で登録（`research/` の Q17 補遺）の条件を確かめ、同じく縮退するなら数えずに報告してもらう
  - ➡️ **10/10 手元で確認＝数えなかった（成績は見ていない）**：日付だけで数えた確かめの期間の T＝**8**（2025-01〜08 の月末。10本目の 2025-10-31 が解決するのは 11/18 ごろ）。エンジン（`_jp_method_audit.samedate_diff_p`）は L＝min(13,T)＝**T≤13 だとブロック1本をずらすだけ＝平均が変わらず p が 1/3000 に張り付く**（T＝13 は 2027-02-16・T＝14 も 13＋1 でほぼ縮退）。⚠️ コードの判定は「T≥6 かつ p あり」なので **T＝10〜13 で回すと「合格」と出てしまう＝同じコードでは回さない**。さらに財務キャッシュは更新のたびに古い側が削られ（今は開示 2021-10-01〜・J-Quants Light＝2021-10-10〜）、train の初めの formation が 7/20 と変わる＝同じコードでも train は再現しない。検定の差し替え（月ごとの保有成績の差に直す・fwd60 L＝4 など）は**数える前の新しい登録＝オーナー判断待ち**。Q11 ズールーは formation 3本凍結・解決0本（区切り＝12本∧N≥500≒2027-09下旬）
- **F1 日本株の割安×質＝登録しない（オーナーの判断待ち）**：7月に手元で J-Quants Light（2021-07〜）を使って数え済みだった（結果は手元だけ＝データの利用条件・2026-11-21）。弱点は**5年＝1つの時代**。J-Quants の財務は 2008-07 から格納・Light 5年（¥1,650/月）／Standard 10年（¥3,300）／Premium 20年（¥16,500）。上の契約で2021年より前を足すかはオーナーが決める（解約後のデータの扱いは利用規約を確かめる）
- **XC1（ECB の値決め前のユーロドル売り）＝前向きは登録しない見込み**：手元で測った実際の往復の費用（デラックス口座・手数料込み）は中央値 1.55pips（1.40bp）・0.8pips 以下の日は 0.2%＝XC の登録の「低い費用以下の口座が使えるときだけ前向き」を満たさない（オメガ口座は未測定だが、デラックスのスプレッドだけで 1.05pips）。費用前の +1.7〜1.9bp からほとんど残らない。区切るかどうかはオーナーに確認（10/10 の返答）。10/8 の FX 短期の節（XC1 の費用の記録を含む）は `SESSION_ARCHIVE.md`【2026-10-10 退避】へ

<!-- SESSION_HANDOFF スリム化（2026-10-18）で退避 -->

## 📦 2026-10-18 退避（SESSION_HANDOFF の済んだ1節・見出しは元のまま）

## 🚀 次のテーマ：モメンタム投資（2026-10-08 夜 オーナー「次はセッションを新しいものにしてモメンタム投資について研究」）＝新しいセッションはここから読む

- ✅ **J42 済み（2026-10-08 夜・別セッション）＝日本株の横並び 12−1・残差・52週高値の3つとも ✕**（2003-01〜2026-08・283か月・上位10％ − 全銘柄の平均 −0.04／+0.06／−0.05％/月・どの幅も0をまたぐ）。読むだけ＝12−1 の上位10銘柄は最近 −1.45％/月（強すぎる株ほど弱い）。結果＝`momentum-lab.md`・検証済みリスト。**⚠️ 置き場の日足は実質2000年から**（下の「1990年〜」は誤り＝J42 の check で判明）。**10/8 夜（2）オーナー「2を登録して進めてください…注意する銘柄・買ってはいけない銘柄・地雷銘柄・その日のファンダを平日の朝一メール」→ J42F 前向き（`momentum_forward.py`・月1）と朝のメールの節（`jp_momentum.py`・`morning_brief.py`・`jp_markers` の💣）を足した**。**✅ R11 済み（10/8 夜）＝株価指数・商品（MT4）と為替（MT5）の時系列モメンタムも両方 ✕**（指数・商品は偽薬には勝つ〔p 0.0035〕が、いつも買い +0.31％/月に負ける〔+0.19％〕・為替は BIS の政策金利でスワップ込み −0.13％/月）＝**モメンタムのテーマは区切り**（残るのは J42F の前向きの記録だけ）。BIS の政策金利（`stats.bis.org/api/v1/data/WS_CBPOL`）は Actions から届く＝為替の金利差・スワップの研究に使える
- **関係する済みの研究（数え直さない・結果を引用）**：R3 Q4 米国の日中モメンタム＝差なし／**R10 日本の昼休みの窓のあと後場は続く（✅・R10F で前向き中）**／R7 朝の窓（米国は続く向きだが差なし）／**J13〜J17 日本株は1日の単位では逆張り**（前の日 +5%以上・大きく高く寄った株は寄りのあと下げる）／J10・J11 高値更新の翌朝は罠／R1 持ち方（トレンドで降りる形も含め、ただ持つを費用と税のあとで上回るものなし）／trend-lab・combo-lab（4時間足のトレンドの見方・combo-forward で前向き中）
- **使えるデータ**：`jp-bars-cache.yml`＝東証の全上場（約3,700）の日足 **1990年〜**（`jp_bars`・`auction_lab.load` の行）／`fx-bars-cache.yml`＝Dukascopy の1時間足約15年／Yahoo の指数の日足（`pillar_lab.fetch`）／サイトの `jp-highs.json`（高値・安値更新・10/6〜）
- **先に知っておくこと（論文の事前の見込み）**：日本株の横並びモメンタムは昔から**ほぼ効かない国**として有名（Asness 2011「Momentum in Japan」）／ただし市場全体の動きを除いた**残差モメンタム**は日本でも効くという報告（Chaves 2016 ほか）／時系列モメンタムは多くの資産で効いたが2009年以降は弱い（Moskowitz ら 2012 のあと）
- **注意**：日足の置き場は**いま上場している銘柄だけ**（上場廃止した負け組がいない＝モメンタムの差を小さく見せる向きのゆがみ）＝限界に書く。月1回の入れ替えなら日本株は朝 9:00〜9:30 の手作業に収まる
- **このセッション（vigilant-cray）に残すもの**：週次まとめ（土曜 08:47 JST・`trig_01A6EXHtYT7ycd1YhgmarLjf`）・10/9 と 10/13 の予約点検はこのセッションに届く＝前向きの見張りはこちら、モメンタムの研究は新しいセッション

<!-- SESSION_HANDOFF スリム化（2026-10-14）で退避 -->

## 📦 2026-10-14 退避（SESSION_HANDOFF の済んだ1節・見出しは元のまま）

### 🧪 2026-10-13（手元）: 及川デイトレ大百科の PDF → MR を1回数えた＝✕／手元の Python を付け替えた

- **PDF のまとめ**＝`research/pdf-notes/daytrade_final.md`（手元専用・PDF 本体は送らない）。数えられる骨組みは OK・S1・S4・BT・H-O1〜3 でほぼ数え済みで、勝率73%などは本人の申告だけ
- **MR 及川式の移動平均の逆張り＝2つの腕とも ✕ 費用後マイナス**（`PILLAR_PREREG.md`「MR」6a6deaf・`research/oikawa/mr_lab.py`・`mr-lab.json`）：5分足が1時間足／4時間足の10SMA に初めて触れたら上位足の向き・前回安値で利確・実体抜けで損切り・20分で手じまう＝MR-1 −1.31bp（費用前 −0.22bp）・MR-4 −1.60bp（費用前 −0.53bp）・偽薬 p 1.00・損切り7割強 → **H-O4 を閉じた**。⚠️ 10/10 の「テクニカルの新しい登録はしない」の**例外**（オーナーの直接の依頼「それを踏まえて検証してみてください」）。登録の前にこの決まりを確かめていなかった＝次からテクニカルの依頼は先に一言確かめる
- **チャート画像（213ページ）も確認**＝`research/pdf-notes/daytrade_final.md` の6節。**p4 の損益分岐のグラフは 1÷(1＋R²) で描かれた誤り**（正しくは 1÷(1＋R)・1:3 で本 10%→正しくは 25%）。MR の決まりは本の概念図（p238）と同じ形。実例の勝ち負けはだいたい1対1・利確に金額の目標あり・負け例は少ない
- **MS 及川式のリスクリワードの例＝2つの腕とも ✕ 費用後マイナス**（オーナーが例外を確かめたうえで「続けてください」・`PILLAR_PREREG.md`「MS」316cb30・`research/oikawa/ms_lab.py`・`ms-lab.json`）：黄緑線（15分足10SMA）に触れて入り1時間足10SMA で損切り＝MS-A −1.22bp（費用前 −0.15bp）・MS-B（リスクリワード2以上）−1.31bp・偽薬 p 0.99／1.00 → **本の移動平均を使う入り方（MR・MS）は区切った**
- **手元の Python**：10/12 にノートンが Python install manager を壊した（`python.exe` 欠落・Windows の修復は python.org 版なので失敗）→ **アプリ実行エイリアスで `python.exe`・`pythonw.exe` をストア版 Python 3.12（3.12.10）に付け替えた**＝定時タスク11本は変更なしで動く（JP_EarnCal・YT_Shorts を手で再実行して成功）。`py` は壊れたまま（直すなら python.org から install manager を入れ直す）
- **寄り付きの記録（H1〜H6）の本検定は 10/23 に1回だけ**：`jp_open_analysis.py` は「各群100件・20営業日」で本検定が走る作りだった（10/13 時点で全群100件超え＝普通に実行すると78営業日を待たずに結果が出た）→ **営業日≥78 で1回だけ・出力を `research/jp-open-final.md` に保存・2回目からは記録を見せるだけ・`--force` は本番の前は出さない**をコードに足した（結果を見る前・70営業日の時点・H1〜H6 と検定は不変）。予約 `jp-open-final-2026-10-23`（10/23 12:13・一度きり。78 に届かなければ足りない日数だけ先へ予約し直す指示入り）
- **XC1 のオメガの費用＝オーナーのログイン待ち**：道具 `research/fx-clock/xc1_cost_omega.py`（MT5 でオメガ 9099339 にログイン→実行＝いまの値段90秒＋テスターで `EURUSD#` を 2022-06〜書き出し→`xc1-cost-omega.md`・注文なし）。`xc1_cost.py` に `--label/--account`（既定の出力は前と同じと確かめ済み）。🔍 **わかったこと**：この業者の端末が Python に渡す過去のティック（`copy_ticks_range`）は買値がいつも **+3ポイント（0.3pips）**＝10/12 の286本すべて・いま届く値段（中央値 1.1pips）とテスター（1.1）は合う→**過去の費用はテスターで測る**（10/10 のデラックス 1.55pips は正しい方法）
- **J-Quants スタンダード（月3,300円）＝オーナーの操作待ち**：変えた翌朝 05:47 に信用残のレイクが自動で10年分を取り始める。F1（割安×質）は、**まだ見ていない 2016-10〜2021-06 に同じ決まりを当てる形を先に `PILLAR_PREREG.md` に登録してから**日足・財務のレイクを広げる（順番を守る）。大量保有の欠けの補いもその後

<!-- SESSION_HANDOFF スリム化（2026-10-14）で退避 -->

## 📦 2026-10-14 退避（SESSION_HANDOFF の済んだ1節・見出しは元のまま）

## 📸 2026-10-13 朝（クラウド・8:59 の板→始値→9:30 の答え合わせ・オーナーの「出来高急増」の18銘柄）

- **全体**：日経先物 8:45 は金曜の終値比 −1.2%、日経平均は 9:05 に −992円・9:40 ごろ −1,500円超（中東・原油高）＝**寄ってから全体が下げた朝**。寄り→9:30 は18銘柄の平均 −0.44%・12銘柄が下げ。目印のある株とない株の差は見えない（1日・18銘柄・判定に使わない。判定は J13F・J17F・J26F の全上場の前向き）
- **8:59 の気配も寄り値とずれた**：ローツェ −3.6%→寄り +1.3%（B候補なので寄り値では B）／霞ヶ関キャピタル +1.4%→−1.3%（A が外れた）／トレンドマイクロ +2.8%→±0%／大塚商会 S高気配 +17.5%→+3.5%（10/9 に続き2回目）／CKD −10.0%→−5.2%（10/9 の −7.5%→+0.5% に続き2回目）。**SQの日でなくても外れた**＝J43 とそろう。点検表⑤は変えない（1日だけ。J10b が20営業日で判定）
- **寄り値での目印 B**：野村総研（前の日 +5.1%・寄り +1.8%）→9:30 −1.9%／ローツェ（寄り +1.3%）→−3.2%／サンバイオ（寄り +1.1%）→+1.6%。A の FFRI は寄り +4.7%→9:30 +4.7%（10/9 に続き気配どおりの強さ）
- 🧾 **J10b に1日目を記録**（`j10b-records.json`・16件・比率だけ・日本マイクロニクスと千葉銀行は 8:59 の板が無いので除いた）。途中の平均は出さない（登録どおり）。片側が空いていた板＝霞ヶ関（下が空）→寄り→9:30 下・CKD（上が空）→上・大塚（上は S高で上限＝コードは数えない）
- 📸 次の朝からのお願い＝**8:59 の画面は下の時刻の欄も入れて撮る**（今朝の板は時刻が写っておらず、8:59 かどうか確かめられない）。始値は「市況」の表示で9:30 以降に1枚あれば足りる

---

<!-- SESSION_HANDOFF スリム化（2026-10-13）で退避 -->

## 📦 2026-10-13 退避（SESSION_HANDOFF の済んだ1節・見出しは元のまま）

## 🧪 2026-10-09 夕方: 手元のテストの結果（J43・J44）／手元に古い版が5日残っていた件

- ✅ **手元で確かめ済み（main 08bd872＝#288〜#291 入り）**：`tests/test_highs_ledger.py` 8・`tests/test_sq_morning_lab.py` 11・`tests/test_build_jp_highs.py` 全件が緑／`mw check` エラーなし／本物の `sync_to_github.py` に6件（`sq_morning_lab.py`・`.github/workflows/sq-morning-lab.yml`・`tests/test_sq_morning_lab.py`・`highs_ledger.py`・`tests/test_highs_ledger.py`・`memory/05_highs_casebook.md`）を足した（347→353）。出力5つ（`jp-highs.json`・`highs-ledger.csv`／`.md`・`sq-morning-lab.json`／`.md`）は足していない
- ✅ **本物の値段で台帳を試した**（`research/_smoke_highs_ledger.py`・過去の `jp-highs.json` は GitHub の API で取得）：日足 119/119 銘柄。10/8 の回＝ケース 51／10/9 の回＝そのあと 51・始値 51。**続伸 29・横ばい 12・だまし 10／年初来 38・記録上の最高値 8・上場来 5**。476A 辻・本郷・436A サイバーソリューションズ＝「上場来」「だまし」で `memory/05_highs_casebook.md` と一致。CSV は BOM 付き UTF-8・md は A（年初来・全部）／B（上場来だけ）の2部（Excel での目視はまだ）
- ✅ **本番の初回（10/9 18:03 の jp-highs.yml）も手元の試しと一致**：10/8 の 51件が「そのあと」まで埋まり、続伸 29・横ばい 12・だまし 10。476A・436A＝だまし（窓・寄りから引けも入った）。10/9 の新しいケース 83件は次の日の回で埋まる（台帳の合計 134件）
- 🔧 **手元の `PILLAR_PREREG.md`・`MY_TRADING_RULES.md`・`SESSION_HANDOFF.md` が 10/4〜10/5 の古い版のまま「両方で変更」で残っていた**（古い登録簿で `test_prereg_matches_the_code` が落ちた）→ オーナーの了承で GitHub 版に置き換え済み（控えは中身が今の文書にあると1行ずつ確かめてごみ箱へ・10/9 夜）。原因＝手元から送ったあとにクラウドも同じファイルを直すと、中身が GitHub に全部あっても「両方で変更」と出る作り → **`auto_pull.py` の知らせに「手元にしか無い行」の数を足した**（0＝置き換えてよい見込み・テスト `tests/test_auto_pull.py`）→ **10/9 夜: 手元の版が GitHub に一度あった版（前回そろえた版より新しいもの）と1バイトも違わなければ、控えを残して自動で最新にする**（照合は該当ファイルだけ API＋raw・できなければ従来どおり知らせる）／`--help`・知らない指定では取り込みを動かさない（手元の報告で `--help` で本体が動いた）
- ✅ **手元の古い `MY_TRADING_RULES.md` にだけあった2行を戻した（10/9 夕方 オーナー「戻してください」）**：①「🛡 守りの決まり」に EA は `research/ea/guard.ini` から数字を読み `guard_ctl.py check` がこの表と照合する ②「⏱ デイトレの事前登録」の測る指標に 9/27 の追試（0.125R/回・全時間帯で費用後マイナス・「ロンドン＞閑散」は再現せず）。文面は `SESSION_ARCHIVE.md` と `PILLAR_PREREG.md` の 10/5 追記から作り直した（手元の元の文面そのままではない）。✅ 10/9 夜 手元で `guard_ctl.py check` が通った（食い違いなし・install/release はしていない）
- 📝 **手元は git のリポジトリではない**（`auto_pull.py` が ZIP でそろえる）＝手元向けの指示文に git コマンドを書かない（CLAUDE.md の手元へ誘導する項に1行）
- 🔧 `mw check` の警告「10/20 英雇用統計が金曜でない」は検査の誤り（金曜の決まりは米雇用統計だけ・英 ONS は火曜が通例・10/20 は火曜）→ 検査を米だけに直した（警告 35→34）

<!-- SESSION_HANDOFF スリム化（2026-10-13）で退避 -->

## 📦 2026-10-13 退避（SESSION_HANDOFF の済んだ1節・見出しは元のまま）

### 📸 2026-10-09 朝（クラウド・寄り前〜9:30 の板とチャートの分析）

- **SQの日の 8:55 の気配は寄り値と大きくずれた**（大塚商会 S高気配→9:30 +2.0%・リコー／ヤマト S安気配→−0.7%／±0%）。気配どおりは FFRI（目印C・前の日 S高）だけ。→ `MY_TRADING_RULES.md` ⑤に「判定は 8:59 以降の気配か寄り値で」を追加
- 📸 **10/13（火）から、オーナーが毎朝 8:59 の画面を送る**＝その画面で A・B・C をつける（無い朝は寄り値で）
- 🧪 **J43 SQの日の朝**を登録（`PILLAR_PREREG.md`「J43」・`sq_morning_lab.py`・手動 `sq-morning-lab.yml`）。「研究は増やさず見る段階」（10/8 夜）の例外＝オーナーが 10/9 に明示で依頼。**結果＝4つとも見えない**（SQ の日も目印はふだんどおり・点検表は変えない・`sq-morning-lab.md`）
- 📒 **J44 高値更新の台帳**（10/9 オーナー依頼）＝毎日、年初来高値の更新銘柄の特徴と「そのあと」（続伸・だまし）を `highs-ledger.csv`／`.md` にためる（jp-highs.yml の中・初回は 10/9 夜＝10/8 と 10/9 の一覧から）。材料の読み解きは `memory/05_highs_casebook.md` に手で足す（10/9 のだまし2件＝辻・本郷 476A・サイバーソリューションズ 436A を記録済み）。✅ 手元の SYNC_FILES に足した（10/9 夕方・上の節）

<!-- SESSION_HANDOFF スリム化（2026-10-12）で退避 -->

## 📦 2026-10-12 退避（SESSION_HANDOFF の済んだ1節・見出しは元のまま＝J41 は検証済みリスト・R10F は前向きの一覧表で追える）

## 🍱 2026-10-08 夜(2): J41 月末月初の個別株の籠は ✕・R10 昼休みの窓のあと後場は「続く向き」（オーナー「両方登録して進めてください」）

- **J41**（`PILLAR_PREREG.md`「J41」・`tom_basket_lab.py`・`tom-basket-lab.md`）＝R3 Q3 の窓（月の最後から6日目の引けで買い翌月2日目の引けで売る）を、10億円以上の個別株の籠・引け成行どうし（費用 0.02%）で
  - **✕ 窓の強さは見えない**：窓 − ふつうの日 × 7＝E1 +0.65%（幅が0をまたぐ）・E2 −0.21%・E3 −0.55%。最近は「ふつうの日」のほうが強い。売買代金の大きさで分けても同じ → 検証済みリスト
  - ＝日本株の買い側の「土台」は、費用を軽くしても月末月初では作れない。R3F（指数の前向き）はそのまま
- **R10**（`PILLAR_PREREG.md`「R10」＋追記・`lunch_gap_lab.py`・`lunch-gap-lab.md`）＝1321.T の1時間足 728日（2023-10〜2026-10）
  - check の追記：Yahoo の1時間足は正時の足（後場の最初の足は「12:00」＝中身は 12:30 から）・後場の始値が前場の引けを写していないか g だけで確かめた（g＝0 の日 10%・ばらつき 0.19%）
  - **Q2 ✅ 続く向き**：後場の動き ≈ +0.44 × 昼休みの窓（幅 +0.10〜+0.89・前半 +0.65／後半 +0.31）
  - Q1 ✕：上位20%（|g|≥0.20%・146日）で窓と逆向きは −0.13%（幅 −0.28〜+0.00）＝同じ向きに持てば費用後 +0.12%／回。下げた窓のあとのほうが続く
  - **✅ R10F を登録**（オーナー「両方登録して進めていってください」）：`lunch_gap_forward.py`・`lunch-gap-forward.yml`（平日 16:17 JST）・10/9〜・F1（|g|≥0.20%）は100回・F2（すべての日）は250日で判定・R10 の表で目立った分け方は読むための欄に

<!-- SESSION_HANDOFF スリム化（2026-10-10）で退避 -->

## 📦 2026-10-10 退避（SESSION_HANDOFF の済んだ2節・見出しは元のまま）

## 💱 2026-10-08 朝(3): FX 短期の研究を加速＝為替の値段の置き場（15年分）と X 為替の時計の癖・第3波（オーナー「FX短期トレードの期待値向上の研究を加速させてください」）

- **なぜ**：これまでの為替の短期（S1〜S4・L1〜L4・R4・M5〜M7・LP・LQ・ST・LI）は全部「差なし」。多くは Yahoo の1時間足＝約2年だけで判定の力が弱く、選ぶ期間／確かめる期間にも分けられなかった
- **置き場**（PR #232）：`fx_bars.py`・`fx-bars-cache.yml`＝Dukascopy の1時間足の**売値と買値**を12ペア×2012年から、16台で並列に取り actions/cache（`fx-bars-<実行番号>`）へ。probe 成功（時刻は月の初めからの秒・単位 1/1000 と 1/100000・USDJPY の差の中央値 0.3〜0.6pips・1ファイル約20秒）。**fetch は run 37701673488（10/7 23:20 UTC 開始）**＝取り切れなければもう一度 fetch（取った月は残る）。月初に1回 fetch で前の月が足される
- **X**（PR #235・`PILLAR_PREREG.md`「X」・`fx_clock_lab.py`・`fx-clock-lab.yml`）＝X1 月曜の窓埋め（Dao ら 2016）／X2 ロンドンの値決めのあとドル売り・X3 ECB の値決めの前ドル買い・X4 東京の仲値の前ドル買い（Krohn・Mueller・Whelan 2024）／X5 FOMC の日のドル売り（Mueller ら 2017）。99%の幅・前半後半・2021年からの最近。**次＝置き場がそろったら check → run を1回**（自分への確認 `trig_01AJhfa8hwFRaDNjnXwqevre` が 10/8 01:14 UTC に来る）
- L2（ロンドン 12→16 のドル買い）は ECB の値決め（ロンドン 13:15）をまたいでいた＝論文の形なら打ち消し合う。X は論文の時刻で窓を分けた（L2 の数字から選んでいない）
- **記事**：R3〜R7 のまとめ「“時間の癖”は論文のあとも残っているのか？」を下書き（`guide-time-anomalies-after-papers.html`・未コミット・法務点検中）。**公開はオーナーの確認のあと**（10/7 に「下書きと点検まで進め、公開前に確認」と約束した）
- ⚠️ 10/8 朝から `PILLAR_PREREG.md`・`CLAUDE.md`・`SESSION_HANDOFF.md`・`RESEARCH_LABS.md` は **CRLF**。Python で書くときは `open(..., newline='')` で読み書きする（ふつうに読むと改行が LF に変わり、ファイル全体が差分になる）

- ✅ **X の結果（10/8 14:04 JST・run 2回目＝1回目は結果を出す前に止まった）**：X2〜X4 差なし・**X3（ECB の値決め前のドル買い）と X4（東京の仲値前）は費用の前はプラス**（+0.79bp・幅 +0.32〜+1.27／+0.40bp）だが**個人の費用 約1.8bp の半分以下**＝論文の癖は今もあるが個人の費用では届かない・X5 FOMC の日 ◯ 傾向（+3.77bp・幅 −9.57〜+17.30・2025〜2026 はマイナス）・X1 件数不足（299週・下限300）。費用の地図＝ドルのペアの売り買いの差はロンドン 22時台（NY の切り替わり）に平時の5〜15倍。X2〜X4 は検証済みリストへ
- 🔜 **XC**（PR #249・`PILLAR_PREREG.md`「XC」・`fx_confirm_lab.py`・`fx-confirm-lab.yml`）＝X の読むための表で目立った XC1 ECB 値決め前のユーロドル売り（費用前 +1.69bp）・XC2 大きな月曜の窓 0.5以上（費用後 +8.82bp）・XC3 FOMC の日 を、**X が使っていない 2004〜2011年**で確かめる。費用は個人と低い費用（円 0.6・ほか 0.8pips）の2段。**次＝`fx-bars-cache.yml` を period=early で取り終えたら（10/8 05:1x UTC 開始）check → run を1回**。◯ なら手元の MT5 で実際の往復の費用を測る（手元のセッション向け）
- ✅ **XC の結果（10/8 16:28 JST）**：**XC1 ◯ 低い費用ならプラス**＝ECB の値決め前（ロンドン 11:00→13:00）にユーロドルを売る・2004〜2011年 2,052日・費用前 +1.89bp（98.33%の幅 +0.90〜+2.89）・個人の費用（1.8pips）後 +0.53（幅は0をまたぐ）・低い費用（0.8pips）後 +1.04（+0.04〜+2.04）。X（2012〜2026）のユーロドルの費用前 +1.69bp と同じ向き＝**2つの独立した期間で同じ向きの、今回はじめての為替の短期の癖**。ただし個人の費用では届かない。XC2（大きな月曜の窓）・XC3（FOMC）は差なし→検証済みリスト。**次＝手元の MT5 でユーロドルのロンドン 11:00〜13:00 の実際の往復の費用を測る（指示文はオーナーに渡し済み）→ 0.8pips 以下の口座なら前向きを別に登録**
  - 🧮 **XC1 の実際の費用（10/10 手元・`research/fx-clock/xc1-cost.md`）**：BigBoss MT5 デモ（**デラックス**＝往復5ドル＝0.5pips）の実ティック5分足 2022-06〜2026-09・1,105日（欠け0）。往復（手数料込み）中央値 **1.55pips（1.40bp）**・平均1.53・90%点1.65・**0.8pips 以下の日 0.2%**・max(0.8, 往復) の平均 1.53pips／1.40bp。スプレッドだけなら 1.05pips（0.94bp）・狭くなっていない（2022年後半0.90→2025〜26年1.10）・11:00/13:00 はほかの時刻より広くない。本口座（**オメガ**＝手数料なし）のこの時間のスプレッドは未測定（MT5 のオメガ口座 9099339＝記号 `EURUSD#` にオーナーがログインすれば測れる・10/10 オーナー判断で今回は測らない）・ほかの口座は無い。判定はしない（前向きの登録時にオーナーとクラウドで）

## 🧾 2026-10-08 夜: R9 SQ週に使える癖なし・J40 売り禁・規制の毎朝の記録を開始（オーナー「両方登録して進めてください」）

- **R9**（`PILLAR_PREREG.md`「R9」・`sq_week_lab.py`・`sq-week-lab.md`）＝SQ週（日本＝第2金曜日・米国＝第3金曜日のオプションの満期の週）の週の値動き
  - Q1 日本＝**△ 昔だけ（下向き）**：1992〜2010 は SQ週 −0.49％／ほかの週 +0.10％（差 −0.60％〔−1.16〜−0.07〕）、2011〜2026 は差 −0.01％＝いまは消えた
  - Q2 米国＝**✕ 差なし**（論文の上向きは昔も幅が0をまたぐ・論文のあとは逆向き）→ 検証済みリスト。R9F は登録しない
- **J40**（`PILLAR_PREREG.md`「J40」＋追記・`short_limits.py`）＝J31F の売りの対象に、その朝かかっていた規制を毎朝記録（読むだけ）
  - probe 3回（損益なし）で資料が分かった：日本証券金融 `restrictive.php`（制限措置等一覧・約390行・実施措置＝申込停止など）／JPX `margin-reg`（増担保の表）／日々公表＝`jp-margin.json`
  - 記録は **auction-forward.yml の中で J31F の前に `short_limits.py --record`**（その日の分を1回・目印の候補〔jp-highs.json の markers〕に入る銘柄だけ・伏せた印）→ `short-limits.json`／`.md`
  - J31F の読むための欄＝目印B・貸借銘柄／BW6 の回の **売り禁・注意喚起・その他・増担保・日々公表の割合** と **売り禁でなかった回だけの平均**（日本証券金融の表が読めた朝だけ）
  - 約束：60営業日の見張りで目印B（貸借銘柄）の売り禁が **3割以上**なら、J31F・J37・J39 の数字は実際より大きいと注記してオーナーに諮る
  - **確かめること**：10/9 08:41 の実行で `short-limits.md` の 10/9 の行が ✅（日本証券金融・JPX）になるか／10/13 の J31F の集計に J40 の行が出るか

---

<!-- SESSION_HANDOFF スリム化（2026-10-09）で退避 -->

## 📦 2026-10-09 退避（SESSION_HANDOFF の 2026-10-08 朝〜夕方の済んだ4節・見出しは元のまま）

## 📐 2026-10-08 夕方(3): J39 窓 +6％以上だけを売る形は1回の効率と守りは良いが、件数が少なく増え方は J37 の半分（オーナー「両方登録して進めてください」）

- **J31F**（`PILLAR_PREREG.md`「J31F」の3つめの追記・まだ1日も数えていない）＝読むための欄に「**目印B・貸借銘柄・その銘柄だけの窓 +6％以上**」（損切りなし）の回数と平均（`BW6`・一覧が無い朝は入れない）。判定は変えない
- **J39**（`PILLAR_PREREG.md`「J39」・`size_w6_lab.py`・`size-w6-lab.md`）＝J38 で ✅ の箱だけを J37 と同じ物差しで
  - **収まる大きさは同じ**：損切りなし 口座の **3％**・+10％ **5％**（1回の最悪 −18〜−24％ が縛る）。どの形も −20％・月 −10％ に届かない
  - **1回の平均は高い**：+1.26／+2.03／+1.60％（1朝1銘柄なら +1.45／+2.34／+1.65％）。勝った割合は約5割・−10％以下の回が 6〜7％
  - **件数は少ない**：1朝 0.45〜0.70件（該当する朝は3〜4割）→ **3％で年 +5〜9％（J37 の全部は +16〜17％）・最大の下落は 2〜5％（J37 は 6〜8％）**。1朝1銘柄・3％なら年 +3〜6％・下落 2〜3％
  - +10％の損切りは 13〜17％ が届き、1回の平均が約3〜4割減る
  - ＝**落ち込みあたりの増え方は良いが、口座全体への寄与は小さい**。手作業なら「該当する朝だけ1銘柄」が回しやすい形の候補（前向きの BW6 欄を見てから）

## 🔎 2026-10-08 夕方(2): J37 貸借銘柄だけの建玉の大きさ・J38 目印B の取り分は「今朝大きく高く寄った株」に集まる（オーナー「両方登録して進めてください」）

- **J37**（`PILLAR_PREREG.md`「J37」・`size_tai_lab.py`・`size-tai-lab.md`）＝目印B の貸借銘柄だけで J33 を数え直し
  - **収まる大きさは J33 と同じ**：損切りなし **口座の3％**・+10％ **5％**（縛るのは1回の最悪 −24〜−25％／−10.2％）
  - **増え方は半分以下**：損切りなし・すべて・3％＝年 +16〜17％（すべての株 +34〜61％）・最大の下落 6〜8％／上位3・3％＝年 +7〜11％・下落 3〜5％。+10％の損切りは同じ大きさで増え方が小さい
  - 1朝あたり 4.5〜6.4件（上位3は約2.5件）。どの形も −20％・月 −10％ に届かなかった
- **J38**（`PILLAR_PREREG.md`「J38」・`b_split_lab.py`・`b-split-lab.md`）＝目印B（貸借銘柄）を3つの区切りで分け、E1・E2 で選び E3 で確かめた
  - **W 今朝のその銘柄だけの窓 +6％以上 ＝ ✅ 最近の時代でもほかより良い**：E3 +1.60％（幅 +0.65〜+2.58％・507件・1朝 0.8件）・ほかの箱との差 +1.36％（+0.39〜+2.34％）。E1 +1.26％・E2 +2.03％。ただし勝った割合は約5割（大きく下げる日が平均を押し上げる形）
  - P 前の日の上げ +15％以上＝△（E3 +1.11％・差の幅が0をまたぐ）／T 前の日の売買代金 100億円以上＝△（E3 +0.48％・差 +0.12％）
  - ＝取り分は「売買代金の大きさ」より「**今朝どれだけ高く寄ったか**」に集まる。上位3（売買代金の大きい順）より、窓の大きい順のほうが筋がよい見込み
- **✅ オーナーに諮ったこと**（J38 の読み方の約束どおり・W が ✅）：J31F の読むための欄に「目印B・貸借銘柄・今朝の窓 +6％以上だけ」を足す → 登録（上の節）

## 🏷️ 2026-10-08 夕方: J31F に「貸借銘柄だけ」の欄・朝のメールの目印の一覧に〔貸借〕の印（オーナー「両方登録して進めてください」）

- **J31F**（`PILLAR_PREREG.md`「J31F」の2つめの追記・まだ1日も数えていない）＝読むための欄に**貸借銘柄だけの回数の割合と費用後の平均**。朝を数える回ごとに JPX の一覧を取りに行く（取れない回はその朝を空けたまま・朝ごとに一覧の日付を持つ）。判定・途中の見張りは変えない
- **朝のメール**（`jp_markers.py`）＝C・B候補の各銘柄に **〔貸借〕**＋説明1行（一覧の日付・銘柄数・売り禁と在庫は入らない・空売りの決まりではない）。一覧は夕方の `build_jp_highs.py` が取りに行き `jp-highs.json` の markers に入れる（取れなければ「今回なし」と書く）。**最初に載るのは今夜（10/8）の一覧＝10/9 朝のメールから**（目印の一覧そのものも 10/9 朝が初めて）
- 共通の部品 **`jp_taishaku.py`**＝J36 と同じ読み方（`taishaku_lab.py` はここから import するよう変えた・読み方は同じ）。テスト＝`tests/test_jp_markers.py`（〔貸借〕・部品）・`tests/test_auction_forward.py`（欄）
- **確かめること**：10/13 08:41 の J31F の最初の集計で「一覧があった朝」が数えた朝と同じ数か／10/9 朝のメールに〔貸借〕と説明の行が出るか（予約した点検 10/9 07:10 JST で一緒に見る）

## 📧 2026-10-08 朝(3): 朝の指標メールに「寄りで買わない」目印の銘柄一覧／J30 目印の付いた株を寄りで売る＝6つとも ✕（オーナー「一、二。に進めてください」）

- **二＝朝のメールの目印一覧**（PR #237）：点検表 日本株⑤ のうち前の日の引けでわかる **C（売買代金が20営業日平均の5倍以上）・B候補（前の日 +5% 以上）** を、夕方の `jp-highs.yml` が取る東証の全上場の日足から数えて `jp-highs.json` の `markers` に置き（`jp_markers.compute`）、平日朝の指標メール（`send_indicator_digest.py`）に節を足す（1億円以上を大きい順に25まで・件数は全部・一覧が古い／無い朝はそう書く・土日は出さない）。**銘柄名は自分用のメールだけ・サイトには出さない**。式は研究と同じ（`landmine_lab.prev_more` と突き合わせるテスト）
  - ⏳ **最初に届くのは 10/9（木）朝**（10/8 夕方の jp-highs が markers を初めて書く）。届かない・「一覧を作れていない」と出たら、`jp-highs.json` に `markers` があるか・jp-highs の実行ログの「朝のメール用の目印」の行を見る
- **一＝J30**（`PILLAR_PREREG.md`「J30」・`short_side_lab.py`・`short-side-lab.md`・目隠しではない数え直し）＝目印 A・B・C × 前の日の売買代金 1億円以上／10億円以上を、寄りで売って買い戻す形で費用込み（J29 の重いほう・軽いほう＋貸株料など 0.01%）
  - **6つとも ✕**：最近の時代（寄り→10:00）は重いほうで全部マイナス（A −0.60%・B −0.46%・C −0.53%）、9:30 の読むだけも全部マイナス
  - 費用前の売りの取り分は**時代とともに細る**（B：+1.03% → +0.87% → +0.51%〔10:00〕→ +0.26%〔9:30〕）。昔の B だけは重いほうでもプラス（2006〜2016 +0.29%）
  - 読むだけ：B かつ C は軽いほうで 2016〜2023 +1.10%・最近 +0.58%（10:00）だが 9:30 は +0.00%
  - **使い方**：空売りの合図にはしない（点検表⑤の文を更新）。「寄りで買わない」目印はそのまま（相対的に弱いことは変わらない＝買わない理由には十分・売って取るには費用が勝つ）

---

<!-- SESSION_HANDOFF スリム化（2026-10-08）で退避 -->

## 📦 2026-10-08 退避（SESSION_HANDOFF の 2026-10-07 夕〜2026-09-01 の節・見出しは元のまま）

> 358KB → 約30KB に軽くしたときに移した。まだ終わっていないことは SESSION_HANDOFF の「📌 古い節に残っている、まだ終わっていないこと」に拾い出してある。

## 🏷️ 2026-10-08 午後(3): J36 貸借銘柄だけでは、目印B は残る・目印C は残らない（オーナー「リアを登録し続けてください」＝候補の2つめと受け取った）

- **J36**（`PILLAR_PREREG.md`「J36」・`taishaku_lab.py`・`taishaku-lab.md`・PR #254・#255）＝制度信用で空売りできる**貸借銘柄**（JPX の一覧・2026-10-01 現在・2,671）だけで J31 の売りを数え直す。一覧の形は probe（損益なし）で確かめ、読み方を PREREG に追記してから数えた
  - **B ✅ 貸借銘柄だけでも残る**：+0.68／+0.49／+0.40%（2006〜2016／2016〜2023／2023〜2026）
  - **C ✕**：+0.39／+0.10／+0.33%（2016〜2023 の幅の下限 −0.01%）
  - 目印の付いた取引の67〜81%が貸借銘柄だが、**取り分は貸借銘柄でない株に偏る**（B +1.5〜2.2%・C +1.3〜2.0%＝一般信用の在庫しだい）
  - ＝J31〜J35 の数字（すべての株）は、実際に売りやすい株だけにすると**ほぼ半分**になる。J33 の年 +30〜99% はさらに割り引いて読む
- **✅ オーナーに諮ったこと**（読み方の約束どおり・B が ✅）：①J31F に「貸借銘柄だけ」の欄を足す ②朝のメールの目印の一覧に貸借銘柄の印を付ける → 両方登録（上の節）

## 🛡️ 2026-10-08 午後(2): J31F に相場全体を差し引いた欄・J35 株価指数で打ち消しても荒さは減らない（オーナー「両方登録して続けてください」）

- **J31F の追記**（PR #252）：読むための欄「相場全体（10億円以上の平均）を差し引いた平均」を足した。判定・途中の見張り・数える朝は変えていない（まだ1日も数えていなかった）
- **J35**（`PILLAR_PREREG.md`「J35」・`hedge_short_lab.py`・`hedge-short-lab.md`）＝J31 の売り＋同じ金額の 1321.T の買い（同じ寄り→同じ大引け）
  - **① 2つとも ✅**：1組・費用後 B0 +0.92／+0.86／+0.72%・C0 +0.81／+0.49／+0.74%（2011〜2016／2016〜2023／2023〜2026）
  - **② 収まる大きさは口座の3%のまま**（1組の最悪 −25〜−26%＝個別の株のストップ高が決める）
  - **荒さはほとんど小さくならない**：1日のばらつき・いちばん悪い日・最大の下落は打ち消さない形とほぼ同じ。1日の売りと 1321.T の相関は −0.13〜−0.22 だけ＝荒さのほとんどは個別の株の急な上げ
  - ＝**打ち消しは要らない**。守る手段は建玉の小ささ（1銘柄 口座の3%）と銘柄を分けること。読み方の約束どおり、打ち消しを決まりに入れる案は出さない

## 📏 2026-10-08 昼: J31F 空売りの前向きを登録・J33 建玉の大きさ（オーナー「1と2を登録して続けてください」）

- **J31F**（`PILLAR_PREREG.md`「J31F」・`auction_forward.py`・`auction-forward.yml`・PR #243）＝目印 B・C（10億円以上）を寄り成行で売り引け成行で買い戻す形を **2026-10-09 以降の朝だけ**で毎日数える（腕 B0・C0 損切りなし／B10・C10 +10%・費用 0.03%・250営業日で1回だけ判定・60営業日ごとにマイナスの腕は止める）。記録だけ。研究の地図・見張り番・検証済みリストに登録。試しの1回で 3,700銘柄を取れた（取れない銘柄0）
  - ⏳ **最初に数えるのは 10/13（火）08:41 の回**（10/9 の朝・10/12 は休場）
- **J33**（`PILLAR_PREREG.md`「J33」・`size_short_lab.py`・`size-short-lab.md`）＝点検表の守りの決まり（1回1%・月 −10%・最大 −20%）に収まる建玉の大きさ
  - **損切りなし＝1銘柄 口座の3%・損切り +10%＝5%**（縛るのは1回の最悪 −25%／−10.2%）。その大きさで最大の下落 3〜9%（損切りなし）
  - 過去の数字で年 +30〜99%（すべて）・+10〜22%（上位3）＝**実際の約定ではない**（売り禁・在庫・気配のずれ・ストップ高で買い戻せない日は入っていない）＝前向きで確かめるまで信じすぎない
  - **損切りありは同じ大きさで増え方が小さく、下落が大きい**（損切りの日が同じ日に固まる）。決まりにはしていない

## 🛑 2026-10-08 朝(5): J32 J31 の売りに損切りを置くと取り分の大半が消える＋J13F・J10F の最初の朝（オーナー「続けてください」）

- **J31F は登録していない**（「登録して」のお返事が無かったので、約束どおり記録だけで次へ）
- **J32**（`PILLAR_PREREG.md`「J32」・`stop_short_lab.py`〔既存の `stop_lab.py` とは別〕・`stop-short-lab.md`・PR #241）＝J31 の売り（目印 B・C・10億円以上）に寄り値から +3／+5／+10% の損切り（滑り 0.2%）
  - **B**：+3% ✕・+5% △・+10% △（最近 +0.34%・幅の下限 −0.01%）／**C**：+3% ✕・+5% ✕・**+10% ✅**（+0.37／+0.18／+0.26%）
  - +3% の損切りに4〜5割が届く＝寄りのあといったん上げて、大引けに向けて下げる。**近い損切りはこの形と相性が悪い**＝使うなら損切りではなく建玉の小ささで守るしかない
  - 損切りなしの荒さ（1日ごと・同じ金額ずつ）：1日のばらつき 2.6〜4.6%・いちばん悪い日 −11〜−22%・1回の最悪 −25%（ストップ高）・−10%以下の回 4〜6%
  - 点検表の「1回の損失は口座の1〜2%」に合わせるなら、損切りなしでは1銘柄の建玉を口座の数%に抑える計算になる（決まりにはしていない）
- **J13F・J10F の最初の朝（10/8 の予約の確認）**：J10F は 10/7 の朝を数えていた（B 組 目印あり22回）。J13F は 07:53 の予定の実行が遅れていたので手動で1回回し、10/7 の朝を数えた（ふつう 2,934・高く寄った 250・大きく安く寄った 18）

## 🧭 2026-10-08 午後: J34 J31 の売りの取り分は目印の株ならではの下げ（相場全体を差し引いても残る）（オーナー「続けてください」）

- **J34**（`PILLAR_PREREG.md`「J34」・`market_adj_lab.py`・`market-adj-lab.md`・PR #248）＝相場全体（その朝の10億円以上の全銘柄の寄り→大引けの平均）を差し引いた売りの損益
  - **2つとも ✅**：差し引いたあと B +0.87／+0.79／+0.72%・C +0.61／+0.48／+0.72%（3つの時代）。同じ日の相場全体は −0.03〜−0.13% だけ＝取り分のほとんどは目印の株ならでは
  - 年ごとには B 22／23年・C 23／23年がプラス
  - **相場全体が上げた日（約2割）**は差し引く前の売りが −0.4〜−1.0% の負けだが、差し引いたあとは +0.15〜+0.58%＝**株価指数の先物の買いで打ち消せば、上げた日の負けがほぼ消える**
  - 曜日は月曜がいちばん弱い（読むだけ）
- **✅ 済み（J31F に欄を追加・J35 を実施）・当時オーナーに諮ったこと**（読み方の約束どおり）：①J31F の記録に「相場全体を差し引いた数字」を読むための欄として足す ②株価指数の先物（または上場投信）で相場全体を打ち消す形の落ち込み・建玉の大きさの研究（J35）

## 🔔 2026-10-08 朝(4): J31 板寄せどうし（寄り成行→引け成行）で数え直したら、目印の付いた株の売りは3つの時代ともプラス（オーナー「続けてください」）

- **気づき**：寄り付きと大引けは**板寄せ**＝寄り成行で入り引け成行で出れば売り値と買い値の差を払わない。J19・J29・J30 は寄り→大引けにも差の往復分（下限0.1%）を引き、最近の時代は 10:00 で出る形しか数えていなかった
- **J31**（`PILLAR_PREREG.md`「J31」・`auction_lab.py`・`auction-lab.md`・PR #239・目隠しではない数え直し）＝費用を板寄せどうし（買い 往復0.02%・売り 0.03%）に直し、3つの時代とも日足の寄り→大引けで
  - **売り6つとも ✅**（10億円以上・費用後・2006〜2016／2016〜2023／2023〜2026）：A +0.21／+0.11／+0.14%・**B +0.97／+0.84／+0.77%**・**C +0.74／+0.51／+0.76%**。最近の時代は年ごとにもすべてプラス・費用を往復0.1%にしても残る。B かつ C は +1.6%前後・C の10倍以上は +1.3%前後
  - **買い3つとも ✕**（最近は L1 +0.03%・L2 −0.02%・L3 −0.09%）＝費用ではなく戻りそのものが無い
  - 下げは大引けまで続く（J30 の 10:00 では取り分が小さかった）。勝った割合 55〜59%・**1日のうちに逆に動いた幅は平均 +4%前後**（損切りなしで持つ前提＝ストップ高もありうる）
- **✅ 済み（J31F を登録）・当時はオーナーの判断待ち**：読み方の約束どおり、**空売りの前向き J31F**（寄り成行で売り引け成行で買い戻す・目印 B・C・10億円以上・日足で毎日・費用 0.03%・250営業日で判定）を登録するかを諮った。登録するなら：日足の始値が要る（`build_jp_highs.parse_bars` は始値を持たない＝別に取るか、jp-highs の取得に始値を足す）
- 点検表⑤の文を更新（空売りの研究の現状を1行）。取引の決まりは変えていない

## 🔬 2026-10-07 夜(4): J26 前の日の売買代金の急増は、昔の2つの時代でも寄りのあと下げやすい（オーナー「続けてください」）

- **J26**（`PILLAR_PREREG.md`「J26」・`open30_history_lab.py`・`open30-history-lab.md`）＝J22 の目印を、J22 が使っていない E1 2006〜2016（2,651営業日）・E2 2016〜2023（1,687営業日）の日足（寄り→大引け）で1回だけ。99.375％の幅（8つ）
  - **Q1 前の日の売買代金が20営業日平均の5倍以上（J22 F7）＝✅ 両方の時代で下げやすい**：差 −0.46％／−0.35％・18年すべてマイナス・10倍以上で −1.00％／−0.65％・**10億円以上の株でも強い**（−0.72％／−0.52％＝ほかの目印と逆で大きい株ほど弱まらない）。その組を寄りで買うと費用後 −0.56％／−0.48％・費用後にプラスは 34％／39％
  - **Q4 ふつうに寄った朝（その銘柄だけの窓 ±1％未満）だけでも ✅**（−0.23％／−0.16％）＝窓の戻し（J13〜J18）の言いかえではない別の目印
  - Q2 前の日の高値引け（J22 F9）・Q3 上ヒゲ（F10）は**見えない**＝J22 の F9 は最近だけの見え方
- 📌 **オーナーに諮ること**：F7（前の日の売買代金が20営業日平均の5倍以上）を点検表（`MY_TRADING_RULES.md` 日本株⑤）の「寄りで買わない」に足すか。足すなら J17F と同じ形の前向き（目印あり−なし・寄り→9:30・250営業日で1回）を別に登録する。J21 の地雷 L5（主戦場の中で同じ条件）とも同じ向き
- 関連：J4F F1・J4G F5（前の日の人気急上昇＝出来高の倍率の上位20を寄りで買う）は判定が約2〜3か月後なので続けている（見込みなしの決まり②の「半年以上」に当たらない）。J26 からはマイナスで終わる見込みが高い

## 🚫 2026-10-07 夜(6): 目印C「前の日の売買代金の急増」を点検表に追加・前向き J26F を登録（オーナー「登録して続けてください」）

- **点検表**（`MY_TRADING_RULES.md` 日本株⑤）に **🚫 C：前の日の売買代金が、その前の20営業日の平均の5倍以上 → 寄りでは買わない** を足した（根拠＝J26 の2つの昔の時代・18年すべてマイナス・10億円以上でも強い・ふつうに寄った朝でも／J22 の最近の朝）
- **J26F**（`PILLAR_PREREG.md`「J26F」・`tvsurge_forward.py`・`tvsurge-forward.yml` 平日 08:33＋12:53 保険）＝2026-10-08 以降の朝だけ・寄り→9:30。目印C（5倍以上 − 2倍未満）と C2（ふつうに寄った朝だけ）を **250営業日で1回だけ判定**（97.5％）。研究の地図・検証中リスト（日本株）・見張り番（96時間）・検証済みリスト（MARKER_SOURCES）に登録
- 📌 寄りで買わない目印は A・B・C の3つ。前向き＝J13F（生の窓）・J17F（A・B）・J26F（C）。どれも判定は早くて 2027年秋

## 🔬 2026-10-07 夜(5): J27 最初の5分の大きな動きのあとの戻りは、ほぼ売り買いの差の見かけ（オーナー「続けてください」）

- **J27**（`PILLAR_PREREG.md`「J27」・`open5_skip_lab.py`・`open5-skip-lab.md`）＝J22 の W2（最初の5分で −1％以下 → 9:05→9:30 で +0.70％戻る＝オーナーの時間で初めての買い側の候補）を、足を1本空けて 9:10→9:30 で数え直した（39朝・97,298行・J22 と同じ朝＝見かけかどうかの切り分け）
  - **戻りの +0.70％のうち +0.57％は最初の1本（9:05→9:10）**＝急に下げた株の 9:05 の値は売りの値で付きやすい跳ね返り。足を空けると +0.13％（ふつうとの差 +0.12％・1億円未満の株だけ・10億円以上は −0.02％）
  - **Q3 下げた株を 9:10 に買い 9:30 に売る＝費用後 −0.67％（幅 −0.78〜−0.58％）**＝費用（銘柄ごとの往復の中央値 0.60％）で消える → J27F は登録しない・検証済みリストの「⏹ ストップ」へ（`open5_skip_lab.py --relist`）
  - 上げた株（W1）も足を空けると −0.06％で見えない＝J22 の「最初の5分で上げた株は戻される −0.94％」も大半は跳ね返り（点検表の「追いかけ買いしない」の根拠にはしない・それは J13〜J18・J26 の目印が担う）
- 📌 **教訓**：5分足の「動いた直後の値」から測る戻りは、売り買いの差の跳ね返りで大きく出る＝**足を1本空けて測る**のをこれからの5分足の研究の決まりにする（J4F の F3・F7＝9:15 急騰を 9:15 で買う形も同じ注意が要る）

## 🌙 2026-10-08 朝(2): R8 日経平均の夜の上げを昔の時代で確かめる＝点検で止まった（オーナー「やり直さなくていいので続けてください」）

- **R8**（`PILLAR_PREREG.md`「R8」・`night_history_lab.py`・`night-history-lab.yml`・PR #233）＝R7 の Q3（日本の夜の上げ・費用後 +0.020%/晩・下限 −0.009% で惜しかった）を、R7 が使っていない 1992〜2010年の日経平均で1回だけ確かめる登録
- **点検（run 37700921762）で止まった＝損益は誰も見ていない**：使える年は1992年から（データの形は全年OK）だが、**指数の始値の確かめ**で R7 の期間の同じ夜 3,669 の相関 0.920・**ばらつきの比 0.75（関門 0.8〜1.25 の外）**＝日経平均の夜の値動きは 1321.T の約4分の3（寄りの計算に、まだ寄っていない銘柄の前の日の値が残る）→ 決まりどおり本番は回さない
- **読み方**：R7 の Q3 は差なしのまま・夜の上げは柱にしない（本物でも、この大きさでは前向きで確かめるのに数十年・持ち越しの金利が少し高いだけで消える）。⚠️ ^N225 の始値で夜と昼を分ける研究はずれる（終値だけの R3・R5 は影響なし）
- 🧹 同日、`SESSION_HANDOFF.md` を軽くした（10/5 より前の節を `SESSION_ARCHIVE.md` へ。下の「📌 いつも使う節」は残した）

## 💴 2026-10-07 夜(7): J28 費用の見積もりは小さい株で日足が約3倍重い → J13F 腕B を検証中に戻した（オーナー「登録して続けてください」）

- **J28**（`PILLAR_PREREG.md`「J28」・`spread_lab.py`・`spread-lab.md`・損益は数えない）＝Abdi & Ranaldo の同じ式を日足と5分足（すべて／9:00〜9:30）に当てて並べた（3,700銘柄）
  - 前もって決めた線（10億円以上の「9:00〜9:30 ÷ 日足」）は**判断できず**＝10億円以上の日足の見積もりは中央値が 0（半分以上が0＝実際は下限 0.1％ が使われていた）・5分足は 0.06％ → 大きい株の費用は重すぎなかった
  - **小さい株・中くらいの株は日足が約3倍重い**：1億円未満 0.54％ 対 0.16％・1〜10億円 0.30％ 対 0.09％・300円未満 1.07％ 対 0.44％（日足が2倍を超える銘柄 52〜64％）
  - ⚠️ 5分足の見積もりは取引の少ない足で0に寄りやすい（作り物では s を取り戻すが、1回しか取引の無い足は差を0と数える）＝本当の費用は日足と5分足の間
- **影響**：「安く寄った株の戻りは費用で消える」（J19・J24）、J27 の費用後 −0.67％ は、重すぎる見積もりに頼っていた疑い（J27 は5分足の費用でも費用前 +0.13％ − 0.1〜0.2％＝0前後でプラスにはならない見込み）
- **J13F 腕B（窓 −3％以下を寄りで買う）の見込みなしを取り消し、検証中に戻した**（PREREG「見込みなしで止める決まり」の追記・`verified_list.RETIRED` から外した）。前向きは止めずに数え続けていた。腕B の費用 0.1％ は5分足の中央値に近いが小さい株では甘い＝判定が出たら売買代金・株価ごとに並べてから使うかを決める。J4F F2・F4・J4G F6 は理由が費用によらないのでそのまま
- 📌 **次の候補（オーナーに諮る）**：費用を「5分足の見積もりと日足の見積もりの間」で幅を持たせて、安く寄った株の戻り（J13・J14・J18 の G3/G4・P2）を数え直す＝判定にせず、どちらの費用でもプラスなら前向き（J13F 腕B）を待つ。または、オーナーが寄り前の板の売り買いの差を J10b と同じように記録する（本当の費用を知るいちばん確かな方法）

## 🔬 2026-10-08 朝: J29 安く寄った株の戻りは、軽い費用で数えても最近はプラスにならない（オーナー「一応登録して続けてください」）

- **J29**（`PILLAR_PREREG.md`「J29」・`bounce_range_lab.py`・`bounce-range-lab.md`・目隠しではない数え直し）＝D1 その銘柄だけ −1％以下／D2 窓 −1％以下／D3 窓 −3％以下を寄りで買う形を、重いほう（J24）と軽いほう（J24 × J28 の比）の2つの費用で、3つの時代で
  - **3つとも ✕**（重いほうでは全時代マイナス・軽いほうでも3つの時代そろってプラスにならない）
  - **戻りは時代とともに細る**：D3 の費用前 +0.87％（2006〜2016）→ +0.63％（2016〜2023）→ +0.30％（2024〜2026）
  - 最近（E3）は軽いほうの費用でも D1 −0.06％・D2 −0.14％（幅もまるごとマイナス）・D3 −0.00％
  - 読むだけ：1億円未満の株は 2016〜2023 なら軽いほうでもプラス（D3 +0.66％）だが最近は +0.11％
- **使い方**：売買の決まりは変えない。J13F 腕B は検証中のまま判定まで数える（腕B の費用 0.1％ は J29 の軽いほうより軽い＝プラスが出たら売買代金ごとに J29 の費用で並べてから使うかを決める）
- 📌 **日本株の朝のまとめ**：「寄りで買わない」目印（A・B・C）は時代を越えて強い。買い側は、安く寄った株の戻りも、急落を拾う形も、最初の5分の下げのあとも、**費用を軽く見ても最近は残らない**。買い側を探すなら、寄り付きの外（前の日の引けまで・別の時間帯）や別の市場を見るのが次の筋

## 🧹 2026-10-08 朝: CLAUDE.md を 130KB → 67KB に（研究ラボの行を `RESEARCH_LABS.md` へ）

- **きっかけ**：10/8 06:11 の signal-lab-daily が **文脈あふれ（autocompact thrashing・47手目）で失敗**＝研究日誌 #121 は出ず、トラッカーの集計（見込みなしの12本を含む）も入っていない。手元で `signal_lab_tracker.py update` を再現すると正常（EXIT 0・見込みなし12本）＝コードの不具合ではない
- **原因の見立て**：CLAUDE.md が上限 32KB の約4倍（10/3 85KB → 10/7 130KB＝研究ラボの行を足し続けた）。CLAUDE.md はすべてのセッションと予約の頭に入り、signal-lab-daily は手順⑤でもう一度読む＋`signals-log.json`（44MB）も読む
- **やったこと**：研究ラボ・前向きの50行と、保留中の自動売買（AT・LP）の2行を `RESEARCH_LABS.md` にそのまま移し、CLAUDE.md には案内の1行。SYNC禁忌の研究ラボの出力の並びも `*-lab.*`・`*-forward.*` の形に縮めた（正しい一覧は `check_site_consistency.SYNC_FORBIDDEN`）
- 🚨 **これから**：新しいラボ・前向きは `RESEARCH_LABS.md` に1行（CLAUDE.md には書かない）。🆕 同日もう一段＝「SYNC_FILES の禁忌」「保守ツール」の2節を **`OPERATIONS.md`** にそのまま移し、CLAUDE.md には要点の短い版（push 禁止の原則・主な禁忌・レーンを足したときの登録・固定の検査は編集しない・robots）＝**CLAUDE.md 130KB → 36.8KB**。SESSION_HANDOFF.md は約355KB（上限 30KB）のまま＝古い節を SESSION_ARCHIVE.md へ退避するのが次の候補
- 📌 signal-lab-daily の今日の分はやり直していない（次は 10/9 06:10）。やり直すならオーナーの判断で予約を手動で動かす

## ⏹ 2026-10-07 夜(3): 見込みなしで止める決まり（オーナー「検証中リストは増えすぎても見づらくなるので、見込みがないと思ったら検証済みリストに移動させてください」）

- **決まり**＝`PILLAR_PREREG.md`「見込みなしで止める決まり」。止めるだけで良い判定（昇格・プラスを確認）には使わない＝偶然の当たりは増えない
  - **① 仮説（自動）**＝`signal_lab_tracker.futility`：N≥300 なのに平均Rの95%の幅の良い側の端でも 0.10R に届かない／登録60日以上で最初の判定まで2年超 → `status="retired"`（⏹見込みなし・`retired_at`・`retire_reason`・戻さない・逆向きの登録なし）。止めない＝判定できる回数で期待どおりにはっきり出ているもの・昇格の連続の途中・対（pair）のもの。反証にも `rejected_at` を残すようにした
  - **② 前向きの腕（人が決める）**＝`verified_list.RETIRED` に1行（src・id・on・n・cat・name・reason・evidence）。根拠は結果の出たほかの検証だけ（その前向きの途中の数字は見ない）・判定まで半年以上のもの。前向きの記録は書き換えない＝本当の判定が出たらそちらが優先
- **今回止めたもの**：J4F F2・J4G F6（窓 +3％以上の寄り買い＝J13/J14/J15/J18/J22 で戻されやすい・判定まで4〜5年）／J4F F4（前の日 +5％以上＝J16/J20・約6年）／J13F 腕B（安く寄った株の戻りは銘柄ごとの費用で消える＝J19/J24）。**仮説10本は明朝 06:10 の signal-lab-daily の集計で ⏹ になる見込み**（小さすぎる8本＝全銘柄・壁なし・壁なしの買い・買い全般4時間足・ランク普通・金銀・もみあいの逆張り買い・下降中の売り〔どれも gate・下の端 −0.025〜−0.072R〕／遅すぎる2本＝指数の逆張り買い日足・ダブルボトム×高値ブレイク）
- **載る場所**：検証済みリスト（`verified-list.md`）の「⏹ ストップ」（腕・理由に「見込みなし」）と新しい節「🧪 シグナルの条件（仮説）の採点で終わったもの」（⛔反証＋⏹見込みなし）／公開の検証中リストの各市場の最後「⏹ 検証済みリストへ移したもの」（やさしい言葉・番号なし）／研究の地図の「⑤ 終わった検証」に「終わり方」の列／番付の「⚰️ 引退」
- 📌 **これから**：ほかの検証の結果が出た日に、関係する前向きを洗い出して②を決める（`RETIRED` に1行＋PREREG に追記）。テスト＝`tests/test_retire.py`

## 📋 2026-10-07 夜(2): 検証中リストのページを公開（オーナー「検証中のものはすべて検証中リストに入れてサイトに公開・日本株・FX で分けて見やすく」）

- **`research-list.html`（📋 検証中リスト）**＝研究の地図（track-record.html#map）と同じデータを市場ごとに並べ直した公開ページ。🇯🇵 日本株（寄り付きの前向き5本＋寄り前の気配の記録＋株主優待の準備）／💱 為替（FX）（4時間足の仮説 約5本・為替だけの前向きは無い＝ロンドン時間などは止めた、と明記）／📈 株価指数・先物（月末月初の前向き＋仮説 約6本）／🪙 金・銀・原油・ビットコイン（仮説 約9本）／🧭 すべての市場に共通（仮説 約44本・出口・環境・組み合わせ）
- 作り方＝`research_map.build_list_page`（`market_of` が仮説の条件から市場を決める・前向きの検証は `collect_studies` の各行の `cat`）。`generate_track_record_page.py` が track-record.html と同じ回に書き出し、technical-alerts.yml が4時間ごとに commit（SYNC禁忌）。トップの研究の帯に「📋 検証中リスト（日本株・為替など）」・地図のタブ・sitemap からリンク
- 📌 **新しい前向きの検証を足したら、`research_map.collect_studies` に `cat`（jp／fx／index／commodity／all）付きで1件足す**（足さないとどちらの一覧にも出ない）。テスト＝`tests/test_research_map.py`（市場の仕分け・やさしい日本語・ナビ・免責・記号を出さない）

## 🧪 2026-10-07 夜: J24＝費用を直しても結論は変わらない／J25＝相場全体が安く寄った朝の深い下げは上向きだが見えない・前向き J25F 開始（オーナー「一二を登録して続けてください」）

- **J24**（`cost_recount_lab.py`・`cost-recount-lab.yml`・PREREG「J24」・目隠しではない数え直し）＝費用を「窓で平均してから平方根」に直した。費用の中央値＝全体 約0.5〜0.6%（元 0.74〜0.76%）・−3%以下まで下げた朝 0.46〜0.68%（元 1.04〜1.28%）・10億円以上 0.40%（元 0.78%）
  - **J19**：2006〜2016 で形が選べた（窓 −3%以下 × 前日 −5%以下）が、2016〜2023 +0.51%（幅が0をまたぐ・後半マイナス）・2023〜2026 −0.22%・9:30 −1.65% ＝ **費用で消える**（元の「選べる形なし」と同じ結論）
  - **J23**：−2〜−6% は ✕（9:30 −0.92〜−1.05%・10:00 −0.72〜−1.05%）・−8%／−10% は △ 9:30 だけ下・−15% は見えない＝**指値で急落を拾って 9:30／10:00 に売る形は、費用を軽く見積もってもマイナス**
- **J25**（`market_dip_lab.py`・`market-dip-lab.yml`・PREREG「J25」）＝相場全体が安く寄った朝（全銘柄の窓の中央値 −0.5%以下・寄りの時点で分かる）に前日比 −5／−8／−10% で拾い大引けで売る。**判定（2006〜2016・2,651朝中275朝）＝3つとも見えない**：Q2（安く寄った朝 − それ以外）+0.58／+0.80／+0.97%・Q1（費用後）−0.32／+0.11／+0.46%・99.17%の幅がどれも0をまたぐ
  - 読むだけ：2016〜2023 の日足（−10%：安く寄った朝 +0.81%・勝率53% 対 それ以外 −0.62%）・10:00（−10%：+1.00%・勝率62%・24朝）でも同じ向き。9:30 は安く寄った朝が3朝しかない
  - **J25F**（`market_dip_forward.py`・`market-dip-forward.yml`・平日 08:19 JST＋12:49 保険）＝10/8 以降の朝の寄り→9:30 で数える。安く寄った朝が **30朝**に届いた日に1回だけ判定（2006〜2016 は約10%・最近は約5%の朝＝1.5〜3年）。検証済みリスト（SOURCES）・研究の地図・automation-health（96時間）に登録
  - 📌 まとめ：**急落を指値で拾う形は、どの深さ・どの費用の見積もりでも 9:30／10:00 まででは勝てていない**。望みが残るのは「相場全体が安く寄った朝の深い下げ（大引けまで持つ形）」だけで、これは前向きで数え続ける

## 🧪 2026-10-07 夕(3): J23＝寄りのあとに急落した株は、何％で反転するか（オーナー「そしたら逆に寄りで急落した銘柄が反転して急騰したときに、何パーセント下がったときに反転するのか調べてください」）

- **J23**（`dip_lab.py`・`dip-lab.yml`・PREREG「J23」）＝深さ＝前日比の安値。主 9:00〜9:30（5分足 37朝）／確かめ 9:00〜10:00（1時間足 446朝）／長い期間 1日（日足 2016-11〜2023-09・1,682日・読むだけ）。**結果（`dip-lab.md`・10/7 16:53）**
  - **反転した株の底**（前日比 −3%以下から安値から +3%以上戻した株）：深さの中央値 **−5.0%**（9:30）／−5.7%（10:00）／−4.9%（日足）・半分が −3.8〜−7.3% に散らばる＝**決まった深さは無い**。寄り値からは中央値 −2.8%。**底の 69% は 9:00〜9:10 の5分足**（9:00 の足 32%・9:05 の足 37%）
  - **深さごとの戻り方**（9:30）：−3〜−4% まで下げた株で +3%以上戻したのは 6.9%（ほぼ安値で終わった 41.5%）→ −7〜−10% で 24.9% → −10〜−15% で 35.7%。安値からの戻りの中央値 +0.7% → +2.4%。**前日の終値まで戻したのはどの深さでも5%以下**（10:00・日足も同じ形）
  - **判定（指値で拾って窓の終わりに売る・登録した費用）**：−2〜−8% は **✕ 9:30 と 10:00 の両方で費用後マイナス**（−0.9〜−1.6%）・−10% は △ 9:30 だけ下・−15% は見えない（9:30 は65回）。**費用前**は浅い指値はほぼ0、深いほど良い（−8%：9:30 +0.32%・10:00 +0.62%・大引け +0.61%／−15%：+1.0%・+1.7%・+1.4%）
  - 読むだけ：**相場全体が下げた朝（全銘柄の安値の中央値 −1.5%以下）の深い下げは戻りやすい**（10:00 の −15%：費用後 +2.32%・勝率 71%・424回／それ以外の朝 −0.71%。日足も同じ向き）。寄りで指値より下に開いた朝は、寄りのあとに付いた朝より良い（その銘柄だけ寄りのあとに下げ続ける株は戻りにくい）。売買代金10億円以上は費用後でより悪い
  - ⚠️ **費用の見積もりが重すぎる疑い**：J19 と同じ Abdi & Ranaldo（2日ごとの値を0で切ってから平均＝値動きの大きい株ほど上に偏る）で、急落する株の往復の費用が平均 約1.1〜1.3%・売買代金10億円以上でも重い。判定は登録どおり ✕ のまま。J19 の「費用を引くと消える」もこの見積もりに頼っている
  - 📌 オーナーに諮ること：①費用の見積もり方を、偏りの小さい形（値を0で切る前に平均する形など）で事前登録して J19・J23 の費用だけ数え直すか（結果を見たあとの直しになるので、新しい節で・判定は別に扱う）②「相場全体が下げた朝の深い下げ」を、まだ使っていない 2006〜2016年の日足と前向きで確かめる J24 を登録するか

## 🧪 2026-10-07 夕(2): J22＝9:00〜9:30 に上がった株と下がった株、それぞれの法則（オーナー「9時から9時半までの間に上がった銘柄と下がった銘柄で分けて、それぞれの法則性を見つけてください」）

- **J22**（`open30_lab.py`・`open30-lab.yml`・PREREG「J22」）＝東証の全上場の朝を寄り値 → 9:30 で分け、寄りの時点で分かる特徴14を「特徴あり − 比べる相手」で数えた。主＝5分足の 37朝（2026-08-10〜10-05・131,321行・寄り→9:30）／確かめ＝それより前の1時間足の 446朝（2024-10〜2026-08・寄り→10:00。表の「約3年」は誤記）。**結果（`open30-lab.md`・10/7 16:12）**
  - 全体：9:30 までに上がった 39.8%・下がった 41.8%・変わらず 18.4%（300円未満は変わらず 36%＝呼値）。平均 +0.01%・費用後 −0.09%
  - **✅ 法則（両方で同じ向き）**：下がりやすい＝**F1 その銘柄だけ +1%以上高く寄る**（−0.29%・上がった 32%／下がった 55%）・**F7 前日の売買代金が20日平均の5倍以上**（−0.28%・35%／50%）・**F9 前日が高値引け**（−0.09%・上がった 29%＝上がりにくい・変わらずが多い）／上がりやすい＝**F2 その銘柄だけ −1%以下安く寄る**（+0.27%・52%／36%。ただし J19 で銘柄ごとの売り買いの差を引くと消える）
  - △ 10:00 だけ：F3 前日 +5%以上（下）・F5 25日線 +15%超（下）・F10 前日の上ヒゲ（上・+0.06%）／見えない：F4 前日 −5%以下・F6 25日線 −15%以下・F8 値幅8%以上・F11 52週高値・F12 52週安値・F13 低位株・F14 売買代金10億円以上
  - **値動きの形**：上がった株の 69% は 9:00〜9:05 の足で30分の安値（寄り底 47%）／下がった株の 73% は 9:00〜9:05 の足で高値（寄り天 50%）。**最初の5分の向きと 9:30 の向きが同じなのは約52%＝最初の5分では決まらない**
  - **W1・W2（兆し・60日だけ）**：最初の5分で +1%以上 → 9:05→9:30 は下がった 70%・平均 −0.94%／−1%以下 → 上がった 64%・+0.68%＝戻りやすい。⚠️ 9:05 の値は1回の約定＝板の薄い株は売り買いの差で見かけ上大きく出る（J19 と同じ落とし穴）＝使う前に費用の確かめが要る
  - 朝の地合い（読むだけ）：火曜は上がった株の割合が低め（9:30 36%・10:00 39%）。相場全体の窓 ≧ +0.5% の朝は 9:30 の期間に0朝
  - 📌 オーナーに諮ること：①F7（前日の売買代金の急増）を点検表⑤「寄りで買わない」に足すか（J21 の L5 とも同じ向き・足すなら前向きの登録とセット）②W1・W2 と F2 を費用込み（Abdi & Ranaldo・売買代金10億円以上に限る形も）で確かめる J23 を登録するか

## 🧪 2026-10-07 夕: J21＝主戦場から地雷を外しても、残りを寄りで買う手にはならない（オーナー「J20の条件で…地雷銘柄を見つけて排除した場合の勝率を確認してください」）

- **J21**（`landmine_lab.py`・`landmine-lab.yml`・事前登録 PREREG「J21」）＝主戦場（前日 +5%以上 × 前日の売買代金10億円以上・翌朝の寄りで買う）から、候補9つのうち **2006〜2016年だけで決めた地雷**に当てはまる朝を外し、残りを 2016〜2023（寄り→大引け）・2023〜2026（寄り→10:00）で1回だけ確かめた。**結果（`landmine-lab.md`・10/7 15:31）**
  - 地雷に決まったのは5つ＝**L1 その銘柄だけ +1%以上高く寄る／L2 過熱（25日線 +15%超）／L3 連騰（4日以上）／L4 前日 +15%以上／L5 前日の売買代金が20営業日平均の5倍以上**（主戦場の 57〜67% を外す）。地雷にならなかった＝L6 上ヒゲ・L7 高値引け・L8 52週高値・L9 その銘柄だけ安く寄る
  - **勝率（費用後プラスの割合）と平均**：2006〜2016（地雷を決めた時代）ぜんぶ 42.8%・−0.44% → 残り 48.3%・+0.06%／**2016〜2023 ぜんぶ 43.2%・−0.47% → 残り 46.2%・−0.13%**（外した地雷 41.7%・−0.64%）／**2023〜2026 の 10:00 ぜんぶ 42.6%・−0.28% → 残り 42.6%・−0.18%**／5分足の 9:30（60日分）ぜんぶ 47.2%・+0.03% → 残り 48.9%・−0.07%（外した側が +0.09%＝少ないので読むだけ）
  - 確かめ：**C1 地雷の見分け（残り − 外した）＝△ 片方の時代だけ**（2016〜2023 +0.52%・幅 +0.35〜+0.69% ✅／2023〜2026 +0.15%・幅が0をまたぐ）／**C2 残りの費用後 ＞ 0＝見えない**（2016〜2023 −0.13%・幅 −0.29〜+0.03%／2023〜2026 −0.18%・幅 −0.37〜−0.01%＝まるごとマイナス）
  - 📌 意味：**地雷を外すと「より悪い朝」を避けることはできる（昔の2つの時代）が、残りもまだ費用に負ける＝勝率は5割に届かない**。主戦場を寄りで買う手は、地雷を外しても作れない。点検表（`MY_TRADING_RULES.md`）は変えていない。L4（前日 +15%以上）・L5（売買代金の急増）は2006〜2016で地雷・2016〜2026 でも同じ向き（読むだけ）＝点検表の「寄りで買わない」に足すかはオーナーの判断（足すなら前向きの登録とセットで）
  - ⚠️ L1〜L4・L9 は J20 で 2016〜2026 の向きを見ていた＝C1 は完全な目隠しではない／いま上場している銘柄だけ／勝率は判定に使っていない（平均で判定）

## ✅ 2026-10-07 午後: オーナー決定「1と2を登録して続けてください」＝点検表に「寄りで買わない」目印・J17F 前向きを開始

- **① 点検表**：`MY_TRADING_RULES.md` 日本株の節に **⑤ 寄り付きのゲート**を追加＝**A その銘柄だけが全体より +1%以上高く寄る → 寄りで買わない**／**B 前の日 +5%以上でさらに今朝もその銘柄だけ +1%以上高く寄る → 寄りで買わない（いちばん強い・大きい株でも）**。どちらも3つの時代（2006〜2016・2016〜2023・2023〜2026）で同じ向き。注意書き（前日 +5%以上だけ・前日上げ株の安い寄り＝時代で消える）と「拾う側には使わない（J19）」も書いた。全体の窓は TOPIX か日経平均の寄りの上げ幅で代用・+1% ぎりぎりは買わない側
- **J20**（`main_field_lab.py`・`main-field-lab.yml`）＝点検表の**主戦場（前日 +5%以上 × 売買代金10億円以上）を翌朝の寄りで買うこと自体**が3つの時代でどうか。**結果（`main-field-lab.md`・10/7 14:51）＝「3つとも同じ向き」は無し・3つの問いが「△ 2つの時代（下）」**
  - Q1 主戦場を寄りで買う（費用後）＝E1 −0.44%・E2 −0.47%（寄り→大引け・21年中19年がマイナス）・E3 寄り→10:00 −0.28% だが**5分足の寄り→9:30 は +0.03%（1,070回・60日分だけ）＝オーナーの 9:30 手じまいの時間では確かめられない**
  - Q2 A・B に当たらない主戦場（今朝その銘柄だけの窓 ±1%未満）＝E1 −0.15%・E2 −0.13%（幅が0をまたぐ）・E3 −0.29%（9:30 −0.14%）＝**どの時代もプラスではない**（寄りで買ってよい側とは言えない）
  - Q3 過熱（25日線 +15%超）あり−なし＝E1 −0.88%・E2 −0.55%・E3 −0.13%（見えない）／Q4 連騰（4日以上）＝E1 −0.64%・E2 −0.30%・E3 +0.07%（見えない）＝**点検表②の危険フラグは大引けまで持つなら昔の2つの時代で効く・最近の 10:00 までは見えない**
  - 読むだけ：前の日 +15%以上（10億円以上）は費用前で E1 −1.64%・E2 −1.48%・E3 −0.62%
  - 📌 意味：**主戦場を寄りで買って大引けまで持つのは、2006〜2023年の2つの時代とも負けやすい**。オーナーの 9:30 手じまいの時間では、データ（5分足60日）が足りず言えない＝点検表の主戦場の節は変えない（前向きは J4G の F5〔人気急上昇の上位20を寄り→9:30〕が近い形を数えている）
- **② J17F**（`prevgap_forward.py`・`prevgap-forward.yml`・平日 08:07 JST＋12:37 保険）＝目印A・B を **2026-10-08 以降の朝だけ**で寄り→9:30。250営業日で1回だけ判定（97.5%の幅）。ストップなら点検表から外すかをオーナーに諮る。検証済みリストの「🔎 目印」・研究の地図・automation-health（96時間）に登録。最初に数えるのは 10/9 朝の回（10/8 の朝）

## 🧪 2026-10-07 朝: J14＝窓の戻しは昔の7年でも4つとも同じ向き／J15＝効くのは「その銘柄だけの窓」／J16＝前の日 +5%以上は今朝ふつうに寄っても下げやすい／R6＝ほかの国の月末月初は差なし／J17＝2つの目印は重なると最も弱い（大きい株でも）／J18＝2006〜2016年でも6つ中4つが同じ向き／J19＝安く寄った株の戻りは費用で消える／J20＝主戦場を寄りで買って大引けまで持つのは2つの時代で負けやすい

- **値段の置き場が動いた**：jp-bars-cache を2回（10/7 08:57 の5年版＝配線の確かめ・09:21 の10年版）。どちらも3,700銘柄・取れなかった銘柄0・8台で5.5〜10分（[run 37550043857](https://github.com/invest-ai-info/marketwatch-ai/actions/runs/37550043857)・285MB・日足808万本）。**点検は J14 が1分・J15 が4分、本番も数分**（以前は1本約45分×2）
- **J14**（`gap-history-lab.md`・J13 が見ていない **2016-11〜2023-09**・日足の寄り→大引け・1,688営業日・5,214,264回・3,492銘柄）＝**4つとも「✅ 昔の期間でも同じ向き（J13 を確かめた）」**
  - G1 窓 +1%以上 − ふつう **−0.27%**（98.75%の幅 −0.35〜−0.21%）／G2 +3%以上 **−0.78%**（−1.09〜−0.52%）／G3 −1%以下 **+0.25%**（+0.12〜+0.39%・費用後 +0.13%）／G4 −3%以下 **+0.65%**（+0.14〜+1.20%・費用後 +0.53%）。前半後半とも同じ向き
  - **2016〜2023 の8年とも** G1 はマイナス（−0.21〜−0.32%）・G3 はプラス（+0.14〜+0.45%）＝一時のものではない
  - ⚠️ 売買代金10億円以上では弱い（高く寄った −0.14% 対 ふつう −0.03%・安く寄った +0.01%）＝**強いのは売り買いの差が大きい小さい株**（1億円未満：−0.44%／+0.37%）。安く寄った株を拾う側は、実際の費用で残るか分からない。⚠️ いま上場している銘柄だけ（生き残りの偏り）
- **J15**（`gap-split-lab.md`・J13 と同じ朝のうち1時間足のそろう 2024-10〜2026-10・483営業日）＝**効くのは「その銘柄だけの窓」**
  - K1 その銘柄だけの窓 +1%以上 **−0.31%**（−0.38〜−0.24%・9:30 も −0.29%）＝戻されやすい／K2 −1%以下 **+0.24%**（+0.16〜+0.33%・9:30 +0.28%）＝戻りやすい
  - K3 相場全体の窓 +0.5%以上の朝（全体と一緒に動いただけの銘柄）**+0.08%**（−0.10〜+0.27%）＝見えない（むしろ少しプラス）／K4 全体 −0.5%以下の朝 **−0.12%**（−0.40〜+0.13%）＝見えない（むしろ続けて下げ気味）。全体の窓の朝は30日・28日しかない
  - 📌 意味：**米国が上げて全体が高く始まった朝に、全体と一緒に高く始まった銘柄は特に不利ではない。不利なのは「全体より1%以上高く始まった銘柄」**。全体が安く始まった朝の「安く寄った」は戻りを期待しにくい
- **J16**（`prevday_lab.py`・`prevday-lab.yml`）＝前の日に大きく動いた株（±5%）が今朝ふつうに寄った（窓 ±1%未満）とき、寄りのあとは続くか戻るか。昔（2016〜2023・寄り→大引け）と最近（2023〜2026・寄り→10:00）の両方で数え、両方そろったときだけ兆し。**結果（`prevday-lab.md`・10/7）＝前の日 +5%以上は「✅ 昔と最近の両方で同じ向き（下げやすい）」・前の日 −5%以下は見えない**
  - M1 昔（寄り→大引け）差 **−0.20%**（98.75%の幅 −0.30〜−0.10%・57,113回・その組の費用後 −0.32%）／M3 最近（寄り→10:00）差 **−0.38%**（−0.50〜−0.26%・18,434回・費用後 −0.48%・5分足の寄り→9:30 も −0.23%）。前半後半とも同じ向き・**2016〜2026 の11年とも上げた側の差はマイナス**（2018 は −0.02% とほぼ0）
  - 前の日 +10%以上はさらに弱い（昔 −0.36%・最近 −0.69%）。M2・M4（前の日 −5%以下）＝差 +0.08%／−0.03%・幅が0をまたぐ＝見えない
  - ⚠️ 売買代金10億円以上では弱い（前日 +5%以上 −0.06% 対 ふつう −0.02%）＝J14 と同じく**強いのは小さい株**（1億円未満 −0.32%）。いま上場している銘柄だけ・空売りは数えない
  - 📌 意味：**窓を外しても「昨日大きく上げた株を今朝寄りで買う」は不利**（窓の戻し J13〜J15 とは別の効き方＝前の日の値動きそのもの）。前向きの登録はまだ（作るならオーナーの了承のあと）
- **R6 ほかの国の月末月初**（`intl-tom-lab.md`・10/7 09:48・登録どおり UTC 10/7 に1回だけ）＝**差なし**（7つまとめて1,491回・費用後 +0.000%・95%の幅 −0.28〜+0.29%・ふつうの日との差 −0.014%・p 0.537）。前半 −0.04%／後半 +0.04%。指数ごとは読むだけ（香港 +0.27% が目立つが後から選ぶと後付け）。→ 登録どおり **R3F はそのまま続けるが「月末月初は国を越えて残る癖」とは言わない**（検証済みリストに載った）
- **J17**（`prevgap_lab.py`・`prevgap-lab.yml`）＝J15 と J16 の2つの目印を同じ朝に重ねると足し算になるか。**結果（`prevgap-lab.md`・10/7 09:57）＝3つとも「✅ 昔と最近の両方で同じ向き（下げやすい）」**
  - **重なる（前の日 +5%以上 かつ 今朝その銘柄だけ +1%以上高く寄った）＝いちばん弱い**：昔（寄り→大引け）**−0.94%**（費用後 −1.04%・36,920回）／最近（寄り→10:00）**−0.65%**（費用後 −0.75%・10,977回）。ふつう×ふつうはほぼ0
  - N1（高く寄った朝の前日上げ）昔 −0.57%・最近 −0.34%（9:30 −0.19%）／N2（前日上げた株の高い寄り）昔 −0.74%・最近 −0.24%（9:30 −0.28%）。重なりの上乗せは昔 −0.39%（足し算より悪い）・最近 +0.06%（ほぼ足し算）
  - **ぶつかる（前の日 +5%以上なのに今朝その銘柄だけ安く寄った）＝ふつうなら戻りやすい安い寄りの戻りが消える**：N3 昔 −0.20%（+0.09% 対 +0.29%・費用後 −0.01%）／N6 最近 −0.29%（−0.04% 対 +0.26%・費用後 −0.14%・9:30 −0.08%）
  - ⚠️ **J14・J16 と違い、売買代金10億円以上でも強い**（重なり：N1 −0.88%・N2 −0.84%・N3 −0.34%・1万回前後）＝大きい株でも効く目印
  - 読むだけ（判定していない・後から選ぶと後付け）：前の日 −5%以下で今朝その銘柄だけ安く寄った朝は戻りが大きい（昔 +0.58%・最近 +0.38%）。確かめるなら前向きで別に登録
  - 📌 意味：**寄りで買わない目印は「その銘柄だけ +1%以上高く寄る」「前の日 +5%以上」の2つで、重なると最も弱い。前の日 +5%以上の株の安い寄りは「押し目」に見えても戻りにくい**。前向きの登録はまだ（作るならオーナーの了承のあと）
- **J18**（`third_period_lab.py`・`third-period-lab.yml`）＝J15〜J17 の目印6つ＋新しい問い1つを、**まだ使っていない 2006〜2016年**で1回だけ（寄り→大引け）。値段の置き場の日足を全期間に広げた（`range=max` は月ごとの足が返った→ `period1`〔`from:1990`〕で取る・PREREG に追記・日足の最初 1999-05-06・3,700銘柄・398MB）。点検＝使えない年なし（始値＝終値の割合は基準の最大1.8倍）。**結果（`third-period-lab.md`・10/7 12:40・2,651営業日・640万朝・2,847銘柄）＝6つのうち4つが3つ目の期間でも同じ向き**
  - ✅ **P1 その銘柄だけ +1%以上高く寄る −0.39%**（11年とも −0.33〜−0.48%）／✅ **P2 その銘柄だけ −1%以下安く寄る +0.50%**（費用後 +0.37%・11年ともプラス）
  - ✅ **P4 重なり（高く寄った朝の前日 +5%以上）−0.52%**／✅ **P5（前日 +5%以上の株の高い寄り）−0.75%**・どちらも**10億円以上でも −0.90%／−0.96%**
  - **見えない**：P3 前日 +5%以上だけ（今朝ふつう）−0.14%（幅 −0.31〜+0.04%）／P6 前日 +5%以上の株の安い寄り +0.06%（戻りは消えていない）
  - ✅ **P7 新しい問い（その銘柄だけ安く寄った朝の前日 −5%以下）+0.48%**（幅 +0.01〜+0.97%＝ぎりぎり・後半 +0.13%・年ごとにばらつく）＝1つの期間で判定しただけ・使う前に前向き
  - 📌 意味：**3つの時代（2006〜2016・2016〜2023・2023〜2026）でそろって残ったのは「その銘柄だけ高く寄る（戻されやすい）」「その銘柄だけ安く寄る（戻りやすい）」「前日 +5%以上と高い寄りの重なり（最も弱い・大きい株でも）」**。「前日 +5%以上だけ」「前日 +5%以上の株の安い寄り」は時代によって消える＝決まりにするなら注意書きつき
- **J19**（`bounce_cost_lab.py`・`bounce-cost-lab.yml`）＝安く寄った株の戻りが**銘柄ごとの売り買いの差**（Abdi & Ranaldo の見積もり・その朝より前の60営業日・下限0.1%）を引いても残るか。**結果（`bounce-cost-lab.md`・10/7 13:43）＝選べる形なし**（27通りとも費用後マイナス・いちばん広い形 2006〜2016 −0.64%／2016〜2023 −0.75%／2023〜2026 −0.88%）→ 検証済みリストへ（`--relist`＝数え直さずに欄を足す）
  - 戻り（費用前）は窓が深いほど・前の日 −5%以下ほど大きい（−3%以下・前日 −5%以下 +1.50%）が、見積もった費用も 1.0〜1.7% と大きい。**売買代金10億円以上では費用前の戻りが +0.1〜0.3% しかない**
  - ⚠️ 見積もりの偏り：10億円以上の株でも費用の中央値が 0.7〜0.8% と出た＝大きい株では重すぎる（この式は値動きの大きい日に上にずれる）。ただし大きい株は費用前の戻り自体が小さいので、実際の費用（0.1〜0.2%）でもほとんど残らない
  - 📌 意味：**安く寄った株の戻りは、売り買いの差が大きい株ほど大きい＝「売り買いの差の分の取り分」に近い**。オーナーが寄りで拾う使い方には向かない。寄りで買わない目印（高く寄る・重なり）は費用がかからない側なので、この結果の影響を受けない
- 📌 **まとめ（窓の研究 J10〜J15）**：「高く寄った株を寄りで追わない」は ①高値更新に限らない（J13）②昔の7年でも毎年同じ向き（J14）③効くのは**その銘柄だけが全体より高く始まったとき**（J15）。前向きは J13F（9:30・250営業日）が受け持つ。売買の決まりに入れるかはオーナー

## ⚡ 2026-10-06 深夜: 研究の加速＝値段の置き場（オーナー「研究ペースをもっと加速させてください」）

- 足かせ＝ラボ1本ごとに約3,700銘柄×3種類の足を Yahoo から取り直し（1回45〜60分・点検と本番で2回＝約2時間）。J11・J12・J13 は同じ値段を3回取り直していた
- **`jp_bars.py`＋`jp-bars-cache.yml`**＝8台で並列に取って（約8分）1つにまとめ、actions/cache に置く。ラボは `jp_bars.fetcher()` で読む（置き場が無ければこれまでどおり Yahoo）＝**ラボ1本が数分**。gap-lab・lows-trap-lab・highs-trap-small を対応済み。新しいラボはこの形で書く
- 使い方：ラボを回す日に jp-bars-cache を1回 → 各ラボの diag／本番（置き場は作った日のデータ＝出力に作成日時が入る）
- **日足は10年**（10/7・ラボが5年を頼めば作った日から数えて5年に切って返す＝これまでのラボと同じ入力）。最初の置き場（10/7 08:57・日足5年）は配線の確かめ
- **J14 を登録**（`gap_history_lab.py`・`gap-history-lab.yml`）＝J13 の「窓の戻し」を **J13 が見ていない昔の期間（2016-11〜2023-09）**の日足の寄り→大引けで確かめる＝前向き1年を待たずに得られる独立した確かめ。判定4つ（J13 と同じ向きか）
- **J15 を登録**（`gap_split_lab.py`・`gap-split-lab.yml`）＝窓の戻しは「その銘柄だけの窓」か「相場全体の窓（その朝の中央値）」か＝米国が大きく動いた翌朝に全体が高く寄ったとき、寄りで買うのも不利か。J13 と同じ朝＝仕組みを知る問い
- ⚠️ 加速しても決まりは同じ（結果を見る前に登録・1本ごとの多重検定の割り算・前向きで確かめる）。数える研究が増えるほど偶然の当たりも増える＝「兆し」は前向きの登録まで売買の決まりにしない

## 🧪 2026-10-06 夜: J13 窓を開けて寄った株＝**高く寄ると戻され、安く寄ると戻る**（全上場のすべての朝・高値更新に限らない）（オーナー「続けてください」）

- **J13**（`gap_lab.py`・`gap-lab.yml`・PR #190）＝J10・J11 の「窓が大きいほど寄り買いが負けやすい」は高値更新ならではか、どの株の朝にも言えるか。東証の全上場（3,700・取れなかった銘柄0）の**すべての朝 2,533,648回**（1時間足 2023-10〜2026-10・728営業日／5分足59日 208,818回）。diag（45分）→ 本番1回（[run 37456457607](https://github.com/invest-ai-info/marketwatch-ai/actions/runs/37456457607)・54分）。結果＝`gap-lab.md`
  - **G1 窓 +1%以上 − ふつう（窓 ±1%未満）＝−0.23%**（99%の幅 −0.31〜−0.11%・前半 −0.24%／後半 −0.21%・費用後 −0.34%〔ふつう −0.11%〕・寄り→9:30 も −0.26%）→ **高く寄ると戻されやすい（寄りで追わない方がいい兆し）**。年ごとも4年とも −0.17〜−0.30%
  - G2 窓 +3%以上 − ふつう＝−0.22%（幅 −0.62〜+0.27%）→ **見えない**。銘柄で引き直した幅は −0.29〜−0.16% と狭いのに、日で引き直した幅だけが広い＝+3% の窓は全体が大きく動いた日に固まる（J12 と同じ形）
  - **G3 窓 −1%以下 − ふつう＝+0.18%**（幅 +0.07〜+0.29%・前半 +0.25%／後半 +0.11%・費用後 **+0.07%**・9:30 も +0.15%）／**G4 窓 −3%以下＝+0.32%**（幅 +0.03〜+0.61%・前半 +0.44%／後半 +0.18%・費用後 **+0.21%**・9:30 も +0.33%）→ **安く寄ると戻りやすい（寄りで拾う側の兆し）**
  - **G5 高値更新ならではか＝−0.05%**（幅 −0.19〜+0.07%）→ **見えない＝J10・J11 の目印は高値更新に限らない「窓の戻し」**（高値更新の朝の G1 −0.27% 対 それ以外 −0.22% 相当）
  - 読むための表：寄り→10:00 の平均（費用前）と罠の割合（寄りから −1%以下）＝窓 −5%未満 +0.53%・27.9%／−5〜−3% +0.16%／−3〜−1% +0.14%／**ふつう −0.01%・12.3%**／+1〜+3% −0.24%・27.7%／+3〜+5% −0.15%・37.2%／**+5%以上 −0.34%・44.2%**（大引けまで持つと −0.71%）。売買代金ごと＝**小さい株ほど強い**（1億円未満：高く寄った −0.38%・安く寄った +0.26%／10億円以上：−0.08%・+0.11%）
  - 📌 意味：①**「窓 +1%以上で寄った株を寄りで追わない」はオーナーの 9:00〜9:30 のどの銘柄にも当てはまる材料**（売買の決まりに入れるかはオーナー）。②安く寄った株の戻りは、費用 0.1% のあとで +0.07%（−1%以下）／+0.21%（−3%以下）＝**薄い**。しかも強いのは売り買いの差が大きい小さい株（10億円以上は費用前 +0.11%）・後半は弱まっている（前半の半分ほど）＝**拾う決まりにするのは前向きで確かめてから**（事前登録の約束どおり）
  - ⚠️ 前向きの力の見積もり：G1 の幅（日で引き直し・99%）は728日で ±0.1%前後＝**60日なら ±0.35%程度（95%でも ±0.27%程度）**。1〜2か月の前向きでは0をまたぎやすい＝前向きに登録するなら**1年（約250営業日）**を目安に。J10F の B 組（目印あり1000回＝約45日で判定）は同じ理由で「ストップ」に倒れやすい（登録どおり数え、判定の読み方で注意する）
  - ✅ **J13F を登録**（オーナー「進めてください」＝前向きと毎日の自動実行の追加を了承）：`gap_forward.py`・`gap-forward.yml`（平日 07:53 JST・12:23 保険）・テスト7件。**2026-10-07 以降の朝だけ**・寄り→9:30。腕A＝窓 +1%以上 − ふつう（目印）／腕B＝窓 −3%以下を寄りで買い 9:30 手じまい（費用後・60営業日ごとにマイナスなら止める）。**250営業日で1回だけ判定**（早くて2027年秋）。1行ずつの取引は持たず合計だけ（銘柄は伏せた印）＝`verified_list` に `progress`・`marker_titles` の読み方を足した（今の一覧の出力は変わらないことを確かめた）
  - ✅ マージ後に手動で1回（[run 37467945798](https://github.com/invest-ai-info/marketwatch-ai/actions/runs/37467945798)・20分）＝3,700銘柄・取れなかった銘柄0・数えた朝0（10/7 より前なので正しい）・検証済みリストに J13F-A／B が載った。10/7 の朝は 10/8 の回から。10/8 の朝に `gap-forward.md` で「数えた朝 1営業日」になっているか確かめる

## 🧪 2026-10-06（続き）: R7 株価指数の朝の窓・夜の上げ＝4つとも差なし／J11＝J10 の罠の目印は小さい株でも強く出た／J12 安値更新の翌朝＝5つとも見えない（オーナー「その調子でどんどん研究を進めてください」）

- **R7**（`index_open_lab.py`・`index-open-lab.yml`・PR #183〜#185）＝JP225・US500 の CFD を MT4 で全自動にできる形を 1321.T・SPY の日足で。点検（check）で 1321.T の穴（2009〜2010年がまばら・2026-10-05 に1/100の分割が未反映・2017〜18年に値の付いていない日21）を見つけ、**損益を見る前に** PREREG 追記（点検の範囲・1321.T は 2011年から・値の付いていない日と12日超の穴を数えない）→ 本番1回
  - Q1 日本の窓を埋める向き 費用後 −0.005%（1,987回）・Q2 米国 −0.069%（95%の幅がまるごとマイナス＝**米国の朝の窓は続く向き**）・Q3 日本の夜の上げ +0.020%/晩（下限 −0.009%・前半後半とも・どの時期もプラス＝**惜しいが差なし**。1321.T の値上がりはほぼ全部が夜＝夜 +0.063%・昼 +0.002%）・Q4 米国の夜 +0.004%。→ 検証済みリストへ
  - 📌 Q3 を拾い直すなら、費用の前提を変える新しい登録が要る（今の結果を見て費用を下げて数え直すのは後付け）
- **J11**（`highs_trap_small.py`・`highs-trap-small.yml`・PR #186）＝J10 の目印（窓 +1% 以上）が、J10 が数えていない **3,302銘柄**（東証の全上場から約400を除く・取れなかった銘柄0）でも成り立つか。diag → 本番1回（[run 37427782489](https://github.com/invest-ai-info/marketwatch-ai/actions/runs/37427782489)・60分）。結果＝`highs-trap-small.md`
  - **Q0 そもそも**＝高値更新の翌朝に寄りで買い 10:00 に手じまい（費用後）**−0.22%**（97.5%の幅 −0.28〜−0.16%・81,366件・前半 −0.24%／後半 −0.20%・5分足の寄り→9:30 も −0.20%）→ **負けやすい兆し（9:30 も同じ向き）**。J10（約400銘柄）の −0.11% より強い
  - **Q1 窓 +1% 以上**＝目印あり−なし **−0.34%**（幅 −0.43〜−0.26%・13,985件 対 67,381件・前半 −0.33%／後半 −0.35%・目印ありの費用後 −0.50%／なし −0.16%・9:30 の差 −0.26%＝800件 対 4,586件）→ **罠の目印（入らない方がいい兆し）**。J10 の −0.15% の約2倍＝**小さい株ほど強い**（売買代金1億円未満 −0.45%・1〜10億円 −0.38%・10億円以上 −0.14%）
  - 読むための表：窓の区分ごとの寄り→10:00（費用前）＝窓 −1%未満 +0.10%・罠の割合 27.4%／−1〜+1% −0.09%・19.5%／+1〜+3% −0.33%・34.5%／**+3%以上 −0.65%・47.8%**（ふだんの日の罠の割合 15.1%）。ほかの目印（判定しない）＝前の日の高値の上で寄る −0.19%・前の日 +5% 以上 −0.20%・上ヒゲ +0.09%
  - 📌 意味：サイトの高値更新の一覧（全上場）は、**翌朝に高く寄った銘柄ほど寄りで買うと負けやすい**、という J10 の兆しが別の銘柄の集まりでも同じ向き・より強く出た。ただし過去の1回の数え＝売買の決まりにはしない。**確かめは J10F（前向き）の B 組（サイトの一覧そのもの・目印あり1000回で判定）**。B 組の目印ありは過去の頻度から1日約19件＝**約2〜3か月で判定に届く見込み**
  - ⚠️ 小さい株は売り買いの差が 0.1% より大きい＝Q0 の費用後は実際にはもっと悪い（Q1 は差なので費用は消える）。±25% 超で捨てた値 1,827
- **J12 安値更新の翌朝**（`lows_trap_lab.py`・`lows-trap-lab.yml`・PR #187）＝サイトの**安値の側**（全上場3,700）で、安値更新の翌朝に寄りで買うと戻るか・まだ下がるか（落ちるナイフの見分け）。diag（46分・取れなかった銘柄0）→ 本番1回（[run 37440623562](https://github.com/invest-ai-info/marketwatch-ai/actions/runs/37440623562)・48分）。結果＝`lows-trap-lab.md`
  - **5つとも「見えない」**（99%の幅・日と銘柄の広いほう・54,807件・724営業日）：Q0 そもそも 費用後 +0.12%（幅 −0.27〜+0.61%・9:30 は −0.06%）／Q1 窓 −1%以下 差 −0.23%／Q2 前の日の安値の下で寄る −0.32%／Q3 下ヒゲ −0.23%／Q4 前の日 −5%以下 +1.20%（幅 −0.45〜+2.28%）
  - **なぜ幅が広いか**＝銘柄で引き直した幅はどれも狭い（例 Q0 +0.10〜+0.14%・Q4 +1.11〜+1.29%）のに、**日で引き直した幅だけが広い**。安値更新の **69%（37,690件）は「その日に101銘柄以上が安値を更新した日」＝相場全体が崩れた日**に集まり、翌朝の結果は**相場全体が戻るかどうか**でほぼ決まる（全体が大きく戻った朝・続けて下げた朝の少数の日が平均を動かす＝どの日かは集計に残していないので推測）。独立した回数は「崩れた日の数」しかない＝事前登録どおり安全側で「見えない」
  - 📌 意味：**安値の一覧から形（窓・ヒゲ・前の日の下げ）で選んでも、翌朝の寄り買いの結果は相場全体の翌朝しだい**＝個別の形の目印はこの物差しでは使えない。読むための表：罠の割合（寄りから −1%以下）は安値更新の翌朝 19.9%・ふだんの日 15.5%
  - 候補（未登録・オーナーの判断待ち）：その朝の相場全体の動きを引いた「銘柄だけの値動き」で目印を数える J12b。⚠️ 銘柄で引き直した幅（＝銘柄どうしの差に近い）をもう見てしまったので、過去のデータで数え直すのは半ば後付け＝やるなら前向きで

## 🧪 2026-10-06: J10 高値更新の翌朝の「罠」＝**窓 +1％ 以上で寄る**が罠の目印（オーナー「これで罠銘柄が見分けられるかどうかを分析してください」）

- きっかけ＝オーナーが朝の楽天 MarketSpeed の画面（高値更新7銘柄の 8:57 の板・9:10/9:20/9:30・3分足）を送ってくれた。**8:57 の気配は寄り値ではなかった**（7銘柄とも寄りまでに前日終値の方へ縮んだ・窓の大きさの平均 0.92％→0.29％・寄り値は3分足の画素から読んだ）。この1日は仮説づくりに使い、判定から外した
- 事前登録＝`PILLAR_PREREG.md`「J10」（＋追記＝diag で1時間足が約3年分返ったので日足を5年にして年初来の期間をまるごと覆う）・`highs_trap_lab.py`・`highs-trap-lab.yml`（手動）・テスト13件。PR [#178](https://github.com/invest-ai-info/marketwatch-ai/pull/178)・[#179](https://github.com/invest-ai-info/marketwatch-ai/pull/179)。結果＝`highs-trap-lab.md`（[run 37398874189](https://github.com/invest-ai-info/marketwatch-ai/actions/runs/37398874189)）
- **結果**（1時間足 2023-10〜2026-10・17,782件・寄り→10:00／確かめ＝5分足57日・783件・寄り→9:30。99％の幅・日と銘柄の広いほう）
  - **Q0 そもそも＝負けやすい兆し**：費用後 −0.11％［−0.20〜−0.03］・前半後半とも・9:30 は −0.32％。ただし費用前の 10:00 は −0.01％＝**負けの大半は費用**（9:30 は費用前でも −0.22％・比べる相手は +0.04％）
  - **Q1 窓 +1％ 以上＝罠の目印**：差 −0.15％［−0.30〜−0.01］・前半 −0.16／後半 −0.15・目印ありは費用後 −0.23％・9:30 の差 −0.38％（目印あり −0.54％ 対 なし −0.16％・費用前）。罠の割合（−1％以下）29.4％ 対 18.9％
  - Q2 前の日の高値の上で寄る＝見えない（向きは同じ −0.08％・Q1 と重なる）／Q3 前の日の上ヒゲ＝見えない（差 +0.01％）／Q4 前の日 +5％ 以上＝見えない（平均は同じ・上下どちらにも大きく動くので罠の割合だけ高い 32％）
  - 読むだけ：寄り天（寄り値が 9:00〜9:30 の高値）は高値更新の翌朝 6.6％ 対 比べる相手 9.7％（212件）＝珍しくない形ではない
- ⚠️ 対象は流動性上位 約400銘柄。サイトの高値更新の一覧は同日朝から東証の全上場（約3,700）に広がった＝小型株には当てはまるか分からない。効果は小さい（−0.15％）＝目印を避けても寄り買いがプラスになるわけではない（目印なしも費用後 −0.08％）
- ✅ 同日「進めてください」→ **J10F 前向き**を登録・稼働（`highs_trap_forward.py`・`highs-trap-forward.yml`＝「JP Highs Lows」の完了で一覧を写し、平日 08:47 JST に数える）。A＝約400銘柄（日足から決め直す）／B＝サイトの一覧そのもの（東証の全上場・写せなかった日は数えない）。目印ありが組ごとに1000回で1回だけ判定・確かめられなければ検証済みリストの「🔎 目印」の節へ。研究の地図にも載る。見張り＝automation-health（平日96時間・workflow_run の連鎖）
- ✅ **J10b の道具**＝`j10b_records.py`（`add` で画面の数字から比率だけを `j10b-records.json` に足す・`status` は20営業日まで平均を出さない）。⏭ オーナーが朝の画面（8:57ごろの板・3分足・9:30）を送ってくれたら、セッションが読んで `add` する。10/7 から

## 🧭 2026-10-06: hot-assets に「🏔️ 高値・安値の更新銘柄（年初来・上場来）」を追加（オーナー依頼）

- 🆕 同日夜「全銘柄に広げて」＝東証プライム・スタンダード・グロースの全上場（JPX「東証上場銘柄一覧」を毎回取る・約3,700）。Yahoo に約3,700回＝1回13〜15分なので **jp-highs.yml に分けた**（jp-rankings の完了で起動・一覧が変わったときだけ update-market-news を workflow_dispatch で頼む＝相乗りだと何も変わらない回まで Gemini を使うため）。決算（赤字・黒字）は約400銘柄にしか無いので列を外し市場区分を出す・1つの表は売買代金順に300銘柄まで。「上場来」＝東証に上場してからの記録（名証などから来た銘柄＝例 中部鋼鈑 2022-12 は、それより前を含まない＝注記に明記）。点検 `jp-highs-audit.yml` は全銘柄の記録の始まり＋JPX の新規上場（2022年〜）との突き合わせ＋本番と同じ計算の試し（書かない）。🚨 全銘柄の点検（マージ前・ブランチで実行）で「月の途中」だけでは足りないと分かった＝ネポン・カワセコンピュータサプライ・協立情報通信（昔からの上場）の Yahoo の記録が 2026-07-17 から急に始まり（年初来も誤る）、名証から来たカノークス・名古屋電機工業・ニッソウは記録が東証の上場日より1〜6か月遅れて始まる → `RULE_VERSION=6`＝2022年以降に始まる記録は **JPX の新規上場の一覧に前後10日の上場日があるときだけ**「上場来」（`listing_confirmed(first, code, jpx)`）・2017-06〜2021年は月の途中ルールのまま（JPX の一覧が無い）・**年初来の期間の途中から記録が始まり上場も確かめられない銘柄は数えない**（`window_covered`）・5桁コード（社債型種類株式）は対象外。試し＝3,707銘柄中3,704取得・Yahoo の混雑0回・11.9分
- 🆕 同日夕「安値の方も追加して」＝年初来安値・上場来安値も。高値と安値は同じ関数（`ytd_extreme`／`all_time_extreme` の `side`）で判定・データの誤りの検査も上下対称（前の日の終値の 1/1.5 未満の安値は数えない）。JSON は `highs`／`lows`（`RULE_VERSION=4`＝同じ営業日でも作り直す）・表は左＝高値・右＝安値（スマホは縦）。注記は「安値更新＝割安・買い場ではない」を足した
- 大引けのあとに `jp-rankings.yml` の同じジョブで `build_jp_highs.py` → `jp-highs.json` → `generate_market_news.py` の `build_jp_highs_section`（値上がり/値下がりの次・ページ内ジャンプ「🏔️ 高値更新」）。Claude のルーティンではなく Actions にした＝数字の判定はコードのほうが正確・費用ゼロ・大引け後の時刻合わせ（routine の push への相乗り）がもう出来ているため
- 対象＝ランキングと同じ約400銘柄（東証の全銘柄ではない＝表示にも明記）。年初来＝日本の慣例（1〜3月は前の年の1月から＝昨年来高値）・高値はザラ場の高値・同値は更新に数えない・上場20営業日未満とデータの誤り（前の日の終値の1.5倍超）は除く
- 🚨 上場来高値は **Yahoo の記録が上場時からある銘柄だけ「上場来」と言い切る**＝**月足の最初のバーが月の途中（上場の週）から始まる銘柄だけ**。月の1日に始まる記録は Yahoo の記録の途中＝「YYYY年〜※」（バブル期の高値と比べていない）。🚨 経緯＝初版（トヨタの記録の始まりを床）は小松（1949年上場・記録 2000-02〜）など4銘柄を「上場来」と誤って出し、2版（2004年以降に始まる）も全399銘柄の監査（`jp-highs-audit.yml`・手動）で日本郵船・川崎重工業（記録 2004-12〜）・レーザーテック（2010-03〜）・北洋銀行（2012-10〜）を誤る形と分かった → 3版＝月の途中ルール（監査で月の途中に始まるのは 2017-09 以降の新規上場28銘柄だけ・古い銘柄は0）。`RULE_VERSION` を上げれば同じ営業日でも作り直す。銘柄の入れ替えのときは監査をもう一度回す
- ステップは non-fatal・同じ営業日の一覧があれば取りに行かない。鮮度は automation-health §⑫c。テスト `tests/test_build_jp_highs.py`（15件）。⚠️ クラウドのセッションからは Yahoo に届かないため、実データの確かめは Actions の手動実行で行う

## 🧭 2026-10-05（続き7）: R6 ほかの国の株価指数の月末月初を登録（R3F を育てる確かめ・数えるのは 10/7）

- ✅ **10/7 に済み**：R6 は 09:48 に1回だけ数えて**差なし**（くわしくは 10/7 朝の節）。別のセッションが先に流していた＝私の予約の点検（run 4）は結果のあとに動いただけで、数え直していない。7つとも 2026-09 の窓まで入っていた（データの抜けなし）。**J4G は 10/6 の分から数え始めた**（F5 20回・F6 1回・F7 2回）。深夜 01:55 の実行は Yahoo の日足／5分足がそろわず見送り→09:54 の手動の実行で入った（作りどおりの取り直し）
- 事前登録「R6」（`ec4130d3`・計算より先）＝McConnell & Xu (2008) のあとの 2009-01〜2026-09 を、ドイツ・英国・フランス・ユーロ圏50・スペイン・豪州・香港の7つで、R3 の Q1 と同じ窓・往復0.05%＋年3%。7つをまとめて月ごとのまとまりで判定（◎＝R3F に7つを足す前向きを別に登録／◯＝R3F はそのまま／差なし＝検証済みリスト）
- 道具＝`intl_tom_lab.py`（テスト6件）・`intl-tom-lab.yml`（手動）。[#168](https://github.com/invest-ai-info/marketwatch-ai/pull/168)。**数える日の前の日（UTC）までの終値だけ**＝9月の窓の売りの日（欧州 10/5・香港 10/6）がそろう **10/7 以降に1回だけ実行**（自分への予約 `trig_0121RqEyux3baMLUEbMnyAZ6`＝10/7 09:47 JST。同時に J4G の初日 10/6 の記録も確かめる）
- 数える前に記録のファイル（`intl-tom-lab.*`）が無いことを確かめた（R4 の訂正の教訓）
- 読むための計算（R3 の記録から・新しいデータなし）：**持ち越しの金利は R3F の大きな心配ではない**＝平均がゼロになる金利は 米国 年17%・日本の早い窓 年15%（年10%でも +0.12%／+0.14%）。本当の心配は癖そのものが本物か（日本の早い窓は 2010年代 −0.025%・米国は 2000年代 +0.08%）＝R6 がそれを確かめる。手元の MT4 で実際の買いスワップを見るには、気配値表示の銘柄を右クリック→仕様→「買いスワップ」

## 🧭 2026-10-05（続き6）: R4 月末の値決め前の為替ヘッジ＝止めた（腕B 判定・腕C 確かめ・どちらも差なし）／R3F・J4G を育てる方針

- **結果**：**腕B（判定・手元の MT5 の1時間足・実スプレッド・2015〜2026・564回）＝差なし**（月末 −0.013%［−0.052〜+0.025］・月末−真ん中 +0.009%・片側 p 0.37。10:36 に手元で数えて `r4-armb.json` 送信済み）／**腕C（確かめ・Dukascopy の1分足・控えめな費用・564回）＝差なし**（月末 −0.025%［−0.064〜+0.013］・前半 +0.001／後半 −0.050・真ん中 −0.028%・差 +0.004%・p 0.45・4ペアとも月末はマイナス）。**R4 は止める**＝FX のロンドン時間の柱は、L1・L2・L4・S1〜S3・R4 とも残っていない
- ⚠️ **記録の訂正**：クラウドのセッションが、腕B の記録がすでにあるのを確かめずに「腕B の期間を直し、判定は腕C」とする補足（`1a3869b8`・19:41）を書いた。腕B の数字は見ていないが「数える前」ではなかったので取り消し、元の登録どおり腕B を判定にした（PREREG「R4 の記録の訂正」）。教訓＝**登録を直す前に、その節の記録のファイルが無いかを `git log -- <記録>` で確かめる**（手元とクラウドが同じ節を同時に進めることがある）
- 腕C の道具＝`r4_window_lab.py`（テスト14件）・`r4-window-lab.yml`（手動。probe＝届くかだけ／run＝ペア×前後半の8台で取得だけ→1台で1回だけ数える）。[#162](https://github.com/invest-ai-info/marketwatch-ai/pull/162)〜[#165](https://github.com/invest-ai-info/marketwatch-ai/pull/165)。**Dukascopy はサンドボックスからは 403・GitHub のランナーからは届く**。1ファイル 8〜124秒（中央値16秒・503 と接続切れで取り直し）・8台で約2時間半＋数える段30分。取得したファイルは artifact（7日）だけ・`.gitignore` に `duka-cache/`
  - 取り直しでも取れなかった月末の日が2つ（豪ドル米ドル 2017-02-28・ドル円 2019-02-28）→ 当時の作りの穴で前の平日を使った（判定への影響の上限 +0.028% ＜ 必要な +0.064%＝判定は変わらない）。穴は直した（`FAILED`＝取れなかった日では次の日へ進まない）
- `tom_schedule.py`（テスト3件）＝R3F の買う日・売る日とその日の大引けの時刻を取引所の暦から出す（`calendar_lab.tom_trades` と同じ窓）。手元の `MW_TOM` の日付の突き合わせ用・サイトには載せない。2026年10月＝Q1 10/29 買い→11/4 売り・Q3 10/23 買い→11/4 売り（11/3 は休場）。11月の Q1 は感謝祭の翌日（半日・大引け 日本時間 11/28 03:00）に買う
- 手元向きの残り：なし（腕B は済み。`r4_window_lab.py --source mt5` は使わなくてよい）
- 🧭 **方針（オーナー「おすすめ通りにお願いします」）**：FX のロンドン時間の新しい仮説はいったん足さず、前向きの観察が始まった **R3F（月末月初）と J4G（9:00〜9:30）を育てる**（memory/03_initiatives.md）。研究の地図を今に合わせた＝R3F を「検証中」に追加（記録の前から載る・止めたものから外れる）／寄り付きの説明を7つの形に／止めている AT3 を「検証中」から外した（`ea_ledger.py` の `PAUSED_SINCE`）

## 🧭 2026-10-05（続き5）: R5 日本の祝日の前の日＝差なし（オーナー「続けてください」）

- `holiday_lab.py`・`holiday-lab.yml`・事前登録「R5」・テスト6件。日経平均・1992〜2026-09（Ziemba 1991 のあと）・休場日は `pandas_market_calendars` の東証（2019年の10連休などで突き合わせ済み）
- **Q1 祝日の前の日すべて（407回）＝差なし**：費用後 −0.036%［−0.176〜+0.100］・費用前 +0.005%（それ以外の日 +0.024%）・p 0.60
- **Q2 連休の前の日（73回）＝差なし**：費用後 −0.089%・p 0.66
- 読むだけ：年代別では 1990年代だけ +0.156%、2000年以降はマイナス＝日本の祝日の前の日の癖は消えている。米国（判定外）は +0.090% 対 +0.040%（Ko & Yang の「大型株では消えた」と矛盾しない小ささ）。祝日の明けの日 +0.253% は休みの数日分の値動きをまとめて含む数字＝1日あたりの癖ではない（後付けの候補にしない）
- 先物（MT4）の柱で残っているのは R3 の月末月初の2つ（◯傾向・R3F で前向きに観察中）だけ

## 🧭 2026-10-05（続き4）: J4G 寄り付きの前向き・9:30 で手仕舞う版（オーナー「続けてください」）

- オーナーの日本株の取引時間（9:00〜9:30・手動）に収まる形を、J4F と同じ `yori_forward.py`・`yori-forward.yml` に候補として足した：**F5** 上位20を寄り→9:30／**F6** 窓+3%を寄り→9:30／**F7** 9:15 に急騰している上位を 9:15→9:30。**2026-10-06 以降の取引だけ**・それぞれ1000回で1回だけ判定（事前登録「J4G」）。F1〜F4 の数え方・判定は不変。9:30 は取引時間の終わりだから選んだ（数字を見て選んでいない）
- 見込み：F5 約2〜3か月で判定／F6 約4〜5年／F7 約2年

## ✅ 2026-10-05: 企業シリーズ「毎日の専用セッション」方式の初めての定時の回＝成功

- `company-daily-auto`（trig_01ERd5oZBggR1LaxF6c2BXw3）の 10:23 JST の回は、専用セッション `session_0193RuD1wE9JzE6VKK4pMa3U` に届き（last_run の宛先が一致）、**オーナーの操作なしで** MS&AD（8725・日本株）を公開（`guide-company-8725-msad.html`・main `0396ccc`・datePublished 2026-10-05・guides.html のカードと COMPANY_LEDGER の第7回も同じコミット）。確認は send_later の予約（trig_01R3cEyN5U9HqqsZDr1hvkm4・1回きり）で行った
- 気になった点（直しは不要・見張るだけ）：年表の1行（2024-10 の公取委）の一次情報が先方の bot 判定で 403＝WebSearch と監査で内容を確かめた、と台帳に書かれている。年表は Wikipedia も可の決まりなので許容範囲。決算短信（4〜6月期）は TDnet の保管期間切れで取れず、通期は有報だけで書いて記事に明記

## 🧭 2026-10-05（続き3）: R3F 月末月初の前向きの観察・R4 月末の値決め前の為替ヘッジ（オーナー「おすすめ通りにお願いします」）

- **R3F**（`calendar_forward.py`・`calendar-forward.yml` 毎月6日 10:17＋8日保険・事前登録「R3F」）＝Q1 米国・Q3 日本の早い窓を、買う日が 2026-10-06 以降の取引だけで数える（最初は 10月の月末＝日本 10/23 買い・米国 10/29 買い）。記録は書き換えない。36回ごとに費用後の平均がマイナスなら止める（前向きだけで「確認」とは言わない）。検証済みリストの「いま前向きで数えているもの」に載る・automation-health が見張る
- **R4 腕A**（`fx_month_end_lab.py`・`fx-month-end-lab.yml` 手動・事前登録「R4」・Melvin & Prins 2015）＝**◯ 傾向**：564回（141か月×4ペア）・費用後 +0.025%/回［−0.027〜+0.075］・前半 +0.046／後半 +0.004・当たり 55%・偽薬 p 0.041。⚠️ **同じ決まりを月の真ん中の日に当てても +0.032%**＝日足の近い形では「月末だけの癖」と言い切れない。ペア別はユーロ +0.063・ポンド +0.029・円 +0.048・豪ドル −0.042。論文の前（2004〜2014）+0.042
- **R4 腕B（手元・済み＝10:36 に数えて差なし。続き6 を参照）**＝手元の MT5 の1時間足でロンドン 08:00→16:00 の正確な窓を、月の真ん中の日と比べて数える（事前登録「R4」の腕B に固定済み）。手元のセッションへの指示文はオーナーに渡した。結果は `r4-armb.json`（集計と判定だけ）で送ってもらう
- **MT4 デモでの約定の確かめ（手元向き・未実行）**＝R3F の2つを MT4 デモの EA で実際に建て、スプレッド・持ち越しの金利・約定の遅れを記録（前向きの判定は Actions が数える＝EA の記録は費用の確かめだけ）
- ✅ **本口座10万円の守りの決まり＝確定（2026-10-05 オーナー「それでお願いします」）**：1回1%・1日−3%・月−10%・最大−20%で止めて見直す。単一の真実は `MY_TRADING_RULES.md`「🛡 システムトレード本口座の守りの決まり」（数字を変えるときはこのファイルを先に直す）。手元の EA（MT5・MT4）に最初から組み込む
  - ✅ **組み込み済み・デモで実機確認済み（2026-10-05 夜・手元の `research/ea/`＝リポジトリには入れない）**：数字は EA に直書きせず `guard.ini`→`guard_ctl.py install`→共通フォルダの `mw_guard.ini` を `MW_Rules.mqh`（MT4・MT5 共通）が読む。ini が読めなければ新しく建てない（出口は止めない）。止まった日時と理由は `guard-log.csv`。実注文の試験 `MW_GuardLive4／5`（共通の `MW_GuardLive.mqh`）が MT4・MT5 のデモで **32 PASS**＝損切りなしを断る・1%の枠まで減らす・日／最大の下落の止まりで断る・全停止で建玉を閉じる・指数 CFD 7本の損失の数え方・履歴の合計＝残高・サーバー時刻の測定。検証状況の表＝`research/ea/README_EA.md` §8-7
  - 残り：①**本口座に移す前**＝クレジット・入出金の中身・本口座の銘柄名（`index_symbols`）を `MW_GuardLive4／5` で見る ②🗓 **10/25〜11/1 の週にもう一度走らせる**（英欧の夏時間は10/25、米国は11/1に終わる＝サーバーとの時差が +2 と決まりの +3 で食い違う週）③`MW_TOM` の損切りに当たったあとの記録（R3F 側）

## 🧭 2026-10-05（続き2）: 短期売買の研究の枠組みと R3 株価指数の時間の癖

- **オーナーの枠組み（2026-10-05・金額はリポジトリに書かない）**：短期売買の研究＝余剰資金で月利10〜20%が目標（Claude は「段階制」を提案＝段1 費用後プラス→段2 月+1%→段3 月+3%→段4 月+10%・前向きの成績でだけ上がる）。利益は NISA・暗号資産の長期へ。**日本株＝手動・朝7〜9時に準備・9:00〜9:30 だけ取引**（口座は別に用意）／**FX＝ロンドン時間・MT5 で全自動**／**先物（暗号資産以外）＝MT4 でシステムトレード**／暗号資産は現物の積立だけ・NISA も長期。研究は MT5 のデモ→成果が出たら本口座で10万円から
- **R3（`calendar_lab.py`・`calendar-lab.yml`・事前登録 `PILLAR_PREREG.md`「R3」・テスト8件）**＝論文が出たあとの期間だけ、MT4 の株価指数 CFD の費用（売り買いの差＋持ち越しの金利 年3%）で数えた
  - Q1 米国の月末月初（S&P500・最後の日＋最初の3日・1989〜・452回）＝**◯ 傾向**：費用後 +0.23%/回［+0.04〜+0.42］・前半 +0.33／後半 +0.14・ふつうの日との差 p 0.044（関門 0.0125）
  - Q2 日本の同じ窓＝差なし（2010年代から負け）
  - Q3 日本の早い窓（最後の5日＋最初の2日・給料日が20〜25日＝Ziemba 1991）＝**◯ 傾向**：費用後 +0.36%/回［+0.02〜+0.70］・前半 +0.68／後半 +0.03・p 0.0132（関門 0.0125 のわずか手前）。年代では 2000年代 +0.99% が大きく、2010年代 −0.03%・2020年〜 +0.13%＝**近年は弱い**
  - Q4 日中のモメンタム（SPY・2023-11〜・720日）＝差なし（当たり50%・相関 −0.03）
  - 読み：月末月初は月に1回・数日だけ持つ小さな癖（年にならして +3〜4%・持っている日は約2割）。月利の目標には単独では届かない。確かめるには前向きで年単位
- **次の候補（オーナーの判断待ち）**：①Q1・Q3 を前向きの観察に登録（Actions で毎月自動に数える）＋手元の MT4 デモで約定と費用を確かめる ②日本株＝J4F の F1・F2（9:15 手じまい）はオーナーの時間に入る。9:30 手じまいの版を新しく前向きに登録 ③FX ロンドン＝**R4 月末の値決め前のヘッジの売り買い（Melvin & Prins 2015, Journal of Financial Markets＝その月の株の上げがドル安を予告）**＝未検証・ロンドン16時・MT5 で全自動にできる ④本口座10万円の守りの決まり（1回1%・1日−3%・月−10%・最大−20%で止めて見直す＝案）

## 🧭 2026-10-05（続き）: R2 余剰資金の入れ方（オーナー「ビットコインはゼロになっても構わない資金・元本の2倍以上」「ニーサは50%程度の下落なら耐えて買い増しする準備がある。そのためのシステムトレードの研究を」）

- **オーナーの方針（金額はリポジトリに書かない）**：ビットコイン＝持ち続けるだけ（R1 でも費用と税のあとは「ただ持つ」が一番・売れば雑所得の税）／NISA＝50%程度の下落まで耐えて買い増す。⚠️ 円建ての米国株は 2007〜2009 年に −63%（R1）＝50%を超えた例がある
- **何を**：買うだけの決まりは非課税口座で使える → 税なし・買うだけで、一括／12・24か月に分ける／下がったら買う（1年の高値から−10〜−40%で1/4ずつ・残りは24か月後）／積立＋下がったら前倒し を、毎月の始める日ごとの10年後の資産の一括に対する比で比べた。`buy_lab.py`・`buy-lab.yml`・事前登録 `PILLAR_PREREG.md`「R2」・テスト10件
- **結果（12の比べ）＝一括より良い 0／一括のほうが良い傾向 4（米国株の12か月・24か月・下がったら買う、日本株の24か月）／差なし 8／確認（p＜0.0042）0**
  - 米国株（227か月）：一括に対して 12か月 −2.0%・24か月 −4.1%・下がったら買う −6.2%・積立＋前倒し −2.2%（勝った割合 33〜44%）。途中でいちばん減ったときは一括 −63%・下がったら買う −61%＝**現金を残しても大暴落の底ではほぼ全部入っていて、守りにならない**
  - 日本株（80か月）：−2.3〜−10.4%。インド株（96か月）：下がったら買う +2.6% だが前半 +8.6%・後半 −3.1% で割れて差なし
  - 読み：**下がるのを待つ現金は、10年で平均2〜6%の取り逃がし**。積立＋前倒しがいちばん差が小さい（−0.2〜−2%・差なし）＝現金を残す安心が要るならいちばん安い形
- **次**：オーナーに報告（2026-10-05）。候補＝R3 買い増し先の選び方（3つの指数のうち目標の割合から一番下がったものへ新しいお金を入れる vs 均等）／オーナーの判断待ち

## 🧭 2026-10-05: R1 持ち方の研究を登録して数える（オーナー「システムトレードで勝つ方法、資産を増やす方法を考えてください」→「余剰資金で徹底的な研究を進めていきたい」）

- **なぜ**：1か月の検証（約8万通り）で、売買のタイミングを当てる手法に費用前の力は見つからなかった（昇格0）。残る価値は「株価指数を持つ」「大きく負けない」「費用と税を減らす」。オーナーの資産の揺れの約半分はビットコインから来る（会話で確認・**保有と研究資金の金額はリポジトリに書かない**）→ 一番のテーマは**持ち方**
- **何を**：ビットコイン・米国株（S&P500 配当込み）・TOPIX（1306）・インド株（Nifty・配当なし）を円建てで、H（ただ持つ）と M200（200日線）・VT（値動きに合わせて量を変える）・M200VT を、**課税口座の費用と税を引いたあと**の Calmar で比べる。判定（◎／◯／△／✕）・税の扱い・偽薬は `PILLAR_PREREG.md`「R1」に計算より先に固定
- **道具**：`hold_lab.py`（`pillar_lab.fetch` を使う・最初の資金＝1で計算）／`tests/test_hold_lab.py`（16件＝費用・年末の税・税を払うための売りの上乗せ・3年繰り越し・200日線の1日遅れ・月末の量・偽薬の並べ替え・判定・登録の定数との一致）／`hold-lab.yml`（手動・Yahoo は Actions からだけ届く）。出力 `hold-lab.json`／`.md` は SYNC禁忌
- **作った値段での確かめ**：でたらめな値動き＝3つとも ✕（偽薬 p 0.89〜0.98）／上げ下げの波がある値動き＝VT が ◯（偽薬 p 0.005）＝道具は差を見分けられる
- **データの取得の失敗と数え直し（同日）**：1回目で日本株の1日の変化 947.9%・米国株 22.2% → 点検（`hold_lab_datacheck.py`・`hold-lab-data-check.yml`＝表示だけ）で、ドル円 `USDJPY=X` の1日だけの偽の値（2008-04-08・10-08・12-08）、`1306.T` の10倍の単位のずれ（2015-01-05 から前・2026-03-30〜31）と**配当の調整の段差（2015-07-10＝1306 の決算日。1348.T は +0.2%）**、ルピー円の跳ね（2008-11-12・2009-11-26）を確認。直し方①単位のずれ②為替の1日だけの跳ね③1306.T を 1348.T と突き合わせ（10%以上の食い違い）を **PREREG に追記→コードの順で登録**し、直しが入った米国株・日本株・インド株だけ 2026-10-02 までで数え直した（ビットコインは1回目のまま）。⚠️ **Yahoo の日足は ETF の分割・配当の調整がよく壊れる**＝次に日足で長期を数えるときは、まず点検（最大の1日の変化・同じ指数の2本の突き合わせ）を回す
- **結果（12の比べ）＝◎0・◯0・△2・✕10**。ただ持ち続けるを、費用と税のあとで上回る持ち方は無かった
  - ビットコイン：ただ持つ＝税のあと年率 +67%・最大の下落 −83%・Calmar 0.81。200日線×値動きで量＝最大の下落 −48% まで浅くなるが年率 +40%・Calmar 0.82（同じ）・前半後半とも負け・偽薬 p 0.008（関門 0.0042 の手前）＝✕。**税なしでは 1.25 対 0.87 で上回るのに、雑所得30%で年ごとに利益が確定すると差が消える**（税20%なら 0.96 対 0.83、55%なら 0.45 対 0.73＝読むだけ）
  - 米国株（円建て 1997〜）：ただ持つ＝年率 +9.7%・最大の下落 −63%・Calmar 0.15。値動きに合わせて量＝Calmar 0.20・最大の下落 −33%・偽薬 p 0.005 だが後半で負け（0.45 対 0.59）・後半の下落が 0.76倍で線（0.75）をわずかに越え＝✕。200日線×値動き＝△
  - 日本株（2010〜）：ただ持つ＝年率 +10.2%・最大の下落 −33%・Calmar 0.31。3つとも成績が下がり、偽薬 p 0.63〜0.86＝✕（当て方に意味なし）
  - インド株（2008〜・配当なし）：ただ持つ＝年率 +7.5%・Calmar 0.17。200日線×値動き＝△、ほか✕
  - △＝下落は浅くなるが、持つ量を減らしただけと区別できない＝**下落を浅くしたいなら、売り買いの合図ではなく持つ量そのもので決めるのと同じ**
- **次**：オーナーに報告済み（2026-10-05）。その先の候補＝R2 配分の研究（ビットコイン・株価指数・現金の割合と年に1回の調整を、税込みで。資産全体の最大の下落をどこまで浅くできるか）／R3 日本の機関投資家の資金の流れ（オーナーの判断待ち）。⚠️ 関門の手前で止まった2つ（ビットコインの200日線×値動き p 0.008・米国株の値動きで量 p 0.005）は**後から勝ちにしない**＝使わない

## 🩺 2026-10-04: 日曜の週次点検（オーナー依頼）と直し A〜E（オーナー「順番に進めてください」）

点検の結果（9/27〜10/4）: ルーティン24本・Actions は止まらず動いた。中身で見つかった問題と対応:

- **A 研究日誌 #115 の上書き公開（10/2）** ✅ 直した
  - 10/1 公開の #115（RSI売られすぎ・前向き391回）が、10/2 の #115（ゴールデンクロス）で同じ URL ごと上書きされ消えた（元の本文は git `55cfa0b`）。
  - 原因: ①10/1 の回が台帳の「📌 次番号」を 115 のまま残した ②10/2 の回が `publish_article.py` を**下書きのパス**（`drafts/draft-signal-lab-115.html`）に通した＝上書きゲートは下書き同士を比べて素通り、公開ファイルはゲートを通らず上書き。一覧に「下書きを指すカード」「中身と違う題名・日付のカード」、更新履歴に下書きへのリンク、SYNC_FILES に下書きが残った。
  - 直し: 残骸を修正（カード1枚に統合・10/1 の更新履歴の行を削除・SYNC から下書きを削除・台帳に経緯）。再発防止＝`publish_article.py` に**置き場所ゲート**（直下以外は止める）と、上書きゲートの比較相手に **origin/main**（git 管理外の手元では raw の main）を追加。`check_site_consistency.py` §10 に「カードの日付＝記事の公開日」「カード・更新履歴が drafts/ を指さない」、SYNC 検査に「drafts/draft-* を入れない」（導入時の実測で全484枚中の食い違いは #115 の1枚だけ＝誤検知0）。テスト `tests/test_overwrite_guard.py`。
  - ⚠️ 「次番号が既存の最大番号より大きいか」の検査は**入れなかった**＝過去236コミット中57回は書いている途中の正常な状態でも次番号＝その日の番号のまま（入れると正常な公開を止める）。
  - 📌 10/1 の版は戻さない判断（題材は #116 が引き継いだ）。戻すなら新しい番号で。
- **B 発表前アラートがほぼ動いていなかった** ✅ 直した
  - 毎時の cron は GitHub に間引かれ、新設（9/18）以来1日4〜5回（87回・間隔の中央値4.7時間・最大8.6時間）。10/2 のユーロ圏HICP（直前の実行が36分前＝窓の外）と米雇用統計（17:24 の次が 0:44）に「まもなく」が届かなかった。
  - 直し: `indicator-alert.yml` を政治発言・ティッカー・4H/1H・市況ニュースの完了に `workflow_run` で相乗り（1日約65回・間隔の中央値14分）。範囲を **15〜120分前**に広げ、送った記録（`--sent-file`・actions/cache で持ち回す）で**1発表1通**。今週の実行時刻での試算＝取りこぼし 81%→0.6%。automation-health §⑭ に繋ぎを登録（10/5 から見張る）。テスト `tests/test_indicator_alert_dedup.py`。
  - ⚠️ メールが届くのは多くの場合「発表の約1.5〜2時間前」（範囲に入った最初の回で送るため）。もっと直前にも欲しければ、同じ仕組みで「直前（15〜45分前）」の2通目を足せる。
  - 📌 ほかの頻繁なワークフローも間引かれている（政治発言 48→13〜16回/日・ティッカー 24→11〜13・1時間足の収集 24→4〜5＝8月の約12から悪化）。1時間足の研究データが薄くなっている点は未対応。
- **C 週次戦略が4週連続で未検証（9/6〜9/27）** ✅ 直した
  - `weekly-levels.yml`（日曜 17:00 JST の予定）の実行が 8/30 以降毎週 21:00〜23:35 にずれ込み、日曜 18:3x の weekly-strategy-brief と 20:0x の weekly-zone-plan に間に合わなかった（48時間の鮮度基準で verified=false・ゾーン計画は7日前の水準）。Issue #3（6月から開いたまま）も同じ問題。
  - 10/4 は手動で 18:37 に計算→18:43 の routine が verified=true（5週ぶり）。恒久策＝cron を**土曜 10:17 JST（＋土曜 13:47・日曜 09:23 の保険）**へ。水準は金曜の終値で決まる。
  - 📌 来週日曜（10/11）の weekly-strategy-context.json が verified=true なら Issue #3 を閉じてよい。
- **D SNS 下書きが14回中5回しか入っていない** ⏳ オーナーの貼り付け待ち
  - 10/4 朝の回の記録で原因を確認＝①ルーティンの環境から Yahoo に届かず価格が全銘柄取れない ②作業環境の手元の main が GitHub とつながらない古い状態で、main への切り替えも拒否され、GitHub のツールで直接書いて乗り切っていた（欠けた回は記録が見られないが同じところで止まったとみる）。企業レーンの台帳にも「古い main で rebase 衝突が多発」の記録。
  - 直し案＝価格はトップページ（index.html）の価格の帯から読む・作業は `git worktree add /tmp/sns-pub origin/main` で取り出した GitHub の最新の中で行い `git push origin HEAD:main`（拒否なら取り込み直して最大3回・だめなら GitHub のツール）。**http_api 作成のルーティンはエージェントから更新できない**（update_trigger が拒否）＝オーナーが claude.ai の編集画面で貼る。
  - 📌 push 前に GitHub の最新を取り込む手順が無いルーティンはほかに11本（news-daily-auto・indicator-result・political-digest など）。いまは動いているが同じ原因で落ちうる。
- **E 法務巡回の誤報と「積立加速」** ✅ 文言は直した／巡回の手順はオーナーの貼り付け待ち
  - 10/4 の compliance-scan.md は「日経6万・6.5万の2本が19・18週連続で🔴黒のまま」としたが、2本は 9/28（`7175a0f`）に修正済み。レポートは修正前の行番号（390行目など）を写していた＝前回の指摘を確かめずに引き継いでいる。直し案＝引き継いだ指摘は毎回 grep し直し、無ければ「✅解決」で外す（D と同じく貼り付け待ち）。
  - 本物の🟡＝週次記事の雛形（`auto_weekly_strategy.py`）の合言葉「押し目があれば積立加速」→「重要指標の通過までは様子見も選択肢、積立は決めたルールどおりに」に言い換え。既存の週次記事22本も同じ文に置き換えた。
- **F 話題の企業シリーズを週1本→毎日1本以上へ**（オーナー指示「最低でも1日1本以上は上げてください。必ず話題になる銘柄は出ているので、必ず1本以上は上げてください」）
  - 状態: 9/1〜10/3 の6週連続で毎週公開（日本株2・海外株4）。方針「日本株3：海外株1」が守れていなかった原因＝`build_edinet_yuho.pick_candidates` が「回数の多い順・同じ回数なら最近載った順」の上位15社だけを候補にし、話題の真っ最中の会社ばかりが残って手順書の「中3営業日」で全部はじかれた（10/3。条件を満たす日本株は23社あった）。
  - 直し: ①候補を「熱が冷めた会社（直近3回のランキング日に載っていない）」が先・本レーン90日以内の会社は除外・`cooled`/`last_seen` を付与・上限15→20（テスト `tests/test_company_candidates.py`） ②`COMPANY_GUIDE.md` を毎日化し「候補なしの日は書かない」を廃止→§2-1 の7「代わりの順」 ③LEDGER_WATCH 10日→2日（10/6 から） ④`publish_article.py` の git 判定を isdir→exists（worktree の .git はファイル） ⑤新 routine `company-daily-auto` `trig_01ERd5oZBggR1LaxF6c2BXw3`（毎日 10:23 JST）＝**リポジトリ付きの専用セッション `session_0193RuD1wE9JzE6VKK4pMa3U` を毎朝起こす型**。
  - 🔑 オーナー「最後まで自動でできるようにできませんか」→ 試験で判明＝**エージェントが作る「毎回新しいセッション」型のルーティンは、リポジトリも add_repo も無い**（使い捨ての試験ルーティンで確認・削除済み）。一方 `create_session(source_url=…)` で作ったセッションはリポジトリ付きで push --dry-run も通った → `create_trigger(persistent_session_id=…)` で毎朝そのセッションを起こす。オーナーの画面操作は不要。⚠️ 同じセッションに毎日たまるので、プロンプトで「前日までの会話に頼らない・下書きと監査はサブエージェント」と指示。
  - 旧 `company-weekly-auto` はエージェントから止められないが自分自身は止められる → 手順書の先頭に「旧ルーティンとして起動したら記事を書かず update_trigger(enabled=false) で自分を止め、台帳に1行」と書いた（次の土曜 10/10 14:23 に止まる見込み）。

## 🧪 2026-10-02: BT 4時間足BTG改（FXism の会員教材）を教材どおりに1回だけ数えた＝4つともストップ（手元）
- オーナー「fxizm のフォルダの中身を確認してまとめてください」→「検証お願いします」。教材＝デスクトップ `fxizm`（PDF 38本・2025-01〜10 配布＋ロット計算表）。中心の BTG シグナルは**中身非公開の指標2つ**を含む＝数えない。数えたのは文章で決まっている4つ
- 登録＝`PILLAR_PREREG.md`「BT」（計算より先に送信＝c5d59e7・節の指紋 0dc9771c…）。登録の前に見たのは合図の件数だけ（`btg_lab.py shape`）
- 道具＝`research/mt5/btg_lab.py`（手元専用・MT5 BigBoss の5分足を**サーバー時刻**で4時間足に＝教材の切り替わりと同じ・日足/週足20SMA は「その時点の値」・損切りは5分足で判定・売りは買値＝最大スプレッド込み・0時の足は1時間待つ）＋テスト `test_btg_lab.py` 15件。記録 `btg-lab.json`（判定と集計だけ・検証済みリストの SOURCES に1行）・全部の表 `research/mt5/btg/btg-result.md`
- **結果（推奨5ペア・2022-06〜2026-09・費用後 R）**：BT1 ミドルライン 557回 +0.051［−0.111〜+0.212］偽薬 p=0.36／BT2 ＋4つのポイント 255回 +0.015 p=0.82／BT3 MAPOカラー 446回 **−0.130**（費用後マイナス）／BT4 4時間MA 380回 +0.020 p=0.72。**教材の配布後（2025-02〜）は4つともマイナス**。勝率 33〜40%・勝ち +1.4R／負け −0.88R。BT1 の最大の落ち込みは約27R（1回2%なら資金の約半分）。MAPO 中のでたらめな足とも差なし（p 0.22〜0.76）＝押し・戻りの時機に力が見えない
- 読み＝M7（4時間足の総当たり）・トレンド9種と同じ「費用前の力がほぼ無い」。**この先＝BT は区切り**（裁量の部分＝エントリーしないルール40項目超などは数えられない。数え直すなら新しい節を先に登録）
- ついでに見つけたもの：①ロット計算表のドルストレート欄は1pip＝1,000円で計算＝ロットが約1.5倍・損切りは約3%（教材側の誤り・手元のファイルは触っていない）②`auto_pull.py` の `sync_files_of` がコメントで外した SYNC_FILES（MY_TRADING_RULES.md＝オーナー選択で手元専用）を拾い「送ればよい」と毎回表示する＝直す作業を別の候補として出した（MY_TRADING_RULES.md は送っていない）

## 🙈 2026-10-02: BTJ 目隠しのチャート判定（BT1 の557回にオーナーが「入る／見送る／逆向き」を決める）＝道具ができた・判定はオーナーの番
- オーナー「デモで取引したら正確に検証できるか」→ 無理（BT1 は年約130回＝+0.1R を確かめるのに約11年）→ 目隠し判定の提案 →「進めてください」。登録＝`PILLAR_PREREG.md`「BTJ」（判定を始める前に送信＝c6f305c・節の指紋 694e994e…）
- **やり方**：`python research/mt5/btg_judge.py serve`（または Claude の画面で btg-judge を起動）→ http://localhost:8781/ 。1枚ずつ 1=入る／2=見送る／3=逆向き（←で戻って決め直し可）。見送り・逆向きの理由の札は任意。途中でやめても続きから。チャートは4時間足150本＋教材の線（MAPO・10/20SMA・ボリンジャー±2/3/4σ・日足/週足/月足20・日足75/200・一目の雲・週足ピボット・過去のミドルライン矢印・損切り）。**ペア名・日付・値段の数字・結果は入っていない**（値段は合図の終値からの pips 差）。557枚（買い412・売り145）はでたらめな順
- **結果の出し方**：557枚すべて、または「ここまで」で300枚以上のとき **1回だけ** `python btg_judge.py reveal [--done]`（これも Claude に頼めばよい）。判定＝①「入る」100回以上 ②「入る」の費用後平均の95%の幅の下限＞0 ③「入る」−「入らない」を札の入れ替え10,000回と比べ片側 p＜0.025 ④前半・後半ともプラス。ストップなら `btg-judge.json` を作るので、`verified_list.py` の SOURCES と `sync_to_github.py` の SYNC_FILES に1行ずつ足して送る（reveal が思い出させる）
- 道具＝`research/mt5/btg_judge.py`・`btg_judge.html`・テスト `test_btg_judge.py`（8件・先の足を書き換えてもチャートが1文字も変わらない／値段を10円ずらしても同じ／結果を返す道が無い、を含む）。チャート `research/mt5/btg/judge/charts.json`（手元専用）・記録 `judgments.jsonl`（まだ無い）。`.claude/launch.json` に btg-judge（ポート 8781）を足した
- ⚠️ 判定の途中で結果（reveal）や BT の数字を見ない・Claude も1回ずつの結果は見ていない。BT の集計（BT1 は費用後ほぼ0・配布後はマイナス）はオーナーも知っている＝限界に登録済み
- ✅ **結果（2026-10-02 11:13・326枚で1回だけ `reveal --done`・オーナー「結果出してください」）＝ストップ**：「入る」113回 **+0.032R［−0.297〜+0.361］**・勝率36.3%／「入らない」（見送る）213回 −0.118R［−0.337〜+0.101］・勝率35.7%。差 +0.150R・でたらめに分けた10,000回と比べ片側 p=0.215（関門 0.025）・前半 +0.216（62回）／後半 −0.192（51回）。判定＝「入る」が0と区別できない。BT2 の絞り（雲・ダウ）と「入る」の一致 63.5%。**読み＝人が教材の判断を足しても、BT1 全体（+0.051R）と変わらない・見送った取引のほうが悪い向きだが差は偶然の範囲（p=0.21）**
- 限界（結果に付ける）：①**逆向き（掟破りの逆シグナル）は0回**＝教材のこの部分は確かめていない ②**理由の札は0枚**＝教材の個々の見送り条件（雲・3σ・ピボットなど）の効き方は読めない ③1枚あたりの時間は中央値2.4秒（合計約23分）＝教材の条件を1つずつ確かめた判断ではなく、見た目の第一印象の判断 ④557枚のうち326枚（並べ順の先頭）。**教材の「判断」が効かないとは言えない＝この判断のしかた（速い・第一印象）では効かなかった**。ゆっくり札つきで決め直すなら、新しい節（別の並べ順の種・別の枚数の決まり）を先に登録（同じ557枚は結果を知ったあとなので数えない）
- `btg-judge.json` を verified_list の SOURCES と SYNC_FILES に追加済み・試行台帳に BTJ を追加（104件）。**BT・BTJ はここで区切り**

## ⏸️ 2026-10-01 夜: 保留（オーナー決定「一旦保留。登録だけしておいて、進めるかどうかはまた今度決める。方針を少し変える。MT4 の検証も止める」）
- **止めるもの（手元・PC で動くもの）**：AT1 `MW_Guard`・AT2 `MW_Scalp5`（MT4）／AT3 `MW_Swing4H`・AT4 `MW_ExecProbe`（MT5 デモ）／`ea_bridge.py` の5分ごとのタスク／LP・LQ・ST・LI の繰り返し／M7 腕B のあとの数え直し。**AT3 の10月の窓は途中で止める＝判定なし（検証済みリストに載せない・再開するなら新しい期間を登録）**。MT4 が固まって使えない→まず復旧（手順はこの日のクラウドの返答）
- **続くもの（GitHub 側・PC 不要・止めない）**：J4F 寄り付きの前向き（`yori-forward.yml`）・前向きの観察（`combo-forward.yml`）・環境の統計（`env-profile.yml`）・出口の研究（`exit-research.yml`）・tracker の `cs_align`（10月中旬に最初の区切り）。止めたければワークフローの cron を外す
- **登録だけ（進めるかは次回オーナーが決める）**：A＝サイトの記録で「株価指数ロング」の成績を同じ物差し（費用後・幅・前向き）で数え直す／B＝手元 `research/` に「資産の設計」のメモ（土台＝分散した株式を非課税口座で自動積み立て・守り＝AT1・研究の枠＝資産の5〜10%・月末の純資産表）／C＝AT1 を本番で「見張りだけ」から始める手順。方針＝**「予測」から「リスクを引き受けて時間をかける＋大きく負けない＋費用と税を減らす」へ**（1か月の検証の結論＝約8万通りの指標に費用前の力は無く、効いたのは守りと株価指数ロングだけ）
- 区切り済み＝M5・M6・M7（5分〜日足の総当たり）・S1〜S4・L1〜L4・J4〜J9・E1・トレンド9種・相性ラボ・LP/LQ。候補の E08（ADX＞25 で +DI 上抜け・4時間足）の前向きの観察は未登録・保留
- ✅ **手元の停止を実施（同夜 21:30〜21:47・Claude）**：MT4（本番）の `MW_EA\MW_*.ex4` 6本・MT5（デモ）の `MW_*.ex5` 3本を `.bak` に改名**＋置き場のソース `.mq4` 6本・`.mq5` 3本も `.bak` に改名**（🚨 端末は起動時にソースから `.ex4`／`.ex5` を作り直す＝実際に MT4 が2本・MT5 の AT4 が自動で復活し、AT4 は MT5 の起動時に読み込まれた〔遅れた枠を飛ばしただけで売買は 0 件・ログ確認済み〕。MT5 の EURUSD,H1 から AT4 を外し、復活分は `.bak_20261001b` に再改名した）／タスク `MW_EA_Bridge` を無効化（戻す＝`schtasks /Change /TN MW_EA_Bridge /ENABLE`）／MT4「自動売買を許可する」・MT5「アルゴリズム取引を許可」をオフ（`research/ea` 等は残した・古い `mw_Guardian` は触っていない）。**固まった原因の見立て＝AT 系の EA は MT4 に一度も付いていなかった**（今日のログに MW_Guard 等の読み込み無し）。付いていたのは外部の ProCon-Max 約23チャート×指標約25本で、`Mail: invalid SMTP` が12時間で11,245回・履歴の最大バー数が無制限（2147483647）。強制終了→再起動しても Default プロファイルは同じ重さで画面が止まったので、軽い「Euro」で起動し（`lastprofile.ini` Default→Euro・控え `lastprofile.ini.bak_20261001`・戻す＝ファイル→プロファイル→Default）、履歴の最大バー数を 100000 に。チャートの最大バー数は**指示の 65000 にせず 2000 のまま**（上げると逆に重くなるため・変えるならオーナー判断）。本番口座の建玉は 0 件。⚠️ `deploy.py --apply` は `.ex4`／`.ex5` を置き直す＝戻すときは `.bak` の名前を戻す

## 🧮 2026-10-01: M7 4時間足で同じ総当たり（腕A＝GitHub・腕B＝手元）＋5分足のリサーチの結論
- オーナー「同じ条件で4時間足と日足で検証できますか。時間帯の縛りはなし」。登録＝`PILLAR_PREREG.md`「M7」（計算より先・2d9b587）。**日足は E1（入口60×出口64・18銘柄・2006年〜）で数え済み＝上位3つとも確かめで消えた（後半 −0.013〜−0.030R）ので数え直さない**
- 腕A（クラウド）＝`exit_ind_lab_4h.py`：Yahoo 1時間足730日→4時間足（UTC 0/4/8…）・E1 のエンジンを loader と区切り（2025-10-01）と幅のまとまり（銘柄×月）だけ差し替えて1回。`exit_ind_lab.py` には `run(loader=)`・`render_md(title/section/front/back)` を足した（既定は不変・E1 のテスト5件合格）。ワークフロー `exit-ind-lab-4h.yml`（手動）。テスト `tests/test_exit_ind_lab_4h.py` 5件
- ✅ 腕B（手元・2026-10-01 20:15 に**1回だけ**計算・66秒）＝`research/mt5/m7_h4.py`（テスト `test_m7_h4.py` 25件）→記録 `m7-screen.json`（M7 の節の指紋 d2b58ce7… 入り・送信済み＝検証済みリスト・昇格リストに反映確認）・全部の表 `research/mt5/m7/`（手元専用）。**2,048通り：昇格候補 0**（費用後マイナス 561／0と区別できない 1,487／ほか 0）。最高の t は 1.64（`M7-H4-E08-S3P1`・841回・+0.090R・幅 −0.018〜+0.198）＝関門（片側 p が約 0.00002 以下）まで遠く、直す出発点の候補（near_misses）は空。**読み＝4時間足の期待値の中央値 −0.0285R・費用を足し戻すと +0.0027R（スプレッド0で計算し直しても +0.0024R）＝費用前の力はほぼ無く、費用が1回 約0.03R（スプレッド÷ATR の中央値 0.037）で負けている**。勝率の中央値 0.377・期待値がプラスは 249/2,048。日足（読むだけ・判定なし）＝最初の5分足のスプレッド版は中央値 −0.077R・足し戻し −0.013R／日の中央値のスプレッド版は −0.025R・−0.015R＝E1（日足は差なし）と同じ。日足の腕の上位（`D1-E24-S4P6`・228回・t 2.85）は2,048通りの最上位で、判定の関門に当てると多重検定を越えない（片側 p 約 0.002）
- ✅ 腕A（GitHub・2026-10-01 19:52 JST・1回だけ・run 36851725711）＝`exit-ind-lab-4h.md`：**3,840通り・合図34,195件・18銘柄すべて取得。上位3つ（いずれも GMMA×CCI）とも「確かめで消えた」**＝前半 +0.264／+0.234／+0.224R → 後半 −0.009［−0.298〜+0.281］p=0.60／+0.043［−0.278〜+0.364］p=0.40／+0.145［−0.165〜+0.456］p=0.043（関門 p＜0.0167）。読むための表＝損切り×利確64マスの後半は −0.017〜+0.039R で0付近・いまの方式 S0×P0 は −0.059／−0.004。**腕A・腕B・E1（日足）の3つがそろって「差なし」＝4時間足と日足でも、入口×出口の総当たりには確かめに耐えるものが無い。M7 はここで区切り**
- ➡️ **次の検証（2026-10-01 夜）**：登録済みで数えられる状態のものは **J9 株主優待**だけ。`yutai-edinet` は一覧を全部読み終え、書類は 12,616／26,841 本（47%・`research/_j9_yutai.py --shape` で確認＝候補 8,012件・月 3月3,424／9月1,571／12月876…）。登録どおり読み終えるまで数えない。収集を早めるため `yutai-edinet.yml` を手動で1回起動した（20時台）。読み終えたら `--shape`→本番1回（見込み＝1日半〜2日）。ほかは前向きの待ち（cs_align 10月中旬・AT3 11/8 以降・J4F・combo-forward）か、オーナーの指示待ち（JQ 信用残の登録・AT4 の EA を MT5 に付ける）
- 実装の決め（登録に細部が無かった所・結果を見る前に決めた）：束ね＝UTC 0/4/8…（週の最初・最後の足は休場で短い＝落とさない）／取引の日付＝入る足の UTC の日付／「週末をまたぐ」の上限＝14日（データの穴だけを除く・実データで除かれた取引 0）／偽薬＝ペア×向きごとに同じ回数／日足の腕＝サーバー時刻の1日で、本数・間あけは4時間足と同じ（42本・3本）・費用は「最初の5分足（切り替わりで広い）」と「日の中央値」の2通りを並べた。`verified_list.py` に M7 の1行と読む表の「H4＝4時間足」を足した。**この先＝M7 は区切り（登録の決まりどおり1回だけ。直して数え直すなら M6 の「直して数え直す」で新しいラウンドを先に登録）**
- 📚 5分足のリサーチ（同日・オーナー「五分足で勝ってる人間は存在しないのか…存在意義」）＝勝っている人は 値付け役（速さ）・業者の遅れを突く人・費用の極端に安い専業・個人の上位1%未満（台湾）＝費用・速さ・注文の流れ。指標で5分足を予測する型は研究（Marshall 2008＝5分足7,846規則→多重検定後ゼロ／Curcio 1997／Schulmeister 2009）でも私たちの約7万通りでも残らず。損小利大は「形」で優位を作らない（癖が無ければ利確に届く確率＝1÷(1+倍率)で期待値0）。5分足の存在意義＝ぶれを測る標準の足（Andersen-Bollerslev・Liu-Patton-Sheppard）と執行の足（AT2）。費用は国内0.2銭で7分の1になるが費用前の力ゼロなら「とんとん」止まり。金融先物取引業協会の実態調査 PDF はクラウドから遮断＝手元で読む

## 🔁 2026-10-01: LP ドル円5分足の「取引→検証→改善」の繰り返し（クラウドで登録と判定の道具・計算とデモは手元）＋LQ 別の出どころの10ラウンド（全部落ち・止めた）
- オーナー「デモで1日2、3回しか出ないシグナルに改善案を検証していたらとんでもなく時間がかかる…10万円のデモ口座で最低1日平均3%以上…ドル円5分足…取引の検証→改善→取引を目標達成まで繰り返す設計」。登録＝`PILLAR_PREREG.md`「LP」（計算より先・01565e2）
- 速くする要＝**改善の繰り返しは過去の実ティック5分足で回す（1周数分）**。デモ（2〜3週間）は関門Aを越えたものだけ。物差し＝1日の損益率（07:00 JST 区切り・1回1%・−3%/日の上限を過去にも入れる）。段（S0 過去の確かめ／S1 デモ0超／S2 +0.3%／S3 +1%／S4 +3%）は**デモの窓（100回かつ10営業日）を満たしてから**上がる・下がらない。関門A の p は確かめた回数の累計（M5-3 の6から・値違いは1ラウンド3つまで）で割る。止める決まり＝12ラウンドで段1に届かない／段0が3回続けてデモで消える
- 🚨 正直な見込み＝**3%/日＝費用後 +3R/日**。ドル円5分足の費用は1回 0.13R・M5-3 の34,816通りで費用前の力ほぼ0。+0.1R/回の力があっても30回/日・ぶれ±5.5%/日で G5（−3%）に7日に1日当たる。段階の一番上として置き、ループは「いまどの段か」を正直に測る
- クラウドで作ったもの＝`loop_judge.py`（日次％・段・関門A・デモの窓・台帳・振り返りの表・金額は台帳に書けない）＋テスト `tests/test_loop_judge.py` 9件。⏳ **手元の番**＝`research/loop/loop_lab.py`（M5 の入口・出口・費用を使い回し・日次の上限を入れる・偽薬・`loop_judge` を import）→ ラウンド1を登録して回す／`research/ea/MW_Loop5.mq5`（デモ・ドル円・自動で入る・1回1%・−3%/日・G4・記録 `mw_loop_log.csv`）。指示文はこの日のクラウドの返答
- 🖥️ **2026-10-01 夕（手元）：道具を作り、ラウンド1（LP-01）を1回数えた＝関門Aを越えず（検証済みへ）**。状態行＝回している・ラウンド 1／12・確かめた回数の累計 7（関門A の p＜0.0071）・デモで続けて消えた数 0／3（止める決まりまでの残り＝11ラウンド・3回）
  - 道具＝`research/loop/loop_lab.py`（手元専用・`python loop_lab.py register|count|report|forward`。M5 の `simulate_batch`・`dedupe`・`entry_signals`・`prep` を使い回し・`loop_judge` を import・台帳は `loop-ledger.json`＋読む版 `LOOP_LEDGER.md`＋ラウンドごとの `review-LP-01.md`）。テスト `research/loop/test_loop_lab.py` 8件＝M5-2 の `gen` と時刻・向き・R・件数が一致／サーバー時刻→UTC は夏冬・米国の夏時間の切り替えをまたいで正しい／07:00 区切り／偽薬の日ごとの計算が `daily_from_r` と一致（−3% で止まる）／種は名前で固定・p の形は `screen_judge.apply_placebo` と同じ／期間の分け方。`tests/test_loop_judge.py` 9/9 も通過。数える前に台帳へ登録（16:08:39）→別の実行で数えた（`count` は1回だけ・登録した rule を台帳から読む）
  - **LP-01**＝E03（ドンチャン20本ブレイク）・入る足が NY 9〜11時・損切り ATR×1.5・利確 ATR×2・36本で手じまい・値違いなし。時間帯は**選ぶ期間の費用の列だけ**で決めた（スプレッド÷ATR の中央値 NY9/10/11時＝0.120/0.107/0.121・成績の列は見ていない）。約束事＝間あけ12本は絞りに通らなかった合図も数える（M5-2 と同じ順）・同時に持つ数は数えない（M5 と同じ）
  - **数字**（日ごとの損益率）：選ぶ 526日・858回（1.63回/日）平均 −0.137%（幅 −0.258〜−0.015%）・費用 0.152%/日・−3%で止めた日 6／確かめ 522日・891回（1.71回/日）平均 **−0.187%（幅 −0.315〜−0.058%）**・費用 0.189%/日・止めた日 10・**偽薬 p=0.925（要る p 0.0071）**・偽薬の平均 −0.178%。費用前の力は選ぶ +0.009R／確かめ +0.002R（費用は1回 0.093R／0.111R）＝**費用が軽い時間でも、価格だけの順張りに力は無かった**（偽薬＝同じ時間のでたらめな足と区別がつかない）
  - 読む表（`review-LP-01.md`）：2連敗のあと／曜日／費用の大きさに一貫した差なし。ATR は小（〜7pips）が両期間で最悪（−0.19／−0.20R）・中が両期間でわずかに上（+0.04／+0.02R・件数 約290で幅は0をまたぐ＝仕組みなし＝根拠にしない）。発表の前後は NY 9時以降の入りなので該当ほぼ0（選ぶ0・確かめ1）
  - 🚨 **見込みの算数**：1.7回/日の費用は −0.15〜0.19%/日。+3%/日を言うには費用前に +3.2%/日＝1回 +1.9R。30回/日に増やすと費用が 3%/日・費用前 +6%/日（1回 +0.2R）が要る。**費用 0.09〜0.11R/回を超える費用前の力が、価格だけの規則では見つかっていない**＝次のラウンドは「費用前の力の出どころ」を言えるものだけ
  - **EA `MW_Loop5.mq5` は作っていない**（登録どおり、関門Aを越えたときだけ）。次のラウンド候補（まだ登録していない）：①日足の向きにそろえる（時系列モメンタム・仕組みはあるが3時間の取引1回に乗る力 約0.03R＜費用＝落ちる見込み・診断用）②発表直後（FOMC・CPI・雇用統計の次の足から）の動きに逆らう／乗る（発表後は2〜6倍動く＝前の ATR で測る1Rに対し費用が軽い。ただし年約30回＝デモの窓100回に3年かかる＝LP の形に合わない→過去だけの別の節）。登録するなら数える前に台帳へ（`RULES` に足して `register`）
- 🖥️ **2026-10-01 夕（手元）：ラウンド2（LP-02）＝候補①を登録して数えた＝関門Aを越えず（検証済みへ）**。LP-01 から**足したのは日足の向きの絞りだけ**（前の日までの終値が20日単純移動平均の上なら買いだけ・下なら売りだけ・日足は 2022-06-01 以降の足だけで作る＝最初の20日は取引しない・間あけは合わない合図も数える）。登録 16:24（数える前・累計 8・要る p 0.05÷8＝0.00625）。偽薬＝同じ時間帯のでたらめな足（向きは本物と同じ並び・日足の向きの絞りは掛けない＝向きにそろえること自体の力も含めて比べる）。`loop_lab.py` に `daily_trend`／`align` と読む表の「買い・売り」を足し、テストは 11/11（日足の向きが前の日だけで決まる・本数の少ない日は数えない・LP-02 の取引は LP-01 の部分集合で向きが日足と一致・LP-02 は LP-01 から1点だけ違う）。LP-01 は同じ件数（858・891）で再現
  - **数字**：選ぶ 345日・453回（1.31回/日）平均 −0.068%（幅 −0.201〜+0.064%）・費用 0.128%/日・止めた日 0／確かめ 359日・473回（1.32回/日）平均 **−0.070%（幅 −0.204〜+0.064%）**・費用 0.151%/日・止めた日 0・**偽薬 p=0.414（要る p 0.00625）**（偽薬の平均 −0.127%）。LP-01（−0.137%／−0.187%）より両期間とも約 +0.07〜+0.12%/日 良い
  - **読み**：費用前の力が**両期間でそろって出た**（1回あたり 選ぶ +0.045R／確かめ +0.062R。LP-01 は +0.009R／+0.002R・見積もりは約0.03R）。ただし費用は 0.097R／0.115R で届かず（費用後 −0.052R／−0.053R）。件数 約460回での幅は ±0.13R/日で0をまたぐ＝**兆しだけ・根拠にしない**（2つの期間をまとめて約1.6σ・ラウンドを重ねたあとなので割り引く）。買いは選ぶ +0.012R／確かめ −0.036R・売りは −0.193R／−0.080R（円安の流れの選ぶ期間は売りが特に負けた）。費用が <0.10R の足は 選ぶ −0.002R／確かめ +0.021R（約300／250回）。ATR 中が選ぶ +0.149R・確かめ −0.005R と一貫せず
  - 状態行＝回している・ラウンド 2／12・確かめた回数の累計 8（関門A の p＜0.0063）・デモで続けて消えた数 0／3。EA は引き続き作らない。**次の候補（まだ登録していない）**：③ LP-02 に「費用 <0.10R の足だけ」（スプレッド÷ATR ≦0.15）を足す＝力 +0.05R に対し費用を 0.07R 前後へ下げる（仕組み＝費用の算数・件数は約2/3＝約0.9回/日・1日平均3%の目標とは桁が違う）／④ 日足の向きを長くする（60日・100日）＝力を大きくする。どちらも「同じ仕組みの強め」で、確かめた回数の累計が 9 以上になる
- 🖥️ **2026-10-01 夕（手元）：ラウンド3（LP-03）＝候補③（LP-02＋費用 <0.10R の足だけ）を登録して数えた＝関門Aを越えず（検証済みへ）**。登録 16:28（累計 9・要る p 0.05÷9＝0.00556）。足したのは費用の絞りだけ（入る足のスプレッド÷直前のATR ≦0.15）。テスト 12/12（LP-03 の取引は LP-02 の部分集合で費用のRが 0.10 以下・LP-03 は LP-02 から1点だけ違う）
  - **数字**：選ぶ 243日・305回（1.26回/日）平均 **−0.003%**（幅 −0.157〜+0.152%）・費用 0.082%/日／確かめ 200日・253回（1.27回/日）平均 **+0.027%**（幅 −0.152〜+0.206%）・費用 0.085%/日・止めた日 0・**偽薬 p=0.256（要る p 0.00556）**（偽薬の平均 −0.076%）。1回あたり 費用前 +0.063R／+0.089R・費用 0.065R／0.068R・費用後 −0.002R／+0.021R（幅 ±0.12〜0.14R）。2期間合算 558回で費用後 +0.008R（±0.092R）
  - **読み**：費用を力の水準まで下げたら、**費用後は初めて0付近**（LP-01 −0.08〜−0.11R → LP-02 −0.05R → LP-03 ≈0）。ただし ①0から区別できない（幅は両側にまたぐ・偽薬と差なし）②この絞りは確かめ期間の表も見たあとに決めた＝確かめ期間の数字は甘い③LP-02 の部分集合なので独立の証拠ではない。買い 選ぶ +0.124R／確かめ +0.046R・売り −0.203R／−0.004R（買い偏り＝円安の流れの影響が残る）。曜日・時間帯・ATR は期間間で一貫せず
  - 🚨 **検出力の算数（台帳の数字から）**：LP-03 確かめの日次のばらつき 約1.29%。デモの日次平均の幅の下限が 0 を超えるのに要る平均＝20日で +0.57%/日・60日で +0.33%・250日（約1年）で +0.16%・500日で +0.11%。LP-03 の力（+0.03%/日）が本物でも、下限>0 になるのは約7,000日後。**登録した段1（デモの幅の下限＞0）は、1日0.1〜0.3%を超える大きさの力でしか言えない**＝いまの候補（費用前 約0.05〜0.09R＝約0.07〜0.11%/日）は、本物でもデモでは確かめられない大きさ。段2（下限>+0.3%）は1年で平均 +0.46%/日が要る
  - 状態行＝回している・ラウンド 3／12・確かめた回数の累計 9（関門A の p＜0.0056）・デモで続けて消えた数 0／3。EA は作らない。次の候補＝④日足の向きを長くする（60・100日）。ただし上の算数から、**価格だけの規則で費用前の力を 0.15R/回以上（≒0.2%/日以上）にする出どころ**を言えないなら、残りのラウンドは使わずに止めるか、LP の段の置き方（検出できる大きさ）をオーナーが決め直すのが先
- 🖥️ **2026-10-01 夕（手元）：オーナー「止めずに20まで登録して回してください」→ LP-04〜LP-20 を数える前に全部登録して数えた＝20ラウンドとも関門Aを越えず・台帳は決まりどおり「止めた」**。①**止める決まりを12→20に改めた**（PREREG「LP」追記①＝commit 1f192e9・`loop_judge.py` の `MAX_ROUNDS`＝8763350・`tests/test_loop_judge.py`＝c7ca131。この2ファイルを `sync_to_github.py` の SYNC_FILES に足した）。②17ラウンドの中身（rule・親・値違い数）は数える前に PREREG へ（指紋 sha256 `7951d2220261…`＝`loop_lab.batch_sha256()`・テストで一致を確かめる）。登録 17:04（累計 26・要る p は 0.0050→0.0019）。**設計に確かめ期間の数字・表は使わず**、見たのは取引の回数と手がかりの分布だけ（LP-06 の離れ 1.5・LP-12 の 0.7・LP-15 を件数不足の E22 から E04 へ）。偽薬は LP-04 から 10,000 回（1,000 回だと p の最小が 0.002 で通れない）
  - 親は全部 LP-03（E03・NY 9〜11時・費用≦0.15・日足20日・S0×P0）で、変えたのは1点：04 日足60日／05 20日と60日の一致／06 離れ≧1.5／07 入口 E25（押し目）／08 利確なし（S0×P7）／09 NY 3〜5時／10 NY 3〜5時＋9〜11時／11 日足の向きに逆らう突破を逆張り（fade）／12 向きの弱い日＋E27 の逆張り／13 1時間足の向きも同じ／14 入口 E23／15 入口 E04／16 その日の動きも同じ／17 ドル全体（ほかの4ペア）の向きも同じ／18 実体≧0.5ATR／19 前の日の向きも同じ／20 20日・60日の一致＋その日の動き
  - **結果**（確かめ期間の日次平均・幅・偽薬 p）：LP-04〜20 の**幅の下限の最大は −0.098%/日（LP-18）・偽薬 p の最小は 0.079（LP-18・要る p 0.0021）**。確かめの日次平均は −0.19%〜+0.08%/日（LP-18 +0.084%・LP-11 +0.065%・LP-16 +0.058%・LP-08 +0.053%）で、プラスは 20 のうち 9（偶然の目安 10）・選ぶ期間も確かめ期間もプラスは LP-05・LP-08・LP-20 の3つ（どれも幅は0をまたぎ偽薬と差なし）。1回あたり**費用前の力は確かめで 18/20・選ぶで 14/20 がプラス**（LP-03 以降の平均 +0.05〜0.1R）だが、費用 0.065〜0.075R（費用の軽い足に絞っても）に届く・超えるところは幅が0をまたぐ。1日あたりの回数 約0.9〜2.6 回＝1日平均は ±0.1%以内で、+3%/日とは桁が2つ違う
  - 読み：①**価格と日足・1時間足・ドル全体・その日の向きを使った規則はどれも、偽薬と区別できる力を示さなかった**（best of 20 の LP-18 でも p=0.079 を20回の中の最良として割り引くとほぼ1）。②費用前の力は小さくプラスに偏る（日足の向きの流れに乗る分）が、費用を引くと0付近＝LP-03 の検出力の算数のとおり、**本物でもデモ（約1年）では確かめられない大きさ**。③台帳の状態＝「20ラウンドで段1に届かなかった（ドル円の5分足・この業者の費用では、前向きで残る決まりは見つからなかった）」。EA（`MW_Loop5.mq5`）は作らない（関門Aを越えたラウンドが無い）。続けるなら、PREREG の決まりどおり**別の仕組みの出どころ（別の足・別の銘柄・別のデータ）を新しい節として登録**（`register_round` は止まった台帳には登録できない）
  - 台帳・読む版＝`research/loop/loop-ledger.json`・`LOOP_LEDGER.md`・`review-LP-01〜20.md`（手元専用）。道具のテスト `research/loop/test_loop_lab.py` 16/16（17ラウンドの中身と PREREG の一致・新しい手がかりが前の日／前の時間だけで決まる・各ラウンドの取引が絞りの条件を満たす・LP-10＝LP-03 と LP-09 の和）、`tests/test_loop_judge.py` 9/9
- 🖥️ **2026-10-01 夜（手元）：LQ＝別の出どころ（取引量・スプレッドの広がり・ほかの7ペア）の10ラウンドを登録して数えた＝全部が関門Aで落ち、台帳は「止めた」**（オーナー「別の出所で新しい登録をして回してください。ローカルでも可能か・今までとかぶらないようにできるか」）。**答え＝ローカルで可能**（`C:\mt5run\m5tick_*.csv` に足ごとのティック数 `tickvol` とスプレッド `spread_open`／`spread_max` があり、ドル円のほか7ペアも同じ形・新しい取得は不要）／**かぶらない**（試行台帳・PREREG の見出し・仮説メモを見て、取引量とスプレッドの広がりを合図にした検証は無いと確認→PREREG「LQ」に「かぶらない表」を置いた。同じ足を使うので日付は重なるが合図の元は別）。MT5 のこの業者は為替86銘柄のみ（金・指数なし）＝別の資産は選べない
  - **登録（数える前に GitHub へ送って固定）**：`PILLAR_PREREG.md`「LQ」（指紋 `837856e413d9…`・判定コード `loop_judge.py` は台帳の見出し・止める回数・文言を引数にしただけで判定は不変・テスト 10/10）。合図 Q01〜Q10＝円ペア先行／ドルペア先行／三角のずれ／取引量の急増×大きな実体／取引量の急増×小さな実体（吸収）／スプレッド急拡大に乗る・逆らう／市場全体の取引量の急増に乗る・逆らう／取引量で重みを付けた売買の偏り。入口の流れ・出口（S0×P0）・費用は LP と同じ・**時間帯と日足の絞りは付けない**（LP の手がかりを重ねない）。確かめ期間は LP と同じ（ドル円 2024-08〜）＝**累計は LP の26から続け、LQ-01=27 … LQ-10=36（要る p 0.0019〜0.0014）**・偽薬 10,000 回・止める決まり10ラウンド
  - **設計に使った数字は件数と列の分布だけ**（成績は見ていない）：LQ-03 の閾値 0.3→0.1（0.3 だと確かめ期間 21回）／LQ-06・07 は「足の始めの2倍」が `spread_max` の記録の時期差（2022年42%・2025年96%）で不安定なため「直前1日の最大スプレッド中央値の3倍」に変え、費用の上限を 0.25 に（0.15 だと82回）。道具＝`research/loop/lq_lab.py`（合図だけ足し、取引づくり・偽薬・読む表は `loop_lab.py` を使う）・テスト `test_lq_lab.py` 5/5（指紋が PREREG と一致・鏡の組・**合図が因果的＝途中で切って作り直しても同じ**・独立のゆっくりした書き方と一致・別台帳に登録）
  - **結果（確かめ期間の日次平均・幅・偽薬 p・要る p）**：LQ-01 −0.292%（−0.515〜−0.069）p=0.77／02 −0.270%（−0.481〜−0.058）p=0.87／03 −0.056%（159回）p=0.72／04 −0.180%（−0.356〜−0.005）p=0.70／05 −0.121%（162回）p=0.82／06 −0.035%（162回）p=0.42／07 −0.041%（163回）p=0.45／08 −0.276%（−0.477〜−0.075）p=0.19／09 **+0.030%**（−0.168〜+0.229）p=0.133／10 −0.093%（−0.286〜+0.099）p=0.58。**幅の下限が0を超えたものは0・p の最小は 0.133（LQ-09・要る 0.0014）**。偽薬の平均が約 −0.33%/日（同じ費用のでたらめな足）なので、LQ-01/02 のマイナスは「偽薬より悪い」ではなく「費用で負ける」
  - **読み**：費用前の力（1回あたり・確かめ）は **−0.15〜+0.014R でほぼ全部マイナス**（LQ-01 −0.072・02 −0.074・08 −0.150・09 +0.014）。①**ほかのペアが先に動く形（LQ-01/02）は力が無い**＝同じ業者の価格は三角の関係で結ばれ、ほかのペアの動きはドル円の次の足の始値にもう織り込まれているという事前の見立てどおり ②取引量・スプレッドの手がかりも、選ぶ期間と確かめ期間で向きが合うものが無い（LQ-04 選ぶ +0.031R／確かめ −0.087R・LQ-06 +0.081R／−0.038R）③鏡の組（06/07・08/09）は両方とも費用前 −0.04〜+0.01R＝向きの偏りが無い。**LP の20ラウンドと合わせ、ドル円5分足の「価格・日足・時間帯・取引量・スプレッド・ほかのペア」では前向きで残る決まりは見つからなかった**（確かめ期間を36回使い回したうえで、最良でも偽薬と区別できない）
  - 台帳＝`research/loop/lq-ledger.json`・`LQ_LEDGER.md`・`review-LQ-01〜10.md`（手元専用）。試行台帳に LP（20腕）と LQ（10腕）を足した（`research/trial_ledger.json`・mt5_m5 は変種 49,185＝偶然の天井 年率シャープ比≈2.0＝⚠️超過のまま）。EA は作らない。**次に続けるなら**＝①新しい節で別の出どころ（別の足＝1分足・15分足／別の資産＝この業者に無いので Yahoo の金・指数の5分足〔直近60日のみ〕／別のデータ＝発表カレンダーの結果値・ニュースの時刻）②LP の段の置き方（検出できる大きさ）をオーナーと決め直す。LP＋LQ の30ラウンドで「ドル円5分足の価格まわり」はここで区切りにするのが正直な読み

## 🔬 2026-10-01 夜: 五分足の「あらゆる組み合わせ」＝ST 状態→次の動きの全数検定（2ラウンド）＋LI 指値で入ると成行より良いか（オーナー「五分足であらゆる組み合わせを考えてください」→提案の1と2→「1と2を登録して回してください」）
- **結論先に**：ST＝**合格0**（ラウンド1は合格296だったが**費用の計算の誤り**・直したラウンド2は凍結61件のうち確かめで多重検定を越えたもの0）／LI＝**差なし**（どの δ も指値で入った取引は費用後マイナスで、でたらめな足の指値と区別できない）。**5分足の価格・取引量・スプレッド・時間帯・日足の向きなどの状態には、この業者の費用を超える偏りは見つからなかった**＝5分足の「状態×入口×出口」の探し方はここで区切り（登録どおり、軸を足して数え直さない）
- 🚨 **ST ラウンド1の合格296は「NY17時（サーバー0時）の切り替わりをまたぐ売り」の費用の誤り**：売りは売値で入り**買値＝売値＋スプレッド**で出るのに、M5 系の約束（スプレッドは入る足の始まりの値を入る時に1回）で出る側にも入る足の小さなスプレッドを使った。切り替わりではスプレッドが通常の6〜9倍に広がる（ポンド円のスプレッド÷ATR の中央値 NY16時 0.35→NY17時 1.88）ので、NY16時台に入る6〜12本先の売りが +1.0〜+2.1 ATR の偽の利益になった。296件は全部「時間帯=16・売り・ポンド円/ユーロ円/豪ドル円」＝一色だったのが手がかり。出る足のスプレッドで計算し直すと上位60件の平均が +1.39→−0.85 ATR。**判定は消さず**、ラウンド2（出る側の売りの費用を出る時のスプレッド・BH の m=600＝確かめ期間2回目）を**数える前に登録**して数え直した（`PILLAR_PREREG.md`「ST ラウンド2」）。M5・LP・LQ も同じ約束だったが、誤りは上振れ側で結論（すべて費用負け）は変わらない＝メモ `reference_m5_rollover_cost_artifact`
- **ST の中身**（`PILLAR_PREREG.md`「ST」・`research/loop/st_lab.py`・テスト `test_st_lab.py` 6/6）：8ペア5分足（2022-06〜2026-09）で、出口なし（次の足の始値で入り h＝3・6・12 本あとの終値で出る）の費用後の損益を、**12軸（時間帯・曜日・直前6本の動き・直前の足・取引量・スプレッド・ボラ水準・日足の向き・前の日の向き・日中の動き・範囲内の位置・市場全体の取引量）の1〜3軸の組み合わせ（セル23,773）**で測った。単位（ペア×セル×本数）約34.4万。選ぶ（〜2024-07）で向きを決め t≧3.0（件数300・日数60）の上位300（ドル円は参考50・判定に数えない＝確かめ期間を36回使い回したため）を**凍結してから**確かめ（2024-08〜・1回）。合格＝BH（q=0.05）＋前半後半ともプラス＋件数200。ラウンド1は選ぶで関門を越えた500・ラウンド2は **61（最大 t=5.0）**。読む表（`research/loop/st2/st-reading.md`）：**状態なしの買い・売りの費用後の平均は全ペアで −0.22〜−0.73 ATR**（費用 0.2〜0.5）・両期間で偏りの向きが合うセルで費用を超えるものは見かけ上1,185/113,174だが検定は通っていない
- **LI の中身**（`PILLAR_PREREG.md`「LI」・`research/loop/li_lab.py`・テスト `test_li_lab.py` 6/6）：オーナー提案の「指値でスプレッドを減らせる」は、**登録の前に詰めたら成り立たないと分かった**（買い指値は買値＝売値＋スプレッドで約定する＝入った直後に払ったスプレッドは成行と同じ。指値が違う結果になるのは押し目という選別が先の値動きに偏りを作るときだけ）。そこで「指値で入った取引そのものが費用後でプラスか・でたらめな足の同じ指値より良いか」を測った（δ＝0.25・0.5・1.0 ATR・待ち3本・M5 の E01〜E32・8ペア全期間・約365万合図・NY17時の切り替わりをまたぐ窓は数える前に除外）。結果：1回あたり R（指値）**−0.273／−0.268／−0.273**（p=1.0）・成行（全合図）−0.257・でたらめな足の指値 −0.272／−0.267／−0.270・差の p=0.65／0.61／0.77。入った率 0.81／0.64／0.37。**100合図あたりの R は −10〜−22 で成行（−25.7）より良く見えるが、取引を減らしただけ**（1回あたりは良くならない）。ペア別・入口別も全部マイナス（読むだけ）
- 試行台帳に ST-R1（34.4万）・ST-R2（同じ単位・新規0）・LI（3）を足した（mt5_m5 は変種 約39.3万）。EA は作らない。**次に続けるなら**＝①別の足（1分足・15分足）や別の資産（この業者に無い）②MT5 の実ティックで出る時のスプレッド・約定の滑りを入れた確かめ（ST・LI とも合格が無いので不要）③LP の段の置き方の見直し。5分足の価格まわりは LP・LQ・ST・LI で区切り

## 🤖 2026-09-30 夜: 自動売買の3本（守り AT1・5分足 AT2・4時間足デモ AT3）を登録してデータの道具を作った（クラウド）→ ⏳ EA は手元
- オーナー「最終目標は自動売買」「主戦場はロンドン時間の5分足とスイングの4時間足。攻めの自動化と守りの自動化を両方同時に進めて」。登録＝`PILLAR_PREREG.md`「AT」（作る前にコミット）
- **AT1 守りの見張り番 `MW_Guard`**（本番・手動も全部）：G1 損切りなし→2%の位置に置く／G2 2%超→ロットを減らす／G3 同じ通貨の同じ向きの合計2%超→新しいほうを決済／G4 重要発表の60分前〜30分後に建てたら決済・5分足は5分前に決済／G5 1日−3%（**値はオーナー確認待ち＝それまで通知だけ**）／G6 金曜15:00 スイング決済／G7 往復ビンタは通知。段階＝デモで強制1週→本番で見張りだけ2週→本番で強制
- **AT2 5分足の執行アシスト `MW_Scalp5`**：ボタンで入る。1R＝5分足 ATR(14)×1.5・ロット＝残高1%・利確 ATR×2／×3 の半分ずつ・+1R で建値・日本時間18:00 決済・窓（15:00〜17:59）外／発表前後／スプレッド÷ATR＞0.25 は建てない。記録は `MY_TRADING_RULES.md` のデイトレ事前登録（30回ごと）で判定・**手元だけ**
- **AT3 4時間足のデモ自動発注 `MW_Swing4H`**：メールで届いた合図（`promoted_hit`／`watch_hit`）を受け取れた時点で建てる。サイトの計画どおり（建値なし・7日）＋金曜15:00 決済。90分より後・ATR×0.5 以上離れた・G3/G4/G6 は建てない。2026-10-01 以降だけ数え、300回でマイナスならストップ・1000回で判定。**本番へは tracker の昇格＋デモ30回で下限＞0 の両方**
- クラウドで作ったもの＝`build_signals_recent.py`（technical-alerts.yml が `signals-recent.json`＝直近7日の4時間足・約40KB を書く・`|| true`・SYNC禁忌）／`ea_bridge.py`（手元で5分ごと→ Common\Files に `mw_events.csv`・`mw_orders.csv`・`mw_bridge_status.csv`＝UTF-16）／`ea_ledger.py`（EA の記録→ AT3 は `auto-forward.json`〔R だけ・送る・`verified_list.py` の SOURCES 登録済み〕、AT1・AT2 は `research/ea/` の報告）／検証済みリストと昇格リストが R の単位を読めるように（`unit: R`）／テスト `tests/test_ea_tools.py` 10件
- 🚨 **EA（MQL4）は手元の `research/ea/` にだけ置く**（GitHub Pages がリポジトリの全ファイルを配信するため、自動売買のプログラムをサイトから配らない）。⏳ 手元の番＝EA 3本を書いてコンパイル→デモで試す（指示文はこの日のクラウドのセッションの返答）
- 🆕 **2026-10-01 手元：EA 3本を書いてコンパイルまで済んだ**（`research/ea/`・使い方＝`README_EA.md`）。本番口座は **MT4（BigBoss）**。`symbols.json`＝NKD=F→N225_JPY／ES=F→SP500_USD／NQ=F→NASDAQ_USD／YM=F→DOW30_USD／^FTSE→UK100_GBP／GC=F→GOLD_USD／SI=F→SILVER_USD／CL=F→OILWTI_USD／BTC-USD→BTCUSDT（為替は接尾辞なし）。`mw discipline` の違反上位＝R3 指数の重ね張り（→G3）／R5 損切り無し（→G1）／R2 発表またぎ（→G4）
  - 作ったもの：`MW_Guard`（AT1・G1〜G7・決まりごとに オフ／見張りだけ／強制・既定は見張りだけ）／`MW_Scalp5`（AT2・ボタン）／`MW_Swing4H`（AT3・デモ口座だけ）／`MW_GuardLogic.mqh`（判断を純粋な関数に分けた＝口座なしで境界まで試せる）／`MW_Common.mqh`／自己テスト `MW_SelfTest`(139)＋`MW_SelfTest2`(156)＝全 PASS（`python research/ea/run_selftest.py`）／デモ口座で決まりを破って自分で判定する `MW_GuardDemoTest`／`build.py`・`deploy.py`・`install_tasks.py`（dry-run 既定）・`make_test_orders.py`
  - **A（コンパイル・口座なしの検証）は済**。ストラテジーテスター（MT4 の CLI からは起動できなかった＝口座・サーバーの文脈が要る）とデモ口座の B・C は**オーナーの手元で**（手順は README_EA.md の 3.A〜C）。**発注まわり（OrderSend/Close/Modify）は口座なしでは試せない**＝B が唯一の確認
  - 自己テストで見つけて直した本物の欠陥：①損切りが建値より有利な側（建値ストップ・利益確保）でも「損失」に数えて G2 が一部決済してしまう（Scalp5 の +1R 建値移動後に起こる）→ `MwLossDist`（損する側だけ・有利なら0）②G5「届いたら」が −3.000% ちょうどで止まらない（許容の向きが逆）
  - 🔎 **独立レビュー（Opus）で見つかった欠陥を直した**（詳細と「オーナーの判断が要る5点」は README_EA.md の 6）：起動直後は時刻の想定を照合できるまで時刻の決まりを見張りだけに／「30秒」をサーバー時刻どうしで測る／一部決済で 5分足の目印（コメント）が消える→元をたどる／G6 の窓の終わりを週明けの取引再開（夏 21:00 GMT）に／G3 は指数の買いどうしだけ／通知は1秒2通・1分10通の上限を守り列に並べる／失敗した決済を間引く／記録に書けなかったら控えを残す／AT3 は1本ごとに控えを書き二重に建てない／AT2 の ATR を Wilder に（サイト・M6 と同じ）／本番で G5 を強制にできない（`G5_AllowEnforceReal`）。✅ **オーナー決定（同日・PILLAR_PREREG「AT」に追記済み）**：G2 は G1 が置いた損切りを動かされるまで対象にしない／G3 に金・原油・ビットコインは入れない／AT3 は金・原油・ビットコインを建てない（`excluded_symbol`・symbols.json の対応は G4 のために残す）／AT3 はいま為替だけ（`FxOnly`・株価指数は距離を当てはめるやり方を登録してから）。✅ タスク **MW_EA_Bridge を登録**（**5分ごと**＝登録どおり・pythonw.exe で窓を出さない・ログイン時にも1回・`install_tasks.py --run/--remove`・実行は結果0＝発表3件・合図6件を書いた）。✅ **AT2 も決定（同日・「おすすめの案で」・PILLAR_PREREG 追記）**：最小ロットは1本ずつで見る（実装どおり）／発表データが古い・無いときは建てない（`RefuseIfDataStale` 既定 true）。sync も済み
  - `ea_bridge.py` も直した（`signals-recent.json` が GitHub に無い間は 404 で落ち、発表ファイルも状態ファイルも書かれず G4 が効かなくなる）＋テスト 11件。✅ **2026-10-01 09:02 に GitHub へ送信済み**（ee64192・`ea_bridge.py`・`ea_ledger.py`・`tests/test_ea_tools.py` を SYNC_FILES に追加。`MY_TRADING_RULES.md` は SYNC_FILES でコメントにしてあるので送られない＝auto_pull の点検はコメントの行まで数えるので「未送信」と出るが無視してよい）
  - 🆕 **AT3 は BigBoss の MT5 のデモ口座（ヘッジング型）で動かす**（2026-10-01 オーナー「MT5 でもできませんか」→「進めてください」・PILLAR_PREREG「AT」追記済み）：`MW_Swing4H.mq5`（MT5 用に書き直し・中身の決まりは同じ・記録の形も同じ＝ea_ledger.py はそのまま）。`MW_Common.mqh` は `#ifdef __MQL5__` で MT5 でもコンパイルできるようにした（MT4 は `#ifdef __MQL4__` の中を元のまま・自己テスト 139＋156 で変わらないことを確認）・`MW_Compat5.mqh`（TimeYear など）。⚠️ **MT5 の自己テスト `MW_SelfTest5` は手元の持ち運び版では走らない**（口座につながっていない MT5 は EA の起動を始めない＝2026-10-01 試して「initializing … execution canceled」）→ オーナーの MT5 に1回付けて確かめる（README_EA.md の C）。`build.py` は .mq5 も・`deploy.py --mt5`。BigBoss の MT4 のサーバー時刻は GMT+3/+2 の決まりどおり（1分足の週明け71回で確認）。MT5 版はサーバー時刻と GMT の差をその場で測る
  - 🆕 **AT3 は1か月で1回だけ区切る**（2026-10-01 オーナー「2年も検証していたら長すぎる」・数え始める前に PILLAR_PREREG「AT」の追記へ）：10/1〜10/31（日本時間）に届いた合図だけ・EA は `CutAfterJst="2026.11.01 00:00"` 以降の合図を `after_cut` で見送る・**11/8 以降に `ea_ledger.py` を1回動かして判定**（幅の下限＞0＝プラス／それ以外＝ストップ・一度出たら変えない）・300回/1000回は AT3 に使わない・本番へ移す条件（デモ30回以上で下限＞0）は不変。見込みは30〜40回＝主に「自動で建てたときのずれ」を測る1か月。📅 **11/8 以降のセッションで `python ea_ledger.py --files "%APPDATA%\MetaQuotes\Terminal\Common\Files"` を回す**
  - タスクは5分ごと・`StaleMin` も登録どおり30分に戻した（`run_bridge.cmd` は理由不明のまま消えたので使わない）。 🆕 シグナル研究ページ「🗺️ いま検証中のこと」の先頭に「📋 研究中・検証中の一覧」（2026-10-01 オーナー依頼・`research_map.py` の `collect_studies`＝記録から進み具合を読み、判定が出たら外れる。個人の取引と research/ だけの研究は載せず「手元だけの研究がある」とだけ書く）。`auto-forward.json` は初回の `ea_ledger.py` 実行後にできたら SYNC_FILES へ（無い間は入れられない＝sync が欠落で止まる）
  - 🆕 **2026-10-01 昼（手元）：MT5 版 AT3 の独立点検の欠陥を直して MT5 に置いた**（`research/ea/REVIEW_MT5_2026-10-01.md` の重大2・直すべき3・小さい5。決まり・値・記録の24列は不変）。起動直後・接続が切れている間は判断しない（接続・ログイン・残高がそろってからデモ・ヘッジングを確かめる）／気配値が2分より古い間は moved・crossed を決めない／建てた直後の一覧の遅れ（約定から値を取る・2秒待つ・G3 に建てたばかりの玉も数える・損切りが無い玉は付け直す）／結果が分からない送信はすぐ送り直さず、注文のコメント「4H1 <合図の短い id>」で建玉・約定・処理待ちの注文を探してから／記録の二重書き・控えの risk・時差（2か3時間だけ採る）・口座側の自動売買の許可・**MT4 と MT5 をまたぐ二重起動の印** `mw_swing4h_lock.csv`（MT4 版の Swing4H にも足した）。再点検（Opus）＝重大なし・指摘も直した。8本 0 errors・0 warnings・MT4 の自己テスト **139＋177 全 PASS**。MT5 に `deploy.py --mt5 --apply`、MT4 の置き場は**ソースと Swing4H だけ**そろえた（MW_Guard などの .ex4 は触っていない）。詳細は README_EA.md の 3.C。✅ **14:19 MT5（デモ 2900083790・ヘッジング）で MW_SelfTest5＝90 全 PASS**（初回は試験の期待値の誤り1件＝G3 の上限ちょうどは「超えない」が正しい・MT4 の g3_two_at_limit_ok と同じ→試験を直した。時差3時間・9ペアあり・約定 FOK・アルゴ取引は有効）。自己テストは GBPJPY H4 のチャートに付いたまま。✅ **14:33 オーナーが MW_Swing4H（MT5）を GBPJPY H4 に付けた＝「起動：デモ口座・ヘッジング / 口座 2900083790 / サーバー時刻−GMT 3.00」**。残っていた合図6件は決まりどおり見送り（為替5件 `late_over_90min`＝9/30 23:47 と 10/1 09:03 JST の合図・YM=F 1件 `not_fx`）。印 `mw_swing4h_lock.csv` も書き直されている。⚠️ 14:37 オーナーが立ち上げ直したら EA が消えていた＝最初に Claude が `/config`（起動設定）で開いた GBPJPY H4 のチャートと「アルゴリズム取引」の有効は、その回の変更として保存されなかった（**起動設定で立ち上げた回の変更は残らない**。EA の作りの問題ではない）→ 普通に立ち上げた状態で GBPJPY H4 のチャートを開き直した。✅ **デモ口座の残高は10万円のまま**（14:43 オーナー決定・PILLAR_PREREG「AT」に追記＝1本500円なので直近の為替の合図の約47%が `lot_min` の見込み・R で数えるので物差しは不変）。✅ **15:00 オーナーが付け直し・アルゴ取引を有効に → 15:00:38「起動」→ 15:01 普通に閉じて立ち上げ直し → 15:02:00 もう一度「起動」・ボタンも緑のまま＝AT3 は MT5 デモで動作中**（扱い済みの合図6件は覚えていて再処理なし）。📅 次＝最初に建てたとき `mw_swing4h_state.csv` と建玉のコメント「4H1 …」を確かめる／11/8 以降に `ea_ledger.py` を1回。⚠️ 前のセッションの「📋 研究中・検証中の一覧」は Actions の Python 3.11 で構文エラー（f-string の中のバックスラッシュ）→ クラウドが 3ed0ae2 で直した。**手元の起動時の auto_pull が失敗していたので、送る前に `python auto_pull.py` をやり直して取り込んだ**
  - 決めてもらいたいこと（値は変えていない）：G5 は「日本時間 07:00 区切り・その日の初めの残高（いまの残高−その日の確定損益−入出金）に対する確定＋含み損益の％」で実装した＝これでよいか／5分足の G6 は金曜だけでよいか。✅ **サーバー時刻の想定は BigBoss の実際と合う**（2026-10-01 手元の MT4 の1分足 2025-04〜2026-09 の週明け71回で確認＝米国の夏時間中 GMT+3・それ以外 GMT+2。米国と欧州の切り替えがずれる 2026-03-09・03-23 の週も +3、2025-11-03 の週から +2）。AT3 の為替以外は見送りに決まったので不要。⚠️ **この MT4 には BigBoss のデモ口座が無い**（履歴は BigBossLtd-LIVE と古い BIGBOSSHoldings-LIVE だけ・MetaQuotes-Demo は空）＝AT3 で「BigBoss で自動に建てたときのずれ」を測るなら、オーナーが MT4 の「ファイル→デモ口座の申請」で BigBoss のデモ口座を作ってから
  - ☁️ **2026-10-01 クラウド：AT3 の振り返りと「直す候補」を足した**（オーナーの質問「売買が成立した後にはその取引の分析して改善される設計になっていますか」→ 答え＝記録と判定はあったが「なぜ・何を直すか」が無く、登録で約束した「サイトの記録との差」も未実装だった）。登録＝`PILLAR_PREREG.md`「AT」の追記（数える前）。`ea_ledger.py` が数えるたびに `research/ea/at3-review.md`＝ずれ（遅れ・入った値のずれ R・1本目の結果がサイトの記録と変わった回・サイトの記録との差）／見送りの答え合わせ（理由ごとにサイトの記録の成績）／AI の敗因の数／**直す候補①〜⑥**（遅れ60分超・ずれ0.10R超・負けに変わった3回以上・見送りが0.3R以上良い・lot_min 30%超・デモがサイトより0.2R以上悪い）。**候補は自動では入れない**＝11/8 の判定のあと次の期間を登録するときに選ぶ。サイトの記録は `--signals-log signals-log.json`（auto_pull の最新）。テスト 14件
  - ☁️ **2026-10-01 クラウド：AT4 約定の試験を登録して数える道具を作った**（オーナー「取引のズレを確認するぐらいだったら1日に100回ぐらい取引してデモで取引すれば確認できるんじゃないですか」）。実測＝合図が出てから GitHub に記録されるまで中央値0.8分（最大1.2分）→ 橋渡し5分以内＋EA 1分以内＝**AT3 の遅れは数分**（4時間足の区切りから合図までの中央値107分はサイトの記録にすでに入っている＝ずれではない）。登録＝`PILLAR_PREREG.md`「AT」の AT4（試す前）：MT5 デモ・日本時間15:00〜翌02:00 に6分ごと・0.01ロットを成行で建てて60秒後に決済・買い売り交互・3営業日（約300回）・AT3 の判定と G3 に混ぜない・本番では行わない。`ea_ledger.py` が `mw_probe_log.csv` から `research/ea/at4-probe.md`（ペア別・時間別のスプレッド・滑り・約定時間・費用÷1R）。テスト17件。⏳ 手元＝`MW_ExecProbe.mq5` を作って3日回す
  - 🖥️ **2026-10-01 夕（手元）：AT4 約定の試験の EA `MW_ExecProbe.mq5` を作り、コンパイル（0 errors・0 warnings）して MT5 の `MQL5\Experts\MW_EA\` に置いた**（`research/ea/`・使い方＝README_EA.md「C2」）。決まり・値（6分・60秒・3営業日・0.01 ロット・15:00〜翌02:00）は登録どおり・変えていない。為替9ペアを順に・買い売り交互・損切りなしの成行・60秒後に成行決済→ `mw_probe_log.csv`（登録の14列）／失敗は `mw_probe_fail.csv`。⏳ **付けるのはオーナー**（MT5 の画面操作の許可は拒否された＝AT3 のときと同じ形）：MT5 で AT3 の GBPJPY H4 とは別の新しいチャート（EURUSD M5 など）を開き、ナビゲーター→MW_EA→MW_ExecProbe を付けて「アルゴリズム取引を許可」にチェック・入力は既定のまま。エキスパートのタブに「MW_ExecProbe 起動：デモ口座・ヘッジング」が出て、次の6分の枠で最初の1往復。**付けた日の窓も1日と数える**＝木・金・月の3つ目（10/5 月）の窓が終わる 10/6 火 02:00 JST に自分で止まって外れる（スマホにも知らせる。付けた日がずれればそれに合わせてずれる）。止まったら `python ea_ledger.py --files "%APPDATA%\MetaQuotes\Terminal\Common\Files"` → `research/ea/at4-probe.md`（手元専用・送らない）→ **結果をここに書く（⏳）**。🔎 **AT3 と混ざらないことの確かめ（読んで確かめた＝動かして試したものではない）**：AT3 の G3 は全部の建玉を見るが、損切りが付いていない建玉は数えない（`MW_Swing4H.mq5:358` の `if(psl <= 0) continue;`）。試験の建玉は損切りなし＝G3 に入らない。ほかの AT3 の読み取り（`FindMine`・世話）はマジック番号 4004 で絞っていて、試験は 4900・別の記録・別の印（`MWP_`・`MWP4_`）。登録の「別のデモ口座で」に回す必要はなかった。⚠️ **ただし AT3 に届く影響が1つある＝デモの残高が減る**（登録には書いていなかった）：1日約110往復×スプレッドで、3日で残高10万円の約7〜10%の見込み。AT3 のロットは「残高の1%」なので、`lot_min`（最小ロット未満）で見送る合図が増えうる（R で数えるので物差しは変わらない）。EA は費用の合計が開始時の残高の15%（`MaxCostPct`）を超えたら自分で止まる。**実際の費用は at4-probe.md の回数×費用と残高の推移で報告する**。試験の2つの安全：同時に1本だけ建てる・決済に失敗したら2秒ごとにやり直す（3回続いたらスマホへ）・外れるときに持っていたら閉じる。時間の窓・営業日・6分の格子の計算は Python に写して 10/1〜10/6 で確かめた（枠は1窓110・3つ目の窓の終わり＝10/6 02:00 JST）。EA そのものは MT5 で動かしていない＝**最初の数往復でエキスパートのタブと `mw_probe_log.csv` を見て確かめる**
  - 🖥️ **2026-10-01 16:02 AT4 の EA をオーナーが付けた＝動作中**（デモ 2900083790・開始残高 100000・EURUSD H1 のチャート）。16:06 から6分ごとに記録（16:37 時点で 6 往復・`mw_probe_fail.csv` なし・順番と買い売り交互は計画どおり・建て/決済の応答は約300ms）。停止＝木・金・月の窓が終わる 10/6 火 02:00 JST（PC が止まっていた窓があれば、その分あとにずれる）。⚠️ 試験の時間帯（木金 15:00〜翌02:00・月 15:00〜火 02:00）は PC と MT5 をつけたままにする。🚨 **AT3 の「アルゴリズム取引を許可」が EA 個別で外れていた（15:30〜16:44 頃）**：15:30 に「自動売買が止まっている：この EA の設定で『アルゴ取引を許可』が外れている」と出ていた（スマホ通知は MetaQuotes ID 未設定で err=4517＝エキスパートのタブにしか出ない）。15:21 JST の AUDUSD の合図（`AUDUSD=X_4h_20261001_1521`・watch）がそのあいだ扱われず、オーナーが 16:44 頃に許可を入れた直後の 16:45 に `moved_over_0.5atr` で見送りになった。⚠️ **この見送りの本当の原因は『許可が外れていたこと』**（記録の理由は moved になっている）＝**11/8 の AT3 の判定・振り返りで、この1件は「普通の moved」と同じに読まない**（建てられた可能性があった合図を、設定の抜けで1件失った）。判定の物差しは変えない・ただし報告に添える。日本語版 MT5 の設定画面は「全般」ではなく **「共有」タブ**（右クリック→エキスパートリスト→EA を選ぶ→プロパティ→共有→アルゴリズム取引を許可）。以後、MT5 を立ち上げ直したら AT3・AT4 の両方でこの許可を確かめる

## 🧮 2026-09-30 夜: M6 ポンド円・ロンドン時間の総当たり＋昇格リスト（クラウドで仕組み・計算は手元）
- オーナー「手元のMT5のテスターで、すべての組み合わせを1回ずつ…ロンドンの時間帯でポンド円の1銘柄だけ…良いものは昇格リスト、悪いものは検証済みリスト…後に改善して再検証したい」
- 登録＝`PILLAR_PREREG.md`「M6」（計算より先にコミット）。足3（5分・15分・1時間）×入口32×出口64＝**6,144通り**・入るのは現地 08:00〜15:59・17:00 で必ず手じまい・期間 2022-06-01〜2026-09-24（BigBoss で遡れる限り）
- 関門＝件数200・95%の幅がまるごと0より上・多重検定（ベンヤミニ・ホッホベルク・**これまでに数えた総数で割る**）・前半後半とも＋4時期中3つ＋・偽薬1,000回 p＜0.05 → 昇格候補 → MT5 の実ティックで1回 → 前向き（300回でマイナスならストップ・1000回で判定）
- クラウドで作ったもの＝`screen_judge.py`（判定・手元が import）／`promotion_list.py`→`promotion-list.md`（**メールの昇格エッジとは別物**）／`verified_list.py` に「総当たりのふるい分け」の節（理由別の件数・直す出発点の候補20）／`research-lists.yml`（`*-screen.json` が届いたら組み立て直す）／テスト `tests/test_screen_judge.py` 10件
- ✅ **ラウンド1を手元で1回数えた（2026-09-30 夜）＝昇格候補 0・全部が検証済みリストへ**。`research/mt5/m6_screen.py`（テスト `research/mt5/test_m6_screen.py` 13件＝M5-1 の `simulate_batch` と17:00手じまいなしで完全一致／全64出口をスカラー版と突合／ロンドン夏冬時間・08:00〜15:59・17:00／間あけ／6,144通り／費用の向き／先を見ない）。記録＝`m6-screen.json`（送信済み・`research-lists.yml` が成功し `verified-list.md`・`promotion-list.md` に反映を確認）。全部の表は手元 `research/mt5/m6/m6-screen-full.csv`・読むための表は `m6-result.md`
- 数字（R・件数・理由別）：6,144通りの内訳＝件数不足 64／費用後マイナス 3,350／0と区別できない 2,729／偶然の範囲 1／時期で割れた 0／偽薬と差なし 0／**昇格候補 0**（偽薬にかけたものも0）。期待値がプラス＝5分足 6／2,048・15分足 85／2,048・1時間足 479／2,048（勝率の中央値 0.340／0.373／0.424・期待値の中央値 −0.112R／−0.053R／−0.023R）。スプレッド÷ATR の中央値＝0.153／0.092／0.048。直す出発点の候補は1件だけ＝`M6-H1-E02-S7P2`（1時間足・終値が200本指数平滑を抜ける・ドンチャン20本の損切り・ボリンジャー+2σ利確・464回・+0.089R［+0.003〜+0.174］・t 2.03＝多重検定を越えず）
- 実行の記録：データ＝`C:\mt5run\m5tick_GBPJPY.csv`（M5-1 で書き出したもの・書き出し直しなし）。数えた期間＝取引の最初〜最後（ロンドンの日付）2022-06-01〜2026-09-24（ファイル自体は 2016-01-03〜だが 2022-06 より前は使わない決まり）。計算は約76秒。**やり直し1回**＝最初の実行は結果を保存する直前に作業フォルダーの違いで `PILLAR_PREREG.md` が読めず止まった（計算のあと・結果は見ていない）→ `m6_screen.py` の先頭で作業フォルダーをリポジトリ直下にして同じ計算を再実行（決まり・`screen_judge.py` は不変）。決めた細部＝間あけは M5-2 と同じく「全部の合図に間あけしてから 08:00〜15:59 の枠で絞る」／17:00 の足が欠けたら次の足の始値／偽薬は昇格候補が0で不要だったため未実行（コードとテストは用意済み）
- 読み：登録前の見込みどおり。5分足は費用が重く（スプレッド÷ATR 0.15）プラスの組み合わせは 0.3%、足を長くするほど増える（費用比が下がる）が、関門を越えるものはなし。M5-2 のラウンド2（15分足・1時間足）と同じ向き。**昇格候補が0なので MT5 の確かめ（M6ConfirmEA）は不要**。次は登録してから：ラウンド2（`PILLAR_PREREG.md`「直して数え直す」＝直す中身と理由を先に登録・m は 6,144 に足す）か、別の業者データで遡る（別ラウンド）。出発点の候補は勝者の呪いに注意
- ✅ **ラウンド2（日本時間 15:00〜18:00・5分足・オーナー指定）も昇格候補 0（2026-09-30 夜）**。登録＝`PILLAR_PREREG.md`「M6 ラウンド2」（計算より先に送信・r1 の指紋は不変を確認）。入る＝日本時間 15:00〜17:59 の足・出る＝18:00 の足の始値（最長36本）・2,048通り・m＝8,192。計算＝`research/mt5/m6_r2.py`（テスト `test_m6_r2.py` 6件＋r1の13件が通過）・約89秒・やり直しなし（最初に import の書き漏れで止まったが計算前）。記録は `m6-screen.json` に r2 を足して送信（`research-lists.yml` 成功・r1 の判定は不変を確認・r2 の節の指紋は記録の `prereg_r2_sha256`）
- 数字：費用後マイナス 1,833／0と区別できない 215／その他 0／昇格候補 0。期待値がプラス 15／2,048（0.7%）・勝率の中央値 0.350・期待値の中央値 −0.115R・スプレッド÷ATR の中央値 0.176（r1 の5分足 0.153 より重い＝この枠は費用が軽くならなかった）。最高＝`M6-M5-E04-S1P7-r2`（ドンチャン55本ブレイク・直近10本安値の損切り・利確なし）1,537回・+0.055R［−0.057〜+0.166］・t 0.96。偽薬・MT5 の確かめは不要。読み＝**時間帯を日本時間の3時間に絞っても5分足は差なし**。5分足×ロンドン枠は r1・r2 とも全滅
- ✅ **ラウンド3（日本時間 15:00〜18:00・15分足と1時間足）も昇格候補 0（2026-09-30 夜）**。登録＝`PILLAR_PREREG.md`「M6 ラウンド3」（計算より先に送信・r1/r2 の指紋は不変を確認）。足だけ変えた 4,096通り・m＝12,288。計算＝`research/mt5/m6_r3.py`（テスト `test_m6_r3.py` 4件＋r1・r2 の19件が通過）・約26秒。**やり直し1回**＝最初の実行は判定と記録の保存のあと、結果の表を書く段で `first_last['M5']` が無くて止まった（表示の誤り）→ 記録を r2 のバックアップ（`research/mt5/m6/m6-screen-r2-backup.json`）へ戻し、`m6_screen.py` の表の書き方を直して同じ計算を再実行（判定は決定的・数字は見る前に差し替え）
- 数字：件数不足 832／費用後マイナス 1,028／0と区別できない 2,236／その他 0／昇格候補 0。期待値がプラス＝15分足 99／2,048（4.8%）・1時間足 353／2,048（17.2%）。スプレッド÷ATR の中央値 0.109／0.051。勝率の中央値 0.398／0.437。1時間足は取引が少なく（入る足が1日最大3本）832通りが件数200未満。t の上位＝`M6-M15-E12-S6P0-r3`（ボリンジャー帯ブレイク・25本平均の損切り・固定利確）1,225回・+0.046R［−0.015〜+0.106］・t 1.48。読み＝ラウンド1と同じ向き（足が長いほど費用が軽く、プラスの組み合わせが増える）が枠を絞っても出たが、関門を越えるものは無し。**M6（ポンド円・ロンドン時間 5分足〜1時間足）はr1〜r3で昇格候補ゼロ＝検証済みリストへ**
- ☁️ **クラウドで確認（2026-09-30 夜）**：登録→計算の順（r1 登録 20:24→結果 20:53／r2 21:15→21:19／r3 21:46→21:47）・3つの節の指紋が記録と一致・2つのリストに反映済み（昇格リストは空）。**読み＝費用を足し戻すと、典型的な組み合わせの期待値はほぼ0**（費用＝スプレッド÷ATR÷1.5 を中央値に足すと r1 5分足 −0.010R・15分足 +0.008R・1時間足 +0.009R・r2 +0.002R・r3 +0.016R／−0.004R）＝指標の組み合わせを変えても費用前の力は無く、足の長さで変わっているのは費用の重さだけ。唯一の候補 `M6-H1-E02-S7P2`（t 2.03）は1万2千通りの中なら偶然で出る範囲。日本時間15〜18時の5分足は費用が一番重い（1回あたり損切り幅の約12%）。**提案＝M6（ロンドン時間×ポンド円×指標の組み合わせ）はここで閉じる**（オーナーの返事待ち）

## 🧪 2026-09-30 夜: S4 前日ロンドンの高値・安値の反発×勝率型の出口（5分足・4通貨）＝差なし → ストップ（1000回超・マイナス）
- オーナー「ロンドン時間で5分足、ポンド円・ポンドドル・ユーロ円・ユーロドルで勝率70%を目指す実験」→ 提案 A〜C →「A案で登録して進めて」。登録＝`PILLAR_PREREG.md`「S4」（37f9aa9・計算より先）。`research/london-books/s4_level_fade_lab.py`（テスト11件）→ `s4-level-fade.md/.json`（手元専用・送らない）
- ✅ **差なし**：1,068件（2022-06〜2026-09-24・BigBoss の実スプレッド）・勝率 **56.7%**［53.7〜59.8］・費用後の平均 **-0.065R**［-0.113〜-0.018］・前半 -0.068／後半 -0.062・偽薬（抜ける向き）-0.038R・勝率 59.9%・p=0.22。費用前でも勝率 59.4%・-0.025R＝**勝率70%は出口の形（利確0.6×損切り）だけでは出ない**（値動きに癖が無ければ 62.5% が上限・実際はそれ以下）。損切り D はスプレッドの 24倍（費用は D の 4.1%）＝費用を薄くしても残らない
- ⏹ **オーナーの決まりでストップ**（1000回以上・費用後の幅がまるごと0より下）＝損益率 −0.0186%［−0.0314〜−0.0059］。✅ **検証済みリストへ追加済み（同夜・オーナー「検証済みリストへ追加してください」）**＝リポジトリ直下に記録 `s4-level-fade.json`（判定と集計だけ・銘柄別の行は無い）を置き、`verified_list.py` の `SOURCES` に1行（5c6ce6a・18d56cf）・`tests/test_s4_record.py`。`verified_list.py` が手元の SYNC_FILES に無かったので足した。`yori-forward.yml` を手動起動して `verified-list.md` を組み立て直した（S4 が「⏹ ストップ」に載る）
- 読むための表（拾い直さない・登録し直さない）：12時台 67%／金曜 63.6%／指標のない日 69%（58件）は小さい区画の揺れ。木曜 48.6%・8時台 52.3%・米英の夏時間がずれる日 46.8%。前向きの区切り（300／1000件）はスクリプトに入っているが、過去の1回で1000回超のストップが出たので**この実験はここで閉じる**（利確・損切り・時刻・水準・見送りの線は変えない）
- 🔄 **逆向き（ロング・ショートを入れ替え）も全部「差なし」**（同夜・オーナーの質問に答えて計算＝読むための表・登録していない・拾い直さない）：逆向きの費用後＝−（登録の費用前）−費用 なので、費用は両側で払う。S4 逆向き（抜けに乗る）勝率 59.9%・−0.012R［−0.061〜+0.035］／L1 −0.87bp／L2 −0.08bp／H8 +0.03bp／**H24 +2.49bp［−1.93〜+7.27］・p=0.12**（通貨別は +7.4〜−6.6 でばらつき・強弱の差で単調でない＝雑音の形）／H120 −1.73bp／L3 −0.061ATR。偽薬 p は「登録 対 逆向き」の比較そのものなので、逆向きが良いかの答えは p（全部 0.05 超）に出ている。H24 の逆向きを追うなら前向きの観察の登録だけ（取引はしない）＝見送りを推奨
- 📌 **「勝率を上げれば残るか」への数字の答え**＝5分足・ロンドン・実スプレッドでは、勝率型の出口にしても57%止まりで期待値はマイナス。ロンドン時間の問い（S1・L1〜L4・S4）はここで全部閉じた＝残るのは前向きの `cs_align` だけ

## 🇬🇧 2026-09-30 夜: ロンドン時間 L1・L2・L4 を MT5 の実際のスプレッドで手元確認＋L3 の結果（手元）
- 登録＝`PILLAR_PREREG.md`「L1・L2」「L4」それぞれの末尾「手元での確かめ」（計算より先に送信）。`research/london-books/confirm_l1_l2_l4.py`（テスト付き・出力は同フォルダの `confirm-l1-l2-l4.md`・GitHub に送らない）。検証済みリストは動かしていない
- ✅ **L3（ClipperM・ドル円5分足）＝差なし**：381件・費用後 +0.031ATR［−0.305〜+0.383］・前半 +0.111／後半 −0.052・偽薬 p=0.81（`research/london-books/l3-result.md`）
- ✅ **L1・L2・L4 は MT5 でもクラウドと同じ「差なし」**（2023-12-14〜2026-09-24）：L1 −0.93bp［−2.21〜+0.31］／L2 −2.13［−3.90〜−0.38・偽薬 p=0.048＞0.025］／H8 −2.81［−5.73〜+0.05］／H24 −5.26［−10.06〜−0.82・p=0.12］／H120 −1.05［−9.43〜+7.52］。費用前はほぼ0〜マイナスで、費用を実際の値にしても「残る」は出ない
- 実際のスプレッドの中央値＝L1 0.93bp・L2 0.94bp・L4 1.11bp（仮の費用は 1.50・1.51・1.11）＝L1・L2 は仮の費用のほうが厳しめ（約0.6bp）、L4 は同じ。ペア別＝ドル円0.7・ユーロドル0.95・ポンドドル0.9・豪ドル円1.5・豪ドル米ドル1.9・ユーロ／ポンド豪ドル（作った）2.8bp
- MT5 に無かったペア＝ユーロ豪ドル・ポンド豪ドル・ユーロポンド（強弱の9ペアのうち2つ・取引10ペアのうち3つ）→ 手持ちのペアから作った（費用は二本の足の合計・登録の追記どおり）。実際のペアだけで数えても同じ結論（H8 −2.70／H24 −5.28／H120 −0.10）
- 読むための表（拾い直さない）：2022-06〜2023-12 でも全部「差なし」。時刻・ペア・持つ時間は変えていない＝**ロンドン時間の「時刻の決まり」の問いはここで閉じる**（前向きの `cs_align` だけ残る）

## 🔎 2026-09-28 夜（続き）: J7 ストップ安のあと・J8 新規上場のあと／📅 の直し（オーナー「両方進めてください」）
- 登録＝`PILLAR_PREREG.md`「J7」「J8」（b3dd3e3・コードより先）＋J8 の「計算の前の補足」（cb81af0・値動きを見る前）→ 手元で1回。`research/_j7_limit_down.py`・`_j8_ipo_after.py`・テスト `_test_j7.py` 4件・`_test_j8.py` 5件。出力の指紋は登録ファイルと一致（J7=1d7b1cd…／J8=d5877eb…）
- 🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
- ✅ **📅 の直し（J6 を受けて・手元のスクリーナー `_jp_screener.py`）**：①注意書きを「空欄は安全ではない」に直した ②前年同期の開示日＋364日の±5日に「📅?」を足した（前の取引日までに分かっている開示だけで作る）。J6 と同じ件数で確かめた（数字は手元だけ＝J-Quants の決算予定・2026-11-21）。確認用＝`research/_j6b_pred_flag_check.py`（判定ではない）。控え＝`research/_jp_screener_bak_2026-09-28.py`
- 柱探しの現状：日本の制度もの（J5・J7・J8）と J6・Q14 H1 の結果は手元だけ（J-Quants のデータ）。次は**このサイトの記録が溜まるのを待つ**段階（政治 HIGH・YouTube・信用残）。新しい候補は `research/` の探索メモを grep してから

## 🔎 2026-09-28 夜: 次の柱の候補探し → J5（業績予想の修正のあと）・J6（📅の見落とし率）を登録して手元で1回（オーナー「次の柱候補を探して」「1と4を登録して進めて」）
- 候補探し：本からの持ち込み・合図の組み合わせは区切り済み→「日本特有の制度・慣行」と「このサイトの記録」から4つ（①業績予想の修正のあとの数週間 ②ストップ安のあと ③新規上場のあと ④📅の見落とし率）。⚠️ **ストップ高の翌日・上方修正の翌日は 7/27 に探索済み**（`research/_jp_open_gap_findings.md`＝翌日には何も残らない）なので候補から外した。**②③は未登録のまま**
- 登録＝`PILLAR_PREREG.md`「J5」「J6」（68a9fd2・コードより先）→ 手元で1回（J-Quants のデータが手元にしか無い）。`research/_j5_revision_drift.py`・`_j6_earncal_recall.py`・テスト `_test_j5.py` 6件・`_test_j6.py` 5件。出力の指紋は登録ファイルと一致
- 🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）

## 🆕 2026-09-28 夜: 失敗の巡回役（routine `failure-mail-patrol`）を新設（オーナー依頼「1日1回 Gmail を巡回して失敗メールを確認」）
- 毎朝 08:57 JST・毎回新しいセッション（`trig_01BYipEtVEsakf4bSFMe5sEc`）。手順書＝`drafts/FAILURE_PATROL_GUIDE.md`。まず `python failure_patrol.py`（直近26時間の失敗した実行の一覧）→ 1件ずつ「✅解決済み／🔄一時的／🔧直した（PR）／🙋オーナーの対応が必要」に分けて報告。報告は routine の最後の要約＝通知（スマホ＋メール）
- 🚨 **試運転（10:43）で判明：定時のセッションには Gmail の道具も GitHub の道具（mcp__github__*）も入らない**（`create_trigger` の connectors もこの組織では不可）。一方 `api.github.com` は curl で認証つきで読み書きできる（プロキシが付ける・上限15000/時）→ 道具に頼らない `failure_patrol.py` を作って手順を書き直した。失敗メールは GitHub の失敗した実行から出るので、GitHub から集めれば同じものが拾える
- 🚨 **試運転2回目（11:05）も失敗＝リポジトリが付いていなかった**（`api.github.com` でこのリポジトリだけ 403「このセッションには許可されていない」）。`create_trigger` にはリポジトリもコネクタも付ける項目が無い＝**claude.ai のルーティン編集画面で付ける**（entry-daily-auto も作成の4時間後に画面で付けた形跡＝セッションに sources あり）。同日オーナーが画面でリポジトリ（invest-ai-info/marketwatch-ai）と Gmail を付け、モデルを Sonnet 5 に＝手順書を「Gmail があれば突き合わせる（ほかのリポジトリの失敗はメールの件名で報告だけ）」に更新
- **ログ本体は読まない**（保管先 `productionresultssa5.blob.core.windows.net` はこの環境の通信設定で 403）。オーナー判断（同日）「ログを読まなくても原因がわかって直せればよい」＝通信設定は変えない。原因は失敗した段階の名前＋手元で再現。鍵が要る段階（メール送信・Gemini など）は再現できない＝そのあと成功したかで判断し、続くなら手で動かすセッションの候補として報告
- ⚠️ ほかのリポジトリ（ai-tsukaikata・jp-momentum-research）はこの環境から読めない（403）＝巡回の対象外。ai-tsukaikata の Freshness Check が 9/21・9/28 に失敗メールを出している
- 見張り番（Automation Health Watch）は**異常があるとわざと失敗で終わる**作り。9/15 から毎日の失敗メールは §④（ゲートのファイルの変更＝26時間鳴る）。9/28 分の7件は `failure_patrol.py` で**すべてマージ済みの PR 経由**（#87・#90・#100・#102・#104・#105・#108）と確認

## ✅ 2026-09-28 18:30 定時確認（日本株ランキングを routine の push に相乗り＝PR #53 の効き目）
- ① push 起動：9/26 は 07:11（SNS朝）・17:50（ニュース台帳）・19:12（SNS晩）の3回／9/27（日）は 17:50 の1回（SNS の push が無い日）／9/28 は 07:10・17:51（19:1x はこれから）。すべて成功
- ② 9/28 は **17:51 のニュース台帳の push で起動 → 17:53 に asof=2026-09-28 で更新＝1回目で成功**（朝 07:10 の回は寄り付き前なので 9/25 のまま＝正しい）。③ index の rk-asof・hot-assets の「前日比（…終値）」とも 2026-09-28
- ④ 「⏸ 大引け前後の未確定の値」の行はどの回にも出ていない
- ⑤ automation-health（9/28 14:39）の §⑭「routine の push→日本株ランキング」は緑（直近 7.5h 前）。赤は §④ だけ＝ゲートファイルの変更7件（私の exit_lab_verify ⑧・新しい柱／クセ診断／組み合わせの相性ラボ等の SYNC禁忌の追加と点検の追加）＝どれも Claude セッションの説明つきの変更で、26時間の窓を抜ければ消える
- ✅ 別件（同日夜に原因特定・修正）：**信用残（jp-margin.json）の取得が 9/28 17:53 の回で失敗**＝JPX が 9/25 公表分から Excel を `.xls`（mtdailyk2026092400.xls）→ `.xlsx`（20260925_mtdaily.xlsx）に変えた。列の並びは同じ。`build_jp_margin.py` のリンク探しが `.xls` 決め打ち＋ワークフローに `.xlsx` を読む openpyxl が無かった。→ 両形式を受けて `.xlsx` 優先・openpyxl 追加・英字入りコード（278A 等・約12銘柄）も数える・行0件なら上書きしない。**見張り番 §⑫ に信用残の鮮度を追加**（確定最終営業日から3営業日以上遅れで🟡＝non-fatal で緑のまま止まる死角）。テスト `tests/test_jp_margin.py`。同じ日の「Yori Lab (manual)」失敗メール＝15:06 の1回目が yfinance 未導入で落ちたもの（別セッションの PR #112 で 15:23 に修正済み・2〜5回目は成功）

## 🔧 2026-09-28 午後: 観察中のメールが1通も出ない不具合を修正（月曜の定時確認）
- 確認：4H の実行ログで観察中の候補2本は読み込まれていた（`👀 観察中の候補のメール: ON — 2 件`）。しかし watch_hit 0件・Gmail「観察中」0通
- 原因：観察中の候補の照合が**勢いの絞り込み（モメンタムフィルタ）の後ろ**にあった。候補は2本とも逆張りの買いで、8/28〜9/28 の4Hで当てはまった94件が**全部**勢いの絞り込みで止まっていた＝構造的に0通（9/26 の実装の誤り）
- 修正：`watch_can_override`＝勢いの絞り込み**だけ**で止まったときに限り観察中の候補を照合し、当てはまれば「👀観察中（未確定）」で送る（本文に「勢いの絞り込みでは止まる合図」と明記）。ほかの絞り込み・昇格した仮説の配信は不変。記録の momentum_filter.passed は False のまま（集計を混ぜない）
- 見込み：過去30日に当てはめると 76通＝約2.5通/日（多い日8通）。9/26 に決めた約2通/日とほぼ同じ

## 🇬🇧 2026-09-30 夕: L4 ロンドン時間に入って長めに持つ＝3つとも「差なし」（オーナー「そしたらテストをしてください」）
- 事前登録＝`PILLAR_PREREG.md`「L4」（6c74474f＋追記 cbb87c1a・計算より先）→ `london_hold_lab.py`・`tests/test_london_hold_lab.py`（サイトの `calc_currency_strength` と強弱が同じ数字になることを作り物の値段で突き合わせ）・`london-hold-lab.yml`（#127）→ 手動で1回（17:39 JST・指紋一致）
- ロンドン 08:00 にサイトの通貨の強弱でいちばん強い通貨を買い、いちばん弱い通貨を売る（10ペア・スワップは入れない）
  - **H8（8時間）**：720回・費用後 −2.52bp（幅 −5.45〜+0.43）・費用前 −1.20・p=0.42＝差なし
  - **H24（1日）**：718回・−4.37bp（−9.08〜+0.21）・費用前 −3.05・p=0.19＝差なし
  - **H120（5日）**：714回・−0.25bp（−8.36〜+7.74）・費用前 +1.07・前半 +2.70／後半 −3.20・p=0.84＝差なし
- 1000回未満＝検証済みリストには載らない。登録どおり強弱の期間・持つ時間・入る時刻を変えて試さない。読むための表（5日の豪ドル円 +14.6・ポンド豪ドル +18.1 など）から拾い直さない
- **まとめ：ロンドン時間の「時刻の決まり」はここまで全部差なし**（S1・15分足の時間帯・L1・L2・L4）。時間帯そのものに優位は無く、向きの情報は別のところから要る。残る＝L3（手元・MT5）と `cs_align`（前向き・10月中旬）

## 🇬🇧 2026-09-30 夕: L1・L2 ロンドン時間のドルの流れ＝両方「差なし」→ 検証済みリストへ（オーナー「進めてください」）
- 事前登録＝`PILLAR_PREREG.md`「L1・L2」（abf15d97・計算より先）→ `london_lab.py`・`tests/test_london_lab.py`・`london-lab.yml`（#125）→ 手動で1回（17:22 JST・指紋一致）。Yahoo 1時間足 2023-12〜2026-09・S1 と同じ費用（1回約1.5ベーシスポイント）
- **L1 ロンドンの朝（現地 08→12時）ユーロドル・ポンドドル売り**：1,441回・費用後 −1.46bp（幅 −2.79〜−0.20）・前半 −2.57／後半 −0.36・偽薬 p=0.95＝**差なし**。費用前 +0.03＝**自国の時間の通貨安は、この2年は見えない**（損は費用だけ）
- **L2 16時の値決めの前（現地 12→16時）ドル買い**：2,890回・費用後 −2.68bp（−4.39〜−0.99）・前半 −1.54／後半 −3.80・p=0.057＝**差なし**。費用前 −1.05＝論文と逆向きに少しドル安。値決めのあと（16→20時ドル売り・読むだけ）も費用前 −0.71＝**Wの形はこの2年は見えない**
- オーナーの決まり（1000回以上でプラスと言い切れない）で **L1・L2 とも `verified-list.md` に自動で載った**。登録どおり時刻・ペア・時間を変えて試さない＝「ロンドン時間の癖」の問いは閉じた。読むための表（月末 −7.60・夏時間のずれる日 +2.87 など）から拾い直さない
- ロンドン時間まわりで残るもの＝L3（Hiro の規則・手元の MT5 で登録済み・結果待ち）と `cs_align`（通貨の強弱・前向き・10月中旬に最初の区切り）。**短く持つ取引は、ブレイク（S1）・15分足の時間帯・L1・L2 のどれも費用に負けている**

## 🇬🇧 2026-09-30: ロンドン時間の本の下調べ（オーナー「ロンドン時間に限定して取引をしたいので、ロンドン取引に特化した書籍をリサーチして分析」）
- 国会図書館（紹介文・目次＝JPRO）＋ウェブ検索（Kindle・英語）＋論文の要旨。本文は読んでいない。報告はチャットで渡した（リポジトリには入れていない）
- 本は3種類：①欧州時間に欧州通貨をファンダで中長期（松崎美子 2015・2017・2023＝いちばんまとまったロンドン本。「強い通貨を買い弱い通貨を売る」）②ロンドンの始まりのブレイク・時間帯のルーティン（Kindle の momo style・FX解体新書、英語の Kruger、及川『ガチ速FX』、Hiro『どシンプルFX』のタイムゾーン戦略）③体験記（柳基善）
- **②の中心「東京の値幅をロンドンの始まりで抜けた向きに乗る」は S1 で差なし（数え済み）**。だましの逆張りも S1 の裏返しで見込み薄＝登録しない。①の通貨の強弱は `cs_align` で前向き登録済み
- 研究で確かめられた癖＝ⓐ通貨は自国の取引時間に安い（Ranaldo 2009・Breedon & Ranaldo 2013＝欧州時間はユーロ・ポンド安）ⓑロンドン16時フィックスの前ドル高・後ドル安（Krohn, Mueller & Whelan 2024 JF・Evans 2018）。**未登録の候補＝L1（ⓐ）・L2（ⓑ）**。価格データはまだ見ていない＝登録するなら結果を見る前に `PILLAR_PREREG.md` へ。月末フィックス（Melvin & Prins 2015）は月1回で1000回まで長すぎ＝読むだけ
- ✅ 手元で規則を確認済み（同日・試し読みと公開情報だけ・値動きは見ていない）→ 手元の `research/london-books/REPORT.md`。**momo style 本編＝全部分かった（ユーロ円5分足・日本時間9〜15時の箱・15〜20時に抜けた向き・損切り15pips固定・利確＝箱の幅・20時に手じまい）が S1 の出口違い＝登録しない**。補足版は手じまいが非公開のインジケーター／FX解体新書は一般論のみ／Kruger は規則の本体が試し読みの外（S1 と同系統）。**S1 と違う形は Hiro の ClipperM だけ**（ドル円1時間足・終値＞移動平均6＞24＞120・ロンドンの始まり・8時間持つ・ATR の損切り）。同日オーナーが本を購入し、規則のまとめで確定＝**ロンドン時間8時（日本時間 夏16時・冬17時）に1回判定・損切り＝ATR(14)×5 の逆指値（開く直前の足で計算）・8時間で成り行き決済・利確なし**。移動平均＝**単純平均（SMA）6・24・120**・判定＝開く直前の1時間足（夏15時・冬16時の足）の終値と並び→次の足の始値で入り、8本目の終値で出る＝**規則は全部確定**。→ 🧪 **L3 として登録（`PILLAR_PREREG.md`・GitHub 687ea8c・夏時間は Europe/London）→ 1回だけ数えた＝差なし**（出版後のドル円 2022-06〜2026-09・381回・費用後の平均 +0.031 ATR・95%の幅 −0.305〜+0.383・前半 +0.111／後半 −0.052・向きだけコインとの比較 p＝0.81）。**本数・時刻・倍率は変えない＝ロンドン時間の本の手法の問いは閉じた**（L1・L2・L4 は別の問い＝同日夕に別のセッションで数えて差なし）。手元の `research/london-books/l3-result.md`・`l3_clipper_lab.py`（試験9本）
- 🔎 **システムトレードの下調べ**（同日・オーナー依頼・Web のみ・値動きは見ていない）→ 手元の `research/system-trading/REPORT.md`。**文献と手元の結果はほぼ一致**（1銘柄の日足テクニカルは公表後・費用後に残らない／プロの成績は多市場×量をそろえる×遅い合図から／CFM 2026 査読前＝2009年以降トレンドは株価指数と為替でほぼ消えた＝うちの18銘柄の側）。日本の定番 S式（乖離の逆張り）は第三者の作り直しで直近5年 年3.91%＝登録し直さない。**未登録の候補**＝①**銘柄別信用残が 2026-09-25 から日次**。🚨 **JPX のサイトの規約（2026-07-29 更新）は許諾なしの二次利用・再配信を用途を問わず禁止＝JPX の PDF を自動で集めるのはやめた**。正規の道＝**J-Quants の Standard プラン（月3,300円・いまは Light 1,650円）の `/markets/margin-interest`**（全銘柄・過去10年は週次・9/25から日次。Light では 403 を確認）→ プラン変更はオーナー判断 ②株主優待×空売りできない銘柄（Mochido-Nose 2015 の後の期間で1回）＝**有報の「株主に対する特典」から集める `build_yutai_edinet.py`＋`yutai-edinet.yml`（1日3回・2020年からの有報・出力 `yutai-edinet/`＝GitHub 側生成・a74f2f9）を開始**。**J9 として登録済み**（`PILLAR_PREREG.md` 6efa289＋補足 3e89f1f・数える＝手元 `research/_j9_yutai.py`＝集め終わる前は数えない・先に `--shape`）。有報あつめの初回 collect は 18:20 JST 開始 ③指数先物の時刻の偏り（低）。**試行台帳を作った**＝手元 `research/trial_ledger.json`＋`research/_trial_ledger.py`（`mw evolve` でも表示・6efa289）。問い97・変種は重なりを除いて約6.5万。**5分足 49,155／4.3年＝上限約30を大幅超過**（腕が無くても年率シャープ比≈2.0 が偶然出る）・J-Quants 124／4.9年＝上限約42超過＝期間内の合格は信じず前向きだけ。オーナー専用ノート（スマホ版 Artifact 版3）に 9/30 の分を反映済み
- 🗄 **信用残は「貯めるだけ・登録はしない」（2026-09-30 オーナー「蓄積だけしておいてください。必要な時に登録します。JQは進めておいてください」）**：手元の `_jp_jquants_margin_lake.py`（テスト `_test_jq_margin_lake.py` 6本）＋ Windows タスク **MarketWatch_JQ_Margin（毎朝 05:47）**。J-Quants の信用残（銘柄ごと・9/25から日次・それより前は週次）・日々公表銘柄の信用残・空売り残高の報告・業種別の空売り比率を `_jq_margin_lake/` に古い順で貯める（Standard の提供期間は10年前までの繰り上がり＝手元に貯めれば期間外・プランを戻した後も残る）。**いまはライト＝403 で1回試して終わるだけ。プランの変更はオーナーが行う**（支払い・ログイン）。見張り＝`_jp_health_check.py` の `check_margin_lake`（ライトの間は待機中の表示のみ）。⚠️ J-Quants のデータは公開の GitHub・サイトに載せない。**信用残の問いの登録はオーナーの指示があるまでしない**

## 🔁 2026-09-28 夕: J4F 寄り付きの前向き＋検証済みリスト（オーナー「前向きに数える仕組みを作って進めてください。検証結果が1000回を超えて期待値がプラスにならないようだったら検証はストップして検証済みリストに追加していってください」）
- 事前登録＝`PILLAR_PREREG.md`「J4F」（コードより先にコミット）。**2026-09-29 以降の取引だけ**。4つ（すべて買い・費用後）＝F1 上位20を寄り→9:15／F2 窓+3％以上を寄り→9:15／F3 9:15 に急騰を 9:15→大引け（追いかけ買い）／F4 前日+5％以上かつ急騰を 9:15→大引け（入らない方がいい条件の確認）
- 判定＝**1000回に届いた日に1回だけ**。「プラス」＝費用後の平均の95％の幅がまるごと0より上（オーナーの「期待値がプラス」をこう読んだ。平均がプラスでも幅が0をまたげばストップ＝報告で確認をお願いした）。ストップは数えるのをやめ、`verified-list.md` に自動で載る
- `yori_forward.py`（yori_lab.load_all をそのまま使う）・`verified_list.py`（`SOURCES` に前向きの記録を足していく）・`yori-forward.yml`（平日 08:17＋19:43 保険・その日より前の日だけ）・テスト7本。1日は一度数えたら固定・5分足の取れ方95％未満の日は次回にやり直し・値段を取れない銘柄が2％超の実行は失敗させる
- 見込み：F1 約2〜3か月／F3 約2年／F2 約4〜5年／F4 約6年で1000回。automation-health に登録（96時間）

## 📊 2026-09-28 午後: J4 出来高急増銘柄の寄り付き（オーナー「寄り付きから何分ぐらいで手仕舞ったらいいのか。どんな条件だと急騰しやすいのか。どんな条件だと入らない方がいいのか」）
- きっかけ＝オーナーが楽天証券の出来高急増の画面（9/25 の上位10銘柄の 9/28 の5分足）を見せた。10銘柄は 9/25 のサイトの人気急上昇とほぼ同じ顔ぶれ＝「前の日の出来高急増銘柄の、次の日の寄り付き」として事前登録（`PILLAR_PREREG.md`「J4」）
- `yori_lab.py`・`tests/test_yori_lab.py`・`yori-lab.yml`（手動のみ）。判定4つ＝P1 寄り天／P2 手仕舞いの時刻（前半で選び後半で確かめる）／P3 窓+3％で急騰しやすいか／P4 上ヒゲの長い急騰はさらに下げるか。条件ごとの表は読むための表（新しい決まりを作らない）
- ⚠️ 5分足は直近約60日だけ＝1つの局面。出力に銘柄名は出さない
- 🔧 **データの直し（同日夕）**：最初の実行は yfinance の入れ忘れで落ち（#112）、2回目は上位が1日約6件・月曜に偏った。`--diag`（#113・#114）で原因＝**Yahoo の5分足は火〜金の多くの日で 9:00 の足を値の無い行で返す**（時刻のずれではない）。寄り＝日足の始値にして捨てないよう直した（#115・事前登録に「見たあとの直し」と追記。決まりは不変）。上ヒゲと最初の15分の出来高は 9:00 の足がある日だけ
- ✅ **結果（15:48 JST 版・60営業日 6/30〜9/28・上位 1,190件／対照 22,639件）**
  - P1 寄り天：急騰を 9:15→大引け 平均 −0.48％（幅 −1.28〜+0.33・108件・前半 −0.84／後半 +0.05）＝**見えない**
  - P2 手仕舞いの時刻：前半で選んだ最善＝9:15（すぐ手仕舞う）→後半 費用後 −0.04％（幅 −0.23〜+0.16）＝**見えない**。前半は全時刻が費用後マイナスで 10:00〜11:30 が底（約 −0.35％）＝寄りで飛びつくこと自体に平均の優位なし
  - P3 窓+3％以上で急騰しやすい：急騰になる割合の差 +14.2ポイント（幅 +0.19〜+29.0・53件・前半 +17.5／後半 +7.9）＝**兆し**。ただし幅の下限はぎりぎり・急落になる割合も 15.1％と高い＝「上がりやすい」より「大きく動きやすい」。窓+3％で急騰したあとの値動きは12件で数えられない
  - P4 上ヒゲの長い急騰：該当0件（急騰で上げ幅の半分を戻すには最初の15分で+4％以上の高値が要る）＝**判定できず**
  - 読むための表（決まりにしない）：9:15 に急騰・急落のどちらでも 10:00 まで下げやすい／前の日に+5％以上上げて寄りで急騰 → 大引けまで −1.5％（41件）／窓が大きい・前の日の値動きが大きい・出来高3倍以上は急騰も急落も増える＝動きやすさの印
  - ⚠️ 9/28 の分は 15:45 に計算＝大引けが20分遅れの値の可能性（上位の約1.7％）。新しい決まりにするなら新しい登録として前向きに数える（5分足は60日しか取れない＝日ごとの集計を積み上げる仕組みが要る）

## 📘 2026-09-27〜28: FX本100冊の下調べ → 候補4つを数えて区切り（オーナー「2と3を進めてください」）
- 手元の非公開 `research/fx-books/`（入口＝`analysis.md`・`recommend.md`）。国会図書館＋版元ドットコムから新しい順に100冊（2020〜2026年）・公開情報だけで要約・422手法を名札付け
- **1位 通貨の強弱とシグナルの向き**＝結果が公開ページ（CS-5 表）で見えていたので**前向きだけ**で登録（照合キー `cs_align`・トラッカー `cs_aligned`／`cs_against`・2026-09-28 以降の発火だけ・最初の区切りは10月中旬ごろ）。固定オラクルの拡張はオーナーが許可を足して実施
- **2位 C1 直前の足の形（ピンバー・包み足）**＝差なし（834件・超過勝率 −1.4ポイント）。**3位 キリ番**＝別セッションの S3 と重なるので登録せず（S3＝差なし）
- ✅ **C2 三尊・逆三尊**：100冊の公開情報に形の数字が無かったので、Osler & Chang (1995) ニューヨーク連銀 SR4 の定義（教科書7冊のまとめ・為替用）をそのまま使用。`PILLAR_PREREG.md`「C2」（92e39eb・コードより先）→ `pattern_lab.py`・`tests/test_pattern_lab.py`・`pattern-lab.yml`（e338e4a）→ 手動で1回（指紋 dc19687f…一致）。**505件・費用後 −0.036R・偽薬との差 −0.019・p=0.71・前半 +0.097／後半 −0.127＝差なし**。読むための表の「逆三尊の買い +0.145R」は拾い直さない
- 🔚 **本からの持ち込みはここで区切り**＝トレンドライン・週明けの窓・月末などは登録しない。次は通貨の強弱の前向きの結果を待つ

## 🧠 2026-09-27 夜: 読者向け「投資のクセ診断」を公開（オーナー「投資の癖診断で進めてください」）
- ✅ **公開**：`guide-kuse-check.html`（計算ツール欄・17問・答えは端末内だけ・広告なし＝`inject_ads.py` の DENY_EXACT に登録）。法務チェック（compliance-reviewer）＝**白**（黒0・要協議0・軽微6件→すべて修正：対策の例をスタイル別に／スタイルごとの項目数を出さない／Barber & Odean は「費用を引いたあと・上位20％・30年前」／Grinblatt & Keloharju は「刺激＝スピード違反の回数」／タイトルは「6問は全国調査と同じ」／アクセス解析の断り）。テスト＝`tests/test_kuse_check.py`（node で判定の決まりも計算）
- 引用の決まり＝J-FLEC 統計表（参考3）「出典・データ名を明記すれば商用・非商用を問わず断りなく転載可」を原典で確認。弁護士相談アジェンダ候補④（有料化・アフィリエイトと同じページに置く場合）＝現状は白
- 実際の取引記録を読む版の公開は**オーナー判断でやめた**（`style_diagnosis.py` はオーナー専用のまま）。代わりに**質問だけの診断**の案を `drafts/KUSE_CHECK_PLAN.md` に書いた
- 差別化の柱＝①J-FLEC 金融リテラシー調査2025（3万人）と同じ文言の4問で「全国の何%と同じか」②自己評価でなく行動を測る課題 ③費用の現実 ④質問ごとの出典。結果は「タイプ」でなく「つまずきやすさ」。広告なし・答えはブラウザの外へ出さない
- 出典で方針を1つ変えた：自信過剰は「当たる幅クイズ」ではなく「平均より上と思うか・自信と点数のずれ」で測る（Glaser & Weber 2007＝前者は取引量と無関係）
- ⏭ オーナーが案と名前（おすすめ「投資のクセ診断」）を決める → 文言を原典から写す → 1ページで作る → compliance-reviewer → 公開

## 📚 2026-09-27 夜: FX スキャルピング本の整理 → S1 時間帯の箱の抜け（登録→1回だけ数えた＝差なし）

- オーナー依頼＝スキャルピング本を新しい順に集め、公開情報から要約し「費用を引いて確かめられる形」に。手元の非公開 `research/fx-scalping-books/`（入口＝`REPORT.md`）。紙22冊（国会図書館）＋Kindle だけ13冊。クラウドの一覧（主題17・一部12）は手元に無く作り直した
- 費用の要点：損切り2pipsの1分足の手法は、公式スプレッド（ドル円0.2銭）でも1回0.15R＝15分足の実測の中央値0.118Rより重い
- オーナー「登録して先に数えてください」（J1b・⑤より先）→ `PILLAR_PREREG.md`「S1」を先にコミット（faa6e70）→ `box_lab.py`・`tests/test_box_lab.py`・`box-lab.yml`（83a9b5e）→ 手動で1回（run 36317941042・指紋一致）
- **結果＝両方「差なし」**：ロンドン 4,400件 平均 −0.034R（幅 −0.062〜−0.006）・偽薬 −0.044・p=0.31／NY 3,199件 −0.031R（−0.054〜−0.007）・偽薬 −0.027・p=0.61。費用前はほぼ0（+0.008／−0.004）＝抜けた向きに情報は無く、損は費用から。登録どおり**箱の時刻・幅・出口を変えて試さない＝この問いは閉じた**（ペア別などの読むための表から拾い直さない）
- 残りの候補（指標発表のあとの向き・キリの良い値）は未登録のまま。区切りの決定どおり次は J1b と⑤
- ✅ 15分足の時間帯の実測の追試（事前登録どおり1回・手元）＝重ならない新しい窓 7/19〜9/25・10,315回：**費用の中央値 0.125R・全時間帯で費用後マイナス（−0.23〜−0.31R）を再現**／「ロンドン＞閑散」は再現せず（+0.074R・幅 −0.006〜+0.155＝不合格）。⚠️ Yahoo の「60日」は実際は約80日返る＝前回の最後の足＋48時間より後だけを使った（前回分は `research/_fx15m_prices_2026-07-19.json` に改名して保存）
- ✅ **J1b（大量保有の届出の中身）を1回実行**（届出の中身 8,553/8,555 は 19:10 に集め終わっていた→ `pillar-lab-jp.yml` part=j1b・21:34・指紋一致）：**物言う +0.0208［−0.021〜+0.063］・潜在株あり −0.0138［−0.055〜+0.027］＝どちらも「見えない」**。全体もその銘柄のふだんを引くと −0.015（幅0をまたぐ）＝J1 の −0.045 の大半は届出ではなく小さい株のもともとの負け。純投資・その他の読むための表から拾い直さない
- ✅ ⑤（時系列モメンタム・キャリー）は手元で完了済みだった（Q49 棄却・Q50 検出力不足・Q53 候補0）。前向き Q51/Q52 は **9/30 の月末から・月初に `python research/_q51_forward.py`**
- ✅ **Q29（決算後10日の値動き・日本株）の1回だけの再実行**（手元）。結果を見る前にブロックの数を数えて登録簿に記録してから実行。🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
- ✅ **S2「重要な発表のあと、動いた向きに乗るか逆らうか」（B2 の続き）を登録→1回だけ数えた＝差なし**。オーナー「登録してください」→ `PILLAR_PREREG.md`「S2」（67eecc9・コードより先）→ `event_dir_lab.py`・`tests/test_event_dir_lab.py`・`event-dir-lab.yml`（a0aa99e＝C1 のセッションと一緒に送信）→ 手動で1回（run 36325107769・指紋一致）。791件・発表日87日：乗る 費用後 −0.123R（幅 −0.238〜−0.006）・逆らう −0.012R（−0.128〜+0.108・後半マイナス）・偽薬との比較 p=0.10（基準0.025）。読むための表の「FOMC だけ乗るが +0.069」は拾い直さない。**スキャルピング本の「指標発表の直後」の問いは閉じた**。本の候補の残りは「キリの良い値」だけ（未登録）
- ✅ **S3「キリの良い値（00・50）に初めて触れたあと、抜けるか跳ね返るか」を登録→1回だけ数えた＝差なし**（9/28 未明）。オーナー「キリの良い登録はもう作ってください」→ `PILLAR_PREREG.md`「S3」（08895cb・コードより先）→ `round_lab.py`・`tests/test_round_lab.py`・`round-lab.yml`（999b658）→ 手動で1回（run 36355434084・指紋一致）。キリの良い値 4,933件・比べる値（23・73）4,873件：抜け −0.059R 対 −0.066R（差 +0.007・p=0.63）・跳ね返り −0.076R 対 −0.075R（差 −0.002・p=0.96）。費用前はほぼ0。読むための表の「ドル円の抜け +0.033」は拾い直さない。**スキャルピング本の候補（S1・S2・S3）はすべて差なしで数え終わった**。背景＝Osler (2002)（別セッションが原典で確認）は効果が数時間以内＝1時間足で触れた足のあとから入る今回の形では測れない部分があることを限界として記録（`research/fx-scalping-books/REPORT.md` §10）

## 🩺 2026-09-27 夜: 投資スタイル診断（オーナー「自分にどんなスタイルが合っているか判断できるテストを」）
- オーナーが MT4 の口座履歴（2024-11〜2026-09・615回）を渡した。**名前・口座番号入り＝GitHub に入れない**（クラウドの一時領域でだけ集計）。手元では `research/` へ移す
- 集計の中身（金額など）は**公開リポジトリに書かない**＝オーナーへはチャットで報告済み・手元の `research/style-diagnosis/` に残す。要点だけ：半日〜数日の保有と夜の入りがプラス、短い保有はマイナス。ただし金銀の上げ相場の追い風と大勝ち頼みを割り引く必要あり
- 規律の候補（負けた直後・1日の回数・時間帯）は **オーナー判断で採らない**（「いろんな環境で取引していて同じ環境ではないので参考にならない」）→ **診断ツールだけ**作った
- `style_diagnosis.py`＝保有時間ごとに費用込み・ATR で割った物差し＋**環境（値動きの大きさ3区分・200日線に沿う/逆らう）と前半後半のどれでもプラスか**まで見て判定（オーナーの「環境が違う」への答え）。値段は Yahoo＝**手元で実行**（クラウドは Yahoo 不可＝`--no-market` だと環境は未確認・◯は出ない）。自己申告は `--init-profile` で作る質問ファイル（判定には使わず食い違いだけ見せる）
- クラウドでの版（環境なし）の判定：スキャルピング ▽・デイトレ ▽・スイング △・長め ？。⏭ 手元で環境つきの版を出す

## 📈 2026-09-27 夜: トレンド系の一覧と「見方の比べ比べ」（オーナー「トレンド系をリサーチして揃えて」「その形で進めてください」）
- `TREND_INDICATORS.md`（PR #99）＝相場理論（ダウ理論・エリオット波動など）／移動平均の仲間／日本生まれ（一目均衡表・平均足など）／ブレイクアウト／強さ／出口／時系列モメンタム。機械化の可否・使用状況・論文の裏付け付き
- 第1段＝**9つの見方（T1〜T9）を偽薬と比べる**（`PILLAR_PREREG.md`「トレンドの見方の比べ比べ」・`trend_lab.py`・`trend-lab.yml` 手動）。月末の向き→次の月末まで・偽薬＝同じ銘柄で向きの札を入れ替え・前半2015年まで／後半2016年から・9つなので p＜0.05÷9。エリオット波動は主観が大きく今回は外した
- **結果（9/27 18:11・`trend-lab.md`）＝9つとも「偽薬と差なし」**（18銘柄・2006年〜・月ごと・約4,100か月×銘柄）。一番近かったのは **T2 200日線**＝+0.067［+0.000〜+0.134］・前半 +0.074／後半 +0.062・偽薬 p=0.022（ふつうの5%なら通るが、9つ試した分の厳しい基準 0.0056 に届かず）。T4 一目 +0.065・T6 スーパートレンド p=0.042 も幅が0をまたぐ。T3 ダウ理論 +0.006・T8 平均足 −0.030 はほぼ0以下。資産別では**株価指数は「いつも買い」+0.181 がどの見方より上**（トレンドで売りに回ると損）・**為替はどれもほぼ0**・商品はスーパートレンド／一目／GMMA が +0.11〜+0.14（いつも買い +0.075）。見方どうしの向きの一致率が高い（一目・GMMA・移動平均は 99〜100%）＝多くは同じものを見ている
- 🆕 **組み合わせの相性ラボ（オーナー「どのオシレーターとどのトレンドが相性がいいか」「出口と3つを組み合わせてどれが一番か」）**＝トレンド10（なし＋T1〜T9）×オシレーター6（RSI14の戻り・2日RSI・ストキャス・ボリンジャー下限・CCI・ウィリアムズ%R）×出口6（いまの方式・利確伸ばし・損切り広げ・5本目・5本線越え・追いかける損切り）＝360通り。前半で上位3つ→後半で1回だけ確かめる（`PILLAR_PREREG.md`「組み合わせの相性ラボ」・`combo_lab.py`・`combo-lab.yml` 手動）
- **相性ラボの結果（9/27 18:21・`combo-lab.md`）＝前半の上位3つとも後半で「確かめで消えた」**（合図45,865件）。①スーパートレンド×CCI×追いかける損切り＝前半 +0.234R→後半 +0.006R ②200日線×CCI×追いかける損切り＝+0.224→+0.058 ③**一目均衡表×ボリンジャー下限×追いかける損切り＝+0.195→+0.259（315件・幅 −0.035〜+0.553・偽薬 p=0.069）＝向きは残ったが基準（0.0167）に届かず**。前半の上位10は後半でほぼ0〜マイナス（典型的な「選んだものが後で平凡に戻る」）。前半の上位は**追いかける損切り（X6）がほとんど**＝2006〜2015年の相場に合っていただけ。いまのエンジンに近い 移動平均×ボリンジャー下限×いまの方式＝前半 −0.020／後半 −0.016。表の小さい件数のマス（ADX×RSI +1.3 など）は当てにならない
- ~~⏭ 第2段＝トレンドの見方を RSI などと組み合わせる検証~~ → 相性ラボで実施済み（上）
- 🆕 **オーナー決定「両方進めてください」（9/27 夜）**：①**③の一目×ボリンジャー下限×追いかける損切りを「前向きの観察」に登録**＝入る日が **2026-09-28 以降**・入ってから60本すぎた取引だけ・区切り 50/100/150件で「幅が0より上 かつ 偽薬 p＜0.05」が2回続けば「前向きでも残った」（`PILLAR_PREREG.md`「前向きの観察」・`combo_forward.py`・**`combo-forward.yml` 毎月3日 10:47 JST＋4日 保険＝定期実行を1本追加（オーナー承認済み）**・`check_automation_health.py` 登録済み・出力 `combo-forward.*` は SYNC禁忌）。⚠️ 年に約30件＝最初の区切りは早くて2028年秋・「残った」は早くて2030年＝**すぐ成績を上げる手段ではない**。②**合図の組み合わせ探しはここで区切る**（`PILLAR_PREREG.md`「合図の組み合わせ探しの区切り」）＝力は **J1b（大量保有の届出の中身）と ⑤（モメンタム・キャリー・手元）** へ。再開するなら日付と理由を付けた新しい登録から

## ✅ 2026-09-27 13:30 定時確認（出口の相性の回・初回／9/26 登録8本）
- ① exit-lab.yml の定時（実際は 07:13 JST）成功。exit-lab.json の asof 9/27・資産クラス4つ・「目立つ」7マス（安全側の数字のまま）。物差しの文は新しい「平均0.2」
- ② **研究日誌 #111（出口の相性ラボ第1回・日足の −2σタッチの買い）公開**。手元で exit_lab_verify 38/38 緑・signal_lab_verify 緑・やさしい日本語0件。使った exit-lab は 9/26（安全側）。悪い組（シャンデリア損切り −0.24）と参考の良い側（利確を置かない +0.21・旗なし）の両方・偶然／前向きの断り・FX（−0.55）など資産クラスの違いあり・「合う／おすすめ」なし。⚠️ **SOP の物差しの文「目立つ組が1マス程度なら、まだ偶然の可能性がある」が本文に無い**（旧い「平均約2.2マス」も無し）→ 提案：#111 に1文足す／exit_lab_verify.py で物差しの文の有無を見る（ゲートファイル＝オーナー判断）
  - ✅ **オーナー指示「両方進めて」で対応済み（9/27 夕）**：#111 の 30秒まとめに一文を追加（3つの検査とも緑のまま）／`exit_lab_verify.py` に ⑧物差しの検査（無い・旧い言い方は [直せる] の赤）＋テスト2件。ゲートファイルを Claude が変えた＝**翌日の見張り番 §④ が赤になるのは想定どおり**
  - ✅ **免責の三層をそろえた（9/27 夕・オーナー「進めてください」）**：研究日誌9本の警告を0に（点検の警告は29→20件）。本当に欠けていたもの＝フッター（040・041・099＝`<footer>`を新設・109＝apply_disclaimer）／本文末（111＝出口の検査に通る文面で追加。apply_disclaimer の決まりの文面は「お勧め」「保証」で exit_lab_verify が赤になるため使わない）。点検から見えなかっただけのもの＝060・070・071・079（文面は変えず、見た目の指定の無い `<article>` で囲む・070/071 は最後の免責を `<footer>` に）。111 は題名の下の免責を題名の上へ移動。検査（exit_lab_verify・signal_lab_verify・やさしい日本語）は変更前と同じ結果（111 は3つとも緑）。✅ 別件の「前の記事／次の記事」のはみ出しも直した（オーナー「直してください」）：原因＝#060・#070・#071 のページ独自の `nav a{white-space:nowrap}` と `nav{display:flex;背景;下線}` が `<nav class="mw-sernav">` にもかかっていた。`apply_series_nav.py` の STYLE/CTA_STYLE で枠を block・背景と線なし・列を minmax(0,1fr)・ボタンと題名と入口の文を折り返し可に固定。300本に当てて測ると、はみ出し 3本→0本（パソコン・スマホとも）。記事への反映は update-market-news の `apply_series_nav --apply`（毎回実行）に任せる
  - ✅ #111 の概念図を描き直した（オーナー「ボリンジャーバンドに見えない」）：本物と同じ計算（20本の平均±ばらつきの2倍）の帯を薄い青で塗り、下の線に触れた足だけをオレンジで強調・利確／損切り／追いかける損切り（紫の階段・塗りつぶしの不具合も解消）・右に名札。検査3つとも緑・SVG警告0
- ③ エントリー方法の研究 #03（ma-crossover-rules）公開。新しい「エントリー方法の研究」の欄（#cat-entry）に入った（計算ツール欄への紛れ込み0＝PR #68 とカテゴリゲートが効いている）
- ④ 研究日誌の表は新しい改行の形（宣言基準2行・前向き現在値3行）
- ⑤ 9/26 登録の8本（rl_* 6本・ep_fbias_* 2本）とも tracker に入った（registered 9/26・tracking）＝§⑥は次の実行で緑のはず。**§④（ゲートファイル）の対象はすべて説明つき**：4372d567（PR #65・オーナー指示）／d94be5c0（カテゴリゲート・オーナー決定）／f3310458・c22b6b4d（SYNC禁忌に pillar-lab の出力を追加）。9/27 の automation-health は 13:30 時点で未実行（cron の遅れ）。c22b6b4d（9/27 12:54 JST）が26時間の窓に残るので **9/28 の実行でも §④ は赤の可能性＝想定どおり**
- ⑥ exit-research.yml の定時2回（07:59・09:51 JST）とも成功。exit-wall-lab／stop-lab の asof 9/27、前向きの登録（tf_open_trail_1d・1d|mr|A30・4h|mr|A30）は🟡蓄積中のまま引き継がれている
- ⑦ signal-env-profile-history.json に 2026-09 の1件あり（次の定時は 10/2）
- PR #67（研究を主軸に）・#68（エントリー欄）・#69（引き継ぎ）マージ済み。ライブのトップに帯あり・解説記事のナビ名は「🧪 シグナル研究」に

## 🧭 2026-09-27 夕: オーナー決定「メールに1行」「2つを並行して」
- ✅ 「まもなく発表」メールに、発表直後2時間は普段の何倍動いたか（B2②の実測・上位3銘柄と回数）を1行（PR #86・`send_indicator_digest.shock_line`・FOMC/米CPI/米雇用統計だけ）
- **並行の分け方**＝**手元＝⑤ 時系列モメンタム・キャリー**（指示文は下の夜（10））／**クラウド＝第2波・日本株**（Actions は Yahoo・EDINET・JPX に届き、EDINET のキーも Secrets にある＝オーナーの手を使わずに進められる）
- 第2波は `PILLAR_PREREG.md`「第2波・日本株」に**結果を見る前に登録**：J1 大量保有報告書（新規5%超）の翌営業日→60営業日の対 TOPIX 超過／J2 権利付き最終日（2019-07-16 以降は2営業日前・それ以前は3営業日前）の10営業日前→当日（3月・9月 vs ほかの月）／J3 信用残は資料の形を調べてから追記登録。`pillar_lab_jp.py`・`pillar-lab-jp.yml`（手動）。EDINET の一覧は actions/cache に貯める（1回150分・足りなければもう一度 `collect` を回す）
- **第2波の結果（9/27 夕）**：
  - **J1 大量保有報告書（新規5%超）＝事前登録の判定は「届出のあと下がりやすい兆し」**（5,920件・2,588銘柄・60営業日の対 TOPIX −4.5%［−6.4〜−2.7］・前半 −5.5／後半 −3.6）。⚠️ ただし**同じ銘柄のランダムな日（偽薬）も −3.0%**＝この5年は小さい株が大型株に負け続けた。届出に固有の部分は約 −1.5ポイント（偽薬の散らばりに時期のまとまりが入っていないので、この差の確かさは見かけより弱い）。⚠️ **EDINET の一覧は2021年9月27日以降の約5年分しか取れなかった**（それより前は空）。上場廃止は入らない。⏭ 案＝①9/28以降の届出だけで数える前向きの登録 ②提出者の種類（資金調達の引受先＝新株予約権・転換社債の買い手 か、それ以外か）で分ける問いを**新しく登録してから**数える（今の結果を見てから分けると後付けになる）。読者向けには「届出＝買いの合図」という俗説への注意として罠シリーズの題材になりうる（銘柄名は出さない）
  - ⏭ **J1 の次の一手（オーナー判断待ち）**＝EDINET の各届出の CSV にある「保有目的」（純投資／重要提案行為等＝物言う株主 など）と「取得資金」で分ける問いを、**結果を見る前に登録してから**数える（書類8,555件×1.5秒＝約3.5時間＝Actions 2回）
  - **J2 権利付き最終日＝見えない**（3月・9月 +78bp／ほかの月 −2bp・差の幅 −37〜+196）。3月だけ +176bp は結果を見てからの見方＝追わない
  - **J3 信用残**：銘柄別は直近数週の PDF だけ＝不可。市場全体の信用倍率（週次・約20年）で J3w を登録。1回目は「週ごとの部分」の決まりが祝日の14日の間で切れて19週しか残らず（件数0＝値動きは未見）→ 訂正を日付付きで事前登録に書いて数え直し（PR #95）→ **J3w＝差なし**（2002年8月〜の1,228週・563件・平均 −0.004［−0.161〜+0.153］・前半 −0.017／後半 +0.008・偽薬 p=0.95）
  - ⚠️ 実行が待たされると古い土台で動き、先の結果を上書きしていた（EDINET 取得の結果の1行が消えた）→ 2つのワークフローとも `ref: ${{ github.ref }}` に（PR #93）

## 🧪 2026-09-27: 新しい柱・第1波の1回目の結果（事前登録 `PILLAR_PREREG.md` → PR #82 → `pillar-lab.yml` を手動で1回）
- 観察中のメール（日曜の確認）＝tracker に5本登録・watch 2本・4Hの実行記録に「ON — 2 件」＝正常。週末の閉場でビットコインのみ＝0通は想定どおり。**本番の確認は月曜 15:13 の予約**（`trig_016H8xhd83fv97DdTjjm7CFi`）
- **A1 AIの見立て＝差なし**（24時間後 407件・平均 −0.049［−0.228〜+0.131］・前半 −0.144／後半 +0.060・偽薬 p=0.38）。1週間後は前後半とも弱いマイナスだが幅が広い。今の大きさなら判定に数千件＝年単位。**単独の柱としては見込み薄**。シグナルとの組み合わせ（ep_fbias_mismatch）の前向きの追跡はそのまま続ける
- **B1 ゴトー日＝見えない**（ドル円 559営業日・うちゴトー日174日。7時→10時の差 +0.35bp［−3.2〜+3.9］・前後半で向きが逆）。1時間足では今は見えない＝棚上げ
- **B2① FOMC前の上昇＝見えない**（株価指数3つ・19回・+22.6bp［−8.4〜+53.5］・前半 +44／後半 +3＝近年は弱まったという報告と同じ形）
- **B2② 発表直後2時間の値動き＝FOMC は普段の2.4〜5.8倍**（ドル円5.8倍・ユーロドル5.3倍・金4.7倍・株価指数2.4〜2.6倍）、**米雇用統計はドル円2.8倍・ユーロドル2.6倍・日経2.2倍**、**米CPI はドル円2.1倍・ユーロドル2.2倍**。＝発表をまたぐと ATR の損切りは足りなくなりやすい（期待値ではなく「ぶれ」の話）。⏭ 使い道の案＝指標の「まもなく」メールに倍率を1行足す（オーナーに提案中・未実施）／第2段＝日銀・ECB・英中銀（日程の一次情報の取り方を決めてから登録）
- **B4 くりっく365＝差なし**（為替売買動向・週次・2022年11月〜の約200週。`PILLAR_PREREG.md` に午後に追記登録→PR #84→`--part b4w`。主な7ペア 651件・平均 +0.018［−0.145〜+0.181］・前半 +0.020／後半 +0.017・偽薬 p=0.70・費用後 −0.6bp）。個人の偏りの逆は、この資料・この物差しでは見えない。資料の形＝日々の CSV（`PRT-010-CSV-003-年月日`）は2010年まで取れるが先頭の列は値段だけ／`fx_sellbuy.xls` は2010年6月だけの見本。⚠️ 二次利用の決まりは未確認（出すなら統計だけ）
- **第1波のまとめ**＝新しい勝ち筋は4つとも見えず（A1・B1・B2①・B4）。事前登録どおり前向きの登録はしない。使えるのは **B2②（発表直後2時間は普段の2〜6倍動く）＝負けを減らす側**。⏭ 次の候補＝①B2② を「まもなく」メールに1行（オーナー判断待ち）②⑤ 時系列モメンタム・キャリー（手元の指示文は夜（10））③第2波は日本株（大手が入りにくく歪みが残りやすい・罠シリーズで実績あり）＝手元の約3,700銘柄の日足で＝オーナーに方向を確認

## ✅ 2026-09-26 夜（10）: 「成績を上げる」①〜④を実装（オーナー決定＝4つとも）・⑤は手元へ
- ①② `signal_lab_tracker.py`：却下が決まった仮説を逆向き（gate→edge／edge→gate）で**翌日以降の発火だけ**を数える形に自動登録（`make_flip`・fired_from）。毎回「同じ時期・同じ向き（・同じ時間足）の全体との差」を `baseline` に記録し、**新しい昇格は差の向きも条件**（edge＝差>0／gate＝差<0・既存の昇格は無い＝不遡及）。`plain_name` は期間の条件を「◯月◯日以降に出たもの」と表示
- ③ 登録（`REGISTER_FOCUS_2026_09_26`・2026-09-27〜）：下降トレンド中の逆張り買い（逆向きで再登録・watch）／環境ランク good（逆向きで再登録）／RSI売られすぎ買い×4時間足（watch）／同×日足／逆張り買い×4時間足。`stop_lab.py` は捨てていた4時間足の前向きを使い「4h×逆張り×ATR3倍」も判定（決まりは日足と同じ・差0.10R未満は合格しない）
- ④ `generate_technical_alerts.py`：昇格0本でも、watch の候補に当てはまる4Hシグナルは「👀観察中（未確定）」で送る（約2.1通/日・`EMAIL_WATCH=0` で停止・読めなければ送らない）。送った記録は signals-log の `watch_hit`。照合は `live_filter` で期間の条件を外す（昇格の照合にも適用＝逆向き登録の仮説が昇格しても配信に届く）
- ⏳ tracker.json への反映は**次の signal-lab-daily（06:10 JST）の update** で自動（この変更ではデータファイルを書いていない）。観察中のメールはその後の4H実行から
- テスト：`tests/test_tracker_focus.py` 6件／`test_stop_lab_forward_4h.py` 2件／`test_watch_email.py` 6件（本物の tracker に朝の更新をまねて watch が2本になる通し確認を含む）。旧版では14件中13件が落ちる
- ⑤ **手元のセッションへの依頼（貼り付け用）**：
  > 【新しい種類の合図を試す（オーナー決定 2026-09-26「成績を上げる」の⑤）】目的＝今の短い型の合図（RSI・MACD・ボリンジャー等）は長い過去データで「でたらめな入口（偽薬）」と成績の差が無い（stop-lab）。学術研究で長期に効果が報告されている2系統を、18銘柄の日足で検証する。A＝時系列モメンタム（過去1年・6か月・3か月の値動きの向きに乗る・保有は約1か月）／B＝為替のキャリー（政策金利の高い通貨を買い低い通貨を売る）。手順＝①research/DOCTRINE.md 冒頭のプロトコルと research/hypothesis_queue.md の書式で、**結果を見る前に**仮説と判定基準（コスト後の平均R・シャープ・最大の落ち込み／探索〜2015・確かめ2016〜）を事前登録し、`_doctrine_check.py` の事前登録簿のハッシュを更新 ②手元の日足データで検証。コストは signal_lab_sweep の SPREAD_PCT と同じ考え方で差し引く。比べる相手＝今の合図の日足（ほぼ0R）と、同じ銘柄・同じ保有期間のでたらめな入口 ③Bは政策金利の履歴が要る。取れなければそう報告してAだけ進める ④前半と後半で同じ向きか・偽薬を引いても残るかを確かめる。報告＝2系統それぞれのコスト後の平均R・勝率・保有日数・最大の落ち込み（前半／後半／偽薬との差）と、前向き検証に進める価値があるか（あれば tracker に登録する条件の案。エンジン・発火条件は触らず提案まで）。research/ は非公開＝GitHub に送らない・サイトに公開しない

## 🔬 2026-09-26 夜（9）: 「シグナル研究の成績を上げるには」の診断（オーナー依頼・提案のみ・未実施）
- **全体はほぼ 0R**：時間足×向きのどれも平均 −0.19〜+0.03R（`signal_lab_tracker.stats`＝日付クラスタ補正で計算）。今の出口（TP1=2ATR／SL=1.5ATR）の損益分岐は勝率42.9%、実績43.0%＝手数料前でトントン。TP2 到達は記録上0件
- **合図は「でたらめな入口」と差が無い**：stop-lab の偽薬（同数のランダム入口）＝日足順張り 本物 −0.001R／偽薬 −0.003R、日足逆張り 本物 −0.054R／偽薬 +0.039R。出口の工夫（壁ラボ）も偽薬を引くとほぼ0。環境の相性ラボも前後半で確かめられた区分は0
- **研究→実践が切れている**：tracker 58本＝追跡49・却下9・**昇格0** → 昇格エッジ限定メールのため **7/22 を最後にシグナルのメールが0通**（8・9月）
- **拾い損ね**：「避けるはず（gate）」で登録した仮説が前向きで逆にはっきりプラス→「却下」の棚に：下降中の逆張り買い +0.180R［+0.028］・環境ランク good +0.154R［+0.038］・下降トレンド全体 +0.119R（いずれも 6/25 以降）。**反証された gate を edge として登録し直す仕組みが無い**
- **最有力**：`rsi_oversold_edge`（6/16 に edge で事前登録）前向き374件 +0.173R［+0.003］。1h +0.088（偶然の範囲・損切り幅中央値0.31%＝手数料が重い）／4h +0.247／1d +0.750（n=20）。首位銘柄の寄与24%・除いても +0.143。次の判定は n=400、2回連続合格が要る＝早くて約4週間後。⚠️ 逆張り買いは 7月 +0.153・8月 +0.062 に対し 6月 −0.028・9月 −0.006＝**今年の相場頼みの可能性**。58本からの勝ち残り（多重比較）でもある
- **出口の候補**：stop-lab 逆張りの損切り ATR3倍＝差 +0.046R（p=0.001・前半 +0.050／後半 +0.041・4h +0.052・偽薬の差 −0.006＝合図固有）。まだ前向き未確認

## ✅ 2026-09-26 夜（6）: シグナル研究ページから実取引ログを削除＋残りの旧名を片付け（オーナー指示「すべて直して」「サラリーマン投資家モデルは消しましょう＝続けて記録できない」）
- `generate_track_record_page.py`：「💼 実取引ログ（サラリーマン投資家モデル）」の枠（取引が無いと「準備中」）・ページ説明と検索向け説明の「実取引ログ」・ダウンロードの my-trades.csv/json カード2枚を削除。`render_my_trades_section` と `build_html` の trades 引数も削除（テスト1か所を合わせて修正）。**`my-trades.json` 自体は残す**（週次の自己レビュー routine・発注前チェック・risk-manager が使う）。⚠️ ファイルは公開リポジトリにあるので URL を直接打てば今も見える＝リンクを外しただけで非公開化ではない
- ✅ 夜（7）で追加削除（オーナー「両方とも消して」）：分析タブの「⏰ 時間別取引推奨度（サラリーマン投資家向け）」の表（冒頭の注意書きから「🟢 推奨」の語だけ外し、投資勧誘でない旨は残す）／週次振り返り `auto_weekly_review.py` の「💼 先週の実取引」・月次 `generate_monthly_report.py` の「💼 実取引 サマリ」（集計・AI への指示・代わりの定型文・表・説明文から取引を外し、AI への指示の「サラリーマン ×」も削除）。**公開済みの週次18本・月次4本からも同じ欄を削除**（週次の免責の注意書きは残す。5/16 回だけ「（N=6）ため」→「場合、勝率の」）。月次の検索向け説明の「実取引と」も削除
- ✅ 夜（8）で対応（オーナー決定＝A案）：8/1 の禁止語検査の導入前に作られた週次 5/25〜7/20 の9本・月次 5〜7月の3本の AI 総評を、**数字だけの定型文**に差し替え（`_fallback_lessons`／`_fallback_summary` と同じ形。数字は再計算せず**各記事に載っている KPI の数字**を使う＝後から確定したシグナルで数え直すと記事内で食い違うため。TP1/TP2 の内訳は記事に無いので「勝ち（TP1・TP2 到達）」とまとめて表記。月次は「今月」でなく「◯月」）。7月の月次の「積極的なエントリーを試みることを推奨します」も消えた。22本すべての総評が `compliance_gate.forbidden_terms_in` を通過・総評の欄以外は無変更
- ✅ 8/10〜9/14 の週次6本の AI 総評から「実取引」の文を削除（オーナー指示）＝段落末の1文×5・「集計上の留意点」の1項目×6。前後の文とのつながりは無い独立した文のみ。週次・月次22本すべてから「実取引」が消えた
- 📌 routine `sns-post-daily`：オーナーが旧名を直した（2026-09-26 12:10 UTC）。その際「月曜のみ（朝か晩のどちらか1回）:」の条件も消えた＝エッジ番付の話題が毎日入りうる。意図かどうかはオーナーに伝え済み
- 地の文でページ名として書いた「シグナル成績ダッシュボード／ページ」「成績ダッシュボード」40か所（公開記事＋下書き）→「シグナル研究のページ」。学習ロードマップの構造化データ名は「実戦と検証（研究日誌・シグナル研究のページ）」。タグの並び不変を確認
- `guide-us-gdp.html` / `guide-fomc.html` 末尾の NUL 74個ずつを除去（ほかのファイルには無し）
- 🚩 **routine `sns-post-daily` の指示文は Claude から編集できない**（API 経由で作られた routine＝作成者しか編集不可・ツールが拒否し変更なし）。オーナーが https://claude.ai/code/routines/trig_01VkDY4djA8WAAZavhgu3j4M で「シグナル成績ページの「🏆エッジ番付」」→「シグナル研究のページの「🏆エッジ番付」」に直す

## ✅ 2026-09-26 夜（5）: 記事内のリンク文も「🧪 シグナル研究」に（オーナー指示「リンク文も揃えて」）
- track-record.html へのリンク文と、ボタンの上の案内枠の見出しを置換＝HTML 349ファイル（公開記事＋drafts の下書き。下書きもいずれ公開されるため）。リンク 1176本中 1171本が新しい名前に。残り5本は意図どおり＝URL をそのまま表示2・タブへの直リンク（#map・#banzuke）3
- 置き換えの決まり＝**ページ名として使っている形だけ**（後ろにダッシュボード/ページ、または「を見る・へ・で」・単独）。📊→🧪。「18銘柄のシグナル成績をリアルタイムで確認」のような**「シグナルの成績」という名詞の用法は残した**（1回目の機械置換で説明文の名詞まで変えていた2種類4か所を戻した）。旧ナビ「📊 成績」「📊 実績」（下書き）と「../」「/」付きのリンクも対象。全ファイルでタグの並び・改行コードが不変・再実行で変更0を確認
- 生成スクリプト＝`auto_weekly_review.py`（週次振り返りのリンク）・`build_political_feed_page.py`（フッター）・`generate_youtube_summary.py`（あわせて読む）。政治発言・シグナル研究・YouTube要約の3ページは次の定時実行で新しい名前になる（手で書き換えない＝自動処理の書き込みとぶつかる）。content-writer / seo-ux-strategist の指示書の表も新名に
- 📌 残した旧名：①リンクではない地の文の「シグナル成績ページでは…」等（約40か所）②routine `sns-post-daily` の指示文の「シグナル成績ページの🏆エッジ番付」（X 投稿の下書き用・指示文の書き換え＝自動処理の変更なので未着手）
- 📌 別件：`guide-us-gdp.html` / `guide-fomc.html` の末尾（`</html>` の後ろ）に NUL 文字が74個ずつ。表示には影響しない位置。未対応

## 🆕 2026-09-26 夜（4）: 計算ツール欄に紛れていた残り45枚を専用の欄へ（夜（3）の続き）
- 夜（3）の結果を別セッションで検証：tests 116件合格・点検エラー0／警告27・Pages 公開は最新 main（`2ee9421`）で成功・ナビ「🧪 シグナル研究」は534ページ中531（残り3ページは下記の自然回復待ち）。⚠️ 本番サイト（marketwatch-jp.com）はクラウドから接続不可（組織のネットワーク方針）＝本番の目視は main の実ファイル＋Pages 公開成功で代替
- 🚩 **エントリー2本だけでなく、東証19・詐欺21・企業5の計45枚も「🧮 計算ツール（常設）」に入っていた**（09-05 に21枚で見つけて「オーナー判断待ち」のまま増えていた＝下の「同時に見つかった別件」節）。同じ直し方で `#cat-company`（🔬 数字で見る、話題の企業）・`#cat-tse`（🏛 東証のしくみ）・`#cat-scam`（🛡️ 投資詐欺から身を守る）をエントリー欄の直後に新設し、カードは文字を変えず新しい順のまま移動（カード総数458は不変を機械で検算）。ジャンプ欄に3つ追加。`apply_series_nav.py` の東証・詐欺の一覧リンクを各欄へ。`add_to_guides()` を実際に呼び、6種類とも各欄の最上段に入ることを確認。計算ツール欄は本物のツール5枚だけに
- ✅ PR #70 をマージ（`4fa2c88`・オーナー OK）→ 手動起動の update-market-news #2190 が成功し `1260498` で**42本**（東証19・詐欺21＋**エントリー2**）の末尾に各欄への一覧リンクが入った（更新待ち0）。エントリー2本は PR #68 のマージ前に手動起動した #2189 が古いスクリプトで動いたため未反映だった
- ✅ **再発防止＝案A＋点検（オーナー決定）**：`publish_article.py` に**カテゴリゲート**（入れる欄が決まらなければ reconcile 後・書き込み前に exit 1。打ち間違いは近いカテゴリ名を表示。先頭へ黙って入れる逃げ道は削除）。入れ先の優先順＝① `data-category="<カテゴリ>"` を宣言した欄の最上段（空でも可＝新シリーズの1本目）② 同じバッジのカードの前。guides.html の7欄（ツール・研究日誌・落とし穴・エントリー・企業・東証・詐欺）に宣言を付けた（入れ先は1か所も変わらないことを確認）。点検 `check_site_consistency` §8＝宣言した欄に別カテゴリのカード／宣言した欄の外に同カテゴリのカード＝error（「解説」のように複数欄で使うバッジがあるので宣言の無い欄は見ない）。テスト `tests/test_publish_category_gate.py` 12件（旧版で7件落ちることを確認・PR #70 前の一覧を点検すると45件 error）。**新シリーズを作るときは guides.html に宣言つきの欄を先に作る**（CLAUDE.md のレーン追加手順に追記）
- 📌 本文側の別件（未対応・範囲外）：`cat-flash`（速報）に 格言49・基礎知識45・リスク管理17・心理14・巨匠7 のカードが同居。心理/リスク等の専用欄はバッジ「解説」のカードだけ＝バッジ名が欄と合っていない。直すなら欄とバッジの対応表を先に決める

## ✅ 2026-09-26 夜（3）: PR #67・#68 をマージ（オーナー OK 済み）
1. **PR #67（研究を主軸に）をマージ**（`39e4193`）。マージ前に PR ブランチで tests 116件合格・`check_site_consistency.py` エラー0／警告27件（main と同数）。マージで起動した update-market-news（#2188）が成功し `4e34edf` で526ファイル更新＝**解説記事519本すべてのナビが「🧪 シグナル研究」に**。トップの帯「🧪 このサイトがしていること」（57本・107本・9本＋最新 #110 の問い＋ボタン4つ）・guides.html の紫の入口・guide-how-we-research.html を main で確認済み。手動起動の #2189 も続けて実行
   - ⏳ **political-feed / track-record / youtube-summary の3ページだけナビが旧名のまま**＝マージ前に作られたページ。生成スクリプトは新名になっているので、次のそれぞれの定期実行（政治30分・成績1〜4時間・YouTube 翌朝）で自然に直る。次のセッションで `grep -c "📊 シグナル成績" political-feed.html track-record.html youtube-summary.html` のナビ部分が消えたか確認
   - ✅（夜（5）で対応）本文中の「📊 シグナル成績ダッシュボード」へのリンク文
2. **エントリー方法の研究の欄を新設（PR #68・`c6ae480`）**：guides.html に「📐 エントリー方法の研究」（`#cat-entry`・落とし穴の欄の直後）を作り、計算ツール欄に紛れていた2枚を移動＋上部のジャンプ欄に「📐 エントリー」。`apply_series_nav.py` のエントリー系列の一覧リンクも `guides.html#cat-entry` に。`add_to_guides()` を実際に呼んで次の記事が cat-entry の最上段に入ることを確認済み
3. **再発防止の提案（未実施・オーナー判断）**：`publish_article.add_to_guides()` は「同じバッジのカードが1枚も無い」と、記事一覧の最初のカード（＝計算ツール欄）の前へ黙って入れる（出力は `ℹ️` の1行だけ）。案A＝その場合は**止めて**「guides.html に欄を先に作ってください」と出す（新シリーズの1本目だけ人か routine が欄を作る手間が増える）／案B＝止めずに `⚠️` の大きな警告＋`check_site_consistency.py` に「欄の題名とカードのバッジが合わないカード」を検査として足す（公開は止まらず、次の検査で気づける）。推奨＝案A（今回のように1か月気づかないことを防げる）。⚠️ 自動公開の routine は publish の失敗をエスカレする作りなので、案Aでも公開事故にはならず REVIEW に🚩が立つだけ
- ⚠️ オーナーへの返事は**日本語だけ**で書く（2026-09-26 に英語が混ざって読みにくいと指摘あり）

## 🆕 2026-09-26 夜（2）: サイトを「シグナル研究が主軸」と初めての人にわかる形に（オーナー判断「四つともすべて進めて」）
- ① **トップの帯「🧪 このサイトがしていること」**（ヒーロー画像の直後・`generate_market_news.build_research_band`）。数字3つ（前向きに追っている仮説＝`research_map.collect()`／公開中の研究日誌の本数／終わった検証）＋最新の研究日誌の題名（`_latest_signal_lab`＝noindex を除いて番号が最大の1本）＋ボタン4つ（いま検証中のこと・研究日誌・それ本当？・はじめての方へ）。**勝率などの成績の数字はトップに出さない**。失敗したら空文字＝トップは落ちない
- ② ヒーローの小見出し「暮らしを楽しむための、日本人投資家サイト」→「投資の『定説』を、データで確かめる日本人投資家サイト」。下部「できること」は研究を1項目目に
- ③ **新ページ `guide-how-we-research.html`「はじめての方へ」**（3つのきまり・採点のしかた・どこで何が見られるか・しないこと）。guides.html 最上部に紫の入口バナー（`#start-banner`・検索中は隠す）。**広告なし**（`inject_ads.DENY_EXACT`）。やさしい日本語の検査0件・免責3層
- ④ **ナビ「📊 シグナル成績」→「🧪 シグナル研究」**。単一の真実＝`apply_site_frame.NAV_BUTTONS`。生成スクリプト8本と静的5ページは置換済み。**解説記事約500本はマージ後の update-market-news が `apply_site_frame --all` で書き換える**（PR に500本を入れない＝routine との衝突を避ける）。テストで全ナビの名前が NAV_BUTTONS と同じことを固定
- テスト `tests/test_research_map.py` に4件追加（計15件）。本物の生成（別の作業コピーで `generate_market_news.py` を実行）で帯とナビを確認
- ⚖️ **法務チェック（compliance-reviewer）＝この変更に黒0・グレー3 → 3件とも修正済み**：①トップに出す研究日誌の題名は「？」までの問い＋【研究日誌 #N】だけ（`research_band_title`＝題名後半の勝率を出さない。数字が残れば番号だけ）＋「売買のおすすめではありません」の注記 ②新ページの「しないこと」を「メールやSNSで読者に知らせる」に・投資助言・代理業の正式名・シグナル研究ページに結果待ちの合図の記録がある旨の注記 ③「先に決めた」の言い過ぎを「見つけた条件は登録してから、その後のデータで採点し直し」に・研究日誌の過去データの回は「手がかり」の扱いと明記・帯の「前向きに追っている」→「登録後のデータで追っている仮説（結論はまだ）」
- 🚨 **範囲外の黒も同じ PR で対応**：track-record の「🔬 勝因・敗因分析」タブが Gemini の「教訓」（「積極的なエントリーやサイズアップを検討すべき」等）と「再現性 HIGH」を公開していた＝**公開ページから外した**（データは signals-log に残す）。テストで固定
- ⏭ 法務チェックの宿題（未対応・オーナー判断）：弁護士アジェンダに④結果待ちの合図を価格つきでほぼリアルタイムに公開していることの評価 ⑤実取引ログ（勝率・損益）をアフィリエイト本格化後も同じサイトに載せてよいか。⑥**無料メルマガの週次ゾーン（価格帯）の配信の扱い**（オーナー回答＝載せているのは週次ゾーンだけのはず・「いま買う/売る」ではない。価格帯の配信が助言にあたらないかを確認）。**無料メルマガにその週のシグナル（銘柄・向き・価格）を載せていないか**をオーナーに確認（載せているなら新ページの「しないこと」が不正確になる）。track-record の「⏰ 時間別取引推奨度」（「取引すべき時間帯」）も同じ種類の言い方＝見直し候補
- 🔧 別件で見つけた不具合（未対応・タスク提案済み）：エントリー方法の研究の記事カードが guides.html の「🧮 計算ツール（常設）」欄に入る（そのカテゴリの欄が無く、publish_article の代替挿入先が先頭カテゴリのため）

## 🆕 2026-09-26 夜: 「🗺️ いま検証中のこと」タブ（オーナー依頼「検証が増えて把握できなくなってきた。シグナル成績のところにまとめて。読者も分かりやすい」）
- **場所**＝track-record.html の新しいタブ（🏆 エッジ番付の左）。`track-record.html#map` で直接開く（タブ切り替えの JS に `location.hash`／`hashchange` 対応を追加＝どのタブも `#banzuke` 等で開ける）。入口＝guides.html の研究日誌カテゴリ上部の案内（`lab-ask` の2本目）
- **作り**＝`research_map.py` が**毎回データから組み立てる**（手で書く一覧は古くなるため）。読むもの＝`signal-lab-tracker.json`（仮説）＋ `signal_lab_tracker.py` の `REGISTER_*`（登録済み・集計前＝「🆕 登録したばかり」）＋ exit-lab / exit-wall-lab / stop-lab の前向き＋ `signal-env-profile-history.json`。仮説は条件のキーで4テーマに自動で振り分け（環境／指標の状態／壁・ランク／銘柄・向き）。上に「最近始めた検証（30日）」、テーマ別は折りたたみ。スマホは表をカード型に。`python research_map.py` で同じ中身を文字で出せる（セッションでの確認用）
- 地図の組み立てに失敗しても成績ページ本体は作る（`build_research_map_section` が案内文に差し替え）。テスト＝`tests/test_research_map.py`（9件）。やさしい日本語の検査は指標名 ADX（説明付き）以外0件
- ⚖️ **法務チェック（compliance-reviewer）＝黒0・グレー3 → 3件とも差し替え済み**：①「負けやすいか（避けたほうがよいか）」→「（記録上の損益の平均がマイナスか）」＋「売買のタイミングや銘柄を示すものではありません」②「確かめられた（昇格中）」→「判定の基準を満たした（昇格中・今後外れることもある）」、環境の統計の判定も表示だけ言い換え（`VERDICT_PLAIN`）③冒頭の「選び直すことはできない仕組み」→「選び直さないきまり」＋「大半は判定で外れます」、結果を見たあとの登録には行ごとに⚠️注記（`POST_HOC_NOTES`）。任意の改善（出口の題名を「成績は変わるか」に・「いまの方式」の説明・仮想の結果である旨の免責）も反映。テストで「確かめられた」「避けたほうがよい」が表示に出ないことを固定
- ✅ PR #66 マージ済み（オーナー OK）。⏭ **残り**：②法務チェックの推奨＝**既存の🏆番付タブの言葉**（「乗る価値」「避ける価値」「構造的にできない」）もそろえる（オーナー判断）③弁護士相談アジェンダに追加推奨＝研究の段階の表示が助言にあたるか／暗号資産の金商法移管（2026-07-15 成立）後の BTC 仮説の扱い／「ファンダの見立てと逆向き」が昇格したら再監査
- 新しい研究を足すとき：トラッカーに登録すれば自動で載る。出口系ラボの前向きは `forward` に `min_n` があるものだけ載る（参考表示は載せない）。やさしい言い方は `FORWARD_PLAIN`／`EXIT_TITLE_PLAIN`／`EXIT_DESC_PLAIN` に1行足す（無ければラボの説明文をそのまま出す）

## 🆕 2026-09-26 夕: シグナルが「効いたとき・効かなかったとき」の環境の統計（オーナー依頼）
- **依頼**＝「過去のシグナル研究で、テクニカル指標が効いたときどんな環境だったか、効かなかったときどんな環境だったか」。実際に出たシグナル（signals-log.json）だけ・決着 4,785件（利確 2,058／損切り 2,727・5/21〜9/25）。道具＝`signal_env_profile.py`（ルールは冒頭に結果を見る前に固定）→ `signal-env-profile.md/.json`。テスト＝`tests/test_signal_env_profile.py`。
- **物差し**＝18項目・51区分（環境警戒スコア・VIX 水準と前日比・リスクオン/オフ・ファンダの地合い・重要指標・危機ニュース・ニュース数・曜日・時間帯・ATR・ADX・上位足・順張り逆張り・相場の形・壁・往復ビンタ・ファンダの向き）。シグナルの種類（時間足×順張り逆張り×売買×資産クラス）ごとの平均勝率を引いた「超過勝率」で比べる。幅は銘柄×日の二方向・安全側。確かめられた＝ボンフェローニ＋5ポイント以上＋前半後半同じ向き。較正（勝ち負けをでたらめにして5回・延べ250区分）で誤検出0。
- **結果**＝**確かめられた区分は0**。勝ったシグナルと負けたシグナルの環境の内訳はほぼ同じ（例：環境警戒A は効いた中63%・効かなかった中62%）。ほとんどの区分が ±3.5 ポイント以内。傾向ありは1区分だけ＝**ファンダの向きとシグナルが不一致のとき +5.7 ポイント**（幅 +0.0〜+11.5・700件・前半+4.5／後半+6.8＝ぎりぎり・直感と逆向き）。順張り・逆張りに分けても該当なし。
- ⚠️ **この4か月は VIX 25以上が0件・値動きが荒い日も170件だけ**＝荒れた相場での効き方はこのデータでは何も言えない。20年の日足で見た「環境の相性ラボ」（9/26 朝）とも整合（環境で分けても差は小さい）。VIX 高い日の逆張り（`rl_mr_vix_high`）は前向きトラッカーで追跡中。
- ✅ **オーナー指示「一と二両方進めてください」で実施**：
  - ① **前向き登録**＝固定オラクル `signal_lab_verify.py` に絞り込みキー `fbias`（aligned/mismatch＝`fundamental_context.bias_aligned` をそのまま読む・数式ロック）を追加し、トラッカーに `REGISTER_ENVPROFILE_2026_09_26`＝`ep_fbias_mismatch`（edge）と対照 `ep_fbias_aligned`（対の差で読む）を登録。オラクルで数え直して統計と一致（逆向き 700件・勝率49.3%／同じ向き 596件・42.8%）。⚠️結果を見たあとの登録（51区分中の唯一の傾向あり）と明記。検出力＝逆向き約5.6件/日・見つかった規模の確認には N≈620（約4か月）。明朝の研究日誌 routine の update でトラッカーに入る（§⑥は翌日まで「反映待ち」）。テスト＝`tests/test_fbias_dim.py`
  - ② **月1の出し直し**＝`env-profile.yml`（毎月2日 10:17・3日保険）。履歴 `signal-env-profile-history.json`・md に「前回からの変化」と「ファンダ逆向きの前向き（9/27以降）の成績」。出力3本は SYNC_FORBIDDEN、見張り番 WORKFLOW_CHECKS に登録（35日）
  - ⚠️ ゲートファイル2本（`signal_lab_verify.py`・`check_site_consistency.py`）を Claude が変えた＝翌日の見張り番 §④ が赤になるのは想定どおり（オーナー指示の変更）

## 🆕 2026-09-26 午後: 手元を起動時に自動で GitHub の最新へそろえる `auto_pull.py`（オーナー指示「研究はとても大事なことなので作って」）
- **目的**＝下の節の事故（手元の作業が送られないまま埋もれる／遅れた手元から送って巻き戻す）を、その日のうちに気づける形で防ぐ。手元でしかできない研究（`research/`・J-Quants・罠シリーズ）を守るため。
- **しくみ**＝手元の Claude Code の起動・再開時（SessionStart・`startup|resume`）に `python auto_pull.py --hook`。ZIP を1回取る（API 不使用・約6秒）。60分以内の再起動では取得を省く。取得に失敗してもセッションは止めない（「送る前にやり直す」と知らせる）。
- **判定**＝前回そろえた GitHub の版の指紋（`_auto_pull_state.json`）と手元を比べる。初回だけは 9/26 の一括そろえ以降の版の指紋（`BOOT`・140件）で判定。
- **テスト**＝`tests/test_auto_pull.py` 13件（読み直しで見つけた「改行コードの違いが無いファイルを初回に誤って更新する」不具合の再発防止を含む＝旧コードでは落ちることを確認済み）。手元の状況を再現した通し試験も済み（更新7・新規153・データ33・未送信0・非公開研究は不変）。
- **オーナーの設定（1回だけ）**＝`auto_pull.py` を手元に保存 → `python auto_pull.py --install-hook` → `python auto_pull.py`。以後は自動。
- ✅ **オーナーの PC で動作確認済み（9/26 16時台）**＝設定→初回の手動取り込み（更新6・新規598・データ22・未送信0）→ デスクトップアプリの Code で「ローカル」＋「新しいフォルダー」のセッションを起動すると、手元の Claude の文脈に `[auto_pull] GitHub の最新に取り込み済み（21分前・main 34f3f04）` が入った（60分以内なので取得は省略＝設計どおり）。手元のセッションの始め方＝左の一覧「新しいフォルダー」の「＋」か、入力欄の上の実行場所ボタン（☁ Default）→「ローカル」→ フォルダを選ぶ

## 🔄 2026-09-26 昼: 手元（ローカル）と GitHub の25日分のずれを解消（オーナー指示「GitHubの最新に取り組む方法を詳しく」）
- **状況**＝ローカルからの最後の同期は **9/1 22:08**。その後 GitHub 側だけ約580件が進んでいた。`_reconcile.py` はファイルごとに API を呼ぶ作りで、途中から WinError 10060（API が応答しない）→ 最初の一覧取得すら通らなくなった。
- **対策＝ローカル専用ツール2本**（Claude が作ってオーナーの PC へ渡した・GitHub には置かない）
  - `_pull_latest_zip.py`＝GitHub の ZIP を1回だけ取得（codeload・API 不使用）。向きは「ローカルの指紋が、過去に GitHub に存在した版か」で判定（全履歴 15,327 コミットの指紋一覧を内蔵）。一致＝GitHub の古い版そのもの→取り込む／不一致＝ローカルにしか無い変更→触らない。実績＝**519件取り込み**。⚠️ **指紋一覧は 9/26 時点**＝これより後に同期した版を知らないので、次回以降は「触らない」が増える（安全側に倒れる）。今回かぎりの道具。
  - `_local_edits.py`＝触らなかったファイルの「いちばん近い GitHub の版 → ローカル」の差分を書き出す。`--take` は、統合後の GitHub 版にローカルで書き足した行が1行残らず入っていることを確かめてから置き換える。
- **統合した手元の作業**（9/23〜24 の手元のセッションの分。GitHub に送られていなかった）＝下の「9/24 夜」〜「9/23: mw check」の5節／CLAUDE.md の3行（`apply_site_frame.py`・`check_plain_japanese.py`）／`check_site_consistency.py` の 9/23 の変更（CLOUD_PREFIXES に tse/scam/company・台帳 `_cloud_ledger.txt`・SYNC_FORBIDDEN を未登録エラーから外す・免責三層のクラウド除外を撤去）。競合は2か所＝この引き継ぎの先頭（日付順に並べた）／免責三層のクラウド除外（9/22 の GitHub 版は除外あり→9/23 の手元の判断＝外す側を採った）。
- ⚠️ `_pull_latest_zip.py --register` で 53本を手元の SYNC_FILES に入れたが、クラウドの記事は SYNC 外（CLAUDE.md）＝ **`_local_edits.py --take` がその塊を外し、代わりに `_cloud_ledger.txt` を ZIP のクラウドスタブから書き直す**。
- ✅ `MY_TRADING_RULES.md`（手元は 6/19 の大改訂版・GitHub は 6/7 版のまま＝3か月送られていなかった）＝**オーナー判断「送る」**（公開リポジトリで誰でも読めることは説明済み）。手元の差分（+132/−24）から復元して Claude が反映＝手元で sync しなくてよい（API が不調だったため）。

## 🔁 2026-09-26: 幅の出し方を安全側へ切り替え（オーナー決定「安全側の計算に切り替えて」）
- `exit_rule_backtest._mean_se` を保守版（V1+V2−V12・V1・V2・V12 の最大＝`_mean_se_safe`）に切り替えた。旧は `_mean_se_legacy`（`exit_lab.py --legacy-se` で比べる時だけ）。**出口の相性ラボ・環境の相性ラボ・出口の仮説の前向き（evaluate_forward）がすべて安全側になる**。「目立つ」の3条件そのものは変えていない
- 較正（細かい作り物5回）: 出口の相性ラボの全18銘柄の表の偶然の「目立つ」 旧 1.2 → 新 0.2マス/回、資産クラス別 0.6 → 0。実データでは旧の12マス→7マス（全部 −2σタッチ買い×シャンデリア損切り）
- `SIGNAL_LAB_SOP.md` の「出口の相性の回」の物差しを新しい数字に（「平均約2.2」「数マスなら偶然の範囲」は廃止→「1マス程度ならまだ偶然の可能性」）。exit-research.yml の出し直しの手順と `exit-lab-safe.*` は削除
- 切り替え後、main で exit-lab.yml と regime-lab.yml を手動実行して結果を作り直した（9/27 06:10 の最初の「出口の相性の回」が新しい exit-lab.json を読むように）

## 🆕 2026-09-26（続き）: 出口の研究を前向きに（オーナー指示「4つとも登録して前向きに検証して」）
- **`exit-research.yml`（週1・日曜 05:23/07:47 JST・main で定期実行）**＝①壁ラボ ③出口の相性ラボの出し直し ④損切りラボ を回し、`exit-wall-lab.*`／`exit-lab-safe.*`／`stop-lab.*` を main に書く（GitHub 側生成＝ローカルから push しない）。見張り番 ① に登録。前向きの判定の履歴は前回の出力 JSON から引き継ぐ（`lab_forward.py`＝件数100ごと・合格2回連続で確定・逆向きは1回）＝**出力ファイルを手で消さない**
- ① 壁ラボの前向き仮説「日足の順張り・2.67R以内に壁なし→伸ばす」（探索 +0.130R [−0.00,+0.26]・偽薬も同程度・年に約70件＝判定まで1年半）
- ② トラッカー `REGISTER_EXIT_2026_09_26`: 順張り×blocked（回避）。⚠️ 実シグナル（6/3〜）は逆向き（+0.058R vs 非blocked −0.021R）と開示
- ③ （→ 下の🔁で本体を切り替えたので出し直しは終了）`exit_lab.py --safe-se`（公開用 exit-lab.json は上書き不可）。**公開中の「目立つ」12マスのうち7マスが残る**（全部「−2σタッチ買い×シャンデリア損切りは大きく悪い」）。消えた5マスの例＝4h コモディティ安値割れ売り（幅 [−0.44,−0.36]→[−0.84,+0.09]）。較正（作り物・各5回）: いまの幅は細かい値動きでも偶然 1.2マス/回・保守版 0.2マス/回。**記事側の判定を保守版に切り替えるかはオーナー判断（未）**
- ④ `stop_lab.py`: 順張りは損切り1〜3ATR・固定％で差 ±0.015R 以内（「何％でもいい」はほぼ本当）。逆張りは広いほど良い（ATR3倍−1.5倍 +0.046R p=0.001・前後半・4時間足とも同じ・偽薬では出ない・0.10R未満で基準外）→ **結果を見た後の登録として前向きへ**（`FWD_REGISTERED`）。ATR基準 vs 固定％は差なし
- ✅ 済（2026-09-26・オーナー指示で Claude が代行）: `check_site_consistency.py` の SYNC_FORBIDDEN に `exit-lab.*`／`exit-wall-lab.*`／`stop-lab.*`／`regime-lab.*` を追加。ゲートファイルの Claude 変更なので automation-health §④ が一度赤くなる（signal_lab_verify.py と同じ日）

## 🆕 2026-09-26: 「出口の壁ラボ」＝近い壁で早めに利確／壁が無ければ伸ばす、は期待値を上げるか（オーナー指示）
- **`exit_wall_lab.py`＋`.github/workflows/exit-wall-lab.yml`**（作業ブランチ push か手動だけ）。損切りは全方式 1.5ATR 固定・利確だけ比べる。壁＝入値より上のいちばん近い水準（直近20/60本高値・山・25/75/200本線・+2σ）。方式 P0 いまの方式／P1 壁で早め／P2 伸ばす（最高値−3ATR を追う）／P3 壁で半分＋残り伸ばす／P4 場合分け／P5 期待値で選ぶ（〜2015学習→2016〜）。**偽薬**＝ランダムな入口に同じ方式を当てて相場全体の上げ下げ分を差し引く。結果 `exit-wall-lab.json`／`.md`
- **較正で見つけて本物のデータの前に直した2つ**: ①作り物の足の中の歩数が少ないと、損切りの線を飛び越えた分を無視するぶん「伸ばす」が +0.12R 有利に出る（256歩で解消）＝本物でも損切りの滑りは入っていない。②`exit_rule_backtest._mean_se` の二方向クラスタは、まとまりが少ないと幅が狭すぎる（±0.004R vs 素直な計算 ±0.028R）→ 壁ラボは V1+V2−V12・V1・V2・V12 の最大を使う。**⚠️ 出口の相性ラボ・環境の相性ラボの p値は少し楽観的**（環境の相性ラボの較正で、ボンフェローニの線を下回る割合が名目の約2.3倍だったのと同じ原因の疑い）。公開済みの出口の相性ラボの関数は変えていない
- **結果（日足19,206取引・主の10比較で基準を満たすもの0）**: P1 壁で早めは**一貫して少し悪い**（順張り −0.045R p=0.0003・前後半・4時間足とも同じ向き・偽薬も同じ）。壁を広く取ると順張りの76%は0.67R以内に何かある＝値段は壁をよく抜ける。P2 伸ばすは日足で少しプラス（順張り +0.05R／逆張り +0.12R）だが**偽薬も同じだけプラス**＝シグナルの力ではない。4時間足の順張りでは効かない。**「壁が2.67R以内に無い」場面だけ、伸ばすが日足で +0.13R（前後半とも）**＝ただし偽薬でも同じ・4時間足では逆
- 付随: 道の途中（0.67〜1.33R）に壁がある順張りは、どの出口でも最も悪いマス（−0.10R前後・偽薬/4時間足も同じ向き）＝エンジンの sr_runway「blocked」と同じ話で、出口ではなく入るかどうかの問題

## 🆕 2026-09-26: 「環境の相性ラボ」（テクニカルが効く環境・効かない環境）＋候補3つをトラッカーに登録
- **`regime_lab.py`＋`.github/workflows/regime-lab.yml`**（作業ブランチへの push か手動でだけ動く＝main の定期実行なし）。事前登録＝エンジンと同じ8入口を順張り/逆張りに分け、7つの環境（値動きの大きさ・ADX・効率比・200本線・VIX・値動きの広がり・最近効いていたか）で比較。較正＝作り物42回で主の誤検出1回あたり0.095。結果 `regime-lab.json`／`.md`
- **結果**: 日足20年で主の14比較・探索112マスとも基準を満たすもの**0**。最も近いのは順張り×ADX（弱+0.040R／強−0.037R・教科書と逆向き・差0.077Rで基準未満）。「最近効いていた」は続かない（年→翌年の相関0.02）。差がはっきりしたのは「どこで」＝**FX日足の逆張り買い −0.148R**（前後半とも負・9ペア全て負。読むための表由来＝事前登録外）。文献調査（54本）も「環境で切り替えて成績が上がる確かな証拠なし」
- **トラッカー登録（オーナー指示）**: `REGISTER_2026_09_26` に5本（順張り×ADX弱 edge／強 gate・逆張り買い×VIX高 edge／低 gate・FX×逆張り買い日足 gate）。固定オラクル `signal_lab_verify.py` に `family`/`adx_band`/`vix_band`/`asset_class` を追加（**人間の指示による正式拡張**。§④ が Claude 変更として一度赤くなる見込み）。⚠️ **検出力が足りない**（N80のMDE≈0.36R・期待効果±0.04〜0.15R・VIX≥25は5/20以降0件）＝N80で非有意でも「効果なし」と読まない。新キーはエンジンのメール照合に未対応＝昇格しても配信には反映されない
- 番人 §⑥ に「反映待ち」猶予1日（宣言は翌朝の研究日誌 routine の update で入るため、宣言した日の誤警告をなくす）

## 🚨 2026-09-25 夜: 日本株ランキングが毎日 21〜23時台にしか更新されていなかった（オーナー報告）
- **原因**: jp-rankings.yml の cron 4本（16:40〜19:10 JST）が**そろって約5時間遅れ**。9/8〜9/25 の営業日はすべて 21:21〜23:25 JST 更新（9/24 だけ手動起動で 18:21）。大引けから約6時間、トップ・hot-assets は前営業日のまま。番人 §⑫ は朝（実際は昼）に走るのでこの時間帯を見ない＝ずっと緑
- 9/25 は 21:57 に cron が当たり 21:58 に 9/25 分へ。直後の 21:59 の再描画は古い土台で走り「9/24 終値」のまま、**22:01 の workflow_run 再描画で 9/25 に直った**
- **対策（ブランチ `claude/youthful-knuth-2cy5sc`・未マージ＝オーナー確認待ち）**: ①routine の push に相乗り（`drafts/news/NEWS_LEDGER.md`＝実測17:48〜17:57／`drafts/sns/**`＝19:09〜19:13）②`build_jp_rankings.is_unsettled`＝16:00 JST 前の当日バーは書かない（起動時刻が管理外になるため）＋`tests/test_build_jp_rankings.py` ③`check_automation_health` §⑭ に「jp-rankings の push 起動が直近3日にあるか」（9/28 から見張る。マージが遅れたら日付をずらす）

## 🆕 2026-09-24〜25: 「出口の相性ラボ」と「エントリー方法の研究」シリーズを新設（PR #50・#51 マージ済み）

**オーナー方針**: 入口×出口の相性は**検証結果だけを公開**し、「この入口にはこの出口が合う／おすすめ」とは**絶対に書かない**。株・FX・コモディティは**分けて**検証する。出口・エントリーの記事と entry シリーズは**広告なし**（A8・AdSense とも）。

### できたもの
- **`exit_lab.py`＋`exit-lab.yml`**（日曜 04:43／06:17 JST）→ `exit-lab.json`／`exit-lab.md`（Actions 生成＝ローカルから push しない）。事前登録＝合成ランダムウォークで較正・Bonferroni・効果量・前半後半一致・ticker×時刻の2方向クラスタ頑健CI。「全体」と資産クラス（index/fx/commodity/crypto）は別の族で判定し、クラス側は基準を厳しくした（効果0.25R・n≥200。crypto は1銘柄なので旗を立てない）
  - 実データ初回（5c31065）: 目立つ組＝全体4／fx7／commodity1／index0。**全体4は「偶然でも平均2.2個出る」範囲内**＝記事ではそう正直に書く
- **`exit_lab_verify.py`**（固定オラクル・`GATE_FILES` 登録済み）＋ `tests/test_exit_lab_verify.py`（13件）
- **研究日誌「🚪 出口の相性の回」**＝週1（日曜）。`SIGNAL_LAB_SOP.md` に手順。signal-lab-daily の指示文には**追加④をオーナーが UI で貼付済み**（この routine は http_api 製＝`update_trigger` が効かない）
- **routine `entry-daily-auto`**（`trig_01Q9rvYpxzrYon35SYx6sFkr`・毎日 12:23 JST・sonnet-5）＝手順書 `drafts/ENTRY_GUIDE.md`（題材26件）→ `guide-entry-*.html`。`QUEUE_LANES`・`apply_series_nav.py`（key=entry）・`inject_ads.py` の `DENY_PREFIX` に登録済み。**#01 trend-following を 9/25 に公開**（main へ push できた）。全25回＋総まとめで完結したら `QUEUE_LANES` から外して routine を止める
- **研究日誌のトラッカー表**を改行して読みやすくした（宣言基準2行・前向き現在値3行。`signal_lab_tracker.py`＋`apply_tracker_plain_names.py` の relayout で既存72本も変換済み・冪等）
- **CLAUDE.md**: セッションで作った PR はテストが通れば Claude がマージしてよい（見た目・自動実行が大きく変わるものは事前に一言）

### 未公開の下書き（公開はオーナー判断）
- `drafts/draft-entry-methods.html`（エントリー方法11種の総覧・出典31件）＝**TODO(要原文確認) 6件**。うち1件は「58市場すべてプラス・うち52で有意」の **52 の出どころ**（要旨は「58すべて significant」。公開済み #01 は要旨どおり）
- `drafts/draft-exit-methods.html`＝TODO 10件

### ネットワーク（9/25）
- それまでこの環境から開ける学術サイトは **arXiv だけ**だった（sciencedirect／ssrn／doi.org／nber／aqr／federalreserve／bis は egress 遮断）。entry #01 は WebSearch に出る要旨の逐語引用で数字を確かめた（台帳に明記・数字は要旨と一致を確認済み）
- **オーナーが Default 環境の許可リストに学術系ドメインを追加**（9/25 夜）。効いたかは 9/26 の entry #02 の台帳メモ（「出版社ページが遮断」の記述が消えるか）で確かめる

### 予定している確認（新しいセッションへ移した）
- **9/26 13:30 JST**: entry #02（breakout）の公開と中身（出典リンク・株FXコモディティの節・広告なし・noindex 無し・`check_guide_draft.py`／`check_plain_japanese.py` 緑）＋ automation-health の 9/26 実行（§④ の赤は 9/24 23:52 UTC の ed1aef7 が 26h 窓を抜ければ消える見込み）。**緑なら Issue #6 を閉じてよいかオーナーに確認**（勝手に閉じない）
- **9/27 13:30 JST**: exit-lab の日曜実行／最初の「出口の相性の回」（1d `bb_lower_touch` long）が signal-lab-ledger・REVIEW.md・labnotes に出たか。手元で `exit_lab_verify.py`（`--signal-claims` 付き）と `signal_lab_verify.py` を回して緑を確かめる。良い組と悪い組の両方・「偶然」「前向き」の断り・資産クラス別・「合う／おすすめ」と読める文が無いか。＋ entry #03 ＋ トラッカー表の新しい改行

### オーナー側の宿題
- ~~`check_site_consistency.py`（ゲートファイル）の SYNC_FORBIDDEN に `exit-lab.json`／`exit-lab.md` を足す~~ → ✅ 2026-09-26 Claude が代行（研究ラボの出力もまとめて）。ローカルで sync する前に pull する

## 🆕 2026-09-24 夜: 見張り番（Automation Health Watch）の赤を解消＋日本株ランキングを手動更新
- **原因**＝§⑧エスカレ滞留（🚩が1日以上放置）。8/31 から毎日何かしら赤で、9/24 は §⑧ だけ。
- **片付けた5件**＝#106・#107（昼に公開済み。14:07 の実行が公開前だった）／#097＝PR #47 をマージ（9/17 削除決着を記録に反映）／#098＝**公開見送り**（後日版 #099・#107 あり・`4b9e9e6`）／#077＝**公開見送り**（後日版 #084 が合格取り消しまで扱い済み・区切りも登録日当日だった・`5585ccd`）。どちらもオーナー判断。REVIEW.md の🚩行と台帳に `[解決済み]`＝**番人を黙らせる印でコンプラ承認ではない**と明記。下書きは保持。
- **確認済み**＝`check_escalation_backlog` を本番に対して実行→滞留0件・未解決0件。
- **日本株ランキング**＝手動実行で `jp-rankings.json` の asof 9/18→**9/24**、hot-assets 再描画済み（18:22 JST・ライブ確認）。9/19〜23 の5連休明けで、夕方の cron が数時間遅れて届く前に番人を手動で回したため一時的に赤く見えただけ。
- ⚠️ 番人を手動実行したので **Issue #6 にコメントが1件増え、失敗メールが1通余分に出た**（中身は上のランキングの件のみ）。
- **次に見る**＝9/25 の定時実行（09:30 予定・実際は昼過ぎ）が緑か／9/25 06:10 の研究日誌で「直せる赤」の自己修正が動くか。
- **学び**＝寝かせたエスカレ回は、直す前に台帳で「同じ仮説の後日版がもう出ていないか」を見る（出ていれば見送り）。メモリ `project_signal_edge_research`・`reference_actions_failure_triage` に記録。

## 🆕 2026-09-24: 研究日誌の3日連続停止を復旧（#106〜#108 公開・`59be51a`）＋「直せる赤」3検査
- **原因**＝9/22〜24 の3本とも数値の固定検査は緑なのに Opus コンプラが🔴＝固定検査が見ていない型（期間キー無しの「（IS）」／区切りを登録日当日／図の縮尺）。エスカレが人待ちで滞留。
- **直したこと**＝3本を復旧して公開（#106 9/22付け・#107 9/23付け＝A案／#108 9/24）。#106・#107 は 9/23 からのやさしい日本語ゲートにも通した（言葉だけ・数値不変を機械で突合）。`signal_lab_verify.py` に3検査（`[直せる]` 付き）＋テスト17件。SOP「直せる赤」節・`SIGLAB_ESCALATION_RECOVERY.md` §1（公開する日のゲートを全部通す）§4。**routine `signal-lab-daily` の指示に「追加③」**（[直せる] だけの赤は最大3回自分で直す→だめならエスカレ）。
- **次に見る**＝9/25 06:10 の実行で要約に「直せる赤：…」が出るか・公開まで行くか。
- **オーナー判断待ち**＝①公開済み102本のうち17本に図の縮尺ずれ（3ポイント以上）②トラッカーは登録日当日から数える（SOP は翌日・判定への影響は0/58）③QUALITY_RUBRIC の「検証に使った期間（IS）」は「検証済み」と読める恐れ（#106 の独立 Opus 指摘・#106 だけ「登録する前からあった過去の期間」に変更）④~~残る🚩 #077・#097（PR #47）・#098~~ → 9/24 夜に決着（上の節）。

## 🆕 2026-09-23 夕: 差別化の方針（ランチェスター）と「やさしい日本語」

**方針（オーナー判断「ランチェスター戦略でいきましょう」）**＝戦う場所は「兼業投資家が相場で“やられない”ためのデータ検証」一本。速報・網羅・チャート機能は大手の土俵＝これ以上投資しない。打ち手（オーナー「上から順番に進めて」）＝✅①**「それ、本当？ 検証室」開設（`1de98d3`）**＝`guide-sore-honto.html`（メールで定説を受付・受け付けない質問の線引き・確かめた定説6例）／privacy.html に預かる情報の節／研究日誌の全記事末尾に入口（`apply_series_nav.py` の `"cta"`・update-market-news が毎回貼る）／**質問キュー `drafts/READER_QUESTIONS.md`（個人情報を書かない・人が振り分け）→ signal-lab-daily が①昇格/反証の次に優先して記事化・台帳に `読者Q-NNN`**（SOP「読者の質問」節＋routine 指示「追加②」）。コンプラ Opus＝白（言い回し7点反映）・返信は事務連絡だけ/1人1回/広告を入れない/有料特典にしない（キューに記載）・弁護士アジェンダ⑫追加。**振り分けは Claude セッションで Gmail を見て行う（未自動化）**／✅②**研究日誌102本の題名を検索語の問いに**（`d17d57f`・`17ecf4c`＝title・og:title・headline・h1・guidesカード。数字は本文と機械で突合・やさしい日本語の検査0件）／⏸③指標メールを読者へ＝**オーナー判断で見送り**（MailerLite API キー・同意フォーム・送信者の住所表示が要る）／✅④**新シリーズ「📉 株の落とし穴を数字で見る」#1（`b29aeac`）**＝`guide-trap-001.html`「5日で30%を超えて上がった株」3,937回中58.8%が3か月以内に買値−20%割れ（同じ日のほかの株18.4%・3期間とも同じ向き）。**データは Yahoo 日足で計算し直し**（オーナー判断＝J-Quants はアジェンダ⑪待ち）：`_trap_fetch.py`（約3,700銘柄・10年・キャッシュは %LOCALAPPDATA%\mw_trap_cache＝OneDrive外）→`_trap_q_spike.py`→`_trap_q_spike_summary.json`（どれもローカル専用）。記事は集計JSONから機械で組み立て（`_trap_build_001.py <枠にする公開中の guide-learning-roadmap.html> _trap_q_spike_summary.json guide-trap-001.html`・guides 欄と更新履歴は `_trap_prep_001.py`＝#2 以降はこの2本を複製して作る）。広告なし（inject_ads の DENY に guide-trap-／guide-sore-honto.html）。**次の候補**＝#2 セリングクライマックス翌日（DOCTRINE Q26）・#3 出来高を伴う不自然な急騰（Q22）。🚨コンプラの条件＝値上がりランキングへリンクしない・「今週あてはまった銘柄」を並べない（個別シグナル化で黒）②研究日誌の題名を検索語に ③指標1時間前メールを読者へ（特電法の準備が前提）④罠の統計シリーズ（銘柄名なし）⑤罠フラグ付きスクリーナー公開は弁護士後。

**やさしい日本語（オーナー指示「文章がとても見づらい。記号をなくし初心者にもわかる日本語で。RSI などはカッコで説明」）**
1. ✅ **これからの研究日誌（`1bb5a86`＋ルーティン更新）**：`check_plain_japanese.py`（新規・公開前の機械検査）／QUALITY_RUBRIC「やさしい日本語」節（言い換え表＋#105 の見本）／SIGNAL_LAB_SOP に1行。**`signal-lab-daily` の指示文の末尾に「2026-09-23 追加」節**（題名も問いの形＋`#NNN`・検査は 8-1 前と 8-4 i 後・赤は言葉だけ直して最大5回→だめならエスカレ・要約に指摘数）。**初回は 2026-09-24 06:10**＝REVIEW.md と要約の「初回の指摘数→最終」を見る
2. 🟡 **いままでの102本**：題名は ✅済（打ち手②）。**30秒まとめの書き直しは未着手**（明日の新しい決まりの1本目を見てから・オーナーの声かけ待ち）。現状の指摘数は1本あたり中央値269件（102本を実測）。数字は1つも変えないことを機械で突き合わせる
3. ⏳ ほかのレーン（ニュース・企業）へ広げるのは効果を見てから
- ⚠️ 成績記録の表（`signal_lab_tracker.py table --html`）は機械の出力なので検査の対象外。表の中身（「前向きN≥」「平均R」やコード名の仮説ラベル）をやさしくするなら tracker 側の出力を変える＝別作業

## 🆕 2026-09-23: トップを刷新（Yahoo!ファイナンス型の一覧性・オーナー判断）— 本番反映済み

**コミット `27b48c7`**（`generate_market_news.py` / `build_jp_rankings.py` の2本だけ）。たたき台で5往復して形を決めた。
回帰テスト＝`_test_top_layout.py`（48項目・ローカル専用）。

| 変えたもの | 中身 |
|---|---|
| 並び | 帯 → 画像 → 今朝の3行 → 更新履歴 → ⚡ニュース → 今週の戦略 → **ランキング** → **AI判断(4列)** → **お金の流れ** → 広告① → 資産別カード … → 広告②（本文の最後） |
| 指数の帯 | 左端＝本日のセンチメント（大きな枠は廃止＝数字の二重表示をやめた）。8銘柄の価格・前日比は**カードと同じ `data`** から（`dow`/`nasdaq` を tickers に追加）。5営業日の折れ線は chart API |
| AI 投資判断 | 🚨 **アクション欄（積極買い/押し目買い準備…）と「価格目線も含める」を廃止**。根拠文は `sanitize_ai_reason()` が売買を勧める文を落とす（指示だけに頼らない）。表示名は短縮、AI に渡す名前は不変（`_test_translate_guard` が照合） |
| お金の流れ | 通貨の強弱（9ペア24h＝テクニカルアラートと同じ式）＋業種の強弱（`jp-rankings.json` に `breadth`/`sectors` を追加・5銘柄未満の業種は非表示・「東証の業種別指数とは別」と明記） |
| カード | 関連ニュース＋AIコメント＋ミニ見出しを廃止。項目名の折り返しを修正 |
| ヘッダー／ナビ | `brand_header(compact=True)`＝最終更新だけ。ナビ11個を 6＋5 の2段（`NAV_2ROW_CSS`・**gmn が作る7ページのみ**） |
| 不具合 | S&P500 が「▼0.00%」＝重複行。`_last_two_distinct()` で同じ値が続いたら遡る |

### ⏭ 残り
1. ✅ **残りのページも同じ枠に（`aa30204`・オーナー判断「共通の枠だけ」＝中身はそのまま）**。新規 `apply_site_frame.py`＝枠の単一の真実（ナビ6+5の2段・解説記事ヘッダーの標準形・ナビ11ボタン・広告の上下40px）。**update-market-news が毎回 `--all`**＝クラウドの記事レーンが崩しても次の実行で戻る（実測: 495本中ヘッダー187本・ナビ282本が標準外／166本は大量保有報告抜けの10ボタン）。生成スクリプト8本は `FRAME_STYLE_TAG` を import。コアページ見出しは補足行を外し「🕒 最終更新」に。テスト＝`_test_site_frame.py`（45項目）。`site-search.js` 経由は**やらない**（defer で後から縮む＝CLS 悪化）
2. ✅ **SVG 左はみ出し3本を修正・本番反映（`98a635a`・オーナーOK）**。枠の一括適用で本番側が変わっていたので、修正行だけを最新の本番版へ移植して送った
3. ✅ **広告②を DMM株に（`98a635a`・オーナーOK）**。部品は `inject_ads.build_block(["kabu"])`＝表示した1枚だけ計測。同コミットで「🔍 AIが導く、より深い市場分析へ」の画像カード4枚も撤去（オーナー判断「重くするだけ」・ナビと重複）。⚠️ 広告①（松井証券FX）は旧方式のまま＝PC/SP 両方の計測 gif が飛ぶ（素材が `CREATIVES` に無いため未移行）

## 🔧 2026-09-23: `mw check` の「SYNC_FILES 未登録」53件を解消（**未sync＝オーナーOK待ち**）

- **正体**: 53件すべてクラウド routine の公開記事（GitHub の初回コミット author=`Claude`／52件はリモートのクラウドスタブ `sync_to_github.py` に載っている／残る `guide-new-books.html` は SYNC_FORBIDDEN）。ミラー取り込みで手元に来た途端に誤検知になっていた。
- **`check_site_consistency.py`**（⚠️ **GATE_FILE**）: ①`CLOUD_PREFIXES` に `guide-tse-`/`guide-scam-`/`guide-company-` を追加 ②接頭辞の無い autodraft 記事・総目次は**台帳 `_cloud_ledger.txt` で判別**（名前の手書き列挙はしない）③SYNC_FORBIDDEN は未登録で正しい＝除外 ④**免責三層チェックのクラウド除外を撤去**（全記事共通の不変条件。apply_disclaimer.py は guide-*.html 全部が対象）。
- **`_pull_mirror.py`**: 取り込み時にリモートのクラウドスタブから `_cloud_ledger.txt`（ローカル専用・289本）を書き出す。取れなかった回は前回の台帳を残す。tse/scam/company と台帳掲載の記事も「リモートが真実」扱いに（今回の追加で新たに上書き対象になった手元の差分は0件で確認済み）。
- **`sync_to_github.py`**: GitHub に既にある `apply_disclaimer.py`・`fix_svg_overflow.py` を SYNC_FILES に登録（手元とリモートで内容が同一なのを確認済み）。
- **結果**: error 53→**0**。warning は 92 件。うち免責の三層に関するものが **52件**（クラウド記事の除外を外したので新しく見えるようになった分）。**45件は手元が古いだけ**（GitHub 側は三層になっている）→ `PYTHONUTF8=1 python _pull_mirror.py --apply` で消える。**7件**（signal-lab 040/041/060/070/071/079/099）は kinsho-v1 が3個以上あるのに `<footer>`/`<article>` を持たないマークアップ＝位置判定の限界で、免責が欠けているわけではない。
- **§④（ゲート改変検知）**: check_site_consistency.py を変えたので、翌朝の automation-health で §④ に出るかもしれない。**出ても想定どおり**＝この作業による変更。ただしオーナー PAT で sync した commit は author がオーナーなので、たぶん出ない。

## 🎉 2026-09-22: キュー駆動レーンを全て完結させ、サイト全体の品質を一括で底上げ

**この日の方針（オーナー判断）**: 「枯渇したシリーズはリサーチして続きがもうなければ閉じる。
その分を**話題の銘柄を深掘りするシリーズ**に回す。そのほうが情報として価値がある」

### ✅ 3レーンを完結させた（QUEUE_LANES は空になった）

| レーン | 結果 | 総目次 |
|---|---|---|
| scam（投資詐欺） | **全20回**（#20 family-rules を執筆） | `guide-scam-series-index.html` |
| autodraft（心理＆リスク管理） | **全63回**（題材を出し切り） | `guide-mindset-series-index.html` |
| tse（東証のしくみ） | **全18回** | `guide-tse-series-index.html` |

- ⚠️ **tse は題材がまだ10本以上残っている**（空売り規制・大量保有報告書・インサイダー規制・
  清算決済・指数の銘柄入替など）。「書くことが無いから」ではなく**「配分を変えるから」畳んだ**。
  復活させたくなったらこの事実から出発すること。
- routine 4本（tse-daily-auto / autodraft-article / autodraft-publish / scam-daily-auto）は
  **エージェントからは停止できない**（http_api 作成のため delete も update も拒否される）。
  **オーナーが claude.ai 側で停止した**（9/22 実施済み）。
- `check_automation_health.py` の `QUEUE_LANES` から3レーンとも解除。
  🔑 **レーンを畳んだら見張りからも外す**（足すときの登録と対の手順）。残すと毎朝必ず赤くなる。

### 🆕 COMPANY_GUIDE を改訂（第5回・2026-09-26 から適用）

1. **日本株3 : 海外株1**（旧「日米を交互」は廃止）。判定は機械的に＝直近3回のうち海外株が
   1回以上あれば今週は日本株。理由＝読者は日本の個人投資家で、海外株は口座・税制・時差の壁がある。
2. **§1② 「どのつながりの中にいるか」を新設＝このシリーズの新しい芯。**
   > オーナー「次にこれが来るとか上がるとか下がるとかじゃなくて、今人気のある銘柄の関連する銘柄は
   > こういうセクターだとか、こういうつながりがあるとか、そういうのが知りたい。上がる上がらないはなしで大丈夫」

   川上→川中→川下の工程をSVG1枚にし、その会社が立つ箱を色で示す。根拠はセグメント売上（一次情報）。
   前後の工程は**一般名まで**（「変電設備を作る重電メーカー」）。
   🚨 **新しく足した禁止**＝「次はこのセクターが来る」と書かない／**関連銘柄のリストを作らない**
   （社名を並べた瞬間に実質的な推奨）／「〜が崩壊したら〜が恩恵」と書かない／
   **つながり＝値動きの連動と読ませない**（節末に打ち消しの一文を必ず置く）。
3. **自己判断の強調**を §1② と §1⑥ の締めにも置く。つながりを扱う記事は「次はこれ」と読まれやすく、
   免責を形式的に置くだけでは足りないため。
4. ⚠️ §1 に項目②を挿入したので**旧②〜⑦が③〜⑧に繰り下がった**。手順書内の §1 参照11箇所は更新済み。
   旧番号のメモが残っていたらこの繰り下げを疑うこと。

### 🆕 広告を22本→376本へ（`inject_ads.py --all` を新設）

- 従来は POOLS に手書きした22本だけ＝**全496本の4.5%**しかカバーしていなかった。
- `classify()` が本文の語数で FX / 株価指数 / 個別株を判定してプールを自動割当。
- **貼らない場所**（`DENY_PREFIX` / `DENY_EXACT`）＝`guide-scam-*`（詐欺注意喚起の直下に口座開設広告は
  本末転倒）／`guide-signal-lab-*`（検証記事）／`guide-new-books.html`（routine が毎週再生成＝消える）。
- 🔑 **`update-market-news.yml` に `inject_ads.py --all` を組み込んだ。**手動運用だと新記事に
  永久に入らない（4.5%だった原因がこれ）。あわせて commit ブロックの `git add` を
  `guide-*.html` 全体へ拡張（従来はシリーズ物しか stage しておらず、生成しても push されなかった）。

### 🆕 免責の三層を全記事で揃えた（252本→496本・`apply_disclaimer.py` 新設）

- 発端＝**ゲートの死角**。雛形流用で作った記事が2層のまま `check_guide_draft.py` を GREEN で通過した。
- 🔑 **判定はクラス名ではなく位置で行う**（上部バナー／本文末／フッター）。このサイトは時期とレーンで
  マークアップが違い（`disclaimer-banner` / `kinsho` / class無しの `<p data-disclaimer>`）、
  クラス名で数えると「あるのに無い」と誤判定して二重に足す。
- 実装中に2回、自分で壊して直した: ①footer に既存文があるのに新しい div を足して**文が重複（40本）**
  → 既存要素に**目印だけ付ける**方式へ ②バナーを h1 行頭に入れたため `<main>\n\n<h1>` の形で
  **冪等性が崩れた** → **本文コンテナの開きタグ直後**に入れる方式へ。
- 再発防止で `check_site_consistency.py` に三層チェックを追加（warning）。
  ⚠️ これは `GATE_FILES` の1本なので §④「固定ゲートのroutine改変」が翌朝鳴る。**想定済み**。

### 🔧 SVGのはみ出しを 25件→6件（`fix_svg_overflow.py` 新設）

- まず切り分け: 33件中**11件は誤検知**。固定オラクルは **`transform` を一切見ていない**（grepで0件）ため、
  `rotate(-90,...)` や `writing-mode:vertical-rl` の縦書き軸ラベルを横長ボックスとして誤計算する。
- 直し方を2回変えた: ①`x` をずらす方式は**ファイルを破損させた**（長さの変わる置換を前から当てて
  位置がずれた）うえ、ずらすと図と衝突して別のエラーを生んだ → revert
  ②**viewBox の幅を広げる**方式。相対位置が変わらないので衝突しない。置換は後ろから当てる。
- 🚨 **viewBox の原点は動かさない。**オラクルは `viewBox="0 0 W H"` にしか一致しないため、
  原点を変えると**検査対象から外れる＝ゲート破り**になる。

### 🚨 過去の「訂正」自体が誤りだった（数字の扱いの教訓）

- `SCAM_GUIDE` に「2026-08-14訂正：旧記載『1,362万円』は割り算が合わない誤り」とあったが、
  **1,362.5万円は警察庁の公表値で正しい数字**だった。警察庁は**「既遂1件当たり」＝分母が既遂件数**。
  被害額797.9億円÷**認知件数**5,893件＝約1,354万円と一致しないのは当然（認知には未遂が含まれる）。
- 🔑 教訓を書き換えた: **「合わない＝誤りと即断しない。まず分母を疑う」**。
  書くときは分母をラベルで明示する（「既遂1件当たり（警察庁公表）」／「÷認知件数の単純計算」）。
- 同種: `guide-nisa.html` の SVG RED も**ゲートの誤検知**だった（CSSクラスで `text-anchor:middle` を
  指定しており、オラクルはインライン属性しか読まない）。記事側にインライン属性を明示して解消。

### ⏭ 残課題（次にやるならここから）

1. **アフィリエイト（アクセストレード）の審査結果待ち**。運営＝株式会社インタースペース（東証スタンダード
   2122）。通ったら SBI証券等の提携を確認して `guide-nisa.html` / `guide-nisa-ranking.html` へ差し込む。
   ⚠️ 登録URLは検索で出たものを踏まず、必ず公式トップの「新規パートナー登録」から。
2. **SVG 残り6件**（occlusion 4／text重なり1／回転の誤検知1）と**左はみ出し3本**
   （`algo-volatility` / `margin-balance` / `proverb-ri-wa-moto-ni-ari`）。
   左はみ出しは長い中央寄せキャプションで、viewBox拡張では直らない（原点を動かせない）。
   **文言を短くするか2行に割る編集**が要る＝機械では判断できない。
3. **9/26（土）の company 第5回**が新方式の初回。結果を見て手順書を微調整する。
4. **公開済み記事に公開前ゲートを当てると208件 RED**（SVG114/noindex 77/ナビ不足16/スラッグ重複6）。
   ⚠️ ただし `check_guide_draft.py` は**下書きの公開可否を判定するゲート**で、公開済み記事の
   健康診断用ではない（`guide-auto-*` の noindex は指標プレビューの仕様の可能性が高い）。
   **一律に「不具合208件」と受け取らないこと。**切り分けが先。
5. **この文書のサイズ。**本日 153KB → **63KB** まで縮めた（2026-08 以前の12セクションを
   `SESSION_ARCHIVE.md` へ全文のまま退避）。ただし CLAUDE.md の予算 **30KB にはまだ2倍。**
   残っているのは 2026-09 の15セクションで、うち ✅完了済みのものは次の機会に退避してよい。
   🔑 **引き継ぎ文書が太ると、次セッションが読むだけでコンテキストを食う＝引き継ぎの目的と逆行する。**
   「最近のものだから残す」ではなく「**次の判断に要るか**」で選ぶこと。

---


## 🚨 2026-09-11: 米CPI の発表日を1日ずらして載せていた（オーナー報告・修正済み）

- **症状**: オーナー報告「米CPIの発表は今日（9/11）なのにカレンダーは昨日（9/10）」。
- **事実確認**: BLS 公式は **2026-09-11(金) 8:30 ET**（＝9/11 21:30 JST）。bls.gov はクラウドから egress 遮断
  （CONNECT 403）なので WebSearch で独立ソースを突き合わせ、さらに **BLS 自身の最新リリースが "2026 M07
  Results"（7月分）のまま＝8月分は未発表**であることを確認して裏を取った。
- **原因＝曜日からの推測**。「CPI は火〜木」という思い込みで 9/10(木) と書いていた。**BLS は金曜にも出す。**
- **同じ誤りがもう1件**: 10月分＝誤 11/12(木) → 正 **11/10(火)**。9月分 10/14(水)・11月分 12/10(木) は正しい。
- **修正**: `generate_market_news.py` の `ECONOMIC_EVENTS_2026`（マスター）と `economic-events.json`（生成物）の両方。
  マスターの先頭に「**曜日や前例から推測しない。BLS/FRB の公式スケジュールで確認する**」と明記した。
- 🔑 **これは再発**＝`check_economic_events()` は 2026-07-02 の日付誤り事故（CPI 7/10等）を受けて作られたのに
  今回を拾えなかった。**曜日ヒューリスティクスだったから**（雇用統計=金曜／ECB=木曜）。
  🚨 **CPI に曜日ルールを足してはいけない**＝正しい金曜(9/11)を誤りとして弾き、誤った木曜(9/10)を通してしまう。
- **入れた歯止め**: `check_us_monthly_indicators()`（リンター §7）＝**曜日は見ない**。今日以降の各月について
  米CPI・米雇用統計が**ちょうど1件**あるか（欠落・重複）と、CPI が**対象月の翌月8〜16日**という粗い窓に入るかだけ検査。
  欠落・重複・窓外の3種すべて、わざと壊して発火を実測済み。
- ✅ **恒久対策＝一次情報との機械突合を新設**（`verify_economic_calendar.py` ＋ `verify-calendar.yml`、
  月曜 07:10 と毎月25日）。🔑 **Claude セッションからは bls.gov が egress 遮断されるが、Actions のランナーからは
  届く**＝検証できる場所で回すのが肝。
- **実地検証で2つの落とし穴を潰した**（1回目の実行で発覚）:
  ①月名の略記（`Jan.` `Sept.`）を受けておらず解析が1行しか取れなかった
  ②その1行が過去分だったため**比較0件なのに「✅一致」と出た＝沈黙の成功**。
  → 解析6件未満・今日以降の比較0件は**失敗扱い**にし、解析できないときは素のテキストをログに出すようにした。
- **2回目で BLS 公式13件×2指標を正しく取得**。今回直した2件（CPI 8月分=9/11・10月分=11/10）が
  **公式と一致することを機械で確認**＝修正が正しかったことの独立した裏付け。
- 📌 **過去分にも同種のずれが残っている**（公式 2025年12月分=1/13 に対し当方 1/15、2026年1月分=2/13 に対し 2/12）。
  過ぎた回なので直していない。**系統的に曜日から推測していた**証拠として残す。
- ⚠️ 毎月の `monthly-calendar-reminder.yml`（25日）で翌月分を足すときも、**公式スケジュールで確認してから書くこと**。
  FOMC・ECB は今回の検証の対象外（BLS 管轄外）なので、引き続き人/エージェントの確認が要る。

## 🆕 2026-09-10: FX証券会社のアフィリエイト広告を7本に掲載（オーナー指示）

- **指示**: A8.net の FX 広告タグ（234×60・`a8mat=4BC736+9U8XPU+25B2+61C2P`）を掲載してほしい。
- **実装**: 既存の `inject_ads.py` に `"fx"` 枠を追加（DMM株・DMM CFD と同じ仕組み）。冪等・`--dry-run` 既定。
- **掲載先＝FXが主題の常設解説記事7本**（オーナー選択）: swap-points／leverage／currency-risk／
  currency-hedge-cost／yen-carry-trade／bid-ask-spread／investment-tax。
  🔑 **速報記事は外した**＝時間が経つと読まれないうえ本数が増え続けるため。DMM枠とも重複させない。
- **法務の芯**: ①「広告」ラベルを必ず出す（景表法ステマ規制・2023-10-01 施行）②**本文に推奨文・煽り文言を
  足さない**＝広告主のバナーをそのまま出すだけ（金商法の誇大広告／投資勧誘に寄せない。FX はレバレッジと
  損失リスクの表示が特に厳しい）③`rel="nofollow noopener"` 必須。
- **検証**: サイト全体の広告ブロック30個すべてで「広告」ラベルと nofollow を機械確認。冪等（2回目0件）。
  `check_site_consistency.py` は変更前後で警告リストが完全一致＝新たな指摘ゼロ。
- **PC/SP 出し分け**（オーナーが PC 用 468×60 を追送）: PC＝`a8mat=...+61JSH`／SP＝`a8mat=...+61C2P`。
- **alt＝「JFX株式会社」**（オーナー回答）。⚠️ `guide-yen-carry-trade.html` には別の A8 広告
  （`aid=260523623427`・300×250・手置き）が先にあり、その alt も一度巻き込んだので元に戻した。

## 🚨 2026-09-10 夜: 広告の「見えていない側も読み込まれる」欠陥を発見・修正（ランダム表示へ）

- **発見の経緯**: オーナーの「ランダムで表示できませんか」に答える前に現状を Chromium で実測したところ、
  **PC 表示でも SP 用バナーが、SP 表示でも PC 用バナーが読み込まれていた**（バナー画像2件・1x1計測gif 2件）。
  旧方式は PC/SP 両方を HTML に書き CSS `display:none` で隠す形で、**ブラウザは display:none の `<img>` も読む**。
  → **表示回数が実際の約2倍で記録され、クリック率が実態の半分に見える**。報酬は減らないが広告主にも好まれない。
  DMM株・DMM CFD を含む**全22か所**で起きていた。
- **修正＝ランダム表示と同時に解決**: `inject_ads.py` を書き換え、記事には枠だけ置き、`mw-ads.js` が
  **候補から1つ選び、画面幅に合う素材だけを描画**する。素材の定義は `CREATIVES` 1か所で、JS はそこから自動生成。
- **候補の組み方**（オーナー選択＝「記事に合う複数社からランダム」）: FX記事＝JFX＋DMM CFD／指数記事＝CFD＋株／
  個別株・NISA＝株＋CFD／`guide-investment-tax`＝JFX＋DMM株（株もFXも扱う回）。
- **検証**（すべて Chromium 実測）: 20回読み込みで両社が出る／PC は 468×60・SP は 234×60 を正しく選ぶ／
  **1表示あたりの計測gifがちょうど1件**（修正前は2件）／JS 無効でも `<noscript>` で1つだけ。
  `check_site_consistency.py` EXIT=0・冪等（`--replace --dry-run` で0件）。
- ⚠️ **ローカル `sync_to_github.py` の SYNC_FILES に `mw-ads.js` を足すこと**（新規ファイル）。
- 🚩 **未決**: `guide-yen-carry-trade.html` は手置きの 300×250 広告（`aid=260523623427`）とランダム枠が並ぶ。
  手置き側を外すか残すかはオーナー判断待ち。
- ⚠️ **広告主名は未確認なので `alt="広告"`**。リンクを開くと成果地点の誤クリックになるため、こちらでは開いていない。
  会社名がわかれば alt に入れるとスクリーンリーダー利用者に親切（任意）。

## 🚩 2026-09-08: signal-lab レーンで **#089 の上書き公開事故**（記事1本が消えている・未修復）

オーナーから「前後移動ボタンの番号がおかしい」と報告を受けて発見。**ナビの不具合ではなくレーンの事故**。

- **何が起きたか**: `guide-signal-lab-089.html` は 9/4 に **FWD N=287** の記事として公開されたが、
  **9/6 の実行が同じファイル名に FWD N=296 の別記事を上書き**した（コミット `publish: guide-signal-lab-089.html`
  2026-09-05 21:40 UTC・842行入れ替え）。**9/4 公開版の本文はサイトから消えている**（git 履歴には残る）。
- **結果**: 公開順が #88(9/3) → #90(9/5) → #89(9/6) → #91(9/7) と番号が前後。さらに **#089 と #090 が
  どちらも「FWD N=296」の同題材**になっている。
- **台帳との不一致**: `signal-lab-ledger.md` の #089 は依然として **N=287・9/4公開**と書いてあり、実ファイルの
  中身（N=296・9/6公開）と食い違う。#090 は N=296・9/5公開。
- **ナビ側の対処（済）**: `apply_series_nav.py` の signal-lab だけ `"order": "number"` ＝ **公開日ではなく
  ファイル名の回番号で並べる**。読者は #88→#89→#90 と番号で辿るため。他シリーズは従来どおり日付順。
- ✅ **2026-09-08 に4件すべて対処**（オーナー指示「順番にやってください」）:
  ①**復元**＝9/4 版（`9839c8b`）を `guide-signal-lab-089.html` へ戻した。`guides.html` のカードは
  9/6 の実行に触られておらず N=287・9/4 のままだった＝復元で記事とカードが一致した。
  ②**番号の重複解消**＝復元により 9/6 の重複記事はサイトから外れた（git 履歴には残る）。中身は #090 と
  完全に同じ数値（FWD 53.4%／4H 65.1%／N=296）＝別番号を与える価値が無いと判断。回番号の重複0件を機械確認。
  ③**台帳**＝トラッカー表 089 行の参照先を `guide-signal-lab-090.html` へ訂正し、冒頭に「🚨 事故記録」節を追加。
  ④**歯止め**＝`publish_article.py` に上書きゲート（HEAD 版と `datePublished` が違えば中止・`--allow-overwrite`
  で解除）／`check_site_consistency.py` に `check_series_numbering()`（回番号の重複・ファイル名とタイトルの
  #番号の不一致）。**どちらも事故を再現して発火を実測済み**。
- 🔑 **なぜ気づかれなかったか**＝ファイル名が既存だったため publish_article の②〜⑤が全て no-op になり、
  カード・サイトマップ・SYNC が「既に登録済み」で素通りした。**no-op は成功ではない**という教訓。

## 🆕 2026-09-05: 読者要望に対応＝連続シリーズに「前の記事／次の記事」ボタン（232本）

- **要望**（読者メール）: シリーズを遡るのに毎回 guides.html へ戻るのが不便。記事下部に前後移動ボタンが欲しい。
- **実装**: `apply_series_nav.py`（決定論ツール・既定 dry-run・`--apply` で書き込み・冪等）。
  対象＝signal-lab 89／proverb 48／scam 13／tse 4／news 78 の **232本**。
  並び順は記事の JSON-LD `datePublished`（同日はファイル名）＝**人が順番を管理しない**。
  差し込みは `</main>` → `</div><!-- /container -->` → `<footer` の順に見つかった位置の直前
  （記事の骨格が3世代あるため。`</main>` を持たない signal-lab 060/070/071 で実測）。
- **自動維持**: `update-market-news.yml` に `--apply` ステップ＋シリーズglobの `git add` を追加（1日2回）。
  🔑 **新記事が出ると「1つ前の記事の“次の記事”」も貼り替えが要る**ので、公開時に1回書く方式では必ず腐る。
  だから publish 側ではなく**毎回全部を敷き直す**設計にした。冪等なので変化が無ければ差分ゼロ。
- **検証**: 鎖の整合性（全232本で prev/next が隣と一致・先頭/末尾のダミー表示）0件不整合／リンク686本すべて実在／
  `check_site_consistency.py` EXIT=0（警告37件は従来どおりの既存偽陽性）／Chromium 実測でPC・375px・ダークの3態OK。
- **2026-09-05 オーナー指摘で順序を修正**: 記事途中（関連記事の直前）にあった「📚 解説記事一覧に戻る →」を
  **シリーズナビの下**へ移設（近い範囲＝シリーズ内移動を先に、広い範囲＝サイト全体の一覧を後に）。
  対象64本（proverb 48／scam 12／tse 4。signal-lab と news はこのボタンを元々持たない）で、全64本が同じ
  `<div>` 1形だった（実測）ので決定論で移設。**判定はブロック除去より前**に行う＝2回目以降はボタンが
  ブロックの中にいるため（冪等性の要）。一覧リンクの行き先が guides.html そのものの記事では
  「シリーズの記事一覧を見る →」を出さない＝同じ行き先のリンクを2本並べない。
- **2026-09-05 オーナー指摘② 差し込み位置**: 末尾ではなく **関連記事と免責事項のあいだ**へ（免責は一番下が自然）。
  実装＝`tail_disclaimer_pos()`＝「そこから記事終端までが免責要素・コメント・閉じタグ・空白だけ」を満たす
  **最も早い**免責要素の行頭に入れる（中間バナーと末尾バナーが並ぶ signal-lab 型では中間の手前が返る）。
  直前のコメント専用行（`<!-- ③ 末尾バナー -->` 等）も巻き取る。免責は `<p>` 296個・`<div>` 357個の2形で
  **入れ子div は0件**（実測）＝非貪欲の要素正規表現で安全。
  ⚠️ 14本（signal-lab の古い型）は **免責が関連記事より前**にあるので該当なし＝従来どおり記事の最後に置かれる。
  これは正しい挙動（「関連記事の後」は保たれる）。
- ⚠️ **ローカルミラーが232本遅行する**。オーナー側で `_pull_mirror.py --apply` を回すこと。
  また `apply_series_nav.py` をローカル `sync_to_github.py` の SYNC_FILES に登録すること。

## ✅（2026-09-26 夜（4）で対応＝45枚に増えていたのを専用の欄へ移動）同時に見つかった別件 — guides.html の「🧮 計算ツール（常設）」に記事カードが21本まぎれている

- `cat-tools` セクションのカード23本のうち、実際の計算ツールは `guide-breakeven-calc` / `guide-goal-calc` の**2本だけ**。
  残り21本は 東証のしくみ4・投資詐欺・話題の企業・格言など、**新カテゴリの記事が誤ってここへ挿入されている**。
- 原因の見立て＝`publish_article.py` が `--category` に対応するセクションを見つけられないとき先頭セクションへ入れている。
  新シリーズ（東証のしくみ／投資詐欺から身を守る／数字で見る、話題の企業）に **guides.html のカテゴリ節が無い**。
- **未着手**（読者要望の範囲外なのでオーナー判断待ち）。直すなら ①guides.html に3カテゴリ節を新設 ②`publish_article.py`
  にカテゴリ未知なら**止める**ゲートを足す（黙って先頭へ入れない）の2点。

## 🆕 2026-09-05: 投資格言シリーズ完結（#50 総集編）＝ routine 停止は**オーナーの手作業が必要**

- `guide-proverb-series-index.html`（#50 総集編・48本のテーマ別総目次）が 9/5 に公開され、`PROVERB_LEDGER.md` に
  「🏁 シリーズ完結（48本✅ + #23⛔スキップ + #50🏁）」が記録された。キューは全消化。
- ✅ **`proverb-daily-auto`（`trig_01P8Jjut79fHWoiALk4mfuJQ`）は削除済み**（オーナーが対応。2026-09-10 に
  `list_triggers` 26件を確認＝一覧に無い・ID検索でも不在）。
  ⚠️ **エージェントからは停止できなかった**＝オーナーが画面（http_api）で作った routine は `update_trigger` が
  「エージェントは自分が作った routine しか変更できない」と拒否する（実測 2026-09-05）。
  📌 **教訓＝オーナー作成の routine は、エージェントが停止まで含めて段取りできない。**停止を伴う計画は
  最初からオーナーの手作業を1ステップとして見込むこと。**そして「やってもらう前提」で放置せず、
  次の機会に必ず実態を確認すること**（2026-09-10 まで未対応として案内し続けていた＝確認を怠った）。
- 放置しても実害は小さい（PROVERB_GUIDE §【キュー】#50 に「以後の実行は何もしない」＝キュー空で手順2が自動停止）が、
  毎日 10:12 JST に空回りしてトークンを消費するので止めるのが望ましい。
- 📌 **教訓＝オーナー作成の routine は、エージェントが「停止まで含めて」段取りできない。**停止を伴う計画は
  最初からオーナーの手作業を1ステップとして見込むこと。

## 🆕 2026-09-02 夜: 更新履歴に「2026-09-06 公開」の未来日付＝週次戦略の cron 遅延事故（修正済み）

- **症状**: index.html の更新履歴に `今週の投資戦略（9/7〜9/11）` が **2026-09-06 公開**として載った（オーナー報告）。
- **原因**: 8/30(日) 20:13 JST の `weekly-strategy.yml` が GitHub 側で約4時間遅れ、**8/31(月) 00:19/00:26 JST** に実行。
  `auto_weekly_strategy.get_next_monday` が「今日が月曜なら次週の月曜」だったため、8/31 のデータで 9/7 週の記事
  `guide-weekly-2026-09-07.html` を生成（同じ夜に正規の 8/31 記事も既にあった）。`build_weekly_history_item` は
  最新ファイルの週開始−1日を公開日にするので 9/6 になった。
- **修正（PR #7 に同梱）**: ①`guide-weekly-2026-09-07.html` を削除（sitemap/guides には未掲載・index のみ参照）
  ②`get_next_monday`＝月曜に走ったらその月曜（今週）を返す ③`generate_market_news._find_latest_weekly_article`＝
  週開始が「今日+1日」より先のファイルは候補にしない（防御）。マージ後は `generate_market_news.py` の push で
  update-market-news が自動起動し、index の履歴とバナーが 8/31 記事に戻る。
- ⚠️ 9/6(日) の次回実行で 9/7 記事が**正しく**生成されるので、削除したファイル名が復活するのは正常。

## 🆕 2026-09-02: scam のエスカレ3件をすべて解消（3本公開）＋ proverb 停止を予約

| slug | 結果 | 台帳の「最短ルート」との差 |
|---|---|---|
| investment-seminar | ✅ 公開 | **「条文確認のみで即公開可」は誤り**。無登録営業の罰則は令和8年法律第64号（2026-07-23 公布・**2026-08-12 施行**）で **第197条第1項第4号の3（10年以下の拘禁刑/1,000万円）・第207条第1項第1号（法人7億円）**に上がっていた。下書きは改正前条文。e-Gov 法令API の CurrentEnforced 版で確認して差し替え |
| crypto-scam | ✅ 公開 | 下書きの「2,148件・246.3億円」も、**台帳が示した修正値「6.7%・19.5%」も令和7年の数字**。警察庁 PDF 原本（2026-07-30 付）から 2026年上半期の実数へ全面差し替え。同じ「暗号資産送信型」でも全体/SNS型投資/ロマンスで数字が違う |
| recovery-scam | ✅ 公開（再執筆） | content-writer 再執筆 → Opus 監査①🔴黒2 → 修正 → 別 Opus 監査②🟢白 → 公開。監査①の「SNS型投資詐欺は特殊詐欺の外数」は旧定義の誤り（2026年から内数・原本に 26.7% 明記） |

- 3本とも `publish_article.py` で②〜⑤登録済み・台帳に ✅エントリ追記済み。番人の scam 残量は 3→6 になる
- 🔑 **学び＝法令の条番号と統計の区分は「要約」でなく原本で**。台帳の修正指示すら古かった。SOP に「e-Gov CurrentEnforced 版」「PDF 原本の該当段落」を確認日つきで書く運用を足すべき
- ⏰ **proverb-daily-auto の停止**＝9/5 に #50 公開を確認 → オーナーが routine を削除（2026-09-10 に不在を確認済み）
- ⚠️ 本セッションの成果物はすべて **ブランチ `claude/issue-check-do2bbk`**（main 未マージ）。マージ後に update-market-news が index/sitemap を再生成する。ローカル `sync_to_github.py` の SYNC_FILES に `build_edinet_yuho.py`／`.github/workflows/edinet-yuho.yml`／`guide-scam-{investment-seminar,crypto-scam,recovery-scam}.html` を追加すること

## 🆕 2026-09-02: 有報を Actions が取って置く（`edinet-yuho.yml`）＝日本株の週次エスカレを止める

**きっかけ**＝9/1 の初回で「EDINET API v2 が 401＝Subscription-Key 未取得」としてオーナー判断に上げていたが、
Secrets を実際に見ると **`EDINET_API_KEY` は登録済み**で、`edinet-holdings.yml` は 8/10 から20回連続で v2 を叩けていた。
**routine が読めないのは Secrets を持たないから**であって、キーの有無ではない。

**打ち手（fundamental-context.json と同じ型）**
- `build_edinet_yuho.py` ＋ `.github/workflows/edinet-yuho.yml`（平日 19:40 JST）→ **`edinet-yuho.json`**（SYNC禁忌・GitHub側生成）
  - 候補＝`jp-rankings.json` に直近14日で2回以上（§2-1 と同じ定義。登場履歴は JSON 自身が積む＝**routine の git log 遡りが不要**）
  - 有報（docTypeCode 120）の索引を**日付単位で毎日60日ぶんずつ遡って**積む（規約の「大量アクセス」回避。420日で完成＝約1週間）
  - 候補ごとに type=5（XBRL→CSV）から **事業等のリスク／沿革／事業の内容／経営方針／MD&A** の本文と
    **主要な経営指標等の推移**の数値を入れる。**本文は無加工**（HTMLタグ除去のみ）・60,000字で切って `truncated` を立てる
  - 登録＝`check_site_consistency` SYNC_FORBIDDEN／`check_automation_health` WORKFLOW_CHECKS（80h・warn。
    ⚠️ **`edinet-holdings.yml` も監視表に無かった**ので同時に登録）
- `drafts/COMPANY_GUIDE.md` §2-1／§2-2 を「JSON を読むだけ」に書き換え（旧・要オーナー判断の3択は撤回）
- ⚠️ **ローカルの `sync_to_github.py` の SYNC_FILES に `build_edinet_yuho.py` と `.github/workflows/edinet-yuho.yml` を足すこと**
  （クラウド側の sync_to_github.py はスタブなのでここでは足せない）

**実キー検証（同日・ブランチ上で2回実行・いずれも success）**＝2回目で索引 2,551社（120日ぶん）、候補5社のうち3社
（スクウェア・エニックスHD／北海道電力／九州電力＝いずれも第102期・第46期の有報 2026-06-23〜24 提出）の**本文5種と主要指標22〜23項目を取得できた**。
`missing` の2社（パーク24＝10月期・PPIH＝6月期）は索引が届けば取れる。JSON は約1MB（索引が主）。検証用の push トリガーは外した。

**次に見るもの**＝`edinet-yuho.json` の `index_complete` が true になる日（初回は workflow_dispatch で backfill 90日）、
9/5(土) 14:23 の company-weekly-auto が日本株を `companies` から書けるか。

## 📌 アクティブな宿題

## 2026-09-01（夜）Apple記事の出典URL補完／jp-rankings が4日間「静かに止まっていた」理由

### ① Apple記事（AAPL 第1回）の歴史年表に出典URLを補完 — `40cd0db`

**訂正から。**私（Claude）は前回「時価総額の金額が本文にある」「各種メディア報道という出典がある」と報告したが、
**それは審査途中の下書きを見ていた誤りだった。**コミット履歴が `11:26 A1-A5修正` → `11:36 auto-publish` の順で、
公開前にコンプラ／品質ゲートが両方とも直していた。**公開物を批評するときは公開後のコミットを取ること。**

実際に残っていた欠けは別で、年表3行が `Form 10-K` / `Form 8-K` / `Form 10-Q` を**名前だけで引用**していた
（提出日・確認日はあるがリンクが無い）。新設の機械チェック⑧「歴史年表の全行にURLがある」なら赤くなる。

EDGAR から正確な文書URLを取り、3本とも 200 を実測してから貼った。結果 **年表11行すべてにURL**（URL無し0件）。

- 10-K（2025-10-31提出）`https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm`
- 8-K（2026-07-30提出）`https://www.sec.gov/Archives/edgar/data/320193/000032019326000018/aapl-20260730.htm`
- 10-Q（2026-07-31提出）`https://www.sec.gov/Archives/edgar/data/320193/000032019326000020/aapl-20260627.htm`

📌 **ルーティンが生成した記事をローカルで直して同期する前例**＝`guide-signal-lab-00N.html` と同じ扱い。
`SYNC_FILES` に `guide-company-aapl-apple.html` を追加した。

### ② 同期の巻き戻し防止ガードが実際に効いた（設計の実証）

押す前に同期対象292件を本番と突き合わせたら、**ローカルが本番より古いファイルが7件**あった
（`guides.html`・`generate_market_news.py`・`check_site_consistency.py` 等＝**ルーティンがGitHub側に直接書いたもの**）。
うっかり全同期していれば Apple記事の一覧カードごと巻き戻すところだった。

🔑 **このリポジトリは git ではなくAPI同期なので、「ローカルが常に最新」は成り立たない。**
ルーティンが本番に直接書く以上、**ローカルは構造的に遅れる**。
`sync_to_github.py` の「GitHub側が前回sync後に更新されています → push 中止」が正しくその7件だけを止め、
私の1件だけを送った。**このガードを `--force` で黙らせないこと。**

### ③ jp-rankings.json が 8/29 から止まっていた理由＝**遅すぎる実行は1営業日古いデータしか取れない** — `14a17c3`

**コードのバグではない。**ワークフローは毎回 `success` で、コミットもしていた（8/31分の遅延実行も
`jp-margin.json` は更新している）。動いていなかったのは `jp-rankings.json` の中身だけ。

過去14回の実行ログを全部読んで `asof` を並べたら、**実行時刻と鮮度に強い相関**が出た:

| 実行時刻(JST) | 取得できた asof | |
|---|---|---|
| 08-25 17:53（定刻） | 2026-08-25 | 当日 ✅ |
| 08-26 17:21 / 17:55（定刻） | 2026-08-26 | 当日 ✅ |
| 08-29 16:23（手動） | 2026-08-28 | 当日 ✅ |
| 08-28 03:24 / 04:02（深夜） | 2026-08-26 | **1営業日古い** |
| 08-29 04:34 / 05:09（深夜） | 2026-08-27 | **1営業日古い** |
| 09-01 00:24 / 01:06（深夜） | 2026-08-28 | **1営業日古い** |

🚨 **直感と逆。**「クローズから時間が経つほど確実」ではなく、**深夜(00-05時 JST)に流れると必ず1営業日古い。**
そして古いデータは前回と同じ内容になるので `git diff --cached --quiet` が真になり、
**「No changes.」で静かに終わって success として記録される。**4日間止まっても誰も気づかない壊れ方。

原因は GitHub の schedule 遅延（16:40/17:10 JST 設定に対し実測5〜8時間遅れ）。
9/1分は 20:47 JST 時点でまだ発火すらしていなかった。

**打った手:** cron を夕方帯に4本へ（＋18:10 / 19:10 JST）＝深夜に落ちきる前に1本当たる確率を上げる。
⚠️ **確率を上げるだけで保証ではない。**確実性が要るなら外部スケジューラから `workflow_dispatch` を叩く構成へ
（ai-tsukaikata 側も同じ結論に到達している）。

**手動実行の結果:** 2026-09-01 21:18 JST に workflow_dispatch → `asof 2026-09-01`（395銘柄・取得失敗5＝カバレッジ99%）を取得してコミット `25dc30e`。本番の jp-rankings.json も `asof 2026-09-01` に復旧したことを raw で実測。

📌 **company レーンの日本株候補選定は jp-rankings を読む**（14日で2回以上）。ここが止まると候補選定が静かに劣化する。

### ④ 私のミス: 同じ壊し方を2回した（`open(p,'wb')` の先評価）

`open(p,'wb').write(s.encode('utf-8'))` と1行で書き、**open が先に評価されてファイルを0バイトにし**、
その後 `encode` が例外で落ちた（絵文字をサロゲートペアのエスケープで書いたため）。
`jp-rankings.yml` が 2217バイト → 0バイトになり、GitHub の contents API から復元した。

🔑 **必ず `data = s.encode("utf-8")` を別の行で確定させてから `open(p,"wb")` を呼ぶ。**
🔑 **絵文字は `\uXXXX` で書かない。**リテラル文字で書くか、ヒアドキュメントのスクリプトファイル経由にする。


### ⑤ ローカルと本番の突き合わせ（reconcile）— 298件すべて一致させた

②で見つけた「ローカルが古い7件」を揃えた。**うち1件は逆向きで、本番のほうが誤りだった。**

| ファイル | 向き | 中身 |
|---|---|---|
| `generate_market_news.py` | 本番→ローカル | 9/1公開分の更新履歴19行 |
| `guides.html` | 本番→ローカル | 新着カード198行（Apple記事含む） |
| `drafts/idea-tested-slugs.txt` | 本番→ローカル | 8/24のバックログ一括登録13行 |
| `robots.txt`・記事2本 | 本番→ローカル | 改行/コメント文言の差 |
| `check_site_consistency.py` | **ローカル→本番** | **SYNC禁止リストの5行**（下記） |

🚨 **クラウドのルーティンがローカルの変更を静かに巻き戻した実例。**

- `1e60e2c4`（8/31 08:28 JST）＝ローカルから `economic-events.json` / `earnings-calendar.json` を
  **SYNC禁止リストに追加して push**（どちらもGitHub側のワークフローが生成する＝ローカルからpushしてはいけない）
- `fe45c502`（**その23分後**）＝**記事公開ルーティン**「リバランスとは何か 公開」が、
  **その5行だけを削除**（追加0・削除5）。記事公開に無関係な変更＝**古いクローンを書き戻した lost update**

**この向きは機械では判定できない。**同期ツールの「GitHub側が新しい＝ローカルが古い疑い」は正しい既定だが、
**時刻の新しさは正しさではない。**取り込む前に「本番側の変更が何だったか」をコミットのパッチで見ること。
今回は `--force` で正しい版を戻した（`908e667`）。⚠️ **同じ巻き戻しは再発しうる**——
ルーティンが古いクローンから `check_site_consistency.py` を書き戻す限り繰り返す。次に消えていたら、
消したコミットのパッチを見てから戻すこと。

**ミラー遅行も同時に解消:** `_pull_mirror.py --apply` で **53本**取り込み（ローカルに無い36本＋古い17本。
news 25 / signal-lab 9 / proverb 5 / auto 2 / その他12）。うち6本が `SYNC_FILES` 未登録だったので登録した
（`guide-index-vs-active` / `guide-rebalancing` / `guide-regret-aversion` /
`guide-scam-phishing-account-takeover` / `guide-shareholder-benefits` / `guide-trade-journal`）。

📌 **`_pull_mirror.py` は `guide-*.html` のクラウドレーン専用**で、今回の7件はどれも対象外だった
（`guides.html` は `guide-` で始まらない・`.py`/`.txt` は対象外・記事2本は `CLOUD_LANES` 外）。
**汎用の reconcile はまだ道具になっていない。**次に同じことをやるなら、
`SYNC_FILES` 全体を対象に「本番が新しい候補を出す→パッチを見せる→選んで取り込む」道具を作るのが早い。

**最終状態: `SYNC_FILES` 298件すべてローカル＝本番、`_pull_mirror.py` も「ミラーは最新」。**


### ⑥ `_reconcile.py` を作った（⑤の手作業を道具にした）

⑤でやった突き合わせは全部手作業だった（tree APIを叩いて sha を比較し、コミットのパッチを見て向きを決める）。
**このリポジトリでは routine が本番へ直接書く＝ローカルが遅れるのは構造的**なので、恒久ツールにした。

- **ローカル専用**（`_`接頭辞＝SYNC禁止）・既定 dry-run・`--apply` で取り込み・上書き前に `_reconcile_backup/` へ退避・冪等
- 判定は3つの sha: **L**=ローカル / **R**=本番 / **B**=`.sync-cache.json` の `remote_sha`（前回sync時点の本番）
  - `L != R` かつ `B != R` → **取り込み候補**（前回sync後に本番が動いた）
  - `L != R` かつ `B == R` → **ローカルが新しい**（push候補・取り込まない）
  - `B` 無し → 判定不能（fail-open）／ローカルに無い → 欠落
- 🚨 **主目的は「取り込むこと」ではなく「向きを間違えないこと」。**取り込む前に本番側のコミットを表示し、
  **追加0・削除のみのコミットに「⚠️ 巻き戻しの疑い」を付ける**（`--patch` でパッチ本体も表示）

**実データで検証済み。**`check_site_consistency.py` を候補に見せかけて走らせると、履歴が⑤の物語そのままに出た:

```
908e667d 2026-09-01T12:40:30Z  +5/-0  chore: sync 1 files from local
fe45c502 2026-08-30T23:51:02Z  +0/-5  feat: 新記事「リバランスとは何か」公開   ⚠️ 追加0の削除のみ＝巻き戻しの疑い
1e60e2c4 2026-08-30T23:28:21Z  +5/-0  chore: sync check_site_consistency.py from local
```

ローカルだけ変えた場合に `push候補` と出ることも実測で確認（`robots.txt` で試験→復元済み）。

⚠️ **`_pull_mirror.py` は残す。**役割が違う——あちらは `guide-*.html` のクラウドレーン（記事ミラーの遅行）専用で、
`SYNC_FILES` 全体は見ない。⑤で漏れた7件はどれも `_pull_mirror.py` の対象外だった。

---

<!-- SESSION_HANDOFF スリム化（2026-08-06）で退避 -->

## 📦 2026-08-08 退避（ブランド色 Phase 1 の落とし穴・詳細）

> **「名指しの形が実体と違う」3種の全文**（記事は塗れているのに一部だけ旧色、という気づきにくい壊れ方）:
> ①生成スクリプトの CSS は f-string ＝**波括弧が二重** ②色は CSSブロックでなく**要素の `style` 属性**にも書かれている
> ③クラウドの新テンプレは **CSS変数 `var(--accent)` 経由**。いずれも `fstring_form()`／インライン見出しルール／
> 変数ルールで**コード側に解決済み**。疑うときは「どこに書かれた色か」を先に数える
> （`<style>`内 / f-string内 / style属性内 / CSS変数）。
> h1 の font-size 実測内訳＝1.95rem 180本／1.85rem 51本／1.8rem 47本。

## 📦 2026-08-06 退避（完了節の圧縮残骸・旧入口ナラティブ）

> ### 📚 7/31 夜の3件の要約（全文は【2026-08-01 退避】節）
> - **(d)** DOCTRINE 予算を 30/36KB へ改定（オーナー承認・根拠は `_doctrine_check.py` の `DOCTRINE_WARN_KB` 直上コメント）
> - **(e)** 仮説3本（Q10/Q24/Q27）は走らせる前に設計が成立しないと判明して全て未実行。恒久対策＝`_precheck_feasibility.py`。
>   Q24 の前向きtracker登録だけがオーナー判断待ち（変種9本 or 主張1本／チェックポイントN）→ **宿題表 #10 へ昇格**
> - **(f)** 不要物の棚卸し＝ほぼ何も無かった（11件21KB削除）。価格キャッシュは消さない（Yahoo遡及上限超は再取得不能）→ **絶対遵守へ1行移設**
>
> ### ✅ (a) 為替介入＝記事公開で決着（8/3・ライブ確認済み・全文は【2026-08-05 退避】節）
> 持ち越す教訓1つ＝**外挿の適用限界を🔴で自己申告する型**（独立Opus監査3巡で私の誤り4件を捕捉。うち最重要は
> **n=7の標本に協調介入が1件も無いのに外挿**した件）は速報記事へ横展開する価値あり。
> **(b) Search Console の404レポート**＝優先度低（7/31 に全288ページ再監査済みでサイト内404はゼロ）。
> 残るのは再クロール待ち/外部被リンク/削除済みのいずれか＝別のサイト内URLが載っていたらそれだけが未知の穴。
>
> ### (c) 日本株の蓄積（圧縮前の全文・handoff には1行要約を残置）
> 23営業日/1,053行・カバー率95.8%。日数ゲート(≥20)は達成だが各群N≥100は H2/H5 の2つだけ＝本検定は事前登録どおり自動見送り中。
> ゲート到達は10月中旬目安（0.5%差の検出に78営業日・旧「8月上旬」は誤りで訂正済み）。人がやる作業はゼロ。
> 7/23の永久欠測は `jp_open_logger.py` を直近5営業日巡回へ修正して解決＝タスク設定でなくコード側で吸収するのが正しい。
>
> ### ⚠️ 夜の回線輻輳は「日による」
> `api.github.com` は IPv4 のみ。決めつけず `Test-NetConnection api.github.com -Port 443` で実測してから判断
> （詳細=auto-memory `reference_github_api_ipv4_congestion`。押し込みは `sync_to_github.py --batch`＝ルール表参照）。
>
> ### 🔜 旧「次セッションの入口」ナラティブ（2026-07-27 22:20 時点）
> 在flight（未完了で手が止まっているもの）はゼロ。7/27 は Q33〜Q43 の11本＋夜に Q44登録・トラッカー実バグ修正・
> 日本株4本を着地させた。明朝いちばんに見るのは1つだけ＝「Issue が来ていないか」（`check_automation_health.py` §⑥ が
> 09:30 に自動判定）。→ **その後 Issue 無し＝Q35の3件＋Q44 のトラッカー登録は成功で決着済み。**
>
> ### （記録）CLAUDE.md スリム化（2026-08-06・予算32KB内へ）で削った逸話
> - robots.txt 手動編集の消滅実例（原文）:「実例＝2026-06-05 23:48 手動追加→7分後の Actions で消滅、以後~2か月不在なのに CLAUDE.md は「Disallow 済」と書いていた（文書だけ直しても意味がない典型）」
> - robots 実測記録: 遮断3対象（/drafts/ 78本・/memory/・直下.md 21本）は 2026-08-01 実測で live HTTP 200／sitemap 235 URL に .md 混入0
> - ほかは重複の解消のみ＝jp-rankings / news-ticker の表セル詳細（SYNC禁忌節と同文）・更新履歴の旧 push-out 手順（2026-07-28 に誤りと訂正済みの残骸）・ナビ10ボタン化の経緯（2026-06-15）
>
> ### （記録）handoff から除去した旧 declutter コメント3本
> - 2026-07-27 22:20: 7/27の完了節6本（⓪-💰Q42/Q43コスト構造・⓪-🧱建玉/出口/損切り4本・⓪-🚪Q36出口・⓪-⚪B2信頼度・⓪-🎯Q34レジーム・⓪-📐Q33週足ピボット）を SESSION_ARCHIVE.md へ退避
> - 2026-07-28: 7/26完了節3本（⓪-🔒コンプラ／⓪-⏱デイトレ準備／⓪-⏭自社株買い見送り）を【2026-07-28 退避】へ移動。退避前に本文へ埋もれていた未解決2件を宿題 #7・#8 へ昇格済み
> - 2026-07-27: 7/26完了9節（FXism数式確定/保留29件棚卸し/declutter+キュー予算/Q31/Q30/Q29/watch10件/autopublishキュー/完了4件）を【2026-07-27 退避】へ移動

<!-- SESSION_HANDOFF スリム化（2026-07-31）で退避 -->

## 📦 2026-07-30〜31 完了節（2026-07-31 退避）

> ### ✅ ① クラウドレーン記事125本に行長CSS注入 — **完了（7/30 20:33）**
> 1コミット `05142936` で125本。Contents API で実測5/5にマークあり。
> ⚠️ **教訓＝直後の冪等再確認は raw を使うと嘘をつく**（CDNキャッシュで「未適用0件」と出た）。
> 書き込み直後の検証は **Contents API**（`?ref=main`）で行うこと。
>
> ### ✅ ② `generate_market_news.py` のタップ領域CSS — **完了（7/30 21:37）**
> `#mwTickerFilters button` / `#tools a` / `#theme-toggle` / `#ss-btn` を44pxへ。commit `24944cd`。
> **reconcile を機械化した＝`_apply_tap_targets.py`（冪等・dry-run既定）**。手で乗せ直すと事故るため。
> 定石：リモート取得 → ローカルを置換 → `_apply_tap_targets.py --apply`（構文チェック内蔵）
> → 双方向 diff で照合 → `mw check` → `PYTHONUTF8=1 python sync_to_github.py --force`。
> **双方向 diff が要点**＝「合成 vs リモート＝CSS6行の追加のみ」かつ「合成 vs 旧ローカル＝履歴4行の
> 取り込みのみ」を確認すれば、クラウドの追記を消しても自分の編集を失ってもいないと機械的に言える。
> `update-market-news.yml` は `on: push` の `paths: generate_market_news.py` を監視しており、
> **generate_market_news.py だけを直す場合は push で自動起動する**（実測）。
> ⚠️ **ただし新記事を公開するときは 8ステップの⑦（手動 trigger）を省略してはいけない**（7/31 実測）。
> sync は SYNC_FILES 順に**1ファイルずつ commit**するため `generate_market_news.py` が記事より先に
> push され、**on:push が「記事がまだ存在しないツリー」で走って sitemap から記事が漏れる**。
> 起動は `python mw.py trigger update-market-news.yml`（**`.yml` を付けないと 404**）。

> ## ✅ 2026-07-30 夜に完了＝Search Console「404」の解消と恒久対策
>
> **発端**＝Search Console の「ページがインデックスに登録されない新しい要因：見つかりませんでした(404)」。
> sitemap 226URL に幽霊は0件・guides/index のリンク切れも0件で、**全284HTMLの本文内リンクを
> 実ファイル705件と突合**して初めて6件出た。**参照元は全部クラウド自動公開レーン**：
> 4件はハルシネーション（`guide-boj-policy.html`／`guide-bigtech-earnings.html`／7/15のIBM記事＝
> 日付ゲートで公開が止まった日を後続2記事が「あるもの」として参照／未公開の格言）、
> 2件はパス取り違え（`guide-contact.html`＝正しくは `contact.html`）。
> → `_fix_broken_links.py`（ローカル専用・冪等）で1コミット `ed65f396`。代替がある物は差し替え、
> 無い物は related-card ごと削除／本文中はアンカーだけ外して文章は残す。
>
> **恒久対策で踏んだ落とし穴が2つある。同じ間違いをしないこと：**
> 1. 最初 `check_guide_draft.py` にだけ検査を足したが、**このゲートを通るのは autodraft/signal-lab/
>    bookwatch だけ**で、実際に404を作った **news レーン(5件)と proverb レーン(1件)は素通り**だった。
>    → **全レーンが必ず通る関門は `publish_article.py`**。ここに `check_link_gate` を置いた（commit 338cf35）。
>    判定ロジックは `check_guide_draft.internal_link_check` に一本化（基準の二重管理を避ける）。
> 2. 素朴に実在チェックすると **217記事中217件がRED＝自動公開レーン全停止**になる。
>    ナビ10ボタンが全記事から `political-feed.html`／`youtube-summary.html` を参照しており、
>    この2つは**SYNC禁忌＝ローカルに存在しない**ため。→ `CLOUD_GENERATED` ホワイトリストで除外し
>    **217件→5件**（残5件もミラー遅行で、クラウド実行時は誤検知ゼロ）。
>    **新しいゲートを足したら必ず既存全記事で誤検知率を実測すること。**
> テスト＝`_test_guide_link_check.py`(20件)＋`_test_publish_link_gate.py`(7件・`--dry-run`で実起動)。
>
> **📌 「sitemap に54本が未掲載」は誤認だった（7/31 訂正）**：**不具合ではない**。
> `is_noindex_slug()`＝`guide-auto-*`／`guide-weekly-*`／`guide-monthly-report-*`／`NOINDEX_SLUGS`
> （AdSense再申請前に薄い日付フラッシュを noindex 統合した分）による**意図的な除外**で、
> **未掲載55本のうち54本が説明できた**（残る1本は当日公開の記事＝下記の push 順序が原因）。
> CLAUDE.md の「全 guide-*.html を自動収集」は正しい。
> ⚠️ **教訓＝生の差分だけ見て「漏れ」と判断しない**。未掲載を見つけたらまず `is_noindex_slug` に通す。
> 監査スクリプトの型は「除外ルールの単一ソースを import して、説明できない分だけ残す」。

> ## ✅ 2026-07-30 に完了してライブ反映済み
>
> **サイトデザイン改善（スマホ/PC）** — index の並べ替えと読みやすさ。すべて実測値：
> AI判断への到達 3.5→**1.9画面**／市場カード 5.0→**3.5画面**／A8広告① 3.3→**1.7画面**（動かさず前進）
> ／記事の1行 70字→**40字**（PC・116本）／タップ44px未満 51→**35個**／13px未満の文字 132→**53個**
> ／横スクロール0／ページ長は B3 の代償で 14.4→15.5画面。
> 手段＝`_apply_index_reorder.py`（並べ替え・冪等）＋ 共通CSSに `html{font-size:17px}`（rem基準を
> 上げてインライン168箇所を触らずに底上げ）＋ `_apply_readable_width.py`（記事へ `max-width:40em`）。
> ⚠️ **全部を44pxにしてはいけない**。WCAG 2.5.8 は文中リンクを除外しており、残21個中13個が該当。
>
> **図解の破綻を是正** — `guide-signal-anatomy.html` の実測で3つ発覚：BBが平行チャネル（幅の
> 最大/最小 **1.04倍**）／中心線なし／**足が x=390 で終わるのにバンドは x=480**（83px）。
> → `_gen_bb_panel.py` で**計算して座標を出す**方式へ（幅比3.01倍・−2σ貫通・RSI26点を価格と
> 0.05px精度で整列）。本文の「−2σタッチで発火」「RSI30割れ→反発」を図が満たすことを**seed採用条件**に
> 入れてある（満たさない図を出さない）。差し込みは `_apply_bb_panels.py`（冪等・dry-run既定）。
> **目分量で描くと必ず平行になる。今後チャートは計算で出す。**
>
> **公開ゲートに2検査を追加** — `signal_lab_verify.py` に `text_occlusion_check`（不透明図形に
> 文字が隠れる）と `band_parallel_check`（バンドが平行＝σ非連動）。`check_guide_draft.py` に接続済。
> 既知欠陥6ケースで陽性・陰性とも検証。既存 `text_overlap_check` は text同士しか見ておらず素通りしていた。
>
> **Codex 連携を確立** — `AGENTS.md`（プロジェクト＋`~/.codex/` グローバル）を新設。
> `§0 ENCODING` を **ASCIIのみ**で書いてあるのが要点：CP932で読むと日本語が全滅する
> （実測で CLAUDE.md が2,400文字化け）ため、化けても読める形で「UTF-8で読み直せ」を先頭に置いた。
> 呼び出しは `codex exec -s read-only --skip-git-repo-check -C <dir> -o <out> -` に**stdinでプロンプト**
> （引数渡しは PowerShell が引用符で分断する）。バイナリは `.codex/config.toml` の `CODEX_CLI_PATH`
> から引く（パスにバージョンハッシュが入るので更新で壊れる）。`.git` が無いので `codex review` は不可。
> **分業の実測**＝Codex はコードレビューで私の正規表現の退行を検出、図解2ラウンドともラベル配置は
> Codex の方が正確（私は衝突1件と2件を出した）。「私が設計/Codexが実行」ではなく
> **「私＝診断・仕様化・検証の設計／Codex＝明文化された仕様の実装」**。
> 両者とも自分の描画結果を見られないので、**測定ゲートが本質**。

---

<!-- 2026-07-24 DOCTRINE §3スタブ化第3弾の退避行（要点はDOCTRINE §3スタブ行・数値の真実はsummary JSON） -->

## 📖 DOCTRINE §3退避行（2026-07-24 第3弾）

| 仮説 | 結果の要点 | 出典 |
|---|---|---|
| アクルーアル(Q17-A2) | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| 祝日前プレミアム(Q19) | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| 複合アレンジD(Q20 グレアム防御×PEG) | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| 出来高/人気×成否(Q21) | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |

### 旧🌗押し目買いブロック（§1bから2026-07-24退避＝トラッカー版昇格で§1へ統合）
- 全53件 54.7%・4h限定17件 76.5%（CI53〜90%・+0.784R）＝有望だが小N・銘柄偏り確認中 [src: research/trend_gate_report.md]
- FXへの移植は不支持（及川H-O3で両期間マイナス）[src: research/oikawa_fxism_methods.md]

### 旧🏅index_long_liveブロック（§1から2026-07-24退避＝7/23降格・要点はDOCTRINE §1に記録）
- 前向き: 勝率57.9%（70/121）・avgR +0.35・R-CI[0.055, 0.645]（remote: tracker@GitHub 7/5）
- BT軸は不合格: 20年holdout（2021+）avgR +0.05・CIが0を跨ぐ＝「今のレジームのエッジ」として扱っていた

### 旧金ラボQ8詳細（§2から2026-07-24圧縮退避）
- Q8✅(7/11解錠・1回限り): ①複合トレンド×低ボラ＝Sharpe 0.63・PF 1.9332（コスト2x=0.599ボーダー）
  ②多数決モメンタム×ボラ目標10%＝Sharpe 1.023・PF 6.0558（コスト2x頑健・valid→holdout改善）[src: research/gold_backtest/RESULTS.md]

### TT3旧詳細（§1bから2026-07-24圧縮退避）
- 旧screen値: train diff60 +0.6673（p60 0.0087・n=40,614）／holdout +1.3883（p60 0.0003・n=27,141）・blowupも対照より低い [src: _jp_turtle_summary.json]
- 7/8監査: ①窓の重なり→ブロックbootで train p 0.593／holdout p 0.305＝非有意 ②同日対照で train -0.54%（符号反転）／holdout +0.56%(ns)＝強気相場露出の疑い濃厚（15仮説中1本合格→監査後0本相当）
- 前向き継続（2026-07-07稼働・N=0/300）。7/8に検定もブロックboot(L=70)へ改定（出目未見のクリーンな厳格化・queue Q7補遺）

<!-- 2026-07-24 退避分(7/21完了節=全✅。要点はauto-memoryとDOCTRINE反映済。未完引き継ぎ=newsレーン30本ダークモード欠落のみhandoffに1行残置) -->

## 📦 7/21完了節（2026-07-24 退避）

- **⓪-7/21完了✅（7/20夜計画①〜④を全消化）**: ①06:10確認=tracker51仮説・`state_*`5本出現（edge3=holdout_pass True/gate2=False・正直記録どおり）・コンボ3本tracking・index_long_live=promoted N221（CP240接近＝今週strike2→降格見込みの想定内） ②**特別記事公開=`guide-indicator-combos.html`**（🧪AIシグナル研究日誌・独立Opus監査🟢白/黒ゼロ・数値は全部コード突合＝BT18,099件13,044/5,055・SVG3枚・ライブ200/index履歴/guidesカード確認済み） ③**「↑上に戻る」一括適用完了=`apply_back_to_top.py`新設**（単一ソース=generate_market_news.pyのBACK_TO_TOP定数をregex抽出・SYNC入り静的HTML104本へ冪等注入・番人に欠落warning追加・クラウド生成記事はテンプレGitHub側のため対象外。guide-investment-booksはbook-watch更新でstale→reconcile→--force定石で解決・ライブ確認済み） ④**Q21事前登録=出来高/人気×シグナル成否**（queueにSHA凍結・出目未見。H-V1=相対出来高3バンド×非FX9銘柄BT／H-V2=news_count 0 vs ≥3ライブ。可用性確認済み=news_countフィールド有・Yahoo日足出来高は非FX9で取得可）。
- **⓪-人気度 7/21午後✅（オーナー発案「人気銘柄の見分け方」→実装決定）**: **公開=🔥人気急上昇TOP20**（`build_jp_rankings.py`=Yahoo取得7d→3moに拡張・relvol=当日出来高÷直前20営業日平均・売買代金10億円フロア＝薄商い/軽い玉を公開面から排除・`hot`キー追加）＋`generate_market_news.py`の`build_jp_rankings_section`に全幅ブロック描画（「計測であり推奨でない」注記・過熱飛びつき不利の教育文・罠フラグは掲載しない=オーナー決定）。ローカル実走✅（人気1位リコー2.3倍・60行描画・モバイルCSS流用）。**✅ライブ初回確認済み（7/21夜）**＝定時2回(19:09/19:33 JST=cron遅延)がsync(19:45)より先に走り旧コード実行→大引け後20:30に手動trigger(jp-rankings→update-market-news)で解決・ライブ69,916字/hot20件/1位リコー2.3倍=ローカル実走と一致/注記・教育文表示確認。**📝発見=jp-rankingsのcommitはon:pushを発火しない**（GITHUB_TOKEN pushはon:push非発火の仕様・従来は遅延した夕方定時runが偶然カバー＝CLAUDE.mdの「即再描画」記述と実挙動がズレ。実害=反映が定時run待ちになる程度・対処要否はオーナー相談）。**非公開=Q22事前登録**（罠フラグ=(F1出来高スパイク≥5∨F5回転異常≥8)∧F2急騰≥25%/5日・F4軽い玉層別・F6ブームバスト前科・fwd20同日クロスセクション差・SHA凍結済み出目未見。「仕手の断定」は板/ティック無しで不能＝「仕手的形状の劣後」を検証。ロガー不要と判断=全フラグがレイクから遡及計算可能・材料なき急騰のニュース条件だけ将来のライブ蓄積で別Q。合格したらmw screen非公開列→サイト公開は弁護士後）。
- **⓪-EVアップ 7/21夕✅（オーナー承認「お薦め順で」＝①1d拡大②mw size実装済み・③EA修正は次のEAセッション）**: ①**1dスキャン8銘柄拡大**（`SYMBOLS_1D_EXTRA`=HG銅/PLプラチナ/NG天然ガス/ZN米10年債/ETH/DAX/HSI/SOX・Yahoo日足可用性確認済み・^SOXは出来高無し=出来高系検出器は自然不発）。**1dレーン限定**（4h/1hメールは18銘柄のまま）＋**tracker側`LEGACY_UNIVERSE`凍結**（既存仮説の前向きNは18銘柄固定＝direction/state系フィルタへの母集団混入を遮断・🧊除外件数print付き）。ETHは週末ガード非変更=日曜06:20の1回のみスキャン外（集計5複製に触れない保守選択）。⚠️sweep探索は全量を見るため、拡張銘柄の新仮説はGROUPS正式拡張+新Q登録後に（tracker凍結中はN=0のまま＝コメント記載済）。**✅7/22確認済み=07:13 run success・HG=F初発火2件で拡張レーン実証**。②**`mw size`新設**（`_position_size.py`=ローカル専用SYNC外+mw.pyディスパッチ）＝検証済み枠組みのCLI化: 既定1%/取引・R6相関合算2%ハードキャップ（THEMEはR6のRISK_THEME整合・ETH=BTCと同テーマ等の保守拡張）・全体5%目安（λ0.10）・戦略別参考上限（貴金属L2.0/株指数L0.4/暗号L2.0=λ0.10・楽観バイアス注記込み）。テスト5ケース✅（🟢/R6🔴/上限🟡/境界2.0%OK/入力エラーexit2）。例: `mw size --balance 3000000 --pos "GC=F,long,2650,2635" --mult "GC=F:100"`。
- **⓪-ナビCSS 7/21深夜 記事ナビ8+2崩れ根治✅（オーナー指摘「ボタンの並びがきれいじゃない」）**: 真因=unify_navbar.pyの統一は**HTMLのみでCSS対象外**＝クラウド公開レーン（news/signal-lab）の旧テンプレが`.nav-bar`のmax-width:1000px欠落を自己増殖（広い画面で8+2崩れ・手描き記事はmax-width有で整列）。対応3点=①**`apply_nav_css.py`新設**（STD_*定数=標準形の単一ソース・冪等・83本正規化→ローカル210本全て標準形。モバイル/ダーク/current規則の不変と冪等をテスト済み）②**源流=`publish_article.py`が公開時にnormalize_nav_css()を自動適用**（クラウド経路の将来分を標準化＝再発根絶）③**番人=`mw check`にmax-width欠落warning新設**。push=SYNCレーン237成功＋一回限り修復push49/59（**news系30本は全完了・ライブ検証済み=7/21記事がmax-width:1000px適用・整列**）。**✅残10本も7/22夜push完了=修正93本すべてリモート反映**（lab-046ライブでmax-width確認済み・`_navfix_pending.txt`は削除済み）。**📌新宿題=newsレーン30本はダークモード自体が全欠落**（navだけでなくページ全体にbody.dark無し。テンプレ拡充は別セッションで設計）。
- **⓪-次の作業候補**: (a)✅人気急上昇=7/21完了・**7/22定時の自動更新も確認済み**（asof 7/22・リコー3.1倍＝通常運転入り） (g)✅ナビCSS残10本push=7/22完了 (b)✅1d拡大初回運転=7/22確認（07:13 run success・**HG=F銅がbb_upper_break/high_break初発火=拡張レーン実証**・見張り番Issueゼロ） (c)✅Q21/Q22実行=7/22完了（下の⓪-Q21Q22参照） (d)✅declutter=7/22完了（**mw evolve warning 0**＝DOCTRINE 24.0KB/queue 12.3KB・§3棄却13行とQ21/Q22ブロックを各archiveへ退避・孤児アンカー22件剪定=58件全突合） (e)今週のstrike2降格→メール無音期間入りの観測（自動・介入しない） (f)✅⑤EA修正8件=7/22完了（v1.1コンパイル済・残りはオーナーのデモ発注テストのみ） (h)✅mw screen「⚠️不自然急騰」列=7/22実装完了（col_trap・窓20営業日=検証ホライズン・初回31/1,681銘柄発火=1.8%・🔥人気3位サイゼリヤにも点灯・凡例※行追加・CSV列trap）。

<!-- 2026-07-10 退避分(7/7深夜スクリーナー新設・7/8全節=完了済・詳細はauto-memory各ファイル) -->

## 🔬 7/8夜 Fable 5集中セッション（オーナー指示「今しかできないことを優先」・AdSenseは後回し決定）

**①方法論監査（詳細=research/method_audit_2026-07-08.md）**：
- **発見1=レイクの分割段差（修正済）**: 日次キャッシュは取得時点の調整値で凍結→取得後の分割で恒久段差（22370が7/3の1:50分割で偽-98%を実証）。`load_lake(adjusted=True)`を**生値×AdjFactor累積積のロード時再構築**に改修＝取得タイミング非依存。
- **発見2=窓の重なりでSE過小（標準改定）**: fwd60は隣接日で59/60重複＝日付iid bootはp過小。**円環ブロックboot（L≈ホライズン+10）を標準化**。
- **発見3=プール対照はタイミング混入（標準改定）**: **同日クロスセクション対照を主推定量に**。
- **🔴帰結=TT3格下げ**: screen p0.005/0.003→ブロックboot **p0.59/0.30＝非有意**・同日対照でtrain**-0.54%（符号反転）**＝「唯一の順張り合格」は強気相場への露出だった疑い濃厚。DOCTRINE §1b格下げ・§0-4の「例外=TT3」削除。トラッカーは継続（検定をブロックbootへ改定・Q7補遺）。
**②Q4〜Q6一括検証（新標準の初適用）**：
- **Q4グランビル・Q5デュアルモメンタム・Q6ズールー(PEG)**：🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
- キュー衛生=Q1〜Q5をhypothesis_queue_archive.mdへ退避・DOCTRINEアンカー41件。
**③巨匠記事#5公開済み**：`guide-masters-005-pattern-audit.html`。ゲート=数値照合32項目→check_guide_draft GREEN→Opusコンプラ🟢白→mw publish→ライブ200/カード/[#4に訂正バナー設置]全確認済。ズールーは意図的に記事から分離。
**AdSense**: 7/6再却下の理由=前回と同一「有用性の低いコンテンツ」。**オーナー決定=後回し**（記事蓄積後に再申請）。

## 🔧 7/8 autopublish二重欠陥を根治＋⑰公開

- **⓪-A 自動化3件の初運転＝全✅**（レイク7/7補充・スクリーナーCSV 7/8生成・jp_dailyカード7/8生成・番人4項目✅）。
- **⑰インフレ記事＝二重の欠陥を検出し根治**：
  (1) 08:40定時が**無言スキップ**＝プロンプト手順1「当日すでにguide公開済みなら終了」を signal-lab #033 の朝公開（06:34）に誤適用＝signal-labが毎朝公開する限り永久スキップの構造欠陥。
  (2) 手動re-run→記事ゲート全通過→公開直前の `check_site_consistency` EXIT=1 で正しくエスカレ。ただし中身は**クラウドでは sync_to_github.py が意図的スタブ（7/5方針）なのに本物と誤認**→エラー88件＝クラウドゲート永久赤の構造欠陥。
- **修正**（両方とも実装・sync済み）：
  (1) routineプロンプト＋`AUTOPUBLISH_GUIDE.md`＝「1日1本」判定を**本レーン限定**（判定=当日REVIEW.mdの自レーン公開記録のみ・他レーン非カウント）＋スキップ/対象なしでも REVIEW.md に1行記録を義務化（沈黙禁止）。
  (2) `check_site_consistency.py`＝ローカル判定 `_IS_LOCAL`（market-news-config.json 存在 or パスにOneDrive）で分岐。クラウドではスタブ=想定どおり表示＋SYNC_FILES系チェックをスキップ。クラウド相当のshallow cloneでEXIT=0を実測確認。
- **公開**: pendingブランチを main へマージ（dd8f15e4）→ライブ200＋guidesカード確認済。ブランチ削除済。
- **④昇格エッジ限定メール＝初の実発火を観測（クローズ）**: 7/7に `index_long_live` マッチ8件・うち4通メール送信（ES=F・YM=F）・残りはクールダウン等で記録のみ＝設計どおり。
- **⑦AdSense＝7/6再却下**（adsense-noreply 7/6 17:33受信「広告を掲載する準備がまだ整っていない」）。

## 🕯 7/8 Q3酒田五法（進化ループ3周目）

- 事前登録の規律どおり実装前に補遺で数式ロック→`_jp_sakata_screen.py`（ローカル/SYNC外）。
- 🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
- DOCTRINE §3結晶化・アンカー4件追加（計29件突合・warning 0）・キューQ3更新・カタログ追記・idea-tested-slugs更新済。

## 🔍 7/7深夜 日本株スクリーナー新設（オーナー依頼「個人用・後から項目追加可能」）

- **`_jp_screener.py`（ローカル専用/SYNC外）＝`mw screen`**：全上場銘柄（レイク直近1.3年＋J-Quants `equities/master` 全4,437銘柄マスタ=業種/規模/名前・7日キャッシュ`_jp_listed_master.json`）を検証済み知見だけで採点。流動性床1億通過=約1,700銘柄。列=⚠️危険スコア0-4/🔴赤字/🛡グレアム0-6/🛡防御列（QA2低ボラ×QA1の52週高値近接＝宿題Q9をこれで適用済み・◎16銘柄）/🐢TT3本日発火（⛔未採用・観察用）/流動性/直近リターン。
- **拡張＝列プラグイン登録制**：関数1個＋COLUMNSに1行で新列（検証済みでない列は「参考」表記必須）。
- 使い方例：`mw screen --max-danger 0 --min-graham 4`／`--defense`／`--tt3`／`--code 7203`／`--sector 銀行`／`--refresh-master`。出力=コンソール+`_jp_screen_latest.csv`。
- コンプラ：個人用・非公開（`_`プレフィックスで流出コードブロック済）。公開版はデータライセンス＋無登録助言リスクで弁護士相談後の別設計。
- 残タスク（任意）：ETF/ETN除外フラグ・ウォッチリスト防御列追加・赤字判定の全銘柄化。
- **レイク自動補充＋スクリーナーCSV自動生成を新設＝朝は何も打たずCSVを開くだけ**：①`MarketWatch_JQ_Lake`（毎朝05:30）②`MarketWatch_JQ_Screen`（毎朝05:45＝レイク補充直後→`_jp_screen_latest.csv`）。両タスクとも StartWhenAvailable・PT30M/45M。番人 `_jp_health_check.py` に check_lake()＋check_screen() 追加（毎朝8:00・鮮度不足なら要確認txt）。
- **⚠️副産物で本物の異常を発見・根本修正済＝7/7朝のjp_daily未完走**：6:40起動→30分制限(PT30M)で強制終了。真因＝`incremental_fetch()`が約400銘柄をループ・ループ全体の上限が無く朝の起動直後(WiFi未接続)に連続タイムアウトで最悪133分→30分killで心拍も残らず。**修正**=①`jp_daily.py`のフェッチループに壁時計バジェット`FETCH_BUDGET_SEC=720`②両タスクのExecutionTimeLimit PT30M→PT45M。当日カードは手動再生成で復帰済。

<!-- 2026-07-06 退避分(7/2夜〜7/3未明まとめ・完了済・詳細はauto-memory各ファイル) -->
- **🆕 複利シミュレーター公開（7/4・オーナー発案）**：`guide-compound-sim.html`＝入力4つ（初期額/月額/年利/期間）→資産推移SVGグラフ＋年次表＋単利比較＋課税概算トグル（20.315%・NISA注記）。全て端末内JS・外部送信なし。**計算式＝金融庁つみたてシミュレーター2025年9月改修後と同じ幾何月利 (1+年利)^(1/12)−1**（監査Opusが「旧式=年利÷12＋『金融庁と同じ』表記は改修で不正確＝優良誤認リスク」を発見→式ごと新式化・権威付け文言除去）。単利は年利÷12で分離。ゲート＝プレビュー実走でPython参照値と全ケース一致→コンプラ🟡→修正→独立白→publish→HTTP200。カテゴリ「💰投資の基礎知識」。今後の単複利記事（autodraftキュー⑬）から内部リンク推奨。**→常設導線2本を追加（同日）**：①index＝`generate_market_news.py` テンプレの更新履歴直下に🧮固定バナー ②guides.html最上段に「🧮 計算ツール（常設）」カテゴリ新設。**→同日夕にツール3本追加＝計4本体制（全ライブ確認済み）**：⚖️`guide-breakeven-calc.html`（損益分岐勝率＝RR⇄必要勝率⇄期待値R・当サイトの43%と直結）／🧾`guide-fee-impact.html`（信託報酬A/B比較・月3万5%20年で0.1%vs1.5%=差176万）／🎯`guide-goal-calc.html`（必要月額 or 必要年利を二分法逆算・7%超警告・達成不可判定）。全てPython参照値と突合済み・コンプラOpus一括監査=**3本とも白**（任意改善1点のみ適用＝③7%警告の文言精度）。indexバナーは4リンクのピル型ツールバーに拡張。**→同日夜に5本目＝🏖️`guide-withdrawal-sim.html`（取り崩し＝定額/定率2モード・資産寿命・4%ルールの由来と限界・シークエンスリスク強調）を公開**（参照値全一致・コンプラ🟡→ラベル軟化「元本を大きく取り崩さない月額の目安（初月基準）」＋運用継続非推奨明記→独立白→ライブ確認済み。ツールバー5本化・常設カード5枚）。残候補=DCA比較/NISA枠/ポジションサイズ（後2者はコンプラ設計繊細）。**→トップページ整理A+B実施済み（7/4夜・オーナー承認・ライブ実測確認）**：`generate_market_news.py`テンプレ改修＝①更新履歴を最新1件+`<details>`折りたたみ（モバイル実測171px⇄開469px） ②指標/週次バナーを1行薄型化（112px/66px） ③騰落レシオをindexから撤去→1行リンク38px（ゲージはmarket-healthに既存） ④ツールバー/履歴のマージン32→12px。**中段スタックが約1,070px→517pxに半減・横はみ出し0**。**→第2弾+C+Dも同夜実施（ライブ実測済み）**：ダイジェストのカウントダウンを`<details>`化（480→336px）・センチメント帯薄型化（294→257px・padding32/36→18/22）・hero/digestマージン32→16px・**ジャンプバー新設**（nav直下・#market/#ai/#tools+カレンダー・62px・ダーク対応CSSクラス`jump-bar`/`md-fold`）。1画面目（812px）にセンチメントまで収まる構成に。整理はこれで一区切り。**→同夜サイトロゴ導入（案C＝上昇ライン×日の丸・オーナー選定）**：`favicon.svg`（正）＋PIL書き出しの`favicon-32/192.png`/`favicon.ico`/`apple-touch-icon.png`（SYNC_FILES登録済）。**`apply_logo.py`**（新設・冪等sweep）で全130ファイル＝guide全部+静的3+生成スクリプト9のheadにfaviconリンク3行＋ヘッダー「📊」→インラインSVGロゴ差し替え。ライブ確認済み。**X用アイコン=`mw-logo-512.png`（ローカルのみ・手動アップロード用）**。OGP画像の差し替えは未実施（現状08_market_stock.pngのまま＝希望あれば次回）。**副収穫＝mw.py deployのstale誤検知バグ修正**（syncサマリ凡例の🚫絵文字に反応→`🚫(?!=)`の実ファイル行のみ判定に）。
- **巨匠仮説キュー始動**（[[project_masters_queue]]）：**#1グレアム6基準を検証**（結果は手元だけ）→`guide-graham-001.html` 公開済（コンプラ白・品質レーン通過・新カテゴリ「巨匠の教え検証」）。🛡グレアム列を個人ダッシュボードに搭載（`_jp_graham_now.py`→dashboard）。**#2ラリー・ウィリアムズも検証**（結果は手元だけ）。
- **ギャップ法則研究 確定**（[[project_jp_open_edge]]）：🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
- **及川圭哉(FXism)調査・検証**（非公開・`research/oikawa_fxism_methods.md`）：手法4本柱を体系化。検証可能な外形3仮説(シリーズ揃い/欧州時間/FX押し目)は**当エンジンデータで不支持**＝エッジは裁量部分。オーナーの実取引23件分析＝**勝率47.8%×ペイオフ3.15×PF2.89の損小利大型**。**MT4過去履歴は消失＝7割実績は検証不能。ロンドン時間トレードは退職後に再開予定**。YouTube要約に11ch目「FXism 及川圭哉」追加済。
- **経済カレンダー精度**（[[project_marketwatch_calendar_bug]]）：7月分の誤り修正（CPI 7/14・ECB 7/23・日銀7/30-31・雇用統計8/7）＋json7月分12件追記＋**決定論バリデータ新設**（check_site_consistency＝雇用統計金曜/土日検出/FOMC公式照合/ECB木曜・未来日付のみ）→即9/4・12/17の誤り2件検出・修正済。
- **⚡トークン効率ルール新設**：CLAUDE.md に6箇条＋文書予算（CLAUDE≤32KB/HANDOFF≤30KB/MEMORY≤4KB）＋declutter監視で強制。
- **🆕 規律ギャップ・ループ新設（7/3）**：`mw discipline`（`_trade_discipline_check.py`・SYNC外）＝my-trades.json×ルール5項目×JPカード履歴を決定論突合→`_discipline_report.md`（EVダメージ順）。`jp_daily.py` が毎朝◎○✕を `_jp_card_history.jsonl` に追記（同日置換＝冪等）。**初回実測＝R3株指数重ね張り8件(-2.2%pt)・SL未設定2件・FOMC持ち越し2件・直近10件は勝率30%/PF0.36と型崩れ**。週次 /loop レシピ＝「mw discipline→逸脱トップ3診断→STOP」。測定不能3点はGoogleフォーム3欄追加で解消（→7/5実装済）。**→オーナー判断で前向き検証は保留＝休眠アーム済み**：①事前登録済み仮説「遵守取引＞逸脱取引」（FORWARD_REG_DATE=2026-07-03・N≥30∧両群≥8で自動判定表示・checkerはGitHub側my-trades優先読み）②`_jp_health_check.py`（平日8:00番人）が取引件数の増加を検知したら `規律ループ_取引再開_検知.txt` をOneDriveに作成＝**取引再開したら自動で起こしてくれる**（基準=`_discipline_state.json`・発火テスト済み）。それまで人間もClaudeも何もしなくてよい。
- **自動化の精度点検（7/3未明）**：①no_plan 282件＝warn系のみ発火の**設計仕様と判明（バグでない）** ②**signal-lab-daily routineを更新＝tierフィルタ解禁**・手本015化・nav10・🏁N30注記 ③**indicator-result routineを厳格化**＝アグリゲーターと個人ブログは裏取りに数えない ④寄り付きロガー欠測検知を`_jp_health_check.py`に追加 ⑤generate_market_news staleガード作動→reconcile PUTで反映（commit 199bfa80）。

<!-- 2026-07-05 退避分(完了済・詳細はauto-memory project_signal_edge_research/reference_price_data_fetch) -->
- **🆕 三重監査＝検証設計/文書/バグ（7/3・Fable初仕事）**：**①signal-lab方法論の穴4つ**＝(1)相関シグナルの独立扱い（SE=sd/√n・同日複数発火25%＝実効N過大→FDR通過過多。jp_open_analysisは日付クラスタbootstrap済で自家基準不統一）(2)holdoutの遡及汚染（2021+は過去の探索で接触済・grid次元tierも結果を見て追加＝擬似OOS。真の砦は前向きN）(3)トラッカー逐次検定＋ラチェット（毎日CI判定＝α膨張・promoted/rejected固定）(4)expired完全除外（closed()=tp/slのみ＝meanRが解決条件付き期待値）。JPモメンタム側は合格（翌バーOpen・あいまいバー保守SL・打ち切り除外・netR済）。**②文書乖離5件→4件修正しsync済**（AUTODRAFT/NEWS_DAILYガイド nav9→10・CLAUDE.md月次cron 1〜3日・MY_TRADING_RULES実績を7/3再計算に更新）。**③静かに壊れるバグ10件検出**＝最重要3件が未修正：jp_daily心拍が工程失敗でも書かれ健全性が偽陽性（+古いsizing_planでカード履歴汚染）／mw.py `_run_capture` cp932デコードで🚫stale検知不能／build_jp_rankings部分失敗でも偏ったランキングをexit 0公開。他=1mo固定取得の欠損穴・run()エンコーディング・tracker生json.load・sync欠落ファイル成功扱い・祝日except誤アラート。**当日実装分2件（前向き境界・基準低下）は修正済み。残りはオーナー判断待ち**。**→同日夜に修正実施**：①jp_daily=致命工程(②⑤⑥)失敗時は心拍を書かない＋失敗バナー＋sizing_plan古date検知でカード履歴追記スキップ＋run()/tracker読みの堅牢化 ②mw.py `_run_capture` encoding明示 ③**sweep/trackerに日付クラスタ・ロバストSE導入**（CR0×G/(G-1)・決定論・各日1件なら従来一致＝単体テスト済）＋**trackerチェックポイント検定**（判定はNがmin_n倍数越えの時のみ・last_eval_n記録＝覗き見バイアス抑制）→sync済・今晩routineから有効。**クラスタ補正で再スイープ＝FDR通過26→20・holdout合格11→7**（脱落=指数×逆張り/ロング全般/runway非阻害×L等の広く薄い仮説。残存=メタル/BTCロング・other_fx回避）。**→方法論②もオーナー決定で解決（7/3夜）＝脱落4本（index_revL_1d/unblocked_long/long_all/long_1d）のN30緩和を剥奪**：`HOLDOUT_REVOKE_2026_07_03` 定数＋apply冪等適用（GitHub側tracker.jsonの旧pass=Trueも次回updateでFalse化・holdout_note付与・N80復帰）。単体テスト済（剥奪/維持/冪等/N80）・sync済（commit d608c89）。**次回 signal-lab-daily（明朝06:10）のtracker表示で 🏁 が7本になっているか確認**。**→残改修2件も同夜完了（オラクル不変・sweep側・commit 9945d5f）**＝`--itt`(expired15.1%を0R算入・exp%列常時表示)＋`--net`(スプレッド控除・FX=pip絶対/他=価格比%・SPREAD_PCT概算表は実約定で要更新)。**頑健性ラダー＝グロス7→ITT7→ITT+net6本**（メタルロング/other_fx回避は全モード頑健・**btc_all_1dはコスト込みで脆弱**＝緩和剥奪は保留・要オーナー認識）。**→7/3深夜の追加バッチ**：①build_jp_rankings に部分失敗ガード（取得<80%なら書き込まずexit 1＝偏ったトップ20を公開しない・commit bfdae43）②月初レビューは7/1実施済みと確認（02/03反映済・追加作業なし）③jp_daily増分取得をキャッシュ経過日数でレンジ自動拡大（1mo→3mo/6mo/1y/5y＝長期停止後の恒久欠損を封鎖）④autodraftキュー⑫〜⑯補充（金利債券/単複利/ETF投信/注文方法/PER・PBR・commit 15cb421）⑤**JP前向きトラッカーに横断展開**＝行permutation→日付クラスタbootstrap（副産物＝赤字回避holdout p 0.043→0.150と判明＝JP側も水増しが実在）＋チェックポイント検定（last_eval_n）。実データ走行OK。⑥[低]バグ2件も修正＝sync欠落ファイルを🚫扱い(missing一覧表示)／番人の休場リスト取得不可時は検査スキップ(誤アラート防止)。⑦**巨匠#3完了**（`_jp_masters3_screen.py`＝ON1新高値/ON2 RS/MV1トレンドテンプレ/MV2 VCP・レイク506万行）＝**4本とも事前登録基準❌（train p0.12-0.50 × holdout2025+は全勝 diff+1.6〜3.3% p≤0.003＝レジーム依存の教科書例）**。採用せず・詳細は[[project_masters_queue]]。**⑧巨匠シリーズ記事#2を公開**（`guide-masters-002-trend.html`＝LW+オニール/ミネルヴィニの8仮説・全ゲート通過＝数値照合GREEN→コンプラOpus白→品質⚠️1修正→独立白→publish→HTTP200確認済み）。⑨[低]バグ2件修正（sync欠落ファイル🚫化・番人の休場リスト取得不可スキップ）。⑩**収益初弾＝リードマグネットv1作成**（`mw-checklist-v1.pdf`＝発注前60秒チェックリスト・A4/10項目・游ゴシック埋込・免責入り・公開記事の一般化のみ＝白設計。生成=`make_lead_magnet.py`。**非公開のまま＝オーナーがGoogleフォーム作成→URL共有で、コンプラ監査→SYNC→CTA設置に進む。手順書=`MAGNET_SETUP.md`**）。
## ✅ 研究の高速化3点＝時間分割ホールドアウト／J-Quants日足レイク／寄り付き分析の事前登録（2026-07-02）

「シグナル/日本株検証をもっと速く・精度高く」の実装デー。
- **①signal-lab に時間分割ホールドアウト**：`signal_lab_sweep.py --split 2021-01-01`（発見=2020以前のみ・2021以降は探索未接触の検証専用）。**初回＝FDR通過26本→合格11/脱落15（過学習検出の実証）**。❌注目＝**指数×ロングはholdout不合格**（R+0.05・CI跨ぎ＝今のレジームのエッジ）。**事前登録ルール＝ホールドアウト合格は前向きN 80→30 に緩和**（`signal_lab_tracker.py` PROMOTE_MIN_N_HOLDOUT・結果は `HOLDOUT_2026_07_02` 定数に固定→GitHub側tracker.jsonへは次回 update が冪等適用）。sweep/tracker/SOP同期済。
- **②前向きN診断**：tf=1d は18銘柄で発火約4本/日。狭い仮説は枯渇（メタル×L=16日で発火5・指数×逆張り=発火0）。**根本策＝1dスキャン銘柄拡大はオーナー判断待ち**（エンジンが4hメール版と共有のため。1d限定リスト分離が安全案）。⚠️`outcome='no_plan'` 8/60件が前向きNに入らない＝原因未調査。
- **③J-Quants 日足データレイク**：`/v2/equities/bars/daily?date=` は **Lightプランで使える＝1コール全銘柄約4,400行**（6/24の「株価はプラン外」は誤り）。範囲=直近5年ローリング（2021-07-02〜）。`_jp_jquants_daily_lake.py`（SYNC外）→`_jq_daily_lake/`に約1,225営業日を蓄積（調整後OHLCV・売買代金・ストップ高安・廃止銘柄込み＝生存バイアスフリー）。読み出しは `load_lake()`。増分更新=引数なし実行（週次推奨）。
- **④寄り付きロガー分析を事前登録**：`jp_open_analysis.py`（SYNC外）にH1〜H6固定＋日付クラスタbootstrap＋BH-FDR＋**実行ゲート（各群N≥100/20営業日）**。検出力実測＝差0.5%検出に約31営業日。
- **⑤ギャップ法則研究（進行中）**：`_jp_gap_rule_study.py`（SYNC外）＝「値上がり/値下がりトップ20から翌朝急騰を分けられるか」。🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）

## ✅ ルール文書の棚卸し・修復（2026-07-02）

監査エージェントで全ルール文書を点検→乖離を修正：CLAUDE.md「13銘柄→18銘柄」「filterキーにtier追加」「jp-rankingsは朝でなく夕16:40/17:10」「リンター説明9→10ボタン」／sync_to_github.pyコメント時刻／market-newsスキル（~/.claude/skills）のページ構成を6コア+全体像参照に更新／**作業フォルダ直下の旧 `SKILL.md` を削除**（claude.ai時代の遺物・無参照確認済・OneDriveごみ箱から復元可）。

---

<!-- 2026-07-02 退避分(トークン節約・完了済) -->
## ✅ ④ 記事の「中身」レビュー強化＝品質レーンを公開ゲートに実装（2026-06-26）

機械的な不具合（SVG重なり・免責漏れ・数値とclaim不一致）は決定論で自動ブロック済み。残る「内容品質」をLLMレビューで底上げ。**オーナー判断＝Opusゲートに1レーン統合（独立スコアにしない）**。
- **`QUALITY_RUBRIC.md`（新設・SYNC入り＝品質基準の単一ソース）**：5観点（①リードで結論30秒 ②専門用語の初出説明 ③主張に根拠/数値 ④中立トーン ⑤見出しと中身一致）を ✅/⚠️/❌ で採点。順序＝**決定論コード緑→(a)コンプラ白→(b)品質ルーブリック→公開**。⚠️は表現・構成・補足1文だけで自己修正→再採点（**数値・SVG・claims・主張・免責は不変**）、❌（直すと中身が変わる）はエスカレ。やりすぎ防止＝止めるのは「読者を誤解/理解不能にする欠陥」だけ。
- **両自動ゲートに配線**：news＝`drafts/NEWS_DAILY_GUIDE.md` §8.5＋paste台本 `NEWS_AUTOPUBLISH_ROUTINE.md` 手順5.5／signal-lab＝`SIGNAL_LAB_SOP.md` ゲート節。**cloud routine は実行時にこれらSYNC文書を読む＝sync すれば次回実行から自動適用**（再paste不要・ただし台本も同期済）。`signal_lab_verify.py`（固定オラクル）は不触。
- **効果確認（1記事試行）**＝`guide-signal-lab-015`：①③④⑤✅・②⚠️1件（「BH-FDR多重検定補正」が平易説明なしで登場）。強い記事でも真の指摘1件＝機能・ノイズでないと確認。**数値オラクルが無い news 記事ほど価値大**。
- ⚠️ **未デプロイ**：`mw sync`（QUALITY_RUBRIC.md＋sync_to_github.py＋NEWS_DAILY_GUIDE.md＋SIGNAL_LAB_SOP.md＋本ハンドオフ）が必要。デプロイ後の次の signal-lab/news 自動公開が初の実戦。
- 🔜 **次（任意のフォロー）**：①数本の既存 news/basics 記事に手動でルーブリックを当てて"⚠️→自己修正"を実証（手動 `mw publish` 前のチェックにも使える）②運用後に誤エスカレ/見逃しが出たら `QUALITY_RUBRIC.md` の1ファイルだけ調整。
- 関連：[[feedback_rules_as_code]]（機械=コード／中身=LLMレビュー の住み分け）。

---

## ✅ ニュース精度低下の原因究明＆修正（2026-06-28）

オーナー「サイトのニュースの精度が落ちてきている」→ 調査で原因特定・修正。
- **原因＝RSSフィードのサイレント失敗**：実測したら **ロイター日本（`assets.wor.jp/rss/rdf/reuters/top.rdf`）が0件＝死亡**（他3本は20件）。yfinanceニュースも空（既知の不安定・本番でも空になりやすい）。→ ニュースプールが英語ソース（要翻訳）に偏り源の多様性が痩せ「精度が落ちた」印象に。誰も気づけなかったのはサイレント失敗だから。
- **修正**：`generate_market_news.py` の `RSS_FEEDS` のロイター日本を **Google News経由 `site:jp.reuters.com`** に差し替え（日本語のロイター記事が100件・翻訳不要で復活）。＋`fetch_news` に **0件フィード検知の警告**（`dead_feeds`→`🚨RSSフィードが0件＝要確認`）を追加＝再発時に気づける（ルールはコードで強制）。
- **デプロイ＝reconcile必須だった**：local の generate_market_news.py が GitHub より古く（6/26〜28の自動公開記事の `_history_items` がGitHubにしか無い）、staleガードがsyncをブロック（正しく機能）。→ **GitHub最新版に私のRSS修正だけを当てて現shaでcontents-API PUT**（commit 121339b1・履歴は保持・巻き戻し無し）→ update-market-news を trigger（30〜90分で反映）。`.sync-cache` の generate_market_news.py 基準も新shaへ整合済（次回sync誤ブロック防止）。
- ⚠️ **別件の未解決TODO（精度関連）**：`indicator-result.json`（注目指標バナー）のFOMC等の数値が個人ブログ系出典の疑い（6/18起票・未検証）。一次ソースで要確認＝次の精度改善候補。
- ⚠️ RSS差し替えは Google News 依存（titleに" - Reuters"付く・linkはGoogleNews redirect）。将来 Google News RSS仕様変更時は `dead_feeds` 警告で検知できる。

## ✅ 「整理係」＝ルールの重さ・腐りを定期的に洗い出す仕組み（2026-06-28）

オーナー提案「ルールが増えて重くなったら整理する係がいた方がいい」→ 記憶頼みの"係"は忘れられる罠（＝サイレント故障と同型）なので、**決定論で定期スキャンし候補を提示する仕組み**として実装（自動削除しない＝判断は人間・[[feedback_rules_as_code]]）。
- **`declutter_audit.py`（新規・SYNC入り・読取専用）**：①毎回読む文書の肥大（SESSION_HANDOFF>45KB等）②ハンドオフの✅完了古セクション数 ③SYNC_FILES死に登録 ④使い捨てscript堆積(>30) ⑤記憶件数(>30) を検出→`DECLUTTER_REPORT.md`（OneDriveで見える）に出力。`mw declutter` で実行（mw.pyに追加）。
- **月次自動化**：Windowsタスク **`MarketWatch_Declutter`（4週ごと日曜6:30・電池OK・StartWhenAvailable）**＝放置でレポートが出る。
- **初回B（手動棚卸し）の検出3件**：①SESSION_HANDOFF 54KB（✅完了13セクション）＝**古い完了セクションをSESSION_ARCHIVEへ退避してスリム化が次のアクション** ②使い捨てscript43本＝`_scratch_archive/`へ移動候補（稼働系_jp_*33本は対象外）③SYNC死に登録1件（`guide-auto-us_cpi-2026-05-14.html`）＝**本セッションで除去済**。
- ✅ **整理実施済（2026-06-28）**：(a)古い完了セクション10個をSESSION_ARCHIVEへ退避＝ハンドオフ **55.8KB→25.3KB**にスリム化。(b)使い捨てscript41本を **`_scratch_archive/`** へ移動（active参照ありの`_overshoot_depth`/`_panic_cross`は残置・READMEで可逆と明記・全てSYNC外）。検証＝`mw check`エラー0・主要オーケストレータcompile OK・**`mw declutter`＝検出0件「十分スリム」**。フォルダの.py 133→93本。再発時は月次`MarketWatch_Declutter`が`DECLUTTER_REPORT.md`で気づかせる。

## ✅ 研究日誌#21の昇格エッジ「指数×ロング」を発火エンジンに本採用（2026-06-26）

研究日誌は **昇格＝候補の旗立てのみ・発火/配信エンジンには自動反映しない**ファイアウォール設計（`generate_technical_alerts.py` は signal-lab tracker を読まない＝grep確認済）。#21 で **指数×ロング（NKD/ES/NQ/YM/^FTSE × 買い）が前向きトラッカーで正式昇格**（60.0% 54/90・+0.40R・平均RのCI下限+0.16>0・OOS生存）したのを受け、人間判断で実エンジンへ反映。
- **オーナーのデータ品質チェック（重要・解消済）**：「TP1/TP2 のどちらで利確するかで成績が変わる／後出しで選ぶと不正確では？」→ 調査の結果、`evaluate_signal_outcomes.py` は**最初に当たったレベルを採用（同バーはSL優先＝最悪ケース）**。TP1はTP2より必ず手前なので**勝ちは常にTP1で利確扱い**＝実データ分布も **tp1:341 / sl:497 / tp2:0**。つまり「TP1単一エグジット」を最初からモデル化（look-ahead無し）。#21の+0.40R＝0.6×(+1.33R)+0.4×(−1R) と一致。**TP2は現状ただの飾り**（伸ばす/分割決済を測るなら別エグジットモデルで要再検証）。
- **実装＝最小・ノーリスク（オーナー選択）**：`index_long_bonus`（指数×買いに信頼度 **+1**）は 2026-06-18 から「表示・記録のみ」で前向き検証中だった。これを **#21昇格を受けて【本採用】にステータス格上げ**（コメント＋factorラベル更新、`score += 1` は据え置き＝既に件名⭐に反映済）。**発火・メール送信可否・ロットには今回は影響させない**（配信/ロットへの昇格は追加ライブ確認のうえ別途・将来の選択肢）。可逆＝`score += 1` を消せば元通り。
- 検証＝`py_compile` OK・`mw check` エラー0。**次回 technical-alerts 実行（4hごと）から有効**（手動triggerはメール副作用があるので打たない）。
- ✅ **②配信の取りこぼし防止＝実装済（2026-06-26）**：`generate_technical_alerts.py` の email_silent ブロックに exempt 追加＝検証済み「指数×ロング」は蓄積期(email_silent)でも配信（ma_golden単独ブロック0勝N=11は維持）。commit b4271d3・次回 technical-alerts から有効・可逆。
- 🔜 残る昇格候補：**③ロット推奨に反映**（+EVを実弾サイズへ・リスクサイジングに触るので要慎重）。

---


## ✅ 2026-06-17 完了：2トラックを多エージェントWorkflowで並行構築＋敵対的検証（オーナー「両方をWorkflowで」選択）

`mw-two-track-research` Workflow（4エージェント・build→adversarial verify・約20分）で下記を一気に構築・実走・検証。**全成果物ローカルのみ・未SYNC・push無し・発火エンジン/固定オラクル不可触（import のみ）・自動公開なし**。詳細数値は memory `project_signal_edge_research`／`project_jp_doublebagger`。

### Track 1：signal-lab リスク/ロット最適化モデル（`signal_lab_risk.py`・検証 verdict=sound）
- 検証済み期待値R→経験的フルKelly→**分数Kelly(½/¼)**・モンテカルロ(M=1万)で**最大DD分布・破産確率・資金曲線分位**。入力=`signals-log-backtest.json`(16,222決済)、per-trade R は `signal_lab_sweep.r_of()` を import（単一ソース）。
- **要点①「選別が期待値を一桁変える」**＝無選別 +0.016R(フルKelly1.1%＝増えない) vs メタル/BTCロング +0.30R。**②高期待値ほどDD凶暴**＝メタル/BTC ½Kellyでも95%DD80%超・破産~10%→**フルKelly厳禁・実戦は¼以下**。中庸=指数逆張り(½で年26.5%/破産7.9%)、最も生存的=指数ロング(薄いが破産5.5%)。
- 限界（全成果物に明記）＝バックテストRは保守側・ブートストラップは系列相関無視で楽観側＝**数値は楽観側の下限**。研究≠発注指示。

### Track 2：日本株モメンタム期待値化（`_jp_daily_fetch.py`/`_jp_momentum_edge.py`・検証 verdict=mixed）
- オーナー手法「前日値上がり大×売買代金大」を**流動性上位400銘柄・日次5年**でポイントインタイム前向き分析（**日次データを新規取得＝`_jp_daily_cache`**）。**先読みは独立検証でクリーン**。
- 生トリガー=平均R薄プラス(H10 +0.10R/勝率49.5%)＝「素のモメンタム上位は宝くじ/落ちるナイフ」と整合。**核心：続伸vs危険株の分離軸は『平均R』でなく『ブローアップ率(MAE<-15%)＋勝率＋MAE分位』**。
- ⚠️**検証の重要指摘(medium・正しい)：当初FDRが『対ゼロ』でプール全体+0.10ドリフトを継承→過大評価。正しくは『対プール差分の置換検定(N_PERM=1万)』**。→`_jp_momentum_edge.py`＋レポートに**反映済み（修正agent書換→私が実走し実数値確定）**。対プール差分で確定した続伸エッジ＝**3系統**：(A)**売られすぎ反発＝最頑健・システム核と一致**(trend20<-10% +0.202/diff+0.109、dev_ma25<0、事前宣言H1も確認)、(B)景気敏感セクター=5年レジーム依存(機械/電気機器/非鉄金属※一過性疑い)、(C)非過熱初動(gap>+3%/up_streak≤1)。危険=過熱・高値追い(dev>+15%/up_streak≥4/高値圏ブレイク=平均Rプラスでも宝くじ)＋負エッジ業種(**サービス業diff-0.172**・空運・情報通信)＋超小型(ブローアップ40.7%)。**H2過熱×超小型は対ゼロでは非確認→対プール差分 diff-0.118/p0.013で危険確認**。**大型株は『続伸エッジ』でなく『低ブローアップ＝防御』(diffR≒0)**。
- 限界＝生存者バイアス(危険は実際もっと悪い)・ユニバース選択効果・セクターエッジの5年レジーム依存・カタリスト未紐付け(近似)・固定SL/TP依存。

### 次の一手（オーナー判断待ち）
1. ✅完了（2026-06-17・`_jp_momentum_validate.py`）：続伸合成（反発×大型防御×非過熱）と危険ゲートを**事前宣言**で検証＋**前向きholdout**＋生存者stress。🚨**決定的所見＝続伸（買い）はOOSで崩壊（売られすぎ反発 IS+0.248→OOS+0.017/diff-0.187、続伸合成 IS+0.260→OOS+0.023）＝レジーム依存。一方『危険回避ゲート』はOOSで頑健（KEEP IS+0.096→OOS+0.281/diff+0.173、H2過熱×超小型 OOS-0.262/blowup51%）**。生存者バイアスstressも危険側が保守側に頑健。→**JP株モメンタムの実用エッジは"当てる"でなく"避ける"側**。続伸系は採用見送り、危険ゲートを継続監視（gate候補）。
2. 次＝危険ゲートを**前向きトラッカー化**（signal-lab gate同枠）／続伸系は別レジーム再評価／生存者バイアスは上場廃止銘柄データで本格補正／ATR正規化SL/TP感度。
3. ✅完了（2026-06-17）：**Track 1 実戦化**＝ブロックブートストラップ(連敗の塊→i.i.d.は楽観・½Kellyメタル破産10→26%→**¼Kelly以下が正解**)＋取引コスト感度(薄い指数ロングは消滅・メタル/BTCは耐性)＋ライブforward R(**メタル/BTCはライブで未確認=非定常の警告**)＋ポートフォリオ相関(3本は意外に低相関で分散有効・ただし総risk管理必須)＋**相関込み最適配分**(形=フルKelly比でメタル/BTCに厚く指数薄く・スケールは目標破産率のλ・CAGRは幻で生存最優先)。`signal_lab_risk_{robust,portfolio,allocate}.py`。
   - JP②暦年=続伸は5年効いて2026に停止(レジーム依存)/危険ゲートは6年全て頑健・③生存者stress=実データ2.5%(M&A型73%)でキャリブレ→主要結論は頑健。`_jp_momentum_{tracker,regime}.py`。
   - 🧭一貫テーマ＝**守り(リスク管理・危険回避)こそ前向きに頑健な本物のエッジ**（FX/CFDもJP株も同結論）。残＝危険ゲートの前向きN蓄積(数週間)・廃止銘柄データ調達(#3 full補正)・相関込み最適配分のN次元厳密版。

### ✅ 2026-06-17 研究日誌 **#11** 公開（オーナー要望＝例題が分かりやすい→次回ネタ化）
- `guide-signal-lab-011.html`（44.2KB・図解3枚・独立Opusコンプラ=**白**・commit 945961d）。テーマ＝**「当てる」より「避ける・飛ばさない」を2例題で**：例題1=同じ勝てる手法でもフルKellyは10連敗で資金11万/¼Kellyは60万で生存（リスク管理）。例題2=同「前日大幅高」でも大型×売られすぎ反発X(勝率60%/暴落6%)vs超小型×過熱Y(勝率34%/暴落40%)。図3=「当てる」は年でブレ2026不発／「避ける」は6年頑健。
- ⚠️ledger 次番号を **011→012** に手動bump済（GitHub現行版を直接API編集・routine衝突回避）。#10と同じ運用。コンプラ指摘1点（「実戦は¼以下が妥当」→非規範的表現に軟化）反映済。
- ⚠️公開直後に一時404を観測＝GitHub Pagesデプロイ遅延（pushは成功）。数分で反映される想定。→その後 HTTP200 確認済み（ライブ反映完了）。

### ✅ 2026-06-17 まとめニュース＆研究日誌の「完全自動」化（オーナー指示）＋ルーティン不調の診断
- **診断**：①研究日誌(`signal-lab-daily`・クラウド)は **6/16朝に#009を自動公開できていた**（ライブHTTP200）が、**6/17朝の回は不発**（lab-010もコミットも無し＝実行されず・アップロード失敗ではない）。別クラウドルーティン(daily-market-preview)は今日稼働＝クラウド全体は生きているので signal-lab だけ1回抜けた可能性。**claude.ai/code/routines で要確認**（私からは内部ログ不可視）。`automation-health` Issue #2(6/15・未クローズ)も関連かも。②まとめニュース(`news-daily`)は **6/15のテスト1回きり**で 6/16・6/17は下書きも見送りログもゼロ。**根本原因の最有力＝無人実行がツール権限プロンプト(WebSearch/シェル/書込)で停止**（lastRun更新されるが中身を生まない）。
- **食い違いの正体**：オーナー記憶＝「Opus確認して自動公開」。実装＝**「下書き＋手動公開」**（NEWS_LEDGER.md冒頭・SKILL.md手順5・6/15画面「一目見て公開するだけ」が全て手動を示す）。signal-labの自動公開と混同。auto公開は「安定したら検討」の保留だった。
- **対応(2026-06-17)**：(1)ローカル `news-daily` タスクを**自動公開版に更新**（見送り判定→🟢白は`mw publish`で自動公開／🟡軽微修正→再監査／🔴黒・要協議・事実未確定はエスカレ＋決定論チェック[免責三層/禁止語/銘柄推奨無し/出典2系統]）。完了通知ON。⚠️**ただしアプリ起動中のみ**。(2)真の24/7用クラウド版台本＝`drafts/NEWS_AUTOPUBLISH_ROUTINE.md`（claude.ai/code/routines に貼る・signal-lab同方式）。**クラウド稼働後はローカルnews-dailyを無効化**（二重公開防止）。
- **次アクション**：①news-daily を一度「Run now」してツール権限を事前承認（無人停止の解消）。②`signal-lab-daily` の状態を routines 画面で確認。③クラウドnews routine 作成（台本貼付 or Chrome経由）。④⚠️CLAUDE.md の news-daily 記述（現「自動公開しない」）を「自動公開する」に要更新。

### ✅✅ 2026-06-17 解決：news を 24/7 クラウドルーティンで完全自動公開化（RemoteTriggerで作成）
- **根本原因 確定**（タスク詳細画面で実証）：ローカル `news-daily` は「常に許可」が空＋履歴の 18:11/22:19 が「実行中」のまま固まる＝**無人実行がツール権限プロンプト待ちで停止**していた（lastRun更新されるが何も生まない）。17:31「スキップ済み」＝アプリ未起動。
- **対応**：`RemoteTrigger` ツール（claude.ai/code/triggers API）を発見→**クラウドルーティン `news-daily-auto`（id `trig_01WZ9maArFYwaxyq99KJLJBi`・cron `40 8 * * *`＝17:40 JST・次回6/18 17:40）を新規作成**。signal-lab-daily と同じ仕組み＝**session_context.allowed_tools 事前承認済み＝権限待ちで止まらない・24/7・アプリ非依存**。プロンプト＝NEWS_DAILY_GUIDE準拠＋Opus自動公開ゲート（🟢白→publish_article.pyで公開＋git push／🟡軽微はOpus修正→別Opus独立確認→公開／🔴黒・要協議・事実未確定はエスカレ・決定論チェック[免責三層/禁止語/銘柄推奨無し/出典2系統]）。
- **二重公開防止**：ローカル `news-daily` を **enabled=false に無効化**（クラウドへ一本化）。
- **動作確認＝✅成功（実証済み）**：作成直後に `RemoteTrigger run` で1回手動実行→**`guide-news-2026-06-17-nikkei-70k.html` を完全自動で公開（ライブHTTP200・guides.htmlカード反映）**。トピック「日経平均 史上初の7万円台タッチ」スコア14/15。**コンプラ・ゲート完全動作＝初期🟡グレー（"ほぼ確実視"を検知）→Opusが「市場で広く織り込まれているとみられますが」に自己修正→別Opus独立確認🟢白→公開**（公開版から該当語が消えていることも確認）。免責3層・check_site_consistency exit=0。→ WebSearch→採点→記事化→Opus二段監査→自動公開 が人手ゼロで貫通することを実証。⚠️ファイル名はトピックslug付き（guide-news-<date>-<slug>.html）。
- ⚠️ 既存クラウド一覧（RemoteTrigger list で全12本確認）：signal-lab-daily(trig_01V4A37...・cron `10 21 * * *`=06:10JST・enabled・last_fired 6/17 06:10=**発火はした**)。6/17朝に新番号記事が出なかったのは「定点観測 or エスカレ or 一過性」＝要 routines 画面確認。研究日誌は設計上すでに完全自動。
- 📌 RemoteTrigger でクラウドルーティンを list/get/run/create/update できると判明＝今後の自動化整備が以前より直接的に可能。

### ✅✅✅ 2026-06-17 「公開しても更新履歴に載らない」を恒久解決＝update-market-news に on:push 追加
- **原因2つ**：①クラウド公開(news/signal-lab)は git push のみで index 再生成ワークフローを起動しない→次の定時(朝7/夕16/23:43)まで更新履歴に出ない（news 17:40公開は最大~6h遅延）。②私が #10/#11 を**ローカルから**公開・syncした際、ローカルの古い `generate_market_news.py`(クラウドが追記した #6-9 を含まない版)で上書き＝**#6-9 の履歴を巻き戻し**（local-drift事故。#6-9は最新5件外なので表示は不変）。
- **恒久対策（実装済 commit d151ca82）**：`.github/workflows/update-market-news.yml` の `on:` に **`push: paths: ['generate_market_news.py']`** を追加。**`publish_article.py` は全記事公開時に必ず generate_market_news.py を更新する**一方、**当ワークフローは generate_market_news.py を commit しない**ので、あらゆる公開(news/研究日誌/手動sync)で index が即再生成され、**自己再起動ループは原理的に起きない**。cron遅延を待たず遅延ゼロで更新履歴反映。skill `github-actions-cron-best-practice` 準拠（cron `:00`回避・workflow_dispatch併設は既存）。
- ⚠️残課題：(a)クラウドルーティンの push 認証がGITHUB_TOKEN以外なら on:push が発火する（次回6/18の routine 実行で要確認。GITHUB_TOKENだと再帰抑制で発火しない＝その場合は routine に dispatch を追加）。(b)ローカルの generate_market_news.py / guides.html は今 GitHub より古い＝**次のローカル公開前に reconcile 必須**（巻き戻し再発防止・SESSION冒頭で対応）。(c)#6-9 履歴の復元は任意（表示外）。

### ✅ 2026-06-17 経済指標「結果速報」を複数指標対応（FOMC＋日銀が同時/連続でも両方表示）
- **問題**：`indicator-result.json` が単一オブジェクト＝`indicator-result` ルーティンが毎回上書き→重要指標が2つ以上（今日FOMC・明日日銀）あると古い方が消える。`generate_market_news.py` の `_load_indicator_result`/バナー/preview本体も1件しか描画しない設計だった。
- **修正①（generate_market_news.py・commit 660eee→デプロイ済）**：`_load_indicator_results()`（複数版・`{"results":[...]}`/旧単一/配列を後方互換で読む・verified＆当日〜翌日のみ・新しい順）を追加。バナーは1件=従来/2件以上=「🇺🇸FOMC ＋ 🇯🇵日銀 の結果速報（N件）」、preview本体は結果セクションを**複数ループ描画**。py_compile＋2件モックの実地テスト合格。**on:push で本番再生成が success 実証**（index生成エラーなし）。
- **修正②（indicator-result ルーティン trig_0183wxDTjBRPNzWBtEM1MfsM・更新済）**：上書き→**マージ保存**。既存resultsを読む→当日発表の重要指標を各々オブジェクト化（同日FOMC＋日銀なら2件作る）→(基準日-1)より古い・同key同dateを除去→今日の分を追加→`{"updated_at":..,"results":[..]}` で保存。**別日連続も同日複数も両方並ぶ**。次回6/18 23:13 JST から有効（FOMC/日銀の実結果で発動）。
- ⚠️ ローカル `generate_market_news.py` は今回 GitHub から取り込んで編集したので reconcile 済み。ただし guides.html 等は依然ローカルが古い＝ローカル公開前の reconcile は引き続き必要。

### ✅ 2026-06-18 早朝 「日銀がトップから消えた」を修正＋表示窓拡張（＋🚩FOMC要検証＝明日の宿題）
- **原因**：日銀決定会合(6/16・利上げ1.0%)の結果が出ていたが、今夜23:13の indicator-result routine が**マージ修正の適用前（旧・上書きlogic）に走り FOMC(6/17) で上書き**→日銀消滅。加えて表示窓が「当日+前日」で 6/16 は 6/18 には古すぎた。
- **対応（全てデプロイ済）**：(1)**日銀(6/16)を git(241f112b02)から復元**し FOMC とマージ→`indicator-result.json = {"results":[FOMC 6/17, 日銀 6/16]}`（commit cf52fe92）。(2)`generate_market_news.py` の `_load_indicator_results` 表示窓を **delta<=1→<=3（4日間）**に拡張（commit 34c15c4e・on:push再生成success・バナーに「FOMC ＋ 日銀 の結果速報(2件)」＋preview本体に結果2セクション 確認済）。(3)`indicator-result` routine(trig_0183wxDTjBRPNzWBtEM1MfsM)の**剪定窓も基準日-3に統一**＋**「発表前の指標を結果として書かない」ガード＋一次/通信社ソース必須**を追加。
- **🚩 明日の宿題（最優先・未解決）＝FOMC結果の信頼性検証**：現行 `indicator-result.json` の FOMC(event_date 6/17・headline「政策金利3.50〜3.75%据え置き・タカ派」)は、**今夜23:13に出典＝個人ブログ系(unboxfuture/stocktitan等)で書かれた＝発表前の見込みの疑い**（economic-events.json では FOMC は 6/18・米時間6/17 14:00発表＝日本時間6/18未明）。**6/18の実際のFOMC結果をWebSearchで検証し、現行の数値が違えば訂正、正しければ出典を一次(Reuters/Bloomberg/Fed)に差し替える**。indicator-result.json を直接APIでPUT（SYNC禁忌・GitHub側）すれば即反映可（generate_market_news.py を触ればon:pushで再生成）。日銀(6/16・1.0%利上げ)は verified 済みで信頼OK。
4. ✅完了（2026-06-17）：Track 1を研究日誌**#10「『当てる』より『飛ばさない』——ケリー基準と破産確率」**として公開（`guide-signal-lab-010.html`・図解6枚・独立Opusコンプラ判定=白・HTTP200確認）。⚠️ledgerは routine管理(SYNC禁忌)なので**GitHub現行版を直接APIで編集し次番号010→011にbump**（明朝6:10 routineの#010上書きを回避）。`gh`未インストールのため `market-news-config.json.json` のtoken流用でPUT。

---

## 🔜 明日の予定（2026-06-17・2トラック並行・オーナー決定 2026-06-16夜）
1. **signal-lab：リスク管理/ロット最適化モデル**（＝合意済みの「次の一手」）。検証済みの期待値Rを「最適ロット(分数Kelly)・想定ドローダウン・破産確率・資金曲線」に変換＝“飛ばさず複利”の核。※選別タグ(tier)は20年日足で期待値ゲートにならず**棄却済**（intradayでの再検証は任意）。研究基盤は十分強力なので「一旦寝かせて前向きNを貯める」も可。
2. **日本株ダブルバガー精度アップ（並行・新トラック）**：signal-labの**期待値(R)＋FDR＋前向き**手法をJP株に適用。オーナー実トレード手法＝**「前日の値上がり率が大きい × 売買代金が大きい」銘柄中心**を起点に「上がりやすい株/危険な株」の傾向を割り出し**期待値**を上げる。データ＝Yahoo chart API直叩き(コード.T・前日比%・売買代金≒終値×出来高)。既存ファネル/base-rate知見は memory `project_jp_doublebagger` 参照（『大きく動く株は注目だが素の上位は宝くじ/落ちるナイフ』＝サブ条件×期待値で継続上昇と危険株を分離）。
- 💡オーナーが自ら「勝率→期待値」と言い直し＝今日の学びが定着。以後はsignal-labもJP株も**勝率でなく期待値**で評価する。

---

## 🆕🔬 2026-06-16 signal-lab を「多数仮説スイープ＋前向きトラッカー自動昇格」に拡張（実装・同期済／残り＝routine差し替え）

オーナー相談「検証の回数・幅を増やしてライバルに差をつけたい・記事は朝1回でよい」への回答＝**回数より“構造”で勝つ二段構え**を実装。

- **`signal_lab_sweep.py`**（新・SYNC済）＝仮説グリッドを全数検証（in-sample 候補出し）。**最小N＋BH-FDR多重検定補正**で“偶然の勝てそう”を除外。**LLM不使用＝ほぼ無料で好きなだけ回せる**。`--json` で候補出力。
- **`signal_lab_tracker.py`**（新・SYNC済）＝登録日以降の **out-of-sample** だけでN蓄積→**方向対応の自動昇格**（edge=前向きCI下限>43%／gate=前向きCI上限<43%／N≥80）。サブコマンド `update`/`register`/`table`。SEEDは本体内。
- **`signal-lab-tracker.json`**＝状態ファイル＝🚫**SYNC禁忌**（routineがGitHub側でupdate/commit。SEEDから初回自動生成）。リンターの SYNC_FORBIDDEN にも追加済。
- いずれも固定オラクル **`signal_lab_verify.py` を import**（単一ソース・編集不要）。運用手順書＝**`SIGNAL_LAB_SOP.md`**（SYNC済）。
- **2026-06-16 実データ(894件/決済済723)初回スイープ**：FDR通過5本＝**指数×ロング55%（✅本物のエッジ候補・CI下限47%）**／メタル全体27%・メタル×ロング18%・メタル×逆張り18%・下降×ショート27%（回避ゲート候補）。lab#5の blocked=True 56.9% は **FDR非有意(q=0.25)＝過大主張を正しく抑制**。
- **✅ cloud routine `signal-lab-daily`（trig_01V4A37Xow1vx2QAAvYwzR57）差し替え済み**（2026-06-16・Chrome経由でプロンプト更新・検証済）。既存の公開ゲート（verify＋Opusコンプラ＋エスカレ）は**一字も触らず**末尾に「tracker update→sweep→register→題材選定」を追記マージ。毎朝6:10から新フローで稼働。
- 🚨 不変の鉄則＝昇格は「ライブ配信フィルタ/信頼度へ反映する“候補”の旗立て」のみ。**発火エンジン・配信条件には自動で触れない**（人間が最終反映）。
- **🕰️ 検証データ拡張＝日足リプレイ・バックテスト（実装/実証済）**：`signal_lab_backtest.py`（新・SYNC済）がライブ発火エンジン（`detect_signals` 等を import）を**過去20年の日足にリプレイ**。初回＝**19,103発火/16,222決済（2006〜・ライブの約18倍・全レジーム）**。`signal_lab_sweep.py` に `--log` 追加。`signals-log-backtest.json` は派生・大容量＝**SYNC禁忌**（ローカル/週次再生成）。**使い分け＝バックテストはin-sampleの発見＋レジーム頑健性チェック、昇格はライブ前向きトラッカーが主役**。詳細＝`SIGNAL_LAB_SOP.md`。
  - 20年所見：✅メタル×ロング52.9%・BTC×ロング52.1%・指数×逆張り47.6%・指数×ロング44.7%／⛔other_fxクロス38%・ショート全般39%・**逆張り買い全般39.8%（指数限定で有効）**。ライブ1か月の「逆張り買い有望」は20年では平均負け＝**過度な楽観をバックテストが冷ました**。intraday は Yahoo 約2年が上限（日足10〜30年）。2年超の時間足は Dukascopy(無料) 等を別途（※histdataはJSトークンで自動取得困難・Dukascopyは時間足単位で膨大＝自動長期化は重い）。
- **🆕 2026-06-16 期待値(R)分析に進化**：sweep/tracker を**勝率→期待値（1トレード平均R。SL=-1R/TP1=+1.33R/TP2=+2R）**で判定に更新。`sweep` は平均R＋「期待値≠0」のBH-FDR、`tracker` の昇格も**前向き平均RのCIが0を跨がない**かで判定。**勝率45%でも期待値プラスがあり得る**（例：macd_golden 45%でも+0.077R）のが見えるようになった。
  - 20年日足の黒字エッジ（期待値順）：**BTC×ロング+0.317R・メタル×ロング+0.296R**・BTC+0.244R・メタル+0.208R・RSI過熱ショート+0.158R・指数逆張り+0.124R・macd_golden+0.077R。赤字：other_fx(-0.09R)・other_fx逆張り(-0.18R)・**bb_lower_touch(-0.07R)**。
  - 2年FX黒字：rsi_oversold_bounce+0.140R・高値ブレイク+0.096R・上昇×ロング+0.066R・逆張り買い+0.054R（全体でも+0.027R＝TP2の伸びで僅かプラス）。
  - 前向きトラッカー登録済み（期待値で前向き検証中）：指数/メタル/BTC×ロング(日足)・指数逆張り(日足)・other_fx/ショート/下降(回避ゲート)・指数ロング(全足)・rsi_oversold_bounce。Nが貯まれば自動昇格。
- **🆕 2026-06-16 選別ゲートの期待値検証＝棄却**：エンジン既存の選別タグ(elite/good/neutral/avoid)を20年日足に付与し期待値検証→**ライブN=304の単調性(avoid−0.25→elite+0.76)は再現せず**、日足では avoid +0.05R / elite −0.05R と**逆転〜フラット**。選別タグはintraday逆張り向けの設計で、`avoid`が拾う飛びつき買いが日足の上昇トレンド資産で勝つため。**＝選別タグは日足の期待値ゲートにならない（小サンプル/intraday特有の artifact を20年が棄却＝過学習防止が機能）**。固定オラクルに `tier` フィルタ次元は追加済（intradayでの再検証は可）。**日足の期待値ゲートは「資産・文脈の選別」**（BTC/メタル/指数ロング・RSI過熱ショート・macd_golden を取り、other_fx/bb_lower単体/ショートを避ける）。
- 💡「本当に勝つには」＝**勝てる土俵（メタル/指数/BTCの押し目・売られすぎ逆張り）で、勝率でなく“期待値R”で測り、厳格なリスク管理で淡々と**。FX intraday長期は高コスト×低期待値で見送り、期待値分析に資源を振った。

---

## ✅ 完了タスク：学びコンテンツ強化（実装＋公開とも完了・2026-06-16）

> **【2026-06-16 完了】Workflowで実装→公開まで完了。api.github.com 復帰後に同期165/0・update-market-news 起動成功（run 04:27Z success）・ライブ反映確認済み。次セッションはこのタスクは対応不要。**
>
> **✅ 完了（ローカル・検証済み）**
> - **タスク1 ナビ10ボタン化**：`📚解説記事`の直後に `📖 投資本`→`guide-investment-books.html` を追加。反映＝guide-*.html **75本**＋生成スクリプト8本（generate_market_news 等の nav 15ブロック）＋guides.html＋about/contact/privacy。投資本ページは自身が current。ツール更新＝`unify_navbar.py`（10ボタン標準）／新規 `apply_books_nav_scripts.py`（冪等）／`check_site_consistency.py`（NAV_LINKS 10件化）。モバイル375px＝2列×5行で崩れ無し（preview確認済）。
> - **タスク2 投資本28冊の説明文を各〜10行に拡充**：`guide-investment-books.html`（32.9→59.6KB）。Workflow（28執筆＋本別Opus法務監査）で 白27／グレー1(軟化適用)／黒0、統合28件・免責(disclaimer-banner＋kinsho-v1)存置、全文Opus監査＝**白**、内部リンク切れ0。タイトル/著者/難易度は不変。
>
> **✅ 公開完了（2026-06-16・api.github.com 復帰後）**
> - `sync_to_github.py` 165/0（保留7ファイル＋docs 全push）／`mw.py trigger update-market-news.yml` 成功（run 04:27Z success）／ライブ確認＝guide-investment-books.html 拡充版 HTTP200・index.html nav に投資本リンク反映・`CLAUDE.md` 9→10更新済。
> - track-record／youtube-summary／political-feed／weekly／monthly は各workflowの次回実行で nav 反映（自動・待てばよい）。
> - 📌 原因＝Norton ではなく **GitHub の一時レート制限**（急速push約81件後・一晩で自然解除）。Nortonプログラム制御は全許可88・遮断0で無実。⚠️教訓＝**大量push時はタイムアウトしうる→翌日/数十分後に sync_to_github.py 再実行で残りが通る（成功分はキャッシュ）**。⚠️`sync_to_github.py` の GET timeout は 15→60秒に延長済。⚠️`git push` は禁忌（必ず sync_to_github.py）。
>
> ---
> 以下は元の実装計画（参考・実行済み）：

## 旧・次セッション最優先タスク：学びコンテンツ強化（オーナー決定 2026-06-15／C案・**Workflowで一気に**）

オーナーが「投資本ガイドを探しやすくしたい」→ **C案＝ナビに10個目のボタン追加**＋**投資本の説明文を各〜10行に拡充**に決定。**ダイナミックワークフロー（Workflowツール＝多エージェント）で一括改修**してほしいと明示（重い作業なので新セッションでまとめて実施）。Workflowのopt-inはこの指示で成立済み。

> 💡 設計メモ：CLAUDE.mdは「ナビ9ボタン維持（10で崩れる）」だが、**モバイルは2列グリッド＝10ボタンは5行×2でむしろ綺麗**（9だと1個あぶれる）。崩れ懸念は薄い。真のコストは「全ページのナビ差し替え」だけ＝Workflowの得意分野。

### タスク1：ナビに10個目のボタン（全ページ一括）
- 追加：**`📖 投資本` → `guide-investment-books.html`**（絵文字/ラベル/挿入位置はオーナー最終確認。推奨＝`📚 解説記事`の直後、または末尾`📺 YouTube要約`の後）。※`📚`は解説記事で使用中なので本は`📖`等で差別化。
- ⚠️ナビは**全ページに在る**＝一括更新対象：
  - **生成スクリプト**：`generate_market_news.py`（6コアページ）/`generate_youtube_summary.py`/`generate_track_record_page.py`/`build_political_feed_page.py`/`auto_weekly_strategy.py`/`auto_weekly_review.py`/`generate_monthly_report.py`
  - `guides.html`（静的）
  - **既存 `guide-*.html` 約65本**（各自のnavブロック）
- ⚠️各ページで`nav-btn current`の位置が違う＝**ブラインドsed不可**。Workflowの`pipeline`で**1ファイル=1エージェント**が読んで「`youtube-summary.html`のボタン行の直後（or解説記事の直後）」に新ボタンを挿入。`isolation:'worktree'`推奨（並列編集の衝突回避）。
- 検証：`grep -L "guide-investment-books.html" guide-*.html` 等で**漏れ0件**を確認。生成スクリプトもgrepで確認。preview実機（375px幅）でモバイルのライト/ダークのグリッド崩れ無しを確認。
- 完了後 `CLAUDE.md` のナビ記述（9→10ボタン・対象ファイル数）も更新。

### タスク2：投資本ガイドの説明文を各〜10行に拡充（`guide-investment-books.html`）
- 現状＝9系統・**約30冊・各説明1-2行**。→ **各 約8-10行**に拡充（オーナー「二行では魅力が伝わらない、せめて十行」）。**タイトル・著者・系統・難易度は確定済み＝変更しない**。
- 各本に書く（自分の言葉で）：①どんなアプローチ/系統の本か ②誰向け・どんな悩みに効くか ③難易度・読みやすさ・ボリューム ④なぜ定番か/歴史的位置づけ ⑤当サイトのどの無料記事と相性が良いか（内部リンク）。
- 🚨**コンプラ最重要＝著作権**：本の**中身の詳細要約・長い引用・章立て転載は絶対しない**。「どんな本か」の紹介に徹する。断定・効果保証（必ず儲かる等）・銘柄/手法推奨は禁止。冒頭disclaimer-banner＋末尾`data-disclaimer="kinsho-v1"`維持。
- Workflowで30冊の拡充文を並列生成→1ファイルに統合。**公開前にOpusコンプラ監査（著作権=要約しすぎを特に重点）**。🟢でなければ修正。

### タスク3：公開・検証
- `python mw.py check` → `python sync_to_github.py` → `python mw.py trigger update-market-news.yml` → ライブHTTP200確認。ナビ全ページ反映＆モバイルグリッドをpreview実機確認。

### 参考（現状・このセッションで作成済み）
- `guide-investment-books.html`（公開済・32.9KB・確定書籍リスト30冊＝拡充の土台）。`guide-learning-roadmap.html`（学習ロードマップ）と相互リンク済み。
- 現ナビ9ボタン順：🏠index→🚨political-feed→📊track-record→📅calendar→📚guides→🩺market-health→🔥hot-assets→📈charts→📺youtube-summary。
- ⚠️FOMC議長は**ケビン・ウォーシュ**（2026-05-22就任）。旧記事`guide-fomc-2026-04.html`（パウエル続投）と`sns-post-daily`が古い→別途要修正。

---

## 🆕 2026-06-13（追記セッション）プライベートクレジット解説記事を公開 — まずここ

**テーマ＝ユーザー依頼でプライベートクレジットの専用解説記事を新規執筆・公開**。下の「研究日誌の全自動公開」は同日メインの超ロングセッション。

#### 🏦 guide-private-credit.html を公開（中立整理・Opusコンプラ🟢白）
- **きっかけ**＝ユーザー「プライベートクレジットの記事出した？ なければ仕組み・危険性・リーマン級かを書いて」。既存は `guide-bank-stocks-2026-05.html` にリスク要因として1行言及のみ→**専用記事を新規作成**。
- **公開**＝`guide-private-credit.html`（44.9KB・読了13分・バッジ「金融リスク解説」＝速報・タイムリー欄最上段。commit df23f52／guides da691c0／generate_market_news ca8463c）。整合性チェック✅→sync 161/161→update-market-news起動。ライブHTTP200・カード・バッジ反映確認済み。
- **内容（断定回避・🟢🟡🔴中立）**＝①仕組み（非銀行の直接融資＝BDC/ダイレクトレンディング・SVG図1）②急拡大の背景（低金利の利回り探し＋銀行規制強化の空席埋め）③5リスク（不透明性／借り手脆弱＝IMF「借り手の1/3で利払い>利益」／審査ゆるみ／レバレッジ重ね掛け＝バックレバレッジ／流動性ミスマッチ＝解約ゲート5%・SVG図2）④2025のFirst Brands・Tricolor破綻（**個社の不正が主因＝市場全体の崩れではない**）⑤**焦点「リーマン級か」＝IMF/FSB/野村/ピクテ/英中銀いずれも「現時点ではリーマンに近いとは言えない」＋2008比較表（銀行接続が総貸出の数%・BDCレバ規制2倍・長期ロック資金・破綻は個社不正）。ただし「不透明なまま拡大続けば将来システミック化し得る」と留保**⑥日本の生保・年金経由の波及リスク（国内生保は2026年度も継続だが厳選姿勢）⑦観測チェックポイント。
- **Opusコンプラ**＝🟢白「そのまま公開OK」（無登録投資助言・断定・煽り・銘柄/ファンド推奨いずれもクリア、ディスクレイマー三重構成）。任意品質改善1点のみ適用＝FRB議長「最大1000億ドル」発言の帰属を「当時の初期の過小見積もり」と明確化。出典＝IMF/FSB/野村ウェルスタイル(小髙)/ピクテ/ブルームバーグ/CNBC/ケンブリッジ。
- **横展開メモ**＝`publish_article.py` は `--category` が既存バッジ文字に無いと「記事一覧（＝速報・タイムリー欄）の最上段」へフォールバック挿入。`check_site_consistency.py` はバッジ文字を検査しないので**独自バッジ文字OK**（今回「金融リスク解説」を新設）。

---

## 🆕 2026-06-13 セッション（同日メイン・超ロングセッション）

**テーマ＝研究日誌の全自動公開システム完成＋運用ツール一式（超ロングセッション）**。すべて sync 済み・ライブ反映済み。

#### 🤖 研究日誌を「全自動公開」に移行（本日の主役・オーナー承認）
- 動機＝ユーザー「レビューに時間がかかりすぎると本末転倒」。**時間の9割は決定論で自動化でき、人の判断が要るのはコンプラ(法務)1点だけ**という設計。
- **新ツール（SYNC入り）**：`signal_lab_verify.py`（固定の独立オラクル。claims.json の全 k/n を signals-log から独立再計算して突合＝**捏造は原理的に通らない**＋『30秒まとめ』%完全性＋SVGはみ出し＋**未対応フィルタキーは即赤**。exit 0/1）／`finalize_signal_lab.py`（下書き→公開HTML。head拡張・noindex除去・meta-line日付化・任意号対応）。
- **routine `signal-lab-daily`（trig_01V4A37Xow1vx2QAAvYwzR57）を全面改修**＝下書き＋labnotes＋**claims.json**生成→自動公開ゲート。**公開方針（ユーザー決定）＝検証緑かつOpusコンプラが「黒でなく要協議でもない」なら自動公開。🟡グレー(軽微修正でOK)は「コンプラ担当Opus自身が修正適用→数値再検証→別の独立Opusが白を確認」してから公開。🔴黒・要協議・検証赤・未対応次元・opus不可はエスカレ**（REVIEW.mdに🚩）。⚠️publish の `--category` はバッジ文字「AIシグナル研究日誌」＝**絵文字なし**（🧪は--emoji）。
- **🛡️ 監督付きテストで穴2つを公開前に発見・修正**：(a)routineがゲートを編集してしまう→プロンプトで編集禁止＋実行前に `git checkout` で確定版に戻す、(b)未知フィルタキーを黙って無視→即赤ガード。`blocked`(sr_runway)フィルタも私が追加。
- **公開した研究日誌3本**：#4(金ロング方向交絡・手動全工程レビュー)／#5(壁ありblocked逆転・グレー軽微修正後・私が手動仕上げ)／**#6(完全自動＝新グレーフルフロー実証・独立再検証10/10緑)**。**次回06:10から無人運用（#7〜）**。人間の役割はエスカレ回のレビューのみ。

#### 🚑 panic-scan 復旧（5日間停止していた）
- `panic_bounce_scan.py` の死にコード変数 `Vv` が、価格にNaN行が混ざる日だけ配列長不一致(190 vs 189)で IndexError→main全体クラッシュ。**該当行を削除して修正**・実走success確認。

#### 🩺 自動化の見張り番を新設
- `automation-health.yml`（09:30 JST）＋`check_automation_health.py`（SYNC入り）。**裏方の自動化（Actions5本＋routine3本）の沈黙の失敗を検知**。Actionsは実行成否、routineは出力鮮度で判定→異常時Issue化。health-check.yml(公開6ページ)の死角を埋める。GitHub実走success確認済。

#### 🐦 X投稿＝手動コピペに確定／📺 YouTube API試作
- **X**：2026-02にX API無料枠廃止＝従量課金のみ→ユーザー判断で**手動コピペ継続**。routine `sns-post-daily`（trig_01VkDY4djA8WAAZavhgu3j4M、07:00/19:00 JST）が朝晩のコピペ下書きを `drafts/sns/` に生成。自動化したいなら**Threads(無料)** が代替。
- **YouTube**：API自動アップロードを試作（`yt_auto/get_youtube_token.py`・`upload_youtube.py`・成功＝video id 1FTRZd4pNIY）。ただし**未審査アプリは非公開固定**で、ユーザーが**審査申請を中止**＝アップロードは手動継続。スクリプトは休眠で残置。⚠️ハマり=Norton SSL→`truststore`、cp932絵文字→`sys.stdout.reconfigure`、二重拡張子`client_secret.json.json`。`client_secret.json`/`token.json`はローカル秘密(SYNC外)。

#### 🎁 リードマグネット（メアド獲得）
- `investing-checklist.pdf`（「投資をはじめる前の基礎チェックリスト」12項目・Yu Gothic埋め込み・コンプラ安全）を作成し**メルマガ登録特典**に。`research/make_lead_magnet.py`で生成。NEWSLETTER_FORM文言を「🎁無料PDFプレゼント」に更新＋成功画面にDLボタン。`inject_newsletter.py` に**`--update`モード**追加（既存71ページの文言を一括置換）。全ライブ。

#### 🏦 市場健康度に金利パネル＋スワップマトリクスを追加（最後の依頼）
- `generate_market_news.py` の `build_market_health_html` に「④ 金融環境」セクション新設。`fetch_jp_10y`(財務省CSV・和暦変換)＋`fetch_rate_panel`(米=Yahoo ^TNX)で**日米10年債比較＋金利差を2回/日ライブ更新**。さらに**主要4円ペアのスワップ金利差マトリクス**(%と向きのみ・**金額なし**・Opus監査で🟡→軟化修正適用済＝向き中立色・為替リスク注記)。政策金利は `POLICY` dict で**手動メンテ**（会合時のみ）。
- ⚠️**今週レート更新どき＝6/16日銀・6/18 FOMC**。会合後に `generate_market_news.py` の `POLICY`（日0.75/米3.75等）を更新する必要あり。

#### 📋 次セッションの宿題
1. **🔴 政治金利の更新（6/16日銀・6/18 FOMC後）**＝`POLICY` dict を実際の決定値に更新（market-healthのスワップ%が古くなる）
2. **#2 GA+Search Console週次ダイジェスト＝保留中**（Google API設定が要・ユーザーが今回見送り）。やるなら私がスクリプト用意＋ユーザーが権限付与10分
3. **autodraft topicキュー枯渇**（⑫以降の補充。候補=金利と債券/単利と複利/ETFと投信/注文方法/PER・PBR）
4. 研究日誌の自動公開・エスカレ回の監視（REVIEW.md の🚩）
5. （任意）金利差を index のドル円付近に1行／推移グラフを charts に

---

## 2026-06-12（夜）セッション

**テーマ＝集客導線3本（サイト/YouTube/X）が全部開通した夜**

#### ✅ 記事2本公開（DCAは昼公開済み・計3本/日）
- **`guide-signal-lab-003.html`（研究日誌#3）**: メタル切り番効果→棄却、GC=Fロング12.8% vs ショート61.1%の方向交絡を発見。**公開前にライブsignals-logから全数字を独立再計算して照合**（labnotesと完全一致・指数のみ52.3→53.1%の微差=生成後のログ更新によるドリフトで正常）。Opus監査🟢白+予防修正3点（「優先バックログへ昇格」中和・図3交絡ヘッジ・母集団注記）。前向きトラッカーに指数×逆張り/他FX×逆張りを新設（基準=累計N≥80・CI下限43%超）
- **`guide-swap-points.html`（topicキュー⑪）**: 仕上げ8点＝定番処理＋曖昧出典削除＋「円キャリー（公開準備中）」誤記修正＋図3のX軸突き抜け修正＋図1アンバー箱の低コントラスト修正＋Opus監査指摘2点（「おすすめします」中立化・三倍デー因果説明の正確化）
- **🏁 autodraft topicキュー①〜⑪完走＝記事在庫ゼロ**。明朝のroutineは「全て下書き済み」と書いて安全に待機する設計。**⑫以降の補充が必要**（候補：金利と債券の基礎/単利と複利/ETFと投資信託/注文方法入門/PER・PBR入門。金利パネル実装と連動させると良い）

#### 🎬 YouTube初投稿（チャンネル開設済み・拡張で代行公開）
- **初Shorts公開**: https://youtube.com/shorts/bHCH4PLu1Ik（タイトル/概要欄=自動生成版・子ども向けでない・公開）
- **⚠️ 朝のタスクが走らなかった原因＝`DisallowStartIfOnBatteries`**（バッテリー駆動だとQueuedのまま）→ `Set-ScheduledTask`で許可に修正済み。明朝から正常稼働見込み
- **夜の運用フロー確立**: Claude in Chrome拡張（接続済み）で私がStudio操作を代行。**ユーザーはmp4ドラッグのみ（10秒）**＝私はローカルファイルをブラウザに渡せない制約のため。チャット添付なら完全代行可
- ⚠️ Studio操作の注意: タイトル末尾「#shorts」でハッシュタグ候補ドロップダウンが出る→Escで閉じる（放置すると#shortsviralが混入する）

#### 🐦 X初ポスト（@rx009898 マーケットウォッチAI）
- 初ポスト＝市況5資産まとめ＋YouTube動画リンク＋サイトリンク＋「※投資助言ではありません」。**毎日の投稿テンプレの原型**
- ⚠️ 新アカウントのため **graduated access（リーチ制限）中**＝毎日の継続投稿で自然解除。焦らず1日1〜2本
- ⚠️ X文字数＝日本語2単位/URL23単位で280上限。免責は短縮版「※投資助言ではありません」を使う（フル版だと-7オーバー）

#### 📋 明日のタスク（ユーザー承認済み）
1. **X公式APIで完全自動投稿**: ユーザーが developer.x.com で無料Developer登録（10分）→APIキー4点→私が「朝の市況ポスト自動生成+GitHub Actions投稿」を実装（無料枠500/月で十分。ブラウザ無人操作は凍結リスクのためやらない）。動画リンクポストは夜のアップ時に
2. 自動化残り3点: 週刊メルマガ下書きroutine（前提=MailerLite送信承認+送信元住所）/ Search Console週次レポート / 記事鮮度パトロール
3. トップページUX残り: 市場温度計ストリップ/金利パネル/新着記事カード/学習ロードマップハブ/記事検索
4. topicキュー⑫以降の補充相談
5. 夜のルーティン: YouTube動画アップ（ドラッグ方式）＋X動画リンクポスト

---

## 2026-06-11（夜）セッション

#### ✅ 2026-06-12（昼休み追記）：guide-dollar-cost-averaging.html 公開（topicキュー⑩消化）
- 💰投資の基礎知識・読了15分。仕上げ＝`research/_finalize_dca.py`（SVG1の右端ラベル viewBoxはみ出しクリップを修正＝**新パターンの重なりバグ**／SVG3点目「下落でやめるvs続ける」新規作成／Vanguard「年率2.3pt」→「最終資産で約2.3%差」に正確化）
- compliance(Opus)=🟢白「そのままOK」（調和平均の計算・Vanguard 2012 をWeb照合済み）。コミット 7ba4e71(記事)/fe50d2a(guides)/98508cc(履歴)
- 今朝の自動化ラッシュ全成功を確認済み（signal-lab #3下書き・swap-points下書き・日足スキャン・🌅今朝の3行）。**今夜の残り＝バックログ3点（X投稿/メルマガ/GSC/鮮度）＋トップUX残り＋signal-lab #3照合公開＋swap-points仕上げ＋YouTubeアップ**

**テーマ＝心理&リスク管理シリーズ第一期完結＋トップページUX第1弾**

#### ✅ guide-leverage.html 公開 — autodraft topicキュー①〜⑨完走（シリーズ計10本）
- 仕上げ＝**`research/_finalize_leverage.py`（今後の下書き仕上げの雛形）**：noindex除去／JSON-LD日付／kinsho-v1標準化（計3箇所）／meta-line公開形式化／タイトル副題を本文準拠に修正／meta desc誤字修正／**SVG3点目（レバ×ナンピン→維持率低下加速の比較図）を新規作成**／FXレバ規制の2段階導入（2010年50倍→2011年25倍）補足
- ⚠️ **routine下書きのSVGはラベル重なりが頻出**（縦軸ラベル×目盛り数字・注釈×軸/価格線、今回9箇所修正）→ **公開前にpreview（marketwatch-static）でライト/ダーク実機確認必須**
- compliance-reviewer(Opus)監査＝🟢白・黒ゼロ・「そのままOK」。コミット ee10271(記事)/1ff7504(guides)/6b9d641(履歴)。ライブHTTP200・カード・履歴・sitemap反映確認済み

#### ✅ トップページ「今朝の3行」＋重要イベントカウントダウン — ライブ稼働中
- `generate_market_news.py` に **`build_morning_digest_banner()`** 新設（commit 278bc6f）。センチメントバナー直下に配置
- 内容＝①値動き大きい順トップ3（8資産から自動抽出）②今日の経済指標（無い日は次のhighを「あとX日」案内）③VIX実数値＋5段階水準ラベル＋センチメント ＋ **CPI/FOMC/日銀会合/雇用統計の次回カウントダウンチップ**（3日以内は赤字強調・カレンダー導線つき）
- 朝(hour<12)=🌅今朝の3行／夕=🌇今日の3行に自動切替。VIX欠損・価格欠損・例外時は安全フォールバック（ブロックごと消える）。**事実とデータのみ＝コンプラ白設計**。毎日2回の自動更新に乗り人手ゼロ
- テスト＝`research/_test_digest.py`（モック単体テスト8項目＋ライト/ダーク確認ページ生成）
- ⚠️ 教訓：**ライブ反映確認で curl は GitHub Pages CDN の古いキャッシュを掴むことがある**→ PowerShell Invoke-WebRequest か時間を置いて再確認（今回30分監視が誤タイムアウト）

#### 📋 明日のバックログ（ユーザー承認済み・仕事後にまとめて実施）
1. **朝の自動生成物レビュー**：signal-lab #3下書き（routine初回06:10）→labnotes数字照合→公開／swap-points下書き（05:30生成見込み）／**DCA下書きの仕上げ公開（`_finalize_leverage.py`を雛形に）**
2. **YouTubeチャンネル開設＋初アップロード**（`yt_auto/out/2026-06-11/` に当日分生成済み・未アップ。明朝06:45に翌日分も届く）
3. **自動化4点**：①X投稿ドラフトroutine（毎朝・`drafts/sns/`へ生成・コピペ投稿2分・無人投稿しない）②週刊メルマガ下書きroutine（**前提＝MailerLite送信承認＋送信元住所登録**）③Search Console週次レポート（初回のAPI設定のみ手作業）④記事鮮度パトロール（月1・NISA/税制/規制の陳腐化検出）
4. **トップページ残り**：市場温度計ストリップ／金利パネル（米日10年債・政策金利＝サイト唯一の欠落情報）／新着記事カード3枚／**学習ロードマップハブ「初心者はここから」（シリーズ完結記念・SEO効果大）**／記事検索ボックス

---

## 2026-06-09〜11 セッション

**テーマ＝収益化の土台一式が完成した3日間**：メアド回収→アフィリ→研究日誌シリーズ創設→日次自動研究会→日足シグナル→YouTube自動化。

#### ✅ メルマガ（メアド回収）— MailerLite 稼働中
- アカウント=MailerLite（account `2419467` / form `189793597614196622`、無料1,000人枠、**シングルオプトイン**）
- 6コアページ=`generate_market_news.py` の `NEWSLETTER_FORM` 定数を `safe_write()` が `<footer>` 直前に自動注入（永続）
- 静的ページ（guide全部+guides）=`inject_newsletter.py`（冪等・SYNC入り）で注入済み。**フォーム文言変更時は6コア自動+このスクリプト再実行**
- 実地テストで購読者1件（本人）。一斉送信はMailerLite承認+送信元住所が必要（集めるのは可）

#### ✅ アフィリ（A8.net・DMM提携）— 15ページ稼働
- DMM株→nisa系・個別銘柄系11ページ / DMM CFD→日経・指数系4ページ。「広告」ラベル必須（ステマ規制）
- **新アフィリ追加=`inject_ads.py` の `ADS`（商品ブロック）と `PAGES`（商品→関連ページ）に追記して再実行**（冪等・SYNC入り）
- 商品→ページ対応の原則: FX→為替系 / Bitcoin→暗号資産系 / 株→株・NISA系 / CFD→指数系

#### ✅ 🧪AIシグナル研究日誌シリーズ創設（公開2本+自動化）
- `guide-signal-lab-001.html`=Phase2検証→**ムード門番を棄却**（一致11.8% vs 不一致56.6%の逆転）。SIGNAL_REDESIGN.md §9 に正式記録
- `guide-signal-lab-002.html`=ユーザーの押し目仮説→**上位足トレンド門番は「逆張り買い限定」で有望**（押し目買い54.7% n53 / 4h限定76.5% n17✅）。一律はまた逆転。**昇格基準を事前宣言済み＝新データで4h押し目買い n≥30・勝率50%超→配信信頼度反映を検討**
- 文体ルール＝噛み砕き統一（門番/ブレ幅(95%CI)/もしも検証/押し目・落ちるナイフ、30秒まとめ、SVG図解、kinsho-v1×3）
- guides.html に新カテゴリ「🧪 AIシグナル研究日誌」新設済み
- **routine `signal-lab-daily`（trig_01V4A37Xow1vx2QAAvYwzR57、毎朝06:10 JST）**=3視点で仮説1本/日を検証→`drafts/draft-signal-lab-NNN.html`+`drafts/labnotes/`(数字照合用生ログ)+`signal-lab-ledger.md`(台帳)を生成・コミット。**無人公開しない**（人間がlabnotes照合→公開）。番号は#3から続番
- 検証ツールはローカル `research/` フォルダ（SYNC外）: phase2_backtest.py / trend_gate_backtest.py / inspect_log.py（リモートraw取得）

#### ✅ 日足（1d）シグナル追加 — 記録のみで稼働
- `technical-alerts-1d.yml`（毎朝06:20 JST=NY引け後・`--timeframe 1d --no-email`）。初回手動実行で12本発火✅
- エンジン変更: fetch=日足450d直接 / クールダウン72h / **上位足=週足判定** / narrative対応。`evaluate_signal_outcomes.py`に**EXPIRY_DAYS_1D=21**
- 狙い=時間足勾配仮説（1h 27-39% < 4h 41-53% < 1d?）。数週間でnが貯まる→研究日誌ネタ
- ⚠️ローカルはyfinance不安定→**エンジンの実走テストは必ずActions（workflow_dispatch）で**

#### ✅ 記事公開4本＋キュー
- `guide-trading-journal.html`（売買日誌・心理シリーズ8本目）＝autodraft下書きを仕上げて公開（routineの下書きは冒頭免責がkinsho-v1タグ無しのことがある→要チェック）
- `guide-ai-investing-4types.html`（AIに上がる銘柄を聞くな・4類型）＝雑談から直接執筆・公開。研究日誌への導線
- **未公開の下書きが残り3本**: `drafts/draft-leverage.html`（心理シリーズ最終）/ `draft-dollar-cost-averaging.html` / 明朝 `swap-points` 生成見込み。仕上げ手順の参考=`research/_finalize_trading_journal.py`（noindex除去・kinsho標準化・meta-line公開形式化・公開は `mw.py publish`）
- topicキュー追加済み: 10=ドルコスト平均法 / 11=スワップポイント（ユーザー発案）

#### ✅ YouTube自動化 — 完成・毎朝06:45
- タスクスケジューラ `MarketWatch_YT_Shorts`（06:45・StartWhenAvailable・テスト発火成功 LastTaskResult=0）
- ランチャー=`yt_auto/run_all.py`。**⚠️重要教訓: ノートン360が「自動生成された.bat」を削除＆再作成ブロックする→この環境の自動化ランチャーは必ず.py**
- synth.py に `initialize_speaker`+リトライ（VOICEVOXコールドスタート対策）。fetch の日付ハードコード除去済み
- 成果物=`yt_auto/out/YYYY-MM-DD/`（mp4+title.txt+**description.txt=サイト→研究日誌→メルマガ導線+免責入り**）
- **残作業（ユーザー）＝チャンネル開設+毎朝の手動アップロード（2分）**。API自動化はリズム安定後

#### 📋 次セッションのタスク候補（優先順）
1. **朝の自動生成物レビュー**: signal-lab #3下書き（routine初回・おそらく切り番/銘柄相性検証）→labnotes数字照合→公開／leverage・DCA下書きの仕上げ公開
2. **YouTubeチャンネル開設＋初アップロード**（out/フォルダに毎朝届く）
3. 前向きトラッカー監視: 押し目買い4h（n≥30・勝率50%超で昇格検討）/ 日足シグナルのn蓄積
4. 朝の自動化ラッシュ: 05:30記事下書き → 06:10研究日誌 → 06:20日足スキャン → 06:45YouTube動画

#### ✅ 2026-06-08：guides.html モバイルUX改善（アコーディオン実装）
- **`guides.html`（SYNC済・commit 3020a87）**
- 54記事が縦並びで重すぎ問題を解決。カテゴリごとに「最新3件＋もっと見る（N件）」で折りたたむ
- **動作**：モバイル（≤700px）=ボタン表示・4件目以降非表示 / デスクトップ=全件表示・ボタン非表示
- ボタン数4個：速報29件 / 投資の基礎知識2件 / 投資指標2件 / テクニカル分析7件
- 展開後は「折りたたむ ↑」に切り替え＋クリックでカテゴリ先頭へスクロール
- **あわせてフッター修復**：以前のセッションで末尾が切れていた（kinsho-v1免責・スクリプト欠落）→ 完全版に修復

#### ✅ 2026-06-08：心理＆リスク管理シリーズ⑤「複利とドローダウン」公開
- **`guide-compounding-drawdown.html`（新規・SYNC済・HTTP200確認・compliance🟢白）**
- SVG3点（複利成長曲線/ドローダウン回復棒グラフ/ボラティリティドラッグ）
- コミット：07e1a1b(記事) / c122b44(guides) / efe94d6(更新履歴)

#### ✅ 2026-06-08：心理＆リスク管理シリーズ④「利益確定の心理」公開
- **`guide-profit-taking.html`（新規・SYNC済・ライブHTTP200確認・約47KB・compliance🟢白）**
- **タイトル**：「利益確定の心理と技術｜チキン利食いを止め、利を伸ばす仕組み」カテゴリ：🧠 投資の心理・メンタル
- **構成**：処分効果/プロスペクト理論（前半）＋期待値への影響・トレーリングストップ・部分利確（TP1/TP2）・事前ルール化（後半）。SVG3点（処分効果対比・トレーリング・2段階出口）
- **compliance修正5件（🟡→🟢）**：①「再現性のある成績」→「成績の安定を目指す考え方」②期待値数値例に「仮の例」注記③「理論上損なし」→スプレッド注記④「実践的です」→「考え方もあります」⑤「タダでもらった利益」→「損益分岐点以上にSLを移した状態」
- **コミット**：57a2222(記事) / d861e3b(guides) / 52a7032(更新履歴)
- **シリーズ計**: 心理3本（loss-cut/calm/profit-taking）＋リスク管理2本（position-sizing/risk-reward）= 計5本公開済

#### ✅ 2026-06-08：心理＆リスク管理シリーズ⑥「認知バイアス6選」公開
- **`guide-cognitive-biases.html`（新規・SYNC済・HTTP200確認・compliance🟢白）**
- SVG3点（システム1/2対比・確証バイアスファネル・アンカリング歪み図）
- 確証/アンカリング/後知恵/代表性/過信/ギャンブラーの誤謬 カテゴリ：🧠 投資の心理・メンタル
- コミット：e6a3b59

#### ✅ 2026-06-08：心理＆リスク管理シリーズ⑦「分散投資の本質」公開
- **`guide-diversification.html`（新規・SYNC済・HTTP200確認・compliance🟢白）**
- SVG3点（銘柄数↔リスク曲線・相関係数3タイプ散布図・効率的フロンティア）
- 非系統的リスク/系統的リスク/相関係数/効率的フロンティア/4種類の分散/危機時の相関上昇 カテゴリ：🛡️ リスク管理・資金管理
- コミット：89b980d(記事) / 93549ef(guides) / ce45a6e(更新履歴)

<!-- 2026-07-26 17:20 declutter: SESSION_HANDOFF が予算30KB超過のため退避。要点1行は handoff 側に残置。 -->
## 【2026-07-26 完了】autopublish の topicキュー補充＋枯渇の番人

- **⓪-✅autopublish の topicキュー補充＋枯渇の番人＝完了（7/26 13:54）**
  - **#3 は誤検知だった**: `charts.html` の `<title>`/description/og/twitter はライブで既に「150年価格チャート＆投資史年表」。手元の `charts.html` が **5/6 生成の古い成果物**（6コアHTMLはSYNC禁忌＝ローカルは更新されない）を見ての誤判定。**生成物のローカルコピーで判断しない＝ライブか生成スクリプトを見る**。残っていたのは CLAUDE.md のサイト構成表と market-news スキルの2箇所のみ＝修正済み。7/25 の残1だった `youtube-summary.html` も bare「50年」0件で解消を実測。
  - **#4 はバグではなく本当の枯渇**: topicキュー #1〜#24 をライブ `guides.html` と突合して **24/24 公開済み**を確認。`AUTODRAFT_GUIDE.md` が「該当が無ければ新規生成しない」と定めているので、7/20〜24 の連続スキップは**仕様どおりの停止**（＝エラーが出ないので誰も気づかない）。
  - **補充15件（#25〜#39）**: emergency-fund / earnings-season / financial-statements / overnight-gap-risk / overconfidence / market-participants / stock-split-buyback / sns-information-literacy / margin-trading / commodity-basics / correlation-risk / ipo-basics / reit-basics / market-hours / sunk-cost。**全件を `check_guide_draft.py` 検査7（トークン集合の同一/包含）と同一ロジックで既存199記事に機械突合＝RED 0件**。主題が近い4件（margin-trading／correlation-risk／sns-information-literacy／sunk-cost）は行内に「本記事はここに限定し既存記事へ誘導」の棲み分け指示を明記。
  - **⚠️ 見つけた落とし穴（記事系routineの指示を書くとき必読）**: クラウドの routine は **`research/` 配下や `_` プレフィックスのローカル専用ファイルを読めない**。当サイト独自の実測値（勝率・件数）を本文に書けと指示すると**出典を確認できないまま数値を書く**ことになる。→ キュー冒頭に「独自数値は公開済みページに載っている場合の引用に限る」を明記した。
  - **番人＝`check_automation_health.py` §⑤**（`check_topic_queue`）: キュー表から key を抽出→GitHub の `guides.html` と突合し、未公開が `QUEUE_MIN_REMAIN=5` 未満なら warn＝Issue。実データで **push前 0/24（＝停止中を正しく検知）→ push後 15/39 ✅** を両方確認。テスト `_test_topic_queue.py` 12アサーション全緑（表以外のバッククォート除外・`guide-alpha-extra` での部分一致誤判定なし・表破損時の分岐 を含む）。
  - sync 242成功/0失敗。反映確認＝raw で3ファイル（`check_automation_health.py`／`drafts/AUTODRAFT_GUIDE.md`／`CLAUDE.md`）。**翌朝 05:30 の autodraft-article が #25 `emergency-fund` から再開**する見込み。

#### 🔜 次のトピックキュー
| # | キー | テーマ |
|---|------|--------|
| ⑧ | trading-journal | トレード日誌の活用 |
| ⑨ | leverage | レバレッジの仕組みとリスク |

---

#### ✅ 2026-06-08：YouTube 自動化チャンネル — 第1本目 Shorts 動画を手動試作完了

- **成果物**: `C:\Users\info0\OneDrive\デスクトップ\新しいフォルダー\yt_auto\output.mp4`（48秒・1.3MB・H.264/AAC・1080×1920）
- **パイプライン 4スクリプト（全完成・手動で通し確認済み）**:

| スクリプト | 役割 | 出力 |
|---|---|---|
| `fetch_and_script.py` | Yahoo chart API → 5銘柄取得 → 台本生成 | `script.txt` / `meta.json` |
| `synth.py` | VOICEVOX No.7アナウンス(id=30) → 行ごとWAV → 連結 | `narration.wav`(48s) / `timings.json` |
| `make_slides.py` | PIL 1080×1920 縦型スライド×9枚 | `slides/slide_00〜08.png` |
| `make_video.py` | ffmpeg(imageio-ffmpeg同梱版) concat → MP4 | `output.mp4` |

- **依存ライブラリ**: `pip install imageio imageio-ffmpeg`（ffmpegバイナリ同梱。wingetのGyan.FFmpegはインストール失敗したため不使用）
- **VOICEVOX**: `http://127.0.0.1:50021` で起動済みが前提（バージョン 0.25.2）
- **次のアクション**: ①output.mp4 を視聴して品質確認 ②YouTube Studioに手動アップロードして反応を見る ③タスクスケジューラで毎朝自動実行（`run_all.bat` 作成）

#### 🗺️ 収益ロードマップ（2026-06-08 確定版）

| フェーズ | やること | 期待収益 | 難易度 |
|---|---|---|---|
| **今すぐ** | アフィリエイト導入（記事にリンク追加） | 月5〜30万 | ★☆☆ |
| **1〜2ヶ月** | noteプレミアム（週次レポート販売） | 月3〜20万 | ★★☆ |
| **3〜6ヶ月** | YouTube自動化チャンネル | 月10〜100万 | ★★★ |
| **6ヶ月〜** | スクリーニングSaaS | 月100万〜 | ★★★★ |

- Runway MCP（AI動画生成）は毎日自動化には月$200〜のコストで非現実的 → まず静止画パイプラインを量産、収益化後に検討
- 「他の案も検討中」→ 明日詳細を相談予定

---

## 🆕 2026-06-07 セッションの続き（最新・まずここを読む）

#### 🌙 2026-06-07（夜の続き）：戦略の実証 → 日本株2倍株＆政策テーマ → 日経見送り → 心理記事#2公開
> 詳細は memory `project_mt4_ea_validation` / `project_jp_doublebagger` / `project_content_psychology_strategy` に反映済。

- **① MT4/戦略バックテストの大結論**：MT4(BigBoss/ProCon-Max)のテスターが**勝ちトレードを損失として記録する不具合**を発見（モデリング品質n/a・チャートエラー約2000件）→ **MetaQuotes-Demo(login `174318935`)＋「始値のみ」で正しく検証可能に**。逆張りEA(`MeanReversionBounce_EA.mq4`)＝**実在するが薄い(PF1.0-1.3)・レンジ専用・直近減衰**。3人チーム提案の順張りトレンドフォロー(`_trendfollow_backtest.py`)も**実体はBTC大相場頼みで再現性なし**。**結論＝この18銘柄を単純ルールで回す万能の自動売買は無い。エッジは裁量の「フィルタ/規律」として使うのが正解**。
- **② 日本株ダブルバガー＆政策テーマ（非公開・個人用）**：全東証内国株3,734→ベースレート分析(2倍株=叩き売られ+インフレ業種)→241→黒字×割安×高ROE 81→＋成長48→**3人チーム精査で精鋭9に確定（T1本命5：松田産業/地主/ロードスター/DOWA/サンフロ ・T2要確認4：フィル/円谷=落ちるナイフ待ち/内田洋行/日清）**。オーナー分類(IRBank)で👑18/機関30。高市政権×骨太2026の17戦略分野→政策テーマ→**出遅れ×割安19件**（過熱半導体/防衛大型は除外）。🔗**DOWA(5714)＝2倍株T1∩政策テーマの三冠**。成果物＝**`_jp_doublebagger_watchlist.html`(3タブ・👑/🎯フィルタ)＋`日本株ダブルバガー_精鋭9_非公開.pdf`(スマホ可)**。ツール群`_jp_*.py`＋キャッシュ`_jp_cache/`等。**全ローカル・未SYNC・公開NG（特定銘柄=無登録投資助言業/景表法=黒）**。次＝個社カタリスト/循環性精査・自己資本比率regex修正。
- **③ 日経(N225_JPY)スイング判断**：高値68k→63.9kの急落で「ゾーン下限」買い検討→**🟡見送りが正解**（落ちるナイフ＋中旬イベント集中(CPI/FOMC/日銀/骨太)＋ドル円160=円安追い風だが介入リスク）。**買いトリガー＝63,540死守して反発 or 64,441奪回。MT4に63,540/64,441アラート推奨**（システムのシグナルメールはNKD=F監視＝参考程度・BigBoss CFDとは別物）。
- **④ 投資心理シリーズ第2弾を公開**：**`guide-trading-psychology-calm.html`「感情のコントロール・平常心」公開済（ライブHTTP200・compliance🟢白・SVG3点・内部リンク2本）**。フロー＝content-writer(opus)→compliance-reviewer(opus)→preview(localhost:8765・`.claude/launch.json` marketwatch-static)でSVG実機確認→`mw publish`。**シリーズ計 心理2+リスク管理1。次のautodraft topicキュー＝③risk-reward（リスクリワード）**。

#### ✅ 2026-06-07：シグナル前向き検証（タグ実装後の本物データ48件）＋勝率アップ施策を【表示/記録のみ】実装
- **きっかけ**：ユーザーが「勝率アップ＝資産を増やす戦略・戦術の提案とバックテスト」を希望（日曜・時間あり）。SIGNAL_REDESIGN/選別ティアの続き。
- **データ＝ライブ signals-log.json（raw取得・`_signals_live.json`）。総476件・決済済み374件（4H=167/1H=207）・期間5/20〜6/7（約18日・単一レジーム）**。⚠️ **TP2バグ健在**（outcomeに'tp2'=0、hit_tp2_atで別途検出＝39件）。新規ローカル解析ツール `_strategy_backtest.py`/`_strategy_refine.py`/`_xtab.py`/`_recon.py`（未SYNC・既存_*.py同様）。
- **🎯 最大の収穫＝前向き検証データが使えるようになった**：selection/sr_runway は **6/4から記録開始**→決済済み**48件**が in-sample（〜6/3でルール化）より後の**本物の前向きサンプル**。
- **前向きの結論（n一桁・方向性確認であって確定でない）**：
  - ✅ **核のエッジ「売られすぎ逆張り」は再現**：逆張り系 +0.181R(45.8%,n24) vs 飛びつき/順張り系 −0.089R(33.3%,n15)。**bb_lower_touch +0.333R(53%,n15)** が主役。**macd_golden ロングは 0勝7敗(−1.0R)** ＝飛びつき＝負け筋（機構的にも妥当）。
  - ⚠️ **選別ティアの単調順序は崩れた**：**elite だけ強く再現(+1.39R全/+0.78R 4H・勝率83/67%・n6/3)**、しかし **good は in-sample(+0.364R)に反して −0.30R**（neutralと分離できず）。avoidティアは“汚い”（macd_goldenを5/7しか拾えず勝ち型混入で−0.04Rに薄まる）＝**型(飛びつき)の方がcomposite ティアより負け筋を綺麗に切れる**。
  - sr_runway：clear +0.102R(n36) > blocked −0.056R(n12)＝方向は再現も効果小。discipline_filter は決済0件＝まだ判定不可。
  - 建値ストップ(+1R)：4H167で −0.028R→+0.044R（SL負け102中12件を救済）だが**MFE/MAEだけでは「勝ちを建値で殺す副作用」を検出できず過大評価＝上限**。
- **資産シミュ（初期100万・固定比率1%・複利・4H）**：フィルタのリターン差は小さいが**ドローダウンと連敗を劇的圧縮**（全部取る DD10.2%/連敗10 → good+elite DD2.0%/連敗2）。＝このシステムの資産増の本質は「大きく勝つ」でなく**「滑らかな曲線で生き残り安全にサイズを上げる」**（MFE分析＝右裾薄い平均回帰スキャ、と整合）。
- **実装＝ユーザー選択で【表示/記録のみ・送信ゲート不変・可逆】の3点（commit a5224ac / 2ba73d5）**：
  1. **飛びつき順張りのソフト格下げ**（`calc_confidence_score`）：primary型が macd_golden/ma_golden/high_break かつ severity=buy で **信頼度 −2 ＋ factor「飛びつき順張り(前向き負け筋)」＋ 件名に🐢タグ**。`confidence.chasing_downgrade` を記録。型ベースがティアより綺麗（avoidが2件取りこぼした分も捕捉）。
  2. **good補正 +1→0**（elite +2は維持）＝前向きで崩れた補正を外す。
  3. **建値ストップ+1R を `MY_TRADING_RULES.md` に追記**（手動の出口戦術・過大評価の注意つき・前向き記録で確認）。
  - ⚠️ **発火・メール送信可否・ロットには一切不変**（confidenceは件名⭐・本文・log のみ／送信は filter_send_email が独立制御）。UTF-8 compile✅・ユニットテスト✅（飛びつきbuyは⭐⭐→⭐に格下げ・逆張り/ショートは無傷）・mw check✅・sync済。**次回 technical-alerts 実行から自動反映**（trigger不要）。
- **次（前向き検証の継続）**：①2〜4週ためて **elite と 逆張りエッジが別レジームでも再現するか** ②discipline_filter の決済データが貯まったら green vs red 確認 ③chasing_downgrade の実勝率で「ソフト格下げ→送信ゲート/件名昇格」を判断 ④建値ストップの実挙動記録。**まだ本採用しない**（18日・単一レジーム・多重比較・n一桁の限界）。memory `project_signal_edge_research` に要点反映済。

#### ✅ 2026-06-07：「骨太の方針2026」予告解説記事を公開＋発表ウォッチを設置（速報追記が宿題）
- **きっかけ**：ユーザーが「骨太の方針は6月のいつ発表か」と質問→WebSearchで確認（**例年6月中〜下旬に閣議決定／高市政権で初・「責任ある積極財政」が柱／本日6/7時点で未決定**。検索で出る「原案・実質賃金1%」は2025年版＝石破政権・6/6なので混同注意）。ユーザー希望で**続報を記事化**する方針に。
- **方針＝予告解説を今書く＋発表で速報追記（ユーザー選択）**。中身（原案）が未公表なので「速報」は今書けない→**発表前の予習版**を先に公開し、原案公表後に冒頭へ「速報：原案の中身」を追記する二段構え。
- **公開＝`guide-honebuto-2026.html`（新規・SYNC済・ライブHTTP200・約26.4KB・compliance🟢白「そのまま公開OK」・事実4点を一次情報と照合済）**。カテゴリ＝guides.html「🔥 速報・タイムリー記事」最上段（badge-news「**政策速報**」＝新バッジ文字なので**guidesカードのみ手動挿入**→publish_articleはsync＋更新履歴のみ）。内容＝骨太とは/いつ発表(スケジュールSVGタイムライン図つき・「今ここ6/7」マーカー)/2026論点(責任ある積極財政・新投資枠・財政目標を単年度PB黒字化→**債務残高対GDP比の安定的引き下げ**へ・賃上げ・重点投資)/市場への影響を🟢🟡🔴の3つの見方で**中立整理(断定回避)**/チェックポイント。冒頭breaking-boxで「原案公表後に速報追記」を明記。SVG実機確認(preview)・mw check✅・sync→朝のscheduleで update-market-news 再生成→index更新履歴/sitemap反映確認。
- **🔭 発表ウォッチ＝ローカル スケジュールタスク `honebuto-watch-2026`（毎日19:30 JST＝cron `30 19 * * *` ローカル時刻・notifyOnCompletion=true・sonnet）**。`schedule`スキル→`mcp__scheduled-tasks__create_scheduled_task`で作成（※これは**cloud CCR routineではなくローカルタスク**＝アプリ起動中に実行・閉じてたら次回起動時にcatch up）。WebSearchで原案/閣議決定の公表を検知→出たら**このアプリに通知**＋ローカル`honebuto-watch.md`に記録（**SYNC禁忌＝push禁止**・ただしローカルタスク生成なのでSYNC_FILESに無く事故らない）。**公開記事は触らない**（速報の実追記はライブで人＋compliance-reviewer(Opus)再監査を通すため）。閣議決定を確認したらタスク停止。
- **🎯 宿題（次にやる）**：①ウォッチ初回は**サイドバー「Scheduled」→"Run now"でツール承認を保存**推奨（WebSearch/Write）。②**原案公表の通知が来たら** `guide-honebuto-2026.html` 冒頭に「🆕 速報：原案の中身」（実数値・要点・市場反応・出典）を追記→**Opus再監査**（compliance担当が「追記分は断定的予測/銘柄混入しやすいので再監査推奨」と指摘済）→sync→update-market-news trigger→ライブ確認。③閣議決定まで載せたらウォッチ停止。
- **横展開メモ**：①`compliance-reviewer`等の**カスタムsubagentはAgentツールのsubagent_typeで直接呼べない**（"not found"）→`.claude/agents/*.md`をReadしてgeneral-purpose(model opus)にinlineするのが現状の解。②publish_articleの`--category`は**バッジ文字＆挿入位置マッチ兼用**＝新バッジ文字の記事はguidesカードを手動挿入してからpublish_article（カードは"既にあり"でスキップされsync/履歴だけ走る）。

---

## 🆕 2026-06-06 セッションの続き（まずここを読む）

#### ✅ 2026-06-06：AdSense対策（データページ解説追加＋技術穴埋め＋総点検レポート）
- **不承認理由＝「有用性の低いコンテンツ」**への対策3点（ユーザーが3つとも選択）。総点検は **`ADSENSE_CHECKLIST.md`（新規・SYNC_FILES入り）** に採点＋残タスクをまとめた。
- **① データページにオリジナル解説を追加（6コア全て完了）**（“データダンプ”→“データ＋解説”化）：`generate_market_news.py` の各ビルダーの `</main>` 直前に独自セクションを注入。**vix/hot-assets/calendar（前半）＋market-health/charts/index（後半）の計6ページ完了**（market-health=「読み方」/charts=「50年チャートの活かし方」/index=「MarketWatch AIでできること」＝オリジナル本文＋関連guide内部リンク＋免責）。ライブHTTP確認済。
- **🆕 コンソール状況（ユーザー提供スクショ・2026-06-06）**：所有権✅／**「ポリシー違反：有用性の低いコンテンツ」**＋「審査をリクエスト」ボタンあり。→ **今すぐ再審査は非推奨**。6コア解説の追加を **Googleが再クロールするまで数日〜1週間待ってから**1回で出す（`site:marketwatch-jp.com`で索引確認）。再不承認の繰り返しは不利。
- **② 技術的な穴埋め（quick）**：privacy.html を強化（「利用予定→利用しています」／**Google広告設定 adssettings.google.com・aboutads.info のオプトアウトリンク追加**／更新日2026-06-06）。`build_sitemap_xml` で **noindex の `guide-auto-*` を sitemap から除外**（索引矛盾を解消・ライブで guide-auto 消滅を確認）。
- **③ 既に出来ていた点**：ads.txt（pub-2552122294306014・DIRECT）✅／about E-E-A-T✅／contact✅／kinsho-v1免責✅／オリジナル記事49本✅／drafts noindex+Disallow✅。
- **🆕 youtube-summary / political-feed も独自解説を追加（2026-06-06）**：`generate_youtube_summary.py`（YouTube要約の使い方＝ポジショントーク注意・元動画確認）と `build_political_feed_page.py`（政治発言フィードの見方＝相場を動かす仕組み・一次情報確認）の `</main>` 直前に独自セクション注入→各workflow trigger で再生成。アグリゲーション色を独自編集色で緩和。**＝公開ページ群はほぼ全て“独自解説つき”に。**
- **残タスク**：①記事を増やし続ける（autodraft稼働中）②**数日〜1週間 Google再クロール待ち→`site:`で確認→再審査リクエスト（ユーザー操作）** ③承認後に広告配置最適化。詳細は `ADSENSE_CHECKLIST.md`。


#### ✅ 2026-06-06：自動シグナルに「ルールベース規律フィルタ」を実装（記録のみ・commit e9bfa01）
- **背景**：fib停止後、ユーザーが「自動シグナルを3人(担当)の判断でフィルタしたい」。設計協議の結果、**曖昧なLLM判定はfibと同じ轍**になりかねないため、**データが示した敗因を決定論ルール化**する方式を採用（ユーザー選択）。
- **実装（`generate_technical_alerts.py`・記録のみ＝発火/メール/信頼度は不変）**：`compute_discipline_filter(primary_type, sigdir, indicators, env_score, is_index, prior_index_same_dir)` を追加。各シグナルに `log_entry["discipline_filter"]={verdict:green/yellow/red, score, reasons}` を付与。ルール＝**減点：弱いタイプ(ma_golden/high_break/macd_golden −2)・落ちるナイフ(下降中ロング＝price<ma25<ma75 −2)・上昇中ショート(−1)・環境D(−2)/C(−1)・相関集中(同run指数の同方向重ね −2)／加点：売られすぎ逆張り系(bb_lower_touch/low_break/rsi_oversold_bounce +1)・RSI極値(売られすぎ<=30ロング/買われすぎ>=70ショート +1)**。閾値 green≥1 / yellow=0 / red<0。相関集中は run 内で `_index_fired_dirs` を追跡（INDEX_TICKERS={NKD=F,ES=F,NQ=F,YM=F,^FTSE}）。
- **過去167件で in-sample 検証（強力に分離）**：**🟢green 65.5%(n=29) / 🟡yellow 34.0%(n=50) / 🔴red 33.0%(n=88)**＝**green−red 差 +32.6pt**。redを見送れば全体38.9%→45.6%、greenのみなら65.5%（初期の好調水準に相当）。⚠️ in-sample（同データでルール化）なので楽観値・前向き検証が必要。ただしルールは型別/条件別の既知効果の符号化なので筋は通る。
- **次（前向き検証→昇格）**：次回 technical-alerts から discipline_filter が記録され始める。数週間ためて **green が red より実際に勝つか**を確認 → 効けば「redはメール送信スキップ or 件名タグ」へ昇格（記録のみ→発火/メールゲート）。weekly-trade-review/SIGNAL_REDESIGN と統合可。

#### ✅ 2026-06-06：fib_pullback を完全停止＝シグナルを100%テクニカルに戻す（反実仮想分析の帰結・commit 087a019）
- **きっかけ**：ユーザーが「4Hシグナルは最初好調→“ファンダ先行”にしてから成績が下がった気がする。元ルールなら勝率は？」と問題提起。
- **反実仮想分析（signals-log.json・4H決済済み167件）**：週次勝率 **W21 69.2%(n=13)→W22 38.5%→W23 34.2%** と低下を確認。切り分けの結果：
  - **「ファンダ先行」で実際に増えた発火は `fib_pullback` のみ**（他は全て「記録のみ」＝発火不変）。その fib_pullback が **0勝8敗(0%)**。
  - 元ルール（fib除外）の直近 W23＝**38.2%**（実際34.2%）。**fibを除けば+4pt回復**するが、元シグナル自体も 69→38% と低下＝**低下の主因は相場(regime)＋W21がn=13の小サンプル**で、ファンダ撤廃で69%復活ではない。
  - bias_aligned別：整合True 17.4%・逆行 14.3%・記録なし 45.4%（時間交絡だが「ファンダ順方向だから勝てる」は不支持）。
  - タイプ別：勝ち＝low_break 64%/bb_lower_touch(売られすぎ)52%、負け＝ma_golden 8%/fib_pullback 0%/high_break 35%＝**売られすぎ逆張りが勝ち・飛びつき順張りが負け**（過去研究と一致）。
- **ユーザー判断＝fib_pullback 完全停止＋「ファンダ先行」をやめる**。理由（ユーザーの言葉）：「ファンダでは説明できない動きを何度も見てきた。人間のパニックはファンダでは分析できない」。＝サイトの実エッジ（売られすぎ＝パニックの逆張り＝テクニカル）と一致する見立て。
- **実装**：`generate_technical_alerts.py` に `FIB_PULLBACK_ENABLED = False`（detect_fib_pullback の直前）を追加し、detect_signals の発火ゲートを `if FIB_PULLBACK_ENABLED and fundamental_bias in (...)` に変更。検出・発火・メール・ログを**全停止**。True に戻せば即復活（他シグナルに無関係）。py_compile✅・sync済。**これで fundamental_bias が signal を発火させる唯一の経路が消え、シグナルは100%テクニカルに戻った**（他のファンダ項目は record-only のまま）。
- **⚠️ 横展開メモ**：①`guide-fibonacci.html` の section-8 が「当サイトのシグナルは fib_pullback を実際に使用」と書いており**事実と乖離**＝要修正（一般教育記事なので「使用していた／複数根拠の一例」等に和らげる）。②ファンダ・ブリーフィング routine は引き続き稼働し**公開サイトのニュース＋週次戦略**に使われる（トレードシグナルには不使用に）。完全停止するか公開サイト用に残すかはユーザー要確認。③「全シグナルを担当3人(technical/fundamental/risk-manager)に任せる」案はユーザーが思案中＝運用方法を要確認。


#### ✅ 2026-06-06：実トレード分析→改善案→仕組み化（発注前チェックリスト＋週次自動レビュー routine）
- **今週の実トレード（第18〜23号）を分析**：全23件で純+112,441円・勝率45%・損益比2.73（負け小・勝ち大の良い形・ただし利益は日経大勝ち2本に依存）。今週6件は−41,364円・1勝5敗。**敗因＝①下げ局面での逆張りロング(6件中5件・落ちるナイフ)②NFP(6/5)持ち越し(最大2敗の22日経・23ナス)③相関集中(日経＋ナスの同時ロング＝同じリスクオフの賭け)**。Yahoo chart API直叩きで各エントリーの直近24h値動きを実測して確定（6/4→6/5に日経−3.6%・ナス−2.9%の急落）。**守れている点＝損切りは全部≈−1Rで止まった（出口の規律は合格）・勝ちは伸ばせている**。
- **改善案を2つの仕組みに（ユーザー承認）**：
  - **① 発注前チェックリスト `MY_TRADING_RULES.md`（新規・SYNC_FILES入り・非公開）**：エントリー前に見る5つの質問（1.落ちてる最中に買わない＝RSI≤30/サポート/panic-scan候補から 2.重要指標を持ち越さない 3.相関する指数を重ねない 4.損失上限2% 5.SL先決め）＋守るべき良い点。
  - **② 週次自動レビュー routine `weekly-trade-review`（trig_01LgSjdK2is5m6oP7ta1mh7z・毎週土曜12:00 JST＝cron `0 3 * * 6`・sonnet）**：`my-trades.json`＋`MY_TRADING_RULES.md`＋`economic-events.json`を読み、純損益/勝率/期待値/R・銘柄/方向別・**5ルールの遵守スコアカード（指標持ち越し=economic-events突合／相関集中=保有期間重複／損切り規律=R判定）**・敗因トップ・来週の重点 を `my-trade-review.md` に毎週コミット。**`my-trade-review.md` は routine生成＝SYNC禁忌**（CLAUDE.md登録済）。本日テスト実行1回 trigger 済（要・生成確認）。**routine総数12本**。
- 補足：MT4サーバー時刻=GMT+3（夏時間）→**JST=表示+6時間**で記録するのが今週確定した変換規則（my-trades.json の note にも明記）。


#### 🚨→✅ 2026-06-06：technical-alerts（4H/1H）が約18h全失敗していた→修正（既存バグ・VIX急騰で顕在化）
- **症状**：GitHubから「Technical Alerts (1H/4H) All jobs have failed」通知が毎回。調査の結果、**6/5 12:23 UTC まで success → 6/5 15:33 UTC 以降は4H・1H とも全 run failure**（リトライではなく毎回1回失敗。最終的にも成功していなかった＝シグナルメールが約18h停止）。
- **根本原因**：`generate_technical_alerts.py` の `_dir = log_entry.get("direction", "")`（2026-05-29 Phase1の既存コード）。**warn のみで方向が定まらないシグナルは `direction=None`**。`.get(key, "")` は「キーが存在し値がNone」だと**Noneを返す**ため、次行 `"ロング" in _dir` が `TypeError: argument of type 'NoneType' is not iterable` でクラッシュ→main全体が exit 1。引き金は **6/5 の VIX 24h +39.7% 急騰**で NKD=F 等に方向感なし warn シグナルが多発したこと（市場条件依存の潜在バグ）。
- **⚠️ B案（信頼度スコア）変更が原因ではない**：B案コミット8e72c82（12:16 UTC）を含む12:23 UTCの run は success。B案は当該行を行番号でずらしただけ（2818→2848）。
- **修正（commit 87d4961）**：`_dir = log_entry.get("direction") or ""` で None を空文字に正規化。py_compile✅＋ローカル再現テスト（None→"neutral"でクラッシュせず）。**4H・1H とも手動trigger→success を確認**＝復旧。失敗通知メールも停止する。
- **横展開の教訓**：`direction` は warn のみ等で **None になり得る**。`"○" in x` 系は **`str(x)` か `x or ""`** で None 安全にする（同種の既存箇所 L213/1325/2297/2332 は str()/not direction ガード済みで安全。危険は2847の1箇所のみだった）。値が None を取りうるキーに `dict.get(k, default)` の default は効かない（キー存在時）ことに注意。


#### ✅ 2026-06-06：記事シリーズの「毎日自動更新」＝ストック＆ドリップ方式に着手（下書き自動routine 稼働）
- **ユーザー要望**：心理＆リスク管理シリーズを「毎日1本ずつ自動更新」したい（ルーティン化）。
- **方針（ユーザー承認）＝ストック＆ドリップ**：コンプラ（無登録投資助言業・景表法）と品質が生命線なので**「無人で自動公開」はしない**。創作は自動化、**公開前は必ず人間＋compliance-reviewer(Opus)監査**。①下書きを毎日自動生成→②人間がレビュー&仕上げ&コンプラ監査→③承認済みを毎日1本ドリップ公開。
- **✅ 実装①＝下書き自動生成 routine（本日稼働）**：
  - routine **`autodraft-article`（trig_01VpreEMybEJCmFiU5TS7Vet・毎日 05:30 JST＝cron `30 20 * * *` UTC・sonnet）**。`drafts/AUTODRAFT_GUIDE.md`（手順書＋topicキュー）と `guide-loss-cut.html`（テンプレ手本）を読み、topicキューの未着手1件をWebSearch事実確認のうえ **`drafts/draft-<key>.html` に下書き生成＋`drafts/REVIEW.md` 追記→drafts/配下のみコミット**。**本番ファイル（guides.html/generate_market_news.py/index等）には触れない・公開しない・1日1本**。下書きは `noindex,nofollow`＋robots.txt で `/drafts/` Disallow 済。
  - topicキュー（公開順）：①position-sizing ②trading-psychology-calm ③risk-reward ④profit-taking ⑤compounding-drawdown ⑥cognitive-biases ⑦diversification ⑧trading-journal ⑨leverage（リスク管理は新カテゴリ「🛡️ リスク管理・資金管理」を初回公開時に人間が新設）。
  - 本日テスト実行を1回 trigger 済（初回は①position-sizing の下書きが `drafts/` に出るはず・要確認）。通常運転の初回は 6/7 05:30 JST。
  - **routine 総数 10本**（Max枠15/日に余裕）。`drafts/AUTODRAFT_GUIDE.md` のみ SYNC_FILES 入り（人間が編集）、`drafts/draft-*.html`・`drafts/REVIEW.md` は routine がGitHub側生成＝**SYNC_FILESに入れない**（ローカルから push しない＝巻き戻し防止）。
- **🔜 実装②＝ドリップ公開（未着手・次タスク）**：承認済み記事を毎日1本だけ自動公開する仕組み。**設計上の注意＝公開処理は guides.html / generate_market_news.py（更新履歴）を編集するため、ローカル手動編集と競合(clobber)し得る**。GitHub Action 化するなら「ローカルとの同期ドリフト」を必ず設計で潰すこと（履歴をデータ駆動化 or pull-before-edit ルール）。在庫（承認済み記事）が貯まってから着手で良い（今は在庫ゼロ）。
- **運用フロー**：朝 `drafts/REVIEW.md` を見る → メインClaudeが下書きを仕上げ（SVG実機ライト/ダーク確認・微修正）→ **compliance-reviewer(Opus)監査** → 🟢で `guide-<key>.html` 確定 → `mw publish`（将来はドリップキュー投入）→ ライブ確認。

#### ✅ 2026-06-06：リスク管理シリーズ第1弾「ポジションサイジング」公開＝自動下書きパイプライン初実戦
- **自動下書き（autodraft-article のテスト実行が生成した `drafts/draft-position-sizing.html`）を人間＋Opusで仕上げて公開**＝ストック＆ドリップの「創作自動→人間承認→公開」フローが実際に回ることを実証。
- **`guide-position-sizing.html`（新規・SYNC済・ライブHTTP200・約49KB・compliance🟢白「そのまま公開可」黒ゼロ）**：「ポジションサイジングの基本｜口座を守る2%ルールと損切り幅から逆算するロット計算」。前半=2%ルール/損切り幅から逆算するロット計算/FX・先物のpips計算。後半=ATR連動サイジング/R倍数（バン・サープ）/ドローダウン回復の非線形性（30%→43%・75%→300%）/ケリー基準（f*=(bp−q)/b・分数ケリー25〜50%）。事実はWebSearch照合（routineが実施・Opus監査で数式の正確性も確認）。
- **新カテゴリ「🛡️ リスク管理・資金管理」をguides.htmlに新設**（🧠投資の心理・メンタルの直後）。**SVG概念図3点**（①2%ルール構造②ドローダウン回復の非線形カーブ③ケリー基準の成長率カーブ＝人間が追加）。**ライト/ダーク両対応をpreviewで実機確認**。新クラス `.s-bar-*`/`.s-fill-*`/`.s-stroke-*` を`<style>`に追加（routine生成）。
- **人間の仕上げ作業**＝①noindex除去 ②TODO(SVG)だったケリー図を実装（SVG3点目）③「50連敗で約36%残る」の表現を複利計算で明確化 ④誤字「負め→負け」⑤新カテゴリ手動挿入。**下書きの本文・構造・出典は概ねそのまま使えた＝sonnet下書きの品質は十分**（人間は仕上げ＋コンプラ＋SVG実機確認に集中できる）。
- 公開フロー＝従来同一（guidesカード手動挿入→publish_article→mw check✅→sync→update-market-news(success)→記事/guides/index/sitemap 全ライブ確認）。**シリーズ計：投資心理1本＋リスク管理1本**。次の自動下書きは topic②「感情のコントロール・平常心（trading-psychology-calm）」を選ぶはず（position-sizingは公開済みなのでスキップ）。

---

## 🆕 2026-06-05 セッションの続き（まずここを読む）

#### ✅ 2026-06-06：preview.html に「結果速報」セクションを実装（雇用統計が空だった不具合の修正）
- **症状**：トップの「📊 結果速報」バナー（NFP +17.2万…）から「結果と市場反応を見る →」で飛ぶと、リンク先 **preview.html に雇用統計の内容が何も無い**（ユーザー報告）。
- **原因**：indicator-result.json も index バナーも正常だが、**preview.html を生成する `generate_market_news.py` の `build_preview_html` が upcoming（発表前）イベントしか描画せず、indicator-result.json を一切参照していなかった**。さらに発表が終わった指標は翌日に upcoming 一覧から外れる→翌朝は完全に空。＝6/5に「残課題（任意）②preview.html 本体にも結果セクションを出す」としていた未実装部分が表面化（バグというより未配線）。※preview.html は auto_indicator_preview.py ではなく generate_market_news.py が生成（auto_indicator_preview.py は guide-auto-*.html の個別記事のみ）。
- **修正（commit be80173）**：`build_preview_html` に index バナーと**同一条件**（`_load_indicator_result`＝verified・発表当日〜翌日 0〜1日窓）で「📊 結果速報」セクション（ヘッドライン実数値／📌ポイント／📈市場の反応／要約／🔗出典／免責）を本文先頭（beginner-box の直後・upcoming プレビューの上）に描画。結果が無ければ空文字で従来通り。ローカルで実JSONをDLしてレンダリング検証（結果速報/NFP/市場の反応/出典すべて描画）→mw check✅→sync→update-market-news(success)→**ライブ preview.html に反映確認（15.8KB）**。＝バナーとページ本体が同期した。


#### ✅ 2026-06-05：シグB案＝選別ティアを信頼度スコアに昇格（本番メール反映・commit 8e72c82）
- **何を**：6/3に【記録のみ】で実装した `selection` ティア（avoid/neutral/good/elite）を `generate_technical_alerts.py` の **B2 信頼度スコア `calc_confidence_score` に配線**。これでメールの ⭐ ランクがデータ駆動の選別エッジを反映する。
- **補正値（ユーザーが「単調対称」を選択）**：**avoid −2 / neutral 0 / good +1 / elite +2**。根拠＝過去304件で tier別実Rが −0.248 / −0.093 / +0.364 / +0.758 と**完全単調・前後半とも安定**。avoid＝飛びつき買い/ma_goldenロング/runway阻害 を内包（6/2案の負けエッジを全て含む）。**当初案の macd_dead×0ライン加点は「best of many＝偽陽性最有力」のため不採用**。
- **実装**：`calc_confidence_score(... , position_plan=None, indicators=None)` に引数追加→内部で監査済み `compute_sr_runway`/`compute_selection_tier` を再利用しティア算出→score補正＋factors追記＋`edge_tier` を戻り値に追加。呼び出し側L2695で `position_plan`/`indicators` を渡す。後方互換（引数なし→補正なし）も確認。
- **⚠️ 安全性（影響範囲を全追跡で確定）**：`confidence` は **件名⭐・本文信頼度ブロック・signals-log記録 の3箇所のみ**で使用、**メール送信可否には不使用**（送信は `filter_send_email` が独立制御）。＝**メールの増減はゼロ・⭐ランクの再ランク付けと記録だけ**の安全な変更。`log_entry["confidence"]` に edge_tier も記録されるので**前向き検証フックは自動**。
- **検証**：UTF-8 compile✅／合成データで5ティア全て期待通り（ELITE+2/GOOD+1/NEUTRAL 0/AVOID-chasing・blocked・ma_golden −2）／`mw check`✅／sync成功。**次回 technical-alerts.yml（4h）実行から本番メールに反映**（手動trigger不要＝triggerは実メールを早める副作用のみ）。
- **次（前向き検証）**：数週間後、6/5以降に発火したシグナルで `confidence.edge_tier` 別の実勝率/実Rが単調を保つか確認 → 保てば**発火フィルタへの昇格**（avoid抑制 or elite優遇）を検討。崩れれば補正値を縮小/撤回。multiple-comparison・13日単一レジームの限界は残るため、これは依然「前向き検証段階」。

#### ✅ 2026-06-05：新シリーズ「投資の心理・メンタル」始動＝第1弾「損切り」公開（戦略転換）
- **背景＝戦略議論**：ユーザーと「投資家の成長に何が必要か」を議論し、**サイトの真の目的＝情報と感情の負荷を肩代わりし人間を“規律と平常心”に集中させる装置**と言語化。核心スキル＝**①損切りの規律（淡々と切る）＞下手な勝ち方 ②再現性 ③冷静な判断**。→ **次の主軸はテクニカル第11弾より「②考え方・③行動」の層**（投資心理＋リスク管理シリーズ）。詳細は memory `project_content_psychology_strategy`。
- **読者ターゲットの二刀流**：初心者＝集客/PV/AdSense（北極星サイト1000万）、中級〜上級＝自分の成績（北極星 個人1億）。→ **1記事を二層構造**（前半=初心者の入口／後半=実データ裏打ちの中上級深掘り）で両立。心理/リスクは全レベル共通テーマで橋になる。
- **第1弾 `guide-loss-cut.html`（新規・SYNC済・ライブHTTP200・約49KB・compliance🟢白「そのまま公開推奨」黒ゼロ）**：「損切りができない本当の理由と、淡々と切る技術」。前半=損失回避/プロスペクト理論（Kahneman&Tversky 1979・損失≈2.25倍）/処分効果（Shefrin&Statman 1985）/サンクコスト/アンカリング。後半=「下手な勝ちより上手な負け（期待値・コツコツドカン回避）」/エントリー前ルール化/逆指値での機械執行/再現性/section-9で当サイトの思想（ルール発火・SL併記・成績公開＝感情を判断から追い出す）。事実はWebSearch照合。
- **SVG概念図3点（ライト/ダーク両対応をpreviewスクショで実機確認済）**：①プロスペクト理論の価値関数（損失側が急＝非対称）②期待値の資産曲線対比（上手な負け方↗ vs コツコツドカン）③ルールで淡々と切る vs 塩漬けの対比。投資心理用クラス（.s-axis/.s-curve-g/.s-curve-l/.s-guide）を`<style>`に追加。
- **新カテゴリ**：guides.html に **「🧠 投資の心理・メンタル」**を新設（💰投資の基礎知識の直前）。新カテゴリのためguidesカードは手動挿入→publish_article（SYNC_FILES＋更新履歴）→mw check✅→sync→update-market-news(success)→記事/guides/index/sitemap 全ライブ確認。
- **🎯 次セッション：シリーズ継続（B＝章立てマップに沿って量産）**。**最有力の第2弾＝リスク管理シリーズ第1弾「ポジションサイジング／資金管理」**（損切り記事の本文で「資金管理は別記事で取り上げる予定」と予告済＝内部リンクの受け皿）。投資心理側の次点＝「感情のコントロール・平常心の作り方（FOMO/狼狽売り/リベンジトレード）」。各記事SVG概念図3点必須・二層構造・compliance🟢必須。

---

## 🆕 2026-06-02 セッションの続き（過去分）

### ⚠️ 最重要：設定ファイルの状態（事故対応済み）
- セッション中に `market-news-config.json.json`（GitHubトークン入り）が**フォルダから消失**（原因不明・OneDrive疑い）。`.json.json` パスは**書込みもアクセス拒否**（ロック/ゴースト化）。
- → **`market-news-config.json`（拡張子1つ）で復元**。sync_to_github / mw.py は両名を見るので動作OK（sync成功確認済み）。**今後の設定ファイルは `market-news-config.json`**。
- 🔐 ✅ **済（2026-06-02）**：原因不明で消えたため **GitHub PAT を失効＋新規発行**。旧トークン `cowork-marketwatch`（...0JYwwj）を delete（→401確認）し、新 `cowork-marketwatch-2`（repo＋workflow scope・期限2026-08-31）を発行→ `market-news-config.json` の `github_token` を差し替え。`GET /user` 200＋`mw status` 疎通確認済。設定ファイルは SYNC_FILES・.gitignore 双方で除外済（GitHubへ漏れない）。

### 🔬 シグナル勝てる組み合わせ調査（ultracode、2026-06-02）← 明日の続き候補
- signals-log.json（**ライブ=GitHub側に346件・決済済み278件**。ローカルは空なので raw.githubusercontent から取得）を分析。再利用ツール `analyze_signal_edges.py`（ローカル・未SYNC）＋出力 `signal_edges_stats.json`。
- **結論：13日分・単一レジームの薄いデータでは「robustな勝ちエッジ」はゼロ**。全体は勝率38.8%/−0.094R（弱い）。
- **有望（採用でなく前向き検証行き）**：`macd_dead × MACD>0(0ライン上)のショート` n=38/60.5%/+0.412R（唯一stable）。`押し目買い(価格<MA25&MA75のロング)` n=79/48.1%/+0.122R。
- **避けるべき負けエッジ（確度高い）**：`ma_goldenロング` n=25/12%/−0.72R、`飛びつき買い(価格>両MA)` n=89/30.3%/−0.292R、`macd_dead×MACD<0` 20%/−0.533R、`GC=F金` 22.6%/−0.473R。
- **⚠️ 要修正の重大バグ（方法論監査が発見）**：①**TP2スコアリング**＝outcome に 'tp2' が0件で、本当はTP2(2.0R)到達の勝ち26/108件が+1.33Rで過小計上→期待値が系統的に過小。`analyze_signal_edges.py` と `generate_technical_alerts.py` のTP2判定を直すのが先決。②多重比較62セル（stable=trueは62回中1回＝偽陽性の可能性）。③打ち切りバイアス＋13日のみ＝過去≠未来が強い。
- **明日の選択肢**：A=TP2バグ修正→再分析 / B=B2信頼度の微調整実装（macd_dead上0ライン+1・下−2／押し目+1・飛びつき−2／ma_goldenロングLOW降格）をA/B検証で仕込む / C=記録継続でデータ蓄積（1〜2か月） / D=テクニカル第4弾(RSI)記事。推奨はA→B、ただしデータ薄いのでCも妥当。SIGNAL_REDESIGN Phase2 と直結。

#### ✅ 2026-06-03 昼：A（TP2バグ修正）完了
- `analyze_signal_edges.py` の `rec_R` を **TP2対応**に修正（勝ちでhit_tp2_at有り→tp2_pct/sl_pct≈2.0R、TP1止まり→1.33R）。ベースライン両建て表示（TP2対応 / 保守=全TP1利確）も追加。
- 再分析（最新294件、TP2対応）：**ベースライン 39.8%・−0.012R（保守−0.071R）＝ほぼ均衡**。勝ち117中TP2到達26件。
- **昨日の結論はTP2修正＋1日分データ増でも崩れず**。最有力 `macd_dead×MACD>0(0ライン上ショート)` は **n=44・56.8%・+0.462R・✅安定**（昨日n38/+0.412Rから改善＝軽い前向き確認）。負けエッジ（ma_goldenロング 12%/−0.69R、飛びつき買い−0.195R、GC=F −0.47R）も不変。
- **✅ B（エンジン反映）2026-06-05 適用済（commit 8e72c82・下記専用節参照）**。当初案の macd_dead×0ライン加点は「best of many＝偽陽性の可能性が最も高い」ため**不採用**とし、代わりに監査済みの **selection ティア（avoid/neutral/good/elite）を信頼度に配線**（より頑健・負けエッジを内包）。`calc_confidence_score` に `position_plan`/`indicators` 引数追加＋呼び出し側L2695配線済。**信頼度の表示と記録のみ補正・発火/送信/ロットは不変**。
- ⚠️ 多重比較62セルの懸念は残る（macd_dead×MACD>0は依然「best of many」の可能性）→ 別レジームで各候補 n≥40 の前向き再現を確認するまで本採用しない。

#### ✅ 2026-06-03：テクニカル指標シリーズ 第4弾「RSI」公開
- **`guide-rsi.html`（新規・SYNC済・ライブHTTP200確認）**（約42KB・compliance🟢白「そのまま公開OK」）。RSIの計算式（RS＝平均上昇幅÷平均下落幅、RSI＝100−100/(1+RS)）・標準14・70/30の買われすぎ売られすぎ・50ライン（センターライン）・ダイバージェンス・**強いトレンドでの張り付き＝最大の弱点**を網羅。事実はWebSearchで照合（Wilder 1978『New Concepts...』）。
- **SVG概念図3点つき**：①全体像（価格＋0〜100オシレーター＋70/50/30ライン＋買われすぎ赤帯/売られすぎ緑帯）②買われすぎ→反落/売られすぎ→反発マーカー図 ③弱気ダイバージェンス（価格高値更新×RSI高値切り下げ）。**ライト/ダーク両対応をpreviewスクショで実機確認済**。RSI用クラス（.s-rsi/.s-ob-zone/.s-os-zone/.s-ob-line/.s-os-line/.s-ob-mark/.s-os-mark）を`<style>`に追加。
- section-8は「RSIは複合シグナルの構成要素として実際に使用」と正直に明記（CLAUDE.md実装と整合）。第1弾(MA)↔第3弾(MACD)↔第4弾(RSI)を内部リンクで相互接続、関連カードはMACD/MA/track-record。guides.html「📈チャートの読み方」最上段に掲載（badge-guide「解説」）。
- 公開フロー：guidesカードのみ手動挿入（publish_article.pyは--categoryをバッジ文字＆位置マッチ兼用のため）→`publish_article.py`でsync_to_github/更新履歴を自動追加→`mw check`✅→sync→`update-market-news.yml`起動(success)→index更新履歴・guides・記事すべてライブHTTP200確認。
- **🎯 次セッション：シリーズ第10弾以降**（**第5「ボリンジャーバンド」・第6「出来高」・第7「フィボナッチ」・第8「ストキャスティクス」・第9「ADX・DMI」公開済（6/3-6/5）**。次はダウ理論／サポレジ＆トレンドライン／エリオット波動／一目の補完 …。各記事にSVG概念図必須）。

#### ✅ 2026-06-05：第10弾「ダウ理論」公開（シリーズ計10本）
- `guide-dow-theory.html`（compliance🟢白・SVG3図・ライブHTTP200確認）。6つの基本原則／3つのトレンド／高値安値の切り上げと転換／3段階（先行・追随・利食い）。**シリーズ計10本**（MA/一目/MACD/RSI/BB/出来高/フィボ/ストキャス/ADX/ダウ理論）。**次は第11弾＝サポレジ&トレンドライン／エリオット波動 等**。
- **⚠️横展開**：複数sync直後にupdate-market-newsをtriggerすると `git pull --rebase` 競合で失敗(exit128)あり（コード健全）。対処＝sync後ワンテンポ置く／失敗時は少し待って再トリガー。Windowsの`py_compile`はcp932で誤検知→真の構文確認は`compile(open(f,encoding='utf-8').read(),f,'exec')`。

#### ✅ 2026-06-05：テクニカル指標シリーズ 第9弾「ADX・DMI」公開
- **`guide-adx.html`（新規・SYNC済・ライブHTTP200確認）**（約38.5KB・compliance🟢白「そのまま公開OK」）。+DI/-DI/ADXの3本・14期間・**ADX25以上で強トレンド/20以下でレンジ・ADXは強さで方向でない**・**+DIと-DIのクロス（方向、ADX25超で信頼度↑）**・トレンド/レンジの見極めフィルター・遅行性を網羅。事実WebSearch照合（Wilder・RSI/ATRと同じ考案者）。
- **SVG概念図3点つき**：①構成図（価格＋+DI緑/-DI赤/ADX青＋25ライン）②+DI×-DIクロス（緑GC＝買い＋ADX25超で信頼度高）③トレンド/レンジ見極め（ADXが25超で強トレンド→ピーク→レンジ復帰、25/20ライン）。**ライト/ダーク両対応をpreviewスクショ確認**。ADX用クラス（.s-pdi/.s-mdi/.s-adx/.s-th/.s-th2）を`<style>`に追加。
- **section-8で正直に明記**：当サイトのシグナルは**発火時にADX/Choppinessを記録し市況(トレンド/レンジ)判定の材料に使用**、ただし現状はStep C＝記録・regime判定中心でハードな発火フィルタには未組込（CLAUDE.md/コードの「Step C: 記録のみ」と整合）。今後「ADX高い局面のシグナルは勝率高いか」の検証に活用可。関連カードはMA/MACD/track-record。**シリーズ計9本**（MA/一目/MACD/RSI/BB/出来高/フィボ/ストキャス/ADX）。

#### ✅ 2026-06-04：テクニカル指標シリーズ 第8弾「ストキャスティクス」公開
- **`guide-stochastics.html`（新規・SYNC済・ライブHTTP200確認）**（約41.5KB・compliance🟢白「そのまま公開OK」）。%K=(終値−最安値)/(最高値−最安値)×100・%D=%Kの3期間SMA・標準14・80/20の買われすぎ売られすぎ・**%Kと%Dのクロス（過熱圏GC/DC）**・ダイバージェンス・**ファスト/スロー/フル**・**RSIとの違い（勢いの比率 vs 値幅内の終値位置）**を網羅。事実WebSearch照合（George Lane）。
- **SVG概念図3点つき**：①構成図（価格＋%K青/%D橙点線＋80/50/20＋赤緑ゾーン）②%K×%Dクロス（売られすぎ圏で緑GC＝買い/買われすぎ圏で赤DC＝売り）③弱気ダイバージェンス。**ライト/ダーク両対応をpreviewスクショで実機確認済**。RSIの`.s-ob-zone`系＋新規`.s-k`/`.s-d`を`<style>`に定義。
- **section-8で正直に明記**：当サイトの自動シグナルはRSI/MACD/MA/BB/ブレイクを使用し**ストキャスティクスは未組込（過熱感の役割はRSIが担当）**＝「指標は数より役割で絞る」という設計思想。関連カードはRSI/MACD/track-record。第4(RSI)と内部リンク強化（RSIとの違いセクション）。**シリーズ計8本**（MA/一目/MACD/RSI/BB/出来高/フィボ/ストキャス）。
- 公開フロー従来同一（guidesカード手動挿入→publish_article→mw check✅→sync→update-market-news(success)→記事/guides/index全ライブHTTP200確認）。

#### ✅ 2026-06-05：トップに「注目の経済指標」バナー新設（A）＋ 結果刷り替えは設計中（B）
- **A 実装済（ライブ確認）**：`generate_market_news.py` に `build_indicator_preview_banner(now_jst)` を追加し index.html へ注入（`weekly_strategy_banner` と同方式・自己完結インライン・条件付きで対象無しなら空）。**発表3日前〜当日まで常時表示・📰更新履歴とは別枠**、最も近い high 重要度指標を「本日/明日/…」カウントダウン＋国旗で表示し preview.html へリンク。現在「本日 🇺🇸 米雇用統計（5月分）」表示。high指標が3日以内に無ければ自動で消える。注入箇所＝index の weekly banner 直前。
- **B 結果刷り替え 実装済（2026-06-05）**：発表後にトップのバナーを「プレビュー→結果速報」へ自動で刷り替える仕組みを完成。
  - **描画側**：`generate_market_news.py` に `_load_indicator_result(now_jst)` ＋ build_indicator_preview_banner の結果分岐を追加。`indicator-result.json` があり verified かつ **event_date が当日 or 翌日(0〜1日)**なら緑の「📊 結果速報」バナー（headlineの実数値表示）、無ければ従来のプレビュー。単体テストで当日/翌日=結果・2日後=プレビュー復帰を確認。`indicator-result.json` は **SYNC禁忌（CLAUDE.md登録済）**。
  - **routine**：`indicator-result`（**trig_0183wxDTjBRPNzWBtEM1MfsM**・毎日**23:13 JST**=14:13 UTC・sonnet）。その日に発表された重要指標(NFP/CPI/PCE/GDP/ISM/FOMC/日銀/日本GDP・CPI)があればWebSearchで実数値・市場反応を確認し indicator-result.json をコミット。**数値はWebSearch実値のみ・不確実なら verified=false・断定/助言なし**。発表が無い日は何もコミットしない。
  - **タイミング**：jobs(21:30 JST)→routine(23:13 JST)で結果JSON生成→**同夜23:43 JSTにindex再生成して結果バナーを当夜表示**（翌朝7:27もフォールバック。当日＋翌日ウィンドウで確実に拾う）。**routine総数9本**（Max枠15/日に余裕）。
  - **✅ 同夜表示の理由（2026-06-05 ユーザーと確認）**：雇用統計は金21:30 JST発表＝動きの本番は“金曜の夜”（FXは土曜朝6時頃クローズ）。翌朝表示だとアクティブ層に遅い。そこで `update-market-news.yml` に **23:43 JST(14:43 UTC)＋0:13 JST(15:13 UTC)** の夜枠を追加。結果routineの直後に再生成→金曜夜のうちに結果バナーへ刷り替わる。発表が無い夜は「変更なし」でほぼ無害（夕方以降の最新値も反映されるおまけ付き）。
  - **残（任意）**：~~②preview.html 本体にも結果セクションを出す~~ ✅**完了（2026-06-06・commit be80173）**。③FOMC(翌3:00)/BOJ(12:00)は23:13起動では拾えないので別cron追加。④auto-preview内A8広告のrel sponsored統一。

#### ✅ 2026-06-05：指標プレビューの「発表“当日”に消える」日付バグを修正
- **症状**：重要指標(例 6/5雇用統計)の前日まで preview.html に「明日 ◯◯」と出るのに、**発表当日になると消えて空状態**になる（ユーザー報告）。
- **根本原因**：`generate_market_news.py` の `find_upcoming_events(now_jst, days_ahead=3)` が `range(1, days_ahead+1)`＝**翌日〜3日先のみ**で**当日(0日)を除外**。データ（1566行 `(6,5,"us","high","米雇用統計（5月分）")`）は登録済み。`auto_indicator_preview.get_upcoming_events` も `0<days_until` で同じ当日除外。
- **修正（3か所）**：①find_upcoming_events を `range(0, days_ahead+1)`＝当日含む ②build_preview_html の days_until に `delta==0→"本日"` 追加 ③auto_indicator_preview を `0<=days_until` に。py_compile✅・sync・update-market-news再生成→**preview.htmlに「本日 米雇用統計（5月分）」表示・空メッセージ消滅をライブ確認**。
- **横展開メモ**：これは以前のUTC日付バグと同系統の「境界(当日/0)取りこぼし」。日付範囲は当日を含めるか毎回確認。
- **残課題（任意）**：個別記事 `guide-auto-*`（auto_indicator_preview生成）は preview.html と別系統で**どこからもリンクされない孤立ページ**（preview.html自体はリッチなインライン内容を持つので機能的には重複）。①guide-autoをpreview.htmlから貼る or ②生成を止める、のどちらかで整理可。プレビューバナーは calendar.html のみで index.html に無い→index追加で露出増。auto-preview内のA8広告(514-515行)は`rel="nofollow"`のみ→`sponsored`統一推奨。

#### ✅ 2026-06-04：金融アフィリ（A8証券/FX口座）を教育記事末尾に掲載開始
- 承認済みA8広告を **guide-nisa.html / guide-yen-carry-trade.html の末尾**に設置（300x250・compliance🟢白・ライブHTTP200確認）。形式＝「広告・PR（スポンサーリンク）」ラベル＋`rel="sponsored nofollow noopener"`＋免責4要素、**シグナルと分離した中立記事末尾**。
- **方針確定**：「1枚の口座開設バナーを正しく置くだけなら弁護士相談は必須でない」（アフィリ広告自体は合法・助言業でない）。効くのは表記/誇大なし/配置分離/免責。**金融アフィリは教育記事限定・末尾のみ、track-record/シグナル/推奨銘柄の隣には貼らない**（詳細 memory `project_marketwatch_compliance`）。
- **残TODO**：①about/privacyにアフィリ参加開示追加 ②既存yen-carry中段広告(253-258)のrelをsponsored統一 ③compliance-patrolにアフィリ画像も対象化。確実性が要れば関東財務局の無料事前相談。

#### ✅ 2026-06-04：速報「ビットコイン暴落（2026年6月）」公開
- **`guide-btc-crash-2026-06.html`（新規・SYNC済・ライブHTTP200確認）**（約33.5KB・compliance🟢白「そのまま公開OK」・6高リスク次元すべて合格）。速報系＝**WebSearch事実確認を先に実施**（CoinDesk/Investing/Yahoo Finance/CryptoTimes 等で照合）。
- **内容**：BTCが週内高値約$75.8K→6/3-4に$66K台（一時$62K割れ）へ約2割急落／24h清算15-18億ドル。**6要因**（①スポットETF記録的流出 約$3.4B/1週・11日連続 ②レバレッジ清算連鎖 ③MicroStrategy約4年ぶり売却＝never sell神話 ④Mt.Gox配布 約10,400BTC ⑤FRB利下げ後退観測「2%目標」文言削除・Q3→2027説 ⑥米イラン緊張＋AIローテ）＋**今後の弱気/中立/強気3シナリオ（断定回避・条件付き）**。
- **SVGはシナリオ分岐の概念図**（現在→緑/灰/赤の3分岐、価格でなく概念＝コンプラ安全）。oriental-land型の「N要因＋Mシナリオ」構成。出典欄・元本割れリスク明記。「売られすぎ→即反発」を明示的に中和（compliance最重要チェック合格）。
- カテゴリ＝guides.html「🔥 速報・タイムリー記事」最上段（badge-news「暗号資産速報」）。関連カードはRSI/ボリンジャー/market-health、CTAは市場健康度。**この暴落はパニックスキャナがBTCをRSI22で🔴反発候補として検出していた事象と整合**（記事は公開情報のみで構成、私的シグナル研究は未使用）。
- 公開フロー従来同一（guidesカード手動挿入→publish_article→mw check✅→sync→update-market-news(success)→記事/guides/index全ライブHTTP200確認）。

#### ✅ 2026-06-04：テクニカル指標シリーズ 第7弾「フィボナッチ」公開
- **`guide-fibonacci.html`（新規・SYNC済・ライブHTTP200確認）**（約39KB・compliance🟢白「そのまま公開OK」）。フィボナッチ数列と黄金比(1.618/0.618)・主要比率(23.6/38.2/50/61.8/78.6%)・**50%は心理的半値で正式比率でないと正確に明記**・**ゴールデンポケット(50〜61.8%)押し目**・フィボナッチエクステンション(127.2/161.8%＝利確目安)を網羅。事実WebSearch照合。
- **SVG概念図3点つき**：①リトレースメント基本（上昇に対しフィボ水準＋金色ゴールデンポケット帯、61.8%押しで反発）②ゴールデンポケット拡大（50-61.8%帯で反発）③エクステンション（押し目→127.2→161.8%利確目標）。**ライト/ダーク両対応をpreviewスクショで実機確認済**。フィボ用クラス（.s-fib/.s-fib-key/.s-fib-gp/.s-fib-lbl/.s-note-o）を`<style>`に追加。
- **section-8は実装と整合して正直に**：当サイトのシグナルは**フィボナッチを「ファンダ整合×ゴールデンポケット押し目(fib_pullback)」として実際に発火条件に使用**（CLAUDE.md/04_technical_rules の fib_pullback_long/short・両方向・ゴールデンポケット50-61.8と一致）。単独はダマシ多→ファンダ一致前提＋複数根拠と明記。関連カードはMA/RSI/track-record。第6(出来高)↔第7(フィボ)接続、本文でMA/RSI/MACDへ内部リンク。**シリーズ計7本**（MA/一目/MACD/RSI/BB/出来高/フィボ）。
- 公開フロー＝従来同一（guidesカード手動挿入→publish_article→mw check✅→sync→update-market-news(success)→記事/guides/index全ライブHTTP200確認）。

#### ✅ 2026-06-04：テクニカル指標シリーズ 第6弾「出来高」公開
- **`guide-volume.html`（新規・SYNC済・ライブHTTP200確認）**（約41KB・compliance🟢白「そのまま公開OK」）。出来高の意味・チャートでの見方・「出来高は価格に先行する/確認する」基本原則・出来高ダイバージェンス（息切れ）・**セリングクライマックス（投げ売りの転換）**・OBV(グランビル)・**FXはティックボリュームで近似（本当の出来高が無い）**を網羅。事実はWebSearch照合。
- **SVG概念図3点つき**：①構成図（価格＋緑/赤の出来高棒＋橙の急増スパイク）②出来高ダイバージェンス（価格高値更新×出来高は山切り下げ）③セリングクライマックス（急落の底で出来高爆発→反発）。**ライト/ダーク両対応をpreviewスクショで実機確認済**。出来高用クラス（.s-vbar-up/.s-vbar-down/.s-vbar-big/.s-base/.s-note-r）を`<style>`に追加。
- **section-8は正直に明記**：当サイトは出来高を `hot-assets`（出来高急増ランキング）で活用する一方、**自動シグナルは監視対象にFXが多く出来高が取れないため発火条件に未組込**（価格・ボラ系中心）。＝今回のシグナル研究（出来高は補助・FXは取れない）と整合。関連カードはボリンジャー/RSI/hot-assets、CTAはhot-assetsへ誘導。第4(RSI)↔第5(BB)↔第6(出来高)を内部リンク接続。**シリーズ計6本**（MA/一目/MACD/RSI/BB/出来高）。
- 公開フロー＝従来同一（guidesカード手動挿入→publish_article→mw check✅→sync→update-market-news起動(success)→記事/guides/index全てライブHTTP200確認）。

#### ✅ 2026-06-03：テクニカル指標シリーズ 第5弾「ボリンジャーバンド」公開
- **`guide-bollinger-bands.html`（新規・SYNC済・ライブHTTP200確認）**（約41KB・compliance🟢白「そのまま公開OK」）。中央20SMA＋上下±2σ（標準偏差）の3本・計算・**バンド内に収まる目安（正規分布の仮定で約95%／実際は約9割前後と明確に区別）**・スクイーズ↔エクスパンション（ボラ）・**バンドウォーク（＋2σタッチ＝即売りではない）**・順張り/逆張りの使い分けを網羅。事実はWebSearch照合（John Bollinger・期間20/±2σ・%b）。
- **SVG概念図3点つき**：①構成図（価格＋±2σバンド塗り＋20SMA点線）②スクイーズ→エクスパンション（収縮帯→緑ブレイク線→拡大・上放れ）③バンドウォーク（右肩上がりバンドに価格が＋2σ張り付き）。**ライト/ダーク両対応をpreviewスクショで実機確認済**。BB用クラス（.s-bbfill/.s-bbband/.s-bbmid/.s-brk/.s-note/.s-note-g）を`<style>`に追加。
- section-8は「BB（±2σ）は複合シグナルの構成要素として実際に使用」と正直に明記（CLAUDE.md「ボリンジャー±2σ」・signals-logの bb_lower_touch/bb_upper_break と整合）。第1弾(MA)↔第3弾(MACD)↔第4弾(RSI)↔第5弾(BB)を内部リンクで相互接続、関連カードはMA/RSI/track-record。guides.html「📈チャートの読み方」最上段に掲載（badge-guide「解説」）。
- 公開フロー＝RSIと同一（guidesカードのみ手動挿入→publish_article→mw check✅→sync→update-market-news起動(success)→記事/guides/index更新履歴すべてライブHTTP200確認）。**シリーズ計5本**（MA/一目/MACD/RSI/BB）。

#### ✅ 2026-06-03 昼：サポレジ自動検出を technical-analyst に統合
- **`detect_sr_levels.py`（新規・SYNC済）**：スイングピボットのクラスタリングで主要S/Rを自動検出（★=タッチ回数=強さ、現値からの距離%、簡易トレンドライン）。ティッカー直接指定で自己完結（例 `python detect_sr_levels.py "GBPJPY=X"`）。`sys.stdout.reconfigure(utf-8)` でBashのcp932でも落ちない。
- **データ取得の回避策（重要）**：yfinanceライブラリ＝Yahooにブロックされ空／Stooq＝APIキー必須化、で両方不可。**Yahoo chart API を直接叩く**のが現状の解（`https://query1.finance.yahoo.com/v8/finance/chart/<ticker>?range=9mo&interval=1d`＋UA、PowerShellでもpython urllibでも通る）。
- **`technical-analyst.md` 更新（SYNC済）**：壊れたyfinance記述を上記に差し替え、「主要レベル」で `detect_sr_levels.py` を必ず使うよう指示。「レベルがある≠勝てる（high_break=-0.12R）」の戒めも追記。
- **end-to-end実証済**：GBPJPYでエージェントがツール実行→S/R（212.29★25タッチが強固）を一次情報に完全レポート生成。水平S/Rは実用レベル、トレンドラインは近似（向きの参考）。
- 残候補：B（S/R接近時の勝率をsignals-logで検証）／C（トレンドライン精度=チャネル検出）。S/Rを**実トレード採用**するなら別途バックテスト要。

#### ✅ 2026-06-03：残候補B＝「S/R主軸＋テクニカル」の勝率をsignals-logで検証（重要・要点）
- ツール `backtest_sr_edges.py`（日足S/R版）＋ `_sr_recent.py`（recent版）＋ `_sr_robust.py`（頑健性）。データ＝ライブ `_signals_live.json`（決済済み304件）。出力 `sr_edge_stats.json`/`sr_recent_stats.json`。**いずれもローカル・未SYNC**（analyze_signal_edges.pyと同方針）。
- **日足S/R版（look-ahead有り）は要注意**：表面は「S/R整合≤1ATR=56%/+0.547R」だが頑健性チェックで**方向交絡が露呈**＝整合の手柄はショート側だけ（n=13/84.6%、primary=macd_dead大半＝既知の「macd_dead×レジ反落ショート」と同一の疑い）、**サポ買いは−0.417Rで負け**。距離の単調性も無し。＝**S/Rの手柄と断定できない**。
- **C案＝recent_high/recent_low（発火時点・自分の時間足）でlook-ahead完全排除し再検証 → 結果が一変して良化**：
  - **S/R整合（サポ買い/レジ売り）≤1ATR：n=62・56.5%・+0.403R・✅安定**。うち**整合×ロング n=57・59.6%・+0.485R・✅安定**（前半後半とも黒字、ロングは227件と十分サンプル）。日足版の「サポ買い負け」は look-ahead 由来の誤りで、正しくは**サポ近接ロングに実エッジ**。
  - **runwayフィルタ（entry→TP1間にS/Rが挟まるか・方向非依存）：阻害 n=83・27.7%・−0.337R vs クリア n=221・44.3%・+0.110R**。long/short両方で一貫、**深さ感度も単調**（S/Rが進路の0–34%地点で塞ぐ＝−0.41R、TP直前67–100%＝−0.00R）。機構的に筋が通る。
  - generic テクニカル上乗せは相変わらず無効（クリア+上位足トレンド一致は逆に−0.196R）。
- **A＝runwayタグを本番エンジンに【記録のみ】実装・SYNC済（commit 81e1f9e）**：`generate_technical_alerts.py` に `compute_sr_runway(position_plan, indicators)` を追加し、`build_signal_log_entry` のレコードに `"sr_runway"`（blocked / block_frac / aligned / d_sup_atr / d_res_atr）を記録。**発火・メール・信頼度は完全に不変**（build_signal_log_entryはレコード整形専用＝前段に影響なし）。py_compile✅、実304件で blocked=83/aligned=62 と再現一致を検証済。**次回 technical-alerts 実行から新規シグナルに記録され始める**。
- **次の選択肢**：①数週間 sr_runway を蓄積 → blocked vs clear の**前向き実勝率**を確認（別レジームでの再現＝本採用の前提）。②再現すれば runway阻害を発火フィルタ/信頼度減点へ昇格（B案と統合）。③サポ近接ロング（+0.485R安定）も同様に前向きタグ化を検討。**まだ本採用しない**（13日・単一レジーム・多重比較の限界）。

#### ✅ 2026-06-03：シグナル成績の底上げ＝MFE/MAE分析＋選別tagの記録実装（重要）
- **問い**：「勝率は低くてOK、大きく取って資産を増やす案は？」→ MFE/MAE分析（`_mfe_analysis.py`、max_favorable/adverse_excursion を R換算）。
- **判明（やや意外）**：このシグナルは**大相場を取るタイプではない**。MFE中央値0.90R・90%点でも2.37R、**3R以上に伸びたのは4.3%だけ・4R以上0.7%・5R以上ゼロ**。右裾が薄く、「利を伸ばす」改造をしても期待値はほぼ不変（理論上限+0.008R）。正体は**短期の逆張り/平均回帰**で、**レンジregimeで+0.518R・トレンドで+0.17R**（レンジで効きトレンドで削られる）。SL負け183件の大半は一度も伸びず直行（+1R以上含み益だったのは14.8%）。勝ちのMAE中央値0.40R（SL=1.0R）でSLには詰める余地。
- **結論＝「大きく取る」より「選別＋建値で底上げ」**。`_selection_backtest.py`（look-ahead無しrunway直輸入）で厳密検証：
  - **veto（飛びつき買い/ma_goldenロング/runway阻害 を除外）**：−0.012R→**+0.224R**・勝率40→49%・**取引は半分(152件)維持**（⚠不安定）。
  - **keep tier**：`整合∪レンジ`(35%残/+0.425R/✅安定)、**`クリア∩レンジ`=精鋭(13%/勝率70%/+0.833R/✅安定)**。keep系は全て前後半黒字＝信頼度高い。
  - **建値ストップ(+1R)**：全フィルタに+0.05〜0.08R上乗せの普遍レバー（あげ戻し約15%を救済、上限）。
- **A＝選別tag `selection` を本番に【記録のみ】実装・SYNC済（commit 36171c3）**：`compute_selection_tier()` 追加、レコードに `selection`（tier=avoid/neutral/good/elite ＋ veto_chasing/veto_ma_golden_long/veto_runway_blocked/aligned/regime）。`sr_runway` と同じく **発火・メール・信頼度は不変**。py_compile✅、実304件で **tier別実Rが avoid −0.248R < neutral −0.093R < good +0.364R < elite +0.758R と完全単調**を確認。次回 technical-alerts から記録開始。
- **次（前向き検証後に判断）**：tierの順序がライブで再現したら、avoid抑制／good・elite優遇を信頼度スコア or 発火に昇格、建値ストップ実装。**B案＝「大きく取る」本命は別系統**（週足トレンドフォロー/スイング、広SL・トレールrunner、weekly-zone/weekly-strategyインフラに乗せる）として中期テーマ。**まだ本採用しない**（13日・単一レジーム・多重比較）。

#### ✅ 2026-06-03：エッジの正体＝「行き過ぎ（売られすぎ）の逆張り」を4データで確定＋パニック反発スキャナ
- ユーザーの気づき（人気/出来高に資金集中、行き過ぎを取る）を順に検証。**結論：このシステムの実エッジは一貫して平均回帰＝“安いパニックを拾う/熱狂を売る”**。
  - signals-log: 行き過ぎfade +0.31R（深い±2σ/RSI極値は+0.32R✅安定）、chase（順張り）は−0.03R。サポ買い+0.485R・レンジ+0.52R も同族。
  - **非FX9資産 日足2年 OHLCV（出来高検証）**：下落+出来高急増(パニック)→前向き5日+0.24σ/62%。**出来高を伴わない上昇は10日で失速**（出来高は“続伸の確認”）。
  - **交差検証（本丸特定）**：**RSI≤30 単独で +0.92σ/78%、RSI≤25 で +1.66σ/81%**。出来高急増は上乗せ（RSI≤30+パニックで+1.02σ）、バンド割れ%bはRSIと冗長。＝**主役はRSI売られすぎ、出来高は補助**。
  - マネーフロー snapshot：資金は今 日本株>米テック>…>コモディティ/クリプト。
- **ツール（すべてローカル・未SYNC、Yahoo直叩き）**：`panic_bounce_scan.py`（日次「投げ売り＝反発候補」スキャン）／`_panic_cross.py`（交差検証）／`_volume_divergence_backtest.py`／`_money_flow_snapshot.py`／`_overshoot_analysis.py`／`_mfe_analysis.py`。
- **現況スキャン例**：BTC（RSI23+出来高+2.1σ+下落）が唯一の🔴反発候補、米株/日経はRSI70台＝過熱側。
- **マーチンゲール検討は却下**：時系列で最大13連敗（good+eliteでも6連敗）、倍張りは38件目で破産。健全策＝固定比率/逆マーチン×+EV選別。
- **✅ デプロイ済（2026-06-03）＝D完了**：`panic-scan.yml`（GitHub Actions・毎日**7:27 JST**＋バックアップ7:47・workflow_dispatch併設・`weekly-levels.yml`型でYahoo直叩き、CCR403回避）。`panic_bounce_scan.py` が非FX9資産をスキャンし **`panic-scan.md`** を生成・コミット。手動triggerで completed success＋GitHubコミット＋HTTP200を実証。SYNC_FILESに py と yml を追加、`panic-scan.md` はSYNC禁忌（CLAUDE.md登録済・Actionが生成）。**panic-scan.md は前向き検証データ蓄積用の非公開メモ**。
- **🆕 候補日のみメール通知を追加（2026-06-04・実機送信確認済）**：`panic_bounce_scan.py` に `_maybe_email()` を追加。**RSI≤30の候補がある日かつGmail creds存在時（=Actions上）のみ** info0414@gmail.com へ送信（ローカル実行・候補なしの日は送らない）。`panic-scan.yml` に job-level env で GMAIL_USER/GMAIL_APP_PASSWORD/ALERT_RECIPIENT＋`pip install markdown` 追加。`email_weekly_zone.py` と同じSMTP_SSL方式、md→HTML。手動triggerで **「✅ パニック反発候補メールを *** に送信」をActionsログで確認**（BTC候補・宛先はsecretマスク）。⚠以前は「panic-scan.md コミットのみ＝メール無し」だった（ユーザーが当初その方式を選択していたため）。
- **🆕 拾いゾーン出力を追加（2026-06-03）**：候補ごとに「どこまで落ちうるか」をゾーンで提示。根拠＝`_overshoot_depth.py` 実測（RSI≤30後の追加下落 中央0.9ATR/75%1.7ATR/90%3.7ATR、反発中央1.2ATR）。出力＝拾いゾーン浅(−0.9ATR)/深(−1.7ATR)・最大想定(−3.7ATR)・`detect_sr_levels`式の近いサポート(★)・SL目安(最大想定/強サポ割れの下)・反発TP(+1.2ATR)。weekly-zone-planのラダー発想をパニック反発に適用。検出/参考のみ（分割・損切り前提、売買推奨でない）。
- **実トレード採用は前向き再現＋スリッページ確認後**（歴史内2年・上昇ドリフト期・深条件n小・bandwalk罠）。次の任意ステップ：数週間 panic-scan.md を蓄積→候補の実反発率を追跡／効けば hot-assets に「売られすぎ反発候補」枠 or 候補日のみメール通知。
- **⚠️ 時間足の整合（2026-06-03 ユーザー指摘で追加検証）**：出来高/パニック検証を当初**日足**で実施したが、システムは4h/1h。`_panic_4h.py`（1h取得→UTC4h合成、n=25,682）で4h再検証した結果：**エッジの向きは不変（RSI売られすぎが主役・深いほど強い・%b/出来高は弱い）だが効果量は日足の約1/4〜1/5**（RSI≤30: 日足+0.92σ/78% → 4h+0.20σ/61%、RSI≤25: +1.66σ→+0.31σ）。**4hでは出来高の上乗せが消える**（RSI≤30単独 ＞ パニック+RSI≤30）。＝**この行き過ぎ反発エッジは本質的に日足スイングで強い**。よって日次スキャナ(panic-scan.yml)は「4hメールとは別の日足スイング層」として妥当だが、**両者は別土俵**と意識すること。4hメール勝率改善には行き過ぎ反発(+0.20σ)より**選別tier(avoid除外で+0.224R)の方が効く**。教訓＝**検証は必ずシステムの実時間足に揃えてから（日足デフォルトに流れない）**。

### 📈 テクニカル指標 解説シリーズ 始動 ← 次セッションの主タスク（P1＝記事量産）
- guides.html に新カテゴリ **「📈 チャートの読み方（テクニカル分析）」** を追加。
- **第1弾「移動平均線」公開済**（`guide-moving-average.html`・45KB・compliance🟢白）。**3人チーム（content-writer＋seo-ux-strategist＋compliance-reviewer）＋ `mw publish` で量産する流れを実証済み**。
- **第2弾「一目均衡表」公開済（2026-06-02）**（`guide-ichimoku.html`・50.4KB・compliance🟢白「そのまま公開OK」・事実10項目照合済）。雲／三役好転・逆転／5本の線／時間論・波動論・値幅観測論を網羅。guides.htmlの「📈チャートの読み方（テクニカル分析）」セクションに第1弾と並べて掲載（badge-guide「解説」）。section-8は「一目均衡表は発火トリガーに未使用」と正直に明記。第1弾↔第2弾を内部リンクで相互接続済。
- **🖼️ シリーズ標準＝インラインSVG概念図（2026-06-02 確立）**：チャート系記事は文字だけだと伝わらないので、**手描きSVGの概念図**を入れる方針に決定。**第1弾・第2弾とも各3図実装済**：一目均衡表（①全体像 ②雲位置3パネル ③三役好転）／移動平均線（①SMA vs EMA ②パーフェクトオーダー ③GC・DC、2026-06-02後付け）。`<style>`に `.chart-figure/.svg-panels/.s-*` クラス（**ライト/ダーク両対応**・実価格不使用＝コンプラ安全）を定義。**実在価格でなく概念図とキャプション明記**。次弾以降も同手法で図解する（MACD=2線+ヒストグラム、RSI=0-100オシレーター等）。概念・マクロ記事にも後付け開始：**VIX**（水準ゲージ5色帯＋逆相関図）・**NISA**（年間枠内訳バー＋生涯枠1800万/成長枠1200万上限の箱型図）に図追加済（2026-06-02）。残り候補＝バフェット指数（ゲージ）／恐怖と強欲（メーター）／FOMC／iDeCo／投資の税金。ローカル確認は `.claude/launch.json` の `marketwatch-static`（python http.server 8765）→ preview スクショ。
- **第3弾「MACD」公開済（2026-06-02）**（`guide-macd.html`・42.1KB・compliance🟢白「そのまま公開OK」・事実7項目照合済）。MACD線/シグナル線/ヒストグラムの3要素・計算式・GC/DC・0ライン・ダイバージェンスを網羅。**SVG概念図3点つき（①構成図＝price+MACD/signal/histogram/0ライン ②GC・DC拡大 ③弱気ダイバージェンス）**。section-8は「MACDは当サイトのシグナルで実際に複合条件の一つとして使用」と正直に明記（CLAUDE.md実装と整合）。第1弾(MA)↔第3弾(MACD)↔第2弾(一目)を内部リンクで相互接続。
- **🎯 次セッション：シリーズを継続して量産**（**第4弾「RSI」は2026-06-03公開済**。次は第5弾以降：ボリンジャーバンド／フィボナッチ（実装済み fib_pullback と連携）／エリオット波動／出来高 …。**各記事にSVG概念図を必ず添える**。RSI=0-100オシレーター+30/70ライン図、ボリンジャー=±2σバンド図 が作りやすい）。狙い＝**エバーグリーン×高検索需要×低コンプラ＝SEO・AdSense両方に効く**。**内部リンクで束ねてトピック権威性**を作る。「薄い量産はNG・質が命」。
- 量産手順：WebSearchで事実確認 → content-writer（本文HTML）＋seo-ux（title/meta/JSON-LD）を並列起動（`.claude/agents/*.md` を Read→general-purpose に inline、model sonnet）→ compliance-reviewer（opus）監査 → `python mw.py publish --file … --category テクニカル分析 --emoji … --card-title … --desc …` または content-writer が②④⑤実行→sync→workflow。

### 💰 AdSense 審査突破（基盤収益・進行中）
- **不承認理由＝「有用性の低いコンテンツ」**（自動データページ中心で独自価値が薄いと判断）。ads.txt は「不明」だった。
- **実施済（6/1〜6/2）**：①`ads.txt` 設置（pub-2552122294306014・ライブ）②about.html **E-E-A-T強化** ③薄い自動ページ noindex ④トップに「📚 注目の解説記事」前面化 ⑤質の高い独自記事の量産開始（MA記事）。
- **次（ユーザー操作）**：コンソールで**お支払い情報追加＋サイトをリンク → 数日後に再審査リクエスト**。質の高いシリーズ記事が増えるほど有利。

### 🗺️ 年商1000万ロードマップ（`ROADMAP_10M.md`＝戦略の単一ソース・月初見直し）
- ゴール月商83万＝3本柱（AdSense×アフィリ×note）。**最大レバー＝証券/FX口座アフィリ（弁護士相談クリアが前提）**。
- **現状＝プレ収益・低トラフィック**（A8: 月1,200インプレ・成約0／AdSense未承認＝実質¥0）。当面の二大レバー＝**P1（記事量産でPV成長）＋P0（弁護士で金融アフィリ解禁）**。

### 🎣 シグナル新機能：ファンダ整合フィボ押し目（メールON・6/2実装）
- `fib_pullback_long/short`：fundamental-context が BULLISH/BEARISH（確信度HIGH/MID）× **ゴールデンポケット50-61.8%押し**で発火。両方向・モメンタムフィルタbypass・対象8資産。詳細 `memory/04_technical_rules.md`。発火件数と実勝率を signals-log で監視。

### 🔧 その他（6/2）
- ナビ崩れ修正：`generate_monthly_report.py`/`auto_weekly_review.py`/`auto_indicator_preview.py` を9ボタンに統一＋リンターにナビ整合チェック追加。
- **routine 計8本**（fundamental-briefing / weekly-zone-plan / article-idea-scout / daily-market-preview / political-digest / compliance-patrol / weekly-strategy-brief / site-qa-lint）。

### ⏰ 時間依存
- **6/7(日)**：weekly-strategy-brief 初回サイクル（17:00 levels→18:30 routine 3人＋検証→20:13 描画）で、6/8週の「今週の投資戦略」記事に **verified シナリオ**が載るかライブ確認（`mw status weekly-strategy.yml`）。

---

## 🎯 直近セッション（5/29〜6/1）でやったこと

「シグナル成績が悪い」を起点に、**個人トレード支援の自動化**と**サイトの情報品質向上**を一気に構築。詳細は `SIGNAL_REDESIGN.md` と `memory/03_initiatives.md`。

### A. 自動で回り続けている仕組み（予約エージェント routine ＋ GitHub Actions）

| 仕組み | 種別 / ID | スケジュール(JST) | 役割・出力 |
|---|---|---|---|
| **fundamental-briefing** | routine `trig_01M7uY1H8uR6tEwF1CJ7jXzV` | 毎日 06:00 / 15:00 | 信頼性検証ニュース＋regime/bias → `fundamental-context.json`。日本語・`published`日付・`comment`(💡一言)付き |
| **weekly-levels** | Actions `weekly-levels.yml` | 日曜 17:00 | `compute_levels.py`で18銘柄の正確な水準 → `weekly-levels.json`（※CCRはyfinance403不可なのでActions側で計算） |
| **weekly-zone-plan** | routine `trig_01LP5pbD28BK55bE3GZWaHJf` | 日曜 20:00 | 18銘柄の上下ゾーン＋ラダー指値＋SL/TP/R:R → `weekly-zone-plan.md`（weekly-levels.jsonを読む） |
| **weekly-zone-email** | Actions `weekly-zone-email.yml` | 日曜 21:30 | `email_weekly_zone.py`で weekly-zone-plan.md をHTMLメール送信（→ info0414@gmail.com） |
| **article-idea-scout** 🆕 | routine `trig_01FmFNFSTkdx35nu1kWwKoYW` | 毎日 07:30 | 記事ネタ候補（SEOタイトル案＋根拠ソース）→ `article-ideas.md`（非公開・編集用メモ） |
| **daily-market-preview** 🆕 | routine `trig_01GFQ6tLGPhvEZ5crJgPRqCh` | 毎日 21:00 | 翌日の重要指標＋市場コンセンサス（economic-events.json突合）→ `daily-preview.md`（非公開・個人用） |
| **political-digest** 🆕 | routine `trig_01B1WV4bru6iFxr7SFB94huh` | 毎日 22:00 | political-feed.json を要約（重要発言トップ3-5＋市場影響）→ `political-digest.md`（非公開） |
| **compliance-patrol** 🆕 | routine `trig_016Pkyto4UfxhHP1sU2i5NP9` | 日曜 09:00 | 公開 guide-*.html を法務巡回（黒/グレー/白）→ `compliance-scan.md`（非公開・監査メモ） |
| **weekly-strategy-brief** 🆕 | routine `trig_01StownkcHrYyRbMMpVxVy2Z` | 日曜 18:30 | **3人エージェント(fund/tech/risk)で起案＋検証エージェントが全数値をweekly-levels.jsonと照合＋compliance** → `weekly-strategy-context.json`（`verified`付き） |
| **weekly-strategy（描画）** | Actions `weekly-strategy.yml` | 日曜 20:13(+30) | 上記contextで週次戦略記事を強制再描画（旧18:13の冗長版を転用）。verified=trueのシナリオのみ反映 |
| **site-qa-lint** 🆕 | routine `trig_01Ph7pZ1WpjL8mZn7gXj5TEm` | 土曜 10:00 | `check_site_consistency.py`（リンター）を自動実行→不変条件の崩れを検査→`site-qa-report.md`（非公開） |

> 🆕 **新設 routine 計6本（5/31:4本＋6/1:weekly-strategy-brief・site-qa-lint）→ routine総数8本**（Max枠15/日に余裕）。出力JSON/mdは全て **SYNC禁忌**（routineがmain生成、ローカルpush禁止）。routine は Gmail鍵/yfinance不可（メール送信・価格計算はActions側）。

- routine の確認/編集: claude.ai `/code/routines/<ID>`、または schedule スキル＋RemoteTrigger ツール（プロンプト変更は update）。
- routine は **クラウド(CCR)実行**。リポジトリへ commit は可能だが **yfinance は403で不可**・Gmail鍵も持てない（→データ計算とメール送信はActions側に分離している）。

### A2. 週次戦略の品質アップグレード＋日付バグ修正（2026-06-01）
- **問題**：週次戦略記事のシナリオ数字（日経60-61k等）が `auto_weekly_strategy.py` に**ハードコードされ陳腐化**（実勢66k/ドル円159/BTC73k と乖離）。精度＆コンプラ問題。
- **対応①応急**：誤数字のシナリオ表を撤去し「リニューアル中」プレースホルダへ（force再生成でライブ反映済み、誤情報除去）。リスク欄の「158円」も中立化。
- **対応②本命＝多エージェント＋数値検証パイプライン**（あなたの要望「3人で真剣に・数字は絶対正確・書いた後に照合する確認役」を実装）：
  - **producer**＝routine `weekly-strategy-brief`（日曜18:30）：fund/tech/risk の3エージェントで起案 → **検証エージェントが全数値を `weekly-levels.json` と1つずつ照合＋compliance** → `weekly-strategy-context.json`（`verified:true/false`）。テスト実走で **verified=true・全35数値一致**を確認済（実勢価格に完全一致）。
  - **consumer**＝`auto_weekly_strategy.py`：`verified=true` かつ **鮮度60h以内**のときだけ context からシナリオ描画。無ければプレースホルダ（誤情報を出さない安全設計）。
  - **render**＝`weekly-strategy.yml`（日曜20:13、force）：routine の後に記事を強制再描画して検証済みシナリオを反映。
- **稼働**：**次の日曜(6/7)サイクルから「今週の投資戦略」が3人＋検証版で自動更新**。現6/1週記事は構築前生成のためプレースホルダのまま（月曜のforce再生成は6/8週を作る＝日付ズレになるので見送り）。
- **日付バグの真因（重要・横展開可）**：GitHub Actions は**UTC実行**。素の `datetime.now()`/`date.today()` は9hズレ（JST午前0-9時は前日）。`generate_stock_chart.py` の3箇所をJST明示に修正済。Gitコミット時刻がUTC=前日表示になるのも同根。Geminiの推測日付対策として `auto_weekly_strategy.py` のプロンプトに基準日明示＋推測日付禁止を追加済。
- **記事の発見性自動化（同セッション）**：index.html に「今週の投資戦略」自動バナー＋📰更新履歴へ自動登録（`build_weekly_strategy_banner()`/`build_weekly_history_entry()`、最新guide-weeklyを自動検出）。**週次記事は更新履歴に手動追記しない**（二重表示防止）。

### A3. 保守の自動化ツール群（2026-06-01）— 「ルールが増えても破綻しない」基盤
**設計思想：人間が手で守るルールを、コードが自動で守る形へ。新ルールは"チェックを1個足す"で拡張。**

| ツール | 役割 |
|---|---|
| **`mw.py`**（司令塔CLI） | `python mw.py check / publish / sync / trigger <wf> / status [wf] / routines`。運用の単一入口 |
| **`check_site_consistency.py`**（リンター） | 不変条件を自動検査：🚨SYNC禁忌の混入（巻き戻し事故防止）／kinsho-v1免責／**ナビ9ボタン整合（生成スクリプト.pyを検査）**／SYNC_FILES登録／リンク切れ。errorで exit 1。ローカル=フル、リモート=SYNC_FILES系スキップ（環境判別） |
| **`publish_article.py`** | 記事公開の②④⑤を1コマンド・冪等（`mw publish` が内部利用）。③sitemapは自動化で不要に |
| **routine `site-qa-lint`** | 土曜10:00にリンター自動実行→`site-qa-report.md`（人が気づく前にドリフト検知。テストで実際に複数の問題を自動発見した） |

- **記事公開は `python mw.py publish --file ... --category ... --emoji ... --card-title ... --desc ...`** で ②→整合性チェック→sync→workflow起動まで一気通貫（`--dry-run`で確認）。**sync前に `python mw.py check` を習慣化**。
- **更新履歴の改修**：`generate_market_news.py` の `_history_items` リスト（`{date,line}`）を**日付降順ソート→最新5件**に自動整列。新記事はリストに1件足すだけ（週次は `build_weekly_history_item` が自動追加）。
- **sitemap.xml 全自動化**：`build_sitemap_xml` が**全 guide-*.html を自動収集**して再生成（手動追加不要）。二重管理解消のため **sitemap.xml は SYNC禁忌へ移動**。
- **ナビ崩れ修正**：`generate_monthly_report.py`/`auto_weekly_review.py`/`auto_indicator_preview.py` の旧5-6ボタンナビを9ボタンに統一（リンターのナビチェックが今後のドリフトを検知）。

### B. シグナルエンジン再設計（`SIGNAL_REDESIGN.md`）
- トップダウン4階建て（Layer0リスク環境→Layer1方向バイアス→Layer2テクニカル→Layer3ブレーキ）。
- **Phase 1 デプロイ済（記録のみ）**：`generate_technical_alerts.py` が各シグナルに `risk_regime`/`directional_bias`/`fundamental_context.bias_aligned` を記録。発火・メール挙動は不変。
- track-record.html の既定タブを **4H（本番成績≈54%）** に変更済。
- **Phase2/3 未着手**：データ蓄積後に「bias逆行を弾けば勝率改善するか」を signals-log で検証 → OKなら発火フィルタ本稼働。

### C. サイト（marketwatch-jp.com）の改善
- トップ「本日のマーケット」4カードの📰関連ニュースを **検証済みブリーフィング**（✔信頼度/🗓日付/💡コメント）に差し替え。重複していた専用「信頼性検証済みニュース」セクションは**削除**。古い順問題は published 日付の新しい順ソートで解消。
- **市場解説3記事を公開**（compliance🟢・8ステップ済）：
  - `guide-japan-strategy-2026-05.html`（攻め/守りセクター戦略）
  - `guide-bank-stocks-2026-05.html`（日銀利上げと銀行株・メガvs地銀）
  - `guide-oriental-land-2026-06.html`（**2026-06-01**：オリエンタルランド4661 暴落の5要因＋復活3シナリオ。出典付き・compliance🟢白）

### D. その他
- `SwingTrend_EA.mq4`（日足トレンド押し目＋3ATR追従）：バックテストで実データのエッジは薄く**実弾見送り**。手動の出口管理ツールとして保管。
- ユーザーの実トレードを `my-trades.json` に第7〜17号まで記録済（今週分ネット +4,165 円）。

---



---

# 📦 2026-06-28 退避（SESSION_HANDOFF からスリム化のため移動・10セクション）

## ✅ チャートSVGの文字重なりを「ゲートで検出」＋既存8記事を一括修正（2026-06-26）

研究日誌グラフでタイトルと閾値ラベル等が重なる事例（データの信憑性を損なう）→ レビュアー増員ではなく**コードで再発防止**（feedback: ルールはコードで強制／並列化は事故防止に無効）。
- **`signal_lab_verify.py` に `text_overlap_check()` を追加**（各 `<text>` の概算ボックス＝座標・text-anchor・font-size・文字数×em係数〔和文≒1em/英数≒0.55em〕で **text同士の重なり＋横はみ出し**を検出 → 既存「SVG警告→RED→人間レビュー」に合流）。今後の自動公開で重なる図は止まる。pre/post の実データで検出・誤爆なしを確認済。
- **既存 publish 済みも棚卸し**：`_scan_overlaps.py`（scratch・読取専用＝検査関数を全 guide-signal-lab に適用）で**8記事16件**検出 → GET→座標調整→PUT で修正 → 再スキャン**0件**＋ローカル描画で目視OK。
- 再発時は `python _scan_overlaps.py`（全guideは `--all`）で棚卸し可。⚠️概念図SVGは誤検出が出やすいが、過検出はRED＝人間レビュー行きで安全側。閾値ラベルは「ライン下端／枠下の空き行／anchor反転で目盛の逆側／枠内の間隙」へ逃がすのが定石。

---

## ✅ 経済カレンダーに「主要企業の決算予定」追加（2026-06-26）

calendar.html に 📊 決算セクションを新設（マクロ指標グリッドの下・見方セクションの上）。**米国20社＋日本20社**の決算発表日を表示。ライブ反映済み。情報提供であり投資助言ではない旨の免責付き。

- **データ＝`earnings-calendar.json`**（SYNC_FILES入り・ローカル生成→commit方式）。生成は **`build_earnings_calendar.py`**：
  - **US=Nasdaq API自動取得**（`api.nasdaq.com/api/calendar/earnings?date=` を今日から約95営業日走査し主要20銘柄を収集。要 User-Agent）。**Nasdaq未掲載の遠い銘柄(NVDA/AVGO/WMT)は `US_FALLBACK` の前年実績ベース暫定日**で補完（確定して Nasdaq に載れば自動取得が優先）。
  - **JP=`JP_CURATED` のキュレーション20社**（無料の自動ソースが無いため）。確定3社=任天堂/NTT/ファストリテ、他17社は前年同期実績ベースの推定（`tentative:True`→画面に「（予定）」表示）。
  - `generate_market_news.py` の **`build_earnings_section()`** が JSON を読んで描画するだけ（取得はしない＝重い fetch と頻繁な描画を分離）。⚠️ Nasdaq は GitHub Actions で弾かれ得るため**ローカル生成**にしている。
- **更新 cadence（重要・年4回の決算期ごと）**：① `JP_CURATED` を各社IR/株探の確定日に更新（特に**7月入り後**：今は予定が多い）② `python build_earnings_calendar.py` ③ `python mw.py sync`（earnings-calendar.json と builder を push）④ `python mw.py trigger update-market-news.yml`（calendar 再生成）。確定したら `tentative` を外す。
- 銘柄を増減したい時は build_earnings_calendar.py の `US_TICKERS` / `JP_CURATED` を編集。

---

## ✅ サイト全体・記事横断検索（site-search.js）— 全ページ完了（2026-06-26）

ナビバーではなく **右上フローティング🔍**（`/`・Ctrl+K でも開く）。検索データは **guides.html を単一ソースに初回 fetch＋解析**＝索引ファイル/ビルド改修ゼロ・新記事は自動で検索対象。guides.html 自身は既存の「ページ内フィルタ」を持つため floating は**除外**（二重回避）。なぜフローティングか＝ナビ11ボタン化でモバイル2×5グリッドが崩れる＋110ページのナビ手術回避。

- ✅ **ライブ反映・検証済み**：`site-search.js`（HTTP200・10KB）／6コアページ（index/calendar/charts/vix/market-health/hot-assets＝update-market-news 再生成済み）／静的記事 約120本＋about/contact/privacy。検証＝全ページのタグ存在＋アセット配信＋ローカル実機での完全動作（絞り込み/遷移/キー操作/ライト・ダーク・モバイル）。
- ✅ 生成元にタグ注入済み：`generate_market_news.py`(×7) `generate_youtube_summary.py` `generate_track_record_page.py` `build_political_feed_page.py`。`site-search.js`＋保守ツール `inject_site_search.py`（静的HTMLへ冪等注入・guidesと生成9ページは除外）は **SYNC_FILES 入り**。
- ✅ **生成3ページ**（youtube-summary/track-record/political-feed）＝全て🔍ライブ反映済み（生成元にタグ済み→各 workflow 再生成で反映。youtube は 2026-06-26 に手動 trigger）。
- ✅ **task #7 完了（2026-06-26）**：GitHub 上の全 guide-*.html **129本**にタグ注入済み。ローカルに無いクラウド記事36本は **`_inject_cloud_search.py`**（scratch・SYNC外＝`_fix_cloud_mobile.py` 同型の GET→`</body>`前にタグ注入→PUT・冪等）で自己修復。再発時はこれを再実行すれば未注入分だけ埋まる。
- ✅ **恒久化（将来の新記事に自動付与）**：`publish_article.py` が公開時に🔍タグを `</body>` 前へ自動注入（mobile-fit 注入の直後・冪等。news/signal-lab/手動 guide をカバー）。週次/月次は `auto_weekly_strategy.py`／`auto_weekly_review.py`／`generate_monthly_report.py` のテンプレにタグ追加済み。
- ⚠️ guides.html は floating 検索を**載せない**（独自のページ内フィルタを持つため）。`inject_site_search.py` の EXCLUDE に `guides.html` を追加済み＝再 apply でも二重化しない。
- ⚠️ デプロイ中に api.github.com が WinError 10060 を反復（既知）。`--force` は**ローカル変更ファイルのみ PUT・未変更は⚡スキップで保護**と実証済（auto-memory [[feedback-sync-force-utf8]]）。直接実行時は `PYTHONUTF8=1` 必須（cp932で絵文字クラッシュ）。

---

## ✅ スマホCSS v3 — 全 guide 112件に反映完了（2026-06-22）

スマホの表が横スクロールする件（オーナー要望）＝**v3 対応完了**：表のセルは折り返さず1行（数字も説明も縦に割れない）＋**はみ出す表だけに「→ 横にスクロールできます」誘導**（スクロールで消える小 script）。`fix_mobile_overflow.py` の BLOCK を v3 化（style＋`<script id="mw-mobile-fit-js">`）、置換 regex も style＋script 対応に拡張。

- ✅ **guide 112件すべて v3**（ローカル sync 分＋クラウド専用＋当日新着 `guide-news-2026-06-22-nikkei-72k`。`_fix_cloud_mobile.py` 最終実行＝差し替え31/変更なし81/失敗0）。
- ✅ 今後の新規記事は `publish_article.py` が公開時に v3 を自動注入（`fix_mobile_overflow.py` v3 は GitHub 反映済）。
- ⚠️ api.github.com は throttle が断続的に出た（WinError 10060。書きは api のみ／raw は throttle外）。大量PUT後に起きやすい。混雑時は per-path の `_fix_cloud_mobile.py`（GET+PUT・0.4s間隔）が sync より通りやすい。
- ⚠️ SYNC3件（`guide-jp-value-vs-zombie`／`guide-risk-by-account-size`／`guide-jpy-intervention-2026-06`）は cloud 経路で v3 化したため local(CRLF)↔GitHub で次回 sync が staleガードに 🚫 することがある＝意図確認のうえ `--force` か通常 sync で再反映すれば綺麗（中身は同一 v3）。

---

## ✅ デプロイ待ち — 全件完了（2026-06-22）

✅ **2026-06-21 夜：`python sync_to_github.py`（182件・失敗0）** — スマホ修正の残り記事3＋ツール3、ゴールド土日連投の修正（`generate_technical_alerts.py` の市場休止ガード＝**次回 technical-alerts 実行分から土日メール停止**）、本ハンドオフ自体まで反映。api.github.com の throttle（WinError 10060）は自然回復済。

✅ **2026-06-22：item #2 完了** — クラウド公開記事のスマホ修正。GitHub上の guide-*.html 111件を走査し、`id="mw-mobile-fit"` 未注入の **26件**（`guide-auto-*`／`guide-news-2026-06-19〜21`／`guide-signal-lab-006〜009・014〜016`／`guide-weekly-*`／`guide-weekly-review-*`／`guide-monthly-report-2026-05`）に注入PUT（失敗0）。contents API で代表3件 marker=True を確認・`mw check`＝エラー0。
- 今後の新規クラウド記事は `publish_article.py` が公開時に mobile-fit を自動適用するため、この backfill は一度きり。再発時用に `_fix_cloud_mobile.py`（ローカルscratch・SYNC対象外）を残置。

✅ **2026-06-22：スマホCSS v2（数字の桁割れ修正）** — 旧 `*{overflow-wrap:anywhere}` が狭い表で価格を1桁ずつ縦に折る不具合（例＝intel記事の `+10.64%（終値$133.99）`）。`fix_mobile_overflow.py` の BLOCK を v2 化（`break-word`＋表の太字数値 `white-space:nowrap`＋左右余白圧縮 `.article` 14/12px・セル6px＋360px段＋本文小型化）。同ツールを「**既存ブロックを差し替え**」方式に変更（`apply_block`）。ローカル98件→sync、クラウド専用27件→`_fix_cloud_mobile.py`。**GitHub guide 111件すべて v2**（contents API で確認・`mw check`エラー0）。
- ⚠️ **学び（次回ハマり防止）**：① Windows の text-write で BLOCK が CRLF 化し sync はバイナリ push → クラウド側は LF 比較で「常に差分」に見え無限再PUTの罠。`apply_block` の同一判定を**改行正規化**で回避。② `_fix_cloud_mobile.py` は **ディレクトリ listing の sha が約60秒キャッシュ**で古い／**raw.githubusercontent は5分キャッシュ**。内容・sha は必ず**パス指定 contents API**（`contents/{name}?ref`）で取り直すこと。

---

## ✅ 2026-06-24 セッション

- **公開記事**：`guide-per-pbr.html`「PERとPBRとは？株の割安・割高を見分ける2大指標をやさしく図解」公開（カテゴリ投資の基礎知識・📊）。**インデックス記事（noindexでない）＝AdSense直結の"実のある記事追加"**。コンプラ独立監査=🟢白（全数式＋2023年東証PBR1倍割れ改善要請を出典付きで事実確認）。PER/PBRの仕組み→違い→PBR=PER×ROE→バリュートラップ注意。割安/ゾンビ・急落・NISA・分散と内部リンク。`mw publish` 一気通貫（185/0）・ライブ200・guidesカード反映。
- **公開記事②**：`guide-order-types.html`「成行・指値・逆指値とは？株の注文方法の違いと使い分けを図解」公開（投資の基礎知識・🧾・インデックス記事）。コンプラ独立監査=🟢白（仕組みの事実確認OK・過去C1前例に倣い「ほぼ確実」等の断定を軟化）。成行/指値/逆指値の仕組み→比較→場面別使い分け→薄商い/ストップ高安の注意。損切り・急落・夏枯れ・ポジションサイズと内部リンク。`mw publish`（186/0）・ライブ200。
- **公開記事③**：`guide-interest-rates-bonds.html`「金利と債券とは？金利が上がると債券価格が下がる理由をやさしく図解」公開（投資の基礎知識・💴・インデックス記事）。独立Opus監査=🟢白（修正なし。個人向け国債の中途換金=元本割れしない設計を財務省ソースで裏取り／断定回避「〜傾向/〜と言われます」徹底／特定商品の推奨なし／免責三層）。債券の3要素→利率と利回りの違い→金利と価格の逆相関（手描きインラインSVGのシーソー概念図）→デュレーション→5リスク→株への4経路（割引率/安全資産/銀行利ざや/為替）→個人向け国債・債券投信・分散。`mw publish`（187/0・整合性✅エラー0）・ライブ200確認済（💴/SVG/免責 検出）。内部リンク=銀行株/PER・PBR/スワップ/分散。
- **公開記事④**：`guide-simple-vs-compound-interest.html`「単利と複利とは？『利息に利息がつく』複利の力をやさしく図解（72の法則も）」公開（投資の基礎知識・📈・インデックス記事）。独立Opus監査=🟢白（修正なし。100万円×年5%の単利/複利テーブル[10年162.9/20年265.3/30年432.2万]・72の法則・−50%→+100%回復まで全数値を電卓で再検算し一致／数値は「計算上の例・運用成果を保証しない」注記＋『元本保証で高利回り』を詐欺注意として明示否定／免責三層）。単利vs複利の違い→年5%の差→72の法則→効かせる3条件(利回り/期間/再投資)→損失・手数料・税金にも効く注意→再投資/つみたて/NISA。手描きSVG(単利=直線/複利=曲線)。`mw publish`（188/0・整合性✅エラー0）・ライブ200確認済。内部リンク=複利とドローダウン/ドルコスト/NISA/金利と債券。
- **公開記事⑤**：`guide-etf-vs-mutual-fund.html`「ETFと投資信託の違いとは？仕組み・コスト・使い分けをやさしく図解」公開（投資の基礎知識・🧺・インデックス記事）。独立Opus監査=🟢白（修正なし。商品比較系で最警戒の「優劣誘導」「特定商品名の推奨」をいずれも回避＝中立に使い分けで整理／ETF=上場投資信託=投信の一種・基準価額vsリアルタイム・信託報酬や分配金再投資・乖離・タコ足分配注意・NISA枠の対象差まで現行制度として正確／免責三層）。共通点(詰め合わせ分散)→比較表(取引/コスト/分配金/積立)→目的別の使い分け→注意点→NISA。手描きSVG(投信⊃ETFの包含図)。`mw publish`（189/0・整合性✅エラー0）・ライブ200確認済。内部リンク=分散/単利と複利/注文方法/NISA。
- 記事キュー残：**なし（基礎キュー＝金利と債券・単利と複利・ETF×投信 を6/24に全消化）**。次トピックは autodraft topicキュー補充 or 新規候補の選定から。
- **ヘッダー統一（6/24・デザイン統一性）**：オーナー指摘「ナビバー各ページでトップのタイトルがバラバラ」を解消。原因＝6コア/データページだけが我流の大見出し（ブランド名なし・色も赤/ピンク/青緑バラバラ）で、残り80ページ超（ブランド「📊 MarketWatch AI」先頭）と不一致だった。対応＝`generate_market_news.py` に**共通関数 `brand_header(emoji,title,updated,extra)` を新設（単一ソース＝今後ドリフトしない）**し、index/calendar/market-health/hot-assets/charts/vix＋preview の計7ページのヘッダーを2段化（①固定青グラデのブランドバー＋タグライン ②ページ名＋最終更新のサブ行）。index の📊重複は📰に。ダーク背景は各ページの `header{}` 基底＋dark スクリプトに委譲＝**インラインで色固定せずダーク非破壊**、`.header-inner` の flex 不使用で崩れ回避。`COMPILE OK`→sync(commit bb821c4)→workflow→**ライブ6ページ全て統一ヘッダー反映を実機確認**。今後ヘッダーを変えるときは `brand_header()` 1か所を直す。
  - 🆕 **静的ページの外れ値も是正**：オーナーがスクショで指摘の `guide-investment-books.html`（古い/独自テンプレ＝ヘッダーにタグライン無し＋`.nav-btn` に `display:inline-flex` 無しで `min-width:170px` が効かずボタン形が違う）を標準化（commit 27e2582）。同症状を全 guide で再スキャン→**真の該当は guide-news 3本のみ**（2026-06-15/-17/-18。当初23本ヒットは誤検知＝inline-flex がルール内別位置にあり正常）。news 3本は contents API 直PUT で標準化（`_fix_news_navbar.py`＝SYNC外scratch・巻き戻し不能・冪等）。全て実機で tagline/header-inner/nav inline-flex/hover を確認。
- **全ページ2段ヘッダー＋ナビ5×2固定（6/24・オーナー要望「移動した瞬間に現在地が分かるよう全ページにカテゴリー名を」）**：全ページのトップを「①ブランドバー＋②カテゴリー名」の2段に統一。ナビ先ページ＝各名（guides→📚解説記事／track-record→📊シグナル成績／youtube→📺YouTube要約／political-feed→🚨政治発言ライブ／投資本→📖投資本）、**個別解説記事 約105本＝📚 解説記事**、6コア＝各ページ名（既存）。ナビは `.nav-bar` に `max-width:1000px;margin:0 auto` 追加で**デスクトップ5個×2列に固定**（スマホ2列は従来通り）。ヘッダー寸法も統一＝ブランド1.6rem／タグライン0.85rem・間隔4px（market-healthの1remタグライン解消、brand_headerを1.5→1.6rem）。実装＝静的106本 `_apply_universal_header_nav.py`／生成器8本 `_apply_gen_header_nav.py`＋`brand_header()`編集。**⚠️106本一括syncで api.github.com throttle(WinError10060)に当たり**、reconcile方式（GitHub最新GET→編集当て直し→fresh shaでPUT＝巻き戻し不能）の `_push_header_nav_remaining.py`／`_push_gmn.py`／`_fix_news_navbar.py` で全件押し込み。contents-API push分17ファイルは `.sync-cache` 基準を `_reset_cache.py` でpop済（次sync再baseline）。**track-record と youtube も反映完了**（track-record は **`technical-alerts-1d.yml`＝`--no-email` でメール副作用ゼロ**に再生成／youtube は `update-youtube-summary.yml`）。実機検証＝6コア＋political-feed＋track-record＋youtube＋静的サンプル全てカテゴリ行/5×2/サイズ統一OK＝**全ページ完了**。今後の変更点＝静的は上記2スクリプト、生成器は `brand_header()` と各生成器の該当行（`_*` scratchはSYNC外で残置）。
- **AdSense 再監査＆second-tier（6/24・詳細は `ADSENSE_CHECKLIST.md`）**：6/19のnoindex対応はライブで生存＋編集記事が +20 で厚みUP＝**再申請レディ**を実機確認（sitemap混入0・6コア独自解説生存・必須ファイル全200・`mw audit`改善候補0）。**second-tier 実施**＝index残の「日付つきイベント速報フラッシュ7本(btc-crash×2/nikkei-break×2/us-china-summit×3)」を `noindex,follow`＋sitemap除外（`NOINDEX_SLUGS`に追加→`apply_noindex.py`→sync189/0→workflow）。深掘り個別銘柄/bank-stocks/jpy-intervention-2026-06はindex維持。**残ユーザー操作＝Search Consoleで薄ページが「除外(noindex)」化を確認→再申請（目安6/26）**。

---

## ✅ 2026-06-23 セッション（夏枯れ記事＋調整買いリスト）

- **公開記事**：`guide-summer-doldrums.html`「夏枯れ相場とは？7〜8月の薄商いを乗り切る個人投資家の備え方」公開。コンプラ独立監査=🟢白（特定銘柄なし・断定なし・免責二層・2024-08-05急落データは日経/Bloomberg一次ソース一致）。ライブ200・guidesカード・index更新履歴 反映確認済。季節性ジャンルで `guide-sell-in-may` の姉妹編。
- **個人用（非公開・SYNC除外）**：`_MY_CORRECTION_WATCHLIST.md`＝「大調整が来たら買う」候補リスト。土台＝`_jp_doublebagger_owner.csv`(48銘柄)＋`MY_TRADING_RULES` の「続伸＝risk_off で点火する条件付きエッジ」。中核8(中型〜大型・流動性)／サテライト7(小型高スコア)／ディフェンシブ2＋発注前5問。点火サイン＝日経/TOPIX が60日線割れ。**平常時(risk_on)は寝かせ、落ちてる最中に飛びつかない**。
- **公開記事②（続編）**：`guide-correction-playbook.html`「株の急落・調整局面での立ち回り方｜“落ちるナイフ”の見分け方」公開。コンプラ独立監査=🟢白（「教育コンテンツの理想形に近い」評価・特定銘柄なし・下げ止まり指標[RSI/サポート/VIX]は教育目的の注記付き・分割エントリーvsナンピンの違い）。ライブ200・guidesカード反映。夏枯れ記事と相互リンク。
- 続編候補（後日）：セクター別の備え／記事キュー（金利と債券・単複利・ETF×投信・注文方法・PER/PBR）。
- 🆕 **YouTube要約ページに「今日/昨日/一昨日」切替タブを実装（`generate_youtube_summary.py`）**：以前「3日分保存したい」がトラブルで止まっていた件。元々 KEEP_DAYS=3 で3日分保持＋`generated_at` 日付グループ化まではできていて、**タブUIだけ欠けていた**のが正体。`build_html` を「最新3生成日→今日/昨日/一昨日タブ＋既定は最新日のみ表示・他は hidden」に改修＋`.day-tab` CSS＋`mwDay()` 切替JS＋ダークモード対応。raw実データで検証＝3タブ/3セクション/hidden2/JS・CSS有を確認。⚠️`youtube-summary.html`/`youtube-summary-data.json` はSYNC禁忌＝直すのは生成スクリプトのみ→反映は cron(朝10/11)か `mw trigger update-youtube-summary.yml`。タブは2生成日以上あるとき表示（蓄積で1→3タブに育つ）。

---

## ✅ 2026-06-20 セッション

### 午前〜（別セッション）：JP株システム一気通貫＋研究日誌救出
詳細は auto-memory `project_jp_doublebagger`（最厚）参照。要点：
- JP株ダブルバガー・システム完成（J-Quants 点in-time財務で検証／A1〜A3 クラウド自動化／**レジーム・コックピット**＝指数 vs 60/200日線＋市場の幅の多数決で上昇・下落を判定→下落でサイズ自動で守りへ）。公開記事2本（コンプラ白）＝`guide-jp-value-vs-zombie.html`／`guide-risk-by-account-size.html`。守りエッジ群は `MY_TRADING_RULES.md`（ローカル専用・SYNC除外）。
- 🚑 研究日誌のカード消失を local-drift から全復元（ライブ研究日誌 #1〜15）。
- 🔒 再発防止A＝`publish_article.py` に公開前 reconcile を内蔵（commit 1d28085）。

### 午後（本セッション）：B → C 完了（オーナー「順番に」）
- **B＝カバレッジ番人 ✅実装・デプロイ済**：`check_automation_health.py` に §③を追加。リポの全 `guide-signal-lab-*`／`guide-news-*` が guides.html にカードとして在るかを GitHub API で**毎朝照合**し、欠落＝巻き戻しを 🟡 で Issue 化。現状 **19件すべて掲載 OK**。今朝 #015 を巻き戻した類の事故を、この番人なら翌朝検知できる（commit 790963a・automation-health.yml が実行）。
- **C＝棚卸し ✅**：
  - **rules-as-code**＝`sync_to_github.py` に **staleness ガード**を追加（上表）。「公開前 reconcile」は `publish_article.py` では強制済みだったが、**生 sync 経路に穴**が残っていた（local-drift の第2の入口）。今回その穴を塞いだ。モック単体テストで stale=ブロック／`--force`=バイパス／baseline無=fail-open を確認。※`sync_to_github.py` はローカル専用（GitHub 未追跡）＝デプロイ不要・即有効。
  - **文書スリム化**＝本ファイルを 788行 → 約80行へ圧縮。2026-06-17 以前は `SESSION_ARCHIVE.md` へ退避（SYNC_FILES 入り）。

### 午後（続き）：機能追加＋信頼性修正
- **🚨 ドル円161円・為替介入の解説記事を公開**（`guide-jpy-intervention-2026-06.html`・独立Opus監査=白・ライブHTTP200）。介入の決定=財務省/実施=日銀、当局は水準を明言しない、2026GW介入実績(4〜5兆円)を断定せず中立整理。**公開は手動trigger を打たず on:push 1本に任せレース回避**（#670 push のみ success）。
- **🚀 JP新高値ブレイク機能を追加**（オーナー要望）：`_jp_breakout_scanner.py`（新）＝流動性400から52週高値更新を抽出、**レジーム risk_on のときだけ表示**＋危険スコア(過熱/連騰/超小型/負業種)で"宝くじ"を降格。`jp_daily.py` ⑥.5 に組込・`_jp_make_dashboard.py` に🚀タブ。**private repo `jp-momentum-research` にも push 済**（cloud run #8 success・スマホ表示OK）。
- **📆 track-record に日足タブを追加**：`generate_track_record_page.py` に1d足ダッシュボード（4H/1Hと同型・記録のみ/配信なしの注記）。日足シグナルは記録のみ(--no-email)で発火済(ライブ38件)＝**メールしない方針は維持しデータだけ可視化**。`technical-alerts-1d.yml` で再生成・ライブ反映確認。
- **🔧 信頼性修正2件**：(1)`update-market-news.yml` に concurrency 追加＝同時実行レース根絶(上表・commit 14cfa77)。(2)**staleガード↔reconcile の干渉を解消**＝`publish_article.py` が reconcile 後に `.sync-cache.json` の該当 baseline を消す（朝入れた staleガードが reconcile 済ファイルを誤ブロックする副作用を除去）。
- **📊 日本株 値上がり率/値下がり率ランキングを公開サイトに実装**（オーナー要望・`hot-assets.html` 最上段・スマホ最適化2列→1列・独立Opus監査=白・ライブ反映 run #676 success 各20件）。流動性上位400で 値上がり/値下がりトップ20＋**売買代金2日分**（前日/前々日＝ストップ高/本物の大商いを判別）＋**決算🟢黒字/🔴赤字**＋業種。**自己完結（公開リポ内・キー不要）**＝静的 `jp-stock-info.json`（`make_jp_stock_info.py` がローカルのJ-Quantsから四半期更新＝赤字黒字/名前/業種）＋**`jp-rankings.yml`（東京クローズ後 16:40/17:10 JST＝朝だとcron遅延で場中更新になるため夕方に）** が `build_jp_rankings.py` で **Yahoo価格だけ**から `jp-rankings.json` を生成 → commit すると **update-market-news の on:push（`jp-rankings.json` 追加済）が hot-assets を即再描画** → `generate_market_news.build_jp_rankings_section` が最上段に描画。`jp-rankings.json`=SYNC禁忌(workflow生成)。コンプラ要点＝事実データ・売買推奨でない・「大きく動いた≠良い投資対象」注記・免責二層。

---

## ✅ 信用残ウォッチを hot-assets に実装（2026-06-24）

出来高急増ページに **信用買い残・売り残（信用残ウォッチ）** を追加・ライブ稼働。「🔴 信用買い残が多い（上場比）」「🟢 信用売り残が多い（上場比）」の2ランキング＋信用倍率＋前日比＋見方注記＋免責。
- **データ源＝JPX公式「個別銘柄信用取引残高（日々公表銘柄）」日次Excel**（mtdailyk*.xls・キー不要・無料・ToS安全）。`build_jp_margin.py`（SYNC_FILES）が index.html から最新Excelを取得→pandas/xlrd解析→`jp-margin.json`(243銘柄・SYNC禁忌)。`jp-rankings.yml` に pandas/xlrd install＋build_jp_margin.py 実行(非致命 `|| echo`)＋jp-margin.json commit を追加。`update-market-news` の on:push に `jp-margin.json` 追加＝コミットで hot-assets 即再描画。描画＝`generate_market_news.build_jp_margin_section`（jprank-* CSS流用）。
- **🔑 J-Quants調査結果＝Lightプランは `/markets/*`(信用残/株価/空売り) が全て403「プラン外」、`/fins/*`(財務)のみ**。だから株価はYahoo・信用残はJPX公式Excelで取得（信用残をJ-Quantsで取るには Standard ¥3,300/月が必要・オーナー保留）。
- **コンプラ＝独立Opus監査で🟡グレー→軽微修正→別の独立Opusが🟢白確認**。修正＝①「日々公表銘柄」定義を正確化（「信用残が基準超＝投機的」→「注意喚起のため毎日残高を公表／規制措置ではない」）②列見出しの「＝上値の重し/＝踏み上げ余地」断定を外し事実見出しに③脚注を可能性表現④極端倍率(売残僅少)は「—」＋注記。事実データ・売買推奨でない旨の免責二重。内部リンク=guide-margin-balance。
- **⚠️ ハマり＝generate_market_news.py の contents-API reconcile で `{jp_margin_html}` 差込が CRLF/LF アンカー不一致で不発**（関数・呼出は入ったが差込だけ失敗→セクション計算されるが捨てられる）。スクリプトが no-op を「成功」と誤報告したのも一因。**教訓＝contents-API の文字列置換は改行(CRLF/LF)非依存にし、PUT後に raw でなく実HEADで適用結果を必ず検証**（raw.githubusercontentは5分キャッシュで誤判定する）。`_fix_gmn_template.py` で改行非依存に差込し解決。
- 実機検証＝hot-assets にセクション/2ランキング/実データ/免責/asof 反映確認済。今後は毎夕 jp-rankings.yml が自動更新。

## ✅ 金利・クレジットのレジーム＋解説記事2本（2026-06-24）

market-health の「④ 金融環境」に **米イールドカーブ（10年−3か月）card** と **クレジットの体温（HY債）card** を追加・ライブ。＋解説記事 **クレジットスプレッド**（`guide-credit-spread.html`・💳）と **イールドカーブ・逆イールド**（`guide-yield-curve.html`・📐）を公開。
- **データ＝Yahoo chart API（無料・FRED不可のため）**：`fetch_curve_credit()`（generate_market_news.py）が ^IRX(3M)/^FVX(5Y)/^TNX(10Y)/^TYX(30Y)/HYG/IEF を取得。カーブ＝10年−3か月で順/逆イールド判定。クレジット＝**HYG÷IEF の1か月相対＝OASの代理指標**（精密なOASはFRED/有料なので代理と明記）。取得失敗時は当該カードのみ消える設計。
- **🔑 FREDはこの環境から取得不可**（fredgraph.csv が truststore有無・リトライとも全タイムアウト）。Yahoo は全系列OK。詳細は memory `reference_price_data_fetch`。
- **コンプラ＝記事2本とも独立Opus🟢白**（HY OAS水準/HY・IG区分/NY連銀10年-3か月モデル/逆イールド非断定/タイムラグ＝全検証。クレジット記事のHYG言及は「体感の手段」で推奨でない）。market-health のカードも同じ非断定表現＋代理指標明記＋免責。
- **⚠️ ハマり3点**：①`publish_article` の `--card-title` に**スマートクォート `“”` を入れると PowerShell が `"` に正規化して引数が分断**→失敗。`「」`を使う（記事HTML内の`“”`はOK）。②**相互リンクする2記事は、両方の②〜⑤を先に済ませてから `mw check`→sync**（1本目だけだとリンク先がSYNC未登録でcheck失敗）。2本目は `publish_article.py --no-reconcile` で1本目のローカル追加を保持。③FRED不可。
- 実機検証＝記事2本ライブ200＋market-health に両card・記事リンク反映を確認。market-health は毎朝夕の update-market-news で自動更新。


---

# 📦 2026-07-04 退避（SESSION_HANDOFF スリム化・サイズ予算超過のため）

## 🇯🇵 日本株：EV最速化ロードマップ＋施策1（ネットR）実装（2026-06-26）

「検証を日本株に切替・期待値を最速で上げる」依頼に対し、4独立レンズ（クオンツ/リスク執行/データ優位/競争戦略）で検討→収束。**詳細は非公開ローカル `JP_EV_ROADMAP.md`**（JP個別戦略は🔴黒＝public SYNCしない）。
- **総意**：研究はもう十分深い。EV漏れは"新エッジ探し"でなく①研究→現実(コスト未計上)②研究→行動(実行規律)③未活用の無料データ(主体別フロー)。新シグナル追加は多重比較で精度低下＝逆効果。
- **✅施策1完了＝全エッジをネットRで再計算**：`_jp_momentum_edge.py` に `cost_r(size_class)`（単一ソース・往復コスト表）→ `netR5/10/20` 列生成。`_jp_momentum_validate.py --net` でネット検証（既定グロス＝daily非破壊・既存R列不変）。**結果**＝厚いエッジ（続伸合成・厳格+0.300/KEEP∩続伸+0.248）はコスト耐性あり、**超小型・規模外・連騰過熱はnetで負に転落**。diffR(対プール差)はコスト相殺で不変＝netで効くのは「絶対meanRが0超か＝実際に儲かるか」。OOSでは攻め減衰・守り持続（コストよりOOS減衰が大リスク）。⚠️JPファイルはpublic SYNC外（private repo `jp-momentum-research` 反映は別途）。
- **✅施策2完了（2026-06-27）＝危険スコア→分数ケリーのサイジング**（`_jp_sizing_engine.py`・ローカルSYNC外）：①危険スコア倍率を手置き`{0:1.0,1:0.5}`→ネットR由来の分数ケリー`{0:1.0,1:0.37}`（20k観測のnetR10からKelly実測。score≥2はnetで負→0）。②モードbase_fをフルケリー(0.122)分数で再定義＝**オーナー判断でハーフケリー**へ（growth0.12→0.06/balanced0.08→0.04/preserve0.04→0.03、CAP_F0.16→0.08）。clean×受益 15%→7.5%（レバ1.88x→0.94x）。ハーフ＝成長率フルの約75%を変動半分で・推定エッジのブレ/OOS減衰に強い。反映は"推奨"（発注はオーナー）・可逆。
- **✅施策3完了（2026-06-27）＝赤字回避ゲートを検証段に統合**（`_jp_momentum_validate.py`・ローカルSYNC外）：観測✅→検証❌→トラッカー✅ の穴（validate）を塞ぐ。fundamental akaji（点in-time財務・直近開示赤字）を技術ゲートと直交する軸として追加。🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）。サイジング側は対応不要（ウォッチリストは黒字選別済）。
- **✅施策4完了（2026-06-27）＝投資部門別フローをレジーム判定に統合**（ローカルSYNC外）：`build_jp_investor_flow.py`(新規)がJPX無料週次Excel`stock_val_1_*.xls`から海外投資家・個人の当週ネット(買い−売り)を取得・マージ蓄積→`_jp_investor_flow.json`。`_jp_regime_cockpit.py`に4つ目の確認シグナル（外国人フロー4週累計・confirm/diverge）を追加＝**コア合議の閾値は不変・判定には未算入**（昇格は前向き検証後）。`jp_daily.py`④.3に組込。検証＝外国人+10,681億/4週+1,581億→買い越し基調・risk_on✅確認。build_jp_investor_flowは非公開JP（public build_jp_margin/rankingsとは別）。
- **✅施策5完了（2026-06-27）＝発注規律カード化**（`jp_daily.py`→`DAILY_SUMMARY.md`・ローカルSYNC外＝個別銘柄含むためpublic🔴黒）：サイジング×入口タイミングをcodeマージ→「◎今すぐ妙味(サイズ十分×入口OK)／○監視(入口待ち)／✕見送り(危険≥2)」に整理＋レジーム最上段に外国人フロー＋🛡️撤退規律ライン。**施策2のf≥0.10抽出が0件になるバグも是正**。検証＝◎33/○15出力OK。DAILY_SUMMARY/jp_dailyともSYNC外確認。
- **✅施策6完了（2026-06-27）＝続伸=risk_off条件付きトラッカー＋点火アラート**（ローカルSYNC外）：`_jp_momentum_tracker.py` に `tag_regime()`(market_regime.csv join)＋mask `m_cont_riskoff`(続伸×risk_off)＋SEED `continuation_riskoff`(promote_n80)。検証＝holdout 続伸×risk_off meanR+0.367/blowup0%（無条件版+0.023＝レジーム依存裏付け）・perm_p0.524＝OOS薄n~22で前向きN蓄積待ち。`jp_daily.py` カードに risk_off時の🔥点火窓アラート。
- 🎉 **JP_EV_ROADMAP 全6施策 完了（1ネットR/2分数ケリー/3赤字回避統合/4外国人フロー/5発注規律カード/6 risk_off点火）**。共通＝「新エッジ探しでなく既存エッジをコスト/サイズ/規律/需給確認で実トレードに変換」。詳細は非公開 `JP_EV_ROADMAP.md`。
- **残＝時間が律速**：前向きトラッカー各仮説のforward Nが貯まる→🟢昇格→人間が実装(#21の道)。index_long_bonus/外国人フロー/続伸×risk_off は決定算入への昇格を前向き検証後に判断。任意フォロー＝取引コストの実約定ログ更新(cost_r精緻化)/カードのスマホ最適化。
- ✅ **発注規律カードの自動生成をスケジュール化（2026-06-27）**：Windowsタスク **`MarketWatch_JP_Daily`**＝**平日7:00**に `python -X utf8 jp_daily.py` を自動実行（WorkingDir=作業フォルダ）。堅牢設定＝**電池でも起動**(DisallowStartIfOnBatteries=False/StopIfGoingOnBatteries=False)・**取りこぼし遅れ実行**(StartWhenAvailable)・30分上限・ユーザー権限(非管理者)。`-X utf8`でcp932絵文字クラッシュ回避。既存`MarketWatch_YT_Shorts`(夜)と同方式。スケジューラ起動・手動実行とも検証済。⚠️**アプリ非依存だがPCが起動(ログオン)している必要**（寝てて逃したら起動後に自動で遅れ実行）。出力=`DAILY_SUMMARY.md`(ローカル・個別銘柄含むためpublic🔴黒・SYNC外)。毎朝の運用＝カードを上から読む→絞って判断→自分で発注+損切り。時刻変更は `Set-ScheduledTask`/タスクスケジューラGUIで。
- ✅ **実行時刻 7:00→6:00 に変更（2026-06-27）**。
- ✅ **🥇健全性監視（沈黙の失敗の番人・2026-06-27）**：①カード冒頭に「🕖カード生成: 日時」バナー（今日でなければ自動更新停止＝開いた瞬間に分かる）＋ jp_daily が成功時に `_jp_heartbeat.txt`(今日の日付)を書く。②Windowsタスク **`MarketWatch_JP_Health`（平日8:00・電池OK・StartWhenAvailable）**が `_jp_health_check.py` を実行＝心拍≠今日なら `JP_カード未更新_要確認.txt` をOneDriveフォルダに作成（スマホで気づける／次回正常更新で自動消去・週末はスキップ）。サイトの automation-health と同思想をローカルJPにも。
- ✅ **🥈昇格アラート（2026-06-27）**：`jp_daily.py` カード上段に、前向きトラッカーで🟢昇格/⛔反証が出た仮説を「🎯要対応」表示（手でtracker見なくてよい）。未昇格の間は「🎯昇格まで N=x/y（あとz）」の進捗表示。
- 🥉 **取引ログ（推奨・新規コード不要）**：既存 `Googleフォーム→スプレッドシート→my-trades.json` 導線（`MY_TRADES_SETUP.md`）でJP実取引を記録すれば、(a)本物の前向き勝率/期待値、(b)実約定スリッページから施策1の `cost_r` を実測更新、が将来できる。スマホ入力が最も続く＝オーナーの習慣化待ち。
- ⚠️ 新スクリプト `_jp_health_check.py` もローカル/SYNC外（JP研究）。
- 全レンズ一致のアンチパターン：派手なBT数字/レバ100倍狙い（破産確率の崖）/HFT速度勝負＝やらない。**生き残って複利が1億への唯一解**。

---

## ✅ 7/6の作業まとめ（詳細は auto-memory 各ファイル）

- **研究日誌#031 公開日誤記事故→修正+日付ゲート新設**（[[project_signal_edge_research]]）：routine（UTC環境・06:1x JST実行時はまだUTC前日）が#031を7/5付けで公開→「今日の日誌が無い」ように見えた。日付4箇所（記事datePublished/公開表記・guides.htmlカード・generate_market_news履歴行）をAPI修正+ローカルreconcile+ライブ確認済。**恒久対策＝`signal_lab_verify.py`に`date_check()`**（公開日≠JST今日なら赤=公開ブロック・再監査は`SIGNAL_LAB_SKIP_DATE_CHECK=1`・単体テスト済）。**明朝06:10の#032が日付ゲート付きの初運転**。
- **⚠️autopublish重複記事問題＝発見・統合・再発防止**（[[project_content_psychology_strategy]]）：7/4キュー補充⑫⑬が6/24既存記事と主題重複のまま自動公開されていた（スラッグ語順違い/部分一致でキューの完全一致スキップをすり抜け）。**⑬単複利・⑫金利債券の2ペアとも統合済**＝旧6/24版（-interest / interest-rates-bonds）をnoindex+canonical→新版+誘導ボックス・guidesカード撤去・内部リンク付替え（ETF/credit-spread/yield-curve）・NOINDEX_SLUGS登録（sitemap除外）・全ライブ確認済。**⑭⑮⑯（ETF/注文方法/PER・PBR）は既存とスラッグ完全一致＝routineが自動スキップするので安全**。㉒税金はキュー行に差別化注記（口座・通算に限定+guide-investment-taxと相互リンク）。**再発防止＝`check_guide_draft.py`に検査7:スラッグ重複検査**（トークン集合の同一/包含でRED・82記事ペア総当たりで誤検知ゼロ確認済）＋リンターにnoindexページのカード必須免除。**明朝05:30 autodraftが⑭〜⑯を正しくスキップして⑰インフレを下書きするか＝スキップ実運転の初確認**。
- **🌍 世界手法カタログ+巨匠#5〜#7+QA+複合＝計17仮説を1日で検証**（[[project_masters_queue]]・全て事前登録→train/holdout→日付クラスタboot）：カタログ=`research/world_methods_catalog.md`。🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）。スクリプト=`_jp_bnf/_jp_ichimoku/_jp_turtle/_jp_anomaly/_jp_combo_screen.py`+各summary.json（全ローカル/SYNC外）。
- **📰 巨匠記事#4公開済**（`guide-masters-004-world.html`・12仮説を1本化）：ゲート全通過＝決定論数値照合`_verify_masters004.py`197項目一致→check_guide_draft GREEN→品質Opus公開可（軽微1件適用→再照合緑）→コンプラOpus🟢白（人物事実WebSearch裏取り済）→publish→ライブ200/カード/index履歴/sitemap確認済。
- **✅裏方2件が正常化**：automation-health=7/6から**success**（閾値緩和後初回・7/1〜7/5の連続failureが終息）／health-check=7/6 12:00 schedule**success**（6/25からの慢性失敗が終息）。openなIssueゼロ。
- **朝チェーン確認（7/6）**：autodraft 05:39コミット着地（PUSH-MAIN修正後初定時○）／jp_daily 06:17カード履歴1行追記○／signal-lab 06:29 draft031+claims○／番人の取引再開アラートなし（休眠継続=正常）。

- **7/4完了分＝SESSION_ARCHIVE.mdへ退避**（計算ツール5本公開🧮⚖️🧾🎯🏖️+常設導線／トップページ整理A+B+C+D=中段1,070→517px／サイトロゴ導入 案C+`apply_logo.py`全130ファイル／mw deploy誤検知バグ修正。要点はauto-memory側に反映済み。X用アイコン`mw-logo-512.png`は手動アップ待ち・OGP差し替え未実施）
- **自動化の精度点検（7/3未明）**：①no_plan 282件＝warn系のみ発火の**設計仕様と判明（バグでない）** ②**signal-lab-daily routineを更新＝tierフィルタ解禁**（selection.tier がclaims/研究日誌で使用可に）・手本015化・nav10・🏁N30注記 ③**indicator-result routineを厳格化**＝アグリゲーター(tradingeconomics/investing/forexfactory/fxstreet)と個人ブログは裏取りに数えない・満たなければverified=false ④寄り付きロガー欠測検知を `_jp_health_check.py` に追加（前営業日照合・祝日除外・アラートファイル） ⑤generate_market_news はstaleガード作動→reconcile PUTで反映（commit 199bfa80・.sync-cache baseline整合済）。

- **🆕 記事自動化2本を新設（7/5・オーナー依頼）**：①**基礎知識シリーズの完全無人公開**＝routine `autodraft-publish`（`trig_01GHZ2KG9H74H27ku2CWS8Up`・毎日08:40 JST=cron `40 23 * * *` UTC）が最古の未公開下書きを仕上げ→**決定論ゲート `check_guide_draft.py`**（新設・SYNC入り・固定ゲート＝noindex残り/kinsho-v1/ナビ10/TODO/売買推奨ハードNG/SVGはみ出し重なり=オラクル関数流用。GREEN/RED単体テスト済）→Opusコンプラ+品質白（🟡軽微=Opus修正→再ゲート→独立Opus白）→publish_article→PUSH-MAIN→HTTP200。ダメならREVIEW.mdに🚩。手順書=`drafts/AUTOPUBLISH_GUIDE.md`（SYNC入り）。②**投資本新刊ウォッチ**＝routine `book-watch-weekly`（`trig_01FN4sPxjKgGR8FFL1ezyDSS`・毎週土曜11:00 JST=cron `0 2 * * 6` UTC）＝WebSearchで直近30日の新刊1〜3冊→2ソース照合→`guide-new-books.html` に中立紹介を積み上げ（最大40冊・アフィリンクなし・評価/推薦しない・初回はページ新規作成+guides.htmlカード）。手順書=`drafts/BOOKWATCH_GUIDE.md`（SYNC入り）。**guide-new-books.html はSYNC禁忌登録済**（CLAUDE.md+check_site_consistency）。キュー⑰〜㉔も同日補充（インフレ/経済指標/日経TOPIX/為替リスク/配当/税金/投資詐欺/ローソク足）＝残13本。**→同日E2E実証完了**：新刊ウォッチ=初回公開ライブ200✅／autopublish=guide-bonds-interest-rates（キュー⑫金利債券）を決定論緑→Opus白→公開ライブ200✅。**副収穫＝autodraft-articleが7/4-7/5にpushレース負けで2日無音だったのを発見→プロンプトにPUSH-MAIN規約を移植修正（RemoteTrigger update成功・7KB制限内）**。⚠️残課題=このレース型の沈黙はautomation-healthの鮮度監視をすり抜けた（REVIEW.md/draft-*がsignal-labの書込みで新鮮に見える）＝autodraft専用の鮮度チェック（draft-signal-lab-*除外）は未実装・次回検討。明朝の定時運転確認=05:30 autodraft(⑬単複利の下書き)→08:40 autopublish(公開)。
- **🆕 番人EA「MW_Guardian」v1作成（7/5・オーナー依頼＝ローカル専用/SYNC外）**：`mt4/MW_Guardian.mq4`＋導入手順`mt4/MW_GUARDIAN_SETUP.md`。監視型（発注ブロックなし=オーナー要望で5分足の速度優先）＝約定3秒検知→R5仮SL自動装着(H1 ATR×1.5)/2%(相関合算)/重ね張り/指標接近(economic-events.json WebRequest)/損切りずらし/建値+1R通知/決済CSV記録→Alert+スマホPush。デモ/本番同一。強制クローズは意図的に未実装。**→同日夜に導入完了（デモ口座GOLD_USD H4チャート・ニコニコ☺確認・カレンダー取得OK「次=中国CPI 7/9」・スマホPushテスト着信確認済み）**。1週間デモ運転→問題なければ本番口座へ同手順で移行。旧ProCon-Max EAは置き換えで停止（検証済み「資産増えず」のため問題なし）。仕様メモ=「CPI」文字列マッチのため中国CPIも警告対象（mw disciplineと同基準・絞る場合は EventNameMatch を1行調整）。
- **🆕 規律チェック拡張＝R6相関合算リスク+スリッページ実測（7/5・アドバイス採用）**：`_trade_discipline_check.py`（SYNC外）に **R6=同テーマ×同方向の同時保有クラスタを横断検出→リスク額合算で2%判定**（テーマ=株指数(JP株込)/貴金属(金銀)/原油/BTC/円FX/クロスFX。classify_symbolに銀追加）＋**SLP=予定価格vs実約定のスリッページ実測**（--netコスト較正用）。`import_my_trades.py` はフォーム任意3欄（**口座残高（円）/リスク額（円）/予定価格**・部分一致認識・旧回答は空欄互換）を `account_balance`/`risk_jpy`/`planned_price` として取込。手順は `MY_TRADES_SETUP.md` 1-3 に追記済＝**オーナーがフォームに質問3つ足せば次の取引から自動判定開始**。⚠️前向き検証(7/3事前登録)の遵守/逸脱タグは登録時5ルールに固定＝R6は登録外・参考（プロトコル保護）。実データ試走で**旧R3に映らなかった金の重ね張り2ポジ（GOLD_USD_28375278/280）を新検出**。単体テスト全緑。**→同日夕: 取引記録フォームの接続が完了（初接続＝今まで23件は手動転記だった）**：オーナーがフォーム作成（14項目・「取引種類」表記はコード側で両対応 commit 565212a）→CSV公開→Secret `MY_TRADES_CSV_URL` をAPI登録（PyNaCl暗号化）→E2Eテスト＝TESTレコードが新3欄付きでmy-trades.jsonに着地確認→CSV行+GitHub json両方からTEST削除済（bba2130・23件に復帰＝番人誤検知なし）。**決済の記録は「送信済み回答の編集」で追記する運用**（設定「回答の編集を許可」ON推奨）。
- **🆕 メールノイズ根絶+セキュリティ点検（7/5夜・オーナー依頼）**：Gmail実査14日=約55通の内訳①pages build失敗=無害ノイズ（高頻度コミットでビルド追い越し・オーナーにGmailフィルタ案内済）②Health Check毎日失敗（6/25〜）＝**index「最終更新」regex乖離が慢性原因→check_site_health.py修正済（タグ許容形・ライブ検証済）**③automation-health毎日発火＝cron遅延誤検知→**閾値緩和（1H 3→5h/政治3→4h・41995e7）**。実害1件=7/2ニュースカード消失（7/3から検知されていた）→guides.htmlへ復旧済（dbdc80d）。セキュリティ=リポにトークン混入なし・SecretScanning+PushProtection有効・PAT はclassic repo+workflow 期限8/31（**次回更新時にfine-grained移行推奨**）・オーナーTODO=GitHub 2FA確認/Gemini予算アラート/Gmailフィルタ。**→同夜 PAT を fine-grained へ切替完了**（marketwatch-ai 限定・Contents/Workflows/Actions/Secrets/Issues=RW・Pages=RO・期限1年・全権限の実測テスト通過・旧classicトークンはオーナーが削除）。
- **⚠️ 事故と再発防止（7/5夜）＝sync_to_github.py スタブ上書き**：GitHub側のsync_to_github.pyは**publish_articleクラウド用の616Bスタブ（本物ではない・意図的設計）**。Claudeがreconcile中に誤ってローカル本物（35KB・SYNC_FILES 217件+staleガード）へ上書き→**OneDriveバージョン履歴で復元済**。再発防止=check_site_consistencyに**スタブ検知ガード**（<20KB or staleガード無しで即エラー・c248148）。教訓=**sync_to_github.py/mw.py等ローカル専用ツールは絶対にリモートから取り込まない**。autopublish公開記事はローカルへreconcile+SYNC_FILES登録が必要（bonds登録済・217件）。
- **🆕 昇格エッジ限定メール（7/5・オーナー要望）**：`generate_technical_alerts.py` に昇格ゲート新設＝**signal-lab-tracker.json の status=promoted 仮説にマッチしたシグナルだけメール送信**（現時点=index_long_live「指数×ロング」1本のみ）。他は従来どおり signals-log 記録＋クールダウン更新＝前向き検証は全量継続→**今後の研究で昇格すれば自動的に配信対象へ**（トラッカー連動・コード変更不要）。照合は固定オラクル `signal_lab_verify.match` を import（二重実装なし）。tracker読込/照合失敗は fail-open＝従来全送信（checkout欠落で沈黙しない）。キルスイッチ=環境変数 `EMAIL_PROMOTED_ONLY=0`。判定は `log_entry["promoted_gate"]` に記録。単体テスト7ケース緑。旧 #21 email_silent 例外は維持（昇格ゲートと整合）。

---

## ✅ 7/7朝の無人運転確認（2026-07-08退避・原文はSESSION_HANDOFF 7/7版）

- **autodraft**: ⑭⑮⑯を正しくスキップし⑰インフレ（draft-inflation-real-return.html）を下書き✅＝スラッグ重複ゲート実戦初勝利。着地09:11 JST（cron遅延）→08:40のautopublishは「対象なし」の正常空振り。
- **signal-lab #032**: 日付ゲート初運転を通過し7/7付けで自動公開✅。公開表記に「（下書き中）」残骸→ライブ修正済（commit afb35376）＋`signal_lab_verify.py` date_check に残骸検査を追加（sync済）。

---

## 📦 DOCTRINE §3 スタブ化退避（2026-07-08・原文の行）

| ラリーW 4仮説（ボラブレイク/ウップス/月替わり） | 全て両期間マイナス（曜日効果のみ微小プラスで不採用） | [src: guide-masters-002-trend.html] |
| セリング・クライマックスSC1-SC3 | 全6行非有意（SC3はn=30/15で判定不能寄り） | [src: _jp_climax_summary.json] |
| 及川外形3仮説 | H-O1揃い=不支持・H-O3押し目=両期間マイナス。**H-O2欧州時間は棄却でなく保留**（tf間矛盾・N小） | [src: research/oikawa_fxism_methods.md] |
| 金ショート全フィルタ / 金IBS×RSI / 金季節性 | ショート=期待値なし・IBS=holdout消失・季節性=方法論棄却 | (memory: project_gold_backtest.md) |

---

## 📦 SESSION_HANDOFF 7/7セクション退避（2026-07-08）

## 🧬 7/7 進化ループ構築（オーナー依頼「投資スペシャリストとして日々自律進化するシステム」）

- **進化ループ6段**＝①INTAKE(idea-scout-weekly) ②QUEUE(事前登録) ③VALIDATE(既存エンジン) ④CONSOLIDATE(DOCTRINE)
  ⑤APPLY(昇格メール/朝カード/discipline/相談) ⑥REFLECT(mw evolve/月次監査)。**単一ソース＝`research/DOCTRINE.md` 冒頭**。
- **新設（ローカル専用・SYNC外）**: `research/DOCTRINE.md`（検証済み知識台帳・エビデンス2軸格付け・全数値出典付き）／
  `research/hypothesis_queue.md`（事前登録キュー Q1〜Q10・登録簿SHA256で改竄検出）／`_doctrine_check.py`
  （番人=アンカー21件突合+登録簿+サイズ予算+§1構造検査。**固定オラクル扱い**）／`mw evolve`（決定論ダイジェスト・トークン0）。
- **新設（クラウド）**: routine `idea-scout-weekly`（`trig_01DtET4sXeLYkRbyX7jKzpYb`・毎週日曜14:00 JST=cron `0 5 * * 0`）＝
  WebSearchで検証可能な新手法を最大3件→`drafts/idea-inbox.md`へ**追記のみ**（SYNC禁忌登録済・automation-health監視行追加済）。
  重複回避=`drafts/idea-tested-slugs.txt`（SYNC入り・手法名のみ）。在庫ゲート=未消化10件でスキップ。
- **品質保証**: 棚卸し5エージェント→DOCTRINE起草→敵対的検証5+設計クリティーク3（自動化事故/トークン/科学的厳密性）→
  指摘20件を全て反映（数値転記ミス0件・出典タグずれと文脈落ちを修正）。SYNC_FORBIDDENに「_プレフィックス=ローカル専用」規約を追加（REDテスト済）。
- **運用**: セッション冒頭は `mw evolve` だけ（DOCTRINE全文Readしない＝読み方プロトコルがDOCTRINE冒頭に）。
  検証完了→DOCTRINE更新→`_doctrine_check.py`緑が儀式。公開翻訳規則（✅/合格を記事に書かない）はDOCTRINE冒頭。
- **⚠️訂正**: mw.py は **SYNC対象**（GitHubに存在。従来メモの「未追跡」は誤り）。cmd_evolve にクラウド実行ガード実装済み。
- **未実装バックログ（次回以降・優先度順）**: (a) publish_article.py に check_guide_draft のハードNG検査を共通化（手動公開レーンの
  コンプラ穴＝rigor監査のcritical） (b) アンカーの name-key参照（rows.4→rows[hyp=TT3]） (c) 鮮度検査のcontent-hash化
  (d) §1b新規エントリの3点アンカー必須規則 (e) idea-inbox削除行のdiff検査 (f) CLAUDE.md 32KB超のトリム。

## 🐢 7/7 TT3前向き検証を事前登録・稼働（オーナー承認「推奨通り」）

- **新設 `_jp_turtle_tracker.py`（ローカル/SYNC外・`_`で自動ブロック）**＝TT3専用の前向きトラッカー。
  発火ルール（liquid×20日高値ブレイク×MA50>MA200）とfwd60・日付クラスタboot(B3000/seed42)を
  **`_jp_turtle_screen.py`から1バイト変えず流用**（参考train diff+0.67%p0.003・holdout+1.39%p0.000が
  screen値と点推定完全一致＝忠実さ確認）。状態=`_jp_turtle_tracker.json`。
- **事前登録（2026-07-07ロック・以後不変）**: 登録日以降に発火しfwd60解決した観測のみ計上。
  昇格=前向きN≥300 かつ diff60の95%CI下限>0 かつ blowup≤対照（**チェックポイント検定**=Nが300倍数越え時のみ判定＝逐次覗きのα膨張抑制）。反証=CI上限<0。**昇格しても旗立てのみ＝発注/配信に触れない**。
- **現況 N=0/300**＝レイク末(7/1)＜登録日(7/7)＋fwd60は60営業日後に解決＝正常。**初判定は約3か月後**
  （TT3は1日約90銘柄発火＝解決さえ進めばN300は数営業日ぶんで到達）。R枠でなくfwd60専用枠＝検証時の指標に忠実。
- キューQ7を💬→📊前向き観察に更新。DOCTRINE §1b/§5＋アンカー2件追加（計23件突合）。**番人修正**＝
  登録簿ハッシュから「状態/履歴/補遺/備考」を除外（状態遷移は許し、合格基準/ルール/検証設計を凍結）。
- **次回チェック**=セッションでたまに `python _jp_turtle_tracker.py`（レイク要・約1分）。クラウドroutine不可
  （レイクはローカルのみ）＝月1回ペースで十分（fwd60は月次でしか意味的に動かない）。

## 🌙 7/7夜 進化ループ初の自動検証サイクル（Q1 ダーバス・ボックス）

- **③VALIDATE→④CONSOLIDATE を初めて実走**（キューの次候補Q1を検証・`_jp_darvas_screen.py`ローカル/SYNC外）。
  結果＝🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
- **番人の衛生改善**＝アンカーJSONを `research/_doctrine_anchors.json` に外出し（DOCTRINE 24.4→21.4KB・
  機械データと人間台帳を分離）。SESSION_HANDOFF 33.6→21KBに減量（7/6分をARCHIVEへ退避）。25アンカー突合・warning0。
- **Q2 ワインスタイン ステージ2も検証**（`_jp_weinstein_screen.py`）：🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
- **次候補=Q3 酒田五法**（客観化可能な三空/赤三兵等）＝パターン系第1弾。以降 Q4グランビル/Q5デュアルモメンタム/Q6ズールー。


---


# 📦 2026-07-11 退避（7/9完了2節）

## 🩺 7/9夜 automation-health「3日連続失敗」の正体＝カード巻き戻し1件+可視化バグ2件（オーナーのメール通知から）

- **オーナー質問「ワークフロー失敗メールは問題か」→答え=本物の異常が3日間見えていなかった**。exit1=検知の仕様だが、通知先が腐っていた。
- **実異常（修復済み）**: `guide-news-2026-07-06-hormuz-oil-glut.html` のguides.htmlカード欠落。カード復元→push→**ライブ確認済・§③=58/58掲載✅**。⑱記事ファイルもローカルへreconcile取り込み。**※当初「巻き戻し疑い」と記録したが誤り＝真因は⓪-I参照（7/6エスカレ後の再公開手順が3日間未実施・並行セッションがgit履歴で確定）**。
- **可視化バグ①（修正済み）**: `mw issues` のGitHub API labels=カンマ区切りは**AND条件**→`bug,automation-health`のIssue #2が3週間不可視だった。ラベルごとOR取得に修正（mw.py・commit 56346eb）→**埋もれIssue #1(6/2)/#2(6/15)を発見**。
- **可視化バグ②（棚卸し済み）**: 見張り番は「Open or update」方式でIssue #2に17回コメント追記し続けていた＝open Issueが放置されると新規通知が立たない。**#1/#2とも解決コメント付きでクローズ**→次回異常は新Issueが立つ=通知復活。
- **明日7/10 13:30頃の定時運転=全緑のはず**（§③修復済・§④の80abc63検知は26h窓から自然消滅）。失敗メールが来たら新Issueを見る。
- 並行セッション（⓪-Gチップ）が実装した**検査④=ゲート編集検知は初回のローカル実行から機能**（今朝の違反commitを正しく検知）。


## 🗡 7/9 Q13深押しナイフ防御ゲート＝H1採用・🔪列実装＋寄り付きロガー自己修復化（今日のメイン）

**①朝の確認3点＝全✅**：
- **⓪-A autopublish修正後初の定時運転＝✅公開成功**：⑱economic-indicators-basics 08:40公開（全ゲート通過・REVIEW.md記録あり=沈黙禁止化が機能・ライブ200確認済）。#034研究日誌・⑲下書き（日経vsTOPIX）も正常。**7/8の二重欠陥修正は本番で実証＝クローズ**。
- **⓪-B 朝の自動化3日目**＝レイク/スクリーナーCSV/jp_dailyカード全✅。
- **🚨寄り付きロガー7/8欠測を検知→復旧＋根治**：7/8はPC電源断→17:22遅延起動→PT30M kill（jp_dailyと同じ「フェッチループに壁時計上限なし」）。7/9分はwake時のStartWhenAvailableキャッチアップが12:49完走＝設計どおり。**修正**=`jp_open_logger.py`に①FETCH_BUDGET_SEC=720（超過=偏った部分プールを書かず中断）②`--date`バックフィル③DAILY_SUMMARYタグの日次スナップショット(`_jp_openlog_tags.json`)④直前営業日欠測の自動バックフィル（自己修復）＋タスクPT30M→**PT45M**。7/8分は復元済み（40行・ds_tag='?'＝タグのみ復元不可・値上り/値下りプールは正確）。番人4項目✅復帰。
**②⓪-E アレンジ枠＝オーナー選択B「深押しナイフ防御ゲート」→Q13事前登録→検証→採用まで完走**：
- **Q13登録**（数式ロックを凍結行に直書き・SHA256登録済）: H1=G4新規突入(dev=C/MA200−1が−20%下抜け)→blowup60が同日対照より高い／H2=三空叩き込み完成→低い（例外条項）。主要=blowup60率の同日対照差・円環ブロックboot L=70・BH-FDR分母2。**⚠️出目既見を登録文に明示**（Q3/Q4の参考blowupの正式検定＝完全ブラインドでない→防御用途限定）。
- **結果（`_jp_knife_gate_screen.py`）**: **H1✅両期間合格**=同日blowup60差 train+13.07pp(q0.001)/holdout+17.02pp(q0.000)・fwd60同日diffも負(-2.01%/-4.41%)＝「G4乖離逆張り」の完全な裏返し（拾うな避けよ）。**H2❌方向逆転**=プール-5.7ppだが同日+7.85pp/+15.86pp＝三空の「守り」はパニック底日のタイミング運（新標準がまた地合い混入を暴いた・TT3の逆パターン）。
- **結晶化+適用**: DOCTRINE §2🔪新設・anchors45件（+4）・queue履歴更新・slugs2本追記。**`mw screen`に🔪ナイフ列を実装**（G4突入から60営業日以内=検証した危険窓そのまま・212/1683銘柄・注記に「買い回避の防御フラグ」明記）。
- 残: アレンジ候補A（資産クラス版デュアルモメンタム・記事#6有力）/C（=Q11）/D（複合）は未着手のままキュー外。

<!-- 7/8 全3節（Fable5方法論監査=TT3格下げ・autopublish二重欠陥根治+⑰公開・Q3酒田五法❌）は 2026-07-10 に SESSION_ARCHIVE.md へ退避。要点=auto-memory [[project_evolution_loop]]/[[project_masters_queue]]/[[project_jp_screener]]。TT3格下げの帰結（§1b・§0-4）はDOCTRINE反映済。残課題Q12は下記⓪-Dに継続。 -->


# 📦 2026-07-11 退避（7/9 news-ticker新設節）

## ⚡ 7/9夜 最新ニュース・ライブフィード新設（オーナー要望「夕方でも昨日のニュース」への対策・毎時更新・AI不使用・コスト0）

- **診断**: TOP3は48h窓×半減期36hの「インパクト優先」設計＝仕様どおり昨日の大ニュースが残留＋日本語フレッシュ記事のプールが薄い＋更新1日3回。
- **新設（既存TOP3/カード関連ニュースはそのまま）**:
  ①`build_news_ticker.py`＝日本語RSS/Google News 9本（ロイター/Bloomberg/日経/時事/株探/みんかぶ/NHK/Yahoo!/東洋経済）→時刻降順・類似dedup・ソース上限6・最新24件→`news-ticker.json`。センチメント絵文字はキーワード判定（generate側と同語彙の複製）。取得<5件なら既存JSON保持（フェイルセーフ）。日本語3文字未満の見出しは除外（銘柄ページのゴミ対策）。
  ②`news-ticker.yml`＝毎時:37・news-ticker.jsonのみcommit・concurrency有・update-market-newsのon:pushには**非**該当（連鎖起動なし）。
  ③index.htmlに「⚡最新マーケットニュース」枠＝`build_news_ticker_section()`（generate_market_news.py・非f-string関数）。**JSが閲覧時にJSONをfetch**（cache-buster付き・DOM APIでXSS安全・◯分前表示・8件+さらに表示・免責一文）＝HTML再生成なしで常に最新。
  ④ガード: news-ticker.json=SYNC_FORBIDDEN登録・automation-healthのWORKFLOW_CHECKSに5h/warnで登録・CLAUDE.md反映。
  ⑤**同日夜・オーナー要望で市場タグ追加（AI解説なし・AI呼び出しゼロは維持）**: `classify()`=キーワード照合で c=stocks/fx/commodity/crypto/macro/biz を付与→ティッカー枠に**バッジ+絞り込みボタン**（すべて/📈株式/💱為替/🛢商品/🪙暗号/🏛マクロ/📰経済）＋**4マーケットカードの関連ニュース下に該当市場の最新見出し3件**（`.mw-ticker-mini` data-mwcat・同じJSON・見出しのみ）。旧JSON（cなし）はbiz扱いで後方互換。
- **⚠️運用の学び=reconcile手順**: sync時に`generate_market_news.py`と`check_site_consistency.py`がstaleガード🚫→原因はクラウド公開（news-daily-auto 17:40等）がGitHub側で両ファイルを更新していたため。**リモートdiff確認→リモート版に自分の編集を乗せ直し→意図的`--force`**で解決（未変更ファイルはキャッシュskipなのでforceの影響は変更分のみ）。
- **🚩要オーナー認知**: 今朝の autopublish routine が `check_site_consistency.py` のクラウドスタブ分岐を**独自実装で書き換えてcommit**していた（7/8ローカル実装の`_IS_LOCAL`→routine版`_is_cloud_stub`）。動作は等価でクラウド実証済みのためリモート版を正として採用したが、**「ゲート/リンターをroutineが編集して通過」は自己承認と同型のリスク**＝AUTOPUBLISH_GUIDEに「リンター編集禁止・エスカレ」明文化の検討を⓪-Gに積んだ。

<!-- 7/9 2節（automation-health可視化バグ2件修理・Q13ナイフゲートH1採用+ロガー自己修復）は 2026-07-11 に SESSION_ARCHIVE.md へ退避。要点=auto-memory [[project_masters_queue]]/[[project_jp_open_edge]]/[[project_news_lane_escalation]]・DOCTRINE §2🔪。 -->

---

# 2026-07-15 退避（7/11節）

## 🥇 7/11 Q8金ラボ第2R完了＋シグナルメールMT4幅併記

**①シグナルメールのMT4価格ズレ対策（オーナー要望）**: 絶対価格はYahoo基準＝MT4(BigBoss)と構造的にズレる（金/指数=先物vs現物CFD・FX=feed差＋スプレッド）→**SL/TP「幅」併記＋「MT4は現在値から同幅で設定」注記**を実装（`generate_technical_alerts.py`の`_fmt_distance`・FXはpips換算・全銘柄グループ表示テスト済）。**エンジン/signals-log記録は不変＝前向き検証の連続性維持**。commit b4f8de9・次の定時運転(technical-alerts 4hごと)から反映。実メール初確認は月曜（土曜=FX休場・BTC発火なら週末可）。**同日夜=週末閉場ガード追加（オーナー指示・下のルール表7/11行参照）**: 既存の鮮度ガード(12h)を金曜クローズ直後〜土曜夕方の発火がすり抜けていた（7/11 15:32のEURAUD等）→エンジンで非BTCの週末発火を停止＋track-record/週次/月次の勝率集計から週末発火を除外（全体勝率41.6%→42.8%に適正化・ページに透明性注記・signal-lab固定オラクルは不変）。**同日夜=セッションオープン仮説の探索スキャン**（`_session_open_edge.py`・ローカル/SYNC外・オーナー仮説「オープン直後1-2hは勝ちやすい?」）: 直接形は不支持（東京9-11時/NY22:30-0:30≒ベースライン42%・ロンドン16-17時は60%+0.40RだがN=10=判定不能）。**裏面が本命=1時JST(NYランチ)がN=97・勝率30.9%・EV-0.278Rで両TF一致×全6週マイナス＝「閑散時間の新規は負けやすい」**。採用するなら事前登録→前向き（探索的・多重比較6窓・期間7週のみ）→**オーナー決定「明らかに効率が悪いなら外す・しっかり検証してから」→同日Q16として事前登録＝📊アーム済み**（`_session_lull_tracker.py`・窓=NYランチ12:00-12:59 ET=DST頑健・主要指標=EV_R差1本・チェックポイント=前向き窓内N≥100≒9月上旬・CI上限<0で「外す」採用=メールゲート+手動回避・遡及監査はBonferroni×24で棄却不能=採否は前向きのみ・mw evolveに📡行）。queueはQ14/Q15をアーカイブ退避=8.9KBに回復。

**③Q11ズールー前向きトラッカー=📊アーム完了（fins月次自動更新も整備）**: **(a)** `_jp_fins_monthly.py`＝毎月1〜3日05:50タスク`MarketWatch_JQ_Fins`(PT2H)で全3717銘柄の財務キャッシュを再取得（実測1.5s/銘柄≈93分・バジェット6600s・mtime再開・完走時のみ`_jq_fins_cache_meta.json`にrefreshed_at記録）。**(b)** `_jp_zulu_tracker.py`＝Q6シグナルをzulu_flags importで1バイト不変流用・**参照再現がsummaryと完全一致**・**凍結ガード=fins refreshed_at≥formation**（PITで更新遅延は無害・凍結メンバーはstate固定）・チェックポイント=formation12の倍数・合格=formation≥12∧N≥500∧CI下限>0。**(c)** 番人=`_jp_health_check.py`にcheck_fins新設（毎月5日までに完走なければアラートtxt）・`mw evolve`アジェンダにQ11行。**初formation=7/31→8/1タスクが自動凍結**・初判定≒2027年夏。**初回フル取得=✅同日完走（3716/3717・1件timeout除外・meta refreshed_at=2026-07-11）＝fetch→バジェット中断→mtime再開→meta→トラッカー起動の全経路を3回の実行で実証済み**。

**④Q14防御カタログ第1弾（成長レバー会議②・6仮説を1バッチ事前登録→同日検証）**: 🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）

**⑤Q15資産クラスDM=❌不合格（アレンジ枠A・GEM円換算・正直な結果）**: train Sharpe0.391<IEF単独0.619／holdout1.330<金単独1.450＝**切替は単一資産を超えない**。対株式DDは半減(-35%vs-60%)＝守りの部分効果のみ・記事#6素材（「原典どおりでも円建てでは単一資産に勝てなかった」は教育価値あり）。`_dm_asset_class_screen.py`・DOCTRINE §3。

**⑥実行系レッドチーム監査=🔴3/🟡12/🔵4の19件発見（Fableサブエージェント・研究系7/8監査の実行系版）**: 🔴①EAのR2警告は建玉時のみ=持ち越し盲目 ②仮SL装着失敗が完全沈黙+無限リトライ ③保有中のSL削除が全系で無検知＝最大の抜け道。**数学(SL/TP・pips換算)は誤りなし**。Python側4件は同日修正済（#9信頼度の指数ロング+1がショートに混入するバグ=多数決方向に統一・メール幅併記の鮮度ガード/転記禁止/方向注記=commit f2cc7e3）。**EA側8件は宿題⑤と同時修正→コンパイル→デモの段取り**。全文=`research/execution_audit_2026-07-11.md`（対応ログを単一の真実に）。

**⑦軽量2本**: `_goal_math.py`=1億への算数（必要資本=1億÷CAGR・到達年数・ルーイン近似・例:500万+月20万でCAGR15%なら24.6年＝資本供給側の重要性が一目）／mw evolveに**系KPI**（前向きトラッカー2本表示+仮説生存率50%=6/12）。成長レバー台帳=`research/growth_levers_2026-07-11.md`（残: ①規律実弾化・②b国外OOS・④promise audit・⑤プレイブック）。

**②Q8金ラボ第2R=✅完了（🔓holdout解錠2026-07-11・この1回限り・再解錠禁止）**: 第1R有望2本のparamsが未記録→**valid数値の記録一致で特定**（volfilter=デフォルト0.681≒記録0.68／vol_scaled=tv0.10で0.626完全一致・照合5回・成績での選び直しなし）→合否基準を解錠前宣言(Sharpe≥0.6∧PF≥1.25)→**2本とも合格**: ①複合トレンド×低ボラ`{}`=Sharpe0.63/PF1.93(コスト2x=0.599ボーダー) ②多数決モメンタム×ボラ目標10%=Sharpe1.023/PF6.06(コスト2x頑健・valid→holdout改善)。ただし生SharpeはBH(1.114)未満＝**ラボ合格3本すべて「価値は防御」＝DOCTRINE §0-1を金でも再確認**。台帳`research/gold_backtest/RESULTS.md`新設（第1R教訓の是正）・DOCTRINE §2改稿・anchors50件・完了Q8/Q9/Q12をqueue_archiveへ退避・**DOCTRINE/queue/HANDOFF全て予算内warning 0**。金ラボは新素材が出るまで休眠。



---

# 📦 2026-07-19 退避分（HANDOFFスリム化）

## 🛠️ 7/16 JP朝タスク全滅→根治（Modern Standby起因・コードのバグではない）

**事象**: 7/16朝、ローカル4タスク（JQ_Lake 5:30/JQ_Screen 5:45/JP_Daily 6:00/JP_Health 8:00）が全滅＝DAILY_SUMMARY.mdが7/15のまま。**原因**=PCがModern Standbyで定刻に走れず→7:20復帰で3本同時起動→直後に再スリープ→壁時計換算の実行上限45分を超過し次の復帰(12:01)で0x41306強制終了。**番人JP_Health自身も同型で死亡**（12:01の短い復帰で起動→再スリープ→5分上限）＝アラートtxtが出ず沈黙。GitHub Actions側（update-market-news/autopublish/signal-lab 041）は全て正常。
**復旧✅**: 4本を順に手動再実行（レイク7/15分補充→スクリーナー→カード7/16 20:44生成→ヘルス5項目✅・全exit 0）。
**恒久対策✅（Set-ScheduledTaskで設定変更のみ・bat/py無変更）**: ①4タスクの実行上限を45m/30m/5m→**PT8H**（スリープ中プロセスは休止→復帰後に完走できる。0x41306はS系コードで「失敗時再起動」の対象外＝上限延長が本命）②失敗時10分間隔×3回再起動（本物の失敗=ネット断等向けの保険）③**番人を平日8:00+12:30の2回に増発**（朝の1回が死んでも昼に検知）。次回トリガー7/17で平常運転を確認。


## 📰 7/15 記事#6公開（Q15素材消化）＋autopublish 5記事のローカルreconcile＋⚠️日付事故（修正済）

**①巨匠記事#6=✅公開済み（2026-07-15）**: `guide-masters-006-dual-momentum.html`（Q15資産クラスDM=GEM原典回帰の正直な❌＋対株式DD半減）。ゲート3本=数値36項目を`_dm_asset_class_summary.json`と機械突合（scratchpadの使い捨てスクリプト・金trainDDの丸め-30.1→-30.0%を1件修正）→SVG3枚/ナビ10/kinsho-v1×3をブラウザJS検証→**Opusコンプラ監査🟢白（修正なし）**→`mw publish`→`mw deploy --trigger`（sync232成功・workflow 204・ライブ200・カード掲載確認）。カテゴリ=巨匠の教え検証。**公開翻訳規則遵守**（金の強さは歴史的観察と明記・将来非保証・直近の選択資産は非掲載）。

**⚠️同日=公開日付事故（#031と同型の新変種・即日修正済）**: セッションが7/12(日)朝に開始→中断→7/15(水)夜に再開されたが、**冒頭で取ったGet-Date(7/12)を再開後も信じて7/12付けで公開**（記事datePublished/カード/更新履歴の3ヶ所）。GitHubのworkflowタイムスタンプとautopublish記事が「3日分余分」な違和感から発覚→サーバー時刻突合で確定→3ヶ所とも7/15へ修正・再デプロイ済み。**教訓=①日付を書く直前に必ずGet-Dateを取り直す（セッション冒頭の値を使い回さない）②harness注入のcurrentDateとローカル時計の不一致は中断・再開のサイン**。**🔴オーナー提案**: `publish_article.py` に signal-lab同様の日付ゲート（記事の公開日≠今日JSTなら停止・`--allow-backdate`で免除）を追加したい＝ゲート4本は人間専任のためオーナー承認/実施待ち。

**③Q18価格アノマリー2本=❌同日検証完了（idea-scout転記→即検証の初サイクル）**: `_jp_q18_price_anomalies_screen.py`＝P1高MAX月次(Bali MAXロッタリー)=train -0.56%ns→**holdout +0.81%方向反転**（2025+上げ相場で高MAX優位=オニール系と同型のレジーム依存・⚡H5爆騰フラグとの重複8.6-11.1%=別物）／P2週次ルーザー(Jegadeesh)=**+0.08/-0.03%≒完全ヌル**（古典逆張りは週次粒度で消滅）。実装前に補遺でL単位換算を明記（月次L=2・週次L=3）＝出目未見のまま数式確定の手順を維持。DOCTRINE §3結晶化+anchors 60件・Q18はqueue_archiveへ退避(registry archived)・slugs=tested更新。**⚠️DOCTRINE 24.2KB=warning 1（+0.2KB超過）＝次のdeclutterで§3スタブ化（Q17完了後は15行超え）**。**キュー残=Q10・Q17（会計アノマリー2本=次candidate）・アレンジD**。

**②publish時のmw checkでリンク切れ5件検出→reconcile完了**: autopublish公開済みでローカル未取込の5記事（nikkei-vs-topix⑲7/10/currency-risk⑳7/11/dividend-basics/investment-scams 7/14/stock-tax-basics=7/12〜14分）をGitHub mainから取り込み＋SYNC_FILES登録（⑱と同じ定石）。**autopublishが動くたびローカルに孤児リンクが溜まる構造**＝カード付きguides.htmlはreconcileで来るが記事本体が来ない。頻発するようならreconcile自動化を検討。

<!-- 7/11の詳細節（Q8金ラボ2R=合格2本とも防御価値で休眠／シグナルメールMT4幅併記+週末閉場ガード／Q16 NYランチ回避アーム／Q11ズールー前向きアーム+fins月次タスク／Q14防御カタログ🛡4/6=適用済／Q15資産クラスDM❌／実行系レッドチーム監査19件=EA側8件が宿題⑤／_goal_math+growth_levers台帳）は 2026-07-15 に SESSION_ARCHIVE.md へ退避。要点はauto-memory各ファイルとDOCTRINE/queue_archiveに反映済み。 -->


## 🧹 7/10 declutter＋Q12再監査

**①declutter＝3文書すべて予算内に復帰**: HANDOFF 38→28.5KB（7/8全節＋7/7スクリーナー節をARCHIVE退避）／DOCTRINE 25.6→**24.0KB=warning0**（§3棄却表を統合圧縮＝anchor45件維持）／CLAUDE 34.5→32.0KB（SYNC禁忌節の重複圧縮・全ファイル名保持）。CLAUDE/HANDOFF/ARCHIVEはsync済。DOCTRINE/queueはローカル専用＝sync対象外。

**②Q12 グレアム/バフェット p値再監査＝✅完了（DOCTRINE §2/§3/§6注記済・`_jp_q12_audit.py`／`_jp_q12_summary.json`）**: 7/8監査 発見4（月次formation×fwd12M=12倍重なり→SE過小の疑い）を、各主張で **旧p(iid cluster)／新p(block boot L=13)／同日クロスセクション対照** で再計算（監査＝新合否なし）。
- 🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）

<!-- 7/9夜 news-ticker新設の詳細節は 2026-07-11 に SESSION_ARCHIVE.md へ退避（7/11朝に定時運転確認済＝運用安定）。仕様=CLAUDE.md news-ticker.yml 節・残タスク=⓪-H（📰経済の既定非表示はオーナー好み待ち）。 -->


## 🧬 7/7 進化ループ構築（詳細=SESSION_ARCHIVE 7/8退避・運用=auto-memory project_evolution_loop）

- 6段ループ・DOCTRINE/番人/mw evolve/idea-scout-weekly。セッション冒頭は `mw evolve`。mw.pyはSYNC対象。未実装バックログ(a)〜(f)はARCHIVE参照。


## 🐢 7/7 TT3前向き（詳細=SESSION_ARCHIVE 7/8退避・queue Q7）

- `_jp_turtle_tracker.py` N=0/300・チェックポイント検定・**7/8にブロックboot改定**・月1回チェック。


## 🌙 7/7夜 Q1ダーバス/Q2ワインスタイン（詳細=SESSION_ARCHIVE 7/8退避・DOCTRINE §3）

- 両方崩れ「順張りはTT3のみ」と当時整理→**7/8監査でTT3自体も非頑健と判明**（上の7/8夜セクション参照）。

<!-- 7/7深夜 日本株スクリーナー新設（`mw screen`=`_jp_screener.py`ローカル専用・列プラグイン登録制・防御列で宿題Q9適用）＋レイク/スクリーナーCSV自動補充タスク新設＋jp_dailyフェッチバジェット根治は 2026-07-10 に SESSION_ARCHIVE.md へ退避。要点=auto-memory [[project_jp_screener]]。運用CLIは `mw screen --help`。 -->

新セッションは **このファイル＋ CLAUDE.md ＋ auto-memory（MEMORY.md 経由）** を読めば文脈を復元できる。
セッション冒頭は `python mw.py evolve`。2026-06-17 以前＋7/2〜7/3＋7/6の詳細履歴は **SESSION_ARCHIVE.md** へ退避した。

---

> 2026-07-02の「研究の高速化3点」「ルール文書棚卸し」もSESSION_ARCHIVE.mdへ退避（要点はauto-memory側に反映済み）。


## 🇯🇵 日本株：EV最速化ロードマップ＝全6施策 完了（2026-06-26/27）

ネットR／分数ケリー／赤字回避統合／外国人フロー／発注規律カード（平日6:00自動+番人8:00）／続伸×risk_offトラッカー——**詳細は非公開 `JP_EV_ROADMAP.md`・SESSION_ARCHIVE.md（2026-07-04退避）・auto-memory [[project_jp_doublebagger]]**。残＝前向きN蓄積が律速（昇格アラートはカード上段に自動表示）。

---


# 📦 2026-07-20 退避（7/19 メール改善A-E＋同日②〜⑥／7/18 キオクシア監視・降格ルール・4Hクラッシュ・格言補充）

## 📧 7/19 シグナルメール改善A〜E（オーナー依頼「順番に」・完了）

**剖検**: 7/5昇格限定メール化以降の配信=指数×ロングのみ9通・7SL勝ち0（エッジ減衰6/22 R+0.67→+0.05の直撃）。**降格strike1は今朝06:10のrunで正常付与✅（7/18見張り事項②完了）**。格言#16も定時公開✅（見張り①完了）。
**A✅ kind=="edge"バグ修正**: `load_promoted_hypotheses()`がstatusだけ見てkind不問→**gate昇格（回避確定=metal×ロング7/14昇格・R-0.30）も「検証済みエッジ🏅」メールの通行証になる地雷**。実害ゼロは金銀逆張り系がemail_silentで上流ブロックされた偶然。1行修正+テスト3本。
**C✅ 昇格入口の対称化**（`signal_lab_tracker.py`・新規昇格のみ・不遡及）: ①基準合格**2CP連続**(`promote_strikes`)で昇格＝降格と対称（指数×ロングがN43-60の1回合格で昇格→平均回帰した実例への対処）②`holdout_pass=False`確定仮説はライブCIのみで昇格禁止（**None=許容**＝ライブ専用仮説を永久不能にしない設計判断・オーナー提案の「true必須」から意図的に緩和）③反証は従来1CP（保守側）。テスト11本（7/18降格ルール回帰込み）。
**D✅ メールへ回避情報併載**（表示のみ・送信可否不変・可逆）: 本文に🛡規律フィルタブロック（disciplineの算出をbody前へ前倒し=ログ記録と同一値を再利用）＋エッジ×回避gate同時該当時の⚠️警告最上部表示＋`promoted_gate.avoid_matched`記録。
**E❌ TP幾何=正直なヌル**（`research/_tp_geometry_counterfactual.py`・事前登録→1回だけ実行）: MFE近似はSL後反発混入（evaluate側は確定後再評価しない=MFE凍結が検知run窓）で不採用→**Yahoo 1hバー再取得のパス歩行シミュレーション**（同一バー両該当SL優先=評価器と同規約）。妥当性=シミュvs実ログ一致率**99.9%**(700/701)。4h train最良α=1.0×ATRでもペアΔ+0.030 CI[-0.053,+0.112]=0跨ぎ→**事前ルールで不合格＝TP短縮は改善しない**（holdout参考値は符号反転Δ-0.017でヌル補強・1hは全α悪化）。出力=`research/_tp_cf_summary.json`。
**sync済**: `generate_technical_alerts.py`/`signal_lab_tracker.py`＝local==main照合✅。research/*はローカル専用。
**👁次回確認**: ①次の4H定時=🛡ブロック表示+Technical Alerts失敗メールが来ないこと ②明朝06:10=新昇格ルールでtracker更新正常（promote_strikes/promote_blockフィールド出現＋**コンボ3本のブートストラップ登録が現れる**）③≈1週間後N=240で指数×ロングstrike2→降格→メール自動停止 ④降格後は昇格edge 0本=メール無音期間に入る（メール資格の次の候補はトラッカー任せ＝手動介入しない）。

**同日⑥ BT再生成インフラ＋出来高検出器（攻めキュー完走・sync済）**: `signal_lab_backtest.py`=バックテスト時は退役無効化（研究ログ全タイプ収録）・**再生成9分/回**・旧版は`signals-log-backtest-2026-06-16.bak.json`退避。再生成後スイープ=生存7本+過熱コンボholdout落ちが完全再現✅。**support_bounce: 1d=R-0.038ヌルだが4h×2年非FXリプレイ(signals-log-backtest-4h-nonfx.json)=R+0.065 CI[-0.02,+0.15]・40本/月→ライブN80まで≈2ヶ月＝labとトラッカーに委任**。**volume_climax_bounce新設**（RSI≤30×出来高2倍×陽線・非FX・record-only・テスト4本✅）=20年で14回だけの歴史的セリクラ検出器（リーマン/COVID等を全部拾う）＝**シグナルより環境フラグ向きの可能性・寿命管理の休眠ルールで誤退役させないこと**。次の4H定時からライブ発火開始。

**同日⑤ 切り番エッジ検証＝ダブル❌（#3バックログ正式実施・事前登録→1回・research/_round_number_edge.py=ローカル）**: 20年BT16,221決済に切り番近接を遡及計算（2有効桁00/50レベル・≤0.3ATR）。P1メタルL×切り番サポート=train差-0.089逆向き❌／P2 TP経路の切り番阻害=+0.036効かず❌・副次全q≥0.46・ライブ整合。**結晶化=市場が覚えているのは実反発価格(sr_runway実証済み)でありキリ番ではない**（1d粒度でザラ場反発は不可視の注記付き）。#3クローズ。**攻めの残キュー=①20年BT再生成(新検出器込み=support_bounceの20年成績が出る)②出来高スパイク検出器(非FX限定)**。オーナーは及川式5分足を実弾で実践検証中（サイト側の15分足実測=閑散帯回避+コスト1割超が前提知識）。

**同日④ FXセッション15分足スキャン（オーナー依頼・事前登録→1回・research/_fx_session_15m_scan.py=ローカル）**: FX9ペア×60日15分足×本番11検出器（数式import）=12,143トレード。**主要仮説✅=ロンドン>閑散が有意（差+0.144 CI[+0.07,+0.22]）だが、核心は「15分足は全セッションでスプレッド控除後マイナス」**（コスト中央値0.118R・ロンドン初動16-18もnet-0.128）＝標準テクニカルの15分足移植では勝てない。**最強の回避知見=閑散帯(2-7時JST)の順張り/過熱 net-0.635/-0.751**。及川ノート（research/oikawa_fxism_methods.md）に実測補遺を追記。**📌追試を事前登録=2026-09-20以降に非重複の新60日窓で同一コードを再実行**（合格=両窓で同方向CI下限>0・それまで採用判断しない）。

**同日③ シグナル寿命管理＋新指標（オーナー依頼・sync済）**: ①寿命ポリシーのコード化=`signal_type_lifecycle.py`（ローカル・事前宣言5分類。**live赤×bt黒の🛡罠6本=macd_golden/bb_upper_break/high_break/ma_golden/rsi_overbought/double_bottomは退役禁止**）②退役2本=`RETIRED_SIGNAL_TYPES`{double_top, first_pullback_long}（フラグ可逆・検出後一括除去・過去データ不変）③新検出器`support_bounce`（6/3検証サポ近接ロング59.6%/+0.485Rの実装化・record-only）④ファンダ次元`env`/`regime`をoracle/sweep/probeに解禁（初回=有意ゼロ・env=C+0.05/RISK_ON×L-0.17の示唆のみ・以後は毎朝のlabが自動探索）⑤**📋要オーナー判断=triangle_squeeze**（142発火・評価可能0件=warn専用ノイズ。コンボ条件次元の価値はあるため保留）。CLAUDE.mdのfilterキー一覧更新済み。**👁追加確認: 次の4H/1H定時でsupport_bounceの初発火がログに乗るか（メールは出ない=正常）**。

**同日② コンフルエンス検証パイプライン新設（オーナー依頼「最低2指標の組み合わせ」・4ファイルsync済）**: 固定オラクルに新filterキー**`signals_all`**（全シグナル同時発火・人間による正式拡張）＋sweepペア次元（train共起support≥40）＋trackerの`_filter_key`JSON化（リスト値filterのunhashableクラッシュを先回り根治）＋`COMBO_2026_07_19`冪等登録＋メールprobeに`signal_types`。**初回スイープ（20年1d・train/holdout・クラスタSE）＝ペア14本→train-FDR3本→全てholdoutで有意性消失**（高値ブレイク×RSI買われすぎ等の過熱モメンタム系・方向は維持だがCI 0跨ぎ・ITT/netはtrain頑健）→**holdout_pass=Falseで前向き登録**（Cルールでライブ運昇格は不可＝定点観測のみ）。「2つ以上なら良い」はライブで否定（count別avgRほぼ同一）・ダブル売られすぎはtrain赤字（R-0.15）。単体テストT1-T5✅。

## 👁 7/18 キオクシア監視＋格言キュー補充（枯渇解消）

**①監視銘柄ウォッチ新設（オーナー依頼・キオクシア285A）**: `_jp_health_check.py` に `check_watchlist()` 追加＝`_jp_watchlist.json`（ローカル専用）の銘柄をスクリーナーCSVの回避フラグ（danger≥1/🔪/⚡/赤字）と平日8:00+12:30に照合→**全解除 or 再点灯の遷移で `JP監視銘柄_状態変化_通知.txt`** を作成（両方向テスト済✅）。通知は「規律上の回避対象でなくなった」の機械的事実のみ＝買い推奨ではない。285A現況=⚡爆騰点灯中（7/16 CSV・5日-20.2%/20日-35.9%）。文脈=6月高値11.27万→半値の急落（バブル修正型＝「事件でも事故でもない第三類型」とオーナーに整理済み・個別売買判断は助言不可の線を維持）。
**③トラッカー降格ルール新設（オーナー相談→案A承認・7/18）**: オーナーが「✅昇格3本とも現在値が昇格基準割れ（CIが0跨ぎ）」の矛盾を発見→真因=`signal_lab_tracker.py`の**永久ラチェット**（一度昇格したら不変・降格ルール不在）。**降格ルールを事前登録して実装済み**＝昇格後もチェックポイント（N=min_n倍数）ごとに再判定し、**基準割れ2回連続→trackingへ降格**（昇格限定メール自動停止・再昇格可・反証⛔のみラチェット維持）。ユニットテスト5遷移✅・sync済み→**次のsignal-lab-daily(毎朝06:10)から適用**。見込み: 指数×ロング=初回runでstrike1(last_eval_n未設定→CP即到達)→N=240頃(≈1週間)で降格濃厚（N=212で平均R+0.05・holdout不合格=初期の幸運の平均回帰）／metal gate(-0.30・上限+0.018でギリ跨ぎ)とreversalL(+0.17)はCP=N160(2-3週後)から判定=境界ケースはゆっくり＝意図どおり。**DOCTRINE §0-1のライブ再現**（edge2本減衰・gateだけほぼ有意維持）。
**④4Hクラッシュ根治（7/17 23:28の全落ちメール・オーナー承認済み修正）**: 真因=**7/11監査#9修正が持ち込んだ代入前参照**＝email_silent免除判定(指数×ロング#21)が`position_plan`を参照するが算出が31行後→「その回の最初の新規シグナル銘柄が全email_silent」で未代入クラッシュ（実例=NQ first_pullback_short・その回の記録/評価/track-record全スキップ）。落ちない場合も**前銘柄の古いプランを誤参照**する副作用バグが同居。**修正=プラン算出ブロックをemail_silent判定の前へ移動**（意味は監査#9のまま・コンパイル✅・代入<参照を機械確認✅・mw check緑・sync済・local==main照合✅）。次の4H定時から反映＝**次回以降のTechnical Alerts失敗メールが来ないことを確認**。
**②格言キュー補充**: proverb-daily-autoが**7/15から4日連続キュー枯渇エスカレ**（#1〜15全公開・水増しせず正しく待機）→PROVERB_GUIDE.mdに**#16〜24の9本追記**（先頭=事件は売り事故は買い🚨・キオクシア急落を第三類型の一般論素材に使える設計・銘柄推奨禁止を行内明記／山高ければ谷深し・天井三日底百日・押し目待ちに押し目なし・行き過ぎもまた相場・命金・万人強気（宗久）・セルインメイ・国策に売りなし）。mw check緑→sync 232成功。**7/18 15:41の手動runは無出力で終了**（90分監視・公開/エスカレ/迷子ブランチ全部なし＝当日10:12回の枯渇エスカレ記録を見て1日1本を保守的に解釈した可能性）。二重公開リスクがあるため再手動runはせず、**7/19 10:12の定時運転が#16(事件は売り事故は買い)を拾うのを確認する**（キューのmain反映は確認済み）。


<!-- 2026-07-21 退避分(7/20完了節=UX利便性改善/指標ステート組合せ研究/失敗転換検証/シリコンサイクル記事/電池ブロック根治。state_*5本の翌朝確認・戻るボタン一括適用は7/21節で完了済み) -->

- **⓪-UX 7/20 サイト利便性改善✅（オーナー依頼「見やすさ・便利さ」）**: 診断=モバイル横はみ出しゼロ・ダークトグル/検索/index目次は既備。ギャップ=**縦長ページの目次と「上に戻る」が皆無**（guides≈9,900px/hot-assets≈12,100px）。実装①**guides.htmlカテゴリジャンプバー**（9チップ・`id="cat-*"`9個・`.cat-jump`CSS・リモート版へreconcileして適用）②**hot-assetsセクションジャンプバー**（7チップ・`id="sec-*"`・generate_market_news.py）③**↑上に戻るボタン=`BACK_TO_TOP`定数をsafe_write()が全.htmlの`</body>`前へ一括注入**（冪等・NEWSLETTER_FORMと同方式＝コアページ+週次/月次も自動カバー）。副作用対応=リモートguides.html参照の**自動公開記事76本をローカルへ取り込み**（guide-candlestick-basics.htmlはSYNC_FILES登録・guide-new-booksは「ローカルに無いのが正常」で削除）。sync --force（リベース済み）→workflow成功→**ライブ6ページ+guides全部で反映・ジャンプ動作・モバイル375px無崩れを検証済み**。⚠️プレビュー環境はアニメーションタイムライン凍結でtransition/スクショが動かない（transition:none切り分けでCSS正常を証明済み・実ブラウザは正常）。**残候補**=calendar・market-healthの目次（優先度低）／⓪-H経済カテゴリ既定非表示（オーナー好み待ち）。※戻るボタン一括適用は7/21完了（apply_back_to_top.py）。
- **⓪-組合せ 7/20夜 指標ステート組み合わせ研究✅（オーナー依頼「指標の組み合わせで期待値の高いもの/駄目なものを見つけて」）**: 7/19の同時発火ペアに続く第2弾＝**シグナル×指標ステート**の体系スイープ。①オラクル正式拡張=`rsi_band`(5帯・境界ロック)/`ma_pos`(MA25/75の4象限)/`macd_side`(0線上下・ライブ専用)＋sweepにステート次元とクロス（{dir,trend,reversalL,signal}×ステート・signal×はtrain支持≥40）＝テスト23本+冪等テスト✅・3ファイルsync済/local==main照合✅。②20年BT(train13,044/holdout5,055)の確定結果=**両期間合格の新組み合わせ3本**＝🥇`macd_golden×両MA下`(+0.140→+0.167=**死んだ指標が「底値圏」条件で蘇る**・単体macd_goldenはライブ赤の罠リスト)／`RSI≥70×上昇trend`(+0.176→+0.151=強さは続く)／`上昇配置×ロング`(+0.081→+0.092)。**駄目な組み合わせ**=`BB下限×RSI中立(45-55)`(train-0.260 q0.001→holdout方向維持)・`サポ反発×RSI中立`(-0.194→同)＝**「RSI極値の裏付けが無い逆張りは死ぬ」**（ライブでは対称に`bb_lower×RSI≤30`+0.31=極値なら生きる）。⚠️ライブ直近窓は過熱系2本が逆向き（metal型「20年本物・今は機能不全」）。③**STATE_2026_07_20=5本冪等登録**（edge3+gate2・holdout_pass正直記録・昇格は2CP+holdoutルール適用）→**明朝06:10のtracker更新にstate_*5本が出現するのを確認**。④記事化=次の特別記事候補**「指標の組み合わせ大全——死んだ指標は場所で蘇り、弱い逆張りは静かに死ぬ」**（素材=`_state_sweep_bt.json`+ライブ対称性・7/19コンボ3本の定点も併載）。
- **⓪-失敗転換 7/20深夜 「行くはずが行かないのは逆に強い」検証✅=半分だけ支持（オーナー仮説・事前登録→1回実行）**: `research/_failure_reversal_study.py`→`_failure_reversal_summary.json`。操作化=SL到達を「行かなかった」の確定とみなし翌バーOpenで反対方向へ転換（stop-and-reverse・BT評価器と同規約・20年1d・転換1万497件）。**H1 買い失敗→ショート=❌完全ヌル**（train-0.020/holdout-0.015＝上がるはずが上がらない→売り、に期待値なし）。**H2 売り失敗→ロング=❌だが方向一貫の惜敗**（train+0.066 CI[-0.0025,+0.136]＝下限が0.0025だけ届かず／holdout+0.149 CI[+0.033,+0.266]=有意プラス）。⚠️解釈=holdout(2021+)はほぼ上昇相場＝時代ドリフト交絡の疑い・trainの弱さがそれを示唆。副次=逆張り系失敗の転換はholdout-0.093（ナイフの続落側）・即失敗(≤3日)がやや良い。**結晶化=「失敗の逆張り」は対称ではない——買いの失敗はノイズ・売りの失敗（下がるはずが下がらない）だけが強さの示唆（ただし基準未達＝採用なし・記事の「気づき」素材としては優良）**。トラッカー登録なし（失敗イベントはライブ照合不能な事後条件のため）。
- **⓪-記事 7/20 シリコンサイクル入門 公開✅（オーナー依頼）**: `guide-silicon-cycle.html`（投資の基礎知識・🌊・SVG図解3枚・読了12分）。独立Opusコンプラ監査=**🟢白・修正ゼロ**（三層免責・個別銘柄売買推奨なし・WSTS予測は「見込み」ヘッジ・Sec7の「当サイト検証」表現は弁護士アジェンダ①の監視対象として記録）。内容=約3〜4年の波の構造（工場2〜3年の時間差）×4局面×メモリ振れ幅×**2026年の「史上最大の好況予測(+89.9%)とSOXベア入りの同居」**を中立整理。7/16-18ニュース3本+山高ければ谷深し+巨匠#2へ内部リンク。mw publish→sync→workflow success→**ライブ200/guidesカード/index更新履歴/sitemap全確認済み**（ライブ=ローカル45,440Bバイト一致）。
- **⓪-B 7/20昼 ローカルタスク電池ブロック根治✅**: スリープ復帰後、JQ_Lake/JQ_Screenだけ`DisallowStartIfOnBatteries=True`（7/16対策の漏れ＝バッテリー駆動時はwake発火もブロック）と判明→**両タスク電池OK化**（他設定不変・他3タスクと整合）。7/20は海の日=休場で実害なし・真の欠測=金曜7/17の寄り付きロガー分は`jp_open_logger.py`自動バックフィルで回復（45行・DS◎○タグ付き）＋心拍7/17へ前進。screen/card/openlogの番人アラート3件は日次スクリプト手動実行で全解消・番人オールグリーン確認済み。

## 2026-07-22 DOCTRINE §3スタブ化退避（棄却11行の全文）

| 仮説 | 結果の要点 | 出典 |
|---|---|---|
| バフェット5基準の「質」 | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| BNF乖離逆張り／一目均衡表 | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| 素ドンチャンTT1/TT2・QA3 | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| ダーバス箱／ワインスタインS2（Q1/Q2） | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| 酒田五法4パターン（Q3） | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| グランビル買い4パターン（Q4） | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| デュアルモメンタム(Q5) | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| 複合C1/C2 | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| オニール/ミネルヴィニ4仮説 | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| 資産クラスDM(Q15・GEM円換算) | ❌=train **0.391**<IEF単独0.619／holdout **1.330**<金1.450＝単一資産超えず・対株DD半減のみ | [src: _dm_asset_class_summary.json] |
| MAXロッタリー／週次リバーサル(Q18) | 🔒 結果は公開から外した（J-Quants のデータ・2026-11-21） | 手元 |
| 門番系2種（Layer0/1ファンダ・一律上位足トレンド） | 両者「一致側が劣後」で反転（ファンダ11.8 vs 56.6／トレンド37.1 vs 44.3）＝**フィルタ反転は過適合＝禁止** | [src: SIGNAL_REDESIGN.md, research/trend_gate_report.md] |
| signal-lab前向き棄却（もみあい/blocked×short・続伸合成・ロング一律回避gate） | 全てIS→前向きで反証（blocked p0.003・続伸→§1b risk_off条件付き・ロング回避=唯一rejected） | (remote: ledger #028-030) |



---

## 📦 2026-07-26 退避（SESSION_HANDOFF.md の7/24以前の完了節）

- **⓪-150年チャート超長期化 7/24深夜✅（オーナー承認済み設計を完遂・ライブ確認まで済）**: charts.html=「150年チャート＋投資史年表」へ拡張完了。①**データ**: `historical-long.json`（7KB・SYNC入り）へ一度だけ焼き込み=`build_historical_long.py`新設（SYNC入り・サニティ8種=日経1989:38915.87/固定360円/金公定段差など全通過）。実ソース=S&P:シラー12月値1871-1984＋Yahoo(^GSPC)1985-2025／日経:FRED 1949-2025／ドル円:360円定数1949-70＋DEXJPUS 1971-2025／金:公定$20.67→$35＋**LBMA公式PM** 1968-2025。⚠️発見3件:(a)**FREDはローカルPythonからTLS遮断**→ブラウザ同一オリジンfetch＋チェックサム突合で`_fred_yearend_cache.json`(ローカル専用)に確保が定石 (b)**Yahoo chart APIは^GSPCを1985年以降しか返さない**（期間指定は黙って切詰め・負エポック不可） (c)ローカルyfinance不調→chart API直叩き。②generate_market_news.py=`load_historical_long`+`merge_historical`（asof_year以前は焼き込みが真実・Actionsは2026年以降だけYahoo接ぎ足し・JSON欠損時は従来1975〜へフォールバック）＋テスト`_test_historical_long.py` 18件PASS。③見せ方=対数スケール必須（🔰説明ボックス付き）・時代帯4色（金本位制/大戦恐慌/ブレトンウッズ/変動相場制・チャートごとに自動クランプ）・プレ1971イベント7件追加（1907恐慌/WWI/1929大暴落/金$35切下げ/ブレトンウッズ/東証再開/朝鮮戦争）・**1602〜1871図解年表**（VOC/チューリップ/南海泡沫/ボタンウッド/ゴールドラッシュ→1878東株）・出典脚注（シラー/FRED/LBMA/Yahoo）。**旧コードの潜在バグ2件も修正**（x軸ラベル全消え=`-01`判定・ツールチップ黒地黒文字）。ローカル検証=構造JS検査＋実描画キャプチャ3枚目視＋モバイル(nav2列/240px)＋ダーク（年表ボックス反転）OK・mw checkエラー0→sync 243件→workflow起動。index側フィーチャーカードと更新履歴も150年表記に更新済み。**残**: ナビ文言の150年化は**オーナー承認済み＝上の🔴在flight項目へ移管**（未着手）。
- **⓪-Claude Design連携 7/24✅**: DesignSyncでMarketWatch部品10種（配色/タイポ/ヘッダー/ナビ/免責/ボックス/カード/表/CTA/チャート様式）を「Design System」プロジェクトへpush済み（詳細=auto-memory `reference_claude_design_project`）。トップページのモック化はオーナー判断で**保留（また後で）**。

- **⓪-図解カタログ 7/24夜✅（オーナー依頼「シグナル発火を図解で・今後の日誌もチャートで」）**: ①**特別記事公開=`guide-signal-anatomy.html`**（「AIはどんな瞬間にシグナルを出すのか——発火条件の図解カタログ」🧪・チャート風SVG3枚=逆張り3種/順張り3種/通知パイプライン・発火条件はエンジンコードから正確に転記・独立Opus監査**🟢白=黒ゼロ修正なし**・グレー2件は既存弁護士アジェンダ①②へ実例添付のみ・ライブ200/guidesカード/SVGはみ出し0/ダーク両対応 確認済み） ②**signal-lab-daily routineプロンプト更新**=SVGのうち1枚「チャート風図解」を必須化（手本=anatomy図1・図2/概念図注記必須/状況次元(env・news等)は背景帯で表現/定点観測日は省略可）＋関連カードにanatomy必須＋**filterキー列挙を16キー現行化（成果戦略・残タスク(iv)消化）**。**→7/25朝06:10の#050が初適用=チャート図解が入るか要確認** ③**過去日誌へ導線注入=全49本完了**=`apply_anatomy_link.py`新設（冪等・meta-line直後にinfo-box・SYNC入り）。⚠️発見2件: (a)日誌はクラウド公開レーン＝ローカルSYNC_FILES外→**Contents APIで一回限り修復push**が定石（7/21ナビ修復と同型） (b)**ローカルの日誌ミラーはGitHubに遅行する**（#047〜#049がローカルに無かった→remote全量突合でpull済み。一括編集の前に必ずAPIでリモート列挙と突合すること） ④**個別チャート図解の後付け=第1弾3本✅（オーナー合意「少しずつ」）**: #041(下降×逆張りレジーム転換)/#048(指数×ロング降格=前半後半の失速図)/#049(押し目反転の入口2系統)に各回専用の概念チャートを注入・はみ出し0/ダーク両対応検査済み・ライブ反映確認済み。ツール=`_inject_lab_charts.py`（ローカル専用・冪等・**次弾はCHARTS dictにSVGを足して--apply→API pushするだけ**）。残り46本から重要回を数本ずつ継続。

- **⓪-🌅7/24朝の確認3点=✅完了（7/24夕）**: ①`JP監視サマリー.html/.txt` 7/24 06:22 初回自動生成✅（wrapper best-effort初運転成功） ②06:10=#049生成・**news次元sweep稼働確認**（news=1-2×dir=long等のセルが出現・ローカル再現一致）。ただし**期待の2本（oil×long 61.6% / rsi=os×trend=上昇 58.6%）は未登録=q0.136でFDR α0.10を惜敗**（7/23夜通過→+1日データで閾値外＝仕組みどおりの正直な挙動・エッジが本物なら数日内に自動登録される位置）。**Q23拡張group仮説も未出現=1d拡張レーン7/22開始でN<min-n20の想定内**。REVIEW.md新規🚩なし ③指数×ロングは**7/23にすでに降格済み**（demoted_at 2026-07-23・N244評価でCI下限マイナス2回連続・#048が記録）＝事前宣言ルールの自動執行。**⚠️現在の昇格=押し目反転買い×上昇トレンド(edge)＋metal×long(gate)の2本**＝「メール無音期間」は終了している（押し目edgeのR-CI下限は7/24に-0.044へ軟化=strike蓄積を監視）。DOCTRINE §1へ結晶化済み。
- **⓪-骨太方針2026スクリーニング 7/23深夜✅（オーナー依頼「投資先セクターの有力銘柄選定」）**: 7/21閣議決定=17戦略分野・官民投資370兆円枠をWebSearchで事実確認→既存 `_jp_policy_value.py` の54銘柄テーマ対応表（決定前作成・防衛/宇宙/サイバー/量子/AI半導体/核融合/蓄電池/食料/国土強靱化/レアアース/造船）を当日スクリーナーと突合（銘柄と点の結果は手元だけ＝J-Quants のデータ・2026-11-21）。個人用・非公開。**→宿題3件とも7/24✅**: (a)17分野フルカバー化 (b)**`mw screen --policy [--refresh]`実装済み**（mw.pyヘルプ記載・_jp_policy_value.pyはローカル専用のまま） (c)財務の再取得・PER/PBR欠損がNaNで採用判定をすり抜けるバグをpd.isnaで根治。CSV=`_jp_policy_value.csv`。当日スクリーナー旗との突合は従来どおり`mw screen`で。
- **⓪-監視サマリー 7/23夜✅→7/24初運転✅**: `_jp_daily_summary.py`（ローカル/SYNC外・テスト8件PASS）＝毎朝05:45スクリーナー成功後に `JP監視サマリー.html/.txt` をOneDriveへ自動生成（wrapper best-effort）。7/24 06:22初回自動生成を確認済み＝通常運転入り。
- **⓪-Q25Q26 7/23深夜✅**: **Q25=出来高バンド前向き**（登録のみ）。**Q26=セリクラ実行済み**＝🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）。**同夜に特別記事公開済み=`guide-selling-climax.html`**（機械突合PASS・独立Opus🟢白・ライブ確認済み）。（DOCTRINE declutterは7/24✅＝warning 0）。

- **⓪-成果戦略 7/23夜✅（オーナー発案「signal-labの成果が見えないと読者が離れる」→方針=攻めのエッジ・両輪）**:
  **A見せ方=🏆エッジ番付タブ 公開済み**（track-record.html 新タブ・`generate_track_record_page.py` の `build_banzuke_section`＝signal-lab-tracker.json を幕内(昇格2)/十両(holdout通過8)/幕下(36)/引退(5)の4段で自動描画・エッジ⚔️/ゲート🛡の型区別・「検証であり推奨でない」免責・テスト`_test_banzuke_tab.py`9件PASS・**ライブ確認済み**）。
  **B発掘=Q23/Q24事前登録＋実装**（SHA凍結済み）: Q23=拡張ユニバース正式組入れ（verify GROUPSにx-group5キー=metal_x/energy_x/rates/crypto_x/index_x・既存group不変＝汚染なし・tracker `pick_data`で拡張group仮説のみ凍結迂回・テスト9件PASS。sweepはGROUPS importで自動追随）／Q24=注目度エッジ（オラクルに`news`キー+`news_band_of`(0/1-2/3+固定)・sweepグリッドにnews×dir 9セル追加・テスト10件PASS。Q21 H-V2の攻め転用・前向きはゼロから）。CLAUDE.mdのfilterキー一覧も現行化（state系7/20+news/x-group7/23）。
  **残タスク**: (i)✅7/24=`auto_weekly_review.py`に「🏆エッジ番付の変動」節（summarize_banzuke/render_banzuke_section＝promoted_at/demoted_atを読むだけで再判定なし・tracker欠損時は節ごと省略・テスト4件PASS=7/23降格の実データ描画確認済み。**初のライブ出力=7/27月曜朝run で要確認**） (ii)✅7/24=sns-post-daily routineプロンプトへ「月曜のみ番付1行」ルール追記（RemoteTrigger update済・その回はtrack-record.html URL可・誇張断定禁止） (iii)**弁護士相談アジェンダに番付タブを追記済み→相談時に一緒に見てもらう** (iv)signal-lab-daily routineプロンプトのキー列挙が古い（7/19以前のまま。運用実績上sweep出力駆動で非ブロッキング＝env/regime仮説は流れている。次に触るとき更新） (v)Q17は10月のA1再実行までqueue_archiveで休眠（サイズ予算・判定不変）。
- **⓪-Q21Q22 7/22夜✅**: Q21・Q22 を実行（🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/））・DOCTRINE結晶化・queue_archive退役済み。
- **📌newsレーン30本=ダークモード全欠落**（navだけでなくページ全体にbody.dark無し。テンプレ拡充は別セッションで設計＝7/21ナビCSS節から引き継ぎ・経緯はSESSION_ARCHIVE 7/24退避分）
- **⓪-A 7/19大改修=初運転確認✅（7/20。③降格も7/23実現済み=上の🌅節参照）**。残る予定だけ: ④格言キュー=7/22に#25〜33補充済み→**次の枯渇≒8/5=要補充** ⑤**9/20以降**=15分足セッション追試（research/_fx_session_15m_scan.py再実行・事前登録済み）。
- **⓪-プラグイン 7/22**: `superpowers@claude-plugins-official` 導入済み（user scope・**スキルは7/23以降のセッションから有効**＝TDD/体系的デバッグ/検証してから完了宣言などの作業規律系14スキル）。他のプラグインは当面追加しないとオーナー合意（大半がSaaS連携で該当なし・入れるだけで毎セッションのコンテキストを消費=⚡トークン効率ルール。将来候補メモ=duckdb-skills（レイク集計が重くなったら））。
- **⓪セッション冒頭の新ルーチン＝`python mw.py evolve`**（DOCTRINE突合+キュー+トラッカー鮮度・トークン0）。⚠️**日付は作業の直前に必ずGet-Dateを取り直す**（7/15日付事故の教訓＝冒頭の値を使い回さない・auto-memory feedback_date_freshness）。
- **⓪-🔴→✅日付ゲート実装完了（7/22夜・オーナー承認「順番にお願いします」）**: `publish_article.py` に `check_date_gate` 追加（公開日≠JST今日で🚫exit 1・`--allow-backdate`免除）。TDD=`_test_publish_date_gate.py` 5件PASS＋統合確認（7/21付け記事のdry-runがブロック/免除で通過・`mw check`エラーなし）。
- **⓪-C idea-scout-weekly**：✅7/20転記完了（7/19回の3件処理）＝**Q19祝日前プレミアム事前登録**（レイク取引日暦のみで検証可・EW日次リターン差・円環ブロックbootL=5・登録簿SHA記録済み・出目未見）／自社株買い公表後=watch（TDnet公表日データ調達が先）／決算前ドリフトEAP=watch（fins開示日の四半期カバレッジ確認が先）。slugs 3件追記済み。次回の受信箱確認=7/26(日)14:00運転後。
- **⓪-D 進化ループ続き**：**✅7/20 Q17実行済み**（`_jp_q17_accounting_screen.py`→`_jp_q17_summary.json`・DOCTRINE §3/§5結晶化・アンカー4件）（結果は手元だけ＝J-Quants のデータ・2026-11-21）。**✅7/20 Q19・Q20アレンジDも同日実行**（結果は手元だけ）。**次の攻め候補=growth_levers残（②b国外OOS／④promise audit／⑤プレイブック）or Q10（エンジン実装が先・優先度低）**＝攻めキューはほぼ完走・当面は前向き観察（Q7/Q11/Q16/A1）の答え待ちが主戦場。他の候補=growth_levers残（②b国外OOS／④promise audit／⑤プレイブック）・Q10（エンジン実装が先・優先度低）。**✅7/15消化済=記事#6公開・Q18実行**。TT3=月1回・Q11=毎月1-3日タスク自動。**8/1以降の最初のセッションで7/31 formation凍結を確認**（`mw evolve`のQ11行がformation 1/12になっているはず）＋**8月にmw screen📅列の初発火を確認**（Q1決算シーズン・元データ=J-Quants earnings-calendar・キャッシュ`_jp_earnings_calendar.json`）。（DOCTRINE declutter 7/24✅）。
- **⓪-E 巨匠アレンジ枠=✅4候補完走（7/20クローズ）**：**A**=❌7/11（Q15単一資産超えず=記事#6素材）／**B**=Q13 7/9／**C**=Q11 7/11実装済（screener参考列だけ任意で未）／**D**=Q20グレアム防御×PEG複合 7/20（B〜D の結果は手元だけ＝J-Quants のデータ）。
  ※「すでに生きているアレンジ」の整理も記事ネタ（赤三兵→連騰≥4危険ゲート・タートル資金管理→ATRベースSL/2%ルール・**G4逆張り→🔪回避フラグ（Q13）**＝原型のエントリーは死んでも部品は生きる）。
- **⓪-F 文書declutter**：✅7/22実施=**mw evolve warning 0**（DOCTRINE 24.0KB=§3スタブ化第2弾13行退避＋アンカー剪定22件／queue 12.3KB=Q21/Q22退役）。以後もこの水準を維持（節が増えたら完了節をARCHIVEへ・§3は15行超で古い行をスタブ化）。
- **⓪-H ⚡news-ticker**: ✅7/11朝確認=夜間毎時運転OK（updated 7/11 10:03・30件）。残1件=**「📰経済を既定で非表示（ボタンで表示）」は1行で変更可＝オーナーの好み待ち**（夜間はYahoo!経済由来の消費者ネタ多め問題）。
- **①巨匠シリーズ**：#6=7/15公開済み（Q15資産クラスDMの正直な❌）。次記事候補=「#7 割安成長（ズールー）×グレアム再訪」＝Q11前向き設計・Q12再監査が素材（両方完了済みでいつでも書ける）。
- **②TT3の前向き検証＝📊稼働中**（`_jp_turtle_tracker.py`・検定はブロックboot版に7/8改定・月1回チェック・初判定は10月頃）。
- **③防御スクリーン列＝✅適用済み**（`mw screen`の🛡防御列・7/7）。
- **⑤番人EA MW_Guardian＝✅v1.1修正完了（7/22夜）・残りはデモ実機テストのみ**：(a)監査🔴3+🟡5+#11を全修正→(b)MetaEditor CLIコンパイル **0 errors/0 warnings** 済み（`mt4/MW_Guardian.mq4`+`.ex4`生成・SETUP.md v1.1・詳細=`research/execution_audit_2026-07-11.md`対応ログ7/22行）。**✅同夜デモ実機テストまで完了**（ClaudeがMT4データフォルダ`…6C770BB1…\MQL4\Experts\mw_Guardian.mq4`へ直接配置+CLIコンパイル→オーナーがUSDJPY,H1へ再アタッチ）: ①v1.1起動ログ=ATR240分/手動玉のみON ②カレンダー取得=FOMC 7/30 03:00 JST正認識 ③仮SL自動装着 実績あり（modify ok） ④**SL削除→🚨+元位置162.881へ自動再装着=ライブ合格**。残タスク（任意）=表示リスク% vs 手計算の1回照合（2%警告が出る場面で）・番人が2チャートに重複していないか確認（USDJPY貼付時にProCon-Maxが外れた点はオーナー了知）。#14/#15/#16(discipline)/#13(文書)は未修正=次回。
- **⑥リードマグネット公開待ち＝オーナーのGoogleフォーム作成待ち**：URLが来たら `MAGNET_SETUP.md` の Claude作業（コンプラ監査→PDF SYNC→CTA設置→X導線）を一気通貫で。
- **⑦AdSense＝7/6再却下（確定）**：🔴**オーナー作業＝AdSenseコンソール[サイト]ページで却下理由の詳細を確認**→理由を見てから対応方針を相談（候補: ニュース/自動生成記事の追加noindex・コンテンツ拡充・再申請時期）。むやみにnoindexを増やすのは理由確認後。
- **⑧オーナー手動タスク2件**：(a) **X用アイコン `mw-logo-512.png`**（作業フォルダ直下・ローカルのみ）を @rx009898 のプロフィール画像に手動アップロード (b) 実機スマホでトップページ整理後の見え方＋タブのロゴを確認。
- **⑨相談したら進む事項**：(a) OGP画像のロゴ入り差し替え (b) ツール次候補＝DCA比較/NISA枠/ポジションサイズ（後2者はコンプラ設計繊細） (c) `btc_all_1d`のN30緩和＝コスト込みで脆弱の扱い (d) 🏁5本問題のauto_*注記移設 (e) リバモア検証（優先度低） (f) **triangle_squeeze（142発火・評価可能0件=warn専用ノイズ）の退役可否**＝コンボ条件次元の価値があるため7/19から保留中 (g) ⚡news-tickerの「📰経済を既定で非表示」＝1行変更でオーナー好み待ち。
- **整理係**：`mw declutter` は7/3時点0件。月次 `MarketWatch_Declutter` が `DECLUTTER_REPORT.md` を出したら確認。

- ✅ **POLICY dict 更新＝完了（2026-07-04未明）**：日銀 0.75→**1.00%**（6/16利上げ）。米3.75/欧2.40/英3.75/豪4.35は6月会合すべて据え置き＝変更なし（FRB6/17・BOE6/17・RBA6/16をWebSearch＋fundamental-contextで裏取り）。次回会合=FOMC 7/28-29・日銀 7/30-31。朝7時の update-market-news から反映。
- 🗓️ **`jp-stock-info.json` の四半期更新**（決算シーズン後に `python make_jp_stock_info.py` 再実行→`mw sync`。赤字/黒字フラグを最新決算へ。日次の値上がり率/売買代金は `jp-rankings.yml` が自動）。
- 📊 弁護士相談アジェンダ（track-record 統計開示／**🏆エッジ番付タブ（7/23新設・仮説成績の公開リーグ）**／確信度ラベル／個別銘柄記事の言及）。
- 🟡 保留＝**J-Quants Standard（¥3,300・1回）** で「risk_off 転換→守り」を 2018/2020 実暴落でバックテスト（オーナー課金判断時）。
- 研究日誌の自動公開はエスカレ回のみ人間レビュー（`drafts/REVIEW.md` の🚩）。

---



<!-- 2026-07-26 declutter: SESSION_HANDOFF.md 予算30KB超過のため退避（完了節）。 -->
## 【2026-07-25 完了】ナビ文言「50年チャート」→「150年チャート」一括更新

- **⓪-✅ナビ文言「📈 50年チャート」→「📈 150年チャート」一括更新＝完了（7/25 21:55）**
  - **結果**: リモート実測 **244ファイル中243本が反映済み**。残1＝`youtube-summary.html`（生成物）は 21:55 に `update-youtube-summary.yml` を trigger 済み＝次回生成で解消。
  - **やったこと**: ①`unify_navbar.py` 25行目のラベルを150年へ→`--apply`（guide-*.html 215本） ②生成スクリプト8本＋静的HTML5本＝25箇所 ③`guide-nikkei-vs-topix`・`guide-us-china-summit-2026-05` の関連カード/本文リンク3箇所（navの2つ目以降＝unify対象外） ④sync 242成功/0失敗 ⑤Contents API でクラウドレーン **110本**（news32/signal-lab29/proverb21/auto9/weekly9/weekly-review7/他3）
  - **⚠️ 誤爆の罠（次に似た一括置換をするとき必読）**: `50年` の単純grepは **`250年`（`guide-proverb-mou-mada.html` 10箇所）と `1950年代`（`guide-masters-005`）に誤ヒット**し、機械置換すると `2150年`／`11950年代` に壊れる。`generate_market_news.py` の更新履歴「50年チャートを『150年チャート＋投資史年表』へ大幅拡張」も履歴の記述なので変更禁止。→ **置換キーを `📈 50年チャート` の完全一致に限定**すれば全部回避できる（破損0件を機械検証済み）。
  - **⚠️ reconcile が効いた実例**: sync で `generate_market_news.py`・`guides.html` が🚫staleで止まった。`--force` を直に叩かず**リモート最新を取得→その上にラベル変更を乗せ直し**てから `--force`。リモートは566B/1,445B新しく、飛ばしていたらクラウド公開の記事カードが消えていた。
  - **副次変更（申告）**: `unify_navbar.py --apply` は仕様どおりナビ全体を標準10ボタンへ正規化するため、**ラベル以外の既存崩れ24ファイルも同時に直った**（signal-lab 035-049 が `📈 チャート` と略されていた／weekly系9本に「📖 投資本」ボタン欠落）。
  - **実測スコープ訂正**: ナビラベルは 233箇所/233ファイルではなく **242箇所/223ファイル**。Contents API 対象は約50本ではなく **110本・7レーン**。ローカルに存在しないクラウド先行ファイルが30本あった。
  - **再利用ツール（ローカル専用・`_`プレフィックス）**: `_relabel_remote_push.py`（リモート最新取得→置換→PUT＝ローカルを送らないので巻き戻し事故なし）／`_relabel_api_targets.json`／`_relabel_live_state.py`（raw経由でライブ反映を実測）。
  - **⚠️ 環境メモ**: この日 `api.github.com` だけが TCP443 到達不能を繰り返した（IP 20.27.177.116・AAAA無しでIPv6迂回不可。`github.com`/`raw.githubusercontent.com`/ライブサイトは正常）。30分程度の窓が断続的に開く挙動。**raw経由の読み取りは生きているので、進捗実測は raw で行い、書き込みは窓が開いた瞬間に流す**のが有効だった。


<!-- 2026-07-26 declutter: SESSION_HANDOFF.md 予算30KB超過のため退避（完了節・第2弾）。 -->
## 【2026-07-25 完了】期限到来の確認2件（#050のチャート風図解 / REVIEW.mdの🚩）

- **⓪-✅期限到来の確認2件（7/25朝＝両方クリア）**: ①**#050 に「チャート風図解」は入った**＝ライブ実測でインラインSVG3本、うち図1が `<!-- 図1：チャート風図解 -->` 付き（上昇トレンド帯＋BB上限/下限＋RSI売られすぎ反発/BB下限タッチの発火点／概念図注記あり）。図2=勝率バー、図3=IS→FWD前半→後半の時系列。**7/24夜のプロンプト改定は初適用回で機能＝調整不要** ②`drafts/REVIEW.md` の🚩＝**新規なし**（全1771行中3件はすべて7/8付の既存分）。#050は verify 6/6緑・finalize EXIT=0・Opusコンプラ🟢白・独立Opus🟢白で自動公開完了。
  - ⚠️ ついでの気づき2件: (a) **autopublish が7/20〜7/24の5日連続「topicキュー全24本公開済み・対象なし」**＝沈黙禁止ルールは効いているがキューが枯渇したまま（補充要否の判断待ち） (b) REVIEW.md の #049 が **【ゲート実行中】のまま**だが実体は公開済み＝記録の締めだけ残っている可能性。

<!-- 7/24以前の完了節は 2026-07-26 に SESSION_ARCHIVE.md へ退避（要点は auto-memory と research/DOCTRINE.md に反映済み）。 -->


<!-- 2026-07-26 declutter: SESSION_HANDOFF.md 予算30KB超過のため退避（完了節・第3弾）。 -->
## 【2026-07-25 完了】レジーム転換検知オラクル＝稼働

- **⓪-✅レジーム転換検知オラクル＝稼働（7/25・オーナー承認済み設計）**
  - **背景**: DOCTRINE §3 は「棄却済みの再検証は新データ/新レジームのみ」と定めるが、**新レジーム到来を検知する仕組みが存在しなかった**（§0-6 の非定常性＝メタルが符号2回反転に対し無防備）。
  - **実装**: `research/_regime_state.py`（**固定オラクル・編集禁止**）＝N225の2軸4状態（トレンド=MA200上下／ボラ=60日実現ボラの750日分位）＋ヒステリシス21営業日。`_test_regime_state.py` **21件PASS**。
  - **実データ検証**: 2008年10-12月が**61日すべて `DOWN_HIGH`**（リーマン期＝下降×高ボラ）。4状態の分布 UP_LOW 2209/UP_HIGH 1318/DOWN_HIGH 1297/DOWN_LOW 588＝偏りなし。補完率1.623%。期間 2004-08-31〜。**現在=UP_HIGH**。
  - **配線**: 朝05:45の `_jp_screen_daily.py` に best-effort で日次更新を相乗り／`mw evolve` に現状態とアーム候補を表示／`_doctrine_check.py` に検査追加＝**鮮度10日超でwarning・凍結パラメータ外の生成はerror**（実地で発火確認済み）。
  - **事前登録**: **Q27**（`hypothesis_queue.md`・SHA256凍結済み・登録簿27件目）。凍結パラメータ＝ヒステリシス21/ボラ窓60/分位窓750/MA200/補完率上限5%/split=2024-12-31。**変更は新Q番号での再登録のみ**。
  - **🔜 第1段の再検証は保留（オーナー判断）**: 機械抽出（`research/_regime_targets.py`）の結果、**レジーム依存の棄却は表形式で3行のみ**で、うち1行は約20手法を束ねた棚卸し行（レジーム依存部分＝オニール型は他行と重複）。実質**2系統（個別5〜6本）**＝収穫が薄いため第1段は着手せず。着手条件はQ27に明記。**オラクル自体は他の仮説の条件付けにも使える資産として先に稼働させた**。
  - **設計書/計画**: `docs/superpowers/specs/2026-07-25-regime-detection-design.md`／`docs/superpowers/plans/2026-07-25-regime-detection.md`（Task 5/8＝再検証エンジンは未実装のまま保留）。
  - **⚠️ 実装中に見つかった罠4件（同種の作業で再発しうる）**: ①設計書の式表記 `mean(close[i-200:i])` が実装（当日を含む200本）とズレ＝そのまま凍結すると将来「仕様どおりに直す」名目で窓が1日ずれ全系列が非互換になる→設計書側を実装に合わせた ②**先読み禁止テストは時間方向しか見ない**＝medの窓に当日を混入させてもテストが緑のまま通った（ミューテーションテストで発覚）→時点内の自己参照は別テストで固定 ③`frozen_params` がモジュール定数を無条件に書いており、非既定生成を番人が検知できなかった＝**検知できない番人は無いより悪い**→実際に使ったparamsを渡す方式へ ④`fetch_n225` が `fromtimestamp` を tz無しで呼んでおり実行環境のTZ依存＝同プロジェクトの `build_historical_long.py`/`build_jp_rankings.py` は `tz=utc` 明示＝規約違反→修正。
  - **⚠️ `hypothesis_queue.md` が 17.4KB（予算14KB）で warning**。Q27本文が長いのは意図的（定義を設計書参照にするとハッシュ凍結が効かない）。解消は他Qの退避（`mw declutter`）で。
  - **実測スコープの訂正（下の旧メモは数値が誤り）**: ナビラベルは**233箇所/233ファイルではなく242箇所/223ファイル**。またリモートのContents API対象は**約50本ではなく110本・7レーン**（news 32／signal-lab 29／proverb 21／auto 9／weekly 9／weekly-review 7／その他3）。**ローカルに存在しないクラウド先行ファイルが30本**（`guide-auto-*` 9本など）。
  - **⚠️ 誤爆の罠（重要・単純grep厳禁）**: `50年` で引くと **`250年`（`guide-proverb-mou-mada.html` 10箇所）と `1950年代`（`guide-masters-005`）にも誤ヒット**し、機械置換すると `2150年`／`11950年代` に壊れる。また `generate_market_news.py` の更新履歴「50年チャートを『150年チャート＋投資史年表』へ大幅拡張」は**履歴の記述なので変更禁止**。→ **置換キーは `📈 50年チャート` の完全一致のみ**にすれば全て回避できる（実装済み・破損0件を機械検証済み）。
  - **副次変更（申告）**: `unify_navbar.py --apply` は仕様どおりナビ全体を標準10ボタンへ正規化するため、**ラベル以外の既存崩れ24ファイルも同時に直った**（signal-lab 035-049 が `📈 チャート` と略されていた／weekly系9本に「📖 投資本」ボタン欠落）。
  - <details><summary>着手前の調査メモ（7/25朝・数値は上で訂正済み）</summary>
  - **スコープ実測（7/25朝 grep）**: 文字列「50年チャート」＝**299箇所/249ファイル**。うち**ナビボタン（`class="nav-btn" href="charts.html">📈 50年チャート`）＝233箇所/233ファイル（1ファイル1個）**。残り約66箇所＝フッターのリンク列（`<a href="charts.html">📈 50年チャート</a>`）＋記事本文中の言及＋docs。
  - **手順（既存の決定論ツールに乗せる／新規スクリプトは書かない）**: ①**`unify_navbar.py` の25行目 `("charts.html", "📈 50年チャート")` を150年へ**（ここが10ボタン標準の単一ソース）→`python unify_navbar.py --apply`で guide-*.html 一括 ②**`apply_books_nav_scripts.py --apply`側の対象8スクリプト**＝`generate_market_news.py`(nav 7ブロック＋フッター等で計18箇所)／`generate_youtube_summary.py`／`generate_track_record_page.py`／`build_political_feed_page.py`／`auto_weekly_strategy.py`／`auto_weekly_review.py`／`generate_monthly_report.py`／`auto_indicator_preview.py` ＋ `guides.html`／`about`/`contact`/`privacy` ③`mw check`（NAV_LINKSはhref検査＝文言不問なのでエラーは出ない＝**目視かgrepで残数0を確認するのが検証手段**）→sync→`mw trigger update-market-news.yml`→ライブ確認。
  - **⚠️ 罠3つ**: (a) **6コアHTML（index/charts/vix/calendar/market-health/hot-assets）＋track-record.html＋political-feed.html＋youtube-summary.htmlはSYNC禁忌＝直接編集しない**。生成スクリプト側を直して再生成で反映（ローカルHTMLは再生成で上書きされる） (b) **`guide-signal-lab-*.html`（約50本）はSYNC_FILES外＝クラウド公開レーン**。ローカル編集してもpushされない→**Contents APIで一回限り修復push**が定石（7/21ナビ修復・7/24 anatomy導線と同型。`apply_anatomy_link.py`が手本）。しかも**ローカルミラーはGitHubに遅行**するので、一括編集前に必ずAPIでリモート列挙と突合 (c) `_`プレフィックス（`_gmn_remote.py`:7箇所・`_pub*.html`・`_draft*.html`・`_guides_remote.html`）と`drafts/*`は**ローカル専用/クラウドレーン＝触らない・pushしない**（grepの249ファイルにはこれらが混ざっている）。
  - **判断メモ**: 本文中の「50年チャート」言及（記事の文脈で"50年の長期チャート"と書いている箇所）は機械置換すると文意が壊れる可能性あり。**ナビ＋フッターのリンクラベルだけを対象**にし、本文言及は個別判断が安全。
  </details>

  - **🔜 残る判断事項（オーナー判断待ち・今回は方針どおり手を付けていない）**: `charts.html` 自身の **`<title>`／og:title／meta description が「50年価格チャート」「50年長期チャートを」のまま**（生成元＝`generate_market_news.py`）。中身は既に150年なので**表記が実態とズレている**。ナビが150年・ページ表題が50年という不整合になるため、次セッションで扱うか要判断。他に記事本文の言及が11ファイル（こちらは文意が壊れるので据え置き推奨）。


<!-- 2026-07-26 declutter: Q29 の設計/実行節に引き継いだため退避。 -->
## 【2026-07-26】PEAD Q28＝検定不能でクローズ（当日の詳細記録）

- **⓪-🔬PEAD（決算後ドリフト）＝Q28検定不能でクローズ・Q29再登録が次（7/26 08:58）**
  - **最大の収穫は「調達不要だった」こと**: `drafts/idea-tested-slugs.txt` で PEAD は長く「データ調達待ち」とされていたが、実測すると**材料は全部手元にあった**（`_jq_fins_cache`=3,717銘柄・107列・`DiscDate`/`DiscTime` あり／日足レイク2021-07〜2026-07・両者とも5桁コードで直結合）。**`watch` の他の項目も同じ棚卸しをする価値がある**（真に調達が要るのは 粗利益率＝J-Quantsに売上原価なし／自社株買い＝TDnet／COT＝CFTC の3件のみ）。
  - **イベント表は完成・再利用可能な資産**: `research/_pead_events.py` → `_pead_events.csv` **69,616行**（2021-07-13〜2026-07-13）。受け入れ条件クリア＝**決算集中月が他月の約10倍**（2月13,176/5月13,593/8月12,666/11月12,603 vs 他月904〜3,694）。EAP（決算前ドリフト）も予想修正ドリフトも**同じ表の別の窓を見るだけ**で検証できる。
  - **Q28**：🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
  - **⚠️ 根本原因は検出力の設計不足**。決算は年4回の集中期に固まり fwd60 の窓が同一シーズン内で激しく重なる。ブロック長は重なり以上必要なのに5年で有効日数143日＝原理的に2ブロックしか取れない。**結果を見てから BLOCK_LEN を短くするのは §0-3（TT3のp 0.005→0.593）の罠。Q29 として新規登録すること。**
  - **Q29の設計課題**: 検出力を確保する方法を、**結果を見る前に**構造だけで決める（例＝ホライズンを短くする／`min_ctl`を下げる／リサンプリング単位を「日」でなく「決算シーズン」にする）。候補ごとに有効日数とブロック数は返り値を見ずに計算できるので、**事前登録時に検定成立性を検証してから走らせる**のが正しい順序。
  - **妥当性ガードを実装済み**: `_pead_test.py` の `MIN_BLOCKS=8` 未満は `検定不能`。以後この縮退で「合格」が出ることはない。
  - 設計書/計画=`docs/superpowers/specs/2026-07-26-pead-verification-design.md`／`docs/superpowers/plans/2026-07-26-pead-verification.md`。テスト=`_test_pead_events.py`(28件)/`_test_pead_test.py`(10件)。
  - **⚠️ 実装中に見つかった罠（コーディネータ起因・同種の作業で再発しうる）**: ①**entryタイミングが無検査**＝テストの始値行列を全日同値にしていたため `entry=O.shift(-1)` を `entry=O`（当日始値＝先読み）に変えても26件全緑で通った。**合成データを「都合よく単純」にすると検査したいものが値として区別できなくなる** ②`samedate_diff_p` の戻り値は3-tuple `(推定値[%], p値, 有効日数)`。同ファイルの `block_boot_p`/`cluster_boot_p` は float なので取り違えやすい。**判定に使うのは `est`**＝同日クロスセクション差で、プール平均差はタイミング運を含み誤り ③blowup比較を期間跨ぎで `max(sig)` vs `min(ctl)` にすると別母集団の突き合わせになる（登録文「blowup ≤ 対照」は期間内比較の意）。


<!-- 2026-07-26 declutter: Q29実行節が上位互換のため退避。 -->
## 【2026-07-26】Q29 の設計（検出力を構造だけで確定した手順）

- **⓪-✅Q29 の設計＝事前登録まで完了（7/26 14:29・算出は `research/_q29_power_design.py`）**
  - **やり方の核心**: Q28 の失敗は「結果を見てから BLOCK_LEN を短くしたくなる」状況を作ったこと。だから **リターン列を構造的に読めなくした**上で設計した＝`load_events()` が `fwd60`/`mae60` を落として返すので、以降のコードは値を参照できない（テスト `_test_q29_power_design.py` 15件で検査。ブロック数の定義が `_pead_test` と全格子一致することも検査）。
  - **結果を見る前に判明した制約**: ①**fwd60 は分割日をどこに置いても成立しない**（最も均等な2023-12-31でも train4/holdout4 ブロック・要8）＝ホライズン短縮は不可避 ②縛るのは常に **holdout** ③決算シーズン単位のリサンプリングも不成立（四半期 train13/holdout7）。
  - **⚠️ 最大の落とし穴＝`min_ctl` を下げる案**: 日数は買えるが **母集団がすり替わる**。30→5 で増える332日は決算集中月が**13%しかない**（既存207日は77%）＝閑散期の薄い日が全体の62%を占める別物になる。**「有効日数が増えた」だけ見て緩めてはいけない**。
  - **採った設計**: 3分位・`min_ctl=20`・**fwd10**・`BLOCK_LEN=20`・**分割＝有効日の中央値（実測 2024-02-06）**。→ 有効日284日・**train143日/8ブロック・holdout141日/8ブロック＝両期間で成立**・決算集中月66%。**train/holdout 方式を捨てずに済む＝方法論の変更なし**。効いたのは「分割規則を均等に変える」ことと「fwd60解決を待たなくてよくなり末尾4,018行が使える」こと。
  - **不採用の代案も記録**: ⓐ全期間1本＋前向き検証（fwd20で10ブロック）＝holdoutを失う ⓑデータ待ち（fwd20で分割維持には有効日あと138日≒2.4年）。どちらも採用設計より弱い/遅い。
  - ⚠️ **ブロック数がちょうど8＝下限ぴったり**。再生成して8を割ったら**緩めずに `検定不能` で閉じる**（緩めた瞬間にQ28と同じ罠）。
  - **残作業は1本**: `research/_pead_events.py` に **fwd10/mae10 列を追加**して再生成 → `_pead_test.py` を凍結パラメータで実行。
  - **副次**: Q28 を `hypothesis_queue_archive.md` へ退避（キュー 29.7→24.0KB）。⚠️**退避は見出しごと消すこと**＝`### Q28` のスタブを残すと登録簿が「本文改竄」と誤検知する。さらに**ブロック間の区切り（`---`・空行）を残すと直前のQのハッシュが変わる**（Q25 で実際に起きた）。手順＝①`### Q<n>` 見出しから次の見出し直前まで丸ごと削除 ②区切りを他ブロックと同じ空行1行に揃える ③`_hypothesis_registry.json` に `"archived": 日付` を追記。KPI は 18本（生存8/棄却10）のまま不変を確認。

## 【2026-07-27 退避】SESSION_HANDOFF から移した 7/26 完了9節

- **⓪-📐FXism_Pivot-WK の数式を確定（7/26 22:00・移植自体は不要になった）**
  - オーナーがMT4のマルチタイムフレーム表示をMT5化したいと相談→調査＝画面の見た目は **FXism/GeniusChart の市販インジ（.ex4のみ・Indicators配下は .ex4 99件 vs .mq4 21件でFXism系はソース0）**＝逆コンパイルはせず**ベンダー確認を推奨→MT5版が存在し解決**。`MW_Guardian.mq4`（自作EA・25,880B・作業フォルダとMQL4\Expertsで同一）は移植可能だが**MT5のネッティング/ヘッジングで設計の意味が変わる**点が最大の論点（未着手）。
  - **副産物＝画面の7本の値だけから数式を逆算し 7/7 完全一致で確定**（逆コンパイルなし）。`PP=(H+L+C)/3・R1=2PP−L・R2=PP+(H−L)・R3=H+2(PP−L)・R4=R3+(H−L)・S1=2PP−H・RM=(R1+R2)/2`＝**クラシック・ピボット**（フィボ流/カマリラ流は外れる）。自由度3に7本が乗る＝偶然でない。→ **MT4/MT5なしで手元データから同じ線を引ける＝検証可能な題材**。切り番は❌棄却済みだが週足ピボットは「キリ番でないが実際の反発値でもない合成値・多くの人が見ている」＝事前確率はゼロでない。検算スクリプトは残していないが式は上記で足りる。`mt5/MW_PivotWeekly.mq5`（ローカル・SYNC外）は不要なら削除可。


- **⓪-🧭保留項目29件を棚卸し→「私が消せる6件」を消した（7/26 17:40・`mw check` 警告7→0）**
  - **分類が要点＝29件は4種類の混合**: ①私が今すぐ消せる ②オーナーにしかできない（フォーム入力/取引再開/ワイコフ・柴田の客観化定義/及川の一次出典） ③時間しか解決しない（前向き5本・Q29とQ32の2026-09再チェック） ④**恒久的に解決しない＝正しく諦める**（粗利益率＝J-Quantsに売上原価が存在しない／`samedate_diff_p` の戻り値変更＝14呼び出し箇所で費用>便益）。**「全部解決」を目標にすると②③④が永久に未解決として残りアラート疲れを生む**＝7/26 watch棚卸しの「ブロッカーは3種類あり同じラベルで並べない」の再確認。
  - **P1 道具が嘘をついていた2件**: (a) ナビ警告6件は**全部偽陽性**＝`_`プレフィックス5件（ローカル専用）＋`apply_books_nav_scripts.py`（ナビ"断片"を注入するツールで自分が10ボタンを持つ理由が無い）。`check_site_consistency.py` の §4 に除外を追加（実測で失う検査は `_gmn_remote.py`/`_guides_remote.html` のリモート写しのみ）。(b) `_doctrine_check.py` の状態カウントが**書式テンプレの凡例行を仮説1件と数えていた**（⏳4件と出るのに次候補が3件しか並ばない矛盾）→ `### Q` ブロック内に限定して修正＝**⏳3件**に是正。
  - **P2**: `guide-signal-anatomy.html` に back-to-top 注入（`--dry-run` で対象1件を確認後に適用）→ **`mw check` エラー0・警告0**。
  - **P3 DOCTRINE.md 25.0KB は予算を上げも下げもしない**: 実測＝194行に出典47・アンカー44＝キューと同じ密な知識で削減余地なし。ただし**28KBにハードなerrorがある**点がキュー（天井なし＝鳴りっぱなし）と違う。**黄信号は残し文言をゲージ化**＝「error(28KB)まで残り3.0KB＝知見 約23行ぶん」。
  - **P4**: `min_ctl` 緩めの実行時検出は作らず、**テンプレの「検出力」欄に `min_ctl` の明記を義務化**した。凍結された欄に書いてあれば「結果を見た後に緩めた」ことが一目で分かる＝**ハッシュで守れるぶん実行時チェックより強い**。
  - **⚠️P5 閾値が2箇所にあった（発見・修正）**: `mw declutter` は `declutter_audit.py` に**別の閾値表**を持っていて、`_doctrine_check.py` だけ 14→36 に直した結果**同じ警告が別経路から鳴り続けていた**。→ `DOC_LIMITS_KB` を `_doctrine_check` からの import に変更（`_`プレフィックスでクラウドに無いため fallback だけ数値を持つ）。**検査を直すときは「同じ数字が他にも書かれていないか」を必ず確認する**。declutter 6→5件。


- **⓪-🧹declutter＋キュー予算の決着（7/26 16:05→17:10・オーナー承認済み）**
  - Q30/Q31 を `hypothesis_queue_archive.md` へ退避（登録簿に `archived` 追記）。**キュー 38.3→27.0KB**。ハッシュ違反ゼロ・KPI も20本/生存8/棄却12のまま維持。
  - **🔍 推奨②（事前登録と設計分析の分離）は前提が崩れたので不採用**。9ブロックを実測（20.8KB／ヘッダ8.6KB）し、コミットメント欄以外を機械分類すると「設計分析60%・Q29だけで6.08KB」と出たが、**Q29を実読すると中身は事前登録の証拠だった**＝結果未参照で実測した制約5点・変種の全列挙（＝分母）・不採用にした代案・既知の限界の開示。**外出しするとハッシュが守るべき当のものが外れる**。Qブロックが大きいのは冗長だからでなく正直だから。
  - **→ 採った策＝①予算を実態に合わせる（`QUEUE_WARN_KB` 14→36・固定オラクルの緩和なので理由をここに記録）**。14 は「1件1.3KB」時代の設定で恒久超過＝鳴りっぱなしの警告は他の警告も殺す。36KB＝新Q約5本ぶん＝1作業サイクルで到達＝**行動可能な警告**（鳴ったら閉じたQの退避で応じる）。
  - **②の生きている部分だけ実装**＝`- 設計メモ:` を `_MUT`（ハッシュ対象外）に新設し、実装手順/テスト件数など**約束でない記述**の置き場にした（長ければ `research/_qNN_design.md` へ）。⚠️既存が使う `- 実装メモ:` は**追加してはいけない**（Q29のハッシュが変わる）。テンプレに🔒「証拠4種はブロック内に残す・長いからと削らない」を明記。
  - **オーナー判断が要る**: このままだと番人が**恒久的に警告を出し続ける**＝アラート疲れで他の警告も見なくなる。選択肢＝①閾値を上げる ②**事前登録（ルール/基準/凍結パラメータ＝ハッシュ固定の約束）と、設計分析の記述（検出力の表・罠のメモ）を分離**し、後者は `research/_qNN_design.md` へ出す ③現状維持。**②を推奨**（チェックの意味を保ったまま詳細も残せる・今後の登録から適用）。**閾値の変更は固定オラクル側なので私からは触っていない。**


- **⓪-Q31 EAP 決算公表前ドリフト（7/26・詳細は手元）**: 🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
  - 先読み防止＝前年同期実績+364日で予想発表日を作る（実績日は信号に使わない・±5日以内89.1%）。成果物＝`research/_q31_test.py` / `_jp_trading_calendar.json`。

- **⓪-❌Q30 COT逆張り＝棄却（7/26・詳細は `hypothesis_queue_archive.md` と DOCTRINE §3）**: 合格0/4。**符号が期間で反転**（train〜2015は全て負／holdout2015〜は全て正）＝**分割が誤採用を止めた実例**。検定は成立した上での棄却。`_cot_weekly.csv`（8資産9,741週・CFTC公開APIはキー不要）は再利用可。
  - **🔒 先読み防止の型（イベント系で再利用）**: 公表遅れのある指標は「集計日+N日より後に始まる最初のバー」をエントリーにし、**実測ラグが閾値未満なら書き出しを中止**する検査をコードに内蔵する。
  - **⚠️ 事前登録簿の罠3つ**: ①**`- 補遺:`/`- 履歴:` は1行で書く**（折り返すと継続行がハッシュ対象に入り改竄判定） ②**Qブロックの挿入/削除で隣の区切り（`---`）が変わりハッシュがずれる** ③**`[src: ...]` はプロジェクト直下から解決**＝research配下なら `research/xxx.json`。
- ⚠️ **raw.githubusercontent はCDNキャッシュで数分間 古い内容を返す**（クエリ付与でも回避不可）。**書き込みの反映確認は Contents API で行う**（読み取りは raw で可）。7/26 の #049 記録補正で確認。

- **⓪-🚫Q29 PEAD第2版＝検定不能でクローズ（7/26・全文は `hypothesis_queue_archive.md` / SESSION_ARCHIVE.md）**
  - 有効日278日・train140/holdout138 → **ブロック 7/7（要8）**。設計時予測8/8を外した原因＝見積もり器が**末尾のホライズン未解決分を数えていた**（修正済・回帰テストで 278/140/138/7/7 をロック）。効果量と p は手元だけ（🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/））。
  - **⚠️ここが今日いちばん大事な判断**：`min_ctl` を下げれば成立した（15→9/9・10→10/10）。**だが効果量を見た後の操作＝Q28と同じ罠**で母集団も閑散期側へすり替わる（30→5で増える332日は決算集中月13%のみ／既存207日は77%）。**やらなかった。**
  - **事前コミット**＝設計も基準も変えず、**有効日282日到達時に1回だけ再実行**（目安2026-09）。**毎月試すのは optional stopping なので禁止**。その1回でも8未満なら恒久クローズ。

- **⓪-✅watch 10件の棚卸し＝完了（7/26 14:10・全証拠は `research/_watch_audit_2026-07-26.md`）**
  - **結論＝「データ調達待ち」で止まっている項目は実質ゼロ**。止めていたのは調達ではなく着手判断。事前の見立て「真に調達が要るのは粗利益率・自社株買い・COTの3件」は**2件が外れ**だった。
  - **着手可4件**＝EAP／管理先物型TF／オールウェザー（月次4資産が20〜26年：^GSPC 1984-12〜・^TNX 1985-01〜・GC=F/CL=F 2000-09〜・TLT 2002-08〜・DBC 2006-03〜）／COT（CFTC公開API・**キー不要**・1986-01〜週次133列）。**近似のみ可1件**＝自社株買い（TDnet公表日は無いが `TrShFY`82.7%＋`DiscDate`100%で"実行の開示後"を観測＝別仮説）。**恒久的に不可1件**＝粗利益率（107列に売上原価/粗利が本当に無い）。
  - **⚠️ 持ち帰り**: 「調達待ち」は**主張であって観測ではない**。状態として書いた時点で誰も再確認せず固定される。ブロッカーは①恒久的に不可 ②1回の作業で外れる ③判断待ち の3種類があり、**同じラベルで並べない**（7/26夕の保留29件棚卸しでこの原則を再適用）。
  - **副次修正**: `🚫検定不能` を凡例に新設（`❌棄却` にすると生存率KPIが歪む＝`_doctrine_check.py` は ✅🛡/❌/📊 しか数えないので🚫がどこにも入らないのが正しい）。クローズ済みQが「次候補」に出続ける問題を解消。


- **⓪-✅autopublish の topicキュー補充＋枯渇の番人＝完了（7/26・全文は SESSION_ARCHIVE.md【2026-07-26 完了】節へ退避）**
  - #3は誤検知（ライブは既に150年表記／手元の `charts.html` が5/6生成の古い成果物＝**生成物のローカルコピーで判断しない**）。#4は仕様どおりの枯渇＝24/24公開済み。**#25〜#39の15件を補充**（既存199記事に機械突合しRED 0件）＋番人 `check_automation_health.py` §⑤（未公開<5でIssue・テスト12件）。
  - **⚠️ 記事系routineの指示を書くとき必読**: クラウドの routine は **`research/` 配下や `_` プレフィックスのローカル専用ファイルを読めない**＝独自実測値を本文に書けと指示すると**出典を確認できないまま数値を書く**。キュー冒頭に「独自数値は公開済みページの引用に限る」を明記済み。

<!-- 2026-07-26 declutter: 7/25完了節4件（ナビ文言150年／PEAD Q28クローズ／レジームオラクル稼働／期限確認2件）は
     SESSION_ARCHIVE.md の各【完了】節に全文あり（L1378/L1427/L1401/L1392）。以下は再利用する教訓だけを残した圧縮版。 -->


- **⓪-✅完了4件の要点だけ（7/25〜7/26・全文は SESSION_ARCHIVE.md）**
  - **ナビ文言150年化**（242箇所/223ファイル・sync 242/0）: ①一括置換のキーは **`📈 50年チャート` の完全一致**に限定（`50年` の素朴なgrepは `250年`/`1950年代` を `2150年`/`11950年代` に壊す） ②`generate_market_news.py` の更新履歴中の「50年チャートを…へ拡張」は**履歴の記述＝変更禁止** ③sync の🚫staleは `--force` を直に叩かず**リモート最新に自分の編集を乗せ直す**。ツール=`_relabel_remote_push.py`/`_relabel_api_targets.json`/`_relabel_live_state.py`
  - **⚠️環境**: `api.github.com` だけ TCP443 到達不能になる時間帯がある（`github.com`/`raw`/ライブは正常）＝**進捗実測は raw・書き込みは窓が開いた瞬間**
  - **PEAD Q28＝🚫検定不能でクローズ**（材料は全部手元にあった＝「調達待ち」は誤り。`research/_pead_events.csv` は再利用資産）。**⚠️実装の罠3つ**＝①合成データを「都合よく単純」にすると検査したいものが値として区別できない ②`samedate_diff_p` の戻り値は3-tuple `(est, p, 有効日数)`・判定は `est`（同ファイルの `block_boot_p` は float なので取り違える） ③blowup を期間跨ぎで比べない
  - **レジーム転換検知オラクル＝稼働**（4状態・`mw evolve` 表示・現在 UP_HIGH・テスト21件）。**凍結パラメータの変更は修正でなく新Q番号での再登録**（`_doctrine_check.py` が `frozen_params` を検査）。Q27第1段は着手条件待ちで未実行
  - **期限到来の確認2件＝両方クリア**（#050にチャート風図解あり＝7/24のプロンプト改定は初適用回で機能／REVIEW.mdの🚩は新規なし）
## 📎 運用メモ

- 作業フォルダ: `C:\Users\info0\OneDrive\デスクトップ\新しいフォルダー` ／ GitHub: `invest-ai-info/marketwatch-ai`(main)
- 運用は **`python mw.py <cmd>`** が単一入口（check / publish / sync / **deploy [--trigger]** / trigger <wf> / status [wf] / **issues** / **audit** / routines）。`mw routines` で全 routine ID 一覧。
- 🆕 **ループ・エンジニアリング土台（2026-06-23・決定論コマンド＝トークン0）**：②`mw issues`＝open health-check/automation-health Issue 一覧（トリアージの土台）。③`mw audit`＝guide記事の改善候補スコア化（desc短/本文短/内部リンク少/JSON-LD無）。**判断部分だけ上限付き `/loop` でモデルに渡す**設計。`/loop` レシピ＝②「mw issues→最大3件診断＋提案(自動適用しない)→STOP」／③「mw audit→最弱を1本改善→白確認→publish、最大3本/回、score≥2が尽きるかで停止」。**🔑調査結果（2026-06-23）＝audit最弱11件は全部すでに `noindex,follow` 済み**（週次振り返り/週次戦略/月次の自動生成は薄ページAdSense対策で既にインデックス除外＝`auto_weekly_review.py`:287 / `auto_weekly_strategy.py`:378 / `generate_monthly_report.py`:291）＝**AdSense薄コンテンツ対策は完了済み**。よって `mw audit` を **noindex対応**に改修（noindex薄ページは別枠カウント＝改善対象外）→**インデックス対象81件中 改善候補0件＝公開コンテンツは健全**と確認。底上げ不要。
- 🆕 **`mw deploy`（2026-06-23）＝自己修復デプロイ（決定論・モデル不使用＝トークン0）**：sync を ❌throttle 時に backoff して**最大5回**再試行・🚫staleは即エスカレ・成功/上限/合計15分で必ず停止→任意で workflow 起動(`--trigger`)→ライブ200検証。上限は `mw.py` の `DEPLOY_*` 定数で固定＝構造的に永久ループ不能（今日の api.github.com throttle 手動リトライを自動化）。
- 同期は `python sync_to_github.py`（＝`mw sync`）。staleガードに 🚫 されたら「先に最新を取り込む（reconcile）」か、意図的なら `--force`。workflow 手動起動は `mw trigger <wf.yml>`。**ローカルは UTF-8 強制**：`$env:PYTHONUTF8="1"`（PowerShell）。
- routine 操作: schedule スキル → `ToolSearch select:RemoteTrigger` → RemoteTrigger（list/get/update/run）。クラウド routine（`signal-lab-daily`／`news-daily-auto` 等）はこれで管理。
- ⚠️ ローカルは GitHub と未同期なことがある（OneDrive）。**真の状態は GitHub／ライブを見る**。token は `market-news-config.json`(.json)。
- ユーザー北極星：投資家全体の底上げ／サイト・SNS 年収1000万／個人投資成績 年収1億。



## 2026-07-27 退避（SESSION_HANDOFF の 7/27 完了節6本）

> 退避理由＝HANDOFF が予算30KBを大きく超過。全て決着済みで、結論は DOCTRINE §0-11/§0-12 と
> `research/hypothesis_queue_archive.md` に結晶化済み。ここは経緯の保存用。

- **⓪-💰Q42/Q43 コスト構造＝「攻め」から「コスト」へ問題を移した2本（7/27・全文は `hypothesis_queue_archive.md`）**
  - **発端**＝オーナー「攻めの検証は全滅。どうしたら期待値でプラスになるのか。アイデアが枯渇した」→ **26本の仮説はすべて『どのシグナルが勝つか』を訊いており、『1回のトレードがいくらかかるか』を訊いたものが1本も無い**と気づいた。
  - **Q42（20年BT・3足共通のFX4銘柄・N=15,225）＝❌棄却だが手がかり**: 時間足×期間の交絡を**母集団の限定で構造的に除去**（Q34/Q35で見つけた罠の再適用）。1h グロス+0.0252/コスト0.0531R/ネット−0.0279/**倍率0.71**／**4h +0.0486/0.0264R/+0.0222/倍率2.77**／1d **−0.1256**(勝率36.9%)/0.0094R/−0.1350。4h vs 1h 差+0.0501 **p=0.083**・両期間下限マイナス＝**手がかり止まり**。
  - **Q43（ライブ・両レーン共通18銘柄・N=1,881）＝❌棄却＝ライブでは再現しない**: 1h グロス−0.0093/ネット−0.0757/**倍率−0.21**／4h グロス**−0.0169**/ネット−0.0485/**倍率−0.81**。差+0.0273 **p=0.659**。**🔑ライブでは両レーンともグロスが負＝倍率がマイナス＝コストをいくら下げてもプラスにならない**。4hが有利に見えるのは**コストが安いからだけでグロスはむしろ悪い**＝Q42と機序が違うので「両方一致」とは読めない（§0-6）。⚠️登録時に**出目の既見を明記**した非盲検テスト（Q16の前例）。
  - **🔑 副産物が本体を上回った（探索・判定ではない）**＝2レバーの組み合わせ実測。**現状のネットは −0.0605 CI[−0.120,−0.001]＝全域マイナス**（統計的に検出できる負け）→ **守り6ゲートでグロスが −0.0106→+0.0241 に転換** → **さらに1hに絞ると 勝率44.6%・グロス+0.0400・ネット−0.0112**＝**損益分岐43%を勝率が上回り、残差は0.0112Rのみ**。⚠️ゲート後に4hへ絞ると**悪化**する（グロス+0.0034）＝4h案は完全に否定。
  - **📌 結論＝問題が「攻めのエッジ探し」から「コスト22%削減」に変わった**。グロスは既に足りている。**Q44として事前登録＋前向き検証が必要**（現状はCI[−0.125,+0.102]・68日・N617の探索）。並行して**実務側**＝業者の実スプレッド取得・高スプレッド銘柄（`SI=F` 0.08%／`CL=F` 0.05%）の除外。
  - 成果物＝`_q42_cost_timeframe.py`／`_q43_live_timeframe.py`／各summary.json。**コストは必ず既存の `signal_lab_sweep.cost_r_of` を import**（7/27に自作フラットモデルで誤った経緯あり）。

- **⓪-🧱建玉・出口・損切り規約の連続検証 Q38/Q39/Q40/Q41（7/27・オーナー提案4本を全部回した）＋Q35の3件をトラッカー登録**
  - **Q38 分割エントリー（打診1/3＋旧SL位置で2/3）＝❌棄却**: 期待値は**変わらない**（グロス −0.0120 vs ベースライン −0.0130）。内訳が全て＝勝ち42.3%で利益が1/3に減り(−0.889)、下落継続50.8%で損失が減り(+0.338)、逆転6.9%で大勝ち(+2.962)＝**3効果がほぼ完全に相殺**。逆転率12.0%は事前算術の損益分岐22%を下回るが、見落としていた「下落継続でも−1.000R→−0.662R」が補った。🔑**ただしリスク圧縮は本物**＝標準偏差1.153→**0.760(−34%)**／最大DD 59.3R→**44.9R(−24%)**／最悪1トレード −1.000→**−0.667**／勝率42.3→49.4%。⚠️**Sharpeは悪化**(−0.0113→−0.0158)＝**期待値が負のとき分散を下げても負け方が安定するだけ**。→ **価値の実現形は「正のエッジに適用して同じDD許容で約1.5倍サイズ」の1つだけ**。
  - **Q39 R:R≥2選別＋分割＋「追加できたらEで利確」＝🚫検定不能 → Q40で決着**: オーナー仮説「目標を近づければ到達率が上がる」は**実測で確認**（Q38の12.0%→**23.7%**）。だが追加分岐は**0.833R賭けて0.667R取る**＝損益分岐55.5%。**1時間足では同一バー順序の上下界(32.2〜63.5%)が55.5%を跨ぎ判定不能**→🚫。
  - **Q40 15分足で決着＝❌棄却**: 15分足（`_all15m_prices.json`・2026-05-01〜07-27＝母集団100%被覆）で上下界が **36.3%〜52.7%＝丸ごと損益分岐の下**→**判定可能になり答えはNo**。どの順序仮定でも届かない。
  - **Q41 損切り規約（触れたら/終値/ヒゲ許容）＝❌棄却・現行touchが最良**: オーナー指摘「0.1pipでも切るのは硬すぎ、下ヒゲは戻りのサイン」を検証。全1,954件で **close −0.0299／W0.3 −0.0319／W0.5 −0.0299／W0.7 −0.0293＝全部現行より悪い**。**⚠️裾が壊れる**＝最悪 **−1.00R→−8.52R**、`<−1.5R` 0.0%→**5.0〜5.8%**。機序＝**逆指値は損失を構造的に1Rで打ち切るが、終値待ちはその保証を捨てる**。**ヒゲ許容はWをどう動かしてもほぼ無変化＝ヒゲの長さは回復をほとんど予測しない**。
  - 🔑 **Q41の最大の価値＝Q40の副産物（終値基準が+0.20R良い）を覆したこと**。あれはRR≥2の648件・別の建玉構造での**6アーム内部比較＝探索**で、登録時に「合否に使えない・全シグナルで別Q検証が必要」と明記した手順どおり検証したら**符号が逆**。**探索の出目を採用しない規律が誤採用を1件止めた実例**。
  - ⚠️ オーナー提案（ピンバー/ダマシ）が否定されたのは「**既存ポジションの損切りを見送る**」用法のみ。「**ピンバーを新規エントリーのシグナルにする**」は別物＝及川手法①③でありエンジンへの検出実装が先（Q10と同じ壁）。
  - **✅ Q35の新規3件を前向きトラッカーに登録**（`signal_lab_tracker.py` の SEED＝12件に。**トラッカーJSONはSYNC禁忌でクラウド管理なのでSEED経由が正しい経路**）＝`bb_lower_1d_gate`(BB下限タッチ日足・回避)／`jpyfx_rsimid_gate`(JPYクロス×RSI中立帯・回避)／`long_up_above_edge`(ロング×上昇×MA両線の上)。**registered_at=2026-07-27＝遡及しない**。⚠️**`signal_lab_tracker.py` は SYNC入りなので、クラウドに反映するには push が必要**（本日は sync 未実施）。
  - 成果物＝`_q38_scale_in.py`／`_q39_rr_scale.py`／`_q40_granularity.py`／`_q41_stop_rule.py`／各summary.json／`_all15m_prices.json`（19銘柄15分足7.7MB）。**再生エンジン `_q36_replay.py`（自己点検99.8%）が全部の土台**＝今後の出口・建玉研究で再利用可。

- **⓪-🚪Q36 出口ルールは固定ATRを超えない＝❌棄却（7/27・オーナー問い「入り口でなく出口では」への回答）**
  - **経緯**＝オーナー問い「テクニカルは存在する以上意味があるはず。勝っている人はどう使っているのか。**入り口でなく出口戦略として有効活用するしかないのでは**」→ 実測で盲点と判明＝エンジンは全シグナル一律の固定値（SL=ATR×1.5/TP1=ATR×2.0）で、**出口を変えた検証がゼロ**だった。
  - **前提の実測**＝MFE/MAEをR換算すると **負けの46.2%が一度は+0.5R以上の含み益**（28.3%が+0.75R・14.3%が+1.0R・TP1到達は1.9%）＝**出口に余地は実在する**。ただし MFE/MAE は最大値のみで**順序が無い**（勝ちの40.9%も0.5R以上逆行）＝記録だけでは可否判定不能 → **バー再生**へ。
  - **🔑 再生エンジンの自己点検を関門にした**＝19銘柄の1時間足(730日・`_all1h_prices.json`)で再生し、**記録済み勝敗との一致率 99.8%（1944/1948）**。不一致4件は全て「同一バーがSLとTPの両方を含む」既知の曖昧ケース。**再現できない再生で出口を語らない**という順序を守った。
  - **結果＝18ルール中 合格0本**（ベースライン平均R −0.0130）。最良は 時間切れ12h **+0.0086・q=0.86＝非有意**。**逆に「利益を守る」系が有意に悪化**＝建値ストップ@0.5R **−0.1016 CI[−0.144,−0.059] q<0.0001**／トレーリング1.0ATR −0.0944／同1.5ATR −0.0902／建値@0.75R −0.0833／建値@1.0R −0.0650／トレーリング2.0ATR −0.0574／部分利確50%@1.0R −0.0332。**7本すべて train/holdout 両方で下限マイナス＝頑健**。コスト控除すると約定回数の多いこれらはさらに不利＝**netでも結論不変**。
  - **機序**＝勝ちの40.9%も途中で0.5R以上逆行するので、建値ストップは負けを救う以上に**勝ちを刈る**。算術も 勝ち1本を刈ると−1.333R／負け1本を救って+1.0R＝割に合わない。
  - **⚠️ 最大の限界（次段の設計に直結）**＝**ベースライン自体が平均R−0.0130＝ほぼゼロ期待値**。**エッジの無いエントリーは出口では作れない**（分散が減るだけ）という構造が効いている可能性が高く、本Qはそれを排除していない。→ **自然な次段＝エントリー側にエッジがある部分集合（§1昇格エッジ＝押し目反転買い×上昇トレンド等）に限定して同じ18ルールを回す。宣言グリッド外なので別Q番号で登録すること。**
  - 成果物＝`_q36_fetch.py`／**`_q36_replay.py`（再生エンジン・自己点検99.8%＝他の出口研究で再利用可）**／`_q36_exit_sweep.py`／`_all1h_prices.json`（19銘柄1h・23.5MB）／`_q36_summary.json`。全文は `hypothesis_queue_archive.md` の 2026-07-27 退避節。

- **⓪-⚪B2信頼度スコアは「反転」ではなく「無反応」だった＋⚠️ローカル signals-log を読んだ私の誤診を訂正（7/27）**
  - **経緯**＝Q35で「記録済みなのに未検証の次元」を洗い出し、`confidence` が CLAUDE.md に「**HIGHのみ参照**」と運用ルール化されているのに検証形跡ゼロと判明→監査した。
  - **⚠️ 最初の測定は誤り（記録として残す）**＝ローカル `signals-log.json` を読んだが、これは **Actions が GitHub側で生成する SYNC禁忌ファイル**で、ローカルの写しは **2026-06-18 で止まっていた**（1,028件/5-20〜6-18＝**真の2,720件の38%**）。その1か月窓では「HIGH −0.263 CI[−0.422,−0.105]・順張り−0.121・精鋭−0.222」と**劇的な反転**が出たが、**フルデータで全部消えた**。引き継ぎにも auto-memory にも「真の状態はGitHub／ライブを見る」と書いてあるのに違反した。→ 監査スクリプトの既定を**GitHub raw取得**に変更済（`--log` を渡した時だけローカル）。
  - **正しい結果（GitHub raw・決済済み1,948件・週末閉場除外後・2026-05-20〜07-27）＝スコアは discriminate していない**: **HIGH N=250 42.8% avgR−0.001 CI[−0.153,+0.150]／MID N=757 41.1% −0.041／LOW N=903 43.2% +0.008**＝損益分岐43%に対し3群とも41〜43%で**横一線・CIは全部0を跨ぐ**。score別も単調性なし。**つまり有害ではなく無益**。「HIGHのみ参照」は損をさせてはいないが、仕事もしていない。
  - **要因別で CIが0を跨がないのは2つだけ**＝**`FX 強弱順張り` N=332 34.6% −0.192 CI[−0.349,−0.035]**（明確にマイナス）／`反転検知あり` N=413 38.5% −0.102 CI[−0.199,−0.004]（ぎりぎり）。**トレンド順張り(+0.004)・逆張り(−0.040)・ティア精鋭(+0.017)・回避(−0.024)は全部ほぼゼロ**＝当初の「符号が逆」説は成立しない。
  - **🔑 ただしコードが依頼した検証は未実行のままだった点は有効**（`generate_technical_alerts.py` L2340）＝ティア補正の根拠「過去304件で avoid−0.248<neutral−0.093<good+0.364<**elite+0.758** と完全単調」＋「⚠️前向き検証段階…単調を保つかライブで検証できる」。フルデータ実測＝**精鋭+0.017 / 回避−0.024＝単調性は無く、elite+0.758 は影も形もない**（実装根拠は再現しない）。**加点の正当性は失われているが、実害も無い**（スコア自体が無反応なので）。
  - **📌 オーナー判断（急がない）**＝①ティア補正と `_build_confidence_block` のHIGH/LOW文言は、根拠が再現しない以上いずれ整理したい ②`CLAUDE.md` の「HIGHのみ参照」は実態に合わないので記述修正。**配信可否は `filter_send_email` が独立制御なので歪んでいない**＝緊急性は無い。エンジンは触っていない。
  - **再現＝`python research/_confidence_audit.py`**（既定でGitHub rawを取得・label/score/tier/要因の4表。統計は `signal_lab_sweep.cluster_stats`、週末除外は `is_weekend_closed_fire` を import＝どちらも二重実装なし）。
  - **⚠️ 持ち帰り（他の分析にも効く）**＝**ローカルの `signals-log.json` で分析してはいけない**。同様に `technical-alerts-history*.json`／`signal-lab-tracker.json` 等のSYNC禁忌ファイルも**ローカル写しは古い**。Q21/Q25等の過去分析がローカル読みだった場合は母集団が違う可能性があり、要確認。

- **⓪-🎯Q34 レジーム条件付きスイープ＝❌棄却（7/27・オーナー問い「どの場面でどう使うか」への20年での回答・DOCTRINE §0-11 に結晶化済み）**
  - **オーナー方針（7/27）**＝「素の指標がそのまま効かないのは当たり前。**どの環境で・どういう時に・どう使うか**を追求せよ」。→ 実測でボトルネックを特定＝環境系2次元（`environment` A〜D／`risk_regime`）は**20年BT 43,928件に1件も記録が無く**、ライブ決済済み838件でしか測れていなかった（sweepのコードL147の注記が事実と確認）。一方 Q27 の凍結レジームオラクルは 2004-08〜2026-07 の5,412日ぶんあり、日付結合で**43倍のN**が得られると分かった。
  - **実装**＝固定オラクルに新次元 `regime4` 追加（**既存 `regime`＝ライブRISK_ON系とは別キー**＝語彙が違うものを同キーに入れると既存仮説の母集団が汚染される。Q23と同じ理由）。オラクルはレコードのフィールドを読むだけ＝**ローカル専用ファイルに依存させない**（クラウドroutineは research/ を読めず挙動が割れるため）。後付けは `_regime4_annotate.py`。**先読み防止＝発火日より厳密に前の最新確定値**（オラクルは当日終値で確定・翌営業日から有効）。テスト `_test_regime4_dim.py` **16件PASS**＋既存 news 10件/Q23 9件も再実行してPASS。
  - **結果＝train 141セル評価 → FDR通過8本 → holdout生存0本**。⚠️8本は独立でなく**7本が `UP_HIGH` の入れ子＝実質1発見**で、**全て符号反転**（UP_HIGH単独 +0.115→**−0.035**・holdoutのNはtrainの5倍＝「消えた」でなく「反転が精度よく測れた」）。さらに**4状態すべてが期間で符号反転**（UP_LOW −0.004→+0.026／DOWN_LOW −0.073→+0.084／DOWN_HIGH −0.041→+0.000）＝**守りの読み筋も無い**。
  - **⚠️ これは設計の失敗ではない**＝対照は適格（どのレジームかは発火前に市場データだけで決まり勝敗と無関係＝Q33で追加した検査を通過）・検出力も潤沢（holdout>train）。**仮説そのものへの答え。**
  - **🔑 結晶化（DOCTRINE §0-11）＝条件付けは「構造」には効き「相場つき」には効かない**。①構造条件（銘柄群/方向/シグナル型/MA位置/RSI帯）は 20年 train→holdout で**11本が同方向再現**（`_state_sweep_bt.json`＝7/20の既存sweep。例: `rsi=買われすぎ×trend=上昇` +0.176→+0.151、`macd_golden×ma=両線の下` +0.140→+0.167、`other_fx×逆張り` −0.176→−0.184＝回避）。②時変の環境条件は再現しない（Q34）。→ **「今どういう相場か」でルールを切り替える設計はしない。切るなら「何を・どちら向きに・どの型で」の構造側で切る。**
  - 📌 **Q27（棄却棚のレジーム条件付き再検証）の期待値が大きく下がった**＝レジーム条件付けで蘇る見込みが薄いと実証。着手条件の再評価が要る。
  - 📌 **`environment`（環境警戒A〜D）の20年復元は保留**＝VIX履歴・指標カレンダー・危機キーワードを揃え直す別プロジェクト規模で、レジームと違い凍結オラクルが無い。Q34が全滅した以上**優先度は下がった**（オーナー「お任せします」で保留を選択）。
  - ⚠️ **DOCTRINE.md が 26.3KB＝error(28KB)まで残り1.7KB＝知見 約13行ぶん**。次に結晶化する前に §3 のスタブ化/退避が要る。
  - **✅事後の頑健性確認（7/27・Q35で発見した交絡を潰した）**＝BT3本を束ねると **train(〜2021)は100%が日足・holdout(2021〜)は1h49%/4h35%/1d16%** で、**splitが時間足と交絡している**（fx/4hのBTは2023年からしか無いため）。「符号反転はレジームでなく時間足構成の変化では?」を検証→**tf=1dだけに限定しても符号反転は4/4のまま**（UP_HIGH +0.115→−0.062／UP_LOW −0.004→+0.050／DOWN_LOW −0.073→+0.181／DOWN_HIGH −0.041→+0.004）＝**§0-11 の結論は交絡では説明できない**。
  - ⚠️ **Q34の既知の不備2点（結論は変わらないが記録）**＝①`_q34_regime_sweep.py` は**週末閉場発火を除外していない**（Q35で標準化した処理より前に書いたため。該当は全体の13%＝5,333件）②`signals-log-backtest-fx.json` は他2本より検出器が3種少なく（`support_bounce`/`double_bottom`/`double_top` 欠落）**6/16で止まっている**（他2本は7/19再生成）。→ **BT3本の再生成タイミングを揃えるのが宿題**。
  - 成果物: `research/_regime4_annotate.py`／`_q34_regime_sweep.py`／`_q34_summary.json`／オラクルの `regime4` 次元（**他の仮説でも再利用可**）。

- **⓪-📐Q33 週足ピボット＝🚫検定不能でクローズ（7/27・全文は `hypothesis_queue_archive.md` の 2026-07-27 退避節）**
  - **手順は正しく回った**＝①手元15分足は Yahoo 上限60日＝**11.4週**しか無く週足ピボットには使えないと実測 →②1時間足730日を新規取得（9ペア×**145週**＝`_fx1h_prices.json`）→③**着手前に検出力を実測**（145ブロック・厳密マッチ2,634組）→④事前登録 Q33 →⑤検定。
  - **④の途中で自分の設計ミスを1件、結果を見る前に発見・是正**＝プラセボを `+0.10×レンジ` の片側にしか置いておらず「ピボットか否か」でなく「その水準より上か」を測る方向交絡になっていた（±両側へ修正）。
  - **⑤の結果＝登録した合格基準を字面上クリアした（train下限+0.0032／holdout下限+0.0139・水準別もR1/R2/S1/RMがFDR有意）。だが事後診断で棄却した。**
  - **理由＝対照が結果の下流にあった**。プラセボが比較に入る条件は「タッチされたか」だが、それは測りたい結果（価格がどこまで行ったか）そのもの。観測が自動的に2群に選別される＝**非対称群(N=696・当たったのは中心寄りプラセボばかり=上方向536/552が`−`)＝価格が実水準の直後で止まった週**（差+0.0744）／**対称群(N=1859)＝突き抜けた週＝ピボットが効かなかった週**（差-0.0027・CI[-0.0103,+0.0053]・p=0.51・train/holdoutで符号が割れる）。加重平均 `(696×0.0744+1859×(-0.0027))/2555 = +0.0183` が主効果と**完全一致**＝効果の出所はサブセット選択のみ。**距離交絡は別途潰した**（プラセボ内 rej~dist の傾き-0.00092＝距離差+0.0066が説明できるのは主効果の**0.0%**）。
  - **⚠️ ここが今日いちばん大事**: この罠は**検出力・train/holdout分割・BH-FDRのどれでも捕まらない**。合格基準を満たしたまま通過する。→ キュー冒頭のテンプレ節に 🔒**「対照が結果の下流にないか」を登録前に1行で説明する**を追加した。**判定法＝「対照が観測に入るかどうかは、結果を知らなくても決まるか？」**。同日クロスセクションがこの罠に強いのは対照の存在が結果と無関係に決まるため。
  - **⚠️ 及川手法そのものは検定していない**（登録時に限界(a)として開示済み）。一次資料 `research/oikawa_fxism_methods.md`＝**5分足執行・決済20分以内**。**20分の反応は1時間足では原理的に見えない**＝切り番検証の「1d粒度でザラ場反発は不可視」と同型の盲点。1日足20年（16,221決済）を流用する案はこの盲点を相続するので不採用にした。**本当に及川手法を検定するには分足の長期データ調達（HistData等）が要る＝オーナー判断待ち**。
  - **Q34の設計方針（未登録・着手前チェックからやり直す）**＝タッチを条件にしない分布検定。例＝週の極値（高値/安値）が実ピボット近傍に集まるかをプラセボ水準群と比べる（対照の存在が結果に依存しない）。
  - 成果物: `research/_pivot_wk_fetch.py`／`_pivot_wk_common.py`（水準定義・タッチ判定・有効週を1本化＝検出力と検定が同じ関数を呼ぶ／`with_outcome=False` 既定で着手前チェックは結果を覗けない構造）／`_pivot_wk_power.py`／`_pivot_wk_test.py`／`_q33_summary.json`。全て `_` プレフィックス＝ローカル専用。



---

## 【2026-07-28 退避】7/26 完了節3本（SESSION_HANDOFF.md より）

> 退避時に、本文へ埋もれていた未解決2件を SESSION_HANDOFF の宿題 #7 / #8 へ昇格させた
> （①🔴黒の非公開受け皿が未実装 ②weekly-trade-review が MY_TRADING_RULES の旧版を読む）。

- **⓪-🔒コンプラ「公開しない」が実は公開だった＝SOP3本を修正（7/26 18:30・全文は auto-memory `project_marketwatch_compliance`）**
  - リポジトリは **public**（API実測 `private=False`）で `raw.githubusercontent.com` から **`drafts/` 配下が認証なしで読める**（REVIEW.md 88.6KB／PROVERB_LEDGER 8.9KB とも HTTP 200）。**サイト側の `noindex` と robots.txt は GitHub には効かない**。SOPには「エスカレした本文を保存してpush」と明記されていた＝黒判定が出た日に本文が公開される設計だった。
  - **実害はゼロ**＝🚩9件（REVIEW 4／PROVERB 2／NEWS 3）を分類したら**全部が手続き・技術理由**（EXIT=1／数値不整合／既存記事との重複）で**法務系の黒は1件も無い**。下書きHTMLは検査40件すべて noindex 付き。
  - **対応**＝SYNC入りSOP3本（`PROVERB_GUIDE.md`／`NEWS_DAILY_GUIDE.md`／`AUTOPUBLISH_GUIDE.md`）に「🔴黒の本文はコミットしない・台帳には理由の要約だけ」を追記。⚠️**autodraftレーンは前日05:30の生成時点で既にpublic**＝削除しても**git履歴に残る＝完全な取り消し不可**。恒久策（非公開の受け皿）は未実装。⚠️**GitHub Issue は使えない**（public repoのIssueは誰でも読める）。

- **⓪-⏱デイトレ開始の準備（7/26 21:00・オーナーが近く取引再開・中心はデイトレ）**
  - **記録経路は正常・設定済みだった**：`CSV から 0 行` を見て「沈黙の故障」と誤診したが誤り。7/05のE2Eテスト後にTEST行を削除し以後6/04〜未取引＝**空が正常**。Secret設定済・取得成功・`import_my_trades.py` は1日6回稼働・フォームは13項目＋新3欄で作成済。**始めれば流れる**。
  - `import_my_trades.py` に2点追加＝①0行のときの**中立な状況説明**（警告にすると毎runの偽陽性になるので煽らない）②行が来たとき**3欄のどれが未入力かを名指し**（ここが実効）。
  - **`MY_TRADING_RULES.md` に「⏱デイトレ開始にあたっての事前登録」を追加**＝実コスト控除後 net R／**N=30ごと**に判定（`PROMOTE_MIN_N_HOLDOUT=30` と同刻み）／**95%CI**で 下限>0=機能・0跨ぎ=**サイズ上げない**・上限<0=**手を止めて設計に戻る**／基準を緩めたら日付つきで別ルールとして再登録。根拠＝15分足実測(12,143トレード)で**コスト中央値0.118R/回・全セッションnetマイナス**＝デイトレはコストが線形に効く。
  - ⚠️ **`MY_TRADING_RULES.md` は 2026-06-19 にオーナー判断でSYNC除外＝ローカル専用**。public repo と分かった今この判断は正しいが、**`weekly-trade-review` routine は6月時点の旧版を読む**＝今日の追加はレビューから見えない。
  - **残るオーナー操作＝1件目の取引でフォームの「口座残高/リスク額/予定価格」を入力**。無いと2%ルール・相関合算・実スリッページが測れず**チェックポイントのnet Rが計算できない**。

- **⓪-⏭自社株買い＝事前チェックで着手見送り（7/26・Q番号は付けていない）**
  - データは作れた（`research/_buyback_events_raw.csv` 85,505開示・実行5,465件）が、**正しい対照＝同日開示の「買い実行なし」銘柄**を使うと成立が `min_ctl=20/fwd10` の1点・**余裕ゼロの8/8ブロック**＝Q29と同じ「走らせても検定不能」。**だから登録せず走らせなかった**＝「先に検出力を確かめる」規律が初めて**着手前に止める**形で効いた。
  - **✅見積もりズレの根治**＝`research/_q32_common.py` に信号定義と `valid_days()` を1本だけ置き、**検出力と検定が同じ関数を呼ぶ**構造にした（Q29とQ31で2回続けたズレは別実装が原因）。
  - **着手条件**＝Q29の再実行時期（有効日282日・目安2026-09）と同じタイミングで再チェック。対照を市場全体に緩めると決算開示の効果と混ざる＝**別の弱い仮説**なので流用しない。


---

## 📦 2026-07-30 退避（7/27〜7/28 のセッション記録）

# 🔖 セッション引き継ぎ（最終更新: 2026-07-28 21:42）

> ### 📝 7/28 記事公開＝`guide-algo-volatility.html`（オーナー発案・コンプラ監査済み）
> 「なぜ相場は一瞬で崩れるのか──アルゴ取引と値動きを増幅する5つの装置」。カテゴリ=**金融リスク解説**・図解3点・約12分。
> **8ステップ完走＋ライブ実測OK**（記事HTTP200／guidesカード／index更新履歴／免責/図解/出典/上に戻る すべて✅）。
> Opus監査＝**🟡グレー(軽微)・黒ゼロ・修正後OK** → 指摘11件を全適用（`world`書き残しとHFT時間軸の自己矛盾という実バグ2件を監査が検出）。
> **⚠️ 監査からの横断論点**＝「当サイトの検証では〜」という自社検証の主張は、無償コンテンツでも景表法の合理的根拠要求の
> 対象になりうるか。該当は `guide-selling-climax` / `guide-signal-anatomy` / `guide-silicon-cycle` / 本記事。
> **基準を決めれば `QUALITY_RUBRIC.md` に落としてコードで守れる**＝弁護士相談アジェンダ候補。
>
> **🐛 公開作業で判明した2件（次に記事を出す人が踏む）**
> 1. **`fix_mobile_overflow.py` を素で実行すると他102本を書き換える**（CSS版が更新済のため）。中に `guide-signal-lab-*` 等の
>    SYNC外＝クラウド生成記事が含まれ**ローカルドリフトを作る**。新記事1本なら**単体注入**すること
>    （ツールの `apply_block()` を import して1ファイルに適用＝正典と完全一致・`same` 判定になる）。
>    ⚠️BLOCKを正規表現でソースから抜くと `→` 等が**未評価のまま**入る（非raw文字列のため）＝必ず import して使う
> 2. **publish の reconcile で guides.html がリモート最新になり、クラウド autodraft 記事のカードが入ってくる**
>    （今回=`guide-emergency-fund.html`・同日08:40公開）。**実体をリモートから取り込み＋SYNC_FILES登録**が正しい対応
>    （同レーンの `guide-loss-cut` / `guide-position-sizing` も同じ扱いで登録済み＝前例あり）。CLOUD_PREFIXES は
>    `guide-news-`/`guide-signal-lab-`/`guide-proverb-` の3つだけで**autodraftレーンは対象外**

> ## ✅ 7/28 朝の確認は緑（実測済み・人の作業は発生しなかった）
> Issue 新規ゼロ（open は #3＝6/21の既知1件のみ）／automation-health は 7/28 03:44Z **success**＝**番人自体が生きている**ことまで確認／
> リモート tracker **55件**（51+4）・Q35の3件＋`btc_1h_gate` とも `status=tracking`・`registered_at=2026-07-27`＝**遡及なし**／`btc_all_1d` の tf=1d 補正も反映済み。
> ### 📉 文書予算＝キューは解決・DOCTRINE は**オーナー判断が要る**（7/28 20:10）
> **キュー 42.4→33.2KB＝警告解消**（warning 2→1）。⚠️標準の対処が使えなかった＝**閉じたQブロックが1件も無い**
> （9件すべて ⏳未着手/📊前向き観察）。代わりに**探索記録5件（11.1KB）を `research/_backlog_explorations.md` へ退避**し、
> キューには**着手条件だけ**残した。外出ししてよい理由＝Qブロックは SHA256 凍結の**事前登録の証拠**だが、
> 探索記録は**事前登録していない＝合否判定に使えない**もので凍結対象外。Qブロックは無傷（登録簿照合済）。
>
> **DOCTRINE 26.4→25.5KB＝error(28KB)まで 1.6→2.5KB（知見12行→19行ぶん）。固定オラクルには触れていない。**
> 🔑 **判定方法の訂正＝「prose を含む行」を保護扱いにするのは過剰**。同じ数値が複数行に出るなら片方を消しても
> 検査は通る。**"ある prose の唯一の担い手"だけが真に削れない行**＝厳密に数えると **23行→19行**。
> これで §3 は **L180(Q26-B) 以外すべて削除可**と判明し、旧棄却スタブ3行＋Q31＋Q30 を圧縮（詳細は
> `hypothesis_queue.md`「## 済み」と summary JSON に**既に重複して存在**＝情報は失っていない）。アンカー44件・登録簿とも無傷。
> ⚠️ **ここから先は削らない**＝残る大きい行は §2 の実証済み知見と §5 の稼働中コミット（Q35/Q44/Q29 の判定基準）だけで、
> 削ると実情報が減る。**黄信号24KBはゲージとして残す設計**（error まで19行の余裕がある状態が正常）。

> **次回の入口＝`python mw.py evolve`**
>
> ## 🔴 まず読む — 7/27 に構図が変わった（Q33〜Q43 の11本を実行）
>
> ### ★ いちばん重要な1枚（ライブ・GitHub raw・週末閉場除外）
>
> | 条件 | N | 勝率 | グロスR | ネットR | ネット95%CI |
> |---|---|---|---|---|---|
> | ①現状（全発火） | 1,955 | 42.4% | −0.0106 | **−0.0605** | **[−0.120,−0.001]＝全域マイナス** |
> | ②＋守り6ゲート | 1,121 | 43.9% | **+0.0241** | −0.0149 | [−0.091,+0.061] |
> | **③②＋1時間足に限定** | **617** | **44.6%** | **+0.0400** | **−0.0112** | [−0.125,+0.102] |
>
> **現行運用は統計的に検出できる負け**（①のCIが全域マイナス）。だが**守りゲートを積むとグロスが正に転換**し、
> **1hに絞ると勝率44.6%＝損益分岐43%を上回る**。
>
> ### 🔴🔴 上の★に 7/27 夜の追検証で入った3つの訂正（`research/_q44_findings.md`・再現コード `_q44_power.py`／`_q44_cost_decomp.py`）
> ★の数値そのものは **完全に再現できた**（散文だけだったものが機械再現可能になった）。訂正は解釈と次の一手のほう：
> 1. **「Q44として事前登録」はしない＝検出力が無い。** グロスCI下限>0 に **N≈5,018＝537営業日（約2年2ヶ月）**、
>    ネットは点推定が負で**到達不能**。**「残り0.0112R」は SE 0.058 に埋もれている**（ゼロとの距離も −0.12 との距離も
>    区別できない）＝**目標値として扱うと騙される**。7/26 自社株買いと同じ「走らせる前に止める」形でバックログへ。
> 2. **「守り6ゲート」は 1h では 3ゲート。** `bb_lower_touch×1d`／`下降トレンド×1d`／`short×1d` は**1hで除去0件＝恒真**。
>    binding は `other_fx回避`(320)／`metal×long回避`(92)／`jpy_fx×rsi_mid`(45) のみ。
> 3. **「コスト22%削減」は提示した機序では取れない。** `SI=F`+`CL=F` 除外でコストは **−2.3%**（必要−21.9%に遠い）。
>    `SI=F` 除外の見かけの改善は**グロス側**で **N=19＝ノイズ**、`CL=F` 除外は**むしろ悪化**（グロス+0.1667の稼ぎ頭）。
>    恒等式 **cost_R = spread ÷ ATR** ⇒ 道は「**業者の実スプレッドを22%下げる**」か「ATRが1.28倍の土俵」だけ。
>
> 🔑 **問題は「コストを22%下げる」ではなく「実スプレッドを実測に置き換える」。** `SPREAD_PCT` は自認どおり
> 未実測の想定値で、そこが**オーナーの口座情報でしか埋まらない**＝ここは変わらず実務レーン。
>
> ### 結晶化済み（DOCTRINE §0-11 / §0-12 だけ読めば足りる）
> - **§0-11**: 条件付けは「構造」には効き「相場つき」には効かない → **相場つきでルールを切り替える提案はしない**
> - **§0-12**: **エッジが無いところに出口・建玉・水準の工夫は効かない**＝**増幅器であって発生器ではない**
>
> ### ⚠️ 7/27 に私が3回間違え、いずれも次の検証で自分で潰した（再発防止のため残す）
> 1. **信頼度スコアが反転している**と報告 → **ローカルの古い signals-log**（6/18停止・真の38%）が原因。フルデータで消滅
> 2. **コストが赤字の10倍**と報告 → 自作フラットモデル(0.177ATR)の膨らみ。**既存の銘柄別 `cost_r_of` が正**（1hで0.053R）
> 3. **4時間足が有望**と報告 → BT(Q42)では正だが**ライブ(Q43)で再現せず**、ゲート後はむしろ悪化
>
> **最有力の攻め＝7/27 トラッカー登録の Q35 新規3件**（`bb_lower_1d_gate`／`jpyfx_rsimid_gate`／`long_up_above_edge`・
> registered_at=7/27＝遡及しない）。**答えは時間が出す。覗き見しない。**
>
> ### 🐛 7/27夜に発覚した登録漏れバグ（修正済み・**要 sync**）
> **Q35の3件は「登録した」つもりで一度も登録されていなかった。** `signal_lab_tracker.py` の `SEED` は
> **トラッカー未作成時にしか使われない**（`load_tracker()` は既存 JSON を返す）のに、7/27 は SEED に足しただけだった。
> 同日のリモート `signal-lab-tracker.json`（51件）に3件とも**不在**を実測して発覚。
> 修正＝新定数 **`REGISTER_2026_07_27`** に移して `apply_holdout_bootstrap` 経由で登録（COMBO/STATE と同じ経路）。
> dry-run で **4件が新規登録・2回目の changed=0＝冪等** を確認。`registered_at` は当初宣言と同じ 7/27＝**遡及なし**。
> ✅ **7/27 19時 sync 完了**（242/242・リモート実測確認済み）。さらに**同型事故の恒久対策として
> `check_automation_health.py` §⑥ を新設**（宣言と実体を毎朝09:30に突合→不一致ならIssue）。
> 📌 **教訓＝「宣言したのに動いていなかった」は台帳が嘘をつく最悪の壊れ方。番人を置くまで直ったと言わない。**
>
> ### 🇯🇵 7/27夜 日本株・寄り付き急騰（探索4本・全証拠＝`research/_jp_open_gap_findings.md`）
> 🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）
> **🆕 レイクに `UL`/`LL`（ストップ高/安フラグ）が入っていた**＝推定不要。⚠️`UL=1` は「触れた」であって引けとは限らず、
> **必ず L1（引け＝買い気配で買えない）/ L2（剥がれた＝引けで買える）に割る**。ここを割らないと全部読み違える。
> 📌 **方法論の収穫＝lift（片側の確率）だけ見ると必ず騙される。分布の両側を必ず見る**（L2は「+5%の確率が9倍」でも期待値マイナス）。
>
> **研究の優先順位（オーナー指示・auto-memory `feedback_research_priority`）**＝成果の見込み順。
> ①勝率・期待値の向上 ②罠の判別。**7/27追加＝素の指標でなく「どの環境でどう使うか」を追え**。
> ⚠️ただし条件付けは当たりが出やすい＝**グリッドを先に全列挙して分母を凍結**してからでないと必ず騙される。
>
> ⚠️ **オーナーが近く取引を再開（中心＝デイトレ）**。**1件目の取引でフォーム3欄が入らないとチェックポイントが計算できない**。
>
> 📌 **`mw evolve` の warning は現在1件（DOCTRINEのみ）。詳細と残る選択肢は冒頭「📉 文書予算」節に更新済み**
> ＝7/28 にキュー側を解消し、DOCTRINE は**削れないことを実測で確定**させた（この行の旧記述「残2.4KB」は 7/27 時点の値）。

<!-- 2026-07-24 declutter: 7/21完了節(⓪-7/21/⓪-人気度/⓪-EVアップ/⓪-ナビCSS/⓪-次の作業候補)をSESSION_ARCHIVE.mdへ退避。 -->

<!-- 7/20 完了節（UX利便性改善/指標ステート組合せ/失敗転換検証/シリコンサイクル記事/電池ブロック根治）は 2026-07-21 に SESSION_ARCHIVE.md へ退避。7/19以前の退避分も同ファイル。要点は auto-memory (project_signal_edge_research / project_jp_screener / project_proverb_series) と DOCTRINE に反映済み。-->



## 【2026-07-31 退避】SESSION_HANDOFF「次セッションの入口」の完了行 #0 / #0b / #0c / #0c2（2026-07-27 分）

いずれも 7/27 に着地済み。要点は auto-memory（project_signal_edge_research / project_masters_queue）と
`research/hypothesis_queue.md` の Q44 ブロックに反映済み。退避理由＝SESSION_HANDOFF が予算30KBに到達したため。

| # | 内容 | 状態 |
|---|---|---|
| 0 | ~~Q44＝「守り6ゲート×1h」を事前登録~~ → **7/27夜に着手前チェックで却下（537営業日必要）＝バックログへ。Q番号は発行していない**。残った実務＝**業者の実スプレッドを取得して `SPREAD_PCT` を実測に置換** | ✅判断済み |
| 0b | ~~BTC×1h にQ番号を発行するか~~ → **オーナー判断済み＝Q44として事前登録（SHA256凍結）＋トラッカー `btc_1h_gate` 登録＋`btc_all_1d` を tf=1d へスコープ補正**。判定は**前向きN≥91到達時に1回だけ**（≒2026-10上旬）。遡及 N=91 勝率31.9% グロス −0.2564 CI[−0.452,−0.060]／他17銘柄との差 −0.3477 CI[−0.584,−0.111]／総コストの24.3%を単独消費。週末アーティファクトではない（平日のみで −0.3575 と悪化） | ✅登録済み |
| 0c | ~~`signal_lab_tracker.py` を push~~ → **2026-07-27 19時 sync 完了（242/242成功）・リモートに `REGISTER_2026_07_27`／`TF_SCOPE_FIX_2026_07_27`／`btc_1h_gate`／`existing_ids` の反映を実測確認**。**明朝の確認は人がやらない＝番人にした**（7/27 19:47・`check_automation_health.py` §⑥）。実装直後にライブ状態で試験し、宣言32件中**まさにこの4件だけ**を欠落として検出・正常スキップ4件は誤検知しないことを確認済み | ✅sync済＋番人化済み |
| 0c2 | **既見窓の重なりを実測・開示済み**＝Q44の前向き窓（7/27〜）と遡及分析（〜7/27）は**初日が1日重なる**が、実測の重なりは **BTC×1h で1件のみ（N=91中1.1%）・その1件は負け＝仮説に有利な方向**。`jpyfx_rsimid_gate` も1件（同じく負け）、他2件は0件。**registered_at は動かさない**（凍結した検証設計の本文と食い違わせない／手動除外は「ルールはコードで強制」に反する）。合格時はこの1件を割り引いて読む | ✅記録済み（queue Q44 の補遺） |


## 【2026-08-01 退避】7/31 夜の3節（(d) DOCTRINE予算改定 / (e) 仮説3本の着手前チェック / (f) 不要物の棚卸し）

要点は SESSION_HANDOFF に1行ずつ残し、全文はここへ。恒久記録は
`_doctrine_check.py` の `DOCTRINE_WARN_KB` 直上コメント（予算根拠）と
`research/_precheck_2026-07-31.md`（Q10/Q24/Q27 の全証拠）にもある。

> ## 🆕 (e) 仮説3本（Q10→Q24→Q27）を順に着手前チェック＝**3本とも実行せず**（7/31 22:00）
> **いずれも「やってみて駄目」ではなく「走らせる前に設計が成立しないと分かった」**。却下の型が3本とも違う。
> 全証拠＝`research/_precheck_2026-07-31.md`（10.9KB）。**結果=R/勝率/pは一切見ていない**。
> - **Q10＝対照が作れない**（同日クロスセクション `min_ctl=30` で使える日数 **0/661**＝19銘柄で理論上限18）⇒ **⏳→💬**
> - **Q24＝入力が無い**（BTログ2本とも `news_count` 保有 **0.0%**）。残る一手は前向きtracker登録のみ＝**オーナー判断待ち**（変種9本 or 主張1本／チェックポイントN）⇒ **⏳→💬**
> - **Q27＝着手条件が未達**（`_regime_targets.py` の抽出は 7/25 と同じ3件のまま）＋Q34❌が §0-11 で期待値低下を明記 ⇒ 見送り継続（⏳のまま）
> ⚠️ **副産物＝第4類型の実例**: ローカル `signals-log.json` **1,028件(6/18止まり)** vs リモート **3,079件(7/31)**。
> 逆に `signals-log-backtest*.json` は**リモート404＝ローカルが真実**。**入力ごとに真実の所在が逆転する**ので毎回突合する。
> ✅ **恒久対策は実装済み**＝`_precheck_feasibility.py`（下表に1行）。
>
> ## 🧹 (f) 不要物の棚卸し＝**ほぼ何も無かった**（7/31 22:30）
> ジョブ系は**休眠ゼロ**（Actions 19本・Windowsタスク9本とも稼働）。孤立ファイルは12件・34KBのみで残り76MBは全て参照あり。
> 実施＝**11件21KB削除**（再生成ログ3件＋6月の使い捨て8件。`_q30_test.py` は Q30棄却の再現手段なので保持）／
> **バックログの死に4行を退避**＝EAP・COT・PEAD の**3行が「着手可」と書いたまま実行・棄却済み＝在庫の嘘**だった。research/ 124→114。
> 🚨 **やらなかった＝価格キャッシュ50MBの削除。「再取得可能」は私の誤り**＝Yahooの遡及上限は **1h=730日/15m=60日**で、
> `_all1h_prices.json` は **329日ぶん**・`_fx1h` は296日ぶんが二度と取れない（`_all15m` は取得スクリプトすら無い）。
> **判定はスクリプトの有無でなく API の遡及上限で行う。**
> ⚠️ `MarketWatch_JP_OpenLog` が 7/31 12:01 に **267014（強制終了）**＝7/23 の永久欠測と同型。**8/3 の次回実行で埋まったか確認**。

> ## 🆕 (d) DOCTRINE 予算を 24/28KB → **30/36KB** に改定（7/31 21:30・**オーナー承認済み**）
> 固定オラクルの緩和なので理由を残す。**減量では解決しないことを実測してから**の判断＝
> ①§3 は既に4行1.63KB＝**退避先として枯渇**（警告文が名指ししていた先が空）／②12行を統合しても
> **0.01KB** しか減らない／③アンカー prose 44件中 **36件が単一出現**＝本文の数値はほぼ全て load-bearing／
> ④アンカーに触れず退避できる最大量は §4+§3 の約2.4KB＝**知見18行＝1作業サイクルで元に戻る**。
> ⇒ 旧予算下ではこれは「行動可能な黄信号」でなく**行動不能な警告**＝`QUEUE_WARN_KB` 14→36（7/26）と同じ構図。
> 加えて **research/ は git 管理外**（同期はAPI経由の `sync_to_github.py`・DOCTRINE は SYNC外）＝
> **削除は復元不可**。数値を満たすために版管理の無い知見を消すのが最も危険な選択肢だった。
> 退避先＝新設 `research/DOCTRINE_ARCHIVE.md`（コピー→アンカー確認→削除の手順つき）。警告文は
> **その時点の実測で最大節を名指し**する方式へ（`_biggest_sections`）＝**決め打ちの助言は必ず古びる**。
> ⚠️ **アンカーの偽陽性を1件解体**: 金ラボQ8の prose `0.63` は本文に存在せず、§3 の `0.639` への
> 部分一致で通っていた＝§3を退避した瞬間「金ラボが乖離」と**無関係なエラー**を出す地雷（実数値を本文に明記して解消）。
> ⚠️ **派生で非公開研究の流出穴を発見・封鎖**（下表に追加）。**この節はアーカイブ退避しない**＝予算根拠の一次記録。




## 【2026-08-05 退避】(g) 既存記事の法務棚卸し＝黒13件を修正・再発を停止（8/1 15:00-16:20・完了）

キオクシア記事の監査中に監査官が既存記事側の問題を発見し、そのまま棚卸しへ。**私の「既存記事は中立整理で統一」
という説明は事実と違った**（実際には「押し目買い5条件」「下値メド ¥58,500」「ポジション戦略」が残っていた）。
- 🚨 **最優先だったのは再発停止**＝`auto_weekly_review.py` だけ**コンプラゲートが無く**、Gemini 出力が無審査で
  **毎週月曜07:13に新しい黒を生産**していた（「EURUSD=X …見送ることを強く推奨します」等が公開済み）。
  原因はプロンプトが「来週の取引判断に直接使える内容」を要求していたこと。全面改訂＋**決定論の禁止語ゲート**を追加。
- 🕳 **ゲートの穴**: `guide-weekly-2026-05-25` と `guide-auto-us_cpi-2026-05-14` が**免責ゼロ**だった。
  検査は存在するのに `AUTO_PREFIXES` の `continue` が**巻き添えで免責検査まで飛ばしていた**。除外の前へ移動（誤検知実測ゼロ）
- 🔧 **黒13本に35箇所の置換**を適用。ドル円ロングの「強く推奨」＋逆指値160.20円、日経の階段買い
  「¥58,500で1/3…¥53,000で全力」、BTCの「$76K打診→$72K追加→$68Kで本気買い」、トヨタ「押し目買いチャンス」等。
  **VXUS を「海外VIX ETF」と誤記していた事実誤認**（実際は全世界株ETF）も同時に削除。
- 📉 機械スキャン `_compliance_scan_existing.py` の A判定は **141件/51本 → 122件/45本**。
- 📌 **監査官の所見**: 黒13件は全て2026年4〜5月に集中し、**11/13が記事末尾の「対応戦略」テンプレに集中**していた
  ＝「読者に何をさせるかで締める」執筆型そのものが黒の製造機。
  ⚠️ ただし「ゲート導入後の記事に黒は無い」という結論は**8/1夕方に覆った**（月次レポートレーン。auto-memory 参照）
- ⚖️ **弁護士相談アジェンダに6項目追加**（全文は auto-memory `project_marketwatch_compliance`）。最重要＝
  **「不特定多数向け・随時閲覧可能な媒体」除外の射程**（通れば黒の多くは金商法違反でなくなる＝分水嶺）。
- 🟡 **グレー8件は保留**（黒は即修正・グレーは弁護士相談まで）。


## 【2026-08-01 退避③】(h) キオクシア決算記事の公開＋銘柄チャート基盤の新設（8/1 09:00-14:00・完了）

**公開済み** → `guide-kioxia-2026q1-earnings.html`（個別銘柄解説・ライブ実測OK）。5月の解説記事も同時更新。
- Q1実績＝売上1兆7,671億(5.2倍)／営業益1兆2,700億(28倍)／純利益8,422億(46倍)、営業利益率 **13.1%→71.9%**。
  上期予想は純利益36倍で**通期は非開示**。自社株買い上限8,000億・3,000万株、1:3分割（基準日9/30）
- ⚠️ **二次情報は数字が壊れる**。「Q1営業利益 1兆2,700億」と「上期予想から逆算したQ2純利益 1兆2,700億」が
  **偶然同額**だったため各社がラベルを取り違えていた。要約モデルは自社株買いを「8 billion yen」「3000株」とも壊した。
  **個別銘柄の決算は決算短信のパース値（株探等）＋適時開示で照合してから書く**
- 🆕 **`_gen_stock_panel.py`**（引き継ぎのルール表に収録）。5月の記事は「サイト内チャート埋込みに**対応していません**」と
  断って外部リンクを3枚並べていた＝その制約を解消し、当該記述を削除して実チャートに差し替えた
- コンプラ監査は**独立Opusを2回**（初回🟢白・修正後の再確認も🟢白）。指摘は全て検算し3件は本物だった＝
  自社株買い比率の係り先（8,000億は**約3.2%**で5.5%は株数上限）／x軸右端が最終足でない／**決算日の出来高が未確定値**


## 【2026-08-01 退避②】夜の回線輻輳メモ / 7-30〜31 完了リスト

回線輻輳は auto-memory `reference_github_api_ipv4_congestion` に収録済み（引き継ぎからは削除）。

> **⚠️ 夜の回線輻輳は「日による」。**2026-07-30 に原因を特定した：
> `api.github.com` と `github.com` は **AAAA を持たず IPv4 のみ**で、この回線は夜のピークに
> IPv4(PPPoE) が詰まる。IPv6 を持つ `raw.githubusercontent.com` だけが正常だった。
> ping は 7ms で通るのに TCP443 が張れないのはこのため。**遮断ではなく輻輳**なので
> リトライは効く。⚠️ ただし**同じ 7/30 の 20時台には普通に繋がり、①も404修正も完走した**。
> 「夜は不通」と決めつけず、`Test-NetConnection api.github.com -Port 443` で**実測してから**判断する。

> ### ✅ 7/30〜31 に完了した分（詳細は `SESSION_ARCHIVE.md`）
> ①クラウド記事125本の行長CSS `05142936`／②タップ領域44px `24944cd`／
> **Search Console 404 の6件を修正 `ed65f396`＋リンクゲート恒久化 `338cf35`/`a4dbe3b`**（テスト27件）／
> 為替介入の記事を公開＋追記 `5b70426`／サイトデザイン改善・図解の是正・公開ゲート2検査・Codex連携（7/30）。



---

## 【2026-08-05 退避】(a) 為替介入＝記事公開で決着（8/3・ライブ確認済み）

## ✅ **(a) 為替介入＝記事公開で決着**（8/3・ライブ確認済み）
`guide-jpy-coordinated-intervention-2026-08.html`。日米協調は**報道ベース・当局未確認**の前提で執筆。
**「15年ぶり(2011年G7＝円売り方向)」と「28年ぶり(円買いでの日米協調＝1998/6/17)」は別物**＝報道が混同しがち。
外貨準備は財務省一次資料と突合済（総額 1,287,476百万ドル・6月末）。介入実績 6/29〜7/29 は **0円**＝7/30 が起点・実額は8月末公表。
1998/6/17 の 2,312億円は**財務省の日次CSV(1991年4月〜)で検証**＝同四半期 4/9 1,957＋4/10 26,201＋6/17 2,312＝30,470 で一致。
⚠️ 独立Opus監査を3巡し**私の誤りを4件**捕捉（材料リストが円安側に傾く／**n=7の標本に協調介入が1件も無いのに外挿**／
修正時に断定を復活／検証パーサが行を落とす）。**外挿の適用限界を🔴で自己申告する型**は速報記事へ横展開する価値あり。


---

## 【2026-08-11 退避】ブランドカラー Phase 1 の完了記録（SESSION_HANDOFF より）

退避理由＝SESSION_HANDOFF.md が文書予算30KBを超過したため。**未完の Task 7 Phase 2 は引き継ぎ側に残してある**。

✅ **8/5 完了**: ヘッダーラベル（197本）／**Task 6 ロゴ**（地=藍・丸=山吹。OLD_LOGO_SVGS で移行、make_favicons.py を新設して
**PNG/ICO も SVG から描き起こせるようにした**＝「再生成されない可能性」の積み残しを解消）／
**新テンプレ対応**（guide-signal-lab-060 は CSS変数式＝ar(--accent) で既存ルールが1つも当たらなかった。
ライトの --accent と h1 をルール化して修正＋check_guide_draft.py 検査9 で今後を遮断。**誤検知0/295本**）


---

# 📦 2026-09-22 退避（SESSION_HANDOFF.md から）

引き継ぎ文書が 153KB まで肥大し、CLAUDE.md の予算 30KB を大きく超えていたため、**2026-08 以前のセクションをここへ移した**。内容は削っていない（全文そのまま）。
🔑 引き継ぎ文書が太ると、次セッションが読むだけでコンテキストを食う＝引き継ぎの目的と逆行する。

## 🆕 2026-08-31: 自動公開レーンが2本、黙って止まっていた（キュー枯渇・番人の口が1つしか無かった）

**症状**＝ルーティンは毎日きちんと走り、台帳に「🚩キュー枯渇・補充依頼」を書き続けていた。
**誰も読んでいなかった。**

| レーン | 枯渇の連続日数 | 直した後 |
|---|---|---|
| **proverb（投資格言）** | **5日連続**（8/27〜8/31・PROVERB_LEDGER） | キュー 45→49・着手できる残り **0→4件** |
| **scam（投資詐欺）** | **7日連続**（SCAM_LEDGER の補充依頼） | キュー 10→13・着手できる残り **0→3件** |
| autodraft（心理＆リスク管理） | 未枯渇（残8） | キュー 55→63・残り **8→15件** |

🔑 **根本原因＝§⑤の番人が `drafts/AUTODRAFT_GUIDE.md` **1本しか見ていなかった**。**
§⑤は「静かな停止を捕まえる」ために作ったのに、**新しいレーンを増やしたときに登録する手順が無かった**
（proverb は 2026-08-06〜、scam は 2026-08-13〜）。

**入れたもの（同期済み）:**

1. `check_automation_health.py` に **`QUEUE_LANES`** を新設＝**3レーンを1つずつ報告**する。
   ⚠️ **レーンを増やしたら必ずこの表に足すこと**（コメントにも明記した）
2. ⚠️ **台帳（LEDGER）に載っている key は残量に数えない。**ルーティン自身が
   「LEDGER と guides.html のどちらにも未登録の最初の1件」を選ぶので、台帳に載った時点で選ばれない。
   数に入れると**動かせない在庫が床を支える**（`sell-in-may`＝人間がクローズ／scam の3件＝エスカレ中）。
   除外したものは報告に件数と key を出す（黙って減らさない）
3. `_test_topic_queue.py` に⑧⑨⑩⑪を追加（3レーン登録・バッククォート無しの表・台帳除外・台帳が
   読めなくても止まらない）。**全テスト合格**・`mw.py check` ✅OK（警告26件は既存のナビ不足で無関係）

### ⏭ この件で残っている判断（オーナー）

1. 🔴 **投資格言シリーズは、本当に汲み尽くしている。**8/19（#40〜45）に続く**2度目の枯渇**で、
   今回は洋の言い回し中心に**4本しか立たなかった**（44本で和の相場格言はほぼ網羅）。
   → **次に枯渇したら水増しせず、①44本の総集ハブを作って完結させる ②後継シリーズへ枠を渡す**
   のどちらかを決めること（2026-08-13 に格言枯渇から詐欺シリーズを起こした前例と同じ判断）。
   PROVERB_GUIDE.md の末尾にもこの申し送りを書いた
2. 🚩 **scam の未公開3件はキュー枯渇ではなく個別のエスカレ待ち**＝
   `investment-seminar`（e-Govで金商法の条文確認→即公開可）／`crypto-scam`（警察庁PDFで統計修正）／
   `recovery-scam`（🔴黒・本文削除済み・再執筆）。最短ルートは SCAM_LEDGER 末尾に書いてある。
   **3件解消すれば、それだけで残り3→6件になる**
3. proverb と scam は床5に対していま4件・3件＝**番人は🟡のまま**。これは真の黄色（4日後・3日後に止まる）


### 🆕 2026-08-31（続き）: 格言の後継シリーズ「東証のしくみ」を新設し、ルーティン化した

**格言は本当に汲み尽くしている**（44本・2度の枯渇）ので、水増しではなく**後継へ枠を渡す**判断をした
（2026-08-13 に格言枯渇から詐欺シリーズを起こしたのと同じ形）。

**後継を選んだ根拠（実測）**＝既存362本を**本文までgrep**して空きを測った:

| 題材 | 本文で主役になっている記事 |
|---|---|
| TOB・呼値・立会外分売・議決権行使 | **0本**（言及すらゼロ） |
| ストップ高安・適時開示・市場区分・貸株・逆日歩・単元未満株 | **0本**（脇役の一言のみ・6〜7本に散在） |

一次情報も到達を確認（`jpx.co.jp` 200 / `fsa.go.jp` 200・手元実測）。
⚠️ **クラウド側の到達は別**なので、初回実行で担当が測り直して台帳に書く手順をプロンプトに入れてある。

**入れたもの:**

- `drafts/TSE_GUIDE.md`（新規・手順書＋**題材キュー18件**）。PROVERB_GUIDE を土台に、
  🚨 **このシリーズだけの絶対条件**を足した＝**制度の数値は一次情報を開いて確かめる・本文に確認日を書く・
  届かなければ書かずにエスカレ**（値幅制限の幅や呼値の刻みを思い出しで書くのが最大の事故）
- ルーティン **`tse-daily-auto`** `trig_01HbSi32JHhWEhoUK2erQhJr`（毎日 **11:37 JST**・model=claude-sonnet-5）。
  初回発火＝**2026-09-01 11:37 JST**
- `check_automation_health.py` の `QUEUE_LANES` に4レーン目として登録／`sync_to_github.py` に手順書を追加／
  `_test_topic_queue.py` に検査を追加（**全テスト合格**）
- `CLAUDE.md` に**シリーズ自動公開レーンの一覧節**を新設＝proverb / tse / scam の trigger ID と手順書・台帳の対応を1か所に。
  🚨 **「レーンを増やしたら QUEUE_LANES に登録する」を明記**（今回の見逃しの再発防止）

⚠️ **訂正**＝同日に心理シリーズへ足した `fee-impact` は**既に公開済みの記事だった**（追加理由に書いた
「誘導先が存在しない」も誤り）。`odd-lot-investing`（単元未満株）に差し替え済み。他7件に重複なし。

### ⏭ この件で残っている判断（オーナー）

1. ✅ **格言レーンの畳み方＝キューに仕込み済み**。#46〜#49 のあとに **#50 `series-index`（最終回・総集編）**を
   置いた＝48本をテーマ別に並べる総目次で、**後継の `guide-tse-*` へ送客**して終わる。⚠️ 残るオーナー作業は
   **#50 が公開されたら `proverb-daily-auto` を止めること**（約5日後）。止めないと以後は毎日「🚩キュー枯渇」を書き続ける
2. しばらくは **格言と東証が両方走る**（1日2本）。4日ほどで格言が尽きるので、その時点で①を実行すれば揃う
3. 番人の現状＝autodraft 🟢16件／proverb 🟡4件／scam 🟡3件／**tse 🟢18件**

### 🆕 2026-09-01 夜: 許可リスト追加が効いた／「数字で見る企業」初回公開／日本株に構造的な壁

**オーナーが許可リストに追加**（`jpx.co.jp` / EDINET / TDnet / SEC、のちに `en.wikipedia.org` / `ja.wikipedia.org`）。
**クラウド実測で全部200**＝朝 `EGRESS_BLOCKED` だった `jpx.co.jp` も開通。

⚠️ **私（Claude）の操作ミス**＝到達性だけ測らせるつもりで `RemoteTrigger` の `run` に測定用プロンプトを渡したが、
**`run` は body の events を無視し、保存済みプロンプト（記事を書いて公開するフロー）で走った**。
止めるAPIが無いため、土曜の分が火曜に動いた。以後、**`run` でプロンプトは上書きできないと考えること。**

#### 初回実行の結果（`cse_01DPSoVNWU53P25LW7TKmCJP`）

- ✅ **`guide-company-aapl-apple.html` を公開**（Apple・海外株）。数字は Form 10-Q/10-K＋確認日、
  リスクは "Item 1A. Risk Factors"、材料は**上がる5件／下がる5件で対**。免責3層あり。禁止語なし
  （「目標株価」の2件は**免責文の中**＝「目標株価の提示は行っていません」で違反ではない）
- 🚩 **日本株（アドバンテスト6857）は正しくエスカレ**——決算短信は取れたが**有価証券報告書に到達できず**、
  §2-2「両方に届かなければ書かない」に従って見送り、米国株に切り替えた

#### ✅ 日本株が構造的に書けない → 2026-09-02 に解決（下の 9/2 節）

- 前提が間違っていた＝**`EDINET_API_KEY` は Secrets に登録済み**で `edinet-holdings.yml` が毎平日 API v2 を叩けている。
  routine が 401 になるのは**クラウド routine が Secrets を読めない**から。キー取得ではなく「Actions が取って置く」型で解決。
- 旧表（TDnet ✅／EDINET v1 403／v2 401／各社IR 遮断）の実測は正しい。**routine から直接叩く前提だけを捨てた。**

#### 記事に見つかった弱点2つ（手順書とプロンプトに反映済み）

- ❌ **歴史年表の2行が「各種メディア報道」というURLの無い出典**だった。
  Wikipedia が遮断されていて **WebSearch にフォールバック**したため。
  → **年表は全行にクリックできるURLを必須**にし、`en/ja.wikipedia.org` を歴史専用で許可（オーナーが追加済み）。
  ⚠️ **Wikipedia は年表だけ。数字とリスクには使わない。**
- ❌ **時価総額を `Investing.com`（二次情報）から引いて本文に金額を書いた**。
  → **株価・時価総額は一次情報に存在しない**ので、**本文に金額を書かない**（選定根拠は「候補中で最大」で足りる）。

#### 📌 ついでに分かったこと

- クラウドのクローンは **shallow(50)**。`git fetch --depth=500 origin main` で伸ばす
  （**`--unshallow` は2分でタイムアウト**）。⚠️ 1日80〜90コミットあるので500でも約8日分
- **`jp-rankings.json` が 2026-08-29 を最後に更新されていない**（8/31月・9/1火が欠落）。
  この レーンの日本株候補の唯一の情報源なので、止まると候補が枯れる。**別途要調査**

### 🚨 2026-09-01: 「東証のしくみ」が初回から止まった＋番人がそれを緑と表示していた

**症状**＝新設した `tse-daily-auto` の初回（9/1 11:37 JST）が**記事0本**でエスカレ。他のレーンは全部動いている
（同日：投資詐欺#11・投資格言#46・基礎知識#48・ニュース速報／ai-tsukaikata も深掘りとレシピを公開）。

**原因＝クラウド実行環境から `www.jpx.co.jp` に到達できない。**担当は正しく測って正しく止まっていた：

- curl `(56) CONNECT tunnel failed, response 403` ／ WebFetch `EGRESS_BLOCKED`
  ／ プロキシも `connect_rejected`（"gateway answered 403 to CONNECT"）
- **遮断の種類＝経路（許可リスト）。**先方のbot判定ではない → **ドメインを足せば直る**
- `www.fsa.go.jp` は 200。**手元PCからは `jpx.co.jp` も 200**（2026-09-01 再実測）＝サイト側は正常

#### 🔑 本当の問題は、これを誰も検知できなかったこと（番人の穴・2件）

**① 題材を1日1件ずつ食い潰す設計だった。**`TSE_GUIDE` 手順2は「台帳と guides.html のどちらにも
**未登録**の最初の1件」を選ぶ。エスカレすると台帳に名前が載るので、**翌日は次の題材へ進む**。
→ **18日で全題材が消え、記事は1本も出ず、最後に出る警告は「キュー枯渇・補充依頼」という誤診**になっていた。

⚠️ **これは ai-tsukaikata で既に学んだ教訓の再発**＝「一時的な失敗を永続的な状態として記録すると、
原因が直っても復旧しない」。**再試行の条件を決めずに停止マークを作らないこと。**

**② `check_automation_health.py` の §⑤ が緑を出していた。**残量は「キュー総数 − 公開済み − 台帳記載」なので、
**エスカレのたびに held が増えて remaining が減る＝順調に消化しているようにしか見えない**。
実際この日の tse は **🟢17/18** と表示される状態だった（記事は0本）。

#### 入れた対策

- **`TSE_GUIDE` 手順2＝台帳に名前があるだけで消費済みにしない。**記載を読み、**停止の理由が
  経路遮断（`CONNECT tunnel failed`／`EGRESS_BLOCKED`）や一時エラーなら同じ題材を選び直す**。
  🔑 **印ではなく理由で判断する**（既存の `timely-disclosure` は `🚩` で記録済みなので、
  印で判定すると取り残される）。選び直さないのは**コンプラ🔴黒・品質❌・先方のbot判定**のときだけ
- **`TSE_GUIDE` 手順9＝エスカレを2種類に書き分ける**（`🔁再試行可` ／ `🚩要人間レビュー`）。
  ⚠️ **迷ったら `🔁再試行可`**（題材を食い潰すより、もう一度試すほうが安い）
- **`check_automation_health.py` に `escalation_state()` を新設**＝
  🔑 **「在庫があるか」ではなく「実際に出ているか」を見る。**
  **公開0件なのにエスカレがある → 🔴**／**公開はあるがエスカレ2件以上 → 🟡**／エスカレ1件は鳴らさない
  （人間待ち・再試行待ちは正常）。`_test_topic_queue.py` に⑬として6ケース追加＝**全テスト合格**

#### ⏭ オーナー操作が要る（これだけは私にはできない）

🚨 **クラウド環境のネットワーク許可リストに、次を追加してください。**
claude.ai/code のメッセージ入力欄すぐ上の**雲アイコン → 環境の歯車 → Network access = Custom**。
⚠️ **「Also include default list of common package managers」に必ずチェック**（外すと他の全ルーティンが壊れる）。

| ドメイン | どのレーンが要るか | いま |
|---|---|---|
| `www.jpx.co.jp` | 東証のしくみ（**いま止まっている**）／数字で見る企業 | ❌ 遮断 |
| `disclosure2.edinet-fsa.go.jp`（EDINET） | 数字で見る企業（日本株の一次情報） | 未測定 |
| `www.release.tdnet.info`（TDnet） | 数字で見る企業（日本株の一次情報） | 未測定 |
| `data.sec.gov` ／ `www.sec.gov` | 数字で見る企業（海外株の一次情報） | 未測定 |

🚨 **`company-weekly-auto`（初回 9/5 土 14:23）も同じ壁に当たる見込み**なので、まとめて足すのが早い。
⚠️ **「未測定」はクラウド側でしか測れない**（手元PCでは4件とも200を実測済み）。
足したあとの実行で担当が curl で測り直して台帳に書く手順は、両方の手順書に入っている。

📌 追加すると**環境キャッシュが再構築される**＝次の1回だけ起動が遅い。

### 🆕 2026-08-31（続き2）: 「数字で見る、話題の企業」を新設＝**構造的に枯渇しないレーン**

オーナー要望＝「**今話題の企業の深掘り記事**。歴史だとか今後の展開だとか、将来性はどうなのか」。
ただし追加指示で**将来性の扱いが明確に定義された**（ここがこのレーンの設計の芯）:

> 「将来性というのは、上がるか下がるかということではなく、**上がる可能性がある材料はどういうことなのか、
> 下がる可能性がある材料はどうなのか**、というのを表示しておけば、あとは投資判断は本人で」

🔑 **これは金商法対策の妥協ではなく、記事の型そのもの。**材料を**左右に対で並べて、そこで終える**
（数を揃える・各材料に出典と確認日と「効くとどうなるか」・**重み付けをしない・結論の文を書かない**）。

**なぜこのレーンが「枯渇の答え」なのか**＝ここまでの4レーンは全部**人が題材キューを書く**構造で、
だから枯渇した（格言2度・詐欺1度）。このレーンは題材を **`jp-rankings.json`（直近14日で gainers/losers/hot に
2回以上）から機械的に選ぶ**＝**キューが無い＝補充する人がいらない**。相場が動く限り題材は尽きない。

**入れたもの:**

- `drafts/COMPANY_GUIDE.md`（新規）。§0に**6つの禁止**（目標株価／売買推奨／割安割高の断定／将来予測／
  証券会社名／急騰急落の当日・翌日）、§1に7構成、§2に選定手順、§2-2に一次情報（EDINET・TDnet・JPX）
- 記事の**芯は④**＝**会社自身が有価証券報告書「事業等のリスク」に挙げているリスク**を要旨で紹介し原文へリンク。
  書き手の推測ではなく**会社の自己申告**なので、助言にならずに「下がる材料」を具体で書ける
- ルーティン **`company-weekly-auto`** `trig_017X6e1WvUm2FBvyegzFkAUh`（**毎週土曜 14:23 JST**・
  model=claude-sonnet-5）。初回発火＝**2026-09-05 14:23 JST**
- ⚠️ **ニュースレーンとの衝突を潰した**（オーナーが懸念した点）。デイリーニュースも個別銘柄（決算・M&A・
  急騰急落）を扱うので、**両方の手順書に相互の重複チェックを入れた**＝直近14日に同じ会社が出ていたら
  その週は見送り、14日より前なら書いてよいが速報へリンクする。役割分担＝**ニュース＝その日に何が起きたか／
  本シリーズ＝この会社は何で稼ぎ、材料は何か**
- `check_automation_health.py` に **`LEDGER_WATCH` + `check_ledger_freshness()`** を新設。
  🔑 **キューが無いレーンは残量で見張れない**ので、**台帳の最終更新が10日を超えたら🟡**にする。
  `since`（2026-09-07）より前は鳴らさない＝初回が走る前から赤いと番人の信用が落ちるため
- 🚨 **既存の個別銘柄記事（`guide-nvidia-2026-05.html` 等）を文体の手本にしない**旨をプロンプトと
  NEWS_DAILY_GUIDE に明記。2026年5〜6月に書かれたもので「むしろ割安水準」「NVDAは外せない」
  「強気継続でほぼ確定」を含み、**いまのゲートなら通らない**

**圧迫の確認**（オーナーが気にした点）＝autodraft 16日・tse 18日ぶんの在庫があり、本レーンは**週1本**。
1日あたり +0.14本なので、他レーンを圧迫しない。

**レーンの現状**＝autodraft 🟢16／proverb 🟢5（#50で完結）／scam 🟡3／tse 🟢18／company ⚪見張り待ち。

**🔄 方針を反転：重複は「避ける」から「続報として繋ぐ」へ／海外株も対象に（オーナー指示・同日）**

いったん既刊とのクールダウン（365日／180日）を入れたが、**オーナー判断で撤回した**。

> 「銘柄はかぶってもいいと思います。前回と今回じゃ状況が違いますし、**むしろあの後どうなったのかというのも
> 気になります**。銘柄がダブる場合は**前回どうだったのかという前置きをしてから、今回はこういう状況だ**という
> 記事を書いてもらえれば、それはそれで面白いと思います」
> 「**海外の企業のことも、やっぱり日本株に大きく影響を与える**ので、注目されている銘柄はぜひ記事にしてほしい」

🔑 **重複はコストではなく素材だった。**同じ会社を追い続けると、単発の解説より価値が上がる（定点観測になる）。

**入れたもの:**

- §1 に **⓪「前回の記事のその後」**（既刊がある会社のみ・必須）＝既刊の公開日とリンク（時点を明示）／
  前回の数字3つ → いまの数字（一次情報＋確認日）／その間に起きたこと3〜5件（各行に出典と日付）
- 🚨 **⓪のコンプラ設計がこの変更の肝**：既刊から引いてよいのは**事実・数字・公開日だけ**。
  評価語（「本命銘柄」「割安水準」）を引用すると、**いまのゲートで禁じた表現をこの記事が再生産する**ことになる。
  さらに**「前回の見立てが当たった／外れた」を書かない**——答え合わせは的中率の主張＝助言的になるため。
  書けるのは「前回はこの数字 → いまはこの数字」という事実の対比だけ
- **既存記事は絶対に上書きしない**（同名があれば末尾に `-<YYYY-MM>`）
- 除外は**本レーン内の90日ローテーションだけ**に縮小（大きな動きがあれば例外可）

**海外株の候補源（実測して決めた）:**

⚠️ **個別海外企業のランキングはリポジトリに存在しない**（`hot-assets` は米国セクターETF11本、
シグナルの universe は18銘柄で個別株ゼロ）。そこで既存の git 追跡ファイル2つで代用した：

1. `earnings-calendar.json` の `us`（個別企業＋決算日）で**発表から2営業日〜14日**の会社
   — 🔑 決算直後は数字が揃っていて「数字で見る」シリーズと最も相性がよい
2. ①が空なら**直近15〜60日**の `guide-news-*.html`／`NEWS_LEDGER.md` で主役だった海外企業（速報へリンク）

**日米は交互に回す**＝台帳の最新1件と違うほうを第1候補にする（初回は日本株）。

**海外の一次情報（手元実測 2026-08-31・すべて200）:**

| 用途 | URL |
|---|---|
| 提出書類の一覧 | `data.sec.gov/submissions/CIK<10桁ゼロ埋め>.json` |
| 書類の本文 | `www.sec.gov/cgi-bin/browse-edgar` |
| 決算リリース | 各社IR（例 `investor.nvidia.com`） |

🔑 **§1④「会社自身が挙げるリスク」の米国版＝10-K の "Item 1A. Risk Factors"**（有報「事業等のリスク」と同じ役割）。
⚠️ SEC は User-Agent に連絡先を名乗ることを求めるので、**サイト名とドメインを名乗る**
（🚨 **個人のメールアドレスは書かない**）。🔑 これは**UA偽装ではない**——bot判定の迂回は禁止のままで、
求められた通り身元を名乗るのは別物。名乗っても弾かれるならエスカレして止まる。

---

**🔥 追加で塞いだ穴：既刊との重複（オーナー指摘）**

オーナーから「NVIDIAとAMDは過去に記事で書いてあるはずなので、内容が被らないように」と指摘を受け、
**実際に穴があった**。重複チェックは①COMPANY_LEDGER（**新規＝空**）②ニュースレーン直近14日、の2つしか無く、
**レーン発足前の既刊を見ていなかった**。

実測＝個別1社を主役にした記事は **8本（7社）**。うち**日本株4社は選定元にそのまま出てくる**：

| 会社 | コード | 既刊 | 衝突の危険度 |
|---|---|---|---|
| キオクシアHD | 285A | **2本**（直近が2026年8月） | 🔴 **2026-08-31 時点で gainers 1位**＝初回で踏む寸前だった |
| トヨタ自動車 | 7203 | 1本（2026年5月） | 🟡 |
| ソフトバンクグループ | 9984 | 1本（2026年5月） | 🟡 |
| オリエンタルランド | 4661 | 1本（2026年6月） | 🟡 |
| NVIDIA / AMD / TSMC | 米国株 | 各1本 | ⬜ **衝突しない**＝`jp-rankings.json` は**日本株のみ**で、米国株のランキングファイルは存在しない |

塞いだもの：

- COMPANY_GUIDE §2-1 に **手順3「既刊との重複確認」**を新設（上の表＋除外期日）。
  **既刊2本以上は365日・1本は最新の既刊から180日**あける
- 🔑 **表だけに頼らない**＝表は必ず古くなるので、**毎回 `ls guide-*.html` と guides.html を社名・コードで grep** させる
- 期日を過ぎて書くときも、構成①②（会社概要・歴史）は**要約に留めて既刊へリンク**し、
  主役を④（会社自身のリスク）⑤（上がる材料／下がる材料）に寄せる。リンクは**時点を明示**する
- プロンプトの「要点再掲」にも同じものを手順2として入れた（キオクシアの危険を名指しで警告）

⚠️ **既刊のタイトル自体が、いまのゲートの反例になっている**：「AI半導体ブームの**本命銘柄**」
「孫正義の**最大の賭け**」「**復活**3シナリオ」。手本にしない旨をプロンプトに明記済み。

### ⚠️ この作業で私（Claude）が起こした事故 3件（同じ轍を踏まないため）

1. **プロンプト更新の1回目で2つ壊した**＝①「賭」を誤字にした ②**「残った候補から時価総額の
   大きい順に1社」という選定の詰めを落とした**（除外条件だけ書いて、選び方を書かなかった）。
   修正リクエストが1度 **401（OAuthトークン期限切れ）**で弾かれたが、再送して**両方修正済み**
   （`updated_at` 2026-08-31T12:48Z）
2. 🚨 **このファイルを一度0バイトにした。**原因＝Python で `open(p,"w",encoding="utf-8").write(s)` は
   **開いた時点で中身を消す**ので、`.write()` がエンコード例外で落ちると**空のファイルが残る**。
   GitHub 側（`b73d859`）から curl で復元した。
   🔑 **対策＝先にエンコードしてから開く**（`data = s.encode("utf-8")` を実行してから `open(p,"wb")`）。
   これなら例外が出てもファイルに触れていないので無傷
3. **引き金は絵文字の書き方**＝Python のソース文字列に絵文字を**サロゲート対のエスケープ**
   （U+D83D のような単独では不正なコードポイントを2つ並べる形）で書いたため、UTF-8 に変換できなかった。
   ⚠️ **絵文字はそのままの文字で書くか、コードポイント1つ（U+1F534 形式）で書くこと。**
   さらに Bash のヒアドキュメントは**バックスラッシュのエスケープを1段食う**ので、
   二重に書いたつもりが単独のサロゲートになる

### ⏭ この件で残っている判断（オーナー）

1. **7本の既存個別銘柄記事**（NVIDIA・AMD・トヨタ等）に、いまのゲートなら通らない表現が残っている。
   直すか・古い記事として残すかは未決。**新レーンには影響しない**（手本にしない旨を明記済み）

## 🆕 2026-08-29 夜: 決算の仕分け（探索・オーナー仮説を確かめた）

記録＝**`research/_jp_earnings_selection_findings.md`（新設）**。⚠️探索（事前登録なし）。
🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）

---

## ✅ 2026-08-29 夜: 事前登録簿の改竄検出（Q45）→ **無効化して Q48 として再登録・解決済み**

`mw evolve` が `❌ 事前登録違反: Q45 の本文が登録後に変更されている` を出す。**調査結果＝私の Q46 追記が原因ではない**:

- Q46 挿入前の状態を復元して再計算しても同じ hash（`0fefbd1a…`）＝登録簿の `c58f8e8a…` と不一致
- **登録済みQのうち一致8 / 不一致1（Q45のみ）**＝ハッシュ関数や行末の問題ではなく、Q45 の本文が実際に変わっている
- ⚠️ **原状回復できない**: `research/hypothesis_queue.md` は **SYNC対象外＝リモートに無い（404）**、
  ローカルに `.bak` も無い、gitでもない。**何がいつ変わったかを再現する手段がリポジトリ内に存在しない**
- 💡 **唯一の可能性＝OneDrive の版履歴**。作業フォルダはOneDrive配下なので、Web UI から
  8/11（登録日）〜8/28 の版を開けば差分が見えるはず。**これはオーナーの手が要る**
- 📌 **登録簿を書き換えて黙らせるのは禁じ手**（改竄検出の意味が消える）。ルールどおりなら
  「Q45 を改竄検出により無効化し、同じ設計文を新Q番号で再登録」が正しい直し方＝**オーナー判断**
- ℹ️ 実害の範囲＝`mw evolve` が exit 非0 になるだけ。Actions/番人には連鎖しない（`mw evolve` は手動実行）

### 対処（2026-08-29・オーナー判断「無効にして再登録」）

- **Q45 を無効化**し、`research/hypothesis_queue_archive.md` の【2026-08-29 無効化】節へ退避（＝無効化時点の本文をそのまま保存。改竄前は復元不能）
- **同一本文を Q48 として再登録**（`### Q48`・`📝 事前登録: Q48 を登録簿に記録（2026-08-29）`）。新設した `- 再登録の経緯:` 欄に経緯・限界・根拠を全部書いた（この欄も凍結対象）
- 🔒 **登録簿の Q45 の sha256 は書き換えていない**（`c58f8e8a…` のまま）。番人が文書化した手順どおり `"archived": "2026-08-29"` と `"invalidated"` の理由文を**追記しただけ**
- ✅ `python _doctrine_check.py` = `✅ DOCTRINE check OK（anchor 44 件突合 / 登録簿照合済 / warning 1）`（残った warning 1 は無関係＝`_jp_turtle_tracker.json` が DOCTRINE.md より新しい）

**再登録が正当だと判断した根拠＝Q45 は一度も検定していない**（3点とも実物で確認）:

1. 状態は登録以来 **⏳未着手**
2. **本検定スクリプトが存在しない**（`research/` にあるのは採取 `_lvh_event_harvest.py`・台帳 `_lvh_build_ledger.py`・解決 `_lvh_codemap.py`・検出力 `_lvh_power.py` のみ）
3. 検出力 `_lvh_power.py` の print 文を全数確認＝**N・日数・銘柄数・σ・MDE と対照側の p0/ρ しか出さない**。コード内に「平均値は意図的に出さない」「イベント標本の結果は見ていない」と明記

⚠️ **開示**: (a) **イベント標本の σ（23.79% 等）は観測済み**＝ばらつきは見た。方向も効果量も見ていないが**完全なブラインドではない** (b) 原本が復元不能なので **「Q48 が Q45 と同一設計である」ことは証明できない**＝2026-08-29 時点の本文をもって**新規に凍結し直したもの**として扱う (c) OneDrive の版履歴を見れば差分が分かる可能性は**まだ残っている**（無効化は取り消せないが、何が変わったかの記録は取れる）


---

## 🆕 2026-08-29 夜: Q46 登録（寄り天売り）＝A2 の実行可能性チェックを通した

オーナー指示「A2の実行可能性チェックを進めて」。**関門は通った**が、通したことで効果量が弱まった。

### 実行可能性（実測）

| 関門 | 結果 |
|---|---|
| 制度信用で売れるか（貸借銘柄） | ✅ J-Quants `equities/master` の `MrgnNm` で判定できる（割合は手元だけ・`_jp_margin_class.json` に保存） |
| 逆日歩・規制の要注意（日々公表銘柄） | ✅ **1/100件**＝ほぼ無い |
| 流動性 | ✅ 代金中央値134億円・1日3.1件 |
| 空売り価格規制（アップティック） | ⚠️ **未反映**。51単元超は直近価格以下で売れない＝「下がる寄り天を売る」と最も相性が悪い |
| 貸株在庫（一般信用） | ⚠️ **プログラムから確認不能**（証券会社ごと） |

🔑 **売れない銘柄を外すと効果が弱まる**: 非対称の差 −19.0%（p=0.021）→ **貸借限定で −16.5%（CI[−31.7〜+0.8]・p=0.061）**。
外した14行は急落率50.0%・平均−2.23% ＝ **エッジの一部は「売れない銘柄」に集中していた**（Q46に限界として明記）。

### 登録したもの

- **`research/hypothesis_queue.md` に Q46 を追記→登録簿に記録済み**（`mw evolve` が sha256 を固定）
- 主要評価指標＝**非対称の差**（平均r15mは**検出力が出ない**＝N=300でもMDE 0.54% > 効果量0.45%。
  非対称の差はN=300でMDE 10.9pp < 16.5%＝判定できる。**この事実を登録時に自己申告**）
- 判定＝**前向きN=300 到達時に1回だけ**（≒96営業日＝2027-01中旬）。昇格しても候補の旗立てのみ
- トラッカー **`_jp_gapup_short_tracker.py` 新設**＋`_research_trackers_daily.py` に登録。
  実行確認済み（前向きN=0＝登録日より後の行がまだ無い＝正しい挙動）

---

## 🆕 2026-08-29 夜: 寄り付き研究＝先着ラベルを実装／逆の視点で「急騰の法則」は無いと確認

研究記録＝**`research/_jp_open_intraday_findings.md`（新設・ローカル専用）**。⚠️全て探索（事前登録なし）。
先行研究 `_jp_open_gap_findings.md` の4本は**すべて「ギャップ＝前日引け→寄り」**が対象で、
**寄り付いた後の窓（5〜15分）は未着手**だった。そこを初めて検証した。

### ① `jp_open_logger.py` に先着ラベルを実装（オーナー承認）

`mfe15`/`mae15` は5分足3本の max/min ＝**順序が消えていた**ので「+2%と−2%のどちらが先か」が
分からず、方向＝期待値の検定ができなかった。ここを塞いだ。

- 新列 **`ft2`**（up/down/**same**/none。`same`＝同一バー内で上下とも触れた＝**順序不明を不明と言う**）
  ＋ **`b1h,b1l,b2h,b2l,b3h,b3l`**（バーごとの高安を寄り値からの%で生保存＝**後から任意の閾値で復元可**）
- `ensure_header()` を新設＝列を増やしたとき既存CSVを新ヘッダへ一度だけ書き換える（冪等・`.bak` を残す）。
  **実行済み: 1,872行そのまま・既存値の完全一致を照合・`jp-open-log.csv.bak` 作成済み**
- テスト **`_test_jp_open_logger.py` 新設＝18/18 PASS**
- **実データで通し検証**（LOGを一時ファイルへ差し替え・`--date 2026-08-28`）＝40行・21列・
  ft2分布 none29/up9/down2。例: 2160 は b1h=2.388 で1本目に+2%到達→`up`（照合済み）
- ⚠️ `jp_open_logger.py` も `jp-open-log.csv` も **SYNC禁止（🔴黒・ローカル専用）**＝
  **この改修はリポジトリにバックアップが無い**。本番反映は月曜 09:30 のWindowsタスクから

### ② 検証した仮説と結果（オーナー仮説2つ）

| 仮説 | 結果 |
|---|---|
| **注目度＝前日ランキング掲載** | ✅ **当たり**。掲載1,719件の急騰率9.1% vs 非掲載(◎○のみ)153件0.7%＝**13倍**（+8.4pp・CI[+5.8〜+11.2]・p<0.001・FDR✅）。値上がり側も値下がり側も動く＝効いているのは方向でなく注目度。⚠️**急落率も同じだけ上がり**（11.7% vs 0.0%）、方向指標 `pos` の差は −0.048・p=0.317＝**方向のエッジ無し** |
| **材料＝ニュース** | ⏳ **未決**。前営業日に決算あり(N=35)の急騰率20.0%（+10.4pp・CI[−0.7〜+30.3]・p=0.069・FDR不通過）。急落率17.1%＝対称。大量保有(N=39)は+1.0pp・p=0.938＝効果なし。**決算を判定できる行が557/1,872**（カレンダー蓄積が7/29開始）＝Nが足りないだけ |

🔎 **手がかり1つ**: 材料あり銘柄は **r5m −0.59% → 5→15分 +0.47%**（材料なしは −0.14%→+0.12%）＝
「寄り直後に投げて戻す」形。**N=45で未検定**。決算の蓄積が進めば検定できる（判定目安 2026-09-01）。

### ③ 逆の視点（急騰群だけを集める）＝「急騰の法則」は見つからなかった

急騰157件の共通点を数えると「代金≥80億が58.6%」等が出るが、**急落群では67.2%**＝共通点ではない。
2特徴の組合せも上位5件すべて検定で不成立（最良でも p=0.445）。

**唯一の強い非対称は逆向き**＝`gap≥+4%`（ギャップアップで寄った）**N=114 で急騰13.2% / 急落33.3%**・
平均r15m −0.73%・非対称 −19.0%（CI[−33.3〜−2.8]・p=0.021・**ただしBH-FDRは不通過**）。
先行研究①および**積み残しA2「裏返し＝寄り天売り」**と同方向。1日3.3件・代金中央値134億円。
🚧 **売り側なので実行可能性の確認が先**（信用売り可否・逆日歩・空売り規制・貸株在庫）＝A2が止まっている関門と同じ。

---

## 🆕 2026-08-29 夕: 日本株ランキングの鮮度ガード（番人①に追加＋新設§⑫）

オーナー確認「値上がりランキングや信用残はJ-Quantsから？」→ **違う**ことを実測で確定した。
`build_jp_rankings.py`＝**Yahoo価格のみ**／`build_jp_margin.py`＝**JPX公式の日次Excel**、どちらも**キー不要**。
J-Quantsを使うのは①騰落レシオ（8/22新設・**Actions上で動く唯一のJ-Quants利用**＝だからSecretが初めて必要になった）
②`_`始まりのローカル専用5本（スクリーナー／日足レイク／決算カレンダー／大量保有）だけ＝
どのワークフローからも呼ばれていないことを確認済み。

### 直した2点（オーナー承認）

1. **番人①に `jp-rankings.yml` を追加**（閾値 **30h**・warn）。hot-assets 最上段を作る唯一のジョブなのに
   監視対象外だった。閾値は実測で置いた＝直近30runの日跨ぎ間隔は 24〜25h、**8/27は1日まるごと
   スキップされて 33.5h**あいた＝その形を捕まえる幅
2. **番人 §⑫「日本株ランキングの鮮度」を新設**。①は「走ったか」しか見ない死角＝**データ側**で見る。
   `jp-rankings.json` の `asof` と**上流(Yahoo)自身の確定最終営業日**を突き合わせる
   （祝日カレンダーを持たずに済む／場中は当日の未確定バーを1本落とす＝番人は09:30 JST＝場中に走るので
   これが無いと毎朝誤検知する）
3. **`build_jp_rankings.py` に2つのガード**:
   - **日付混在ガード**＝銘柄ごとの最終バー日付の多数派を asof とし、少数派の銘柄は落とす
     （別々の営業日の騰落率を1つの表に混ぜない）
   - **巻き戻しガード**＝取れた営業日が前回より古ければ**書かずに終了**（前回分を温存＝次の回に委ねる）
- テスト **`_test_jp_rankings_freshness.py` 新設＝16/16 PASS**（A7は実際に起きた 8/29 04:34 JST の形を固定）
- **本番で 🟡→🟢 の両方を実測**（＝この検査が本当に区別できることの証拠）: 修正前 `🟡 asof=2026-08-27 / 上流=2026-08-28` → `jp-rankings.yml` を手動起動して **asof 2026-08-28・universe 399 に復旧** → 再走で `✅ 🟢 asof=2026-08-28（上流の確定最終営業日と一致）`。①にも `日本株ランキング: 成功 0.0h前` が出た
- ℹ️ `jp-margin.json` は `asof=2026-08-27` のままだが、JPX「日々公表銘柄」が**翌営業日公表**＝仕様どおりの遅れ。同じ物差しで鳴らすと誤検知になるので ⑫ の対象から外してある

### 🔍 実測した事象（原因は上流の時刻・うちのコードではない）

- 8/26夕→8/28未明で **jp-rankings の cron が1日スキップ**され、以後 実行時刻が **17時台→03:30〜05:10 JST** へ移動
- その早朝の回では **Yahoo がまだ 8/28(金) の日足を返しておらず** `asof=2026-08-27` で完走
  （同じ時刻に日本から叩くと 8/28 が返る＝**リージョン/エッジ差の可能性**）。
  ジョブは success・commitは「No changes」＝**成功したままライブが1営業日古い**という静かな嘘
- ⚠️ §⑫ の限界＝**ランナーから見える上流**と突き合わせる。ランナー側も 8/27 までしか見えない回は🟢になる
  （そのときは生成もできない＝行動可能な差だけを鳴らす、という意味では正しい挙動）

---

## 🆕 2026-08-29: 🔴未決2件の実測確認 ＋ 番人 §⑩ の「永久に無音」穴を塞いだ

オーナー指示「🔴未決の2件から続けて」。**2件とも実測の結論は「オーナーの手が要る状態のまま」**
（下の §③ の表は不変）。その確認の過程で、番人が7日間🟢で嘘をついていた穴が見つかったので塞いだ。

### ✅ 実測した2件の現状（推測ではなく API/ライブで確認）

| 🔴 | 実測結果（2026-08-29 15:50 JST） |
|---|---|
| **JQUANTS_API_KEY 未登録** | **まだ未登録**。`GET /actions/secrets` の一覧に無い（登録済み8件＝ALERT_RECIPIENT / EDINET_API_KEY / GEMINI_API_KEY / GMAIL_APP_PASSWORD / GMAIL_USER / MY_TRADES_CSV_URL / NEWSAPI_KEY / YOUTUBE_API_KEY）。リモート `touraku-history.json` は 404・`market-health-history.json` の `health.touraku_ratio` は `last_ok:null / points:0`・ライブ market-health.html は「N/A 取得不可」。**壊れてはいない**（8/22 の申告どおり）が、**7日間ずっと暗いまま** |
| **弁護士相談の予約** | ⛔ **同日夕に「見送り」で決着**（オーナー判断）。期日ゲートは取り消し済み＝ai-tsukaikata commit `a42642e`。**グレーは恒久的に白のみ設計**。詳細は上の 8/29 夕の節 |

### 🐛 見つけて直した穴 — 番人 §⑩ が「一度も取れていない系列」を永久に見逃す

**証拠**: 8/28 の automation-health は `✅ 🟢 監視 5 系列すべて閾値内（観測開始前 1 本）` と報告していた。
その「観測開始前 1 本」＝ touraku_ratio は**8/22 に追加してから一度も点が入っていない**。
`eval_series_health` は `last_ok=None` を「新設初日を赤くしない」ために無条件で見逃しており、
**その猶予に上限が無かった**＝設定漏れ（今回は APIキー未登録）は永久に🟢のまま隠れる。
＝ 8/5 の教訓「**壊れたのにアラートが鳴らない経路を疑え**」の同型。

- `build_health_history.py`: `SERIES_META` に **`since`（監視開始日）** と `pending_hint` を追加。
  **`PENDING_GRACE_DAYS = 3`**（自己修復は最初の成功runで1年ぶん埋める＋1日2回runなので3日で6回＝
  正常なら翌日に点が入る）。`eval_series_health` は**4要素タプル**を返すよう拡張
  （`stale, pending, watched, overdue`）。`pending` は従来どおり全件＝表示は壊さない
- `check_automation_health.py` §⑩: `overdue` があれば 🟡 warn（緑にしない）。
  系列に `pending_hint` があれば原因候補も本文に出す
- テスト `_test_health_history.py` に **L1〜L5 を追加＝60/60 PASS**
  （L1は**本番の実データ形をそのまま固定**・L4 は新設当日を鳴らさない性質・L5 は since 書き忘れ検知）
- **本番で実測済み**: sync 後に `automation-health.yml` を手動起動 → run `33239656779` で
  `🚨 🟡 一度も取れていない系列 1/5: 騰落レシオ(25日)（新設から7日・猶予3日…）` を Issue #4 に投稿
- ⚠️ **副作用（意図的）**: JQUANTS_API_KEY を登録するまで**毎朝この🟡が Issue #4 にコメントされる**。
  止め方は「登録する」か「系列ごと落とす」の2択（黙らせるだけの3択目は作らない）
- 🔑 `sync` は `check_automation_health.py` で🚫stale になった（同日午前に別経路で ⑪ が入ったため）。
  **反射で --force せず**、リモート raw を取り直して diff → 削除・変更行が**自分が書き換えた2行だけ**で
  あることを機械照合してから `--force`（定石どおり）

### 📌 同日に確認した別件（対応不要）

- **main の force-push（8/29 01:11 UTC・299コミット）は同日午前に復旧済み**
  （`ea2d79ca restore:` ＋ `fc290b10 feat(番人): ⑪`）。`39b939e6...main` は **behind 0**＝欠落なし。
  番人 §⑪ が30時間ウィンドウで再掲するだけ（時間経過で消える）
- **Issue #5（health-check 8/29 00:07 JST「index.html の日付が古い」）は自己解消**。
  ライブ index の最終更新は **2026年8月29日 13:21 JST**＝正常。閉じてよいかはオーナー判断
- **automation-health は 8/29 の定時（09:30 JST）に走っていない**（最後の schedule 実行は 8/28 11:35 UTC）
  ＝ Actions の cron スキップ。今回は手動起動で代替した


## 🆕 2026-08-22 午後: 積み残しの設計書差分＋ブランドカラー Phase 2 を実行

オーナー指示「保留中の作業をすべて進めて」に対し、対象を3点に絞って実施（他は
オーナー本人の判断／作業が要る項目のため対象外にした＝下記「オーナーの手が要るもの」節は不変）。

### ① market-health-history 設計書の差分＝騰落レシオを5系列目として追加

`docs/superpowers/specs/2026-08-19-market-health-history-design.md` §3 が「別物問題」を理由に
チャート対象外にしていた騰落レシオを、8/22午前の欠陥A対応（J-Quants方式）でブロッカーが解消したのを受けて
5系列目として実装した（設計書 §11 に詳細）。

- `build_health_history.py` に `fetch_touraku_ratio_series()` を追加。**ネットワークは叩かない**＝
  `build_touraku_history.py` が集めた `touraku-history.json` をローカルで読み、日付ごとに25日窓の
  `ratio25` を計算するだけ（式は build_touraku_history から import＝複製しない）
- `ZONES["touraku_ratio"]` を新設し、`generate_market_news.py` の `analyze_touraku()` が持っていた
  ハードコード閾値（底値圏<60／売られすぎ60-80／通常80-120／買われすぎ120-140／過熱圏140-）を
  数値そのままで移設。`analyze_touraku()` は `classify_zone("touraku_ratio", ...)` を呼ぶだけに置換
  （リファクタ前後で戻り値が完全一致することをローカル実測で確認）
- 🐛 **実装中に見つけたバグ**: `update-market-news.yml` は元 `build_health_history → build_touraku_history`
  の順だった。`fetch_touraku_ratio_series()` はローカルJSONを読むだけなので、この順だと当日ぶんの
  更新前を読んで**touraku_ratio系列だけ毎日1日遅れる**。`build_touraku_history → build_health_history`
  に入れ替えて修正
- ⚠️ **stale_days=10 は暫定値**。touraku-history.json は2026-04-16開始でまだ年末年始を跨いだ実測が無い
  （実測最大間隔は6日＝GW想定）。他系列と同じ「実測+1日」まで詰めるのは2027年初に見直す
- テスト `_test_health_history.py` を D9〜D12・K1〜K5 で拡張＝**全55/55 PASS**（新設5件含む）。
  ローカルで `build_health_history.py` を実行し、touraku_ratio 62点・最新116.8%（2026-08-21時点）・
  `classify_zone` が「通常」🟢に分類することを実測確認
- push 済み（コミット `1de67ad`）・`update-market-news.yml` を手動 trigger 済み。
  ⚠️ **リモートの `touraku-history.json` はまだ存在しない**＝`JQUANTS_API_KEY` シークレット未登録のため
  （§Aで既知）。**このチャートが実際にデータを持つのは、オーナーがシークレットを登録した後の初回runから**
  （自己修復ロジックで自動的に約4ヶ月ぶん埋まる。手動作業は不要）
- 🚨 **verify中に見つけた別の実害バグ（今回の変更が原因ではない・当日朝の欠陥A対応コミットが原因）**:
  `update-market-news.yml` の「Commit and push」ステップが `git add ... touraku-history.json` を含んでいたが、
  `JQUANTS_API_KEY` 未登録の間はこのファイル自体が存在しない（`build_touraku_history.py` が例外を握り潰して
  保存せず終了するため）。**存在しないパスを `git add` に混ぜると他のファイルも道連れで exit 128 になり、
  コミット全体が失敗する**＝欠陥A対応コミットが乗った 8/22 朝以降、update-market-news.yml は**生成には
  成功するが毎回 push だけ失敗し、6コアページが一切更新されていなかった**（実測: このセッションで trigger
  した最初の2回が同じ理由で failure）。`if [ -f touraku-history.json ]; then git add touraku-history.json; fi`
  に修正（コミット `a87d87e`）→ 3回目の trigger で成功（run 32556895773・全ステップ success）。
  **ライブでの実測確認済み**: Contents API で `market-health-history.json` に `touraku_ratio` キーが
  追加されていること／`market-health.html` の4チャート（VIX・CNN・Crypto・バフェット）が正常表示・
  既存の騰落レシオ・ゲージカードが `N/A 取得不可` を正しく表示（`analyze_touraku(None)` のリグレッション無し）
  を確認

### ② ブランドカラー Phase 2 適用

`apply_brand_color.py --phase 2 --include-cloud --apply` を実行。dry-run 時点で対象370ファイル中
**変更が要ったのは18ファイル・54箇所だけ**（大半のSYNC登録済み記事＋生成スクリプト8本は既にPhase2相当の
スタイルだった＝「承認済み・実測306本895箇所」という旧見積りは実測と乖離していた。実際に差分があったのは
主に直近のクラウド自動生成記事）。sync dry-run では18件中17件が**内容一致でスキップ**（＝ライブは既に
その配色）、実送信は `guide-margin-trading.html` の1件のみ。62/62 の既存回帰テスト（`_test_apply_brand_color.py`）
は全PASS。同じコミット `1de67ad` で push 済み

### ③ 副次的に見つけた/直したもの

- `_pull_mirror.py --apply` でローカルミラーが11本遅行していたのを解消（クラウド公開済み・ローカル未取得）。
  取り込んだ4本（`guide-counterparty-risk.html` 等）が `mw check` で SYNC_FILES 未登録エラーになったため、
  `sync_to_github.py` の SYNC_FILES に追加登録（`_pull_mirror.py` 自身が印字する定型の次の手順どおり）
- ⚠️ **未対応（今回のスコープ外・既存の別問題）**: `mw check` の警告33件（guides.htmlカード未掲載4本／
  ナビCSS max-width欠落11本／back-to-topボタン欠落3本）はすべて今回の変更と無関係の既存問題。触っていない
- ⚠️ **無関係の既存テストフレーク1件**: `_test_publish_link_gate.py`「実例6件すべてを検出」が
  `guide-proverb-soba-no-kane-tako-no-ito.html` を検出できず1/7失敗。この記事は現在ローカルに実在するため
  （ミラー取り込み等で存在するようになった）、テストの固定フィクスチャ（過去の壊れリンク実例）が
  現状と合わなくなっただけ＝コードのバグではない。今回は直していない

---

## 🚩 次のセッションは、ここから（状態はすべて 2026-08-19 22:35 JST の実測）

### ① 最初にやること — ✅ 格言キューは補充済み（8/19 夜・オーナー判断）

**#40〜45 の6本を `drafts/PROVERB_GUIDE.md` に追加してリモート反映済み**（commit `89b8af8`・実測でリモート45行）。
明日 8/20 10:12 の routine は **#40「株価は美人投票」** を取るはず。**次の枯渇は 8/26 頃**。

補充した6本＝#40 美人投票（ケインズ・出典明示）／#41 価格は支払うもの、価値は手に入れるもの（グレアム帰属は諸説あり明示）／
#42 阿呆になりて買いのタネ蒔け（本間宗久・#22の対句）／#43 知ったらしまい／#44 強気も弱気も儲かるが豚は屠られる（作者不詳と明示）／#45 利は元にあり。
**既存39件＋リモート公開 guide 記事347本と突合して重複ゼロを実測**。各行に「既存記事と被らせない線引き」を芯として書き込んである
（例: #41 は `guide-per-pbr.html` が指標の計算なので、こちらは指標を使う前の考え方に限定）。

🔑 **キューの ✅公開済 マークは当てにならない**＝proverb/scam とも routine はマークを書かない。
**数えるときは公開ファイルの実在で数える**（`guide-proverb-<slug>.html` が live 200 か）。

📌 **詐欺レーンは残5本（#6〜10）＝8/24 頃に枯渇**。オーナー判断は「8/24 前に再判断」＝**次に来るのはこれ**。

### ② automation-health ⑧ — ✅ 修正して本番データで緑を実測

`book-watch-weekly` が永久に滞留と誤検知される件（成果物は `guide-new-books.html` で名前が一致しない）を修正。
**`normalize_target()` は触っていない**＝表記ゆれ（同じものの別表記）とは別物なので、**対応表 `TARGET_ARTIFACT`**（`check_automation_health.py`）を新設し、
**表示名はルーティン名のまま・実体照合だけ別名に飛ばす**形にした。リモート反映済み（commit `547d193`）。

- **入れる前に過去全件で誤検知を測った**（8/18 の教訓どおり）: リモートの実 `REVIEW.md`（見出し48件・🚩12件）×リポジトリ直下486ファイルで
  7/27〜8/19 の24日ぶんを回し、**変わったのは book-watch の判定だけ・他11件の🚩は全日で不変**。
- 本番データで `check_escalation_backlog` を実行＝**滞留0件・未対応🚩 0件**（修正前は「book-watch-weekly（4日放置）」）。
- 回帰テスト `_test_escalation_backlog.py` に **F1〜F6 を追加＝26/26 PASS**（別名が効くこと／実体が無ければちゃんと残ること／
  表示名を別名に置き換えないこと／対応表に無い対象は従来どおり／キーが増えたらテストも更新する、を固定）。

### ③ オーナーの手が要るもの

| 件 | 状態 |
|---|---|
| ⛔ **弁護士相談＝見送りで決着（2026-08-29 オーナー判断）** | 予約しない。設計の2分岐のうち「相談しない」側を確定＝**グレー全域は恒久的に白のみ設計**。ai-tsukaikata `tools/check_freshness.py` に `LAWYER_CONSULT_DECLINED` を新設して催促を停止（`LAWYER_CONSULT_DONE` は False のまま＝事実を偽らない）。資料 `_lawyer_consult_2026.md` は破棄せず論点として保管 |
| **Issue #4 を閉じてよいか** | 中身（#065/#067）は解決済み。8/19 夜時点で **⑧の指摘も解消**＝閉じられる状態 |
| **詐欺レーンの補充判断** | 残5本・8/24 頃に枯渇。今回は「触らない（8/24 前に再判断）」を選択済み |
| 未完タスク | ブランドカラー **Phase 2**（承認済み・実測306本895箇所・`--phase 2` 実装済み）／**AdSense 再申請** |

### 🚩 8/19 夜に見つけた別件 — `sync_to_github.py --dry-run` が**黙って本番 push していた**

`--dry-run` を解釈するのは `batch_upload()` だけで、**`--batch` を付けずに `--dry-run` だけ渡すと逐次パスに落ちて実際に push する**。
今回それで `check_automation_health.py` が「確認のつもり」で本番反映された（結果は意図どおりだったので実害なし・
巻き戻しも無し＝cloud が新しい2ファイルはちゃんと🚫で止まっていた）。
**修正済み**＝`--dry-run` 単体なら `--batch` を自動付与する（`sync_to_github.py` の `main()`）。
⚠️ **この修正はローカルにしか無い**（`sync_to_github.py` は SYNC禁忌＝リモートはクラウド用スタブ）。ローカル専用ファイルは
**リポジトリにバックアップが無い**ので、PC が飛ぶと消える。

### 🆕 市場健康度の「毎日の変化」チャート — 実装完了（オーナー依頼・8/19 夜）

`market-health.html` に4系列の日次推移チャートを追加した。**過去1年をバックフィル済み＝公開初日から線が出る**。

- 仕様書 `docs/superpowers/specs/2026-08-19-market-health-history-design.md`（**§10＝実測で変えた設計判断**）
- 実装計画 `docs/superpowers/plans/2026-08-19-market-health-history.md`
- 新規 `build_health_history.py`（SYNC入り）／`market-health-history.json`（**SYNC禁忌**）／テスト `_test_health_history.py`（**44/44 PASS**）
- 収集は `update-market-news.yml` に相乗り（生成の**前**・`continue-on-error`）。見張り番は automation-health **§⑩**

**チャートにした4系列**＝米VIX ／ CNN恐怖&強欲 ／ Crypto恐怖&強欲 ／ 米バフェット指数。
**入れなかったもの**＝日経VI（無料の直接ソースが存在しない。`^NKVI` 等すべて404）／騰落レシオ（下記の欠陥を先に直す）／
CAPE・日経予想PER（元データが月次・週次＝日次チャートに向かない）。

🔑 **実装中に4つ、推測が実データと食い違った**（全部 §10 に証拠つきで記録済み）:

1. **FRED は Actions からも届かない**（設計時は「Actions なら届く」と想定）。ワークフローは success のまま
   gdp=None で完走していた＝**握り潰しは静かに嘘をつく**。→ 世界銀行 API（キー不要・年次）に差し替え
2. **`^W5000` の単位を校正した**＝2026-04-20 の指数 71,240.01 ÷ GDP 30,769.7 = 231.5% に対し、
   同日にサイトが手動で載せていた参照値は 232%。差 0.5pp で**1ポイント≒10億ドルが正しい**と確認（テスト J3 で固定）
3. **Crypto恐怖&強欲に CNN の区分を当てていた**（既存の欠陥）。両ソースの全公開値で境界を実測すると別物で、
   値46をサイトは「中立」、発表元は "Fear" と呼んでいた。→ 各ソース自身の区分へ分離
4. **停止検知の閾値「一律3日」は誤り**。353日ぶんを日毎に回した誤検知＝一律2日:174回／**一律3日:24回**／
   一律4日:2回／**系列別:0回**。実測の最大間隔（vix4・cnn4・crypto1・buffett5日）から系列別に置いた

### ✅ 2026-08-22: 既存の欠陥3件（A・B・C）すべて対応完了

| # | 内容 | 状態 |
|---|---|---|
| B | vix.html の警戒ライン・恐怖ラインの点線 | **修正済み・ライブ確認済み**。`build_vix_html` の `<head>` に `chartjs-plugin-annotation` の `<script>` を追加（他ページと同じ1行）。本番vix.htmlで `Chart.getChart().options.plugins.annotation.annotations` に2件登録されていることをJS実行で確認 |
| C | ダークモードが5ページ（vix/charts/hot-assets/calendar/market-health）で機能しない | **修正済み・ライブ確認済み**。根本原因は `site-search.js` 単体ではなく、**`safe_write()` が全ページに自動注入する `NEWSLETTER_FORM`／`BACK_TO_TOP` の `<style>` ブロック**（body.dark対応ずみの自己完結ウィジェット）が、ページ本体より先にDOMへ乗る位置にあり、判定JSの「`body.dark` セレクタが1つでもあれば明示ルールあり」という緩い判定に誤ってヒットしていた（index/guidesは自前の本体ダークCSSを別途持つので症状が出なかっただけ）。3箇所の注入元（site-search.js の動的`<style>`／NEWSLETTER_FORM／BACK_TO_TOP）に `data-mw-scoped="widget"` を付け、判定JS（7箇所すべて）がそれをスキップするよう修正。本番vix.htmlで `toggleTheme()` 実行→背景が実際に `#0d1117` になることを確認 |
| A | 騰落レシオが別の指標だった件 | **修正済み・J-Quants方式で本番実装**（オーナー判断＝J-Quants方式を選択）。詳細は次項 |

#### A の詳細（8/22・J-Quants方式で実装完了）

- **一次ソース（nikkei225jp.com）は直せない**（ページ構造変更＋robots.txtがJSONエンドポイントをDisallow）。旧フォールバック（TOPIX ETFの日次騰落"日数"を銘柄数の代わりに使う近似）は指標として別物だった（詳細は上の調査ログ）ため削除。
- **新規実装 `build_touraku_history.py`**（J-Quants `equities/bars/daily`＋`equities/master` で東証プライム全銘柄の終値を取得→前日比で値上がり/値下がり銘柄数を集計）が `touraku-history.json`（**SYNC禁忌**＝Actions生成・`check_site_consistency.py`のSYNC_FORBIDDENに登録済み）へ日次で追記。`generate_market_news.py` の `get_touraku_ratio()` はこのJSONから直近25営業日ぶんの `ratio25()` を計算する（一次ソースの生死に関わらず安定動作）。
- **収集は `update-market-news.yml` に相乗り**（`build_health_history.py` と同じ位置＝生成の**前**・`continue-on-error`）。API呼び出しは1回の生成あたり約10コール（プライム銘柄マスタ1件＋直近10暦日ぶんの日足）＝軽量
- **ローカルで実データバックフィル済み**（`python build_touraku_history.py --backfill`＝86営業日ぶん取得・`touraku-history.json` に seed 済み）。**現在の25日騰落レシオ＝116.8%**（2026-08-21時点、真の公式値とほぼ完全一致）。`get_touraku_ratio()` を実際に呼んで116.8を返すこと・`analyze_touraku()` が「通常/🟢」に正しく分類することを実測確認済み
- テスト `_test_touraku_history.py` — **19/19 PASS**（merge_points冪等性・compute_up_down前日値照合・ratio25の窓境界と0除算・calendar_days_back土日除外・load_historyの堅牢性）
- **🔴 オーナーの手が要る最後の1点**: **GitHub リポジトリに `JQUANTS_API_KEY` シークレットを登録してください**（Settings > Secrets and variables > Actions > New repository secret。値は `market-news-config.json` の `jquants_api_key` と同じもの）。`touraku-history.json` は SYNC禁忌（ローカルからpush不可）だが、`build_touraku_history.py` は `market-health-history.json` と同じ「蓄積点が少なければ自動でバックフィル相当のレンジを取りに行く」自己修復ロジック（`SELF_HEAL_MIN_POINTS`）を持たせてある＝**シークレット登録後の最初のrunで自動的に約4ヶ月ぶん埋まり、手でファイルを転送する必要は無い**。**登録するまでは**`equities/master` 呼び出しが失敗し続け（continue-on-errorで握り潰される）、騰落レシオは「取得不可」表示のまま＝壊れはしない
- 参考: どちらの方式で進めるかは一度オーナーに確認し、「J-Quants方式（正確・推奨）」を選択いただいた上で実装した

### 📎 2026-08-17〜19 にやったこと（要点）

| 件 | 結果 |
|---|---|
| 🔴 **メールが15日間止まっていた** | 原因＝**Gmailアプリパスワードの失効**（8/1に2サイト目の鍵を作った前後で消えた）。オーナーが再発行して復旧・実測で送信成功。⚠️**MW用の鍵は一覧から消えていた／ai-tsukaikata用は生存**＝同じGoogleアカウントなので、今後アカウントのパスワードを変えると**両サイトのメールが同時に死ぬ** |
| 恒久対策 | `check_automation_health.py` に **⑨＝毎朝 login だけ試す**（送信しない）を新設。本番で3日連続 🟢。①に `weekly-zone-email.yml` も追加 |
| 🔑 **なぜ15日気づけなかったか** | メール送信5レーンのうち**赤くなるのは `weekly-zone-email` だけ**（他4本は `except Exception` で握り潰して緑）。その唯一の警報が監視対象外だった。⚠️**握り潰し自体は正しい設計**（送信失敗でシグナル記録を巻き添えにしない）ので変えていない |
| ⑦ NHK経済フィード | **NHK側のRSSが全カテゴリ停止**（Last-Modified 8/8・cat0/4/5/6 とも同時・移設先なし）と実測して削除。監視12本すべて閾値内 |
| ⑤ topicキュー | 3本→**9本**（#40〜45を追加。公開済み334本と突合して重複ゼロを確認） |
| ⑧ book-watch | ゲート赤の原因は**既存エントリの旧ブランドカラー5箇所**（今回の追加が原因ではない）。`BOOKWATCH_GUIDE.md` に `apply_brand_color.py` 実行を追加→**routine が自分で直して 8/18 に公開**＝SOP修正が効くことを実測 |
| 🚩 **#072 を修正して公開** | Opusコンプラの指摘は2件だったが、**独立に再計算するとIS列4行すべてが誤り**（金属36.0%→**22.8%**／指数〜44%→**56.0%**／BTC43.2%→**40.5%**／原油55.9%→**60.0%**）。結論「指数グループも安定して改善」は**事実と逆**（-5.0ppの低下）だったため書き直し。claims 16→20本・`asof` 内蔵（元は `null`＝SOP違反）。20/20緑で 8/18付け公開・ライブ200 |
| 🔒 **固定オラクルを拡張** | `signal_lab_verify.py` に **`period_label_check`**＝IS/FWD を名乗る列の値がその期間の claim 由来でなければ RED。#067→#072 と**2回同型**だったため昇格。過去66本で実測し**赤は#072のみ・65本は緑のまま**。テスト `_test_period_label.py` 17件 |

### 🔑 この3日で学んだこと（次に効くもの）

1. **新しい番人は、入れる前に過去全件で誤検知を測る。** 今回それをやったから初版のバグに気づけた
   （`fired_from` と `fired_before` を両方持つ claim＝FWDの部分窓を IS と誤分類し、**正しい記事 #071 を「取り違え3件」と誤判定**していた）。
   測らずに入れていたら「正しい記事が毎朝赤くなり、しかも人間が番人を信じてしまう」いちばん質の悪い壊れ方をしていた。
2. ⚠️ **ローカルの `signals-log.json` は放っておくと古くなる**（今回**6日古い**8/12版で、最初の再計算がずれた）。
   SYNC禁忌＝push はされないが**取り込みもされない**。研究系の再計算をする前に必ずリモートから取り直すこと。
3. **監査AIの指摘は「見つかった分」であって「全部」ではない。** #072 は 4件中2件しか挙がっていなかった。
4. **ローカルの `guides.html` / `generate_market_news.py` は毎回古い前提で。** 今回2回とも古く、
   そのまま公開していればクラウドが出した記事を巻き戻していた。**公開前に必ず reconcile**。

### 📌 積み残し（着手判断が要る）

- **「claim不在」の数字**＝記事の表に出ているのにどの claim にも対応しない値。期間宣言のある記事5本で**26件**（#069:11・#071:7・#072:7・#070:1・**#067:0**）。
  #067 だけ 0 件＝きちんと直された回。⚠️ ゲート化は**今日は見送った**（同じ日に2本目の番人を入れると検証が薄くなるため）。締めるなら過去全件の実測から。

---

> ## ✅ 2026-08-13: 投資詐欺シリーズ発足・第1号公開（格言キュー枯渇の後継レーン）
> - **格言シリーズ枯渇を確定**：キュー33本全消化（8/6エスカレ・routine空転8日目）。**宿題残り＝#23「セル・イン・メイ」が既存 guide-sell-in-may.html との重複で人間判断待ち**（統廃合/スラッグ差別化/相互リンクのいずれか）＋キュー補充するかの判断
> - **新シリーズ「投資詐欺から身を守る」**：単一ソース＝`drafts/SCAM_GUIDE.md`（SOP＋手口キュー10本・SYNC入り）。法務鉄則＝実名を書かない/判定させず確認手順/相談窓口必須/統計は一次のみ
> - **第1号公開**：`guide-scam-sns-celebrity-ad.html`（SNS型・著名人なりすまし広告）。ゲート＝決定論GREEN→コンプラOpus→独立Opus→最終Opus白。警察庁2026上半期公表値（797.9億円・5,893件≒1件1,354万円）
> - 🔑 教訓＝**検索AI要約の数字を鵜呑みにしない**（1,362.5万円は公表2値の割り算と不一致→監査で発覚）・出典なしの他類型比較を書かない（「オレオレ=数十万円」は一桁誤りだった）
> - **副次修正**：ライブ総論 `guide-investment-scams.html` の金融庁相談ダイヤルが誤番号だった（0570-016812→正 0570-050588・IP 03-6206-6066）＝修正済み。**被害者が誤番号に架電する実害級**
> - **✅ 同日追加（オーナー指示「すべて実行」で3件完遂）**：①格言キューに#34〜39補充（次の枯渇≒8/20頃）②#23セル・イン・メイ＝クローズ（既存記事へ統合・執筆しない・キュー行に⛔明記＋台帳に記録）③**routine `scam-daily-auto` 新設**（`trig_01Vt1tdpbcPqPkRZvNYPc5HT`・毎日11:12 JST・初回8/14＝キュー#2ロマンス詐欺。proverbと同env/model・SCAM_GUIDE §3法務鉄則をプロンプトに内蔵）
> - ⏰ 明日の確認2点：10:12の proverb（#34損切りは早く利は伸ばせ を選ぶはず）と 11:12の scam 初回（#2）。どちらもエスカレなら台帳を見る


> ## ✅ 2026-08-12: #065/#067 エスカレ復旧＝完了・公開済み
> - **#065**（3日滞留）: 免責3箇所＋軟化6件＋監査3巡の追加修正（計15件・うち #059行の -0.650→-0.417 誤帰属を出典照合で修正）→ verify 6/6緑（--asof凍結）→ Opus4巡で白 → `--allow-backdate` で 8/9 付け公開（復旧手順書§2 A案）
> - **#067**（2日連続エスカレ＝ループ）: 原因はオラクルに期間次元が無く「IS」列へ全期間の数字を書いても緑で通る構造穴。**`signal_lab_verify.py` に `fired_before`/`fired_from` を正式拡張**（制約を増やす方向・match末尾）→ claims 22件をIS/FWD分離で再構築（asof内蔵）→ 本文IS列を真のIS値へ全面書き直し（真のISはトレンド勾配なし・IS 39.1%=分岐割れを自己開示）→ 22/22緑 → コンプラOpus→独立Opus白 → 8/12付け公開
> - 再発防止: `SIGNAL_LAB_SOP.md` に「claimsにasof必須」「IS/FWD比較記事は期間をclaimsで宣言必須」を追記。CLAUDE.md の filterキー一覧に regime4/fired_before/fired_from を反映。復旧手順書§3に「オラクルの表現力不足が原因のループはキー拡張で塞ぐ」を追記
> - ⚠️ 残るオーナー確認1件: routine プロンプト本体（リポジトリ外）が SOP の新ルールを拾うかは**明朝 08-13 の生成物で確認**（claims に asof と fired_before/fired_from が入っていれば浸透）


> ## ⚖️ 法務の持ち越し（全文は SESSION_ARCHIVE）
> ① **記事末尾の「対応戦略」テンプレが黒の製造機**（11/13がここ）＝「読者に何をさせるかで締める」書き方をしない。
> ② 弁護士アジェンダの最重要＝**「不特定多数向け・随時閲覧可能な媒体」除外の射程**（全文は auto-memory）。③ **グレー8件は弁護士相談まで保留**。
> ④ ⚠️**二次情報は数字が壊れる**＝個別銘柄の決算は**決算短信のパース値＋適時開示で照合**してから書く。
>
> ## ✅ **ブランドカラー Phase 1 ＝ 完了**（8/5・ライブ確認済み。306ファイル・巻き戻しゼロ）
> ⚠️ **track-record / political-feed / youtube-summary / 週次 / 月次は「次回の生成時」に反映**（各ワークフローの周期依存）。
>
> ### 決まっていること（再検討不要）
> 藍 `#1E3A6E`（面）／藍(明) `#2C4F8F`（h2・リンク）／山吹 `#E8A317`（**塗り専用**＝白地の文字は2.17:1で不可）／
> 山吹(淡) `#F5EDD8`。**意味色 🟢`#1a7f37` 🔴`#cf222e` 🟡`#9a6700` は不変**。設計書＝`docs/superpowers/specs/2026-08-04-brand-color-design.md`、
> 計画＝`docs/superpowers/plans/2026-08-04-brand-color.md`。ツール＝`apply_brand_color.py`（**テスト62件**）。
> **ロールバック**: `python apply_brand_color.py --phase 1 --include-cloud --revert --apply`（往復不一致ゼロを実測済）。
> バックアップ＝`_backup_brand_2026-08-04/`（292本・`_`始まりでSYNC外）。
>
> ### ⚠️ 実測で分かった落とし穴（Phase 2 で効くものだけ残す。Phase 1 固有の全文＝SESSION_ARCHIVE【2026-08-08／08-11 退避】）
> - **色→色の一括置換は禁止。** `#0969da` の366箇所は役割がバラバラ。RULES は**素の文字列ペアで名指し**（正規表現にすると revert が不正確になる）
> - **「名指しの形が実体と違う」を3回踏んだ**（f-string／`style`属性／`var(--accent)`。3つともコード側で解決済み）＝**疑うときは「どこに書かれた色か」を先に数える**
> - **h1 の font-size は3種**（1.95/1.85/1.8rem）。1種だけ書くと大多数を取りこぼす
> - **ダークで藍は 1.70:1 ＝ ほぼ不可視。** ダークの見出しは `#e6edf3`（16.02:1）を注入。マーカー `/*mw-brand*/` 付きで revert が正確
> - 🔑 **🚫stale で `--force` を反射で打つな。正順＝取り込み → 自分の変換を乗せ直す → 「差分は自分の変換だけ」を機械照合 → `--force`。** 8/5・8/11 の2回とも当たっている
> - 🔑 **適用漏れはライブの computed 値で確かめるのが最短**（ローカルの grep では「役割が違う同じ色」と区別できない）
>
> ### 未完の作業
> | # | 内容 |
> |---|---|
> | 1 | **Task 7: Phase 2**（本文リンクを藍(明)＋**下線**・オーナー承認済み）。⚠️**旧見積「136本403箇所」は f-string 対応前の値で、実測は306本895箇所**（生成ページも対象に入ったため）。`--phase 2` は実装済み |
>
> ✅ **8/5 完了分は SESSION_ARCHIVE【2026-08-11 退避】へ。未完は上の Task 7 Phase 2 のみ。**
> 🔴 8/5 の最大の教訓＝**「壊れたのにアラートが鳴らない」経路を疑え**（Pages が12時間全失敗してもライブは旧ビルドを配信し
> `health-check` は緑のまま＝監視が"日付が今日か"しか見ていなかった）。再発防止は下の強制ルール表が単一の真実。
>
> ✅ **(a)為替介入＝8/3決着・(b)404レポート＝優先度低**（全文は SESSION_ARCHIVE【2026-08-05/08-06 退避】）。持ち越し＝「**外挿の適用限界を🔴で自己申告する型**」は速報記事へ横展開の価値あり。
>
> **(c) 日本株の蓄積＝結論は秋・ゲート到達は10月中旬・人がやる作業ゼロ**（詳細は auto-memory `project_jp_open_edge`・圧縮前全文は SESSION_ARCHIVE【2026-08-06 退避】。本検定は事前登録どおり自動見送り中）。
>
> **持ち越す教訓（コード・memoryに移せなかった分だけ）**
> - **書き込み直後の検証に raw を使わない**＝CDNキャッシュで嘘をつく。**Contents API (`?ref=main`)** で見る。
>   ライブ(marketwatch-jp.com)も `pages-build-deployment` の完了待ちがあるので、main の実体と分けて判断する
> - **新ゲートを足したら既存全件で誤検知率を実測**する（素朴な実在チェックは 217/217件 RED になった）
> - **ゲートは全レーンが通る関門に置く**。片側だけでは別レーンが素通りする（免責検査の穴＝8/1 の実例）

## ✅ 大量保有報告書＝**採取完了・Q45 事前登録済み**（2026-08-11 14:58）

> オーナー依頼の2問（①新規提出時の株価 ②「地雷株」の判別）。**台帳採取→検出力実測→Q45登録まで完了**。
> 経緯の全文＝`research/_q45_design.md`／約束（分母・合格基準・不採用案・限界の開示）＝キューの `### Q45` ブロック。
>
> **取り直せないデータは確保済み**（最優先だった）＝`research/_lvh_raw/`（**1,329日・失敗0・府令060 73,653件**／新規10,518件・生レコードは1列も捨てず保存）＋
> `_lvh_secmap_merged.json`（**4,308社**の `EDINETコード→当時の証券コード` 履歴名簿）。
> ⚠️ **窓は毎日先頭が削れる**（2021-08-10以前は既にゼロ）＝**分析は保存済み台帳に対して行い、EDINETを叩き直さない**（同じ標本は二度と作れない）。
>
> **素案は実測で4点誤っていた**（全文＝`_q45_design.md` §2）。最大のものは 🔴 **解決層で生存バイアスが再注入されるところだった**
> ＝EDINET名簿は証券コードを「現在上場」の3,823社にしか持たず、**上場廃止＋改称した会社＝質問Bの標的が辿れない**
> （実例＝現在名「メルディア」＝旧・三栄建築設計32280）。第2パスで **取り逃し0%** に。他3点＝新規は一般/特例の2種でほぼ半々／
> 提出は**場中が63%**（「16-17時台が多い」は誤り）／標本開始2021-09-01。
>
> **検出力（＝登録できた根拠。全表は `_q45_design.md` §4）**: 一般報告 h=20 で train MDE 1.42%/holdout 1.53%＝往復コストと同じ桁。
> ⚠️ **h=60 は合否に使わない**（holdout MDE 4.22%＋ブロック数5＝二重に不成立）。B＝既存ゲート（+13〜48pp）が MDE（5.3/7.9pp）を上回る＝**移植可能性は判定できる／新指標の発明は不可**。
>
> **次の一手**＝Q45 の本検定。⚠️ **`_lvh_power.py` は効果量を意図的に印字しない**設計なので、本検定は別スクリプトで書く。
>
> ✅ **キュー予算は「バイト数」→「アクティブQの本数」へ変更（2026-08-11・オーナー承認）**＝下の強制ルール表に1行追加。現在8本／黄信号12本／上限16本＝緑。

✅ **エスカレ2件（#065/#067）は 2026-08-12 に解決・公開済み**＝上の「✅ 2026-08-12」節が要点。手順の正は `SIGLAB_ESCALATION_RECOVERY.md`（SYNC入り）。
⚠️ ここから引き継ぐのは1点だけ＝**routine が `claims.json` に `asof` を書くようプロンプトへ追記するのはオーナー作業**（routine のプロンプトは repo 外）。

## 🧹 2026-08-11 キュー整理（詳細は auto-memory `project_evolution_loop`）

> 🔴 **止まって見えたのは表示が古かっただけ**＝Q7/Q16 のトラッカーは手動実行設計で1か月誰も回さず、`mw evolve` は
> Q16 を「N 0/100」と表示。実際に回すと **N=27/100・初判定9月上旬**で研究は進んでいた（危うく削除候補にするところだった）。
> 恒久対策＝タスク **`MarketWatch_Research_Trackers`（毎日07:40）**。**前向き観察6本は全て健在**。退避は Q10／Q27 の2件。

| # | 次の一手 | 状態 |
|---|---|---|
| **A** | ~~寄り付き系3択~~ → **7/28 ③守りゲートに決定→着手前チェックでQ番号は発行せず「カバレッジ監査」へ切替**（却下理由＝検出力が"過剰"／📅列は Q14 H1 で登録済＝重複）。未検証は効果量でなく **📅 の precision/recall**。**判定 2026-09-01 目安** | ✅判断済・観測中。人の手作業ゼロ |
| A2 | 残る2択は未着手のまま＝①**裏返し（L1翌日の寄り天売り）**は⚠️**実行可能性の確認が先**（信用売り可否・逆日歩・空売り規制・貸株在庫） ②**「①マイナス寄り vs ③5〜10%」の差の検定** | オーナー判断待ち |
| 0〜0c2 | ~~Q44の事前登録・トラッカーpush・既見窓の重なり実測（7/27分の完了4行）~~ → **2026-07-31 に SESSION_ARCHIVE.md【2026-07-31 退避】へ移動**。要点＝Q44は前向きN≥91で**1回だけ**判定（≒2026-10上旬・覗き見しない）／登録の番人は `check_automation_health.py` §⑥／既見窓の重なりは BTC×1h 1件のみで仮説に不利でない方向 | ✅退避済み |
| 0d | `metal_all_1d`／`other_fx_revL`／`other_fx_long` に**同型の tf 混在**が残る（idは日足を名乗るのに filter に tf 無し）。BTCと同じ棚卸しが要るか判断 | 未着手 |
| 2 | **フォーム3欄（口座残高/リスク額/予定価格）＝1件目の取引で入力**。無いと2%ルール/相関合算/実スリッページが測れず**チェックポイントが計算できない** | **オーナー作業**（取引再開が近い） |
| 3 | **BT3本の再生成タイミング統一**＝`signals-log-backtest-fx.json` だけ 6/16 で止まり**検出器が3種少ない**（`support_bounce`/`double_bottom`/`double_top` 欠落）。他2本は7/19再生成 | Q34/Q35の既知の不備（結論は不変） |
| 4 | Q29 → **2026-09頃に1回だけ再実行**（有効日282日到達時・設計変更なし）。自社株買いの再チェックも同時期 | 事前コミット済み・毎月試すのは禁止 |
| 5 | 規律の前向き検証が **N=0/30 の休眠アーム** | 取引再開で自動起動 |
| 6 | 信頼度スコアの整理（ティア補正の根拠 elite+0.758 が再現しない・メール本文の「HIGH＝優先」文言） | **急がない**＝スコア自体が無反応で実害なし（auto-memory `project_confidence_score_defect`） |
| 7 | **🔴黒の下書き本文を置く「非公開の受け皿」が未実装**（7/26 コンプラ監査の積み残し）。リポジトリは public＝`drafts/` は認証なしで読め、**削除してもgit履歴に残る＝取り消し不可**。⚠️**GitHub Issue も使えない**（public repoのIssueは誰でも読める） | 未着手。実害は現時点ゼロ（🚩9件は全て手続き・技術理由で法務系の黒は0件）＝**次に黒が出たときに初めて効く**穴 |
| 8 | **`weekly-trade-review` routine が `MY_TRADING_RULES.md` の6月時点の旧版を読む**（6/19 にSYNC除外＝ローカル専用にしたため）。7/26 に追加した「デイトレ開始の事前登録」がレビューから見えない | 未着手。**取引再開＝#2 と同時に効いてくる**ので、その前に受け渡し方法を決める |
| 9 | **月次レポート公開3本の本文が未修正**（`guide-monthly-report-2026-05/06/07`）。8/1夕方に発生源はゲートで塞いだが**在庫は残した**＝オーナー判断で「コード側だけ」に限定。露出は noindex・sitemap非掲載・被リンクゼロ＝直URLのみ（**週次レビュー黒と同じプロファイル**）。実物＝07号「4Hシグナルに絞って…積極的なエントリーを試みることを推奨します」／06号「SI=F …ロットを大幅に減らす」 | **オーナー判断待ち**。急がない（次の生成は9/1でゲート済み） |
| 10 | ~~Q24 前向き登録~~ → **8/11 完了**＝主張1本(`news_zero_edge`)・push済(646489d)。⚠️**N=80の初回判定は検出力不足**（σ=1.165R→MDE 0.365R vs 期待効果0.20R）＝非有意を「効果なし」と読まない・実質判断は N≥240(37日)。次の signal-lab-daily(06:10)で tracker に載る＝載らなければ automation-health §⑥ が翌朝Issue化 | ✅完了・要監視1回 |

**セッション冒頭は `python mw.py evolve`**（DOCTRINE突合＋仮説キュー＋トラッカー鮮度＋レジーム状態）。

---


- **⓪ 7/27 午前〜夕方の検証11本（Q33〜Q43）は全て決着済み＝本文は SESSION_ARCHIVE.md（2026-07-27 退避節）へ。**
  結晶化先＝**DOCTRINE §0-11（条件付けは構造には効き相場つきには効かない）／§0-12（出口・建玉・水準は増幅器であって発生器ではない）**、
  各Qの全文＝`research/hypothesis_queue_archive.md` の 2026-07-27 退避節。要点は冒頭★とその訂正3点に集約済み。

<!-- 2026-08-06 declutter: 7/31夜3件・(a)為替/(b)404・(c)全文・輻輳注意・旧入口ナラティブ・旧declutterコメント3本(7/27×2,7/28)を SESSION_ARCHIVE.md【2026-08-06 退避】へ。(f)価格キャッシュ→絶対遵守へ1行・(e)Q24判断待ち→宿題#10へ昇格。 -->

---

## 2026-08-29（続き4）Q47 登録→holdout判定：好決算×ギャップアップの「危険を外すゲート」

**オーナー依頼**＝「登録してください。その時に、高決算ギャップアップで上がる銘柄と、逆に下がる銘柄の特徴も調べてください。失敗銘柄を避けるのは一番大事」

🔒 結果は公開から外した（J-Quants のデータで数えたもの・データの利用条件・2026-11-21・控えは手元の research/jq-results/）

### 🔴 未決（変わらず）

- ~~Q45 の事前登録違反~~ → **2026-08-29 解決済み**＝無効化して **Q48** として再登録（上の ✅ 節）。⚠️ 台帳 `research/_lvh_raw/`・`_lvh_ledger.json.gz` は 2026-08-11 に1回だけ採取したもので**再取得不能**＝そのまま Q48 で流用する
- `JQUANTS_API_KEY` の Secrets 登録（値＝`market-news-config.json` の `jquants_api_key`）


