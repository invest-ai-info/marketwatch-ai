# -*- coding: utf-8 -*-
"""R12 月末の年金のリバランスの逆を取る：その月に株（S&P500）が債券（IEF）より勝っていたら、月末の4取引日前の引けで
S&P500 を売り、負けていたら買い、月の最後の取引日の引けで出る（2002-09〜2026-11・日足・1回だけ）。

2026-12-18 オーナー「案1と案2を登録」→「道具を作ってcheck」。論文 Harvey・Mazzoleni・Melone（NBER w33554・2025）を
要約に合わせて自分で決めた形（本文は未読）。決まりは PILLAR_PREREG.md「R12」と下の定数に固定
（この道具の指紋が登録の文に無ければ数えない）。

決まり：
- 取引日＝^GSPC の日足がある日。月の最後の取引日 T・その4つ前の取引日 E・前の月の最後の取引日 P。
- 信号＝（S&P500 の E÷P − 1）−（IEF の配当を足し戻した終値の E÷P − 1）。> 0 なら売り・< 0 なら買い・0 は入らない。
- E の終値で入り T の終値で出る。損益＝向き ×（T÷E − 1）× 100 − 0.02（％・往復の費用）。
- 判定：200か月以上・費用後の平均がプラスで片側 p < 0.05・3つの時期（2002-09〜2009／2010〜2017／2018〜2026-11）ともプラス・点検。
- 読むだけ：売り／買いの月・いつも買い・信号の大きさ・最後の日を除く／だけ・次の月の最初の日・四半期末・日経／DAX／FTSE・
  論文のあと・費用 0／0.05％・損の大きさ。

実行: python rebalance_lab.py check|run   （Actions の rebalance-lab.yml から）
⚠️ 出力（rebalance-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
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
CID = "R12"
CODE_FILES = ("rebalance_lab.py",)
OUT_JSON, OUT_MD = "rebalance-lab.json", "rebalance-lab.md"
EQ, BOND = "^GSPC", "IEF"
OTHERS = (("^N225", "日経平均"), ("^GDAXI", "DAX"), ("^FTSE", "FTSE100"))
FIRST_M, LAST_M = (2002, 9), (2026, 11)      # 数える月（T の月）
BACK = 4                                     # E＝T の4つ前の取引日
COST = 0.02                                  # ％・往復
MIN_N, MIN_SIDE = 200, 40
MAX_MISS = 0.02
ALPHA = 0.05
BOND_YEAR = (-25.0, 35.0)                    # IEF の年ごとの上げ（％）の見張り（2010〜2025）
PUB = dt.date(2025, 2, 1)                    # 論文のあと
BLOCKS = ((dt.date(2002, 1, 1), dt.date(2010, 1, 1), "2002-09〜2009"), (dt.date(2010, 1, 1), dt.date(2018, 1, 1), "2010〜2017"),
          (dt.date(2018, 1, 1), dt.date(2027, 1, 1), "2018〜2026-11"))
TITLE = ("その月（前の月末→月末の4取引日前）に S&P500 が米国債（IEF）より勝っていたら月末の4取引日前の引けで S&P500 を売り、"
         "負けていたら買い、月の最後の取引日の引けで出る（月末の年金のリバランスの逆・費用 往復0.02％・2002-09〜2026-11・1回だけ）")
JST = dt.timezone(dt.timedelta(hours=9))


# ════════════════════ データ ════════════════════

def fetch(code, adj=False, tries=3):
    """Yahoo の日足 → [(取引所の日付, 終値 か 配当を足し戻した終値)]。取れなければ None"""
    p1 = int(dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(code)}?period1={p1}"
           f"&period2={int(time.time())}&interval=1d&events=div%7Csplit")
    for k in range(tries):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
            d = d["chart"]["result"][0]
            off = int(d["meta"].get("gmtoffset") or 0)
            vals = d["indicators"]["adjclose"][0]["adjclose"] if adj else d["indicators"]["quote"][0]["close"]
            out = {}
            for t, v in zip(d["timestamp"], vals):
                if v and v > 0:
                    out[dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()] = float(v)
            return sorted(out.items())
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ {code} 取得失敗 {k + 1}/{tries}: {type(e).__name__}", file=sys.stderr)
            time.sleep(2 * (k + 1))
    return None


def month_ends(days):
    """→ {(年, 月): 月の最後の取引日の添字}"""
    out = {}
    for i, d in enumerate(days):
        out[(d.year, d.month)] = i
    return out


def in_range(ym, first=FIRST_M, last=LAST_M):
    return first <= ym <= last


def months(eq, bond, first=FIRST_M, last=LAST_M, back=BACK):
    """→ (月ごとの並び, 抜けた月の数)。各月＝P・E・T とその値・信号"""
    days = [d for d, _ in eq]
    px = dict(eq)
    bd = dict(bond)
    ends = month_ends(days)
    keys = sorted(ends)
    out, miss = [], 0
    for k, ym in enumerate(keys):
        if not in_range(ym, first, last) or k == 0:
            continue
        ti, pi = ends[ym], ends[keys[k - 1]]
        ei = ti - back
        if ei <= pi or ti + 1 > len(days):
            miss += 1
            continue
        P, E, T = days[pi], days[ei], days[ti]
        if P not in bd or E not in bd:
            miss += 1
            continue
        s = (px[E] / px[P] - 1) - (bd[E] / bd[P] - 1)
        nxt = days[ti + 1] if ti + 1 < len(days) else None
        out.append({"ym": f"{ym[0]}-{ym[1]:02d}", "P": P, "E": E, "T": T, "Tm1": days[ti - 1], "next": nxt,
                    "sig": float(s), "side": -1 if s > 0 else (1 if s < 0 else 0),
                    "pE": px[E], "pT": px[T], "pTm1": px[days[ti - 1]], "pNext": px[nxt] if nxt else None})
    return out, miss


def trades(ms, cost=COST, leg="ET", side_fn=None):
    """leg：ET＝E→T（主）・ETm1＝E→T の前の日・LAST＝T の前の日→T・NEXT＝T→次の取引日"""
    out = []
    for m in ms:
        side = side_fn(m) if side_fn else m["side"]
        if side == 0:
            continue
        a, b = {"ET": ("pE", "pT"), "ETm1": ("pE", "pTm1"), "LAST": ("pTm1", "pT"), "NEXT": ("pT", "pNext")}[leg]
        if m[a] is None or m[b] is None:
            continue
        g = side * (m[b] / m[a] - 1) * 100
        out.append({"ym": m["ym"], "T": m["T"], "E": m["E"], "side": side, "sig": m["sig"], "gross": float(g),
                    "net": float(g - cost), "pa": m[a], "pb": m[b]})
    return out


def bond_years(bond):
    """IEF の年ごとの上げ（％）2010〜2025"""
    by = {}
    for d, v in bond:
        by.setdefault(d.year, []).append(v)
    return {y: (by[y][-1] / by[y - 1][-1] - 1) * 100 for y in range(2010, 2026) if y in by and y - 1 in by}


def other_trades(idx, eq, bond, cost=COST):
    """読むだけ：同じ米国の信号で、ほかの指数を自分の取引日の E→T で売買する。信号は E の日より前の米国の最後の日まで"""
    udays = [d for d, _ in eq]
    px, bd = dict(eq), dict(bond)
    uends = month_ends(udays)
    days = [d for d, _ in idx]
    ip = dict(idx)
    ends = month_ends(days)
    out = []
    for ym, ti in sorted(ends.items()):
        if not in_range(ym) or ti - BACK < 0:
            continue
        E, T = days[ti - BACK], days[ti]
        pm = (ym[0] - (ym[1] == 1), 12 if ym[1] == 1 else ym[1] - 1)
        if pm not in uends:
            continue
        P = udays[uends[pm]]
        u = [d for d in udays if P < d < E]
        if not u or P not in bd or u[-1] not in bd:
            continue
        U = u[-1]
        s = (px[U] / px[P] - 1) - (bd[U] / bd[P] - 1)
        side = -1 if s > 0 else (1 if s < 0 else 0)
        if side:
            g = side * (ip[T] / ip[E] - 1) * 100
            out.append({"ym": f"{ym[0]}-{ym[1]:02d}", "side": side, "gross": g, "net": g - cost})
    return out


# ════════════════════ 判定 ════════════════════

def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else None, "t": None, "p": None, "win": None, "sd": None}
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": float(m), "t": float(t), "p": float(0.5 * math.erfc(t / math.sqrt(2))),
            "win": float((x > 0).mean()), "sd": float(sd)}


def block_of(d):
    return next(lab for lo, hi, lab in BLOCKS if lo <= d < hi)


def risk(tr):
    net = [t["net"] for t in tr]
    eq = np.cumsum(net) if net else np.zeros(1)
    streak = best = 0
    for v in net:
        streak = streak + 1 if v <= 0 else 0
        best = max(best, streak)
    worst = sorted(tr, key=lambda t: t["net"])[:5]
    return {"max_dd": float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max()), "lose_streak": best,
            "worst5": [{"ym": t["ym"], "side": t["side"], "net": round(t["net"], 3)} for t in worst]}


def summary(tr):
    s = stats([t["net"] for t in tr])
    s["blocks"] = {lab: stats([t["net"] for t in tr if block_of(t["T"]) == lab]) for _, _, lab in BLOCKS}
    return s


def verdict(s):
    if s["n"] < MIN_N:
        return "hold", f"― 月が足りない（{s['n']}＜{MIN_N}）"
    m = f"費用後 {s['mean']:+.3f}％／回・t {s['t']:.2f}・片側 p {s['p']:.4f}"
    if s["mean"] <= 0:
        return "stop", f"✕ 費用後マイナス（{m}）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（{m}≧{ALPHA}）"
    bad = [lab for lab, b in s["blocks"].items() if b["mean"] is None or b["mean"] <= 0]
    if bad:
        return "stop", f"✕ 時期でそろわない（{m}・マイナスの時期 {'・'.join(bad)}）"
    return "go", f"✅ 残っている（論文の測り直し・{m}・3つの時期ともプラス）"


def audit_rows(tr):
    iso = lambda d: f"{d.isoformat()}T21:00:00+00:00"  # noqa: E731   米国の引け（16:00 ET）のあと
    return [{"study": CID, "market": "index", "symbol": "SPX", "side": t["side"], "signal_time": iso(t["E"]),
             "entry_time": iso(t["E"]), "exit_time": iso(t["T"]), "entry_price": round(t["pa"], 4), "exit_price": round(t["pb"], 4),
             "unit": "pct", "gross": round(t["gross"], 6), "cost": COST, "net": round(t["net"], 6), "exit_reason": "TIME",
             "period": block_of(t["T"])} for t in tr]


def read_tables(ms, eq, bond, others):
    main = trades(ms)
    r = {}
    r["売りの月（株が勝った）"] = stats([t["net"] for t in main if t["side"] < 0])
    r["買いの月（債券が勝った）"] = stats([t["net"] for t in main if t["side"] > 0])
    r["いつも買い（同じ E→T）"] = stats([t["net"] for t in trades(ms, side_fn=lambda m: 1)])
    sig = np.array([abs(m["sig"]) for m in ms if m["side"]])
    if len(sig) >= 3:
        q1, q2 = np.quantile(sig, [1 / 3, 2 / 3])
        for lab, lo, hi in (("信号の大きさ 下の3分の1", -1, q1), ("信号の大きさ 中の3分の1", q1, q2), ("信号の大きさ 上の3分の1", q2, 1e9)):
            r[lab] = stats([t["net"] for t in main if lo < abs(t["sig"]) <= hi])
    r["最後の日を除く（E→T の前の日）"] = stats([t["net"] for t in trades(ms, leg="ETm1")])
    r["最後の日だけ（T の前の日→T）"] = stats([t["net"] for t in trades(ms, leg="LAST")])
    r["次の月の最初の日（T→次の日・同じ向き）"] = stats([t["net"] for t in trades(ms, leg="NEXT")])
    r["四半期末（3・6・9・12月）"] = stats([t["net"] for t in main if t["T"].month % 3 == 0])
    r["それ以外の月"] = stats([t["net"] for t in main if t["T"].month % 3 != 0])
    r["論文のあと（2025-02〜）"] = stats([t["net"] for t in main if t["T"] >= PUB])
    r["費用 0"] = stats([t["net"] for t in trades(ms, cost=0.0)])
    r["費用 0.05％"] = stats([t["net"] for t in trades(ms, cost=0.05)])
    for code, name in OTHERS:
        if others.get(code):
            r[f"{name}（同じ米国の信号・自分の E→T）"] = stats([t["net"] for t in other_trades(others[code], eq, bond)])
    return r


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


def ctx_sha(ms):
    return hashlib.sha256(json.dumps([[m["ym"], m["E"].isoformat(), m["T"].isoformat(), m["side"]] for m in ms]).encode()).hexdigest()[:12]


def evaluate(mode, eq, bond, others=None, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(JST)
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    ms, miss = months(eq, bond)
    ctx = ctx_sha(ms)
    by = bond_years(bond)
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回（1か月）あたりの損益率（％・E の終値に対して）",
            "source": "Yahoo の日足（^GSPC の終値・IEF の配当を足し戻した終値）", "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"),
            "code_sha256": code_sha(), "prereg_sha256": pre_sha, "ctx_sha": ctx, "data": f"{FIRST_M}〜{LAST_M}", "titles": {"Q1": TITLE}}
    total = len(ms) + miss
    counts = {"months": len(ms), "missing_months": miss, "missing_share": round(miss / max(total, 1), 4),
              "first": ms[0]["ym"] if ms else None, "last": ms[-1]["ym"] if ms else None,
              "sell": sum(1 for m in ms if m["side"] < 0), "buy": sum(1 for m in ms if m["side"] > 0),
              "zero": sum(1 for m in ms if m["side"] == 0),
              "blocks": {lab: sum(1 for m in ms if m["side"] and block_of(m["T"]) == lab) for _, _, lab in BLOCKS},
              "bond_years": {str(y): round(v, 1) for y, v in by.items()},
              "others_days": {code: len(v or []) for code, v in (others or {}).items()}}
    if mode == "check":
        stops = []
        n = counts["sell"] + counts["buy"]
        if n < MIN_N:
            stops.append(f"(a) 数えられる月 {n}＜{MIN_N}")
        if counts["missing_share"] > MAX_MISS:
            stops.append(f"(b) 値の無い月 {miss}＝{counts['missing_share']:.1%}＞{MAX_MISS:.0%}")
        if len(by) < 16 or any(not (BOND_YEAR[0] <= v <= BOND_YEAR[1]) for v in by.values()):
            stops.append(f"(c) IEF の年ごとの上げが見張りの外か足りない {counts['bond_years']}")
        if min(counts["sell"], counts["buy"]) < MIN_SIDE:
            stops.append(f"(d) 売りの月 {counts['sell']}・買いの月 {counts['buy']}（どちらかが {MIN_SIDE} 未満）")
        base.update(stage="check_stopped" if stops else "checked", stops=stops, counts=counts)
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != ctx:
        raise SystemExit("🚨 月と向きの並びが check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    tr = trades(ms)
    import result_audit as RA
    try:
        aud = RA.gate(audit_rows(tr), RA.Context(kind="trade", one_at_a_time=True, missing_ratio=counts["missing_share"]),
                      CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        base.update(stage="audit_stopped", note=str(ex))
        write(base, out_json, out_md)
        return base
    s = summary(tr)
    status, reason = verdict(s)
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result={"Q1": s, "risk": risk(tr), "read": read_tables(ms, eq, bond, others or {})},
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


HEAD = "| | 回 | 費用後（％／回） | t | 片側 p | 勝ち |\n|---|---|---|---|---|---|"


def _row(lab, s):
    return f"| {lab} | {s['n']} | {_f(s['mean'], '{:+.3f}')} | {_f(s['t'], '{:.2f}')} | {_f(s['p'], '{:.4f}')} | {_f(s['win'], '{:.0%}')} |"


def render_md(d):
    out = [f"# R12 月末の年金のリバランスの逆を取る（{d.get('stage')}）", "", f"- {d['titles']['Q1']}",
           f"- 値段：{d['source']}", f"- 作った時刻：{d['generated_jst']}・道具の指紋 `{d['code_sha256'][:12]}`",
           "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    c = d.get("counts") or {}
    if d.get("stage") in ("checked", "check_stopped"):
        out += ["## check（件数だけ・損益は出さない）", "",
                f"- 月 {c.get('months')}（{c.get('first')}〜{c.get('last')}）・値の無い月 {c.get('missing_months')}（{c.get('missing_share')}）",
                f"- **売りの月 {c.get('sell')}・買いの月 {c.get('buy')}**・信号がちょうど 0 {c.get('zero')}・3つの時期 {c.get('blocks')}",
                f"- IEF の年ごとの上げ（％・見張り）{c.get('bond_years')}",
                f"- ほかの指数の日数（読むだけ）{c.get('others_days')}",
                f"- 月と向きの並びの指紋 `{d.get('ctx_sha')}`"]
        if d.get("stops"):
            out += ["", "## 🚨 check で止まった（run は数えない）", ""] + [f"- {s}" for s in d["stops"]]
        return "\n".join(out) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(out + [f"## 🚨 点検で止まった：{d.get('note')}"]) + "\n"
    s, rk = d["result"]["Q1"], d["result"]["risk"]
    out += ["## 判定（1回だけ）", "", f"- **{d['verdicts']['Q1']['reason']}**",
            f"- 1回のばらつき {_f(s.get('sd'), '{:.2f}')}％・いちばん深い落ち込み {rk['max_dd']:.2f}％（足し算）・続けて負けた最長 {rk['lose_streak']}回",
            f"- いちばん悪い5回 {rk['worst5']}",
            f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", "", "## 主と3つの時期", "", HEAD, _row("全部", s)]
    out += [_row(lab, b) for lab, b in s["blocks"].items()]
    out += ["", "## 読むだけ（判定には使わない）", "", HEAD] + [_row(lab, x) for lab, x in d["result"]["read"].items()]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    eq, bond = fetch(EQ), fetch(BOND, adj=True)
    if not eq or not bond:
        raise SystemExit("🚨 値段が取れない（数えない・同じ mode で回し直す）")
    others = {code: fetch(code) for code, _ in OTHERS}
    d = evaluate(a.mode, eq, bond, others=others, waivers=w)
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
