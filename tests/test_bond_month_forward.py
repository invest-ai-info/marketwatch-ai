# -*- coding: utf-8 -*-
"""BF1F（bond_month_forward.py）のテスト。2026-12-23 新設。値動きは作り物。
確かめること＝①損切りの式 ②入る日・終わった月だけ・書き換えない ③取引日の抜けで止まる ④判定48回で1回 ⑤登録の指紋と、置き場・見張り番・番付・地図への登録
実行:  python tests/test_bond_month_forward.py"""
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import bond_month_forward as F  # noqa: E402

D = dt.date


def series(end, start=D(2026, 11, 2)):
    """12-25 と 1-1 は休み。毎日 0.1 ずつ上がる"""
    ds = [d for d in (start + dt.timedelta(days=i) for i in range((end - start).days + 1)) if d.weekday() < 5 and d not in (D(2026, 12, 25), D(2027, 1, 1))]
    return [(d, 100 + i * .1, 100.2 + i * .1, 99.8 + i * .1, 100 + i * .1) for i, d in enumerate(ds)]


def stops(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def test_stop_by_hand():
    day = lambda n, o, lo, c=100.0: (D(2026, 12, n), o, 101.0, lo, c)  # noqa: E731
    t = F.trade([day(28, 100, 50), day(29, 100, 99), day(30, 100, 99, 101.0)], 0, 2)
    assert not t["hit"] and abs(t["net"] - 0.95) < 1e-9                       # 入った日の安値は見ない・費用 0.05
    t = F.trade([day(28, 100, 99), day(29, 99, 96), day(30, 100, 99)], 0, 2)
    assert t["hit"] and abs(t["net"] + 3.05) < 1e-9 and t["out_day"] == D(2026, 12, 29)
    t = F.trade([day(28, 100, 99), day(29, 95, 94), day(30, 100, 99)], 0, 2)
    assert abs(t["net"] + 5.05) < 1e-9                                        # 飛び越えたら始値
    assert stops(lambda: F.trade([day(28, 100, 99), (D(2026, 12, 29), None, 1, 1, 1)], 0, 1))


def test_months():
    st, b = F.empty_state(), series(D(2026, 12, 31))
    assert F.update(st, b, [x[0] for x in b]) == 0                            # 月が終わったと分かる前は数えない（11月も数えない）
    b = series(D(2027, 1, 4))
    assert F.update(st, b, [x[0] for x in b]) == 1 and st["progress"] == {"M": 1}
    m = st["months"][0]
    assert (m["m"], m["t0"], m["t1"]) == ("2026-12", "2026-12-23", "2026-12-31") and m["r"] > 0
    first = json.dumps(m)
    assert F.update(st, [(d, *(x * 2 for x in v)) for d, *v in b], [x[0] for x in b]) == 0 and json.dumps(st["months"][0]) == first


def test_missing_day_records_nothing():
    b = series(D(2027, 1, 4))
    st = F.empty_state()
    assert stops(lambda: F.update(st, [x for x in b if x[0] != D(2026, 12, 29)], [x[0] for x in b])) and st["months"] == []


def test_judge_once_at_48_and_late():
    st = F.empty_state()
    st["months"] = [{"m": f"x{i}", "r": 0.004 + (0.002 if i % 2 else -0.002)} for i in range(47)]
    assert st["goal"] == F.GOAL == 48 and F.judge(st, "x") is None
    st["months"].append({"m": "x47", "r": 0.004})
    assert F.judge(st, "2030-12-05")["status"] == "plus" and F.judge(st, "x") is None
    st = F.empty_state()
    assert not F.late(st, "2027-01-08") and F.late(st, "2027-01-09")
    import rebalance_forward as O
    assert (O.ARM, O.GOAL) == ("Q1", 36)                                       # 元の道具には触らない


def test_main_and_registration():
    b = series(D(2027, 1, 4))
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, F.OUT_JSON)
        for body, ok in (("# x\n\n## BF1F まだ\n", False), (f"# x\n\n## BF1F 登録\n`{F.code_sha()[:12]}`\n", True)):
            with open(os.path.join(tmp, F.B.PREREG), "w", encoding="utf-8") as f:
                f.write(body)
            assert stops(lambda: F.main("2027-01-05", tmp, lambda c: b)) is not ok and os.path.exists(out) is ok
        with open(os.path.join(tmp, F.OUT_MD), encoding="utf-8") as f:
            md = f.read()
        assert "いま：1回" in md and "％／回" not in md                        # 途中の平均は出さない


def test_registered_everywhere():
    read = lambda p: open(p, encoding="utf-8").read()  # noqa: E731
    sec = read("PILLAR_PREREG.md").split("\n## BF1F ")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec and "3％" in sec and "48回" in sec and (F.STOP, F.HOLD, F.COST) == (3.0, 5, 0.05)
    wf = read(".github/workflows/bond-month-forward.yml")
    assert wf.count("- cron:") == 3 and "python bond_month_forward.py" in wf and "tests/test_bond_month_forward.py" in wf and "rebalance" not in wf
    import check_site_consistency as C
    import edge_ranking as E
    import growth_yardstick as G
    import verified_list as V
    assert {F.OUT_JSON, F.OUT_MD} <= set(C.SYNC_FORBIDDEN) and any(s[0] == F.OUT_JSON for s in V.SOURCES)
    assert '"bond-month-forward.yml"' in read("check_automation_health.py") and "bond-month-forward.yml" in read("RESEARCH_LABS.md")
    assert (F.OUT_JSON, "M") in E.NOT_LISTED and (F.OUT_JSON, "M") in E.WATCH_NAMES
    d = {"months": [{"t1": "2026-12-31", "r": 0.01}]}
    assert G.READERS[F.OUT_JSON](d, "M", "") == ([("2026-12-31", 1.0)], "2026-12-31")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
