# -*- coding: utf-8 -*-
"""NR10 日経225先物：日中の取引の引けで買い、次の東証の日の朝の寄り（8:45）で売る＝夜の間だけ持つ買いは、
先物の費用（引けと寄りの板寄せで売り買いの差なし・手数料だけ＝1回 1点）のあとも残るか（2021〜2026年・1回だけ）。

2026-12-13 オーナー「日経平均先物を引けで買って翌朝の寄りで売るパターンを検証してください」。
決まりは PILLAR_PREREG.md「NR10」と下の定数に固定（この道具と nikkei_random_lab.py を合わせた指紋が登録の文に無ければ数えない）。

値段＝Dukascopy の JPN.IDX/JPY（日経225 の CFD・売値）の1分足を UTC の日ごとに丸ごと（日〜金曜）取り、1日 1440本
  （値の無い分は空のまま＝埋めない）の置き場 nkn-bars/<年>.npz にする。NR1〜NR9 の置き場（nkr-bars）は 9:00〜14:59 だけで夜が無い。
時刻（日本時間）：大阪の日中の取引の引け＝15:15（2024-11-01 まで）・15:45（2024-11-05 から）／朝の寄り＝8:45。
  入る値＝引けの直前 15分の中で最後に値が動いた1分足の終値／出る値＝8:45〜8:49 で最初に値が動いた1分足の始値。
  値が動いた足＝取引量が 0 より大きいか、高値が安値より上の足。

実行（Actions の nikkei-overnight-lab.yml から・手動）:
  python nikkei_overnight_lab.py prep --year 2021 [--budget-min 160]   その年の1分足を取り、そろったら nkn-bars/2021.npz を作る
  python nikkei_overnight_lab.py check --bars nkn-bars --old-bars nkr-bars   件数と値のある時刻だけ（損益は出さない）
  python nikkei_overnight_lab.py run --bars nkn-bars [--waive A6=理由]   1回だけ数えて判定（同じ道具の check のあと）
⚠️ 出力（nikkei-overnight-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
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

import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "NR10"
CODE_FILES = ("nikkei_overnight_lab.py", "nikkei_random_lab.py")
OUT_JSON, OUT_MD = "nikkei-overnight-lab.json", "nikkei-overnight-lab.md"
FIRST, LAST = N.FIRST, N.LAST                    # 2021-01-04〜2026-11-30 の東証の日（NR1〜NR9 と同じ）
M_DAY = 1440
JST = 9 * 60                                     # 日本時間＝UTC＋9時間（夏時間なし）
SWITCH = dt.date(2024, 11, 5)                    # 大阪の日中の取引の終わりが 15:15 → 15:45 に（東証の大引けが 15:30 に延びた日）
CLOSE_OLD, CLOSE_NEW = 15 * 60 + 15, 15 * 60 + 45
OPEN = 8 * 60 + 45
CLOSE_SPAN = 15                                  # 引けの直前 15分の中で最後に動いた足の終値
OPEN_SPAN = 5                                    # 8:45〜8:49 の中で最初に動いた足の始値
COST = 1.0                                       # 1回（入って出る）の費用＝ミニの手数料 片道 約0.4点 × 2 を丸めた（板寄せ＝売り買いの差なし）
COST_READ = (0.0, 2.0, 5.0, 14.0)                # 読むだけ：費用なし・マイクロ（片道 約1点）・厳しめ・CFD（NR9 と同じ 14円）
MIN_N = 500
ALPHA = 0.05
MAX_MISSING = 0.02                               # 平日の晩のうち入る値か出る値が無い晩の割合の上限（result_audit の A10 と同じ）
OLD_SHARE_MIN = 0.90                             # NR1 の置き場と比べられた日の割合の下限
OLD_BAD_MAX = 0.005                              # 9:00〜14:59 の値が NR1 の置き場と合わない日の割合の上限
OLD_TOL = 0.01
N_BOOT = 10000
SEED = 20261212
BLOCKS = ((dt.date(2021, 1, 1), dt.date(2023, 1, 1), "2021〜22"), (dt.date(2023, 1, 1), dt.date(2025, 1, 1), "2023〜24"),
          (dt.date(2025, 1, 1), dt.date(2027, 1, 1), "2025〜26"))
YEN = {"ラージ": 1000, "ミニ": 100, "マイクロ": 10}   # 1点あたりの円（1枚）
WD_JA = "月火水木金土日"
KIND_JA = {"weekday": "平日の晩（次の東証の日が次の暦の日）", "weekend": "週末をまたぐ晩（金曜の引け→月曜か次の東証の日）",
           "holiday": "連休の前の晩（月〜木の引け→休みのあとの日）"}
EPS = 1e-9

# 読むための時刻（日本時間）：名前 → (どちらの日 d＝入る日／n＝次の東証の日, 分, last＝その分より前の最後の動いた足の終値／first＝その分から最初の始値, 幅)
POINTS = {
    "E": ("d", None, "last", CLOSE_SPAN),        # 入る値（その日の日中の引け）
    "X": ("n", OPEN, "first", OPEN_SPAN),        # 出る値（次の東証の日の 8:45 の寄り）
    "C1459": ("d", 15 * 60, "last", 15),         # 14:59 の終値（NR9 の入る時刻）
    "O0900": ("n", 9 * 60, "first", 5),          # 9:00 の始値（NR9 の出る時刻）
    "P2200": ("d", 22 * 60, "last", 15),         # その晩の 22:00 の前（欧州の時間）
    "P0600": ("n", 6 * 60, "last", 15),          # 次の朝の 6:00 の前（大阪の夜の取引の終わり＝米国の時間のあと）
    "EN": ("n", None, "last", CLOSE_SPAN),       # 次の東証の日の日中の引け（昼の動き・終値→終値）
}
SLOTS = (("d", 15 * 60, "15:00〜15:14"), ("d", 15 * 60 + 15, "15:15〜15:29"), ("d", 15 * 60 + 30, "15:30〜15:44"),
         ("d", 15 * 60 + 45, "15:45〜15:59"), ("d", 16 * 60 + 30, "16:30〜16:44"), ("d", 17 * 60, "17:00〜17:14"),
         ("d", 21 * 60 + 45, "21:45〜21:59"), ("n", 5 * 60 + 45, "次の朝 5:45〜5:59"), ("n", 6 * 60, "次の朝 6:00〜6:14"),
         ("n", 8 * 60, "次の朝 8:00〜8:14"), ("n", 8 * 60 + 30, "次の朝 8:30〜8:44"), ("n", OPEN, "次の朝 8:45〜8:59"),
         ("n", 9 * 60, "次の朝 9:00〜9:14"))


# ════════════════════ 値段（Dukascopy の1分足・UTC の日ごとに丸ごと） ════════════════════

def utc_days(year):
    """その年の UTC の日（日〜金曜・期間の外は入れない）。8:45 の寄りは前の UTC の日の 23:45＝月曜の寄りは日曜のファイルにある"""
    d, end, out = max(dt.date(year, 1, 1), FIRST - dt.timedelta(days=1)), min(dt.date(year, 12, 31), LAST), []
    while d <= end:
        if d.weekday() != 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def raw_path(raw, d):
    return os.path.join(raw, "BID", f"{d.isoformat()}.bi5")


def bars_path(bars, year):
    return os.path.join(bars, f"{year}.npz")


def day_full(raw):
    """1日の1分足（伸張後のバイト列・UTC の日）→ (o, h, l, c, v) の 1440本か None（足が1本も無い）。値の無い分は nan・取引量 0"""
    if not raw:
        return None
    a = np.frombuffer(raw, dtype=N.DT_BI5)
    m = a["t"].astype(np.int64) // 60
    keep = (m >= 0) & (m < M_DAY)
    a, m = a[keep], m[keep]
    if not len(a):
        return None
    o, h, lo, c = (np.full(M_DAY, np.nan) for _ in range(4))
    v = np.zeros(M_DAY)
    o[m], c[m] = a["o"] / N.DIV, a["c"] / N.DIV
    lo[m], h[m] = a["l"] / N.DIV, a["h"] / N.DIV
    v[m] = a["v"].astype(float)
    return o, h, lo, c, v


def prep(year, raw="nkn-raw", bars="nkn-bars", workers=6, budget_min=None, log=print, getter=None):
    """その年の1分足を取り（取った分は raw に残る＝次の実行で続きから）、全部そろったら nkn-bars/<年>.npz を作る"""
    import concurrent.futures as cf
    import time
    import gold_bars as G
    if os.path.exists(bars_path(bars, year)):
        log(f"{year}: 置き場にある")
        return 0
    days = utc_days(year)
    todo = [d for d in days if not os.path.exists(raw_path(raw, d))]
    log(f"{year}: 取る {len(todo)} ファイル（全部で {len(days)}）")
    get = getter or (lambda d: G.get("BID", d, sym=N.SYM))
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
            g = day_full(lzma.decompress(body) if body else b"")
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
    stack = lambda k: np.array([g[k] for _, g in rows], dtype=float).reshape(n, M_DAY)  # noqa: E731
    tmp = bars_path(bars, year) + ".part"
    with open(tmp, "wb") as f:
        np.savez_compressed(f, dates=np.array([N.ymd(d) for d, _ in rows], dtype=np.int64),
                            o=stack(0), h=stack(1), l=stack(2), c=stack(3), v=stack(4), files=np.int64(len(days)))
    os.replace(tmp, bars_path(bars, year))
    log(f"✅ {year}: {n} 日（ファイル {len(days)}）")
    return True


class Grid:
    """UTC の日ごとの 1440本。live＝値が動いた足（取引量 > 0 か 高値 > 安値）"""

    def __init__(self, B):
        self.B = B
        self.pos = {int(x): k for k, x in enumerate(B["dates"])}
        with np.errstate(invalid="ignore"):
            self.live = (B["v"] > 0) | (B["h"] > B["l"] + EPS)


def load_grid(bars):
    parts = []
    for fn in sorted(os.listdir(bars)):
        if fn.endswith(".npz"):
            with np.load(os.path.join(bars, fn)) as z:
                parts.append({k: z[k] for k in ("dates", "o", "h", "l", "c", "v")})
    if not parts:
        raise RuntimeError(f"{bars} に年の置き場が無い")
    B = {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}
    order = np.argsort(B["dates"], kind="stable")
    return Grid({k: v[order] for k, v in B.items()})


# ════════════════════ 時刻と晩 ════════════════════

def slot(d, jm):
    """日本時間の日 d の jm 分（負や 1440 以上も可）→ (UTC の日, その日の分)"""
    k, m = divmod(jm - JST, M_DAY)
    return d + dt.timedelta(days=k), m


def close_min(d):
    return CLOSE_OLD if d < SWITCH else CLOSE_NEW


def first_live(g, d, jm, span):
    """日本時間 d の jm 分から span 分の中で最初に動いた足 → (始値, 分) か None"""
    for x in range(jm, jm + span):
        u, m = slot(d, x)
        k = g.pos.get(N.ymd(u))
        if k is not None and g.live[k, m]:
            return float(g.B["o"][k, m]), x
    return None


def last_live(g, d, jm, span):
    """日本時間 d の jm 分より前 span 分の中で最後に動いた足 → (終値, 分) か None"""
    for x in range(jm - 1, jm - span - 1, -1):
        u, m = slot(d, x)
        k = g.pos.get(N.ymd(u))
        if k is not None and g.live[k, m]:
            return float(g.B["c"][k, m]), x
    return None


def any_live(g, d, jm, span=15):
    return first_live(g, d, jm, span) is not None


def nights(tse):
    """東証の日の並び → [(その日, 次の東証の日, 種類)]。種類＝weekday（次の暦の日）／weekend（金曜から）／holiday（月〜木で連休の前）"""
    tl = sorted(tse)
    out = []
    for d, n in zip(tl[:-1], tl[1:]):
        kind = "weekday" if (n - d).days == 1 else ("weekend" if d.weekday() == 4 else "holiday")
        out.append((d, n, kind))
    return out


def point(g, name, d, n):
    which, jm, how, span = POINTS[name]
    day = d if which == "d" else n
    if jm is None:
        jm = close_min(day)
    return (last_live if how == "last" else first_live)(g, day, jm, span)


def measure(g, ns):
    """晩ごとに読む時刻の値（(値, 分) か None）"""
    return [{"d": d, "n": n, "kind": k, **{name: point(g, name, d, n) for name in POINTS}} for d, n, k in ns]


def div_nights(tse):
    """3月と9月の権利落ちの前の晩（その月の最後の東証の日の2つ前の日の引け → 1つ前の日の寄り）の入る日"""
    tl = sorted(tse)
    out = set()
    for y in range(FIRST.year, LAST.year + 1):
        for mth in (3, 9):
            idx = [i for i, d in enumerate(tl) if d.year == y and d.month == mth]
            if len(idx) >= 3:
                out.add(tl[idx[-1] - 2])
    return out


def ctx_sha(M):
    """暦（晩の並び）と、入る値・出る値があるかの並びの指紋（run で check のときと違えば止める）"""
    s = "|".join(f"{r['d']},{r['n']},{r['kind']},{int(r['E'] is not None)},{int(r['X'] is not None)}" for r in M)
    return hashlib.sha256(s.encode()).hexdigest()[:12]


# ════════════════════ check（件数と値のある時刻だけ・損益は出さない） ════════════════════

def coverage(M):
    out = {}
    for kind in KIND_JA:
        rows = [r for r in M if r["kind"] == kind]
        miss_e = [r for r in rows if r["E"] is None]
        miss_x = [r for r in rows if r["X"] is None]
        both = [r for r in rows if r["E"] is not None and r["X"] is not None]
        out[kind] = {"nights": len(rows), "both": len(both), "no_entry": len(miss_e), "no_exit": len(miss_x),
                     "missing_ratio": (len(rows) - len(both)) / len(rows) if rows else None,
                     "missing_examples": sorted({r["d"].isoformat() for r in rows if r["E"] is None or r["X"] is None})[:12]}
    wk = [r for r in M if r["kind"] == "weekday" and r["E"] is not None and r["X"] is not None]
    out["entry_minutes_before_close"] = _hist([close_min(r["d"]) - r["E"][1] for r in wk])
    out["exit_minutes_after_open"] = _hist([r["X"][1] - OPEN for r in wk])
    out["read_points"] = {name: sum(r[name] is not None for r in wk) for name in POINTS}
    out["entry_after_switch"] = sum(r["d"] >= SWITCH for r in wk)
    return out


def _hist(xs):
    h = {}
    for x in xs:
        h[str(x)] = h.get(str(x), 0) + 1
    return dict(sorted(h.items(), key=lambda kv: int(kv[0])))


def slot_profile(g, M):
    """平日の晩ごとに、決まった15分に値が動いた足があった割合（Dukascopy の CFD が何時に値を出しているか）"""
    wk = [r for r in M if r["kind"] == "weekday"]
    out = {}
    for which, jm, label in SLOTS:
        hits = sum(any_live(g, r["d"] if which == "d" else r["n"], jm) for r in wk)
        out[label] = round(hits / len(wk), 4) if wk else None
    return out


def compare_old(g, old, tse):
    """NR1 の置き場（9:00〜14:59・抜けは埋めてある）と、新しい置き場の同じ分の始値・終値が合うか（日付と時刻の取り違えの見張り）"""
    if old is None:
        return {"old_days": 0, "compared": 0, "bad": 0, "examples": [], "note": "NR1 の置き場が無い"}
    tset = set(tse)
    ks = [k for k, x in enumerate(old["dates"]) if N.to_date(x) in tset]
    compared, bad, ex = 0, 0, []
    for k in ks:
        kn = g.pos.get(int(old["dates"][k]))
        if kn is None:
            continue
        o_new, c_new = g.B["o"][kn, :N.N_MIN], g.B["c"][kn, :N.N_MIN]
        have = ~np.isnan(o_new)
        compared += 1
        if not have.any():
            continue
        if (np.any(np.abs(o_new[have] - old["o"][k][have]) > OLD_TOL)
                or np.any(np.abs(c_new[have] - old["c"][k][have]) > OLD_TOL)):
            bad += 1
            ex.append(N.to_date(old["dates"][k]).isoformat())
    return {"old_days": len(ks), "compared": compared, "bad": bad, "examples": ex[:5]}


def check_stops(cov, old_cmp, price_med):
    s = []
    wk = cov["weekday"]
    if not (N.PRICE_OK[0] <= (price_med or 0) <= N.PRICE_OK[1]):
        s.append(f"値段の中央値 {price_med} が {N.PRICE_OK[0]:,.0f}〜{N.PRICE_OK[1]:,.0f} 円の外")
    if wk["missing_ratio"] is None or wk["missing_ratio"] > MAX_MISSING + 1e-12:
        s.append(f"平日の晩で入る値か出る値が無い割合 {wk['missing_ratio']}＞{MAX_MISSING:.0%}")
    if wk["both"] < MIN_N:
        s.append(f"平日の晩で数えられる晩 {wk['both']}＜{MIN_N}")
    if old_cmp["old_days"] == 0 or old_cmp["compared"] < OLD_SHARE_MIN * old_cmp["old_days"]:
        s.append(f"NR1 の置き場と比べられた日 {old_cmp['compared']}／{old_cmp['old_days']}（{OLD_SHARE_MIN:.0%} 未満）")
    elif old_cmp["bad"] > OLD_BAD_MAX * old_cmp["compared"]:
        s.append(f"NR1 の置き場と 9:00〜14:59 の値が合わない日 {old_cmp['bad']}／{old_cmp['compared']}")
    return s


# ════════════════════ 数える（run だけ） ════════════════════

def p_one(t):
    return 0.5 * math.erfc(t / math.sqrt(2))


def stat(p, e, cost=COST):
    """p＝1晩の値幅（点・費用前）・e＝入った値 → 費用後の平均（％と点）・t・片側 p など"""
    p, e = np.asarray(p, float), np.asarray(e, float)
    n = len(p)
    if n == 0:
        return {"n": 0, "mean": None, "pts": None, "gross_pts": None, "t": None, "p": None, "sd": None, "win": None, "median_pts": None}
    pt = p - cost
    pc = pt / e * 100.0
    mean = float(np.mean(pc))
    sd = float(np.std(pc, ddof=1)) if n > 1 else 0.0
    t = mean / sd * math.sqrt(n) if sd > 0 else 0.0
    return {"n": n, "mean": round(mean, 5), "pts": round(float(np.mean(pt)), 2), "gross_pts": round(float(np.mean(p)), 2),
            "t": round(t, 3), "p": round(p_one(t), 5), "sd": round(sd, 4), "win": round(float(np.mean(pt > 0)), 4),
            "median_pts": round(float(np.median(pt)), 2)}


def legs(M, a, b, kinds=("weekday",)):
    """2つの読む時刻 a → b の値幅（点）と a の値（両方ある晩だけ）"""
    rows = [r for r in M if r["kind"] in kinds and r[a] is not None and r[b] is not None]
    return rows, np.array([r[b][0] - r[a][0] for r in rows]), np.array([r[a][0] for r in rows])


def month_ci(p, e, months, cost=COST, n_boot=N_BOOT, seed=SEED):
    """月を単位に引き直した費用後の平均（％）の 95％の幅"""
    pc = (np.asarray(p, float) - cost) / np.asarray(e, float) * 100
    keys = sorted(set(months))
    if len(keys) < 5:
        return None, None
    ix = {k: i for i, k in enumerate(keys)}
    g = np.array([ix[m] for m in months])
    sums, cnts = np.bincount(g, weights=pc, minlength=len(keys)), np.bincount(g, minlength=len(keys)).astype(float)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(keys), (n_boot, len(keys)))
    sims = sums[pick].sum(axis=1) / cnts[pick].sum(axis=1)
    lo, hi = np.percentile(sims, [2.5, 97.5])
    return round(float(lo), 5), round(float(hi), 5)


def risk(rows, p, e, cost=COST):
    net = np.asarray(p, float) - cost
    pc = net / np.asarray(e, float) * 100
    cum = np.cumsum(net)
    dd = float(np.max(np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:] - cum)) if len(cum) else 0.0
    streak = best = 0
    for x in net:
        streak = streak + 1 if x < 0 else 0
        best = max(best, streak)
    order = np.argsort(pc)[:5]
    years = sorted({r["d"].year for r in rows})
    per_year = {str(y): round(float(sum(net[i] for i, r in enumerate(rows) if r["d"].year == y)), 1) for y in years}
    return {"worst": [{"date": rows[i]["d"].isoformat(), "pct": round(float(pc[i]), 3), "pts": round(float(net[i]), 1)} for i in order],
            "best": round(float(np.max(pc)), 3) if len(pc) else None,
            "loss_2pct": int(np.sum(pc < -2)), "loss_3pct": int(np.sum(pc < -3)),
            "max_dd_pts": round(dd, 1), "max_losing_streak": int(best), "sum_pts_by_year": per_year,
            "sum_pts": round(float(np.sum(net)), 1)}


def verdict(q, blocks):
    ok_blocks = all(b["n"] > 0 and b["mean"] is not None and b["mean"] > 0 for b in blocks.values())
    if q["n"] < MIN_N:
        return "stop", f"✕ 数えられる晩が {q['n']}＜{MIN_N}"
    if q["mean"] <= 0:
        return "stop", f"✕ 費用後マイナス（{q['pts']:+.1f}点／晩・{q['mean']:+.3f}％）"
    if q["p"] >= ALPHA:
        return "stop", f"✕ 差なし（費用後 {q['pts']:+.1f}点／晩・{q['mean']:+.3f}％・t {q['t']:.2f}・片側 p {q['p']:.3f}≧{ALPHA}）"
    if not ok_blocks:
        neg = "・".join(k for k, b in blocks.items() if not (b["mean"] is not None and b["mean"] > 0))
        return "stop", f"✕ 時期でそろわない（{neg} が費用後プラスでない・全体は t {q['t']:.2f}）"
    return "plus", (f"✅ 残っている（費用後 {q['pts']:+.1f}点／晩・{q['mean']:+.3f}％・t {q['t']:.2f}・片側 p {q['p']:.4f}・3つの2年ともプラス）"
                    "＝ただし同じデータの測り直しで新しい証拠ではない。数え直しの関門と前向き NR10F で確かめる")


def tables(M, tse):
    T = {}
    rows, p, e = legs(M, "E", "X")
    T["cost"] = {f"{c:g}": stat(p, e, c) for c in sorted(set(COST_READ + (COST,)))}
    T["kind"] = {}
    for name, kinds in (("weekday", ("weekday",)), ("weekend", ("weekend",)), ("holiday", ("holiday",)),
                        ("all", ("weekday", "weekend", "holiday"))):
        _, pp, ee = legs(M, "E", "X", kinds)
        T["kind"][name] = stat(pp, ee)
    T["weekday"] = {}
    for w in range(5):
        kinds = ("weekend",) if w == 4 else ("weekday",)
        rr, pp, ee = legs(M, "E", "X", kinds)
        m = np.array([r["d"].weekday() == w for r in rr], bool)
        T["weekday"][WD_JA[w]] = stat(pp[m], ee[m]) if len(rr) else stat([], [])
    T["year"] = {}
    for y in range(FIRST.year, LAST.year + 1):
        m = np.array([r["d"].year == y for r in rows], bool)
        T["year"][str(y)] = stat(p[m], e[m])
    T["switch"] = {}
    for label, f in (("15:15 の引け（〜2024-11-01）", lambda r: r["d"] < SWITCH), ("15:45 の引け（2024-11-05〜）", lambda r: r["d"] >= SWITCH)):
        m = np.array([f(r) for r in rows], bool)
        T["switch"][label] = stat(p[m], e[m])
    # 時刻を変える（同じ晩だけ・費用前の点）
    four = [r for r in M if r["kind"] == "weekday" and all(r[k] is not None for k in ("E", "X", "C1459", "O0900"))]
    T["times"] = {"n": len(four)}
    for label, a, b in (("14:59 → 9:00（NR9 の時刻）", "C1459", "O0900"), ("14:59 → 日中の引け", "C1459", "E"),
                        ("日中の引け → 8:45（主）", "E", "X"), ("8:45 → 9:00", "X", "O0900"), ("日中の引け → 9:00", "E", "O0900")):
        pp = np.array([r[b][0] - r[a][0] for r in four])
        ee = np.array([r[a][0] for r in four])
        T["times"][label] = stat(pp, ee, 0.0)
    # 夜を分ける（同じ晩だけ・費用前）
    split = [r for r in M if r["kind"] == "weekday" and all(r[k] is not None for k in ("E", "X", "P2200", "P0600"))]
    T["split"] = {"n": len(split)}
    for label, a, b in (("日中の引け → 22:00（夕方〜欧州）", "E", "P2200"), ("22:00 → 6:00（米国の時間）", "P2200", "P0600"),
                        ("6:00 → 8:45（朝・寄りまで）", "P0600", "X")):
        pp = np.array([r[b][0] - r[a][0] for r in split])
        ee = np.array([r[a][0] for r in split])
        T["split"][label] = stat(pp, ee, 0.0)
    # 夜と昼（次の日の 8:45 → 日中の引け）・ただ持つ（引け → 次の引け）
    dn = [r for r in M if r["kind"] == "weekday" and all(r[k] is not None for k in ("E", "X", "EN"))]
    night = np.array([(r["X"][0] - r["E"][0]) / r["E"][0] * 100 for r in dn])
    day = np.array([(r["EN"][0] - r["X"][0]) / r["X"][0] * 100 for r in dn])
    hold = np.array([(r["EN"][0] - r["E"][0]) / r["E"][0] * 100 for r in dn])
    diff = night - day
    sd = float(np.std(diff, ddof=1)) if len(diff) > 1 else 0.0
    t = float(np.mean(diff)) / sd * math.sqrt(len(diff)) if sd > 0 else 0.0
    T["night_day"] = {"n": len(dn), "night": round(float(np.mean(night)), 5) if len(dn) else None,
                      "day": round(float(np.mean(day)), 5) if len(dn) else None,
                      "hold": round(float(np.mean(hold)), 5) if len(dn) else None,
                      "diff": round(float(np.mean(diff)), 5) if len(dn) else None, "diff_t": round(t, 3), "diff_p": round(p_one(t), 5)}
    # 配当落ちの晩（3月・9月）
    dset = div_nights(tse)
    m = np.array([r["d"] in dset for r in rows], bool)
    T["dividend"] = {"nights": [{"date": r["d"].isoformat(), "pts": round(float(p[i]), 1), "pct": round(float(p[i] / e[i] * 100), 3)}
                                for i, r in enumerate(rows) if m[i]],
                     "without": stat(p[~m], e[~m])}
    T["risk"] = risk(rows, p, e)
    T["month_ci"] = month_ci(p, e, [r["d"].strftime("%Y-%m") for r in rows])
    return T


def audit_rows(rows, p, e, cost=COST):
    out = []
    for r, pp, ee in zip(rows, p, e):
        d, n = r["d"], r["n"]
        ent = (dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=r["E"][1] + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        ext = (dt.datetime(n.year, n.month, n.day) + dt.timedelta(minutes=r["X"][1])).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        gross = round(float(pp) / float(ee) * 100, 6)
        c = round(cost / float(ee) * 100, 6)
        out.append({"study": CID, "market": "index", "symbol": "JPN225", "side": 1, "signal_time": ent, "entry_time": ent,
                    "exit_time": ext, "entry_price": round(float(ee), 3), "exit_price": round(float(ee + pp), 3), "unit": "pct",
                    "gross": gross, "cost": c, "net": round(gross - c, 6), "exit_reason": "TIME",
                    "period": next(lab for a, b, lab in BLOCKS if a <= d < b)})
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


def evaluate(mode, g, tse, old=None, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    tse = sorted(tse)
    ns = nights(tse)
    M = measure(g, ns)
    wk = [r for r in M if r["kind"] == "weekday" and r["E"] is not None and r["X"] is not None]
    price_med = float(np.median([r["E"][0] for r in wk])) if wk else None
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1晩あたりの費用後の損益率（％・入った値に対して）。表には点（日経225 の円）も並べる",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）を大阪の先物の時刻で読む",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "ctx_sha": ctx_sha(M),
            "data": f"{FIRST}〜{LAST} の東証の日（^N225 の日足がある日）・UTC の日ごとに丸ごとの1分足",
            "titles": {"Q1": "日経225先物：日中の取引の引け（15:15・2024-11-05 から 15:45）で買い、次の東証の日の 8:45 の寄りで売る"
                             f"（平日の晩だけ＝週末と連休はまたがない・費用 {COST:g}点／回＝板寄せと手数料）は費用後プラスか（2021〜2026年・1回だけ）"}}
    cov = coverage(M)
    if mode == "check":
        old_cmp = compare_old(g, old, tse)
        stops = check_stops(cov, old_cmp, price_med)
        base.update(stage="check_stopped" if stops else "checked", stops=stops,
                    counts={"tse_days": len(tse), "nights": len(ns), "price_median": price_med, "coverage": cov,
                            "slots": slot_profile(g, M), "old_compare": old_cmp, "dukascopy_days": int(len(g.B["dates"])),
                            "blocks": {lab: sum(a <= r["d"] < b for r in wk) for a, b, lab in BLOCKS}})
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != base["ctx_sha"]:
        raise SystemExit("🚨 暦（晩の並び）か値のある晩が check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    rows, p, e = legs(M, "E", "X")
    q = stat(p, e)
    blocks = {}
    for a, b, lab in BLOCKS:
        m = np.array([a <= r["d"] < b for r in rows], bool)
        blocks[lab] = stat(p[m], e[m])
    import result_audit as RA
    ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=cov["weekday"]["missing_ratio"])
    try:
        aud = RA.gate(audit_rows(rows, p, e), ctx, CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        base.update(stage="audit_stopped", note=str(ex))
        write(base, out_json, out_md)
        return base
    status, reason = verdict(q, blocks)
    T = tables(M, tse)
    frac = lambda x: None if x is None else round(x / 100, 7)  # noqa: E731  検証済みリストは割合で持つ
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result={"Q1": q, "blocks": blocks, "tables": T},
                verdicts={"Q1": {"status": status, "decided_on": now.date().isoformat(), "n": q["n"], "mean": frac(q["mean"]),
                                 "lo": frac(T["month_ci"][0]), "hi": frac(T["month_ci"][1]), "pts": q["pts"], "t": q["t"], "p": q["p"],
                                 "reason": reason}})
    write(base, out_json, out_md)
    return base


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _f(x, fmt="{:+.3f}"):
    return "—" if x is None else fmt.format(x)


def _row(label, s):
    return (f"| {label} | {s['n']} | {_f(s['gross_pts'], '{:+.1f}')} | {_f(s['pts'], '{:+.1f}')} | {_f(s['mean'])} | "
            f"{_f(s['t'], '{:.2f}')} | {_f(s['p'], '{:.3f}')} | {_f(s['win'], '{:.0%}')} |")


HEAD = "| | 晩 | 費用前（点） | 費用後（点） | 費用後（％） | t | 片側 p | 勝ち |\n|---|---|---|---|---|---|---|---|"


def render_md(d):
    L = [f"# NR10 日経225先物：日中の引けで買い、次の朝の寄り（8:45）で売る（{d.get('stage')}）", "",
         f"- 問い：{d['titles']['Q1']}", f"- 値段：{d['source']}", f"- 作った時刻：{d['generated_jst']}・道具の指紋 `{d['code_sha256'][:12]}`",
         "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    c = d.get("counts") or {}
    if d.get("stage") in ("checked", "check_stopped"):
        cov = c.get("coverage", {})
        L += ["## check（件数と値のある時刻だけ・損益は出さない）", "",
              f"- 東証の日 {c.get('tse_days')}・晩 {c.get('nights')}・値段の中央値 {_f(c.get('price_median'), '{:,.0f}')}・Dukascopy の UTC の日 {c.get('dukascopy_days')}",
              f"- 平日の晩の3つの2年：{c.get('blocks')}"]
        for kind, ja in KIND_JA.items():
            x = cov.get(kind, {})
            L.append(f"- {ja}：{x.get('nights')}晩・数えられる {x.get('both')}・入る値が無い {x.get('no_entry')}・出る値が無い {x.get('no_exit')}"
                     f"・無い割合 {_f(x.get('missing_ratio'), '{:.2%}')}・例 {', '.join(x.get('missing_examples', [])[:6])}")
        L += [f"- 入る値を取った足（引けの何分前）：{cov.get('entry_minutes_before_close')}",
              f"- 出る値を取った足（8:45 の何分後）：{cov.get('exit_minutes_after_open')}",
              f"- 読む時刻の値がある平日の晩：{cov.get('read_points')}（2024-11-05 からの晩 {cov.get('entry_after_switch')}）",
              f"- 15分ごとに値が動いた足があった平日の晩の割合：{c.get('slots')}",
              f"- NR1 の置き場との比べ（9:00〜14:59）：{c.get('old_compare')}"]
        if d.get("stops"):
            L += ["", "## 🚨 check で止まった（run は数えない）", ""] + [f"- {s}" for s in d["stops"]]
        return "\n".join(L) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(L + [f"## 🚨 点検で止まった：{d.get('note')}"]) + "\n"
    r = d["result"]
    v = d["verdicts"]["Q1"]
    T = r["tables"]
    L += ["## 判定（1回だけ）", "", f"**{v['reason']}**", "",
          f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}",
          f"- 月を単位に引き直した費用後の平均の 95％の幅（読むだけ）：{_f(T['month_ci'][0])}〜{_f(T['month_ci'][1])}％", "",
          "## 主（平日の晩・費用 1点）と3つの2年", "", HEAD, _row("全部", r["Q1"])]
    L += [_row(k, s) for k, s in r["blocks"].items()]
    L += ["", "## 読むだけ：費用を変える", "", HEAD] + [_row(f"{k}点", s) for k, s in T["cost"].items()]
    L += ["", "## 読むだけ：晩の種類（費用 1点）", "", HEAD] + [_row(KIND_JA.get(k, "全部の晩"), s) for k, s in T["kind"].items()]
    L += ["", "## 読むだけ：曜日（入る日・金曜は週末をまたぐ晩）", "", HEAD] + [_row(f"{k}曜", s) for k, s in T["weekday"].items()]
    L += ["", "## 読むだけ：年ごと・引けの時刻", "", HEAD] + [_row(k, s) for k, s in T["year"].items()]
    L += [_row(k, s) for k, s in T["switch"].items()]
    L += ["", f"## 読むだけ：時刻を変える（同じ {T['times']['n']}晩・費用前）", "", HEAD]
    L += [_row(k, s) for k, s in T["times"].items() if k != "n"]
    L += ["", f"## 読むだけ：夜を分ける（同じ {T['split']['n']}晩・費用前）", "", HEAD]
    L += [_row(k, s) for k, s in T["split"].items() if k != "n"]
    nd = T["night_day"]
    L += ["", "## 読むだけ：夜と昼（費用前・％）", "",
          f"- {nd['n']}晩：夜（引け→次の 8:45）{_f(nd['night'])}％／昼（次の 8:45 → 次の引け）{_f(nd['day'])}％／ただ持つ（引け→次の引け）{_f(nd['hold'])}％",
          f"- 夜−昼 {_f(nd['diff'])}％（t {_f(nd['diff_t'], '{:.2f}')}・片側 p {_f(nd['diff_p'], '{:.4f}')}）"]
    dv = T["dividend"]
    L += ["", "## 読むだけ：3月・9月の配当落ちの前の晩（Dukascopy の CFD が現物の値なら下がって見える）", "",
          "- " + ("・".join(f"{x['date']} {x['pts']:+.0f}点（{x['pct']:+.2f}％）" for x in dv["nights"]) or "なし"), "", HEAD,
          _row("配当落ちの晩を除く", dv["without"])]
    rk = T["risk"]
    L += ["", "## 読むだけ：損の大きさ（費用 1点・1枚）", "",
          "- いちばん悪い5晩：" + "・".join(f"{x['date']} {x['pct']:+.2f}％（{x['pts']:+.0f}点）" for x in rk["worst"]),
          f"- いちばん良い晩 {_f(rk['best'], '{:+.2f}')}％・−2％より悪い晩 {rk['loss_2pct']}・−3％より悪い晩 {rk['loss_3pct']}",
          f"- 合計 {rk['sum_pts']:+,.0f}点（ミニ1枚 {rk['sum_pts'] * YEN['ミニ']:+,.0f}円）・いちばん深い落ち込み {rk['max_dd_pts']:,.0f}点"
          f"（ミニ {rk['max_dd_pts'] * YEN['ミニ']:,.0f}円）・続けて負けた晩の最長 {rk['max_losing_streak']}",
          "- 年ごとの合計（点）：" + "・".join(f"{y} {s:+,.0f}" for y, s in rk["sum_pts_by_year"].items())]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["prep", "check", "run"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--budget-min", type=float)
    ap.add_argument("--raw", default="nkn-raw")
    ap.add_argument("--bars", default="nkn-bars")
    ap.add_argument("--old-bars", default=None, help="NR1 の置き場（check で 9:00〜14:59 の値を比べる）")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    if a.mode == "prep":
        if a.year is None:
            ap.error("prep は --year が要る")
        return prep(a.year, raw=a.raw, bars=a.bars, budget_min=a.budget_min, log=lambda s: print(s, flush=True))
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    g = load_grid(a.bars)
    old = N.load_bars(a.old_bars) if a.old_bars and os.path.isdir(a.old_bars) and any(
        f.endswith(".npz") for f in os.listdir(a.old_bars)) else None
    d = evaluate(a.mode, g, N.tse_days(), old=old, waivers=w, log=lambda s: print(s, flush=True))
    print(f"{CID} {d.get('stage')}")
    if d.get("verdicts"):
        print(d["verdicts"]["Q1"]["reason"])
    elif d.get("stops"):
        print("止まった：" + "／".join(d["stops"]))
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
