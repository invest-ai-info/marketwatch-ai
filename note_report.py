# -*- coding: utf-8 -*-
"""note 連載「完全自動売買への挑戦」の記事の文と画像（表・グラフ）を、取引の記録から作る（2026-12-14 新設）。

連載＝MT5 で日経225（CFD）の4つの手法（NP1D・`PILLAR_PREREG.md`「NP1D」）を自動で回し、
平日は日誌・土曜は週まとめ・月末は月まとめを note に無料で出す。負けの反省をいちばん大事にする。
口座＝note に載せるのはデモ口座（100万円から）の成績だけ。本番口座に移っても、デモ口座を同時に動かして
載せ続ける（2026-12-14 オーナー）。題名には口座の種類を入れず、本文の「口座：」の行・画像の小さな字・
おことわりで毎回書く（読む人が本物のお金と取り違えないように）。
`--account real --ledger 入れた額 --since 移った日` は、本番口座の自分用の記録を作るとき（note には載せない）。
下書きと決まりは claude.ai の doc「note 連載の下書き：自動売買の収支報告」。

使い方（手元）:
  python note_report.py daily   --trades research/note/trades.csv --date 2026-12-15 --out research/note/out
  python note_report.py weekly  --trades research/note/trades.csv --date 2026-12-19 --out research/note/out
  python note_report.py monthly --trades research/note/trades.csv --month 2026-12 --out research/note/out
  python note_report.py check   research/note/out/daily-2026-12-15.txt   # 手で足した文に煽る言葉がないか
  本番口座に移ったあと: python note_report.py daily --account real --ledger 300000 --since 2027-01-05 ...
  python note_report.py sample  --out <dir>    # 架空の数字で3種類の見本（画像に「見本」と入る）

入力（CSV・UTF-8・1行＝手じまった取引1つ。持っている途中の取引は書かない）:
  close_time, open_time   "2026-12-15 15:00"（日本時間）
  method                  A / B / C / D
  side                    buy / sell（買い / 売り でも可）
  lots, open_price, close_price
  profit_yen              手数料・スプレッド込みで付いた損益（円）
  exit_reason             tp（利確）/ sl（損切り）/ time（時間で手じまい）/ guard（止める決まり）/ manual（手で決済）
  risk_yen                （空でも可）損切りにかかったときの予定の損（円）
  slip_pts                （空でも可）入るときの値段のずれ（点・＋が損）。出るときのずれ・売り買いの差・手数料は入らない
  late                    （空でも可）1 = 決まった時刻より遅れて入った
  version                 （空なら v1）決まりの版
  memo                    （空でも可）
任意で --skips（CSV: date, method, kind, reason）＝kind は「合図なし」（その日の判定で合図が出なかった・
  reason に判定の数字。例「前の晩のダウ −0.3％・ナスダック +0.6％で、+1％に届かず」）・「見送り」（決まりどおり）・
  「入れなかった」（故障）。取引のなかった日は短い日誌（合図がなかった理由・点検・ここまで）と見出し画像だけを作る。
任意で --watch（JSON: trades と days）＝日誌・週・月に「ほかに観察中の手法」の欄を足す（2026-12-16 の日誌から・A〜D の帳簿には混ぜない）。

出力: <out>/<種類>-<日付>.txt（note にそのまま貼る文）と PNG（表・帳簿の推移・負けの内訳）。
画像はスマホで読める大きさ（横 1280px・字は大きく太く）。太字のある日本語の字体（.otf/.ttf）のフォルダを
環境変数 NOTE_FONT_DIR で渡すと、それを先に使う（Windows は Yu Gothic・Meiryo がそのまま使える）。
取引の記録と出力は research/ の下に置く（手元専用・GitHub へ送らない）。業者名は文にも画像にも出さない。
文に煽る言葉（BANNED）が入ると止まる。研究の記録で、投資助言ではない。
"""
import argparse
import csv
import json
import os
import random
import sys
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.abspath(__file__))
JST = timezone(timedelta(hours=9))

SERIES = "完全自動売買への挑戦"
START_DATE = date(2026, 12, 14)          # NP1D の始め（PILLAR_PREREG.md「NP1D」）
START_LEDGER = 1_000_000                 # 帳簿の始まり（デモ＝100万円＋この EA の損益。デモの残高は使わない）
LEDGER_SINCE = START_DATE                # 帳簿の推移のグラフの始まり（本番口座に移ったら移った日）
EXPECTED_SLIP = 6.0                      # 計算で見込んだ往復の値段のずれ（点）
REVIEW_TRADES = 30
REVIEW_DATE = "2027年3月12日"
MIN_END = "2027年6月"                    # 最低6か月続ける（オーナー 2026-12-14）
WEEKDAYS = "月火水木金土日"

METHODS = {
    "A": "3日上げの翌朝に売り",
    "B": "米国株高の翌朝に売り",
    "C": "昼休みのあとの値飛びに乗る",
    "D": "月末から月初の買い",
}
D_FIXED = "月の変わり目の分は、手じまったあとにまとめて書きます"
D_QUIET = "合図なし（入るのは月の終わりの決まった1日だけです）"  # 取引のない日の「合図がなかった理由」用
TODO_FIX = "［入れなかった原因と、直したことを書いてください］"          # 人が書く欄（残ったまま check を通さない）
SCREENSHOT = "［スクショ：MT5 の損益の画面（業者が分かるところは隠す）］"
EXIT_JP = {"tp": "利確", "sl": "損切り", "time": "時間で手じまい", "guard": "止める決まり", "manual": "手で決済"}
SIDE_JP = {"buy": "買い", "sell": "売り", "買い": "買い", "売り": "売り"}

RULE, EXEC, OUTSIDE = "決まりどおりの負け", "実行の負け", "決まりの外の負け"
KINDS = (RULE, EXEC, OUTSIDE)

# 煽る言葉（オーナー 2026-12-14「不労所得や稼ぐや爆益など煽るような言葉は使わない」）。おことわりは「〜ではありません」で書くので
# 否定の文に出る語（おすすめ等）はここに入れない
BANNED = ("不労所得", "稼ぐ", "稼げ", "稼い", "爆益", "爆上げ", "億り人", "ほったらかし", "放置で", "必勝", "絶対",
          "確実に", "誰でも", "楽して", "儲か", "月収", "勝ち確", "神EA", "爆速")

# サイトへの案内（2026-12-14 オーナー「しっかりとホームページに誘導する文章」）。行き先は検証中リストの
# 株価指数・先物の欄＝手法のもとになった前向きの記録がある・証券会社の広告がないページ（トップと解説記事一覧には
# 口座開設の広告がある＝「業者や口座をすすめない」と書いた連載からは案内しない）
SITE_URL = "https://marketwatch-jp.com/research-list.html#index"
SITE_SHORT = "▼ 手法のもとになった検証の記録（時短投資ラボ「検証中リスト」・無料）\n" + SITE_URL
SITE_FULL = (
    "■ 手法のもとになった検証の記録\n"
    "この連載の手法は、私が運営しているサイト「時短投資ラボ」で検証しているものです。サイトでは、結果を見る前に決まりを"
    "書き、そのあとの新しい記録で確かめる形で検証していて、うまくいっていないものも含めて、検証中の記録をすべて無料で"
    "公開しています。サイトの記録は値段のデータから数えたもので、この連載のデモ口座の成績とは別に数えています。\n"
    "▼ 時短投資ラボ「検証中リスト」（株価指数・先物の欄）\n" + SITE_URL
)

# ほかに観察中の手法（NR8D の3つ・NR12D・OBD の3つ）＝2026-12-16 オーナー「今日の日誌からデモで回しているすべての取引を公開して手法は簡単に説明」。
# 記録は --watch（観察日誌に送るものと同じ形＝demo-watch.json）。A〜D の帳簿には混ぜない（枚数の決め方が違う）。
# 12/15 までの日誌は作り直しても欄を付けない（同日オーナー「過去の日誌は直さなくていい」）。合計には始めてからの全部を入れる
WATCH_FROM = date(2026, 12, 16)
WATCH = {
    "gap": ("朝の窓うめ", "朝の値飛びが戻ったら、戻った向きに入る"),
    "weekend": ("週の最後の日の午後", "14時に買って15時に手じまう"),
    "round": ("500円の区切り", "朝9時の値段が500円の区切りに近い日に入る"),
    "monday": ("月曜の晩", "月曜の夕方に買って火曜の朝に手じまう"),
    "gapnight": ("大きな窓の逆の晩", "朝の値飛びが大きい日の15時に逆の向きで入り、次の朝9時に手じまう"),
    "movenight": ("大きく動いた日の逆の晩", "昼の間に大きく動いた日の15時に逆の向きで入り、次の朝10時に手じまう"),
    "midweek": ("火曜から木曜の晩", "火・水は買い、木は売りで夕方に入り、次の朝に手じまう"),
    "londown": ("ロンドンだけ下げた晩", "ロンドンの株が下げ、アメリカの株が上げている晩に、ロンドンの引けで日経225を買い、次の営業日の朝8時45分に手じまう"),
    "bothdown": ("どちらも下げた晩", "ロンドンもアメリカも下げている晩に、アメリカの引け前で日経225を買い、次の営業日の朝8時45分に手じまう"),
    "lonup": ("ロンドンだけ上げた晩", "ロンドンの株が上げ、アメリカの株が下げている晩に、日経225を売り、その朝9時に手じまう"),
    "ndxnight": ("ナスダックの夜持ち", "アメリカの引けでナスダック100を買い、次に市場が開く時刻に手じまう"),
    "dividend": ("配当の日", "7月8日と10日は日経225を売り、3月と9月の配当の権利が付く最後の日は買い、どちらも朝9時に入って15時30分に手じまう"),
    "monthend": ("月末のS&P500", "月の最後から2日目のアメリカの引け前にS&P500を買い、次の月の3日目の引け前に手じまう"),
    "noise": ("ナスダックの日中のぶれ", "アメリカの市場が開いている間、30分ごとに見て、ナスダック100が普段より大きく動いた向きに入り、引けで手じまう"),
    "usoffjp": ("米国の休みの日経", "アメリカの株だけが休みの日の、前の日の15時28分に日経225を買い、休みの日の同じ時刻に手じまう"),
    "usoffuk": ("米国の休みの英国株", "アメリカの株だけが休みの日の、前の日のロンドンの引け前に英国の株価指数を買い、休みの日の同じ時刻に手じまう"),
    "usoffde": ("米国の休みのドイツ株", "アメリカの株だけが休みの日の、前の日のドイツの引け前にドイツの株価指数を買い、休みの日の同じ時刻に手じまう"),
    "chinaoff": ("中国の休みの香港株", "中国の市場が長く休む前の日の引け前に香港の株価指数を買い、休みの最後の日の引け前に手じまう"),
    "btchigh": ("ビットコインの新高値", "平日の終わりの値段が前の20日の最高値を超えた朝9時にビットコインを買い、超えなくなった朝9時に手じまう"),
    "ukoffde": ("英国の休みのドイツ株", "イギリスが休む日の2営業日前の引け前にドイツの株価指数を買い、2営業日あとに手じまう"),
    "fomcjp": ("米国の金利発表の前の日経", "アメリカの金利が発表される前の日の15時28分に日経225を買い、次の日の同じ時刻（発表の前）に手じまう"),
    "goldtwo": ("金の大きな上げのあと", "2時間ごとに見て、上向きの流れの中で金が普段の2倍より大きく上がったら買い、4営業日ほどで手じまう"),
    "openfive": ("ナスダックの最初の5分", "アメリカの市場が開いてからの5分で、ナスダック100が0.2％より大きく動いたら同じ向きに入り、引けの30分前に手じまう"),
}
WATCH_NAMES = {n for n, _ in WATCH.values()}
NIGHT = {"monday", "gapnight", "movenight", "midweek"}        # 夜をまたいで持つ＝次の営業日の日誌に書く
# あとから足した3つ（OBD・2026-12-19 登録）＝最初の記録があった日の次の日から欄に出す（EA を付ける前に「動いている」と書かない）
ADDED = {"gapnight", "movenight", "midweek"}
# 🆕 2026-12-23 OBD 追記③の4つ＝日本の夜中から早朝に入る。手じまった日の日誌に書く（夕方より後の手じまいは次の営業日）
EARLY = {"londown", "bothdown", "lonup", "ndxnight"}
EARLY_WHY = ["わけ：過去の値段で、費用を引いたあとの平均がプラスだったので、デモ口座で「決めたとおりに動くか」を見るためです。ただし、どれも偶然の差と区別できるほどではありません。",
             "損切りは4つとも、入った値段から3％の所に置きます。枚数は、いつもいちばん小さい枚数です。日経225を買う2つは1日以上持つので、大きく下げる日は一緒に負けます。"]
# 🆕 2026-12-23 OBD 追記④＝年に4日ほどだけ・その日のうちに終わる。最初の記録があった日から欄に出す
DIVIDEND = {"dividend"}
DIVIDEND_WHY = ["わけ：配当のお金が大きく動く日で、2010年からの65回は、費用を引いたあとの平均がプラスでした。ただし最近は小さくなっているので、まだ残っているかをデモ口座で見ます。年に4日ほどしかありません。",
                "損切りは入った値段から3％の所に置きます。枚数は、いつもいちばん小さい枚数です。"]
# 🆕 2026-12-24 OBD 追記⑤＝月に1回だけ・4日ほど持つ。手じまった日の日誌に書く（日本の早朝）
MONTHEND = {"monthend"}
# 🆕 2026-12-24 OBD 追記⑥＝日本の夜から早朝・1日に何度か入ることがある。引けた朝の日誌に書く
NOISE = {"noise"}
# 🆕 2026-12-25 OBD 追記⑦＝休みの日付で入る4つと、ビットコイン。何日か持つことがある＝手じまった日の日誌に書く（MONTHEND と同じ数え方）
HOLIDAY, BTCHIGH = {"usoffjp", "usoffuk", "usoffde", "chinaoff"}, {"btchigh"}
# 🆕 2026-12-25 OBD 追記⑧＝日付の決まった2つ（1〜6日ほど持つ）
UKREST, FOMC = {"ukoffde"}, {"fomcjp"}
# 🆕 2026-12-26 OBD 追記⑨＝金。平日は1日中2時間ごとに見る・4営業日ほど持つ
GOLD2 = {"goldtwo"}
# 🆕 2026-12-26 OBD 追記⑩＝アメリカの市場の最初の5分。夜中に入り早朝に出る＝日付の数え方は NOISE と同じ
OPEN5 = {"openfive"}
HOLDING = MONTHEND | HOLIDAY | BTCHIGH | UKREST | FOMC | GOLD2
_TRY = "過去の値段で費用を引いたあとの平均がプラスだったので、デモ口座で「決めたとおりに動くか」を見ます。たくさんの形の中から見つけたものなので、過去の数字は良く見えすぎているかもしれません。"
_STOP5 = "損切りは入った値段から5％の所に置きます。利食いの線は置きません。数えると、置かないほうが良かったためです。枚数は、いつもいちばん小さい枚数です。"
UKREST_WHY = ["わけ：イギリスが休む日の前後は、ドイツの株が上がりやすかったからです。" + _TRY + "年末年始の休みは入れません。", _STOP5]
FOMC_WHY = ["わけ：アメリカの金利の発表を待つ間は、株が上がりやすいという昔から知られた形です。" + _TRY + "2010年からは小さくなっています。", _STOP5]
GOLD2_WHY = ["わけ：" + _TRY + "勝つのは4回に1回ほどで、少ない大勝ちに頼る形です。偶然の可能性が残ります。", "損切りは、普段の2時間の値動き1回分（0.3％ほど）だけ下に置きます。利食いの線は置きません。枚数は、いつもいちばん小さい枚数です。"]
OPEN5_WHY = ["わけ：" + _TRY + "ほかの株価指数では、はっきりプラスになりませんでした。偶然の可能性が残ります。", "損切りは入った値段から2％の所に置きます。利食いの線は置きません。枚数は、いつもいちばん小さい枚数です。"]
HOLIDAY_WHY = ["わけ：大きな市場が休みの日は、ほかの国の株が上がりやすかったからです。過去の値段で費用を引いたあとの平均がプラスだったので、デモ口座で「決めたとおりに動くか」を見ます。たくさんの形の中から見つけたものなので、過去の数字は良く見えすぎているかもしれません。",
               "損切りは、日経・英国・ドイツが入った値段から5％、香港が10％の所に置きます。利食いの線は置きません。数えると、置かないほうが良かったためです。枚数は、いつもいちばん小さい枚数です。"]
BTCHIGH_WHY = ["わけ：2014年からの値段で、費用を引いたあとの平均がプラスだったので、デモ口座で「決めたとおりに動くか」を見ます。勝つのは10回のうち4回ほどで、少ない大勝ちに頼る形です。2022年からは弱くなっています。",
               "損切りは入った値段から15％の所に置きます。利食いの線は置きません。枚数は、いつもいちばん小さい枚数です。"]
NOISE_WHY = ["わけ：2022年6月からの値段で、費用を引いたあとの平均がプラスだったので、デモ口座で「決めたとおりに動くか」と実際の費用を見るためです。ただし、最近の約2年だけでは偶然の差と区別できません。",
             "損切りは入った値段から2％の所に置きます。枚数は、いつもいちばん小さい枚数です。"]
MONTHEND_WHY = ["わけ：月末から月初は株が上がりやすいという、昔から知られた形です。過去の値段で費用を引いたあとの平均がプラスだったので、デモ口座で「決めたとおりに動くか」を見ます。ただし、最近の約2年の回数では偶然の差と区別できません。",
                "損切りは入った値段から5％の所に置きます。枚数は、いつもいちばん小さい枚数です。12月は年末の休みなので入りません。"]
ADDED_WHY = ["わけ：過去の値段で、費用を引いたあとも平均がプラスだったので、デモ口座で「決めたとおりに動くか」を見るためです。たくさんの形の中から選んだものなので、過去の数字は良く見えすぎているかもしれません。",
             "損切りは3つとも置きます。「大きな窓の逆の晩」と「大きく動いた日の逆の晩」は入った値段から5％の所（めったにない大きな値動きへの備えです）、「火曜から木曜の晩」は1％の所です。枚数はどれも、いつもいちばん小さい枚数です。"]
# 🆕 2026-12-23 オーナー「すべてが観察中なんですから、全部公開してください」＝この日の日誌（と、この日より後に終わる週・月のまとめ）から、
# A〜D と観察中の手法を分けずに1つの合計で書く（題名・画像・帳簿・負けの反省も全部）。12/22 までの日誌は前の形のまま
ALL_FROM = date(2026, 12, 23)
ALL_NOTE = ["■ 書き方を変えました", "きのうまでは、A・B・D だけの帳簿と、ほかの手法を分けて書いていました。どれも同じデモ口座で試している手法なので、今日から全部を1つの合計にします（始めからの分も入れて数え直しました）。", ""]
ALL_TAIL = ["枚数は、A〜D は1回の損が帳簿の約2％までに収まる枚数、ほかの手法はいちばん小さい枚数です。どれも、勝てると確かめたものではありません。",
            "夜をまたぐ手法は、手じまったあとの日誌に書きます（夕方までの判定の分は、次の日誌に書きます）。"]
WATCH_HEAD = "■ ほかに観察中の手法（上の帳簿には入れていません）"
WATCH_LATER = "手じまったあと、次の日の日誌に書きます"      # 持っている途中の取引は出さない
WATCH_NONE = "記録がまだそろっていません"                  # 記録が無い日に「合図なし」と書かない
WATCH_POINTER = "ほかに観察中の手法には取引がありました（下の「ほかに観察中の手法」に書きました）。"
WATCH_URL = "https://marketwatch-jp.com/guide-nikkei-watch.html"   # 広告を出さないと決めたページ（inject_ads.py の除外）
WATCH_TAIL = ["金額は、いちばん小さい枚数（日経225が1円動くと10円、ナスダック100が1ポイント動くと約15円の損益）あたりです。どれも、勝てると確かめたものではありません。",
              "▼ 結果と分析の記録（観察日誌・無料）", WATCH_URL, ""]
# 途中でデモから外した手法（その日から新しく入らない・それまでの取引は消さずに残す）＝2026-12-16 オーナー「デモから外す」
# （PILLAR_PREREG.md「NP1D 追記②」・「NR8D」の追記）。EA の OFF・np1d_check.py・nr8d_check.py・demo_watch.py と同じ日にそろえる
OFF = {"C": date(2026, 12, 17), "weekend": date(2026, 12, 17), "round": date(2026, 12, 17),
       "monday": date(2026, 12, 23), "midweek": date(2026, 12, 23), "movenight": date(2026, 12, 28)}
OFF_WHY = {date(2026, 12, 17): "わけ：実際にかかる費用を入れて過去の値段を数え直すと、費用を引いたあとの平均がほぼ0（わずかにマイナス）になったためです。",
           date(2026, 12, 23): "わけ：手法を選ぶときに見ていなかった2011〜2018年の値段で数えると、費用を引いたあとの平均が、月曜の晩はマイナス、火曜から木曜の晩はほぼ0だったためです。",
           date(2026, 12, 28): "わけ：手法を選ぶときに見ていなかった2012〜2018年の値段で数えると、費用を引いたあとの平均がマイナスだったためです。"}
OFF_TAIL = ["始めてからの成績が良かった・悪かったという理由ではありません。",
            "これまでの取引は消さずに残します。注文を出さずに数える記録は、サイトで続けます。"]
WATCH_EXIT = {"SL": "sl", "TP": "tp", "TIME": "time", "HAND": "manual"}

ACCOUNTS = {
    "demo": {
        "label": "デモ口座",
        "line": "口座：デモ口座（この連載に載せる成績は、すべてデモ口座のものです）",
        "full": "載せている損益はすべてデモ口座（本物のお金を使わない練習用の口座）のものです。本物の口座では、"
                "約定のずれ・スプレッドの広がり・手数料・税金などで結果が変わります。",
        "short": "デモ口座の結果で、本物の口座とは違うことがあります。",
    },
    "real": {
        "label": "本番口座",
        "line": "口座：本番口座（実際のお金で取引しています）",
        "full": "載せている損益は、本番口座（実際のお金）のものです。損益は取引の費用を引いたあとの額で、税金は"
                "含みません。デモ口座の時期の成績とは混ぜずに書きます。",
        "short": "本番口座の結果で、税金は含みません。",
    },
}
ACCOUNT = "demo"


def _full_disclaimer(acc):
    return (
        "■ おことわり\n"
        "この連載は、私自身の検証の記録で、情報の提供だけを目的にしています。投資の助言や勧誘、特定の銘柄や手法の売買の"
        "おすすめではありません。私は金融商品取引業の登録をしていません。業者や口座をすすめるものでもありません。\n"
        + ACCOUNTS[acc]["full"] + "\n"
        "日経225のCFDは、預けたお金（証拠金）より大きな額を動かす取引で、値動きによっては預けたお金を超える損が出る"
        "ことがあります。\n"
        "過去の結果は将来の利益を約束しません。回数が少ないうちの勝率や損益は、偶然の影響を大きく受けます。\n"
        "自動売買のプログラム（EA）・設定・業者名はお教えできません。コメントでの個別のご質問（「今買うべきか」など）"
        "にもお答えできません。\n"
        "数字に誤りを見つけたら、日付を付けて直します。取引をするかどうかは、ご自身で判断してください。本物のお金で"
        "取引するときは、相手の業者が金融庁に登録しているかを必ず確かめてください（金融庁の登録業者一覧："
        "https://www.fsa.go.jp/menkyo/menkyoj/kinyushohin.pdf）。"
    )


def _short_disclaimer(acc):
    return ("※私自身の検証の記録で、投資の助言や、銘柄・手法・業者のおすすめではありません（金融商品取引業の登録は"
            "ありません）。" + ACCOUNTS[acc]["short"] + "CFDは預けたお金を超える損が出ることもある取引です。"
            "EA・設定・業者名・個別のご質問にはお答えできません。")


FULL_DISCLAIMER = _full_disclaimer(ACCOUNT)
SHORT_DISCLAIMER = _short_disclaimer(ACCOUNT)


def set_account(kind="demo", ledger=1_000_000, since=None):
    """口座の種類と帳簿の始まりを決める（本番口座に移ったら kind="real"・入れた額・移った日）"""
    global ACCOUNT, START_LEDGER, LEDGER_SINCE, FULL_DISCLAIMER, SHORT_DISCLAIMER
    if kind not in ACCOUNTS:
        raise ValueError(f"口座の種類は {'/'.join(ACCOUNTS)} のどれかです: {kind}")
    if ledger <= 0:
        raise ValueError("帳簿の始まりの額は0より大きくしてください")
    ACCOUNT, START_LEDGER, LEDGER_SINCE = kind, ledger, since or START_DATE
    FULL_DISCLAIMER, SHORT_DISCLAIMER = _full_disclaimer(kind), _short_disclaimer(kind)


def acc_label():
    return ACCOUNTS[ACCOUNT]["label"]


# ---------------------------------------------------------------- 記録を読む
@dataclass
class Trade:
    open_time: datetime
    close_time: datetime
    method: str
    side: str
    lots: float
    open_price: float
    close_price: float
    profit: float
    exit_reason: str
    risk: float = None
    slip: float = None
    late: bool = False
    version: str = "v1"
    memo: str = ""
    book: date = None                    # 書く日誌の日（夜をまたぐ手法。None＝手じまった日）

    @property
    def day(self):
        return self.book or self.close_time.date()


def _num(s):
    s = (s or "").strip().replace(",", "")
    return float(s) if s else None


def _dt(s):
    return datetime.strptime(s.strip()[:16], "%Y-%m-%d %H:%M")


def parse_trades(rows):
    out = []
    for i, r in enumerate(rows, start=2):
        try:
            m = r["method"].strip().upper()
            if m not in METHODS:
                raise ValueError(f"method は A〜D（{r['method']!r}）")
            side = SIDE_JP.get(r["side"].strip().lower(), SIDE_JP.get(r["side"].strip()))
            if not side:
                raise ValueError(f"side は buy / sell（{r['side']!r}）")
            ex = r["exit_reason"].strip().lower()
            if ex not in EXIT_JP:
                raise ValueError(f"exit_reason は {'/'.join(EXIT_JP)}（{r['exit_reason']!r}）")
            t = Trade(open_time=_dt(r["open_time"]), close_time=_dt(r["close_time"]), method=m, side=side,
                      lots=_num(r.get("lots")) or 0.0, open_price=_num(r.get("open_price")) or 0.0,
                      close_price=_num(r.get("close_price")) or 0.0, profit=_num(r["profit_yen"]),
                      exit_reason=ex, risk=_num(r.get("risk_yen")), slip=_num(r.get("slip_pts")),
                      late=(r.get("late") or "").strip() in ("1", "true", "True", "yes"),
                      version=(r.get("version") or "").strip() or "v1", memo=(r.get("memo") or "").strip())
            if t.profit is None:
                raise ValueError("profit_yen が空")
            if t.close_time < t.open_time:
                raise ValueError("close_time が open_time より前")
        except (KeyError, ValueError) as e:
            raise ValueError(f"trades の {i} 行目: {e}") from None
        out.append(t)
    return sorted(out, key=lambda t: t.close_time)


def load_trades(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return parse_trades(list(csv.DictReader(f)))


def load_skips(path):
    if not path:
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    return [{"date": date.fromisoformat(r["date"].strip()), "method": r["method"].strip().upper(),
             "kind": r["kind"].strip(), "reason": (r.get("reason") or "").strip()} for r in rows]


def load_watch(path):
    """観察中の手法の記録（demo-watch.json と同じ形）。渡されないときは None＝欄を付けない"""
    if not path:
        return None
    with open(path, encoding="utf-8") as f:
        w = json.load(f)
    for t in w["trades"]:
        if t["method"] not in WATCH or t["reason"] not in WATCH_EXIT:
            raise ValueError(f"watch の取引が読めません: {t}")
    return {"trades": w["trades"], "days": w["days"]}


def load_events(path=None):
    """economic-events.json → (指標の一覧, 東証の休みの日の集合)。指標は日本・米国・中国の重要なものだけ"""
    path = path or os.path.join(ROOT, "economic-events.json")
    if not os.path.exists(path):
        return [], set()
    with open(path, encoding="utf-8") as f:
        evs = json.load(f).get("events", [])
    events, holidays = [], set()
    for e in evs:
        try:
            dt = datetime.fromisoformat(e["datetime"])
        except (KeyError, ValueError):
            continue
        if dt.tzinfo is not None:
            dt = dt.astimezone(JST).replace(tzinfo=None)
        if e.get("category") == "market_holiday":
            if e.get("country") == "JP":
                holidays.add(dt.date())
            continue
        if e.get("impact") in ("high", "critical") and e.get("country") in ("JP", "US", "CN"):
            events.append((dt, e.get("name", "").strip()))
    return sorted(events), holidays


# ---------------------------------------------------------------- 数える
def business_days(start, end, holidays):
    d, out = start, []
    while d <= end:
        if d.weekday() < 5 and d not in holidays:
            out.append(d)
        d += timedelta(days=1)
    return out


def equity_by_day(trades, days, start=None):
    """営業日ごとの引けの帳簿（取引のない日は前の日のまま）"""
    out, eq, i = [], START_LEDGER if start is None else start, 0
    ts = sorted(trades, key=lambda t: t.close_time)
    for d in days:
        while i < len(ts) and ts[i].day <= d:
            eq += ts[i].profit
            i += 1
        out.append((d, eq))
    return out


def drawdown(values, start=None):
    """いちばん増えたときからの減り（％・マイナスの数）を値ごとに"""
    peak, out = START_LEDGER if start is None else start, []
    for v in values:
        peak = max(peak, v)
        out.append((v - peak) / peak * 100.0)
    return out


def classify(t):
    """負けを3つに分ける＝(種類, 理由のリスト)。勝ちには使わない"""
    if t.exit_reason == "manual":
        return OUTSIDE, ["手で決済した"]
    why = []
    if t.late:
        why.append("決まった時刻より遅れて入った")
    if t.slip is not None and t.slip > 2 * EXPECTED_SLIP:
        why.append(f"値段のずれが {t.slip:g}点（見込みの {EXPECTED_SLIP:g}点の2倍超）")
    if t.risk and -t.profit > 1.2 * t.risk:
        why.append(f"損が予定の {-t.profit / t.risk * 100:.0f}％まで広がった")
    return (EXEC, why) if why else (RULE, [])


def events_during(t, events):
    """持っている間に出た指標の名前"""
    return [n for dt, n in events if t.open_time <= dt <= t.close_time]


def loss_streak(trades, t):
    """同じ手法で t まで続いた負けの数（t が勝ちなら 0）"""
    n = 0
    for x in sorted((x for x in trades if x.method == t.method and x.close_time <= t.close_time),
                    key=lambda x: x.close_time, reverse=True):
        if x.profit < 0:
            n += 1
        else:
            break
    return n


def candidates_for(t, events):
    """負けから出る改善候補（決めるのは月末）と、すぐ直すこと"""
    cands, fixes = [], []
    kind, why = classify(t)
    if t.late:
        fixes.append(f"手法{t.method}：遅れて入った（故障として直す）")
    if t.slip is not None and t.slip > 2 * EXPECTED_SLIP:
        cands.append(f"手法{t.method}の値段のずれ")
    if t.risk and -t.profit > 1.2 * t.risk:
        cands.append(f"手法{t.method}の損切りの滑り")
    if events_during(t, events):
        cands.append(f"大事な指標の発表を持っている間にある日の扱い（手法{t.method}）")
    if kind == OUTSIDE:
        fixes.append("決まりの外で触った（触らずに済む仕組みを考える）")
    return cands, fixes


def summarize(trades):
    wins = [t for t in trades if t.profit > 0]
    losses = [t for t in trades if t.profit < 0]
    return {"n": len(trades), "w": len(wins), "l": len(losses), "pnl": sum(t.profit for t in trades),
            "win_sum": sum(t.profit for t in wins), "loss_sum": sum(t.profit for t in losses)}


# ---------------------------------------------------------------- 文の部品
def signed(x):
    return ("+" if x > 0 else "−" if x < 0 else "±") + f"{abs(x):,.0f}"


def signed_pct(x, nd=2):
    return ("+" if x > 0 else "−" if x < 0 else "±") + f"{abs(x):.{nd}f}"


def md(d):
    return f"{d.month}/{d.day}（{WEEKDAYS[d.weekday()]}）"


def banned_words(text):
    return [w for w in BANNED if w in text]


def assert_clean(text):
    hit = banned_words(text)
    if hit:
        raise ValueError(f"使わない言葉が入っています: {'・'.join(hit)}")
    return text


def _trade_line(t):
    return (f"{t.side} {t.open_time:%H:%M} → {t.close_time:%H:%M}・{EXIT_JP[t.exit_reason]}　{signed(t.profit)}円")


def _all_on(watch, day):
    """全部の手法を1つの合計で書く日か"""
    return watch is not None and day >= ALL_FROM


def _merge(trades, watch, upto, holidays):
    """A〜D の取引に、観察中の手法の取引を足す（手法の名前＝WATCH の呼び方）"""
    if not _all_on(watch, upto):
        return trades
    out = [Trade(open_time=_dt(t["entry_time"]), close_time=_dt(t["exit_time"]), method=WATCH[t["method"]][0], side="買い" if t["side"] > 0 else "売り", lots=0.0,
                 open_price=t["entry"], close_price=t["exit"], profit=t["yen"], exit_reason=WATCH_EXIT[t["reason"]], book=_watch_day(t, set(holidays))) for t in watch["trades"]]
    return sorted(list(trades) + out, key=lambda t: t.close_time)


def _how(m):
    return METHODS.get(m) or next(h for n, h in WATCH.values() if n == m)


def _short(m):
    """表に出す短い呼び方"""
    return f"{m} {METHODS[m]}" if m in METHODS else m


def _kinds_of(ts):
    """A〜D ＋ ts に出てくる観察中の手法"""
    return list(METHODS) + [n for n, _ in WATCH.values() if any(t.method == n for t in ts)]


def _span(t):
    a, b = t.open_time, t.close_time
    return f"{a:%H:%M} → {b:%H:%M}" if a.date() == b.date() == t.day else f"{a.month}/{a.day} {a:%H:%M} → {b.month}/{b.day} {b:%H:%M}"


def _method_line(m, day_trades, day_skips, d_text=D_FIXED, day=None):
    label = f"{m}（{METHODS[m]}）："
    ts = [t for t in day_trades if t.method == m]
    if ts:
        return label + "／".join(_trade_line(t) for t in ts)
    sk = [s for s in day_skips if s["method"] == m]
    if sk:
        return label + "／".join(f"{s['kind']}（{s['reason']}）" if s["reason"] else s["kind"] for s in sk)
    if _is_off(m, day):
        return label + _off_text(m)
    return label + (d_text if m == "D" else "合図なし")


def _is_off(m, day):
    return day is not None and m in OFF and day >= OFF[m]


def _names(day):
    """その日に動いている A〜D の呼び方と数"""
    on = [m for m in METHODS if not _is_off(m, day)]
    return ("A〜D" if len(on) == len(METHODS) else "・".join(on)), len(on)


def _off_block(first, last, word):
    """first〜last に外した手法があれば、わけと一緒に書く（word＝今日から／今週／今月）"""
    ms = [m for m, d in OFF.items() if first <= d <= last]
    if not ms:
        return []
    L = [f"■ {word}外した手法"]
    for d in sorted({OFF[m] for m in ms}):
        L += [f"・{m}（{METHODS[m]}）" if m in METHODS else f"・{WATCH[m][0]}（{WATCH[m][1]}）" for m in ms if OFF[m] == d] + [OFF_WHY[d]]
    return L + OFF_TAIL + [""]


def _off_text(m):
    return f"{OFF[m].month}/{OFF[m].day} から外しました"


def _watch_on(watch, day):
    return watch is not None and day >= WATCH_FROM


def _watch_day(t, holidays):
    """その取引を書く日誌の日。その日のうちに終わるものは手じまった日・夜をまたぐものは入った日の次の営業日
    （夜のうちに損切りになっても、夕方の日誌はもうできているので次の日に書く。業者が休みで手じまいが後の日になったら、その日）"""
    if t["method"] in EARLY | HOLDING | NOISE | OPEN5:
        d = date.fromisoformat(t["exit_time"][:10]) + timedelta(days=t["exit_time"][11:16] >= "15:45")
        while d.weekday() >= 5 or d in holidays:
            d += timedelta(days=1)
        return d
    if t["method"] not in NIGHT:
        return date.fromisoformat(t["exit_time"][:10])
    d = max(date.fromisoformat(t["entry_time"][:10]) + timedelta(days=1), date.fromisoformat(t["exit_time"][:10]))
    while d.weekday() >= 5 or d in holidays:
        d += timedelta(days=1)
    return d


def _watch_trades(watch, day, holidays, only_today=False):
    ds = [(_watch_day(t, set(holidays)), t) for t in watch["trades"]]
    return [t for d, t in ds if (d == day if only_today else d <= day)]


def _rec_day(t):
    """最初の記録の日。夜から早朝に入る NOISE は、朝になる側の日付"""
    return str((_dt(t["entry_time"]) + timedelta(hours=9)).date()) if t["method"] in NOISE | OPEN5 else t["entry_time"][:10]


def _watch_methods(watch, day):
    """その日の欄に出す手法。あとから足したものは、最初の記録の次の日から"""
    first = {}
    for m, d in [(t["method"], _rec_day(t)) for t in watch["trades"]] + [(d["method"], d["date"]) for d in watch["days"]]:
        first[m] = min(first.get(m, d), d)
    new = {g: min((first[m] for m in g if m in first), default=None) for g in map(frozenset, (ADDED, EARLY, DIVIDEND, MONTHEND, NOISE, HOLIDAY, BTCHIGH, UKREST, FOMC, GOLD2, OPEN5))}
    late = [m for g, n in new.items() if not (n and (day.isoformat() > n or g in (DIVIDEND, MONTHEND, NOISE, HOLIDAY, BTCHIGH, UKREST, FOMC, GOLD2, OPEN5) and day.isoformat() == n)) for m in g]
    return {m: v for m, v in WATCH.items() if m not in late}


def _new_block(watch, first, last, holidays, word):
    """あとから足した手法が初めて欄に出る日が first〜last にあれば、お知らせを書く（word＝今日から／今週から／今月から）"""
    return _new_group(watch, first, last, holidays, word, ADDED, ADDED_WHY) + _new_group(watch, first, last, holidays, word, EARLY, EARLY_WHY) + _new_group(watch, first, last, holidays, word, DIVIDEND, DIVIDEND_WHY, 0) + _new_group(watch, first, last, holidays, word, MONTHEND, MONTHEND_WHY, 0) + _new_group(watch, first, last, holidays, word, NOISE, NOISE_WHY, 0) + _new_group(watch, first, last, holidays, word, HOLIDAY, HOLIDAY_WHY, 0) + _new_group(watch, first, last, holidays, word, BTCHIGH, BTCHIGH_WHY, 0)\
        + _new_group(watch, first, last, holidays, word, UKREST, UKREST_WHY, 0) + _new_group(watch, first, last, holidays, word, FOMC, FOMC_WHY, 0) + _new_group(watch, first, last, holidays, word, GOLD2, GOLD2_WHY, 0) + _new_group(watch, first, last, holidays, word, OPEN5, OPEN5_WHY, 0)


def _new_group(watch, first, last, holidays, word, group, why, wait=1):
    ds = [_rec_day(x) for x in watch["trades"] if x["method"] in group] + [x["date"] for x in watch["days"] if x["method"] in group]
    if not ds:
        return []
    d = date.fromisoformat(min(ds)) + timedelta(days=wait)
    while d.weekday() >= 5 or d in set(holidays):
        d += timedelta(days=1)
    if not first <= d <= last:
        return []
    ms = [m for m in WATCH if m in group]
    return [f"■ {word}載せる手法（{len(ms)}つ足しました）"] + [f"・{WATCH[m][0]}（{WATCH[m][1]}）" for m in ms] + why + [""]


def _watch_status(watch, m, day, holidays):
    """その日に取引がなかった手法の一言。判定の数字は書かない（観察日誌にある）。記録が無ければ「合図なし」と書かない"""
    hol, text = set(holidays), {(d["date"], d["method"]): d["text"] for d in watch["days"]}
    look = day
    if m in ADDED:                                       # 前の晩の判断を見る
        look = day - timedelta(days=1)
        if look.weekday() >= 5 or look in hol or (m == "midweek" and look.weekday() == 0):
            return "合図なし"
    if m in EARLY | NOISE | OPEN5:                                       # その朝の判断。土曜・休みの朝の分は、次の営業日に見る
        while (look.isoformat(), m) not in text and (look - timedelta(days=1)).weekday() >= 5 or (look.isoformat(), m) not in text and look - timedelta(days=1) in hol:
            look -= timedelta(days=1)
    if m in HOLDING:                                     # たまにだけ入る。持っている間は、入った日の印を見る
        return "持っている途中" if any(k == m and v.startswith("持っている途中") and 0 <= (day - date.fromisoformat(d)).days <= (60 if m in BTCHIGH else 12) for (d, k), v in text.items()) else\
            text.get((day.isoformat(), m), "合図なし").replace("合図なし：前の20の平日の最高値を超えなかった", "合図なし").replace("合図なし：新高値の続き（入るのは始まりの日だけ）", "合図なし").replace("合図なし：上向きの流れの中で大きく上げた2時間が無かった", "合図なし")
    if m == "monday":
        mon = day - timedelta(days=1)
        if day.weekday() == 0:
            if (day.isoformat(), m) not in text:
                return WATCH_LATER
        elif day.weekday() == 1 and mon not in hol:
            look = mon                                   # 火曜に取引がない＝月曜の判定を見る
        else:
            return "合図なし"
    rec = text.get((look.isoformat(), m))
    if rec:
        kind, _, why = rec.partition("：")
        return kind if kind == "合図なし" or not why else f"{kind}（{why}）"
    if m in DIVIDEND:
        return "合図なし"                                 # 年に4日ほどだけ。入るはずの日に止まっていたかは obd_check.py が見る
    if m == "weekend" and business_days(day, week_range(day)[1], hol)[-1:] != [day]:
        return "合図なし"                                 # 入るのは週の最後に東証が開く日だけ
    return WATCH_NONE


def _watch_block(watch, day, holidays):
    today = _watch_trades(watch, day, holidays, only_today=True)
    return [WATCH_HEAD] + _watch_lines(watch, day, holidays, today) + _watch_foot(watch, day, holidays)


def _watch_lines(watch, day, holidays, today):
    L = []
    for m, (name, how) in _watch_methods(watch, day).items():
        ts = []
        if _is_off(m, day) and not any(t["method"] == m for t in today):
            continue                                         # 外した手法は、外した日から欄に出さない
        for t in (t for t in today if t["method"] == m):
            a, b = _dt(t["entry_time"]), _dt(t["exit_time"])
            span = f"{a:%H:%M} → {b:%H:%M}" if a.date() == b.date() == day else f"{a.month}/{a.day} {a:%H:%M} → {b.month}/{b.day} {b:%H:%M}"
            ts.append(f"{'買い' if t['side'] > 0 else '売り'} {span}・{EXIT_JP[WATCH_EXIT[t['reason']]]}　{signed(t['yen'])}円")
        st = "" if ts else _watch_status(watch, m, day, holidays)
        if day >= ALL_FROM and m in ADDED and st == "合図なし":
            st = "前の晩は合図なし"                       # きょうの15時の判定は次の日誌（2026-12-23・きょうの分と読めた）
        L.append(("" if day >= ALL_FROM else "・") + f"{name}（{how}）：" + ("／".join(ts) or st))
    return L


def _watch_foot(watch, day, holidays):
    old = [WATCH[m][0] for m in WATCH if _is_off(m, day)]
    return ["始めてから：" + _watch_sum(_watch_trades(watch, day, holidays)) + (f"（外した{'・'.join(old)}の分も入れています）" if old else "")] + WATCH_TAIL


def _watch_sum(ts):
    y = [t["yen"] for t in ts]
    return f"{len(y)}回" + (f"（勝ち{sum(v > 0 for v in y)}・負け{sum(v < 0 for v in y)}）" if y else "") + f"　{signed(sum(y))}円"


def _watch_summary(watch, first, last, holidays, word, today=None):
    """週・月のまとめの欄（word＝今週／今月）。手じまった取引を日誌と同じ日に数える。記録が無い日は、まだ来ていない日を除いて書く"""
    ds = [(_watch_day(t, set(holidays)), t) for t in watch["trades"]]
    span = [(d, t) for d, t in ds if first <= d <= last]
    one = last >= ALL_FROM
    L = ["■ A〜D のほかの手法（上の合計に入っています）" if one else WATCH_HEAD]
    for m, (name, how) in _watch_methods(watch, last).items():
        ts = [t for _, t in span if t["method"] == m]
        if _is_off(m, first) and not ts:
            continue
        L.append(f"・{name}（{how}）：" + (_watch_sum(ts) if ts else "取引なし") + (f"（{_off_text(m)}）" if _is_off(m, last) else ""))
    if not one:
        L.append(f"{word}の合計：{_watch_sum([t for _, t in span])}／始めてから：{_watch_sum([t for d, t in ds if d <= last])}")
    gaps = []
    for d in business_days(max(first, START_DATE), min(last, today or datetime.now(JST).date()), set(holidays)):
        ms = [WATCH[m][0] for m in _watch_methods(watch, d) if not any(x == d and t["method"] == m for x, t in span)
              and not _is_off(m, d) and _watch_status(watch, m, d, holidays) == WATCH_NONE]
        if ms:
            gaps.append(f"{d.month}/{d.day}（{'・'.join(ms)}）")
    return L + (["記録がそろっていない日：" + "、".join(gaps)] if gaps else []) + (ALL_TAIL[:1] + WATCH_TAIL[1:] if one else WATCH_TAIL)


def _loss_block(t, all_trades, events, ledger_before):
    kind, why = classify(t)
    span = _span(t) if t.method in WATCH_NAMES else f"{t.open_time:%H:%M} → {t.close_time:%H:%M}"
    lines = [f"・{t.method}（{_how(t.method)}）{t.side} {span}・"
             f"{EXIT_JP[t.exit_reason]}　{signed(t.profit)}円（帳簿の {signed_pct(t.profit / ledger_before * 100)}％）",
             f"　種類：{kind}" + (f"（{'・'.join(why)}）" if why else "")]
    if t.risk:
        lines.append(f"　予定した損との比べ：予定 {t.risk:,.0f}円 → 実際 {-t.profit:,.0f}円（{-t.profit / t.risk * 100:.0f}％）")
    if t.slip is not None:
        lines.append(f"　入るときの値段のずれ（＋が損）：{t.slip:g}点")
    evs = events_during(t, events)
    if evs:
        lines.append(f"　持っている間の発表：{'、'.join(evs)}")
    st = loss_streak(all_trades, t)
    if st >= 2:
        lines.append(f"　この手法の負けは {st}回続いています")
    if kind == RULE:
        say = (f"決まりどおりに「{EXIT_JP[t.exit_reason]}」で終わった負けです。手法がもともと持っている負けの一部で、"
               "今日直すところはありません。同じ形の負けが続くかを、週と月のまとめで数えます。")
    elif kind == EXEC:
        say = ("負けたこと自体より、動かし方で損が増えたことが問題です。原因を調べ、故障や設定のミスなら今日直し、"
               "相場が荒れていたためなら改善候補として数えます。")
    else:
        say = "決まりの外で手を出した負けです。直すのは手法ではなく、手を出さずに済む仕組みのほうです。"
    if evs:
        say += "指標の発表がある日の負けが重なるかを数え、扱いは月末に考えます。"
    lines.append(f"　ここから言えること：{say}")
    return lines


def _progress(trades, upto):
    done = [t for t in trades if t.day <= upto]
    s = summarize(done)
    month = summarize([t for t in done if (t.day.year, t.day.month) == (upto.year, upto.month)])
    eq = [START_LEDGER + sum(t.profit for t in done[:i + 1]) for i in range(len(done))]
    dd = min(drawdown(eq), default=0.0)
    return [
        "■ ここまで",
        f"今月：{month['n']}回　{signed(month['pnl'])}円／始めてから：{s['n']}回　{signed(s['pnl'])}円",
        f"いちばん減ったとき：{signed_pct(dd, 1)}％（いちばん増えたときから）",
        f"{'A〜D の見直しまで' if any(t.method in WATCH_NAMES for t in done) else '見直しまで'}：あと{max(0, REVIEW_TRADES - sum(t.method in METHODS for t in done))}回（または {REVIEW_DATE}）・最低6か月（{MIN_END}まで）続けます",
    ]


def _kind_lines(losses):
    out = []
    for k in KINDS:
        ks = [t for t in losses if classify(t)[0] == k]
        out.append(f"・{k}：{len(ks)}回　{signed(sum(t.profit for t in ks))}円")
    return out


def _cand_tally(trades, events):
    tally = {}
    for t in trades:
        if t.profit < 0:
            for c in candidates_for(t, events)[0]:
                tally[c] = tally.get(c, 0) + 1
    return tally


# ---------------------------------------------------------------- 日誌・週・月
def daily_text(trades, day, events=(), holidays=(), skips=(), images=None, watch=None):
    days = business_days(START_DATE, day, set(holidays))
    day_no = len(days)
    one = _all_on(watch, day)
    trades = _merge(trades, watch, day, holidays)
    today = [t for t in trades if t.day == day]
    before = START_LEDGER + sum(t.profit for t in trades if t.day < day)
    after = before + sum(t.profit for t in today)
    day_sk = [s for s in skips if s["date"] == day]
    images = images or ["［画像1：今日の結果の表］", "［画像2：始めてからの帳簿の推移］", SCREENSHOT]
    pnl = after - before
    if not today:
        return _quiet_daily_text(trades, day, day_no, before, day_sk, watch, holidays)
    L = [f"【{_amount(pnl, len(today))}】日経225の自動売買 {day_no}日目｜{md(day)}｜{SERIES}", "",
         "■ 今日の結果", ACCOUNTS[ACCOUNT]["line"], f"帳簿：{before:,.0f}円 → {after:,.0f}円（{signed_pct(pnl / before * 100)}％）"]
    L += [_method_line(m, today, day_sk, D_QUIET if one else D_FIXED, day) for m in METHODS if not (one and _is_off(m, day))]
    if one:
        L += _watch_lines(watch, day, holidays, _watch_trades(watch, day, holidays, only_today=True)) + ALL_TAIL
    L += images + [""] + (ALL_NOTE if one and day == ALL_FROM else []) + _off_block(day, day, "今日から")
    losses = [t for t in today if t.profit < 0]
    L.append("■ 負けの反省（この連載でいちばん大事にしている欄です）")
    if losses:
        led = before
        for t in sorted(today, key=lambda x: x.close_time):
            if t.profit < 0:
                L += _loss_block(t, trades, events, led)
            led += t.profit
    else:
        wins = sum(1 for t in today if t.profit > 0)
        L.append(f"今日は負けがありませんでした（勝ち{wins}回）。勝った取引も決まりどおりだったかを、下の点検で確かめています。"
                 if today else "今日は取引がなく、負けもありませんでした。")
    L += [""]
    missed = [s for s in day_sk if s["kind"] == "入れなかった"]
    slips = [t.slip for t in today if t.slip is not None]
    manual = [t for t in today if t.exit_reason == "manual"]
    late = [t for t in today if t.late]
    L += ["■ 今日の点検",
          "・入るはずの手法は全部入れたか：" + (("記録がまだそろっていない手法があります" if one and any(x.endswith(WATCH_NONE) for x in L) else "はい") if not missed else "いいえ（" + "、".join(
              f"{s['method']}：{s['reason']}" for s in missed) + "）"),
          "・決まった時刻に入り、手じまえたか：" + ("はい" if not late else "いいえ（" + "、".join(
              f"{t.method}が遅れて入った" for t in late) + "）"),
          "・入るときの値段のずれ（＋が損）：" + (f"平均 {sum(slips) / len(slips):.1f}点" if slips else "今日は A〜D の取引なし" if one else "今日は記録なし"),
          "・決まりの外で触ったか：" + ("いいえ" if not manual else f"はい（{len(manual)}回・手で決済）"), ""]
    cands, fixes = [], []
    for t in losses:
        c, f = candidates_for(t, events)
        cands += [x for x in c if x not in cands]
        fixes += [x for x in f if x not in fixes]
    L.append("■ 直したこと")
    L += [f"・{x}" for x in fixes] or ["・なし"]
    L += ["", "■ 改善候補（月末まで決まりは変えません）"]
    L += [f"・{x}" for x in cands] or ["・今日は新しい候補なし"]
    L += [""] + _progress(trades, day) + [""]
    if _watch_on(watch, day):
        L += _new_block(watch, day, day, holidays, "今日から") + (WATCH_TAIL[1:] if one else _watch_block(watch, day, holidays))
    L += [SITE_SHORT, "", SHORT_DISCLAIMER]
    return assert_clean("\n".join(L))


def week_range(day):
    mon = day - timedelta(days=day.weekday())
    return mon, mon + timedelta(days=4)


def _quiet_label(watch, day, holidays):
    """A〜D に取引のない日の題名。観察中の手法に取引があった日は「取引なし」と言い切らない"""
    return f"{_names(day)[0]}は取引なし" if _watch_on(watch, day) and _watch_trades(watch, day, holidays, only_today=True) else "取引なし"


def _quiet_daily_text(trades, day, day_no, ledger, day_sk, watch=None, holidays=()):
    """取引のなかった日の短い日誌（2026-12-15 オーナー「短い日誌を毎日出す形で」）。
    画像は見出し画像だけ。合図がなかった理由は --skips（kind＝合図なし・reason＝判定の数字）から出す"""
    missed = [s for s in day_sk if s["kind"] == "入れなかった"]
    on = _watch_on(watch, day)
    other = on and bool(_watch_trades(watch, day, holidays, only_today=True))
    who, n = _names(day)
    one = _all_on(watch, day)
    passed = [s["method"] for s in day_sk if s["kind"] == "見送り"]
    L = [f"【{_quiet_label(watch, day, holidays)}】日経225の自動売買 {day_no}日目｜{md(day)}｜{SERIES}", "",
         "■ 今日の結果", ACCOUNTS[ACCOUNT]["line"], f"帳簿：{ledger:,.0f}円（変わらず）",
         ("今日は" + (f" {who} の" if on else "") + "注文がありませんでした。ただし、入るはずだった手法に入れなかったものがあります（下の点検に書きました）。"
          if missed else
          "今日はどの手法も注文を出しませんでした。" + (f"{'・'.join(passed)} は合図が出ましたが、決まりで見送りました。" if passed else "決まりどおりの「何もしない日」です。") if one else
          f"今日は {who} のどれにも合図がなく、この{n}つは注文を出しませんでした。" if on else
          f"今日は{n}つの手法のどれにも合図がなく、自動売買は注文を出しませんでした。決まりどおりの「何もしない日」です。")
         + (WATCH_POINTER if other else ""),
         "", ("■ 手法ごとの今日" if one else f"■ {n}つの手法の今日") if missed else "■ 取引しなかった理由" if one else "■ 合図がなかった理由"]
    L += [_method_line(m, [], day_sk, D_QUIET, day) for m in METHODS if not (one and _is_off(m, day))]
    if one:
        L += _watch_lines(watch, day, holidays, []) + ALL_TAIL
    L += [""] + _off_block(day, day, "今日から") + ["■ 今日の点検"]
    if day_sk:
        L.append("・自動売買は動いていたか：はい（その日の判定の記録あり）")
    L.append("・入るはずなのに入れなかった手法：" + ("なし" if not missed else "、".join(
        f"{s['method']}（{s['reason'] or '理由は調べています'}）" for s in missed)))
    L.append("・決まりの外で触ったか：いいえ")
    if missed:
        L += ["", "■ 直したこと", f"・{TODO_FIX}"]
    L += [""] + _progress(trades, day) + [""]
    if _watch_on(watch, day):
        L += _new_block(watch, day, day, holidays, "今日から") + (WATCH_TAIL[1:] if one else _watch_block(watch, day, holidays))
    L += [SITE_SHORT, "", SHORT_DISCLAIMER]
    return assert_clean("\n".join(L))


def weekly_text(trades, day, events=(), holidays=(), skips=(), images=None, watch=None, today=None):
    mon, fri = week_range(day)
    trades = _merge(trades, watch, fri, holidays)
    wk = [t for t in trades if mon <= t.day <= fri]
    before = START_LEDGER + sum(t.profit for t in trades if t.day < mon)
    after = before + sum(t.profit for t in wk)
    s = summarize(wk)
    week_no = _week_no(mon)
    bdays = business_days(mon, fri, set(holidays))
    no_signal = sum(1 for d in bdays if not any(t.day == d and t.method != "D" for t in wk))
    images = images or ["［画像1：手法ごとの表］", "［画像2：日ごとの損益］", "［画像3：始めてからの帳簿の推移］", SCREENSHOT]
    L = [f"【今週 {_amount(s['pnl'], s['n'])}】日経225の自動売買 第{week_no}週のまとめ（{mon.month}/{mon.day}〜{fri.month}/{fri.day}）｜{SERIES}", "",
         "■ 今週の結果", ACCOUNTS[ACCOUNT]["line"], f"帳簿：{before:,.0f}円 → {after:,.0f}円（{signed_pct(s['pnl'] / before * 100)}％）",
         f"取引 {s['n']}回（勝ち{s['w']}・負け{s['l']}）・合図のなかった日 {no_signal}日",
         "日ごとの損益：" + "　".join(f"{WEEKDAYS[d.weekday()]} {signed(sum(t.profit for t in wk if t.day == d))}" for d in bdays) + "（円）"]
    L += images + [""] + _off_block(mon, fri, "今週")
    losses = [t for t in wk if t.profit < 0]
    L.append("■ 今週の負けの分析（この連載でいちばん大事にしている欄です）")
    if losses:
        L.append(f"負け {len(losses)}回・合計 {signed(s['loss_sum'])}円（勝ちの合計 {signed(s['win_sum'])}円）")
        L += _kind_lines(losses)
        worst = min(losses, key=lambda t: t.profit)
        L.append(f"いちばん大きな負け：{md(worst.day)} 手法{worst.method} {signed(worst.profit)}円（{classify(worst)[0]}）")
        ev_l = [t for t in losses if events_during(t, events)]
        L.append(f"指標の発表を持っている間の負け：{len(ev_l)}回")
        L.append("［画像4：負けの内訳（手法ごと・種類ごと）］")
        n_exec = sum(1 for t in losses if classify(t)[0] == EXEC)
        n_out = sum(1 for t in losses if classify(t)[0] == OUTSIDE)
        if n_exec or n_out:
            say = []
            if n_exec:
                say.append(f"動かし方で損が増えた負けが {n_exec}回ありました。故障なら直し、相場の荒さなら候補として数え続けます")
            if n_out:
                say.append(f"決まりの外で手を出した負けが {n_out}回ありました。手を出さずに済む形を考えます")
            L.append("今週の負けから言えること：" + "。".join(say) + "。")
        else:
            L.append("今週の負けから言えること：負けはすべて決まりどおりでした。動かし方の問題はなく、"
                     "手法が持つ負けとして数え続けます。")
    else:
        L.append("今週は負けがありませんでした。勝ちが決まりどおりだったかを下の点検で確かめています。")
    wk_sk = [x for x in skips if mon <= x["date"] <= fri and x["kind"] == "入れなかった"]
    slips = [t.slip for t in wk if t.slip is not None]
    L += ["", "■ 今週の点検",
          f"・入れなかった回：{len(wk_sk)}回" + (f"（{'、'.join(x['method'] + '：' + x['reason'] for x in wk_sk)}）" if wk_sk else ""),
          "・入るときの値段のずれの平均（＋が損）：" + (f"{sum(slips) / len(slips):.1f}点" if slips else "記録なし"),
          f"・決まりの外で触った回：{sum(1 for t in wk if t.exit_reason == 'manual')}回", "",
          "■ 改善候補の整理（変えるかどうかは月末に決めます）"]
    tw, ta = _cand_tally(wk, events), _cand_tally([t for t in trades if t.day <= fri], events)
    L += [f"・{c}：今週{tw.get(c, 0)}回（始めてから{n}回）" for c, n in sorted(ta.items(), key=lambda x: -x[1]) if tw.get(c)] \
        or ["・今週は新しい候補なし"]
    nmon = mon + timedelta(days=7)
    nfri = nmon + timedelta(days=4)
    nev = [(dt, n) for dt, n in events if nmon <= dt.date() <= nfri][:6]
    nhol = [d for d in sorted(holidays) if nmon <= d <= nfri]
    L += ["", "■ 来週の予定（大事な指標の発表と休みの日）"]
    L += [f"・{md(dt.date())}{dt:%H:%M} {n}" for dt, n in nev] or ["・大事な発表なし"]
    L += [f"・{md(d)} 東証の休み" for d in nhol]
    L.append("（これからの売買の予定は書きません）")
    L += [""] + _progress(trades, fri) + [""]
    if _watch_on(watch, fri):
        L += _new_block(watch, mon, fri, holidays, "今週から") + _watch_summary(watch, mon, fri, holidays, "今週", today)
    L += [SITE_FULL, "", FULL_DISCLAIMER]
    return assert_clean("\n".join(L))


def monthly_text(trades, year, month, events=(), holidays=(), skips=(), images=None, watch=None, today=None):
    first = date(year, month, 1)
    last = (date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1))
    trades = _merge(trades, watch, last, holidays)
    mt = [t for t in trades if first <= t.day <= last]
    before = START_LEDGER + sum(t.profit for t in trades if t.day < first)
    s = summarize(mt)
    after = before + s["pnl"]
    images = images or ["［画像1：手法ごとの表］", "［画像2：帳簿の推移と、いちばん増えたときからの減り］", SCREENSHOT]
    eq = [START_LEDGER + sum(t.profit for t in trades if t.close_time <= x.close_time) for x in trades if x.day <= last]
    dd = min(drawdown(eq), default=0.0)
    L = [f"【{month}月 {_amount(s['pnl'], s['n'])}】日経225の自動売買 {year}年{month}月のまとめ（{signed_pct(s['pnl'] / before * 100, 1)}％）｜{SERIES}", "",
         "■ 今月の収支", ACCOUNTS[ACCOUNT]["line"], f"帳簿：月初 {before:,.0f}円 → 月末 {after:,.0f}円（{signed_pct(s['pnl'] / before * 100, 1)}％）",
         f"取引 {s['n']}回・勝ち {s['w']}回（勝率 {s['w'] / s['n'] * 100 if s['n'] else 0:.0f}％）・1回の平均 "
         f"{signed(s['pnl'] / s['n'] if s['n'] else 0)}円",
         "※回数が少ないうちの勝率は偶然で大きく動き、手法の実力を示すものではありません"]
    if mt:
        L.append(f"いちばん大きな勝ち {signed(max(t.profit for t in mt))}円／いちばん大きな負け {signed(min(t.profit for t in mt))}円")
    L.append(f"いちばん減ったとき：{signed_pct(dd, 1)}％（いちばん増えたときから）")
    L += images + [""] + _off_block(first, last, "今月")
    losses = [t for t in mt if t.profit < 0]
    L.append("■ 今月の負けの分析（この連載でいちばん大事にしている欄です）")
    if losses:
        L.append(f"負け {len(losses)}回・合計 {signed(s['loss_sum'])}円（勝ちの合計 {signed(s['win_sum'])}円）")
        L.append("種類ごと：")
        L += _kind_lines(losses)
        L.append("手法ごとの負け：" + "／".join(
            f"{m} {sum(1 for t in losses if t.method == m)}回 {signed(sum(t.profit for t in losses if t.method == m))}円"
            for m in _kinds_of(losses)))
        L.append("終わり方ごとの負け：" + "／".join(
            f"{EXIT_JP[e]} {sum(1 for t in losses if t.exit_reason == e)}回" for e in EXIT_JP
            if any(t.exit_reason == e for t in losses)))
        ev = [t for t in mt if events_during(t, events)]
        no = [t for t in mt if not events_during(t, events)]
        avg = lambda ts: signed(sum(t.profit for t in ts) / len(ts)) + "円" if ts else "—"  # noqa: E731
        L.append(f"指標の発表を持っている間の取引：{len(ev)}回・平均 {avg(ev)}／それ以外：{len(no)}回・平均 {avg(no)}")
        streaks = [(loss_streak(trades, t), t.method) for t in losses]
        st, sm = max(streaks)
        if st >= 2:
            L.append(f"いちばん長い連敗：手法{sm}の {st}回")
        L.append("［画像3：負けの内訳（手法ごと・種類ごと）］")
    else:
        L.append("今月は負けがありませんでした。")
    tally = _cand_tally(mt, events)
    L += ["", "■ 改善候補をどうするか",
          "決め方：取引が30回に届くまでは、成績だけを理由に決まりを変えません。変えるのは、決まりのあいまいさや"
          "実行の負けが見つかったときと、同じ候補が何度もあてはまったときです。変えるときは研究の記録に日付つきで"
          "先に書き、来月から新しい版として数え直します（前の版の成績も消さずに残します）。"]
    L += [f"・{c}：今月{n}回 → ［変える／まだ変えない／取り下げる］（理由：［…］）"
          for c, n in sorted(tally.items(), key=lambda x: -x[1])] or ["・今月の候補なし"]
    L += ["", "■ 来月の決まり", "［変えない］または［版2：何をどう変えるか。来月1日から版2として数え直します］"]
    vers = sorted({t.version for t in trades if t.day <= last})
    if len(vers) > 1:
        L += ["", "■ 版ごとの成績（始めてから）"]
        for v in vers:
            vs = summarize([t for t in trades if t.version == v and t.day <= last])
            L.append(f"・{v}：{vs['n']}回・勝ち{vs['w']}回・{signed(vs['pnl'])}円")
    L += [""] + _progress(trades, last) + [""]
    if _watch_on(watch, last):
        L += _new_block(watch, first, last, holidays, "今月から") + _watch_summary(watch, first, last, holidays, "今月", today)
    L += [SITE_FULL, "", FULL_DISCLAIMER]
    return assert_clean("\n".join(L))


# ---------------------------------------------------------------- 画像（表・グラフ）
# スマホの note で読める大きさ（2026-12-14 オーナー「字が見えづらい…もう少し太く大きく」）：
# 横 6.4インチ×200dpi＝1280px。スマホでは横 約360px に縮む（約0.28倍）ので、本文の字は 15pt 前後
# （約42px→約12px）、いちばん小さい字でも 12pt（約9px）を下限にする。表は列を横に並べず、
# 「名前と額を1行・その下に小さく中身」の並び（スマホの幅でも字を大きくできる）。
INK, INK2, GRID, AXIS, SURF = "#191919", "#555555", "#e3e3e3", "#b8b8b8", "#ffffff"
UP, DOWN = "#257de0", "#ec4647"          # 青＝プラス・赤＝マイナス（赤字の赤）
JP_FONTS = ("Yu Gothic", "Meiryo", "BIZ UDGothic", "Noto Sans CJK JP", "Noto Sans JP", "IPAPGothic", "IPAGothic",
            "Hiragino Sans")
FONT_DIR_ENV = "NOTE_FONT_DIR"           # 太字のある日本語の字体（.otf/.ttf）を置いたフォルダ。あれば先に使う
FIG_W, DPI, PAD = 6.4, 200, 0.32         # 図の横（インチ）・解像度・左右の余白（インチ）
FS = {"title": 21, "hero": 16, "sub": 12.5, "row": 15.5, "rowsub": 12.5, "value": 16.5, "tick": 12.5, "foot": 11}
NICE_STEPS = [1, 2, 2.5, 5, 10]          # 目もりの刻み（0.6 や 1.5 のような読みにくい刻みにしない）
_ADDED = set()


def _mpl():
    import logging
    import matplotlib
    matplotlib.use("Agg")
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    extra = []
    d = os.environ.get(FONT_DIR_ENV)
    if d and os.path.isdir(d):
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name)
            if not name.lower().endswith((".otf", ".ttf", ".ttc")):
                continue
            try:
                if p not in _ADDED:
                    font_manager.fontManager.addfont(p)
                    _ADDED.add(p)
                extra.append(font_manager.FontProperties(fname=p).get_name())
            except Exception:  # noqa: BLE001  読めない字体は飛ばす
                continue
    have = {f.name for f in font_manager.fontManager.ttflist}
    fam = list(dict.fromkeys(extra + [f for f in JP_FONTS if f in have]))
    plt.rcParams.update({"font.family": fam + ["sans-serif"] if fam else ["sans-serif"], "axes.unicode_minus": False,
                         "figure.facecolor": SURF, "axes.facecolor": SURF, "text.color": INK,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
    return plt


def _lh(size, k=1.5):
    """字の大きさ（pt）→ 1行の高さ（インチ）"""
    return FS[size] / 72 * k


def _head_h(lines):
    return 0.30 + _lh("title", 1.45) + sum(_lh(s) for _, s, _ in lines) + 0.10


def _frame(plt, title, lines, sample, h):
    """図の枠＝上に題と説明の行（lines＝[(文, 字の大きさの名前, 太字か)]）・右下に連載名。
    中身を置ける上の端（インチ・下から）を返す"""
    fig = plt.figure(figsize=(FIG_W, h), dpi=DPI)
    tr = fig.dpi_scale_trans
    y = h - 0.30
    fig.text(PAD, y, title, fontsize=FS["title"], fontweight="bold", color=INK, va="top", transform=tr)
    y -= _lh("title", 1.45)
    for text, size, bold in lines:
        fig.text(PAD, y, text, fontsize=FS[size], fontweight="bold" if bold else "normal",
                 color=INK if bold else INK2, va="top", transform=tr)
        y -= _lh(size)
    fig.text(FIG_W - PAD, 0.12, f"{SERIES}・{acc_label()}", fontsize=FS["foot"], color=INK2, ha="right",
             va="bottom", transform=tr)
    if sample:
        fig.text(0.5, 0.5, "見本（架空の数字）", fontsize=40, color="#bbbbbb", alpha=0.35, ha="center",
                 va="center", rotation=18, fontweight="bold", zorder=100)
    return fig, y - 0.10


def _style(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(length=0, labelsize=FS["tick"])
    ax.grid(axis="y", color=GRID, linewidth=1.2)
    ax.set_axisbelow(True)


def _axes(fig, h, bottom, top, left=0.95, right=PAD):
    """インチで決めた場所にグラフの枠を置く"""
    return fig.add_axes([left / FIG_W, bottom / h, (FIG_W - left - right) / FIG_W, (top - bottom) / h])


def _lrow(label, value, sub="", muted=False, total=False):
    """表の1行＝名前・額（右寄せ）・下に小さく中身。muted＝額の代わりに「合図なし」など（灰色）"""
    return {"label": label, "value": value, "sub": sub, "muted": muted, "total": total}


def list_png(path, title, sub, rows, sample=False):
    """表を「名前と額を1行・その下に小さく中身」の並びで描く（スマホの幅でも字を大きくできる）"""
    from matplotlib.lines import Line2D
    plt = _mpl()
    ROW, SUB, GAP = 0.36, 0.30, 0.20
    heights = [ROW + (SUB if r["sub"] else 0) + GAP for r in rows]
    lines = [(sub, "sub", False)]
    h = _head_h(lines) + 0.10 + sum(heights) + 0.45
    fig, top = _frame(plt, title, lines, sample, h)
    tr = fig.dpi_scale_trans
    x0, x1 = PAD, FIG_W - PAD
    y = top - 0.10
    for i, (r, hh) in enumerate(zip(rows, heights)):
        if i == 0 or r["total"]:
            fig.add_artist(Line2D([x0, x1], [y, y], transform=tr, color=INK2 if r["total"] else AXIS,
                                  linewidth=2.0 if r["total"] else 1.2))
        else:
            fig.add_artist(Line2D([x0, x1], [y, y], transform=tr, color=GRID, linewidth=1.2))
        yc = y - GAP / 2 - ROW / 2
        fig.text(x0, yc, r["label"], fontsize=FS["row"], fontweight="bold", color=INK, va="center", transform=tr)
        fig.text(x1, yc, r["value"], fontsize=FS["rowsub"] if r["muted"] else FS["value"],
                 fontweight="normal" if r["muted"] else "bold", color=INK2 if r["muted"] else INK,
                 ha="right", va="center", transform=tr)
        if r["sub"]:
            fig.text(x0 + 0.03, yc - ROW / 2 - SUB / 2 + 0.03, r["sub"], fontsize=FS["rowsub"], color=INK2,
                     va="center", transform=tr)
        y -= hh
    fig.add_artist(Line2D([x0, x1], [y, y], transform=tr, color=AXIS, linewidth=1.2))
    fig.savefig(path, facecolor=SURF)
    plt.close(fig)
    return path


def _man(v):
    return f"{v:,.1f}万" if abs(v - round(v)) > 1e-9 else f"{v:,.0f}万"


def equity_png(path, series, sample=False, with_dd=False):
    import math
    from matplotlib.ticker import FuncFormatter, MaxNLocator
    plt = _mpl()
    days = [d for d, _ in series]
    labels = ["始め"] + [f"{d.month}/{d.day}" for d in days]      # 始めの点＝最初の日の取引の前の帳簿
    vals = [START_LEDGER / 10000] + [v / 10000 for _, v in series]
    last = series[-1][1]
    gain = last - START_LEDGER
    lines = [(f"いま {last:,.0f}円（始めから {signed(gain)}円・{signed_pct(gain / START_LEDGER * 100)}％）", "hero", True),
             (f"{START_LEDGER / 10000:,.0f}万円から始めた帳簿（{acc_label()}）・{days[0].month}/{days[0].day}〜{days[-1].month}/{days[-1].day}",
              "sub", False)]
    h = (6.0 if with_dd else 4.8)
    fig, top = _frame(plt, "始めてからの帳簿の推移", lines, sample, h)
    base = 0.72
    dd_h = 1.35 if with_dd else 0.0
    ax = _axes(fig, h, base + (dd_h + 0.55 if with_dd else 0.0), top - 0.15)
    x = list(range(len(vals)))
    ax.axhline(START_LEDGER / 10000, color=AXIS, linewidth=1.4)
    ax.plot(x, vals, color=UP, linewidth=3.2, solid_joinstyle="round", solid_capstyle="round")
    ax.plot([x[-1]], [vals[-1]], "o", color=UP, markersize=10, markeredgecolor=SURF, markeredgewidth=2.5)
    ax.annotate(f"{vals[-1]:.1f}万円", (x[-1], vals[-1]), xytext=(9, 0), textcoords="offset points",
                va="center", fontsize=FS["value"], fontweight="bold", color=INK)
    lo, hi = min(vals), max(vals)                                  # vals は始めの点を含む（本番口座の額でも合う）
    pad = max(0.5, (hi - lo) * 0.18)
    ax.set_ylim(lo - pad, hi + pad)
    ax.set_xlim(-0.5, len(x) - 0.5 + max(1.0, len(x) * 0.40))
    _style(ax)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=NICE_STEPS))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: _man(v)))
    step = max(1, math.ceil(len(labels) / 6))
    ticks = list(range(0, len(labels), step))
    ax.set_xticks(ticks)
    ax.set_xticklabels([labels[i] for i in ticks])
    if with_dd:
        dd = drawdown([v * 10000 for v in vals])
        ax2 = _axes(fig, h, base, base + dd_h)
        ax2.fill_between(x, dd, 0, color=DOWN, alpha=0.18, linewidth=0)
        ax2.plot(x, dd, color=DOWN, linewidth=3.0)
        _style(ax2)
        ax2.set_xlim(ax.get_xlim())
        ax2.set_ylim(min(dd + [-1]) * 1.3, 0.4)
        ax2.yaxis.set_major_locator(MaxNLocator(nbins=3, steps=NICE_STEPS))
        ax2.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}％".replace("-", "−")))
        ax2.text(0.0, 1.06, "いちばん増えたときからの減り", transform=ax2.transAxes, fontsize=FS["sub"], color=INK2)
        ax2.set_xticks(ticks)
        ax2.set_xticklabels([labels[i] for i in ticks])
        ax.tick_params(labelbottom=False)
    fig.savefig(path, facecolor=SURF)
    plt.close(fig)
    return path


def daily_bars_png(path, labels, values, sample=False):
    from matplotlib.ticker import FuncFormatter, MaxNLocator
    plt = _mpl()
    lines = [("青はプラス、赤はマイナス（円）", "sub", False)]
    h = 4.6
    fig, top = _frame(plt, "日ごとの損益", lines, sample, h)
    ax = _axes(fig, h, 0.72, top - 0.15, left=1.05)
    x = list(range(len(values)))
    ax.bar(x, values, width=0.55, color=[UP if v >= 0 else DOWN for v in values])
    ax.axhline(0, color=AXIS, linewidth=1.4)
    span = max([abs(v) for v in values] + [1])
    for i, v in enumerate(values):
        ax.text(i, v + (span * 0.05 if v >= 0 else -span * 0.05), signed(v), ha="center",
                va="bottom" if v >= 0 else "top", fontsize=FS["rowsub"], fontweight="bold", color=INK)
    ax.set_ylim(-span * 1.4, span * 1.4)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    _style(ax)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4, steps=NICE_STEPS))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}".replace("-", "−")))
    fig.savefig(path, facecolor=SURF)
    plt.close(fig)
    return path


def losses_png(path, losses, sample=False):
    plt = _mpl()
    groups = [
        ("手法ごと", [f"{m}" for m in _kinds_of(losses)], [[t for t in losses if t.method == m] for m in _kinds_of(losses)]),
        ("負けの種類ごと", [k.replace("の負け", "") for k in KINDS], [[t for t in losses if classify(t)[0] == k] for k in KINDS]),
    ]
    lines = [(f"負け {len(losses)}回・合計 {signed(sum(t.profit for t in losses))}円", "sub", False)]
    BAR = 0.42
    blocks = [0.45 + BAR * len(gs) for _, _, gs in groups]
    h = _head_h(lines) + 0.15 + sum(blocks) + 0.30 * (len(groups) - 1) + 0.50
    fig, top = _frame(plt, "負けの内訳", lines, sample, h)
    big = max([abs(sum(t.profit for t in g)) for _, _, gs in groups for g in gs] + [1])
    y_top = top - 0.10
    for (head, names, gs), bh in zip(groups, blocks):
        ax = _axes(fig, h, y_top - bh, y_top - 0.45, left=2.05)
        fig.text(PAD, y_top - 0.05, head, fontsize=FS["sub"], color=INK2, va="top", transform=fig.dpi_scale_trans)
        y = list(range(len(gs)))[::-1]
        vals = [abs(sum(t.profit for t in g)) for g in gs]
        ax.barh(y, vals, height=0.58, color=DOWN)
        for yi, v, g in zip(y, vals, gs):
            ax.text(v + big * 0.03, yi, f"−{v:,.0f}円（{len(g)}回）" if g else "なし", va="center",
                    fontsize=FS["rowsub"], fontweight="bold" if g else "normal", color=INK if g else INK2)
        ax.set_yticks(y)
        ax.set_yticklabels(names, fontsize=FS["tick"])
        ax.set_xlim(0, big * 1.9)
        ax.set_ylim(-0.6, len(gs) - 0.4)
        ax.set_xticks([])
        for s in ("top", "right", "bottom"):
            ax.spines[s].set_visible(False)
        ax.spines["left"].set_color(AXIS)
        ax.tick_params(length=0)
        y_top -= bh + 0.30
    fig.savefig(path, facecolor=SURF)
    plt.close(fig)
    return path


# ---------------------------------------------------------------- 見出し画像（note の一覧に出る画像）
# 2026-12-14 オーナー「トップの画像がちょっと見づらい」＝note の一覧では見出し画像が横 約250px に縮む。
# 小さな字を並べず、その日の損益を大きな数字で1つだけ見せる。1280×670（note のすすめる大きさ）で、
# 上下が切られる表示（1280×454）でも、見出しと大きな数字は欠けないよう、上下の中ほど（y 108〜562px）に収める。
EYE_W, EYE_H, EYE_BG, EYE_INK2, EYE_FLAT = 1280, 670, "#15202d", "#c5d0dc", "#5b6879"


def eyecatch_png(path, kicker, headline, big, tone, sub, sample=False, tail=""):
    """kicker＝左上の札（何日目など）・headline＝大きな見出し（日経225の自動売買）・tail＝いちばん下の行の頭（今日の損益など）・
    big＝大きな数字（損益）・tone＝up/down/flat。2026-12-14 オーナー「自動売買の文字ももう少し大きく」"""
    from matplotlib.patches import FancyBboxPatch
    plt = _mpl()
    fig = plt.figure(figsize=(EYE_W / DPI, EYE_H / DPI), dpi=DPI)
    fig.patch.set_facecolor(EYE_BG)
    px = fig.dpi_scale_trans + __import__("matplotlib").transforms.Affine2D().scale(1 / DPI)   # 位置は px（左下から）
    pt = 72 / DPI                                                                            # px → pt
    rnd = fig.canvas.get_renderer()

    def text(x, y_top, s, size_px, color, weight="bold", va="top", room=None):
        t = fig.text(x, EYE_H - y_top, s, fontsize=size_px * pt, color=color, fontweight=weight, va=va,
                     transform=px)
        room = room or EYE_W - x - X
        w = t.get_window_extent(rnd).width
        if w > room:                                   # はみ出すときは字を小さくして収める
            t.set_fontsize(size_px * pt * room / w * 0.98)
        return t

    # 2026-12-24 オーナー「文字が小さくて見づらい」＝一覧では 約1/5 に縮む。字は 60px より小さく作らない（一覧で 11px）・行は4つまで
    X = 60
    text(X, 100, kicker, 62, EYE_INK2, va="baseline")
    text(X, 226, headline, 124, "#ffffff", va="baseline", weight="heavy")
    color = {"up": UP, "down": DOWN}.get(tone, EYE_FLAT)
    top, tall = 262, 284
    b = text(X + 40, top, big, 226, "#ffffff", weight="heavy", room=EYE_W - 2 * X - 80)
    size = b.get_fontsize() / pt
    bb = b.get_window_extent(rnd)
    fig.add_artist(FancyBboxPatch((X, EYE_H - top - tall), min(bb.width + 80, EYE_W - 2 * X), tall,
                                  boxstyle="round,pad=0,rounding_size=26", facecolor=color, edgecolor="none",
                                  transform=px, zorder=0))
    # 数字は四角の真ん中＝字の実際の高さを測って置く（余白の取り方は字体で違う）。コンマのしっぽは数えない
    from matplotlib.textpath import TextPath
    ink = TextPath((0, 0), big.replace(",", ""), size=size, prop=b.get_fontproperties()).get_extents()
    b.set_va("baseline")
    b.set_y(EYE_H - top - tall / 2 - (ink.y0 + ink.y1) / 2)
    text(X, 624, f"{tail}｜{sub}" if tail else sub, 62, "#ffffff", va="baseline")
    if sample:
        fig.text(0.5, 0.5, "見本（架空の数字）", fontsize=40, color="#ffffff", alpha=0.25, ha="center",
                 va="center", rotation=12, fontweight="bold", zorder=100)
    fig.savefig(path, facecolor=EYE_BG)
    plt.close(fig)
    return path


def _tone(pnl, n):
    return "flat" if n == 0 or pnl == 0 else ("up" if pnl > 0 else "down")


def _eye_sub(sm, trades, upto):
    after = START_LEDGER + sum(t.profit for t in trades if t.day <= upto)
    if not sm["n"]:                      # 大きい字が「取引なし」なので、下の行で繰り返さない
        return f"帳簿 {after:,.0f}円（変わらず）"
    return f"{sm['w']}勝{sm['l']}敗｜帳簿 {after:,.0f}円"


def _week_no(mon):
    return (mon - (START_DATE - timedelta(days=START_DATE.weekday()))).days // 7 + 1


def _amount(pnl, n):
    """題名と見出し画像の頭に出す額。取引のない日は「取引なし」"""
    return f"{signed(pnl)}円" if n else "取引なし"


def _method_rows(ts):
    rows = []
    for m in _kinds_of(ts):
        s = summarize([t for t in ts if t.method == m])
        if s["n"]:
            rows.append(_lrow(_short(m), f"{signed(s['pnl'])}円",
                              f"{s['n']}回（勝ち{s['w']}・負け{s['l']}）・負けの合計 {signed(s['loss_sum'])}円"))
        else:
            rows.append(_lrow(_short(m), "取引なし", muted=True))
    tot = summarize(ts)
    rows.append(_lrow(f"合計（{tot['n']}回）", f"{signed(tot['pnl'])}円",
                      f"勝ち{tot['w']}・負け{tot['l']}・負けの合計 {signed(tot['loss_sum'])}円", total=True))
    return rows


def build(kind, trades, day, out, events=(), holidays=(), skips=(), sample=False, watch=None):
    """文と画像を書き出して、書いたファイルのリストを返す"""
    os.makedirs(out, exist_ok=True)
    stem = {"daily": f"daily-{day}", "weekly": f"weekly-{week_range(day)[1]}", "monthly": f"monthly-{day:%Y-%m}"}[kind]
    files = []
    try:
        _mpl()
        can_draw = True
    except ImportError:
        can_draw = False
        print("matplotlib がないので画像は作りません（pip install matplotlib）", file=sys.stderr)
    if kind == "daily":
        text = daily_text(trades, day, events, holidays, skips, watch=watch)
        trades = _merge(trades, watch, day, holidays)
        if can_draw and any(t.day == day for t in trades):
            rows = _daily_rows([t for t in trades if t.day == day], [s for s in skips if s["date"] == day], day, _all_on(watch, day))
            files.append(list_png(os.path.join(out, f"{stem}-1-table.png"), f"今日の結果｜{md(day)}",
                                  f"日経225・{acc_label()}・損益は費用込み", rows, sample))
            ser = equity_by_day(trades, business_days(LEDGER_SINCE, day, set(holidays)))
            files.append(equity_png(os.path.join(out, f"{stem}-2-equity.png"), ser, sample))
        if can_draw:                                    # 見出し画像は取引のない日も作る（灰色の「取引なし」）
            sm = summarize([t for t in trades if t.day == day])
            files.insert(0, eyecatch_png(os.path.join(out, f"{stem}-0-eyecatch.png"),
                                         f"{len(business_days(START_DATE, day, set(holidays)))}日目｜{md(day)}｜{acc_label()}",
                                         "日経225の自動売買", _amount(sm["pnl"], sm["n"]) if sm["n"] else _quiet_label(watch, day, holidays),
                                         _tone(sm["pnl"], sm["n"]), _eye_sub(sm, trades, day), sample, tail="今日の損益"))
    elif kind == "weekly":
        text = weekly_text(trades, day, events, holidays, skips, watch=watch)
        if can_draw:
            mon, fri = week_range(day)
            trades = _merge(trades, watch, fri, holidays)
            wk = [t for t in trades if mon <= t.day <= fri]
            files.append(list_png(os.path.join(out, f"{stem}-1-table.png"), f"手法ごとの結果｜{mon.month}/{mon.day}〜{fri.month}/{fri.day}",
                                  f"日経225・{acc_label()}・損益は費用込み", _method_rows(wk), sample))
            bd = business_days(mon, fri, set(holidays))
            files.append(daily_bars_png(os.path.join(out, f"{stem}-2-days.png"), [f"{WEEKDAYS[d.weekday()]} {d.month}/{d.day}" for d in bd],
                                        [sum(t.profit for t in wk if t.day == d) for d in bd], sample))
            ser = equity_by_day(trades, business_days(LEDGER_SINCE, fri, set(holidays)))
            files.append(equity_png(os.path.join(out, f"{stem}-3-equity.png"), ser, sample))
            ls = [t for t in wk if t.profit < 0]
            if ls:
                files.append(losses_png(os.path.join(out, f"{stem}-4-losses.png"), ls, sample))
            sm = summarize(wk)
            files.insert(0, eyecatch_png(os.path.join(out, f"{stem}-0-eyecatch.png"),
                                         f"第{_week_no(mon)}週のまとめ｜{mon.month}/{mon.day}〜{fri.month}/{fri.day}｜{acc_label()}",
                                         "日経225の自動売買", _amount(sm["pnl"], sm["n"]), _tone(sm["pnl"], sm["n"]),
                                         _eye_sub(sm, trades, fri), sample, tail="今週の損益"))
    else:
        text = monthly_text(trades, day.year, day.month, events, holidays, skips, watch=watch)
        if can_draw:
            first = day.replace(day=1)
            last = date(day.year + (day.month == 12), day.month % 12 + 1, 1) - timedelta(days=1)
            trades = _merge(trades, watch, last, holidays)
            mt = [t for t in trades if first <= t.day <= last]
            files.append(list_png(os.path.join(out, f"{stem}-1-table.png"), f"手法ごとの結果｜{day.year}年{day.month}月",
                                  f"日経225・{acc_label()}・損益は費用込み", _method_rows(mt), sample))
            ser = equity_by_day(trades, business_days(LEDGER_SINCE, last, set(holidays)))
            files.append(equity_png(os.path.join(out, f"{stem}-2-equity.png"), ser, sample, with_dd=True))
            ls = [t for t in mt if t.profit < 0]
            if ls:
                files.append(losses_png(os.path.join(out, f"{stem}-3-losses.png"), ls, sample))
            sm = summarize(mt)
            files.insert(0, eyecatch_png(os.path.join(out, f"{stem}-0-eyecatch.png"), f"{day.year}年{day.month}月のまとめ｜{acc_label()}",
                                         "日経225の自動売買", _amount(sm["pnl"], sm["n"]), _tone(sm["pnl"], sm["n"]),
                                         _eye_sub(sm, trades, last), sample, tail="今月の損益"))
    tpath = os.path.join(out, f"{stem}.txt")
    with open(tpath, "w", encoding="utf-8") as f:
        f.write(text + "\n")
    return [tpath] + files


def _daily_rows(today, day_skips, day=None, one=False):
    rows = []
    if one:                                              # 全部の手法を1つの表に＝取引のあった手法だけを並べる（取引のない手法は文に書く）
        rows = [_lrow(_short(t.method), f"{signed(t.profit)}円", f"{t.side} {_span(t)}・{EXIT_JP[t.exit_reason]}") for t in today]
        return rows + [_lrow(f"今日の合計（{len(today)}回）", f"{signed(sum(t.profit for t in today))}円", total=True)]
    for m in METHODS:
        ts = [t for t in today if t.method == m]
        if ts:
            rows += [_lrow(f"{m} {METHODS[m]}", f"{signed(t.profit)}円",
                           f"{t.side} {t.open_time:%H:%M} → {t.close_time:%H:%M}・{EXIT_JP[t.exit_reason]}") for t in ts]
            continue
        sk = [x for x in day_skips if x["method"] == m]
        if m == "D":
            rows.append(_lrow(f"{m} {METHODS[m]}", "手じまい後に書きます", muted=True))
        elif sk:
            rows.append(_lrow(f"{m} {METHODS[m]}", sk[0]["kind"], sk[0]["reason"], muted=True))
        elif _is_off(m, day):
            rows.append(_lrow(f"{m} {METHODS[m]}", "外しました", _off_text(m), muted=True))
        else:
            rows.append(_lrow(f"{m} {METHODS[m]}", "合図なし", muted=True))
    rows.append(_lrow(f"今日の合計（{len(today)}回）", f"{signed(sum(t.profit for t in today))}円", total=True))
    return rows


# ---------------------------------------------------------------- 見本（架空の数字）
def sample_trades(seed=7):
    """12/14〜12/30 の架空の取引。12/18（金）は日銀の発表を持っている間の負けと、ずれの大きい負けを入れる"""
    rnd = random.Random(seed)
    rows = []

    def add(d, m, side, o, c, pnl, ex, risk=20000, slip=None, late=""):
        rows.append({"open_time": f"{d} {o}", "close_time": f"{d} {c}", "method": m, "side": side, "lots": "1",
                     "open_price": "0", "close_price": "0", "profit_yen": str(pnl), "exit_reason": ex,
                     "risk_yen": str(risk), "slip_pts": "" if slip is None else str(slip), "late": late,
                     "version": "v1", "memo": ""})

    add("2026-12-15", "B", "sell", "09:00", "10:42", 19400, "tp", slip=5)
    add("2026-12-16", "C", "buy", "12:30", "15:00", 8600, "time", slip=7)
    add("2026-12-17", "A", "sell", "09:00", "15:00", -6200, "time", slip=6)
    add("2026-12-18", "A", "sell", "09:00", "12:41", -19800, "sl", slip=6)
    add("2026-12-18", "B", "sell", "09:00", "09:12", -26100, "sl", slip=15)
    for d in ("2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25", "2026-12-28", "2026-12-29", "2026-12-30"):
        if rnd.random() < 0.55:
            m = rnd.choice("ABC")
            win = rnd.random() < 0.5
            pnl = rnd.randint(6000, 24000) * (1 if win else -1)
            o, c = ("12:30", "15:00") if m == "C" else ("09:00", "15:00")
            ex = "time" if abs(pnl) < 18000 else ("tp" if win else "sl")
            add(d, m, rnd.choice(["buy", "sell"]) if m == "C" else "sell", o, c, pnl, ex, slip=rnd.randint(4, 9))
    return parse_trades(rows)


def run_sample(out, events_path=None):
    events, holidays = load_events(events_path)
    trades = sample_trades()
    files = []
    files += build("daily", trades, date(2026, 12, 18), out, events, holidays, sample=True)
    files += build("weekly", trades, date(2026, 12, 19), out, events, holidays, sample=True)
    files += build("monthly", trades, date(2026, 12, 1), out, events, holidays, sample=True)
    for p in files:
        if p.endswith(".txt"):  # 文にも見本の印を付ける（そのまま貼られないように）
            with open(p, encoding="utf-8") as f:
                body = f.read()
            with open(p, "w", encoding="utf-8") as f:
                f.write("【見本：架空の数字です。このまま投稿しないでください】\n\n" + body)
    return files


# ---------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description="note 連載「完全自動売買への挑戦」の文と画像を作る")
    ap.add_argument("kind", choices=["daily", "weekly", "monthly", "check", "sample"])
    ap.add_argument("file", nargs="?", help="check のときの文のファイル")
    ap.add_argument("--trades")
    ap.add_argument("--skips")
    ap.add_argument("--watch", help="観察中の4つの記録（demo-watch.json と同じ形）。日誌・週・月に欄を足す")
    ap.add_argument("--events", help="既定はこのリポジトリの economic-events.json")
    ap.add_argument("--date", help="daily / weekly の日（YYYY-MM-DD）。weekly はその週の月〜金")
    ap.add_argument("--month", help="monthly の月（YYYY-MM）")
    ap.add_argument("--out", default=".")
    ap.add_argument("--account", choices=sorted(ACCOUNTS), default="demo",
                    help="口座の種類（既定 demo。本番口座に移ったら real）")
    ap.add_argument("--ledger", type=int, default=1_000_000, help="帳簿の始まりの額（円）。本番口座は入れた額")
    ap.add_argument("--since", help="帳簿の始まりの日（YYYY-MM-DD）。本番口座は移った日")
    a = ap.parse_args(argv)
    set_account(a.account, a.ledger, date.fromisoformat(a.since) if a.since else None)
    if a.kind == "check":
        with open(a.file, encoding="utf-8") as f:
            body = f.read()
        hit = banned_words(body)
        print("使わない言葉: " + "・".join(hit) if hit else "OK：使わない言葉はありません")
        if TODO_FIX in body:
            print("まだ書いていない欄があります：" + TODO_FIX)
        return 1 if hit or TODO_FIX in body else 0
    if a.kind == "sample":
        for p in run_sample(a.out, a.events):
            print(p)
        return 0
    if not a.trades:
        ap.error("--trades が要ります")
    events, holidays = load_events(a.events)
    trades = load_trades(a.trades)
    skips = load_skips(a.skips)
    watch = load_watch(a.watch)
    if a.kind == "monthly":
        if not a.month:
            ap.error("monthly には --month YYYY-MM が要ります")
        day = date.fromisoformat(a.month + "-01")
    else:
        if not a.date:
            ap.error(f"{a.kind} には --date YYYY-MM-DD が要ります")
        day = date.fromisoformat(a.date)
    for p in build(a.kind, trades, day, a.out, events, holidays, skips, watch=watch):
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
