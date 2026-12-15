# -*- coding: utf-8 -*-
"""NTR1（nt_ratio_lab.py）のテスト。2026-12-15 新設。値動きは作り物。

確かめること＝①z はその日より前の20日だけから ②合図の次の日の引けで入り5営業日あとに出る・1度に1組 ③分配金の時期と
比が大きく動いた日は入らない ④判定 ⑤check は損益を出さない → run を1回だけ ⑥登録。

実行:  python tests/test_nt_ratio_lab.py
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
import nt_ratio_lab as N  # noqa: E402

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
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def series(n=400, start=D(2010, 1, 4), spikes=(), seed=1):
    """1306 は 100 のまま・1321 は決まった形で小さく揺れ、spikes の日に比が上に跳ねて次の日から5日で戻る"""
    days = bdays(start, n)
    r = np.where(np.arange(n) % 2 == 0, 0.0005, -0.0005)          # 交互に小さく揺れる＝z は ±1 ほど
    for i in spikes:
        r[i] += 0.02
        for k in range(1, 7):
            r[i + k] += 0.02 * max(0, 1 - (k - 1) / 5) if k > 1 else 0.02
    a = 100 * np.exp(r)
    return [(d, float(x)) for d, x in zip(days, a)], [(d, 100.0) for d in days]


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NTR1 " in text
    sec = text.split("## NTR1 ")[1].split("\n## ")[0]
    assert N.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert (N.LOOK, N.Z_IN, N.HOLD, N.DELAY, N.COST, N.ALPHA, N.MIN_N) == (20, 2.0, 5, 1, 0.12, 0.025, 100)
    assert N.SKIP == ((6, 25), (8, 10)) and (N.NK, N.TP) == ("1321", "1306")
    for word in ("20日", "2σ", "5営業日", "0.12", "0.025", "6月25日"):
        assert word in sec, word


def test_z_uses_only_earlier_days():
    r = np.r_[np.linspace(0, 0.019, 20), 0.5, 0.0]
    z = N.zscores(r)
    assert np.isnan(z[:20]).all() and z[20] > 2
    r2 = r.copy()
    r2[21] = 9.0
    assert N.zscores(r2)[20] == z[20]


def test_entry_next_close_and_one_at_a_time():
    a, b = series(spikes=(100, 102))
    days, A, B, one = N.align(a, b, first=D(2010, 1, 1), last=D(2030, 1, 1))
    tr, skip = N.trades(days, A, B, first=D(2010, 1, 1))
    t = next(x for x in tr if x["sig"] == days[100])
    assert t["in"] == days[101] and t["out"] == days[106] and t["side"] == -1
    assert abs(t["gross"] - (-(A[106] / A[101] - 1)) * 100) < 1e-9 and abs(t["net"] - (t["gross"] - 0.12)) < 1e-9
    assert not any(x["sig"] == days[102] for x in tr) and skip["busy"] >= 1
    same, _ = N.trades(days, A, B, first=D(2010, 1, 1), delay=0)
    assert next(x for x in same if x["sig"] == days[100])["in"] == days[100]


def test_skip_season_and_jumps():
    assert N.in_skip(D(2020, 6, 25)) and N.in_skip(D(2020, 8, 10)) and not N.in_skip(D(2020, 6, 24)) and not N.in_skip(D(2020, 8, 11))
    a, b = series(start=D(2010, 5, 3), spikes=(45,))            # 45営業日あと＝7月の初め
    days, A, B, _ = N.align(a, b, first=D(2010, 1, 1), last=D(2030, 1, 1))
    assert N.in_skip(days[45])
    tr, skip = N.trades(days, A, B, first=D(2010, 1, 1))
    assert not any(x["sig"] == days[45] for x in tr) and skip["season"] >= 1
    a, b = series(spikes=(100,))
    a[98] = (a[98][0], a[98][1] * 1.08)                          # 比が1日で 8％ 動く＝データの誤り
    days, A, B, _ = N.align(a, b, first=D(2010, 1, 1), last=D(2030, 1, 1))
    tr, skip = N.trades(days, A, B, first=D(2010, 1, 1))
    assert skip["jump"] >= 1 and not any(days[78] <= x["sig"] <= days[119] for x in tr)


def test_verdict():
    blk = lambda m: {lab: {"mean": m, "n": 50} for _, _, lab in N.BLOCKS}  # noqa: E731
    assert N.verdict({"n": 50, "mean": 1, "t": 9, "p": 0.0, "blocks": blk(1)})[0] == "hold"
    assert N.verdict({"n": 200, "mean": -0.1, "t": -1, "p": 0.8, "blocks": blk(-1)})[1].startswith("✕ 費用後マイナス")
    assert N.verdict({"n": 200, "mean": 0.1, "t": 1, "p": 0.2, "blocks": blk(1)})[1].startswith("✕ 差なし")
    b = blk(1)
    b["2015〜20"] = {"mean": -0.1, "n": 50}
    assert N.verdict({"n": 200, "mean": 0.1, "t": 3, "p": 0.001, "blocks": b})[1].startswith("✕ 時期でそろわない")
    assert N.verdict({"n": 200, "mean": 0.1, "t": 3, "p": 0.001, "blocks": blk(1)})[0] == "go"


def test_check_then_run_once():
    a, b = series(n=4730, start=D(2008, 11, 3), spikes=tuple(range(60, 4600, 25)))
    with tempfile.TemporaryDirectory() as tmp:
        pre = os.path.join(tmp, N.PREREG)
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        open(pre, "w", encoding="utf-8").write("まだ")
        assert raises(lambda: N.evaluate("check", a, b, root=tmp, out_json=oj, out_md=om))
        open(pre, "w", encoding="utf-8").write(N.code_sha()[:12])
        assert raises(lambda: N.evaluate("run", a, b, root=tmp, out_json=oj, out_md=om))     # check がまだ
        d = N.evaluate("check", a, b, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "checked", d.get("stops")
        md = open(om, encoding="utf-8").read()
        assert "判定（1回だけ）" not in md and "勝ち" not in md and "result" not in d and "verdicts" not in d
        d = N.evaluate("run", a, b, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "done" and d["verdicts"]["Q1"]["status"] in ("go", "stop")
        assert set(d["result"]["read"]) == set(N.READ)
        assert json.load(open(oj, encoding="utf-8"))["verdicts"]["Q1"]["n"] == d["result"]["Q1"]["n"]
        assert raises(lambda: N.evaluate("run", a, b, root=tmp, out_json=oj, out_md=om))     # 1回だけ
        assert raises(lambda: N.evaluate("check", a, b, root=tmp, out_json=oj, out_md=om))


def test_check_stops_when_too_few():
    a, b = series(n=4730, start=D(2008, 11, 3), spikes=(100, 200))
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, N.PREREG), "w", encoding="utf-8").write(N.code_sha()[:12])
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        d = N.evaluate("check", a, b, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "check_stopped"
        assert raises(lambda: N.evaluate("run", a, b, root=tmp, out_json=oj, out_md=om))


def test_workflow_and_registrations():
    y = open(".github/workflows/nt-ratio-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in y and "schedule" not in y and "nt_ratio_lab.py ${{ inputs.mode }}" in y
    import check_site_consistency as C
    import verified_list as V
    assert {"nt-ratio-lab.json", "nt-ratio-lab.md"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "nt-ratio-lab.json" for s in V.SOURCES)


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("ok", k)
    print("✅ all passed")
