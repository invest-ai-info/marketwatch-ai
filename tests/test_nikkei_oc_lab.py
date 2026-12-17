# -*- coding: utf-8 -*-
"""NR13（nikkei_oc_lab.py）のテスト。2026-12-17 新設。値動きは作り物。

確かめること＝①形の数 34,992 ②1回の損益（終値÷始値−1−費用・損切り）③寄りの前に分かる値だけ（窓・前の日・米国の前の晩・流れ・月の中・値幅）
④選び方（回数100以上・平均＞0・t の順・同じ取引の形は1つ）⑤判定 ⑥check は損益を出さない → run を1回だけ ⑦登録の文に指紋。
実行:  python tests/test_nikkei_oc_lab.py
"""
import json
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import nikkei_oc_lab as X  # noqa: E402


def frames(start="2010-06-01", end="2026-12-10", seed=1):
    """何も無い値動き：夜（前の終値→始値）と昼の道のり（60歩）が互いに独立。高値・安値は昼の道のりから取る"""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(start, end)
    n = len(days)
    night = rng.normal(0, 0.006, n)
    steps = rng.normal(0, 0.008 / np.sqrt(60), (n, 60))
    path = np.cumsum(steps, axis=1)
    day = path[:, -1]
    lo = np.exp(np.minimum(path.min(1), 0))
    hi = np.exp(np.maximum(path.max(1), 0))
    lvl = 10000 * np.exp(np.cumsum(night + np.r_[0, day[:-1]]))
    o = lvl
    c = o * np.exp(day)
    df = pd.DataFrame({"Open": o, "High": o * hi, "Low": o * lo, "Close": c}, index=days)
    us = pd.DataFrame({"Close": 4000 * np.exp(np.cumsum(rng.normal(0, 0.01, n)))}, index=days)
    return df, us


def test_combo_count():
    assert X.N_COMBOS == 34992
    assert sum(1 for _ in X.combos()) == 34992


def test_returns_and_stop():
    d = pd.DataFrame({"o": [100.0, 100.0, 100.0], "l": [99.6, 99.4, 98.0], "c": [101.0, 100.5, 99.5]})
    r0, r5, r10 = X.returns(d)
    assert np.allclose(r0, [0.01 - X.COST, 0.005 - X.COST, -0.005 - X.COST])
    assert np.allclose(r5, [0.01 - X.COST, -0.005 - X.COST, -0.005 - X.COST])      # 2日目は安値で 0.5％の損切り
    assert np.allclose(r10, [0.01 - X.COST, 0.005 - X.COST, -0.01 - X.COST])


def test_features_use_only_what_is_known_at_the_open():
    df, us = frames()
    d = X.features(df, us)
    d2 = X.features(df.assign(Close=df["Close"].where(df.index < pd.Timestamp("2020-03-02"), df["Close"] * 1.5)), us)
    a, b = d.loc["2020-03-02"], d2.loc["2020-03-02"]
    for k in ("gap", "prev_day", "trend", "vol", "us", "mpos"):
        assert a[k] == b[k] or (np.isnan(a[k]) and np.isnan(b[k])), k      # その日の終値を変えても寄りの値は変わらない
    i = df.index.get_loc(pd.Timestamp("2020-03-03"))
    assert abs(d.loc["2020-03-03", "gap"] - (df["Open"].iloc[i] / df["Close"].iloc[i - 1] - 1)) < 1e-12
    # 米国：その日より前のいちばん新しい日の終値の変化
    u = us["Close"]
    j = u.index.get_loc(pd.Timestamp("2020-03-02"))
    assert abs(d.loc["2020-03-03", "us"] - (u.iloc[j] / u.iloc[j - 1] - 1)) < 1e-12
    assert d.index[0].date() >= X.FIRST and d.index[-1].date() <= X.LAST
    assert int(d.loc["2020-03-02", "mpos"]) == 1 and int(d.loc["2020-02-28", "mrev"]) == 1


def test_month_masks_do_not_overlap():
    df, us = frames()
    d = X.features(df, us)
    M = X.masks(d)
    a, b, c = M["月の中の時期"][1:]
    assert not (a & b).any() and not (a & c).any() and not (b & c).any() and (a | b | c).all()


def test_pick_rules_and_dedupe():
    rows = []
    for i, (ns, ms, ts, sig) in enumerate([(99, 1.0, 9.0, "a"), (300, -0.1, 5.0, "b"), (300, 0.2, 3.0, "c"), (300, 0.2, 3.0, "c"),
                                          (500, 0.1, 2.5, "d"), (250, 0.3, 2.0, "e"), (900, 0.05, 1.0, "f"), (400, 0.01, 0.5, "g")]):
        rows.append({"key": (0, 0, 0, 0, 0, 0, 0, i % 3), "ns": ns, "ms": ms, "ts": ts, "sig": sig})
    p = X.pick(rows)
    assert [r["sig"] for r in p] == ["c", "d", "e", "f", "g"]


def test_judge_rules():
    good = np.r_[np.full(60, 0.01), np.full(40, -0.005)]
    r = {"nc": 100, "mc": float(good.mean())}
    assert X.judge(r, good)[0] == "plus"
    assert X.judge(dict(r, nc=49), good)[0] == "stop"
    assert X.judge(dict(r, mc=-0.001), -good)[0] == "stop"
    noisy = np.random.default_rng(2).normal(0.0005, 0.02, 100)
    assert X.judge(dict(r, mc=float(noisy.mean())), noisy)[0] == "stop"


def test_check_then_run_once():
    df, us = frames()
    tmp = tempfile.mkdtemp()
    try:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NR13 テスト\n指紋 `{X.code_sha()[:12]}`\n")
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        q = dict(root=tmp, out_json=oj, out_md=om)
        try:
            X.evaluate("run", df, us, **q)
            raise AssertionError("check の前に run できてはいけない")
        except SystemExit:
            pass
        d = X.evaluate("check", df, us, **q)
        assert d["stage"] == "checked", d.get("stops")
        text = json.dumps(d, ensure_ascii=False)
        for k in ('"mean_pct"', '"win"', '"lo"', '"picked"'):
            assert k not in text, f"check に損益（{k}）が出ている"
        d = X.evaluate("run", df, us, **q)
        assert d["stage"] == "done", d.get("note")
        assert len(d["picked"]) == X.TOP and set(d["verdicts"]) == {f"NR13-{i}" for i in range(1, 6)} == set(d["titles"])
        assert os.path.exists(os.path.join(tmp, "recheck", "audits.json"))
        try:
            X.evaluate("run", df, us, **q)
            raise AssertionError("2回目の run はできてはいけない")
        except SystemExit:
            pass
        md = open(om, encoding="utf-8").read()
        assert "NR13" in md and "投資助言ではありません" in md
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_unregistered_tool_refuses():
    tmp = tempfile.mkdtemp()
    try:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write("## NR13 指紋なし\n")
        try:
            X.check_registered(os.path.join(tmp, "PILLAR_PREREG.md"))
            raise AssertionError("指紋が無ければ数えない")
        except SystemExit:
            pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_prereg_matches_the_code():
    X.check_registered(os.path.join(ROOT, X.PREREG))


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"✅ {name}")
            except (Exception, SystemExit) as e:  # noqa: BLE001
                fails += 1
                print(f"❌ {name}: {type(e).__name__}: {e}")
    sys.exit(1 if fails else 0)
