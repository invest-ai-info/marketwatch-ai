"""GS1（gs_ratio_lab.py）の決まりの試験：先の値を使わない・1日遅れて入る・費用・持つ日数"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gs_ratio_lab as G


def _x(n=40):
    i = pd.date_range("2020-01-01", periods=n, freq="B")
    g = pd.Series(100.0, index=i)
    s = pd.Series(1.0, index=i)
    return pd.DataFrame({"g": g, "s": s})


def test_delay_two_bars():
    x = _x()
    x.loc[x.index[11]:, "s"] = 1.1          # 銀が 11本目に上がる
    pos = np.zeros(len(x)); pos[9:] = -1      # 9本目の終値で「銀を買う」と決めた → 10本目の終値で入る
    v, p = G.pnl(pos, x, cost_mult=0.0)
    assert p[10] == 0 and p[11] == -1
    assert abs(v[11] - np.log(1.1)) < 1e-12   # 11本目の上げを取る
    pos2 = np.zeros(len(x)); pos2[10:] = -1   # 10本目で決めたら 11本目の上げは取れない
    v2, _ = G.pnl(pos2, x, cost_mult=0.0)
    assert abs(v2[11]) < 1e-12


def test_cost_round_trip():
    x = _x()
    pos = np.zeros(len(x)); pos[5:8] = 1
    v, p = G.pnl(pos, x)
    fin = 3 * G.FIN_YEAR / 252
    assert abs(-v.sum() - (2 * G.COST_SIDE + fin)) < 1e-12


def test_hold_days():
    en = np.zeros(30, int); en[3] = 1
    out = G.state_machine(en, None, hold=5)
    assert out[3:8].tolist() == [1] * 5 and out[8] == 0


def test_zscore_no_lookahead():
    s = pd.Series(np.arange(50, dtype=float))
    z1 = G.zscore(s, 10)
    s2 = s.copy(); s2.iloc[30:] = 999
    z2 = G.zscore(s2, 10)
    assert np.allclose(z1.iloc[:30].dropna(), z2.iloc[:30].dropna())


def test_exit_cross_zero():
    z = np.array([0, 2.5, 1.0, 0.1, -0.1, 0.0])
    en = G.mr_enter(z, 2.0)
    out = G.positions(("t", "F1", en, z, "0", None))
    assert out.tolist() == [0, -1, -1, -1, 0, 0]


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"ok   {name}")
            except Exception as e:  # noqa: BLE001
                fails += 1
                print(f"FAIL {name}: {type(e).__name__}: {e}")
    print("全部通過" if not fails else f"{fails} 件失敗")
    sys.exit(1 if fails else 0)
