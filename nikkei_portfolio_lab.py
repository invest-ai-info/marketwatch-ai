# -*- coding: utf-8 -*-
"""NP1 日経225の検証中の4つの手法をまとめて、100万円から過去のデータで回す（読むだけ・判定しない・2021〜2026年・1分足）。

2026-12-11 登録・オーナー「日経先物のすべての取引の期待値がプラスになる手法をシステムトレードに組み込んでテスターを回して
100万円がいくらまで増えるか過去データで確認してもらえますか」。PILLAR_PREREG.md「NP1」。

手法（決まりはそれぞれの登録と同じ＝入口と出口は NR5・NR6 の関数をそのまま呼ぶ）:
  A＝NR6 PS3ua-E5：前の3日とも東京時間（9:00→14:59）が上げたら 9:00 に売り・損切り 0.5％だけ・14:59 で手じまう
  B＝NR5 CD10ua-E1／CI10ua-E1：前の晩のダウかナスダックが +1％より大きく上げたら 9:00 に売り・利確と損切り 0.25％（両方の日も1回）
  C＝R10F F1：昼休み（11:29 の足の終値→12:30 から最初に動いた足の始値）の動きが 0.20％以上なら、同じ向きに 14:59 まで持つ
  D＝R3 Q3：月の最後から6日目の 14:59 の終値で買い、翌月の2日目の 14:59 の終値で売る
口座: 100万円から。①ミニ1枚ずつ（1点＝100円）②複利・建てる額＝その日の朝の口座の額の1倍 ③同じく3倍（どちらもマイクロ＝1点10円の枚数に切り捨て）
費用: 主＝1回 6円（点）／厳しめ＝11円＋月末月初の持ち越しに年3％（暦日）
⚠️ 出力（nikkei-portfolio-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-portfolio-lab.yml から・手動）:
  python nikkei_portfolio_lab.py check --bars nkr-bars   回数だけ（損益は出さない）→ stage=checked
  python nikkei_portfolio_lab.py run --bars nkr-bars     1回だけ（同じ道具・同じ材料の並びの check のあと）
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys

import numpy as np

import nikkei_entry_search as E
import nikkei_entry_search2 as S2
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "nikkei-portfolio-lab.json", "nikkei-portfolio-lab.md"
CODE_FILES = ("nikkei_portfolio_lab.py", "nikkei_entry_search2.py") + E.CODE_FILES

CID = "NP1"
START_EQ = 1_000_000
SPLIT = E.SPLIT                                    # 2025-01-01（NR5・NR6 はこれより前で選んだ）
COST, COST_STRICT, CARRY = E.COST, 11.0, 0.03      # 主 6円／厳しめ 11円＋月末月初の持ち越しに年3％
MINI, MICRO = 100, 10                              # 1点あたりの円（ミニ・マイクロ）
LEVS = (1, 3)
A_RULE, A_EXIT = "PS3ua", "E5"
B_RULES, B_EXIT = (("D", "CD10ua"), ("N", "CI10ua")), "E1"
LUNCH_AM, LUNCH_PM, LUNCH_MIN = 149, 210, 0.002    # 11:29 の足・12:30 の足・F1 のしきい値
TOM_PRE, TOM_POST = 5, 2                           # R3 Q3（calendar_lab の pre・post と同じ）
SL_OF = {"A": 0.005, "B": 0.0025}                  # 損切りのある手法（点検の R 用）
EXIT_I = {e[0]: i for i, e in enumerate(E.EXITS)}
STRATS = ("A", "B", "C", "D")
STRAT_JA = {"A": "3日続けて上げた翌朝に売り（NR6）", "B": "NYが +1％超の翌朝に売り（NR5）",
            "C": "昼休みの窓と同じ向きに後場（R10F F1）", "D": "月末月初の買い（R3 Q3）", "C2": "昼休み・すべての日（R10F F2）"}
STORED = (("A", "nikkei-entry-search2.json", "PS3ua-E5"), ("D", "nikkei-entry-search.json", "CD10ua-E1"),
          ("N", "nikkei-entry-search.json", "CI10ua-E1"))
VARIANTS = (("mini1", "ミニ1枚ずつ（固定）", ("fixed", MINI, 1)),) + tuple(
    (f"c{k}", f"複利・口座の{k}倍", ("comp", MICRO, k)) for k in LEVS)
KIND_JA = ("利確", "損切り", "手じまい")


# ════════════════════ 取引を作る ════════════════════

def _t(s, di0, di1, j, x, side, e, p, kind, days=0):
    return {"s": s, "di0": int(di0), "di1": int(di1), "j": int(j), "x": int(x), "side": int(side), "e": float(e),
            "p": float(p), "kind": int(kind), "days": int(days)}


def ny_of(dates, ny_raw):
    ny_days = [{} for _ in dates]
    for key, _, _ in E.NY:
        for i, v in enumerate(E.last_moves(dates, ny_raw.get(key) or [])):
            ny_days[i][key] = v
    return ny_days


def day_trades(o, h, lo, c, v, di, x, ny):
    """1日の A・B・C・C2 の取引（入口と出口は NR5・NR6 の関数のまま）"""
    cache, out = {}, []

    def ex(j, s, en):
        if (j, s) not in cache:
            cache[(j, s)] = E.exit_all(o, h, lo, c, j, s)
        return cache[(j, s)][EXIT_I[en]]

    ea = S2.day_entries(o, h, lo, c, v, x)
    if A_RULE in ea:
        j, s = ea[A_RULE]
        xx, p, kind = ex(j, s, A_EXIT)
        out.append(_t("A", di, di, j, xx, s, o[j], p, kind))
    eb = E.day_entries(o, h, lo, c, v, None, ny)
    hit = [arm for arm, rule in B_RULES if rule in eb]
    if hit:
        j, s = eb[dict(B_RULES)[hit[0]]]
        xx, p, kind = ex(j, s, B_EXIT)
        t = _t("B", di, di, j, xx, s, o[j], p, kind)
        t["arms"] = "".join(hit)
        out.append(t)
    j = N.next_live(h, lo, v)[LUNCH_PM]
    if j <= E.LAST_ENTRY:
        g = float(o[j]) / float(c[LUNCH_AM]) - 1
        s = 1 if g > 0 else (-1 if g < 0 else 0)
        if s:
            xx, p, kind = ex(j, s, "E0")
            for name, ok in (("C", abs(g) >= LUNCH_MIN), ("C2", True)):
                if ok:
                    t = _t(name, di, di, j, xx, s, o[j], p, kind)
                    t["g"] = round(g, 6)
                    out.append(t)
    return out


def tom_trades(B, use, tse):
    """R3 Q3：月の最後から6日目の 14:59 で買い、翌月の2日目の 14:59 で売る（どちらかの日に値が無ければその月は数えない）"""
    have = {N.to_date(B["dates"][k]): di for di, k in enumerate(use)}
    months = {}
    for d in sorted(tse):
        months.setdefault((d.year, d.month), []).append(d)
    keys = sorted(months)
    out, skipped = [], []
    for a, b in zip(keys, keys[1:]):
        if (b[0] * 12 + b[1]) - (a[0] * 12 + a[1]) != 1:
            continue
        m0, m1 = months[a], months[b]
        if len(m0) < TOM_PRE + 1 or len(m1) < TOM_POST:
            continue
        d0, d1 = m0[-(TOM_PRE + 1)], m1[TOM_POST - 1]
        if d0 not in have or d1 not in have:
            skipped.append(d0.isoformat())
            continue
        di0, di1 = have[d0], have[d1]
        e, xp = float(B["c"][use[di0]][-1]), float(B["c"][use[di1]][-1])
        out.append(_t("D", di0, di1, N.N_MIN, N.N_MIN - 1, 1, e, xp - e, 2, (d1 - d0).days))
    return out, skipped


def make_trades(B, use, tse, ny_raw):
    """→ (日付の並び, 取引の一覧〔di0 の順〕, 月末月初で数えなかった月, 前の晩の値)"""
    dates = [N.to_date(B["dates"][k]) for k in use]
    _, xs = S2.contexts(B, use, tse, {})            # 前の3日の形だけ使う（ほかの市場の値は要らない）
    ny_days = ny_of(dates, ny_raw)
    out = []
    for di, k in enumerate(use):
        out += day_trades(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k], di, xs[di], ny_days[di])
    tom, skipped = tom_trades(B, use, tse)
    out = sorted(out + tom, key=lambda t: (t["di0"], STRATS.index(t["s"]) if t["s"] in STRATS else 9))
    return dates, out, skipped, ny_days


# ════════════════════ 口座を回す ════════════════════

def trade_cost(t, cost, carry):
    return cost + (t["e"] * carry * t["days"] / 365.0 if t["days"] else 0.0)


def run_book(trades, closes, sizing, cost=COST, carry=0.0, start=START_EQ):
    """trades（C2 は入れない）・closes[di]＝その日の 14:59 の終値 → (日ごとの口座の額, 枚数, 取引ごとの円, 同時に持った最大)
    sizing＝("fixed", 1点の円, 枚数)／("comp", 1点の円, 倍率)。枚数はその日の朝の口座の額（確定した損益だけ）で決める"""
    kind, mult, q = sizing
    nd = len(closes)
    by_open, by_close = {}, {}
    for i, t in enumerate(trades):
        by_open.setdefault(t["di0"], []).append(i)
        by_close.setdefault(t["di1"], []).append(i)
    lots, pnl = [0] * len(trades), [0.0] * len(trades)
    real, held = float(start), set()
    eq = np.zeros(nd)
    peak = {"lots": 0, "notional": 0.0, "positions": 0}
    for di in range(nd):
        morning = real
        today = by_open.get(di, [])
        for i in today:
            if morning <= 0:
                n = 0
            elif kind == "fixed":
                n = q
            else:
                n = int(math.floor(q * morning / (trades[i]["e"] * mult)))
            lots[i] = max(n, 0)
        live = [i for i in today + sorted(held) if lots[i]]
        peak["lots"] = max(peak["lots"], sum(lots[i] for i in live))
        peak["notional"] = max(peak["notional"], sum(lots[i] * mult * trades[i]["e"] for i in live))
        peak["positions"] = max(peak["positions"], len(live))
        for i in by_close.get(di, []):
            pnl[i] = lots[i] * mult * (trades[i]["p"] - trade_cost(trades[i], cost, carry))
            real += pnl[i]
            held.discard(i)
        for i in today:
            if trades[i]["di1"] > di:
                held.add(i)
        eq[di] = real + sum(lots[i] * mult * trades[i]["side"] * (closes[di] - trades[i]["e"]) for i in held)
    return eq, lots, pnl, peak


def drawdown(eq, dates, start=START_EQ):
    """→ 最大の落ち込み（円・山からの割合・山の日・谷の日）"""
    best, best_d, worst = float(start), None, {"yen": 0.0, "pct": 0.0, "peak": None, "trough": None}
    for v, d in zip(eq, dates):
        if v > best:
            best, best_d = float(v), d
        dd = best - float(v)
        if dd > worst["yen"]:
            worst = {"yen": dd, "pct": dd / best if best > 0 else 1.0,
                     "peak": best_d.isoformat() if best_d else "始め", "trough": d.isoformat()}
    return worst


def book_summary(trades, dates, closes, sizing, cost, carry):
    eq, lots, pnl, peak = run_book(trades, closes, sizing, cost, carry)
    years = (dates[-1] - dates[0]).days / 365.25
    final = float(eq[-1])
    by_year, prev = {}, float(START_EQ)
    for y in sorted({d.year for d in dates}):
        idx = [i for i, d in enumerate(dates) if d.year == y]
        end = float(eq[idx[-1]])
        by_year[str(y)] = {"end": round(end), "pnl": round(end - prev), "ret": (end / prev - 1) if prev > 0 else None}
        prev = end
    cut = [i for i, d in enumerate(dates) if d < SPLIT]
    mid = float(eq[cut[-1]]) if cut else float(START_EQ)
    per_strat = {s: round(sum(p for t, p in zip(trades, pnl) if t["s"] == s)) for s in STRATS}
    return {"final": round(final), "mult": final / START_EQ,
            "cagr": (final / START_EQ) ** (1 / years) - 1 if final > 0 and years > 0 else None,
            "dd": drawdown(eq, dates), "trades": int(sum(1 for n in lots if n)), "skipped_no_money": int(sum(1 for n in lots if not n)),
            "peak": {k: (round(v) if isinstance(v, float) else v) for k, v in peak.items()},
            "years": by_year, "per_strat": per_strat,
            "periods": {"2021〜2024": {"pnl": round(mid - START_EQ), "ret": mid / START_EQ - 1},
                        "2025〜2026": {"pnl": round(final - mid), "ret": (final / mid - 1) if mid > 0 else None}}}, eq


# ════════════════════ 手法ごと ════════════════════

def strat_stats(ts, cost=COST, carry=0.0):
    if not ts:
        return {"n": 0}
    net = np.array([t["p"] - trade_cost(t, cost, carry) for t in ts])
    pct = net / np.array([t["e"] for t in ts]) * 100.0
    sd = float(np.std(pct, ddof=1)) if len(ts) > 1 else 0.0
    cum = np.cumsum(net * MINI)
    peak = np.maximum.accumulate(np.r_[0.0, cum])[1:]
    return {"n": len(ts), "win": float(np.mean(net > 0)), "yen": float(net.mean()), "pct": float(pct.mean()),
            "t": float(pct.mean() / sd * math.sqrt(len(ts))) if sd > 0 else None, "sum_mini": float(net.sum() * MINI),
            "worst_mini": float(net.min() * MINI), "best_mini": float(net.max() * MINI), "dd_mini": float(np.max(peak - cum)),
            "kinds": {KIND_JA[k]: int(sum(1 for t in ts if t["kind"] == k)) for k in range(3)}}


def per_strategy(trades, dates, cost=COST, carry=0.0):
    out = {}
    for s in STRATS + ("C2",):
        ts = [t for t in trades if t["s"] == s]
        out[s] = {"all": strat_stats(ts, cost, carry),
                  "2021〜2024": strat_stats([t for t in ts if dates[t["di0"]] < SPLIT], cost, carry),
                  "2025〜2026": strat_stats([t for t in ts if dates[t["di0"]] >= SPLIT], cost, carry)}
    return out


def arm_trades(trades):
    """記録との突き合わせ用：A・D（ダウ）・N（ナスダック）"""
    return {"A": [t for t in trades if t["s"] == "A"],
            "D": [t for t in trades if t["s"] == "B" and "D" in t.get("arms", "")],
            "N": [t for t in trades if t["s"] == "B" and "N" in t.get("arms", "")]}


def stored_check(trades, dates, root, with_pnl):
    """NR5・NR6 の確かめる期間（2025〜2026）の回数（run は平均の円も）が、記録の json と同じか"""
    arms, out = arm_trades(trades), []
    for arm, fn, cid in STORED:
        try:
            d = json.load(open(os.path.join(root, fn), encoding="utf-8"))
            row = next(c for c in d["result"]["confirm"] if f"{c['rule']}-{c['exit']}" == cid)
        except (OSError, ValueError, KeyError, StopIteration):
            out.append({"arm": arm, "cid": cid, "ok": False, "note": f"{fn} に {cid} の記録が無い"})
            continue
        mine = [t for t in arms[arm] if dates[t["di0"]] >= SPLIT]
        r = {"arm": arm, "cid": cid, "n": len(mine), "n_stored": int(row["s"]["n"])}
        r["ok"] = r["n"] == r["n_stored"]
        if with_pnl and mine:
            r["yen"] = float(np.mean([t["p"] - COST for t in mine]))
            r["yen_stored"] = float(row["s"]["yen"])
            r["ok"] = r["ok"] and abs(r["yen"] - r["yen_stored"]) < 0.01
        out.append(r)
    return out


def counts(trades, dates, skipped):
    """回数だけ（損益は出さない）"""
    years = sorted({d.year for d in dates})
    per = {s: {str(y): int(sum(1 for t in trades if t["s"] == s and dates[t["di0"]].year == y)) for y in years}
           for s in STRATS + ("C2",)}
    day_a = {t["di0"] for t in trades if t["s"] == "A"}
    day_b = {t["di0"] for t in trades if t["s"] == "B"}
    arms = arm_trades(trades)
    pos = {}
    for t in trades:
        if t["s"] == "C2":
            continue
        for di in range(t["di0"], t["di1"] + 1):
            pos[di] = pos.get(di, 0) + 1
    return {"per_year": per, "total": {s: int(sum(v.values())) for s, v in per.items()},
            "both_A_B": len(day_a & day_b), "both_arms": int(sum(1 for t in trades if t.get("arms") == "DN")),
            "arms": {k: len(v) for k, v in arms.items()}, "max_positions": max(pos.values()) if pos else 0,
            "days_2plus": int(sum(1 for v in pos.values() if v >= 2)), "tom_skipped": skipped}


def audit_rows(trades, dates):
    rows = []
    for t in trades:
        if t["s"] == "C2":
            continue
        d0, d1 = dates[t["di0"]], dates[t["di1"]]
        ent = (dt.datetime(d0.year, d0.month, d0.day, 9, 0) + dt.timedelta(minutes=t["j"])).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        ext = (dt.datetime(d1.year, d1.month, d1.day, 9, 0) + dt.timedelta(minutes=t["x"] + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        e, p, s = t["e"], t["p"], t["side"]
        gross, cost = round(p / e * 100, 6), round(COST / e * 100, 6)
        row = {"study": CID, "market": "index", "symbol": f"JPN225-{t['s']}", "side": s, "signal_time": ent,
               "entry_time": ent, "exit_time": ext, "entry_price": e, "exit_price": round(e + s * p, 3), "unit": "pct",
               "gross": gross, "cost": cost, "net": round(gross - cost, 6), "exit_reason": ("TP", "SL", "END")[t["kind"]],
               "period": "2021〜2024" if d0 < SPLIT else "2025〜2026"}
        sl = SL_OF.get(t["s"])
        if sl:
            row.update(stop_price=round(e - s * e * sl, 3), r=round((p - COST) / (e * sl), 4))
        rows.append(row)
    return rows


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


def trades_sha(trades, dates):
    """取引の並び（日・手法・向き・入る足）の指紋（Yahoo の値が後から変わって取引が変わったら run で止めるため）"""
    rows = [[dates[t["di0"]].isoformat(), t["s"], t["side"], t["j"], t.get("arms", "")] for t in trades]
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def evaluate(mode, B, tse, ny_raw, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("stage") == "done":
        raise SystemExit("🚨 もう回した（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    base = {"kind": "backtest", "unit": "yen", "verdict": "なし（読むだけ）",
            "unit_note": "口座の額は円。手法ごとの1回の損益は日経225 の点（円）と入った値に対する割合（％）",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）＋ Yahoo の ^DJI・^IXIC・JPY=X の日足（終値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{N.FIRST}〜{N.LAST} の東証の日・日本時間 9:00〜14:59 の1分足",
            "titles": {"NP1": "日経225の検証中の4つの手法（NR6 3日続伸の翌朝の売り・NR5 NY大幅高の翌朝の売り・R10F 昼休みの窓・"
                              "R3 Q3 月末月初の買い）をまとめて、100万円から 2021〜2026年の1分足で回す（読むだけ・判定しない）"}}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    dates, trades, skipped, ny_days = make_trades(B, use, tse, ny_raw)
    bad = E.ny_problem(ny_raw, ny_days)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    base["trades_sha"] = trades_sha(trades, dates)[:12]
    base["counts"] = N.counts_of(B, use, info)
    base["trade_counts"] = counts(trades, dates, skipped)
    if mode == "check":
        base.update(stage="checked", stored_check=stored_check(trades, dates, root, with_pnl=False))
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if prev.get("trades_sha") != base["trades_sha"]:
        raise SystemExit("🚨 取引の並びが check のときと違う（Yahoo の値が変わった）＝check からやり直す")
    if info["missing_ratio"] is not None and info["missing_ratio"] > N.MAX_MISSING:
        base.update(stage="stopped_data", note=f"足りない日が {info['missing_ratio']:.1%}＞{N.MAX_MISSING:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    sc = stored_check(trades, dates, root, with_pnl=True)
    if not all(r["ok"] for r in sc):
        base.update(stage="stopped_mismatch", stored_check=[{k: v for k, v in r.items() if k not in ("yen", "yen_stored")} for r in sc],
                    note="NR5・NR6 の記録と取引が合わない＝決まりを写し違えた（損益は書かない）")
        write(base, out_json, out_md)
        return base
    import result_audit as RA
    ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=info["missing_ratio"])
    try:
        aud = RA.gate(audit_rows(trades, dates), ctx, CID, root=root, waivers=waivers)
    except RA.AuditError as e:
        base.update(stage="audit_stopped", note=str(e))
        write(base, out_json, out_md)
        return base
    base.update(audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]])
    closes = [float(B["c"][k][-1]) for k in use]
    book = [t for t in trades if t["s"] in STRATS]
    res = {"stored_check": sc, "books": {}, "strategies": per_strategy(trades, dates),
           "strategies_strict": per_strategy(trades, dates, COST_STRICT, CARRY)}
    curve = {"dates": [d.isoformat() for d in dates]}
    for key, _, sizing in VARIANTS:
        for ck, (cost, carry) in (("main", (COST, 0.0)), ("strict", (COST_STRICT, CARRY))):
            summ, eq = book_summary(book, dates, closes, sizing, cost, carry)
            res["books"][f"{key}-{ck}"] = summ
            if ck == "main":
                curve[key] = [int(round(v)) for v in eq]
    res["curve"] = curve
    base.update(stage="done", result=res)
    write(base, out_json, out_md)
    return base


def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


# ════════════════════ 表 ════════════════════

def _yen(x):
    return "—" if x is None else f"{x:,.0f}円"


def _sy(x):
    return "—" if x is None else f"{x:+,.0f}円"


def _pc(x, d=1, sign=True):
    return "—" if x is None else (f"{x * 100:+.{d}f}%" if sign else f"{x * 100:.{d}f}%")


def _f(x, d=1):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:+.{d}f}"


def render_md(d):
    L = [f"# {CID} 日経225の検証中の4つの手法をまとめて、100万円から過去のデータで回す（2021〜2026年・1分足・読むだけ）", "",
         f"- 作った時刻：{d.get('generated_jst')}／段階：**{d.get('stage')}**／道具の指紋 `{d.get('code_sha256', '')[:12]}`"
         f"／取引の並びの指紋 `{d.get('trades_sha', '—')}`", f"- データ：{d.get('data')}（{d.get('source')}）", ""]
    c = d.get("counts") or {}
    L.append(f"- 数えた日 {c.get('days')}／東証の日 {c.get('tse_days')}（足りない日 {_pc(c.get('missing_ratio'), 1, False)}）")
    tc = d.get("trade_counts") or {}
    if tc:
        L += ["", "## 手法ごとの回数（年ごと）", "", "| 手法 | " + " | ".join(next(iter(tc["per_year"].values())).keys()) + " | 合計 |",
              "|---|" + "---:|" * (len(next(iter(tc["per_year"].values()))) + 1)]
        for s, row in tc["per_year"].items():
            L.append(f"| {s} {STRAT_JA[s]} | " + " | ".join(str(v) for v in row.values()) + f" | {tc['total'][s]} |")
        L += ["", f"- A と B が同じ日に売る日 {tc['both_A_B']}／B でダウとナスダックが両方の日 {tc['both_arms']}（1回と数える）"
                  f"／同時に持つ手法の最大 {tc['max_positions']}（2つ以上の日 {tc['days_2plus']}）",
              f"- 月末月初で値が無くて数えなかった月 {len(tc['tom_skipped'])}" + (f"（{'・'.join(tc['tom_skipped'])}）" if tc["tom_skipped"] else "")]
    sc = (d.get("result") or {}).get("stored_check") or d.get("stored_check") or []
    if sc:
        L += ["", "## 記録との突き合わせ（2025〜2026年の回数・run は平均の円も）", ""]
        for r in sc:
            extra = f"・平均 {r['yen']:+.2f}円（記録 {r['yen_stored']:+.2f}円）" if "yen" in r else ""
            L.append(f"- {r['arm']}（{r['cid']}）：{r.get('n')}回（記録 {r.get('n_stored')}回）{extra} → {'✅ 一致' if r['ok'] else '🚨 違う'}"
                     + (f"（{r['note']}）" if r.get("note") else ""))
    if d.get("note"):
        L += ["", f"**止まった理由**：{d['note']}"]
    res = d.get("result")
    if res:
        bk = res["books"]
        L += ["", "## 100万円がいくらになったか（2021-01〜2026-11）", "",
              "| 口座の回し方 | 費用 | 最後の額 | 倍率 | 年率 | 最大の落ち込み | 落ち込みの時期 | 取引 | 同時に持った最大 |",
              "|---|---|---:|---:|---:|---:|---|---:|---|"]
        for key, ja, sizing in VARIANTS:
            for ck, cj in (("main", "6円"), ("strict", "11円＋金利")):
                b = bk[f"{key}-{ck}"]
                dd = b["dd"]
                unit = "ミニ" if sizing[1] == MINI else "マイクロ"
                L.append(f"| {ja} | {cj} | **{_yen(b['final'])}** | {b['mult']:.2f}倍 | {_pc(b['cagr'])} | {_yen(dd['yen'])}（{_pc(dd['pct'], 1, False)}） "
                         f"| {dd['peak']}→{dd['trough']} | {b['trades']} | {unit} {b['peak']['lots']}枚・建てた額 {_yen(b['peak']['notional'])} |")
        L += ["", "## 年ごと（費用 6円）", "", "| 年 | ミニ1枚：損益 | ミニ1枚：年末 | 複利1倍：年末（その年） | 複利3倍：年末（その年） |", "|---|---:|---:|---:|---:|"]
        for y in bk["mini1-main"]["years"]:
            a, b1, b3 = bk["mini1-main"]["years"][y], bk["c1-main"]["years"][y], bk["c3-main"]["years"][y]
            L.append(f"| {y} | {_sy(a['pnl'])} | {_yen(a['end'])} | {_yen(b1['end'])}（{_pc(b1['ret'])}） | {_yen(b3['end'])}（{_pc(b3['ret'])}） |")
        L += ["", "## 期間ごと（費用 6円）＝NR5・NR6 は 2021〜2024 で選んだ（その期間の数字は良く出やすい）", "",
              "| 口座の回し方 | 2021〜2024 | 2025〜2026 |", "|---|---:|---:|"]
        for key, ja, _ in VARIANTS:
            p = bk[f"{key}-main"]["periods"]
            L.append(f"| {ja} | {_sy(p['2021〜2024']['pnl'])}（{_pc(p['2021〜2024']['ret'])}） | {_sy(p['2025〜2026']['pnl'])}（{_pc(p['2025〜2026']['ret'])}） |")
        for title, key in (("手法ごと（ミニ1枚・費用 6円）", "strategies"), ("手法ごと（厳しめ＝11円＋月末月初の金利 年3％）", "strategies_strict")):
            L += ["", f"## {title}", "",
                  "| 手法 | 回数 | 勝率 | 1回の平均 | 割合 | t | 合計（ミニ1枚） | 2021〜24 の平均 | 2025〜26 の平均 | いちばん悪い1回 | 単独の最大の落ち込み |",
                  "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
            for s in STRATS + ("C2",):
                a = res[key][s]["all"]
                if not a.get("n"):
                    L.append(f"| {s} {STRAT_JA[s]} | 0 | — | — | — | — | — | — | — | — | — |")
                    continue
                h1, h2 = res[key][s]["2021〜2024"], res[key][s]["2025〜2026"]
                L.append(f"| {s} {STRAT_JA[s]} | {a['n']} | {_pc(a['win'], 0, False)} | {_f(a['yen'])}円 | {_f(a['pct'], 3)}% | {_f(a['t'], 2)} "
                         f"| {_sy(a['sum_mini'])} | {_f(h1.get('yen'))}円（{h1.get('n', 0)}回） | {_f(h2.get('yen'))}円（{h2.get('n', 0)}回） "
                         f"| {_sy(a['worst_mini'])} | {_yen(a['dd_mini'])} |")
        L += ["", "- C2（昼休み・すべての日）は読むだけ（口座には入れていない）。口座の手法ごとの損益（ミニ1枚）："
              + "・".join(f"{s} {_sy(v)}" for s, v in bk["mini1-main"]["per_strat"].items())]
        if d.get("audit_fingerprint"):
            L.append(f"- 点検の指紋 `{d['audit_fingerprint']}`（理由を付けて通した warning：{'・'.join(d.get('audit_flags') or []) or 'なし'}）")
    L += ["", "## 読み方の約束（数える前に決めた）",
          "- **判定はしない**。それぞれの手法の判定は、前向きの記録（NR5F・NR6F・R10F・R3F）だけで行う。この表で手法を足したり外したりしない",
          "- NR5・NR6 は 2021〜2024 の中から選んだ入口なので、その期間の数字は良く出やすい（選んだ形の上ぶれ）。R10 は 2023-10〜2026-10 の 1321.T で、"
          "R3 は 1992〜2026年の日経平均で見つけた（この期間の多くが見つけた期間と重なる）",
          "- 値段は日経225 の CFD（売値）で、先物そのものではない（先物は 8:45〜15:45・夜間もある・限月の乗り換えがある）。月末月初は配当落ち"
          "（3月・9月の月末）が CFD の値段に入っている。約定のずれは費用の 6円／11円 の中だけ",
          "- 口座の額は 14:59 の終値で数える（日の中の落ち込みは入らない）。枚数はその日の朝の確定した口座の額で決める",
          "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません"]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--bars", default="nkr-bars")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    B = N.load_bars(a.bars)
    d = evaluate(a.mode, B, N.tse_days(), E.fetch_ny(), waivers=w, log=lambda s: print(s, flush=True))
    c = d.get("counts") or {}
    print(f"{CID} {d.get('stage')}：日 {c.get('days')}・足りない {c.get('missing_ratio')}")
    if d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
