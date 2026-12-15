# -*- coding: utf-8 -*-
"""WR1 Q2 の数え直し（登録の文だけを読んで書いた道具）。
Q2 の週の値＝組の全銘柄の持った1週間の平均 − 物差しの上の10％の持った1週間の平均（費用は引かない）。
実行: python recheck/WR1/recount.py --out recount-rows.csv
"""
import argparse
import csv
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import momentum_lab as ML  # noqa: E402

FIRST_DAY = dt.date(2003, 1, 6)
LAST_DAY = dt.date(2026, 11, 27)
TV_MIN = 10.0          # 億円
TV_N = 20
MIN_IND = 5
MIN_UNIVERSE = 100
FRAC = 0.10
SPLIT = dt.date(2013, 1, 1)
FIELDS = ["study", "market", "symbol", "side", "signal_time", "entry_time", "exit_time", "entry_price",
          "exit_price", "stop_price", "unit", "gross", "cost", "net", "r", "exit_reason", "period"]


def week_of(ordinal):
    """月曜〜日曜の週の番号（ordinal 1 = 0001-01-01 は月曜）"""
    return (np.asarray(ordinal, dtype=np.int64) - 1) // 7


def week_table(cal):
    """取引日（序数の配列）→ {週: (最初の取引日, 最後の取引日)}"""
    cal = np.unique(np.asarray(cal, dtype=np.int64))
    wk = week_of(cal)
    out = {}
    for w in np.unique(wk):
        d = cal[wk == w]
        out[int(w)] = (int(d[0]), int(d[-1]))
    return out


def decision_weeks(cal):
    """決める週のリスト [(w, 前の週の最後, 今週の最後, 次の週の最初, その次の週の最初, 次の週の末日)]"""
    tab = week_table(cal)
    out = []
    for w in sorted(tab):
        if not all(x in tab for x in (w - 1, w + 1, w + 2)):
            continue
        last = tab[w][1]
        if not (FIRST_DAY.toordinal() <= last <= LAST_DAY.toordinal()):
            continue
        out.append((w, tab[w - 1][1], last, tab[w + 1][0], tab[w + 2][0], tab[w + 1][1]))
    return out


def stock_panel(day, vals, weeks):
    """1銘柄 → 週ごとの値（無ければ NaN）。ret＝騰落・tv＝売買代金(億円)・hold＝持った1週間"""
    day = np.asarray(day, dtype=np.int64)
    v = np.asarray(vals, dtype=float)
    o, h, l, c, vol = v[:, 0], v[:, 1], v[:, 2], v[:, 3], v[:, 4]
    P, Q, _, _ = ML.clean_index(day, o, h, l, c)
    n = len(day)
    cs = np.r_[0.0, np.cumsum(c * vol)]
    tv20 = np.full(n, np.nan)
    if n >= TV_N:
        tv20[TV_N - 1:] = (cs[TV_N:] - cs[:-TV_N]) / TV_N / 1e8
    nW = len(weeks)
    ret = np.full(nW, np.nan)
    tv = np.full(nW, np.nan)
    hold = np.full(nW, np.nan)

    def at(d):
        i = int(np.searchsorted(day, d))
        return i if i < n and day[i] == d else -1

    for k, (w, prev, last, f1, f2, wend) in enumerate(weeks):
        il, ip, i1 = at(last), at(prev), at(f1)
        if il < 0 or ip < 0 or i1 < 0:
            continue
        ret[k] = P[il] / P[ip] - 1
        tv[k] = tv20[il]
        i2 = at(f2)
        if i2 >= 0:
            ex = Q[i2]
        else:
            j = int(np.searchsorted(day, wend, side="right")) - 1
            ex = P[j]
        hold[k] = ex / Q[i1] - 1
    return ret, tv, hold


def build_panel(series, weeks):
    codes = sorted(series)
    R = np.full((len(codes), len(weeks)), np.nan)
    TV, H = R.copy(), R.copy()
    for i, c in enumerate(codes):
        R[i], TV[i], H[i] = stock_panel(series[c][0], series[c][1], weeks)
    return codes, R, TV, H


def pick_week(codes, sector_of, ret, tv, hold):
    """1週ぶん → (組の平均, 上10％の平均, 組の数) か None。codes は並んだ順（コード昇順）"""
    ok = np.isfinite(ret) & np.isfinite(hold) & np.isfinite(tv) & (tv >= TV_MIN)
    sec = np.array([sector_of.get(c) or "" for c in codes], dtype=object)
    ok &= np.array([s != "" for s in sec])
    idx = np.nonzero(ok)[0]
    if len(idx) == 0:
        return None
    names, inv = np.unique(sec[idx].astype(str), return_inverse=True)
    cnt = np.bincount(inv)
    keep = cnt[inv] >= MIN_IND
    idx, inv = idx[keep], inv[keep]
    if len(idx) < MIN_UNIVERSE:
        return None
    # 業種ごとの平均（自分も入れる）
    cnt = np.bincount(inv)
    mean = np.bincount(inv, weights=ret[idx]) / cnt
    score = ret[idx] - mean[inv]
    k = int(round(FRAC * len(idx)))
    # 大きい順・同じ値ならコードの小さい順（codes はコード昇順なので添字の小さい順）
    order = np.lexsort((idx, -score))
    top = idx[order[:k]]
    return float(hold[idx].mean()), float(hold[top].mean()), int(len(idx))


def iso(ordinal, hh, mm):
    d = dt.date.fromordinal(int(ordinal))
    return dt.datetime(d.year, d.month, d.day, hh, mm).isoformat() + "+09:00"


def weekly_rows(series, sector_of, cal):
    """{code: (日, 値)}・{code: 業種}・取引日の序数 → CSV の行（dict）のリスト"""
    weeks = decision_weeks(cal)
    codes, R, TV, H = build_panel(series, weeks)
    rows = []
    for k, (w, prev, last, f1, f2, wend) in enumerate(weeks):
        r = pick_week(codes, sector_of, R[:, k], TV[:, k], H[:, k])
        if r is None:
            continue
        uni, top, _ = r
        gross = round((uni - top) * 100, 6)
        rows.append({
            "study": "WR1-Q2", "market": "jp", "symbol": "basket", "side": -1,
            "signal_time": iso(last, 15, 30), "entry_time": iso(f1, 9, 0), "exit_time": iso(f2, 9, 0),
            "entry_price": 100.0, "exit_price": round(100.0 - gross, 6), "stop_price": "", "unit": "pct",
            "gross": gross, "cost": 0, "net": gross, "r": "", "exit_reason": "TIME",
            "period": "昔（〜2012年）" if dt.date.fromordinal(last) < SPLIT else "最近（2013年〜）"})
    return rows


def write_csv(rows, path):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=FIELDS)
        wr.writeheader()
        wr.writerows(rows)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="recount-rows.csv")
    a = ap.parse_args(argv)
    import jp_bars
    stocks, _ = jp_bars.load_universe()
    fetch = jp_bars.fetcher()
    series, missing, cal = ML.load(sorted(stocks), fetch)
    sector_of = {c: ((stocks[c] or {}).get("sector") or "") for c in series}
    rows = weekly_rows(series, sector_of, cal)
    write_csv(rows, a.out)
    print(f"stocks={len(stocks)} missing={missing} weeks={len(rows)} -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
