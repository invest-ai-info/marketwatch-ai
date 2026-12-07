# -*- coding: utf-8 -*-
"""NR1 日経225にでたらめに入る（nikkei_random_lab.py・PILLAR_PREREG.md「NR1」）のテスト。2026-12-07 新設。

値動きはすべて作り物＝ネットにつながない。確かめること＝①事前登録と定数・道具の指紋の一致 ②1回の取引（利確・損切り・
同じ足で両方・窓・15時）③1日の流れ（すぐ入り直す・2回続けて損切りで30本休む・利確で数え直し）④Dukascopy の1分足の読み方
⑤足りない日の数え方 ⑥判定の言葉 ⑦check → run の順と1回だけ ⑧でたらめな値動きでは利確が約1/3・費用前が約0（理屈との一致）
⑨ワークフロー・SYNC 禁忌・検証済みリスト・研究ラボの一覧。

実行:  python tests/test_nikkei_random_lab.py     （pytest 不要。pytest でも動く）
"""
import datetime as dt
import json
import os
import struct
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402


def bars(rows):
    """[(始, 高, 安, 終)] → o, h, l, c の配列"""
    a = np.array(rows, dtype=float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3]


def flat(n, p=30000.0):
    return [(p, p, p, p)] * n


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR1 日経225にでたらめに入る" in text
    assert N.code_sha()[:12] in text, "登録の文に道具の指紋が無い"
    assert (N.TP, N.SL, N.PAUSE_AFTER, N.PAUSE_MIN, N.COST) == (100.0, 50.0, 2, 30, 6.0)
    assert (N.N_MIN, N.MIN_LIVE, N.MAX_MISSING, N.N_SEEDS, N.SEED, N.N_BOOT, N.N_Q) == (360, 300, 0.02, 200, 20261207, 10000, 3)
    assert (N.FIRST, N.LAST, N.SYM, N.DIV) == (dt.date(2021, 1, 4), dt.date(2026, 11, 30), "JPNIDXJPY", 1000.0)
    assert N.COST_READ == (0.0, 6.0, 11.0) and abs(N.ALPHA - 0.05 / 3) < 1e-12
    for w in ("利確100円", "損切り50円", "30分", "6円", "200通り", "20261207", "98.33", "9:00〜14:59"):
        assert w in text, w


def test_trade_long_take_profit_and_stop():
    o, h, lo, c = bars([(30000, 30020, 29990, 30010), (30010, 30101, 30000, 30090), *flat(3, 30090)])
    assert N.trade(o, h, lo, c, 0, 1) == (1, 100.0, N.TP_K, False)
    o, h, lo, c = bars([(30000, 30020, 29990, 30010), (30010, 30015, 29950, 29960), *flat(3, 29960)])
    j, p, k, amb = N.trade(o, h, lo, c, 0, 1)
    assert (j, p, k, amb) == (1, -50.0, N.SL_K, False)


def test_trade_short_is_the_mirror():
    o, h, lo, c = bars([(30000, 30010, 29960, 29970), (29970, 29980, 29899, 29910), *flat(2, 29910)])
    assert N.trade(o, h, lo, c, 0, -1) == (1, 100.0, N.TP_K, False)
    o, h, lo, c = bars([(30000, 30050, 29990, 30040), *flat(2, 30040)])
    assert N.trade(o, h, lo, c, 0, -1) == (0, -50.0, N.SL_K, False)


def test_same_bar_both_is_the_stop_and_flagged():
    o, h, lo, c = bars([(30000, 30010, 29995, 30005), (30005, 30120, 29940, 30000), *flat(2, 30000)])
    assert N.trade(o, h, lo, c, 0, 1) == (1, -50.0, N.SL_K, True)
    tab = N.day_table(o, h, lo, c, np.ones(len(o)))
    r_bad, _ = N.run_day(tab, [1] * 10, pause=True, opt=False)
    r_good, _ = N.run_day(tab, [1] * 10, pause=True, opt=True)
    assert r_bad["amb"] == 1 and r_good["amb"] == 1
    assert r_good["pnl"] - r_bad["pnl"] == 150.0          # 良いほうに読むと −50 → +100


def test_gap_through_the_stop_fills_at_the_open():
    o, h, lo, c = bars([(30000, 30010, 29990, 30000), (29930, 29940, 29920, 29925), *flat(2, 29925)])
    assert N.trade(o, h, lo, c, 0, 1) == (1, -70.0, N.SL_K, False)
    o, h, lo, c = bars([(30000, 30010, 29990, 30000), (30130, 30140, 29930, 29935), *flat(2, 29935)])
    assert N.trade(o, h, lo, c, 0, 1) == (1, 100.0, N.TP_K, False)   # 利確の外で始まった＝利確が先（値は利確の値）


def test_end_of_day_closes_at_the_last_close():
    o, h, lo, c = bars([(30000, 30030, 29980, 30010), (30010, 30040, 30000, 30025)])
    assert N.trade(o, h, lo, c, 0, 1) == (1, 25.0, N.END_K, False)


def test_run_day_reenters_at_once_and_pauses_after_two_stops():
    # 0本目で入り1本目で損切り → 2本目で入り3本目で損切り（2回続いた）→ 4本目から30本休む → 34本目で入る
    rows = [(30000, 30000, 30000, 30000), (30000, 30000, 29949, 29950),
            (29950, 29950, 29950, 29950), (29950, 29950, 29899, 29900)] + flat(30, 29900) + flat(6, 29900)
    o, h, lo, c = bars(rows)
    tab = N.day_table(o, h, lo, c, np.ones(len(o)))
    r, tr = N.run_day(tab, [1] * 50, pause=True, keep=True)
    assert [t[0] for t in tr] == [0, 2, 34] and r["pauses"] == 1 and r["sl"] == 2 and r["end"] == 1
    r0, tr0 = N.run_day(tab, [1] * 50, pause=False, keep=True)
    assert [t[0] for t in tr0] == [0, 2, 4] and r0["pauses"] == 0


def test_take_profit_resets_the_count_of_stops():
    rows = [(30000, 30000, 30000, 30000), (30000, 30000, 29949, 29950),       # 損切り
            (29950, 30051, 29950, 30050),                                    # 利確（続いた数は0に）
            (30050, 30050, 29999, 30000),                                    # 損切り（1回目）
            (30000, 30000, 30000, 30000)] + flat(5, 30000)
    o, h, lo, c = bars(rows)
    r, tr = N.run_day(N.day_table(o, h, lo, c, np.ones(len(o))), [1] * 20, pause=True, keep=True)
    assert [t[0] for t in tr] == [0, 2, 3, 4] and r["pauses"] == 0 and (r["tp"], r["sl"], r["end"]) == (1, 2, 1)


def test_pause_that_would_start_after_the_close_is_not_counted():
    rows = [(30000, 30000, 30000, 30000), (30000, 30000, 29949, 29950), (29950, 29950, 29899, 29900)]
    o, h, lo, c = bars(rows)
    r, tr = N.run_day(N.day_table(o, h, lo, c, np.ones(len(o))), [1] * 5, pause=True, keep=True)
    assert [t[0] for t in tr] == [0, 2] and r["pauses"] == 0 and r["end"] == 0


def test_entry_waits_for_a_bar_that_moved():
    # 追記②：9:00〜9:02 は値が止まっている（取引量0・高値＝安値＝前の値）→ 9:03 に 220円下で動き出す。
    # 止まった値では入らない＝9:03 の始値で入る（止まった値で入ると −220円の窓の損切りになる＝2024-10-10 の形）
    rows = [(39700, 39700, 39700, 39700)] * 3 + [(39480, 39500, 39470, 39490), (39490, 39495, 39429, 39430)] + flat(3, 39430)
    o, h, lo, c = bars(rows)
    v = np.array([0, 0, 0, 1, 1] + [0] * 3, dtype=float)
    assert N.next_live(h, lo, v) == [3, 3, 3, 3, 4, 8, 8, 8]
    r, tr = N.run_day(N.day_table(o, h, lo, c, v), [1] * 10, pause=True, keep=True)
    assert tr[0][0] == 3 and tr[0][3] == -50.0 and tr[0][4] == N.SL_K     # 9:03 で入り 9:04 で損切り（−50円）
    assert len(tr) == 1 and r["n"] == 1 and r["end"] == 0                  # その後は動いた足が無い＝入らない
    r1, tr1 = N.run_day(N.day_table(o, h, lo, c, np.ones(len(o))), [1] * 10, pause=True, keep=True)
    assert tr1[0][0] == 0 and tr1[0][3] == -220.0                          # 止まった値で入った場合（直す前の形）


def pack(recs):
    return b"".join(struct.pack(">IIIIIf", *r) for r in recs)


def test_day_grid_reads_dukascopy_minutes_and_fills_gaps():
    recs = [(60, 30000_000, 30005_000, 29990_000, 30010_000, 3.0),       # 9:01（9:00 は無い＝最初の足の始値で埋める）
            (180, 30010_000, 30020_000, 30000_000, 30025_000, 2.0),      # 9:03（9:02 は無い＝9:01 の終値で埋める）
            (360 * 60, 1, 1, 1, 1, 1.0)]                                 # 15:00 以降は使わない
    o, h, lo, c, v = N.day_grid(pack(recs))
    assert len(o) == N.N_MIN
    assert (o[0], c[0], v[0]) == (30000.0, 30000.0, 0.0)
    assert (o[1], h[1], lo[1], c[1]) == (30000.0, 30010.0, 29990.0, 30005.0)
    assert (o[2], h[2], c[2], v[2]) == (30005.0, 30005.0, 30005.0, 0.0)
    assert (o[3], c[3]) == (30010.0, 30020.0) and c[-1] == 30020.0
    assert N.day_grid(b"") is None and N.day_grid(pack([(400 * 60, 1, 1, 1, 1, 1.0)])) is None


def fake_bars(dates, n_live=360, seed=1, sigma=3.0, sub=20, start=30000.0):
    """作り物のでたらめな値動き（1分を sub 個に刻んで始高安終を作る）"""
    rng = np.random.default_rng(seed)
    o, h, lo, c, v = [], [], [], [], []
    p = start
    for _ in dates:
        seg = np.round(p + rng.normal(0, sigma, N.N_MIN * sub).cumsum(), 3).reshape(N.N_MIN, sub)
        op = np.r_[p, seg[:-1, -1]]
        o.append(op)
        h.append(np.maximum(seg.max(axis=1), op))
        lo.append(np.minimum(seg.min(axis=1), op))
        c.append(seg[:, -1])
        vv = np.ones(N.N_MIN)
        vv[n_live:] = 0
        v.append(vv)
        p = c[-1][-1]
    return {"dates": np.array([N.ymd(d) for d in dates], dtype=np.int64), "o": np.array(o), "h": np.array(h),
            "l": np.array(lo), "c": np.array(c), "v": np.array(v)}


def weekdays(first, n):
    d, out = first, []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def test_select_days_counts_missing_days():
    days = weekdays(dt.date(2016, 1, 4), 10)
    B = fake_bars(days[:8])
    B["v"][2] = 0
    B["h"][2] = B["l"][2]                       # 3日目は値が動いていない
    use, info = N.select_days(B, days)
    assert len(use) == 7 and info["tse_days"] == 10 and info["missing_days"] == 3
    assert info["missing"] == {"値が無い": 2, "動いた足が足りない": 1} and abs(info["missing_ratio"] - 0.3) < 1e-12


def test_question_words():
    def arm(p, n):
        return {"pnl": np.array(p, float), "n": np.array(n, float)}
    q = N.trade_question(arm([500] * 30, [10] * 30))                         # 1回 +50点 − 6 ＞ 0
    assert q["summary"] == N.PLUS and abs(q["value"] - 44 / 50) < 1e-12
    assert N.trade_question(arm([0] * 30, [10] * 30))["summary"] == N.MINUS  # 費用の分だけマイナス
    assert N.trade_question(arm([500] * 60 + [-20] * 60, [10] * 120))["summary"] == N.SPLIT   # 前半 +44・後半 −8（点／回）
    assert N.trade_question(arm([60] * 3, [10] * 3))["summary"] == N.FEW     # 回数が足りない
    rng = np.random.default_rng(3)
    assert N.trade_question(arm(rng.normal(60, 400, 200), [10] * 200))["summary"] == N.ZERO
    L, L0 = arm([0] * 30, [10] * 30), arm([0] * 30, [12] * 30)
    q3 = N.pause_question(L, L0)
    assert q3["summary"] == N.NODIFF and q3["value"] == 0.0 and abs(q3["net_value"] - 12 * 6 / 50 + 10 * 6 / 50) < 1e-12


def test_random_walk_gives_one_third_and_zero_before_cost():
    """理屈：癖の無い値動きでは利確に届くのは 50÷150＝1/3・費用前の平均は0（同じ足で両方はほぼ起きない幅で作る）"""
    days = weekdays(dt.date(2016, 1, 4), 120)
    B = fake_bars(days, seed=7, sigma=5.0)          # 1分のばらつき 約22点＝1回の取引は平均10分ほど
    sim = N.simulate(B, list(range(len(days))), n_seeds=2, log=lambda s: None)
    for a in ("L", "L0", "S", "R"):
        x = N.arm_row(sim["arms"][a])
        assert x["n"] > 2000, a
        assert 0.30 < x["tp"] / (x["tp"] + x["sl"]) < 0.37, (a, x["tp"])
        assert abs(x["gross"]) < 0.08, (a, x["gross"])
        assert x["amb"] < 0.01
    assert N.arm_row(sim["arms"]["L"])["pauses_per_day"] > 0


def test_check_then_run_once_and_outputs():
    days = weekdays(dt.date(2016, 1, 4), 40)
    B = fake_bars(days, seed=11)
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NR1（2026-12-07 登録）\n道具の指紋 `{N.code_sha()[:12]}`\n")
        oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
        kw = dict(root=tmp, out_json=oj, out_md=om, n_seeds=3, log=lambda s: None)
        try:
            N.evaluate("run", B, days, **kw)
            raise AssertionError("check より先に数えた")
        except SystemExit:
            pass
        d = N.evaluate("check", B, days, **kw)
        assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d
        text = open(om, encoding="utf-8").read()
        assert "費用後" not in text.split("## 件数")[1].split("（check")[0]          # check は損益を出さない
        d = N.evaluate("run", B, days, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        assert d["stage"] == "done", d.get("note")
        assert set(d["verdicts"]) == {"Q1", "Q2"} and d["unit"] == "R" and d["kind"] == "backtest"
        assert all(v["status"] in ("stop", "plus") for v in d["verdicts"].values())
        assert os.path.exists(os.path.join(tmp, "recheck", "audits.json"))
        md = open(om, encoding="utf-8").read()
        assert "Q3 30分休みの効き目" in md and "投資助言ではありません" in md
        json.loads(open(oj, encoding="utf-8").read())
        try:
            N.evaluate("run", B, days, **kw)
            raise AssertionError("2回数えた")
        except SystemExit:
            pass


def test_wrong_price_scale_stops():
    days = weekdays(dt.date(2016, 1, 4), 5)
    B = fake_bars(days, start=30.0)
    assert N.price_problem(B) is not None
    assert N.price_problem(fake_bars(days)) is None


def test_prep_builds_bars_only_when_complete():
    days = N.utc_days(2021)[:3]
    good = pack([(m * 60, 30000_000, 30001_000, 29999_000, 30002_000, 1.0) for m in range(N.N_MIN)])
    import lzma
    calls = {"n": 0}

    def getter(d):
        calls["n"] += 1
        return "HTTP 503" if (d == days[1] and calls["n"] <= 3) else lzma.compress(good)

    with tempfile.TemporaryDirectory() as tmp:
        raw, out = os.path.join(tmp, "raw"), os.path.join(tmp, "bars")
        old = N.utc_days
        N.utc_days = lambda y: days
        try:
            N.prep(2021, raw, out, workers=1, log=lambda s: None, getter=getter)
            assert not os.path.exists(N.bars_path(out, 2021))                     # 1つ取れていない＝作らない
            N.prep(2021, raw, out, workers=1, log=lambda s: None, getter=getter)
            assert os.path.exists(N.bars_path(out, 2021))
            B = N.load_bars(out)
            assert list(B["dates"]) == [N.ymd(d) for d in days] and B["o"].shape == (3, N.N_MIN)
        finally:
            N.utc_days = old


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-random-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "nikkei_random_lab.py" in wf and "options: [check, run, diag]" in wf and "year: [2021, 2022, 2023, 2024, 2025, 2026]" in wf and "nikkei_random_diag.py" in wf
    assert "tests/test_nikkei_random_lab.py" in wf and "verified_list.py" in wf
    import check_site_consistency as C
    assert {"nikkei-random-lab.json", "nikkei-random-lab.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-random-lab.json" and s[2] == "NR1" for s in V.SOURCES)
    assert "nikkei-random-lab.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
