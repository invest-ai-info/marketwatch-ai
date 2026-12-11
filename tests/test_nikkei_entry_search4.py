# -*- coding: utf-8 -*-
"""NR8（nikkei_entry_search4.py）のテスト。2026-12-11 新設。値動きは作り物。

確かめること＝①入口 74通り × 出口 6通り＝444通り・NR5 と同じ出口と決まり・NR5〜NR7 の入口と名前が重ならない
②1日の要約（始値・終値・高値・安値・前場・後場・引け前1時間）③週の最初と最後の東証の日・前の週の動き
④その日の材料は、その日より前の日の値だけで決まる ⑤手で作った1日と材料で、入口ごとの入る足と向きが決まりどおり
⑥選び方＝150回以上・費用後プラス・3つの2年どれもプラス・上位5つ ⑦check → run を1回だけ・暦の並びが変わったら数えない
⑧候補が無ければ stop を書く（前向きは始めない）⑨点検で止まったら図用の数字を出さない ⑩前向き（NR8F）の決まり ⑪登録。

実行:  python tests/test_nikkei_entry_search4.py
"""
import contextlib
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
import nikkei_entry_search as E  # noqa: E402
import nikkei_entry_search2 as S2  # noqa: E402
import nikkei_entry_search3 as S3  # noqa: E402
import nikkei_entry_search4 as S  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402
import test_nikkei_entry_search as TE  # noqa: E402


@contextlib.contextmanager
def short_min(min_n):
    saved = S.MIN_N
    S.MIN_N = min_n
    try:
        yield
    finally:
        S.MIN_N = saved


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
    assert "## NR8 日経225" in text
    sec = text.split("## NR8 日経225")[1].split("\n## ")[0]
    assert S.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert S.CODE_FILES == ("nikkei_entry_search4.py", "nikkei_entry_search.py", "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert (S.COST, S.TOP, S.MIN_N, S.LAST_ENTRY) == (E.COST, E.TOP, 150, 330) and S.EXITS == E.EXITS
    assert [b[2] for b in S.BLOCKS] == ["2021〜22", "2023〜24", "2025〜26"]
    assert (S.MORNING_END, S.AFTERNOON, S.LAST_HOUR, S.AFT_MOVES, S.LAST_MOVES) == (150, 210, 300, (0.0, 0.005), (0.0, 0.003))
    assert (S.ROUNDS, S.ROUND_NEAR, S.VWAP_TIMES, S.VWAP_MOVES, S.ORDER_TIMES, S.RANGE_TIME) == ((1000, 500), 0.0025, (120, 240, 300), (0.0, 0.002), (120, 300), 120)
    assert (S.PCT_TIMES, S.PCT_MOVES, S.FILL_GAP, S.FILL_END, S.WEEK_MOVES) == ((210, 300), (0.0, 0.005, 0.01), 0.002, 120, (0.0, 0.02))
    assert (S.FWD_ARMS, S.FWD_GOAL_N, S.FWD_YEARS, S.FWD_MIN_N, S.FWD_CHECKS) == (5, 200, 3, 60, (50, 100, 150))
    assert abs(S.FWD_ALPHA - 0.01) < 1e-12 and S.FWD_Z == 2.3263 and S.FWD_STOP_Z == 1.959964
    for w in ("2021", "2026", "1日1回", "74", "444", "上位5", "150回", "2021〜22", "2023〜24", "2025〜26", "NR8F", "200回", "3年",
              "0.05÷5", "前向き", "後場", "引け前", "キリ", "平均値", "前日比", "金曜", "A6", "A7", "4回目"):
        assert w in sec, w


def test_rule_list():
    names = [r[0] for r in S.RULES]
    assert len(names) == 74 == len(set(names))
    fam = {}
    for _, f, _ in S.RULES:
        fam[f] = fam.get(f, 0) + 1
    assert fam == {"Y": 28, "R": 8, "W": 18, "Z": 14, "F": 6}
    assert len(S.CANDS) == 444 == len(set(S.CANDS)) and all("-" not in n for n in names)
    assert not set(names) & ({r[0] for r in E.RULES} | {r[0] for r in S2.RULES} | {r[0] for r in S3.RULES})


def test_day_stats():
    o, h, lo, c, v = TE.one_day()          # 9:00〜9:14 は 30000・9:15 から1分ごとに +2・9:40 は動かない足
    st = S.day_stats(o, h, lo, c, v)
    assert st["op"] == 30000.0 and st["cl"] == c[-1] == 30000 + 344 * 2 + 2 and st["hi"] == c[-1] + 1 and st["lo"] == 29990.0
    assert abs(st["mor"] - (c[149] / 30000 - 1)) < 1e-12 and abs(st["aft"] - (c[-1] / o[210] - 1)) < 1e-12
    assert abs(st["last"] - (c[-1] / o[300] - 1)) < 1e-12
    v2, h2, l2 = v.copy(), h.copy(), lo.copy()
    v2[210:215] = 0
    h2[210:215] = l2[210:215] = o[210:215]
    assert abs(S.day_stats(o, h2, l2, c, v2)["aft"] - (c[-1] / o[215] - 1)) < 1e-12       # 12:30 が動かない足なら次に動いた足
    assert S.day_stats(o, o.copy(), o.copy(), c, np.zeros(N.N_MIN)) is None


def test_week_flags_and_contexts():
    days = T.weekdays(dt.date(2024, 1, 1), 40)
    hol = {dt.date(2024, 1, 1), dt.date(2024, 1, 8), dt.date(2024, 2, 12)}
    tse = [d for d in days if d not in hol]
    wf = S.week_flags(tse)
    D = lambda m, d: dt.date(2024, m, d)
    assert [d for d in tse if wf[d][0]][:3] == [D(1, 9), D(1, 15), D(1, 22)] and not wf[tse[0]][0]   # 1つ目は前が分からない
    assert [d for d in tse if wf[d][1]][:2] == [D(1, 5), D(1, 12)] and not wf[tse[-1]][1]
    rng = np.random.default_rng(4)
    shapes = []
    for _ in tse:
        op = 33000 + rng.normal(0, 300)
        cl = op * (1 + rng.normal(0, 0.008))
        shapes.append((op, cl, max(op, cl) + 30, min(op, cl) - 30))
    have = [d for d in tse if d != D(1, 17)]                             # 1/17 は値が無い（数える日でない）
    sh = [s for d, s in zip(tse, shapes) if d != D(1, 17)]
    B = shaped_bars(have, sh)
    use = list(range(len(have)))
    dates, xs = S.contexts(B, use, tse)
    st = [S.day_stats(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]) for k in use]
    i = have.index(D(1, 10))
    assert xs[i]["prev"] == st[i - 1] and xs[have.index(D(1, 18))]["prev"] is None and xs[0]["prev"] is None
    k = have.index(D(1, 15))                                             # 前の週＝1/9（火）〜1/12（金）
    assert xs[k]["fow"] and abs(xs[k]["wk"] - (st[have.index(D(1, 12))]["cl"] / st[have.index(D(1, 9))]["op"] - 1)) < 1e-12
    assert xs[have.index(D(1, 22))]["fow"] and xs[have.index(D(1, 22))]["wk"] is not None
    assert not xs[have.index(D(1, 16))]["fow"] and xs[have.index(D(1, 16))]["wk"] is None
    assert xs[have.index(D(1, 12))]["low"] and not xs[have.index(D(1, 11))]["low"]
    # その日とそれより後の値段を変えても、その日の材料は変わらない
    B2 = {f: (B[f].copy() if f != "dates" else B[f]) for f in B}
    for f in ("o", "h", "l", "c"):
        B2[f][20:] *= 1.03
    _, xs2 = S.contexts(B2, use, tse)
    same = lambda a, b: json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert all(same(a, b) for a, b in zip(xs[:21], xs2[:21])) and not same(xs[21], xs2[21])


def test_day_entries_follow_the_rules():
    o, h, lo, c, v = TE.one_day()          # 9:00〜9:14 は 30000・9:15 から1分ごとに +2（c＝o＋2）・9:40 は動かない足
    prev = {"op": 29800.0, "cl": 29900.0, "hi": 30020.0, "lo": 29700.0, "mor": 0.004, "aft": -0.006, "last": 0.001}
    x = {"prev": prev, "fow": True, "low": True, "wk": 0.025}
    ent = S.day_entries(o, h, lo, c, v, x)
    assert ent["YA00bo"] == (0, -1) and ent["YA05bo"] == (0, -1) and ent["YA05do"] == (0, -1) and ent["YA05da"] == (0, 1)
    assert "YA05uo" not in ent and ent["YL00bo"] == (0, 1) and "YL03bo" not in ent
    assert ent["YXDo"] == (0, -1) and ent["YXDa"] == (0, 1) and "YXSo" not in ent
    assert not [k for k in ent if k.startswith("RN")]                    # 始値 30000 はちょうど区切り＝上でも下でもない
    assert "RC1000o" not in ent and ent["RC500o"] == (266, 1) and ent["RC500a"] == (266, -1)   # 30500 を越えるのは 13:25（30502）
    assert ent["WV1200o"] == (120, 1) and ent["WV1202o"] == (120, 1) and ent["WV1200a"] == (120, -1) and ent["WV3002o"] == (300, 1)
    assert ent["WO120o"] == (120, 1) and ent["WO300a"] == (300, -1)       # 安値（9:07）が先・高値があと＝上向き
    assert "WRo" not in ent                                              # 11:00 までの値幅 221 ＜ 前の日の 320
    assert ent["ZC21000o"] == (210, 1) and ent["ZC21010o"] == (210, 1) and ent["ZC21010a"] == (210, -1) and ent["ZC30010o"] == (300, 1)
    assert not [k for k in ent if k.startswith("ZF")]                    # 窓 +0.33％・前の日の終値 29900 まで戻らない
    assert ent["FW00o"] == (0, 1) and ent["FW02o"] == (0, 1) and ent["FW02a"] == (0, -1)
    assert ent["FFL"] == (300, 1) and ent["FFS"] == (300, -1)
    # 区切りの近く・値幅が届く日・窓が戻る日・週の途中
    o2 = o.copy()
    o2[0] = 30050.0
    x2 = {"prev": dict(prev, cl=30100.0, hi=30050.0, lo=29850.0), "fow": False, "low": False, "wk": None}
    e2 = S.day_entries(o2, h, lo, c, v, x2)
    assert e2["RN1000o"] == (0, 1) and e2["RN1000a"] == (0, -1) and e2["RN500o"] == (0, 1)
    assert e2["WRo"] == (120, 1) and e2["WRa"] == (120, -1)              # 値幅 221 ≥ 200・始値から上向き
    assert not [k for k in e2 if k.startswith("ZF")]                     # 窓 30050÷30100−1＝−0.17％＝0.2％より小さい
    assert not [k for k in e2 if k.startswith("FW") or k.startswith("FF")]


def test_gap_fill_threshold():
    o, h, lo, c, v = TE.one_day()
    x = {"prev": {"op": 30000.0, "cl": 30100.0, "hi": 30200.0, "lo": 29900.0, "mor": None, "aft": None, "last": None},
         "fow": False, "low": False, "wk": None}
    e = S.day_entries(o, h, lo, c, v, x)                                 # 窓 30000÷30100−1＝−0.33％ → 10:05（30102）で戻る → 10:06
    assert e["ZFo"] == (66, 1) and e["ZFa"] == (66, -1)
    assert not [k for k in e if k.startswith("YA") or k.startswith("YL") or k.startswith("YX")]   # 前の日の中身が無い
    x2 = dict(x, prev=dict(x["prev"], cl=30050.0))                       # 窓 −0.17％＝0.2％より小さい
    assert not [k for k in S.day_entries(o, h, lo, c, v, x2) if k.startswith("ZF")]
    # 9:00 の足が動かない日は次に動いた足・14:30 より後にしか動かない日は入らない
    o5, h5, l5, c5, v5 = TE.one_day()
    v5[0], h5[0], l5[0] = 0, o5[0], o5[0]
    full = {"prev": dict(x["prev"], mor=0.004, aft=-0.006, last=0.001), "fow": True, "low": True, "wk": 0.025}
    e5 = S.day_entries(o5, h5, l5, c5, v5, full)
    assert e5["YA00bo"] == (1, -1) and e5["FW00o"] == (1, 1)
    v6 = np.zeros(N.N_MIN)
    h6, l6 = o5.copy(), o5.copy()
    v6[340:] = 1
    assert S.day_entries(o5, h6, l6, c5, v6, full) == {}


def test_simulate_records_each_day():
    days = T.weekdays(dt.date(2021, 1, 4), 60)
    B = TE.gapped_bars(days, seed=3)
    use = list(range(len(days)))
    dates, xs = S.contexts(B, use, days)
    R = S.simulate(B, use, xs)
    seen = set()
    for di in (0, 1, 5, 25, 44, 59):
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
    assert {"Y", "R", "W", "Z", "F"} <= {S.RULES[[r[0] for r in S.RULES].index(n)][1] for n in seen}


def _blank_R(nd):
    return {cid: {"j": np.full(nd, -1), "x": np.full(nd, -1), "side": np.zeros(nd, int), "p": np.zeros(nd),
                  "kind": np.full(nd, -1), "e": np.full(nd, 30000.0)} for cid in S.CANDS}


def test_search_needs_every_block_positive():
    dates = T.weekdays(dt.date(2021, 1, 4), 1500)
    rng = np.random.default_rng(2)
    nd = len(dates)
    R = _blank_R(nd)
    good = list(30 + rng.normal(0, 40, nd))
    spec = {("FFL", "E0"): good, ("FFL", "E3"): [p - 3 for p in good],
            ("ZC21000o", "E1"): [(60 if d < dt.date(2025, 1, 1) else -30) + rng.normal(0, 40) for d in dates],
            ("WO120a", "E4"): list(12 + rng.normal(0, 40, nd)), ("RN500o", "E0"): list(1 + rng.normal(0, 40, nd)),
            ("YXSo", "E2"): list(80 + rng.normal(0, 40, 140)) + [None] * (nd - 140)}
    for cid, ps in spec.items():
        r = R[cid]
        for di, p in enumerate(ps):
            if p is not None:
                r["side"][di], r["p"][di], r["j"][di], r["x"][di], r["kind"][di] = 1, p, 0, 359, N.END_K
    rows, picks = S.search(R, dates)
    assert rows[("FFL", "E0")]["ok"] and not rows[("ZC21000o", "E1")]["ok"] and not rows[("RN500o", "E0")]["ok"]
    assert not rows[("YXSo", "E2")]["ok"]                                # 140回＜150回（しかも 2021〜22 だけ）
    assert picks[0] == ("FFL", "E0") and ("WO120a", "E4") in picks and ("FFL", "E3") not in picks and len(picks) == 2
    det = S.pick_detail(R, dates, picks)
    assert det[0]["rule"] == "FFL" and abs(det[0]["per_year"] - nd / ((dates[-1] - dates[0]).days / 365.25)) < 1e-9
    assert abs(det[0]["years_to_goal"] - 200 / det[0]["per_year"]) < 1e-9 and set(det[0]["years"]) >= {"2021", "2026"}


def three_blocks():
    """3つの2年（2021〜22・2023〜24・2025〜26）に40日ずつの平日"""
    return T.weekdays(dt.date(2021, 3, 1), 40) + T.weekdays(dt.date(2023, 3, 1), 40) + T.weekdays(dt.date(2025, 3, 3), 40)


def _prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## NR8（2026-12-11 登録）\n道具の指紋 `{S.code_sha()[:12]}`\n")


def test_check_then_run_once_and_outputs():
    days = three_blocks()
    B = TE.gapped_bars(days, seed=11)
    with short_min(10), tempfile.TemporaryDirectory() as tmp:
        _prereg(tmp)
        oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
        chart = []
        kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None, chart=chart.append)
        try:
            S.evaluate("run", B, days, **kw)
            raise AssertionError("check より先に数えた")
        except SystemExit:
            pass
        d = S.evaluate("check", B, days, **kw)
        assert d["stage"] == "checked" and "result" not in d and not chart
        sc = d["search_counts"]
        assert sc["rules"] == 74 and sc["candidates"] == 444 and sc["days"] == 120 and sc["days_blocks"] == [40, 40, 40]
        last = sum(1 for a, b in zip(days, days[1:]) if a.isocalendar()[:2] != b.isocalendar()[:2])
        assert sc["no_prev"] == 1 and sc["per_rule"]["FFL"]["all"] == last and sc["week_last"] == last
        text = open(om, encoding="utf-8").read()
        assert "費用後（円）" not in text and "| FFL |" in text
        try:
            S.evaluate("run", B, days[:-3] + [days[-1] + dt.timedelta(days=7)], **kw)
            raise AssertionError("暦が変わったのに数えた")
        except SystemExit as e:
            assert "暦" in str(e) or "check" in str(e)
        d = S.evaluate("run", B, days, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        assert d["stage"] == "done", d.get("note")
        res = d["result"]
        assert len(res["search"]) == 444 and 0 < len(res["picks"]) <= 5 and len(res["detail"]) == len(res["picks"])
        assert "verdicts" not in d and "confirm" not in res                # 候補があれば判定は前向きで（ここでは書かない）
        aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
        assert aud["NR8"]["passed"] and aud["NR8"]["n_rows"] > 20
        md = open(om, encoding="utf-8").read()
        assert "選んだ候補" in md and "投資助言ではありません" in md and "材料ごと" in md and "NR8F" in md
        picks = [json.loads(x[len("CHART_PICK "):]) for x in chart if x.startswith("CHART_PICK ")]
        assert len(picks) == len(res["picks"]) and all(len(p["side"]) == 120 for p in picks)
        try:
            S.evaluate("run", B, days, **kw)
            raise AssertionError("2回数えた")
        except SystemExit:
            pass


def test_no_candidates_writes_stop():
    days = T.weekdays(dt.date(2021, 1, 4), 60)
    B = TE.gapped_bars(days, seed=11)
    with short_min(10 ** 6), tempfile.TemporaryDirectory() as tmp:
        _prereg(tmp)
        chart = []
        kw = dict(root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"), log=lambda s: None, chart=chart.append)
        S.evaluate("check", B, days, **kw)
        d = S.evaluate("run", B, days, **kw)
        assert d["stage"] == "done" and d["result"]["picks"] == [] and d["verdicts"]["Q1"]["status"] == "stop"
        assert "前向きは始めない" in d["verdicts"]["Q1"]["reason"]


def test_stopped_audit_leaves_no_chart_lines():
    days = three_blocks()
    B = TE.gapped_bars(days, seed=11)
    real = S.audit_rows
    with short_min(10), tempfile.TemporaryDirectory() as tmp:
        _prereg(tmp)
        chart = []
        kw = dict(root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"), log=lambda s: None,
                  chart=chart.append)
        S.evaluate("check", B, days, **kw)
        S.audit_rows = lambda *a: [dict(x, r=-9.0, stop_price=x["entry_price"]) for x in real(*a)]
        try:
            d = S.evaluate("run", B, days, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        finally:
            S.audit_rows = real
        assert d["stage"] == "audit_stopped" and "A2" in d["note"] and "result" not in d and not chart


def test_audit_rows():
    days = T.weekdays(dt.date(2021, 1, 4), 10)
    B = TE.gapped_bars(days, seed=3)
    use = list(range(10))
    _, xs = S.contexts(B, use, days)
    R = S.simulate(B, use, xs)
    rows = S.audit_rows(B, use, [("FFL", "E0"), ("FFS", "E3")], R)
    assert {r["symbol"] for r in rows} == {"JPN225-FFL-E0", "JPN225-FFS-E3"} and len(rows) == 2 * sum(1 for d in days[:-1] if d.weekday() == 4)
    assert {r["study"] for r in rows} == {"NR8"} and {r["entry_time"][11:16] for r in rows} == {"14:00"}
    assert {r["period"] for r in rows} == {"探す"}
    for r in rows:
        assert ("r" in r) == r["symbol"].endswith("-E3")


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-entry-search4.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "python -u nikkei_entry_search4.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_entry_search4.py" in wf and "verified_list.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf
    assert "git add nikkei-entry-search4.json nikkei-entry-search4.md" in wf and "schedule" not in wf
    import check_site_consistency as C
    assert {"nikkei-entry-search4.json", "nikkei-entry-search4.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-entry-search4.json" and s[2] == "NR8" for s in V.SOURCES)
    assert "nikkei-entry-search4.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
