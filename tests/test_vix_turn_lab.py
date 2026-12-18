# -*- coding: utf-8 -*-
"""R13（vix_turn_lab.py）のテスト。2026-12-18 新設。値動きは作り物。

確かめること＝①合図は比が 1 以上から 1 未満に戻った日・前に使った合図から20取引日以内は使わない ②次の日の引けで入り
10取引日あとに出る・ふだんとの差 ③判定 ④check は損益を出さない → run を1回だけ ⑤登録とワークフロー。

実行:  python tests/test_vix_turn_lab.py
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
import vix_turn_lab as V  # noqa: E402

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


def series(start=D(2006, 7, 17), end=D(2026, 12, 15), every=120, seed=5):
    """VIX3M は 20 のまま・VIX はふだん 16、every 日ごとに5日だけ 25（逆の並び）。S&P500 は乱数"""
    days = bdays(start, end)
    vix = np.full(len(days), 16.0)
    for i in range(50, len(days), every):
        vix[i:i + 5] = 25.0
    rng = np.random.default_rng(seed)
    px = 100 * np.exp(np.cumsum(rng.normal(0.0001, 0.008, len(days))))
    z = lambda a: [(d, float(x)) for d, x in zip(days, a)]  # noqa: E731
    return z(vix), z(np.full(len(days), 20.0)), z(px), z(px * 0.5)


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = text.split("## R13 ")[1].split("\n## ")[0]
    assert V.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert (V.THR, V.GAP, V.HOLD, V.DELAY, V.COST, V.MIN_N, V.ALPHA) == (1.0, 20, 10, 1, 0.02, 30, 0.05)
    assert (V.FIRST, V.LAST) == (D(2006, 7, 17), D(2026, 11, 30))


def test_signals_and_gap():
    r = np.array([0.9, 1.1, 0.9, 1.2, 0.95] + [0.9] * 20 + [1.1, 0.9])
    sig, skipped = V.signals(r)
    assert sig == [2, 26] and skipped == 1                       # 4 は 2 から20日以内＝使わない
    assert V.signals(r, gap=0)[0] == [2, 4, 26]
    assert V.inv_len(r, 2) == 1 and V.inv_len(r, 4) == 1


def test_trade_next_close_and_excess():
    days = bdays(D(2020, 1, 1), D(2020, 3, 1))
    px = np.arange(100.0, 100.0 + len(days))
    t = V.trades(days, px, [3], base=0.5)[0]
    assert t["in"] == days[4] and t["out"] == days[14]           # 次の取引日の引け → 10取引日あと
    g = (px[14] / px[4] - 1) * 100
    assert abs(t["net"] - (g - V.COST)) < 1e-9 and abs(t["ex"] - (g - V.COST - 0.5)) < 1e-9
    assert V.trades(days, px, [len(days) - 5]) == []             # 出る日が無い


def test_verdict():
    b = {lab: {"mean": 0.1} for _, _, lab in V.BLOCKS}
    ok = {"n": 40, "mean": 0.5, "t": 2.5, "p": 0.01, "blocks": b, "net": {"mean": 0.8}}
    assert V.verdict(dict(ok, n=20))[0] == "hold"
    assert V.verdict(dict(ok, mean=-0.1))[0] == "stop"
    assert V.verdict(dict(ok, p=0.2))[0] == "stop"
    assert V.verdict(dict(ok, blocks=dict(b, **{V.BLOCKS[1][2]: {"mean": -0.1}})))[0] == "stop"
    assert V.verdict(dict(ok, net={"mean": -0.1}))[0] == "stop"
    assert V.verdict(ok)[0] == "go"


def test_check_then_run_once():
    vix, v3, px, nk = series()
    with tempfile.TemporaryDirectory() as tmp:
        pre = os.path.join(tmp, V.PREREG)
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        open(pre, "w", encoding="utf-8").write("まだ")
        assert raises(lambda: V.evaluate("check", vix, v3, px, root=tmp, out_json=oj, out_md=om))
        open(pre, "w", encoding="utf-8").write(V.code_sha()[:12])
        assert raises(lambda: V.evaluate("run", vix, v3, px, root=tmp, out_json=oj, out_md=om))   # check がまだ
        d = V.evaluate("check", vix, v3, px, nk=nk, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "checked", d.get("stops")
        assert d["counts"]["signals"] >= 40 and d["counts"]["missing_days"] == 0
        md = open(om, encoding="utf-8").read()
        assert "判定（1回だけ）" not in md and "合図の一覧" not in md and "result" not in d and "verdicts" not in d
        d = V.evaluate("run", vix, v3, px, nk=nk, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "done" and d["verdicts"]["Q1"]["status"] in ("go", "stop"), d.get("note")
        assert "日経（次の東京の引けで買い・10日）" in d["result"]["read"] and len(d["result"]["events"]) == d["result"]["Q1"]["n"]
        assert json.load(open(oj, encoding="utf-8"))["verdicts"]["Q1"]["n"] == d["result"]["Q1"]["n"]
        assert raises(lambda: V.evaluate("run", vix, v3, px, root=tmp, out_json=oj, out_md=om))   # 1回だけ


def test_check_stops_when_inverted_too_often():
    vix, v3, px, _ = series()
    vix = [(d, 25.0) for d, _ in vix]                            # いつも逆の並び
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, V.PREREG), "w", encoding="utf-8").write(V.code_sha()[:12])
        d = V.evaluate("check", vix, v3, px, root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"))
        assert d["stage"] == "check_stopped" and any(s.startswith("(d)") for s in d["stops"])
        assert any(s.startswith("(c)") for s in d["stops"]) and any(s.startswith("(a)") for s in d["stops"])


def test_workflow_and_registrations():
    wf = open(".github/workflows/vix-turn-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "schedule" not in wf and "python -u vix_turn_lab.py" in wf
    assert "tests/test_vix_turn_lab.py" in wf and "vix-turn-lab.json" in wf
    import check_site_consistency as C
    import verified_list as VL
    assert "vix-turn-lab.json" in C.SYNC_FORBIDDEN and "vix-turn-lab.md" in C.SYNC_FORBIDDEN
    assert any(s[0] == "vix-turn-lab.json" for s in VL.SOURCES)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
