# -*- coding: utf-8 -*-
"""NR4（nikkei_dow_lab.py）のテスト。2026-12-07 新設。値動きもダウも作り物。

確かめること＝①東京の日ごとに「その日より前の最後のNYの日」のダウを使う（休みの日・同じ値・古すぎる値）
②ダウの逆（C）とダウと同じ向き（F）を足すと、いつも買い（L）といつも売り（S）を足したものと毎日同じ（向きを入れ替えただけ）
③L・S は NR2 の部品とまったく同じ数字 ④Q2 の差の数え方 ⑤check → run を1回だけ・ダウの値が変わったら数えない ⑥登録。

実行:  python tests/test_nikkei_dow_lab.py
"""
import datetime as dt
import json
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_width_lab as W  # noqa: E402
import nikkei_dow_lab as D  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402


def fake_dow(first, last, seed=7):
    """作り物のダウ（平日だけ・3万ドルの近く）"""
    rng = np.random.default_rng(seed)
    rows, d, c = [], first, 30000.0
    while d <= last:
        if d.weekday() < 5:
            c *= 1 + rng.normal(0, 0.01)
            rows.append((d, round(c, 2)))
        d += dt.timedelta(days=1)
    return rows


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR4 日経225" in text
    assert D.code_sha()[:12] in text, "登録の文に道具の指紋が無い"
    assert D.CODE_FILES == ("nikkei_dow_lab.py", "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert D.WIDTHS == W.WIDTHS and D.COMBOS == W.COMBOS and len(D.COMBOS) == 25
    assert (D.COST, D.SEED, D.N_BOOT, D.N_Q, D.MIN_TRADES, D.UNIT) == (6.0, 20261207, 20000, 50, 100, 50.0)
    assert abs(D.ALPHA - 0.05 / 50) < 1e-12 and D.COST_READ == (0.0, 6.0, 11.0)
    assert (D.DOW, D.MAX_AGE, D.BIG) == ("^DJI", 5, 0.01)
    assert D.COST == N.COST and (N.PAUSE_AFTER, N.PAUSE_MIN) == (2, 30)
    for w in ("^DJI", "その日より前の最後のNYの日", "売りだけ", "買いだけ", "入らない", "見ないで決める", "99.9", "20,000", "20261207", "5日"):
        assert w in text.split("## NR4 日経225")[1], w


def test_dow_sides_uses_the_last_ny_day_before_tokyo():
    rows = [(dt.date(2020, 12, 30), 100.0), (dt.date(2020, 12, 31), 101.0), (dt.date(2021, 1, 4), 100.0),
            (dt.date(2021, 1, 5), 100.0), (dt.date(2021, 1, 7), 102.0)]
    tokyo = [dt.date(2020, 12, 31), dt.date(2021, 1, 4), dt.date(2021, 1, 5), dt.date(2021, 1, 6), dt.date(2021, 1, 7),
             dt.date(2021, 1, 8)]
    s = D.dow_sides(tokyo, D.dow_moves(rows))
    assert s[0] is None                                                     # 12-31 より前の変化が無い（12-30 は1日目）
    assert (s[1]["us"], s[1]["side"], s[1]["age"], s[1]["stale"]) == ("2020-12-31", -1, 4, False)   # 上げた晩 → 売り
    assert (s[2]["us"], s[2]["side"], s[2]["stale"]) == ("2021-01-04", 1, False)                    # 下げた晩 → 買い
    assert (s[3]["us"], s[3]["side"]) == ("2021-01-05", 0)                                         # 同じ → 入らない
    assert (s[4]["us"], s[4]["side"], s[4]["stale"]) == ("2021-01-05", 0, True)                     # NY が休み＝前と同じ晩
    assert (s[5]["us"], s[5]["side"], s[5]["age"]) == ("2021-01-07", -1, 1)                         # 東京の同じ日のNYは使わない
    assert abs(s[1]["chg"] - 0.01) < 1e-12


def test_dow_problem_catches_holes():
    rows = fake_dow(dt.date(2020, 3, 2), dt.date(2021, 2, 26))
    tokyo = T.weekdays(dt.date(2021, 1, 4), 30)
    s = D.dow_sides(tokyo, D.dow_moves(rows))
    assert D.dow_problem(rows, s) is None
    holed = [r for r in rows if not (dt.date(2021, 1, 6) <= r[0] <= dt.date(2021, 1, 14))]
    s2 = D.dow_sides(tokyo, D.dow_moves(holed))
    assert "抜けている" in D.dow_problem(holed, s2)
    assert "中央値" in D.dow_problem([(d, c / 10) for d, c in rows], s)
    assert "前のNYの日が無い" in D.dow_problem(rows, [None] + s[1:])


def setup(nd=12, seed=5):
    days = T.weekdays(dt.date(2021, 1, 4), nd)
    B = T.fake_bars(days, seed=seed, sigma=6.0)
    use = list(range(len(days)))
    sides = D.dow_sides(days, D.dow_moves(fake_dow(dt.date(2020, 3, 2), days[-1])))
    return days, B, use, sides


def test_arms_follow_the_dow_and_mirror():
    days, B, use, sides = setup()
    sides[2] = dict(sides[2], side=0)                                       # 同じだった晩の翌日＝C・F は入らない
    for tp, sl in ((100.0, 50.0), (300.0, 100.0)):
        tables = W.combo_tables(B, use, tp, sl)
        sim = D.simulate_combo(B, use, sides, tp, sl, tables=tables)
        a = sim["arms"]
        ref = W.simulate_combo(B, use, tp, sl, n_seeds=0, tables=tables)["arms"]
        for f in N.FIELDS:
            assert np.allclose(a["L"][f], ref["L"][f]) and np.allclose(a["S"][f], ref["S"][f]), f     # NR2 の部品と同じ
        for di in range(len(use)):
            s = sides[di]["side"]
            if s == 0:
                assert a["C"]["n"][di] == 0 and a["F"]["n"][di] == 0
                continue
            r, _ = N.run_day(tables[di], [s] * (N.N_MIN + 1), True)
            assert abs(a["C"]["pnl"][di] - r["pnl"]) < 1e-9 and a["C"]["n"][di] == r["n"]
            for f in ("pnl", "n"):                                          # 向きを入れ替えただけ
                assert abs(a["C"][f][di] + a["F"][f][di] - a["L"][f][di] - a["S"][f][di]) < 1e-9
        assert all(sides[di]["side"] == s for di, i, j, s, p, k in sim["trades"])
        assert W.one_at_a_time_ok(sim["trades"])


def test_info_question_is_the_gap_to_half_and_half():
    days, B, use, sides = setup(nd=20, seed=9)
    sides[4] = dict(sides[4], side=0)                                       # 同じだった晩の翌日は見ない側からも外す
    side = np.array([s["side"] for s in sides])
    sim = D.simulate_combo(B, use, sides, 100.0, 50.0)
    a = sim["arms"]
    saved = D.N_BOOT
    D.N_BOOT = 200
    try:
        q = D.info_question(a["C"], a["L"], a["S"], side)
    finally:
        D.N_BOOT = saved
    m = side != 0
    p = np.mean(side[m] < 0)
    assert abs(q["sell_share"] - p) < 1e-12 and 0 < p < 1
    base = (np.sum(p * a["S"]["pnl"][m] + (1 - p) * a["L"]["pnl"][m])) / np.sum(p * a["S"]["n"][m] + (1 - p) * a["L"]["n"][m])
    assert abs(q["base_gross"] - base) < 1e-9
    assert abs(q["value"] - (np.sum(a["C"]["pnl"]) / np.sum(a["C"]["n"]) - base)) < 1e-9
    assert q["lo"] <= q["value"] <= q["hi"] and q["summary"] in (D.I_PLUS, D.I_SPLIT, D.I_MINUS, D.I_ZERO, D.FEW)
    all_sell = [dict(s, side=-1) for s in sides]                            # 毎日売り＝いつも売りとの差
    a2 = D.simulate_combo(B, use, all_sell, 100.0, 50.0)["arms"]
    D.N_BOOT = 200
    try:
        q2 = D.info_question(a2["C"], a2["L"], a2["S"], [-1] * len(sides))
    finally:
        D.N_BOOT = saved
    assert abs(q2["gross"] - W.per_trade(a2["S"]["pnl"], a2["S"]["n"], 0.0)) < 1e-9
    assert abs(q2["value"]) < 1e-9                                          # 毎日売り＝同じ割合（全部売り）と同じ＝差 0


def test_check_then_run_once_and_outputs():
    days = T.weekdays(dt.date(2021, 1, 4), 40)
    B = T.fake_bars(days, seed=11, sigma=6.0)
    dow = fake_dow(dt.date(2020, 3, 2), days[-1])
    saved = (D.WIDTHS, D.COMBOS, D.N_BOOT)
    D.WIDTHS = (50.0, 100.0)
    D.COMBOS = tuple((tp, sl) for tp in D.WIDTHS for sl in D.WIDTHS)
    D.N_BOOT = 300
    try:
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
                f.write(f"## NR4（2026-12-07 登録）\n道具の指紋 `{D.code_sha()[:12]}`\n")
            oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
            chart = []
            kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None, chart=chart.append)
            try:
                D.evaluate("run", B, days, dow, **kw)
                raise AssertionError("check より先に数えた")
            except SystemExit:
                pass
            d = D.evaluate("check", B, days, dow, **kw)
            assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d and not chart
            assert set(d["combos"]) == {"T50S50", "T50S100", "T100S50", "T100S100"}
            assert all(v["one_at_a_time"] and v["trades"] > 0 for v in d["combos"].values())
            t = d["dow"]["total"]
            assert t["up"] + t["down"] + t["flat"] == 40 and d["dow_sha"]
            text = open(om, encoding="utf-8").read()
            assert "費用後" not in text.split("## 件数")[1].split("（check")[0]          # check は損益を出さない
            c11 = next(c for x, c in dow if x == dt.date(2021, 1, 11))
            moved = [(x, c11 if x == dt.date(2021, 1, 12) else c) for x, c in dow]     # 1-12 の晩を「同じ」にする＝向きの並びが変わる
            try:
                D.evaluate("run", B, days, moved, **kw)
                raise AssertionError("ダウの値が変わったのに数えた")
            except SystemExit as e:
                assert "ダウの向き" in str(e)
            d = D.evaluate("run", B, days, dow, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
            assert d["stage"] == "done", d.get("note")
            assert set(d["verdicts"]) == {"Q1", "Q2"} and d["unit"] == "R" and d["kind"] == "backtest"
            assert all(v["status"] in ("stop", "plus") for v in d["verdicts"].values())
            aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
            assert aud["NR4"]["passed"] and aud["NR4"]["n_rows"] > 100
            md = open(om, encoding="utf-8").read()
            assert "Q2 ダウを見る値打ち" in md and "投資助言ではありません" in md and "利確50・損切り100" in md
            json.loads(open(oj, encoding="utf-8").read().replace("NaN", "null"))
            eq = [json.loads(x[len("CHART_EQ "):]) for x in chart if x.startswith("CHART_EQ ")]
            assert len(eq) == 4 * 4 and all(len(e["net"]) == 40 for e in eq)
            assert any(x.startswith("CHART_DOW ") for x in chart)
            try:
                D.evaluate("run", B, days, dow, **kw)
                raise AssertionError("2回数えた")
            except SystemExit:
                pass
    finally:
        D.WIDTHS, D.COMBOS, D.N_BOOT = saved


def test_audit_rows_keep_each_width_apart():
    days, B, use, sides = setup(nd=4, seed=3)
    rows = []
    for tp, sl in ((50.0, 50.0), (100.0, 50.0)):
        rows += D.audit_rows(B, use, tp, sl, D.simulate_combo(B, use, sides, tp, sl)["trades"])
    assert {r["symbol"] for r in rows} == {"JPN225-DOW-T50S50", "JPN225-DOW-T100S50"} and {r["study"] for r in rows} == {"NR4"}
    import result_audit as RA
    fs = RA.audit(rows, RA.Context(kind="trade", one_at_a_time=False, missing_ratio=0.0))
    assert not [f for f in fs if f.check == "A8"]


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-dow-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "nikkei_dow_lab.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_dow_lab.py" in wf and "verified_list.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf
    assert "year: [2021, 2022, 2023, 2024, 2025, 2026]" in wf and "yfinance" in wf
    import check_site_consistency as C
    assert {"nikkei-dow-lab.json", "nikkei-dow-lab.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-dow-lab.json" and s[2] == "NR4" for s in V.SOURCES)
    assert "nikkei-dow-lab.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
