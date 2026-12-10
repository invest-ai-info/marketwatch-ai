# -*- coding: utf-8 -*-
"""NR6（nikkei_entry_search2.py）のテスト。2026-12-10 新設。値動きもほかの市場の値も作り物。

確かめること＝①入口 152通り × 出口 6通り＝912通り・NR5 と同じ出口と決まり ②暦（曜日・月初月末・SQ・連休の前後）
③その日の材料（前の日の東京の形・トレンドの位置）は、その日より前の数える日の値段だけで決まる
④手で作った1日と材料で、入口ごとの入る足と向きが決まりどおり ⑤前の晩のほかの市場＝その日より前の最後の日（金利は差）
⑥**確かめる期間の値動きを変えても、選ぶものは1つも変わらない** ⑦check → run を1回だけ・材料の並びが変わったら数えない
⑧点検で止まったら図用の数字を出さない ⑨登録。

実行:  python tests/test_nikkei_entry_search2.py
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
import nikkei_entry_search2 as S  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402
import test_nikkei_entry_search as TE  # noqa: E402


@contextlib.contextmanager
def short_periods(split, half, min_n, min_n_conf=5):
    """作り物の短い期間で選ぶ・確かめる（NR5 の部品と NR6 の両方を差し替える）"""
    saved = (E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF, S.SPLIT, S.HALF, S.MIN_N, S.MIN_N_CONF)
    E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF = split, half, min_n, min_n_conf
    S.SPLIT, S.HALF, S.MIN_N, S.MIN_N_CONF = split, half, min_n, min_n_conf
    try:
        yield
    finally:
        E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF, S.SPLIT, S.HALF, S.MIN_N, S.MIN_N_CONF = saved


def fake_mkt(first, last, seed=5):
    """作り物の ^SOX・^VIX・^TNX・^HSI（平日だけ）"""
    rng = np.random.default_rng(seed)
    out = {}
    for key in ("SOX", "VIX", "TNX", "HSI"):
        rows, d, c = [], first, {"SOX": 3000.0, "HSI": 25000.0}.get(key)
        while d <= last:
            if d.weekday() < 5:
                if key in ("SOX", "HSI"):
                    c *= 1 + rng.normal(0, 0.015)
                    v = c
                elif key == "VIX":
                    v = 20.0 * (1 + rng.normal(0, 0.08))
                else:
                    v = 1.5 + rng.normal(0, 0.06)
                rows.append((d, round(v, 4)))
            d += dt.timedelta(days=1)
        out[key] = rows
    return out


def shaped_bars(days, shapes):
    """日ごとの (9:00 の始値, 14:59 の終値, 高値, 安値) どおりの1分足"""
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
    assert "## NR6 日経225" in text
    sec = text.split("## NR6 日経225")[1]
    assert S.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert S.CODE_FILES == ("nikkei_entry_search2.py", "nikkei_entry_search.py", "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert (S.SPLIT, S.HALF, S.COST, S.MIN_N, S.MIN_N_CONF, S.TOP) == (E.SPLIT, E.HALF, E.COST, E.MIN_N, E.MIN_N_CONF, E.TOP)
    assert S.EXITS == E.EXITS and S.ALPHA_CONF == E.ALPHA_CONF and S.MAX_AGE == 5 and S.LAST_ENTRY == 330
    assert (S.CLOSE_POS, S.RANGE_LOOK, S.RANGE_NARROW, S.RANGE_WIDE, S.OR_BREAK) == (0.2, 20, 0.7, 1.5, 30)
    assert S.STREAKS == (2, 3) and S.MAS == (5, 20, 60) and S.MA_DIST == (0.0, 0.02) and S.HIGHS == (20, 60)
    for w in ("2021", "2024", "2025", "2026", "1日1回", "152", "912", "上位5", "0.05÷5", "前半", "後半", "^SOX", "^VIX", "^TNX",
              "^HSI", "SQ", "連休", "A6", "A7", "NR5F", "数えずに"):
        assert w in sec, w


def test_rule_list():
    names = [r[0] for r in S.RULES]
    assert len(names) == 152 == len(set(names))
    fam = {}
    for _, f, _ in S.RULES:
        fam[f] = fam.get(f, 0) + 1
    assert fam == {"K": 22, "P": 34, "T": 24, "U": 72}
    assert len(S.CANDS) == 912 == len(set(S.CANDS)) and all("-" not in n for n in names)
    assert not set(names) & {r[0] for r in E.RULES}                      # NR5 の入口とは名前も重ならない


def test_calendar():
    days = T.weekdays(dt.date(2024, 1, 4), 70)
    hol = {dt.date(2024, 1, 8), dt.date(2024, 2, 12), dt.date(2024, 2, 23), dt.date(2024, 3, 8), dt.date(2024, 3, 20)}
    tse = [d for d in days if d not in hol]                               # 3/8（第2金曜）を休みにして SQ を前の日へ
    cal = S.calendar_info(tse)
    D = lambda m, d: dt.date(2024, m, d)
    assert cal[D(1, 9)]["wd1"] and not cal[D(1, 9)]["wd0"]
    assert [d for d in tse if cal[d]["mf"] and d.month == 1] == [D(1, 4), D(1, 5), D(1, 9)]
    assert [d for d in tse if cal[d]["ml"] and d.month == 1] == [D(1, 29), D(1, 30), D(1, 31)]
    assert [d for d in tse if cal[d]["sq"]] == [D(1, 12), D(2, 9), D(3, 7)]                  # 3月は休みの前の営業日
    assert [d for d in tse if cal[d]["sqw"] and d.month == 1] == [D(1, 9), D(1, 10), D(1, 11)]
    assert [d for d in tse if cal[d]["sqw"] and d.month == 3] == [D(3, 4), D(3, 5), D(3, 6)]
    assert cal[D(1, 5)]["pre"] and cal[D(1, 9)]["post"] and not cal[D(1, 4)]["post"]       # 1つ目の日は前が分からない＝False
    assert cal[D(2, 22)]["pre"] and cal[D(2, 26)]["post"] and cal[D(3, 19)]["pre"] and cal[D(3, 21)]["post"]
    assert not cal[D(1, 12)]["pre"] and not cal[D(1, 15)]["post"]                          # ふつうの週末は連休ではない
    assert not cal[tse[-1]]["pre"]                                                         # 最後の日は次が分からない＝False


def test_contexts_use_only_earlier_days():
    days = T.weekdays(dt.date(2021, 1, 4), 75)
    rng = np.random.default_rng(3)
    shapes = []
    for _ in days:
        op = 30000 + rng.normal(0, 300)
        cl = op * (1 + rng.normal(0, 0.008))
        shapes.append((op, cl, max(op, cl) + 20 + abs(rng.normal(0, 150)), min(op, cl) - 20 - abs(rng.normal(0, 150))))
    have = [d for i, d in enumerate(days) if i != 10]                    # 11日目は値が無い
    B = shaped_bars(have, [s for i, s in enumerate(shapes) if i != 10])
    use = list(range(len(have)))
    mk = fake_mkt(dt.date(2020, 3, 2), days[-1])
    dates, xs = S.contexts(B, use, days, mk)
    sh = [s for i, s in enumerate(shapes) if i != 10]
    assert dates == have and "prev" not in xs[0]
    k = 5
    op, cl, hi, lw = sh[4]
    assert abs(xs[k]["prev"] - (cl / op - 1)) < 1e-9 and abs(xs[k]["closepos"] - (cl - lw) / (hi - lw)) < 1e-9
    assert "prev" not in xs[10] and "streak2" not in xs[10]              # 前の東証の日（11日目）が数える日でない
    assert "prev" in xs[11] and "streak2" not in xs[11]                  # 2つ前が数える日でない＝続けて上げ下げは見ない
    mv = [c / o - 1 for o, c, _, _ in sh]
    s2 = np.sign(mv[6]) if np.sign(mv[6]) == np.sign(mv[5]) else 0
    assert xs[7]["streak2"] == s2
    assert abs(xs[7]["ma5"] - (sh[7][0] / np.mean([s[1] for s in sh[2:7]]) - 1)) < 1e-9 and "ma20" not in xs[7]
    k = 40
    hh, ll = max(s[2] for s in sh[20:40]), min(s[3] for s in sh[20:40])
    want = 1 if sh[k][0] > hh else (-1 if sh[k][0] < ll else 0)
    assert xs[k]["hl20"] == want and "hl60" not in xs[k] and "ma60" not in xs[k]
    rg = [(s[2] - s[3]) / s[0] for s in sh]
    assert abs(xs[30]["range"] - rg[29] / np.median(rg[9:29])) < 1e-9 and "range" not in xs[20]
    # その日より後の値段を変えても、その日の材料は変わらない（その日の材料で使うその日の値は 9:00 の始値だけ）
    B2 = {f: (B[f].copy() if f != "dates" else B[f]) for f in B}
    for f in ("o", "h", "l", "c"):
        B2[f][41:] *= 1.05
    _, xs2 = S.contexts(B2, use, days, mk)
    same = lambda a, b: json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
    assert all(same(a, b) for a, b in zip(xs[:41], xs2[:41]))
    diff = {kk for kk in xs[41] if not same(xs[41][kk], xs2[41][kk])}
    assert diff and diff <= {"ma5", "ma20", "ma60", "hl20", "hl60"}, diff    # 41日目で変わるのは 9:00 の値と比べる材料だけ


def test_day_entries_follow_the_rules():
    o, h, lo, c, v = TE.one_day()
    x = {"cal": {"wd0": True, "mf": True, "sq": False}, "mkt": {"SOX": 0.015, "VIX": -0.07, "TNX": 0.06, "HSI": None},
         "prev": -0.007, "closepos": 0.9, "range": 0.5, "streak2": 1, "streak3": 0, "ma5": 0.03, "ma20": -0.01, "hl20": 1, "hl60": 0}
    ent = S.day_entries(o, h, lo, c, v, x)
    assert ent["KW0L"] == (0, 1) and ent["KW0S"] == (0, -1) and ent["KMFL"] == (0, 1) and "KW1L" not in ent and "KSQL" not in ent
    assert ent["PM00bo"] == (0, -1) and ent["PM05bo"] == (0, -1) and "PM10bo" not in ent
    assert ent["PM05do"] == (0, -1) and ent["PM05da"] == (0, 1) and "PM05uo" not in ent
    assert ent["PCHo"] == (0, 1) and ent["PCHa"] == (0, -1) and "PCLo" not in ent
    # 最初の30分の高値 30031（9:29）を終値で抜けるのは 9:30（30032）→ 9:31 に入る
    assert ent["PRNo"] == (31, 1) and ent["PRNa"] == (31, -1) and "PRWo" not in ent
    assert ent["PS2uo"] == (0, 1) and ent["PS2ua"] == (0, -1) and "PS2do" not in ent and not [k for k in ent if k.startswith("PS3")]
    assert ent["TM05D0o"] == (0, 1) and ent["TM05D2o"] == (0, 1) and ent["TM20D0o"] == (0, -1) and "TM20D2o" not in ent
    assert not [k for k in ent if k.startswith("TM60") or k.startswith("TH60")]
    assert ent["TH20bo"] == (0, 1) and ent["TH20uo"] == (0, 1) and "TH20do" not in ent and ent["TH20ba"] == (0, -1)
    assert ent["US00bo"] == (0, 1) and ent["US01bo"] == (0, 1) and "US02bo" not in ent
    assert ent["UV00bo"] == (0, -1) and ent["UV05do"] == (0, -1) and "UV05uo" not in ent and "UV10bo" not in ent
    assert ent["UT05bo"] == (0, 1) and "UT10bo" not in ent and not [k for k in ent if k.startswith("UH")]
    # 9:00 の足が動かない日は次に動いた足で入る・14:30 より後にしか動かない日は入らない
    o2, h2, lo2, c2, v2 = TE.one_day()
    v2[0], h2[0], lo2[0] = 0, o2[0], o2[0]
    assert S.day_entries(o2, h2, lo2, c2, v2, x)["KW0L"] == (1, 1)
    v3 = np.zeros(N.N_MIN)
    h3, l3 = o2.copy(), o2.copy()
    v3[340:] = 1
    assert S.day_entries(o2, h3, l3, c2, v3, x) == {}


def test_market_moves():
    rows = [(dt.date(2020, 12, 30), 1.00), (dt.date(2020, 12, 31), 1.07), (dt.date(2021, 1, 4), 1.05), (dt.date(2021, 1, 7), 1.10)]
    tokyo = [dt.date(2020, 12, 31), dt.date(2021, 1, 4), dt.date(2021, 1, 5), dt.date(2021, 1, 8), dt.date(2021, 1, 15)]
    d = S.last_changes(tokyo, rows, "diff")
    assert d[0] is None and abs(d[1] - 0.07) < 1e-12 and abs(d[2] + 0.02) < 1e-12 and abs(d[3] - 0.05) < 1e-12 and d[4] is None
    p = S.last_changes(tokyo, rows, "pct")
    assert abs(p[1] - 0.07) < 1e-12 and abs(p[3] - (1.10 / 1.05 - 1)) < 1e-12
    days = T.weekdays(dt.date(2021, 1, 4), 30)
    mk = fake_mkt(dt.date(2020, 3, 2), days[-1])
    B = T.fake_bars(days, seed=2)
    _, xs = S.contexts(B, list(range(30)), days, mk)
    assert S.mkt_problem(mk, xs) is None
    tenx = dict(mk, TNX=[(x, c * (10 if x >= dt.date(2020, 9, 1) else 1)) for x, c in mk["TNX"]])
    assert "倍" in S.mkt_problem(tenx, xs)                               # 途中で桁が変わった
    assert "中央値" in S.mkt_problem(dict(mk, VIX=[(x, c * 5) for x, c in mk["VIX"]]), xs)
    holed = [dict(x, mkt=dict(x["mkt"], HSI=None)) if i < 3 else x for i, x in enumerate(xs)]
    assert "値が無い日" in S.mkt_problem(mk, holed)
    assert "日しか無い" in S.mkt_problem(dict(mk, SOX=mk["SOX"][:150]), xs)
    flip = [dict(x, mkt=dict(x["mkt"])) for x in xs]
    flip[5]["mkt"]["VIX"] = -flip[5]["mkt"]["VIX"]
    assert S.ctx_sha(flip) != S.ctx_sha(xs) and S.ctx_sha([dict(x) for x in xs]) == S.ctx_sha(xs)


def test_simulate_records_each_day():
    days = T.weekdays(dt.date(2021, 1, 4), 70)
    B = TE.gapped_bars(days, seed=3)
    use = list(range(len(days)))
    dates, xs = S.contexts(B, use, days, fake_mkt(dt.date(2020, 3, 2), days[-1]))
    R = S.simulate(B, use, xs)
    seen = set()
    for di in (0, 1, 25, 64, 69):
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
    assert {"K", "P", "T", "U"} <= {S.RULES[[r[0] for r in S.RULES].index(n)][1] for n in seen}


def test_search_uses_the_nr5_rules():
    dates = T.weekdays(dt.date(2021, 1, 4), 1110)
    rng = np.random.default_rng(2)
    nd = len(dates)
    good = list(30 + rng.normal(0, 40, nd))
    early_bad = [(-30 if d < S.HALF else 60) + rng.normal(0, 40) for d in dates]
    spec = {("KW0L", "E0"): good, ("KW0L", "E3"): [p - 3 for p in good], ("PM00bo", "E1"): early_bad,
            ("UV05ba", "E4"): list(12 + rng.normal(0, 40, nd)), ("TH20uo", "E0"): list(1 + rng.normal(0, 40, nd))}
    R = {}
    for cid in S.CANDS:
        r = {"j": np.full(nd, -1), "x": np.full(nd, -1), "side": np.zeros(nd, int), "p": np.zeros(nd), "kind": np.full(nd, -1),
             "e": np.full(nd, 30000.0)}
        for di, p in enumerate(spec.get(cid, [None] * nd)):
            if p is not None:
                r["side"][di], r["p"][di], r["j"][di], r["x"][di], r["kind"][di] = 1, p, 0, 359, N.END_K
        R[cid] = r
    rows, picks = S.search(R, dates)
    assert rows[("KW0L", "E0")]["ok"] and not rows[("PM00bo", "E1")]["ok"] and not rows[("TH20uo", "E0")]["ok"]
    assert picks[0] == ("KW0L", "E0") and ("UV05ba", "E4") in picks and ("KW0L", "E3") not in picks
    conf = E.confirm(R, dates, picks)
    v = S.summary_verdict({"confirm": conf, "eligible": 3, "eligible_rules": 2}, "2026-12-10")
    assert v["status"] == "plus" and "KW0L-E0" in v["reason"] and "912通り" in v["reason"]
    v0 = S.summary_verdict({"confirm": [], "eligible": 0, "eligible_rules": 0}, "2026-12-10")
    assert v0["status"] == "stop" and "確かめる期間は使っていない" in v0["reason"]


def test_confirm_period_does_not_change_the_choice():
    """確かめる期間の値動きをまるごと入れ替えても、探す期間の数字と選ぶものは同じ"""
    days = T.weekdays(dt.date(2021, 1, 4), 110)
    mk = fake_mkt(dt.date(2020, 3, 2), days[-1])
    with short_periods(days[80], days[40], 10):
        B1 = TE.gapped_bars(days, seed=21)
        B2 = TE.gapped_bars(days, seed=22)
        for f in ("o", "h", "l", "c", "v"):
            B2[f][:80] = B1[f][:80]
        use = list(range(len(days)))
        out = []
        for B in (B1, B2):
            dates, xs = S.contexts(B, use, days, mk)
            out.append(S.search(S.simulate(B, use, xs), dates))
        assert out[0][1] == out[1][1] and out[0][1], "選ぶものが変わった（または何も選ばない作り物）"
        for cid in S.CANDS:
            assert out[0][0][cid]["s"] == out[1][0][cid]["s"] and out[0][0][cid]["ok"] == out[1][0][cid]["ok"]


def _prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## NR6（2026-12-10 登録）\n道具の指紋 `{S.code_sha()[:12]}`\n")


def test_check_then_run_once_and_outputs():
    days = T.weekdays(dt.date(2021, 1, 4), 90)
    B = TE.gapped_bars(days, seed=11)
    mk = fake_mkt(dt.date(2020, 3, 2), days[-1])
    with short_periods(days[60], days[30], 10), tempfile.TemporaryDirectory() as tmp:
        _prereg(tmp)
        oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
        chart = []
        kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None, chart=chart.append)
        try:
            S.evaluate("run", B, days, mk, **kw)
            raise AssertionError("check より先に数えた")
        except SystemExit:
            pass
        d = S.evaluate("check", B, days, mk, **kw)
        assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d and not chart
        sc = d["search_counts"]
        assert sc["rules"] == 152 and sc["candidates"] == 912 and sc["days_search"] == 60 and sc["days_confirm"] == 30
        mondays = sum(1 for x in days[:60] if x.weekday() == 0)
        assert sc["per_rule"]["KW0L"] == {"search": mondays, "confirm": sum(1 for x in days[60:] if x.weekday() == 0)}
        assert sc["no_prev"] == 1 and set(sc["mkt_missing"]) == {"SOX", "VIX", "TNX", "HSI"}
        text = open(om, encoding="utf-8").read()
        assert "費用後（円）" not in text and "| KW0L |" in text
        moved = dict(mk, SOX=[(x, c * (0.9 if x == dt.date(2021, 2, 10) else 1.0)) for x, c in mk["SOX"]])
        try:
            S.evaluate("run", B, days, moved, **kw)
            raise AssertionError("材料が変わったのに数えた")
        except SystemExit as e:
            assert "材料" in str(e)
        d = S.evaluate("run", B, days, mk, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        assert d["stage"] == "done", d.get("note")
        res = d["result"]
        assert len(res["search"]) == 912 and 0 < len(res["picks"]) <= 5 and len(res["confirm"]) == len(res["picks"])
        assert d["unit"] == "pct" and d["verdicts"]["Q1"]["status"] in ("stop", "plus")
        aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
        assert aud["NR6"]["passed"] and aud["NR6"]["n_rows"] > 20
        md = open(om, encoding="utf-8").read()
        assert "確かめる期間" in md and "投資助言ではありません" in md and "材料ごと" in md
        picks = [json.loads(x[len("CHART_PICK "):]) for x in chart if x.startswith("CHART_PICK ")]
        assert len(picks) == len(res["picks"]) and all(len(p["side"]) == 90 for p in picks)
        try:
            S.evaluate("run", B, days, mk, **kw)
            raise AssertionError("2回数えた")
        except SystemExit:
            pass


def test_stopped_audit_leaves_no_chart_lines():
    days = T.weekdays(dt.date(2021, 1, 4), 90)
    B = TE.gapped_bars(days, seed=11)
    mk = fake_mkt(dt.date(2020, 3, 2), days[-1])
    real = S.audit_rows
    with short_periods(days[60], days[30], 10), tempfile.TemporaryDirectory() as tmp:
        _prereg(tmp)
        chart = []
        kw = dict(root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"), log=lambda s: None,
                  chart=chart.append)
        S.evaluate("check", B, days, mk, **kw)
        S.audit_rows = lambda *a: [dict(x, r=-9.0, stop_price=x["entry_price"]) for x in real(*a)]
        try:
            d = S.evaluate("run", B, days, mk, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        finally:
            S.audit_rows = real
        assert d["stage"] == "audit_stopped" and "A2" in d["note"] and "result" not in d and not chart


def test_audit_rows():
    days = T.weekdays(dt.date(2021, 1, 4), 5)
    B = TE.gapped_bars(days, seed=3)
    use = list(range(5))
    _, xs = S.contexts(B, use, days, fake_mkt(dt.date(2020, 3, 2), days[-1]))
    R = S.simulate(B, use, xs)
    rows = S.audit_rows(B, use, [("KW0L", "E0"), ("KW1S", "E3")], R)
    assert {r["symbol"] for r in rows} == {"JPN225-KW0L-E0", "JPN225-KW1S-E3"} and len(rows) == 2
    assert {r["study"] for r in rows} == {"NR6"}
    for r in rows:
        assert ("r" in r) == r["symbol"].endswith("-E3")


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-entry-search2.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "python -u nikkei_entry_search2.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_entry_search2.py" in wf and "verified_list.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf
    assert "git add nikkei-entry-search2.json nikkei-entry-search2.md" in wf and "schedule" not in wf
    import check_site_consistency as C
    assert {"nikkei-entry-search2.json", "nikkei-entry-search2.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-entry-search2.json" and s[2] == "NR6" for s in V.SOURCES)
    assert "nikkei-entry-search2.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
