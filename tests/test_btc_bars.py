# -*- coding: utf-8 -*-
"""btc_bars.py のテスト（作り物のファイル）。2026-12-16 新設。実行: python tests/test_btc_bars.py"""
import lzma
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import btc_bars as B  # noqa: E402
import fx_bars as FB  # noqa: E402


def _file(prices, spread=0):
    a = np.zeros(len(prices), dtype=FB.REC)
    a["t"] = np.arange(len(prices)) * 3600
    for k in ("o", "h", "l", "c"):
        a[k] = (np.array(prices) + spread) / B.POINT
    a["v"] = 1.0
    return lzma.compress(a.tobytes())


def test_parse_load_and_coverage():
    with tempfile.TemporaryDirectory() as root:
        for s, sp in (("BID", 0), ("ASK", 10)):
            p = B.raw_path(root, s, 2017, 5)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "wb").write(_file([2000.0, 2010.0], sp))
        df = B.load(root)
        assert len(df) == 2 and abs(df["bc"].iloc[1] - 2010.0) < 1e-6 and abs(df["ac"].iloc[1] - 2020.0) < 1e-6
        cov = B.coverage(root, end=(2017, 6))
        assert cov["BTCUSD/BID"]["have"] == 1 and cov["BTCUSD/BID"]["missing"] == ["2017-06"]
    assert B.check_month(B.parse(lzma.decompress(_file([5.0])), 2017, 5)) is not None


if __name__ == "__main__":
    test_parse_load_and_coverage()
    print("ok")
