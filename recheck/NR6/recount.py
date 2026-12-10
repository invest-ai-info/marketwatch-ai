#!/usr/bin/env python3
"""NR6 PS3ua-E5 の数え直し（登録の文だけから書いた独立版）。numpy と標準ライブラリのみ。"""
import argparse, csv, glob, os
import numpy as np

START, END = "2021-01-04", "2026-11-30"
SPLIT = "2025-01-01"
COST_YEN = 6.0
STOP_PCT = 0.005
LAST_ENTRY_BAR = 330  # 14:30 の足
HEADER = ["study", "market", "symbol", "side", "signal_time", "entry_time", "exit_time",
          "entry_price", "exit_price", "stop_price", "unit", "gross", "cost", "net", "r",
          "exit_reason", "period"]


def load_days(bars_dir):
    """日付 'YYYY-MM-DD' -> (o,h,l,c,v) の辞書（日付順に並べ直す）"""
    days = {}
    for p in sorted(glob.glob(os.path.join(bars_dir, "*.npz"))):
        z = np.load(p)
        for i, d in enumerate(z["dates"]):
            d = int(d)
            key = "%04d-%02d-%02d" % (d // 10000, d // 100 % 100, d % 100)
            days[key] = tuple(np.asarray(z[k][i], dtype=float) for k in "ohlcv")
    return days


def moved(day):
    o, h, l, c, v = day
    return (v > 0) | (h > l + 1e-9)


def read_tse(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip().split(",")[0].strip()
            if s and START <= s <= END:
                out.append(s)
    return sorted(set(out))


def ts(date, minute):
    return "%sT%02d:%02d:00+09:00" % (date, 9 + minute // 60, minute % 60)


def run(days, tse):
    counting = {d: (d in days and int(moved(days[d]).sum()) >= 300) for d in tse}
    up = {}
    for d in tse:
        if counting[d]:
            o, h, l, c, v = days[d]
            up[d] = c[359] > o[0]
    rows = []
    for i, d in enumerate(tse):
        if i < 3 or not counting[d]:
            continue
        prev = tse[i - 3:i]
        if not all(counting[p] and up[p] for p in prev):
            continue
        o, h, l, c, v = days[d]
        mv = np.nonzero(moved(days[d]))[0]
        mv = mv[mv >= 0]
        if len(mv) == 0:
            continue
        b = int(mv[0])
        if b > LAST_ENTRY_BAR:
            continue
        side = -1  # 逆向き＝売り
        ep = float(o[b])
        stop = ep * (1 + STOP_PCT)
        xp, reason, xb = float(c[359]), "END", 359
        for j in range(b, 360):
            if j > b and o[j] >= stop:
                xp, reason, xb = float(o[j]), "SL", j
                break
            if h[j] >= stop:
                xp, reason, xb = stop, "SL", j
                break
        gross = side * (xp - ep) / ep * 100
        cost = COST_YEN / ep * 100
        r = (side * (xp - ep) - COST_YEN) / (ep * STOP_PCT)
        rows.append(["NR6", "index", "JPN225-PS3ua-E5", side, ts(d, b), ts(d, b), ts(d, xb + 1),
                     repr(ep), repr(xp), repr(stop), "pct", repr(gross), repr(cost),
                     repr(gross - cost), repr(r), reason, "探す" if d < SPLIT else "確かめる"])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", required=True)
    ap.add_argument("--tse", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = run(load_days(a.bars), read_tse(a.tse))
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        w.writerows(rows)
    print("trades:", len(rows))


if __name__ == "__main__":
    main()
