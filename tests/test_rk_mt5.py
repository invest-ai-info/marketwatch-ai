# -*- coding: utf-8 -*-
"""rk_mt5.py（番付の手法を MT5 の実際のティックで1回だけ数える道具）のテスト。 実行: python tests/test_rk_mt5.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rk_mt5 as K  # noqa: E402

CAL = [{"date": "2025-01-06", "prev1": "", "next1": "2025-01-07", "hold": 1, "wd": 0},
       {"date": "2025-01-09", "prev1": "2025-01-08", "next1": "2025-01-10", "hold": 1, "wd": 3},
       {"date": "2025-01-10", "prev1": "2025-01-09", "next1": "2025-01-14", "hold": 0, "wd": 4},
       {"date": "2025-07-07", "prev1": "2025-07-04", "next1": "2025-07-08", "hold": 1, "wd": 0}]


def trade(o, sym, **k):
    return dict({"arm": o["arm"], "plan_in": o["plan_in"], "entry_time": o["plan_in"], "exit_time": o["plan_out"], "side": "1", "volume": "0.01",
                 "entry_price": "40000.0", "exit_price": "40100.0", "money_per_point": "10", "swap": "-9", "commission": "-8", "reason": "TIME",
                 "stop_price": "0", "spread": "8.0", "symbol": sym}, **k)


def test_server_time():
    # 日本時間 15:44＝サーバー 8:44（冬）・9:44（夏）
    xs = [o for o in K.night_orders(CAL) if o["arm"] == "BUY"]
    assert [o["plan_in"] for o in xs] == ["2025.01.06 08:44:00", "2025.01.09 08:44:00", "2025.07.07 09:44:00"]
    assert xs[0]["plan_out"] == "2025.01.07 01:45:00" and xs[0]["late_in"] == "2025.01.06 08:45:00"
    assert K.from_server("2025.07.07 09:44:00").astimezone(K.JST).strftime("%H:%M") == "15:44"
    thu = [o for o in K.night_orders(CAL) if o["arm"] == "THU"]
    assert len(thu) == 1 and thu[0]["side"] == -1 and K.wd_of(thu[0]["plan_in"]) == 3


def test_lunch_and_tom():
    o = K.lunch_orders(CAL)[0]
    assert (o["plan_in"], o["ref_from"], o["ref"], o["plan_out"]) == ("2025.01.06 05:30:00", "2025.01.06 02:00:00", "2025.01.06 04:30:00", "2025.01.06 08:00:00")
    days = ["2025-06-26", "2025-06-27", "2025-06-30", "2025-07-01", "2025-07-02", "2025-07-03", "2025-07-07"]
    t, = K.tom_orders(days)
    assert t["plan_in"] == "2025.06.27 22:55:00" and t["plan_out"] == "2025.07.03 19:55:00"      # 7/3 は早じまい（12:55 NY）


def test_ml_times():
    assert K.stamp(K.server(K.ml_open("ES=F", "2025-03-10"))) == "2025.03.10 01:00:00"           # 夏時間の切り替わりの日曜の夕方
    assert K.stamp(K.server(K.ml_close("ES=F", "2025-03-12"))) == "2025.03.12 23:00:00"
    assert K.stamp(K.server(K.ml_open("^FTSE", "2025-03-12"))) == "2025.03.12 11:00:00"          # 米国だけ夏時間の週
    assert K.stamp(K.server(K.ml_close("BTC-USD", "2025-01-01"))) == "2025.01.02 02:00:00"


def test_methods_pick():
    xs = [trade(o, "N225_JPY") for o in K.night_orders(CAL)]
    assert [len(K.pick(xs, m)) for m in ("NR10", "NR10F-Q3", "NR10F-Q4", "R10F-F2")] == [3, 2, 3, 0]


def test_values():
    v = K.values(trade({"arm": "BUY", "plan_in": "2025.01.06 08:44:00", "plan_out": "2025.01.07 01:45:00"}, "N225_JPY"))
    assert abs(v["net"] - (100 - 1.7) / 40000 * 100) < 1e-9 and v["r"] is None
    v = K.values(trade({"arm": "x", "plan_in": "", "plan_out": ""}, "N225_JPY", stop_price="39600.0", swap="0", commission="0"))
    assert abs(v["r"] - 0.25) < 1e-9


def test_check_catches():
    orders = {"N225_JPY": [dict(o, side=str(o["side"])) for o in K.night_orders(CAL) + K.lunch_orders(CAL)]}
    good = [trade(o, "N225_JPY", side=o["side"] if o["side"] != "9" else "1") for o in orders["N225_JPY"]]
    nr12 = [{"date": "2025-01-06", "side": "1", "entry_price": "40000.5"}]
    np1 = [{"strategy": "C", "date": "2025-01-06", "side": "1", "entry_price": "40000.0"}]
    ck = K.check(orders, good, [], {}, np1, nr12)
    assert not ck["bad"] and not ck["methods"]["NR10"]["why"] and not ck["methods"]["R10F-F2"]["why"]
    late = [dict(good[0], entry_time="2025.01.06 08:46:00")] + good[1:]
    assert K.check(orders, late, [], {}, np1, nr12)["bad"]                                     # 決めた1分を過ぎて入った
    assert K.check(orders, good[1:], [], {}, np1, nr12)["bad"]                                  # 取引も出来事も無い注文
    ev = [dict(arm="BUY", plan_in=good[0]["plan_in"], kind="LATE", symbol="N225_JPY")]
    assert K.check(orders, good[1:], ev, {}, np1, nr12)["methods"]["NR10"]["why"]                # 入れなかった注文が 5％を超えた
    assert K.check(orders, good, [], {}, np1, [dict(nr12[0], entry_price="40010")])["methods"]["NR10"]["why"]


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_"):
            f()
            print("OK", k)
