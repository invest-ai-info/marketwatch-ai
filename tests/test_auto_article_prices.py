"""自動で作る記事に Yahoo の値段を出さない（2026-12-24 オーナー「自動の記事から直す」）。"""
import datetime as dt
import glob
import os
import re
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import auto_weekly_strategy as W  # noqa: E402
import build_public_data as P  # noqa: E402
import check_site_consistency as C  # noqa: E402

def ctx(**over):
    d = {"snapshot": [{"name": "日経225", "price": "61,550", "note": "20日線(59,220)の上"}],
         "scenarios": [{"type": "bull", "title": "買い戻し", "prob": "30%",
                        "body": "米CPIが2.8%を下回る場合。日経225は62,914が焦点。S&P500に買い戻しが入る余地はある。"},
                       {"type": "base", "title": "もみ合い", "prob": "45%", "body": "材料待ちになりやすい。"},
                       {"type": "bear", "title": "調整", "prob": "25%", "body": "利上げへの警戒が強まる場合。ドル円は161.5付近。"}],
         "asset_strategies": [{"name": "日本株", "text": "年末は動きが荒くなりやすい。"},
                              {"name": "金", "text": "3,677.9で横ばい。ただし地政学の不安が支える。"},
                              {"name": "米国株", "text": "指標が多い。様子見が無難。"}]}
    d.update(over)
    return d


@pytest.mark.parametrize("t", ["61,550", "161.5付近", "ATRは0.88", "20日線の上", "200週線", "S&P500は7,372", "6万円台", "160円付近",
                               "全主要指数がMA50を下回る", "MA3本全ての下", "この水準帯を上抜けると", "1.3%超下落"])
def test_price_levels_are_caught(t):
    assert W.has_price_level(t)


@pytest.mark.parametrize("t", ["S&P500に買い", "日経225は底堅い", "12/18の日銀会合", "2026年の見通し", "CPIは前年比2.8%", "米10年債利回りが5.35%超へ上昇",
                               "政策金利1.25%", "雇用者数は12万人", "発表は22:30 JST"])
def test_plain_facts_are_kept(t):
    assert not W.has_price_level(t)


def test_scenario_section_has_no_levels():
    h = W.build_scenario_section_html(ctx())
    for x in ("61,550", "62,914", "161.5", "3,677", "weekly-levels", "無難", "地政学の不安", "<p></p>", "</strong></li>"):
        assert x not in h, x
    assert "米CPIが2.8%を下回る場合" in h and "年末は動きが荒くなりやすい" in h and "S&P500に買い戻し" in h


@pytest.mark.parametrize("bad", [{"body": "ドル円は161.5付近。"}, {"title": "S&P500が7,500を試す"}, {"body": ""}])
def test_section_is_dropped_when_a_scenario_is_empty(bad):
    c = ctx()
    c["scenarios"][2].update(bad)
    assert W.build_scenario_section_html(c) == ""
    assert W.build_scenario_section_html({}) == ""


def test_meaning_is_not_flipped_by_dropping():
    f = W.drop_level_sentences
    assert f("下値は62,000。ただし地政学の不安が支える。") == ""                        # 受ける文だけを残さない
    assert f("利下げなら買い戻しが入る。ただし全主要指数がMA50を下回る。") == ""            # 打ち消しだけを消さない
    assert f("指標が多い週。新規エントリーは慎重に。") == "指標が多い週。"


def test_official_levels_come_from_public_data(monkeypatch):
    day = dt.date(2026, 12, 20)
    pts = [[(day - dt.timedelta(days=n)).isoformat(), {"USD": 1.1, "JPY": 170.0, "GBP": 0.85, "AUD": 1.65}] for n in range(40, 1, -1)]
    monkeypatch.setattr(P, "load", lambda: {"fx": {"points": pts}})
    h = W.build_official_levels_html(day)
    assert "154.5" in h and "ECB" in h and "取引に使える値段ではありません" in h
    # 古い・壊れた・無いときは欄ごと出さない
    assert W.build_official_levels_html(day + dt.timedelta(days=60)) == ""
    monkeypatch.setattr(P, "load", lambda: {})
    assert W.build_official_levels_html(day) == ""


def test_published_weekly_articles_are_clean():
    for p in glob.glob(os.path.join(ROOT, "guide-weekly-2*.html")):
        h = open(p, encoding="utf-8").read()
        assert not re.search(r"weekly-levels|Yahoo|yfinance", h), os.path.basename(p)


def test_new_articles_with_quote_page_source_are_errors():
    art = '"datePublished":"%s" <p>（出典：<b>Yahoo Finance</b> 2026-12-26）</p>'
    assert C.price_source_hits(art % "2026-12-26")
    assert not C.price_source_hits(art % "2026-12-20")          # 前の記事は1本ずつ直す
    assert not C.price_source_hits('"datePublished":"2026-12-26" （出典：Reuters/Yahoo!ニュース 2026-12-26）')


def test_release_dates_come_from_the_official_calendar():
    """手書きの表が FOMC・日銀・PCE の日付を間違えていた（2026-12-24 発見）。"""
    import auto_indicator_preview as A
    S = A.INDICATOR_SCHEDULE
    assert "2026-12-10" in S["fomc"]["schedule"] and "2026-12-16" not in S["fomc"]["schedule"]
    assert "2026-12-18" in S["boj"]["schedule"] and "2026-12-19" not in S["boj"]["schedule"]
    assert A.info_on(S["fomc"], "2026-12-10")["time_jst"] == "4:00"
    for k in S:
        assert S[k]["schedule"], k                       # 名前が変わって1件も拾えなくなったら気づく
        assert len(S[k]["schedule"]) == len(set(S[k]["schedule"]))
    assert not any(A.load_official_schedule("/nonexistent.json").values())


def test_published_previews_carry_the_checked_dates():
    """過去の記事の日付の訂正（2026-12-24）が、後の作業で元に戻っていないか。"""
    import fix_preview_dates as F
    for key, when in F.FIX.items():
        h = open(os.path.join(ROOT, f"guide-auto-{key}.html"), encoding="utf-8").read()
        d = dt.date.fromisoformat(when[:10])
        assert f"{d.month}/{d.day} 日本時間 {when[11:]}" in h and 'data-correction="preview-date"' in h, key
        assert F.fix(h, key) == h


def test_published_weekly_schedules_are_fixed_once():
    import fix_weekly_schedule as F
    for p in glob.glob(os.path.join(ROOT, "guide-weekly-2026-*.html")):
        d = dt.date.fromisoformat(os.path.basename(p)[13:23])
        if d <= dt.date(2026, 12, 21):
            h = open(p, encoding="utf-8").read()
            assert F.fix(h, d) == h, d


def test_weekday_check():
    page = '"datePublished": "2026-12-20" %s'
    bad = lambda t: C.weekday_errors(page % t)  # noqa: E731
    assert bad("12月17日（水）") and bad("2026年9月18日（木）") and bad("12/18（木・現地）") and bad("<b>12月17日</b>（水）")
    assert not bad("12月17日（木）") and not bad("4月8日（水）") and not bad("1月13日（水）")   # 4月＝同じ年、1月＝翌年
    assert not bad("3月期（単体）") and not bad("2月30日（月）")


def test_articles_have_right_weekdays():
    for p in glob.glob(os.path.join(ROOT, "guide-news-*.html")) + glob.glob(os.path.join(ROOT, "guide-weekly-*.html")):
        with open(p, encoding="utf-8") as f:
            assert C.weekday_errors(f.read()) == [], os.path.basename(p)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
