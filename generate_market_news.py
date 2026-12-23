"""
毎朝マーケットニュース自動生成スクリプト（歴史的イベント年表付き）
yfinance で価格データ取得、Chart.js でチャート表示
"""

import yfinance as yf
import json
import re
import os
import html
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from build_health_history import ZONES, classify_zone  # 判定閾値の単一の真実
from build_touraku_history import ratio25 as _touraku_ratio25, load_points as _touraku_load_points  # 25日騰落レシオの計算式と読み方の単一の真実
from apply_site_frame import FRAME_STYLE_TAG, SITE_SUFFIX_RE, SUBBRAND_HTML, SITE_NAME  # サイト共通の枠（ナビ2段・広告の余白・2段目のサブ名）の単一の真実
from apply_site_frame import LOGO_V2_SVG, NAV_V2, NAV_V2_MORE  # 新しいトップと記事の新しい枠（FRAME_V2）で共通のロゴとナビの並び
from apply_site_frame import finish_page  # 🆕 2026-11-15 トップ以外のページもトップの見た目に（apply_site_frame.V2_PAGES だけ・トップは変えない）
from inject_ads import build_block as _ad_block, add_page_ad  # A8 広告の部品（素材の定義は inject_ads.CREATIVES）
import jp_splits  # 🆕 2026-11-19 日本株の株式分割の直しもれ（hot-assets の日本株 主要銘柄）

# 翻訳関数（複数バックエンド + 既に日本語ならスキップ + 失敗時ログ）
import re as _re_for_ja
_HAS_JA_RE = _re_for_ja.compile(r'[\u3040-\u30ff\u4e00-\u9fff]')

# ─────────────────────────────────────────
# 翻訳結果の受理条件（2026-08-26 事故対応）
#   deep_translator の Google バックエンドは translate.google.com/m を HTML スクレイプ
#   する実装で、Google が HTTP 500 を返すと **エラーページ本文**
#   （"Error 500 (Server Error)!!1500.That's an error..."）をそのまま翻訳結果として返す。
#   旧実装の合否判定は「原文と違えば成功」だけだったため、GitHub Actions の IP からは
#   全ニュース見出しがこのエラー文に置き換わり、AI 投資判断の根拠が
#   「システムエラーのため内容が確認できません」になっていた。
#   → 「日本語を含む・エラーページ本文でない・長さが妥当」を満たさない訳は採用しない。
# ─────────────────────────────────────────
_TRANSLATION_ERROR_RE = _re_for_ja.compile(
    r"(that.{0,2}s an error|server error|error \d{3}|!!1|<\s*/?\s*(html|body|div|script)\b)",
    _re_for_ja.IGNORECASE,
)


def looks_like_error_text(text, head=120):
    """取得・翻訳の失敗でエラーページ本文が紛れ込んでいないか（先頭 head 文字で判定）"""
    if not text:
        return False
    return bool(_TRANSLATION_ERROR_RE.search(str(text)[:head]))


def _accept_translation(out, src):
    """翻訳結果として受理してよいか。日本語ゼロ／エラーページ本文／異常な長さ は棄却する。"""
    if not out or not str(out).strip():
        return False
    s = str(out).strip()
    if not _HAS_JA_RE.search(s):
        return False   # 「日本語訳」に日本語が1文字も無い＝失敗（英語のエラー文など）
    if looks_like_error_text(s):
        return False   # エラーページ本文の混入
    if len(s) > max(160, len(str(src)) * 4):
        return False   # 見出しの訳が原文の4倍超＝本文まるごと等の混入
    return True


def _translate_via_gtx(src):
    """Google 翻訳の JSON API（translate_a/single）を直叩きする。
    HTML スクレイプと違い、障害は HTTPError / JSON パース失敗として顕在化するので、
    エラーページ本文が「翻訳結果」として混入しない。"""
    url = "https://translate.googleapis.com/translate_a/single?" + urllib.parse.urlencode(
        {"client": "gtx", "sl": "auto", "tl": "ja", "dt": "t", "q": src}
    )
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as res:
        data = json.loads(res.read().decode("utf-8", "replace"))
    return "".join(seg[0] for seg in data[0] if seg and seg[0])


def translate_to_ja(text):
    """英文タイトルを日本語に翻訳。失敗時は原文を返すが console にログを残す。
    どのバックエンドも「日本語を含む妥当な訳」しか採用しない（_accept_translation）。"""
    if not text or not str(text).strip():
        return text
    # 既に日本語が含まれていれば翻訳不要
    if _HAS_JA_RE.search(text):
        return text

    src = str(text).strip()[:4500]  # 5000字制限の保険

    # ① Google 翻訳 JSON API（gtx）— 最優先。失敗は例外になるので誤採用しない
    try:
        out = _translate_via_gtx(src)
        if _accept_translation(out, src):
            return out
        print(f"  ⚠️ gtx: 不正な翻訳結果を棄却 → fallback ({str(out)[:40]!r})")
    except Exception as e:
        print(f"  ⚠️ gtx 失敗: {type(e).__name__}: {str(e)[:60]} → fallback")

    # ② Google 翻訳（deep_translator / HTML スクレイプ）
    try:
        from deep_translator import GoogleTranslator
        out = GoogleTranslator(source="auto", target="ja").translate(src)
        if _accept_translation(out, src):
            return out
        print(f"  ⚠️ GoogleTranslator: 不正な翻訳結果を棄却 → fallback ({str(out)[:40]!r})")
    except Exception as e:
        print(f"  ⚠️ GoogleTranslator 失敗: {e} → fallback")

    # ③ MyMemory フォールバック
    try:
        from deep_translator import MyMemoryTranslator
        out = MyMemoryTranslator(source="en-US", target="ja-JP").translate(src[:480])
        if _accept_translation(out, src[:480]):
            return out
        print(f"  ⚠️ MyMemoryTranslator: 不正な翻訳結果を棄却 ({str(out)[:40]!r})")
    except Exception as e:
        print(f"  ⚠️ MyMemoryTranslator 失敗: {e}")

    # ④ 全部失敗 → 原文（英語のままだが、少なくとも中身は伝わる）
    print(f"  ⚠️ 翻訳フォールバック（原文のまま）: {src[:50]}")
    return text

JST = timezone(timedelta(hours=9))

# ─────────────────────────────────────────
# Google Analytics 4 タグ（全ページ共通で <head> に挿入）
# ─────────────────────────────────────────
# 🆕 2026-12-08 定義は apply_site_frame に移した（検証中リスト・YouTube 要約も同じタグを使うため）。名前はここでも同じ
from apply_site_frame import GA4_MEASUREMENT_ID, GA4_TAG  # noqa: E402

# ─────────────────────────────────────────
# 無料メルマガ登録フォーム（MailerLite account 2419467 / form 189793597614196622）
#   safe_write() が全 .html の <footer> 直前に一括注入する。
#   MailerLite の送信機能（webforms.min.js + フォーム構造）は維持し、
#   見た目だけサイトのライト/ダーク両テーマに合わせて作り直した版。
#   ※ これはプレーン文字列（f-string ではない）。波括弧は CSS/JS の literal。
# ─────────────────────────────────────────
NEWSLETTER_FORM = '''
<!-- ===== MarketWatch 無料メルマガ登録 (MailerLite 2419467/189793597614196622) ===== -->
<div class="mw-newsletter">
<div id="mlb2-42383897" class="ml-form-embedContainer ml-subscribe-form ml-subscribe-form-42383897">
  <div class="ml-form-align-center">
    <div class="ml-form-embedWrapper embedForm">
      <div class="ml-form-embedBody ml-form-embedBodyDefault row-form">
        <div class="ml-form-embedContent">
          <span class="mw-nl-badge">🎁 無料PDFプレゼント</span>
          <h4>登録特典『投資をはじめる前の基礎チェックリスト』(PDF)を無料プレゼント</h4>
          <p>初心者が確認したい12項目のチェックリスト(PDF)を無料ダウンロード。さらに毎週の相場振り返りと注目ポイントをメールでお届けします。登録無料・1クリックで解除OK・投資助言ではありません。</p>
        </div>
        <form class="ml-block-form" action="https://assets.mailerlite.com/jsonp/2419467/forms/189793597614196622/subscribe" data-code="" method="post" target="_blank">
          <div class="ml-form-formContent">
            <div class="ml-form-fieldRow ml-last-item">
              <div class="ml-field-group ml-field-email ml-validate-email ml-validate-required">
                <input aria-label="email" aria-required="true" type="email" class="form-control" name="fields[email]" placeholder="メールアドレスを入力" autocomplete="email">
              </div>
            </div>
          </div>
          <input type="hidden" name="ml-submit" value="1">
          <div class="ml-form-embedSubmit">
            <button type="submit" class="primary">登録する</button>
            <button disabled="disabled" style="display:none" type="button" class="loading"><div class="ml-form-embedSubmitLoad"></div><span class="sr-only">送信中...</span></button>
          </div>
          <input type="hidden" name="anticsrf" value="true">
        </form>
      </div>
      <div class="ml-form-successBody row-success" style="display:none">
        <div class="ml-form-successContent">
          <h4>✅ 登録ありがとうございます！</h4>
          <p>下のボタンから特典PDFをダウンロードできます。次回のメルマガ配信もお楽しみに。</p>
          <a href="/investing-checklist.pdf" target="_blank" rel="noopener" style="display:inline-block;margin-top:10px;padding:11px 22px;background:#0969da;color:#fff;border-radius:8px;text-decoration:none;font-weight:700">📥 チェックリスト(PDF)をダウンロード</a>
        </div>
      </div>
    </div>
  </div>
</div>
</div>
<style data-mw-scoped="widget">
.mw-newsletter{max-width:680px;margin:40px auto;padding:0 16px}
.mw-newsletter *{box-sizing:border-box}
.mw-newsletter .ml-form-embedContainer{width:100%;margin:0}
.mw-newsletter .ml-form-align-center{text-align:left}
.mw-newsletter .ml-form-embedWrapper{display:block;width:100%;max-width:100%;background:#f6f8fa;border:1px solid #d0d7de;border-radius:14px}
.mw-newsletter .ml-form-embedBody{padding:26px 24px}
.mw-newsletter .ml-form-embedContent{margin:0 0 18px}
.mw-newsletter .mw-nl-badge{display:inline-block;font-size:.78rem;font-weight:700;color:#0969da;background:rgba(9,105,218,.1);border:1px solid rgba(9,105,218,.3);padding:3px 12px;border-radius:999px;margin-bottom:12px}
.mw-newsletter .ml-form-embedContent h4{color:#24292f;font-size:1.18rem;font-weight:700;line-height:1.5;margin:0 0 8px}
.mw-newsletter .ml-form-embedContent p{color:#57606a;font-size:.86rem;line-height:1.7;margin:0}
.mw-newsletter .ml-form-formContent{margin:0}
.mw-newsletter .ml-form-fieldRow{margin:0 0 10px}
.mw-newsletter .ml-form-fieldRow input{width:100%;background:#fff;color:#24292f;border:1px solid #d0d7de;border-radius:8px;padding:12px 14px;font-size:.95rem}
.mw-newsletter .ml-form-fieldRow input:focus{border-color:#0969da;box-shadow:0 0 0 3px rgba(9,105,218,.2);outline:none}
.mw-newsletter .ml-form-fieldRow input::placeholder{color:#8b949e}
.mw-newsletter .ml-form-embedSubmit{margin:0}
.mw-newsletter .ml-form-embedSubmit button{width:100%;background:#1f6feb;color:#fff;border:none;border-radius:8px;padding:12px;font-size:.95rem;font-weight:700;cursor:pointer;transition:background .15s}
.mw-newsletter .ml-form-embedSubmit button.primary:hover{background:#388bfd}
.mw-newsletter .ml-form-successContent h4{color:#1a7f37;font-size:1.1rem;font-weight:700;margin:0 0 8px;text-align:center}
.mw-newsletter .ml-form-successContent p{color:#57606a;font-size:.86rem;line-height:1.7;text-align:center;margin:0}
.mw-newsletter .ml-error input{border-color:#cf222e !important}
.mw-newsletter .ml-form-embedSubmitLoad{display:inline-block;width:20px;height:20px}
.mw-newsletter .ml-form-embedSubmitLoad:after{content:" ";display:block;width:11px;height:11px;margin:0 auto;border-radius:50%;border:3px solid #fff;border-color:#fff #fff #fff transparent;animation:mw-nl-spin 1.2s linear infinite}
@keyframes mw-nl-spin{0%{transform:rotate(0)}100%{transform:rotate(360deg)}}
.mw-newsletter .sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);border:0}
body.dark .mw-newsletter .ml-form-embedWrapper{background:linear-gradient(180deg,#161b22,#0d1117);border-color:#30363d}
body.dark .mw-newsletter .mw-nl-badge{color:#79c0ff;background:rgba(56,139,253,.12);border-color:rgba(56,139,253,.35)}
body.dark .mw-newsletter .ml-form-embedContent h4{color:#e6edf3}
body.dark .mw-newsletter .ml-form-embedContent p{color:#8b949e}
body.dark .mw-newsletter .ml-form-fieldRow input{background:#0d1117;color:#e6edf3;border-color:#30363d}
body.dark .mw-newsletter .ml-form-fieldRow input::placeholder{color:#6e7681}
body.dark .mw-newsletter .ml-form-successContent h4{color:#3fb950}
body.dark .mw-newsletter .ml-form-successContent p{color:#8b949e}
</style>
<script>
function ml_webform_success_42383897(){var $=ml_jQuery||jQuery;$('.ml-subscribe-form-42383897 .row-success').show();$('.ml-subscribe-form-42383897 .row-form').hide();}
</script>
<script src="https://groot.mailerlite.com/js/w/webforms.min.js?v83147fa8ce2d95cb73ece7f28b469519" type="text/javascript"></script>
<script>fetch("https://assets.mailerlite.com/jsonp/2419467/forms/189793597614196622/takel")</script>
<!-- ===== /無料メルマガ登録 ===== -->
'''

# ─────────────────────────────────────────
# ↑上に戻るボタン（2026-07-20 UX改善）
#   safe_write() が全 .html の </body> 直前に一括注入する（冪等）。
#   長大ページ（hot-assets 約12,000px / index 約6,000px）のスクロール帰還用。
#   ※ プレーン文字列（f-string ではない）。波括弧は CSS/JS の literal。
# ─────────────────────────────────────────
BACK_TO_TOP = '''
<!-- ===== ↑上に戻る（全ページ共通・safe_writeが一括注入） ===== -->
<style data-mw-scoped="widget">
#mw-back-to-top{position:fixed;right:16px;bottom:18px;z-index:900;width:44px;height:44px;border-radius:50%;border:1px solid #d0d7de;background:rgba(255,255,255,.92);color:#57606a;font-size:1.15rem;line-height:1;cursor:pointer;box-shadow:0 2px 8px rgba(0,0,0,.14);opacity:0;visibility:hidden;transition:opacity .25s,visibility .25s}
#mw-back-to-top.show{opacity:1;visibility:visible}
#mw-back-to-top:hover{border-color:#0969da;color:#0969da}
body.dark #mw-back-to-top{background:rgba(22,27,34,.92);border-color:#30363d;color:#8b949e}
body.dark #mw-back-to-top:hover{border-color:#58a6ff;color:#58a6ff}
</style>
<button id="mw-back-to-top" aria-label="ページ上部へ戻る" title="上に戻る">↑</button>
<script>
(function(){var b=document.getElementById('mw-back-to-top');if(!b)return;var t=null;
window.addEventListener('scroll',function(){if(t)return;t=setTimeout(function(){t=null;
if(window.scrollY>600){b.classList.add('show')}else{b.classList.remove('show')}},150)},{passive:true});
b.addEventListener('click',function(){window.scrollTo({top:0,behavior:'smooth'})});})();
</script>
<!-- ===== /上に戻る ===== -->
'''

# ─────────────────────────────────────────
# SEO 共通定数 / ヘルパー
#   - 各ページの <head> に title/description/canonical/OGP/Twitter/JSON-LD を出力
#   - GitHub Pages の URL 構造に合わせる
# ─────────────────────────────────────────
SITE_NAME = "時短投資ラボ"
SITE_TAGLINE = "日本人投資家のためのマーケット情報サイト"
BASE_URL = "https://marketwatch-jp.com/"
OG_IMAGE = BASE_URL + "og-image.png"  # 後で画像設置可。当面は無くても致命傷ではない

# 🆕 2026-06-19: 薄い自動テンプレ/日付つきページの noindex 判定（AdSense「低価値コンテンツ」対策・単一ソース）。
#   週次戦略/週次振り返り(guide-weekly-)/月次レポート(guide-monthly-report-)/指標プレビュー(preview,guide-auto-)/
#   期限切れの日付フラッシュ を非索引にし sitemap からも除外。Google には良質な“常設”記事だけを評価させる。
NOINDEX_SLUGS = {
    "preview.html",
    "guide-jpy-intervention-2026-04.html", "guide-fomc-2026-04.html", "guide-boj-2026-04.html",
    "guide-gw-gap-2026-05.html", "guide-jpy-intervention-2026-05-06.html",
    "guide-us-cpi-2026-05.html", "guide-us-jobs-2026-05.html",
    # 🆕 2026-06-24 second-tier（AdSense再申請前）: 消えても良い日付つきイベント速報フラッシュを noindex+sitemap除外。
    #   深掘り個別銘柄(NVIDIA/TSMC等)・bank-stocks・jpy-intervention-2026-06 は価値があるので index 維持。
    "guide-btc-crash-2026-05-19.html", "guide-btc-crash-2026-06.html",
    "guide-nikkei-60k-break-2026-05-20.html", "guide-nikkei-65k-break-2026-05-25.html",
    "guide-us-china-summit-2026-05.html",
    "guide-us-china-summit-result-2026-05-14.html", "guide-us-china-summit-result-2026-05-15.html",
    # 🆕 2026-07-06: autopublish キュー⑬が既存記事と主題重複→旧版を noindex 統合（新版=guide-simple-vs-compound.html）
    "guide-simple-vs-compound-interest.html",
    "guide-interest-rates-bonds.html",             # 旧版（6/24）。7/5に主題重複の新版が出たため noindex 統合（2026-07-06）
}
def is_noindex_slug(slug: str) -> bool:
    s = slug or ""
    return (s in NOINDEX_SLUGS or s.startswith("guide-weekly-")
            or s.startswith("guide-monthly-report-") or s.startswith("guide-auto-"))


# 🆕 2026-06-24: 全コア/データページ共通の2段ヘッダー（①ブランドバー ②ページ名＋最終更新）。
#   狙い＝トップのタイトルを全ページで統一（旧来は各ページが我流の大見出しでブランド名が無かった）。
#   ブランド名の色は固定の青グラデで統一。背景・ダーク対応は base の header{} と各ページの dark スクリプトに委譲
#   （インラインで色を固定しない＝ダークモードを壊さない）。.header-inner の flex は使わず自前 block で2段組み。
_BRAND_LOGO_SVG = '<svg viewBox="0 0 96 96" style="width:27px;height:27px;vertical-align:-4px;margin-right:2px" aria-hidden="true"><rect x="2" y="2" width="92" height="92" rx="21" fill="#1E3A6E"/><polyline points="16,72 34,50 50,58 70,32" fill="none" stroke="#ffffff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><circle cx="74" cy="27" r="10.5" fill="#E8A317" stroke="#ffffff" stroke-width="4"/></svg>'


def brand_header(page_emoji, page_title, updated="", compact=False):
    # 🆕 2026-09-23 compact=True（トップ用）: ページ見出しと補足を出さず、サイト説明の直下に最終更新だけ置く
    #   （オーナー判断「マーケットニュースという表示はいらない。最終更新だけ残す」）
    if compact:
        upd = (f'<div class="header-meta" style="font-size:.8rem;margin-top:2px">🕒 最終更新: {updated}</div>'
               if updated else "")
        return (
            '<header><div style="max-width:1200px;margin:0 auto;text-align:left">'
            '<div style="font-size:1.6rem;font-weight:700;line-height:1.3;'
            'background:linear-gradient(90deg,#1E3A6E,#2C4F8F);-webkit-background-clip:text;'
            '-webkit-text-fill-color:transparent;background-clip:text">' + _BRAND_LOGO_SVG + ' 時短投資ラボ</div>' + SUBBRAND_HTML +
            '<div class="header-meta" style="font-size:.85rem;margin-top:4px">日本人投資家のためのマーケット情報サイト</div>'
            f'{upd}'
            '</div></header>'
        )
    # 🆕 2026-09-23 他ページも同じ枠に（オーナー判断「共通の枠だけ」）: 見出しの下の補足行は出さず、
    #   最終更新だけをトップと同じ 🕒 付きで置く（補足の中身は各ページの本文側にある）
    meta = f'<div class="header-meta" style="margin-top:2px">🕒 最終更新: {updated}</div>' if updated else ""
    return (
        '<header><div style="max-width:1200px;margin:0 auto;text-align:left">'
        '<div style="font-size:1.6rem;font-weight:700;line-height:1.3;'
        'background:linear-gradient(90deg,#1E3A6E,#2C4F8F);-webkit-background-clip:text;'
        '-webkit-text-fill-color:transparent;background-clip:text"><svg viewBox="0 0 96 96" style="width:27px;height:27px;vertical-align:-4px;margin-right:2px" aria-hidden="true"><rect x="2" y="2" width="92" height="92" rx="21" fill="#1E3A6E"/><polyline points="16,72 34,50 50,58 70,32" fill="none" stroke="#ffffff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><circle cx="74" cy="27" r="10.5" fill="#E8A317" stroke="#ffffff" stroke-width="4"/></svg> 時短投資ラボ</div>' + SUBBRAND_HTML +
        '<div class="header-meta" style="font-size:.85rem;margin-top:4px">日本人投資家のためのマーケット情報サイト</div>'
        '<div style="margin-top:11px;padding-top:11px;border-top:1px solid rgba(128,128,128,.22)">'
        f'<div style="font-size:1.3rem;font-weight:700;color:#1E3A6E;line-height:1.35">{page_emoji} {page_title}</div>'
        f'{meta}'
        '</div></div></header>'
    )


def seo_head(slug: str, title: str, description: str, og_type: str = "website") -> str:
    """ページごとの SEO 用 <head> 要素を返す。

    slug: "" なら index、それ以外は "vix.html" 等のファイル名
    title: ページタイトル（"〜 - 時短投資ラボ" の "〜" 部分）
    description: 100〜160 文字程度の要約。検索結果スニペットに出る
    og_type: "website" / "article" など
    """
    canonical = BASE_URL + slug
    full_title = f"{title} | {SITE_NAME}"
    # description はクォート崩しを避けるため簡易にエスケープ
    desc = description.replace('"', '&quot;')
    json_ld = (
        '{'
        '"@context":"https://schema.org",'
        '"@type":"WebSite",'
        f'"name":"{SITE_NAME}",'
        f'"url":"{BASE_URL}",'
        f'"description":"{SITE_TAGLINE}",'
        '"inLanguage":"ja-JP"'
        '}'
    )
    return f"""<title>{full_title}</title>
  <meta name="description" content="{desc}">
  <meta name="robots" content="{'noindex,follow' if is_noindex_slug(slug) else 'index,follow'}">
  <meta name="author" content="{SITE_NAME}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="{SITE_NAME}">
  <meta property="og:title" content="{full_title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:locale" content="ja_JP">
  <meta property="og:image" content="{OG_IMAGE}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{full_title}">
  <meta name="twitter:description" content="{desc}">
  <meta name="twitter:image" content="{OG_IMAGE}">
  <script type="application/ld+json">{json_ld}</script>"""


def build_sitemap_xml(now_jst) -> str:
    """全ページの sitemap.xml を生成。lastmod は実行時刻 (JST)。"""
    lastmod = now_jst.strftime("%Y-%m-%dT%H:%M:%S+09:00")
    pages = [
        ("",                    "1.0", "hourly"),
        ("preview.html",        "0.9", "daily"),
        ("vix.html",            "0.9", "daily"),
        ("market-health.html",  "0.9", "daily"),
        ("research-list.html",  "0.7", "daily"),   # 🆕 2026-10-07 検証中リスト（市場ごと）
        ("hot-assets.html",     "0.9", "daily"),
        ("calendar.html",       "0.8", "daily"),
        ("charts.html",         "0.7", "weekly"),
        ("about.html",          "0.5", "monthly"),
        ("privacy.html",        "0.4", "monthly"),
        ("contact.html",        "0.4", "monthly"),
        ("guide-vix.html",              "0.7", "monthly"),
        ("guide-buffett-indicator.html","0.7", "monthly"),
        ("guide-fear-greed.html",       "0.7", "monthly"),
        ("guide-fomc.html",             "0.8", "monthly"),
        ("guide-us-gdp.html",           "0.8", "monthly"),
        ("guide-investment-tax.html",   "0.85","monthly"),
        ("guide-nisa.html",             "0.85","monthly"),
        ("guide-nisa-ranking.html",     "0.85","weekly"),
        ("guide-weekly-2026-05-04.html","0.95","daily"),
        ("guide-jpy-intervention-2026-04.html","0.95","daily"),
        ("guide-fomc-2026-04.html",     "0.9", "weekly"),
        ("guide-boj-2026-04.html",      "0.9", "weekly"),
        ("guide-nikkei-60000.html",     "0.9", "weekly"),
        ("guides.html",                 "0.8", "weekly"),
    ]
    # 🆕 ハードコード漏れ防止：リポジト内の全 guide-*.html を自動追加（重複は除外）。
    # これで sitemap は常に「完全」になり、手作業での追加が不要（＝sitemapの二重管理を解消）。
    # 🆕 2026-06-19: noindex 対象（週次/月次/preview/guide-auto-/日付フラッシュ）は sitemap からも除外。
    #   判定は is_noindex_slug() に単一ソース化（seo_head の noindex メタと同じ規則）。
    _listed = {slug for slug, _, _ in pages}
    _sd = os.path.dirname(os.path.abspath(__file__))
    try:
        for _name in sorted(os.listdir(_sd)):
            if is_noindex_slug(_name):  # noindex ページは sitemap に載せない（「index して/するな」の矛盾回避）
                continue
            if _name.startswith("guide-") and _name.endswith(".html") and _name not in _listed:
                pages.append((_name, "0.8", "monthly"))
                _listed.add(_name)
    except Exception as _e:
        print(f"  ⚠️ sitemap: guide自動収集スキップ: {_e}")
    # ハードコード一覧の中の noindex 対象も最終除外（preview/週次/旧フラッシュ）
    pages = [(s, p, c) for (s, p, c) in pages if not is_noindex_slug(s)]
    urls = "\n".join(
        f"  <url>\n"
        f"    <loc>{BASE_URL}{slug}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>{cf}</changefreq>\n"
        f"    <priority>{pri}</priority>\n"
        f"  </url>"
        for slug, pri, cf in pages
    )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}\n"
        "</urlset>\n"
    )


def build_robots_txt() -> str:
    """robots.txt — 公開ページは全許可。非公開の下書き/内部メモだけクロール拒否。

    ⚠️ Disallow は必ずこの関数に書く。robots.txt を手で編集しても
       update-market-news.yml が毎回ここから再生成して commit するので数時間で消える
       （実例: 2026-06-05 23:48 に手動追加 → 23:55 の Actions 実行で消滅）。

    遮断対象（いずれも実測で HTTP 200 = クロール可能だった。2026-08-01）:
      /drafts/  … 自動生成の記事下書き 78本 + REVIEW.md + labnotes/news/proverb/sns
      /memory/  … 投資家プロファイル等の内部メモ
      /*.md     … リポジトリ直下の .md 21本（SESSION_HANDOFF / my-trade-review 等）。
                  routine が今後も増やすため個別列挙せずワイルドカードで受ける。
    サイトの HTML から .md へのリンクは 0 件なので表示・SEO への副作用は無い。
    ※ robots.txt は行儀の良いクローラにしか効かない。raw.githubusercontent.com
       経由の露出は塞げない（非公開化ではなく緩和）。
    """
    return (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /drafts/\n"
        "Disallow: /memory/\n"
        "Disallow: /*.md$\n"
        f"Sitemap: {BASE_URL}sitemap.xml\n"
    )

# ─────────────────────────────────────────
# 歴史的イベントデータ（1971〜）
# ─────────────────────────────────────────
HISTORICAL_EVENTS = [
    {"date": "1907-10", "label": "1907年恐慌",             "desc": "米国で銀行取り付け騒ぎが連鎖。J.P.モルガンが私財を投じて市場を救済し、後のFRB設立（1913年）につながった。",   "assets": ["sp500"]},
    {"date": "1914-07", "label": "第一次世界大戦",         "desc": "開戦でパニック売りが殺到しニューヨーク証券取引所は約4ヶ月半閉鎖。金融の中心が欧州から米国へ移る転機となった。", "assets": ["sp500", "gold"]},
    {"date": "1929-10", "label": "ウォール街大暴落",       "desc": "暗黒の木曜日から世界恐慌へ。米株はピークから約9割下落し、1929年の高値回復には四半世紀を要した。",             "assets": ["sp500"]},
    {"date": "1934-01", "label": "米ドル切下げ・金$35へ",  "desc": "金準備法で金の公定価格を$20.67から$35へ引き上げ（ドルの大幅切下げ）。金本位制の実質的な終わりの始まり。",     "assets": ["gold"]},
    {"date": "1944-07", "label": "ブレトンウッズ協定",     "desc": "金1オンス=35ドルの米ドルを基軸とする固定相場体制が発足。1971年のニクソンショックまで続いた。",               "assets": ["gold", "sp500"]},
    {"date": "1949-05", "label": "東証再開・日経平均誕生", "desc": "戦後閉鎖されていた東京証券取引所が再開し、日経平均の算出が始まった。1ドル=360円の固定相場も同年に設定された。", "assets": ["nikkei", "usdjpy"]},
    {"date": "1950-06", "label": "朝鮮戦争・特需景気",     "desc": "朝鮮戦争の特需で日本経済が急回復。日本株の戦後の本格的な上昇が始まった。",                                   "assets": ["nikkei"]},
    {"date": "1971-08", "label": "ニクソンショック",       "desc": "米ドルと金の兌換停止。変動相場制へ移行。ドル円が急落し360円台から100円台への長期円高が始まった。",           "assets": ["usdjpy", "gold"]},
    {"date": "1973-11", "label": "第一次オイルショック",   "desc": "OAPEC原油禁輸。原油価格が約4倍に急騰。世界的インフレと株安を引き起こした。",                            "assets": ["nikkei", "sp500", "gold"]},
    {"date": "1979-02", "label": "第二次オイルショック",   "desc": "イラン革命で原油供給が激減。原油価格が再び急騰し世界経済を直撃した。",                                   "assets": ["nikkei", "sp500", "gold"]},
    {"date": "1985-09", "label": "プラザ合意",             "desc": "G5がドル高是正で合意。ドル円が240円台から120円台へと急落する大規模な円高が進行した。",                    "assets": ["usdjpy", "nikkei"]},
    {"date": "1987-10", "label": "ブラックマンデー",       "desc": "ニューヨーク株式市場で1日に22.6%の暴落。世界同時株安となり日経平均も翌日約15%下落した。",               "assets": ["nikkei", "sp500"]},
    {"date": "1990-01", "label": "日本バブル崩壊",         "desc": "日経平均が38,915円のピークから急落開始。失われた30年の始まりとなった歴史的な大暴落。",                    "assets": ["nikkei"]},
    {"date": "1995-01", "label": "阪神大震災・円高",       "desc": "阪神淡路大震災後に円が急騰し1ドル=79円台の史上最高値を記録。日経平均も急落した。",                        "assets": ["nikkei", "usdjpy"]},
    {"date": "1997-07", "label": "アジア通貨危機",         "desc": "タイバーツ暴落から始まったアジア通貨危機が日本の金融機関にも波及。山一証券など相次いで破綻した。",          "assets": ["nikkei", "usdjpy"]},
    {"date": "1998-08", "label": "ロシア財政危機/LTCM",   "desc": "ロシアがデフォルト宣言。ヘッジファンドLTCM破綻。世界的な信用収縮とドル安・円高が加速した。",              "assets": ["nikkei", "sp500", "usdjpy"]},
    {"date": "2000-03", "label": "ITバブル崩壊",           "desc": "NASDAQが5,048の最高値から急落。ITバブルが崩壊し2002年まで世界的な株安が続いた。",                       "assets": ["nikkei", "sp500"]},
    {"date": "2001-09", "label": "9.11テロ",               "desc": "米同時多発テロ。ニューヨーク市場が1週間閉鎖。再開後に株価が急落し金が安全資産として買われた。",            "assets": ["nikkei", "sp500", "gold"]},
    {"date": "2003-03", "label": "イラク戦争",             "desc": "米英軍がイラク侵攻を開始。地政学リスクが高まり原油・金価格が乱高下した。",                               "assets": ["gold", "nikkei"]},
    {"date": "2008-09", "label": "リーマンショック",       "desc": "リーマン・ブラザーズ経営破綻で世界金融危機が勃発。日経平均はピークから約60%、S&P500は約57%下落した。",   "assets": ["nikkei", "sp500", "usdjpy", "gold"]},
    {"date": "2010-05", "label": "欧州債務危機",           "desc": "ギリシャ財政危機が欧州全体に波及。ユーロが急落し世界的なリスクオフの動きが強まった。",                    "assets": ["nikkei", "sp500", "gold"]},
    {"date": "2011-03", "label": "東日本大震災",           "desc": "東日本大震災・福島原発事故。日経平均が約20%急落し円が急騰。一時1ドル=76円台の超円高を記録した。",        "assets": ["nikkei", "usdjpy"]},
    {"date": "2013-04", "label": "アベノミクス/異次元緩和","desc": "日銀が異次元金融緩和を発表。円安・株高が一気に加速し日経平均は約2年で倍増した。",                        "assets": ["nikkei", "usdjpy"]},
    {"date": "2015-08", "label": "チャイナショック",       "desc": "中国株式市場の急落が世界に波及。VIX指数が急騰し日経平均は1週間で約11%下落した。",                        "assets": ["nikkei", "sp500"]},
    {"date": "2016-06", "label": "Brexit国民投票",         "desc": "英国がEU離脱を決定。ポンドが急落し世界株安・円高が進行。市場の想定外の結果に衝撃が走った。",             "assets": ["nikkei", "sp500", "gold"]},
    {"date": "2016-11", "label": "トランプ大統領当選",     "desc": "トランプ当選後に「トランプラリー」が発生。米株・ドル高・日本株が大きく上昇した。",                        "assets": ["nikkei", "sp500", "usdjpy"]},
    {"date": "2018-12", "label": "米中貿易戦争",           "desc": "米中貿易摩擦が激化。S&P500が年末にかけて約20%急落し世界の株式市場が動揺した。",                          "assets": ["nikkei", "sp500"]},
    {"date": "2020-02", "label": "コロナショック",         "desc": "新型コロナパンデミック宣言。世界の株式市場が約1ヶ月で30〜40%急落。史上最速の弱気相場入りとなった。",      "assets": ["nikkei", "sp500", "usdjpy", "gold"]},
    {"date": "2022-02", "label": "ロシア・ウクライナ侵攻", "desc": "ロシアがウクライナに軍事侵攻。原油・天然ガス・金価格が急騰し世界的なインフレ加速の引き金となった。",       "assets": ["nikkei", "sp500", "gold"]},
    {"date": "2022-03", "label": "FRB急速利上げ開始",     "desc": "FRBがゼロ金利政策を終了し急速な利上げを開始。債券・株式が同時下落し円は対ドルで30年ぶりの円安に。",      "assets": ["nikkei", "sp500", "usdjpy", "gold"]},
    {"date": "2023-03", "label": "SVB破綻",               "desc": "シリコンバレーバンク破綻。米地銀への信用不安が拡大。金が安全資産として急騰した。",                        "assets": ["nikkei", "sp500", "gold"]},
    {"date": "2024-08", "label": "日経平均歴史的暴落",     "desc": "日経平均が1日で-4,451円（-12.4%）の歴史的暴落。円キャリートレード巻き戻しで円が急騰した。",              "assets": ["nikkei", "usdjpy"]},
]

# ─────────────────────────────────────────
# データ取得関数
# ─────────────────────────────────────────
def _last_two_distinct_dated(bars):
    """[(日付, 終値), ...]（古い順）から ((最新の日付, 最新値), (直前の異なる値の日付, その値)) を返す。
    異なる値が2つ無ければ None。純関数。

    🆕 2026-09-23: トップの S&P500 が「▼0.00%」と表示されていた。休場日明けなどに yfinance が
    同じ終値の行を2つ返すと、最後の2行を比べるだけでは前日比が 0 になる。指数や為替で
    2営業日続けて終値が小数2桁まで一致することは実質ないので、同じ値が続いたら遡る。
    🆕 2026-11-05: 日付も返す＝「前の取引日」の終値かどうかを確かめるため（choose_prev_close）。
    """
    rows = [(d, float(c)) for d, c in bars]
    if not rows:
        return None
    last_day, last = rows[-1]
    for d, v in reversed(rows[:-1]):
        if v != last:
            return (last_day, last), (d, v)
    return None


# ── 前日比の「前の終値」選び（2026-11-05） ──────────────────────────────
# 事故: 2026-11-05 12:47 JST のトップで 金 ▲5.20%・WTI原油 ▼9.52%・ビットコイン ▲4.15% と出た。
#   どれも「2日前の終値」との比べだった（正しくは +1.8% / −1.3% / +0.2% 前後）。過去15日の生成
#   約330回を逆算すると、金・原油は米東部18〜24時（日本時間の朝〜昼）の生成の約半数、ビットコインは
#   約4分の1が2日前比だった。原因は2つ:
#   ① Yahoo の日足に行が抜ける／終値が空（NaN）の日がある（BTC-USD の 11/4・^N225 の 11/4 午前など）。
#      空の行を落とすと「最後の2つ」が2日前になる。
#   ② CME 先物（GC=F・CL=F）は、Yahoo が「1日」を米東部の暦日で区切る。米東部18時に次の取引日の
#      夜間セッションが始まっても24時までは当日の行に入るため、当日の行の終値が夜間の最新値で
#      上書きされ、当日の清算値が日足から消える＝1つ前の行は前々日の清算値。日付は1日違いなので、
#      日付の飛びを見るだけでは見つからない。Yahoo 自身の前日終値（チャートの付帯情報）も同じ暦日の
#      考え方なので、この時間帯は前々日の値を返すことがある＝そのまま信じない（_usable_alt_prev）。
# 決まり: 間違った数字を出すより出さない（前日比は None＝帯は「―」・カードは空欄）。
CME_SESSION_LAST_HOUR = 16   # CME の1日の取引は米東部17時に終わる＝16時の1時間足の終値がその日の最後の値


def _is_24h_symbol(symbol):
    """24時間・土日も動く銘柄（暗号資産）。前の取引日＝暦の前日。"""
    return symbol.endswith("-USD")


def _is_cme_futures(symbol):
    return symbol.endswith("=F")


def _expected_prev_day(last_day, trading_days=None, always_open=False):
    """最新の足の日付から「前の取引日」を返す。純関数。
    24時間の銘柄は暦の前日。それ以外は Yahoo の取引日の一覧（tradingPeriods＝祝日を除いてある）の
    うち最新の足より前の平日で一番新しい日。一覧が無ければ単に前の平日（祝日は知らない）。
    ⚠️ 先物・為替の一覧には日曜（夜に取引が始まる日）が入るので平日に限る。"""
    if always_open:
        return last_day - timedelta(days=1)
    cands = [d for d in (trading_days or []) if d < last_day and d.weekday() < 5]
    if cands:
        return max(cands)
    d = last_day - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def _same_price(a, b):
    """同じ値か（日足は float32 由来の誤差があるので 0.001% まで同じとみなす）。"""
    return abs(a - b) <= abs(b) * 1e-5


def _usable_alt_prev(value, bars, last, oldest_ok):
    """日足以外から取った「前の終値」を使ってよいか。純関数。
    使わないもの: 数でない・0以下／最新値と同じ（開場前の Yahoo は「今日の前日終値」＝最新値を返す）／
    oldest_ok より古い日足の終値と同じ（＝結局2日以上前の終値）。"""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return False
    if not (v > 0 and v != float("inf")):
        return False
    if _same_price(v, last):
        return False
    return not any(_same_price(v, c) for d, c in bars if d < oldest_ok)


def _call_quietly(fn, *args):
    """取得関数を呼ぶ。無い・失敗したら None（前日比を「―」にするだけで、ページは止めない）。"""
    if fn is None:
        return None
    try:
        return fn(*args)
    except Exception as e:
        print(f"  ⚠️ 前日終値の別の取り方に失敗: {e}")
        return None


def choose_prev_close(symbol, bars, trading_days=None, now_local=None,
                      fetch_yahoo_prev=None, fetch_session_close=None):
    """日足から (最新値, 前の取引日の終値 または None, 取り方) を決める。異なる値が2つ無ければ None。

    bars: [(日付, 終値), ...] 古い順・NaN を落とした日足（日付は取引所の時間帯）
    trading_days: Yahoo の取引日の一覧（無ければ None）
    now_local: いまの時刻（取引所の時間帯）。先物の夜間セッションの判定に使う
    fetch_yahoo_prev(): Yahoo 自身の前日終値（チャートの付帯情報）。必要なときだけ呼ぶ
    fetch_session_close(day): 先物の day の米東部17時の最後の値（1時間足）。必要なときだけ呼ぶ
    取り方: "daily"（日足のまま＝ふだん）／"yahoo-prev"／"session-close"／"unknown"（出さない）
    """
    pair = _last_two_distinct_dated(bars)
    if pair is None:
        return None
    (last_day, last), (prev_day, prev) = pair

    # 原因②: 先物の夜間セッション（月〜木の米東部18時以降で、最新の足が今日の日付）＝今日の清算値が日足に無い
    if (_is_cme_futures(symbol) and now_local is not None and now_local.hour >= 18
            and now_local.weekday() <= 3 and last_day == now_local.date()):
        v = _call_quietly(fetch_yahoo_prev)
        if _usable_alt_prev(v, bars, last, oldest_ok=last_day):
            return last, float(v), "yahoo-prev"
        v = _call_quietly(fetch_session_close, last_day)
        if _usable_alt_prev(v, bars, last, oldest_ok=last_day):
            return last, float(v), "session-close"
        return last, None, "unknown"

    # ふだん: 日足の直前の値が「前の取引日」の終値ならそのまま（追加の通信なし）
    always_open = _is_24h_symbol(symbol)
    expected = _expected_prev_day(last_day, trading_days, always_open)
    if expected <= prev_day < last_day:
        return last, prev, "daily"

    # 原因①: 前の取引日の足が抜けている → Yahoo 自身の前日終値。取引日の一覧があれば抜けは本物＝
    #    直前の値（2日以上前）と同じなら使わない。一覧が無いときは祝日かもしれないので直前の値と同じなら可
    oldest_ok = expected if (always_open or trading_days) else prev_day
    v = _call_quietly(fetch_yahoo_prev)
    if _usable_alt_prev(v, bars, last, oldest_ok=oldest_ok):
        return last, float(v), "yahoo-prev"
    return last, None, "unknown"


_PREV_HOW_LABEL = {
    "yahoo-prev": "日足に前の取引日の終値が無い → Yahoo の前日終値を使用",
    "session-close": "先物の夜間セッション中で当日の清算値が日足に無い → 米東部17時の最後の値（1時間足）を使用",
    "unknown": "前の取引日の終値が取れない → 前日比は出さない（―）",
}


def _yahoo_prev_close(symbol):
    """Yahoo 自身の前日終値（チャート API の付帯情報 chartPreviousClose・range=1d）。"""
    u = ("https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(symbol)
         + "?range=1d&interval=1d")
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
    meta = json.load(urllib.request.urlopen(req, timeout=15))["chart"]["result"][0]["meta"]
    return meta.get("chartPreviousClose") or meta.get("previousClose")


def _session_close_from_hourly(hourly, day):
    """1時間足 [(時刻, 終値), ...] から day の米東部16時の足の終値（＝17時の最後の値）。無ければ None。純関数。"""
    vals = [c for ts, c in hourly if ts.date() == day and ts.hour == CME_SESSION_LAST_HOUR]
    return vals[-1] if vals else None


def _cme_session_close(symbol, day):
    h = yf.Ticker(symbol).history(period="5d", interval="1h")
    closes = h["Close"].dropna() if not h.empty else []
    return _session_close_from_hourly([(ts, float(c)) for ts, c in closes.items()], day)


def _trading_days_from_meta(meta):
    """yfinance の history_metadata の tradingPeriods（取引日ごとの表）から取引日の一覧。取れなければ None。"""
    try:
        idx = getattr((meta or {}).get("tradingPeriods"), "index", None)
        if idx is None or len(idx) == 0:
            return None
        return sorted({ts.date() for ts in idx})
    except Exception:
        return None


def get_price(ticker_symbol):
    """直近値・前の取引日の終値・前日比(%) を取得。前の取引日の終値が決められなければ (直近値, None, None)。
    短期間 period では yfinance が 0〜1 行しか返さないことがある（特に ^N225 等の
    アジア指数 / 市場クローズ直後）。空なら段階的に期間を広げてリトライする。
    前の終値の選び方は choose_prev_close（2026-11-05 の2日前比の事故の対策）。
    """
    last_err = None
    for period in ("5d", "1mo"):
        try:
            t = yf.Ticker(ticker_symbol)
            hist = t.history(period=period)
            # NaN を落としてから判定
            closes = hist["Close"].dropna() if not hist.empty else None
            if closes is None or closes.empty:
                continue
            bars = [(ts.date(), float(c)) for ts, c in closes.items()]
            tz = getattr(closes.index, "tz", None)
            now_local = datetime.now(timezone.utc).astimezone(tz) if tz is not None else None
            picked = choose_prev_close(
                ticker_symbol, bars,
                trading_days=_trading_days_from_meta(getattr(t, "history_metadata", None)),
                now_local=now_local,
                fetch_yahoo_prev=lambda: _yahoo_prev_close(ticker_symbol),
                fetch_session_close=lambda day: _cme_session_close(ticker_symbol, day))
            if picked is None:
                continue
            last, prev, how = picked
            if how != "daily":
                print(f"  ↪ {ticker_symbol}: {_PREV_HOW_LABEL[how]}（前の終値={prev}）")
            if not prev:
                return last, None, None
            return last, prev, (last - prev) / prev * 100
        except Exception as e:
            last_err = e
            continue
    if last_err:
        print(f"  ⚠️ get_price({ticker_symbol}) 全期間で取得失敗: {last_err}")
    return None, None, None

def get_historical_monthly(ticker, start="1975-01-01"):
    """年次の歴史的価格データを取得（軽量化のため年次に集約）"""
    try:
        t = yf.Ticker(ticker)
        hist = t.history(start=start)
        if hist.empty:
            return [], []
        # 年次データ（各年末の終値）に集約 → 約50点で軽量
        yearly = hist["Close"].resample("YE").last().dropna()
        dates  = [d.strftime("%Y") for d in yearly.index]
        prices = [round(float(v), 2) for v in yearly.values]
        return dates, prices
    except Exception:
        return [], []


def load_historical_long(path):
    """150年チャート用の静的過去データ（historical-long.json）を読む。
    build_historical_long.py がローカルで一度だけ焼き込んだもの。無ければ None
    （その場合は従来どおり Yahoo 1975〜のみで描画＝後方互換）"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if data.get("series") and data.get("asof_year"):
            return data
    except Exception as e:
        print(f"  ⚠️ historical-long.json 読込失敗: {e}")
    return None


def merge_historical(long_data, key, recent_dates, recent_prices):
    """焼き込み済み過去データに Yahoo の直近年を接ぎ足す。
    asof_year 以前は焼き込みが真実（毎日再取得しない）。それより後の年だけ追加"""
    series = long_data["series"].get(key)
    if not series:
        return recent_dates, recent_prices
    asof = long_data["asof_year"]
    dates = list(series["dates"])
    prices = list(series["prices"])
    for d, p in zip(recent_dates, recent_prices):
        try:
            year = int(d)
        except (TypeError, ValueError):
            continue
        if year > asof:
            dates.append(d)
            prices.append(p)
    return dates, prices

def get_touraku_ratio():
    """騰落レシオ（25日）を取得する。東証プライム全銘柄の値上がり/値下がりを25日分集計して算出。

    ⚠️ 2026-08-22 根本修正した（診断は SESSION_HANDOFF 既存欠陥Aの調査）:
      - nikkei225jp.com はページ構造が変わり、25日騰落レシオの数値はサーバー側HTMLに存在しない
        （値は /_data/_nfsDATA/DAY/daily2year.json をクライアントJSで読んで描画している）。
        そのURLは同サイトの robots.txt が User-agent:* に対し明示的に Disallow: /_data/ にしている
        （例外は無関係なXML2件のみ）ため、自動巡回では取りに行かない＝この一次ソースは基本失敗する。
      - 旧フォールバック（TOPIX ETF 1306.T の日次騰落"日数"を騰落"銘柄数"の代わりに使う近似）は
        指標としての種類が違う（単一銘柄の時系列自己相関 ≠ 全市場の値上がり/値下がり銘柄数の断面比）。
        実測でも別物と分かった：同日の真値（116.8%＝適正）に対し、この近似は177.8%（過熱）を出し、
        投資判断の色（🟢適正→🔴過熱）ごと反転させていた＝削除済み。
      - 🔁 2026-11-20 フォールバックを J-Quants から Yahoo の日足に替えた（J-Quants の案内で、データや分析結果を
        サイトで第三者に見せること・続けて配信することは ×＝弁護士の相談メモ⑪ の A）。touraku-history.json は
        jp-highs.yml（build_jp_highs.py）が東証の全銘柄の日足のうちプライムの銘柄で上げ下げを数えて書く。
        読むのは build_touraku_history.load_points だけ＝旧版の J-Quants の数のファイルは空として扱う
        （置き換わるまでは「取得不可」になり、J-Quants から来た値は出ない）。
    """
    try:
        url = "https://nikkei225jp.com/data/touraku.php"
        req = urllib.request.Request(url, headers={"User-Agent": "MarketWatch/1.0"})
        with urllib.request.urlopen(req, timeout=10) as res:
            page_html = res.read().decode("utf-8", errors="replace")
        # テーブルから騰落レシオ（25日）を抽出（現状のページ構造ではまず一致しない＝上記の注記参照。
        # サイト側が将来サーバーレンダリングに戻した場合に備えて残す）
        import re
        m = re.search(r'25日[^<]*</t[dh]>\s*<td[^>]*>\s*([\d.]+)', page_html)
        if m:
            val = float(m.group(1))
            print(f"  騰落レシオ(Web): {val}")
            return val
    except Exception as e:
        print(f"  騰落レシオWeb取得失敗（想定内・下でYahooの日足の集計にフォールバック）: {e}")

    # Yahoo の日足で数えた日次履歴（jp-highs.yml の build_jp_highs.py が書く）から算出
    try:
        hist_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "touraku-history.json")
        points = _touraku_load_points(hist_path)
        val = _touraku_ratio25(points)
        if val is not None:
            print(f"  騰落レシオ(Yahooの日足の集計): {val}")
            return val
        print(f"  騰落レシオ: touraku-history.json の点数が窓(25日)に未達・または旧版（J-Quants）の数で読まない "
              f"({len(points)}点)")
    except Exception as e:
        print(f"  騰落レシオ: touraku-history.json 読み込み失敗: {e}")

    return None


_TOURAKU_ICON = {
    "過熱圏": "😢", "買われすぎ": "😐", "通常": "😊", "売られすぎ": "😐", "底値圏": "😊",
}
_TOURAKU_COMMENT = {
    "過熱圏": "市場は過熱状態です。短期的な調整（下落）に警戒が必要です。",
    "買われすぎ": "やや買われすぎの水準。利益確定売りが出やすい局面です。",
    "通常": "通常の範囲内。市場は安定しています。",
    "売られすぎ": "やや売られすぎの水準。反発のきっかけ待ちです。",
    "底値圏": "歴史的な底値圏です。長期投資家にとっては買いのチャンスかもしれません。",
}


def analyze_touraku(ratio):
    """騰落レシオの水準を分析してコメントを返す。

    ⚠️ 2026-08-22：閾値の単一の真実を build_health_history.ZONES["touraku_ratio"] へ移設した
    （数値は移設前と同一＝表示挙動は変えていない。他の4系列と同じ「複製しない」方針に揃えた）。
    """
    if ratio is None:
        return "N/A", "#6e7781", "😐", "データを取得できませんでした。"
    color, label = classify_zone("touraku_ratio", ratio)
    icon = _TOURAKU_ICON[label]
    comment = f"騰落レシオ {ratio:.0f}%：{_TOURAKU_COMMENT[label]}"
    return label, color, icon, comment


def fmt_price(val, decimals=2, prefix="", suffix=""):
    if val is None:
        return "N/A"
    return f"{prefix}{val:,.{decimals}f}{suffix}"

def fmt_change(pct):
    if pct is None:
        return ""
    sign = "▲" if pct >= 0 else "▼"
    cls  = "up" if pct >= 0 else "down"
    icon = "😊" if pct > 0 else "😢"
    return f'<span class="{cls} price-change">{icon}{sign}{abs(pct):.2f}%</span>'

def sentiment(changes):
    ups   = sum(1 for c in changes if c and c > 0)
    downs = sum(1 for c in changes if c and c < 0)
    if ups > downs:
        return "やや強気", "#238636", "😊"
    elif downs > ups:
        return "やや弱気", "#da3633", "😢"
    return "中立", "#9e6a03", "😐"

# ─────────────────────────────────────────
# NewsAPI.org ニュース取得
# ─────────────────────────────────────────
NEWS_CATEGORIES = {
    "top":       ["stock market finance economy today"],
    "stocks":    ["stock market Wall Street equities shares"],
    "fx":        ["forex dollar yen currency exchange rate"],
    "commodity": ["oil gold commodity WTI crude precious metals"],
    "crypto":    ["bitcoin ethereum crypto blockchain BTC ETH"],
}

# カテゴリ毎のyfinanceティッカー（news属性がある銘柄）
YF_NEWS_TICKERS = {
    "top":       ["^GSPC", "^N225", "^DJI"],       # 主要株価指数
    "stocks":    ["^GSPC", "^N225", "AAPL", "MSFT"],
    "fx":        ["JPY=X", "EURUSD=X", "EURJPY=X"],
    "commodity": ["GC=F", "CL=F", "SI=F"],          # 金/原油/銀
    "crypto":    ["BTC-USD", "ETH-USD"],
}

# ─────────────────────────────────────────
# 影響度スコアリング（マーケットを動かすTOP3用）
# 全カテゴリのニュースから「市場へのインパクトが大きい」記事を選別
# ─────────────────────────────────────────
IMPACT_KEYWORDS = {
    # 中央銀行・金融政策（最高重要度）
    "fomc": 10, "frb": 10, "federal reserve": 10, "powell": 9, "パウエル": 9,
    "rate hike": 10, "rate cut": 10, "interest rate": 7, "monetary policy": 7,
    "利上げ": 10, "利下げ": 10, "政策金利": 9, "金融政策": 7,
    "boj": 10, "bank of japan": 10, "日銀": 10, "ueda": 8, "上田": 8,
    "ecb": 8, "lagarde": 7, "ラガルド": 7,
    "yield curve": 6, "イールドカーブ": 6,

    # 主要経済指標
    "jobs report": 9, "nonfarm": 9, "nfp": 9, "雇用統計": 9,
    "unemployment": 7, "失業率": 8, "employment": 6,
    "cpi": 9, "inflation": 7, "消費者物価": 9, "インフレ": 6,
    "gdp": 8, "pce": 8, "ppi": 6, "ism": 6, "pmi": 6,
    "retail sales": 5, "小売売上": 5,

    # 為替介入・通貨
    "intervention": 10, "為替介入": 10, "介入": 7,
    "財務省": 6, "神田": 7, "三村": 7, "片山": 7, "kanda": 7, "mimura": 7, "katayama": 7,

    # 地政学・大事件
    "war": 8, "戦争": 8, "ukraine": 6, "ウクライナ": 6,
    "middle east": 7, "中東": 7, "iran": 7, "イラン": 7,
    "russia": 6, "ロシア": 6, "israel": 6, "イスラエル": 6,
    "north korea": 7, "北朝鮮": 7, "taiwan": 6, "台湾": 6, "china": 5, "中国": 5,

    # 政治・関税
    "trump": 6, "トランプ": 6, "tariff": 8, "関税": 8,
    "election": 5, "選挙": 5, "sanction": 7, "制裁": 7,

    # 大手企業・決算（個別株名は重みを抑え、決算サプライズ系を相対的に浮上させる）
    "earnings": 4, "決算": 4, "guidance": 5,
    "nvidia": 3, "apple": 3, "microsoft": 3, "meta": 3,
    "tesla": 3, "テスラ": 3, "amazon": 3, "google": 3, "alphabet": 3,

    # 急騰・急落
    "crash": 9, "plunge": 8, "tumble": 7, "sell-off": 7, "selloff": 7,
    "暴落": 9, "急落": 8,
    "surge": 6, "rally": 5, "soar": 6, "急騰": 7, "急上昇": 6,
    "record high": 6, "最高値": 7, "all-time high": 7,

    # 信用・債券・リセッション
    "downgrade": 8, "格下げ": 8, "default": 9, "デフォルト": 9,
    "recession": 8, "景気後退": 8, "リセッション": 8,
    "treasury yield": 5, "国債": 4, "債券": 4,
    "bubble": 6, "バブル": 6,

    # OPEC・原油
    "opec": 6, "supply cut": 6, "減産": 6,
}

# ─────────────────────────────────────────
# ニュース品質向上：追加スコアボーナス
# 「具体性のある記事」「サプライズ・速報」「確定事項」を浮上させる
# ─────────────────────────────────────────
import re as _re_for_impact
IMPACT_BONUS_PATTERNS = [
    # サプライズ・想定外（市場が動く要素）
    (_re_for_impact.compile(r"予想外|想定外|サプライズ|surprise|unexpected|shock|ショック", _re_for_impact.IGNORECASE), 5),
    # 速報・確定事項（観測より結果を優先）
    (_re_for_impact.compile(r"速報|breaking|flash|決定|発表|引下げ|引上げ|cut|hike|raise|signed", _re_for_impact.IGNORECASE), 3),
    # 数字含み（具体性 — %, 円, ドル, bp, 億, 兆 など）
    (_re_for_impact.compile(r"\d+\.?\d*\s*(%|％|円|ドル|\$|¥|bp|bps|億|兆|万|million|billion)", _re_for_impact.IGNORECASE), 3),
    # 銘柄羅列・「動き手」系の薄い記事を抑制
    (_re_for_impact.compile(r"stocks?\s*(movers?|to\s+watch|moving|on\s+the\s+move)|today.?s\s*(gainers|losers|movers)|premarket\s+movers|動き手|値動きの大きい|動く銘柄|gainers\s+and\s+losers", _re_for_impact.IGNORECASE), -5),
]

# 5個以上のカンマ・読点区切り＝銘柄羅列とみなして減点
_LIST_TITLE_RE = _re_for_impact.compile(r"[,、，]")

# ─────────────────────────────────────────
# 日本語高品質 RSS ソース（TOP3候補プールに追加）
# ─────────────────────────────────────────
RSS_FEEDS = [
    ("Bloomberg Markets", "https://feeds.bloomberg.com/markets/news.rss"),
    # 2026-06-28 旧 assets.wor.jp のロイターRSFが死亡(0件・サイレント)→ Google News経由で jp.reuters.com を
    #   直接狙い、日本語のロイター記事を復活（翻訳不要・質の高い日本語ソース）。
    #   🔁 2026-12-21 jp.reuters.com は Google News で0件になった→ site:reuters.com に（日本語記事はこちらのアドレス）。
    ("ロイター日本",       "https://news.google.com/rss/search?q=site:reuters.com+when:3d&hl=ja&gl=JP&ceid=JP:ja"),
    # ⛔ NHK経済（2026-12-21 削除）＝NHK側のRSSが 2026-08-08 で凍結（12/21 実測: HTTP 200・86件だが最新は 8/8＝約135日前）。
    #    ティッカーは 8/18 に同じ理由で削除済み（build_news_ticker.py の FEEDS のコメント）。古い記事は鮮度で落ちるだけで無駄な取得だった。
    ("東洋経済オンライン",  "https://toyokeizai.net/list/feed/rss"),
]


_HTML_TAG_RE = _re_for_impact.compile(r"<[^>]+>")

def _strip_html(text):
    if not text:
        return ""
    return _HTML_TAG_RE.sub("", str(text)).strip()


def fetch_rss_articles(source_name, url):
    """RSS フィードから記事を NewsAPI 互換形式で取得"""
    try:
        import feedparser
    except ImportError:
        print(f"⚠️ feedparser 未インストール、RSS スキップ ({source_name})")
        return []
    articles = []
    try:
        feed = feedparser.parse(url, request_headers={"User-Agent": "Mozilla/5.0 marketwatch-jp/1.0"})
        for entry in (feed.entries or [])[:20]:
            title = _strip_html(entry.get("title", ""))
            if not title:
                continue
            articles.append({
                "title": title,
                "description": _strip_html(entry.get("summary", ""))[:300],
                "url": entry.get("link", "") or "",
                "publishedAt": entry.get("published", "") or entry.get("updated", "") or "",
                "source": {"name": source_name},
                "_is_rss": True,  # curated 高品質ソースのマーカー（スコアボーナス用）
            })
    except Exception as e:
        print(f"⚠️ RSS 取得エラー ({source_name}): {e}")
    return articles


def score_article_with_bonuses(article):
    """既存 score_article にボーナスを加算した強化版スコア。
    - キーワード由来のサプライズ・速報・数字ボーナス
    - 銘柄羅列リスト型見出しは減点
    - curated 高品質ソース（RSS_FEEDS）にはベース +5 を付与
    """
    base = score_article(article)
    title = article.get("title", "") or ""
    text = title + " " + (article.get("description", "") or "")
    for pattern, bonus in IMPACT_BONUS_PATTERNS:
        if pattern.search(text):
            base += bonus
    # タイトルに 5 個以上のカンマ・読点 → 銘柄羅列とみなして減点
    if len(_LIST_TITLE_RE.findall(title)) >= 5:
        base -= 5
    # curated RSS ソース優遇（マーケット影響度の高い厳選ソース）
    if article.get("_is_rss"):
        base += 5
    return base


def score_article(article):
    """記事の影響度スコアを計算（タイトル+概要のキーワードマッチ）"""
    text = ((article.get("title", "") or "") + " " +
            (article.get("description", "") or "")).lower()
    if not text.strip():
        return 0
    score = 0
    for kw, weight in IMPACT_KEYWORDS.items():
        if kw in text:
            score += weight
    return score


def hours_since_published(iso_str):
    """ISO 8601文字列から経過時間（hour）を返す。パース失敗時はNone。"""
    if not iso_str:
        return None
    s = iso_str.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except Exception:
        # 日付のみの形式（YYYY-MM-DD）にフォールバック
        try:
            dt = datetime.fromisoformat(s[:10]).replace(tzinfo=timezone.utc)
        except Exception:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    age = (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
    return max(0.0, age)


def score_article_with_recency(article):
    """影響度スコア（ボーナス込み）× 時間減衰。
    24h以内はほぼ満点、36hで半減、72hで1/4。古い記事がTOP固定されるのを防ぐ。
    ボーナス：サプライズ語 / 速報・確定語 / 数字含みの記事を加点。
    """
    base = score_article_with_bonuses(article)
    if base <= 0:
        return 0.0
    hrs = hours_since_published(article.get("publishedAt", ""))
    if hrs is None:
        # 時刻不明は控えめに扱う（新鮮さ不明 → 24h相当として減衰）
        hrs = 24.0
    # 半減期36h の指数減衰
    decay = 0.5 ** (hrs / 36.0)
    return base * decay


def _get_source_name(article):
    """記事の source 名を安全に取得する。
    yfinance は str、NewsAPI/RSS は dict 形式で source を持つので両方に対応。
    """
    src = article.get("source")
    if isinstance(src, dict):
        return src.get("name") or "unknown"
    if isinstance(src, str) and src:
        return src
    return "unknown"


def select_top_diverse(pool, n=3, source_cap=2, sim_threshold=0.7):
    """スコア順に並んだ pool から、ソース多様性と類似タイトル除外を考慮して n 件選ぶ。
    - source_cap: 同一ソースから採用する最大件数
    - sim_threshold: タイトル類似度（SequenceMatcher ratio）。これ以上は同一とみなして除外
    """
    from difflib import SequenceMatcher
    selected = []
    source_count = {}
    for a in pool:
        if len(selected) >= n:
            break
        title = a.get("title", "")
        if not title:
            continue
        src = _get_source_name(a)
        if source_count.get(src, 0) >= source_cap:
            continue
        # 既選択との類似度チェック
        too_similar = False
        for s in selected:
            ratio = SequenceMatcher(None, title, s.get("title", "")).ratio()
            if ratio >= sim_threshold:
                too_similar = True
                break
        if too_similar:
            continue
        selected.append(a)
        source_count[src] = source_count.get(src, 0) + 1
    return selected


def fetch_yf_news_for_category(tickers):
    """yfinance.Ticker(X).news を複数銘柄から集約して取得"""
    articles = []
    for sym in tickers:
        try:
            news = yf.Ticker(sym).news or []
        except Exception as e:
            print(f"⚠️ yfinance news取得エラー ({sym}): {e}")
            continue
        for n in news:
            # yfinanceのnews形式に対応（新旧両方サポート）
            content = n.get("content", n)  # 新形式は content キーにネスト
            title = content.get("title", "") or n.get("title", "")
            if not title:
                continue
            # URL抽出（新旧両対応）
            url = ""
            if isinstance(content.get("canonicalUrl"), dict):
                url = content["canonicalUrl"].get("url", "")
            elif isinstance(content.get("clickThroughUrl"), dict):
                url = content["clickThroughUrl"].get("url", "")
            url = url or n.get("link", "") or "#"
            # 発行日時（UNIXタイムスタンプ or ISO形式）— 時刻まで保持して鮮度判定に使う
            pub = ""
            if "pubDate" in content:
                pub = content["pubDate"]  # ISO形式（時刻付き）
            elif "providerPublishTime" in n:
                pub = datetime.fromtimestamp(n["providerPublishTime"], tz=timezone.utc).isoformat()
            # ソース名
            source = ""
            if isinstance(content.get("provider"), dict):
                source = content["provider"].get("displayName", "")
            source = source or n.get("publisher", "Yahoo Finance")

            articles.append({
                "title": title,
                "description": content.get("summary", "") or n.get("summary", ""),
                "source": source,
                "url": url,
                "publishedAt": pub,
            })
    return articles


def fetch_newsapi_articles(api_key, q, lang, from_date):
    """NewsAPI.org から記事を取得（フォールバック用）"""
    params = urllib.parse.urlencode({
        "q": q, "language": lang, "sortBy": "publishedAt",
        "from": from_date, "pageSize": 10, "apiKey": api_key,
    })
    url = f"https://newsapi.org/v2/everything?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": "MarketWatch/1.0"})
    with urllib.request.urlopen(req, timeout=10) as res:
        data = json.loads(res.read())
        return [{
            "title": a.get("title", ""),
            "description": a.get("description", "") or "",
            "source": a.get("source", {}).get("name", ""),
            "url": a.get("url", "#"),
            "publishedAt": a.get("publishedAt", ""),  # ISO形式（時刻まで）
        } for a in data.get("articles", [])]


# ─────────────────────────────────────────
# AI（Gemini）でニュースに「日本人投資家視点」コメントを 1〜2 文生成
# ─────────────────────────────────────────
_GEMINI_NEWS_PROMPT = """以下のマーケットニュースの見出しと説明を読み、日本人個人投資家にとっての意味を1〜2文（合計 80 字以内）で簡潔に解説してください。

カテゴリ: {category}
見出し: {title}
説明: {description}

【ルール】
- 1〜2 文、合計 80 字以内
- 「〜の可能性」「〜要注意」など慎重表現
- 日本人投資家視点（NISA・為替・日本株への波及）を意識
- 出力はコメント文のみ。前置きや見出しは不要"""

_CAT_LABEL = {"top": "マーケット全体", "stocks": "株式", "fx": "為替",
              "commodity": "コモディティ", "crypto": "暗号資産"}


def generate_news_comments_batch(articles, api_key):
    """複数記事を 1 回の Gemini コールでまとめてコメント生成（rate limit 回避）。
    返り値: {index: comment文字列} の dict（インデックスは articles の順序）"""
    if not api_key or not articles:
        return {}
    try:
        import google.generativeai as genai
    except ImportError:
        return {}
    genai.configure(api_key=api_key)

    items = []
    for i, a in enumerate(articles, 1):
        title = (a.get("title") or "")[:180]
        desc = (a.get("description") or "")[:250]
        cat = a.get("_source_cat", "")
        cat_label = _CAT_LABEL.get(cat, cat) if cat else ""
        items.append(f"{i}. [{cat_label}] {title}\n   説明: {desc}")

    prompt = f"""あなたは日本人個人投資家向けのマーケットアナリストです。以下の {len(articles)} 件のニュース見出しと説明を読み、それぞれに対して日本人個人投資家視点のコメントを 1〜2 文（80 字以内）で生成してください。

【ニュース一覧】
{chr(10).join(items)}

【出力フォーマット】（このフォーマットを厳守。JSON 配列のみ。前置き・```マーク・コードフェンス・余計な文字は禁止）
[
  {{"id": 1, "comment": "コメント本文"}},
  {{"id": 2, "comment": "コメント本文"}},
  ...
]

【ルール】
- 必ず {len(articles)} 件分のオブジェクトを返す
- 各 comment は 80 字以内
- 「〜の可能性」「〜要注意」など慎重表現
- 日本人投資家視点（NISA・為替・日本株への波及）
- JSON として valid であること"""

    # クォータが緩いモデルから順に試す（無料枠の RPD/RPM 違いを考慮）
    model_candidates = ("gemini-2.5-flash-lite", "gemini-2.5-flash")
    last_err = ""
    for model_name in model_candidates:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            text = (response.text or "").strip()
            text = re.sub(r"^```(?:json)?\s*", "", text)
            text = re.sub(r"\s*```\s*$", "", text)
            data = json.loads(text)
            result = {}
            for item in data:
                i = item.get("id")
                c = (item.get("comment") or "").strip()
                if isinstance(i, int) and 1 <= i <= len(articles) and c:
                    result[i - 1] = c.replace("\n", " ")[:200]
            if result:
                print(f"  ✅ batch コメント生成成功 ({model_name})")
                return result
        except Exception as e:
            last_err = f"{model_name}: {type(e).__name__}: {str(e)[:80]}"
            continue
    print(f"  ⚠️ batch コメント生成失敗（全モデル）: {last_err}")
    return {}


def generate_news_comment(title, description, category, api_key):
    """Gemini で 1〜2 文の投資家視点コメントを生成。失敗時は空文字"""
    if not api_key or not title:
        return ""
    try:
        import google.generativeai as genai
    except ImportError:
        return ""
    genai.configure(api_key=api_key)
    prompt = _GEMINI_NEWS_PROMPT.format(
        category=_CAT_LABEL.get(category, category),
        title=title[:200],
        description=(description or "")[:400],
    )
    last_err = ""
    for model_name in ("gemini-2.5-flash",):
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            text = (response.text or "").strip()
            if text:
                text = text.replace("\n", " ").replace("\r", "").strip()
                return text[:200]
        except Exception as e:
            last_err = f"{model_name}: {type(e).__name__}: {str(e)[:60]}"
            continue
    if last_err:
        print(f"    ⚠️ news comment 失敗: {last_err}")
    return ""


# ─────────────────────────────────────────
# AI（Gemini）でアセット別の地合い判定（強気度 / スコア / 根拠）
# 🆕 2026-09-23 アクション欄（積極買い/押し目買い準備/…）と「価格目線」を廃止（オーナー判断）。
#   特定資産の売買を勧める形になり、個別銘柄記事の「買い/売りを推奨しない」より踏み込んでいたため。
#   指示だけに頼らず、出力の根拠文も sanitize_ai_reason() で機械的に検査する。
# ─────────────────────────────────────────
_GEMINI_ASSET_PROMPT = """あなたは日本人個人投資家向けのマーケット・アナリストです。
以下の {asset_name} の現在価格と直近ニュースから、いまの相場の地合い（強気か弱気か）を判定してください。

【現在価格】{price}

【直近のニュース見出し】
{news}

【出力フォーマット】（厳守。プレーンテキストのみ。HTML/Markdown は使わない）
===強気度===
(以下から1つ：強気 / やや強気 / ニュートラル / やや弱気 / 弱気)
===スコア===
(-100 から +100 の整数。+100=超強気、0=中立、-100=超弱気)
===根拠===
(80字前後・2文以内。いまの相場の状態と、判定の元になったニュースの事実だけを書く)

【注意】
- ニュース内容に基づく（推測の上塗り禁止）
- 「〜の可能性」など慎重表現
- 売買の行動は書かない（買う・売る・押し目・利確・エントリー・検討する・推奨 などの言葉を使わない）
- 目標価格や「◯◯円で買い」のような価格目線は書かない
- 日本語のみ"""

# 根拠文のうち「売買の行動」を勧める文を見分ける。市場の描写（「売りが優勢」「買われた」）は残す。
_AI_ADVICE_RE = re.compile(
    r"押し目|買い(?:を|場|時|増|向か|姿勢|推奨|が妥当|たい)|売り(?:を検討|時|場|推奨|たい)"
    r"|利確|利益確定|エントリー|仕込|損切|ヘッジ|検討|推奨|おすすめ|狙[いう]|目標(?:株)?価格|スタンス|べき"
)


def sanitize_ai_reason(text):
    """AI の根拠文から、売買の行動を勧める文（。区切り）を落として返す。純関数。
    全文が該当すれば空文字（＝根拠欄を出さない）。"""
    out = []
    for sent in re.findall(r"[^。]+。?", (text or "").strip()):
        if sent.strip() and not _AI_ADVICE_RE.search(sent):
            out.append(sent.strip())
    return "".join(out)


def generate_asset_analysis(asset_name, price_str, news_titles, api_key):
    """Gemini でアセット別の投資判断を取得。dict を返す（失敗時は None）"""
    if not api_key:
        return None
    try:
        import google.generativeai as genai
    except ImportError:
        return None
    genai.configure(api_key=api_key)
    news_text = "\n".join([f"- {t[:120]}" for t in news_titles[:10]]) or "（直近の関連ニュースなし）"
    prompt = _GEMINI_ASSET_PROMPT.format(asset_name=asset_name, price=price_str, news=news_text)
    # クォータが緩いモデルから順に試す
    for model_name in ("gemini-2.5-flash-lite", "gemini-2.5-flash"):
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            text = (response.text or "").strip()
            if text:
                return _parse_asset_analysis(text)
        except Exception:
            continue
    return None


def _parse_asset_analysis(text):
    """Gemini プレーンテキスト出力を {sentiment, score, reason} に分解。
    アクション欄は 2026-09-23 に廃止＝モデルが出してきても捨てる。根拠は sanitize_ai_reason 済みで返す。"""
    result = {"sentiment": "ニュートラル", "score": 0, "reason": ""}
    current = None
    import re as _re
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if "===強気度===" in s:
            current = "sentiment"; continue
        if "===スコア===" in s:
            current = "score"; continue
        if "===アクション===" in s:
            current = None; continue
        if "===根拠===" in s:
            current = "reason"; continue
        if current == "sentiment":
            result["sentiment"] = s
        elif current == "score":
            try:
                m = _re.search(r"-?\d+", s)
                if m:
                    result["score"] = max(-100, min(100, int(m.group(0))))
            except Exception:
                pass
        elif current == "reason":
            result["reason"] += s
    result["reason"] = sanitize_ai_reason(result["reason"])
    return result


def fetch_news(api_key):
    """ニュース取得（yfinance優先 + NewsAPIフォールバック）

    - 各カテゴリ（stocks/fx/commodity/crypto）：最新3件
    - topカテゴリ：全カテゴリ統合 + 影響度×時間減衰スコア順 TOP3
      （36h半減期で古い記事がTOPに居座らないようにする）
    """
    # NewsAPI問い合わせ用の検索開始日（過去2日）— TOP選定では時間減衰でさらに鮮度を要求
    from_date = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%d")

    # ─── ① 各カテゴリで記事を収集（topは後で全統合から生成） ───
    raw_by_cat = {}
    for cat, queries in NEWS_CATEGORIES.items():
        if cat == "top":
            continue  # topは後で生成
        articles = []
        # yfinance
        yf_tickers = YF_NEWS_TICKERS.get(cat, [])
        try:
            articles.extend(fetch_yf_news_for_category(yf_tickers))
        except Exception as e:
            print(f"⚠️ yfinance news集約エラー ({cat}): {e}")
        # NewsAPI
        if api_key:
            for q in queries:
                try:
                    articles.extend(fetch_newsapi_articles(api_key, q, "en", from_date))
                except Exception as e:
                    print(f"⚠️ NewsAPI取得エラー ({cat}/{q}): {e}")
        # カテゴリ内で重複除去 + 日付降順
        seen = set()
        unique = []
        for a in articles:
            key = a.get("url") or a.get("title")
            if key and key not in seen and "[Removed]" not in a.get("title", ""):
                seen.add(key)
                unique.append(a)
        unique.sort(key=lambda x: x.get("publishedAt", ""), reverse=True)
        raw_by_cat[cat] = unique

    # ─── ② TOP候補プール：全カテゴリ + 高品質 RSS フィード ───
    # 古い高インパクト記事がTOPに張り付くのを防ぐため、半減期36hの指数減衰を適用。
    # さらに、48h以上前の記事はTOP候補から除外（生のインパクトが高くても）。
    MAX_AGE_HOURS = 48.0
    all_seen = set()
    pool = []

    # 既存カテゴリ記事から
    for cat, arts in raw_by_cat.items():
        for a in arts:
            key = a.get("url") or a.get("title")
            if not key or key in all_seen:
                continue
            all_seen.add(key)
            hrs = hours_since_published(a.get("publishedAt", ""))
            if hrs is not None and hrs > MAX_AGE_HOURS:
                continue
            a["_score"] = score_article_with_recency(a)
            a["_raw_score"] = score_article_with_bonuses(a)
            a["_age_h"] = hrs if hrs is not None else -1
            a["_source_cat"] = cat
            pool.append(a)

    # RSS フィードから（環境変数 USE_RSS_FEEDS=false で OFF にできる）
    if os.environ.get("USE_RSS_FEEDS", "true").lower() in ("1", "true", "yes"):
        rss_count = 0
        dead_feeds = []   # 2026-06-28 サイレント失敗の検知: 0件のフィードを記録（精度低下の主因だった）
        for name, url in RSS_FEEDS:
            raw_f = fetch_rss_articles(name, url)
            if not raw_f:
                dead_feeds.append(name)
            for a in raw_f:
                key = a.get("url") or a.get("title")
                if not key or key in all_seen:
                    continue
                all_seen.add(key)
                hrs = hours_since_published(a.get("publishedAt", ""))
                if hrs is not None and hrs > MAX_AGE_HOURS:
                    continue
                a["_score"] = score_article_with_recency(a)
                a["_raw_score"] = score_article_with_bonuses(a)
                a["_age_h"] = hrs if hrs is not None else -1
                a["_source_cat"] = "rss"
                pool.append(a)
                rss_count += 1
        print(f"  📡 RSS: {rss_count}件追加（候補プール合計 {len(pool)}件）")
        if dead_feeds:
            print(f"  🚨 RSSフィードが0件＝要確認(切れ/URL変更の可能性): {', '.join(dead_feeds)}")

    # 減衰後スコア降順 → 同点は新しい順
    pool.sort(key=lambda x: (x.get("_score", 0.0), x.get("publishedAt", "")), reverse=True)
    # 該当が3件未満なら、48h制限を解除して全件から再選定（フォールバック）
    if len(pool) < 3:
        pool = []
        all_seen.clear()
        for cat, arts in raw_by_cat.items():
            for a in arts:
                key = a.get("url") or a.get("title")
                if not key or key in all_seen:
                    continue
                all_seen.add(key)
                a["_score"] = score_article_with_recency(a)
                a["_raw_score"] = score_article_with_bonuses(a)
                a["_source_cat"] = cat
                pool.append(a)
        pool.sort(key=lambda x: (x.get("_score", 0.0), x.get("publishedAt", "")), reverse=True)

    # 多様性確保（ソース完全分散 + 類似タイトル除外）で TOP3 を選ぶ
    # source_cap=1: 同じソースの記事は1件まで → 3ソース完全分散を強制
    top_pool = select_top_diverse(pool, n=3, source_cap=1, sim_threshold=0.7)

    # ─── ③ 結果集計（各カテゴリTOP3 + topのTOP3） ───
    results = {}
    selected = []
    for cat in raw_by_cat:
        results[cat] = raw_by_cat[cat][:3]
        selected.extend(results[cat])
    results["top"] = top_pool
    selected.extend(top_pool)

    # ─── ④ 翻訳（同じdict参照は1回だけ翻訳されるよう id() で重複排除） ───
    import time as _time
    translated_ids = set()
    for a in selected:
        if id(a) in translated_ids:
            continue
        original = a.get("title", "")
        if not original:
            continue
        a["title"] = translate_to_ja(original)
        if a["title"] != original:
            print(f"  ✅ 翻訳: {original[:40]}... → {a['title'][:40]}...")
        translated_ids.add(id(a))
        _time.sleep(0.4)

    # デバッグログ
    print(f"  📊 TOP3スコア: {[a.get('_score', 0) for a in top_pool]}")

    # ─── ⑤ AI（Gemini）で各ニュースに投資家視点コメント生成（バッチ処理）───
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if gemini_key:
        # 表示対象記事を id() で重複排除して収集
        unique_articles = []
        seen = set()
        for cat, arts in results.items():
            for a in arts:
                if id(a) in seen:
                    continue
                seen.add(id(a))
                # _source_cat にカテゴリ情報を保持（プロンプト生成用）
                if "_source_cat" not in a:
                    a["_source_cat"] = cat
                unique_articles.append(a)
        print(f"  💡 Gemini で {len(unique_articles)} 件のニュースに投資家視点コメント生成中（1回のバッチ呼び出し）...")
        comments = generate_news_comments_batch(unique_articles, gemini_key)
        for idx, art in enumerate(unique_articles):
            if idx in comments and comments[idx]:
                art["ai_comment"] = comments[idx]
        print(f"  ✅ {len(comments)} / {len(unique_articles)} 件にコメント付与")
    else:
        print("  ℹ️ GEMINI_API_KEY 未設定、AI コメントはスキップ")

    return results


def build_annotations(asset_key, dates):
    """指定アセットに関するイベントのChart.jsアノテーションを生成"""
    anns = {}
    date_set = set(dates)
    for i, ev in enumerate(HISTORICAL_EVENTS):
        if asset_key not in ev["assets"]:
            continue
        # 年次データに含まれる年を探す（イベント日付の年以降の最初の年）
        ev_year = ev["date"][:4]
        target = next((d for d in dates if d >= ev_year), None)
        if target is None:
            continue
        key = f"ev{i}"
        anns[key] = {
            "type": "line",
            "xMin": target,
            "xMax": target,
            "borderColor": "rgba(255, 193, 7, 0.7)",
            "borderWidth": 1.5,
            "borderDash": [4, 3],
            "label": {
                "content": ev["label"],
                "display": False,
                "backgroundColor": "rgba(30,30,40,0.95)",
                "color": "#9a6700",
                "font": {"size": 11},
                "padding": 6,
                "position": "start",
            },
            "enter": {"label": {"display": True}},
            "leave": {"label": {"display": False}},
        }
    return anns

# ─────────────────────────────────────────
# ニュースセンチメント判定
# ─────────────────────────────────────────
_POS_WORDS = {
    "surge","soar","rally","gain","rise","jump","record","high","bull","boom",
    "optimis","recover","upbeat","breakout","profit","beat","strong","best",
    "上昇","急騰","高値","最高","好調","回復","強気","続伸","反発","突破","増益","黒字",
}
_NEG_WORDS = {
    "crash","plunge","drop","fall","slip","tumble","low","bear","recession",
    "fear","risk","warn","crisis","collapse","loss","miss","worst","sell-off",
    "selloff","concern","threat","hack","exploit","fraud","sanction","war","attack",
    "下落","急落","安値","最安","不調","弱気","暴落","続落","損失","赤字","破綻","懸念",
    "危機","脅威","制裁","攻撃","流出",
}

def classify_news_sentiment(title, description=""):
    """キーワードベースでポジ/ネガ/中立を判定。 (icon, css_class) を返す"""
    text = (title + " " + (description or "")).lower()
    pos = sum(1 for w in _POS_WORDS if w in text)
    neg = sum(1 for w in _NEG_WORDS if w in text)
    if pos > neg:
        return "😊", "sent-pos"
    elif neg > pos:
        return "😢", "sent-neg"
    return "😐", "sent-neu"

# ─────────────────────────────────────────
# HTML生成
# ─────────────────────────────────────────
def _format_pub_date(pub_str):
    """ISO 形式または RFC822 形式から YYYY-MM-DD を抽出"""
    if not pub_str:
        return ""
    # ISO 形式（"2026-05-15T...") はそのまま 10 文字
    if len(pub_str) >= 10 and pub_str[4] == "-" and pub_str[7] == "-":
        return pub_str[:10]
    # RFC822 形式 ("Sat, 16 May 2026 ...") は dateutil で解析
    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(pub_str).strftime("%Y-%m-%d")
    except Exception:
        return pub_str[:10]


def build_ai_analysis_section(nikkei_val=None, sp500_val=None, gold_val=None, btc_val=None,
                                stocks_news=None, commodity_news=None, crypto_news=None,
                                fc_ctx=None):
    """AI（Gemini）でアセット別投資判断を生成し HTML セクションを返す。
    GEMINI_API_KEY 未設定なら空文字。

    ⚠️ 根拠に使う見出しは「サイトのマーケットカードに表示しているニュース」と同一。
       まず検証済みブリーフィング（fundamental-context.json = fc_ctx）を
       briefing_card_items() 経由で取り、無いカテゴリだけ旧パイプライン
       （yfinance/NewsAPI/RSS の news.get(...)）にフォールバックする。
       2026-08-26 に旧パイプライン側の翻訳が壊れ、AI の根拠だけが
       「システムエラーのため内容が確認できません」になった事故の再発防止。"""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return ""

    # 2026-08-26: 翻訳バックエンド障害でエラーページ本文が見出しに混入した事故があるため、
    #   AI に渡す前に「エラー文らしいタイトル」を落とす（ゴミを渡すと根拠が
    #   「システムエラーのため内容が確認できません」になる＝実際に起きた）
    def _clean_titles(arts):
        return [t for t in (a.get("title", "") for a in (arts or [])[:CARD_NEWS_LIMIT])
                if t and not looks_like_error_text(t)]

    def _titles_for(cat, raw_news):
        """カテゴリの見出しリストと出所ラベルを返す。ブリーフィング優先・無ければ生パイプライン。"""
        items = briefing_card_items(fc_ctx, cat)   # 件数はカード表示と同じ CARD_NEWS_LIMIT
        titles = [(n.get("headline") or "").strip() for n in items]
        titles = [t for t in titles if t]
        if titles:
            return titles, "検証済みブリーフィング"
        return _clean_titles(raw_news), "生パイプライン(yf/NewsAPI/RSS)"

    stock_titles, stock_src = _titles_for("stocks", stocks_news)
    commodity_titles, commodity_src = _titles_for("commodity", commodity_news)
    crypto_titles, crypto_src = _titles_for("crypto", crypto_news)

    # 🆕 「表示ニュース」と「AI の根拠」が同じ材料かをログで確認できるようにする（2026-08-26）
    print("  🧭 AI 根拠ニュースの出所（カード表示と同一である必要あり）:")
    for cat, titles, src in (("stocks", stock_titles, stock_src),
                             ("commodity", commodity_titles, commodity_src),
                             ("crypto", crypto_titles, crypto_src)):
        mark = "✅" if src.startswith("検証済み") else "⚠️"
        print(f"    {mark} {cat:9s}: {len(titles)}件 ← {src}")
        for t in titles:
            print(f"         - {t[:70]}")
        if not titles:
            print("         （見出しゼロ＝AI には『関連ニュースなし』として渡る）")

    # 4 アセット
    assets = []
    if nikkei_val is not None:
        assets.append(("japan_stocks", "🇯🇵", "日本株（日経平均）", f"{nikkei_val:,.0f}円", stock_titles))
    if sp500_val is not None:
        assets.append(("us_stocks",    "🇺🇸", "米国株（S&P500）",   f"{sp500_val:,.2f}", stock_titles))
    if gold_val is not None:
        assets.append(("gold",         "🥇", "ゴールド",            f"${gold_val:,.0f}/oz", commodity_titles))
    if btc_val is not None:
        assets.append(("btc",          "🪙", "ビットコイン",        f"${btc_val:,.0f}", crypto_titles))

    print(f"  🤖 アセット別 AI 投資判断を生成中（{len(assets)} 件）...")
    import time as _time
    analyses = []
    for key, icon, name, price_str, titles in assets:
        result = generate_asset_analysis(name, price_str, titles, api_key)
        if result:
            analyses.append((key, icon, name, price_str, result))
            print(f"    ✅ {name}: {result.get('sentiment', '?')} / 根拠{len(result.get('reason', ''))}字")
        else:
            print(f"    ⚠️ {name}: 生成失敗（rate limit の可能性）")
        # Gemini 無料枠 15 RPM 対策で 4.5 秒間隔
        _time.sleep(4.5)
    if not analyses:
        return ""

    # HTML 生成
    # 🆕 2026-09-23 4列に並べるので見出しは短く（AI に渡す名前＝name は変えない）
    short_name = {"japan_stocks": "日経平均", "us_stocks": "S&amp;P500", "gold": "ゴールド", "btc": "ビットコイン"}
    cards = []
    for key, icon, name, price_str, a in analyses:
        reason = sanitize_ai_reason(a.get("reason", ""))
        reason_html = f'<div class="ai-reason"><strong>💡 根拠:</strong> {reason}</div>' if reason else ""
        score = a.get("score", 0)
        pct = max(0, min(100, (score + 100) / 2))
        sentiment = a.get("sentiment", "ニュートラル")
        # 色（弱気=赤、強気=緑、中立=橙）
        if "強気" in sentiment and "弱" not in sentiment:
            color = "#1a7f37"
        elif "弱気" in sentiment:
            color = "#cf222e"
        else:
            color = "#9a6700"
        cards.append(f'''
        <div class="ai-asset-card">
          <div class="ai-asset-header">
            <span class="ai-asset-icon">{icon}</span>
            <div class="ai-asset-name-wrap">
              <div class="ai-asset-name">{short_name.get(key, name)}</div>
              <div class="ai-asset-price">{price_str}</div>
            </div>
            <span class="ai-asset-sentiment" style="background:{color};color:#fff">{sentiment}</span>
          </div>
          <div class="ai-meter">
            <div class="ai-meter-track">
              <div class="ai-meter-dot" style="left:{pct:.0f}%;background:{color}"></div>
            </div>
            <div class="ai-meter-labels"><span>弱気</span><span>中立</span><span>強気</span></div>
          </div>
          {reason_html}
        </div>''')

    return f'''
  <!-- AI 投資判断（Gemini）。2026-09-23 アクション欄を廃止し4列に -->
  <section class="ai-analysis-section" id="ai">
    <p class="section-title">🤖 AI の見立て <span style="font-size:.7rem;color:#57606a;font-weight:500">（直近ニュースと価格から AI が地合いを判定。売買の推奨ではありません。投資判断は自己責任で）</span></p>
    <div class="ai-analysis-grid">
      {''.join(cards)}
    </div>
  </section>
'''


def build_news_html(articles, limit=3):
    """ニュース記事リストをHTML文字列に変換（センチメントアイコン + AI コメント付き）"""
    if not articles:
        return '<div class="news-empty">ニュースを取得できませんでした</div>'
    html = ""
    for a in articles[:limit]:
        source = _get_source_name(a)
        title = a.get("title", "").replace("{", "").replace("}", "")
        desc = a.get("description", "")
        url = a.get("url", "#")
        pub = _format_pub_date(a.get("publishedAt", ""))
        ai_comment = (a.get("ai_comment") or "").replace("{", "").replace("}", "")
        ai_html = f'<span class="news-ai">💡 {ai_comment}</span>' if ai_comment else ''
        icon, cls = classify_news_sentiment(title, desc)
        html += f'''<a class="news-item" href="{url}" target="_blank" rel="noopener">
          <span class="news-title"><span class="news-sent {cls}">{icon}</span> {title}</span>
          {ai_html}
          <span class="news-meta">{source} · {pub}</span>
        </a>'''
    return html


# ─────────────────────────────────────────
# VIX（恐怖指数）分析
# ─────────────────────────────────────────
def get_vix_history(days=90):
    """VIXの直近データを取得"""
    try:
        t = yf.Ticker("^VIX")
        hist = t.history(period=f"{days}d")
        if hist.empty:
            return [], []
        dates  = [d.strftime("%Y-%m-%d") for d in hist.index]
        prices = [round(float(v), 2) for v in hist["Close"].values]
        return dates, prices
    except Exception:
        return [], []

def analyze_vix(current, prev=None, hist_prices=None):
    """VIX値から市場の恐怖レベルを分析しコメントを生成"""
    if current is None:
        return "N/A", "#6e7781", "😐", "データを取得できませんでした。", ""

    # レベル判定
    if current < 12:
        level    = "極めて低い"
        color    = "#238636"
        icon     = "😊"
        mood     = "市場は非常に楽観的"
        warning  = "ただし、過度な楽観は相場の転換点を示唆することがあります。「みんなが安心しているときこそ注意」という格言もあります。"
    elif current < 20:
        level    = "平常"
        color    = "#1a7f37"
        icon     = "😊"
        mood     = "市場は落ち着いている"
        warning  = "通常の市場環境です。長期投資家にとっては安定した投資環境といえます。"
    elif current < 25:
        level    = "やや高い"
        color    = "#9a6700"
        icon     = "😐"
        mood     = "市場にやや緊張感あり"
        warning  = "不確実性が高まっています。ポートフォリオの分散やリスク管理を意識しましょう。"
    elif current < 30:
        level    = "高い"
        color    = "#bf3989"
        icon     = "😢"
        mood     = "市場は不安を感じている"
        warning  = "恐怖が広がっています。パニック売りは避け、冷静に判断することが大切です。逆張り投資家にとってはチャンスの兆しかもしれません。"
    elif current < 40:
        level    = "非常に高い"
        color    = "#cf222e"
        icon     = "😢"
        mood     = "市場は強い恐怖に包まれている"
        warning  = "歴史的に見て、VIXが30を超える局面は長くは続きません。パニックに乗らず、中長期の視点で判断しましょう。"
    else:
        level    = "パニック水準"
        color    = "#da3633"
        icon     = "😢"
        mood     = "市場は極度のパニック状態"
        warning  = "リーマンショックやコロナショック級の恐怖です。歴史的に、この水準からの反発は大きい傾向がありますが、下落がさらに続く可能性もあります。"

    # 前日比コメント
    trend = ""
    if prev is not None:
        diff = current - prev
        if diff > 2:
            trend = f"前日比 +{diff:.1f}pt と急上昇しており、恐怖が急速に広がっています。"
        elif diff > 0:
            trend = f"前日比 +{diff:.1f}pt とやや上昇。警戒感がじわじわ高まっています。"
        elif diff < -2:
            trend = f"前日比 {diff:.1f}pt と急低下。安心感が戻りつつあります。"
        elif diff < 0:
            trend = f"前日比 {diff:.1f}pt とやや低下。市場の緊張が和らいでいます。"
        else:
            trend = "前日とほぼ変わらず。様子見ムードです。"

    # 90日レンジ
    range_comment = ""
    if hist_prices and len(hist_prices) > 5:
        hi = max(hist_prices)
        lo = min(hist_prices)
        avg = sum(hist_prices) / len(hist_prices)
        range_comment = f"直近90日の範囲は {lo:.1f}〜{hi:.1f}（平均 {avg:.1f}）。"
        if current > avg * 1.3:
            range_comment += "平均を大きく上回っており、市場のストレスが高い状態です。"
        elif current < avg * 0.7:
            range_comment += "平均を大きく下回っており、市場は過度に楽観的な可能性があります。"
        else:
            range_comment += "平均的な水準で推移しています。"

    comment = f"VIXは現在 {current:.1f} で、恐怖レベルは「{level}」です。{mood}。{trend} {range_comment} {warning}"
    return level, color, icon, comment, mood


def build_vix_html(vix_val, vix_prev, vix_dates, vix_prices, now_jst):
    """VIX（恐怖指数）専用ページを生成"""
    time_str = now_jst.strftime("%Y年%#m月%#d日 %H:%M JST") if os.name == "nt" else now_jst.strftime("%Y年%-m月%-d日 %H:%M JST")

    level, color, icon, comment, mood = analyze_vix(vix_val, vix_prev, vix_prices)

    vix_display = f"{vix_val:.1f}" if vix_val is not None else "N/A"
    chg_html = ""
    if vix_val is not None and vix_prev is not None:
        diff = vix_val - vix_prev
        chg_pct = diff / vix_prev * 100
        sign = "+" if diff >= 0 else ""
        cls = "down" if diff >= 0 else "up"  # VIX上昇=ネガティブ
        chg_html = f'<span class="{cls}" style="font-size:1.1rem">{sign}{diff:.2f} ({sign}{chg_pct:.1f}%)</span>'

    # ゲージ位置の計算（0-80をゲージ範囲とする）
    gauge_pct = min(max((vix_val or 0) / 80 * 100, 0), 100)

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  {seo_head("vix.html", "恐怖指数（VIX）分析", "VIX指数（恐怖指数）の最新値・90日チャート・AIコメントを毎日更新。市場心理を読み解き、暴落の予兆や買い場のヒントを日本人投資家向けに分かりやすく解説します。")}
  {GA4_TAG}
  <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js" integrity="sha512-CQBWl4fJHWbryGE+Pc7UAxWMUMNMWzWxF4SQo9CgkJIN1kx6djDQZjh3Y8SZ1d+6I+1zze6Z7kHXO7q3UyZAWw==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/chartjs-plugin-annotation/3.0.1/chartjs-plugin-annotation.min.js" integrity="sha512-Hn1w6YiiFw6p6S2lXv6yKeqTk0PLVzeCwWY9n32beuPjQ5HLcvz5l2QsP+KilEr1ws37rCTw3bZpvfvVIeTh0Q==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
  <style>
    *{{margin:0;padding:0;box-sizing:border-box}}
    body{{font-family:'Noto Sans JP','Segoe UI','Hiragino Sans','Yu Gothic',sans-serif;background:#ffffff;color:#1f2328;min-height:100vh}}
    header{{background:linear-gradient(135deg,#f6f8fa,#ffffff);border-bottom:1px solid #d0d7de;padding:24px 32px}}
    .header-inner{{max-width:1200px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}}
    .header-title{{font-size:1.6rem;font-weight:700;background:linear-gradient(90deg,#cf222e,#bf3989);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
    .header-meta{{font-size:.85rem;color:#57606a}}
    .header-meta span{{color:#0969da;font-weight:600}}
    .back-link{{display:inline-flex;align-items:center;gap:6px;color:#0969da;text-decoration:none;font-size:.9rem;padding:8px 16px;border:1px solid #d0d7de;border-radius:8px;transition:background .2s}}
    .back-link:hover{{background:#f6f8fa}}
    main{{max-width:1200px;margin:0 auto;padding:32px 24px}}
    .vix-hero{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:16px;padding:32px;margin-bottom:28px;text-align:center}}
    .vix-value{{font-size:4rem;font-weight:800;color:{color};line-height:1.2}}
    .vix-change{{font-size:1rem;margin-top:4px}}
    .vix-level{{font-size:1.4rem;font-weight:700;color:{color};margin-top:8px}}
    .vix-mood{{font-size:.95rem;color:#57606a;margin-top:4px}}
    .gauge{{margin:24px auto 0;max-width:500px;height:18px;background:linear-gradient(90deg,#238636 0%,#1a7f37 20%,#9a6700 40%,#bf3989 60%,#cf222e 80%,#da3633 100%);border-radius:10px;position:relative}}
    .gauge-marker{{position:absolute;top:-6px;width:4px;height:30px;background:#fff;border-radius:2px;transform:translateX(-50%);box-shadow:0 0 8px rgba(255,255,255,0.5)}}
    .gauge-labels{{display:flex;justify-content:space-between;max-width:500px;margin:6px auto 0;font-size:.7rem;color:#57606a}}
    .analysis-box{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px;margin-bottom:24px}}
    .analysis-title{{font-size:1.1rem;font-weight:700;color:#1f2328;margin-bottom:12px;display:flex;align-items:center;gap:8px}}
    .analysis-text{{font-size:.92rem;color:#424a53;line-height:1.8}}
    .beginner-box{{margin-top:20px;background:#ddf4ff;border:1px solid #54aeff;border-radius:8px;padding:14px 18px;font-size:.82rem;color:#1f6feb;line-height:1.8}}
    .beginner-box::before{{content:"🔰 初心者メモ　";font-weight:700;color:#0969da}}
    .chart-section{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px;margin-bottom:24px}}
    .chart-title{{font-size:1rem;font-weight:700;color:#1f2328;margin-bottom:4px}}
    .chart-subtitle{{font-size:.78rem;color:#57606a;margin-bottom:16px}}
    .chart-wrap{{position:relative;height:300px}}
    .level-table{{width:100%;border-collapse:collapse;margin-top:16px;font-size:.85rem}}
    .level-table th{{text-align:left;padding:8px 12px;border-bottom:2px solid #d0d7de;color:#57606a}}
    .level-table td{{padding:8px 12px;border-bottom:1px solid #d0d7de}}
    .level-table tr:hover td{{background:#ffffff}}
    .level-dot{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}}
    footer{{background:#f6f8fa;border-top:1px solid #d0d7de;padding:20px 32px;text-align:center;font-size:.78rem;color:#6e7781}}
    footer a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
  .nav-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 28px}}
  .nav-btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;font-size:.95rem;font-weight:600;transition:all .2s;min-width:170px}}
  .nav-btn:hover{{border-color:#0969da;color:#0969da}}
  .nav-btn.current{{background:#1E3A6E;border-color:#1E3A6E;color:#fff}}
    @media(max-width:600px){{.header-inner{{flex-direction:column}}.vix-value{{font-size:3rem}}.nav-bar{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.nav-btn{{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}}}
  </style>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2552122294306014" crossorigin="anonymous"></script>
  <!-- A8.net広告タグはここに貼る予定 -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
{FRAME_STYLE_TAG}
</head>
<body>
<div id="reading-progress"></div>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;justify-content:center">🌙</button>
{brand_header("😱", "恐怖指数（VIX）", time_str)}
<main>

<nav class="nav-bar">
  <a class="nav-btn" href="index.html">🏠 トップページ</a>
  <a class="nav-btn" href="political-feed.html">🚨 政治発言ライブ</a>
  <a class="nav-btn" href="track-record.html">🧪 シグナル研究</a>
  <a class="nav-btn" href="calendar.html">📅 経済カレンダー</a>
  <a class="nav-btn" href="guides.html">📚 解説記事</a>
  <a class="nav-btn" href="guide-investment-books.html">📖 投資本</a>
  <a class="nav-btn" href="holdings.html">🏦 大量保有報告</a>
  <a class="nav-btn" href="market-health.html">🩺 市場健康度</a>
  <a class="nav-btn" href="hot-assets.html">🔥 出来高急増</a>
  <a class="nav-btn" href="charts.html">📈 150年チャート</a>
  <a class="nav-btn" href="youtube-summary.html">📺 YouTube要約</a>
</nav>

  <div class="vix-hero">
    <div class="vix-value">{vix_display}</div>
    <div class="vix-change">{chg_html}</div>
    <div class="vix-level">{icon} {level}</div>
    <div class="vix-mood">{mood}</div>
    <div class="gauge"><div class="gauge-marker" style="left:{gauge_pct}%"></div></div>
    <div class="gauge-labels"><span>安心</span><span>平常</span><span>警戒</span><span>恐怖</span><span>パニック</span></div>
  </div>

  <div style="text-align:center;margin:18px 0 24px">
    <a href="guide-vix.html" style="display:inline-block;padding:10px 22px;background:#0969da;border:1px solid #0969da;border-radius:8px;color:#fff;text-decoration:none;font-size:.92rem;font-weight:600">📚 VIX恐怖指数とは？読み方を初心者向けに解説 →</a>
  </div>

  <div class="analysis-box">
    <div class="analysis-title">📝 AIアナリスト・コメント</div>
    <div class="analysis-text">{comment}</div>
    <div class="beginner-box">
      VIX（Volatility Index）は「恐怖指数」とも呼ばれ、S&amp;P500のオプション価格から算出される「今後30日間の市場の変動予想」です。
      数値が高いほど「投資家が大きな値動きを予想＝不安」を意味します。
      一般に20以下は平常、30超は警戒、40超はパニックとされます。
      VIXが急上昇した局面は、歴史的に見ると中長期での「買い場」になることが多いですが、短期的にはさらに下落する可能性もあるため注意が必要です。
    </div>
  </div>

  <div class="chart-section">
    <div class="chart-title">VIX 直近90日チャート</div>
    <div class="chart-subtitle">日次終値</div>
    <div class="chart-wrap"><canvas id="chartVIX"></canvas></div>
  </div>

  <div class="analysis-box">
    <div class="analysis-title">📊 VIXレベル早見表</div>
    <table class="level-table">
      <thead><tr><th>レベル</th><th>VIX範囲</th><th>意味</th><th>投資家の行動指針</th></tr></thead>
      <tbody>
        <tr><td><span class="level-dot" style="background:#238636"></span>極めて低い</td><td>0〜12</td><td>過度な楽観</td><td>上昇トレンドだが過熱に注意。利確を検討</td></tr>
        <tr><td><span class="level-dot" style="background:#1a7f37"></span>平常</td><td>12〜20</td><td>安定した市場</td><td>通常の投資判断でOK。積立投資に最適</td></tr>
        <tr><td><span class="level-dot" style="background:#9a6700"></span>やや高い</td><td>20〜25</td><td>警戒感あり</td><td>リスク管理を意識。分散投資の確認を</td></tr>
        <tr><td><span class="level-dot" style="background:#bf3989"></span>高い</td><td>25〜30</td><td>不安拡大</td><td>パニック売りは禁物。冷静な判断を</td></tr>
        <tr><td><span class="level-dot" style="background:#cf222e"></span>非常に高い</td><td>30〜40</td><td>強い恐怖</td><td>逆張りのチャンスかも。ただし慎重に</td></tr>
        <tr><td><span class="level-dot" style="background:#da3633"></span>パニック</td><td>40超</td><td>極度のパニック</td><td>歴史的買い場の可能性。ただし底は誰にもわからない</td></tr>
      </tbody>
    </table>
  </div>

  <div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px 28px;margin-top:24px">
    <h2 style="font-size:1.2rem;color:#2C4F8F;margin:0 0 12px;border-bottom:1px solid #d0d7de;padding-bottom:8px">📘 VIX恐怖指数の見方・活用法</h2>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">VIX（恐怖指数）は、S&amp;P500のオプション価格から算出される「今後30日間の予想変動率」です。数字が大きいほど投資家が将来の値動きを大きく（＝不安に）見ている、という<strong>市場の“体温計”</strong>のような指標です。株価が急落する局面ではVIXが跳ね上がり、相場が落ち着くと低下します（株価とVIXは逆相関の傾向）。</p>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">このページの<strong>90日チャートと早見表</strong>は、次のように読むと実用的です。まず<strong>今のVIXがどの帯（平常/警戒/恐怖）にいるか</strong>を確認します。20以下なら平常運転、20〜30は警戒、30超は強い恐怖です。重要なのは“絶対水準”だけでなく<strong>「直近からの変化の速さ」</strong>。短期間でVIXが急騰したときほど、市場がパニックに傾いている合図になります。</p>
    <ul style="margin:6px 0 14px 22px;color:#424a53;font-size:.94rem;line-height:1.85">
      <li><strong>VIXが低い（〜15）</strong>：相場は静か。積立など淡々とした投資がしやすい一方、過度な楽観は反落の前触れになることも。</li>
      <li><strong>VIXが高い（30〜）</strong>：恐怖が支配。歴史的には“行き過ぎた恐怖”が買い場になったことも多いものの、<strong>どこが底かは誰にも分かりません</strong>。一度に動かず分割で、損切りラインを決めてから臨むのが鉄則です。</li>
      <li><strong>使い方の注意</strong>：VIXは“タイミングを当てる魔法の杖”ではありません。あくまで市場心理の温度を測る補助で、価格そのもののテクニカルや資金管理と<strong>組み合わせて</strong>使うものです。</li>
    </ul>
    <p style="font-size:.9rem;color:#57606a;margin-bottom:8px">▶ あわせて読む：<a href="guide-vix.html" style="color:#0969da">VIX恐怖指数とは？</a> ／ <a href="guide-fear-greed.html" style="color:#0969da">恐怖と強欲指数</a> ／ <a href="market-health.html" style="color:#0969da">市場の温度</a> ／ <a href="guide-loss-cut.html" style="color:#0969da">恐怖に飲まれない損切りの技術</a></p>
    <p style="font-size:.8rem;color:#6e7781;margin:0">※ 本ページは市場データの提供と一般的な解説であり、特定銘柄の売買推奨や投資助言ではありません。投資判断はご自身の責任で行ってください。</p>
  </div>

</main>
<footer>
  <p>データソース: Yahoo Finance (yfinance) &nbsp;|&nbsp;
  <a href="index.html">🏠 トップページ</a> &nbsp;|&nbsp;
  <a href="calendar.html">📅 経済カレンダー</a> &nbsp;|&nbsp;
  <a href="charts.html">📈 150年チャート</a> &nbsp;|&nbsp;
  <a href="vix.html">😱 VIX</a> &nbsp;|&nbsp;
  <a href="market-health.html">🩺 市場の温度</a> &nbsp;|&nbsp;
  <a href="hot-assets.html">🔥 値上がり・値下がり</a> &nbsp;|&nbsp;
  本データは自動取得・表示であり、投資助言ではありません。</p>
  <p style="margin-top:8px"><a href="about.html">運営者情報</a> &nbsp;|&nbsp; <a href="privacy.html">プライバシーポリシー</a> &nbsp;|&nbsp; <a href="contact.html">お問い合わせ</a></p>
<p data-disclaimer="kinsho-v1" style="margin-top:10px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.78rem;color:#6e7781;line-height:1.6">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
</footer>

<script>
const VIX_DATES  = {json.dumps(vix_dates)};
const VIX_PRICES = {json.dumps(vix_prices)};

if (VIX_DATES.length > 0) {{
  const ctx = document.getElementById('chartVIX').getContext('2d');
  new Chart(ctx, {{
    type: 'line',
    data: {{
      labels: VIX_DATES,
      datasets: [{{
        label: 'VIX',
        data: VIX_PRICES,
        borderColor: '#cf222e',
        backgroundColor: 'rgba(248,81,73,0.1)',
        borderWidth: 2,
        fill: true,
        pointRadius: 0,
        pointHoverRadius: 4,
        tension: 0.2,
      }}]
    }},
    options: {{
      responsive: true,
      maintainAspectRatio: false,
      plugins: {{
        legend: {{ labels: {{ color: '#1f2328' }} }},
        tooltip: {{ backgroundColor: 'rgba(22,27,34,0.95)', titleColor: '#cf222e',
                    bodyColor: '#1f2328', borderColor: '#d0d7de', borderWidth: 1 }},
        annotation: {{
          annotations: {{
            line20: {{ type: 'line', yMin: 20, yMax: 20, borderColor: 'rgba(210,153,34,0.5)', borderWidth: 1, borderDash: [6,3],
              label: {{ content: '警戒ライン (20)', display: true, position: 'end', backgroundColor: 'rgba(30,30,40,0.9)', color: '#9a6700', font: {{ size: 10 }}, padding: 4 }} }},
            line30: {{ type: 'line', yMin: 30, yMax: 30, borderColor: 'rgba(248,81,73,0.5)', borderWidth: 1, borderDash: [6,3],
              label: {{ content: '恐怖ライン (30)', display: true, position: 'end', backgroundColor: 'rgba(30,30,40,0.9)', color: '#cf222e', font: {{ size: 10 }}, padding: 4 }} }},
          }}
        }},
      }},
      scales: {{
        x: {{ ticks: {{ color: '#57606a', font: {{ size: 10 }}, maxTicksLimit: 10 }}, grid: {{ color: 'rgba(48,54,61,0.8)' }} }},
        y: {{ ticks: {{ color: '#57606a', font: {{ size: 10 }} }}, grid: {{ color: 'rgba(48,54,61,0.8)' }},
             suggestedMin: 10, suggestedMax: 50 }},
      }},
    }}
  }});
}}
</script>
<script>(function(){{var hasExplicit=false;try{{var ss=document.styleSheets;for(var i=0;i<ss.length;i++){{try{{if(ss[i].ownerNode&&ss[i].ownerNode.getAttribute&&ss[i].ownerNode.getAttribute('data-mw-scoped')==='widget'){{continue}}var r=ss[i].cssRules||ss[i].rules;if(!r)continue;for(var j=0;j<r.length;j++){{if(r[j].selectorText&&/body\.dark[^-]/.test(r[j].selectorText+' ')){{hasExplicit=true;break}}}}}}catch(e){{}}if(hasExplicit)break}}}}catch(e){{}}if(!hasExplicit){{var s=document.createElement('style');s.textContent='body.dark{{background:#0d1117!important;color:#e6edf3!important}}body.dark header,body.dark footer,body.dark nav.nav-bar{{background:#161b22!important;color:#e6edf3!important;border-color:#30363d!important}}body.dark .nav-btn{{background:#161b22!important;border-color:#30363d!important;color:#8b949e!important}}body.dark .nav-btn:hover{{border-color:#58a6ff!important;color:#58a6ff!important}}body.dark .nav-btn.current{{background:#2C4F8F!important;border-color:#58a6ff!important;color:#fff!important}}body.dark .header-title,body.dark .header-meta,body.dark .header-meta span{{color:#e6edf3!important}}body.dark a{{color:#79c0ff!important}}body.dark h1,body.dark h2,body.dark h3,body.dark h4{{color:#e6edf3!important}}body.dark p,body.dark li,body.dark td{{color:#c9d1d9!important}}body.dark hr{{border-color:#30363d!important}}body.dark th{{background:#0d1117!important;color:#79c0ff!important}}body.dark #theme-toggle{{background:#161b22!important;border-color:#30363d!important;color:#fff!important}}body.dark *[style*="background:#fff"]:not(img),body.dark *[style*="background:#ffffff"]:not(img),body.dark *[style*="background-color:#fff"]:not(img),body.dark *[style*="background-color:#ffffff"]:not(img),body.dark *[style*="background:#f6f8fa"]:not(img),body.dark *[style*="background-color:#f6f8fa"]:not(img){{background:#161b22!important}}body.dark *[style*="border:1px solid #d0d7de"],body.dark *[style*="border-color:#d0d7de"]{{border-color:#30363d!important}}body.dark *[style*="color:#1f2328"],body.dark *[style*="color:#57606a"],body.dark *[style*="color:#6e7781"],body.dark *[style*="color:#424a53"]{{color:#e6edf3!important}}';document.head.appendChild(s)}}function setTheme(t){{document.body.classList.toggle('dark',t==='dark');var b=document.getElementById('theme-toggle');if(b)b.textContent=t==='dark'?'☀️':'🌙';try{{localStorage.setItem('theme',t)}}catch(e){{}}}}window.toggleTheme=function(){{setTheme(document.body.classList.contains('dark')?'light':'dark')}};var t='light';try{{t=localStorage.getItem('theme')||'light'}}catch(e){{}}setTheme(t);}})();</script>
<script src="site-search.js" defer></script>
</body>
</html>"""


# ─────────────────────────────────────────
# マクロ経済カレンダー
# ─────────────────────────────────────────
# 2026年の主要経済イベント（month, day, country, importance, name, description）
# country: "jp","us","eu","uk","cn","au"  importance: "high","mid"
# 🇦🇺 2026-11-12 豪州を追加（オーナー決定）。監視18銘柄のうち4つが豪ドルのペアなのに豪州の指標が1つも無く、
#    豪中銀の発表の前でも環境警戒スコアが鳴らなかった。足し始め＝2026年11月（それより前の月は足していない）。
#    日付の出どころ＝豪中銀の公式日程（rba.gov.au/schedules-events/board-meeting-schedules.html・発表は2日間の会合の2日目）と
#    豪統計局の各ページの「Future releases」（abs.gov.au）。**曜日や前例から推測しない**（米CPI の事故と同じ）。
#    2027年の公式日程（次の年の表を作るとき用）＝豪中銀 2/9・3/23・5/4・6/22・8/10・9/28・11/2・12/14／
#    豪雇用統計 1/21／豪CPI 1/6（11月分）・1/27（12月分）。それより先は豪統計局のページで確かめる。
# 🚨 2026-09-11 事故＝米CPI の日付を1日ずらして載せていた（オーナー報告）。
#    誤 9/10(木) → 正 9/11(金)、誤 11/12(木) → 正 11/10(火)。
#    原因は「CPI は火〜木」という思い込みで曜日から推測したこと。**BLS は金曜に出すこともある。**
#    🔑 **米CPI・米雇用統計・FOMC の日付は曜日や前例から推測しない。**BLS/FRB の公式スケジュール
#    （bls.gov/schedule/news_release/cpi.htm 等）で確認してから書く。クラウドからは bls.gov が
#    egress 遮断されるので、届かなければ WebSearch で独立2ソース以上を突き合わせる。
ECONOMIC_EVENTS_2026 = [
    # ── 1月 ──
    (1,  6, "us","mid","ISM非製造業","サービス業の景況感"),
    (1, 10, "us","high","米雇用統計（12月分）","日本時間22:30発表"),
    (1, 15, "us","high","米CPI（12月分）","インフレの代表指標"),
    (1, 22, "jp","high","日銀金融政策決定会合（1日目）",""),
    (1, 23, "jp","high","日銀会合（結果発表）","展望レポートあり"),
    (1, 27, "us","high","FOMC（1日目）",""),
    (1, 28, "us","high","FOMC（結果発表）","日本時間4:00"),
    (1, 30, "eu","high","ECB理事会（金利決定）",""),
    # ── 2月 ──
    (2,  3, "us","mid","ISM製造業","製造業の景況感"),
    (2,  5, "uk","high","英中銀 政策金利発表（MPC）","四半期金融政策報告あり"),
    (2,  7, "us","high","米雇用統計（1月分）","日本時間22:30発表"),
    (2, 12, "us","high","米CPI（1月分）","コアCPIに注目"),
    (2, 21, "jp","mid","全国CPI（1月分）","日銀利上げ判断材料"),
    (2, 27, "us","mid","米GDP改定値（Q4）",""),
    # ── 3月 ──
    (3,  2, "us","mid","ISM製造業",""),
    (3,  6, "us","high","米雇用統計（2月分）",""),
    (3, 11, "us","high","米CPI（2月分）",""),
    (3, 18, "jp","high","日銀金融政策決定会合（1日目）",""),
    (3, 19, "jp","high","日銀会合（結果発表）",""),   # 日銀公式=2026-03-19。旧3/13は誤り
    (3, 17, "us","high","FOMC（1日目）","経済見通し・ドットプロット"),
    (3, 18, "us","high","FOMC（結果発表）","記者会見あり"),
    (3, 18, "eu","high","ECB理事会（金利決定）",""),
    (3, 19, "uk","high","英中銀 政策金利発表（MPC）",""),
    (3, 21, "jp","mid","全国CPI（2月分）",""),
    (3, 26, "us","mid","米GDP確定値（Q4）",""),
    # ── 4月 ──
    (4,  1, "jp","high","日銀短観（4月調査）","企業景況感"),
    (4,  1, "us","mid","ISM製造業",""),
    (4,  3, "us","high","米雇用統計（3月分）","日本時間21:30発表"),
    (4,  9, "us","mid","PPI（3月分）",""),
    (4, 10, "us","high","米CPI（3月分）",""),
    (4, 15, "cn","high","中国GDP（第1四半期）","小売売上高・鉱工業生産も同時発表"),
    (4, 15, "us","mid","小売売上高",""),
    (4, 16, "eu","high","ECB理事会（金利決定）",""),
    (4, 24, "jp","mid","全国CPI（3月分）",""),
    (4, 27, "jp","high","日銀金融政策決定会合（1日目）","展望レポートあり"),
    (4, 28, "jp","high","日銀会合（結果発表）","利上げ判断に注目"),
    (4, 28, "us","high","FOMC（1日目）",""),
    (4, 29, "us","high","FOMC（結果発表）","日本時間4/30 3:00"),
    (4, 29, "us","mid","米GDP速報値（Q1）",""),
    (4, 30, "cn","mid","中国製造業PMI（4月分）",""),
    (4, 30, "jp","mid","鉱工業生産（3月速報）",""),
    (4, 30, "eu","mid","ユーロ圏GDP速報（Q1）",""),
    # ── 5月 ──
    (4, 30, "uk","high","英中銀 政策金利発表（MPC）","四半期金融政策報告あり"),
    (5,  1, "us","mid","ISM製造業",""),
    (5,  1, "cn","mid","財新PMI",""),
    (5,  8, "us","high","米雇用統計（4月分）","GW中に発表"),
    (5, 12, "us","high","米CPI（4月分）","基準年変更に注意"),
    (5, 13, "us","mid","PPI（4月分）",""),
    (5, 15, "us","mid","小売売上高",""),
    (5, 15, "cn","mid","中国経済指標（4月分）","小売売上高・鉱工業生産"),
    (5, 20, "jp","mid","日本GDP速報値（Q1）","関税影響に注目"),
    (5, 21, "jp","mid","貿易統計（4月分）",""),
    (5, 28, "us","mid","米GDP改定値（Q1）",""),
    (5, 29, "jp","mid","全国CPI（4月分）",""),
    (5, 31, "cn","mid","中国製造業PMI（5月分）",""),
    # ── 6月 ──
    (6,  2, "us","mid","ISM製造業",""),
    (6,  5, "us","high","米雇用統計（5月分）",""),
    (6, 10, "us","high","米CPI（5月分）",""),
    (6, 10, "eu","high","ECB理事会（金利決定）",""),
    (6, 16, "us","high","FOMC（1日目）","経済見通し・ドットプロット"),
    (6, 17, "us","high","FOMC（結果発表）","記者会見あり"),
    (6, 15, "jp","high","日銀金融政策決定会合（1日目）",""),
    (6, 16, "jp","high","日銀会合（結果発表）",""),   # 日銀公式=2026-06-16。旧6/18は誤り
    (6, 18, "uk","high","英中銀 政策金利発表（MPC）",""),
    (6, 20, "jp","mid","全国CPI（5月分）",""),
    (6, 25, "us","mid","米GDP確定値（Q1）",""),
    # ── 7月 ──
    (7,  1, "jp","high","日銀短観（7月調査）",""),
    (7,  2, "us","high","米雇用統計（6月分）",""),
    (7, 14, "us","high","米CPI（6月分）",""),
    (7, 15, "us","mid","PPI（6月分）",""),
    (7, 15, "cn","high","中国GDP（第2四半期）",""),
    (7, 16, "us","mid","小売売上高",""),
    (7, 23, "eu","high","ECB理事会（金利決定）",""),
    (7, 28, "us","high","FOMC（1日目）",""),
    (7, 29, "us","high","FOMC（結果発表）",""),
    (7, 30, "jp","high","日銀金融政策決定会合（1日目）","展望レポートあり"),
    (7, 30, "us","mid","米GDP速報値（Q2）",""),
    (7, 30, "uk","high","英中銀 政策金利発表（MPC）","四半期金融政策報告あり"),
    (7, 31, "jp","high","日銀会合（結果発表）",""),
    (7, 31, "us","mid","PCEデフレーター（6月分）","FRB重視のインフレ指標"),
    # ── 8月 ──
    (8,  7, "us","high","米雇用統計（7月分）",""),
    (8, 12, "us","high","米CPI（7月分）",""),
    # ── 9月 ──
    (9,  4, "us","high","米雇用統計（8月分）","第1金曜"),
    (9, 11, "us","high","米CPI（8月分）",""),   # BLS公式=2026-09-11(金) 8:30ET。9/10(木)は誤り
    (9, 10, "eu","high","ECB理事会（金利決定）",""),
    (9, 15, "us","high","FOMC（1日目）","経済見通し・ドットプロット"),
    (9, 16, "us","high","FOMC（結果発表）","記者会見あり"),
    (9, 17, "jp","high","日銀金融政策決定会合（1日目）",""),
    (9, 17, "uk","high","英中銀 政策金利発表（MPC）","日本時間20:00（英12:00）"),
    (9, 18, "jp","high","日銀会合（結果発表）",""),
    # ── 10月 ──
    (10, 1, "jp","high","日銀短観（10月調査）",""),
    (10, 2, "us","high","米雇用統計（9月分）",""),
    (10, 2, "eu","mid","ユーロ圏HICP速報（9月分）","ユーロ圏インフレの速報値"),
    (10,14, "us","high","米CPI（9月分）",""),
    (10,15, "cn","high","中国GDP（第3四半期）",""),
    (10,15, "uk","mid","英GDP（月次・8月分）",""),
    (10,20, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    (10,21, "uk","high","英CPI（9月分）","BOEの利下げ判断に直結"),
    (10,27, "us","high","FOMC（1日目）",""),
    (10,28, "us","high","FOMC（結果発表）",""),
    (10,29, "jp","high","日銀金融政策決定会合（1日目）","展望レポートあり"),
    (10,30, "jp","high","日銀会合（結果発表）",""),   # 日銀公式=10/29・30開催、結果は10/30。旧10/29は誤り
    (10,29, "eu","high","ECB理事会（金利決定）",""),
    (10,29, "us","mid","米GDP速報値（Q3）",""),
    # ── 11月 ──
    # 🆕 2026-11-14 オーナー「足す」＝11/14 より先で抜けていた発表を、各発表元の公式ページで確かめて足した（小売売上高・PPI・米GDP・PCE／英CPI・英雇用統計・英GDP／全国CPI・日本GDP・鉱工業生産・貿易統計・日銀短観／中国の月次・PMI・CPI）。
    #    ISM と財新PMI は公式の日程を読めず入れていない。11/13 までの分（PPI 11/13・英GDP 11/12 など）は過ぎたので足していない。
    (11, 3, "au","high","豪中銀 政策金利発表（RBA）","日本時間12:30（豪14:30）"),
    (11, 4, "eu","mid","ユーロ圏HICP速報（10月分）",""),
    (11, 5, "uk","high","英中銀 政策金利発表（MPC）","四半期金融政策報告あり・日本時間21:00"),
    (11, 6, "us","high","米雇用統計（10月分）",""),
    (11,10, "us","high","米CPI（10月分）",""),  # BLS公式=2026-11-10(火)。11/12(木)は誤り
    (11,16, "jp","mid","日本GDP速報値（Q3）","7〜9月期・1次速報"),
    (11,16, "cn","mid","中国経済指標（10月分）","小売売上高・鉱工業生産"),
    (11,17, "us","mid","小売売上高（10月分）",""),
    (11,17, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    (11,18, "jp","mid","貿易統計（10月分）",""),
    (11,18, "uk","high","英CPI（10月分）","BOEの金利判断に直結"),
    (11,19, "au","mid","豪雇用統計（10月分）","日本時間9:30・豪中銀の判断材料"),
    (11,20, "jp","mid","全国CPI（10月分）",""),
    (11,25, "au","mid","豪CPI（10月分）","日本時間9:30・豪中銀の判断材料"),
    (11,25, "us","mid","米GDP改定値（Q3）",""),
    (11,25, "us","mid","PCEデフレーター（10月分）","FRB重視のインフレ指標"),
    (11,30, "jp","mid","鉱工業生産（10月速報）",""),
    (11,30, "cn","mid","中国製造業PMI（11月分）",""),
    # ── 12月 ──
    (12, 1, "eu","mid","ユーロ圏HICP速報（11月分）",""),
    (12, 4, "us","high","米雇用統計（11月分）",""),
    (12, 8, "au","high","豪中銀 政策金利発表（RBA）","日本時間12:30（豪14:30）"),
    (12, 8, "us","high","FOMC（1日目）","経済見通し・ドットプロット"),
    (12, 9, "us","high","FOMC（結果発表）","記者会見あり"),
    (12, 9, "cn","mid","中国CPI（11月分）",""),
    (12,10, "us","high","米CPI（11月分）",""),
    (12,11, "uk","mid","英GDP（月次・10月分）",""),
    (12,14, "jp","high","日銀短観（12月調査）","企業景況感"),
    (12,15, "us","mid","PPI（11月分）",""),
    (12,15, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    (12,15, "cn","mid","中国経済指標（11月分）","小売売上高・鉱工業生産"),
    (12,16, "us","mid","小売売上高（11月分）",""),
    (12,16, "jp","mid","貿易統計（11月分）",""),
    (12,16, "uk","high","英CPI（11月分）","BOEの金利判断に直結"),
    (12,17, "au","mid","豪雇用統計（11月分）","日本時間9:30・豪中銀の判断材料"),
    (12,17, "eu","high","ECB理事会（金利決定）","ECB公式日程"),
    (12,17, "jp","high","日銀金融政策決定会合（1日目）",""),
    (12,17, "uk","high","英中銀 政策金利発表（MPC）","日本時間21:00（英12:00）"),
    (12,18, "jp","high","日銀会合（結果発表）",""),
    (12,18, "jp","mid","全国CPI（11月分）",""),
    (12,23, "us","mid","米GDP確定値（Q3）",""),
    (12,23, "us","mid","PCEデフレーター（11月分）","FRB重視のインフレ指標"),
    (12,28, "jp","mid","鉱工業生産（11月速報）",""),
    (12,31, "cn","mid","中国製造業PMI（12月分）",""),
]

# ─────────────────────────────────────────
# 2027年の主要経済イベント（書式は2026年の表と同じ）。2026-11-12 に作った。
# 🔑 **日付はぜんぶ、各発表元の公式ページで 2026-11-12 に確かめた**（曜日や前の年の並びからの推測は1件も無い）。
#    行は scratch の組み立てスクリプトが日付の一覧から機械で作った（手で打った行は無い＝写し間違いを避ける）。
#    出どころ:
#      米雇用統計・米CPI・PPI＝米労働省 bls.gov/schedule/news_release/（empsit・cpi・ppi）
#      小売売上高＝米国勢調査局 census.gov/retail/release_schedule.html（Advance Monthly Sales）
#      米GDP・PCEデフレーター＝米経済分析局 bea.gov/news/schedule/next-year（2つは同じ日に出る）
#      FOMC＝federalreserve.gov/monetarypolicy/fomccalendars.htm（* の回が経済見通しあり。FRB は「前の会合で確定するまで仮」と書いている）
#      日銀会合＝boj.or.jp/mopo/mpmsche_minu/index.htm／日銀短観＝日銀「統計データの公表・掲載予定」
#      全国CPI・鉱工業生産＝e-Stat の公表予定（00200573・00550300）／日本GDP＝内閣府の公表予定／貿易統計＝財務省 customs.go.jp/toukei/calendar/calend.htm
#      ECB＝ecb.europa.eu の理事会の日程（Day 2）／ユーロ圏HICP速報＝ECB の統計カレンダー（Eurostat 本体は2027年分を未掲載）
#      ユーロ圏GDP速報＝Eurostat の QNA_release_calendar.pdf（Preliminary GDP flash・**暫定**と明記あり）
#      英中銀＝bankofengland.co.uk の 2027 confirmed dates／英CPI・英雇用統計・英GDP＝ons.gov.uk/releases/ の各ページ（36件とも Release date を確認）
#      豪中銀＝rba.gov.au の会合日程／豪雇用統計・豪CPI＝abs.gov.au の各ページの Future releases
# 🚧 **公式がまだ出していないので入れていないもの**（出たら足す。推測で埋めない）:
#      中国（CPI・製造業PMI・月次の経済指標・GDP）…… 国家統計局の2027年の表は例年12月下旬〜年明けに出る。財新PMI も未確認
#      ISM製造業・ISM非製造業 …… 公式の日程のページがログイン必須で読めない
#      日銀短観 6月調査より先（7月〜）／全国CPI・鉱工業生産 4月の発表より先／日本GDP 5月の発表より先／貿易統計 5月の発表より先
#        …… 日本の統計は年度ごとに予定が出る（2027年4月以降の分は例年1〜3月に出る）
#      豪雇用統計 2月より先・豪CPI 2月より先 …… 豪統計局は数回先までしか出さない（verify_au_calendar.py が毎週見て、近づくと知らせる）
#    足したら `python sync_economic_events.py`（書き込まず結果だけ見る）→ sync → monthly-calendar-reminder.yml（月次メールが1通飛ぶ）。
ECONOMIC_EVENTS_2027 = [
    # ── 1月 ──
    ( 1,  6, "eu","mid","ユーロ圏HICP速報（12月分）",""),
    ( 1,  6, "au","mid","豪CPI（11月分）","日本時間9:30・豪中銀の判断材料"),
    ( 1,  8, "us","high","米雇用統計（12月分）",""),
    ( 1, 13, "us","high","米CPI（12月分）",""),
    ( 1, 14, "us","mid","PPI（12月分）",""),
    ( 1, 15, "us","mid","小売売上高（12月分）",""),
    ( 1, 15, "uk","mid","英GDP（月次・11月分）",""),
    ( 1, 19, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 1, 20, "uk","high","英CPI（12月分）","BOEの金利判断に直結"),
    ( 1, 21, "jp","high","日銀金融政策決定会合（1日目）",""),
    ( 1, 21, "jp","mid","貿易統計（12月分）",""),
    ( 1, 21, "au","mid","豪雇用統計（12月分）","日本時間9:30・豪中銀の判断材料"),
    ( 1, 22, "jp","high","日銀会合（結果発表）","展望レポートあり"),
    ( 1, 22, "jp","mid","全国CPI（12月分）",""),
    ( 1, 26, "us","high","FOMC（1日目）",""),
    ( 1, 27, "us","high","FOMC（結果発表）",""),
    ( 1, 27, "au","mid","豪CPI（12月分）","日本時間9:30・豪中銀の判断材料"),
    ( 1, 28, "us","mid","米GDP速報値（Q4）",""),
    ( 1, 28, "us","mid","PCEデフレーター（12月分）","FRB重視のインフレ指標"),
    ( 1, 29, "jp","mid","鉱工業生産（12月速報）",""),
    ( 1, 29, "eu","mid","ユーロ圏GDP速報（Q4）",""),
    # ── 2月 ──
    ( 2,  2, "eu","mid","ユーロ圏HICP速報（1月分）",""),
    ( 2,  4, "eu","high","ECB理事会（金利決定）",""),
    ( 2,  4, "uk","high","英中銀 政策金利発表（MPC）","日本時間21:00（英12:00）"),
    ( 2,  5, "us","high","米雇用統計（1月分）",""),
    ( 2,  9, "au","high","豪中銀 政策金利発表（RBA）","日本時間12:30（豪14:30）"),
    ( 2, 11, "us","high","米CPI（1月分）",""),
    ( 2, 12, "us","mid","PPI（1月分）",""),
    ( 2, 12, "uk","mid","英GDP（月次・12月分）",""),
    ( 2, 15, "jp","mid","日本GDP速報値（Q4）","10〜12月期・1次速報"),
    ( 2, 16, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 2, 17, "us","mid","小売売上高（1月分）",""),
    ( 2, 17, "jp","mid","貿易統計（1月分）",""),
    ( 2, 17, "uk","high","英CPI（1月分）","BOEの金利判断に直結"),
    ( 2, 19, "jp","mid","全国CPI（1月分）",""),
    ( 2, 25, "us","mid","米GDP改定値（Q4）",""),
    ( 2, 25, "us","mid","PCEデフレーター（1月分）","FRB重視のインフレ指標"),
    ( 2, 26, "jp","mid","鉱工業生産（1月速報）",""),
    # ── 3月 ──
    ( 3,  2, "eu","mid","ユーロ圏HICP速報（2月分）",""),
    ( 3,  5, "us","high","米雇用統計（2月分）",""),
    ( 3, 10, "us","high","米CPI（2月分）",""),
    ( 3, 11, "uk","mid","英GDP（月次・1月分）",""),
    ( 3, 12, "us","mid","PPI（2月分）",""),
    ( 3, 16, "us","mid","小売売上高（2月分）",""),
    ( 3, 16, "us","high","FOMC（1日目）","経済見通し・ドットプロット"),
    ( 3, 16, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 3, 17, "us","high","FOMC（結果発表）","記者会見あり"),
    ( 3, 17, "jp","high","日銀金融政策決定会合（1日目）",""),
    ( 3, 17, "jp","mid","貿易統計（2月分）",""),
    ( 3, 18, "jp","high","日銀会合（結果発表）",""),
    ( 3, 18, "eu","high","ECB理事会（金利決定）",""),
    ( 3, 18, "uk","high","英中銀 政策金利発表（MPC）","日本時間21:00（英12:00）"),
    ( 3, 19, "jp","mid","全国CPI（2月分）",""),
    ( 3, 23, "au","high","豪中銀 政策金利発表（RBA）","日本時間12:30（豪14:30）"),
    ( 3, 24, "uk","high","英CPI（2月分）","BOEの金利判断に直結"),
    ( 3, 31, "us","mid","米GDP確定値（Q4）",""),
    ( 3, 31, "us","mid","PCEデフレーター（2月分）","FRB重視のインフレ指標"),
    ( 3, 31, "jp","mid","鉱工業生産（2月速報）",""),
    # ── 4月 ──
    ( 4,  1, "jp","high","日銀短観（3月調査）","企業景況感"),
    ( 4,  1, "eu","mid","ユーロ圏HICP速報（3月分）",""),
    ( 4,  2, "us","high","米雇用統計（3月分）",""),
    ( 4, 13, "us","high","米CPI（3月分）",""),
    ( 4, 14, "us","mid","PPI（3月分）",""),
    ( 4, 14, "uk","mid","英GDP（月次・2月分）",""),
    ( 4, 16, "us","mid","小売売上高（3月分）",""),
    ( 4, 20, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 4, 21, "jp","mid","貿易統計（3月分）",""),
    ( 4, 21, "uk","high","英CPI（3月分）","BOEの金利判断に直結"),
    ( 4, 27, "us","high","FOMC（1日目）",""),
    ( 4, 27, "jp","high","日銀金融政策決定会合（1日目）",""),
    ( 4, 28, "us","high","FOMC（結果発表）",""),
    ( 4, 28, "jp","high","日銀会合（結果発表）","展望レポートあり"),
    ( 4, 29, "us","mid","米GDP速報値（Q1）",""),
    ( 4, 29, "us","mid","PCEデフレーター（3月分）","FRB重視のインフレ指標"),
    ( 4, 29, "eu","high","ECB理事会（金利決定）",""),
    ( 4, 29, "uk","high","英中銀 政策金利発表（MPC）","日本時間20:00（英12:00）"),
    ( 4, 30, "eu","mid","ユーロ圏GDP速報（Q1）",""),
    # ── 5月 ──
    ( 5,  3, "eu","mid","ユーロ圏HICP速報（4月分）",""),
    ( 5,  4, "au","high","豪中銀 政策金利発表（RBA）","日本時間13:30（豪14:30）"),
    ( 5,  7, "us","high","米雇用統計（4月分）",""),
    ( 5, 12, "us","high","米CPI（4月分）",""),
    ( 5, 13, "us","mid","PPI（4月分）",""),
    ( 5, 14, "us","mid","小売売上高（4月分）",""),
    ( 5, 14, "uk","mid","英GDP（月次・3月分）",""),
    ( 5, 18, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 5, 19, "uk","high","英CPI（4月分）","BOEの金利判断に直結"),
    ( 5, 27, "us","mid","米GDP改定値（Q1）",""),
    ( 5, 27, "us","mid","PCEデフレーター（4月分）","FRB重視のインフレ指標"),
    # ── 6月 ──
    ( 6,  1, "eu","mid","ユーロ圏HICP速報（5月分）",""),
    ( 6,  4, "us","high","米雇用統計（5月分）",""),
    ( 6,  8, "us","high","FOMC（1日目）","経済見通し・ドットプロット"),
    ( 6,  9, "us","high","FOMC（結果発表）","記者会見あり"),
    ( 6, 10, "us","high","米CPI（5月分）",""),
    ( 6, 10, "jp","high","日銀金融政策決定会合（1日目）",""),
    ( 6, 10, "eu","high","ECB理事会（金利決定）",""),
    ( 6, 11, "us","mid","PPI（5月分）",""),
    ( 6, 11, "jp","high","日銀会合（結果発表）",""),
    ( 6, 15, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 6, 16, "us","mid","小売売上高（5月分）",""),
    ( 6, 16, "uk","high","英CPI（5月分）","BOEの金利判断に直結"),
    ( 6, 17, "uk","high","英中銀 政策金利発表（MPC）","日本時間20:00（英12:00）"),
    ( 6, 17, "uk","mid","英GDP（月次・4月分）",""),
    ( 6, 22, "au","high","豪中銀 政策金利発表（RBA）","日本時間13:30（豪14:30）"),
    ( 6, 25, "us","mid","米GDP確定値（Q1）",""),
    ( 6, 25, "us","mid","PCEデフレーター（5月分）","FRB重視のインフレ指標"),
    # ── 7月 ──
    ( 7,  1, "eu","mid","ユーロ圏HICP速報（6月分）",""),
    ( 7,  2, "us","high","米雇用統計（6月分）",""),
    ( 7, 14, "us","high","米CPI（6月分）",""),
    ( 7, 14, "uk","mid","英GDP（月次・5月分）",""),
    ( 7, 15, "us","mid","PPI（6月分）",""),
    ( 7, 16, "us","mid","小売売上高（6月分）",""),
    ( 7, 20, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 7, 21, "jp","high","日銀金融政策決定会合（1日目）",""),
    ( 7, 21, "uk","high","英CPI（6月分）","BOEの金利判断に直結"),
    ( 7, 22, "jp","high","日銀会合（結果発表）","展望レポートあり"),
    ( 7, 22, "eu","high","ECB理事会（金利決定）",""),
    ( 7, 27, "us","high","FOMC（1日目）",""),
    ( 7, 28, "us","high","FOMC（結果発表）",""),
    ( 7, 29, "us","mid","米GDP速報値（Q2）",""),
    ( 7, 29, "us","mid","PCEデフレーター（6月分）","FRB重視のインフレ指標"),
    ( 7, 29, "uk","high","英中銀 政策金利発表（MPC）","日本時間20:00（英12:00）"),
    ( 7, 30, "eu","mid","ユーロ圏GDP速報（Q2）",""),
    # ── 8月 ──
    ( 8,  3, "eu","mid","ユーロ圏HICP速報（7月分）",""),
    ( 8,  6, "us","high","米雇用統計（7月分）",""),
    ( 8, 10, "us","mid","PPI（7月分）",""),
    ( 8, 10, "au","high","豪中銀 政策金利発表（RBA）","日本時間13:30（豪14:30）"),
    ( 8, 11, "us","high","米CPI（7月分）",""),
    ( 8, 13, "uk","mid","英GDP（月次・6月分）",""),
    ( 8, 16, "us","mid","小売売上高（7月分）",""),
    ( 8, 17, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 8, 18, "uk","high","英CPI（7月分）","BOEの金利判断に直結"),
    ( 8, 25, "us","mid","米GDP改定値（Q2）",""),
    ( 8, 25, "us","mid","PCEデフレーター（7月分）","FRB重視のインフレ指標"),
    # ── 9月 ──
    ( 9,  1, "eu","mid","ユーロ圏HICP速報（8月分）",""),
    ( 9,  3, "us","high","米雇用統計（8月分）",""),
    ( 9,  9, "eu","high","ECB理事会（金利決定）",""),
    ( 9, 10, "us","mid","PPI（8月分）",""),
    ( 9, 10, "uk","mid","英GDP（月次・7月分）",""),
    ( 9, 14, "us","high","米CPI（8月分）",""),
    ( 9, 14, "us","high","FOMC（1日目）","経済見通し・ドットプロット"),
    ( 9, 14, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    ( 9, 15, "us","high","FOMC（結果発表）","記者会見あり"),
    ( 9, 15, "uk","high","英CPI（8月分）","BOEの金利判断に直結"),
    ( 9, 16, "us","mid","小売売上高（8月分）",""),
    ( 9, 16, "uk","high","英中銀 政策金利発表（MPC）","日本時間20:00（英12:00）"),
    ( 9, 21, "jp","high","日銀金融政策決定会合（1日目）",""),
    ( 9, 22, "jp","high","日銀会合（結果発表）",""),
    ( 9, 28, "au","high","豪中銀 政策金利発表（RBA）","日本時間13:30（豪14:30）"),
    ( 9, 30, "us","mid","米GDP確定値（Q2）",""),
    ( 9, 30, "us","mid","PCEデフレーター（8月分）","FRB重視のインフレ指標"),
    # ── 10月 ──
    (10,  1, "eu","mid","ユーロ圏HICP速報（9月分）",""),
    (10,  8, "us","high","米雇用統計（9月分）",""),
    (10, 14, "us","high","米CPI（9月分）",""),
    (10, 14, "uk","mid","英GDP（月次・8月分）",""),
    (10, 15, "us","mid","PPI（9月分）",""),
    (10, 15, "us","mid","小売売上高（9月分）",""),
    (10, 19, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    (10, 20, "uk","high","英CPI（9月分）","BOEの金利判断に直結"),
    (10, 26, "us","high","FOMC（1日目）",""),
    (10, 27, "us","high","FOMC（結果発表）",""),
    (10, 28, "us","mid","米GDP速報値（Q3）",""),
    (10, 28, "us","mid","PCEデフレーター（9月分）","FRB重視のインフレ指標"),
    (10, 28, "jp","high","日銀金融政策決定会合（1日目）",""),
    (10, 28, "eu","high","ECB理事会（金利決定）",""),
    (10, 29, "jp","high","日銀会合（結果発表）","展望レポートあり"),
    (10, 29, "eu","mid","ユーロ圏GDP速報（Q3）",""),
    # ── 11月 ──
    (11,  2, "au","high","豪中銀 政策金利発表（RBA）","日本時間12:30（豪14:30）"),
    (11,  4, "eu","mid","ユーロ圏HICP速報（10月分）",""),
    (11,  4, "uk","high","英中銀 政策金利発表（MPC）","日本時間21:00（英12:00）"),
    (11,  5, "us","high","米雇用統計（10月分）",""),
    (11, 10, "us","high","米CPI（10月分）",""),
    (11, 12, "us","mid","PPI（10月分）",""),
    (11, 12, "uk","mid","英GDP（月次・9月分）",""),
    (11, 16, "us","mid","小売売上高（10月分）",""),
    (11, 16, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    (11, 17, "uk","high","英CPI（10月分）","BOEの金利判断に直結"),
    (11, 24, "us","mid","米GDP改定値（Q3）",""),
    (11, 24, "us","mid","PCEデフレーター（10月分）","FRB重視のインフレ指標"),
    # ── 12月 ──
    (12,  1, "eu","mid","ユーロ圏HICP速報（11月分）",""),
    (12,  3, "us","high","米雇用統計（11月分）",""),
    (12,  7, "us","high","FOMC（1日目）","経済見通し・ドットプロット"),
    (12,  8, "us","high","FOMC（結果発表）","記者会見あり"),
    (12, 10, "us","high","米CPI（11月分）",""),
    (12, 10, "uk","mid","英GDP（月次・10月分）",""),
    (12, 14, "uk","mid","英雇用統計（失業率・賃金）","賃金の伸びはBOEの判断材料"),
    (12, 14, "au","high","豪中銀 政策金利発表（RBA）","日本時間12:30（豪14:30）"),
    (12, 15, "us","mid","PPI（11月分）",""),
    (12, 15, "us","mid","小売売上高（11月分）",""),
    (12, 15, "uk","high","英CPI（11月分）","BOEの金利判断に直結"),
    (12, 16, "jp","high","日銀金融政策決定会合（1日目）",""),
    (12, 16, "eu","high","ECB理事会（金利決定）",""),
    (12, 16, "uk","high","英中銀 政策金利発表（MPC）","日本時間21:00（英12:00）"),
    (12, 17, "jp","high","日銀会合（結果発表）",""),
    (12, 22, "us","mid","米GDP確定値（Q3）",""),
    (12, 22, "us","mid","PCEデフレーター（11月分）","FRB重視のインフレ指標"),
]

# ── 年ごとの表をまとめて引く（2026-11-12）──────────────────────────────
# 🚨 それまでは使う側がどこも ECONOMIC_EVENTS_2026 を直に読み、年は「今日の年」を当てていた。そのまま年が変わると
#    ①12月のカレンダーの「翌月」＝2027年1月の枠に、**2026年1月の発表**が並ぶ ②1月からは全部の発表が1年前の日付の
#    まま「今年」として出る、の両方が起きる形だった。
# 🔑 いまは **表の名前の年がそのまま日付の年**。次の年は ECONOMIC_EVENTS_2028 = [...] を書き足すだけでよい
#    （下の辞書は名前から自動で拾う。sync_economic_events.py・verify_*_calendar.py・check_site_consistency.py も
#     「ECONOMIC_EVENTS_<4桁の年> = [」という名前の表をぜんぶ読む＝年を直に書いた場所はどこにも無い）。
ECONOMIC_EVENTS_BY_YEAR = {int(_k[-4:]): _v for _k, _v in list(globals().items())
                           if re.fullmatch(r"ECONOMIC_EVENTS_\d{4}", _k)}


def economic_events_of(year):
    """その年の表（まだ無い年は空）。行は (月, 日, 国, 重要度, 名前, 説明)。"""
    return ECONOMIC_EVENTS_BY_YEAR.get(year, [])


def dated_economic_events():
    """全部の年の行を (日付, 国, 重要度, 名前, 説明) にして返す。ありえない日付の行は捨てる。"""
    out = []
    for year in sorted(ECONOMIC_EVENTS_BY_YEAR):
        for m, d, c, imp, n, desc in ECONOMIC_EVENTS_BY_YEAR[year]:
            try:
                out.append((datetime(year, m, d).date(), c, imp, n, desc))
            except ValueError:
                continue
    return out


# 各指標の日本語解説（初心者向け）
_EVENT_DESCRIPTIONS = {
    "米雇用統計": "非農業部門雇用者数と失業率。FRBの利下げ判断に直結。予想より強いとドル高・円安に。",
    "米CPI": "消費者物価指数。インフレの代表指標。コアCPI（食品・エネ除く）が特に重要。",
    "FOMC": "FRBの金利決定会合。利下げ・据え置き・利上げを決定。ドル円・日経に大きく影響。",
    "日銀会合": "日銀の金利決定。利上げの有無が住宅ローン金利に直結。展望レポート回は注目度大。",
    "日銀金融政策決定会合": "日銀の金利決定会合の初日。翌日に結果発表。",
    "ECB理事会": "欧州中央銀行の金利決定。ユーロ円・ユーロドルに影響。",
    "日銀短観": "企業の景況感を示す最重要指標。大企業製造業の業況判断DIに注目。",
    "中国GDP": "世界第2位の経済大国の成長率。日本の輸出企業の業績に直結。",
    "中国製造業PMI": "50以上=景気拡大、50以下=景気縮小。日本の素材・機械メーカーの受注先読みに。",
    "全国CPI": "日本のインフレ率。日銀の利上げ判断材料。コアCPIが2%超え続けるかがポイント。",
    "日本GDP": "日本経済の成長率。マイナス成長なら景気後退懸念で日銀利上げが遠のく。",
    "米GDP": "米国経済の成長率。速報→改定→確定の3段階で発表。",
    "豪中銀": "オーストラリア準備銀行（RBA）の金利決定。豪ドル円など豪ドルのペアが大きく動きやすい。",
    "豪雇用統計": "オーストラリアの雇用者数と失業率。豪中銀の金利判断の材料で、豪ドルが動きやすい。",
    "豪CPI": "オーストラリアの消費者物価指数。豪中銀の金利判断に直結し、豪ドルが動きやすい。",
}


def _get_event_detail(name):
    """イベント名から初心者向け解説を取得"""
    for key, desc in _EVENT_DESCRIPTIONS.items():
        if key in name:
            return desc
    return ""


# ─────────────────────────────────────────
# 指標解説辞書（preview.html 用）
#   各指標の「事前解説記事」のもとになる詳細情報。
#   発表前日にこの情報をもとにシナリオ別の影響を解説する。
# ─────────────────────────────────────────
INDICATOR_GUIDES = {
    "米雇用統計": {
        "emoji": "👷", "country": "us",
        "title": "米雇用統計（NFP）",
        "release": "毎月第1金曜・日本時間 21:30〜22:30",
        "what": "米労働省が発表する非農業部門雇用者数（NFP）と失業率の月次統計。米経済の最重要指標のひとつ。",
        "why": "FRBの金融政策（利上げ・利下げ）に直結。雇用が強ければ景気拡大・利下げ後退観測、弱ければ景気減速・利下げ加速観測につながる。",
        "scenarios": [
            ("強い結果（予想を大幅上回る）", "ドル高・円安／米10年債利回り上昇／株は『良いニュース＝強い経済』で上昇する場合と、『利下げが遠のく』で下落する場合あり"),
            ("ほぼ予想通り", "材料出尽くしで小動き。失業率と平均時給のサプライズに注目が移る"),
            ("弱い結果（予想を大幅下回る）", "ドル安・円高／米10年債利回り低下／株は利下げ期待で上昇する場合と、景気後退懸念で下落する場合あり"),
        ],
        "watch": ["NFP変化数（予想vs実績）", "失業率", "平均時給（前月比・前年同月比）", "前月分の改定値"],
        "tip": "結果発表の瞬間にドル円が1〜2円動くこともある最重要指標。短期トレードは避け、結果が出た後の方向感を見てから動くのが無難。",
    },
    "米CPI": {
        "emoji": "🛒", "country": "us",
        "title": "米消費者物価指数（CPI）",
        "release": "毎月中旬・日本時間 21:30（夏時間）/ 22:30（冬時間）",
        "what": "米労働省が発表する消費者物価指数。インフレ動向を示す代表指標。総合CPIとコアCPI（食品・エネルギー除く）の2種類が公表される。",
        "why": "FRBは『2%インフレ目標』を掲げており、CPIの推移が利上げ・利下げ判断の核心材料になる。FOMCの結果以上に株・為替を動かすことも多い。",
        "scenarios": [
            ("予想を上回る（インフレ加速）", "ドル高・円安／米長期金利上昇／株安（特にハイテク株が下げやすい）"),
            ("予想通り", "FRBの利下げシナリオに変化なし。小動きが多いがコアCPIの『前月比』に注目"),
            ("予想を下回る（インフレ鈍化）", "ドル安・円高／米長期金利低下／株高（利下げ期待）"),
        ],
        "watch": ["コアCPI 前年同月比（最重要）", "コアCPI 前月比（直近のトレンド）", "住居費（粘着的インフレの指標）", "サービス価格"],
        "tip": "実績が予想と0.1%違うだけでドル円が1円以上動くことも。発表前後30分はボラティリティが極端に高い。",
    },
    "FOMC": {
        "emoji": "🏛️", "country": "us",
        "title": "FOMC（連邦公開市場委員会）",
        "guide_url": "guide-fomc.html",
        "release": "年8回・日本時間 翌日 3:00（または 4:00）に政策金利発表＋議長会見",
        "what": "米FRBが政策金利（FFレート誘導目標）を決定する会合。年4回（3・6・9・12月）は経済見通し（SEP）とドットプロットも公表。",
        "why": "世界中の株・為替・債券を動かす最重要イベント。利下げ・据え置き・利上げの判断と、議長の今後の政策スタンスが市場を支配する。",
        "scenarios": [
            ("タカ派（利下げ慎重・利上げ示唆）", "ドル高・円安／米長期金利上昇／世界の株安（特に新興国・ハイテク株）"),
            ("中立（市場予想通り）", "材料出尽くしで小動きだが、議長会見でのニュアンス次第で振れる"),
            ("ハト派（利下げ前倒し示唆）", "ドル安・円高／米長期金利低下／世界の株高（リスクオン）"),
        ],
        "watch": ["政策金利の決定", "声明文の文言変更（特に『data-dependent』『patient』など）", "ドットプロット（年内利下げ回数）", "議長会見でのインフレ見通し発言"],
        "tip": "結果発表（3:00 or 4:00 JST）→ 議長会見（30分後）の二段階で動く。日本時間の早朝なので、寝ている間にドル円が2〜3円動くこともある。前日にポジションを軽くするのが鉄則。",
    },
    "日銀金融政策決定会合": {
        "emoji": "🇯🇵", "country": "jp",
        "title": "日銀金融政策決定会合",
        "release": "年8回・2日目の昼前後に結果発表＋総裁会見（15:30〜）",
        "what": "日本銀行が政策金利（短期金利・長期金利の誘導目標）を決定する会合。1月・4月・7月・10月は『展望レポート』も公表され、物価見通しが改定される。",
        "why": "ドル円・日経平均・日本国債利回りを動かす最重要イベント。利上げ・据え置き、長期金利の上限（YCC）、物価見通しの変化が焦点。",
        "scenarios": [
            ("タカ派（利上げ・YCC柔軟化）", "円高・ドル安／日本長期金利上昇／日経下落（特に銀行株は上昇、不動産株は下落）"),
            ("据え置き＆中立", "予想通りなら小動き。総裁会見の『今後の利上げ示唆』に焦点"),
            ("ハト派（利上げ後ろ倒し示唆）", "円安・ドル高／日本長期金利低下／日経上昇（特に輸出株）"),
        ],
        "watch": ["政策金利の決定", "展望レポートの物価見通し（コアCPI 2%超えを継続予想か）", "総裁会見での『次回利上げ』示唆", "国債買入れオペの変更"],
        "tip": "結果発表は不規則（11時〜13時頃）。総裁会見（15:30〜）まで様子見の投資家が多い。会見でドル円が1〜2円動くこともある。",
    },
    "ECB理事会": {
        "emoji": "🇪🇺", "country": "eu",
        "title": "ECB理事会（欧州中央銀行）",
        "release": "年8回・日本時間 21:15 に金利発表＋21:45〜 ラガルド総裁会見",
        "what": "ECBが政策金利（主要リファイナンス金利・預金ファシリティ金利）を決定する会合。ユーロ圏のインフレと景気を主眼に判断。",
        "why": "ユーロ円・ユーロドルを動かす最重要イベント。日本人投資家には『クロス円』経由でドル円にも波及するため間接的に影響。",
        "scenarios": [
            ("タカ派（利下げ慎重）", "ユーロ高・円安／欧州株は下落しやすい"),
            ("中立", "予想通りなら小動き。総裁会見のニュアンスで方向決定"),
            ("ハト派（利下げ前倒し）", "ユーロ安・円高／欧州株は上昇しやすい"),
        ],
        "watch": ["政策金利の決定", "声明文のインフレ見通し", "ラガルド総裁の『今後の利下げペース』発言", "QT（量的引き締め）の進捗"],
        "tip": "FOMCより市場へのインパクトはやや小さいが、ユーロドル経由でドル円にも波及する。",
    },
    "日銀短観": {
        "emoji": "📊", "country": "jp",
        "title": "日銀短観（全国企業短期経済観測調査）",
        "release": "年4回（4月・7月・10月・12月）・日本時間 8:50",
        "what": "日銀が約1万社の企業に景況感を聞き取る調査。『業況判断DI』（良い-悪いの差）が代表指標。大企業製造業のDIが最注目。",
        "why": "日本経済の実態を最も正確に反映する指標。日銀の利上げ判断材料となり、日経平均・ドル円に影響。",
        "scenarios": [
            ("予想を大幅に上回る", "円高・日経上昇／日銀の利上げ前倒し観測"),
            ("予想通り", "小動き"),
            ("予想を大幅に下回る", "円安・日経下落（一時的）／日銀の利上げ後ろ倒し観測"),
        ],
        "watch": ["大企業製造業 業況判断DI", "大企業非製造業 業況判断DI", "中小企業のDI", "設備投資計画（前年度比）", "想定為替レート"],
        "tip": "朝8:50発表のため、日経の寄付き（9:00）に影響大。前日にポジション調整しておくと安心。",
    },
    "中国GDP": {
        "emoji": "🇨🇳", "country": "cn",
        "title": "中国GDP（国内総生産）",
        "release": "四半期ごと（1月・4月・7月・10月）・日本時間 11:00",
        "what": "中国の四半期ごとの経済成長率。同時に小売売上高・鉱工業生産・固定資産投資も発表されることが多い。",
        "why": "世界第2位の経済大国の動向は、日本の輸出企業（自動車・機械・電子部品）の業績に直結。中国経済の減速は資源価格にも波及。",
        "scenarios": [
            ("予想を上回る（景気回復）", "資源価格上昇／豪ドル・NZドル上昇／日経は中国関連株（コマツ・ファナック等）が上昇"),
            ("予想通り", "小動き"),
            ("予想を下回る（景気減速）", "資源価格下落／豪ドル・NZドル下落／日経は中国関連株が下落／円高（リスクオフ）"),
        ],
        "watch": ["GDP前年同期比（政府目標との乖離）", "小売売上高（消費の強さ）", "鉱工業生産（生産活動）", "固定資産投資（不動産含む）"],
        "tip": "中国当局の発表する数字は『目標達成しやすいよう調整される』との見方も。あくまで参考値として扱うのが賢明。",
    },
    "中国製造業PMI": {
        "emoji": "🏭", "country": "cn",
        "title": "中国製造業PMI（購買担当者景気指数）",
        "release": "毎月月末・日本時間 10:00（公式）/ 10:45（財新）",
        "what": "中国の製造業の景況感を示す指標。50以上=景気拡大、50以下=景気縮小を意味する。『公式PMI』（国家統計局）と『財新PMI』（民間企業中心）の2種類。",
        "why": "中国の景気の先行指標。日本の素材・機械メーカーの受注動向を先読みできる。",
        "scenarios": [
            ("50以上＆改善", "豪ドル・銅価格上昇／日経の素材株（鉄鋼・化学）上昇"),
            ("50付近で小動き", "材料視されず"),
            ("50割れ＆悪化", "豪ドル・銅価格下落／日経の素材株下落／円高（リスクオフ）"),
        ],
        "watch": ["公式PMIと財新PMIの乖離", "新規受注（先行性が高い）", "雇用指数"],
        "tip": "公式PMIは国有大企業中心、財新PMIは民間中小企業中心。両方見ることで全体像が掴める。",
    },
    "全国CPI": {
        "emoji": "🇯🇵", "country": "jp",
        "title": "全国消費者物価指数（日本）",
        "release": "毎月19日前後・日本時間 8:30",
        "what": "総務省が発表する日本の消費者物価指数。総合・コア（生鮮食品除く）・コアコア（生鮮食品＋エネルギー除く）の3種類。",
        "why": "日銀の『2%物価安定目標』との比較で利上げ判断材料に。コアCPIが2%を継続して超えるかが焦点。",
        "scenarios": [
            ("予想を大幅に上回る", "円高（日銀利上げ観測）／日経下落"),
            ("予想通り", "小動き"),
            ("予想を大幅に下回る", "円安（日銀利上げ後退観測）／日経上昇"),
        ],
        "watch": ["コアCPI 前年同月比", "コアコアCPI 前年同月比（粘着的インフレ）", "サービス価格上昇率"],
        "tip": "発表は8:30、日経寄付き（9:00）の30分前なので相場に直接影響する。",
    },
    "日本GDP": {
        "emoji": "🇯🇵", "country": "jp",
        "title": "日本GDP",
        "release": "四半期ごと・日本時間 8:50（速報→改定→確定の3回発表）",
        "what": "日本の四半期ごとの経済成長率。実質GDP前期比年率が代表指標。",
        "why": "日本経済の実態を示す最重要指標。マイナス成長なら日銀の利上げが遠のく。",
        "scenarios": [
            ("予想を大幅に上回る", "円高・日経上昇"),
            ("予想通り", "小動き"),
            ("マイナス成長", "円安・日経下落（一時的）／日銀利上げ後退観測"),
        ],
        "watch": ["実質GDP前期比年率", "個人消費（GDPの過半数）", "設備投資", "輸出"],
        "tip": "速報値が最も注目される。改定値・確定値はサプライズが少ない。",
    },
    "米GDP": {
        "emoji": "📈", "country": "us",
        "title": "米GDP",
        "guide_url": "guide-us-gdp.html",
        "release": "四半期ごと・日本時間 21:30（速報→改定→確定の3回発表）",
        "what": "米国の四半期ごとの経済成長率。実質GDP前期比年率（年換算値）が代表指標。",
        "why": "米景気の実態を示す指標。市場予想との乖離でドル・株・債券が動く。",
        "scenarios": [
            ("予想を大幅に上回る", "ドル高／米長期金利上昇／株は強い経済で上昇 or 利下げ後退で下落"),
            ("予想通り", "小動き"),
            ("予想を大幅に下回る", "ドル安／米長期金利低下／株は利下げ期待で上昇 or 景気後退懸念で下落"),
        ],
        "watch": ["実質GDP前期比年率（年換算）", "個人消費", "設備投資", "GDPデフレーター（インフレ指標）"],
        "tip": "速報値（Advance）が最大のインパクト。改定値（Second/Third）はサプライズ少。",
    },
    "ISM製造業": {
        "emoji": "🏭", "country": "us",
        "title": "ISM製造業景況感指数",
        "release": "毎月月初・日本時間 23:00（夏時間）/ 24:00（冬時間）",
        "what": "ISM（全米供給管理協会）が発表する製造業の景況感指数。50以上=拡大、50以下=縮小。",
        "why": "米景気の先行指標。雇用統計・GDPに先行して景気の方向を示す。",
        "scenarios": [
            ("50超＆改善", "ドル高／株高（特にシクリカル）"),
            ("50付近で小動き", "材料視されず"),
            ("50割れ＆悪化", "ドル安／株安（景気後退懸念）"),
        ],
        "watch": ["総合指数（50との比較）", "新規受注（先行性大）", "雇用指数（NFPの先行指標）", "価格指数（インフレの先行指標）"],
        "tip": "雇用指数はNFPの先行指標として要注目。",
    },
    "ISM非製造業": {
        "emoji": "🏢", "country": "us",
        "title": "ISM非製造業景況感指数（サービス業）",
        "release": "毎月月初・日本時間 23:00（夏時間）/ 24:00（冬時間）",
        "what": "ISMが発表するサービス業の景況感指数。米GDPの約7割を占めるサービス業の動向を示す。",
        "why": "米景気の中核を示す指標。雇用統計と並ぶ重要指標。",
        "scenarios": [
            ("50超＆改善", "ドル高／株高"),
            ("50付近で小動き", "材料視されず"),
            ("50割れ", "ドル安／株安（景気後退懸念）"),
        ],
        "watch": ["総合指数", "新規受注", "雇用指数", "価格指数"],
        "tip": "製造業よりサービス業のシェアが大きく、ISM非製造業の方がGDPへの影響大。",
    },
    "PPI": {
        "emoji": "📦", "country": "us",
        "title": "米生産者物価指数（PPI）",
        "release": "毎月中旬・日本時間 21:30（夏時間）/ 22:30（冬時間）",
        "what": "米労働省が発表する生産者（卸売）段階の物価指数。CPIの先行指標。",
        "why": "PPIの上昇は1〜2か月後のCPIに波及するため、インフレの先行指標として注目される。",
        "scenarios": [
            ("予想を上回る", "ドル高・米長期金利上昇／株安"),
            ("予想通り", "小動き"),
            ("予想を下回る", "ドル安・米長期金利低下／株高"),
        ],
        "watch": ["コアPPI 前年同月比", "コアPPI 前月比"],
        "tip": "CPIの数日前に発表されることが多く、CPI予想を修正するきっかけになる。",
    },
    "小売売上高": {
        "emoji": "🛍️", "country": "us",
        "title": "米小売売上高",
        "release": "毎月中旬・日本時間 21:30（夏時間）/ 22:30（冬時間）",
        "what": "米国の小売・サービス業の売上を集計した指標。個人消費の動向を示す。",
        "why": "米GDPの約7割を占める個人消費の代表指標。FRBの政策判断にも影響。",
        "scenarios": [
            ("予想を大幅に上回る", "ドル高／株高（消費が強い）"),
            ("予想通り", "小動き"),
            ("予想を下回る", "ドル安／株安（消費低迷）"),
        ],
        "watch": ["前月比", "コア小売（自動車除く）", "コントロール・グループ（GDPに直接寄与）"],
        "tip": "コントロール・グループの方がGDPへの寄与度が高く、本質的に重要。",
    },
    "ユーロ圏GDP": {
        "emoji": "🇪🇺", "country": "eu",
        "title": "ユーロ圏GDP",
        "release": "四半期ごと・日本時間 18:00",
        "what": "ユーロ圏全体の四半期GDP。",
        "why": "ECBの利下げ判断材料。ユーロ円・ユーロドルに影響。",
        "scenarios": [
            ("予想を上回る", "ユーロ高（ECB利下げ後退観測）"),
            ("予想通り", "小動き"),
            ("予想を下回る", "ユーロ安（ECB利下げ前倒し観測）"),
        ],
        "watch": ["前期比年率", "ドイツGDP（最大経済国）"],
        "tip": "ドイツGDPと同時か近接して発表されるため、合わせて見る。",
    },
    "鉱工業生産": {
        "emoji": "🏭", "country": "jp",
        "title": "鉱工業生産（日本）",
        "release": "毎月月末・日本時間 8:50（速報）",
        "what": "経産省が発表する日本の鉱工業の生産指数。",
        "why": "日本の製造業の活動度合いを示す指標。輸出関連株や日経平均に影響。",
        "scenarios": [
            ("前月比プラス", "日経の輸出株上昇"),
            ("ほぼ横ばい", "材料視されず"),
            ("前月比マイナス", "日経の輸出株下落"),
        ],
        "watch": ["前月比", "前年同月比", "出荷・在庫指数"],
        "tip": "速報値発表後、確報値で大きく改定されることもあるので速報値の数字を過信しない。",
    },
    "貿易統計": {
        "emoji": "📦", "country": "jp",
        "title": "日本 貿易統計",
        "release": "毎月20日前後・日本時間 8:50",
        "what": "財務省が発表する日本の輸出入・貿易収支。",
        "why": "貿易黒字の推移は円需要に直結。日本企業の輸出競争力を示す。",
        "scenarios": [
            ("貿易黒字拡大", "円高圧力"),
            ("ほぼ予想通り", "材料視されず"),
            ("貿易赤字拡大", "円安圧力"),
        ],
        "watch": ["輸出 前年同月比（特に対米国・中国）", "輸入 前年同月比（資源価格の影響）", "貿易収支"],
        "tip": "日本は資源輸入国のため、原油価格上昇期には貿易赤字が膨らみ円安要因になる。",
    },
    "財新PMI": {
        "emoji": "🇨🇳", "country": "cn",
        "title": "中国 財新PMI",
        "release": "毎月月初・日本時間 10:45",
        "what": "民間企業中心の中国製造業PMI（公式PMIは国有企業中心）。",
        "why": "中国の中小企業・民間企業の景況感を反映。公式PMIとの乖離が中国経済の実態を示すヒントに。",
        "scenarios": [
            ("50超", "豪ドル上昇／日経の中国関連株上昇"),
            ("50付近", "小動き"),
            ("50割れ", "豪ドル下落／日経の中国関連株下落"),
        ],
        "watch": ["総合指数", "公式PMIとの乖離"],
        "tip": "公式PMIの翌日に発表されることが多い。両方見ることで中国経済の全体像が掴める。",
    },
}


def match_indicator_guide(event_name):
    """イベント名から該当する指標解説を検索。最も具体的にマッチするキーを返す。"""
    # 「日銀金融政策決定会合」が「日銀」より優先されるよう、キー長で降順ソート
    keys = sorted(INDICATOR_GUIDES.keys(), key=len, reverse=True)
    for key in keys:
        if key in event_name:
            return key, INDICATOR_GUIDES[key]
    return None, None


def find_upcoming_events(now_jst, days_ahead=3):
    """now_jst から days_ahead 日先までの経済イベントを返す。

    日付順・重要度順にソート。同日内では high → mid の順。
    """
    today = now_jst.date()
    # range を 0 始まりにして「発表当日」も含める（当日にプレビューが消える不具合の修正・2026-06-05）
    target_dates = [today + timedelta(days=i) for i in range(0, days_ahead + 1)]

    upcoming = []
    # 年は行が入っている表（ECONOMIC_EVENTS_<年>）で決まる＝年末に「数日先」が翌年へまたいでも拾える
    for event_date, c, imp, n, desc in dated_economic_events():
        if event_date in target_dates:
            upcoming.append({
                "date": event_date,
                "country": c,
                "importance": imp,
                "name": n,
                "desc": desc,
            })

    # 日付昇順、同日内は high 優先
    imp_rank = {"high": 0, "mid": 1}
    upcoming.sort(key=lambda x: (x["date"], imp_rank.get(x["importance"], 9)))
    return upcoming


import calendar as cal_module

# ─────────────────────────────────────────
# 出来高急増ランキング（hot-assets.html）
# ─────────────────────────────────────────
HOT_ASSETS = {
    "sectors": {
        "title": "🇺🇸 米国株セクター",
        "subtitle": "SPDR セクターETF（11業種）— どの業種に資金が流れているか",
        "symbols": [
            ("XLK", "テクノロジー"),   ("XLV", "ヘルスケア"),
            ("XLF", "金融"),            ("XLY", "一般消費財"),
            ("XLC", "通信サービス"),    ("XLI", "資本財"),
            ("XLP", "生活必需品"),      ("XLE", "エネルギー"),
            ("XLU", "公益"),            ("XLRE", "不動産"),
            ("XLB", "素材"),
        ],
    },
    "japan": {
        "title": "🇯🇵 日本株 主要銘柄",
        "subtitle": "TOPIX Core30級の代表銘柄 — 国内資金の動きを見る",
        "symbols": [
            ("7203.T", "トヨタ自動車"),    ("6758.T", "ソニーG"),
            ("8306.T", "三菱UFJ"),         ("9984.T", "ソフトバンクG"),
            ("8035.T", "東京エレクトロン"),("6861.T", "キーエンス"),
            ("9432.T", "NTT"),             ("4063.T", "信越化学"),
            ("6098.T", "リクルートHD"),    ("8058.T", "三菱商事"),
            ("8316.T", "三井住友FG"),      ("9433.T", "KDDI"),
            ("6501.T", "日立製作所"),      ("7974.T", "任天堂"),
        ],
    },
    "indices": {
        "title": "🌐 世界 主要市場",
        "subtitle": "主要インデックス — どこの市場が活況か",
        "symbols": [
            ("^N225",  "日経平均"),       ("^GSPC",  "S&P500"),
            ("^IXIC",  "ナスダック"),     ("^DJI",   "NYダウ"),
            ("^GDAXI", "独DAX"),          ("^FTSE",  "英FTSE"),
            ("^HSI",   "香港ハンセン"),   ("^STOXX50E", "欧州Stoxx50"),
        ],
    },
    "others": {
        "title": "💱 FX・コモディティ・暗号資産",
        "subtitle": "値動き率ベースのホット資産（出来高データなしの銘柄含む）",
        "symbols": [
            ("JPY=X",     "USD/JPY"),     ("EURJPY=X",  "EUR/JPY"),
            ("GBPJPY=X",  "GBP/JPY"),     ("AUDJPY=X",  "AUD/JPY"),
            ("GC=F",      "金"),          ("SI=F",      "銀"),
            ("CL=F",      "WTI原油"),     ("HG=F",      "銅"),
            ("BTC-USD",   "ビットコイン"),("ETH-USD",   "イーサリアム"),
            ("SOL-USD",   "ソラナ"),      ("XRP-USD",   "リップル"),
        ],
    },
}


def jp_hist_split_fixed(hist, closes, vols):
    """yfinance の日足（日本株）の終値・出来高から、Yahoo がまだ直していない株式分割の切れ目と単位のずれ（10倍・100倍）を直す
    （jp_splits）。分割は hist の "Stock Splits" 列（0 でない日＝倍率）。
    最後の10暦日の単位のずれがまだ戻っていない（単位が決められない）ときは (None, None)＝その銘柄は表に出さない。"""
    dates = [ts.date().isoformat() for ts in hist.index]
    sp = hist["Stock Splits"] if "Stock Splits" in hist.columns else []
    splits = [(d, float(r)) for d, r in zip(dates, sp) if r and float(r) > 0 and abs(float(r) - 1) > 1e-9]
    if jp_splits.unit_pending(dates, closes, splits):
        print("  ⚠️ 単位のずれ（10倍・100倍）が戻っていない＝この銘柄は出さない")
        return None, None
    closes, vols, breaks = jp_splits.adjust_close_volume(dates, closes, vols, splits)
    if breaks:
        print(f"  🔧 株式分割・単位のずれの補正 {breaks}")
    return closes, vols


def fetch_hot_asset(sym, name):
    """yfinanceから30日分の履歴を取得し、出来高急増率と価格変動を計算

    戻り値: dict または None
      - symbol, name: 銘柄識別
      - today_vol: 本日出来高
      - avg_vol: 20日平均出来高（本日除外）
      - surge_ratio: 急増率（today / avg）
      - change_pct: 前日比%
      - price: 終値
    """
    try:
        t = yf.Ticker(sym)
        jp = sym.endswith(".T")
        # 🆕 2026-11-19 日本株は生の終値（配当で直さない）を取り、株式分割の直しもれを jp_splits で直す。
        #   キーエンス（6861）の 1→5 の分割の日（11/18）、Yahoo は最後の1本だけ分割後の値＝この表の1位に −79.70% が出た
        #   （配当で直した値段は呼値に乗らず「直し済み」と見分けられなくなるので auto_adjust=False）
        hist = t.history(period="30d", auto_adjust=not jp)
        if hist.empty or len(hist) < 2:
            return None

        closes = [float(x) for x in hist["Close"]]
        vols = [float(x) for x in hist["Volume"]]
        if jp:
            closes, vols = jp_hist_split_fixed(hist, closes, vols)
            if closes is None:
                return None

        today_vol = vols[-1]
        base = [v for v in vols[:-1] if v == v]          # 欠け（NaN）は除く＝これまでの pandas の mean と同じ
        avg_vol = (sum(base) / len(base)) if base else 0.0
        surge_ratio = (today_vol / avg_vol) if avg_vol > 0 else 0.0

        today_close = closes[-1]
        prev_close = closes[-2]
        change_pct = ((today_close - prev_close) / prev_close * 100) if prev_close > 0 else 0.0

        return {
            "symbol": sym,
            "name": name,
            "today_vol": today_vol,
            "avg_vol": avg_vol,
            "surge_ratio": surge_ratio,
            "change_pct": change_pct,
            "price": today_close,
        }
    except Exception as e:
        print(f"  ⚠️ {sym} 取得失敗: {e}")
        return None


def fetch_hot_assets_all():
    """HOT_ASSETSの全銘柄データを取得"""
    result = {}
    for cat, info in HOT_ASSETS.items():
        print(f"  {info['title']} ({len(info['symbols'])}銘柄)...")
        rows = []
        for sym, name in info["symbols"]:
            row = fetch_hot_asset(sym, name)
            if row:
                rows.append(row)
        result[cat] = rows
    return result


def _fmt_vol(v):
    """出来高を K / M / B 表記に整形"""
    if v is None or v <= 0:
        return "—"
    if v >= 1_000_000_000:
        return f"{v/1_000_000_000:.1f}B"
    if v >= 1_000_000:
        return f"{v/1_000_000:.1f}M"
    if v >= 1_000:
        return f"{v/1_000:.1f}K"
    return f"{int(v)}"


def _surge_badge(ratio):
    """急増率を色付きバッジに"""
    if ratio <= 0:
        return '<span class="badge-vol badge-na">—</span>'
    if ratio >= 3.0:
        return f'<span class="badge-vol badge-hot">🔥 {ratio:.1f}×</span>'
    if ratio >= 1.8:
        return f'<span class="badge-vol badge-warm">⚡ {ratio:.1f}×</span>'
    if ratio >= 1.2:
        return f'<span class="badge-vol badge-mild">{ratio:.1f}×</span>'
    return f'<span class="badge-vol badge-calm">{ratio:.1f}×</span>'


def _change_cell(pct):
    """前日比%を色付きセルに"""
    if pct > 0:
        return f'<span style="color:#1a7f37;font-weight:600">+{pct:.2f}%</span>'
    if pct < 0:
        return f'<span style="color:#cf222e;font-weight:600">{pct:.2f}%</span>'
    return f'<span style="color:#57606a">{pct:.2f}%</span>'


def _build_hot_rows(rows, show_volume=True):
    """カテゴリ毎のランキング行HTML生成（急増率降順）"""
    # FX系は出来高0なので、出来高なしカテゴリは値動き率|%|で並べる
    if show_volume:
        sorted_rows = sorted(rows, key=lambda r: r["surge_ratio"], reverse=True)
    else:
        sorted_rows = sorted(rows, key=lambda r: abs(r["change_pct"]), reverse=True)

    html = ""
    for i, r in enumerate(sorted_rows, 1):
        rank_color = "#bf3989" if i <= 3 else "#57606a"
        vol_cell = f'<td class="vol-cell">{_fmt_vol(r["today_vol"])}</td><td>{_surge_badge(r["surge_ratio"])}</td>' if show_volume else '<td colspan="2" style="text-align:center;color:#6e7781;font-size:.75rem">（出来高非対象）</td>'
        html += f"""
        <tr>
          <td class="rank" style="color:{rank_color}">{i}</td>
          <td class="asset-name">{r["name"]}<br><span class="asset-sym">{r["symbol"]}</span></td>
          <td class="price-cell">{r["price"]:,.2f}</td>
          <td>{_change_cell(r["change_pct"])}</td>
          {vol_cell}
        </tr>"""
    return html


def _load_rank_news():
    """ランキングの銘柄の下に出すニュース（jp-rank-news.json＝build_rank_news.py・jp-rankings / jp-highs の中で毎日作る）"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jp-rank-news.json")
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh).get("items") or {}
    except Exception:
        return {}


def _rank_news_row(news, code, asof, ncols):
    """🆕 2026-11-10 オーナー「なぜこのランキングに表示されるほど値動きをしたのか調べるのを時間を短縮するために…
    値動きの原因であろうニュースをそれぞれ3つくらいリンクを…文字も小さくして」。銘柄の行のすぐ下の小さな行
    （📄TDnet の開示・📰ニュースの見出し＝最大3本＋🔎株探のニュース一覧）。その一覧の日付の分が無ければ空文字。"""
    v = news.get(str(code)) if news else None
    if not v or v.get("asof") != asof:
        return ""
    parts = []
    for ln in (v.get("links") or [])[:3]:
        u = str(ln.get("u") or "")
        if not u.startswith("http"):
            continue
        icon = "📄" if str(ln.get("s", "")).startswith("TDnet") else "📰"
        parts.append(f'<div>{icon}<a href="{html.escape(u, quote=True)}" target="_blank" rel="noopener nofollow">'
                     f'{html.escape(str(ln.get("t", "")))}</a> <span class="jpr-news-s">{html.escape(str(ln.get("s", "")))}'
                     f' {html.escape(str(ln.get("w", "")))}</span></div>')
    if not parts:
        parts.append('<div class="jpr-news-s">この時間帯の開示・見出しは見つかりませんでした</div>')
    kab = (f'<a class="jpr-news-k" href="https://kabutan.jp/stock/news?code={html.escape(str(code), quote=True)}" '
           f'target="_blank" rel="noopener nofollow">🔎 株探のニュース一覧</a>')
    return (f'<tr class="jpr-news-row"><td></td><td colspan="{ncols - 1}"><div class="jpr-news">'
            f'{"".join(parts)}<div>{kab}</div></div></td></tr>')


def _with_news(row, news_row):
    """銘柄の行＋ニュースの行（ニュースがあれば、銘柄の行の下の線を消して1つの組に見せる）"""
    if not news_row:
        return row
    return row.replace("<tr>", '<tr class="jpr-hasnews">', 1) + news_row


RANK_NEWS_NOTE = ("📰 <b>各銘柄の下の小さな文字</b>＝その銘柄が動いた時間帯（2取引日前の15:00〜その日の15:30）に出た"
                  "会社の開示（📄TDnet）と、社名が見出しに入ったニュース（📰）を自動で集めた候補です（値動きの原因とは限りません・"
                  "最大3本）。🔎＝株探のその銘柄のニュース一覧。")


def build_jp_rankings_section(now_jst):
    """日本株 値上がり率/値下がり率 トップ20（jp-rankings.json）を hot-assets 最上段に描画。
    事実の市場データの中立提示＋教育注記（飛びつき注意）。買い/売り推奨ではない。データ無ければ空文字。"""
    import json as _json
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jp-rankings.json")
    if not os.path.exists(p):
        return ""
    try:
        d = _json.load(open(p, encoding="utf-8"))
    except Exception:
        return ""

    # 🔁 2026-11-20 「決算」の列（🔴赤字／🟢黒字）を外した＝J-Quants の財務から決めた印で、J-Quants の案内では
    #    サイトで第三者に見せるのは ×（弁護士の相談メモ⑪ の B）。高値・安値の表は 10/06 から出していない。
    #    入れ直すなら決算短信・EDINET から自分で決める（使ってよい条件を確かめてから・オーナーの OK のあと）

    news = _load_rank_news()
    asof = d.get("asof", "")

    def _rows(items, ud):
        out = ""
        for r in items:
            pct = (r.get("pct") or 0) * 100
            sign = "+" if pct >= 0 else ""
            nm = str(r.get("name", ""))[:14]
            sec = str(r.get("sector", ""))[:6]
            t1 = r.get("turnover_d1") or 0
            t2 = r.get("turnover_d2") or 0
            out += _with_news(f'<tr><td class="jpr-rk">{r.get("rank","")}</td>'
                              f'<td><div class="jpr-nm">{nm}</div><div class="jpr-meta">{r.get("code","")}・{sec}</div></td>'
                              f'<td class="jpr-pct {ud}">{sign}{pct:.1f}%</td>'
                              f'<td class="jpr-to">{t1:,.0f}<br><span class="jpr-to2">{t2:,.0f}</span></td></tr>',
                              _rank_news_row(news, r.get("code", ""), asof, 4))
        return out or '<tr><td colspan="4" style="text-align:center;color:#6e7781;padding:16px">データ取得中…</td></tr>'

    head = ('<tr><th>#</th><th>銘柄</th><th style="text-align:right">騰落率</th>'
            '<th style="text-align:right">代金億<br><span style="font-weight:400;font-size:.62rem">前/前々</span></th></tr>')
    asof = d.get("asof", "")
    up = _rows(d.get("gainers", []), "up")
    down = _rows(d.get("losers", []), "down")

    # 🆕 2026-07-21 人気急上昇（相対出来高）＝「注目の計測」の中立提示。推奨ではない。
    #   罠フラグ（仕手的形状の判定）は公開しない方針（オーナー決定 2026-07-21）＝検証は非公開の Q22 で。
    def _hot_rows(items):
        out = ""
        for r in items:
            pct = (r.get("pct") or 0) * 100
            sign = "+" if pct >= 0 else ""
            ud = "up" if pct >= 0 else "down"
            nm = str(r.get("name", ""))[:14]
            sec = str(r.get("sector", ""))[:6]
            out += _with_news(f'<tr><td class="jpr-rk">{r.get("rank","")}</td>'
                              f'<td><div class="jpr-nm">{nm}</div><div class="jpr-meta">{r.get("code","")}・{sec}</div></td>'
                              f'<td class="jpr-pct" style="text-align:right">×{r.get("relvol","")}</td>'
                              f'<td class="jpr-pct {ud}">{sign}{pct:.1f}%</td>'
                              f'<td class="jpr-to">{(r.get("turnover_d1") or 0):,.0f}</td></tr>',
                              _rank_news_row(news, r.get("code", ""), asof, 5))
        return out

    hot_items = d.get("hot", [])
    hot_block = ""
    if hot_items:
        hot_head = ('<tr><th>#</th><th>銘柄</th><th style="text-align:right">出来高<br>'
                    '<span style="font-weight:400;font-size:.62rem">平常比(倍)</span></th>'
                    '<th style="text-align:right">騰落率</th><th style="text-align:right">代金億</th></tr>')
        hot_block = f"""
    <div class="jprank-col" style="margin-top:18px"><h3>🔥 人気急上昇 TOP20（お金の集まり方が平常時の何倍か）</h3>
      <div class="table-wrap"><table class="jprank-table"><thead>{hot_head}</thead><tbody>{_hot_rows(hot_items)}</tbody></table></div>
      <div class="jprank-foot" style="margin-top:8px">「出来高 平常比」＝当日の出来高が直前20営業日平均の何倍か（売買代金10億円未満の薄商い銘柄は掲載対象外）。
      <b>⚠️ 人気＝注目が集まっているという事実の計測であり、良い投資対象という意味ではありません。</b>急騰・人気化した銘柄への飛びつきは、当サイトの過去データ検証でも繰り返し不利側でした（高値づかみ・その後の急反落）。出来高の異常な急増には、材料への正当な反応の場合も、短期資金の過熱や不自然な値動きの場合もあり、この表だけでは区別できません。
      ▶ <a href="guide-volume.html">出来高の見方</a> ／ <a href="guide-indicator-combos.html">指標の組み合わせ検証</a> ／ <a href="guide-position-sizing.html">ポジションサイズの考え方</a></div>
    </div>"""

    return f"""
  <section class="jprank">
    <div class="jprank-h">💹 日本株 値上がり率・値下がり率 ランキング</div>
    <div class="jprank-sub">流動性上位 約400銘柄 ／ 前日比（{asof} 終値・自動集計／無保証）。<b>売買代金＝終値×出来高の概算（億円・上＝前日／下＝前々日）</b>。
    <b>⚠️ 大きく動いた銘柄＝良い投資対象ではありません</b>（素の値上がり率上位は飛びつき高値づかみ・落ちるナイフになりやすい）。これは事実の市場データで、特定銘柄の売買推奨や投資助言ではありません。<br>{RANK_NEWS_NOTE}</div>
    <div class="jprank-grid">
      <div class="jprank-col up"><h3>📈 値上がり率 TOP20</h3>
        <div class="table-wrap"><table class="jprank-table"><thead>{head}</thead><tbody>{up}</tbody></table></div></div>
      <div class="jprank-col down"><h3>📉 値下がり率 TOP20</h3>
        <div class="table-wrap"><table class="jprank-table"><thead>{head}</thead><tbody>{down}</tbody></table></div></div>
    </div>{hot_block}
    <div class="jprank-foot">💡 売買代金の「前/前々」2日分で、出来高を伴う本物の動きか・ストップ高で薄商いかが分かります。値上がり率＋大きな売買代金は市場の注目が集まりやすい局面（＝買い推奨ではない）。
    ▶ <a href="guide-volume.html">出来高の見方</a> ／ <a href="guide-loss-cut.html">飛びつきを防ぐ損切り</a></div>
  </section>"""


def build_jp_margin_section(now_jst):
    """信用残ウォッチ（jp-margin.json＝JPX「個別銘柄信用取引残高・日々公表銘柄」日次）を hot-assets に描画。
    事実データの中立提示＋見方注記。買い/売り推奨ではない。データ無ければ空文字。jprank-* のCSSを流用。"""
    import json as _json
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jp-margin.json")
    if not os.path.exists(p):
        return ""
    try:
        d = _json.load(open(p, encoding="utf-8"))
    except Exception:
        return ""
    rows = d.get("rows", [])
    if not rows:
        return ""

    def _ratio(r):
        rt = r.get("ratio")
        if rt is None or rt >= 100:   # 売残が僅少だと倍率が極端に大きく算出されるため注記付きで省略表示
            return '<span style="color:#8b949e" title="売り残が僅少なため倍率は省略（ほぼ買いのみ）">—</span>'
        return f'{rt:g}倍'

    def _mrows(items, side):
        clr = "#cf222e" if side == "buy" else "#1a7f37"
        plk = "buy_pl" if side == "buy" else "sell_pl"
        chgk = "buy_chg" if side == "buy" else "sell_chg"
        out = ""
        for i, r in enumerate(items, 1):
            nm = str(r.get("name", ""))[:13]
            pl = r.get(plk) or 0
            chg = r.get(chgk) or 0
            csign = "+" if chg >= 0 else ""
            out += (f'<tr><td class="jpr-rk">{i}</td>'
                    f'<td><div class="jpr-nm">{nm}</div><div class="jpr-meta">{r.get("code","")}・{str(r.get("mkt",""))[:4]}</div></td>'
                    f'<td class="jpr-pct" style="color:{clr};text-align:right">{pl:.1f}%</td>'
                    f'<td style="text-align:right;white-space:nowrap">{_ratio(r)}</td>'
                    f'<td class="jpr-to" style="text-align:right">{csign}{chg:,}</td></tr>')
        return out or '<tr><td colspan="5" style="text-align:center;color:#6e7781;padding:16px">データ取得中…</td></tr>'

    buy = sorted([r for r in rows if r.get("buy_pl")], key=lambda r: -(r.get("buy_pl") or 0))[:10]
    sell = sorted([r for r in rows if r.get("sell_pl")], key=lambda r: -(r.get("sell_pl") or 0))[:10]
    head_b = ('<tr><th>#</th><th>銘柄</th><th style="text-align:right">買い残/上場</th>'
              '<th style="text-align:right">倍率</th><th style="text-align:right">前日比(株)</th></tr>')
    head_s = head_b.replace("買い残/上場", "売り残/上場")
    asof = d.get("asof", "")
    return f"""
  <section class="jprank">
    <div class="jprank-h">💳 信用残ウォッチ（信用買い残・売り残）</div>
    <div class="jprank-sub">JPX「個別銘柄信用取引残高（日々公表銘柄）」より（{asof} 申込み現在・日次／無保証）。<b>日々公表銘柄＝信用取引が過度に利用される可能性があるとして、取引所が投資家への注意喚起のため信用残高を毎日公表する銘柄</b>（規制措置の対象という意味ではありません）。「買い残/上場」「売り残/上場」＝信用残が上場株数に占める割合。<b>信用倍率＝買い残÷売り残（高い＝買い長／1未満＝売り長）</b>。これは事実の市場データで、特定銘柄の売買推奨や投資助言ではありません。</div>
    <div class="jprank-grid">
      <div class="jprank-col"><h3 style="color:#cf222e">🔴 信用買い残が多い（上場比）</h3>
        <div class="table-wrap"><table class="jprank-table"><thead>{head_b}</thead><tbody>{_mrows(buy, "buy")}</tbody></table></div></div>
      <div class="jprank-col"><h3 style="color:#1a7f37">🟢 信用売り残が多い（上場比）</h3>
        <div class="table-wrap"><table class="jprank-table"><thead>{head_s}</thead><tbody>{_mrows(sell, "sell")}</tbody></table></div></div>
    </div>
    <div class="jprank-foot">💡 信用買い残（上場比）が大きいほど、いずれ反対売買（売り）の対象となりうるため、戻り売り圧力として意識されやすい（上値の重しの目安）。逆に売り残が大きいと、買い戻し（踏み上げ）が起きやすいとされる。いずれも需給の一般的な目安であり、将来の値動きを示すものでも、買い/売り推奨でもありません。
    ▶ <a href="guide-margin-balance.html">信用残・取組の見方</a> ／ <a href="guide-loss-cut.html">飛びつきを防ぐ損切り</a></div>
  </section>"""


def build_jp_highs_section(now_jst):
    """年初来・上場来の高値と安値を更新した銘柄（jp-highs.json＝build_jp_highs.py）を hot-assets に描画。
    🆕 2026-10-06 高値（オーナー依頼）→ 同日夕に安値も（「安値の方も追加して」）。左＝高値・右＝安値（スマホは縦に並ぶ）。
    事実の市場データの中立提示＋見方の注記。買い/売り推奨ではない。データ無ければ空文字。jprank-* のCSSを流用。
    ⚠️ Yahoo の記録が上場時から揃っていない古い銘柄は「上場来」と言い切らない（listed=False は「YYYY年〜※」と出す）。
    🔁 2026-10-06 夜 全銘柄（東証プライム・スタンダード・グロース 約3,700）へ（scope="all"）。決算（赤字・黒字）は約400銘柄に
    しか無いので列を外し、銘柄の下に市場区分を出す。1つの表は売買代金の大きい順に JPH_MAX_SHOW 銘柄まで（ページを重くしない）。"""
    import json as _json
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jp-highs.json")
    if not os.path.exists(p):
        return ""
    try:
        d = _json.load(open(p, encoding="utf-8"))
    except Exception:
        return ""
    if "highs" not in d:   # 安値を足す前の形（rule 3 以前）＝作り直されるまで出さない
        return ""
    JPH_MAX_SHOW = 300
    highs, lows = d.get("highs", []), d.get("lows", [])
    asof = d.get("asof", "")
    period = d.get("period", "年初来")
    sy = str(d.get("window_start", ""))[:4]
    uni = d.get("universe", 0)

    def _name(r, badge=""):
        nm = str(r.get("name", ""))[:14]
        meta = "・".join(x for x in (r.get("code", ""), str(r.get("sector", ""))[:6], r.get("market", "")) if x)
        b = f' <span title="記録のある期間の最高値・最安値も更新">{badge}</span>' if badge and r.get("record") else ""
        return f'<td class="jph-nm"><div class="jpr-nm">{nm}{b}</div><div class="jpr-meta">{meta}</div></td>'

    def _pct(r):
        pct = (r.get("pct") or 0) * 100
        return f'<td class="jpr-pct {"up" if pct >= 0 else "down"}">{"+" if pct >= 0 else ""}{pct:.1f}%</td>'

    def _since(r):
        y = str(r.get("hist_from") or "")[:4]
        if r.get("listed"):
            return f'上場来<br><span class="jpr-to2">{y}年〜</span>'
        return f'{y}年〜<span title="Yahoo の記録がこの年からしかないため、それより前（1990年前後のバブル期など）の値とは比べていません">※</span>'

    empty = '<tr><td colspan="6" style="text-align:center;color:#6e7781;padding:16px">この日は該当なし</td></tr>'

    def _more(items):
        n = len(items) - JPH_MAX_SHOW
        return (f'<tr><td colspan="6" style="text-align:center;color:#6e7781;padding:10px">'
                f'ほか {n:,}銘柄（売買代金の大きい順に {JPH_MAX_SHOW}銘柄まで表示）</td></tr>') if n > 0 else ""

    news = _load_rank_news()

    def _rec_body(items, with_news=False):
        return "".join(
            _with_news(f'<tr><td class="jpr-rk">{i}</td>{_name(r)}'
                       f'<td class="jpr-to jph-sp-hide">{(r.get("price") or 0):,.1f}</td>{_pct(r)}'
                       f'<td class="jpr-to" style="text-align:center">{_since(r)}</td>'
                       f'<td class="jpr-to">{(r.get("turnover") or 0):,.1f}</td></tr>',
                       _rank_news_row(news, r.get("code", ""), asof, 6) if with_news else "")
            for i, r in enumerate(items[:JPH_MAX_SHOW], 1)) + _more(items) or empty

    def _ytd_body(items, badge):
        return "".join(
            f'<tr><td class="jpr-rk">{i}</td>{_name(r, badge)}'
            f'<td class="jpr-to jph-sp-hide">{(r.get("price") or 0):,.1f}</td>{_pct(r)}'
            f'<td class="jpr-to">{(r.get("prev") or 0):,.1f}<br><span class="jpr-to2">{str(r.get("prev_date",""))[5:].replace("-", "/")}</span></td>'
            f'<td class="jpr-to">{(r.get("turnover") or 0):,.1f}</td></tr>'
            for i, r in enumerate(items[:JPH_MAX_SHOW], 1)) + _more(items) or empty

    def _head(col):
        return ('<tr><th>#</th><th>銘柄</th><th class="jph-sp-hide" style="text-align:right">終値</th>'
                f'<th style="text-align:right">前日比</th>{col}<th style="text-align:right">代金億</th></tr>')

    rec_head = _head('<th style="text-align:center">比べた期間</th>')
    hi_head = _head('<th style="text-align:right">それまでの<br>高値（日付）</th>')
    lo_head = _head('<th style="text-align:right">それまでの<br>安値（日付）</th>')
    rec_hi = [r for r in highs if r.get("record")]
    rec_lo = [r for r in lows if r.get("record")]

    # 前の記録の件数（履歴は build_jp_highs.py が日ごとに1件ずつ積む。安値は 2026-10-06 夕から）
    # 対象の範囲（400銘柄の日／全銘柄の日）が違う記録とは比べない
    hist = [h for h in d.get("history", []) if h.get("date") != asof and h.get("scope") == d.get("scope")]
    prev_txt = ""
    if hist:
        h0 = hist[-1]
        lo_prev = f"・安値 {h0['ytd_low']}" if "ytd_low" in h0 else ""
        prev_txt = f"（前の記録 {h0['date'][5:].replace('-', '/')}：高値 {h0.get('ytd', 0)}{lo_prev}）"
    scroll = 'style="max-height:620px;overflow-y:auto"'
    if d.get("scope") == "all":
        ld = str(d.get("list_date", ""))
        ld_txt = f"（JPX の一覧 {int(ld[5:7])}/{int(ld[8:10])} 時点）" if len(ld) == 10 else ""
        scope_txt = (f"東証プライム・スタンダード・グロースの全上場 {d.get('listed_total', 0):,}銘柄{ld_txt}のうち、"
                     f"この日に値が取れた {uni:,}銘柄について")
    else:
        scope_txt = f"流動性上位 約{uni}銘柄（東証の全銘柄ではありません）のうち"
    return f"""
  <section class="jprank">
    <div class="jprank-h">🏔️ 高値・安値の更新銘柄（{period}・上場来）</div>
    <div class="jprank-sub">{scope_txt}、{asof} の高値（安値）＝取引時間中の値がそれまでの高値（安値）を上回った（下回った）銘柄（大引け後に自動集計／無保証）。
    <b>{period}高値・安値＝{sy}年1月以降の高値・安値</b>（日本の慣例どおり、1〜3月は前の年の1月からの「昨年来」）。並びは売買代金（終値×出来高の概算・億円）の大きい順。
    <b>この日：{period}高値 {len(highs)}銘柄・{period}安値 {len(lows)}銘柄</b>{prev_txt}。
    <b>⚠️ 高値を更新した銘柄＝良い投資対象、安値を更新した銘柄＝割安・買い場、という意味ではありません</b>。これは事実の市場データで、特定銘柄の売買推奨や投資助言ではありません。<br>{RANK_NEWS_NOTE}（上場来高値・上場来安値は、それぞれ売買代金の大きい30銘柄まで）</div>
    <div class="jprank-grid">
      <div class="jprank-col up"><h3>🏆 上場来高値・記録上の最高値 {len(rec_hi)}銘柄</h3>
        <div class="table-wrap"><table class="jprank-table"><thead>{rec_head}</thead><tbody>{_rec_body(rec_hi, True)}</tbody></table></div></div>
      <div class="jprank-col down"><h3>🔻 上場来安値・記録上の最安値 {len(rec_lo)}銘柄</h3>
        <div class="table-wrap"><table class="jprank-table"><thead>{rec_head}</thead><tbody>{_rec_body(rec_lo, True)}</tbody></table></div></div>
    </div>
    <div class="jprank-foot" style="margin-top:8px">「比べた期間」＝上場来＝東証に上場した日からの記録すべてと比べた（記録が上場から始まっていると確かめられた銘柄だけ＝2022年以降の上場は JPX の新規上場の一覧の上場日で確かめています。名証などほかの取引所から東証に来た銘柄は、それより前のほかの取引所での売買を含みません）。<b>※の銘柄は、Yahoo の記録がその年からしかなく、それより前（1990年前後のバブル期など）の値とは比べていません</b>＝上場来高値・上場来安値かどうかは確かめられていません（記録のある期間の最高値・最安値です）。</div>
    <div class="jprank-grid" style="margin-top:18px">
      <div class="jprank-col up"><h3>📈 {period}高値を更新 {len(highs)}銘柄</h3>
        <div class="table-wrap" {scroll}><table class="jprank-table"><thead>{hi_head}</thead><tbody>{_ytd_body(highs, "🏆")}</tbody></table></div></div>
      <div class="jprank-col down"><h3>📉 {period}安値を更新 {len(lows)}銘柄</h3>
        <div class="table-wrap" {scroll}><table class="jprank-table"><thead>{lo_head}</thead><tbody>{_ytd_body(lows, "🔻")}</tbody></table></div></div>
    </div>
    <div class="jprank-foot" style="margin-top:8px">🏆／🔻＝記録のある期間の最高値／最安値も更新。「それまでの高値（安値）」＝{sy}年1月〜前の営業日までの一番高い（安い）値（下はその日付）。同じ値は更新に数えません。上場から20営業日未満の銘柄・値が明らかにおかしい日・その日に売買の無かった銘柄・記録が期間の途中から始まり上場も確かめられない銘柄（期間の前半の値が無い）は数えていません。売買代金の小さい銘柄は少しの売買で高値・安値が動きやすいので、代金も合わせて見てください。</div>
    <div class="jprank-foot">💡 高値の更新は「その期間に買った人がみな含み益になり、戻り売りが出にくい」、安値の更新は「その期間に買った人がみな含み損になり、戻ったところで売りが出やすい」と言われます。一方、どちらも短期の行き過ぎのあとで反対に動くことがあり（安値更新の銘柄への逆張りは「落ちるナイフ」になりやすいとも言われます）、この表だけでは区別できません。高値更新と安値更新の銘柄数の差は、相場全体の勢いを見る目安としても使われます。
    「新高値を付けた強い株を買う」という教えを当サイトのデータで確かめた結果は、期間によって答えが割れました（前半は確認できず・後半だけプラス）＝相場の地合いしだいで、いつでも通用する決まりとは言えません。
    ▶ <a href="guide-masters-002-trend.html">順張りの教えを論文で確かめる</a> ／ <a href="guide-volume.html">出来高の見方</a> ／ <a href="guide-loss-cut.html">飛びつきを防ぐ損切り</a></div>
  </section>"""


def build_hot_assets_html(hot_data, now_jst):
    """hot-assets.html を生成 — 最上段に日本株 値上がり/値下がりランキング、続いて4カテゴリの出来高急増ランキング"""
    time_str = now_jst.strftime("%Y年%m月%d日 %H:%M JST")
    jp_rank_html = build_jp_rankings_section(now_jst)
    jp_highs_html = build_jp_highs_section(now_jst)
    jp_margin_html = build_jp_margin_section(now_jst)

    sections_html = ""
    category_order = [
        ("sectors", True),
        ("japan", True),
        ("indices", True),
        ("others", False),  # FX/コモディティ/暗号資産は出来高なしが多いので値動き率ソート
    ]

    for cat, show_vol in category_order:
        info = HOT_ASSETS[cat]
        rows = hot_data.get(cat, [])
        if not rows:
            body = '<tr><td colspan="6" style="text-align:center;color:#6e7781;padding:20px">データを取得できませんでした</td></tr>'
        else:
            body = _build_hot_rows(rows, show_volume=show_vol)

        vol_header = '<th>出来高</th><th>急増率</th>' if show_vol else '<th colspan="2">出来高</th>'
        sort_note = "出来高急増率が高い順" if show_vol else "値動き率（絶対値）が大きい順"

        sections_html += f"""
  <section class="hot-section" id="sec-{cat}">
    <h2 class="hot-title">{info["title"]}</h2>
    <p class="hot-subtitle">{info["subtitle"]} <span class="sort-note">／ {sort_note}</span></p>
    <div class="table-wrap">
      <table class="hot-table">
        <thead>
          <tr>
            <th style="width:48px">順位</th>
            <th>銘柄</th>
            <th>価格</th>
            <th>前日比</th>
            {vol_header}
          </tr>
        </thead>
        <tbody>{body}
        </tbody>
      </table>
    </div>
  </section>"""

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  {seo_head("hot-assets.html", "値上がり・値下がりランキング｜日本株の高値更新・出来高急増と世界の市場", "日本株の値上がり率・値下がり率、年初来高値・安値の更新、信用残と、米国セクター・世界指数・FX・コモディティ・暗号資産の出来高急増や値動きを毎日ランキングで更新します。")}
  {GA4_TAG}
  <style>
    *{{margin:0;padding:0;box-sizing:border-box}}
    body{{font-family:'Noto Sans JP','Segoe UI','Hiragino Sans','Yu Gothic',sans-serif;background:#ffffff;color:#1f2328;min-height:100vh}}
    header{{background:linear-gradient(135deg,#f6f8fa,#ffffff);border-bottom:1px solid #d0d7de;padding:24px 32px}}
    .header-inner{{max-width:1200px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}}
    .header-title{{font-size:1.6rem;font-weight:700;background:linear-gradient(90deg,#bf3989,#cf222e);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
    .header-meta{{font-size:.85rem;color:#57606a}}
    .header-meta span{{color:#bf3989;font-weight:600}}
    main{{max-width:1200px;margin:0 auto;padding:32px 24px}}
    .nav-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 28px}}
    .nav-btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;font-size:.95rem;font-weight:600;transition:all .2s;min-width:170px}}
    .nav-btn:hover{{border-color:#bf3989;color:#bf3989}}
    .nav-btn.current{{background:#3a1f0f;border-color:#bf3989;color:#fff}}

    .intro{{background:linear-gradient(135deg,#fff8c5,#ffffff);border:1px solid #bf3989;border-radius:12px;padding:18px 24px;margin-bottom:32px;color:#1f2328;line-height:1.75;font-size:.9rem}}
    .intro b{{color:#bf3989}}

    .hot-section{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:20px 24px;margin-bottom:24px}}
    .hot-title{{font-size:1.15rem;font-weight:700;color:#1f2328;margin-bottom:6px}}
    .hot-subtitle{{font-size:.8rem;color:#57606a;margin-bottom:16px;line-height:1.5}}
    .sort-note{{color:#6e7781;font-size:.72rem}}

    .table-wrap{{overflow-x:auto}}
    .hot-table{{width:100%;border-collapse:collapse;font-size:.85rem}}
    .hot-table thead th{{background:#ffffff;color:#57606a;font-size:.72rem;font-weight:600;text-transform:uppercase;letter-spacing:.06em;padding:10px 8px;text-align:left;border-bottom:2px solid #d0d7de}}
    .hot-table tbody td{{padding:10px 8px;border-bottom:1px solid #d0d7de;vertical-align:middle}}
    .hot-table tbody tr:hover{{background:#ffffff}}
    .rank{{font-weight:700;font-size:1rem;text-align:center}}
    .asset-name{{font-weight:600;color:#1f2328}}
    .asset-sym{{font-size:.7rem;color:#6e7781;font-weight:400}}
    .price-cell{{color:#57606a;font-variant-numeric:tabular-nums}}
    .vol-cell{{color:#57606a;font-variant-numeric:tabular-nums;font-size:.8rem}}

    .badge-vol{{display:inline-block;padding:3px 10px;border-radius:12px;font-size:.75rem;font-weight:700;font-variant-numeric:tabular-nums}}
    .badge-hot{{background:#5c1a1a;color:#cf222e;border:1px solid #da3633}}
    .badge-warm{{background:#4a2f0f;color:#bf3989;border:1px solid #9a6700}}
    .badge-mild{{background:#dafbe1;color:#1a7f37;border:1px solid #2ea043}}
    .badge-calm{{background:#ddf4ff;color:#57606a;border:1px solid #d0d7de}}
    .badge-na{{background:#ddf4ff;color:#6e7781;border:1px solid #d0d7de}}

    .jprank{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:20px 24px;margin-bottom:24px}}
    .jprank-h{{font-size:1.2rem;font-weight:700;color:#1f2328;margin-bottom:4px}}
    .jprank-sub{{font-size:.76rem;color:#57606a;margin-bottom:14px;line-height:1.65}}
    .jprank-sub b{{color:#bf3989}}
    .jprank-grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px}}
    .jprank-col h3{{font-size:1rem;margin-bottom:8px;padding-bottom:6px;border-bottom:2px solid #d0d7de}}
    .jprank-col.up h3{{color:#1a7f37}}
    .jprank-col.down h3{{color:#cf222e}}
    .jprank-table{{width:100%;border-collapse:collapse;font-size:.82rem}}
    .jprank-table th{{font-size:.66rem;color:#57606a;text-align:left;padding:6px 5px;border-bottom:2px solid #d0d7de;font-weight:600;white-space:nowrap}}
    .jprank-table td{{padding:7px 5px;border-bottom:1px solid #e1e6eb;vertical-align:top}}
    .jpr-rk{{font-weight:700;color:#6e7781;text-align:center;width:22px}}
    .jpr-nm{{font-weight:600;color:#1f2328;line-height:1.25}}
    .jpr-meta{{font-size:.66rem;color:#6e7781}}
    .jpr-pct{{font-weight:700;font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}}
    .jpr-pct.up{{color:#1a7f37}}
    .jpr-pct.down{{color:#cf222e}}
    .jpr-to{{font-variant-numeric:tabular-nums;text-align:right;font-size:.74rem;color:#1f2328;white-space:nowrap;line-height:1.2}}
    .jpr-to2{{color:#8b949e;font-size:.68rem}}
    .jpr-more{{display:block;width:100%;min-height:44px;margin:8px 0 0;border:1px solid #0969da;border-radius:10px;background:#fff;color:#0969da;font:inherit;font-size:.88rem;font-weight:700;cursor:pointer}}
    .jprank-table tr.jpr-hasnews td{{border-bottom:0;padding-bottom:2px}}
    .jprank-table tr.jpr-news-row td{{padding-top:0}}
    .jpr-news{{font-size:.66rem;line-height:1.45;color:#6e7781;word-break:break-all}}
    .jpr-news a{{color:#0969da;text-decoration:none}}
    .jpr-news a:hover{{text-decoration:underline}}
    .jpr-news-s{{color:#8b949e;white-space:nowrap}}
    .jpr-news a.jpr-news-k{{color:#6e7781}}
    body.dark .jpr-news a{{color:#58a6ff}}
    body.dark .jpr-news a.jpr-news-k,body.dark .jpr-news-s{{color:#8b949e}}
    .jprank-foot{{margin-top:14px;font-size:.76rem;color:#57606a;line-height:1.6;border-top:1px dashed #d0d7de;padding-top:10px}}
    @media(max-width:760px){{.jprank-grid{{grid-template-columns:1fr;gap:18px}}}}
    .jph-nm{{min-width:6.5em}}
    @media(max-width:600px){{.jph-sp-hide{{display:none}}}}

    footer{{background:#f6f8fa;border-top:1px solid #d0d7de;padding:20px 32px;text-align:center;font-size:.78rem;color:#6e7781}}
    footer a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
    .jump-bar{{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin:14px auto 2px;max-width:1100px}}
    .jump-bar a{{padding:4px 12px;border:1px solid #d0d7de;border-radius:999px;background:#f6f8fa;color:#57606a;font-size:.78rem;font-weight:600;text-decoration:none}}
    .jump-bar a:hover{{border-color:#0969da;color:#0969da}}
    body.dark .jump-bar a{{background:#161b22;border-color:#30363d;color:#8b949e}}
    body.dark .jump-bar a:hover{{border-color:#58a6ff;color:#58a6ff}}
    .hot-section,#sec-jp-rank,#sec-jp-highs,#sec-jp-margin,#sec-guide{{scroll-margin-top:14px}}
    @media(max-width:600px){{.header-inner{{flex-direction:column}}.hot-section{{padding:16px}}.hot-table{{font-size:.78rem}}.nav-bar{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.nav-btn{{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}}}
  </style>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2552122294306014" crossorigin="anonymous"></script>
  <!-- A8.net広告タグはここに貼る予定 -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
{FRAME_STYLE_TAG}
</head>
<body>
<div id="reading-progress"></div>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;justify-content:center">🌙</button>
{brand_header("🔥", "値上がり・値下がり（日本株・世界の市場）", time_str)}
<main>

  <!-- ナビゲーション -->
  <nav class="nav-bar">
    <a class="nav-btn" href="index.html">🏠 トップページ</a>
    <a class="nav-btn" href="political-feed.html">🚨 政治発言ライブ</a>
    <a class="nav-btn" href="track-record.html">🧪 シグナル研究</a>
    <a class="nav-btn" href="calendar.html">📅 経済カレンダー</a>
    <a class="nav-btn" href="guides.html">📚 解説記事</a>
    <a class="nav-btn" href="guide-investment-books.html">📖 投資本</a>
    <a class="nav-btn" href="holdings.html">🏦 大量保有報告</a>
    <a class="nav-btn" href="market-health.html">🩺 市場健康度</a>
    <a class="nav-btn current" href="hot-assets.html">🔥 出来高急増</a>
    <a class="nav-btn" href="charts.html">📈 150年チャート</a>
    <a class="nav-btn" href="youtube-summary.html">📺 YouTube要約</a>
  </nav>

  <!-- ページ内ジャンプ（2026-07-20 UX改善: 約12,000pxの縦長ページ用の目次） -->
  <div class="jump-bar">
    <a href="#sec-jp-rank">🇯🇵 値上がり/値下がり</a>
    <a href="#sec-jp-highs">🏔️ 高値・安値更新</a>
    <a href="#sec-jp-margin">🔴 信用残</a>
    <a href="#sec-sectors">🇺🇸 米国セクター</a>
    <a href="#sec-japan">🇯🇵 主要銘柄</a>
    <a href="#sec-indices">🌐 世界指数</a>
    <a href="#sec-others">💱 FX・コモ・暗号</a>
    <a href="#sec-guide">📘 見方・活用法</a>
  </div>
<div id="sec-jp-rank">
{jp_rank_html}
</div>
<div id="sec-jp-highs">
{jp_highs_html}
</div>
<div id="sec-jp-margin">
{jp_margin_html}
</div>
  <!-- 説明 -->
  <div class="intro">
    <b>🔰 急増率（Volume Surge Ratio）</b>とは、<b>本日の出来高 ÷ 直近20営業日の平均出来高</b>のことです。
    「いつもより何倍動いているか」を示し、ニュースや思惑で注目が集まると急増します。
    <b>🔥 3倍以上は異常値</b>、⚡ 1.8倍以上は要注目、1.2倍以上はやや活況の目安。
    出来高のないFX・コモディティ・暗号資産は「値動き率」でランキングしています。
  </div>
{sections_html}

  <div id="sec-guide" style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px 28px;margin-top:24px;max-width:1100px;margin-left:auto;margin-right:auto">
    <h2 style="font-size:1.2rem;color:#2C4F8F;margin:0 0 12px;border-bottom:1px solid #d0d7de;padding-bottom:8px">📘 値上がり・値下がりの見方・活用法</h2>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">出来高は「その銘柄にどれだけ資金と関心が集まっているか」を示す、価格と並んで重要な情報です。このランキングは<strong>本日の出来高が直近20営業日の平均の何倍か（急増率）</strong>で並べており、ニュース・決算・思惑などで<strong>市場の注目が一気に集まった銘柄</strong>がひと目で分かります。「相場のどこに今、資金が向かっているか」を把握する地図として使えます。</p>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">ただし大切な注意点があります。<strong>出来高が急増している＝上がる、ではありません</strong>。急増は「注目された」という事実にすぎず、買いで急増することも、投げ売り（パニック）で急増することもあります。急騰して話題になっている銘柄に勢いで<strong>飛びつくと高値づかみ</strong>になりやすいのは、出来高急増の典型的な落とし穴です。</p>
    <ul style="margin:6px 0 14px 22px;color:#424a53;font-size:.94rem;line-height:1.85">
      <li><strong>“監視リスト”として使う</strong>：ランキングは「今日の主役」を教えてくれる入口。そこから値動き（陽線/陰線・サポートやレジスタンス）を確認してから判断するのが安全です。</li>
      <li><strong>出来高は価格を「確認」する</strong>：上昇に出来高が伴えば本物の買い、出来高を伴わない上昇は息切れしやすい、という見方が基本です。</li>
      <li><strong>急落＋出来高急増＝セリングクライマックス</strong>の可能性も。投げ売りで出来高が爆発した後に反発することもありますが、底は読めないため分割・損切り前提で。</li>
      <li>FX・コモディティ・暗号資産は本当の出来高が取れないため、ここでは<strong>値動き率</strong>でランキングしています。</li>
    </ul>
    <p style="font-size:.9rem;color:#57606a;margin-bottom:8px">▶ あわせて読む：<a href="guide-volume.html" style="color:#0969da">出来高の見方</a> ／ <a href="guide-dow-theory.html" style="color:#0969da">ダウ理論（出来高はトレンドを確認する）</a> ／ <a href="guide-loss-cut.html" style="color:#0969da">飛びつき買いを防ぐ損切りの技術</a></p>
    <p style="font-size:.8rem;color:#6e7781;margin:0">※ 本ページは市場データの提供と一般的な解説であり、特定銘柄の売買推奨や投資助言ではありません。投資判断はご自身の責任で行ってください。</p>
  </div>

</main>
<footer>
  <p>データソース: Yahoo Finance (yfinance) &nbsp;|&nbsp;
  <a href="index.html">🏠 トップページ</a> &nbsp;|&nbsp;
  本データは自動取得・表示であり、投資助言ではありません。</p>
  <p style="margin-top:8px"><a href="about.html">運営者情報</a> &nbsp;|&nbsp; <a href="privacy.html">プライバシーポリシー</a> &nbsp;|&nbsp; <a href="contact.html">お問い合わせ</a></p>
<p data-disclaimer="kinsho-v1" style="margin-top:10px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.78rem;color:#6e7781;line-height:1.6">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
</footer>
<script>(function(){{var hasExplicit=false;try{{var ss=document.styleSheets;for(var i=0;i<ss.length;i++){{try{{if(ss[i].ownerNode&&ss[i].ownerNode.getAttribute&&ss[i].ownerNode.getAttribute('data-mw-scoped')==='widget'){{continue}}var r=ss[i].cssRules||ss[i].rules;if(!r)continue;for(var j=0;j<r.length;j++){{if(r[j].selectorText&&/body\.dark[^-]/.test(r[j].selectorText+' ')){{hasExplicit=true;break}}}}}}catch(e){{}}if(hasExplicit)break}}}}catch(e){{}}if(!hasExplicit){{var s=document.createElement('style');s.textContent='body.dark{{background:#0d1117!important;color:#e6edf3!important}}body.dark header,body.dark footer,body.dark nav.nav-bar{{background:#161b22!important;color:#e6edf3!important;border-color:#30363d!important}}body.dark .nav-btn{{background:#161b22!important;border-color:#30363d!important;color:#8b949e!important}}body.dark .nav-btn:hover{{border-color:#58a6ff!important;color:#58a6ff!important}}body.dark .nav-btn.current{{background:#2C4F8F!important;border-color:#58a6ff!important;color:#fff!important}}body.dark .header-title,body.dark .header-meta,body.dark .header-meta span{{color:#e6edf3!important}}body.dark a{{color:#79c0ff!important}}body.dark h1,body.dark h2,body.dark h3,body.dark h4{{color:#e6edf3!important}}body.dark p,body.dark li,body.dark td{{color:#c9d1d9!important}}body.dark hr{{border-color:#30363d!important}}body.dark th{{background:#0d1117!important;color:#79c0ff!important}}body.dark #theme-toggle{{background:#161b22!important;border-color:#30363d!important;color:#fff!important}}body.dark *[style*="background:#fff"]:not(img),body.dark *[style*="background:#ffffff"]:not(img),body.dark *[style*="background-color:#fff"]:not(img),body.dark *[style*="background-color:#ffffff"]:not(img),body.dark *[style*="background:#f6f8fa"]:not(img),body.dark *[style*="background-color:#f6f8fa"]:not(img){{background:#161b22!important}}body.dark *[style*="border:1px solid #d0d7de"],body.dark *[style*="border-color:#d0d7de"]{{border-color:#30363d!important}}body.dark *[style*="color:#1f2328"],body.dark *[style*="color:#57606a"],body.dark *[style*="color:#6e7781"],body.dark *[style*="color:#424a53"]{{color:#e6edf3!important}}';document.head.appendChild(s)}}function setTheme(t){{document.body.classList.toggle('dark',t==='dark');var b=document.getElementById('theme-toggle');if(b)b.textContent=t==='dark'?'☀️':'🌙';try{{localStorage.setItem('theme',t)}}catch(e){{}}}}window.toggleTheme=function(){{setTheme(document.body.classList.contains('dark')?'light':'dark')}};var t='light';try{{t=localStorage.getItem('theme')||'light'}}catch(e){{}}setTheme(t);}})();</script>
<script>/* 長い表は10件まで見せ、残りはボタンで開く（2026-12-22）。JS が動かなければ全部見える */
document.querySelectorAll('.jprank-table').forEach(function(t){{var n=0,h=[];[].forEach.call(t.tBodies[0].rows,function(r){{if(!r.classList.contains('jpr-news-row'))n++;if(n>10)h.push(r)}});
if(n<14)return;h.forEach(function(r){{r.hidden=true}});var b=document.createElement('button');b.type='button';b.className='jpr-more';b.setAttribute('aria-expanded','false');b.textContent='残り'+(n-10)+'件を見る';
b.onclick=function(){{var o=b.getAttribute('aria-expanded')==='true';h.forEach(function(r){{r.hidden=o}});b.setAttribute('aria-expanded',String(!o));b.textContent=o?'残り'+(n-10)+'件を見る':'10件に戻す'}};t.parentNode.parentNode.insertBefore(b,t.parentNode.nextSibling)}});</script>
<script src="site-search.js" defer></script>
</body>
</html>"""


def build_earnings_section():
    """earnings-calendar.json を読んで「主要企業の決算予定」セクションHTMLを返す（無ければ空文字）。
    米国=Nasdaq自動取得 / 日本=キュレーション。生成は build_earnings_calendar.py 側。ここは描画のみ。"""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "earnings-calendar.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return ""
    us = data.get("us") or []
    jp = data.get("jp") or []
    if not us and not jp:
        return ""
    _dow = ["月", "火", "水", "木", "金", "土", "日"]

    def _fmt(ds):
        try:
            d = datetime.strptime(ds, "%Y-%m-%d")
            return f"{d.month}/{d.day}（{_dow[d.weekday()]}）"
        except Exception:
            return "未定"

    def _rows(items, is_jp):
        parts = []
        for e in items:
            ds = e.get("date")
            dtxt = _fmt(ds) if ds else "未定"
            name = e.get("name", "")
            code = (e.get("code") if is_jp else e.get("ticker")) or ""
            tm = e.get("time", "") or ""
            tent = ('<span style="color:#9a6700;font-size:.74rem">（予定）</span>'
                    if e.get("tentative") else "")
            parts.append(
                '<div style="display:flex;gap:8px;align-items:baseline;padding:7px 2px;border-bottom:1px solid #eaeef2">'
                f'<span style="flex:none;width:80px;font-weight:700;color:#1f6feb;font-size:.88rem">{dtxt}</span>'
                f'<span style="flex:1;color:#1f2328;font-size:.9rem;line-height:1.4">{name} '
                f'<span style="color:#6e7781;font-size:.78rem">{code}</span> {tent}</span>'
                f'<span style="flex:none;color:#57606a;font-size:.76rem;white-space:nowrap">{tm}</span>'
                "</div>")
        return "".join(parts) or '<p style="color:#6e7781;font-size:.85rem;padding:8px 2px">準備中</p>'

    updated = data.get("updated", "")
    return (
        '<div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:22px 26px;margin-top:24px">'
        '<h2 style="font-size:1.2rem;color:#2C4F8F;margin:0 0 6px;border-bottom:1px solid #d0d7de;padding-bottom:8px">📊 主要企業の決算予定</h2>'
        f'<p style="font-size:.82rem;color:#6e7781;margin:0 0 14px;line-height:1.6">米国はNasdaqより自動取得／日本は発表予定日（各社IRで確定・日程は変更の場合あり）｜更新: {updated}</p>'
        '<div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:14px 26px">'
        '<div><div style="font-weight:700;color:#1f2328;margin-bottom:4px;font-size:.98rem">🇺🇸 米国</div>'
        + _rows(us, False) + "</div>"
        '<div><div style="font-weight:700;color:#1f2328;margin-bottom:4px;font-size:.98rem">🇯🇵 日本</div>'
        + _rows(jp, True) + "</div>"
        "</div>"
        '<p style="font-size:.78rem;color:#6e7781;margin:14px 0 0;line-height:1.6">※ 決算日は予告なく変更される場合があります。最新は各社公式IRでご確認ください。本欄は情報提供であり、特定銘柄の売買推奨や投資助言ではありません。</p>'
        "</div>"
    )


def build_calendar_html(now_jst):
    """マクロ経済カレンダーページを生成（現在月＋翌月）"""
    time_str = now_jst.strftime("%Y年%m月%d日 %H:%M JST")
    cur_year = now_jst.year
    cur_month = now_jst.month
    next_month = cur_month + 1 if cur_month < 12 else 1
    next_year = cur_year if cur_month < 12 else cur_year + 1

    def events_for_month(year, month):
        # その年の表から取る（12月の「翌月」＝翌年1月は翌年の表。前の年の1月の行を出さない）
        return [(d, c, imp, n, desc) for m, d, c, imp, n, desc in economic_events_of(year) if m == month]

    def country_css(c):
        return {"jp": "jp", "us": "us", "eu": "eu", "cn": "cn"}.get(c, "us")

    def country_flag(c):
        return {"jp": "🇯🇵", "us": "🇺🇸", "eu": "🇪🇺", "uk": "🇬🇧", "cn": "🇨🇳", "au": "🇦🇺"}.get(c, "")

    def imp_star(imp):
        return "⭐" if imp == "high" else "●"

    def tag_class(imp):
        return "tag-high" if imp == "high" else "tag-mid"

    DOW_JA = ["月", "火", "水", "木", "金", "土", "日"]

    def build_month_grid(year, month, events, is_current_month):
        month_name = f"{year}年{month}月"
        first_dow, days_in_month = cal_module.monthrange(year, month)
        # Python: Monday=0, Sunday=6 → 日始まりグリッドに変換
        start_offset = (first_dow + 1) % 7  # 日曜始まり

        grid = ""
        grid += f'<div class="month-title">📆 {month_name}</div>\n'
        grid += '<div class="cal-grid">\n'
        grid += '<div class="cal-header sun">日</div><div class="cal-header">月</div><div class="cal-header">火</div><div class="cal-header">水</div><div class="cal-header">木</div><div class="cal-header">金</div><div class="cal-header sat">土</div>\n'

        # 空セル
        for _ in range(start_offset):
            grid += '<div class="cal-cell empty"></div>\n'

        for day in range(1, days_in_month + 1):
            dow = (start_offset + day - 1) % 7  # 0=日,6=土
            day_events = [(c, imp, n) for d, c, imp, n, desc in events if d == day]
            is_today = is_current_month and day == now_jst.day
            cls_extra = ""
            if is_today:
                cls_extra = " today"
            if dow == 0:
                cls_extra += " sun"
            elif dow == 6:
                cls_extra += " sat"

            grid += f'<div class="cal-cell{cls_extra}">\n'
            day_label = f"{day} ← 今日" if is_today else str(day)
            grid += f'<div class="cal-day">{day_label}</div>\n'
            for c, imp, n in day_events:
                css = country_css(c)
                star = imp_star(imp)
                short_name = n.replace("（結果発表）", "").replace("（1日目）", "①")
                if len(short_name) > 12:
                    short_name = short_name[:11] + "…"
                grid += f'<span class="cal-event {css}"><span class="imp">{star}</span> {short_name}</span>\n'
            grid += '</div>\n'

        # 末尾の空セル
        total_cells = start_offset + days_in_month
        remaining = (7 - total_cells % 7) % 7
        for _ in range(remaining):
            grid += '<div class="cal-cell empty"></div>\n'

        grid += '</div>\n'
        return grid

    def build_event_list(events, year, month):
        html = f'<p style="font-size:.95rem;font-weight:600;color:#57606a;margin-bottom:12px">📋 {month}月の重要イベント詳細</p>\n'
        html += '<div class="event-list">\n'
        seen_days = set()
        for d, c, imp, n, desc in events:
            if imp != "high":
                continue
            flag = country_flag(c)
            tag_c = "tag-" + country_css(c)
            tag_i = tag_class(imp)
            imp_label = "⭐最重要" if imp == "high" else "●重要"
            detail = desc if desc else _get_event_detail(n)
            dow_idx = cal_module.weekday(year, month, d)   # 翌月が翌年のときは翌年の曜日（cur_year だと1年ずれる）
            dow_ja = DOW_JA[dow_idx]
            html += f'''<div class="event-card">
<div class="event-date-box"><div class="event-date-day">{d}</div><div class="event-date-dow">{dow_ja}</div></div>
<div class="event-body">
<div class="event-name"><span class="event-tag {tag_c}">{flag}</span><span class="event-tag {tag_i}">{imp_label}</span> {n}</div>
<div class="event-desc">{detail}</div>
</div></div>\n'''
        html += '</div>\n'
        return html

    ev_cur = events_for_month(cur_year, cur_month)
    ev_next = events_for_month(next_year, next_month)
    grid_cur = build_month_grid(cur_year, cur_month, ev_cur, True)
    grid_next = build_month_grid(next_year, next_month, ev_next, False)
    list_cur = build_event_list(ev_cur, cur_year, cur_month)
    list_next = build_event_list(ev_next, next_year, next_month)
    earnings_section = build_earnings_section()

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  {seo_head("calendar.html", f"経済カレンダー {cur_year}年{cur_month}月〜{next_month}月", "米雇用統計・FOMC・CPI・日銀金融政策決定会合・ECB理事会・中国主要指標など、相場を動かす重要イベントを月間カレンダーで一覧表示。日本人投資家向けに重要度ランク付き。")}
  {GA4_TAG}
  <style>
    *{{margin:0;padding:0;box-sizing:border-box}}
    body{{font-family:'Noto Sans JP','Segoe UI','Hiragino Sans','Yu Gothic',sans-serif;background:#ffffff;color:#1f2328;min-height:100vh}}
    header{{background:linear-gradient(135deg,#f6f8fa,#ffffff);border-bottom:1px solid #d0d7de;padding:24px 32px}}
    .header-inner{{max-width:1200px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}}
    .header-title{{font-size:1.6rem;font-weight:700;background:linear-gradient(90deg,#1E3A6E,#2C4F8F);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
    .header-meta{{font-size:.85rem;color:#57606a}}
    .header-meta span{{color:#0969da;font-weight:600}}
    .back-link{{color:#0969da;text-decoration:none;font-size:.85rem}}
    .back-link:hover{{text-decoration:underline}}
    main{{max-width:1200px;margin:0 auto;padding:32px 24px}}
    .legend{{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:24px;padding:16px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px}}
    .legend-item{{display:flex;align-items:center;gap:6px;font-size:.82rem;color:#57606a}}
    .legend-dot{{width:10px;height:10px;border-radius:50%;display:inline-block}}
    .dot-jp{{background:#cf222e}}.dot-us{{background:#0969da}}.dot-eu{{background:#bf8700}}.dot-cn{{background:#1a7f37}}
    .month-title{{font-size:1.3rem;font-weight:700;color:#1f2328;margin-bottom:16px;padding-bottom:8px;border-bottom:2px solid #0969da;display:inline-block}}
    .cal-grid{{display:grid;grid-template-columns:repeat(7,1fr);gap:2px;margin-bottom:24px}}
    .cal-header{{background:#ffffff;padding:8px 4px;text-align:center;font-size:.75rem;font-weight:600;color:#57606a}}
    .cal-header.sun{{color:#cf222e}}.cal-header.sat{{color:#0969da}}
    .cal-cell{{background:#f6f8fa;min-height:90px;padding:6px;border:1px solid #d0d7de;transition:border-color .2s}}
    .cal-cell:hover{{border-color:#0969da}}
    .cal-cell.empty{{background:#ffffff;border-color:#f6f8fa}}
    .cal-cell.today{{border:2px solid #0969da;background:#fff8c5}}
    .cal-day{{font-size:.8rem;font-weight:600;color:#57606a;margin-bottom:4px}}
    .cal-cell.sun .cal-day{{color:#cf222e}}.cal-cell.sat .cal-day{{color:#0969da}}
    .cal-event{{font-size:.65rem;line-height:1.4;padding:2px 4px;border-radius:4px;margin-bottom:2px;display:block}}
    .cal-event.jp{{background:#ffebe9;color:#cf222e;border-left:2px solid #cf222e}}
    .cal-event.us{{background:#ddf4ff;color:#218bff;border-left:2px solid #0969da}}
    .cal-event.eu{{background:#fff8c5;color:#9a6700;border-left:2px solid #bf8700}}
    .cal-event.cn{{background:#dafbe1;color:#1a7f37;border-left:2px solid #1a7f37}}
    .cal-event .imp{{font-weight:700}}
    .event-list{{margin-top:8px}}
    .event-card{{display:flex;align-items:flex-start;gap:14px;padding:14px 16px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;margin-bottom:8px;transition:border-color .2s}}
    .event-card:hover{{border-color:#0969da}}
    .event-date-box{{min-width:52px;text-align:center;padding:8px 6px;background:#ffffff;border-radius:8px}}
    .event-date-day{{font-size:1.3rem;font-weight:700;color:#1f2328}}
    .event-date-dow{{font-size:.65rem;color:#57606a}}
    .event-body{{flex:1}}
    .event-name{{font-size:.88rem;font-weight:600;color:#1f2328;margin-bottom:4px}}
    .event-desc{{font-size:.78rem;color:#57606a;line-height:1.6}}
    .event-tag{{display:inline-block;font-size:.6rem;font-weight:600;padding:2px 6px;border-radius:4px;margin-right:4px}}
    .tag-jp{{background:#ffebe9;color:#cf222e}}.tag-us{{background:#ddf4ff;color:#218bff}}.tag-eu{{background:#fff8c5;color:#9a6700}}.tag-uk{{background:#eee0ff;color:#6639ba}}.tag-cn{{background:#dafbe1;color:#1a7f37}}
    .tag-high{{background:#da3633;color:#fff}}.tag-mid{{background:#bf8700;color:#ffffff}}
    .tab-bar{{display:flex;gap:8px;margin-bottom:20px}}
    .tab-btn{{padding:8px 20px;border:1px solid #d0d7de;border-radius:8px;background:#f6f8fa;color:#57606a;font-size:.85rem;font-weight:600;cursor:pointer;transition:all .2s}}
    .tab-btn:hover{{border-color:#0969da;color:#0969da}}
    .tab-btn.active{{background:#ddf4ff;border-color:#0969da;color:#0969da}}
    .beginner-box{{margin:24px 0;background:#ddf4ff;border:1px solid #54aeff;border-radius:8px;padding:14px 18px;font-size:.82rem;color:#1f6feb;line-height:1.8}}
    .beginner-box::before{{content:"🔰 経済指標の見方　";font-weight:700;color:#0969da}}
    footer{{background:#f6f8fa;border-top:1px solid #d0d7de;padding:20px 32px;text-align:center;font-size:.78rem;color:#6e7781}}
    footer a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
    @media(max-width:768px){{.cal-cell{{min-height:60px;padding:3px}}.cal-event{{font-size:.55rem}}.header-inner{{flex-direction:column}}}}
  .nav-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 28px}}
  .nav-btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;font-size:.95rem;font-weight:600;transition:all .2s;min-width:170px}}
  .nav-btn:hover{{border-color:#0969da;color:#0969da}}
  .nav-btn.current{{background:#1E3A6E;border-color:#1E3A6E;color:#fff}}
  .preview-banner{{display:flex;align-items:center;gap:18px;padding:18px 24px;margin-bottom:24px;background:linear-gradient(135deg,#dafbe1 0%,#ddf4ff 100%);border:1px solid #1a7f37;border-radius:12px;text-decoration:none;transition:all .2s}}
  .preview-banner:hover{{border-color:#1a7f37;background:linear-gradient(135deg,#cef0d3 0%,#b3d4ff 100%);transform:translateY(-1px)}}
  .preview-banner-icon{{font-size:2rem;flex-shrink:0}}
  .preview-banner-body{{flex:1;min-width:0}}
  .preview-banner-title{{font-size:1.05rem;font-weight:700;color:#1a7f37;margin-bottom:4px}}
  .preview-banner-desc{{font-size:.85rem;color:#424a53;line-height:1.6}}
  .preview-banner-desc strong{{color:#1f6feb}}
  .preview-banner-arrow{{font-size:1.5rem;color:#1a7f37;font-weight:700;flex-shrink:0}}
  @media(max-width:600px){{.preview-banner{{padding:14px 16px;gap:12px}}.preview-banner-icon{{font-size:1.6rem}}.preview-banner-title{{font-size:.95rem}}.preview-banner-desc{{font-size:.78rem}}.nav-bar{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.nav-btn{{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}}}
  </style>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2552122294306014" crossorigin="anonymous"></script>
  <!-- A8.net広告タグはここに貼る予定 -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
{FRAME_STYLE_TAG}
</head>
<body>
<div id="reading-progress"></div>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;justify-content:center">🌙</button>
{brand_header("📅", "経済カレンダー", time_str)}
<main>
<nav class="nav-bar">
  <a class="nav-btn" href="index.html">🏠 トップページ</a>
  <a class="nav-btn" href="political-feed.html">🚨 政治発言ライブ</a>
  <a class="nav-btn" href="track-record.html">🧪 シグナル研究</a>
  <a class="nav-btn current" href="calendar.html">📅 経済カレンダー</a>
  <a class="nav-btn" href="guides.html">📚 解説記事</a>
  <a class="nav-btn" href="guide-investment-books.html">📖 投資本</a>
  <a class="nav-btn" href="holdings.html">🏦 大量保有報告</a>
  <a class="nav-btn" href="market-health.html">🩺 市場健康度</a>
  <a class="nav-btn" href="hot-assets.html">🔥 出来高急増</a>
  <a class="nav-btn" href="charts.html">📈 150年チャート</a>
  <a class="nav-btn" href="youtube-summary.html">📺 YouTube要約</a>
</nav>

  <a href="preview.html" class="preview-banner">
    <div class="preview-banner-icon">📰</div>
    <div class="preview-banner-body">
      <div class="preview-banner-title">まもなく発表の経済指標を先に読む</div>
      <div class="preview-banner-desc">FOMC・米CPI・雇用統計・日銀会合など、近日発表される指標の<strong>結果別シナリオ</strong>を事前に解説しています。</div>
    </div>
    <div class="preview-banner-arrow">→</div>
  </a>

  <div class="legend">
    <div class="legend-item"><span class="legend-dot dot-jp"></span> 🇯🇵 日本</div>
    <div class="legend-item"><span class="legend-dot dot-us"></span> 🇺🇸 米国</div>
    <div class="legend-item"><span class="legend-dot dot-eu"></span> 🇪🇺 欧州</div>
    <div class="legend-item"><span class="legend-dot dot-cn"></span> 🇨🇳 中国</div>
    <div class="legend-item">⭐ = 最重要 ｜ ● = 重要</div>
  </div>
  <div class="tab-bar">
    <button class="tab-btn active" onclick="showMonth('cur')">{cur_month}月</button>
    <button class="tab-btn" onclick="showMonth('next')">{next_month}月</button>
  </div>
  <div class="month-section" id="month-cur">
    {grid_cur}
    {list_cur}
  </div>
  <div class="month-section" id="month-next" style="display:none">
    {grid_next}
    {list_next}
  </div>
  <div class="beginner-box">
    経済指標は発表の瞬間に株価・為替が大きく動くことがあります。特に「⭐最重要」マークの指標発表前後は値動きが荒くなりやすいため、初心者はこの時間帯の売買を避けるのが無難です。「予想値」と「実績値」の差（サプライズ）が大きいほど相場が動きます。長期投資なら日々の指標に一喜一憂せず、トレンドを確認する程度でOKです。
  </div>

  {earnings_section}

  <div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px 28px;margin-top:24px">
    <h2 style="font-size:1.2rem;color:#2C4F8F;margin:0 0 12px;border-bottom:1px solid #d0d7de;padding-bottom:8px">📘 経済カレンダーの見方・活用法</h2>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">経済指標とは、雇用・物価・景気などの「国の経済の通信簿」です。相場が動くのは指標の良し悪しそのものより、<strong>事前の「予想値」と発表された「実績値」のズレ（サプライズ）</strong>。予想を大きく上回る/下回るほど、株価や為替が瞬間的に大きく動きます。このカレンダーは、そうした<strong>“相場が動きやすい日”を前もって把握する</strong>ためのものです。</p>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">使い方はシンプルです。まず<strong>今週・来週の「⭐最重要」指標がいつあるか</strong>を確認します。そして——これは実体験からの教訓でもありますが——<strong>重要指標の直前に、新しいポジションを大きく持ち越さない</strong>こと。たとえば米雇用統計やFOMCの前夜にうっかり建てたポジションが、発表直後の急変で損切りになる、というのはよくある失敗です。発表を「跨ぐ」のか「避ける」のかを、事前に決めておくだけでリスクが大きく変わります。</p>
    <ul style="margin:6px 0 14px 22px;color:#424a53;font-size:.94rem;line-height:1.85">
      <li><strong>米雇用統計（NFP）</strong>：毎月第1金曜。米国の景気と利下げ/利上げ観測を左右し、ドル円・米国株が大きく反応。</li>
      <li><strong>米CPI（消費者物価指数）</strong>：インフレの体温計。FRBの政策見通しを通じて全市場に波及。</li>
      <li><strong>FOMC（米金融政策決定会合）</strong>：政策金利の決定。声明・会見のニュアンスまで材料に。</li>
      <li><strong>日銀金融政策決定会合</strong>：日本の金利・円相場・日本株に直結。</li>
    </ul>
    <p style="font-size:.9rem;color:#57606a;margin-bottom:8px">▶ あわせて読む：<a href="preview.html" style="color:#0969da">近日の指標プレビュー（結果別シナリオ）</a> ／ <a href="guide-fomc.html" style="color:#0969da">FOMCとは</a> ／ <a href="guide-us-cpi.html" style="color:#0969da">米CPIとは</a> ／ <a href="guide-position-sizing.html" style="color:#0969da">指標を跨がない資金管理</a></p>
    <p style="font-size:.8rem;color:#6e7781;margin:0">※ 日程は変更される場合があります。本ページは情報提供・一般的な解説であり、特定銘柄の売買推奨や投資助言ではありません。投資判断はご自身の責任で行ってください。</p>
  </div>
</main>
<footer>
  <p>📅 経済カレンダー ─ 日本人投資家のための経済指標ガイド</p>
  <p style="margin-top:6px">※ 日程は変更される場合があります ｜ 最新情報は各公式サイトでご確認ください</p>
  <p style="margin-top:6px"><a href="index.html">🏠 トップページ</a> ｜ <a href="calendar.html">📅 経済カレンダー</a> ｜ <a href="charts.html">📈 150年チャート</a> ｜ <a href="vix.html">😱 VIX恐怖指数</a> ｜ <a href="market-health.html">🩺 市場の温度</a> ｜ <a href="hot-assets.html">🔥 値上がり・値下がり</a></p>
  <p style="margin-top:8px"><a href="about.html">運営者情報</a> &nbsp;|&nbsp; <a href="privacy.html">プライバシーポリシー</a> &nbsp;|&nbsp; <a href="contact.html">お問い合わせ</a></p>
<p data-disclaimer="kinsho-v1" style="margin-top:10px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.78rem;color:#6e7781;line-height:1.6">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
</footer>
<script>
function showMonth(m) {{
  document.getElementById('month-cur').style.display = m === 'cur' ? 'block' : 'none';
  document.getElementById('month-next').style.display = m === 'next' ? 'block' : 'none';
  document.querySelectorAll('.tab-btn').forEach(function(btn) {{ btn.classList.remove('active'); }});
  event.target.classList.add('active');
}}
</script>
<script>(function(){{var hasExplicit=false;try{{var ss=document.styleSheets;for(var i=0;i<ss.length;i++){{try{{if(ss[i].ownerNode&&ss[i].ownerNode.getAttribute&&ss[i].ownerNode.getAttribute('data-mw-scoped')==='widget'){{continue}}var r=ss[i].cssRules||ss[i].rules;if(!r)continue;for(var j=0;j<r.length;j++){{if(r[j].selectorText&&/body\.dark[^-]/.test(r[j].selectorText+' ')){{hasExplicit=true;break}}}}}}catch(e){{}}if(hasExplicit)break}}}}catch(e){{}}if(!hasExplicit){{var s=document.createElement('style');s.textContent='body.dark{{background:#0d1117!important;color:#e6edf3!important}}body.dark header,body.dark footer,body.dark nav.nav-bar{{background:#161b22!important;color:#e6edf3!important;border-color:#30363d!important}}body.dark .nav-btn{{background:#161b22!important;border-color:#30363d!important;color:#8b949e!important}}body.dark .nav-btn:hover{{border-color:#58a6ff!important;color:#58a6ff!important}}body.dark .nav-btn.current{{background:#2C4F8F!important;border-color:#58a6ff!important;color:#fff!important}}body.dark .header-title,body.dark .header-meta,body.dark .header-meta span{{color:#e6edf3!important}}body.dark a{{color:#79c0ff!important}}body.dark h1,body.dark h2,body.dark h3,body.dark h4{{color:#e6edf3!important}}body.dark p,body.dark li,body.dark td{{color:#c9d1d9!important}}body.dark hr{{border-color:#30363d!important}}body.dark th{{background:#0d1117!important;color:#79c0ff!important}}body.dark #theme-toggle{{background:#161b22!important;border-color:#30363d!important;color:#fff!important}}body.dark *[style*="background:#fff"]:not(img),body.dark *[style*="background:#ffffff"]:not(img),body.dark *[style*="background-color:#fff"]:not(img),body.dark *[style*="background-color:#ffffff"]:not(img),body.dark *[style*="background:#f6f8fa"]:not(img),body.dark *[style*="background-color:#f6f8fa"]:not(img){{background:#161b22!important}}body.dark *[style*="border:1px solid #d0d7de"],body.dark *[style*="border-color:#d0d7de"]{{border-color:#30363d!important}}body.dark *[style*="color:#1f2328"],body.dark *[style*="color:#57606a"],body.dark *[style*="color:#6e7781"],body.dark *[style*="color:#424a53"]{{color:#e6edf3!important}}';document.head.appendChild(s)}}function setTheme(t){{document.body.classList.toggle('dark',t==='dark');var b=document.getElementById('theme-toggle');if(b)b.textContent=t==='dark'?'☀️':'🌙';try{{localStorage.setItem('theme',t)}}catch(e){{}}}}window.toggleTheme=function(){{setTheme(document.body.classList.contains('dark')?'light':'dark')}};var t='light';try{{t=localStorage.getItem('theme')||'light'}}catch(e){{}}setTheme(t);}})();</script>
<script src="site-search.js" defer></script>
</body>
</html>"""


# ─────────────────────────────────────────
# 経済指標プレビュー（preview.html）
#   翌日〜数日内の重要指標を事前解説する
# ─────────────────────────────────────────
def build_preview_html(now_jst):
    """翌日〜3日先までの重要経済指標を事前解説するページを生成"""
    time_str = now_jst.strftime("%Y年%m月%d日 %H:%M JST")
    upcoming = find_upcoming_events(now_jst, days_ahead=3)

    DOW_JA = ["月", "火", "水", "木", "金", "土", "日"]

    def country_flag(c):
        return {"jp": "🇯🇵", "us": "🇺🇸", "eu": "🇪🇺", "uk": "🇬🇧", "cn": "🇨🇳", "au": "🇦🇺"}.get(c, "")

    def country_label(c):
        return {"jp": "日本", "us": "米国", "eu": "欧州", "uk": "英国", "cn": "中国", "au": "豪州"}.get(c, "")

    def imp_label(imp):
        return "⭐最重要" if imp == "high" else "●重要"

    def imp_class(imp):
        return "tag-high" if imp == "high" else "tag-mid"

    def days_until(event_date):
        delta = (event_date - now_jst.date()).days
        if delta == 0:
            return "本日"
        elif delta == 1:
            return "明日"
        elif delta == 2:
            return "明後日"
        else:
            return f"{delta}日後"

    # ── 各イベント詳細カード ──
    if not upcoming:
        cards_html = '''
<div class="empty-state">
  <div class="empty-icon">🌙</div>
  <div class="empty-title">直近3日間に重要指標の予定はありません</div>
  <div class="empty-msg">
    <p>今は相場が静かに推移しやすい時期です。<br>
    長期投資のポートフォリオを見直すのに適した時間かもしれません。</p>
    <p style="margin-top:12px"><a href="calendar.html" style="color:#0969da">📅 経済カレンダー</a> で今月・来月のスケジュールを確認できます。</p>
  </div>
</div>
'''
    else:
        cards_html = ""
        for ev in upcoming:
            d = ev["date"]
            dow_idx = d.weekday()
            dow_ja = DOW_JA[dow_idx]
            flag = country_flag(ev["country"])
            country = country_label(ev["country"])
            imp_lbl = imp_label(ev["importance"])
            imp_cls = imp_class(ev["importance"])
            until = days_until(d)
            short_desc = ev["desc"] if ev["desc"] else _get_event_detail(ev["name"])

            key, guide = match_indicator_guide(ev["name"])

            if guide:
                # 詳細解説あり
                scenarios_html = ""
                for label, impact in guide["scenarios"]:
                    scenarios_html += f'''<div class="scenario">
  <div class="scenario-label">▸ {label}</div>
  <div class="scenario-impact">{impact}</div>
</div>
'''
                watch_html = "".join(f"<li>{w}</li>" for w in guide["watch"])

                cards_html += f'''
<article class="indicator-card">
  <div class="card-header">
    <div class="card-date-block">
      <div class="card-until">{until}</div>
      <div class="card-date">{d.month}/{d.day}（{dow_ja}）</div>
    </div>
    <div class="card-title-block">
      <div class="card-tags">
        <span class="event-tag tag-{ev["country"]}">{flag} {country}</span>
        <span class="event-tag {imp_cls}">{imp_lbl}</span>
      </div>
      <h2 class="card-title">{guide["emoji"]} {guide["title"]}</h2>
      <div class="card-event-name">該当イベント: {ev["name"]}</div>
    </div>
  </div>

  <div class="card-section">
    <div class="section-label">⏰ 発表タイミング</div>
    <div class="section-body">{guide["release"]}</div>
  </div>

  <div class="card-section">
    <div class="section-label">📖 どんな指標？</div>
    <div class="section-body">{guide["what"]}</div>
  </div>

  <div class="card-section">
    <div class="section-label">💡 なぜ相場を動かす？</div>
    <div class="section-body">{guide["why"]}</div>
  </div>

  <div class="card-section">
    <div class="section-label">📊 結果別シナリオ</div>
    <div class="scenarios">
      {scenarios_html}
    </div>
  </div>

  <div class="card-section">
    <div class="section-label">🔍 注目ポイント</div>
    <ul class="watch-list">
      {watch_html}
    </ul>
  </div>

  <div class="card-tip">
    <strong>💼 投資家の心得</strong>
    {guide["tip"]}
  </div>

  {f'<div class="card-guide-link"><a href="{guide["guide_url"]}">📖 {guide["title"]}を詳しく解説した記事を見る →</a></div>' if guide.get("guide_url") else ""}
</article>
'''
            else:
                # 解説辞書になし → 簡易表示
                cards_html += f'''
<article class="indicator-card simple">
  <div class="card-header">
    <div class="card-date-block">
      <div class="card-until">{until}</div>
      <div class="card-date">{d.month}/{d.day}（{dow_ja}）</div>
    </div>
    <div class="card-title-block">
      <div class="card-tags">
        <span class="event-tag tag-{ev["country"]}">{flag} {country}</span>
        <span class="event-tag {imp_cls}">{imp_lbl}</span>
      </div>
      <h2 class="card-title">{ev["name"]}</h2>
      {f'<div class="card-event-name">{short_desc}</div>' if short_desc else ""}
    </div>
  </div>
</article>
'''

    # ── ヘッダー要約 ──
    high_count = sum(1 for ev in upcoming if ev["importance"] == "high")
    mid_count = sum(1 for ev in upcoming if ev["importance"] == "mid")
    if upcoming:
        summary_html = f'''
<div class="summary-box">
  <div class="summary-num">{len(upcoming)}件の経済指標</div>
  <div class="summary-detail">
    今後3日間に発表予定 — <span class="high-count">⭐最重要 {high_count}件</span> ｜ <span class="mid-count">●重要 {mid_count}件</span>
  </div>
</div>
'''
    else:
        summary_html = ""

    # ── 🆕 2026-06-06 発表後の「結果速報」セクション（indicator-result.json 由来） ──
    # index トップのバナーが結果速報へ刷り替わるのと同一条件（verified・発表当日〜翌日）で、
    # preview.html 本体の先頭にも結果（実数値・市場反応・要約・出典）を表示する。
    # ※ これまで preview 本体は upcoming（発表前）しか描画せず、バナーから飛んでも中身が空だった不具合の修正。
    result_html = ""
    for res in _load_indicator_results(now_jst):
        r_name = res.get("name", "経済指標")
        r_flag = country_flag(res.get("country", "us"))
        r_head = res.get("headline", "")
        r_result = res.get("result", "")
        r_react = res.get("market_reaction", "")
        r_summary = res.get("summary", "")
        try:
            _ed = datetime.strptime(res.get("event_date", ""), "%Y-%m-%d")
            r_date = f"{_ed.month}/{_ed.day} 発表"
        except Exception:
            r_date = "発表済み"
        result_line = (f'<p style="font-size:.96rem;color:#1f2328;margin-bottom:12px">'
                       f'<strong style="color:#1a7f37">📌 ポイント：</strong>{r_result}</p>') if r_result else ""
        react_line = (f'<div style="background:#ddf4ff;border-left:4px solid #0969da;border-radius:6px;'
                      f'padding:14px 18px;margin-bottom:14px;font-size:.93rem;color:#1f2328;line-height:1.7">'
                      f'<strong style="color:#0969da">📈 市場の反応：</strong>{r_react}</div>') if r_react else ""
        summary_line = (f'<p style="font-size:.95rem;color:#424a53;line-height:1.85">{r_summary}</p>') if r_summary else ""
        src_list = [s for s in (res.get("sources") or []) if isinstance(s, str) and s.startswith("http")][:4]
        if src_list:
            links = "".join(
                f'<a href="{u}" target="_blank" rel="nofollow noopener" '
                f'style="color:#0969da;font-size:.82rem;margin-right:14px;word-break:break-all">🔗 '
                f'{u.split("/")[2] if "//" in u else u}</a>'
                for u in src_list
            )
            sources_html = (f'<div style="margin-top:14px"><span style="font-size:.78rem;color:#6e7781">出典：</span> '
                            f'{links}</div>')
        else:
            sources_html = ""
        result_html += f'''
<section style="background:linear-gradient(135deg,#e6ffed,#ffffff);border:1px solid #1a7f37;border-radius:14px;padding:22px 26px;margin-bottom:28px">
  <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px">
    <span style="background:#1a7f37;color:#fff;font-weight:700;font-size:.82rem;padding:4px 12px;border-radius:999px">📊 結果速報</span>
    <span style="font-size:.82rem;color:#57606a">{r_date}</span>
  </div>
  <h2 style="font-size:1.25rem;color:#1a7f37;margin-bottom:12px;line-height:1.5">{r_flag} {r_name}</h2>
  <div style="background:#ffffff;border:1px solid #1a7f37;border-radius:10px;padding:14px 18px;margin-bottom:14px;font-size:1.02rem;font-weight:700;color:#1f2328;line-height:1.6">{r_head}</div>
  {result_line}
  {react_line}
  {summary_line}
  {sources_html}
  <p style="font-size:.78rem;color:#6e7781;margin-top:14px;line-height:1.7">※ 数値は発表直後に公開情報をもとに記録したもので、確報値・改定で変わる場合があります。本内容は情報提供であり投資助言ではありません。投資判断はご自身の責任で行ってください。</p>
</section>
'''

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  {seo_head("preview.html", "まもなく発表の重要な経済指標", "米CPI・FOMC・雇用統計・日銀金融政策決定会合・ECB理事会など、明日〜数日先に発表される重要経済指標の事前解説。結果別の市場影響シナリオを日本人投資家向けに簡潔に解説。")}
  {GA4_TAG}
  <style>
    *{{margin:0;padding:0;box-sizing:border-box}}
    body{{font-family:'Noto Sans JP','Segoe UI','Hiragino Sans','Yu Gothic',sans-serif;background:#ffffff;color:#1f2328;min-height:100vh;line-height:1.7}}
    header{{background:linear-gradient(135deg,#f6f8fa,#ffffff);border-bottom:1px solid #d0d7de;padding:24px 32px}}
    .header-inner{{max-width:1100px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}}
    .header-title{{font-size:1.6rem;font-weight:700;background:linear-gradient(90deg,#1a7f37,#1f6feb);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
    .header-meta{{font-size:.85rem;color:#57606a}}
    .header-meta span{{color:#1a7f37;font-weight:600}}
    main{{max-width:1100px;margin:0 auto;padding:32px 24px}}
    .nav-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 28px}}
    .nav-btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;font-size:.95rem;font-weight:600;transition:all .2s;min-width:170px}}
    .nav-btn:hover{{border-color:#1a7f37;color:#1a7f37}}
    .nav-btn.current{{background:#dafbe1;border-color:#1a7f37;color:#1a7f37}}
    .summary-box{{background:linear-gradient(135deg,#dafbe1,#ddf4ff);border:1px solid #1a7f37;border-radius:12px;padding:20px 24px;margin-bottom:28px;text-align:center}}
    .summary-num{{font-size:1.8rem;font-weight:700;color:#1a7f37;margin-bottom:6px}}
    .summary-detail{{font-size:.95rem;color:#424a53}}
    .high-count{{color:#cf222e;font-weight:600}}
    .mid-count{{color:#bf8700;font-weight:600}}
    .indicator-card{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:14px;padding:24px 26px;margin-bottom:24px;transition:border-color .2s}}
    .indicator-card:hover{{border-color:#1a7f37}}
    .indicator-card.simple{{padding:18px 22px}}
    .card-header{{display:flex;align-items:flex-start;gap:18px;padding-bottom:18px;border-bottom:1px solid #d0d7de;margin-bottom:18px}}
    .card-date-block{{flex-shrink:0;text-align:center;background:#ffffff;border-radius:10px;padding:12px 14px;min-width:80px}}
    .card-until{{font-size:.7rem;color:#57606a;margin-bottom:2px;font-weight:600}}
    .card-date{{font-size:1.1rem;font-weight:700;color:#1a7f37}}
    .card-title-block{{flex:1;min-width:0}}
    .card-tags{{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}}
    .card-title{{font-size:1.4rem;font-weight:700;color:#1f2328;margin-bottom:4px;line-height:1.3}}
    .card-event-name{{font-size:.82rem;color:#57606a}}
    .event-tag{{display:inline-block;font-size:.7rem;font-weight:600;padding:3px 9px;border-radius:5px}}
    .tag-jp{{background:#ffebe9;color:#cf222e}}
    .tag-us{{background:#ddf4ff;color:#218bff}}
    .tag-eu{{background:#fff8c5;color:#9a6700}}
    .tag-uk{{background:#eee0ff;color:#6639ba}}
    .tag-cn{{background:#dafbe1;color:#1a7f37}}
    .tag-high{{background:#da3633;color:#fff}}
    .tag-mid{{background:#bf8700;color:#ffffff}}
    .card-section{{margin-bottom:18px}}
    .card-section:last-of-type{{margin-bottom:0}}
    .section-label{{font-size:.85rem;font-weight:700;color:#1a7f37;margin-bottom:6px}}
    .section-body{{font-size:.92rem;color:#424a53;line-height:1.75}}
    .scenarios{{display:flex;flex-direction:column;gap:10px;margin-top:8px}}
    .scenario{{background:#ffffff;border:1px solid #d0d7de;border-radius:8px;padding:12px 14px}}
    .scenario-label{{font-size:.88rem;font-weight:600;color:#1f6feb;margin-bottom:4px}}
    .scenario-impact{{font-size:.85rem;color:#424a53;line-height:1.7}}
    .watch-list{{list-style:none;padding:0;margin-top:6px}}
    .watch-list li{{padding:6px 0 6px 20px;font-size:.88rem;color:#424a53;position:relative;line-height:1.6}}
    .watch-list li::before{{content:"▸";color:#1a7f37;position:absolute;left:0;font-weight:700}}
    .card-tip{{background:#ddf4ff;border-left:3px solid #0969da;border-radius:6px;padding:12px 16px;margin-top:18px;font-size:.85rem;color:#218bff;line-height:1.7}}
    .card-tip strong{{color:#1f6feb;display:block;margin-bottom:4px}}
    .card-guide-link{{margin-top:16px;text-align:center}}
    .card-guide-link a{{display:inline-block;padding:10px 22px;background:#ffffff;border:1px solid #54aeff;border-radius:8px;color:#1f6feb;text-decoration:none;font-size:.88rem;font-weight:600;transition:all .2s}}
    .card-guide-link a:hover{{border-color:#1a7f37;color:#1a7f37;background:#ddf4ff}}
    .empty-state{{text-align:center;padding:60px 20px;background:#f6f8fa;border:1px dashed #d0d7de;border-radius:14px}}
    .empty-icon{{font-size:3rem;margin-bottom:12px}}
    .empty-title{{font-size:1.2rem;font-weight:700;color:#1f2328;margin-bottom:12px}}
    .empty-msg{{font-size:.92rem;color:#57606a;line-height:1.8}}
    .beginner-box{{margin:24px 0;background:#ddf4ff;border:1px solid #54aeff;border-radius:8px;padding:14px 18px;font-size:.85rem;color:#1f6feb;line-height:1.85}}
    .beginner-box::before{{content:"🔰 このページの使い方　";font-weight:700;color:#0969da}}
    .disclaimer{{margin-top:20px;font-size:.78rem;color:#6e7781;line-height:1.7;padding:12px 16px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:8px}}
    footer{{background:#f6f8fa;border-top:1px solid #d0d7de;padding:20px 32px;text-align:center;font-size:.78rem;color:#6e7781;margin-top:40px}}
    footer a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
    @media(max-width:768px){{
      .header-inner{{flex-direction:column;align-items:flex-start}}
      .card-header{{flex-direction:column;gap:12px}}
      .card-date-block{{align-self:flex-start;min-width:auto;padding:8px 14px}}
      .card-title{{font-size:1.2rem}}
      .indicator-card{{padding:18px 16px}}
    }}
    @media(max-width:600px){{
      .nav-bar{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
      .nav-btn{{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}
    }}
  </style>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2552122294306014" crossorigin="anonymous"></script>
  <!-- A8.net広告タグはここに貼る予定 -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
{FRAME_STYLE_TAG}
</head>
<body>
<div id="reading-progress"></div>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;justify-content:center">🌙</button>
{brand_header("📰", "まもなく発表の経済指標", time_str)}
<main>
<nav class="nav-bar">
  <a class="nav-btn" href="index.html">🏠 トップページ</a>
  <a class="nav-btn" href="political-feed.html">🚨 政治発言ライブ</a>
  <a class="nav-btn" href="track-record.html">🧪 シグナル研究</a>
  <a class="nav-btn" href="calendar.html">📅 経済カレンダー</a>
  <a class="nav-btn" href="guides.html">📚 解説記事</a>
  <a class="nav-btn" href="guide-investment-books.html">📖 投資本</a>
  <a class="nav-btn" href="holdings.html">🏦 大量保有報告</a>
  <a class="nav-btn" href="market-health.html">🩺 市場健康度</a>
  <a class="nav-btn" href="hot-assets.html">🔥 出来高急増</a>
  <a class="nav-btn" href="charts.html">📈 150年チャート</a>
  <a class="nav-btn" href="youtube-summary.html">📺 YouTube要約</a>
</nav>

  <div class="beginner-box">
    今後3日以内に発表される重要経済指標について、<strong>「どんな結果ならマーケットがどう動くか」</strong>を事前にシナリオ別に解説しています。発表の前にポジションを軽くするか、結果が出てから動くかの判断材料にお使いください。
  </div>

  {result_html}

  {summary_html}

  {cards_html}

  <div class="disclaimer">
    ※ 各シナリオは過去の傾向に基づく一般的な解説であり、実際の相場の動きを保証するものではありません。指標発表時のヘッドラインや要人発言など複数の要因で動きが変わるため、参考情報としてご活用ください。投資判断はご自身の責任で行ってください。
  </div>

</main>
<footer>
  <p>📰 経済指標プレビュー ─ 日本人投資家のための事前解説ページ</p>
  <p style="margin-top:6px">毎日更新 ｜ <a href="index.html">🏠 トップページ</a> ｜ <a href="calendar.html">📅 経済カレンダー</a> ｜ <a href="charts.html">📈 150年チャート</a> ｜ <a href="vix.html">😱 VIX</a> ｜ <a href="market-health.html">🩺 市場の温度</a> ｜ <a href="hot-assets.html">🔥 値上がり・値下がり</a></p>
  <p style="margin-top:8px"><a href="about.html">運営者情報</a> &nbsp;|&nbsp; <a href="privacy.html">プライバシーポリシー</a> &nbsp;|&nbsp; <a href="contact.html">お問い合わせ</a></p>
<p data-disclaimer="kinsho-v1" style="margin-top:10px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.78rem;color:#6e7781;line-height:1.6">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
</footer>
<script>(function(){{var hasExplicit=false;try{{var ss=document.styleSheets;for(var i=0;i<ss.length;i++){{try{{if(ss[i].ownerNode&&ss[i].ownerNode.getAttribute&&ss[i].ownerNode.getAttribute('data-mw-scoped')==='widget'){{continue}}var r=ss[i].cssRules||ss[i].rules;if(!r)continue;for(var j=0;j<r.length;j++){{if(r[j].selectorText&&/body\.dark[^-]/.test(r[j].selectorText+' ')){{hasExplicit=true;break}}}}}}catch(e){{}}if(hasExplicit)break}}}}catch(e){{}}if(!hasExplicit){{var s=document.createElement('style');s.textContent='body.dark{{background:#0d1117!important;color:#e6edf3!important}}body.dark header,body.dark footer,body.dark nav.nav-bar{{background:#161b22!important;color:#e6edf3!important;border-color:#30363d!important}}body.dark .nav-btn{{background:#161b22!important;border-color:#30363d!important;color:#8b949e!important}}body.dark .nav-btn:hover{{border-color:#58a6ff!important;color:#58a6ff!important}}body.dark .nav-btn.current{{background:#2C4F8F!important;border-color:#58a6ff!important;color:#fff!important}}body.dark .header-title,body.dark .header-meta,body.dark .header-meta span{{color:#e6edf3!important}}body.dark a{{color:#79c0ff!important}}body.dark h1,body.dark h2,body.dark h3,body.dark h4{{color:#e6edf3!important}}body.dark p,body.dark li,body.dark td{{color:#c9d1d9!important}}body.dark hr{{border-color:#30363d!important}}body.dark th{{background:#0d1117!important;color:#79c0ff!important}}body.dark #theme-toggle{{background:#161b22!important;border-color:#30363d!important;color:#fff!important}}body.dark *[style*="background:#fff"]:not(img),body.dark *[style*="background:#ffffff"]:not(img),body.dark *[style*="background-color:#fff"]:not(img),body.dark *[style*="background-color:#ffffff"]:not(img),body.dark *[style*="background:#f6f8fa"]:not(img),body.dark *[style*="background-color:#f6f8fa"]:not(img){{background:#161b22!important}}body.dark *[style*="border:1px solid #d0d7de"],body.dark *[style*="border-color:#d0d7de"]{{border-color:#30363d!important}}body.dark *[style*="color:#1f2328"],body.dark *[style*="color:#57606a"],body.dark *[style*="color:#6e7781"],body.dark *[style*="color:#424a53"]{{color:#e6edf3!important}}';document.head.appendChild(s)}}function setTheme(t){{document.body.classList.toggle('dark',t==='dark');var b=document.getElementById('theme-toggle');if(b)b.textContent=t==='dark'?'☀️':'🌙';try{{localStorage.setItem('theme',t)}}catch(e){{}}}}window.toggleTheme=function(){{setTheme(document.body.classList.contains('dark')?'light':'dark')}};var t='light';try{{t=localStorage.getItem('theme')||'light'}}catch(e){{}}setTheme(t);}})();</script>
<script src="site-search.js" defer></script>
</body>
</html>"""


def fetch_jp_10y(timeout=15):
    """財務省「国債金利情報」CSV から日本10年国債利回り(%)と基準日(YYYY-MM-DD)を返す。失敗時 (None, None)。"""
    import urllib.request
    url = "https://www.mof.go.jp/jgbs/reference/interest_rate/jgbcm.csv"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        txt = urllib.request.urlopen(req, timeout=timeout).read().decode("shift_jis", errors="replace")
    except Exception:
        return None, None
    rows = []
    for line in txt.splitlines():
        cells = line.split(",")
        # 基準日が和暦（R8.6.11 等）で、10年カラム(index10)まである行のみ
        if cells and cells[0][:1] in ("R", "H", "S") and "." in cells[0] and len(cells) > 10:
            rows.append(cells)
    if not rows:
        return None, None
    last = rows[-1]
    try:
        y10 = round(float(last[10]), 3)   # ヘッダ: 基準日,1年,2年,…,10年(=index10)
    except Exception:
        return None, None
    gdate = None
    try:
        era = last[0][0]
        y, m, d = (int(x) for x in last[0][1:].split("."))
        base = {"R": 2018, "H": 1988, "S": 1925}.get(era, 2018)  # 和暦→西暦
        gdate = f"{base + y:04d}-{m:02d}-{d:02d}"
    except Exception:
        pass
    return y10, gdate


def fetch_rate_panel(timeout=15):
    """日米10年国債利回りと金利差を返す。{us10, jp10, jp_date, diff} or None（安全フォールバック）。"""
    import urllib.request
    import json as _json
    us10 = None
    try:
        u = "https://query1.finance.yahoo.com/v8/finance/chart/%5ETNX?interval=1d&range=5d"
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        d = _json.loads(urllib.request.urlopen(req, timeout=timeout).read())
        cl = [x for x in d["chart"]["result"][0]["indicators"]["quote"][0]["close"] if x is not None]
        us10 = round(cl[-1], 3) if cl else None
    except Exception:
        us10 = None
    jp10, jp_date = fetch_jp_10y(timeout)
    if us10 is None or jp10 is None:
        return None
    # 差は表示と同じ「小数2桁」同士で計算（4.49−2.68=1.81 と読者の暗算が一致するように）
    diff = round(round(us10, 2) - round(jp10, 2), 2)
    return {"us10": us10, "jp10": jp10, "jp_date": jp_date, "diff": diff}


def fetch_curve_credit(timeout=15):
    """米イールドカーブ(3M/5Y/10Y/30Y)とクレジットの体温(HY債ETF)を Yahoo から取得（無料）。失敗時 None。"""
    import urllib.request
    import json as _json

    def _y(t):
        try:
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval=1d&range=3mo"
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            d = _json.loads(urllib.request.urlopen(req, timeout=timeout).read())["chart"]["result"][0]
            cl = [x for x in d["indicators"]["quote"][0]["close"] if x is not None]
            mp = d["meta"].get("regularMarketPrice")
            last = mp if mp is not None else (cl[-1] if cl else None)
            ago = cl[-22] if len(cl) >= 22 else (cl[0] if cl else None)
            return last, ago
        except Exception:
            return None, None

    t3m, _ = _y("%5EIRX"); t5, _ = _y("%5EFVX"); t10, t10a = _y("%5ETNX"); t30, _ = _y("%5ETYX")
    hyg, hyga = _y("HYG"); ief, iefa = _y("IEF")
    if t10 is None or t3m is None or hyg is None or ief is None:
        return None
    out = {"t3m": round(t3m, 2), "t5": round(t5, 2) if t5 else None,
           "t10": round(t10, 2), "t30": round(t30, 2) if t30 else None,
           "curve": round(t10 - t3m, 2),
           "t10_chg": round(t10 - t10a, 2) if t10a else None}
    ratio_ago = (hyga / iefa) if (hyga and iefa) else None
    out["credit_chg"] = round(((hyg / ief) / ratio_ago - 1) * 100, 2) if ratio_ago else None
    out["hyg_chg"] = round((hyg / hyga - 1) * 100, 2) if hyga else None
    return out


def build_health_chart_section():
    """市場健康度の日次推移チャート。**非 f-string**（JS の波括弧をエスケープしないため）。

    データは閲覧時に market-health-history.json を fetch する＝HTML を再生成しなくても最新になる
    （news-ticker と同じ方式）。欠測日は点を打たないので、線は切れ目として表示される。
    帯の閾値は JSON の zones＝build_health_history.ZONES が単一の真実。
    """
    return """
  <div class="section-title">📈 毎日の変化</div>
  <div style="font-size:.86rem;color:#57606a;margin:-6px 0 14px">
    背景の帯は上のカードと同じ判定基準です（発表元ごとの区分をそのまま使っています）。
    データを取得できなかった日は点を打たないため、線が切れて表示されます。
  </div>
  <div id="mh-range" style="margin-bottom:14px">
    <button class="mh-range-btn" data-days="30">1か月</button>
    <button class="mh-range-btn" data-days="90">3か月</button>
    <button class="mh-range-btn current" data-days="366">1年</button>
  </div>
  <div id="mh-charts"></div>
  <style>
    .mh-range-btn{margin-right:6px;padding:6px 14px;border:1px solid #d0d7de;border-radius:8px;
      background:#fff;color:#57606a;font-size:.86rem;cursor:pointer}
    .mh-range-btn.current{background:#2C4F8F;border-color:#2C4F8F;color:#fff;font-weight:600}
    .mh-chart-card{margin-bottom:16px;padding:16px;border:1px solid #d0d7de;border-radius:12px;background:#fff}
    .mh-chart-head{font-weight:700;margin-bottom:2px}
    .mh-chart-src{font-size:.78rem;color:#57606a;margin-bottom:10px}
    .mh-chart-wrap{position:relative;height:190px}
    .mh-chart-zones{margin-top:8px;font-size:.74rem;color:#6e7781}
    .mh-zone-chip{display:inline-block;margin-right:8px}
    .mh-zone-dot{display:inline-block;width:9px;height:9px;border-radius:2px;margin-right:3px;vertical-align:-1px}
  </style>
  <script>
  (function(){
    var DOC = null, DAYS = 366, charts = {};
    var ORDER = ['vix', 'cnn_fg', 'crypto_fg', 'buffett_us', 'touraku_ratio'];

    function hexA(hex, a){
      var r = parseInt(hex.slice(1,3),16), g = parseInt(hex.slice(3,5),16), b = parseInt(hex.slice(5,7),16);
      return 'rgba(' + r + ',' + g + ',' + b + ',' + a + ')';
    }

    function bands(zones){
      var out = {};
      zones.forEach(function(z, i){
        var box = { type: 'box', backgroundColor: hexA(z[3], 0.10), borderWidth: 0,
                    drawTime: 'beforeDatasetsDraw' };
        if (z[0] !== null) box.yMin = z[0];
        if (z[1] !== null) box.yMax = z[1];
        out['z' + i] = box;
      });
      return out;
    }

    function legend(zones){
      return zones.map(function(z){
        return '<span class="mh-zone-chip"><span class="mh-zone-dot" style="background:' +
               hexA(z[3], 0.45) + '"></span>' + z[2] + '</span>';
      }).join('');
    }

    function cutoff(){
      // 「1か月」を系列ごとに違う長さにしないため、点数ではなく**日付**で切る。
      // VIX は営業日しか点が無く、Crypto は毎日あるので、slice(-N) だと横軸が揃わない。
      var d = new Date(Date.now() - DAYS * 86400000);
      return d.toISOString().slice(0, 10);
    }

    function draw(key){
      var s = DOC.series[key];
      var from = cutoff();
      var pts = s.points.filter(function(p){ return p[0] >= from; });
      var el = document.getElementById('mh-canvas-' + key);
      if (!el) return;
      if (charts[key]) charts[key].destroy();
      charts[key] = new Chart(el.getContext('2d'), {
        type: 'line',
        data: {
          labels: pts.map(function(p){ return p[0]; }),
          datasets: [{
            label: s.label,
            data: pts.map(function(p){ return p[1]; }),
            borderColor: '#1E3A6E',
            borderWidth: 2,
            pointRadius: 0,
            pointHoverRadius: 4,
            spanGaps: false,
            tension: 0.15
          }]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          interaction: { mode: 'index', intersect: false },
          plugins: {
            legend: { display: false },
            tooltip: { backgroundColor: 'rgba(22,27,34,0.95)', borderColor: '#d0d7de', borderWidth: 1 },
            annotation: { annotations: bands(s.zones) }
          },
          scales: {
            x: { ticks: { color: '#57606a', font: { size: 10 }, maxTicksLimit: 8 },
                 grid: { display: false } },
            y: { ticks: { color: '#57606a', font: { size: 10 } },
                 grid: { color: 'rgba(140,149,159,0.18)' } }
          }
        }
      });
    }

    function render(){
      var host = document.getElementById('mh-charts');
      host.innerHTML = '';
      var drawn = 0;
      ORDER.forEach(function(key){
        var s = DOC.series[key];
        if (!s || !s.points || !s.points.length) return;
        drawn++;
        var last = s.points[s.points.length - 1];
        var card = document.createElement('div');
        card.className = 'mh-chart-card';
        card.innerHTML =
          '<div class="mh-chart-head">' + s.label + '　<span style="color:#1E3A6E">' +
            last[1] + s.unit + '</span>' +
            ' <span style="font-size:.78rem;color:#57606a;font-weight:400">(' + last[0] + ' 時点)</span></div>' +
          '<div class="mh-chart-src">出典: ' + s.source +
            (s.note ? '<br>' + s.note : '') + '</div>' +
          '<div class="mh-chart-wrap"><canvas id="mh-canvas-' + key + '"></canvas></div>' +
          '<div class="mh-chart-zones">' + legend(s.zones) + '</div>';
        host.appendChild(card);
        draw(key);
      });
      if (!drawn) {
        host.innerHTML = '<div style="color:#57606a;font-size:.9rem">まだ表示できる履歴がありません。</div>';
      }
    }

    document.getElementById('mh-range').addEventListener('click', function(e){
      var b = e.target.closest ? e.target.closest('.mh-range-btn') : null;
      if (!b || !DOC) return;
      DAYS = +b.getAttribute('data-days');
      Array.prototype.forEach.call(document.querySelectorAll('.mh-range-btn'), function(x){
        if (x === b) { x.className = 'mh-range-btn current'; } else { x.className = 'mh-range-btn'; }
      });
      render();
    });

    fetch('market-health-history.json?t=' + Date.now())
      .then(function(r){ return r.json(); })
      .then(function(d){ DOC = d; render(); })
      .catch(function(){
        document.getElementById('mh-charts').innerHTML =
          '<div style="color:#57606a;font-size:.9rem">履歴データを読み込めませんでした。</div>';
      });
  })();
  </script>
"""


def build_market_health_html(data, vix_val, touraku, now_jst):
    """市場健康度ダッシュボード（market-health.html）を生成。
    動的に取れるもの: 米VIX, 騰落レシオ, 日経/S&P500終値
    固定値（手動メンテ）: 日経VI・CNN F&G・バフェット指数・CAPE・RSI等は
    月次で手動更新する想定。下記 MANUAL_METRICS を編集することで更新する。
    """
    # ─── 手動メンテ値（月1回くらい更新する） ───
    # 更新日: 2026-04-20 時点の値
    MANUAL_METRICS = {
        "manual_date": "2026-04-20",
        "nikkei_vi": 32.9,          # 日経VI（大阪取引所）
        "cnn_fg": 68,               # CNN Fear & Greed（0-100）
        "crypto_fg": 50,            # Crypto Fear & Greed（0-100）
        "buffett_us": 232,          # 米国バフェット指数 %
        "buffett_jp": 142,          # 日本バフェット指数 %
        "cape": 36.5,               # S&P500 シラーPER
        "nikkei_per": 17.8,         # 日経平均 予想PER
    }

    def _tag(color, label):
        return f'<span class="tag" style="background:{color};color:#fff">{label}</span>'

    def _classify_nikkei_vi(v):
        if v < 20: return "#1a7f37", "落ち着き", min(v / 50 * 100, 100)
        if v < 30: return "#9a6700", "通常", v / 50 * 100
        if v < 40: return "#bf3989", "やや警戒", v / 50 * 100
        return "#da3633", "警戒", min(v / 50 * 100, 100)

    def _classify_fg(v, series="cnn_fg"):
        # 閾値の単一の真実は build_health_history.ZONES（チャートの帯と同じ基準を使う）。
        # ⚠️ CNN と alternative.me は区分が違う（2026-08-19 に両ソースの全公開値で実測）ので
        #    series を取り違えると、発表元自身のラベルと食い違う表示になる。
        return classify_zone(series, v)

    def _classify_buffett(v):
        return classify_zone("buffett_us", v)

    def _classify_cape(v):
        if v < 15: return "#1a7f37", "割安"
        if v < 22: return "#0969da", "適正"
        if v < 30: return "#9a6700", "やや割高"
        if v < 40: return "#bf3989", "歴史的高水準"
        return "#da3633", "バブル級"

    def _classify_per(v):
        if v < 13: return "#1a7f37", "割安"
        if v < 16: return "#0969da", "やや割安"
        if v < 20: return "#0969da", "適正"
        if v < 25: return "#9a6700", "やや割高"
        return "#bf3989", "割高"

    # 手動値を分類
    nvi = MANUAL_METRICS["nikkei_vi"]
    nvi_color, nvi_label, nvi_pos = _classify_nikkei_vi(nvi)
    cnn = MANUAL_METRICS["cnn_fg"]
    cnn_color, cnn_label = _classify_fg(cnn)
    cry = MANUAL_METRICS["crypto_fg"]
    cry_color, cry_label = _classify_fg(cry, "crypto_fg")  # 区分は alternative.me 自身のもの
    bfu = MANUAL_METRICS["buffett_us"]
    bfu_color, bfu_label = _classify_buffett(bfu)
    bfu_pos = min(bfu / 250 * 100, 100)
    bfj = MANUAL_METRICS["buffett_jp"]
    bfj_color, bfj_label = _classify_buffett(bfj)
    bfj_pos = min(bfj / 250 * 100, 100)
    cape = MANUAL_METRICS["cape"]
    cape_color, cape_label = _classify_cape(cape)
    cape_pos = min(cape / 50 * 100, 100)
    nper = MANUAL_METRICS["nikkei_per"]
    nper_color, nper_label = _classify_per(nper)
    nper_pos = min(nper / 30 * 100, 100)
    mdate = MANUAL_METRICS["manual_date"]

    # 米VIX。判定色とラベルは ZONES から引き、ゲージの針位置だけ表示上の都合で別に持つ。
    _VIX_PIN = [(15, 15), (20, 25), (30, 45), (40, 65), (None, 85)]
    if vix_val is None:
        vix_disp, vix_tag, vix_color, vix_pos = "N/A", _tag("#57606a", "取得不可"), "#57606a", 30
    else:
        vix_color, vix_label = classify_zone("vix", vix_val)
        vix_disp = f"{vix_val:.1f}"
        vix_tag = _tag(vix_color, vix_label)
        vix_pos = next(p for hi, p in _VIX_PIN if hi is None or vix_val < hi)

    # 騰落レシオ
    if touraku is None:
        tr_disp, tr_tag, tr_color, tr_pos = "N/A", _tag("#57606a", "取得不可"), "#57606a", 50
    elif touraku < 70:
        tr_disp, tr_tag, tr_color, tr_pos = f"{touraku}%", _tag("#1a7f37", "売られすぎ"), "#1a7f37", 15
    elif touraku < 100:
        tr_disp, tr_tag, tr_color, tr_pos = f"{touraku}%", _tag("#0969da", "適正"), "#0969da", 40
    elif touraku < 120:
        tr_disp, tr_tag, tr_color, tr_pos = f"{touraku}%", _tag("#9a6700", "やや加熱"), "#9a6700", 60
    elif touraku < 140:
        tr_disp, tr_tag, tr_color, tr_pos = f"{touraku}%", _tag("#bf3989", "買われすぎ"), "#bf3989", 80
    else:
        tr_disp, tr_tag, tr_color, tr_pos = f"{touraku}%", _tag("#da3633", "過熱"), "#da3633", 95

    date_str = now_jst.strftime('%Y年%m月%d日 %H:%M JST')

    # ④ 金融環境（金利）— 10年債は取得失敗時に当該カードのみ消える。スワップ用の政策金利は手動メンテ。
    _rp = fetch_rate_panel()

    # 政策金利（手動メンテ：中央銀行の会合時のみ更新。出典: 各中銀公式）
    # 2026-07-04 6月会合結果を反映: 日銀6/16利上げ0.75→1.00 ／ FRB6/17据え置き3.5-3.75 ／
    #   ECB6/11利上げ(預金2.25=refi2.40・反映済) ／ BOE6/17据え置き ／ RBA6/16据え置き。次回=FOMC7/28-29・日銀7/30-31
    POLICY = {"updated": "2026-07-04", "USD": 3.75, "EUR": 2.40, "GBP": 3.75, "AUD": 4.35, "JPY": 1.00}
    _swtd = "padding:10px 12px;border-bottom:1px solid #d0d7de;color:#24292f"   # 🆕 2026-11-21 色の !important を外した（HTML に直接書いた !important はどの CSS より強く、暗い表示の上書き＝page_palette が効かなかった。明るい表示の見た目は同じ）
    swap_rows = ""
    for _name, _cur in [("米ドル/円", "USD"), ("ユーロ/円", "EUR"), ("ポンド/円", "GBP"), ("豪ドル/円", "AUD")]:
        _d = round(POLICY[_cur] - POLICY["JPY"], 2)
        if _d > 0:
            _dir, _sg = "ロングで受取 / ショートで支払", "+"
        elif _d < 0:
            _dir, _sg = "ロングで支払 / ショートで受取", ""
        else:
            _dir, _sg = "ほぼ中立", ""
        _dc = "#57606a"   # 損益を連想させない中立色（コンプラ: 利益示唆の回避）
        swap_rows += (f'<tr><td style="{_swtd};font-size:1rem">{_name}</td>'
                      f'<td style="{_swtd};text-align:right;font-weight:700;font-size:1.05rem">{_sg}{_d:.2f}%</td>'
                      f'<td style="{_swtd};font-weight:600;color:{_dc};font-size:.92rem">{_dir}</td></tr>')

    bond_card = ""
    if _rp:
        bond_card = f'''      <article class="card" style="grid-column:1 / -1">
        <div class="card-header"><div class="card-title">🏦 日米10年国債 利回り比較</div><div class="card-sub">為替（ドル円）を動かす最大の要因</div></div>
        <table style="width:100%;border-collapse:collapse;margin:8px 0 4px">
          <tr><td style="padding:11px 12px;border-bottom:1px solid #d0d7de;font-size:1rem;color:#24292f">🇺🇸 米10年国債</td><td style="padding:11px 12px;border-bottom:1px solid #d0d7de;text-align:right;font-weight:700;font-size:1.1rem;color:#24292f">{_rp['us10']:.2f}%</td></tr>
          <tr><td style="padding:11px 12px;border-bottom:1px solid #d0d7de;font-size:1rem;color:#24292f">🇯🇵 日本10年国債</td><td style="padding:11px 12px;border-bottom:1px solid #d0d7de;text-align:right;font-weight:700;font-size:1.1rem;color:#24292f">{_rp['jp10']:.2f}%</td></tr>
          <tr><td style="padding:13px 12px;font-weight:700;color:#0969da;font-size:1.05rem">📊 日米金利差</td><td style="padding:13px 12px;text-align:right;font-weight:800;color:#0969da;font-size:1.5rem">{_rp['diff']:.2f}%</td></tr>
        </table>
        <p class="comment">一般に <b>金利差が開く＝円安</b>、<b>縮む＝円高</b> に傾きやすい（金利の高いドルを持つほど利息を多く得られるため）。ただし日銀・FRBの政策や市場心理でも為替は動きます。</p>
        <div class="beginner">出典: 米＝Yahoo Finance（米10年債利回り ^TNX・当日）／ 日＝財務省「国債金利情報」（{_rp['jp_date']} 基準）。差 ＝ 米 − 日。これは情報提供であり投資助言ではありません。</div>
      </article>
'''
    swap_card = f'''      <article class="card" style="grid-column:1 / -1">
        <div class="card-header"><div class="card-title">💱 主要通貨ペアの金利差（スワップの向き）</div><div class="card-sub">各国の政策金利の差 ＝ FXのスワップに効く短期金利</div></div>
        <table style="width:100%;border-collapse:collapse;margin:8px 0 4px">
          <tr><td style="padding:8px 12px;border-bottom:2px solid #d0d7de;color:#57606a;font-size:.84rem;font-weight:600">通貨ペア</td><td style="padding:8px 12px;border-bottom:2px solid #d0d7de;text-align:right;color:#57606a;font-size:.84rem;font-weight:600">政策金利差</td><td style="padding:8px 12px;border-bottom:2px solid #d0d7de;color:#57606a;font-size:.84rem;font-weight:600">スワップの向き</td></tr>
          {swap_rows}
        </table>
        <div style="font-size:.8rem;color:#57606a;margin:8px 2px 0">参考・各国政策金利（{POLICY['updated']}時点）：米 {POLICY['USD']:.2f}％／欧 {POLICY['EUR']:.2f}％／英 {POLICY['GBP']:.2f}％／豪 {POLICY['AUD']:.2f}％／日 {POLICY['JPY']:.2f}％</div>
        <p class="comment">金利の<b>高い通貨を買って（ロング）</b>低い円を売ると、その金利差ぶんのスワップを受け取れる一方、<b>反対向きでは支払い</b>になります。目安として差が大きいほどスワップも大きくなる傾向がありますが、<b>為替が逆に動けばスワップ以上の評価損が出ることもあり、スワップだけで利益が出るわけではありません</b>。</p>
        <div class="beginner">⚠️ これは各国<b>政策金利の差</b>であり、実際に付与されるスワップポイントの<b>金額はFX会社ごとに異なります</b>（手数料ぶん目減りし、ロングとショートで非対称）。政策金利は中央銀行の会合時のみ更新。これは情報提供であり投資助言ではありません。</div>
      </article>
'''
    # イールドカーブ＋クレジットの体温（Yahoo・無料。取得失敗時は当該カードのみ消える）
    _cc = fetch_curve_credit()
    curve_card = credit_card = ""
    if _cc:
        _cv = _cc["curve"]
        if _cv <= -0.05:
            cv_color, cv_label = "#da3633", "逆イールド"
        elif _cv <= 0.5:
            cv_color, cv_label = "#9a6700", "フラット気味"
        else:
            cv_color, cv_label = "#1a7f37", "順イールド（正常）"
        _t10c = _cc.get("t10_chg")
        _t10s = (f"（1か月 {'+' if _t10c >= 0 else ''}{_t10c:.2f}pt）" if _t10c is not None else "")
        _t5s = f"{_cc['t5']:.2f}％" if _cc['t5'] else "—"
        _t30s = f"{_cc['t30']:.2f}％" if _cc['t30'] else "—"
        curve_card = f'''      <article class="card">
        <div class="card-header"><div class="card-title">📐 米イールドカーブ（10年−3か月）</div><div class="card-sub">長短逆転＝景気後退の前兆とされる</div></div>
        <div class="big-num" style="color:{cv_color}">{_cc['curve']:+.2f}% {_tag(cv_color, cv_label)}</div>
        <div style="font-size:.86rem;color:#57606a;margin:6px 0 2px">3か月 {_cc['t3m']:.2f}％ ／ 5年 {_t5s} ／ 10年 {_cc['t10']:.2f}％{_t10s} ／ 30年 {_t30s}</div>
        <p class="comment">長期(10年)が短期(3か月)より高い＝<b>順イールド（正常）</b>。長短が逆転（逆イールド）すると、過去は景気後退の前に現れることが多かった指標です（必ず当たるわけではありません）。米NY連銀の景気後退モデルも10年−3か月を使用。</p>
        <div class="beginner">出典: Yahoo Finance（^IRX/^FVX/^TNX/^TYX・当日）。くわしくは <a href="guide-yield-curve.html" style="color:#1f6feb">イールドカーブ・逆イールドとは</a>。情報提供であり投資助言ではありません。</div>
      </article>
'''
        _crc = _cc.get("credit_chg")
        if _crc is None:
            cr_color, cr_label = "#57606a", "データ取得中"
        elif _crc <= -1.5:
            cr_color, cr_label = "#da3633", "警戒（クレジット悪化）"
        elif _crc < 0.5:
            cr_color, cr_label = "#9a6700", "中立"
        else:
            cr_color, cr_label = "#1a7f37", "良好（リスクオン）"
        _hc = _cc.get("hyg_chg")
        _hcs = f"{'+' if _hc >= 0 else ''}{_hc:.1f}％" if _hc is not None else "—"
        _crcs = f"{'+' if _crc >= 0 else ''}{_crc:.1f}％" if _crc is not None else "—"
        credit_card = f'''      <article class="card">
        <div class="card-header"><div class="card-title">💳 クレジットの体温（ハイイールド債）</div><div class="card-sub">スプレッド拡大＝リスクオフの早期サイン</div></div>
        <div class="big-num" style="color:{cr_color}">{_tag(cr_color, cr_label)}</div>
        <div style="font-size:.86rem;color:#57606a;margin:6px 0 2px">HY債ETF(HYG) 1か月 {_hcs} ／ 対米国債(HYG÷IEF) {_crcs}</div>
        <p class="comment">クレジットスプレッド（低格付け債と国債の利回り差）が広がると、ハイイールド債(HYG)が安全な国債(IEF)に対して値下がりします。その相対の動きで“信用の体温”を見ます。株価より先に悪化することがある早期警報です。</p>
        <div class="beginner">出典: Yahoo Finance（HYG・IEF）。精密なスプレッド(OAS)ではなくETF相対による代理指標。くわしくは <a href="guide-credit-spread.html" style="color:#1f6feb">クレジットスプレッドとは</a>。情報提供であり投資助言ではありません。</div>
      </article>
'''
    rate_section = f'''  <section class="section">
    <div class="section-title">④ お金の借りやすさ（金利・社債など）</div>
    <div class="cards">
{bond_card}{curve_card}{credit_card}{swap_card}    </div>
  </section>

'''

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
{seo_head("market-health.html", "市場の温度", "VIX・恐怖&強欲指数・バフェット指数・CAPEレシオ・騰落レシオを一画面で可視化。割高/割安/過熱/底値圏を色分け表示し、相場全体の目安をまとめて見られます。")}
{GA4_TAG}
  <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js" integrity="sha512-CQBWl4fJHWbryGE+Pc7UAxWMUMNMWzWxF4SQo9CgkJIN1kx6djDQZjh3Y8SZ1d+6I+1zze6Z7kHXO7q3UyZAWw==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/chartjs-plugin-annotation/3.0.1/chartjs-plugin-annotation.min.js" integrity="sha512-Hn1w6YiiFw6p6S2lXv6yKeqTk0PLVzeCwWY9n32beuPjQ5HLcvz5l2QsP+KilEr1ws37rCTw3bZpvfvVIeTh0Q==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
<style>
  *{{margin:0;padding:0;box-sizing:border-box}}
  body{{font-family:'Noto Sans JP','Segoe UI','Hiragino Sans','Yu Gothic','Meiryo',sans-serif;background:#ffffff;color:#1f2328;min-height:100vh;font-size:16px;line-height:1.75}}
  header{{background:linear-gradient(135deg,#f6f8fa,#ffffff);border-bottom:1px solid #d0d7de;padding:26px 32px;text-align:center}}
  .header-title{{font-size:1.9rem;font-weight:700;background:linear-gradient(90deg,#0969da,#7cf2c8);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text;margin-bottom:6px}}
  .header-meta{{font-size:1rem;color:#57606a}}
  main{{max-width:1200px;margin:0 auto;padding:32px 24px}}
  .nav-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 28px}}
  .nav-btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;font-size:.95rem;font-weight:600;transition:all .2s;min-width:170px}}
  .nav-btn:hover{{border-color:#0969da;color:#0969da}}
  .nav-btn.current{{background:#1E3A6E;border-color:#1E3A6E;color:#fff}}
  .summary{{background:linear-gradient(135deg,#fff8c5,#ffffff);border:1px solid #9a6700;border-radius:14px;padding:22px 26px;margin-bottom:28px}}
  .summary h2{{font-size:1.15rem;color:#9a6700;margin-bottom:10px}}
  .summary p{{color:#1f2328;font-size:.98rem}}
  .section{{margin-bottom:32px}}
  .section-title{{font-size:1.25rem;font-weight:700;color:#1f2328;margin-bottom:16px;padding:6px 0 6px 14px;border-left:4px solid #0969da}}
  .cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:16px}}
  .card{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:22px;transition:transform .15s,border-color .2s}}
  .card:hover{{border-color:#0969da;transform:translateY(-2px)}}
  .card-header{{display:flex;align-items:baseline;gap:10px;margin-bottom:6px;flex-wrap:wrap}}
  .card-title{{font-size:1.05rem;font-weight:700;color:#1f2328}}
  .card-sub{{font-size:.78rem;color:#57606a}}
  .big-num{{font-size:2.6rem;font-weight:800;margin:6px 0}}
  .tag{{display:inline-block;font-size:.82rem;font-weight:700;padding:4px 12px;border-radius:999px;color:#001}}
  .gauge{{position:relative;height:14px;border-radius:7px;margin:14px 0 8px;overflow:visible}}
  .gauge.fear{{background:linear-gradient(90deg,#238636 0%,#1a7f37 25%,#9a6700 50%,#cf222e 75%,#da3633 100%)}}
  .gauge.val{{background:linear-gradient(90deg,#1a7f37 0%,#0969da 40%,#9a6700 65%,#cf222e 85%,#da3633 100%)}}
  .gauge.vol{{background:linear-gradient(90deg,#1a7f37 0%,#9a6700 50%,#cf222e 75%,#da3633 100%)}}
  .gauge-pin{{position:absolute;top:-4px;width:5px;height:22px;background:#fff;border-radius:3px;transform:translateX(-50%);box-shadow:0 0 8px rgba(255,255,255,.7)}}
  .gauge-labels{{display:flex;justify-content:space-between;font-size:.7rem;color:#6e7781;margin-top:4px}}
  .comment{{font-size:.93rem;color:#424a53;margin-top:10px;line-height:1.7}}
  .beginner{{margin-top:12px;background:#ddf4ff;border:1px solid #54aeff;border-radius:8px;padding:12px 14px;font-size:.86rem;color:#1f6feb;line-height:1.75}}
  .beginner::before{{content:"🔰 初心者メモ　";font-weight:700;color:#0969da}}
  .formula{{font-family:'Consolas',monospace;background:#f6f8fa;border:1px solid #d0d7de;border-radius:6px;padding:6px 10px;font-size:.82rem;color:#218bff;margin:8px 0;display:inline-block}}
  footer{{background:#f6f8fa;border-top:1px solid #d0d7de;padding:24px 32px;text-align:center;font-size:.9rem;color:#57606a;line-height:1.85}}
  footer a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
  @media(max-width:600px){{.big-num{{font-size:2.1rem}}.header-title{{font-size:1.4rem}}.nav-bar{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.nav-btn{{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}}}
</style>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2552122294306014" crossorigin="anonymous"></script>
  <!-- A8.net広告タグはここに貼る予定 -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
{FRAME_STYLE_TAG}
</head>
<body>
<div id="reading-progress"></div>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;justify-content:center">🌙</button>
{brand_header("🩺", "市場の温度", date_str)}
<main>
  <nav class="nav-bar">
    <a class="nav-btn" href="index.html">🏠 トップページ</a>
    <a class="nav-btn" href="political-feed.html">🚨 政治発言ライブ</a>
    <a class="nav-btn" href="track-record.html">🧪 シグナル研究</a>
    <a class="nav-btn" href="calendar.html">📅 経済カレンダー</a>
    <a class="nav-btn" href="guides.html">📚 解説記事</a>
    <a class="nav-btn" href="guide-investment-books.html">📖 投資本</a>
    <a class="nav-btn" href="holdings.html">🏦 大量保有報告</a>
    <a class="nav-btn current" href="market-health.html">🩺 市場健康度</a>
    <a class="nav-btn" href="hot-assets.html">🔥 出来高急増</a>
    <a class="nav-btn" href="charts.html">📈 150年チャート</a>
    <a class="nav-btn" href="youtube-summary.html">📺 YouTube要約</a>
  </nav>

  <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin-bottom:24px">
    <a href="guide-buffett-indicator.html" style="display:inline-block;padding:9px 18px;background:#0969da;border:1px solid #0969da;border-radius:8px;color:#fff;text-decoration:none;font-size:.88rem;font-weight:600">📖 バフェット指数とは？</a>
    <a href="guide-fear-greed.html" style="display:inline-block;padding:9px 18px;background:#0969da;border:1px solid #0969da;border-radius:8px;color:#fff;text-decoration:none;font-size:.88rem;font-weight:600">📖 恐怖と強欲指数とは？</a>
    <a href="guide-vix.html" style="display:inline-block;padding:9px 18px;background:#0969da;border:1px solid #0969da;border-radius:8px;color:#fff;text-decoration:none;font-size:.88rem;font-weight:600">📖 VIX恐怖指数とは？</a>
  </div>

  <section class="summary">
    <h2>🩺 このページの見方</h2>
    <p>
      不安の大きさ・強気と弱気・割高と割安を、別々の目安で並べています。
      <b>米VIX {vix_disp}</b> ／ <b>騰落レシオ {tr_disp}</b> は毎日更新。
      その他の指標は <b>{mdate} 時点の参考値</b>（毎日は更新していません）。
      <br>● 青=適正／割安　● 橙=やや割高・過熱　● 赤=危険水準
    </p>
  </section>

  <section class="section">
    <div class="section-title">① 不安の大きさ（恐怖指数・騰落レシオ）</div>
    <div class="cards">
      <article class="card">
        <div class="card-header"><div class="card-title">😱 米国 VIX</div><div class="card-sub">S&amp;P500 オプションIV</div></div>
        <div class="big-num" style="color:{vix_color}">{vix_disp} {vix_tag}</div>
        <div class="gauge vol"><div class="gauge-pin" style="left:{vix_pos}%"></div></div>
        <div class="gauge-labels"><span>10</span><span>20</span><span>30</span><span>40</span><span>50+</span></div>
        <p class="comment">20〜25は通常モード。30超は調整警戒、40超はパニック領域。リアルタイム値。</p>
        <div class="beginner">VIXは「今後30日間にS&amp;P500がどれだけ動くと投資家が予想しているか」。高いほど不安感が強い。</div>
      </article>
      <article class="card">
        <div class="card-header"><div class="card-title">🗾 日経VI</div><div class="card-sub">日経225 オプションIV ／ {mdate}時点</div></div>
        <div class="big-num" style="color:{nvi_color}">{nvi} {_tag(nvi_color, nvi_label)}</div>
        <div class="gauge vol"><div class="gauge-pin" style="left:{nvi_pos:.0f}%"></div></div>
        <div class="gauge-labels"><span>10</span><span>20</span><span>30</span><span>40</span><span>50+</span></div>
        <p class="comment">大阪取引所が算出する日本版VIX。米VIX＋5〜10が通常。40超は警戒圏。</p>
        <div class="beginner">最新値は <a href="https://www.jpx.co.jp/markets/indices/nikkei225-vi/" target="_blank" style="color:#1f6feb">JPX公式</a></div>
      </article>
      <article class="card">
        <div class="card-header"><div class="card-title">📊 騰落レシオ（25日）</div><div class="card-sub">東証プライム</div></div>
        <div class="big-num" style="color:{tr_color}">{tr_disp} {tr_tag}</div>
        <div class="gauge fear"><div class="gauge-pin" style="left:{tr_pos}%"></div></div>
        <div class="gauge-labels"><span>30</span><span>70</span><span>100</span><span>120</span><span>170</span></div>
        <p class="comment">120%以上は買われすぎ、70%以下は売られすぎの目安。リアルタイム値。</p>
        <div class="beginner">値上がり銘柄数÷値下がり銘柄数×100。日本株の短期的な過熱感を測る定番指標。</div>
      </article>
    </div>
  </section>

  <section class="section">
    <div class="section-title">② 投資家の気分（強気か弱気か・{mdate}時点の参考値）</div>
    <div class="cards">
      <article class="card">
        <div class="card-header"><div class="card-title">📊 CNN Fear &amp; Greed</div><div class="card-sub">米国株・7指標合成</div></div>
        <div class="big-num" style="color:{cnn_color}">{cnn} {_tag(cnn_color, cnn_label)}</div>
        <div class="gauge fear"><div class="gauge-pin" style="left:{cnn}%"></div></div>
        <div class="gauge-labels"><span>0 恐怖</span><span>25</span><span>50</span><span>75</span><span>100 強欲</span></div>
        <p class="comment">0=極度の恐怖、100=極度の強欲。75超で「他人が強欲なときは恐れよ」領域。</p>
        <div class="beginner">最新値は <a href="https://edition.cnn.com/markets/fear-and-greed" target="_blank" style="color:#1f6feb">CNN公式</a></div>
      </article>
      <article class="card">
        <div class="card-header"><div class="card-title">₿ Crypto Fear &amp; Greed</div><div class="card-sub">BTC/暗号資産</div></div>
        <div class="big-num" style="color:{cry_color}">{cry} {_tag(cry_color, cry_label)}</div>
        <div class="gauge fear"><div class="gauge-pin" style="left:{cry}%"></div></div>
        <div class="gauge-labels"><span>0 恐怖</span><span>25</span><span>50</span><span>75</span><span>100 強欲</span></div>
        <p class="comment">alternative.me が公開。ボラ・出来高・SNS・ドミナンスから算出。BTC逆張りの定番指標。</p>
        <div class="beginner">最新値は <a href="https://alternative.me/crypto/fear-and-greed-index/" target="_blank" style="color:#1f6feb">alternative.me</a></div>
      </article>
    </div>
  </section>

  <section class="section">
    <div class="section-title">③ 株は割高か割安か（{mdate}時点の参考値）</div>
    <div class="cards">
      <article class="card">
        <div class="card-header"><div class="card-title">💰 バフェット指数（米）</div><div class="card-sub">株式時価総額 ÷ GDP</div></div>
        <div class="big-num" style="color:{bfu_color}">{bfu}% {_tag(bfu_color, bfu_label)}</div>
        <div class="gauge val"><div class="gauge-pin" style="left:{bfu_pos:.0f}%"></div></div>
        <div class="gauge-labels"><span>70</span><span>100</span><span>135</span><span>180</span><span>250</span></div>
        <div class="formula">米国株時価総額 (Wilshire 5000) ÷ 米GDP × 100</div>
        <p class="comment">バフェット本人「200%は火遊び」発言水準を{'超過' if bfu>=200 else '未満'}。70%以下=割安、135%以上=割高。</p>
        <div class="beginner">最新値は <a href="https://www.currentmarketvaluation.com/models/buffett-indicator.php" target="_blank" style="color:#1f6feb">currentmarketvaluation.com</a></div>
      </article>
      <article class="card">
        <div class="card-header"><div class="card-title">🗾 バフェット指数（日）</div><div class="card-sub">東証時価総額 ÷ 日本GDP</div></div>
        <div class="big-num" style="color:{bfj_color}">{bfj}% {_tag(bfj_color, bfj_label)}</div>
        <div class="gauge val"><div class="gauge-pin" style="left:{bfj_pos:.0f}%"></div></div>
        <div class="gauge-labels"><span>70</span><span>100</span><span>135</span><span>180</span><span>250</span></div>
        <div class="formula">東証全銘柄時価総額 ÷ 日本名目GDP × 100</div>
        <p class="comment">1989年バブル期で約140%。100%を超えると割高圏の目安。</p>
        <div class="beginner">JPX公表の時価総額÷内閣府公表の名目GDPで計算可能。</div>
      </article>
      <article class="card">
        <div class="card-header"><div class="card-title">📈 S&amp;P500 CAPE（シラーPER）</div><div class="card-sub">10年平均利益で算出</div></div>
        <div class="big-num" style="color:{cape_color}">{cape} {_tag(cape_color, cape_label)}</div>
        <div class="gauge val"><div class="gauge-pin" style="left:{cape_pos:.0f}%"></div></div>
        <div class="gauge-labels"><span>10</span><span>15</span><span>22</span><span>30</span><span>50+</span></div>
        <div class="formula">S&amp;P500 ÷ （過去10年のインフレ調整済みEPS平均）</div>
        <p class="comment">20世紀平均15.2。30超は歴史的高水準。2000年ITバブル期44、1929年大恐慌前32。</p>
        <div class="beginner">最新値は <a href="https://www.multpl.com/shiller-pe" target="_blank" style="color:#1f6feb">multpl.com</a></div>
      </article>
      <article class="card">
        <div class="card-header"><div class="card-title">🇯🇵 日経平均 PER（予想）</div><div class="card-sub">12ヶ月先の予想利益ベース</div></div>
        <div class="big-num" style="color:{nper_color}">{nper}倍 {_tag(nper_color, nper_label)}</div>
        <div class="gauge val"><div class="gauge-pin" style="left:{nper_pos:.0f}%"></div></div>
        <div class="gauge-labels"><span>10</span><span>13</span><span>16</span><span>20</span><span>30</span></div>
        <p class="comment">歴史平均14〜16倍。米国S&amp;P500の約24倍よりは日本株が割安感あり。</p>
        <div class="beginner">最新値は <a href="https://indexes.nikkei.co.jp/nkave/statistics/dataload" target="_blank" style="color:#1f6feb">日経インデックス公式</a></div>
      </article>
    </div>
  </section>

{rate_section}  <section class="summary" style="background:linear-gradient(135deg,#0e1d2f,#0a1420);border-color:#0969da">
    <h2 style="color:#58a6ff">📋 数字を読むときのヒント</h2>
    <p style="color:#cdd9e5">
      <b style="color:#79c0ff">短期（〜3ヶ月）</b>: VIX・騰落レシオの極端な値（VIX 30超 or 騰落120超/70未満）は転換点シグナル。<br>
      <b style="color:#79c0ff">中期（3〜12ヶ月）</b>: バフェット指数・CAPEが歴史的高水準なら <b style="color:#e6edf3">新規資金一括投入は避け、段階投資＋分散</b> が鉄則。<br>
      <b style="color:#79c0ff">長期（1年以上）</b>: 日本株・新興国・金・債券などへの分散で米国一極集中リスクを下げる戦略が有効。
    </p>
  </section>

{build_health_chart_section()}

  <div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px 28px;margin-top:24px">
    <h2 style="font-size:1.2rem;color:#2C4F8F;margin:0 0 12px;border-bottom:1px solid #d0d7de;padding-bottom:8px">📘 市場の温度の読み方</h2>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">このダッシュボードは、性質の異なる複数の“体温計”を1画面に集めたものです。大きく分けて、<strong>市場心理</strong>を測る指標（VIX恐怖指数・恐怖と強欲指数）、<strong>過熱/売られすぎ</strong>を測る指標（騰落レシオ）、そして<strong>割高/割安（バリュエーション）</strong>を測る指標（バフェット指数・CAPEレシオ・PER）です。性格が違うものを並べることで、相場全体の“温度感”を多面的に把握できます。</p>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">読み方のコツは、<strong>1つの指標だけで判断しないこと</strong>。複数の指標が<strong>同じ方向（過熱、または悲観）を同時に指したときほど、シグナルの信頼度が高い</strong>とされます。たとえば「VIXが急騰（恐怖）＋騰落レシオが70未満（売られすぎ）」が重なれば、行き過ぎた悲観＝逆張りを検討する材料に。逆に「バフェット指数もCAPEも歴史的高水準（割高）＋恐怖と強欲が極度の強欲」なら、新規の一括投資は控えめに、という具合です。</p>
    <ul style="margin:6px 0 14px 22px;color:#424a53;font-size:.94rem;line-height:1.85">
      <li><strong>短期の温度</strong>はVIX・騰落レシオで（数日〜数週間の振れ）。</li>
      <li><strong>中長期の割高/割安</strong>はバフェット指数・CAPE・PERで（数ヶ月〜数年の目安）。</li>
      <li>あくまで“環境認識”の道具であり、個別の売買タイミングは価格そのもののテクニカルと資金管理で。</li>
    </ul>
    <p style="font-size:.9rem;color:#57606a;margin-bottom:8px">▶ あわせて読む：<a href="guide-vix.html" style="color:#0969da">VIX恐怖指数</a> ／ <a href="guide-buffett-indicator.html" style="color:#0969da">バフェット指数</a> ／ <a href="guide-fear-greed.html" style="color:#0969da">恐怖と強欲指数</a></p>
    <p style="font-size:.8rem;color:#6e7781;margin:0">※ 一部の指標は月次の手動更新値を含みます。本ページは情報提供・一般的な解説であり、特定銘柄の売買推奨や投資助言ではありません。投資判断はご自身の責任で行ってください。</p>
  </div>

</main>
<footer>
  <p>🩺 市場の温度 ─ 強気か弱気か、割高か割安かの目安</p>
  <p style="margin-top:6px">データ出典: Yahoo Finance (VIX・騰落) ／ CNN ／ alternative.me ／ currentmarketvaluation.com ／ Shiller PE (multpl.com) ／ JPX 等</p>
  <p style="margin-top:6px">※ 本ページはAIによる自動集計・要約であり、投資判断はご自身の責任でお願いいたします。</p>
  <p style="margin-top:6px">
    <a href="index.html">🏠 トップページ</a> ｜
    <a href="calendar.html">📅 経済カレンダー</a> ｜
    <a href="charts.html">📈 150年チャート</a> ｜
    <a href="vix.html">😱 VIX恐怖指数</a>
  </p>
  <p style="margin-top:8px"><a href="about.html">運営者情報</a> &nbsp;|&nbsp; <a href="privacy.html">プライバシーポリシー</a> &nbsp;|&nbsp; <a href="contact.html">お問い合わせ</a></p>
<p data-disclaimer="kinsho-v1" style="margin-top:10px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.78rem;color:#6e7781;line-height:1.6">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
</footer>
<script>(function(){{var hasExplicit=false;try{{var ss=document.styleSheets;for(var i=0;i<ss.length;i++){{try{{if(ss[i].ownerNode&&ss[i].ownerNode.getAttribute&&ss[i].ownerNode.getAttribute('data-mw-scoped')==='widget'){{continue}}var r=ss[i].cssRules||ss[i].rules;if(!r)continue;for(var j=0;j<r.length;j++){{if(r[j].selectorText&&/body\.dark[^-]/.test(r[j].selectorText+' ')){{hasExplicit=true;break}}}}}}catch(e){{}}if(hasExplicit)break}}}}catch(e){{}}if(!hasExplicit){{var s=document.createElement('style');s.textContent='body.dark{{background:#0d1117!important;color:#e6edf3!important}}body.dark header,body.dark footer,body.dark nav.nav-bar{{background:#161b22!important;color:#e6edf3!important;border-color:#30363d!important}}body.dark .nav-btn{{background:#161b22!important;border-color:#30363d!important;color:#8b949e!important}}body.dark .nav-btn:hover{{border-color:#58a6ff!important;color:#58a6ff!important}}body.dark .nav-btn.current{{background:#2C4F8F!important;border-color:#58a6ff!important;color:#fff!important}}body.dark .header-title,body.dark .header-meta,body.dark .header-meta span{{color:#e6edf3!important}}body.dark a{{color:#79c0ff!important}}body.dark h1,body.dark h2,body.dark h3,body.dark h4{{color:#e6edf3!important}}body.dark p,body.dark li,body.dark td{{color:#c9d1d9!important}}body.dark hr{{border-color:#30363d!important}}body.dark th{{background:#0d1117!important;color:#79c0ff!important}}body.dark #theme-toggle{{background:#161b22!important;border-color:#30363d!important;color:#fff!important}}body.dark *[style*="background:#fff"]:not(img),body.dark *[style*="background:#ffffff"]:not(img),body.dark *[style*="background-color:#fff"]:not(img),body.dark *[style*="background-color:#ffffff"]:not(img),body.dark *[style*="background:#f6f8fa"]:not(img),body.dark *[style*="background-color:#f6f8fa"]:not(img){{background:#161b22!important}}body.dark *[style*="border:1px solid #d0d7de"],body.dark *[style*="border-color:#d0d7de"]{{border-color:#30363d!important}}body.dark *[style*="color:#1f2328"],body.dark *[style*="color:#57606a"],body.dark *[style*="color:#6e7781"],body.dark *[style*="color:#424a53"]{{color:#e6edf3!important}}';document.head.appendChild(s)}}function setTheme(t){{document.body.classList.toggle('dark',t==='dark');var b=document.getElementById('theme-toggle');if(b)b.textContent=t==='dark'?'☀️':'🌙';try{{localStorage.setItem('theme',t)}}catch(e){{}}}}window.toggleTheme=function(){{setTheme(document.body.classList.contains('dark')?'light':'dark')}};var t='light';try{{t=localStorage.getItem('theme')||'light'}}catch(e){{}}setTheme(t);}})();</script>
<script src="site-search.js" defer></script>
</body>
</html>"""


def safe_write(path, content):
    """一時ファイルに書き込んでからリネーム（途中切れ防止）

    強化版:
      - コンテンツが空 / 異常に短い / HTMLが途中切れの場合は書き込みを拒否
      - fsync() で物理書き込みを保証
      - 書き込み後にサイズ検証
    """
    import tempfile
    dir_name = os.path.dirname(path)
    tmp_path = None

    # 0) コンテンツ健全性チェック（HTMLは </html> で終わるべき）
    if content is None:
        print(f"❌ 書き込み拒否 ({path}): content=None")
        return False
    if not isinstance(content, str):
        print(f"❌ 書き込み拒否 ({path}): content型不正 {type(content)}")
        return False
    # 0.35) 🆕 2026-11-05 生成ページの広告（カレンダー・チャート等＝inject_ads.PAGE_ADS。メルマガの前に1つだけ・冪等）
    if path.endswith(".html"):
        content = add_page_ad(content, os.path.basename(path))
    # 0.4) 無料メルマガ登録フォームを全 .html の <footer> 直前に一括注入（冪等）
    if path.endswith(".html") and "mw-newsletter" not in content and "<footer" in content:
        content = content.replace("<footer", NEWSLETTER_FORM + "<footer", 1)
    # 0.5) ↑上に戻るボタンを全 .html の </body> 直前に一括注入（冪等・2026-07-20 UX改善）
    if path.endswith(".html") and "mw-back-to-top" not in content and "</body>" in content:
        content = content.replace("</body>", BACK_TO_TOP + "</body>", 1)
    # 0.6) 🆕 2026-11-15 カレンダー・チャート等をトップと同じ見た目に（新しいヘッダー・ナビ・ページ名の帯・共通の見た目）。
    #      単一の真実は apply_site_frame（V2_PAGES に無いトップ等はそのまま）。冪等
    if path.endswith(".html"):
        content = finish_page(content, os.path.basename(path))
    content_len = len(content)
    if content_len < 1000:
        print(f"❌ 書き込み拒否 ({path}): コンテンツが短すぎる ({content_len}文字)")
        return False
    # HTMLの完整性チェック
    if path.endswith(".html"):
        tail = content[-200:].lower()
        if "</html>" not in tail:
            print(f"❌ 書き込み拒否 ({path}): </html>閉じタグが見つからない — 途中切れの可能性")
            print(f"   末尾200文字: ...{content[-200:]!r}")
            return False

    try:
        fd, tmp_path = tempfile.mkstemp(dir=dir_name, suffix=".tmp", prefix="mktwatch_")
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass  # fsyncが使えない環境では無視

        # 書き込み後にサイズ検証
        written_size = os.path.getsize(tmp_path)
        expected_min = int(len(content.encode("utf-8")) * 0.95)  # UTF-8換算で95%以上
        if written_size < expected_min:
            print(f"❌ 書き込み不完全 ({path}): 期待>={expected_min}B, 実際={written_size}B")
            os.remove(tmp_path)
            return False

        # Windows: 既存ファイルがあれば先に削除
        if os.path.exists(path):
            os.replace(tmp_path, path)
        else:
            os.rename(tmp_path, path)
        print(f"   書き込みサイズ: {written_size:,}B ({content_len:,}文字)")
        return True
    except Exception as e:
        print(f"❌ ファイル書き込みエラー ({path}): {e}")
        import traceback; traceback.print_exc()
        # 一時ファイルが残っていれば削除
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass
        return False


def build_event_rows():
    """イベント一覧テーブル行を生成"""
    event_rows = ""
    for ev in sorted(HISTORICAL_EVENTS, key=lambda x: x["date"], reverse=True):
        asset_badges = ""
        map_ = {"nikkei": "日経", "sp500": "S&P", "usdjpy": "ドル円", "gold": "金"}
        for a in ev["assets"]:
            asset_badges += f'<span class="badge">{map_.get(a, a)}</span>'
        event_rows += f"""
        <tr>
          <td class="ev-date">{ev["date"]}</td>
          <td class="ev-label">{ev["label"]}</td>
          <td>{asset_badges}</td>
          <td class="ev-desc">{ev["desc"]}</td>
        </tr>"""
    return event_rows


def build_charts_html(hist, now_jst):
    """150年チャート＋投資史年表＋歴史的イベント一覧を別ページ（charts.html）として生成
    （データ=historical-long.json 焼き込み＋Yahoo直近接ぎ足し。対数スケール・時代背景帯つき）"""
    time_str = now_jst.strftime("%Y年%#m月%#d日 %H:%M JST") if os.name == "nt" else now_jst.strftime("%Y年%-m月%-d日 %H:%M JST")

    nk_dates,  nk_prices  = hist.get("nikkei", ([], []))
    sp_dates,  sp_prices  = hist.get("sp500",  ([], []))
    fx_dates,  fx_prices  = hist.get("usdjpy", ([], []))
    gld_dates, gld_prices = hist.get("gold",   ([], []))

    nk_ann  = json.dumps(build_annotations("nikkei", nk_dates),  ensure_ascii=False)
    sp_ann  = json.dumps(build_annotations("sp500",  sp_dates),  ensure_ascii=False)
    fx_ann  = json.dumps(build_annotations("usdjpy", fx_dates),  ensure_ascii=False)
    gld_ann = json.dumps(build_annotations("gold",   gld_dates), ensure_ascii=False)

    event_rows = build_event_rows()

    has_charts = any([nk_dates, sp_dates, fx_dates, gld_dates])
    no_data_msg = '<p style="color:#cf222e;text-align:center;padding:40px">⚠ チャートデータを取得できませんでした。次回更新時に再取得されます。</p>' if not has_charts else ''

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  {seo_head("charts.html", "150年価格チャート＆投資史年表", "S&P500は1871年から、日経平均・ドル円は1949年から、金は1871年から——150年スケールの超長期チャート（対数）を世界恐慌・ニクソンショック・リーマンショックなど歴史的イベントと時代背景（金本位制→ブレトンウッズ→変動相場制）付きで表示。1602年チューリップバブルからの投資史年表も。")}
  {GA4_TAG}
  <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js" integrity="sha512-CQBWl4fJHWbryGE+Pc7UAxWMUMNMWzWxF4SQo9CgkJIN1kx6djDQZjh3Y8SZ1d+6I+1zze6Z7kHXO7q3UyZAWw==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/chartjs-plugin-annotation/3.0.1/chartjs-plugin-annotation.min.js" integrity="sha512-Hn1w6YiiFw6p6S2lXv6yKeqTk0PLVzeCwWY9n32beuPjQ5HLcvz5l2QsP+KilEr1ws37rCTw3bZpvfvVIeTh0Q==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
  <style>
    *{{margin:0;padding:0;box-sizing:border-box}}
    body{{font-family:'Noto Sans JP','Segoe UI','Hiragino Sans','Yu Gothic',sans-serif;background:#ffffff;color:#1f2328;min-height:100vh}}
    header{{background:linear-gradient(135deg,#f6f8fa,#ffffff);border-bottom:1px solid #d0d7de;padding:24px 32px}}
    .header-inner{{max-width:1200px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}}
    .header-title{{font-size:1.6rem;font-weight:700;background:linear-gradient(90deg,#1E3A6E,#2C4F8F);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
    .header-meta{{font-size:.85rem;color:#57606a}}
    .header-meta span{{color:#0969da;font-weight:600}}
    .back-link{{display:inline-flex;align-items:center;gap:6px;color:#0969da;text-decoration:none;font-size:.9rem;padding:8px 16px;border:1px solid #d0d7de;border-radius:8px;transition:background .2s}}
    .back-link:hover{{background:#f6f8fa}}
    main{{max-width:1200px;margin:0 auto;padding:32px 24px}}
    .section-title{{font-size:1.1rem;font-weight:600;color:#57606a;text-transform:uppercase;letter-spacing:.08em;margin-bottom:16px}}
    .chart-section{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px;margin-bottom:24px}}
    .chart-title{{font-size:1rem;font-weight:700;color:#1f2328;margin-bottom:4px}}
    .chart-subtitle{{font-size:.78rem;color:#57606a;margin-bottom:16px}}
    .chart-hint{{font-size:.75rem;color:#9a6700;margin-bottom:12px}}
    .chart-wrap{{position:relative;height:320px}}
    .event-section{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px;margin-bottom:32px;overflow-x:auto}}
    table{{width:100%;border-collapse:collapse;font-size:.83rem}}
    th{{text-align:left;padding:10px 12px;border-bottom:2px solid #d0d7de;color:#57606a;font-weight:600;white-space:nowrap}}
    td{{padding:10px 12px;border-bottom:1px solid #d0d7de;vertical-align:top;line-height:1.5}}
    tr:hover td{{background:#ffffff}}
    .ev-date{{color:#0969da;white-space:nowrap;font-weight:600}}
    .ev-label{{font-weight:700;color:#1f2328;white-space:nowrap}}
    .ev-desc{{color:#57606a;font-size:.8rem}}
    .badge{{display:inline-block;background:#d0d7de;color:#1f6feb;border:1px solid #d0d7de;border-radius:4px;padding:2px 6px;font-size:.72rem;margin:2px 2px 2px 0;white-space:nowrap}}
    footer{{background:#f6f8fa;border-top:1px solid #d0d7de;padding:20px 32px;text-align:center;font-size:.78rem;color:#6e7781}}
    footer a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
  .nav-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 28px}}
  .nav-btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;font-size:.95rem;font-weight:600;transition:all .2s;min-width:170px}}
  .nav-btn:hover{{border-color:#0969da;color:#0969da}}
  .nav-btn.current{{background:#1E3A6E;border-color:#1E3A6E;color:#fff}}
    @media(max-width:600px){{.header-inner{{flex-direction:column}}.chart-wrap{{height:240px}}.nav-bar{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.nav-btn{{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}}}
  </style>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2552122294306014" crossorigin="anonymous"></script>
  <!-- A8.net広告タグはここに貼る予定 -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
{FRAME_STYLE_TAG}
</head>
<body>
<div id="reading-progress"></div>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;justify-content:center">🌙</button>
{brand_header("📈", "150年チャート（株・為替・金）", time_str)}
<main>

<nav class="nav-bar">
  <a class="nav-btn" href="index.html">🏠 トップページ</a>
  <a class="nav-btn" href="political-feed.html">🚨 政治発言ライブ</a>
  <a class="nav-btn" href="track-record.html">🧪 シグナル研究</a>
  <a class="nav-btn" href="calendar.html">📅 経済カレンダー</a>
  <a class="nav-btn" href="guides.html">📚 解説記事</a>
  <a class="nav-btn" href="guide-investment-books.html">📖 投資本</a>
  <a class="nav-btn" href="holdings.html">🏦 大量保有報告</a>
  <a class="nav-btn" href="market-health.html">🩺 市場健康度</a>
  <a class="nav-btn" href="hot-assets.html">🔥 出来高急増</a>
  <a class="nav-btn current" href="charts.html">📈 150年チャート</a>
  <a class="nav-btn" href="youtube-summary.html">📺 YouTube要約</a>
</nav>

  {no_data_msg}

  <p class="section-title">📈 株・為替・金の長い目で見た動き（最長150年）</p>

  <div style="background:#ddf4ff;border:1px solid #54aeff;border-radius:10px;padding:12px 16px;margin-bottom:20px;font-size:.82rem;color:#1f6feb;line-height:1.7">
    <b>🔰 対数スケールとは　</b>縦軸の同じ幅が、同じ「変化率」を表す描き方です。100円→200円も1万円→2万円も同じ高さの動きとして描かれるため、150年の複利成長や暴落の深さを歪みなく比べられます。色帯は時代背景（<span style="color:#9a6700">金本位制</span>→<span style="color:#cf222e">大戦・恐慌</span>→<span style="color:#0969da">ブレトンウッズ</span>→<span style="color:#1a7f37">変動相場制</span>）、縦の点線は歴史的イベントです。
  </div>

  <div class="chart-section">
    <div class="chart-title">株式市場 — S&amp;P500（1871年〜） / 日経平均（1949年〜）</div>
    <div class="chart-subtitle">年次終値・対数スケール（左軸: 日経平均 円、右軸: S&amp;P500 ポイント）※S&amp;P500の1871〜1984年は月中平均ベース（シラー教授公開データ）</div>
    <div class="chart-hint">💡 点線マーカーにカーソルを当てるとイベント名が表示されます</div>
    <div class="chart-wrap"><canvas id="chartStocks"></canvas></div>
  </div>

  <div class="chart-section">
    <div class="chart-title">為替 — USD/JPY（ドル円・1949年〜）</div>
    <div class="chart-subtitle">年次終値・対数スケール（円/ドル）※1949〜1970年は1ドル=360円の固定相場（史実の公定レート）</div>
    <div class="chart-hint">💡 点線マーカーにカーソルを当てるとイベント名が表示されます</div>
    <div class="chart-wrap"><canvas id="chartFX"></canvas></div>
  </div>

  <div class="chart-section">
    <div class="chart-title">ゴールド — 金価格（1871年〜）</div>
    <div class="chart-subtitle">年次終値・対数スケール（USD/oz）※1933年までは米公定価格$20.67、1934〜1967年は$35（史実定数）、1968年以降はLBMA市場価格</div>
    <div class="chart-hint">💡 点線マーカーにカーソルを当てるとイベント名が表示されます</div>
    <div class="chart-wrap"><canvas id="chartGold"></canvas></div>
  </div>

  <p class="section-title">📜 チャートが始まる前のできごと（1602〜1871年）</p>
  <div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px 28px;margin-bottom:32px">
    <p style="font-size:.88rem;color:#57606a;line-height:1.8;margin-bottom:18px">連続した価格データが残るのは1871年から。しかし株式市場そのものの歴史はさらに270年さかのぼります。データが無い時代は、正直に「年表」で語ります。</p>
    <div style="border-left:3px solid #0969da;margin-left:8px;padding-left:0">
      <div style="position:relative;padding:0 0 18px 24px"><span style="position:absolute;left:-8px;top:2px;width:13px;height:13px;border-radius:50%;background:#0969da;border:2px solid #ffffff"></span>
        <div style="font-weight:700;color:#0969da;font-size:.95rem">1602年　世界初の株式会社</div>
        <div style="font-size:.85rem;color:#424a53;line-height:1.7">オランダ東インド会社（VOC）が設立され、アムステルダムに世界初の証券取引所が誕生。「株式を売買する」という仕組みがここから始まった。</div>
      </div>
      <div style="position:relative;padding:0 0 18px 24px"><span style="position:absolute;left:-8px;top:2px;width:13px;height:13px;border-radius:50%;background:#bf3989;border:2px solid #ffffff"></span>
        <div style="font-weight:700;color:#bf3989;font-size:.95rem">1637年　チューリップ・バブル崩壊</div>
        <div style="font-size:.85rem;color:#424a53;line-height:1.7">オランダでチューリップ球根1個に家1軒分もの値がついたと伝えられる投機熱が崩壊。記録に残る世界最初の投機バブルとされる。</div>
      </div>
      <div style="position:relative;padding:0 0 18px 24px"><span style="position:absolute;left:-8px;top:2px;width:13px;height:13px;border-radius:50%;background:#cf222e;border:2px solid #ffffff"></span>
        <div style="font-weight:700;color:#cf222e;font-size:.95rem">1720年　南海泡沫事件／ミシシッピ計画</div>
        <div style="font-size:.85rem;color:#424a53;line-height:1.7">英仏で同時に株式バブルが崩壊。「バブル」という言葉の語源になった事件で、物理学者ニュートンも大損したという逸話が残る。</div>
      </div>
      <div style="position:relative;padding:0 0 18px 24px"><span style="position:absolute;left:-8px;top:2px;width:13px;height:13px;border-radius:50%;background:#1a7f37;border:2px solid #ffffff"></span>
        <div style="font-weight:700;color:#1a7f37;font-size:.95rem">1792年　ボタンウッド協定</div>
        <div style="font-size:.85rem;color:#424a53;line-height:1.7">ウォール街のスズカケの木の下で仲買人24人が売買ルールを取り決めた。これがニューヨーク証券取引所（NYSE）の起源となった。</div>
      </div>
      <div style="position:relative;padding:0 0 18px 24px"><span style="position:absolute;left:-8px;top:2px;width:13px;height:13px;border-radius:50%;background:#9a6700;border:2px solid #ffffff"></span>
        <div style="font-weight:700;color:#9a6700;font-size:.95rem">1848年　カリフォルニア・ゴールドラッシュ</div>
        <div style="font-size:.85rem;color:#424a53;line-height:1.7">金を求めて約30万人が殺到。金が世界のマネーの土台（金本位制）だった時代を象徴する出来事。</div>
      </div>
      <div style="position:relative;padding:0 0 0 24px"><span style="position:absolute;left:-8px;top:2px;width:13px;height:13px;border-radius:50%;background:#57606a;border:2px solid #ffffff"></span>
        <div style="font-weight:700;color:#57606a;font-size:.95rem">1871年　ここから上のチャートへ</div>
        <div style="font-size:.85rem;color:#424a53;line-height:1.7">S&amp;P系の株価データの連続記録が始まる（シラー教授公開データ）。日本では1878年に東京株式取引所（現・東京証券取引所）が誕生した。</div>
      </div>
    </div>
  </div>

  <p class="section-title">📋 相場を動かしたできごとの一覧</p>
  <div class="event-section">
    <table>
      <thead><tr><th>年月</th><th>イベント</th><th>関連資産</th><th>概要</th></tr></thead>
      <tbody>{event_rows}</tbody>
    </table>
  </div>

  <div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:24px 28px;margin-top:24px">
    <h2 style="font-size:1.2rem;color:#2C4F8F;margin:0 0 12px;border-bottom:1px solid #d0d7de;padding-bottom:8px">📘 150年チャートの活かし方</h2>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">日々のニュースを追っていると、目先の上げ下げに心が振り回されがちです。このページの<strong>150年スケールの超長期チャート</strong>は、いま起きている値動きを<strong>“歴史の文脈”の中で見る</strong>ための地図です。長い目で見れば、株価は世界恐慌・オイルショック・ブラックマンデー・ITバブル崩壊・リーマンショック・コロナショックといった<strong>暴落を何度もはさみながら、それでも長期では上昇</strong>してきました。対数スケールで見ると、1929年の世界恐慌（約9割下落）がいかに別格だったかも一目でわかります。上の年表は、その節目となった出来事をまとめたものです。</p>
    <p style="font-size:.95rem;color:#424a53;line-height:1.85;margin-bottom:12px">このページの一番の使いどころは、<strong>暴落の渦中で冷静さを保つ</strong>ことです。渦中では「もう終わりだ」と感じても、後から長期チャートで振り返ると、多くの危機は<strong>一時的な急落</strong>として刻まれています。ただし——<strong>「いつか戻る」と“どこが底か”は別問題</strong>。回復まで何年もかかった局面もあり、底は誰にも当てられません。だからこそ、長期では強気でも、<strong>一度に動かず分割で・損切りラインを決めて</strong>臨むのが現実的です。</p>
    <ul style="margin:6px 0 14px 22px;color:#424a53;font-size:.94rem;line-height:1.85">
      <li><strong>長期投資の視点</strong>：短期の急落を“割安に買えるバーゲン”と捉えられるかは、長期チャートで歴史を知っているかどうかで変わります。</li>
      <li><strong>過信は禁物</strong>：「過去がこうだったから未来もこうなる」とは限りません。歴史はパターンの参考であって、保証ではありません。</li>
    </ul>
    <p style="font-size:.9rem;color:#57606a;margin-bottom:8px">▶ あわせて読む：<a href="market-health.html" style="color:#0969da">市場の温度（割高・割安の目安）</a> ／ <a href="guide-loss-cut.html" style="color:#0969da">暴落で動揺しない損切りの技術</a> ／ <a href="guide-position-sizing.html" style="color:#0969da">分割で買う資金管理</a></p>
    <p style="font-size:.8rem;color:#6e7781;margin:0">※ 本ページは過去データの表示と一般的な解説であり、将来の値動きや特定銘柄の売買を示唆するものではありません。投資判断はご自身の責任で行ってください。</p>
  </div>

</main>
<footer>
  <p>データソース: Robert Shiller公開データ(Yale大学) / FRED(米セントルイス連銀・日経平均の原データ=日本経済新聞社) / LBMA / Yahoo Finance<br>
  ※1971年以前の一部は公定価格・月中平均（詳細は各チャートの注記）。直近年はYahoo Financeで毎日更新。</p>
  <p style="margin-top:8px">
  <a href="index.html">🏠 トップページ</a> &nbsp;|&nbsp;
  <a href="calendar.html">📅 経済カレンダー</a> &nbsp;|&nbsp;
  <a href="charts.html">📈 150年チャート</a> &nbsp;|&nbsp;
  <a href="vix.html">😱 VIX</a> &nbsp;|&nbsp;
  <a href="market-health.html">🩺 市場の温度</a> &nbsp;|&nbsp;
  <a href="hot-assets.html">🔥 値上がり・値下がり</a> &nbsp;|&nbsp;
  本データは自動取得・表示であり、投資助言ではありません。</p>
  <p style="margin-top:8px"><a href="about.html">運営者情報</a> &nbsp;|&nbsp; <a href="privacy.html">プライバシーポリシー</a> &nbsp;|&nbsp; <a href="contact.html">お問い合わせ</a></p>
<p data-disclaimer="kinsho-v1" style="margin-top:10px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.78rem;color:#6e7781;line-height:1.6">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
</footer>

<script>
const NK_DATES  = {json.dumps(nk_dates)};
const NK_PRICES = {json.dumps(nk_prices)};
const SP_DATES  = {json.dumps(sp_dates)};
const SP_PRICES = {json.dumps(sp_prices)};
const FX_DATES  = {json.dumps(fx_dates)};
const FX_PRICES = {json.dumps(fx_prices)};
const GLD_DATES  = {json.dumps(gld_dates)};
const GLD_PRICES = {json.dumps(gld_prices)};

const NK_ANN  = {nk_ann};
const SP_ANN  = {sp_ann};
const FX_ANN  = {fx_ann};
const GLD_ANN = {gld_ann};

// 時代背景帯（金本位制→大戦・恐慌→ブレトンウッズ→変動相場制）
const ERA_BANDS = [
  {{ from: 1871, to: 1914, label: '金本位制',       color: 'rgba(154,103,0,0.07)', text: '#9a6700' }},
  {{ from: 1914, to: 1944, label: '大戦・恐慌',     color: 'rgba(207,34,46,0.06)', text: '#cf222e' }},
  {{ from: 1944, to: 1971, label: 'ブレトンウッズ', color: 'rgba(9,105,218,0.06)', text: '#0969da' }},
  {{ from: 1971, to: 2100, label: '変動相場制',     color: 'rgba(26,127,55,0.05)', text: '#1a7f37' }},
];

const gridColor  = 'rgba(48,54,61,0.25)';
const labelColor = '#57606a';

function eraBands(labels) {{
  const first = +labels[0], last = +labels[labels.length - 1];
  const out = {{}};
  ERA_BANDS.forEach((b, i) => {{
    const x0 = Math.max(b.from, first), x1 = Math.min(b.to, last);
    if (x1 - x0 < 3) return;
    out['era' + i] = {{
      type: 'box', xMin: String(x0), xMax: String(x1),
      backgroundColor: b.color, borderWidth: 0, drawTime: 'beforeDatasetsDraw',
      label: {{ display: true, content: b.label, position: {{ x: 'center', y: 'start' }},
               color: b.text, font: {{ size: 9 }}, padding: 2 }},
    }};
  }});
  return out;
}}

function makeChart(id, datasets, annotations, yLabels, tickFilter, tickMod) {{
  const canvas = document.getElementById(id);
  if (!canvas || datasets.every(ds => !ds.dates || ds.dates.length === 0)) return;
  // 系列の最小年〜最大年で共通の年ラベルを作り、各系列を null 埋めで整列（開始年が違っても重ねられる）
  let minY = Infinity, maxY = -Infinity;
  datasets.forEach(ds => {{
    if (ds.dates && ds.dates.length) {{
      minY = Math.min(minY, +ds.dates[0]);
      maxY = Math.max(maxY, +ds.dates[ds.dates.length - 1]);
    }}
  }});
  const labels = [];
  for (let y = minY; y <= maxY; y++) labels.push(String(y));
  datasets.forEach(ds => {{
    const m = {{}};
    ds.dates.forEach((d, i) => {{ m[d] = ds.data[i]; }});
    ds.data = labels.map(l => (m[l] !== undefined ? m[l] : null));
  }});
  const ctx = canvas.getContext('2d');
  const scales = {{}};
  datasets.forEach((ds, i) => {{
    const axId = 'y' + i;
    ds.yAxisID = axId;
    scales[axId] = {{
      type: 'logarithmic',
      position: i === 0 ? 'left' : 'right',
      grid: {{ color: i === 0 ? gridColor : 'transparent', drawBorder: false }},
      ticks: {{ color: labelColor, font: {{ size: 10 }},
        callback: v => {{
          const m = v / Math.pow(10, Math.floor(Math.log10(v) + 1e-9));
          const r = Math.round(m * 100) / 100;
          return tickFilter.includes(r) ? (yLabels[i] ? yLabels[i](v) : v) : null;
        }} }},
    }};
  }});
  scales['x'] = {{
    ticks: {{ color: labelColor, font: {{ size: 10 }}, autoSkip: false, maxRotation: 0,
      callback: function(val) {{
        const lbl = this.getLabelForValue(val);
        return (+lbl % tickMod === 0) ? lbl : null;
      }} }},
    grid: {{ color: 'transparent', drawBorder: false }},
  }};
  return new Chart(ctx, {{
    type: 'line',
    data: {{ labels, datasets }},
    options: {{
      responsive: true, maintainAspectRatio: false,
      interaction: {{ mode: 'index', intersect: false }},
      plugins: {{
        legend: {{ labels: {{ color: '#1f2328', font: {{ size: 12 }} }} }},
        tooltip: {{ backgroundColor: 'rgba(22,27,34,0.95)', titleColor: '#58a6ff',
                    bodyColor: '#e6edf3', borderColor: '#30363d', borderWidth: 1,
                    callbacks: {{ label: c => c.dataset.label + ': ' + (c.parsed.y === null ? '-' : c.parsed.y.toLocaleString()) }} }},
        annotation: {{ annotations: Object.assign({{}}, eraBands(labels), annotations) }},
      }},
      scales,
      elements: {{ point: {{ radius: 0, hoverRadius: 4 }}, line: {{ tension: 0.2 }} }},
    }}
  }});
}}

makeChart('chartStocks', [
  {{ label: '日経平均（円・1949年〜）', dates: NK_DATES, data: NK_PRICES,
     borderColor: '#0969da', backgroundColor: 'rgba(88,166,255,0.08)',
     borderWidth: 1.5, fill: true }},
  {{ label: 'S&P500（1871年〜）', dates: SP_DATES, data: SP_PRICES,
     borderColor: '#1a7f37', backgroundColor: 'rgba(63,185,80,0.06)',
     borderWidth: 1.5, fill: true }},
], Object.assign({{}}, NK_ANN, SP_ANN),
[v => v.toLocaleString()+'円', v => v.toLocaleString()], [1, 2, 5], 20);

makeChart('chartFX', [
  {{ label: 'USD/JPY（円）', dates: FX_DATES, data: FX_PRICES,
     borderColor: '#bf3989', backgroundColor: 'rgba(240,136,62,0.08)',
     borderWidth: 1.5, fill: true }},
], FX_ANN, [v => v.toLocaleString()+'円'], [1, 1.5, 2, 3, 5, 7], 10);

makeChart('chartGold', [
  {{ label: '金価格（USD/oz）', dates: GLD_DATES, data: GLD_PRICES,
     borderColor: '#9a6700', backgroundColor: 'rgba(255,215,0,0.08)',
     borderWidth: 1.5, fill: true }},
], GLD_ANN, [v => '$'+v.toLocaleString()], [1, 2, 5], 20);
</script>
<script>(function(){{var hasExplicit=false;try{{var ss=document.styleSheets;for(var i=0;i<ss.length;i++){{try{{if(ss[i].ownerNode&&ss[i].ownerNode.getAttribute&&ss[i].ownerNode.getAttribute('data-mw-scoped')==='widget'){{continue}}var r=ss[i].cssRules||ss[i].rules;if(!r)continue;for(var j=0;j<r.length;j++){{if(r[j].selectorText&&/body\.dark[^-]/.test(r[j].selectorText+' ')){{hasExplicit=true;break}}}}}}catch(e){{}}if(hasExplicit)break}}}}catch(e){{}}if(!hasExplicit){{var s=document.createElement('style');s.textContent='body.dark{{background:#0d1117!important;color:#e6edf3!important}}body.dark header,body.dark footer,body.dark nav.nav-bar{{background:#161b22!important;color:#e6edf3!important;border-color:#30363d!important}}body.dark .nav-btn{{background:#161b22!important;border-color:#30363d!important;color:#8b949e!important}}body.dark .nav-btn:hover{{border-color:#58a6ff!important;color:#58a6ff!important}}body.dark .nav-btn.current{{background:#2C4F8F!important;border-color:#58a6ff!important;color:#fff!important}}body.dark .header-title,body.dark .header-meta,body.dark .header-meta span{{color:#e6edf3!important}}body.dark a{{color:#79c0ff!important}}body.dark h1,body.dark h2,body.dark h3,body.dark h4{{color:#e6edf3!important}}body.dark p,body.dark li,body.dark td{{color:#c9d1d9!important}}body.dark hr{{border-color:#30363d!important}}body.dark th{{background:#0d1117!important;color:#79c0ff!important}}body.dark #theme-toggle{{background:#161b22!important;border-color:#30363d!important;color:#fff!important}}body.dark *[style*="background:#fff"]:not(img),body.dark *[style*="background:#ffffff"]:not(img),body.dark *[style*="background-color:#fff"]:not(img),body.dark *[style*="background-color:#ffffff"]:not(img),body.dark *[style*="background:#f6f8fa"]:not(img),body.dark *[style*="background-color:#f6f8fa"]:not(img){{background:#161b22!important}}body.dark *[style*="border:1px solid #d0d7de"],body.dark *[style*="border-color:#d0d7de"]{{border-color:#30363d!important}}body.dark *[style*="color:#1f2328"],body.dark *[style*="color:#57606a"],body.dark *[style*="color:#6e7781"],body.dark *[style*="color:#424a53"]{{color:#e6edf3!important}}';document.head.appendChild(s)}}function setTheme(t){{document.body.classList.toggle('dark',t==='dark');var b=document.getElementById('theme-toggle');if(b)b.textContent=t==='dark'?'☀️':'🌙';try{{localStorage.setItem('theme',t)}}catch(e){{}}}}window.toggleTheme=function(){{setTheme(document.body.classList.contains('dark')?'light':'dark')}};var t='light';try{{t=localStorage.getItem('theme')||'light'}}catch(e){{}}setTheme(t);}})();</script>
<script src="site-search.js" defer></script>
</body>
</html>"""


def _build_touraku_section(touraku):
    """騰落レシオの表示セクションHTMLを生成"""
    if touraku is None:
        return ""
    level, color, icon, comment = analyze_touraku(touraku)

    # ゲージ位置（30〜170の範囲を0〜100%にマッピング）
    pct = max(0, min(100, (touraku - 30) / 140 * 100))

    # ゲージの背景グラデーション
    gauge_bg = "linear-gradient(90deg, #238636 0%, #1a7f37 25%, #9a6700 50%, #bf3989 75%, #da3633 100%)"

    return f'''<div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:20px 24px;margin-bottom:32px">
    <div style="display:flex;align-items:center;gap:12px;margin-bottom:14px;flex-wrap:wrap">
      <span style="font-size:1.1rem;font-weight:700;color:#1f2328">📊 騰落レシオ（25日）</span>
      <span style="font-size:1.5rem;font-weight:700;color:{color}">{touraku:.0f}%</span>
      <span style="background:{color};color:#fff;font-size:.75rem;font-weight:700;padding:3px 10px;border-radius:12px">{icon} {level}</span>
    </div>
    <div style="position:relative;height:18px;border-radius:9px;background:{gauge_bg};margin-bottom:10px;overflow:visible">
      <div style="position:absolute;left:{pct:.0f}%;top:-2px;width:4px;height:22px;background:#fff;border-radius:2px;transform:translateX(-50%);box-shadow:0 0 6px rgba(255,255,255,0.6)"></div>
      <div style="position:absolute;left:0;top:22px;font-size:.6rem;color:#57606a">30</div>
      <div style="position:absolute;left:36%;top:22px;font-size:.6rem;color:#57606a">80</div>
      <div style="position:absolute;left:64%;top:22px;font-size:.6rem;color:#57606a">120</div>
      <div style="position:absolute;right:0;top:22px;font-size:.6rem;color:#57606a">170</div>
    </div>
    <div style="font-size:.82rem;color:#57606a;line-height:1.65;margin-top:20px">{comment}</div>
    <div style="margin-top:10px;background:#ddf4ff;border:1px solid #54aeff;border-radius:8px;padding:10px 14px;font-size:.78rem;color:#1f6feb;line-height:1.7">
      <span style="font-weight:700;color:#0969da">🔰 初心者メモ　</span>騰落レシオは「値上がり銘柄数÷値下がり銘柄数×100」で計算されます。120%以上は「買われすぎ」、70%以下は「売られすぎ」の目安。逆張り投資の参考指標として人気があります。
    </div>
  </div>'''


# ─────────────────────────────────────────
# 🆕 2026-05-29 信頼性検証済みニュース（fundamental-context.json 由来）
# 多サブエージェント・ブリーフィングが生成した、ソース格付け・クロス照合済みニュースを表示。
# ⚠️ 方向観(bias/conviction/direction)・risk_regime は公開しない（無登録投資助言リスク回避）。
#    公開するのは「事実・出典・ソース信頼性」のみ。
# ─────────────────────────────────────────
_TIER_LABELS = {1: "🏛️ 一次情報", 2: "📰 通信社・専門", 3: "📺 一般大手", 4: "💬 その他"}


def load_fundamental_context_for_site():
    """表示用に fundamental-context.json を読み込む。不在/壊れは None。"""
    try:
        sd = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        sd = "."
    try:
        with open(os.path.join(sd, "fundamental-context.json"), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


# 🆕 関連ニュース／検証済みニュースの鮮度カットオフ（古い記事の混入防止・2026-06-30）。
# TOP3 は別途 48h 減衰で制御。ブリーフィング(fundamental-context.json)由来はここで一括カット＝唯一の調整点。
BRIEFING_NEWS_MAX_AGE_DAYS = 10

# 🆕 マーケットカードに表示する関連ニュースの件数（2026-08-26）。
# AI 投資判断の根拠に渡す件数もこれと同じ＝「読者が見ている見出し」と
# 「AI が根拠にした見出し」を一致させるための単一の調整点。
CARD_NEWS_LIMIT = 3


def _briefing_news_too_old(n):
    """published(YYYY-MM-DD)が MAX_AGE 日より古ければ True。日付不明(空/解析不可)は除外しない（False）。"""
    pub = (n.get("published") or "").strip()
    if not pub:
        return False
    try:
        d = datetime.fromisoformat(pub[:10]).date()
    except Exception:
        return False
    return (datetime.now(JST).date() - d).days > BRIEFING_NEWS_MAX_AGE_DAYS


def build_trust_news_html(ctx, max_items=10):
    """信頼性検証済みニュースのセクションHTML。
    ⚠️ bias / conviction / direction / risk_regime は一切読まない・出さない（投資助言回避）。
    不在・該当なしなら空文字（セクション自体を出さない＝安全フォールバック）。"""
    if not ctx:
        return ""
    seen_url, seen_head, items = set(), set(), []
    for a in ctx.get("assets", []):
        for n in (a.get("top_news") or []):
            cred = (n.get("credibility") or "").upper()
            if cred not in ("HIGH", "MID"):  # LOW・未検証は公開しない
                continue
            if _briefing_news_too_old(n):  # 🆕 鮮度カットオフ（古い記事の混入防止）
                continue
            # 資産間の重複除去: まず URL（同一記事）、無ければ見出し先頭で判定
            url = (n.get("url") or "").strip()
            hkey = (n.get("headline") or "").strip()[:24]
            if url and url in seen_url:
                continue
            if hkey and hkey in seen_head:
                continue
            if not url and not hkey:
                continue
            if url:
                seen_url.add(url)
            if hkey:
                seen_head.add(hkey)
            items.append(n)
    if not items:
        return ""
    cred_rank = {"HIGH": 0, "MID": 1}
    mat_rank = {"high": 0, "mid": 1, "low": 2}
    # 二段ソート（安定ソート利用）: まず信頼度×重要度、次に published 日付の新しい順。
    # 日付(published, "YYYY-MM-DD")が無い項目は "0000-00-00" 扱いで末尾へ（除外はしない）。
    items.sort(key=lambda n: (cred_rank.get((n.get("credibility") or "").upper(), 9),
                              mat_rank.get((n.get("materiality") or "").lower(), 9)))
    items.sort(key=lambda n: (n.get("published") or "0000-00-00"), reverse=True)
    items = items[:max_items]

    rows = []
    for n in items:
        cred = (n.get("credibility") or "").upper()
        cred_color = "#1a7f37" if cred == "HIGH" else "#9a6700"
        cred_label = "ソース信頼度 高" if cred == "HIGH" else "ソース信頼度 中"
        tier = _TIER_LABELS.get(n.get("tier"), "")
        corro = n.get("corroborated_by") or []
        corro_html = (f'<span style="color:#57606a">🔗 裏取り: {html.escape(" / ".join(str(c) for c in corro[:3]))}</span>'
                      if corro else "")
        mat = (n.get("materiality") or "").lower()
        mat_html = ('<span style="display:inline-block;padding:1px 8px;border-radius:10px;background:#fff1f0;color:#cf222e;font-size:.68rem;font-weight:600">重要度 高</span>'
                    if mat == "high" else "")
        pub = (n.get("published") or "").strip()
        pub_html = (f'<span style="display:inline-block;padding:1px 8px;border-radius:10px;background:#eaf2ff;color:#0969da;font-weight:600">🗓 {html.escape(pub)}</span>'
                    if pub else "")
        headline = html.escape(n.get("headline") or "")
        src = html.escape(n.get("source") or "")
        url = n.get("url") or ""
        link = (f'<a href="{html.escape(url)}" target="_blank" rel="noopener nofollow" style="color:#0969da;font-size:.72rem;white-space:nowrap">出典 →</a>'
                if isinstance(url, str) and url.startswith("http") else "")
        rows.append(f"""    <div style="padding:12px 0;border-bottom:1px solid #eaeef2">
      <div style="font-size:.93rem;font-weight:600;color:#1f2328;line-height:1.5;margin-bottom:6px">{headline}</div>
      <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;font-size:.72rem">
        {pub_html}
        <span style="display:inline-block;padding:1px 8px;border-radius:10px;background:#eff3f6;color:#424a53;font-weight:600">{tier}</span>
        <span style="display:inline-block;padding:1px 8px;border-radius:10px;background:#eaf6ee;color:{cred_color};font-weight:700">✔ {cred_label}</span>
        {mat_html}
        <span style="color:#57606a">{src}</span>
        {link}
      </div>
      <div style="font-size:.72rem;margin-top:4px">{corro_html}</div>
    </div>""")

    gen = str(ctx.get("generated_at", ""))[:16].replace("T", " ")
    body = "\n".join(rows)
    return f"""
  <!-- 信頼性検証済みニュース（fundamental-context.json 由来、方向観は非公開）-->
  <div style="margin:32px 0;padding:22px;background:#ffffff;border:1px solid #d0d7de;border-radius:12px">
    <div style="font-size:1.15rem;font-weight:700;color:#1f2328;margin-bottom:4px">🔍 信頼性検証済みニュース <span style="font-size:.68rem;color:#57606a;font-weight:500">（複数の信頼できる情報源でクロス照合・ソース格付け済み）</span></div>
    <div style="font-size:.78rem;color:#6e7781;margin-bottom:8px">一次情報（中央銀行・政府統計など）や大手通信社を中心に、信頼性を検証したニュースを新しい順に掲載。{gen} 更新。</div>
{body}
    <p data-disclaimer="kinsho-v1" style="margin-top:14px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.75rem;color:#6e7781;line-height:1.6">⚠️ 掲載ニュースは事実の整理と出典提示を目的としており、投資助言ではありません。ソース格付け・信頼度は当サイトの編集上の評価です。投資判断はご自身の責任で行ってください。</p>
  </div>
"""


# 🆕 各マーケットカードに、信頼性検証済みブリーフィングのニュースを割り当てるマップ
_CARD_TICKERS = {
    "stocks":    {"NKD=F", "ES=F", "NQ=F"},
    "fx":        {"USDJPY", "EURUSD", "USDJPY=X", "EURUSD=X"},
    "commodity": {"GC=F", "CL=F"},
    "crypto":    {"BTC-USD"},
}


def briefing_card_items(ctx, cat, limit=CARD_NEWS_LIMIT):
    """指定カテゴリ（stocks/fx/commodity/crypto）の信頼性検証済みニュースを
    「カードに表示するのと同じ順序・同じ件数」で返す（dict のリスト）。
    ⚠️ カード表示（build_card_news_from_briefing）と AI 投資判断の根拠
       （build_ai_analysis_section）の唯一の共通入口。ここを両方が通ることで
       「表示ニュース ≠ AI の根拠」のズレをコードで防ぐ（2026-08-26 事故の再発防止）。
    該当なしなら空リスト。"""
    if not ctx:
        return []
    want = _CARD_TICKERS.get(cat, set())
    seen, items = set(), []
    for a in ctx.get("assets", []):
        if (a.get("ticker") or "") not in want:
            continue
        for n in (a.get("top_news") or []):
            cred = (n.get("credibility") or "").upper()
            if cred not in ("HIGH", "MID"):
                continue
            if _briefing_news_too_old(n):  # 🆕 鮮度カットオフ（古い記事の混入防止）
                continue
            head = (n.get("headline") or "").strip()
            if looks_like_error_text(head):  # 翻訳/取得失敗のエラーページ本文を弾く
                continue
            key = head[:24]
            if not key or key in seen:
                continue
            seen.add(key)
            items.append(n)
    if not items:
        return []
    cred_rank = {"HIGH": 0, "MID": 1}
    mat_rank = {"high": 0, "mid": 1, "low": 2}
    items.sort(key=lambda n: (cred_rank.get((n.get("credibility") or "").upper(), 9),
                              mat_rank.get((n.get("materiality") or "").lower(), 9)))
    items.sort(key=lambda n: (n.get("published") or "0000-00-00"), reverse=True)
    return items[:limit]


def build_card_news_from_briefing(ctx, cat, limit=CARD_NEWS_LIMIT):
    """指定カテゴリの信頼性検証済みニュースをカード用HTMLで返す。
    ⚠️ bias / direction 等は出さない（事実・出典・日付・信頼度のみ）。
    ctx不在 or 該当ニュース無しなら None（呼び出し側で旧パイプラインにフォールバック）。"""
    items = briefing_card_items(ctx, cat, limit)
    if not items:
        return None
    out = ""
    for n in items:
        cred = (n.get("credibility") or "").upper()
        cred_label = "ソース信頼度 高" if cred == "HIGH" else "ソース信頼度 中"
        cred_color = "#1a7f37" if cred == "HIGH" else "#9a6700"
        headline = html.escape(n.get("headline") or "")
        src = html.escape(n.get("source") or "")
        pub = html.escape((n.get("published") or "").strip())
        url = n.get("url") or "#"
        url = url if (isinstance(url, str) and url.startswith("http")) else "#"
        comment = html.escape((n.get("comment") or "").strip())
        ai_html = f'<span class="news-ai">💡 {comment}</span>' if comment else ""
        meta = " · ".join([x for x in [src, pub] if x])
        out += f'''<a class="news-item" href="{html.escape(url)}" target="_blank" rel="noopener nofollow">
          <span class="news-title">✔ {headline}</span>
          {ai_html}
          <span class="news-meta">{meta} · <span style="color:{cred_color};font-weight:600">{cred_label}</span></span>
        </a>'''
    return out


def _find_latest_weekly_article():
    """リポジトリ直下から最新の guide-weekly-YYYY-MM-DD.html を探し (filename, date) を返す。
    見つからなければ (None, None)。週次「振り返り」(guide-weekly-review-*) は別物なので除外。"""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    latest_date = None
    latest_file = None
    # ⚠️ 未来の週は候補にしない（2026-08-31: cron 遅延で月曜 0 時台に生成された 9/7 記事が
    #    更新履歴に「2026-09-06 公開」と未来日付で載った）。日曜生成の正規ファイルは週開始＝明日なので +1 日まで許容。
    horizon = datetime.now(JST).date() + timedelta(days=1)
    for name in os.listdir(script_dir):
        if not (name.startswith("guide-weekly-") and name.endswith(".html")):
            continue
        if name.startswith("guide-weekly-review-"):
            continue
        ds = name[len("guide-weekly-"):-len(".html")]
        try:
            d = datetime.strptime(ds, "%Y-%m-%d").date()
        except ValueError:
            continue
        if d > horizon:
            continue
        if latest_date is None or d > latest_date:
            latest_date, latest_file = d, name
    return latest_file, latest_date


def _weekly_range_label(week_start):
    """週開始(月)の date から「6/1〜6/5」形式の範囲ラベルを返す。"""
    wk_end = week_start + timedelta(days=4)
    if os.name == "nt":
        return f"{week_start.strftime('%#m/%#d')}〜{wk_end.strftime('%#m/%#d')}"
    return f"{week_start.strftime('%-m/%-d')}〜{wk_end.strftime('%-m/%-d')}"


def build_weekly_strategy_banner(now_jst):
    """最新の週次戦略記事への導線バナー HTML を返す。記事が無ければ空文字。
    index.html は完全自動生成（SYNC 禁忌＝ローカルから push しない）なので、手動 sync と競合せず
    毎週自動でリンクが張り替わる（guides.html をサーバ側で自動編集すると巻き戻し事故になるため、
    導線はこちらの自動生成ページに置く）。"""
    try:
        latest_file, latest_date = _find_latest_weekly_article()
        if not latest_file:
            return ""
        rng = _weekly_range_label(latest_date)
        return f'''  <!-- 今週の投資戦略（最新の guide-weekly へ自動リンク。手動編集不要。2026-07-04 薄型化）-->
  <a href="{latest_file}" style="display:block;text-decoration:none;background:linear-gradient(135deg,#0969da,#1f6feb);color:#fff;border-radius:8px;padding:10px 16px;margin-bottom:12px;font-size:.9rem;font-weight:600;line-height:1.6">📅 今週の投資戦略（{rng}）— 注目指標と3シナリオ別展望を読む →</a>'''
    except Exception as e:
        print(f"  ⚠️ weekly strategy banner 生成スキップ: {e}")
        return ""


def _load_indicator_result(now_jst):
    """routine が WebSearch で生成・コミットする indicator-result.json（当日発表分の結果速報）を読む。
    当日イベントの verified 済み結果のみ採用。無ければ None（＝発表前 or 未生成）。"""
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "indicator-result.json")
        if not os.path.exists(p):
            return None
        with open(p, encoding="utf-8") as f:
            r = json.load(f)
        ed = r.get("event_date")
        if not (r.get("verified") and ed):
            return None
        # 結果速報は「発表当日＋翌日まで」表示（翌朝の再生成でも昨日の結果を拾えるように）。
        # それ以降は古い結果として無視し、自動でプレビュー（次の指標）へ戻る。
        edate = datetime.strptime(ed, "%Y-%m-%d").date()
        delta = (now_jst.date() - edate).days
        return r if 0 <= delta <= 1 else None
    except Exception:
        return None


def _load_indicator_results(now_jst):
    """複数の結果速報に対応。verified かつ発表当日〜3日後のものを新しい順で返す（リスト）。
    中銀ウィーク（FOMC＋日銀が数日に渡る）でも両方を並べて残せるよう表示窓は4日。
    indicator-result.json は {"results":[...]} / 旧来の単一オブジェクト / リスト のいずれでも可。"""
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "indicator-result.json")
        if not os.path.exists(p):
            return []
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get("results"), list):
            items = data["results"]
        elif isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            items = [data]
        else:
            items = []
        out = []
        for r in items:
            if not isinstance(r, dict):
                continue
            ed = r.get("event_date")
            if not (r.get("verified") and ed):
                continue
            try:
                edate = datetime.strptime(ed, "%Y-%m-%d").date()
            except Exception:
                continue
            if 0 <= (now_jst.date() - edate).days <= 3:
                out.append((edate, r))
        out.sort(key=lambda x: x[0], reverse=True)
        return [r for _, r in out]
    except Exception:
        return []


def build_indicator_preview_banner(now_jst):
    """発表前＝プレビュー、発表後（routineが結果JSONを書いたら）＝結果速報、に自動で刷り替わる
    トップの注目指標バナー HTML を返す。📰更新履歴とは別枠。対象が無ければ空文字（自動で消える）。
    index は完全自動生成（SYNC禁忌）なので毎回張り替わる。"""
    try:
        flag = {"jp": "🇯🇵", "us": "🇺🇸", "eu": "🇪🇺", "uk": "🇬🇧", "cn": "🇨🇳", "au": "🇦🇺"}
        # ── ① 発表後：当日の結果速報があれば「結果」バナーへ刷り替え ──
        _results = _load_indicator_results(now_jst)
        if _results:
            if len(_results) == 1:
                _r0 = _results[0]
                _fl = flag.get(_r0.get("country", "us"), "")
                _nm = _r0.get("name", "経済指標")
                _hd = _r0.get("headline", "結果が出ました")
                _inner = f"✅ {_fl} {_nm}：{_hd} — 結果と市場反応を見る →"
            else:
                _labels = " ＋ ".join(flag.get(_r.get("country", "us"), "") + " " + _r.get("name", "指標") for _r in _results[:3])
                _inner = f"✅ {_labels} の結果速報（{len(_results)}件）— 各結果と市場反応を見る →"
            return f'''  <!-- 結果速報バナー（発表後・routine が WebSearch で生成した indicator-result.json 由来。複数指標対応。preview.html へ。2026-07-04 薄型化）-->
  <a href="preview.html" style="display:block;text-decoration:none;background:linear-gradient(135deg,#1a7f37,#0969da);color:#fff;border-radius:8px;padding:10px 16px;margin-bottom:12px;font-size:.9rem;font-weight:600;line-height:1.6">📊 {_inner}</a>'''
        # ── ② 発表前：3日以内（当日含む）の high 重要度指標プレビュー ──
        ups = find_upcoming_events(now_jst, days_ahead=3)
        highs = [e for e in ups if e.get("importance") == "high"]
        if not highs:
            return ""

        def _lbl(d):
            delta = (d - now_jst.date()).days
            return "本日" if delta == 0 else ("明日" if delta == 1 else ("明後日" if delta == 2 else f"{delta}日後"))

        e0 = highs[0]
        delta0 = (e0["date"] - now_jst.date()).days
        emoji = "🚨" if delta0 <= 1 else ("⏰" if delta0 == 2 else "📅")
        when0 = _lbl(e0["date"])
        date0 = f"{e0['date'].month}/{e0['date'].day}"
        more = f"　ほか{len(highs) - 1}件" if len(highs) > 1 else ""
        return f'''  <!-- 注目の経済指標バナー（発表3日前〜当日まで常時表示・📰更新履歴とは別枠。preview.html へ自動リンク。2026-07-04 薄型化）-->
  <a href="preview.html" style="display:block;text-decoration:none;background:linear-gradient(135deg,#cf222e,#bc4c00);color:#fff;border-radius:8px;padding:10px 16px;margin-bottom:12px;font-size:.9rem;font-weight:600;line-height:1.6">{emoji} <span style="background:rgba(255,255,255,.22);border-radius:6px;padding:1px 8px">{when0}</span> {flag.get(e0["country"], "")} {e0["name"]}（{date0}）{more} — 結果別シナリオを見る →</a>'''
    except Exception as e:
        print(f"  ⚠️ indicator preview banner 生成スキップ: {e}")
        return ""


def _latest_signal_lab():
    """公開中（noindex でない）の研究日誌の本数と、番号がいちばん大きい1本の (ファイル名, 題名, 公開日)。"""
    import glob as _glob
    found = []
    for path in _glob.glob("guide-signal-lab-*.html"):
        m = re.match(r"guide-signal-lab-(\d+)\.html$", os.path.basename(path))
        if not m:
            continue
        with open(path, encoding="utf-8") as f:
            h = f.read()
        if '<meta name="robots" content="noindex' in h:
            continue
        found.append((int(m.group(1)), path, h))
    if not found:
        return 0, None
    num, path, h = max(found)
    t = re.search(r"<title>(.*?)</title>", h, re.S)
    title = SITE_SUFFIX_RE.sub("", html.unescape(t.group(1)).strip()) if t else f"研究日誌 #{num}"
    d = re.search(r'"datePublished"\s*:\s*"(\d{4})-(\d{2})-(\d{2})', h)
    date = f"{int(d.group(2))}月{int(d.group(3))}日" if d else ""
    return len(found), (os.path.basename(path), title, date)


def research_band_title(title, fn=""):
    """トップに出す研究日誌の題名＝「？」までの問いと【研究日誌 #N】だけ（2026-09-26 法務チェック・グレー1）。
    題名の後半には勝率などの数字が入ることが多い（例「4時間足だけ63.9%で優位」）＝トップ（広告のあるページ）に
    成績の数字を出さない方針が日によって自動で破られるので、問いだけにする。数字が残るなら番号だけにする。"""
    mnum = re.search(r"【研究日誌 #\d+】", title)
    num = mnum.group(0) if mnum else ""
    if not num:
        mf = re.search(r"guide-signal-lab-(\d+)\.html", fn or "")
        num = f"【研究日誌 #{int(mf.group(1)):03d}】" if mf else ""
    head = title.split("？", 1)[0] + "？" if "？" in title else ""
    shown = head + num if head else ""
    if not shown or re.search(r"\d+(?:\.\d+)?\s*[%％]|勝率|ポイント", shown):
        shown = num.strip("【】") or "研究日誌"
    return shown


def build_research_band():
    """🧪 このサイトがしていること（トップのヒーロー画像の直後・2026-09-26 オーナー判断「研究を主軸に」）。
    数字は research_map（🗺️ いま検証中のこと と同じ組み立て）、最新の研究日誌はファイルから毎回拾う。
    ⚠️ 成績の数字（勝率など）はトップに出さない＝「このサイトで勝てる」と読ませない（法務チェック 2026-09-26）。
    組み立てに失敗しても空文字を返す＝トップ全体は落とさない。"""
    try:
        import research_map
        m = research_map.collect()
        n_journal, latest = _latest_signal_lab()
        today = ""
        if latest:
            fn, title, date = latest
            when = f"（{date}）" if date else ""
            today = (f'<div class="rs-today">📖 最新の研究日誌{when}：'
                     f'<a href="{html.escape(fn)}">{html.escape(research_band_title(title, fn))}</a>'
                     f'<br><span style="font-size:.8rem;color:#6e7781">※ 問いの答えは記事の中で、偶然のぶれも含めて説明しています。'
                     f'売買のおすすめではありません。</span></div>')
        return f"""
  <div class="rs-band">
    <div class="rs-lead">🧪 <b>このサイトがしていること</b>：投資の「定説」や売買の合図が本当に効くのかを、<b>データで確かめて記録</b>しています。
    見つけた条件は登録してから、その後のデータで採点し直し、<b>うまくいかなかった結果も消さずに公開</b>しています。</div>
    <div class="rs-stats">
      <div><b>{m["n_active"]}本</b><span>登録後のデータで追っている仮説（結論はまだ）</span></div>
      <div><b>{n_journal}本</b><span>研究日誌（毎朝1本）</span></div>
      <div><b>{len(m["ended"])}本</b><span>終わった検証（記録は残す）</span></div>
    </div>
    {today}
    <div class="rs-btns">
      <a class="pri" href="track-record.html#map">🗺️ いま検証中のこと</a>
      <a href="research-list.html">📋 いま検証中の一覧（日本株・為替など）</a>
      <a href="guides.html#cat-lab">🧪 研究日誌を読む</a>
      <a href="guide-sore-honto.html">🔎 定説シミュレーター</a>
      <a href="guide-how-we-research.html">🧭 はじめての方へ</a>
    </div>
  </div>
"""
    except Exception as e:  # noqa: BLE001 — トップは本番出力。帯の不具合で止めない
        print(f"  ⚠️ 研究の帯を作れませんでした: {e}")
        return ""


def build_morning_digest_banner(now_jst, data, sentiment_label):
    """🌅 今朝の3行ダイジェスト＋重要イベントカウントダウン（2026-06-11 新設）。
    ①直近の主な値動き（前日比の大きい順）②今日の経済イベント ③市場の温度（VIX）を
    既に取得済みのデータから毎回自動生成する。事実とデータの表示のみ（方向観・売買示唆は出さない）。
    カウントダウンは CPI/FOMC/日銀会合/雇用統計 の「次回」までの日数。失敗時は空文字（自動で消える）。"""
    try:
        flag = {"jp": "🇯🇵", "us": "🇺🇸", "eu": "🇪🇺", "uk": "🇬🇧", "cn": "🇨🇳", "au": "🇦🇺"}
        today = now_jst.date()

        # ── ① 直近の主な値動き（前日比の絶対値が大きい順に3つ）──
        names = {"nikkei": "日経平均", "sp500": "S&P500", "usdjpy": "ドル円",
                 "eurjpy": "ユーロ円", "oil": "原油", "gold": "金",
                 "btc": "BTC", "eth": "ETH"}
        movers = []
        for k, nm in names.items():
            _, _, chg = data.get(k, (None, None, None))
            if chg is not None:
                movers.append((nm, chg))
        movers.sort(key=lambda x: abs(x[1]), reverse=True)
        if movers:
            parts = []
            for nm, chg in movers[:3]:
                cls = "md-up" if chg >= 0 else "md-down"
                arrow = "▲" if chg >= 0 else "▼"
                parts.append(f'{nm} <span class="{cls}">{arrow}{abs(chg):.1f}%</span>')
            line1 = "値動きが大きい順：" + "・".join(parts) + "（前日比）"
        else:
            line1 = "価格データを取得中です"

        # ── ② 今日の経済イベント（無ければ次の high を案内）──
        ups = find_upcoming_events(now_jst, days_ahead=7)
        todays = [e for e in ups if e["date"] == today]
        if todays:
            ev = "・".join(f'{"🚨" if e["importance"] == "high" else "📌"}{flag.get(e["country"], "")} {e["name"]}'
                           for e in todays[:3])
            more = f"　ほか{len(todays) - 3}件" if len(todays) > 3 else ""
            line2 = f"本日：{ev}{more}"
        else:
            nxt = next((e for e in ups if e["importance"] == "high"), None)
            if nxt:
                d = (nxt["date"] - today).days
                line2 = (f'本日の重要指標はなし。次は {flag.get(nxt["country"], "")} {nxt["name"]}'
                         f'（{nxt["date"].month}/{nxt["date"].day}・あと{d}日）')
            else:
                line2 = "直近1週間に主要な経済指標の予定はありません"

        # ── ③ 市場の温度（VIX＋センチメント）──
        vix_txt = ""
        try:
            vix_val, _, _ = get_price("^VIX")
            if vix_val is not None:
                if vix_val < 13:
                    lv = "きわめて落ち着いた水準"
                elif vix_val < 17:
                    lv = "落ち着いた水準"
                elif vix_val < 22:
                    lv = "やや神経質な水準"
                elif vix_val < 30:
                    lv = "警戒水準"
                else:
                    lv = "強い警戒水準"
                vix_txt = f'恐怖指数VIX <b>{vix_val:.1f}</b>（{lv}）・'
        except Exception:
            pass
        line3 = f'市場の温度：{vix_txt}センチメント判定は「<b>{sentiment_label}</b>」'

        # ── 重要イベントカウントダウン（次回の CPI / FOMC / 日銀 / 雇用統計）──
        keys = [("米CPI", "🇺🇸 米CPI"), ("FOMC（結果発表）", "🇺🇸 FOMC"),
                ("日銀会合（結果発表）", "🇯🇵 日銀会合"), ("米雇用統計", "🇺🇸 雇用統計")]
        chips = []
        for sub, lbl in keys:
            nxt_date = None
            for ed, c, imp, n, desc in dated_economic_events():   # 年またぎ＝12月の発表が済んだら翌年1月を数える
                if sub not in n:
                    continue
                if ed >= today and (nxt_date is None or ed < nxt_date):
                    nxt_date = ed
            if nxt_date:
                dd = (nxt_date - today).days
                when = "<b>本日</b>" if dd == 0 else (f"<b>あと{dd}日</b>" if dd <= 3 else f"あと{dd}日")
                chips.append((dd, f'<span class="md-chip">{lbl} {when}（{nxt_date.month}/{nxt_date.day}）</span>'))
        chips.sort(key=lambda x: x[0])
        chips_html = ""
        if chips:
            # 2026-07-04 トップ整理第2弾: カウントダウンは <details> に畳む（スマホの縦圧縮・開けば従来どおり）
            chips_html = ('\n    <details class="md-fold"><summary>📅 次の重要イベントまでのカウントダウンを見る</summary>'
                          '<div class="md-chips">' + "".join(c for _, c in chips)
                          + '<a href="calendar.html" class="md-chip" style="text-decoration:none">📅 カレンダー →</a></div></details>')

        title = "🌅 今朝の3行" if now_jst.hour < 12 else "🌇 今日の3行"
        upd = now_jst.strftime("%H:%M")
        return f'''  <!-- 今朝の3行ダイジェスト＋重要イベントカウントダウン（毎回自動生成・事実とデータのみ）-->
  <div class="morning-digest">
    <div class="md-title">{title} <span class="md-sub">忙しい人のための30秒まとめ（{upd} JST 更新）</span></div>
    <div class="md-line">📈 {line1}</div>
    <div class="md-line">📅 {line2}</div>
    <div class="md-line">🌡️ {line3}</div>{chips_html}
  </div>'''
    except Exception as e:
        print(f"  ⚠️ morning digest 生成スキップ: {e}")
        return ""


def build_weekly_history_item(now_jst):
    """📰 更新履歴 に載せる「今週の投資戦略」エントリを {date, line} で返す（日付降順ソート用）。
    最新の guide-weekly を自動検出。記事が無ければ None。line は先頭スペース・末尾<br>なし。"""
    try:
        latest_file, latest_date = _find_latest_weekly_article()
        if not latest_file:
            return None
        rng = _weekly_range_label(latest_date)
        pub = (latest_date - timedelta(days=1)).strftime("%Y-%m-%d")  # 生成された日曜＝週開始(月)の前日
        line = (f'・<b>{pub}</b>: 📅 解説「<a href="{latest_file}" style="color:#0969da">'
                f'<b>今週の投資戦略（{rng}）：注目指標と3シナリオ別マーケット展望</b></a>」公開')
        return {"date": pub, "line": line}
    except Exception as e:
        print(f"  ⚠️ weekly history item 生成スキップ: {e}")
        return None


def build_featured_guides():
    """🆕 2026-06-01 トップに『注目の解説記事』を前面表示。
    独自の厚い解説記事を目立たせ、"データ寄せ集め"感を薄める（AdSense低価値対策＋内部リンク＋UX）。"""
    items = [
        ("guide-oriental-land-2026-06.html", "🏰", "オリエンタルランド（4661）はなぜ約6割安に？", "暴落の5つの理由と「復活」3シナリオをフラットに整理"),
        ("guide-bank-stocks-2026-05.html", "🏦", "日銀利上げで銀行株はどうなる？", "メガバンク vs 地方銀行の違い・利ざや・株主還元を整理"),
        ("guide-japan-strategy-2026-05.html", "🗾", "2026年 日本株の歩き方", "攻め（AI半導体・銀行）と守り（ディフェンシブ）のセクター戦略"),
        ("guide-softbank-group-2026-05.html", "📱", "ソフトバンクグループ（9984）徹底解説", "OpenAI・Arm・Vision Fund と NAV、5つのリスクまで網羅"),
        ("guide-nvidia-2026-05.html", "🎮", "NVIDIA 決算解説", "AI相場の中心銘柄を決算からフラットに読み解く"),
        ("guide-nisa.html", "💰", "新NISA 完全ガイド", "制度の基本と、長期保有・高配当・積立の考え方"),
    ]
    cards = "\n".join(
        f'''      <a href="{f}" style="display:block;background:#ffffff;border:1px solid #d0d7de;border-radius:12px;padding:18px 22px;text-decoration:none">
        <div style="font-size:1.0rem;font-weight:700;color:#0969da;margin-bottom:6px">{e} {t}</div>
        <div style="font-size:.8rem;color:#57606a;line-height:1.6">{d}</div>
      </a>'''
        for f, e, t, d in items
    )
    return f'''  <!-- 注目の解説記事（独自コンテンツを前面に）-->
  <div style="margin-top:48px;padding-top:24px;border-top:1px solid #d0d7de">
    <div style="font-size:1.2rem;font-weight:700;color:#1f2328;margin-bottom:6px">📚 注目の解説記事</div>
    <div style="font-size:.88rem;color:#57606a;margin-bottom:20px">投資の「なぜ？」を、出典付きでわかりやすく解説（<a href="guides.html" style="color:#1f6feb;text-decoration:none">解説記事の一覧 →</a>）</div>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px">
{cards}
    </div>
  </div>
'''


def build_news_ticker_section():
    """⚡最新ニュース・ライブフィード枠（2026-07-09 新設・同日夜に市場タグ/絞り込み/カード内ミニ一覧を追加）。
    news-ticker.json（GitHub Actions news-ticker.yml が毎時生成・SYNC禁忌）を閲覧時に JS で fetch して
    描画する＝index.html を再生成しなくても常に最新の見出しが出る。
    市場タグ（c=stocks/fx/commodity/crypto/macro/biz）は build_news_ticker.py のキーワード照合＝AI不使用・コスト0。
    同じ JS が各マーケットカード内の <div class="mw-ticker-mini" data-mwcat="…"> にも該当市場の最新3件を流し込む。
    ※この関数は f-string ではない（JS の中括弧をそのまま書くため）。"""
    return '''  <!-- ⚡ 最新ニュース・ライブフィード（news-ticker.json を閲覧時に取得・毎時Action更新・AI不使用） -->
  <div style="background:#ffffff;border:1px solid #d0d7de;border-left:4px solid #fb8500;border-radius:8px;padding:14px 22px;margin-bottom:12px">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:4px">
      <span style="color:#fb8500;font-weight:700">⚡ 最新マーケットニュース <span style="font-size:.72rem;color:#57606a;font-weight:500">（各社見出しを自動収集・毎時更新）</span></span>
      <span id="mwTickerMeta" style="font-size:.74rem;color:#57606a">読み込み中…</span>
    </div>
    <div id="mwTickerFilters" style="display:flex;gap:6px;flex-wrap:wrap;margin:6px 0 8px"></div>
    <div id="mwTickerList" style="font-size:.86rem;line-height:1.6"></div>
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-top:8px">
      <span style="font-size:.7rem;color:#6e7781">見出しリンク先は各社の外部サイト。市場タグは機械判定の参考情報です。掲載は情報提供のみを目的とし、投資助言ではありません。</span>
      <a id="mwTickerMore" href="javascript:void(0)" style="display:none;color:#0969da;font-size:.78rem;font-weight:600;text-decoration:none">さらに表示 ▼</a>
    </div>
  </div>
  <script>
  (function(){
    var CAT={stocks:['📈株式','#0969da'],fx:['💱為替','#8250df'],commodity:['🛢商品','#bc4c00'],
             crypto:['🪙暗号','#9a6700'],macro:['🏛マクロ','#1a7f37'],biz:['📰経済','#6e7781']};
    var list=document.getElementById('mwTickerList'),meta=document.getElementById('mwTickerMeta'),
        more=document.getElementById('mwTickerMore'),fbar=document.getElementById('mwTickerFilters');
    var all=[],filter='',shown=8;
    function cat(n){return CAT[n.c]?n.c:'biz';}
    function rel(iso){var m=(Date.now()-new Date(iso).getTime())/60000;if(!isFinite(m)||m<0)return'';
      if(m<1)return'たった今';if(m<60)return Math.floor(m)+'分前';if(m<1440)return Math.floor(m/60)+'時間前';return Math.floor(m/1440)+'日前';}
    function badge(n){var c=CAT[cat(n)];var b=document.createElement('span');
      b.style.cssText='font-size:.68rem;font-weight:700;color:#ffffff;background:'+c[1]+';border-radius:9px;padding:1px 7px;white-space:nowrap';
      b.textContent=c[0];return b;}
    function row(n){var d=document.createElement('div');d.style.cssText='padding:5px 0;border-bottom:1px dashed #d8dee4;display:flex;gap:8px;align-items:baseline;flex-wrap:wrap';
      var tm=document.createElement('span');tm.style.cssText='color:#57606a;font-size:.74rem;white-space:nowrap;min-width:56px';tm.textContent=rel(n.dt);
      var a=document.createElement('a');a.href=n.u;a.target='_blank';a.rel='noopener nofollow';
      a.style.cssText='color:#0969da;text-decoration:none;font-weight:600;flex:1;min-width:200px';a.textContent=(n.e||'😐')+' '+n.t;
      var s=document.createElement('span');s.style.cssText='color:#6e7781;font-size:.72rem;white-space:nowrap';s.textContent=n.s;
      d.appendChild(tm);d.appendChild(badge(n));d.appendChild(a);d.appendChild(s);return d;}
    function render(){
      var items=filter?all.filter(function(n){return cat(n)===filter;}):all;
      list.textContent='';
      if(!items.length){list.innerHTML='<span style="color:#6e7781;font-size:.82rem">この市場の直近の見出しはいまのところありません。</span>';more.style.display='none';return;}
      items.slice(0,shown).forEach(function(n){list.appendChild(row(n));});
      more.style.display=items.length>shown?'inline':'none';}
    function mkbtn(key,label,color){var b=document.createElement('button');
      b.style.cssText='font-size:.74rem;font-weight:700;border-radius:14px;padding:3px 11px;cursor:pointer;border:1px solid #d0d7de;background:#f6f8fa;color:#57606a';
      b.textContent=label;
      b.onclick=function(){filter=key;shown=8;
        Array.prototype.forEach.call(fbar.children,function(x){x.style.background='#f6f8fa';x.style.color='#57606a';x.style.borderColor='#d0d7de';});
        b.style.background=color;b.style.color='#ffffff';b.style.borderColor=color;render();};
      fbar.appendChild(b);return b;}
    var btnAll=mkbtn('','すべて','#fb8500');
    Object.keys(CAT).forEach(function(k){mkbtn(k,CAT[k][0],CAT[k][1]);});
    more.onclick=function(){shown=24;render();};
    fetch('news-ticker.json?t='+Date.now(),{cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.json();}).then(function(d){
      all=(d.items||[]).filter(function(n){return /^https?:\\/\\//.test(n.u||'')&&n.t;});
      if(!all.length)throw 0;
      btnAll.onclick();
      var u=new Date(d.updated);
      meta.textContent='最終取得 '+(u.getMonth()+1)+'/'+u.getDate()+' '+('0'+u.getHours()).slice(-2)+':'+('0'+u.getMinutes()).slice(-2)+' JST';
      // 各マーケットカード内のミニ一覧（該当市場の最新3件・見出しのみ＝AI解説なし）
      Array.prototype.forEach.call(document.querySelectorAll('.mw-ticker-mini'),function(el){
        var mc=el.getAttribute('data-mwcat');
        var xs=all.filter(function(n){return cat(n)===mc;}).slice(0,3);
        if(!xs.length){return;}
        var h=document.createElement('div');h.style.cssText='font-size:.76rem;font-weight:700;color:#fb8500;margin:10px 0 2px';
        h.textContent='⚡ 最新の見出し（毎時自動更新）';el.appendChild(h);
        xs.forEach(function(n){var r2=document.createElement('div');r2.style.cssText='font-size:.78rem;padding:2px 0;display:flex;gap:6px;align-items:baseline';
          var t2=document.createElement('span');t2.style.cssText='color:#57606a;font-size:.7rem;white-space:nowrap';t2.textContent=rel(n.dt);
          var a2=document.createElement('a');a2.href=n.u;a2.target='_blank';a2.rel='noopener nofollow';
          a2.style.cssText='color:#0969da;text-decoration:none';a2.textContent=n.t;
          r2.appendChild(t2);r2.appendChild(a2);el.appendChild(r2);});});
    }).catch(function(){meta.textContent='';
      list.innerHTML='<span style="color:#6e7781;font-size:.82rem">最新ニュースを読み込めませんでした（時間をおいて再読み込みしてください）。</span>';});
  })();
  </script>
'''


# ─────────────────────────────────────────
# 🆕 2026-09-23 トップ刷新（Yahoo!ファイナンス型の一覧性・オーナー判断）
#   指数の帯（左端にセンチメント・5日の折れ線）／日本株ランキングのタブ／
#   お金の流れ（通貨の強弱＋業種の強弱）。どれも事実のデータの中立提示で、売買の推奨ではない。
#   データが取れない部品は空文字を返す＝枠ごと消える（トップ全体は止めない）。
# ─────────────────────────────────────────
JP_RANKINGS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jp-rankings.json")

# 帯に並べる銘柄（キー, 表示名, Yahoo シンボル, 小数桁）。価格と前日比はカードと同じ data から取る
#   ＝帯とカードで数字がずれない（オーナー指摘「上の数字とずれている」2026-09-23）
BAND_ITEMS = [
    ("nikkei", "日経平均", "^N225", 0), ("dow", "NYダウ", "^DJI", 0),
    ("sp500", "S&amp;P500", "^GSPC", 2), ("nasdaq", "ナスダック", "^IXIC", 2),
    ("usdjpy", "ドル円", "JPY=X", 2), ("gold", "金", "GC=F", 2),
    ("oil", "WTI原油", "CL=F", 2), ("btc", "ビットコイン", "BTC-USD", 0),
]

AD2_BLOCK = _ad_block(["kabu"])  # トップの広告②＝DMM株（①の松井証券FXと別の広告主にして、しつこさを減らす）

TOP_LAYOUT_CSS = """
    /* 指数の帯 */
    .ib-wrap{margin:0 0 16px}
    .ib-row{display:flex;overflow-x:auto;border:1px solid #d0d7de;border-radius:8px;background:#fff;scrollbar-width:thin}
    .ib-cell{flex:1 1 0;min-width:104px;display:flex;flex-direction:column;padding:8px 10px;border-right:1px solid #eaeef2;text-decoration:none;color:#1f2328}
    .ib-cell:last-child{border-right:0}.ib-cell:hover{background:#f6f8fa}
    .ib-name{font-size:11.5px;color:#57606a;font-weight:600}
    .ib-price{font-size:16px;font-weight:700;font-variant-numeric:tabular-nums;line-height:1.3}
    .ib-chg{font-size:12.5px;font-weight:700;font-variant-numeric:tabular-nums}
    .ib-spark{display:block;width:100%;height:22px;margin-top:4px}
    .ib-sent{flex:1.15 1 0;min-width:120px}
    .ib-sent-v{font-size:15px;font-weight:800;line-height:1.35;white-space:nowrap}
    .ib-sent-s{font-size:11px;color:#6e7781}
    .ib-meta{font-size:11px;color:#6e7781;text-align:right;margin-top:4px}
    /* 見出し（ランキング・お金の流れ共通） */
    .rk-head{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:6px;border-bottom:2px solid #2C4F8F;padding-bottom:6px}
    .rk-head h2{margin:0;font-size:18px;color:#1f2328}.rk-asof{font-size:12px;color:#6e7781}
    /* 日本株ランキング（タブ） */
    .rk-wrap{margin:24px 0}
    .rk-tabs{display:flex;gap:4px;margin:10px 0 0}
    .rk-tab{flex:1;max-width:180px;padding:8px 10px;border:1px solid #d0d7de;border-bottom:0;border-radius:6px 6px 0 0;background:#f6f8fa;font:inherit;font-size:13.5px;font-weight:600;color:#57606a;cursor:pointer;white-space:nowrap}
    .rk-tab.on{background:#fff;color:#2C4F8F;border-color:#2C4F8F;border-width:2px 1px 0}
    .rk-table{width:100%;border-collapse:collapse;border:1px solid #d0d7de;background:#fff;font-size:13.5px}
    .rk-table th{background:#f6f8fa;font-size:12px;color:#57606a;text-align:left;padding:6px 8px;border-bottom:1px solid #d0d7de}
    .rk-table th:nth-child(n+3){text-align:right}
    .rk-table td{padding:7px 8px;border-bottom:1px solid #eaeef2;vertical-align:top}
    .rk-table .rk{width:28px;color:#6e7781;font-weight:700;text-align:center}
    .rk-table .nm{min-width:0;overflow-wrap:anywhere}
    .rk-table .num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
    .rk-table .sub{color:#57606a}
    .rk-table .cd{display:inline-block;min-width:3.2em;color:#6e7781;font-size:12px;margin-right:6px}
    .rk-table .sc{display:block;font-size:11px;color:#8c959f;margin-left:3.9em}
    .rk-foot{display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;font-size:12px;color:#6e7781;margin-top:6px}
    .rk-foot a{color:#0969da;font-weight:600}
    /* お金の流れ（通貨の強弱＋業種の強弱） */
    .flow-row{margin:0 0 8px}
    .cs-wrap{margin:24px 0}
    .cs-box{border:1px solid #d0d7de;border-radius:8px;background:#fff;padding:12px 16px;margin-top:10px}
    .cs-row{display:grid;grid-template-columns:150px 1fr 64px;align-items:center;gap:10px;padding:5px 0}
    .cs-cur{font-weight:700;font-size:14px;color:#1f2328}.cs-cur small{color:#6e7781;font-weight:600;margin-left:2px}
    .cs-cur .sc-n{display:block;font-size:11px;font-weight:500;color:#8c959f;margin:0}
    .cs-track{position:relative;height:14px;background:#f6f8fa;border-radius:3px}
    .cs-track::before{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:#8c959f}
    .cs-bar{position:absolute;top:0;bottom:0;border-radius:3px}
    .cs-bar.pos{left:50%;background:#1a7f37}.cs-bar.neg{right:50%;background:#cf222e}
    .cs-val{text-align:right;font-weight:700;font-variant-numeric:tabular-nums;font-size:14px}
    .cs-note{font-size:12px;color:#6e7781;margin-top:8px;line-height:1.6}
    .sc-label{font-size:12px;font-weight:700;color:#57606a;margin:10px 0 2px}
    .br-line{display:flex;align-items:center;gap:8px;font-size:13px;font-weight:700;white-space:nowrap}
    .br-bar{flex:1;display:flex;height:10px;border-radius:5px;overflow:hidden;background:#eaeef2}
    .br-dn{background:#cf222e}.br-up{background:#1a7f37;margin-left:auto}
    @media(min-width:900px){
      .flow-row{display:grid;grid-template-columns:1fr 1fr;gap:16px}
      .flow-row .cs-wrap{display:flex;flex-direction:column;margin:24px 0}
      .flow-row .cs-box{flex:1}
      .flow-row .cs-row{grid-template-columns:130px 1fr 60px}
    }
    /* AI 投資判断を4列に（2026-09-23） */
    .ai-analysis-grid{grid-template-columns:repeat(4,1fr)!important}
    @media(max-width:1000px){.ai-analysis-grid{grid-template-columns:repeat(2,1fr)!important}}
    @media(max-width:560px){.ai-analysis-grid{grid-template-columns:1fr!important}}
    /* 広告は前後に余白（しつこく見せない）・スマホ用バナーは画面幅に縮める */
    .ad-gap{margin:40px 0}
    .a8-mobile img{max-width:100%;height:auto}
    /* 資産別カードの項目名を折り返さない */
    .price-label{white-space:nowrap;margin-right:10px}
    .price-value{text-align:right;white-space:nowrap}
    @media(max-width:1100px) and (min-width:700px){.price-value{white-space:normal}}
    @media(max-width:699px){.price-value{white-space:normal}}
    @media(max-width:560px){
      .rk-table .sc{display:none}.rk-table td,.rk-table th{padding:6px 5px}.rk-table{font-size:12.5px}
      .rk-table th:nth-child(5),.rk-table td:nth-child(5){display:none}.rk-table .cd{display:block;margin:0}
      .rk-tab{font-size:12.5px;padding:8px 4px}
      .cs-row{grid-template-columns:104px 1fr 56px;gap:6px}.cs-cur small{display:none}.cs-cur small.sc-n{display:block}
      .cs-cur,.cs-val{font-size:13px}
      .br-line{flex-wrap:wrap;justify-content:space-between;row-gap:6px}.br-bar{order:3;flex:0 0 100%}
    }
    body.dark .ib-row,body.dark .rk-table,body.dark .rk-tab.on,body.dark .cs-box{background:#161b22;border-color:#30363d}
    body.dark .ib-cell{color:#e6edf3;border-color:#30363d}body.dark .ib-cell:hover{background:#1c2128}
    body.dark .rk-table th,body.dark .rk-tab{background:#0d1117;color:#8b949e;border-color:#30363d}
    body.dark .rk-table td{border-color:#21262d}body.dark .rk-tab.on{color:#58a6ff;border-color:#58a6ff}
    body.dark .rk-head{border-color:#58a6ff}body.dark .rk-head h2,body.dark .cs-cur{color:#e6edf3}
    body.dark .cs-track{background:#0d1117}body.dark .sc-label{color:#8b949e}body.dark .br-bar{background:#30363d}
"""


def fetch_spark_closes(sym, n=5):
    """直近 n 営業日の日足終値（帯の折れ線用）。Yahoo chart API 直叩き・失敗時は []。"""
    try:
        u = ("https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(sym)
             + "?range=1mo&interval=1d")
        req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
        res = json.load(urllib.request.urlopen(req, timeout=15))["chart"]["result"][0]
        closes = [float(c) for c in res["indicators"]["quote"][0]["close"] if c is not None]
        return closes[-n:] if len(closes) >= 2 else []
    except Exception as e:
        print(f"  ⚠️ 折れ線 {sym}: 取得失敗（その銘柄だけ線なし）: {e}")
        return []


def _spark_svg(vals):
    """終値の列から小さな折れ線 SVG。5日で上がっていれば緑・下がっていれば赤。"""
    w, h, pad = 96, 22, 2
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = [(pad + i * (w - 2 * pad) / (len(vals) - 1), pad + (hi - v) / rng * (h - 2 * pad))
           for i, v in enumerate(vals)]
    col = "#1a7f37" if vals[-1] >= vals[0] else "#cf222e"
    d = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    lx, ly = pts[-1]
    return (f'<svg class="ib-spark" viewBox="0 0 {w} {h}" preserveAspectRatio="none" aria-hidden="true">'
            f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="1.6" stroke-linejoin="round" '
            f'stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
            f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="2" fill="{col}"/></svg>')


def build_index_band(data, sparks, label, emoji, color):
    """指数の帯。左端＝本日のセンチメント、続いて8銘柄の価格・前日比・5日の折れ線。
    価格が取れなかった銘柄はマスごと出さない。"""
    cells = [f'<a class="ib-cell ib-sent" href="market-health.html" title="本日のマーケットセンチメント" '
             f'style="background:{color}14"><span class="ib-name">本日の地合い</span>'
             f'<span class="ib-sent-v" style="color:{color}">{emoji} {label}</span>'
             f'<span class="ib-sent-s">センチメント判定</span></a>']
    for key, name, _sym, dec in BAND_ITEMS:
        last, _prev, chg = data.get(key, (None, None, None))
        if last is None:
            continue
        price = f"{last:,.{dec}f}"
        if chg is None:
            chg_html = '<span class="ib-chg">―</span>'
        else:
            cls = "up" if chg > 0 else "down" if chg < 0 else ""
            arrow = "▲" if chg > 0 else "▼" if chg < 0 else "―"
            chg_html = f'<span class="ib-chg {cls}">{arrow}{abs(chg):.2f}%</span>'
        sp = sparks.get(key) or []
        spark = _spark_svg(sp) if len(sp) >= 2 else ""
        tip = f' title="直近{len(sp)}営業日の推移（{(sp[-1] / sp[0] - 1) * 100:+.2f}%）"' if spark and sp[0] else ""
        cells.append(f'<a class="ib-cell" href="charts.html"{tip}><span class="ib-name">{name}</span>'
                     f'<span class="ib-price">{price}</span>{chg_html}{spark}</a>')
    return ('\n  <!-- 🆕 指数の帯（2026-09-23） -->\n  <div class="ib-wrap" aria-label="主要指数">'
            f'<div class="ib-row">{"".join(cells)}</div>'
            '<div class="ib-meta">数字は前日終値比 ・ 線は直近5営業日の推移 ・ 遅延あり</div></div>\n')


# 通貨強弱＝テクニカルアラート（generate_technical_alerts.calc_currency_strength）と同じ式。
#   あちらは yfinance の重い依存ごと読むことになるので、式だけをここに置く（ペア表を変えたら両方直す）
FX_STRENGTH_PAIRS = {
    "USDJPY=X": ("USD", "JPY"), "EURJPY=X": ("EUR", "JPY"), "GBPJPY=X": ("GBP", "JPY"),
    "AUDJPY=X": ("AUD", "JPY"), "EURUSD=X": ("EUR", "USD"), "GBPUSD=X": ("GBP", "USD"),
    "AUDUSD=X": ("AUD", "USD"), "EURAUD=X": ("EUR", "AUD"), "GBPAUD=X": ("GBP", "AUD"),
}


def calc_currency_strength(pair_changes):
    """{ペア: 24h変化率%} → {通貨: 強弱%}。base は +、quote は − で集計して平均。純関数。"""
    if not pair_changes:
        return None
    scores = {c: [] for c in ("USD", "EUR", "GBP", "JPY", "AUD")}
    for pair, ch in pair_changes.items():
        base, quote = FX_STRENGTH_PAIRS[pair]
        scores[base].append(ch)
        scores[quote].append(-ch)
    return {c: (sum(v) / len(v) if v else None) for c, v in scores.items()}


def fetch_currency_strength():
    """9ペアの1時間足から24時間変化率を取り、通貨強弱を返す。全滅なら None。"""
    changes = {}
    for pair in FX_STRENGTH_PAIRS:
        try:
            u = ("https://query1.finance.yahoo.com/v8/finance/chart/" + urllib.parse.quote(pair)
                 + "?range=5d&interval=1h")
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            res = json.load(urllib.request.urlopen(req, timeout=15))["chart"]["result"][0]
            c = [float(x) for x in res["indicators"]["quote"][0]["close"] if x is not None]
            if len(c) >= 25 and c[-24]:
                changes[pair] = (c[-1] - c[-24]) / c[-24] * 100
        except Exception as e:
            print(f"  ⚠️ 通貨強弱 {pair}: 取得失敗: {e}")
    return calc_currency_strength(changes)


def build_currency_strength_panel(cs, now_jst):
    """通貨の強弱（中央から左右に伸びる棒）。値が無ければ空文字。"""
    valid = sorted([(c, v) for c, v in (cs or {}).items() if v is not None], key=lambda x: -x[1])
    if not valid:
        return ""
    names = {"USD": ("🇺🇸", "米ドル"), "EUR": ("🇪🇺", "ユーロ"), "GBP": ("🇬🇧", "英ポンド"),
             "JPY": ("🇯🇵", "日本円"), "AUD": ("🇦🇺", "豪ドル")}
    mx = max(abs(v) for _, v in valid) or 1
    rows = []
    for c, v in valid:
        side = "pos" if v >= 0 else "neg"
        cls = "up" if v > 0 else "down" if v < 0 else ""
        fl, nm = names[c]
        rows.append(f'<div class="cs-row"><span class="cs-cur">{fl} {nm} <small>{c}</small></span>'
                    f'<span class="cs-track"><span class="cs-bar {side}" style="width:{abs(v) / mx * 50:.1f}%"></span></span>'
                    f'<span class="cs-val {cls}">{v:+.2f}%</span></div>')
    when = f"{now_jst.month}/{now_jst.day} {now_jst:%H:%M}"
    return f'''
    <section class="cs-wrap">
      <div class="rk-head"><h2>💪 通貨の強弱</h2><span class="rk-asof">直近24時間・主要9ペアから算出・{when} 時点</span></div>
      <div class="cs-box">{"".join(rows)}
        <div class="cs-note">右に伸びるほど他の通貨に対して買われ、左に伸びるほど売られています。各通貨を含むペアの24時間変化率の平均です。</div>
      </div>
    </section>'''


def _load_rankings(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def build_top_rankings(path):
    """日本株ランキング（値上がり・値下がり・出来高急増のタブ、各上位10）。JSON が無ければ空文字。"""
    import unicodedata
    d = _load_rankings(path)
    if not d:
        return ""

    def _yen(v):
        v = v or 0
        return f"{v / 10000:.2f}兆円" if v >= 10000 else f"{v:,.0f}億円"

    def _rows(items, kind):
        out = []
        for r in items[:10]:
            pct = (r.get("pct") or 0) * 100
            cls = "up" if pct > 0 else "down" if pct < 0 else ""
            last = f'{r.get("relvol", "")}倍' if kind == "h" else _yen(r.get("turnover_d1"))
            nm = html.escape(unicodedata.normalize("NFKC", str(r.get("name", ""))))
            out.append(f'<tr class="rk-row-{kind}"><td class="rk">{r.get("rank", "")}</td>'
                       f'<td class="nm"><span class="cd">{html.escape(str(r.get("code", "")))}</span>{nm}'
                       f'<span class="sc">{html.escape(str(r.get("sector", "")))}</span></td>'
                       f'<td class="num">{(r.get("price") or 0):,.0f}</td>'
                       f'<td class="num {cls}">{pct:+.2f}%</td><td class="num sub">{last}</td></tr>')
        return "".join(out)

    tabs = [("g", "gainers", "値上がり", "売買代金"), ("l", "losers", "値下がり", "売買代金"),
            ("h", "hot", "出来高急増", "出来高(平常比)")]
    btns = "".join(f'<button class="rk-tab{" on" if i == 0 else ""}" data-t="{k}" role="tab">{lbl}</button>'
                   for i, (k, _, lbl, _c) in enumerate(tabs))
    panels = "".join(
        f'<div class="rk-panel" id="rk-{k}"{" hidden" if i else ""} role="tabpanel"><table class="rk-table"><thead><tr>'
        f'<th>#</th><th>銘柄</th><th>株価</th><th>騰落率</th><th>{col}</th></tr></thead>'
        f'<tbody>{_rows(d.get(src, []), k)}</tbody></table></div>'
        for i, (k, src, _l, col) in enumerate(tabs))
    return f'''
  <!-- 🆕 日本株ランキング（タブ・2026-09-23）＝事実の市場データ。売買の推奨ではない -->
  <section class="rk-wrap">
    <div class="rk-head"><h2>🏆 日本株ランキング</h2><span class="rk-asof">{html.escape(str(d.get("asof", "")))} 終値・主要{d.get("universe", "")}銘柄</span></div>
    <div class="rk-tabs" role="tablist">{btns}</div>
    {panels}
    <div class="rk-foot"><a href="hot-assets.html">20位まで見る →</a><span>大きく動いた銘柄＝良い投資対象ではありません。値動きの大きさを並べた情報で、売買の推奨ではありません。</span></div>
  </section>
  <script>(function(){{var w=document.currentScript.previousElementSibling;w.querySelectorAll('.rk-tab').forEach(function(b){{b.addEventListener('click',function(){{w.querySelectorAll('.rk-tab').forEach(function(x){{x.classList.toggle('on',x===b)}});w.querySelectorAll('.rk-panel').forEach(function(p){{p.hidden=(p.id!=='rk-'+b.dataset.t)}})}})}})}})();</script>
'''


def build_sector_panel(path, min_n=5):
    """業種の強弱（値上がり/値下がり数＋強い3業種・弱い3業種）。業種集計の無い JSON なら空文字。"""
    d = _load_rankings(path)
    if not d or not d.get("sectors") or not d.get("breadth"):
        return ""
    ok = [s for s in d["sectors"] if s.get("n", 0) >= min_n]
    if not ok:
        return ""
    top = ok[:3]
    bot = [s for s in ok[-3:] if s not in top]
    mx = max(abs(s["avg"]) for s in top + bot) or 1

    def _row(s):
        v = s["avg"] * 100
        side = "pos" if v >= 0 else "neg"
        cls = "up" if v > 0 else "down" if v < 0 else ""
        return (f'<div class="cs-row"><span class="cs-cur">{html.escape(s["sector"])}'
                f'<small class="sc-n">{s["n"]}銘柄中{s["up"]}上昇</small></span>'
                f'<span class="cs-track"><span class="cs-bar {side}" style="width:{abs(s["avg"]) / mx * 50:.1f}%"></span></span>'
                f'<span class="cs-val {cls}">{v:+.2f}%</span></div>')

    b = d["breadth"]
    n = max(b.get("up", 0) + b.get("down", 0) + b.get("flat", 0), 1)
    return f'''
    <section class="cs-wrap sec-wrap">
      <div class="rk-head"><h2>🏭 業種の強弱</h2><span class="rk-asof">{html.escape(str(d.get("asof", "")))} 終値・主要{d.get("universe", "")}銘柄</span></div>
      <div class="cs-box">
        <div class="br-line"><span class="down">値下がり {b.get("down", 0)}</span><span class="br-bar"><span class="br-dn" style="width:{b.get("down", 0) / n * 100:.1f}%"></span><span class="br-up" style="width:{b.get("up", 0) / n * 100:.1f}%"></span></span><span class="up">値上がり {b.get("up", 0)}</span></div>
        <div class="sc-label">強かった業種</div>{"".join(_row(s) for s in top)}
        <div class="sc-label">弱かった業種</div>{"".join(_row(s) for s in bot)}
        <div class="cs-note">業種ごとの騰落率の単純平均です（東証の業種別指数とは異なります）。{min_n}銘柄未満の業種は、1社の値動きで順位が決まってしまうため除いています。</div>
      </div>
    </section>'''


def build_html(data, hist, now_jst, news=None, touraku=None):
    date_str = now_jst.strftime("%Y年%#m月%#d日") if os.name == "nt" else now_jst.strftime("%Y年%-m月%-d日")
    time_str = now_jst.strftime("%Y年%#m月%#d日 %H:%M JST") if os.name == "nt" else now_jst.strftime("%Y年%-m月%-d日 %H:%M JST")

    nk,  _, nk_chg  = data.get("nikkei", (None, None, None))
    sp,  _, sp_chg  = data.get("sp500",  (None, None, None))
    fx,  _, fx_chg  = data.get("usdjpy", (None, None, None))
    efx, _, efx_chg = data.get("eurjpy", (None, None, None))
    oil, _, oil_chg = data.get("oil",    (None, None, None))
    gld, _, gld_chg = data.get("gold",   (None, None, None))
    btc, _, btc_chg = data.get("btc",    (None, None, None))
    eth, _, eth_chg = data.get("eth",    (None, None, None))

    label, badge_color, emoji = sentiment([nk_chg, sp_chg, btc_chg, gld_chg])

    # ニュースHTML生成
    if news is None:
        news = {cat: [] for cat in ["top", "stocks", "fx", "commodity", "crypto"]}
    fc_ctx = load_fundamental_context_for_site()
    top_news_html     = build_news_html(news.get("top", []))
    # 2026-09-23: 資産別カードの「関連ニュース＋AIコメント」は廃止（オーナー判断「AI投資判断を見た方が効率がいい」）。
    #   ニュースは上の ⚡最新マーケットニュース で読める。下のログは AI の根拠ニュースの出所確認用に残す。

    # 🆕 2026-08-26: ブリーフィング（AI の根拠と同じ材料）の出所と件数をログに出す。
    #    直後の build_ai_analysis_section が出す「AI 根拠ニュースの出所」と見比べて、
    #    同じ材料かをログだけで確認できるようにする。
    print(f"  📰 カード表示ニュースの出所（ブリーフィング generated_at="
          f"{str((fc_ctx or {}).get('generated_at', 'なし'))[:10]}）:")
    for _cat, _raw_key in (("stocks", "stocks"), ("fx", "fx"),
                           ("commodity", "commodity"), ("crypto", "crypto")):
        _items = briefing_card_items(fc_ctx, _cat)
        if _items:
            print(f"    ✅ {_cat:9s}: {len(_items)}件 ← 検証済みブリーフィング")
            for _n in _items:
                print(f"         - {(_n.get('headline') or '')[:70]}")
        else:
            _raw = news.get(_raw_key, []) or []
            print(f"    ⚠️ {_cat:9s}: {len(_raw[:CARD_NEWS_LIMIT])}件 ← 生パイプライン(yf/NewsAPI/RSS)")
            for _a in _raw[:CARD_NEWS_LIMIT]:
                print(f"         - {(_a.get('title') or '')[:70]}")

    # 🆕 ブリーフィングのニュースは各マーケットカードに集約済み。専用セクション(trust_news)とTOP3は
    #    重複のため出さない。ブリーフィング不在時のみ従来の TOP3 をフォールバック表示。
    if fc_ctx:
        top3_block = ""
    else:
        top3_block = f'''  <!-- トップニュース（フォールバック）-->
  <div class="top-news">
    <div class="top-news-title">🔥 マーケットを動かすニュース TOP3 <span style="font-size:.7rem;color:#57606a;font-weight:500">（中央銀行・経済指標・地政学など影響度の高いキーワードでスコアリング）</span></div>
    {top_news_html}
  </div>'''

    # AI 投資判断セクション（Gemini）
    ai_analysis_html = build_ai_analysis_section(
        nikkei_val=nk,    sp500_val=sp,
        gold_val=gld,     btc_val=btc,
        # 🆕 2026-08-26: 表示ニュース（下のカード）と AI の根拠を同じ材料に揃える。
        #    fc_ctx（検証済みブリーフィング）が優先され、無いカテゴリだけ下の生ニュースへ。
        fc_ctx=fc_ctx,
        stocks_news=news.get("stocks", []),
        commodity_news=news.get("commodity", []),
        crypto_news=news.get("crypto", []),
    )

    # 🆕 2026-09-23 トップ刷新の部品（取れなければ空文字＝枠ごと消える）
    sparks = {key: fetch_spark_closes(sym) for key, _nm, sym, _d in BAND_ITEMS if data.get(key, (None,))[0] is not None}
    index_band = build_index_band(data, sparks, label, emoji, badge_color)
    top_rankings = build_top_rankings(JP_RANKINGS_PATH)
    _flow = build_currency_strength_panel(fetch_currency_strength(), now_jst) + build_sector_panel(JP_RANKINGS_PATH)
    money_flow = f'\n  <!-- 🆕 お金の流れ（通貨の強弱＋業種の強弱・2026-09-23） -->\n  <div class="flow-row">{_flow}\n  </div>\n' if _flow else ""

    # 🆕 今週の投資戦略への自動導線バナー（最新 guide-weekly を自動検出）
    weekly_strategy_banner = build_weekly_strategy_banner(now_jst)
    # 🆕 注目の経済指標バナー（発表3日前〜当日まで常時表示・更新履歴とは別枠）
    indicator_preview_banner = build_indicator_preview_banner(now_jst)
    # 🆕 今朝の3行ダイジェスト＋重要イベントカウントダウン（2026-06-11）
    morning_digest = build_morning_digest_banner(now_jst, data, label)
    # 🆕 🧪 このサイトがしていること（2026-09-26 オーナー判断＝研究を主軸に。数字と最新の研究日誌は毎回自動）
    research_band = build_research_band()
    # 🆕 ⚡最新ニュース・ライブフィード（2026-07-09・news-ticker.json を閲覧時にJSで取得＝常に最新）
    news_ticker_section = build_news_ticker_section()
    # 🆕 📰 更新履歴：手動エントリ＋週次自動エントリを「日付降順」に並べ、最新5件のみ表示。
    #    新記事を足すときは下のリストに {"date","line"} を1件追加するだけ（並べ替え・5件キープは自動）。
    #    週次戦略(guide-weekly)は build_weekly_history_item が自動検出するので手動追記しない。
    _history_items = [
        {"date": "2026-12-23", "line": '・<b>2026-12-23</b>: 🚚 解説「<a href="guide-company-7202-isuzu.html" style="color:#0969da"><b>いすゞ自動車（7202）を数字で見る</b></a>」公開'},
        {"date": "2026-12-23", "line": '・<b>2026-12-23</b>: 🤖 解説「<a href="guide-signal-lab-188.html" style="color:#0969da"><b>上向きの為替を月末に買う決まりは、機械に任せても通じる？ 過去964回で確かめた【研究日誌 #188】</b></a>」公開'},
        {"date": "2026-12-22", "line": '・<b>2026-12-22</b>: 📰 解説「<a href="guide-news-2026-12-22-chip-export-bill-nikkei.html" style="color:#0969da"><b>米議会が半導体輸出規制法案を可決、日経平均は4日ぶり反落（12/22）</b></a>」公開'},
        {"date": "2026-12-22", "line": '・<b>2026-12-22</b>: 💊 解説「<a href="guide-company-4506-sumitomo-pharma.html" style="color:#0969da"><b>住友ファーマ（4506）を数字で見る</b></a>」公開'},
        {"date": "2026-12-22", "line": '・<b>2026-12-22</b>: 🤖 解説「<a href="guide-signal-lab-187.html" style="color:#0969da"><b>株価指数とビットコインの月末買いは、5日持てば機械に任せても通じる？ 過去1243回で確かめた【研究日誌 #187】</b></a>」公開'},
        {"date": "2026-12-21", "line": '・<b>2026-12-21</b>: 📰 解説「<a href="guide-news-2026-12-21-nikkei-3day-61k.html" style="color:#0969da"><b>日経平均3日続伸・956円高、値がさ株の寄与と円安を整理（12月21日）</b></a>」公開'},
        {"date": "2026-12-21", "line": '・<b>2026-12-21</b>: 👟 解説「<a href="guide-company-7936-asics-2026-12.html" style="color:#0969da"><b>アシックス（7936）続報を数字で見る</b></a>」公開'},
        {"date": "2026-12-21", "line": '・<b>2026-12-21</b>: 🤖 解説「<a href="guide-signal-lab-186.html" style="color:#0969da"><b>株価指数とビットコインを月末に買って3日持つ決まりは通じる？【研究日誌 #186】</b></a>」公開'},
        {"date": "2026-12-20", "line": '・<b>2026-12-20</b>: 🏗️ 解説「<a href="guide-company-1893-penta-ocean.html" style="color:#0969da"><b>五洋建設（1893）を数字で見る</b></a>」公開'},
        {"date": "2026-12-20", "line": '・<b>2026-12-20</b>: 🤖 解説「<a href="guide-signal-lab-185.html" style="color:#0969da"><b>月末に50日線より下で買う決まりは機械に任せても通じる？【研究日誌 #185】</b></a>」公開'},
        {"date": "2026-12-19", "line": '・<b>2026-12-19</b>: 🤖 解説「<a href="guide-signal-lab-184.html" style="color:#0969da"><b>【研究日誌 #184】株価指数が月末に安値の近くで終わった次の日に買う決まりは、機械に任せられる？</b></a>」公開'},
        {"date": "2026-12-19", "line": '・<b>2026-12-19</b>: 🏨 解説「<a href="guide-company-9616-kyoritsu-maintenance.html" style="color:#0969da"><b>共立メンテナンス（9616）を数字で見る</b></a>」公開'},
        {"date": "2026-12-18", "line": '・<b>2026-12-18</b>: 📰 解説「<a href="guide-news-2026-12-18-boj-hike-1-5.html" style="color:#0969da"><b>日銀が1.5%へ利上げ——年3回は37年ぶり、反対2票と日経平均の反応（12月18日）</b></a>」公開'},
        {"date": "2026-12-18", "line": '・<b>2026-12-18</b>: 🍝 解説「<a href="guide-company-7581-saizeriya.html" style="color:#0969da"><b>サイゼリヤ（7581）を数字で見る</b></a>」公開'},
        {"date": "2026-12-18", "line": '・<b>2026-12-18</b>: 🧪 解説「<a href="guide-signal-lab-183.html" style="color:#0969da"><b>下げ相場の月末に金曜日をさけて買う方法は通じる？【研究日誌 #183】</b></a>」公開'},
        {"date": "2026-12-17", "line": '・<b>2026-12-17</b>: 📰 解説「<a href="guide-news-2026-12-17-sox-broadcom-nikkei-rebound.html" style="color:#0969da"><b>SOX+6%・Broadcom AI決算で日経が約3%大反発（12/17）</b></a>」公開'},
        {"date": "2026-12-17", "line": '・<b>2026-12-17</b>: 🛍️ 解説「<a href="guide-company-3092-zozo.html" style="color:#0969da"><b>ZOZO（3092）を数字で見る</b></a>」公開'},
        {"date": "2026-12-17", "line": '・<b>2026-12-17</b>: 🧪 解説「<a href="guide-signal-lab-182.html" style="color:#0969da"><b>上げ相場の安値引けを買う方法は通じる？【研究日誌 #182】</b></a>」公開'},
        {"date": "2026-12-16", "line": '・<b>2026-12-16</b>: 📰 解説「<a href="guide-news-2026-12-16-dow-erases-gains-fed-hike.html" style="color:#0969da"><b>FRBが2027年も利上げ継続——ダウが2026年の含み益を全消し</b></a>」公開'},
        {"date": "2026-12-16", "line": '・<b>2026-12-16</b>: 🥇 解説「<a href="guide-gold-morning-reopen.html" style="color:#0969da"><b>過去に勝っていた売買は、本当に使える？ 金の「朝7時の買い」を数え直した【研究日誌 特別編】</b></a>」公開'},
        {"date": "2026-12-16", "line": '・<b>2026-12-16</b>: 🔧 解説「<a href="guide-company-6407-ckd.html" style="color:#0969da"><b>CKD（6407）を数字で見る</b></a>」公開'},
        {"date": "2026-12-16", "line": '・<b>2026-12-16</b>: 🧪 解説「<a href="guide-signal-lab-181.html" style="color:#0969da"><b>下げ相場の月末に安値近くで終わった株価指数を買う方法は？【研究日誌 #181】</b></a>」公開'},
        {"date": "2026-12-15", "line": '・<b>2026-12-15</b>: 🔭 解説「<a href="guide-nikkei-watch.html" style="color:#0969da"><b>日経225を機械で売買する4つの方法は、実際の値段でどうなった？【観察日誌】</b></a>」公開'},
        {"date": "2026-12-15", "line": '・<b>2026-12-15</b>: 📰 解説「<a href="guide-news-2026-12-15-nvidia-china-chip-halt.html" style="color:#0969da"><b>Nvidiaが規制適合チップの対中出荷を停止</b></a>」公開'},
        {"date": "2026-12-15", "line": '・<b>2026-12-15</b>: 🔩 解説「<a href="guide-company-5726-osaka-titanium.html" style="color:#0969da"><b>大阪チタニウムテクノロジーズ（5726）を数字で見る</b></a>」公開'},
        {"date": "2026-12-15", "line": '・<b>2026-12-15</b>: 🧪 解説「<a href="guide-signal-lab-180.html" style="color:#0969da"><b>安値近くで終わった荒れた日の次の日に買う方法は通じる？【研究日誌 #180】</b></a>」公開'},
        {"date": "2026-12-14", "line": '・<b>2026-12-14</b>: 📰 解説「<a href="guide-news-2026-12-14-tankan-mfg-di.html" style="color:#0969da"><b>日銀短観12月：大企業製造業DI +27、35年半ぶり高水準（12/14）</b></a>」公開'},
        {"date": "2026-12-14", "line": '・<b>2026-12-14</b>: 🧬 解説「<a href="guide-company-4063-shinetsu.html" style="color:#0969da"><b>信越化学工業（4063）を数字で見る</b></a>」公開'},
        {"date": "2026-12-14", "line": '・<b>2026-12-14</b>: 🕯️ 解説「<a href="guide-candlestick-pattern-backtest.html" style="color:#0969da"><b>ろうそく足の形で売買して勝てる？ 8,728通りを確かめた結果【研究日誌 特別編】</b></a>」公開'},
        {"date": "2026-12-14", "line": '・<b>2026-12-14</b>: 🧪 解説「<a href="guide-signal-lab-179.html" style="color:#0969da"><b>安値近くで終わって荒れた日の次の日に買う方法は通じる？ 研究日誌 #179</b></a>」公開'},
        {"date": "2026-12-13", "line": '・<b>2026-12-13</b>: 📰 解説「<a href="guide-news-2026-12-13-triple-cb-hike-yen.html" style="color:#0969da"><b>日銀・ECB・BOEが同週に利上げ — なぜ円は161円台のままなのか</b></a>」公開'},
        {"date": "2026-12-13", "line": '・<b>2026-12-13</b>: ⚙️ 解説「<a href="guide-company-6016-japan-engine.html" style="color:#0969da"><b>ジャパンエンジンコーポレーション（6016）を数字で見る</b></a>」公開'},
        {"date": "2026-12-13", "line": '・<b>2026-12-13</b>: 🧪 解説「<a href="guide-signal-lab-178.html" style="color:#0969da"><b>月末に株価指数とビットコインを買う方法は通じる？【研究日誌 #178】</b></a>」公開'},
        {"date": "2026-12-12", "line": '・<b>2026-12-12</b>: 📰 解説「<a href="guide-news-2026-12-12-weekly-events-g20-oracle-boj.html" style="color:#0969da"><b>来週の3大イベント解説：G20・Oracle決算・日銀会合（12/14-18）</b></a>」公開'},
        {"date": "2026-12-12", "line": '・<b>2026-12-12</b>: 🧪 解説「<a href="guide-company-4186-tok.html" style="color:#0969da"><b>東京応化工業（4186）を数字で見る</b></a>」公開'},
        {"date": "2026-12-12", "line": '・<b>2026-12-12</b>: 🧪 解説「<a href="guide-signal-lab-177.html" style="color:#0969da"><b>月の25日以降で金曜日でない日に買う方法は通じる？【研究日誌 #177】</b></a>」公開'},
        {"date": "2026-12-11", "line": '・<b>2026-12-11</b>: 📰 解説「<a href="guide-news-2026-12-11-nikkei-fall-fed-boj.html" style="color:#0969da"><b>日経平均2249円安・AI株が全面安（12月11日）</b></a>」公開'},
        {"date": "2026-12-11", "line": '・<b>2026-12-11</b>: 🧾 解説「<a href="guide-company-4684-obic-2026-12.html" style="color:#0969da"><b>オービック（4684）を数字で見る【続報】</b></a>」公開'},
        {"date": "2026-12-11", "line": '・<b>2026-12-11</b>: 🧪 解説「<a href="guide-signal-lab-176.html" style="color:#0969da"><b>月の25日以降に18銘柄を買う方法は通じる？【研究日誌 #176】</b></a>」公開'},
        {"date": "2026-12-10", "line": '・<b>2026-12-10</b>: 📰 解説「<a href="guide-news-2026-12-10-us-cpi-november.html" style="color:#0969da"><b>米11月CPIは総合−0.1%・コア+0.2%でほぼ予想どおり（12月10日）</b></a>」公開'},
        {"date": "2026-12-10", "line": '・<b>2026-12-10</b>: 🔥 解説「<a href="guide-company-9531-tokyo-gas.html" style="color:#0969da"><b>東京瓦斯（9531）を数字で見る</b></a>」公開'},
        {"date": "2026-12-10", "line": '・<b>2026-12-10</b>: 📰 解説「<a href="guide-news-2026-12-10-fed-hike-2027-outlook.html" style="color:#0969da"><b>FRB、今年2回目の利上げで4.00〜4.25%へ ── 2027年もあと2回の見通し（12月10日）</b></a>」公開'},
        {"date": "2026-12-10", "line": '・<b>2026-12-10</b>: 🧪 解説「<a href="guide-signal-lab-175.html" style="color:#0969da"><b>月曜安値引け×250日前より高い買いは通じる？【研究日誌 #175】</b></a>」公開'},
        {"date": "2026-12-09", "line": '・<b>2026-12-09</b>: 📰 解説「<a href="guide-news-2026-12-09-nikkei-fall-semis-fomc.html" style="color:#0969da"><b>日経平均657円安・6万円割れ ── 米半導体株安とFOMC前の二重圧力（12月9日）</b></a>」公開'},
        {"date": "2026-12-09", "line": '・<b>2026-12-09</b>: 🔌 解説「<a href="guide-company-6526-socionext.html" style="color:#0969da"><b>ソシオネクスト（6526）を数字で見る</b></a>」公開'},
        {"date": "2026-12-09", "line": '・<b>2026-12-09</b>: 🧪 解説「<a href="guide-signal-lab-174.html" style="color:#0969da"><b>株価指数・120日前より高く、RSI(5日)30割れで買う方法は？【研究日誌 #174】</b></a>」公開'},
        {"date": "2026-12-08", "line": '・<b>2026-12-08</b>: 📰 解説「<a href="guide-news-2026-12-08-tesla-spacex-merger-fallout.html" style="color:#0969da"><b>テスラ株10%超急落──スペースX合併破談の背景（12/7）</b></a>」公開'},
        {"date": "2026-12-08", "line": '・<b>2026-12-08</b>: 🏦 解説「<a href="guide-company-5844-kyoto-fg.html" style="color:#0969da"><b>京都フィナンシャルグループ（5844）を数字で見る</b></a>」公開'},
        {"date": "2026-12-08", "line": '・<b>2026-12-08</b>: 🧪 解説「<a href="guide-signal-lab-173.html" style="color:#0969da"><b>月曜に安値近くで終わった株価指数を200日平均より上で買う方法は通じる？【研究日誌 #173】</b></a>」公開'},
        {"date": "2026-12-07", "line": '・<b>2026-12-07</b>: 📰 解説「<a href="guide-news-2026-12-07-kioxia-buyback-nikkei-reversal.html" style="color:#0969da"><b>キオクシア2.2兆円自社株買いと日経の急転換（12/7）</b></a>」公開'},
        {"date": "2026-12-07", "line": '・<b>2026-12-07</b>: 🔐 解説「<a href="guide-crypto-quantum-ai.html" style="color:#0969da"><b>AIは暗号資産の暗号を何年で解読する？ 量子コンピュータとシンギュラリティまで考えて整理</b></a>」公開'},
        {"date": "2026-12-07", "line": '・<b>2026-12-07</b>: 🩺 解説「<a href="guide-company-7747-asahi-intecc.html" style="color:#0969da"><b>朝日インテック（7747）を数字で見る</b></a>」公開'},
        {"date": "2026-12-07", "line": '・<b>2026-12-07</b>: 🧪 解説「<a href="guide-signal-lab-172.html" style="color:#0969da"><b>月曜に安値近くで終わった株価指数を、50日平均より下のときだけ買う方法は通じる？【研究日誌 #172】</b></a>」公開'},
        {"date": "2026-12-06", "line": '・<b>2026-12-06</b>: 📰 解説「<a href="guide-news-2026-12-06-superweek-5cb-fomc-cpi.html" style="color:#0969da"><b>5大中銀スーパーウィーク：FOMC・RBNZ・カナダ中銀・SNB・RBA＋CPI＋政府閉鎖リスク（12月6日）</b></a>」公開'},
        {"date": "2026-12-06", "line": '・<b>2026-12-06</b>: 🧬 解説「<a href="guide-company-4503-astellas.html" style="color:#0969da"><b>アステラス製薬（4503）を数字で見る</b></a>」公開'},
        {"date": "2026-12-06", "line": '・<b>2026-12-06</b>: 🧪 解説「<a href="guide-signal-lab-171.html" style="color:#0969da"><b>上がり調子の月曜の安値買いは通じる？【研究日誌 #171】</b></a>」公開'},
        {"date": "2026-12-05", "line": '・<b>2026-12-05</b>: 📰 解説「<a href="guide-news-2026-12-05-us-nfp-november.html" style="color:#0969da"><b>11月米雇用統計、6,000人減 ── 予想を9万人超下回る大幅ミス（12月5日）</b></a>」公開'},
        {"date": "2026-12-05", "line": '・<b>2026-12-05</b>: 🔩 解説「<a href="guide-company-6315-towa.html" style="color:#0969da"><b>TOWA（6315）を数字で見る</b></a>」公開'},
        {"date": "2026-12-05", "line": '・<b>2026-12-05</b>: 🧪 解説「<a href="guide-signal-lab-170.html" style="color:#0969da"><b>月曜に安値近くで終わった株価指数を買う方法に「金曜日でない」を足しても通じる？【研究日誌 #170】</b></a>」公開'},
        {"date": "2026-12-04", "line": '・<b>2026-12-04</b>: 📰 解説「<a href="guide-news-2026-12-04-nikkei-openai-revenue-miss.html" style="color:#0969da"><b>日経平均1,665円安・6万円割れ──OpenAI売上予想未達でAI懸念再燃（12/4）</b></a>」公開'},
        {"date": "2026-12-04", "line": '・<b>2026-12-04</b>: 💊 解説「<a href="guide-company-4536-santen.html" style="color:#0969da"><b>参天製薬（4536）を数字で見る</b></a>」公開'},
        {"date": "2026-12-04", "line": '・<b>2026-12-04</b>: 🧪 解説「<a href="guide-signal-lab-169.html" style="color:#0969da"><b>上げ調子の株価指数が急に売られ過ぎたら3日買う方法は？【研究日誌 #169】</b></a>」公開'},
        {"date": "2026-12-03", "line": '・<b>2026-12-03</b>: 📰 解説「<a href="guide-news-2026-12-03-usdjpy-jp-us-ministers.html" style="color:#0969da"><b>ドル円160円台──今夜の日米財務相会談の焦点と協調介入経緯</b></a>」公開'},
        {"date": "2026-12-03", "line": '・<b>2026-12-03</b>: 🚪 解説「<a href="guide-company-5929-sanwa.html" style="color:#0969da"><b>三和ホールディングス（5929）を数字で見る</b></a>」公開'},
        {"date": "2026-12-03", "line": '・<b>2026-12-03</b>: 🧪 解説「<a href="guide-signal-lab-168.html" style="color:#0969da"><b>月曜安値引けの株価指数とビットコインを5日持つ方法【#168】</b></a>」公開'},
        {"date": "2026-12-02", "line": '・<b>2026-12-02</b>: 📰 解説「<a href="guide-news-2026-12-02-nikkei-surge-boj-cap.html" style="color:#0969da"><b>📰 日経平均 一時1,100円超急騰→終値+277円に急縮小（12/2）</b></a>」公開'},
        {"date": "2026-12-02", "line": '・<b>2026-12-02</b>: 💧 解説「<a href="guide-company-6254-nms.html" style="color:#0969da"><b>野村マイクロ・サイエンス（6254）を数字で見る</b></a>」公開'},
        {"date": "2026-12-02", "line": '・<b>2026-12-02</b>: 🧪 解説「<a href="guide-signal-lab-167.html" style="color:#0969da"><b>月曜に安値近くで終わった株価指数を5日持つ形で買う方法は通じる？【研究日誌 #167】</b></a>」公開'},
        {"date": "2026-12-01", "line": '・<b>2026-12-01</b>: 📰 解説「<a href="guide-news-2026-12-01-fomc-boj-dual-cb-usdjpy.html" style="color:#0969da"><b>ドル円159.98円・FRB+BOJ2大決定まで10日差（12/1）</b></a>」公開'},
        {"date": "2026-12-01", "line": '・<b>2026-12-01</b>: 🔧 解説「<a href="guide-company-6590-shibaura.html" style="color:#0969da"><b>芝浦メカトロニクス（6590）を数字で見る</b></a>」公開'},
        {"date": "2026-12-01", "line": '・<b>2026-12-01</b>: 🧪 解説「<a href="guide-signal-lab-166.html" style="color:#0969da"><b>100日線に変えた『上げ相場の急な売られ過ぎ買い』は通じる？【研究日誌 #166】</b></a>」公開'},
        {"date": "2026-11-30", "line": '・<b>2026-11-30</b>: 📰 解説「<a href="guide-news-2026-11-30-nikkei-60000-boj-december.html" style="color:#0969da"><b>日経平均6万円台回復、植田日銀が12月利上げ示唆（11/30）</b></a>」公開'},
        {"date": "2026-11-30", "line": '・<b>2026-11-30</b>: ⚙️ 解説「<a href="guide-company-6507-sinfonia.html" style="color:#0969da"><b>シンフォニアテクノロジー</b></a>」公開'},
        {"date": "2026-11-30", "line": '・<b>2026-11-30</b>: 🧪 解説「<a href="guide-signal-lab-165.html" style="color:#0969da"><b>18銘柄で急な売られ過ぎの次の日に買う方法【研究日誌 #165】</b></a>」公開'},
        {"date": "2026-11-29", "line": '・<b>2026-11-29</b>: 📰 解説「<a href="guide-news-2026-11-29-opec-2027-quotas.html" style="color:#0969da"><b>OPEC+ 2027年産油量クォータを決議へ──イラク・ロシアの対立と日本への影響</b></a>」公開'},
        {"date": "2026-11-29", "line": '・<b>2026-11-29</b>: 🔧 解説「<a href="guide-company-4980-dexerials.html" style="color:#0969da"><b>デクセリアルズ</b></a>」公開'},
        {"date": "2026-11-29", "line": '・<b>2026-11-29</b>: 🧪 解説「<a href="guide-signal-lab-164.html" style="color:#0969da"><b>20日線より大きく下で買う方法は通じる？【研究日誌 #164】</b></a>」公開'},
        {"date": "2026-11-28", "line": '・<b>2026-11-28</b>: 📰 解説「<a href="guide-news-2026-11-28-fed-december-hike-pce.html" style="color:#0969da"><b>FRB12月利上げ確率94〜97%──コアPCE3.3%加速の背景を整理</b></a>」公開'},
        {"date": "2026-11-28", "line": '・<b>2026-11-28</b>: 👗 解説「<a href="guide-company-8227-shimamura.html" style="color:#0969da"><b>しまむら</b></a>」公開'},
        {"date": "2026-11-28", "line": '・<b>2026-11-28</b>: 🧪 解説「<a href="guide-signal-lab-163.html" style="color:#0969da"><b>株価指数が急に売られた次の日だけ買う方法は通じる？【研究日誌 #163】</b></a>」公開'},
        {"date": "2026-11-27", "line": '・<b>2026-11-27</b>: 📰 解説「<a href="guide-news-2026-11-27-nikkei-weekly-rebound-ai-semis.html" style="color:#0969da"><b>日経平均1,211円高で週間2,274円高達成──AI半導体の3日続伸</b></a>」公開'},
        {"date": "2026-11-27", "line": '・<b>2026-11-27</b>: 🛡️ 解説「<a href="guide-company-4704-trendmicro.html" style="color:#0969da"><b>トレンドマイクロ</b></a>」公開'},
        {"date": "2026-11-27", "line": '・<b>2026-11-27</b>: 🧪 解説「<a href="guide-signal-lab-162.html" style="color:#0969da"><b>上げ相場の急落買いは通じる？#162</b></a>」公開'},
        {"date": "2026-11-26", "line": '・<b>2026-11-26</b>: 📰 解説「<a href="guide-news-2026-11-26-nikkei-rebound-kioxia-nvidia.html" style="color:#0969da"><b>日経平均487円高で反発──キオクシア×NVIDIA「1.1PB」PoC発表がAI半導体に買い戻し</b></a>」公開'},
        {"date": "2026-11-26", "line": '・<b>2026-11-26</b>: 📦 解説「<a href="guide-company-6383-daifuku.html" style="color:#0969da"><b>ダイフク</b></a>」公開'},
        {"date": "2026-11-26", "line": '・<b>2026-11-26</b>: 🧪 解説「<a href="guide-signal-lab-161.html" style="color:#0969da"><b>月曜に安値近くで終わった株価指数の買い方法は通じる？【研究日誌 #161】</b></a>」公開'},
        {"date": "2026-11-25", "line": '・<b>2026-11-25</b>: 📰 解説「<a href="guide-news-2026-11-25-nikkei-drop-sox-plunge-ai-capex.html" style="color:#0969da"><b>日経平均1,633円急落──SOX急落とAI支出不安が連鎖売りを呼ぶ（11/25）</b></a>」公開'},
        {"date": "2026-11-25", "line": '・<b>2026-11-25</b>: 🔬 解説「<a href="guide-company-6856-horiba.html" style="color:#0969da"><b>堀場製作所</b></a>」公開'},
        {"date": "2026-11-25", "line": '・<b>2026-11-25</b>: 🧪 解説「<a href="guide-signal-lab-160.html" style="color:#0969da"><b>月末近くの下げ相場で株価指数を買う方法は通じる？【研究日誌 #160】</b></a>」公開'},
        {"date": "2026-11-24", "line": '・<b>2026-11-24</b>: 📰 解説「<a href="guide-news-2026-11-24-nikkei-rally-nvidia-ceo-return.html" style="color:#0969da"><b>日経平均2207円高・NVIDIA CEO復帰と市場反発（11/24）</b></a>」公開'},
        {"date": "2026-11-24", "line": '・<b>2026-11-24</b>: 🧊 解説「<a href="guide-company-6465-hoshizaki.html" style="color:#0969da"><b>ホシザキ</b></a>」公開'},
        {"date": "2026-11-24", "line": '・<b>2026-11-24</b>: 🧪 解説「<a href="guide-signal-lab-159.html" style="color:#0969da"><b>株価指数が急に売られたら買う方法は通じる？【研究日誌 #159】</b></a>」公開'},
        {"date": "2026-11-23", "line": '・<b>2026-11-23</b>: 🔩 解説「<a href="guide-company-9962-misumi.html" style="color:#0969da"><b>ミスミグループ本社</b></a>」公開'},
        {"date": "2026-11-23", "line": '・<b>2026-11-23</b>: 🧪 解説「<a href="guide-signal-lab-158.html" style="color:#0969da"><b>株価指数が長い下げの途中、月末に近い日に買う方法は通じる？【研究日誌 #158】</b></a>」公開'},
        {"date": "2026-11-22", "line": '・<b>2026-11-22</b>: 📰 解説「<a href="guide-news-2026-11-22-usdjpy-160-boj-december.html" style="color:#0969da"><b>ドル円159円台・160円の壁と日銀12月利上げ観測</b></a>」公開'},
        {"date": "2026-11-22", "line": '・<b>2026-11-22</b>: 🍽️ 解説「<a href="guide-company-3197-skylark.html" style="color:#0969da"><b>すかいらーくホールディングス</b></a>」公開'},
        {"date": "2026-11-22", "line": '・<b>2026-11-22</b>: 🧪 解説「<a href="guide-signal-lab-157.html" style="color:#0969da"><b>株価指数のRSI（5日）が30を下回ったら買う？【研究日誌 #157】</b></a>」公開'},
        {"date": "2026-11-21", "line": '・<b>2026-11-21</b>: 📰 解説「<a href="guide-news-2026-11-21-us-sp500-correction-ai-selloff.html" style="color:#0969da"><b>米S&P500修正局面入り・ナスダック2026年マイナス転落</b></a>」公開'},
        {"date": "2026-11-21", "line": '・<b>2026-11-21</b>: 💼 解説「<a href="guide-company-6532-baycurrent.html" style="color:#0969da"><b>ベイカレント</b></a>」公開'},
        {"date": "2026-11-21", "line": '・<b>2026-11-21</b>: 🧪 解説「<a href="guide-signal-lab-156.html" style="color:#0969da"><b>上げ相場の株価指数が安値近くで引けて急に売られたら買う方法は通じる？【研究日誌 #156】</b></a>」公開'},
        {"date": "2026-11-20", "line": '・<b>2026-11-20</b>: 📰 解説「<a href="guide-news-2026-11-20-nikkei-3000-ai-selloff.html" style="color:#0969da"><b>日経-3,007円・AIセルオフ全面安（11/20）</b></a>」公開'},
        {"date": "2026-11-20", "line": '・<b>2026-11-20</b>: 🍶 解説「<a href="guide-company-2801-kikkoman.html" style="color:#0969da"><b>キッコーマン</b></a>」公開'},
        {"date": "2026-11-20", "line": '・<b>2026-11-20</b>: 🧪 解説「<a href="guide-signal-lab-155.html" style="color:#0969da"><b>移動平均を100日にしても、上げ相場の2日だけの急な下げ買いは通じる？【研究日誌 #155】</b></a>」公開'},
        {"date": "2026-11-19", "line": '・<b>2026-11-19</b>: 📰 解説「<a href="guide-news-2026-11-19-anthropic-ant-ipo.html" style="color:#0969da"><b>Anthropic ANT IPO確定：3・調達1.3B史上最大、Nasdaqデビュー</b></a>」公開'},
        {"date": "2026-11-19", "line": '・<b>2026-11-19</b>: 🎮 解説「<a href="guide-company-2432-dena.html" style="color:#0969da"><b>ディー・エヌ・エー</b></a>」公開'},
        {"date": "2026-11-19", "line": '・<b>2026-11-19</b>: 🧪 解説「<a href="guide-signal-lab-154.html" style="color:#0969da"><b>半年前より高い株価指数の急な下げ買いは通じる？【#154】</b></a>」公開'},
        {"date": "2026-11-18", "line": '・<b>2026-11-18</b>: 📰 解説「<a href="guide-news-2026-11-18-nvidia-q3-fy2027-results.html" style="color:#0969da"><b>エヌビディアQ3 FY2027決算：売上高+103%でも日経+163円と「高揚感乏しく」</b></a>」公開'},
        {"date": "2026-11-18", "line": '・<b>2026-11-18</b>: 🚗 解説「<a href="guide-company-7270-subaru.html" style="color:#0969da"><b>SUBARU</b></a>」公開'},
        {"date": "2026-11-18", "line": '・<b>2026-11-18</b>: 🧪 解説「<a href="guide-signal-lab-153.html" style="color:#0969da"><b>株価指数が上げ相場で2日だけ急に下げたら買う方法は通じる？【研究日誌 #153】</b></a>」公開'},
        {"date": "2026-11-17", "line": '・<b>2026-11-17</b>: 📰 解説「<a href="guide-news-2026-11-17-nvidia-earnings-nikkei.html" style="color:#0969da"><b>📰 日経2日続落・58,860円 ─ エヌビディア今夜Q3決算前にリスクオフ</b></a>」公開'},
        {"date": "2026-11-17", "line": '・<b>2026-11-17</b>: 🚗 解説「<a href="guide-company-7269-suzuki.html" style="color:#0969da"><b>スズキ</b></a>」公開'},
        {"date": "2026-11-17", "line": '・<b>2026-11-17</b>: 🧪 解説「<a href="guide-signal-lab-152.html" style="color:#0969da"><b>売られすぎからの反発の買いは勝ちやすい？【#152】</b></a>」公開'},
        {"date": "2026-11-16", "line": '・<b>2026-11-16</b>: 📰 解説「<a href="guide-news-2026-11-16-japan-gdp.html" style="color:#0969da"><b>日本GDP 7-9月期 年率0.1%減・4四半期ぶりマイナス</b></a>」公開'},
        {"date": "2026-11-16", "line": '・<b>2026-11-16</b>: 🔬 解説「<a href="guide-company-9697-capcom.html" style="color:#0969da"><b>カプコン</b></a>」公開'},
        {"date": "2026-11-16", "line": '・<b>2026-11-16</b>: 🧪 解説「<a href="guide-signal-lab-151.html" style="color:#0969da"><b>デッドクロスの売りは勝ちやすい？【研究日誌 #151】</b></a>」公開'},
        {"date": "2026-11-15", "line": '・<b>2026-11-15</b>: 📰 解説「<a href="guide-news-2026-11-15-nikkei-weekly-recovery.html" style="color:#0969da"><b>日経平均5ヶ月ぶり最大週間上昇（+6.46%）──半導体・AI株主導の反発3要因</b></a>」公開'},
        {"date": "2026-11-15", "line": '・<b>2026-11-15</b>: 🔬 解説「<a href="guide-company-8136-sanrio.html" style="color:#0969da"><b>サンリオ</b></a>」公開'},
        {"date": "2026-11-15", "line": '・<b>2026-11-15</b>: 🧪 解説「<a href="guide-signal-lab-150.html" style="color:#0969da"><b>MACDゴールデンクロスの買い、出口の組み合わせで変わる？【研究日誌 #150】</b></a>」公開'},
        {"date": "2026-11-14", "line": '・<b>2026-11-14</b>: 📰 解説「<a href="guide-news-2026-11-14-fed-hike.html" style="color:#0969da"><b>米10月CPI・PPIで12月利上げ観測強まる──米10年債利回り5.1%台・ドル円159円・金4%安</b></a>」公開'},
        {"date": "2026-11-14", "line": '・<b>2026-11-14</b>: 🔬 解説「<a href="guide-company-2802-ajinomoto.html" style="color:#0969da"><b>味の素</b></a>」公開'},
        {"date": "2026-11-14", "line": '・<b>2026-11-14</b>: 🧪 解説「<a href="guide-signal-lab-149.html" style="color:#0969da"><b>株価指数の「売り」シグナルは勝ちやすい？ 前向き287回で確かめた【研究日誌 #149】</b></a>」公開'},
        {"date": "2026-11-13", "line": '・<b>2026-11-13</b>: 📰 解説「<a href="guide-news-2026-11-13-anthropic-ipo.html" style="color:#0969da"><b>【11/13】Anthropic来週NASDAQ上場──価格帯$70-78設定・評価額1.4兆ドル・3論点</b></a>」公開'},
        {"date": "2026-11-13", "line": '・<b>2026-11-13</b>: 🔬 解説「<a href="guide-company-6702-fujitsu.html" style="color:#0969da"><b>富士通</b></a>」公開'},
        {"date": "2026-11-13", "line": '・<b>2026-11-13</b>: 🧪 解説「<a href="guide-signal-lab-148.html" style="color:#0969da"><b>移動平均線の下のMACDゴールデンクロスは勝ちやすい？【#148】</b></a>」公開'},
        {"date": "2026-11-12", "line": '・<b>2026-11-12</b>: 📰 解説「<a href="guide-news-2026-11-12-nvidia-ceo-nikkei-drop.html" style="color:#0969da"><b>エヌビディアCEO去就不透明→日経4日ぶり反落</b></a>」公開'},
        {"date": "2026-11-12", "line": '・<b>2026-11-12</b>: 🔬 解説「<a href="guide-company-7011-mhi.html" style="color:#0969da"><b>三菱重工業</b></a>」公開'},
        {"date": "2026-11-12", "line": '・<b>2026-11-12</b>: 🧪 解説「<a href="guide-signal-lab-147.html" style="color:#0969da"><b>強く買われたあとの上昇相場で、買いシグナルは勝ちやすい？【研究日誌 #147】</b></a>」公開'},
        {"date": "2026-11-11", "line": '・<b>2026-11-11</b>: 📰 解説「<a href="guide-news-2026-11-11-softbank-loss.html" style="color:#0969da"><b>ソフトバンクG（9984）Q2純損失1.1兆円の背景と3論点</b></a>」公開'},
        {"date": "2026-11-11", "line": '・<b>2026-11-11</b>: 🔬 解説「<a href="guide-company-6981-murata.html" style="color:#0969da"><b>村田製作所</b></a>」公開'},
        {"date": "2026-11-11", "line": '・<b>2026-11-11</b>: 🧪 解説「<a href="guide-signal-lab-146.html" style="color:#0969da"><b>上がっている途中の下げを買うシグナルは勝ちやすい？【研究日誌 #146】</b></a>」公開'},
        {"date": "2026-11-10", "line": '・<b>2026-11-10</b>: 📰 解説「<a href="guide-news-2026-11-10-nikkei-rebound.html" style="color:#0969da"><b>日経平均+1,684円・6万円台回復──3要因と3論点</b></a>」公開'},
        {"date": "2026-11-10", "line": '・<b>2026-11-10</b>: 🔬 解説「<a href="guide-company-8058-mitsubishi-corp.html" style="color:#0969da"><b>三菱商事</b></a>」公開'},
        {"date": "2026-11-10", "line": '・<b>2026-11-10</b>: 🧪 解説「<a href="guide-signal-lab-145.html" style="color:#0969da"><b>売られすぎ反発の買い（4時間足）は前向き58回でも勝ちやすい？【研究日誌 #145】</b></a>」公開'},
        {"date": "2026-11-09", "line": '・<b>2026-11-09</b>: 🔬 解説「<a href="guide-company-5334-ngk-spark-plug.html" style="color:#0969da"><b>日本特殊陶業</b></a>」公開'},
        {"date": "2026-11-09", "line": '・<b>2026-11-09</b>: 🧪 解説「<a href="guide-signal-lab-144.html" style="color:#0969da"><b>安値を割り込んだときの売りは勝ちにくい？【研究日誌 #144】</b></a>」公開'},
        {"date": "2026-11-08", "line": '・<b>2026-11-08</b>: 📰 解説「<a href="guide-news-2026-11-08-us-ai-datacenter-bill-nikkei.html" style="color:#0969da"><b>米AIデータセンター禁止法案の中身と週明け市場の3論点</b></a>」公開'},
        {"date": "2026-11-08", "line": '・<b>2026-11-08</b>: 🔬 解説「<a href="guide-company-7936-asics.html" style="color:#0969da"><b>アシックス</b></a>」公開'},
        {"date": "2026-11-08", "line": '・<b>2026-11-08</b>: 🧪 解説「<a href="guide-signal-lab-143.html" style="color:#0969da"><b>MACDデッドクロスの売り・出口の組み合わせ【研究日誌 #143】</b></a>」公開'},
        {"date": "2026-11-07", "line": '・<b>2026-11-07</b>: 📰 解説「<a href="guide-news-2026-11-07.html" style="color:#0969da"><b>米10月雇用統計+16.5万人、市場予想2.5倍超──12月利上げ確率78%へ</b></a>」公開'},
        {"date": "2026-11-07", "line": '・<b>2026-11-07</b>: 🔬 解説「<a href="guide-company-6861-keyence.html" style="color:#0969da"><b>キーエンス</b></a>」公開'},
        {"date": "2026-11-07", "line": '・<b>2026-11-07</b>: 🧪 解説「<a href="guide-signal-lab-142.html" style="color:#0969da"><b>トレンドが強いときの順張りは勝ちにくい？【研究日誌 #142】</b></a>」公開'},
        {"date": "2026-11-06", "line": '・<b>2026-11-06</b>: 📰 解説「<a href="guide-news-2026-11-06.html" style="color:#0969da"><b>【11/6】日経225が60,000円割れ・5.96%急落・テクニカルベアマーケット入り</b></a>」公開'},
        {"date": "2026-11-06", "line": '・<b>2026-11-06</b>: 🏦 解説「<a href="guide-broker-compare.html" style="color:#0969da"><b>自分に合う証券会社を条件で絞り込む</b></a>」公開'},
        {"date": "2026-11-06", "line": '・<b>2026-11-06</b>: 🔬 解説「<a href="guide-company-7832-bandai-namco.html" style="color:#0969da"><b>バンダイナムコHD</b></a>」公開'},
        {"date": "2026-11-06", "line": '・<b>2026-11-06</b>: 🧪 解説「<a href="guide-signal-lab-141.html" style="color:#0969da"><b>順張りで利確の手前に壁があると勝ちにくい？【研究日誌 #141】</b></a>」公開'},
        {"date": "2026-11-05", "line": '・<b>2026-11-05</b>: 🏷️ <a href="about.html" style="color:#0969da"><b>サイト名を「時短投資ラボ」に変更しました</b></a>（旧名 MarketWatch AI。アドレスはそのままです）'},
        {"date": "2026-11-05", "line": '・<b>2026-11-05</b>: 📰 解説「<a href="guide-news-2026-11-05.html" style="color:#0969da"><b>【11/5】日経4日続落61,077円・TOPIX逆行高──アドバンテスト-15%・トヨタ+16%、「2銘柄で日経を1000円押し下げ」の構造を中立整理</b></a>」公開'},
        {"date": "2026-11-05", "line": '・<b>2026-11-05</b>: 🔬 解説「<a href="guide-company-6501-hitachi.html" style="color:#0969da"><b>日立製作所</b></a>」公開'},
        {"date": "2026-11-05", "line": '・<b>2026-11-05</b>: 🧪 解説「<a href="guide-signal-lab-140.html" style="color:#0969da"><b>下降トレンド中の逆張り買いは勝ちやすい？【研究日誌 #140】</b></a>」公開'},
        {"date": "2026-11-04", "line": '・<b>2026-11-04</b>: 📰 解説「<a href="guide-news-2026-11-04.html" style="color:#0969da"><b>【11/4】米中間選挙で民主党が上下院制覇──AI規制懸念で日経平均893円安</b></a>」公開'},
        {"date": "2026-11-04", "line": '・<b>2026-11-04</b>: 🔬 解説「<a href="guide-company-8766-tokio-marine.html" style="color:#0969da"><b>東京海上ホールディングス</b></a>」公開'},
        {"date": "2026-11-04", "line": '・<b>2026-11-04</b>: 🧪 解説「<a href="guide-signal-lab-139.html" style="color:#0969da"><b>移動平均線の上での買いは勝ちやすい？ 前向き887回【研究日誌 #139】</b></a>」公開'},
        {"date": "2026-11-03", "line": '・<b>2026-11-03</b>: 📰 解説「<a href="guide-news-2026-11-03.html" style="color:#0969da"><b>【11/3】Apple Q4決算：売上高+12%も株価-3%──新CEO初の決算とマージン圧縮</b></a>」公開'},
        {"date": "2026-11-03", "line": '・<b>2026-11-03</b>: 🔬 解説「<a href="guide-company-4684-obic.html" style="color:#0969da"><b>オービック</b></a>」公開'},
        {"date": "2026-11-03", "line": '・<b>2026-11-03</b>: 🧪 解説「<a href="guide-signal-lab-138.html" style="color:#0969da"><b>売られすぎからの反発の買いは、前向き440回でも勝ちやすい？【研究日誌 #138】</b></a>」公開'},
        {"date": "2026-11-02", "line": '・<b>2026-11-02</b>: 🕰️ 解説「<a href="guide-time-anomalies-after-papers.html" style="color:#0969da"><b>“時間の癖”は論文のあとも残る？ 費用込みで数えた</b></a>」公開'},
        {"date": "2026-11-02", "line": '・<b>2026-11-02</b>: 📰 解説「<a href="guide-news-2026-11-02.html" style="color:#0969da"><b>キオクシア株-13%急落・日経続落208円安</b></a>」公開'},
        {"date": "2026-11-02", "line": '・<b>2026-11-02</b>: 🔬 解説「<a href="guide-company-8267-aeon.html" style="color:#0969da"><b>イオン</b></a>」公開'},
        {"date": "2026-11-02", "line": '・<b>2026-11-02</b>: 🧪 解説「<a href="guide-signal-lab-137.html" style="color:#0969da"><b>トレンドが強い場面の順張りは、前向き144回でも負けやすい？【研究日誌 #137】</b></a>」公開'},
        {"date": "2026-11-01", "line": '・<b>2026-11-01</b>: 📰 解説「<a href="guide-news-2026-11-01.html" style="color:#0969da"><b>【11/1】バイナンス史上最大の流出63億ドル・FBI北朝鮮断定</b></a>」公開'},
        {"date": "2026-11-01", "line": '・<b>2026-11-01</b>: 🔬 解説「<a href="guide-company-8802-mitsubishi-estate.html" style="color:#0969da"><b>三菱地所</b></a>」公開'},
        {"date": "2026-11-01", "line": '・<b>2026-11-01</b>: 🧪 解説「<a href="guide-signal-lab-136.html" style="color:#0969da"><b>ゴールデンクロスの買いの出口を変えると？【研究日誌 #136】</b></a>」公開'},
        {"date": "2026-10-31", "line": '・<b>2026-10-31</b>: 📰 解説「<a href="guide-news-2026-10-31.html" style="color:#0969da"><b>【10/31】インテル株29%急落・1974年以来最大の下落</b></a>」公開'},
        {"date": "2026-10-31", "line": '・<b>2026-10-31</b>: 🔬 解説「<a href="guide-company-8801-mitsui-fudosan.html" style="color:#0969da"><b>三井不動産</b></a>」公開'},
        {"date": "2026-10-31", "line": '・<b>2026-10-31</b>: 🧪 解説「<a href="guide-signal-lab-135.html" style="color:#0969da"><b>ビットコインの買いは前向きで勝ちやすかった？【研究日誌 #135】</b></a>」公開'},
        {"date": "2026-10-30", "line": '・<b>2026-10-30</b>: 📰 解説「<a href="guide-news-2026-10-30.html" style="color:#0969da"><b>【10/30】日銀1.25%据え置き・ETF売却2.6倍加速・日経-1,369円</b></a>」公開'},
        {"date": "2026-10-30", "line": '・<b>2026-10-30</b>: 🔬 解説「<a href="guide-company-5802-sumitomo-electric.html" style="color:#0969da"><b>住友電気工業</b></a>」公開'},
        {"date": "2026-10-30", "line": '・<b>2026-10-30</b>: 🧪 解説「<a href="guide-signal-lab-134.html" style="color:#0969da"><b>金・銀の買いは前向きでは勝ちにくかった？【研究日誌 #134】</b></a>」公開'},
        {"date": "2026-10-29", "line": '・<b>2026-10-29</b>: 📰 解説「<a href="guide-news-2026-10-29.html" style="color:#0969da"><b>【10/29】FOMCが金利据え置き（10-2の分裂票）──日経+705円・3日続伸</b></a>」公開'},
        {"date": "2026-10-29", "line": '・<b>2026-10-29</b>: 🔬 解説「<a href="guide-company-ba-boeing.html" style="color:#0969da"><b>ボーイング</b></a>」公開'},
        {"date": "2026-10-29", "line": '・<b>2026-10-29</b>: 🧪 解説「<a href="guide-signal-lab-133.html" style="color:#0969da"><b>株価指数の買いは前向きで勝ちやすい？【研究日誌 #133】</b></a>」公開'},
        {"date": "2026-10-28", "line": '・<b>2026-10-28</b>: 📰 解説「<a href="guide-news-2026-10-28.html" style="color:#0969da"><b>【10/28】SKハイニックスQ3が過去最高・AI半導体需要を確認</b></a>」公開'},
        {"date": "2026-10-28", "line": '・<b>2026-10-28</b>: 🔬 解説「<a href="guide-company-6701-nec.html" style="color:#0969da"><b>日本電気</b></a>」公開'},
        {"date": "2026-10-28", "line": '・<b>2026-10-28</b>: 🧪 解説「<a href="guide-signal-lab-132.html" style="color:#0969da"><b>円がからまない通貨ペアの買いは、前向きでも勝ちにくい？【研究日誌 #132】</b></a>」公開'},
        {"date": "2026-10-27", "line": '・<b>2026-10-27</b>: 📰 解説「<a href="guide-news-2026-10-27.html" style="color:#0969da"><b>【10/27】日経平均4日ぶり+1,078円高──アンソロピックIPO申請でAI株高波及</b></a>」公開'},
        {"date": "2026-10-27", "line": '・<b>2026-10-27</b>: 🔬 解説「<a href="guide-company-6752-panasonic.html" style="color:#0969da"><b>パナソニック ホールディングス</b></a>」公開'},
        {"date": "2026-10-27", "line": '・<b>2026-10-27</b>: 🧪 解説「<a href="guide-signal-lab-131.html" style="color:#0969da"><b>株価指数の売りは前向きで勝ちやすかった？【研究日誌 #131】</b></a>」公開'},
        {"date": "2026-10-26", "line": '・<b>2026-10-26</b>: 📰 解説「<a href="guide-news-2026-10-26-boj-october-30-preview.html" style="color:#0969da"><b>日銀10月30日（金）会合プレビュー──1.25%ホールド観測・ドル円157円台</b></a>」公開'},
        {"date": "2026-10-26", "line": '・<b>2026-10-26</b>: 🔬 解説「<a href="guide-company-4568-daiichi-sankyo.html" style="color:#0969da"><b>第一三共</b></a>」公開'},
        {"date": "2026-10-26", "line": '・<b>2026-10-26</b>: 🧪 解説「<a href="guide-signal-lab-130.html" style="color:#0969da"><b>売られすぎからの反発をねらう買いは、前向きでも勝ちやすい？【研究日誌 #130】</b></a>」公開'},
        {"date": "2026-10-25", "line": '・<b>2026-10-25</b>: 📰 解説「<a href="guide-news-2026-10-25-fomc-october-28-preview.html" style="color:#0969da"><b>【10/25】FOMC10月28日決定プレビュー──ホールド確率86〜94%・12月が本命視</b></a>」公開'},
        {"date": "2026-10-25", "line": '・<b>2026-10-25</b>: 🔬 解説「<a href="guide-company-3382-seven-i.html" style="color:#0969da"><b>セブン＆アイ・ホールディングス</b></a>」公開'},
        {"date": "2026-10-25", "line": '・<b>2026-10-25</b>: 🧪 解説「<a href="guide-signal-lab-129.html" style="color:#0969da"><b>デッドクロスの売りと出口の相性【研究日誌 #129】</b></a>」公開'},
        {"date": "2026-10-24", "line": '・<b>2026-10-24</b>: 📰 解説「<a href="guide-news-2026-10-24-mega-earnings-week.html" style="color:#0969da"><b>【10/24】来週はMicrosoft・Alphabet・Amazon決算</b></a>」公開'},
        {"date": "2026-10-24", "line": '・<b>2026-10-24</b>: 🔬 解説「<a href="guide-company-9983-fastretailing.html" style="color:#0969da"><b>ファーストリテイリング</b></a>」公開'},
        {"date": "2026-10-23", "line": '・<b>2026-10-23</b>: 📰 解説「<a href="guide-news-2026-10-23-france-bond-yield-5pct.html" style="color:#0969da"><b>【10/23】仏国債5%超、2002年以来初──欧州財政危機再来リスクを整理</b></a>」公開'},
        {"date": "2026-10-23", "line": '・<b>2026-10-23</b>: 🔬 解説「<a href="guide-company-7013-ihi.html" style="color:#0969da"><b>IHI</b></a>」公開'},
        {"date": "2026-10-23", "line": '・<b>2026-10-23</b>: 🧪 解説「<a href="guide-signal-lab-128.html" style="color:#0969da"><b>順張りはトレンドが強いと負けやすい？ 前向き110回 #128</b></a>」公開'},
        {"date": "2026-10-22", "line": '・<b>2026-10-22</b>: 📰 解説「<a href="guide-news-2026-10-22-meta-q3-earnings.html" style="color:#0969da"><b>Meta Q3決算 売上高26%増・株式分割発表</b></a>」公開'},
        {"date": "2026-10-22", "line": '・<b>2026-10-22</b>: 🔬 解説「<a href="guide-company-4661-oriental-land.html" style="color:#0969da"><b>オリエンタルランド</b></a>」公開'},
        {"date": "2026-10-21", "line": '・<b>2026-10-21</b>: 📰 解説「<a href="guide-news-2026-10-21-tesla-spacex-merger-committee.html" style="color:#0969da"><b>テスラ×スペースX、合併検討委員会を設立</b></a>」公開'},
        {"date": "2026-10-21", "line": '・<b>2026-10-21</b>: 🔬 解説「<a href="guide-company-5801-furukawa.html" style="color:#0969da"><b>古河電気工業</b></a>」公開'},
        {"date": "2026-10-20", "line": '・<b>2026-10-20</b>: 📚 解説「<a href="guide-entry-series-index.html" style="color:#0969da"><b>エントリー方法の研究 全25回・総まとめ</b></a>」公開'},
        {"date": "2026-10-20", "line": '・<b>2026-10-20</b>: 🔬 解説「<a href="guide-company-8308-resona.html" style="color:#0969da"><b>りそなホールディングス</b></a>」公開'},
        {"date": "2026-10-19", "line": '・<b>2026-10-19</b>: 📰 解説「<a href="guide-news-2026-10-19-ai-earnings-week-meta-tesla.html" style="color:#0969da"><b>【10/19】半導体8連敗後のAI決算ウィーク──Meta・Tesla、AI投資の持続性が問われる</b></a>」公開'},
        {"date": "2026-10-19", "line": '・<b>2026-10-19</b>: 🔍 解説「<a href="guide-entry-publication-decay.html" style="color:#0969da"><b>「過去に効いた」をどう疑うか</b></a>」公開'},
        {"date": "2026-10-19", "line": '・<b>2026-10-19</b>: 🔬 解説「<a href="guide-company-4004-resonac.html" style="color:#0969da"><b>レゾナック・ホールディングス</b></a>」公開'},
        {"date": "2026-10-18", "line": '・<b>2026-10-18</b>: 🧪 「<a href="guide-sore-honto.html" style="color:#0969da"><b>それ、本当？ 定説シミュレーター</b></a>」公開——RSI・MACDなどの定説を選ぶと、過去の値動きでその場で確かめられます'},
        {"date": "2026-10-18", "line": '・<b>2026-10-18</b>: 📰 解説「<a href="guide-news-2026-10-18-brent-110-oil-middle-east.html" style="color:#0969da"><b>ブレント原油が10突破──中東3重リスク</b></a>」公開'},
        {"date": "2026-10-18", "line": '・<b>2026-10-18</b>: 🕘 解説「<a href="guide-entry-tokyo-fix.html" style="color:#0969da"><b>東京の仲値（9時55分）、なぜドルが上がりやすい？</b></a>」公開'},
        {"date": "2026-10-18", "line": '・<b>2026-10-18</b>: 🔬 解説「<a href="guide-company-6723-renesas.html" style="color:#0969da"><b>ルネサスエレクトロニクス</b></a>」公開'},
        {"date": "2026-10-18", "line": '・<b>2026-10-18</b>: 🧪 解説「<a href="guide-signal-lab-127.html" style="color:#0969da"><b>"通貨が強い方向"で入ると逆だった話 #127</b></a>」公開'},
        {"date": "2026-10-17", "line": '・<b>2026-10-17</b>: 📰 解説「<a href="guide-news-2026-10-17-indonesia-msci-ihsg.html" style="color:#0969da"><b>【10/17】インドネシア株1998年以来最大の急落──MSCIがスタンドアロン格下げ提案</b></a>」公開'},
        {"date": "2026-10-17", "line": '・<b>2026-10-17</b>: 🌏 解説「<a href="guide-entry-fx-trading-hours.html" style="color:#0969da"><b>🌏 通貨は自国の取引時間に下がりやすい？</b></a>」公開'},
        {"date": "2026-10-17", "line": '・<b>2026-10-17</b>: 🔬 解説「<a href="guide-company-8035-tel.html" style="color:#0969da"><b>東京エレクトロン（8035）を数字で見る</b></a>」公開'},
        {"date": "2026-10-16", "line": '・<b>2026-10-16</b>: 📰 解説「<a href="guide-news-2026-10-16-warsh-imf-fomc.html" style="color:#0969da"><b>【10/16】Warsh FRB議長がIMFで「物価安定を実現する」──FOMC前最後の発言で10月利上げ確率が約17%に低下</b></a>」公開'},
        {"date": "2026-10-16", "line": '・<b>2026-10-16</b>: 📝 解説「<a href="guide-entry-limit-vs-market.html" style="color:#0969da"><b>指値注文は不利な場面ほど約定しやすい？</b></a>」公開'},
        {"date": "2026-10-16", "line": '・<b>2026-10-16</b>: 🔬 解説「<a href="guide-company-jnj-jnj.html" style="color:#0969da"><b>Johnson & Johnson（JNJ）を数字で見る</b></a>」公開'},
        {"date": "2026-10-15", "line": '・<b>2026-10-15</b>: 📰 解説「<a href="guide-news-2026-10-15-nikkei-coreweave-cpi.html" style="color:#0969da"><b>【10/15】日経▲3,318円急落──AI負債懸念とCPI上振れが重なる</b></a>」公開'},
        {"date": "2026-10-15", "line": '・<b>2026-10-15</b>: 🔢 解説「<a href="guide-entry-round-numbers.html" style="color:#0969da"><b>キリのいい値段で止まりやすい？</b></a>」公開'},
        {"date": "2026-10-15", "line": '・<b>2026-10-15</b>: 🔬 解説「<a href="guide-company-6857-advantest.html" style="color:#0969da"><b>アドバンテスト（6857）を数字で見る</b></a>」公開'},
        {"date": "2026-10-15", "line": '・<b>2026-10-15</b>: 🔬 解説「<a href="guide-signal-lab-126.html" style="color:#0969da"><b>通貨の強弱と同じ向きに入ると損しやすい？ 前向き65回</b></a>」公開'},
        {"date": "2026-10-14", "line": '・<b>2026-10-14</b>: 📰 解説「<a href="guide-news-2026-10-14-goldman-banks-q3-2026.html" style="color:#0969da"><b>【10/14】ゴールドマン・サックス 157年史上2番目の好決算──米大手銀行Q3 2026まとめ</b></a>」公開'},
        {"date": "2026-10-14", "line": '・<b>2026-10-14</b>: 🧱 解説「<a href="guide-entry-support-resistance.html" style="color:#0969da"><b>為替の支持線・抵抗線は本当に止まるのか？</b></a>」公開'},
        {"date": "2026-10-14", "line": '・<b>2026-10-14</b>: 🔬 解説「<a href="guide-company-6146-disco.html" style="color:#0969da"><b>ディスコ（6146）を数字で見る</b></a>」公開'},
        {"date": "2026-10-14", "line": '・<b>2026-10-14</b>: 🧪 解説「<a href="guide-signal-lab-125.html" style="color:#0969da"><b>トレンドが強い場面の順張りシグナルは、負けやすい？ 前向き70回で確かめた【研究日誌 #125】</b></a>」公開'},
        {"date": "2026-10-13", "line": '・<b>2026-10-13</b>: 📰 解説「<a href="guide-news-2026-10-13-kospi-chip-rout-cxmt.html" style="color:#0969da"><b>中国CXMT DRAM進展でKOSPI▲5.5%急落・半導体株に波及</b></a>」公開'},
        {"date": "2026-10-13", "line": '・<b>2026-10-13</b>: 📉 解説「<a href="guide-entry-chart-patterns.html" style="color:#0969da"><b>チャートの形は機械で見つけても効くのか</b></a>」公開'},
        {"date": "2026-10-13", "line": '・<b>2026-10-13</b>: 🔬 解説「<a href="guide-company-4689-lycorp.html" style="color:#0969da"><b>LINEヤフー（4689）を数字で見る</b></a>」公開'},
        {"date": "2026-10-13", "line": '・<b>2026-10-13</b>: 🧪 解説「<a href="guide-signal-lab-124.html" style="color:#0969da"><b>研究日誌 #124：上昇トレンド×RSI売られすぎ（前向き46回）</b></a>」公開'},
        {"date": "2026-10-12", "line": '・<b>2026-10-12</b>: 📰 解説「<a href="guide-news-2026-10-12-houthi-saudi-oil-spike.html" style="color:#0969da"><b>フーシー派のサウジ空港攻撃で原油03台高止まり──中東エネルギー地政学を整理</b></a>」公開'},
        {"date": "2026-10-12", "line": '・<b>2026-10-12</b>: 🕯 解説「<a href="guide-entry-candlestick-research.html" style="color:#0969da"><b>ローソク足の「形」は本当に効くのか？【#18】</b></a>」公開'},
        {"date": "2026-10-12", "line": '・<b>2026-10-12</b>: 🔬 解説「<a href="guide-company-wmt-walmart.html" style="color:#0969da"><b>Walmart（WMT）を数字で見る</b></a>」公開'},
        {"date": "2026-10-11", "line": '・<b>2026-10-11</b>: 📰 解説「<a href="guide-news-2026-10-11-japan-holiday-cpi-earnings.html" style="color:#0969da"><b>【10/11】3連休明けに3大イベント──JPモルガン決算・IMF見通し・米9月CPI</b></a>」公開'},
        {"date": "2026-10-11", "line": '・<b>2026-10-11</b>: 🌊 解説「<a href="guide-entry-volatility-scaling.html" style="color:#0969da"><b>「値動きが荒れたら量を減らす」は成績を上げるのか？</b></a>」公開'},
        {"date": "2026-10-11", "line": '・<b>2026-10-11</b>: 🔬 解説「<a href="guide-company-7735-screen.html" style="color:#0969da"><b>SCREENホールディングス（7735）を数字で見る</b></a>」公開'},
        {"date": "2026-10-11", "line": '・<b>2026-10-11</b>: 🧪 解説「<a href="guide-signal-lab-123.html" style="color:#0969da"><b>研究日誌 #123 日足安値ブレイクの売り×出口の相性ラボ第3回</b></a>」公開'},
        {"date": "2026-10-10", "line": '・<b>2026-10-10</b>: 📰 解説「<a href="guide-news-2026-10-10-sp500-weekly-gain-trump-iran-earnings.html" style="color:#0969da"><b>【10/10週末版】米S&P500週間＋1.2%着地、トランプ「イラン攻撃なし」で地政学リスク後退</b></a>」公開'},
        {"date": "2026-10-10", "line": '・<b>2026-10-10</b>: 🌡 解説「<a href="guide-entry-investor-sentiment.html" style="color:#0969da"><b>投資家心理の指数は株価の何を予測する？</b></a>」公開'},
        {"date": "2026-10-10", "line": '・<b>2026-10-10</b>: 🔬 解説「<a href="guide-company-5803-fujikura.html" style="color:#0969da"><b>フジクラ（5803）を数字で見る</b></a>」公開'},
        {"date": "2026-10-10", "line": '・<b>2026-10-10</b>: 🧪 解説「<a href="guide-signal-lab-122.html" style="color:#0969da"><b>ゴールドや銀の逆張り買い：前向き130回の現在地</b></a>」公開'},
        {"date": "2026-10-09", "line": '・<b>2026-10-09</b>: 📰 解説「<a href="guide-news-2026-10-09-nikkei-recovery-openai-revenue.html" style="color:#0969da"><b>【10/9】日経平均が一時892円安から終値11円安に急回復</b></a>」公開'},
        {"date": "2026-10-09", "line": '・<b>2026-10-09</b>: 🐂 解説「<a href="guide-entry-cot-report.html" style="color:#0969da"><b>大口投機筋の持ち高が買い越しに傾いたら、逆に張るべき？【エントリー方法の研究 #15】</b></a>」公開'},
        {"date": "2026-10-09", "line": '・<b>2026-10-09</b>: 🔬 解説「<a href="guide-company-6971-kyocera.html" style="color:#0969da"><b>京セラ（6971）を数字で見る</b></a>」公開'},
        {"date": "2026-10-09", "line": '・<b>2026-10-09</b>: 🧪 解説「<a href="guide-signal-lab-121.html" style="color:#0969da"><b>3991回試しても43%——12本の仮説が引退した理由</b></a>」公開'},
        {"date": "2026-10-08", "line": '・<b>2026-10-08</b>: 📰 解説「<a href="guide-news-2026-10-08-topix-reform-nikkei-drop.html" style="color:#0969da"><b>【10/8】日経平均▲993円・新TOPIX986銘柄発表と米10年債5.36%</b></a>」公開'},
        {"date": "2026-10-08", "line": '・<b>2026-10-08</b>: 📰 解説「<a href="guide-entry-macro-surprise.html" style="color:#0969da"><b>経済指標のサプライズで為替は動く？</b></a>」公開'},
        {"date": "2026-10-08", "line": '・<b>2026-10-08</b>: 🔬 解説「<a href="guide-company-amd-amd.html" style="color:#0969da"><b>AMD（AMD）を数字で見る｜続報</b></a>」公開'},
        {"date": "2026-10-07", "line": '・<b>2026-10-07</b>: 📰 解説「<a href="guide-news-2026-10-07-sp500-record-fomc-minutes.html" style="color:#0969da"><b>S&P500が4日連続最高値・FOMC議事録公開日</b></a>」公開'},
        {"date": "2026-10-07", "line": '・<b>2026-10-07</b>: 📊 解説「<a href="guide-entry-earnings-drift.html" style="color:#0969da"><b>決算発表後のドリフト</b></a>」公開'},
        {"date": "2026-10-07", "line": '・<b>2026-10-07</b>: 🔬 解説「<a href="guide-company-8411-mizuho.html" style="color:#0969da"><b>みずほフィナンシャルグループ（8411）を数字で見る</b></a>」公開'},
        {"date": "2026-10-07", "line": '・<b>2026-10-07</b>: 🧪 解説「<a href="guide-signal-lab-120.html" style="color:#0969da"><b>下降トレンドで逆張り買い⛔反証確定（前向き370回）</b></a>」公開'},
        {"date": "2026-10-06", "line": '・<b>2026-10-06</b>: 📰 解説「<a href="guide-news-2026-10-06-nasdaq-record-yield-surge.html" style="color:#0969da"><b>【10/6】Nasdaqが史上最高値27,477──米10年債24年ぶり高水準でも上昇するAI相場を整理</b></a>」公開'},
        {"date": "2026-10-06", "line": '・<b>2026-10-06</b>: 🌙 解説「<a href="guide-entry-overnight-intraday.html" style="color:#0969da"><b>夜と昼で、もうけの出方は違う？</b></a>」公開'},
        {"date": "2026-10-06", "line": '・<b>2026-10-06</b>: 🔬 解説「<a href="guide-company-4519-chugai.html" style="color:#0969da"><b>中外製薬（4519）を数字で見る</b></a>」公開'},
        {"date": "2026-10-06", "line": '・<b>2026-10-06</b>: 🧪 解説「<a href="guide-signal-lab-119.html" style="color:#0969da"><b>9種類の入り方で一番勝ちやすいのはどれか？ 全5050回の成績を定点観測</b></a>」公開'},
        {"date": "2026-10-05", "line": '・<b>2026-10-05</b>: 📰 解説「<a href="guide-news-2026-10-05-nikkei-semis-rally.html" style="color:#0969da"><b>【10/5】日経平均+1,637円（+2.40%）で7万円台に迫る</b></a>」公開'},
        {"date": "2026-10-05", "line": '・<b>2026-10-05</b>: 🗓 解説「<a href="guide-entry-day-of-week.html" style="color:#0969da"><b>曜日の傾向（月曜日効果）はいまも見られる？</b></a>」公開'},
        {"date": "2026-10-05", "line": '・<b>2026-10-05</b>: 🔬 解説「<a href="guide-company-8725-msad.html" style="color:#0969da"><b>MS&AD（8725）を数字で見る</b></a>」公開'},
        {"date": "2026-10-05", "line": '・<b>2026-10-05</b>: 🧪 解説「<a href="guide-signal-lab-118.html" style="color:#0969da"><b>品質ランク別の勝率【全5020回】</b></a>」公開'},
        {"date": "2026-10-04", "line": '・<b>2026-10-04</b>: 📰 解説「<a href="guide-news-2026-10-04-opec-november-output.html" style="color:#0969da"><b>OPEC+11月産油目標を据え置き・イラン戦争で実生産大幅下回る</b></a>」公開'},
        {"date": "2026-10-04", "line": '・<b>2026-10-04</b>: 📆 解説「<a href="guide-entry-turn-of-month.html" style="color:#0969da"><b>月替わりは株が上がりやすい？</b></a>」公開'},
        {"date": "2026-10-04", "line": '・<b>2026-10-04</b>: 🧪 解説「<a href="guide-signal-lab-117.html" style="color:#0969da"><b>損切りと利確の相性、日足・高値ブレイク買い〜約3700回で調べた【研究日誌 #117】</b></a>」公開'},
        {"date": "2026-10-03", "line": '・<b>2026-10-03</b>: 📰 解説「<a href="guide-news-2026-10-03-us-jobs-report-sep-2026.html" style="color:#0969da"><b>【10/3】米9月雇用統計 +2.9万人で予想大幅下回る</b></a>」公開'},
        {"date": "2026-10-03", "line": '・<b>2026-10-03</b>: 🔬 解説「<a href="guide-company-amat-appliedmaterials.html" style="color:#0969da"><b>Applied Materials（AMAT）を数字で見る</b></a>」公開'},
        {"date": "2026-10-03", "line": '・<b>2026-10-03</b>: 🏦 解説「<a href="guide-entry-pre-fomc.html" style="color:#0969da"><b>FOMC前は株が上がりやすい？</b></a>」公開'},
        {"date": "2026-10-03", "line": '・<b>2026-10-03</b>: 🧪 解説「<a href="guide-signal-lab-116.html" style="color:#0969da"><b>RSI30割れ反発の前向き成績【研究日誌#116】</b></a>」公開'},
        {"date": "2026-10-02", "line": '・<b>2026-10-02</b>: 📰 解説「<a href="guide-news-2026-10-02-tokyo-cpi-sep-2026.html" style="color:#0969da"><b>東京CPI 9月+2.7%で8カ月ぶり2%超・日銀利上げ観測・日経反落</b></a>」公開'},
        {"date": "2026-10-02", "line": '・<b>2026-10-02</b>: 💱 解説「<a href="guide-entry-carry-trade.html" style="color:#0969da"><b>少しずつ勝ち、たまに大きく負ける？ キャリートレード</b></a>」公開'},
        {"date": "2026-10-02", "line": '・<b>2026-10-02</b>: 🧪 解説「<a href="guide-signal-lab-115.html" style="color:#0969da"><b>MAゴールデンクロスは有利か？ 177回で確かめた【研究日誌#115】</b></a>」公開'},
        {"date": "2026-10-01", "line": '・<b>2026-10-01</b>: 📰 解説「<a href="guide-news-2026-10-01-micron-q4-earnings-nikkei-tankan.html" style="color:#0969da"><b>マイクロン好決算でAI需要再確認──アドテスト+11.8%・日経一時68,000円台・日銀短観+24</b></a>」公開'},
        {"date": "2026-10-01", "line": '・<b>2026-10-01</b>: ↩️ 解説「<a href="guide-entry-short-term-reversal.html" style="color:#0969da"><b>短期の逆張りは研究で効くとわかっている？</b></a>」公開'},
        {"date": "2026-09-30", "line": '・<b>2026-09-30</b>: 📰 解説「<a href="guide-news-2026-09-30-consumer-confidence-819-12year-low.html" style="color:#0969da"><b>【9/30】米消費者信頼感81.9──12年ぶり最低</b></a>」公開'},
        {"date": "2026-09-30", "line": '・<b>2026-09-30</b>: 💥 解説「<a href="guide-entry-momentum-crash.html" style="color:#0969da"><b>モメンタムが急に大負けする理由</b></a>」公開'},
        {"date": "2026-09-30", "line": '・<b>2026-09-30</b>: 🧪 解説「<a href="guide-signal-lab-114.html" style="color:#0969da"><b>警戒スコアA〜D別の勝率 4868回 #114</b></a>」公開'},
        {"date": "2026-09-29", "line": '・<b>2026-09-29</b>: 📰 解説「<a href="guide-news-2026-09-29-trump-iran-hormuz-oil-surge-nikkei.html" style="color:#0969da"><b>【9/29】トランプがホルムズ提案を拒否──原油急騰・米金利5.25%・日経396円安</b></a>」公開'},
        {"date": "2026-09-29", "line": '・<b>2026-09-29</b>: 🏃 解説「<a href="guide-entry-cross-sectional-momentum.html" style="color:#0969da"><b>相対的な強さ（モメンタム）は効くの？ 研究でわかっていること</b></a>」公開'},
        {"date": "2026-09-29", "line": '・<b>2026-09-29</b>: 🧪 解説「<a href="guide-signal-lab-113.html" style="color:#0969da"><b>RSI版とボリンジャーバンド版、どちらが勝ちやすい？</b></a>」公開'},
        {"date": "2026-09-28", "line": '・<b>2026-09-28</b>: 📰 解説「<a href="guide-news-2026-09-28-japan-2year-yield-1975-boj-rate-hike-bets.html" style="color:#0969da"><b>【9/28】日本2年国債利回り1.975%──31年ぶり高水準、市場が日銀追加利上げを織り込む</b></a>」公開'},
        {"date": "2026-09-28", "line": '・<b>2026-09-28</b>: 📐 解説「<a href="guide-entry-technical-indicators.html" style="color:#0969da"><b>RSI・MACDなどの指標のシグナル</b></a>」公開'},
        {"date": "2026-09-28", "line": '・<b>2026-09-28</b>: 🧪 解説「<a href="guide-signal-lab-112.html" style="color:#0969da"><b>逆張り買いは足が長いほど勝ちやすいか？ 1時間足・4時間足・日足で比べた</b></a>」公開'},
        {"date": "2026-09-27", "line": '・<b>2026-09-27</b>: 🧠 解説「<a href="guide-kuse-check.html" style="color:#0969da"><b>投資のクセ診断（17問でつまずきやすさを知る）</b></a>」公開'},
        {"date": "2026-09-27", "line": '・<b>2026-09-27</b>: 📰 解説「<a href="guide-news-2026-09-27-us10y-yield-52pct-19year-high.html" style="color:#0969da"><b>【9/27】米10年国債5.2%──19年ぶり高水準、日本JGBも3%超</b></a>」公開'},
        {"date": "2026-09-27", "line": '・<b>2026-09-27</b>: 〰 解説「<a href="guide-entry-ma-crossover-rules.html" style="color:#0969da"><b>移動平均線の交差は効くの？【エントリー方法の研究 #03】</b></a>」公開'},
        {"date": "2026-09-27", "line": '・<b>2026-09-27</b>: 🧪 解説「<a href="guide-signal-lab-111.html" style="color:#0969da"><b>日足 −2σタッチで買ったとき、損切りの方法で結果は変わる？（出口の相性ラボ #1）</b></a>」公開'},
        {"date": "2026-09-26", "line": '・<b>2026-09-26</b>: 🧭 解説「<a href="guide-how-we-research.html" style="color:#0969da"><b>はじめての方へ：このサイトは何をしているの？ 投資の定説をデータで確かめるしくみ</b></a>」公開'},
        {"date": "2026-09-26", "line": '・<b>2026-09-26</b>: 📰 解説「<a href="guide-news-2026-09-26-bessent-strong-yen-desirable-usdjpy-156.html" style="color:#0969da"><b>ベッセント財務長官「強い円が望ましい」──ドル円156円台</b></a>」公開'},
        {"date": "2026-09-26", "line": '・<b>2026-09-26</b>: 🔬 解説「<a href="guide-company-3563-foodandlife.html" style="color:#0969da"><b>FOOD&LIFE COMPANIES（3563）を数字で見る</b></a>」公開'},
        {"date": "2026-09-26", "line": '・<b>2026-09-26</b>: ⛰ 解説「<a href="guide-entry-breakout.html" style="color:#0969da"><b>高値・安値のブレイクは効くのか</b></a>」公開'},
        {"date": "2026-09-26", "line": '・<b>2026-09-26</b>: 🧪 解説「<a href="guide-signal-lab-110.html" style="color:#0969da"><b>MACDゴールデンクロスが「移動平均線の下」で起きたとき — 146回の前向き確認 #110</b></a>」公開'},
        {"date": "2026-09-25", "line": '・<b>2026-09-25</b>: 📰 解説「<a href="guide-news-2026-09-25-trump-yen-concern-katayama-rate-check.html" style="color:#0969da"><b>【9/25】トランプが「円安懸念」表明──片山財務相が異例開示、レートチェックで158円攻防</b></a>」公開'},
        {"date": "2026-09-25", "line": '・<b>2026-09-25</b>: 🧭 解説「<a href="guide-entry-trend-following.html" style="color:#0969da"><b>トレンドフォローは効くのか？</b></a>」公開'},
        {"date": "2026-09-25", "line": '・<b>2026-09-25</b>: 🧪 解説「<a href="guide-signal-lab-109.html" style="color:#0969da"><b>RSIが30を下回ったときの買いシグナルは、前向き374回で勝ちやすくなった？【#109】</b></a>」公開'},
        {"date": "2026-09-24", "line": '・<b>2026-09-24</b>: 📰 解説「<a href="guide-news-2026-09-24-trump-xi-trade-truce-extended-jan2027.html" style="color:#0969da"><b>米中関税休戦を1月10日まで延長──首脳会談の結果を中立整理</b></a>」公開'},
        {"date": "2026-09-24", "line": '・<b>2026-09-24</b>: 🧪 解説「<a href="guide-signal-lab-108.html" style="color:#0969da"><b>上昇中に下がったところで買うと勝ちやすい？ 324回の前向き検証で「降格」になった理由【#108】</b></a>」公開'},
        {"date": "2026-09-23", "line": '・<b>2026-09-23</b>: 🧪 解説「<a href="guide-signal-lab-107.html" style="color:#0969da"><b>売られすぎで買う作戦は、トレンドの向きで結果が変わる？ 362回の前向き検証で確かめた【#107】</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 🧪 解説「<a href="guide-signal-lab-106.html" style="color:#0969da"><b>RSIの売られすぎで買うと、トレンドで勝率は変わる？ 過去492回で確かめた【#106】</b></a>」公開'},
        {"date": "2026-09-23", "line": '・<b>2026-09-23</b>: 📉 新シリーズ「<a href="guide-trap-001.html" style="color:#0969da"><b>株の落とし穴を数字で見る</b></a>」開始——#1 5日で30%を超えて上がった株のその後'},
        {"date": "2026-09-23", "line": '・<b>2026-09-23</b>: 🔎 「<a href="guide-sore-honto.html" style="color:#0969da"><b>それ、本当？ 検証室</b></a>」開設——気になる投資の定説を送っていただければ、データで確かめて記事にします'},
        {"date": "2026-09-23", "line": '・<b>2026-09-23</b>: 📰 解説「<a href="guide-news-2026-09-23-iran-hormuz-diplomacy-oil-price.html" style="color:#0969da"><b>【9/23】イラン外交シグナルで原油安──ホルムズ海峡「7日再開」報道と否定の構図</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 🛡️ 解説「<a href="guide-scam-series-index.html" style="color:#0969da"><b>投資詐欺から身を守る — 全20回 総目次（シリーズ完結）</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 👨‍👩‍👧 解説「<a href="guide-scam-family-rules.html" style="color:#0969da"><b>「誰にも言わないで」と言われたら——家族で決めておく3つのルール</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 🧭 解説「<a href="guide-mindset-series-index.html" style="color:#0969da"><b>投資の心理とリスク管理 — 全63回 総目次（シリーズ完結）</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 🏛 解説「<a href="guide-tse-series-index.html" style="color:#0969da"><b>東証のしくみ — 全18回 総目次（シリーズ完結）</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 🏧 解説「<a href="guide-scam-crypto-transfer-controls.html" style="color:#0969da"><b>暗号資産への換金を求められたら——お金の出口と歯止め</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 📲 解説「<a href="guide-scam-screen-share-remote-app.html" style="color:#0969da"><b>「操作を教えます」の正体——画面共有・遠隔操作アプリ</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 📰 解説「<a href="guide-news-2026-09-22-amd-1trillion-nasdaq-record-ai-rally.html" style="color:#0969da"><b>AMDが時価総額1兆ドルを一時突破──Nasdaq史上最高値の背景</b></a>」公開'},
        {"date": "2026-09-21", "line": '・<b>2026-09-21</b>: 📰 解説「<a href="guide-news-2026-09-21-trump-xi-summit-markets.html" style="color:#0969da"><b>【9/21】米中首脳会談（9/24）──半導体・関税・台湾の焦点と東京再開日が重なる構図を中立整理</b></a>」公開'},
        {"date": "2026-09-22", "line": '・<b>2026-09-22</b>: 🤖 解説「<a href="guide-scam-ai-trading-tool.html" style="color:#0969da"><b>「AIが運用する」自動売買ツール詐欺——バックテストの落とし穴と5つの確認手順</b></a>」公開'},
        {"date": "2026-09-21", "line": '・<b>2026-09-21</b>: 📜 解説「<a href="guide-scam-promises-that-are-illegal.html" style="color:#0969da"><b>「元本保証」「損失補填」「必ず上がる」——正規業者には言えない約束</b></a>」公開'},
        {"date": "2026-09-21", "line": '・<b>2026-09-21</b>: 🧪 解説「<a href="guide-signal-lab-105.html" style="color:#0969da"><b>AIシグナル研究日誌 #105</b></a>」公開'},
        {"date": "2026-09-20", "line": '・<b>2026-09-20</b>: 📰 解説「<a href="guide-news-2026-09-20-silver-week-yen-risk-boj-holiday.html" style="color:#0969da"><b>シルバーウィーク前夜の円相場──BOJ利上げ後「逆円安」と5連休薄商いリスク</b></a>」公開'},
        {"date": "2026-09-20", "line": '・<b>2026-09-20</b>: 💴 解説「<a href="guide-fx-intervention-history.html" style="color:#0969da"><b>【保存版】円の為替介入の歴史──プラザ合意から2026年の日米協調まで</b></a>」公開'},
        {"date": "2026-09-20", "line": '・<b>2026-09-20</b>: 🏛️ 解説「<a href="guide-scam-fake-government-endorsement.html" style="color:#0969da"><b>「政府公認」「金融庁の免許がある」国のお墨付きを騙る詐欺</b></a>」公開'},
        {"date": "2026-09-20", "line": '・<b>2026-09-20</b>: 🧪 解説「<a href="guide-signal-lab-104.html" style="color:#0969da"><b>逆張り買い×トレンド3区分の前向き比較</b></a>」公開'},
        {"date": "2026-09-19", "line": '・<b>2026-09-19</b>: 📰 解説「<a href="guide-news-2026-09-19-boj-rate-check-intervention-warning-yen.html" style="color:#0969da"><b>【9/19】日銀レートチェック実施──利上げ後の逆円安受け介入準備、円が1円超急騰</b></a>」公開'},
        {"date": "2026-09-19", "line": '・<b>2026-09-19</b>: 🔬 解説「<a href="guide-company-nvda-nvidia.html" style="color:#0969da"><b>NVIDIA(NVDA)を数字で見る</b></a>」公開'},
        {"date": "2026-09-19", "line": '・<b>2026-09-19</b>: 📊 解説「<a href="guide-tse-investor-flows.html" style="color:#0969da"><b>投資部門別売買動向</b></a>」公開'},
        {"date": "2026-09-19", "line": '・<b>2026-09-19</b>: 🧪 解説「<a href="guide-signal-lab-103.html" style="color:#0969da"><b>上昇×逆張り買い：RSI型62%・BB型42%の分裂で降格警戒ストライク1</b></a>」公開'},
        {"date": "2026-09-18", "line": '・<b>2026-09-18</b>: 🏛️ 解説「<a href="guide-news-2026-09-18-boj-hike-125-yen-weaker.html" style="color:#0969da"><b>【9/18】日銀が1.25%へ利上げ──31年ぶり水準、採決7対2</b></a>」公開'},
        {"date": "2026-09-18", "line": '・<b>2026-09-18</b>: ✂️ 解説「<a href="guide-tse-split-adjustment.html" style="color:#0969da"><b>株式分割・併合と権利の調整</b></a>」公開'},
        {"date": "2026-09-18", "line": '・<b>2026-09-18</b>: 🧪 解説「<a href="guide-signal-lab-102.html" style="color:#0969da"><b>「もみあい×ショート」前向き295件で⛔反証</b></a>」公開'},
        {"date": "2026-09-17", "line": '・<b>2026-09-17</b>: 📰 解説「<a href="guide-news-2026-09-17-fomc-rate-hike-25bp-dot-plot.html" style="color:#0969da"><b>【9/17】FOMCが3年ぶり25bp利上げ決定──ドットチャートで追加利上げ示唆</b></a>」公開'},
        {"date": "2026-09-17", "line": '・<b>2026-09-17</b>: 📅 解説「<a href="guide-tse-offering-schedule.html" style="color:#0969da"><b>公募増資・売出しの日程</b></a>」公開'},
        {"date": "2026-09-17", "line": '・<b>2026-09-17</b>: 💸 解説「<a href="guide-scam-debt-funded-investment.html" style="color:#0969da"><b>副業・投資名目で借金をさせる手口の構造と確認手順</b></a>」公開'},
        {"date": "2026-09-17", "line": '・<b>2026-09-17</b>: 🛡️ 解説「<a href="guide-expected-value-thinking.html" style="color:#0969da"><b>勝率だけでも、値幅だけでも、決まらない</b></a>」公開'},
        {"date": "2026-09-17", "line": '・<b>2026-09-17</b>: 🧪 解説「<a href="guide-signal-lab-101.html" style="color:#0969da"><b>研究日誌 #101｜指数×ロング FWD N=728解剖——4H足の不振と「下降が最強」の逆説</b></a>」公開'},
        {"date": "2026-09-16", "line": '・<b>2026-09-16</b>: 📰 解説「<a href="guide-news-2026-09-16-fomc-decision-day-nikkei-boj.html" style="color:#0969da"><b>【9/16】FOMC決定日に日経0.7%安──BOJ前夜の円高圧力と3注目点</b></a>」公開'},
        {"date": "2026-09-16", "line": '・<b>2026-09-16</b>: 📑 解説「<a href="guide-tse-tanshin-vs-yuho.html" style="color:#0969da"><b>決算短信と有価証券報告書の違い</b></a>」公開'},
        {"date": "2026-09-16", "line": '・<b>2026-09-16</b>: 💰 解説「<a href="guide-average-vs-median-return.html" style="color:#0969da"><b>「平均で年◯%」は、自分の結果とは限らない</b></a>」公開'},
        {"date": "2026-09-16", "line": '・<b>2026-09-16</b>: 🧪 解説「<a href="guide-signal-lab-100.html" style="color:#0969da"><b>上昇トレンド中の逆張り買い——RSI型61%・BB型43%の内部分裂（N=307）</b></a>」公開'},
        {"date": "2026-09-15", "line": '・<b>2026-09-15</b>: 📰 解説「<a href="guide-news-2026-09-15-us10y-5percent-fomc-open.html" style="color:#0969da"><b>【9/15】米10年債利回り5%突破──2007年7月以来の高水準を中立整理</b></a>」公開'},
        {"date": "2026-09-15", "line": '・<b>2026-09-15</b>: 📦 解説「<a href="guide-tse-off-auction-distribution.html" style="color:#0969da"><b>立会外分売とは</b></a>」公開'},
        {"date": "2026-09-15", "line": '・<b>2026-09-15</b>: 🧠 解説「<a href="guide-base-rate-neglect.html" style="color:#0969da"><b>ベースレート無視：分母を見ない判断の罠</b></a>」公開'},
        {"date": "2026-09-15", "line": '・<b>2026-09-15</b>: 🧪 解説「<a href="guide-signal-lab-099.html" style="color:#0969da"><b>RSI売られすぎ逆張り FWD N=343 RCI下限+0.012回復・4H足57%と上昇T63%の二極構造</b></a>」公開'},
        {"date": "2026-09-14", "line": '・<b>2026-09-14</b>: 📰 解説「<a href="guide-news-2026-09-14-nikkei-drop-openai-ipo-delay.html" style="color:#0969da"><b>【9/14】日経518円安──OpenAI IPO延期と原油高の2要因を中立整理</b></a>」公開'},
        {"date": "2026-09-14", "line": '・<b>2026-09-14</b>: 🚧 解説「<a href="guide-tse-margin-regulation.html" style="color:#0969da"><b>信用取引の規制（増担保・注意喚起）</b></a>」公開'},
        {"date": "2026-09-14", "line": '・<b>2026-09-14</b>: 💰 解説「<a href="guide-information-lag.html" style="color:#0969da"><b>あなたが読んだときには、もう値段に入っていることがある</b></a>」公開'},
        {"date": "2026-09-13", "line": '・<b>2026-09-13</b>: 📰 解説「<a href="guide-news-2026-09-13-fomc-boj-dual-hike-week.html" style="color:#0969da"><b>FOMC＋日銀 同週利上げ観測──3シナリオで中立整理</b></a>」公開'},
        {"date": "2026-09-13", "line": '・<b>2026-09-13</b>: ⚠️ 解説「<a href="guide-tse-delisting-criteria.html" style="color:#0969da"><b>上場廃止と監理・整理銘柄</b></a>」公開'},
        {"date": "2026-09-13", "line": '・<b>2026-09-13</b>: 🛡️ 解説「<a href="guide-benchmark-comparison.html" style="color:#0969da"><b>自分の成績は、何と比べれば意味があるのか</b></a>」公開'},
        {"date": "2026-09-12", "line": '・<b>2026-09-12</b>: 📰 解説「<a href="guide-news-2026-09-12-us-cpi-aug-fomc-hike.html" style="color:#0969da"><b>【9/12速報】米8月CPIコア前月比+0.3%予想上振れ──FOMC利上げ確率85%超</b></a>」公開'},
        {"date": "2026-09-12", "line": '・<b>2026-09-12</b>: 🔬 解説「<a href="guide-company-4588-oncolys.html" style="color:#0969da"><b>オンコリスバイオファーマ(4588)を数字で見る</b></a>」公開'},
        {"date": "2026-09-12", "line": '・<b>2026-09-12</b>: 🕒 解説「<a href="guide-tse-trading-hours-close.html" style="color:#0969da"><b>立会時間と終値の決め方</b></a>」公開'},
        {"date": "2026-09-12", "line": '・<b>2026-09-12</b>: 🛡️ 解説「<a href="guide-volatility-vs-risk.html" style="color:#0969da"><b>値動きの荒さと損失は別概念</b></a>」公開'},
        {"date": "2026-09-12", "line": '・<b>2026-09-12</b>: 🧪 解説「<a href="guide-signal-lab-096.html" style="color:#0969da"><b>上昇×RSI売られすぎIS/FWD比較</b></a>」公開'},
        {"date": "2026-09-11", "line": '・<b>2026-09-11</b>: 📰 解説「<a href="guide-news-2026-09-11-nikkei-drop-oil-rate-stagflation.html" style="color:#0969da"><b>【9/11】日経平均1,260円安──原油104ドル・長期金利5%目前のスタグフレーション懸念を中立整理</b></a>」公開'},
        {"date": "2026-09-11", "line": '・<b>2026-09-11</b>: ⚖️ 解説「<a href="guide-tse-special-quote.html" style="color:#0969da"><b>特別気配と板寄せとは</b></a>」公開'},
        {"date": "2026-09-11", "line": '・<b>2026-09-11</b>: 🧠 解説「<a href="guide-survivorship-bias.html" style="color:#0969da"><b>消えたものは、平均に入っていない</b></a>」公開'},
        {"date": "2026-09-11", "line": '・<b>2026-09-11</b>: 🧪 解説「<a href="guide-signal-lab-095.html" style="color:#0969da"><b>RSI売られすぎ逆張り #95｜9月37%失速・昇格ストライク失効</b></a>」公開'},
        {"date": "2026-09-10", "line": '・<b>2026-09-10</b>: 📰 解説「<a href="guide-news-2026-09-10-us10y-yield-peak-fomc-boj.html" style="color:#0969da"><b>【9/10】米10年債利回り4.85%台・ブレント原油100ドル突破</b></a>」公開'},
        {"date": "2026-09-10", "line": '・<b>2026-09-10</b>: 🗳 解説「<a href="guide-tse-shareholder-voting.html" style="color:#0969da"><b>株主総会と議決権行使</b></a>」公開'},
        {"date": "2026-09-10", "line": '・<b>2026-09-10</b>: 💰 解説「<a href="guide-odd-lot-investing.html" style="color:#0969da"><b>単元未満株は何を引き換えに買いやすくなっているのか</b></a>」公開'},
        {"date": "2026-09-10", "line": '・<b>2026-09-10</b>: 🧪 解説「<a href="guide-signal-lab-094.html" style="color:#0969da"><b>上昇×逆張り N=295｜RSI63% vs BB43%</b></a>」公開'},
        {"date": "2026-09-09", "line": '・<b>2026-09-09</b>: 📰 解説「<a href="guide-news-2026-09-09-oil-surge-houthi-saudi.html" style="color:#0969da"><b>【9/9】フーシ派がサウジ石油施設攻撃──WTI原油94.73ドル急騰</b></a>」公開'},
        {"date": "2026-09-09", "line": '・<b>2026-09-09</b>: 🔢 解説「<a href="guide-tse-trading-unit.html" style="color:#0969da"><b>単元株制度とは｜なぜ100株区切りなのか</b></a>」公開'},
        {"date": "2026-09-09", "line": '・<b>2026-09-09</b>: 🧠 解説「<a href="guide-confirmation-bias.html" style="color:#0969da"><b>調べれば調べるほど、自信だけが増えていく——確証バイアスの正体と外し方</b></a>」公開'},
        {"date": "2026-09-09", "line": '・<b>2026-09-09</b>: 🧪 解説「<a href="guide-signal-lab-093.html" style="color:#0969da"><b>#93 RSI 64% vs BB 43%——上昇トレンド逆張りロングで二極化が深まった理由</b></a>」公開'},
        {"date": "2026-09-08", "line": '・<b>2026-09-08</b>: 📰 解説「<a href="guide-news-2026-09-08-japan-wages-boj-hike.html" style="color:#0969da"><b>【9/8】7月名目賃金+4.7%・日銀利上げ観測・日経1,130円安</b></a>」公開'},
        {"date": "2026-09-08", "line": '・<b>2026-09-08</b>: 💸 解説「<a href="guide-tse-negative-interest.html" style="color:#0969da"><b>逆日歩（品貸料）とは</b></a>」公開'},
        {"date": "2026-09-08", "line": '・<b>2026-09-08</b>: 🛡️ 解説「<a href="guide-cash-allocation.html" style="color:#0969da"><b>現金を残しておくことは、機会損失ではない</b></a>」公開'},
        {"date": "2026-09-08", "line": '・<b>2026-09-08</b>: 🧪 解説「<a href="guide-signal-lab-092.html" style="color:#0969da"><b>#92 ps=1×ds=1 同日交差——rsi_os 昇格接近・上昇トレンド逆張り降格警戒</b></a>」公開'},
        {"date": "2026-09-07", "line": '・<b>2026-09-07</b>: 📰 解説「<a href="guide-news-2026-09-07-nikkei-semiconductor-ai-rally.html" style="color:#0969da"><b>【9/7】日経1,378円高・半導体株全面高</b></a>」公開'},
        {"date": "2026-09-07", "line": '・<b>2026-09-07</b>: 🤝 解説「<a href="guide-tse-share-lending.html" style="color:#0969da"><b>貸株サービスのしくみ</b></a>」公開'},
        {"date": "2026-09-07", "line": '・<b>2026-09-07</b>: 💰 解説「<a href="guide-equity-offering.html" style="color:#0969da"><b>会社がお金を集めると、なぜ株価が下がるのか</b></a>」公開'},
        {"date": "2026-09-07", "line": '・<b>2026-09-07</b>: 🧪 解説「<a href="guide-signal-lab-091.html" style="color:#0969da"><b>定点観測 #91：RSI逆張り買いCI下限が再びプラス・昇格ストライク1保持中</b></a>」公開'},
        {"date": "2026-09-06", "line": '・<b>2026-09-06</b>: 📰 解説「<a href="guide-news-2026-09-06-weekly-events-gdp-cpi-sq-fomc-boj.html" style="color:#0969da"><b>来週5大イベント──GDP改定値・米CPI+メジャーSQ・FOMC・BOJ</b></a>」公開'},
        {"date": "2026-09-06", "line": '・<b>2026-09-06</b>: 🏛 解説「<a href="guide-tse-market-segments.html" style="color:#0969da"><b>東証の市場区分（プライム/スタンダード/グロース）</b></a>」公開'},
        {"date": "2026-09-06", "line": '・<b>2026-09-06</b>: 🧠 解説「<a href="guide-outcome-bias.html" style="color:#0969da"><b>儲かった判断が、正しい判断とは限らない</b></a>」公開'},
        {"date": "2026-09-05", "line": '・<b>2026-09-05</b>: 📰 解説「<a href="guide-news-2026-09-05-usdjpy-155-gpif-yen-strength.html" style="color:#0969da"><b>ドル円155円台突入とGPIF思惑──今週5円超の円高</b></a>」公開'},
        {"date": "2026-09-05", "line": '・<b>2026-09-05</b>: 🔬 解説「<a href="guide-company-avgo-broadcom.html" style="color:#0969da"><b>Broadcom（AVGO）を数字で見る</b></a>」公開'},
        {"date": "2026-09-05", "line": '・<b>2026-09-05</b>: 📢 解説「<a href="guide-tse-tob.html" style="color:#0969da"><b>株式公開買付け（TOB）とは</b></a>」公開'},
        {"date": "2026-09-05", "line": '・<b>2026-09-05</b>: 📖 解説「<a href="guide-proverb-series-index.html" style="color:#0969da"><b>投資格言から学ぼう 全48回 総目次</b></a>」公開'},
        {"date": "2026-09-05", "line": '・<b>2026-09-05</b>: 🛡️ 解説「<a href="guide-currency-hedge-cost.html" style="color:#0969da"><b>「為替ヘッジあり」のコストと仕組み</b></a>」公開'},
        {"date": "2026-09-05", "line": '・<b>2026-09-05</b>: 🧪 解説「<a href="guide-signal-lab-090.html" style="color:#0969da"><b>RSI売られすぎ逆張り買い N=296追跡</b></a>」公開'},
        {"date": "2026-09-04", "line": '・<b>2026-09-04</b>: 📰 解説「<a href="guide-news-2026-09-04-nfp-22k-fed-rate-cut.html" style="color:#0969da"><b>米8月雇用統計2.2万人──9月FOMC利下げ観測が急速に高まる</b></a>」公開'},
        {"date": "2026-09-04", "line": '・<b>2026-09-04</b>: 📏 解説「<a href="guide-tse-tick-size.html" style="color:#0969da"><b>呼値の単位（ティックサイズ）とは</b></a>」公開'},
        {"date": "2026-09-04", "line": '・<b>2026-09-04</b>: ⏱ 解説「<a href="guide-proverb-time-in-the-market.html" style="color:#0969da"><b>相場に居続けた時間は、当てにいく技術に勝ることがある</b></a>」公開'},
        {"date": "2026-09-04", "line": '・<b>2026-09-04</b>: 🧠 解説「<a href="guide-anchoring-price.html" style="color:#0969da"><b>自分が買った値段を、相場は知らない</b></a>」公開'},
        {"date": "2026-09-04", "line": '・<b>2026-09-04</b>: 🧪 解説「<a href="guide-signal-lab-089.html" style="color:#0969da"><b>AIシグナル研究日誌 #89 RSI逆張り FWD N=287 CI全域プラス確認</b></a>」公開'},
        {"date": "2026-09-03", "line": '・<b>2026-09-03</b>: 📰 解説「<a href="guide-news-2026-09-03-yen-crosses-fall-bull-bear-factors.html" style="color:#0969da"><b>【9/3】クロス円が一斉安──下げた理由と「下げる材料・上げる材料」</b></a>」公開'},
        {"date": "2026-09-03", "line": '・<b>2026-09-03</b>: 📰 解説「<a href="guide-news-2026-09-03-boj-takata-nimble-hike-adp-miss-usdjpy-drop.html" style="color:#0969da"><b>日銀高田委員「利上げ新局面」＋米ADP下振れでドル円急落</b></a>」公開'},
        {"date": "2026-09-03", "line": '・<b>2026-09-03</b>: 🛑 解説「<a href="guide-tse-price-limits.html" style="color:#0969da"><b>値幅制限（ストップ高・ストップ安）とは</b></a>」公開'},
        {"date": "2026-09-03", "line": '・<b>2026-09-03</b>: 🏢 解説「<a href="guide-scam-real-estate-yield-pitch.html" style="color:#0969da"><b>「利回り保証」不動産・事業勧誘の手口</b></a>」公開'},
        {"date": "2026-09-03", "line": '・<b>2026-09-03</b>: 🔁 解説「<a href="guide-proverb-this-time-is-different.html" style="color:#0969da"><b>「今回は違う」は、いちばん高くつく言葉</b></a>」公開'},
        {"date": "2026-09-03", "line": '・<b>2026-09-03</b>: 💰 解説「<a href="guide-bid-ask-spread.html" style="color:#0969da"><b>手数料0円でも引かれているもの</b></a>」公開'},
        {"date": "2026-09-03", "line": '・<b>2026-09-03</b>: 🧪 解説「<a href="guide-signal-lab-088.html" style="color:#0969da"><b>AIシグナル研究日誌 #88｜RSI売られすぎ逆張り買い FWD N=276 — 4H足65%が1H足46%を引き離す時間足二極化</b></a>」公開'},
        {"date": "2026-09-02", "line": '・<b>2026-09-02</b>: 🛡️ 解説「<a href="guide-scam-recovery-scam.html" style="color:#0969da"><b>被害回復詐欺（二次被害）「取り戻します」詐欺の見分け方</b></a>」公開'},
        {"date": "2026-09-02", "line": '・<b>2026-09-02</b>: 🪙 解説「<a href="guide-scam-crypto-scam.html" style="color:#0969da"><b>暗号資産詐欺「偽取引所・ICO・ウォレット詐欺」の4類型</b></a>」公開'},
        {"date": "2026-09-02", "line": '・<b>2026-09-02</b>: 🎓 解説「<a href="guide-scam-investment-seminar.html" style="color:#0969da"><b>投資塾・高額情報商材「無料→有料の階段」</b></a>」公開'},
        {"date": "2026-09-02", "line": '・<b>2026-09-02</b>: 📰 解説「<a href="guide-news-2026-09-02-sb-energy-ipo-softbank-ai-infrastructure.html" style="color:#0969da"><b>【9/2】SB Energy IPO申請──AI電力インフラの論点整理</b></a>」公開'},
        {"date": "2026-09-02", "line": '・<b>2026-09-02</b>: 📄 解説「<a href="guide-tse-timely-disclosure.html" style="color:#0969da"><b>適時開示（TDnet）とは？ 個人投資家が一次情報を自分で読む方法</b></a>」公開'},
        {"date": "2026-09-02", "line": '・<b>2026-09-02</b>: 💬 解説「<a href="guide-scam-line-group-guru.html" style="color:#0969da"><b>「元機関投資家」を名乗るSNS投資グループの手口</b></a>」公開'},
        {"date": "2026-09-02", "line": '・<b>2026-09-02</b>: 🔎 解説「<a href="guide-proverb-know-what-you-own.html" style="color:#0969da"><b>自分が何を持ち、なぜ持っているかを知れ</b></a>」公開'},
        {"date": "2026-09-02", "line": '・<b>2026-09-02</b>: 🧪 解説「<a href="guide-signal-lab-087.html" style="color:#0969da"><b>#087 上昇×逆張り昇格仮説の8月成績（前向き268件）</b></a>」公開'},
        {"date": "2026-09-01", "line": '・<b>2026-09-01</b>: 🔬 解説「<a href="guide-company-aapl-apple.html" style="color:#0969da"><b>Apple（AAPL）を数字で見る</b></a>」公開'},
        {"date": "2026-09-01", "line": '・<b>2026-09-01</b>: 📰 解説「<a href="guide-news-2026-09-01-japan-jgb-yield-3-percent-30year-high.html" style="color:#0969da"><b>【9/1】日本の長期金利が30年ぶりに3%突破</b></a>」公開'},
        {"date": "2026-09-01", "line": '・<b>2026-09-01</b>: 🎣 解説「<a href="guide-scam-phishing-account-takeover.html" style="color:#0969da"><b>証券口座の乗っ取り（フィッシング→不正取引）</b></a>」公開'},
        {"date": "2026-09-01", "line": '・<b>2026-09-01</b>: 💸 解説「<a href="guide-proverb-markets-irrational-solvent.html" style="color:#0969da"><b>市場はあなたの資金が尽きるまで不合理でいられる</b></a>」公開'},
        {"date": "2026-09-01", "line": '・<b>2026-09-01</b>: 💰 解説「<a href="guide-index-vs-active.html" style="color:#0969da"><b>「平均でいい」と「平均に勝ちたい」は何が違うのか</b></a>」公開'},
        {"date": "2026-09-01", "line": '・<b>2026-09-01</b>: 🧪 解説「<a href="guide-signal-lab-086.html" style="color:#0969da"><b>売られすぎ反発(rsi_oversold_bounce)の足種二極化——4H足CI下限52%超・1H足は無エッジ #86</b></a>」公開'},
        {"date": "2026-08-31", "line": '・<b>2026-08-31</b>: 📰 解説「<a href="guide-news-2026-08-31-us-iran-larak-island-hormuz-oil.html" style="color:#0969da"><b>米軍がイランLarak島を攻撃、原油+2.8%急伸（8/31）</b></a>」公開'},
        {"date": "2026-08-31", "line": '・<b>2026-08-31</b>: 🛡️ 解説「<a href="guide-rebalancing.html" style="color:#0969da"><b>何もしていないのに、リスクだけが増えている——リバランスの仕組み</b></a>」公開'},
        {"date": "2026-08-31", "line": '・<b>2026-08-31</b>: 🧪 解説「<a href="guide-signal-lab-085.html" style="color:#0969da"><b>RSI売られすぎ×上昇×ロング 前向きN=21追跡（#68後継）</b></a>」公開'},
        {"date": "2026-08-30", "line": '・<b>2026-08-30</b>: 📰 解説「<a href="guide-news-2026-08-30-canada-us-trade-war-tariffs.html" style="color:#0969da"><b>【8/30】米加「50%関税報復合戦」全面衝突</b></a>」公開'},
        {"date": "2026-08-30", "line": '・<b>2026-08-30</b>: 💰 解説「<a href="guide-shareholder-benefits.html" style="color:#0969da"><b>株主優待は、利回りで比べると見誤る</b></a>」公開'},
        {"date": "2026-08-30", "line": '・<b>2026-08-30</b>: 🧪 解説「<a href="guide-signal-lab-084.html" style="color:#0969da"><b>上昇配置ロングが降格確定——前向きN=582でCI下限2回連続ゼロ割れ</b></a>」公開'},
        {"date": "2026-08-29", "line": '・<b>2026-08-29</b>: 📰 解説「<a href="guide-news-2026-08-29-warsh-jackson-hole-fed-september-rate-hike.html" style="color:#0969da"><b>ウォーシュFRB議長JH講演：9月利上げ確率57%急上昇</b></a>」公開'},
        {"date": "2026-08-29", "line": '・<b>2026-08-29</b>: 🧪 解説「<a href="guide-signal-lab-083.html" style="color:#0969da"><b>#83 上昇×逆張り 降格確定：BB主体77%が引き下げ、RSIは健在</b></a>」公開'},
        {"date": "2026-08-28", "line": '・<b>2026-08-28</b>: 📰 解説「<a href="guide-news-2026-08-28-tokyo-cpi-boj-september-hike.html" style="color:#0969da"><b>東京CPI8月コアコア2%到達・BOJ9月利上げ確率80%台</b></a>」公開'},
        {"date": "2026-08-28", "line": '・<b>2026-08-28</b>: 🧪 解説「<a href="guide-signal-lab-082.html" style="color:#0969da"><b>#082 RSI逆張り買い 4H vs 1H 時間足二極化（FWD N=250）</b></a>」公開'},
        {"date": "2026-08-27", "line": '・<b>2026-08-27</b>: 📰 解説「<a href="guide-news-2026-08-27-nvidia-q2-fy2027-earnings-results.html" style="color:#0969da"><b>エヌビディアQ2決算確報：6.2B・FY2028成長率70%予告</b></a>」公開'},
        {"date": "2026-08-27", "line": '・<b>2026-08-27</b>: 🧠 解説「<a href="guide-trade-journal.html" style="color:#0969da"><b>記録をつけると、なぜ判断が変わるのか</b></a>」公開'},
        {"date": "2026-08-27", "line": '・<b>2026-08-27</b>: 🧪 解説「<a href="guide-signal-lab-081.html" style="color:#0969da"><b>#081 日足ショート22.6% vs 逆張り買い77.8%——55pp方向非対称の定点観測</b></a>」公開'},
        {"date": "2026-08-26", "line": '・<b>2026-08-26</b>: 📰 解説「<a href="guide-news-2026-08-26-moderna-mrna-cancer-vaccine-phase3.html" style="color:#0969da"><b>mRNAがんワクチン、人類初の第3相成功──Moderna×Merckのメラノーマ試験</b></a>」公開'},
        {"date": "2026-08-26", "line": '・<b>2026-08-26</b>: 🧠 解説「<a href="guide-regret-aversion.html" style="color:#0969da"><b>後悔回避バイアス：「買えない・売れない」正体</b></a>」公開'},
        {"date": "2026-08-26", "line": '・<b>2026-08-26</b>: 🧪 解説「<a href="guide-signal-lab-080.html" style="color:#0969da"><b>日足逆張り買い71.4%——1H・4Hとの27pp差をグループ別に解剖</b></a>」公開'},
        {"date": "2026-08-25", "line": '・<b>2026-08-25</b>: 🧪 解説「<a href="guide-signal-lab-079.html" style="color:#0969da"><b>日足の逆張り買いは71.4%——ただし20年リプレイでは期待値マイナス</b></a>」公開'},
        {"date": "2026-08-25", "line": '・<b>2026-08-25</b>: 📰 解説「<a href="guide-news-2026-08-25-druckenmiller-bond-buyback-warning.html" style="color:#0969da"><b>ドラッケンミラー、財務省の国債バイバックを「失策」と批判</b></a>」公開'},
        {"date": "2026-08-25", "line": '・<b>2026-08-25</b>: 🧾 解説「<a href="guide-proverb-ri-wa-moto-ni-ari.html" style="color:#0969da"><b>利は元にあり</b></a>」公開'},
        {"date": "2026-08-25", "line": '・<b>2026-08-25</b>: 💰 解説「<a href="guide-market-cap-float.html" style="color:#0969da"><b>時価総額と浮動株（なぜ小型株は激しく動くのか）</b></a>」公開'},
        {"date": "2026-08-24", "line": '・<b>2026-08-24</b>: 🐖 解説「<a href="guide-proverb-bulls-bears-pigs.html" style="color:#0969da"><b>強気も弱気も儲かるが、豚は屠られる</b></a>」公開'},
        {"date": "2026-08-24", "line": '・<b>2026-08-24</b>: 💰 解説「<a href="guide-settlement-cycle.html" style="color:#0969da"><b>受渡日（T+2）とは何か</b></a>」公開'},
        {"date": "2026-08-24", "line": '・<b>2026-08-24</b>: 🚫 解説「<a href="guide-scam-account-lending.html" style="color:#0969da"><b>口座・名義・携帯の「貸すだけ」</b></a>」公開'},
        {"date": "2026-08-24", "line": '・<b>2026-08-24</b>: 📰 解説「<a href="guide-news-2026-08-24-nvidia-q2-earnings-preview.html" style="color:#0969da"><b>エヌビディアQ2決算（8/26）：AI半導体需要の真の強さを測る重要テスト</b></a>」公開'},
        {"date": "2026-08-24", "line": '・<b>2026-08-24</b>: 🧪 解説「<a href="guide-signal-lab-078.html" style="color:#0969da"><b>RSI売られすぎ逆張り買い FWD N=232 WCI下限46.2%突破・4H足66.7%確立</b></a>」公開'},
        {"date": "2026-08-23", "line": '・<b>2026-08-23</b>: 📡 解説「<a href="guide-proverb-shittara-shimai.html" style="color:#0969da"><b>知ったらしまい</b></a>」公開'},
        {"date": "2026-08-23", "line": '・<b>2026-08-23</b>: 🛡️ 解説「<a href="guide-liquidity-risk.html" style="color:#0969da"><b>流動性リスク（板・スリッページの仕組み）</b></a>」公開'},
        {"date": "2026-08-22", "line": '・<b>2026-08-22</b>: 📰 解説「<a href="guide-news-2026-08-22-jackson-hole-warsh-debut.html" style="color:#0969da"><b>ジャクソンホール2026：ウォーシュ議長就任初講演で9月政策が動く</b></a>」公開'},
        {"date": "2026-08-22", "line": '・<b>2026-08-22</b>: 🌱 解説「<a href="guide-proverb-aho-ni-narite-kai-no-tane.html" style="color:#0969da"><b>野も山も皆一面の弱気なら、阿呆になりて買いのタネ蒔け</b></a>」公開'},
        {"date": "2026-08-22", "line": '・<b>2026-08-22</b>: 🛡️ 解説「<a href="guide-counterparty-risk.html" style="color:#0969da"><b>証券会社が破綻したらどうなるのか｜分別管理と投資者保護の仕組み</b></a>」公開'},
        {"date": "2026-08-22", "line": '・<b>2026-08-22</b>: 🧪 解説「<a href="guide-signal-lab-076.html" style="color:#0969da"><b>ロング回避ゲート2本が前向きで⛔反証——trend=中立・下降×ロングのCI全域プラス確定、金属×ロングは降格</b></a>」公開'},
        {"date": "2026-08-21", "line": '・<b>2026-08-21</b>: 🤖 解説「<a href="guide-scam-deepfake-scam.html" style="color:#0969da"><b>AIディープフェイク型投資詐欺の手口分解</b></a>」公開'},
        {"date": "2026-08-21", "line": '・<b>2026-08-21</b>: 🏷 解説「<a href="guide-proverb-kakaku-to-kachi.html" style="color:#0969da"><b>価格は支払うもの、価値は手に入れるもの</b></a>」公開'},
        {"date": "2026-08-21", "line": '・<b>2026-08-21</b>: 🧠 解説「<a href="guide-sunk-cost.html" style="color:#0969da"><b>塩漬けとサンクコスト（埋没費用）</b></a>」公開'},
        {"date": "2026-08-21", "line": '・<b>2026-08-21</b>: 🧪 解説「<a href="guide-signal-lab-075.html" style="color:#0969da"><b>上昇×逆張り買い FWD後期解剖——BB後期全域マイナス確定・指数後期全域マイナス確定・RSI65%全域プラス継続</b></a>」公開'},
        {"date": "2026-08-20", "line": '・<b>2026-08-20</b>: 📰 解説「<a href="guide-news-2026-08-20-treasury-buyback-bessent-yield.html" style="color:#0969da"><b>米財務省が長期国債買い戻しを2倍に拡大──「ベッセント・プット」は19年ぶり高金利を抑制できるか？</b></a>」公開'},
        {"date": "2026-08-20", "line": '・<b>2026-08-20</b>: 🗳 解説「<a href="guide-proverb-bijin-toohyou.html" style="color:#0969da"><b>株価は美人投票</b></a>」公開'},
        {"date": "2026-08-20", "line": '・<b>2026-08-20</b>: 💰 解説「<a href="guide-market-hours.html" style="color:#0969da"><b>取引時間の話｜東京・ロンドン・NYと動きやすい時間帯</b></a>」公開'},
        {"date": "2026-08-20", "line": '・<b>2026-08-20</b>: 🧪 解説「<a href="guide-signal-lab-074.html" style="color:#0969da"><b>RSI売られすぎ×4H足——1H足との25pp差</b></a>」公開'},
        {"date": "2026-08-18", "line": '・<b>2026-08-18</b>: 🧪 解説「<a href="guide-signal-lab-072.html" style="color:#0969da"><b>「下降トレンドは損益分岐割れ」が⛔反証確定——前向きN=571で転換</b></a>」公開'},
        {"date": "2026-08-19", "line": '・<b>2026-08-19</b>: 📰 解説「<a href="guide-news-2026-08-19-30yr-treasury-yield-19yr-high.html" style="color:#0969da"><b>30年米国債5.33%：19年ぶり高水準が示す3つの構造変化</b></a>」公開'},
        {"date": "2026-08-19", "line": '・<b>2026-08-19</b>: 🌳 解説「<a href="guide-proverb-shinbo-suru-ki.html" style="color:#0969da"><b>辛抱する木に金がなる</b></a>」公開'},
        {"date": "2026-08-19", "line": '・<b>2026-08-19</b>: 💰 解説「<a href="guide-reit-basics.html" style="color:#0969da"><b>REITの仕組みをわかりやすく解説</b></a>」公開'},
        {"date": "2026-08-19", "line": '・<b>2026-08-19</b>: 🧪 解説「<a href="guide-signal-lab-073.html" style="color:#0969da"><b>上昇×逆張り買いN=205 指数33%vs JPY57%の二極化</b></a>」公開'},
        {"date": "2026-08-18", "line": '・<b>2026-08-18</b>: 📰 解説「<a href="guide-news-2026-08-18-iran-hormuz-ceasefire-expired-oil.html" style="color:#0969da"><b>【8/18】米イラン停戦期限切れ、ホルムズ海峡で船舶攻撃──ブレント0台</b></a>」公開'},
        {"date": "2026-08-18", "line": '・<b>2026-08-18</b>: 📜 解説「<a href="guide-proverb-rekishi-wa-in-wo-fumu.html" style="color:#0969da"><b>歴史は繰り返さないが韻を踏む</b></a>」公開'},
        {"date": "2026-08-18", "line": '・<b>2026-08-18</b>: 💰 解説「<a href="guide-ipo-basics.html" style="color:#0969da"><b>IPO（新規上場）の仕組み</b></a>」公開'},
        {"date": "2026-08-17", "line": '・<b>2026-08-17</b>: 📰 解説「<a href="guide-news-2026-08-17-walmart-target-homedepot-consumer-test.html" style="color:#0969da"><b>【8/17】今週ウォール街は消費者の真実週間──Walmart・Home Depot・Target三決算＋FOMC議事録で答えが出る</b></a>」公開'},
        {"date": "2026-08-17", "line": '・<b>2026-08-17</b>: 🎭 解説「<a href="guide-scam-pre-ipo-stock.html" style="color:#0969da"><b>未公開株・私募社債「劇場型詐欺」の手口</b></a>」公開'},
        {"date": "2026-08-17", "line": '・<b>2026-08-17</b>: 🔍 解説「<a href="guide-proverb-tooku-wa-sakeyo.html" style="color:#0969da"><b>遠くのものは避けよ</b></a>」公開'},
        {"date": "2026-08-17", "line": '・<b>2026-08-17</b>: 🛡️ 解説「<a href="guide-correlation-risk.html" style="color:#0969da"><b>見えない集中投資リスク（相関リスク）</b></a>」公開'},
        {"date": "2026-08-14", "line": '・<b>2026-08-14</b>: 💔 解説「<a href="guide-scam-romance-invest.html" style="color:#0969da"><b>SNS型ロマンス詐欺——恋愛感情×投資誘導の手口を段階分解</b></a>」公開'},
        {"date": "2026-08-16", "line": '・<b>2026-08-16</b>: 🧪 解説「<a href="guide-signal-lab-071.html" style="color:#0969da"><b>S/R壁あり×ショート FWD崩落——IS 58.5%→33.8%、後半22.0%と⛔反証接近</b></a>」公開'},
        {"date": "2026-08-16", "line": '・<b>2026-08-16</b>: 📰 解説「<a href="guide-news-2026-08-16-fomc-july-dissents-jackson-hole.html" style="color:#0969da"><b>【8/16】FRBの7月FOMC「3人反対票」とジャクソンホールへの論点を中立整理</b></a>」公開'},
        {"date": "2026-08-16", "line": '・<b>2026-08-16</b>: 🎪 解説「<a href="guide-scam-ponzi-scheme.html" style="color:#0969da"><b>ポンジ・スキームの見抜き方</b></a>」公開'},
        {"date": "2026-08-16", "line": '・<b>2026-08-16</b>: 🌅 解説「<a href="guide-proverb-soba-wa-asu-mo-aru.html" style="color:#0969da"><b>相場は明日もある</b></a>」公開'},
        {"date": "2026-08-16", "line": '・<b>2026-08-16</b>: 💰 解説「<a href="guide-commodity-basics.html" style="color:#0969da"><b>コモディティの基礎｜金・原油はなぜ動くのか</b></a>」公開'},
        {"date": "2026-08-15", "line": '・<b>2026-08-15</b>: 📰 解説「<a href="guide-news-2026-08-15-sp500-7800-record-consumer-data.html" style="color:#0969da"><b>【8/15】S&P500史上初7,816高値→消費データ急悪化で反落</b></a>」公開'},
        {"date": "2026-08-15", "line": '・<b>2026-08-15</b>: 🌐 解説「<a href="guide-scam-unregistered-broker.html" style="color:#0969da"><b>海外無登録業者の出金拒否（FX・バイナリー）</b></a>」公開'},
        {"date": "2026-08-15", "line": '・<b>2026-08-15</b>: 🌡 解説「<a href="guide-proverb-greedy-when-fearful.html" style="color:#0969da"><b>他人が貪欲なときに恐れ、他人が恐れるときに貪欲であれ</b></a>」公開'},
        {"date": "2026-08-15", "line": '・<b>2026-08-15</b>: 💰 解説「<a href="guide-margin-trading.html" style="color:#0969da"><b>信用取引の基礎（制度/一般・逆日歩・追証）</b></a>」公開'},
        {"date": "2026-08-15", "line": '・<b>2026-08-15</b>: 🧪 解説「<a href="guide-signal-lab-070.html" style="color:#0969da"><b>上昇×逆張り買い 前向きN=187 昇格継続——RSI 74% vs BB 45% 二極化 #070</b></a>」公開'},
        {"date": "2026-08-14", "line": '・<b>2026-08-14</b>: 📰 解説「<a href="guide-news-2026-08-14-applied-materials-q3-ai-demand.html" style="color:#0969da"><b>【8/14】AMAT Q3記録決算・AIが「前例のない需要」で日経4日続伸</b></a>」公開'},
        {"date": "2026-08-14", "line": '・<b>2026-08-14</b>: ⚖️ 解説「<a href="guide-proverb-songiri-hayaku-ri-nobase.html" style="color:#0969da"><b>損切りは早く、利は伸ばせ</b></a>」公開'},
        {"date": "2026-08-14", "line": '・<b>2026-08-14</b>: 🧪 解説「<a href="guide-signal-lab-069.html" style="color:#0969da"><b>RSI売られすぎ逆張り買い FWD N=179・4H足67.3%・昇格接近</b></a>」公開'},
        {"date": "2026-08-13", "line": '・<b>2026-08-13</b>: 📰 解説「<a href="guide-news-2026-08-13-us-cpi-topix-record.html" style="color:#0969da"><b>【8/13】米7月CPI・コア5年ぶり低水準でTOPIX最高値</b></a>」公開'},
        {"date": "2026-08-13", "line": '・<b>2026-08-13</b>: 📱 解説「<a href="guide-scam-sns-celebrity-ad.html" style="color:#0969da"><b>SNS型投資詐欺——著名人なりすまし広告の手口を5段階で分解</b></a>」公開'},
        {"date": "2026-08-13", "line": '・<b>2026-08-13</b>: 🧪 解説「<a href="guide-signal-lab-068.html" style="color:#0969da"><b>研究日誌 #68｜RSI売られすぎ×上昇トレンド ロング76.9%——方向非対称54ppと4H足の優位</b></a>」公開'},
        {"date": "2026-08-09", "line": '・<b>2026-08-09</b>: 🧪 解説「<a href="guide-signal-lab-065.html" style="color:#0969da"><b>もみあい×ショート FWD N=157 全域マイナス確定</b></a>」公開'},
        {"date": "2026-08-12", "line": '・<b>2026-08-12</b>: 🧪 解説「<a href="guide-signal-lab-067.html" style="color:#0969da"><b>RSI売られすぎ逆張り買い 前向きN=178 CI下限ゼロ到達</b></a>」公開'},
        {"date": "2026-08-11", "line": '・<b>2026-08-11</b>: 📰 解説「<a href="guide-news-2026-08-11-gold-4430-central-bank-cpi-eve.html" style="color:#0969da"><b>【8/11】金（ゴールド）,430突破・2カ月ぶり高値</b></a>」公開'},
        {"date": "2026-08-10", "line": '・<b>2026-08-10</b>: 📰 解説「<a href="guide-news-2026-08-10-nikkei-surge-ai-semis-cpi-week.html" style="color:#0969da"><b>【8/10】日経平均1363円高で66,970円・AI半導体主導、今週はCPI週</b></a>」公開'},
        {"date": "2026-08-10", "line": '・<b>2026-08-10</b>: 🧪 解説「<a href="guide-signal-lab-066.html" style="color:#0969da"><b>下降トレンド gate FWD N=519 でCI下限プラス到達</b></a>」公開'},
        {"date": "2026-08-09", "line": '・<b>2026-08-09</b>: 📰 解説「<a href="guide-news-2026-08-09-trump-polysilicon-tariff-solar-chips.html" style="color:#0969da"><b>【8/9】ポリシリコンに15%関税＋最低輸入価格──AI・太陽光サプライチェーン再編を中立整理</b></a>」公開'},
        {"date": "2026-08-08", "line": '・<b>2026-08-08</b>: 📰 解説「<a href="guide-news-2026-08-08-us-jobs-shock-sp500-record.html" style="color:#0969da"><b>【8/8】米7月雇用統計-2.3万人の衝撃──S&P500最高値・「悪いニュースは良いニュース」の逆説</b></a>」公開'},
        {"date": "2026-08-08", "line": '・<b>2026-08-08</b>: 🧪 解説「<a href="guide-signal-lab-064.html" style="color:#0969da"><b>金属ロングgate 降格候補確認 FWD N=177</b></a>」公開'},
        {"date": "2026-08-07", "line": '・<b>2026-08-07</b>: 📰 解説「<a href="guide-news-2026-08-07-iran-hormuz-draft-oil-surge.html" style="color:#0969da"><b>【8/7】イランがホルムズ通行制限草案を公表──ブレント原油+3.8%急反発</b></a>」公開'},
        {"date": "2026-08-07", "line": '・<b>2026-08-07</b>: 🧪 解説「<a href="guide-signal-lab-063.html" style="color:#0969da"><b>RSI売られすぎ逆張り——グループ格差解剖（全301件）</b></a>」公開'},
        {"date": "2026-08-06", "line": '・<b>2026-08-06</b>: 🎓 解説「<a href="guide-elliott-wave.html" style="color:#0969da"><b>エリオット波動を5資産15年で機械検証</b></a>」公開'},
        {"date": "2026-08-06", "line": '・<b>2026-08-06</b>: 📰 解説「<a href="guide-news-2026-08-06-spacex-lockup-expiry.html" style="color:#0969da"><b>SpaceXロックアップ解除──9億株・23B規模の供給ショック</b></a>」公開'},
        {"date": "2026-08-06", "line": '・<b>2026-08-06</b>: 🧪 解説「<a href="guide-signal-lab-062.html" style="color:#0969da"><b>研究日誌 #62：上昇×押し目買いが昇格——RSI vs BB の勝率乖離</b></a>」公開'},
        {"date": "2026-08-05", "line": '・<b>2026-08-05</b>: 📰 解説「<a href="guide-news-2026-08-05-nikkei-rally-ai-semis-ibiden.html" style="color:#0969da"><b>日経+2342円・AI半導体ラリー復活──Palantir好決算でSOX急騰</b></a>」公開'},
        {"date": "2026-08-05", "line": '・<b>2026-08-05</b>: ⚡ 解説「<a href="guide-proverb-inazuma-kagayaku-shunkan.html" style="color:#0969da"><b>稲妻が輝く瞬間に市場に居よ</b></a>」公開'},
        {"date": "2026-08-05", "line": '・<b>2026-08-05</b>: 🧠 解説「<a href="guide-sns-information-literacy.html" style="color:#0969da"><b>SNSの投資情報との付き合い方（生存者バイアス・切り取り）</b></a>」公開'},
        {"date": "2026-08-05", "line": '・<b>2026-08-05</b>: 🧪 解説「<a href="guide-signal-lab-061.html" style="color:#0969da"><b>もみあい×ショート CI全域マイナス確定——low_break IS69%→FWD27%崩落解剖</b></a>」公開'},
        {"date": "2026-08-04", "line": '・<b>2026-08-04</b>: 📰 解説「<a href="guide-news-2026-08-04-trump-iran-talks-oil-crash.html" style="color:#0969da"><b>【8/4】トランプ・イラン交渉情報錯綜、原油WTI -6%急落</b></a>」公開'},
        {"date": "2026-08-04", "line": '・<b>2026-08-04</b>: 🏦 解説「<a href="guide-proverb-dont-fight-the-fed.html" style="color:#0969da"><b>FRBには逆らうな</b></a>」公開'},
        {"date": "2026-08-04", "line": '・<b>2026-08-04</b>: 💰 解説「<a href="guide-stock-split-buyback.html" style="color:#0969da"><b>株式分割と自社株買いの仕組み</b></a>」公開'},
        {"date": "2026-08-04", "line": '・<b>2026-08-04</b>: 🧪 解説「<a href="guide-signal-lab-060.html" style="color:#0969da"><b>reversalL⛔反証 N=415確認——下降IS→FWD劇的逆転とRSI二極化</b></a>」公開'},
        {"date": "2026-08-03", "line": '・<b>2026-08-03</b>: 📰 解説「<a href="guide-news-2026-08-03-yen-intervention-confirmed.html" style="color:#0969da"><b>【8/3】日米協調介入を正式確認・追加介入も辞さず──円急騰155円台の影響を中立整理</b></a>」公開'},
        {"date": "2026-08-03", "line": '・<b>2026-08-03</b>: 🤝 解説「<a href="guide-proverb-trend-is-your-friend.html" style="color:#0969da"><b>トレンドは友（Trend is your friend）</b></a>」公開'},
        {"date": "2026-08-03", "line": '・<b>2026-08-03</b>: 💰 解説「<a href="guide-market-participants.html" style="color:#0969da"><b>誰が相場を動かしているのか｜投資部門別売買動向の見方</b></a>」公開'},
        {"date": "2026-08-03", "line": '・<b>2026-08-03</b>: 💴 解説「<a href="guide-jpy-coordinated-intervention-2026-08.html" style="color:#0969da"><b>日米の円買い協調介入と報じられる──15年ぶりと28年ぶりの違い</b></a>」公開'},
        {"date": "2026-08-03", "line": '・<b>2026-08-03</b>: 🧪 解説「<a href="guide-signal-lab-059.html" style="color:#0969da"><b>もみあい×ショート 前向きN=141 CI上限ゼロ接触</b></a>」公開'},
        {"date": "2026-08-02", "line": '・<b>2026-08-02</b>: 📰 解説「<a href="guide-news-2026-08-02-apple-q3-earnings-drop.html" style="color:#0969da"><b>Apple Q3「記録的好決算」も株価-7.35%急落──ガイダンス大幅ミスと5要因を整理</b></a>」公開'},
        {"date": "2026-08-02", "line": '・<b>2026-08-02</b>: ⏰ 解説「<a href="guide-proverb-kabu-yori-toki.html" style="color:#0969da"><b>株を買うより時を買え</b></a>」公開'},
        {"date": "2026-08-02", "line": '・<b>2026-08-02</b>: 🧪 解説「<a href="guide-signal-lab-058.html" style="color:#0969da"><b>金属ロングgate N=156フォローアップ——後半48.6%に反転・ゲート条件CI上限崩壊</b></a>」公開'},
        {"date": "2026-08-01", "line": '・<b>2026-08-01</b>: 📰 解説「<a href="guide-news-2026-08-01-amazon-aws-boj-yen-gdp.html" style="color:#0969da"><b>【8/1】Amazon AWS+37%・日銀8-1据え置き・日米介入でドル円5円急落×GDP1.5%下振れ</b></a>」公開'},
        {"date": "2026-08-01", "line": '・<b>2026-08-01</b>: 💾 解説「<a href="guide-kioxia-2026q1-earnings.html" style="color:#0969da"><b>キオクシア 4-6月期決算を中立整理</b></a>」公開'},
        {"date": "2026-08-01", "line": '・<b>2026-08-01</b>: 🪁 解説「<a href="guide-proverb-soba-no-kane-tako-no-ito.html" style="color:#0969da"><b>相場の金と凧の糸は出し切るな</b></a>」公開'},
        {"date": "2026-08-01", "line": '・<b>2026-08-01</b>: 🧠 解説「<a href="guide-overconfidence.html" style="color:#0969da"><b>連勝のあとが一番危ない｜小サンプルの罠と過信バイアス</b></a>」公開'},
        {"date": "2026-08-01", "line": '・<b>2026-08-01</b>: 🧪 解説「<a href="guide-signal-lab-057.html" style="color:#0969da"><b>ニュース注目度と勝率——指数群でnews=0が54.1%・news=3+が41.5%（12.6pp差）</b></a>」公開'},
        {"date": "2026-07-31", "line": '・<b>2026-07-31</b>: 🌫 解説「<a href="guide-proverb-kansan-ni-uri-nashi.html" style="color:#0969da"><b>閑散に売りなし</b></a>」公開'},
        {"date": "2026-07-31", "line": '・<b>2026-07-31</b>: 🛡️ 解説「<a href="guide-overnight-gap-risk.html" style="color:#0969da"><b>持ち越しリスクと週末ギャップ</b></a>」公開'},
        {"date": "2026-07-31", "line": '・<b>2026-07-31</b>: 🧪 解説「<a href="guide-signal-lab-056.html" style="color:#0969da"><b>日足ロングのシグナル二極化——BB下限タッチ+1.125R vs BB上限ブレイク-1.250R</b></a>」公開'},
        {"date": "2026-07-31", "line": '・<b>2026-07-31</b>: 📰 解説「<a href="guide-news-2026-07-31-yen-surge-intervention-check.html" style="color:#0969da"><b>ドル円が1時間で4円超の急落──「介入観測」を通貨横断データで検証</b></a>」公開'},
        {"date": "2026-07-30", "line": '・<b>2026-07-30</b>: 📰 解説「<a href="guide-news-2026-07-30-msft-fomc-result.html" style="color:#0969da"><b>FOMC 9対3分裂据え置き×Microsoft Azure+43%──「5重発火週」答え合わせ</b></a>」公開'},
        {"date": "2026-07-30", "line": '・<b>2026-07-30</b>: 🎯 解説「<a href="guide-proverb-sanwari-kouge.html" style="color:#0969da"><b>三割高下に向かえ</b></a>」公開'},
        {"date": "2026-07-30", "line": '・<b>2026-07-30</b>: 💰 解説「<a href="guide-financial-statements.html" style="color:#0969da"><b>決算書の読み方入門（PL・BS・CFの3表）</b></a>」公開'},
        {"date": "2026-07-30", "line": '・<b>2026-07-30</b>: 🧪 解説「<a href="guide-signal-lab-055.html" style="color:#0969da"><b>研究日誌#55｜other_fxドルクロス逆張り買い gate——前向きN=87で⛔反証接近</b></a>」公開'},
        {"date": "2026-07-29", "line": '・<b>2026-07-29</b>: 📰 解説「<a href="guide-news-2026-07-29-nikkei-drop-fomc-eve.html" style="color:#0969da"><b>日経2日合計-3,497円・FOMC今夜発表──Meta/MS決算で転換点となるか3シナリオで整理</b></a>」公開'},
        {"date": "2026-07-29", "line": '・<b>2026-07-29</b>: 📈 解説「<a href="guide-proverb-mochiai-hanare.html" style="color:#0969da"><b>もちあいは放れにつけ</b></a>」公開'},
        {"date": "2026-07-29", "line": '・<b>2026-07-29</b>: 💰 解説「<a href="guide-earnings-season.html" style="color:#0969da"><b>決算発表の見方入門</b></a>」公開'},
        {"date": "2026-07-29", "line": '・<b>2026-07-29</b>: 🧪 解説「<a href="guide-signal-lab-054.html" style="color:#0969da"><b>指数×ショートgate N=82初チェック——IS28%→FWD52%逆転</b></a>」公開'},
        {"date": "2026-07-28", "line": '・<b>2026-07-28</b>: ⚡ 解説「<a href="guide-algo-volatility.html" style="color:#0969da"><b>なぜ相場は一瞬で崩れるのか──アルゴ取引と5つの増幅装置</b></a>」公開'},
        {"date": "2026-07-28", "line": '・<b>2026-07-28</b>: 📰 解説「<a href="guide-news-2026-07-28-cxmt-china-duv-semiconductor-crash.html" style="color:#0969da"><b>CXMT+466%・中国DUV国産化でKOSPI-11%・日経-2,566円「第3の半導体ショック」</b></a>」公開'},
        {"date": "2026-07-28", "line": '・<b>2026-07-28</b>: 🕳 解説「<a href="guide-proverb-heta-nampin-sukampin.html" style="color:#0969da"><b>下手なナンピン、スカンピン</b></a>」公開'},
        {"date": "2026-07-28", "line": '・<b>2026-07-28</b>: 🛡️ 解説「<a href="guide-emergency-fund.html" style="color:#0969da"><b>生活防衛資金の作り方</b></a>」公開'},
        {"date": "2026-07-28", "line": '・<b>2026-07-28</b>: 🧪 解説「<a href="guide-signal-lab-053.html" style="color:#0969da"><b>両MAライン上でロングは逆効果——MA配置と逆張りシグナルの生息域（N=549）</b></a>」公開'},
        {"date": "2026-07-27", "line": '・<b>2026-07-27</b>: 📰 解説「<a href="guide-news-2026-07-27-iran-ceasefire-oil-drop.html" style="color:#0969da"><b>米・イラン攻撃停止で原油急落-6%──ブレント$100台→$90台、日経+320円の週明けを整理</b></a>」公開'},
        {"date": "2026-07-27", "line": '・<b>2026-07-27</b>: 🏛 解説「<a href="guide-proverb-kokusaku-ni-uri-nashi.html" style="color:#0969da"><b>国策に売りなし</b></a>」公開'},
        {"date": "2026-07-27", "line": '・<b>2026-07-27</b>: 🧪 解説「<a href="guide-signal-lab-052.html" style="color:#0969da"><b>blocked=True×Long エッジ幻想——N=186で41.9%に回帰した「壁なしロング」</b></a>」公開'},
        {"date": "2026-07-26", "line": '・<b>2026-07-26</b>: 📰 解説「<a href="guide-news-2026-07-26-fomc-hike-odds.html" style="color:#0969da"><b>FOMC利上げ確率が1週間で3%→35%急騰──原油・インフレ・ウォーシュの3シナリオ</b></a>」公開'},
        {"date": "2026-07-26", "line": '・<b>2026-07-26</b>: 🧪 解説「<a href="guide-signal-lab-051.html" style="color:#0969da"><b>上昇×逆張り買い：BB77%希釈効果——RSI73%昇格基準維持</b></a>」公開'},
        {"date": "2026-07-25", "line": '・<b>2026-07-25</b>: 📰 解説「<a href="guide-news-2026-07-25-fomc-boj-bigtech-superweek.html" style="color:#0969da"><b>来週7/28〜31「5重発火週」──FOMC×日銀×Big Tech決算×GDP×PCE同一週集中</b></a>」公開'},
        {"date": "2026-07-25", "line": '・<b>2026-07-25</b>: 🌾 解説「<a href="guide-proverb-mannin-kyoki-tawake.html" style="color:#0969da"><b>万人が万人ながら強気なら、たわけになりて米を売るべし</b></a>」公開'},
        {"date": "2026-07-25", "line": '・<b>2026-07-25</b>: 🧪 解説「<a href="guide-signal-lab-050.html" style="color:#0969da"><b>#50 上昇×revL FWD後半失速——RSI73% vs BB44%二極化</b></a>」公開'},
        {"date": "2026-07-24", "line": '・<b>2026-07-24</b>: 📈 <a href="charts.html" style="color:#0969da"><b>50年チャートを「150年チャート＋投資史年表」へ大幅拡張</b></a>（S&amp;P500は1871年から・対数スケール・時代背景つき）'},
        {"date": "2026-07-24", "line": '・<b>2026-07-24</b>: 🧪 解説「<a href="guide-signal-anatomy.html" style="color:#0969da"><b>AIはどんな瞬間にシグナルを出すのか——発火条件の図解カタログ</b></a>」公開'},
        {"date": "2026-07-24", "line": '・<b>2026-07-24</b>: 📰 解説「<a href="guide-news-2026-07-24-brent-100-houthi-red-sea.html" style="color:#0969da"><b>ブレント100ドル突破──フーシ派サウジタンカー攻撃・3週間+49%急騰と円安の二重苦</b></a>」公開'},
        {"date": "2026-07-24", "line": '・<b>2026-07-24</b>: 🛑 解説「<a href="guide-proverb-inochigane-ni-te-wo-tsukeru-na.html" style="color:#0969da"><b>命金には手をつけるな</b></a>」公開'},
        {"date": "2026-07-24", "line": '・<b>2026-07-24</b>: 🧪 解説「<a href="guide-signal-lab-049.html" style="color:#0969da"><b>上昇トレンド×逆張り買い：RSI売られすぎ vs BB下限タッチ、シグナルで明暗が分かれるか</b></a>」公開'},
        {"date": "2026-07-23", "line": '・<b>2026-07-23</b>: 🧪 解説「<a href="guide-selling-climax.html" style="color:#0969da"><b>投げ売りの翌日は買い場か｜論文でわかる、急落後に戻りやすい株と続落しやすい株の違い</b></a>」公開'},
        {"date": "2026-07-23", "line": '・<b>2026-07-23</b>: 📰 解説「<a href="guide-news-2026-07-23-alphabet-q2-cloud-capex-nikkei.html" style="color:#0969da"><b>Alphabet Q2 Cloud+82%・capex 2,050億ドルでGOOGL急落、日経+307円の逆説を整理</b></a>」公開'},
        {"date": "2026-07-23", "line": '・<b>2026-07-23</b>: 🎢 解説「<a href="guide-proverb-ikisugi-mo-soba.html" style="color:#0969da"><b>行き過ぎもまた相場</b></a>」公開'},
        {"date": "2026-07-23", "line": '・<b>2026-07-23</b>: 🧪 解説「<a href="guide-signal-lab-048.html" style="color:#0969da"><b>指数×ロング 降格確定——CI下限マイナス2回連続・tracking（再昇格待ち）</b></a>」公開'},
        {"date": "2026-07-22", "line": '・<b>2026-07-22</b>: 📰 解説「<a href="guide-news-2026-07-22-tsmc-price-hike-2027-ai-cost.html" style="color:#0969da"><b>TSMC 2027年ウェーハ価格最大10%引き上げ──NVIDIA・Apple・AMDへの影響を整理</b></a>」公開'},
        {"date": "2026-07-22", "line": '・<b>2026-07-22</b>: 🚏 解説「<a href="guide-proverb-oshime-machi-ni-oshime-nashi.html" style="color:#0969da"><b>押し目待ちに押し目なし</b></a>」公開'},
        {"date": "2026-07-22", "line": '・<b>2026-07-22</b>: 🧪 解説「<a href="guide-signal-lab-047.html" style="color:#0969da"><b>上昇×逆張り買い 昇格確認</b></a>」公開'},
        {"date": "2026-07-21", "line": '・<b>2026-07-21</b>: 📰 解説「<a href="guide-news-2026-07-21-nikkei-rebound-2091-kioxia-advantest.html" style="color:#0969da"><b>📰 日経+2,091円・海の日明け大幅反発──キオクシア+17%・アドバンテスト牽引、7/22決算前夜</b></a>」公開'},
        {"date": "2026-07-21", "line": '・<b>2026-07-21</b>: 🧪 解説「<a href="guide-indicator-combos.html" style="color:#0969da"><b>指標の組み合わせ大全——死んだ指標は場所で蘇る</b></a>」公開'},
        {"date": "2026-07-21", "line": '・<b>2026-07-21</b>: ⏱ 解説「<a href="guide-proverb-tenjo-mikka-soko-hyakunichi.html" style="color:#0969da"><b>天井三日、底百日</b></a>」公開'},
        {"date": "2026-07-21", "line": '・<b>2026-07-21</b>: 🧪 解説「<a href="guide-signal-lab-046.html" style="color:#0969da"><b>昇格3仮説の降格ルール追跡 全N=342</b></a>」公開'},
        {"date": "2026-07-20", "line": '・<b>2026-07-20</b>: 🌊 解説「<a href="guide-silicon-cycle.html" style="color:#0969da"><b>シリコンサイクル入門——半導体はなぜ好況と不況を繰り返す？</b></a>」公開'},
        {"date": "2026-07-20", "line": '・<b>2026-07-20</b>: 📰 解説「<a href="guide-news-2026-07-20-brent-90-iran-hormuz-japan-oil.html" style="color:#0969da"><b>ブレント0突破──米・イラン複数夜衝突とホルムズ依存94%の日本を整理</b></a>」公開'},
        {"date": "2026-07-20", "line": '・<b>2026-07-20</b>: 🏔 解説「<a href="guide-proverb-yama-takakereba-tani-fukashi.html" style="color:#0969da"><b>山高ければ谷深し</b></a>」公開'},
        {"date": "2026-07-20", "line": '・<b>2026-07-20</b>: 🧪 解説「<a href="guide-signal-lab-045.html" style="color:#0969da"><b>指数×ショートgate 前向き52.8%への逆転</b></a>」公開'},
        {"date": "2026-07-19", "line": '・<b>2026-07-19</b>: 📰 解説「<a href="guide-news-2026-07-19-alphabet-tesla-earnings-preview.html" style="color:#0969da"><b>7/22 Alphabet・Tesla決算──AI投資継続か後退か、SOXベア相場後の答え合わせ</b></a>」公開'},
        {"date": "2026-07-19", "line": '・<b>2026-07-19</b>: 🚨 解説「<a href="guide-proverb-jiken-uri-jiko-kai.html" style="color:#0969da"><b>事件は売り、事故は買い</b></a>」公開'},
        {"date": "2026-07-19", "line": '・<b>2026-07-19</b>: 🧪 解説「<a href="guide-signal-lab-044.html" style="color:#0969da"><b>指数×ロング 前向き後半崩落と降格ルール初日棚卸し #044</b></a>」公開'},
        {"date": "2026-07-18", "line": '・<b>2026-07-18</b>: 📰 解説「<a href="guide-news-2026-07-18-kimi-k3-deepseek-sox-bear-market.html" style="color:#0969da"><b>第2のDeepSeekショック──Kimi K3登場でSOX -20%・ベア相場入り</b></a>」公開'},
        {"date": "2026-07-18", "line": '・<b>2026-07-18</b>: 🧪 解説「<a href="guide-signal-lab-043.html" style="color:#0969da"><b>下降トレンド×逆張り gate 反証</b></a>」公開'},
        {"date": "2026-07-17", "line": '・<b>2026-07-17</b>: 📰 解説「<a href="guide-news-2026-07-17-nikkei-drop-kioxia-ai-capex.html" style="color:#0969da"><b>【7/17】日経-2,694円歴代5位──キオクシア特許訴訟・TSMC Capex急増を中立整理</b></a>」公開'},
        {"date": "2026-07-17", "line": '・<b>2026-07-17</b>: 🧪 解説「<a href="guide-signal-lab-042.html" style="color:#0969da"><b>上昇×逆張り買い✅昇格——指数58%・円FX61%</b></a>」公開'},
        {"date": "2026-07-16", "line": '・<b>2026-07-16</b>: 📰 解説「<a href="guide-news-2026-07-16-nikkei-drop-semiconductor-tsmc.html" style="color:#0969da"><b>日経-1,915円・半導体株急落とTSMC+77%の逆説──中国CXMT台頭を整理</b></a>」公開'},
        {"date": "2026-07-16", "line": '・<b>2026-07-16</b>: 💰 解説「<a href="guide-candlestick-basics.html" style="color:#0969da"><b>ローソク足の読み方入門</b></a>」公開'},
        {"date": "2026-07-16", "line": '・<b>2026-07-16</b>: 🧪 解説「<a href="guide-signal-lab-041.html" style="color:#0969da"><b>下降×reversalL gate——IS 34%から前向き65%へ劇的逆転</b></a>」公開'},
        {"date": "2026-07-15", "line": '・<b>2026-07-15</b>: 🎓 解説「<a href="guide-masters-006-dual-momentum.html" style="color:#0969da"><b>巨匠検証#6｜デュアルモメンタム原典回帰——切替は単一資産に勝てるか</b></a>」公開'},
        {"date": "2026-07-15", "line": '・<b>2026-07-15</b>: 🧪 解説「<a href="guide-signal-lab-040.html" style="color:#0969da"><b>tier=good gate反証確定——不毛期の遺物が転換</b></a>」公開'},
        {"date": "2026-07-14", "line": '・<b>2026-07-14</b>: 📰 解説「<a href="guide-news-2026-07-14-nikkei-kospi-v-recovery.html" style="color:#0969da"><b>「暗黒の月曜日」翌日のV字回復──日経+501円・KOSPI逆転を整理</b></a>」公開'},
        {"date": "2026-07-14", "line": '・<b>2026-07-14</b>: 💰 解説「<a href="guide-proverb-rigui-sennin.html" style="color:#0969da"><b>利食い千人力</b></a>」公開'},
        {"date": "2026-07-14", "line": '・<b>2026-07-14</b>: 🛡️ 解説「<a href="guide-investment-scams.html" style="color:#0969da"><b>🚫 投資詐欺の見分け方｜「必ず儲かる」は全部ウソ</b></a>」公開'},
        {"date": "2026-07-14", "line": '・<b>2026-07-14</b>: 🧪 解説「<a href="guide-signal-lab-039.html" style="color:#0969da"><b>金属ロングgate N=86昇格——「前向き改善」は統計ノイズだった</b></a>」公開'},
        {"date": "2026-07-13", "line": '・<b>2026-07-13</b>: 📰 解説「<a href="guide-news-2026-07-13-kospi-black-monday.html" style="color:#0969da"><b>KOSPI「暗黒の月曜日」── 7千割れ・CB発動、日経平均-1,315円の3背景</b></a>」公開'},
        {"date": "2026-07-13", "line": '・<b>2026-07-13</b>: 🌾 解説「<a href="guide-proverb-mugiwara-fuyu.html" style="color:#0969da"><b>麦わら帽子は冬に買え</b></a>」公開'},
        {"date": "2026-07-13", "line": '・<b>2026-07-13</b>: 💰 解説「<a href="guide-stock-tax-basics.html" style="color:#0969da"><b>株・投信の税金入門｜特定口座・損益通算・繰越控除の仕組みを図解</b></a>」公開'},
        {"date": "2026-07-13", "line": '・<b>2026-07-13</b>: 🧪 解説「<a href="guide-signal-lab-038.html" style="color:#0969da"><b>tier=good gate 前向き69%の正体</b></a>」公開'},
        {"date": "2026-07-12", "line": '・<b>2026-07-12</b>: 📰 解説「<a href="guide-news-2026-07-12-triple-event-july14.html" style="color:#0969da"><b>【7/14三重同時発火】6月CPI×5大銀行決算×ウォーシュ初証言が火曜集中</b></a>」公開'},
        {"date": "2026-07-12", "line": '・<b>2026-07-12</b>: 🌅 解説「<a href="guide-proverb-kyoki-hikan.html" style="color:#0969da"><b>強気相場は悲観の中に生まれる</b></a>」公開'},
        {"date": "2026-07-12", "line": '・<b>2026-07-12</b>: 💰 解説「<a href="guide-dividend-basics.html" style="color:#0969da"><b>配当の仕組み｜権利確定日・利回りと高配当の罠</b></a>」公開'},
        {"date": "2026-07-12", "line": '・<b>2026-07-12</b>: 🧪 解説「<a href="guide-signal-lab-037.html" style="color:#0969da"><b>もみあい×逆張り買い 前向き急改善——IS32.9%→FWD58%の正体</b></a>」公開'},
        {"date": "2026-07-11", "line": '・<b>2026-07-11</b>: 📰 解説「<a href="guide-news-2026-07-11-skhynix-adr-nasdaq.html" style="color:#0969da"><b>SK Hynix Nasdaq初上場+12.8% 史上最大外国企業IPOを整理</b></a>」公開'},
        {"date": "2026-07-11", "line": '・<b>2026-07-11</b>: 📊 解説「<a href="guide-proverb-nido-ni-kau.html" style="color:#0969da"><b>二度に買うべし二度に売るべし</b></a>」公開'},
        {"date": "2026-07-11", "line": '・<b>2026-07-11</b>: 🛡️ 解説「<a href="guide-currency-risk.html" style="color:#0969da"><b>為替リスクの基本｜外貨資産は「価格×為替」の二階建て</b></a>」公開'},
        {"date": "2026-07-11", "line": '・<b>2026-07-11</b>: 🧪 解説「<a href="guide-signal-lab-036.html" style="color:#0969da"><b>#36 上昇×reversalL グループ逆転の正体</b></a>」公開'},
        {"date": "2026-07-10", "line": '・<b>2026-07-10</b>: 📰 解説「<a href="guide-news-2026-07-10-gpif-domestic-investment.html" style="color:#0969da"><b>片山財務相「GPIF国内投資後押し」でトリプル高 背景を整理</b></a>」公開'},
        {"date": "2026-07-10", "line": '・<b>2026-07-10</b>: 🛌 解説「<a href="guide-proverb-yasumu-mo-soba.html" style="color:#0969da"><b>「休むも相場」</b></a>」公開'},
        {"date": "2026-07-10", "line": '・<b>2026-07-10</b>: 💰 解説「<a href="guide-nikkei-vs-topix.html" style="color:#0969da"><b>日経平均とTOPIXの違い｜株価指数の仕組みを図解で理解する</b></a>」公開'},
        {"date": "2026-07-10", "line": '・<b>2026-07-10</b>: 🧪 解説「<a href="guide-signal-lab-035.html" style="color:#0969da"><b>#35 tier=good 前向き急上昇の解剖</b></a>」公開'},
        {"date": "2026-07-06", "line": '・<b>2026-07-06</b>: 📰 解説「<a href="guide-news-2026-07-06-hormuz-oil-glut.html" style="color:#0969da"><b>ホルムズ再開・原油$67急落 「過剰供給」リスクを整理</b></a>」公開'},
        {"date": "2026-07-09", "line": '・<b>2026-07-09</b>: 📰 解説「<a href="guide-news-2026-07-09-trump-ceasefire-over-oil-surge.html" style="color:#0969da"><b>【7/9】トランプ「停戦終了」で原油+6%・ダウ-577ドル 中東再緊張を整理</b></a>」公開'},
        {"date": "2026-07-09", "line": '・<b>2026-07-09</b>: ⏳ 解説「<a href="guide-proverb-matsu-mo-soba.html" style="color:#0969da"><b>待つも相場</b></a>」公開'},
        {"date": "2026-07-09", "line": '・<b>2026-07-09</b>: 💰 解説「<a href="guide-economic-indicators-basics.html" style="color:#0969da"><b>経済指標の読み方入門（NFP・CPI・FOMC）</b></a>」公開'},
        {"date": "2026-07-09", "line": '・<b>2026-07-09</b>: 🧪 解説「<a href="guide-signal-lab-034.html" style="color:#0969da"><b>指数×ロング 昇格後フォローアップ——後半54件でE(R)急落</b></a>」公開'},
        {"date": "2026-07-08", "line": '・<b>2026-07-08</b>: 🎓 解説「<a href="guide-masters-005-pattern-audit.html" style="color:#0969da"><b>巨匠の教えを論文で確かめる #5｜ダーバス・酒田五法・グランビルの「形」は使えるのか</b></a>」公開'},
        {"date": "2026-07-08", "line": '・<b>2026-07-08</b>: 💰 解説「<a href="guide-inflation-real-return.html" style="color:#0969da"><b>インフレと実質リターン｜現金はなぜ目減りするのか</b></a>」公開'},
        {"date": "2026-07-08", "line": '・<b>2026-07-08</b>: 📰 解説「<a href="guide-news-2026-07-08-fomc-minutes-warsh.html" style="color:#0969da"><b>6月FOMC議事録7/8公開 ウォーシュ「ドットなし」×タカ派9対8を整理</b></a>」公開'},
        {"date": "2026-07-08", "line": '・<b>2026-07-08</b>: 👂 解説「<a href="guide-proverb-soba-ni-kike.html" style="color:#0969da"><b>相場は相場に聞け</b></a>」公開'},
        {"date": "2026-07-08", "line": '・<b>2026-07-08</b>: 🧪 解説「<a href="guide-signal-lab-033.html" style="color:#0969da"><b>研究日誌 #33 blocked×ショート 前向き崩落</b></a>」公開'},
        {"date": "2026-07-07", "line": '・<b>2026-07-07</b>: 📰 解説「<a href="guide-news-2026-07-07-samsung-nikkei-selloff.html" style="color:#0969da"><b>サムスン最高益なのに急落 日経-1480円「好決算の逆説」を整理</b></a>」公開'},
        {"date": "2026-07-07", "line": '・<b>2026-07-07</b>: 🔄 解説「<a href="guide-proverb-mou-mada.html" style="color:#0969da"><b>もうはまだなり、まだはもうなり</b></a>」公開'},
        {"date": "2026-07-07", "line": '・<b>2026-07-07</b>: 🧪 解説「<a href="guide-signal-lab-032.html" style="color:#0969da"><b>逆張り買いgateが前向きで覆る——N=81「全域プラス」</b></a>」公開'},
        {"date": "2026-07-06", "line": '・<b>2026-07-06</b>: 🎓 解説「<a href="guide-masters-004-world.html" style="color:#0969da"><b>巨匠の教えを論文で確かめる #4｜一目均衡表・タートルズ・BNF——「順張り」と「逆張り」を研究はどう見ているか</b></a>」公開'},
        {"date": "2026-07-06", "line": '・<b>2026-07-06</b>: ✂️ 解説「<a href="guide-proverb-mikiri-senryo.html" style="color:#0969da"><b>見切り千両、損切り万両</b></a>」公開'},
        {"date": "2026-07-06", "line": '・<b>2026-07-06</b>: 💰 解説「<a href="guide-simple-vs-compound.html" style="color:#0969da"><b>単利と複利の違い｜72の法則と複利が効く3条件</b></a>」公開'},
        {"date": "2026-07-06", "line": '・<b>2026-07-06</b>: 🧪 解説「<a href="guide-signal-lab-031.html" style="color:#0969da"><b>選択ティア4段階の損益序列——neutral(35.9%)の損益分岐割れ確定</b></a>」公開'},
        {"date": "2026-07-05", "line": '・<b>2026-07-05</b>: 💰 解説「<a href="guide-bonds-interest-rates.html" style="color:#0969da"><b>金利と債券の関係｜なぜ金利が上がると価格は下がるのか</b></a>」公開'},
        {"date": "2026-07-05", "line": '・<b>2026-07-05</b>: 📰 解説「<a href="guide-news-2026-07-05-tariff-august-deadline.html" style="color:#0969da"><b>【7/5】ベッセント「8月1日に関税逆戻り」90日猶予延長を中立整理</b></a>」公開'},
        {"date": "2026-07-05", "line": '・<b>2026-07-05</b>: 🌸 解説「<a href="guide-proverb-hito-no-iku-ura.html" style="color:#0969da"><b>人の行く裏に道あり花の山</b></a>」公開'},
        {"date": "2026-07-05", "line": '・<b>2026-07-05</b>: 🧪 解説「<a href="guide-signal-lab-030.html" style="color:#0969da"><b>ロング全般gate前向き反証——金属レジーム転換が法則を覆す</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: 🏖️ 解説「<a href="guide-withdrawal-sim.html" style="color:#0969da"><b>取り崩しシミュレーター（資産は何年持つか・定額と定率で計算）</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: 🎯 解説「<a href="guide-goal-calc.html" style="color:#0969da"><b>積立目標逆算ツール（目標額から必要な月額・年利を計算）</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: 🧾 解説「<a href="guide-fee-impact.html" style="color:#0969da"><b>手数料インパクト計算機（信託報酬の差を長期複利で比較）</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: ⚖️ 解説「<a href="guide-breakeven-calc.html" style="color:#0969da"><b>損益分岐勝率計算機（その勝率と利幅でトントンを超えられるか）</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: 💰 解説「<a href="guide-compound-sim.html" style="color:#0969da"><b>複利シミュレーター（積立×複利を自分の数字で計算）</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: 🎓 解説「<a href="guide-masters-003-quality.html" style="color:#0969da"><b>巨匠の教えを論文で確かめる #3｜質の高い会社は報われてきたのか</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: 🎓 解説「<a href="guide-masters-002-trend.html" style="color:#0969da"><b>巨匠の教えを論文で確かめる #2｜勢いに乗る順張りは日本株でも通用するのか</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: 📰 解説「<a href="guide-proverb-uwasa-jijitsu.html" style="color:#0969da"><b>噂で買って事実で売る</b></a>」公開'},
        {"date": "2026-07-04", "line": '・<b>2026-07-04</b>: 🧪 解説「<a href="guide-signal-lab-029.html" style="color:#0969da"><b>もみあい×ショート 前向き54件で31.5%崩落——low_breakはCI全域マイナス確認</b></a>」公開'},
        {"date": "2026-07-03", "line": '・<b>2026-07-03</b>: 📰 解説「<a href="guide-news-2026-07-03-nfp-june-2026.html" style="color:#0969da"><b>米6月雇用統計が予想の半分 7月FOMC利上げ観測が急後退</b></a>」公開'},
        {"date": "2026-07-03", "line": '・<b>2026-07-03</b>: 🧺 解説「<a href="guide-proverb-tamago-kago.html" style="color:#0969da"><b>卵は一つの籠に盛るな</b></a>」公開'},
        {"date": "2026-07-02", "line": '・<b>2026-07-02</b>: 🧪 解説「<a href="guide-signal-lab-028.html" style="color:#0969da"><b>blocked=True×ショート 前向き反証（p=0.003）</b></a>」公開'},
        {"date": "2026-07-02", "line": '・<b>2026-07-02</b>: 🎓 解説「<a href="guide-graham-001.html" style="color:#0969da"><b>巨匠の教えを論文で確かめる #1｜グレアムの「割安＋財務の強さ」は報われてきたか</b></a>」公開'},
        {"date": "2026-07-02", "line": '・<b>2026-07-02</b>: 🔪 解説「<a href="guide-proverb-ochiru-knife.html" style="color:#0969da"><b>落ちてくるナイフはつかむな</b></a>」公開'},
        {"date": "2026-07-02", "line": '・<b>2026-07-02</b>: 🧪 解説「<a href="guide-signal-lab-027.html" style="color:#0969da"><b>研究日誌 #27 逆張り買いグループ別成績マップ——指数57%・メタル25%・BTC25%の三峰構造</b></a>」公開'},
        {"date": "2026-07-01", "line": '・<b>2026-07-01</b>: 📰 解説「<a href="guide-news-2026-07-01-tankan-q2-2026.html" style="color:#0969da"><b>【7/1】日銀短観6月 非製造業DI+37・35年ぶり最高水準</b></a>」公開'},
        {"date": "2026-07-01", "line": '・<b>2026-07-01</b>: 🧪 解説「<a href="guide-signal-lab-026.html" style="color:#0969da"><b>研究日誌 #26 指数×ロング前向きN=104昇格確認——NKD=Fが過去勝率トップ・NQ=F注意の銘柄格差</b></a>」公開'},
        {"date": "2026-07-01", "line": '・<b>2026-07-01</b>: ⚠️ 解説「<a href="guide-proverb-kai-ie-uri-inochi.html" style="color:#0969da"><b>買いは家まで、売りは命まで</b></a>」公開'},
        {"date": "2026-06-30", "line": '・<b>2026-06-30</b>: 💴 解説「<a href="guide-news-2026-06-30-jpy-intervention.html" style="color:#0969da"><b>片山財務相「断固たる措置」発言を整理</b></a>」公開'},
        {"date": "2026-06-30", "line": '・<b>2026-06-30</b>: 📰 解説「<a href="guide-news-2026-06-30-gold-q2-crash.html" style="color:#0969da"><b>【6/30】金（ゴールド）Q2急落・$3,986</b></a>」公開'},
        {"date": "2026-06-30", "line": '・<b>2026-06-30</b>: 🐟 解説「<a href="guide-proverb-atama-shippo.html" style="color:#0969da"><b>頭と尻尾はくれてやれ</b></a>」公開'},
        {"date": "2026-06-30", "line": '・<b>2026-06-30</b>: 🧪 解説「<a href="guide-signal-lab-025.html" style="color:#0969da"><b>研究日誌 #25 指数の売りの27%という現実——ショート勝率と方向非対称の解剖</b></a>」公開'},
        {"date": "2026-06-29", "line": '・<b>2026-06-29</b>: 📰 解説「<a href="guide-news-2026-06-29-tokyo-cpi-boj.html" style="color:#0969da"><b>【6/29】東京6月CPI 8ヶ月ぶり加速・コア+1.6% — 日銀の次の利上げはいつか？</b></a>」公開'},
        {"date": "2026-06-29", "line": '・<b>2026-06-29</b>: 🧪 解説「<a href="guide-signal-lab-024.html" style="color:#0969da"><b>円クロスFXでRSI逆張りが機能しない理由</b></a>」公開'},
        {"date": "2026-06-28", "line": '・<b>2026-06-28</b>: 📰 解説「<a href="guide-news-2026-06-28-iran-us-escalation.html" style="color:#0969da"><b>【6/28】米イラン停戦が瀬戸際、それでも原油急落した理由</b></a>」公開'},
        {"date": "2026-06-28", "line": '・<b>2026-06-28</b>: 🧪 解説「<a href="guide-signal-lab-023.html" style="color:#0969da"><b>研究日誌 #23 RSI売られすぎとBB下限タッチはなぜ正反対になるか——467件の資産クラス別比較</b></a>」公開'},
        {"date": "2026-06-27", "line": '・<b>2026-06-27</b>: 📰 解説「<a href="guide-news-2026-06-27-alphabet-dow.html" style="color:#0969da"><b>【6/27】AlphabetがダウJones産業平均に週明け6/29採用・Verizon除外</b></a>」公開'},
        {"date": "2026-06-27", "line": '・<b>2026-06-27</b>: 🧪 解説「<a href="guide-signal-lab-022.html" style="color:#0969da"><b>研究日誌 #22 逆張り買いはトレンド次第で真逆——上昇中54%・下降中34%の非対称とグループ交絡</b></a>」公開'},
        {"date": "2026-06-26", "line": '・<b>2026-06-26</b>: 📰 解説「<a href="guide-news-2026-06-26-openai-ipo-delay-softbank.html" style="color:#0969da"><b>【6/26】OpenAI IPO延期報道でSoftBank一時14%急落・日経歴代3位▲3,005円</b></a>」公開'},
        {"date": "2026-06-26", "line": '・<b>2026-06-26</b>: 🧪 解説「<a href="guide-signal-lab-021.html" style="color:#0969da"><b>研究日誌 #21 指数×ロング 前向きトラッカー初昇格——E(R)+0.40が示した「買い方有利」の傾向</b></a>」公開'},
        {"date": "2026-06-25", "line": '・<b>2026-06-25</b>: 📰 解説「<a href="guide-news-2026-06-25-micron-q3-record.html" style="color:#0969da"><b>【6/25】Micron Q3過去最高決算・売上$41.5B 前年比+340% — AIメモリ需要が構造的と確認</b></a>」公開'},
        {"date": "2026-06-25", "line": '・<b>2026-06-25</b>: 🧪 解説「<a href="guide-signal-lab-020.html" style="color:#0969da"><b>研究日誌 #20 MA デッドクロス×ショート 62.5%——ゴールデンクロス(ロング)との33pp非対称</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 📐 解説「<a href="guide-yield-curve.html" style="color:#0969da"><b>イールドカーブ・逆イールドとは？景気後退の前兆とされる金利の「形」を図解</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 💳 解説「<a href="guide-credit-spread.html" style="color:#0969da"><b>クレジットスプレッドとは？「市場の不安」を先に映す金利差を図解</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 🧺 解説「<a href="guide-etf-vs-mutual-fund.html" style="color:#0969da"><b>ETFと投資信託の違いとは？仕組み・コスト・使い分けを図解</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 📈 解説「<a href="guide-simple-vs-compound-interest.html" style="color:#0969da"><b>単利と複利とは？「利息に利息がつく」複利の力を図解（72の法則も）</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 💴 解説「<a href="guide-interest-rates-bonds.html" style="color:#0969da"><b>金利と債券とは？金利が上がると債券価格が下がる理由を図解</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 🧾 解説「<a href="guide-order-types.html" style="color:#0969da"><b>成行・指値・逆指値とは？注文方法の違いと使い分け</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 📊 解説「<a href="guide-per-pbr.html" style="color:#0969da"><b>PERとPBRとは？割安・割高を見分ける2大指標</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 🧪 解説「<a href="guide-signal-lab-019.html" style="color:#0969da"><b>研究日誌 #19 もみあい×Sのエッジ解剖——low_break×金属 0/10 が主犯</b></a>」公開'},
        {"date": "2026-06-23", "line": '・<b>2026-06-23</b>: 🛟 解説「<a href="guide-correction-playbook.html" style="color:#0969da"><b>株の急落・調整局面での立ち回り方</b></a>」公開'},
        {"date": "2026-06-24", "line": '・<b>2026-06-24</b>: 📰 解説「<a href="guide-news-2026-06-24-soxx-global-semis-rout.html" style="color:#0969da"><b>【6/24】世界的AI半導体株急落・SOXX-7.88%・韓国KOSPIサーキットブレーカー2度発動</b></a>」公開'},
        {"date": "2026-06-23", "line": '・<b>2026-06-23</b>: 📰 解説「<a href="guide-news-2026-06-23-alphabet-ai-talent.html" style="color:#0969da"><b>【6/23】Alphabet AI人材2人離脱・株価-5〜7%・時価総額約37兆円消失</b></a>」公開'},
        {"date": "2026-06-23", "line": '・<b>2026-06-23</b>: 🌻 解説「<a href="guide-summer-doldrums.html" style="color:#0969da"><b>夏枯れ相場とは？薄商いの夏の備え方</b></a>」公開'},
        {"date": "2026-06-22", "line": '・<b>2026-06-22</b>: 🧪 解説「<a href="guide-signal-lab-018.html" style="color:#0969da"><b>研究日誌 #18 逆張りロングは"舞台"を選ぶ——指数専有59%エッジと全体42%の罠</b></a>」公開'},
        {"date": "2026-06-22", "line": '・<b>2026-06-22</b>: 📰 解説「<a href="guide-news-2026-06-22-nikkei-72k.html" style="color:#0969da"><b>【6/22】日経平均が史上初の7万2000円台突破・8日続伸</b></a>」公開'},
        {"date": "2026-06-22", "line": '・<b>2026-06-22</b>: 🧪 解説「<a href="guide-signal-lab-017.html" style="color:#0969da"><b>研究日誌 #17 blocked=True方向性分解——壁ありショートは勝率が高め・ロングは中立</b></a>」公開'},
        {"date": "2026-06-21", "line": '・<b>2026-06-21</b>: 📰 解説「<a href="guide-news-2026-06-21-intel-apple-chip.html" style="color:#0969da"><b>【6/21】トランプ発表でIntel+10.6%急騰—Apple×Intel半導体協業の背景と日本株への影響</b></a>」公開'},
        {"date": "2026-06-21", "line": '・<b>2026-06-21</b>: 🧪 解説「<a href="guide-signal-lab-016.html" style="color:#0969da"><b>研究日誌 #16 ドル建てFXクロスのロングは逆効果だった——other_fx 全191件の方向性検証</b></a>」公開'},
        {"date": "2026-06-20", "line": '・<b>2026-06-20</b>: 🚨 解説「<a href="guide-jpy-intervention-2026-06.html" style="color:#0969da"><b>ドル円161円突破、為替介入はあるのか？「いくらで介入」を中立整理</b></a>」公開'},
        {"date": "2026-06-20", "line": '・<b>2026-06-20</b>: ⚖️ 解説「<a href="guide-risk-by-account-size.html" style="color:#0969da"><b>資産額でリスクの取り方は変えるべき？ 変える「攻めの量」と変えてはいけない「守りの床」</b></a>」公開'},
        {"date": "2026-06-20", "line": '・<b>2026-06-20</b>: 📊 解説「<a href="guide-jp-value-vs-zombie.html" style="color:#0969da"><b>「2倍株を当てる」より「ゼロ化を避ける」— 上昇率と下落率で見る日本株</b></a>」公開'},
        {"date": "2026-06-20", "line": '・<b>2026-06-20</b>: 🧪 解説「<a href="guide-signal-lab-015.html" style="color:#0969da"><b>研究日誌 #15 4H足ロングは系統的に弱い——時間足で勝率はどう変わるか</b></a>」公開'},
        {"date": "2026-06-19", "line": '・<b>2026-06-19</b>: 📰 解説「<a href="guide-news-2026-06-19-fujikura-ai-rally.html" style="color:#0969da"><b>【6/19】フジクラが営業利益予想47%上方修正でストップ高・AIラリー再加速</b></a>」公開'},
        {"date": "2026-06-18", "line": '・<b>2026-06-18</b>: 🧪 解説「<a href="guide-signal-lab-013.html" style="color:#0969da"><b>レジーム反転の罠——金属ロングが20年最良から最悪へ</b></a>」公開'},
        {"date": "2026-06-18", "line": '・<b>2026-06-18</b>: 📰 解説「<a href="guide-news-2026-06-18-fomc-nikkei-71k.html" style="color:#0969da"><b>【6/18】FOMCタカ派転換でも日経が71,053円へ最高値更新 — 日米逆行の背景</b></a>」公開'},
        {"date": "2026-06-17", "line": '・<b>2026-06-17</b>: 🧪 解説「<a href="guide-signal-lab-012.html" style="color:#0969da"><b>研究日誌 #12 もみあい×ショートが67%——FDR通過の新エッジ発見、環境依存も解明</b></a>」公開'},
        {"date": "2026-06-17", "line": '・<b>2026-06-17</b>: 📰 解説「<a href="guide-news-2026-06-17-nikkei-70k.html" style="color:#0969da"><b>【6/16】日経平均が史上初の7万円台タッチ・連日最高値更新</b></a>」公開'},
        {"date": "2026-06-17", "line": '・<b>2026-06-17</b>: 🧪 解説「<a href="guide-signal-lab-011.html" style="color:#0969da"><b>「当てる」より「避ける・飛ばさない」——守りが効く2つの理由（例題編）</b></a>」公開'},
        {"date": "2026-06-17", "line": '・<b>2026-06-17</b>: 🧪 解説「<a href="guide-signal-lab-010.html" style="color:#0969da"><b>「当てる」より「飛ばさない」——ケリー基準と破産確率（リスク管理編）</b></a>」公開'},
        {"date": "2026-06-15", "line": '・<b>2026-06-15</b>: 📚 解説「<a href="guide-investment-books.html" style="color:#0969da"><b>投資本の系統別ガイド｜デイトレ・ファンダ・テクニカル・偉人…「どれを読む？」を系統で選ぶ</b></a>」公開'},
        {"date": "2026-06-15", "line": '・<b>2026-06-15</b>: 📰 解説「<a href="guide-news-2026-06-15-nikkei-69k.html" style="color:#0969da"><b>【6/15】日経平均が+5%急騰・史上初の6万9000円台はなぜ？ 米イラン緊張緩和を中立整理</b></a>」公開'},
        {"date": "2026-06-15", "line": '・<b>2026-06-15</b>: 📚 解説「<a href="guide-learning-roadmap.html" style="color:#0969da"><b>投資の学習ロードマップ — 何から学ぶ？「順番」で迷わない地図</b></a>」公開'},
        {"date": "2026-06-13", "line": '・<b>2026-06-13</b>: 🏦 解説「<a href="guide-private-credit.html" style="color:#0969da"><b>プライベートクレジットとは？ リーマンショック級なのか — 仕組みと5つの危険性をフラットに整理</b></a>」公開'},
        {"date": "2026-06-13", "line": '・<b>2026-06-13</b>: 🧪 解説「<a href="guide-signal-lab-005.html" style="color:#0969da"><b>研究日誌 #5 壁ありシグナルが勝つ逆転現象——「避けろ」判定の中身を解剖</b></a>」公開'},
        {"date": "2026-06-13", "line": '・<b>2026-06-13</b>: 🧪 解説「<a href="guide-signal-lab-004.html" style="color:#0969da"><b>研究日誌 #4 ゴールドはロングだと9割負ける——方向性の罠を解剖</b></a>」公開'},
        {"date": "2026-06-12", "line": '・<b>2026-06-12</b>: 💱 解説「<a href="guide-swap-points.html" style="color:#0969da"><b>スワップポイントの仕組みとリスク｜FXの金利差収益を図解で解説</b></a>」公開'},
        {"date": "2026-06-12", "line": '・<b>2026-06-12</b>: 🧪 解説「<a href="guide-signal-lab-003.html" style="color:#0969da"><b>AIシグナル研究日誌 #3：切り番フィルタは空振り——でも「方向の交絡」という別鉱脈が見えた</b></a>」公開'},
        {"date": "2026-06-12", "line": '・<b>2026-06-12</b>: 💰 解説「<a href="guide-dollar-cost-averaging.html" style="color:#0969da"><b>ドルコスト平均法とは？仕組み・一括投資との比較・やめ時の罠</b></a>」公開'},
        {"date": "2026-06-11", "line": '・<b>2026-06-11</b>: 💣 解説「<a href="guide-leverage.html" style="color:#0969da"><b>レバレッジとナンピンの正体——なぜ資産が溶けるのか</b></a>」公開'},
        {"date": "2026-06-11", "line": '・<b>2026-06-11</b>: 🤖 解説「<a href="guide-ai-investing-4types.html" style="color:#0969da"><b>AIに「上がる銘柄」を聞いてはいけない理由｜AI×投資の4つの型</b></a>」公開'},
        {"date": "2026-06-11", "line": '・<b>2026-06-11</b>: 📓 解説「<a href="guide-trading-journal.html" style="color:#0969da"><b>売買日誌で「自分だけのエッジ」を見つける技術</b></a>」公開'},
        {"date": "2026-06-10", "line": '・<b>2026-06-10</b>: 🧪 研究日誌「<a href="guide-signal-lab-002.html" style="color:#0969da"><b>#2：「上げトレンド中の下げは押し目では？」を検証したら希望が見えた</b></a>」公開'},
        {"date": "2026-06-10", "line": '・<b>2026-06-10</b>: 🧪 連載開始「<a href="guide-signal-lab-001.html" style="color:#0969da"><b>AIシグナル研究日誌 #1：新フィルタ、534件検証の結果は「不採用」</b></a>」公開'},
        {"date": "2026-06-08", "line": '・<b>2026-06-08</b>: 💹 解説「<a href="guide-margin-balance.html" style="color:#0969da"><b>信用残の見方</b></a>」公開'},
        {"date": "2026-06-08", "line": '・<b>2026-06-08</b>: 🛡️ 解説「<a href="guide-diversification.html" style="color:#0969da"><b>分散投資の本質</b></a>」公開'},
        {"date": "2026-06-08", "line": '・<b>2026-06-08</b>: 🧠 解説「<a href="guide-cognitive-biases.html" style="color:#0969da"><b>投資家が陥る認知バイアス6選</b></a>」公開'},
        {"date": "2026-06-08", "line": '・<b>2026-06-08</b>: 🛡️ 解説「<a href="guide-compounding-drawdown.html" style="color:#0969da"><b>複利とドローダウンの関係</b></a>」公開'},
        {"date": "2026-06-08", "line": '・<b>2026-06-08</b>: 🧠 解説「<a href="guide-profit-taking.html" style="color:#0969da"><b>利益確定の心理と技術</b></a>」公開'},
        {"date": "2026-06-08", "line": '・<b>2026-06-08</b>: 🛡️ 解説「<a href="guide-risk-reward.html" style="color:#0969da"><b>リスクリワードと期待値</b></a>」公開'},
        {"date": "2026-06-07", "line": '・<b>2026-06-07</b>: 🧘 解説「<a href="guide-trading-psychology-calm.html" style="color:#0969da"><b>感情のコントロール・平常心の作り方</b></a>」公開'},
        {"date": "2026-06-07", "line": '・<b>2026-06-07</b>: 🏛️ 解説「<a href="guide-honebuto-2026.html" style="color:#0969da"><b>骨太の方針2026とは？ いつ発表？ 高市政権初・「責任ある積極財政」の論点と市場への影響</b></a>」公開'},
        {"date": "2026-06-06", "line": '・<b>2026-06-06</b>: 🛡️ 解説「<a href="guide-position-sizing.html" style="color:#0969da"><b>ポジションサイジングの基本｜2%ルールと損切り幅から逆算するロット計算</b></a>」公開'},
        {"date": "2026-06-05", "line": '・<b>2026-06-05</b>: 🧠 解説「<a href="guide-loss-cut.html" style="color:#0969da"><b>損切りができない本当の理由と、淡々と切る技術</b></a>」公開'},
        {"date": "2026-06-05", "line": '・<b>2026-06-05</b>: 📈 解説「<a href="guide-dow-theory.html" style="color:#0969da"><b>ダウ理論とは？6つの基本原則とトレンドの3段階を初心者向けに徹底解説</b></a>」公開'},
        {"date": "2026-06-05", "line": '・<b>2026-06-05</b>: 📊 解説「<a href="guide-adx.html" style="color:#0969da"><b>ADX・DMIとは？トレンドの強さの測り方と+DI/-DIの見方を初心者向けに徹底解説</b></a>」公開'},
        {"date": "2026-06-04", "line": '・<b>2026-06-04</b>: 📊 解説「<a href="guide-stochastics.html" style="color:#0969da"><b>ストキャスティクスとは？%K・%D・80/20の見方とRSIとの違いを初心者向けに徹底解説</b></a>」公開'},
        {"date": "2026-06-04", "line": '・<b>2026-06-04</b>: 📉 解説「<a href="guide-btc-crash-2026-06.html" style="color:#0969da"><b>ビットコイン暴落（2026年6月）はなぜ？6つの要因と今後の3シナリオを整理</b></a>」公開'},
        {"date": "2026-06-04", "line": '・<b>2026-06-04</b>: 📐 解説「<a href="guide-fibonacci.html" style="color:#0969da"><b>フィボナッチリトレースメントとは？黄金比・38.2/50/61.8%・押し目の見方を初心者向けに徹底解説</b></a>」公開'},
        {"date": "2026-06-04", "line": '・<b>2026-06-04</b>: 📊 解説「<a href="guide-volume.html" style="color:#0969da"><b>出来高とは？見方・価格との関係・セリングクライマックスを初心者向けに徹底解説</b></a>」公開'},
        {"date": "2026-06-03", "line": '・<b>2026-06-03</b>: 📊 解説「<a href="guide-bollinger-bands.html" style="color:#0969da"><b>ボリンジャーバンドとは？±2σ・スクイーズ・バンドウォークの見方を初心者向けに徹底解説</b></a>」公開'},
        {"date": "2026-06-03", "line": '・<b>2026-06-03</b>: 📊 解説「<a href="guide-rsi.html" style="color:#0969da"><b>RSIとは？見方・買われすぎ売られすぎ・ダイバージェンスを初心者向けに徹底解説</b></a>」公開'},
        {"date": "2026-06-02", "line": '・<b>2026-06-02</b>: 📊 解説「<a href="guide-macd.html" style="color:#0969da"><b>MACD やさしい解説（GC・ダイバージェンス）</b></a>」公開'},
        {"date": "2026-06-02", "line": '・<b>2026-06-02</b>: ☁️ 解説「<a href="guide-ichimoku.html" style="color:#0969da"><b>一目均衡表 やさしい解説（雲・三役好転）</b></a>」公開'},
        {"date": "2026-06-02", "line": '・<b>2026-06-02</b>: 📈 解説「<a href="guide-moving-average.html" style="color:#0969da"><b>移動平均線とは？SMA・EMA・ゴールデンクロスの使い方を初心者向けに徹底解説【テクニカル分析シリーズ第1弾】</b></a>」公開'},
        {"date": "2026-06-01", "line": '・<b>2026-06-01</b>: 🏰 解説「<a href="guide-oriental-land-2026-06.html" style="color:#0969da"><b>オリエンタルランド（4661）はなぜ約6割安に？ 暴落の5つの理由と「復活」3シナリオを整理</b></a>」公開'},
        {"date": "2026-05-31", "line": '・<b>2026-05-31</b>: 🏦 解説「<a href="guide-bank-stocks-2026-05.html" style="color:#0969da"><b>日銀が利上げしたら銀行株はどうなる？ メガバンク vs 地方銀行の違いを整理（2026年版）</b></a>」公開'},
        {"date": "2026-05-31", "line": '・<b>2026-05-31</b>: 🗾 解説「<a href="guide-japan-strategy-2026-05.html" style="color:#0969da"><b>2026年 日本株の歩き方：日経を動かす「攻め」と暴落に強い「守り」のセクター戦略</b></a>」公開'},
        {"date": "2026-05-29", "line": '・<b>2026-05-29</b>: 🏭 解説「<a href="guide-tsmc-2026-05.html" style="color:#0969da"><b>TSMC（NYSE: TSM）2026 Q1 決算解説：売上 359 億ドルで過去最高、純利益 +58% — 世界最大ファウンドリの強さと「地政学リスク」をフラットに整理する</b></a>」公開'},
    ]
    _wk_item = build_weekly_history_item(now_jst)
    if _wk_item:
        _history_items.append(_wk_item)
    _history_items.sort(key=lambda x: x["date"], reverse=True)  # 日付降順（安定ソート＝同日は手動を先に）
    # 🆕 2026-07-04 トップ整理: 最新1件だけ常時表示し、残りは <details> に畳む（スマホの縦圧縮）
    update_history_first = ("      " + _history_items[0]["line"]) if _history_items else ""
    update_history_rest = "<br>\n".join("      " + it["line"] for it in _history_items[1:5])
    # 🆕 注目の解説記事（独自コンテンツを前面に）
    featured_guides = build_featured_guides()

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  {seo_head("", f"マーケットニュース {date_str}", "日経平均・ダウ・S&P500・ドル円・原油・金・ビットコインの最新価格と日本語ニュースを毎日2回更新。AIが市場センチメントを判定し、日本人投資家にとっての注目ポイントを解説します。")}
  {GA4_TAG}
  <style>
    *{{margin:0;padding:0;box-sizing:border-box}}
    body{{font-family:'Noto Sans JP','Segoe UI','Hiragino Sans','Yu Gothic',sans-serif;background:#ffffff;color:#1f2328;min-height:100vh}}
    header{{background:linear-gradient(135deg,#f6f8fa,#ffffff);border-bottom:1px solid #d0d7de;padding:24px 32px}}
    .header-inner{{max-width:1200px;margin:0 auto;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px}}
    .header-title{{font-size:1.6rem;font-weight:700;background:linear-gradient(90deg,#1E3A6E,#2C4F8F);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
    .header-meta{{font-size:.85rem;color:#57606a}}
    .header-meta span{{color:#0969da;font-weight:600}}
    main{{max-width:1200px;margin:0 auto;padding:32px 24px}}
    .morning-digest{{background:#ffffff;border:1px solid #d0d7de;border-left:4px solid #bc4c00;border-radius:10px;padding:16px 22px;margin-bottom:16px}}
    .md-title{{font-size:.98rem;font-weight:700;color:#bc4c00;margin-bottom:8px}}
    .md-sub{{font-size:.72rem;color:#6e7781;font-weight:500;margin-left:6px}}
    .md-line{{font-size:.9rem;color:#424a53;line-height:2.0}}
    .md-line b{{color:#1f2328}}
    .md-up{{color:#1a7f37;font-weight:700}}
    .md-down{{color:#cf222e;font-weight:700}}
    .md-chips{{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px;padding-top:12px;border-top:1px dashed #d0d7de}}
    .md-chip{{display:inline-block;padding:4px 12px;border-radius:999px;background:#f6f8fa;border:1px solid #d0d7de;font-size:.78rem;color:#424a53;font-weight:600}}
    .md-fold summary{{cursor:pointer;color:#0969da;font-size:.8rem;font-weight:600;margin-top:8px;list-style-position:inside}}
    .jump-bar{{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin:-6px 0 18px}}
    .jump-bar a{{padding:4px 12px;border:1px solid #d0d7de;border-radius:999px;background:#f6f8fa;color:#57606a;font-size:.78rem;font-weight:600;text-decoration:none}}
    .jump-bar a:hover{{border-color:#0969da;color:#0969da}}
    .md-chip b{{color:#cf222e}}
    .section-title{{font-size:1.1rem;font-weight:600;color:#57606a;text-transform:uppercase;letter-spacing:.08em;margin-bottom:16px}}
    .cards-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:20px;margin-bottom:40px}}
    .card{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:20px;transition:border-color .2s}}
    .card:hover{{border-color:#0969da}}
    .card-header{{display:flex;align-items:center;gap:10px;margin-bottom:14px}}
    .card-icon{{width:36px;height:36px;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:1.3rem}}
    .icon-stocks{{background:#1a3a5c}}.icon-fx{{background:#3a2a1a}}.icon-cmd{{background:#2a1a3a}}.icon-crypto{{background:#dafbe1}}
    .card-title{{font-weight:700;font-size:1rem;color:#1f2328}}
    .card-subtitle{{font-size:.75rem;color:#57606a}}
    .price-row{{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #d0d7de}}
    .price-row:last-of-type{{border-bottom:none}}
    .price-label{{font-size:.85rem;color:#57606a}}
    .price-value{{font-size:.95rem;font-weight:600;color:#1f2328}}
    .price-change{{font-size:1.3rem;margin-left:4px}}
    .up{{color:#1a7f37}}.down{{color:#cf222e}}
    .card-summary{{margin-top:14px;padding-top:14px;border-top:1px solid #d0d7de;font-size:.82rem;color:#57606a;line-height:1.65}}
    .beginner-box{{margin-top:12px;background:#ddf4ff;border:1px solid #54aeff;border-radius:8px;padding:10px 14px;font-size:.78rem;color:#1f6feb;line-height:1.7}}
    .beginner-box::before{{content:"🔰 初心者メモ　";font-weight:700;color:#0969da}}
    .chart-link-section{{text-align:center;margin-bottom:40px}}
    .chart-link-btn{{display:inline-flex;align-items:center;gap:10px;padding:16px 32px;background:linear-gradient(135deg,#ddf4ff,#f6f8fa);border:1px solid #0969da;border-radius:12px;color:#0969da;text-decoration:none;font-size:1rem;font-weight:600;transition:all .3s}}
    .chart-link-btn:hover{{background:#0969da;transform:translateY(-2px);box-shadow:0 4px 16px rgba(88,166,255,0.2)}}
    .chart-link-desc{{font-size:.8rem;color:#57606a;margin-top:8px}}
    /* トップニュース */
    .top-news{{background:linear-gradient(135deg,#ddf4ff,#f6f8fa);border:1px solid #0969da;border-radius:12px;padding:20px 24px;margin-bottom:32px}}
    .top-news-title{{font-size:1rem;font-weight:700;color:#0969da;margin-bottom:12px}}
    .news-item{{display:block;padding:10px 0;border-bottom:1px solid #d0d7de;text-decoration:none;transition:background .15s}}
    .news-item:last-child{{border-bottom:none}}
    .news-item:hover{{background:#ffffff;border-radius:6px;padding-left:8px}}
    .news-title{{display:block;font-size:.88rem;color:#1f2328;font-weight:600;line-height:1.5;margin-bottom:2px}}
    .news-meta{{display:block;font-size:.72rem;color:#57606a}}
    .news-sent{{margin-right:6px;font-size:1.3rem;vertical-align:middle}}
    .news-ai{{display:block;font-size:.78rem;color:#1f6feb;line-height:1.65;margin:6px 0 4px;padding:6px 10px;background:#f6f8fa;border-left:3px solid #1f6feb;border-radius:4px}}
    /* AI 投資判断セクション */
    .ai-analysis-section{{margin:24px 0 36px}}
    .ai-analysis-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:16px;margin-top:14px}}
    .ai-asset-card{{background:#ffffff;border:1px solid #d0d7de;border-radius:12px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.04)}}
    .ai-asset-header{{display:flex;align-items:center;gap:10px;margin-bottom:12px}}
    .ai-asset-icon{{font-size:1.6rem}}
    .ai-asset-name-wrap{{flex:1;min-width:0}}
    .ai-asset-name{{font-size:.95rem;font-weight:700;color:#1f2328}}
    .ai-asset-price{{font-size:.78rem;color:#57606a;margin-top:2px}}
    .ai-asset-sentiment{{font-size:.78rem;font-weight:700;padding:4px 10px;border-radius:12px;white-space:nowrap}}
    .ai-meter{{margin:10px 0 12px}}
    .ai-meter-track{{position:relative;height:8px;background:linear-gradient(90deg,#fee2e2 0%,#fef3c7 50%,#dcfce7 100%);border-radius:4px}}
    .ai-meter-dot{{position:absolute;top:50%;width:14px;height:14px;border-radius:50%;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.25);transform:translate(-50%,-50%)}}
    .ai-meter-labels{{display:flex;justify-content:space-between;font-size:.7rem;color:#57606a;margin-top:4px}}
    .ai-reason{{font-size:.82rem;color:#424a53;line-height:1.6}}
    .ai-reason strong{{color:#9a6700}}
    .news-empty{{font-size:.82rem;color:#6e7781;padding:8px 0}}
    footer{{background:#f6f8fa;border-top:1px solid #d0d7de;padding:20px 32px;text-align:center;font-size:.78rem;color:#6e7781}}
    footer a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
    .nav-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 28px}}
    .nav-btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;font-size:.95rem;font-weight:600;transition:all .2s;min-width:170px}}
    .nav-btn:hover{{border-color:#0969da;color:#0969da}}
    .nav-btn.current{{background:#1E3A6E;border-color:#1E3A6E;color:#fff}}
    .market-card-img{{width:100%;height:120px;object-fit:cover;object-position:top;display:block}}
    .a8-pc{{display:inline-block}}.a8-mobile{{display:none}}
    .hero-banner{{position:relative;border-radius:16px;overflow:hidden;margin-bottom:16px;box-shadow:0 4px 16px rgba(0,0,0,.08)}}
    .hero-img{{width:100%;height:auto;display:block;max-height:280px;object-fit:cover}}
    .hero-overlay{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(255,255,255,.85) 0%,rgba(255,255,255,.4) 60%,rgba(255,255,255,0) 100%);display:flex;align-items:center;padding:0 36px}}
    .hero-title{{font-size:2rem;font-weight:800;color:#0969da;margin-bottom:6px;text-shadow:0 1px 3px rgba(255,255,255,.8)}}
    .hero-sub{{font-size:1rem;color:#1f2328;font-weight:500;text-shadow:0 1px 2px rgba(255,255,255,.8)}}
    @media(max-width:600px){{
      /* 2026-07-29 スマホ読みやすさ改善（390x844 実測ベース）
         B3: rem基準を16→17px。本文の最小が11〜12pxで小さすぎたため底上げする。
             font-size のインライン指定が168箇所あり個別修正は非現実的なので、
             rem の基準ごと上げて一括で効かせる。代償はページ長 +6.7%（実測）。
         B2: タップ領域を44px以上へ（44px未満が51個あった）。 */
      html{{font-size:17px}}
      .nav-btn,.md-chip,.jump-bar a,.jump-bar button{{min-height:44px;display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box}}
      /* 2026-07-30 追加。単独コントロールを44pxへ（実測で 35個→21個）。
         ⚠️ 文中のインラインリンクは対象にしない。WCAG 2.5.8 は
         「文中にある／非対象テキストの行高に制約される」ターゲットを除外しており、
         強制的に44pxにすると本文の行送りが壊れる。残り21個のうち13個はこの除外に該当。 */
      #mwTickerFilters button,#tools a{{min-height:44px;display:inline-flex;align-items:center;justify-content:center;box-sizing:border-box}}
      #theme-toggle,#ss-btn{{min-width:44px;min-height:44px}}
      .header-inner{{flex-direction:column}}
      .nav-bar{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
      .nav-btn{{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}
      .hero-img{{max-height:140px;object-position:center}}
      .hero-overlay{{padding:0 18px;background:linear-gradient(180deg,rgba(255,255,255,.92) 0%,rgba(255,255,255,.7) 70%,rgba(255,255,255,.5) 100%)}}
      .hero-title{{font-size:1.3rem;margin-bottom:2px;text-shadow:0 1px 2px #fff,0 0 4px #fff}}
      .hero-sub{{font-size:.78rem;text-shadow:0 1px 2px #fff,0 0 3px #fff}}
      .market-card-img{{height:160px;object-position:top center}}
      .a8-pc{{display:none}}.a8-mobile{{display:inline-block}}
    }}
    /* ダークモード（明示ルール） */
    body.dark{{background:#0d1117!important;color:#e6edf3}}
    body.dark header{{background:linear-gradient(135deg,#161b22,#0d1117)!important;border-bottom-color:#30363d}}
    body.dark .header-meta,body.dark .header-meta span{{color:#8b949e}}
    body.dark .nav-btn{{background:#161b22!important;border-color:#30363d;color:#8b949e}}
    body.dark .nav-btn:hover{{border-color:#58a6ff;color:#58a6ff}}
    body.dark .nav-btn.current{{background:#2C4F8F!important;border-color:#58a6ff;color:#fff}}
    body.dark .hero-overlay{{background:linear-gradient(90deg,rgba(13,17,23,.85) 0%,rgba(13,17,23,.5) 60%,rgba(13,17,23,0) 100%)}}
    body.dark .hero-title{{color:#79c0ff;text-shadow:0 1px 3px rgba(13,17,23,.9)}}
    body.dark .hero-sub{{color:#e6edf3;text-shadow:0 1px 2px rgba(13,17,23,.9)}}
    body.dark .morning-digest{{background:#161b22;border-color:#30363d;border-left-color:#d4a017}}
    .rs-band{{background:#fff;border:1px solid #d0d7de;border-left:4px solid #8250df;border-radius:10px;padding:16px 22px;margin-bottom:16px}}
    .rs-lead{{font-size:.98rem;line-height:1.8;color:#1f2328;margin-bottom:10px}}
    .rs-stats{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}}
    .rs-stats div{{flex:1 1 90px;background:#f6f8fa;border-radius:8px;padding:8px 12px}}
    .rs-stats b{{display:block;font-size:1.25rem;color:#8250df}}
    .rs-stats span{{font-size:.78rem;color:#57606a}}
    .rs-today{{font-size:.9rem;margin-bottom:12px;line-height:1.7}}
    .rs-btns{{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}}
    @media(max-width:700px){{.rs-band{{padding:14px 14px}}.rs-btns{{grid-template-columns:1fr 1fr}}.rs-btns a{{font-size:.84rem;padding:9px 6px}}.rs-stats div{{padding:7px 9px}}.rs-stats b{{font-size:1.1rem}}}}
    .rs-btns a{{display:flex;align-items:center;justify-content:center;text-align:center;padding:10px 12px;border-radius:8px;border:1px solid #8250df;color:#8250df;font-weight:700;text-decoration:none;font-size:.9rem}}
    .rs-btns a.pri{{background:#8250df;color:#fff}}
    body.dark .rs-band{{background:#161b22;border-color:#30363d;border-left-color:#a371f7}}
    body.dark .rs-lead{{color:#e6edf3}}
    body.dark .rs-stats div{{background:#0d1117}}
    body.dark .rs-stats b{{color:#d2a8ff}} body.dark .rs-stats span{{color:#8b949e}}
    body.dark .rs-btns a{{border-color:#a371f7;color:#d2a8ff}} body.dark .rs-btns a.pri{{background:#8957e5;color:#fff}}
    body.dark .md-title{{color:#d4a017}}
    body.dark .md-sub{{color:#8b949e}}
    body.dark .md-line{{color:#c9d1d9}}
    body.dark .md-line b{{color:#e6edf3}}
    body.dark .md-up{{color:#3fb950}}
    body.dark .md-down{{color:#ff8080}}
    body.dark .md-chips{{border-top-color:#30363d}}
    body.dark .md-chip{{background:#0d1117;border-color:#30363d;color:#c9d1d9}}
    body.dark .md-fold summary{{color:#79c0ff}}
    body.dark .jump-bar a{{background:#161b22;border-color:#30363d;color:#8b949e}}
    body.dark .jump-bar a:hover{{border-color:#58a6ff;color:#58a6ff}}
    body.dark .md-chip b{{color:#ff8080}}
    body.dark .section-title{{color:#8b949e}}
    body.dark .card{{background:#161b22!important;border-color:#30363d}}
    body.dark .card:hover{{border-color:#58a6ff}}
    body.dark .card-title{{color:#e6edf3}}
    body.dark .card-subtitle{{color:#8b949e}}
    body.dark .price-row{{border-bottom-color:#30363d}}
    body.dark .price-label{{color:#8b949e}}
    body.dark .price-value{{color:#e6edf3}}
    body.dark .card-summary{{border-top-color:#30363d;color:#8b949e}}
    body.dark .beginner-box{{background:#0d1f2a!important;border-color:#1f6feb;color:#79c0ff}}
    body.dark .beginner-box::before{{color:#79c0ff}}
    body.dark .news-item:hover{{background:#1c2128}}
    body.dark .news-title{{color:#e6edf3}}
    body.dark .news-meta{{color:#8b949e}}
    body.dark .top-news{{background:linear-gradient(135deg,#0d2030,#0d1117)!important;border-color:#1f6feb}}
    body.dark .top-news-title{{color:#79c0ff}}
    body.dark footer{{background:#161b22!important;border-top-color:#30363d;color:#8b949e}}
    body.dark footer a{{color:#79c0ff}}
    body.dark #theme-toggle{{background:#161b22!important;border-color:#30363d;color:#fff}}
    body.dark .market-card-img,body.dark .hero-img{{filter:brightness(.85)}}
    /* インラインstyleで白背景になっている要素も上書き */
    body.dark a[style*="background:#ffffff"],body.dark a[style*="background:#fff"],body.dark div[style*="background:#ffffff"],body.dark div[style*="background:#fff"]{{background:#161b22!important;border-color:#30363d!important}}
    body.dark div[style*="background:#f6f8fa"]{{background:#0d1117!important}}
    body.dark div[style*="background:#ddf4ff"]{{background:#1a2030!important;border-color:#1f6feb!important}}
    body.dark div[style*="color:#1f2328"]{{color:#e6edf3!important}}
    body.dark div[style*="color:#57606a"]{{color:#8b949e!important}}
    body.dark .ad-slot{{background:#0d1117!important;border-color:#30363d!important}}
{TOP_LAYOUT_CSS}
  </style>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2552122294306014" crossorigin="anonymous"></script>
  <!-- A8.net広告タグはここに貼る予定 -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
{FRAME_STYLE_TAG}
</head>
<body>
<div id="reading-progress"></div>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;justify-content:center">🌙</button>
{brand_header("📰", "マーケットニュース", time_str, compact=True)}
<main>

  <!-- ナビゲーション -->
  <nav class="nav-bar">
    <a class="nav-btn current" href="index.html">🏠 トップページ</a>
    <a class="nav-btn" href="political-feed.html">🚨 政治発言ライブ</a>
    <a class="nav-btn" href="track-record.html">🧪 シグナル研究</a>
    <a class="nav-btn" href="calendar.html">📅 経済カレンダー</a>
    <a class="nav-btn" href="guides.html">📚 解説記事</a>
    <a class="nav-btn" href="guide-investment-books.html">📖 投資本</a>
    <a class="nav-btn" href="holdings.html">🏦 大量保有報告</a>
    <a class="nav-btn" href="market-health.html">🩺 市場健康度</a>
    <a class="nav-btn" href="hot-assets.html">🔥 出来高急増</a>
    <a class="nav-btn" href="charts.html">📈 150年チャート</a>
    <a class="nav-btn" href="youtube-summary.html">📺 YouTube要約</a>
  </nav>

  <!-- 🧭 ページ内ジャンプ（2026-07-04 トップ整理・案C） -->
  <div class="jump-bar">
    <a href="#market">💹 本日のマーケット</a>
    <a href="#ai">🤖 AI判断</a>
    <a href="#tools">🧮 計算ツール</a>
    <a href="calendar.html">📅 今週の予定</a>
  </div>

{index_band}
  <!-- ヒーロー画像 -->
  <div class="hero-banner">
    <img src="01_hero_tokyo_market_banner.png" alt="マーケットニュース" class="hero-img">
    <div class="hero-overlay">
      <div>
        <div class="hero-title"><span style="display:inline-block">お金の不安が消える、</span><span style="display:inline-block">毎朝の 5 分。</span></div>
        <div class="hero-sub"><span style="display:inline-block">投資の「定説」を、</span><span style="display:inline-block">データで確かめる日本人投資家サイト</span></div>
      </div>
    </div>
  </div>

{research_band}
  <!-- センチメントは帯の左端の1マスへ移した（2026-09-23・数字の二重表示をやめる） -->

{morning_digest}

  <!-- 📰更新履歴／📌指標プレビュー／📊週次戦略バナー
       2026-08-01: オーナー判断で**センチメント直下（＝2026-07-04「トップ整理・案C」より前の位置）へ戻す**。
       案Cではこの3つをマーケットカードより下へ移していたが、上に在る方が見やすいとのこと。
       ⚠️ 案Cで同時に**追加**された 🧭ジャンプバー と 🧮計算ツール導線 はそのまま残す＝**並び順だけ**を戻す。
       ⚠️ 騰落レシオのゲージは market-health へ移設したまま（跡地の1行リンクは下部に据え置き）。 -->
  <!-- 更新履歴 -->
  <div style="background:#f6f8fa;border:1px solid #d0d7de;border-left:4px solid #0969da;border-radius:8px;padding:14px 22px;margin-bottom:12px;font-size:.88rem;line-height:1.9">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:10px">
      <span style="color:#0969da;font-weight:700">📰 更新履歴</span>
      <a href="guides.html" style="color:#1f6feb;font-size:.8rem;font-weight:600;text-decoration:none">📚 記事一覧 →</a>
    </div>
    <div style="color:#424a53">
{update_history_first}
      <details style="margin-top:4px"><summary style="cursor:pointer;color:#0969da;font-size:.8rem;font-weight:600;list-style-position:inside">最近の更新をもっと見る</summary><div style="margin-top:4px">
{update_history_rest}
      </div></details>
    </div>
  </div>

  <!-- ⚡ 最新マーケットニュース
       2026-08-01: オーナー判断で **📰更新履歴の直下** へ移動。
       旧位置＝2つ目の広告枠の下（4カードよりさらに下）で埋もれていた。鮮度が売りの枠なので上へ。
       中身は build_news_ticker_section()＝閲覧時に JS が news-ticker.json を fetch するので
       HTML 再生成なしで最新化される（毎時 news-ticker.yml が JSON を更新）。 -->
{news_ticker_section}

  {indicator_preview_banner}
  {weekly_strategy_banner}


{top_rankings}
  {top3_block}

  {ai_analysis_html}
{money_flow}
  <!-- A8広告枠①（トップページ・お金の流れの下＝2026-09-23 移動）-->
  <div class="ad-gap" style="padding:14px;background:#ffffff;border:1px solid #d0d7de;border-radius:10px;text-align:center">
    <div style="font-size:.7rem;color:#6e7781;letter-spacing:.12em;margin-bottom:8px">広告 / PR</div>
    <a class="a8-pc" href="https://px.a8.net/svt/ejp?a8mat=4B1WM4+D44RHU+4SM6+614CX" rel="nofollow"><img border="0" width="728" height="90" alt="" src="https://www25.a8.net/svt/bgt?aid=260429404793&amp;wid=001&amp;eno=01&amp;mid=s00000022371001013000&amp;mc=1"></a><img class="a8-pc" border="0" width="1" height="1" src="https://www12.a8.net/0.gif?a8mat=4B1WM4+D44RHU+4SM6+614CX" alt="">
    <a class="a8-mobile" href="https://px.a8.net/svt/ejp?a8mat=4B1WM4+D44RHU+4SM6+5ZEMP" rel="nofollow"><img border="0" width="320" height="50" alt="" src="https://www25.a8.net/svt/bgt?aid=260429404793&amp;wid=001&amp;eno=01&amp;mid=s00000022371001005000&amp;mc=1"></a><img class="a8-mobile" border="0" width="1" height="1" src="https://www13.a8.net/0.gif?a8mat=4B1WM4+D44RHU+4SM6+5ZEMP" alt="">
  </div>

  <!-- 今日のカード -->
  <p class="section-title" id="market">本日のマーケット</p>
  <div class="cards-grid">
    <div class="card" style="overflow:hidden;padding:0">
      <img src="08_market_stock.png" alt="株式市場" class="market-card-img">
      <div style="padding:20px">
        <div class="card-header">
          <div class="card-icon icon-stocks">🗾</div>
          <div><div class="card-title">株式市場</div><div class="card-subtitle">日本株・米国株</div></div>
        </div>
        <div class="price-row"><span class="price-label">日経平均</span><span class="price-value">{fmt_price(nk, 0, suffix='円')} {fmt_change(nk_chg)}</span></div>
        <div class="price-row"><span class="price-label">S&amp;P500</span><span class="price-value">{fmt_price(sp, 2)} {fmt_change(sp_chg)}</span></div>
        <div class="beginner-box">日経平均は日本を代表する225社の株価の平均です。上がると「日本経済が好調」のサイン。S&P500はアメリカの代表的な500社の指数で、世界経済の体温計ともいわれます。</div>
      </div>
    </div>
    <div class="card" style="overflow:hidden;padding:0">
      <img src="09_market_fx.png" alt="為替FX" class="market-card-img">
      <div style="padding:20px">
        <div class="card-header">
          <div class="card-icon icon-fx">💱</div>
          <div><div class="card-title">為替（FX）</div><div class="card-subtitle">ドル円・ユーロ円</div></div>
        </div>
        <div class="price-row"><span class="price-label">USD/JPY</span><span class="price-value">{fmt_price(fx, 2, suffix='円')} {fmt_change(fx_chg)}</span></div>
        <div class="price-row"><span class="price-label">EUR/JPY</span><span class="price-value">{fmt_price(efx, 2, suffix='円')} {fmt_change(efx_chg)}</span></div>
        <div class="beginner-box">1ドルを買うのに何円必要かを示します。数字が大きいほど「円安（ドル高）」。円安は輸出企業に有利ですが、輸入品や旅行が割高になります。</div>
      </div>
    </div>
    <div class="card" style="overflow:hidden;padding:0">
      <img src="10_market_commodity.png" alt="コモディティ" class="market-card-img">
      <div style="padding:20px">
        <div class="card-header">
          <div class="card-icon icon-cmd">🛢️</div>
          <div><div class="card-title">コモディティ</div><div class="card-subtitle">原油・金</div></div>
        </div>
        <div class="price-row"><span class="price-label">WTI原油</span><span class="price-value">{fmt_price(oil, 2, prefix='$', suffix='/bbl')} {fmt_change(oil_chg)}</span></div>
        <div class="price-row"><span class="price-label">金（スポット）</span><span class="price-value">{fmt_price(gld, 2, prefix='$', suffix='/oz')} {fmt_change(gld_chg)}</span></div>
        <div class="beginner-box">原油価格が上がるとガソリンや電気代に影響します。金は「有事の金」と呼ばれ、世界が不安定なときに買われる安全資産です。金が上がるときは要注意サインのことも。</div>
      </div>
    </div>
    <div class="card" style="overflow:hidden;padding:0">
      <img src="11_market_crypto.png" alt="暗号資産" class="market-card-img">
      <div style="padding:20px">
        <div class="card-header">
          <div class="card-icon icon-crypto">₿</div>
          <div><div class="card-title">暗号資産</div><div class="card-subtitle">BTC・ETH</div></div>
        </div>
        <div class="price-row"><span class="price-label">Bitcoin (BTC)</span><span class="price-value">{fmt_price(btc, 0, prefix='$')} {fmt_change(btc_chg)}</span></div>
        <div class="price-row"><span class="price-label">Ethereum (ETH)</span><span class="price-value">{fmt_price(eth, 2, prefix='$')} {fmt_change(eth_chg)}</span></div>
        <div class="beginner-box">ビットコインは世界最大の暗号資産で「デジタルゴールド」とも呼ばれます。イーサリアムはスマートコントラクト技術の基盤で、NFTやDeFiに使われます。値動きが大きいので注意が必要です。</div>
      </div>
    </div>
  </div>

  <!-- 🧮 常設ツール導線（2026-07-04 固定・生成テンプレに埋め込み＝消えない） -->
  <div id="tools" style="background:#ddf4ff;border:1px solid #54aeff;border-radius:8px;padding:10px 16px;margin-bottom:12px;font-size:.9rem;display:flex;align-items:center;flex-wrap:wrap;gap:8px">
    <span style="color:#0969da;font-weight:700;white-space:nowrap;margin-right:4px">🧮 計算ツール</span>
    <a href="guide-compound-sim.html" style="color:#0969da;background:#ffffff;border:1px solid #54aeff;padding:5px 13px;border-radius:16px;font-size:.82rem;font-weight:600;text-decoration:none;white-space:nowrap">💰 複利シミュレーター</a>
    <a href="guide-breakeven-calc.html" style="color:#0969da;background:#ffffff;border:1px solid #54aeff;padding:5px 13px;border-radius:16px;font-size:.82rem;font-weight:600;text-decoration:none;white-space:nowrap">⚖️ 損益分岐勝率</a>
    <a href="guide-fee-impact.html" style="color:#0969da;background:#ffffff;border:1px solid #54aeff;padding:5px 13px;border-radius:16px;font-size:.82rem;font-weight:600;text-decoration:none;white-space:nowrap">🧾 手数料インパクト</a>
    <a href="guide-goal-calc.html" style="color:#0969da;background:#ffffff;border:1px solid #54aeff;padding:5px 13px;border-radius:16px;font-size:.82rem;font-weight:600;text-decoration:none;white-space:nowrap">🎯 目標逆算</a>
    <a href="guide-withdrawal-sim.html" style="color:#0969da;background:#ffffff;border:1px solid #54aeff;padding:5px 13px;border-radius:16px;font-size:.82rem;font-weight:600;text-decoration:none;white-space:nowrap">🏖️ 取り崩し</a>
    <a href="guide-kuse-check.html" style="color:#0969da;background:#ffffff;border:1px solid #54aeff;padding:5px 13px;border-radius:16px;font-size:.82rem;font-weight:600;text-decoration:none;white-space:nowrap">🧠 クセ診断</a>
    <a href="guide-broker-compare.html" style="color:#0969da;background:#ffffff;border:1px solid #54aeff;padding:5px 13px;border-radius:16px;font-size:.82rem;font-weight:600;text-decoration:none;white-space:nowrap">🏦 証券会社の比較</a>
  </div>

  <!-- 騰落レシオ: 2026-07-04 トップ整理で market-health へ移設（ゲージはあちらに常設） -->
  <div style="font-size:.82rem;color:#57606a;margin:0 4px 12px">📊 騰落レシオ（東証プライム）は <a href="market-health.html" style="color:#0969da;font-weight:600">市場の温度ページ</a> でご覧ください →</div>

{featured_guides}
  <div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:26px 30px;margin-top:28px">
    <h2 style="font-size:1.25rem;color:#2C4F8F;margin:0 0 12px;border-bottom:1px solid #d0d7de;padding-bottom:8px">📘 時短投資ラボでできること</h2>
    <p style="font-size:.96rem;color:#424a53;line-height:1.85;margin-bottom:14px">時短投資ラボは、日本人投資家のための情報サイトです。単なる市場データの寄せ集めではなく、<strong>「市場データ」＋「独自の解説」＋「AIシグナルの透明な成績公開」</strong>を一つにまとめ、投資家が<strong>感情に振り回されず、規律と平常心で判断できるようになる</strong>ことを目指しています。主に次のことができます。</p>
    <ul style="margin:6px 0 16px 0;padding:0;list-style:none;color:#424a53;font-size:.95rem;line-height:1.8">
      <li style="margin-bottom:10px">🧪 <strong><a href="track-record.html" style="color:#0969da">シグナル研究（成績と検証を隠さず公開）</a></strong> — 投資の「定説」や売買の合図が本当に効くのかを、見つけた条件を登録してから、その後のデータで確かめ直し、<strong>うまくいかなかった結果も</strong>そのまま公開しています。いま確かめていることは<a href="track-record.html#map" style="color:#0969da">「いま検証中のこと」</a>で、しくみは<a href="guide-how-we-research.html" style="color:#0969da">「はじめての方へ」</a>で見られます。</li>
      <li style="margin-bottom:10px">📚 <strong><a href="guides.html" style="color:#0969da">解説記事（49本以上）</a></strong>でじっくり学ぶ — <strong>投資心理（損切り・メンタル）／リスク管理（ポジションサイジング）／テクニカル分析（移動平均・RSI・MACD・ボリンジャー等）／経済指標</strong>を、手描きの図解つきで初心者〜中上級まで二層構造で解説。</li>
      <li style="margin-bottom:10px">🩺 <strong>市場の“温度”を読む</strong> — <a href="market-health.html" style="color:#0969da">市場の温度</a>・<a href="vix.html" style="color:#0969da">VIX恐怖指数</a>・<a href="calendar.html" style="color:#0969da">経済カレンダー</a>・<a href="hot-assets.html" style="color:#0969da">出来高急増</a>を、データだけでなく<strong>「読み方・活用法」つき</strong>で。</li>
      <li>🚨 <a href="political-feed.html" style="color:#0969da">要人の発言</a>・<a href="youtube-summary.html" style="color:#0969da">YouTube要約</a>など、忙しい個人投資家の<strong>情報収集の時間を短縮</strong>する機能も。</li>
    </ul>
    <p style="font-size:.86rem;color:#57606a;margin-bottom:8px">▶ はじめての方は <a href="guide-how-we-research.html" style="color:#0969da">はじめての方へ（このサイトのしくみ）</a> ／ <a href="guides.html" style="color:#0969da">解説記事一覧</a> ／ <a href="about.html" style="color:#0969da">運営者情報</a> もどうぞ。</p>
    <p style="font-size:.8rem;color:#6e7781;margin:0">※ 当サイトは情報提供を目的としており、特定銘柄の売買推奨や投資助言ではありません。投資判断はご自身の責任で行ってください。</p>
  </div>

  <!-- A8広告枠②（トップページ・本文の最後）。2026-09-23 オーナー判断で①（松井証券FX）と別の広告主＝DMM株に。
       部品は記事と同じ inject_ads.build_block＝表示した1枚だけ計測（PC/SP 両方を置いて隠す旧方式の二重計測を避ける）-->
{AD2_BLOCK}

</main>
<footer>
  <p>データソース: Yahoo Finance (yfinance) &nbsp;|&nbsp;
  <a href="https://marketwatch-jp.com/">marketwatch-jp.com</a> &nbsp;|&nbsp;
  本データは自動取得・表示であり、投資助言ではありません。</p>
  <p style="margin-top:8px">
  <a href="about.html">運営者情報</a> &nbsp;|&nbsp;
  <a href="privacy.html">プライバシーポリシー</a> &nbsp;|&nbsp;
  <a href="contact.html">お問い合わせ</a></p>
<p data-disclaimer="kinsho-v1" style="margin-top:10px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.78rem;color:#6e7781;line-height:1.6">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
</footer>
<script>(function(){{var hasExplicit=false;try{{var ss=document.styleSheets;for(var i=0;i<ss.length;i++){{try{{if(ss[i].ownerNode&&ss[i].ownerNode.getAttribute&&ss[i].ownerNode.getAttribute('data-mw-scoped')==='widget'){{continue}}var r=ss[i].cssRules||ss[i].rules;if(!r)continue;for(var j=0;j<r.length;j++){{if(r[j].selectorText&&/body\.dark[^-]/.test(r[j].selectorText+' ')){{hasExplicit=true;break}}}}}}catch(e){{}}if(hasExplicit)break}}}}catch(e){{}}if(!hasExplicit){{var s=document.createElement('style');s.textContent='body.dark{{background:#0d1117!important;color:#e6edf3!important}}body.dark header,body.dark footer,body.dark nav.nav-bar{{background:#161b22!important;color:#e6edf3!important;border-color:#30363d!important}}body.dark .nav-btn{{background:#161b22!important;border-color:#30363d!important;color:#8b949e!important}}body.dark .nav-btn:hover{{border-color:#58a6ff!important;color:#58a6ff!important}}body.dark .nav-btn.current{{background:#2C4F8F!important;border-color:#58a6ff!important;color:#fff!important}}body.dark .header-title,body.dark .header-meta,body.dark .header-meta span{{color:#e6edf3!important}}body.dark a{{color:#79c0ff!important}}body.dark h1,body.dark h2,body.dark h3,body.dark h4{{color:#e6edf3!important}}body.dark p,body.dark li,body.dark td{{color:#c9d1d9!important}}body.dark hr{{border-color:#30363d!important}}body.dark th{{background:#0d1117!important;color:#79c0ff!important}}body.dark #theme-toggle{{background:#161b22!important;border-color:#30363d!important;color:#fff!important}}body.dark *[style*="background:#fff"]:not(img),body.dark *[style*="background:#ffffff"]:not(img),body.dark *[style*="background-color:#fff"]:not(img),body.dark *[style*="background-color:#ffffff"]:not(img),body.dark *[style*="background:#f6f8fa"]:not(img),body.dark *[style*="background-color:#f6f8fa"]:not(img){{background:#161b22!important}}body.dark *[style*="border:1px solid #d0d7de"],body.dark *[style*="border-color:#d0d7de"]{{border-color:#30363d!important}}body.dark *[style*="color:#1f2328"],body.dark *[style*="color:#57606a"],body.dark *[style*="color:#6e7781"],body.dark *[style*="color:#424a53"]{{color:#e6edf3!important}}';document.head.appendChild(s)}}function setTheme(t){{document.body.classList.toggle('dark',t==='dark');var b=document.getElementById('theme-toggle');if(b)b.textContent=t==='dark'?'☀️':'🌙';try{{localStorage.setItem('theme',t)}}catch(e){{}}}}window.toggleTheme=function(){{setTheme(document.body.classList.contains('dark')?'light':'dark')}};var t='light';try{{t=localStorage.getItem('theme')||'light'}}catch(e){{}}setTheme(t);}})();</script>
<script src="site-search.js" defer></script>
</body>
</html>"""


# ─────────────────────────────────────────
# 🆕 2026-11-05 トップの新しいデザイン（第1段階・オーナーが見本を承認）
#   環境変数 HOME_V2=1 のときだけ main() が build_html の代わりに build_home_v2 を使う。
#   既定はオフ＝本番の index.html は今のまま（build_html には手を入れていない）。
#   中身のデータは今のトップと同じ関数・同じファイルから取る（数字の出どころを二つにしない）:
#     数字3つ＝research_map.collect と _latest_signal_lab（build_research_band と同じ）／
#     値動き＝BAND_ITEMS と main() の data／予定＝find_upcoming_events と ECONOMIC_EVENTS_2026／
#     新着＝build_html の _history_items（ソースから読む＝publish_article.py の書き込み先は1か所のまま）＋
#     build_weekly_history_item／日本株＝jp-rankings.json／通貨の強弱＝fetch_currency_strength。
#   部品が作れないときはその部品だけ消える（トップ全体は止めない）。
# ─────────────────────────────────────────
SITE_NAME_V2 = SITE_NAME   # サイト名の単一の真実は apply_site_frame.SITE_NAME（2026-11-05 オーナー決定「時短投資ラボ」・商標確認済み）

# ナビ（上の6つ）と「もっと見る」の小さな一覧。並びの単一の真実は apply_site_frame（記事の新しい枠も同じ並び）
HOME_V2_NAV = NAV_V2
HOME_V2_MORE = NAV_V2_MORE
# よく読まれている解説（固定の6枚）: (ファイル, 札の色, 札, 題名, 一言)
HOME_V2_PICKS = [
    ("guide-nisa.html", "teal", "制度", "新NISAの基本ガイド", "制度のしくみと、長く続けるための考え方"),
    ("guide-nikkei-vs-topix.html", "blue", "投資の基礎", "日経平均とTOPIXの違い", "2026年10月からの TOPIX の見直しまで"),
    ("guide-bonds-interest-rates.html", "blue", "投資の基礎", "金利が上がると債券はどうなる？", "債券の値段と金利の関係を図で"),
    ("guide-yen-carry-trade.html", "amber", "為替", "円キャリートレードとは", "円安と急な円高のしくみ"),
    ("guide-bank-stocks-2026-05.html", "coral", "業種", "日銀の利上げで銀行株は？", "メガバンクと地方銀行の違い"),
    ("guide-investment-books.html", "teal", "本", "投資本の系統別ガイド", "入門から偉人の哲学まで、9つの系統で"),
]
# 🆕 2026-12-08 テーマ別に読む（オーナー「対策Aを進めて」＝アクセス減の対策）。新しいトップで本文が約半分・
#   ページ内リンクが 76→42 に減り、検索で探される定番の解説（「〇〇とは」）への入口が6枚だけになっていた。
#   よく読まれている解説（HOME_V2_PICKS）とは重ねない。記事はすべて検索に出す設定（noindex でない）のもの。
#   (見出し, 一覧の行き先＝guides.html の欄, [(ファイル, リンクの文字), ...])
HOME_V2_THEMES = [
    ("市場の温度を測る", "guides.html#cat-metrics", [
        ("guide-vix.html", "VIX恐怖指数とは"),
        ("guide-buffett-indicator.html", "バフェット指数とは"),
        ("guide-fear-greed.html", "恐怖と強欲指数とは"),
    ]),
    ("経済指標の読み方", "guides.html#cat-econ", [
        ("guide-us-cpi.html", "米CPI（消費者物価指数）とは"),
        ("guide-fomc.html", "FOMCとは"),
        ("guide-us-gdp.html", "米GDP速報値とは"),
    ]),
    ("チャートの読み方", "guides.html#cat-tech", [
        ("guide-dow-theory.html", "ダウ理論とは"),
        ("guide-bollinger-bands.html", "ボリンジャーバンドとは"),
        ("guide-fibonacci.html", "フィボナッチリトレースメントとは"),
        ("guide-stochastics.html", "ストキャスティクスとは"),
    ]),
    ("制度と税金", "guides.html#cat-basics", [
        ("guide-ideco.html", "iDeCoのしくみと節税"),
        ("guide-investment-tax.html", "投資の税金（株・FX・金・ビットコイン）"),
    ]),
    ("損を小さくする", "guides.html#cat-risk", [
        ("guide-loss-cut.html", "損切りができない理由"),
        ("guide-position-sizing.html", "ポジションサイジングの基本"),
    ]),
    ("シリーズで読む", "guides.html", [
        ("guide-tse-series-index.html", "東証のしくみ（総目次）"),
        ("guide-scam-series-index.html", "投資詐欺から身を守る（総目次）"),
        ("guide-entry-series-index.html", "エントリー方法の研究"),
        ("guide-sore-honto.html", "それ、本当？ 定説シミュレーター"),
    ]),
]
# 予定のカウントダウン（今のトップの「今日の3行」と同じ4つ）: (指標名に含まれる文字, 国)
_V2_COUNTDOWN = [("米CPI", "us"), ("FOMC（結果発表）", "us"), ("日銀会合（結果発表）", "jp"), ("米雇用統計", "us")]
_V2_FLAG = {"jp": "🇯🇵", "us": "🇺🇸", "eu": "🇪🇺", "uk": "🇬🇧", "cn": "🇨🇳", "au": "🇦🇺"}
_V2_CUR = {"USD": ("🇺🇸", "米ドル"), "EUR": ("🇪🇺", "ユーロ"), "GBP": ("🇬🇧", "ポンド"),
           "JPY": ("🇯🇵", "円"), "AUD": ("🇦🇺", "豪ドル")}
_V2_LOGO = LOGO_V2_SVG   # ロゴの単一の真実は apply_site_frame（記事の新しい枠も同じ絵）
_V2_SEARCH_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
                   '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>')
# 見た目（見本 mock.css の明るい版）。暗い表示は今のサイトと同じ仕組み＝body.dark（🌙 ボタン・localStorage "theme"）
# ※ プレーン文字列（f-string ではない）。🆕 2026-12-22 オーナー承認の新しい案＝今日の結論・今日の5分・今日の問い・検証の動き
HOME_V2_CSS = """
:root{--bg:#ffffff;--surface:#f5f8fc;--line:#dbe3ee;--ink:#1b2433;--muted:#526075;--faint:#7b879a;
  --brand:#1766d6;--brand-ink:#ffffff;--link:#1263cc;--up:#16884a;--down:#d9363e;--chip:#edf2f9;
  --teal:#0b8f82;--amber:#c97a00;--coral:#e0493f;
  --t-blue:#eaf3ff;--t-teal:#e4f6f2;--t-amber:#fff3dc;--t-coral:#fdecea;--radius:14px;
  --band:#1766d6;--band-dn:#0b3b85;--band-sub:#e3eeff;--axis:#7fb0f5;--sun:#ffc83d;--sun-bg:#ffc83d;--navy:#14233f;--on-navy:#ffffff}
body.dark{--bg:#0e141c;--surface:#151d28;--line:#283444;--ink:#e7edf5;--muted:#a1adbd;--faint:#7f8b9b;
  --brand:#5b9dff;--brand-ink:#0e141c;--link:#7fb2ff;--up:#4cc77a;--down:#ff7a72;--chip:#1b2533;
  --teal:#3cc7b8;--amber:#f0b24a;--coral:#ff7a6e;
  --t-blue:#13233a;--t-teal:#102c2a;--t-amber:#2e2410;--t-coral:#351c1b;
  --band:#143c7c;--band-dn:#7fa6dd;--band-sub:#d3e2fb;--axis:#5f8dd0;--sun-bg:#3d300d;--navy:#e7edf5;--on-navy:#14233f;color-scheme:dark}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.75 'Noto Sans JP','Hiragino Sans','Yu Gothic',system-ui,sans-serif;overflow-wrap:anywhere}
a{color:var(--link);text-decoration:none}a:hover{text-decoration:underline}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px}
#ss-btn{display:none!important}
/* ヘッダー */
.hd{border-bottom:1px solid var(--line);background:var(--bg);position:sticky;top:0;z-index:50}
.hd-in{display:flex;align-items:center;gap:8px;min-height:60px}
.logo{display:flex;align-items:center;gap:10px;color:var(--ink);font-weight:700;font-size:19px;letter-spacing:.02em}
.logo:hover{text-decoration:none}
.logo svg{width:30px;height:30px;flex:none}
.hd-sp{flex:1}
.icon-btn{width:40px;height:40px;border-radius:999px;border:1px solid var(--line);background:var(--bg);color:var(--muted);display:grid;place-items:center;cursor:pointer;font-size:17px;line-height:1;padding:0}
.icon-btn:hover{background:var(--surface)}
.icon-btn svg{width:18px;height:18px}
.nav-row{display:flex;align-items:flex-start;gap:4px;padding:0 0 8px}
.nav{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none;flex:1 1 auto;min-width:0;margin:0 0 0 -4px}
.nav::-webkit-scrollbar{display:none}
.nav a,.nav-more>summary{flex:none;padding:6px 12px;border-radius:8px;color:var(--ink);font-size:14.5px;font-weight:500;white-space:nowrap}
.nav a:hover,.nav-more>summary:hover{background:var(--surface);text-decoration:none}
.nav a.cur{background:var(--t-blue);color:var(--brand);font-weight:700}
.nav-more{position:relative;flex:none}
.nav-more>summary{list-style:none;cursor:pointer;color:var(--muted)}
.nav-more>summary::-webkit-details-marker{display:none}
.nav-more[open]>summary{background:var(--chip);color:var(--ink)}
.nav-more ul{position:absolute;right:0;top:calc(100% + 6px);z-index:60;min-width:200px;margin:0;padding:6px;list-style:none;background:var(--bg);border:1px solid var(--line);border-radius:12px;box-shadow:0 8px 24px rgba(15,30,60,.16)}
.nav-more li a{display:block;padding:8px 12px;border-radius:8px;color:var(--ink);font-size:14.5px;white-space:nowrap}
.nav-more li a:hover{background:var(--surface);text-decoration:none}
/* 最初の画面＝今日の結論と値動き（2026-12-22 新しい案） */
.hero-band{background:var(--band);color:#fff}
.hero{padding-block:36px 40px;display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.12fr);gap:32px 56px;align-items:center}
.hero-band .when{margin:0 0 12px;font-weight:700}
.hero h1{font-size:clamp(28px,3.3vw,36px);line-height:1.4;margin:0 0 14px;text-wrap:balance;word-break:auto-phrase}
.hero h1 span{display:block}
.hero p.lead{margin:0 0 22px;font-size:16.5px;color:#fff}
.cta{display:flex;flex-wrap:wrap;align-items:center;gap:10px 20px}
.cta .go{background:var(--sun);color:#14233f;font-weight:700;font-size:17px;padding:11px 26px;border-radius:999px}
.cta .go:hover{text-decoration:none;opacity:.92}
.cta .sub{color:#fff;font-weight:700;text-decoration:underline;padding:10px 0}
.moves h2{font-size:16px;margin:0 0 6px}
.mv{display:grid;grid-template-columns:6.2em minmax(0,1fr) 4.9em;gap:10px;align-items:center;min-height:44px}
.mv .n{font-weight:700;font-size:14.5px;line-height:1.3;white-space:nowrap}
.mv .v{font-size:13px;line-height:1.3;color:var(--band-sub);font-variant-numeric:tabular-nums}
.mv .tr{position:relative;align-self:stretch}
.mv .tr::before{content:"";position:absolute;left:var(--ax);top:0;bottom:0;width:2px;background:var(--axis)}
.mv .tr i{position:absolute;top:11px;bottom:11px;background:#fff;border-radius:0 5px 5px 0}
.mv .tr i.dn{background:var(--band-dn);border-radius:5px 0 0 5px}
.hero-band .mv .c{color:#fff;text-align:right;font-weight:700;font-size:16.5px;white-space:nowrap;font-variant-numeric:tabular-nums}
.moves .note{color:var(--band-sub);font-size:13px}
.who{margin:18px 0 0;font-size:14.5px;color:var(--muted)}
/* 今日の5分 */
.five{margin:34px 0 44px}
.five-hd{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.five-hd h2,.big-h{font-size:26px;line-height:1.4;margin:0}
.five-left{font-weight:700;margin:0}
.track{position:relative;height:26px;margin:10px 0 24px}
.track::before{content:"";position:absolute;inset:10px 0;border-radius:3px;background:var(--line)}
.track i{position:absolute;left:0;top:10px;bottom:10px;width:var(--p,0%);border-radius:3px;background:var(--brand)}
.track b{position:absolute;top:0;left:var(--q,0px);width:26px;height:26px;border-radius:50%;background:var(--sun);border:5px solid var(--navy)}
.five-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.3fr);gap:32px 48px}
.five-l{display:flex;flex-direction:column;gap:30px}
.five h3{font-size:19px;margin:0 0 8px}
.five h3 small{font-size:14px;font-weight:400;margin-left:4px}
.pts{list-style:none;margin:0;padding:0}
.pts li{margin:0 0 6px}
.readbtn{min-height:44px;margin-top:12px;padding:0 20px;border-radius:999px;border:2px solid var(--brand);background:var(--bg);color:var(--link);font-family:inherit;font-weight:700;font-size:15px;cursor:pointer}
.readbtn[aria-pressed=true]{background:var(--brand);color:var(--brand-ink)}
.quiz{background:var(--sun-bg);border-radius:20px;padding:clamp(20px,3vw,32px);display:flex;flex-direction:column;gap:12px}
.quiz p{margin:0}
.quiz .rule{font-size:clamp(18px,2vw,21px);font-weight:700;line-height:1.6}
.quiz .ask{font-size:17px;font-weight:700}
.quiz .pre{margin:auto 0;display:flex;flex-direction:column;gap:12px}
.opts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.opts button{min-height:56px;border:0;border-radius:12px;background:var(--navy);color:var(--on-navy);font-family:inherit;font-weight:700;font-size:16.5px;cursor:pointer;padding:6px}
.ans{display:flex;flex-direction:column;gap:12px}
.verdict{font-size:19px;font-weight:700}
.gates{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.gates li{background:var(--bg);border-radius:10px;padding:8px 10px;font-size:13.5px;line-height:1.5}
.gates b{display:block;font-size:15px}
.gates li.ng{background:var(--navy);color:var(--on-navy)}
.quiz .fine{font-size:13px;line-height:1.6}
.quiz a{color:var(--navy);font-weight:700;text-decoration:underline}
.fin{margin-top:28px;background:var(--navy);color:var(--on-navy);border-radius:16px;padding:20px 24px;display:flex;flex-wrap:wrap;justify-content:space-between;gap:6px 24px}
.fin b{font-size:19px}
button:focus-visible,a:focus-visible,summary:focus-visible{outline:3px solid var(--sun);outline-offset:2px}
/* 変わったこと・答えに近い検証 */
.lab-band{background:var(--t-blue);padding:40px 0 44px}
.lab-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:36px 56px}
.lab-grid .big-h{font-size:22px}
.lab-grid .note{color:var(--muted);font-size:13px;margin:-8px 0 14px}
.lab-grid .cap{margin:2px 0 14px;color:var(--muted);font-size:14.5px}
.chg{list-style:none;margin:0;padding:0}
.chg li{display:grid;grid-template-columns:4.6em minmax(0,1fr);gap:12px;margin:0 0 14px;line-height:1.6}
.chg .k{align-self:start;text-align:center;font-size:13.5px;font-weight:700;border-radius:6px;padding:2px 0;background:var(--brand);color:var(--brand-ink)}
.chg .k.end{background:var(--navy);color:var(--on-navy)}
.chg small{display:block;color:var(--muted);font-size:13.5px}
.near{display:flex;flex-direction:column;gap:18px}
.near-h{display:flex;justify-content:space-between;align-items:flex-end;gap:14px;line-height:1.55;font-weight:700}
.near-h span{flex:none;font-weight:400;font-size:14.5px}
.near .rail{position:relative;height:12px;border-radius:6px;background:var(--bg);margin-top:8px}
.near .rail i{position:absolute;left:0;top:0;bottom:0;border-radius:6px;background:var(--brand)}
.near .rail b{position:absolute;top:-4px;width:20px;height:20px;margin-left:-10px;border-radius:50%;background:var(--sun);border:4px solid var(--navy)}
.stats{display:flex;flex-wrap:wrap;gap:8px 28px;margin:26px 0 0;padding:0;list-style:none;color:var(--muted);font-size:14px}
.stats b{color:var(--ink);font-size:18px;margin-right:6px}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin:24px 0}
.grid1{display:grid;grid-template-columns:1fr;gap:16px;margin:24px 0}
.card{border:1px solid var(--line);border-radius:var(--radius);padding:18px 20px;background:var(--bg);min-width:0}
.card h2{font-size:17px;margin:0 0 10px;display:flex;align-items:center;flex-wrap:wrap;gap:4px 8px;line-height:1.5}
.card h2 small{font-size:12px;font-weight:400;color:var(--faint)}
.card ul{margin:0;padding-left:1.1em}
.card li{margin:3px 0}
.card.k-blue{background:var(--t-blue);border-color:transparent}
.card.k-amber{background:var(--t-amber);border-color:transparent}
.card.k-amber .step{background:var(--amber)}
.more-link{display:inline-block;margin-top:10px;margin-right:14px;font-size:14px;font-weight:600}
.note{font-size:12px;color:var(--faint);margin:8px 0 0}
.up{color:var(--up)}.down{color:var(--down)}.na{color:var(--faint)}
.sched{list-style:none;margin:0;padding:0!important}
.sched li{display:flex;gap:10px;padding:5px 0;margin:0;border-bottom:1px dashed var(--line)}
.sched li:last-child{border-bottom:0}
.sched .d{flex:none;width:56px;color:var(--muted);font-size:14px}
.sched .hot{color:var(--coral);font-weight:700}
details.fold{margin-top:10px}
details.fold>summary{cursor:pointer;color:var(--link);font-weight:600;font-size:14px;list-style:none;display:inline-block}
details.fold>summary::-webkit-details-marker{display:none}
details.fold>summary::after{content:" ▾"}
details.fold[open]>summary::after{content:" ▴"}
/* 資産ごとの見立て（今の AI 投資判断の部品をそのまま入れる） */
.ai-analysis-section{margin:10px 0 0}
.ai-analysis-section .section-title{font-size:13px;color:var(--muted);margin:0 0 8px}
.ai-analysis-section .section-title span{color:var(--faint)!important}
.ai-analysis-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px}
.ai-asset-card{background:var(--bg);border:1px solid var(--line);border-radius:12px;padding:12px 14px}
.ai-asset-header{display:flex;align-items:center;gap:8px;margin-bottom:8px}
.ai-asset-icon{font-size:1.3rem}
.ai-asset-name-wrap{flex:1;min-width:0}
.ai-asset-name{font-size:.92rem;font-weight:700}
.ai-asset-price{font-size:.75rem;color:var(--muted)}
.ai-asset-sentiment{font-size:.74rem;font-weight:700;padding:3px 9px;border-radius:12px;white-space:nowrap}
.ai-meter{margin:8px 0 10px}
.ai-meter-track{position:relative;height:8px;background:linear-gradient(90deg,#fee2e2 0%,#fef3c7 50%,#dcfce7 100%);border-radius:4px}
.ai-meter-dot{position:absolute;top:50%;width:14px;height:14px;border-radius:50%;border:2px solid #fff;box-shadow:0 1px 4px rgba(0,0,0,.25);transform:translate(-50%,-50%)}
.ai-meter-labels{display:flex;justify-content:space-between;font-size:.7rem;color:var(--muted);margin-top:4px}
.ai-reason{font-size:.82rem;color:var(--ink);line-height:1.6}
.ai-reason strong{color:var(--amber)}
/* 新着・解説 */
.sec{margin:32px 0}
.sec h2{font-size:20px;margin:0 0 12px}
.list{list-style:none;margin:0;padding:0;border-top:1px solid var(--line)}
.list li{display:flex;gap:12px;align-items:baseline;padding:11px 0;border-bottom:1px solid var(--line)}
.list li a{min-width:0}
.list time{flex:none;font-size:13px;color:var(--faint);width:44px}
.tag{flex:none;font-size:11px;font-weight:700;padding:2px 9px;border-radius:999px;background:var(--chip);color:var(--muted);white-space:nowrap}
.tag.res{background:var(--t-teal);color:var(--teal)}.tag.co{background:var(--t-amber);color:var(--amber)}.tag.nw{background:var(--t-blue);color:var(--brand)}
.themes{display:grid;grid-template-columns:repeat(3,1fr);gap:28px 36px}
.theme-hd{display:flex;justify-content:space-between;align-items:baseline;gap:8px;margin:0 0 4px;padding-bottom:6px;border-bottom:3px solid var(--brand)}
.theme h3{font-size:17px;margin:0;color:var(--ink)}
.theme ul{list-style:none;margin:0;padding:0}
.theme li{padding:6px 0;border-bottom:1px dashed var(--line);font-size:14.5px;line-height:1.5}
.theme li:last-child{border-bottom:0}
.theme-more{flex:none;font-size:13px;font-weight:600}
.picks{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:0 36px}
.picks li{border-top:1px solid var(--line);padding:10px 0;line-height:1.55}
.picks a{font-weight:700}
.picks span{display:block;font-size:13.5px;color:var(--muted)}
/* 日本株・通貨 */
.ico{display:inline-grid;place-items:center;width:28px;height:28px;border-radius:8px;flex:none}
.ico svg{width:16px;height:16px}
.ico.teal{background:var(--t-teal);color:var(--teal)}.ico.coral{background:var(--t-coral);color:var(--coral)}
.tbl{width:100%;border-collapse:collapse;font-size:14px}
.tbl td{padding:6px 0;border-bottom:1px solid var(--line)}
.tbl td.r{text-align:right;white-space:nowrap;font-weight:600;font-variant-numeric:tabular-nums}
.tbl td.s{color:var(--faint);font-size:12px;padding-left:8px;white-space:nowrap}
.bars{list-style:none;margin:0;padding:0!important}
.bars li{display:grid;grid-template-columns:84px 1fr 58px;white-space:nowrap;gap:8px;align-items:center;padding:4px 0;margin:0;font-size:14px}
.bars li>span:last-child{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}
.bar{height:8px;border-radius:4px;background:var(--surface);position:relative;overflow:hidden}
.bar::after{content:"";position:absolute;left:50%;top:0;bottom:0;width:1px;background:var(--line)}
.bar i{position:absolute;top:0;bottom:0;border-radius:4px}
/* 最新マーケットニュース（今の外部の見出しの一覧を閉じた形で） */
.news-v2{border:1px solid var(--line);border-radius:var(--radius);margin:32px 0;background:var(--bg)}
.news-v2>summary{cursor:pointer;list-style:none;padding:14px 20px;display:flex;align-items:center;flex-wrap:wrap;gap:4px 10px}
.news-v2>summary::-webkit-details-marker{display:none}
.news-v2>summary h2{font-size:17px;margin:0}
.news-v2>summary small{font-size:12px;color:var(--faint)}
.news-v2>summary::after{content:"開く ▾";margin-left:auto;font-size:13px;font-weight:600;color:var(--link)}
.news-v2[open]>summary::after{content:"閉じる ▴"}
.news-v2 .inner{padding:0 20px 16px}
.news-v2 .inner div[style*="background:#ffffff"]{background:transparent!important;border:0!important;padding:0!important;margin:0!important}
.news-v2 .inner div[style*="background:#ffffff"]>div:first-child>span:first-child{display:none}
body.dark .news-v2 #mwTickerList a{color:var(--link)!important}
body.dark .news-v2 #mwTickerList>div{border-bottom-color:var(--line)!important}
body.dark .news-v2 #mwTickerList>div>span:first-child,body.dark .news-v2 #mwTickerList>div>span:last-child,
body.dark .news-v2 #mwTickerMeta,body.dark .news-v2 .inner span[style*="color:#6e7781"]{color:var(--muted)!important}
/* メルマガ（MailerLite のフォームはそのまま。見た目だけ合わせる） */
html body.v2 .nl-v2 .mw-newsletter{max-width:none;margin:32px 0;padding:0}
html body.v2 .nl-v2 .mw-newsletter .ml-form-embedWrapper{background:var(--t-teal);border:0;border-radius:var(--radius)}
html body.v2 .nl-v2 .mw-newsletter .ml-form-embedBody{padding:22px;display:flex;flex-wrap:wrap;gap:16px;align-items:center}
html body.v2 .nl-v2 .mw-newsletter .ml-form-embedContent{flex:1 1 300px;margin:0;min-width:0}
html body.v2 .nl-v2 .mw-newsletter .mw-nl-badge{color:var(--teal);background:var(--bg);border-color:transparent}
html body.v2 .nl-v2 .mw-newsletter .ml-form-embedContent h4{color:var(--ink);font-size:17px}
html body.v2 .nl-v2 .mw-newsletter .ml-form-embedContent p{color:var(--muted);font-size:14px}
html body.v2 .nl-v2 .mw-newsletter .ml-block-form{flex:1 1 280px;display:flex;flex-wrap:wrap;gap:8px;align-items:stretch;min-width:0}
html body.v2 .nl-v2 .mw-newsletter .ml-form-formContent{flex:1 1 200px;min-width:0}
html body.v2 .nl-v2 .mw-newsletter .ml-form-fieldRow{margin:0}
html body.v2 .nl-v2 .mw-newsletter .ml-form-fieldRow input{background:var(--bg);color:var(--ink);border-color:var(--line);border-radius:10px}
html body.v2 .nl-v2 .mw-newsletter .ml-form-embedSubmit{flex:0 0 auto}
html body.v2 .nl-v2 .mw-newsletter .ml-form-embedSubmit button{width:auto;min-height:44px;padding:10px 20px;border-radius:10px;background:var(--brand);color:var(--brand-ink)}
html body.v2 .nl-v2 .mw-newsletter .ml-form-successContent h4{color:var(--up)}
html body.v2 .nl-v2 .mw-newsletter .ml-form-successContent p{color:var(--muted)}
/* 広告の表示は読める大きさと濃さで（2026-12-22 コンプラ点検） */
body.v2 .mw-ad .mw-ad-label{font-size:13px;color:var(--muted)}
/* フッター */
.ft{border-top:1px solid var(--line);margin-top:40px;padding:24px 0 40px;color:var(--muted);font-size:13.5px}
.ft nav{display:flex;flex-wrap:wrap;gap:6px 18px;margin-bottom:12px}
.ft nav a{color:var(--muted)}
.ft p{margin:6px 0}
@media (max-width:900px){
  .hero,.five-grid,.lab-grid{grid-template-columns:1fr}
  .themes,.picks{grid-template-columns:1fr 1fr}
}
@media (max-width:640px){
  body{font-size:15.5px}
  .hero{padding-block:24px 28px;gap:24px}
  .mv{min-height:40px}
  .mv .tr i{top:9px;bottom:9px}
  .five{margin:26px 0 34px}
  .opts,.gates{grid-template-columns:1fr 1fr}
  .grid2{grid-template-columns:1fr}
  .themes,.picks{gap:20px 18px}
  .picks{row-gap:0}
  .picks span,.near>div:nth-child(n+4){display:none}
  .icon-btn{width:44px;height:44px}
  .nav a,.nav-more>summary{padding:9px 12px}
  .news-v2>summary,.news-v2 .inner{padding-left:16px;padding-right:16px}
  .card{padding:16px}
}
"""

# 🌙 暗い表示（今のサイトと同じ localStorage "theme"・body.dark）／🔍 検索（site-search.js の窓を開く）／もっと見るを閉じる
HOME_V2_JS = """<script>(function(){
var tb=document.getElementById('theme-toggle');
function setTheme(t){document.body.classList.toggle('dark',t==='dark');if(tb){tb.textContent=t==='dark'?'\\u2600\\ufe0f':'\\ud83c\\udf19';tb.setAttribute('aria-pressed',t==='dark'?'true':'false')}try{localStorage.setItem('theme',t)}catch(e){}}
window.toggleTheme=function(){setTheme(document.body.classList.contains('dark')?'light':'dark')};
var t='light';try{t=localStorage.getItem('theme')||'light'}catch(e){}
setTheme(t);
if(tb)tb.addEventListener('click',window.toggleTheme);
var sb=document.getElementById('v2-search');
if(sb)sb.addEventListener('click',function(){var b=document.getElementById('ss-btn');if(b){b.click()}else{location.href='guides.html'}});
var more=document.querySelector('.nav-more');
document.addEventListener('click',function(e){if(more&&more.open&&!more.contains(e.target))more.open=false});
document.addEventListener('keydown',function(e){if(e.key==='Escape'&&more&&more.open)more.open=false});
/* 今日の5分：読んだ印はこのブラウザの中だけに残す（日付が変わると始めから） */
function get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}}
function put(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}
var five=document.getElementById('today');
if(five){
  var day=five.getAttribute('data-day'),st=get('mw-five');
  if(!st||st.day!==day)st={day:day,done:{}};
  var steps=[].slice.call(five.querySelectorAll('[data-step]'));
  var left=document.getElementById('five-left'),fin=document.getElementById('five-fin'),track=five.querySelector('.track');
  var ans=document.getElementById('quiz-ans'),opts=document.getElementById('quiz-opts'),qid=ans?ans.getAttribute('data-q'):'';
  if(st.q!==qid){st.q=qid;delete st.pick;if(ans)delete st.done.quiz}
  var draw=function(){
    var all=0,got=0;
    steps.forEach(function(s){var m=+s.getAttribute('data-min'),k=s.getAttribute('data-step'),on=!!st.done[k];all+=m;if(on)got+=m;
      var b=s.querySelector('.readbtn');if(b){b.hidden=false;b.setAttribute('aria-pressed',on?'true':'false');b.textContent=on?'読みました':'読んだ'}});
    var p=all?got/all*100:0;
    track.hidden=false;track.style.setProperty('--p',p+'%');track.style.setProperty('--q','calc('+p+'% - '+(p*.26)+'px)');
    left.textContent=got>=all?'読み終わりました':'あと'+(all-got)+'分';fin.hidden=got<all;
    if(ans&&opts){var pk=st.pick;ans.hidden=!pk;opts.hidden=!!pk;document.getElementById('quiz-ask').hidden=!!pk;
      if(pk)document.getElementById('quiz-hit').textContent=pk===ans.getAttribute('data-a')?'予想どおりです。':'予想と違いました。'}
  };
  steps.forEach(function(s){var b=s.querySelector('.readbtn');if(b)b.addEventListener('click',function(){var k=s.getAttribute('data-step');st.done[k]=!st.done[k];put('mw-five',st);draw()})});
  if(opts)opts.addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;st.pick=b.getAttribute('data-v');st.done.quiz=true;put('mw-five',st);draw();ans.focus()});
  draw();
}
/* 前に来たときから変わったこと：前に来た日もこのブラウザの中だけに残す */
var chg=document.getElementById('changes');
if(chg){
  var n=new Date(),p2=function(x){return(x<10?'0':'')+x},today=n.getFullYear()+'-'+p2(n.getMonth()+1)+'-'+p2(n.getDate());
  var v=get('mw-visit')||{cur:today};
  if(v.cur!==today){v={cur:today,prev:v.cur}}
  put('mw-visit',v);
  if(v.prev){
    var k=0,cnt={s:3,e:2},li=[].slice.call(chg.querySelectorAll('li'));
    li.forEach(function(x){var t=x.getAttribute('data-k'),show=x.getAttribute('data-d')>=v.prev&&cnt[t]>0;x.hidden=!show;if(show){k++;cnt[t]--}});
    var d=v.prev.split('-');
    document.getElementById('chg-h').textContent='前に来たときから変わったこと';
    document.getElementById('chg-cap').textContent='前回：'+(+d[1])+'月'+(+d[2])+'日'+(k?'':'。それから新しく始めた検証・終えた検証はありません。');
  }
}
})();</script>"""


def _index_builder():
    """index.html を作る関数を選ぶ。環境変数 HOME_V2=1 のときだけ新しい版（既定は今の build_html）。"""
    return build_home_v2 if os.environ.get("HOME_V2", "").strip() == "1" else build_html


def _v2_get(data, key):
    """main() の data から (値, 前日の値, 変化率%) を取る。形がおかしければ全部 None。"""
    v = (data or {}).get(key)
    if isinstance(v, (tuple, list)) and len(v) >= 3:
        return v[0], v[1], v[2]
    return None, None, None


def _v2_signed(v, digits=2):
    """+1.23 / −1.23（マイナスは読みやすい − の字）。"""
    return f"{v:+.{digits}f}".replace("-", "−")


def _v2_part(name, fn, *args, **kwargs):
    """部品を作る。失敗したらその部品だけ空にする（トップ全体は止めない）。"""
    try:
        return fn(*args, **kwargs)
    except Exception as e:  # noqa: BLE001 — トップは本番出力。部品の不具合で止めない
        print(f"  ⚠️ 新しいトップの部品「{name}」を作れませんでした: {e}")
        return ""


def _v2_vix_level(v):
    """VIX の水準のことば（今のトップの「今日の3行」と同じ区切り）。"""
    if v < 13:
        return "きわめて落ち着いた水準"
    if v < 17:
        return "落ち着いた水準"
    if v < 22:
        return "やや神経質な水準"
    if v < 30:
        return "警戒水準"
    return "強い警戒水準"


def _v2_stats():
    """最初の画面の数字3つ（build_research_band と同じ数え方）。作れなければ []。"""
    import research_map
    m = research_map.collect()
    n_journal, _latest = _latest_signal_lab()
    return [(m["n_active"], "いま追っている仮説"), (n_journal, "研究日誌（毎朝1本）"),
            (len(m["ended"]), "終わった検証")]


def _v2_ticker(data):
    """値動きの8つ（動きの大きい順の左右の棒）。値が無いときは「—」で最後に置く。"""
    rows = []
    for key, name, _sym, dec in BAND_ITEMS:
        last, _prev, chg = _v2_get(data, key)
        rows.append((name, f"{last:,.{dec}f}" if last is not None else "—", chg))
    rows.sort(key=lambda x: -abs(x[2]) if x[2] is not None else 1)
    chgs = [c for *_x, c in rows if c is not None]
    up, dn = max([c for c in chgs if c > 0] or [0]), max([-c for c in chgs if c < 0] or [0])
    span = (up + dn) or 1
    ax = dn / span * 100                       # 0の線の位置（左＝下げ・右＝上げ。同じ幅のものさし）
    cells = []
    for name, price, chg in rows:
        if chg is None:
            bar, c = "", '<div class="c na">—</div>'
        else:
            w = abs(chg) / span * 100
            left = ax if chg >= 0 else ax - w
            cls = "up" if chg > 0 else "dn" if chg < 0 else "na"
            bar = f'<i class="{cls}" style="left:{left:.1f}%;width:{w:.1f}%"></i>'
            arrow = "▲" if chg > 0 else "▼" if chg < 0 else "±"
            c = f'<div class="c {cls}">{arrow}{abs(chg):.2f}%</div>'
        cells.append(f'<div class="mv"><div><div class="n">{name}</div><div class="v">{price}</div></div>'
                     f'<div class="tr" style="--ax:{ax:.1f}%" aria-hidden="true">{bar}</div>{c}</div>')
    return "\n      ".join(cells)


def _v2_dir(chg):
    """上げ／下げ／ほぼ横ばい（±0.1%未満）。値が無ければ None。"""
    if chg is None:
        return None
    return "ほぼ横ばい" if abs(chg) < 0.1 else "上げ" if chg > 0 else "下げ"


def _v2_headline(data, now_jst):
    """今日の結論（値動きと次の大きな発表の2文）。値段と日程だけから機械で作る＝見通しや意見は書かない。"""
    jp = _v2_dir(_v2_get(data, "nikkei")[2])
    us = [_v2_get(data, k)[2] for k in ("dow", "sp500", "nasdaq")]
    us = [c for c in us if c is not None]
    if not us:
        usd = None
    elif all(c >= 0.1 for c in us):
        usd = "上げ"
    elif all(c <= -0.1 for c in us):
        usd = "下げ"
    else:
        usd = "ほぼ横ばい" if all(abs(c) < 0.1 for c in us) else "まちまち"
    if jp and usd:
        first = f"日経平均も米国株も{jp}。" if jp == usd else f"日経平均は{jp}、米国株は{usd}。"
    elif jp or usd:
        first = f"日経平均は{jp}。" if jp else f"米国株は{usd}。"
    else:
        first = "今日の値動きと予定。"
    today = now_jst.date()
    todays = [e for e in find_upcoming_events(now_jst, days_ahead=0) if e["date"] == today]
    todays.sort(key=lambda e: e.get("importance") != "high")
    nxt = _v2_next_events(today)
    if todays:
        name = todays[0]["name"].split("（")[0]
        second = f"今日は{name}{'など' if len(todays) > 1 else ''}の発表。"
    elif nxt:
        second = f"次の大きな発表は{nxt[0][0].month}月{nxt[0][0].day}日。"
    else:
        second = ""
    return first, second


def _v2_points(data, label, vix_val, rankings=None, cs=None):
    """要点（3行まで）＝いちばん動いたもの・日本株の値上がりと値下がりの数・通貨。足りなければ地合い。事実とデータだけ。"""
    lines = []
    movers = [(nm, _v2_get(data, k)[2]) for k, nm, *_r in BAND_ITEMS]
    movers = [m for m in movers if m[1] is not None]
    if movers:
        nm, c = max(movers, key=lambda x: abs(x[1]))
        lines.append(f"いちばん動いたのは<b>{nm}</b>（{abs(c):.2f}%の{'上げ' if c > 0 else '下げ' if c < 0 else '動き'}）。")
    b = (rankings or {}).get("breadth") or {}
    if b.get("up") is not None and b.get("down") is not None:
        try:
            a = datetime.strptime(str(rankings.get("asof")), "%Y-%m-%d")
            when = f"（{a.month}/{a.day}の終値）"
        except ValueError:
            when = ""
        lines.append(f"日本株の主な{html.escape(str(rankings.get('universe', '')))}銘柄は、<b>値上がり{b['up']}・値下がり{b['down']}</b>{when}。")
    cur = sorted(((v, c) for c, v in (cs or {}).items() if v is not None and c in _V2_CUR), reverse=True)
    if len(cur) >= 2:
        lines.append(f"通貨は<b>{_V2_CUR[cur[0][1]][1]}が強く、{_V2_CUR[cur[-1][1]][1]}が弱い</b>（直近24時間）。")
    if movers and len(lines) < 3:
        lines.append(f"地合いは「<b>{html.escape(label)}</b>」（日経平均・S&amp;P500・金・ビットコインの上げ下げの数から判定）。")
    return lines[:3]


# 今日の問い＝最新の研究日誌が取り上げた決まりが「8つの確かめ」をいくつ通ったか。
# 🔑 トップ（広告のあるページ）に成績の数字（もうけ・勝率）は出さない（2026-09-26 法務チェック）＝通った数だけを問う
_V2_GATES = [("explore", "探す期間", "決まりを選ぶのに使った古い期間で、でたらめに入るより良いか"),
             ("eras", "時代", "3つの時代に分けても崩れないか"),
             ("instruments", "銘柄の広がり", "半分以上の銘柄で通じるか"),
             ("neighbors", "隣の値", "決まりの数字を少しずらしても通じるか"),
             ("markets", "別の市場", "似た別の市場でも通じるか"),
             ("confirm", "確かめる期間", "選ぶのに使っていない新しい期間でも通じるか"),
             ("cost", "費用2倍", "売り買いの費用を2倍にしても残るか"),
             ("frequency", "回数", "これから確かめられるだけの回数が出るか")]


def _v2_quiz():
    """今日の問いの中身。最新の研究日誌 → claims の method_date → method-lab.json のその日の決まり、とたどる
    （番号と日付の対応をここで決めない）。どれかが欠けたら None＝問いの代わりに研究日誌への案内を出す。"""
    _n, latest = _latest_signal_lab()
    if not latest:
        return None
    fn, title, _date = latest
    out = {"href": fn, "title": research_band_title(title, fn), "gates": None}
    num = re.search(r"guide-signal-lab-(\d+)\.html", fn).group(1)
    try:
        with open(f"drafts/labnotes/lab-{num}-method-claims.json", encoding="utf-8") as f:
            day = json.load(f)["method_date"]
        with open("method-lab.json", encoding="utf-8") as f:
            ch = json.load(f)["batches"][day]["chosen"]
        gates = ch["gates"]
        if all(isinstance(gates.get(k), bool) for k, *_r in _V2_GATES):
            out.update(gates=gates, rule=ch["name"], exit=ch["exit_ja"], num=num)
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"  ⚠️ 今日の問いのデータがありません（研究日誌への案内だけ出します）: {e!r}")
    return out


def _v2_quiz_html():
    q = _v2_quiz()
    if not q:
        return ""
    link = f'<a href="{html.escape(q["href"])}">くわしい記録を読む（{html.escape(q["title"])}）</a>'
    if not q["gates"]:
        return f'''<section class="quiz" data-v2="quiz" data-step="quiz" data-min="3">
        <h3>今日の研究日誌<small>3分</small></h3>
        <p class="rule">{html.escape(q["title"])}</p>
        <p>{link}</p>
        <div><button class="readbtn" type="button" hidden>読んだ</button></div>
      </section>'''
    n = sum(q["gates"][k] for k, *_r in _V2_GATES)
    a = "5" if n <= 5 else str(n)
    lost = [(nm, d) for k, nm, d in _V2_GATES if not q["gates"][k]]
    verdict = f"8つのうち{n}つを通り、{len(lost)}つで落ちました。" if lost else "過去のデータでの8つの確かめは通りました。ただし、これから先も通じるかはまだ分かりません。"
    after = ("落ちたのは" + "、".join(f"「{nm}」（{d}）" for nm, d in lost) + "です。8つ全部を通ったものだけを、これからのデータで数える検証に進めます。この決まりは進めません。"
             if lost else "確かめたのは過去のデータだけです。新しいデータで通じなくなることもあります。結論は、これからのデータで決めた数がそろうまで出しません。売買の合図ではありません。")
    cells = "".join(f'<li{"" if q["gates"][k] else " class=" + chr(34) + "ng" + chr(34)}>{nm}<b>{"通った" if q["gates"][k] else "落ちた"}</b></li>'
                    for k, nm, _d in _V2_GATES)
    names = "".join(f"<li>{nm}<b>？</b></li>" for _k, nm, _d in _V2_GATES)
    opts = "".join(f'<button type="button" data-v="{v}">{t}</button>'
                   for v, t in (("5", "5つ以下"), ("6", "6つ"), ("7", "7つ"), ("8", "8つ全部")))
    return f'''<section class="quiz" data-v2="quiz" data-step="quiz" data-min="3">
        <h3>今日の問い<small>3分</small></h3>
        <p>機械が過去のデータで試した、売買の決まりの1つです（研究の題材で、売買の推奨ではありません）。</p>
        <p class="rule">{html.escape(q["rule"])}。{html.escape(q["exit"])}</p>
        <div class="pre" id="quiz-ask"><ul class="gates">{names}</ul>
          <p class="ask">8つの確かめのうち、いくつ通ったと思いますか？</p></div>
        <div class="opts" id="quiz-opts">{opts}</div>
        <div class="ans" id="quiz-ans" data-q="{q["num"]}" data-a="{a}" tabindex="-1" hidden>
          <p class="verdict"><span id="quiz-hit"></span>{verdict}</p>
          <ul class="gates">{cells}</ul>
          <p>{after}</p>
          <p>{link}</p>
        </div>
        <noscript><p>答えは記事の中にあります。{link}</p></noscript>
        <p class="fine">過去のデータで確かめた研究の記録です。将来の成績を約束するものでも、売買をすすめるものでもありません。ATRは、ふだんの1日の値動きの幅のことです。</p>
      </section>'''


_V2_CAT = {"jp": "日本株", "fx": "為替", "index": "株価指数・先物", "commodity": "金・銀・原油・ビットコイン", "all": "すべての市場に共通"}


def _v2_studies():
    """前向きの検証の一覧（検証中リストと同じ research_map.collect_studies）。"""
    import research_map
    return research_map.collect_studies(".", research_map.collect())["verify"]


def _v2_near(studies, n=4):
    """答えに近い検証＝「いまの数／決めた数」が1つに決まるものだけを、割合の大きい順に n 件。
    進み具合の文（collect_studies の progress）から読む。数がいくつも並ぶ研究は、どれか1つを選ばずに外す。"""
    out = []
    for s in studies:
        m = re.match(r"([^（]*)（(?:それぞれ)?(\d+)(件|回|営業日|晩)で1回だけ判定", s.get("progress") or "")
        if not m:
            continue
        got = re.findall(r"(\d+)(件|回|営業日|晩)", m.group(1))
        goal, unit = int(m.group(2)), m.group(3)
        if len(got) != 1 or got[0][1] != unit or not 0 < int(got[0][0]) < goal:
            continue
        out.append((s["name"], int(got[0][0]), goal, unit))
    out.sort(key=lambda x: -x[1] / x[2])
    return out[:n]


def _v2_changes(studies, now_jst, days=30):
    """始めた検証・終えた検証（新しい順）。[(日付, 種類, 題名, 市場)]。成績は出さない。
    画面では JS が「前に来た日」より後だけに絞る（JS が無い・初めての人には新しい始めた3件・終えた2件）。"""
    import verified_list
    lo, hi = (now_jst - timedelta(days=days)).strftime("%Y-%m-%d"), now_jst.strftime("%Y-%m-%d")
    rows = [(s["since"], "始めた", s["name"], s.get("cat")) for s in studies]
    rows += [(x["on"], "終えた", x["name"], x.get("cat")) for x in verified_list.RETIRED]
    rows = [x for x in rows if re.fullmatch(r"\d{4}-\d\d-\d\d", x[0] or "") and lo <= x[0] <= hi]
    rows.sort(key=lambda x: x[0], reverse=True)
    return rows


def _v2_lab_html(now_jst):
    """変わったこと・答えに近い検証・数字3つ の帯。"""
    studies = _v2_part("検証の一覧", _v2_studies) or []
    changes = _v2_part("変わったこと", _v2_changes, studies, now_jst) or []
    near = _v2_near(studies)
    stats = _v2_part("数字3つ", _v2_stats) or []
    cols = []
    if changes:
        room, lis = {"s": 3, "e": 2}, ""            # 始めた3件・終えた2件まで（JS も同じ数）
        for d, k, nm, cat in changes:
            t = "e" if k == "終えた" else "s"
            room[t] -= 1
            lis += (f'<li data-d="{d}" data-k="{t}"{" hidden" if room[t] < 0 else ""}><span class="k{" end" if t == "e" else ""}">{k}</span>'
                    f'<div>{html.escape(nm)}<small>{_V2_CAT.get(cat, "")}・{int(d[5:7])}月{int(d[8:])}日</small></div></li>')
        cols.append(f'''<section data-v2="changes">
        <h2 class="big-h" id="chg-h">最近の検証の動き</h2>
        <p class="cap" id="chg-cap">始めた検証と、終えた検証です。</p>
        <p class="note">題名は、試している・試し終えた決まりの中身です。効くと分かったものではなく、売買の推奨でもありません。</p>
        <ul class="chg" id="changes">{lis}</ul>
        <a class="more-link" href="research-list.html">終えた理由も見る →</a>
      </section>''')
    if near:
        rows = "".join(
            f'<div><div class="near-h">{html.escape(nm)}<span>{a} / {b}{u}</span></div>'
            f'<div class="rail" aria-hidden="true"><i style="width:{a / b * 100:.1f}%"></i><b style="left:{a / b * 100:.1f}%"></b></div></div>'
            for nm, a, b, u in near)
        cols.append(f'''<section data-v2="near">
        <h2 class="big-h">答えに近い検証</h2>
        <p class="cap">決めた数がそろうまで、結論は出しません。数は集まった件数で、成績の良し悪しではありません。</p>
        <div class="near">{rows}</div>
        <a class="more-link" href="research-list.html">いま確かめていることをすべて見る →</a>
      </section>''')
    if not cols and not stats:
        return ""
    st = ('<ul class="stats">' + "".join(f"<li><b>{n}本</b>{t}</li>" for n, t in stats) + "</ul>") if stats else ""
    return f'''
<div class="lab-band" data-v2="lab">
  <div class="wrap">
    <div class="lab-grid">
      {"".join(cols)}
    </div>
    {st}
  </div>
</div>
'''


def _v2_next_events(today):
    """米CPI・FOMC・日銀・雇用統計の、次の日（今日より後）。[(日付, 国, 名前)] 近い順。"""
    nxt = []
    for sub, _c in _V2_COUNTDOWN:
        best = None
        for ed, c, _imp, n, _desc in dated_economic_events():   # 年またぎ＝12月の発表が済んだら翌年1月を出す
            if sub not in n:
                continue
            if ed > today and (best is None or ed < best[0]):
                best = (ed, c, n)
        if best:
            nxt.append(best)
    return sorted(nxt, key=lambda x: x[0])


def _v2_schedule(now_jst):
    """② 今日と、この先の予定（今日の指標＋CPI・FOMC・日銀・雇用統計の次の日）と、今ある案内のリンク。"""
    today = now_jst.date()
    rows = []
    todays = [e for e in find_upcoming_events(now_jst, days_ahead=0) if e["date"] == today]
    for e in todays[:3]:
        rows.append(f'<li><span class="d hot">今日</span><span>{_V2_FLAG.get(e["country"], "")} '
                    f'{html.escape(e["name"])}</span></li>')
    if len(todays) > 3:
        rows.append(f'<li><span class="d hot">今日</span><span>ほか{len(todays) - 3}件</span></li>')
    if not todays:
        rows.append('<li><span class="d">今日</span><span>主な経済指標の予定はありません</span></li>')
    nxt = _v2_next_events(today)
    for ed, c, n in nxt:
        rows.append(f'<li><span class="d">{ed.month}/{ed.day}</span><span>{_V2_FLAG.get(c, "")} '
                    f'{html.escape(n)}（あと{(ed - today).days}日）</span></li>')
    links = ['<a class="more-link" href="calendar.html">経済カレンダー →</a>']
    wk_file, _wk_date = _find_latest_weekly_article()
    if wk_file:
        links.append(f'<a class="more-link" href="{html.escape(wk_file)}">今週の投資戦略 →</a>')
    if _load_indicator_results(now_jst):
        links.append('<a class="more-link" href="preview.html">指標の結果速報 →</a>')
    elif any(e.get("importance") == "high" for e in find_upcoming_events(now_jst, days_ahead=3)):
        links.append('<a class="more-link" href="preview.html">発表前の見どころ →</a>')
    return "\n        ".join(rows), "".join(links)


def _history_items_from_build_html():
    """build_html の中の _history_items（更新履歴の手書きの一覧）をソースから読む。
    publish_article.py が足す先は build_html の中の1か所だけ＝ここで写しを持たない。"""
    import ast
    import inspect
    import textwrap
    import warnings
    with warnings.catch_warnings():   # build_html の中の JS の正規表現が出す SyntaxWarning（もとからある）を黙らせる
        warnings.simplefilter("ignore", SyntaxWarning)
        tree = ast.parse(textwrap.dedent(inspect.getsource(build_html)))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "_history_items"
                                                for t in node.targets):
            return [dict(x) for x in ast.literal_eval(node.value)]
    return []


def _v2_new_items(now_jst, n=5):
    """新着＝今の更新履歴と同じ並べ方（手書きの一覧＋週次戦略・日付の新しい順）の最新 n 件。
    返り値: [(日付 'M/D', 札のクラス, 札の名前, ファイル, 題名)]"""
    items = _history_items_from_build_html()
    wk = build_weekly_history_item(now_jst)
    if wk:
        items.append(wk)
    items.sort(key=lambda x: x["date"], reverse=True)  # 安定ソート＝同日は手書きを先に（build_html と同じ）
    out = []
    for it in items[:n]:
        m = re.search(r'<a href="([^"]+)"[^>]*>(.*?)</a>', it.get("line", ""), re.S)
        if not m:
            continue
        href = m.group(1)
        title = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        if href.startswith("guide-signal-lab-"):
            # トップ（広告のあるページ）に成績の数字を出さない＝研究の帯と同じ切り方（法務チェック 2026-09-26）
            cls, tag, title = "res", "研究日誌", research_band_title(title, href)
        elif href.startswith("guide-company-"):
            cls, tag = "co", "企業"
            code = re.match(r"guide-company-(\d{4})-", href)
            if code and code.group(1) not in title:
                title = f"{title}（{code.group(1)}）"
        elif href.startswith("guide-news-"):
            cls, tag = "nw", "ニュース"
        else:
            cls, tag = "", "解説"
        try:
            d = datetime.strptime(it["date"], "%Y-%m-%d")
            when = f"{d.month}/{d.day}"
        except (KeyError, ValueError):
            when = ""
        out.append((when, cls, tag, href, title))
    return out


def _v2_jp_card(path):
    """日本株の動き（値上がり上位3・値下がり上位3・値上がり値下がりの数・強い業種と弱い業種）。
    データは build_top_rankings・build_sector_panel と同じ jp-rankings.json。無ければ空文字。"""
    import unicodedata
    d = _load_rankings(path)
    if not d:
        return ""

    def _row(r):
        pct = (r.get("pct") or 0) * 100
        cls = "up" if pct > 0 else "down" if pct < 0 else ""
        nm = html.escape(unicodedata.normalize("NFKC", str(r.get("name", ""))))
        return (f'<tr><td>{nm}</td><td class="r {cls}">{_v2_signed(pct)}%</td>'
                f'<td class="s">{html.escape(str(r.get("sector", "")))}</td></tr>')

    rows = [_row(r) for r in (d.get("gainers") or [])[:3]] + [_row(r) for r in (d.get("losers") or [])[:3]]
    if not rows:
        return ""
    asof = str(d.get("asof", ""))
    try:
        _a = datetime.strptime(asof, "%Y-%m-%d")
        asof = f"{_a.month}/{_a.day}"
    except ValueError:
        pass
    facts = ""
    b = d.get("breadth") or {}
    if b:
        facts += f'値上がり{b.get("up", 0)}・値下がり{b.get("down", 0)}。'
    ok = sorted((s for s in (d.get("sectors") or []) if s.get("n", 0) >= 5), key=lambda s: -s.get("avg", 0))
    if ok:
        top = ok[:3]
        bot = [s for s in ok[-3:] if s not in top][::-1]   # 弱い順
        facts += "強かった業種＝" + "・".join(html.escape(s["sector"]) for s in top)
        if bot:
            facts += "／弱かった業種＝" + "・".join(html.escape(s["sector"]) for s in bot)
        facts += "。"
    uni = d.get("universe", "")
    return f'''<section class="card">
      <h2><span class="ico coral"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M2 12l4-4 3 3 5-6"/></svg></span>日本株の動き <small>{html.escape(asof)} 終値・主な{html.escape(str(uni))}銘柄</small></h2>
      <table class="tbl">{"".join(rows)}</table>
      <p class="note">{facts}値上がり率・値下がり率の大きい順に機械で選んだもので、売買の推奨ではありません。</p>
      <a class="more-link" href="hot-assets.html">値上がり・値下がりをもっと見る →</a>
    </section>'''


def _v2_fx_card(cs):
    """通貨の強弱（build_currency_strength_panel と同じ計算結果）。値が無ければ空文字。"""
    valid = sorted([(c, v) for c, v in (cs or {}).items() if v is not None and c in _V2_CUR], key=lambda x: -x[1])
    if not valid:
        return ""
    mx = max(abs(v) for _, v in valid) or 1
    rows = []
    for c, v in valid:
        w = abs(v) / mx * 50
        bar = (f"left:50%;width:{w:.1f}%;background:var(--up)" if v >= 0
               else f"right:50%;width:{w:.1f}%;background:var(--down)")
        cls = "up" if v > 0 else "down" if v < 0 else ""
        fl, nm = _V2_CUR[c]
        rows.append(f'<li><span>{fl} {nm}</span><span class="bar"><i style="{bar}"></i></span>'
                    f'<span class="{cls}">{_v2_signed(v)}%</span></li>')
    return f'''<section class="card">
      <h2><span class="ico teal"><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 5h9l-2-2M13 11H4l2 2"/></svg></span>通貨の強弱 <small>直近24時間・9つのペアから</small></h2>
      <ul class="bars">{"".join(rows)}</ul>
      <p class="note">右に伸びるほど、ほかの通貨より買われています（各通貨を含むペアの変化率の平均）。</p>
      <a class="more-link" href="market-health.html">市場の温度をもっと見る →</a>
    </section>'''


def build_home_v2(data, hist, now_jst, news=None, touraku=None):
    """新しいトップページ（index.html 全体）の HTML を返す。引数は build_html と同じ。
    main() は HOME_V2=1 のときだけこれを使う（_index_builder）。hist・touraku は今は使わない（形をそろえるため）。"""
    date_str = now_jst.strftime("%Y年%#m月%#d日") if os.name == "nt" else now_jst.strftime("%Y年%-m月%-d日")
    time_str = now_jst.strftime("%Y年%#m月%#d日 %H:%M JST") if os.name == "nt" else now_jst.strftime("%Y年%-m月%-d日 %H:%M JST")
    hm = now_jst.strftime("%H:%M")
    md = f"{now_jst.month}/{now_jst.day}"
    if news is None:
        news = {cat: [] for cat in ["top", "stocks", "fx", "commodity", "crypto"]}

    nk, _, nk_chg = _v2_get(data, "nikkei")
    sp, _, sp_chg = _v2_get(data, "sp500")
    gld, _, gld_chg = _v2_get(data, "gold")
    btc, _, btc_chg = _v2_get(data, "btc")
    label, _color, _emoji = sentiment([nk_chg, sp_chg, btc_chg, gld_chg])

    # ── 部品（どれも失敗したらその部品だけ消える）──
    fc_ctx = load_fundamental_context_for_site()
    ai_html = _v2_part("資産ごとの見立て", build_ai_analysis_section,
                       nikkei_val=nk, sp500_val=sp, gold_val=gld, btc_val=btc, fc_ctx=fc_ctx,
                       stocks_news=news.get("stocks", []), commodity_news=news.get("commodity", []),
                       crypto_news=news.get("crypto", []))
    try:
        vix_val = get_price("^VIX")[0]
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠️ VIX を取れませんでした: {e}")
        vix_val = None
    cs = _v2_part("通貨の値", fetch_currency_strength) or None
    rankings = _v2_part("日本株の値", _load_rankings, JP_RANKINGS_PATH) or None
    head1, head2 = _v2_part("見出し", _v2_headline, data, now_jst) or ("今日の値動きと予定。", "")
    points = _v2_part("今日の要点", _v2_points, data, label, vix_val, rankings, cs) or []
    quiz = _v2_part("今日の問い", _v2_quiz_html)
    lab_html = _v2_part("検証の帯", _v2_lab_html, now_jst)
    sched = _v2_part("予定", _v2_schedule, now_jst) or ("", "")
    new_items = _v2_part("新着", _v2_new_items, now_jst) or []
    jp_card = _v2_part("日本株の動き", _v2_jp_card, JP_RANKINGS_PATH)
    fx_card = _v2_part("通貨の強弱", _v2_fx_card, cs)
    ticker_news = _v2_part("最新マーケットニュース", build_news_ticker_section)

    # ── ヘッダーとナビ ──
    _cur = ' class="cur" aria-current="page"'
    nav_links = "".join(f'<a{_cur if h == "index.html" else ""} href="{h}">{t}</a>' for h, t in HOME_V2_NAV)
    more_links = "".join(f'<li><a href="{h}">{t}</a></li>' for h, t in HOME_V2_MORE)

    # ── 最初の画面 ──
    wd = "月火水木金土日"[now_jst.weekday()]
    vix_line = f"VIX（恐怖指数）は{vix_val:.1f}で、{_v2_vix_level(vix_val)}です。" if vix_val is not None else ""

    # ── ① 今日の要点 ──
    points_html = "".join(f"<li>{ln}</li>" for ln in points) or "<li>値段のデータを取得できませんでした。</li>"
    ai_fold = (f'\n      <details class="fold"><summary>資産ごとの見立て（AI）を見る</summary>{ai_html}</details>'
               if ai_html.strip() else "")

    # ── 新着・よく読まれている解説 ──
    new_html = "\n      ".join(
        f'<li><time>{w}</time><span class="tag {c}">{t}</span><a href="{html.escape(h)}">{html.escape(ti)}</a></li>'
        for w, c, t, h, ti in new_items)
    new_sec = f'''
  <section class="sec" data-v2="new">
    <h2>新着</h2>
    <ul class="list">
      {new_html}
    </ul>
    <a class="more-link" href="guides.html">記事の一覧 →</a>
  </section>
''' if new_items else ""
    picks = "\n      ".join(
        f'<li><a href="{f}">{t}</a><span>{d}</span></li>'
        for f, _col, _cat, t, d in HOME_V2_PICKS)
    # テーマ別に読む（2026-12-08）：見出しごとに定番の解説へのリンクと、記事の一覧のその欄へのリンク
    themes = "\n      ".join(
        f'<div class="theme"><div class="theme-hd"><h3>{html.escape(name)}</h3>'
        f'<a class="theme-more" href="{html.escape(more)}" aria-label="{html.escape(name)}の記事の一覧">一覧 →</a></div><ul>'
        + "".join(f'<li><a href="{html.escape(f)}">{html.escape(t)}</a></li>' for f, t in links)
        + '</ul></div>'
        for name, more, links in HOME_V2_THEMES)

    # ── 日本株と通貨（片方しか無ければ1列）──
    mkt_cards = [c for c in (jp_card, fx_card) if c]
    mkt_html = (f'\n  <div class="{"grid2" if len(mkt_cards) == 2 else "grid1"}" data-v2="markets">\n    '
                + "\n    ".join(mkt_cards) + "\n  </div>\n") if mkt_cards else ""
    news_html = f'''
  <details class="news-v2" data-v2="headlines">
    <summary><h2>⚡ 最新マーケットニュース</h2><small>各社の見出しを自動で集めたもの・毎時更新・リンク先は外部のサイト</small></summary>
    <div class="inner">
{ticker_news}
    </div>
  </details>
''' if ticker_news else ""

    year = now_jst.year
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  {seo_head("", f"マーケットニュース {date_str}", "日経平均・ダウ・S&P500・ドル円・原油・金・ビットコインの最新価格と日本語ニュースを毎日2回更新。AIが市場センチメントを判定し、日本人投資家にとっての注目ポイントを解説します。")}
  {GA4_TAG}
  <style data-home-v2>{HOME_V2_CSS}</style>
  <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-2552122294306014" crossorigin="anonymous"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
{FRAME_STYLE_TAG}
</head>
<body class="v2">

<header class="hd" data-v2="header">
  <div class="wrap">
    <div class="hd-in">
      <a class="logo" href="index.html">{_V2_LOGO}{SITE_NAME_V2}</a>
      <span class="hd-sp"></span>
      <button class="icon-btn" type="button" id="v2-search" aria-label="記事を検索" title="記事を検索（/ または Ctrl+K）">{_V2_SEARCH_ICON}</button>
      <button class="icon-btn" type="button" id="theme-toggle" aria-label="明るい表示と暗い表示の切り替え" aria-pressed="false">🌙</button>
    </div>
    <div class="nav-row" data-v2="nav">
      <nav class="nav" aria-label="メイン">{nav_links}</nav>
      <details class="nav-more"><summary>もっと見る ▾</summary><ul>{more_links}</ul></details>
    </div>
  </div>
</header>

<main>
<section class="hero-band" data-v2="hero">
  <div class="wrap hero">
    <div>
      <p class="when">{now_jst.month}月{now_jst.day}日（{wd}） {hm} 更新</p>
      <h1><span>{html.escape(head1)}</span><span>{html.escape(head2)}</span></h1>
      <p class="lead">{vix_line}</p>
      <div class="cta"><a class="go" href="#today">5分で読みはじめる</a><a class="sub" href="guide-how-we-research.html">はじめての方へ</a></div>
    </div>
    <div class="moves" data-v2="prices">
      <h2>前日と比べた動き（大きい順）</h2>
      {_v2_ticker(data)}
      <p class="note">右が上げ、左が下げ。前日終値との比べ・{md} {hm} 時点・遅れて表示されます。</p>
    </div>
  </div>
</section>

<div class="wrap">
  <p class="who">{SITE_NAME_V2}は、ニュース・経済指標・値動きを AI と一緒に毎日集めて5分で読める形に整理し、投資の定説をデータで確かめて、うまくいかなかった結果も公開しているサイトです。</p>
  <section class="five" id="today" data-day="{now_jst.strftime("%Y-%m-%d")}">
    <div class="five-hd"><h2>今日の5分</h2><p class="five-left" id="five-left" aria-live="polite"></p></div>
    <div class="track" aria-hidden="true" hidden><i></i><b></b></div>
    <div class="five-grid">
      <div class="five-l">
        <section data-v2="points" data-step="points" data-min="1">
          <h3>要点<small>1分</small></h3>
          <ul class="pts">{points_html}</ul>
          <p class="note">値段のデータから自動で作ったまとめで、売買の推奨ではありません。</p>{ai_fold}
          <div><button class="readbtn" type="button" hidden>読んだ</button></div>
        </section>
        <section data-v2="schedule" data-step="schedule" data-min="1">
          <h3>この先の予定<small>1分</small></h3>
          <ul class="sched">
        {sched[0]}
          </ul>
          {sched[1]}
          <div><button class="readbtn" type="button" hidden>読んだ</button></div>
        </section>
      </div>
      {quiz}
    </div>
    <div class="fin" id="five-fin" hidden><b>今日の分はここまでです。</b><span>次の問いは、次の研究日誌が出ると入れ替わります。</span></div>
  </section>
</div>
{lab_html}
<div class="wrap">
{new_sec}
  <section class="sec" data-v2="themes">
    <h2>知りたいことから選ぶ</h2>
    <div class="themes">
      {themes}
    </div>
    <a class="more-link" href="guides.html">すべての解説記事 →</a>
  </section>
  <section class="sec" data-v2="picks">
    <h2>よく読まれている解説</h2>
    <ul class="picks">
      {picks}
    </ul>
  </section>

{mkt_html}{news_html}
  <div data-v2="ad">
{AD2_BLOCK}
  </div>
  <section class="nl-v2" data-v2="newsletter" aria-label="メールマガジンの登録">
{NEWSLETTER_FORM}
  </section>
</div>
</main>

<footer class="ft" data-v2="footer">
  <div class="wrap">
    <nav aria-label="サイトの情報">
      <a href="about.html">運営者情報</a><a href="about.html#policy">編集方針・訂正の方針</a><a href="privacy.html">プライバシーポリシー</a><a href="contact.html">お問い合わせ</a>
    </nav>
    <p data-disclaimer="kinsho-v1">当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
    <p>データの出所：値段・日本株の動き・通貨の強弱は Yahoo Finance（遅れて表示されます）／経済指標の日程は各国の公式の発表をもとに作成／ニュースの見出しは各社の配信</p>
    <p>最終更新: {time_str}・© {year} {SITE_NAME_V2}</p>
  </div>
</footer>
{HOME_V2_JS}
<script src="site-search.js" defer></script>
</body>
</html>"""


# ─────────────────────────────────────────
# メイン
# ─────────────────────────────────────────
# ─────────────────────────────────────────
# GitHub Pages アップロード関数
# ─────────────────────────────────────────
def upload_to_github(html_path: str, config_path: str = None) -> bool:
    """
    GitHub Contents API を使って index.html をアップロードする。
    config_path が None の場合、スクリプトと同じフォルダの
    market-news-config.json.json を自動検索する。
    戻り値: 成功 True / 失敗 False
    """
    # GitHub Actions 環境では git commit/push が workflow 側で行われるため、
    # API 経由のアップロードをスキップする（二重 push 回避）
    if os.environ.get("GITHUB_ACTIONS_RUN") == "true" or os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"⏭️  GitHub Actions 環境のため、{os.path.basename(html_path)} の API アップロードはスキップ（workflow の git push に委譲）")
        return True

    import base64

    # 設定ファイルを探す
    script_dir = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        config_path,
        os.path.join(script_dir, "market-news-config.json.json"),
        os.path.join(script_dir, "market-news-config.json"),
    ]
    cfg_path = next((p for p in candidates if p and os.path.exists(p)), None)
    if not cfg_path:
        print("⚠️  設定ファイルが見つかりません。GitHub アップロードをスキップします。")
        return False

    with open(cfg_path, encoding="utf-8") as f:
        cfg = json.load(f)

    token  = cfg.get("github_token", "")
    owner  = cfg.get("github_owner", "")
    repo   = cfg.get("github_repo", "")
    branch = cfg.get("github_branch", "main")
    fpath  = cfg.get("file_path", "index.html")

    if not all([token, owner, repo]):
        print("⚠️  設定ファイルに必須項目が不足しています。GitHub アップロードをスキップします。")
        return False

    # html_path のファイル名でアップロード先を決定
    upload_filename = os.path.basename(html_path)
    api_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{upload_filename}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    # 既存ファイルの SHA 取得
    sha = None
    try:
        req = urllib.request.Request(f"{api_url}?ref={branch}", headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            sha = json.load(resp).get("sha")
        print(f"📋 既存SHA取得: {sha[:12]}...")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            print("ℹ️  新規ファイルとして作成します")
        else:
            print(f"❌ SHA取得エラー ({e.code}): {e.read().decode()[:200]}")
            return False
    except Exception as e:
        print(f"❌ 接続エラー: {e}")
        return False

    # HTML を Base64 エンコード
    with open(html_path, "rb") as f:
        html_b64 = base64.b64encode(f.read()).decode("ascii")

    now_str = datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")
    payload = {"message": f"chore: update market news [{now_str}]",
               "content": html_b64, "branch": branch}
    if sha:
        payload["sha"] = sha

    # PUT リクエスト
    try:
        body = json.dumps(payload).encode("utf-8")
        req  = urllib.request.Request(api_url, data=body, headers=headers, method="PUT")
        with urllib.request.urlopen(req, timeout=30) as resp:
            result   = json.load(resp)
            commit   = result.get("commit", {}).get("html_url", "")
            pages_url = f"https://{owner}.github.io/{repo}/"
        print(f"✅ GitHub Pages 更新成功！")
        print(f"🌐 URL: {pages_url}")
        if commit:
            print(f"📝 コミット: {commit}")
        return True
    except urllib.error.HTTPError as e:
        print(f"❌ アップロード失敗 ({e.code}): {e.read().decode()[:300]}")
        return False
    except Exception as e:
        print(f"❌ アップロードエラー: {e}")
        return False


def main():
    now_jst = datetime.now(JST)
    script_dir = os.path.dirname(os.path.abspath(__file__))
    index_path    = os.path.join(script_dir, "index.html")
    charts_path   = os.path.join(script_dir, "charts.html")
    vix_path      = os.path.join(script_dir, "vix.html")
    calendar_path = os.path.join(script_dir, "calendar.html")
    health_path   = os.path.join(script_dir, "market-health.html")
    hot_path      = os.path.join(script_dir, "hot-assets.html")
    preview_path  = os.path.join(script_dir, "preview.html")

    # ── 価格データ取得（個別にtry-exceptで保護）──
    print("📡 現在価格を取得中...")
    tickers = {
        "nikkei": "^N225", "sp500": "^GSPC", "usdjpy": "JPY=X",
        "eurjpy": "EURJPY=X", "oil": "CL=F", "gold": "GC=F",
        "btc": "BTC-USD", "eth": "ETH-USD",
    }
    # 🆕 2026-09-23 指数の帯に並べる銘柄は必ず取得する（帯の単一の真実＝BAND_ITEMS。NYダウ・ナスダック）
    for _key, _nm, _sym, _dec in BAND_ITEMS:
        tickers.setdefault(_key, _sym)
    data = {}
    for key, sym in tickers.items():
        try:
            data[key] = get_price(sym)
            status = "OK" if data[key][0] is not None else "N/A"
        except Exception as e:
            data[key] = (None, None, None)
            status = f"ERROR: {e}"
        print(f"  {key}: {status}")

    # ── 歴史的価格データ取得（150年分＝焼き込み historical-long.json ＋ Yahoo 直近接ぎ足し）──
    print("📊 歴史的価格データを取得中（150年分）...")
    long_data = load_historical_long(os.path.join(script_dir, "historical-long.json"))
    fetch_start = f"{long_data['asof_year'] + 1}-01-01" if long_data else "1975-01-01"
    if long_data:
        print(f"  焼き込みデータ: asof {long_data['asof_year']} 年まで（Yahoo は {fetch_start} 以降のみ取得）")
    hist_tickers = {
        "nikkei": "^N225", "sp500": "^GSPC",
        "usdjpy": "JPY=X", "gold": "GC=F",
    }
    hist = {}
    for key, sym in hist_tickers.items():
        try:
            recent = get_historical_monthly(sym, fetch_start)
        except Exception:
            recent = ([], [])
        hist[key] = merge_historical(long_data, key, recent[0], recent[1]) if long_data else recent
        print(f"  {key}: {len(hist[key][0])}件（直近接ぎ足し {len(recent[0])}件）")

    # ── 騰落レシオ取得 ──
    print("📊 騰落レシオ取得中...")
    try:
        touraku_ratio = get_touraku_ratio()
    except Exception as e:
        touraku_ratio = None
        print(f"  騰落レシオ: ERROR: {e}")

    # ── ニュース取得 ──
    print("📰 ニュース取得中...")
    news_api_key = os.environ.get("NEWSAPI_KEY", "")
    cfg_path = os.path.join(script_dir, "market-news-config.json.json")
    if not news_api_key and os.path.exists(cfg_path):
        try:
            with open(cfg_path, encoding="utf-8") as f:
                cfg = json.load(f)
            news_api_key = cfg.get("newsapi_key", "")
        except Exception as e:
            print(f"⚠️ 設定ファイル読込エラー: {e}")
    news = fetch_news(news_api_key)
    for cat, arts in news.items():
        print(f"  {cat}: {len(arts)}件")

    # ── index.html 生成（メインページ）──
    print("🖊️  index.html 生成中...")
    try:
        # 🆕 2026-11-05 新しいトップは HOME_V2=1 のときだけ（既定は今の build_html）
        index_content = _index_builder()(data, hist, now_jst, news, touraku=touraku_ratio)
        if safe_write(index_path, index_content):
            print(f"✅ index.html 生成完了 ({now_jst.strftime('%Y-%m-%d %H:%M JST')})")
        else:
            print("❌ index.html の書き込みに失敗しました")
    except Exception as e:
        print(f"❌ index.html 生成エラー: {e}")
        import traceback; traceback.print_exc()

    # ── charts.html 生成（チャート＆イベントページ）──
    print("🖊️  charts.html 生成中...")
    try:
        charts_content = build_charts_html(hist, now_jst)
        if safe_write(charts_path, charts_content):
            print(f"✅ charts.html 生成完了")
        else:
            print("❌ charts.html の書き込みに失敗しました")
    except Exception as e:
        print(f"❌ charts.html 生成エラー: {e}")
        import traceback; traceback.print_exc()

    # ── vix.html 生成（恐怖指数ページ）──
    print("😱 VIXデータ取得中...")
    try:
        vix_val, vix_prev, _ = get_price("^VIX")
        vix_dates, vix_prices = get_vix_history(90)
        print(f"  VIX: {vix_val:.1f}" if vix_val else "  VIX: N/A")
    except Exception as e:
        vix_val, vix_prev = None, None
        vix_dates, vix_prices = [], []
        print(f"  VIX: ERROR: {e}")

    print("🖊️  vix.html 生成中...")
    try:
        vix_content = build_vix_html(vix_val, vix_prev, vix_dates, vix_prices, now_jst)
        if safe_write(vix_path, vix_content):
            print(f"✅ vix.html 生成完了")
        else:
            print("❌ vix.html の書き込みに失敗しました")
    except Exception as e:
        print(f"❌ vix.html 生成エラー: {e}")
        import traceback; traceback.print_exc()

    # ── calendar.html 生成（マクロ経済カレンダー）──
    print("📅 calendar.html 生成中...")
    try:
        calendar_content = build_calendar_html(now_jst)
        if safe_write(calendar_path, calendar_content):
            print(f"✅ calendar.html 生成完了")
        else:
            print("❌ calendar.html の書き込みに失敗しました")
    except Exception as e:
        print(f"❌ calendar.html 生成エラー: {e}")
        import traceback; traceback.print_exc()

    # ── market-health.html 生成（市場健康度ダッシュボード）──
    print("🩺 market-health.html 生成中...")
    try:
        health_content = build_market_health_html(data, vix_val, touraku_ratio, now_jst)
        if safe_write(health_path, health_content):
            print("✅ market-health.html 生成完了")
        else:
            print("❌ market-health.html の書き込みに失敗しました")
    except Exception as e:
        print(f"❌ market-health.html 生成エラー: {e}")
        import traceback; traceback.print_exc()

    # ── hot-assets.html 生成（出来高急増ランキング）──
    print("🔥 hot-assets.html 生成中...")
    try:
        print("  出来高データ取得中...")
        hot_data = fetch_hot_assets_all()
        hot_content = build_hot_assets_html(hot_data, now_jst)
        if safe_write(hot_path, hot_content):
            print("✅ hot-assets.html 生成完了")
        else:
            print("❌ hot-assets.html の書き込みに失敗しました")
    except Exception as e:
        print(f"❌ hot-assets.html 生成エラー: {e}")
        import traceback; traceback.print_exc()

    # ── preview.html 生成（経済指標プレビュー）──
    print("📰 preview.html 生成中...")
    try:
        preview_content = build_preview_html(now_jst)
        if safe_write(preview_path, preview_content):
            print("✅ preview.html 生成完了")
        else:
            print("❌ preview.html の書き込みに失敗しました")
    except Exception as e:
        print(f"❌ preview.html 生成エラー: {e}")
        import traceback; traceback.print_exc()

    # ── sitemap.xml / robots.txt 生成 ──
    sitemap_path = os.path.join(script_dir, "sitemap.xml")
    robots_path  = os.path.join(script_dir, "robots.txt")
    print("🗺️  sitemap.xml / robots.txt 生成中...")
    try:
        with open(sitemap_path, "w", encoding="utf-8") as f:
            f.write(build_sitemap_xml(now_jst))
        with open(robots_path, "w", encoding="utf-8") as f:
            f.write(build_robots_txt())
        print("✅ sitemap.xml / robots.txt 生成完了")
    except Exception as e:
        print(f"❌ sitemap/robots 生成エラー: {e}")

    # ── GitHub Pages へアップロード ──
    print("\n📤 GitHub Pages にアップロード中...")
    upload_to_github(index_path)
    print("📤 charts.html をアップロード中...")
    upload_to_github(charts_path)
    print("📤 vix.html をアップロード中...")
    upload_to_github(vix_path)
    print("📤 calendar.html をアップロード中...")
    upload_to_github(calendar_path)
    print("📤 market-health.html をアップロード中...")
    upload_to_github(health_path)
    print("📤 hot-assets.html をアップロード中...")
    upload_to_github(hot_path)
    print("📤 preview.html をアップロード中...")
    upload_to_github(preview_path)
    print("📤 sitemap.xml をアップロード中...")
    upload_to_github(sitemap_path)
    print("📤 robots.txt をアップロード中...")
    upload_to_github(robots_path)

    # ── 自動記事生成（指標プレビュー＆週次戦略）──
    # 朝7時/夕方16時の自動更新と同時に、指標が3日以内なら告知記事を、
    # 日曜なら翌週戦略記事を生成＋GitHubへ直接アップロード。
    print("\n📰 自動記事生成チェック中...")
    try:
        import auto_indicator_preview
        auto_indicator_preview.main()
    except Exception as e:
        print(f"  ⚠️  auto_indicator_preview 実行エラー: {e}")
        import traceback; traceback.print_exc()

    try:
        import auto_weekly_strategy
        auto_weekly_strategy.main()
    except Exception as e:
        print(f"  ⚠️  auto_weekly_strategy 実行エラー: {e}")
        import traceback; traceback.print_exc()

    print("\n🎉 全処理完了！")


if __name__ == "__main__":
    main()
