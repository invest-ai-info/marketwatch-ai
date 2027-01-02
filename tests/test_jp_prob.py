# -*- coding: utf-8 -*-
"""J60 上がる・下がる確率（jp_prob.py・jp_prob_lab.py）。値動きはすべて作り物。実行: python tests/test_jp_prob.py"""
import datetime as dt
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import jp_prob as J  # noqa: E402
import jp_prob_lab as L  # noqa: E402

START = dt.date(2026, 5, 1)


def _bars(n=80, c=1000.0, v=2e6, last=1.03):
    b = [((START + dt.timedelta(days=i)).isoformat(), c * 1.01, c * 0.99, c, v) for i in range(n)]
    d = b[-1][0]
    return b[:-1] + [(d, c * last, c, c * last, v * 6)]


def _model(**w):
    return {"b0": 0.0, "w": {k: w.get(k, [0.0] * (len(x) + 1)) for k, x in J.BINS.items()},
            "test": {"days": 60, "top": .52, "all": .49, "diff": .03, "lo": -.01, "hi": .07, "net": -.001}}


def test_features():
    f = J.features(_bars())
    assert abs(f["ret1"] - 0.03) < 1e-9 and abs(f["tvr"] - 6 * 1.03) < 1e-9 and f["pos"] == 1.0 and f["streak"] == 1
    assert f["dist60"] == 0 and abs(f["tv"] - 1030 * 1.2e7 / 1e8) < 1e-9
    assert J.features(_bars(60)) is None
    assert [J.bucket("ret1", x) for x in (-.06, 0, .05)] == [0, 3, 6]
    down = [(d, h, lo, 1000 - i, v) for i, (d, h, lo, c, v) in enumerate(_bars()[:-1])]
    assert J.features(down)["streak"] == -(J.NEED - 1)


def test_no_future_in_features():
    """段は前の日までの足だけから決まる（その日の足を変えても変わらない）"""
    daily = [(d, c, h, lo, c, v) for d, h, lo, c, v in _bars(90)]
    a = L.stock_rows(0, daily, {}, {})[-1]
    d = daily[-1]
    b = L.stock_rows(0, daily[:-1] + [(d[0], 1000, 1200, 900, 950, 9e9)], {}, {})[-1]
    assert a[6:] == b[6:] and a[5] != b[5]


def test_fit_finds_the_planted_effect_and_test_is_separate():
    rng = np.random.default_rng(1)
    rows = []
    for d in range(160):
        mkt = rng.normal(0, .3)
        for c in range(150):
            f = [rng.integers(0, s) for s in L.SIZES]
            p = 1 / (1 + np.exp(-(mkt + (0.8 if f[0] == 6 else 0))))
            r = .01 if rng.random() < p else -.01
            rows.append((740000 + d, c, int(d >= 100), r, r, r, *f))
    R = L.analyze(np.array(rows, float))
    assert R["U1"]["w"]["ret1"][6] - R["U1"]["w"]["ret1"][3] > 0.4 and R["U1"]["train"]["days"] == 100
    assert R["U1"]["test"]["days"] == 60 and R["U1"]["test"]["lo"] > 0
    assert R["D"]["w"]["ret1"][6] < R["D"]["w"]["ret1"][3]          # 下がる確率は逆向き
    feat = {k: (x[0] - 1) for k, x in J.BINS.items()}               # メール側の計算とラボの計算が同じ
    one = np.array([[1, 1, 0, 0, 0, 0] + [0] * len(J.BINS)], float)
    assert abs(J.prob(feat, R["U1"]) - L.predict(one, R["U1"])[0]) < 1e-12


def test_compute_and_mail():
    daily = {"1111": _bars(), "2222": _bars(last=0.95), "3333": _bars(v=1e4)}
    st = {"1111": {"name": "甲"}, "2222": {"name": "乙"}, "3333": {"name": "丙"}}
    up, dn = [0] * 6 + [0], [1, 0, 0, 0, 0, 0, 0]
    mod = {"test_period": ["2026-09-18", "2026-12-29"],
           "models": {"U1": _model(ret1=[-1, -1, 0, 0, 0, 1, 1]), "U2": _model(ret1=up), "D": _model(ret1=dn)}}
    pr = J.compute(daily, st, "2026-12-30", mod)
    assert pr["universe"] == 2 and list(pr["lists"]) == ["D"] and [r["code"] for r in pr["lists"]["D"]] == ["2222", "1111"]     # 10億円未満は入らない
    mk = {"asof": "2026-12-30", "rows": [{"code": "1111", "c": True, "b": False}]}
    t = "\n".join(J.section(pr, mk, dt.date(2027, 1, 4)))
    for s in ("下がる確率の高い順", "1. 2222 乙  確率 73％", "〔C〕", "52.0％ が下がった", "49.0％", "偶然と見分けがつかない", "1回平均 -0.10％"):
        assert s in t, s
    assert "上がる確率" not in t                    # 2026-12-31 オーナー「上がる確率2つは外す」
    old = dict(pr, lists={k: pr["lists"]["D"] for k in J.KINDS})      # 上がる2つも入った古い一覧でも出さない
    assert "上がる確率" not in "\n".join(J.section(old, mk, dt.date(2027, 1, 4)))
    bad = "\n".join(J.test_lines("U2", dict(_model()["test"], top=.45, diff=-.02, pred=.53), ["a", "b"]))
    assert "当たりが少なかった" in bad and "言っていた確率は 53.0％" in bad
    assert "今朝は使わない" in "\n".join(J.section(pr, mk, dt.date(2027, 1, 12)))
    assert J.section(pr, mk, dt.date(2027, 1, 9)) == []
    assert "作れていない" in "\n".join(J.section(None, mk, dt.date(2027, 1, 4)))
    assert "error" in J.compute(daily, st, "2026-12-30", None)


def test_registered():
    assert "## J60 " in open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert '"jp-prob-model.json", "jp-prob-lab.md"' in open("check_site_consistency.py", encoding="utf-8").read()


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("OK", k)
