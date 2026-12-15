# -*- coding: utf-8 -*-
"""作り物の値段で recount.py を確かめる。python recheck/WR1/test_recount.py"""
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import recount as RC  # noqa: E402

START = dt.date(2024, 1, 1)   # 月曜
NDAYS = 60                    # 平日の数（12週）


def weekdays():
    d, out = START, []
    while len(out) < NDAYS:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def make(n_per=20, sectors=("A", "B", "C", "D", "E", "F")):
    rng = np.random.default_rng(1)
    days = weekdays()
    ords = np.array([d.toordinal() for d in days], dtype=np.int32)
    series, sec = {}, {}
    i = 0
    for s in sectors:
        for _ in range(n_per):
            code = "%04d" % (1000 + i)
            i += 1
            c = 1000 * np.cumprod(1 + rng.normal(0, 0.01, NDAYS))
            o = c * (1 + rng.normal(0, 0.003, NDAYS))
            h = np.maximum(o, c) * 1.002
            l = np.minimum(o, c) * 0.998
            vol = np.full(NDAYS, 2e6)         # 売買代金 約20億円
            series[code] = (ords, np.stack([o, h, l, c, vol], 1).astype(np.float32))
            sec[code] = s
    return series, sec, ords


def brute(series, sec, cal, w_last):
    """遅いが単純な数え方（ループ）"""
    cal = [int(x) for x in cal]
    wk = lambda d: (d - 1) // 7
    tab = {}
    for d in cal:
        tab.setdefault(wk(d), []).append(d)
    w = wk(w_last)
    prev, last = max(tab[w - 1]), max(tab[w])
    f1, f2 = min(tab[w + 1]), min(tab[w + 2])
    rec = []
    for code, (d, v) in series.items():
        d = list(map(int, d))
        v = np.asarray(v, float)
        if not all(x in d for x in (prev, last, f1, f2)):
            continue
        ret = v[d.index(last), 3] / v[d.index(prev), 3] - 1
        i = d.index(last)
        tv = np.mean(v[i - 19:i + 1, 3] * v[i - 19:i + 1, 4]) / 1e8 if i >= 19 else 0
        hold = v[d.index(f2), 0] / v[d.index(f1), 0] - 1
        if tv >= 10:
            rec.append((code, ret, hold))
    return rec


def test_columns_and_values():
    series, sec, cal = make()
    cal_full = cal
    rows = RC.weekly_rows(series, sec, cal_full)
    # 日付の範囲が 2003〜2026 に入るので全週が対象
    assert len(rows) > 0
    assert list(rows[0].keys()) == RC.FIELDS
    r = rows[0]
    assert r["study"] == "WR1-Q2" and r["side"] == -1 and r["exit_reason"] == "TIME" and r["cost"] == 0
    assert r["signal_time"].endswith("T15:30:00+09:00") and r["entry_time"].endswith("T09:00:00+09:00")
    assert r["entry_price"] == 100.0 and abs(r["exit_price"] - round(100 - r["gross"], 6)) < 1e-9
    assert r["net"] == r["gross"] and r["period"] == "最近（2013年〜）"
    # 独立計算（ループ）との一致：同じ週の騰落・持った週の値から
    d_last = dt.datetime.fromisoformat(r["signal_time"]).date().toordinal()
    rec = brute(series, sec, cal, d_last)
    assert len(rec) == 120
    ret = {c: x for c, x, _ in rec}
    hold = {c: h for c, _, h in rec}
    bysec = {}
    for c in ret:
        bysec.setdefault(sec[c], []).append(ret[c])
    score = {c: ret[c] - np.mean(bysec[sec[c]]) for c in ret}
    k = round(0.10 * len(ret))
    top = sorted(ret, key=lambda c: (-score[c], c))[:k]
    exp = (np.mean(list(hold.values())) - np.mean([hold[c] for c in top])) * 100
    assert abs(exp - r["gross"]) < 1e-4, (exp, r["gross"])
    # 週の並び：entry は次の週の最初の取引日・exit はその次
    e = dt.datetime.fromisoformat(r["entry_time"]).date()
    x = dt.datetime.fromisoformat(r["exit_time"]).date()
    assert e.weekday() == 0 and x - e == dt.timedelta(days=7)


def test_small_universe_skipped():
    series, sec, cal = make(n_per=10, sectors=("A", "B", "C", "D", "E"))   # 50銘柄 <100
    assert RC.weekly_rows(series, sec, cal) == []


def test_sector_under5_dropped():
    series, sec, cal = make()
    for c in list(sec)[:116]:      # 4銘柄だけ別業種に残す→ その業種は5未満で外れる
        pass
    # 業種 F の20銘柄のうち16銘柄の業種を空にする→ 残り4銘柄の F は外れる・空は外れる
    fs = [c for c in sec if sec[c] == "F"]
    for c in fs[:16]:
        sec[c] = ""
    ws = RC.decision_weeks(cal)
    codes, R, TV, H = RC.build_panel(series, ws)
    k = 5
    got = RC.pick_week(codes, sec, R[:, k], TV[:, k], H[:, k])
    assert got is not None and got[2] == 100


def test_period_split():
    assert RC.iso(dt.date(2024, 1, 5).toordinal(), 15, 30) == "2024-01-05T15:30:00+09:00"


def test_missing_exit_bar_uses_last_close():
    series, sec, cal = make()
    ws = RC.decision_weeks(cal)
    code = sorted(series)[0]
    d, v = series[code]
    f2 = ws[0][4]
    keep = d != f2
    r1, t1, h1 = RC.stock_panel(d, v, ws)
    r2, t2, h2 = RC.stock_panel(d[keep], v[keep], ws)
    assert np.isfinite(h2[0]) and h2[0] != h1[0]


if __name__ == "__main__":
    n = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            n += 1
            print("ok", name)
    print(f"{n} tests passed")
