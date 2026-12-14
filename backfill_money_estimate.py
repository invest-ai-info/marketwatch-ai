# -*- coding: utf-8 -*-
"""
backfill_money_estimate.py — 研究日誌の過去の記事にも「おわりに：100万円で使っていたら？（過去の記録からの試算）」の節を足す
（2026-12-14 オーナー「はいメインに入れてください。過去の研究日誌もすべて入れてください」）。

毎日の回は research_rotation.py report が自動で入れる（2026-12-14〜）。この道具は、それより前に公開した記事に1回だけ足すためのもの。
何度動かしてもよい（目印 <!-- MW:MONEY_ESTIMATE --> がある記事は中身だけ作り直す）。

  python backfill_money_estimate.py methods [--apply]
      #153〜（毎日の新しい方法の回）：その日の method-lab.json の記録（いまの版 → git の履歴）から research_rotation.estimate_box で作る
  python backfill_money_estimate.py signals --map 主役の条件.json [--apply]
      〜#152（シグナルの条件を確かめた回）：記事の主役の条件（filter）に当てはまるシグナルを、記事の日までの signals-log から数える

物差しは毎日の箱と同じ＝元手100万円・1回の損切りで失う額＝元手の1%（1万円）・費用を引いたあと・税は引かない・複利にしない。
シグナルの回の1回の損益＝利確1回目 +1.33・2回目 +2・損切り −1（損切り幅を1として。signal_lab_sweep.r_of）から往復の費用を引き、
期限までにどちらにも届かなかったもの（expired）は 0 から費用を引いた値（signal_lab_sweep.r_used(net=True, itt=True)）。
ピップスは為替の売買だけ＝その損益 × 入った値と損切りの値の差 ÷ 1ピップス（円のペア 0.01・ほか 0.0001）。
主役の条件が1つに決まらない回（賭ける量の話・複数の条件を同じ重さで比べる回など）は、数字を出さずに
「デモ口座で試す」「投資は自己責任」の断りだけを入れる。

主役の条件の JSON（--map）＝[{"n": 19, "filter": {...}, "name": "もみあい相場での売り"}, {"n": 10, "filter": null, "skip": "理由"}, ...]
（2026-12-14 に、記事ごとに題名の問いと数字の照合ファイル claims から決めた。filter の期間キー fired_before・fired_from は外す）
"""
import argparse
import datetime as dt
import glob
import html as H
import json
import os
import re
import subprocess
import sys

import research_rotation as RR
import signal_lab_sweep as SW
import signal_lab_verify as SV

ROOT = os.path.dirname(os.path.abspath(__file__))
JST = dt.timezone(dt.timedelta(hours=9))
MARK = RR.EST_MARK
SIG_HEAD = "おわりに：この条件のシグナルを100万円で使っていたら？（過去の記録からの試算）"
SKIP_HEAD = "おわりに：実際のお金で試す前に"
RECENT_DAYS = 60
# 1か月に売買するのは多くても20回（research_rotation.EST_MAX_PER_MONTH）。シグナルの条件は 18銘柄 × 3つの時間足で
# 1か月に数十〜数百回出る＝全部を1%ずつ売買すると「100万円で1か月に−69万円」のような現実離れした数字になるため
# 古い記事（2026-11 より前）は飾りの名前が違う＝箱の中だけに効く飾りを一緒に入れる（新しい記事と同じ見た目）
SCOPED_CSS = (
    "<style data-mw-estimate-style>"
    ".mw-est .s-table-wrap{overflow-x:auto;margin:16px 0}"
    ".mw-est .s-table{width:100%;border-collapse:collapse;font-size:14px}"
    ".mw-est .s-table th{background:var(--c-tag,#eef4ff);color:var(--c-tag-text,#1d4ed8);padding:8px 10px;font-weight:700;"
    "text-align:left;white-space:nowrap;border:none}"
    ".mw-est .s-table td{padding:8px 10px;border:none;border-bottom:1px solid var(--c-border,#e2e6ed);vertical-align:top;"
    "text-align:left;white-space:normal}"
    ".mw-est .s-table td:first-child{min-width:9em}"
    ".mw-est .s-table tr:last-child td{border-bottom:none}"
    ".mw-est .s-note{background:var(--c-surface,#fff);border:1px solid var(--c-border,#e2e6ed);border-radius:8px;"
    "padding:14px 16px;font-size:14px;color:var(--c-muted,#5a6072);margin:20px 0}"
    ".mw-est .s-note p{margin:0 0 10px}.mw-est .s-note p:last-child{margin-bottom:0}"
    ".mw-est .s-chart-note{font-size:12px;color:var(--c-muted,#5a6072);text-align:center;margin:8px 4px 0}"
    "</style>")


def jst_date_ja(d):
    return f"{d.year}年{d.month}月{d.day}日"


# ─────────────── 記事への差し込み ───────────────
def _anchor(txt):
    """節を置く場所＝本文の最後の見出しの後ろで、関連記事・免責・連載の前後リンク・</main> のうちいちばん前。"""
    if "<!-- 関連記事カード -->" in txt:              # 新しい形（2026-11〜）
        return txt.find("<!-- 関連記事カード -->")
    heads = [(m.start(), re.sub(r"<[^>]+>", "", m.group(1))) for m in re.finditer(r"<h2[^>]*>(.*?)</h2>", txt, re.S)]
    body = [p for p, t in heads if "関連" not in t]
    after = body[-1] if body else 0
    cands = []
    for pat in (r"<!-- 関連記事", r"<div class=\"cta-box\"", r"<h2[^>]*>[^<]*関連", r"<section[^>]*>\s*<h2[^>]*>[^<]*関連",
                r"class=\"disclaimer-banner\"", r"<p class=\"disclaimer\"", r"<div class=\"disclaimer\"",
                r"<!-- kinsho-v1 免責（2点目）", r"<!-- series-nav", r"<nav class=\"mw-sernav", r"</main>"):
        for m in re.finditer(pat, txt):
            if m.start() <= after:
                continue
            p = m.start()
            if pat.startswith("class="):
                p = txt.rfind("<", 0, p)
            cands.append(p)
            break
    return min(cands) if cands else -1


def put_section(txt, head, inner, today):
    """節を置く（あれば中身と見出しを置き換える）。古い記事には箱の中だけに効く飾りを付ける。dateModified を今日に。"""
    old_css = ".s-note" not in txt.split("</head>")[0] and ".s-note {" not in txt
    css = SCOPED_CSS if old_css else ""
    sec = (f"  <section class=\"s-section mw-est\" data-mw-estimate>\n{css}    <h2 id=\"money-estimate\">{head}</h2>\n"
           f"<!-- MW:{MARK} -->\n{inner}\n<!-- /MW:{MARK} -->\n  </section>\n")
    m = re.search(r"[ \t]*<section[^>]*data-mw-estimate>.*?<!-- /MW:%s -->\s*</section>\n?" % MARK, txt, re.S)
    if m:
        txt = txt[:m.start()] + sec + txt[m.end():]
    elif f"<!-- MW:{MARK} -->" in txt:              # 毎日の回で report が置いた形（見出しは道具の定型のまま）
        txt = re.sub(r"<!-- MW:%s -->.*?<!-- /MW:%s -->" % (MARK, MARK), lambda _m: f"<!-- MW:{MARK} -->\n{inner}\n<!-- /MW:{MARK} -->",
                     txt, count=1, flags=re.S)
    else:
        at = _anchor(txt)
        if at < 0:
            raise RuntimeError("節を置く場所が見つからない")
        txt = txt[:at] + sec + txt[at:]
    return re.sub(r'("dateModified":\s*")[^"]*(")', lambda mm: mm.group(1) + today + mm.group(2), txt)


def backfill_note(pub, today, extra=""):
    return (f"<p><b>この節について</b>：この節は{jst_date_ja(today)}に後から足しました。数字は、この記事を公開した日"
            f"（{jst_date_ja(pub)}）の記録から計算しています。{extra}</p>")


# ─────────────── 毎日の新しい方法の回（#153〜） ───────────────
def _lab_versions():
    try:
        shas = subprocess.run(["git", "log", "--format=%H", "--", "method-lab.json"], cwd=ROOT,
                              capture_output=True, text=True, check=True).stdout.split()
    except Exception:
        shas = []
    yield json.load(open(os.path.join(ROOT, "method-lab.json"), encoding="utf-8"))
    for sha in shas:
        try:
            yield json.loads(subprocess.run(["git", "show", f"{sha}:method-lab.json"], cwd=ROOT,
                                            capture_output=True, text=True, check=True).stdout)
        except Exception:
            continue


def chosen_by_date(dates):
    found = {}
    for lab in _lab_versions():
        for d, b in (lab.get("batches") or {}).items():
            if d in dates and d not in found and (b or {}).get("chosen"):
                found[d] = b["chosen"]
        if all(d in found for d in dates):
            break
    return found


def cmd_methods(args):
    today = dt.date.fromisoformat(args.today)
    reg = json.load(open(os.path.join(ROOT, "method-lab-registry.json"), encoding="utf-8"))
    retired = {m["id"]: m for m in reg.get("methods", []) if m.get("status") == "retired"}
    arts = {}
    for f in sorted(glob.glob(os.path.join(ROOT, "guide-signal-lab-*.html"))):
        txt = open(f, encoding="utf-8").read()
        if "<!-- MW:METHOD_RESULT -->" not in txt:
            continue
        n = re.search(r"guide-signal-lab-(\d+)\.html", f).group(1)
        cp = os.path.join(ROOT, "drafts", "labnotes", f"lab-{n}-method-claims.json")
        d = json.load(open(cp, encoding="utf-8")).get("method_date") if os.path.exists(cp) else None
        pub = re.search(r'"datePublished":\s*"([^"]+)"', txt).group(1)
        if d is None:
            d = pub
        if f"<!-- MW:{MARK} -->" in txt and "data-mw-estimate" not in txt:   # 毎日の回で report が入れた（後から足したものではない）
            continue
        arts[f] = (n, d, pub, txt)
    chosen = chosen_by_date({v[1] for v in arts.values()})
    changed = 0
    for f, (n, d, pub, txt) in arts.items():
        ch = chosen.get(d)
        if not ch:
            print(f"❌ #{n}（{d}）: method-lab の記録が見つからない")
            continue
        extra = ""
        r = retired.get(ch.get("id"))
        if r:
            extra = (f"この方法は、その後{jst_date_ja(dt.date.fromisoformat(r['retired_at'][:10]))}に、"
                     "研究中の中で成績が低いとして外しました。")
        box = RR.estimate_box(ch, extra=backfill_note(dt.date.fromisoformat(pub), today, extra))
        new = put_section(txt, RR.EST_HEAD, box, args.today)
        if new != txt:
            changed += 1
            if args.apply:
                open(f, "w", encoding="utf-8").write(new)
        print(f"#{n} {d} {ch.get('status')} {'（その後外した）' if r else ''}")
    print(f"--- {'書いた' if args.apply else '書く予定'} {changed} 本 ---")


# ─────────────── シグナルの条件を確かめた回（〜#152） ───────────────
def _pip(t):
    return 0.01 if "JPY" in t.upper() else 0.0001


def _at(s):
    return SV.parse_asof(s) if s else None


def signal_trades(log, filt, asof):
    """主役の条件に当てはまり、asof までに決着（利確・損切り・期限切れ）したシグナル → [(発火日時, 時間足, 損益, ピップス or None)]"""
    out = []
    for d in log:
        if d.get("outcome") not in ("tp1", "tp2", "sl", "expired"):
            continue
        fa, ra = _at(d.get("fired_at")), _at(d.get("outcome_resolved_at"))
        if fa is None or ra is None or fa > asof or ra > asof:
            continue
        if not SV.match(d, filt):
            continue
        r = SW.r_used(d, net=True, itt=True)
        if r is None:
            continue
        t = d.get("ticker") or ""
        pips = None
        if t.endswith("=X") and d.get("entry") and d.get("stop_loss"):
            pips = r * abs(d["entry"] - d["stop_loss"]) / _pip(t)
        out.append((fa, d.get("timeframe"), r, pips))
    return out


def tf_starts(log):
    st = {}
    for d in log:
        fa = _at(d.get("fired_at"))
        tf = d.get("timeframe")
        if fa and tf and (tf not in st or fa < st[tf]):
            st[tf] = fa
    return st


def _months(lo, hi):
    return max((hi - lo).total_seconds() / 86400 / 30.4375, 1e-9)


def signal_rows(trs, starts, asof):
    """[(計算のもと, 1か月の合図の数, 1か月の損益〔売買は20回まで〕, 要約の文の頭, その期間の名前, その期間の合計の損益)]。
    記録は短い（2026-05-20 から）ので、1年に伸ばさずに「その期間の合計」を出す。"""
    cap = RR.EST_MAX_PER_MONTH
    rows = []
    if not trs:
        return rows
    first = min(starts[t[1]] for t in trs)          # 当てはまった時間足の記録の始まり（いちばん早いもの）
    mo = _months(first, asof)
    mean = sum(t[2] for t in trs) / len(trs)
    pm = len(trs) / mo
    rows.append((f"記事の日までの全部（{len(trs)}回）<br><small>記録の始まりから記事を公開した日まで</small>", pm,
                 mean * min(pm, cap), "記事の日までの記録を当てはめると", f"約{mo:.1f}か月で", mean * min(pm, cap) * mo))
    since = asof - dt.timedelta(days=RECENT_DAYS)
    rec = [t for t in trs if t[0] >= since]
    if (asof - first).days >= 2 * RECENT_DAYS and len(rec) >= 20:
        rmo = RECENT_DAYS / 30.4375
        rpm = len(rec) / rmo
        rmean = sum(t[2] for t in rec) / len(rec)
        rows.append((f"最近（記事の日の前の{RECENT_DAYS}日・{len(rec)}回）", rpm, rmean * min(rpm, cap),
                     f"最近（記事の日の前の{RECENT_DAYS}日）の記録では", f"{RECENT_DAYS}日で", rmean * min(rpm, cap) * rmo))
    months = {}
    for t in trs:
        j = t[0].astimezone(JST)
        months.setdefault((j.year, j.month), []).append(t[2])
    full = []
    for (y, m), rs in months.items():
        lo = dt.datetime(y, m, 1, tzinfo=JST)
        hi = dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=JST)
        if lo >= first.astimezone(JST) and hi <= asof:
            full.append((sum(rs) / len(rs) * min(len(rs), cap), y, m, len(rs)))
    if len(full) >= 2:
        s, y, m, k = min(full)
        rows.append((f"いちばん悪かった月（{y}年{m}月・{k}回）", float(k), s, f"いちばん悪かった{y}年{m}月は", "その1か月で", s))
    return rows


def signal_box(trs, starts, asof, pub, today, name):
    per_r = RR.EST_CAPITAL * RR.EST_RISK
    cap = RR.EST_MAX_PER_MONTH
    rows = signal_rows(trs, starts, asof)
    note_extra = ""
    days = (asof - min(starts[t[1]] for t in trs)).days if trs else 0
    if trs and days < 90:
        note_extra = f"記録の期間が{days}日と短いので、1か月あたりの数字はぶれが大きくなります。"
    if trs and len(trs) < 30:
        note_extra += f"当てはまる回数が{len(trs)}回と少ないので、偶然の影響を大きく受けます。"
    if rows:
        said = []
        for i, (_l, _pm, mr, head, span, tot) in enumerate(rows):
            if i == len(rows) - 1 and span == "その1か月で" and len(rows) > 1:
                said.append(f"{head}、その1か月で{RR._yen(mr * per_r)}")
            else:
                said.append(f"{head}、1か月あたり{RR._yen(mr * per_r)}" + (f"（{span}合計{RR._yen(tot * per_r)}）" if i == 0 else ""))
        summary = ("<div class=\"s-note\" data-mw-method-snippet=\"estimate-sum\"><p><b>100万円で使っていたら</b>："
                   + "でした。".join(said) + "でした（1回の損切りで失う額を元手の1%にした場合）。</p></div>\n")
        body = "".join(f"<tr><td>{label}</td><td>{RR._yen(mr * per_r)}</td><td>{span}<br>{RR._yen(tot * per_r)}</td>"
                       f"<td>{RR._count_cell(pm)}</td><td>{RR._r(mr)}</td></tr>" for label, pm, mr, _h, span, tot in rows)
        table = (summary + "<div class=\"s-table-wrap\" data-mw-method-snippet=\"estimate\"><table class=\"s-table\"><thead><tr>"
                 "<th style=\"min-width:9em\">計算のもと</th><th>100万円で1か月</th><th>その期間の合計</th>"
                 "<th>1か月の合図の数</th><th>1か月の損益<br><small>（損切り幅を1として）</small></th></tr></thead><tbody>" + body +
                 "</tbody></table><p class=\"s-chart-note\">1回の売買で損切りになったときに失う額を、元手100万円の1%（1万円）に"
                 "そろえた場合の計算です（損切り幅の1倍が1万円）。費用（スプレッド）は引いたあとです。税金は引いていません"
                 "（税金の割合は商品によって違い、ビットコインでは、もうけの約20%より高くなることがあります）。"
                 "増えたぶんを次の売買に回さない計算です。" + (RR.EST_CAP_NOTE if any(r[1] > cap for r in rows) else "") +
                 "記録が短いので、1年分には直していません。</p></div>")
    else:
        table = ("<div class=\"s-note\" data-mw-method-snippet=\"estimate\"><p>記事の日までに、この条件に当てはまって決着した"
                 "シグナルが無いため、1か月の試算は出せません。</p></div>")
    fx_trs = [t for t in trs if t[3] is not None]
    if fx_trs:
        pm = len(fx_trs) / _months(min(starts[t[1]] for t in fx_trs), asof)
        mean_p = sum(t[3] for t in fx_trs) / len(fx_trs)
        part = "為替の売買だけを" if len(fx_trs) < len(trs) else ""
        pips = (f"<p><b>ピップスでは</b>：{part}ピップス（為替の値動きの単位。ドル円なら0.01円）に直すと、{len(fx_trs)}回で"
                f"1回あたり平均{mean_p:+.1f}ピップス（費用を引いたあと）、1か月に平均約{pm:.1f}回"
                + (f"（売買は{cap}回まで）" if pm > cap else "") +
                f"なので、1か月に約{mean_p * min(pm, cap):+.0f}ピップスでした。</p>").replace("-", "−")
    elif trs:
        pips = ("<p><b>ピップスでは</b>：ピップス（ドル円なら0.01円にあたる、為替の値動きの単位）は為替だけで使う数え方です。"
                "この条件に当てはまったシグナルは為替以外だけなので、ピップスでは数えられません。"
                "かわりに、損切り幅を1としたときの倍率と円で示しています。</p>")
    else:
        pips = ""
    about = (f"<p><b>この節について</b>：この節は{jst_date_ja(today)}に後から足しました。数字は、この記事を公開した日"
             f"（{jst_date_ja(pub)}）までにサイトが出したシグナルのうち、「{H.escape(name)}」に当てはまるものを、"
             "その後の値動きで損切りか利確まで追った記録から計算しています（実際の売買の結果ではありません）。"
             "利確は損切り幅の1.33倍（1回目）か2倍（2回目）のもうけ、損切りは1倍の損として数え、"
             f"期限までにどちらにも届かなかったものは0として数えました。{note_extra}</p>")
    neg = ""
    if rows and rows[0][2] <= 0:
        neg = "<p>記事の日までの平均が損なので、この計算では元手は減っています。</p>"
    note = ("<div class=\"s-note\" data-mw-method-snippet=\"estimate-note\">" + about + neg + pips +
            RR.estimate_cautions("条件に合う銘柄のどれか", what="条件") + "</div>")
    return table + "\n" + note


def skip_box():
    return ("<div class=\"s-note\" data-mw-method-snippet=\"estimate-note\"><p>この回は、1つの売買の条件の成績を確かめる回ではないため、"
            "100万円で使っていた場合の試算は出していません。研究日誌のほかの回では、記事の終わりに、その回の条件や方法を"
            "100万円で使っていた場合の試算を載せています。</p>"
            "<p>⚠️ <b>どの方法でも、実際のお金で売買するときは、その前に必ずデモ口座（お金を使わずに練習できる口座）で"
            "試してください。</b>過去の記録どおりに動くとは限りません。</p>"
            "<p>⚖️ <b>投資は自己責任です。</b>この記事の数字は過去の記録をもとにした計算で、将来の成果を約束するものではありません。"
            "売買をすすめるものでもありません。売買するかどうかは、ご自身で判断してください。</p></div>")


def article_asof(n, txt):
    cp = os.path.join(ROOT, "drafts", "labnotes", f"lab-{n}-claims.json")
    if os.path.exists(cp):
        a = json.load(open(cp, encoding="utf-8")).get("asof")
        if a:
            return SV.parse_asof(a)
    pub = re.search(r'"datePublished":\s*"([^"]+)"', txt).group(1)
    return dt.datetime.fromisoformat(pub[:10] + "T06:00:00+09:00")


def cmd_signals(args):
    today = dt.date.fromisoformat(args.today)
    log = json.load(open(os.path.join(ROOT, "signals-log.json"), encoding="utf-8"))
    starts = tf_starts(log)
    mp = {}
    for p in args.map:
        for x in json.load(open(p, encoding="utf-8")):
            mp[int(x["n"])] = x
    changed = 0
    report = []
    for n in sorted(mp):
        f = os.path.join(ROOT, f"guide-signal-lab-{n:03d}.html")
        if not os.path.exists(f):
            continue
        txt = open(f, encoding="utf-8").read()
        if "<!-- MW:METHOD_RESULT -->" in txt:
            continue
        x = mp[n]
        pub = dt.date.fromisoformat(re.search(r'"datePublished":\s*"([^"]+)"', txt).group(1)[:10])
        filt = {k: v for k, v in (x.get("filter") or {}).items() if k not in ("fired_before", "fired_from")}
        bad = [k for k in filt if k not in SV.ALLOWED_FILTER_KEYS]
        if x.get("filter") and not bad:
            asof = article_asof(f"{n:03d}", txt)
            trs = signal_trades(log, filt, asof)
            head, inner = SIG_HEAD, signal_box(trs, starts, asof, pub, today, x.get("name") or "この条件")
            rows = signal_rows(trs, starts, asof)
            report.append((n, len(trs), rows[0][2] * RR.EST_CAPITAL * RR.EST_RISK if rows else None,
                           f"{x.get('name')}｜合図 {rows[0][1]:.0f}回/月" if rows else x.get("name")))
        else:
            head, inner = SKIP_HEAD, skip_box()
            report.append((n, None, None, f"skip: {x.get('skip') or bad}"))
        new = put_section(txt, head, inner, args.today)
        if new != txt:
            changed += 1
            if args.apply:
                open(f, "w", encoding="utf-8").write(new)
    for n, k, yen, name in report:
        print(f"#{n:03d} {'' if k is None else f'{k}回'} {'' if yen is None else f'{yen:+,.0f}円/月'} {name}")
    print(f"--- {'書いた' if args.apply else '書く予定'} {changed} 本 ---")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("methods", "signals"):
        p = sub.add_parser(name)
        p.add_argument("--apply", action="store_true")
        p.add_argument("--today", default=dt.datetime.now(JST).date().isoformat())
        if name == "signals":
            p.add_argument("--map", nargs="+", required=True)
    args = ap.parse_args()
    {"methods": cmd_methods, "signals": cmd_signals}[args.cmd](args)


if __name__ == "__main__":
    main()
