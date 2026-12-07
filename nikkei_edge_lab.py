# -*- coding: utf-8 -*-
"""NR3 日経225で「入る理由を足す」と「費用を下げる（指値）」を試す（NR1・NR2 の続き・東京時間だけ・1分足・1回だけ）。

2026-12-07 登録・オーナー「そしたらその二つを試してみてください」（NR2 の報告の「次に考えられること」＝①入る理由を足す〔朝の動きの向きに入る
など・続きやすさを強める〕②費用を下げる〔指値で入るなど〕）。PILLAR_PREREG.md「NR3」（テクニカルの区切りの例外＝オーナーが頼んだ）。

値段・数える日・すぐ入り直す・2回続けて損切りしたら30分休む・15時の手じまい・幅（利確と損切り 50〜300円の25通り）は NR2 と同じ。
変えるのは2つ＝**向き**（朝の向き M・直近30分の向き K・表裏 R）と**注文**（成行＝NR2 と同じ・費用 6円／指値＝下の約定の決まり・手数料 1円）。
どの腕も 9:30 から入る（向きを決めるのに30分使うため・表裏の基準の腕も 9:30 から）。
道具の指紋は3つのファイル（この道具・nikkei_width_lab.py・nikkei_random_lab.py）を合わせて取る。
⚠️ 出力（nikkei-edge-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-edge-lab.yml から・手動）:
  python nikkei_edge_lab.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_edge_lab.py run --bars nkr-bars [--waive A6=理由]   1回だけ数えて判定（同じ道具の check のあと）
"""
import argparse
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
OUT_JSON, OUT_MD = "nikkei-edge-lab.json", "nikkei-edge-lab.md"
CODE_FILES = ("nikkei_edge_lab.py", "nikkei_width_lab.py", "nikkei_random_lab.py")

CID = "NR3"
WIDTHS = W.WIDTHS                  # 利確・損切り 50・100・150・200・300円
COMBOS = W.COMBOS                  # 25通り
START = 30                         # 9:30 の足から入る（向きを決めるのに30分）
LOOK = 30                          # 直近30分の向き＝今の足の始値 − 30本前の足の始値
TICK = 5.0                         # 日経225ミニの1呼値
COST_MKT = 6.0                     # 成行：売り買いの差1呼値＋手数料 約1円（NR1・NR2 と同じ）
COST_LIM = 1.0                     # 指値：手数料 約1円だけ（売り買いの差は約定の決まりの中に入れた）
COST_READ = (0.0, 1.0, 6.0, 11.0)  # 読むだけ（成行の 1円＝指値がいつも有利に約定した場合の上限の目安）
N_SEEDS = 200
SEED = 20261207
N_BOOT = 50000
QS = {"Q1": ("M", "mkt"), "Q2": ("K", "mkt"), "Q3": ("R", "lim"), "Q4": ("M", "lim"), "Q5": ("K", "lim")}
BASE = ("R", "mkt")               # 読むだけの基準：表裏・成行（9:30 から）＝NR2 の Q2 を 9:30 からにした形
N_Q = len(QS) * len(COMBOS)        # 5 × 25＝125
ALPHA = 0.05 / N_Q                 # 99.96％ の幅
MIN_TRADES = 100
UNIT = 50.0                        # 判定の記録の物差し：1R＝50円（NR1・NR2 と同じ）
YEN = {"ミニ": 100, "マイクロ": 10}
A2_K = 4.0
EPS = N.EPS
TP_K, SL_K, END_K = N.TP_K, N.SL_K, N.END_K
PLUS, SPLIT, MINUS, ZERO, FEW = N.PLUS, N.SPLIT, N.MINUS, N.ZERO, N.FEW
RULE_JA = {"M": "朝の向き（9:00〜9:29 の上げ下げの向きにその日ずっと）", "K": "直近30分の向き（入るたびに、30分前より上なら買い・下なら売り）",
           "R": "表裏（入るたびに買いか売りかを表裏で）"}
ORDER_JA = {"mkt": "成行（費用 6円）", "lim": "指値（1呼値有利に置き、さらに1呼値抜けたら約定・手数料 1円）"}
ARM_JA = {"Q1": "朝の向き・成行", "Q2": "直近30分の向き・成行", "Q3": "表裏・指値", "Q4": "朝の向き・指値", "Q5": "直近30分の向き・指値",
          "B": "表裏・成行（基準・9:30から）"}
FIELDS = ("pnl", "n", "tp", "sl", "end", "amb", "pauses", "wait")

TITLES = {q: f"日経225（CFD の1分足）を東京時間 9:30〜15:00 に{ARM_JA[q]}で入る：利確と損切りの幅 50〜300円の25通り"
             f"（すぐ入り直す・2回続けて損切りしたら30分休む・{'費用 6円' if QS[q][1] == 'mkt' else '指値は1呼値抜けで約定・手数料 1円'}／回・"
             f"2021〜2026年・1回だけ）" for q in QS}


def label(tp, sl):
    return W.label(tp, sl)


def jlabel(tp, sl):
    return W.jlabel(tp, sl)


# ════════════════════ 1回の取引 ════════════════════

def scan(o, h, lo, c, start, e, side, tp_w, sl_w):
    """start 本目から先で、基準の値 e から利確（e＋向き×利確）か損切り（e−向き×損切り）に届く所を探す。
    start 本目を含めどの足でも、始値が損切りの外なら始値（窓）・利確の外なら利確の値。同じ足で両方は損切り（悪いほう・決められない印）"""
    n = len(o)
    tp, sl = e + side * tp_w, e - side * sl_w
    if side > 0:
        a_tp, a_sl = h[start:] >= tp - EPS, lo[start:] <= sl + EPS
    else:
        a_tp, a_sl = lo[start:] <= tp + EPS, h[start:] >= sl - EPS
    hit = a_tp | a_sl
    if not hit.any():
        return n - 1, side * (c[n - 1] - e), END_K, False
    k = int(hit.argmax())
    j = start + k
    gap_sl = side * (o[j] - sl) <= EPS
    gap_tp = side * (o[j] - tp) >= -EPS
    if a_sl[k] and (not a_tp[k] or gap_sl):
        return j, side * ((o[j] if gap_sl else sl) - e), SL_K, False
    if a_tp[k] and (not a_sl[k] or gap_tp):
        return j, tp_w, TP_K, False
    return j, -sl_w, SL_K, True


def limit_trade(o, h, lo, c, j, side, tp_w, sl_w):
    """j 本目の足の始値に対して1呼値有利な指値（買いは売り買いの差の下側・売りは上側）を置く。
    約定＝その足の中で値が始値から**さらに1呼値（5円）**逆へ動いたときだけ（買いは 安値 ≤ 始値−5・売りは 高値 ≥ 始値＋5）。順番待ちで約定しない分を悲観的に見る。
    約定したら、利確・損切りは始値 o[j] を基準に NR2 と同じ幅（売り買いの差の半分ずつが、指値の有利さと約定の条件で打ち消し合う形）。
    約定した足の中で損切りの値まで届いていたら、その足で損切り（悪いほう）。約定した足の中の利確は数えない（高値が約定の前かもしれない）。
    → None（この足では約定しない）か (出た足, 点, 出口, 決められない)"""
    n = len(o)
    e = o[j]
    if side > 0:
        if lo[j] > e - TICK + EPS:
            return None
        if lo[j] <= e - sl_w + EPS:
            return j, -sl_w, SL_K, False
    else:
        if h[j] < e + TICK - EPS:
            return None
        if h[j] >= e + sl_w - EPS:
            return j, -sl_w, SL_K, False
    if j + 1 >= n:
        return n - 1, side * (c[n - 1] - e), END_K, False
    return scan(o, h, lo, c, j + 1, e, side, tp_w, sl_w)


# ════════════════════ 1日の表 ════════════════════

def directions(o, c):
    """朝の向き（9:00 の始値 → 9:29 の終値）と、足ごとの直近30分の向き（30本前の始値と比べる・30本目より前は0）"""
    o = np.asarray(o, dtype=float)
    dm = int(np.sign(c[START - 1] - o[0]))
    dk = np.zeros(len(o), dtype=np.int64)
    dk[LOOK:] = np.sign(o[LOOK:] - o[:-LOOK])
    return dm, dk.tolist()


def _next(n, ok):
    """ok[j] が真の最初の j（i 本目から先）。無ければ n"""
    out, nxt = [n] * n, n
    for j in range(n - 1, -1, -1):
        if ok[j]:
            nxt = j
        out[j] = nxt
    return out


def day_tables(o, h, lo, c, v, tp_w, sl_w):
    """その日の、成行（どの足で入っても）と指値（どの足で約定しても）の結果、向き、次に入れる足を先に数えておく"""
    n = len(o)
    MJ, MP, MK, MA, NL = W.day_table(o, h, lo, c, v, tp_w, sl_w)
    LJ, LP, LK, LA, F = ([[0] * n, [0] * n] for _ in range(5))
    for si, side in enumerate((1, -1)):
        for j in range(n):
            x = limit_trade(o, h, lo, c, j, side, tp_w, sl_w)
            if x is None:
                F[si][j] = False
            else:
                F[si][j] = True
                LJ[si][j], LP[si][j], LK[si][j], LA[si][j] = x
    dm, dk = directions(o, c)
    live = [NL[j] == j for j in range(n)]
    return {"n": n, "MJ": MJ, "MP": MP, "MK": MK, "MA": MA, "NL": NL,
            "LJ": LJ, "LP": LP, "LK": LK, "LA": LA,
            "NF": [_next(n, F[0]), _next(n, F[1])],
            "NK": _next(n, [live[j] and dk[j] != 0 for j in range(n)]),
            "NFK": _next(n, [dk[j] != 0 and F[0 if dk[j] > 0 else 1][j] for j in range(n)]),
            "dm": dm, "dk": dk}


def day_run(T, rule, order, sides=None, keep=False, start=None):
    """1日の流れ（9:30 から）：向きの決まり rule（M・K・R）と注文 order（mkt・lim）で入る → 出たら次の足からすぐ入り直す
    （指値は1分ごとに置き直す）→ 損切りが2回続いたら30本休む → 14:59 の足の終値で手じまう。→ (1日の記録, 取引の並び)"""
    n = T["n"]
    i = START if start is None else start
    k = streak = 0
    r = dict.fromkeys(FIELDS, 0)
    r["pnl"] = 0.0
    tr = []
    mkt = order == "mkt"
    J, P, K, A = (T["MJ"], T["MP"], T["MK"], T["MA"]) if mkt else (T["LJ"], T["LP"], T["LK"], T["LA"])
    NL, NF, NK, NFK, dk, dm = T["NL"], T["NF"], T["NK"], T["NFK"], T["dk"], T["dm"]
    while i < n:
        if rule == "R":
            s = sides[k]
            k += 1
            j = NL[i] if mkt else NF[0 if s > 0 else 1][i]
        elif rule == "M":
            s = dm
            if s == 0:
                break
            j = NL[i] if mkt else NF[0 if s > 0 else 1][i]
        else:
            j = NK[i] if mkt else NFK[i]
            s = dk[j] if j < n else 0
        if j >= n:
            break
        si = 0 if s > 0 else 1
        x, p, kind, amb = J[si][j], P[si][j], K[si][j], A[si][j]
        r["pnl"] += p
        r["n"] += 1
        r["amb"] += int(amb)
        r["wait"] += j - i
        if keep:
            tr.append((j, x, s, p, kind))
        if kind == END_K:
            r["end"] += 1
            break
        i = x + 1
        if kind == TP_K:
            r["tp"] += 1
            streak = 0
        else:
            r["sl"] += 1
            streak += 1
            if streak >= N.PAUSE_AFTER:
                streak = 0
                if i < n:
                    r["pauses"] += 1
                i += N.PAUSE_MIN
    return r, tr


# ════════════════════ 1つの幅を数える ════════════════════

DET = ("Q1", "Q2", "Q4", "Q5")     # 向きが決まっている腕（取引の並びを点検に通す）
RND = ("Q3", "B")                  # 表裏の腕（200通りの平均）


def arm_rule(a):
    return BASE if a == "B" else QS[a]


def simulate_combo(B, use, tp, sl, n_seeds=N_SEEDS, keep=True, log=None):
    nd = len(use)
    arms = {a: {f: np.zeros(nd) for f in FIELDS} for a in DET + RND}
    trades = {a: [] for a in DET}
    seed_net = {a: np.zeros(n_seeds) for a in RND}
    tables = []
    for di, kk in enumerate(use):
        T = day_tables(B["o"][kk], B["h"][kk], B["l"][kk], B["c"][kk], B["v"][kk], tp, sl)
        tables.append(T)
        for a in DET:
            rule, order = arm_rule(a)
            r, tr = day_run(T, rule, order, keep=keep)
            for f in FIELDS:
                arms[a][f][di] = r[f]
            if keep:
                trades[a] += [(di, *x) for x in tr]
    for s in range(n_seeds):
        rng = np.random.default_rng([SEED, s])
        for di in range(nd):
            sides = (rng.integers(0, 2, N.N_MIN + 1) * 2 - 1).tolist()
            for a in RND:
                rule, order = arm_rule(a)
                r, _ = day_run(tables[di], rule, order, sides=sides)
                for f in FIELDS:
                    arms[a][f][di] += r[f] / n_seeds
                seed_net[a][s] += r["pnl"] - cost_of(a) * r["n"]
    return {"arms": arms, "trades": trades, "seed_net": seed_net}


def cost_of(a):
    return COST_MKT if arm_rule(a)[1] == "mkt" else COST_LIM


# ════════════════════ 幅と判定 ════════════════════

def per_trade(pnl, n, cost):
    tot = float(np.sum(n))
    return (float(np.sum(pnl)) - cost * tot) / tot if tot > 0 else float("nan")


def intervals(tests, nd, alpha=ALPHA, n_boot=N_BOOT, seed=SEED, chunk=2000):
    """日を引き直す（どの問いも同じ引き直しを使う）。tests＝[(日ごとの損益, 日ごとの回数, 費用)] → [(下, 上)]。5日未満は (None, None)"""
    if nd < 5:
        return [(None, None)] * len(tests)
    rng = np.random.default_rng(seed)
    sims = [[] for _ in tests]
    done = 0
    while done < n_boot:
        m = min(chunk, n_boot - done)
        idx = rng.integers(0, nd, (m, nd))
        for t, (pnl, n, cost) in enumerate(tests):
            sp, sn = pnl[idx].sum(axis=1), n[idx].sum(axis=1)
            with np.errstate(invalid="ignore", divide="ignore"):
                sims[t].append((sp - cost * sn) / sn)
        done += m
    out = []
    for s in sims:
        x = np.concatenate(s)
        x = x[np.isfinite(x)]
        if not len(x):
            out.append((None, None))
            continue
        lo, hi = np.percentile(x, [100 * alpha / 2, 100 * (1 - alpha / 2)])
        out.append((float(lo), float(hi)))
    return out


def question(arm, cost, lohi):
    pnl, n = arm["pnl"], arm["n"]
    half = len(pnl) // 2
    lo, hi = lohi
    q = {"days": len(pnl), "n": float(np.sum(n)), "value": per_trade(pnl, n, cost), "lo": lo, "hi": hi, "cost": cost,
         "gross": per_trade(pnl, n, 0.0), "early": per_trade(pnl[:half], n[:half], cost), "late": per_trade(pnl[half:], n[half:], cost)}
    if q["n"] < MIN_TRADES or lo is None:
        q["summary"] = FEW
    elif lo > 0:
        q["summary"] = PLUS if q["early"] > 0 and q["late"] > 0 else SPLIT
    elif hi < 0:
        q["summary"] = MINUS
    else:
        q["summary"] = ZERO
    return q


def shares(a):
    n = float(np.sum(a["n"]))
    if n <= 0:
        return {"per_day": 0.0}
    tp, sl, end = (float(np.sum(a[k])) for k in ("tp", "sl", "end"))
    return {"per_day": n / len(a["n"]), "tp": tp / n, "sl": sl / n, "end": end / n,
            "tp_of_decided": tp / (tp + sl) if tp + sl > 0 else None, "amb": float(np.sum(a["amb"])) / n,
            "wait": float(np.sum(a["wait"])) / n}


def combo_read(B, use, tp, sl, sim):
    arms = sim["arms"]
    years = np.array([int(B["dates"][k] // 10000) for k in use])
    out = {"tp": tp, "sl": sl, "theory_tp_share": sl / (tp + sl), "arms": {}}
    for a in DET + RND:
        x, c = arms[a], cost_of(a)
        out["arms"][a] = {"shares": shares(x), "gross": per_trade(x["pnl"], x["n"], 0.0),
                          "net": per_trade(x["pnl"], x["n"], c),
                          "cost": {f"{cc:g}": per_trade(x["pnl"], x["n"], cc) for cc in COST_READ},
                          "day_net": float(np.mean(x["pnl"] - c * x["n"])),
                          "years": {str(y): per_trade(x["pnl"][years == y], x["n"][years == y], c)
                                    for y in sorted(set(years.tolist()))}}
    for a in RND:
        sn = sim["seed_net"][a]
        out["arms"][a]["seeds_plus"] = float(np.mean(sn > 0))
    return out


def audit_rows(B, use, tp, sl, trades):
    rows, nd = [], len(use)
    for a, tr in trades.items():
        sym = f"JPN225-{a}-{label(tp, sl)}"
        c = cost_of(a)
        for di, j, x, s, p, kind in tr:
            d = N.to_date(B["dates"][use[di]])
            e = float(B["o"][use[di]][j])
            t0 = dt.datetime(d.year, d.month, d.day, 9, 0)
            ent = (t0 + dt.timedelta(minutes=j)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
            ext = (t0 + dt.timedelta(minutes=x + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
            gross, cost = round(p / e * 100, 6), round(c / e * 100, 6)
            rows.append({"study": CID, "market": "index", "symbol": sym, "side": s, "signal_time": ent,
                         "entry_time": ent, "exit_time": ext, "entry_price": e, "exit_price": round(e + s * p, 3),
                         "stop_price": round(e - s * sl, 3), "unit": "pct", "gross": gross, "cost": cost,
                         "net": round(gross - cost, 6), "r": round((p - c) / sl, 4),
                         "exit_reason": ("TP", "SL", "END")[kind], "period": "前半" if di < nd // 2 else "後半"})
    return rows


def one_at_a_time_ok(tr):
    last = {}
    for di, j, x, s, p, kind in tr:
        if di in last and j <= last[di]:
            return False
        last[di] = x
    return True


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


def check_counts(B, use, log=print):
    """件数だけ（損益は出さない）：腕と幅ごとの回数（年ごと）・A2 の形の回数・1度に1つ・指値が約定するまで待った足の平均・朝の向きの日数"""
    years = [int(B["dates"][k] // 10000) for k in use]
    dms = {1: 0, -1: 0, 0: 0}
    for k in use:
        dms[directions(B["o"][k], B["c"][k])[0]] += 1
    out = {"morning_dir_days": {"買い": dms[1], "売り": dms[-1], "なし": dms[0]}, "combos": {}}
    for tp, sl in COMBOS:
        sim = simulate_combo(B, use, tp, sl, n_seeds=1)
        cc = {}
        for a in DET:
            tr = sim["trades"][a]
            per_year = {}
            for di, *_ in tr:
                per_year[str(years[di])] = per_year.get(str(years[di]), 0) + 1
            a2 = sum(1 for _, _, _, _, p, kind in tr if (p - cost_of(a)) / sl < -A2_K)
            cc[a] = {"trades": len(tr), "per_year": per_year, "a2_shape": a2, "one_at_a_time": one_at_a_time_ok(tr),
                     "wait": shares(sim["arms"][a]).get("wait")}
        cc["Q3"] = {"trades_seed0": int(np.sum(sim["arms"]["Q3"]["n"])), "wait": shares(sim["arms"]["Q3"]).get("wait")}
        out["combos"][label(tp, sl)] = cc
        log(f"  {label(tp, sl)}：" + "・".join(f"{a} {cc[a]['trades']}" for a in DET))
    return out


def evaluate(mode, B, tse, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, n_seeds=N_SEEDS, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("verdicts"):
        raise SystemExit("🚨 もう判定した（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    base = {"kind": "backtest", "unit": "R", "unit_note": "1R＝50円（NR1・NR2 と同じ物差し）。表の中は円（日経225 の点）",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{N.FIRST}〜{N.LAST} の東証の日（^N225 の日足がある日）・日本時間 9:30〜14:59 に入る（向きは 9:00 から見る）",
            "titles": dict(TITLES), "widths": list(WIDTHS)}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    if mode == "check":
        base.update(stage="checked", counts=N.counts_of(B, use, info), check=check_counts(B, use, log))
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    base["counts"] = N.counts_of(B, use, info)
    if info["missing_ratio"] is not None and info["missing_ratio"] > N.MAX_MISSING:
        base.update(stage="stopped_data", note=f"足りない日が {info['missing_ratio']:.1%}＞{N.MAX_MISSING:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    reads, rows, tests, keys = {}, [], [], []
    for tp, sl in COMBOS:
        sim = simulate_combo(B, use, tp, sl, n_seeds=n_seeds)
        for a in DET:
            if not one_at_a_time_ok(sim["trades"][a]):
                raise SystemExit(f"🚨 {a} {label(tp, sl)}：1度に1つの作りが崩れている（道具の誤り）")
        rows += audit_rows(B, use, tp, sl, sim["trades"])
        reads[label(tp, sl)] = combo_read(B, use, tp, sl, sim)
        for q in QS:
            tests.append((sim["arms"][q]["pnl"].copy(), sim["arms"][q]["n"].copy(), cost_of(q)))
            keys.append((q, label(tp, sl)))
        log(f"  {label(tp, sl)} 数えた")
    import result_audit as RA
    ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=info["missing_ratio"])
    try:
        aud = RA.gate(rows, ctx, CID, root=root, waivers=waivers)
    except RA.AuditError as e:
        base.update(stage="audit_stopped", note=str(e))
        write(base, out_json, out_md)
        return base
    del rows
    lohis = intervals(tests, len(use))
    qres = {q: {} for q in QS}
    for (q, name), (pnl, n, cost), lohi in zip(keys, tests, lohis):
        qres[q][name] = question({"pnl": pnl, "n": n}, cost, lohi)
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result={"questions": qres, "read": reads})
    today = now.date().isoformat()
    base["verdicts"] = {q: summary_verdict(qres[q], reads, q, today) for q in QS}
    write(base, out_json, out_md)
    return base


def summary_verdict(qs, reads, q, today):
    plus = [name for name, x in qs.items() if x["summary"] == PLUS]
    best = max(qs, key=lambda k: qs[k]["lo"] if qs[k]["lo"] is not None else -math.inf)
    b = qs[best]
    words = {}
    for x in qs.values():
        words[x["summary"]] = words.get(x["summary"], 0) + 1
    tally = "・".join(f"{w} {n}" for w, n in words.items())
    head = f"✅ {'・'.join(plus)} が費用後プラス" if plus else f"✕ {len(qs)}通りとも費用後プラスにならない"
    tp, sl = reads[best]["tp"], reads[best]["sl"]
    return {"status": "plus" if plus else "stop", "decided_on": today, "n": int(b["n"]),
            "mean": b["value"] / UNIT, "lo": None if b["lo"] is None else b["lo"] / UNIT,
            "hi": None if b["hi"] is None else b["hi"] / UNIT,
            "reason": f"{head}（{tally}・いちばん良い幅＝{jlabel(tp, sl)} 費用後 {b['value']:+.1f}円／回〔99.96％の幅 "
                      f"{_f(b['lo'])}〜{_f(b['hi'])}円〕・費用前 {b['gross']:+.1f}円／回・過去のデータで1回だけ・費用 {b['cost']:g}円／回・"
                      f"数字は 1R＝50円）"}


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


MARK = {PLUS: "✅", SPLIT: "△", MINUS: "✕", ZERO: "・", FEW: "少"}


def _grid(fn, fmt):
    L = ["| 利確＼損切り | " + " | ".join(f"{int(s)}円" for s in WIDTHS) + " |", "|---|" + "---:|" * len(WIDTHS)]
    for tp in WIDTHS:
        L.append(f"| **{int(tp)}円** | " + " | ".join(fmt(fn(label(tp, sl))) for sl in WIDTHS) + " |")
    return L


def render_md(d):
    L = [f"# {CID} 日経225で「入る理由を足す」と「費用を下げる（指値）」を試す（NR1・NR2 の続き）", "",
         f"更新: {d['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「NR3」・道具の指紋 `{d['code_sha256'][:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         "決まり：9:30 から、向きの決まりと注文の出し方で入る → 利確か損切りで出たら次の足からすぐ入り直す → 損切りが2回続いたら30分休む → "
         "14:59 の足の終値で手じまう。利確と損切りの幅は NR2 と同じ 50〜300円の25通り。", "",
         "- 向き：**朝の向き**＝9:00 の始値から 9:29 の終値の上げ下げの向きに、その日ずっと／**直近30分の向き**＝入るたびに、今の足の始値が30本前より上なら買い・下なら売り／**表裏**＝入るたびに表裏",
         "- 注文：**成行**＝その足の始値で入る・費用 6円（NR2 と同じ）／**指値**＝1分ごとに始値の1呼値有利な所に置き直し、値がさらに1呼値（5円）逆へ動いたときだけ約定・手数料 1円"
         "（約定した足の中の利確は数えず、その足で損切りの値まで届いていれば損切り）", ""]
    c = d.get("counts") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（期間の始まり {c.get('start')}・東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}"
              f"＝{_pc(c.get('missing_ratio'), 2)}）", ""]
    if d.get("stage") == "checked" and d.get("check"):
        ch = d["check"]
        L += [f"- 朝の向きの日数：{ch['morning_dir_days']}", "",
              "| 幅 | Q1 朝・成行 | Q2 直近・成行 | Q4 朝・指値 | Q5 直近・指値 | Q3 表裏・指値（1通り目） | 指値の待ち（Q4／Q5・分） | A2 の形 | 1度に1つ |",
              "|---|---:|---:|---:|---:|---:|---|---:|---|"]
        for tp, sl in COMBOS:
            cc = ch["combos"][label(tp, sl)]
            L.append(f"| {jlabel(tp, sl)} | {cc['Q1']['trades']:,} | {cc['Q2']['trades']:,} | {cc['Q4']['trades']:,} | {cc['Q5']['trades']:,} "
                     f"| {cc['Q3']['trades_seed0']:,} | {cc['Q4']['wait'] or 0:.1f}／{cc['Q5']['wait'] or 0:.1f} "
                     f"| {sum(cc[a]['a2_shape'] for a in DET)} | {'○' if all(cc[a]['one_at_a_time'] for a in DET) else '✕'} |")
        L += ["", "（check＝件数だけ。損益は run で1回だけ数える）"]
    if d.get("stage") in ("stopped_data", "audit_stopped"):
        L += [f"## 止まった：{d.get('note')}"]
    if d.get("stage") == "done":
        Q, R = d["result"]["questions"], d["result"]["read"]
        L += [f"## 判定（1回だけ・99.96％の幅＝日を引き直す {N_BOOT:,}回・5つの問い×25通り＝125 で割った）", "",
              f"点検の指紋 `{d.get('audit_fingerprint')}`・点検の印 {d.get('audit_flags')}。数字は円（日経225 の点）＝ミニ1枚で×100・マイクロ1枚で×10。", ""]
        for q in QS:
            L.append(f"- **{q} {ARM_JA[q]}**：{d['verdicts'][q]['reason']}")
        L += ["", "### 費用後の1回あたり（円）と判定の印（✅ プラス・△ 前半後半で違う・✕ マイナス・・ 0と区別できない）"]
        for q in QS:
            L += ["", f"**{q} {ARM_JA[q]}**（費用 {Q[q][next(iter(Q[q]))]['cost']:g}円）", ""]
            L += _grid(lambda nm, q=q: Q[q][nm], lambda x: f"{_f(x['value'], 1)} {MARK.get(x['summary'], '')}")
        L += ["", "### 入る理由は効いたか（読むだけ）：費用前の1回あたり（円）＝癖が無ければ成行は 0・指値は −5", ""]
        for a in ("B", "Q1", "Q2", "Q3", "Q4", "Q5"):
            L += ["", f"**{ARM_JA[a]}**", ""]
            L += _grid(lambda nm, a=a: R[nm]["arms"][a]["gross"], lambda v: _f(v, 2))
        L += ["", "### ミニ1枚の1日（費用後・読むだけ）", ""]
        for a in ("Q1", "Q2", "Q3", "Q4", "Q5"):
            L += ["", f"**{ARM_JA[a]}**", ""]
            L += _grid(lambda nm, a=a: R[nm]["arms"][a]["day_net"], _yen)
        L += ["", "### 幅ごとの中身（読むだけ）", "",
              "| 幅 | 腕 | 1日の回数 | 利確の割合（理屈） | 15時 | 同じ足で両方 | 指値の待ち（分） | 費用0円 | 費用1円 | 費用6円 | 費用11円 | 表裏の並びがプラスの割合 |",
              "|---|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for tp, sl in COMBOS:
            x = R[label(tp, sl)]
            for a in ("B", "Q1", "Q2", "Q3", "Q4", "Q5"):
                y = x["arms"][a]
                sh = y["shares"]
                L.append(f"| {jlabel(tp, sl)} | {ARM_JA[a]} | {sh.get('per_day', 0):.1f} | {_pc(sh.get('tp_of_decided'))}（{_pc(x['theory_tp_share'])}） "
                         f"| {_pc(sh.get('end'))} | {_pc(sh.get('amb'), 2)} | {sh.get('wait', 0) or 0:.1f} "
                         + " | ".join(f"{_f(y['cost'][f'{cc:g}'], 2)}" for cc in COST_READ)
                         + f" | {_pc(y.get('seeds_plus')) if 'seeds_plus' in y else '—'} |")
        ys = sorted(next(iter(R.values()))["arms"]["Q1"]["years"])
        L += ["", "### 年ごと：各問いのいちばん良い幅の費用後の1回あたり（円）", "", "| 問い | 幅 | " + " | ".join(ys) + " |",
              "|---|---|" + "---:|" * len(ys)]
        for q in QS:
            best = max(Q[q], key=lambda k: Q[q][k]["lo"] if Q[q][k]["lo"] is not None else -math.inf)
            yy = R[best]["arms"][q]["years"]
            L.append(f"| {q} {ARM_JA[q]} | {jlabel(R[best]['tp'], R[best]['sl'])} | " + " | ".join(_f(yy.get(y), 1) for y in ys) + " |")
        L += ["", "## 注意", "",
              "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。指値の約定は値の動きから決めた（板の順番は見えない＝さらに1呼値抜けたときだけ約定と、悲観的に置いた）",
              "- 指値の手数料 1円は先物ミニの目安。成行の費用 6円も同じ（売り買いの差1呼値＋手数料）",
              "- 1分の中の動きの順は分からない＝同じ足で利確と損切りの両方に届いたら損切り（悪いほう）",
              "- 125の問いを見比べると偶然よく見えるものが出やすい（だから幅を 0.05÷125 で広げた）。✅ があっても前向きで確かめるまでは使わない",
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
    d = evaluate(a.mode, B, N.tse_days(), waivers=w, log=lambda s: print(s, flush=True))
    c = d.get("counts") or {}
    print(f"{CID} {d.get('stage')}：日 {c.get('days')}・足りない {c.get('missing_ratio')}")
    if d.get("stage") == "done":
        for q in QS:
            print(f"{q}：{d['verdicts'][q]['reason']}")
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
