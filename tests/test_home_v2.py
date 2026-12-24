# -*- coding: utf-8 -*-
"""トップ（build_home_v2）のテスト。2026-11-05 新設・2026-12-23 Yahoo の値段をやめて為替と国債だけにした。

ネットワークには出ない（数字は差し替える）。

実行:  python -m pytest -q tests/test_home_v2.py
"""
import html
import inspect
import json
import os
import re
import sys
import unicodedata
import warnings
from datetime import datetime

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
with warnings.catch_warnings():
    warnings.simplefilter("ignore", SyntaxWarning)   # build_html の中の JS の正規表現（もとからある）
    import generate_market_news as M  # noqa: E402

import build_public_data as P  # noqa: E402

NOW = datetime(2026, 11, 5, 12, 47, tzinfo=M.JST)
SECTIONS = ["header", "nav", "hero", "prices", "points", "schedule", "quiz", "lab", "changes", "near", "new", "themes",
            "picks", "ad", "markets", "headlines", "newsletter", "footer"]
BANNED = ["必ず", "絶対", "確実", "おすすめ", "一択"]


ROW = {"USD": 1.0, "JPY": 160.0, "GBP": 0.8, "AUD": 1.6}
DOC = {"fx": {"points": [["2026-11-03", ROW], ["2026-11-04", {**ROW, "JPY": 161.0, "AUD": 1.59}]]}}
RATES = {"us": [("2026-11-03", 4.98), ("2026-11-04", 5.02)], "jp": [("2026-11-04", 2.744), ("2026-11-05", 2.744)]}


@pytest.fixture
def offline(monkeypatch):
    """ネットワークに出る部品を差し替える。"""
    monkeypatch.setattr(M, "get_price", _boom)                  # Yahoo の値段はトップでは使わない
    monkeypatch.setattr(M, "fetch_currency_strength", _boom)
    return M


def _data(**over):
    t = NOW.date()
    d = {"fx": P.fx_table(DOC, t), "cs": P.currency_strength(DOC, t), "fx_day": "2026-11-04", "fx_prev": "2026-11-03", "rates": RATES}
    d.update(over)
    return d


def _page(**over):
    return M.build_home_v2(_data(**over), NOW)


def _boom(*a, **k):
    raise RuntimeError("壊れた")


# ── main とのつなぎ ──
def test_main_writes_index_with_the_official_numbers():
    assert M._index_builder() is M.build_home_v2                  # 古い build_html（Yahoo の値段）へは戻らない
    src = inspect.getsource(M.main)
    assert "index_content = _index_builder()(load_home_data(now_jst), now_jst)" in src
    assert not re.search(r"\bbuild_html\(", src)


# ── 各節が1回ずつ・免責は1つ ──
def test_each_section_once_and_one_disclaimer(offline):
    h = _page()
    for s in SECTIONS:
        assert h.count(f'data-v2="{s}"') == 1, s
    assert h.count('data-disclaimer="kinsho-v1"') == 1
    assert h.count("<header") == 1 and h.count("<footer") == 1 and h.count("<h1") == 1
    assert h.count('id="mlb2-42383897"') == 1        # メルマガの登録フォームは1つ
    assert h.count("data-mw-ads=") == 1               # 広告の枠は1つ
    assert h.count("pagead2.googlesyndication.com") == 1
    hd = h[h.index('data-v2="header"'):h.index("</header>")]
    assert M.SITE_NAME_V2 in hd and 'id="theme-toggle"' in hd and 'id="v2-search"' in hd


def test_removed_parts_are_gone(offline):
    body = _page().split("<body", 1)[1]
    for gone in ("MarketWatch AI でできること", "注目の解説記事", "本日のマーケット",
                 "01_hero_tokyo_market_banner.png", 'class="jump-bar"', "md-title", "rs-band",
                 'data-t="h"', "rk-tab", "📰 更新履歴", M.SITE_TAGLINE, M.SUBBRAND_HTML,
                 "本データは自動取得・表示であり", "※ 当サイトは情報提供を目的としており", 'class="nav-btn'):
        assert gone not in body, gone


def test_head_keeps_seo_ga_adsense_favicon(offline):
    head = _page().split("</head>", 1)[0]
    for s in ("<title>", '<meta name="description"', '<link rel="canonical" href="https://marketwatch-jp.com/">',
              'property="og:title"', "application/ld+json", M.GA4_MEASUREMENT_ID,
              "adsbygoogle.js?client=ca-pub-2552122294306014", 'href="favicon.svg"', "<style data-mw-frame>"):
        assert s in head, s


def test_safe_write_keeps_one_newsletter_and_adds_back_to_top(offline, tmp_path):
    p = tmp_path / "index.html"
    assert M.safe_write(str(p), _page())
    out = p.read_text(encoding="utf-8")
    assert out.count('id="mlb2-42383897"') == 1       # safe_write が2つ目を差し込まない
    assert out.count('id="mw-back-to-top"') == 1
    assert 'action="https://assets.mailerlite.com/jsonp/2419467/forms/189793597614196622/subscribe"' in out
    assert "webforms.min.js" in out and "function ml_webform_success_42383897" in out


def test_health_check_can_read_last_updated(offline):
    pytest.importorskip("requests")
    import check_site_health as H
    got = H.parse_updated_at(_page())
    assert got is not None and (got.year, got.month, got.day, got.hour, got.minute) == (2026, 11, 5, 12, 47)


# ── ナビ・リンク先 ──
def test_nav_links_point_at_real_files(offline):
    h = _page()
    nav = h[h.index('data-v2="nav"'):h.index("</header>")]
    hrefs = re.findall(r'href="([^"]+)"', nav)
    assert hrefs == [x for x, _ in M.HOME_V2_NAV + M.HOME_V2_MORE]
    for href in hrefs:
        assert os.path.exists(href.split("#")[0]), href
    assert "<details" in nav                                       # もっと見るは <details> の一覧
    assert 'id="cat-tools"' in open("guides.html", encoding="utf-8").read()  # 計算ツールの行き先
    emoji = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
    assert not any(emoji.search(t) for _, t in M.HOME_V2_NAV + M.HOME_V2_MORE)


def test_other_local_links_point_at_real_files(offline):
    """新着（記事のファイルは日々増える）以外のリンク先がそろっているか。"""
    h = _page()
    i, j = h.index('data-v2="new"'), h.index('data-v2="themes"')
    rest = h[:i] + h[j:]
    for href in set(re.findall(r'href="([^"#:?]+\.html)(?:#[^"]*)?"', rest)):
        assert os.path.exists(href), href
    assert 'href="about.html#policy">編集方針・訂正の方針' in h


def test_picks_are_six_real_files():
    assert len(M.HOME_V2_PICKS) == 6
    for f, *_ in M.HOME_V2_PICKS:
        assert os.path.exists(f), f


# ── テーマ別に読む（2026-12-08・アクセス減の対策A）──
def test_themes_link_real_indexable_guides_not_in_picks():
    """リンク先はあって、検索に出す設定（noindex でない）で、よく読まれている解説と重ならない。数は15〜20本。"""
    picks = {f for f, *_ in M.HOME_V2_PICKS}
    files = [f for _n, _m, links in M.HOME_V2_THEMES for f, _t in links]
    assert 15 <= len(files) <= 20 and len(files) == len(set(files))
    for f in files:
        assert os.path.exists(f), f
        assert f not in picks, f
        head = open(f, encoding="utf-8").read().split("</head>", 1)[0]
        assert not re.search(r'<meta name="robots" content="[^"]*noindex', head), f
    guides = open("guides.html", encoding="utf-8").read()
    for _n, more, _l in M.HOME_V2_THEMES:
        page, _, anchor = more.partition("#")
        assert page == "guides.html"
        if anchor:
            assert f'id="{anchor}"' in guides, more   # 一覧のその欄が guides.html にある


def test_themes_section_shows_every_link_once(offline):
    h = _page()
    sec = h[h.index('data-v2="themes"'):h.index('data-v2="picks"')]
    for name, more, links in M.HOME_V2_THEMES:
        assert f"<h3>{name}</h3>" in sec and f'href="{more}"' in sec
        for f, t in links:
            assert sec.count(f'href="{f}"') == 1 and f">{html.escape(t)}</a>" in sec, f
    assert h.index('data-v2="themes"') < h.index('data-v2="picks"') < h.index('data-v2="ad"')


# ── 値動き ──
def test_ticker_orders_by_size_and_marks_zero_flat(offline):
    t = M._v2_ticker(_data())
    cells = re.findall(r'<div class="n">(.*?)</div><div class="v">(.*?)</div></div><div class="tr".*?</div><div class="c ([a-z]*)">(.*?)</div>', t)
    got = {n: (v, cls, c) for n, v, cls, c in cells}
    assert len(cells) == 9 and got["ドル円"] == ("161.00", "up", "▲0.63%") and got["豪ドル米ドル"][0] == "0.6289"
    assert got["ポンドドル"] == ("1.2500", "na", "±0.00%")
    size = [float(c.strip("▲▼±%")) for *_x, c in cells]
    assert size == sorted(size, reverse=True)
    assert "取得できていません" in M._v2_ticker({})


# ── ① 今日の要点 ──
def test_points_are_three_lines_with_note(offline):
    h = _page()
    card = h[h.index('data-v2="points"'):h.index('data-v2="schedule"')]
    assert card.count("<li>") == 3
    assert "<b>豪ドルが強く、円が弱い</b>" in card and "<b>豪ドル円</b>（1.26%の上げ・11/3→11/4）" in card
    assert "米国が0.04ポイントの上昇（11/4）、日本が変わらず（11/5）" in card
    assert "10年国債の金利は、米国が5.02%、日本が2.74%で、差は2.28%です。" in h
    assert "売買の推奨ではありません" in card


def test_only_official_sources_are_named(monkeypatch, offline):
    monkeypatch.setattr(M, "build_news_ticker_section", lambda: "")   # 各社の見出しは別の話
    monkeypatch.setattr(M, "_v2_new_items", lambda now: [])              # 記事の題名も別
    h = _page()
    for w in ("Yahoo", "日経平均は", "VIX（恐怖指数）は", "ビットコイン</div>"):
        assert w not in h, w
    for w in ("Source: ECB statistics.", "FRB「H.15」", "財務省「国債金利情報」"):
        assert w in h, w


# ── 検証の帯の数字 ──
def test_lab_numbers_are_the_research_band_numbers(offline):
    import research_map
    m = research_map.collect()
    n_journal, _ = M._latest_signal_lab()
    h = _page()
    hero = h[h.index('data-v2="lab"'):h.index('data-v2="new"')]
    band = M.build_research_band()
    for n in (m["n_active"], n_journal, len(m["ended"])):
        assert f"<b>{n}本</b>" in hero and f"<b>{n}本</b>" in band, n


# ── 新着 ──
def test_new_items_are_the_latest_five_of_the_update_history(monkeypatch, offline):
    items = M._v2_new_items(NOW)
    assert len(items) == 5
    monkeypatch.setattr(M, "fetch_spark_closes", lambda sym, n=5: [1.0, 2.0])
    monkeypatch.setattr(M, "fetch_currency_strength", lambda: {})
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    old = M.build_html({}, {}, NOW, None)
    i = old.index("📰 更新履歴")
    hist = old[i:old.index("</details>", i)]
    assert [h for _w, _c, _t, h, _ti in items] == re.findall(r'<a href="([^"]+)"', hist)[1:6]  # 先頭は記事一覧への案内


def test_new_item_labels(monkeypatch):
    rows = [
        {"date": "2026-11-06", "line": '・<b>2026-11-06</b>: 🧪 解説「<a href="guide-signal-lab-141.html" style="color:#0969da"><b>4時間足だけ63.9%で優位？【研究日誌 #141】</b></a>」公開'},
        {"date": "2026-11-05", "line": '・<b>2026-11-05</b>: 🔬 解説「<a href="guide-company-6501-hitachi.html" style="color:#0969da"><b>日立製作所</b></a>」公開'},
        {"date": "2026-11-04", "line": '・<b>2026-11-04</b>: 📰 解説「<a href="guide-news-2026-11-04.html" style="color:#0969da"><b>【11/4】S&P500 が上昇</b></a>」公開'},
        {"date": "2026-11-03", "line": '・<b>2026-11-03</b>: 📚 解説「<a href="guide-nisa.html" style="color:#0969da"><b>新NISA</b></a>」公開'},
    ]
    monkeypatch.setattr(M, "_history_items_from_build_html", lambda: [dict(r) for r in rows])
    monkeypatch.setattr(M, "build_weekly_history_item", lambda now: None)
    got = M._v2_new_items(NOW)
    assert [(w, c, t) for w, c, t, _h, _ti in got] == [
        ("11/6", "res", "研究日誌"), ("11/5", "co", "企業"), ("11/4", "nw", "ニュース"), ("11/3", "", "解説")]
    assert "%" not in got[0][4]                     # トップに成績の数字を出さない（研究の帯と同じ切り方）
    assert got[1][4] == "日立製作所（6501）"
    assert got[2][4] == "【11/4】S&P500 が上昇"     # 出すときに html.escape する


def test_new_items_are_escaped_on_the_page(monkeypatch, offline):
    monkeypatch.setattr(M, "_v2_new_items", lambda now: [("11/4", "nw", "ニュース", "guide-news-x.html", "S&P500 <b>上昇</b>")])
    h = _page()
    assert '<a href="guide-news-x.html">S&amp;P500 &lt;b&gt;上昇&lt;/b&gt;</a>' in h


def test_history_is_read_from_build_html_not_copied():
    items = M._history_items_from_build_html()
    assert len(items) > 50 and all(set(it) == {"date", "line"} for it in items)
    src = open("generate_market_news.py", encoding="utf-8").read()
    assert src.count("    _history_items = [\n") == 1     # publish_article.py が書き足す先は1か所だけ


# ── 国債の金利と通貨 ──
def test_rate_card():
    card = M._v2_rate_card(RATES)
    assert card.count("<tr>") == 3 and "5.02%" in card and "+0.04" in card and "<b>2.28%</b>" in card
    assert M._v2_rate_card({"us": RATES["us"]}).count("<tr>") == 1 and M._v2_rate_card({}) == ""


def test_fx_card_orders_strong_to_weak():
    card = M._v2_fx_card({"USD": -0.24, "EUR": 0.04, "GBP": None, "JPY": -0.14, "AUD": 0.31})
    order = re.findall(r"<li><span>\S+ (\S+)</span>", card)
    assert order == ["豪ドル", "ユーロ", "円", "米ドル"]
    assert "left:50%;width:50.0%;background:var(--up)" in card and "right:50%;width:38.7%;background:var(--down)" in card
    assert M._v2_fx_card(None) == "" and M._v2_fx_card({"USD": None}) == ""


# ── 壊れたときもページは出る ──
def test_page_survives_missing_data(monkeypatch, offline):
    import research_map
    monkeypatch.setattr(research_map, "collect", _boom)
    monkeypatch.setattr(M, "build_news_ticker_section", _boom)
    monkeypatch.setattr(M, "_v2_new_items", _boom)
    h = M.build_home_v2({}, NOW)
    assert h.rstrip().endswith("</html>")
    for gone in ('data-v2="markets"', 'data-v2="headlines"', 'data-v2="new"', 'class="stats"'):
        assert gone not in h, gone
    assert h.count('data-disclaimer="kinsho-v1"') == 1 and "いまは為替の数字を取得できていません" in h


# ── 見た目（暗い表示は今のサイトと同じ仕組み）──
def test_dark_mode_follows_site_mechanism(offline):
    h = _page()
    assert "body.dark{--bg:" in h and ":root{--bg:#ffffff" in h
    assert "localStorage.getItem('theme')" in h and "classList.toggle('dark'" in h
    assert "#ss-btn{display:none!important}" in h     # 検索は見出しの 🔍 から開く（浮いたボタンは隠す）


# ── 見出し・今日の問い・検証の動き（2026-12-22）──
def _hl(monkeypatch, d1, events=(), nxt=()):
    monkeypatch.setattr(M, "find_upcoming_events", lambda now, days_ahead=3: list(events))
    monkeypatch.setattr(M, "_v2_next_events", lambda today: list(nxt))
    return M._v2_headline({"fx": [{"key": "usdjpy", "d1": d1}]} if d1 is not None else {}, NOW)


def test_headline_says_only_what_the_numbers_say(monkeypatch):
    assert _hl(monkeypatch, 0.62)[0] == "ドル円は円安の向き。" and _hl(monkeypatch, -0.62)[0] == "ドル円は円高の向き。"
    assert _hl(monkeypatch, 0.05)[0] == "ドル円はほぼ横ばい。" and _hl(monkeypatch, None)[0] == "今日の為替と予定。"
    d = NOW.date()
    assert _hl(monkeypatch, 0, nxt=[(d.replace(day=9), "us", "米CPI")])[1] == "次の大きな発表は11月9日。"
    ev = [{"date": d, "name": "豪小売売上高", "importance": "medium"}, {"date": d, "name": "米CPI（10月分）", "importance": "high"}]
    assert _hl(monkeypatch, 0, events=ev)[1] == "今日は米CPIなどの発表。"


def _quiz(monkeypatch, n):
    gates = {k: i < n for i, (k, *_r) in enumerate(M._V2_GATES)}
    monkeypatch.setattr(M, "_v2_quiz", lambda: {"href": "guide-signal-lab-187.html", "title": "問い？【研究日誌 #187】",
                                                 "gates": gates, "rule": "A < B のときに買う", "exit": "5日目の終値", "num": "187"})
    return M._v2_quiz_html()


@pytest.mark.parametrize("n,a", [(0, "5"), (5, "5"), (6, "6"), (7, "7"), (8, "8")])
def test_quiz_answer_matches_the_gates(monkeypatch, n, a):
    q = _quiz(monkeypatch, n)
    assert f'data-a="{a}"' in q and q.count("<b>通った</b>") == n and q.count("<b>落ちた</b>") == 8 - n
    assert ("まだ分かりません" in q and "売買の合図ではありません" in q) == (n == 8)
    before = q[:q.index('id="quiz-ans"')]
    assert "通った</b>" not in before and "落ちた" not in before
    assert re.findall(r'data-v="(\d)"', q) == ["5", "6", "7", "8"]
    assert "A &lt; B" in q and "売買をすすめるものでもありません" in q


def test_quiz_shows_no_performance_numbers(offline):
    """トップ（広告のあるページ）に成績の数字を出さない（2026-09-26 法務チェック）。"""
    q = M._v2_quiz_html()
    assert q and not _performance(q, (M._v2_quiz() or {}).get("rule"))


def _performance(q, rule):
    """成績の数字らしい所。売買の条件の文（例：値幅の下から25%以内）の％だけは成績ではないので見ない（2026-12-25 日誌190）。
    条件の文でも、勝率・損益などの言葉があれば止める。題名・答え・説明の％は今までどおり止める"""
    hit = re.search(r"勝率|損益|利益|もうけ|平均[+＋\-−]", rule or "")
    if rule:
        q = q.replace(f'<p class="rule">{html.escape(rule)}。', '<p class="rule">', 1)
    return hit or re.search(r"勝率|\d\s*[%％]|0\.\d+倍", re.sub(r"<[^>]+>", "", q))


def test_quiz_performance_check_still_bites(monkeypatch):
    """条件の文の％は通す・ほかの場所の成績の数字は止める"""
    ok = "「終値がその日の値幅の下から25%以内」のときに買う"

    def hit(rule=ok, title="問い？", ex="3日目の終値で手じまい"):
        monkeypatch.setattr(M, "_v2_quiz", lambda: {"href": "a.html", "title": title, "gates": {k: True for k, *_r in M._V2_GATES}, "rule": rule, "exit": ex, "num": "190"})
        return bool(_performance(M._v2_quiz_html(), rule))
    assert not hit()
    assert hit(title="勝った回は55%？") and hit(ex="平均+0.3%") and hit(rule="勝率55%の決まり") and hit(rule="買うと利益3%")


def test_quiz_falls_back_to_the_journal_link(monkeypatch):
    monkeypatch.setattr(M, "_latest_signal_lab", lambda: (1, ("guide-signal-lab-99999.html", "問い？【研究日誌 #99999】", "")))
    q = M._v2_quiz_html()
    assert 'href="guide-signal-lab-99999.html"' in q and "quiz-opts" not in q and 'data-step="quiz"' in q


def test_near_reads_only_single_counts():
    s = [{"name": n, "progress": p} for n, p in [
        ("a", "記録 773件（1000件で1回だけ判定）"), ("b", "目印にあてはまった取引 一覧 513回（それぞれ1000回で1回だけ判定）"),
        ("c", "数えた回数 ダウ 1回・ナスダック 3回（それぞれ100回で1回だけ判定）"), ("d", "数えた晩 0回。750回そろったら"),
        ("e", "数えた朝 51営業日（250営業日で1回だけ判定）"), ("f", "数えた回数 0回（50回で1回だけ判定）"), ("g", "")]]
    assert M._v2_near(s) == [("a", 773, 1000, "件"), ("b", 513, 1000, "回"), ("e", 51, 250, "営業日")]


def test_changes_are_dated_and_newest_first():
    now = datetime(2026, 12, 22, 18, 5, tzinfo=M.JST)
    rows = M._v2_changes([{"since": "2026-12-22", "name": "x", "cat": "jp"}, {"since": "2026-12", "name": "y"},
                          {"since": "2026-12-31", "name": "z"}, {"since": "", "name": "w"}], now)
    assert rows[0] == ("2026-12-22", "始めた", "x", "jp") and not {"y", "z", "w"} & {r[2] for r in rows}
    assert [r[0] for r in rows] == sorted((r[0] for r in rows), reverse=True)


# ── 新しく書いた文 ──
V2_FUNCS = [M.build_home_v2, M._index_builder, M._v2_signed, M._v2_part, M._v2_rate_line,
            M._v2_stats, M._v2_ticker, M._v2_points, M._v2_schedule, M._history_items_from_build_html,
            M._v2_new_items, M._v2_rate_card, M._v2_fx_card, M._v2_headline, M._v2_quiz, M._v2_quiz_html,
            M._v2_near, M._v2_changes, M._v2_lab_html, M._v2_next_events]


def test_new_text_has_no_assertive_or_recommending_words(monkeypatch, offline):
    consts = [M.SITE_NAME_V2, M.HOME_V2_NAV, M.HOME_V2_MORE, M.HOME_V2_PICKS, M.HOME_V2_THEMES, M._V2_COUNTDOWN, M._V2_CUR, M._V2_GATES, M._V2_CAT,
              M.HOME_V2_CSS, M.HOME_V2_JS]
    text = "".join(inspect.getsource(f) for f in V2_FUNCS) + str(consts)
    for w in BANNED:
        assert w not in text, w
    # 出来上がりのページからも、ほかの部品（メルマガ・広告・外部の見出し・記事の題名）を除いて確かめる
    monkeypatch.setattr(M, "_v2_new_items", lambda now: [])
    h = _page()
    for reused in (M.NEWSLETTER_FORM, M.AD2_BLOCK, M.build_news_ticker_section(), M.GA4_TAG):
        h = h.replace(reused, "")
    for w in BANNED:
        assert w not in h, w


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
