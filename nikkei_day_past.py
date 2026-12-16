# -*- coding: utf-8 -*-
"""番付の「日経を昼に持つ」8本の過去の数字を、業者の実際の費用と 2019年からの1分足で数え直す（2026-12-16 オーナー「昼の手法も並べ直す」）。
決まり＝PILLAR_PREREG.md「100万円の物差し」の追記⑤。夜持ちの nikkei_night_past.py（追記④）の続き。
番付（edge_ranking.py）は、書き出した集計（edge-local-records.json の day）を読む。入る足・向き・出る足は、もとの検証の関数をそのまま呼ぶ。

  python nikkei_day_past.py check --raw <1分足の置き場> --dir <日付の表の置き場>                    回数だけ（損益は出さない）
  python nikkei_day_past.py run   --raw … --dir … --mt5 <テスターの取引の置き場> --out <結果.json>   1回だけ
⚠️ 研究の記録で、投資助言ではありません。
"""
import argparse
import csv
import datetime as dt
import json
import lzma
import os
import statistics
import sys

import numpy as np

import nikkei_entry_search as E
import nikkei_entry_search4 as S4
import nikkei_night_past as P
import nikkei_portfolio_lab as NP
import nikkei_random_lab as N
import stop_width_lab as S

LO, HI = P.LO, P.HI
LIVE = 200                                  # 動いた足がこれ未満の日は数えない（もとの検証は300＝2019年は静かな日が多く4割が落ちる）
PICKED = ("2021", "2024")                   # NR5・NR6 を選ぶのに使った年＝数えない（物差しの決まり4）
OUT_OF_PICK = ("NR6", "NR5-D", "NR5-N")
NR8 = {"NR8F-A1": ("ZFo", "E0"), "NR8F-A2": ("FFL", "E0"), "NR8F-A3": ("RN500o", "E5")}
IDS = ("NR6", "NR5-D", "NR5-N", "R10F-F1", "R10F-F2", "NR8F-A1", "NR8F-A2", "NR8F-A3")
BAND = {"朝": ("NR6", "NR5", "NR8F-A1", "NR8F-A3"), "昼": ("R10F-F2", "NR8F-A2")}      # 費用を測る取引（F1 は F2 の一部・NR5 は2つの条件を合わせた1本）
BAND_OF = {"NR6": "朝", "NR5-D": "朝", "NR5-N": "朝", "NR8F-A1": "朝", "NR8F-A3": "朝", "R10F-F1": "昼", "R10F-F2": "昼", "NR8F-A2": "昼"}


def load_days(raw, first="2018-12-01", last="2026-12-01"):
    """1分足の置き場 → もとの検証と同じ形の表（日本時間 9:00〜14:59 の360本）"""
    ds, gs = [], []
    for f in sorted(os.listdir(raw)):
        d = f[:10]
        if f.endswith(".bi5") and first <= d <= last and dt.date.fromisoformat(d).weekday() < 5:
            with open(os.path.join(raw, f), "rb") as fh:
                body = fh.read()
            g = N.day_grid(lzma.decompress(body)) if body else None
            if g is not None:
                ds.append(N.ymd(dt.date.fromisoformat(d)))
                gs.append(g)
    return dict({"dates": np.array(ds, dtype=np.int64)}, **{k: np.array([g[i] for g in gs]) for i, k in enumerate("ohlcv")})


def ny_rows(folder, fetch=None):
    """ダウとナスダックの日足の終値（1回取ったら手元の表を使う）"""
    p = os.path.join(folder, "st_ny.json")
    if not os.path.exists(p):
        with open(p, "w", encoding="utf-8") as fh:
            json.dump({k: (fetch or closes)(s) for k, s in (("DJI", "^DJI"), ("IXIC", "^IXIC"))}, fh)
    with open(p, encoding="utf-8") as fh:
        return {k: [(dt.date.fromisoformat(d), c) for d, c in v] for k, v in json.load(fh).items()}


def closes(sym):
    import urllib.parse
    import urllib.request
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?period1=1530000000&period2=1796000000&interval=1d"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as fh:
        j = json.load(fh)["chart"]["result"][0]
    off = dt.timedelta(seconds=j["meta"]["gmtoffset"])
    return sorted([(dt.datetime.fromtimestamp(t, dt.timezone.utc) + off).date().isoformat(), float(c)]
                  for t, c in zip(j["timestamp"], j["indicators"]["quote"][0]["close"]) if c)


def use_days(B, tse, live):
    have = {int(x): k for k, x in enumerate(B["dates"])}
    m = ((B["v"] > 0) | (B["h"] > B["l"] + N.EPS)).sum(axis=1)
    return [have[N.ymd(d)] for d in tse if N.ymd(d) in have and m[have[N.ymd(d)]] >= live]


def make(B, use, tse, ny):
    """→ [{id, day, side, e, p（費用の前・円）, j, x, kind}]。NR5 は2つの条件を別々に、費用を測る用に合わせた1本（NR5）も出す"""
    dates, trades, _sk, ny_days = NP.make_trades(B, use, tse, dict(ny, USDJPY=[]))
    out = []

    def put(i, di, j, x, s, e, p, kind):
        if LO <= dates[di].isoformat() <= HI:
            out.append({"id": i, "day": dates[di].isoformat(), "side": int(s), "e": float(e), "p": float(p), "j": int(j), "x": int(x), "kind": int(kind)})

    name = {"A": "NR6", "B": "NR5", "C": "R10F-F1", "C2": "R10F-F2"}
    for t in trades:
        if t["s"] in name:
            put(name[t["s"]], t["di0"], t["j"], t["x"], t["side"], t["e"], t["p"], t["kind"])
            for a in t.get("arms") or "":
                put(f"NR5-{a}", t["di0"], t["j"], t["x"], t["side"], t["e"], t["p"], t["kind"])
    _d, xs = S4.contexts(B, use, tse)
    ei = [e[0] for e in E.EXITS]
    for di, k in enumerate(use):
        o, h, lo, c, v = (B[q][k] for q in "ohlcv")
        ent = S4.day_entries(o, h, lo, c, v, xs[di])
        for i, (rule, ex) in NR8.items():
            if rule in ent:
                j, s = ent[rule]
                x, p, kind = E.exit_all(o, h, lo, c, j, s)[ei.index(ex)]
                put(i, di, j, x, s, o[j], p, kind)
    return out


def tester(folder):
    """手元のテスターの取引 → {(手法, 日, 向き): 費用後の円}"""
    out = {}

    def rows(*p):
        with open(os.path.join(folder, *p), encoding="utf-8-sig", newline="") as fh:
            return list(csv.DictReader(fh))

    def put(i, d, t):
        s, mpp = int(t["side"]), float(t["money_per_point"])
        out[i, d, s] = s * (float(t["exit_price"]) - float(t["entry_price"])) + (float(t["swap"]) + float(t["commission"])) / mpp

    for t in rows("rk", "np1_trades.csv"):
        if t["strategy"] in "AB":
            put({"A": "NR6", "B": "NR5"}[t["strategy"]], t["date"], t)
    for t in rows("nr8", "trade_nr8_trades.csv"):
        if f"NR8F-{t['strategy']}" in NR8:
            put(f"NR8F-{t['strategy']}", t["date"], t)
    for t in rows("rk", "rk_trades_N225_JPY.csv"):
        if t["arm"] == "F2":
            put("R10F-F2", S.R.from_server(t["entry_time"]).astimezone(S.R.JST).date().isoformat(), t)
    return out


def cost(trades, net):
    """同じ日・同じ向きの取引どうしで、1分足の費用前 − テスターの費用後 ＝ 実際の費用（円）。朝に入る形と昼から入る形で1つずつ"""
    xs = {}
    for t in trades:
        k = (t["id"], t["day"], t["side"])
        if k in net:
            xs.setdefault(t["id"], []).append(t["p"] - net[k])
    fee = {b: round(statistics.mean([x for i in ids for x in xs.get(i, [])]), 1) for b, ids in BAND.items()}
    return fee, {i: [len(v), round(statistics.mean(v), 1)] for i, v in sorted(xs.items())}


def rows_of(trades, rid, fee, all_years=False):
    return [(t["day"], (t["p"] - fee) / t["e"] * 100) for t in trades
            if t["id"] == rid and (all_years or rid not in OUT_OF_PICK or not PICKED[0] <= t["day"][:4] <= PICKED[1])]


def audit_rows(trades, rid, fee):
    out = []
    at = lambda d, m: S.R.at(d, 9 + m // 60, m % 60, S.R.JST).isoformat()  # noqa: E731
    keep = {d for d, _v in rows_of(trades, rid, fee)}
    for t in trades:
        if t["id"] == rid and t["day"] in keep:
            g, c = round(t["p"] / t["e"] * 100, 6), round(fee / t["e"] * 100, 6)
            out.append({"study": f"DAY19-{rid}", "market": "index", "symbol": "N225", "side": t["side"], "signal_time": at(t["day"], t["j"]), "entry_time": at(t["day"], t["j"]),
                        "exit_time": at(t["day"], t["x"] + 1), "entry_price": t["e"], "exit_price": t["e"] + t["side"] * t["p"], "unit": "pct", "gross": g, "cost": c,
                        "net": round(g - c, 6), "exit_reason": ("TP", "SL", "END")[t["kind"]], "period": "2019〜2026"})
    return out


def night_again(raw, folder, fee):
    """夜持ちの NR9F の5本も、数える日の線を同じ 200 にそろえて数え直す（費用は追記④の値のまま）。stop_width_lab の線は300の直書き＝足の数に差を足して同じ意味にする"""
    real = S.live_minutes
    S.live_minutes = lambda g, d: real(g, d) + 300 - LIVE
    try:
        tse, _us = S.market_days(folder)
        bases = S.nikkei_bases(S.load_raw(raw, "2018-12-28", "2026-12-01"), tse, LO, HI)
    finally:
        S.live_minutes = real
    return bases, {r: P.stat(P.rows_of(bases, m, fee)) for r, m in P.IDS.items()}


def main(argv=None, root=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=("check", "run"))
    for a, need in (("--raw", True), ("--dir", True), ("--mt5", False), ("--night", False), ("--out", False)):
        ap.add_argument(a, required=need)
    a = ap.parse_args(argv)
    B = load_days(a.raw)
    tse = [d for d in S.market_days(a.dir)[0] if dt.date(2018, 12, 1) <= d <= dt.date(2026, 12, 1)]
    ny = ny_rows(a.dir)
    trades = make(B, use_days(B, tse, LIVE), tse, ny)
    count = {i: {} for i in IDS}
    for t in trades:
        if t["id"] in count:
            count[t["id"]][t["day"][:4]] = count[t["id"]].get(t["day"][:4], 0) + 1
    print("数える日", len(use_days(B, [d for d in tse if d.isoformat() >= LO], LIVE)))
    for i, v in count.items():
        print(i, sum(v.values()), v)
    if a.mode == "check":
        return 0
    import result_audit as RA
    fee, each = cost(trades, tester(a.mt5))
    old = make(B, use_days(B, [d for d in tse if d.year >= 2021], N.MIN_LIVE), [d for d in tse if d.year >= 2021], ny)
    out = {"cost": fee, "cost_each": each, "live": LIVE, "rows": {}, "audits": {}, "pick": {}, "check": {}}
    why = {"A5": "ほかの手法と入った日が重なる", "A6": "2026年は11月まで・NR5 と NR6 は選ぶのに使った2021〜2024年を数えない", "A7": "いつも決まった時刻なので入れ物が少ない"}
    for i in IDS:
        f = fee[BAND_OF[i]]
        out["rows"][i] = dict(P.stat(rows_of(trades, i, f)), fee=f, segs=[[LO, "2020-12-31"], ["2025-01-01", HI]] if i in OUT_OF_PICK else [[LO, HI]])
        if i in OUT_OF_PICK:
            out["pick"][i] = P.stat([x for x in rows_of(trades, i, f, True) if PICKED[0] <= x[0][:4] <= PICKED[1]])
        out["check"][i] = P.stat(rows_of(old, i, 6.0, True))
        out["audits"][i] = RA.gate(audit_rows(trades, i, f), RA.Context(kind="trade"), f"DAY19-{i}", root=root, waivers=why)["fingerprint"][:12]
    with open(a.night, encoding="utf-8") as fh:
        n4 = json.load(fh)
    bases, again = night_again(a.raw, a.dir, n4["cost"])
    out["night"] = {"cost": n4["cost"], "rows": again, "audits": {}}
    for r, m in P.IDS.items():
        out["night"]["audits"][r] = RA.gate(P.audit_rows(bases, r, m, n4["cost"]), RA.Context(kind="trade"), f"NIGHT19-{r}", root=root, waivers=why)["fingerprint"][:12]
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("実際の費用", fee, each)
    for k in ("rows", "pick"):
        for i, r in out[k].items():
            print(k, i, r["n"], f"{r['mean']:+.4f}％", r["t"], {y: f"{v[1]:+.3f}" for y, v in r["years"].items()})
    for r, v in again.items():
        print("夜", r, n4["rows"][r]["n"], "→", v["n"], f"{n4['rows'][r]['mean']:+.4f} → {v['mean']:+.4f}％", v["t"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
