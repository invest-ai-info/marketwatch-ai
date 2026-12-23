# -*- coding: utf-8 -*-
"""「市場の温度」は自動で更新される数字だけを出す（2026-12-23 オーナー「自動の数字だけにします」）。"""
import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build_health_history as B  # noqa: E402

TODAY = dt.date(2026, 12, 23)
CSV = """FREQ,REF_AREA,TIME_PERIOD,OBS_VALUE
D,US,2026-12-16,4.125
D,US,2026-12-15,3.875
D,US,2026-12-17,NaN
D,XM,2026-12-16,2.25
D,GB,2026-12-16,3.5
D,AU,2026-12-16,4.35
D,JP,2026-12-16,1.25
D,CH,2026-12-16,0
"""


def test_parse_takes_newest_real_value():
    r = B.parse_policy_rates(CSV)
    assert r["USD"] == ["2026-12-16", 4.125] and set(r) == {"USD", "EUR", "GBP", "AUD", "JPY"}


def test_parse_labelled_csv():
    t = "REF_AREA:Reference area,TIME_PERIOD:Time period,OBS_VALUE:Value\nJP: Japan,2026-12-16,1.25\n"
    assert B.parse_policy_rates(t) == {"JPY": ["2026-12-16", 1.25]}


def test_parse_garbage_is_empty():
    assert B.parse_policy_rates("<html>403</html>") == {} and B.parse_policy_rates("") == {}


def test_partial_or_failed_fetch_keeps_previous():
    good = B.parse_policy_rates(CSV)
    doc = {"policy_rates": good}
    B.update_policy(doc, lambda: {"USD": ["2026-12-20", 9.0]})
    assert doc["policy_rates"] == good

    def boom():
        raise OSError("x")
    B.update_policy(doc, boom)
    assert doc["policy_rates"] == good


def test_old_policy_is_hidden():
    doc = {"policy_rates": B.parse_policy_rates(CSV)}
    assert B.fresh_policy(doc, TODAY)
    assert B.fresh_policy(doc, TODAY + dt.timedelta(days=40)) is None
    assert B.fresh_policy({}, TODAY) is None


def test_old_point_is_hidden():
    doc = B.empty_history()
    assert B.latest_point(doc, "cnn_fg", TODAY) == (None, None)
    doc["series"]["cnn_fg"]["points"] = [["2026-12-22", 44.1]]
    assert B.latest_point(doc, "cnn_fg", TODAY) == ("2026-12-22", 44.1)
    assert B.latest_point(doc, "cnn_fg", TODAY + dt.timedelta(days=9)) == ("2026-12-22", None)


def _page(monkeypatch, doc, day=TODAY):
    import generate_market_news as M
    monkeypatch.setattr(M, "load_history", lambda: doc)
    monkeypatch.setattr(M, "fetch_rate_panel", lambda: None)
    monkeypatch.setattr(M, "fetch_curve_credit", lambda: None)
    return M.build_market_health_html({}, 17.6, 103.4, dt.datetime(day.year, day.month, day.day, 9, tzinfo=M.JST))


def _doc():
    doc = B.empty_history()
    for k, v in (("vix", 17.4), ("touraku_ratio", 103.4), ("cnn_fg", 44.1), ("crypto_fg", 12.0), ("buffett_us", 238.5)):
        doc["series"][k]["points"] = [["2026-12-22", v]]
    doc["policy_rates"] = B.parse_policy_rates(CSV)
    return doc


def test_cards_use_the_same_record_as_the_chart(monkeypatch):
    h = _page(monkeypatch, _doc())
    for w in ("17.4 ", "103.4% ", "通常", "44.1 ", "12 ", "238.5% ", "+2.875%", "4.125％", "2026-12-22 の値", "国際決済銀行"):
        assert w in h, w
    assert "2026-04-20" not in h and "2026-07-04" not in h and "参考値" not in h


def test_stopped_feeds_show_no_number(monkeypatch):
    h = _page(monkeypatch, _doc(), TODAY + dt.timedelta(days=60))
    assert h.count("いまは取得できていません</div>") == 5 and "238.5%" not in h
    assert "各国の政策金利を、いまは取得できていません" in h and "4.125" not in h


def test_no_hand_written_numbers_come_back():
    src = open(os.path.join(ROOT, "generate_market_news.py"), encoding="utf-8").read()
    assert not re.search(r"^\s*MANUAL_METRICS\s*=", src, re.M)
    assert not re.search(r'POLICY\s*=\s*\{\s*"', src)


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([os.path.abspath(__file__), "-q"]))
