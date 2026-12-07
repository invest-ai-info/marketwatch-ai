# -*- coding: utf-8 -*-
"""NR3 のチャート用の書き出し（nikkei_edge_chart.py・読むだけ）のテスト。2026-12-07 新設。値動きは作り物。

確かめること＝①書き出した1日の売買が NR3 の道具（day_run）と同じ ②表裏の腕は run と同じ並び（0番）＝1通りで数えた日ごとの損益と同じ
③累積用の日ごとの費用後が simulate_combo と同じ ④ワークフローは手動のみで、何もコミットしない。

実行:  python tests/test_nikkei_edge_chart.py
"""
import datetime as dt
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_width_lab as W  # noqa: E402
import nikkei_edge_lab as E  # noqa: E402
import nikkei_edge_chart as C  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402


def run_dump():
    days = T.weekdays(dt.date(2021, 1, 4), 12)
    B = T.fake_bars(days, seed=5, sigma=6.0)
    use = list(range(len(days)))
    lines = []
    C.dump(B, use, [3, 11], log=lines.append, n_seeds=1)
    return B, use, lines


def test_day_lines_repeat_the_lab():
    B, use, lines = run_dump()
    recs = [json.loads(x[len("CHART_DAY "):]) for x in lines if x.startswith("CHART_DAY ")]
    assert len(recs) == 4 and {r["date"] for r in recs} == {"2021-01-07", "2021-01-19"}
    for tp, sl in C.WIDTHS:
        sim = E.simulate_combo(B, use, tp, sl, n_seeds=1)
        for r in (x for x in recs if (x["tp"], x["sl"]) == (tp, sl)):
            di = 3 if r["date"] == "2021-01-07" else 11
            k = use[di]
            T3 = E.day_tables(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k], tp, sl)
            for a in ("Q1", "Q2", "Q4", "Q5"):
                rule, order = E.arm_rule(a)
                _, tr = E.day_run(T3, rule, order, keep=True)
                assert [t[:3] + [t[4], t[5]] for t in r["arms"][a]["trades"]] == [[j, x, s, round(p, 1), kd] for j, x, s, p, kd in tr]
            if (tp, sl) == (100.0, 50.0):
                for name, side in (("N1L", 1), ("N1S", -1)):
                    _, t1 = N.run_day(W.day_table(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k], tp, sl), [side] * (N.N_MIN + 1), True, keep=True)
                    assert [t[:3] + [t[4], t[5]] for t in r["arms"][name]["trades"]] == [[j, x, s, round(p, 1), kd] for j, x, s, p, kd in t1]
                    assert all(t[2] == side for t in r["arms"][name]["trades"]) and r["arms"][name]["trades"][0][0] < E.START
            else:
                assert "N1L" not in r["arms"] and "N1S" not in r["arms"]
            for a in ("Q3", "B"):
                want = sim["arms"][a]["pnl"][di] - E.cost_of(a) * sim["arms"][a]["n"][di]
                assert abs(r["arms"][a]["net"] - want) < 0.06 and r["arms"][a]["n"] == sim["arms"][a]["n"][di], (a, r["date"])


def test_equity_lines_repeat_simulate_combo():
    B, use, lines = run_dump()
    eq = [json.loads(x[len("CHART_EQ "):]) for x in lines if x.startswith("CHART_EQ ")]
    assert len(eq) == len(C.ARMS) * len(C.WIDTHS) + 2 * len(W.COMBOS)
    for name, key in (("N1L", "L"), ("N1S", "S")):                             # NR2 のいつも買い（L）・いつも売り（S）と同じ
        got = [e for e in eq if e["arm"] == name]
        assert len(got) == len(W.COMBOS)
        for e in got:
            q = W.simulate_combo(B, use, e["tp"], e["sl"], n_seeds=0)["arms"][key]
            assert np.allclose(e["net"], np.round(q["pnl"] - N.COST * q["n"], 1))
        n1 = next(e for e in got if (e["tp"], e["sl"]) == (100.0, 50.0))
        a = N.simulate(B, use, n_seeds=1, log=lambda s: None)["arms"][key]      # NR1 の L・S と同じ
        assert np.allclose(n1["net"], np.round(a["pnl"] - N.COST * a["n"], 1)) and np.allclose(n1["n"], a["n"])
    long_ = next(e for e in eq if e["arm"] == "N1L" and (e["tp"], e["sl"]) == (100.0, 50.0))
    short = next(e for e in eq if e["arm"] == "N1S" and (e["tp"], e["sl"]) == (100.0, 50.0))
    assert long_["net"] != short["net"]                                         # 買いと売りを取り違えていない
    for e in (x for x in eq if x["arm"] not in ("N1L", "N1S")):
        sim = E.simulate_combo(B, use, e["tp"], e["sl"], n_seeds=1, keep=False)
        x = sim["arms"][e["arm"]]
        assert np.allclose(e["net"], np.round(x["pnl"] - E.cost_of(e["arm"]) * x["n"], 1))
    dates = json.loads(next(x for x in lines if x.startswith("CHART_DATES "))[len("CHART_DATES "):])
    assert len(dates) == len(use)


def test_workflow_reads_only():
    wf = open(".github/workflows/nikkei-edge-chart.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "schedule" not in wf and "nikkei_edge_chart.py" in wf
    assert "git push" not in wf and "git commit" not in wf and "contents: read" in wf
    assert "tests/test_nikkei_edge_chart.py" in wf


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"✅ {name}")
            except AssertionError as e:
                fails += 1
                print(f"❌ {name}: {e}")
    sys.exit(1 if fails else 0)
