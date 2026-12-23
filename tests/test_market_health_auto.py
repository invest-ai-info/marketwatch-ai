# -*- coding: utf-8 -*-
"""「市場の温度」に出す数字は、載せてよいと確かめられたものだけ（2026-12-23 オーナー「問題がありそうなものは全部外してください」）。
FRB（米国債）・財務省（日本国債）・alternative.me（暗号資産）。Yahoo・CNN・東証・日経・BIS の数字と、手入力の数字は戻さない。"""
import datetime as dt
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import build_health_history as B  # noqa: E402
import generate_market_news as M  # noqa: E402

TODAY = dt.date(2026, 12, 23)
H15 = """"Series Description","a","b","c","d","e"
"Time Period","RIFLGFCM01_N.B","RIFLGFCM03_N.B","RIFLGFCY05_N.B","RIFLGFCY10_N.B","RIFLGFCY30_N.B"
2026-12-18,4.31,4.42,4.82,4.98,5.37
2026-12-21,4.31,4.45,4.86,5.02,5.41
2026-12-22,ND,ND,ND,ND,ND
"""


def test_parse_h15():
    assert M.parse_h15(H15)[-1] == ("2026-12-21", {"3m": 4.45, "5y": 4.86, "10y": 5.02, "30y": 5.41})
    assert M.parse_h15("<html>403</html>") == [] and M.parse_h15("") == []


def test_public_record_has_only_the_allowed_series(tmp_path):
    p = tmp_path / "h.json"
    p.write_text(json.dumps({"updated_at": "2026-12-22", "gdp_bn": 1, "policy_rates": {"USD": ["2026-12-15", 4.125]},
                             "series": {k: {"points": [["2026-12-22", 1.0]]} for k in ("vix", "cnn_fg", "crypto_fg")}}))
    doc = B.load_history(str(p))
    assert set(doc["series"]) == set(doc["health"]) == {"crypto_fg"} and doc["series"]["crypto_fg"]["points"]
    assert "policy_rates" not in doc and "gdp_bn" not in doc
    src = open(os.path.join(ROOT, "build_health_history.py"), encoding="utf-8").read()
    for host in ("finance.yahoo.com", "cnn.io", "bis.org", "jpx.co.jp", "stlouisfed.org"):
        assert host not in src, host


def _page(monkeypatch, day=TODAY, us=None, crypto=True):
    doc = B.empty_history()
    if crypto:
        doc["series"]["crypto_fg"]["points"] = [["2026-12-22", 12.0]]
    monkeypatch.setattr(M, "load_history", lambda: doc)
    monkeypatch.setattr(M, "fetch_us_yields", lambda: M.parse_h15(H15) if us is None else us)
    monkeypatch.setattr(M, "fetch_jp_10y", lambda: (2.68, "2026-12-22"))
    return M.build_market_health_html({}, 17.6, 103.4, dt.datetime(day.year, day.month, day.day, 9, tzinfo=M.JST))


def test_page_shows_only_the_allowed_numbers(monkeypatch):
    h = _page(monkeypatch)
    for w in ("5.02%", "2.68%", "2.34%", "+0.57%", "順イールド", ">12 ", "2026-12-21 の値", "H.15", "alternative.me"):
        assert w in h, w
    assert h.count('class="big-num"') == 2
    for w in ("17.6", "103.4", "Yahoo", "騰落レシオ", "HYG", "2026-04-20"):
        assert w not in h, w


def test_stopped_or_old_feeds_show_no_number(monkeypatch):
    for h in (_page(monkeypatch, us=[], crypto=False), _page(monkeypatch, TODAY + dt.timedelta(days=60))):
        assert h.count("いまは取得できていません") == 3 and "5.02%" not in h and "2.68%" not in h


def test_no_risky_or_hand_written_numbers_come_back():
    src = open(os.path.join(ROOT, "generate_market_news.py"), encoding="utf-8").read()
    body = src[src.index("def build_market_health_html"):src.index("\ndef safe_write")]
    assert "query1.finance" not in body and "yf." not in body and "vix_val}" not in body and "{touraku" not in body
    assert not re.search(r"MANUAL_METRICS\s*=|POLICY\s*=", src)


def test_jpx_margin_table_is_not_published():
    """JPX の規約は許可なしの再配信を禁じている＝信用残の表をページに戻さない（研究が読む jp-margin.json は残す）"""
    src = open(os.path.join(ROOT, "generate_market_news.py"), encoding="utf-8").read()
    assert "sec-jp-margin" not in src and "信用残ウォッチ" not in src


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([os.path.abspath(__file__), "-q"]))
