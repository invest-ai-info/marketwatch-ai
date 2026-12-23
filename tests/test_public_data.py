# -*- coding: utf-8 -*-
"""ページに出す数字が、載せてよいと確かめた公式の出どころだけかを見張るテスト（2026-12-23 新設）。

実行:  python -m pytest -q tests/test_public_data.py
"""
import datetime as dt
import inspect
import io
import json
import os
import re
import sys
import warnings
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import build_public_data as P  # noqa: E402

with warnings.catch_warnings():
    warnings.simplefilter("ignore", SyntaxWarning)
    import generate_market_news as M  # noqa: E402

TODAY = dt.date(2026, 12, 23)
NOW = dt.datetime(2026, 12, 23, 9, tzinfo=M.JST)
XML = b"""<g:Envelope xmlns:g="g" xmlns="e"><Cube>
<Cube time="2026-12-22"><Cube currency="USD" rate="1.10"/><Cube currency="JPY" rate="176"/><Cube currency="GBP" rate="0.88"/><Cube currency="AUD" rate="1.65"/></Cube>
<Cube time="2026-12-21"><Cube currency="USD" rate="1.00"/><Cube currency="JPY" rate="150"/><Cube currency="GBP" rate="0.80"/><Cube currency="AUD" rate="1.50"/></Cube>
<Cube time="2026-12-18"><Cube currency="USD" rate="N/A"/><Cube currency="JPY" rate="150"/><Cube currency="GBP" rate="0.80"/><Cube currency="AUD" rate="1.50"/></Cube>
</Cube></g:Envelope>"""


def _doc():
    months = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)][:-1]
    return {"fx": {"points": P.parse_ecb(XML)},
            "commodity": {"months": months, "gold": [100.0] * 22 + [110.0], "oil": [50.0] * 22 + [45.0]}}


def test_ecb_cross_rates():
    pts = P.parse_ecb(XML)
    assert [d for d, _ in pts] == ["2026-12-21", "2026-12-22"]          # 古い順・欠けた日は飛ばす
    t = {r["key"]: r for r in P.fx_table(_doc(), TODAY)}
    assert len(t) == 9 and t["usdjpy"]["value"] == pytest.approx(160) and t["usdjpy"]["d1"] == pytest.approx(100 / 15)
    assert t["eurusd"]["value"] == pytest.approx(1.1) and t["gbpaud"]["value"] == pytest.approx(1.875)
    cs = P.currency_strength(_doc(), TODAY)
    assert max(cs, key=cs.get) == "EUR" and min(cs, key=cs.get) == "JPY"


def test_old_numbers_are_not_shown():
    late = TODAY + dt.timedelta(days=100)
    assert P.fx_table(_doc(), late) == [] and P.currency_strength(_doc(), late) == {} and P.commodity_table(_doc(), late) == ([], None)
    assert P.fx_table({}, TODAY) == [] and P.commodity_table({}, TODAY) == ([], None)


def test_xlsx_and_pink_sheet():
    b = io.BytesIO()
    m = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    r = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook {m} xmlns:r="{r}"><sheets><sheet name="Monthly Prices" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="p"><Relationship Id="rId1" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/sharedStrings.xml", f"<sst {m}>" + "".join(f"<si><t>{t}</t></si>" for t in ("Crude oil, average", "Gold ", "1960M01", "1960M02", "…")) + "</sst>")
        z.writestr("xl/worksheets/sheet1.xml", f"""<worksheet {m}><sheetData>
<row><c r="B5" t="s"><v>0</v></c><c r="BR5" t="s"><v>1</v></c></row>
<row><c r="A7" t="s"><v>2</v></c><c r="B7"><v>1.63</v></c><c r="BR7"><v>35.27</v></c></row>
<row><c r="A8" t="s"><v>3</v></c><c r="B8" t="s"><v>4</v></c><c r="BR8"><v>35.27</v></c></row></sheetData></worksheet>""")
    got = P.parse_pink_sheet(P.read_xlsx_sheet(b.getvalue(), "Monthly Prices"))
    assert got == {"months": ["1960-01"], "gold": [35.27], "oil": [1.63]}


def test_long_series_joins_without_gap_or_overlap():
    with open(P.LONG, encoding="utf-8") as f:
        long_doc = json.load(f)
    assert set(long_doc["series"]) == {"usdjpy", "gold"}                 # 株の指数は載せない
    s = P.long_series(P.load(), long_doc)
    for k, start in (("gold", 1871), ("usdjpy", 1949), ("oil", 1960)):
        y = [int(v) for v in s[k][0]]
        assert y[0] == start and y == list(range(start, y[-1] + 1)) and len(y) == len(s[k][1]) and min(s[k][1]) > 0, k
    # 年をまたいだら、前の年の最後の値も残す
    pts = [["2026-12-31", {"USD": 1.0, "JPY": 150, "GBP": 1, "AUD": 1}], ["2027-01-04", {"USD": 1.0, "JPY": 160, "GBP": 1, "AUD": 1}]]
    d, p = P.long_series({"fx": {"points": pts}}, long_doc)["usdjpy"]
    assert d[-2:] == ["2026", "2027"] and p[-2:] == [150, 160]


def test_failed_fetch_keeps_the_last_file(monkeypatch, tmp_path):
    f = tmp_path / "p.json"
    f.write_text(json.dumps(_doc()))
    monkeypatch.setattr(P, "OUT", str(f))
    monkeypatch.setattr(P, "load", lambda path=None: json.loads(f.read_text()))
    monkeypatch.setattr(P, "_get", lambda *a, **k: (_ for _ in ()).throw(OSError("x")))
    assert P.main() == 1 and json.loads(f.read_text()) == _doc()


# ── Yahoo などの数字をページに戻さない ──
PAGE_FUNCS = [M.main, M.load_home_data, M.build_home_v2, M.build_charts_html, M.build_vix_html, M.build_hot_assets_html, M.build_market_health_html]


def test_pages_do_not_fetch_or_name_unapproved_prices():
    for f in PAGE_FUNCS:
        code = re.sub(r'""".*?"""', "", inspect.getsource(f), count=0 if f is M.main else 1, flags=re.S)
        code = re.sub(r"#[^\n]*", "", code)
        for w in ("get_price(", "yf.", "fetch_spark_closes", "fetch_currency_strength", "JP_RANKINGS_PATH", "jp-highs", "yfinance", "Yahoo Finance"):
            assert w not in code, (f.__name__, w)
    src = open(P.__file__, encoding="utf-8").read().replace("\\.", ".")
    assert set(re.findall(r"https:[/\\]+([\w.]+)", re.sub(r'^""".*?"""', "", src, flags=re.S))) <= {"www.ecb.europa.eu", "www.worldbank.org", "thedocs.worldbank.org"}


def test_reading_pages_show_no_numbers_of_their_own():
    v, h = M.build_vix_html(NOW), M.build_hot_assets_html(NOW)
    assert "chartVIX" not in v and "買い場" not in v and "逆張り" not in v and "cboe.com" in v
    assert "jprank" not in h and "kabutan.jp" in h and "release.tdnet.info" in h
    for p in (v, h, M.build_charts_html(NOW)):
        assert p.count('data-disclaimer="kinsho-v1"') == 1


def test_charts_page_has_only_the_three_series_with_sources():
    c = M.build_charts_html(NOW)
    assert re.findall(r'<canvas id="(\w+)"', c) == ["chartGold", "chartFX", "chartOil"]
    for w in ("NK_PRICES", "SP_PRICES", "Shiller", "LBMA"):
        assert w not in c, w
    for w in ("The World Bank: Commodity Price Data (The Pink Sheet)", 'href="https://creativecommons.org/licenses/by/4.0/"', "FRB「H.10」", "Source: ECB statistics."):
        assert w in c, w


def test_price_records_are_not_served_or_offered():
    import check_site_consistency as C
    ex = C._pages_excludes(open("_config.yml", encoding="utf-8").read())
    for f in ("signals-log.csv", "signals-log.json", "signals-recent.json", "jp-rankings.json", "jp-highs.json", "touraku-history.json", "weekly-levels.json", "highs-ledger.csv"):
        assert C._pages_excluded(f, ex), f
    src = open("generate_track_record_page.py", encoding="utf-8").read()
    assert 'href="signals-log' not in src and "pane-data" not in src and 'e.get("stop_loss")' not in src


def test_reasons_do_not_leak_prices():
    import generate_track_record_page as T
    assert T._cause_text({"primary_cause": "トレンドに逆らった"}) == "トレンドに逆らった"
    for t in ("25MA（1.6645）を割れた", "3600ドルで反落", "25MAは7393.16"):
        assert T._cause_text({"primary_cause": t}) == "値段の入った説明のため省略"


def test_workflow_commits_the_public_data():
    assert "public-data.json" in open(".github/workflows/update-market-news.yml", encoding="utf-8").read()


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
