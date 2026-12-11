# -*- coding: utf-8 -*-
"""NP1（nikkei_portfolio_lab.py）のテスト。2026-12-11 新設。値動きも前の晩の値も作り物。

確かめること＝①登録の文と定数 ②1日の取引：A＝前の3日上げで 9:00 売り（損切り 0.5％）・B＝ダウかナスダック +1％超で 9:00 売り（両方でも1回）・
C＝昼休みの動き 0.20％以上で同じ向き（C2 はすべての日）③月末月初＝月の最後から6日目の 14:59 で買い・翌月2日目の 14:59 で売り・値の無い月は数えない
④口座：ミニ1枚の固定・複利（朝の口座の額で枚数を切り捨て）・持ち越しの評価・費用と金利 ⑤最大の落ち込み ⑥NR5・NR6 の記録との突き合わせ
⑦check は損益を出さない → run を1回だけ・取引の並びが変わったら数えない・記録と合わなければ損益を書かない ⑧ワークフローと登録。

実行:  python tests/test_nikkei_portfolio_lab.py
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
import nikkei_entry_search as E  # noqa: E402
import nikkei_portfolio_lab as P  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402
import test_nikkei_entry_search as TE  # noqa: E402


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NP1 日経225" in text
    sec = text.split("## NP1 日経225")[1].split("\n## ")[0]
    assert P.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert P.CODE_FILES == ("nikkei_portfolio_lab.py", "nikkei_entry_search2.py", "nikkei_entry_search.py",
                            "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert (P.START_EQ, P.COST, P.COST_STRICT, P.CARRY, P.MINI, P.MICRO, P.LEVS) == (1_000_000, 6.0, 11.0, 0.03, 100, 10, (1, 3))
    assert (P.A_RULE, P.A_EXIT, P.B_RULES, P.B_EXIT) == ("PS3ua", "E5", (("D", "CD10ua"), ("N", "CI10ua")), "E1")
    assert (P.LUNCH_AM, P.LUNCH_PM, P.LUNCH_MIN, P.TOM_PRE, P.TOM_POST, P.SPLIT) == (149, 210, 0.002, 5, 2, dt.date(2025, 1, 1))
    assert P.VARIANTS == (("mini1", "ミニ1枚ずつ（固定）", ("fixed", 100, 1)), ("c1", "複利・口座の1倍", ("comp", 10, 1)),
                          ("c3", "複利・口座の3倍", ("comp", 10, 3)))
    assert P._t("A", 0, 0, 0, 0, -1, 1.0, 0.0, 2)["days"] == 0                     # 日の中の取引に金利は付かない
    for w in ("100万円", "ミニ", "マイクロ", "1倍", "3倍", "6円", "11円", "年3％", "PS3ua", "CD10ua", "CI10ua", "0.20％", "6日目", "2日目",
              "判定しない", "check", "1回だけ", "記録", "壊した"):
        assert w in sec, w


def day(p=30000.0):
    """平らな1日（どの足も動く・上下 1円）"""
    n = N.N_MIN
    o = np.full(n, p)
    return o, o + 1, o - 1, o.copy(), np.ones(n)


def test_day_trades_follow_the_rules():
    o, h, lo, c, v = day()
    # 昼休み：11:29 の終値 30000 → 12:30 の始値 30090（+0.30％）・後場は 30090 のまま
    o[P.LUNCH_PM:], c[P.LUNCH_PM:] = 30090.0, 30090.0
    h[P.LUNCH_PM:], lo[P.LUNCH_PM:] = 30091.0, 30089.0
    x = {"cal": {}, "mkt": {}, "streak3": 1, "streak2": 1}
    ts = P.day_trades(o, h, lo, c, v, 7, x, {"DJI": 0.011, "IXIC": 0.004})
    by = {t["s"]: t for t in ts}
    assert set(by) == {"A", "B", "C", "C2"}, set(by)
    assert by["A"]["side"] == -1 and by["A"]["j"] == 0 and by["A"]["di0"] == by["A"]["di1"] == 7
    assert by["B"]["side"] == -1 and by["B"]["j"] == 0 and by["B"]["arms"] == "D"
    # A は損切り 0.5％（30000 → 30150）に届かない・14:59 の終値 30090 で手じまう＝売りで −90
    assert by["A"]["kind"] == 2 and abs(by["A"]["p"] + 90.0) < 1e-6
    # B は損切り 0.25％（30075）に 12:30 で届く（窓は始値）＝−90
    assert by["B"]["kind"] == 1 and abs(by["B"]["p"] + 90.0) < 1e-6
    assert by["C"]["side"] == 1 and by["C"]["j"] == P.LUNCH_PM and abs(by["C"]["g"] - 0.003) < 1e-9 and abs(by["C"]["p"]) < 1e-6
    # 両方の腕でも1回・3日の上げが無ければ A は無い・ダウもナスダックも +1％以下なら B は無い
    ts = P.day_trades(o, h, lo, c, v, 0, dict(x, streak3=0), {"DJI": 0.02, "IXIC": 0.015})
    assert [t["s"] for t in ts].count("B") == 1 and next(t for t in ts if t["s"] == "B")["arms"] == "DN"
    assert "A" not in [t["s"] for t in ts]
    ts = P.day_trades(o, h, lo, c, v, 0, dict(x, streak3=-1), {"DJI": 0.01, "IXIC": -0.03})
    assert not {"A", "B"} & {t["s"] for t in ts}
    # 昼休み +0.10％ → C2 だけ・動き0 → どちらも無し・下げ −0.30％ → 売り
    for move, want in ((30.0, {"C2"}), (0.0, set()), (-90.0, {"C", "C2"})):
        o2, h2, lo2, c2, v2 = day()
        o2[P.LUNCH_PM:], c2[P.LUNCH_PM:] = 30000.0 + move, 30000.0 + move
        h2[P.LUNCH_PM:], lo2[P.LUNCH_PM:] = 30001.0 + move, 29999.0 + move
        got = {t["s"] for t in P.day_trades(o2, h2, lo2, c2, v2, 0, dict(x, streak3=0), {})}
        assert got == want, (move, got)
        if move < 0:
            assert next(t for t in P.day_trades(o2, h2, lo2, c2, v2, 0, dict(x, streak3=0), {}) if t["s"] == "C")["side"] == -1
    # 12:30 の足が動かなければ、次に動いた足で入る（g もその足の始値で）
    o3, h3, lo3, c3, v3 = day()
    o3[P.LUNCH_PM + 1:], c3[P.LUNCH_PM + 1:] = 30090.0, 30090.0
    h3[P.LUNCH_PM + 1:], lo3[P.LUNCH_PM + 1:] = 30091.0, 30089.0
    h3[P.LUNCH_PM] = lo3[P.LUNCH_PM] = 30000.0
    v3[P.LUNCH_PM] = 0
    t = next(t for t in P.day_trades(o3, h3, lo3, c3, v3, 0, dict(x, streak3=0), {}) if t["s"] == "C")
    assert t["j"] == P.LUNCH_PM + 1 and t["side"] == 1
    # 14:30 より後にしか動かなければ入らない
    o4, h4, lo4, c4, v4 = day()
    for k in range(P.LUNCH_PM, E.LAST_ENTRY + 1):
        h4[k] = lo4[k] = 30000.0
        v4[k] = 0
    assert not [t for t in P.day_trades(o4, h4, lo4, c4, v4, 0, dict(x, streak3=0), {}) if t["s"] in ("C", "C2")]


def test_three_up_days_come_from_the_previous_days():
    """A の「前の3日とも上げ」は NR6 の contexts（前の3つの東証の日・9:00→14:59）で決まる"""
    days = T.weekdays(dt.date(2021, 1, 4), 6)
    B = T.fake_bars(days, seed=2)
    for k, up in enumerate((1, 1, 1, 0, 1, 1)):
        B["c"][k][-1] = B["o"][k][0] + (50.0 if up else -50.0)
    use = list(range(6))
    dates, trades, _, _ = P.make_trades(B, use, days, {})
    a_days = sorted(dates[t["di0"]] for t in trades if t["s"] == "A")
    assert a_days == [days[3]], a_days                # 4日目だけ（5日目は前の3日に下げがある・6日目も同じ）


def test_tom_trades_pick_the_sixth_from_last_and_second():
    days = [d for d in T.weekdays(dt.date(2021, 1, 4), 70)]
    B = T.fake_bars(days, seed=3)
    use = list(range(len(days)))
    ts, skipped = P.tom_trades(B, use, days)
    jan = [d for d in days if d.month == 1]
    feb = [d for d in days if d.month == 2]
    t = ts[0]
    assert days[t["di0"]] == jan[-6] and days[t["di1"]] == feb[1] and t["side"] == 1 and t["s"] == "D"
    assert abs(t["e"] - B["c"][t["di0"]][-1]) < 1e-9 and abs(t["p"] - (B["c"][t["di1"]][-1] - B["c"][t["di0"]][-1])) < 1e-9
    assert t["days"] == (feb[1] - jan[-6]).days and t["j"] == N.N_MIN and t["x"] == N.N_MIN - 1
    assert len(ts) == 3 and not skipped              # 1月→2月・2月→3月・3月→4月（4月は9日まで＝2日目はある・4月→5月は5月の日が無い）
    # 買う日に値が無い月は数えない・翌月の2日目が無ければ数えない
    use2 = [i for i in use if days[i] != jan[-6]]
    ts2, skipped2 = P.tom_trades(B, use2, days)
    assert len(ts2) == 2 and skipped2 == [jan[-6].isoformat()]
    ts3, _ = P.tom_trades(B, use, [d for d in days if d < dt.date(2021, 4, 2)])
    assert len(ts3) == 2


def _tr(s, di0, di1, side, e, p, days=0):
    return P._t(s, di0, di1, 0, 0, side, e, p, 2, days)


def test_run_book_fixed_and_compounding():
    closes = [30000.0, 30100.0, 30300.0, 30200.0]
    trades = [_tr("A", 0, 0, -1, 30000.0, 50.0),        # 1日目：売りで +50
              _tr("D", 1, 3, 1, 30100.0, 100.0, 5),     # 2日目の引けで買い・4日目に +100
              _tr("C", 2, 2, 1, 30250.0, -20.0)]        # 3日目：−20
    eq, lots, pnl, peak = P.run_book(trades, closes, ("fixed", 100, 1), cost=6.0)
    assert lots == [1, 1, 1]
    assert abs(eq[0] - (1_000_000 + 4400)) < 1e-6                         # (50−6)×100
    assert abs(eq[1] - 1_004_400) < 1e-6                                   # 買った日の評価は0
    assert abs(eq[2] - (1_004_400 - 2600 + 200 * 100)) < 1e-6              # C −26×100・D の評価 (30300−30100)×100
    assert abs(eq[3] - (1_004_400 - 2600 + 9400)) < 1e-6                   # D 確定 (100−6)×100
    assert peak["positions"] == 2 and peak["lots"] == 2                    # 3日目は D と C
    # 金利：30100×3％×5/365 を 1点あたりの費用に足す
    eq2, _, pnl2, _ = P.run_book(trades, closes, ("fixed", 100, 1), cost=6.0, carry=0.03)
    assert abs(pnl2[1] - (100 - 6 - 30100 * 0.03 * 5 / 365) * 100) < 1e-6 and pnl2[0] == pnl[0]
    # 複利：枚数＝floor(倍率×朝の口座の額 ÷ (入った値×10))
    eq3, lots3, _, _ = P.run_book(trades, closes, ("comp", 10, 3), cost=6.0)
    assert lots3[0] == int(3 * 1_000_000 // (30000 * 10))                  # 10枚
    m1 = 1_000_000 + lots3[0] * 10 * 44
    assert lots3[1] == int(3 * m1 // (30100 * 10)) and lots3[2] == int(3 * m1 // (30250 * 10))
    # 口座が0以下なら建てない
    eq4, lots4, _, _ = P.run_book([_tr("A", 0, 0, 1, 30000.0, -20000.0), _tr("A", 1, 1, 1, 30000.0, 10.0)], closes[:2], ("fixed", 100, 1))
    assert lots4 == [1, 0] and eq4[1] == eq4[0] < 0


def test_drawdown():
    dates = T.weekdays(dt.date(2021, 1, 4), 5)
    dd = P.drawdown(np.array([1_100_000, 1_200_000, 900_000, 1_000_000, 1_300_000]), dates)
    assert dd["yen"] == 300_000 and abs(dd["pct"] - 0.25) < 1e-12 and dd["peak"] == dates[1].isoformat() and dd["trough"] == dates[2].isoformat()
    dd = P.drawdown(np.array([950_000, 990_000]), dates[:2])
    assert dd["yen"] == 50_000 and dd["peak"] == "始め"


def test_strat_stats_and_periods():
    dates = [dt.date(2024, 12, 30), dt.date(2025, 1, 6)]
    trades = [_tr("A", 0, 0, -1, 40000.0, 106.0), _tr("A", 1, 1, -1, 40000.0, -194.0)]
    s = P.per_strategy(trades, dates)["A"]
    assert s["all"]["n"] == 2 and abs(s["all"]["yen"] + 50.0) < 1e-9 and s["all"]["win"] == 0.5
    assert abs(s["all"]["sum_mini"] + 10000.0) < 1e-6 and abs(s["all"]["worst_mini"] + 20000.0) < 1e-6 and abs(s["all"]["dd_mini"] - 20000.0) < 1e-6
    assert s["2021〜2024"]["n"] == 1 and s["2025〜2026"]["n"] == 1 and abs(s["2025〜2026"]["yen"] + 200.0) < 1e-9
    assert P.per_strategy(trades, dates)["B"]["all"] == {"n": 0}


def _stored(root, a, d, n, yen=None):
    """作り物の NR5・NR6 の記録（確かめる期間の回数と平均）"""
    for fn, rows in (("nikkei-entry-search2.json", [("PS3ua", "E5", a)]), ("nikkei-entry-search.json", [("CD10ua", "E1", d), ("CI10ua", "E1", n)])):
        conf = [{"rule": r, "exit": e, "s": {"n": k[0], "yen": k[1]}} for r, e, k in rows]
        json.dump({"result": {"confirm": conf}}, open(os.path.join(root, fn), "w", encoding="utf-8"))


def _confirm_of(trades, dates):
    arms = P.arm_trades(trades)
    out = {}
    for k, ts in arms.items():
        m = [t for t in ts if dates[t["di0"]] >= P.SPLIT]
        out[k] = (len(m), float(np.mean([t["p"] - P.COST for t in m])) if m else None)
    return out


def test_check_then_run_once_and_outputs():
    days = T.weekdays(dt.date(2024, 9, 2), 140)
    B = TE.gapped_bars(days, seed=21)
    ny = TE.fake_ny(dt.date(2020, 3, 2), days[-1], seed=8)
    use = list(range(len(days)))
    dates, trades, _, _ = P.make_trades(B, use, days, ny)
    conf = _confirm_of(trades, dates)
    assert conf["A"][0] > 0 and conf["D"][0] + conf["N"][0] > 0, conf
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NP1（2026-12-11 登録）\n道具の指紋 `{P.code_sha()[:12]}`\n")
        _stored(tmp, conf["A"], conf["D"], conf["N"])
        oj, om = os.path.join(tmp, "out.json"), os.path.join(tmp, "out.md")
        kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None)
        try:
            P.evaluate("run", B, days, ny, **kw)
            raise AssertionError("check より先に数えた")
        except SystemExit:
            pass
        d = P.evaluate("check", B, days, ny, **kw)
        assert d["stage"] == "checked" and "result" not in d and all(r["ok"] for r in d["stored_check"])
        assert not any("yen" in r for r in d["stored_check"])
        tc = d["trade_counts"]
        assert tc["total"]["A"] == len([t for t in trades if t["s"] == "A"]) and tc["total"]["D"] >= 4
        text = open(om, encoding="utf-8").read()
        assert "最後の額" not in text and "手法ごとの回数" in text and "円）" not in text.split("記録との突き合わせ")[1]
        no_b = next(k for k in range(60, len(days)) if k not in {t["di0"] for t in trades if t["s"] == "B"})
        prev_row = max(x for x, _ in ny["DJI"] if x < days[no_b])                 # その日より前の最後のダウ＝+5％にする
        moved = dict(ny, DJI=[(x, c * (1.05 if x == prev_row else 1.0)) for x, c in ny["DJI"]])
        try:
            P.evaluate("run", B, days, moved, **kw)
            raise AssertionError("前の晩の値が変わったのに数えた")
        except SystemExit as e:
            assert "取引の並び" in str(e)
        d = P.evaluate("run", B, days, ny, waivers={"A5": "作り物", "A6": "作り物", "A7": "作り物"}, **kw)
        assert d["stage"] == "done", d.get("note")
        res = d["result"]
        assert set(res["books"]) == {f"{k}-{c}" for k in ("mini1", "c1", "c3") for c in ("main", "strict")}
        assert len(res["curve"]["dates"]) == len(days) and len(res["curve"]["mini1"]) == len(days)
        b = res["books"]["mini1-main"]
        assert abs(b["final"] - (1_000_000 + sum(b["per_strat"].values()))) <= 4          # 丸めの差だけ
        assert res["books"]["mini1-strict"]["final"] < b["final"]
        assert abs(sum(v["pnl"] for v in b["years"].values()) - (b["final"] - 1_000_000)) <= 3
        aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
        assert aud["NP1"]["passed"]
        book = [t for t in trades if t["s"] in P.STRATS]
        assert any(t["s"] == "D" for t in book)
        eq, _, _, _ = P.run_book(book, [float(B["c"][k][-1]) for k in use], ("fixed", 100, 1))     # 持ち越しの評価は 14:59 の終値
        assert res["curve"]["mini1"] == [int(round(v)) for v in eq]
        md = open(om, encoding="utf-8").read()
        assert "100万円がいくらになったか" in md and "投資助言ではありません" in md and "判定はしない" in md
        assert "| ミニ1枚ずつ（固定） | 6円 | **" in md and "| 複利・口座の3倍 | 11円＋金利 | **" in md
        assert "マイクロ " in md and f"点検の指紋 `{d['audit_fingerprint']}`" in md
        sa = res["strategies"]["A"]["all"]
        assert f"| A 3日続けて上げた翌朝に売り（NR6） | {sa['n']} | {sa['win'] * 100:.0f}% | {sa['yen']:+.1f}円 |" in md
        for line in md.splitlines():                                                 # 表の列の数がそろう
            if line.startswith("| 手法 | ") and "2024" in line:
                head = line
        sep = md.splitlines()[md.splitlines().index(head) + 1]
        assert head.count("|") == sep.count("|")
        try:
            P.evaluate("run", B, days, ny, **kw)
            raise AssertionError("2回数えた")
        except SystemExit:
            pass


def test_mismatch_with_the_records_writes_no_profit():
    days = T.weekdays(dt.date(2024, 9, 2), 140)
    B = TE.gapped_bars(days, seed=21)
    ny = TE.fake_ny(dt.date(2020, 3, 2), days[-1], seed=8)
    dates, trades, _, _ = P.make_trades(B, list(range(len(days))), days, ny)
    conf = _confirm_of(trades, dates)
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NP1\n`{P.code_sha()[:12]}`\n")
        _stored(tmp, (conf["A"][0], conf["A"][1] + 5.0), conf["D"], conf["N"])     # 平均だけ違う
        kw = dict(root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"), log=lambda s: None)
        d = P.evaluate("check", B, days, ny, **kw)
        assert all(r["ok"] for r in d["stored_check"])                               # check は回数だけ
        d = P.evaluate("run", B, days, ny, **kw)
        assert d["stage"] == "stopped_mismatch" and "result" not in d
        assert not any("yen" in r for r in d["stored_check"]) and not os.path.exists(os.path.join(tmp, "recheck", "audits.json"))


def test_audit_rows():
    days = T.weekdays(dt.date(2024, 12, 2), 50)
    B = TE.gapped_bars(days, seed=5)
    ny = TE.fake_ny(dt.date(2020, 3, 2), days[-1], seed=3)
    dates, trades, _, _ = P.make_trades(B, list(range(len(days))), days, ny)
    rows = P.audit_rows(trades, dates)
    assert len(rows) == len([t for t in trades if t["s"] != "C2"]) and {r["study"] for r in rows} == {"NP1"}
    for r in rows:
        assert ("r" in r) == (r["symbol"] in ("JPN225-A", "JPN225-B"))
        if r["symbol"] == "JPN225-D":
            assert r["entry_time"].endswith("T15:00:00+09:00") and r["exit_time"].endswith("T15:00:00+09:00") and r["entry_time"] < r["exit_time"]
    assert {r["period"] for r in rows} == {"2021〜2024", "2025〜2026"}
    import result_audit as RA
    fs = RA.audit(rows, RA.Context(kind="trade", one_at_a_time=False, missing_ratio=0.0))
    assert not [f for f in fs if f.level == "error"], [(f.check, f.note) for f in fs]


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-portfolio-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "python -u nikkei_portfolio_lab.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_portfolio_lab.py" in wf and "nkr-bars-${{ matrix.year }}-v1" in wf and "schedule" not in wf
    assert "git add nikkei-portfolio-lab.json nikkei-portfolio-lab.md" in wf and "group: nikkei-random-lab" in wf
    import check_site_consistency as C
    assert {"nikkei-portfolio-lab.json", "nikkei-portfolio-lab.md"} <= set(C.SYNC_FORBIDDEN)
    assert "nikkei-portfolio-lab.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


def test_format_helpers():
    assert P._pc(0.1234) == "+12.3%" and P._pc(0.5, 0, False) == "50%" and P._pc(None) == "—"
    assert P._f(None) == "—" and P._f(float("nan")) == "—" and P._f(1.234, 2) == "+1.23" and P._f(-2.0) == "-2.0"
    assert P._yen(1234567.4) == "1,234,567円" and P._sy(-5000) == "-5,000円" and P._yen(None) == "—"

def test_edges_of_the_rules():
    """境目：14:30 の足ちょうどなら入る・月の東証の日がちょうど6日なら買う・D の出口は手じまい"""
    o, h, lo, c, v = day()
    for k in range(P.LUNCH_PM, E.LAST_ENTRY):
        h[k] = lo[k] = 30000.0
        v[k] = 0
    o[E.LAST_ENTRY:], c[E.LAST_ENTRY:] = 30090.0, 30090.0
    h[E.LAST_ENTRY:], lo[E.LAST_ENTRY:] = 30091.0, 30089.0
    t = [t for t in P.day_trades(o, h, lo, c, v, 0, {"cal": {}, "mkt": {}}, {}) if t["s"] == "C"]
    assert len(t) == 1 and t[0]["j"] == E.LAST_ENTRY
    feb = [dt.date(2021, 2, d) for d in (22, 23, 24, 25, 26, 27)]                  # 6日だけの月（作り物の暦）
    days = [dt.date(2021, 1, 29)] + feb + [dt.date(2021, 3, 1), dt.date(2021, 3, 2)]
    B = T.fake_bars(days, seed=4)
    ts, _ = P.tom_trades(B, list(range(len(days))), days)
    feb_t = [t for t in ts if days[t["di0"]].month == 2]
    assert len(feb_t) == 1 and days[feb_t[0]["di0"]] == feb[0] and days[feb_t[0]["di1"]] == dt.date(2021, 3, 2)
    assert all(t["kind"] == 2 for t in ts)
    ts5, _ = P.tom_trades(B, list(range(len(days))), [d for d in days if d != feb[0]])   # 5日の月は買えない
    assert not [t for t in ts5 if days[t["di0"]].month == 2]


def test_no_money_no_trade():
    closes = [30000.0, 30000.0, 30000.0]
    eq, lots, _, _ = P.run_book([_tr("A", 0, 0, 1, 30000.0, -9994.0), _tr("A", 1, 1, 1, 30000.0, 10.0)], closes[:2], ("fixed", 100, 1))
    assert abs(eq[0]) < 1e-6 and lots == [1, 0]                                   # ちょうど0円の朝は建てない
    eq, lots, _, _ = P.run_book([_tr("A", 0, 0, 1, 30000.0, -9993.995), _tr("A", 1, 1, 1, 30000.0, 10.0)], closes[:2], ("fixed", 100, 1))
    assert 0 < eq[0] < 1 and lots == [1, 1]                                       # 0.5円でも建てる（固定）
    eq, lots, _, peak = P.run_book([], closes, ("fixed", 100, 1))
    assert list(eq) == [1_000_000] * 3 and peak == {"lots": 0, "notional": 0.0, "positions": 0}


def test_book_summary_numbers():
    dates = [dt.date(2023, 12, 29), dt.date(2024, 6, 28), dt.date(2024, 12, 30), dt.date(2025, 6, 30)]
    closes = [30000.0] * 4
    trades = [_tr("A", 0, 0, -1, 30000.0, 50.0), _tr("A", 2, 2, -1, 30000.0, 100.0), _tr("C", 3, 3, 1, 30000.0, -30.0)]
    b, eq = P.book_summary(trades, dates, closes, ("fixed", 100, 1), 6.0, 0.0)
    assert list(eq) == [1_004_400, 1_004_400, 1_013_800, 1_010_200]
    yrs = (dates[-1] - dates[0]).days / 365.25
    assert b["final"] == 1_010_200 and abs(b["mult"] - 1.0102) < 1e-12 and abs(b["cagr"] - (1.0102 ** (1 / yrs) - 1)) < 1e-12
    assert b["years"] == {"2023": {"end": 1_004_400, "pnl": 4_400, "ret": 0.0044000000000000483},
                          "2024": {"end": 1_013_800, "pnl": 9_400, "ret": 1_013_800 / 1_004_400 - 1},
                          "2025": {"end": 1_010_200, "pnl": -3_600, "ret": 1_010_200 / 1_013_800 - 1}} or \
        all(abs(b["years"][y]["ret"] - r) < 1e-12 for y, r in (("2023", 0.0044), ("2024", 1_013_800 / 1_004_400 - 1), ("2025", 1_010_200 / 1_013_800 - 1)))
    assert [b["years"][y]["pnl"] for y in ("2023", "2024", "2025")] == [4_400, 9_400, -3_600]
    assert b["periods"]["2021〜2024"]["pnl"] == 13_800 and b["periods"]["2025〜2026"]["pnl"] == -3_600
    assert abs(b["periods"]["2025〜2026"]["ret"] - (1_010_200 / 1_013_800 - 1)) < 1e-12 and abs(b["periods"]["2021〜2024"]["ret"] - 0.0138) < 1e-12
    assert b["trades"] == 3 and b["skipped_no_money"] == 0 and b["per_strat"] == {"A": 13_800, "B": 0, "C": -3_600, "D": 0}
    assert b["dd"] == {"yen": 3_600.0, "pct": 3_600 / 1_013_800, "peak": "2024-12-30", "trough": "2025-06-30"}
    assert b["peak"] == {"lots": 1, "notional": 3_000_000, "positions": 1}
    b3, _ = P.book_summary([_tr("A", 0, 0, 1, 30000.0, -9994.0), _tr("A", 1, 1, 1, 30000.0, 10.0)], dates[:2], closes[:2],
                           ("fixed", 100, 1), 6.0, 0.0)
    assert b3["trades"] == 1 and b3["skipped_no_money"] == 1
    b2, _ = P.book_summary(trades[:1], dates[:2], closes[:2], ("fixed", 100, 1), 6.0, 0.0)          # 2025年が無い
    assert b2["periods"]["2025〜2026"]["pnl"] == 0 and b2["periods"]["2021〜2024"]["pnl"] == 4_400


def test_strat_stats_details():
    ts = [_tr("A", 0, 0, -1, 30000.0, 106.0), _tr("A", 1, 1, -1, 30000.0, -54.0), _tr("A", 2, 2, -1, 30000.0, 26.0)]
    ts[1]["kind"] = 1
    s = P.strat_stats(ts)
    net = np.array([100.0, -60.0, 20.0])
    pct = net / 30000 * 100
    assert abs(s["t"] - pct.mean() / pct.std(ddof=1) * np.sqrt(3)) < 1e-9 and abs(s["win"] - 2 / 3) < 1e-12
    assert s["best_mini"] == 10_000 and s["worst_mini"] == -6_000 and s["dd_mini"] == 6_000 and s["sum_mini"] == 6_000
    assert s["kinds"] == {"利確": 0, "損切り": 1, "手じまい": 2}
    assert P.strat_stats(ts[:1])["t"] is None
    assert P.strat_stats(ts[:2])["t"] is not None
    w = P.strat_stats([_tr("A", 0, 0, 1, 30000.0, v) for v in (6.0, 6.5, 5.5, 7.5)])          # 費用後 0・+0.5・−0.5・+1.5
    assert w["win"] == 0.5
    s = P.strat_stats([_tr("D", 0, 1, 1, 36500.0, 100.0, 10)], cost=11.0, carry=0.03)
    assert abs(s["yen"] - (100 - 11 - 36500 * 0.03 * 10 / 365)) < 1e-9


def test_arm_trades_and_counts():
    dates = T.weekdays(dt.date(2024, 12, 30), 6)
    ts = [_tr("A", 0, 0, -1, 1.0, 0.0), _tr("B", 0, 0, -1, 1.0, 0.0), _tr("B", 1, 1, -1, 1.0, 0.0), _tr("B", 2, 2, -1, 1.0, 0.0),
          _tr("D", 1, 4, 1, 1.0, 0.0, 6), _tr("C2", 3, 3, 1, 1.0, 0.0), _tr("C", 3, 3, 1, 1.0, 0.0)]
    ts[1]["arms"], ts[2]["arms"], ts[3]["arms"] = "D", "DN", "N"
    a = P.arm_trades(ts)
    assert [len(a[k]) for k in ("A", "D", "N")] == [1, 2, 2]
    c = P.counts(ts, dates, ["2021-01-25"])
    assert c["per_year"]["A"] == {"2024": 1, "2025": 0} and c["per_year"]["B"] == {"2024": 2, "2025": 1} and c["total"]["D"] == 1
    assert c["both_A_B"] == 1 and c["both_arms"] == 1 and c["arms"] == {"A": 1, "D": 2, "N": 2}
    assert c["max_positions"] == 2 and c["days_2plus"] == 4 and c["tom_skipped"] == ["2021-01-25"]       # C2 は数えない
    assert P.counts([], dates, [])["max_positions"] == 0


def test_audit_row_values():
    dates = [dt.date(2025, 1, 6), dt.date(2025, 1, 14)]
    rows = P.audit_rows([_tr("B", 0, 0, -1, 40000.0, -100.0), P._t("D", 0, 1, N.N_MIN, N.N_MIN - 1, 1, 40000.0, 400.0, 2, 8)], dates)
    b, d = rows
    b_kind = b["exit_reason"]
    assert abs(b["gross"] + 0.25) < 1e-9 and abs(b["cost"] - 0.015) < 1e-9 and abs(b["net"] + 0.265) < 1e-9 and b_kind == "END"
    assert b["exit_price"] == 40100.0 and b["stop_price"] == 40100.0 and abs(b["r"] + 106 / 100) < 1e-9 and b["period"] == "2025〜2026"
    assert d["exit_price"] == 40400.0 and "stop_price" not in d and abs(d["gross"] - 1.0) < 1e-9
    assert b["entry_time"] == "2025-01-06T09:00:00+09:00" and b["exit_time"] == "2025-01-06T09:01:00+09:00"
    assert d["entry_time"] == "2025-01-06T15:00:00+09:00" and d["exit_time"] == "2025-01-14T15:00:00+09:00"
    assert P.audit_rows([_tr("A", 0, 0, -1, 40000.0, 0.0)], [dt.date(2024, 12, 30)])[0]["period"] == "2021〜2024"


def test_run_needs_the_same_tool_and_enough_days():
    days = T.weekdays(dt.date(2024, 9, 2), 140)
    B = TE.gapped_bars(days, seed=21)
    ny = TE.fake_ny(dt.date(2020, 3, 2), days[-1], seed=8)
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NP1\n`{P.code_sha()[:12]}`\n")
        oj = os.path.join(tmp, "o.json")
        kw = dict(root=tmp, out_json=oj, out_md=os.path.join(tmp, "o.md"), log=lambda s: None)
        d = P.evaluate("check", B, days, ny, **kw)
        d["code_sha256"] = "0" * 64                                                 # 違う道具の check
        json.dump(d, open(oj, "w", encoding="utf-8"))
        try:
            P.evaluate("run", B, days, ny, **kw)
            raise AssertionError("違う道具の check で数えた")
        except SystemExit as e:
            assert "check" in str(e)
        extra = [dt.date(2024, 9, 7) + dt.timedelta(weeks=k) for k in range(5)]     # 東証の日なのに値が無い日＝土曜5日（3.4％）
        tse = sorted(days + extra)
        P.evaluate("check", B, tse, ny, **kw)
        d = P.evaluate("run", B, tse, ny, **kw)
        assert d["stage"] == "stopped_data" and "result" not in d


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
