# -*- coding: utf-8 -*-
"""サイト共通の枠を全ページへ冪等に敷く（2026-09-23 オーナー判断
「残りのページも同じようなレイアウトで」＝共通の枠だけ。中身はそのまま）。

  ① ナビ11ボタンをパソコン幅（900px〜）で 6＋5 の2段に
     （<style data-mw-frame> を </head> 直前へ。広告枠の上下 40px＝トップと同じ間隔もここ）
  ② 解説記事のヘッダーをサイト標準（ロゴ＋サイト説明＋区分名）に揃える
  ③ 解説記事のナビを 11 ボタン標準に揃える（ボタン抜け・独自ラベル・独自 <nav> を置換）

🔑 update-market-news.yml が毎回 --all で回す。クラウドの記事レーン（news / signal-lab 等）は
   毎日 AI にヘッダーとナビを書かせるので形が揺れる（実測 2026-09-23: 解説記事 495本中
   ヘッダー187本・ナビ282本が標準外。166本は「🏦 大量保有報告」抜けの10ボタン）。
   公開時に1回直すだけでは必ず腐る＝inject_ads / apply_series_nav と同じく毎回かける。
🔑 生成スクリプトが作るページ（トップ・カレンダー等・シグナル成績・YouTube要約・政治発言・
   週次/月次レポート・指標プレビュー）は各スクリプトが FRAME_STYLE_TAG を import して
   </head> 直前に置く＝このファイルが枠の単一の真実。
⚠️ 触るのは <head> の末尾・サイトヘッダー・サイトナビだけ。本文・記事メタ行には触らない。
⚠️ 記事の見出し（<h1>）を含む <header> はサイトヘッダーではない（記事の表紙）ので残す。

🆕 2026-11-05 段階2＝新しい枠（環境変数 FRAME_V2=1 のときだけ・既定はオフ＝今の枠のまま1バイトも変えない）
  解説記事に、新しいトップ（generate_market_news.build_home_v2）と同じ小さなヘッダー（ロゴとサイト名の1行）と
  横1列のナビ（6項目＋「もっと見る」）をかけ、ナビをヘッダーの直後へ移す。上部の免責は数も文面もそのままで、
  見た目だけ小さく落ち着かせる（FRAME_V2_STYLE_TAG）。オンでもオフでも前の形・新しい形のどちらの
  ヘッダーとナビもサイトの枠として見つけて置き換える＝スイッチを切れば次の実行で前の形に戻る。
  トップのロゴとナビの並びの単一の真実もここ（LOGO_V2_SVG・NAV_V2・NAV_V2_MORE。generate_market_news が import）。

使い方:
  python apply_site_frame.py                 # dry-run（--all と同じ対象）
  python apply_site_frame.py --all           # guide-*.html と STATIC_PAGES に適用
  python apply_site_frame.py --files a.html  # 指定ページに適用（guide 以外は ① だけ）
  FRAME_V2=1 python apply_site_frame.py --all  # 新しい枠で適用（guide-*.html。記事以外は下の段階3）

🆕 2026-11-15 段階3＝トップ以外のページもすべてトップの見た目に（オーナー依頼）。V2_PAGES の15本（生成ページ10本＋
  STATIC_PAGES）に新しいヘッダー・ナビ・ページ名の帯・共通の見た目（SKIN_V2）をかける。記事は標準のひな形だけ SKIN_V2。
  スイッチ＝PAGES_V2_ON（1行・環境変数 PAGES_V2=0/1 で上書き）。生成スクリプト（generate_market_news.safe_write・
  generate_track_record_page・research_map・generate_youtube_summary・build_political_feed_page）は書く前に finish_page を通す。
  テスト＝tests/test_site_pages_v2.py
"""
import glob
import os
import re
import sys

import page_palette

LOGO_SVG = ('<svg viewBox="0 0 96 96" style="width:27px;height:27px;vertical-align:-4px;margin-right:2px" '
            'aria-hidden="true"><rect x="2" y="2" width="92" height="92" rx="21" fill="#1E3A6E"/>'
            '<polyline points="16,72 34,50 50,58 70,32" fill="none" stroke="#ffffff" stroke-width="7" '
            'stroke-linecap="round" stroke-linejoin="round"/><circle cx="74" cy="27" r="10.5" fill="#E8A317" '
            'stroke="#ffffff" stroke-width="4"/></svg>')
TAGLINE = "日本人投資家のためのマーケット情報サイト"
# 🆕 2026-10-23 オーナー判断「マーケットウォッチAIの名前は残しつつ、2段目に『AI投資×行動経済学』」。
#   ロゴの行の直下（サイト説明 TAGLINE の上）に置く。言葉や色を変えるときはここだけ直す
#   （生成スクリプトは SUBBRAND_HTML を import。記事と STATIC_PAGES は apply_subbrand が毎回そろえる）
SUBBRAND = "AI投資×行動経済学"
SUBBRAND_HTML = f'<div class="mw-subbrand">{SUBBRAND}</div>'
# 🆕 2026-11-05 オーナー決定＝サイト名を「時短投資ラボ」へ（旧名は他社の登録商標と重なる）。ここが単一の真実。
#    process() が毎回 rename_site をかける＝クラウドの記事レーンが旧名で書いても次の update-market-news で直る。
#    替えるのは旧名の完全一致だけ＝ドメイン・メルマガの目印（固定の検査が見る）・通信の名乗りは触らない。
#    ⚠️ ドメインの移転は別の作業。生成スクリプトの旧名は check_site_consistency が止める
SITE_NAME = "時短投資ラボ"
OLD_SITE_NAME = "MarketWatch AI"
# 🆕 2026-12-08 GA4 のタグの単一の真実（もとは generate_market_news.py にあった＝あちらは import して同じ名前で使う）。
#    検証中リスト（research_map）と YouTube 要約（generate_youtube_summary）にタグが無く、数えていなかった
#    ＝ここから入れる。タグの無い公開ページは check_site_consistency.check_ga4_tag が warning で知らせる
GA4_MEASUREMENT_ID = "G-FMVFEV7Q2E"
GA4_TAG = f"""<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id={GA4_MEASUREMENT_ID}"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){{dataLayer.push(arguments);}}
  gtag('js', new Date());
  gtag('config', '{GA4_MEASUREMENT_ID}');
</script>"""
_JP = "぀-ヿ一-鿿"
# 日本語に隣り合う半角スペースは詰める。「旧名 ○○」「旧名「○○」」は案内なので残す
_RENAME_RE = re.compile(rf"(?:(?<=[{_JP}、。）]) )?(?<!旧名 )(?<!旧名「){re.escape(OLD_SITE_NAME)}(?: (?=[{_JP}]))?")
_RENAME_PAIRS = (
    (f"{OLD_SITE_NAME}（マーケットウォッチAI）", f"{SITE_NAME}（じたんとうしラボ）"),
    (f"{OLD_SITE_NAME}. All", f"{SITE_NAME} All"),
    (f"{OLD_SITE_NAME}. 本サイト", f"{SITE_NAME}。本サイト"),
    (f"{OLD_SITE_NAME} シグナル", f"{SITE_NAME}のシグナル"),
    (',MarketWatch">', f',{SITE_NAME}">'),  # 検索用キーワードの末尾
)
# 題名の末尾のサイト名を外す。移行中は新旧どちらも来る
SITE_SUFFIX_RE = re.compile(r"\s*[-|｜]\s*(?:" + re.escape(OLD_SITE_NAME) + "|" + SITE_NAME + r")\s*$")
_BRAND_END = f"</svg> {SITE_NAME}</div>"  # ロゴの行の終わり（ここ以外に現れない）
_SUBBRAND_RE = re.compile(re.escape(_BRAND_END) + r"(?!\s*" + re.escape(SUBBRAND_HTML) + ")")
SEC_OPEN = ('<div style="margin-top:11px;padding-top:11px;border-top:1px solid rgba(128,128,128,.22)">'
            '<div style="font-size:1.3rem;font-weight:700;color:#1E3A6E">')

NAV_BUTTONS = [
    ("index.html", "🏠 トップページ"),
    ("political-feed.html", "🚨 政治発言ライブ"),
    ("track-record.html", "🧪 シグナル研究"),   # 2026-09-26 オーナー判断「シグナル成績」→研究を主軸に
    ("calendar.html", "📅 経済カレンダー"),
    ("guides.html", "📚 解説記事"),
    ("guide-investment-books.html", "📖 投資本"),
    ("holdings.html", "🏦 大量保有報告"),
    ("market-health.html", "🩺 市場健康度"),
    ("hot-assets.html", "🔥 出来高急増"),
    ("charts.html", "📈 150年チャート"),
    ("youtube-summary.html", "📺 YouTube要約"),
]
_CORE_HREFS = {h for h, _ in NAV_BUTTONS}
DEFAULT_CURRENT = "guides.html"
SELF_CURRENT = {"guide-investment-books.html": "guide-investment-books.html"}
SECTION_DEFAULT = "📚 解説記事"
SECTION_BY_PREFIX = [
    ("guide-company-", "🔬 数字で見る、話題の企業"),
    ("guide-new-books", "📖 投資本 新刊ウォッチ"),
    ("guide-investment-books", "📖 投資本"),
]
# 生成スクリプトを持たない静的ページ（① だけかける。ヘッダーとナビは各ページのもの）
STATIC_PAGES = ["guides.html", "about.html", "contact.html", "privacy.html", "holdings.html"]
THEME_BTN_STYLE = ("position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;"
                   "border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;"
                   "box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;"
                   "justify-content:center")

# ── ① 枠の CSS ───────────────────────────────────────────────
_BTN_2ROW = ("box-sizing:border-box;flex:0 0 calc((100% - 50px)/6);min-width:0;padding:11px 8px;"
             "font-size:.9rem;white-space:nowrap")
# トップ（generate_market_news）もこれを使う。スマホの2列は各ページの既存 @media のまま
NAV_2ROW_CSS = ("@media(min-width:900px){.nav-bar{display:flex;flex-wrap:wrap;justify-content:center;"
                "max-width:1140px;gap:10px}.nav-bar .nav-btn{" + _BTN_2ROW + "}}")
# ③ で置き換えたナビ（class に mwf-nav）は、ページ側の CSS が標準と違っても同じ見た目になるよう
# 標準の .nav-bar / .nav-btn をここで持つ（独自ページの `nav a{...}` 等より強い指定にしてある）
_N = "nav.nav-bar.mwf-nav"
_B = _N + " a.nav-btn"
MWF_NAV_CSS = (
    _N + "{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 28px;"
    "padding:0;background:none;border:0;box-shadow:none;position:static;box-sizing:border-box}"
    "body>" + _N + "{margin-top:24px;padding:0 16px}"
    + _B + "{box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;gap:8px;"
    "padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;"
    "font-size:.95rem;font-weight:600;line-height:1.4;margin:0;transition:all .2s;min-width:170px}"
    + _B + ":hover{border-color:#0969da;color:#0969da}"
    + _B + ".current{background:#1E3A6E;border-color:#1E3A6E;color:#fff}"
    "@media(max-width:700px){" + _N + "{display:grid;grid-template-columns:1fr 1fr;gap:8px}"
    + _B + "{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}"
    "@media(min-width:900px){" + _N + "{max-width:1140px}" + _B + "{" + _BTN_2ROW + "}}"
    "body.dark " + _B + "{background:#161b22;border-color:#30363d;color:#8b949e}"
    "body.dark " + _B + ":hover{border-color:#58a6ff;color:#58a6ff}"
    "body.dark " + _B + ".current{background:#2C4F8F;border-color:#58a6ff;color:#fff}"
)
# ② で置き換えたヘッダー（data-mw-frame 付き）も同じ考え方で標準の見た目を持たせる
_H = "header[data-mw-frame]"
MWF_HEADER_CSS = (
    _H + "{box-sizing:border-box;display:block;background:linear-gradient(135deg,#f6f8fa,#fff);"
    "border-bottom:1px solid #d0d7de;padding:24px 32px;margin:0;text-align:left;position:static;box-shadow:none;color:#1f2328}"
    + _H + " .header-inner{display:block;max-width:1200px;margin:0 auto;padding:0}"
    + _H + " .header-title{font-size:1.6rem;font-weight:700;line-height:1.3;max-width:none;margin:0;padding:0;"
    "background:linear-gradient(90deg,#1E3A6E,#2C4F8F);-webkit-background-clip:text;"
    "-webkit-text-fill-color:transparent;background-clip:text}"
    + _H + " .header-meta{font-size:.85rem;color:#57606a;margin:4px 0 0}"
    "@media(max-width:700px){" + _H + "{padding:18px 20px}}"
    "body.dark " + _H + "{background:linear-gradient(135deg,#161b22,#0d1117);border-bottom-color:#30363d}"
    "body.dark " + _H + " .header-meta{color:#8b949e}"
)
# 広告枠の上下（inject_ads の .mw-ad は 32px。トップの .ad-gap と同じ 40px に）
AD_GAP_CSS = "div.mw-ad{margin-top:40px;margin-bottom:40px}"
# 2段目（ロゴの点と同じ金色の系統。明るい画面は白地で読める濃さ・暗い画面はロゴの点の色そのもの）
SUBBRAND_CSS = (".mw-subbrand{font-size:1.02rem;font-weight:700;letter-spacing:.05em;line-height:1.4;"
                "margin:1px 0 0 35px;color:#9A6700;-webkit-text-fill-color:currentColor;background:none}"
                "body.dark .mw-subbrand{color:#E8A317}"
                "@media(max-width:700px){.mw-subbrand{font-size:.95rem}}")
# 狭い画面でロゴの文字が右上の固定ボタン（🔍 site-search.js＝右から 62〜108px・🌙）に重ならない大きさに縮める。
# 2026-10-23 実測（幅360px）：文字の右端 263〜275px／🔍の左端 254〜258px。文字の幅≒7.9px×文字の大きさ・
# 左の余白とロゴの絵で 61px → 右端を（画面幅−116px）に収める式。400px より広い画面では重ならないので触らない
BRAND_FIT_CSS = ("@media(max-width:400px){header div:has(+ .mw-subbrand)"
                 "{font-size:max(1.1rem,min(1.6rem,calc((100vw - 180px) / 7.9)))!important}}")

FRAME_CSS = NAV_2ROW_CSS + MWF_NAV_CSS + MWF_HEADER_CSS + AD_GAP_CSS + SUBBRAND_CSS + BRAND_FIT_CSS
FRAME_STYLE_TAG = "<style data-mw-frame>" + FRAME_CSS + "</style>"

# ── 新しい枠（段階2・FRAME_V2=1 のときだけ記事にかける）──────────────
# ロゴ（トップの見出しと同じ絵。色は下の --brand・--bg で決まる）
LOGO_V2_SVG = ('<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="var(--brand)"/>'
               '<path d="M6.5 22.5l6-6.5 4.5 3.5 8.5-9.5" fill="none" stroke="var(--bg)" stroke-width="2.6" '
               'stroke-linecap="round" stroke-linejoin="round"/><circle cx="25.5" cy="10" r="2.3" fill="var(--bg)"/></svg>')
# ナビ（上の6つ）と「もっと見る」の小さな一覧。絵文字は付けない。トップ（HOME_V2_NAV／HOME_V2_MORE）も記事もこの並び
# 🔁 2026-12-22 オーナー「カテゴリーのタイトルが分かりづらければ変えて」＝名前から中身が分かるように。各ページの h1 も同じ言葉に
#   そろえる（tests/test_page_names.py）。変えたのは表示だけで、ファイル名・data-category・id は前のまま
NAV_V2 = [
    ("index.html", "ホーム"),
    ("guide-how-we-research.html", "はじめての方へ"),
    ("guides.html", "記事一覧"),
    ("track-record.html", "検証の結果"),
    ("market-health.html", "市場の温度"),
    ("calendar.html", "経済カレンダー"),
]
NAV_V2_MORE = [
    ("political-feed.html", "要人の発言"),
    ("hot-assets.html", "値上がり・値下がり"),
    ("charts.html", "150年チャート"),
    ("holdings.html", "大株主の届け出"),
    ("guide-investment-books.html", "投資本"),
    ("youtube-summary.html", "YouTube要約"),
    ("research-list.html", "いま検証中の一覧"),
    # 計算ツール6本の並びは記事一覧の「計算ツール」欄が単一の真実（check_tools_strip が見張る）＝そこへ案内する
    ("guides.html#cat-tools", "計算・診断ツール"),
]
# 色はトップの HOME_V2_CSS（:root と body.dark）と同じ値。記事の CSS と混ざらないよう枠の要素の中だけで定義する
# （tests/test_site_frame_v2.py がトップの値と突き合わせる）
V2_LIGHT = (("bg", "#ffffff"), ("surface", "#f5f8fc"), ("line", "#dbe3ee"), ("ink", "#1b2433"),
            ("muted", "#526075"), ("brand", "#1766d6"), ("chip", "#edf2f9"), ("t-blue", "#eaf3ff"))
V2_DARK = (("bg", "#0e141c"), ("surface", "#151d28"), ("line", "#283444"), ("ink", "#e7edf5"),
           ("muted", "#a1adbd"), ("brand", "#5b9dff"), ("chip", "#1b2533"), ("t-blue", "#13233a"))


def _vars(pairs):
    return ";".join(f"--{k}:{v}" for k, v in pairs)


def _imp(decls):
    """宣言を全部 !important にする。記事ごとに CSS が違う（AI が書いた header{…}・nav a{…}・li{…}・
    details{…}・dark 用の !important 入りの予備など）ので、新しい枠の見た目は記事側に負けないようにする。"""
    return ";".join(d + "!important" for d in decls.split(";") if d)


_HV = "header[data-mw-frame][data-v2]"
_NV = "nav.nav-bar.mwf-nav.mwf-v2"
_AV = _NV + " a.nav-btn"
_SV = _NV + " .mwf-more>summary"
_LIV = _NV + " .mwf-more li"
_FONT_V2 = "'Noto Sans JP','Hiragino Sans','Yu Gothic',system-ui,sans-serif"
FRAME_V2_CSS = (
    f"{_HV},{_NV}{{{_vars(V2_LIGHT)}}}"
    f"body.dark {_HV},body.dark {_NV}{{{_vars(V2_DARK)}}}"
    # ヘッダー＝ロゴとサイト名の1行。右上に固定で浮く 🔍（右から 62〜108px）と 🌙 の分だけ右を空け、
    # 行の高さの真ん中をボタンの真ん中（上から 37px・スマホ 34px）に合わせる
    + _HV + "{" + _imp("box-sizing:border-box;display:block;position:static;margin:0;padding:8px 16px 0;"
                       "background:var(--bg);border:0;box-shadow:none;color:var(--ink);text-align:left;"
                       f"font:400 16px/1.5 {_FONT_V2}") + "}"
    # 中身の幅 1048px＝トップの .wrap（max-width:1080px・左右 16px）の中身と同じ＝ロゴの左端がトップとそろう
    + _HV + " .mwf-hd-in{" + _imp("box-sizing:border-box;display:flex;align-items:center;max-width:1048px;min-height:58px;"
                                  "margin:0 auto;padding:0 112px 0 0") + "}"
    + _HV + " a.mwf-logo{" + _imp("display:inline-flex;align-items:center;gap:10px;color:var(--ink);"
                                  "-webkit-text-fill-color:currentColor;background:none;font-size:19px;font-weight:700;"
                                  "letter-spacing:.02em;line-height:1.3;text-decoration:none") + "}"
    + _HV + " a.mwf-logo svg{" + _imp("display:block;flex:none;width:30px;height:30px;max-width:none;margin:0") + "}"
    # ナビ＝横1列（入りきらない幅では横にスクロール）＋右端に「もっと見る」
    + _NV + "{" + _imp("box-sizing:border-box;display:block;position:relative;z-index:50;width:auto;max-width:none;"
                       "margin:0;padding:0 16px 8px;background:var(--bg);border:0;border-bottom:1px solid var(--line);"
                       f"border-radius:0;box-shadow:none;font:400 16px/1.5 {_FONT_V2}") + "}"
    + _NV + " .mwf-in{" + _imp("box-sizing:border-box;display:flex;align-items:flex-start;gap:4px;max-width:1048px;margin:0 auto;padding:0") + "}"
    + _NV + " .mwf-row{" + _imp("display:flex;flex-wrap:nowrap;gap:4px;flex:1 1 auto;min-width:0;margin:0 0 0 -4px;"
                                "padding:0;overflow-x:auto;scrollbar-width:none") + "}"
    + _NV + " .mwf-row::-webkit-scrollbar{display:none}"
    + _AV + "," + _SV + "{" + _imp("box-sizing:border-box;display:block;flex:none;width:auto;min-width:0;height:auto;"
                                   "margin:0;padding:6px 12px;border:0;border-radius:8px;background:none;box-shadow:none;"
                                   "transform:none;transition:none;color:var(--ink);font-size:14.5px;font-weight:500;"
                                   "line-height:1.75;white-space:nowrap;text-align:left;text-decoration:none") + "}"
    + _AV + ":hover," + _SV + ":hover{" + _imp("background:var(--surface);color:var(--ink);text-decoration:none") + "}"
    + _AV + ".current{" + _imp("background:var(--t-blue);color:var(--brand);font-weight:700") + "}"
    + _NV + " .mwf-more{" + _imp("position:relative;flex:none;margin:0;padding:0;border:0;background:none") + "}"
    + _SV + "{" + _imp("list-style:none;cursor:pointer;color:var(--muted)") + "}"
    + _SV + "::-webkit-details-marker{display:none}"
    + _SV + "::before," + _SV + "::after{" + _imp("content:none;display:none") + "}"
    + _NV + " .mwf-more[open]>summary{" + _imp("background:var(--chip);color:var(--ink)") + "}"
    + _NV + " .mwf-more ul{" + _imp("position:absolute;right:0;top:calc(100% + 6px);z-index:60;min-width:200px;"
                                    "margin:0;padding:6px;list-style:none;background:var(--bg);border:1px solid var(--line);"
                                    "border-radius:12px;box-shadow:0 8px 24px rgba(15,30,60,.16)") + "}"
    + _LIV + "{" + _imp("display:block;margin:0;padding:0;border:0;background:none;list-style:none;font-size:inherit") + "}"
    + _LIV + "::before," + _LIV + "::after{" + _imp("content:none;display:none") + "}"
    + _LIV + " a.nav-btn{" + _imp("padding:8px 12px") + "}"
    + "@media(max-width:640px){" + _AV + "," + _SV + "{" + _imp("padding:9px 12px") + "}}"
    + "@media(max-width:600px){" + _HV + "{" + _imp("padding-top:5px") + "}}"
)
# 「もっと見る」の中に今のページがあるとき（投資本のページ）は、閉じていても札の色でわかるようにする。
# :has() を知らないブラウザでは規則ごと読み飛ばされるので、上とは別の規則にしてある
FRAME_V2_CSS += _NV + " .mwf-more:has(a.current)>summary{" + _imp("color:var(--brand);font-weight:700") + "}"
# 上部の免責（位置で見て最初の h1 より前にあるもの）を小さく落ち着いた見た目に。数と文面は変えない・隠さない。
# 2026-11-05 実測（記事667本）: h1 より前の免責は全部「h1 の兄弟」か「h1 を含む要素の兄弟」で、
# h1 より後ろ（本文末・フッター）の免責にはこの条件に当たるものが無い＝下の :has(~ h1,~ * h1) で過不足なく選べる。
# ⚠️ 選び方に「kinsho-v1」の文字を書かない（免責の有無・数を文字で数える検査が CSS の分まで数えてしまう）
_DTV = ":is([data-disclaimer],.disclaimer-banner):has(~ h1,~ * h1)"
_L2, _D2 = dict(V2_LIGHT), dict(V2_DARK)
FRAME_V2_DISCLAIMER_CSS = (
    _DTV + "{" + _imp(f"box-sizing:border-box;margin:0 0 16px;padding:8px 12px;border:1px solid {_L2['line']};"
                      f"border-radius:8px;background:{_L2['surface']};box-shadow:none;color:{_L2['muted']};"
                      "font-size:.85rem;font-weight:400;line-height:1.65;text-align:left") + "}"  # 2026-11-05 コンプラ点検＝公開日の行と同じ大きさ（ページで一番小さい字にしない）
    + _DTV + " :is(p,span,strong,b,em,small){" + _imp("font-size:inherit;color:inherit") + "}"
    + _DTV + " p{" + _imp("margin:0") + "}" + _DTV + " p+p{" + _imp("margin-top:.35em") + "}"
    + _DTV + " :is(strong,b){" + _imp("font-weight:700") + "}"  # 「投資の判断はご自身の責任で」の太字を残す
    + "body.dark " + _DTV + "{" + _imp(f"background:{_D2['surface']};border-color:{_D2['line']};color:{_D2['muted']}") + "}"
)
# ナビの中に置く小さな動き（ナビと一緒に消える）:
#  ・スマホの幅で今のページの項目（記事なら3つ目の「解説記事」）が右に切れるときは、見える所まで横に送る
#  ・「もっと見る」を外側のクリックと Esc で閉じる（トップの HOME_V2_JS と同じ動き）
NAV_V2_JS = ("<script>(function(){var n=document.currentScript&&document.currentScript.parentNode;if(!n)return;"
             "var d=n.querySelector('.mwf-more'),r=n.querySelector('.mwf-row'),c=r&&r.querySelector('a.current');"
             "function f(){if(!c)return;var a=r.getBoundingClientRect(),b=c.getBoundingClientRect();"
             "if(b.right>a.right)r.scrollLeft+=b.right-a.right+8}f();window.addEventListener('load',f);if(!d)return;"
             "document.addEventListener('click',function(e){if(d.open&&!d.contains(e.target))d.open=false});"
             "document.addEventListener('keydown',function(e){if(e.key==='Escape'&&d.open)d.open=false})})();</script>")

# ── 🆕 2026-11-15 段階3＝トップ以外のページもトップの見た目に（オーナー依頼「すべてのホームページのデザインを
#    トップページのデザインに合わせてください」）──────────────────────────────
#  ① 記事以外のページ（V2_PAGES＝生成ページ10本と静的ページ5本）に、記事と同じ新しいヘッダー（ロゴとサイト名の1行）と
#     横1列のナビ（6項目＋「もっと見る」）をかける。前のヘッダーにあったサイトの説明と2段目（AI投資×行動経済学）は
#     トップと同じく出さない
#  ② 前のヘッダーにあった「ページ名＋最終更新」は、ページに見出し（h1）が無ければ（カレンダー・チャート等の6本）、
#     ナビの下の青い帯（トップの最初の画面と同じ色）に h1 として移す。h1 があるページは帯を作らない
#  ③ 共通の見た目（SKIN_V2_CSS）＝文字・地の色・中身の幅（トップと同じ 1048px）・見出しとリンクの色・パンくず・
#     フッター・ページの表紙の箱（.page-header・.doc-card・記事の .article）をトップの値に。**要素だけを選ぶ**ので
#     クラスで色を決めているページごとの部品（表・グラフ・カード・ボタン）には勝たない＝中身の作りは変えない
#  記事（guide-*）は記事の新しい枠（FRAME_V2）がオンのとき、標準のひな形（h1 が #1E3A6E の形＝約660本）だけに
#  ③ をかける。独自の色の仕組み（--c-bg 等）を持つ記事は触らない（暗い表示で文字が沈むのを避ける）
#  スイッチ＝PAGES_V2_ON（ここ1行。環境変数 PAGES_V2=0/1 で上書き）。オフにすると生成ページは次の生成で、
#  静的ページは次の apply_site_frame --all で前の形に戻る。生成スクリプトは書き出す直前に finish_page を通す
PAGES_V2_ON = True


def pages_v2_enabled():
    """トップ以外のページの新しい見た目のスイッチ。環境変数 PAGES_V2 が "0"/"1" ならそれ、無ければ PAGES_V2_ON。"""
    v = os.environ.get("PAGES_V2", "").strip()
    if v in ("0", "1"):
        return v == "1"
    return PAGES_V2_ON


# 新しい見た目にするページと、ナビで「今いるページ」にする項目（None＝どれも光らせない）
V2_PAGES = {
    "calendar.html": "calendar.html",
    "preview.html": "calendar.html",          # 経済指標プレビュー＝経済カレンダーの仲間
    "market-health.html": "market-health.html",
    "vix.html": "market-health.html",         # VIX＝市場データの仲間（ナビには無いページ）
    "charts.html": "charts.html",
    "hot-assets.html": "hot-assets.html",
    "track-record.html": "track-record.html",
    "research-list.html": "research-list.html",
    "youtube-summary.html": "youtube-summary.html",
    "political-feed.html": "political-feed.html",
    "guides.html": "guides.html",
    "holdings.html": "holdings.html",
    "about.html": None,
    "contact.html": None,
    "privacy.html": None,
}
# 前の形に戻すとき（スイッチをオフ）の静的ページのページ名の行とナビの「今いるページ」。生成ページは生成スクリプトが作り直す
V1_STATIC_SECTION = {"guides.html": "📚 解説記事"}
V1_STATIC_CURRENT = {"guides.html": "guides.html", "holdings.html": "holdings.html"}

# 色はトップの HOME_V2_CSS と同じ値（tests が突き合わせる）。記事やページが自分の --bg 等を持っていることがあるので、
# 変数を足さずに値をそのまま書く
# 青い帯（トップの最初の画面と同じ値＝HOME_V2_CSS の --band・--band-sub・--sun・--sun-bg）
_BAND = {"band": "#1766d6", "band-sub": "#e3eeff", "sun-bg": "#ffc83d"}
_BAND_D = {"band": "#143c7c", "band-sub": "#d3e2fb", "sun-bg": "#3d300d"}
_SK = dict(V2_LIGHT, link="#1263cc", faint="#7b879a", teal="#0b8f82")
_SKD = dict(V2_DARK, link="#7fb2ff", faint="#7f8b9b", teal="#3cc7b8")
_SK_T_AMBER, _SKD_T_AMBER = "#fff3dc", "#2e2410"   # トップの --t-amber（まとめの箱の地）
_SK_T_TEAL = "#e4f6f2"   # トップの --t-teal（メルマガの箱の地）
_FONT_LINK = ('<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" '
              'rel="stylesheet" data-mw-font>')


_FONT_V2_STACK = "'Noto Sans JP','Hiragino Sans','Yu Gothic',system-ui,sans-serif"
# ③ 共通の見た目。要素の選び方だけ（h1・main 等）か、表紙の箱のクラス1つ＝ページ側の同じ強さの指定より後ろに置くので勝ち、
#    クラスで決めている部品の色には負ける。暗い表示の地・見出し・リンク・フッターの色はページ側の body.dark の指定に任せる
#    （ページ側の方が強い＝前と同じ）。ここで暗い色を持つのは表紙の箱と帯だけ
SKIN_V2_CSS = (
    f"body{{font-family:{_FONT_V2_STACK};background:{_SK['bg']};color:{_SK['ink']}}}"
    "main{box-sizing:border-box;max-width:1080px;padding-left:16px;padding-right:16px}"
    f"h1,h2{{color:{_SK['ink']}}}h2{{border-bottom-color:{_SK['line']}}}"
    f"a{{color:{_SK['link']}}}"
    f".breadcrumb{{color:{_SK['muted']}}}.breadcrumb a{{color:{_SK['link']}}}"
    f".article,.doc-card{{background:{_SK['bg']};border-color:{_SK['line']};border-radius:14px}}"
    # 表紙の箱＝トップの最初の画面と同じ青い帯（🔁 2026-12-22 水色と飾りの線から）。ページの <style> より後ろに置かれる
    # page_palette にも負けないよう html body を付ける
    f"html body .page-header.page-header{{background:{_BAND['band']};border-color:transparent;border-radius:14px;color:{_BAND['band-sub']}}}"
    f"html body .page-header.page-header h1{{color:#fff;font-size:clamp(25px,3.6vw,36px);line-height:1.35}}"
    f"html body .page-header.page-header p,html body .page-header.page-header div,html body .page-header.page-header span{{color:{_BAND['band-sub']};border-color:transparent}}"
    "html body .page-header.page-header strong,html body .page-header.page-header b,html body .page-header.page-header a{color:#fff}html body .page-header.page-header a{text-decoration:underline}"
    # 記事の最初のまとめの箱（結論3行・30秒でわかる）＝黄色の「答え」の箱。2つ目より後の箱は前のまま
    f".article :is(.info-box,.summary-box,.s-summary):not(:is(.info-box,.summary-box,.s-summary) ~ *){{background:{_SK_T_AMBER};border-color:{_BAND['sun-bg']};color:{_SK['ink']}}}"
    f"footer{{background:{_SK['bg']};border-top:1px solid {_SK['line']};color:{_SK['muted']};text-align:left;"
    "font-size:13.5px;line-height:1.75;margin-top:40px;padding:24px max(16px,calc(50% - 524px)) 40px}"
    f"footer a{{color:{_SK['muted']};text-decoration:none}}footer a:hover{{text-decoration:underline}}"
    # メルマガの登録の箱（safe_write 等が入れる部品）をトップと同じ薄い緑の地・青いボタンに。部品の <style> は本文の中＝
    # こちらより後ろにあるので、html body を付けて1段強くする。暗い表示は部品の body.dark の指定（もっと強い）のまま
    f"html body .mw-newsletter .ml-form-embedWrapper{{background:{_SK_T_TEAL};border:0;border-radius:14px}}"
    f"html body .mw-newsletter .mw-nl-badge{{color:{_SK['teal']};background:{_SK['bg']};border-color:transparent}}"
    f"html body .mw-newsletter .ml-form-embedContent h4{{color:{_SK['ink']}}}"
    f"html body .mw-newsletter .ml-form-embedContent p{{color:{_SK['muted']}}}"
    f"html body .mw-newsletter .ml-form-fieldRow input{{border-color:{_SK['line']};border-radius:10px}}"
    f"html body .mw-newsletter .ml-form-embedSubmit button{{background:{_SK['brand']};border-radius:10px}}"
)
# 暗い表示を持つページ（記事・解説記事の一覧・シグナル研究など）だけに足す：題名と表紙の箱をトップの暗い色に
SKIN_V2_DARK_CSS = (
    # h1 は記事の多くが暗い表示の色を持たず、紺のまま暗い地に沈んでいた（2026-11-15 実測）＝トップの暗い表示の文字色に
    f"body.dark h1{{color:{_SKD['ink']}}}"
    f"body.dark .article,body.dark .doc-card{{background:{_SKD['surface']};border-color:{_SKD['line']}}}"
    # ページ側の body.dark .page-header .page-tagline などの指定にも負けないよう、暗い表示の字も同じ強さで置く
    f"html body.dark .page-header.page-header h1,html body.dark .page-header.page-header a,html body.dark .page-header.page-header strong{{color:#fff}}"
    f"html body.dark .page-header.page-header p,html body.dark .page-header.page-header div{{color:{_BAND_D['band-sub']};border-color:transparent}}"
    f"html body.dark .page-header.page-header{{background:{_BAND_D['band']};border-color:transparent;color:{_BAND_D['band-sub']}}}"
    f"body.dark .article :is(.info-box,.summary-box,.s-summary):not(:is(.info-box,.summary-box,.s-summary) ~ *){{background:{_SKD_T_AMBER};border-color:{_BAND_D['sun-bg']};color:{_SKD['ink']}}}"
)
# ② ページ名の帯（トップの最初の画面と同じ青）。中身の左端はヘッダーのロゴとそろえる
_PT = "div.mwf-ptitle[data-v2]"
PAGE_TITLE_V2_CSS = (
    _PT + "{" + _imp(f"box-sizing:border-box;display:block;margin:0;padding:0 16px;background:{_BAND['band']};border:0") + "}"
    + _PT + " .mwf-pt-in{" + _imp("box-sizing:border-box;max-width:1048px;margin:0 auto;padding:34px 0 32px") + "}"
    + _PT + " h1{" + _imp("margin:0;padding:0;border:0;background:none;color:#fff;-webkit-text-fill-color:currentColor;"
                          f"font:700 clamp(27px,4vw,40px)/1.35 {_FONT_V2_STACK};letter-spacing:.01em;text-align:left") + "}"
    + _PT + " .mwf-pt-lead{" + _imp("margin:10px 0 0;padding:0;max-width:44em;color:#fff;font-size:16px;line-height:1.75") + "}"
    + _PT + " .mwf-pt-meta{" + _imp(f"margin:10px 0 0;padding:0;color:{_BAND['band-sub']};font-size:14px;line-height:1.6") + "}"
    + "@media(max-width:640px){" + _PT + " .mwf-pt-in{" + _imp("padding:24px 0 22px") + "}}"
)
PAGE_TITLE_V2_DARK_CSS = (
    "body.dark " + _PT + "{" + _imp(f"background:{_BAND_D['band']}") + "}"
    + "body.dark " + _PT + " .mwf-pt-meta{" + _imp(f"color:{_BAND_D['band-sub']}") + "}"
)
# 記事の終わりの案内（トップの青い帯と同じ色）。枠の一部＝フッターの直前に1つだけ置く
_NX = "aside.mwf-next[data-v2]"
NEXT_V2_CSS = (
    _NX + "{" + _imp(f"box-sizing:border-box;display:block;margin:40px 0 0;padding:28px 16px;background:{_BAND['band']};color:#fff;"
                     f"font:400 16px/1.7 {_FONT_V2_STACK};text-align:left") + "}"
    + _NX + " .mwf-nx-in{" + _imp("display:flex;flex-wrap:wrap;align-items:center;gap:14px 28px;max-width:1048px;margin:0 auto") + "}"
    + _NX + " p{" + _imp("flex:1 1 300px;margin:0;color:#fff;font-size:18px;font-weight:700;line-height:1.6") + "}"
    + _NX + " a{" + _imp("display:inline-flex;align-items:center;min-height:44px;color:#fff;font-weight:700;text-decoration:underline;"
                         "text-underline-offset:4px") + "}"
    + _NX + " a.mwf-nx-main{" + _imp("padding:0 22px;border-radius:999px;background:#ffc83d;color:#14233f;text-decoration:none") + "}"
    + _NX + "+footer{" + _imp("margin-top:0") + "}"
    + "body.dark " + _NX + "{" + _imp(f"background:{_BAND_D['band']}") + "}"
)
NEXT_V2 = ('<aside class="mwf-next" data-v2 aria-label="次に見るページ"><div class="mwf-nx-in"><p>今日の市場も、5分で見ておきませんか。</p>'
           '<a class="mwf-nx-main" href="index.html">今日の5分を見る</a><a href="guides.html">ほかの記事を探す</a></div></aside>')
FRAME_V2_STYLE_TAG = "<style data-mw-frame-v2>" + FRAME_V2_CSS + FRAME_V2_DISCLAIMER_CSS + NEXT_V2_CSS + "</style>"
# 暗い表示を持たないページ（カレンダー・市場健康度など。🌙 を押しても中身は明るいまま＝前から）では、
# ヘッダーとナビも明るいままにする（暗いのは枠だけ、にならないように）。FRAME_V2_CSS の暗い色の指定と同じ強さで後ろに置く
LIGHT_LOCK_CSS = f"body.dark {_HV},body.dark {_NV}{{{_vars(V2_LIGHT)}}}"
SKIN_V2_STYLE_TAG = ("<style data-mw-skin-v2>" + SKIN_V2_CSS + SKIN_V2_DARK_CSS + PAGE_TITLE_V2_CSS
                     + PAGE_TITLE_V2_DARK_CSS + "</style>")
SKIN_V2_LIGHT_STYLE_TAG = "<style data-mw-skin-v2>" + SKIN_V2_CSS + PAGE_TITLE_V2_CSS + LIGHT_LOCK_CSS + "</style>"
# 暗い表示を持つページの見分け方＝ページ自身の <style>（data-mw-* の付いた枠・部品の <style> は除く）に、広告・メルマガ・
# 検索・上に戻る・🌙 以外の body.dark の指定が10以上ある（2026-11-15 実測: 持つページは17〜40・持たないページは0〜5）
_OWN_DARK_MIN = 10
_WIDGET_SEL_RE = re.compile(r"mw-ad|mw-newsletter|back-to-top|ss-|theme-toggle")


def has_own_dark(text):
    n = 0
    for m in re.finditer(r"<style([^>]*)>(.*?)</style>", text, re.S):
        if "data-mw" in m.group(1):
            continue
        n += sum(1 for sel in re.findall(r"(body\.dark[^{,]*)[{,]", m.group(2)) if not _WIDGET_SEL_RE.search(sel))
    return n >= _OWN_DARK_MIN


def skin_tag_for(text, palette=False):
    """そのページに置く共通の見た目の <style>（暗い表示を持つページは暗い色つき・持たないページは明るいまま）。
    🆕 2026-11-21 palette=True（page_palette が暗い表示を足すページ）なら暗い色つき"""
    return SKIN_V2_STYLE_TAG if (palette or has_own_dark(text)) else SKIN_V2_LIGHT_STYLE_TAG


def palette_for(text, name, want):
    """🆕 2026-11-21 page_palette をかけるか＝記事以外のページ（V2_PAGES）で新しい形がオン・スイッチがオン・
    自分の暗い表示を持たない（暗い表示を持つページは今のまま）"""
    return bool(want and name in V2_PAGES and page_palette.enabled() and not has_own_dark(text))


# 記事の標準のひな形（h1 の色が前のブランドの紺）。これに当たる記事だけ ③ をかける
_SKIN_STD_RE = re.compile(r"(?:^|[\s{};>])h1\{font-size:[\d.]+rem;color:#1E3A6E")
_PTITLE_RE = re.compile(r'\n?<div class="mwf-ptitle" data-v2>.*?</div>\n</div>', re.S)
# 前のヘッダーのページ名の行（brand_header・各生成スクリプトの SEC_OPEN の形）: 区切り線の div の中の1つ目がページ名、
# 2つ目（あれば）が最終更新
_SEC_IN_HEADER_RE = re.compile(
    r'border-top:1px solid rgba\(128,128,128,\.22\)"><div[^>]*>(?P<title>.*?)</div>'
    r'(?:<div class="header-meta"[^>]*>(?P<meta>.*?)</div>)?', re.S)

_NEXT_RE = re.compile(r'<aside class="mwf-next" data-v2.*?</aside>\n?', re.S)
_STYLE_RE = re.compile(r"<style data-mw-frame>.*?</style>", re.S)
_STYLE_V2_RE = re.compile(r"<style data-mw-frame-v2>.*?</style>", re.S)
_SKIN_V2_RE = re.compile(r"<style data-mw-skin-v2>.*?</style>", re.S)
_HEADER_RE = re.compile(r"<header(?=[\s>])[^>]*>.*?</header>", re.S)
_NAV_RE = re.compile(r"(?P<indent>[ \t]*)<nav(?=[\s>])[^>]*>.*?</nav>", re.S)
_BODY_RE = re.compile(r"<body[^>]*>")
_SITE_HEADER_MARKS = (SITE_NAME, "MarketWatch", 'rx="21" fill="#1E3A6E"', "header-title", "header-meta")
_BUTTON_RE = re.compile(r"<button\b[^>]*theme-toggle[^>]*>.*?</button>|<button\b[^>]*>.*?</button>", re.S)


def section_for(name):
    for prefix, label in SECTION_BY_PREFIX:
        if name.startswith(prefix):
            return label
    return SECTION_DEFAULT


def build_header(section):
    """前の形のサイトヘッダー。section が空なら区分名の行を出さない（運営者情報などの静的ページの形）。"""
    sec = f"    {SEC_OPEN}{section}</div></div>\n" if section else ""
    return ("<header data-mw-frame>\n"
            '  <div class="header-inner">\n'
            f'    <div class="header-title">{LOGO_SVG} {SITE_NAME}</div>{SUBBRAND_HTML}\n'
            f'    <div class="header-meta">{TAGLINE}</div>\n'
            f"{sec}"
            "  </div>\n"
            "</header>")


def build_nav(indent, current=DEFAULT_CURRENT, cls="nav-bar mwf-nav"):
    lines = [f'{indent}<nav class="{cls}">']
    for href, label in NAV_BUTTONS:
        c = "nav-btn current" if href == current else "nav-btn"
        lines.append(f'{indent}  <a class="{c}" href="{href}">{label}</a>')
    lines.append(f"{indent}</nav>")
    return "\n".join(lines)


def frame_v2_enabled():
    """新しい枠のスイッチ。環境変数 FRAME_V2=1 のときだけ（トップの HOME_V2 と同じ決め方）。"""
    return os.environ.get("FRAME_V2", "").strip() == "1"


def build_header_v2():
    return ("<header data-mw-frame data-v2>\n"
            '  <div class="mwf-hd-in">\n'
            f'    <a class="mwf-logo" href="index.html">{LOGO_V2_SVG}{SITE_NAME}</a>\n'
            "  </div>\n"
            "</header>")


def build_nav_v2(current=DEFAULT_CURRENT):
    """横1列のナビ（6項目）と「もっと見る」。リンクの class は nav-btn のまま
    （check_site_consistency の NAV_LINKS の検査と、ほかの道具の見つけ方がそのまま使える）。"""
    def link(href, label):
        if href == current:
            return f'<a class="nav-btn current" href="{href}" aria-current="page">{label}</a>'
        return f'<a class="nav-btn" href="{href}">{label}</a>'
    row = "\n".join(f"      {link(h, t)}" for h, t in NAV_V2)
    more = "\n".join(f"        <li>{link(h, t)}</li>" for h, t in NAV_V2_MORE)
    return ('<nav class="nav-bar mwf-nav mwf-v2" aria-label="メイン">\n'
            '  <div class="mwf-in">\n'
            '    <div class="mwf-row">\n'
            f"{row}\n"
            "    </div>\n"
            '    <details class="mwf-more"><summary>もっと見る ▾</summary>\n'
            "      <ul>\n"
            f"{more}\n"
            "      </ul>\n"
            "    </details>\n"
            "  </div>\n"
            f"  {NAV_V2_JS}\n"
            "</nav>")


def is_std_header(block):
    return (LOGO_SVG in block and TAGLINE in block and SEC_OPEN in block and SUBBRAND_HTML in block
            and 'class="header-title"' in block and "<button" not in block and "<nav" not in block)


def rename_site(text):
    """旧サイト名を新しい名前へ。冪等。ドメインやメルマガの目印などは変えない（SITE_NAME の注記）。"""
    for old, new in _RENAME_PAIRS:
        text = text.replace(old, new)
    return _RENAME_RE.sub(SITE_NAME, text)


def apply_subbrand(text):
    """ロゴの行の直後に2段目（SUBBRAND_HTML）を1つだけ置く。冪等。手書きヘッダーの静的ページ用。"""
    return _SUBBRAND_RE.sub(lambda m: m.group(0) + SUBBRAND_HTML, text)


def _core_links(block):
    hrefs = re.findall(r'href="(?:\.\./|/)?([^"#?]+)"', block)
    return {h for h in hrefs if h in _CORE_HREFS}


def apply_style(text):
    """① 枠の <style> を </head> 直前に1つだけ置く（中身が古ければ差し替え）。"""
    m = _STYLE_RE.search(text)
    if m:
        return text if m.group(0) == FRAME_STYLE_TAG else text[:m.start()] + FRAME_STYLE_TAG + text[m.end():]
    # </head> の無い記事がある（signal-lab #029 は </head> も <body> も無い）。その時は本文の手前に置く
    for mark in ("</head>", "<body", "<header", "<main"):
        i = text.find(mark)
        if i >= 0:
            return text[:i] + FRAME_STYLE_TAG + "\n" + text[i:]
    return text


def apply_style_v2(text, v2, skin=""):
    """新しい枠の <style>（skin＝共通の見た目の <style>。空なら置かない）を、オンなら ① の <style> の直後に1つずつ置き、
    オフなら取り除く。オフで新しい枠の <style> が無いページは何も変わらない。"""
    want = (FRAME_V2_STYLE_TAG + (skin or "")) if v2 else ""
    m = _STYLE_RE.search(text)
    if (v2 and m and text[m.end():m.end() + len(want)] == want and len(_STYLE_V2_RE.findall(text)) == 1
            and len(_SKIN_V2_RE.findall(text)) == (1 if skin else 0)):
        return text
    out = _SKIN_V2_RE.sub("", _STYLE_V2_RE.sub("", text))
    if v2:
        m = _STYLE_RE.search(out)
        if m:
            out = out[:m.end()] + want + out[m.end():]
    return out


def _find_site_header(text):
    for m in _HEADER_RE.finditer(text):
        blk = m.group(0)
        # ロゴの図形だけで社名の文字が無いヘッダーもある（signal-lab の独自版）ので目印を複数見る
        if "<h1" not in blk and any(k in blk for k in _SITE_HEADER_MARKS):
            return m
    return None


def apply_header(text, name, v2=False):
    """② サイトヘッダーを標準形（v2 なら新しい形）に。記事の表紙（<h1> 入り）の <header> は対象外。
    前の形・新しい形のどちらのサイトヘッダーも見つける（新しい形はサイト名を持つ）。"""
    site = _find_site_header(text)
    new = build_header_v2() if v2 else build_header(section_for(name))
    if site is None:
        b = _BODY_RE.search(text)
        if not b:
            return text, None
        return text[:b.end()] + "\n" + new + text[b.end():], "insert"
    blk = site.group(0)
    if (blk == new) if v2 else is_std_header(blk):
        return text, None
    return text[:site.start()] + _kept_theme_button(blk) + new + text[site.end():], "replace"


def _kept_theme_button(blk):
    """ヘッダー内にあったテーマ切替ボタンは、標準ページと同じ右上固定のボタンとして残す（無ければ空）"""
    bm = re.search(r"<button\b[^>]*theme-toggle[^>]*>.*?</button>", blk, re.S)
    if not bm:
        return ""
    btn = re.sub(r'\sstyle="[^"]*"', "", bm.group(0), count=1)
    return btn.replace("<button", f'<button style="{THEME_BTN_STYLE}"', 1) + "\n"


def _find_site_nav(text):
    for m in _NAV_RE.finditer(text):
        blk = m.group(0)
        opening = blk[:blk.find(">") + 1]
        if re.search(r'class="(?:[^"]*\s)?nav-bar[\s"]', opening) or len(_core_links(blk)) >= 6:
            return m
    return None


def apply_nav(text, name):
    """③ サイトナビ（class="nav-bar"、または主要ページへのリンクを6つ以上持つ最初の <nav>）を
    11 ボタン標準に。シリーズ内移動（mw-sernav）・パンくず・目次の <nav> は条件に当たらない。
    新しい形のナビ（class に nav-bar）も同じ条件で見つかる＝その場で前の形に戻る。"""
    current = SELF_CURRENT.get(name, DEFAULT_CURRENT)
    m = _find_site_nav(text)
    if m is None:
        return text, "missing"
    blk = m.group(0)
    indent = m.group("indent")
    if blk in (build_nav(indent, current, "nav-bar"), build_nav(indent, current)):
        return text, None
    return text[:m.start()] + build_nav(indent, current) + text[m.end():], "replace"


def apply_nav_v2(text, name):
    """③ の新しい形。サイトナビ（前の形・新しい形のどちらでも）を取り除き、新しい形をサイトヘッダー
    （build_header_v2）の直後に置く。ナビが無いページには足す。ヘッダーが無ければ（<body> の無い記事）その場で置き換える。"""
    return _place_nav_v2(text, SELF_CURRENT.get(name, DEFAULT_CURRENT))


def _place_nav_v2(text, current):
    """apply_nav_v2 の中身。current＝ナビで光らせる項目（None ならどれも光らせない）。記事以外のページも使う"""
    new = build_nav_v2(current)
    head = build_header_v2()
    hi = text.find(head)
    m = _find_site_nav(text)
    if hi < 0:
        if m is None:
            return text, "missing"
        if m.group(0) == new:
            return text, None
        return text[:m.start()] + new + text[m.end():], "replace"
    anchor = hi + len(head)
    if m is not None and m.start() == anchor + 1 and text[anchor] == "\n" and m.group(0) == new:
        return text, None
    note = "insert"
    if m is not None:
        note = "replace" if m.start() == anchor + 1 else "move"
        s, e = m.start(), m.end()
        if s > 0 and text[s - 1] == "\n":   # ナビだけの行は行ごと消す（空行を増やさない）
            s -= 1
        text = text[:s] + text[e:]
        if s < anchor:
            anchor -= e - s
    return text[:anchor] + "\n" + new + text[anchor:], note


# ページ名の帯に添える1文＝「ここで何が分かるか」。前のヘッダーから帯を作るページ（h1 を持たない6本）だけ
PAGE_LEAD_V2 = {
    "calendar.html": "相場が動きやすい日を先に知るためのカレンダーです。日本・米国・欧州・中国の発表予定と、休場日・決算の予定をまとめています。",
    "preview.html": "数日以内に発表される経済指標が、何を表す数字で、結果しだいで何が動きやすいかを先に読めます。",
    "market-health.html": "相場が強気か弱気か、割高か割安かの目安を並べています。毎日更新する数字と、更新日の古い参考の数字があるので、日付も一緒に見てください。",
    "vix.html": "米国株の先行きに、投資家がどれだけ不安を感じているかを表す数字です。直近90日の動きと読み方をまとめています。",
    "charts.html": "米国株と金は1871年から、日経平均とドル円は1949年からの動きを、大きな出来事と並べて見られます。",
    "hot-assets.html": "今日大きく動いた日本株と、世界の市場の動きを順位で見られます。動きの大きさの順で、良い投資先の順ではありません。",
}


def build_page_title_v2(title, meta="", lead=""):
    """② ページ名の帯（h1・何が分かるかの1文・最終更新）。ナビの直後に置く"""
    m = f'\n    <p class="mwf-pt-lead">{lead}</p>' if lead else ""
    m += f'\n    <p class="mwf-pt-meta">{meta}</p>' if meta else ""
    return ('<div class="mwf-ptitle" data-v2>\n'
            '  <div class="mwf-pt-in">\n'
            f"    <h1>{title}</h1>{m}\n"
            "  </div>\n"
            "</div>")


def apply_page_v2(text, name):
    """記事以外のページ（V2_PAGES）を新しい形に。冪等。① ヘッダー ② ナビ ③ ページ名の帯 ④ フォント。
    <style> は process が置く。本文・免責・フッターの中身には触らない。"""
    notes = []
    if "fonts.googleapis.com/css2?family=Noto+Sans+JP" not in text:   # トップと同じ字（無いページだけ足す）
        m = _STYLE_RE.search(text)
        if m:
            text = text[:m.start()] + _FONT_LINK + "\n" + text[m.start():]
            notes.append("font")
    head = build_header_v2()
    title = meta = ""
    site = _find_site_header(text)
    if site is None:
        b = _BODY_RE.search(text)
        if b:
            text = text[:b.end()] + "\n" + head + text[b.end():]
            notes.append("header:insert")
    elif site.group(0) != head:
        blk = site.group(0)
        sm = _SEC_IN_HEADER_RE.search(blk)
        if sm:
            title, meta = sm.group("title").strip(), (sm.group("meta") or "").strip()
        text = text[:site.start()] + _kept_theme_button(blk) + head + text[site.end():]
        notes.append("header:replace")
    current = V2_PAGES.get(name)
    text, n = _place_nav_v2(text, current)
    if n:
        notes.append(f"nav:{n}")
    # ページ名の帯：前のヘッダーからページ名を取れて、ページにほかの h1 が無いときだけ（h1 は1ページに1つ）
    if title and "<h1" not in _PTITLE_RE.sub("", text):
        nav = build_nav_v2(current)
        i = text.find(nav)
        if i >= 0:
            text = _PTITLE_RE.sub("", text)
            i = text.find(nav) + len(nav)
            text = text[:i] + "\n" + build_page_title_v2(title, meta, PAGE_LEAD_V2.get(name, "")) + text[i:]
            notes.append("title")
    return text, notes


def apply_next_v2(text, v2):
    """記事の終わりの案内（NEXT_V2）を最後の <footer> の直前に1つだけ。オフなら取り除く。フッターの無い記事には置かない。冪等"""
    bare = _NEXT_RE.sub("", text)
    if not v2:
        return bare
    i = bare.rfind("<footer")
    if i < 0:
        return bare
    return bare[:i] + NEXT_V2 + "\n" + bare[i:]


def revert_page_v2(text, name):
    """スイッチをオフにしたとき、新しい形になっている静的ページを前の形（前のヘッダーと11ボタンのナビ）に戻す。
    新しい形の跡が無いページ（生成スクリプトが作ったばかりのページ・前の形のまま）は何も変えない。"""
    notes = []
    out = _PTITLE_RE.sub("", text)
    if out != text:
        notes.append("title-removed")
    head = build_header_v2()
    hi = out.find(head)
    if hi >= 0:
        out = out[:hi] + build_header(V1_STATIC_SECTION.get(name, "")) + out[hi + len(head):]
        notes.append("header:v1")
        m = _find_site_nav(out)
        if m is not None and "mwf-v2" in m.group(0)[:200]:
            out = out[:m.start()] + build_nav(m.group("indent"), V1_STATIC_CURRENT.get(name)) + out[m.end():]
            notes.append("nav:v1")
    font = re.sub(r"\n?" + re.escape(_FONT_LINK), "", out)
    if font != out:
        notes.append("font-removed")
    return font, notes


def finish_page(html, name):
    """生成スクリプトが書き出す直前に通す（generate_market_news.safe_write・成績ページ・検証中リスト・YouTube要約・
    政治発言）。V2_PAGES に無いページ（トップ等）はそのまま返す。"""
    if name not in V2_PAGES:
        return html
    return process(html, name)[0]


def process(text, name, v2=None, pages_v2=None):
    """v2=None なら環境変数 FRAME_V2 で決める（frame_v2_enabled）＝記事の新しい枠。
    pages_v2=None なら pages_v2_enabled()＝記事以外のページ（V2_PAGES）の新しい形。"""
    if v2 is None:
        v2 = frame_v2_enabled()
    if pages_v2 is None:
        pages_v2 = pages_v2_enabled()
    guide = name.startswith("guide-")
    page = (not guide) and name in V2_PAGES
    notes = []
    out = rename_site(text)  # 先に替える＝2段目の位置決めとヘッダーの判定は新しい名前で見る
    if out != text:
        notes.append("rename")
    out = apply_style(out)
    if guide:
        want = v2
        skin = skin_tag_for(out) if v2 and _SKIN_STD_RE.search(out) else ""
    else:
        want = page and pages_v2
        pal = palette_for(out, name, want)
        skin = skin_tag_for(out, pal) if want else ""
    st = apply_style_v2(out, want, skin)
    if st != out:
        notes.append(("style:v2+skin" if skin else "style:v2") if want else "style:v2-removed")
        out = st
    sub = apply_subbrand(out)
    if sub != out:
        notes.append("subbrand")
        out = sub
    if guide:
        out, h = apply_header(out, name, v2)
        if h:
            notes.append(f"header:{h}")
        out, n = (apply_nav_v2 if v2 else apply_nav)(out, name)
        if n:
            notes.append(f"nav:{n}")
        nx = apply_next_v2(out, v2)
        if nx != out:
            notes.append("next" if v2 else "next-removed")
            out = nx
        # ヘッダーの前にナビが来ていたら（独自ページ）順序を入れ替える
        hi, ni = out.find("<header data-mw-frame>"), out.find('<nav class="nav-bar mwf-nav">')
        if not v2 and 0 <= ni < hi:
            notes.append("order:nav-before-header")
    elif page:
        out, pn = (apply_page_v2 if pages_v2 else revert_page_v2)(out, name)
        notes += pn
        # 🆕 2026-11-21 部品の色をトップの色に・暗い表示を足す（page_palette・</body> の直前に1つ・冪等）
        po = page_palette.apply(out, pal)
        if po != out:
            notes.append("palette" if pal else "palette-removed")
            out = po
    return out, notes


def main():
    args = sys.argv[1:]
    apply = "--all" in args or "--files" in args
    if "--files" in args:
        files = args[args.index("--files") + 1:]
    else:
        files = sorted(glob.glob("guide-*.html")) + [p for p in STATIC_PAGES if os.path.exists(p)]
    changed, counts = [], {}
    v2 = frame_v2_enabled()
    for path in files:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        out, notes = process(text, os.path.basename(path), v2)
        for n in notes:
            counts[n] = counts.get(n, 0) + 1
        if out != text:
            changed.append((path, notes))
            if apply:
                with open(path, "w", encoding="utf-8", newline="") as f:
                    f.write(out)
    mode = "APPLIED" if apply else "DRY-RUN"
    print(f"[{mode}]{' frame=v2' if v2 else ''}{' pages=v2' if pages_v2_enabled() else ''} "
          f"files={len(files)} changed={len(changed)} " +
          " ".join(f"{k}={v}" for k, v in sorted(counts.items())))
    for p, notes in changed[:15]:
        print("  ~", p, ",".join(notes))
    if len(changed) > 15:
        print(f"  … ほか {len(changed) - 15} 本")


if __name__ == "__main__":
    main()
