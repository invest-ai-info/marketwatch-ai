# -*- coding: utf-8 -*-
"""J58 9:30 までの動きのあと前場の引け・大引けまで続くか（open30_follow_lab.py）のテスト。2026-12-20 新設。

値動きはすべて作り物。確かめること＝①事前登録と定数の一致 ②5分足・1時間足の窓の値（9:00 の足は使わない・11:30 の取り方）
③行の作り方（売買代金1億円以上・主と確かめの朝の分け方）④朝ごとの idio と出来高の5分位 ⑤判定のまとめ（続く／戻る）
⑥出力に銘柄コードを出さない ⑦ワークフローと SYNC 禁忌。

実行:  python tests/test_open30_follow_lab.py     （pytest 不要。pytest でも動く）
"""
import datetime as dt
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import open30_follow_lab as O  # noqa: E402
import test_highs_trap_lab as TL  # noqa: E402

JST = TL.JST


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## J58 9:00〜9:30 の動きのあと、9:30 から前場の引け（11:30）・大引け（15:30）まで続くか" in text
    assert O.MAIN_FROM == "2026-10-08" and O.CONF_TO == "2026-10-07" and "2026-10-08 以降" in text and "2026-10-07 以前" in text
    assert [k for k, *_ in O.QS] == [f"Q{i}" for i in range(1, 7)]
    assert O.N_Q == 12 and abs(O.ALPHA - 0.05 / 12) < 1e-12 and "99.58％（0.05÷12）" in text
    assert O.MIN_TURNOVER == 1.0 and "1億円以上" in text and O.BASE_DAYS == 20 and "20営業日" in text
    assert O.MIN_ROWS == 500 and "500行未満" in text and O.COST == 0.001 and "往復 0.1％" in text
    for frag in ("m ≥ +2％", "|m| < 0.5％", "vr 上の5分の1", "vr 下の5分の3", "pos ≥ 0.9", "pos < 0.5", "idio ≥ +2％", "9:05〜9:25"):
        assert frag in text, frag


def _bars5(day, prices, start=(9, 5)):
    t = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(*start), JST)
    return [(t + dt.timedelta(minutes=5 * i), o, h, lo, c, 1000.0) for i, (o, h, lo, c) in enumerate(prices)]


def test_window_5m():
    day = "2026-10-20"
    am = _bars5(day, [(100, 101, 99, 100.5), (100.5, 102, 100, 101.5), (101.5, 103, 101, 102.5), (102.5, 103, 102, 102.8),
                      (102.8, 104, 102.5, 103)])                      # 9:05〜9:25
    late = _bars5(day, [(103, 103, 103, 104)] * 18, start=(10, 0))   # 10:00〜11:25
    w = O.window_5m(am + late, 100.0)
    p930, p1130, hi, lo, tv = w
    assert p930 == 103 and p1130 == 104 and hi == 104 and lo == 99
    assert abs(tv - 1000 * (100.5 + 101.5 + 102.5 + 102.8 + 103)) < 1e-6
    # 9:00 の足は窓に入れない（9:00 の高値 200 は無視）
    nine = _bars5(day, [(100, 200, 99, 100)], start=(9, 0))
    assert O.window_5m(nine + am, 100.0)[2] == 104
    # 11:00 より後の足が無ければ 11:30 は数えない
    assert O.window_5m(am + _bars5(day, [(103, 103, 103, 104)] * 6, start=(10, 0)), 100.0)[1] is None
    # 窓の足が3本未満なら数えない
    assert O.window_5m(am[:2], 100.0) is None


def test_window_1h():
    day = "2025-06-02"
    h = TL._1h(day, [(9, 100, 102), (10, 102, 103), (11, 103, 101), (12, 101, 100)])
    p, p1130, hi, lo, tv = O.window_1h(h, 99.0)
    assert p == 102 and p1130 == 101 and hi == 102 and lo == 99 and tv == 100 * 102
    assert O.window_1h(TL._1h(day, [(10, 100, 101)]), 100.0) is None


def _daily(days, turnover_yen=5e8):
    """毎日 終値100・出来高＝売買代金/100"""
    return [(d, 100.0, 103.0, 97.0, 100.0, turnover_yen / 100) for d in days]


def _weekdays(start, n):
    d, out = dt.date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def test_stock_rows_split_and_filter():
    days = _weekdays("2026-09-01", 40)
    daily = _daily(days)
    m5 = {d: _bars5(d, [(100, 101, 99, 100.5)] * 5) + _bars5(d, [(100.5, 101, 100, 101)] * 18, start=(10, 0)) for d in days}
    h1 = {d: TL._1h(d, [(9, 100, 102), (11, 102, 101)]) for d in days}
    A = O.stock_rows(7, daily, m5, h1)
    smp = A[:, O.C["sample"]]
    dd = [dt.date.fromordinal(int(x)).isoformat() for x in A[:, O.C["day"]]]
    assert all((d >= O.MAIN_FROM) == (s == O.MAIN) for d, s in zip(dd, smp))
    assert all(d >= days[O.BASE_DAYS] for d in dd) and (A[:, O.C["code"]] == 7).all()
    i = smp.tolist().index(O.MAIN)
    assert abs(A[i, O.C["m"]] - 0.005) < 1e-12 and abs(A[i, O.C["y1"]] - (101 / 100.5 - 1)) < 1e-12
    assert abs(A[i, O.C["y2"]] - (100 / 100.5 - 1)) < 1e-12
    j = smp.tolist().index(O.CONF)
    assert abs(A[j, O.C["m"]] - 0.02) < 1e-12 and abs(A[j, O.C["y1"]] - (101 / 102 - 1)) < 1e-12
    # 前の日の売買代金が1億円未満なら数えない
    assert len(O.stock_rows(7, _daily(days, 5e7), m5, h1)) == 0


def test_morning_stats():
    rng = np.random.default_rng(0)
    rows = []
    for day in (1000, 1001):
        for c in range(600):
            rows.append((day, c, O.MAIN, rng.normal(0.01, 0.02), 0, 0, float(c), 0.5, 2))
    rows += [(1002, c, O.MAIN, 0, 0, 0, 1, 0.5, 2) for c in range(100)]   # 500行未満の朝
    A, idio, vq = O.morning_stats(np.array(rows, float))
    assert len(A) == 1200 and set(np.unique(A[:, O.C["day"]])) == {1000, 1001}
    for day in (1000, 1001):
        m = A[:, O.C["day"]] == day
        assert abs(np.median(idio[m])) < 1e-12 and np.bincount(vq[m]).tolist() == [120] * 5
        assert (vq[m][A[m, O.C["tvr"]] >= 480] == 4).all()


def test_verdict_words():
    assert O.verdict(O.UP, O.UP, O.UP) == "✅ 法則：続く" and O.verdict(O.DOWN, O.DOWN, O.UP) == "✅ 法則：戻る"
    assert O.verdict(O.DOWN, O.DOWN, O.DOWN) == "✅ 法則：続く" and O.verdict(O.UP, O.DOWN, O.UP).startswith("見えない")
    assert O.verdict(None, O.UP, O.UP).startswith("△ 確かめ") and O.verdict(None, None, O.UP) == "見えない"


def test_analyze_and_render_no_codes():
    rng = np.random.default_rng(1)
    rows = []
    for day in range(800000, 800060):
        s = O.MAIN if day >= 800040 else O.CONF
        for c in range(520):
            m = rng.normal(0, 0.02)
            y = 0.5 * m + rng.normal(0, 0.01)                      # 上げた株ほど、そのあとも上げる
            rows.append((day, 9000 + c, s, m, y, y, rng.random() * 3, rng.random(), 3))
    res = O.analyze(np.array(rows, float))
    assert res["summary"]["Q1-y1"] == "✅ 法則：続く" and res["summary"]["Q2-y2"] == "✅ 法則：続く"
    md = O.render_md({"generated_at": "x", "prereg_sha256": "ab", "result": res})
    assert "J58" in md and "9001" not in md and "投資助言ではありません" in md


def test_m5_from_archive_scales_splits():
    import jp_m5_archive as M5A
    import tempfile
    day = "2026-10-20"
    rows = _bars5(day, [(200, 202, 198, 200)] * 5)              # 分割の前の単位（2倍）
    codes = ["7203"]
    ci, t, v = M5A.pack({"7203": rows}, codes)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "a.npz")
        np.savez_compressed(p, codes=np.array(codes), code=ci, t=t, v=v)
        arc = M5A.load(p)
        got = O.m5_days("7203", None, arc, [(day, 100, 101, 99, 100, 1e6)])
    assert list(got) == [day] and got[day][0][4] == 100 and "jp5m-archive-" in open(".github/workflows/open30-follow-lab.yml", encoding="utf-8").read()
    assert "J58 の追記" in open("PILLAR_PREREG.md", encoding="utf-8").read()


def test_workflow_and_sync_forbidden():
    wf = open(".github/workflows/open30-follow-lab.yml", encoding="utf-8").read()
    assert "python tests/test_open30_follow_lab.py" in wf and "open30-follow-lab.json open30-follow-lab.md" in wf
    assert "options: [check, run, relist]" in wf and "restore-keys: jp-bars-" in wf
    assert '"open30-follow-lab.json", "open30-follow-lab.md"' in open("check_site_consistency.py", encoding="utf-8").read()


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
            except Exception as e:  # noqa: BLE001
                fails += 1
                print(f"💥 {name}: {type(e).__name__}: {e}")
    sys.exit(1 if fails else 0)
