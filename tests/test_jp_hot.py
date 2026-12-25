# -*- coding: utf-8 -*-
"""朝のメールの「出来高急増の上位20」（jp_hot.py）。実行: python tests/test_jp_hot.py"""
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import jp_hot as H  # noqa: E402
import send_indicator_digest as S  # noqa: E402

FRI = dt.date(2026, 12, 25)
RANK = {"asof": "2026-12-24", "universe": 398, "hot": [
    {"code": "7201", "name": "甲", "relvol": 4.4, "turnover_d1": 720.9, "pct": 0.1275},
    {"code": "186A", "name": "乙", "relvol": 1.5, "turnover_d1": 46.9, "pct": -0.0304}]}
MARK = {"asof": "2026-12-24", "rows": [{"code": "7201", "c": True, "b": True}]}


def test_order_marks_and_codes():
    t = "\n".join(H.section(RANK, MARK, FRI))
    assert "1. 7201 甲  出来高 4.4倍・売買代金 720.9億円・前の日 +12.8% 〔C・B候補〕" in t
    assert "2. 186A 乙  出来高 1.5倍・売買代金 46.9億円・前の日 -3.0%\n" in t
    assert "7201 186A 1306" in t and "買いの候補ではない" in t


def test_register_line_fits_one_screen():
    hot = [{"code": str(2000 + i), "name": "x", "relvol": 2.0, "turnover_d1": 20.0, "pct": 0.0} for i in range(20)]
    L = H.section(dict(RANK, hot=hot), MARK, FRI)
    line = next(x for x in L if x.endswith(" 1306"))
    assert line.split() == [r["code"] for r in hot[:19]] + ["1306"]
    assert any("20. 2019" in x for x in L)


def test_stale_missing_weekend():
    old = "\n".join(H.section(dict(RANK, asof="2026-12-15"), MARK, FRI))
    assert "今朝は使わない" in old and "7201" not in old
    same_day = "\n".join(H.section(dict(RANK, asof="2026-12-25"), MARK, FRI))
    assert "7201" not in same_day
    assert "読めなかった" in "\n".join(H.section(None, None, FRI))
    assert H.load("/no/such/file.json") is None
    assert H.section(RANK, MARK, dt.date(2026, 12, 26)) == []


def test_marks_only_from_same_day():
    for m in (None, dict(MARK, asof="2026-12-23")):
        t = "\n".join(H.section(RANK, m, FRI))
        assert "〔C・B候補〕" not in t and "印は今回なし" in t


def test_mail_only_and_survives_errors():
    keep, load, mk = H.section, H.load, S.load_markers
    now = dt.datetime(2026, 12, 25, 6, 15, tzinfo=S.JST)
    try:
        H.load, S.load_markers = (lambda: RANK), (lambda: MARK)
        assert H.TITLE in S.build(now)[1]
        assert H.TITLE not in S.build(now.replace(day=26))[1]
        H.load = lambda: 1 / 0
        body = S.build(now)[1]
        assert "この節を作れなかった" in body and "重要指標" in body
    finally:
        H.section, H.load, S.load_markers = keep, load, mk
    for f in os.listdir(ROOT):          # サイトを作る側から呼ばない
        if f.startswith(("generate_", "build_")) and f.endswith(".py"):
            assert "jp_hot" not in open(os.path.join(ROOT, f), encoding="utf-8").read(), f


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("OK", k)
