# -*- coding: utf-8 -*-
"""nikkei_day_past.py（番付の昼の手法8本の数え直し）のテスト。通信なし・見本の値だけ。"""
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nikkei_day_past as D  # noqa: E402


def T(i, day, side, p, e=40000.0, j=0, x=359, kind=2):
    return {"id": i, "day": day, "side": side, "e": e, "p": p, "j": j, "x": x, "kind": kind}


def test_cost_pairs_same_day_same_side_by_band():
    ts = [T("NR6", "2025-01-06", -1, 100.0), T("NR5", "2025-01-07", -1, 50.0), T("NR8F-A1", "2025-01-08", 1, 10.0), T("R10F-F2", "2025-01-06", 1, 30.0),
          T("R10F-F1", "2025-01-06", 1, 30.0), T("NR8F-A2", "2025-01-10", 1, 20.0), T("NR5-D", "2025-01-07", -1, 50.0)]
    net = {("NR6", "2025-01-06", -1): 88.0, ("NR5", "2025-01-07", -1): 40.0, ("NR8F-A1", "2025-01-08", -1): -99.0, ("R10F-F2", "2025-01-06", 1): 21.0, ("NR8F-A2", "2025-01-10", 1): 13.0}
    fee, each = D.cost(ts, net)                             # 向きがちがう NR8F-A1 は使わない・F1 と NR5-D は F2 と NR5 の一部＝二重に数えない
    assert fee == {"朝": 11.0, "昼": 8.0} and each == {"NR5": [1, 10.0], "NR6": [1, 12.0], "NR8F-A2": [1, 7.0], "R10F-F2": [1, 9.0]}
    assert set(D.BAND_OF) == set(D.IDS) and len(D.IDS) == 8


def test_pick_years_are_not_counted():
    ts = [T("NR6", d, -1, 110.0) for d in ("2019-05-07", "2020-12-30", "2021-01-04", "2024-12-30", "2025-01-06")]
    assert [d for d, _v in D.rows_of(ts, "NR6", 10.0)] == ["2019-05-07", "2020-12-30", "2025-01-06"] and abs(D.rows_of(ts, "NR6", 10.0)[0][1] - 0.25) < 1e-9
    assert len(D.rows_of(ts, "NR6", 10.0, True)) == 5
    assert len(D.rows_of([dict(t, id="NR8F-A3") for t in ts], "NR8F-A3", 10.0)) == 5


def test_make_uses_the_original_rules():
    """3日続けて上げた翌朝だけ NR6・週の最後の日の14時だけ NR8F-A2・昼休みの動きの向きに R10F"""
    days = [dt.date(2025, 1, 6) + dt.timedelta(days=i) for i in (0, 1, 2, 3, 4, 7)]
    n, rows = D.N.N_MIN, []
    for i, _d in enumerate(days):
        o = np.full(n, 40000.0) + (np.arange(n) * 0.5 if i < 3 else 0)     # はじめの3日だけ上げる
        o[210:] += 100.0                                                   # 昼休みの間に +100円
        rows.append((o, o + 2, o - 2, o.copy(), np.ones(n)))
    B = dict({"dates": np.array([D.N.ymd(d) for d in days])}, **{k: np.array([r[i] for r in rows]) for i, k in enumerate("ohlcv")})
    use = D.use_days(B, days, D.LIVE)
    ny = {"DJI": [(dt.date(2025, 1, 2), 100.0), (dt.date(2025, 1, 3), 102.0)] + [(d, 102.0) for d in days[:5]], "IXIC": [(dt.date(2025, 1, 2), 100.0), (dt.date(2025, 1, 3), 100.1)]}
    got = {(t["id"], t["day"]) for t in D.make(B, use, days, ny)}
    assert len(use) == 6 and {d for i, d in got if i == "NR5-D"} == {"2025-01-06"} and not any(i == "NR5-N" for i, _d in got)
    assert ("NR6", "2025-01-09") in got and ("NR6", "2025-01-08") not in got
    assert {d for i, d in got if i == "NR8F-A2"} == {"2025-01-10"} and sum(i == "R10F-F2" for i, _d in got) == 6
    f2 = next(t for t in D.make(B, use, days, ny) if t["id"] == "R10F-F2")
    assert f2["side"] == 1 and f2["j"] == 210


def test_audit_rows_shape():
    a = D.audit_rows([T("R10F-F2", "2025-01-06", 1, 50.0, j=210)], "R10F-F2", 10.0)
    assert len(a) == 1 and a[0]["entry_time"].startswith("2025-01-06T12:30") and a[0]["exit_time"].startswith("2025-01-06T15:00") and abs(a[0]["net"] - 0.1) < 1e-9


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("OK", k)
