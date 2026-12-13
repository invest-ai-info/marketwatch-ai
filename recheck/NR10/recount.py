#!/usr/bin/env python3
"""NR10 数え直し：登録の文だけから書いた道具（損益の合計は出さない）。"""
import argparse, csv, glob, os
from datetime import date, datetime, timedelta, timezone

import numpy as np

START, END = date(2021, 1, 4), date(2026, 11, 30)
SWITCH = date(2024, 11, 5)  # この日の晩から引けは 15:45
JST = timezone(timedelta(hours=9))
COST_POINTS = 1.0
COLS = ["study", "market", "symbol", "side", "signal_time", "entry_time", "exit_time",
        "entry_price", "exit_price", "stop_price", "unit", "gross", "cost", "net", "r",
        "exit_reason", "period"]


def load_bars(folder):
    """UTC の日 -> (年の配列の辞書, 行番号)。年のファイルは1回だけ解凍する。"""
    days = {}
    for p in sorted(glob.glob(os.path.join(folder, "*.npz"))):
        with np.load(p) as z:
            dates = z["dates"]
            arrs = {k: np.asarray(z[k], dtype=float) for k in ("o", "h", "l", "c", "v")}
        for i, d in enumerate(dates):
            days[int(d)] = (arrs, i)
    return days


def bar_at(days, jst_dt):
    """JST の分の頭の時刻 -> (o,h,l,c,v) か None。"""
    u = jst_dt.astimezone(timezone.utc)
    row = days.get(u.year * 10000 + u.month * 100 + u.day)
    if row is None:
        return None
    arrs, i = row
    m = u.hour * 60 + u.minute
    return tuple(arrs[k][i, m] for k in ("o", "h", "l", "c", "v"))


def moved(b):
    o, h, l, c, v = b
    return bool((v > 0) or (h > l))  # NaN は比べると False＝動いていない


def jst(d, hh, mm):
    return datetime(d.year, d.month, d.day, hh, mm, tzinfo=JST)


def entry_for(days, d):
    """引けの直前15分で最後に値が動いた足の終値。(価格, 足の始まり) か None。"""
    close = (15, 45) if d >= SWITCH else (15, 15)
    end = jst(d, *close)
    for k in range(1, 16):  # 引けの1分前 ... 15分前（後ろから探す）
        t = end - timedelta(minutes=k)
        b = bar_at(days, t)
        if b is not None and moved(b) and np.isfinite(b[3]):
            return float(b[3]), t
    return None


def exit_for(days, d):
    """8:45〜8:49 で最初に値が動いた足の始値。(価格, 足の始まり) か None。"""
    for k in range(5):
        t = jst(d, 8, 45 + k)
        b = bar_at(days, t)
        if b is not None and moved(b) and np.isfinite(b[0]):
            return float(b[0]), t
    return None


def period_of(d):
    return "2021〜22" if d.year <= 2022 else ("2023〜24" if d.year <= 2024 else "2025〜26")


def read_tse(path):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            s = line.strip().split(",")[0].strip()
            if not s:
                continue
            d = date.fromisoformat(s)
            if START <= d <= END:
                out.append(d)
    return sorted(set(out))


def count(days, tse_days):
    rows = []
    for a, b in zip(tse_days, tse_days[1:]):
        if b - a != timedelta(days=1):  # 平日の晩だけ（金曜・連休の前は入れない）
            continue
        en, ex = entry_for(days, a), exit_for(days, b)
        if en is None or ex is None:
            continue
        (pe, te), (px, tx) = en, ex
        te_end = te + timedelta(minutes=1)
        gross = (px - pe) / pe * 100
        cost = COST_POINTS / pe * 100
        rows.append(["NR10", "index", "JPN225", 1, te_end.isoformat(), te_end.isoformat(),
                     tx.isoformat(), pe, px, "", "pct", round(gross, 6), round(cost, 6),
                     round(gross - cost, 6), "", "TIME", period_of(a)])
    return rows


def run(bars, tse, out):
    rows = count(load_bars(bars), read_tse(tse))
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(COLS)
        w.writerows(rows)
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", required=True)
    ap.add_argument("--tse", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    print("数えた晩の数:", run(a.bars, a.tse, a.out))


if __name__ == "__main__":
    main()
