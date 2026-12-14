# -*- coding: utf-8 -*-
"""
backfill_money_estimate.py — 研究日誌の過去の記事にも「おわりに：100万円で使っていたら？（過去の記録からの試算）」の節を足す
（2026-12-14 オーナー「はいメインに入れてください。過去の研究日誌もすべて入れてください」）。

毎日の回は research_rotation.py report が自動で入れる（2026-12-14〜）。この道具は、それより前に公開した記事に1回だけ足すためのもの。
何度動かしてもよい（目印 <!-- MW:MONEY_ESTIMATE --> がある記事は中身だけ作り直す）。

  python backfill_money_estimate.py methods [--apply]
      #153〜（毎日の新しい方法の回）：その日の method-lab.json の記録（いまの版 → git の履歴）から research_rotation.estimate_box で作る
  python backfill_money_estimate.py signals --map 主役の条件.json [--apply]
      〜#152（シグナルの条件を確かめた回）：記事の主役の条件（filter）に当てはまるシグナルを signals-log から
      取れるだけ長い期間（記録の全部＝記録の始まり〜今日）の損益の合計を月の数で割った1か月平均を答えにし
      （2026-12-14 オーナー「1か月ではなく、できるだけ長く取れた分を、2年だったら24で割って」）、
      内訳として「記事の日のあと」「記事の日まで」も出す。記事の日までの記録は、その回がその条件を取り上げる
      きっかけになった記録＝良く見えやすい。それだけを今日の日付で載せると誤解を招く
      （compliance-reviewer 2026-12-14 の黒1：記事の日まで+の77本のうち69本が、そのあとは−）。
      線1＝30日未満か30回未満の期間は円もピップスも出さない。線2＝90日未満か100回未満は答えの1文で「短い」とことわる。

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
    if pub >= today:      # 記事と同じ日に足した回は「後から足した」とは書かない（コンプラ 12/14）
        return f"<p>{extra}</p>" if extra else ""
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


def _trades(log, filt, lo, hi):
    """主役の条件に当てはまり、lo より後に出て hi までに決着（利確・損切り・期限切れ）したシグナル
    → [(発火日時, 時間足, 損益, ピップス or None)]。lo=None は記録の始まりから。"""
    out = []
    for d in log:
        if d.get("outcome") not in ("tp1", "tp2", "sl", "expired"):
            continue
        fa, ra = _at(d.get("fired_at")), _at(d.get("outcome_resolved_at"))
        if fa is None or ra is None or fa > hi or ra > hi or (lo is not None and fa <= lo):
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


def signal_trades(log, filt, asof):
    """記事の日まで（記録の始まり〜asof に出て asof までに決着）"""
    return _trades(log, filt, None, asof)


def log_end(log, today):
    """記録の終わり＝今日の終わり（JST）と、記録の最後の決着のうち早いほう"""
    last = max((x for x in (_at(d.get("outcome_resolved_at")) for d in log) if x), default=None)
    eod = dt.datetime.combine(today, dt.time(23, 59, 59), tzinfo=JST)
    return min(last, eod) if last else eod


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


MIN_DAYS, MIN_N = 30, 30        # 線1: これより短い・少ない期間は円もピップスも出さない（コンプラ 2026-12-14）
SHORT_DAYS, SHORT_N = 90, 100   # 線2: これより短い・少ない期間は、答えの1文の中で「短い」とことわる


def capped_sum(trs, idx, lo, hi):
    """月ごとに「1か月20回まで」にそろえてから足した損益の合計（idx=2 は損切り幅を1とした損益、3 はピップス）。
    端の月（期間に一部だけ入る月）の上限は、入る日数の割合で割り引く。→ (合計, 上限にかかった月があったか)"""
    by = {}
    for t in trs:
        if t[idx] is None:
            continue
        j = t[0].astimezone(JST)
        by.setdefault((j.year, j.month), []).append(t[idx])
    total, capped = 0.0, False
    for (y, m), vs in by.items():
        ms = dt.datetime(y, m, 1, tzinfo=JST)
        me = dt.datetime(y + (m == 12), m % 12 + 1, 1, tzinfo=JST)
        cover = max((min(me, hi) - max(ms, lo)).total_seconds(), 0) / (me - ms).total_seconds()
        lim = RR.EST_MAX_PER_MONTH * cover
        if len(vs) > lim + 1e-9:
            capped = True
        total += sum(vs) / len(vs) * min(len(vs), lim)
    return total, capped


class Period:
    """1つの期間の数え（記録の全部／記事の日のあと／記事の日まで）。
    1か月平均＝月ごとに20回までにそろえてから足した損益の合計 ÷ 月の数（コンプラ 2026-12-14 の黒2の直し：
    期間の平均の回数で上限を決めると、合図の多い月の売買が答えの数字にそのまま入る）。"""

    def __init__(self, trs, lo, hi):
        self.trs, self.lo, self.hi = trs, lo, hi
        self.n = len(trs)
        self.days = max((hi - lo).days, 0)
        self.mo = _months(lo, hi)
        self.pm = self.n / self.mo
        self.mean = sum(t[2] for t in trs) / self.n if trs else 0.0
        self.tot, self.capped = capped_sum(trs, 2, lo, hi)              # 損切り幅を1とした損益の合計（20回まで）
        self.mr = self.tot / self.mo                                   # 1か月平均
        self.ok = self.days >= MIN_DAYS and self.n >= MIN_N          # 線1
        self.short = self.days < SHORT_DAYS or self.n < SHORT_N       # 線2

    def direction(self):
        """平均の向き（損／もうけ／0）"""
        if self.mean > 1e-12:
            return "もうけ"
        return "損" if self.mean < -1e-12 else "0"

    def fx(self):
        """為替の売買だけ → (回数, 1か月の回数, 1回あたり平均ピップス, 1か月平均ピップス, 上限にかかった月があったか)"""
        f = [t for t in self.trs if t[3] is not None]
        if not f:
            return None
        tot, capped = capped_sum(f, 3, self.lo, self.hi)
        return len(f), len(f) / self.mo, sum(t[3] for t in f) / len(f), tot / self.mo, capped


def signal_periods(log, filt, starts, asof, end):
    """記録の全部（取れるだけ長い期間・答えの数字）と、その内訳の記事の日まで／記事の日のあと"""
    pre_trs = _trades(log, filt, None, asof)
    post_trs = _trades(log, filt, asof, end)
    all_trs = _trades(log, filt, None, end)
    first = min((starts[t[1]] for t in all_trs), default=asof)
    whole = Period(all_trs, first, end)
    pre = Period(pre_trs, min((starts[t[1]] for t in pre_trs), default=first), asof)
    post = Period(post_trs, asof, end)
    return whole, pre, post


def _ja_date(d):
    d = d.astimezone(JST)
    return f"{d.year}年{d.month}月{d.day}日"


def signal_box(whole, pre, post, pub, today, name, end):
    """取れるだけ長い期間（記録の全部）の損益の合計を月の数で割った1か月平均を答えにする（2026-12-14 オーナー「2年だったら24で割って」）。
    内訳として記事の日のあと・記事の日までも出す（記事の日までは、その回がその条件を取り上げるきっかけになった記録＝良く見えやすい）。"""
    per_r = RR.EST_CAPITAL * RR.EST_RISK
    cap = RR.EST_MAX_PER_MONTH
    y = lambda r: RR._yen(r * per_r)
    endj = _ja_date(end)
    startj = _ja_date(whole.lo)
    if whole.n == 0:
        table = ("<div class=\"s-note\" data-mw-method-snippet=\"estimate\"><p>この条件に当てはまって決着した"
                 "シグナルが無いため、1か月平均の試算は出せません。</p></div>")
    else:
        said = []
        if whole.ok:
            said.append(f"この条件の記録の全部（{startj}から{endj}まで・約{whole.mo:.1f}か月・{whole.n:,}回）を当てはめると、"
                        f"合計{RR._yen_total(whole.tot * per_r, start=False)}（100万円が約{(RR.EST_CAPITAL + whole.tot * per_r) / 10000:.1f}万円になった計算）"
                        f"で、約{whole.mo:.1f}か月で割った1か月平均は{y(whole.mr)}でした（1回の損切りで失う額を元手の1%にした場合）。")
            if whole.short:
                said.append(f"記録の全部でも{whole.days}日・{whole.n:,}回と短いので、偶然の影響を大きく受けます。")
        else:
            said.append(f"この条件の記録の全部が{whole.days}日・{whole.n:,}回と短すぎるので、円にした試算は出していません。")
        sel = ("記事の日までの記録は、この回がこの条件を取り上げるきっかけになった記録なので、良く見えやすい記録です。")
        lower = post.ok and pre.ok and post.mr < pre.mr
        if pre.n * 2 > whole.n:
            # 答えの数字のほとんどが記事の日までの記録でできている＝その割合をすぐあとに必ず書く（コンプラ 12/14 の黒1）
            said.append(f"ただし、この{whole.n:,}回のうち{pre.n:,}回は記事の日までの記録です。{sel}"
                        "そのため、この1か月平均も良く見えやすい数字です"
                        + (f"（記事の日までだけでは1か月平均{y(pre.mr)}）" if pre.ok else "") + "。")
            if post.ok:
                said.append(f"記事を公開した日のあと（約{post.mo:.1f}か月）だけでは1か月平均{y(post.mr)}でした。"
                            + ("実際に、記事の日のあとの方が低い成績でした。" if lower else ""))
        else:
            parts = []
            if post.ok:
                parts.append(f"記事を公開した日のあと（約{post.mo:.1f}か月）だけでは1か月平均{y(post.mr)}")
            if pre.ok:
                parts.append(f"記事の日まで（約{pre.mo:.1f}か月）だけでは{y(pre.mr)}")
            if parts:
                said.append("このうち" + "、".join(parts) + "でした。")
            if pre.ok:
                said.append(sel + ("実際に、記事の日のあとの方が低い成績でした。" if lower else ""))
            elif pre.n:
                said.append(f"記事の日までは{pre.days}日・{pre.n:,}回と短すぎるので、分けた数字は出していませんが、"
                            "記録の全部には入っています。" + sel)
        if post.ok:
            if post.short:
                said.append(f"記事の日のあとの記録は{post.days}日・{post.n:,}回と短いので、偶然の影響を大きく受けます。")
        elif post.n == 0:
            said.append("記事を公開した日のあとは、まだ決着した売買がありません。")
        else:
            d = post.direction()
            head = f"記事を公開した日のあとは{post.days}日・{post.n:,}回と短すぎるので円にはしていません"
            if d == "もうけ":
                said.append(f"{head}。この{post.n:,}回だけでは平均はもうけでしたが、回数が少なすぎて、"
                            "これからも同じようになるかはわかりません。")
            elif d == "損":
                said.append(f"{head}が、この{post.n:,}回だけでは平均は損でした。"
                            + ("記事の日のあとの記録では、この1か月平均のようにはなっていません。" if whole.ok and whole.mr > 0 else ""))
            else:
                said.append(f"{head}。この{post.n:,}回だけでは、平均は0でした。")
        summary = ("<div class=\"s-note\" data-mw-method-snippet=\"estimate-sum\"><p><b>100万円で使っていたら</b>："
                   + "".join(said) + "</p></div>\n")

        def row(label, p, start=False):
            if not p.ok:
                if p.n == 0:
                    why, d = "決着した売買はまだありません", "まだありません"
                else:
                    d = f"平均は{p.direction()}"
                    why = f"短すぎるため（この{p.n:,}回だけでは、{d}）"
                return (f"<tr><td style=\"white-space:normal\">{label}</td><td>出していません<br><small>{why}</small></td>"
                        f"<td>約{p.mo:.1f}か月</td><td>{RR._count_cell(p.pm, p.capped)}</td><td>出していません<br><small>{d}</small></td></tr>")
            return (f"<tr><td style=\"white-space:normal\">{label}</td><td>{y(p.mr)}</td><td>約{p.mo:.1f}か月で<br>{RR._yen_total(p.tot * per_r, start=start)}</td>"
                    f"<td>{RR._count_cell(p.pm, p.capped)}</td><td>{RR._r(p.mr)}</td></tr>")
        body = row(f"記録の全部（{whole.n:,}回）<br><small>{startj}から{endj}まで</small>", whole, start=True)
        body += row(f"うち記事の日のあと（{post.n:,}回）<br><small>記事を公開した日の次から{endj}まで</small>", post)
        body += row(f"うち記事の日まで（{pre.n:,}回）<br><small>記録の始まりから記事を公開した日まで</small>", pre)
        capped = any(p.capped for p in (whole, pre, post))
        straddle = whole.n - pre.n - post.n
        cross = (f"記事の日までに出て、記事の日のあとに決着した売買（この回では{straddle:,}回）は、記録の全部にだけ入れています。"
                 "そのため、内訳の回数を足しても、記録の全部の回数になりません。") if straddle > 0 else ""
        table = (summary + "<div class=\"s-table-wrap\" data-mw-method-snippet=\"estimate\"><table class=\"s-table\"><thead><tr>"
                 "<th style=\"min-width:9em\">計算のもと</th><th>1か月平均</th><th>その期間の合計</th>"
                 "<th>1か月の合図の数</th><th>1か月平均の損益<br><small>（損切り幅を1として）</small></th></tr></thead><tbody>" + body +
                 "</tbody></table><p class=\"s-chart-note\">1か月平均は、その期間の損益の合計を月の数で割った数です"
                 "（月の数は、日数を1か月＝約30.4日で割ったもの）。1回の売買で損切りになったときに失う額を、元手100万円の1%（1万円）に"
                 "そろえた場合の計算です（損切り幅の1倍が1万円）。費用（スプレッド）は引いたあとです。税金は引いていません"
                 "（税金の割合は商品によって違い、ビットコインでは、もうけの約20%より高くなることがあります）。"
                 "増えたぶんを次の売買に回さない計算です。" + (RR.EST_CAP_NOTE if capped else "") +
                 f"{MIN_DAYS}日より短いか{MIN_N}回より少ない期間は、円にした試算を出していません。"
                 "記事の日までの記録は、この回がこの条件を取り上げるきっかけになった記録です。"
                 "そのため、記事の日のあとの記録より良く見えやすくなります。" + cross + "</p></div>")

    def pips_of(p, label):
        f = p.fx()
        if not f:
            return None
        n, pm, mean_p, mon, fcap = f
        if not (p.days >= MIN_DAYS and n >= MIN_N):
            return f"{label}の為替の売買は{n:,}回と少ないので、ピップスにした試算は出していません。"
        return (f"{label}は{n:,}回で1回あたり平均{mean_p:+.1f}ピップス（費用を引いたあと）、1か月に平均約{pm:.1f}回"
                + (f"（売買は1か月{cap}回まで）" if fcap else "") + f"なので、1か月平均で約{mon:+.0f}ピップスでした。").replace("-", "−")
    if whole.fx():
        part = "為替の売買だけを" if any(t[3] is None for t in whole.trs) else ""
        bits = [b for b in (pips_of(whole, "記録の全部"), pips_of(post, "このうち記事の日のあと"), pips_of(pre, "記事の日まで")) if b]
        pips = f"<p><b>ピップスでは</b>：{part}ピップス（為替の値動きの単位。ドル円なら0.01円）に直すと、" + "".join(bits) + "</p>"
    elif whole.n:
        pips = ("<p><b>ピップスでは</b>：ピップス（ドル円なら0.01円にあたる、為替の値動きの単位）は為替だけで使う数え方です。"
                "この条件に当てはまったシグナルは為替以外だけなので、ピップスでは数えられません。"
                "かわりに、損切り幅を1としたときの倍率と円で示しています。</p>")
    else:
        pips = ""
    about = (f"<p><b>この節について</b>：この節は{jst_date_ja(today)}に後から足しました。数字は、サイトが出したシグナルのうち"
             f"「{H.escape(name)}」に当てはまるものを、損切りか利確まで追った記録から計算しています（実際の売買の結果ではありません）。"
             f"取れるだけ長い期間（記録の始まりから{endj}まで）で数え、記事を公開した日（{jst_date_ja(pub)}）の前と後にも分けました。"
             "どれもその期間の終わりまでに決着したものだけを数えています。"
             "利確は損切り幅の1.33倍（1回目）か2倍（2回目）のもうけ、損切りは1倍の損として数え、"
             "期限までにどちらにも届かなかったものは0として数えました。</p>")
    neg = ""
    if whole.ok and whole.mr <= 0:
        neg = "<p>記録の全部の平均が損なので、この計算では元手は減っています。</p>"
    elif whole.ok and post.ok and post.mr <= 0:
        neg = "<p>記録の全部ではプラスでも、記事を公開した日のあとだけを見ると、元手は減っています。</p>"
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
    end = log_end(log, today)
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
            whole, pre, post = signal_periods(log, filt, starts, asof, end)
            head, inner = SIG_HEAD, signal_box(whole, pre, post, pub, today, x.get("name") or "この条件", end)
            k = RR.EST_CAPITAL * RR.EST_RISK
            report.append((n, f"全{whole.n}回{whole.days}日 {whole.mr * k:+,.0f}円{'' if whole.ok else '(出さず)'}",
                           f"前{pre.mr * k:+,.0f}{'' if pre.ok else '(出さず)'} 後{post.mr * k:+,.0f}{'' if post.ok else '(出さず)'}",
                           x.get("name")))
        else:
            head, inner = SKIP_HEAD, skip_box()
            report.append((n, "", "", f"skip: {x.get('skip') or bad}"))
        new = put_section(txt, head, inner, args.today)
        if new != txt:
            changed += 1
            if args.apply:
                open(f, "w", encoding="utf-8").write(new)
    for n, a, b, name in report:
        print(f"#{n:03d} {a} | {b} | {name}")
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
