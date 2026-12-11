# -*- coding: utf-8 -*-
"""NR9（nikkei_entry_search5.py）のテスト。2026-12-12 新設。値動きは作り物。

確かめること＝①入口 42通り × 出口 5通り＝210通り・NR5〜NR8 の入口と名前が重ならない ②持てる晩＝次の東証の日が次の暦の日で、
その日も数える日（週末・連休・次の日が欠け・最後の日は持たない）③入口ごとの向き（その日の動き・引け前1時間・引けの位置・窓・曜日・毎晩）
④入る値（14:59 の終値・14:30 以降の最初の動いた足の始値）⑤出口（次の日の 9:00 の始値・10:00・11:30・15:00・損切り 1％＝触れたら線・
飛び越えたら始値）⑥選び方＝150回以上・費用後プラス・3つの2年どれもプラス・上位5つ ⑦check → run を1回だけ・暦が変わったら数えない
⑧候補が無ければ stop ⑨点検で止まったら図用の数字を出さない ⑩点検の形 ⑪前向き（NR9F）の決まり・登録。

実行:  python tests/test_nikkei_entry_search5.py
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
import nikkei_entry_search4 as S4  # noqa: E402
import nikkei_entry_search5 as S  # noqa: E402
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


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR9 日経225" in text
    sec = text.split("## NR9 日経225")[1].split("\n## ")[0]
    assert S.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert S.CODE_FILES == ("nikkei_entry_search5.py",) + S4.CODE_FILES
    assert (S.COST, S.COST_READ, S.TOP, S.MIN_N, S.H_ENTRY, S.LAST_HOUR) == (14.0, (0.0, 8.0, 20.0), 5, 150, 330, 300)
    assert (S.DAY_MOVES, S.LAST_MOVES, S.POS_ZONE, S.GAP_MOVES, S.SL_NIGHT) == ((0.0, 0.005, 0.01), (0.0, 0.003), 0.2, (0.0, 0.005), 0.01)
    assert S.EXITS == (("X0", 0, None), ("X1", 60, None), ("X2", 150, None), ("X3", 360, None), ("X4", 360, 0.01))
    assert [b[2] for b in S.BLOCKS] == ["2021〜22", "2023〜24", "2025〜26"]
    assert (S.FWD_ARMS, S.FWD_GOAL_N, S.FWD_YEARS, S.FWD_MIN_N, S.FWD_CHECKS) == (5, 200, 3, 60, (50, 100, 150))
    assert abs(S.FWD_ALPHA - 0.01) < 1e-12 and S.FWD_Z == 2.3263 and S.FWD_STOP_Z == 1.959964
    for w in ("2021", "2026", "42", "210", "上位5", "150回", "2021〜22", "2023〜24", "2025〜26", "NR9F", "200回", "3年", "0.05÷5",
              "前向き", "週末", "連休", "14円", "14:59", "14:30", "損切り 1％", "毎晩", "曜日", "窓", "夜", "A6", "A7", "金曜"):
        assert w in sec, w


def test_rule_list():
    names = [r[0] for r in S.RULES]
    assert len(names) == 42 == len(set(names)) and len(S.CANDS) == 210
    fam = {}
    for _, f, _ in S.RULES:
        fam[f] = fam.get(f, 0) + 1
    assert fam == {"O": 4, "D": 18, "L": 4, "K": 4, "G": 4, "W": 8}
    assert all(n[0] == f for n, f, _ in S.RULES) and set(fam) == set(S.FAMILY_JA)
    old = set()
    for m in (E, S2, S3, S4):
        old |= {r[0] for r in m.RULES}
    assert not set(names) & old


def test_pairs_skip_weekends_holidays_and_missing_days():
    D = lambda m, d: dt.date(2024, m, d)
    tse = [D(4, 25), D(4, 26), D(4, 30), D(5, 1), D(5, 2), D(5, 7), D(5, 8), D(5, 9), D(5, 10)]   # 4/29・5/3〜5/6 は休み
    have = [d for d in tse if d != D(5, 8)]                                                       # 5/8 は数える日でない
    pr = S.pairs(have, tse)
    got = {d: (have[a] if a is not None else None, w, have[p] if p is not None else None) for d, (a, w, p) in zip(have, pr)}
    assert got[D(4, 25)] == (D(4, 26), "", None)
    assert got[D(4, 26)] == (None, "weekend", D(4, 25))                    # 金曜
    assert got[D(4, 30)] == (D(5, 1), "", D(4, 26))
    assert got[D(5, 2)] == (None, "holiday", D(5, 1))                      # 木曜でも次の日が休み
    assert got[D(5, 7)] == (None, "next_missing", D(5, 2))                 # 次の日が数える日でない
    assert got[D(5, 9)] == (D(5, 10), "", None)                            # 前の東証の日（5/8）が数える日でない
    assert got[D(5, 10)] == (None, "end", D(5, 9))                         # 並びの最後＝次の日が分からない
    tail = S.pairs([D(5, 9)], [D(5, 9)])
    assert tail == [(None, "end", None)]
    assert S.ctx_sha(have, pr) != S.ctx_sha(have, S.pairs(have, tse[:-1]))


def _st(op, cl, hi, lo, last=0.0):
    return {"op": op, "cl": cl, "hi": hi, "lo": lo, "mor": 0.0, "aft": 0.0, "last": last}


def test_day_entries_follow_the_rules():
    thu = dt.date(2024, 5, 9)
    st = _st(30000.0, 30200.0, 30230.0, 29900.0, last=0.004)               # +0.67%・引けは値幅の上（0.909）・引け前 +0.4%
    prev = _st(29700.0, 29800.0, 29900.0, 29600.0)                          # 窓 +0.67%
    x = S.day_entries(st, prev, thu)
    assert x["OCL"] == (1, "C") and x["OCS"] == (-1, "C") and x["OHL"] == (1, "H") and x["OHS"] == (-1, "H")
    assert x["D00bo"] == (1, "C") and x["D00ba"] == (-1, "C") and x["D05uo"] == (1, "C") and x["D05ua"] == (-1, "C")
    assert "D05do" not in x and "D10bo" not in x and "D00do" not in x
    assert x["L00o"] == (1, "C") and x["L03a"] == (-1, "C")
    assert x["KTo"] == (1, "C") and x["KTa"] == (-1, "C") and "KBo" not in x and "KBa" not in x
    assert x["G00o"] == (1, "C") and x["G05a"] == (-1, "C")
    assert x["W4L"] == (1, "C") and x["W4S"] == (-1, "C") and "W1L" not in x
    assert len(x) == 4 + 8 + 4 + 2 + 4 + 2
    dn = S.day_entries(_st(30000.0, 29650.0, 30010.0, 29640.0, last=-0.002), None, dt.date(2024, 5, 6))   # −1.17%・下の端・前の日なし
    assert dn["D10bo"] == (-1, "C") and dn["D10da"] == (1, "C") and dn["KBo"] == (-1, "C") and dn["KBa"] == (1, "C")
    assert dn["L00o"] == (-1, "C") and "L03o" not in dn and not any(k.startswith("G") for k in dn) and dn["W1S"] == (-1, "C")
    flat = S.day_entries(_st(30000.0, 30000.0, 30000.0, 30000.0), prev, thu)   # 動きが0・値幅が0
    assert not any(k[0] in "DKL" for k in flat)
    edge = S.day_entries(_st(30000.0, 30100.0, 30100.0, 29600.0), None, thu)   # 引けの位置ちょうど 0.8 は上の 20％
    assert "KTo" in edge and "KBo" not in edge


def _day(f):
    """値が f(i) の1分足（i＝9:00 からの分）・高値＝値＋1・安値＝値−1"""
    o = np.array([float(f(i)) for i in range(N.N_MIN)])
    return o, o + 1.0, o - 1.0, o.copy(), np.ones(N.N_MIN)


def test_entry_price_and_night_exits():
    o, h, lo, c, v = _day(lambda i: 30000 + i)
    assert S.entry_price(o, h, lo, c, v, "C") == c[-1] == 30359.0 and S.entry_price(o, h, lo, c, v, "H") == 30330.0
    v2, h2, l2 = v.copy(), h.copy(), lo.copy()
    v2[330:340] = 0
    h2[330:340] = l2[330:340] = o[330:340]
    assert S.entry_price(o, h2, l2, c, v2, "H") == 30340.0                   # 14:30 の足が動いていなければ次に動いた足
    e = 30000.0
    o2, h2, l2, c2, v2 = _day(lambda i: 30100 + i)
    ex = S.night_exits(o2, h2, l2, c2, v2, e, 1)
    assert ex[0] == (0, 100.0, N.END_K) and ex[1] == (59, 159.0, N.END_K) and ex[2] == (149, 249.0, N.END_K)
    assert ex[3] == (359, 459.0, N.END_K) and ex[4] == (359, 459.0, N.END_K)
    assert [x[1] for x in S.night_exits(o2, h2, l2, c2, v2, e, -1)] == [-100.0, -159.0, -249.0, -459.0, -300.0]
    assert S.night_exits(o2, h2, l2, c2, v2, e, -1)[4] == (199, -300.0, N.SL_K)             # 売り：高値が 30300 に触れた足
    o3, h3, l3, c3, v3 = _day(lambda i: 29800 - i)                         # 買い：始値で 1％ の線（29700）の上・99分目に触れる
    ex = S.night_exits(o3, h3, l3, c3, v3, e, 1)
    assert ex[4] == (99, -300.0, N.SL_K) and ex[0] == (0, -200.0, N.END_K)
    o4, h4, l4, c4, v4 = _day(lambda i: 29500 + i)                         # 買い：9:00 の始値が線より下＝始値で切る
    assert S.night_exits(o4, h4, l4, c4, v4, e, 1)[4] == (0, -500.0, N.SL_K)
    assert S.night_exits(o4, h4, l4, c4, v4, e, -1)[4] == (359, 141.0, N.END_K)   # 売りは線（30300）に届かない
    v5, h5, l5 = v2.copy(), h2.copy(), l2.copy()
    v5[:70] = 0
    h5[:70] = l5[:70] = o2[:70]
    ex = S.night_exits(o2, h5, l5, c2, v5, e, 1)                            # 10:10 まで動いた足が無い＝10:00 もその日の最初の値
    assert ex[0] == (70, 170.0, N.END_K) and ex[1] == (70, 170.0, N.END_K) and ex[2] == (149, 249.0, N.END_K)


def test_simulate_holds_one_night_only():
    days = T.weekdays(dt.date(2024, 1, 1), 15)                             # 1/1（月）〜1/19（金）
    tse = [d for d in days if d != dt.date(2024, 1, 10)]                    # 1/10（水）は休み
    B = TE.gapped_bars(tse, seed=5)
    use = list(range(len(tse)))
    R, dates, pr = S.simulate(B, use, tse)
    r = R[("OCL", "X3")]
    held = [d for d, s in zip(dates, r["side"]) if s]
    assert held == [d for d in tse if d.weekday() < 4 and d != dt.date(2024, 1, 9) and d != tse[-1]]
    for di in np.nonzero(r["side"])[0]:
        k, k2 = use[di], use[pr[di][0]]
        assert r["e"][di] == B["c"][k][-1] and abs(r["p"][di] - (B["c"][k2][-1] - B["c"][k][-1])) < 1e-9 and r["t"][di] == 0
    h = R[("OHS", "X0")]
    di = int(np.nonzero(h["side"])[0][0])
    assert h["side"][di] == -1 and h["t"][di] == 1 and h["e"][di] == B["o"][use[di]][330]
    assert abs(h["p"][di] - (h["e"][di] - B["o"][use[pr[di][0]]][0])) < 1e-9
    w = R[("W2L", "X0")]
    assert [d.weekday() for d, s in zip(dates, w["side"]) if s] == [1] * sum(1 for d in held if d.weekday() == 1)


def _blank_R(nd):
    return {cid: {"side": np.zeros(nd, int), "p": np.zeros(nd), "e": np.full(nd, 30000.0), "x": np.full(nd, -1),
                  "kind": np.full(nd, -1), "t": np.zeros(nd, int)} for cid in S.CANDS}


def test_search_needs_every_block_positive():
    dates = T.weekdays(dt.date(2021, 1, 4), 1500)
    rng = np.random.default_rng(2)
    nd = len(dates)
    R = _blank_R(nd)
    good = list(40 + rng.normal(0, 40, nd))
    spec = {("W2L", "X0"): good, ("W2L", "X3"): [p - 3 for p in good],
            ("D05ua", "X1"): [(70 if d < dt.date(2025, 1, 1) else -30) + rng.normal(0, 40) for d in dates],
            ("KTo", "X4"): list(22 + rng.normal(0, 40, nd)), ("OCL", "X0"): list(10 + rng.normal(0, 40, nd)),
            ("G05o", "X2"): list(90 + rng.normal(0, 40, 140)) + [None] * (nd - 140)}
    for cid, ps in spec.items():
        r = R[cid]
        for di, p in enumerate(ps):
            if p is not None:
                r["side"][di], r["p"][di], r["x"][di], r["kind"][di] = 1, p, 0, N.END_K
    rows, picks = S.search(R, dates)
    assert rows[("W2L", "X0")]["ok"] and not rows[("D05ua", "X1")]["ok"] and not rows[("OCL", "X0")]["ok"]   # 10−14＜0
    assert not rows[("G05o", "X2")]["ok"]                                  # 140回＜150回
    assert picks[0] == ("W2L", "X0") and ("KTo", "X4") in picks and len(picks) == 2
    r4 = R[("KTo", "X4")]
    r4["kind"][:3], r4["p"][:3] = N.SL_K, [-300.0, -900.0, -1500.0]          # 1％ ちょうど・窓で 3％・5％
    det = S.pick_detail(R, dates, picks)
    k = [x["rule"] for x in det].index("KTo")
    assert det[k]["gap_sl"] == 2 and abs(det[k]["worst"] - (-1514.0 / 30000 * 100)) < 1e-9
    assert det[0]["rule"] == "W2L" and abs(det[0]["years_to_goal"] - 200 / det[0]["per_year"]) < 1e-9
    assert abs(det[0]["cost0"]["yen"] - det[0]["s"]["yen"] - 14.0) < 1e-9 and abs(det[0]["cost20"]["yen"] - det[0]["s"]["yen"] + 6.0) < 1e-9
    mu = float(np.mean(np.array(spec[("OCL", "X0")]) / 30000 * 100))      # 毎晩の買いの平均（相場の上げの分）
    want = float(np.mean(np.array(good) / 30000 * 100)) - mu
    assert det[0]["buy"] == nd and det[0]["sell"] == 0 and abs(det[0]["vs_buy"] - want) < 1e-9
    R[("W2L", "X0")]["side"][: nd // 2] = -1                               # 半分が売りなら上げの分は打ち消し合う
    assert abs(S.pick_detail(R, dates, [("W2L", "X0")])[0]["vs_buy"] - (float(np.mean(np.array(good) / 30000 * 100)) - mu * (nd % 2) / nd)) < 1e-9
    R[("OCL", "X0")]["side"][:] = 0
    assert S.pick_detail(R, dates, [("W2L", "X0")])[0]["vs_buy"] is None


def drift_bars(days, seed=11):
    """夜の間に平均 +0.4％ 上がる作り物（窓のばらつき 0.4％）＝毎晩の買いが費用を越える"""
    B = T.fake_bars(days, seed=seed)
    rng = np.random.default_rng(seed + 200)
    for k in range(1, len(days)):
        prev = B["c"][k - 1][-1]
        g = prev * (0.004 + rng.normal(0, 0.004)) + (prev - B["o"][k][0])
        for f in ("o", "h", "l", "c"):
            B[f][k] = B[f][k] + g
    return B


def three_blocks():
    return T.weekdays(dt.date(2021, 3, 1), 40) + T.weekdays(dt.date(2023, 3, 1), 40) + T.weekdays(dt.date(2025, 3, 3), 40)


def _prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## NR9（2026-12-12 登録）\n道具の指紋 `{S.code_sha()[:12]}`\n")


def test_check_then_run_once_and_outputs():
    days = three_blocks()
    B = drift_bars(days)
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
        nights = sum(1 for a, b in zip(days, days[1:]) if (b - a).days == 1)
        assert sc["rules"] == 42 and sc["candidates"] == 210 and sc["days"] == 120 and sc["nights"] == nights
        assert sc["per_rule"]["OCL"]["all"] == nights and sc["no_night"]["weekend"] == sum(1 for x in days[:-1] if x.weekday() == 4)
        assert sum(sc["no_night"].values()) + nights == 120 and sc["no_prev"] == 1
        text = open(om, encoding="utf-8").read()
        assert "費用後（円）" not in text and "| OCL |" in text and "持てる晩" in text
        try:
            S.evaluate("run", B, days[:-3] + [days[-1] + dt.timedelta(days=7)], **kw)
            raise AssertionError("暦が変わったのに数えた")
        except SystemExit as e:
            assert "暦" in str(e) or "check" in str(e)
        d = S.evaluate("run", B, days, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        assert d["stage"] == "done", d.get("note")
        res = d["result"]
        assert len(res["search"]) == 210 and 0 < len(res["picks"]) <= 5 and len(res["detail"]) == len(res["picks"])
        assert "verdicts" not in d
        aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
        assert aud["NR9"]["passed"] and aud["NR9"]["n_rows"] > 20
        md = open(om, encoding="utf-8").read()
        assert "選んだ候補" in md and "投資助言ではありません" in md and "材料ごと" in md and "NR9F" in md and "毎晩の買いとの差" in md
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
        kw = dict(root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"), log=lambda s: None, chart=[].append)
        S.evaluate("check", B, days, **kw)
        d = S.evaluate("run", B, days, **kw)
        assert d["stage"] == "done" and d["result"]["picks"] == [] and d["verdicts"]["Q1"]["status"] == "stop"
        assert "前向きは始めない" in d["verdicts"]["Q1"]["reason"]


def test_stopped_audit_leaves_no_chart_lines():
    days = three_blocks()
    B = drift_bars(days)
    real = S.audit_rows
    with short_min(10), tempfile.TemporaryDirectory() as tmp:
        _prereg(tmp)
        chart = []
        kw = dict(root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"), log=lambda s: None, chart=chart.append)
        S.evaluate("check", B, days, **kw)
        S.audit_rows = lambda *a: [dict(x, exit_time=x["entry_time"].replace("T15:00", "T08:00")) for x in real(*a)]
        try:
            d = S.evaluate("run", B, days, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
        finally:
            S.audit_rows = real
        assert d["stage"] == "audit_stopped" and "A1" in d["note"] and "result" not in d and not chart


def test_audit_rows():
    days = T.weekdays(dt.date(2024, 1, 1), 10)
    B = TE.gapped_bars(days, seed=3)
    use = list(range(10))
    R, dates, pr = S.simulate(B, use, days)
    rows = S.audit_rows(dates, pr, [("OCL", "X0"), ("OHS", "X4"), ("W3L", "X2")], R)
    n = sum(1 for d in days[:-1] if d.weekday() < 4)
    assert len(rows) == 2 * n + 2 and {r["study"] for r in rows} == {"NR9"} and {r["period"] for r in rows} == {"探す"}
    ocl = [r for r in rows if r["symbol"] == "JPN225-OCL-X0"]
    assert {r["entry_time"][11:16] for r in ocl} == {"15:00"} and {r["exit_time"][11:16] for r in ocl} == {"09:00"}
    assert all(r["exit_time"][:10] > r["entry_time"][:10] for r in rows)
    assert {r["entry_time"][11:16] for r in rows if "OHS" in r["symbol"]} == {"14:30"}
    assert {r["exit_time"][11:16] for r in rows if "W3L" in r["symbol"]} == {"11:30"}
    for r in rows:                                                          # X4 の損切りは夜に置かない＝点検 A2 に r を渡さない（追記①）
        assert "r" not in r and "stop_price" not in r and abs(r["gross"] - r["cost"] - r["net"]) < 1e-6
        assert abs(r["cost"] - 14.0 / r["entry_price"] * 100) < 1e-6


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-entry-search5.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "python -u nikkei_entry_search5.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_entry_search5.py" in wf and "verified_list.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf
    assert "git add nikkei-entry-search5.json nikkei-entry-search5.md" in wf and "schedule" not in wf
    import check_site_consistency as C
    assert {"nikkei-entry-search5.json", "nikkei-entry-search5.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-entry-search5.json" and s[2] == "NR9" for s in V.SOURCES)
    assert "nikkei-entry-search5.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
