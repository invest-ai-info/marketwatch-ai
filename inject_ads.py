"""inject_ads.py — A8.net アフィリ広告（「広告」ラベル付き）を、記事末（メルマガ直前）へ
冪等注入する保守ツール。**記事ごとに決めた候補の中から1つをランダム表示**する。

方針:
  - 候補は記事ごとに `POOLS` で明示（関連性の高い広告だけを候補にする）。
  - 「広告」ラベル必須（景表法ステマ規制・2023-10-01 施行）。煽り文言は足さない（白を維持）。
  - 冪等: 既に "mw-ad" を含むページはスキップ。`--replace` で既存ブロックを貼り替え。
  - 挿入位置: メルマガブロックの直前（無ければ <footer 直前）。

🚨 2026-09-10 に直した設計上の欠陥（実測で発見）:
  旧方式は PC 用と SP 用のバナーを**両方 HTML に書いて CSS で片方を隠す**形だった。
  ブラウザは display:none の中の <img> も読み込むため、**見えていない側の画像と
  1x1 計測gif も毎回リクエストされていた**（Chromium 実測＝PC表示でもSP用が、SP表示でも
  PC用が読み込まれる＝表示回数が実際の約2倍で記録され、クリック率が実態の半分に見える）。
  → 新方式は「選ばれた1つだけを JS で描画する」。表示した分だけが計測される。
  JS 無効の閲覧者には <noscript> で候補の先頭を出す（こちらも1つだけ）。

構成:
  - CREATIVES … 広告素材の唯一の定義。ここから `mw-ads.js` を自動生成する。
  - POOLS     … 記事 -> 候補キーの配列。ランダムはこの中から選ぶ。

使い方:
  python inject_ads.py --dry-run    # 変更内容を確認（書き込まない）
  python inject_ads.py              # 未注入ページへ注入 ＋ mw-ads.js 再生成
  python inject_ads.py --replace    # 既存の広告ブロックも新形式へ貼り替え

新しいアフィリ追加時 = CREATIVES に素材を足し、POOLS の該当記事に候補キーを足して再実行。
"""
import argparse
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
JS_NAME = "mw-ads.js"

AD_CSS = """<style>
.mw-ad{max-width:680px;margin:32px auto;padding:14px 16px 16px;text-align:center;border:1px solid #d0d7de;border-radius:12px;background:#f6f8fa}
.mw-ad .mw-ad-label{display:block;font-size:.66rem;color:#8b949e;letter-spacing:.1em;margin-bottom:8px;text-align:left}
.mw-ad img{max-width:100%;height:auto;vertical-align:middle}
.mw-ad .mw-ad-slot{min-height:60px}
body.dark .mw-ad{background:#161b22;border-color:#30363d}
body.dark .mw-ad .mw-ad-label{color:#6e7681}
</style>"""

# ── 広告素材の唯一の定義（ここを直すと mw-ads.js と <noscript> の両方に反映される）
#    sp は 520px 以下で使う。alt は広告主名＝読み上げソフトで何の広告か分かるように。
CREATIVES = {
    "kabu": {
        "alt": "DMM株",
        "pc": {"href": "https://px.a8.net/svt/ejp?a8mat=4B5R09+7CXWZ6+1WP2+15Q22P",
               "img": "https://www27.a8.net/svt/bgt?aid=260608761445&wid=001&eno=01&mid=s00000008903007008000&mc=1",
               "gif": "https://www15.a8.net/0.gif?a8mat=4B5R09+7CXWZ6+1WP2+15Q22P", "w": 468, "h": 60},
        "sp": {"href": "https://px.a8.net/svt/ejp?a8mat=4B5R09+7CXWZ6+1WP2+15PUCX",
               "img": "https://www26.a8.net/svt/bgt?aid=260608761445&wid=001&eno=01&mid=s00000008903007007000&mc=1",
               "gif": "https://www16.a8.net/0.gif?a8mat=4B5R09+7CXWZ6+1WP2+15PUCX", "w": 320, "h": 50},
    },
    "cfd": {
        "alt": "DMM CFD",
        "pc": {"href": "https://px.a8.net/svt/ejp?a8mat=4B5R09+79YQYA+1WP2+NY1Y9",
               "img": "https://www25.a8.net/svt/bgt?aid=260608761440&wid=001&eno=01&mid=s00000008903004022000&mc=1",
               "gif": "https://www15.a8.net/0.gif?a8mat=4B5R09+79YQYA+1WP2+NY1Y9", "w": 468, "h": 60},
        "sp": {"href": "https://px.a8.net/svt/ejp?a8mat=4B5R09+79YQYA+1WP2+NX735",
               "img": "https://www27.a8.net/svt/bgt?aid=260608761440&wid=001&eno=01&mid=s00000008903004018000&mc=1",
               "gif": "https://www16.a8.net/0.gif?a8mat=4B5R09+79YQYA+1WP2+NX735", "w": 234, "h": 60},
    },
    "fx": {
        "alt": "JFX株式会社",
        "pc": {"href": "https://px.a8.net/svt/ejp?a8mat=4BC736+9U8XPU+25B2+61JSH",
               "img": "https://www23.a8.net/svt/bgt?aid=260909538595&wid=001&eno=01&mid=s00000010019001015000&mc=1",
               "gif": "https://www16.a8.net/0.gif?a8mat=4BC736+9U8XPU+25B2+61JSH", "w": 468, "h": 60},
        "sp": {"href": "https://px.a8.net/svt/ejp?a8mat=4BC736+9U8XPU+25B2+61C2P",
               "img": "https://www21.a8.net/svt/bgt?aid=260909538595&wid=001&eno=01&mid=s00000010019001014000&mc=1",
               "gif": "https://www10.a8.net/0.gif?a8mat=4BC736+9U8XPU+25B2+61C2P", "w": 234, "h": 60},
    },
}

# ── 記事 -> 候補（この中からランダムに1つ）。先頭は JS 無効時に出る既定。
#    2026-09-10 オーナー選択＝「記事に合う複数社からランダム」＝関連性を保ったまま重複を防ぐ。
FX_POOL = ["fx", "cfd"]        # FXが主題 … JFX を軸に、レバレッジ取引つながりで CFD
KABU_POOL = ["kabu", "cfd"]    # 個別株・NISA … DMM株を軸に CFD
IDX_POOL = ["cfd", "kabu"]     # 日経平均など指数 … 指数CFDを軸に株

POOLS = {
    # FXが主題の常設解説記事（2026-09-10 追加）
    "guide-swap-points.html": FX_POOL,
    "guide-leverage.html": FX_POOL,
    "guide-currency-risk.html": FX_POOL,
    "guide-currency-hedge-cost.html": FX_POOL,
    "guide-yen-carry-trade.html": FX_POOL,
    "guide-bid-ask-spread.html": FX_POOL,
    "guide-investment-tax.html": ["fx", "kabu"],   # 株もFXも扱う回
    # 指数・相場観
    "guide-nikkei-60000.html": IDX_POOL,
    "guide-nikkei-60k-break-2026-05-20.html": IDX_POOL,
    "guide-nikkei-65k-break-2026-05-25.html": IDX_POOL,
    "guide-sell-in-may.html": IDX_POOL,
    # 個別株・NISA
    "guide-nisa.html": KABU_POOL,
    "guide-nisa-ranking.html": KABU_POOL,
    "guide-japan-strategy-2026-05.html": KABU_POOL,
    "guide-toyota-2026-05.html": KABU_POOL,
    "guide-softbank-group-2026-05.html": KABU_POOL,
    "guide-bank-stocks-2026-05.html": KABU_POOL,
    "guide-nvidia-2026-05.html": KABU_POOL,
    "guide-tsmc-2026-05.html": KABU_POOL,
    "guide-amd-2026-05.html": KABU_POOL,
    "guide-kioxia-2026-05.html": KABU_POOL,
    "guide-oriental-land-2026-06.html": KABU_POOL,
}

# ── 貼らない場所（2026-09-22 オーナー指示「貼っちゃいけない場所以外すべてのページに」）
#    ここに入れる基準は2つだけ。①記事の信頼を損なう場所 ②注入しても消える場所。
DENY_PREFIX = (
    "guide-scam-",        # ①投資詐欺の注意喚起。「詐欺に気をつけろ」の直下に口座開設広告は本末転倒
    "guide-signal-lab-",  # ①AIシグナル研究日誌。⛔反証を淡々と出す検証記事＝「売るために書いた」と読まれる
    "guide-trap-",        # ①株の落とし穴（2026-09-23〜）。急騰株などの統計＝研究日誌と同じ理由
    "guide-entry-",       # ①エントリー方法の研究（2026-09-25〜・オーナー指示「広告はなし」）。総論 guide-entry-methods も含む
)
DENY_EXACT = {
    "guide-nikkei-watch.html",   # 2026-12-15 観察日誌＝CFD の売買の成績のすぐ下に CFD・FX 口座の広告を出さない（研究日誌と同じ理由）
    "guide-new-books.html",   # ②routine `book-watch-weekly` が毎週まるごと再生成する＝注入しても消える
    "guide-sore-honto.html",  # ①それ、本当？ 検証室＝研究日誌の入口。検証の中立性を疑われないように
    "guide-how-we-research.html",  # ①はじめての方へ（研究のしくみ・2026-09-26）＝研究の入口。同じ理由
    "guide-exit-methods.html",  # ①利確・損切りの決め方（2026-09-24 オーナー指示「広告は貼らない」）。
                                #   当サイト自身の出口の検証を載せる＝研究日誌と同じ理由（コンプラ監査の指摘9）
    "guide-entry-methods.html",  # ①エントリーの決め方（2026-09-25・利確・損切り版と対）。研究の紹介記事＝同じ扱い
    "guide-kuse-check.html",     # ①投資のクセ診断（2026-09-27）＝「商品・会社を勧めない・広告を置かない」と本文で約束している
    "guide-time-anomalies-after-papers.html",  # ①“時間の癖”の研究のまとめ（R3〜R7・2026-11-02）＝研究日誌と同じ理由
    "guide-broker-compare.html",  # ①証券会社の比較（2026-11-06 オーナー「広告関係なく」）＝本文で広告リンクなしと約束している
}
# SYNC禁忌の自動生成ページは that 自体が guide-*.html ではないので対象外だが、事故防止に明示しておく
DENY_EXACT |= {
    "index.html", "calendar.html", "charts.html", "vix.html", "market-health.html",
    "hot-assets.html", "political-feed.html", "track-record.html", "youtube-summary.html",
    "guides.html", "sitemap.xml",
}

# ── 記事の中身から候補プールを選ぶ（POOLS に明示があればそちらが優先）
FX_WORDS   = ("ドル円", "為替", "円安", "円高", "日銀", "スワップ", "クロス円",
              "ユーロ円", "ポンド円", "豪ドル", "為替介入", "FX")
IDX_WORDS  = ("日経平均", "S&P500", "ナスダック", "NYダウ", "株価指数", "先物", "VIX")
KABU_WORDS = ("NISA", "個別銘柄", "決算", "配当", "株主", "東証", "証券口座", "iDeCo", "投資信託")


def classify(html):
    """本文の語数で FX / 指数 / 株 のどれが主題かを決める。判定不能なら株（総合）。"""
    t = re.sub(r"<[^>]+>", " ", html)
    fx  = sum(t.count(w) for w in FX_WORDS)
    idx = sum(t.count(w) for w in IDX_WORDS)
    kab = sum(t.count(w) for w in KABU_WORDS)
    best = max(fx, idx, kab)
    if best == 0:
        return KABU_POOL
    if best == fx:
        return FX_POOL
    if best == idx:
        return IDX_POOL
    return KABU_POOL


# 🆕 2026-11-05 手置きの広告の見分け＝広告の要素（class="mw-ad"）があるか。
#    🚨 前は文字の「mw-ad」があるかで見ていた。9/23 から全ページの共通 CSS（apply_site_frame の
#    AD_GAP_CSS＝`div.mw-ad{...}`）に同じ文字が入ったため、9/23 より後の記事は「広告あり」と
#    誤って飛ばされ、52本に広告が一度も入っていなかった（ニュース解説・週と月の記事・指標の見どころ）。
HAND_AD_RE = re.compile(r'class="mw-ad[\s"]')


def is_denied(name):
    return name in DENY_EXACT or name.startswith(DENY_PREFIX)


def collect_targets(all_pages):
    """POOLS（明示指定）＋ --all なら DENY 以外の全 guide-*.html。"""
    targets = dict(POOLS)
    if not all_pages:
        return targets
    for path in sorted(glob.glob(os.path.join(HERE, "guide-*.html"))):
        name = os.path.basename(path)
        if name in targets or is_denied(name):
            continue
        with open(path, encoding="utf-8") as fh:
            targets[name] = classify(fh.read())
    return targets


NL_MARKER = "<!-- ===== MarketWatch 無料メルマガ登録"
BEGIN = "<!-- ===== 広告 (A8.net) ===== -->"
END = "<!-- ===== /広告 ===== -->"
# 旧形式（商品名入りのコメント）も拾えるようにしておく＝--replace での移行用
BLOCK_RE = re.compile(r"<!-- ===== 広告 \(A8\.net[^)]*\) ===== -->.*?" + re.escape(END) + r"\n?", re.S)

JS_TEMPLATE = """/* mw-ads.js — 記事末の広告枠に、候補からランダムに1つだけ描画する。
 *
 * 🚨 「1つだけ描く」ことが要点。旧方式は PC/SP 両方を HTML に書いて CSS で隠していたが、
 *    ブラウザは display:none の <img> も読み込むため、見えていない側の 1x1 計測gif まで
 *    毎回飛び、表示回数が実際の約2倍で記録されていた（2026-09-10 Chromium 実測）。
 *
 * ⚠️ このファイルは inject_ads.py が CREATIVES から自動生成する。直接編集しないこと。
 */
(function () {
  var C = %s;
  var SP = "(max-width:520px)";

  function el(tag, attrs) {
    var e = document.createElement(tag);
    for (var k in attrs) { if (attrs[k] !== null) e.setAttribute(k, attrs[k]); }
    return e;
  }

  function render(box) {
    var slot = box.querySelector(".mw-ad-slot");
    if (!slot || slot.getAttribute("data-mw-done")) { return; }
    var keys = (box.getAttribute("data-mw-ads") || "").split(",").filter(function (k) { return C[k]; });
    if (!keys.length) { return; }
    var c = C[keys[Math.floor(Math.random() * keys.length)]];
    var v = (window.matchMedia && window.matchMedia(SP).matches) ? c.sp : c.pc;

    var a = el("a", {href: v.href, rel: "nofollow noopener", target: "_blank"});
    a.appendChild(el("img", {src: v.img, width: v.w, height: v.h, alt: c.alt, border: "0"}));
    slot.appendChild(a);
    slot.appendChild(el("img", {src: v.gif, width: 1, height: 1, alt: "", border: "0"}));
    slot.setAttribute("data-mw-done", "1");
  }

  function run() {
    var boxes = document.querySelectorAll(".mw-ad[data-mw-ads]");
    for (var i = 0; i < boxes.length; i++) { render(boxes[i]); }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
"""


def build_js():
    """CREATIVES から mw-ads.js の中身を作る（唯一の定義から生成＝二重管理しない）。"""
    return JS_TEMPLATE % json.dumps(CREATIVES, ensure_ascii=False, indent=2)


def build_block(keys):
    """記事に差し込む広告枠。JS 無効なら <noscript> で候補の先頭を1つだけ出す。"""
    d = CREATIVES[keys[0]]["pc"]
    alt = CREATIVES[keys[0]]["alt"]
    return (
        BEGIN + "\n"
        '<div class="mw-ad" aria-label="広告" data-mw-ads="' + ",".join(keys) + '">\n'
        '  <span class="mw-ad-label">広告</span>\n'
        '  <div class="mw-ad-slot"></div>\n'
        "  <noscript>\n"
        '    <a href="' + d["href"] + '" rel="nofollow noopener" target="_blank">'
        '<img border="0" width="' + str(d["w"]) + '" height="' + str(d["h"]) + '" alt="' + alt + '" '
        'src="' + d["img"] + '"></a>\n'
        '    <img border="0" width="1" height="1" src="' + d["gif"] + '" alt="">\n'
        "  </noscript>\n"
        "</div>\n"
        + AD_CSS + "\n"
        '<script src="' + JS_NAME + '" defer></script>\n'
        + END + "\n"
    )



# 🆕 2026-11-05 スクリプトで作るページと静的ページの広告（オーナー「広告が入っていないところに入れておいてください」）
#    記事（guide-*）と違い、生成ページは注入しても次の生成で消える＝各生成スクリプトが書く直前に add_page_ad() をかける。
#    静的ページ（guides.html・holdings.html）は --all のたびにかける（冪等）。
#    入れないページ＝研究（track-record・research-list＝研究日誌と同じ理由）・サイトの決まり（about・contact・privacy）
PAGE_ADS = {
    "calendar.html": FX_POOL, "political-feed.html": FX_POOL,
    "charts.html": KABU_POOL, "hot-assets.html": KABU_POOL, "youtube-summary.html": KABU_POOL,
    "guides.html": KABU_POOL, "holdings.html": KABU_POOL,
    "vix.html": IDX_POOL, "market-health.html": IDX_POOL,
}
STATIC_AD_PAGES = ("guides.html", "holdings.html")


def add_page_ad(html, name):
    """PAGE_ADS のページに広告を1つだけ（メルマガの前、無ければ footer の前）。広告があれば何もしない。純関数。"""
    keys = PAGE_ADS.get(name)
    if not keys or HAND_AD_RE.search(html):
        return html
    block = build_block(keys)
    if NL_MARKER in html:
        return html.replace(NL_MARKER, block + "\n" + NL_MARKER, 1)
    if "<footer" in html:
        return html.replace("<footer", block + "\n<footer", 1)
    return html


def main():
    ap = argparse.ArgumentParser(description="A8広告をランダム表示で記事末に注入（既定＝未注入ページのみ）")
    ap.add_argument("--dry-run", action="store_true", help="書き込まず変更内容だけ表示")
    ap.add_argument("--replace", action="store_true", help="既存の広告ブロックも新形式へ貼り替える")
    ap.add_argument("--all", action="store_true",
                    help="DENY以外の全 guide-*.html を対象にする（プールは本文から自動判定）")
    args = ap.parse_args()

    # ① mw-ads.js を CREATIVES から再生成
    js_path = os.path.join(HERE, JS_NAME)
    js = build_js()
    old_js = open(js_path, encoding="utf-8").read() if os.path.exists(js_path) else None
    if old_js != js:
        if args.dry_run:
            print(f"  [dry] {JS_NAME} を{'更新' if old_js else '新規作成'}")
        else:
            with open(js_path, "w", encoding="utf-8", newline="\n") as f:
                f.write(js)
            print(f"  OK   {JS_NAME} を{'更新' if old_js else '新規作成'}")

    # ② 各記事へ注入 / 貼り替え
    injected = replaced = already = missing = noanchor = 0
    targets = collect_targets(args.all)
    print(f"対象ページ: {len(targets)} 件（POOLS明示 {len(POOLS)} 件＋自動判定 {len(targets)-len(POOLS)} 件）")
    for name, keys in sorted(targets.items()):
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            missing += 1
            print(f"  MISS {name}: ファイル無し")
            continue
        unknown = [k for k in keys if k not in CREATIVES]
        if unknown:
            print(f"  WARN {name}: 未知の広告キー {unknown} -> スキップ")
            continue
        with open(path, "r", encoding="utf-8") as f:
            c = f.read()
        block = build_block(keys)
        has_block = BLOCK_RE.search(c) is not None

        if has_block and not args.replace:
            already += 1
            continue
        if has_block:
            new = BLOCK_RE.sub(lambda _m: block, c, count=1)
            if new == c:
                already += 1
                continue
            replaced += 1
            tag = "REPL"
        elif HAND_AD_RE.search(c):
            already += 1        # 手置きの広告がある＝触らない
            continue
        elif NL_MARKER in c:
            new = c.replace(NL_MARKER, block + "\n" + NL_MARKER, 1)
            injected += 1
            tag = "OK  "
        elif "<footer" in c:
            new = c.replace("<footer", block + "\n<footer", 1)
            injected += 1
            tag = "OK  "
        else:
            noanchor += 1
            print(f"  WARN {name}: 挿入位置なし -> スキップ")
            continue

        if args.dry_run:
            print(f"  [dry] {','.join(keys):9} -> {name}")
        else:
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(new)
            print(f"  {tag} {','.join(keys):9} -> {name}")

    if args.all:  # 静的ページ（guides.html・holdings.html）にも1つだけ
        for name in STATIC_AD_PAGES:
            path = os.path.join(HERE, name)
            if not os.path.exists(path):
                continue
            with open(path, "r", encoding="utf-8") as f:
                c = f.read()
            new = add_page_ad(c, name)
            if new == c:
                already += 1
                continue
            injected += 1
            if args.dry_run:
                print(f"  [dry] {','.join(PAGE_ADS[name]):9} -> {name}")
            else:
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(new)
                print(f"  OK   {','.join(PAGE_ADS[name]):9} -> {name}")

    print("-" * 32)
    head = "DRY-RUN " if args.dry_run else ""
    print(f"{head}injected={injected} / replaced={replaced} / already={already} / "
          f"missing={missing} / no-anchor={noanchor}")


if __name__ == "__main__":
    main()
