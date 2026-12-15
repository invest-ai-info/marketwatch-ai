# -*- coding: utf-8 -*-
"""WR1（weekly_reversal_lab.py）のテスト。2026-12-15 新設。値動きは作り物。

確かめること＝①週の表（月曜〜日曜）②組の決まり（売買代金・業種5銘柄以上）③物差しは決める週までの値だけ（先読みしない）
④持つ1週間＝次の週の最初の寄り → その次の週の最初の寄り ⑤判定 ⑥check は損益を出さない → run を1回だけ ⑦登録。

実行:  python tests/test_weekly_reversal_lab.py
"""
import datetime as dt
import json
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import weekly_reversal_lab as W  # noqa: E402

D = dt.date


def raises(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def bdays(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.toordinal())
        d += dt.timedelta(days=1)
    return np.array(out, np.int64)


def make(n_stocks=120, n_days=300, start=D(2012, 1, 2), revert=0.5, seed=3, vol=2e6, n_sec=6):
    """週ごとに業種の中でばらばらに動き、次の週に revert の割合だけ戻る株の束"""
    rng = np.random.default_rng(seed)
    days = bdays(start, n_days)
    series, sectors = {}, {}
    for i in range(n_stocks):
        code = f"{1000 + i}"
        sectors[code] = f"S{i % n_sec}"
        c = np.empty(n_days)
        p, prev = 1000.0, 0.0
        for w in range(n_days // 5):
            shock = rng.normal(0, 0.03)
            wk = shock - revert * prev
            prev = shock
            for k in range(5):
                p *= 1 + wk / 5
                c[w * 5 + k] = p
        o = np.r_[c[0], c[:-1]]
        vals = np.stack([o, np.maximum(o, c), np.minimum(o, c), c, np.full(n_days, vol)], axis=1)
        series[code] = (days, vals)
    Wk, first, last = W.week_table(days)
    return W.panel(series, sectors, Wk, first, last), series, sectors, days


META = {"n_codes": 120, "missing": 0, "store": {"daily_range": "from:1990"}, "full_daily": True}


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## WR1 " in text
    sec = text.split("## WR1 ")[1].split("\n## ")[0]
    assert W.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert W.CODE_FILES == ("weekly_reversal_lab.py", "momentum_lab.py")
    assert (W.TV_MIN, W.TV_BARS, W.FRAC, W.MIN_UNIVERSE, W.MIN_IND, W.COST, W.ALPHA, W.MIN_WEEKS) == (10.0, 20, 0.10, 100, 5, 0.001, 0.025, 200)
    for word in ("10億円", "10％", "0.1％", "0.025", "2013年", "上場をやめた"):
        assert word in sec, word


def test_week_table():
    days = bdays(D(2024, 1, 1), 12)                 # 月曜から
    Wk, first, last = W.week_table(days)
    assert len(Wk) == 3 and list(np.diff(Wk)) == [1, 1]
    assert D.fromordinal(int(first[0])) == D(2024, 1, 1) and D.fromordinal(int(last[0])) == D(2024, 1, 5)
    assert D.fromordinal(int(last[2])) == D(2024, 1, 16)


def test_universe_rules():
    T, *_ = make(vol=2e6)                            # 1000円 × 200万株＝20億円
    j = W.decision_weeks(T, D(2012, 1, 1), D(2030, 1, 1))[10]
    m, ret, hold = W.universe(T, j)
    assert m.sum() == 120
    T2, *_ = make(vol=2e5)                           # 2億円＝足りない
    assert W.universe(T2, j)[0].sum() == 0
    T["sector"][:4] = 99                             # 4銘柄だけの業種は組に入れない
    assert W.universe(T, j)[0].sum() == 116


def test_no_lookahead_and_hold_window():
    T, series, sectors, days = make()
    js = W.decision_weeks(T, D(2012, 1, 1), D(2030, 1, 1))
    j = js[10]
    m, ret, hold = W.universe(T, j)
    code0 = sorted(series)[0]
    d, v = series[code0]
    last_j, last_p = T["last"][j], T["last"][j - 1]
    c = dict(zip(d.tolist(), v[:, 3]))
    o = dict(zip(d.tolist(), v[:, 0]))
    assert abs(ret[0] - (c[int(last_j)] / c[int(last_p)] - 1)) < 1e-6
    f1 = int(days[np.searchsorted(days, last_j) + 1])
    f2 = int(days[np.searchsorted(days, T["last"][j + 1]) + 1])
    assert abs(hold[0] - (o[f2] / o[f1] - 1)) < 1e-6
    v2 = v.copy()
    v2[d > last_j] *= 3.0                            # 決める日よりあとを変えても、その週の物差しは変わらない
    s2 = dict(series)
    s2[code0] = (d, v2)
    Wk, first, last = W.week_table(days)
    T2 = W.panel(s2, sectors, Wk, first, last)
    assert abs(W.universe(T2, j)[1][0] - ret[0]) < 1e-9


def test_reversal_is_found_and_verdict():
    T, *_ = make(revert=0.6)
    recs = W.records(T, D(2012, 1, 1), D(2030, 1, 1))
    assert len(recs) >= 50 and all(r["k"] == 12 for r in recs)
    q1 = W.stats([W.value(r, "Q1") for r in recs])
    assert q1["mean"] > 0 and W.stats([W.value(r, "Q2") for r in recs])["mean"] > 0
    era = lambda m: {name: {"mean": m} for _, name, _, _ in W.ERAS}  # noqa: E731
    assert W.verdict("Q1", {"n": 50, "mean": 1, "t": 9, "p": 0, "eras": era(1)})[0] == "hold"
    assert W.verdict("Q1", {"n": 500, "mean": -0.001, "t": -1, "p": 0.8, "eras": era(1)})[1].startswith("✕ 費用後マイナス")
    assert W.verdict("Q2", {"n": 500, "mean": 0.001, "t": 1, "p": 0.2, "eras": era(1)})[1].startswith("✕ 差なし")
    e = era(1)
    e["昔（〜2012年）"] = {"mean": -1}
    assert W.verdict("Q1", {"n": 500, "mean": 0.001, "t": 4, "p": 0.0001, "eras": e})[1].startswith("✕ 時代でそろわない")
    assert W.verdict("Q2", {"n": 500, "mean": 0.001, "t": 4, "p": 0.0001, "eras": era(1)})[0] == "go"


def test_check_then_run_once():
    T, *_ = make(n_days=2400, start=D(2008, 1, 7), n_sec=24)
    with tempfile.TemporaryDirectory() as tmp:
        pre = os.path.join(tmp, W.PREREG)
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        open(pre, "w", encoding="utf-8").write("まだ")
        assert raises(lambda: W.evaluate("check", T, META, root=tmp, out_json=oj, out_md=om))
        open(pre, "w", encoding="utf-8").write(W.code_sha()[:12])
        assert raises(lambda: W.evaluate("run", T, META, root=tmp, out_json=oj, out_md=om))
        d = W.evaluate("check", T, dict(META, full_daily=False), root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "check_stopped"
        assert raises(lambda: W.evaluate("run", T, META, root=tmp, out_json=oj, out_md=om))
        d = W.evaluate("check", T, META, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "checked", d.get("stops")
        md = open(om, encoding="utf-8").read()
        assert "判定（1回だけ）" not in md and "プラスの週" not in md and "result" not in d
        d = W.evaluate("run", T, META, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "done" and set(d["verdicts"]) == {"Q1", "Q2"}
        js = json.load(open(oj, encoding="utf-8"))
        assert "1000" not in json.dumps(js["result"]["Q1"])          # 銘柄のコードは出さない
        assert raises(lambda: W.evaluate("run", T, META, root=tmp, out_json=oj, out_md=om))


def test_workflow_and_registrations():
    y = open(".github/workflows/weekly-reversal-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in y and "schedule" not in y and "weekly_reversal_lab.py ${{ inputs.mode }}" in y and "jp-bars-" in y
    import check_site_consistency as C
    import verified_list as V
    assert {"weekly-reversal-lab.json", "weekly-reversal-lab.md"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "weekly-reversal-lab.json" for s in V.SOURCES)


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("ok", k)
    print("✅ all passed")
