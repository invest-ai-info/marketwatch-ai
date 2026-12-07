# -*- coding: utf-8 -*-
"""NR4 日経225：前の晩のNYダウが上げて終わった日は東京時間に売りだけ、下げて終わった日は買いだけで入る（利確と損切りの幅25通り・1分足・1回だけ）。

2026-12-07 登録・オーナー「前日のニューヨークダウが上げて終わったときは東京時間で売りのみで入るパターンにして、ニューヨーク時間が下げて終わった
ときは東京時間で買いのみでエントリーするパターンを検証してください。いろんな利幅と損切りでお願いします」（NR1〜NR3 の続き）。PILLAR_PREREG.md「NR4」。

入り方は NR1・NR2 とまったく同じ（9:00 から・値が動いた足の始値・出たらすぐ入り直す・2回続けて損切りしたら30分休む・14:59 の足の終値で手じまう・
費用 6円）で、**その日の向きだけ**を前の晩のダウ（^DJI の日足の終値が、その前の日の終値より上か下か）で決める。部品は NR2（nikkei_width_lab.py）と
NR1（nikkei_random_lab.py）をそのまま使う＝道具の指紋は3つのファイルを合わせて取る（部品が変われば NR4 も数えない）。
⚠️ 出力（nikkei-dow-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-dow-lab.yml から・手動）:
  python nikkei_dow_lab.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_dow_lab.py run --bars nkr-bars [--waive A6=理由]   1回だけ数えて判定（同じ道具・同じダウの値の check のあと）
"""
import argparse
import bisect
import datetime as dt
import hashlib
import json
import math
import os
import sys

import numpy as np

import nikkei_random_lab as N
import nikkei_width_lab as W

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "nikkei-dow-lab.json", "nikkei-dow-lab.md"
CODE_FILES = ("nikkei_dow_lab.py", "nikkei_width_lab.py", "nikkei_random_lab.py")

CID = "NR4"
DOW = "^DJI"                       # NYダウ（Yahoo の日足・終値）
DOW_START = "2020-11-01"           # 2021-01-04 の東京の朝より前のNYの日が入るように
DOW_OK = (15000.0, 80000.0)        # ダウの終値がこの間に入るか（取り違えの確かめ）
MAX_AGE = 5                        # 東京の日と、使うNYの日の間がこれより長い（日）＝ダウの値が抜けている＝数えない
WIDTHS = W.WIDTHS                  # 利確・損切り 50・100・150・200・300円
COMBOS = W.COMBOS                  # 25通り
COST = 6.0                         # 1回の費用＝NR1・NR2 と同じ（ミニの売り買いの差1呼値 5円＋手数料 約1円）
COST_READ = (0.0, 6.0, 11.0)       # 読むだけ：費用なし・主・損切りの滑り1呼値（5円）を足す
SEED = 20261207
N_BOOT = 20000
N_Q = 2 * len(COMBOS)              # 25通り × 2つの問い＝50
ALPHA = 0.05 / N_Q                 # 99.9％ の幅
MIN_TRADES = 100
UNIT = 50.0                        # 判定の記録の物差し：1R＝50円（NR1〜NR3 と同じ）
BIG = 0.01                         # 読むだけ：ダウが 1％以上動いた晩の翌日を分けて読む
YEN = {"ミニ": 100, "マイクロ": 10}
A2_K = 4.0
EPS = N.EPS
PLUS, SPLIT, MINUS, ZERO, FEW = N.PLUS, N.SPLIT, N.MINUS, N.ZERO, N.FEW
I_PLUS, I_SPLIT, I_MINUS, I_ZERO = "✅ ダウの逆が効く", "△ 前半と後半で違う", "✕ ダウと同じ向きのほうが良い", "✕ 0と区別できない"
ARMS = ("C", "F", "L", "S")
ARM_JA = {"C": "ダウの逆（上げた翌日は売り・下げた翌日は買い）", "F": "ダウと同じ向き（上げた翌日は買い・下げた翌日は売り）",
          "L": "いつも買い", "S": "いつも売り"}

TITLES = {"Q1": "日経225（CFD の1分足）を東京時間 9:00〜15:00 に、前の晩のNYダウが上げて終わった日は売りだけ・下げて終わった日は買いだけで入る："
                "利確と損切りの幅を 50・100・150・200・300円の25通りに変える（すぐ入り直す・2回続けて損切りしたら30分休む・費用 6円／回・2021〜2026年・1回だけ）",
          "Q2": "同じ入り方で、前の晩のNYダウを見て向きを決めると、見ないで決める（売りの日と買いの日の割合はダウの逆と同じで、どの日にするかを"
                "でたらめに選ぶ）より費用前の1回あたりが良くなるか：利確と損切りの幅25通り（2021〜2026年・1回だけ）"}


def label(tp, sl):
    return W.label(tp, sl)


def jlabel(tp, sl):
    return W.jlabel(tp, sl)


# ════════════════════ ダウの向き ════════════════════

def fetch_dow(fetch=None):
    """→ [(NYの日付, 終値)]（日付の順）"""
    import pandas as pd
    if fetch is None:
        import pillar_lab as P
        fetch = P.fetch
    df = fetch(DOW, "1d", start=DOW_START)
    if df is None or not len(df):
        raise RuntimeError("^DJI の日足を取れない")
    return sorted((x.date(), float(c)) for x, c in zip(pd.to_datetime(df.index), df["Close"]) if c == c)


def dow_moves(rows):
    """[(NYの日付, 終値)] → [(NYの日付, 終値, 前の日の終値からの変化の割合)]（2日目から）"""
    rows = sorted(rows)
    return [(d1, c1, (c1 - c0) / c0) for (d0, c0), (d1, c1) in zip(rows, rows[1:])]


def dow_sides(dates, moves):
    """東京の日ごとに、その日より前の最後のNYの日（＝東京の 9:00 より前に終わったNYの取引）を使う。
    → [{"us": NYの日付, "age": 何日前か, "chg": 変化の割合, "side": 逆の向き（上げ→−1 売り・下げ→+1 買い・同じ→0 入らない）,
        "stale": 1つ前の東京の日と同じNYの日（NYが休みだった）} または None（その前のNYの日が無い）]"""
    us = [m[0] for m in moves]
    out, prev = [], None
    for d in dates:
        i = bisect.bisect_left(us, d) - 1
        if i < 0:
            out.append(None)
            continue
        u, _, chg = moves[i]
        side = -1 if chg > 0 else (1 if chg < 0 else 0)
        out.append({"us": u.isoformat(), "age": (d - u).days, "chg": float(chg), "side": side, "stale": u == prev})
        prev = u
    return out


def dow_problem(rows, sides):
    if len(rows) < 200:
        return f"ダウの日足が {len(rows)} 日しか無い"
    med = float(np.median([c for _, c in rows]))
    if not (DOW_OK[0] <= med <= DOW_OK[1]):
        return f"ダウの終値の中央値 {med:,.0f} が {DOW_OK[0]:,.0f}〜{DOW_OK[1]:,.0f} の外"
    if any(s is None for s in sides):
        return "その前のNYの日が無い東京の日がある"
    old = [s for s in sides if s["age"] > MAX_AGE]
    if old:
        return f"使うNYの日が {MAX_AGE} 日より前の東京の日が {len(old)} 日（ダウの値が抜けている・例 {old[0]['us']}）"
    return None


def sides_sha(dates, sides):
    h = hashlib.sha256(json.dumps([[d.isoformat(), s["us"], s["side"]] for d, s in zip(dates, sides)]).encode())
    return h.hexdigest()


def dow_counts(dates, sides):
    """件数だけ（損益ではない）：ダウが上げた晩・下げた晩・同じだった晩の数（年ごと）・NYが休みで前と同じ晩を使った日・1％以上動いた晩"""
    years = {}
    for d, s in zip(dates, sides):
        y = years.setdefault(str(d.year), {"up": 0, "down": 0, "flat": 0, "stale": 0, "big": 0})
        y["up" if s["side"] < 0 else "down" if s["side"] > 0 else "flat"] += 1
        y["stale"] += int(s["stale"])
        y["big"] += int(abs(s["chg"]) >= BIG)
    tot = {k: sum(v[k] for v in years.values()) for k in ("up", "down", "flat", "stale", "big")}
    ages = [s["age"] for s in sides]
    return {"years": years, "total": tot, "age_max": max(ages) if ages else None,
            "age_share": {str(a): ages.count(a) / len(ages) for a in sorted(set(ages))} if ages else {}}


# ════════════════════ 1つの幅を数える ════════════════════

def simulate_combo(B, use, sides, tp, sl, tables=None):
    """→ 腕ごとの日ごとの記録（C＝Q1 ダウの逆・F＝ダウと同じ向き・L＝いつも買い・S＝いつも売り）と C の取引"""
    nd = len(use)
    arms = {a: {f: np.zeros(nd) for f in N.FIELDS} for a in ARMS}
    tables = tables if tables is not None else W.combo_tables(B, use, tp, sl)
    trades = []
    for di, tab in enumerate(tables):
        s = sides[di]["side"]
        for a, side in (("C", s), ("F", -s), ("L", 1), ("S", -1)):
            if side == 0:
                continue                                    # ダウが前の日と同じ＝その日は入らない（C・F）
            r, tr = N.run_day(tab, [side] * (N.N_MIN + 1), True, False, keep=(a == "C"))
            for f in N.FIELDS:
                arms[a][f][di] = r[f]
            if a == "C":
                trades += [(di, *x) for x in tr]
    return {"arms": arms, "trades": trades}


# ════════════════════ 判定 ════════════════════

def question(arm):
    """Q1：費用後の1回あたりの平均（円）と 99.9% の幅・前半／後半・まとめ（NR2 の Q1 と同じ作り）"""
    pnl, n = arm["pnl"], arm["n"]
    nd = len(pnl)
    half = nd // 2
    lo, hi = N.interval(lambda k: W.per_trade(pnl[k], n[k], COST), nd, alpha=ALPHA, n_boot=N_BOOT, seed=SEED)
    q = {"days": nd, "n": float(np.sum(n)), "value": W.per_trade(pnl, n, COST), "lo": lo, "hi": hi,
         "gross": W.per_trade(pnl, n, 0.0), "early": W.per_trade(pnl[:half], n[:half], COST),
         "late": W.per_trade(pnl[half:], n[half:], COST)}
    if q["n"] < MIN_TRADES or lo is None:
        q["summary"] = FEW
    elif lo > 0:
        q["summary"] = PLUS if q["early"] > 0 and q["late"] > 0 else SPLIT
    elif hi < 0:
        q["summary"] = MINUS
    else:
        q["summary"] = ZERO
    return q


def info_question(C, L, S, side):
    """Q2：ダウの逆（C）の費用前の1回あたり − 見ないで決めるの費用前の1回あたり（円）。
    見ないで決める＝売りの日の割合 p はダウの逆と同じ（入る日だけで数える）で、どの日を売りにするかをでたらめに選ぶ＝日ごとの期待値
    p×いつも売り＋(1−p)×いつも買い（ダウの逆が入らない日〔ダウが同じ〕は数えない）。売りの日が多いだけの得をダウの手柄にしないため。
    1回の費用はどちらも 6円なので、費用後で比べても同じ差になる"""
    nd = len(C["pnl"])
    half = nd // 2
    side = np.asarray(side)
    m = side != 0
    p = float(np.mean(side[m] < 0)) if m.any() else 0.5
    pb = np.where(m, p * S["pnl"] + (1 - p) * L["pnl"], 0.0)
    nb = np.where(m, p * S["n"] + (1 - p) * L["n"], 0.0)

    def f(k):
        return W.per_trade(C["pnl"][k], C["n"][k], 0.0) - W.per_trade(pb[k], nb[k], 0.0)

    k_all = np.arange(nd)
    lo, hi = N.interval(f, nd, alpha=ALPHA, n_boot=N_BOOT, seed=SEED)
    q = {"days": nd, "n": float(np.sum(C["n"])), "value": f(k_all), "lo": lo, "hi": hi,
         "gross": W.per_trade(C["pnl"], C["n"], 0.0), "base_gross": W.per_trade(pb, nb, 0.0), "sell_share": p,
         "early": f(k_all[:half]), "late": f(k_all[half:])}
    if q["n"] < MIN_TRADES or lo is None:
        q["summary"] = FEW
    elif lo > 0:
        q["summary"] = I_PLUS if q["early"] > 0 and q["late"] > 0 else I_SPLIT
    elif hi < 0:
        q["summary"] = I_MINUS
    else:
        q["summary"] = I_ZERO
    return q


def _pt(a, m, cost):
    return W.per_trade(a["pnl"][m], a["n"][m], cost)


def combo_result(B, use, sides, tp, sl, sim):
    arms = sim["arms"]
    C, F, L, S = (arms[a] for a in ARMS)
    sd = np.array([s["side"] for s in sides])
    chg = np.array([s["chg"] for s in sides])
    up, dn = sd < 0, sd > 0                       # ダウが上げた晩の翌日・下げた晩の翌日
    big = np.abs(chg) >= BIG
    alld = np.ones(len(sd), bool)
    years = np.array([int(B["dates"][k] // 10000) for k in use])
    by_year = {}
    for y in sorted(set(years.tolist())):
        m = years == y
        by_year[str(y)] = {a: {"per_day": float(np.mean(arms[a]["n"][m])), "net": _pt(arms[a], m, COST),
                               "gross": _pt(arms[a], m, 0.0)} for a in ("C", "F")}
    return {
        "tp": tp, "sl": sl, "theory_tp_share": sl / (tp + sl),
        "Q1": question(C), "Q2": info_question(C, L, S, sd),
        "read": {
            "shares": {a: W.shares(arms[a]) for a in ARMS},
            "net": {a: _pt(arms[a], alld, COST) for a in ARMS},
            "gross": {a: _pt(arms[a], alld, 0.0) for a in ARMS},
            "cost": {f"{c:g}": _pt(C, alld, c) for c in COST_READ},
            "day_net": {a: float(np.mean(arms[a]["pnl"] - COST * arms[a]["n"])) for a in ARMS},
            "path_C": W.path_stats(C["pnl"] - COST * C["n"]),
            "grid": {"up": {"days": int(up.sum()), "buy": _pt(L, up, 0.0), "sell": _pt(S, up, 0.0)},
                     "down": {"days": int(dn.sum()), "buy": _pt(L, dn, 0.0), "sell": _pt(S, dn, 0.0)}},
            "big": {"days": int((big & (sd != 0)).sum()), "C": _pt(C, big, 0.0),
                    "small_days": int((~big & (sd != 0)).sum()), "C_small": _pt(C, ~big, 0.0)},
            "years": by_year,
        },
    }


def audit_rows(B, use, tp, sl, trades):
    """Q1（ダウの逆）の取引を共通の形に。幅ごとに銘柄の名前を変える（同じ時刻に25通りが重なるため）"""
    rows, nd = [], len(use)
    sym = f"JPN225-DOW-{label(tp, sl)}"
    for di, i, j, s, p, kind in trades:
        d = N.to_date(B["dates"][use[di]])
        e = float(B["o"][use[di]][i])
        t0 = dt.datetime(d.year, d.month, d.day, 9, 0)
        ent = (t0 + dt.timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        ext = (t0 + dt.timedelta(minutes=j + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        gross = round(p / e * 100, 6)
        cost = round(COST / e * 100, 6)
        rows.append({"study": CID, "market": "index", "symbol": sym, "side": s, "signal_time": ent,
                     "entry_time": ent, "exit_time": ext, "entry_price": e, "exit_price": round(e + s * p, 3),
                     "stop_price": round(e - s * sl, 3), "unit": "pct", "gross": gross, "cost": cost,
                     "net": round(gross - cost, 6), "r": round((p - COST) / sl, 4),
                     "exit_reason": ("TP", "SL", "END")[kind], "period": "前半" if di < nd // 2 else "後半"})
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


def check_counts(B, use, sides, log=print):
    """幅ごとの件数だけ（損益は出さない）：Q1 の回数（年ごと）・窓の損切りの回数・A2 の形（4R より悪い）の回数・1度に1つ"""
    years = [int(B["dates"][k] // 10000) for k in use]
    out = {}
    for tp, sl in COMBOS:
        tr = simulate_combo(B, use, sides, tp, sl)["trades"]
        per_year = {}
        for di, *_ in tr:
            per_year[str(years[di])] = per_year.get(str(years[di]), 0) + 1
        gap = beyond = 0
        for di, i, j, s, p, kind in tr:
            if kind == N.SL_K and p < -sl - EPS:
                gap += 1
                if (p - COST) / sl < -A2_K:
                    beyond += 1
        out[label(tp, sl)] = {"trades": len(tr), "per_year": per_year, "gap_stops": gap, "a2_shape": beyond,
                              "one_at_a_time": W.one_at_a_time_ok(tr)}
        log(f"  {label(tp, sl)}：{len(tr)} 回")
    return out


def evaluate(mode, B, tse, dow_rows, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print, chart=None):
    """chart＝読むための日ごとの行（CHART_）を書く先（Actions では標準エラー＝ジョブのログだけ・出力のファイルには入れない）"""
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("verdicts"):
        raise SystemExit("🚨 もう判定した（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    base = {"kind": "backtest", "unit": "R", "unit_note": "1R＝50円（NR1〜NR3 と同じ物差し・幅が違っても共通）。表の中は円（日経225 の点）",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）＋ Yahoo の ^DJI の日足（終値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{N.FIRST}〜{N.LAST} の東証の日（^N225 の日足がある日）・日本時間 9:00〜14:59 の1分足・向きはその日より前の最後のNYの日のダウ",
            "titles": dict(TITLES), "widths": list(WIDTHS)}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    dates = [N.to_date(B["dates"][k]) for k in use]
    sides = dow_sides(dates, dow_moves(dow_rows))
    bad = dow_problem(dow_rows, sides)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    dsha = sides_sha(dates, sides)
    base["dow"] = dow_counts(dates, sides)
    base["dow_sha"] = dsha[:12]
    if mode == "check":
        base.update(stage="checked", counts=N.counts_of(B, use, info), combos=check_counts(B, use, sides, log))
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if prev.get("dow_sha") != dsha[:12]:
        raise SystemExit("🚨 ダウの向きの並びが check のときと違う（Yahoo の値が変わった）＝check からやり直す")
    base["counts"] = N.counts_of(B, use, info)
    if info["missing_ratio"] is not None and info["missing_ratio"] > N.MAX_MISSING:
        base.update(stage="stopped_data", note=f"足りない日が {info['missing_ratio']:.1%}＞{N.MAX_MISSING:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    if chart:
        chart("CHART_DOW " + json.dumps({"dates": [d.isoformat() for d in dates], "side": [s["side"] for s in sides],
                                         "chg": [round(s["chg"] * 100, 3) for s in sides]}, separators=(",", ":")))
    combos, rows = {}, []
    for tp, sl in COMBOS:
        sim = simulate_combo(B, use, sides, tp, sl)
        if not W.one_at_a_time_ok(sim["trades"]):
            raise SystemExit(f"🚨 {label(tp, sl)}：1度に1つの作りが崩れている（道具の誤り）")
        rows += audit_rows(B, use, tp, sl, sim["trades"])
        combos[label(tp, sl)] = combo_result(B, use, sides, tp, sl, sim)
        if chart:
            for a in ARMS:
                x = sim["arms"][a]
                chart("CHART_EQ " + json.dumps({"arm": a, "tp": tp, "sl": sl, "net": [round(float(v), 1) for v in x["pnl"] - COST * x["n"]],
                                                "n": [int(v) for v in x["n"]]}, separators=(",", ":")))
        log(f"  {label(tp, sl)} 数えた")
    import result_audit as RA
    ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=info["missing_ratio"])
    try:
        aud = RA.gate(rows, ctx, CID, root=root, waivers=waivers)
    except RA.AuditError as e:
        base.update(stage="audit_stopped", note=str(e))
        write(base, out_json, out_md)
        return base
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result={"combos": combos})
    today = now.date().isoformat()
    base["verdicts"] = {qk: summary_verdict(combos, qk, today) for qk in ("Q1", "Q2")}
    write(base, out_json, out_md)
    return base


def summary_verdict(combos, qk, today):
    """25通りのまとめ：どれかが ✅ なら plus（Q1＝前向きの登録をオーナーに諮る・Q2＝次の形をオーナーに諮る）。数字は幅の下の端がいちばん高い幅"""
    good = PLUS if qk == "Q1" else I_PLUS
    qs = {name: c[qk] for name, c in combos.items()}
    plus = [name for name, q in qs.items() if q["summary"] == good]
    best = max(qs, key=lambda k: qs[k]["lo"] if qs[k]["lo"] is not None else -math.inf)
    b = qs[best]
    words = {}
    for q in qs.values():
        words[q["summary"]] = words.get(q["summary"], 0) + 1
    tally = "・".join(f"{w} {n}" for w, n in words.items())
    tp, sl = combos[best]["tp"], combos[best]["sl"]
    if qk == "Q1":
        head = f"✅ {'・'.join(plus)} が費用後プラス" if plus else f"✕ {len(qs)}通りとも費用後プラスにならない"
        what = f"費用後 {b['value']:+.1f}円／回〔99.9％の幅 {_f(b['lo'])}〜{_f(b['hi'])}円〕・費用前 {b['gross']:+.1f}円／回"
    else:
        head = f"✅ {'・'.join(plus)} でダウの逆が見ないより良い" if plus else f"✕ {len(qs)}通りとも、見ないで決めるより良いとは言えない"
        what = (f"見ないで決めるとの費用前の差 {b['value']:+.1f}円／回〔99.9％の幅 {_f(b['lo'])}〜{_f(b['hi'])}円〕"
                f"（ダウの逆 {b['gross']:+.1f}円・見ない {b['base_gross']:+.1f}円）")
    return {"status": "plus" if plus else "stop", "decided_on": today, "n": int(b["n"]),
            "mean": b["value"] / UNIT, "lo": None if b["lo"] is None else b["lo"] / UNIT,
            "hi": None if b["hi"] is None else b["hi"] / UNIT,
            "reason": f"{head}（{tally}・いちばん良い幅＝{jlabel(tp, sl)} {what}・過去のデータで1回だけ・費用 {COST:g}円／回・数字は 1R＝50円）"}


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _f(x, d=1):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:+.{d}f}"


def _pc(x, d=1):
    return "—" if x is None else f"{x * 100:.{d}f}%"


def _yen(points, kind="ミニ"):
    return "—" if points is None else f"{points * YEN[kind]:+,.0f}円"


def _grid(combos, fn, fmt):
    L = ["| 利確＼損切り | " + " | ".join(f"{int(s)}円" for s in WIDTHS) + " |", "|---|" + "---:|" * len(WIDTHS)]
    for tp in WIDTHS:
        L.append(f"| **{int(tp)}円** | " + " | ".join(fmt(fn(combos[label(tp, sl)])) for sl in WIDTHS) + " |")
    return L


def render_md(d):
    L = [f"# {CID} 日経225：前の晩のNYダウが上げたら東京時間は売りだけ・下げたら買いだけ（利確と損切りの幅25通り）", "",
         f"更新: {d['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「NR4」・道具の指紋 `{d['code_sha256'][:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         "決まり：その日より前の最後のNYの日に、ダウ（^DJI）の終値がその前の日より上がっていたら東京時間はずっと売り・下がっていたらずっと買い"
         "（同じならその日は入らない）。毎朝 9:00 から、値が動いた足の始値で入る → 利確か損切りで出たら次の足ですぐ入り直す → 損切りが2回続いたら"
         "30分休む → 14:59 の足の終値で手じまう（NR1・NR2 と同じ）。費用 6円／回。", ""]
    c = d.get("counts") or {}
    dw = d.get("dow") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（期間の始まり {c.get('start')}・東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}"
              f"＝{_pc(c.get('missing_ratio'), 2)}）"]
    if dw:
        t = dw["total"]
        L += [f"- ダウが上げた晩の翌日（売り）{t['up']} 日・下げた晩の翌日（買い）{t['down']} 日・同じ（入らない）{t['flat']} 日・"
              f"NYが休みで前の日と同じ晩を使った日 {t['stale']}・ダウが1％以上動いた晩の翌日 {t['big']}・東京の日とNYの日の間の最長 {dw.get('age_max')} 日"
              f"（ダウの向きの並びの指紋 `{d.get('dow_sha')}`）", "",
              "| 年 | 上げた晩の翌日（売り） | 下げた晩の翌日（買い） | 同じ | 前と同じ晩 | 1％以上 |", "|---|---:|---:|---:|---:|---:|"]
        for y, v in sorted(dw["years"].items()):
            L.append(f"| {y} | {v['up']} | {v['down']} | {v['flat']} | {v['stale']} | {v['big']} |")
        L.append("")
    if d.get("stage") == "checked" and d.get("combos"):
        ys = sorted({y for v in d["combos"].values() for y in v["per_year"]})
        L += ["| 幅 | Q1 の回数 | " + " | ".join(ys) + " | 窓の損切り | 4R より悪い | 1度に1つ |",
              "|---|---:|" + "---:|" * len(ys) + "---:|---:|---|"]
        for tp, sl in COMBOS:
            v = d["combos"][label(tp, sl)]
            L.append(f"| {jlabel(tp, sl)} | {v['trades']:,} | " + " | ".join(f"{v['per_year'].get(y, 0):,}" for y in ys)
                     + f" | {v['gap_stops']} | {v['a2_shape']} | {'○' if v['one_at_a_time'] else '✕'} |")
        L += ["", "（check＝件数だけ。損益は run で1回だけ数える）"]
    if d.get("stage") in ("stopped_data", "audit_stopped"):
        L += [f"## 止まった：{d.get('note')}"]
    if d.get("stage") == "done":
        R = d["result"]["combos"]
        L += ["", f"## 判定（1回だけ・99.9％の幅＝日を引き直す {N_BOOT:,}回・25通り×2つの問い＝50 で割った）", "",
              f"点検の指紋 `{d.get('audit_fingerprint')}`・点検の印 {d.get('audit_flags')}。数字は円（日経225 の点）＝ミニ1枚で×100・マイクロ1枚で×10。", ""]
        for qk in ("Q1", "Q2"):
            L.append(f"- **{qk}**：{d['verdicts'][qk]['reason']}")
        L += ["", "### Q1 ダウの逆（上げた翌日は売り・下げた翌日は買い）", "",
              "| 利確 | 損切り | 1日の回数 | 利確の割合（理屈） | 15時 | 費用前／回 | 費用後／回 | 99.9％の幅 | 前半／後半 | ミニ1枚の1日 | まとめ |",
              "|---:|---:|---:|---|---:|---:|---:|---|---|---:|---|"]
        for tp, sl in COMBOS:
            x = R[label(tp, sl)]
            q, sh = x["Q1"], x["read"]["shares"]["C"]
            L.append(f"| {int(tp)} | {int(sl)} | {sh.get('per_day', 0):.1f} | {_pc(sh.get('tp_of_decided'))}（{_pc(x['theory_tp_share'])}） "
                     f"| {_pc(sh.get('end'))} | {_f(q['gross'], 2)}円 | {_f(q['value'], 2)}円 | {_f(q['lo'], 2)}〜{_f(q['hi'], 2)}円 "
                     f"| {_f(q['early'], 2)}／{_f(q['late'], 2)} | {_yen(x['read']['day_net']['C'])} | {q['summary']} |")
        L += ["", "### Q2 ダウを見る値打ち（ダウの逆 − 見ないで決める・費用前の1回あたり）", "",
              "見ない＝売りの日と買いの日の割合はダウの逆と同じ（売りの日 "
              f"{_pc(next(iter(R.values()))['Q2'].get('sell_share'))}）で、どの日にするかをでたらめに選んだときの期待値", "",
              "| 利確 | 損切り | ダウの逆 | 見ない（同じ割合ででたらめ） | 差 | 99.9％の幅 | 前半／後半 | まとめ |",
              "|---:|---:|---:|---:|---:|---|---|---|"]
        for tp, sl in COMBOS:
            q = R[label(tp, sl)]["Q2"]
            L.append(f"| {int(tp)} | {int(sl)} | {_f(q['gross'], 2)}円 | {_f(q['base_gross'], 2)}円 | {_f(q['value'], 2)}円 "
                     f"| {_f(q['lo'], 2)}〜{_f(q['hi'], 2)}円 | {_f(q['early'], 2)}／{_f(q['late'], 2)} | {q['summary']} |")
        L += ["", "### 表で見る（読むだけ）", "", "**Q1 ダウの逆の費用後の1回あたり（円）**", ""]
        L += _grid(R, lambda x: x["Q1"]["value"], lambda v: _f(v, 2))
        L += ["", "**Q2 見ないで決めるとの費用前の差（円）**＝プラスならダウの逆が良い・マイナスならダウと同じ向きが良い", ""]
        L += _grid(R, lambda x: x["Q2"]["value"], lambda v: _f(v, 2))
        L += ["", "**ダウの逆の6年の合計（ミニ1枚・費用後）**", ""]
        L += _grid(R, lambda x: x["read"]["path_C"].get("total"), _yen)
        L += ["", "### 読むための表（判定しない）", "",
              "**ダウの晩 × 東京の向き：費用前の1回あたり（円）**＝Q1 は「上げ→売り」と「下げ→買い」の升", "",
              "| 幅 | 上げた翌日・売り | 上げた翌日・買い | 下げた翌日・買い | 下げた翌日・売り | ダウと同じ向き（費用後） | いつも買い（費用後） | いつも売り（費用後） |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for tp, sl in COMBOS:
            r = R[label(tp, sl)]["read"]
            g = r["grid"]
            L.append(f"| {jlabel(tp, sl)} | {_f(g['up']['sell'], 2)} | {_f(g['up']['buy'], 2)} | {_f(g['down']['buy'], 2)} | {_f(g['down']['sell'], 2)} "
                     f"| {_f(r['net']['F'], 2)} | {_f(r['net']['L'], 2)} | {_f(r['net']['S'], 2)} |")
        L += ["", "| 幅 | ダウ1％以上の翌日（日・費用前） | 1％未満の翌日（日・費用前） | 費用0円 | 費用11円 | いちばん深い落ち込み | 負けた日 |",
              "|---|---:|---:|---:|---:|---:|---:|"]
        for tp, sl in COMBOS:
            r = R[label(tp, sl)]["read"]
            b, p = r["big"], r["path_C"]
            L.append(f"| {jlabel(tp, sl)} | {b['days']}日 {_f(b['C'], 2)} | {b['small_days']}日 {_f(b['C_small'], 2)} | {_f(r['cost']['0'], 2)} "
                     f"| {_f(r['cost']['11'], 2)} | {_yen(-p['max_drawdown']) if p else '—'} | {_pc(p.get('losing_day_share'))} |")
        ys = sorted(next(iter(R.values()))["read"]["years"])
        for arm, name in (("C", "ダウの逆"), ("F", "ダウと同じ向き")):
            L += ["", f"**年ごと：{name}の費用後の1回あたり（円）**", "", "| 幅 | " + " | ".join(ys) + " |", "|---|" + "---:|" * len(ys)]
            for tp, sl in COMBOS:
                yy = R[label(tp, sl)]["read"]["years"]
                L.append(f"| {jlabel(tp, sl)} | " + " | ".join(_f(yy[y][arm]["net"], 1) for y in ys) + " |")
        L += ["", "## 注意", "",
              "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。ダウは Yahoo の日足の終値（取引所の引け）",
              "- 1分の中の動きの順は分からない＝同じ足で利確と損切りの両方に届いたら損切り（悪いほう）と数えた",
              "- 9:00 の始値には、前の晩のNYの動きがもう入っている（夜の間に先物が動いた後から入る）",
              "- 25通りを見比べて「いちばん良い幅」を選ぶと、偶然の当たりを拾いやすい（だから幅は 0.05÷50 で広げた）。✅ があっても前向きで確かめるまでは使わない",
              "- 過去の成績は将来を約束しない"]
    L += ["", "---", "", "※ 研究の記録です。投資助言ではありません。", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--bars", default="nkr-bars")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    B = N.load_bars(a.bars)
    d = evaluate(a.mode, B, N.tse_days(), fetch_dow(), waivers=w, log=lambda s: print(s, flush=True),
                 chart=lambda s: print(s, file=sys.stderr, flush=True))
    c = d.get("counts") or {}
    print(f"{CID} {d.get('stage')}：日 {c.get('days')}・足りない {c.get('missing_ratio')}")
    if d.get("stage") == "done":
        for qk in ("Q1", "Q2"):
            print(f"{qk}：{d['verdicts'][qk]['reason']}")
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
