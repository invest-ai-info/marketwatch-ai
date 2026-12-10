# -*- coding: utf-8 -*-
"""NR5（nikkei_entry_search.py）のテスト。2026-12-10 新設。値動きも前の晩の値も作り物。

確かめること＝①入口 138通り × 出口 6通り＝828通り ②手で作った1日で、入口ごとの入る足と向きが決まりどおり
③出口は NR2 の部品（W.trade）と同じ数字 ④前の晩の値＝その日より前の最後の日・古すぎる値は使わない
⑤選び方（回数・費用後・前半も後半もプラス・入口ごとにいちばん良い出口・上位5つ）
⑥**確かめる期間の値動きを変えても、選ぶものは1つも変わらない**（確かめる期間を選びに使っていない）
⑦check → run を1回だけ・前の晩の値が変わったら数えない ⑧登録。

実行:  python tests/test_nikkei_entry_search.py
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
import nikkei_entry_search as E  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402


def fake_ny(first, last, seed=7):
    """作り物のダウ・ナスダック・ドル円（平日だけ）"""
    rng = np.random.default_rng(seed)
    out = {}
    for key, start, sd in (("DJI", 30000.0, 0.01), ("IXIC", 13000.0, 0.012), ("USDJPY", 110.0, 0.005)):
        rows, d, c = [], first, start
        while d <= last:
            if d.weekday() < 5:
                c *= 1 + rng.normal(0, sd)
                rows.append((d, round(c, 4)))
            d += dt.timedelta(days=1)
        out[key] = rows
    return out


def gapped_bars(days, seed=1):
    """T.fake_bars に日ごとの窓（±0.8％ほど）を足す"""
    B = T.fake_bars(days, seed=seed)
    rng = np.random.default_rng(seed + 100)
    for k in range(1, len(days)):
        g = B["c"][k - 1][-1] * rng.normal(0, 0.008) + (B["c"][k - 1][-1] - B["o"][k][0])
        for f in ("o", "h", "l", "c"):
            B[f][k] = B[f][k] + g
    return B


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR5 日経225" in text
    sec = text.split("## NR5 日経225")[1]
    assert E.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert E.CODE_FILES == ("nikkei_entry_search.py", "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert (E.SPLIT, E.HALF) == (dt.date(2025, 1, 1), dt.date(2023, 1, 1))
    assert (E.COST, E.MIN_N, E.MIN_N_CONF, E.TOP, E.MAX_AGE, E.LAST_ENTRY) == (6.0, 100, 30, 5, 5, 330)
    assert abs(E.ALPHA_CONF - 0.01) < 1e-12 and E.COST_READ == (0.0, 6.0, 11.0) and E.COST == N.COST
    for w in ("2021", "2024", "2025", "2026", "1日1回", "138", "828", "上位5", "0.05÷5", "前半", "後半", "14:30", "^DJI", "^IXIC",
              "JPY=X", "5日", "A6", "A7", "数えずに"):
        assert w in sec, w


def test_rule_list():
    names = [r[0] for r in E.RULES]
    assert len(names) == 138 == len(set(names))
    fam = {}
    for _, f, _ in E.RULES:
        fam[f] = fam.get(f, 0) + 1
    assert fam == {"A": 24, "B": 18, "O": 6, "C": 54, "D": 36}
    assert len(E.CANDS) == 828 == len(set(E.CANDS))
    assert all("-" not in n for n in names)
    assert [e[0] for e in E.EXITS] == ["E0", "E1", "E2", "E3", "E4", "E5"]


def one_day():
    """手で作った1日：9:00〜9:14 は 30000 の上下 10円、9:20 の終値で高値を抜ける、9:40 は値が動かない足"""
    n = N.N_MIN
    o = np.full(n, 30000.0)
    h, lo, c, v = o + 5, o - 5, o.copy(), np.ones(n)
    h[3], lo[7] = 30010.0, 29990.0                    # 最初の15分の高値 30010・安値 29990
    for t in range(15, n):
        o[t] = 30000.0 + (t - 15) * 2.0
        c[t] = o[t] + 2.0
        h[t], lo[t] = max(o[t], c[t]) + 1, min(o[t], c[t]) - 1
    h[40] = lo[40] = o[40] = c[40] = o[40]
    v[40] = 0                                         # 9:40 は値が動かない＝次の足で入る
    return o, h, lo, c, v


def test_day_entries_follow_the_rules():
    o, h, lo, c, v = one_day()
    ny = {"DJI": 0.006, "IXIC": -0.002, "USDJPY": None}
    ent = E.day_entries(o, h, lo, c, v, 29700.0, ny)              # 朝の窓 +1.01％
    assert ent["A000L"] == (0, 1) and ent["A030S"] == (30, -1) and ent["A330L"] == (330, 1)
    assert "A000S" in ent and len([k for k in ent if k[0] == "A"]) == 24
    assert ent["B10uo"] == (0, 1) and ent["B10ua"] == (0, -1) and ent["B00bo"] == (0, 1) and ent["B05bo"] == (0, 1)
    assert not [k for k in ent if k.startswith("B") and k[3] == "d"]      # 上げた窓に「下げた日だけ」は入らない
    # 寄りのレンジ：最初の15分の高値 30010 を終値で抜けるのは 9:19（30000+4*2+2=30010 → 抜けない）→ 9:20（30012）→ 9:21 に入る
    assert ent["O15o"] == (21, 1) and ent["O15a"] == (21, -1)
    assert ent["O30o"][1] == 1 and ent["O30o"][0] > 30
    # 前の晩：ダウ +0.6％ → 0.5％超は入る・1％超は入らない／ナスダック −0.2％ → 0％の下げだけ／ドル円は値が無い＝入らない
    assert ent["CD05uo"] == (0, 1) and ent["CD05ba"] == (0, -1) and "CD10bo" not in ent and "CD00do" not in ent
    assert ent["CI00do"] == (0, -1) and ent["CI00da"] == (0, 1) and "CI05bo" not in ent
    assert not [k for k in ent if k.startswith("CU")]
    # 直近の勢い：9:30 の始値 30030 と 9:00 の 30000＝+0.1％ → 0.3％超は入らない
    assert ent["D030L30M0o"] == (30, 1) and ent["D030L30M0a"] == (30, -1) and "D030L30M3o" not in ent
    assert ent["D240L60M3o"] == (240, 1)                         # 30330→30450（+0.4％）
    # 9:40 の足は動かない＝9:40 に入る入口は無いが、A の時刻は 30分ごとなので 9:30・10:00 を見る
    o2, h2, lo2, c2, v2 = one_day()
    v2[30] = 0
    h2[30] = lo2[30] = c2[30] = o2[30]
    assert E.day_entries(o2, h2, lo2, c2, v2, None, {})["A030L"] == (31, 1)   # 動かない足の番なら次に動いた足
    assert not [k for k in E.day_entries(o2, h2, lo2, c2, v2, None, {}) if k.startswith("B")]   # 前の日の終値が無い＝窓は見ない


def test_no_entry_after_last_entry_bar():
    o, h, lo, c, v = one_day()
    for t in range(300, N.N_MIN):                     # 14:00 から先は動かない足だけ
        v[t] = 0
        h[t] = lo[t] = c[t] = o[t]
    ent = E.day_entries(o, h, lo, c, v, None, {})
    assert "A330L" not in ent and "A300L" not in ent and all(j <= E.LAST_ENTRY for j, _ in ent.values())


def test_exits_match_the_width_lab():
    days = T.weekdays(dt.date(2021, 1, 4), 3)
    B = T.fake_bars(days, seed=4)
    for k in range(3):
        o, h, lo, c = B["o"][k], B["h"][k], B["l"][k], B["c"][k]
        for j in (0, 45, 200, 330):
            for s in (1, -1):
                got = E.exit_all(o, h, lo, c, j, s)
                e = o[j]
                for (name, tp, sl), (x, p, kind) in zip(E.EXITS, got):
                    ref = W.trade(o, h, lo, c, j, s, e * tp if tp else E.BIG, e * sl if sl else E.BIG)
                    assert (x, kind) == (ref[0], ref[2]) and abs(p - ref[1]) < 1e-9, name
                assert got[0][2] == N.END_K and got[0][0] == N.N_MIN - 1                  # E0＝15時まで持つ
                assert abs(got[0][1] - s * (c[-1] - e)) < 1e-9
                assert got[5][2] in (N.SL_K, N.END_K)                                     # E5＝利確なし


def test_last_moves_use_the_last_day_before_tokyo():
    rows = [(dt.date(2020, 12, 30), 100.0), (dt.date(2020, 12, 31), 101.0), (dt.date(2021, 1, 4), 100.0),
            (dt.date(2021, 1, 7), 102.0)]
    tokyo = [dt.date(2020, 12, 31), dt.date(2021, 1, 4), dt.date(2021, 1, 5), dt.date(2021, 1, 8), dt.date(2021, 1, 15)]
    m = E.last_moves(tokyo, rows)
    assert m[0] is None                                           # 12-31 より前の変化が無い
    assert abs(m[1] - 0.01) < 1e-12                               # 1-4 の東京＝12-31 の晩
    assert abs(m[2] - (100 / 101 - 1)) < 1e-12                    # 1-5 の東京＝1-4 の晩
    assert abs(m[3] - 0.02) < 1e-12                               # 1-8 の東京＝1-7 の晩（東京の同じ日の晩は使わない）
    assert m[4] is None                                           # 8日前＝古すぎる


def test_ny_problem_and_sha():
    days = T.weekdays(dt.date(2021, 1, 4), 30)
    raw = fake_ny(dt.date(2020, 3, 2), days[-1])
    nyd = [{k: v for k, v in zip([x[0] for x in E.NY], vals)} for vals in
           zip(*[E.last_moves(days, raw[x[0]]) for x in E.NY])]
    assert E.ny_problem(raw, nyd) is None
    assert "中央値" in E.ny_problem(dict(raw, USDJPY=[(d, c * 10) for d, c in raw["USDJPY"]]), nyd)
    holed = [dict(x, DJI=None) if i < 3 else x for i, x in enumerate(nyd)]
    assert "値が無い日" in E.ny_problem(raw, holed)
    flip = [dict(x) for x in nyd]
    flip[5]["IXIC"] = -flip[5]["IXIC"]
    assert E.ny_sha(flip) != E.ny_sha(nyd) and E.ny_sha([dict(x) for x in nyd]) == E.ny_sha(nyd)


def test_simulate_records_each_day():
    days = T.weekdays(dt.date(2021, 1, 4), 6)
    B = gapped_bars(days, seed=3)
    use = list(range(len(days)))
    pcs = E.prev_closes(B, use, days)
    assert pcs[0] is None and abs(pcs[3] - B["c"][2][-1]) < 1e-9
    ny = [{"DJI": 0.004, "IXIC": -0.007, "USDJPY": 0.001}] * len(days)
    R = E.simulate(B, use, pcs, ny)
    for di, k in enumerate(use):
        o, h, lo, c, v = B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]
        ent = E.day_entries(o, h, lo, c, v, pcs[di], ny[di])
        for name, _, _ in E.RULES:
            for ei, (en, _, _) in enumerate(E.EXITS):
                r = R[(name, en)]
                if name not in ent:
                    assert r["side"][di] == 0
                    continue
                j, s = ent[name]
                x, p, kind = E.exit_all(o, h, lo, c, j, s)[ei]
                assert (r["j"][di], r["side"][di], r["x"][di], r["kind"][di]) == (j, s, x, kind) and abs(r["p"][di] - p) < 1e-9
                assert r["e"][di] == o[j]


def fake_R(dates, spec):
    """spec＝{候補: 日ごとの損益の点（入らない日は None）}。ほかの候補は入らない"""
    nd = len(dates)
    R = {}
    for cid in E.CANDS:
        r = {"j": np.full(nd, -1), "x": np.full(nd, -1), "side": np.zeros(nd, int), "p": np.zeros(nd), "kind": np.full(nd, -1),
             "e": np.full(nd, 30000.0)}
        for di, p in enumerate(spec.get(cid, [None] * nd)):
            if p is not None:
                r["side"][di], r["p"][di], r["j"][di], r["x"][di], r["kind"][di] = 1, p, 0, 359, N.END_K
        R[cid] = r
    return R


def test_search_picks_and_confirm():
    dates = T.weekdays(dt.date(2021, 1, 4), 1110)               # 2021-01〜2024-12（1044日）と 2025 の 66日
    ds = np.array(dates)
    rng = np.random.default_rng(2)
    nd = len(dates)
    good = list(30 + rng.normal(0, 40, nd))                      # 費用後 +24円 ほど
    early_bad = [(-30 if d < E.HALF else 60) + rng.normal(0, 40) for d in dates]   # 前半がマイナス＝選ばない
    few = [p if i % 20 == 0 else None for i, p in enumerate(good)]                  # 探す期間で 100回に届かない
    spec = {("A000L", "E0"): good, ("A000L", "E3"): [p - 3 for p in good],         # 同じ入口の別の出口（t が低い）
            ("B00bo", "E1"): early_bad, ("O15o", "E2"): few,
            ("D030L30M0o", "E4"): list(12 + rng.normal(0, 40, nd)), ("A060S", "E0"): list(1 + rng.normal(0, 40, nd))}
    R = fake_R(dates, spec)
    rows, picks = E.search(R, dates)
    assert rows[("A000L", "E0")]["ok"] and not rows[("B00bo", "E1")]["ok"] and not rows[("O15o", "E2")]["ok"]
    assert rows[("B00bo", "E1")]["s"]["mean"] > 0                 # 全体はプラスでも前半がマイナス
    assert not rows[("A060S", "E0")]["ok"]                        # +1円は費用 6円に負ける
    assert picks[0] == ("A000L", "E0") and len({p[0] for p in picks}) == len(picks) <= E.TOP
    assert ("A000L", "E3") not in picks and ("D030L30M0o", "E4") in picks
    assert rows[("A000L", "E0")]["s"]["n"] == int((ds < E.SPLIT).sum())
    conf = E.confirm(R, dates, picks)
    assert [c["rule"] for c in conf] == [p[0] for p in picks]
    c0 = conf[0]
    assert c0["s"]["n"] == int((ds >= E.SPLIT).sum()) and c0["verdict"] == E.PASS and c0["lo"] > 0
    assert set(c0["years"]) == {"2025"} and abs(c0["cost11"]["yen"] - (c0["s"]["yen"] - 5)) < 1e-9
    v = E.summary_verdict({"confirm": conf, "eligible": 3, "eligible_rules": 2}, "2026-12-10")
    assert v["status"] == "plus" and "A000L-E0" in v["reason"] and abs(v["mean"] - c0["s"]["mean"] / 100) < 1e-12
    bad = dict(spec)
    bad[("A000L", "E0")] = [p if d < E.SPLIT else p - 60 for p, d in zip(good, dates)]
    conf2 = E.confirm(fake_R(dates, bad), dates, [("A000L", "E0")])
    assert conf2[0]["verdict"] == E.FAIL_NEG
    v2 = E.summary_verdict({"confirm": conf2, "eligible": 1, "eligible_rules": 1}, "2026-12-10")
    assert v2["status"] == "stop" and v2["reason"].startswith("✕")


def test_nothing_eligible_never_reads_the_confirm_period():
    dates = T.weekdays(dt.date(2021, 1, 4), 1110)
    R = fake_R(dates, {("A000L", "E0"): [-10.0] * len(dates)})
    rows, picks = E.search(R, dates)
    assert picks == []
    v = E.summary_verdict({"confirm": [], "eligible": 0, "eligible_rules": 0}, "2026-12-10")
    assert v["status"] == "stop" and "確かめる期間は使っていない" in v["reason"] and v["n"] == 0


def test_confirm_period_does_not_change_the_choice():
    """確かめる期間の値動きをまるごと入れ替えても、探す期間の数字と選ぶものは同じ"""
    saved = (E.SPLIT, E.HALF, E.MIN_N)
    days = T.weekdays(dt.date(2021, 1, 4), 70)
    E.SPLIT, E.HALF, E.MIN_N = days[50], days[25], 10
    try:
        B1 = gapped_bars(days, seed=21)
        B2 = gapped_bars(days, seed=22)
        for f in ("o", "h", "l", "c", "v"):
            B2[f][:50] = B1[f][:50]                               # 探す期間は同じ・確かめる期間だけ違う
        use = list(range(len(days)))
        ny = [{"DJI": 0.003 * ((i % 3) - 1), "IXIC": 0.006 * ((i % 5) - 2) / 2, "USDJPY": 0.002 * ((i % 7) - 3)} for i in use]
        out = []
        for B in (B1, B2):
            R = E.simulate(B, use, E.prev_closes(B, use, days), ny)
            out.append(E.search(R, days))
        assert out[0][1] == out[1][1] and out[0][1], "選ぶものが変わった（または何も選ばない作り物）"
        for cid in E.CANDS:
            assert out[0][0][cid]["s"] == out[1][0][cid]["s"] and out[0][0][cid]["ok"] == out[1][0][cid]["ok"]
    finally:
        E.SPLIT, E.HALF, E.MIN_N = saved


def test_check_then_run_once_and_outputs():
    days = T.weekdays(dt.date(2021, 1, 4), 80)
    B = gapped_bars(days, seed=11)
    ny = fake_ny(dt.date(2020, 3, 2), days[-1])
    saved = (E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF)
    E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF = days[55], days[28], 10, 5
    try:
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
                f.write(f"## NR5（2026-12-10 登録）\n道具の指紋 `{E.code_sha()[:12]}`\n")
            oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
            chart = []
            kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None, chart=chart.append)
            try:
                E.evaluate("run", B, days, ny, **kw)
                raise AssertionError("check より先に数えた")
            except SystemExit:
                pass
            d = E.evaluate("check", B, days, ny, **kw)
            assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d and not chart
            sc = d["search_counts"]
            assert sc["rules"] == 138 and sc["candidates"] == 828 and sc["days_search"] == 55 and sc["days_confirm"] == 25
            assert sc["per_rule"]["A000L"] == {"search": 55, "confirm": 25} and sc["no_prev_close"] == 1
            text = open(om, encoding="utf-8").read()
            assert "費用後（円）" not in text and "| A000L |" in text                          # check は損益を出さない
            moved = dict(ny, DJI=[(x, c * (0.9 if x == dt.date(2021, 2, 10) else 1.0)) for x, c in ny["DJI"]])
            try:
                E.evaluate("run", B, days, moved, **kw)
                raise AssertionError("前の晩の値が変わったのに数えた")
            except SystemExit as e:
                assert "前の晩" in str(e)
            d = E.evaluate("run", B, days, ny, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
            assert d["stage"] == "done", d.get("note")
            res = d["result"]
            assert len(res["search"]) == 828 and 0 < len(res["picks"]) <= 5 and len(res["confirm"]) == len(res["picks"])
            assert d["unit"] == "pct" and d["kind"] == "backtest" and d["verdicts"]["Q1"]["status"] in ("stop", "plus")
            aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
            assert aud["NR5"]["passed"] and aud["NR5"]["n_rows"] > 20
            md = open(om, encoding="utf-8").read()
            assert "確かめる期間" in md and "投資助言ではありません" in md and "ベンヤミニ" in md
            json.loads(open(oj, encoding="utf-8").read().replace("NaN", "null"))
            picks = [json.loads(x[len("CHART_PICK "):]) for x in chart if x.startswith("CHART_PICK ")]
            assert len(picks) == len(res["picks"]) and all(len(p["side"]) == 80 for p in picks)
            assert any(x.startswith("CHART_DATES ") for x in chart)
            try:
                E.evaluate("run", B, days, ny, **kw)
                raise AssertionError("2回数えた")
            except SystemExit:
                pass
    finally:
        E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF = saved


def test_audit_rows_keep_each_pick_apart():
    days = T.weekdays(dt.date(2021, 1, 4), 5)
    B = gapped_bars(days, seed=3)
    use = list(range(5))
    R = E.simulate(B, use, E.prev_closes(B, use, days), [{}] * 5)
    rows = E.audit_rows(B, use, [("A000L", "E0"), ("A090S", "E3")], R)
    assert {r["symbol"] for r in rows} == {"JPN225-A000L-E0", "JPN225-A090S-E3"} and len(rows) == 10
    assert {r["study"] for r in rows} == {"NR5"} and {r["period"] for r in rows} == {"探す"}
    for r in rows:                                             # 追記①：損切りの無い出口（E0）は損切りの値と R を書かない
        if r["symbol"].endswith("-E0"):
            assert "r" not in r and "stop_price" not in r
        else:
            e = r["entry_price"]
            assert abs(r["stop_price"] - (e + r["side"] * -e * 0.005)) < 1e-3 and "r" in r
    import result_audit as RA
    fs = RA.audit(rows, RA.Context(kind="trade", one_at_a_time=False, missing_ratio=0.0))
    assert not [f for f in fs if f.level == "error"], [(f.check, f.note) for f in fs]


def test_stopped_audit_leaves_no_chart_lines():
    """追記①：点検の error で止まった run は、図用の日ごとの数字をログに出さない・損切りの無い出口の大きな損は A2 に数えない"""
    days = T.weekdays(dt.date(2021, 1, 4), 80)
    B = gapped_bars(days, seed=11)
    ny = fake_ny(dt.date(2020, 3, 2), days[-1])
    saved = (E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF, E.audit_rows)
    E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF = days[55], days[28], 10, 5
    try:
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
                f.write(f"## NR5（2026-12-10 登録）\n道具の指紋 `{E.code_sha()[:12]}`\n")
            oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
            chart = []
            kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None, chart=chart.append)
            E.evaluate("check", B, days, ny, **kw)
            real = saved[4]
            E.audit_rows = lambda *a: [dict(x, r=-9.0, stop_price=x["entry_price"]) for x in real(*a)]   # A2 の error を起こす
            d = E.evaluate("run", B, days, ny, waivers={"A6": "作り物", "A7": "作り物"}, **kw)
            assert d["stage"] == "audit_stopped" and "A2" in d["note"] and "result" not in d and not chart
            E.audit_rows = real
            big = [dict(x, gross=-5.0, net=-5.02) for x in real(B, list(range(80)), [("A000L", "E0")],
                                                                  E.simulate(B, list(range(80)), E.prev_closes(B, list(range(80)), days),
                                                                             [{}] * 80))]
            import result_audit as RA
            fs = RA.audit(big, RA.Context(kind="trade", one_at_a_time=False, missing_ratio=0.0))
            assert not [f for f in fs if f.check == "A2"]                       # 損切りの無い出口の −5％ は A2 ではない
    finally:
        E.SPLIT, E.HALF, E.MIN_N, E.MIN_N_CONF, E.audit_rows = saved


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-entry-search.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "nikkei_entry_search.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_entry_search.py" in wf and "verified_list.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf
    assert "year: [2021, 2022, 2023, 2024, 2025, 2026]" in wf and "yfinance" in wf
    import check_site_consistency as C
    assert {"nikkei-entry-search.json", "nikkei-entry-search.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-entry-search.json" and s[2] == "NR5" for s in V.SOURCES)
    assert "nikkei-entry-search.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
