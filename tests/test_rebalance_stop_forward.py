# -*- coding: utf-8 -*-
"""R12S（rebalance_stop_forward.py）のテスト。2026-12-19 新設。値動きは作り物。
確かめること＝①損切りの式（買い・売り・飛び越え）②損切りなしは R12 と同じ数 ③終わった月だけ・書き換えない ④判定1回 ⑤登録の指紋と、置き場・見張り番・番付・地図への登録
実行:  python tests/test_rebalance_stop_forward.py"""
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import rebalance_stop_forward as F  # noqa: E402

D, R = dt.date, F.R


def _days(end, start=D(2026, 10, 1)):
    return [d for d in (start + dt.timedelta(days=i) for i in range((end - start).days + 1)) if d.weekday() < 5]


def series(end, up=False):
    """株が債券より弱い（up なら強い）作り物。値は毎日ほぼ同じ幅で動き、高値・安値は終値の上下 0.1"""
    ds = _days(end)
    eq = [100.0 + i * (0.1 if up else -0.1) for i in range(len(ds))]
    return [(d, c, c + 0.1, c - 0.1, c) for d, c in zip(ds, eq)], [(d, 100.0) for d in ds]


def _m(side):
    return {"side": side, "pE": 100.0, "pT": 102.0, "E": D(2026, 12, 25), "T": D(2026, 12, 31)}


def test_stop_by_hand():
    bar = lambda d, o, h, l: (D(2026, 12, d), o, h, l, 100.0)  # noqa: E731
    calm = [bar(28, 100, 101, 99), bar(31, 100, 101, 99)]
    t = F.with_stop(_m(1), calm, 5.0)
    assert not t["hit"] and abs(t["net"] - 1.98) < 1e-9
    t = F.with_stop(_m(1), [bar(25, 100, 100, 50)] + calm + [], 5.0)
    assert not t["hit"]                                              # 入った日の安値は見ない（引けで入る）
    t = F.with_stop(_m(1), [bar(28, 99, 100, 94)], 5.0)
    assert t["hit"] and abs(t["net"] + 5.04) < 1e-9 and t["out_day"] == D(2026, 12, 28)      # 線の値・費用0.02＋滑り0.02
    t = F.with_stop(_m(1), [bar(28, 92, 93, 91)], 5.0)
    assert abs(t["net"] + 8.04) < 1e-9                               # 飛び越えたら始値
    t = F.with_stop(_m(-1), [bar(28, 101, 106, 90)], 5.0)
    assert t["hit"] and abs(t["net"] + 5.04) < 1e-9                  # 売りは上側
    assert not F.with_stop(_m(-1), [bar(28, 100, 101, 90)], 5.0)["hit"]
    try:
        F.with_stop(_m(1), [(D(2026, 12, 28), None, 1, 1, 1)], 5.0)
        raise AssertionError("欠けた値で数えた")
    except SystemExit:
        pass


def test_finished_months_only_and_same_as_r12_without_a_stop():
    for up in (False, True):
        st = F.empty_state()
        assert F.update(st, *series(D(2026, 12, 31), up)) == 0
        bars, bond = series(D(2027, 1, 4), up)
        assert F.update(st, bars, bond) == 1 and st["progress"] == {"Q1S": 1}
        ms, _ = R.months([(b[0], b[4]) for b in bars], bond, first=(2026, 12), last=(2026, 12))
        x = st["months"][0]
        assert x["side"] == (-1 if up else 1) and not x["hit"] and abs(x["r"] - R.trades(ms)[0]["net"] / 100) < 1e-6 and x["hold"] == x["r"]
        first = json.dumps(x)
        assert F.update(st, [(d, o * 2, h * 2, l * 2, c * 2) for d, o, h, l, c in bars], bond) == 0 and json.dumps(st["months"][0]) == first


def test_judge_and_late_use_this_arm():
    st = F.empty_state()
    st["months"] = [{"m": f"x{i}", "r": 0.004 + (0.002 if i % 2 else -0.002)} for i in range(36)]
    assert F.judge(st, "2029-12-05")["status"] == "plus" and "Q1S" in st["verdicts"] and F.judge(st, "x") is None
    st = F.empty_state()
    assert not F.late(st, "2027-01-08") and F.late(st, "2027-01-09")
    import rebalance_forward as O
    assert O.ARM == "Q1" and O.empty_state()["section"] == "R12F"    # 元の道具には触らない


def test_main_and_registration():
    bars, bond = series(D(2027, 1, 4))
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, F.OUT_JSON)
        for body, ok in (("# x\n\n## R12S まだ\n", False), (f"# x\n\n## R12S 登録\n`{F.code_sha()[:12]}`\n", True)):
            with open(os.path.join(tmp, F.B.PREREG), "w", encoding="utf-8") as f:
                f.write(body)
            try:
                F.main("2027-01-05", tmp, lambda: bars, lambda c, adj=False: bond)
                assert ok
            except SystemExit:
                assert not ok
            assert os.path.exists(out) is ok
        with open(os.path.join(tmp, F.OUT_MD), encoding="utf-8") as f:
            md = f.read()
        assert "いま：1回" in md and "％／回" not in md              # 途中の平均は出さない


def test_registered_everywhere():
    read = lambda p: open(p, encoding="utf-8").read()  # noqa: E731
    sec = read("PILLAR_PREREG.md").split("\n## R12S ")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec and "5％" in sec and "36回" in sec and (F.STOP, F.GOAL, F.REGISTERED) == (5.0, 36, "2026-12-19")
    wf = read(".github/workflows/rebalance-stop-forward.yml")
    assert wf.count("- cron:") == 3 and "python rebalance_stop_forward.py" in wf and "tests/test_rebalance_stop_forward.py" in wf and "rebalance-forward" not in wf
    import check_site_consistency as C
    import edge_ranking as E
    import growth_yardstick as G
    import verified_list as V
    assert {F.OUT_JSON, F.OUT_MD} <= set(C.SYNC_FORBIDDEN) and any(s[0] == F.OUT_JSON for s in V.SOURCES)
    assert '"rebalance-stop-forward.yml"' in read("check_automation_health.py") and "rebalance-stop-forward.yml" in read("RESEARCH_LABS.md")
    assert any(c.get("fwd") and c["fwd"][:2] == (F.OUT_JSON, "Q1S") for c in E.CANDIDATES)
    d = {"months": [{"t1": "2026-12-31", "r": 0.01}, {"t1": "2027-01-29", "r": None}]}
    assert G.READERS[F.OUT_JSON](d, "Q1S", "") == ([("2026-12-31", 1.0)], "2027-01-29")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
