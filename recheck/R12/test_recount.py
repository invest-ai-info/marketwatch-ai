# -*- coding: utf-8 -*-
"""作り物の値動きで R12 の数え直しの決まりを確かめる（ネット不要）"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recount as R  # noqa: E402


def bdays(start, end):
    d, out = start, []
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def synth(spx_f, ief_f, start=dt.date(2002, 7, 30), end=dt.date(2026, 12, 10)):
    days = bdays(start, end)
    return ({d: spx_f(i, d) for i, d in enumerate(days)}, {d: ief_f(i, d) for i, d in enumerate(days)})


def test_months_pet():
    spx, ief = synth(lambda i, d: 100.0 + i * 0.01, lambda i, d: 100.0)
    plan = R.month_plan(list(spx))
    assert plan[0][0] == (2002, 9) and plan[-1][0] == (2026, 11)
    assert len(plan) == 291
    ym, P, E, T = plan[0]
    assert P == dt.date(2002, 8, 30) and T == dt.date(2002, 9, 30)
    days = sorted(d for d in spx if (d.year, d.month) == (2002, 9))
    assert E == days[-5] and days[-1] == T


def test_direction_and_pnl():
    # 株が債券より上げる（P→E）→ 売り。E→T で株が上がれば損
    def spx_f(i, d):
        return 100.0
    spx, ief = synth(spx_f, lambda i, d: 100.0)
    ym, P, E, T = R.month_plan(list(spx))[0]
    spx[E] = 110.0
    spx[T] = 111.1
    rows = R.build_rows(spx, ief)
    r = rows[0]
    assert r["side"] == -1
    assert abs(r["gross"] - (-1.0)) < 1e-9 and abs(r["net"] - (-1.02)) < 1e-9 and r["cost"] == 0.02
    assert r["entry_price"] == 110.0 and r["exit_price"] == 111.1
    assert r["signal_time"] == "2002-09-25T21:00:00Z" or r["signal_time"].endswith("T21:00:00Z")
    assert r["exit_reason"] == "TIME" and r["unit"] == "pct" and r["stop_price"] == "" and r["r"] == ""
    assert r["period"] == "2002-09〜2009"


def test_buy_when_bond_wins_and_zero_skipped():
    spx, ief = synth(lambda i, d: 100.0, lambda i, d: 100.0)
    plan = R.month_plan(list(spx))
    ym, P, E, T = plan[0]
    ief[E] = 105.0
    spx[T] = 101.0
    rows = R.build_rows(spx, ief)
    assert rows[0]["side"] == 1 and abs(rows[0]["gross"] - 1.0) < 1e-9
    assert len(rows) == 2  # 月0・月1（月1の P が動く）。ほかは信号0＝入らない


def test_missing_ief_month_skipped():
    spx, ief = synth(lambda i, d: 100.0 + (i % 7), lambda i, d: 100.0 + (i % 3))
    ym, P, E, T = R.month_plan(list(spx))[5]
    n = len(R.build_rows(spx, ief))
    del ief[E]
    assert len(R.build_rows(spx, ief)) == n - 1


def test_periods_and_parse():
    assert R.period_of(2009, 12) == "2002-09〜2009" and R.period_of(2010, 1) == "2010〜2017"
    assert R.period_of(2017, 12) == "2010〜2017" and R.period_of(2018, 1) == "2018〜2026-11"
    js = {"chart": {"result": [{"meta": {"gmtoffset": -18000},
                                "timestamp": [1000000000 + 86400 * k for k in range(4)],
                                "indicators": {"quote": [{"close": [1.0, None, 0, 2.0]}],
                                               "adjclose": [{"adjclose": [3.0, 4.0, 5.0, -1.0]}]}}]}}
    c = R.parse_chart(js, "close")
    assert list(c.values()) == [1.0, 2.0]
    a = R.parse_chart(js, "adjclose")
    assert list(a.values()) == [3.0, 4.0, 5.0]
    d0 = dt.datetime.fromtimestamp(1000000000 - 18000, dt.timezone.utc).date()
    assert list(c)[0] == d0


if __name__ == "__main__":
    n = 0
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            n += 1
    print("OK %d tests" % n)
