# -*- coding: utf-8 -*-
"""nikkei_night_past.py（番付の夜持ち9本の数え直し）のテスト。通信なし・見本の値だけ。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import nikkei_night_past as P  # noqa: E402

B = [{"arm": "BUY", "day": "2025-01-06", "side": 1, "e": 40000.0, "x": 40100.0}, {"arm": "BUY", "day": "2025-01-07", "side": 1, "e": 40000.0, "x": 39900.0},
     {"arm": "BUY", "day": "2025-01-09", "side": 1, "e": 40000.0, "x": 39900.0}, {"arm": "THU", "day": "2025-01-09", "side": -1, "e": 40000.0, "x": 39900.0},
     {"arm": "A2", "day": "2025-01-07", "side": -1, "e": 40000.0, "x": 39950.0}]


def trade(arm, day, side, e, x, swap=0.0):
    return {"arm": arm, "symbol": "N225_JPY", "entry_time": f"{day} 08:44:00".replace("-", "."), "side": str(side), "entry_price": str(e), "exit_price": str(x),
            "money_per_point": "10", "swap": str(swap), "commission": "0", "stop_price": "0"}


def test_cost_is_the_same_trade_difference():
    # 買いは買値（+9円）で入り売値で出る・スワップ −1円ぶん（1円＝10）→ 費用 10円／売りは出る値が 11円高い → 11円。向きがちがう取引と損切りの腕は使わない
    ts = [trade("BUY~0", "2025-01-06", 1, 40009, 40100, -10), trade("THU~0", "2025-01-09", -1, 40000, 39911), trade("A2~0", "2025-01-07", 1, 40000, 1), trade("BUY~1", "2025-01-07", 1, 1, 2)]
    fee, each = P.cost(B, ts)
    assert fee == 10.5 and each == {"BUY": [1, 10.0], "THU": [1, 11.0]}


def test_methods_and_stat():
    r = P.rows_of(B, "NR10F-Q4", 10.0)                       # 月〜水は買い・木曜は売り（木曜の買いは入らない）
    assert [d for d, _ in r] == ["2025-01-06", "2025-01-07", "2025-01-09"] and abs(r[0][1] - 0.225) < 1e-9 and abs(r[1][1] + 0.275) < 1e-9 and abs(r[2][1] - 0.225) < 1e-9
    assert len(P.rows_of(B, "NR10F-Q2", 10.0)) == 1 and len(P.rows_of(B, "NR10", 10.0)) == 3 and len(P.rows_of(B, "A2", 10.0)) == 1
    s = P.stat(r)
    assert s["n"] == 3 and abs(s["mean"] - 0.058333) < 1e-5 and s["years"] == {"2025": [3, round(0.175 / 3, 6)]}
    assert set(P.IDS.values()) <= set(P.S.NIGHT) | {"NR10F-Q2"} and len(P.IDS) == 9


def test_audit_rows_pass_the_gate_shape():
    a = P.audit_rows(B, "NR9F-A2", "A2", 10.0)
    assert len(a) == 1 and a[0]["entry_time"].startswith("2025-01-07T14:59") and a[0]["exit_time"].startswith("2025-01-08T09:00") and abs(a[0]["net"] - 0.1) < 1e-6


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("OK", k)
