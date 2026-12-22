# -*- coding: utf-8 -*-
"""ページの名前と新しい見た目（2026-12-22 オーナー「他のページも作って・カテゴリーのタイトルが分かりづらければ変えて」）

固定すること:
  ・ナビの名前とページの h1 が同じ言葉で始まる（ナビで押した言葉がページに無い、をなくす）
  ・表示の名前だけを変え、記事一覧の data-category と id（自動公開が照合に使う）は変えない
  ・記事の終わりの案内は1つだけ・何度かけても同じ・オフで消える
  ・検証の結果の最初の画面は件数だけ（成績の数字を出さない）・免責を残す
実行:  python -m pytest -q tests/test_page_names.py
"""
import os
import re
import sys
import tempfile
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import apply_site_frame as F  # noqa: E402
import research_map as R  # noqa: E402

NAMES = dict(F.NAV_V2 + F.NAV_V2_MORE)
SRC = {"track-record.html": "research_map.py", "research-list.html": "research_map.py",
       "political-feed.html": "build_political_feed_page.py", "youtube-summary.html": "generate_youtube_summary.py",
       "guides.html": "guides.html", "holdings.html": "holdings.html"}


def _read(p):
    return open(os.path.join(ROOT, p), encoding="utf-8").read()


def test_nav_name_is_the_page_name():
    gen = _read("generate_market_news.py")
    heads = re.findall(r'brand_header\("[^"]*", "([^"]+)"', gen)
    for href in ("market-health.html", "calendar.html", "hot-assets.html", "charts.html"):
        assert any(h.startswith(NAMES[href]) for h in heads), (href, heads)
    for href, src in SRC.items():
        h1s = re.findall(r"<h1>(.*?)</h1>", _read(src))
        want = "投資YouTubeの要約" if href == "youtube-summary.html" else NAMES[href]
        assert any(want in h for h in h1s), (href, h1s)


def test_guides_keys_are_unchanged():
    g = _read("guides.html")
    assert re.findall(r'id="(cat-[\w-]+)" data-category="([^"]+)"', g) == [
        ("cat-tools", "ツール"), ("cat-lab", "自動売買の研究日誌"), ("cat-signal-lab", "AIシグナル研究日誌"),
        ("cat-trap", "株の落とし穴"), ("cat-entry", "エントリー方法の研究"), ("cat-company", "数字で見る企業"),
        ("cat-tse", "東証のしくみ"), ("cat-scam", "投資詐欺から身を守る")]
    ids = set(re.findall(r'class="category-section" id="(cat-[\w-]+)"', g))
    jump = g[g.index('class="cat-jump"'):g.index('class="category-section"')]
    assert set(re.findall(r'href="#(cat-[\w-]+)"', jump)) == ids          # 飛び先の抜け・死んだ飛び先が無い


def test_next_band_once_and_off():
    page = '<html><body><p>本文</p><footer>x</footer></body></html>'
    on = F.apply_next_v2(page, True)
    assert on.count(F.NEXT_V2) == 1 and on.index(F.NEXT_V2) < on.index("<footer")
    assert F.apply_next_v2(on, True) == on and F.apply_next_v2(on, False) == page
    assert F.apply_next_v2("<p>フッター無し</p>", True) == "<p>フッター無し</p>"


def test_progress_band_counts_only():
    band = R.build_progress_band(updated="2026-12-22 12:00 JST")
    going, ended = map(int, re.search(r"途中(\d+)件、終わったもの（途中で止めたものを含む）(\d+)件", band).groups())
    assert band.count("<i></i>") == going + 1 and band.count('<i class="e"></i>') == ended + 1     # +1＝下の凡例
    page = R.build_list_page()
    assert going == sum(int(n) for n in re.findall(r'<a href="#\w+"><b>(\d+)件</b>', page))        # 一覧の件数と同じ
    text = re.sub(r"<[^>]+>", "", band)
    assert not re.search(r"勝率|%|％|\dR|もうけ", text)
    assert "検証の結果" in R.build_progress_band(root=tempfile.mkdtemp())                         # 記録が無くても作れる


def test_track_page_keeps_the_notices():
    s = _read("generate_track_record_page.py")
    note = s[s.index('<div class="tr-note">'):s.index('<h2 id="pane-top"')]
    vis = note[:note.index("<details>")]                                  # 開かなくても見える部分
    for w in ("将来の取引成績を保証するものではありません", "投資助言ではありません", "金融商品取引業者ではなく", "ご自身の責任"):
        assert w in vis, w
    for w in ("集計から除外", "統計的信頼性は限定的", "投資勧誘ではありません"):
        assert w in note, w
    assert "以上で安定" not in s and "以上が安定" not in s


def test_lead_only_on_band_pages():
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
    for n, lead in F.PAGE_LEAD_V2.items():
        assert n in F.V2_PAGES and not re.search("必ず|絶対|確実|おすすめ|一択", lead), n


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
