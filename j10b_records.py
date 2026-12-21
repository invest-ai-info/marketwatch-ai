# -*- coding: utf-8 -*-
"""J10b 寄り前の気配は、寄り値までにどれだけ動くか（前向き・オーナーの画面の記録）。PILLAR_PREREG.md「J10b」。

オーナーが送ってくれた楽天 MarketSpeed の画面（8:57 ごろの板・3分足・9:30 の値）から、セッションが数字を読んで1件ずつ足す。
⚠️ 記録は**比率だけ**（8:57 の窓・寄りの窓・寄り→9:30・気配から次の注文までの離れ）。銘柄名・コード・値段は残さない
   （日付と値段がそろうと銘柄が分かってしまうため）。
⚠️ 判定は「記録が20営業日たまった日」に1回だけ。それまで平均は計算しない（途中の数字を見て決まりを動かさないため）。
⚠️ 2026-10-06 の1日分は仮説を作るのに使ったので数えない（START より前は足せない）。

🆕 2026-10-22 J46（PILLAR_PREREG.md「J46」・オーナー「寄り付き前の売買代金の多さで罠になるかそうでないかも検証してください」）：
   同じ記録に「寄り前の売買代金の比率」pre_tv を足す＝（成行＋最良気配の数量の売り買いの平均）×100株×中値 ÷ ふだんの1日の売買代金
   （前の日より前の20営業日の平均＝目印Cの分母）。判定は 2026-10-23 からの pre_tv のある記録が1000件に届いた日に1回だけ。

🆕 2026-12-14 J53（PILLAR_PREREG.md「J53」・オーナー「寄りつけ前の出来高と普段の出来高との関係を調べて、寄りから上がりやすい銘柄を
   見つけることを意識して蓄積していってください」）：同じ記録に「向き」buy_share（買い側 ÷ 両側）・mkt_share（成行だけ）・
   その朝の 1306 の窓（mkt_gap857・mkt_gap_open・mkt_r930）・一覧の番号 slot・寄り→大引け r_close（読むだけ・close で足す）を足す。
   判定は 2026-12-15 からの buy_share のある記録が1000件に届いた日に1回だけ（3つの問い・98.33％の幅）。

🆕 2026-12-17 J54（PILLAR_PREREG.md「J54」・オーナー「朝の始まった時の出来高が普段の何倍の時に引けまで上げ続けるか。
   引けをプラスで終われるか調べてください」）：同じ記録に「朝の多さ」early_tv（9:30 の画面の売買代金 ÷ ふだんの1日の売買代金）を足す。
   値動きは今の欄（gap_open・r930・r_close）から出す＝9:30→大引け と 前日比プラスで引けたか。
   判定は 2026-12-18 からの early_tv と r_close のそろった記録が1000件に届いた日に1回だけ（3つの問い・98.33％の幅）。

🆕 2026-12-21 J59（PILLAR_PREREG.md「J59」・オーナー「九時から九時半までの売買代金が前日よりも何パーセント増えてる時に
   引けまで上がり続けるか、下がり続けるか調べてください」）：同じ記録に early_prev（9:30 の画面の売買代金 ÷ 前の日1日の売買代金）。
   判定は 2026-12-22 からの early_prev と r_close のそろった記録が1000件に届いた日に1回だけ（3つの問い・98.33％の幅）。

使い方:
  python j10b_records.py add --date 2026-10-07 --prev 7777 --mid857 7899.5 --open 7848 --p930 7707 \
      [--best-ask 7900 --next-ask 7901 --best-bid 7899 --next-bid 7861] \
      [--ask-qty 456 --bid-qty 447 --mkt-sell 129 --mkt-buy 382 --base-tv 1.2e10]   # J46（数量は画面の百株のまま・base-tv は円）
      [--slot 3 --mkt-prev 396.9 --mkt-mid857 400.75 --mkt-open 400.8 --mkt-p930 401.3]   # J53（一覧の番号・その朝の 1306 の値）
      [--tv930 6430758]   # J54（9:30 の画面の売買代金・千円のまま。--base-tv も要る）
      [--prev-tv 9.1e9]   # J59（前の日1日の売買代金・円。prevtv で出す。--tv930 も要る）
  python j10b_records.py early --date 2026-12-17 --slot 9 --tv930 6430758 --base-tv 7.386e9   # J54 をあとから足す
  python j10b_records.py close --date 2026-12-15 --slot 3 --prev 7777 --open 7848 --close 7900   # J53 の寄り→大引け（読むだけ）
  python j10b_records.py mktclose --date 2026-12-17 --prev 393.9 --open 396.9 --close 400.7   # 1306 の寄り→大引け（J54 の読むだけの表）
  python j10b_records.py earlyprev --date 2026-12-21 --slot 3 --tv930 19623377 --prev-tv 2.9e10   # J59 をあとから足す
  python j10b_records.py prevtv --date 2026-12-22 6723 6254 ...   # J59 の前の日1日の売買代金（円）を Yahoo の日足から
  python j10b_records.py basetv --date 2026-10-22 5076 6407 ...   # J46 のふだんの売買代金（円）を Yahoo の日足から（コードは残さない）
  python j10b_records.py status
"""
import argparse
import json
import sys

import numpy as np

RECORDS = "j10b-records.json"
START = "2026-10-07"
GOAL_DAYS = 20
EMPTY = 0.005            # 気配から次の注文まで 0.5％ 以上＝空いている
N_BOOT = 10000
SEED = 20261006

# J46 寄り前の売買代金の多さ（PILLAR_PREREG.md「J46」）。ここで数字を変えない（変えるなら登録から）
J46_START = "2026-10-23"  # 10/22 は寄り→9:30 を見たあとに問いが出た＝読むためだけ
J46_GOAL = 1000           # pre_tv のある記録がこの件数に届いた日に1回だけ判定
J46_MIN_DAY = 6           # その日の銘柄が6未満の日は比べない（件数には入る）
LOT = 100                 # 画面の数量の単位＝百株
TV_DAYS = 20              # ふだんの売買代金＝前の日より前の20営業日の平均（jp_markers.TV_DAYS と同じ）
COST = 0.001              # 往復 0.1％（J4・J10 と同じ）
J46_SEED = 20261022

# J53 寄り前の注文の多さと向き（PILLAR_PREREG.md「J53」）。ここで数字を変えない（変えるなら登録から）
J53_START = "2026-12-15"  # 12/14 は寄り→9:30 と引けを見たあとに問いが出た＝欄を埋めても読むためだけ
J53_GOAL = 1000           # buy_share のある記録がこの件数に届いた日に1回だけ判定（3つ同時）
J53_MIN_DAY = 6           # その朝の対象が6未満の日は比べない（件数には入る）
J53_LEVEL = 1 - 0.05 / 3  # 3つの問いの分を割る＝98.33％の幅
J53_SEED = 20261214
J53_QS = {1: "Q1 向き（買いの多い3分の1 − 売りの多い3分の1）",
          2: "Q2 多さ×向き（注文の多い半分の中で、買いの多い半分 − 売りの多い半分）",
          3: "Q3 多さ×安い寄り（注文の多い半分の中で、全体より安く寄った株 − 高く寄った株）"}

# J54 寄りから 9:30 までの売買代金の多さ → 引けまで上げ続けるか・前日比プラスで引けるか（PILLAR_PREREG.md「J54」）。
# ここで数字を変えない（変えるなら登録から）
J54_START = "2026-12-18"  # 12/17 は引けを見たあとに問いが出た＝欄を埋めても読むためだけ
J54_GOAL = 1000           # early_tv と r_close のそろった記録がこの件数に届いた日に1回だけ判定（3つ同時）
J54_MIN_DAY = 6           # その朝の対象が6未満の日は比べない（件数には入る）
J54_MIN_UP = 4            # Q3：朝に上げた株が4未満の朝は比べない
J54_LEVEL = 1 - 0.05 / 3  # 3つの問いの分を割る＝98.33％の幅
J54_SEED = 20261217
TV_UNIT = 1000
J54_NEAR = 0.01            # 読むだけの表：寄りの全体比（寄りの窓 − 1306 の寄りの窓）が ±1％ 未満            # 画面の売買代金は千円
J54_QS = {1: "Q1 上げ続けるか（朝の売買代金の多い3分の1 − 少ない3分の1・9:30→大引け）",
          2: "Q2 プラスで引けるか（同じ組の、前日比プラスで引けた割合の差）",
          3: "Q3 朝に上げた株の中で（多い半分 − 少ない半分・9:30→大引け）"}
J54_BANDS = (("0.1倍未満", 0, 0.1), ("0.1〜0.25倍", 0.1, 0.25), ("0.25〜0.5倍", 0.25, 0.5), ("0.5〜1倍", 0.5, 1.0),
             ("1倍以上", 1.0, float("inf")))

# J59 寄りから 9:30 までの売買代金が前の日1日の売買代金の何％か → 引けまで上がり続けるか・下がり続けるか
# （PILLAR_PREREG.md「J59」・2026-12-21 登録）。ここで数字を変えない（変えるなら登録から）
J59_START = "2026-12-22"  # 12/21 は引けを見たあとに問いが出た＝欄を埋めても読むためだけ
J59_GOAL = 1000           # early_prev と r_close のそろった記録がこの件数に届いた日に1回だけ判定（3つ同時）
J59_MIN_DAY = 6           # Q3：その朝の対象が6未満の日は比べない
J59_MIN_SIDE = 4          # Q1・Q2：朝に上げた（下げた）株が4未満の朝は比べない
J59_LEVEL = 1 - 0.05 / 3  # 3つの問いの分を割る＝98.33％の幅
J59_SEED = 20261221
J59_QS = {1: "Q1 朝に上げた株（前の日に対する朝の売買代金の多い半分 − 少ない半分・9:30→大引け）",
          2: "Q2 朝に下げた株（多い半分 − 少ない半分・9:30→大引け）",
          3: "Q3 全部（多い3分の1 − 少ない3分の1・9:30→大引け）"}
J59_BANDS = (("10％未満", 0, 0.1), ("10〜25％", 0.1, 0.25), ("25〜50％", 0.25, 0.5), ("50〜100％", 0.5, 1.0),
             ("100％以上", 1.0, float("inf")))


def empty_state():
    return {"registered": "J10b", "start": START, "goal_days": GOAL_DAYS, "records": [], "verdict": None}


def load(path=RECORDS):
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
    except FileNotFoundError:
        return empty_state()
    if st.get("start") != START:
        raise SystemExit(f"🚨 {path} の開始日 {st.get('start')} が {START} と違う＝上書きしない")
    return st


def save(st, path=RECORDS):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def make_record(date, prev, mid857, open_, p930, best_ask=None, next_ask=None, best_bid=None, next_bid=None, pre_tv=None,
                buy_share=None, mkt_share=None, mkt_prices=None, slot=None, early_tv=None, early_prev=None):
    """画面の数字 → 比率だけの記録（値段は残さない）。pre_tv（J46）・buy_share／mkt_share／slot（J53）は渡したときだけ欄を足す。
    mkt_prices＝その朝の 1306 の（前日終値, 8:59 の中値, 始値, 9:30 の値）→ 比率だけ（mkt_gap857・mkt_gap_open・mkt_r930）"""
    if min(prev, mid857, open_, p930) <= 0:
        raise ValueError("値段は正の数")
    up = (next_ask / best_ask - 1) if best_ask and next_ask else None
    down = (1 - next_bid / best_bid) if best_bid and next_bid else None
    r = {"date": date, "gap857": mid857 / prev - 1, "gap_open": open_ / prev - 1, "r930": p930 / open_ - 1,
         "away_up": up, "away_down": down}
    if pre_tv is not None:
        r["pre_tv"] = pre_tv
    if buy_share is not None:
        r["buy_share"] = buy_share
    if mkt_share is not None:
        r["mkt_share"] = mkt_share
    if mkt_prices is not None:
        mp, mm, mo, mq = mkt_prices
        if min(mp, mm, mo, mq) <= 0:
            raise ValueError("1306 の値段は正の数")
        r.update({"mkt_gap857": mm / mp - 1, "mkt_gap_open": mo / mp - 1, "mkt_r930": mq / mo - 1})
    if slot is not None:
        if int(slot) < 1:
            raise ValueError("slot は1から")
        r["slot"] = int(slot)
    if early_tv is not None:
        r["early_tv"] = early_tv
    if early_prev is not None:
        r["early_prev"] = early_prev
    return {k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()}


def early_ratio(tv930_k, base_tv, unit=TV_UNIT):
    """J54：9:30 の画面の売買代金（千円のまま）÷ ふだんの1日の売買代金（円）。どちらか無ければ None。純関数。"""
    if not tv930_k or tv930_k <= 0 or not base_tv or base_tv <= 0:
        return None
    return tv930_k * unit / base_tv


def side_shares(ask_qty, bid_qty, mkt_sell, mkt_buy):
    """J53：寄り前の注文の向き →（buy_share, mkt_share）。純関数。

    buy_share＝買い側 ÷（買い側＋売り側）。買い側＝成行の買い＋最良の買い気配の数量、売り側＝成行の売り＋最良の売り気配の数量
    （J46 の pre_tv と同じ数量）。片側の気配の数量が無い（特別気配など）なら None＝数えない（pre_tv と同じ）。
    mkt_share＝成行の買い ÷（成行の買い＋成行の売り）（読むだけ・成行が両方0なら None）。"""
    if not ask_qty or not bid_qty:
        return None, None
    sell = (mkt_sell or 0) + ask_qty
    buy = (mkt_buy or 0) + bid_qty
    m = (mkt_buy or 0) + (mkt_sell or 0)
    return buy / (buy + sell), ((mkt_buy or 0) / m if m > 0 else None)


def pre_tv_ratio(mid, ask_qty, bid_qty, mkt_sell, mkt_buy, base_tv, lot=LOT):
    """J46：寄り前の注文の量の目安（売り側と買い側の平均）× 中値 ÷ ふだんの1日の売買代金（円）。

    売り側＝成行の売り＋最良の売り気配の数量、買い側＝成行の買い＋最良の買い気配の数量（画面の百株のまま渡す）。
    片側の気配の数量が無い（特別気配など）か、ふだんの売買代金が無ければ None＝数えない。純関数。
    """
    if not ask_qty or not bid_qty or not base_tv or base_tv <= 0 or mid <= 0:
        return None
    sell = (mkt_sell or 0) + ask_qty
    buy = (mkt_buy or 0) + bid_qty
    return (sell + buy) / 2 * lot * mid / base_tv


def base_turnover(bars, date):
    """bars＝[(YYYY-MM-DD, 終値, 出来高)]（古い順）→ date の前の日より前の20営業日の売買代金の平均（円）。

    目印Cの分母と同じ（jp_markers.stock_values の base）。date 当日以降の足は使わない。足りなければ None。純関数。
    """
    past = [b for b in bars if b[0] < date]
    if len(past) < TV_DAYS + 1:
        return None
    base = past[-TV_DAYS - 1:-1]
    v = sum(c * (vol or 0) for _, c, vol in base) / TV_DAYS
    return v if v > 0 else None


def empty_side(rec):
    """気配の外の板が片側だけ空いているか（up／down／None）"""
    up, down = rec.get("away_up"), rec.get("away_down")
    if up is None or down is None:
        return None
    if up >= EMPTY > down:
        return "up"
    if down >= EMPTY > up:
        return "down"
    return None


def add(st, rec):
    if rec["date"] < START:
        raise SystemExit(f"🚨 {rec['date']} は {START} より前＝数えない（10/6 は仮説づくりに使った）")
    if st.get("verdict"):
        print("（判定はもう出ている。記録は足すが判定は変えない）")
    st["records"].append(rec)
    return st


def set_close(st, date, slot, prev, open_, close):
    """J53（読むだけ）：その日の slot 番の記録に寄り→大引け r_close を足す。前日終値と始値から寄りの窓を出し、
    記録の gap_open と合わなければ止める（番号の取り違えを防ぐ）。もう入っていれば上書きしない。"""
    hits = [r for r in st["records"] if r.get("date") == date and r.get("slot") == int(slot)]
    if len(hits) != 1:
        raise SystemExit(f"🚨 {date} の slot {slot} の記録が {len(hits)}件＝足さない")
    r = hits[0]
    if min(prev, open_, close) <= 0:
        raise ValueError("値段は正の数")
    if abs((open_ / prev - 1) - r["gap_open"]) > 2e-6:
        raise SystemExit(f"🚨 {date} の slot {slot}：寄りの窓 {open_ / prev - 1:+.6f} が記録 {r['gap_open']:+.6f} と違う＝足さない")
    if r.get("r_close") is not None:
        raise SystemExit(f"🚨 {date} の slot {slot} は引けが入っている＝上書きしない")
    r["r_close"] = round(close / open_ - 1, 6)
    return r


def set_mkt_close(st, date, prev, open_, close):
    """J54（読むだけの表）：その日の 1306 の寄り→大引け mkt_r_close を、その日の 1306 の欄がある記録すべてに足す。
    前日終値と始値から 1306 の寄りの窓を出し、記録の mkt_gap_open と合わなければ止める。もう入っていれば上書きしない。"""
    hits = [r for r in st["records"] if r.get("date") == date and r.get("mkt_gap_open") is not None]
    if not hits:
        raise SystemExit(f"🚨 {date} に 1306 の欄のある記録が無い＝足さない")
    if min(prev, open_, close) <= 0:
        raise ValueError("値段は正の数")
    for r in hits:
        if abs((open_ / prev - 1) - r["mkt_gap_open"]) > 2e-6:
            raise SystemExit(f"🚨 {date}：1306 の寄りの窓 {open_ / prev - 1:+.6f} が記録 {r['mkt_gap_open']:+.6f} と違う＝足さない")
        if r.get("mkt_r_close") is not None:
            raise SystemExit(f"🚨 {date} は 1306 の引けが入っている＝上書きしない")
    v = round(close / open_ - 1, 6)
    for r in hits:
        r["mkt_r_close"] = v
    return v, len(hits)


def set_early(st, date, slot, tv930_k, base_tv):
    """J54：その日の slot 番の記録に early_tv（9:30 の画面の売買代金 ÷ ふだんの1日の売買代金）を足す。
    番号は slot と日付で当てる（9:30 の値段は記録に残していないので、引けの close のような値段の照合はできない）。
    もう入っていれば上書きしない。"""
    hits = [r for r in st["records"] if r.get("date") == date and r.get("slot") == int(slot)]
    if len(hits) != 1:
        raise SystemExit(f"🚨 {date} の slot {slot} の記録が {len(hits)}件＝足さない")
    r = hits[0]
    if r.get("early_tv") is not None:
        raise SystemExit(f"🚨 {date} の slot {slot} は朝の多さが入っている＝上書きしない")
    v = early_ratio(tv930_k, base_tv)
    if v is None:
        raise SystemExit("🚨 9:30 の売買代金（千円）とふだんの売買代金（円）は正の数")
    r["early_tv"] = round(v, 6)
    return r


def prev_turnover(bars, date):
    """J59：bars＝[(YYYY-MM-DD, 終値, 出来高)]（古い順）→ date の前の取引日1日の売買代金（終値×出来高・円）。
    date 当日以降の足は使わない。取れなければ None。純関数。"""
    past = [b for b in bars if b[0] < date]
    if not past:
        return None
    _, c, vol = past[-1]
    v = c * (vol or 0)
    return v if v > 0 else None


def set_early_prev(st, date, slot, tv930_k, prev_tv):
    """J59：その日の slot 番の記録に early_prev（9:30 の画面の売買代金 ÷ 前の日1日の売買代金）を足す。上書きしない。"""
    hits = [r for r in st["records"] if r.get("date") == date and r.get("slot") == int(slot)]
    if len(hits) != 1:
        raise SystemExit(f"🚨 {date} の slot {slot} の記録が {len(hits)}件＝足さない")
    r = hits[0]
    if r.get("early_prev") is not None:
        raise SystemExit(f"🚨 {date} の slot {slot} は前の日に対する朝の割合が入っている＝上書きしない")
    v = early_ratio(tv930_k, prev_tv)
    if v is None:
        raise SystemExit("🚨 9:30 の売買代金（千円）と前の日の売買代金（円）は正の数")
    r["early_prev"] = round(v, 6)
    return r


def days_of(st):
    return sorted({r["date"] for r in st["records"]})


def judge(st, n_boot=N_BOOT, seed=SEED):
    """20営業日たまっていれば、20日目までの記録で1回だけ判定して固定する"""
    days = days_of(st)
    if st.get("verdict") or len(days) < GOAL_DAYS:
        return st.get("verdict")
    cut = days[GOAL_DAYS - 1]
    use = [r for r in st["records"] if r["date"] <= cut]
    by_day = {}
    for r in use:
        by_day.setdefault(r["date"], []).append(abs(r["gap857"]) - abs(r["gap_open"]))
    ds = sorted(by_day)
    sums = np.array([sum(by_day[d]) for d in ds])
    cnts = np.array([len(by_day[d]) for d in ds], float)
    mean = float(sums.sum() / cnts.sum())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(ds), size=(n_boot, len(ds)))
    sims = sums[idx].sum(1) / cnts[idx].sum(1)
    lo, hi = (float(x) for x in np.percentile(sims, [2.5, 97.5]))
    status = "縮みやすい" if lo > 0 else "広がりやすい" if hi < 0 else "見えない"
    st["verdict"] = {"decided_on": cut, "n": len(use), "days": GOAL_DAYS, "mean": mean, "lo": lo, "hi": hi, "status": status}
    return st["verdict"]


def reading_q2(st):
    """問い2（読むだけ）：片側が空いていたとき、寄り→9:30 がその向きに動いた回数"""
    out = {"up": [0, 0], "down": [0, 0]}
    for r in st["records"]:
        side = empty_side(r)
        if side:
            out[side][1] += 1
            moved = r["r930"] > 0 if side == "up" else r["r930"] < 0
            out[side][0] += int(moved)
    return out


def j46_records(st):
    return [r for r in st["records"] if r["date"] >= J46_START and r.get("pre_tv") is not None]


def compare_within_day(recs, n_boot=N_BOOT, seed=J46_SEED, min_day=J46_MIN_DAY):
    """J46・J46R 共通：recs（pre_tv と r930 のある記録）→ 日ごとに pre_tv の大きい順の上位3分の1（多い組）と
    下位3分の1（少ない組）の寄り→9:30 の平均の差を出し、日ごとの差の平均と95％の幅（日で引き直す）で判定した dict。
    その日の記録が min_day 未満の日は比べない。"""
    by_day = {}
    for r in recs:
        by_day.setdefault(r["date"], []).append(r)
    diffs, top = [], []
    for d in sorted(by_day):
        rs = sorted(by_day[d], key=lambda r: r["pre_tv"])
        if len(rs) < min_day:
            continue
        k = len(rs) // 3
        hi_g, lo_g = rs[-k:], rs[:k]
        diffs.append(np.mean([r["r930"] for r in hi_g]) - np.mean([r["r930"] for r in lo_g]))
        top += [r["r930"] for r in hi_g]
    if not diffs:
        return {"days_compared": 0, "mean_diff": 0.0, "lo": 0.0, "hi": 0.0, "top_net": 0.0,
                "status": "見えない（比べられる日が無い）"}
    diffs = np.array(diffs)
    rng = np.random.default_rng(seed)
    sims = diffs[rng.integers(0, len(diffs), size=(n_boot, len(diffs)))].mean(1)
    lo, hi = (float(x) for x in np.percentile(sims, [2.5, 97.5]))
    top_net = float(np.mean(top)) - COST
    status = ("罠の目印（兆し）" if hi < 0 and top_net < 0 else
              "強さの目印（兆し）" if lo > 0 and top_net > 0 else "見えない")
    return {"days_compared": len(diffs), "mean_diff": float(diffs.mean()), "lo": lo, "hi": hi,
            "top_net": top_net, "status": status}


def judge_j46(st, n_boot=N_BOOT, seed=J46_SEED):
    """J46：pre_tv のある記録が1000件に届いていれば、その日までの記録で1回だけ判定して固定する（compare_within_day）"""
    if st.get("verdict_j46"):
        return st["verdict_j46"]
    recs = j46_records(st)
    if len(recs) < J46_GOAL:
        return None
    cnt, cut = 0, None
    for d in sorted({r["date"] for r in recs}):
        cnt += sum(1 for r in recs if r["date"] == d)
        if cnt >= J46_GOAL:
            cut = d
            break
    v = compare_within_day([r for r in recs if r["date"] <= cut], n_boot, seed)
    st["verdict_j46"] = {"decided_on": cut, "n": cnt, **v}
    return st["verdict_j46"]


def j53_records(st):
    return [r for r in st["records"] if r["date"] >= J53_START
            and r.get("buy_share") is not None and r.get("pre_tv") is not None]


def j53_groups(rs, q):
    """J53：その朝の記録 rs → 問い q の（上がる側の組, 比べる組）。比べられない朝は None。純関数。"""
    if len(rs) < J53_MIN_DAY:
        return None
    if q == 1:
        s = sorted(rs, key=lambda r: r["buy_share"])
        k = len(s) // 3
        return (s[-k:], s[:k]) if k else None
    top = sorted(rs, key=lambda r: r["pre_tv"])[len(rs) - len(rs) // 2:]      # 注文の多い上位半分
    if q == 2:
        s = sorted(top, key=lambda r: r["buy_share"])
        k = len(s) // 2                                                     # 奇数なら真ん中の1つは入れない
        return (s[-k:], s[:k]) if k else None
    if any(r.get("mkt_gap_open") is None for r in top):
        return None
    a = [r for r in top if r["gap_open"] - r["mkt_gap_open"] < 0]          # 全体より安く寄った
    b = [r for r in top if r["gap_open"] - r["mkt_gap_open"] >= 0]
    return (a, b) if a and b else None


def compare_j53(recs, q, key="r930", n_boot=N_BOOT, seed=J53_SEED, level=J53_LEVEL):
    """J53：日ごとに（上がる側の組 − 比べる組）の key の平均の差 → 日で引き直す幅で判定した dict"""
    by_day = {}
    for r in recs:
        if r.get(key) is not None:
            by_day.setdefault(r["date"], []).append(r)
    diffs, up = [], []
    for d in sorted(by_day):
        g = j53_groups(by_day[d], q)
        if not g:
            continue
        a, b = g
        diffs.append(np.mean([r[key] for r in a]) - np.mean([r[key] for r in b]))
        up += [r[key] for r in a]
    if not diffs:
        return {"q": q, "days_compared": 0, "mean_diff": 0.0, "lo": 0.0, "hi": 0.0, "up_net": 0.0,
                "status": "見えない（比べられる日が無い）"}
    diffs = np.array(diffs)
    rng = np.random.default_rng(seed + q)
    sims = diffs[rng.integers(0, len(diffs), size=(n_boot, len(diffs)))].mean(1)
    tail = (1 - level) / 2 * 100
    lo, hi = (float(x) for x in np.percentile(sims, [tail, 100 - tail]))
    up_net = float(np.mean(up)) - COST
    status = ("上がりやすい目印（兆し）" if lo > 0 and up_net > 0 else "逆向き（兆し）" if hi < 0 else "見えない")
    return {"q": q, "days_compared": len(diffs), "mean_diff": float(diffs.mean()), "lo": lo, "hi": hi,
            "up_net": up_net, "status": status}


def judge_j53(st, n_boot=N_BOOT, seed=J53_SEED):
    """J53：buy_share のある記録が1000件に届いていれば、その日までの記録で3つの問いを1回だけ判定して固定する"""
    if all(st.get(f"verdict_j53q{q}") for q in J53_QS):
        return {q: st[f"verdict_j53q{q}"] for q in J53_QS}
    recs = j53_records(st)
    if len(recs) < J53_GOAL:
        return None
    cnt, cut = 0, None
    for d in sorted({r["date"] for r in recs}):
        cnt += sum(1 for r in recs if r["date"] == d)
        if cnt >= J53_GOAL:
            cut = d
            break
    use = [r for r in recs if r["date"] <= cut]
    for q in J53_QS:
        st[f"verdict_j53q{q}"] = {"decided_on": cut, "n": cnt, **compare_j53(use, q, "r930", n_boot, seed)}
    return {q: st[f"verdict_j53q{q}"] for q in J53_QS}


def j54_values(r):
    """J54：1件の記録 →（9:30→大引け, 前日比プラスで引けたか 1/0, 上げ続けたか 1/0）。欄が足りなければ None。純関数。"""
    if any(r.get(k) is None for k in ("r_close", "r930", "gap_open")):
        return None
    rest = (1 + r["r_close"]) / (1 + r["r930"]) - 1
    plus = 1.0 if (1 + r["gap_open"]) * (1 + r["r_close"]) - 1 > 0 else 0.0
    cont = 1.0 if r["r930"] > 0 and rest > 0 else 0.0
    return rest, plus, cont


def j54_records(st):
    return [r for r in st["records"] if r["date"] >= J54_START
            and r.get("early_tv") is not None and j54_values(r) is not None]


def j54_groups(rs, q):
    """J54：その朝の記録 rs → 問い q の（多い組, 少ない組）。比べられない朝は None。純関数。"""
    if len(rs) < J54_MIN_DAY:
        return None
    if q in (1, 2):
        s = sorted(rs, key=lambda r: r["early_tv"])
        k = len(s) // 3
        return (s[-k:], s[:k]) if k else None
    up = [r for r in rs if r["r930"] > 0]
    if len(up) < J54_MIN_UP:
        return None
    s = sorted(up, key=lambda r: r["early_tv"])
    k = len(s) // 2                                                         # 奇数なら真ん中の1つは入れない
    return (s[-k:], s[:k])


def compare_j54(recs, q, n_boot=N_BOOT, seed=J54_SEED, level=J54_LEVEL):
    """J54：日ごとに（多い組 − 少ない組）の差 → 日で引き直す幅で判定した dict。Q1・Q3＝9:30→大引け、Q2＝前日比プラスの割合"""
    by_day = {}
    for r in recs:
        by_day.setdefault(r["date"], []).append(r)
    col = 1 if q == 2 else 0
    diffs, top = [], []
    for d in sorted(by_day):
        g = j54_groups(by_day[d], q)
        if not g:
            continue
        a, b = g
        va = [j54_values(r)[col] for r in a]
        vb = [j54_values(r)[col] for r in b]
        diffs.append(np.mean(va) - np.mean(vb))
        top += [j54_values(r)[0] for r in a]
    if not diffs:
        return {"q": q, "days_compared": 0, "mean_diff": 0.0, "lo": 0.0, "hi": 0.0, "top_net": 0.0,
                "status": "見えない（比べられる日が無い）"}
    diffs = np.array(diffs)
    rng = np.random.default_rng(seed + q)
    sims = diffs[rng.integers(0, len(diffs), size=(n_boot, len(diffs)))].mean(1)
    tail = (1 - level) / 2 * 100
    lo, hi = (float(x) for x in np.percentile(sims, [tail, 100 - tail]))
    top_net = float(np.mean(top)) - COST
    if q == 2:
        status = ("多い株はプラスで引けやすい（兆し）" if lo > 0 else "多い株はプラスで引けにくい（兆し）" if hi < 0 else "見えない")
    else:
        status = ("朝の売買代金が多い株は引けまで上げやすい（兆し）" if lo > 0 and top_net > 0
                  else "逆向き（兆し）" if hi < 0 else "見えない")
    return {"q": q, "days_compared": len(diffs), "mean_diff": float(diffs.mean()), "lo": lo, "hi": hi,
            "top_net": top_net, "status": status}


def judge_j54(st, n_boot=N_BOOT, seed=J54_SEED):
    """J54：early_tv と r_close のそろった記録が1000件に届いていれば、その日までの記録で3つの問いを1回だけ判定して固定する"""
    if all(st.get(f"verdict_j54q{q}") for q in J54_QS):
        return {q: st[f"verdict_j54q{q}"] for q in J54_QS}
    recs = j54_records(st)
    if len(recs) < J54_GOAL:
        return None
    cnt, cut = 0, None
    for d in sorted({r["date"] for r in recs}):
        cnt += sum(1 for r in recs if r["date"] == d)
        if cnt >= J54_GOAL:
            cut = d
            break
    use = [r for r in recs if r["date"] <= cut]
    for q in J54_QS:
        st[f"verdict_j54q{q}"] = {"decided_on": cut, "n": cnt, **compare_j54(use, q, n_boot, seed)}
    st["reading_j54"] = j54_table(use)
    return {q: st[f"verdict_j54q{q}"] for q in J54_QS}


def j54_table(recs):
    """J54 読むための表（判定の日にだけ作る・判定しない）：朝の多さの5つの帯ごとの件数と値動きを、
    全部／寄り→9:30 が上げ／下げ／寄りの全体比が ±1％ 未満 の4つで。相場全体（1306）の 9:30→大引け の平均も（1日1回で数える）。純関数"""
    days = {}
    for r in recs:
        if r.get("mkt_r_close") is not None and r.get("mkt_r930") is not None:
            days[r["date"]] = (1 + r["mkt_r_close"]) / (1 + r["mkt_r930"]) - 1
    near = [r for r in recs if r.get("mkt_gap_open") is not None and abs(r["gap_open"] - r["mkt_gap_open"]) < J54_NEAR]
    return {"all": _j54_rows(recs),
            "r930_up": _j54_rows([r for r in recs if r["r930"] > 0]),
            "r930_down": _j54_rows([r for r in recs if r["r930"] < 0]),
            "near_mkt": _j54_rows(near),
            "mkt_rest": float(np.mean(list(days.values()))) if days else None, "mkt_days": len(days)}


def _j54_rows(recs):
    out = []
    for name, lo, hi in J54_BANDS:
        rs = [r for r in recs if lo <= r["early_tv"] < hi]
        vals = [j54_values(r) for r in rs]
        row = {"band": name, "n": len(rs)}
        if rs:
            row.update({"rest": float(np.mean([v[0] for v in vals])), "rest_up": float(np.mean([v[0] > 0 for v in vals])),
                        "plus": float(np.mean([v[1] for v in vals])), "cont": float(np.mean([v[2] for v in vals])),
                        "r_close": float(np.mean([r["r_close"] for r in rs]))})
        out.append(row)
    return out


def j59_values(r):
    """J59：1件の記録 →（9:30→大引け, 前日比プラスで引けたか, 上がり続けたか, 下がり続けたか）。欄が足りなければ None。純関数。"""
    v = j54_values(r)
    if v is None:
        return None
    rest, plus, _ = v
    up = 1.0 if r["r930"] > 0 and rest > 0 else 0.0
    down = 1.0 if r["r930"] < 0 and rest < 0 else 0.0
    return rest, plus, up, down


def j59_records(st):
    return [r for r in st["records"] if r["date"] >= J59_START
            and r.get("early_prev") is not None and j59_values(r) is not None]


def j59_groups(rs, q):
    """J59：その朝の記録 rs → 問い q の（多い組, 少ない組）。比べられない朝は None。純関数。"""
    if q == 3:
        if len(rs) < J59_MIN_DAY:
            return None
        s = sorted(rs, key=lambda r: r["early_prev"])
        k = len(s) // 3
        return (s[-k:], s[:k]) if k else None
    side = [r for r in rs if (r["r930"] > 0 if q == 1 else r["r930"] < 0)]
    if len(side) < J59_MIN_SIDE:
        return None
    s = sorted(side, key=lambda r: r["early_prev"])
    k = len(s) // 2                                                         # 奇数なら真ん中の1つは入れない
    return (s[-k:], s[:k])


def compare_j59(recs, q, n_boot=N_BOOT, seed=J59_SEED, level=J59_LEVEL):
    """J59：日ごとに（多い組 − 少ない組）の 9:30→大引け の差 → 日で引き直す幅で判定した dict"""
    by_day = {}
    for r in recs:
        by_day.setdefault(r["date"], []).append(r)
    diffs, top = [], []
    for d in sorted(by_day):
        g = j59_groups(by_day[d], q)
        if not g:
            continue
        a, b = g
        diffs.append(np.mean([j59_values(r)[0] for r in a]) - np.mean([j59_values(r)[0] for r in b]))
        top += [j59_values(r)[0] for r in a]
    if not diffs:
        return {"q": q, "days_compared": 0, "mean_diff": 0.0, "lo": 0.0, "hi": 0.0, "top_net": 0.0,
                "status": "見えない（比べられる日が無い）"}
    diffs = np.array(diffs)
    rng = np.random.default_rng(seed + q)
    sims = diffs[rng.integers(0, len(diffs), size=(n_boot, len(diffs)))].mean(1)
    tail = (1 - level) / 2 * 100
    lo, hi = (float(x) for x in np.percentile(sims, [tail, 100 - tail]))
    m = float(np.mean(top))
    if q == 2:                                       # 売りで数える＝多い組が下がるほど良い
        top_net = -m - COST
        status = ("朝に下げた株は、前の日に対する売買代金が多いほど引けまで下がり続けやすい（兆し）" if hi < 0 and top_net > 0
                  else "逆向き（兆し）" if lo > 0 else "見えない")
    else:
        top_net = m - COST
        word = ("朝に上げた株は、前の日に対する売買代金が多いほど引けまで上がり続けやすい（兆し）" if q == 1
                else "前の日に対する朝の売買代金が多い株は引けまで上げやすい（兆し）")
        status = word if lo > 0 and top_net > 0 else "逆向き（兆し）" if hi < 0 else "見えない"
    return {"q": q, "days_compared": len(diffs), "mean_diff": float(diffs.mean()), "lo": lo, "hi": hi,
            "top_net": top_net, "status": status}


def judge_j59(st, n_boot=N_BOOT, seed=J59_SEED):
    """J59：early_prev と r_close のそろった記録が1000件に届いていれば、その日までの記録で3つの問いを1回だけ判定して固定する"""
    if all(st.get(f"verdict_j59q{q}") for q in J59_QS):
        return {q: st[f"verdict_j59q{q}"] for q in J59_QS}
    recs = j59_records(st)
    if len(recs) < J59_GOAL:
        return None
    cnt, cut = 0, None
    for d in sorted({r["date"] for r in recs}):
        cnt += sum(1 for r in recs if r["date"] == d)
        if cnt >= J59_GOAL:
            cut = d
            break
    use = [r for r in recs if r["date"] <= cut]
    for q in J59_QS:
        st[f"verdict_j59q{q}"] = {"decided_on": cut, "n": cnt, **compare_j59(use, q, n_boot, seed)}
    st["reading_j59"] = j59_table(use)
    return {q: st[f"verdict_j59q{q}"] for q in J59_QS}


def j59_table(recs):
    """J59 読むための表（判定の日にだけ作る・判定しない）：前の日に対する朝の割合の5つの帯ごとに、
    全部／寄り→9:30 が上げ／下げ の3つで。相場全体（1306）の 9:30→大引け の平均も。純関数"""
    days = {}
    for r in recs:
        if r.get("mkt_r_close") is not None and r.get("mkt_r930") is not None:
            days[r["date"]] = (1 + r["mkt_r_close"]) / (1 + r["mkt_r930"]) - 1
    return {"all": _j59_rows(recs),
            "r930_up": _j59_rows([r for r in recs if r["r930"] > 0]),
            "r930_down": _j59_rows([r for r in recs if r["r930"] < 0]),
            "mkt_rest": float(np.mean(list(days.values()))) if days else None, "mkt_days": len(days)}


def _j59_rows(recs):
    out = []
    for name, lo, hi in J59_BANDS:
        rs = [r for r in recs if lo <= r["early_prev"] < hi]
        vals = [j59_values(r) for r in rs]
        row = {"band": name, "n": len(rs)}
        if rs:
            row.update({"rest": float(np.mean([v[0] for v in vals])), "plus": float(np.mean([v[1] for v in vals])),
                        "cont_up": float(np.mean([v[2] for v in vals])), "cont_down": float(np.mean([v[3] for v in vals])),
                        "r_close": float(np.mean([r["r_close"] for r in rs]))})
        out.append(row)
    return out


def status_text(st):
    days = days_of(st)
    L = [f"J10b：記録 {len(st['records'])}件・{len(days)}営業日（判定は {GOAL_DAYS}営業日で1回だけ）"]
    v = st.get("verdict")
    if v:
        L.append(f"判定（{v['decided_on']}・{v['n']}件）：|8:57の窓| − |寄りの窓| の平均 {v['mean'] * 100:+.2f}％"
                 f"（95％の幅 {v['lo'] * 100:+.2f}〜{v['hi'] * 100:+.2f}％）→ {v['status']}")
        q2 = reading_q2(st)
        L.append(f"読むだけ：上が空いていた {q2['up'][1]}件中 {q2['up'][0]}件が上へ／下が空いていた {q2['down'][1]}件中 {q2['down'][0]}件が下へ")
    else:
        L.append(f"まだ判定しない（あと {max(0, GOAL_DAYS - len(days))}営業日）。途中の平均は出さない")
    v46 = st.get("verdict_j46")
    if v46:
        L.append(f"J46 判定（{v46['decided_on']}・{v46['n']}件・比べた日 {v46['days_compared']}）：寄り前の売買代金 多い組 − 少ない組 の"
                 f"寄り→9:30 {v46['mean_diff'] * 100:+.2f}％（95％の幅 {v46['lo'] * 100:+.2f}〜{v46['hi'] * 100:+.2f}％）・"
                 f"多い組の費用後 {v46['top_net'] * 100:+.2f}％ → {v46['status']}")
    else:
        recs = j46_records(st)
        L.append(f"J46（寄り前の売買代金の多さ）：{J46_START} からの記録 {len(recs)}件・{len({r['date'] for r in recs})}営業日"
                 f"（{J46_GOAL}件で1回だけ判定・あと {max(0, J46_GOAL - len(recs))}件）。途中の平均は出さない")
    if all(st.get(f"verdict_j53q{q}") for q in J53_QS):
        for q, name in J53_QS.items():
            v = st[f"verdict_j53q{q}"]
            L.append(f"J53 判定（{v['decided_on']}・{v['n']}件・比べた日 {v['days_compared']}）：{name} の寄り→9:30 "
                     f"{v['mean_diff'] * 100:+.2f}％（98.33％の幅 {v['lo'] * 100:+.2f}〜{v['hi'] * 100:+.2f}％）・"
                     f"上がる側の組の費用後 {v['up_net'] * 100:+.2f}％ → {v['status']}")
    else:
        recs = j53_records(st)
        n_close = sum(1 for r in recs if r.get("r_close") is not None)
        L.append(f"J53（寄り前の注文の多さと向き）：{J53_START} からの記録 {len(recs)}件・{len({r['date'] for r in recs})}営業日"
                 f"・引けのある記録 {n_close}件（{J53_GOAL}件で1回だけ判定・あと {max(0, J53_GOAL - len(recs))}件）。途中の平均は出さない")
    if all(st.get(f"verdict_j54q{q}") for q in J54_QS):
        for q, name in J54_QS.items():
            v = st[f"verdict_j54q{q}"]
            L.append(f"J54 判定（{v['decided_on']}・{v['n']}件・比べた日 {v['days_compared']}）：{name} "
                     f"{v['mean_diff'] * 100:+.2f}{'ポイント' if q == 2 else '％'}（98.33％の幅 {v['lo'] * 100:+.2f}〜{v['hi'] * 100:+.2f}）・"
                     f"多い組の 9:30→大引け 費用後 {v['top_net'] * 100:+.2f}％ → {v['status']}")
        tbl = st.get("reading_j54") or {}
        for key, label in (("all", "全部"), ("r930_up", "寄り→9:30 が上げ"), ("r930_down", "寄り→9:30 が下げ"),
                           ("near_mkt", "寄りの全体比 ±1％ 未満")):
            for row in tbl.get(key) or []:
                if row["n"]:
                    L.append(f"  読むだけ［{label}］朝の多さ {row['band']}：{row['n']}件・9:30→大引け {row['rest'] * 100:+.2f}％"
                             f"（上げ {row['rest_up'] * 100:.0f}％）・前日比プラスで引け {row['plus'] * 100:.0f}％"
                             f"・上げ続けた {row['cont'] * 100:.0f}％・寄り→大引け {row['r_close'] * 100:+.2f}％")
        if tbl.get("mkt_rest") is not None:
            L.append(f"  読むだけ 相場全体（1306）の 9:30→大引け：{tbl['mkt_rest'] * 100:+.2f}％（{tbl['mkt_days']}日）")
    else:
        recs = j54_records(st)
        filled = sum(1 for r in st["records"] if r["date"] >= J54_START and r.get("early_tv") is not None)
        L.append(f"J54（朝 9:30 までの売買代金の多さ）：{J54_START} からの記録 {filled}件・引けまでそろった {len(recs)}件"
                 f"・{len({r['date'] for r in recs})}営業日（{J54_GOAL}件で1回だけ判定・あと {max(0, J54_GOAL - len(recs))}件）。途中の平均は出さない")
    if all(st.get(f"verdict_j59q{q}") for q in J59_QS):
        for q, name in J59_QS.items():
            v = st[f"verdict_j59q{q}"]
            L.append(f"J59 判定（{v['decided_on']}・{v['n']}件・比べた日 {v['days_compared']}）：{name} "
                     f"{v['mean_diff'] * 100:+.2f}％（98.33％の幅 {v['lo'] * 100:+.2f}〜{v['hi'] * 100:+.2f}）・"
                     f"多い組の{'売りの' if q == 2 else ''}費用後 {v['top_net'] * 100:+.2f}％ → {v['status']}")
        tbl = st.get("reading_j59") or {}
        for key, label in (("all", "全部"), ("r930_up", "寄り→9:30 が上げ"), ("r930_down", "寄り→9:30 が下げ")):
            for row in tbl.get(key) or []:
                if row["n"]:
                    L.append(f"  読むだけ［{label}］前の日の {row['band']}：{row['n']}件・9:30→大引け {row['rest'] * 100:+.2f}％"
                             f"・上がり続けた {row['cont_up'] * 100:.0f}％・下がり続けた {row['cont_down'] * 100:.0f}％"
                             f"・前日比プラスで引け {row['plus'] * 100:.0f}％・寄り→大引け {row['r_close'] * 100:+.2f}％")
        if tbl.get("mkt_rest") is not None:
            L.append(f"  読むだけ 相場全体（1306）の 9:30→大引け：{tbl['mkt_rest'] * 100:+.2f}％（{tbl['mkt_days']}日）")
    else:
        recs = j59_records(st)
        filled = sum(1 for r in st["records"] if r["date"] >= J59_START and r.get("early_prev") is not None)
        L.append(f"J59（9:30 までの売買代金が前の日の何％か）：{J59_START} からの記録 {filled}件・引けまでそろった {len(recs)}件"
                 f"・{len({r['date'] for r in recs})}営業日（{J59_GOAL}件で1回だけ判定・あと {max(0, J59_GOAL - len(recs))}件）。途中の平均は出さない")
    return "\n".join(L)


def fetch_base_tv(date, codes):
    """Yahoo の日足から {コード: ふだんの売買代金（円）}。コードは記録に残さない（画面の数字を足すときだけ使う）"""
    import yori_lab as Y          # 記録と判定だけのときに Yahoo の道具を読み込まない
    out = {}
    for code in codes:
        bars = Y.fetch_chart(code, "1d", "3mo") or []
        out[code] = base_turnover([(t.strftime("%Y-%m-%d"), c, v) for t, _, _, _, c, v in bars], date)
    return out


def fetch_prev_tv(date, codes):
    """J59：Yahoo の日足から {コード: 前の取引日1日の売買代金（円）}。コードは記録に残さない"""
    import yori_lab as Y
    out = {}
    for code in codes:
        bars = Y.fetch_chart(code, "1d", "1mo") or []
        out[code] = prev_turnover([(t.strftime("%Y-%m-%d"), c, v) for t, _, _, _, c, v in bars], date)
    return out


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    for k in ("date",):
        a.add_argument(f"--{k}", required=True)
    for k in ("prev", "mid857", "open", "p930"):
        a.add_argument(f"--{k}", type=float, required=True)
    for k in ("best-ask", "next-ask", "best-bid", "next-bid", "ask-qty", "bid-qty", "mkt-sell", "mkt-buy", "base-tv",
              "mkt-prev", "mkt-mid857", "mkt-open", "mkt-p930"):
        a.add_argument(f"--{k}", type=float, default=None)
    a.add_argument("--slot", type=int, default=None)
    a.add_argument("--tv930", type=float, default=None)                     # J54：9:30 の画面の売買代金（千円）
    a.add_argument("--prev-tv", type=float, default=None)                   # J59：前の日1日の売買代金（円・prevtv で出す）
    ep = sub.add_parser("earlyprev")                                        # J59 をあとから足す
    ep.add_argument("--date", required=True)
    ep.add_argument("--slot", type=int, required=True)
    ep.add_argument("--tv930", type=float, required=True)
    ep.add_argument("--prev-tv", type=float, required=True)
    e = sub.add_parser("early")
    e.add_argument("--date", required=True)
    e.add_argument("--slot", type=int, required=True)
    e.add_argument("--tv930", type=float, required=True)
    e.add_argument("--base-tv", type=float, required=True)
    m = sub.add_parser("mktclose")                                          # J54 の読むだけの表：1306 の引け
    m.add_argument("--date", required=True)
    for k in ("prev", "open", "close"):
        m.add_argument(f"--{k}", type=float, required=True)
    c = sub.add_parser("close")
    c.add_argument("--date", required=True)
    c.add_argument("--slot", type=int, required=True)
    for k in ("prev", "open", "close"):
        c.add_argument(f"--{k}", type=float, required=True)
    sub.add_parser("status")
    b = sub.add_parser("basetv")
    b.add_argument("--date", required=True)
    b.add_argument("codes", nargs="+")
    pv = sub.add_parser("prevtv")                                           # J59：前の日1日の売買代金（円）
    pv.add_argument("--date", required=True)
    pv.add_argument("codes", nargs="+")
    args = ap.parse_args(argv)
    if args.cmd == "prevtv":
        for code, v in fetch_prev_tv(args.date, args.codes).items():
            print(f"{code}\t{v:.0f}" if v else f"{code}\t（取れない）")
        return 0
    if args.cmd == "basetv":
        for code, v in fetch_base_tv(args.date, args.codes).items():
            print(f"{code}\t{v:.0f}" if v else f"{code}\t（取れない）")
        return 0
    st = load()
    if args.cmd == "add":
        pre = None
        if args.ask_qty is not None or args.bid_qty is not None:
            if not args.base_tv:
                raise SystemExit("🚨 J46 の数量を渡すときは --base-tv（ふだんの売買代金・円）も渡す")
            pre = pre_tv_ratio(args.mid857, args.ask_qty, args.bid_qty, args.mkt_sell, args.mkt_buy, args.base_tv)
        mkt = (args.mkt_prev, args.mkt_mid857, args.mkt_open, args.mkt_p930)
        if any(x is not None for x in mkt) and any(x is None for x in mkt):
            raise SystemExit("🚨 1306 の値は --mkt-prev --mkt-mid857 --mkt-open --mkt-p930 を4つそろえて渡す")
        buy, mshare = side_shares(args.ask_qty, args.bid_qty, args.mkt_sell, args.mkt_buy) if pre is not None else (None, None)
        early = None
        if args.tv930 is not None:
            early = early_ratio(args.tv930, args.base_tv)
            if early is None:
                raise SystemExit("🚨 J54 の --tv930（千円）を渡すときは --base-tv（ふだんの売買代金・円）も渡す")
        eprev = None
        if args.prev_tv is not None:
            eprev = early_ratio(args.tv930, args.prev_tv)
            if eprev is None:
                raise SystemExit("🚨 J59 の --prev-tv（前の日の売買代金・円）を渡すときは --tv930（千円）も渡す")
        rec = make_record(args.date, args.prev, args.mid857, args.open, args.p930,
                          args.best_ask, args.next_ask, args.best_bid, args.next_bid, pre,
                          buy, mshare, mkt if mkt[0] is not None else None, args.slot, early,
                          round(eprev, 6) if eprev is not None else None)
        add(st, rec)
        save(st)
        print(f"足した：{rec['date']}（8:57 の窓 {rec['gap857'] * 100:+.2f}％ → 寄りの窓 {rec['gap_open'] * 100:+.2f}％）")
    elif args.cmd == "early":
        r = set_early(st, args.date, args.slot, args.tv930, args.base_tv)
        save(st)
        print(f"朝の多さを足した：{args.date} の {args.slot}番（9:30 までにふだんの1日の {r['early_tv']:.2f}倍"
              f"{'・読むだけ' if args.date < J54_START else ''}）")
    elif args.cmd == "earlyprev":
        r = set_early_prev(st, args.date, args.slot, args.tv930, args.prev_tv)
        save(st)
        print(f"前の日に対する朝の割合を足した：{args.date} の {args.slot}番（9:30 までに前の日1日の {r['early_prev'] * 100:.0f}％"
              f"{'・読むだけ' if args.date < J59_START else ''}）")
    elif args.cmd == "mktclose":
        v, n = set_mkt_close(st, args.date, args.prev, args.open, args.close)
        save(st)
        print(f"1306 の引けを足した：{args.date}（寄り→大引け {v * 100:+.2f}％・{n}件の記録に・読むだけ）")
    elif args.cmd == "close":
        r = set_close(st, args.date, args.slot, args.prev, args.open, args.close)
        save(st)
        print(f"引けを足した：{args.date} の {args.slot}番（寄り→大引け {r['r_close'] * 100:+.2f}％・読むだけ）")
    else:
        had = (bool(st.get("verdict")), bool(st.get("verdict_j46")), bool(st.get("verdict_j53q1")), bool(st.get("verdict_j54q1")),
               bool(st.get("verdict_j59q1")))
        judge(st)
        judge_j46(st)
        judge_j53(st)
        judge_j54(st)
        judge_j59(st)
        if (bool(st.get("verdict")), bool(st.get("verdict_j46")), bool(st.get("verdict_j53q1")),
                bool(st.get("verdict_j54q1")), bool(st.get("verdict_j59q1"))) != had:
            save(st)
    print(status_text(st))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
