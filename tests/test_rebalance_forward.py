# -*- coding: utf-8 -*-
"""R12F（rebalance_forward.py）のテスト。2026-12-18 新設。値動きは作り物。

確かめること＝①2026-12 の月から・終わった月だけ足す・一度足した月は書き換えない ②損益は R12 と同じ関数
③36回で1回だけ判定・途中で決めない ④遅れの見張り ⑤登録・ワークフロー・置き場の登録。

実行:  python tests/test_rebalance_forward.py
"""
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import rebalance_forward as F  # noqa: E402
import rebalance_lab as R  # noqa: E402

D = dt.date


def bdays(start, end):
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def series(end, start=D(2026, 10, 1)):
    days = bdays(start, end)
    eq = [(d, 100.0 + i * (0.3 if (i // 7) % 2 else -0.2)) for i, d in enumerate(days)]
    bd = [(d, 100.0 + i * 0.01) for i, d in enumerate(days)]
    return eq, bd


def test_prereg_has_the_fingerprint():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = text.split("## R12F ")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec
    assert (F.GOAL, F.ALPHA, F.FIRST_M, F.REGISTERED) == (36, 0.05, (2026, 12), "2026-12-18")
    assert F.CODE_FILES == ("rebalance_forward.py", "rebalance_lab.py")


def test_only_finished_months_from_december_and_never_rewritten():
    st = F.empty_state()
    eq, bd = series(D(2026, 12, 31))
    assert F.update(st, eq, bd) == 0                       # 12月はまだ次の取引日が無い＝終わっていない
    eq, bd = series(D(2027, 1, 4))
    assert F.update(st, eq, bd) == 1 and st["months"][0]["m"] == "2026-12"
    m = st["months"][0]
    assert m["t0"] == "2026-12-25" and m["t1"] == "2026-12-31"   # 作り物の暦は祝日なし＝T の4つ前は 25日
    ms, _ = R.months(eq, bd, first=(2026, 12), last=(2026, 12))
    t = R.trades(ms)[0]
    assert abs(m["r"] - t["net"] / 100) < 1e-6 and m["side"] == ms[0]["side"]
    eq2 = [(d, v * 1.1) for d, v in eq]                     # あとで値が変わっても書き換えない
    assert F.update(st, eq2, bd) == 0 and st["months"][0]["r"] == m["r"]
    eq, bd = series(D(2027, 2, 2))
    assert F.update(st, eq, bd) == 1 and [x["m"] for x in st["months"]] == ["2026-12", "2027-01"]
    assert st["progress"] == {"Q1": 2}


def test_judge_once_at_36():
    st = F.empty_state()
    st["months"] = [{"m": f"x{i}", "r": 0.004 + (0.002 if i % 2 else -0.002)} for i in range(35)]
    assert F.judge(st, "2029-12-05") is None                # 35回では決めない
    st["months"].append({"m": "x35", "r": 0.004})
    v = F.judge(st, "2029-12-05")
    assert v["status"] == "plus" and v["n"] == 36 and v["lo"] < v["mean"] < v["hi"]
    assert F.judge(st, "2030-01-05") is None                # 1回だけ
    st2 = F.empty_state()
    st2["months"] = [{"m": f"x{i}", "r": (0.01 if i % 2 else -0.0105)} for i in range(36)]
    assert F.judge(st2, "2029-12-05")["status"] == "stop"


def test_late_watch():
    st = F.empty_state()
    assert not F.late(st, "2026-12-20")                      # 先月（11月）は数える前
    assert not F.late(st, "2027-01-08")                      # 9日より前
    assert F.late(st, "2027-01-09")
    st["months"].append({"m": "2026-12", "r": 0.0})
    assert not F.late(st, "2027-01-09")


def test_main_writes_and_refuses_without_registration():
    eq, bd = series(D(2027, 1, 4))
    fetch = lambda code, adj=False: bd if code == R.BOND else eq  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, F.PREREG), "w", encoding="utf-8").write("## R12F まだ\n")
        try:
            F.main(today="2027-01-05", root=tmp, fetch=fetch)
            raise AssertionError("登録が無いのに数えた")
        except SystemExit:
            pass
        open(os.path.join(tmp, F.PREREG), "w", encoding="utf-8").write(f"## R12F 登録\n指紋 {F.code_sha()[:12]}\n")
        st = F.main(today="2027-01-05", root=tmp, fetch=fetch)
        d = json.load(open(os.path.join(tmp, F.OUT_JSON), encoding="utf-8"))
        assert d["progress"] == {"Q1": 1} == st["progress"] and d["kind"] == "forward" and d["fwd_start"] == "2026-12-01"
        assert "2026-12" in open(os.path.join(tmp, F.OUT_MD), encoding="utf-8").read()


def test_workflow_and_registrations():
    wf = open(".github/workflows/rebalance-forward.yml", encoding="utf-8").read()
    assert "schedule:" not in wf and "workflow_dispatch" in wf and "python rebalance_forward.py" in wf
    assert "python tests/test_rebalance_forward.py" in wf and "rebalance-forward.json" in wf
    import check_site_consistency as C
    import verified_list as V
    assert "rebalance-forward.json" in C.SYNC_FORBIDDEN and "rebalance-forward.md" in C.SYNC_FORBIDDEN
    assert any(s[0] == "rebalance-forward.json" for s in V.SOURCES)
    assert '"rebalance-forward.yml"' not in open("check_automation_health.py", encoding="utf-8").read()   # 2026-12-19 入れ替えで終了
    assert V.retired("rebalance-forward.json", "Q1")
    assert "REBAL_FWD" in open("research_map.py", encoding="utf-8").read()
    import growth_yardstick as G
    assert "rebalance-forward.json" in G.READERS


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
