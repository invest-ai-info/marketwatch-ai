# -*- coding: utf-8 -*-
"""NR2 日経225にでたらめに入る（NR1 の続き）：利確と損切りの幅を 50・100・150・200・300円の25通りに変えて数える（東京時間だけ・1分足・1回だけ）。

2026-12-07 登録・オーナー「利確と損切りの幅を変えて検証をしてください」（NR1＝利確100円・損切り50円 の答え「✕ 費用後マイナス」を受けて）。
PILLAR_PREREG.md「NR2」（テクニカルの区切りの例外＝オーナーが頼んだ）。

値段・数える日・入る足（値が動いた足だけ）・すぐ入り直す・2回続けて損切りしたら30分休む・15時の手じまい・費用は
NR1（nikkei_random_lab.py・追記①②のあと）とまったく同じで、**利確と損切りの幅だけ**を変える。NR1 の部品（データの読み込み・日の選び方・
1日の流れ run_day）をそのまま使う＝道具の指紋は2つのファイルを合わせて取る（NR1 のファイルが変われば NR2 も数えない）。
⚠️ 出力（nikkei-width-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-width-lab.yml から・手動）:
  python nikkei_width_lab.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_width_lab.py run --bars nkr-bars [--waive A6=理由]   1回だけ数えて判定（同じ道具の check のあと）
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

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "nikkei-width-lab.json", "nikkei-width-lab.md"
CODE_FILES = ("nikkei_width_lab.py", "nikkei_random_lab.py")

CID = "NR2"
WIDTHS = (50.0, 100.0, 150.0, 200.0, 300.0)      # 利確・損切りの幅（円＝日経225 の点）
COMBOS = tuple((tp, sl) for tp in WIDTHS for sl in WIDTHS)   # 25通り（利確 × 損切り）
COST = 6.0                        # 1回（入って出る）の費用＝NR1 と同じ（ミニの売り買いの差1呼値 5円＋手数料 約1円）
COST_READ = (0.0, 6.0, 11.0)      # 読むだけ：費用なし・主・損切りの滑り1呼値（5円）を足す
N_SEEDS = 200                     # でたらめの向きの並びの数（日ごとに平均する）
SEED = 20261207                   # NR1 と同じ＝利確100円・損切り50円の升は NR1 の Q1・Q2 と同じ数字になるはず（道具の確かめ）
N_BOOT = 20000
N_Q = 2 * len(COMBOS)             # 25通り × 2つの問い（いつも買い・表裏）＝50
ALPHA = 0.05 / N_Q                # 99.9％ の幅
MIN_TRADES = 100
UNIT = 50.0                       # 判定の数字の物差し：1R＝50円（NR1 と同じ・幅が違っても共通）
YEN = {"ミニ": 100, "マイクロ": 10}   # 1点あたりの円（1枚）
A2_K = 4.0                        # result_audit の index の A2（r < −4）＝check で形だけ数える
EPS = N.EPS
PLUS, SPLIT, MINUS, ZERO, FEW = N.PLUS, N.SPLIT, N.MINUS, N.ZERO, N.FEW

TITLES = {"Q1": "日経225（CFD の1分足）を東京時間 9:00〜15:00 にいつも買い：利確と損切りの幅を 50・100・150・200・300円の25通りに変える"
                "（すぐ入り直す・2回続けて損切りしたら30分休む・費用 6円／回・2021〜2026年・1回だけ）",
          "Q2": "日経225（CFD の1分足）を東京時間 9:00〜15:00 に買いか売りかを表裏で決めて入る：利確と損切りの幅を 50・100・150・200・300円の"
                "25通りに変える（すぐ入り直す・2回続けて損切りしたら30分休む・費用 6円／回・2021〜2026年・1回だけ）"}


def label(tp, sl):
    return f"T{int(tp)}S{int(sl)}"


def jlabel(tp, sl):
    return f"利確{int(tp)}・損切り{int(sl)}"


# ════════════════════ 1回の取引（幅を引数に） ════════════════════

def trade(o, h, lo, c, i, side, tp_w, sl_w):
    """nikkei_random_lab.trade と同じ決まりで、利確・損切りの幅だけを引数にした形（利確100円・損切り50円なら同じ答え＝テストで確かめる）"""
    n = len(o)
    e = o[i]
    tp, sl = e + side * tp_w, e - side * sl_w
    if side > 0:
        a_tp, a_sl = h[i:] >= tp - EPS, lo[i:] <= sl + EPS
    else:
        a_tp, a_sl = lo[i:] <= tp + EPS, h[i:] >= sl - EPS
    hit = a_tp | a_sl
    if not hit.any():
        return n - 1, side * (c[n - 1] - e), N.END_K, False
    k = int(hit.argmax())
    j = i + k
    gap_sl = k > 0 and side * (o[j] - sl) <= EPS
    gap_tp = k > 0 and side * (o[j] - tp) >= -EPS
    if a_sl[k] and (not a_tp[k] or gap_sl):
        return j, side * ((o[j] if gap_sl else sl) - e), N.SL_K, False
    if a_tp[k] and (not a_sl[k] or gap_tp):
        return j, tp_w, N.TP_K, False
    return j, -sl_w, N.SL_K, True


def day_table(o, h, lo, c, v, tp_w, sl_w):
    """その日のどの足で入っても、買い・売りそれぞれの結果を先に数えておく（形は nikkei_random_lab.day_table と同じ＝run_day にそのまま渡せる）"""
    n = len(o)
    J = np.zeros((2, n), dtype=np.int64)
    P = np.zeros((2, n))
    K = np.zeros((2, n), dtype=np.int64)
    A = np.zeros((2, n), dtype=bool)
    for si, side in enumerate((1, -1)):
        for i in range(n):
            J[si, i], P[si, i], K[si, i], A[si, i] = trade(o, h, lo, c, i, side, tp_w, sl_w)
    return J.tolist(), P.tolist(), K.tolist(), A.tolist(), N.next_live(h, lo, v)


def optimistic(tab, tp_w):
    """同じ足で利確と損切りの両方に届いた所を利確と読む表（読むだけ・良いほうの上限）"""
    J, P, K, A, NL = tab
    P2 = [[tp_w if a else p for p, a in zip(pr, ar)] for pr, ar in zip(P, A)]
    K2 = [[N.TP_K if a else k for k, a in zip(kr, ar)] for kr, ar in zip(K, A)]
    return J, P2, K2, A, NL


# ════════════════════ 1つの幅を数える ════════════════════

def combo_tables(B, use, tp, sl):
    return [day_table(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k], tp, sl) for k in use]


def long_trades(tables):
    """Q1（いつも買い・休みあり）の取引 (日の番号, 入った足, 出た足, 向き, 点, 出口)"""
    ones, out = [1] * (N.N_MIN + 1), []
    for di, tab in enumerate(tables):
        _, tr = N.run_day(tab, ones, True, False, keep=True)
        out += [(di, *t) for t in tr]
    return out


def simulate_combo(B, use, tp, sl, n_seeds=N_SEEDS, tables=None):
    """→ 腕ごとの日ごとの記録（L＝Q1・R＝Q2・L0・S・Lopt＝読むだけ）・Q1 の取引・表裏の並びごとの費用後の合計"""
    nd = len(use)
    arms = {a: {f: np.zeros(nd) for f in N.FIELDS} for a in ("L", "L0", "S", "Lopt", "R")}
    ones, minus = [1] * (N.N_MIN + 1), [-1] * (N.N_MIN + 1)
    tables = tables if tables is not None else combo_tables(B, use, tp, sl)
    trades = []
    for di, tab in enumerate(tables):
        for a, t, sides, pause in (("L", tab, ones, True), ("L0", tab, ones, False), ("S", tab, minus, True),
                                   ("Lopt", optimistic(tab, tp), ones, True)):
            r, tr = N.run_day(t, sides, pause, False, keep=(a == "L"))
            for f in N.FIELDS:
                arms[a][f][di] = r[f]
            if a == "L":
                trades += [(di, *x) for x in tr]
    seed_net = np.zeros(n_seeds)
    for s in range(n_seeds):
        rng = np.random.default_rng([SEED, s])          # NR1 と同じ並び（日の順に引く）
        for di in range(nd):
            sides = (rng.integers(0, 2, N.N_MIN + 1) * 2 - 1).tolist()
            r, _ = N.run_day(tables[di], sides, True)
            for f in N.FIELDS:
                arms["R"][f][di] += r[f] / n_seeds
            seed_net[s] += r["pnl"] - COST * r["n"]
    return {"arms": arms, "trades": trades, "seed_net": seed_net}


# ════════════════════ 幅と判定 ════════════════════

def per_trade(pnl, n, cost=COST):
    """日ごとの損益（点・費用前）と回数 → 1回あたりの費用後（円＝点）"""
    tot = float(np.sum(n))
    return (float(np.sum(pnl)) - cost * tot) / tot if tot > 0 else float("nan")


def question(arm):
    """1つの幅の Q1・Q2：費用後の1回あたりの平均（円）と 99.9% の幅・前半／後半・まとめ"""
    pnl, n = arm["pnl"], arm["n"]
    nd = len(pnl)
    half = nd // 2
    lo, hi = N.interval(lambda k: per_trade(pnl[k], n[k]), nd, alpha=ALPHA, n_boot=N_BOOT, seed=SEED)
    q = {"days": nd, "n": float(np.sum(n)), "value": per_trade(pnl, n), "lo": lo, "hi": hi,
         "gross": per_trade(pnl, n, 0.0), "early": per_trade(pnl[:half], n[:half]), "late": per_trade(pnl[half:], n[half:])}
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
        return {}
    tp, sl, end = (float(np.sum(a[k])) for k in ("tp", "sl", "end"))
    return {"per_day": n / len(a["n"]), "tp": tp / n, "sl": sl / n, "end": end / n,
            "tp_of_decided": tp / (tp + sl) if tp + sl > 0 else None, "amb": float(np.sum(a["amb"])) / n,
            "pauses_per_day": float(np.mean(a["pauses"]))}


def path_stats(net_day_points):
    x = np.asarray(net_day_points, float)
    if not len(x):
        return {}
    cum = np.cumsum(x)
    dd = float(np.max(np.maximum.accumulate(np.r_[0.0, cum])[1:] - cum))
    return {"total": float(cum[-1]), "max_drawdown": dd, "worst_day": float(x.min()), "losing_day_share": float(np.mean(x < 0))}


def combo_result(B, use, tp, sl, sim):
    arms = sim["arms"]
    years = np.array([int(B["dates"][k] // 10000) for k in use])
    L, R = arms["L"], arms["R"]
    by_year = {}
    for y in sorted(set(years.tolist())):
        m = years == y
        by_year[str(y)] = {a: {"per_day": float(np.mean(arms[a]["n"][m])),
                               "net": per_trade(arms[a]["pnl"][m], arms[a]["n"][m]),
                               "gross": per_trade(arms[a]["pnl"][m], arms[a]["n"][m], 0.0)} for a in ("L", "R")}
    sn = sim["seed_net"]
    return {
        "tp": tp, "sl": sl, "theory_tp_share": sl / (tp + sl),
        "Q1": question(L), "Q2": question(R),
        "read": {
            "shares": {a: shares(arms[a]) for a in ("L", "R", "L0", "S", "Lopt")},
            "net": {a: per_trade(arms[a]["pnl"], arms[a]["n"]) for a in ("L0", "S", "Lopt")},
            "cost": {f"{c:g}": {"L": per_trade(L["pnl"], L["n"], c), "R": per_trade(R["pnl"], R["n"], c)} for c in COST_READ},
            "day_net": {a: float(np.mean(arms[a]["pnl"] - COST * arms[a]["n"])) for a in ("L", "R")},
            "path_L": path_stats(L["pnl"] - COST * L["n"]),
            "seeds_R": {"plus_share": float(np.mean(sn > 0)), "median": float(np.median(sn)),
                        "p5": float(np.percentile(sn, 5)), "p95": float(np.percentile(sn, 95))},
            "years": by_year,
        },
    }


def audit_rows(B, use, tp, sl, trades):
    """Q1（いつも買い・休みあり）の取引を共通の形に。幅ごとに銘柄の名前を変える（同じ時刻に25通りが重なるため）"""
    rows, nd = [], len(use)
    sym = f"JPN225-{label(tp, sl)}"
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


def one_at_a_time_ok(trades):
    """1つの幅の中で、前の取引が出る前に次に入っていないか（道具の作りの確かめ）"""
    last = {}
    for di, i, j, s, p, kind in trades:
        if di in last and i <= last[di]:
            return False
        last[di] = j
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
    """幅ごとの件数だけ（損益は出さない）：Q1 の回数（年ごと）・同じ足で両方に届いた回数・窓の損切りの回数・A2 の形（4R より悪い）の回数"""
    years = [int(B["dates"][k] // 10000) for k in use]
    out = {}
    for tp, sl in COMBOS:
        tr = long_trades(combo_tables(B, use, tp, sl))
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
                              "one_at_a_time": one_at_a_time_ok(tr)}
        log(f"  {label(tp, sl)}：{len(tr)} 回")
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
    base = {"kind": "backtest", "unit": "R", "unit_note": "1R＝50円（NR1 と同じ物差し・幅が違っても共通）。表の中は円（日経225 の点）",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{N.FIRST}〜{N.LAST} の東証の日（^N225 の日足がある日）・日本時間 9:00〜14:59 の1分足",
            "titles": dict(TITLES), "widths": list(WIDTHS)}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    if mode == "check":
        base.update(stage="checked", counts=N.counts_of(B, use, info), combos=check_counts(B, use, log))
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    base["counts"] = N.counts_of(B, use, info)
    if info["missing_ratio"] is not None and info["missing_ratio"] > N.MAX_MISSING:
        base.update(stage="stopped_data", note=f"足りない日が {info['missing_ratio']:.1%}＞{N.MAX_MISSING:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    combos, rows = {}, []
    for tp, sl in COMBOS:
        sim = simulate_combo(B, use, tp, sl, n_seeds=n_seeds)
        if not one_at_a_time_ok(sim["trades"]):
            raise SystemExit(f"🚨 {label(tp, sl)}：1度に1つの作りが崩れている（道具の誤り）")
        rows += audit_rows(B, use, tp, sl, sim["trades"])
        combos[label(tp, sl)] = combo_result(B, use, tp, sl, sim)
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
    """25通りのまとめ：どれかが ✅ なら plus（前向きの登録をオーナーに諮る）。数字はいちばん良い幅（幅の下の端が最も高い）"""
    qs = {name: c[qk] for name, c in combos.items()}
    plus = [name for name, q in qs.items() if q["summary"] == PLUS]
    best = max(qs, key=lambda k: qs[k]["lo"] if qs[k]["lo"] is not None else -math.inf)
    b = qs[best]
    words = {}
    for q in qs.values():
        words[q["summary"]] = words.get(q["summary"], 0) + 1
    tally = "・".join(f"{w} {n}" for w, n in words.items())
    head = f"✅ {'・'.join(plus)} が費用後プラス" if plus else f"✕ {len(qs)}通りとも費用後プラスにならない"
    tp, sl = combos[best]["tp"], combos[best]["sl"]
    return {"status": "plus" if plus else "stop", "decided_on": today, "n": int(b["n"]),
            "mean": b["value"] / UNIT, "lo": None if b["lo"] is None else b["lo"] / UNIT,
            "hi": None if b["hi"] is None else b["hi"] / UNIT,
            "reason": f"{head}（{tally}・いちばん良い幅＝{jlabel(tp, sl)} 費用後 {b['value']:+.1f}円／回〔99.9％の幅 "
                      f"{_f(b['lo'])}〜{_f(b['hi'])}円〕・費用前 {b['gross']:+.1f}円／回・過去のデータで1回だけ・費用 {COST:g}円／回・"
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


def _grid(combos, fn, fmt):
    L = ["| 利確＼損切り | " + " | ".join(f"{int(s)}円" for s in WIDTHS) + " |", "|---|" + "---:|" * len(WIDTHS)]
    for tp in WIDTHS:
        L.append(f"| **{int(tp)}円** | " + " | ".join(fmt(fn(combos[label(tp, sl)])) for sl in WIDTHS) + " |")
    return L


def render_md(d):
    L = [f"# {CID} 日経225にでたらめに入る：利確と損切りの幅を25通りに変える（NR1 の続き）", "",
         f"更新: {d['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「NR2」・道具の指紋 `{d['code_sha256'][:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         "決まり：毎朝 9:00 から、値が動いた足の始値で入る → 利確か損切りで出たら次の足ですぐ入り直す → 損切りが2回続いたら30分休む → "
         "14:59 の足の終値で手じまう（NR1 と同じ）。利確と損切りの幅だけを 50・100・150・200・300円で組み合わせた。費用 6円／回。", ""]
    c = d.get("counts") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（期間の始まり {c.get('start')}・東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}"
              f"＝{_pc(c.get('missing_ratio'), 2)}）", ""]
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
        L += [f"## 判定（1回だけ・99.9％の幅＝日を引き直す {N_BOOT:,}回・25通り×2つの問い＝50 で割った）", "",
              f"点検の指紋 `{d.get('audit_fingerprint')}`・点検の印 {d.get('audit_flags')}。数字は円（日経225 の点）＝ミニ1枚で×100・マイクロ1枚で×10。", ""]
        for qk in ("Q1", "Q2"):
            v = d["verdicts"][qk]
            L.append(f"- **{qk}**：{v['reason']}")
        for qk, arm, name in (("Q1", "L", "Q1 いつも買い（休みあり・書いてあるとおり）"), ("Q2", "R", "Q2 買いか売りかを表裏で（200通りの平均）")):
            L += ["", f"### {name}", "",
                  "| 利確 | 損切り | 1日の回数 | 利確の割合（理屈） | 15時 | 費用前／回 | 費用後／回 | 99.9％の幅 | 前半／後半 | ミニ1枚の1日 | まとめ |",
                  "|---:|---:|---:|---|---:|---:|---:|---|---|---:|---|"]
            for tp, sl in COMBOS:
                x = R[label(tp, sl)]
                q, sh = x[qk], x["read"]["shares"][arm]
                L.append(f"| {int(tp)} | {int(sl)} | {sh.get('per_day', 0):.1f} | {_pc(sh.get('tp_of_decided'))}（{_pc(x['theory_tp_share'])}） "
                         f"| {_pc(sh.get('end'))} | {_f(q['gross'], 2)}円 | {_f(q['value'], 2)}円 | {_f(q['lo'], 2)}〜{_f(q['hi'], 2)}円 "
                         f"| {_f(q['early'], 2)}／{_f(q['late'], 2)} | {_yen(x['read']['day_net'][arm])} | {q['summary']} |")
        L += ["", "利確の割合＝利確か損切りで終わった回のうち利確の割合。（ ）は値動きに癖が無いときの理屈＝損切り÷(利確＋損切り)。", "",
              "### 表で見る（読むだけ）", "", "**Q2 表裏の費用前の1回あたり（円）**＝癖が無ければどの升も 0", ""]
        L += _grid(R, lambda x: x["Q2"]["gross"], lambda v: _f(v, 2))
        L += ["", "**Q2 表裏のミニ1枚の1日（費用後）**", ""]
        L += _grid(R, lambda x: x["read"]["day_net"]["R"], _yen)
        L += ["", "**Q1 いつも買いの費用前の1回あたり（円）**＝東京時間の上げ下げも入る", ""]
        L += _grid(R, lambda x: x["Q1"]["gross"], lambda v: _f(v, 2))
        L += ["", "**Q1 いつも買いのミニ1枚の1日（費用後）**", ""]
        L += _grid(R, lambda x: x["read"]["day_net"]["L"], _yen)
        L += ["", "### 読むための表（判定しない）", "",
              "| 幅 | 同じ足で両方（Q1） | Q1 良いほうに読む | Q1 休みなし | いつも売り | Q2 費用0円 | Q2 費用11円 | Q1 6年の合計（ミニ1枚） | Q1 いちばん深い落ち込み | Q1 負けた日 | Q2 並びがプラスで終わった割合 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for tp, sl in COMBOS:
            x = R[label(tp, sl)]
            r = x["read"]
            p = r["path_L"]
            L.append(f"| {jlabel(tp, sl)} | {_pc(r['shares']['L'].get('amb'), 2)} | {_f(r['net']['Lopt'], 2)}円 | {_f(r['net']['L0'], 2)}円 "
                     f"| {_f(r['net']['S'], 2)}円 | {_f(r['cost']['0']['R'], 2)}円 | {_f(r['cost']['11']['R'], 2)}円 "
                     f"| {_yen(p.get('total'))} | {_yen(-p['max_drawdown']) if p else '—'} | {_pc(p.get('losing_day_share'))} "
                     f"| {_pc(r['seeds_R']['plus_share'])} |")
        ys = sorted(next(iter(R.values()))["read"]["years"])
        for arm, name in (("R", "Q2 表裏"), ("L", "Q1 いつも買い")):
            L += ["", f"**年ごと：{name}の費用後の1回あたり（円）**", "", "| 幅 | " + " | ".join(ys) + " |", "|---|" + "---:|" * len(ys)]
            for tp, sl in COMBOS:
                yy = R[label(tp, sl)]["read"]["years"]
                L.append(f"| {jlabel(tp, sl)} | " + " | ".join(_f(yy[y][arm]["net"], 1) for y in ys) + " |")
        L += ["", "## 注意", "",
              "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。費用は先物ミニの目安（売り買いの差1呼値＋手数料）を引いた",
              "- 1分の中の動きの順は分からない＝同じ足で利確と損切りの両方に届いたら損切り（悪いほう）と数えた。良いほうに読んだ数字も上の表にある（幅が狭いほど差が大きい）",
              "- 幅は円で固定（日経が約2.8万円の2021年と約6.3万円の2026年では、同じ100円の重さが2倍以上ちがう）＝年ごとの表で読む",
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
    d = evaluate(a.mode, B, N.tse_days(), waivers=w, log=lambda s: print(s, flush=True))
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
