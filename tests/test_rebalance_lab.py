# -*- coding: utf-8 -*-
"""R12（rebalance_lab.py）のテスト。2026-12-18 新設。値動きは作り物。

確かめること＝①月の P・E・T の決め方（E＝T の4つ前）②信号の向き（株が勝ったら売り）③損益と費用 ④判定
⑤check は損益を出さない → run を1回だけ ⑥登録とワークフロー。

実行:  python tests/test_rebalance_lab.py
"""
import datetime as dt
import json
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import rebalance_lab as R  # noqa: E402

D = dt.date


def raises(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def bdays(start, end):
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def series(start=D(2002, 7, 1), end=D(2026, 12, 15), seed=3):
    """株と債券を作り物の乱数で動かす（月末の4日に決まった癖は入れない）"""
    days = bdays(start, end)
    rng = np.random.default_rng(seed)
    eq = 100 * np.exp(np.cumsum(rng.normal(0.0001, 0.01, len(days))))
    bd = 100 * np.exp(np.cumsum(rng.normal(0.0001, 0.003, len(days))))
    return [(d, float(x)) for d, x in zip(days, eq)], [(d, float(x)) for d, x in zip(days, bd)]


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = text.split("## R12 ")[1].split("\n## ")[0]
    assert R.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert (R.BACK, R.COST, R.MIN_N, R.MIN_SIDE, R.ALPHA, R.MAX_MISS) == (4, 0.02, 200, 40, 0.05, 0.02)
    assert (R.EQ, R.BOND, R.FIRST_M, R.LAST_M) == ("^GSPC", "IEF", (2002, 9), (2026, 11))


def test_month_days_and_signal_side():
    days = bdays(D(2020, 1, 1), D(2020, 3, 31))
    eq = [(d, 100.0 + (5 if d >= D(2020, 2, 10) else 0)) for d in days]   # 2月に株だけ上げ、3月は動かない
    bd = [(d, 100.0) for d in days]
    ms, miss = R.months(eq, bd, first=(2020, 2), last=(2020, 3))
    feb = ms[0]
    assert miss == 0 and feb["ym"] == "2020-02" and feb["P"] == D(2020, 1, 31) and feb["T"] == D(2020, 2, 28)
    assert feb["E"] == D(2020, 2, 24)                           # T の4つ前の取引日
    assert feb["sig"] > 0 and feb["side"] == -1                 # 株が勝った＝売り
    mar = ms[1]
    assert mar["sig"] == 0 and mar["side"] == 0                 # 動きなし＝入らない


def test_trade_pnl_and_legs():
    m = {"ym": "2020-02", "T": D(2020, 2, 28), "E": D(2020, 2, 24), "side": -1, "sig": 0.05,
         "pE": 100.0, "pT": 98.0, "pTm1": 99.0, "pNext": 97.0}
    t = R.trades([m])[0]
    assert abs(t["gross"] - 2.0) < 1e-9 and abs(t["net"] - (2.0 - R.COST)) < 1e-9
    assert abs(R.trades([m], leg="LAST")[0]["gross"] - (-1) * (98 / 99 - 1) * 100) < 1e-9
    assert abs(R.trades([m], leg="ETm1")[0]["gross"] - 1.0) < 1e-9
    assert R.trades([dict(m, side=0)]) == []


def test_verdict():
    b = {lab: {"mean": 0.1} for _, _, lab in R.BLOCKS}
    assert R.verdict({"n": 150, "mean": 0.1, "t": 3, "p": 0.001, "blocks": b})[0] == "hold"
    assert R.verdict({"n": 280, "mean": -0.1, "t": -1, "p": 0.8, "blocks": b})[0] == "stop"
    assert R.verdict({"n": 280, "mean": 0.1, "t": 1, "p": 0.16, "blocks": b})[0] == "stop"
    bad = dict(b, **{R.BLOCKS[0][2]: {"mean": -0.1}})
    assert R.verdict({"n": 280, "mean": 0.1, "t": 2, "p": 0.02, "blocks": bad})[0] == "stop"
    assert R.verdict({"n": 280, "mean": 0.1, "t": 2, "p": 0.02, "blocks": b})[0] == "go"


def test_check_then_run_once():
    eq, bd = series()
    with tempfile.TemporaryDirectory() as tmp:
        pre = os.path.join(tmp, R.PREREG)
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        open(pre, "w", encoding="utf-8").write("まだ")
        assert raises(lambda: R.evaluate("check", eq, bd, root=tmp, out_json=oj, out_md=om))
        open(pre, "w", encoding="utf-8").write(R.code_sha()[:12])
        assert raises(lambda: R.evaluate("run", eq, bd, root=tmp, out_json=oj, out_md=om))     # check がまだ
        d = R.evaluate("check", eq, bd, others={"^N225": eq}, root=tmp, out_json=oj, out_md=om)
        assert d["counts"]["months"] == 291 and d["counts"]["missing_months"] == 0
        md = open(om, encoding="utf-8").read()
        assert "判定（1回だけ）" not in md and "費用後" not in md and "result" not in d and "verdicts" not in d
        if d["stage"] == "check_stopped":                     # 作り物の債券は年の上げが見張りに入るとは限らない
            assert all(s.startswith("(c)") for s in d["stops"]), d["stops"]
            json.dump(dict(d, stage="checked", stops=[]), open(oj, "w", encoding="utf-8"), default=str)
        d = R.evaluate("run", eq, bd, others={"^N225": eq}, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "done" and d["verdicts"]["Q1"]["status"] in ("go", "stop"), d.get("note")
        assert "日経平均（同じ米国の信号・自分の E→T）" in d["result"]["read"] and len(d["result"]["risk"]["worst5"]) == 5
        assert raises(lambda: R.evaluate("run", eq, bd, root=tmp, out_json=oj, out_md=om))     # 1回だけ
        assert raises(lambda: R.evaluate("check", eq, bd, root=tmp, out_json=oj, out_md=om))


def test_check_stops_when_too_few():
    eq, bd = series(start=D(2020, 1, 1))
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, R.PREREG), "w", encoding="utf-8").write(R.code_sha()[:12])
        d = R.evaluate("check", eq, bd, root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"))
        assert d["stage"] == "check_stopped" and any(s.startswith("(a)") for s in d["stops"])


def test_workflow_and_registrations():
    wf = open(".github/workflows/rebalance-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "schedule" not in wf and "python -u rebalance_lab.py" in wf
    assert "tests/test_rebalance_lab.py" in wf and "rebalance-lab.json" in wf
    import check_site_consistency as C
    import verified_list as V
    assert "rebalance-lab.json" in C.SYNC_FORBIDDEN and "rebalance-lab.md" in C.SYNC_FORBIDDEN
    assert any(s[0] == "rebalance-lab.json" for s in V.SOURCES)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
