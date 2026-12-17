# -*- coding: utf-8 -*-
"""IC2（ic2_lab.py）のテスト。2026-12-17 新設。値動きは作り物。

確かめること＝①形の数 19,008 ②利確・損切り（買いは売値で出る・売りは買値で出る・同じ足で両方なら損切り・窓はその値）
③一目の出口は次の足の始値 ④週の最後の足で出る ⑤1時間足の雲は閉じ終わった足だけ ⑥選び方（回数200以上・平均＞0・勝率順）
⑦判定の決まり ⑧check は損益を出さない → run を1回だけ ⑨登録の文に指紋。
実行:  python tests/test_ic2_lab.py
"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import ichimoku_lab as I  # noqa: E402
import ic2_lab as X  # noqa: E402

UTC = dt.timezone.utc
P = 0.01


def bars(n, bid=110.0, spread=0.008):
    bo = np.full(n, bid)
    return [bo.copy(), bo.copy(), bo.copy(), bo.copy(), bo + spread, bo + spread, bo + spread, bo + spread]


def sim(b, side, atr=0.10, kinds=(0,), tp=(1.0,), sl=(1.0,), wl=None, tk=None, kj=None, max_hold=X.MAX_HOLD):
    n = len(b[0])
    wl = np.zeros(n, bool) if wl is None else wl
    tk = np.zeros(n) if tk is None else tk
    kj = np.zeros(n) if kj is None else kj
    return X._sim_py(*[np.asarray(x, float) for x in b], tk, kj, wl, np.array([0]), np.array([side]), np.array([atr]),
                     np.array(kinds), np.array(tp, float), np.array(sl, float), max_hold)


def test_combo_count():
    assert X.N_COMBOS == 19008 and len(X.EXITS) == 11
    assert sum(1 for _ in X.combos()) * len(X.EXITS) == 19008


def test_buy_take_profit_on_bid_and_cost():
    b = bars(10)
    b[1][4] = 110.20                       # 足4 の売値の高値が利確に届く
    net, gross, ko, cl, pxo, pxi = sim(b, 1)
    fin = 110.008                          # 買いは買値で入る
    assert abs(pxi[0] - fin) < 1e-9 and ko[0, 0] == 4 and cl[0, 0]
    assert abs(net[0, 0] - 10.0) < 1e-6, net          # 利確 = 入った値 + 1×ATR（0.10＝10pips）
    assert abs(gross[0, 0] - net[0, 0] - 0.8) < 1e-6  # 費用 = 差 0.8pips（半分ずつ）


def test_same_bar_both_hit_counts_stop():
    b = bars(10)
    b[1][3], b[2][3] = 110.30, 109.80      # 同じ足で両方に届く → 損切り
    net, *_ = sim(b, 1)
    assert abs(net[0, 0] + 10.0) < 1e-6


def test_gap_through_stop_fills_at_open():
    b = bars(10)
    b[0][5] = b[1][5] = b[2][5] = b[3][5] = 109.50   # 足5 が損切りより下で始まる
    for k in range(4, 8):
        b[k][5] = b[0][5] + 0.008
    net, *_ = sim(b, 1)
    assert abs(net[0, 0] - (109.50 - 110.008) / P) < 1e-6


def test_sell_exits_on_ask_with_floor():
    b = bars(10, spread=0.002)             # 差が狭い足
    fl = X.FLOOR * P
    for k in range(4, 8):                  # build と同じく 1.1pips に広げる
        b[k] = b[k - 4] + fl
    b[6][3] = 109.80                       # 足3 の買値の安値が利確に届く
    net, gross, ko, cl, pxo, pxi = sim(b, -1)
    assert abs(pxi[0] - 110.0) < 1e-9 and ko[0, 0] == 3
    assert abs(net[0, 0] - 10.0) < 1e-6
    assert abs(gross[0, 0] - net[0, 0] - 1.1) < 1e-6


def test_week_end_and_max_hold():
    b = bars(10)
    wl = np.zeros(10, bool)
    wl[5] = True
    net, gross, ko, cl, *_ = sim(b, 1, wl=wl)
    assert ko[0, 0] == 5 and cl[0, 0] and abs(net[0, 0] + 0.8) < 1e-6
    net, gross, ko, cl, *_ = sim(bars(10), 1, max_hold=3)
    assert ko[0, 0] == 3 and cl[0, 0]       # 入った足1 から3本目


def test_kijun_exit_next_open():
    b = bars(10)
    kj = np.zeros(10)
    kj[4] = 111.0                          # 足4 の終値が基準線より下 → 足5 の始値で出る
    net, gross, ko, cl, *_ = sim(b, 1, kinds=(1, 2), tp=(0, 0), sl=(0, 0), kj=kj)
    assert ko[0, 0] == 5 and not cl[0, 0]
    tk = np.zeros(10)
    tk[:] = 1.0
    kj2 = np.zeros(10)
    kj2[6] = 2.0                           # 転換線が基準線の下 → 足7 の始値
    net, gross, ko, cl, *_ = sim(b, 1, kinds=(2,), tp=(0,), sl=(0,), tk=tk, kj=kj2)
    assert ko[0, 0] == 7


def test_h1_cloud_uses_closed_hours_only():
    n = 12 * 200
    t = int(dt.datetime(2015, 3, 2, 0, tzinfo=UTC).timestamp()) + np.arange(n, dtype=np.int64) * I.SLOT
    B = np.zeros((n, 8))
    p = np.linspace(100, 120, n)
    B[:, [I.BO, I.BH, I.BL, I.BC]] = p[:, None]
    B[:, [I.AO, I.AH, I.AL, I.AC]] = p[:, None] + 0.008
    s = X.h1_side(t, B)
    assert s[-1] == 1                       # 上がり続け → 雲の上
    B2 = B.copy()
    B2[-6:, :] += 50                        # 最後の1時間の途中の足を変えても、その時間の中の値は変わらない（閉じていない時間は使わない）
    s2 = X.h1_side(t, B2)
    k = n - 12                              # 最後の1時間の始まり
    assert (s2[:k] == s[:k]).all()


def test_pick_rules():
    rows = [{"key": ("三役", 0, 0, 0, 0, 0, 0, i), "ns": ns, "ms": ms, "ws": ws}
            for i, (ns, ms, ws) in enumerate([(199, 1.0, 0.9), (300, -0.1, 0.8), (300, 0.2, 0.6), (500, 0.1, 0.7),
                                              (250, 0.3, 0.5), (900, 0.05, 0.55), (400, 0.01, 0.52), (400, 0.4, 0.51)])]
    p = X.pick(rows)
    assert [r["key"][-1] for r in p] == [3, 2, 5, 6, 7]


def test_judge_rules():
    day = np.arange(200) // 2
    good = np.r_[np.full(100, 3.0), np.full(100, -1.0)]
    r = {"nc": 200, "mc": 1.0, "ws": 0.5, "wc": 0.5}
    assert X.judge(r, good, day)[0] == "plus"
    assert X.judge(dict(r, wc=0.44), good, day)[0] == "stop"
    assert X.judge(dict(r, nc=99), good, day)[0] == "stop"
    assert X.judge(dict(r, mc=-0.1), -good, day)[0] == "stop"
    noisy = np.random.default_rng(1).normal(0.05, 5, 200)
    assert X.judge(dict(r, mc=float(noisy.mean())), noisy, day)[0] == "stop"


def walk(weeks=6, seed=1):
    rng = np.random.default_rng(seed)
    ts_, rows = [], []
    p = 110.0
    for w in range(weeks):
        s = int(dt.datetime(2019, 12, 1, 22, tzinfo=UTC).timestamp()) + w * 7 * 86400
        for k in range(5 * 24 * 12):
            o = p
            c = o + rng.normal(0, 0.03)
            h, l = max(o, c) + abs(rng.normal(0, 0.01)), min(o, c) - abs(rng.normal(0, 0.01))
            rows.append([o, h, l, c, o + 0.008, h + 0.008, l + 0.008, c + 0.008])
            ts_.append(s + k * I.SLOT)
            p = c
    return np.array(ts_, np.int64), np.array(rows)


def test_check_then_run_once():
    t, B = walk()
    tmp = tempfile.mkdtemp()
    old = (X.MIN_SEL, X.MIN_CONF, I.FIRST, I.LAST)
    try:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## IC2 テスト\n指紋 `{X.code_sha()[:12]}`\n")
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        q = dict(root=tmp, out_json=oj, out_md=om, log=lambda *_: None)
        try:
            X.evaluate("run", t, B, **q)
            raise AssertionError("check の前に run できてはいけない")
        except SystemExit:
            pass
        X.MIN_SEL, X.MIN_CONF = 3, 3
        I.FIRST, I.LAST = dt.date(2019, 12, 2), dt.date(2020, 1, 10)
        d = X.evaluate("check", t, B, **q)
        assert d["stage"] == "checked", d.get("stops")
        text = json.dumps(d, ensure_ascii=False)
        for k in ('"mean"', '"net"', '"win"', '"lo"', '"picked"'):
            assert k not in text, f"check に損益（{k}）が出ている"
        d = X.evaluate("run", t, B, **q)
        assert d["stage"] == "done" and len(d["picked"]) == X.TOP
        assert set(d["verdicts"]) == {f"IC2-{i}" for i in range(1, 6)} == set(d["titles"])
        assert os.path.exists(os.path.join(tmp, "recheck", "audits.json"))
        try:
            X.evaluate("run", t, B, **q)
            raise AssertionError("2回目の run はできてはいけない")
        except SystemExit:
            pass
        md = open(om, encoding="utf-8").read()
        assert "IC2" in md and "投資助言ではありません" in md
    finally:
        X.MIN_SEL, X.MIN_CONF, I.FIRST, I.LAST = old
        shutil.rmtree(tmp, ignore_errors=True)


def test_unregistered_tool_refuses():
    tmp = tempfile.mkdtemp()
    try:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write("## IC2 指紋なし\n")
        try:
            X.check_registered(os.path.join(tmp, "PILLAR_PREREG.md"))
            raise AssertionError("指紋が無ければ数えない")
        except SystemExit:
            pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_prereg_matches_the_code():
    X.check_registered(os.path.join(ROOT, X.PREREG))


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"✅ {name}")
            except Exception as e:  # noqa: BLE001
                fails += 1
                print(f"❌ {name}: {type(e).__name__}: {e}")
    sys.exit(1 if fails else 0)
