# -*- coding: utf-8 -*-
"""R13 恐怖のピークを越えたら買う：VIX が3か月先の VIX（VIX3M）を上回っていた状態が元に戻った日の次の取引日の引けで
S&P500 を買い、10取引日持つ（2006-07〜2026-11・日足・1回だけ）。

2026-12-18 オーナー「案1と案2を登録」→「道具を作ってcheck」。決まりは PILLAR_PREREG.md「R13」と下の定数に固定
（この道具の指紋が登録の文に無ければ数えない）。

決まり：
- 日＝^VIX・^VIX3M・^GSPC の3つとも終値がある日。比＝VIX ÷ VIX3M。
- 合図の日 d＝比(d) < 1.0 かつ 比(d−1) ≥ 1.0。前に**使った**合図から20取引日以内の合図は使わない。
- d の次の取引日の終値で買い、そこから10取引日あとの終値で出る。費用 往復0.02％。
- 比べる相手＝同じ期間のすべての日に買って10日持ったときの費用後の平均（ふだん）。
- 判定：合図30回以上・（合図の損益 − ふだん）の平均がプラスで片側 p < 0.05・2つの時期（2006-07〜2015／2016〜2026-11）ともプラス・
  合図のあとの平均そのものもプラス・点検。
- 読むだけ：持つ 5・20日・比の線 0.95／1.05・間引きなし・日経・逆の並びの長さ・合図の一覧・VIX 30 割れ。

実行: python vix_turn_lab.py check|run   （Actions の vix-turn-lab.yml から）
⚠️ 出力（vix-turn-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
"""
import argparse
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
CID = "R13"
CODE_FILES = ("vix_turn_lab.py",)
OUT_JSON, OUT_MD = "vix-turn-lab.json", "vix-turn-lab.md"
VIX, VIX3M, EQ, NK = "^VIX", "^VIX3M", "^GSPC", "^N225"
FIRST, LAST = dt.date(2006, 7, 17), dt.date(2026, 11, 30)
THR, GAP, HOLD, DELAY = 1.0, 20, 10, 1
COST = 0.02
MIN_N = 30
MAX_MISS = 0.02
INV_SHARE = (0.01, 0.30)
ALPHA = 0.05
BLOCKS = ((dt.date(2006, 1, 1), dt.date(2016, 1, 1), "2006-07〜2015"), (dt.date(2016, 1, 1), dt.date(2027, 1, 1), "2016〜2026-11"))
TITLE = ("VIX ÷ VIX3M が 1 以上から 1 未満に戻った日（前に使った合図から20取引日以内は使わない）の次の取引日の引けで S&P500 を買い、"
         "10取引日持つ（恐怖のピークを越えたら買う・費用 往復0.02％・比べる相手＝すべての日の10日・2006-07〜2026-11・1回だけ）")
JST = dt.timezone(dt.timedelta(hours=9))


# ════════════════════ データ ════════════════════

def fetch(code, tries=3):
    """Yahoo の日足 → [(取引所の日付, 終値)]。取れなければ None"""
    p1 = int(dt.datetime(2004, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(code)}?period1={p1}"
           f"&period2={int(time.time())}&interval=1d")
    for k in range(tries):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
            d = d["chart"]["result"][0]
            off = int(d["meta"].get("gmtoffset") or 0)
            out = {}
            for t, v in zip(d["timestamp"], d["indicators"]["quote"][0]["close"]):
                if v and v > 0:
                    out[dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()] = float(v)
            return sorted(out.items())
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ {code} 取得失敗 {k + 1}/{tries}: {type(e).__name__}", file=sys.stderr)
            time.sleep(2 * (k + 1))
    return None


def align(vix, v3, eq, first=FIRST, last=LAST):
    """→ (日の並び, VIX, VIX3M, S&P500, 3つそろわない日の数)"""
    a, b, c = dict(vix), dict(v3), dict(eq)
    both = sorted(d for d in a if d in b and d in c and first <= d <= last)
    union = {d for d in set(a) | set(b) | set(c) if first <= d <= last}
    return both, np.array([a[d] for d in both]), np.array([b[d] for d in both]), np.array([c[d] for d in both]), len(union) - len(both)


def signals(ratio, thr=THR, gap=GAP, below=None):
    """→ (使う合図の添字, 間引いた数)。below＝合図の形を替える（読むだけ）"""
    hit = below if below is not None else [i for i in range(1, len(ratio)) if ratio[i] < thr <= ratio[i - 1]]
    out, skipped, last = [], 0, None
    for i in hit:
        if gap and last is not None and i - last <= gap:
            skipped += 1
            continue
        out.append(i)
        last = i
    return out, skipped


def base_mean(px, hold=HOLD, cost=COST):
    r = px[hold:] / px[:-hold] - 1
    return float(r.mean() * 100 - cost)


def trades(days, px, sig, hold=HOLD, delay=DELAY, cost=COST, base=None):
    base = base_mean(px, hold, cost) if base is None else base
    out = []
    for i in sig:
        e, x = i + delay, i + delay + hold
        if x >= len(days):
            continue
        g = (px[x] / px[e] - 1) * 100
        out.append({"sig": days[i], "in": days[e], "out": days[x], "gross": float(g), "net": float(g - cost),
                    "ex": float(g - cost - base), "pa": float(px[e]), "pb": float(px[x])})
    return out


def inv_len(ratio, i, thr=THR):
    k, n = i - 1, 0
    while k >= 0 and ratio[k] >= thr:
        n += 1
        k -= 1
    return n


def nikkei_trades(days, sig, nk, hold=HOLD, cost=COST):
    """読むだけ：合図の日 d より後の最初の東京の取引日の終値で買い、東京の10取引日持つ"""
    nd = [d for d, _ in nk if FIRST <= d <= LAST + dt.timedelta(days=30)]
    npx = np.array([v for d, v in nk if FIRST <= d <= LAST + dt.timedelta(days=30)])
    if len(npx) <= hold:
        return []
    base = base_mean(npx, hold, cost)
    out = []
    for i in sig:
        e = next((k for k, d in enumerate(nd) if d > days[i]), None)
        if e is None or e + hold >= len(nd) or nd[e + hold] > LAST:
            continue
        g = (npx[e + hold] / npx[e] - 1) * 100
        out.append({"net": float(g - cost), "ex": float(g - cost - base)})
    return out


# ════════════════════ 判定 ════════════════════

def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else None, "t": None, "p": None, "win": None}
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": float(m), "t": float(t), "p": float(0.5 * math.erfc(t / math.sqrt(2))), "win": float((x > 0).mean())}


def block_of(d):
    return next(lab for lo, hi, lab in BLOCKS if lo <= d < hi)


def summary(tr, base):
    s = stats([t["ex"] for t in tr])
    s["net"] = stats([t["net"] for t in tr])
    s["base"] = base
    s["blocks"] = {lab: stats([t["ex"] for t in tr if block_of(t["sig"]) == lab]) for _, _, lab in BLOCKS}
    return s


def verdict(s):
    if s["n"] < MIN_N:
        return "hold", f"― 合図が足りない（{s['n']}＜{MIN_N}）"
    m = f"ふだんとの差 {s['mean']:+.3f}％／回・t {s['t']:.2f}・片側 p {s['p']:.4f}・合図のあと {s['net']['mean']:+.3f}％"
    if s["mean"] <= 0:
        return "stop", f"✕ ふだんより良くない（{m}）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（{m}≧{ALPHA}）"
    bad = [lab for lab, b in s["blocks"].items() if b["mean"] is None or b["mean"] <= 0]
    if bad:
        return "stop", f"✕ 時期でそろわない（{m}・マイナスの時期 {'・'.join(bad)}）"
    if s["net"]["mean"] <= 0:
        return "stop", f"✕ 合図のあとの平均がマイナス（{m}）"
    return "go", f"✅ 恐怖の峠のあとは、ふだんより上げる（{m}・2つの時期ともプラス）"


def audit_rows(tr):
    return [{"study": CID, "market": "index", "symbol": "SPX", "side": 1, "signal_time": f"{t['sig'].isoformat()}T21:15:00+00:00",
             "entry_time": f"{t['in'].isoformat()}T21:00:00+00:00", "exit_time": f"{t['out'].isoformat()}T21:00:00+00:00",
             "entry_price": round(t["pa"], 4), "exit_price": round(t["pb"], 4), "unit": "pct", "gross": round(t["gross"], 6),
             "cost": COST, "net": round(t["net"], 6), "exit_reason": "TIME", "period": block_of(t["sig"])} for t in tr]


def read_tables(days, vx, ratio, px, nk):
    r = {}
    sig, _ = signals(ratio)
    for h in (5, 20):
        r[f"持つ {h}日"] = stats([t["ex"] for t in trades(days, px, sig, hold=h)])
    for thr in (0.95, 1.05):
        r[f"比の線 {thr}"] = stats([t["ex"] for t in trades(days, px, signals(ratio, thr=thr)[0])])
    r["間引きなし"] = stats([t["ex"] for t in trades(days, px, signals(ratio, gap=0)[0])])
    if nk:
        r["日経（次の東京の引けで買い・10日）"] = stats([t["ex"] for t in nikkei_trades(days, sig, nk)])
    tr = trades(days, px, sig)
    by_i = dict(zip([t["sig"] for t in tr], tr))
    for lab, lo, hi in (("逆の並び 1〜2日", 1, 2), ("逆の並び 3〜9日", 3, 9), ("逆の並び 10日以上", 10, 10 ** 6)):
        r[lab] = stats([by_i[days[i]]["ex"] for i in sig if days[i] in by_i and lo <= inv_len(ratio, i) <= hi])
    vix_hit = [i for i in range(1, len(vx)) if vx[i] < 30 <= vx[i - 1]]
    r["VIX が 30 を上から下に越えた日"] = stats([t["ex"] for t in trades(days, px, signals(ratio, below=vix_hit)[0])])
    events = [{"d": t["sig"].isoformat(), "vix_before": round(float(vx[max(0, days.index(t["sig"]) - 20):days.index(t["sig"]) + 1].max()), 1),
               "inv_days": inv_len(ratio, days.index(t["sig"])), "net": round(t["net"], 2)} for t in tr]
    worst = sorted(events, key=lambda e: e["net"])[:5]
    return r, events, worst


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
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def load_out(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ctx_sha(days, sig):
    return hashlib.sha256(json.dumps([days[i].isoformat() for i in sig]).encode()).hexdigest()[:12]


def evaluate(mode, vix, v3, eq, nk=None, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(JST)
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    days, vx, v3x, px, miss = align(vix, v3, eq)
    ratio = vx / v3x
    sig, skipped = signals(ratio)
    usable = [i for i in sig if i + DELAY + HOLD < len(days)]
    ctx = ctx_sha(days, usable)
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回あたりの損益率（％・入った日の終値に対して・主はふだんの10日との差）",
            "source": "Yahoo の日足（^VIX・^VIX3M・^GSPC の終値）", "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"),
            "code_sha256": code_sha(), "prereg_sha256": pre_sha, "ctx_sha": ctx, "data": f"{FIRST}〜{LAST}", "titles": {"Q1": TITLE}}
    n_union = len(days) + miss
    counts = {"days": len(days), "first_day": days[0].isoformat() if days else None, "last_day": days[-1].isoformat() if days else None,
              "missing_days": miss, "missing_share": round(miss / max(n_union, 1), 4),
              "signals": len(usable), "skipped_by_gap": skipped,
              "blocks": {lab: sum(1 for i in usable if block_of(days[i]) == lab) for _, _, lab in BLOCKS},
              "inverted_share": round(float((ratio >= THR).mean()), 4) if len(ratio) else None,
              "median_vix": round(float(np.median(vx)), 2) if len(vx) else None,
              "median_vix3m": round(float(np.median(v3x)), 2) if len(v3x) else None,
              "per_year": {str(y): sum(1 for i in usable if days[i].year == y) for y in range(FIRST.year, LAST.year + 1)},
              "nikkei_days": len(nk or [])}
    if mode == "check":
        stops = []
        if len(usable) < MIN_N:
            stops.append(f"(a) 合図 {len(usable)}＜{MIN_N}")
        if counts["missing_share"] > MAX_MISS:
            stops.append(f"(b) 3つの値がそろわない日 {miss}＝{counts['missing_share']:.1%}＞{MAX_MISS:.0%}")
        if counts["median_vix3m"] is None or counts["median_vix3m"] < counts["median_vix"]:
            stops.append(f"(c) VIX3M の中央値 {counts['median_vix3m']} が VIX の中央値 {counts['median_vix']} より小さい")
        sh = counts["inverted_share"]
        if sh is None or not (INV_SHARE[0] <= sh <= INV_SHARE[1]):
            stops.append(f"(d) 比 ≥ 1 の日の割合 {sh} が {INV_SHARE} の外")
        base.update(stage="check_stopped" if stops else "checked", stops=stops, counts=counts)
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != ctx:
        raise SystemExit("🚨 合図の並びが check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    bm = base_mean(px)
    tr = trades(days, px, usable, base=bm)
    import result_audit as RA
    try:
        aud = RA.gate(audit_rows(tr), RA.Context(kind="trade", one_at_a_time=True, missing_ratio=counts["missing_share"]),
                      CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        base.update(stage="audit_stopped", note=str(ex))
        write(base, out_json, out_md)
        return base
    s = summary(tr, bm)
    status, reason = verdict(s)
    read, events, worst = read_tables(days, vx, ratio, px, nk)
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result={"Q1": s, "read": read, "events": events, "worst5": worst},
                verdicts={"Q1": {"status": status, "decided_on": now.date().isoformat(), "n": s["n"],
                                 "mean": None if s["mean"] is None else round(s["mean"] / 100, 7), "lo": None, "hi": None,
                                 "t": s["t"], "p": s["p"], "reason": reason}})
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


HEAD = "| | 回 | ふだんとの差（％／回） | t | 片側 p | 勝ち |\n|---|---|---|---|---|---|"


def _row(lab, s):
    return f"| {lab} | {s['n']} | {_f(s['mean'], '{:+.3f}')} | {_f(s['t'], '{:.2f}')} | {_f(s['p'], '{:.4f}')} | {_f(s['win'], '{:.0%}')} |"


def render_md(d):
    out = [f"# R13 恐怖のピークを越えたら買う（{d.get('stage')}）", "", f"- {d['titles']['Q1']}",
           f"- 値段：{d['source']}", f"- 作った時刻：{d['generated_jst']}・道具の指紋 `{d['code_sha256'][:12]}`",
           "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    c = d.get("counts") or {}
    if d.get("stage") in ("checked", "check_stopped"):
        out += ["## check（件数だけ・損益は出さない）", "",
                f"- 3つそろう日 {c.get('days')}（{c.get('first_day')}〜{c.get('last_day')}）・そろわない日 {c.get('missing_days')}（{c.get('missing_share')}）",
                f"- **数えられる合図 {c.get('signals')}**・20取引日以内で間引いた合図 {c.get('skipped_by_gap')}・2つの時期 {c.get('blocks')}",
                f"- 比 ≥ 1 の日の割合 {c.get('inverted_share')}・中央値 VIX {c.get('median_vix')}／VIX3M {c.get('median_vix3m')}",
                f"- 年ごとの合図 {c.get('per_year')}", f"- 日経の日数（読むだけ）{c.get('nikkei_days')}",
                f"- 合図の並びの指紋 `{d.get('ctx_sha')}`"]
        if d.get("stops"):
            out += ["", "## 🚨 check で止まった（run は数えない）", ""] + [f"- {s}" for s in d["stops"]]
        return "\n".join(out) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(out + [f"## 🚨 点検で止まった：{d.get('note')}"]) + "\n"
    s = d["result"]["Q1"]
    out += ["## 判定（1回だけ）", "", f"- **{d['verdicts']['Q1']['reason']}**",
            f"- ふだんの10日（すべての日・費用後）{s['base']:+.3f}％・合図のあとの費用後 {_f(s['net']['mean'], '{:+.3f}')}％（勝ち {_f(s['net']['win'], '{:.0%}')}）",
            f"- いちばん悪い5回 {d['result']['worst5']}",
            f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", "", "## 主と2つの時期", "", HEAD, _row("全部", s)]
    out += [_row(lab, b) for lab, b in s["blocks"].items()]
    out += ["", "## 読むだけ（判定には使わない）", "", HEAD] + [_row(lab, x) for lab, x in d["result"]["read"].items()]
    out += ["", "## 合図の一覧（読むだけ）", "", "| 合図の日 | その前20日の VIX の高さ | 逆の並びの日数 | 費用後（％） |", "|---|---|---|---|"]
    out += [f"| {e['d']} | {e['vix_before']} | {e['inv_days']} | {e['net']:+.2f} |" for e in d["result"]["events"]]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    vix, v3, eq = fetch(VIX), fetch(VIX3M), fetch(EQ)
    if not vix or not v3 or not eq:
        raise SystemExit("🚨 値段が取れない（数えない・同じ mode で回し直す）")
    d = evaluate(a.mode, vix, v3, eq, nk=fetch(NK), waivers=w)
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
