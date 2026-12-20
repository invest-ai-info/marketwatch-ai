"""SY1（sy1_lab.py）の決まりの試験：1日遅れて入る・持つ日数・費用・曜日・先の値を使わない"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sy1_lab as S


def test_long_machine_hold():
    en = np.zeros(20, bool); en[4] = True
    out = S.long_machine(en, None, hold=3)
    assert out[4:7].tolist() == [1, 1, 1] and out[7] == 0


def test_delay_two_bars():
    i = pd.date_range("2020-01-01", periods=30, freq="B")
    c = pd.Series(100.0, index=i); c.iloc[12:] = 110.0
    pos = np.zeros(30); pos[10:] = 1        # 10本目の終値で決めた→11本目の終値で入る→12本目の上げを取る
    v, p, r, cost = S.a_pnl(pos, c)
    assert p[12] == 1 and p[11] == 0      # p＝その本の値動きを持っていたか（11本目の終値から持つ）
    assert abs(v[12] - (np.log(1.1) - S.A_COST_RT / 2 - S.FIN_YEAR / 252)) < 1e-12
    pos2 = np.zeros(30); pos2[11:] = 1
    v2, *_ = S.a_pnl(pos2, c)
    assert v2[12] <= 0


def test_a_cost_round_trip():
    i = pd.date_range("2020-01-01", periods=30, freq="B")
    c = pd.Series(100.0, index=i)
    pos = np.zeros(30); pos[5:8] = 1
    v, p, r, cost = S.a_pnl(pos, c)
    assert abs(-v.sum() - (S.A_COST_RT + 3 * S.FIN_YEAR / 252)) < 1e-12


def test_btc_weekday():
    i = pd.date_range("2024-01-01", periods=14, freq="D")   # 2024-01-01 は月曜
    c = pd.Series(np.arange(1, 15, dtype=float), index=i)
    v, p, r, cost = S.e_pnl(c, {0})
    assert p.tolist() == [1, 0, 0, 0, 0, 0, 0] * 2


def test_rotation_no_lookahead():
    i = pd.bdate_range("2020-01-01", periods=400)
    rng = np.random.default_rng(1)
    px = pd.DataFrame(np.exp(np.cumsum(rng.normal(0, 0.01, (400, 5)), axis=0)), index=i, columns=list(S.ETF))
    f = S.b_decide(px, (3, 1, False))
    w1 = f(300)
    px2 = px.copy(); px2.iloc[301:] *= 5
    assert S.b_decide(px2, (3, 1, False))(300) == w1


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
