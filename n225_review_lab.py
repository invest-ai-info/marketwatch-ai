# -*- coding: utf-8 -*-
"""IR1 日経225 の定期入れ替え：発表の次の取引日の寄りで、採用される銘柄を買い（Q1）・除外される銘柄を売り（Q2）、
入れ替えが効く日の前の取引日の引けで手じまうと、TOPIX の ETF（1306）より上か（2015〜2026年の定期見直し16回・1回だけ）。

2026-12-15 オーナー「自動売買で効きそうな新しい手法を考えてください」→ 候補④ →「すべて進めてください」→ 手元で公式資料から一覧を作成。
決まりは PILLAR_PREREG.md「IR1」と下の定数に固定（この道具と一覧の指紋が登録の文に無ければ数えない）。

決まり：
- 一覧＝n225-reviews.json の reviews（定期見直し）だけ。臨時の入れ替え（extraordinary）は使わない。
- 入る日＝発表日の次の取引日（発表の時刻が公式の資料に無いので、発表の日の値段は使わない）。寄りで入る。
- 出る日＝その銘柄の入れ替えが効く日の前の取引日（指数に連動する資金が売買するとされる日）。引けで出る。
- 値段＝Yahoo の日足。寄りは「始値 × 調整後の終値 ÷ 終値」、引けは「調整後の終値」（持っている間の配当落ちと分割を直す）。
- 1銘柄の値＝Q1（買い）：銘柄の騰落 − 1306 の騰落 − 0.10％／Q2（売り）：1306 の騰落 − 銘柄の騰落 − 0.20％。
- 1回（1つの見直し）の値＝その回の銘柄の値の平均。日足の無い銘柄は外して数える。銘柄が1つも残らない回は数えない。
- 判定（Q1・Q2 それぞれ）：12回以上・回の平均がプラス・片側 t 検定（自由度＝回数−1）の p < 0.025・
  前半（2015〜2020年）と後半（2021年〜）がともにプラス。
- 読むだけ：費用 0・次の取引日の引けで入る・入れ替えが効く日の引けで出る・銘柄を1つずつ数えた平均。

実行: python n225_review_lab.py check|run   （Actions の n225-review-lab.yml から）
⚠️ 出力（n225-review-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
"""
import argparse
import bisect
import datetime as dt
import hashlib
import json
import math
import os
import sys
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "IR1"
LIST = "n225-reviews.json"
CODE_FILES = ("n225_review_lab.py", LIST)
OUT_JSON, OUT_MD = "n225-review-lab.json", "n225-review-lab.md"
BENCH = "1306"
N_REVIEWS = 16                  # 一覧の定期見直しの回数（違えば数えない）
COST = {"Q1": 0.10, "Q2": 0.20}  # ％・1銘柄（Q2 は貸株料を含めて多めに）
SIDE = {"Q1": ("adds", 1), "Q2": ("deletes", -1)}
MIN_REVIEWS = 12
ALPHA = 0.025
SPLIT = dt.date(2021, 1, 1)     # 前半＝発表が 2020年まで／後半＝2021年から（入れ替えの決まりが変わった年）
MAX_HOLD = 30                   # 取引日。これより長い・1日より短いのは一覧の誤りの見込み＝数えない
READ = {"費用 0": dict(cost=0.0), "次の取引日の引けで入る": dict(entry="close"), "入れ替えが効く日の引けで出る": dict(exit_shift=0)}
TITLES = {"Q1": "日経225 の定期入れ替えで採用される銘柄を、発表の次の取引日の寄りで買い、入れ替えが効く日の前の取引日の引けで売ると、"
                "TOPIX の ETF（1306）より上か（費用 0.10％・定期見直し16回・1回だけ）",
          "Q2": "日経225 の定期入れ替えで除外される銘柄を、発表の次の取引日の寄りで売り、入れ替えが効く日の前の取引日の引けで買い戻すと、"
                "TOPIX の ETF（1306）より上か（費用 0.20％・定期見直し16回・1回だけ）"}
JST = dt.timezone(dt.timedelta(hours=9))


# ════════════════════ データ ════════════════════

def fetch_bars(code, tries=3):
    """Yahoo の日足 → {日付: (直した寄り, 調整後の終値)}。取れなければ None"""
    p1 = int(dt.datetime(2015, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{code}.T?period1={p1}&period2={int(time.time())}"
           "&interval=1d&events=div%7Csplit")
    for k in range(tries):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
            d = d["chart"]["result"][0]
            q, adj = d["indicators"]["quote"][0], d["indicators"]["adjclose"][0]["adjclose"]
            out = {}
            for t, o, c, a in zip(d["timestamp"], q["open"], q["close"], adj):
                if o and c and a and o > 0 and c > 0 and a > 0:
                    out[dt.datetime.fromtimestamp(t, JST).date()] = (float(o) * float(a) / float(c), float(a))
            return out or None
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ 取得失敗 {k + 1}/{tries}: {type(e).__name__}", file=sys.stderr)
            time.sleep(2 * (k + 1))
    return None


def load_list(path=None):
    with open(path or os.path.join(HERE, LIST), encoding="utf-8") as f:
        return json.load(f)["reviews"]


def events(reviews):
    """→ [{rid, announce, eff, q, code}]（定期見直しの銘柄ごと）"""
    out = []
    for i, r in enumerate(sorted(reviews, key=lambda r: r["announce"])):
        for q, (key, _) in SIDE.items():
            for s in r[key]:
                out.append({"rid": i, "announce": dt.date.fromisoformat(r["announce"]), "q": q, "code": str(s["code"]),
                            "eff": dt.date.fromisoformat(s.get("effective") or r["effective"])})
    return out


def trade_days(ev, cal):
    """cal＝1306 の取引日（昇順）。→ (入る日, 出る日〔効く日の前の取引日〕, 効く日以降の最初の取引日) か None"""
    i = bisect.bisect_right(cal, ev["announce"])
    j = bisect.bisect_left(cal, ev["eff"])
    if i >= len(cal) or j >= len(cal) or j - 1 < i or j - 1 - i > MAX_HOLD:
        return None
    return cal[i], cal[j - 1], cal[j]


def one_value(ev, bars, bench, cal, cost=None, entry="open", exit_shift=-1):
    """1銘柄の値（％）。数えられなければ None"""
    td = trade_days(ev, cal)
    b = bars.get(ev["code"])
    if td is None or not b:
        return None
    e, x = td[0], td[1] if exit_shift == -1 else td[2]
    if e not in b or x not in b or e not in bench or x not in bench:
        return None
    k = 0 if entry == "open" else 1
    rs, rb = b[x][1] / b[e][k] - 1, bench[x][1] / bench[e][k] - 1
    side = SIDE[ev["q"]][1]
    c = COST[ev["q"]] if cost is None else cost
    gross = side * (rs - rb) * 100
    return {"rid": ev["rid"], "q": ev["q"], "in": e, "out": x, "gross": gross, "net": gross - c, "announce": ev["announce"]}


def review_rows(evs, bars, bench, cal, q, **kw):
    """→ 回ごとの行 [{rid, announce, in, out, k, gross, net}]"""
    by = {}
    for ev in evs:
        if ev["q"] != q:
            continue
        v = one_value(ev, bars, bench, cal, **kw)
        if v:
            by.setdefault(ev["rid"], []).append(v)
    return [{"rid": rid, "announce": vs[0]["announce"], "in": min(v["in"] for v in vs), "out": max(v["out"] for v in vs), "k": len(vs),
             "gross": float(np.mean([v["gross"] for v in vs])), "net": float(np.mean([v["net"] for v in vs]))}
            for rid, vs in sorted(by.items())]


# ════════════════════ 判定 ════════════════════

def t_sf(t, df):
    """Student の t 分布の上側の確率（数値で積分）"""
    if df < 1:
        return None
    x = np.linspace(0.0, abs(t), 20001)
    c = math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
    y = c * (1 + x * x / df) ** (-(df + 1) / 2)
    area = float(((y[1:] + y[:-1]) / 2 * np.diff(x)).sum())
    return 0.5 - area if t >= 0 else 0.5 + area


def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else None, "t": None, "p": None, "win": None}
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": float(m), "t": float(t), "p": float(t_sf(t, n - 1)), "win": float((x > 0).mean())}


def summary(rows):
    s = stats([r["net"] for r in rows])
    s["gross"] = float(np.mean([r["gross"] for r in rows])) if rows else None
    s["halves"] = {"2015〜2020年": stats([r["net"] for r in rows if r["announce"] < SPLIT]),
                   "2021年〜": stats([r["net"] for r in rows if r["announce"] >= SPLIT])}
    s["worst"] = float(min(r["net"] for r in rows)) if rows else None
    s["stocks"] = int(sum(r["k"] for r in rows))
    return s


def verdict(s):
    if s["n"] < MIN_REVIEWS:
        return "hold", f"― 回数が足りない（{s['n']}回＜{MIN_REVIEWS}）"
    m = f"費用後 {s['mean']:+.2f}％／回・{s['n']}回・t {s['t']:.2f}・片側 p {s['p']:.3f}"
    if s["mean"] <= 0:
        return "stop", f"✕ 費用後マイナス（{m}）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（{m}≧{ALPHA}）"
    bad = [lab for lab, b in s["halves"].items() if b["mean"] is None or b["mean"] <= 0]
    if bad:
        return "stop", f"✕ 時期でそろわない（{m}・マイナスの時期 {'・'.join(bad)}）"
    return "go", f"✅ 費用後もプラス（{m}・前半と後半ともプラス）"


def audit_rows(rows, q):
    return [{"study": f"{CID}-{q}", "market": "jp", "symbol": SIDE[q][0], "side": SIDE[q][1],
             "signal_time": f"{r['announce']}T17:00:00+09:00", "entry_time": f"{r['in']}T09:00:00+09:00",
             "exit_time": f"{r['out']}T15:00:00+09:00", "entry_price": 100.0, "exit_price": round(100.0 + SIDE[q][1] * r["gross"], 6),
             "unit": "pct", "gross": round(r["gross"], 6), "cost": COST[q], "net": round(r["net"], 6), "exit_reason": "TIME",
             "period": "2015〜2020年" if r["announce"] < SPLIT else "2021年〜"} for r in rows]


# ════════════════════ check・run ════════════════════

def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    if code_sha()[:12] not in text:
        raise SystemExit("🚨 登録の文に道具と一覧の指紋が無い＝登録のあとで変わったか、まだ登録していない（数えない）")


def load_out(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ctx_sha(rows_by_q):
    h = hashlib.sha256(json.dumps({q: [[r["rid"], str(r["in"]), str(r["out"]), r["k"]] for r in rows]
                                   for q, rows in sorted(rows_by_q.items())}).encode())
    return h.hexdigest()[:12]


def evaluate(mode, reviews, bars, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(JST)
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    bench = bars.get(BENCH) or {}
    cal = sorted(bench)
    evs = events(reviews)
    rows = {q: review_rows(evs, bars, bench, cal, q) for q in SIDE}
    ctx = ctx_sha(rows)
    counts = {"reviews": len(reviews)}
    for q in SIDE:
        mine = [e for e in evs if e["q"] == q]
        counts[q] = {"stocks_listed": len(mine), "stocks_counted": int(sum(r["k"] for r in rows[q])), "reviews_counted": len(rows[q]),
                     "no_bars": sum(1 for e in mine if not bars.get(e["code"])),
                     "first_half": sum(1 for r in rows[q] if r["announce"] < SPLIT), "second_half": sum(1 for r in rows[q] if r["announce"] >= SPLIT),
                     "hold_days": sorted({(bisect.bisect_left(cal, r["out"]) - bisect.bisect_left(cal, r["in"]) + 1) for r in rows[q]})}
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回（1つの定期見直し）あたりの損益率（％・その回の銘柄の平均・1306 との差）",
            "source": "Yahoo の日足（始値・調整後の終値）／一覧＝n225-reviews.json（日本経済新聞社の公式資料から手で書き写したもの）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha, "ctx_sha": ctx,
            "data": "2015-09〜2026-10", "titles": TITLES}
    if mode == "check":
        stops = []
        if len(reviews) != N_REVIEWS:
            stops.append(f"一覧の回数 {len(reviews)}≠{N_REVIEWS}")
        if not cal:
            stops.append("1306 の日足が無い")
        if not any(c[q]["reviews_counted"] >= MIN_REVIEWS for c in [counts] for q in SIDE):
            stops.append(f"Q1・Q2 のどちらも数えられる回が {MIN_REVIEWS} 未満")
        base.update(stage="check_stopped" if stops else "checked", stops=stops, counts=counts)
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != ctx:
        raise SystemExit("🚨 数える回の並びが check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    import result_audit as RA
    aud = {}
    try:
        for q in SIDE:
            if rows[q]:
                aud[q] = RA.gate(audit_rows(rows[q], q), RA.Context(kind="trade", one_at_a_time=False), f"{CID}-{q}", root=root, waivers=waivers)
    except RA.AuditError as ex:
        base.update(stage="audit_stopped", note=str(ex))
        write(base, out_json, out_md)
        return base
    result, verdicts = {"read": {}}, {}
    for q in SIDE:
        s = summary(rows[q])
        status, reason = verdict(s)
        result[q] = s
        verdicts[q] = {"status": status, "decided_on": now.date().isoformat(), "n": s["n"],
                       "mean": None if s["mean"] is None else round(s["mean"] / 100, 7), "lo": None, "hi": None, "t": s["t"], "p": s["p"],
                       "reason": reason}
        result["read"][q] = {lab: summary(review_rows(evs, bars, bench, cal, q, **kw)) for lab, kw in READ.items()}
        per = [v["net"] for v in (one_value(e, bars, bench, cal) for e in evs if e["q"] == q) if v]
        result["read"][q]["銘柄を1つずつ数えた平均"] = {"n": len(per), "mean": float(np.mean(per)) if per else None, "t": None, "p": None,
                                             "win": float(np.mean([x > 0 for x in per])) if per else None}
    base.update(stage="done", audit_fingerprint={q: a["fingerprint"][:12] for q, a in aud.items()},
                audit_flags={q: [f["check"] for f in a["findings"]] for q, a in aud.items()}, result=result, verdicts=verdicts)
    write(base, out_json, out_md)
    return base


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _f(x, fmt):
    return "—" if x is None else fmt.format(x)


HEAD = "| | 数 | 費用後（％） | t | 片側 p | プラスの割合 |\n|---|---|---|---|---|---|"


def _row(lab, s):
    return f"| {lab} | {s['n']} | {_f(s['mean'], '{:+.2f}')} | {_f(s['t'], '{:.2f}')} | {_f(s['p'], '{:.3f}')} | {_f(s['win'], '{:.0%}')} |"


def render_md(d):
    out = [f"# IR1 日経225 の定期入れ替え：発表の次の日から、入れ替えが効く日の前の日まで（{d.get('stage')}）", ""]
    out += [f"- {q}：{t}" for q, t in d["titles"].items()]
    out += [f"- 値段：{d['source']}", f"- 作った時刻：{d['generated_jst']}・道具と一覧の指紋 `{d['code_sha256'][:12]}`",
            "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    c = d.get("counts") or {}
    if d.get("stage") in ("checked", "check_stopped"):
        out += ["## check（件数だけ・損益は出さない）", "", f"- 一覧の定期見直し {c.get('reviews')}回"]
        for q in SIDE:
            x = c.get(q) or {}
            out.append(f"- {q}：一覧の銘柄 {x.get('stocks_listed')}・数えられる銘柄 {x.get('stocks_counted')}（日足の無い銘柄 {x.get('no_bars')}）・"
                       f"**数えられる回 {x.get('reviews_counted')}**（前半 {x.get('first_half')}・後半 {x.get('second_half')}）・持つ日数（取引日）{x.get('hold_days')}")
        out.append(f"- 数える回の並びの指紋 `{d.get('ctx_sha')}`")
        if d.get("stops"):
            out += ["", "## 🚨 check で止まった（run は数えない）", ""] + [f"- {s}" for s in d["stops"]]
        return "\n".join(out) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(out + [f"## 🚨 点検で止まった：{d.get('note')}"]) + "\n"
    out += ["## 判定（1回だけ）", ""]
    for q in SIDE:
        s = d["result"][q]
        out += [f"- **{q}：{d['verdicts'][q]['reason']}**",
                f"  - 費用前 {_f(s['gross'], '{:+.2f}')}％／回・いちばん悪い回 {_f(s['worst'], '{:+.2f}')}％・数えた銘柄 {s['stocks']}"]
    out += [f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", ""]
    for q in SIDE:
        s = d["result"][q]
        out += [f"## {q}：主と前半・後半（1回＝1つの定期見直し）", "", HEAD, _row("全部", s)] + [_row(lab, b) for lab, b in s["halves"].items()]
        out += ["", f"### {q} 読むだけ：決まりを1つだけ変える（判定には使わない）", "", HEAD]
        out += [_row(lab, x) for lab, x in d["result"]["read"][q].items()] + [""]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    reviews = load_list()
    codes = sorted({e["code"] for e in events(reviews)} | {BENCH})
    bars = {}
    for c in codes:
        b = fetch_bars(c)
        if b:
            bars[c] = b
        time.sleep(0.3)
    print("日足の取れなかった銘柄:", [c for c in codes if c not in bars])
    if BENCH not in bars:
        raise SystemExit("🚨 1306 の値段が取れない（数えない・同じ mode で回し直す）")
    d = evaluate(a.mode, reviews, bars, waivers=w)
    print(f"{CID} {d.get('stage')}")
    for q, v in (d.get("verdicts") or {}).items():
        print(q, v["reason"])
    if d.get("stops"):
        print("止まった：" + "／".join(d["stops"]))
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
