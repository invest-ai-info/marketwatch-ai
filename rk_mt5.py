# -*- coding: utf-8 -*-
"""RK-MT5 番付「自動化の候補くらべ」で、まだ実際の値段で確かめていない手法9つを MT5 のテスター（実際のティック）で1回だけ数える。
2026-12-16 登録・オーナー「MT5のテスターで検証してください」。PILLAR_PREREG.md「RK-MT5」。

売買は手元の EA（research/mt5/RKListEA.mq5）が「注文の一覧」どおりに行い、この道具は ①一覧を作る ②損益を出さずに作りを確かめる
③1回だけ数える、の3つをする。決まりは元の手法のまま（新しい手法も、条件の変更も無い）。判定（番付の③）は「費用後の平均が 0 より上か」だけ。

  python rk_mt5.py orders --dir C:/mt5run/rk                          注文の一覧 rk_orders_<記号>.csv と、比べる日足の取引 rk_daily.json
  python rk_mt5.py check  --dir C:/mt5run/rk --np1 … --nr12 …         作りの確かめ（損益は出さない）
  python rk_mt5.py run    --dir C:/mt5run/rk --np1 … --nr12 … --out research/mt5/rk-mt5-result.md   1回だけ
⚠️ 研究の記録で、投資助言ではありません。結果と注文の一覧は手元だけ（送らない）。
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import statistics
import sys
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = "RK-MT5"
CODE_FILES = ("rk_mt5.py", "method_lab.py")
NY, JST, LDN, UTC = ZoneInfo("America/New_York"), ZoneInfo("Asia/Tokyo"), ZoneInfo("Europe/London"), dt.timezone.utc
PERIOD = ("2025-01-06", "2026-11-30")           # 入る日の初め（日本時間）〜出る時刻の終わり（サーバーの日）
SYMBOL = {"NKD=F": "N225_JPY", "ES=F": "SP500_USD", "NQ=F": "NASDAQ_USD", "YM=F": "DOW30_USD", "^FTSE": "UK100_GBP", "BTC-USD": "BTCUSDT"}
MARKET = {"BTCUSDT": "crypto"}                   # ほかは index
ML_IDS = ("ml-43870ac9", "ml-4518971c", "ml-2fa538fb", "ml-5811f2aa")
EARLY_US = {"2025-07-03", "2025-11-28", "2025-12-24", "2026-11-27", "2026-12-24"}      # 米国の早じまい（13:00 NY）
ORDER_COLS = ("arm", "plan_in", "late_in", "plan_out", "side", "stop_pct", "ref_from", "ref")
TRADE_COLS = ("arm", "plan_in", "entry_time", "exit_time", "side", "volume", "entry_price", "exit_price", "money_per_point",
              "swap", "commission", "reason", "stop_price", "spread")
# 手法 → (腕の組み合わせ, 単位)。夜持ちの3つは BUY（平日の晩の買い）と THU（木曜の晩の売り）から組み立てる
METHODS = {
    "NR10": ("平日の夕方に買い、次の朝8時45分に売る（金曜は持たない）", "pct"),
    "NR10F-Q3": ("月・火・水の夕方に買い、次の朝8時45分に売る", "pct"),
    "NR10F-Q4": ("月・火・水の夕方は買い、木曜の夕方だけ売り、次の朝に出る", "pct"),
    "R10F-F2": ("毎日、昼休みの動きと同じ向きに午後を持つ", "pct"),
    "R3-Q1": ("S&P500を月の最後の日から翌月の3日目まで買って持つ", "pct"),
    "ml-43870ac9": ("株価指数5つ：RSI（5日）が30より下で買い、3日目の終値で売る", "R"),
    "ml-4518971c": ("株価指数5つとビットコイン：200日平均より下＋月の25日以降に買い、3日目の終値で売る", "R"),
    "ml-2fa538fb": ("株価指数5つ：200日平均より上＋その日の安値の近くで終わる＋RSI（2日）が15より下で買い、3日目の終値で売る", "R"),
    "ml-5811f2aa": ("株価指数5つとビットコイン：安値の近くで終わる＋値幅がいつもより大きい日に買い、次の日の終値で売る", "R"),
}
# ── check で止める条件（数える前に決めた・PILLAR_PREREG.md「RK-MT5」）──
STOP_MISS = 0.05          # 一覧のうち、時刻どおりに入れなかった注文（LATE・NOREF・ERROR）が 5％を超えた手法
STOP_AGREE = 0.80         # ml-*：日足で数えた取引と、入る日が同じ取引の割合（多いほうの数に対して）が 80％より少ない手法
STOP_SAME = 0.95          # NR10＝NR12-MT5 の月曜の晩／R10F-F2＝NP1-MT5 の昼休み0.2％以上の日と、向き・入る値（1点以内）が同じ割合
NIGHT_LATE, LUNCH_LATE, TOM_LATE, ML_LATE = 60, 7260, 300, 3 * 3600        # 入る時刻から何秒まで待つか


# ───────────── 時刻 ─────────────
def server(d):
    """どこの時刻でも → サーバーの時刻（NY＋7時間・表示だけの時刻）"""
    return d.astimezone(NY).replace(tzinfo=None) + dt.timedelta(hours=7)


def from_server(s):
    """サーバーの時刻の文字 → UTC"""
    t = dt.datetime.strptime(s, "%Y.%m.%d %H:%M:%S") - dt.timedelta(hours=7)
    return t.replace(tzinfo=NY).astimezone(UTC)


def stamp(t):
    return t.strftime("%Y.%m.%d %H:%M:%S")


def at(day, hh, mm, tz):
    y, m, d = (int(x) for x in str(day)[:10].split("-"))
    return dt.datetime(y, m, d, hh, mm, tzinfo=tz)


def order(arm, t0, late_s, t1, side, stop=0.0, ref=None):
    s0 = server(t0)
    return {"arm": arm, "plan_in": stamp(s0), "late_in": stamp(s0 + dt.timedelta(seconds=late_s)), "plan_out": stamp(server(t1)),
            "side": side, "stop_pct": f"{stop:.8f}" if stop else "0", "ref_from": stamp(server(ref[0])) if ref else "",
            "ref": stamp(server(ref[1])) if ref else "", "_t0": t0, "_t1": t1}


def in_period(o):
    return o["_t0"].astimezone(JST).date().isoformat() >= PERIOD[0] and server(o["_t1"]).date().isoformat() <= PERIOD[1]


# ───────────── 注文の一覧 ─────────────
def night_orders(cal):
    """夜持ち（NR10・NR12 と同じ時刻）：次の暦の日も東証の日の晩だけ。15:44:00 から1分の中の最初のティック → 次の東証の日の 8:45"""
    out = []
    for r in cal:
        if int(r["hold"]) != 1:
            continue
        t0, t1 = at(r["date"], 15, 44, JST), at(r["next1"], 8, 45, JST)
        out.append(order("BUY", t0, NIGHT_LATE, t1, 1))
        if int(r["wd"]) == 3:
            out.append(order("THU", t0, NIGHT_LATE, t1, -1))
    return out


def lunch_orders(cal):
    """R10F F2（NP1-MT5 の昼休みと同じ時刻）：11:30 より前の最後の値と 12:30 以降の最初の値を比べ、同じ向きに 15:00 まで"""
    return [order("F2", at(r["date"], 12, 30, JST), LUNCH_LATE, at(r["date"], 15, 0, JST), 9,
                  ref=(at(r["date"], 9, 0, JST), at(r["date"], 11, 30, JST))) for r in cal]


def tom_orders(days):
    """R3 Q1：月の最後から2日目の引けの5分前に買い、翌月の3日目の引けの5分前に売る（前向きの費用の確かめ MW_TOM と同じ時刻）"""
    close = lambda d: at(d, 12 if d in EARLY_US else 15, 55, NY)  # noqa: E731
    by = {}
    for d in sorted(days):
        by.setdefault(d[:7], []).append(d)
    ks = sorted(by)
    return [order("TOM", close(by[a][-2]), TOM_LATE, close(by[b][2]), 1) for a, b in zip(ks, ks[1:]) if len(by[a]) >= 2 and len(by[b]) >= 3]


def ml_open(sym, d):
    """日足の始値の時刻（2026-12-16 に1時間足と突き合わせて確かめた）：先物＝前の日の 18:00 NY／FTSE＝8:00 ロンドン／ビットコイン＝0:00 UTC"""
    if sym == "^FTSE":
        return at(d, 8, 0, LDN)
    if sym == "BTC-USD":
        return at(d, 0, 0, UTC)
    return at((dt.date.fromisoformat(d) - dt.timedelta(days=1)).isoformat(), 18, 0, NY)


def ml_close(sym, d):
    """日足の終値の時刻：先物＝16:00 NY／FTSE＝16:30 ロンドン／ビットコイン＝次の日の 0:00 UTC"""
    if sym == "^FTSE":
        return at(d, 16, 30, LDN)
    if sym == "BTC-USD":
        return at((dt.date.fromisoformat(d) + dt.timedelta(days=1)).isoformat(), 0, 0, UTC)
    return at(d, 16, 0, NY)


def ml_orders(spec, mid, sym, b):
    """シグナルの日（日足の終値で決まる）→ 次の日足の始値の時刻に買い、決めた日数の終値の時刻に売る。損切り＝ATR(14)×1.5 を、入る値に対する割合で置く"""
    import numpy as np

    import method_lab as M
    m = np.ones(b.n, dtype=bool)
    for c in spec["conds"]:
        m &= M.cond_mask(b, c)
    k, atr, out = M.EXITS[spec["exit"]][1], b.atr(14), []
    for t in np.flatnonzero(m):
        if t + k >= b.n or not np.isfinite(atr[t]) or atr[t] <= 0:
            continue
        out.append(dict(order(mid, ml_open(sym, b.dates[t + 1]), ML_LATE, ml_close(sym, b.dates[t + k]), 1 if spec["direction"] == "long" else -1,
                              M.SL_MULT * float(atr[t]) / float(b.o[t + 1])), _sig=b.dates[t]))
    return out


def ml_specs(path="method-lab-registry.json"):
    with open(os.path.join(HERE, path), encoding="utf-8") as fh:
        by = {m["id"]: m["spec"] for m in json.load(fh)["methods"]}
    return {i: by[i] for i in ML_IDS}


def build(cal, us_days, bars, specs):
    """→ ({記号: [注文]}, 比べる日足の取引 {ml-*: [[入る時刻 UTC, 記号, R]]})"""
    import method_lab as M
    out = {"N225_JPY": night_orders(cal) + lunch_orders(cal), "SP500_USD": tom_orders(us_days)}
    daily = {}
    for mid, spec in specs.items():
        daily[mid] = []
        for sym in M.UNIVERSES[spec["universe"]]:
            b = bars[sym]
            os_ = ml_orders(spec, mid, sym, b)
            out.setdefault(SYMBOL[sym], []).extend(os_)
            ok = {o["_sig"]: o for o in os_ if in_period(o)}
            # 日足の数え方（method_lab.trades_of）は、その銘柄の全部の期間を通して数えてから期間で切る＝「持っている間は入らない」が前の年から続く
            daily[mid] += [[ok[d]["plan_in"], SYMBOL[sym], r] for d, _s, _t, r in M.trades_of(spec, bars, syms=[sym]) if d in ok]
    for s in out:
        out[s] = sorted((o for o in out[s] if in_period(o)), key=lambda o: o["_t0"])
    return out, daily


# ───────────── 読む ─────────────
def read_csv(path, need):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if rows and not set(need) <= set(rows[0]):
        raise SystemExit(f"🚨 {path} の列が違う")
    return rows


def load(folder):
    """→ ({記号: 注文}, [取引], [出来事])"""
    orders, trades, events = {}, [], []
    for s in sorted(set(SYMBOL.values())):
        orders[s] = read_csv(os.path.join(folder, f"rk_orders_{s}.csv"), ORDER_COLS)
        for r in read_csv(os.path.join(folder, f"rk_trades_{s}.csv"), TRADE_COLS):
            trades.append(dict(r, symbol=s))
        events += [dict(r, symbol=s) for r in read_csv(os.path.join(folder, f"rk_events_{s}.csv"), ("arm", "plan_in", "kind"))]
    return orders, trades, events


def arm_of(mid, arm, wd):
    """取引（腕・入った曜日〔日本時間〕）が手法 mid に入るか"""
    if mid == "NR10":
        return arm == "BUY"
    if mid == "NR10F-Q3":
        return arm == "BUY" and wd < 3
    if mid == "NR10F-Q4":
        return (arm == "BUY" and wd < 3) or arm == "THU"
    return arm == {"R10F-F2": "F2", "R3-Q1": "TOM"}.get(mid, mid)


def wd_of(plan_in):
    return from_server(plan_in).astimezone(JST).weekday()


def pick(xs, mid):
    return [x for x in xs if arm_of(mid, x["arm"], wd_of(x["plan_in"]))]


# ───────────── 作りの確かめ（損益は出さない） ─────────────
def check(orders, trades, events, daily, np1, nr12):
    flat = [dict(o, symbol=s) for s, v in orders.items() for o in v]
    key = lambda x: (x["symbol"], x["arm"], x["plan_in"])  # noqa: E731
    by = {key(o): o for o in flat}
    bad = []
    if len(by) != len(flat):
        bad.append("注文の一覧に重なりがある")
    seen = set()
    for t in trades:
        o = by.get(key(t))
        if o is None or key(t) in seen:
            bad.append(f"一覧に無い取引 {key(t)}")
            continue
        seen.add(key(t))
        a, b = (dt.datetime.strptime(t[k], "%Y.%m.%d %H:%M:%S") for k in ("entry_time", "exit_time"))
        p, q, z = (dt.datetime.strptime(o[k], "%Y.%m.%d %H:%M:%S") for k in ("plan_in", "late_in", "plan_out"))
        if not p <= a < q or b < a or (t["reason"] == "TIME" and b < z) or t["reason"] not in ("TIME", "SL") or (o["side"] != "9" and o["side"] != t["side"]):
            bad.append(f"時刻か向きが一覧とちがう {key(t)}")
    ev = {}
    for e in events:
        ev.setdefault(key(e), []).append(e["kind"])
    lost = [k for k in by if k not in seen and k not in ev]
    if lost:
        bad.append(f"取引も出来事も無い注文 {len(lost)}（例 {lost[0]}）")
    out = {"bad": bad, "methods": {}}
    for mid in METHODS:
        o, t = pick(flat, mid), pick(trades, mid)
        kinds = {}
        for x in o:
            for k in ev.get(key(x), []):
                kinds[k] = kinds.get(k, 0) + 1
        miss = sum(kinds.get(k, 0) for k in ("LATE", "NOREF", "ERROR"))
        late = [(dt.datetime.strptime(x["entry_time"], "%Y.%m.%d %H:%M:%S") - dt.datetime.strptime(x["plan_in"], "%Y.%m.%d %H:%M:%S")).total_seconds() for x in t]
        z = {key(x): dt.datetime.strptime(x["plan_out"], "%Y.%m.%d %H:%M:%S") for x in o}
        slow = sum((dt.datetime.strptime(x["exit_time"], "%Y.%m.%d %H:%M:%S") - z[key(x)]).total_seconds() > 3600 for x in t if x["reason"] == "TIME" and key(x) in z)
        m = {"orders": len(o), "trades": len(t), "kinds": kinds, "late_med": statistics.median(late) if late else None,
             "late_max": max(late) if late else None, "slow_exit": slow, "sl": sum(x["reason"] == "SL" for x in t), "why": []}
        if not t:
            m["why"].append("取引が無い")
        if o and miss / len(o) > STOP_MISS:
            m["why"].append(f"時刻どおりに入れなかった注文が {miss / len(o):.0%}")
        if mid in daily:
            mine = {(x["plan_in"], x["symbol"]) for x in t}
            ref = {(a, s) for a, s, _r in daily[mid]}
            m["agree"] = len(mine & ref) / max(len(mine), len(ref), 1)
            m["daily_n"] = len(ref)
            if m["agree"] < STOP_AGREE:
                m["why"].append(f"日足で数えた取引との一致が {m['agree']:.0%}")
        out["methods"][mid] = m
    # 前に数えた2つの実ティックの記録と、同じ晩・同じ日の入る値と向きが同じか（出る値と損益は見ない）
    mine = {from_server(t["entry_time"]).astimezone(JST).date().isoformat(): t for t in trades if t["arm"] == "BUY"}
    out["same_night"] = _same(mine, {_day(r): r for r in nr12})
    mine = {from_server(t["entry_time"]).astimezone(JST).date().isoformat(): t for t in trades if t["arm"] == "F2"}
    out["same_lunch"] = _same(mine, {_day(r): r for r in np1 if r["strategy"] == "C"})
    for k, ids in (("same_night", ("NR10", "NR10F-Q3", "NR10F-Q4")), ("same_lunch", ("R10F-F2",))):
        n, ok = out[k]
        if not n or ok / n < STOP_SAME:
            for i in ids:
                out["methods"][i]["why"].append(f"前の実ティックの記録と同じ値が {ok}/{n}")
    return out


def _day(r):
    return (r.get("date") or r["entry_time"])[:10].replace(".", "-")


def _same(mine, ref):
    """→ (比べた数, 向きと入る値が1点以内で同じ数)"""
    ok = sum(d in mine and int(mine[d]["side"]) == int(r["side"]) and abs(float(mine[d]["entry_price"]) - float(r["entry_price"])) <= 1.0 for d, r in ref.items())
    return len(ref), ok


def render_check(ck):
    L = ["全体の食い違い：" + ("なし" if not ck["bad"] else f"🚨 {len(ck['bad'])}件 " + "／".join(ck["bad"][:3])),
         f"月曜の晩の入る値＝前の記録と同じ {ck['same_night'][1]}/{ck['same_night'][0]}・昼休みの入る値と向き {ck['same_lunch'][1]}/{ck['same_lunch'][0]}"]
    for k, m in ck["methods"].items():
        L.append(f"{k}: 注文 {m['orders']}・取引 {m['trades']}・損切り {m['sl']}・入れなかった等 {m['kinds']}・遅れ 中央値 {m['late_med']}秒 最大 {m['late_max']}秒"
                 f"・出るのが1時間より遅い {m['slow_exit']}" + (f"・日足との一致 {m['agree']:.0%}（日足 {m['daily_n']}回）" if "agree" in m else "")
                 + ("" if not m["why"] else " 🚨 " + "・".join(m["why"])))
    return "\n".join(L)


# ───────────── 数える（1回だけ） ─────────────
def values(t):
    """取引1つ → 費用後の％・費用前（約定の差）の％・スワップと手数料の％・R"""
    e, x, s, mpp = float(t["entry_price"]), float(t["exit_price"]), int(t["side"]), float(t["money_per_point"])
    g, fee = s * (x - e) / e * 100, (float(t["swap"]) + float(t["commission"])) / mpp / e * 100
    sl = float(t["stop_price"])
    risk = abs(e - sl) / e * 100 if sl > 0 else None
    return {"net": g + fee, "gross": g, "fee": fee, "r": (g + fee) / risk if risk else None, "risk": risk}


def stat(xs):
    n = len(xs)
    m = sum(xs) / n if n else None
    sd = statistics.stdev(xs) if n > 1 else 0
    return {"n": n, "mean": m, "win": sum(x > 0 for x in xs) / n if n else None, "t": m / (sd / math.sqrt(n)) if sd else None, "worst": min(xs) if xs else None}


def day_t(rows):
    """同じ日に入った取引はまとめて1つと数えた t（株価指数5つは同じ日に一緒に動くので、ふつうの t は大きく出すぎる）"""
    g = {}
    for d, v in rows:
        g.setdefault(d, []).append(v)
    n, G = sum(map(len, g.values())), len(g)
    if G < 2:
        return None
    m = sum(map(sum, g.values())) / n
    se = math.sqrt(sum((sum(v) - len(v) * m) ** 2 for v in g.values()) * G / (G - 1)) / n
    return m / se if se else None


def summarize(trades, daily, ck):
    import growth_yardstick as Y
    res = {}
    for mid, (name, unit) in METHODS.items():
        ts = [dict(t, **values(t), day=from_server(t["entry_time"]).astimezone(JST).date().isoformat()) for t in pick(trades, mid)]
        col = "r" if unit == "R" else "net"
        rows = [(t["day"], t[col]) for t in ts]
        s = stat([v for _d, v in rows])
        why = list(ck["methods"][mid]["why"])
        p = Y.part_dated(rows, *PERIOD) if rows else None
        res[mid] = dict(s, name=name, unit=unit, t_day=day_t(rows), gross=stat([t["gross"] for t in ts])["mean"], fee=stat([t["fee"] for t in ts])["mean"],
                        pct=stat([t["net"] for t in ts])["mean"], years={y: stat([v for d, v in rows if d[:4] == y]) for y in ("2025", "2026")},
                        symbols={q: stat([t[col] for t in ts if t["symbol"] == q]) for q in sorted({t["symbol"] for t in ts})},
                        money={"yen": p["yen"], "month": p["yen"] / p["months"], "final": 1_000_000 + p["yen"]} if p else None,
                        daily=stat([r for _a, _s, r in daily[mid]]) if mid in daily else None,
                        wd={q: stat([t["net"] for t in ts if wd_of(t["plan_in"]) == i]) for i, q in enumerate("月火水木")} if mid in ("NR10", "NR10F-Q4") else None,
                        ok=None if why else s["mean"] > 0, why=why)
    return res


def audit_rows(trades, mid):
    rows = []
    for t in pick(trades, mid):
        v, e = values(t), float(t["entry_price"])
        fee = round(max(-v["fee"], 0.0), 6)
        g = round(v["gross"] + max(v["fee"], 0.0), 6)
        r = {"study": f"{STUDY}-{mid}", "market": MARKET.get(t["symbol"], "index"), "symbol": t["symbol"], "side": int(t["side"]),
             "signal_time": from_server(t["plan_in"]).isoformat(), "entry_time": from_server(t["entry_time"]).isoformat(),
             "exit_time": from_server(t["exit_time"]).isoformat(), "entry_price": e, "exit_price": float(t["exit_price"]), "unit": "pct",
             "gross": g, "cost": fee, "net": round(g - fee, 6), "exit_reason": "SL" if t["reason"] == "SL" else "END", "period": "2025〜2026"}
        if v["risk"]:
            r.update(stop_price=float(t["stop_price"]), r=round(v["r"], 6))
        rows.append(r)
    return rows


def code_sha():
    h = hashlib.sha256()
    for f in CODE_FILES:
        with open(os.path.join(HERE, f), "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def render_run(res, sha, auds):
    f = lambda x, k=3: "—" if x is None else f"{x:+.{k}f}"  # noqa: E731
    L = [f"# RK-MT5 番付の「実際の値段でまだ確かめていない」手法9つ（{PERIOD[0]}〜{PERIOD[1]}・実際のティック・1回だけ）", "",
         f"- 道具の指紋 `{sha[:12]}`／費用＝売り買いの差＋いまの業者のスワップ（過去の日にも同じ額）＋手数料／1か月平均＝100万円の物差し", "",
         "| 手法 | 回数 | 勝率 | 1回の平均（費用後） | 単位 | 約定の差だけ（％） | スワップ・手数料（％） | t | 同じ日をまとめた t | いちばん悪い1回 | 2025年 | 2026年 | 日足で数えた平均 | 1か月平均 | 100万円→ | ③ |",
         "|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
    for k, v in res.items():
        y, m = v["years"], v["money"]
        L.append(f"| {k} {v['name']} | {v['n']} | {v['win']:.0%} | **{f(v['mean'])}** | {v['unit']} | {f(v['gross'])} | {f(v['fee'])} | {f(v['t'], 2)} | {f(v['t_day'], 2)} | {f(v['worst'], 2)} "
                 f"| {f(y['2025']['mean'])}（{y['2025']['n']}） | {f(y['2026']['mean'])}（{y['2026']['n']}） | {f((v['daily'] or {}).get('mean'))} "
                 f"| {m['month']:+,.0f}円 | {m['final']:,.0f}円 | {'◯' if v['ok'] else '✕' if v['ok'] is False else '— ' + '・'.join(v['why'])} |")
    L += ["", "## 銘柄ごと（単位は上と同じ）", ""]
    for k, v in res.items():
        if len(v["symbols"]) > 1:
            L.append(f"- {k}：" + "・".join(f"{s} {f(x['mean'])}（{x['n']}）" for s, x in v["symbols"].items()))
    for k, v in res.items():
        if v["wd"]:
            L.append(f"- {k} 曜日ごと（％）：" + "・".join(f"{s} {f(x['mean'])}（{x['n']}）" for s, x in v["wd"].items() if x["n"]))
    L += ["", "点検の指紋：" + "・".join(f"{k} `{a['fingerprint'][:12]}`" for k, a in auds.items()), "",
          "期間は元の手法を選んだ期間の中＝新しい証拠ではなく、実際の値段と費用での確認。研究の記録で、投資助言ではありません"]
    return "\n".join(L) + "\n"


def main(argv=None, root=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    for m in ("orders", "check", "run"):
        p = sub.add_parser(m)
        p.add_argument("--dir", required=True)
        if m != "orders":
            p.add_argument("--np1", required=True)
            p.add_argument("--nr12", required=True)
        if m == "run":
            p.add_argument("--out", required=True)
            p.add_argument("--waive", action="append", default=[], help="手法:点検の名前=理由")
    a = ap.parse_args(argv)
    if a.mode == "orders":
        import method_lab as M
        import nikkei_random_lab as N
        import nr9_mt5 as K
        specs = ml_specs()
        bars = {s: M.load_bars(s) for s in M.UNIVERSES["risk"]}
        from pillar_lab import fetch
        us = [str(d)[:10] for d in fetch("^GSPC", "1d", start="2024-12-01").index]
        out, daily = build(K.calendar_rows(N.tse_days()), us, bars, specs)
        os.makedirs(a.dir, exist_ok=True)
        for s, v in out.items():
            with open(os.path.join(a.dir, f"rk_orders_{s}.csv"), "w", encoding="ascii", newline="\n") as fh:
                w = csv.DictWriter(fh, ORDER_COLS, extrasaction="ignore", lineterminator="\n")
                w.writeheader()
                w.writerows(v)
            n = {}
            for o in v:
                n[o["arm"]] = n.get(o["arm"], 0) + 1
            print(s, len(v), n)
        with open(os.path.join(a.dir, "rk_daily.json"), "w", encoding="utf-8") as fh:
            json.dump(daily, fh)
        print("日足で数えた回数", {k: len(v) for k, v in daily.items()}, "道具の指紋", code_sha()[:12])
        return 0
    orders, trades, events = load(a.dir)
    with open(os.path.join(a.dir, "rk_daily.json"), encoding="utf-8") as fh:
        daily = json.load(fh)
    ck = check(orders, trades, events, daily, read_csv(a.np1, ("strategy", "entry_price")), read_csv(a.nr12, ("entry_price", "side")))
    if a.mode == "check":
        print(render_check(ck))
        return 0
    if os.path.exists(a.out):
        raise SystemExit(f"🚨 {a.out} がもうある＝1回だけ（回し直さない）")
    if ck["bad"]:
        raise SystemExit("🚨 作りの食い違いがある＝結果は書かない：" + "・".join(ck["bad"][:3]))
    import result_audit as RA
    waive = {}
    for x in a.waive:
        k, why = x.split("=", 1)
        mid, name = k.split(":", 1)
        waive.setdefault(mid, {})[name] = why
    auds = {}
    for mid in METHODS:
        if ck["methods"][mid]["why"]:
            continue
        m = ck["methods"][mid]
        miss = sum(m["kinds"].get(k, 0) for k in ("LATE", "NOREF", "ERROR")) / m["orders"]
        try:
            auds[mid] = RA.gate(audit_rows(trades, mid), RA.Context(kind="trade", one_at_a_time=False, missing_ratio=min(miss, 0.02)), f"{STUDY}-{mid}",
                                root=root, waivers=waive.get(mid) or {})
        except RA.AuditError as e:
            raise SystemExit(f"🚨 {mid}: {e}")
    res = summarize(trades, daily, ck)
    text = render_run(res, code_sha(), auds)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    with open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8") as fh:
        json.dump({"code_sha256": code_sha(), "period": PERIOD, "audits": {k: v["fingerprint"][:12] for k, v in auds.items()}, "check": ck, "result": res},
                  fh, ensure_ascii=False, indent=1, default=str)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
