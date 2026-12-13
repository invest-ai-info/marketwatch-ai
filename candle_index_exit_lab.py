# -*- coding: utf-8 -*-
"""CKI ろうそく足パターン（TA-Lib）×日経225とダウ（Dukascopy の CFD）の1時間足と4時間足で、出口を「損切り×利確」20通りに変える。
2026-12-13 登録・PILLAR_PREREG.md「CKI」。

オーナー「同じ検証を日経先物とダウ先物でお願いします」（CKU のあと・テクニカルの区切りの例外＝オーナーの依頼・データの取り方はオーナーが選んだ）

決まりの要点（全文は PILLAR_PREREG.md「CKI」・ここの定数に固定。結果を見てから動かさない）:
- CKU（candle_usdjpy_exit_lab.py）と同じ入り方・出口・判定・足の組み方（MT4 と同じ区切り）。変えたのは:
  銘柄＝日経225（JPNIDXJPY）とダウ（USA30IDXUSD）の Dukascopy の CFD（B も A も Dukascopy・値は 1/1000）・単位＝指数の1点・
  並び＝足の間が4日未満なら形と ATR はつなぐ／24時間以上なら持たない（毎日の休みはまたいで持つ・週末と祝日はまたがない）・
  入る足のスプレッドの上限＝その銘柄の全部の5分足のスプレッドの中央値の2.5倍・m＝4つ（銘柄×足）を合わせた数

データは手元にだけある（C:\\mt5run\\duka_idx の銘柄ごとのフォルダの BID と ASK に1日1ファイル）＝手元で1回だけ回す。
check の件数（選ばれた形と m）を節に書き足して送ってから run（節の m と違えば止まる）。
実行（手元・先に pip install TA-Lib）:
  python candle_index_exit_lab.py check --duka C:\\mt5run\\duka_idx   （足・数えられる足・取引時間・スプレッド・選ばれた形と m だけ。損益は数えない）
  python candle_index_exit_lab.py run   --duka C:\\mt5run\\duka_idx   （本番・1回だけ → candle-index-exit-lab.json（送る）・research/candle_index_exit/（手元））
研究の記録です。投資助言ではありません。
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import zlib

import numpy as np
import pandas as pd

import candle1h_lab as H
import kata1_lab as K
import oikawa_lab as OK
import screen_judge as J

try:                                   # TA-Lib は check と run のときだけ要る
    import talib
except ImportError:                    # pragma: no cover
    talib = None

# ════════════════════ 事前登録の値（PILLAR_PREREG.md「CKI」） ════════════════════
INSTRUMENTS = (("N225", "JPNIDXJPY"), ("DOW", "USA30IDXUSD"))
INST_JA = {"N225": "日経225", "DOW": "ダウ"}
POINT = 0.001                          # Dukascopy の値（整数）→ 指数の値
UNIT = 1.0                             # 損益の単位＝指数の1点
JST = H.JST
NY = "America/New_York"
SERVER_SHIFT_NS = 7 * 3600 * 10 ** 9   # サーバーの時刻＝ニューヨークの時刻＋7時間
HOUR_NS = 3600 * 10 ** 9
FRAMES = (("1H", 1), ("4H", 4))
FRAME_JA = {"1H": "1時間足", "4H": "4時間足"}
CHAIN_GAP_H = 96                       # 足の間が4日（96時間）未満なら形と ATR はつなぐ
HOLD_GAP_H = 24                        # 足の間が24時間以上なら、またいで持たない
SPREAD_X = 2.5                         # 入る足のスプレッドの上限＝全部の5分足のスプレッドの中央値 × 2.5
FIRST, OLD_LAST, SEEN_FIRST, LAST = "2017-01-01", "2022-05-31", "2022-06-01", "2026-09-24"
SPLIT_B = "2019-10-01"
SPLIT_A = "2024-08-01"
ATR_N = 14
SL_K = (1.0, 1.5, 2.0, 3.0)
TP_K = (1.0, 1.5, 2.0, 3.0, 4.0)
EXITS = tuple((s, t) for s in SL_K for t in TP_K)   # 20通り
HOLD_MAX = 48
DIRS = ("順", "逆")
N_MIN_B, N_MIN_A = 200, 100
Q = 0.05
ALPHA = 0.05
N_PERM = 1000
SEED = 20261213
CELLS = 4_000_000
PARTS = tuple((i, fr, h) for i, _ in INSTRUMENTS for fr, h in FRAMES)   # (銘柄, 足, 時間)＝4つ
PREREG = "PILLAR_PREREG.md"
SECTION = "## CKI ろうそく足パターン（TA-Lib）×日経225とダウ（Dukascopy の CFD）の1時間足と4時間足で"
M_TOKEN = re.compile(r"登録した m＝([0-9,]+)")
OUT_JSON = "candle-index-exit-lab.json"
OUT_MD = os.path.join("research", "candle_index_exit", "candle-index-exit-result.md")
OUT_CSV = os.path.join("research", "candle_index_exit", "candle-index-exit-table.csv")
TAG = "CKI"
HEADING = "CKI ろうそく足パターン×日経225とダウ（CFD）の1時間足と4時間足で、損切りと利確を20通りに変える"


def part_key(code, fr):
    return f"{code}-{fr}"


def tag_of(code, fr):
    return f"{TAG}-{code}-{fr}"


def title_of(code, fr):
    name = INST_JA[code]
    return (f"ろうそく足パターン（TA-Lib・昔の期間で200回以上出た形）を{name}（Dukascopy の CFD・先物そのものではない）の{FRAME_JA[fr]}"
            f"（MT4 と同じ区切り）で、損切り（ATR の1〜3倍）×利確（ATR の1〜4倍）の20通り・48本で出る・週末と祝日はまたがない"
            f"（向きは形どおりと逆の両方・日経とダウの1時間足と4時間足を合わせて多重検定・昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ）")


def pip(p=None):
    return UNIT


def exit_label(k):
    s, t = EXITS[k]
    return f"損切り{s:g}×・利確{t:g}×"


def side_of(cid, d):
    s = 1 if cid.endswith("+") else -1
    return s if d == "順" else -s


# ════════════════════ 読み込み ════════════════════

def parse_day(data, day):
    """Dukascopy の1分足（伸張後のバイト列）→ (UTC の秒, 始, 終, 安, 高, 取引量)。値は 1/1000"""
    if not data:
        return None
    a = np.frombuffer(data, dtype=np.dtype([("t", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")]))
    t0 = int(pd.Timestamp(day).tz_localize("UTC").value // 10 ** 9)
    return (a["t"].astype(np.int64) + t0, a["o"] * POINT, a["c"] * POINT, a["l"] * POINT, a["h"] * POINT, a["v"].astype(float))


def read_idx(root, sym, first=FIRST, last=LAST):
    """root の下の銘柄のフォルダ（BID・ASK に1日1ファイル）→ 5分足（UTC・kata1_lab.duka_day_5m と同じ組み方）"""
    d0, d1 = dt.date.fromisoformat(first), dt.date.fromisoformat(last)
    parts = []
    d = d0
    while d <= d1:
        if d.weekday() != 5:
            raw = {}
            for side in ("BID", "ASK"):
                b = K._read_bi5(os.path.join(root, sym, side, f"{d.isoformat()}.bi5"))
                raw[side] = parse_day(b, d) if b else None
            df = K.duka_day_5m(raw["BID"], raw["ASK"])
            if df is not None:
                parts.append(df)
        d += dt.timedelta(days=1)
    if not parts:
        return pd.DataFrame({k: pd.Series(dtype=float) for k in ("open", "high", "low", "close", "so")},
                            index=pd.DatetimeIndex([], tz="UTC"))
    out = pd.concat(parts)
    return out[~out.index.duplicated(keep="first")].sort_index()


def load_all(duka_root):
    """→ {銘柄: 5分足（2017-01-01〜2026-09-24）}"""
    return {i: read_idx(duka_root, sym) for i, sym in INSTRUMENTS}


def split_periods(b5):
    """→ (B＝〜2022-05-31, A＝2022-06-01〜)"""
    cut = pd.Timestamp(SEEN_FIRST, tz="UTC")
    return b5[b5.index < cut], b5[b5.index >= cut]


def spread_cap(b5):
    """入る足のスプレッドの上限＝全部の5分足のスプレッドの中央値 × 2.5（B と A を合わせて）"""
    so = b5["so"].to_numpy(float)
    so = so[np.isfinite(so)]
    return float(np.median(so)) * SPREAD_X if len(so) else 0.0


# ════════════════════ 足を組む ════════════════════

def server_wall(T):
    idx = pd.DatetimeIndex(np.asarray(T, np.int64), tz="UTC").tz_convert(NY).tz_localize(None).as_unit("ns")
    return idx.asi8 + SERVER_SHIFT_NS


def clean5(b5):
    cols = ["open", "high", "low", "close", "so"]
    b = b5[cols].astype(float)
    b = b[np.isfinite(b[["open", "high", "low", "close"]].to_numpy()).all(axis=1)]
    return b[~b.index.duplicated(keep="first")].sort_index()


def to_bars(b5, hours):
    """5分足（UTC）→ (足, 使った5分足, 件数)。CKU と同じ（サーバーの時刻で区切る・土日の5分足は使わない・半分以上ある時だけ）"""
    cols = ["open", "high", "low", "close", "so"]
    b = clean5(b5)
    L = hours * HOUR_NS
    empty = pd.DataFrame({k: pd.Series(dtype=float) for k in cols + ["key"]}, index=pd.DatetimeIndex([], tz="UTC").as_unit("ns"))
    if not len(b):
        return empty, b, {"bars5": 0, "weekend5": 0, "bins": 0, "bins_short": 0}
    T = pd.DatetimeIndex(b.index).as_unit("ns").asi8
    W = server_wall(T)
    keep = np.asarray(pd.DatetimeIndex(W).dayofweek < 5)
    n_weekend = int((~keep).sum())
    b, T, W = b[keep], T[keep], W[keep]
    if not len(b):
        return empty, b, {"bars5": 0, "weekend5": n_weekend, "bins": 0, "bins_short": 0}
    key = W // L
    if np.any(np.diff(key) < 0):
        raise SystemExit("🚨 区切りの番号が逆戻りした＝足を組めない（数えない）")
    uk, first, cnt = np.unique(key, return_index=True, return_counts=True)
    last = first + cnt - 1
    o, h, l, c, so = (b[k].to_numpy(float) for k in cols)
    start = T[first] - (W[first] % L)
    Bt = pd.DataFrame({"open": o[first], "high": np.maximum.reduceat(h, first), "low": np.minimum.reduceat(l, first),
                       "close": c[last], "so": so[first], "key": uk.astype(np.int64)},
                      index=pd.DatetimeIndex(start, tz="UTC").as_unit("ns"))
    ok = cnt >= hours * 6
    return Bt[ok], b, {"bars5": int(len(b)), "weekend5": n_weekend, "bins": int(len(uk)), "bins_short": int((~ok).sum())}


def segments(key, hours, max_gap_h):
    """区切りの番号 → (足ごとの「並びの最後の足の番号」, [(並びの最初, 最後+1), …])。
    となりの足との間（前の足の終わり → 次の足の始まり）が max_gap_h 時間未満なら同じ並び"""
    key = np.asarray(key, np.int64)
    n = len(key)
    if n == 0:
        return np.zeros(0, np.int64), []
    gap_h = (np.diff(key) - 1) * hours
    brk = np.nonzero(gap_h >= max_gap_h)[0] + 1
    starts = np.r_[0, brk].astype(np.int64)
    ends = np.r_[brk, n].astype(np.int64)
    last = np.repeat(ends - 1, ends - starts)
    return last, list(zip(starts.tolist(), ends.tolist()))


def prepare(b5, hours, split, cap):
    """5分足 → 足と数えるための配列。bounds＝形と ATR の並び（4日未満の間はつなぐ）・last＝持つ並びの最後（24時間以上の間で切る）。
    valid＝足 t で形が出たら数える（t+1 で入り、t+2 以降に出る足が同じ持つ並びにある・t+1 のスプレッド ≤ cap・ATR がある）"""
    Bt, b, rep = to_bars(b5, hours)
    T5 = pd.DatetimeIndex(b.index).as_unit("ns").asi8
    idx = pd.DatetimeIndex(Bt.index).as_unit("ns")
    Th = idx.asi8
    n = len(Th)
    o, h, l, c, so = (Bt[k].to_numpy(float) for k in ("open", "high", "low", "close", "so"))
    key = Bt["key"].to_numpy(np.int64)
    last, hold_bounds = segments(key, hours, HOLD_GAP_H)
    _, bounds = segments(key, hours, CHAIN_GAP_H)
    atr = np.full(n, np.nan)
    for a, z in bounds:
        if z - a > ATR_N:
            atr[a:z] = talib.ATR(h[a:z], l[a:z], c[a:z], timeperiod=ATR_N)
    i = np.arange(n)
    e = np.minimum(i + 1, max(n - 1, 0))
    if n:
        valid = (i + 2 <= last) & np.isfinite(so[e]) & (so[e] <= cap + 1e-9) & np.isfinite(atr) & (atr > 0)
        x = np.minimum(e + HOLD_MAX, last)
        iso = idx.tz_convert(JST).isocalendar()
        week = (iso["year"].to_numpy(np.int64) * 100 + iso["week"].to_numpy(np.int64)).astype(np.int32)
        first = Th < pd.Timestamp(split, tz=JST).value
    else:
        valid, x, week, first = np.zeros(0, bool), np.zeros(0, np.int64), np.zeros(0, np.int32), np.zeros(0, bool)
    return {"hours": hours, "n": n, "idx": idx, "key": key, "o": o, "h": h, "l": l, "c": c, "so": so, "cap": cap,
            "bounds": bounds, "hold_bounds": hold_bounds, "last": last, "atr": atr, "valid": valid, "x": x, "week": week,
            "first": first, "bars": rep, "s5": np.searchsorted(T5, Th), "o5": b["open"].to_numpy(float),
            "h5": b["high"].to_numpy(float), "l5": b["low"].to_numpy(float), "so5": b["so"].to_numpy(float), "T5": T5}


# ════════════════════ 出口（CKX・CKU と同じ動き） ════════════════════

def simulate(P, side):
    """数えられる足 t すべてについて、向き side で出口20通りの費用後の点と出方（0 損切り・1 利確・2 時間）"""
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
    Lmax = int((s5[x_all[ix]] - s5[ix + 1]).max())
    chunk = max(1, CELLS // max(Lmax, 1))
    for a in range(0, len(ix), chunk):
        sub = ix[a:a + chunk]
        e, x = sub + 1, x_all[sub]
        E = o[e] + (so[e] if side > 0 else 0.0)
        start, stop = s5[e], s5[x]
        L = int((stop - start).max())
        j5 = start[:, None] + np.arange(max(L, 1))[None, :]
        inside = j5 < stop[:, None]
        jc = np.minimum(j5, n5 - 1)
        if side > 0:
            fav = (h5[jc] - E[:, None]) / pp
            adv = (l5[jc] - E[:, None]) / pp
            opn = (o5[jc] - E[:, None]) / pp
            t_exit = (o[x] - E) / pp
        else:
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
            sl_first = any_sl & (j_sl <= j_tp)
            tp_first = any_tp & ~sl_first
            fill_sl = np.minimum(-slp, opn[rows, np.minimum(j_sl, L - 1)])
            pnl[k, a:a + len(sub)] = np.where(sl_first, fill_sl, np.where(tp_first, tpp, t_exit))
            how[k, a:a + len(sub)] = np.where(sl_first, 0, np.where(tp_first, 1, 2))
    return ix, pnl, how


# ════════════════════ 形・選び方 ════════════════════

def picks_of(P, names, cands=None):
    out = {}
    for name in names:
        need = [s for s in (1, -1) if cands is None or H.cid_of(name, s) in cands]
        if not need:
            continue
        sg = H.pattern_sign(getattr(talib, name), P)
        for s in need:
            out[H.cid_of(name, s)] = np.nonzero((sg == s) & P["valid"])[0]
    return out


def select(names, counts_b):
    """B の数えられる足で200回以上出た形（形の名前の順 × 符号の順）＝回数だけで選ぶ"""
    return [c for c in H.all_cids(names) if counts_b.get(c, 0) >= N_MIN_B]


def test_ids(sel):
    return [(pk, c, d, k) for i, fr, _ in PARTS for pk in [part_key(i, fr)] for c in sel.get(pk, []) for d in DIRS
            for k in range(len(EXITS))]


def m_of(sel):
    return len(test_ids(sel))


def registered_m(path=None):
    path = path or PREREG
    text = open(path, encoding="utf-8").read()
    i = text.find("\n" + SECTION)
    if i < 0:
        return None
    j = text.find("\n## ", i + 1)
    hit = M_TOKEN.findall(text[i:(j if j >= 0 else len(text))])
    return int(hit[-1].replace(",", "")) if hit else None


def check_registered(m):
    r = registered_m()
    if r is None:
        raise SystemExit("🚨 節に「登録した m＝…」が無い＝check の件数を書き足して送ってから run")
    if r != m:
        raise SystemExit(f"🚨 節の m（{r:,}）と計算した m（{m:,}）が違う＝数えない")


# ════════════════════ 数える ════════════════════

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


def collect(P, picks, cands):
    SIM = {s: simulate(P, s) for s in (1, -1)}
    S = {}
    for c in cands:
        t_idx = picks.get(c, np.zeros(0, np.int64))
        for d in DIRS:
            for k in range(len(EXITS)):
                S[(c, d, k)] = row_stats(P, SIM, t_idx, side_of(c, d), k)
    base = {}
    allv = np.nonzero(P["valid"])[0]
    for label, side in (("全部の足で買い", 1), ("全部の足で売り", -1)):
        base[label] = [row_stats(P, SIM, allv, side, k) for k in range(len(EXITS))]
    return S, base, SIM


def placebo(SIM, side, k, n, real_mean, tid, n_perm=N_PERM):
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


def tid_of(pk, c, d, k):
    return f"{pk}:{c}:{d}:{k}"


def judge(SB_, SA_, SIMB, sel, n_perm=N_PERM):
    """SB_/SA_/SIMB は「銘柄-足」ごとの辞書。4つを合わせて1つの BH・A の k も合わせた数"""
    tests = test_ids(sel)
    m = len(tests)
    st = [SB_[pk].get((c, d, k)) or H.cstats([], []) for pk, c, d, k in tests]
    pv = [s["p1"] if s["n"] >= N_MIN_B else 1.0 for s in st]
    bh = J.bh_pass(pv, m, Q) if m else []
    rows, stage1 = [], []
    for (pk, c, d, k), s, b, p in zip(tests, st, bh, pv):
        half = s.get("half") or [None, None]
        row = {"id": tid_of(pk, c, d, k), "part": pk, "cid": c, "dir": d, "k": k, "exit": exit_label(k), "n": s["n"],
               "mean": s["mean"], "lo": s["lo"], "hi": s["hi"], "t": s["t"], "p": p, "win": s["win"], "avg_win": s.get("avg_win"),
               "avg_loss": s.get("avg_loss"), "how": s.get("how"), "half": half, "bh": bool(b),
               "placebo_p": None, "placebo_mean": None, "stage": None}
        if s["n"] < N_MIN_B:
            row["stage"] = "件数不足"
        elif not b:
            row["stage"] = "多重検定で落ちた"
        elif not (half[0] is not None and half[1] is not None and half[0] > 0 and half[1] > 0):
            row["stage"] = "前半と後半で割れた"
        else:
            pp_, pm = placebo(SIMB[pk], side_of(c, d), k, s["n"], s["mean"], row["id"], n_perm)
            row["placebo_p"], row["placebo_mean"] = pp_, pm
            if pp_ is None or pp_ >= ALPHA:
                row["stage"] = "でたらめな足と差なし"
            else:
                row["stage"] = "ふるいを通った"
                stage1.append(row)
        rows.append(row)
    k1 = len(stage1)
    for row in stage1:
        a = SA_[row["part"]].get((row["cid"], row["dir"], row["k"])) or H.cstats([], [])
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
    out = {"m": m, "k1": k1, "rows": rows, "stage1": [r["id"] for r in stage1],
           "survivors": [r["id"] for r in rows if r["stage"] == "両方の期間で残った"], "parts": {}}
    for i, fr, _ in PARTS:
        pk = part_key(i, fr)
        pr = [r for r in rows if r["part"] == pk]
        cnt = {}
        for r in pr:
            cnt[r["stage"]] = cnt.get(r["stage"], 0) + 1
        big = [r for r in pr if r["n"] >= N_MIN_B and r["mean"] is not None]
        out["parts"][pk] = {"m": len(pr), "counts": cnt, "best": max(big, key=lambda r: r["mean"]) if big else None,
                            "survivors": [r["id"] for r in pr if r["stage"] == "両方の期間で残った"]}
    return out


def verdict_text(q):
    parts = []
    for i, fr, _ in PARTS:
        f = q["parts"][part_key(i, fr)]
        parts.append(f"{INST_JA[i]}の{FRAME_JA[fr]}＝" + (f"両方の期間で残った {len(f['survivors'])} 個（オーナーに諮る）" if f["survivors"]
                                                        else f"残った組み合わせなし（{f['m']:,}通り）＝ストップ"))
    return "・".join(parts) + f"（4つを合わせて m＝{q['m']:,}）"


def verdicts_of(q, today):
    titles, v = {}, {}
    tail = "過去のデータ・1回だけ・Dukascopy の1分足から組んだ足・数字は指数の点）"
    for i, fr, _ in PARTS:
        pk = part_key(i, fr)
        key = tag_of(i, fr)
        titles[key] = title_of(i, fr)
        f = q["parts"][pk]
        best = f["best"]
        bj = f"{H.ja_of(best['cid'])}・{best['dir']}・{best['exit']}" if best else "—"
        base = {"status": "stop", "decided_on": today, "n": best["n"] if best else 0, "mean": best["mean"] if best else None,
                "lo": best["lo"] if best else None, "hi": best["hi"] if best else None}
        if f["survivors"]:
            base["reason"] = (f"{f['m']:,}通りのうち両方の期間で残ったのは {len(f['survivors'])} 個（別の行）。ほかはストップ"
                              f"（数字は昔の期間でいちばん良かった {bj}・" + tail)
            for r in q["rows"]:
                if r["part"] != pk or r["stage"] != "両方の期間で残った":
                    continue
                s, t = EXITS[r["k"]]
                sk = f"{key}-{r['cid']}{r['dir']}-SL{s:g}TP{t:g}"
                titles[sk] = f"{H.ja_of(r['cid'])}を{r['dir']}の向きで・{r['exit']}（{INST_JA[i]}の{FRAME_JA[fr]}・CKI で両方の期間で残った）"
                a = r["A"]
                v[sk] = {"status": "plus", "decided_on": today, "n": a["n"], "mean": a["mean"], "lo": a["lo"], "hi": a["hi"],
                         "reason": "両方の期間で費用後プラス（過去のデータ・1回だけ）＝前向きの登録はオーナーに諮る"}
        elif best is None:
            base["reason"] = "昔の期間で200回以上出た形がなかった＝検定なし・ストップ（" + tail
        else:
            base["reason"] = f"費用後に残った組み合わせなし（{f['m']:,}通り・数字は昔の期間でいちばん良かった {bj}・" + tail
        v[key] = base
    return titles, v


# ════════════════════ 読み込み・実行 ════════════════════

def tool_sha256():
    with open(os.path.abspath(__file__), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _range(P):
    return "なし" if not P["n"] else f"{str(P['idx'].min())[:10]}〜{str(P['idx'].max())[:10]}"


def _median(P, arr):
    return float(np.median(arr) / pip()) if len(arr) else None


def trading_hours(b5):
    """5分足がある平日のうち半分以上の日に5分足がある UTC の時（取引時間のあらまし・値動きは見ない）"""
    if not len(b5):
        return []
    idx = pd.DatetimeIndex(b5.index)
    day = idx.normalize()
    hours = pd.DataFrame({"d": day, "h": idx.hour}).drop_duplicates()
    nd = hours["d"].nunique()
    share = hours.groupby("h")["d"].nunique() / nd
    return [int(h) for h, s in share.items() if s >= 0.5]


def _load(duka_root):
    data = load_all(duka_root)
    out, miss = {}, []
    for i, _ in INSTRUMENTS:
        b5 = data.get(i)
        if b5 is None or not len(b5):
            miss += [f"B:{i}", f"A:{i}"]
            continue
        old, seen = split_periods(b5)
        if not len(old):
            miss.append(f"B:{i}")
        if not len(seen):
            miss.append(f"A:{i}")
        out[i] = {"B": old, "A": seen, "cap": spread_cap(b5), "median": float(np.median(b5["so"].to_numpy(float)))}
    return out, miss


def check(duka_root):
    """足・数えられる足・取引時間・スプレッド・形の回数・選ばれた形と m だけ（損益は数えない・何も書き出さない）"""
    names = H.pattern_names()
    data, miss = _load(duka_root)
    rep = {"prereg_sha256": OK.section_sha256(PREREG, SECTION), "tool_sha256": tool_sha256(), "talib": H.talib_info(),
           "missing": miss, "registered_m": registered_m(), "instruments": {}, "parts": {}}
    sel = {}
    for i, sym in INSTRUMENTS:
        if i not in data:
            continue
        D = data[i]
        rep["instruments"][i] = {"symbol": sym, "spread_median": D["median"], "spread_cap": D["cap"],
                                 "hours_utc": {nm: {int(y): trading_hours(g) for y, g in D[nm].groupby(D[nm].index.year)} for nm in ("B", "A")},
                                 "bars5": {nm: int(len(D[nm])) for nm in ("B", "A")}}
        for fr, hours in FRAMES:
            pk = part_key(i, fr)
            pr, cnts = {}, {}
            for nm, split in (("B", SPLIT_B), ("A", SPLIT_A)):
                P = prepare(D[nm], hours, split, D["cap"])
                cnt = {c: int(len(v)) for c, v in picks_of(P, names).items()}
                cnts[nm] = cnt
                v = P["valid"]
                vi = np.nonzero(v)[0]
                hold = (P["s5"][P["x"][vi]] - P["s5"][vi + 1]) if len(vi) else np.zeros(0)
                pr[nm] = {"range": _range(P), "bars": P["bars"], "n_bars": int(P["n"]), "chains": len(P["bounds"]),
                          "holds": len(P["hold_bounds"]), "countable": int(v.sum()), "countable_first_half": int((v & P["first"]).sum()),
                          "atr_median": _median(P, P["atr"][v]), "spread_median_entry": _median(P, P["so"][vi + 1]) if len(vi) else None,
                          "bars_over_cap": int((P["so"] > D["cap"] + 1e-9).sum()),
                          "max_5m_path": int(hold.max()) if len(hold) else 0, "fired": sum(1 for x in cnt.values() if x > 0),
                          "total": int(sum(cnt.values()))}
            sel[pk] = select(names, cnts.get("B", {}))
            pr["selected"] = {c: {"B": cnts.get("B", {}).get(c, 0), "A": cnts.get("A", {}).get(c, 0)} for c in sel[pk]}
            pr["selected_a_ge_100"] = sum(1 for c in sel[pk] if cnts.get("A", {}).get(c, 0) >= N_MIN_A)
            pr["m"] = len(sel[pk]) * len(DIRS) * len(EXITS)
            rep["parts"][pk] = pr
    rep["m"] = m_of(sel)
    return rep


def run_all(duka_root, n_perm=N_PERM, log=print, require_registered=True):
    names = H.pattern_names()
    data, miss = _load(duka_root)
    if miss:
        raise SystemExit(f"🚨 足が無い {miss}＝読み込みの失敗＝数えない")
    PB, PA, pkB, pkA, sel = {}, {}, {}, {}, {}
    for i, fr, hours in PARTS:
        pk = part_key(i, fr)
        D = data[i]
        PB[pk] = prepare(D["B"], hours, SPLIT_B, D["cap"])
        PA[pk] = prepare(D["A"], hours, SPLIT_A, D["cap"])
        pkB[pk] = picks_of(PB[pk], names)
        sel[pk] = select(names, {c: len(v) for c, v in pkB[pk].items()})
        pkA[pk] = picks_of(PA[pk], names, set(sel[pk]))
    m = m_of(sel)
    if require_registered:
        check_registered(m)                     # 損益を数える前に、節の m と合うか
    SB_, SA_, SIMB, base = {}, {}, {}, {}
    for i, fr, _ in PARTS:
        pk = part_key(i, fr)
        log(f"{INST_JA[i]}の{FRAME_JA[fr]}：B（ふるい）を数える")
        SB_[pk], bB, SIMB[pk] = collect(PB[pk], pkB[pk], sel[pk])
        log(f"{INST_JA[i]}の{FRAME_JA[fr]}：A（確かめ）を数える")
        SA_[pk], bA, _ = collect(PA[pk], pkA[pk], sel[pk])
        base[pk] = {"B": bB, "A": bA}
    q = judge(SB_, SA_, SIMB, sel, n_perm)
    info = {}
    for i, fr, _ in PARTS:
        pk = part_key(i, fr)
        info[pk] = {nm: {"range": _range(P), "countable": int(P["valid"].sum()), "bars": P["bars"], "spread_cap": P["cap"],
                         "atr_median": _median(P, P["atr"][P["valid"]]),
                         "spread_median_entry": _median(P, P["so"][np.nonzero(P["valid"])[0] + 1]) if P["valid"].any() else None}
                    for nm, P in (("B", PB[pk]), ("A", PA[pk]))}
    return {"SB": SB_, "SA": SA_, "base": base, "q": q, "sel": sel, "info": info,
            "counts": {pk: {"B": {c: int(len(pkB[pk][c])) for c in sel[pk]}, "A": {c: int(len(pkA[pk].get(c, []))) for c in sel[pk]}}
                       for pk in sel}}


def _brief(s):
    return {k: s.get(k) for k in ("n", "mean", "lo", "hi", "t", "win", "avg_win", "avg_loss", "how", "half")}


def by_exit(res, pk):
    out = []
    SB_ = res["SB"][pk]
    for k in range(len(EXITS)):
        ms = [SB_[(c, d, k)]["mean"] for c in res["sel"][pk] for d in DIRS
              if SB_[(c, d, k)]["n"] >= N_MIN_B and SB_[(c, d, k)]["mean"] is not None]
        out.append({"k": k, "exit": exit_label(k), "n_big": len(ms), "n_pos": sum(1 for m in ms if m > 0),
                    "avg_mean": float(np.mean(ms)) if ms else None,
                    "base": {nm: {lb: _brief(res["base"][pk][nm][lb][k]) for lb in res["base"][pk][nm]} for nm in ("B", "A")}})
    return out


def table_rows(res):
    out = []
    for i, fr, _ in PARTS:
        pk = part_key(i, fr)
        for c in res["sel"][pk]:
            for d in DIRS:
                for k in range(len(EXITS)):
                    row = {"part": pk, "cid": c, "ja": H.ja_of(c), "dir": d, "sl": EXITS[k][0], "tp": EXITS[k][1]}
                    for nm in ("B", "A"):
                        s = res["S" + nm][pk][(c, d, k)]
                        hw = s["how"] or [None] * 3
                        row.update({f"{nm}_n": s["n"], f"{nm}_mean": s["mean"], f"{nm}_lo": s["lo"], f"{nm}_hi": s["hi"],
                                    f"{nm}_win": s["win"], f"{nm}_sl_share": hw[0], f"{nm}_tp_share": hw[1], f"{nm}_time_share": hw[2]})
                    out.append(row)
    return out


def run(duka_root, n_perm=N_PERM, log=print, require_registered=True):
    res = run_all(duka_root, n_perm, log, require_registered)
    now = dt.datetime.now(JST)
    q = res["q"]
    titles, verdicts = verdicts_of(q, now.date().isoformat())
    keep = lambda r: {k: r.get(k) for k in ("id", "exit", "n", "mean", "lo", "hi", "t", "p", "win", "avg_win", "avg_loss", "how",
                                            "half", "placebo_p", "placebo_mean", "stage", "A")}
    parts = {}
    for i, fr, hours in PARTS:
        pk = part_key(i, fr)
        f = q["parts"][pk]
        top = sorted([r for r in q["rows"] if r["part"] == pk and r["n"] >= N_MIN_B and r["mean"] is not None], key=lambda r: -r["mean"])[:20]
        parts[pk] = {"instrument": i, "frame": fr, "hours": hours, "m": f["m"], "counts": f["counts"], "survivors": f["survivors"],
                     "best": keep(f["best"]) if f["best"] else None, "top20_B": [keep(r) for r in top],
                     "selected": res["sel"][pk], "shape_counts": res["counts"][pk], "info": res["info"][pk], "by_exit": by_exit(res, pk)}
    return {"kind": "backtest", "unit": "points",
            "source": "Dukascopy の1分足（売値・買値）→ 5分足 → 日経225（JPNIDXJPY）とダウ（USA30IDXUSD）の CFD の1時間足と4時間足（形・ATR）と5分足（損切り・利確）・TA-Lib",
            "generated_jst": now.isoformat(timespec="minutes"), "prereg_sha256": OK.section_sha256(PREREG, SECTION),
            "tool_sha256": tool_sha256(), "talib": H.talib_info(),
            "data": {"B": f"{FIRST}〜{OLD_LAST}", "A": f"{SEEN_FIRST}〜{LAST}"}, "titles": titles, "verdict": verdict_text(q),
            "verdicts": verdicts, "progress": {k: v["n"] for k, v in verdicts.items()},
            "exits": [list(e) for e in EXITS], "hold_max_bars": HOLD_MAX, "atr_n": ATR_N,
            "q": {"m": q["m"], "k1": q["k1"], "stage1": q["stage1"], "survivors": q["survivors"],
                  "passed": [keep(r) for r in q["rows"] if r["id"] in q["stage1"]]},
            "parts": parts, "table": table_rows(res)}


def render_md(rec):
    f = lambda v: "—" if v is None else f"{v:+.2f}"
    pc = lambda v: "—" if v is None else f"{v * 100:.0f}%"
    hw = lambda h: "—" if not h or h[0] is None else f"{pc(h[0])}／{pc(h[1])}／{pc(h[2])}"
    L = [f"# {HEADING}", "",
         f"更新: {rec['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「{TAG}」・節の指紋 `{(rec.get('prereg_sha256') or '')[:12]}`・"
         f"道具の指紋 `{(rec.get('tool_sha256') or '')[:12]}`・TA-Lib {(rec.get('talib') or {}).get('version')}）・"
         f"B（ふるい）{rec['data']['B']}・A（確かめ）{rec['data']['A']}・数字は1回あたりの費用後の点（日経＝円・ダウ＝ドル）", "",
         f"**判定（費用後）：{rec['verdict']}**", ""]
    for i, fr, _ in PARTS:
        pk = part_key(i, fr)
        F = rec["parts"][pk]
        inf = F["info"]
        L += [f"## {INST_JA[i]}の{FRAME_JA[fr]}", "",
              f"- 選ばれた形 {len(F['selected'])} 個・m {F['m']:,}／数えられる足 B {inf['B']['countable']:,}・A {inf['A']['countable']:,}／"
              f"ATR の中央値 B {f(inf['B']['atr_median'])}・A {f(inf['A']['atr_median'])}点／"
              f"入る足のスプレッドの中央値 B {f(inf['B']['spread_median_entry'])}・A {f(inf['A']['spread_median_entry'])}点（上限 {f(inf['B']['spread_cap'])}）",
              "- 内訳：" + "／".join(f"{k} {v}" for k, v in F["counts"].items()), "",
              "### 昔の期間（B）で費用後が良かった順の上位20（判定どおり）", "",
              "| 形 | 向き | 出口 | B 回数 | B 費用後（95%の幅） | B 前半／後半 | 勝率 | 平均の勝ち／負け | 損切り／利確／時間 | 判定 |",
              "|---|---|---|---:|---|---|---:|---|---|---|"]
        for r in F["top20_B"]:
            _, cid, d, _ = r["id"].split(":")
            L.append(f"| {H.ja_of(cid)} | {d} | {r['exit']} | {r['n']:,} | {f(r['mean'])}〔{f(r['lo'])}〜{f(r['hi'])}〕 | "
                     f"{f(r['half'][0])}／{f(r['half'][1])} | {pc(r['win'])} | {f(r['avg_win'])}／{f(r['avg_loss'])} | {hw(r['how'])} | {r['stage']} |")
        L += ["", "### 出口ごとのまとめ（読むだけ）", "",
              "| 出口 | B で200回以上 | そのうち B でプラス | B の平均の平均 | 基準 B：全部の足で買い／売り | 基準 A：全部の足で買い／売り |",
              "|---|---:|---:|---:|---|---|"]
        for e in F["by_exit"]:
            bb, ba = e["base"]["B"], e["base"]["A"]
            L.append(f"| {e['exit']} | {e['n_big']} | {e['n_pos']} | {f(e['avg_mean'])} | "
                     f"{f(bb['全部の足で買い']['mean'])}／{f(bb['全部の足で売り']['mean'])} | {f(ba['全部の足で買い']['mean'])}／{f(ba['全部の足で売り']['mean'])} |")
        L.append("")
    if rec["q"]["passed"]:
        L += ["## ふるいを通ったもの（A で確かめ）", "",
              "| 銘柄と足 | 形 | 向き | 出口 | B 回数 | B 費用後 | 偽薬 p | A 回数 | A 費用後（95%の幅） | A 前半／後半 | 判定 |",
              "|---|---|---|---|---:|---|---:|---:|---|---|---|"]
        for r in rec["q"]["passed"]:
            pk, cid, d, _ = r["id"].split(":")
            i, fr = pk.split("-")
            a = r.get("A") or {}
            ah = a.get("half") or [None, None]
            L.append(f"| {INST_JA[i]}の{FRAME_JA[fr]} | {H.ja_of(cid)} | {d} | {r['exit']} | {r['n']:,} | {f(r['mean'])} | {r['placebo_p']} | "
                     f"{a.get('n', '—')} | {f(a.get('mean'))}〔{f(a.get('lo'))}〜{f(a.get('hi'))}〕 | {f(ah[0])}／{f(ah[1])} | {r['stage']} |")
        L.append("")
    L += ["---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。数えたのは TA-Lib の定義の形を、Dukascopy の日経225とダウの CFD"
          "（先物そのものではない）の1時間足と4時間足で、ATR の倍数の損切り・利確と48本の時間切れで出たものだけです。手数料と持ち越しの調整額は入れていません。"]
    return "\n".join(L) + "\n"


def write_csv(rec, path=OUT_CSV):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pd.DataFrame(rec["table"]).to_csv(path, index=False, encoding="utf-8-sig")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--duka", default=r"C:\mt5run\duka_idx", help="Dukascopy の1分足の置き場（銘柄ごとのフォルダに BID・ASK の1日1ファイル）")
    a = ap.parse_args(argv)
    if a.mode == "check":
        print(json.dumps(OK._clean(check(a.duka)), ensure_ascii=False, indent=1))
        return 0
    if os.path.exists(OUT_JSON):
        raise SystemExit(f"🚨 {OUT_JSON} がもうある＝1回だけの約束（データの読み込みの失敗でやり直すときだけ、消してから）")
    rec = OK._clean(run(a.duka))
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
