# -*- coding: utf-8 -*-
"""ST1 番付の手法に損切りの幅を何段階も付け、いちばん利益が大きくなる幅を「古い期間で選び、新しい期間の実際の値段で確かめる」（1回だけ）。
2026-12-16 登録・オーナー「一番利益が大きくなる損切り幅を見つけてください。」。決まりは PILLAR_PREREG.md「ST1」。

古い期間＝日経は1分足（2019〜2024年）・S&P500 と毎日の新しい方法（ml-*）は日足（2008〜2024年）。
新しい期間＝MT5 のテスターの実際のティック（2025-01〜2026-11）。注文の一覧どおりに売買する手元の EA を使う。
買う量はいまのまま（％の手法＝1回 100万円ぶん・ml-*＝いまの損切り〔ATR の1.5倍〕で1万円の負けになる量）で、損切りの幅だけを変える。

  python stop_width_lab.py orders --dir <置き場>            注文の一覧 st_orders_<記号>.csv
  python stop_width_lab.py check  --dir <置き場> --raw <1分足の置き場>    作りの確かめ（損益は出さない）
  python stop_width_lab.py run    --dir <置き場> --raw <1分足の置き場> --out <結果.md>   1回だけ
⚠️ 研究の記録で、投資助言ではありません。注文の一覧と結果は手元だけ（送らない）。
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import lzma
import math
import os
import statistics
import sys

import numpy as np

import growth_yardstick as Y
import nikkei_overnight_lab as L
import nikkei_random_lab as N
import rk_mt5 as R

HERE = os.path.dirname(os.path.abspath(__file__))
STUDY = "ST1"
CODE_FILES = ("stop_width_lab.py", "rk_mt5.py", "method_lab.py", "nikkei_overnight_lab.py", "nikkei_random_lab.py", "growth_yardstick.py")
PCT = (0.3, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 0.0)       # 入った値から何％逆に動いたら切るか（0＝損切りなし）
ATR = (0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 0.0)                 # ml-*：最近14日の値動きの平均の何倍か（0＝損切りなし）
ML = ("ml-43870ac9", "ml-2fa538fb", "ml-5811f2aa")                         # ml-4518971c は番付から外れた＝入れない
NIGHT = ("NR10", "NR10F-Q3", "NR10F-Q4", "A1", "A2", "A3", "A4", "A5")
GROUPS = {"N": ("日経を夕方か引けに入り、翌朝に出る8本", NIGHT, PCT, 0.0), "L": ("日経を昼休みのあと15時まで持つ1本", ("R10F-F2",), PCT, 0.0),
          "T": ("S&P500を月末から翌月3日目まで持つ1本", ("R3-Q1",), PCT, 0.0), "M": ("株価指数などを日足の合図で買う3本", ML, ATR, 1.5)}
READ = ("NR10F-Q2",)                                                       # 読むだけ（デモで動いている月曜の晩の買い）
OLD = {"N": ("2019-01-04", "2024-12-30"), "L": ("2019-01-04", "2024-12-30"), "T": ("2008-01-01", "2024-12-31"), "M": ("2008-01-01", "2024-12-20")}
NEW = R.PERIOD
ALPHA = 0.05
SPREAD, FEE, SLIP = 8.7, 5.3, 5.0          # 日経（円）：売り買いの差・スワップと手数料（合わせて 14円）・損切りで出たときの滑り
TOM_COST = 0.06                            # S&P500 の1回の費用（％）
STOP_BASE = 0                              # いまの損切りの腕が、前に数えた実ティックの売買と1つでもちがえば止める
STOP_HIT = 0.90                            # 1分足の計算とテスターで「損切りに当たったか」が同じ割合（夜持ちの腕・幅ごと）
STOP_MISS = 0.02                           # 入れなかった注文の割合


def code_sha():
    h = hashlib.sha256()
    for f in CODE_FILES:
        with open(os.path.join(HERE, f), "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def name(w, unit="％"):
    return "なし" if not w else f"{w:g}{unit}"


# ───────────── 新しい期間：注文の一覧 ─────────────
def widen(rows, base_w):
    """もとの注文（1行）→ 幅ごとの注文。ml-* の stop_pct（1.5倍）は倍率で伸び縮みさせる"""
    out = []
    for r in rows:
        ml = r["arm"].startswith("ml-")
        for w in (ATR if ml else PCT):
            s = float(r["stop_pct"]) * w / base_w if ml else w / 100
            out.append(dict(r, arm=f"{r['arm']}~{w:g}", stop_pct=f"{s:.8f}" if w else "0"))
    return out


def nr9_rows(trades, cal, skip):
    """NR9-MT5 の売買（日と向き）→ 同じ時刻の注文。skip＝数えない晩（業者の CFD が休みの晩）"""
    out = []
    for t in trades:
        d, a = t["date"], t["strategy"]
        if (a, d) in skip or not R.PERIOD[0] <= d <= "2026-11-29":
            continue
        out.append(R.order(a, R.at(d, 15, 0, R.JST), 300, R.at(cal[d], 10 if a in ("A4", "A5") else 9, 0, R.JST), int(t["side"])))
    return out


def read_csv(p):
    with open(p, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def base_orders(rk_dir, nr9_dir):
    import nr9_mt5 as K
    cal_rows, tr = read_csv(os.path.join(nr9_dir, "nr9_calendar.csv")), read_csv(os.path.join(nr9_dir, "trade_nr9_trades.csv"))
    cal, days = K.load_cal(cal_rows), K.load_days(read_csv(os.path.join(nr9_dir, "trade_nr9_days.csv")))
    ts = K.to_trades(tr, cal, days)
    ok = {(t["arm"], t["date"].isoformat()) for t in K.counted(ts, cal, days)}
    skip = {(t["arm"], t["date"].isoformat()) for t in ts} - ok
    out = {}
    for s in sorted(set(R.SYMBOL.values())):
        out[s] = [r for r in read_csv(os.path.join(rk_dir, f"rk_orders_{s}.csv")) if r["arm"] != "ml-4518971c"]
    out["N225_JPY"] += nr9_rows(tr, {r["date"]: r["next1"] for r in cal_rows}, skip)
    return out


def write_orders(base, folder):
    os.makedirs(folder, exist_ok=True)
    for s, v in base.items():
        rows = sorted(widen(v, 1.5), key=lambda r: r["plan_in"])
        with open(os.path.join(folder, f"st_orders_{s}.csv"), "w", encoding="ascii", newline="\n") as fh:
            w = csv.DictWriter(fh, R.ORDER_COLS, extrasaction="ignore", lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
        print(s, "注文", len(rows), "腕", len({r["arm"] for r in rows}))


# ───────────── 新しい期間：テスターの売買 ─────────────
def load_new(folder):
    orders, trades, events = {}, [], []
    for s in sorted(set(R.SYMBOL.values())):
        orders[s] = R.read_csv(os.path.join(folder, f"st_orders_{s}.csv"), R.ORDER_COLS)
        trades += [dict(r, symbol=s) for r in R.read_csv(os.path.join(folder, f"st_trades_{s}.csv"), R.TRADE_COLS)]
        events += [dict(r, symbol=s) for r in R.read_csv(os.path.join(folder, f"st_events_{s}.csv"), ("arm", "plan_in", "kind"))]
    return orders, trades, events


def split(arm):
    b, w = arm.rsplit("~", 1)
    return b, float(w)


def in_method(mid, base, wd):
    if mid == "NR10F-Q2":
        return base == "BUY" and wd == 0
    return R.arm_of(mid, base, wd)


def new_rows(trades, orders):
    """→ {手法: {幅: [(日, ％か R, 損切りか)]}}。ml-* の R＝いまの損切り（1.5倍）の幅を1とした量"""
    unit = {}
    for s, v in orders.items():
        for o in v:
            b, w = split(o["arm"])
            if w == 1.5 and b.startswith("ml-"):
                unit[s, b, o["plan_in"]] = float(o["stop_pct"]) * 100
    out = {m: {} for m in methods()}
    for t in trades:
        b, w = split(t["arm"])
        v, wd = R.values(t)["net"], R.wd_of(t["plan_in"])
        if b.startswith("ml-"):
            v /= unit[t["symbol"], b, t["plan_in"]]
        day = R.from_server(t["entry_time"]).astimezone(R.JST).date().isoformat()
        for m in out:
            if in_method(m, b, wd):
                out[m].setdefault(w, []).append((day, v, t["reason"] == "SL"))
    return out


def methods():
    return [m for _n, ms, _w, _c in GROUPS.values() for m in ms] + list(READ)


def group_of(mid):
    return next((g for g, x in GROUPS.items() if mid in x[1]), "N")


# ───────────── 古い期間：日経の1分足 ─────────────
def load_raw(raw, first="2018-12-28", last="2024-12-31"):
    rows = []
    for f in sorted(os.listdir(raw)):
        d = f[:10]
        if not f.endswith(".bi5") or not first <= d <= last:
            continue
        with open(os.path.join(raw, f), "rb") as fh:
            body = fh.read()
        g = L.day_full(lzma.decompress(body) if body else b"")
        if g is not None:
            rows.append((dt.date.fromisoformat(d), g))
    return L.Grid(dict({"dates": np.array([N.ymd(d) for d, _ in rows], dtype=np.int64)}, **{k: np.array([g[i] for _, g in rows]) for i, k in enumerate("ohlcv")}))


def flat(g, d, jm):
    u, m = L.slot(d, jm)
    k = g.pos.get(N.ymd(u))
    return None if k is None else k * L.M_DAY + m


def live_minutes(g, d):
    i = flat(g, d, 9 * 60)
    return 0 if i is None else int(g.live.ravel()[i:i + 360].sum())


def nikkei_bases(g, tse, lo, hi):
    """→ [{arm, day, side, e, x（どちらも売値）, i0, i1（損切りを見る1分足の範囲）}]"""
    out, tse = [], sorted(tse)
    prev = dict(zip(tse[1:], tse[:-1]))
    O9 = {d: L.first_live(g, d, 540, 5) for d in tse}
    C15 = {d: L.last_live(g, d, 900, 15) for d in tse}
    mins = {d: live_minutes(g, d) for d in tse}

    def add(arm, d, side, e, x, dx):
        if e is None or x is None or not side:
            return
        i0, i1 = flat(g, d, e[1]), flat(g, dx, x[1])
        out.append({"arm": arm, "day": d.isoformat(), "side": side, "e": e[0], "x": x[0], "i0": i0 + 1, "i1": i1})

    for d in tse:                                                          # 昼休みと同じ向き
        if lo <= d.isoformat() <= hi:
            a, b = L.last_live(g, d, 690, 15), L.first_live(g, d, 750, 5)
            if a and b and C15[d]:
                k = len(out)
                add("F2", d, (b[0] > a[0]) - (b[0] < a[0]), b, C15[d], d)
                if len(out) > k:
                    out[-1]["i0"] -= 1                                     # 始値で入る＝その足から見る
                    out[-1]["i1"] += 1                                     # 14:59 の足の終値で出る＝その足まで見る
    for d, n, kind in L.nights(tse):
        if kind != "weekday" or not (lo <= d.isoformat() and n.isoformat() <= hi):
            continue
        e, x = L.point(g, "E", d, n), L.point(g, "X", d, n)
        add("BUY", d, 1, e, x, n)
        if d.weekday() == 3:
            add("THU", d, -1, e, x, n)
        p = prev.get(d)
        if not (p and O9[d] and C15[d] and C15[p]) or min(mins[d], mins[n], mins[p]) < 300:
            continue
        gap, move = O9[d][0] / C15[p][0] - 1, C15[d][0] / O9[d][0] - 1
        x9, x10 = O9[n], L.first_live(g, n, 600, 5)
        sign = lambda v: (v > 0) - (v < 0)  # noqa: E731
        add("A1", d, 1 if d.weekday() == 0 else 0, C15[d], x9, n)
        add("A2", d, -sign(gap) if abs(gap) > 0.005 else 0, C15[d], x9, n)
        add("A3", d, -sign(gap), C15[d], x9, n)
        add("A4", d, 1 if move < -0.005 else 0, C15[d], x10, n)
        add("A5", d, -sign(move) if abs(move) > 0.01 else 0, C15[d], x10, n)
    return out


def one(g, r, w):
    """1つの売買に幅 w（％・0＝なし）の損切り → (費用後の％, 損切りか)。買いは売値の安値・売りは買値（売値＋差）の高値で当たる。窓は始値で"""
    s, ent = r["side"], r["e"] + (SPREAD if r["side"] > 0 else 0)
    if w:
        sl = slice(r["i0"], r["i1"])
        o, live, stop = g.B["o"].ravel()[sl], g.live.ravel()[sl], ent * (1 - s * w / 100)
        with np.errstate(invalid="ignore"):
            hit = live & (g.B["l"].ravel()[sl] <= stop if s > 0 else g.B["h"].ravel()[sl] + SPREAD >= stop)
        if hit.any():
            i = int(np.argmax(hit))
            fill = min(o[i], stop) - SLIP if s > 0 else max(o[i] + SPREAD, stop) + SLIP
            return (s * (fill - ent) - FEE) / ent * 100, True
    fill = r["x"] + (0 if s > 0 else SPREAD)
    return (s * (fill - ent) - FEE) / ent * 100, False


def nikkei_rows(g, bases):
    out = {m: {w: [] for w in PCT} for m in NIGHT + ("R10F-F2",) + READ}
    for r in bases:
        wd = dt.date.fromisoformat(r["day"]).weekday()
        ms = [m for m in out if in_method(m, r["arm"], wd)]
        for w in PCT if ms else ():
            v, hit = one(g, r, w)
            for m in ms:
                out[m][w].append((r["day"], v, hit))
    return out


# ───────────── 古い期間：日足 ─────────────
def tom_rows(b, days, lo, hi):
    """月の最後から2日目の終値で買い、翌月の3日目の終値で売る。損切りは次の日からの日足の始値（窓）と安値で見る"""
    by, at = {}, {d: i for i, d in enumerate(b.dates)}
    for d in sorted(days):
        by.setdefault(d[:7], []).append(d)
    ks, out = sorted(by), {w: [] for w in PCT}
    for a, c in zip(ks, ks[1:]):
        if len(by[a]) < 2 or len(by[c]) < 3:
            continue
        d0, d1 = by[a][-2], by[c][2]
        if d0 not in at or d1 not in at or not (lo <= d0 and d1 <= hi):
            continue
        i, j = at[d0], at[d1]
        e = float(b.c[i])
        for w in PCT:
            x, hit = float(b.c[j]), False
            for k in range(i + 1, j + 1) if w else ():
                stop = e * (1 - w / 100)
                if min(b.o[k], b.l[k]) <= stop:
                    x, hit = float(min(b.o[k], stop)), True
                    break
            out[w].append((d0, (x / e - 1) * 100 - TOM_COST, hit))
    return out


def ml_rows(mid, spec, lo, hi, bars_of=None):
    """method_lab の数え方のまま、損切りの倍率だけを変える。R はいまの倍率（1.5）の幅を1とした量にそろえる"""
    import method_lab as M
    keep, out = M.SL_MULT, {}
    try:
        for w in ATR:
            M.SL_MULT = w or 1000.0
            bars = {s: (bars_of or M.load_bars)(s) for s in M.UNIVERSES[spec["universe"]]}
            out[w] = [(d, r * M.SL_MULT / keep, None) for d, _s, _t, r in M.trades_of(spec, bars, since=lo, until=hi)]
    finally:
        M.SL_MULT = keep
    return out


# ───────────── まとめ ─────────────
def money(rows, lo, hi):
    """→ {n, month（1か月平均・円）, final, worst, dd（いちばん深い落ち込み・円）, sl}"""
    p = Y.part_dated([(d, v) for d, v, _h in rows], lo, hi)
    day = {}
    for d, v, _h in rows:
        day[d] = day.get(d, 0.0) + v * Y.PER_UNIT
    top = cum = dd = 0.0
    for d in sorted(day):
        cum += day[d]
        top = max(top, cum)
        dd = max(dd, top - cum)
    return {"n": len(rows), "month": p["yen"] / p["months"], "yen": p["yen"], "months": p["months"], "worst": min((v for _d, v, _h in rows), default=None), "dd": dd,
            "sl": None if any(h is None for *_x, h in rows) else sum(h for *_x, h in rows)}


def diff_t(rows_by_method, w, cur):
    """幅 w といまの幅の、入った日ごとの差（手法は合計）→ {days, mean, t, p（片側・w のほうが上）}"""
    day = {}
    for by in rows_by_method:
        for x, s in ((w, 1), (cur, -1)):
            for d, v, _h in by.get(x, []):
                day[d] = day.get(d, 0.0) + s * v
    xs = list(day.values())
    sd = statistics.stdev(xs) if len(xs) > 2 else 0
    if not sd:
        return {"days": len(xs), "mean": 0.0, "t": 0.0, "p": 0.5}
    t = statistics.mean(xs) / (sd / math.sqrt(len(xs)))
    return {"days": len(xs), "mean": statistics.mean(xs), "t": t, "p": 0.5 * math.erfc(t / math.sqrt(2))}


def best(months, widths):
    """1か月平均がいちばん大きい幅（同じなら広いほう・なしがいちばん広い）"""
    return max(widths, key=lambda w: (round(months[w], 6), w or math.inf))


def judge(old, new):
    """old／new＝{手法: {幅: rows}} → 組ごとの選び（古い期間）と確かめ（新しい期間）"""
    tab = {}
    for m in methods():
        g = group_of(m)
        ws = GROUPS[g][2]
        tab[m] = {w: {"old": money(old[m].get(w, []), *OLD[g]), "new": money(new[m].get(w, []), *NEW)} for w in ws}
        for w in ws:
            a, b = tab[m][w]["old"], tab[m][w]["new"]
            tab[m][w]["all"] = (a["yen"] + b["yen"]) / (a["months"] + b["months"])
    out = {}
    for g, (_title, ms, ws, cur) in GROUPS.items():
        avg = {k: {w: statistics.mean(tab[m][w][k]["month"] if k != "all" else tab[m][w]["all"] for m in ms) for w in ws} for k in ("old", "new", "all")}
        pick = best(avg["old"], ws)
        d_new, d_old = diff_t([new[m] for m in ms], pick, cur), diff_t([old[m] for m in ms], pick, cur)
        if pick == cur:
            v = "いまのままがいちばん"
        elif avg["new"][pick] <= avg["new"][cur]:
            v = "✕ 新しい期間では、いまのままのほうが上"
        elif d_new["p"] < ALPHA / len(GROUPS):
            v = "✅ 新しい期間でも上"
        else:
            v = "△ 新しい期間でも上だが、たまたまの範囲"
        out[g] = {"pick": pick, "cur": cur, "avg": avg, "d_new": d_new, "d_old": d_old, "best_new": best(avg["new"], ws), "best_all": best(avg["all"], ws), "verdict": v}
    each = {m: {"old": best({w: tab[m][w]["old"]["month"] for w in tab[m]}, GROUPS[group_of(m)][2]),
                "new": best({w: tab[m][w]["new"]["month"] for w in tab[m]}, GROUPS[group_of(m)][2]),
                "all": best({w: tab[m][w]["all"] for w in tab[m]}, GROUPS[group_of(m)][2])} for m in tab}
    return out, tab, each


# ───────────── 作りの確かめ（損益は出さない） ─────────────
def check(orders, trades, events, rk_trades, nr9_trades, g, tse):
    bad, flat_o = [], [dict(o, symbol=s) for s, v in orders.items() for o in v]
    key = lambda x: (x["symbol"], x["arm"], x["plan_in"])  # noqa: E731
    by, seen = {key(o): o for o in flat_o}, {key(t) for t in trades}
    ev = {}
    for e in events:
        ev.setdefault(e["kind"], set()).add(key(e))
    done = seen.union(*ev.values()) if ev else seen
    lost = [k for k in by if k not in done]
    if lost:
        bad.append(f"売買も出来事も無い注文 {len(lost)}（例 {lost[0]}）")
    if len(seen) != len(trades) or not seen <= set(by):
        bad.append("一覧に無いか重なった売買")
    miss = {}
    for k in ("LATE", "NOREF", "ERROR"):
        for x in ev.get(k, ()):
            miss[split(x[1])[0]] = miss.get(split(x[1])[0], 0) + 1
    n_base = {}
    for o in flat_o:
        n_base[split(o["arm"])[0]] = n_base.get(split(o["arm"])[0], 0) + 1
    for b, n in miss.items():
        if n / n_base[b] > STOP_MISS:
            bad.append(f"{b}: 入れなかった注文 {n}/{n_base[b]}")
    # いまの損切りの腕＝前に数えた実ティックの売買と同じか
    px = lambda t: (round(float(t["entry_price"]), 5), round(float(t["exit_price"]), 5))  # noqa: E731
    now = {}
    for t in trades:
        b, w = split(t["arm"])
        if w == (1.5 if b.startswith("ml-") else 0):
            now[t["symbol"], b, t["plan_in"]] = px(t)
    ref = {(t["symbol"], t["arm"], t["plan_in"]): px(t) for t in rk_trades if t["arm"] != "ml-4518971c"}
    ref.update({("N225_JPY", t["strategy"], R.stamp(R.server(R.at(t["date"], 15, 0, R.JST)))): px(t) for t in nr9_trades})
    ref = {k: v for k, v in ref.items() if k in {(s, split(a)[0], p) for s, a, p in by}}
    diff = [k for k in set(now) | set(ref) if now.get(k) != ref.get(k)]
    if len(diff) > STOP_BASE:
        bad.append(f"いまの決まりの売買が前の記録とちがう {len(diff)}（例 {diff[0]} {now.get(diff[0])} {ref.get(diff[0])}）")
    # 1分足の計算（古い期間に使う）とテスターの「当たった・当たらない」
    hits, agree, sides = {}, {}, [0, 0]
    for t in trades:
        b, w = split(t["arm"])
        if t["symbol"] == "N225_JPY" and not b.startswith("ml-"):
            hits[b, w, R.from_server(t["entry_time"]).astimezone(R.JST).date().isoformat()] = (t["reason"] == "SL", int(t["side"]))
    if g is not None:
        for r in nikkei_bases(g, tse, NEW[0], "2026-09-23"):
            for w in PCT[:-1]:
                q = hits.get((r["arm"], w, r["day"]))
                if q is None:
                    continue
                if w == PCT[0]:
                    sides[0] += 1
                    sides[1] += q[1] == r["side"]
                if q[1] == r["side"]:
                    k = agree.setdefault(("昼" if r["arm"] == "F2" else "夜", w), [0, 0])
                    k[0] += 1
                    k[1] += one(g, r, w)[1] == q[0]
        for (a, w), (n, k) in agree.items():
            if k / n < STOP_HIT:
                bad.append(f"{a} {w:g}％: 1分足とテスターの当たり方が同じ {k}/{n}")
        if not agree:
            bad.append("1分足とくらべられた売買が無い")
    return {"bad": bad, "orders": len(flat_o), "trades": len(trades), "events": {k: len(v) for k, v in ev.items()}, "base_same": [len(ref) - len([k for k in diff if k in ref]), len(ref)],
            "sides": sides, "agree": {f"{a} {w:g}％": f"{k}/{n}" for (a, w), (n, k) in sorted(agree.items())}}


def render(out, tab, each, sha, auds):
    y = lambda v: "—" if v is None else f"{v:+,.0f}円"  # noqa: E731
    P = []
    for g, (title, ms, ws, cur) in GROUPS.items():
        u, r = ("倍" if g == "M" else "％"), out[g]
        P += [f"## {title}", "", f"- 古い期間で選んだ幅＝**{name(r['pick'], u)}**（いま＝{name(cur, u)}）→ **{r['verdict']}**",
              f"- 新しい期間の差 1日あたり {r['d_new']['mean']:+.4f}（{r['d_new']['days']}日・t {r['d_new']['t']:+.2f}・片側 p {r['d_new']['p']:.4f}／線 {ALPHA / len(GROUPS):.4f}）・古い期間の差 t {r['d_old']['t']:+.2f}",
              f"- 振り返りで、新しい期間だけなら {name(r['best_new'], u)}・両方を合わせると {name(r['best_all'], u)} がいちばん大きい", "",
              "| 損切り | 古い期間の1か月平均 | 新しい期間の1か月平均 | 合わせた1か月平均 | " + " | ".join(f"{m}（古い／新しい）" for m in ms) + " |", "|---|" + "---:|" * (3 + len(ms))]
        for w in ws:
            P.append(f"| {name(w, u)}{'（いま）' if w == cur else ''}{' ★' if w == r['pick'] else ''} | {y(r['avg']['old'][w])} | {y(r['avg']['new'][w])} | {y(r['avg']['all'][w])} | "
                     + " | ".join(f"{y(tab[m][w]['old']['month'])}／{y(tab[m][w]['new']['month'])}" for m in ms) + " |")
        P.append("")
    P += ["## 手法ごと（読むだけ）", "", "| 手法 | 古い期間でいちばん | 新しい期間でいちばん | 合わせていちばん |", "|---|---|---|---|"]
    for m, v in each.items():
        u = "倍" if m in ML else "％"
        P.append(f"| {m} | {name(v['old'], u)} | {name(v['new'], u)} | {name(v['all'], u)} |")
    P += ["", "## 負けの大きさ（読むだけ）", "", "| 手法 | 損切り | 回数（古い／新しい） | 損切りになった（古い／新しい） | いちばん悪い1回（古い／新しい） | いちばん深い落ち込み（古い／新しい） |", "|---|---|---|---|---|---|"]
    for m in tab:
        u = "倍" if m in ML else "％"
        for w, v in tab[m].items():
            a, b = v["old"], v["new"]
            P.append(f"| {m} | {name(w, u)} | {a['n']}／{b['n']} | {'—' if a['sl'] is None else a['sl']}／{b['sl']} | {a['worst']:+.2f}／{b['worst']:+.2f} | {a['dd']:,.0f}円／{b['dd']:,.0f}円 |")
    return "\n".join(["# ST1 損切りの幅さがし（古い期間で選び、新しい期間の実際の値段で確かめる・1回だけ）", "",
                      f"- 道具の指紋 `{sha[:12]}`／古い期間＝日経 {OLD['N'][0]}〜{OLD['N'][1]}（1分足・費用14円＋損切りの滑り5円）・日足 2008〜2024年／新しい期間＝{NEW[0]}〜{NEW[1]}（実際のティックと費用）",
                      "- 買う量はいまのまま（％の手法＝100万円ぶん・ml-*＝いまの損切りで1万円の負けになる量）。月20回まで・複利なし",
                      "- 点検の指紋：" + "・".join(f"{k} `{v['fingerprint'][:12]}`" for k, v in auds.items()), ""] + P) + "\n\n研究の記録で、投資助言ではありません\n"


def chart(sym):
    """Yahoo の日足の日付（指数そのもの）"""
    import urllib.parse
    import urllib.request
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1=1190000000&period2=1796000000&interval=1d"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as fh:
        j = json.load(fh)["chart"]["result"][0]
    off = dt.timedelta(seconds=j["meta"]["gmtoffset"])
    return sorted({(dt.datetime.fromtimestamp(t, dt.timezone.utc) + off).date().isoformat() for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]) if c})


def market_days(folder):
    p = os.path.join(folder, "st_days.json")
    if not os.path.exists(p):
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({"tse": chart("^N225"), "us": chart("^GSPC")}, fh)
    with open(p, encoding="utf-8") as fh:
        j = json.load(fh)
    return [dt.date.fromisoformat(d) for d in j["tse"]], j["us"]


def main(argv=None, root=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("orders", "check", "run"))
    ap.add_argument("--dir", required=True)
    ap.add_argument("--rk", default=os.path.join(HERE, "research", "mt5", "rk"))
    ap.add_argument("--nr9", default=os.path.join(HERE, "research", "mt5", "nr9"))
    ap.add_argument("--raw")
    ap.add_argument("--out")
    ap.add_argument("--waive", action="append", default=[], help="点検の名前=理由（どの手法にも）")
    a = ap.parse_args(argv)
    if a.mode == "orders":
        write_orders(base_orders(a.rk, a.nr9), a.dir)
        print("道具の指紋", code_sha()[:12])
        return 0
    orders, trades, events = load_new(a.dir)
    tse, us = market_days(a.dir)
    rk = [dict(r, symbol=s) for s in sorted(set(R.SYMBOL.values())) for r in read_csv(os.path.join(a.rk, f"rk_trades_{s}.csv"))]
    nr9 = read_csv(os.path.join(a.nr9, "trade_nr9_trades.csv"))
    ck = check(orders, trades, events, rk, nr9, load_raw(a.raw, "2025-01-01", "2026-09-30"), tse)
    print(json.dumps(ck, ensure_ascii=False, indent=1))
    g = load_raw(a.raw)
    bases = nikkei_bases(g, tse, *OLD["N"])
    n = {}
    for r in bases:
        n[r["arm"]] = n.get(r["arm"], 0) + 1
    print("古い期間の日経の売買の数", n, "道具の指紋", code_sha()[:12])
    if a.mode == "check":
        return 0
    if not a.out or os.path.exists(a.out):
        raise SystemExit("🚨 --out が無いか、もうある＝1回だけ（回し直さない）")
    if ck["bad"]:
        raise SystemExit("🚨 作りの食い違いがある＝結果は書かない：" + "・".join(ck["bad"][:3]))
    import method_lab as M
    import result_audit as RA
    old = nikkei_rows(g, bases)
    old["R3-Q1"] = tom_rows(M.load_bars("ES=F"), us, *OLD["T"])
    specs = R.ml_specs()
    for m in ML:
        old[m] = ml_rows(m, specs[m], *OLD["M"])
    out, tab, each = judge(old, new_rows(trades, orders))
    waive, auds = dict(x.split("=", 1) for x in a.waive), {}
    for m in [x for _t, ms, _w, _c in GROUPS.values() for x in ms]:
        w = out[group_of(m)]["pick"]
        ts = [dict(t, arm=split(t["arm"])[0]) for t in trades if split(t["arm"])[1] == w]
        rows = [dict(r, study=f"{STUDY}-{m}") for r in R.audit_rows(ts, m)]
        try:
            auds[m] = RA.gate(rows, RA.Context(kind="trade", one_at_a_time=False, missing_ratio=0.0), f"{STUDY}-{m}", root=root, waivers=waive)
        except RA.AuditError as e:
            raise SystemExit(f"🚨 {m}: {e}")
    text = render(out, tab, each, code_sha(), auds)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    with open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8") as fh:
        json.dump({"code_sha256": code_sha(), "audits": {k: v["fingerprint"][:12] for k, v in auds.items()}, "groups": out, "each": each, "table": tab, "check": ck}, fh, ensure_ascii=False, indent=1, default=str)
    print(text[:6000])
    return 0


if __name__ == "__main__":
    sys.exit(main())
