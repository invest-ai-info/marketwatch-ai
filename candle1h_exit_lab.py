# -*- coding: utf-8 -*-
"""CKX ろうそく足パターン（TA-Lib）×ポンド円の1時間足で、出口を「損切り×利確」20通りに変える。2026-12-13 登録・PILLAR_PREREG.md「CKX」。

オーナー「損切りと利確のパターンを変えて検証してください ポンド円の1時間足で」（CKH のすぐあと・テクニカルの区切りの例外＝オーナーの依頼）

決まりの要点（全文は PILLAR_PREREG.md「CKX」・ここの定数に固定。結果を見てから動かさない）:
- 入り方は CKH と同じ（candle1h_lab の部品をそのまま使う＝5分足から組んだポンド円の1時間足・形が出た足 t の次の足 t+1 の始値・
  スプレッド 2.5pips 以下）。形は CKH の check で B が200回以上だった34個に固定。向き＝順と逆
- 出口＝損切り 1.0/1.5/2.0/3.0 × 利確 1.0/1.5/2.0/3.0/4.0（形の足 t までの ATR 14本の倍数）＝20通り。届かなければ48時間後の
  1時間足の始値・途切れない並びの最後の1時間足の始値（週末や欠けの前）を越えて持たない
- 損切り・利確に届いたかは5分足で見る。同じ5分足で両方 → 損切り。損切りは線と5分足の始値の悪いほう・利確は線の値
- 買い＝買値で入り売値で出る・売り＝売値で入り買値（売値＋その5分足の始まりのスプレッド）で出る
- 判定＝形34 × 向き2 × 出口20＝m 1,360：B で 200回以上・BH（q 0.05）・前半後半ともプラス・偽薬1,000回 p<0.05 →
  A で 100回以上・片側 p<0.05÷k・前半後半ともプラス

⚠️ データは手元にだけある＝**手元で1回だけ**回す。
実行（手元・先に `pip install TA-Lib`）:
  python candle1h_exit_lab.py check --dir C:\\mt5run --duka C:\\mt5run\\duka_fx   （足・数えられる足・形の回数・ATR だけ。損益は数えない）
  python candle1h_exit_lab.py run   --dir C:\\mt5run --duka C:\\mt5run\\duka_fx   （本番・1回だけ → candle1h-exit-lab.json（送る）・
                                                                                research/candle1h_exit/（手元））
研究の記録です。投資助言ではありません。
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import zlib

import numpy as np
import pandas as pd

import candle1h_lab as H
import oikawa_lab as OK
import screen_judge as J

try:                                   # TA-Lib は check と run のときだけ要る
    import talib
except ImportError:                    # pragma: no cover
    talib = None

# ════════════════════ 事前登録の値（PILLAR_PREREG.md「CKX」） ════════════════════
PAIR = "GBPJPY"
PAIRS = (PAIR,)
JST = H.JST
SEEN_START, OLD = H.SEEN_START, H.OLD
SPLIT_B = "2019-10-01"
SPLIT_A = "2024-08-01"
HOUR_NS = 3600 * 10 ** 9
SPREAD_MAX = 2.5                       # 入る足のスプレッドの上限（pips）
ATR_N = 14                             # ATR の本数（TA-Lib の ATR＝ワイルダーの平均）
SL_K = (1.0, 1.5, 2.0, 3.0)            # 損切り＝ATR の何倍
TP_K = (1.0, 1.5, 2.0, 3.0, 4.0)       # 利確＝ATR の何倍
EXITS = tuple((s, t) for s in SL_K for t in TP_K)   # 20通り（損切りの順 × 利確の順）
HOLD_MAX = 48                          # 届かなければ48本（48時間）後の1時間足の始値で出る
CANDS = ("CDL3OUTSIDE+", "CDL3OUTSIDE-", "CDLADVANCEBLOCK-", "CDLBELTHOLD+", "CDLBELTHOLD-", "CDLCLOSINGMARUBOZU+",
         "CDLCLOSINGMARUBOZU-", "CDLDOJI+", "CDLDRAGONFLYDOJI+", "CDLENGULFING+", "CDLENGULFING-", "CDLGRAVESTONEDOJI+",
         "CDLHAMMER+", "CDLHANGINGMAN-", "CDLHARAMI+", "CDLHARAMI-", "CDLHARAMICROSS+", "CDLHARAMICROSS-", "CDLHIGHWAVE+",
         "CDLHIGHWAVE-", "CDLHIKKAKE+", "CDLHIKKAKE-", "CDLLONGLEGGEDDOJI+", "CDLLONGLINE+", "CDLLONGLINE-", "CDLMARUBOZU+",
         "CDLMARUBOZU-", "CDLMATCHINGLOW+", "CDLRICKSHAWMAN+", "CDLSHORTLINE+", "CDLSHORTLINE-", "CDLSPINNINGTOP+",
         "CDLSPINNINGTOP-", "CDLTAKURI+")   # CKH の check で B が200回以上だった34個（回数だけで選んだ）
DIRS = ("順", "逆")
N_MIN_B, N_MIN_A = 200, 100
Q = 0.05
M = len(CANDS) * len(DIRS) * len(EXITS)   # 1,360（前もって固定）
ALPHA = 0.05
N_PERM = 1000
SEED = 20261213
CHUNK = 4000                           # 5分足の道のりを何回分ずつまとめて見るか（メモリのため・結果は変わらない）
PREREG = "PILLAR_PREREG.md"
SECTION = "## CKX ろうそく足パターン（TA-Lib）×ポンド円の1時間足で、出口を"
OUT_JSON = "candle1h-exit-lab.json"
OUT_MD = os.path.join("research", "candle1h_exit", "candle1h-exit-result.md")
OUT_CSV = os.path.join("research", "candle1h_exit", "candle1h-exit-table.csv")
TAG = "CKX"
HEADING = "CKX ろうそく足パターン×ポンド円の1時間足で、損切りと利確を20通りに変える"
TITLE = ("ろうそく足パターン（TA-Lib の34個）をポンド円の1時間足で、損切り（ATR の1〜3倍）×利確（ATR の1〜4倍）の20通り・48時間で出る"
         "（向きは形どおりと逆の両方・昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足）")
HOW = ("損切り", "利確", "時間")


def pip(p=PAIR):
    return OK.pip(p)


def exit_label(k):
    s, t = EXITS[k]
    return f"損切り{s:g}×・利確{t:g}×"


def test_ids():
    """検定の並び（前もって固定）＝形 × 向き × 出口"""
    return [(c, d, k) for c in CANDS for d in DIRS for k in range(len(EXITS))]


def side_of(cid, d):
    s = 1 if cid.endswith("+") else -1
    return s if d == "順" else -s


# ════════════════════ 足の下ごしらえ ════════════════════

def load_all(folder, duka_root):
    """CKH と同じ読み方（candle1h_lab.load_all＝ポンド円の5分足・B のスプレッドは A の同じ時間の中央値を下限）"""
    return H.load_all(folder, duka_root)


def clean5(b5):
    cols = ["open", "high", "low", "close", "so"]
    b = b5[cols].astype(float)
    b = b[np.isfinite(b[["open", "high", "low", "close"]].to_numpy()).all(axis=1)]
    return b[~b.index.duplicated(keep="first")].sort_index()


def prepare(b5, split):
    """5分足 → 1時間足（candle1h_lab.to_hourly）と、数えるための配列。
    valid＝その足 t で形が出たら数える（t+1 で入り、t+2 以降に出る足が同じ並びにある・t+1 のスプレッド ≤ 2.5pips・ATR がある）"""
    b = clean5(b5)
    Hh, hrep = H.to_hourly(b)
    T5 = pd.DatetimeIndex(b.index).as_unit("ns").asi8
    idx = pd.DatetimeIndex(Hh.index).as_unit("ns")
    Th = idx.asi8
    n = len(Th)
    o, h, l, c, so = (Hh[k].to_numpy(float) for k in ("open", "high", "low", "close", "so"))
    last, bounds = H.segment_bounds(Th)
    atr = np.full(n, np.nan)
    for a, z in bounds:
        if z - a > ATR_N:
            atr[a:z] = talib.ATR(h[a:z], l[a:z], c[a:z], timeperiod=ATR_N)
    pp = pip()
    i = np.arange(n)
    e = np.minimum(i + 1, max(n - 1, 0))
    valid = (i + 2 <= last) if n else np.zeros(0, bool)
    valid &= np.isfinite(so[e]) & (so[e] <= SPREAD_MAX * pp + 1e-12) if n else valid
    valid &= np.isfinite(atr) & (atr > 0)
    x = np.minimum(e + HOLD_MAX, last) if n else np.zeros(0, np.int64)
    jst = idx.tz_convert(JST)
    if n:
        iso = jst.isocalendar()
        week = (iso["year"].to_numpy(np.int64) * 100 + iso["week"].to_numpy(np.int64)).astype(np.int32)
    else:
        week = np.zeros(0, np.int32)
    first = (Th < pd.Timestamp(split, tz=JST).value) if n else np.zeros(0, bool)
    band = H.band_of(jst.hour.to_numpy()[e]) if n else np.zeros(0, np.int8)
    return {"pair": PAIR, "n": n, "idx": idx, "o": o, "h": h, "l": l, "c": c, "so": so, "bounds": bounds, "last": last,
            "atr": atr, "valid": valid, "x": x, "week": week, "first": first, "band": band, "hourly": hrep,
            "s5": np.searchsorted(T5, Th), "o5": b["open"].to_numpy(float), "h5": b["high"].to_numpy(float),
            "l5": b["low"].to_numpy(float), "so5": b["so"].to_numpy(float)}


# ════════════════════ 出口 ════════════════════

def simulate(P, side):
    """数えられる足 t すべてについて、向き side（+1 買い／−1 売り）で出口20通りの費用後 pips と出方（0 損切り・1 利確・2 時間）。
    → (ix＝足 t の番号, pnl[20, len(ix)], how[20, len(ix)])"""
    ix = np.nonzero(P["valid"])[0]
    nE = len(EXITS)
    pnl = np.full((nE, len(ix)), np.nan, np.float64)
    how = np.full((nE, len(ix)), -1, np.int8)
    if not len(ix):
        return ix, pnl, how
    pp = pip()
    o, so, s5, x_all = P["o"], P["so"], P["s5"], P["x"]
    o5, h5, l5, so5 = P["o5"], P["h5"], P["l5"], P["so5"]
    n5 = len(o5)
    for a in range(0, len(ix), CHUNK):
        sub = ix[a:a + CHUNK]
        e, x = sub + 1, x_all[sub]
        E = o[e] + (so[e] if side > 0 else 0.0)                     # 入った値（買い＝買値・売り＝売値）
        start, stop = s5[e], s5[x]                                   # 見る5分足＝[start, stop)
        L = int((stop - start).max())
        j5 = start[:, None] + np.arange(max(L, 1))[None, :]
        inside = j5 < stop[:, None]
        jc = np.minimum(j5, n5 - 1)
        if side > 0:                                                 # 買い：売値の高値・安値・始値で見る
            fav = (h5[jc] - E[:, None]) / pp
            adv = (l5[jc] - E[:, None]) / pp
            opn = (o5[jc] - E[:, None]) / pp
            t_exit = (o[x] - E) / pp
        else:                                                        # 売り：買値（売値＋その5分足の始まりのスプレッド）で見る
            fav = (E[:, None] - (l5[jc] + so5[jc])) / pp
            adv = (E[:, None] - (h5[jc] + so5[jc])) / pp
            opn = (E[:, None] - (o5[jc] + so5[jc])) / pp
            t_exit = (E - (o[x] + so[x])) / pp
        fav = np.where(inside, fav, np.nan)
        adv = np.where(inside, adv, np.nan)
        atr_p = P["atr"][sub] / pp
        rows = np.arange(len(sub))
        for k, (ks, kt) in enumerate(EXITS):
            slp, tpp = ks * atr_p, kt * atr_p
            hit_sl = adv <= -slp[:, None]
            hit_tp = fav >= tpp[:, None]
            any_sl, any_tp = hit_sl.any(axis=1), hit_tp.any(axis=1)
            j_sl = np.where(any_sl, hit_sl.argmax(axis=1), L + 1)
            j_tp = np.where(any_tp, hit_tp.argmax(axis=1), L + 1)
            sl_first = any_sl & (j_sl <= j_tp)                       # 同じ5分足で両方なら損切り
            tp_first = any_tp & ~sl_first
            fill_sl = np.minimum(-slp, opn[rows, np.minimum(j_sl, L - 1)])   # 線と始値の悪いほう
            pnl[k, a:a + len(sub)] = np.where(sl_first, fill_sl, np.where(tp_first, tpp, t_exit))
            how[k, a:a + len(sub)] = np.where(sl_first, 0, np.where(tp_first, 1, 2))
    return ix, pnl, how


# ════════════════════ 数える ════════════════════

def picks_of(P, names):
    """形ごとに、数えられる足で出た足の番号（CANDS の候補だけ）"""
    out = {}
    for name in names:
        need = [s for s in (1, -1) if H.cid_of(name, s) in CANDS]
        if not need:
            continue
        sg = H.pattern_sign(getattr(talib, name), P)
        for s in need:
            out[H.cid_of(name, s)] = np.nonzero((sg == s) & P["valid"])[0]
    return out


def row_stats(P, SIM, t_idx, side, k):
    ix, pnl, how = SIM[side]
    pos = np.searchsorted(ix, t_idx)
    r = pnl[k, pos]
    hw = how[k, pos]
    wk, first = P["week"][t_idx], P["first"][t_idx]
    s = H.cstats(r, wk)
    s["half"] = [H._m(r[first]), H._m(r[~first])]
    s["avg_win"] = H._m(r[r > 0])
    s["avg_loss"] = H._m(r[r <= 0])
    s["how"] = [float((hw == q).mean()) if len(hw) else None for q in range(3)]
    return s


def collect(P, names):
    SIM = {s: simulate(P, s) for s in (1, -1)}
    picks = picks_of(P, names)
    S = {}
    for c, d, k in test_ids():
        t_idx = picks.get(c, np.zeros(0, np.int64))
        S[(c, d, k)] = row_stats(P, SIM, t_idx, side_of(c, d), k)
    base = {}
    allv = np.nonzero(P["valid"])[0]
    for label, side in (("全部の足で買い", 1), ("全部の足で売り", -1)):
        base[label] = [row_stats(P, SIM, allv, side, k) for k in range(len(EXITS))]
    counts = {c: int(len(v)) for c, v in picks.items()}
    return S, base, SIM, counts


def placebo(SIM, side, k, n, real_mean, tid, n_perm=N_PERM):
    """偽薬：数えられる足をでたらめに同じ回数選ぶ（同じ向き・同じ出口）→ (偽薬の平均が本物以上の割合, 偽薬の平均)"""
    pool = SIM[side][1][k]
    if not n or not len(pool) or n_perm <= 0:
        return None, None
    rng = np.random.default_rng([SEED, zlib.crc32(tid.encode("utf-8"))])
    sums = np.zeros(n_perm)
    chunk = max(1, min(n_perm, 2_000_000 // n))
    for a in range(0, n_perm, chunk):
        b = min(n_perm, a + chunk)
        sums[a:b] = pool[rng.integers(0, len(pool), size=(b - a, n))].sum(axis=1)
    means = sums / n
    return float((means >= real_mean).mean()), float(means.mean())


# ════════════════════ 判定 ════════════════════

def tid_of(c, d, k):
    return f"{c}:{d}:{k}"


def judge(SB_, SA_, SIMB, n_perm=N_PERM):
    tests = test_ids()
    if len(tests) != M:
        raise SystemExit(f"🚨 検定の数が {len(tests)}（登録は {M}）")
    st = [SB_.get(t) or H.cstats([], []) for t in tests]
    pv = [s["p1"] if s["n"] >= N_MIN_B else 1.0 for s in st]
    bh = J.bh_pass(pv, M, Q)
    rows, stage1 = [], []
    for (c, d, k), s, b, p in zip(tests, st, bh, pv):
        half = s.get("half") or [None, None]
        row = {"id": tid_of(c, d, k), "cid": c, "dir": d, "k": k, "exit": exit_label(k), "n": s["n"], "mean": s["mean"],
               "lo": s["lo"], "hi": s["hi"], "t": s["t"], "p": p, "win": s["win"], "avg_win": s.get("avg_win"),
               "avg_loss": s.get("avg_loss"), "how": s.get("how"), "half": half, "bh": bool(b),
               "placebo_p": None, "placebo_mean": None, "stage": None}
        if s["n"] < N_MIN_B:
            row["stage"] = "件数不足"
        elif not b:
            row["stage"] = "多重検定で落ちた"
        elif not (half[0] is not None and half[1] is not None and half[0] > 0 and half[1] > 0):
            row["stage"] = "前半と後半で割れた"
        else:
            pp_, pm = placebo(SIMB, side_of(c, d), k, s["n"], s["mean"], row["id"], n_perm)
            row["placebo_p"], row["placebo_mean"] = pp_, pm
            if pp_ is None or pp_ >= ALPHA:
                row["stage"] = "でたらめな足と差なし"
            else:
                row["stage"] = "ふるいを通った"
                stage1.append(row)
        rows.append(row)
    k1 = len(stage1)
    for row in stage1:
        a = SA_.get((row["cid"], row["dir"], row["k"])) or H.cstats([], [])
        ah = a.get("half") or [None, None]
        row["A"] = {"n": a["n"], "mean": a["mean"], "lo": a["lo"], "hi": a["hi"], "t": a["t"], "p": a["p1"], "win": a["win"], "half": ah}
        if a["n"] < N_MIN_A:
            row["stage"] = "最近の期間は検定不能"
        elif not (a["p1"] < ALPHA / k1):
            row["stage"] = "最近の期間で消えた"
        elif not (ah[0] is not None and ah[1] is not None and ah[0] > 0 and ah[1] > 0):
            row["stage"] = "最近の期間の前半と後半で割れた"
        else:
            row["stage"] = "両方の期間で残った"
    counts = {}
    for r in rows:
        counts[r["stage"]] = counts.get(r["stage"], 0) + 1
    big = [r for r in rows if r["n"] >= N_MIN_B and r["mean"] is not None]
    best = max(big, key=lambda r: r["mean"]) if big else None
    return {"m": M, "k1": k1, "rows": rows, "stage1": [r["id"] for r in stage1],
            "survivors": [r["id"] for r in rows if r["stage"] == "両方の期間で残った"], "counts": counts, "best": best}


def verdict_text(q):
    return (f"費用後も両方の期間で残った組み合わせ {len(q['survivors'])} 個＝オーナーに諮る" if q["survivors"]
            else "費用後に残った組み合わせなし（形34 × 向き2 × 出口20＝1,360通り）＝ストップ")


def verdicts_of(q, today):
    titles, v = {TAG: TITLE}, {}
    best = q["best"]
    base = {"status": "stop", "decided_on": today, "n": best["n"] if best else 0, "mean": best["mean"] if best else None,
            "lo": best["lo"] if best else None, "hi": best["hi"] if best else None}
    bj = f"{H.ja_of(best['cid'])}・{best['dir']}・{best['exit']}" if best else "—"
    tail = "過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足から組んだポンド円の1時間足）"
    if q["survivors"]:
        base["reason"] = f"1,360通りのうち両方の期間で残ったのは {len(q['survivors'])} 個（別の行）。ほかはストップ（数字は昔の期間でいちばん良かった {bj}・" + tail
        for r in q["rows"]:
            if r["stage"] != "両方の期間で残った":
                continue
            s, t = EXITS[r["k"]]
            key = f"{TAG}-{r['cid']}{r['dir']}-SL{s:g}TP{t:g}"
            titles[key] = f"{H.ja_of(r['cid'])}を{r['dir']}の向きで・{r['exit']}（ポンド円の1時間足・CKX で両方の期間で残った）"
            a = r["A"]
            v[key] = {"status": "plus", "decided_on": today, "n": a["n"], "mean": a["mean"], "lo": a["lo"], "hi": a["hi"],
                      "reason": "両方の期間で費用後プラス（過去のデータ・1回だけ）＝前向きの登録はオーナーに諮る"}
    else:
        base["reason"] = f"費用後に残った組み合わせなし（1,360通り・数字は昔の期間でいちばん良かった {bj}・" + tail
    v[TAG] = base
    return titles, v


# ════════════════════ 読み込み・実行 ════════════════════

def tool_sha256():
    with open(os.path.abspath(__file__), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _range(P):
    return "なし" if not P["n"] else f"{str(P['idx'].min())[:10]}〜{str(P['idx'].max())[:10]}"


def _load(folder, duka_root):
    seen5, old5 = load_all(folder, duka_root)
    miss = [f"A:{p}" for p in PAIRS if not len(seen5.get(p, ()))] + [f"B:{p}" for p in PAIRS if not len(old5.get(p, ()))]
    return seen5, old5, miss


def check(folder, duka_root):
    """足・数えられる足・形の回数・ATR とスプレッドの中央値だけ（損益は数えない・何も書き出さない）"""
    names = H.pattern_names()
    seen5, old5, miss = _load(folder, duka_root)
    rep = {"prereg_sha256": OK.section_sha256(PREREG, SECTION), "tool_sha256": tool_sha256(), "talib": H.talib_info(),
           "missing": miss, "m": M, "n_cands": len(CANDS), "n_exits": len(EXITS)}
    for name, b5, split in (("B", old5, SPLIT_B), ("A", seen5, SPLIT_A)):
        if not len(b5.get(PAIR, ())):
            continue
        P = prepare(b5[PAIR], split)
        cnt = {c: int(len(v)) for c, v in picks_of(P, names).items()}
        v = P["valid"]
        nmin = N_MIN_B if name == "B" else N_MIN_A
        hold = (P["s5"][P["x"][v]] - P["s5"][np.nonzero(v)[0] + 1]) if v.any() else np.zeros(0)
        rep[name] = {"range": _range(P), "hourly": P["hourly"], "bars": int(P["n"]), "segments": len(P["bounds"]),
                     "countable": int(v.sum()), "countable_first_half": int((v & P["first"]).sum()),
                     "atr_median_pips": float(np.median(P["atr"][v]) / pip()) if v.any() else None,
                     "spread_median_pips": float(np.median(P["so"][np.minimum(np.nonzero(v)[0] + 1, P["n"] - 1)]) / pip()) if v.any() else None,
                     "max_5m_path": int(hold.max()) if len(hold) else 0,
                     f"cands_ge_{nmin}": sum(1 for c in CANDS if cnt.get(c, 0) >= nmin),
                     "counts": {c: cnt.get(c, 0) for c in CANDS}}
    return rep


def run_all(folder, duka_root, n_perm=N_PERM, log=print):
    names = H.pattern_names()
    seen5, old5, miss = _load(folder, duka_root)
    if miss:
        raise SystemExit(f"🚨 足が無い {miss}＝読み込みの失敗＝数えない")
    log("B（ふるい）を数える")
    PB = prepare(old5[PAIR], SPLIT_B)
    SB_, baseB, SIMB, cntB = collect(PB, names)
    log("A（確かめ）を数える")
    PA = prepare(seen5[PAIR], SPLIT_A)
    SA_, baseA, _, cntA = collect(PA, names)
    q = judge(SB_, SA_, SIMB, n_perm)
    med = lambda P: (float(np.median(P["atr"][P["valid"]]) / pip()) if P["valid"].any() else None)
    spr = lambda P: (float(np.median(P["so"][np.nonzero(P["valid"])[0] + 1]) / pip()) if P["valid"].any() else None)
    return {"SB": SB_, "SA": SA_, "base": {"B": baseB, "A": baseA}, "q": q, "counts": {"B": cntB, "A": cntA},
            "data": {"B": _range(PB), "A": _range(PA)}, "countable": {"B": int(PB["valid"].sum()), "A": int(PA["valid"].sum())},
            "atr_median_pips": {"B": med(PB), "A": med(PA)}, "spread_median_pips": {"B": spr(PB), "A": spr(PA)},
            "hourly": {"B": PB["hourly"], "A": PA["hourly"]}}


def _brief(s):
    return {k: s.get(k) for k in ("n", "mean", "lo", "hi", "t", "win", "avg_win", "avg_loss", "how", "half")}


def by_exit(res):
    """出口ごとのまとめ（読むだけ）：68通り（形×向き）のうち B で200回以上の数・その中で平均がプラスの数・平均の平均・基準"""
    out = []
    for k in range(len(EXITS)):
        ms = [res["SB"][(c, d, k)]["mean"] for c in CANDS for d in DIRS
              if res["SB"][(c, d, k)]["n"] >= N_MIN_B and res["SB"][(c, d, k)]["mean"] is not None]
        out.append({"k": k, "exit": exit_label(k), "n_big": len(ms), "n_pos": sum(1 for m in ms if m > 0),
                    "avg_mean": float(np.mean(ms)) if ms else None,
                    "base": {nm: {lb: _brief(res["base"][nm][lb][k]) for lb in res["base"][nm]} for nm in ("B", "A")}})
    return out


def table_rows(res):
    out = []
    for c, d, k in test_ids():
        b, a = res["SB"][(c, d, k)], res["SA"][(c, d, k)]
        row = {"cid": c, "ja": H.ja_of(c), "dir": d, "sl": EXITS[k][0], "tp": EXITS[k][1]}
        for nm, s in (("B", b), ("A", a)):
            row.update({f"{nm}_n": s["n"], f"{nm}_mean": s["mean"], f"{nm}_lo": s["lo"], f"{nm}_hi": s["hi"], f"{nm}_win": s["win"],
                        f"{nm}_sl_share": (s["how"] or [None] * 3)[0], f"{nm}_tp_share": (s["how"] or [None] * 3)[1],
                        f"{nm}_time_share": (s["how"] or [None] * 3)[2]})
        out.append(row)
    return out


def run(folder, duka_root, n_perm=N_PERM, log=print):
    res = run_all(folder, duka_root, n_perm, log)
    now = dt.datetime.now(JST)
    q = res["q"]
    titles, verdicts = verdicts_of(q, now.date().isoformat())
    keep = lambda r: {k: r.get(k) for k in ("id", "exit", "n", "mean", "lo", "hi", "t", "p", "win", "avg_win", "avg_loss", "how",
                                            "half", "placebo_p", "placebo_mean", "stage", "A")}
    top = sorted([r for r in q["rows"] if r["n"] >= N_MIN_B and r["mean"] is not None], key=lambda r: -r["mean"])[:20]
    return {"kind": "backtest", "unit": "pips",
            "source": "手元の MT5（BigBoss）の実ティックの5分足（A）・Dukascopy の1分足 → 5分足（B）→ ポンド円の1時間足（形・ATR）と5分足（損切り・利確）・TA-Lib",
            "generated_jst": now.isoformat(timespec="minutes"), "prereg_sha256": OK.section_sha256(PREREG, SECTION),
            "tool_sha256": tool_sha256(), "tool_candle1h_sha256": H.tool_sha256(), "talib": H.talib_info(),
            "data": res["data"], "titles": titles, "verdict": verdict_text(q), "verdicts": verdicts, "progress": {TAG: verdicts[TAG]["n"]},
            "exits": [list(e) for e in EXITS], "cands": list(CANDS), "hold_max_hours": HOLD_MAX, "atr_n": ATR_N,
            "q": {"m": q["m"], "k1": q["k1"], "counts": q["counts"], "stage1": q["stage1"], "survivors": q["survivors"],
                  "best": keep(q["best"]) if q["best"] else None, "top20_B": [keep(r) for r in top],
                  "passed": [keep(r) for r in q["rows"] if r["id"] in q["stage1"]]},
            "by_exit": by_exit(res), "counts": res["counts"], "countable": res["countable"],
            "atr_median_pips": res["atr_median_pips"], "spread_median_pips": res["spread_median_pips"], "hourly": res["hourly"],
            "table": table_rows(res)}


def render_md(rec):
    f = lambda v: "—" if v is None else f"{v:+.2f}"
    pc = lambda v: "—" if v is None else f"{v * 100:.0f}%"
    hw = lambda h: "—" if not h or h[0] is None else f"{pc(h[0])}／{pc(h[1])}／{pc(h[2])}"
    L = [f"# {HEADING}", "",
         f"更新: {rec['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「{TAG}」・節の指紋 `{(rec.get('prereg_sha256') or '')[:12]}`・"
         f"道具の指紋 `{(rec.get('tool_sha256') or '')[:12]}`・TA-Lib {(rec.get('talib') or {}).get('version')}）・"
         f"B（ふるい）{rec['data']['B']}・A（確かめ）{rec['data']['A']}・数字は1回あたりの費用後の pips", "",
         f"**判定（費用後）：{rec['verdict']}**", "",
         f"- 数えられる足 B {rec['countable']['B']:,}・A {rec['countable']['A']:,}／ATR の中央値 B {f(rec['atr_median_pips']['B'])}・"
         f"A {f(rec['atr_median_pips']['A'])}pips／スプレッドの中央値 B {f(rec['spread_median_pips']['B'])}・A {f(rec['spread_median_pips']['A'])}pips",
         "- 内訳（1,360通り）：" + "／".join(f"{k} {v}" for k, v in rec["q"]["counts"].items()), "",
         "## 昔の期間（B）で費用後が良かった順の上位20（判定どおり）", "",
         "| 形 | 向き | 出口 | B 回数 | B 費用後（95%の幅） | B 前半／後半 | 勝率 | 平均の勝ち／負け | 損切り／利確／時間 | 判定 | A 回数 | A 費用後 |",
         "|---|---|---|---:|---|---|---:|---|---|---|---:|---|"]
    for r in rec["q"]["top20_B"]:
        cid, d, _ = r["id"].split(":")
        a = r.get("A") or {}
        L.append(f"| {H.ja_of(cid)} | {d} | {r['exit']} | {r['n']:,} | {f(r['mean'])}〔{f(r['lo'])}〜{f(r['hi'])}〕 | "
                 f"{f(r['half'][0])}／{f(r['half'][1])} | {pc(r['win'])} | {f(r['avg_win'])}／{f(r['avg_loss'])} | {hw(r['how'])} | "
                 f"{r['stage']} | {a.get('n', '—')} | {f(a.get('mean'))} |")
    L += ["", "## 出口ごとのまとめ（読むだけ）", "",
          "| 出口 | 68通りのうち B で200回以上 | そのうち B でプラス | B の平均の平均 | 基準 B：全部の足で買い／売り | 基準 A：全部の足で買い／売り |",
          "|---|---:|---:|---:|---|---|"]
    for e in rec["by_exit"]:
        bb, ba = e["base"]["B"], e["base"]["A"]
        L.append(f"| {e['exit']} | {e['n_big']} | {e['n_pos']} | {f(e['avg_mean'])} | "
                 f"{f(bb['全部の足で買い']['mean'])}／{f(bb['全部の足で売り']['mean'])} | {f(ba['全部の足で買い']['mean'])}／{f(ba['全部の足で売り']['mean'])} |")
    if rec["q"]["passed"]:
        L += ["", "## ふるいを通ったもの（A で確かめ）", "",
              "| 形 | 向き | 出口 | B 回数 | B 費用後 | 偽薬 p | A 回数 | A 費用後（95%の幅） | A 前半／後半 | 判定 |", "|---|---|---|---:|---|---:|---:|---|---|---|"]
        for r in rec["q"]["passed"]:
            cid, d, _ = r["id"].split(":")
            a = r.get("A") or {}
            ah = a.get("half") or [None, None]
            L.append(f"| {H.ja_of(cid)} | {d} | {r['exit']} | {r['n']:,} | {f(r['mean'])} | {r['placebo_p']} | {a.get('n', '—')} | "
                     f"{f(a.get('mean'))}〔{f(a.get('lo'))}〜{f(a.get('hi'))}〕 | {f(ah[0])}／{f(ah[1])} | {r['stage']} |")
    L += ["", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。数えたのは TA-Lib の定義の形を、ポンド円の1時間足で、"
          "ATR の倍数の損切り・利確と48時間の時間切れで出たものだけです（トレンドの向きや形の足の高値・安値に置く損切りは入れていません）。"]
    return "\n".join(L) + "\n"


def write_csv(rec, path=OUT_CSV):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pd.DataFrame(rec["table"]).to_csv(path, index=False, encoding="utf-8-sig")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--dir", default=r"C:\mt5run", help="m5tick_*.csv のあるフォルダ")
    ap.add_argument("--duka", default=r"C:\mt5run\duka_fx", help="Dukascopy の1分足の置き場")
    a = ap.parse_args(argv)
    if a.mode == "check":
        print(json.dumps(OK._clean(check(a.dir, a.duka)), ensure_ascii=False, indent=1))
        return 0
    if os.path.exists(OUT_JSON):
        raise SystemExit(f"🚨 {OUT_JSON} がもうある＝1回だけの約束（データの読み込みの失敗でやり直すときだけ、消してから）")
    rec = OK._clean(run(a.dir, a.duka))
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    os.makedirs(os.path.dirname(OUT_MD), exist_ok=True)
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(render_md(rec))
    write_csv(rec)
    print(f"✅ {OUT_JSON}・{OUT_MD}・{OUT_CSV}")
    print(f"判定（費用後）：{rec['verdict']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
