# -*- coding: utf-8 -*-
"""CKH ろうそく足パターンの一覧（TA-Lib の61種）はポンド円の1時間足で効くか。2026-12-13 登録・PILLAR_PREREG.md「CKH」。

オーナー「ポンド円のみで1時間足で同じ検証をしてください。」（CK のすぐあと・テクニカルの区切りの例外＝オーナーの依頼）

CK（candle5_lab.py）の写し。違うのは次の所だけ（ほかの決まり・数え方・判定は CK と同じ＝全文は PILLAR_PREREG.md「CKH」）:
- ペア＝ポンド円だけ（PAIRS）
- 足＝1時間足。手元の5分足（A＝MT5・B＝Dukascopy、B のスプレッドの下限は CK と同じ）を UTC の毎時0分で区切って組み直す
  （その時間の5分足が6本以上ある時だけ・始値とスプレッド＝最初の5分足・高値と安値＝最大と最小・終値＝最後の5分足）
- 途切れない並び＝となりの1時間足との間がちょうど1時間。持つ時間＝6本＝6時間（1・3・12本＝1・3・12時間は読むだけ）
- 読み込みは CK と同じ部品（kata1_lab.read_mt5／read_duka）をポンド円だけ。出力の名前（candle1h-lab.json・research/candle1h/）

⚠️ データは手元にだけある＝**手元で1回だけ**回す。
実行（手元・先に `pip install TA-Lib`）:
  python candle1h_lab.py check --dir C:\\mt5run --duka C:\\mt5run\\duka_fx   （足・並び・形の数だけ。損益は数えない・何も書き出さない）
  python candle1h_lab.py run   --dir C:\\mt5run --duka C:\\mt5run\\duka_fx   （本番・1回だけ → candle1h-lab.json（送る）・
                                                                           research/candle1h/candle1h-result.md と candle1h-table.csv（手元））
研究の記録です。投資助言ではありません。
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
import zlib

import numpy as np
import pandas as pd

import kata1_lab as K
import oikawa_lab as OK
import screen_judge as J

try:                                   # TA-Lib は check と run のときだけ要る（読み込みだけならテストの部品は動く）
    import talib
except ImportError:                    # pragma: no cover
    talib = None

# ════════════════════ 事前登録の値（PILLAR_PREREG.md「CK」） ════════════════════
PAIRS = ("GBPJPY",)                    # ポンド円だけ（オーナーの依頼）
JST = K.JST
SEEN_START = K.SEEN_START              # A＝MT5（BigBoss）の5分足 2022-06-01〜＝確かめ
OLD = K.OLD                            # B＝Dukascopy の1分足 → 5分足 2017-01-01〜2022-05-31＝ふるい
SPLIT_B = "2019-10-01"                 # B の前半＝〜2019-09-30／後半＝2019-10-01〜（SB と同じ）
SPLIT_A = "2024-08-01"                 # A の前半＝〜2024-07-31／後半＝2024-08-01〜（SB と同じ）
H_MAIN = 6                             # 判定は6本（6時間）
HORIZONS = (1, 3, 6, 12)               # 読むだけ：1・3・6・12時間
H_MAX = max(HORIZONS)                  # t から t+1+12 までが同じ並びの中にある足だけ数える（どの本数でも同じ集まり）
BAR_NS = 3600 * 10 ** 9                # 1時間（ns）＝となりとの差がちょうどこれなら同じ並び
MIN5_PER_H = 6                         # その時間の5分足が6本未満なら1時間足を作らない（CP と同じ）
SPREAD_MAX = 2.5                       # 入る足のスプレッドがこれより広ければ数えない（pips）
N_PATTERNS = 61
N_MIN_B, N_MIN_A = 200, 100
Q = 0.05                               # ベンヤミニ・ホッホベルクの水準
M_Q1 = N_PATTERNS * 2 * 2              # 主の問いの検定の数＝形61 × 符号2 × 向き2＝244（前もって固定）
M_Q2 = N_PATTERNS * 2                  # 副の問いの検定の数＝形61 × 符号2＝122（前もって固定）
ALPHA = 0.05
N_PERM = 1000
SEED = 20261213
PREREG = "PILLAR_PREREG.md"
SECTION = "## CKH ろうそく足パターンの一覧"
OUT_JSON = "candle1h-lab.json"
OUT_MD = os.path.join("research", "candle1h", "candle1h-result.md")
OUT_CSV = os.path.join("research", "candle1h", "candle1h-table.csv")
TAG = "CKH"
HEADING = "CKH ろうそく足パターンの一覧（TA-Lib の61種）はポンド円の1時間足で効くか"
TITLE = ("ろうそく足パターンの一覧（TA-Lib の61種）をポンド円の1時間足で：形が出た次の足で入り6時間後に出る（向きは形どおりと逆の両方・"
         "昔の期間でふるい→最近の期間で確かめ・過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足から組んだ1時間足）")
DIRS = ("順", "逆")
BANDS = ("東京", "欧州", "NY", "早朝")  # 入る足の日本時間：8〜14時台／15〜20時台／21〜翌1時台／2〜7時台
BASELINES = {"陽線の次に買い": "BASE_UP", "陰線の次に売り": "BASE_DOWN", "全部の足で買い": "BASE_ALL"}

# 呼び名（目安・読むためだけ。判定には使わない）
JA = {
    "CDL2CROWS": "二羽烏", "CDL3BLACKCROWS": "黒三兵（三羽烏）", "CDL3INSIDE": "スリー・インサイド（はらみ線＋確かめ）",
    "CDL3LINESTRIKE": "スリー・ライン・ストライク", "CDL3OUTSIDE": "スリー・アウトサイド（包み線＋確かめ）",
    "CDL3STARSINSOUTH": "南の三つ星", "CDL3WHITESOLDIERS": "赤三兵", "CDLABANDONEDBABY": "捨て子線",
    "CDLADVANCEBLOCK": "赤三兵の先詰まり", "CDLBELTHOLD": "寄り付き坊主", "CDLBREAKAWAY": "ブレイクアウェイ",
    "CDLCLOSINGMARUBOZU": "大引け坊主", "CDLCONCEALBABYSWALL": "小つばめ包み", "CDLCOUNTERATTACK": "出会い線",
    "CDLDARKCLOUDCOVER": "かぶせ線", "CDLDOJI": "十字線", "CDLDOJISTAR": "十字星", "CDLDRAGONFLYDOJI": "トンボ",
    "CDLENGULFING": "包み線（抱き線）", "CDLEVENINGDOJISTAR": "宵の十字星", "CDLEVENINGSTAR": "宵の明星",
    "CDLGAPSIDESIDEWHITE": "並び赤（窓のあとの並んだ陽線）", "CDLGRAVESTONEDOJI": "トウバ", "CDLHAMMER": "カラカサ（ハンマー）",
    "CDLHANGINGMAN": "首吊り線", "CDLHARAMI": "はらみ線", "CDLHARAMICROSS": "はらみ寄せ線（はらみ十字）", "CDLHIGHWAVE": "高波（ハイウェーブ）",
    "CDLHIKKAKE": "ひっかけ", "CDLHIKKAKEMOD": "ひっかけ（修正版）", "CDLHOMINGPIGEON": "小鳩返し", "CDLIDENTICAL3CROWS": "同時三羽",
    "CDLINNECK": "入り首線", "CDLINVERTEDHAMMER": "逆カラカサ（トンカチ）", "CDLKICKING": "蹴り出し",
    "CDLKICKINGBYLENGTH": "蹴り出し（長い方の向き）", "CDLLADDERBOTTOM": "はしご底", "CDLLONGLEGGEDDOJI": "足長十字",
    "CDLLONGLINE": "大陽線・大陰線", "CDLMARUBOZU": "丸坊主", "CDLMATCHINGLOW": "二点底（同じ終値の安値）", "CDLMATHOLD": "マット・ホールド",
    "CDLMORNINGDOJISTAR": "明けの十字星", "CDLMORNINGSTAR": "明けの明星", "CDLONNECK": "あて首線", "CDLPIERCING": "切り込み線",
    "CDLRICKSHAWMAN": "人力車（真ん中の足長十字）", "CDLRISEFALL3METHODS": "上げ三法・下げ三法", "CDLSEPARATINGLINES": "振り分け線",
    "CDLSHOOTINGSTAR": "流れ星", "CDLSHORTLINE": "小陽線・小陰線", "CDLSPINNINGTOP": "コマ", "CDLSTALLEDPATTERN": "三兵の思案星",
    "CDLSTICKSANDWICH": "スティック・サンドイッチ", "CDLTAKURI": "たくり線", "CDLTASUKIGAP": "窓のあとのタスキ", "CDLTHRUSTING": "差し込み線",
    "CDLTRISTAR": "三つ星（十字線3本）", "CDLUNIQUE3RIVER": "ユニーク・スリー・リバー", "CDLUPSIDEGAP2CROWS": "上放れ二羽烏",
    "CDLXSIDEGAP3METHODS": "窓の三法",
}
assert len(JA) == N_PATTERNS


def pip(p):
    return OK.pip(p)


def cid_of(name, sign):
    return f"{name}{'+' if sign > 0 else '-'}"


def all_cids(names):
    """候補の並び（前もって固定）＝形の名前の順 × 符号（＋, −）"""
    return [cid_of(n, s) for n in names for s in (1, -1)]


def ja_of(cid):
    if cid in BASELINES.values():
        return next(k for k, v in BASELINES.items() if v == cid)
    name, sign = cid[:-1], cid[-1]
    return f"{JA.get(name, name)}（{'買いの形' if sign == '+' else '売りの形'}）"


# ════════════════════ TA-Lib ════════════════════

def pattern_names():
    """TA-Lib の Pattern Recognition の関数の名前（61個でなければ止める）"""
    if talib is None:
        raise SystemExit("🚨 TA-Lib が入っていない＝数えない（pip install TA-Lib）")
    names = sorted(talib.get_function_groups()["Pattern Recognition"])
    if len(names) != N_PATTERNS:
        raise SystemExit(f"🚨 TA-Lib のろうそく足の関数が {len(names)} 個（登録は {N_PATTERNS} 個）＝数えない")
    unknown = [n for n in names if n not in JA]
    if unknown:
        raise SystemExit(f"🚨 登録に無い関数 {unknown}＝数えない")
    return names


def talib_info():
    if talib is None:
        return None
    ta = getattr(talib, "__ta_version__", b"")
    return {"version": getattr(talib, "__version__", None), "ta_version": ta.decode() if isinstance(ta, bytes) else str(ta),
            "n_patterns": len(talib.get_function_groups()["Pattern Recognition"])}


def pattern_sign(fn, P):
    """1つの形の関数 → 足ごとの符号（+1／0／−1）。途切れない並びごとに呼ぶ＝並びをまたいだ形は作らない"""
    out = np.zeros(len(P["o"]), np.int8)
    for a, b in P["bounds"]:
        if b - a < 2:
            continue
        r = fn(P["o"][a:b], P["h"][a:b], P["l"][a:b], P["c"][a:b])
        out[a:b] = np.sign(np.nan_to_num(np.asarray(r, float))).astype(np.int8)
    return out


# ════════════════════ 足の下ごしらえ ════════════════════

def segment_bounds(T):
    """時刻（ns・昇順）→ (足ごとの「並びの最後の足の番号」, [(並びの最初, 最後+1), …])。となりとの差がちょうど1時間なら同じ並び"""
    n = len(T)
    if n == 0:
        return np.zeros(0, np.int64), []
    brk = np.nonzero(np.diff(T) != BAR_NS)[0] + 1
    starts = np.r_[0, brk].astype(np.int64)
    ends = np.r_[brk, n].astype(np.int64)
    last = np.repeat(ends - 1, ends - starts)
    return last, list(zip(starts.tolist(), ends.tolist()))


def band_of(hour):
    """日本時間の時 → 時間帯の番号（BANDS の順）"""
    h = np.asarray(hour)
    return np.where((h >= 8) & (h <= 14), 0, np.where((h >= 15) & (h <= 20), 1, np.where((h >= 21) | (h <= 1), 2, 3))).astype(np.int8)


def prepare(bars, p, split):
    """1ペアの1時間足（to_hourly の出力・UTC・open high low close so）→ 数えるための配列。
    valid＝その足 t で形が出たら数える（t+1+12 まで同じ並び・t+1 のスプレッド ≤ 2.5pips・値がそろっている）"""
    b = bars[["open", "high", "low", "close", "so"]].astype(float)
    b = b[np.isfinite(b[["open", "high", "low", "close"]].to_numpy()).all(axis=1)]
    b = b[~b.index.duplicated(keep="first")].sort_index()
    idx = pd.DatetimeIndex(b.index).as_unit("ns")
    T = idx.asi8
    n = len(T)
    last, bounds = segment_bounds(T)
    o, h, l, c, so = (b[k].to_numpy(float) for k in ("open", "high", "low", "close", "so"))
    pp = pip(p)
    i = np.arange(n)
    nxt = np.minimum(i + 1, max(n - 1, 0))
    valid = (i + 1 + H_MAX <= last) if n else np.zeros(0, bool)
    sp_in = so[nxt] if n else np.zeros(0)
    valid &= np.isfinite(sp_in) & (sp_in <= SPREAD_MAX * pp + 1e-12)
    before = {}
    for H in HORIZONS:
        x = np.minimum(i + 1 + H, max(n - 1, 0))
        before[H] = ((o[x] - o[nxt]) / pp) if n else np.zeros(0)
    x6 = np.minimum(i + 1 + H_MAIN, max(n - 1, 0))
    after_long = before[H_MAIN] - (sp_in / pp if n else 0)
    after_short = -before[H_MAIN] - (so[x6] / pp if n else 0)
    valid &= np.isfinite(after_long) & np.isfinite(after_short)
    jst = idx.tz_convert(JST)
    if n:
        iso = jst.isocalendar()
        week = (iso["year"].to_numpy(np.int64) * 100 + iso["week"].to_numpy(np.int64)).astype(np.int32)
    else:
        week = np.zeros(0, np.int32)
    first = (T < pd.Timestamp(split, tz=JST).value) if n else np.zeros(0, bool)
    band = band_of(jst.hour.to_numpy()[nxt]) if n else np.zeros(0, np.int8)
    f32 = lambda a: np.where(valid, a, np.nan).astype(np.float32)
    return {"pair": p, "n": n, "idx": idx, "o": o, "h": h, "l": l, "c": c, "bounds": bounds, "valid": valid,
            "before": {H: f32(before[H]) for H in HORIZONS}, "after_long": f32(after_long), "after_short": f32(after_short),
            "week": week, "first": first, "band": band, "spread_pips": (sp_in / pp).astype(np.float32) if n else np.zeros(0, np.float32)}


# ════════════════════ 数える ════════════════════

def cstats(r, wk):
    """週ごとのまとまりの幅（screen_judge.cluster_stats と同じ式）。p1＝平均がプラスかの片側・p2＝0と違うかの両側"""
    r = np.asarray(r, float)
    n = len(r)
    out = {"n": int(n), "mean": None, "se": None, "lo": None, "hi": None, "t": None, "p1": 1.0, "p2": 1.0, "win": None}
    if n == 0:
        return out
    mean = float(r.mean())
    _, inv = np.unique(np.asarray(wk), return_inverse=True)
    s = np.bincount(inv, weights=r)
    cnt = np.bincount(inv).astype(float)
    g = len(s)
    if g < 2:
        se = math.inf
    else:
        u = s - mean * cnt
        se = math.sqrt(g / (g - 1) * float(np.sum(u * u))) / n
    if se == 0:
        t = math.inf if mean > 0 else (-math.inf if mean < 0 else 0.0)
    else:
        t = mean / se
    if math.isfinite(t):
        p1, p2 = 0.5 * math.erfc(t / math.sqrt(2)), math.erfc(abs(t) / math.sqrt(2))
    else:
        p1, p2 = (0.0 if t > 0 else 1.0), (0.0 if t != 0 else 1.0)
    out.update(mean=mean, se=se, lo=mean - J.Z95 * se, hi=mean + J.Z95 * se, t=t, p1=p1, p2=p2, win=float((r > 0).mean()))
    return out


def _m(a):
    return float(np.mean(a)) if len(a) else None


def gather(P, picks, d):
    """picks＝{ペア: 足の番号の配列}・d＝順の向き（+1 買い／−1 売り）→ 1つの候補の数字の並び"""
    keys = ("b1", "b3", "b6", "b12", "af", "ar", "wk", "first", "band", "pair")
    parts = {k: [] for k in keys}
    for pi, p in enumerate(PAIRS):
        ix = picks.get(p)
        if ix is None or not len(ix):
            continue
        Q_ = P[p]
        for H in HORIZONS:
            parts[f"b{H}"].append(d * Q_["before"][H][ix].astype(float))
        al, as_ = Q_["after_long"][ix].astype(float), Q_["after_short"][ix].astype(float)
        parts["af"].append(al if d > 0 else as_)
        parts["ar"].append(as_ if d > 0 else al)
        parts["wk"].append(Q_["week"][ix])
        parts["first"].append(Q_["first"][ix])
        parts["band"].append(Q_["band"][ix])
        parts["pair"].append(np.full(len(ix), pi, np.int8))
    return {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in parts.items()}


def cand_stats(P, picks, d):
    """1つの候補（形×符号）の数字。順の向き d で、費用前（1・3・6・12本）・費用後（順・逆・6本）・前半後半・ペア別・時間帯別"""
    g = gather(P, picks, d)
    n = len(g["af"])
    first = g["first"].astype(bool) if n else np.zeros(0, bool)
    out = {"n": int(n), "d": int(d), "counts": {p: int(len(picks.get(p, ()))) for p in PAIRS if len(picks.get(p, ()))}}
    out["before"] = {str(H): _m(g[f"b{H}"]) for H in HORIZONS}
    out["q2"] = cstats(g["b6"], g["wk"])
    out["q2_half"] = [_m(g["b6"][first]), _m(g["b6"][~first])]
    for k, key in (("順", "af"), ("逆", "ar")):
        out[k] = cstats(g[key], g["wk"])
        out[k + "_half"] = [_m(g[key][first]), _m(g[key][~first])]
    out["by_pair"] = {p: {"n": int((g["pair"] == pi).sum()), "before6": _m(g["b6"][g["pair"] == pi]), "after": _m(g["af"][g["pair"] == pi])}
                      for pi, p in enumerate(PAIRS) if (g["pair"] == pi).any()}
    out["by_band"] = {bn: {"n": int((g["band"] == bi).sum()), "before6": _m(g["b6"][g["band"] == bi]), "after": _m(g["af"][g["band"] == bi])}
                      for bi, bn in enumerate(BANDS) if (g["band"] == bi).any()}
    return out


def collect(P, names, log=None):
    """全部の形 → {候補: 数字}。出なかった候補は入れない（判定では回数0として扱う）。基準（形なし）も同じ数え方で足す"""
    S = {}
    for k, name in enumerate(names):
        fn = getattr(talib, name)
        picks = {1: {}, -1: {}}
        for p in PAIRS:
            if not P[p]["n"]:
                continue
            s = pattern_sign(fn, P[p])
            for sg in (1, -1):
                picks[sg][p] = np.nonzero((s == sg) & P[p]["valid"])[0]
        for sg in (1, -1):
            if sum(len(v) for v in picks[sg].values()):
                S[cid_of(name, sg)] = cand_stats(P, picks[sg], sg)
        if log and (k + 1) % 10 == 0:
            log(f"  … {k + 1}/{len(names)}")
    base = {}
    for label, cid in BASELINES.items():
        picks, d = {}, (-1 if cid == "BASE_DOWN" else 1)
        for p in PAIRS:
            if not P[p]["n"]:
                continue
            o, c = P[p]["o"], P[p]["c"]
            m = (c > o) if cid == "BASE_UP" else ((c < o) if cid == "BASE_DOWN" else np.ones(len(o), bool))
            picks[p] = np.nonzero(m & P[p]["valid"])[0]
        base[cid] = cand_stats(P, picks, d)
    return S, base


def placebo(P, counts, side, real_mean, tid, n_perm=N_PERM):
    """偽薬：同じペアに同じ回数、数えられる足をでたらめに選ぶ（同じ向き・6本・費用後）→ (偽薬の平均が本物以上の割合, 偽薬の平均)"""
    rng = np.random.default_rng([SEED, zlib.crc32(tid.encode("utf-8"))])
    total = sum(counts.values())
    if not total or n_perm <= 0:
        return None, None
    sums = np.zeros(n_perm)
    for p in PAIRS:
        k = counts.get(p, 0)
        if not k:
            continue
        pool = (P[p]["after_long"] if side > 0 else P[p]["after_short"])[P[p]["valid"]].astype(float)
        if not len(pool):
            return None, None
        chunk = max(1, min(n_perm, 2_000_000 // k))
        for a in range(0, n_perm, chunk):
            b = min(n_perm, a + chunk)
            sums[a:b] += pool[rng.integers(0, len(pool), size=(b - a, k))].sum(axis=1)
    means = sums / total
    return float((means >= real_mean).mean()), float(means.mean())


# ════════════════════ 判定 ════════════════════

def _get(S, cid, key):
    s = S.get(cid)
    return (s or {}).get(key) or cstats([], [])


def judge_q1(SBs, SAs, PB, cids, n_perm=N_PERM):
    """主の問い（費用後）。tests＝候補×向き（m＝244 固定）"""
    tests = [(c, d) for c in cids for d in DIRS]
    if len(tests) != M_Q1:
        raise SystemExit(f"🚨 主の問いの検定の数が {len(tests)}（登録は {M_Q1}）")
    st = [_get(SBs, c, d) for c, d in tests]
    pv = [s["p1"] if s["n"] >= N_MIN_B else 1.0 for s in st]
    bh = J.bh_pass(pv, M_Q1, Q)
    rows, stage1 = [], []
    for (c, d), s, b, p in zip(tests, st, bh, pv):
        half = (SBs.get(c) or {}).get(d + "_half") or [None, None]
        row = {"id": f"{c}:{d}", "cid": c, "dir": d, "n": s["n"], "mean": s["mean"], "lo": s["lo"], "hi": s["hi"], "t": s["t"], "p": p,
               "win": s["win"], "half": half, "bh": bool(b), "placebo_p": None, "placebo_mean": None, "stage": None}
        if s["n"] < N_MIN_B:
            row["stage"] = "件数不足"
        elif not b:
            row["stage"] = "多重検定で落ちた"
        elif not (half[0] is not None and half[1] is not None and half[0] > 0 and half[1] > 0):
            row["stage"] = "前半と後半で割れた"
        else:
            sb = SBs[c]
            side = sb["d"] if d == "順" else -sb["d"]
            pp_, pm = placebo(PB, sb["counts"], side, s["mean"], row["id"], n_perm)
            row["placebo_p"], row["placebo_mean"] = pp_, pm
            if pp_ is None or pp_ >= ALPHA:
                row["stage"] = "でたらめな足と差なし"
            else:
                row["stage"] = "ふるいを通った"
                stage1.append(row)
        rows.append(row)
    k1 = len(stage1)
    for row in stage1:
        a = _get(SAs, row["cid"], row["dir"])
        ah = (SAs.get(row["cid"]) or {}).get(row["dir"] + "_half") or [None, None]
        row["A"] = {"n": a["n"], "mean": a["mean"], "lo": a["lo"], "hi": a["hi"], "t": a["t"], "p": a["p1"], "win": a["win"], "half": ah}
        if a["n"] < N_MIN_A:
            row["stage"] = "最近の期間は検定不能"
        elif not (a["p1"] < ALPHA / k1):
            row["stage"] = "最近の期間で消えた"
        elif not (ah[0] is not None and ah[1] is not None and ah[0] > 0 and ah[1] > 0):
            row["stage"] = "最近の期間の前半と後半で割れた"
        else:
            row["stage"] = "両方の期間で残った"
    survivors = [r for r in rows if r["stage"] == "両方の期間で残った"]
    counts = {}
    for r in rows:
        counts[r["stage"]] = counts.get(r["stage"], 0) + 1
    big = [r for r in rows if r["n"] >= N_MIN_B and r["mean"] is not None]
    best = max(big, key=lambda r: r["mean"]) if big else None
    return {"m": M_Q1, "k1": k1, "rows": rows, "stage1": [r["id"] for r in stage1], "survivors": [r["id"] for r in survivors],
            "counts": counts, "best": best}


def judge_q2(SBs, SAs, cids):
    """副の問い（費用前の予測力・順の向き・両側）。m＝122 固定"""
    if len(cids) != M_Q2:
        raise SystemExit(f"🚨 副の問いの検定の数が {len(cids)}（登録は {M_Q2}）")
    st = [_get(SBs, c, "q2") for c in cids]
    pv = [s["p2"] if s["n"] >= N_MIN_B else 1.0 for s in st]
    bh = J.bh_pass(pv, M_Q2, Q)
    rows, stage1 = [], []
    for c, s, b, p in zip(cids, st, bh, pv):
        half = (SBs.get(c) or {}).get("q2_half") or [None, None]
        sgn = 0 if not s["mean"] else (1 if s["mean"] > 0 else -1)
        same = lambda h: h is not None and sgn != 0 and h * sgn > 0
        row = {"id": c, "n": s["n"], "mean": s["mean"], "lo": s["lo"], "hi": s["hi"], "t": s["t"], "p": p, "half": half, "bh": bool(b), "stage": None}
        if s["n"] < N_MIN_B:
            row["stage"] = "件数不足"
        elif not b:
            row["stage"] = "多重検定で落ちた"
        elif not (same(half[0]) and same(half[1])):
            row["stage"] = "前半と後半で割れた"
        else:
            row["stage"] = "ふるいを通った"
            stage1.append(row)
        rows.append(row)
    k2 = len(stage1)
    for row in stage1:
        a = _get(SAs, row["id"], "q2")
        ah = (SAs.get(row["id"]) or {}).get("q2_half") or [None, None]
        sgn = 1 if row["mean"] > 0 else -1
        row["A"] = {"n": a["n"], "mean": a["mean"], "lo": a["lo"], "hi": a["hi"], "t": a["t"], "p": a["p2"], "half": ah}
        if a["n"] < N_MIN_A:
            row["stage"] = "最近の期間は検定不能"
        elif not (a["mean"] is not None and a["mean"] * sgn > 0 and a["p2"] < ALPHA / k2):
            row["stage"] = "最近の期間で消えた"
        elif not all(h is not None and h * sgn > 0 for h in ah):
            row["stage"] = "最近の期間の前半と後半で割れた"
        else:
            row["stage"] = "両方の期間で確かめられた"
    counts = {}
    for r in rows:
        counts[r["stage"]] = counts.get(r["stage"], 0) + 1
    return {"m": M_Q2, "k2": k2, "rows": rows, "stage1": [r["id"] for r in stage1],
            "confirmed": [r["id"] for r in rows if r["stage"] == "両方の期間で確かめられた"], "counts": counts}


def verdict_text(q1, q2):
    s1 = (f"費用後も両方の期間で残った形 {len(q1['survivors'])} 個＝オーナーに諮る" if q1["survivors"]
          else "費用後に残った形なし（61種・244通り）＝ストップ")
    s2 = f"費用前に向きを当てる力が両方の期間で確かめられた形 {len(q2['confirmed'])} 個（儲かるという意味ではない）"
    return s1, s2


def verdicts_of(q1, today):
    """検証済みリストの行。残った形があれば1つずつ「plus」・全体の行（CK）はいつも「stop」"""
    titles, v = {TAG: TITLE}, {}
    best = q1["best"]
    base = {"status": "stop", "decided_on": today, "n": best["n"] if best else 0, "mean": best["mean"] if best else None,
            "lo": best["lo"] if best else None, "hi": best["hi"] if best else None}
    bj = f"{ja_of(best['cid'])}・{best['dir']}" if best else "—"
    if q1["survivors"]:
        base["reason"] = (f"61種・244通りのうち両方の期間で残ったのは {len(q1['survivors'])} 個（別の行）。ほかはストップ"
                          f"（数字は昔の期間でいちばん良かった {bj}・過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足から組んだポンド円の1時間足）")
        for r in q1["rows"]:
            if r["stage"] != "両方の期間で残った":
                continue
            key = f"{TAG}-{r['cid']}{r['dir']}"
            titles[key] = f"{ja_of(r['cid'])}を{r['dir']}の向きで（ポンド円の1時間足・次の足で入り6時間後に出る・CKH で両方の期間で残った）"
            a = r["A"]
            v[key] = {"status": "plus", "decided_on": today, "n": a["n"], "mean": a["mean"], "lo": a["lo"], "hi": a["hi"],
                      "reason": "両方の期間で費用後プラス（過去のデータ・1回だけ）＝前向きの登録はオーナーに諮る"}
    else:
        base["reason"] = (f"費用後に残った形なし（61種・244通り・数字は昔の期間でいちばん良かった {bj}・"
                          "過去のデータ・1回だけ・手元の MT5 と Dukascopy の5分足から組んだポンド円の1時間足）")
    v[TAG] = base
    return titles, v


# ════════════════════ 読み込み・実行 ════════════════════

def load_all(folder, duka_root):
    """CK（SB）と同じ読み方をポンド円だけ＝A＝MT5 の5分足・B＝Dukascopy の5分足、
    B のスプレッドは A の同じペア・同じ時間（日本時間）の足の始まりのスプレッドの中央値を下限（series_break_lab.load_all と同じ式）→ 5分足"""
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


def to_hourly(b5):
    """5分足（UTC・open high low close so）→ (1時間足, 件数)。UTC の毎時0分で区切る（日本時間も MT5 のサーバー時間も時ちょうどの区切り）。
    その時間の5分足が MIN5_PER_H 本以上ある時だけ作る。始値とスプレッド＝その時間の最初の5分足の始値と始まりのスプレッド・
    高値と安値＝最大と最小・終値＝最後の5分足の終値"""
    cols = ["open", "high", "low", "close", "so"]
    b = b5[cols].astype(float)
    b = b[np.isfinite(b[["open", "high", "low", "close"]].to_numpy()).all(axis=1)]
    b = b[~b.index.duplicated(keep="first")].sort_index()
    if not len(b):
        empty = pd.DataFrame({k: pd.Series(dtype=float) for k in cols}, index=pd.DatetimeIndex([], tz="UTC"))
        return empty, {"bars5": 0, "hours": 0, "hours_short": 0}
    T = pd.DatetimeIndex(b.index).as_unit("ns").asi8
    key = T // BAR_NS
    uk, first, cnt = np.unique(key, return_index=True, return_counts=True)
    last = first + cnt - 1
    o, h, l, c, so = (b[k].to_numpy(float) for k in cols)
    H = pd.DataFrame({"open": o[first], "high": np.maximum.reduceat(h, first), "low": np.minimum.reduceat(l, first),
                      "close": c[last], "so": so[first]},
                     index=pd.DatetimeIndex(uk * BAR_NS, tz="UTC").as_unit("ns"))
    ok = cnt >= MIN5_PER_H
    return H[ok], {"bars5": int(len(b)), "hours": int(len(uk)), "hours_short": int((~ok).sum())}


def hourly_all(seen5, old5):
    """ペアごとの5分足 → 1時間足（A・B）と件数"""
    seen, old, rep = {}, {}, {"A": {}, "B": {}}
    for p in PAIRS:
        seen[p], rep["A"][p] = to_hourly(seen5[p])
        old[p], rep["B"][p] = to_hourly(old5[p])
    return seen, old, rep


def tool_sha256():
    with open(os.path.abspath(__file__), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def _range(P):
    full = [Q_["idx"] for Q_ in P.values() if Q_["n"]]
    if not full:
        return "なし"
    return f"{str(min(i.min() for i in full))[:10]}〜{str(max(i.max() for i in full))[:10]}"


def _need_bars(seen, old):
    miss = [f"A:{p}" for p in PAIRS if not len(seen.get(p, ()))] + [f"B:{p}" for p in PAIRS if not len(old.get(p, ()))]
    return miss


def check(folder, duka_root):
    """足・並び・数えられる足・形の数だけ（損益は数えない・何も書き出さない）"""
    names = pattern_names()
    seen, old, hrep = hourly_all(*load_all(folder, duka_root))
    rep = {"prereg_sha256": OK.section_sha256(PREREG, SECTION), "tool_sha256": tool_sha256(), "talib": talib_info(),
           "missing": _need_bars(seen, old), "hourly": hrep}
    for name, bars, split in (("B", old, SPLIT_B), ("A", seen, SPLIT_A)):
        P = {p: prepare(bars[p], p, split) for p in PAIRS}
        sig = {}
        for nm in names:
            fn = getattr(talib, nm)
            for p in PAIRS:
                if not P[p]["n"]:
                    continue
                s = pattern_sign(fn, P[p])
                for sg in (1, -1):
                    k = int(((s == sg) & P[p]["valid"]).sum())
                    if k:
                        sig[cid_of(nm, sg)] = sig.get(cid_of(nm, sg), 0) + k
        nmin = N_MIN_B if name == "B" else N_MIN_A
        rep[name] = {"range": _range(P),
                     "bars": {p: int(P[p]["n"]) for p in PAIRS}, "segments": {p: len(P[p]["bounds"]) for p in PAIRS},
                     "countable": {p: int(P[p]["valid"].sum()) for p in PAIRS},
                     "spread_median_pips": {p: (float(np.nanmedian(P[p]["spread_pips"][P[p]["valid"]])) if P[p]["valid"].any() else None)
                                            for p in PAIRS},
                     "countable_first_half": int(sum((P[p]["valid"] & P[p]["first"]).sum() for p in PAIRS)),
                     "fired": len(sig), f"n_ge_{nmin}": sum(1 for v in sig.values() if v >= nmin), "signals_total": int(sum(sig.values())),
                     "signals": dict(sorted(sig.items()))}
    return rep


def run_all(folder, duka_root, n_perm=N_PERM, log=print):
    names = pattern_names()
    cids = all_cids(names)
    seen, old, hrep = hourly_all(*load_all(folder, duka_root))
    miss = _need_bars(seen, old)
    if miss:
        raise SystemExit(f"🚨 足が無いペア {miss}＝読み込みの失敗＝数えない")
    log("B（ふるい）を数える")
    PB = {p: prepare(old[p], p, SPLIT_B) for p in PAIRS}
    SBs, baseB = collect(PB, names, log)
    log("A（確かめ）を数える")
    PA = {p: prepare(seen[p], p, SPLIT_A) for p in PAIRS}
    SAs, baseA = collect(PA, names, log)
    q1 = judge_q1(SBs, SAs, PB, cids, n_perm)
    q2 = judge_q2(SBs, SAs, cids)
    spread = {nm: {p: (float(np.nanmedian(P[p]["spread_pips"][P[p]["valid"]])) if P[p]["valid"].any() else None) for p in PAIRS}
              for nm, P in (("B", PB), ("A", PA))}
    return {"names": names, "cids": cids, "SB": SBs, "SA": SAs, "base": {"B": baseB, "A": baseA}, "q1": q1, "q2": q2, "spread": spread,
            "data": {"A": _range(PA), "B": _range(PB)}, "hourly": hrep,
            "countable": {"B": int(sum(PB[p]["valid"].sum() for p in PAIRS)), "A": int(sum(PA[p]["valid"].sum() for p in PAIRS))}}


def _brief(s, keys=("n", "mean", "lo", "hi", "t", "win")):
    return {k: s.get(k) for k in keys} if s else None


def table_rows(res):
    """全部の候補の表（CSV と記録の table）"""
    out = []
    for c in res["cids"]:
        b, a = res["SB"].get(c) or {}, res["SA"].get(c) or {}
        row = {"cid": c, "ja": ja_of(c)}
        for nm, s in (("B", b), ("A", a)):
            row[f"{nm}_n"] = s.get("n", 0)
            for H in HORIZONS:
                row[f"{nm}_before{H}"] = (s.get("before") or {}).get(str(H))
            row[f"{nm}_before6_t"] = (s.get("q2") or {}).get("t")
            for d in DIRS:
                row[f"{nm}_after_{d}"] = (s.get(d) or {}).get("mean")
                row[f"{nm}_after_{d}_lo"] = (s.get(d) or {}).get("lo")
                row[f"{nm}_after_{d}_hi"] = (s.get(d) or {}).get("hi")
            row[f"{nm}_win_順"] = (s.get("順") or {}).get("win")
        out.append(row)
    return out


def run(folder, duka_root, n_perm=N_PERM, log=print):
    res = run_all(folder, duka_root, n_perm, log)
    now = dt.datetime.now(JST)
    q1, q2 = res["q1"], res["q2"]
    s1, s2 = verdict_text(q1, q2)
    titles, verdicts = verdicts_of(q1, now.date().isoformat())
    keep = lambda r: {k: r.get(k) for k in ("id", "n", "mean", "lo", "hi", "t", "p", "win", "half", "placebo_p", "placebo_mean", "stage", "A")}
    q1_top = sorted([r for r in q1["rows"] if r["n"] >= N_MIN_B and r["mean"] is not None], key=lambda r: -r["mean"])[:20]
    q2_top = sorted([r for r in q2["rows"] if r["n"] >= N_MIN_B and r["t"] is not None], key=lambda r: -abs(r["t"]))[:20]
    rec = {"kind": "backtest", "unit": "pips", "source": "手元の MT5（BigBoss）の実ティックの5分足（A）・Dukascopy の1分足 → 5分足（B）→ どちらもポンド円の1時間足に組み直し・TA-Lib のろうそく足61種",
           "generated_jst": now.isoformat(timespec="minutes"), "prereg_sha256": OK.section_sha256(PREREG, SECTION), "tool_sha256": tool_sha256(),
           "talib": talib_info(), "data": res["data"], "titles": titles, "verdict": s1, "verdict_q2": s2, "verdicts": verdicts,
           "progress": {TAG: verdicts[TAG]["n"]},
           "q1": {"m": q1["m"], "k1": q1["k1"], "counts": q1["counts"], "stage1": q1["stage1"], "survivors": q1["survivors"],
                  "best": keep(q1["best"]) if q1["best"] else None, "top20_B": [keep(r) for r in q1_top],
                  "passed": [keep(r) for r in q1["rows"] if r["id"] in q1["stage1"]]},
           "q2": {"m": q2["m"], "k2": q2["k2"], "counts": q2["counts"], "stage1": q2["stage1"], "confirmed": q2["confirmed"],
                  "top20_B": [keep(r) for r in q2_top], "passed": [keep(r) for r in q2["rows"] if r["id"] in q2["stage1"]]},
           "baselines": {nm: {c: {"n": s["n"], "before": s["before"], "順": _brief(s["順"]), "q2": _brief(s["q2"])} for c, s in base.items()}
                         for nm, base in res["base"].items()},
           "detail": {c: {nm: {"by_pair": (res[k].get(c) or {}).get("by_pair"), "by_band": (res[k].get(c) or {}).get("by_band")}
                          for nm, k in (("B", "SB"), ("A", "SA"))}
                      for c in sorted({r.split(":")[0] for r in q1["stage1"]} | set(q2["stage1"]))},
           "spread_median_pips": res["spread"], "countable": res["countable"], "hourly": res["hourly"],
           "fired": {"B": len(res["SB"]), "A": len(res["SA"])},
           "table": table_rows(res)}
    return rec


def render_md(rec):
    f = lambda v: "—" if v is None else f"{v:+.2f}"
    f3 = lambda v: "—" if v is None else f"{v:+.3f}"
    pc = lambda v: "—" if v is None else f"{v * 100:.1f}%"
    L = [f"# {HEADING}", "",
         f"更新: {rec.get('generated_jst')}（事前登録＝`PILLAR_PREREG.md`「{TAG}」・節の指紋 `{(rec.get('prereg_sha256') or '')[:12]}`・"
         f"道具の指紋 `{(rec.get('tool_sha256') or '')[:12]}`・TA-Lib {(rec.get('talib') or {}).get('version')}）・"
         f"B（ふるい）{rec['data']['B']}・A（確かめ）{rec['data']['A']}・数字は1回あたりの pips", "",
         f"**主の問い（費用後）：{rec['verdict']}**", "",
         f"**副の問い（費用前の予測力）：{rec['verdict_q2']}**", "",
         f"- 数えられる足 B {rec['countable']['B']:,}・A {rec['countable']['A']:,}／出た候補 B {rec['fired']['B']}・A {rec['fired']['A']}（122 のうち）",
         f"- 主の問いの内訳（244通り）：" + "／".join(f"{k} {v}" for k, v in rec["q1"]["counts"].items()),
         f"- 副の問いの内訳（122通り）：" + "／".join(f"{k} {v}" for k, v in rec["q2"]["counts"].items()), "",
         "## 主の問い：昔の期間（B）で費用後が良かった順の上位20（6本＝6時間・判定どおり）", "",
         "| 形 | 向き | B 回数 | B 費用後（95%の幅） | B 前半／後半 | 勝率 | 判定 | A 回数 | A 費用後（95%の幅） |",
         "|---|---|---:|---|---|---:|---|---:|---|"]
    for r in rec["q1"]["top20_B"]:
        cid, d = r["id"].split(":")
        a = r.get("A") or {}
        L.append(f"| {ja_of(cid)} | {d} | {r['n']:,} | {f(r['mean'])}〔{f(r['lo'])}〜{f(r['hi'])}〕 | {f(r['half'][0])}／{f(r['half'][1])} | "
                 f"{pc(r['win'])} | {r['stage']} | {a.get('n', '—')} | {f(a.get('mean'))}〔{f(a.get('lo'))}〜{f(a.get('hi'))}〕 |")
    L += ["", "## 副の問い：費用前に向きを当てる力（B で |t| が大きい順の上位20・順の向き・6本＝6時間）", "",
          "| 形 | B 回数 | B 費用前（95%の幅） | t | B 前半／後半 | 判定 | A 回数 | A 費用前（95%の幅） |",
          "|---|---:|---|---:|---|---|---:|---|"]
    for r in rec["q2"]["top20_B"]:
        a = r.get("A") or {}
        L.append(f"| {ja_of(r['id'])} | {r['n']:,} | {f(r['mean'])}〔{f(r['lo'])}〜{f(r['hi'])}〕 | {f(r['t'])} | "
                 f"{f(r['half'][0])}／{f(r['half'][1])} | {r['stage']} | {a.get('n', '—')} | {f(a.get('mean'))}〔{f(a.get('lo'))}〜{f(a.get('hi'))}〕 |")
    L += ["", "## 基準（形なし・判定しない）", "",
          "| 基準 | 期間 | 回数 | 費用前 1／3／6／12本 | 費用後（6本） |", "|---|---|---:|---|---|"]
    for nm in ("B", "A"):
        for c, s in rec["baselines"][nm].items():
            b = s["before"]
            L.append(f"| {ja_of(c)} | {nm} | {s['n']:,} | {f3(b.get('1'))}／{f3(b.get('3'))}／{f3(b.get('6'))}／{f3(b.get('12'))} | "
                     f"{f((s['順'] or {}).get('mean'))} |")
    L += ["", "## スプレッドの中央値（入る足・pips）", "",
          "| ペア | B | A |", "|---|---:|---:|"]
    for p in PAIRS:
        L.append(f"| {p} | {f(rec['spread_median_pips']['B'].get(p))} | {f(rec['spread_median_pips']['A'].get(p))} |")
    if rec["detail"]:
        L += ["", "## ふるいを通ったもののペア別・時間帯別（読むだけ・回数・費用前・費用後）", ""]
        for c, dd in rec["detail"].items():
            L.append(f"### {ja_of(c)}（{c}）")
            for nm in ("B", "A"):
                bp, bb = dd[nm]["by_pair"] or {}, dd[nm]["by_band"] or {}
                L.append(f"- {nm} ペア：" + "／".join(f"{p} {v['n']}・{f(v['before6'])}・{f(v['after'])}" for p, v in bp.items()))
                L.append(f"- {nm} 時間帯：" + "／".join(f"{k} {v['n']}・{f(v['before6'])}・{f(v['after'])}" for k, v in bb.items()))
            L.append("")
    L += ["", "## 全部の候補（122・6本・順の向き）", "",
          "| 形（TA-Lib） | 呼び名 | B 回数 | B 費用前 | B 費用後 順／逆 | A 回数 | A 費用前 | A 費用後 順／逆 |",
          "|---|---|---:|---:|---|---:|---:|---|"]
    for r in rec["table"]:
        if not r["B_n"] and not r["A_n"]:
            L.append(f"| {r['cid']} | {r['ja']} | 0 | — | — | 0 | — | — |")
            continue
        L.append(f"| {r['cid']} | {r['ja']} | {r['B_n']:,} | {f(r['B_before6'])} | {f(r['B_after_順'])}／{f(r['B_after_逆'])} | "
                 f"{r['A_n']:,} | {f(r['A_before6'])} | {f(r['A_after_順'])}／{f(r['A_after_逆'])} |")
    L += ["", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。数えたのは TA-Lib の定義の形を、"
          "時間で出る入り方で、ポンド円の1時間足だけ数えたものです（損切り・利確・トレンドの向きの条件は入れていません）。"]
    return "\n".join(L) + "\n"


def write_csv(rec, path=OUT_CSV):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pd.DataFrame(rec["table"]).to_csv(path, index=False, encoding="utf-8-sig")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--dir", default=r"C:\mt5run", help="m5tick_*.csv のあるフォルダ")
    ap.add_argument("--duka", default=r"C:\mt5run\duka_fx", help="Dukascopy の1分足の置き場（<ペア>/BID|ASK/YYYY-MM-DD.bi5）")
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
    print(f"主の問い（費用後）：{rec['verdict']}")
    print(f"副の問い（費用前）：{rec['verdict_q2']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
