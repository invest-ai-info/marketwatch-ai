# -*- coding: utf-8 -*-
"""NR2 日経225にでたらめに入る・幅を25通りに（nikkei_width_lab.py・PILLAR_PREREG.md「NR2」）のテスト。2026-12-07 新設。

値動きはすべて作り物＝ネットにつながない。確かめること＝①事前登録と定数・道具の指紋（2つのファイル）の一致 ②幅を引数にした1回の取引が
NR1 の取引と同じ答え（利確100円・損切り50円）③利確100円・損切り50円の升が NR1 の腕（いつも買い・表裏・休みなし・いつも売り・良いほう）と
同じ数字 ④でたらめな値動きでは、どの幅でも利確の割合が 損切り÷(利確＋損切り)・費用前が約0（理屈との一致）⑤良いほうに読む表
⑥check → run の順と1回だけ・点検（25通りが同じ時刻に重なっても銘柄の名前で分ける）⑦ワークフロー・SYNC 禁忌・検証済みリスト・研究ラボの一覧。

実行:  python tests/test_nikkei_width_lab.py     （pytest 不要。pytest でも動く）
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
import test_nikkei_random_lab as T  # noqa: E402


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR2 日経225にでたらめに入る" in text
    assert W.code_sha()[:12] in text, "登録の文に道具の指紋が無い"
    assert W.CODE_FILES == ("nikkei_width_lab.py", "nikkei_random_lab.py")
    assert W.WIDTHS == (50.0, 100.0, 150.0, 200.0, 300.0) and len(W.COMBOS) == 25
    assert (W.COST, W.N_SEEDS, W.SEED, W.N_BOOT, W.N_Q, W.MIN_TRADES, W.UNIT) == (6.0, 200, 20261207, 20000, 50, 100, 50.0)
    assert abs(W.ALPHA - 0.05 / 50) < 1e-12 and W.COST_READ == (0.0, 6.0, 11.0)
    assert W.COST == N.COST and W.SEED == N.SEED and (N.PAUSE_AFTER, N.PAUSE_MIN) == (2, 30)
    for w in ("50・100・150・200・300円", "25通り", "99.9", "20261207", "6円", "200通り", "9:00〜14:59"):
        assert w in text, w


def test_trade_matches_nr1_at_100_and_50():
    days = T.weekdays(dt.date(2021, 1, 4), 4)
    B = T.fake_bars(days, seed=5, sigma=6.0)
    for k in range(len(days)):
        o, h, lo, c = B["o"][k], B["h"][k], B["l"][k], B["c"][k]
        for i in range(0, N.N_MIN, 7):
            for side in (1, -1):
                assert W.trade(o, h, lo, c, i, side, 100.0, 50.0) == N.trade(o, h, lo, c, i, side), (k, i, side)


def test_the_100_50_cell_repeats_nr1():
    days = T.weekdays(dt.date(2021, 1, 4), 12)
    B = T.fake_bars(days, seed=9, sigma=6.0)
    use = list(range(len(days)))
    a = N.simulate(B, use, n_seeds=3, log=lambda s: None)
    b = W.simulate_combo(B, use, 100.0, 50.0, n_seeds=3)
    for arm in ("L", "L0", "S", "Lopt", "R"):
        for f in N.FIELDS:
            assert np.allclose(a["arms"][arm][f], b["arms"][arm][f]), (arm, f)
    assert a["trades"] == b["trades"]


def test_random_walk_gives_the_theory_for_every_width():
    """理屈：癖の無い値動きでは、利確に届く割合＝損切り÷(利確＋損切り)・費用前の平均は0（幅をいくつか）"""
    days = T.weekdays(dt.date(2021, 1, 4), 100)
    B = T.fake_bars(days, seed=7, sigma=8.0)
    use = list(range(len(days)))
    for tp, sl in ((50.0, 50.0), (150.0, 50.0), (50.0, 150.0)):
        sim = W.simulate_combo(B, use, tp, sl, n_seeds=2)
        for arm in ("L", "R"):
            sh = W.shares(sim["arms"][arm])
            q = W.question(sim["arms"][arm])
            assert q["n"] > 1000, (tp, sl, arm)
            assert abs(sh["tp_of_decided"] - sl / (tp + sl)) < 0.04, (tp, sl, arm, sh["tp_of_decided"])
            th = sl / (tp + sl)
            se = (tp + sl) * (th * (1 - th)) ** 0.5 / q["n"] ** 0.5          # 1回の損益のばらつき ÷ √回数
            assert abs(q["gross"]) < 4 * se, (tp, sl, arm, q["gross"], se)
            assert abs(q["value"] - q["gross"] + W.COST) < 1e-9


def test_optimistic_reads_both_as_take_profit():
    o, h, lo, c = T.bars([(30000, 30010, 29995, 30005), (30005, 30160, 29900, 30000), *T.flat(2, 30000)])
    v = np.ones(len(o))
    tab = W.day_table(o, h, lo, c, v, 150.0, 100.0)
    assert tab[3][0][0] and tab[1][0][0] == -100.0 and tab[2][0][0] == N.SL_K
    opt = W.optimistic(tab, 150.0)
    assert opt[1][0][0] == 150.0 and opt[2][0][0] == N.TP_K and opt[3][0][0]


def test_check_then_run_once_and_outputs():
    days = T.weekdays(dt.date(2021, 1, 4), 40)
    B = T.fake_bars(days, seed=11, sigma=6.0)
    saved = (W.WIDTHS, W.COMBOS, W.N_BOOT)
    W.WIDTHS = (50.0, 100.0)
    W.COMBOS = tuple((tp, sl) for tp in W.WIDTHS for sl in W.WIDTHS)
    W.N_BOOT = 300
    try:
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
                f.write(f"## NR2（2026-12-07 登録）\n道具の指紋 `{W.code_sha()[:12]}`\n")
            oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
            kw = dict(root=tmp, out_json=oj, out_md=om, n_seeds=2, log=lambda s: None)
            try:
                W.evaluate("run", B, days, **kw)
                raise AssertionError("check より先に数えた")
            except SystemExit:
                pass
            d = W.evaluate("check", B, days, **kw)
            assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d
            assert set(d["combos"]) == {"T50S50", "T50S100", "T100S50", "T100S100"}
            assert all(v["one_at_a_time"] and v["trades"] > 0 for v in d["combos"].values())
            text = open(om, encoding="utf-8").read()
            assert "費用後" not in text.split("## 件数")[1].split("（check")[0]          # check は損益を出さない
            d = W.evaluate("run", B, days, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
            assert d["stage"] == "done", d.get("note")
            assert set(d["verdicts"]) == {"Q1", "Q2"} and d["unit"] == "R" and d["kind"] == "backtest"
            assert all(v["status"] in ("stop", "plus") for v in d["verdicts"].values())
            assert all("通り" in v["reason"] or "✅" in v["reason"] for v in d["verdicts"].values())
            aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
            assert aud["NR2"]["passed"] and aud["NR2"]["n_rows"] > 100
            md = open(om, encoding="utf-8").read()
            assert "Q2 表裏の費用前の1回あたり" in md and "投資助言ではありません" in md and "利確50・損切り100" in md
            json.loads(open(oj, encoding="utf-8").read())
            try:
                W.evaluate("run", B, days, **kw)
                raise AssertionError("2回数えた")
            except SystemExit:
                pass
    finally:
        W.WIDTHS, W.COMBOS, W.N_BOOT = saved


def test_audit_rows_keep_each_width_apart():
    days = T.weekdays(dt.date(2021, 1, 4), 3)
    B = T.fake_bars(days, seed=3, sigma=6.0)
    use = list(range(len(days)))
    rows = []
    for tp, sl in ((50.0, 50.0), (100.0, 50.0)):
        tr = W.long_trades(W.combo_tables(B, use, tp, sl))
        rows += W.audit_rows(B, use, tp, sl, tr)
    assert {r["symbol"] for r in rows} == {"JPN225-T50S50", "JPN225-T100S50"}
    import result_audit as RA
    fs = RA.audit(rows, RA.Context(kind="trade", one_at_a_time=False, missing_ratio=0.0))
    assert not [f for f in fs if f.check == "A8"]


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-width-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "nikkei_width_lab.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_width_lab.py" in wf and "verified_list.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf
    assert "year: [2021, 2022, 2023, 2024, 2025, 2026]" in wf
    import check_site_consistency as C
    assert {"nikkei-width-lab.json", "nikkei-width-lab.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-width-lab.json" and s[2] == "NR2" for s in V.SOURCES)
    assert "nikkei-width-lab.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
