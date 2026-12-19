# -*- coding: utf-8 -*-
"""100万円の物差し（growth_yardstick.py・PILLAR_PREREG「100万円の物差し」）のテスト。2026-12-16 新設

確かめること＝①手で計算した答えと同じ ②1か月20回まで（日付があれば月ごと・無ければ期間の平均）③前向きの読み方が、記録を作る道具
（*_forward.py の values）と同じ ④過去の記録と期間が重なる前向きは二重に数えない ⑤シグナルの条件：勝ちやすいはず＝費用を引く・
避けるはず＝費用を入れずに符号を変える ⑥動いている前向きの腕は全部並び、目印は0円・デモの元や今日登録したものは選ばない
⑦動いている腕に読み方の無いものが無い（新しい前向きを足したときの足し忘れをここで止める）

実行:  python tests/test_growth_yardstick.py     （pytest 不要。pytest でも動く）
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import growth_yardstick as G  # noqa: E402


def _j(f):
    with open(f, encoding="utf-8") as fh:
        return json.load(fh)


def test_by_hand():
    # 2年（730日）に100回・1回 +0.1％ ＝ 1回 1,000円 → 合計10万円・110万円・1か月 10万÷(730/30.4375)
    p = G.part_mean(100, 0.1, "2024-01-01", "2025-12-31")
    m = G.combine([p])
    assert abs(m["yen"] - 100_000) < 1e-6 and abs(m["final"] - 1_100_000) < 1e-6
    assert abs(m["month"] - 100_000 / (730 / 30.4375)) < 1e-6
    # 1R ＝ 1万円
    assert abs(G.combine([G.part_mean(50, -0.2, "2025-01-01", "2025-12-31")])["yen"] + 100_000) < 1e-6
    # 回数が足りなければ出さない・前向きが0回でも月の数は入る
    assert G.combine([G.part_mean(29, 1.0, "2025-01-01", "2025-12-31")]) is None
    two = G.combine([p, G.part_mean(0, None, "2026-01-01", "2026-12-31")])
    assert two["n"] == 100 and two["month"] < m["month"]
    assert G.compare(m, None) == m["month"] and G.compare(None, None) is None and G.compare(m, two) == two["month"]


def test_twenty_per_month():
    p = G.part_mean(1000, 0.1, "2025-01-01", "2025-12-31")           # 12か月に1000回 → 約240回ぶんだけ
    assert abs(p["used"] - 20 * 364 / 30.4375) < 1e-6 and abs(p["yen"] - 0.1 * p["used"] * 10_000) < 1e-6
    rows = [("2025-01-10", 1.0)] * 40 + [("2025-02-10", -1.0)] * 10   # 1月は20回ぶん +20万・2月は10回 −10万
    d = G.part_dated(rows, "2025-01-01", "2025-03-01")
    assert d["used"] == 30 and abs(d["yen"] - 100_000) < 1e-6
    # 月の途中から始まった月・今月は日割り（追記②）＝1月16日〜2月14日に毎月40回 → 20×16/31 ＋ 20×14/28
    h = G.part_dated([("2025-01-20", 1.0)] * 40 + [("2025-02-10", 1.0)] * 40, "2025-01-16", "2025-02-14")
    assert abs(h["used"] - (20 * 16 / 31 + 20 * 14 / 28)) < 1e-9 and abs(h["yen"] - h["used"] * 10_000) < 1e-6
    assert h["used"] <= 20 * (h["months"] + 0.1)


def test_forward_readers_match_the_tools():
    """記録を作る道具の values と同じ数字になる（式を書き写しているので、ずれたらここで止まる）"""
    import calendar_forward as C
    import gap_forward as GF
    import lunch_gap_forward as LG
    import nikkei_nr10_forward as N10
    import nikkei_nr8_forward as N8
    import nikkei_nr9_forward as N9
    import nikkei_nyup_forward as N5
    import nikkei_streak_forward as N6
    import numpy as np
    for f, start, tool in (("nikkei-nyup-forward.json", N5.FWD_START, N5), ("nikkei-nr8-forward.json", N8.FWD_START, N8), ("nikkei-nr9-forward.json", N9.FWD_START, N9)):
        d = _j(f)
        for arm in d["titles"]:
            got, _last = G.READERS[f](d, arm, start)
            want = [(v[0], v[1] * 100) for v in tool.values(d, arm) if v[0] >= start]
            assert [a for a, _ in got] == [a for a, _ in want] and np.allclose([b for _, b in got], [b for _, b in want]), (f, arm)
        assert (d.get("fwd_start") or G.START.get(f)) == start
    d = _j("nikkei-streak-forward.json")
    d["days"]["2026-12-31"] = {"trades": {"S": {"p": 120.0, "e": 50000.0}}}      # まだ0回なので1つ足して確かめる
    got, _last = G.READERS["nikkei-streak-forward.json"](d, "S", N6.FWD_START)
    assert got[-1][0] == "2026-12-31" and abs(got[-1][1] - N6.values(d)[-1][1] * 100) < 1e-12 and G.START["nikkei-streak-forward.json"] == N6.FWD_START
    d = _j("nikkei-nr10-forward.json")
    d["nights"].update({"2027-01-07": {"e": 50000.0, "x": 50300.0}, "2027-01-05": {"e": 50000.0, "x": 49000.0}, "2027-01-04": {"e": 51000.0, "x": 51500.0}})
    for q in ("Q1", "Q2", "Q3", "Q4"):                                            # 木曜だけ売りになる Q4 も同じ
        got, _last = G.READERS["nikkei-nr10-forward.json"](d, q, N10.FWD_START)
        want = [(v[0], v[1] * 100) for v in N10.values(d, q=q)]
        assert [a for a, _ in got] == [a for a, _ in want] and np.allclose([b for _, b in got], [b for _, b in want]), q
    d = _j("lunch-gap-forward.json")
    for arm in ("F1", "F2"):
        got, _last = G.READERS["lunch-gap-forward.json"](d, arm, LG.FWD_START)
        want = [(a, b * 100) for a, b in LG.values(d, arm)]
        assert [a for a, _ in got] == [a for a, _ in want] and np.allclose([b for _, b in got], [b for _, b in want]), arm
    d = _j("calendar-forward.json")
    got, _last = G.READERS["calendar-forward.json"](d, "Q3", C.FWD_START)
    assert len(got) == sum(t["c"] == "Q3" for t in d["trades"])
    d = _j("gap-forward.json")
    got, _last = G.READERS["gap-forward.json"](d, "B", GF.FWD_START)
    k, v = got[0]
    assert abs(v / 100 - (d["days"][k]["g"]["dn3"][1] / d["days"][k]["g"]["dn3"][0] - GF.T.COST)) < 1e-12


def test_night_fee_only_in_the_ranking():
    """🆕 2026-12-16 追記④ 夜に持つ手法だけ、番付の中では渡した費用で数える（渡さなければ前向きの判定と同じ費用）"""
    d = {"nights": {"2027-01-04": {"e": 50000.0, "x": 50500.0}, "2027-01-07": {"e": 50000.0, "x": 49900.0}}}
    f = G.READERS["nikkei-nr10-forward.json"]
    assert [round(v, 9) for _d, v in f(d, "Q4", "2026-12-14")[0]] == [0.998, 0.198]
    assert [round(v, 9) for _d, v in f(d, "Q4", "2026-12-14", 11.0)[0]] == [0.978, 0.178]
    d = {"days": {"2027-01-04": {"trades": {"A1": {"p": 100.0, "e": 50000.0}}}}}
    f = G.READERS["nikkei-nr9-forward.json"]
    assert [round(f(d, "A1", "2026-12-14", *x)[0][0][1], 9) for x in ((), (11.0,))] == [0.172, 0.178]
    d = {"days": {"2027-01-04": {"g": -0.003, "a": -0.002}}}                       # 昼休みの記録だけ、費用は％で渡す
    f = G.READERS["lunch-gap-forward.json"]
    assert [round(f(d, "F1", "2026-10-09", *x)[0][0][1], 9) for x in ((), (0.02,))] == [0.19, 0.18]


def test_no_double_count():
    f = "lunch-gap-forward.json"
    full, cut = G.forward_part(f, "F2"), G.forward_part(f, "F2", after="2026-11-30")
    assert 0 < cut["n"] < full["n"] and cut["months"] < full["months"]
    assert G.forward_part(f, "F2", after="2020-01-01") == full and G.forward_part("ない.json", "X") is None


def test_signals_cost_and_gate():
    sig = [{"outcome": o, "entry": 100.0, "stop_loss": 99.0, "ticker": "GC=F", "direction": "long", "timeframe": "4h", "fired_at": f"2026-07-{i % 28 + 1:02d}T00:00:00+09:00",
            "fired_at_jst": f"2026-07-{i % 28 + 1:02d} 00:00"} for i, o in enumerate(["sl", "tp1", "expired"] * 20)]
    import signal_lab_sweep as SW
    import signal_lab_tracker as T
    assert T.fired_date(sig[0])[:7] == "2026-07"
    h = {"id": "x", "registered_at": "2026-07-01", "filter": {}, "kind": "edge"}
    cost = SW.cost_r_of(sig[0])
    gross = (-1 + 4 / 3 + 0) / 3
    e, g = G.signal_money(h, sig, "2026-12-31"), G.signal_money(dict(h, kind="gate"), sig, "2026-12-31")
    assert cost > 0 and e["n"] == 60 and e["used"] == 20
    assert abs(e["yen"] - 20 * (gross - cost) * 10_000) < 1e-6          # 勝ちやすいはず＝費用を引く
    assert abs(g["yen"] + 20 * gross * 10_000) < 1e-6                   # 避けるはず＝費用を入れずに符号を変える
    f = G.signal_money({"registered_at": "2026-07-01", "kind": "gate", "forward": {"n": 40, "avgR": -0.1}}, None, "2026-12-31")
    assert f["gross"] and f["yen"] > 0


def test_pool_covers_every_live_arm():
    rows = G.pool()
    assert len({(r["file"], r["arm"]) for r in rows}) == len(rows) >= 5
    import edge_ranking as E
    cand = {(c["fwd"][0], c["fwd"][1]): c for c in E.CANDIDATES if c.get("fwd")}
    for r in rows:
        key = (r["file"], r["arm"])
        assert r["mark"] or key in cand or r["file"] in G.READERS, f"{key} の読み方が無い（growth_yardstick.READERS か MARKS に足す）"
        if r["mark"]:
            assert r["month"] == 0
        if cand.get(key, {}).get("demo") or cand.get(key, {}).get("plus"):
            assert r["why"], key
    known = [r["month"] for r in rows if r["month"] is not None]
    assert known == sorted(known)
    today = G.pool(today="2026-12-14")
    assert all(r["why"] for r in today if r["since"] == "2026-12-14")     # その日に登録したものは選ばない


def test_limit_30_kinds():
    """2026-12-19 オーナー「上限を30種類までに」＝腕1つで1種類・95区画は1種類・超えたら見張りが error にする"""
    import check_site_consistency as C
    import growth_yardstick as Y
    rows = [{"file": "sw2-forward.json", "arm": str(i)} for i in range(95)] + [{"file": "x-forward.json", "arm": str(i)} for i in range(29)]
    assert Y.LIMIT == 30 and Y.kinds(rows) == 30 and Y.kinds(Y.pool()) <= 30
    keep = Y.pool
    try:
        for more, bad in ((0, 0), (1, 1)):
            Y.pool = lambda *a, **k: rows + [{"file": "y-forward.json", "arm": "A"}] * more  # noqa: B023
            n = len(C.errors)
            C.check_forward_limit()
            assert len(C.errors) - n == bad
            del C.errors[n:]
    finally:
        Y.pool = keep


def test_words():
    assert G.yen(12_345) == "+1.2万円" and G.yen(-3_460) == "−3,500円" and G.yen(20) == "ほぼ0円" and G.yen(9_990) == "+1.0万円"
    assert G.man(1_713_000) == "171万円" and G.span(70.9) == "約5年11か月" and G.span(24) == "約2年" and G.span(2.3) == "約2か月"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    bad = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            try:
                f()
                print("OK ", k)
            except Exception as e:  # noqa: BLE001
                bad += 1
                print("NG ", k, type(e).__name__, str(e)[:300])
    sys.exit(1 if bad else 0)
