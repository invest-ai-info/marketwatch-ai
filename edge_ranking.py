# -*- coding: utf-8 -*-
"""エッジ番付の「🤖 自動化の候補くらべ」（2026-12-16 オーナー「今まで検証したすべてのものをエッジ番付に登録…後で見返して自動売買に
組み込むかどうかを確認するため。成績の悪いものは検証済みリストに移動して、成績の良いものだけを比べて」）。

いまの番付（signal-lab-tracker.json）はサイトのシグナルの条件だけ。ここは、それ以外の研究（日経の時刻の手法・月末月初・持つ形・
日本株の空売り・毎日の新しい方法）のうち【過去のデータで費用を引いた平均がプラスのもの】を、4つの関門で並べて比べる。

  ① 過去のデータ … 先に決めた線を越えたか（◯）・平均はプラスだがまだはっきりしない（△）
  ② 数え直し     … 別の書き方で数え直して全部一致したか（recheck/records.json）
  ③ 実際の値段   … 本物のティック（売り買いの差・手数料こみ）のテスターでもプラスか（edge-local-records.json の real）
  ④ 前向き       … 登録した日より後のデータだけで確かめたか

位の決まり（コードが毎回決める・手で動かさない）＝幕内：④まで通った／十両：①〜③のうち2つ以上／幕下：それ以外。
番付から自動で外れるもの＝過去の平均が0以下・実際の値段で平均が0以下・前向きでストップ・見込みなしで終了（どれも検証済みリストへ）。
あとから「✅ プラスを確認」になった研究は、ここに書かなくても自動で入る（verified_list.collect の plus）。
新しい前向きを足したら CANDIDATES か NOT_LISTED（理由つき）に1行（tests/test_edge_ranking.py が見張る）。

⚠️ J-Quants で数えた研究は載せない（公開しない決まり）。⚠️ 前向きの途中の平均は出さない（回数だけ）。
⚠️ 研究の記録で、投資助言ではない。ここに載っても、自動で売買やメールにはつながらない。
実行: python edge_ranking.py   （番付を文字で出すだけ・何も書かない）
"""
import html
import json
import math
import os
import sys

import recheck_status as RS
import verified_list as V

ROOT = os.path.dirname(os.path.abspath(__file__))
LOCAL = "edge-local-records.json"


def _load(name, root=ROOT):
    try:
        with open(os.path.join(root, name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


# ── 過去の数字の読み方（どれも {"n","mean"(％か R),"win","t"} を返す。記録が読めなければ None＝その行は出さない） ──
def _p_verdict(f, cid):
    def g(root):
        v = (_load(f, root).get("verdicts") or {}).get(cid)
        if not v:
            return None
        m = v["mean"] * 100
        return {"n": v["n"], "mean": m, "win": v.get("win"), "t": v.get("t") or _t(v["mean"], v.get("lo"), v.get("hi"))}
    return g


def _p_detail(f, key, rule):
    def g(root):
        for x in (_load(f, root).get("result") or {}).get(key) or []:
            if x["rule"] == rule:
                s = x["s"]
                return {"n": s["n"], "mean": s["mean"], "win": s["win"], "t": s["t"]}
        return None
    return g


def _p_np1(k):
    def g(root):
        s = ((_load("nikkei-portfolio-lab.json", root).get("result") or {}).get("strategies") or {}).get(k)
        return {"n": s["all"]["n"], "mean": s["all"]["pct"], "win": s["all"]["win"], "t": s["all"]["t"]} if s else None
    return g


def _p_cal(q):
    def g(root):
        r = (_load("calendar-lab.json", root).get("results") or {}).get(q)
        return {"n": r["n"], "mean": r["mean"] * 100, "win": r["win_rate"], "t": _t(r["mean"], r["lo"], r["hi"])} if r else None
    return g


def _p_nr10():
    def g(root):
        r = (_load("nikkei-overnight-lab.json", root).get("result") or {}).get("Q1")
        return {k: r[k] for k in ("n", "mean", "win", "t")} if r else None
    return g


def _p_nights(buy, sell=""):
    """夜持ちの曜日の組み合わせ（NR10 の曜日ごとの表から・sell の曜日は売り＝損益を裏返し、費用を2回ぶん引く）"""
    def g(root):
        tb = (_load("nikkei-overnight-lab.json", root).get("result") or {}).get("tables") or {}
        w, c = tb.get("weekday") or {}, tb.get("cost") or {}
        if not w or not all(d in w for d in buy + sell):
            return None
        fee = c["0"]["mean"] - c["1"]["mean"]
        rows = [(w[d]["n"], w[d]["mean"], w[d]["sd"], w[d]["win"]) for d in buy]
        rows += [(w[d]["n"], -w[d]["mean"] - 2 * fee, w[d]["sd"], 1 - w[d]["win"]) for d in sell]
        n = sum(r[0] for r in rows)
        m = sum(r[0] * r[1] for r in rows) / n
        var = sum((r[0] - 1) * r[2] ** 2 + r[0] * (r[1] - m) ** 2 for r in rows) / (n - 1)
        return {"n": n, "mean": m, "win": sum(r[0] * r[3] for r in rows) / n, "t": m / math.sqrt(var / n)}
    return g


def _p_tai():
    def g(root):
        k = ((_load("taishaku-lab.json", root).get("result") or {}).get("groups") or {}).get("K2")
        if not k:
            return None
        e = k["eras"]["e3"]
        return {"n": e["n"], "mean": e["value"] * 100, "win": (k.get("read") or {}).get("e3", {}).get("tai", {}).get("win"),
                "t": _t(e["value"], e["lo"], e["hi"])}
    return g


def _t(mean, lo, hi):
    return mean / ((hi - lo) / 3.92) if lo is not None and hi is not None and hi > lo else None


N = "日経225"
# id … 番付の行／line … ①で先に決めた線を越えた（True）か／real … edge-local-records.json の real の鍵／recount … recheck の記録の名前
# fwd … (前向きの記録, 腕, 目標の言葉)／demo … デモ口座で動かしている
CANDIDATES = [
    {"id": "NR10F-Q2", "market": N, "name": "月曜の夕方に買い、火曜の朝8時45分に売る", "past": _p_nights("月"), "recount": "NR10-Q1",
     "real": "NR10F-Q2", "fwd": ("nikkei-nr10-forward.json", "Q2", "2029-12-14 に判定"), "demo": True,
     "note": "5つの曜日から一番良いものを選んだ形＝過去の数字は良く見えすぎている"},
    {"id": "NR6", "market": N, "name": "3日続けて昼間に上げた翌朝、9時に売り、15時まで持つ（損切り0.5％）", "line": True,
     "past": _p_detail("nikkei-entry-search2.json", "confirm", "PS3ua"), "recount": "NR6-Q1", "plus": "NR6-Q1", "real": "NR6",
     "fwd": ("nikkei-streak-forward.json", "S", "50回で判定"), "demo": True, "note": "確かめた期間は38回だけ＝少ない"},
    {"id": "NR10", "market": N, "name": "平日の夕方に買い、次の朝8時45分に売る（金曜は持たない）", "line": True, "past": _p_nr10(),
     "recount": "NR10-Q1", "plus": "NR10-Q1", "fwd": ("nikkei-nr10-forward.json", "Q1", "2029-12-14 に判定"),
     "note": "もうけの大半は月曜の晩。売り買いの差が大きい口座（1回14円）ではほぼ消える"},
    {"id": "CI", "market": "為替＋株価指数", "name": "金利の高い通貨と株価指数を半分ずつ持ち、月に1回だけ入れ替える", "line": True, "ci": True,
     "fwd": ("carry-index-forward.json", "M", "36か月ごとに見張り"),
     "note": "いつも持つ形なので、ほかの行と数字の意味がちがう。月に1回だけなので、前向きは崩れていないかの見張り。小さな口座では最小の枚数が大きすぎる（目安1,000万円）"},
    {"id": "J36-B", "market": "日本株（空売り）", "name": "前の日に5％以上上げ、今朝もその株だけ高く寄った株を、寄りで売り引けで買い戻す", "line": True,
     "past": _p_tai(), "recount": "J36", "fwd": ("auction-forward.json", "B0", ""),
     "note": "数字は2023年10月からの分。1回の負けが25％になった例がある。制度で空売りできる株だけの数字で、売り禁や逆日歩は入っていない"},
    {"id": "NR5-D", "market": N, "name": "前の晩にNYダウが1％より上げた翌朝、9時に売る（利確・損切り0.25％）",
     "past": _p_detail("nikkei-entry-search.json", "confirm", "CD10ua"), "real": "NR5",
     "fwd": ("nikkei-nyup-forward.json", "D", "100回で判定"), "demo": True},
    {"id": "NR5-N", "market": N, "name": "前の晩にナスダックが1％より上げた翌朝、9時に売る（利確・損切り0.25％）",
     "past": _p_detail("nikkei-entry-search.json", "confirm", "CI10ua"), "real": "NR5",
     "fwd": ("nikkei-nyup-forward.json", "N", "100回で判定"), "demo": True},
    {"id": "R10F-F1", "market": N, "name": "昼休みの間に0.2％以上動いた日、同じ向きに午後を持つ", "past": _p_np1("C"), "real": "R10F-F1",
     "fwd": ("lunch-gap-forward.json", "F1", "100回で判定"), "demo": True},
    {"id": "R10F-F2", "market": N, "name": "毎日、昼休みの動きと同じ向きに午後を持つ", "past": _p_np1("C2"),
     "fwd": ("lunch-gap-forward.json", "F2", "250日で判定")},
    {"id": "R3-Q3", "market": N, "name": "月の最後の5日から翌月の2日目まで買って持つ", "past": _p_cal("Q3"), "real": "R3-Q3",
     "fwd": ("calendar-forward.json", "Q3", "36回で判定"), "demo": True, "note": "後半の時代は弱い"},
    {"id": "R3-Q1", "market": "米国株価指数", "name": "S&P500を月の最後の日から翌月の3日目まで買って持つ", "past": _p_cal("Q1"),
     "fwd": ("calendar-forward.json", "Q1", "36回で判定")},
    {"id": "NR8F-A1", "market": N, "name": "朝の窓が11時までに埋まったら、戻った向きに15時まで持つ",
     "past": _p_detail("nikkei-entry-search4.json", "detail", "ZFo"), "real": "NR8F-A1",
     "fwd": ("nikkei-nr8-forward.json", "A1", "200回で判定"), "demo": True},
    {"id": "NR8F-A2", "market": N, "name": "週の最後の日の14時に買い、15時に売る",
     "past": _p_detail("nikkei-entry-search4.json", "detail", "FFL"), "real": "NR8F-A2",
     "fwd": ("nikkei-nr8-forward.json", "A2", "200回で判定"), "demo": True},
    {"id": "NR8F-A3", "market": N, "name": "500円の区切りの近くで始まった日、区切りから離れる向きに15時まで持つ（損切り0.5％）",
     "past": _p_detail("nikkei-entry-search4.json", "detail", "RN500o"), "real": "NR8F-A3",
     "fwd": ("nikkei-nr8-forward.json", "A3", "200回で判定"), "demo": True},
    {"id": "NR8F-A4", "market": N, "name": "12時30分に前の日より1％以上動いていたら、その向きに入る（利確・損切り0.25％）",
     "past": _p_detail("nikkei-entry-search4.json", "detail", "ZC21010o"), "real": "NR8F-A4",
     "fwd": ("nikkei-nr8-forward.json", "A4", "200回で判定")},
    {"id": "NR8F-A5", "market": N, "name": "1,000円の区切りを越えたら、その向きに入る（利確1％・損切り0.5％）",
     "past": _p_detail("nikkei-entry-search4.json", "detail", "RC1000o"), "real": "NR8F-A5",
     "fwd": ("nikkei-nr8-forward.json", "A5", "200回で判定")},
    {"id": "NR9F-A1", "market": N, "name": "月曜の14時59分に買い、火曜の朝9時に売る",
     "past": _p_detail("nikkei-entry-search5.json", "detail", "W1L"), "fwd": ("nikkei-nr9-forward.json", "A1", "200回で判定"),
     "note": "上の「月曜の夕方に買い」とほとんど同じ取引（時刻だけちがう）"},
    {"id": "NR9F-A2", "market": N, "name": "朝の窓が0.5％より大きい日、14時59分に窓と逆向きに入り、次の朝9時に出る",
     "past": _p_detail("nikkei-entry-search5.json", "detail", "G05a"), "fwd": ("nikkei-nr9-forward.json", "A2", "200回で判定")},
    {"id": "NR9F-A3", "market": N, "name": "毎日、14時59分に朝の窓と逆向きに入り、次の朝9時に出る",
     "past": _p_detail("nikkei-entry-search5.json", "detail", "G00a"), "fwd": ("nikkei-nr9-forward.json", "A3", "200回で判定")},
    {"id": "NR9F-A4", "market": N, "name": "昼間に0.5％より下げた日、14時59分に買い、次の朝10時に売る",
     "past": _p_detail("nikkei-entry-search5.json", "detail", "D05da"), "fwd": ("nikkei-nr9-forward.json", "A4", "200回で判定")},
    {"id": "NR9F-A5", "market": N, "name": "昼間に1％より動いた日、14時59分に逆向きに入り、次の朝10時に出る",
     "past": _p_detail("nikkei-entry-search5.json", "detail", "D10ba"), "fwd": ("nikkei-nr9-forward.json", "A5", "200回で判定")},
    {"id": "NR10F-Q3", "market": N, "name": "月・火・水の夕方に買い、次の朝8時45分に売る", "past": _p_nights("月火水"), "recount": "NR10-Q1",
     "fwd": ("nikkei-nr10-forward.json", "Q3", "2029-12-14 に判定"), "note": "「平日の夕方に買い」から木曜を外した形"},
    {"id": "NR10F-Q4", "market": N, "name": "月・火・水の夕方は買い、木曜の夕方だけ売り、次の朝に出る", "past": _p_nights("月火水", "木"),
     "recount": "NR10-Q1", "fwd": ("nikkei-nr10-forward.json", "Q4", "2029-12-14 に判定"), "note": "「平日の夕方に買い」の木曜を逆にした形"},
]
# 前向きで数えているが番付に載せないもの（過去の費用後がプラスと言えない、または過去の数字が無い）
NOT_LISTED = {
    ("yori-forward.json", "F5"): "過去の数字で費用後プラスと言えない",
    ("gap-forward.json", "B"): "過去の数字では、実際の売り買いの差を引くとプラスと言えない",
    ("intraday-disclosure-forward.json", "U"): "過去の数字が無い（前向きだけ）",
    ("intraday-disclosure-forward.json", "D"): "過去の数字が無い（前向きだけ）",
    ("oj6-forward.json", "*"): "過去の数字で費用後プラスと言えない",
}
# 🛡 買う・売るではなく「入らないほうがいい場面」で残ったもの（数字は終わった記録＝もう変わらない。出どころは RESEARCH_LABS.md の各行）
GUARDS = [
    ("前の日に5％以上上げ、今朝もその株だけ1％以上高く寄った日本株", "寄りのあと、その日のうちに下げることが多かった", "2006年からの3つの時代とも、ほかの朝より弱い（差の平均 −0.5〜−0.9％）"),
    ("前の日の売買代金が、いつもの5倍以上になった日本株", "寄りのあと、その日のうちに下げることが多かった", "2006年からの3つの時代とも、ほかの朝より弱い（差の平均 −0.3〜−0.5％）"),
    ("その週に、同じ業種の中でいちばん上げた日本株", "次の1週間は、ほかの株より弱かった", "1,215週の平均で 0.25％弱い"),
    ("急に上げて付けた、上場来高値", "そのあと大きく下げる「罠」になる割合が高かった", "3つの時代とも罠の割合が約2倍（41〜50％と24〜25％）"),
]


def _forward(c, root):
    """④ の状態 → (印, 言葉)。印＝pass／run／pause／none／stop。途中の平均は出さない"""
    if not c.get("fwd"):
        return "none", "まだ始めていない"
    f, cid, goal = c["fwd"]
    r = V.retired(f, cid)
    if r:
        swap = "入れ替え" in (r.get("lead") or "")
        return ("pause", "研究の入れ替えで止めた") if swap else ("stop", "見込みなしで止めた")
    d = _load(f, root)
    v = (d.get("verdicts") or {}).get(cid)
    if v:
        return ("pass", "前向きでもプラス") if v.get("status") == "plus" else ("stop", "前向きでストップ")
    n = V._count(d, cid)
    n = n if isinstance(n, int) else 0
    u = "か月" if c.get("ci") else "回"
    return "run", f"{n}{u}（{goal}）" if goal else f"{n}{u}"


def _recount(name, root):
    return bool(name) and (_load("recheck/records.json", root).get(name) or {}).get("agreement") == 1.0


def _method_rows(root):
    """毎日の新しい方法のうち前向きで採点中のもの（過去の2つの期間の線を越えて登録されたもの）"""
    out = []
    for m in _load(V.METHOD_REG, root).get("methods") or []:
        p = (m.get("past") or {}).get("confirm") or {}
        if m.get("status") not in ("tracking", "promoted") or not p.get("n") or (p.get("mean") or 0) <= 0:
            continue
        n = (m.get("forward") or {}).get("n") or 0
        nm = m["name"].replace("」かつ「", "、さらに").replace("「", "").replace("」", "")
        out.append({"id": m["id"], "market": m.get("universe_ja") or "", "name": f"{nm}（{(m.get('exit_ja') or '').split('（')[0]}）", "unit": "R",
                    "past": {"n": p["n"], "mean": p["mean"], "win": p.get("win"), "t": _t(p["mean"], p.get("lo"), p.get("hi"))},
                    "g1": True, "g2": False, "g3": None, "real": None,
                    "fwd": ("pass", "前向きでもプラス") if m["status"] == "promoted" else ("run", f"{n}回"),
                    "demo": False, "note": "数千の組み合わせから残ったもの＝過去の数字は良く見えすぎている"})
    return out


def model(root=ROOT):
    local = _load(LOCAL, root)
    rows, out = [], []
    for c in CANDIDATES:
        r = {"id": c["id"], "market": c["market"], "name": c["name"], "unit": "％", "g1": bool(c.get("line")), "demo": bool(c.get("demo")),
             "note": c.get("note", ""), "g2": _recount(c.get("recount"), root), "ci": None}
        if c.get("ci"):
            ci = local.get("CI")
            if not ci:
                continue
            r.update(past=None, ci=ci, g3=ci["real"]["total_pct"] > 0, real=None)
        else:
            p = c["past"](root)
            if not p:
                continue
            real = (local.get("real") or {}).get(c.get("real")) if c.get("real") else None
            r.update(past=p, real=real, g3=None if not real else real["mean"] > 0)
        r["fwd"] = _forward(c, root)
        why = ("過去の平均が費用後マイナス" if r["past"] and r["past"]["mean"] <= 0 else
               f"実際の値段で数えると費用後マイナス（{r['real']['n']}回・1回 {r['real']['mean']:+.1f}円）" if r["g3"] is False and r["real"] else
               r["fwd"][1] if r["fwd"][0] == "stop" else "")
        (out if why else rows).append(dict(r, why=why))
    rows += _method_rows(root)
    # あとから「✅ プラスを確認」になった研究（上の表に名前が無いもの）も自動で入れる
    known = {c.get("plus") for c in CANDIDATES}
    arms = {(c["fwd"][0], c["fwd"][1]) for c in CANDIDATES if c.get("fwd")}
    cwd = os.getcwd()
    try:
        os.chdir(root)
        plus = V.collect()[1]
    finally:
        os.chdir(cwd)
    for x in plus:
        lab = V._label(x)
        if lab in known or (x.get("file"), x["id"]) in arms:
            continue
        v = x["v"]
        rows.append({"id": lab, "market": "", "name": x["title"], "unit": "R" if x.get("unit") == "R" else "％", "g1": True,
                     "g2": _recount(lab, root), "g3": None, "real": None, "ci": None, "demo": False, "note": "", "why": "",
                     "past": {"n": v["n"], "mean": v["mean"] * (1 if x.get("unit") == "R" else 100), "win": None,
                              "t": v.get("t") or _t(v["mean"], v.get("lo"), v.get("hi"))}, "fwd": ("none", "まだ始めていない")})
    for r in rows:
        r["gates"] = int(r["g1"]) + int(r["g2"]) + int(bool(r["g3"]))
        r["rank"] = "幕内" if r["fwd"][0] == "pass" and r["gates"] >= 2 else "十両" if r["gates"] >= 2 else "幕下"
    order = {"幕内": 0, "十両": 1, "幕下": 2}
    rows.sort(key=lambda r: (order[r["rank"]], -r["gates"], -((r["past"] or {}).get("t") or 0)))
    return {"rows": rows, "out": out}


# ── 表示 ──
_e = lambda s: html.escape(str(s), quote=True)  # noqa: E731


def _past_txt(r):
    if r.get("ci"):
        c = r["ci"]
        return f"1年あたり <strong>{c['cagr']:+.1f}％</strong><br><small>{c['months']}か月・いちばん深い落ち込み {c['dd']:.0f}％</small>"
    p = r["past"]
    win = f"・勝率 {p['win'] * 100:.0f}％" if p.get("win") is not None else ""
    u = r["unit"]
    return f"1回 <strong>{p['mean']:+.2f}{u}</strong><br><small>{p['n']:,}回{win}</small>"


def _real_txt(r):
    if r.get("ci"):
        c = r["ci"]["real"]
        return f"◯ {c['total_pct']:+.0f}％<br><small>{_e(c['period'])}</small>"
    if not r.get("real"):
        return '<span style="opacity:.65">まだ</span>'
    x = r["real"]
    return f"◯ 1回 {x['mean']:+.0f}円<br><small>{x['n']}回・勝率 {x['win'] * 100:.0f}％・t値 {x['t']:.1f}</small>"


_FWD = {"pass": "✅", "run": "👀", "pause": "⏸", "none": "—"}


def _tr(i, r):
    t = (r["past"] or {}).get("t")
    demo = '<br><span style="display:inline-block;background:rgba(128,138,150,.20);border-radius:6px;padding:1px 7px;font-size:.76rem">🎮 練習用の口座（デモ）で記録中・実際のお金は使っていない</span>' if r["demo"] else ""
    note = f'<br><span style="font-size:.78rem;opacity:.75">{_e(r["note"])}</span>' if r["note"] else ""
    return (f'<tr><td style="text-align:center">{i}</td>'
            f'<td style="min-width:230px"><strong>{_e(r["name"])}</strong><br><span style="font-size:.78rem;opacity:.65">{_e(r["market"])}・{_e(r["id"])}</span>{note}{demo}</td>'
            f'<td>{"◯" if r["g1"] else "△"} {_past_txt(r)}</td><td style="text-align:center">{"—" if t is None else f"{t:.1f}"}</td>'
            f'<td style="text-align:center">{"◯" if r["g2"] else "まだ"}</td><td>{_real_txt(r)}</td>'
            f'<td>{_FWD[r["fwd"][0]]} {_e(r["fwd"][1])}</td></tr>')


def counts(root=ROOT):
    """検証済みリストへ移したものの数（決まりの数・シグナルの条件・毎日の新しい方法・昔の検証）"""
    cwd = os.getcwd()
    try:
        os.chdir(root)
        stop = V.collect()[0]
        return len(stop) + len(V.collect_tracker()) + len(V.collect_methods()) + len(V.OLD_RESULTS)
    finally:
        os.chdir(cwd)


def build_section(root=ROOT):
    """番付のタブに入れる節（HTML）。組み立てに失敗しても成績ページを止めない"""
    try:
        m, dead = model(root), counts(root)
    except Exception as e:  # noqa: BLE001 — 成績ページは4時間ごとの本番出力
        print(f"  ⚠️ 自動化の候補くらべを作れませんでした: {e}")
        return ""
    rows = m["rows"]
    if not rows:
        return ""
    head = ("<tr><th></th><th>調べた形<br><small>こう売買したと仮定した計算</small></th><th>① 過去のデータ<br><small>費用を引いた平均</small></th><th>ばらつきに比べた大きさ<br><small>t値</small></th><th>② 数え直し</th>"
            "<th>③ 実際の値段でのテスト<br><small>2025年から・売買の成績ではない</small></th><th>④ 前向き</th></tr>")
    body, i = "", 0
    for rank, icon, desc in (("幕内", "🏆", "登録後のデータでも平均がプラスだったもの。これからの成績を約束するものではありません"), ("十両", "🌟", "①〜③の関門を2つ以上通ったもの。前向きは、途中・中止・未開始のものがあります"),
                             ("幕下", "🌱", "過去の平均はプラスでも、まだ偶然と区別がつかないもの")):
        rs = [r for r in rows if r["rank"] == rank]
        body += f'<h4 style="margin:20px 0 4px">{icon} {rank}（{len(rs)}本）</h4><p style="font-size:.84rem;opacity:.75;margin:0 0 8px">{desc}</p>'
        if not rs:
            body += '<p style="font-size:.88rem;margin:0 0 8px">まだありません。</p>'
            continue
        trs = ""
        for r in rs:
            i += 1
            trs += _tr(i, r)
        body += f'<div class="scroll-x"><table>{head}{trs}</table></div>'
    outs = "".join(f'<li>{_e(r["name"])} … {_e(r["why"])}</li>' for r in m["out"])
    outs = (f'<p style="font-size:.86rem;margin:16px 0 4px"><strong>番付から外れたもの</strong>（過去の平均はプラスだったのに、関門で落ちたもの）</p>'
            f'<ul style="font-size:.84rem;margin:0 0 8px;padding-left:1.3em">{outs}</ul>') if outs else ""
    guards = "".join(f"<tr><td><strong>{_e(a)}</strong></td><td>{_e(b)}</td><td>{_e(c)}</td></tr>" for a, b, c in GUARDS)
    return f"""
  <h3 id="auto-candidates" style="margin-top:8px">🤖 自動化の候補くらべ（運営者の研究用・{len(rows)}本）</h3>
  <div style="background:rgba(84,174,255,.14);border:1px solid #54aeff66;border-radius:8px;padding:14px 16px;font-size:.9rem;margin-bottom:12px">
    これまでに検証したものの中から、<strong>過去のデータで費用を引いた平均がプラスだったものだけ</strong>を並べています。
    プラスと言えなかったもの・途中で止めたもの（{dead:,}本）は、検証済みリストに移しました。運営者が自分の研究のために付けている記録です。<strong>上にあるものほど、すすめるという意味ではありません</strong>。
    <ul style="margin:8px 0 0;padding-left:1.3em">
      <li><strong>① 過去のデータ</strong>：◯＝先に決めた線を越えた／△＝平均はプラスだが、まだはっきりしない</li>
      <li><strong>② 数え直し</strong>：別の書き方で数え直して、全部の取引が一致した</li>
      <li><strong>③ 実際の値段でのテスト</strong>：本物の値動きと売り買いの差を使った計算でもプラスだった（実際に売買した成績ではありません）</li>
      <li><strong>④ 前向き</strong>：登録した日より後のデータだけで確かめる。ここが本番の試験です</li>
    </ul>
    <span style="opacity:.75">「t値」は、平均がばらつきに比べてどれだけ大きいかの数字。2を超えると偶然では出にくくなりますが、
    たくさん試した中から選んだものは、2を超えても偶然のことがよくあります。位は決まりに沿って毎回自動で決まります。</span>
    <p style="margin:10px 0 0;font-size:.84rem" data-disclaimer="kinsho-v1">⚠️ 当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。過去のデータの計算で、売買をすすめるものではありません。負けの大きさは、この表だけではわかりません。空売り・先物・CFD は、預けたお金より大きく負けることがあります。買って持つ形は、上げ相場の時期だと良く見えやすくなります。</p>
  </div>
  {body}
  {outs}
  <h4 style="margin:22px 0 4px">🛡 過去に弱かった場面（{len(GUARDS)}つ）</h4>
  <p style="font-size:.84rem;opacity:.75;margin:0 0 8px">もうけを狙う形ではなく、その場面のあとの値動きが、ほかより弱かったという過去の記録です。</p>
  <div class="scroll-x"><table><tr><th>場面</th><th>過去にどうなったか</th><th>くわしい数字</th></tr>{guards}</table></div>
  <p style="font-size:.82rem;color:#c2640c;margin:10px 0 26px">⚠️ 過去の数字は、たくさん試した中から良いものを選んだあとの数字なので、これからの成績より良く見えています。
  同じ日経225の似た取引が多く、全部を足してももうけが足し算になるわけではありません。売買のおすすめではなく、研究の記録です。</p>
"""


def render_text(m):
    L = []
    for i, r in enumerate(m["rows"], 1):
        p = r["past"]
        s = (f"1年 {r['ci']['cagr']:+.2f}％・落ち込み {r['ci']['dd']}％" if r.get("ci") else
             f"{p['n']}回・1回 {p['mean']:+.3f}{r['unit']}・確かさ {p['t']:.2f}" if p.get("t") is not None else f"{p['n']}回・1回 {p['mean']:+.3f}{r['unit']}")
        real = f"{r['real']['mean']:+.1f}円（{r['real']['n']}回・{r['real']['t']:.1f}）" if r.get("real") else "◯" if r["g3"] else "まだ"
        L.append(f"{i:2} {r['rank']} 関門{r['gates']} {r['id']:<12} {r['name'][:38]}｜{s}｜数え直し {'◯' if r['g2'] else 'まだ'}｜実際の値段 {real}｜{r['fwd'][1]}{'｜デモ' if r['demo'] else ''}")
    L += [f"-- 外れた {r['id']} {r['name'][:38]}：{r['why']}" for r in m["out"]]
    return "\n".join(L)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(render_text(model()))
