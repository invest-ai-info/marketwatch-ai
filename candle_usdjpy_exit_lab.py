# -*- coding: utf-8 -*-
"""CKU ろうそく足パターン（TA-Lib）×ドル円の1時間足と4時間足で、出口を「損切り×利確」20通りに変える。2026-12-13 登録・PILLAR_PREREG.md「CKU」。

オーナー「ドル円の1時間足と4時間足でも同じ検証をしてください。」（CKX のすぐあと・テクニカルの区切りの例外＝オーナーの依頼）

決まりの要点（全文は PILLAR_PREREG.md「CKU」・ここの定数に固定。結果を見てから動かさない）:
- CKX（candle1h_exit_lab.py＝ポンド円の1時間足）と同じ入り方・出口・判定。変えたのは:
  ペア＝ドル円・足＝1時間足と4時間足（5分足から組む・MT4 と同じ区切り＝ニューヨーク17時をサーバーの0時・半分以上の5分足がある時だけ・
  サーバー時間の土日の5分足は使わない）・4時間足だけ週末の切れ目（金曜20時→月曜0時）をつないで形と ATR を数える（持つのは週末をまたがない）・
  形＝足ごとに B の数えられる足で200回以上出た形（回数だけで選ぶ）・m＝2つの足を合わせた数（1つの BH・A の k も合わせた数）
- 出口＝損切り 1.0/1.5/2.0/3.0 × 利確 1.0/1.5/2.0/3.0/4.0（形の足 t までの ATR 14本の倍数）・48本で時間切れ・週末をまたがない

⚠️ データは手元にだけある＝**手元で1回だけ**回す。check の件数（選ばれた形と m）を節に書き足して送ってから run（節の m と違えば止まる）。
実行（手元・先に `pip install TA-Lib`）:
  python candle_usdjpy_exit_lab.py check --dir C:\\mt5run --duka C:\\mt5run\\duka_fx   （足・数えられる足・形の回数・選ばれた形と m だけ。損益は数えない）
  python candle_usdjpy_exit_lab.py run   --dir C:\\mt5run --duka C:\\mt5run\\duka_fx   （本番・1回だけ → candle-usdjpy-exit-lab.json（送る）・
                                                                                      research/candle_usdjpy_exit/（手元））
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

# ════════════════════ 事前登録の値（PILLAR_PREREG.md「CKU」） ════════════════════
PAIR = "USDJPY"
PAIRS = (PAIR,)
JST = H.JST
NY = "America/New_York"
SERVER_SHIFT_NS = 7 * 3600 * 10 ** 9   # サーバーの時刻＝ニューヨークの時刻＋7時間（ニューヨーク17時＝0時）
HOUR_NS = 3600 * 10 ** 9
FRAMES = (("1H", 1), ("4H", 4))        # 足の名前と時間
WEEKEND_LINK = 13                      # 4時間足：金曜20時の足 → 月曜0時の足＝13本分の差（これだけつなぐ）
SPLIT_B = "2019-10-01"
SPLIT_A = "2024-08-01"
SPREAD_MAX = 2.5
ATR_N = 14
SL_K = (1.0, 1.5, 2.0, 3.0)
TP_K = (1.0, 1.5, 2.0, 3.0, 4.0)
EXITS = tuple((s, t) for s in SL_K for t in TP_K)   # 20通り
HOLD_MAX = 48                          # 48本（1時間足＝48時間・4時間足＝192時間）・週末はまたがない
DIRS = ("順", "逆")
N_MIN_B, N_MIN_A = 200, 100
Q = 0.05
ALPHA = 0.05
N_PERM = 1000
SEED = 20261213
CELLS = 4_000_000                      # 5分足の道のりを一度にいくつ見るか（メモリのため・結果は変わらない）
PREREG = "PILLAR_PREREG.md"
SECTION = "## CKU ろうそく足パターン（TA-Lib）×ドル円の1時間足と4時間足で"
M_TOKEN = re.compile(r"登録した m＝([0-9,]+)")
OUT_JSON = "candle-usdjpy-exit-lab.json"
OUT_MD = os.path.join("research", "candle_usdjpy_exit", "candle-usdjpy-exit-result.md")
OUT_CSV = os.path.join("research", "candle_usdjpy_exit", "candle-usdjpy-exit-table.csv")
TAG = "CKU"
TAGS = {"1H": "CKU1H", "4H": "CKU4H"}
FRAME_JA = {"1H": "1時間足", "4H": "4時間足"}
HEADING = "CKU ろうそく足パターン×ドル円の1時間足と4時間足で、損切りと利確を20通りに変える"
TITLES = {
    "1H": ("ろうそく足パターン（TA-Lib・昔の期間で200回以上出た形）をドル円の1時間足で、損切り（ATR の1〜3倍）×利確（ATR の1〜4倍）の20通り・"
           "48時間で出る（向きは形どおりと逆の両方・4時間足と合わせて多重検定・昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ・"
           "手元の MT5 と Dukascopy の5分足）"),
    "4H": ("ろうそく足パターン（TA-Lib・昔の期間で200回以上出た形）をドル円の4時間足（MT4 と同じ区切り）で、損切り（ATR の1〜3倍）×利確（ATR の1〜4倍）の"
           "20通り・48本で出る・週末はまたがない（向きは形どおりと逆の両方・1時間足と合わせて多重検定・昔の期間でふるい→最近の期間で確かめ・"
           "過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足）"),
}


def pip(p=PAIR):
    return OK.pip(p)


def exit_label(k):
    s, t = EXITS[k]
    return f"損切り{s:g}×・利確{t:g}×"


def side_of(cid, d):
    s = 1 if cid.endswith("+") else -1
    return s if d == "順" else -s


# ════════════════════ 読み込み・足を組む ════════════════════

def load_all(folder, duka_root):
    """CK と同じ読み方をドル円だけ＝A＝MT5 の5分足・B＝Dukascopy の5分足。
    B のスプレッドは A の同じ時間（日本時間）の足の始まりのスプレッドの中央値を下限（candle1h_lab.load_all と同じ式）"""
    seen = {p: K.read_mt5(folder, p) for p in PAIRS}
    old = {p: K.read_duka(duka_root, p) for p in PAIRS}
    for p in PAIRS:
        b = seen[p]
        if not len(b) or not len(old[p]):
            continue
        floor = pd.Series(b["so"].to_numpy(float)).groupby(np.asarray(b.index.tz_convert(JST).hour)).median().to_dict()
        oh = np.asarray(old[p].index.tz_convert(JST).hour)
        fl = np.array([floor.get(h, np.nan) for h in oh])
        old[p] = old[p].assign(so=np.fmax(old[p]["so"].to_numpy(float), np.nan_to_num(fl, nan=0.0)))
    return seen, old


def server_wall(T):
    """UTC の時刻（ns）→ サーバーの壁時計の時刻（ns・タイムゾーンなし）＝ニューヨークの壁時計＋7時間"""
    idx = pd.DatetimeIndex(np.asarray(T, np.int64), tz="UTC").tz_convert(NY).tz_localize(None).as_unit("ns")
    return idx.asi8 + SERVER_SHIFT_NS


def clean5(b5):
    cols = ["open", "high", "low", "close", "so"]
    b = b5[cols].astype(float)
    b = b[np.isfinite(b[["open", "high", "low", "close"]].to_numpy()).all(axis=1)]
    return b[~b.index.duplicated(keep="first")].sort_index()


def to_bars(b5, hours):
    """5分足（UTC）→ (足, 件数)。サーバーの時刻で hours 時間ごとに区切る（土日の5分足は使わない）。
    その区切りの5分足が半分（hours×6 本）以上ある時だけ作る。列＝open high low close so key（区切りの番号）"""
    cols = ["open", "high", "low", "close", "so"]
    b = clean5(b5)
    L = hours * HOUR_NS
    empty = pd.DataFrame({k: pd.Series(dtype=float) for k in cols + ["key"]}, index=pd.DatetimeIndex([], tz="UTC").as_unit("ns"))
    if not len(b):
        return empty, b, {"bars5": 0, "weekend5": 0, "bins": 0, "bins_short": 0}
    T = pd.DatetimeIndex(b.index).as_unit("ns").asi8
    W = server_wall(T)
    wd = pd.DatetimeIndex(W).dayofweek
    keep = np.asarray(wd < 5)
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


def segments(key, hours, link_weekend):
    """区切りの番号 → (足ごとの「並びの最後の足の番号」, [(並びの最初, 最後+1), …])。
    となりとの差がちょうど1なら同じ並び。link_weekend なら、4時間足の金曜20時→月曜0時（差 13）もつなぐ"""
    key = np.asarray(key, np.int64)
    n = len(key)
    if n == 0:
        return np.zeros(0, np.int64), []
    d = np.diff(key)
    same = d == 1
    if link_weekend:
        nxt = pd.DatetimeIndex(key[1:] * hours * HOUR_NS)          # サーバーの壁時計
        same |= (d == WEEKEND_LINK) & np.asarray(nxt.dayofweek == 0) & np.asarray(nxt.hour == 0)
    brk = np.nonzero(~same)[0] + 1
    starts = np.r_[0, brk].astype(np.int64)
    ends = np.r_[brk, n].astype(np.int64)
    last = np.repeat(ends - 1, ends - starts)
    return last, list(zip(starts.tolist(), ends.tolist()))


def prepare(b5, hours, split):
    """5分足 → 足（to_bars）と数えるための配列。
    bounds＝形と ATR を数える並び（4時間足は週末をつなぐ）・last＝持つ並びの最後（週末で切る）。
    valid＝足 t で形が出たら数える（t+1 で入り、t+2 以降に出る足が同じ週にある・t+1 のスプレッド ≤ 2.5pips・ATR がある）"""
    Bt, b, rep = to_bars(b5, hours)
    T5 = pd.DatetimeIndex(b.index).as_unit("ns").asi8
    idx = pd.DatetimeIndex(Bt.index).as_unit("ns")
    Th = idx.asi8
    n = len(Th)
    o, h, l, c, so = (Bt[k].to_numpy(float) for k in ("open", "high", "low", "close", "so"))
    key = Bt["key"].to_numpy(np.int64)
    last, hold_bounds = segments(key, hours, False)
    _, bounds = segments(key, hours, hours == 4)
    atr = np.full(n, np.nan)
    for a, z in bounds:
        if z - a > ATR_N:
            atr[a:z] = talib.ATR(h[a:z], l[a:z], c[a:z], timeperiod=ATR_N)
    pp = pip()
    i = np.arange(n)
    e = np.minimum(i + 1, max(n - 1, 0))
    if n:
        valid = (i + 2 <= last) & np.isfinite(so[e]) & (so[e] <= SPREAD_MAX * pp + 1e-12) & np.isfinite(atr) & (atr > 0)
        x = np.minimum(e + HOLD_MAX, last)
        iso = idx.tz_convert(JST).isocalendar()
        week = (iso["year"].to_numpy(np.int64) * 100 + iso["week"].to_numpy(np.int64)).astype(np.int32)
        first = Th < pd.Timestamp(split, tz=JST).value
    else:
        valid, x, week, first = np.zeros(0, bool), np.zeros(0, np.int64), np.zeros(0, np.int32), np.zeros(0, bool)
    return {"pair": PAIR, "hours": hours, "n": n, "idx": idx, "key": key, "o": o, "h": h, "l": l, "c": c, "so": so,
            "bounds": bounds, "hold_bounds": hold_bounds, "last": last, "atr": atr, "valid": valid, "x": x, "week": week,
            "first": first, "bars": rep, "s5": np.searchsorted(T5, Th), "o5": b["open"].to_numpy(float),
            "h5": b["high"].to_numpy(float), "l5": b["low"].to_numpy(float), "so5": b["so"].to_numpy(float)}


# ════════════════════ 出口（CKX と同じ動き） ════════════════════

def simulate(P, side):
    """数えられる足 t すべてについて、向き side で出口20通りの費用後 pips と出方（0 損切り・1 利確・2 時間）"""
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
    """形ごとに、数えられる足で出た足の番号（cands が None なら 122 すべて）"""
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
    return [(fr, c, d, k) for fr, _ in FRAMES for c in sel.get(fr, []) for d in DIRS for k in range(len(EXITS))]


def m_of(sel):
    return len(test_ids(sel))


def registered_m(path=None):
    """節に書き足した「登録した m＝…」の数（無ければ None）"""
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


def tid_of(fr, c, d, k):
    return f"{fr}:{c}:{d}:{k}"


def judge(SB_, SA_, SIMB, sel, n_perm=N_PERM):
    """SB_/SA_/SIMB は足ごとの辞書。2つの足を合わせて1つの BH・A の k も合わせた数"""
    tests = test_ids(sel)
    m = len(tests)
    st = [SB_[fr].get((c, d, k)) or H.cstats([], []) for fr, c, d, k in tests]
    pv = [s["p1"] if s["n"] >= N_MIN_B else 1.0 for s in st]
    bh = J.bh_pass(pv, m, Q) if m else []
    rows, stage1 = [], []
    for (fr, c, d, k), s, b, p in zip(tests, st, bh, pv):
        half = s.get("half") or [None, None]
        row = {"id": tid_of(fr, c, d, k), "frame": fr, "cid": c, "dir": d, "k": k, "exit": exit_label(k), "n": s["n"],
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
            pp_, pm = placebo(SIMB[fr], side_of(c, d), k, s["n"], s["mean"], row["id"], n_perm)
            row["placebo_p"], row["placebo_mean"] = pp_, pm
            if pp_ is None or pp_ >= ALPHA:
                row["stage"] = "でたらめな足と差なし"
            else:
                row["stage"] = "ふるいを通った"
                stage1.append(row)
        rows.append(row)
    k1 = len(stage1)
    for row in stage1:
        a = SA_[row["frame"]].get((row["cid"], row["dir"], row["k"])) or H.cstats([], [])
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
           "survivors": [r["id"] for r in rows if r["stage"] == "両方の期間で残った"], "frames": {}}
    for fr, _ in FRAMES:
        fr_rows = [r for r in rows if r["frame"] == fr]
        cnt = {}
        for r in fr_rows:
            cnt[r["stage"]] = cnt.get(r["stage"], 0) + 1
        big = [r for r in fr_rows if r["n"] >= N_MIN_B and r["mean"] is not None]
        out["frames"][fr] = {"m": len(fr_rows), "counts": cnt, "best": max(big, key=lambda r: r["mean"]) if big else None,
                             "survivors": [r["id"] for r in fr_rows if r["stage"] == "両方の期間で残った"]}
    return out


def verdict_text(q):
    parts = []
    for fr, _ in FRAMES:
        f = q["frames"][fr]
        parts.append(f"{FRAME_JA[fr]}＝" + (f"両方の期間で残った {len(f['survivors'])} 個（オーナーに諮る）" if f["survivors"]
                                           else f"残った組み合わせなし（{f['m']:,}通り）＝ストップ"))
    return "・".join(parts) + f"（2つの足を合わせて m＝{q['m']:,}）"


def verdicts_of(q, today):
    titles, v = {}, {}
    tail = "過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足から組んだドル円の足）"
    for fr, _ in FRAMES:
        key = TAGS[fr]
        titles[key] = TITLES[fr]
        f = q["frames"][fr]
        best = f["best"]
        bj = f"{H.ja_of(best['cid'])}・{best['dir']}・{best['exit']}" if best else "—"
        base = {"status": "stop", "decided_on": today, "n": best["n"] if best else 0, "mean": best["mean"] if best else None,
                "lo": best["lo"] if best else None, "hi": best["hi"] if best else None}
        if f["survivors"]:
            base["reason"] = (f"{f['m']:,}通りのうち両方の期間で残ったのは {len(f['survivors'])} 個（別の行）。ほかはストップ"
                              f"（数字は昔の期間でいちばん良かった {bj}・" + tail)
            for r in q["rows"]:
                if r["frame"] != fr or r["stage"] != "両方の期間で残った":
                    continue
                s, t = EXITS[r["k"]]
                sk = f"{key}-{r['cid']}{r['dir']}-SL{s:g}TP{t:g}"
                titles[sk] = f"{H.ja_of(r['cid'])}を{r['dir']}の向きで・{r['exit']}（ドル円の{FRAME_JA[fr]}・CKU で両方の期間で残った）"
                a = r["A"]
                v[sk] = {"status": "plus", "decided_on": today, "n": a["n"], "mean": a["mean"], "lo": a["lo"], "hi": a["hi"],
                         "reason": "両方の期間で費用後プラス（過去のデータ・1回だけ）＝前向きの登録はオーナーに諮る"}
        elif best is None:
            base["reason"] = f"昔の期間で200回以上出た形がなかった＝検定なし・ストップ（" + tail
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


def _load(folder, duka_root):
    seen5, old5 = load_all(folder, duka_root)
    miss = [f"A:{p}" for p in PAIRS if not len(seen5.get(p, ()))] + [f"B:{p}" for p in PAIRS if not len(old5.get(p, ()))]
    return seen5, old5, miss


def _median(P, arr):
    v = P["valid"]
    return float(np.median(arr) / pip()) if v.any() else None


def check(folder, duka_root):
    """足・数えられる足・形の回数・選ばれた形と m だけ（損益は数えない・何も書き出さない）"""
    names = H.pattern_names()
    seen5, old5, miss = _load(folder, duka_root)
    rep = {"prereg_sha256": OK.section_sha256(PREREG, SECTION), "tool_sha256": tool_sha256(), "talib": H.talib_info(),
           "missing": miss, "registered_m": registered_m(), "frames": {}}
    sel = {}
    for fr, hours in FRAMES:
        fr_rep = {}
        cnts = {}
        for name, b5, split in (("B", old5, SPLIT_B), ("A", seen5, SPLIT_A)):
            if not len(b5.get(PAIR, ())):
                continue
            P = prepare(b5[PAIR], hours, split)
            cnt = {c: int(len(v)) for c, v in picks_of(P, names).items()}
            cnts[name] = cnt
            v = P["valid"]
            vi = np.nonzero(v)[0]
            hold = (P["s5"][P["x"][vi]] - P["s5"][vi + 1]) if len(vi) else np.zeros(0)
            fr_rep[name] = {"range": _range(P), "bars": P["bars"], "n_bars": int(P["n"]), "chains": len(P["bounds"]),
                            "weeks": len(P["hold_bounds"]), "countable": int(v.sum()), "countable_first_half": int((v & P["first"]).sum()),
                            "atr_median_pips": _median(P, P["atr"][v]), "spread_median_pips": _median(P, P["so"][vi + 1]) if len(vi) else None,
                            "max_5m_path": int(hold.max()) if len(hold) else 0, "fired": sum(1 for x in cnt.values() if x > 0),
                            "total": int(sum(cnt.values()))}
        sel[fr] = select(names, cnts.get("B", {}))
        fr_rep["selected"] = {c: {"B": cnts.get("B", {}).get(c, 0), "A": cnts.get("A", {}).get(c, 0)} for c in sel[fr]}
        fr_rep["selected_a_ge_100"] = sum(1 for c in sel[fr] if cnts.get("A", {}).get(c, 0) >= N_MIN_A)
        fr_rep["m"] = len(sel[fr]) * len(DIRS) * len(EXITS)
        rep["frames"][fr] = fr_rep
    rep["m"] = m_of(sel)
    return rep


def run_all(folder, duka_root, n_perm=N_PERM, log=print, require_registered=True):
    names = H.pattern_names()
    seen5, old5, miss = _load(folder, duka_root)
    if miss:
        raise SystemExit(f"🚨 足が無い {miss}＝読み込みの失敗＝数えない")
    PB, PA, pkB, pkA, sel = {}, {}, {}, {}, {}
    for fr, hours in FRAMES:
        PB[fr] = prepare(old5[PAIR], hours, SPLIT_B)
        PA[fr] = prepare(seen5[PAIR], hours, SPLIT_A)
        pkB[fr] = picks_of(PB[fr], names)
        sel[fr] = select(names, {c: len(v) for c, v in pkB[fr].items()})
        pkA[fr] = picks_of(PA[fr], names, set(sel[fr]))
    m = m_of(sel)
    if require_registered:
        check_registered(m)                     # 損益を数える前に、節の m と合うか
    SB_, SA_, SIMB, base = {}, {}, {}, {}
    for fr, _ in FRAMES:
        log(f"{FRAME_JA[fr]}：B（ふるい）を数える")
        SB_[fr], bB, SIMB[fr] = collect(PB[fr], pkB[fr], sel[fr])
        log(f"{FRAME_JA[fr]}：A（確かめ）を数える")
        SA_[fr], bA, _ = collect(PA[fr], pkA[fr], sel[fr])
        base[fr] = {"B": bB, "A": bA}
    q = judge(SB_, SA_, SIMB, sel, n_perm)
    info = {fr: {nm: {"range": _range(P), "countable": int(P["valid"].sum()), "bars": P["bars"],
                      "atr_median_pips": _median(P, P["atr"][P["valid"]]),
                      "spread_median_pips": _median(P, P["so"][np.nonzero(P["valid"])[0] + 1]) if P["valid"].any() else None}
                 for nm, P in (("B", PB[fr]), ("A", PA[fr]))} for fr, _ in FRAMES}
    return {"SB": SB_, "SA": SA_, "base": base, "q": q, "sel": sel, "info": info,
            "counts": {fr: {"B": {c: int(len(pkB[fr][c])) for c in sel[fr]}, "A": {c: int(len(pkA[fr].get(c, []))) for c in sel[fr]}}
                       for fr, _ in FRAMES}}


def _brief(s):
    return {k: s.get(k) for k in ("n", "mean", "lo", "hi", "t", "win", "avg_win", "avg_loss", "how", "half")}


def by_exit(res, fr):
    out = []
    SB_ = res["SB"][fr]
    for k in range(len(EXITS)):
        ms = [SB_[(c, d, k)]["mean"] for c in res["sel"][fr] for d in DIRS
              if SB_[(c, d, k)]["n"] >= N_MIN_B and SB_[(c, d, k)]["mean"] is not None]
        out.append({"k": k, "exit": exit_label(k), "n_big": len(ms), "n_pos": sum(1 for m in ms if m > 0),
                    "avg_mean": float(np.mean(ms)) if ms else None,
                    "base": {nm: {lb: _brief(res["base"][fr][nm][lb][k]) for lb in res["base"][fr][nm]} for nm in ("B", "A")}})
    return out


def table_rows(res):
    out = []
    for fr, _ in FRAMES:
        for c in res["sel"][fr]:
            for d in DIRS:
                for k in range(len(EXITS)):
                    row = {"frame": fr, "cid": c, "ja": H.ja_of(c), "dir": d, "sl": EXITS[k][0], "tp": EXITS[k][1]}
                    for nm in ("B", "A"):
                        s = res["S" + nm][fr][(c, d, k)]
                        hw = s["how"] or [None] * 3
                        row.update({f"{nm}_n": s["n"], f"{nm}_mean": s["mean"], f"{nm}_lo": s["lo"], f"{nm}_hi": s["hi"],
                                    f"{nm}_win": s["win"], f"{nm}_sl_share": hw[0], f"{nm}_tp_share": hw[1], f"{nm}_time_share": hw[2]})
                    out.append(row)
    return out


def run(folder, duka_root, n_perm=N_PERM, log=print, require_registered=True):
    res = run_all(folder, duka_root, n_perm, log, require_registered)
    now = dt.datetime.now(JST)
    q = res["q"]
    titles, verdicts = verdicts_of(q, now.date().isoformat())
    keep = lambda r: {k: r.get(k) for k in ("id", "exit", "n", "mean", "lo", "hi", "t", "p", "win", "avg_win", "avg_loss", "how",
                                            "half", "placebo_p", "placebo_mean", "stage", "A")}
    frames = {}
    for fr, hours in FRAMES:
        f = q["frames"][fr]
        top = sorted([r for r in q["rows"] if r["frame"] == fr and r["n"] >= N_MIN_B and r["mean"] is not None], key=lambda r: -r["mean"])[:20]
        frames[fr] = {"hours": hours, "m": f["m"], "counts": f["counts"], "survivors": f["survivors"],
                      "best": keep(f["best"]) if f["best"] else None, "top20_B": [keep(r) for r in top],
                      "selected": res["sel"][fr], "shape_counts": res["counts"][fr], "info": res["info"][fr], "by_exit": by_exit(res, fr)}
    return {"kind": "backtest", "unit": "pips",
            "source": "手元の MT5（BigBoss）の実ティックの5分足（A）・Dukascopy の1分足 → 5分足（B）→ ドル円の1時間足と4時間足（形・ATR）と5分足（損切り・利確）・TA-Lib",
            "generated_jst": now.isoformat(timespec="minutes"), "prereg_sha256": OK.section_sha256(PREREG, SECTION),
            "tool_sha256": tool_sha256(), "talib": H.talib_info(),
            "data": {nm: res["info"]["1H"][nm]["range"] for nm in ("B", "A")}, "titles": titles, "verdict": verdict_text(q),
            "verdicts": verdicts, "progress": {k: v["n"] for k, v in verdicts.items()},
            "exits": [list(e) for e in EXITS], "hold_max_bars": HOLD_MAX, "atr_n": ATR_N,
            "q": {"m": q["m"], "k1": q["k1"], "stage1": q["stage1"], "survivors": q["survivors"],
                  "passed": [keep(r) for r in q["rows"] if r["id"] in q["stage1"]]},
            "frames": frames, "table": table_rows(res)}


def render_md(rec):
    f = lambda v: "—" if v is None else f"{v:+.2f}"
    pc = lambda v: "—" if v is None else f"{v * 100:.0f}%"
    hw = lambda h: "—" if not h or h[0] is None else f"{pc(h[0])}／{pc(h[1])}／{pc(h[2])}"
    L = [f"# {HEADING}", "",
         f"更新: {rec['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「{TAG}」・節の指紋 `{(rec.get('prereg_sha256') or '')[:12]}`・"
         f"道具の指紋 `{(rec.get('tool_sha256') or '')[:12]}`・TA-Lib {(rec.get('talib') or {}).get('version')}）・"
         f"B（ふるい）{rec['data']['B']}・A（確かめ）{rec['data']['A']}・数字は1回あたりの費用後の pips", "",
         f"**判定（費用後）：{rec['verdict']}**", ""]
    for fr, _ in FRAMES:
        F = rec["frames"][fr]
        inf = F["info"]
        L += [f"## {FRAME_JA[fr]}", "",
              f"- 選ばれた形 {len(F['selected'])} 個・m {F['m']:,}／数えられる足 B {inf['B']['countable']:,}・A {inf['A']['countable']:,}／"
              f"ATR の中央値 B {f(inf['B']['atr_median_pips'])}・A {f(inf['A']['atr_median_pips'])}pips／"
              f"スプレッドの中央値 B {f(inf['B']['spread_median_pips'])}・A {f(inf['A']['spread_median_pips'])}pips",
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
              "| 足 | 形 | 向き | 出口 | B 回数 | B 費用後 | 偽薬 p | A 回数 | A 費用後（95%の幅） | A 前半／後半 | 判定 |",
              "|---|---|---|---|---:|---|---:|---:|---|---|---|"]
        for r in rec["q"]["passed"]:
            fr, cid, d, _ = r["id"].split(":")
            a = r.get("A") or {}
            ah = a.get("half") or [None, None]
            L.append(f"| {FRAME_JA[fr]} | {H.ja_of(cid)} | {d} | {r['exit']} | {r['n']:,} | {f(r['mean'])} | {r['placebo_p']} | {a.get('n', '—')} | "
                     f"{f(a.get('mean'))}〔{f(a.get('lo'))}〜{f(a.get('hi'))}〕 | {f(ah[0])}／{f(ah[1])} | {r['stage']} |")
        L.append("")
    L += ["---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。数えたのは TA-Lib の定義の形を、ドル円の1時間足と4時間足で、"
          "ATR の倍数の損切り・利確と48本の時間切れで出たものだけです（トレンドの向きや形の足の高値・安値に置く損切りは入れていません）。"]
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
