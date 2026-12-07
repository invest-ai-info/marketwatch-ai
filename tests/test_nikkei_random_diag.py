"""nikkei_random_diag.py（NR1 のデータの形を見るだけの道具）のテスト。作り物の値段だけを使う。"""
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nikkei_random_diag as D  # noqa: E402
import nikkei_random_lab as N  # noqa: E402


def _bars(days, flat_lunch_year=None, level=20000.0):
    rng = np.random.default_rng(3)
    n = len(days)
    o = level + rng.normal(0, 5, (n, N.N_MIN)).cumsum(axis=1)
    c = o + rng.normal(0, 2, (n, N.N_MIN))
    h, lo, v = np.maximum(o, c) + 1, np.minimum(o, c) - 1, np.ones((n, N.N_MIN))
    if flat_lunch_year:
        y = np.array([d.year == flat_lunch_year for d in days])
        for a in (o, h, lo, c):
            a[y, 150:211] = c[y, 149:150]
        v[y, 150:211] = 0
    return {"dates": np.array([N.ymd(d) for d in days]), "o": o, "h": h, "l": lo, "c": c, "v": v}


def test_flat_lunch_shows_in_the_hour_table_and_the_runs():
    days = [d for d in (dt.date(2017, 1, 2) + dt.timedelta(i) for i in range(500)) if d.weekday() < 5]
    B = _bars(days, flat_lunch_year=2017)
    rows = {r["year"]: r for r in D.year_rows(B, days)}
    assert rows[2017]["bucket"][5] == 0 and rows[2018]["bucket"][5] == 1
    assert rows[2017]["ge"][300] == 0 and rows[2018]["ge"][300] == rows[2018]["have"]
    assert rows[2017]["run_short"][1].startswith("11:30")
    md = D.render(list(rows.values()), D.month_table(B, days), [])
    assert "取引も損益も数えない" in md and "| 2017 |" in md


def test_price_ratio_against_n225():
    import pandas as pd
    days = [d for d in (dt.date(2024, 1, 1) + dt.timedelta(i) for i in range(60)) if d.weekday() < 5]
    B = _bars(days, level=40000.0)
    n225 = pd.DataFrame({"Open": B["o"][:, 0], "Close": B["c"][:, -1] / 1.01}, index=pd.to_datetime(days))
    p = D.price_rows(B, n225)[0]
    assert p["n"] == len(days) and abs(p["open_med"]) < 1e-9 and abs(p["close_med"] - 1.0) < 1e-6
    assert p["close_far"] == 0


def test_gap_row_shows_the_gap_through_the_stop():
    days = [dt.date(2024, 8, 5)]
    n = N.N_MIN
    o = np.full((1, n), 35000.0)
    o[0, 1:] = 35000.0 + np.arange(1, n) * 0.5
    o[0, 20:] -= 250.0                                     # 20本目の足が 250円下で始まる（窓）
    c = o + 0.2
    B = {"dates": np.array([N.ymd(d) for d in days]), "o": o, "h": np.maximum(o, c) + 0.1,
         "l": np.minimum(o, c) - 0.1, "c": c, "v": np.ones((1, n))}
    tr = D.q1_trades(B, [0])
    assert tr[0][2] == 0 and tr[0][3] == 20 and tr[0][6] == N.SL_K and tr[0][5] < -200
    md = D.gap_rows(B, [0], [0])
    assert "2024-08-05（月）" in md and "| 9:20 |" in md and "4R より悪い 1" in md


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"✅ {name}")
            except AssertionError as e:
                fails += 1
                print(f"❌ {name}: {e}")
    sys.exit(1 if fails else 0)
