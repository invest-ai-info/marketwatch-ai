# -*- coding: utf-8 -*-
"""毎日の新しい方法（method_lab.py・research_rotation.py・method_lab_verify.py）のテスト。2026-11-17 新設。
作り物の値動きと作り物の記録だけを使う（本物の成績は見ない）。

実行:  python tests/test_method_lab.py     （pytest 不要。pytest でも動く）
"""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import method_lab as M  # noqa: E402
import method_lab_verify as V  # noqa: E402
import research_rotation as RR  # noqa: E402


def bars_from(rows, sym="TEST"):
    d = [f"2020-01-{i + 1:02d}" for i in range(len(rows))]
    o, h, l, c = zip(*rows)
    b = M.Bars(sym, d, o, h, l, c)
    b._cache["atr", 14] = np.full(len(rows), 1.0)      # ATR=1 → 損切り 1.5・利確 2.0
    return b


# ── 決まりが事前登録と同じか ──
def test_constants_match_the_registration():
    assert (M.EXPLORE_END, M.CONFIRM_START, M.MIN_N_EXPLORE, M.MIN_N_CONFIRM, M.P_MAX, M.MIN_PER_YEAR) == \
        ("2017-12-31", "2018-01-01", 100, 50, 0.05, 40)
    assert (M.PLACEBO_DRAWS, M.SL_MULT, M.K_DEFAULT, M.K_IDEAS, M.K_MUT, M.RULES_VERSION) == (2000, 1.5, 200, 2, 40, 2)
    assert (M.FDR_Q, M.ERA_MIN_N, M.HALF_MIN_N, M.INSTR_MIN_N, M.NEIGHBOR_MIN_N, M.OTHER_MIN_N, M.OVERLAP_MAX) == \
        (0.05, 20, 20, 10, 50, 30, 0.70)
    assert abs(M.NEIGHBOR_SHARE - 2 / 3) < 1e-12 and M.PARENT_FAMILIES == 8
    assert [e[1] for e in M.ERAS] == ["2007-12-31", "2012-12-31", "2017-12-31"]
    assert (RR.CULL_MIN_N, RR.POOL_FLOOR, RR.MIN_N) == (30, 20, 80)
    text = open(os.path.join(ROOT, "PILLAR_PREREG.md"), encoding="utf-8").read()
    assert "## 毎日の新しい方法と入れ替え（2026-11-17" in text
    assert "## 毎日の新しい方法と入れ替え・第2版（2026-11-17 夜" in text and "系統" in text


# ── 入って出るまで ──
def test_long_take_profit():
    b = bars_from([(10, 10, 10, 10), (10, 10.5, 9.9, 10.2), (10.2, 12.1, 10.1, 12.0)] + [(12, 12, 12, 12)] * 3)
    R, held = b.outcome(1, "atr_tp")
    assert abs(R[0] - 2.0 / 1.5) < 1e-9 and held[0] == 2       # 入った値10・利確12・1R=1.5


def test_same_bar_both_counts_as_stop():
    b = bars_from([(10, 10, 10, 10), (10, 12.5, 8.0, 10.0)] + [(10, 10, 10, 10)] * 3)
    R, held = b.outcome(1, "atr_tp")
    assert abs(R[0] + 1.0) < 1e-9 and held[0] == 1


def test_gap_through_stop_exits_at_open():
    b = bars_from([(10, 10, 10, 10), (10, 10.2, 9.8, 10.0), (7.0, 7.5, 6.5, 7.2)] + [(7, 7, 7, 7)] * 3)
    R, _h = b.outcome(1, "atr_tp")
    assert abs(R[0] - (7.0 - 10) / 1.5) < 1e-9                 # 損切り 8.5 ではなく始値 7.0


def test_short_and_time_exit():
    b = bars_from([(10, 10, 10, 10), (10, 10.3, 9.7, 9.8), (9.8, 10.0, 9.5, 9.6), (9.6, 9.9, 9.4, 9.5)] + [(9.5,) * 4] * 2)
    R, held = b.outcome(-1, "hold_3")
    assert abs(R[0] - (10 - 9.5) / 1.5) < 1e-9 and held[0] == 3


def test_unfinished_trade_is_nan():
    b = bars_from([(10, 10, 10, 10), (10, 10.2, 9.9, 10.1)])
    R, held = b.outcome(1, "hold_5")
    assert np.isnan(R[0]) and held[0] == 0


def test_cost_is_subtracted_for_fx():
    b = bars_from([(150, 150, 150, 150), (150, 150.2, 149.9, 150.0)] + [(150,) * 4] * 2, sym="USDJPY=X")
    R, _h = b.outcome(1, "hold_1")
    assert abs(R[0] - (-(0.008 * 1.5) / 1.5)) < 1e-9


# ── 方法の形 ──
def test_spec_id_ignores_condition_order():
    a = {"direction": "long", "universe": "index", "conds": [["rsi_lt", 2, 10], ["above_ma", 200]], "exit": "hold_5"}
    b = {"direction": "long", "universe": "index", "conds": [["above_ma", 200], ["rsi_lt", 2, 10]], "exit": "hold_5"}
    assert M.spec_id(a) == M.spec_id(b) and M.spec_valid(a)
    assert not M.spec_valid({**a, "conds": [["rsi_lt", 2, 11]]})            # 引数は決まった候補だけ
    assert not M.spec_valid({**a, "exit": "hold_2"})
    assert "「RSI（2日）が10より下」" in M.spec_name(a) and M.spec_name(a).endswith("のときに買う")


def test_ideas_are_valid_and_unique():
    ideas = M.load_ideas()
    assert len(ideas) >= 30
    assert all(M.spec_valid(i["spec"]) and i.get("why") for i in ideas)
    assert len({M.spec_id(i["spec"]) for i in ideas}) == len(ideas)


def test_batch_is_deterministic_and_skips_tested():
    a = M.make_batch("2026-11-18", [], [], 48)
    b = M.make_batch("2026-11-18", [], [], 48)
    assert [M.spec_id(s) for _x, s, _w in a] == [M.spec_id(s) for _x, s, _w in b]
    assert len(a) == 48 and len({M.spec_id(s) for _x, s, _w in a}) == 48
    assert a[0][0] == "idea" and a[1][0] == "idea"
    tested = [M.spec_id(s) for _x, s, _w in a]
    c = M.make_batch("2026-11-18", tested, [], 48)
    assert not set(tested) & {M.spec_id(s) for _x, s, _w in c}
    parent = {"id": "p", "spec": M.load_ideas()[0]["spec"]}
    d = M.make_batch("2026-11-19", [], [parent], 48)
    assert sum(1 for x in d if x[0] == "mutation") == M.K_MUT


def test_non_overlap_and_since():
    rows = [(10 + 0.01 * i, 10.3 + 0.01 * i, 9.7 + 0.01 * i, 10 + 0.01 * i) for i in range(400)]
    b = M.Bars("ES=F", [f"2020-{1 + i // 28:02d}-{1 + i % 28:02d}" if i < 336 else f"2021-{1 + (i - 336) // 28:02d}-{1 + (i - 336) % 28:02d}"
                        for i in range(400)], *zip(*rows))
    spec = {"direction": "long", "universe": "index", "conds": [["above_ma", 50]], "exit": "hold_5"}
    trs = M.trades_of(spec, {"ES=F": b})
    ts = [t for _d, _s, t, _r in trs]
    assert ts and all(y - x >= 5 for x, y in zip(ts, ts[1:]))            # 持っている間は入らない
    later = M.trades_of(spec, {"ES=F": b}, since="2021-01-01")
    assert later and all(d >= "2021-01-01" for d, *_x in later)


def test_stats_bh_overlap_and_neighbors():
    trs = [(f"2020-01-{i % 28 + 1:02d}", "X", i, r) for i, r in enumerate([1.0, -1.0, 0.5] * 20)]
    st = M.stats_of(trs)
    assert st["n"] == 60 and abs(st["mean"] - 1 / 6) < 1e-3 and st["lo"] < st["mean"] < st["hi"]
    # ベンジャミニ・ホッホベルグ（m=4・q=0.05）：0.001≤0.0125・0.02≤0.025 → 2つ通る。None は通さない
    assert M.bh_pass([0.001, 0.02, 0.5, None]) == {0, 1}
    assert M.bh_pass([0.03, 0.04]) == {0, 1} and M.bh_pass([0.03, 0.9]) == set()
    a = [("2020-01-01", "A", 0, 1.0), ("2020-01-02", "A", 1, 1.0), ("2020-01-03", "B", 2, 1.0)]
    b = [("2020-01-01", "A", 0, 0.0), ("2020-01-03", "B", 2, 0.0)]
    assert abs(M.overlap(a, b) - 2 / 3) < 1e-9 and M.overlap([], b) == 0.0
    spec = {"direction": "long", "universe": "index", "conds": [["rsi_lt", 2, 10], ["above_ma", 200]], "exit": "hold_5"}
    nbs = {json.dumps(n["conds"], sort_keys=True) for n in M.neighbors(spec)}
    assert json.dumps([["above_ma", 100], ["rsi_lt", 2, 10]], sort_keys=True) in nbs        # 200 の隣＝100（上は無い）
    assert json.dumps([["above_ma", 200], ["rsi_lt", 3, 10]], sort_keys=True) in nbs
    assert json.dumps([["above_ma", 200], ["rsi_lt", 2, 5]], sort_keys=True) in nbs
    assert len(nbs) == 4                                                                    # 2→3・10→5・10→15・200→100
    assert M.family_of(spec) == "long:rsi_lt" and M.family_of({**spec, "conds": [["above_ma", 200]]}) == "long:above_ma"


def test_excess_is_mean_minus_random_entry_mean():
    rows = [(10.0, 10.5, 9.5, 10.0)] * 300
    b = M.Bars("ES=F", [f"{2000 + i // 250}-{1 + (i % 250) // 21:02d}-{1 + i % 21:02d}" for i in range(300)], *zip(*rows))
    b._cache["atr", 14] = np.full(300, 1.0)
    spec = {"direction": "long", "universe": "index", "conds": [["above_ma", 50]], "exit": "hold_1"}
    pm, n = b.pool_mean(1, "hold_1", "1900-01-01", "2099-12-31")
    from signal_lab_sweep import SPREAD_PCT
    assert n > 0 and abs(pm - (-SPREAD_PCT["ES=F"] * 10 * 1.5 / 1.5)) < 1e-9             # 動かない値段＝費用だけの損
    trs = [(b.dates[t], "ES=F", t, pm + 0.1) for t in range(260, 270)]
    assert abs(M.excess_exact(spec, {"ES=F": b}, trs, "1900-01-01", "2099-12-31") - 0.1) < 1e-9


def test_next_routine_date():
    import datetime as dt
    assert M.next_routine_date(dt.datetime(2026, 11, 17, 21, 0, tzinfo=M.JST)) == "2026-11-18"
    assert M.next_routine_date(dt.datetime(2026, 11, 18, 3, 0, tzinfo=M.JST)) == "2026-11-18"


# ── 入れ替え ──
def hyp(i, kind="edge", n=100, lo=-0.2, hi=0.1, **kw):
    return {"id": i, "kind": kind, "status": "tracking", "registered_at": "2026-07-01", "label": i,
            "filter": {"tf": "4h"}, "forward": {"n": n, "avgR": (lo + hi) / 2, "rci_lo": lo, "rci_hi": hi}, **kw}


def test_cull_by_mean_with_protections_and_gate_flip():
    tr = {"hypotheses": [hyp("a", lo=-0.3, hi=0.1),                                 # 平均 −0.10
                         hyp("b", lo=-0.9, hi=-0.5, n=20),                          # 回数が足りない
                         hyp("c", lo=-0.9, hi=-0.5, pair="d"), hyp("d", hi=0.3, pair="c"),   # 対は外さない
                         hyp("e", lo=-0.9, hi=-0.5, promote_strikes=1),             # 昇格の途中
                         hyp("g", kind="gate", lo=0.0, hi=0.4)]                     # gate: 平均 +0.20 → 物差し −0.20
                        + [hyp(f"z{i}", lo=0.1, hi=0.5) for i in range(20)]}
    reg = {"methods": []}
    pool, active = RR.cull_pool(tr, reg)
    assert active == 26 and [r["id"] for r in pool[:2]] == ["g", "a"]
    assert all(isinstance(r["yen_month"], int) for r in pool) and pool[0]["yen_month"] < pool[1]["yen_month"] < 0
    culls, _msg, _a = RR.cull_some(tr, reg, "2026-11-18", 1)
    g = next(h for h in tr["hypotheses"] if h["id"] == "g")
    assert [c["id"] for c in culls] == ["g"] and g["status"] == "retired" and g["retire_reason"] == "culled"
    assert culls[0].get("flip_id") == "g__flip"                                     # 避けるはずが勝っていた→逆向きで登録
    fl = next(h for h in tr["hypotheses"] if h["id"] == "g__flip")
    assert fl["kind"] == "edge" and fl["filter"]["fired_from"] == "2026-11-19" and fl["status"] == "tracking"


def test_method_score_pools_confirm_and_forward_and_today_is_safe():
    m = {"id": "m1", "name": "m", "status": "tracking", "registered_at": "2026-11-01",
         "past": {"confirm": {"n": 300, "mean": 0.10}}, "forward": {"n": 100, "avgR": -0.30}}
    sc, tot = RR.method_score(m)
    assert tot == 400 and abs(sc - (300 * 0.10 + 100 * -0.30) / 400) < 1e-12
    new = {**m, "id": "m2", "registered_at": "2026-11-18", "past": {"confirm": {"n": 60, "mean": 0.01}}, "forward": {"n": 0}}
    tr = {"hypotheses": [hyp(f"z{i}", lo=0.1, hi=0.5) for i in range(25)]}
    reg = {"methods": [m, new]}
    pool, _a = RR.cull_pool(tr, reg, "2026-11-18")
    assert pool[0]["id"] == "m1" and "m2" not in [r["id"] for r in pool]           # その日に登録したものは外さない


def test_cull_order_is_monthly_yen_not_mean():
    """🆕 2026-12-16 第3版：1回の平均が低くても回数が少なければ、1か月あたりの減りは小さい＝順番が変わる"""
    tr = {"hypotheses": [hyp("few", n=30, lo=-0.6, hi=0.0), hyp("many", n=110, lo=-0.4, hi=0.0)]
                        + [hyp(f"z{i}", lo=0.1, hi=0.5) for i in range(20)]}
    pool, _a = RR.cull_pool(tr, {"methods": []}, "2026-12-31")
    assert [r["id"] for r in pool[:2]] == ["many", "few"] and pool[0]["score"] > pool[1]["score"]
    box = RR.cull_box({"cull_ids": ["x"]}, {"culls": [{"id": "x", "date": "d", "name": "x", "n": 30, "avgR": -0.2, "yen_month": -5000}]}, "d")
    assert "1か月あたりの成績がいちばん悪い順" in box and "円" not in box             # 円の数字は試算の箱の中だけ
    old = RR.cull_box({"cull_ids": ["x"]}, {"culls": [{"id": "x", "date": "d", "name": "x", "n": 30, "avgR": -0.2}]}, "d")
    assert "1回あたりの損益の平均が低い順" in old                                      # 前の決まりで外した日の文は変わらない


def test_cull_as_many_as_registered_until_floor():
    tr = {"hypotheses": [hyp(f"x{i}", lo=-0.1 * i - 0.1, hi=0.0) for i in range(23)]}
    culls, msg, active = RR.cull_some(tr, {"methods": []}, "2026-11-18", 5)
    assert active == 23 and len(culls) == 3 and "止めた" in msg                       # 23本→20本で止まる
    assert [c["id"] for c in culls] == ["x22", "x21", "x20"]                          # 平均が低い順


def test_cull_floor():
    tr = {"hypotheses": [hyp(f"x{i}") for i in range(20)]}
    culls, msg, _a = RR.cull_some(tr, {"methods": []}, "2026-11-18", 1)
    assert culls == [] and "20" in msg


def test_method_promotion_needs_two_checkpoints_and_placebo():
    reg = {"methods": [{"id": "m1", "name": "m", "status": "tracking", "registered_at": "2026-01-01", "kind": "edge"}]}
    lab = {"forward": {"m1": {"n": 80, "mean": 0.3, "lo": 0.1, "hi": 0.5, "excess": 0.1}}}
    RR.judge_methods(reg, lab, "2026-06-01")
    assert reg["methods"][0]["status"] == "tracking" and reg["methods"][0]["promote_strikes"] == 1
    lab["forward"]["m1"].update(n=160, excess=-0.01)
    RR.judge_methods(reg, lab, "2026-08-01")
    assert reg["methods"][0]["promote_strikes"] == 0                         # 偽薬に負けた→やり直し
    lab["forward"]["m1"].update(n=240, excess=0.05)
    RR.judge_methods(reg, lab, "2026-10-01")
    lab["forward"]["m1"].update(n=320)
    ev = RR.judge_methods(reg, lab, "2026-12-01")
    assert reg["methods"][0]["status"] == "promoted" and ev[0][0] == "promoted"


def test_method_rejected_at_checkpoint():
    reg = {"methods": [{"id": "m1", "name": "m", "status": "tracking", "registered_at": "2026-01-01", "kind": "edge"}]}
    RR.judge_methods(reg, {"forward": {"m1": {"n": 85, "mean": -0.3, "lo": -0.5, "hi": -0.1, "excess": -0.2}}}, "2026-05-01")
    assert reg["methods"][0]["status"] == "rejected"


def test_register_all_passed_and_none_on_near_miss():
    near = {"id": "ml-0", "name": "n", "status": "near_miss", "spec": {"direction": "long"}}
    lab = {"batches": {"2026-11-18": {"chosen": near, "registered": []}}}
    reg = {"methods": []}
    ids, _msg = RR.register_today(reg, lab, "2026-11-18")
    assert ids == [] and not reg["methods"]
    regs = [{"id": f"ml-{i}", "name": f"n{i}", "status": "passed", "spec": {"direction": "long"},
             "explore": {"n": 200}, "confirm": {"n": 80, "mean": 0.1}} for i in (1, 2, 3)]
    lab["batches"]["2026-11-18"] = {"chosen": regs[0], "registered": regs}
    ids, msg = RR.register_today(reg, lab, "2026-11-18")
    assert ids == ["ml-1", "ml-2", "ml-3"] and "3件" in msg
    assert all(m["registered_at"] == "2026-11-18" and m["past"]["confirm"]["n"] == 80 for m in reg["methods"])


# ── 記事の数字の検査 ──
BATCH = {"counts": {"tried": 48, "pass_explore": 3, "pass_eras": 3, "pass_instruments": 3, "pass_neighbors": 2,
                    "pass_markets": 2, "pass_confirm": 1, "pass_cost": 1, "pass_frequency": 1, "pass_all": 1,
                    "duplicates": 0, "registered": 1, "by_source": {"idea": 2, "mutation": 10, "random": 36}},
         "chosen": {"status": "passed", "id": "ml-1", "by_year": {"2024": [66, 0.376]},
                    "explore": {"n": 723, "mean": 0.195, "lo": 0.0987, "hi": 0.2912, "win": 0.5533,
                                "placebo": {"mean": 0.0475, "p": 0.0005, "excess": 0.1475, "z": 4.402}},
                    "confirm": {"n": 450, "mean": 0.0787, "lo": -0.05, "hi": 0.21, "win": 0.5289, "per_year": 50.7,
                                "cost2_mean": 0.0686,
                                "placebo": {"mean": 0.0567, "p": 0.3058, "excess": 0.022, "z": 0.512, "p_norm": 0.304},
                                "halves": [{"from": "2018-01-01", "to": "2021-12-31", "n": 199, "mean": 0.01, "excess": -0.081},
                                           {"from": "2022-01-01", "to": "2026-11-17", "n": 251, "mean": 0.13, "excess": 0.0983}]},
                    "eras": [{"from": "1900-01-01", "to": "2007-12-31", "n": 287, "mean": 0.25, "excess": 0.1947},
                             {"from": "2008-01-01", "to": "2012-12-31", "n": 172, "mean": 0.15, "excess": 0.102},
                             {"from": "2013-01-01", "to": "2017-12-31", "n": 264, "mean": 0.16, "excess": 0.1084}],
                    "instruments": {"counted": 5, "positive": 5}, "neighbors": {"counted": 4, "positive": 4},
                    "others": {"n": 1850, "mean": 0.074, "excess": 0.0373, "markets": 8},
                    "gates": {"explore": True, "eras": True, "instruments": True, "neighbors": True, "markets": True,
                              "confirm": True, "cost": True, "frequency": True}, "name": "株価指数の5つで、「RSI（2日）が10より下」のときに買う"},
         "registered": []}
BATCH["registered"] = [BATCH["chosen"]]


def run_verify(html, claims):
    with tempfile.TemporaryDirectory() as d:
        lab, reg = os.path.join(d, "method-lab.json"), os.path.join(d, "method-lab-registry.json")
        json.dump({"batches": {"2026-11-18": BATCH}}, open(lab, "w", encoding="utf-8"))
        json.dump({"culls": [{"date": "2026-11-18", "id": "x", "n": 194, "avgR": -0.17, "lo": -0.358, "hi": 0.018,
                              "score": -0.17, "pool_size": 36}]}, open(reg, "w", encoding="utf-8"))
        hp, cp = os.path.join(d, "a.html"), os.path.join(d, "c.json")
        open(hp, "w", encoding="utf-8").write(html)
        json.dump(claims, open(cp, "w", encoding="utf-8"))
        V.LAB_PATH, V.REG_PATH = lab, reg
        old = sys.argv
        sys.argv = ["x", hp, cp]
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                V.main()
        except SystemExit as e:
            code = e.code
        finally:
            sys.argv = old
            V.LAB_PATH = os.path.join(ROOT, "method-lab.json")
            V.REG_PATH = os.path.join(ROOT, "method-lab-registry.json")
        return code, out.getvalue()


MARKS = "".join(f"<!-- MW:{m} --><div data-mw-method-snippet=\"x\"><p>{m} 999回 +9.99R</p></div><!-- /MW:{m} -->"
                for m in V.MARKERS)
CLAIMS = {"article_id": "153", "method_date": "2026-11-18", "claims": [
    {"what": "method", "period": "explore", "field": "n", "value": 723},
    {"what": "method", "period": "explore", "field": "mean", "value": 0.20},
    {"what": "method", "period": "confirm", "field": "excess", "value": 0.02},
    {"what": "batch", "field": "tried", "value": 48},
    {"what": "cull", "field": "avgR", "value": -0.17},
    {"what": "year", "year": "2024", "field": "mean", "value": 0.38},
    {"what": "half", "half": 0, "field": "excess", "value": -0.08},
    {"what": "others", "field": "n", "value": 1850}]}
GOOD = ("<html><body><p>今日は48通りを試しました。過去の探す期間では723回で1回あたり平均 損切り幅の0.20倍のもうけ、"
        "確かめる期間ではでたらめとの差 +0.02。2024年は損切り幅の0.38倍のもうけ。"
        "たくさん試すと偶然よく見えるものが混じるので、前向きで確かめるために登録しました。"
        "外した方法は1回あたり平均 損切り幅の0.17倍の損でした。2018〜2021年はでたらめとの差 −0.08。"
        "別の市場でも1850回で確かめました。</p>" + MARKS + "</body></html>")


def test_verify_green():
    code, out = run_verify(GOOD, CLAIMS)
    assert code == 0, out


def test_verify_catches_wrong_and_unbacked_numbers():
    bad = json.loads(json.dumps(CLAIMS))
    bad["claims"][1]["value"] = 0.25
    code, out = run_verify(GOOD, bad)
    assert code == 1 and "主張 0.25" in out
    code, out = run_verify(GOOD.replace("0.38倍", "0.45倍"), CLAIMS)
    assert code == 1 and "出どころの無い数字" in out
    code, out = run_verify(GOOD.replace("0.17倍の損", "0.17倍のもうけ"), CLAIMS)    # もうけと損の取り違え
    assert code == 1 and "出どころの無い数字" in out
    code, out = run_verify(GOOD.replace("+0.02。", "+0.03。"), CLAIMS)
    assert code == 1 and "出どころの無い数字" in out


def test_verify_wording_and_requirements():
    code, out = run_verify(GOOD.replace("試しました。", "試しました。この方法がおすすめです。"), CLAIMS)
    assert code == 1 and "推奨" in out
    code, out = run_verify(GOOD.replace("偶然", "たまたま"), CLAIMS)
    assert code == 1 and "偶然" in out
    no_tried = json.loads(json.dumps(CLAIMS))
    no_tried["claims"] = [c for c in no_tried["claims"] if c["what"] != "batch"]
    code, out = run_verify(GOOD.replace("48通り", "たくさん"), no_tried)
    assert code == 1 and "ためした数" in out
    code, out = run_verify(GOOD.replace("<!-- MW:CULL_BOX -->", ""), CLAIMS)
    assert code == 1 and "CULL_BOX" in out


def test_snippets_are_plain_japanese():
    """差し込む表と箱は routine が直せない＝やさしい日本語の検査（固定）をそのまま通る形で出す。"""
    import check_plain_japanese as P
    tracker = {"hypotheses": [hyp(f"z{i}", hi=0.5) for i in range(3)]}
    reg = {"methods": [{"id": "ml-1", "name": "株価指数の5つで、「RSI（2日）が10より下」のときに買う", "status": "tracking",
                        "registered_at": "2026-11-18", "forward": {"n": 0, "avgR": None}}],
           "culls": [{"date": "2026-11-18", "id": "x", "name": "逆張り買い全般（4時間足のみ）", "kind": "edge", "source": "signal",
                      "registered_at": "2026-09-27", "n": 182, "avgR": -0.179, "lo": -0.398, "hi": 0.039, "pool_size": 36}]}
    reg["culls"].append({"date": "2026-11-18", "id": "y", "name": "株価指数で「ADXが25以上」の順張り", "kind": "gate",
                         "source": "signal", "registered_at": "2026-09-26", "n": 187, "avgR": 0.139, "flip_id": "y__flip"})
    day = {"cull_ids": ["x", "y"]}
    html = ("<html><head><title>t</title></head><body><main><p>ATR（ふだんの1日の値動きの幅）とRSI（相対力指数：上げ下げの勢い）。</p>"
            + RR.result_table(BATCH["chosen"]) + RR.checks_table(BATCH["chosen"]) + RR.batch_box(BATCH)
            + RR.cull_box(day, reg, "2026-11-18") + RR.research_list(tracker, reg) + "</main></body></html>")
    found = P.check_html(html)
    assert not found, found[:5]
    assert all(ja and "×" not in ja for ja in M.EXIT_JA.values())


def test_fx_pips_only_for_fx_trades():
    """🆕 2026-12-14 記事の終わりの試算のピップス：為替の売買だけ、損益×損切り幅（ATRの1.5倍）÷1ピップス。表示用だけ。"""
    fx = bars_from([(100, 101, 99, 100)] * 5, sym="USDJPY=X")
    fx._cache["atr", 14] = np.full(5, 0.5)                 # 損切り幅 0.75円＝75ピップス
    eu = bars_from([(1.1, 1.2, 1.0, 1.1)] * 5, sym="EURUSD=X")
    eu._cache["atr", 14] = np.full(5, 0.002)               # 損切り幅 0.003＝30ピップス
    ix = bars_from([(100, 101, 99, 100)] * 5, sym="ES=F")
    bars = {"USDJPY=X": fx, "EURUSD=X": eu, "ES=F": ix}
    trs = [("2020-01-02", "USDJPY=X", 1, 1.0), ("2020-01-03", "EURUSD=X", 2, -1.0), ("2020-01-03", "ES=F", 2, 5.0)]
    out = M.fx_pips_of(bars, trs, "2018-01-01", "2026-01-01")
    assert out["n"] == 2 and out["mean"] == round((75 - 30) / 2, 1)
    assert M.fx_pips_of(bars, [trs[2]], "2018-01-01", "2026-01-01") is None


def test_estimate_box_numbers_and_wording():
    """記事の一番最後の試算：確かめる期間・最近・いちばん悪かった年の3行、100万円で1回1%、デモ口座と自己責任の断り。
    1か月平均＝取れるだけ長い期間の合計÷月の数（2026-12-14 オーナー「2年だったら24で割って」）。"""
    import check_plain_japanese as P
    ch = dict(BATCH["chosen"], universe_ja="株価指数の5つ", spec={"universe": "index"},
              by_year={"2017": [10, -2.0], "2018": [40, 0.1], "2025": [30, -0.2], "2026": [5, -3.0]})
    ch["confirm"] = dict(ch["confirm"], to="2026-11-17")
    rows = RR.estimate_rows(ch)
    assert [r["label"].split("（")[0] for r in rows] == ["2018年からの全部", "最近", "いちばん悪かった年"]
    mo = (dt.date(2026, 11, 17) - dt.date(2018, 1, 1)).days / 30.4375
    assert abs(rows[0]["months"] - mo) < 1e-9 and abs(rows[0]["total"] - 0.0787 * 450) < 1e-9
    assert abs(rows[0]["mr"] - 0.0787 * 450 / mo) < 1e-9          # 1か月平均＝期間の合計÷月の数
    assert "2025年" in rows[2]["label"] and abs(rows[2]["mr"] - 30 * -0.2 / 12) < 1e-9   # 2017年（探す期間）と2026年（途中）は見ない
    box = RR.estimate_box(ch)
    assert "+3,300円" in box and "−5,000円" in box and "約135.4万円" in box and "12か月で<br>" in box
    assert ("2018年1月1日から2026年11月17日まで（約106.5か月・450回）の記録を当てはめると、合計+35.4万円"
            "（100万円が約135.4万円になった計算）で、約106.5か月で割った1か月平均は+3,300円でした。") in box   # 答えを先に1文で
    assert "1か月平均は、その期間の損益の合計を月の数で割った数です" in box and "2018年より前の記録は、方法を探すのに使った" in box
    assert box.index("estimate-sum") < box.index("<table")
    assert "デモ口座" in box and "投資は自己責任です" in box and "将来の成果を約束するものではありません" in box
    assert "すすめるものでもありません" in box and "この方法にかぎらず" in box and "なった計算" in box
    # 2026-12-14 コンプラ確認済みの定型：利益を約束する言葉・すすめる言葉・「予想」を入れない（箱は本文の言い方の検査から外れるため、ここで止める）
    import re as _re
    assert not _re.search(r"稼げ|儲か|保証(?!するもの)|おすすめ|お勧め|推奨|予想|確実|勝てる", box), box
    assert "全部通った方法でも" not in box                          # いちばん悪い年が損の日は出さない
    assert "ピップスでは数えられません" in box and "8つの確かめを全部通った" in box
    near = dict(ch, status="near_miss", gates={"confirm": True, "frequency": False})
    assert "「回数」で落ちたため" in RR.estimate_box(near)
    fx = dict(ch, spec={"universe": "jpy_fx"}, confirm=dict(ch["confirm"], fx_pips={"n": 120, "mean": 12.3, "per_year": 13.4}))
    assert "1か月平均で約+14ピップス" in RR.estimate_box(fx) and "費用を引いたあと" in RR.estimate_box(fx)
    good = dict(ch, by_year={"2018": [40, 0.1], "2025": [30, 0.05]})
    assert "全部通った方法でも" in RR.estimate_box(good)           # 3行ともプラスの日も、損の例が消えないように一言
    html = "<html><head><title>t</title></head><body><main>" + RR.estimate_box(ch) + RR.estimate_box(fx) + "</main></body></html>"
    assert P.check_html(html) == []
    # 本文の数字の検査（固定の method_lab_verify）は差し込んだ箱を外して読む＝箱の数字は claim が要らない
    text, _svg = V.body_text("<main>" + RR.estimate_box(ch) + "<p>おわり</p></main>")
    assert "円" not in text and "%" not in text and "おわり" in text


def test_estimate_caps_trades_at_20_a_month():
    """合図が1か月に20回より多い方法は、20回だけ売買したとして計算する（全部の合図で売買するのは現実的でない）。"""
    ch = dict(BATCH["chosen"], universe_ja="監視している18銘柄", spec={"universe": "all"}, by_year={})
    ch["confirm"] = dict(ch["confirm"], per_year=600, mean=0.1, halves=[], to="2026-11-17",
                         fx_pips={"n": 300, "mean": 5.0, "per_year": 360})
    ch["confirm"]["n"] = round(600 * (dt.date(2026, 11, 17) - dt.date(2018, 1, 1)).days / 365.25)
    rows = RR.estimate_rows(ch)
    assert abs(rows[0]["per_m"] - 50) < 0.01 and abs(rows[0]["mr"] - 0.1 * 20) < 1e-9
    box = RR.estimate_box(ch)
    assert "+20,000円" in box and "売買は20回まで" in box and "20回（営業日に1回くらい）だけ売買した" in box
    assert "1か月平均で約+100ピップス" in box                       # 5.0 ピップス × 20回（30回は出ても20回まで）
    assert "営業日に1回くらい" not in RR.estimate_box(BATCH["chosen"] | {"spec": {"universe": "index"}, "universe_ja": "株価指数"})


def test_estimate_section_goes_last_once():
    """目印が無い下書きには、関連記事の前に節ごと1回だけ置く（何度動かしても増えない）。"""
    d = "<main><section><h2>9. 読むときの注意</h2></section>\n<!-- 関連記事カード -->\n<section>関連する解説記事</section></main>"
    once = RR._insert_estimate_section(d)
    assert once.index("MW:MONEY_ESTIMATE") < once.index("関連記事カード") and once.index("9. 読む") < once.index("MW:MONEY")
    assert RR._insert_estimate_section(once) == once and once.count("<h2>おわりに") == 1
    assert "MW:MONEY_ESTIMATE" in RR._insert_estimate_section("<main><p>x</p></main>")


def test_charts_pass_the_fixed_svg_checks():
    """道具が作る2枚の図（残った数の横棒・年ごとの縦棒）は、研究日誌の固定の図の検査とやさしい日本語の検査を必ず通る。"""
    import check_plain_japanese as P
    import signal_lab_verify as SV
    import svg_layout_check as SL
    counts = {"tried": 200, "pass_explore": 17, "pass_eras": 17, "pass_instruments": 16, "pass_neighbors": 12,
              "pass_markets": 9, "pass_confirm": 1, "pass_cost": 1, "pass_frequency": 0}
    years = [{str(y): [40, ((y * 37) % 17 - 8) / 10] for y in range(1996, 2027)},          # 長い・目盛りの外に出る年あり
             {str(y): [30, (-1) ** y * 0.12] for y in range(2015, 2027)},                  # 短い（毎年書く）
             {"2017": [5, 0.2], "2018": [5, -0.9], "2019": [5, 1.4]}]                      # 2017年の直後で切れる
    html = "<html><head><title>t</title></head><body><main><p>ATR（ふだんの値動きの幅）</p>"
    html += RR._chart(RR.funnel_svg(counts), "図")
    html += RR._chart(RR.funnel_svg({**counts, "tried": 0}), "図")
    for y in years:
        html += RR._chart(RR.years_svg(y), "図")
    html += "</main></body></html>"
    assert html.count("<svg") == 5
    for fn in (SV.svg_bounds_check, SV.text_overlap_check, SV.text_occlusion_check, SV.svg_scale_check):
        assert fn(html) == [], (fn.__name__, fn(html)[:3])
    assert P.check_html(html) == []
    found = SL.layout_check(html)
    assert not found, found[:3]
    assert ">2019<" in RR.years_svg(years[2]) and ">2000<" in RR.years_svg(years[0]) and ">2001<" not in RR.years_svg(years[0])
    gap = {"1999": [5, 0.1], "2000": [5, -0.2], "2003": [5, 0.3], "2004": [5, 0.2], "2005": [5, 0.1]}   # 2001・2002 は売買なし
    svg = RR.years_svg(gap)
    assert svg.count("<rect") == 1 + 5                                                       # 背景＋売買のあった5年だけ
    import re as _re
    x2000 = float(_re.search(r'x="([\d.]+)"[^>]*>2000<', svg).group(1))
    x2005 = float(_re.search(r'x="([\d.]+)"[^>]*>2005<', svg).group(1))
    x1999 = float(_re.search(r'x="([\d.]+)"[^>]*>1999<', svg).group(1))
    assert abs((x2005 - x2000) - 5 * (x2000 - x1999)) < 0.2                                # 年の間隔は一定（空いた年も数える）


if __name__ == "__main__":
    fails = 0
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        try:
            fn()
            print(f"  ✅ {name}")
        except Exception as e:  # noqa: BLE001
            fails += 1
            print(f"  ❌ {name}: {type(e).__name__}: {e}")
    print(f"--- {len(tests) - fails}/{len(tests)} 合格 ---")
    sys.exit(1 if fails else 0)
