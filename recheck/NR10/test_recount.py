import os, sys, tempfile, csv
from datetime import date, datetime, timedelta, timezone
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import recount as R

JST = R.JST


class Fake:
    """JST の時刻で値を置ける作り物。置いた足だけ動いた足、他は NaN。"""
    def __init__(self):
        self.cells = {}  # (utc date int, minute) -> (o,h,l,c,v)

    def put(self, jst_dt, o, h=None, l=None, c=None, v=1.0):
        u = jst_dt.astimezone(timezone.utc)
        h = o if h is None else h
        l = o if l is None else l
        c = o if c is None else c
        self.cells[(u.year * 10000 + u.month * 100 + u.day, u.hour * 60 + u.minute)] = (o, h, l, c, v)

    def save(self, folder):
        years = {}
        for (d, m) in self.cells:
            years.setdefault(d // 10000, set()).add(d)
        for y in range(2021, 2027):
            ds = sorted(years.get(y, {y * 10000 + 101}))
            n = len(ds)
            arr = {k: np.full((n, 1440), np.nan) for k in "ohlcv"}
            for i, d in enumerate(ds):
                for m in range(1440):
                    c = self.cells.get((d, m))
                    if c:
                        for k, x in zip("ohlcv", c):
                            arr[k][i, m] = x
            np.savez_compressed(os.path.join(folder, f"{y}.npz"), dates=np.array(ds, dtype=np.int64),
                                files=1, **arr)


def J(d, hh, mm):
    return datetime(d.year, d.month, d.day, hh, mm, tzinfo=JST)


def run(fake, tse):
    with tempfile.TemporaryDirectory() as t:
        bars = os.path.join(t, "b"); os.mkdir(bars)
        fake.save(bars)
        tp = os.path.join(t, "tse.csv")
        open(tp, "w").write("\n".join(d.isoformat() for d in tse) + "\n")
        out = os.path.join(t, "o.csv")
        R.run(bars, tp, out)
        return list(csv.DictReader(open(out, encoding="utf-8")))


def test_basic_and_utc_crossing():
    f = Fake()
    mon, tue = date(2024, 3, 4), date(2024, 3, 5)
    f.put(J(mon, 15, 14), 30000, c=30100)   # 引けの1分前（15:14）の終値
    f.put(J(tue, 8, 45), 30250)             # 8:45 = 前の UTC の日の 23:45
    rows = run(f, [mon, tue])
    assert len(rows) == 1
    r = rows[0]
    assert r["entry_time"] == "2024-03-04T15:15:00+09:00" == r["signal_time"]
    assert r["exit_time"] == "2024-03-05T08:45:00+09:00"
    assert float(r["entry_price"]) == 30100 and float(r["exit_price"]) == 30250
    g = (30250 - 30100) / 30100 * 100
    assert abs(float(r["gross"]) - g) < 1e-5
    assert abs(float(r["cost"]) - 100 / 30100) < 1e-5
    assert abs(float(r["net"]) - (g - 100 / 30100)) < 1e-5
    assert list(r.keys()) == R.COLS
    assert (r["study"], r["market"], r["symbol"], r["side"], r["unit"], r["exit_reason"]) == \
        ("NR10", "index", "JPN225", "1", "pct", "TIME")
    assert r["stop_price"] == "" and r["r"] == "" and r["period"] == "2023〜24"


def test_weekend_and_holiday_excluded():
    f = Fake()
    thu, fri, mon, tue, wed = (date(2024, 3, 7), date(2024, 3, 8), date(2024, 3, 11),
                               date(2024, 3, 12), date(2024, 3, 13))
    for d in (thu, fri, mon, tue):
        f.put(J(d, 15, 10), 30000)
        f.put(J(d, 8, 45), 30100)
    f.put(J(wed, 8, 45), 30100)
    # 金→月は入れない。火→(水は休み)→木 の連休前も入れない
    thu2 = date(2024, 3, 14)
    f.put(J(thu2, 8, 45), 30100)
    rows = run(f, [thu, fri, mon, tue, thu2])
    assert [r["entry_time"][:10] for r in rows] == ["2024-03-07", "2024-03-11"]  # 木→金・月→火 だけ（金→月と 火→木 は入れない）


def test_skip_unmoved_and_window():
    f = Fake()
    a, b = date(2024, 3, 4), date(2024, 3, 5)
    f.put(J(a, 15, 5), 30000)                          # 最後に動いた足
    f.put(J(a, 15, 12), 30500, h=30500, l=30500, v=0)  # 動いていない（高=安・取引量0）
    f.put(J(b, 8, 45), 30100, v=0)                     # 動いていない
    f.put(J(b, 8, 46), 30200, h=30210, l=30190, v=0)   # 高値>安値＝動いた
    r = run(f, [a, b])[0]
    assert r["entry_time"] == "2024-03-04T15:06:00+09:00" and float(r["entry_price"]) == 30000
    assert r["exit_time"] == "2024-03-05T08:46:00+09:00" and float(r["exit_price"]) == 30200


def test_not_counted_when_out_of_range():
    f = Fake()
    a, b, c = date(2024, 3, 4), date(2024, 3, 5), date(2024, 3, 6)
    f.put(J(a, 14, 59), 30000)      # 15分の窓の外（15:00 より前）
    f.put(J(b, 8, 45), 30100)
    f.put(J(b, 15, 14), 30000)
    f.put(J(c, 8, 50), 30100)       # 8:50 は窓の外
    assert run(f, [a, b, c]) == []
    # 窓の端：15:00 は入る
    f2 = Fake()
    f2.put(J(a, 15, 0), 30000); f2.put(J(b, 8, 49), 30100)
    assert len(run(f2, [a, b])) == 1


def test_close_switch_20241105():
    f = Fake()
    d1, d2 = date(2024, 11, 1), date(2024, 11, 5)  # 11-01 は金曜＝次が連休なので別の日で確かめる
    old, old2 = date(2024, 10, 30), date(2024, 10, 31)
    f.put(J(old, 15, 14), 38000); f.put(J(old, 15, 44), 39999)
    f.put(J(old2, 8, 45), 38100)
    new, new2 = date(2024, 11, 5), date(2024, 11, 6)
    f.put(J(new, 15, 14), 1111); f.put(J(new, 15, 44), 39000)
    f.put(J(new2, 8, 45), 39100)
    rows = run(f, [old, old2, new, new2])
    assert len(rows) == 2
    assert float(rows[0]["entry_price"]) == 38000 and rows[0]["entry_time"].endswith("T15:15:00+09:00")
    assert float(rows[1]["entry_price"]) == 39000 and rows[1]["entry_time"].endswith("T15:45:00+09:00")
    assert rows[0]["period"] == "2023〜24"


def test_period_cut_and_last_day():
    f = Fake()
    out_d, a, b = date(2020, 12, 30), date(2021, 1, 4), date(2021, 1, 5)
    for d in (out_d, a, b):
        f.put(J(d, 15, 10), 30000); f.put(J(d, 8, 45), 30100)
    rows = run(f, [out_d, a, b])
    assert [r["entry_time"][:10] for r in rows] == ["2021-01-04"] and rows[0]["period"] == "2021〜22"
    # 期間の終わり：2026-11-30 の次の日は持たない
    f2 = Fake()
    x, y, z = date(2026, 11, 27), date(2026, 11, 30), date(2026, 12, 1)
    for d in (x, y, z):
        f2.put(J(d, 15, 10), 30000); f2.put(J(d, 8, 45), 30100)
    assert [r["entry_time"][:10] for r in run(f2, [x, y, z])] == []  # 27(金)→30(月) は週末、30→12/1 は期間外


if __name__ == "__main__":
    fails = 0
    for n, fn in list(globals().items()):
        if n.startswith("test_") and callable(fn):
            try:
                fn(); print("ok  ", n)
            except Exception as e:
                fails += 1; print("FAIL", n, repr(e))
    sys.exit(1 if fails else 0)
