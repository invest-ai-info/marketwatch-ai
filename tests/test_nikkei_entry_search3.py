# -*- coding: utf-8 -*-
"""NR7（nikkei_entry_search3.py）のテスト。2026-12-10 新設。値動きも VIX も作り物。

確かめること＝①入口 84通り × 出口 6通り＝504通り・NR5 と同じ出口と決まり・NR5／NR6 の入口と名前が重ならない
②暦（五十日〔休みなら前の営業日・月をまたぐ・月末〕・決算発表が集まる時期・冬と夏の半年・並びの端は決めない）
③その日の材料（前の日の値幅・荒さの比・前場の値幅の中央値・VIX）は、その日より前の値だけで決まる
④手で作った1日と材料で、入口ごとの入る足と向きが決まりどおり ⑤VIX＝その日より前の最後の日の終値・点検
⑥**関門は 0.05÷15**（NR5 の 0.05÷5 なら通る p でも通さない）⑦確かめる期間の値動きを変えても選ぶものは変わらない
⑧check → run を1回だけ・材料の並びが変わったら数えない ⑨点検で止まったら図用の数字を出さない ⑩登録。

実行:  python tests/test_nikkei_entry_search3.py
"""
import contextlib
import datetime as dt
import json
import math
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_entry_search as E  # noqa: E402
import nikkei_entry_search2 as S2  # noqa: E402
import nikkei_entry_search3 as S  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402
import test_nikkei_entry_search as TE  # noqa: E402


@contextlib.contextmanager
def short_periods(split, half, min_n, min_n_conf=5):
    """作り物の短い期間で選ぶ・確かめる（NR5 の部品と NR7 の両方を差し替える）"""
    saved = (E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF, S.SPLIT, S.HALF, S.MIN_N, S.MIN_N_CONF)
    E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF = split, half, min_n, min_n_conf
    S.SPLIT, S.HALF, S.MIN_N, S.MIN_N_CONF = split, half, min_n, min_n_conf
    try:
        yield
    finally:
        E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF, S.SPLIT, S.HALF, S.MIN_N, S.MIN_N_CONF = saved


def fake_vix(first, last, seed=5):
    """作り物の ^VIX（平日だけ・20 のまわりをゆっくり動く＝15 と 25 を時々越える）"""
    rng = np.random.default_rng(seed)
    rows, d, v = [], first, 20.0
    while d <= last:
        if d.weekday() < 5:
            v = float(np.clip(20 + 0.9 * (v - 20) + rng.normal(0, 1.8), 10, 45))
            rows.append((d, round(v, 3)))
        d += dt.timedelta(days=1)
    return rows


def shaped_bars(days, shapes):
    """日ごとの (9:00 の始値, 14:59 の終値, 高値, 安値) どおりの1分足（高値は 10:40・安値は 12:20 の足）"""
    o, h, lo, c, v = [], [], [], [], []
    for op, cl, hi, lw in shapes:
        oo = np.linspace(op, cl, N.N_MIN)
        hh, ll = oo + 1.0, oo - 1.0
        hh[100], ll[200] = hi, lw
        o.append(oo)
        c.append(oo.copy())
        h.append(hh)
        lo.append(ll)
        v.append(np.ones(N.N_MIN))
    return {"dates": np.array([N.ymd(d) for d in days], dtype=np.int64), "o": np.array(o), "h": np.array(h),
            "l": np.array(lo), "c": np.array(c), "v": np.array(v)}


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR7 日経225" in text
    sec = text.split("## NR7 日経225")[1]
    assert S.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert S.CODE_FILES == ("nikkei_entry_search3.py", "nikkei_entry_search.py", "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert (S.SPLIT, S.HALF, S.COST, S.MIN_N, S.MIN_N_CONF, S.TOP) == (E.SPLIT, E.HALF, E.COST, E.MIN_N, E.MIN_N_CONF, E.TOP)
    assert S.EXITS == E.EXITS and S.MAX_AGE == 5 and S.LAST_ENTRY == 330
    assert S.FAMILY_TESTS == 15 and abs(S.ALPHA_CONF - 0.05 / 15) < 1e-15
    assert abs(0.5 * math.erfc(S.Z_CONF / math.sqrt(2)) - S.ALPHA_CONF) < 1e-5            # 幅の z は関門と同じ片側 0.0033
    assert S.GOTOBI == (5, 10, 15, 20, 25) and S.WINTER == (11, 12, 1, 2, 3, 4) and S.FIX_BAR == 60
    assert (S.MORNING_END, S.AFTERNOON, S.SOFAR, S.MOVES, S.DAYPOS) == (150, 210, 300, (0.0, 0.005, 0.01), 0.2)
    assert (S.MB_LOOK, S.MB_NARROW, S.FIRSTS, S.FIRST_MOVES) == (20, 0.7, (5, 10), (0.0, 0.002))
    assert (S.VOL_SHORT, S.VOL_LONG, S.VOL_CALM, S.VOL_STORM) == (5, 60, 0.7, 1.3)
    for w in ("2021", "2024", "2025", "2026", "1日1回", "84", "504", "上位5", "0.05÷15", "前半", "後半", "^VIX", "五十日",
              "決算", "前場", "後場", "A6", "A7", "NR5F", "数えずに", "3回目"):
        assert w in sec, w


def test_rule_list():
    names = [r[0] for r in S.RULES]
    assert len(names) == 84 == len(set(names))
    fam = {}
    for _, f, _ in S.RULES:
        fam[f] = fam.get(f, 0) + 1
    assert fam == {"J": 10, "M": 52, "G": 10, "V": 12}
    assert len(S.CANDS) == 504 == len(set(S.CANDS)) and all("-" not in n for n in names)
    assert not set(names) & ({r[0] for r in E.RULES} | {r[0] for r in S2.RULES})   # NR5・NR6 の入口とは名前も重ならない
    assert set(S.OVERLAP) <= set(names)


def test_calendar():
    days = T.weekdays(dt.date(2024, 1, 4), 70)
    hol = {dt.date(2024, 1, 8), dt.date(2024, 2, 12), dt.date(2024, 2, 23), dt.date(2024, 3, 8), dt.date(2024, 3, 20)}
    tse = [d for d in days if d not in hol]
    cal = S.calendar_info(tse)
    D = lambda m, d: dt.date(2024, m, d)
    got = [d for d in tse if cal[d]["gotobi"]]
    # 1/5 金・1/10 水・1/15 月・1/19 金（20日は土）・1/25 木・1/31 水（月末）／2/5 月・2/9 金（10日は土）・2/15 木・2/20 火・
    # 2/22 木（25日は日・23日は休み）・2/29 木（月末）／3/5 火・3/8 は休み＝3/7・3/15 金・3/19 火（20日は休み）・3/25 月・3/29 金（月末）／4/5・4/10
    assert got == [D(1, 5), D(1, 10), D(1, 15), D(1, 19), D(1, 25), D(1, 31), D(2, 5), D(2, 9), D(2, 15), D(2, 20), D(2, 22),
                   D(2, 29), D(3, 5), D(3, 7), D(3, 15), D(3, 19), D(3, 25), D(3, 29), D(4, 5), D(4, 10)], got
    assert tse[-1] == D(4, 10)                                            # 4/15 と4月の月末は並びの外＝印は付けない
    # 休みで前の月にずれる五十日：1/5 が休みなら 12月の最後の営業日
    tse2 = [dt.date(2023, 12, 28), dt.date(2023, 12, 29), dt.date(2024, 1, 9), dt.date(2024, 1, 10)]
    c2 = S.calendar_info(tse2)
    assert c2[dt.date(2023, 12, 29)]["gotobi"] and c2[dt.date(2024, 1, 10)]["gotobi"] and not c2[dt.date(2024, 1, 9)]["gotobi"]
    assert not c2[dt.date(2023, 12, 28)]["gotobi"]                                        # 12/25 は並びの外＝決めない
    assert [d for d in tse if cal[d]["earn"]] == [d for d in tse if (d.month == 1 and d.day >= 25) or (d.month == 2 and d.day <= 14)]
    assert all(cal[d]["winter"] != cal[d]["summer"] for d in tse) and all(cal[d]["winter"] for d in tse)
    c3 = S.calendar_info([dt.date(2024, 5, 15), dt.date(2024, 5, 16), dt.date(2024, 10, 31), dt.date(2024, 11, 1)])
    assert c3[dt.date(2024, 5, 15)]["earn"] and not c3[dt.date(2024, 5, 16)]["earn"]
    assert c3[dt.date(2024, 10, 31)]["summer"] and c3[dt.date(2024, 11, 1)]["winter"] and c3[dt.date(2024, 11, 1)]["earn"]


def test_contexts_use_only_earlier_days():
    days = T.weekdays(dt.date(2021, 1, 4), 90)
    rng = np.random.default_rng(3)
    shapes = []
    for _ in days:
        op = 30000 + rng.normal(0, 300)
        cl = op * (1 + rng.normal(0, 0.008))
        shapes.append((op, cl, max(op, cl) + 20 + abs(rng.normal(0, 150)), min(op, cl) - 20 - abs(rng.normal(0, 150))))
    have = [d for i, d in enumerate(days) if i != 10]                    # 11日目は値が無い
    sh = [s for i, s in enumerate(shapes) if i != 10]
    B = shaped_bars(have, sh)
    use = list(range(len(have)))
    vx = fake_vix(dt.date(2020, 11, 2), days[-1])
    dates, xs = S.contexts(B, use, days, vx)
    assert dates == have and "phi" not in xs[0]
    assert xs[5]["phi"] == sh[4][2] and xs[5]["plo"] == sh[4][3]
    assert "phi" not in xs[10] and "phi" in xs[11]                       # 前の東証の日（11日目）が数える日でない
    rg = [(s[2] - s[3]) / s[0] for s in sh]
    assert abs(xs[70]["volr"] - np.mean(rg[65:70]) / np.mean(rg[10:70])) < 1e-12 and "volr" not in xs[59]
    mr = [(max(s[2], max(s[0], s[0] + (s[1] - s[0]) * 149 / 359) + 1) - (min(s[0], s[0] + (s[1] - s[0]) * 149 / 359) - 1)) / s[0]
          for s in sh]                                                    # 前場の高値は 10:40 の足・安値は 9:00 か 11:29 の足の下 1
    assert abs(xs[30]["mr_med"] - np.median(mr[10:30])) < 1e-9 and "mr_med" not in xs[19]
    ds = [r[0] for r in vx]
    assert xs[3]["vix"] == vx[ds.index(have[3]) - 1][1]                   # VIX はその日より前の最後の日
    # その日とそれより後の値段を変えても、その日の材料は変わらない（材料はその日より前の値だけで決まる）
    B2 = {f: (B[f].copy() if f != "dates" else B[f]) for f in B}
    for f in ("o", "h", "l", "c"):
        B2[f][41:] *= 1.05
    _, xs2 = S.contexts(B2, use, days, vx)
    same = lambda a, b: json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
    assert all(same(a, b) for a, b in zip(xs[:42], xs2[:42])) and not same(xs[42], xs2[42])


def test_day_entries_follow_the_rules():
    o, h, lo, c, v = TE.one_day()          # 9:00〜9:14 は 30000・9:15 から1分ごとに +2・9:40 は動かない足
    cal = {"gotobi": True, "earn": False, "winter": True, "summer": False}
    x = {"cal": cal, "vix": 22.0, "phi": 29950.0, "plo": 29700.0, "volr": 0.5, "mr_med": 0.05}
    ent = S.day_entries(o, h, lo, c, v, x)
    assert ent["JG0L"] == (0, 1) and ent["JG0S"] == (0, -1) and ent["JG1L"] == (60, 1) and ent["JWL"] == (0, 1)
    assert "JEL" not in ent and "JSL" not in ent
    # 前場 30000 → 11:29 の終値 30270（+0.9％）→ 12:30 に
    assert ent["MA00bo"] == (210, 1) and ent["MA05bo"] == (210, 1) and ent["MA05ba"] == (210, -1) and "MA10bo" not in ent
    assert ent["MA05uo"] == (210, 1) and "MA05do" not in ent
    # 9:00 → 13:59 の終値 30570（+1.9％）→ 14:00 に・ここまでの値幅の上20％
    assert ent["MD10bo"] == (300, 1) and ent["MD10ua"] == (300, -1) and "MD10do" not in ent
    assert ent["MPHo"] == (300, 1) and ent["MPHa"] == (300, -1) and "MPLo" not in ent
    # 前場の高値 30271 を 12:30 の足の終値（30392）が抜ける → 12:31。前場の値幅 0.94％＜0.7×5％＝狭い日に入る
    assert ent["MBAo"] == (211, 1) and ent["MBAa"] == (211, -1) and ent["MBNo"] == (211, 1)
    assert not [k for k in ent if k.startswith("MF")]                    # 最初の10分は動かない
    assert ent["GObo"] == (0, 1) and ent["GOuo"] == (0, 1) and ent["GOba"] == (0, -1) and "GOdo" not in ent
    assert not [k for k in ent if k.startswith("GP") or k.startswith("GB")]   # 前の日の値幅の外で始まった
    assert ent["VRCL"] == (0, 1) and ent["VRCS"] == (0, -1) and "VRSL" not in ent
    assert ent["VXHIL"] == (0, 1) and ent["VXHIS"] == (0, -1) and "VX15L" not in ent and "VXLOL" not in ent and "VX25L" not in ent
    # 狭くない日・前の日の値幅の中で始まる日・最初の5分が動く日
    x2 = dict(x, mr_med=0.01, phi=30100.0, plo=29900.0, vix=14.0, volr=1.5)
    c2, h2 = c.copy(), h.copy()
    c2[4], h2[4] = 30080.0, 30081.0                                       # 9:04 の終値 +0.27％
    e2 = S.day_entries(o, h2, lo, c2, v, x2)
    assert "MBNo" not in e2 and e2["MBAo"] == (211, 1)
    assert e2["MF050o"] == (5, 1) and e2["MF052o"] == (5, 1) and e2["MF050a"] == (5, -1) and "MF100o" not in e2
    assert not [k for k in e2 if k.startswith("GO") or k.startswith("GP")]   # 始値は値幅のまん中
    assert e2["GBo"] == (66, 1) and e2["GBa"] == (66, -1)                 # 30100 を終値で抜けるのは 10:05（30102）→ 10:06
    assert e2["VX15L"] == (0, 1) and e2["VXLOS"] == (0, -1) and "VXHIL" not in e2 and e2["VRSL"] == (0, 1)
    e3 = S.day_entries(o, h, lo, c, v, dict(x, phi=30010.0, plo=29800.0))
    assert e3["GPo"] == (0, 1) and e3["GPa"] == (0, -1)                   # 始値 30000 は値幅の上 20％ の中
    e4 = S.day_entries(o, h, lo, c, v, {"cal": {}, "vix": None})
    assert not [k for k in e4 if k[0] in "JGV"] and "MBNo" not in e4 and "MBAo" in e4
    # 動かない足なら次に動いた足で入る・14:30 より後にしか動かない日は入らない
    o5, h5, l5, c5, v5 = TE.one_day()
    v5[0], h5[0], l5[0] = 0, o5[0], o5[0]
    v5[60], h5[60], l5[60] = 0, o5[60], o5[60]
    e5 = S.day_entries(o5, h5, l5, c5, v5, x)
    assert e5["JG0L"] == (1, 1) and e5["JG1L"] == (61, 1)
    v6 = np.zeros(N.N_MIN)
    h6, l6 = o5.copy(), o5.copy()
    v6[340:] = 1
    assert S.day_entries(o5, h6, l6, c5, v6, x) == {}


def test_vix_levels_and_checks():
    rows = [(dt.date(2020, 12, 30), 21.0), (dt.date(2020, 12, 31), 22.5), (dt.date(2021, 1, 4), 26.0), (dt.date(2021, 1, 7), 24.0)]
    tokyo = [dt.date(2020, 12, 30), dt.date(2021, 1, 4), dt.date(2021, 1, 5), dt.date(2021, 1, 8), dt.date(2021, 1, 15)]
    assert S.last_levels(tokyo, rows) == [None, 22.5, 26.0, 24.0, None]
    days = T.weekdays(dt.date(2021, 1, 4), 30)
    vx = fake_vix(dt.date(2020, 3, 2), days[-1])
    B = T.fake_bars(days, seed=2)
    _, xs = S.contexts(B, list(range(30)), days, vx)
    assert S.vix_problem(vx, xs) is None
    assert "倍" in S.vix_problem([(d, c * (10 if d >= dt.date(2020, 9, 1) else 1)) for d, c in vx], xs)
    assert "中央値" in S.vix_problem([(d, c * 5) for d, c in vx], xs)
    assert "値が無い日" in S.vix_problem(vx, [dict(x, vix=None) if i < 3 else x for i, x in enumerate(xs)])
    assert "日しか無い" in S.vix_problem(vx[:150], xs)
    flip = [dict(x) for x in xs]
    flip[5]["vix"] = 26.0 if flip[5]["vix"] < 25 else 14.0
    assert S.ctx_sha(flip) != S.ctx_sha(xs) and S.ctx_sha([dict(x) for x in xs]) == S.ctx_sha(xs)
    small = [dict(x) for x in xs]
    small[5]["vix"] = small[5]["vix"] + 1e-6 if abs(small[5]["vix"] - 20) > 0.01 else small[5]["vix"]
    assert S.ctx_sha(small) == S.ctx_sha(xs)                              # 指紋は「どの側か」だけ＝小さな改訂では変わらない


def test_simulate_records_each_day():
    days = T.weekdays(dt.date(2021, 1, 4), 90)
    B = TE.gapped_bars(days, seed=3)
    use = list(range(len(days)))
    dates, xs = S.contexts(B, use, days, fake_vix(dt.date(2020, 3, 2), days[-1]))
    R = S.simulate(B, use, xs)
    seen = set()
    for di in (0, 1, 25, 64, 70, 89):
        k = use[di]
        o, h, lo, c, v = B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]
        ent = S.day_entries(o, h, lo, c, v, xs[di])
        seen |= set(ent)
        for name, _, _ in S.RULES:
            for ei, (en, _, _) in enumerate(S.EXITS):
                r = R[(name, en)]
                if name not in ent:
                    assert r["side"][di] == 0
                    continue
                j, s = ent[name]
                xx, p, kind = E.exit_all(o, h, lo, c, j, s)[ei]
                assert (r["j"][di], r["side"][di], r["x"][di], r["kind"][di]) == (j, s, xx, kind) and abs(r["p"][di] - p) < 1e-9
                assert r["e"][di] == o[j]
    assert {"J", "M", "G", "V"} <= {S.RULES[[r[0] for r in S.RULES].index(n)][1] for n in seen}


def _blank_R(nd):
    return {cid: {"j": np.full(nd, -1), "x": np.full(nd, -1), "side": np.zeros(nd, int), "p": np.zeros(nd),
                  "kind": np.full(nd, -1), "e": np.full(nd, 30000.0)} for cid in S.CANDS}


def test_search_and_the_stricter_gate():
    dates = T.weekdays(dt.date(2021, 1, 4), 1200)
    rng = np.random.default_rng(2)
    nd = len(dates)
    R = _blank_R(nd)
    good = list(30 + rng.normal(0, 40, nd))
    spec = {("JG0L", "E0"): good, ("JG0L", "E3"): [p - 3 for p in good],
            ("MA05bo", "E1"): [(-30 if d < S.HALF else 60) + rng.normal(0, 40) for d in dates],
            ("VXHIS", "E4"): list(12 + rng.normal(0, 40, nd)), ("GOuo", "E0"): list(1 + rng.normal(0, 40, nd))}
    for cid, ps in spec.items():
        r = R[cid]
        for di, p in enumerate(ps):
            r["side"][di], r["p"][di], r["j"][di], r["x"][di], r["kind"][di] = 1, p, 0, 359, N.END_K
    rows, picks = S.search(R, dates)
    assert rows[("JG0L", "E0")]["ok"] and not rows[("MA05bo", "E1")]["ok"] and not rows[("GOuo", "E0")]["ok"]
    assert picks[0] == ("JG0L", "E0") and ("VXHIS", "E4") in picks and ("JG0L", "E3") not in picks
    # 確かめる期間：t ≈ 2.5（片側 p ≈ 0.006）＝NR5 の関門（0.01）なら通るが、NR7 の関門（0.0033）では通らない
    conf_days = [i for i, d in enumerate(dates) if d >= S.SPLIT][:100]
    z = rng.normal(0, 1, 100)
    z = (z - z.mean()) / z.std(ddof=1)
    R2 = _blank_R(nd)
    for cid, ratio in ((("JG0L", "E0"), 0.25), (("VXHIS", "E4"), 0.40)):
        r = R2[cid]
        for di, zz in zip(conf_days, z):
            r["side"][di], r["kind"][di] = 1, N.END_K
            r["p"][di] = S.COST + 300.0 * (ratio + zz)                     # 費用後の％＝ratio＋z（sd 1）
    old = E.confirm(R2, dates, [("JG0L", "E0"), ("VXHIS", "E4")])
    new = S.confirm(R2, dates, [("JG0L", "E0"), ("VXHIS", "E4")])
    assert abs(new[0]["s"]["t"] - 2.5) < 1e-9 and old[0]["verdict"] == E.PASS and new[0]["verdict"] == S.FAIL_P
    assert new[1]["verdict"] == S.PASS and abs(new[1]["s"]["t"] - 4.0) < 1e-9
    se = new[0]["s"]["sd"] / 10
    assert abs(new[0]["lo"] - (new[0]["s"]["mean"] - 2.7131 * se)) < 1e-12
    v = S.summary_verdict({"confirm": new, "eligible": 3, "eligible_rules": 2}, "2026-12-10")
    assert v["status"] == "plus" and "VXHIS-E4" in v["reason"] and "JG0L-E0 " not in v["reason"].split("（")[0]
    assert "504通り" in v["reason"] and "0.05÷15" in v["reason"]
    v0 = S.summary_verdict({"confirm": [], "eligible": 0, "eligible_rules": 0}, "2026-12-10")
    assert v0["status"] == "stop" and "確かめる期間は使っていない" in v0["reason"]
    ov = S.summary_verdict({"confirm": [dict(new[1], rule="GOuo")], "eligible": 1, "eligible_rules": 1}, "2026-12-10")
    assert "NR5F と重なる" in ov["reason"]


def test_confirm_period_does_not_change_the_choice():
    """確かめる期間の値動きをまるごと入れ替えても、探す期間の数字と選ぶものは同じ"""
    days = T.weekdays(dt.date(2021, 1, 4), 140)
    vx = fake_vix(dt.date(2020, 3, 2), days[-1])
    with short_periods(days[100], days[50], 10):
        B1 = TE.gapped_bars(days, seed=21)
        B2 = TE.gapped_bars(days, seed=22)
        for f in ("o", "h", "l", "c", "v"):
            B2[f][:100] = B1[f][:100]
        use = list(range(len(days)))
        out = []
        for B in (B1, B2):
            dates, xs = S.contexts(B, use, days, vx)
            out.append(S.search(S.simulate(B, use, xs), dates))
        assert out[0][1] == out[1][1] and out[0][1], "選ぶものが変わった（または何も選ばない作り物）"
        for cid in S.CANDS:
            assert out[0][0][cid]["s"] == out[1][0][cid]["s"] and out[0][0][cid]["ok"] == out[1][0][cid]["ok"]


def _prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## NR7（2026-12-10 登録）\n道具の指紋 `{S.code_sha()[:12]}`\n")


def test_check_then_run_once_and_outputs():
    days = T.weekdays(dt.date(2021, 1, 4), 110)
    B = TE.gapped_bars(days, seed=11)
    vx = fake_vix(dt.date(2020, 3, 2), days[-1])
    with short_periods(days[80], days[40], 10), tempfile.TemporaryDirectory() as tmp:
        _prereg(tmp)
        oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
        chart = []
        kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None, chart=chart.append)
        try:
            S.evaluate("run", B, days, vx, **kw)
            raise AssertionError("check より先に数えた")
        except SystemExit:
            pass
        d = S.evaluate("check", B, days, vx, **kw)
        assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d and not chart
        sc = d["search_counts"]
        assert sc["rules"] == 84 and sc["candidates"] == 504 and sc["days_search"] == 80 and sc["days_confirm"] == 30
        cal = S.calendar_info(days)
        assert sc["per_rule"]["JG0L"] == {"search": sum(1 for x in days[:80] if cal[x]["gotobi"]),
                                          "confirm": sum(1 for x in days[80:] if cal[x]["gotobi"])}
        assert sc["no_prev"] == 1 and sc["vix_missing"] == 0 and sc["no_volr"] == 60 and sc["no_mr"] == 20
        text = open(om, encoding="utf-8").read()
        assert "費用後（円）" not in text and "| JG0L |" in text and "0.05÷15" in text
        moved = [(x, c if x != dt.date(2021, 2, 10) else (30.0 if c < 25 else 12.0)) for x, c in vx]
        try:
            S.evaluate("run", B, days, moved, **kw)
            raise AssertionError("材料が変わったのに数えた")
        except SystemExit as e:
            assert "材料" in str(e)
        d = S.evaluate("run", B, days, vx, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        assert d["stage"] == "done", d.get("note")
        res = d["result"]
        assert len(res["search"]) == 504 and 0 < len(res["picks"]) <= 5 and len(res["confirm"]) == len(res["picks"])
        assert d["unit"] == "pct" and d["verdicts"]["Q1"]["status"] in ("stop", "plus")
        aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
        assert aud["NR7"]["passed"] and aud["NR7"]["n_rows"] > 20
        md = open(om, encoding="utf-8").read()
        assert "確かめる期間" in md and "投資助言ではありません" in md and "材料ごと" in md and "99.3％の幅" in md
        picks = [json.loads(x[len("CHART_PICK "):]) for x in chart if x.startswith("CHART_PICK ")]
        assert len(picks) == len(res["picks"]) and all(len(p["side"]) == 110 for p in picks)
        try:
            S.evaluate("run", B, days, vx, **kw)
            raise AssertionError("2回数えた")
        except SystemExit:
            pass


def test_stopped_audit_leaves_no_chart_lines():
    days = T.weekdays(dt.date(2021, 1, 4), 110)
    B = TE.gapped_bars(days, seed=11)
    vx = fake_vix(dt.date(2020, 3, 2), days[-1])
    real = S.audit_rows
    with short_periods(days[80], days[40], 10), tempfile.TemporaryDirectory() as tmp:
        _prereg(tmp)
        chart = []
        kw = dict(root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"), log=lambda s: None,
                  chart=chart.append)
        S.evaluate("check", B, days, vx, **kw)
        S.audit_rows = lambda *a: [dict(x, r=-9.0, stop_price=x["entry_price"]) for x in real(*a)]
        try:
            d = S.evaluate("run", B, days, vx, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        finally:
            S.audit_rows = real
        assert d["stage"] == "audit_stopped" and "A2" in d["note"] and "result" not in d and not chart


def test_audit_rows():
    days = T.weekdays(dt.date(2021, 1, 4), 5)
    B = TE.gapped_bars(days, seed=3)
    use = list(range(5))
    _, xs = S.contexts(B, use, days, fake_vix(dt.date(2020, 3, 2), days[-1]))
    R = S.simulate(B, use, xs)
    rows = S.audit_rows(B, use, [("MD00bo", "E0"), ("MD00ba", "E3")], R)
    assert {r["symbol"] for r in rows} == {"JPN225-MD00bo-E0", "JPN225-MD00ba-E3"} and len(rows) == 10
    assert {r["study"] for r in rows} == {"NR7"} and {r["entry_time"][11:16] for r in rows} == {"14:00"}
    for r in rows:
        assert ("r" in r) == r["symbol"].endswith("-E3")


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-entry-search3.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "python -u nikkei_entry_search3.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_entry_search3.py" in wf and "verified_list.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf
    assert "git add nikkei-entry-search3.json nikkei-entry-search3.md" in wf and "schedule" not in wf
    import check_site_consistency as C
    assert {"nikkei-entry-search3.json", "nikkei-entry-search3.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-entry-search3.json" and s[2] == "NR7" for s in V.SOURCES)
    assert "nikkei-entry-search3.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
