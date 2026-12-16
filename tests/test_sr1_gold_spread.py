# -*- coding: utf-8 -*-
"""sr1_gold_spread.py（SR1-G の ✅ の売り買いの差の確かめ・読むだけ）のテスト。2026-12-16 新設。値動きは作り物。

実行:  python tests/test_sr1_gold_spread.py
"""
import datetime as dt
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import sr1_gold_spread as T  # noqa: E402
from test_split_search_lab import grid  # noqa: E402

D = dt.date


def test_trades_use_ask_at_entry_and_bid_at_exit():
    days = [D(2024, 7, 1), D(2024, 7, 2), D(2024, 7, 3)]          # 夏時間＝NY 17:00 は UTC 21時
    g = grid(days, lambda d, m: 2000.0 + m / 100)
    ask = {d: (np.full(1440, 2001.0),) for d in days}
    tr = T.trades(g, ask, 1, 0, conf=(D(2024, 1, 1), D(2024, 12, 31)))
    assert [t[0] for t in tr] == days[:3]
    d, a, b, x = tr[0]
    assert a == 2001.0 and b == 2000.0 + 1320 / 100 and x == 2000.0 + 1379 / 100
    s = T.summarize(tr)
    assert abs(s["spread_median"] - (2001.0 - 2013.2)) < 1e-9
    assert T.trades(g, None, 1, 0, conf=(D(2024, 1, 1), D(2024, 12, 31)))[0][1] is None


def test_winter_reopen_is_skipped_and_next_day_exit():
    days = [D(2024, 1, 8), D(2024, 1, 9)]                            # 冬＝NY 17:00 は UTC 22時＝またぐので数えない
    g = grid(days, lambda d, m: 2000.0)
    ask = {d: (np.full(1440, 2000.5),) for d in days}
    assert T.trades(g, ask, 1, 0, conf=(D(2024, 1, 1), D(2024, 12, 31))) == []
    days = [D(2024, 7, 1), D(2024, 7, 2)]
    g = grid(days, lambda d, m: 2000.0 + (5 if d == days[1] else 0))
    tr = T.trades(g, {d: (np.full(1440, 2000.5),) for d in days}, 3, 0, conf=(D(2024, 1, 1), D(2024, 12, 31)))
    assert len(tr) == 1 and tr[0][3] == 2005.0                       # 22時→翌1時に出る


def test_verdict():
    base = {"spread_median": 0.4, "spread_mean": 0.5, "spread_p90": 1.0, "sr1_mean": 0.04}
    good = dict(base, n=500, mean=0.03, t=4.0, p=0.00003, win=0.58)
    assert T.verdict(good)[0] == "go"
    assert T.verdict(dict(good, mean=-0.01))[0] == "stop"
    assert T.verdict(dict(good, p=0.01))[0] == "stop"
    assert T.verdict(dict(good, n=50))[0] == "stop"
    assert T.ALPHA == 0.05 / 15


def test_fetch_keeps_what_it_got_and_retries():
    import tempfile
    calls = {}

    def getter(d):
        calls[d] = calls.get(d, 0) + 1
        return "HTTP 503" if (d.day == 2 and calls[d] == 1) or d.day == 3 else b""
    days = [D(2024, 7, 1), D(2024, 7, 2), D(2024, 7, 3)]
    with tempfile.TemporaryDirectory() as root:
        out, miss = T.fetch_ask(days, log=lambda s: None, root=root, getter=getter)
        assert miss == [D(2024, 7, 3)] and calls[D(2024, 7, 2)] == 2 and calls[D(2024, 7, 3)] == 3
        out, miss = T.fetch_ask(days[:2], log=lambda s: None, root=root, getter=getter)
        assert miss == [] and calls[D(2024, 7, 1)] == 1        # 2回目は置き場から


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
