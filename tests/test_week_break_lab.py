# -*- coding: utf-8 -*-
"""WB1（week_break_lab.py）のテスト。2026-12-16 新設。値動きは作り物。

確かめること＝①週の区切り（NY 日曜 17:00 から）②順張りの約定（買値・滑り）と損切りが先 ③だましの入り方 ④入らない足
⑤形の数 1,728 ⑥check は損益を出さない → run を1回だけ ⑦登録の文に指紋。
実行:  python tests/test_week_break_lab.py
"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import week_break_lab as W  # noqa: E402

UTC = dt.timezone.utc
SPREAD = 0.0002


def bars(start, prices):
    """start（UTC）から1時間ごと。prices＝[(o,h,l,c)] の中値。売値＝中値−差/2・買値＝中値＋差/2"""
    idx = pd.date_range(start, periods=len(prices), freq="h", tz="UTC")
    p = np.array(prices, float)
    d = {}
    for j, k in enumerate("ohlc"):
        d["b" + k] = p[:, j] - SPREAD / 2
        d["a" + k] = p[:, j] + SPREAD / 2
    d["v"] = np.ones(len(p))
    return pd.DataFrame(d, index=idx)


def two_weeks(week2):
    """前の週（夏・NY 日曜 17:00＝UTC 21:00）は 1.00〜1.01 の間・120本。続けて今週の足 week2"""
    w1 = [(1.005, 1.01, 1.0, 1.005)] * 120
    start = dt.datetime(2024, 7, 7, 21, tzinfo=UTC)               # 日曜 NY 17:00
    gap = (dt.datetime(2024, 7, 14, 21, tzinfo=UTC) - start) // dt.timedelta(hours=1) - 120
    fill = [(1.005, 1.006, 1.004, 1.005)] * gap
    return W.frame(bars(start, w1 + fill + week2))


def test_week_parts():
    w, wd, nyh, nywd, jh = W.week_parts(dt.datetime(2024, 7, 7, 21, tzinfo=UTC))
    assert w == dt.date(2024, 7, 8) and wd == 0 and nyh == 17 and jh == 6
    w, wd, *_ = W.week_parts(dt.datetime(2024, 7, 12, 19, tzinfo=UTC))        # 金曜 NY 15:00
    assert w == dt.date(2024, 7, 8) and wd == 4


def week2_up_then_hold():
    q = [(1.005, 1.006, 1.004, 1.005)] * 10                       # 日曜 17:00〜 月曜 02:00 NY
    q += [(1.009, 1.0115, 1.008, 1.011)]                           # 上抜け（H=1.01）
    q += [(1.011, 1.012, 1.0105, 1.0115)] * 120
    return q


def test_follow_fill_and_exit():
    A = two_weeks(week2_up_then_hold())
    evs = W.events(A, 0.0001)
    f = [e for e in evs if e["kind"] == "順張り"]
    assert len(f) >= 1
    e = [x for x in f if x["week"] == dt.date(2024, 7, 15)][0]
    assert e["side"] == 1 and abs(e["R"] - 0.01) < 1e-9
    assert abs(e["fill"] - (1.01 + SPREAD / 2 + 0.00005)) < 1e-9          # H（始値より上）＋差の半分＋滑り
    k, px, why = W.exit_of(A, e, 0.25, 0.25, 0.0001)                       # 利確 1.0125 は届かない・損切り 1.0075 も届かない
    assert why == "TIME" and A["nywd"][k] == 4 and A["nyh"][k] == 15
    k, px, why = W.exit_of(A, e, 0.1, 0.25, 0.0001)                        # 利確 1.0110 に次の足で届く
    assert why == "TP" and k == e["i"] + 1


def test_stop_first_when_both():
    q = [(1.005, 1.006, 1.004, 1.005)] * 10 + [(1.009, 1.0115, 1.008, 1.011)]
    q += [(1.011, 1.03, 0.99, 1.011)] + [(1.011, 1.012, 1.0105, 1.0115)] * 120
    A = two_weeks(q)
    e = [x for x in W.events(A, 0.0001) if x["kind"] == "順張り" and x["week"] == dt.date(2024, 7, 15)][0]
    k, px, why = W.exit_of(A, e, 0.5, 0.5, 0.0001)
    assert why == "SL" and px < e["fill"]


def test_fake_entry_next_open_opposite():
    q = [(1.005, 1.006, 1.004, 1.005)] * 10 + [(1.009, 1.0115, 1.008, 1.009)]      # 抜けて同じ足で戻る
    q += [(1.008, 1.009, 1.007, 1.008)] * 120
    A = two_weeks(q)
    e = [x for x in W.events(A, 0.0001) if x["kind"] == "だまし" and x["week"] == dt.date(2024, 7, 15)][0]
    assert e["side"] == -1 and abs(e["fill"] - (1.008 - SPREAD / 2)) < 1e-9      # 次の足の売値の始値で売る


def test_blocked_and_cell_filter():
    ev = {"blocked": True, "wd": 0, "jsth": 10}
    assert not W.in_cell(ev, "全部", "全部")
    ev = {"blocked": False, "wd": 3, "jsth": 10}
    assert not W.in_cell(ev, "月〜水", "全部") and W.in_cell(ev, "全部", "東京") and not W.in_cell(ev, "全部", "NY")


def test_cells_count():
    tr = {p: {} for p in ("EURUSD", "GBPUSD", "USDJPY", "AUDUSD", "USDCHF", "USDCAD", "NZDUSD",
                          "EURJPY", "GBPJPY", "AUDJPY", "EURAUD", "GBPAUD")}
    assert len(W.cells_of(tr)) == 1728


def test_check_then_run_once():
    tmp = tempfile.mkdtemp()
    try:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## WB1\n指紋 `{W.code_sha()[:12]}`\n")
        cells = {}
        rng = np.random.default_rng(1)
        for i in range(10):
            cells[f"形{i}"] = {"key": ["EURUSD", "順張り", "全部", "全部", 0.5, 0.5],
                               "sel": W.stats(rng.normal(0.01 * i, 0.1, 200)), "conf": W.stats(rng.normal(0.0, 0.1, 150))}
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        cov = {"missing_ratio": 0.0, "last": "x", "events": 1}
        d = W.evaluate("check", cells, cov, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "checked" and "picked" not in d
        d = W.evaluate("run", cells, cov, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "done" and len(d["picked"]) == 5 and set(d["verdicts"]) == {"WB1", "WB2", "WB3", "WB4", "WB5"}
        try:
            W.evaluate("run", cells, cov, root=tmp, out_json=oj, out_md=om)
            raise AssertionError("2回目が通った")
        except SystemExit:
            pass
        cov2 = {"missing_ratio": 0.05, "last": "x", "events": 1}
        os.remove(oj)
        assert W.evaluate("check", cells, cov2, root=tmp, out_json=oj, out_md=om)["stage"] == "check_stopped"
    finally:
        shutil.rmtree(tmp)


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## WB1 " in text
    sec = text.split("## WB1 ")[1].split("\n## ")[0]
    assert W.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert (W.TOP, round(W.ALPHA, 4), W.MIN_SEL, W.MIN_CONF, W.SLIP_PIPS) == (5, 0.01, 80, 60, 0.5)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_") and (len(sys.argv) < 2 or k != "test_prereg_matches_the_code" or sys.argv[1] != "--no-prereg"):
            f()
            print("ok", k)
