# -*- coding: utf-8 -*-
"""CG1（cme_gap_lab.py）のテスト。2026-12-16 新設。値動きは作り物。実行: python tests/test_cme_gap_lab.py [--no-prereg]"""
import datetime as dt
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import cme_gap_lab as C  # noqa: E402

UTC = dt.timezone.utc
SP = 10.0


def frame(start, fn, hours):
    idx = pd.date_range(start, periods=hours, freq="h", tz="UTC")
    p = np.array([fn(t) for t in idx], float)
    d = {}
    for k in "ohlc":
        d["b" + k] = p - SP / 2
        d["a" + k] = p + SP / 2
    d["bh"], d["ah"] = d["bh"] + 20, d["ah"] + 20
    d["bl"], d["al"] = d["bl"] - 20, d["al"] - 20
    d["v"] = np.ones(len(p))
    return C.frame(pd.DataFrame(d, index=idx))


def test_gap_found_and_fill_trade():
    sun = dt.date(2024, 7, 14)
    t_open = C.ct(sun, 17)
    fill_at = t_open + dt.timedelta(hours=6)

    def fn(t):
        if t < t_open:
            return 60000.0
        return 61200.0 if t < fill_at else 60000.0          # 窓 +2％ → 6時間後に埋まる
    A = frame(dt.datetime(2024, 7, 11, tzinfo=UTC), fn, 24 * 10)
    ws = C.weeks(A)
    w = [x for x in ws if x["sun"] == sun][0]
    assert abs(w["g"] - 0.02) < 1e-9 and C.size_of(w["g"]) == "1〜3％"
    r = C.trade(A, w, 1, "埋める", 1.0, 1.0, "24時間")
    assert r is not None and r[5] == "TP" and r[6] == -1 and r[0] > 0
    assert abs(r[3] - (61200 - SP / 2)) < 1e-9                     # 売りは売値で約定
    r2 = C.trade(A, w, 12, "埋める", 1.0, 1.0, "24時間")              # 12時間待つともう埋まっている＝入らない
    assert r2 is None
    r3 = C.trade(A, w, 1, "乗る", 1.0, 0.5, "72時間")
    assert r3 is not None and r3[5] == "SL" and r3[0] < 0


def test_cells_count_and_flow():
    A = frame(dt.datetime(2024, 7, 11, tzinfo=UTC), lambda t: 60000.0, 48)
    tr = C.all_trades(A, [])
    assert len(tr) == 324
    tmp = tempfile.mkdtemp()
    try:
        open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8").write(f"## CG1\n`{C.code_sha()[:12]}`\n")
        rng = np.random.default_rng(2)
        cells = {f"形{i}": {"sel": C.stats(rng.normal(0.1 * i, 1, 80)), "conf": C.stats(rng.normal(0, 1, 60))} for i in range(8)}
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        cov = {"missing_ratio": 0.0, "weeks": 1, "by_size": {}, "last": "x"}
        assert C.evaluate("check", cells, cov, root=tmp, out_json=oj, out_md=om)["stage"] == "checked"
        d = C.evaluate("run", cells, cov, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "done" and len(d["picked"]) == 5
        try:
            C.evaluate("run", cells, cov, root=tmp, out_json=oj, out_md=om)
            raise AssertionError("2回目が通った")
        except SystemExit:
            pass
    finally:
        shutil.rmtree(tmp)


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## CG1 " in text
    sec = text.split("## CG1 ")[1].split("\n## ")[0]
    assert C.code_sha()[:12] in sec
    assert (C.TOP, C.MIN_SEL, C.MIN_CONF, C.FIN_DAY) == (5, 40, 30, 0.0005)


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_") and not (k == "test_prereg_matches_the_code" and "--no-prereg" in sys.argv):
            f()
            print("ok", k)
