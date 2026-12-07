# -*- coding: utf-8 -*-
"""NR1 日経225にでたらめに入る：利確100円・損切り50円・すぐ入り直す・2回続けて損切りしたら30分休む（東京時間だけ・1分足・1回だけ）。

2026-12-07 登録・オーナー「日経平均先物で 東京時間のみで とりあえずでたらめにエントリーをしてみて 100円上がったら利確 50円下がったら
損切り で 利確は 利確したらまたすぐ入って 100円上がったらまた利確を繰り返す 損切りは 50円下がったら損切り でまた入って さらに50円
下がって損切りしたら 一旦 30分停止して、またエントリーを繰り返したらどうなるか検証してください」。
PILLAR_PREREG.md「NR1」（テクニカルの区切りの例外＝オーナーが頼んだ）。

値段＝Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）。日本時間 9:00〜14:59 に始まる360本（UTC 0:00〜5:59）。
数える日＝日経平均（^N225）の日足がある日（東証が開いた日）。決まりと判定は PILLAR_PREREG.md「NR1」と下の定数に固定。
⚠️ 出力（nikkei-random-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-random-lab.yml から・手動）:
  python nikkei_random_lab.py prep --year 2020 [--budget-min 280]    その年の1分足を取り、そろったら nkr-bars/2020.npz を作る
  python nikkei_random_lab.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_random_lab.py run --bars nkr-bars [--waive A6=理由]   1回だけ数えて判定（同じ道具の check のあと）
"""
import argparse
import datetime as dt
import hashlib
import json
import lzma
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "nikkei-random-lab.json", "nikkei-random-lab.md"
CID = "NR1"
SYM = "JPNIDXJPY"                 # Dukascopy の JPN.IDX/JPY（日経225 の CFD）
DIV = 1000.0                      # 値は整数で届く＝この数で割る（check で 1万〜8万円に入るかを確かめる）
PRICE_OK = (10000.0, 80000.0)
FIRST, LAST = dt.date(2021, 1, 4), dt.date(2026, 11, 30)   # 追記①（2026-12-07）：2016-01-04 → 2021-01-04（足りない日 18.6%→1.9%）
YEARS = tuple(range(FIRST.year, LAST.year + 1))
N_MIN = 360                       # 9:00〜14:59 に始まる1分足（UTC 0:00〜5:59）
MIN_LIVE = 300                    # 値が動いた足（取引量 > 0 か 高値 > 安値）がこれ未満の日＝足りない日
MAX_MISSING = 0.02                # 足りない日の割合の上限（result_audit の A10 と同じ）
TP, SL = 100.0, 50.0              # 利確・損切り（円＝日経225 の点）
PAUSE_AFTER, PAUSE_MIN = 2, 30    # 損切りが2回続いたら30分（30本）入らない
COST = 6.0                        # 1回（入って出る）の費用＝ミニの売り買いの差1呼値 5円＋手数料 約1円
COST_READ = (0.0, 6.0, 11.0)      # 読むだけ：費用なし・主・損切りの滑り1呼値（5円）を足す
N_SEEDS = 200                     # でたらめの向きの並びの数（日ごとに平均する）
SEED = 20261207
N_BOOT = 10000
N_Q = 3
ALPHA = 0.05 / N_Q                # 98.33％ の幅
MIN_TRADES = 100
YEN = {"ミニ": 100, "マイクロ": 10}   # 1点あたりの円（1枚）
EPS = 1e-9
TP_K, SL_K, END_K = 0, 1, 2

PLUS, SPLIT, MINUS, ZERO, FEW = "✅ 費用後プラス", "△ 前半と後半で違う", "✕ 費用後マイナス", "✕ 0と区別できない", "✕ 回数が足りない"
BETTER, WORSE, NODIFF = "✅ 休みで良くなる", "✕ 休みで悪くなる", "✕ 差なし"
TITLES = {
    "Q1": "日経225（CFD の1分足）を東京時間 9:00〜15:00 にいつも買い：利確100円・損切り50円・出たらすぐ入り直す・"
          "2回続けて損切りしたら30分休む（費用 6円／回・2021〜2026年・1回だけ）",
    "Q2": "日経225（CFD の1分足）を東京時間 9:00〜15:00 に買いか売りかを表裏で決めて入る：利確100円・損切り50円・"
          "出たらすぐ入り直す・2回続けて損切りしたら30分休む（費用 6円／回・2021〜2026年・1回だけ）",
}


# ════════════════════ 値段（Dukascopy の1分足） ════════════════════

DT_BI5 = np.dtype([("t", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")])


def day_grid(raw):
    """Dukascopy の1日の1分足（伸張後のバイト列・UTC の日）→ (o, h, l, c, v) の360本（日本時間 9:00〜14:59）か None。
    その時間に足が1本も無ければ None。抜けた分は前の足の終値で埋める（取引量0）。最初の足より前は最初の足の始値で埋める"""
    if not raw:
        return None
    a = np.frombuffer(raw, dtype=DT_BI5)
    m = a["t"].astype(np.int64) // 60
    keep = m < N_MIN
    a, m = a[keep], m[keep]
    if not len(a):
        return None
    o, h, lo, c = (np.full(N_MIN, np.nan) for _ in range(4))
    v = np.zeros(N_MIN)
    o[m], c[m] = a["o"] / DIV, a["c"] / DIV
    lo[m], h[m] = a["l"] / DIV, a["h"] / DIV
    v[m] = a["v"].astype(float)
    prev = o[m[0]]
    for k in range(N_MIN):
        if np.isnan(o[k]):
            o[k] = h[k] = lo[k] = c[k] = prev
        else:
            prev = c[k]
    return o, h, lo, c, v


def utc_days(year):
    """その年の月〜金（UTC の日＝日本時間の同じ日の 9:00〜14:59 を含む）。期間の外は入れない"""
    d, end, out = max(dt.date(year, 1, 1), FIRST), min(dt.date(year, 12, 31), LAST), []
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def raw_path(raw, d):
    return os.path.join(raw, "BID", f"{d.isoformat()}.bi5")


def bars_path(bars, year):
    return os.path.join(bars, f"{year}.npz")


def prep(year, raw="nkr-raw", bars="nkr-bars", workers=6, budget_min=None, log=print, getter=None):
    """その年の1分足を取り（取った分は raw に残る＝次の実行で続きから）、全部そろったら nkr-bars/<年>.npz を作る。
    取れなかったファイルが残れば作らない（置き場に穴を残さない）→ もう一度回す"""
    import concurrent.futures as cf
    import time
    import gold_bars as G
    if os.path.exists(bars_path(bars, year)):
        log(f"{year}: 置き場にある")
        return 0
    days = utc_days(year)
    todo = [d for d in days if not os.path.exists(raw_path(raw, d))]
    log(f"{year}: 取る {len(todo)} ファイル（全部で {len(days)}）")
    get = getter or (lambda d: G.get("BID", d, sym=SYM))
    errs, t0 = [], time.monotonic()

    def one(d):
        if budget_min is not None and (time.monotonic() - t0) / 60 > budget_min:
            return d, "時間切れ（予算）"
        return d, get(d)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for i, (d, body) in enumerate(ex.map(one, todo), 1):
            if isinstance(body, str):
                errs.append(f"{d}: {body}")
                continue
            G.save(raw, "BID", d, body)
            if i % 50 == 0:
                log(f"  {i}/{len(todo)} 失敗 {len(errs)} {(time.monotonic() - t0) / 60:.1f}分")
    if errs:
        log("\n".join(errs[:5]))
        log(f"⏸ {year}: 残り {len(errs)} ファイル（取った分は残る・もう一度回す）")
        return 0
    build_year(year, raw, bars, days, log)
    return 0


def build_year(year, raw, bars, days, log=print):
    rows, bad = [], []
    for d in days:
        p = raw_path(raw, d)
        with open(p, "rb") as f:
            body = f.read()
        try:
            g = day_grid(lzma.decompress(body) if body else b"")
        except (lzma.LZMAError, ValueError):
            os.remove(p)
            bad.append(d)
            continue
        if g is not None:
            rows.append((d, g))
    if bad:
        log(f"⏸ {year}: 読めないファイル {len(bad)}（消した＝もう一度回すと取り直す）")
        return False
    os.makedirs(bars, exist_ok=True)
    n = len(rows)
    stack = lambda k: np.array([g[k] for _, g in rows], dtype=float).reshape(n, N_MIN)  # noqa: E731
    tmp = bars_path(bars, year) + ".part"
    with open(tmp, "wb") as f:
        np.savez_compressed(f, dates=np.array([int(d.strftime("%Y%m%d")) for d, _ in rows], dtype=np.int64),
                            o=stack(0), h=stack(1), l=stack(2), c=stack(3), v=stack(4), files=np.int64(len(days)))
    os.replace(tmp, bars_path(bars, year))
    log(f"✅ {year}: {n} 日（ファイル {len(days)}）")
    return True


def load_bars(bars):
    parts = []
    for fn in sorted(os.listdir(bars)):
        if fn.endswith(".npz"):
            with np.load(os.path.join(bars, fn)) as z:
                parts.append({k: z[k] for k in ("dates", "o", "h", "l", "c", "v")})
    if not parts:
        raise RuntimeError(f"{bars} に年の置き場が無い")
    B = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    order = np.argsort(B["dates"], kind="stable")
    return {k: v[order] for k, v in B.items()}


def ymd(d):
    return d.year * 10000 + d.month * 100 + d.day


def to_date(x):
    x = int(x)
    return dt.date(x // 10000, x // 100 % 100, x % 100)


def tse_days(fetch=None):
    """東証が開いた日＝日経平均（^N225）の日足がある日（期間の中だけ）"""
    import pandas as pd
    if fetch is None:
        import pillar_lab as P
        fetch = P.fetch
    df = fetch("^N225", "1d", start="2015-12-01")
    if df is None or not len(df):
        raise RuntimeError("^N225 の日足を取れない")
    return sorted({x.date() for x in pd.to_datetime(df.index) if FIRST <= x.date() <= LAST})


def select_days(B, tse):
    """→ (数える日の添字の並び, 件数)。期間の始まり＝東証の日で Dukascopy に値がある最初の日（FIRST より前は無い）"""
    have = {int(x): k for k, x in enumerate(B["dates"])}
    live = ((B["v"] > 0) | (B["h"] > B["l"] + EPS)).sum(axis=1)
    with_data = [d for d in tse if ymd(d) in have]
    if not with_data:
        raise RuntimeError("東証の日に Dukascopy の値が1日も無い")
    start = with_data[0]
    period = [d for d in tse if d >= start]
    use, miss = [], {"値が無い": [], "動いた足が足りない": []}
    for d in period:
        k = have.get(ymd(d))
        if k is None:
            miss["値が無い"].append(d)
        elif live[k] < MIN_LIVE:
            miss["動いた足が足りない"].append(d)
        else:
            use.append(k)
    n_miss = sum(len(v) for v in miss.values())
    info = {"start": start.isoformat(), "tse_days": len(period), "days": len(use), "missing_days": n_miss,
            "missing_ratio": n_miss / len(period) if period else None,
            "missing": {k: len(v) for k, v in miss.items()},
            "missing_examples": sorted(d.isoformat() for v in miss.values() for d in v)[:12]}
    return use, info


# ════════════════════ 1回の取引と1日の流れ ════════════════════

def trade(o, h, lo, c, i, side):
    """i 本目の足の始値で入る（side＝+1 買い／−1 売り）→ (出た足, 損益の点, 出口, 同じ足で両方に届いて決められない)。
    出口＝TP（利確の値）／SL（損切りの値・その足が損切りの外で始まったら始値）／END（最後の足の終値）。
    決められない足は損切り（悪いほう）で返す＝良いほうは呼ぶ側で利確に読み替える"""
    n = len(o)
    e = o[i]
    tp, sl = e + side * TP, e - side * SL
    if side > 0:
        a_tp, a_sl = h[i:] >= tp - EPS, lo[i:] <= sl + EPS
    else:
        a_tp, a_sl = lo[i:] <= tp + EPS, h[i:] >= sl - EPS
    hit = a_tp | a_sl
    if not hit.any():
        return n - 1, side * (c[n - 1] - e), END_K, False
    k = int(hit.argmax())
    j = i + k
    gap_sl = k > 0 and side * (o[j] - sl) <= EPS          # その足が損切りの外（ちょうどを含む）で始まった
    gap_tp = k > 0 and side * (o[j] - tp) >= -EPS         # その足が利確の外で始まった
    if a_sl[k] and (not a_tp[k] or gap_sl):
        return j, side * ((o[j] if gap_sl else sl) - e), SL_K, False
    if a_tp[k] and (not a_sl[k] or gap_tp):
        return j, TP, TP_K, False
    return j, -SL, SL_K, True


def next_live(h, lo, v):
    """i 本目から先で、値が動いた足（取引量 > 0 か 高値 > 安値）の最初の番号。無ければ足の本数（追記②）"""
    n = len(h)
    live = (np.asarray(v) > 0) | (np.asarray(h) > np.asarray(lo) + EPS)
    out, nxt = [n] * n, n
    for i in range(n - 1, -1, -1):
        if live[i]:
            nxt = i
        out[i] = nxt
    return out


def day_table(o, h, lo, c, v):
    """その日のどの足で入っても、買い・売りそれぞれの結果を先に数えておく（同じ日を何通りも回すため）。
    追記②（2026-12-07）：入るのは値が動いた足の始値だけ＝動いていない足（配信が止まった値）の番なら次に動いた足で入る"""
    n = len(o)
    J = np.zeros((2, n), dtype=np.int64)
    P = np.zeros((2, n))
    K = np.zeros((2, n), dtype=np.int64)
    A = np.zeros((2, n), dtype=bool)
    for si, side in enumerate((1, -1)):
        for i in range(n):
            J[si, i], P[si, i], K[si, i], A[si, i] = trade(o, h, lo, c, i, side)
    return J.tolist(), P.tolist(), K.tolist(), A.tolist(), next_live(h, lo, v)


FIELDS = ("pnl", "n", "tp", "sl", "end", "amb", "pauses")


def run_day(tab, sides, pause=True, opt=False, keep=False):
    """1日の流れ：9:00 の足で入る → 出たら次の足の始値ですぐ入る → 損切りが2回続いたら30本休む → 14:59 の足の終値で手じまう。
    sides＝入るたびの向き（+1／−1 の並び）。opt＝同じ足で両方に届いたら利確と読む（良いほう・読むだけ）。
    → (1日の記録, 取引の並び〔keep のときだけ・(入った足, 出た足, 向き, 損益の点, 出口)〕)"""
    J, P, K, A, NL = tab
    n = len(J[0])
    i = k = streak = 0
    r = dict.fromkeys(FIELDS, 0)
    r["pnl"] = 0.0
    tr = []
    while i < n:
        i = NL[i]                       # 動いていない足の番なら、次に動いた足の始値で入る（追記②）
        if i >= n:
            break
        s = sides[k]
        k += 1
        si = 0 if s > 0 else 1
        j, p, kind, amb = J[si][i], P[si][i], K[si][i], A[si][i]
        if amb and opt:
            p, kind = TP, TP_K
        r["pnl"] += p
        r["n"] += 1
        r["amb"] += int(amb)
        if keep:
            tr.append((i, j, s, p, kind))
        if kind == END_K:
            r["end"] += 1
            break
        i = j + 1
        if kind == TP_K:
            r["tp"] += 1
            streak = 0
        else:
            r["sl"] += 1
            streak += 1
            if pause and streak >= PAUSE_AFTER:
                streak = 0
                if i < n:
                    r["pauses"] += 1
                i += PAUSE_MIN
    return r, tr


ARMS = ("L", "L0", "R", "R0", "S", "Lopt")
ARM_NAMES = {"L": "Q1 いつも買い・30分休みあり（書いてあるとおり）", "L0": "いつも買い・休みなし（Q3 で比べる相手）",
             "R": "Q2 買いか売りかを表裏で・休みあり（200通りの平均）", "R0": "表裏・休みなし（200通りの平均）",
             "S": "いつも売り・休みあり", "Lopt": "いつも買い・休みあり・同じ足で両方に届いたら利確と読む（良いほうの上限）"}


def simulate(B, use, n_seeds=N_SEEDS, log=print):
    """→ 腕ごとの日ごとの記録・Q1 の取引の並び・でたらめの並びごとの合計・1通り目の毎日"""
    nd = len(use)
    arms = {a: {f: np.zeros(nd) for f in FIELDS} for a in ARMS}
    ones, minus = [1] * (N_MIN + 1), [-1] * (N_MIN + 1)
    tables, trades = [], []
    for di, k in enumerate(use):
        tab = day_table(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k])
        tables.append(tab)
        for a, sides, pause, opt in (("L", ones, True, False), ("L0", ones, False, False),
                                     ("S", minus, True, False), ("Lopt", ones, True, True)):
            r, tr = run_day(tab, sides, pause, opt, keep=(a == "L"))
            for f in FIELDS:
                arms[a][f][di] = r[f]
            if a == "L":
                trades += [(di, *t) for t in tr]
        if (di + 1) % 500 == 0:
            log(f"  表 {di + 1}/{nd} 日")
    seed_net, seed_gross, seed0 = np.zeros(n_seeds), np.zeros(n_seeds), np.zeros(nd)
    for s in range(n_seeds):
        rng = np.random.default_rng([SEED, s])
        for di in range(nd):
            sides = (rng.integers(0, 2, N_MIN + 1) * 2 - 1).tolist()
            r, _ = run_day(tables[di], sides, True)
            r0, _ = run_day(tables[di], sides, False)
            for f in FIELDS:
                arms["R"][f][di] += r[f] / n_seeds
                arms["R0"][f][di] += r0[f] / n_seeds
            seed_net[s] += r["pnl"] - COST * r["n"]
            seed_gross[s] += r["pnl"]
            if s == 0:
                seed0[di] = r["pnl"] - COST * r["n"]
        if (s + 1) % 50 == 0:
            log(f"  でたらめの並び {s + 1}/{n_seeds}")
    return {"arms": arms, "trades": trades, "seed_net": seed_net, "seed_gross": seed_gross, "seed0": seed0}


# ════════════════════ 幅と判定 ════════════════════

def per_trade(pnl, n, cost=COST):
    """日ごとの損益（点・費用前）と回数 → 1回あたりの費用後（R＝損切りの幅50円を1とする）"""
    N = float(np.sum(n))
    return (float(np.sum(pnl)) - cost * N) / N / SL if N > 0 else float("nan")


def interval(fn, n, alpha=ALPHA, n_boot=N_BOOT, seed=SEED):
    """日を引き直した fn(添字) の (下, 上)。5日未満なら (None, None)"""
    if n < 5:
        return None, None
    rng = np.random.default_rng(seed)
    sims = np.array([fn(rng.integers(0, n, n)) for _ in range(n_boot)])
    sims = sims[np.isfinite(sims)]
    lo, hi = np.percentile(sims, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return float(lo), float(hi)


def trade_question(arm):
    """Q1・Q2：費用後の1回あたりの平均（R）と幅・前半／後半・まとめ"""
    pnl, n = arm["pnl"], arm["n"]
    nd = len(pnl)
    half = nd // 2
    lo, hi = interval(lambda k: per_trade(pnl[k], n[k]), nd)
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


def pause_question(L, L0):
    """Q3：30分休みの効き目＝1日あたりの費用前の損益の差（休みあり − 休みなし・R／日）"""
    d = (np.asarray(L["pnl"]) - np.asarray(L0["pnl"])) / SL
    lo, hi = interval(lambda k: float(d[k].mean()), len(d))
    q = {"days": len(d), "value": float(d.mean()) if len(d) else None, "lo": lo, "hi": hi,
         "net_value": float(((np.asarray(L["pnl"]) - COST * np.asarray(L["n"])) -
                             (np.asarray(L0["pnl"]) - COST * np.asarray(L0["n"]))).mean() / SL) if len(d) else None,
         "trades_per_day": (float(np.mean(L["n"])), float(np.mean(L0["n"]))) if len(d) else None}
    q["summary"] = NODIFF if lo is None or (lo <= 0 <= hi) else BETTER if lo > 0 else WORSE
    return q


# ════════════════════ 読むための表（判定しない） ════════════════════

def arm_row(a):
    n = float(np.sum(a["n"]))
    nd = len(a["n"])
    net_day = (np.asarray(a["pnl"]) - COST * np.asarray(a["n"])) / SL
    return {"days": nd, "n": n, "per_day": n / nd if nd else None,
            "tp": float(np.sum(a["tp"])) / n if n else None, "sl": float(np.sum(a["sl"])) / n if n else None,
            "end": float(np.sum(a["end"])) / n if n else None, "amb": float(np.sum(a["amb"])) / n if n else None,
            "pauses_per_day": float(np.mean(a["pauses"])) if nd else None,
            "gross": per_trade(a["pnl"], a["n"], 0.0), "net": per_trade(a["pnl"], a["n"]),
            "net_per_day": float(net_day.mean()) if nd else None,
            "costs": {f"{c:g}": per_trade(a["pnl"], a["n"], c) for c in COST_READ}}


def path_stats(net_day_points):
    """毎日の費用後（点）→ 合計・いちばん深い落ち込み・最悪の日・負けた日の割合・負けが続いた最長の日数（R）"""
    x = np.asarray(net_day_points, float) / SL
    if not len(x):
        return {}
    cum = np.cumsum(x)
    dd = float(np.max(np.maximum.accumulate(np.r_[0.0, cum])[1:] - cum)) if len(cum) else 0.0
    run = best = 0
    for v in x:
        run = run + 1 if v < 0 else 0
        best = max(best, run)
    return {"total": float(cum[-1]), "max_drawdown": dd, "worst_day": float(x.min()), "best_day": float(x.max()),
            "losing_day_share": float(np.mean(x < 0)), "longest_losing_days": best}


def read_tables(B, use, sim):
    arms, trades = sim["arms"], sim["trades"]
    dates = [to_date(B["dates"][k]) for k in use]
    price = np.array([B["o"][k][0] for k in use])
    by_year = {}
    for y in sorted({d.year for d in dates}):
        ii = np.array([i for i, d in enumerate(dates) if d.year == y])
        row = {"days": int(len(ii)), "price": float(np.median(price[ii]))}
        for a in ("L", "R"):
            A = arms[a]
            n = float(np.sum(A["n"][ii]))
            row[a] = {"per_day": n / len(ii), "tp": float(np.sum(A["tp"][ii])) / n if n else None,
                      "gross": per_trade(A["pnl"][ii], A["n"][ii], 0.0), "net": per_trade(A["pnl"][ii], A["n"][ii])}
        by_year[str(y)] = row
    by_hour = {}
    for di, i, j, s, p, kind in trades:
        hr = 9 + i // 60
        b = by_hour.setdefault(str(hr), [0, 0, 0.0])
        b[0] += 1
        b[1] += int(kind == TP_K)
        b[2] += p
    hours = {h: {"n": v[0], "tp": v[1] / v[0], "gross": v[2] / v[0] / SL, "net": (v[2] / v[0] - COST) / SL}
             for h, v in sorted(by_hour.items(), key=lambda kv: int(kv[0]))}
    sn = np.sort(sim["seed_net"]) / SL
    seeds = {"n": int(len(sn)), "net_total": {q: float(np.percentile(sn, q)) for q in (0, 5, 50, 95, 100)},
             "gross_total_mean": float(np.mean(sim["seed_gross"]) / SL), "plus_share": float(np.mean(sn > 0))}
    L = arms["L"]
    return {"arms": {a: arm_row(arms[a]) for a in ARMS}, "by_year": by_year, "by_hour": hours, "seeds": seeds,
            "path": {"L": path_stats(np.asarray(L["pnl"]) - COST * np.asarray(L["n"])), "R_seed0": path_stats(sim["seed0"])},
            "first": dates[0].isoformat() if dates else None, "last": dates[-1].isoformat() if dates else None}


# ════════════════════ 点検（result_audit） ════════════════════

def audit_rows(B, use, trades):
    """Q1（いつも買い・休みあり）の取引を共通の形に（損益は割合＝pct）"""
    rows, nd = [], len(use)
    for di, i, j, s, p, kind in trades:
        d = to_date(B["dates"][use[di]])
        e = float(B["o"][use[di]][i])
        t0 = dt.datetime(d.year, d.month, d.day, 9, 0)
        ent = (t0 + dt.timedelta(minutes=i)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        ext = (t0 + dt.timedelta(minutes=j + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        gross = round(p / e * 100, 6)
        cost = round(COST / e * 100, 6)
        rows.append({"study": CID, "market": "index", "symbol": "JPN225", "side": s, "signal_time": ent,
                     "entry_time": ent, "exit_time": ext, "entry_price": e, "exit_price": round(e + s * p, 3),
                     "stop_price": round(e - s * SL, 3), "unit": "pct", "gross": gross, "cost": cost,
                     "net": round(gross - cost, 6), "r": round((p - COST) / SL, 4),
                     "exit_reason": ("TP", "SL", "END")[kind], "period": "前半" if di < nd // 2 else "後半"})
    return rows


# ════════════════════ check・run ════════════════════

def code_sha(name="nikkei_random_lab.py"):
    with open(os.path.join(HERE, name), "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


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


def counts_of(B, use, info, trades_per_year=None):
    """件数と値段の大きさだけ（損益は出さない）"""
    price_all = float(np.median(B["c"][:, -1])) if len(B["dates"]) else None
    years = {}
    for y in YEARS:
        ii = [k for k in use if B["dates"][k] // 10000 == y]
        if not ii:
            years[str(y)] = {"days": 0}
            continue
        rng_ = (B["h"][ii] - B["l"][ii])
        years[str(y)] = {"days": len(ii), "price": float(np.median(B["o"][ii][:, 0])),
                         "range_median": float(np.median(rng_)), "range_ge_150": float(np.mean(rng_ >= TP + SL - EPS)),
                         "range_ge_50": float(np.mean(rng_ >= SL - EPS))}
        if trades_per_year is not None:
            years[str(y)]["trades_L"] = int(trades_per_year.get(y, 0))
    c = dict(info)
    c.update(price_median=price_all, years=years, dukascopy_days=int(len(B["dates"])))
    return c


def price_problem(B):
    med = float(np.median(B["c"][:, -1])) if len(B["dates"]) else 0.0
    if not (PRICE_OK[0] <= med <= PRICE_OK[1]):
        return f"値段の中央値 {med:,.3f} が {PRICE_OK[0]:,.0f}〜{PRICE_OK[1]:,.0f} 円の外＝割る数（DIV={DIV:g}）が違う"
    return None


def evaluate(mode, B, tse, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, n_seeds=N_SEEDS, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("verdicts"):
        raise SystemExit("🚨 もう判定した（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    base = {"kind": "backtest", "unit": "R", "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{FIRST}〜{LAST} の東証の日（^N225 の日足がある日）・日本時間 9:00〜14:59 の1分足",
            "titles": dict(TITLES)}
    bad = price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = select_days(B, tse)
    if mode == "check":
        tables_n = {}
        for k in use:
            tab = day_table(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k])
            r, _ = run_day(tab, [1] * (N_MIN + 1), True)
            y = int(B["dates"][k] // 10000)
            tables_n[y] = tables_n.get(y, 0) + r["n"]
        base.update(stage="checked", counts=counts_of(B, use, info, tables_n))
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    base["counts"] = counts_of(B, use, info)
    if info["missing_ratio"] is not None and info["missing_ratio"] > MAX_MISSING:
        base.update(stage="stopped_data", note=f"足りない日が {info['missing_ratio']:.1%}＞{MAX_MISSING:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    sim = simulate(B, use, n_seeds=n_seeds, log=log)
    import result_audit as RA
    rows = audit_rows(B, use, sim["trades"])
    ctx = RA.Context(kind="trade", one_at_a_time=True, missing_ratio=info["missing_ratio"])
    try:
        aud = RA.gate(rows, ctx, CID, root=root, waivers=waivers)
    except RA.AuditError as e:
        base.update(stage="audit_stopped", note=str(e))
        write(base, out_json, out_md)
        return base
    arms = sim["arms"]
    res = {"Q1": trade_question(arms["L"]), "Q2": trade_question(arms["R"]), "Q3": pause_question(arms["L"], arms["L0"]),
           "read": read_tables(B, use, sim)}
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result=res)
    today = now.date().isoformat()
    base["verdicts"] = {}
    for qk in ("Q1", "Q2"):
        q = res[qk]
        base["verdicts"][qk] = {"status": "plus" if q["summary"] == PLUS else "stop", "decided_on": today, "n": int(q["n"]),
                                "mean": q["value"], "lo": q["lo"], "hi": q["hi"],
                                "reason": f"{q['summary']}（過去のデータで1回だけ数えた・1R＝50円・費用前 {q['gross']:+.3f}R／回・"
                                          f"費用 {COST:g}円／回）"}
    write(base, out_json, out_md)
    return base


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _r(x, d=3):
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:+.{d}f}R"


def _pc(x, d=1):
    return "—" if x is None else f"{x * 100:.{d}f}%"


def _yen(r_value, kind="ミニ"):
    return "—" if r_value is None else f"{r_value * SL * YEN[kind]:+,.0f}円"


def render_md(d):
    L = [f"# {CID} 日経225にでたらめに入る：利確100円・損切り50円・すぐ入り直す・2回続けて損切りなら30分休む", "",
         f"更新: {d.get('generated_jst', '')}（事前登録＝`PILLAR_PREREG.md`「NR1」・道具の指紋 `{d.get('code_sha256', '')[:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", ""]
    c = d.get("counts") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（期間の始まり {c.get('start')}・東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}"
              f"＝{(c.get('missing_ratio') or 0):.2%}・内訳 {c.get('missing')}）",
              f"- 値段の中央値 {c.get('price_median') or 0:,.0f}円（Dukascopy にある日 {c.get('dukascopy_days')}）", "",
              "| 年 | 日数 | 9:00 の値の中央値 | 1分足の幅の中央値 | 幅が150円以上の足 | 幅が50円以上の足 | Q1 の回数 |", "|---|---:|---:|---:|---:|---:|---:|"]
        for y, v in (c.get("years") or {}).items():
            if v.get("days"):
                L.append(f"| {y} | {v['days']} | {v['price']:,.0f} | {v['range_median']:.1f} | {_pc(v['range_ge_150'], 2)} | "
                         f"{_pc(v['range_ge_50'], 1)} | {v.get('trades_L', '—')} |")
        L.append("")
    st = d.get("stage")
    if st == "checked":
        return "\n".join(L + ["（check＝件数だけ。損益は run で1回だけ数える）", ""]) + "\n"
    if st != "done":
        return "\n".join(L + [f"## 止まった：{d.get('note', '')}", ""]) + "\n"
    r = d["result"]
    q1, q2, q3, rd = r["Q1"], r["Q2"], r["Q3"], r["read"]
    L += ["## 判定（1回だけ・98.33％の幅＝日を引き直す 10,000回）", "",
          f"点検の指紋 `{d.get('audit_fingerprint')}`・点検の印 {d.get('audit_flags') or 'なし'}。1R＝損切りの幅50円（ミニ1枚で5,000円・マイクロ1枚で500円）。", "",
          "| 問い | 回数 | 費用前／回 | 費用後／回 | 98.33％の幅 | 前半／後半 | まとめ |", "|---|---:|---:|---:|---|---|---|"]
    for name, q in (("Q1 いつも買い（書いてあるとおり）", q1), ("Q2 買いか売りかを表裏で（200通りの平均）", q2)):
        L.append(f"| {name} | {q['n']:,.0f} | {_r(q['gross'])} | {_r(q['value'])} | {_r(q['lo'])}〜{_r(q['hi'])} | "
                 f"{_r(q['early'])}／{_r(q['late'])} | **{q['summary']}** |")
    L += ["", f"- Q3 30分休みの効き目（1日あたりの費用前の差・休みあり − 休みなし）：{_r(q3['value'])}／日"
              f"（幅 {_r(q3['lo'])}〜{_r(q3['hi'])}）→ **{q3['summary']}**。費用後の差 {_r(q3['net_value'])}／日"
              f"（1日の回数 休みあり {q3['trades_per_day'][0]:.1f}・休みなし {q3['trades_per_day'][1]:.1f}）", "",
          "## 読むための表（判定しない）", "", f"期間 {rd['first']}〜{rd['last']}。", "",
          "| 腕 | 1日の回数 | 利確 | 損切り | 15時 | 同じ足で両方 | 休み／日 | 費用前／回 | 費用後／回 | 費用後／日 | ミニ1枚の1日 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for a in ARMS:
        x = rd["arms"][a]
        L.append(f"| {ARM_NAMES[a]} | {x['per_day']:.1f} | {_pc(x['tp'])} | {_pc(x['sl'])} | {_pc(x['end'])} | {_pc(x['amb'], 2)} | "
                 f"{x['pauses_per_day']:.2f} | {_r(x['gross'])} | {_r(x['net'])} | {_r(x['net_per_day'], 2)} | {_yen(x['net_per_day'])} |")
    L += ["", "理屈の目安：値動きに癖がなければ利確に届くのは 50÷(100+50)＝33.3%・費用前の平均は 0R・費用後は −0.12R／回。", "",
          "| 費用（1回） | Q1 費用後／回 | Q2 費用後／回 |", "|---|---:|---:|"]
    for cst in COST_READ:
        k = f"{cst:g}"
        L.append(f"| {k}円 | {_r(rd['arms']['L']['costs'][k])} | {_r(rd['arms']['R']['costs'][k])} |")
    L += ["", "| 年 | 日数 | 9:00 の値 | Q1 回／日 | Q1 利確 | Q1 費用前 | Q1 費用後 | Q2 回／日 | Q2 利確 | Q2 費用前 | Q2 費用後 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for y, v in rd["by_year"].items():
        a, b = v["L"], v["R"]
        L.append(f"| {y} | {v['days']} | {v['price']:,.0f} | {a['per_day']:.1f} | {_pc(a['tp'])} | {_r(a['gross'])} | {_r(a['net'])} | "
                 f"{b['per_day']:.1f} | {_pc(b['tp'])} | {_r(b['gross'])} | {_r(b['net'])} |")
    L += ["", "| 入った時刻（Q1） | 回数 | 利確 | 費用前／回 | 費用後／回 |", "|---|---:|---:|---:|---:|"]
    for h, v in rd["by_hour"].items():
        L.append(f"| {h}時台 | {v['n']:,} | {_pc(v['tp'])} | {_r(v['gross'])} | {_r(v['net'])} |")
    s, pL, pR = rd["seeds"], rd["path"]["L"], rd["path"]["R_seed0"]
    L += ["", "| 1人が続けたら（費用後） | 合計 | ミニ1枚 | いちばん深い落ち込み | 最悪の日 | 負けた日 | 負けが続いた最長 |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for name, p in (("Q1 いつも買い", pL), ("Q2 表裏の1通り目", pR)):
        if p:
            L.append(f"| {name} | {_r(p['total'], 1)} | {_yen(p['total'])} | {p['max_drawdown']:.1f}R（{_yen(-p['max_drawdown'])}） | "
                     f"{_r(p['worst_day'], 1)} | {_pc(p['losing_day_share'])} | {p['longest_losing_days']}日 |")
    nt = s["net_total"]
    L += ["", f"- 表裏の{s['n']}通りの費用後の合計：いちばん悪い {_r(nt[0], 0)}・5% {_r(nt[5], 0)}・真ん中 {_r(nt[50], 0)}・95% {_r(nt[95], 0)}・"
              f"いちばん良い {_r(nt[100], 0)}（プラスで終わった並び {_pc(s['plus_share'])}）", "",
          "## 注意", "",
          "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。費用は先物ミニの目安（売り買いの差1呼値＋手数料）を引いた",
          "- 1分の中の動きの順は分からない＝同じ足で利確と損切りの両方に届いたら損切り（悪いほう）と数えた（良いほうに読んだ数字も上の表にある）",
          "- 出たら次の1分足の始値で入り直す（本当の「すぐ」より最大1分遅い）。損切りの滑りは窓をあけたときだけ入れた",
          "- 過去の成績は将来を約束しない", "", "---", "", "※ 研究の記録です。投資助言ではありません。"]
    return "\n".join(L) + "\n"


# ════════════════════ CLI ════════════════════

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["prep", "check", "run"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--raw", default="nkr-raw")
    ap.add_argument("--bars", default="nkr-bars")
    ap.add_argument("--budget-min", type=float, default=None, help="prep：取りに行く時間の上限（分）")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    if a.mode == "prep":
        return prep(a.year, a.raw, a.bars, budget_min=a.budget_min, log=lambda s: print(s, flush=True))
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    B = load_bars(a.bars)
    d = evaluate(a.mode, B, tse_days(), waivers=w, log=lambda s: print(s, flush=True))
    c = d.get("counts") or {}
    print(f"{CID} {d.get('stage')}：日 {c.get('days')}・足りない {c.get('missing_ratio')}")
    if d.get("stage") == "done":
        for qk in ("Q1", "Q2", "Q3"):
            print(f"{qk}：{d['result'][qk]['summary']}")
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
