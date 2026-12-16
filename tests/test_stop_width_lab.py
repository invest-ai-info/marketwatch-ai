# -*- coding: utf-8 -*-
"""stop_width_lab.py（ST1・損切りの幅さがし）のテスト。通信なし・見本の値だけ。"""
import datetime as dt
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nikkei_overnight_lab as L  # noqa: E402
import nikkei_random_lab as N  # noqa: E402
import stop_width_lab as S  # noqa: E402

D = [dt.date(2023, 6, 5) + dt.timedelta(days=i) for i in range(4)]          # 月〜木


def grid(price=30000.0, put=None):
    """毎分同じ値の1分足。put＝{(日, 日本時間の分): (始値, 高値, 安値, 終値)}"""
    days = [D[0] - dt.timedelta(days=1)] + D + [D[-1] + dt.timedelta(days=1)]
    B = {k: np.full((len(days), L.M_DAY), price) for k in "ohlc"}
    B["v"], B["dates"] = np.ones((len(days), L.M_DAY)), np.array([N.ymd(d) for d in days], dtype=np.int64)
    for (d, jm), v in (put or {}).items():
        u, m = L.slot(d, jm)
        for k, x in zip("ohlc", v):
            B[k][days.index(u), m] = x
    return L.Grid(B)


def buy(g, arm="BUY", d=D[0]):
    return next(r for r in S.nikkei_bases(g, D, "2023-06-05", "2023-06-08") if r["arm"] == arm and r["day"] == d.isoformat())


def test_one_stop():
    ent, cost = 30000 + S.SPREAD, S.SPREAD + S.FEE
    g = grid()
    v, hit = S.one(g, buy(g), 1.0)
    assert not hit and abs(v + cost / ent * 100) < 1e-9                       # 動かなければ費用だけ
    stop = ent * 0.99
    g = grid(put={(D[0], 22 * 60): (30000, 30000, stop - 1, 30000)})         # ちょうど越えた → 損切りの値＋滑り
    v, hit = S.one(g, buy(g), 1.0)
    assert hit and abs(v - ((stop - S.SLIP - ent) - S.FEE) / ent * 100) < 1e-9
    assert not S.one(g, buy(g), 0.0)[1] and not S.one(g, buy(g), 1.25)[1]
    g = grid(put={(D[0], 22 * 60): (29000, 29000, 29000, 29000)})            # 窓は始値で
    assert abs(S.one(g, buy(g), 1.0)[0] - ((29000 - S.SLIP - ent) - S.FEE) / ent * 100) < 1e-9
    for jm, want in ((15 * 60 + 14, False), (15 * 60 + 15, True), (24 * 60 + 8 * 60 + 44, True), (24 * 60 + 8 * 60 + 46, False)):
        g = grid(put={(D[0], jm): (30000, 30000, 29000, 30000)})             # 入る前と出たあとは見ない（2023年の引けは 15:15）
        assert S.one(g, buy(g), 1.0)[1] is want, jm


def test_one_sell():
    g = grid(put={(D[3], 22 * 60): (30000, 30000 * 1.01, 30000, 30000)})
    g2 = L.Grid(dict(g.B))
    r = {"side": -1, "e": 30000.0, "x": 30000.0, "i0": S.flat(g2, D[3], 915), "i1": S.flat(g2, D[3], 24 * 60 + 525)}
    v, hit = S.one(g2, r, 1.0)                                                # 売りは買値（売値＋差）で当たる
    assert hit and abs(v - (-(30000 * 1.01 + S.SLIP - 30000) - S.FEE) / 300) < 1e-9
    v, hit = S.one(g2, r, 0.0)
    assert not hit and abs(v - (-S.SPREAD - S.FEE) / 300) < 1e-9


def test_bases_signals():
    put = {(D[1], 540 + i): (30300,) * 4 for i in range(5)}                   # 火曜 9:00 に 1％上の窓 → 窓と逆＝売り・9時から見ると1％下げ
    r = {x["arm"]: x for x in S.nikkei_bases(grid(put=put), D, "2023-06-05", "2023-06-08") if x["day"] == D[1].isoformat()}
    assert r["A2"]["side"] == r["A3"]["side"] == -1 and r["A4"]["side"] == 1 and "A1" not in r and "A5" not in r      # 30000/30300−1＝−0.99％＝A5 には届かない
    r = [x for x in S.nikkei_bases(grid(), D, "2023-06-05", "2023-06-08")]
    assert [x["arm"] for x in r].count("BUY") == 3 and [x["arm"] for x in r].count("A1") == 0             # 初日は前の日が無い／窓ゼロは取引なし
    assert not any(x["arm"] == "F2" for x in r)                                                             # 昼休みに動かなければ取引なし


def test_widen_and_group():
    o = {"arm": "ml-x", "stop_pct": "0.03000000", "plan_in": "a"}
    w = {r["arm"]: r["stop_pct"] for r in S.widen([o], 1.5)}
    assert w["ml-x~1.5"] == "0.03000000" and w["ml-x~3"] == "0.06000000" and w["ml-x~0"] == "0"
    w = {r["arm"]: r["stop_pct"] for r in S.widen([dict(o, arm="BUY", stop_pct="0")], 1.5)}
    assert w["BUY~0.75"] == "0.00750000" and w["BUY~0"] == "0" and len(w) == len(S.PCT)
    assert S.split("ml-43870ac9~0.75") == ("ml-43870ac9", 0.75)
    assert S.in_method("NR10F-Q2", "BUY", 0) and not S.in_method("NR10F-Q2", "BUY", 1)
    assert S.in_method("NR10F-Q4", "THU", 3) and not S.in_method("NR10F-Q4", "BUY", 3) and S.in_method("A2", "A2", 4)


class B:
    def __init__(self, rows):
        self.dates = [r[0] for r in rows]
        self.o, self.h, self.l, self.c = (np.array([r[i] for r in rows], float) for i in range(1, 5))


def test_tom():
    days = ["2020-01-30", "2020-01-31", "2020-02-03", "2020-02-04", "2020-02-05", "2020-02-06"]
    b = B([("2020-01-30", 100, 100, 90, 100), ("2020-01-31", 100, 101, 99.5, 100), ("2020-02-03", 98, 99, 97, 99), ("2020-02-04", 99, 99, 99, 99), ("2020-02-05", 99, 103, 99, 102), ("2020-02-06", 1, 1, 1, 1)])
    r = S.tom_rows(b, days, "2020-01-01", "2020-12-31")
    f = lambda w: r[w][0]  # noqa: E731
    assert abs(f(0.0)[1] - (2 - S.TOM_COST)) < 1e-9 and not f(0.0)[2]                 # 入った日の安値（90）は見ない
    assert abs(f(1.0)[1] - (-2 - S.TOM_COST)) < 1e-9 and f(1.0)[2]                    # 窓（98）は始値で
    assert abs(f(2.5)[1] - (-2.5 - S.TOM_COST)) < 1e-9 and abs(f(0.5)[1] - (-0.5 - S.TOM_COST)) < 1e-9 and not f(4.0)[2]


def test_ml_units():
    import method_lab as M
    rng = np.random.default_rng(1)
    n = 900
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))
    o = np.r_[100, c[:-1]]
    ds = [(dt.date(2015, 1, 1) + dt.timedelta(days=i)).isoformat() for i in range(n)]
    mk = lambda s: M.Bars(s, ds, list(o), list(np.maximum(o, c) * 1.004), list(np.minimum(o, c) * 0.996), list(c))  # noqa: E731
    spec = {"direction": "long", "universe": "index", "conds": [["rsi_lt", 5, 30]], "exit": "hold_3"}
    got = S.ml_rows("x", spec, "2015-01-01", "2020-01-01", mk)
    assert M.SL_MULT == 1.5
    want = M.trades_of(spec, {s: mk(s) for s in M.UNIVERSES["index"]}, since="2015-01-01", until="2020-01-01")
    assert [(d, round(v, 9)) for d, v, _ in got[1.5]] == [(d, round(r, 9)) for d, _s, _t, r in want] and len(want) > 20
    assert min(v for _d, v, _ in got[0.5]) > min(v for _d, v, _ in got[0.0])          # 狭い損切りはいちばん悪い1回が小さい（同じ量で測っている）


def rows(v, n=300):
    return [((dt.date(2025, 1, 6) + dt.timedelta(days=i)).isoformat(), v + (0.01 if i % 2 else -0.01), False) for i in range(n)]


def test_judge():
    new = {m: {w: rows(0.1) for w in S.GROUPS[S.group_of(m)][2]} for m in S.methods()}
    old = {m: {w: [("2020" + d[4:], v, h) for d, v, h in r] for w, r in by.items()} for m, by in new.items()}
    o, _t, _e = S.judge(old, new)
    assert o["N"]["pick"] == 0.0 and o["N"]["verdict"].startswith("いまのまま")           # 同じなら広いほう（なし）
    for m in S.NIGHT:
        old[m][2.0] = [(d, v + 0.1, h) for d, v, h in old[m][2.0]]
    o, _t, _e = S.judge(old, new)
    assert o["N"]["pick"] == 2.0 and o["N"]["verdict"].startswith("✕")                    # 新しい期間で上でなければ ✕
    for m in S.NIGHT:
        new[m][2.0] = [(d, v + 0.05 + (0.02 if i % 3 else 0), h) for i, (d, v, h) in enumerate(new[m][2.0])]
    o, tab, each = S.judge(old, new)
    assert o["N"]["verdict"].startswith("✅") and each["NR10"]["all"] == 2.0
    assert "★" in S.render(o, tab, each, "0" * 64, {})


def test_money():
    m = S.money([("2025-01-06", 1.0, False), ("2025-01-07", -2.0, True), ("2025-01-08", 0.5, False)], "2025-01-01", "2025-12-31")
    assert m["n"] == 3 and m["sl"] == 1 and m["worst"] == -2.0 and abs(m["dd"] - 20000) < 1e-6 and abs(m["yen"] + 5000) < 1e-6


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("OK", k)
