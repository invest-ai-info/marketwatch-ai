# -*- coding: utf-8 -*-
"""GN1（gold_night_lab.py）のテスト。2026-12-15 新設。値動きは作り物。

確かめること＝①ニューヨークとロンドンの時刻 → UTC（夏時間）②入る値＝決めた時刻から最初に動いた足の始値・出る値＝その前で最後に
動いた足の終値 ③回の一覧（Q1＝日曜と月〜木の晩・Q2＝月〜金）④市場が休みの回は数えず、抜けとも数えない ⑤売りの向き
⑥check は損益を出さない・抜けが多ければ止まる ⑦check → run を1回だけ・値のある回が変わったら数えない ⑧判定と点検の形 ⑨登録。

実行:  python tests/test_gold_night_lab.py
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
import gold_night_lab as G  # noqa: E402
import test_nikkei_overnight_lab as T  # noqa: E402

D = dt.date
UTC = dt.timezone.utc


def grid(a, b, seed=None, price=None):
    g = T.make_grid(T.utc_range(a, b), price=price, seed=seed)
    if seed is not None:
        for k in ("o", "h", "l", "c"):
            g.B[k] = g.B[k] / 38000.0 * 2000.0        # 金の値段の高さに直す
    return g


def cell(g, t):
    return g.pos[N.ymd(t.date())], t.hour * 60 + t.minute


def kill(g, t0, t1):
    t = t0
    while t < t1:
        if N.ymd(t.date()) in g.pos:
            T.dead(g, t.date(), t.hour * 60 + t.minute)
        t += dt.timedelta(minutes=1)


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## GN1 金（XAUUSD）" in text
    sec = text.split("## GN1 金（XAUUSD）")[1].split("\n## ")[0]
    assert G.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert G.CODE_FILES == ("gold_night_lab.py", "nikkei_overnight_lab.py", "nikkei_random_lab.py")
    assert (G.FIRST, G.LAST, G.SYM) == (D(2016, 1, 4), D(2026, 11, 30), "XAUUSD")
    assert (G.Q1_IN, G.Q1_OUT, G.Q2_IN, G.Q2_OUT, G.SPAN) == ((19, 0), (10, 30), (10, 30), (15, 0), 15)
    assert (G.COST, G.COST_READ, G.MIN_N, G.ALPHA, G.MAX_MISSING, G.MAX_CLOSED) == (0.30, (0.0, 0.24, 0.50, 1.00), 1000, 0.025, 0.02, 0.03)
    assert [b[2] for b in G.BLOCKS] == ["2016〜19", "2020〜23", "2024〜26"] and G.SIDE == {"Q1": 1, "Q2": -1}
    for word in ("0.30ドル", "19:00", "10:30", "15:00", "0.025", "1,000", "GN1F"):
        assert word in sec, word


def test_local_time_to_utc_follows_summer_time():
    assert G.at(G.NY, D(2024, 7, 1), (19, 0)) == dt.datetime(2024, 7, 1, 23, 0, tzinfo=UTC)      # 夏：NY＝UTC−4
    assert G.at(G.NY, D(2024, 1, 8), (19, 0)) == dt.datetime(2024, 1, 9, 0, 0, tzinfo=UTC)       # 冬：NY＝UTC−5＝次の UTC の日
    assert G.at(G.LON, D(2024, 7, 2), (10, 30)) == dt.datetime(2024, 7, 2, 9, 30, tzinfo=UTC)    # 夏：ロンドン＝UTC＋1
    assert G.at(G.LON, D(2024, 1, 9), (15, 0)) == dt.datetime(2024, 1, 9, 15, 0, tzinfo=UTC)
    # NY 17:00（スワップの時刻）は入る時刻より前・出る時刻は次の NY 17:00 より前＝またがない
    for d in (D(2024, 7, 1), D(2024, 1, 8), D(2024, 3, 11), D(2024, 10, 28)):
        t_in, t_out = G.at(G.NY, d, G.Q1_IN), G.at(G.LON, d + dt.timedelta(days=1), G.Q1_OUT)
        assert G.at(G.NY, d, (17, 0)) < t_in < t_out < G.at(G.NY, d + dt.timedelta(days=1), (17, 0))


def test_slots():
    q1, q2 = G.slots("Q1"), G.slots("Q2")
    assert q1[0] == (D(2016, 1, 3), D(2016, 1, 4)) and q1[-1][1] <= G.LAST          # 最初の晩は日曜
    assert {d.weekday() for d, _ in q1} == {6, 0, 1, 2, 3} and all((x - d).days == 1 for d, x in q1)
    assert {d.weekday() for d, _ in q2} == {0, 1, 2, 3, 4} and all(d == x for d, x in q2)
    assert q2[0][0] == G.FIRST and q2[-1][0] == G.LAST and len(q1) == len(q2)


def test_entry_and_exit_bars():
    g = grid(D(2024, 6, 30), D(2024, 7, 5))
    with T.patched():
        pass
    saved = (G.FIRST, G.LAST)
    G.FIRST, G.LAST = D(2024, 7, 1), D(2024, 7, 5)
    try:
        t_in = G.at(G.NY, D(2024, 7, 1), G.Q1_IN)
        k, m = cell(g, t_in)
        T.dead(g, t_in.date(), m)                                    # 19:00 の足は動かない → 19:01 の始値
        r = next(x for x in G.measure(g, "Q1") if x["d"] == D(2024, 7, 1))
        assert r["E"] == (float(g.B["o"][k, m + 1]), t_in + dt.timedelta(minutes=1)) and not r["closed"]
        t_out = G.at(G.LON, D(2024, 7, 2), G.Q1_OUT)
        k2, m2 = cell(g, t_out)
        assert r["X"] == (float(g.B["c"][k2, m2 - 1]), t_out - dt.timedelta(minutes=1))      # 10:29 の終値
        p, e = G.pnl([r], "Q1")
        assert abs(p[0] - (r["X"][0] - r["E"][0])) < 1e-9 and e[0] == r["E"][0]
        s = next(x for x in G.measure(g, "Q2") if x["d"] == D(2024, 7, 2))
        assert s["E"][1] == t_out and s["X"][1] == G.at(G.LON, D(2024, 7, 2), G.Q2_OUT) - dt.timedelta(minutes=1)
        p2, _ = G.pnl([s], "Q2")
        assert abs(p2[0] + (s["X"][0] - s["E"][0])) < 1e-9          # 売り＝向きが逆
        # 入る 15分に足が無い＝抜け（休みではない）
        kill(g, G.at(G.NY, D(2024, 7, 2), G.Q1_IN), G.at(G.NY, D(2024, 7, 2), G.Q1_IN) + dt.timedelta(minutes=15))
        r2 = next(x for x in G.measure(g, "Q1") if x["d"] == D(2024, 7, 2))
        assert r2["E"] is None and not r2["closed"]
        # 出る日のロンドンの朝に1本も無い＝市場が休み
        kill(g, G.at(G.LON, D(2024, 7, 4), (0, 0)), G.at(G.LON, D(2024, 7, 4), (16, 0)))
        M = G.measure(g, "Q1")
        r3 = next(x for x in M if x["n"] == D(2024, 7, 4))
        assert r3["closed"] and r3 not in G.counted(M)
        c = G.coverage(M)
        assert c["closed"] == 1 and c["no_entry"] == 1 and c["both"] == c["slots"] - 2
        assert abs(c["missing_ratio"] - 1 / c["open"]) < 1e-12 and c["closed_examples"] == ["2024-07-04"]
        assert next(x for x in G.measure(g, "Q2") if x["d"] == D(2024, 7, 4))["closed"]
    finally:
        G.FIRST, G.LAST = saved


def test_verdict():
    s = {"n": 2000, "mean": 0.02, "pts": 0.4, "t": 2.5, "p": 0.006}
    ok = {"a": {"n": 9, "mean": 0.01}, "b": {"n": 9, "mean": 0.02}}
    assert G.verdict("Q1", s, ok)[0] == "plus"
    assert G.verdict("Q1", dict(s, n=999), ok)[0] == "stop"
    assert G.verdict("Q1", dict(s, mean=-0.01), ok)[0] == "stop"
    assert G.verdict("Q2", dict(s, p=0.03), ok)[0] == "stop"            # 0.025 の関門
    assert "時期" in G.verdict("Q1", s, dict(ok, b={"n": 9, "mean": -0.01}))[1]


def write_prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## GN1 金（XAUUSD）（2026-12-15 登録）\n道具の指紋 `{G.code_sha()[:12]}`\n")


def test_check_then_run_once():
    saved = (G.FIRST, G.LAST, G.MIN_N, G.BLOCKS, G.YEARS, G.N_BOOT)
    G.FIRST, G.LAST, G.MIN_N, G.YEARS, G.N_BOOT = D(2024, 3, 4), D(2024, 11, 29), 100, (2024,), 200
    G.BLOCKS = ((D(2024, 1, 1), D(2024, 6, 1), "前"), (D(2024, 6, 1), D(2024, 9, 1), "中"), (D(2024, 9, 1), D(2025, 1, 1), "後"))
    try:
        g = grid(D(2024, 3, 3), D(2024, 11, 29), seed=11)
        with tempfile.TemporaryDirectory() as tmp:
            oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
            kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None)
            with T.pytest_raises(SystemExit):
                G.evaluate("check", g, **kw)                             # 登録の文が無い
            write_prereg(tmp)
            with T.pytest_raises(SystemExit):
                G.evaluate("run", g, **kw)                               # check がまだ
            d = G.evaluate("check", g, **kw)
            assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d
            md = open(om, encoding="utf-8").read()
            assert "損益は出さない" in md and "判定（1回だけ）" not in md and "勝ち" not in md
            c = d["counts"]["coverage"]
            assert c["Q1"]["both"] == c["Q1"]["slots"] > 150 and set(c["Q1"]["entry_utc_hours"]) == {"0", "23"}   # 冬と夏
            g2 = grid(D(2024, 3, 3), D(2024, 11, 29), seed=11)
            kill(g2, G.at(G.NY, D(2024, 5, 6), G.Q1_IN), G.at(G.NY, D(2024, 5, 6), G.Q1_IN) + dt.timedelta(minutes=15))
            with T.pytest_raises(SystemExit):
                G.evaluate("run", g2, **kw)                              # 値のある回が check のときと違う
            d = G.evaluate("run", g, **kw)
            assert d["stage"] == "done", d.get("note")
            for q in G.QS:
                v, r = d["verdicts"][q], d["result"][q]
                assert v["status"] in ("plus", "stop") and v["n"] == r["main"]["n"] == c[q]["both"]
                assert abs(v["mean"] * 100 - r["main"]["mean"]) < 1e-4 and set(r["tables"]["cost"]) == {"0", "0.24", "0.3", "0.5", "1"}
                assert sum(b["n"] for b in r["blocks"].values()) == v["n"] and len(r["tables"]["risk"]["worst"]) == 5
            lg = d["result"]["legs"]
            parts = sum(lg[k]["gross_pts"] for k in list(lg)[1:5])
            assert lg["n"] > 100 and abs(parts - lg["ただ持つ：ロンドン 15:00 → 次の 15:00"]["gross_pts"]) < 0.05
            md = open(om, encoding="utf-8").read()
            assert "判定（1回だけ）" in md and "1日を分ける" in md and "投資助言ではありません" in md
            with T.pytest_raises(SystemExit):
                G.evaluate("run", g, **kw)                               # 1回だけ
            aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
            assert any("GN1" in k and "Q1" in k for k in aud) and any("GN1" in k and "Q2" in k for k in aud)
        # 抜けが多ければ check で止まる
        g3 = grid(D(2024, 3, 3), D(2024, 11, 29), seed=11)
        for d0, _ in G.slots("Q1")[:12]:
            kill(g3, G.at(G.NY, d0, G.Q1_IN), G.at(G.NY, d0, G.Q1_IN) + dt.timedelta(minutes=15))
        with tempfile.TemporaryDirectory() as tmp:
            write_prereg(tmp)
            d = G.evaluate("check", g3, root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"), log=lambda s: None)
            assert d["stage"] == "check_stopped" and any("無い割合" in s for s in d["stops"])
    finally:
        G.FIRST, G.LAST, G.MIN_N, G.BLOCKS, G.YEARS, G.N_BOOT = saved


def test_audit_rows_shape():
    saved = (G.FIRST, G.LAST)
    G.FIRST, G.LAST = D(2024, 7, 1), D(2024, 7, 5)
    try:
        g = grid(D(2024, 6, 30), D(2024, 7, 5))
        a = G.audit_rows(G.counted(G.measure(g, "Q1")), "Q1")[0]
        assert a["study"] == "GN1-Q1" and a["side"] == 1 and a["market"] == "commodity" and a["symbol"] == "XAUUSD"
        assert a["entry_time"] == "2024-06-30T23:00:00+00:00" and a["exit_time"] == "2024-07-01T09:30:00+00:00"
        b = G.audit_rows(G.counted(G.measure(g, "Q2")), "Q2")
        assert b[0]["side"] == -1 and b[0]["entry_time"] == "2024-07-01T09:30:00+00:00" and b[0]["exit_time"] == "2024-07-01T14:00:00+00:00"
        assert all(abs(x["gross"] - x["cost"] - x["net"]) < 1e-5 for x in b)
    finally:
        G.FIRST, G.LAST = saved


def test_prep_builds_the_year():
    import lzma
    saved = (G.FIRST, G.LAST)
    G.FIRST, G.LAST = D(2024, 7, 1), D(2024, 7, 3)
    try:
        rec = np.zeros(3, dtype=N.DT_BI5)
        rec["t"], rec["o"], rec["c"], rec["l"], rec["h"], rec["v"] = [0, 60, 86340], 2300500, 2300900, 2300100, 2301000, 1.0
        body = lzma.compress(rec.tobytes())
        with tempfile.TemporaryDirectory() as tmp:
            raw, bars = os.path.join(tmp, "raw"), os.path.join(tmp, "bars")
            G.prep(2024, raw=raw, bars=bars, log=lambda s: None, getter=lambda d: body)
            g = G.L.load_grid(bars)
            assert [N.to_date(x) for x in g.B["dates"]] == [D(2024, 6, 30), D(2024, 7, 1), D(2024, 7, 2), D(2024, 7, 3)]
            assert g.B["o"][0, 0] == 2300.5 and g.B["c"][0, 1439] == 2300.9 and g.live[0, 1] and not g.live[0, 2]
    finally:
        G.FIRST, G.LAST = saved


def test_workflow_and_registrations():
    import check_site_consistency as C
    import verified_list as V
    y = open(".github/workflows/gold-night-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in y and "schedule" not in y and "options: [check, run]" in y
    assert "xau-bars-${{ matrix.year }}-v1" in y and "python tests/test_gold_night_lab.py" in y
    assert all(str(yr) in y for yr in G.YEARS) and '"$n" -lt 11' in y
    assert "git add gold-night-lab.json gold-night-lab.md verified-list.md" in y
    assert any(p == "gold-night-lab.json" and sec == "GN1" for p, _n, sec in V.SOURCES)
    assert "gold-night-lab.json" in C.SYNC_FORBIDDEN and "gold-night-lab.md" in C.SYNC_FORBIDDEN
    assert "gold-night-lab.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
