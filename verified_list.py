# -*- coding: utf-8 -*-
"""検証済みリスト（verified-list.md）を、前向きの検証の記録から組み立てる（2026-09-28 オーナー「検証結果が1000回を超えて
期待値がプラスにならないようだったら検証はストップして検証済みリストに追加していってください」）。

⚠️ 手で書かない＝記録（SOURCES の JSON の verdicts）から毎回組み立てる。前向きの検証を足したら SOURCES に1行足す。
🆕 2026-09-30 総当たりのふるい分け（M6 など・kind: screen）は SCREEN_SOURCES に1行（理由ごとの件数と直す出発点の候補を載せる）。
⚠️ GitHub 側で生成＝手元から送らない（SYNC禁忌）。

実行: python verified_list.py   （前向きの検証のワークフローが、それぞれの計算のあとに回す）
"""
import datetime as dt
import json
import sys

import recheck_status as RS   # 🆕 2026-11-27 検算の関門（合格は数え直すまで「🔍 数え直し待ち」）

OUT_MD = "verified-list.md"
# (記録の JSON, 登録の名前, 事前登録の節)
SOURCES = [
    ("yori-forward.json", "J4F 寄り付きの前向き（前の日に出来高が急増した銘柄）", "J4F"),
    ("london-lab.json", "L1・L2 ロンドン時間のドルの流れ（過去2年・1回だけ数えた）", ""),   # 🆕 2026-09-30 過去のデータで1000回以上
    ("london-hold-lab.json", "L4 ロンドン時間に入って長めに持つ（過去2年・1回だけ数えた）", "L4"),   # 🆕 2026-09-30
    ("s4-level-fade.json", "S4 前日のロンドン時間の高値・安値の反発×勝率型の出口（過去のデータ・1回だけ数えた・手元の MT5）", ""),   # 🆕 2026-09-30 手元で数えた記録の書き出し
    ("auto-forward.json", "AT3 4時間足のメールの合図をデモ口座で自動に建てる（前向き・手元の MT4）", ""),   # 🆕 2026-09-30 数字は R（unit: R）
    ("btg-lab.json", "BT 4時間足BTG改（FXism の教材）の機械で数えられる部分（過去のデータ・1回だけ数えた・手元の MT5）", ""),   # 🆕 2026-10-02 数字は R
    ("btg-judge.json", "BTJ 4時間足BTG改の合図に教材の判断（入る／見送る）を足したもの（過去のデータ・目隠しの判断・1回だけ）", ""),   # 🆕 2026-10-02 数字は R
    ("oikawa-lab.json", "OK 及川式の通貨の強弱（ドル円とユーロポンドで強い方に入る・豪ドルのシリーズ・5分足・ロンドン時間・次の足で手じまう・過去のデータ・1回だけ・手元の MT5）", ""),   # 記録の名前が OK-A／OK-B なので節の名前は付けない（OK-OK-A を防ぐ）   # 🆕 2026-10-10
    ("tokyo-break-lab.json", "TB オーナーの裁量の決まり（及川式）：通貨のシリーズが全部そろって東京時間の高値・安値を抜けたら押し目で入る／失敗したら逆に入る（5分足・日本時間 15:00〜17:00・過去のデータ・1回だけ・手元の MT5）", ""),   # 記録の名前が TB-A／TB-B   # 🆕 2026-11-11
    ("flow-lab.json", "FL 大きな流れに乗る：通貨のシリーズが全部そろって大きく動いているとき、いちばん動いたペアで同じ向きに入る（利確20pips・損切り20pips・4時間で手じまう・5分足・過去のデータ・1回だけ・手元の MT5）", ""),   # 記録の名前が FL1a〜FLDb・数字は R   # 🆕 2026-11-11
    ("flow-jpy-confirm.json", "FLC 円の流れに乗る（東京・ロンドン時間）を昔の期間で確かめる：円のペア4つがそろって直前1時間に大きく動いているとき同じ向きに入る（利確20pips・損切り20pips・4時間・Dukascopy の5分足 2017-01〜2022-05・1回だけ）", ""),   # 記録の名前が FLC1・数字は R   # 🆕 2026-11-11
    ("quiet-range-lab.json", "RG 静かな時間帯のレンジの上で売り・下で買う（東京の昼・NYの深夜・箱の外へ幅の半分で損切り・5分足・9ペア・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が RG-T1〜RG-N2・数字は R   # 🆕 2026-11-14
    ("chart-pattern-lab.json", "CP 1時間足の三角持ち合いとフラッグを機械で見つけ、抜けた向きに入る（利確＝形の高さの分・損切り＝形の反対側・48時間・9ペア・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が CP-T・CP-F・数字は R   # 🆕 2026-11-15
    ("kata1-lab.json", "KT1 オーナーの型1：クロス円3つがそろって東京時間の最安値（最高値）を割ったら、線と新安値の50%で1/3・線で2/3（5分足・ロンドン時間の前後3時間・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が KT1-A／KT1-B・数字は pips   # 🆕 2026-11-17
    ("kata2-lab.json", "KT2 オーナーの型1（一気版）：クロス円3つがそろって東京時間の最安値（最高値）を割り、押し目（陽線2本）をつけずに一気に最安値まで動いたら、線と最安値の50%で1/3・線で2/3（5分足・ロンドン時間の前後3時間・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が KT2-A／KT2-B・数字は pips   # 🆕 2026-11-17 夜（KT1 にオーナーの「一気に」の条件を足した形）
    ("oj-lab.json", "OJ オーナーの押し目：東京時間（8〜15時）の線をドル円・ユーロ円・ポンド円がそろって抜けた日に、ドル円とユーロポンドの向きで選んだポンド円かユーロ円を15分足 EMA10 の押しで入る（5分足・15:00〜ロンドンの2時間後・月〜木・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が OJ-1／OJ-2・数字は R   # 🆕 2026-11-24
    ("oj2-lab.json", "OJ2 オーナーの押し目（30pips 版）：東京時間の線をドル円・ユーロ円・ポンド円がそろって抜け、線から30pips 以上離れたあと、ポンド円かユーロ円を15分足 EMA10 の押しで入る（抜けた次の足が逆の色なら失敗・線の内側で確定したら損切り・5分足・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が OJ2-1／OJ2-2・数字は R   # 🆕 2026-11-24 夜
    ("oj3-lab.json", "OJ3 ユーロポンド×ドル円の押し目（決まりの紙 v4）：ユーロ円とポンド円が東京の線を抜けた日に、伸びたペアが50%押したら、ユーロポンドで強いほう（ユーロ円かポンド円）に入り、見るペアの値で出る（5分足・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が OJ3-1／OJ3-2・数字は pips   # 🆕 2026-11-25
    ("oj6-forward.json", "OJ6F 決まりの紙 v6 の押し目・機械の前向き（OJ5 の負けを見比べて入口に6つ・出口に3つを足した形・ドル円・ユーロ円・ポンド円の5分足・Dukascopy・150回で1回だけ判定）", "OJ"),   # 記録の名前が OJ6・数字は pips   # 🆕 2026-12-01
    ("sc2-lab.json", "SC2 手法2 最強・最弱通貨（オーナーの説明どおり）：ロンドンの始まりから2時間、ユーロかポンド（無ければ豪ドル）の4ペアが30分そろって強い（弱い）向きに動き、ドル円の様子で選んだペア（クロス円・ドルスト・豪ドルはユーロ豪ドルかポンド豪ドル）が全部同じ5分足で線（東京の高値安値・15分足 EMA10・ピボット・キリのいい数字・直近の山と谷）に当たって実体が残り、進む向きに20pips 線が無ければ入る（損切り＝入った線の5pips 外・利確＝次の線・4時間で手じまう・5分足・2010〜2026年・1回だけ・Dukascopy）", ""),   # 記録の名前が SC2・数字は入ったペアの合計の pips   # 🆕 2026-12-06
    ("sc-lab.json", "SC1 手法2 最強通貨の2ペアの同時の当たり：ロンドンの始まりから、ユーロとポンドのうちクロス円とドルストの両方で同じ向きに強く動いているほうの2ペアが、同じ5分足で東京時間の高値・安値か15分足の EMA10 まで戻って当たったら2ペアとも入る（損切り＝入った線の5pips 外・利確＝次の安値か高値・2時間で手じまう・5分足・2010〜2026年・1回だけ・Dukascopy）", ""),   # 記録の名前が SC1・数字は2ペアの合計の pips   # 🆕 2026-12-05
    ("nikkei-random-lab.json", "NR1 日経225にでたらめに入る：東京時間 9:00〜15:00 に利確100円・損切り50円・出たらすぐ入り直す・2回続けて損切りしたら30分休む（Q1＝いつも買い・Q2＝買いか売りかを表裏で・1分足・2021〜2026年・費用 6円／回・1回だけ・Dukascopy）", "NR1"),   # 数字は R（1R＝50円）   # 🆕 2026-12-07
    ("nikkei-width-lab.json", "NR2 日経225にでたらめに入る・幅を変える：東京時間 9:00〜15:00 に利確と損切りの幅を 50・100・150・200・300円の25通りで（出たらすぐ入り直す・2回続けて損切りしたら30分休む・Q1＝いつも買い・Q2＝表裏・1分足・2021〜2026年・費用 6円／回・1回だけ・Dukascopy）", "NR2"),   # 数字は R（1R＝50円・NR1 と同じ物差し）   # 🆕 2026-12-07
    ("nikkei-edge-lab.json", "NR3 日経225に入る理由を足す・指値で費用を下げる：東京時間 9:30〜15:00 に朝の向き（9:00〜9:29）・直近30分の向き・表裏で、成行（費用 6円）か指値（1呼値抜けで約定・手数料 1円）で入る（利確と損切りの幅 50〜300円の25通り・すぐ入り直す・2回続けて損切りしたら30分休む・Q1 朝・成行／Q2 直近・成行／Q3 表裏・指値／Q4 朝・指値／Q5 直近・指値・1分足・2021〜2026年・1回だけ・Dukascopy）", "NR3"),   # 数字は R（1R＝50円・NR1 と同じ物差し）   # 🆕 2026-12-07
    ("nikkei-nr9-forward.json", "NR9F NR9 で 2021〜2026年の全部から選んだ日経225 の「その日の引けに入り、次の東証の日に出る（1晩だけ持つ）」入口の候補5つ（月曜の 14:59 の買い・その日の窓が 0.5％超なら窓と逆・窓と逆・0.5％超下げた日の買い・1％超動いた日の逆）の前向き（費用 14円／回・金曜と次の日が休みの日は持たない・腕ごとに200回か3年で判定・Dukascopy の1分足）", "NR9F"),   # 🆕 2026-12-12
    ("nikkei-nr10-forward.json", "NR10F 日経225先物：日中の取引の引け（15:15・2024-11-05 から 15:45）で買い、次の東証の日の 8:45 の寄りで売る夜の買いの前向き（平日の晩だけ＝金曜と連休の前は持たない・費用 1点／回・3年で1回だけ判定・250／500晩ははっきりマイナスのときだけ止める・Dukascopy の1分足を先物の時刻で読む）。Q2＝月曜の晩だけ（12-13 追記②・3年で1回・50／100晩の見張り）・Q3＝木曜の晩を外す＝月・火・水曜の晩（追記③・200／400晩の見張り）・Q4＝月・火・水曜は買い・木曜の晩だけ売り（追記④・250／500晩の見張り）", "NR10F"),   # 🆕 2026-12-13
    ("nikkei-nr8-forward.json", "NR8F NR8 で 2021〜2026年の全部から選んだ日経225 の入口の候補5つ（窓が埋まったあとの向き・週の最後の東証の日の 14:00 の買い・500円の区切りの近くで始まった向き・12:30 の前日比 1％超の向き・1,000円の区切りを越えた向き）の前向き（費用 6円／回・腕ごとに200回か3年で判定・Dukascopy の1分足）", "NR8F"),   # 🆕 2026-12-12
    ("nikkei-streak-forward.json", "NR6F 前の3日とも東京時間（9:00→14:59）が上げたら、次の日の 9:00 に日経225 を売る前向き（損切り 0.5％だけ・利確なし・14:59 で手じまう・費用 6円／回・50回で判定・Dukascopy の1分足）", "NR6F"),   # 🆕 2026-12-10
    ("nikkei-nyup-forward.json", "NR5F 前の晩にNY（ダウ・ナスダック）が +1％より大きく上げた翌朝、日経225 を 9:00 に売る前向き（利確・損切りとも 0.25％・14:59 で手じまう・費用 6円／回・腕ごとに100回で判定・Dukascopy の1分足）", "NR5F"),   # 🆕 2026-12-10
    ("nikkei-entry-search4.json", "NR8 日経225：東京時間 9:00〜14:30 に1日1回まで入る入口 74通り（前の日の後場と引け前の動き・キリのいい数字〔1,000円・500円〕・その日の平均値〔取引量で重み〕と高値安値の順・前日比・週と金曜）× 出口 6通り＝444通りから、2021〜2026年の全部で候補を選ぶ（確かめは前向き NR8F＝ここに載るのは候補が1つも無かったときだけ）", "NR8"),
    ("nikkei-entry-search5.json", "NR9 日経225：その日の 14:59 の引け（か 14:30）に入り、次の東証の日に出る入口 42通り（毎晩・その日の動き・引け前1時間・引けの位置・その日の窓・曜日・週末と連休はまたがない）× 出口 5通り＝210通りから、2021〜2026年の全部で候補を選ぶ（確かめは前向き NR9F＝ここに載るのは候補が1つも無かったときだけ）", "NR9"),
    ("nikkei-overnight-lab.json", "NR10 日経225先物：日中の取引の引け（15:15・2024-11-05 から 15:45）で買い、次の東証の日の 8:45 の寄りで売る夜の買い（平日の晩だけ・先物の費用 1点＝板寄せと手数料・2021〜2026年・1回だけ・Dukascopy の1分足を先物の時刻で読む）", "NR10"),   # 🆕 2026-12-13
    ("gold-night-lab.json", "GN1 金（XAUUSD）の時間帯の癖：ニューヨーク 19:00 に買い次の日のロンドン 10:30 の前に売る（アジアの時間だけ持つ）／ロンドン 10:30 に売り 15:00 の前に買い戻す（費用 0.30ドル／回・スワップの時刻をまたがない・片側 p < 0.05÷2・3つの時期・2016〜2026年・1回だけ・Dukascopy の1分足）", "GN1"),   # 🆕 2026-12-15
    ("vol-size-lab.json", "VM1 日経225先物の夜持ち（NR10）で、直近20晩の値動きの大きさに合わせて枚数を変えると変えない場合より良くなるか（重み＝min(2, 1.0％÷直近の動き)・残り α の片側 p < 0.05÷2・3つの2年・平日の晩ぜんぶと月曜の晩だけ・2021〜2026年・1回だけ）", "VM1"),   # 🆕 2026-12-15
    ("combo-forward.json", "前向きの観察：一目均衡表の三役 × ボリンジャー下限 × 追いかける損切り（2026-09-28〜・入れ替えで終了）", "前向きの観察"),   # 🆕 2026-12-15 記録に titles が無い＝RETIRED の行だけが載る
    ("nikkei-overnight-stop-lab.json", "NR11 日経225先物：NR10（日中の引けで買い、次の東証の日の 8:45 の寄りで売る・平日の晩）に、夜間立会の間だけ効く損切りを7段階（入る値の 0.25〜3％ 下）で足すと、費用後の期待値は「なし」より上がるか（損切りの滑り 5点・晩ごとの差の片側 p < 0.05÷7・3つの2年・曜日ごとの表は読むだけ・2021〜2026年・1回だけ・Dukascopy の1分足を先物の時刻で読む）", "NR11"),   # 🆕 2026-12-13
    ("nikkei-entry-search3.json", "NR7 日経225：東京時間 9:00〜14:30 に1日1回まで入る入口 84通り（日本の暦〔五十日・決算発表が集まる時期・冬と夏の半年〕・前場と後場の形〔前場の動き→12:30・14時までの動きと位置→14:00・後場の前場レンジ抜け・最初の5／10分〕・前の日の値幅と今朝の位置・相場の荒さ〔直近5日÷60日の値幅・VIX の水準〕）× 出口 6通り＝504通りを 2021〜2024年だけで選び、上位5つの入口を 2025〜2026年で1回だけ確かめる（確かめる期間は3回目＝関門 0.05÷15・出口・費用 6円／回は NR5 と同じ・1分足・Dukascopy）", "NR7"),   # 数字は損益率（1回あたり）   # 🆕 2026-12-10
    ("nikkei-entry-search2.json", "NR6 日経225：東京時間 9:00〜14:30 に1日1回まで入る入口 152通り（暦〔曜日・月初月末・SQ・連休の前後〕・前の日の東京の形・トレンドの位置〔移動平均・20／60日の高値安値〕・前の晩のほかの市場〔半導体株指数・VIX・米10年金利・香港〕）× 出口 6通り＝912通りを 2021〜2024年だけで選び、上位5つの入口を 2025〜2026年で1回だけ確かめる（選び方・出口・費用 6円／回は NR5 と同じ・1分足・Dukascopy）", "NR6"),   # 数字は損益率（1回あたり）   # 🆕 2026-12-10
    ("nikkei-entry-search.json", "NR5 日経225：東京時間 9:00〜14:30 に1日1回まで入る入口 138通り（時刻と向き・朝の窓・寄りのレンジ・前の晩のダウ／ナスダック／ドル円・直近の勢い）× 出口 6通り（15時まで持つ・利確と損切りの幅〔入った値の割合〕）＝828通りを 2021〜2024年だけで選び、上位5つの入口を 2025〜2026年で1回だけ確かめる（費用 6円／回・1分足・Dukascopy）", "NR5"),   # 数字は損益率（1回あたり）   # 🆕 2026-12-10
    ("nikkei-dow-lab.json", "NR4 日経225：前の晩のNYダウ（^DJI の終値）が上げて終わった日は東京時間 9:00〜15:00 に売りだけ・下げて終わった日は買いだけで入る（利確と損切りの幅 50〜300円の25通り・すぐ入り直す・2回続けて損切りしたら30分休む・Q1 費用後／Q2 見ないで決めるとの差・1分足・2021〜2026年・1回だけ・Dukascopy）", "NR4"),   # 数字は R（1R＝50円・NR1 と同じ物差し）   # 🆕 2026-12-07
    ("oj5-lab.json", "OJ5 決まりの紙 v5 の押し目：ドル円・ユーロ円・ポンド円の3つとも東京の線の外にそろい、入るペアが抜けてから30分以内に30pips 伸びた日に、50%押したらユーロポンドで強いほう（ユーロ円かポンド円）に入り、見るペアの値で出る（5分足・2010〜2026年の3つの期間を合わせて・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が OJ5・数字は pips   # 🆕 2026-11-27
    ("oj6x-lab.json", "OJ6X 押し目（v5 の入口）の手じまい36通り：利確の遠さ・持つ時間・利を守る線を、同じ62回で v6 の出口と比べた（ドル円・ユーロ円・ポンド円の5分足・2004〜2009年・1回だけ・手元の Dukascopy）", ""),   # 記録の名前が OJ6X・数字は v6 の出口との差（pips）   # 🆕 2026-12-02
    ("oj7-lab.json", "OJ7 決まりの紙 v6 の入口の6つの条件を、勝った取引も並べて選び直す（負けを外す割合が勝ちを外す割合より10ポイント以上大きく、2010〜2016 と 2017〜2026 のどちらでもプラスの条件だけ残す・v5 の取引198回・v6 の出口の損益で勝ち負け・ドル円・ユーロ円・ポンド円の5分足・2010〜2026年・1回だけ）", ""),   # 記録の名前が OJ7・数字は勝ちと負けの外れ方（損益の平均は出さない）   # 🆕 2026-12-02
    ("series-break-lab.json", "SB シリーズの抜けにすぐ乗る（クロス円・ドルストレート・ユーロ・ポンド・豪ドルのどれかで2ペア以上が同時に東京の線を抜けたら、一番動いたペアに次の足で入る・損切り＝線の4pips外・利確＝20pips・決まりの紙 v5 の時間・5分足・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),
    ("candle5-lab.json", "CK ろうそく足パターンの一覧（TA-Lib の61種）を5分足で：形が出た次の足で入り30分後に出る（向きは形どおりと逆の両方・244通り・為替7ペア・昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が CK（残った形は CK-<形><向き>）・数字は費用後の pips   # 🆕 2026-12-13
    ("candle1h-lab.json", "CKH ろうそく足パターンの一覧（TA-Lib の61種）をポンド円の1時間足で：形が出た次の足で入り6時間後に出る（CK と同じ決まり・向きは形どおりと逆の両方・244通り・昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足から組んだ1時間足）", ""),   # 記録の名前が CKH（残った形は CKH-<形><向き>）・数字は費用後の pips   # 🆕 2026-12-13
    ("candle1h-exit-lab.json", "CKX ろうそく足パターン（TA-Lib の34個）をポンド円の1時間足で、損切り（ATR の1〜3倍）×利確（ATR の1〜4倍）の20通り・48時間で出る（向きは形どおりと逆の両方・1,360通り・昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足）", ""),   # 記録の名前が CKX（残った組み合わせは CKX-<形><向き>-SL<倍>TP<倍>）・数字は費用後の pips   # 🆕 2026-12-13
    ("candle-usdjpy-exit-lab.json", "CKU ろうそく足パターン（TA-Lib・昔の期間で200回以上出た形）をドル円の1時間足と4時間足で、損切り（ATR の1〜3倍）×利確（ATR の1〜4倍）の20通り・48本で出る（向きは形どおりと逆の両方・2つの足を合わせて多重検定・昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足）", ""),   # 記録の名前が CKU1H・CKU4H（残った組み合わせは CKU1H-<形><向き>-SL<倍>TP<倍>）・数字は費用後の pips   # 🆕 2026-12-13
    ("candle-index-exit-lab.json", "CKI ろうそく足パターン（TA-Lib・昔の期間で200回以上出た形）を日経225とダウ（Dukascopy の CFD・先物そのものではない）の1時間足と4時間足で、損切り（ATR の1〜3倍）×利確（ATR の1〜4倍）の20通り・48本で出る（向きは形どおりと逆の両方・2銘柄と2つの足を合わせて多重検定・昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ・Dukascopy の1分足）", ""),   # 記録の名前が CKI-N225-1H など（残った組み合わせは CKI-N225-1H-<形><向き>-SL<倍>TP<倍>）・数字は費用後の指数の点（unit: points）   # 🆕 2026-12-13
    ("mr-lab.json", "MR 及川式の移動平均の逆張り（5分足が1時間足・4時間足の10SMAに初めて触れたら上位足の向きに入る・前回安値で利確・実体抜けで損切り・20分で手じまう・ロンドン時間・過去のデータ・1回だけ・手元の MT5）", ""),   # 記録の名前が MR-1／MR-4 なので節の名前は付けない   # 🆕 2026-10-13
    ("ms-lab.json", "MS 及川式のリスクリワードの例（5分足が15分足10SMA＝黄緑線に触れたら1時間足10SMAを損切りの線に1時間足の向きに入る・前回安値で利確・20分で手じまう・ロンドン時間・過去のデータ・1回だけ・手元の MT5）", ""),   # 記録の名前が MS-A／MS-B なので節の名前は付けない   # 🆕 2026-10-13
    ("kj-lab.json", "KJ 九条式（YouTube「極限トレーダー｜九条」・戻り高値を勢いよく上に抜けたあと、時間を待ってフィボナッチの押し目に指値で入る・15分足と1時間足・8ペア・過去のデータ・1回だけ・手元の MT5）", ""),   # 記録の名前が KJ-15／KJ-60 なので節の名前は付けない・数字は R   # 🆕 2026-10-20
    ("kjg-lab.json", "KJG 九条式を金で（Dukascopy の XAUUSD の1分足・戻り高値の上抜け→時間待ち→フィボの押し目に指値・15分足と1時間足・2021-10〜2026-09・費用は BigBoss の 0.24ドルを下限・過去のデータ・1回だけ）", ""),   # 記録の名前が KJG-15／KJG-60・数字は R   # 🆕 2026-10-20
    ("as-lab.json", "AS 浅見式（YouTube「FX初心者を最短でプロにする男」・移動平均の束が縮んだところでトレンドラインを実体で抜けた向きに入る・5分足・8ペア・過去のデータ・1回だけ・手元の MT5）", ""),   # 記録の名前が AS-A／AS-B・数字は R   # 🆕 2026-10-20
    ("rh-lab.json", "RH リオン式の高値付近からのショート（YouTube「FXVtuberリオンのトレードチャンネル byFXism」・1時間足の目立つ高値を少しだけ超えて戻されたら売る・安値は鏡で買う・利確1R・5分足・為替8ペア＋金・過去のデータ・1回だけ・手元の MT5 と Dukascopy）", ""),   # 記録の名前が RH-A／RH-B・数字は R   # 🆕 2026-10-20
    ("rv-lab.json", "RV リオン式の残りの入り方9つ（YouTube「FXVtuberリオンのトレードチャンネル byFXism」・1時間足ミドルの抜けと戻り・リバースタッチ・ヒゲハント・トレンドフォローフィニッシュ・安値切り上げ・75SMA・ソーサー・フラッグ・ダブルトップ・利確1R・5分足・為替8ペア＋金・過去のデータ・1回だけ）", ""),   # 記録の名前が RV1〜RV9（methods）・数字は R   # 🆕 2026-10-20
    ("calendar-forward.json", "R3F 月末月初の前向きの観察（米国・日本の早い窓・CFD の費用・36回ごとの見張り）", "R3F"),   # 🆕 2026-10-05
    ("fx-month-end-lab.json", "R4 月末の値決め前の為替ヘッジ（日足の近い形・論文のあと・1回だけ数えた）", ""),   # 🆕 2026-10-05
    ("r4-window-lab.json", "R4 腕C 月末の値決め前の為替ヘッジ（腕B と同じ問いを Dukascopy の1分足で確かめた・1回だけ数えた）", "R4"),   # 🆕 2026-10-05 夜（判定は腕B・PREREG「R4 の記録の訂正」）
    ("r4-armb.json", "R4 腕B 月末のロンドン 08:00→16:00 の為替ヘッジ（手元の MT5 の1時間足・月の真ん中の日と比べた・1回だけ数えた）", "R4"),   # 🆕 2026-10-05
    ("intl-tom-lab.json", "R6 ほかの国の株価指数の月末月初（論文のあと・1回だけ数えた）", ""),   # 🆕 2026-10-05 深夜 R3F を育てる確かめ
    ("fx-confirm-lab.json", "XC X の候補を昔の期間で確かめる（ECB の値決め前のユーロドル・大きな月曜の窓・FOMC の日・Dukascopy の1時間足・2004〜2011年・1回だけ数えた）", "XC"),   # 🆕 2026-10-08
    ("fx-clock-lab.json", "X 為替の時計の癖（値決めの前後・月曜の窓・FOMC の日・Dukascopy の1時間足・2012〜2026-09・1回だけ数えた）", "X"),   # 🆕 2026-10-07 FX 短期の加速
    ("index-open-lab.json", "R7 株価指数の朝の窓・夜の上げ（1321.T・SPY の日足・2009〜2026-09・1回だけ数えた）", "R7"),   # 🆕 2026-10-06
    ("night-history-lab.json", "R8 日経平均の夜の上げを昔の時代（1992〜2010年）で確かめる（^N225 の日足・1回だけ数えた）", "R8"),   # 🆕 2026-10-08
    ("sq-week-lab.json", "R9 SQ週（オプションの満期の週）の日経平均・S&P500（日足の終値・1992〜2026-09・1回だけ数えた）", "R9"),   # 🆕 2026-10-08
    ("lunch-gap-lab.json", "R10 日本の昼休みの窓のあと後場は続くか戻るか（1321.T の1時間足・約2年・1回だけ数えた）", "R10"),   # 🆕 2026-10-08
    ("tom-basket-lab.json", "J41 日本の早い月末月初を個別株の籠で・引け成行どうし（2006〜2026-09・1回だけ数えた）", "J41"),   # 🆕 2026-10-08
    ("momentum-lab.json", "J42 日本株の数か月単位のモメンタム（12−1・残差・52週高値・月1回の入れ替え・1995〜2026-08・1回だけ数えた）", "J42"),   # 🆕 2026-10-08
    ("highs-shape-lab.json", "J48 上場来高値の「形」（じわじわ・25日線からの離れ・その日の上げ・引けの強さ・久しぶりの更新・上場1年未満で分け、次の日の寄りから60営業日・全体と比べた差・2006〜2026-07・1回だけ数えた）", "J48"),   # 🆕 2026-10-27 ✕ の問いだけ載る
    ("highs-entry-lab.json", "J49 上場来高値の罠の見分け・押し目の深さ・手じまい（急騰の重なり・翌日の崩れ・5本以内の下げ／−5・−10・−20％と25日線の指値／損切り・戻り売り・利確・60本・全体と比べた差・2006〜2026-07・1回だけ数えた）", "J49"),   # 🆕 2026-10-28 ✕ の問いだけ載る
    ("momentum-forward.json", "J42F 過去12か月で一番上げた10銘柄は翌月弱いか（前向き・決める月 2026-10〜2028-09 の24か月で判定）", "J42F"),   # 🆕 2026-10-08
    ("tsmom-lab.json", "R11 株価指数・商品（MT4）と為替（MT5）の時系列モメンタム（12か月の向き・量をそろえる・月1・1回だけ数えた）", "R11"),   # 🆕 2026-10-08 夜
    ("fx-value-lab.json", "F2 為替の割安と経済の勢い（8通貨・実質実効為替レートの5年の変化／物価・失業率の12か月の変化・月1・費用とスワップ・2004〜2026-08・1回だけ数えた）", "F2"),   # 🆕 2026-10-10 ファンダの柱の1本目
    ("sq-morning-lab.json", "J43 SQの日（第2金曜日）の朝：寄りの窓の戻しと「寄りで買わない」目印をほかの金曜日と比べる（日足の寄り→大引け・2006〜2026-10・1回だけ数えた）", "J43"),   # 🆕 2026-10-09
    ("gap-forward.json", "J13F 窓の戻し・前向き（全上場の毎朝・寄り→9:30）", "J13F"),   # 🆕 2026-10-06 夜 腕B。取引は持たず progress に回数
    ("bounce-cost-lab.json", "J19 安く寄った株の戻り（銘柄ごとの売り買いの差を引く・2006〜2026年・1回だけ数えた）", ""),   # 🆕 2026-10-07
    ("open5-skip-lab.json", "J27 最初の5分で下げた株を足を1本空けて買う（9:10→9:30・銘柄ごとの売り買いの差を引く・約40朝・1回だけ数えた）", ""),   # 🆕 2026-10-07 夜
    ("market-dip-forward.json", "J25F 相場全体が安く寄った朝の深い下げを指値で拾う・前向き（全上場の毎朝・寄り→9:30・費用後）", "J25F"),   # 🆕 2026-10-07
    ("auction-forward.json", "J31F 空売りの前向き（目印 B・C・10億円以上・寄り成行で売り引け成行で買い戻す・損切りなし／+10%・費用後）", "J31F"),   # 🆕 2026-10-08
    ("lunch-gap-forward.json", "R10F 昼休みの窓と同じ向きに後場を持つ前向き（1321.T の1時間足・費用 0.01%）", "R10F"),   # 🆕 2026-10-08
    # 🔁 2026-11-20 オーナー「C と D も外す」＝J-Quants の数で数えた研究（F1・F1GF・J47・J50・J52・J9）の行を外した
    #    （J-Quants の案内で、分析結果の続けての公開・第三者への表示は ×・相談メモ⑪ の C・D）。結果は手元の research/jq-results/ だけ。
    #    ⚠️ ここに戻さない（check_site_consistency.py の check_jquants_public が JQ_PRIVATE_RESULTS で見張る）
    ("stop-entry-lab.json", "SE 損切りの線まで待って同じ向きに指値で入る（日足・4時間足・監視18銘柄・入口60・費用後・過去のデータ・1回だけ）", "SE"),   # 🆕 2026-10-24 テクニカルの区切りの例外・数字は R
    ("se-m5-lab.json", "SE 損切りの線まで待って同じ向きに指値で入る（5分足・8ペア・入口32・実スプレッド・過去のデータ・1回だけ・手元の MT5）", "SE"),   # 🆕 2026-10-24 手元で数えて送る・数字は R
]
# 🆕 2026-10-06 目印（見分け方）の前向き（kind: marker）。「期待値がプラスか」ではなく「目印あり−なしの差が0より下か」を
# 判定するので、上の SOURCES とは別の節に載せる（確認＝confirm／ストップ＝stop）
MARKER_SOURCES = [
    ("highs-trap-forward.json", "J10F 高値更新の翌朝の罠の目印・前向き", "J10F"),
    ("gap-forward.json", "J13F 窓の戻し・前向き（全上場の毎朝・寄り→9:30）", "J13F"),   # 🆕 2026-10-06 夜 腕A（marker_titles）
    ("prevgap-forward.json", "J17F 「寄りで買わない」目印の前向き（その銘柄だけの窓・前の日 +5％以上との重なり・寄り→9:30）", "J17F"),   # 🆕 2026-10-07
    ("tvsurge-forward.json", "J26F 目印C「前の日の売買代金の急増」の前向き（20営業日平均の5倍以上・寄り→9:30）", "J26F"),   # 🆕 2026-10-07 夜
]
# 🆕 2026-10-07 見込みなしで途中で止めた前向きの腕（オーナー「検証中リストは増えすぎても見づらくなるので、見込みがないと
# 思ったら検証済みリストに移動させてください」・決まり＝PILLAR_PREREG.md「見込みなしで止める決まり」③）。前向きの記録
# （Actions が書く）は書き換えない＝ここに1行足すと、検証中リスト・研究の地図から外れ、この一覧の「⏹ ストップ」に載る。
# 根拠は結果の出たほかの検証だけ（その前向き自身の途中の数字は見ない）。n＝止めた日の回数。あとで決めた回数に届いて
# 本当の判定が出たら、そちらを優先して載せる。reason は公開ページにも出す＝記号や検証の番号を入れない（番号は evidence へ）
RETIRED = [
    # 2026-10-07 夜：J13F 腕B（窓 −3％以下を寄りで買う）は J28 で費用の見積もりが重すぎる疑いが出たので取り消した（PREREG「見込みなしで止める決まり」の追記）
    {"src": "yori-forward.json", "id": "F2", "on": "2026-10-07", "n": 4, "cat": "jp",
     "name": "前の日に出来高が急に増えた株のうち、前の日の終わりより3パーセント以上高く始まったものを寄りで買い、9時15分に売る形", "evidence": "J13・J14・J15・J18・J22",
     "reason": "高く始まった株は寄りのあとにほかの株より値下がりしやすい（戻されやすい）と、ほかの検証で昔の期間も最近も出ている。判定まで4〜5年かかる"},
    {"src": "yori-forward.json", "id": "F4", "on": "2026-10-07", "n": 3, "cat": "jp",
     "name": "前の日に出来高が急に増えた株のうち、前の日に5パーセント以上上がり、9時15分に寄りから2パーセント以上上がっているものを買い、大引けで売る形", "evidence": "J16・J20",
     "reason": "前の日に5パーセント以上上がった株は寄りのあとにほかの株より値下がりしやすいと、ほかの検証で昔の期間も最近も出ている。判定まで約6年かかる"},
    {"src": "yori-forward.json", "id": "F6", "on": "2026-10-07", "n": 1, "cat": "jp",
     "name": "前の日に出来高が急に増えた株のうち、前の日の終わりより3パーセント以上高く始まったものを寄りで買い、9時30分に売る形", "evidence": "J13・J14・J15・J18・J22",
     "reason": "高く始まった株は寄りのあとにほかの株より値下がりしやすい（戻されやすい）と、ほかの検証で昔の期間も最近も出ている。判定まで4〜5年かかる"},
    # 2026-12-02 午後：オーナー「OJ6F を止める」＝前向きの自動の実行も止めた（PILLAR_PREREG.md「OJ7」の終わりに記録）。登録から1日＝「60日たってから」の決まりの前に、オーナーが決めた
    {"src": "oj6-forward.json", "id": "OJ6", "on": "2026-12-02", "n": 0, "cat": "fx",
     "name": "ドル円・ユーロ円・ポンド円がそろって東京の時間の高値か安値を抜けたあと、1回目の押し目で入る形（決まりの紙 v6）", "evidence": "OJ6X・OJ6M・OJ7",
     "reason": "入る条件が厳しく、昔の値動きで数えると1年に1回も入らないため、決めた回数に届くまで100年以上かかる。"
               "また、昔の取引を勝ちと負けに分けて比べると、足した条件は負けだけでなく勝ちも同じくらい外しており、負けを避ける働きが見えなかった"},
    # 2026-12-15：研究の入れ替え（PILLAR_PREREG.md「研究の入れ替え」＝新しい研究を1つ足したら古い研究を1つ終える・GN1 と VM1 の登録の分）。
    # 選び方＝最後の判定までの残りの年数がいちばん長いもの（回数と日付だけ・損益は見ていない）。lead＝理由の前に付ける言葉
    {"src": "combo-forward.json", "id": "CF1", "on": "2026-12-15", "n": 0, "cat": "all", "lead": "入れ替えで終了した",
     "name": "一目均衡表（いちもくきんこうひょう：トレンドの向きを見る指標）と、ボリンジャーバンド（値動きのふだんの幅を表す線）の下の線、値動きを追いかける損切りの組み合わせ", "evidence": "回数と日付だけ",
     "reason": "始めてから78日で決済の済んだ取引が1件も無く、最後の区切りの150件まで約5年かかる。"
               "新しい研究を1つ足したら古い研究を1つ終える決まりで、答えが出るのがいちばん遅いものとして終了した"},
    {"src": "yori-forward.json", "id": "F7", "on": "2026-12-15", "n": 78, "cat": "jp", "lead": "入れ替えで終了した",
     "name": "前の日に出来高が急に増えた株のうち、9時15分に寄りから2パーセント以上上がっているものを買い、9時30分に売る形", "evidence": "回数と日付だけ",
     "reason": "1000回で判定する決まりだが、70日で78回しか集まらず、判定まであと2年以上かかる。"
               "新しい研究を1つ足したら古い研究を1つ終える決まりで、答えが出るのがいちばん遅いものとして終了した"},
]
# 🆕 2026-10-18 過去のデータで1回だけ数えて「◯ 低い費用ならプラス」などの途中の判定だった腕を、そのあとの確かめ
# （実際の費用の測り直しなど）を受けてオーナーが区切ったもの。記録（Actions が書く）は書き換えない＝ここに1行足すと
# 検証済みリストの「⏹ ストップ」に載る。数字は記録の results[腕]["net"]（ベーシスポイント）から取る＝手で写さない。
# reason は公開ページにも出す＝記号や検証の番号を入れない（番号は evidence へ）
CLOSED = [
    {"src": "fx-confirm-lab.json", "id": "XC1", "on": "2026-10-18", "evidence": "X3・XC1・手元の費用の測り直し（10/10）",
     "reason": "過去のデータで2回（2012〜2026年と、使っていなかった2004〜2011年）同じ向きに出たが、使っている業者の口座で"
               "実際の往復の費用を測ると中央値1.55pips（手数料込み）で、費用を引く前の約+1.9ベーシスポイントがほとんど残らないため、"
               "前向きはせずに区切った（2026-10-18 オーナーの判断）"},
]
# 🆕 2026-11-13 期待値でも目印でもない「気配や注文が寄りまでにどう動くか」の問い（オーナー「両方とも進めてください」＝
# J10b の判定を検証済みリストに載せる）。記録の JSON の判定の欄（key）に固定された判定をそのまま写す＝手で書かない。
# 判定の前は載せない（数えている途中は検証中リストと研究の地図が受け持つ）。mean＝判定の欄の平均の名前。
# means＝結果の言葉ごとの読み方（記号や検証の番号を入れない）。新しい問いを足すときはここに1行
OBSERVE_SOURCES = [
    {"src": "j10b-records.json", "key": "verdict", "sec": "J10b", "mean": "mean",
     "title": "寄り前（8:59）の気配の窓の大きさは、寄り値までに縮むか（8:59 の窓の大きさ − 寄りの窓の大きさ・オーナーの画面の記録・20営業日で1回だけ）",
     "means": {"縮みやすい": "8:59 の気配が前の日の終値から離れているほど、寄り値では終値の側へ戻って寄りやすい。"
                            "8:59 の気配で付けた「寄りで買わない」目印は仮で、ぎりぎりの銘柄は寄り値で決める（点検表 日本株⑤）",
               "広がりやすい": "8:59 の気配より、寄り値のほうが前の日の終値から離れて寄りやすい",
               "見えない": "8:59 の気配と寄り値で、窓の大きさに決まった向きの差は見えない"}},
    {"src": "j10b-records.json", "key": "verdict_j46", "sec": "J46", "mean": "mean_diff",
     "title": "寄り前の注文の多さ（ふだんの1日の売買代金に対する割合）で、寄り→9:30 は分かれるか（同じ朝の多い3分の1 − 少ない3分の1・1000件で1回だけ）",
     "means": {"罠の目印（兆し）": "寄り前の注文が多い株は、同じ朝のほかの株より寄りのあと下げやすく、費用を引くとマイナス（使う前に別の前向きで確かめる）",
               "強さの目印（兆し）": "寄り前の注文が多い株は、同じ朝のほかの株より寄りのあと上げやすく、費用を引いてもプラス（使う前に別の前向きで確かめる）",
               "見えない": "寄り前の注文の多さで、寄り→9:30 に決まった向きの差は見えない"}},
    {"src": "j10b-records.json", "key": "verdict_j53q1", "sec": "J53 Q1", "mean": "mean_diff",
     "title": "寄り前の注文の向き（買い側 ÷ 両側）で、寄り→9:30 は分かれるか（同じ朝の買いの多い3分の1 − 売りの多い3分の1・1000件で1回だけ・98.33％の幅）",
     "means": {"上がりやすい目印（兆し）": "寄り前に買いの注文が多い株は、同じ朝のほかの株より寄りのあと上げやすく、費用を引いてもプラス（使う前に別の前向きで確かめる）",
               "逆向き（兆し）": "寄り前に買いの注文が多い株は、同じ朝のほかの株より寄りのあと弱い",
               "見えない": "寄り前に買いの注文が多い株と、ほかの株で、寄り→9:30 に決まった向きの差は見えない"}},
    {"src": "j10b-records.json", "key": "verdict_j53q2", "sec": "J53 Q2", "mean": "mean_diff",
     "title": "寄り前の注文が多い株の中で、向き（買い側 ÷ 両側）で寄り→9:30 は分かれるか（注文の多い半分の中の買いの多い半分 − 売りの多い半分・1000件で1回だけ・98.33％の幅）",
     "means": {"上がりやすい目印（兆し）": "寄り前の注文が多くて買いも多い株は、同じ朝のほかの株より寄りのあと上げやすく、費用を引いてもプラス（使う前に別の前向きで確かめる）",
               "逆向き（兆し）": "寄り前の注文が多くて買いも多い株は、同じ朝のほかの株より寄りのあと弱い",
               "見えない": "寄り前の注文が多くて買いも多い株と、ほかの株で、寄り→9:30 に決まった向きの差は見えない"}},
    {"src": "j10b-records.json", "key": "verdict_j53q3", "sec": "J53 Q3", "mean": "mean_diff",
     "title": "寄り前の注文が多い株の中で、全体より安く寄った株は寄り→9:30 で上がりやすいか（注文の多い半分の中の安く寄った株 − 高く寄った株・1000件で1回だけ・98.33％の幅）",
     "means": {"上がりやすい目印（兆し）": "寄り前の注文が多いのに全体より安く寄った株は、同じ朝のほかの株より寄りのあと上げやすく、費用を引いてもプラス（使う前に別の前向きで確かめる）",
               "逆向き（兆し）": "寄り前の注文が多いのに全体より安く寄った株は、同じ朝のほかの株より寄りのあと弱い",
               "見えない": "寄り前の注文が多いのに全体より安く寄った株と、ほかの株で、寄り→9:30 に決まった向きの差は見えない"}},
]
TRACKER = "signal-lab-tracker.json"     # 🆕 2026-10-07 シグナルの条件（仮説）の採点で終わったもの（⛔反証・⏹見込みなし）


# 🆕 2026-10-08 夜 判定の数字はそのままで、記録に書かれた理由の文だけを正確なものに直す表（記録のファイル名, 腕）→ 理由。
#    R11 の道具は「偽薬に勝ったか」で言い分けずに「偽薬やいつも買いと区別できない」と書いた＝Q1 は偽薬には勝っている（p 0.0035）ので直す
REASON_FIX = {
    ("tsmom-lab.json", "Q1"): "過去のデータで1回だけ数えて、でたらめな向きには勝つが、いつも買い（同じ量・同じ費用）より成績が低く、"
                              "費用後の平均の幅も0をまたぐ（1990-01〜2026-08）",
    ("tsmom-lab.json", "Q2"): "過去のデータで1回だけ数えて、スワップ込みの費用後の平均がマイナス寄りで、でたらめな向きと区別できない（2005-04〜2026-08）",
}


def retired(src, cid):
    """見込みなしで止めた腕なら RETIRED の1行、そうでなければ None（src は記録の JSON のファイル名）"""
    base = src.replace("\\", "/").rsplit("/", 1)[-1]
    return next((r for r in RETIRED if r["src"] == base and r["id"] == cid), None)


def closed(src, cid):
    """オーナーが区切った過去のデータの腕なら CLOSED の1行、そうでなければ None"""
    base = src.replace("\\", "/").rsplit("/", 1)[-1]
    return next((c for c in CLOSED if c["src"] == base and c["id"] == cid), None)


def closed_verdict(data, c):
    """記録の results[腕]["net"]（ベーシスポイント）から「⏹ ストップ」の判定を組み立てる（verdicts と同じ単位＝割合）"""
    res = ((data.get("results") or {}).get(c["id"]) or {})
    net = res.get("net") or {}
    bp = (lambda x: None if x is None else x / 10000)
    return {"status": "stop", "decided_on": c["on"], "n": res.get("n"), "mean": bp(net.get("mean")),
            "lo": bp(net.get("lo")), "hi": bp(net.get("hi")), "reason": c["reason"], "closed": True}


def retired_verdict(r):
    return {"status": "stop", "decided_on": r["on"], "n": r["n"], "mean": None, "lo": None, "hi": None,
            "reason": f"{r.get('lead') or '見込みなしで途中で止めた'}：{r['reason']}（根拠：{r['evidence']}・途中の数字は見ていない）", "retired": True}


# 🆕 2026-09-30 総当たりのふるい分け（kind: screen・判定は screen_judge.py）。組み合わせが数千あるので、1行ずつではなく
# 理由ごとの件数・昇格のあとで消えたもの・直す出発点の候補だけを載せる。関門を越えたものは昇格リスト（promotion_list.py）へ
SCREEN_SOURCES = [
    ("m6-screen.json", "M6 ポンド円・ロンドン時間の総当たり（手元の MT5 の5分足・過去に1回ずつ）"),
    ("m7-screen.json", "M7 4時間足の総当たり（為替8ペア・手元の MT5 の実スプレッド・1回ずつ）"),   # 🆕 2026-10-01
]


def _label(r):
    return f"{r['sec']}-{r['id']}" if r["sec"] else r["id"]


def _progress(r):
    """数えている途中の書き方。goal が回数なら「n/goal回」、期間の区切り（文字）なら「n回・期間」"""
    g = r.get("goal")
    return f"{r['n']}/{g}回" if isinstance(g, int) else f"{r['n']}回・{g}"


def _pct(x):
    return "—" if x is None else f"{x * 100:+.2f}％"


def _count(data, cid, flagged=False):
    """数えた回数。取引を1行ずつ持たない記録（J13F）は progress に回数を書く"""
    if cid in (data.get("progress") or {}):
        return data["progress"][cid]
    return sum(1 for t in data.get("trades", []) if t.get("c") == cid and (t.get("f") or not flagged))


def _num(x, unit):
    """記録の単位で書く（unit: R＝損切りまでの幅を1とした単位／pips＝満玉1つ分の pips／points＝株価指数の点／既定＝損益率）"""
    if unit == "pips":
        return "—" if x is None else f"{x:+.2f}pips"      # 🆕 2026-11-17 KT1（満玉1つ分の pips）
    if unit == "points":
        return "—" if x is None else f"{x:+.2f}点"        # 🆕 2026-12-13 CKI（株価指数の点＝日経は円・ダウはドル）
    return _r(x) if unit == "R" else _pct(x)


def collect(sources=SOURCES):
    stop, plus, watching = [], [], []
    for path, name, sec in sources:
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        titles, goal = data.get("titles", {}), data.get("goal")
        for cid, title in titles.items():
            v = (data.get("verdicts") or {}).get(cid)
            if not v and retired(path, cid):
                v = retired_verdict(retired(path, cid))      # 🆕 2026-10-07 見込みなしで途中で止めた
            if not v and closed(path, cid):
                v = closed_verdict(data, closed(path, cid))  # 🆕 2026-10-18 途中の判定のあとオーナーが区切った
            if not v and data.get("kind") == "backtest":
                continue          # 過去のデータで1回だけ数えたもの＝ストップ以外は載せない（前向きは別に登録する）
            fix = REASON_FIX.get((path.replace("\\", "/").rsplit("/", 1)[-1], cid))
            if v and fix:
                v = dict(v, reason=fix)
            row = {"src": name, "sec": sec, "id": cid, "title": title, "goal": goal, "v": v, "unit": data.get("unit", "pct"),
                   "n": _count(data, cid)}
            (watching if not v else plus if v["status"] == "plus" else stop).append(row)
        base = path.replace("\\", "/").rsplit("/", 1)[-1]
        for r in RETIRED:                 # 🆕 2026-12-15 記録に titles の無い前向き（combo-forward）を終了したとき＝RETIRED の行だけで載せる
            if r["src"] == base and r["id"] not in titles and not data.get("verdicts"):
                stop.append({"src": name, "sec": sec, "id": r["id"], "title": r["name"], "goal": goal, "v": retired_verdict(r),
                             "unit": data.get("unit", "pct"), "n": r["n"]})
    return stop, plus, watching


def collect_markers(sources=None):
    """目印の前向き（kind: marker）→ 行の一覧。n＝目印ありの取引の回数"""
    out = []
    for path, name, sec in (MARKER_SOURCES if sources is None else sources):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        if data.get("kind") == "marker":
            titles, verdicts = data.get("titles", {}), data.get("verdicts")
        elif data.get("marker_titles"):          # 🆕 J13F：1つの記録に買いの腕（titles）と目印の腕（marker_titles）がある
            titles, verdicts = data["marker_titles"], data.get("marker_verdicts")
        else:
            continue
        for cid, title in titles.items():
            v = (verdicts or {}).get(cid)
            if not v and retired(path, cid):
                v = retired_verdict(retired(path, cid))      # 🆕 2026-10-07 見込みなしで途中で止めた
            out.append({"src": name, "sec": sec, "id": cid, "title": title, "goal": data.get("goal"),
                        "v": v, "n": _count(data, cid, flagged=True)})
    return out


def split_waiting(rows, root=None, go_live=None):
    """合格側の行を、数え直しの記録があるもの（そのまま合格）と、まだのもの（🔍 数え直し待ち）に分ける。
    使い始めの日より前に決まったものは、そのまま合格（さかのぼらない）"""
    ok, wait = [], []
    for r in rows:
        v = r.get("v") or {}
        (wait if RS.is_waiting(_label(r), v.get("decided_on"), root, go_live) else ok).append(r)
    return ok, wait


def render_markers(rows, root=None, go_live=None):
    """目印（見分け方）の前向きの節"""
    L = ["## 🔎 目印（見分け方）の前向き", "",
         "「入らない方がいい」目印が本当に効くかを、登録のあとの取引だけで数えたもの。数字は目印あり−なしの平均の差（費用前）。"
         "目印ありが決めた回数に届いた日に1回だけ判定し、差の95％の幅がまるごと0より下なら「確認」、それ以外は「ストップ」。", ""]
    if not rows:
        return L + ["- まだ無い", ""]
    done = [r for r in rows if r["v"]]
    if done:
        L += ["| 検証 | 目印 | 結果 | 判定日 | 目印ありの回数 | 差 | 95％の幅 | 理由 |", "|---|---|---|---|---:|---:|---|---|"]
        for r in done:
            v = r["v"]
            res = "✅ 確認" if v["status"] == "confirm" else "⏹ ストップ"
            if v["status"] == "confirm" and RS.is_waiting(_label(r), v.get("decided_on"), root, go_live):
                res = RS.WAIT_MARK + "（数え直すまで使わない）"
            L.append(f"| {_label(r)} | {r['title']} | {res} | {v['decided_on']} | {v['n']} | {_pct(v['mean'])} | "
                     f"{_pct(v['lo'])}〜{_pct(v['hi'])} | {v['reason']} |")
    L += [f"- 👀 {_label(r)} {r['title']}（目印あり {_progress(r)}）" for r in rows if not r["v"]]
    return L + [""]


def collect_observe(sources=None):
    """気配・注文の動き方の問い（OBSERVE_SOURCES）→ 判定の出たものだけの行の一覧。記録が無い・判定がまだなら飛ばす"""
    out = []
    for s in (OBSERVE_SOURCES if sources is None else sources):
        try:
            with open(s["src"], encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        v = data.get(s["key"])
        if not isinstance(v, dict) or not v.get("status"):
            continue
        status = v["status"]
        word = next((w for w in s.get("means", {}) if status.startswith(w)), None)
        out.append({"sec": s["sec"], "title": s["title"], "status": status, "decided_on": v.get("decided_on") or "—",
                    "n": v.get("n"), "mean": v.get(s.get("mean", "mean")), "lo": v.get("lo"), "hi": v.get("hi"),
                    "means": s.get("means", {}).get(word, "") if word else ""})
    return out


def render_observe(rows):
    """気配・注文の動き方の問いの節（判定の出たものだけ）"""
    L = ["## 📏 気配・注文の動き方の問い（前向き・決めた件数で1回だけ判定）", "",
         "期待値や「入らない方がいい」目印ではなく、寄り前の気配や注文が寄りまでにどう動くかを、オーナーの画面の記録で数えたもの。"
         "数字は平均と、日で引き直した95％の幅。判定が出たものだけ載せる（数えている途中は検証中リスト）。", ""]
    if not rows:
        return L + ["- まだ無い", ""]
    L += ["| 検証 | 問い | 結果 | 判定日 | 件数 | 平均 | 95％の幅 | 読み方 |", "|---|---|---|---|---:|---:|---|---|"]
    esc = (lambda t: str(t).replace("|", "\\|"))           # 表の中の縦線で列が崩れないように
    for r in rows:
        L.append(f"| {r['sec']} | {esc(r['title'])} | {esc(r['status'])} | {r['decided_on']} | {r['n'] if r['n'] is not None else '—'} | "
                 f"{_pct(r['mean'])} | {_pct(r['lo'])}〜{_pct(r['hi'])} | {esc(r['means'] or '—')} |")
    return L + [""]


def collect_tracker(path=TRACKER):
    """シグナルの条件（仮説）の採点で終わったもの → 行の一覧（新しく止めた順）。⛔反証＝期待と逆向きにはっきり出た／
    ⏹見込みなし＝signal_lab_tracker.futility（効きが小さすぎる・時間がかかりすぎる）"""
    try:
        with open(path, encoding="utf-8") as fh:
            hyps = json.load(fh).get("hypotheses") or []
    except (OSError, ValueError):
        return []
    import signal_lab_tracker as T
    flips = {h.get("flipped_from"): h for h in hyps if h.get("flipped_from")}
    out = []
    for h in hyps:
        st = h.get("status")
        if st not in ("rejected", "retired"):
            continue
        f = h.get("forward") or {}
        fl = flips.get(h.get("id")) or {}
        on = (h.get("retired_at") or h.get("rejected_at")
              or ((fl.get("flip_evidence") or {}).get("window") or "").split("〜")[-1] or "")
        if st == "retired":
            why = T.RETIRE_WORDS.get(h.get("retire_reason"), "見込みなし")
        else:
            why = "期待と逆向きにはっきり出た" + (f"（逆向きで登録し直した：{fl['id']}）" if fl.get("id") else "")
        out.append({"id": h.get("id"), "name": T.plain_name(h.get("filter") or {}), "kind": h.get("kind"), "status": st,
                    "reason": h.get("retire_reason"),
                    "registered": (h.get("registered_at") or "")[:10], "on": on, "n": f.get("n") or 0,
                    "mean": f.get("avgR"), "lo": f.get("rci_lo"), "hi": f.get("rci_hi"), "why": why})
    return sorted(out, key=lambda r: (r["on"], r["id"] or ""), reverse=True)


METHOD_REG = "method-lab-registry.json"   # 🆕 2026-11-17 毎日の新しい方法（research_rotation.py）で終わったもの


def collect_methods(path=METHOD_REG):
    """毎日の新しい方法のうち、前向きで終わったもの（⛔却下・⏹見込みなし・🔄入れ替えで外した）→ 行の一覧（新しい順）。"""
    try:
        with open(path, encoding="utf-8") as fh:
            ms = json.load(fh).get("methods") or []
    except (OSError, ValueError):
        return []
    import signal_lab_tracker as T
    out = []
    for m in ms:
        st = m.get("status")
        if st not in ("rejected", "retired"):
            continue
        f = m.get("forward") or {}
        why = (T.RETIRE_WORDS.get(m.get("retire_reason"), "見込みなし") if st == "retired"
               else "前向きで平均がはっきりマイナスに出た")
        out.append({"id": m.get("id"), "name": m.get("name") or "", "status": st, "reason": m.get("retire_reason"),
                    "registered": (m.get("registered_at") or "")[:10], "on": m.get("retired_at") or m.get("rejected_at") or "",
                    "n": f.get("n") or 0, "mean": f.get("avgR"), "lo": f.get("rci_lo"), "hi": f.get("rci_hi"), "why": why})
    return sorted(out, key=lambda r: (r["on"], r["id"] or ""), reverse=True)


def render_methods(rows):
    """毎日の新しい方法で終わったものの節"""
    L = ["## 🆕 毎日の新しい方法で終わったもの", "",
         "2026-11-18 から毎日1つ、過去の日足で条件を満たした新しい売買の決まりを登録し、登録した日より後のシグナルだけで採点している。"
         "そのうち、前向きで平均がはっきりマイナスに出た（⛔）・見込みなしで止めた（⏹）・毎日の入れ替えで外した（🔄）もの。"
         "数字は費用を引いた1回あたりの損益（R）。決まりは `PILLAR_PREREG.md`「毎日の新しい方法と入れ替え（2026-11-17）」。", ""]
    if not rows:
        return L + ["- まだ無い", ""]
    L += ["| 方法 | 結果 | 止めた日 | 登録 | 前向きの回数 | 平均 | 95％の幅 | 理由 |", "|---|---|---|---|---:|---:|---|---|"]
    for r in rows:
        res = ("🔄 入れ替えで外した" if r.get("reason") == "culled" else "⏹ 見込みなし") if r["status"] == "retired" else "⛔ 却下"
        L.append(f"| {r['id']} {r['name']} | {res} | {r['on'] or '—'} | {r['registered']} | {r['n']} | {_r(r['mean'])} | "
                 f"{_r(r['lo'])}〜{_r(r['hi'])} | {r['why']} |")
    return L + [""]


def render_tracker(rows):
    """シグナルの条件（仮説）の採点で終わったものの節"""
    L = ["## 🧪 シグナルの条件（仮説）の採点で終わったもの", "",
         "登録した日より後に出たシグナルだけで採点した仮説のうち、期待と逆向きにはっきり出た（⛔ 反証）か、見込みなしで止めた（⏹）もの。"
         "数字はいまの記録の1回あたりの損益（R＝損切りまでの幅を1とした単位）と、その95％の幅（止めたあとも採点は続くので、止めた日の数字とは違うことがある）。決まりは `signal_lab_tracker.py` と "
         "`PILLAR_PREREG.md`「見込みなしで止める決まり」。", ""]
    if not rows:
        return L + ["- まだ無い", ""]
    L += ["| 仮説 | 問い | 結果 | 止めた日 | 前向きの回数 | 平均 | 95％の幅 | 理由 |", "|---|---|---|---|---:|---:|---|---|"]
    for r in rows:
        q = "負けやすいか" if r["kind"] == "gate" else "勝ちやすいか"
        res = ("🔄 入れ替えで外した" if r.get("reason") == "culled" else "⏹ 見込みなし") if r["status"] == "retired" else "⛔ 反証"
        L.append(f"| {r['id']} {r['name']} | {q} | {res} | {r['on'] or '—'} | {r['n']} | {_r(r['mean'])} | "
                 f"{_r(r['lo'])}〜{_r(r['hi'])} | {r['why']} |")
    return L + [""]


def collect_screens(sources=None):
    out = []
    for path, name in (SCREEN_SOURCES if sources is None else sources):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            continue
        if data.get("kind") == "screen":
            out.append(dict(data, src=name))
    return out


def _r(x):
    return "—" if x is None else f"{x:+.3f}R"


def _p(x):
    return "—" if x is None else f"{x * 100:.1f}％"


def render_screens(screens):
    """総当たりのふるい分けの節（落ちたもの）"""
    import screen_judge as J
    L = ["## 🧮 総当たりのふるい分け（過去のデータで1回ずつ・落ちたもの）", "",
         "組み合わせが数千あるので、理由ごとの件数だけを載せる（全部の表は手元の `research/` の下）。"
         "関門を越えたものは `promotion-list.md`（昇格リスト）へ。数字は1回あたりの損益（R＝損切りまでの幅を1とした単位・費用後）。", ""]
    if not screens:
        return L + ["- まだ無い（手元で数えた記録が届くと載る）", ""]
    for s in screens:
        L += [f"### {s['src']}", ""]
        for rd in s.get("rounds", []):
            c = s.get("counts", {}).get(rd["round"], {})
            parts = [f"{J.REASONS[k]} {c.get(k, 0):,}" for k in J.SCREEN_REASONS]
            L.append(f"- ラウンド {rd['round']}（{rd['ran_on']} 実行・{rd['n_combos']:,}通り・多重検定の総数 {rd['m_total']:,}）："
                     + "／".join(parts) + f"／**昇格候補 {c.get('candidate', 0):,}**")
            rdg = s.get("reading", {}).get(rd["round"], {})
            if rdg:
                tfname = {"M5": "5分足", "M15": "15分足", "H1": "1時間足", "H4": "4時間足"}
                L.append("  - 読むための数字（判定ではない）：" + "／".join(
                    f"{tfname.get(k, k)} 期待値がプラス {v['plus']}/{v['combos']}・期待値の中央値 {_r(v['median_mean'])}・勝率の中央値 {_p(v['median_win'])}"
                    for k, v in rdg.items()))
        for r in s.get("redo", []):
            L.append(f"- やり直し：ラウンド {r['round']}（{r['on']}）理由＝{r['reason']}")
        gone = s.get("stopped_after_promotion", [])
        L += ["", "#### 昇格のあとで消えたもの", ""]
        if gone:
            L += ["| 組み合わせ | ラウンド | 段階 | 判定日 | 回数 | 期待値 | 95％の幅 |", "|---|---|---|---|---:|---:|---|"]
            for g in gone:
                L.append(f"| {g['id']} {J.describe(s, g['id'])} | {g['round']} | {J.REASONS.get(g['reason'], g['reason'])} | "
                         f"{g['decided_on']} | {g['n']} | {_r(g['mean'])} | {_r(g['lo'])}〜{_r(g['hi'])} |")
        else:
            L.append("- 無い")
        near = s.get("near_misses", [])
        L += ["", f"#### 直す出発点の候補（上位{J.NEAR_TOP}・t＝期待値÷ぶれ の大きい順）", ""]
        if near:
            L += ["| 組み合わせ | ラウンド | 落ちた理由 | 回数 | 勝率 | 期待値 | 95％の幅 | PF |", "|---|---|---|---:|---:|---:|---|---:|"]
            for x in near:
                pf = "—" if x.get("pf") is None else f"{x['pf']:.2f}"
                L.append(f"| {x['id']} {J.describe(s, x['id'])} | {x['round']} | {J.REASONS.get(x['reason'], x['reason'])} | {x['n']} | "
                         f"{_p(x['win'])} | {_r(x['mean'])} | {_r(x['lo'])}〜{_r(x['hi'])} | {pf} |")
            L += ["", "⚠️ ここから選んで同じ期間で数え直すと、偶然の当たりを拾いやすい。直すときは、直す中身と理由を先に登録する（`PILLAR_PREREG.md`「M6」の「直して数え直す」）。"]
        else:
            L.append("- 無い")
        L.append("")
    return L


# 🆕 2026-11-20 日本株の決算の数字（J-Quants）を使う研究は載せない＝あることだけ書く（research_map.JP_PRIVATE_NOTE と同じ文）
JP_PRIVATE_NOTE = "日本株の決算の数字（財務）を使う研究は、データの利用条件のため手元だけで行っていて、ここには載せていません。"


def render(stop, plus, watching, now=None, screens=(), markers=(), tracker=(), observe=(), methods=(), waiting=()):
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes")
    L = ["# 検証済みリスト", "",
         f"更新: {now}（GitHub Actions が記録から組み立てる。手で書かない）。",
         "決まり（2026-09-28 オーナー）：検証（前向き、または過去のデータで1回だけ数えたもの）で**1000回を超えて期待値がプラスにならなかったものは、検証をストップしてここに載せる**。"
         "「プラス」は費用後の平均の95％の幅がまるごと0より上のとき。数字は費用を引いた1回あたりの損益率（末尾が R のものは、損切りまでの幅を1とした単位）。銘柄名は出さない。", "",
         "🆕 2026-10-07〜 判定を待たずに**見込みなしで途中で止めたもの**も「⏹ ストップ」に載せる（理由の欄に「見込みなし」・決まりは `PILLAR_PREREG.md`「見込みなしで止める決まり」）。", "",
         JP_PRIVATE_NOTE, "",   # 🆕 2026-11-20 J-Quants の数で数えた研究は載せない（相談メモ⑪ の D）
         "## ⏹ ストップ（期待値がプラスにならなかった・見込みなしで止めた）", ""]
    if stop:
        L += ["| 検証 | 決まり | 判定日 | 回数 | 平均（費用後） | 95％の幅 | 理由 |", "|---|---|---|---:|---:|---|---|"]
        for r in stop:
            v = r["v"]
            u = r.get("unit")
            L.append(f"| {_label(r)} | {r['title']} | {v['decided_on']} | {v['n']} | {_num(v['mean'], u)} | "
                     f"{_num(v['lo'], u)}〜{_num(v['hi'], u)} | {v['reason']} |")
    else:
        L.append("- まだ無い")
    L += ["", "## ✅ プラスを確認（使うかどうかはオーナーが決める）", ""]
    if plus:
        L += ["| 検証 | 決まり | 判定日 | 回数 | 平均（費用後） | 95％の幅 |", "|---|---|---|---:|---:|---|"]
        for r in plus:
            v = r["v"]
            u = r.get("unit")
            L.append(f"| {_label(r)} | {r['title']} | {v['decided_on']} | {v['n']} | {_num(v['mean'], u)} | {_num(v['lo'], u)}〜{_num(v['hi'], u)} |")
    else:
        L.append("- まだ無い")
    if waiting:
        L += ["", f"## {RS.WAIT_MARK}（数え直すまで合格として使わない）", "",
              "判定は合格側になったが、別の書き方での数え直し（`recheck/RECOUNT_GUIDE.md`）がまだのもの。", ""]
        L += [f"- {_label(r)} {r['title']}（判定日 {(r.get('v') or {}).get('decided_on', '—')}）" for r in waiting]
    L += ["", "## 👀 いま前向きで数えているもの", ""]
    L += [f"- {_label(r)} {r['title']}（{_progress(r)}）" for r in watching] or ["- 無い"]
    L += [""] + render_markers(list(markers))
    L += render_observe(list(observe))
    L += render_tracker(list(tracker))
    L += render_methods(list(methods))
    L += render_screens(screens)
    L += ["詳しい決まりは `PILLAR_PREREG.md` の各節。", "", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def main():
    stop, plus, watching = collect()
    plus, waiting = split_waiting(plus)
    md = render(stop, plus, watching, screens=collect_screens(), markers=collect_markers(), tracker=collect_tracker(),
                observe=collect_observe(), methods=collect_methods(), waiting=waiting)
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
