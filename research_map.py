# -*- coding: utf-8 -*-
"""いま検証中のこと（研究の地図）— 動いている検証を1か所にまとめる。2026-09-26 新設。

オーナーの言葉:「検証する内容が増えてきて把握できなくなってきたので、今動いている検証内容をまとめてほしい。
シグナル成績のところに置いてもらえますか。読者も何をしているのか分かりやすいと思うので」。

⚠️ 手で書く一覧は必ず古くなる＝**データから毎回組み立てる**（新しい検証を登録すれば自動で加わり、終われば
   「終わった検証」へ移る）。読むだけでデータは書き換えない。
読むもの（無ければその節を飛ばす＝ページ全体は落とさない）:
  signal-lab-tracker.json            … 前向きに追っている仮説（エッジ番付と同じもの）
  signal_lab_tracker.py の REGISTER_* … 登録したがまだトラッカーの集計に入っていない仮説（翌朝の集計から入る）
  exit-lab.json / exit-lab-hypotheses.json … 出口の相性ラボの前向きの確認
  exit-wall-lab.json / stop-lab.json  … 出口の壁ラボ・損切りラボの前向きの確認
  signal-env-profile-history.json     … 相場の環境の統計（毎月）
  🆕 2026-10-01 オーナー「今進めている研究はすべて…研究中一覧、検証中一覧に簡潔に短くまとめて」＝先頭の「📋 研究中・検証中の一覧」:
  yori-forward.json / combo-forward.json / auto-forward.json / calendar-forward.json / carry-index-forward.json / highs-trap-forward.json / gap-forward.json / prevgap-forward.json / tvsurge-forward.json / market-dip-forward.json / auction-forward.json / lunch-gap-forward.json / nikkei-nyup-forward.json / nikkei-streak-forward.json / nikkei-oc-forward.json / nikkei-nr8-forward.json / nikkei-nr9-forward.json … 前向きの検証（判定が出たら一覧から外れる）
  🆕 2026-10-07 見込みなしで途中で止めた腕（verified_list.RETIRED）と、トラッカーで ⏹見込みなし（status=retired）になった仮説は外す
  ⚠️ 自動で建てる検証（auto-forward）は ea_ledger.py の PAUSED_SINCE が入っているあいだは出さない（2026-10-05〜・止めている検証を「検証中」と見せない）
  yutai-edinet/                       … 株主優待のデータ集め（研究中）
  ⚠️ 個人の取引の記録（守りの見張り番・5分足の執行・取引の記録）と research/ だけの研究は載せない（件数も出さない）

使い方:
  python research_map.py            # 一覧を文字で表示（セッションでの確認用）
  generate_track_record_page.py が build_pane() を呼んで track-record.html の「🗺️ いま検証中のこと」タブにする
  （track-record.html#map で直接そのタブが開く）
  🆕 2026-10-07 同じデータを市場ごと（日本株・為替・株価指数・金や原油・すべての市場に共通）に並べ直した
  「📋 検証中リスト」＝ research-list.html も、generate_track_record_page.py が同じ回に書き出す（build_list_page）
"""
import datetime
import html
import json
import os
import sys

import recheck_status as RS   # 🆕 2026-11-27 検算の関門
import signal_lab_tracker as T
import verified_list as V

TRACKER_FILE = "signal-lab-tracker.json"
EXIT_LAB = "exit-lab.json"
EXIT_HYPS = "exit-lab-hypotheses.json"
WALL_LAB = "exit-wall-lab.json"
STOP_LAB = "stop-lab.json"
ENV_HISTORY = "signal-env-profile-history.json"
YORI_FWD = "yori-forward.json"
COMBO_FWD = "combo-forward.json"
AUTO_FWD = "auto-forward.json"
CAL_FWD = "calendar-forward.json"
SW2_FWD = "sw2-forward.json"          # 🆕 2026-12-18 SW2F シグナル研究の幕引きで残った95区画の前向き（紙の上だけ・30回で判定）
NYN_FWD = "nasdaq-night-forward.json"      # 🆕 2026-12-19 NYNF ナスダックの夜だけ持つ形の前向き（紙の上だけ・750回で判定）
LN3_FWD = "london-us-forward.json"      # 🆕 2026-12-19 LN3F ロンドンが下げ・米国が上げている日の日経先物の買い（3％の損切り付き・紙の上だけ・150回で判定）
LN4_FWD = "both-down-forward.json"      # 🆕 2026-12-19 LN4F 両方下げの日の日経先物の買い（3％の損切り付き・紙の上だけ・300回で判定）
LN5_FWD = "london-only-forward.json"      # 🆕 2026-12-19 LN5F ロンドンだけ上げの日の日経先物の売り（3％の損切り付き・紙の上だけ・150回で判定）
REBAL_FWD = "rebalance-forward.json"      # 🆕 2026-12-18 R12F 月末の年金のリバランスの逆の前向き（紙の上だけ・36回で判定）
REBS_FWD, CIS_FWD = "rebalance-stop-forward.json", "carry-stop-forward.json"      # 🆕 2026-12-19 上の2つ（R12F・CIF）の損切り付き
BOND_FWD = "bond-month-forward.json"   # 🆕 2026-12-23 BF1F 月末の米国債の前向き（紙の上だけ・48回で判定）
CIF_FWD = "carry-index-forward.json"      # 🆕 2026-12-16 CIF 金利の高い通貨と株価指数を半分ずつ持つ形の前向き（紙の上だけ）
HIGHS_FWD = "highs-trap-forward.json"     # 🆕 2026-10-06 J10F 高値更新の翌朝の罠の目印・前向き
GAP_FWD = "gap-forward.json"              # 🆕 2026-10-06 夜 J13F 窓の戻し・前向き
PREVGAP_FWD = "prevgap-forward.json"      # 🆕 2026-10-07 J17F 「寄りで買わない」目印の前向き
TVSURGE_FWD = "tvsurge-forward.json"      # 🆕 2026-10-07 夜 J26F 目印C「前の日の売買代金の急増」の前向き
MARKET_DIP_FWD = "market-dip-forward.json"   # 🆕 2026-10-07 J25F 相場全体が安く寄った朝の深い下げ・前向き
AUCTION_FWD = "auction-forward.json"         # 🆕 2026-10-08 J31F 空売りの前向き（寄り成行→引け成行）
LUNCH_FWD = "lunch-gap-forward.json"         # 🆕 2026-10-08 R10F 昼休みの窓と同じ向きに後場を持つ前向き
NYUP_FWD = "nikkei-nyup-forward.json"        # 🆕 2026-12-10 NR5F NYが大きく上げた翌朝に日経を売る前向き
OC_FWD = "nikkei-oc-forward.json"             # 🆕 2026-12-17 NR13F 窓+1％超・前の日の昼が下げた日に寄りで買い大引けで売る前向き
STREAK_FWD = "nikkei-streak-forward.json"    # 🆕 2026-12-10 NR6F 3日続けて上げた翌朝に日経を売る前向き
NR8_FWD = "nikkei-nr8-forward.json"          # 🆕 2026-12-12 NR8F 日経の入口の候補5つ（NR8 で全期間から選んだ）の前向き
NR9_FWD = "nikkei-nr9-forward.json"          # 🆕 2026-12-12 NR9F 日経の1晩だけ持つ入口の候補5つ（NR9 で全期間から選んだ）の前向き
NR10_FWD = "nikkei-nr10-forward.json"        # 🆕 2026-12-13 NR10F 日経先物の引けで買い、次の朝 8:45 の寄りで売る（平日の晩）の前向き
WR1_FWD = "weekly-reversal-forward.json"   # 🆕 2026-12-15 WR1F 上げた株は次の週に弱いか・前向き（週1）
DC1_FWD = "intraday-disclosure-forward.json"   # 🆕 2026-12-15 DC1F 場中の業績修正のあと引けまで持つ前向き
WBF_FWD = "wb-forward.json"                  # 🆕 2026-12-16 夜 WBF ポンド豪ドルの前の週の高値・安値ブレイク（順張り・ロンドン）の前向き（週1）
MOMENTUM_FWD = "momentum-forward.json"       # 🆕 2026-10-08 夜 J42F 過去12か月で一番上げた10銘柄の前向き（月1）
OJ6_FWD = "oj6-forward.json"                 # 🆕 2026-12-01 OJ6F 決まりの紙 v6 の押し目の前向き（為替・火〜土の朝）
EYE_FWD = "eye-shape-progress.json"            # 🆕 2026-11-15 ME 目で選んだ三角・フラッグ（手元のデモ口座の回数だけ・手元で作って送る）
J10B_RECORDS = "j10b-records.json"         # 🆕 2026-10-07 寄り前の気配の記録（比率だけ・20営業日で判定）
J46_RSS = "j46-rss.json"                   # 🆕 2026-10-22 J46R 寄り前の売買代金（RSS で約400銘柄・手元で作って送る）
HIGHS_SHAPE = "highs-shape-lab.json"       # 🆕 2026-10-27 J48 上場来高値の「形」（Actions で1回）
HIGHS_SHAPE_FWD = "highs-shape-forward.json"   # 🆕 2026-10-27 J48F 上場来高値の急騰型の罠と下げ（前向き・週1）
HIGHS_ENTRY = "highs-entry-lab.json"         # 🆕 2026-10-28 J49 上場来高値の罠の見分け・押し目の深さ・手じまい（Actions で1回）
HIGHS_ENTRY_FWD = "highs-entry-forward.json"  # 🆕 2026-10-28 J49F 罠の目印の前向き（週1）
LIST_PAGE = "research-list.html"           # 🆕 2026-10-07 検証中リスト（市場ごとに仕分けた公開ページ）
# 🆕 2026-11-20 オーナー「C と D も外す」。日本株の決算の数字（J-Quants）を使う研究は、データの利用条件のため公開しない
JP_PRIVATE_NOTE = "日本株の決算の数字（財務）を使う研究は、データの利用条件のため手元だけで行っていて、ここには載せていません。"

# 🆕 2026-10-07 オーナー「検証中のものはすべて検証中リストに入れてサイトに公開…日本株・FX で分けて見やすく仕分け」
# 市場ごとの仕分け（上から順に表示）。仮説の対象は filter の ticker／group／asset_class から決める（market_of）
MARKETS = (
    ("jp", "🇯🇵 日本株", "東証の銘柄です。主に朝いちばんの取引（寄り付き・9時）から9時30分までの値動きを確かめています。"),
    ("fx", "💱 為替（FX）", "円・米ドル・ユーロなどの通貨の組み合わせ（通貨ペア）です。"),
    ("index", "📈 株価指数・先物", "日経平均や米国の株価指数などの先物です。"),
    ("commodity", "🪙 金・銀・原油・ビットコイン", "金・銀・原油などの商品と、ビットコインなどの暗号資産です。"),
    ("all", "🧭 すべての市場に共通", "このサイトが見張っている18銘柄（為替・株価指数・金・原油・ビットコイン）の4時間足のシグナル全体に関わる研究です。"),
)
_FX_GROUPS = {"jpy_fx", "other_fx"}
_INDEX_GROUPS = {"index", "index_x", "rates"}
_COMMODITY_GROUPS = {"metal", "oil", "btc", "metal_x", "energy_x", "crypto_x"}
_INDEX_TICKERS = {"NKD=F", "ES=F", "NQ=F", "YM=F", "^FTSE"}
_COMMODITY_TICKERS = {"GC=F", "SI=F", "CL=F", "BTC-USD"}


def market_of(f):
    """仮説の条件（filter）→ 市場のキー（MARKETS の1つ目）。対象を絞っていない仮説は all"""
    f = f or {}
    g, a, tk = f.get("group"), f.get("asset_class"), str(f.get("ticker") or "")
    if g in _FX_GROUPS or a == "fx":
        return "fx"
    if g in _INDEX_GROUPS or a == "index" or tk in _INDEX_TICKERS:
        return "index"
    if g in _COMMODITY_GROUPS or a in ("commodity", "crypto") or tk in _COMMODITY_TICKERS:
        return "commodity"
    if tk and (tk.endswith("=X") or (len(tk) == 6 and tk.isalpha())):
        return "fx"
    return "all"

# 仮説のまとまり（条件のキーで自動で振り分ける。上から順に最初に当たったもの）
THEMES = [
    ("env", "🌦️ 相場の環境で、効き方が変わるか",
     "同じシグナルでも、相場が落ち着いているとき・荒れているとき・ニュースが多いとき・"
     "ファンダ（経済や政治の材料）の見立てと向きが合っているかどうかで、成績が変わるかを確かめています。",
     {"env", "regime", "regime4", "vix_band", "adx_band", "news", "fbias", "cs_align"}),
    ("state", "🧩 指標の状態・組み合わせ",
     "RSI（買われすぎ・売られすぎの目安）や移動平均線などの指標がどんな状態のときに出たシグナルか、"
     "2つのシグナルが同時に出たときはどうか、を確かめています。",
     {"signals_all", "rsi_band", "ma_pos", "macd_side"}),
    ("wall", "🧱 利確までの壁・シグナルの選別ランク",
     "利確の目標までの間に、値動きを止めそうな節目（壁）があるかどうか、"
     "シグナルに付けている選別ランクで成績が変わるかを確かめています。",
     {"blocked", "tier"}),
    ("basic", "🎯 銘柄・向き・トレンド・シグナルの種類",
     "どの銘柄で、買いか売りか、トレンドの向き、シグナルの種類によって、勝ちやすさが違うかを確かめています。",
     None),
]

# 仮説の名前に出てくる用語の説明（表より前に1回だけ出す＝初めて出たところで説明する）。使われた用語だけ出す
TERMS = [
    ("ADX", "ADX（トレンドの強さを表す指標。数字が大きいほどトレンドが強い）"),
    ("VIX", "VIX（米国株の先行きへの不安の大きさを表す指数。恐怖指数とも呼ばれる）"),
    ("RSI", "RSI（相対力指数：買われすぎ・売られすぎの目安。70以上は買われすぎ、30以下は売られすぎ）"),
    ("MACD", "MACD（2本の移動平均線の差から、値動きの勢いを見る指標）"),
    ("ボリンジャーバンド", "ボリンジャーバンド（値動きのふだんの幅を表す線。−2σは下の線、+2σは上の線）"),
]

def _terms_note(text, explained):
    """text に出てくる用語のうち、まだ説明していないものの「表に出てくる言葉」の行（無ければ ""）。
    説明した用語は explained に足す。🆕 2026-11-27 ②にしか説明が無く、③・⑤で初めて出た MACD が説明なしになった。"""
    used = [(term, desc) for term, desc in TERMS if term in text and term not in explained]
    explained.update(term for term, _d in used)
    return (f'<p class="rm-desc">表に出てくる言葉：{_e("／".join(d for _t, d in used))}</p>' if used else "")


# 定期的に回している研究（しくみ）。頻度と場所は各ワークフロー／routine の設定に合わせる
ROUTINES = [
    # 🔁 2026-12-19 オーナー「研究日誌の内容は、シグナル研究ではなく、自動売買の研究にする」
    ("🤖 自動売買の研究日誌", "毎朝",
     "機械が決まりどおりに売り買いする「自動売買」の新しい決まりを1日に1つ、過去のデータで確かめて記事にしています（#183 まではシグナルの研究）。",
     "guides.html#cat-lab", "記事の一覧へ"),
    ("🏆 仮説の前向きの採点（番付）", "毎日",
     "登録した仮説を、登録した日より後に出たシグナルだけで採点しています。下の「仮説の前向きの採点」がその一覧です。"
     "成績が期待と逆の向きのものは、週1回（土曜）の見直しでまとめて検証済みリストへ移します。",
     "#banzuke", "🏆 エッジ番付のタブへ"),
    ("🚪 出口の研究（利確と損切りの置き方）", "毎週日曜",
     "過去の長い値動きで、利確・損切りの置き方を変えると成績がどう変わるかを比べ、"
     "よさそうに見えたものは登録して、その後のデータで確かめています。", None, None),
    ("🌡️ 相場の環境の統計", "毎月2日",
     "シグナルが効いたとき・効かなかったときに、相場がどんな環境だったかを、毎月同じ物差しで数え直しています。",
     None, None),
]

SL_PLAIN = {"atr": "いまの方式", "swing": "直近の安値の少し下", "ma": "25本の移動平均線を割ったら",
            "chandelier": "高値から一定の幅で追いかける方式", "psar": "パラボリック（値動きに合わせて動く線）",
            "turtle": "タートル型", "atr_time": "いまの損切り＋一定の本数で時間切れ", "be": "いまの損切り＋利益が出たら建値へ"}
TP_PLAIN = {"atr2": "いまの方式", "swing": "直近の高値", "rr2": "損切り幅の2倍", "rr3": "損切り幅の3倍",
            "bb_mid": "ボリンジャーバンドの真ん中の線", "bb_up": "ボリンジャーバンドの上の線", "rsi70": "RSIが70を超えたら",
            "none": "利確を置かない", "half": "半分を先に利確・残りは建値で"}
SCOPE_PLAIN = dict(T.PLAIN_GROUP, fx="為替（FX）", index="株価指数", commodity="金・銀・原油", crypto="ビットコイン")
# 出口の壁ラボ・損切りラボの前向きの確認（キー → やさしい説明）。無いキーはラボの説明文をそのまま出す
FORWARD_PLAIN = {
    "tf_open_trail_1d": "日足の順張りで、利確の目標の先にしばらく壁（値動きを止めそうな節目）がないときは、"
                        "利確を置かずに利益を伸ばすと、いまの方式と比べて成績は変わるか",
    "1d|mr|A30": "日足の逆張り買いで、損切りの幅をいまの2倍に広げると、成績は変わるか",
    "4h|mr|A30": "4時間足の逆張り買いで、損切りの幅をいまの2倍に広げると、成績は変わるか",
}
# 結果を見たあとに登録した仮説の注記（id → 注記）。偶然よく見えただけの可能性を、その行で必ず伝える
_SEEN = "結果を見たあとの登録（偶然よく見えただけの可能性も十分あります）"
_BELOW = "事前に決めた基準には届かなかった候補の登録（偶然よく見えただけの可能性も十分あります）"
POST_HOC_NOTES = {
    "ep_fbias_mismatch": "結果を見たあとの登録（約50の区分を調べて見つかった1つ。偶然よく見えただけの可能性も十分あります）",
    "ep_fbias_aligned": "結果を見たあとの登録（約50の区分を調べて見つかった1つ。偶然よく見えただけの可能性も十分あります）",
    "rl_fx_mr_1d": _SEEN, "rl_tf_blocked": _SEEN,
    "rl_tf_adx_weak": _BELOW, "rl_tf_adx_strong": _BELOW, "rl_mr_vix_high": _BELOW, "rl_mr_vix_low": _BELOW,
    "4h|mr|A30": _SEEN,             # 損切りラボ（2026-09-26 の診断で4時間足の差 +0.052R を見てから登録）
    "tf_open_trail_1d": _SEEN,      # 出口の壁ラボ（exit_wall_lab.py の冒頭「探索の結果を見た後の登録」）
}
# 相場の環境の統計の判定（データ側の文字列）→ 表示の言い方（断定に読めないように）
VERDICT_PLAIN = [("確かめられた・効きやすい", "厳しい基準を満たした・平均より成績がよかった区分（過去の記録）"),
                 ("確かめられた・効きにくい", "厳しい基準を満たした・平均より成績が悪かった区分（過去の記録）"),
                 ("効きやすい側", "平均より成績がよかった側（過去の記録）"),
                 ("効きにくい側", "平均より成績が悪かった側（過去の記録）")]


def verdict_plain(v):
    for a, b in VERDICT_PLAIN:
        v = v.replace(a, b)
    return v


# 出口の相性ラボの前向きの仮説（id → 題名／比べ方の説明 → やさしい言い方）。無いものはラボの文をそのまま出す
EXIT_TITLE_PLAIN = {
    "bb_lower_deep_wait": "「ボリンジャーバンド−2σタッチ」の買いで、すぐに入らず、見込める利益が損失の3倍になる値段まで"
                          "下がるのを待って入ると、成績は変わるか",
}
EXIT_DESC_PLAIN = {
    "3で全部 − いまの方式（損切り1.5ATR・利確2.0ATR）": "日足で、待って入るやり方は、いまの方式と比べて成績が変わるか",
    "3で全部 − すぐ全部（節目・1.3以上）＝待つ効果そのもの": "日足で、待って入るやり方は、すぐに入る場合と比べて成績が変わるか（待つことそのものの効果）",
    "分けて入る（30%＠1.3・70%＠3）− いまの方式": "日足で、2回に分けて入るやり方は、いまの方式と比べて成績が変わるか",
    "4時間足で再現するか（過去2年では再現しなかった）": "4時間足でも同じ結果になるか（過去2年のデータでは同じにならなかった）",
}


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def theme_of(f):
    keys = set(f or {})
    for key, _title, _desc, ks in THEMES:
        if ks is None or keys & ks:
            return key
    return "basic"


def next_checkpoint(h):
    """トラッカーが次に判定する件数（signal_lab_tracker.cmd_update と同じ式）。"""
    mn = T.min_n_of(h)
    return ((h.get("last_eval_n", 0) // mn) + 1) * mn


def registered_not_yet_tracked(tracker):
    """signal_lab_tracker.py に登録したが、まだ tracker.json に入っていない仮説（翌朝の集計で入る）。
    重複の見分け方はトラッカーの登録処理と同じ（id か条件のどちらかが既にあれば登録済み）。"""
    hyps = (tracker or {}).get("hypotheses") or []
    ids = {h.get("id") for h in hyps}
    keys = {T._filter_key(h.get("filter") or {}) for h in hyps}
    out = []
    for name in sorted(dir(T)):
        v = getattr(T, name)
        if not (name.isupper() and isinstance(v, dict) and isinstance(v.get("register"), list)):
            continue
        for s in v["register"]:
            if s.get("id") in ids or T._filter_key(s.get("filter") or {}) in keys:
                continue
            ids.add(s.get("id"))
            keys.add(T._filter_key(s.get("filter") or {}))
            out.append(dict(s, status="pending", forward={"n": 0}))
    return out


def _stage(h, root=None, go_live=None):
    st = h.get("status")
    if st == "pending":
        return "new", "🆕 登録したばかり（次の朝から数える）"
    if RS.promoted_waiting(h, root, go_live):   # 🆕 2026-11-27 検算の関門
        return "wait", RS.WAIT_MARK + "（基準は満たした・数え直すまで使わない）"
    if st == "promoted":
        return "done", "✅ 判定の基準を満たした（昇格中・今後外れることもある）"
    if h.get("holdout_pass"):
        return "cand", "🌟 過去のデータの確認は通過（登録後のデータを集めている）"
    return "track", "🌱 データを集めている"


def _question(h):
    label = h.get("label") or ""
    if "対照" in label:
        return "比べる相手（対照）"
    return ("負けやすいか（記録上の損益の平均がマイナスか）" if h.get("kind") == "gate"
            else "勝ちやすいか（記録上の損益の平均がプラスか）")


# 🆕 2026-10-07 終わった仮説の理由（公開ページ用のやさしい言葉。R などの記号は使わない）
RETIRE_PLAIN = {"small": "件数は十分にたまったのに、効きがとても小さい（良く見ても損切りの幅の1割に届かない）ので、見込みなしで止めました",
                "slow": "当てはまるシグナルが少なく、最初の判定まで2年より長くかかるので、見込みなしで止めました",
                "culled": "毎日の入れ替え（1つ入れて1つ外す）で、研究中の中で成績がいちばん悪かったので外しました",
                # 🆕 2026-12-15 週1回の番付の見直し（signal_lab_tracker.weekly_review）
                "weekly": "週1回の番付の見直しで、前向き30回以上なのに成績が期待と逆の向き（1回あたりの損益か、同じ時期の全体との差）だったので外しました",
                # 🆕 2026-12-18 シグナル研究の幕引き（オーナー「シグナルトレードは研究を終わらせる」・SW2）
                "winddown": "シグナルの研究を終えることにしたため、銘柄ごと・損切りと利確の幅・重要な指標・朝の時間帯まで細かく分けて確かめ直し、行き先が決まったので終えました（プラスだった区画は自動売買の研究の前向きへ移しました）"}


def _ended_why(h):
    st = h.get("status")
    if st == "retired":
        return RETIRE_PLAIN.get(h.get("retire_reason"), "見込みなしで止めました")
    if st == "rejected":
        return "期待とは逆の向きにはっきり出ました（逆の向きの仮説として登録し直したものもあります）"
    return "終わりました"


def collect(root="."):
    """表示に使う中身を集める（純粋にデータだけ。HTML も文字も作らない）。"""
    p = lambda name: os.path.join(root, name)
    tracker = _load(p(TRACKER_FILE)) or {}
    hyps = tracker.get("hypotheses") or []
    by_id = {h.get("id"): h for h in hyps}
    pending = registered_not_yet_tracked(tracker)
    for s in pending:
        by_id.setdefault(s.get("id"), s)

    active, ended = [], []
    for h in hyps + pending:
        if h.get("status") in ("tracking", "promoted", "pending"):
            active.append(h)
        else:
            ended.append(h)

    def item(h):
        stage_key, stage = _stage(h)
        n = (h.get("forward") or {}).get("n") or 0
        cp = T.min_n_of(h) if h.get("status") == "pending" else next_checkpoint(h)
        pair = by_id.get(h.get("pair")) if h.get("pair") else None
        return {"id": h.get("id"), "name": T.plain_name(h.get("filter") or {}), "question": _question(h),
                "stage": stage, "stage_key": stage_key, "registered": (h.get("registered_at") or "")[:10],
                "n": n, "checkpoint": cp,
                "pair_name": T.plain_name(pair.get("filter") or {}) if pair else None,
                "note": POST_HOC_NOTES.get(h.get("id")), "market": market_of(h.get("filter"))}

    themes = []
    for key, title, desc, _ks in THEMES:
        rows = [item(h) for h in active if theme_of(h.get("filter")) == key]
        rows.sort(key=lambda r: (r["registered"], r["id"] or ""), reverse=True)
        if rows:
            themes.append({"key": key, "title": title, "desc": desc, "rows": rows})
    flip_day = {h.get("flipped_from"): ((h.get("flip_evidence") or {}).get("window") or "").split("〜")[-1]
                for h in hyps if h.get("flipped_from")}      # 却下の日の記録が無い古い仮説は、逆向きの登録の日から
    ended_rows = sorted(({"name": T.plain_name(h.get("filter") or {}), "question": _question(h), "why": _ended_why(h),
                          "registered": (h.get("registered_at") or "")[:10],
                          "ended": h.get("retired_at") or h.get("rejected_at") or h.get("demoted_at") or flip_day.get(h.get("id"), ""),
                          "status": h.get("status"), "retire_reason": h.get("retire_reason"),
                          "result": fwd_result(h.get("forward")),
                          "market": market_of(h.get("filter"))} for h in ended),
                        key=lambda r: r["registered"], reverse=True)

    return {"asof": tracker.get("updated_at") or "", "themes": themes, "ended": ended_rows,
            "n_active": len(active), "n_pending": len(pending),
            "exits": collect_exits(root), "env": collect_env(root)}


def _state(s):
    """ラボの状態の表示（「🟡蓄積中」など）をやさしい言い方にする。知らない表示はそのまま。"""
    return (s or "").replace("蓄積中", " データを集めている")


def _signal_side(tf, entry, side, scope):
    tfs = T.PLAIN_TF.get(tf, tf)
    sig = T.PLAIN_SIGNAL.get(entry, entry)
    sd = {"long": "買い", "short": "売り"}.get(side, side)
    sc = SCOPE_PLAIN.get(scope, scope)
    return f"{tfs}・「{sig}」の{sd}" + (f"（{sc}）" if scope and scope != "all" else "")


def collect_exits(root="."):
    """出口の研究の前向きの確認。1件＝{title, registered, note, rows[{desc, n, goal, state}]}。"""
    p = lambda name: os.path.join(root, name)
    out = []
    lab = _load(p(EXIT_LAB)) or {}
    hyps = {h.get("id"): h for h in ((_load(p(EXIT_HYPS)) or {}).get("hypotheses") or [])}
    groups = {}
    for fh in lab.get("forward_hypotheses") or []:
        groups.setdefault(fh.get("id"), []).append(fh)
    for hid, rows in groups.items():
        reg = (hyps.get(hid) or {}).get("registered_at") or ""
        out.append({"title": EXIT_TITLE_PLAIN.get(hid) or rows[0].get("label") or hid, "registered": reg,
                    "note": "入り方と出口をまとめて変えたルールを、登録した日の翌日より後に出たシグナルで、いまの方式と比べています。",
                    "rows": [{"desc": f"{'主な比較' if r.get('role') == '主' else '補足の比較'}："
                                      f"{EXIT_DESC_PLAIN.get(r.get('desc', ''), r.get('desc', ''))}",
                              "n": r.get("n") or 0, "goal": r.get("min_n"), "state": _state(r.get("status"))}
                             for r in rows]})
    flagged = lab.get("flagged_forward") or []
    if flagged:
        out.append({"title": "過去のデータで「いまの方式より悪い」と出た出口の組み合わせを見張る",
                    "registered": lab.get("is_until") or lab.get("asof") or "",
                    "note": f"過去のデータ（{lab.get('is_until') or '登録日'}まで）で、いまの方式よりはっきり悪かった"
                            f"{len(flagged)}通りの組み合わせです。その後のデータでも悪いままかを見ています。",
                    "rows": [{"desc": _signal_side(c.get("tf"), c.get("entry"), c.get("side"), c.get("group"))
                              + f"：損切り＝{SL_PLAIN.get(c.get('sl'), c.get('sl'))}／利確＝{TP_PLAIN.get(c.get('tp'), c.get('tp'))}",
                              "n": (c.get("vs_base") or {}).get("n") or 0, "goal": None, "state": _state(c.get("state"))}
                             for c in flagged]})
    for fname, lab_name in ((WALL_LAB, "出口の壁ラボ"), (STOP_LAB, "損切りラボ")):
        d = _load(p(fname)) or {}
        for key, v in (d.get("forward") or {}).items():
            if not isinstance(v, dict) or "min_n" not in v:    # 探索で差なし＝参考表示は載せない
                continue
            reg = v.get("registered") or d.get("fwd_from") or ""
            out.append({"title": FORWARD_PLAIN.get(key) or v.get("desc") or key,
                        "registered": reg[:10],
                        "note": f"{lab_name}で見つかった候補を、登録した日より後のデータで確かめています。"
                                + (f"{_SEEN}。" if "結果を見た" in reg or key in POST_HOC_NOTES else ""),
                        "rows": [{"desc": "いまの方式との差", "n": v.get("n") or 0, "goal": v.get("min_n"),
                                  "state": _state(v.get("state"))}]})
    return out


def collect_env(root="."):
    hist = _load(os.path.join(root, ENV_HISTORY))
    if not isinstance(hist, list) or not hist:
        return None
    last = hist[-1]
    cells = last.get("cells") or {}
    notable = [f"{c.get('title')}＝{c.get('bucket')}：{verdict_plain(c.get('verdict'))}" for c in cells.values()
               if str(c.get("verdict", "")).startswith(("確かめられた", "傾向あり"))]
    try:
        y, m = map(int, str(last.get("month", "")).split("-"))
        nxt = datetime.date(y + (m == 12), m % 12 + 1, 2).isoformat()
    except ValueError:
        nxt = ""
    return {"month": last.get("month"), "asof": last.get("asof"), "n": last.get("n"),
            "first": last.get("first"), "last": last.get("last"), "cells": len(cells),
            "notable": notable, "next": nxt}


# ---------------------------------------------------------------- 表示（HTML）
# ---------------------------------------------------------------- 研究中・検証中の一覧（短く）
def _md(iso):
    """2026-10-31 → 10月31日"""
    try:
        d = datetime.date.fromisoformat(str(iso)[:10])
    except ValueError:
        return str(iso)
    return f"{d.month}月{d.day}日"


def _const(root, filename, name):
    """部品を読み込まずに、ファイルの中の `NAME = "YYYY-MM-DD"`（または数字）を文字から取る。読めなければ None"""
    import re
    try:
        src = open(os.path.join(root, filename), encoding="utf-8").read()
    except OSError:
        return None
    g = re.search(rf'^{name}\s*=\s*"?(\d{{4}}-\d{{2}}-\d{{2}}|\d+)"?\s*(#.*)?$', src, re.M)
    return g.group(1) if g else None


def _ea_paused(root="."):
    """自動で建てる検証を止めている日（ea_ledger.py の PAUSED_SINCE）。動いていれば None"""
    here = os.path.dirname(os.path.abspath(__file__))
    for r in (root, here):
        if os.path.exists(os.path.join(r, "ea_ledger.py")):
            return _const(r, "ea_ledger.py", "PAUSED_SINCE")
    return None


def _ea_dates(root="."):
    """自動で建てる検証の区切りの日（ea_ledger.py の決まり）。読み込まずに文字から取る（重い部品を読まない）。読めなければ None"""
    import re
    try:
        src = open(os.path.join(root, "ea_ledger.py"), encoding="utf-8").read()
    except OSError:
        src = ""
    got = [re.search(rf'^{k}\s*=\s*"(\d{{4}}-\d{{2}}-\d{{2}})"', src, re.M) for k in ("FWD_START", "CUT_END", "DECIDE_ON")]
    return tuple(g.group(1) for g in got) if all(got) else None


def collect_studies(root, m):
    """いま進めている研究を短く並べる。前向きの検証は記録から進み具合を読み、判定が出たら一覧から外す。
    m は collect() の結果（仮説の採点・出口・環境の件数をそこから取る）"""
    p = lambda name: os.path.join(root, name)
    verify, research = [], []

    y = _load(p(YORI_FWD))
    if y:
        codes = list((y.get("titles") or {}).keys())
        done = set((y.get("verdicts") or {}).keys())
        gone = {c for c in codes if c not in done and V.retired(YORI_FWD, c)}     # 🆕 2026-10-07 見込みなしで止めた形
        live = [c for c in codes if c not in done and c not in gone]
        if live:
            cnt = {}
            for t in y.get("trades") or []:
                cnt[t.get("c")] = cnt.get(t.get("c"), 0) + 1
            prog = "・".join(f"形{i + 1} {cnt.get(c, 0)}回" for i, c in enumerate(codes) if c in live)
            extra = (f"・判定が出た形 {len(done)}つ" if done else "") + \
                (f"・止めた形 {len(gone)}つ（検証済みリストへ）" if gone else "")
            verify.append({"cat": "jp", "name": "前の日に出来高が急に増えた日本株の、次の日の寄り付き",
                           "what": "出来高（売買された株の数）が前の日に急に増えた銘柄について、次の日の朝いちばんの取引から"
                                   "決まった形で数え、手数料などを引いても平均がプラスになるかを確かめています"
                                   "（形1〜4は朝から持つ形、形5〜7は9時30分までに手じまう形で、10月6日から数えています）",
                           "since": y.get("fwd_start") or "",
                           "progress": f"{prog}（それぞれ{y.get('goal') or 1000}回で1回だけ判定）{extra}"})

    h = _load(p(HIGHS_FWD))
    if h:
        done = set((h.get("verdicts") or {}).keys())
        live = [c for c in ("A", "B") if c not in done and not V.retired(HIGHS_FWD, c)]
        if live:
            cnt = {c: sum(1 for t in h.get("trades") or [] if t.get("c") == c and t.get("f")) for c in live}
            names = {"A": "よく売買される約400銘柄", "B": "サイトの高値更新の一覧"}
            prog = "・".join(f"{names[c]} {cnt[c]}回" for c in live)
            verify.append({"cat": "jp", "name": "高値を更新した日本株の、次の日の寄り付き",
                           "what": "年初来高値を更新した銘柄のうち、次の日の朝いちばんの値段（寄り付き）が前の日の終わりの値段より"
                                   "1パーセント以上高かったものは、9時30分までに値下がりしやすいか（入らない方がいい目印になるか）を、"
                                   "登録した日より後の取引だけで確かめています",
                           "since": h.get("fwd_start") or "",
                           "progress": f"目印にあてはまった取引 {prog}（それぞれ{h.get('goal') or 1000}回で1回だけ判定）"})

    g = _load(p(GAP_FWD))
    gap_a = bool(g) and not (g.get("marker_verdicts") or {}).get("A") and not V.retired(GAP_FWD, "A")
    gap_b = bool(g) and not (g.get("verdicts") or {}).get("B") and not V.retired(GAP_FWD, "B")
    if gap_a or gap_b:
        sm = g.get("summary") or {}
        days = sm.get("days", 0)
        parts = (["朝いちばんの値段（寄り付き）が前の日の終わりの値段より1パーセント以上高く始まった銘柄は9時30分までに値下がりしやすいか"] if gap_a else []) + \
                (["3パーセント以上安く始まった銘柄をその値段で買うと手数料などを引いてもプラスになるか"] if gap_b else [])
        verify.append({"cat": "jp", "name": "前の日の終わりの値段から離れて始まった日本株の、9時30分までの値動き",
                       "what": "、".join(parts) + "を、東証のすべての銘柄の毎朝について、登録した日より後の朝だけで確かめています",
                       "since": g.get("fwd_start") or "",
                       "progress": f"数えた朝 {days}営業日（{g.get('goal_days') or 250}営業日で1回だけ判定）"})

    pg = _load(p(PREVGAP_FWD))
    if pg and not all(k in (pg.get("marker_verdicts") or {}) or V.retired(PREVGAP_FWD, k) for k in ("A", "B")):
        days = (pg.get("summary") or {}).get("days", 0)
        verify.append({"cat": "jp", "name": "「寄りで買わない」目印（日本株の寄り付き）",
                       "what": "その銘柄だけが相場全体より1パーセント以上高く始まった銘柄と、前の日に5パーセント以上上がったうえに今朝も"
                               "そうして始まった銘柄は、9時30分までに値下がりしやすいかを、東証のすべての銘柄の毎朝について、"
                               "登録した日より後の朝だけで確かめています（オーナーの発注前の点検表に入れた目印）",
                       "since": pg.get("fwd_start") or "",
                       "progress": f"数えた朝 {days}営業日（{pg.get('goal_days') or 250}営業日で1回だけ判定）"})

    tv = _load(p(TVSURGE_FWD))
    if tv and not all(k in (tv.get("marker_verdicts") or {}) or V.retired(TVSURGE_FWD, k) for k in ("C", "C2")):
        days = (tv.get("summary") or {}).get("days", 0)
        verify.append({"cat": "jp", "name": "「寄りで買わない」目印C：前の日に売買代金が急に増えた日本株",
                       "what": "前の日の売買代金（売買された金額）が、その前の20営業日の平均の5倍以上だった銘柄は、9時30分までに値下がりしやすいかを、"
                               "東証のすべての銘柄の毎朝について、登録した日より後の朝だけで確かめています（オーナーの発注前の点検表に入れた3つめの目印）",
                       "since": tv.get("fwd_start") or "",
                       "progress": f"数えた朝 {days}営業日（{tv.get('goal_days') or 250}営業日で1回だけ判定）"})

    md = _load(p(MARKET_DIP_FWD))
    if md and not all(k in (md.get("verdicts") or {}) or V.retired(MARKET_DIP_FWD, k) for k in (md.get("titles") or {})):
        sm = md.get("summary") or {}
        verify.append({"cat": "jp", "name": "相場全体が安く始まった朝に、大きく下げた日本株を拾う",
                       "what": "東証のすべての銘柄の朝いちばんの値段（寄り付き）が、まん中で前の日の終わりの値段より0.5パーセント以上安く始まった朝に、"
                               "前の日の終わりの値段より5・8・10パーセント下に買いの注文を置いておき、9時30分に売ると手数料などを引いてもプラスになるかを、"
                               "登録した日より後の朝だけで確かめています",
                       "since": md.get("fwd_start") or "",
                       "progress": f"相場全体が安く始まった朝 {sm.get('down_days', 0)}朝（{md.get('goal_down_days') or 30}朝で1回だけ判定・数えた朝 {sm.get('days', 0)}営業日）"})

    af = _load(p(AUCTION_FWD))
    if af and not all(k in (af.get("verdicts") or {}) or V.retired(AUCTION_FWD, k) for k in (af.get("titles") or {})):
        days = (af.get("summary") or {}).get("days", 0)
        verify.append({"cat": "jp", "name": "「寄りで買わない」目印の付いた日本株を、朝いちばんの値段で売り（空売り）、終わりの値段で買い戻す",
                       "what": "前の日に5パーセント以上上がったうえに今朝もその銘柄だけ高く始まった銘柄と、前の日の売買代金がその前の20営業日の平均の"
                               "5倍以上だった銘柄（どちらも前の日の売買代金10億円以上）を、朝いちばんの値段（寄り付き）で売り、終わりの値段（大引け）で"
                               "買い戻すと、手数料などを引いてもプラスになるかを、損切りなしと、10パーセント上がったら買い戻す形の両方で、"
                               "登録した日より後の朝だけで確かめています（記録だけで、取引の決まりではありません）",
                       "since": af.get("fwd_start") or "",
                       "progress": f"数えた朝 {days}営業日（{af.get('goal_days') or 250}営業日で1回だけ判定）"})

    lg = _load(p(LUNCH_FWD))
    if lg and not all(k in (lg.get("verdicts") or {}) or V.retired(LUNCH_FWD, k) for k in (lg.get("titles") or {})):
        verify.append({"cat": "index", "name": "日経平均の昼休みのあいだの動きと同じ向きに、午後の取引を持つ",
                       "what": "東京の株式市場は11時30分から12時30分まで昼休みですが、日経平均の先物はそのあいだも動きます。"
                               "昼休みに動いた向きと同じ向きに、午後の始まり（12時30分）から終わりまで持つと、手数料などを引いてもプラスになるかを、"
                               "登録した日より後の日だけで確かめています（記録だけで、取引の決まりではありません）",
                       "since": lg.get("fwd_start") or "",
                       "progress": f"数えた日 {len(lg.get('days') or {})}日（昼休みの動きが大きい日は100回・すべての日は250日で判定）"})

    ny5 = _load(p(NYUP_FWD))
    if ny5 and not all(k in (ny5.get("verdicts") or {}) or V.retired(NYUP_FWD, k) for k in (ny5.get("titles") or {})):
        prog = ny5.get("progress") or {}
        verify.append({"cat": "index", "name": "前の晩にNYが大きく上げた翌朝、日経平均を朝いちばんに売る",
                       "what": "前の晩にアメリカのダウ（またはナスダック）が1パーセントより大きく上げた日だけ、日経平均を朝9時に売り、"
                               "0.25パーセント下がったら利益を確定、0.25パーセント上がったら損切り、どちらにも届かなければ15時前に手じまうと、"
                               "手数料などを引いてもプラスになるかを、登録した日より後の日だけで、紙の上で数えています（記録だけで、取引の決まりではありません）",
                       "since": ny5.get("fwd_start") or "",
                       "progress": f"数えた回数 ダウ {prog.get('D', 0)}回・ナスダック {prog.get('N', 0)}回（それぞれ100回で1回だけ判定。"
                                   "年に30〜50回ほどなので、2〜3年かかります）"})

    s6 = _load(p(STREAK_FWD))
    if s6 and not all(k in (s6.get("verdicts") or {}) or V.retired(STREAK_FWD, k) for k in (s6.get("titles") or {})):
        verify.append({"cat": "index", "name": "日経平均が3日続けて東京時間に上げた翌朝、朝いちばんに売る",
                       "what": "日経平均が3日続けて東京時間（朝9時から15時前まで）に上げたら、次の日の朝9時に売り、"
                               "0.5パーセント上がったら損切り、そうでなければ15時前に手じまうと、手数料などを引いてもプラスになるかを、"
                               "登録した日より後の日だけで、紙の上で数えています（記録だけで、取引の決まりではありません）",
                       "since": s6.get("fwd_start") or "",
                       "progress": f"数えた回数 {(s6.get('progress') or {}).get('S', 0)}回（50回で1回だけ判定。年に20回ほどなので、2年半ほどかかります）"})

    oc = _load(p(OC_FWD))
    if oc and not all(k in (oc.get("verdicts") or {}) or V.retired(OC_FWD, k) for k in (oc.get("titles") or {})):
        verify.append({"cat": "index", "name": "日経平均が大きく高く寄った朝（前の日の昼は下げていた日）に、寄りで買って大引けで売る",
                       "what": "日経平均に連動する上場投信が前の日の終値より1パーセント以上高く寄り、前の日の昼（寄りから大引け）は下げていた日に、"
                               "寄りで買い、0.5パーセント下がったら損切り、そうでなければ大引けで売ると、手数料などを引いてもプラスになるかを、"
                               "登録した日より後の日だけで、紙の上で数えています（34,992通りに分けた中から、古い期間で選び新しい期間で残った1つ。"
                               "記録だけで、取引の決まりではありません）",
                       "since": oc.get("fwd_start") or "",
                       "progress": f"数えた回数 {(oc.get('progress') or {}).get('A', 0)}回（50回か3年の早いほうで1回だけ判定。年に16回ほどなので、3年ほどかかります）"})

    s8 = _load(p(NR8_FWD))
    if s8 and not all(k in (s8.get("verdicts") or {}) or V.retired(NR8_FWD, k) for k in (s8.get("titles") or {})):
        prog = s8.get("progress") or {}
        verify.append({"cat": "index", "name": "日経平均の東京時間の入り方の候補5つ（窓が埋まったあと・週の最後の日の14時の買い・キリのいい数字など）",
                       "what": "日経平均の東京時間（朝9時から15時前まで）に1日1回だけ入る形を、まだ使っていない材料で444通り作り、"
                               "2021〜2026年の値動きから成績の良い5つを選びました。選ぶのに使った数字は良く見えすぎるので、"
                               "登録した日より後の日だけで、紙の上で数えて確かめています（記録だけで、取引の決まりではありません）",
                       "since": s8.get("fwd_start") or "",
                       "progress": "数えた回数 " + "・".join(f"{k} {prog.get(k, 0)}回" for k in sorted(s8.get("titles") or {}))
                                   + "（それぞれ200回か3年で1回だけ判定。年に40〜100回ほどなので、2〜3年かかります）"})

    s9 = _load(p(NR9_FWD))
    if s9 and not all(k in (s9.get("verdicts") or {}) or V.retired(NR9_FWD, k) for k in (s9.get("titles") or {})):
        prog = s9.get("progress") or {}
        verify.append({"cat": "index", "name": "日経平均を大引けで持って次の朝に出る形の候補5つ（月曜の晩の買い・朝の窓と逆の向き・大きく動いた日の逆）",
                       "what": "日経平均をその日の大引け（15時前）に買うか売るかして、次の日の朝9時か10時に手じまう形（金曜と、次の日が休みの日は持たない）を"
                               "210通り作り、2021〜2026年の値動きから成績の良い5つを選びました。選ぶのに使った数字は良く見えすぎるので、"
                               "登録した日より後の日だけで、紙の上で数えて確かめています（記録だけで、取引の決まりではありません。夜の間は損切りが置けません）",
                       "since": s9.get("fwd_start") or "",
                       "progress": "数えた回数 " + "・".join(f"{k} {prog.get(k, 0)}回" for k in sorted(s9.get("titles") or {}))
                                   + "（それぞれ200回か3年で1回だけ判定。年に40〜180回ほどなので、1〜3年かかります）"})

    s10 = _load(p(NR10_FWD))
    if s10 and not ("Q1" in (s10.get("verdicts") or {}) or V.retired(NR10_FWD, "Q1")):
        n10 = (s10.get("progress") or {}).get("Q1", 0)
        verify.append({"cat": "index", "name": "日経平均先物を日中の大引けで買い、次の朝の寄り（8:45）で売る（平日の晩だけ）",
                       "what": "日経平均先物を日中の取引の大引け（15:45）の直前に買い、次の日の朝 8:45 の寄りで売る形を、"
                               "2021〜2026年の値動きで1回だけ数えると、費用（1回 1点）のあともわずかにプラスでした（ただし前に似た形を見たあとの測り直しで、"
                               "月曜の晩と直近2年に偏っています）。登録した日より後の晩だけで、紙の上で数えて確かめています"
                               "（記録だけで、取引の決まりではありません。金曜と連休の前は持ちません。判定は夜の間に損切りを置かない形で数え、"
                               "参考に 1％ の損切りを置いた場合の成績も並べて記録しています）",
                       "since": s10.get("fwd_start") or "",
                       "progress": f"数えた晩 {n10}晩（{s10.get('goal') or '3年で判定'}・1回だけ。年に約180晩です）"})
    if s10 and (s10.get("titles") or {}).get("Q2") and not ("Q2" in (s10.get("verdicts") or {}) or V.retired(NR10_FWD, "Q2")):
        n10m = (s10.get("progress") or {}).get("Q2", 0)
        verify.append({"cat": "index", "name": "日経平均先物を月曜の大引けで買い、火曜の朝の寄り（8:45）で売る（月曜の晩だけ）",
                       "what": "上の形のうち月曜の晩だけを、2021〜2026年で数えると費用のあともはっきりプラスでした（ただし5つの曜日を見てから"
                               "いちばん良い月曜を選んだ数字です）。登録した日より後の月曜の晩だけで、紙の上で数えて確かめています"
                               "（記録だけで、取引の決まりではありません。ほぼ同じ形を CFD の時刻でも別に数えています）",
                       "since": s10.get("fwd_start") or "",
                       "progress": f"数えた月曜の晩 {n10m}晩（{s10.get('goal') or '3年で判定'}・1回だけ。年に約45晩です）"})
    if s10 and (s10.get("titles") or {}).get("Q3") and not ("Q3" in (s10.get("verdicts") or {}) or V.retired(NR10_FWD, "Q3")):
        n10w = (s10.get("progress") or {}).get("Q3", 0)
        verify.append({"cat": "index", "name": "日経平均先物を大引けで買い、次の朝の寄り（8:45）で売る（木曜の晩を外す＝月・火・水曜の晩）",
                       "what": "上の形から木曜の晩を外して、2021〜2026年で数えると費用のあともプラスでした（ただし木曜がいちばん悪いのを見てから"
                               "外した数字で、強さのほとんどは月曜の晩から来ています）。登録した日より後の晩だけで、紙の上で数えて確かめています"
                               "（記録だけで、取引の決まりではありません）",
                       "since": s10.get("fwd_start") or "",
                       "progress": f"数えた晩 {n10w}晩（{s10.get('goal') or '3年で判定'}・1回だけ。年に約140晩です）"})
    if s10 and (s10.get("titles") or {}).get("Q4") and not ("Q4" in (s10.get("verdicts") or {}) or V.retired(NR10_FWD, "Q4")):
        n10r = (s10.get("progress") or {}).get("Q4", 0)
        verify.append({"cat": "index", "name": "日経平均先物の夜：月・火・水曜は大引けで買い、木曜だけ大引けで売り（次の朝の寄りで手じまう）",
                       "what": "木曜の晩だけ向きを逆にして売る形を確かめています。2021〜2026年の木曜の晩は平均で下げていましたが、"
                               "ふつうの木曜（真ん中の値）は上げており、平均のマイナスは大きく下げた数晩によるものでした（見てから決めた形です）。"
                               "登録した日より後の晩だけで、紙の上で数えて確かめています（記録だけで、取引の決まりではありません）",
                       "since": s10.get("fwd_start") or "",
                       "progress": f"数えた晩 {n10r}晩（{s10.get('goal') or '3年で判定'}・1回だけ。年に約190晩です）"})

    o6 = _load(p(OJ6_FWD))
    if o6 is not None and not ((o6.get("verdicts") or {}).get("OJ6") or V.retired(OJ6_FWD, "OJ6")):   # 最初の朝の記録ができてから載せる・判定が出たら外す
        n6 = sum(1 for t in o6.get("trades") or [] if t.get("c") == "OJ6")
        verify.append({"cat": "fx", "name": "東京の線をドル円・ユーロ円・ポンド円がそろって抜けた日の、1回目の押し目（決まりの紙 v6）",
                       "what": "ドル円・ユーロ円・ポンド円の3つが10分以内にそろって東京時間の高値（安値）を抜け、15分ごとの足で同じ向きが3本続いたあと、"
                               "初めての半分の押しで、ユーロポンドで強いほう（ユーロ円かポンド円）に入る形を、登録した日より後の日（月〜木）だけで、"
                               "機械が値動きの記録から探して紙の上で数えています（記録だけで、取引の決まりではありません）",
                       "since": o6.get("fwd_start") or "2026-12-02",
                       "progress": f"数えた回数 {n6}回（150回に届いた日に1回だけ判定。年に十数回より少ない見込みで、150回まで10年以上かかります。途中の成績は出しません）"})

    mf = _load(p(MOMENTUM_FWD))
    if mf is not None:
        mfv = (mf or {}).get("verdicts") or {}
        if not ("F1" in mfv or V.retired(MOMENTUM_FWD, "F1")):
            n = len((mf or {}).get("months") or {})
            verify.append({"cat": "jp", "name": "過去12か月で一番上げた10銘柄は、次の1か月に弱いか",
                           "what": "日本株で、過去12か月（直近の1か月を除く）にいちばん大きく上げた10銘柄を月末に選び、翌月の初日の寄りから"
                                   "1か月持つと、ほかの株の平均より弱いかを、登録した日より後の月だけで記録しています"
                                   "（過去のデータでは弱かったが、結果を見たあとに気づいた数字のため。買わない側の目印の確かめで、空売りの合図ではありません）",
                           "since": (mf or {}).get("fwd_start") or "2026-10",
                           "progress": f"数えた月 {n}/24（月に1回なので時間がかかります。初めて数えるのは12月上旬）"})

    wr = _load(p(WR1_FWD))                       # 🆕 2026-12-15 WR1F（記録ができる前から載せる・判定が出たら外す）
    if not ("F1" in ((wr or {}).get("verdicts") or {}) or V.retired(WR1_FWD, "F1")):
        verify.append({"cat": "jp", "name": "その週にいちばん上げた日本株は、次の1週間に弱いか",
                       "what": "同じ業種の中で、その週にいちばん大きく上げた株（上の10パーセント・よく売買される株だけ）は、次の1週間にほかの株の平均より"
                               "弱いかを、登録した日より後の週だけで記録しています（過去の約23年では弱かった。買わない側の目印の確かめで、空売りの合図ではありません）",
                       "since": (wr or {}).get("fwd_start") or "2026-12-18",
                       "progress": f"104週のうち {len((wr or {}).get('weeks') or {})}週を数えました（週に1回なので、判定まで約2年かかります）",
                       "placeholder": wr is None})

    dc = _load(p(DC1_FWD))                       # 🆕 2026-12-15 DC1F（最初の記録ができてから載せる・判定が2つとも出たら外す）
    if dc and not all(k in (dc.get("verdicts") or {}) or V.retired(DC1_FWD, k) for k in ("U", "D")):
        pr = dc.get("progress") or {}
        verify.append({"cat": "jp", "name": "取引時間中に出た業績予想の修正のあと、引けまで同じ向きに動き続けるか",
                       "what": "日本では、取引時間中に業績予想の修正を出す会社がたくさんあります。会社が出した見通しより良くなる修正（上方修正）が"
                               "出た5分あとに買って引けで売る形と、悪くなる修正（下方修正）が出た5分あとに売って引けで買い戻す形が、"
                               "東証全体の動きと手数料などを引いてもプラスになるかを、登録した日より後の開示だけで記録しています"
                               "（値段は約16分遅れで届くので、後から数えた記録です）",
                       "since": dc.get("fwd_start") or "2026-12-16",
                       "progress": f"上方修正 {(pr.get('U') or {}).get('n', 0)}件（200件で1回だけ判定）・下方修正 {(pr.get('D') or {}).get('n', 0)}件（100件で1回だけ判定）"})

    wb = _load(p(WBF_FWD))                       # 🆕 2026-12-16 夜 WBF（最初の記録ができてから載せる・判定が出るか、入れ替えで終えたら外す）
    if wb and not V.retired(WBF_FWD, "L") and not (wb.get("verdicts") or {}).get("L"):
        verify.append({"cat": "fx", "name": "ポンド豪ドルが前の週の高値・安値を、日本時間の夕方（ロンドンの時間帯）に抜けたら、その向きに入る形",
                       "what": "前の週のいちばん高い値段（安い値段）を、日本時間16時から20時台にはじめて抜けたら、その向きに入り、"
                               "前の週の値動きの幅の4分の1で利益を確定し、幅と同じだけ逆に動いたら損切りします（金曜の夜には必ず出ます）。"
                               "過去14年の数えで勝率は約7割でしたが、平均の利益は偶然と見分けがつかない大きさだったので、"
                               "登録した日より後の週だけで、売り買いの差などの費用を引いても残るかを確かめています",
                       "since": wb.get("fwd_start") or "2026-12-21",
                       "progress": f"取引 {(wb.get('progress') or {}).get('L', 0)}回（40回で1回だけ判定・20回の時点で平均が0以下なら止める・1週に多くても1回）"})

    # 🔁 2026-11-20 オーナー「C と D も外す」＝J-Quants の数で数えた研究（F1GF・J47・J50・J9）を地図と検証中リストから外した
    #    （J-Quants の案内で、分析結果の続けての公開・第三者への表示は ×・相談メモ⑪ の C・D）。結果は手元の research/ だけ。
    # 🆕 2026-10-27 J48＝Actions で過去のデータを1回数える研究。結果の前は「登録済み」、結果のあとは ✕ 以外の問いが残っている間だけ出す
    hs = _load(p(HIGHS_SHAPE))
    hq = (((hs or {}).get("result") or {}).get("questions") or {})
    left = [q for q, x in hq.items() if not str(x.get("verdict", "")).startswith("✕")]
    if not hq or left:
        words = [str(x.get("verdict", "")) for x in hq.values()]
        verify.append({"cat": "jp", "name": "上場来高値の「形」で、そのあとも伸びる株と罠になる株は分かれるか",
                       "what": "上場来高値（記録上の最高値）を更新した日本株を、じわじわ上げたか・25日線から離れすぎていないか・その日に急に"
                               "上げたか・引けでも前の高値の上に残ったか・久しぶりの更新か・上場して間もないかで分け、次の日の寄りで買って"
                               "60営業日持った値動きを、同じ日に全体を買った平均と比べます（2006〜2026年を3つの時代に分け、3つとも同じ向きかを見ます）",
                       "since": "2026-10-27",
                       "progress": ((f"過去のデータの結果：✅ {sum(w.startswith('✅') for w in words)}・△ {sum(w.startswith('△') for w in words)}"
                                     f"・✕ {sum(w.startswith('✕') for w in words)}（✅ と △ は登録より後のケースで確かめる予定）") if hq else
                                    "登録済み・東証の全上場の日足（2006〜2026年）で1回だけ数えます（6つの問い）"),
                       "placeholder": hs is None})

    # 🆕 2026-10-27 J48F＝J44 の台帳の上場来高値で、急騰型の罠と途中の下げを前向きに。判定の前は件数だけ・判定が出たら外す
    hf2 = _load(p(HIGHS_SHAPE_FWD))
    if not (hf2 or {}).get("decision"):
        cnt = (hf2 or {}).get("counts") or {}
        verify.append({"cat": "jp", "name": "急に上げて付けた上場来高値は、そのあと大きく沈みやすいか",
                       "what": "上場来高値（記録上の最高値）を、25日線から20パーセント以上離れたか、その日に10パーセント以上上げて付けた株と、"
                               "ふつうに付けた株に分け、60取引日あとに TOPIX より10パーセント以上負けた割合と、その間のいちばん深い下げを、"
                               "登録した日より後に結果が出るものだけで比べます（過去20年の数えでは、平均の伸びは同じでも急に上げた株の方が"
                               "大きく沈む割合が高く見えた＝結果を見たあとに気づいたことなので、新しいケースで確かめます）",
                       "since": "2026-10-27",
                       "progress": (f"急に上げた株 {cnt.get('A_cases', 0)}件・ふつうの株 {cnt.get('B_cases', 0)}件"
                                    f"（60取引日あとが出たもの {cnt.get('A_filled', 0)}件・{(hf2 or {}).get('goal') or 100}件そろったら1回だけ判定"
                                    + ("・沈んだ割合のほうは研究の入れ替えで終了＝いちばん深い下げだけ判定）" if V.retired(HIGHS_SHAPE_FWD, "F1") else "）")
                                    if hf2 else "登録済み・毎週土曜に台帳から数えます（急に上げた株の60取引日あとが100件そろったら1回だけ判定）"),
                       "placeholder": hf2 is None})

    # 🆕 2026-10-28 J49＝Actions で過去のデータを1回数える研究（J48 と同じ形）。結果の前は「登録済み」、結果のあとは ✕ 以外の問いが残っている間だけ出す
    he = _load(p(HIGHS_ENTRY))
    heq = (((he or {}).get("result") or {}).get("questions") or {})
    left = [q for q, x in heq.items() if not str(x.get("verdict", "")).startswith("✕")]
    if not heq or left:
        words = [str(x.get("verdict", "")) for x in heq.values()]
        verify.append({"cat": "jp", "name": "上場来高値の罠を見分けられるか・どこまで押したら買うと良いか・いつ手じまうと良いか",
                       "what": "上場来高値（記録上の最高値）を更新した日本株について、急に上げた形が重なったか・次の日に崩れたか・5日のうちに"
                               "10パーセント下げたかで、そのあと大きく負ける割合が上がるかを数えます。あわせて、高値から5・10・20パーセント"
                               "押したところや25日線で買った場合と、次の日の寄りで買った場合の損益、損切り・高値からの戻り売り・利確を"
                               "置いた場合と60営業日持った場合の損益を、同じ時期に全体を買った場合と比べます（2006〜2026年を3つの時代に分け、"
                               "3つとも同じ向きかを見ます）",
                       "since": "2026-10-28",
                       "progress": ((f"過去のデータの結果：3つの時代で同じ向き {sum(w.startswith('✅') for w in words)}・"
                                     f"2つの時代 {sum(w.startswith('△') for w in words)}・見えない {sum(w.startswith('✕') for w in words)}・"
                                     f"保留 {sum(w.startswith('保留') for w in words)}（同じ向きに出たものは、登録より後のケースで確かめる予定）") if heq else
                                    "登録済み・東証の全上場の日足（2006〜2026年）で1回だけ数えます（12の問い）"),
                       "placeholder": he is None})

    # 🆕 2026-10-28 J49F＝J49 で ✅ だった罠の目印2つを、台帳の 10/8 以降のケースで前向きに。判定の前は件数だけ・2つとも判定が出たら外す
    hef = _load(p(HIGHS_ENTRY_FWD))
    dec = (hef or {}).get("decisions") or {}
    if sum(1 for q in ("T1F", "T3F") if q in dec or V.retired(HIGHS_ENTRY_FWD, q)) < 2:   # 🔁 2026-12-16 夜 終えた目印も「済み」と数える
        cnt = (hef or {}).get("counts") or {}
        t1, t3 = cnt.get("T1F") or {}, cnt.get("T3F") or {}
        t1_off = bool(V.retired(HIGHS_ENTRY_FWD, "T1F"))   # 🆕 2026-12-16 夜 T1F は研究の入れ替え（WBF の登録の分）で終了
        verify.append({"cat": "jp", "name": "上場来高値の罠の目印は、これからのケースでも罠を見分けるか",
                       "what": ("過去20年の数えで、罠（そのあと60営業日で TOPIX より10パーセント以上負ける）が約2倍になった目印"
                                "（記録のあと5日のうちに10パーセント下げる）を、登録した日より後に結果が出る上場来高値だけで確かめます"
                                "（もう1つの目印「記録の日に急に上げた印が3つ以上重なる」は、研究の入れ替えで終えました）" if t1_off else
                                "過去20年の数えで、罠（そのあと60営業日で TOPIX より10パーセント以上負ける）が約2倍になった2つの目印"
                                "（記録の日に急に上げた印が3つ以上重なる・記録のあと5日のうちに10パーセント下げる）を、登録した日より後に"
                                "結果が出る上場来高値だけで確かめます"),
                       "since": "2026-10-28",
                       "progress": (("" if t1_off else f"急に上げた印の重なり {t1.get('A_cases', 0)}件（結果が出たもの {t1.get('A_filled', 0)}件）・") +
                                    f"5日のうちの下げ {t3.get('A_cases', 0)}件（結果が出たもの {t3.get('A_filled', 0)}件）・"
                                    f"それぞれ {(hef or {}).get('goal') or 100}件そろったら1回だけ判定"
                                    if hef else "登録済み・毎週土曜に台帳と日足から数えます（それぞれ目印のある株の結果が100件そろったら1回だけ判定）"),
                       "placeholder": hef is None})

    jb = _load(p(J10B_RECORDS))
    if jb and not jb.get("verdict"):
        days = len({r.get("date") for r in jb.get("records") or [] if isinstance(r, dict)})
        verify.append({"cat": "jp", "name": "寄り付きの前の気配と、実際の寄り値の差",
                       "what": "朝9時の取引が始まる前に画面に出ている値段（気配）が、実際の寄り値までにどれだけ動くかを、"
                               "前の日の終わりの値段との比率だけで記録しています（気配を見て寄りで買うかを決めるときの参考にするため）",
                       "since": jb.get("start") or "",
                       "progress": f"記録した朝 {days}営業日（{jb.get('goal_days') or 20}営業日で1回だけ判定）"})
    if jb and not jb.get("verdict_j46"):        # 🆕 2026-10-22 J46（同じ記録の pre_tv の欄）
        import j10b_records as JB
        n46 = len(JB.j46_records({"records": [r for r in jb.get("records") or [] if isinstance(r, dict) and r.get("date")]}))
        verify.append({"cat": "jp", "name": "寄り付きの前の注文の多さは、寄りで買うと負けやすい目印になるか",
                       "what": "朝9時の取引が始まる前に画面に出ている注文の量（寄り前の売買代金）が、ふだんの1日の売買代金の"
                               "どれくらいかを記録し、多い株と少ない株で、寄りから9時30分までの値動きを同じ朝の中で比べています"
                               "（寄りで買わない目印になるかを確かめるため）",
                       "since": JB.J46_START,
                       "progress": f"記録 {n46}件（{JB.J46_GOAL}件で1回だけ判定）"})
    if jb and not jb.get("verdict_j53q1"):      # 🆕 2026-12-14 J53（同じ記録の buy_share・1306 の窓の欄）
        import j10b_records as JB
        n53 = len(JB.j53_records({"records": [r for r in jb.get("records") or [] if isinstance(r, dict) and r.get("date")]}))
        verify.append({"cat": "jp", "name": "寄り付きの前の注文の多さと向きで、寄りから上がりやすい株を見つける",
                       "what": "朝9時の取引が始まる前の注文が、ふだんの1日の売買代金に比べてどれくらい多いかに加えて、"
                               "買いと売りのどちらに偏っているかを記録し、同じ朝の中で、買いの多い株・注文が多くて買いの多い株・"
                               "注文が多いのに全体より安く寄った株が、寄りから9時30分までに上がりやすいかを比べています"
                               "（寄りで買う株を選ぶ手がかりを探すため）",
                       "since": JB.J53_START,
                       "progress": f"記録 {n53}件（{JB.J53_GOAL}件で1回だけ判定）"})
    if jb and not jb.get("verdict_j54q1"):      # 🆕 2026-12-17 J54（同じ記録の early_tv の欄・引けまでそろったものを数える）
        import j10b_records as JB
        n54 = len(JB.j54_records({"records": [r for r in jb.get("records") or [] if isinstance(r, dict) and r.get("date")]}))
        verify.append({"cat": "jp", "name": "朝の売買代金がふだんの何倍のとき、引けまで上げ続け、前の日より高く引けるか",
                       "what": "寄りから9時30分までの売買代金が、ふだんの1日の売買代金のどれくらいかを記録し、同じ朝の中で、"
                               "多い株と少ない株・朝に上げた株の中の多い株と少ない株で、9時30分から引けまでの値動きと、"
                               "前の日より高く引けた割合を比べています（朝の勢いが引けまで続く株を見分ける手がかりを探すため）",
                       "since": JB.J54_START,
                       "progress": f"引けまでそろった記録 {n54}件（{JB.J54_GOAL}件で1回だけ判定）"})
    if jb and not jb.get("verdict_j59q1"):      # 🆕 2026-12-21 J59（同じ記録の early_prev の欄・引けまでそろったものを数える）
        import j10b_records as JB
        n59 = len(JB.j59_records({"records": [r for r in jb.get("records") or [] if isinstance(r, dict) and r.get("date")]}))
        verify.append({"cat": "jp", "name": "朝の売買代金が前の日の何％のとき、引けまで上がり続けるか・下がり続けるか",
                       "what": "寄りから9時30分までの売買代金が、前の日1日の売買代金の何％にあたるかを記録し、同じ朝の中で、"
                               "朝に上げた株・朝に下げた株それぞれについて、割合の多い株と少ない株の9時30分から引けまでの値動きを"
                               "比べています（朝の勢いが引けまで続くか、戻るかを見分ける手がかりを探すため）",
                       "since": JB.J59_START,
                       "progress": f"引けまでそろった記録 {n59}件（{JB.J59_GOAL}件で1回だけ判定）"})
    jr = _load(p(J46_RSS))
    if jr and not jr.get("verdict"):             # 🆕 2026-10-22 J46R（手元の PC が RSS で取って送る・記録が届いてから出す）
        started = bool(jr and jr.get("start"))
        verify.append({"cat": "jp", "name": "寄り付きの前の注文の多さ（流動性の高い約400銘柄を自動で記録）",
                       "what": "上と同じ問いを、取引の多い約400銘柄で毎朝自動に記録して確かめます"
                               "（記録が早くたまるよう、手元のパソコンで朝9時前と9時30分の値を取っています）",
                       "since": (jr or {}).get("start") or "",
                       "progress": (f"記録 {len(jr.get('records') or [])}件・{len(jr.get('days') or {})}営業日"
                                    "（1000件以上かつ20営業日以上で1回だけ判定）" if started
                                    else "登録済み・手元のパソコンで自動の記録の試運転中")})

    a = _load(p(AUTO_FWD))
    if not _ea_paused(root) and not (a and (a.get("verdicts") or {}).get("AT3")):
        dates = ((a.get("fwd_start"), a.get("cut_end"), a.get("decide_on")) if a and a.get("cut_end")
                 else (_ea_dates(root) or _ea_dates(os.path.dirname(os.path.abspath(__file__)))))
        n = ((a or {}).get("summary") or {}).get("n", 0)
        when = (f"{_md(dates[1])}までに届いた合図を数え、{_md(dates[2])}以降に1回だけ判定" if dates
                else "1か月のあいだに届いた合図を数え、そのあと1回だけ判定")
        verify.append({"cat": "all", "name": "4時間足の合図を、練習用の口座で自動に建てる",
                       "what": "メールで届く4時間足の合図どおりに、練習用の口座（デモ口座）で自動に注文を出し、"
                               "実際の約定の値・費用・届くまでの遅れで、記録上の成績とどれだけずれるかを確かめています",
                       "since": dates[0] if dates else "",
                       "progress": f"{n}回（{when}）"})

    ep = _load(p(EYE_FWD))          # 🆕 2026-11-15 ME（回数だけ・損益は持たない）
    if ep and not (ep.get("verdict") or V.retired(EYE_FWD, "ME")):      # 2026-12-22 終了（オーナー）
        verify.append({"cat": "all", "name": "人が目で選んだ三角持ち合い・フラッグを、練習用の口座で記録する",
                       "what": "機械が見つけた三角持ち合いとフラッグは、でたらめに入るのと変わりませんでした。"
                               "そこで、人が目で選んだ形だけを練習用の口座（デモ口座）で注文して記録し、費用を引いてもプラスになるか、"
                               "同じ時刻のでたらめな足より良いかを、登録した日より後の取引だけで確かめています（記録だけで、取引の決まりではありません）",
                       "since": ep.get("since") or "",
                       "progress": f"{int(ep.get('n') or 0)}回（{int(ep.get('interim_at') or 100)}回で途中の確かめ・{int(ep.get('goal') or 200)}回で判定）"})

    cf = _load(p(CAL_FWD))
    cal_start = (cf or {}).get("fwd_start") or _const(root, "calendar_forward.py", "FWD_START") \
        or _const(os.path.dirname(os.path.abspath(__file__)), "calendar_forward.py", "FWD_START")
    if cal_start:
        every = (cf or {}).get("goal") or 36
        names = {"Q1": "米国", "Q3": "日本"}
        stopped = set(((cf or {}).get("verdicts") or {}).keys())
        live = [q for q in ("Q1", "Q3") if q not in stopped]
        if live:
            cnt = {q: sum(1 for t in (cf or {}).get("trades") or [] if t.get("c") == q) for q in live}
            prog = "・".join(f"{names[q]} {cnt[q]}回" for q in live)
            try:
                nxt = datetime.date.fromisoformat(cal_start).month % 12 + 1
                first = "" if any(cnt.values()) else f"。最初の記録は{nxt}月上旬"
            except ValueError:
                first = ""
            verify.append({"cat": "index", "name": "株価指数の月末月初（" + "・".join(names[q] for q in live) + "）",
                           "what": "月の変わり目の数日は株価指数が上がりやすい、という論文の癖（過去のデータでは傾向あり）が、"
                                   "登録した日より後の新しい月でも、売り買いの費用と持ち越しの金利を引いて崩れていないかを見張っています",
                           "since": cal_start,
                           "progress": f"{prog}。{every}回ごとに、費用を引いた平均がマイナスなら止めます（月に1回なので時間がかかります{first}）"
                                       + (f"。日本は夏（7・8・9月）がほかの月より弱いかも別に見張っています（夏は枚数を減らす決まりの候補・"
                                          f"夏 {int(((cf or {}).get('progress') or {}).get('Q3S') or 0)}回・9回ごとに見張り・18回で判定）"
                                          if "Q3" in live and "Q3S" not in stopped else "")})

    sw = _load(p(SW2_FWD))
    if sw:
        live = [a for a in (sw.get("titles") or {}) if a not in (sw.get("verdicts") or {}) and not V.retired(SW2_FWD, a)]
        if live:
            prog = sw.get("progress") or {}
            verify.append({"cat": "all", "name": f"サイトのシグナルを、銘柄ごとに損切りと利確の幅を決め直した形（{len(live)}区画）",
                           "what": "サイトのシグナルを人が見て売買する研究は終えることにしました。その前に、銘柄ごと・条件ごとに分け、"
                                   "損切りと利確の幅や重要指標の前に入るかを過去のデータで選び直したところ、後ろの期間でプラスだった区画が"
                                   "95ありました。ただし向きを逆にした比べ物でもプラスの区画が同じくらい出たので、偶然の可能性が高いと見ています。"
                                   "登録した日より後のシグナルだけで、売り買いの費用を引いてもプラスかを数えています（紙の上の記録だけです）",
                           "since": (sw.get("fwd_start") or "")[:10],
                           "progress": f"数えた取引 {sum(prog.values())}回・判定が出た区画 {len(sw.get('verdicts') or {})}。"
                                       f"区画ごとに{sw.get('goal') or 30}回で1回だけ判定し、{sw.get('deadline') or '2027-12-31'}までに届かなければ止めます"})

    nn = _load(p(NYN_FWD))
    if nn and "A" not in (nn.get("verdicts") or {}) and not V.retired(NYN_FWD, "A"):
        verify.append({"cat": "index", "name": "米国のナスダック100を、夜のあいだだけ持つ",
                       "what": "ニューヨークの取引が終わる時に買い、次の取引日が始まる時に売る形です。夜のあいだに3％下がったら、そこで損切りします。"
                               "過去の約28年では、損切りなしで費用を引いてもプラスでしたが、"
                               "ずっと持っているだけのほうが大きく増えていました。登録した日より後の晩だけで、費用を引いてもプラスかを"
                               "数えています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": nn.get("fwd_start") or "",
                       "progress": f"数えた晩 {(nn.get('progress') or {}).get('A') or 0}回。{nn.get('goal') or 750}回そろったら1回だけ判定します（約3年かかります）"})

    lu = _load(p(LN3_FWD))
    if lu and "U" not in (lu.get("verdicts") or {}) and not V.retired(LN3_FWD, "U"):
        verify.append({"cat": "index", "name": "ロンドンが下げ、米国が上げている日に、日経平均の先物を買う",
                       "what": "ロンドンの株が前の日より下がって終わり、その時に米国の株が前の日より上がっていたら、日経平均の先物を買い、"
                               "次の東京の取引日の朝8時45分に売る形です。買った値段から3％下がったら、そこで損切りします。過去の約8年では"
                               "費用を引いてもプラスでしたが、偶然でも起こりうる大きさでした。登録した日より後だけで、費用を引いてもプラスかを"
                               "数えています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": lu.get("fwd_start") or "",
                       "progress": f"数えた回 {(lu.get('progress') or {}).get('U') or 0}回。{lu.get('goal') or 150}回そろったら1回だけ判定します（約5年かかります）"})

    bd = _load(p(LN4_FWD))
    if bd and "D" not in (bd.get("verdicts") or {}) and not V.retired(LN4_FWD, "D"):
        verify.append({"cat": "index", "name": "ロンドンも米国も下げている日に、日経平均の先物を買う",
                       "what": "ロンドンの株が前の日より下がって終わり、ニューヨークの取引が終わる少し前にも米国の株が前の日より下がっていたら、"
                               "日経平均の先物を買い、次の東京の取引日の朝8時45分に売る形です。買った値段から3％下がったら、そこで損切りします。"
                               "過去の約8年では費用を引いてもプラスでしたが、小さく、偶然でも起こりうる大きさでした。登録した日より後だけで、"
                               "費用を引いてもプラスかを数えています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": bd.get("fwd_start") or "",
                       "progress": f"数えた回 {(bd.get('progress') or {}).get('D') or 0}回。{bd.get('goal') or 300}回そろったら1回だけ判定します（約5年かかります）"})

    lo = _load(p(LN5_FWD))
    if lo and "S" not in (lo.get("verdicts") or {}) and not V.retired(LN5_FWD, "S"):
        verify.append({"cat": "index", "name": "ロンドンだけ上げて米国が下げている日に、日経平均の先物を売る",
                       "what": "ロンドンの株が前の日より上がって終わり、ニューヨークの午後2時に米国の株が前の日より下がっていたら、"
                               "日経平均の先物を売り、次の東京の取引日の朝9時に買い戻す形です。売った値段から3％上がったら、そこで損切りします。"
                               "過去の約8年では費用を引いてもプラスでしたが、小さく、偶然でも起こりうる大きさでした。登録した日より後だけで、"
                               "費用を引いてもプラスかを数えています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": lo.get("fwd_start") or "",
                       "progress": f"数えた回 {(lo.get('progress') or {}).get('S') or 0}回。{lo.get('goal') or 150}回そろったら1回だけ判定します（約4年半かかります）"})

    rb = _load(p(REBAL_FWD))
    if rb and "Q1" not in (rb.get("verdicts") or {}) and not V.retired(REBAL_FWD, "Q1"):
        n = (rb.get("progress") or {}).get("Q1") or 0
        goal = rb.get("goal") or 36
        verify.append({"cat": "index", "name": "月末に、その月に株と債券のどちらが上がったかで米国の株価指数を売り買いする",
                       "what": "大きな年金は、月末に株と債券の割合を元に戻す売買をします。その逆に立つ形です。その月に米国の株価指数"
                               "（S&P500）が米国債より上がっていたら、月の最後の取引日の4日前に売り、下がっていたら買い、"
                               "月の最後の取引日に手じまいます。登録した日より後の月だけで、売り買いの費用を引いてもプラスかを"
                               "数えています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": (rb.get("fwd_start") or "")[:7],
                       "progress": f"数えた月 {n}か月" + ("" if n else "（最初の記録は2027年1月上旬）")
                                   + f"。{goal}か月そろったら1回だけ判定します（月に1回なので3年かかります）"})

    ci = _load(p(CIF_FWD))
    if ci and "M" not in (ci.get("verdicts") or {}) and not V.retired(CIF_FWD, "M"):
        n = (ci.get("progress") or {}).get("M") or 0
        every = ci.get("goal") or 36
        verify.append({"cat": "all", "name": "金利の高い通貨と、いろいろな国の株価指数を半分ずつ持ち続ける",
                       "what": "円を売ってドル・ユーロ・ポンド・豪ドルを買う形（金利の差を受け取る持ち方）と、日本・米国・ドイツ・英国の"
                               "6つの株価指数を買う形を半分ずつ持ち、月に1回だけ比率を戻します。月末にVIX（市場の不安の大きさを表す数字）が"
                               "30を超えていたら、次の1か月は休みます。登録した日より後の月でも、売り買いの費用などを引いて崩れていないかを"
                               "見張っています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": ci.get("fwd_start") or "",
                       "progress": f"数えた月 {n}か月" + ("" if n else "（最初の記録は2027年2月上旬）")
                                   + f"。{every}か月ごとに、費用を引いた増え方がマイナスなら止めます（月に1回なので時間がかかります）"})

    rs = _load(p(REBS_FWD))
    if rs and "Q1S" not in (rs.get("verdicts") or {}) and not V.retired(REBS_FWD, "Q1S"):
        n = (rs.get("progress") or {}).get("Q1S") or 0
        goal = rs.get("goal") or 36
        verify.append({"cat": "index", "name": "月末に、その月に株と債券のどちらが上がったかで米国の株価指数を売り買いする",
                       "what": "大きな年金は、月末に株と債券の割合を元に戻す売買をします。その逆に立つ形です。その月に米国の株価指数"
                               "（S&P500）が米国債より上がっていたら、月の最後の取引日の4日前に売り、下がっていたら買い、"
                               "月の最後の取引日に手じまいます。入った値段から5％逆に動いたら、そこで損切りします。登録した日より後の月だけで、売り買いの費用を引いてもプラスかを"
                               "数えています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": (rs.get("fwd_start") or "")[:7],
                       "progress": f"数えた月 {n}か月" + ("" if n else "（最初の記録は2027年1月上旬）")
                                   + f"。{goal}か月そろったら1回だけ判定します（月に1回なので3年かかります）"})

    bm = _load(p(BOND_FWD))
    if bm and "M" not in (bm.get("verdicts") or {}) and not V.retired(BOND_FWD, "M"):
        n = (bm.get("progress") or {}).get("M") or 0
        goal = bm.get("goal") or 48
        verify.append({"cat": "all", "name": "月の最後の5取引日だけ、米国債を買って持つ",
                       "what": "月末には、債券の指数に合わせて運用する会社が米国債を買うと言われています。その前に買っておく形です。"
                               "月の最後の取引日の5取引日前に、7〜10年の米国債に投資する上場投信を買い、最後の取引日に売ります。"
                               "入った値段から3％下がったら、そこで損切りします。過去のデータではプラスでしたが、偶然と区別できませんでした。"
                               "登録した日より後の月だけで、売り買いの費用を引いてもプラスかを"
                               "数えています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": (bm.get("fwd_start") or "")[:7],
                       "progress": f"数えた月 {n}か月" + ("" if n else "（最初の記録は2027年1月上旬）")
                                   + f"。{goal}か月そろったら1回だけ判定します（月に1回なので4年かかります）"})

    cs = _load(p(CIS_FWD))
    if cs and "MS" not in (cs.get("verdicts") or {}) and not V.retired(CIS_FWD, "MS"):
        n = (cs.get("progress") or {}).get("MS") or 0
        every = cs.get("goal") or 36
        verify.append({"cat": "all", "name": "金利の高い通貨と、いろいろな国の株価指数を半分ずつ持ち続ける",
                       "what": "円を売ってドル・ユーロ・ポンド・豪ドルを買う形（金利の差を受け取る持ち方）と、日本・米国・ドイツ・英国の"
                               "6つの株価指数を買う形を半分ずつ持ち、月に1回だけ比率を戻します。月末にVIX（市場の不安の大きさを表す数字）が"
                               "30を超えていたら、次の1か月は休みます。どれかが月の初めから15％下がったら、それだけ損切りします。登録した日より後の月でも、売り買いの費用などを引いて崩れていないかを"
                               "見張っています（紙の上の記録だけで、取引の決まりではありません）",
                       "since": cs.get("fwd_start") or "",
                       "progress": f"数えた月 {n}か月" + ("" if n else "（最初の記録は2027年2月上旬）")
                                   + f"。{every}か月ごとに、費用を引いた増え方がマイナスなら止めます（月に1回なので時間がかかります）"})

    c = _load(p(COMBO_FWD))
    if c and not V.retired(COMBO_FWD, "CF1"):        # 🆕 2026-12-15 研究の入れ替えで終了（検証済みリストへ）
        r = c.get("result") or {}
        cps = r.get("checkpoints") or {}
        nxt = next((k for k in (50, 100, 150) if str(k) not in cps and k not in cps), None)
        if nxt is not None:
            n = (r.get("now") or {}).get("n", 0)
            verify.append({"cat": "all", "name": "過去の確かめで向きだけ残った組み合わせ",
                           "what": "一目均衡表（いちもくきんこうひょう：トレンドの向きを見る指標）と、ボリンジャーバンド"
                                   "（値動きのふだんの幅を表す線）の下の線、値動きを追いかける損切りの組み合わせが、"
                                   "新しいデータでも同じ向きに残るかを見ています",
                           "since": "2026-09-28",
                           "progress": f"{n}件（次の区切りは{nxt}件。1年に30件ほどなので時間がかかります）"})

    reg = _load(p("method-lab-registry.json"))       # 🆕 2026-11-17 毎日の新しい方法（1つ入れて1つ外す）
    lab = _load(p("method-lab.json"))
    if reg or lab:
        ms = (reg or {}).get("methods") or []
        live = [x for x in ms if x.get("status") in ("tracking", "promoted")]
        culled = len((reg or {}).get("culls") or [])
        tried = len((lab or {}).get("tested_ids") or (lab or {}).get("tested") or [])
        verify.append({"cat": "all", "name": "毎日の新しい方法（日足の売買の決まり）",
                       "what": "毎日、監視している18銘柄の日足で新しい売買の決まりを200通り試し、過去の確かめ8つ（時代・銘柄・"
                               "似た別の市場・2018年からの年など）を全部通ったものを全部登録して、登録した日より後のシグナルだけで"
                               "採点しています。登録した数だけ（少なくとも1つ）、研究中の中で成績がいちばん悪いものから外します",
                       "since": "2026-11-18",
                       "progress": f"{len(live)}本を前向きで採点中・これまでに試した形 {tried}通り・入れ替えで外したもの {culled}本"
                                   "（それぞれ前向き80回ごとに判定）"})

    verify.append({"cat": "all", "kind": "tracker", "name": "シグナルが出た場面の条件（仮説）の採点",
                   "what": "どんな場面で出たシグナルなら勝ちやすいか（負けやすいか）を仮説として登録し、登録した日より後のシグナルだけで採点しています",
                   "since": "", "progress": f"{m['n_active']}本を採点中（くわしくは下の②）"})
    if m["exits"]:
        verify.append({"cat": "all", "name": "利確と損切りの置き方", "what": "利確と損切りの置き方を変えると成績がどう変わるかを、登録した日より後のデータで確かめています",
                       "since": "", "progress": f"{len(m['exits'])}件（くわしくは下の③）"})
    if m["env"]:
        verify.append({"cat": "all", "name": "相場の環境の統計", "what": "シグナルが効いたとき・効かなかったときの相場の環境を、毎月同じ物差しで数え直しています",
                       "since": "", "progress": "毎月2日に数え直し（くわしくは下の④）"})

    # 🔁 2026-11-20 J9（株主優待）の「準備中」も外した（J-Quants の数で数える研究・相談メモ⑪ の D）
    return {"verify": verify, "research": research}


def _study_list(rows):
    out = ['<ul class="rm-list">']
    for r in rows:
        since = f"{_e(r['since'])} から・" if r.get("since") else ""
        out.append(f'<li><strong>{_e(r["name"])}</strong>：{_e(r["what"])}'
                   f'<br><span class="rm-sub">{since}{_e(r["progress"])}</span></li>')
    out.append("</ul>")
    return "".join(out)


def _e(s):
    return html.escape(str(s), quote=True)


def _progress(n, goal):
    if not goal:
        return f"{n}回"
    pct = max(0, min(100, round(100 * n / goal))) if goal else 0
    return (f'<div class="rm-prog"><span>{n}回／次の判定 {goal}回</span>'
            f'<div class="rm-bar"><i style="width:{pct}%"></i></div></div>')


RECENT_DAYS = 30   # 「最近始めた検証」に出す範囲（仮説の基準日から数えて）


def recent_rows(m):
    """直近 RECENT_DAYS 日に登録した仮説（テーマをまたいで新しい順）。基準日が読めなければ出さない。"""
    try:
        base = datetime.date.fromisoformat(str(m.get("asof"))[:10])
    except ValueError:
        return []
    since = (base - datetime.timedelta(days=RECENT_DAYS)).isoformat()
    rows = [r for th in m["themes"] for r in th["rows"] if r["registered"] >= since]
    return sorted(rows, key=lambda r: (r["registered"], r["id"] or ""), reverse=True)


def _studies_html(root, m):
    st = m.get("studies") or collect_studies(root, m)
    priv = ('<p class="rm-sub" style="margin:6px 0 0">このほかに、手元だけで進めている研究があります'
            '（個人の取引の記録や、外に出せないデータを使うため、ここには載せていません）。</p>')
    # ⚠️ f-string の {} の中にバックスラッシュを書かない＝Actions の Python 3.11 では構文エラーになり、
    #    成績ページの地図とトップの研究の帯が黙って消える（2026-10-01 実際に発生）。先に変数へ出す。
    research = _study_list(st["research"]) if st["research"] else '<p class="rm-desc">いまはありません。</p>'
    return ('<h3>📋 研究中・検証中の一覧</h3>'
            '<p class="rm-desc">いま進めている研究を短く並べました。判定が出たものは一覧から外れます。くわしい中身はこの下の①〜④にあります。'
            '日本株・為替・株価指数などの市場ごとに分けた一覧は <a href="research-list.html">📋 いま検証中の一覧</a> にあります。</p>'
            f'<div class="rm-card"><strong>🧪 検証中</strong>（登録した日より後のデータで数えていて、判定はまだ）{_study_list(st["verify"])}</div>'
            f'<div class="rm-card"><strong>🔬 研究中</strong>（数える前の準備・データを集めている途中）'
            f'{research}{priv}</div>')


def build_pane(root=".", model=None):
    m = model if model is not None else collect(root)
    parts = [f"""
<div class="tab-pane" id="pane-map">
  <style>
    .rm-lead{{background:#ddf4ff;border:1px solid #54aeff66;border-radius:8px;padding:14px 16px;font-size:.92rem;line-height:1.75;margin-bottom:18px}}
    .rm-sum{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:0 0 22px}}
    .rm-sum div{{border:1px solid #d0d7de;border-radius:8px;padding:10px 12px;background:#fff}}
    .rm-sum b{{display:block;font-size:1.35rem;color:#0969da}}
    .rm-sum span{{font-size:.82rem;color:#57606a}}
    .rm-theme{{margin:22px 0 6px}}
    .rm-desc{{font-size:.86rem;color:#57606a;margin:0 0 8px;line-height:1.7}}
    .rm-prog span{{font-size:.8rem;white-space:nowrap}}
    .rm-bar{{height:6px;background:#eaeef2;border-radius:3px;margin-top:4px;min-width:90px}}
    .rm-bar i{{display:block;height:6px;background:#0969da;border-radius:3px}}
    .rm-new{{color:#8250df;font-weight:700}} .rm-cand{{color:#9a6700;font-weight:700}} .rm-done{{color:#1a7f37;font-weight:700}} .rm-wait{{color:#bc4c00;font-weight:700}}
    .rm-sub{{font-size:.78rem;color:#8b949e}}
    .rm-det{{border:1px solid #d0d7de;border-radius:8px;padding:10px 14px;margin:0 0 10px;background:#fff}}
    .rm-det summary{{cursor:pointer;font-size:.93rem;line-height:1.6}}
    body.dark .rm-det{{background:#161b22;border-color:#30363d}}
    @media (max-width:640px){{
      .rm-t,.rm-t tbody,.rm-t tr,.rm-t td{{display:block;width:auto}}
      .rm-t tr:first-child{{display:none}}
      .rm-t tr{{border-top:1px solid #d0d7de;padding:8px 2px}}
      .rm-t td{{border:0;padding:3px 4px;white-space:normal!important}}
      .rm-t td[data-l]::before{{content:attr(data-l) "："; color:#8b949e;font-size:.78rem}}
      .rm-t td[data-l] .rm-prog{{display:inline-block;vertical-align:top;min-width:60%}}
      .rm-det{{padding:8px 10px}}
    }}
    .rm-card{{border:1px solid #d0d7de;border-radius:8px;padding:12px 14px;margin:0 0 12px;background:#fff}}
    .rm-list{{margin:8px 0 4px;padding-left:20px;font-size:.9rem;line-height:1.7}} .rm-list li{{margin:0 0 8px}}
    body.dark .rm-lead{{background:#0d1a2b;border-color:#388bfd66}}
    body.dark .rm-sum div,body.dark .rm-card{{background:#161b22;border-color:#30363d}}
    body.dark .rm-sum b{{color:#58a6ff}} body.dark .rm-desc,body.dark .rm-sum span{{color:#8b949e}}
    body.dark .rm-bar{{background:#30363d}} body.dark .rm-bar i{{background:#58a6ff}}
  </style>
  <h2>🗺️ いま検証中のこと</h2>
  <div class="rm-lead">
    当サイトが<strong>いま何を確かめているか</strong>を1か所にまとめた一覧です。新しい検証を始めると自動でここに加わり、
    終わると下の「終わった検証」へ移ります（仮説の一覧の基準日：{_e(m['asof'] or '—')}）。<br>
    どの検証も、<strong>登録した日より後に出たシグナルだけ</strong>で採点します。登録した条件と日付は記録に残し、あとから都合のよい条件に選び直さないきまりにしています。
    ここに並ぶ仮説は過去のデータを見て見つけた条件なので、偶然よく見えただけのものも多く含まれ、大半は判定で外れます。
    条件がめったに起きない仮説は、判定までに何か月〜何年もかかります。判定の前に途中の数字だけで結論を出さないのが、この研究のきまりです。
    確かめ方のきまりと数字の読み方は、<a href="guide-how-we-research.html">🧭 はじめての方へ</a>で説明しています。
  </div>
  <div class="rm-sum">
    <div><b>{m['n_active']}本</b><span>前向きに追っている仮説</span></div>
    <div><b>{len(m['exits'])}件</b><span>出口（利確・損切り）の研究</span></div>
    <div><b>{(m['env'] or {}).get('cells', 0)}区分</b><span>毎月数え直す相場の環境</span></div>
    <div><b>{len(m['ended'])}本</b><span>終わった検証（記録は残す）</span></div>
  </div>
  {_studies_html(root, m)}
  <h3>① 定期的に回している研究</h3>
  <div class="scroll-x"><table class="rm-t"><tr><th>研究</th><th>いつ</th><th>何をしているか</th></tr>"""]
    for name, when, what, href, link in ROUTINES:
        a = f' <a href="{_e(href)}">{_e(link)} →</a>' if href else ""
        parts.append(f'<tr><td><strong>{_e(name)}</strong></td><td data-l="いつ" style="white-space:nowrap">{_e(when)}</td><td>{_e(what)}{a}</td></tr>')
    parts.append("</table></div>")

    parts.append('<h3 style="margin-top:28px">② 仮説の前向きの採点</h3>'
                 '<p class="rm-desc">「どんな場面で出たシグナルか」を仮説として登録し、その場面のシグナルが'
                 '「勝ちやすいか（記録上の損益の平均がプラスか）」「負けやすいか（マイナスか）」を確かめています。'
                 '売買のタイミングや銘柄を示すものではありません。'
                 '決まった件数がたまるごとに判定し、基準を2回続けて満たすと昇格、反対の結果が出ると終わりになります。'
                 '成績の数字は <a href="#banzuke">🏆 エッジ番付</a> のタブで見られます。</p>')
    explained = set()      # 🆕 2026-11-27 説明した用語（②・③・⑤のどこで初めて出ても、その表の前で1回だけ説明する）
    note = _terms_note(" ".join(r["name"] for th in m["themes"] for r in th["rows"]), explained)
    if note:
        parts.append(note)
    head = "<tr><th>仮説（どんな場面のシグナルか）</th><th>確かめていること</th><th>段階</th><th>登録した日より後の件数</th></tr>"

    def table(rows):
        out = [f'<div class="scroll-x"><table class="rm-t">{head}']
        for r in rows:
            pair = (f'<br><span class="rm-sub">対になる仮説「{_e(r["pair_name"])}」と並べて、差を見ます</span>'
                    if r["pair_name"] else "")
            if r.get("note"):
                pair += f'<br><span class="rm-sub">⚠️ {_e(r["note"])}</span>'
            out.append(
                f'<tr><td><strong>{_e(r["name"])}</strong>{pair}'
                f'<br><span class="rm-sub">登録 {_e(r["registered"])}</span> <span class="meta-line rm-sub">{_e(r["id"])}</span></td>'
                f'<td data-l="確かめていること">{_e(r["question"])}</td>'
                f'<td data-l="段階"><span class="rm-{r["stage_key"]}">{_e(r["stage"])}</span></td>'
                f'<td data-l="件数">{_progress(r["n"], r["checkpoint"])}</td></tr>')
        out.append("</table></div>")
        return "".join(out)

    recent = recent_rows(m)
    if recent:
        parts.append(f'<h4 class="rm-theme">🆕 最近始めた検証（直近{RECENT_DAYS}日に登録・{len(recent)}本）</h4>'
                     + table(recent))
    parts.append('<h4 class="rm-theme">📂 テーマ別の一覧（すべての仮説・クリックで開く）</h4>')
    for th in m["themes"]:
        cnt = {k: sum(1 for r in th["rows"] if r["stage_key"] == k) for k in ("done", "cand", "new")}
        extra = "・".join(f"{lab}{cnt[k]}本" for k, lab in (("done", "基準を満たした"), ("cand", "過去のデータの確認を通過"),
                                                              ("new", "集計待ち")) if cnt[k])
        parts.append(f'<details class="rm-det"><summary><strong>{_e(th["title"])}</strong>（{len(th["rows"])}本'
                     f'{"：" + extra if extra else ""}）</summary>'
                     f'<p class="rm-desc" style="margin-top:8px">{_e(th["desc"])}</p>{table(th["rows"])}</details>')

    parts.append('<h3 style="margin-top:28px">③ 出口（利確・損切り）の研究</h3>'
                 '<p class="rm-desc">入るところは同じでも、利確と損切りの置き方で成績は変わります。'
                 '過去のデータでよさそう（または悪そう）に見えた置き方を登録し、その後のデータでも同じかを確かめています。'
                 '組み合わせをたくさん試したぶん、偶然よく見えただけの可能性があるので、判定は100件たまってからです。'
                 '「いまの方式」とは、このサイトがシグナルの記録を採点するときに使っている決まった置き方で、'
                 '損切りをATR（値動きの平均的な幅）の1.5倍、利確を2.0倍の位置に置きます。</p>')
    note = _terms_note(" ".join(x["title"] + " " + x["note"] + " " + " ".join(r["desc"] for r in x["rows"])
                                for x in m["exits"]), explained)
    if note:
        parts.append(note)
    if not m["exits"]:
        parts.append('<p class="rm-desc">いま前向きに確かめている出口の研究はありません。</p>')
    for x in m["exits"]:
        rows = "".join(f'<tr><td>{_e(r["desc"])}</td><td data-l="件数">{_progress(r["n"], r["goal"])}</td>'
                       f'<td data-l="状態">{_e(r["state"])}</td></tr>'
                       for r in x["rows"])
        table = (f'<div class="scroll-x"><table class="rm-t"><tr><th>比べていること</th><th>登録した日より後の件数</th><th>状態</th></tr>'
                 f'{rows}</table></div>')
        if len(x["rows"]) > 4:
            table = (f'<details><summary style="cursor:pointer;font-size:.88rem;color:#0969da">'
                     f'{len(x["rows"])}通りの中身を開く</summary>{table}</details>')
        parts.append(f'<div class="rm-card"><strong>{_e(x["title"])}</strong>'
                     f'<br><span class="rm-sub">登録 {_e(x["registered"] or "—")}</span>'
                     f'<p class="rm-desc" style="margin-top:6px">{_e(x["note"])}</p>{table}</div>')

    env = m["env"]
    parts.append('<h3 style="margin-top:28px">④ 相場の環境の統計（毎月）</h3>')
    if env:
        notable = ("".join(f"<li>{_e(s)}</li>" for s in env["notable"]) if env["notable"]
                   else "<li>目立った差のある区分はありませんでした。</li>")
        parts.append(
            f'<div class="rm-card"><p class="rm-desc" style="margin:0">シグナルが出たときの相場の環境'
            f'（警戒の度合い・市場の不安の大きさ・トレンドの強さ・ニュースの多さ・ファンダの見立てなど）を'
            f'{env["cells"]}の区分に分け、区分ごとに勝ちやすさが平均と違うかを数えています。'
            f'前回は {_e(env["asof"])} に、{_e(env["first"])}〜{_e(env["last"])} のシグナル {env["n"]:,}件で数えました。'
            f'次回は {_e(env["next"] or "来月2日")} の予定です。</p>'
            f'<p class="rm-desc" style="margin:8px 0 2px">前回、差がありそうだった区分：</p><ul class="rm-desc">{notable}</ul>'
            f'<p class="rm-desc" style="margin:0">差がありそうな区分は、偶然の可能性があるので②の仮説として登録し、'
            f'その後のデータで確かめています。</p></div>')
    else:
        parts.append('<p class="rm-desc">まだ集計がありません（毎月2日に数えます）。</p>')

    if m["ended"]:
        # 🔁 2026-12-15 オーナー「シグナル品質トラッキングの内容も検証済みのものは外して更新していってください」＝成績のページには
        #    終わった検証の一覧を載せず、理由ごとの本数と、検証中リスト（市場ごとの「⏹ 検証済みリストへ移したもの」）へのリンクだけ
        counts, total = T.ended_counts(m["ended"])
        parts.append(
            f'<h3 style="margin-top:28px">⑤ 終わった検証（{total}本）＝検証済みリストへ移しました</h3>'
            f'<p class="rm-desc">{_e("・".join(f"{w} {n}本" for w, n in counts))}。'
            '思ったとおりにならなかった検証も消さずに、<a href="research-list.html">📋 いま検証中の一覧</a> の市場ごとの'
            '「⏹ 検証済みリストへ移したもの」に、理由と登録したあとの成績の数字と一緒に残しています。</p>')

    parts.append('<p style="font-size:.82rem;color:#8b949e;margin-top:22px">'
                 '※ この一覧は研究の進み具合の記録です。「基準を満たした」仮説も、特定の取引や銘柄の売買をすすめるものではありません。'
                 '採点は、シグナルを決まったルールで機械的に記録した仮想の結果で、実際の取引ではありません'
                 '（手数料や価格の滑りなど、実際の取引で生じる差は十分には反映されていません）。'
                 '過去や途中の成績は、これからの成績を約束するものではありません。投資の判断はご自身の責任でお願いします。</p>\n</div>')
    return "\n".join(parts)


# ---------------------------------------------------------------- 検証中リスト（市場ごとに仕分けた公開ページ）
# 🆕 2026-10-07 オーナー「これまで検証中のものはすべて検証中リストに入れてサイトに公開…日本株・FX で分けて見やすく」
# 成績ページの「🗺️ いま検証中のこと」と同じデータ（collect／collect_studies）から、市場ごとに並べ直した別ページを作る。
# generate_track_record_page.py が track-record.html と一緒に書き出す（technical-alerts が4時間ごとに commit）。
LIST_CSS = """
body{margin:0;background:#fff;color:#1f2328;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Hiragino Sans","Noto Sans JP",sans-serif;line-height:1.7}
main{max-width:1000px;margin:0 auto;padding:0 16px 40px}
h1{font-size:1.5rem;margin:18px 0 8px} h2{font-size:1.25rem;margin:34px 0 8px;padding-bottom:6px;border-bottom:2px solid #d0d7de}
.page-header{background:#1766d6;color:#fff;border-radius:14px;padding:26px 28px;margin:14px 0 16px} .page-header h1{margin:0 0 10px} .page-desc{font-size:.95rem}
.crumb{font-size:.82rem;color:#57606a;margin:4px 0 0} .crumb a{color:#0969da}
.lead{background:#ddf4ff;border:1px solid #54aeff66;border-radius:8px;padding:14px 16px;font-size:.92rem;margin:12px 0 16px}
.warn{background:#fff8c5;border:1px solid #d4a72c66;border-radius:8px;padding:10px 14px;font-size:.85rem;margin:0 0 16px}
.chips{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin:0 0 8px}
.chips a{display:block;border:1px solid #d0d7de;border-radius:8px;padding:10px 12px;background:#fff;text-decoration:none;color:#1f2328}
.chips b{display:block;font-size:1.3rem;color:#0969da} .chips span{font-size:.82rem;color:#57606a}
.desc{font-size:.88rem;color:#57606a;margin:0 0 10px}
.card{border:1px solid #d0d7de;border-radius:8px;padding:12px 14px;margin:0 0 10px;background:#fff}
.card .sub,.sub{font-size:.8rem;color:#6e7781}
.tag{display:inline-block;font-size:.75rem;border-radius:10px;padding:1px 8px;margin-right:6px;background:#eaeef2;color:#57606a}
.tag.v{background:#dafbe1;color:#1a7f37} .tag.r{background:#fbefff;color:#8250df}
table{border-collapse:collapse;width:100%;font-size:.86rem;background:#fff}
th,td{border-bottom:1px solid #eaeef2;padding:7px 8px;text-align:left;vertical-align:top} th{background:#f6f8fa;font-weight:600}
.scroll-x{overflow-x:auto;border:1px solid #d0d7de;border-radius:8px;margin:6px 0 10px}
.bar{height:6px;background:#eaeef2;border-radius:3px;margin-top:4px;min-width:80px} .bar i{display:block;height:6px;background:#0969da;border-radius:3px}
details{border:1px solid #d0d7de;border-radius:8px;padding:10px 14px;margin:0 0 10px;background:#fff} summary{cursor:pointer}
.none{font-size:.88rem;color:#6e7781;margin:0 0 10px}
footer{border-top:1px solid #d0d7de;margin-top:30px;padding:18px 16px;font-size:.8rem;color:#6e7781;text-align:center}
footer a{color:#57606a}
@media(max-width:640px){td,th{padding:6px} h1{font-size:1.3rem}}
body.dark{background:#0d1117;color:#e6edf3}
body.dark .lead{background:#0d1a2b;border-color:#388bfd66} body.dark .warn{background:#2b2111;border-color:#d4a72c66}
body.dark .chips a,body.dark .card,body.dark details,body.dark table{background:#161b22;border-color:#30363d;color:#e6edf3}
body.dark th{background:#0d1117} body.dark td,body.dark th{border-bottom-color:#21262d}
body.dark h2,body.dark summary{color:#e7edf5} body.dark .crumb,body.dark .sub,body.dark .none,body.dark .warn p{color:#a1adbd!important} body.dark .crumb a,body.dark .desc a,body.dark .sub a{color:#7fb2ff}
body.dark .chips b{color:#58a6ff} body.dark .desc,body.dark .chips span{color:#8b949e} body.dark h2{border-bottom-color:#30363d}
body.dark .bar{background:#30363d} body.dark .bar i{background:#58a6ff} body.dark .tag{background:#21262d;color:#8b949e}
"""


def _list_progress(n, goal):
    if not goal:
        return f"{n}件"
    pct = max(0, min(100, round(100 * n / goal)))
    return f'{n}件／次の判定 {goal}件<div class="bar"><i style="width:{pct}%"></i></div>'


def _list_card(r, tag):
    since = f"{_e(r['since'])} から・" if r.get("since") else ""
    return (f'<div class="card"><span class="tag {tag[0]}">{_e(tag[1])}</span><strong>{_e(r["name"])}</strong>'
            f'<div style="font-size:.9rem;margin-top:4px">{_e(r["what"])}</div>'
            f'<div class="sub" style="margin-top:4px">{since}{_e(r["progress"])}</div></div>')


def _hyp_table(rows):
    out = ['<div class="scroll-x"><table><tr><th>仮説（どんな場面のシグナルか）</th><th>確かめていること</th>'
           '<th>段階</th><th>登録した日より後の件数</th></tr>']
    for r in rows:
        note = f'<br><span class="sub">⚠️ {_e(r["note"])}</span>' if r.get("note") else ""
        out.append(f'<tr><td><strong>{_e(r["name"])}</strong><br><span class="sub">登録 {_e(r["registered"])}</span>{note}</td>'
                   f'<td>{_e(r["question"])}</td><td>{_e(r["stage"])}</td><td>{_list_progress(r["n"], r["checkpoint"])}</td></tr>')
    out.append("</table></div>")
    return "".join(out)


def _times(v):
    return f"{v:+.2f}".replace("-", "−") + "倍"


def fwd_result(f):
    """🆕 2026-12-15 終わった仮説の、登録したあとの成績（やさしい言葉）。成績のページから一覧を外したので、数字はこちらに残す
    （法務チェック：「理由と数字は検証中リストに残しています」を事実にする）。"""
    f = f or {}
    n = f.get("n") or 0
    if not n or f.get("avgR") is None:
        return "登録したあとの決済 0回"
    return (f"登録したあと {n}回・1回あたりの損益は損切りの幅の {_times(f['avgR'])}"
            f"（95％の幅 {_times(f.get('rci_lo') or 0)}〜{_times(f.get('rci_hi') or 0)}）")


def moved_rows(root, m, key):
    """🆕 2026-10-07 検証中リストから検証済みリストへ移したもの（その市場の分）＝見込みなしで止めた前向きの腕
    （verified_list.RETIRED・本当の判定がまだ無いもの）と、採点が終わった仮説（⛔反証・⏹見込みなし）。新しい順"""
    out = []
    for r in V.RETIRED:
        if r.get("cat") != key:
            continue
        data = _load(os.path.join(root, r["src"])) or {}
        if r["id"] in (data.get("verdicts") or {}) or r["id"] in (data.get("marker_verdicts") or {}):
            continue                                # 本当の判定が出た＝判定のほうを検証済みリストに載せる
        lead = "記録する前に終了しました：" if r.get("lead") == "記録する前に終了した" else "入れ替えで終了しました：" if r.get("lead") else "見込みなしで止めました："     # 🆕 2026-12-15 研究の入れ替え
        out.append({"name": r["name"], "why": lead + r["reason"], "on": r["on"], "result": "—"})
    out += [{"name": r["name"], "why": r["why"], "on": r["ended"], "result": r.get("result") or "—"}
            for r in m["ended"] if r.get("market") == key and r.get("status") in ("rejected", "retired")]
    return sorted(out, key=lambda r: r["on"] or "", reverse=True)


def _moved_table(rows):
    out = ['<div class="scroll-x"><table><tr><th>止めたもの</th><th>止めた理由</th><th>止めた日</th><th>登録したあとの成績</th></tr>']
    out += [f'<tr><td>{_e(r["name"])}</td><td>{_e(r["why"])}</td><td>{_e(r["on"] or "記録なし")}</td>'
            f'<td>{_e(r.get("result") or "—")}</td></tr>' for r in rows]
    out.append("</table></div>")
    return "".join(out)


def list_model(root=".", m=None):
    """市場ごとの中身 → {key: {"title", "desc", "studies", "research", "hyps"}}・合計"""
    m = m if m is not None else collect(root)
    st = collect_studies(root, m)
    rows = [r for th in m["themes"] for r in th["rows"]]
    out = {}
    for key, title, desc in MARKETS:
        out[key] = {"title": title, "desc": desc,
                    "studies": [r for r in st["verify"] if r.get("cat") == key and r.get("kind") != "tracker"],
                    "research": [r for r in st["research"] if r.get("cat") == key],
                    "hyps": sorted((r for r in rows if r.get("market") == key),
                                   key=lambda r: (r["registered"], r["id"] or ""), reverse=True),
                    "moved": moved_rows(root, m, key)}
    return {"markets": out, "asof": m.get("asof"), "n_ended": len(m["ended"]), "n_exits": len(m["exits"])}


def build_list_page(root=".", now=None, model=None):
    """検証中リスト（市場ごと）の1ページぶんの HTML。データが欠けても空の節にするだけでページは作る"""
    import apply_site_frame as F
    now = now or datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9)))
    lm = model if model is not None else list_model(root)
    mk = lm["markets"]
    count = {k: len(v["studies"]) + len(v["research"]) + len(v["hyps"]) for k, v in mk.items()}
    chips = "".join(f'<a href="#{k}"><b>{count[k]}件</b><span>{_e(mk[k]["title"])}</span></a>' for k, *_ in MARKETS)
    disclaimer = ('<p data-disclaimer="kinsho-v1" style="font-size:.82rem;color:#6e7781;margin:8px 0 0">⚠️ <b>当サイトは金融商品取引業者ではなく、'
                  '投資助言・代理業の登録もしていません。</b> この一覧は研究の進み具合の記録で、特定の銘柄や取引をすすめるものではありません。'
                  '投資の判断はご自身の責任でお願いします。</p>')
    secs = []
    for key, title, desc in MARKETS:
        v = mk[key]
        body = [f'<h2 id="{key}">{_e(title)}（{count[key]}件）</h2><p class="desc">{_e(desc)}</p>']
        if v["studies"]:
            body += [_list_card(r, ("v", "検証中")) for r in v["studies"]]
        if v["research"]:
            body += [_list_card(r, ("r", "研究中（準備中）")) for r in v["research"]]
        if v["hyps"]:
            label = (f'4時間足のシグナルの仮説（{_e(title.split(" ", 1)[-1])}が対象）'
                     if key != "all" else "4時間足のシグナルの仮説（対象の市場を絞っていないもの）")
            tbl = _hyp_table(v["hyps"])
            if len(v["hyps"]) > 8:
                body.append(f'<details><summary><strong>{label}</strong>：{len(v["hyps"])}本（開く）</summary>{tbl}</details>')
            else:
                body.append(f'<p class="desc" style="margin-top:12px"><strong>{label}</strong>：{len(v["hyps"])}本</p>{tbl}')
        if key == "fx" and not v["studies"]:
            body.append('<p class="none">為替だけを対象にした前向きの確かめは、いまはありません。ロンドン時間の値動きの癖などは'
                        '過去のデータで確かめましたが、売り買いの費用を引くと差が見えなかったので止めています。</p>')
        if not count[key]:
            body.append('<p class="none">いまはありません。</p>')
        if key == "jp":   # 🔁 2026-11-20 J-Quants の数で数えた研究は外した（相談メモ⑪ の D）＝あることだけ書く
            body.append(f'<p class="none">{JP_PRIVATE_NOTE}</p>')
        if v.get("moved"):
            body.append(f'<details><summary>⏹ 検証済みリストへ移したもの：{len(v["moved"])}件（開く）</summary>'
                        f'{_moved_table(v["moved"])}</details>')
        secs.append("".join(body))
    upd = now.strftime("%Y-%m-%d %H:%M")
    names = " ".join(r["name"] for v in mk.values() for r in v["hyps"])
    used = [text for term, text in TERMS if term in names]
    terms = f'<p class="desc">表に出てくる言葉：{_e("／".join(used))}</p>' if used else ""
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>いま検証中の一覧（日本株・為替・株価指数など）｜時短投資ラボ</title>
<meta name="description" content="時短投資ラボがいま確かめている投資の研究を、日本株・為替（FX）・株価指数・金や原油・すべての市場に共通、に分けて並べた一覧です。登録した日より後のデータだけで採点し、判定が出るまで結論を出しません。">
<link rel="canonical" href="https://marketwatch-jp.com/{LIST_PAGE}">
{F.GA4_TAG}
<style>{LIST_CSS}</style>
{F.FRAME_STYLE_TAG}
</head>
<body>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="{F.THEME_BTN_STYLE}">🌙</button>
{F.build_header("🧪 いま検証中の一覧")}
<main>
{F.build_nav("  ", current="track-record.html")}
<p class="crumb"><a href="index.html">ホーム</a> ／ <a href="track-record.html">検証の結果</a> ／ いま検証中の一覧</p>
<div class="page-header"><h1>🧪 いま検証中の一覧（市場ごと）</h1><div class="page-desc">当サイトが<strong>いま確かめている途中</strong>の研究を、市場ごとに並べた一覧です（更新：{upd}）。
どれも<strong>登録した日より後のデータだけ</strong>で数えていて、決めた回数や日数に届くまで結論を出しません。
判定が出たものと、途中で見込みがないとわかったものはこの一覧から外し、各市場の最後の「⏹ 検証済みリストへ移したもの」に理由と一緒に残しています。
仮説の成績や、出口・相場の環境の研究のくわしい中身は <a href="track-record.html#map">検証の結果の「🗺️ いま検証中のこと」</a> にあります。</div></div>
<div class="warn">ここに並ぶのは「確かめている途中」のものです。過去のデータで良さそうに見えただけのものも多く、大半は判定で外れます。
売買のおすすめではありません。{disclaimer}</div>
<div class="chips">{chips}</div>
{terms}
{''.join(secs)}
<p class="sub" style="margin-top:24px">終わった検証（4時間足のシグナルの仮説）：{lm['n_ended']}本（記録は残しています）。仮説の一覧の基準日：{_e(lm['asof'] or '—')}。</p>
<p class="sub">※ 採点は、決まったルールで機械的に記録した仮想の結果で、実際の取引ではありません（手数料や価格の滑りなど、実際の取引で生じる差は十分には反映されていません）。
過去や途中の成績は、これからの成績を約束するものではありません。</p>
</main>
<footer>
<p data-disclaimer="kinsho-v1">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
<p><a href="about.html">運営者情報</a>・<a href="privacy.html">プライバシーポリシー</a>・<a href="contact.html">お問い合わせ</a></p>
</footer>
<script>
function toggleTheme(){{document.body.classList.toggle('dark');var d=document.body.classList.contains('dark');
try{{localStorage.setItem('theme',d?'dark':'light');}}catch(e){{}}document.getElementById('theme-toggle').textContent=d?'☀️':'🌙';}}
try{{if(localStorage.getItem('theme')==='dark'){{document.body.classList.add('dark');document.getElementById('theme-toggle').textContent='☀️';}}}}catch(e){{}}
</script>
</body>
</html>
"""


def build_progress_band(root=".", updated="", model=None):
    """🆕 2026-12-22 検証の結果のページの最初の画面＝いま確かめている件数・終わった件数と点の図。成績の数字は出さない。
    数え方は検証中の一覧と同じ（途中＝市場ごとの件数の合計／終わり＝採点の終わった仮説＋止めた前向き）。"""
    try:
        lm = model if model is not None else list_model(root)
        going = sum(len(v["studies"]) + len(v["research"]) + len(v["hyps"]) for v in lm["markets"].values())
        ended = lm["n_ended"] + len(V.RETIRED)
    except Exception as e:  # noqa: BLE001 — 最初の画面の飾りで成績ページを止めない
        print(f"  ⚠️ 検証の件数を数えられませんでした: {e}")
        going = ended = 0
    up = f'<div class="pg-up">最終更新: {_e(updated)}</div>' if updated else ""
    if not going:
        return ('<div class="page-header"><h1>検証の結果</h1><div class="page-desc">投資の「それ、本当？」を、データで確かめた記録です。</div>'
                f'{up}</div>')
    dots = "<i></i>" * going + '<i class="e"></i>' * ended
    return (f"""<div class="page-header pg-band">
    <div class="pg-l">
      <h1>検証の結果</h1>
      <div class="page-desc">投資の「それ、本当？」を、いま{going}件確かめています。売買の条件は先に登録し、登録した日より後のデータで数えます。
      終わった{ended}件（判定が出たもの・途中で止めたもの・入れ替えたもの）も、終えた理由と一緒に残しています。</div>
      <p class="pg-links"><a class="pg-main" href="research-list.html">いま検証中の一覧を見る</a><a href="#pane-top">売買サインの成績を見る</a></p>
      {up}
    </div>
    <div class="pg-r">
      <div class="pg-dots" role="img" aria-label="確かめている途中{going}件、終わったもの（途中で止めたものを含む）{ended}件">{dots}</div>
      <div class="pg-key"><span><i></i>確かめている途中 {going}件</span><span><i class="e"></i>終わったもの（途中で止めたものを含む） {ended}件</span></div>
    </div>
  </div>""")


PROGRESS_CSS = (
    ".pg-band{display:flex;flex-wrap:wrap;gap:26px 44px;align-items:center}.pg-l{flex:1 1 320px;min-width:0}.pg-r{flex:1 1 320px;min-width:0}"
    ".pg-up{margin-top:14px;font-size:.85rem}.pg-links{display:flex;flex-wrap:wrap;gap:10px 22px;align-items:center;margin:18px 0 0}"
    ".pg-links a{display:inline-flex;align-items:center;min-height:44px;font-weight:700}"
    "html body .page-header.page-header .pg-links a.pg-main,html body.dark .page-header.page-header .pg-links a.pg-main{padding:0 20px;border-radius:999px;background:#ffc83d;color:#14233f;text-decoration:none}"
    ".pg-dots{display:grid;grid-template-columns:repeat(auto-fill,minmax(18px,1fr));gap:7px}@media(max-width:640px){.pg-dots{grid-template-columns:repeat(auto-fill,minmax(12px,1fr));gap:5px}}"
    ".pg-dots i,.pg-key i{display:block;aspect-ratio:1;border-radius:50%;background:#ffc83d}"
    ".pg-dots i.e,.pg-key i.e{background:#0b3b85}body.dark .pg-dots i.e,body.dark .pg-key i.e{background:#7fa6dd}"
    ".pg-key{display:flex;flex-wrap:wrap;gap:6px 24px;margin-top:14px;font-weight:700;font-size:.9rem}"
    ".pg-key span{display:inline-flex;align-items:center;gap:8px}.pg-key i{width:13px}")


def write_list_page(path=LIST_PAGE, root="."):
    import apply_site_frame as F
    html_text = F.finish_page(build_list_page(root=root), os.path.basename(path))  # 🆕 2026-11-15 トップと同じ見た目
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(html_text)
    return path


# ---------------------------------------------------------------- 表示（文字）
def render_text(m):
    st = m.get("studies") or collect_studies(".", m)
    L = ["研究中・検証中の一覧"] + [f"  検証中: {r['name']}（{r['progress']}）" for r in st["verify"]] \
        + [f"  研究中: {r['name']}（{r['progress']}）" for r in st["research"]] + [""]
    L += [f"いま検証中のこと（仮説の基準日 {m['asof'] or '—'}）",
         f"前向きに追っている仮説 {m['n_active']}本（うち集計待ち {m['n_pending']}本）／出口の研究 {len(m['exits'])}件／"
         f"終わった検証 {len(m['ended'])}本", ""]
    for th in m["themes"]:
        L.append(f"■ {th['title']}（{len(th['rows'])}本）")
        for r in th["rows"]:
            L.append(f"  {r['registered']} {r['stage']:<20} {r['n']:>5}/{r['checkpoint']:<5} {r['name']}（{r['question']}）")
        L.append("")
    L.append("■ 出口の研究")
    for x in m["exits"]:
        L.append(f"  {x['registered'] or '—'} {x['title']}")
        for r in x["rows"]:
            L.append(f"      {r['n']:>4}/{r['goal'] or '—'} {r['state']} {r['desc']}")
    env = m["env"]
    if env:
        L += ["", f"■ 相場の環境の統計: 前回 {env['asof']}（{env['n']:,}件・{env['cells']}区分）次回 {env['next']}"]
        L += [f"  差がありそう: {s}" for s in env["notable"]] or ["  差がありそうな区分なし"]
    return "\n".join(L)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print(render_text(collect()))
