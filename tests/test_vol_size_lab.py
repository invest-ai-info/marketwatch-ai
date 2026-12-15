# -*- coding: utf-8 -*-
"""VM1（vol_size_lab.py）のテスト。2026-12-15 新設。値動きは作り物。

確かめること＝①値動きの大きさ σ はその晩より前の 20晩だけから（先読みしない）②重み＝min(2, 1.0÷σ)・最初の 20晩は入れない
③月曜の晩だけの問い ④残り α の計算（変える側が変えない側の定数倍なら α は 0）⑤判定 ⑥check は損益を出さない・晩の並びが
NR10 と違えば止まる ⑦check → run を1回だけ ⑧100万円から回す読むだけの表 ⑨登録。

実行:  python tests/test_vol_size_lab.py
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
import nikkei_overnight_lab as L  # noqa: E402
import vol_size_lab as V  # noqa: E402
import test_nikkei_overnight_lab as T  # noqa: E402

D = dt.date


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## VM1 日経225先物の夜持ち" in text
    sec = text.split("## VM1 日経225先物の夜持ち")[1].split("\n## ")[0]
    assert V.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert V.CODE_FILES == ("vol_size_lab.py", "nikkei_overnight_lab.py", "nikkei_random_lab.py")
    assert (V.LOOKBACK, V.TARGET, V.CAP, V.COST, V.ALPHA, V.MIN_N) == (20, 1.0, 2.0, 1.0, 0.025, {"Q1": 500, "Q2": 200})
    assert (V.LOOKBACK_READ, V.CAP_READ, V.COST_READ, V.NR10_CTX) == ((10, 40, 60), (1.5, 3.0), 14.0, "7a595de1e0f0")
    for word in ("20晩", "min(2", "0.025", "7a595de1e0f0", "月曜"):
        assert word in sec, word


def test_sigma_uses_only_earlier_nights():
    g = np.array([1.0] * 20 + [9.0, 1.0, 1.0])
    s = V.sigma(g)
    assert np.isnan(s[:20]).all() and abs(s[20] - 1.0) < 1e-12          # 20晩目の σ に、その晩の 9％ は入らない
    assert abs(s[21] - np.sqrt((19 + 81) / 20)) < 1e-12 and abs(s[22] - s[21]) < 1e-12
    g2 = g.copy()
    g2[22] = 50.0
    assert np.allclose(V.sigma(g2)[:23], s[:23], equal_nan=True)         # あとの晩を変えても前の σ は変わらない


def test_weights():
    w = V.weights(np.array([np.nan, 0.25, 0.5, 1.0, 2.0, 0.0]))
    assert np.isnan(w[0]) and list(w[1:]) == [2.0, 2.0, 1.0, 0.5, 2.0]
    assert V.weights(np.array([0.5]), cap=3.0)[0] == 2.0


def test_member_monday_only():
    rows = [{"d": D(2024, 9, 2) + dt.timedelta(days=i)} for i in range(5)]      # 月〜金
    w = np.array([np.nan, 1.0, 1.0, 1.0, 1.0])
    assert list(V.member(rows, w, "Q1")) == [False, True, True, True, True]
    assert not V.member(rows, w, "Q2").any()                                    # 月曜は重みがまだ無い
    assert list(V.member(rows, np.ones(5), "Q2")) == [True, False, False, False, False]


def test_alpha_is_zero_for_a_constant_multiple():
    rng = np.random.default_rng(3)
    b = rng.normal(0.05, 1.0, 400)
    a = V.alpha_test(1.7 * b, b)
    assert abs(a["alpha"]) < 1e-9 and abs(a["beta"] - 1.7) < 1e-9
    w = np.where(np.abs(b) > 1.5, 0.3, 1.5)                                     # 大きく動く晩だけ小さく持つ＝先読み（作り物）
    a2 = V.alpha_test(w * b, b)
    assert a2["n"] == 400 and a2["t"] is not None
    assert V.max_dd([1, -2, -1, 5, -1]) == 3.0 and V.ratio([1.0, 1.0]) == 0.0


def test_verdict():
    blocks = {"a": {"n": 50, "managed": 0.2, "plain": 0.1}, "b": {"n": 50, "managed": 0.1, "plain": 0.05}}
    r = {"n": 600, "alpha": 0.02, "t": 2.4, "p": 0.008, "blocks": blocks}
    assert V.verdict("Q1", r)[0] == "plus"
    assert V.verdict("Q1", dict(r, n=499))[0] == "stop" and V.verdict("Q2", dict(r, n=250))[0] == "plus"
    assert V.verdict("Q1", dict(r, alpha=-0.01))[0] == "stop" and V.verdict("Q1", dict(r, p=0.03))[0] == "stop"
    assert "時期" in V.verdict("Q1", dict(r, blocks=dict(blocks, b={"n": 50, "managed": 0.01, "plain": 0.05})))[1]


def write_prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## VM1 日経225先物の夜持ち（2026-12-15 登録）\n道具の指紋 `{V.code_sha()[:12]}`\n")


def test_check_then_run_once():
    g, tse = T.flow_data()
    saved = (V.MIN_N, V.BLOCKS)
    V.MIN_N = {"Q1": 30, "Q2": 5}
    V.BLOCKS = ((D(2024, 9, 1), D(2024, 11, 1), "前"), (D(2024, 11, 1), D(2024, 12, 15), "中"), (D(2024, 12, 15), D(2025, 3, 1), "後"))
    try:
        ctx = L.ctx_sha(L.measure(g, L.nights(sorted(tse))))
        with tempfile.TemporaryDirectory() as tmp:
            oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
            kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None)
            write_prereg(tmp)
            d = V.evaluate("check", g, tse, **kw)
            assert d["stage"] == "check_stopped" and any("NR10" in s for s in d["stops"])      # 晩の並びが NR10 と違う
            with T.pytest_raises(SystemExit):
                V.evaluate("run", g, tse, nr10_ctx=ctx, **kw)                                   # check で止まっている
            d = V.evaluate("check", g, tse, nr10_ctx=ctx, **kw)
            assert d["stage"] == "checked" and "result" not in d and "verdicts" not in d
            c = d["counts"]
            assert c["Q1"] == c["nights"] - V.LOOKBACK and 0 < c["Q2"] < c["Q1"] / 3
            md = open(om, encoding="utf-8").read()
            assert "損益は出さない" in md and "残り α（％／晩）" not in md
            d = V.evaluate("run", g, tse, nr10_ctx=ctx, **kw)
            assert d["stage"] == "done", d.get("note")
            for q in V.QS:
                v, r = d["verdicts"][q], d["result"][q]
                assert v["status"] in ("plus", "stop") and v["n"] == r["n"] == c[q]
                assert sum(b["n"] for b in r["blocks"].values()) == r["n"] and 0 < r["mean_w"] <= V.CAP
                y = d["result"]["tables"]["yen"][q]
                assert y["fut"]["managed"]["n"] == r["n"] and y["cfd"]["managed"]["end_yen"] <= y["fut"]["managed"]["end_yen"]
            tb = d["result"]["tables"]
            assert set(tb["lookback"]) == {"10", "20", "40", "60"} and set(tb["cap"]) == {"1.5", "2", "3"}
            assert tb["cap"]["2"]["Q1"]["alpha"] == d["result"]["Q1"]["alpha"]
            assert tb["lookback"]["10"]["Q1"]["n"] == tb["lookback"]["60"]["Q1"]["n"] == c["nights"] - 60   # 同じ晩で比べる
            md = open(om, encoding="utf-8").read()
            assert "判定（1回だけ）" in md and "100万円から" in md and "投資助言ではありません" in md
            with T.pytest_raises(SystemExit):
                V.evaluate("run", g, tse, nr10_ctx=ctx, **kw)                                   # 1回だけ
            aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
            assert any("VM1" in k for k in aud)
    finally:
        V.MIN_N, V.BLOCKS = saved


def test_simulate_never_borrows():
    rows = [{"d": D(2024, 9, 2) + dt.timedelta(days=i), "n": D(2024, 9, 3) + dt.timedelta(days=i)} for i in range(3)]
    p, e = np.array([100.0, -200.0, 50.0]), np.array([40000.0, 40000.0, 40000.0])
    s = V.simulate(rows, p, e, np.array([1.0, 1.0, 0.5]), np.array([True, True, True]), cost=0.0)
    # 100万円÷（4万×10円）＝2単位 → +2,000／2単位 −4,000／半分＝1単位 +500
    assert s["end_yen"] == 1_000_000 + 2000 - 4000 + 500 and s["n"] == 3 and s["max_dd"] > 0


def test_workflow_and_registrations():
    import check_site_consistency as C
    import verified_list as VL
    y = open(".github/workflows/vol-size-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in y and "schedule" not in y and "options: [check, run]" in y
    assert "nkn-bars-${{ matrix.year }}-v1" in y and "python tests/test_vol_size_lab.py" in y
    assert "git add vol-size-lab.json vol-size-lab.md verified-list.md" in y
    assert any(p == "vol-size-lab.json" and sec == "VM1" for p, _n, sec in VL.SOURCES)
    assert "vol-size-lab.json" in C.SYNC_FORBIDDEN and "vol-size-lab.md" in C.SYNC_FORBIDDEN
    assert "vol-size-lab.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
