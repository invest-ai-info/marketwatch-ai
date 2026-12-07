# -*- coding: utf-8 -*-
"""NR3 日経225で「入る理由を足す」と「指値で費用を下げる」（nikkei_edge_lab.py・PILLAR_PREREG.md「NR3」）のテスト。2026-12-07 新設。

値動きはすべて作り物＝ネットにつながない。確かめること＝①事前登録と定数・道具の指紋（3つのファイル）の一致 ②指値の約定の決まり
（さらに1呼値抜けたら約定・約定した足の損切りは数え利確は数えない・窓・売りは鏡）③朝の向き・直近30分の向きは先の値を見ない
④表裏・成行を 9:00 から回すと NR1・NR2 の1日の流れと同じ数字 ⑤向きの腕は決まった向きにだけ入り、9:30 より前に入らず、1度に1つ
⑥でたらめな値動きでは、成行は費用前が約0・指値は約 −5円（1呼値ぶん不利な所で約定するから）＝理屈との一致
⑦check → run の順と1回だけ・点検（腕と幅を銘柄の名前で分ける）⑧ワークフロー・SYNC 禁忌・検証済みリスト・研究ラボの一覧。

実行:  python tests/test_nikkei_edge_lab.py     （pytest 不要。pytest でも動く）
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
import nikkei_edge_lab as E  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR3 日経225で" in text
    assert E.code_sha()[:12] in text, "登録の文に道具の指紋が無い"
    assert E.CODE_FILES == ("nikkei_edge_lab.py", "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert E.WIDTHS == W.WIDTHS and len(E.COMBOS) == 25
    assert (E.START, E.LOOK, E.TICK, E.COST_MKT, E.COST_LIM) == (30, 30, 5.0, 6.0, 1.0)
    assert (E.N_SEEDS, E.SEED, E.N_BOOT, E.N_Q, E.MIN_TRADES, E.UNIT) == (200, 20261207, 50000, 125, 100, 50.0)
    assert abs(E.ALPHA - 0.05 / 125) < 1e-12 and E.COST_READ == (0.0, 1.0, 6.0, 11.0)
    assert E.QS == {"Q1": ("M", "mkt"), "Q2": ("K", "mkt"), "Q3": ("R", "lim"), "Q4": ("M", "lim"), "Q5": ("K", "lim")}
    assert E.COST_MKT == N.COST and (N.PAUSE_AFTER, N.PAUSE_MIN) == (2, 30)
    for w in ("朝の向き", "直近30分の向き", "指値", "1呼値", "9:30", "125", "99.96", "50,000", "20261207", "手数料 1円", "−5円"):
        assert w in text, w


def test_limit_waits_for_one_more_tick():
    # 0本目：始値 30000・安値 29996（4円しか下げない）＝買いの指値は約定しない。1本目：安値 29995＝約定
    o, h, lo, c = T.bars([(30000, 30002, 29996, 30001), (30001, 30003, 29996, 30000), *T.flat(3, 30000)])
    assert E.limit_trade(o, h, lo, c, 0, 1, 100.0, 50.0) is None
    assert E.limit_trade(o, h, lo, c, 1, 1, 100.0, 50.0) is not None              # 30001−5＝29996 に届いた
    assert E.limit_trade(o, h, lo, c, 0, -1, 100.0, 50.0) is None                  # 売りは 30005 まで上がらないと約定しない


def test_limit_take_profit_stop_and_the_fill_bar():
    # 約定した足（0本目）で 100円上まで行っても利確に数えない → 1本目で 30100 に届く＝利確
    o, h, lo, c = T.bars([(30000, 30120, 29990, 30010), (30010, 30100, 30005, 30090), *T.flat(3, 30090)])
    assert E.limit_trade(o, h, lo, c, 0, 1, 100.0, 50.0) == (1, 100.0, N.TP_K, False)
    # 約定した足で損切りの値まで下げた＝その足で損切り（悪いほう）
    o, h, lo, c = T.bars([(30000, 30010, 29940, 29960), *T.flat(3, 29960)])
    assert E.limit_trade(o, h, lo, c, 0, 1, 100.0, 50.0) == (0, -50.0, N.SL_K, False)
    # 次の足が損切りより下で始まった（窓）＝その始値
    o, h, lo, c = T.bars([(30000, 30010, 29990, 29995), (29900, 29910, 29880, 29890), *T.flat(3, 29890)])
    assert E.limit_trade(o, h, lo, c, 0, 1, 100.0, 50.0) == (1, -100.0, N.SL_K, False)
    # 売りは鏡
    o, h, lo, c = T.bars([(30000, 30010, 29990, 29995), (29995, 29998, 29900, 29905), *T.flat(3, 29905)])
    assert E.limit_trade(o, h, lo, c, 0, -1, 100.0, 50.0) == (1, 100.0, N.TP_K, False)
    # 15時まで届かない＝最後の足の終値
    o, h, lo, c = T.bars([(30000, 30010, 29990, 29995), *T.flat(3, 30020)])
    j, p, k, amb = E.limit_trade(o, h, lo, c, 0, 1, 100.0, 50.0)
    assert (j, k) == (3, N.END_K) and abs(p - 20.0) < 1e-9


def test_directions_do_not_look_ahead():
    n = N.N_MIN
    o = np.full(n, 30000.0)
    c = np.full(n, 30000.0)
    c[E.START - 1] = 30010.0                      # 9:29 の終値が 9:00 の始値より上＝朝は買い
    o[40:] = 30050.0                              # 40本目から上がった
    dm, dk = E.directions(o, c)
    assert dm == 1
    assert dk[39] == 0 and dk[40] == 1 and dk[69] == 1 and dk[70] == 0   # 30本前と比べる（70本目は 40本目と同じ値）
    assert all(x == 0 for x in dk[:E.LOOK])
    o2 = o.copy()
    o2[200:] = 0.0                                # 先の値を変えても、それより前の向きは変わらない
    assert E.directions(o2, c)[1][:200] == dk[:200]


def test_coin_flip_market_from_nine_repeats_nr1_and_nr2():
    days = T.weekdays(dt.date(2021, 1, 4), 6)
    B = T.fake_bars(days, seed=9, sigma=6.0)
    for k in range(len(days)):
        args = (B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k])
        for tp, sl in ((100.0, 50.0), (50.0, 150.0)):
            T3 = E.day_tables(*args, tp, sl)
            tab = W.day_table(*args, tp, sl)
            rng = np.random.default_rng([1, k])
            sides = (rng.integers(0, 2, N.N_MIN + 1) * 2 - 1).tolist()
            a, ta = N.run_day(tab, sides, True, keep=True)
            b, tb = E.day_run(T3, "R", "mkt", sides=sides, keep=True, start=0)
            assert ta == tb and all(a[f] == b[f] for f in N.FIELDS), (k, tp, sl)


def test_direction_arms_follow_their_rule():
    days = T.weekdays(dt.date(2021, 1, 4), 8)
    B = T.fake_bars(days, seed=4, sigma=7.0)
    for k in range(len(days)):
        o, h, lo, c, v = B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]
        T3 = E.day_tables(o, h, lo, c, v, 100.0, 50.0)
        dm, dk = E.directions(o, c)
        for rule, order in (("M", "mkt"), ("K", "mkt"), ("M", "lim"), ("K", "lim")):
            r, tr = E.day_run(T3, rule, order, keep=True)
            assert r["n"] == len(tr)
            last = -1
            for j, x, s, p, kind in tr:
                assert j >= E.START and j > last and x >= j
                assert s == (dm if rule == "M" else dk[j]) and s != 0
                if order == "lim":
                    assert (lo[j] <= o[j] - E.TICK + 1e-6) if s > 0 else (h[j] >= o[j] + E.TICK - 1e-6)
                last = x


def test_random_walk_gives_the_theory():
    """理屈：癖の無い値動きでは、成行は費用前が約0。指値は 1呼値（5円）不利な所で約定したのと同じ＝費用前が約 −5円・
    利確に届く割合＝(損切り−5)÷(利確＋損切り)。作り物の1分の中の刻みは細かくする（刻みが粗いと、約定した瞬間の値が −5円より
    さらに下へ飛び越す分が足されて理屈より悪く見える＝本物の値は5円刻みなのでその飛び越しは無い）"""
    days = T.weekdays(dt.date(2021, 1, 4), 120)
    B = T.fake_bars(days, seed=21, sigma=3.0, sub=40)
    use = list(range(len(days)))
    for tp, sl in ((100.0, 50.0), (50.0, 150.0)):
        sim = E.simulate_combo(B, use, tp, sl, n_seeds=2, keep=False)
        for a in ("Q1", "Q2", "B", "Q3", "Q4", "Q5"):
            x = sim["arms"][a]
            n = float(np.sum(x["n"]))
            gross = E.per_trade(x["pnl"], x["n"], 0.0)
            lim = E.arm_rule(a)[1] == "lim"
            th = (sl - E.TICK) / (tp + sl) if lim else sl / (tp + sl)
            se = (tp + sl) * (th * (1 - th)) ** 0.5 / n ** 0.5
            want = -E.TICK if lim else 0.0
            assert n > 1000, (tp, sl, a)
            assert abs(gross - want) < 4 * se + 2.0, (tp, sl, a, gross, se)
            assert abs(E.shares(x)["tp_of_decided"] - th) < 0.05, (tp, sl, a)


def test_intervals_share_one_resampling():
    rng = np.random.default_rng(3)
    pnl = rng.normal(2.0, 30.0, 200)
    n = np.full(200, 10.0)
    (lo1, hi1), (lo2, hi2) = E.intervals([(pnl, n, 0.0), (pnl, n, 6.0)], 200, alpha=0.05, n_boot=4000)
    assert lo1 < 0.2 < hi1 and abs((lo1 - lo2) - 6.0) < 1e-9 and abs((hi1 - hi2) - 6.0) < 1e-9
    assert E.intervals([(pnl[:3], n[:3], 0.0)], 3) == [(None, None)]


def test_check_then_run_once_and_outputs():
    days = T.weekdays(dt.date(2021, 1, 4), 40)
    B = T.fake_bars(days, seed=11, sigma=6.0)
    saved = (E.WIDTHS, E.COMBOS, E.N_BOOT)
    E.WIDTHS = (50.0, 100.0)
    E.COMBOS = tuple((tp, sl) for tp in E.WIDTHS for sl in E.WIDTHS)
    E.N_BOOT = 300
    try:
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
                f.write(f"## NR3（2026-12-07 登録）\n道具の指紋 `{E.code_sha()[:12]}`\n")
            oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
            kw = dict(root=tmp, out_json=oj, out_md=om, n_seeds=2, log=lambda s: None)
            try:
                E.evaluate("run", B, days, **kw)
                raise AssertionError("check より先に数えた")
            except SystemExit:
                pass
            d = E.evaluate("check", B, days, **kw)
            assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d
            assert set(d["check"]["combos"]) == {"T50S50", "T50S100", "T100S50", "T100S100"}
            for cc in d["check"]["combos"].values():
                assert all(cc[a]["one_at_a_time"] and cc[a]["trades"] > 0 for a in E.DET)
            text = open(om, encoding="utf-8").read()
            assert "費用後" not in text.split("## 件数")[1].split("（check")[0]          # check は損益を出さない
            d = E.evaluate("run", B, days, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
            assert d["stage"] == "done", d.get("note")
            assert set(d["verdicts"]) == set(E.QS) and d["unit"] == "R" and d["kind"] == "backtest"
            assert all(v["status"] in ("stop", "plus") for v in d["verdicts"].values())
            assert all(len(d["result"]["questions"][q]) == 4 for q in E.QS)
            aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
            assert aud["NR3"]["passed"] and aud["NR3"]["n_rows"] > 100
            md = open(om, encoding="utf-8").read()
            assert "入る理由は効いたか" in md and "投資助言ではありません" in md and "直近30分の向き・指値" in md
            assert f"点検の指紋 `{d['audit_fingerprint']}`" in md
            json.loads(open(oj, encoding="utf-8").read())
            try:
                E.evaluate("run", B, days, **kw)
                raise AssertionError("2回数えた")
            except SystemExit:
                pass
    finally:
        E.WIDTHS, E.COMBOS, E.N_BOOT = saved


def test_audit_rows_keep_each_arm_and_width_apart():
    days = T.weekdays(dt.date(2021, 1, 4), 3)
    B = T.fake_bars(days, seed=3, sigma=6.0)
    use = list(range(len(days)))
    rows = []
    for tp, sl in ((50.0, 50.0), (100.0, 50.0)):
        sim = E.simulate_combo(B, use, tp, sl, n_seeds=1)
        rows += E.audit_rows(B, use, tp, sl, sim["trades"])
    assert {r["symbol"] for r in rows} == {f"JPN225-{a}-{w}" for a in E.DET for w in ("T50S50", "T100S50")}
    assert {r["cost"] > 0 for r in rows} == {True}
    import result_audit as RA
    fs = RA.audit(rows, RA.Context(kind="trade", one_at_a_time=False, missing_ratio=0.0))
    assert not [f for f in fs if f.check in ("A1", "A2", "A8")]


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-edge-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "nikkei_edge_lab.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_edge_lab.py" in wf and "verified_list.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf
    assert "year: [2021, 2022, 2023, 2024, 2025, 2026]" in wf
    import check_site_consistency as C
    assert {"nikkei-edge-lab.json", "nikkei-edge-lab.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-edge-lab.json" and s[2] == "NR3" for s in V.SOURCES)
    assert "nikkei-edge-lab.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
