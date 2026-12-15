# -*- coding: utf-8 -*-
"""WR1 日本株の1週間の逆張り：同じ業種の中でその週にいちばん下げた株（下の10％）を次の週の最初の寄りで買い、
その次の週の最初の寄りで売ると、同じ組の全銘柄の平均より上か（Q1）。いちばん上げた株（上の10％）は次の週に弱いか（Q2）。
（売買代金10億円以上・2003〜2026年・1回だけ）

2026-12-15 オーナー「自動売買で効きそうな新しい手法を考えてください」→ 候補⑤「日本株の1週間の逆張り」→「すべて進めてください」。
決まりは PILLAR_PREREG.md「WR1」と下の定数に固定（この道具と部品 momentum_lab.py を合わせた指紋が登録の文に無ければ数えない）。

決まり：
- 週＝月曜から日曜。決める週 w の最後の取引日の引けで決める。組＝その日と前の週の最後の取引日に足があり、
  決める日までの20本の平均の売買代金が10億円以上で、業種が分かり、同じ業種が組の中に5銘柄以上ある銘柄（100銘柄未満の週は数えない）。
- 物差し＝その週の騰落（前の週の最後の引け → 今週の最後の引け）− 同じ業種の平均。
- 持つ1週間＝次の週の最初の取引日の寄り → その次の週の最初の取引日の寄り（無ければ持った週の最後の引け）。
- Q1 の週の値＝下の10％の平均 − 組の全銘柄の平均 − 往復 0.1％（毎週ぜんぶ入れ替えるとして）。
  Q2 の週の値＝組の全銘柄の平均 − 上の10％の平均（買わない目印＝費用は引かない）。
- 判定（問いごと）：週の値の平均がプラスで片側 p < 0.025・昔（〜2012年）と最近（2013年〜）の両方でプラス。200週以上。
- 読むだけ：2023年から・往復 0.3％・業種を引かない形・下の10％ − 上の10％。

⚠️ 置き場の日足はいま上場している銘柄だけ＝上場をやめた株が入っていない。下げた株を買う形は、消えた株の分だけ良く見える。
⚠️ 出力（weekly-reversal-lab.json / .md）は集計だけ・銘柄名とコードは出さない。GitHub 側で作る＝手元から送らない（SYNC禁忌）。

実行: python weekly_reversal_lab.py check|run   （Actions の weekly-reversal-lab.yml から・先に jp-bars-cache＝日足の全期間版）
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys

import numpy as np

import momentum_lab as M

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "WR1"
CODE_FILES = ("weekly_reversal_lab.py", "momentum_lab.py")
OUT_JSON, OUT_MD = "weekly-reversal-lab.json", "weekly-reversal-lab.md"
FIRST, LAST = dt.date(2003, 1, 6), dt.date(2026, 11, 27)      # 決める週の最後の取引日
TV_MIN = 10.0                 # 億円・決める日までの20本の平均
TV_BARS = 20
FRAC = 0.10
MIN_UNIVERSE, MIN_IND = 100, 5
COST, COST_HI = 0.001, 0.003
ALPHA = 0.025                 # 問いが2つ＝0.05÷2
MIN_WEEKS = 200
MAX_MISSING = 0.05
SPLIT = dt.date(2013, 1, 1)
ERAS = (("old", "昔（〜2012年）", FIRST, SPLIT), ("new", "最近（2013年〜）", SPLIT, dt.date(2027, 1, 1)))
READ_FROM = dt.date(2023, 1, 1)
QS = ("Q1", "Q2")
TITLES = {
    "Q1": "日本株の1週間の逆張り：同じ業種の中でその週にいちばん下げた株（下の10％・売買代金10億円以上）を次の週の最初の寄りで買い、"
          "その次の週の最初の寄りで売ると、同じ組の全銘柄の平均より上か（往復 0.1％・2003〜2026年・1回だけ）",
    "Q2": "同じ業種の中でその週にいちばん上げた株（上の10％・売買代金10億円以上）は、次の1週間に同じ組の全銘柄の平均より弱いか"
          "（買わない目印・2003〜2026年・1回だけ）",
}
JST = dt.timezone(dt.timedelta(hours=9))
MON0 = dt.date(1970, 1, 5).toordinal()      # 月曜


# ════════════════════ 週の表 ════════════════════

def week_id(days):
    return (np.asarray(days, np.int64) - MON0) // 7


def week_table(cal):
    """取引日（序数）→ (週の番号, 最初の取引日, 最後の取引日)"""
    wid = week_id(cal)
    W, start = np.unique(wid, return_index=True)
    end = np.r_[start[1:], len(cal)]
    return W, cal[start], cal[end - 1]


def stock_weeks(day, vals, W, first, last):
    """1銘柄 → 週ごとの値（長さ len(W)・無ければ NaN）と、値動き0でつないだ日の数"""
    day = np.asarray(day, np.int64)
    v = np.asarray(vals, float)
    o, h, l, c, vol = v[:, 0], v[:, 1], v[:, 2], v[:, 3], v[:, 4]
    Pi, Q, _, bad = M.clean_index(day, o, h, l, c)
    n = len(W)
    out = {k: np.full(n, np.nan) for k in ("p_last", "p_any", "q_first", "tv")}
    tvd = c * vol / 1e8
    cs = np.r_[0.0, np.cumsum(tvd)]
    wid = week_id(day)
    uw, st = np.unique(wid, return_index=True)
    en = np.r_[st[1:], len(day)]
    pos = np.searchsorted(W, uw)
    for w, a, b, j in zip(uw, st, en, pos):
        if j >= n or W[j] != w:
            continue
        k = b - 1
        out["p_any"][j] = Pi[k]
        if day[k] == last[j]:
            out["p_last"][j] = Pi[k]
            if k + 1 >= TV_BARS:
                out["tv"][j] = (cs[k + 1] - cs[k + 1 - TV_BARS]) / TV_BARS
        if day[a] == first[j]:
            out["q_first"][j] = Q[a]
    return out, bad


def panel(series, sectors, W, first, last):
    codes = sorted(series)
    T = {k: np.full((len(codes), len(W)), np.nan) for k in ("p_last", "p_any", "q_first", "tv")}
    bad = 0
    for i, code in enumerate(codes):
        o, b = stock_weeks(series[code][0], series[code][1], W, first, last)
        bad += b
        for k in T:
            T[k][i] = o[k]
    names = sorted({sectors.get(c) or "" for c in codes} - {""})
    T["sector"] = np.array([names.index(sectors[c]) if sectors.get(c) else -1 for c in codes])
    T.update(bad_days=bad, W=W, first=first, last=last, n_sectors=len(names))
    return T


# ════════════════════ 週ごとの記録 ════════════════════

def decision_weeks(T, first=FIRST, last=LAST):
    W, L = T["W"], T["last"]
    lo, hi = first.toordinal(), last.toordinal()
    return [j for j in range(1, len(W) - 2) if lo <= L[j] <= hi and W[j] - W[j - 1] == 1 and W[j + 2] - W[j] == 2]


def universe(T, j):
    """→ (組の印, その週の騰落, 持った1週間の損益)"""
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = T["p_last"][:, j] / T["p_last"][:, j - 1] - 1
        exitv = np.where(np.isfinite(T["q_first"][:, j + 2]), T["q_first"][:, j + 2], T["p_any"][:, j + 1])
        hold = exitv / T["q_first"][:, j + 1] - 1
    m = np.isfinite(ret) & np.isfinite(hold) & (T["tv"][:, j] >= TV_MIN) & (T["sector"] >= 0)
    sec = T["sector"]
    for s in np.unique(sec[m]):
        k = m & (sec == s)
        if k.sum() < MIN_IND:
            m = m & ~k
    return m, ret, hold


def residual(ret, sector, m):
    res = np.full(len(ret), np.nan)
    for s in np.unique(sector[m]):
        k = m & (sector == s)
        res[k] = ret[k] - ret[k].mean()
    return res


def records(T, first=FIRST, last=LAST):
    """→ 週ごとの記録（銘柄は数だけ・コードは残さない）"""
    out = []
    for j in decision_weeks(T, first, last):
        m, ret, hold = universe(T, j)
        idx = np.nonzero(m)[0]
        if len(idx) < MIN_UNIVERSE:
            continue
        k = int(round(FRAC * len(idx)))
        res = residual(ret, T["sector"], m)
        lo, hi = M.rank_top(res, idx, k, largest=False), M.rank_top(res, idx, k)
        raw_lo = M.rank_top(ret, idx, k, largest=False)
        out.append({"day": dt.date.fromordinal(int(T["last"][j])).isoformat(), "n_u": int(len(idx)), "k": k,
                    "in": dt.date.fromordinal(int(T["first"][j + 1])).isoformat(), "out": dt.date.fromordinal(int(T["first"][j + 2])).isoformat(),
                    "uni": float(hold[idx].mean()), "lo": float(hold[lo].mean()), "hi": float(hold[hi].mean()),
                    "raw_lo": float(hold[raw_lo].mean()), "worst_lo": float(hold[lo].min())})
    return out


# ════════════════════ 判定 ════════════════════

def value(rec, q, cost=COST):
    return rec["lo"] - rec["uni"] - cost if q == "Q1" else rec["uni"] - rec["hi"]


def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else None, "t": None, "p": None, "win": None}
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": float(m), "t": float(t), "p": float(0.5 * math.erfc(t / math.sqrt(2))), "win": float((x > 0).mean())}


def in_era(rec, lo, hi):
    return lo <= dt.date.fromisoformat(rec["day"]) < hi


def question(recs, q):
    s = stats([value(r, q) for r in recs])
    s["eras"] = {name: stats([value(r, q) for r in recs if in_era(r, lo, hi)]) for _, name, lo, hi in ERAS}
    return s


def verdict(q, s):
    if s["n"] < MIN_WEEKS:
        return "hold", f"― 週が足りない（{s['n']}週＜{MIN_WEEKS}）"
    m = f"{s['mean'] * 100:+.3f}％／週・t {s['t']:.2f}・片側 p {s['p']:.4f}"
    if s["mean"] <= 0:
        return "stop", f"✕ {'費用後マイナス' if q == 'Q1' else '弱くない'}（{m}）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（{m}≧{ALPHA}）"
    bad = [name for name, e in s["eras"].items() if e["mean"] is None or e["mean"] <= 0]
    if bad:
        return "stop", f"✕ 時代でそろわない（{m}・マイナス {'・'.join(bad)}）"
    return "go", f"✅ {'費用後も全銘柄の平均より上' if q == 'Q1' else '次の週に弱い'}（{m}・昔と最近の両方でプラス）"


def tables(recs):
    new = [r for r in recs if dt.date.fromisoformat(r["day"]) >= READ_FROM]
    t = {"2023年から・Q1": stats([value(r, "Q1") for r in new]), "2023年から・Q2": stats([value(r, "Q2") for r in new]),
         "Q1・往復 0.3％": stats([value(r, "Q1", COST_HI) for r in recs]),
         "Q1・業種を引かない形": stats([r["raw_lo"] - r["uni"] - COST for r in recs]),
         "下の10％ − 上の10％（費用なし）": stats([r["lo"] - r["hi"] for r in recs]),
         "組の全銘柄の平均（1週間・読むだけ）": stats([r["uni"] for r in recs])}
    x = np.array([value(r, "Q1") for r in recs])
    eq = np.cumsum(x)
    return {"rows": t, "q1_worst_week": float(x.min()) if len(x) else None,
            "q1_max_dd": float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max()) if len(x) else None,
            "worst_single_stock": float(min(r["worst_lo"] for r in recs)) if recs else None}


def audit_rows(recs):
    """点検に渡す形＝週ごとの Q1 の値（1週間1行）"""
    out = []
    for r in recs:
        d = dt.date.fromisoformat(r["day"])
        e, x = r["in"], r["out"]                    # 🔁 2026-12-15 実際の取引日（前は金曜と決めつけた日付で、点検 A9 が土日と見て止めた）
        g = (r["lo"] - r["uni"]) * 100
        out.append({"study": CID, "market": "jp", "symbol": "basket", "side": 1, "signal_time": f"{d}T15:30:00+09:00",
                    "entry_time": f"{e}T09:00:00+09:00", "exit_time": f"{x}T09:00:00+09:00", "entry_price": 100.0,
                    "exit_price": round(100.0 + g, 6), "unit": "pct", "gross": round(g, 6), "cost": COST * 100,
                    "net": round(g - COST * 100, 6), "exit_reason": "TIME",
                    "period": next(name for _, name, lo, hi in ERAS if lo <= d < hi)})
    return out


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


def ctx_sha(recs):
    return hashlib.sha256(json.dumps([[r["day"], r["n_u"]] for r in recs]).encode()).hexdigest()[:12]


def evaluate(mode, T, meta, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(JST)
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    recs = records(T)
    ctx = ctx_sha(recs)
    base = {"kind": "backtest", "unit": "frac", "unit_note": "1週間あたりの損益率（Q1＝下の10％ − 組の全銘柄の平均 − 往復0.1％／Q2＝組の全銘柄の平均 − 上の10％）",
            "source": "Yahoo の日足（研究ラボ共通の値段の置き場・いま上場している東証の銘柄）", "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"),
            "code_sha256": code_sha(), "prereg_sha256": pre_sha, "ctx_sha": ctx, "data": f"{FIRST}〜{LAST}", "titles": dict(TITLES),
            "price_store": meta.get("store")}
    nu = [r["n_u"] for r in recs]
    counts = {"n_codes": meta.get("n_codes"), "missing_daily": meta.get("missing"), "bad_days_zeroed": int(T["bad_days"]),
              "n_sectors": int(T["n_sectors"]), "weeks_possible": len(decision_weeks(T)), "weeks": len(recs),
              "first_week": recs[0]["day"] if recs else None, "last_week": recs[-1]["day"] if recs else None,
              "eras": {name: sum(1 for r in recs if in_era(r, lo, hi)) for _, name, lo, hi in ERAS},
              "universe_min_median_max": [min(nu), float(np.median(nu)), max(nu)] if nu else None,
              "picked_median": float(np.median([r["k"] for r in recs])) if recs else None}
    if mode == "check":
        stops = []
        if len(recs) < MIN_WEEKS:
            stops.append(f"数えられる週 {len(recs)}＜{MIN_WEEKS}")
        if min(counts["eras"].values()) < 100:
            stops.append(f"週が100未満の時代がある {counts['eras']}")
        if meta.get("n_codes") and (meta.get("missing") or 0) > MAX_MISSING * meta["n_codes"]:
            stops.append(f"日足を取れなかった銘柄が {MAX_MISSING:.0%} 超（{meta.get('missing')}／{meta.get('n_codes')}）")
        if not meta.get("full_daily"):
            stops.append("値段の置き場の日足が全期間版ではない（先に jp-bars-cache を回す）")
        if T["n_sectors"] < 20:
            stops.append(f"業種の数が {T['n_sectors']}＜20")
        base.update(stage="check_stopped" if stops else "checked", stops=stops, counts=counts)
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != ctx:
        raise SystemExit("🚨 週の並びか組の銘柄数が check のときと違う＝値段の置き場が変わった。check からやり直す")
    base["counts"] = prev.get("counts")
    import result_audit as RA
    try:
        aud = RA.gate(audit_rows(recs), RA.Context(kind="trade", one_at_a_time=False), CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        base.update(stage="audit_stopped", note=str(ex))
        write(base, out_json, out_md)
        return base
    res, ver = {}, {}
    for q in QS:
        s = question(recs, q)
        status, reason = verdict(q, s)
        res[q] = s
        ver[q] = {"status": status, "decided_on": now.date().isoformat(), "n": s["n"],
                  "mean": None if s["mean"] is None else round(s["mean"], 7), "lo": None, "hi": None, "t": s["t"], "p": s["p"], "reason": reason}
    res["tables"] = tables(recs)
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result=res, verdicts=ver)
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


HEAD = "| | 週 | 平均（％／週） | t | 片側 p | プラスの週 |\n|---|---|---|---|---|---|"


def _row(lab, s):
    return (f"| {lab} | {s['n']} | {_f(None if s['mean'] is None else s['mean'] * 100, '{:+.3f}')} | {_f(s['t'], '{:.2f}')} | "
            f"{_f(s['p'], '{:.4f}')} | {_f(s['win'], '{:.0%}')} |")


def render_md(d):
    out = [f"# WR1 日本株の1週間の逆張り（同じ業種の中で）（{d.get('stage')}）", ""]
    out += [f"- {q}：{t}" for q, t in d["titles"].items()]
    out += [f"- 値段：{d['source']}・置き場 {d.get('price_store')}", f"- 作った時刻：{d['generated_jst']}・道具の指紋 `{d['code_sha256'][:12]}`",
            "- ⚠️ いま上場している銘柄だけの値段です。上場をやめた株が入っていないので、下げた株を買う形は実際より良く見えます",
            "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    c = d.get("counts") or {}
    if d.get("stage") in ("checked", "check_stopped"):
        out += ["## check（件数だけ・損益は出さない）", "",
                f"- 銘柄 {c.get('n_codes')}・日足を取れなかった銘柄 {c.get('missing_daily')}・値動き0でつないだ日 {c.get('bad_days_zeroed')}・業種 {c.get('n_sectors')}",
                f"- **数えられる週 {c.get('weeks')}**（決められる週 {c.get('weeks_possible')}・{c.get('first_week')}〜{c.get('last_week')}）・時代 {c.get('eras')}",
                f"- 組の銘柄数（いちばん少ない週／まん中／いちばん多い週）{c.get('universe_min_median_max')}・選ぶ銘柄数のまん中 {c.get('picked_median')}",
                f"- 週の並びの指紋 `{d.get('ctx_sha')}`"]
        if d.get("stops"):
            out += ["", "## 🚨 check で止まった（run は数えない）", ""] + [f"- {s}" for s in d["stops"]]
        return "\n".join(out) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(out + [f"## 🚨 点検で止まった：{d.get('note')}"]) + "\n"
    r = d["result"]
    out += ["## 判定（1回だけ）", ""] + [f"- **{q}：{v['reason']}**" for q, v in d["verdicts"].items()]
    out += ["", f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", "", "## 主と時代", "", HEAD]
    for q in QS:
        out += [_row(q, r[q])] + [_row(f"{q}・{name}", e) for name, e in r[q]["eras"].items()]
    T = r["tables"]
    out += ["", "## 読むだけ（判定には使わない）", "", HEAD] + [_row(lab, s) for lab, s in T["rows"].items()]
    out += ["", f"- Q1 のいちばん悪い週 {_f(None if T['q1_worst_week'] is None else T['q1_worst_week'] * 100, '{:+.2f}')}％・"
            f"いちばん深い落ち込み {_f(None if T['q1_max_dd'] is None else T['q1_max_dd'] * 100, '{:.1f}')}％（足し算）・"
            f"選んだ株の1週間のいちばん悪い値 {_f(None if T['worst_single_stock'] is None else T['worst_single_stock'] * 100, '{:+.1f}')}％"]
    return "\n".join(out) + "\n"


def load_panel():
    import jp_bars
    stocks, _ = jp_bars.load_universe()
    codes = sorted(stocks)
    series, missing, cal = M.load(codes, jp_bars.fetcher())
    store = jp_bars.info()
    W, first, last = week_table(cal)
    T = panel(series, {c: (stocks[c] or {}).get("sector") or "" for c in series}, W, first, last)
    return T, {"n_codes": len(codes), "missing": missing, "store": store,
               "full_daily": bool(store and store.get("daily_range") == jp_bars.FULL_DAILY)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    T, meta = load_panel()
    d = evaluate(a.mode, T, meta, waivers=w)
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
