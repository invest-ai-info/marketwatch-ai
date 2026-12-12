# -*- coding: utf-8 -*-
"""NR10（nikkei_overnight_lab.py）のテスト。2026-12-13 新設。値動きは作り物。

確かめること＝①日本時間と UTC のファイルの対応（8:45 の寄りは前の UTC の日の 23:45・月曜の寄りは日曜のファイル・
引けは 2024-11-05 から 15:45）②入る値＝引けの直前 15分で最後に動いた足の終値・出る値＝8:45〜8:49 で最初に動いた足の始値
（動かない足・値の無い分は飛ばす）③晩の種類（平日・週末・連休の前）④1晩の値幅が時刻どおり ⑤配当落ちの前の晩
⑥check は損益を出さない・NR1 の置き場と合わなければ止まる・無い晩が多ければ止まる ⑦check → run を1回だけ・
値のある晩が変わったら数えない ⑧判定（plus／stop）と点検の形 ⑨取得 → 置き場 → 読み込み ⑩登録。

実行:  python tests/test_nikkei_overnight_lab.py
"""
import contextlib
import datetime as dt
import json
import lzma
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_overnight_lab as O  # noqa: E402

D = dt.date


@contextlib.contextmanager
def patched(**kw):
    saved = {k: getattr(O, k) for k in kw}
    for k, v in kw.items():
        setattr(O, k, v)
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(O, k, v)


def utc_range(a, b):
    out, d = [], a
    while d <= b:
        if d.weekday() != 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def make_grid(days, price=None, seed=None):
    """UTC の日ごとに 1440本・全部動いた足。price(日の番号, 分)→値（既定＝通しの分で 0.01 ずつ上がる）"""
    n = len(days)
    base = np.array([(d - days[0]).days * O.M_DAY for d in days], float)[:, None] + np.arange(O.M_DAY)[None, :]
    if seed is not None:
        rng = np.random.default_rng(seed)
        steps = rng.normal(0, 8.0, base.shape).ravel()
        c = (38000.0 + np.cumsum(steps)).reshape(base.shape)
    elif price is None:
        c = 30000.0 + 0.01 * base
    else:
        c = price(base)
    o = c.copy()
    B = {"dates": np.array([N.ymd(d) for d in days], np.int64), "o": o, "c": c, "h": c + 1.0, "l": c - 1.0, "v": np.ones_like(c)}
    return O.Grid(B)


def dead(g, d_utc, m, nan=False):
    k = g.pos[N.ymd(d_utc)]
    for key in ("o", "h", "l", "c"):
        g.B[key][k, m] = np.nan if nan else g.B["c"][k, m]
    g.B["v"][k, m] = 0.0
    g.live[k, m] = False


def tse_between(a, b, holidays=()):
    return [d for d in utc_range(a, b) if d.weekday() < 5 and d not in holidays]


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR10 日経225先物" in text
    sec = text.split("## NR10 日経225先物")[1].split("\n## ")[0]
    assert O.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert O.CODE_FILES == ("nikkei_overnight_lab.py", "nikkei_random_lab.py")
    assert (O.FIRST, O.LAST, O.SWITCH) == (D(2021, 1, 4), D(2026, 11, 30), D(2024, 11, 5))
    assert (O.CLOSE_OLD, O.CLOSE_NEW, O.OPEN, O.CLOSE_SPAN, O.OPEN_SPAN) == (915, 945, 525, 15, 5)
    assert (O.COST, O.COST_READ, O.MIN_N, O.ALPHA, O.MAX_MISSING) == (1.0, (0.0, 2.0, 5.0, 14.0), 500, 0.05, 0.02)
    assert (O.OLD_SHARE_MIN, O.OLD_BAD_MAX, O.N_BOOT) == (0.90, 0.005, 10000)
    assert [b[2] for b in O.BLOCKS] == ["2021〜22", "2023〜24", "2025〜26"]
    for w in ("15:15", "15:45", "8:45", "2024-11-05", "1点", "板寄せ", "手数料", "平日の晩", "週末", "連休", "片側 p", "0.05",
              "500", "3つの2年", "2021〜22", "2023〜24", "2025〜26", "R7", "NR9", "OCL-X0", "NY連銀", "14:59", "9:00", "配当落ち",
              "NR10F", "数え直し", "check", "1回だけ", "A6", "A7", "Dukascopy", "BigBoss", "前向き", "検出力"):
        assert w in sec, w


def test_time_to_utc_file():
    assert O.slot(D(2024, 11, 5), O.OPEN) == (D(2024, 11, 4), 1425)            # 8:45 の寄り＝前の UTC の日の 23:45
    assert O.slot(D(2024, 10, 28), O.OPEN) == (D(2024, 10, 27), 1425)          # 月曜の寄りは日曜のファイル
    assert O.slot(D(2024, 11, 1), O.close_min(D(2024, 11, 1)) - 1) == (D(2024, 11, 1), 374)   # 15:14
    assert O.slot(D(2024, 11, 5), O.close_min(D(2024, 11, 5)) - 1) == (D(2024, 11, 5), 404)   # 15:44
    assert O.close_min(D(2024, 11, 1)) == 915 and O.close_min(D(2024, 11, 5)) == 945
    assert O.slot(D(2024, 11, 5), 9 * 60) == (D(2024, 11, 5), 0)
    assert O.slot(D(2024, 11, 5), 22 * 60) == (D(2024, 11, 5), 780)
    assert O.slot(D(2024, 11, 6), 6 * 60) == (D(2024, 11, 5), 1260)
    days = O.utc_days(2021)
    assert days[0] == D(2021, 1, 3) and all(d.weekday() != 5 for d in days) and days[-1] == D(2021, 12, 31)
    assert O.utc_days(2026)[-1] == D(2026, 11, 30) and O.utc_days(2022)[0] == D(2022, 1, 2)


def test_first_and_last_live_skip_quiet_bars():
    days = utc_range(D(2024, 10, 27), D(2024, 11, 8))
    g = make_grid(days)
    d = D(2024, 10, 30)
    e = O.last_live(g, d, O.close_min(d), O.CLOSE_SPAN)
    assert e[1] == 914 and abs(e[0] - g.B["c"][g.pos[N.ymd(d)], 374]) < 1e-9
    dead(g, d, 374)                       # 15:14 が動かない（取引量0・高値＝安値）
    dead(g, d, 373, nan=True)             # 15:13 は値が無い
    assert O.last_live(g, d, O.close_min(d), O.CLOSE_SPAN)[1] == 912
    for m in range(360, 375):
        dead(g, d, m)
    assert O.last_live(g, d, O.close_min(d), O.CLOSE_SPAN) is None   # 15:00〜15:14 に動いた足が無い＝入る値なし（14:59 は使わない）
    n = D(2024, 10, 31)
    dead(g, D(2024, 10, 30), 1425)        # 8:45 が動かない → 8:46 の始値
    x = O.first_live(g, n, O.OPEN, O.OPEN_SPAN)
    assert x[1] == O.OPEN + 1 and abs(x[0] - g.B["o"][g.pos[N.ymd(D(2024, 10, 30))], 1426]) < 1e-9
    for m in range(1425, 1430):
        dead(g, D(2024, 10, 30), m)
    assert O.first_live(g, n, O.OPEN, O.OPEN_SPAN) is None            # 8:50 以降は使わない


def test_night_kinds():
    tse = tse_between(D(2024, 10, 28), D(2024, 11, 8), holidays={D(2024, 11, 4)})
    ns = {d: (n, k) for d, n, k in O.nights(tse)}
    assert ns[D(2024, 10, 31)] == (D(2024, 11, 1), "weekday")
    assert ns[D(2024, 11, 1)] == (D(2024, 11, 5), "weekend")
    assert D(2024, 11, 8) not in ns                                  # 最後の日は持たない
    tse2 = tse_between(D(2025, 4, 28), D(2025, 5, 9), holidays={D(2025, 4, 29), D(2025, 5, 5), D(2025, 5, 6)})
    ns2 = {d: (n, k) for d, n, k in O.nights(tse2)}
    assert ns2[D(2025, 4, 28)] == (D(2025, 4, 30), "holiday") and ns2[D(2025, 5, 2)] == (D(2025, 5, 7), "weekend")


def test_night_move_follows_the_clock():
    days = utc_range(D(2024, 10, 27), D(2024, 11, 8))
    g = make_grid(days)                   # 値＝通しの分 × 0.01 → 1晩の値幅＝分の数 × 0.01
    tse = tse_between(D(2024, 10, 28), D(2024, 11, 8), holidays={D(2024, 11, 4)})
    M = O.measure(g, O.nights(tse))
    rows, p, e = O.legs(M, "E", "X")
    by = {r["d"]: pp for r, pp in zip(rows, p)}
    assert abs(by[D(2024, 10, 30)] - 0.01 * (24 * 60 - 914 + 525)) < 1e-6      # 15:14 の終値 → 次の 8:45 の始値（1051分）
    assert abs(by[D(2024, 11, 6)] - 0.01 * (24 * 60 - 944 + 525)) < 1e-6       # 2024-11-05 から 15:44 → 8:45（1021分）
    assert D(2024, 11, 1) not in by                                             # 週末の晩は主に入らない
    rw, pw, _ = O.legs(M, "E", "X", ("weekend",))
    assert [r["d"] for r in rw] == [D(2024, 11, 1)] and abs(pw[0] - 0.01 * (4 * 1440 - 914 + 525)) < 1e-6   # 金 15:14 → 火 8:45
    r = next(x for x in M if x["d"] == D(2024, 10, 30))
    assert r["C1459"][1] == 899 and r["O0900"][1] == 540 and r["P2200"][1] == 1319 and r["P0600"][1] == 359 and r["EN"][1] == 914


def test_stat_and_verdict():
    s = O.stat([10.0, 30.0, -10.0, 20.0], [40000.0] * 4, cost=1.0)
    assert s["n"] == 4 and abs(s["pts"] - 11.5) < 1e-9 and abs(s["gross_pts"] - 12.5) < 1e-9 and s["win"] == 0.75
    assert abs(s["mean"] - 11.5 / 40000 * 100) < 1e-5
    blocks_ok = {k: {"n": 10, "mean": 0.01} for k in ("a", "b", "c")}
    good = {"n": 600, "mean": 0.07, "pts": 25.0, "t": 2.1, "p": 0.018}
    assert O.verdict(good, blocks_ok)[0] == "plus"
    assert O.verdict(dict(good, n=499), blocks_ok)[0] == "stop"
    assert O.verdict(dict(good, p=0.05), blocks_ok)[0] == "stop"
    assert O.verdict(dict(good, mean=-0.01, pts=-3.0), blocks_ok)[0] == "stop"
    assert O.verdict(good, dict(blocks_ok, b={"n": 10, "mean": -0.001}))[0] == "stop"
    lo, hi = O.month_ci(np.array([10.0] * 60), np.array([40000.0] * 60), [f"2025-{1 + i // 10:02d}" for i in range(60)])
    assert abs(lo - 9 / 400) < 1e-9 and abs(hi - 9 / 400) < 1e-9


def test_dividend_nights():
    tse = tse_between(D(2025, 3, 1), D(2025, 10, 10), holidays={D(2025, 3, 20), D(2025, 9, 15), D(2025, 9, 23)})
    with patched(FIRST=D(2025, 3, 3), LAST=D(2025, 10, 10)):
        got = O.div_nights(tse)
    assert got == {D(2025, 3, 27), D(2025, 9, 26)}          # 権利付きの最終日（3/31・9/30 の2つ前の東証の日）


def write_prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## NR10 日経225先物（2026-12-13 登録）\n道具の指紋 `{O.code_sha()[:12]}`\n")


def old_from(g):
    """新しい置き場の 9:00〜14:59 から NR1 と同じ形（抜けは前の終値で埋める）を作る"""
    B = g.B
    keep = [k for k, x in enumerate(B["dates"]) if N.to_date(x).weekday() < 5]
    return {"dates": B["dates"][keep].copy(), "o": B["o"][keep, :360].copy(), "c": B["c"][keep, :360].copy(),
            "h": B["h"][keep, :360].copy(), "l": B["l"][keep, :360].copy(), "v": B["v"][keep, :360].copy()}


def flow_data():
    days = utc_range(D(2024, 9, 1), D(2025, 1, 31))
    g = make_grid(days, seed=7)
    tse = tse_between(D(2024, 9, 2), D(2025, 1, 31), holidays={D(2024, 9, 16), D(2024, 9, 23), D(2024, 10, 14), D(2024, 11, 4),
                                                                D(2024, 12, 31), D(2025, 1, 1), D(2025, 1, 2), D(2025, 1, 3)})
    return g, tse


def test_check_reports_no_money_and_stops_on_bad_data():
    g, tse = flow_data()
    with tempfile.TemporaryDirectory() as tmp, patched(MIN_N=50):
        write_prereg(tmp)
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None)
        d = O.evaluate("check", g, tse, old=old_from(g), **kw)
        assert d["stage"] == "checked" and not d["stops"]
        text = json.dumps(d, ensure_ascii=False)
        assert "verdicts" not in d and "result" not in d and '"pts"' not in text and '"mean"' not in text   # 損益は出さない
        c = d["counts"]
        assert c["coverage"]["weekday"]["missing_ratio"] == 0 and c["old_compare"]["bad"] == 0
        assert c["coverage"]["exit_minutes_after_open"] == {"0": c["coverage"]["weekday"]["both"]}
        assert c["coverage"]["entry_minutes_before_close"] == {"1": c["coverage"]["weekday"]["both"]}
        assert c["slots"]["次の朝 8:45〜8:59"] == 1.0
        old = old_from(g)
        old["c"][5:10, 100] += 3.0                                     # NR1 の置き場と値が合わない日
        d = O.evaluate("check", g, tse, old=old, **kw)
        assert d["stage"] == "check_stopped" and any("合わない" in s for s in d["stops"])
        d = O.evaluate("check", g, tse, old=None, **kw)
        assert d["stage"] == "check_stopped"                           # 比べられない＝止まる
        with pytest_raises(SystemExit):
            O.evaluate("run", g, tse, **kw)                            # 止まった check のあとは数えない
        for d_ in tse[:6]:                                             # 6晩の 8:45〜8:49 が動かない
            u, _ = O.slot(d_, O.OPEN)
            for m in range(1425, 1430):
                dead(g, u, m)
        d = O.evaluate("check", g, tse, old=old_from(g), **kw)
        assert d["stage"] == "check_stopped" and any("無い割合" in s for s in d["stops"])


class pytest_raises:
    def __init__(self, exc):
        self.exc = exc

    def __enter__(self):
        return self

    def __exit__(self, et, ev, tb):
        assert et is not None and issubclass(et, self.exc), f"{self.exc.__name__} が出ない"
        return True


def test_check_then_run_once():
    g, tse = flow_data()
    with tempfile.TemporaryDirectory() as tmp, patched(MIN_N=50):
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None)
        with pytest_raises(SystemExit):
            O.evaluate("check", g, tse, old=old_from(g), **kw)          # 登録の文が無い
        write_prereg(tmp)
        with pytest_raises(SystemExit):
            O.evaluate("run", g, tse, **kw)                            # check がまだ
        O.evaluate("check", g, tse, old=old_from(g), **kw)
        g2, _ = flow_data()
        dead(g2, tse[10], 374)
        for m in range(360, 375):
            dead(g2, tse[10], m)
        with pytest_raises(SystemExit):
            O.evaluate("run", g2, tse, **kw)                           # 値のある晩が check のときと違う
        d = O.evaluate("run", g, tse, **kw)
        assert d["stage"] == "done", d.get("note")
        v = d["verdicts"]["Q1"]
        assert v["status"] in ("plus", "stop") and v["n"] == d["result"]["Q1"]["n"] > 50
        assert abs(v["mean"] * 100 - d["result"]["Q1"]["mean"]) < 1e-4 and v["lo"] <= v["mean"] <= v["hi"]
        T = d["result"]["tables"]
        assert set(T["cost"]) == {"0", "1", "2", "5", "14"} and T["cost"]["1"]["n"] == v["n"]
        assert T["kind"]["weekday"]["n"] == v["n"] and T["kind"]["all"]["n"] > v["n"]
        assert sum(T["weekday"][w]["n"] for w in "月火水木") == v["n"]
        tm = T["times"]
        parts = tm["14:59 → 日中の引け"]["gross_pts"] + tm["日中の引け → 8:45（主）"]["gross_pts"] + tm["8:45 → 9:00"]["gross_pts"]
        assert abs(parts - tm["14:59 → 9:00（NR9 の時刻）"]["gross_pts"]) < 0.05
        sp = T["split"]
        assert abs(sum(sp[k]["gross_pts"] for k in sp if k != "n") - T["cost"]["0"]["gross_pts"]) < 0.05
        assert T["night_day"]["n"] > 0 and len(T["risk"]["worst"]) == 5
        md = open(om, encoding="utf-8").read()
        assert "判定（1回だけ）" in md and "時刻を変える" in md and "投資助言ではありません" in md
        with pytest_raises(SystemExit):
            O.evaluate("run", g, tse, **kw)                            # 1回だけ
        aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
        assert any("NR10" in k for k in aud)


def test_audit_rows_shape():
    days = utc_range(D(2024, 10, 27), D(2024, 11, 8))
    g = make_grid(days)
    tse = tse_between(D(2024, 10, 28), D(2024, 11, 8), holidays={D(2024, 11, 4)})
    rows, p, e = O.legs(O.measure(g, O.nights(tse)), "E", "X")
    A = O.audit_rows(rows, p, e)
    a = A[0]
    assert a["study"] == "NR10" and a["side"] == 1 and a["unit"] == "pct" and a["market"] == "index"
    assert a["entry_time"] == "2024-10-28T15:15:00+09:00" and a["exit_time"] == "2024-10-29T08:45:00+09:00"
    after = next(x for x in A if x["entry_time"].startswith("2024-11-06"))
    assert after["entry_time"] == "2024-11-06T15:45:00+09:00"
    assert all(abs(x["gross"] - x["cost"] - x["net"]) < 1e-5 and "stop_price" not in x and "r" not in x for x in A)


def pack(rows):
    a = np.zeros(len(rows), dtype=N.DT_BI5)
    for i, (t, o, c, lo, h, v) in enumerate(rows):
        a[i] = (t, o, c, lo, h, v)
    return a.tobytes()


def test_prep_keeps_the_whole_day():
    days = [D(2021, 1, 3), D(2021, 1, 4)]
    body = pack([(m * 60, 30000_000 + m, 30001_000 + m, 29999_000, 30002_000 + m, 1.0) for m in (0, 359, 360, 1425, 1439)])
    with tempfile.TemporaryDirectory() as tmp:
        raw, out = os.path.join(tmp, "raw"), os.path.join(tmp, "bars")
        saved = O.utc_days
        O.utc_days = lambda y: days
        try:
            O.prep(2021, raw, out, workers=1, log=lambda s: None, getter=lambda d: lzma.compress(body, format=lzma.FORMAT_ALONE))
        finally:
            O.utc_days = saved
        g = O.load_grid(out)
        assert list(g.B["dates"]) == [20210103, 20210104] and g.B["o"].shape == (2, 1440)
        k = g.pos[20210104]
        assert abs(g.B["o"][k, 1425] - 30001.425) < 1e-9 and abs(g.B["c"][k, 1439] - 30002.439) < 1e-9
        assert np.isnan(g.B["o"][k, 1000]) and g.live[k, 1425] and not g.live[k, 1000]   # 値の無い分は空のまま（埋めない）


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-overnight-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "python -u nikkei_overnight_lab.py" in wf and "options: [check, run]" in wf
    assert "tests/test_nikkei_overnight_lab.py" in wf and "verified_list.py" in wf and "nkn-bars-${{ matrix.year }}-v1" in wf
    assert "nkr-bars-${{ matrix.year }}-v1" in wf and "--old-bars nkr-bars" in wf
    assert "git add nikkei-overnight-lab.json nikkei-overnight-lab.md" in wf and "schedule" not in wf
    import check_site_consistency as C
    assert {"nikkei-overnight-lab.json", "nikkei-overnight-lab.md"} <= set(C.SYNC_FORBIDDEN)
    import verified_list as V
    assert any(s[0] == "nikkei-overnight-lab.json" and s[2] == "NR10" for s in V.SOURCES)
    assert "nikkei-overnight-lab.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
