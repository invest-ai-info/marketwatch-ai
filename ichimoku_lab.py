# -*- coding: utf-8 -*-
"""IC1 一目均衡表の決まりどおりに、ドル円の5分足で1回だけ数える（PILLAR_PREREG.md「IC1」）。

2026-12-17 オーナー「一目均衡表のルールに従って5分足でドル円で検証してみてください。」（テクニカルの区切りの例外＝オーナーが頼んだ）

- 線（9・26・52・先行26本）：転換線＝直近9本の高値と安値の真ん中／基準線＝26本の真ん中／先行スパンA＝転換線と基準線の平均を
  26本先に置く／先行スパンB＝52本の真ん中を26本先に置く（雲）／遅行スパン＝いまの終値を26本前の終値と比べる。線は売値（MT4 の
  チャートと同じ）の5分足の本数で数える（週末の空きは詰める＝MT4 と同じ）
- 三役好転＝転換線＞基準線・終値＞雲の上・終値＞26本前の終値の3つがそろう。三役逆転＝3つとも逆。そろった最初の足が合図
- 入る：合図の足の次の足の始値（買いは買値・売りは売値）。1度に1つだけ
- 出る（3つの問い・それぞれ別に数える）：Q1 終値が基準線の反対側に出た足／Q2 転換線が基準線の反対側に出た足／Q3 反対の三役
  （ドテン）。Q1・Q2 も反対の三役が出たら出る。合図の次の足の始値で出て、反対の三役ならそのまま反対に入る（同じ向きには入り直さない）。
  週の最後の足（次の足まで24時間以上空く足）の終値ではかならず出る（週をまたがない）
- 入らない：金曜の NY 16:00 以降の合図・入る足が NY 17 時台（毎日の切り替わりと週の始まり＝売り買いの差が広い）・次の足まで1時間より空く
- 費用：足ごとの売り買いの差＝max（Dukascopy の買値−売値・1.1pips〔業者の下限・OJ5 と同じ〕）。スワップは数えない
- 判定（3つそれぞれ）：費用後の1回あたりの pips の平均の幅（日ごとに10,000回引き直す・1−0.05÷3）の下限＞0 かつ前半
  （〜2017年）と後半（2018年〜）の平均がどちらもプラス → ✅（実際のティックで数え直してからオーナーに諮る）／ほか → ✕
- 読むだけ：一つずつの決まりのドテン（R1 転換線と基準線・R2 雲・R3 遅行スパン）・年ごと・時間帯ごと・100万円の物差し

⚠️ check（件数だけ・損益は出さない）→ run（1回だけ）の順。道具の指紋（このファイルと gold_bars.py）が PILLAR_PREREG.md に無ければ数えない。
⚠️ 出力（ichimoku-lab.json・.md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

  python ichimoku_lab.py prep  --year 2015 --budget-min 290   （Dukascopy の1分足を取って5分足に＝ic-bars/USDJPY-2015.npz）
  python ichimoku_lab.py check --bars ic-bars                 （件数だけ）
  python ichimoku_lab.py run   --bars ic-bars [--waive A7=理由]   （1回だけ数えて判定）
"""
import argparse
import datetime as dt
import hashlib
import json
import lzma
import os
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "IC1"
PAIR = "USDJPY"
CODE_FILES = ("ichimoku_lab.py", "gold_bars.py")
OUT_JSON, OUT_MD = "ichimoku-lab.json", "ichimoku-lab.md"

PIP = 0.01
POINT = 0.001                      # Dukascopy の整数 × これ＝値段（円のペア）
FLOOR_PIPS = 1.1                   # 売り買いの差の下限（業者・OJ5 と同じ）
SANE = (70.0, 170.0)               # 売値の中央値がこの外なら単位の取り違え
SLOT = 300                         # 5分足
FIRST, LAST = dt.date(2010, 1, 1), dt.date(2026, 11, 27)   # 取る日（UTC・土曜は取らない）
YEARS = tuple(range(FIRST.year, LAST.year + 1))
TENKAN, KIJUN, SPAN_B, SHIFT = 9, 26, 52, 26
HALF = dt.date(2018, 1, 1)         # 前半＝入った日がこれより前・後半＝これ以降
QS = ("Q1", "Q2", "Q3")
RS = ("R1", "R2", "R3")
ALPHA = 0.05 / len(QS)
N_BOOT, SEED = 10_000, 20261217
MIN_N = 300
MISSING_MAX = 0.02
MIN_DAY_BARS = 100                 # 平日（UTC）の5分足がこれより少ない日＝足りない日
GAP_WEEK = 24 * 3600               # 次の足までこれ以上空く足＝週（か長い休み）の最後の足
GAP_FILL = 3600                    # 合図の足から次の足までこれより空けば入らない
ROLL_HOUR_NY = 17                  # 入る足がこの時台（NY）なら入らない
FRI_LATE_NY = 16                   # 金曜のこの時（NY）以降の合図では入らない
YEN = 1_000_000
CAP_MONTH = 20
MONTH_DAYS = 30.4375
NY = ZoneInfo("America/New_York")
JST = dt.timezone(dt.timedelta(hours=9))
REC = np.dtype([("t", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")])
BO, BH, BL, BC, AO, AH, AL, AC = range(8)

TITLES = {
    "Q1": "一目均衡表の三役好転で買い・三役逆転で売り、終値が基準線の反対側に出たら手じまう（ドル円・5分足）",
    "Q2": "一目均衡表の三役好転で買い・三役逆転で売り、転換線が基準線の反対側に出たら手じまう（ドル円・5分足）",
    "Q3": "一目均衡表の三役好転で買い・三役逆転で売りのドテン（反対の三役で入れ替える・ドル円・5分足）",
}
READ_TITLES = {
    "R1": "転換線と基準線の交差だけのドテン（読むだけ）",
    "R2": "雲の上抜け・下抜けだけのドテン（読むだけ）",
    "R3": "遅行スパン（終値と26本前の終値）だけのドテン（読むだけ）",
}
SESSIONS = (("東京", range(8, 16)), ("ロンドン", range(16, 22)), ("NY", tuple(range(22, 24)) + tuple(range(0, 8))))


# ════════════════════ Dukascopy の1分足 → 5分足（prep） ════════════════════

def day_utc0(day):
    return int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())


def utc_days(year):
    """その年の取る日（UTC・土曜は市場が閉じている）"""
    d, out = max(FIRST, dt.date(year, 1, 1)), []
    end = min(LAST, dt.date(year, 12, 31))
    while d <= end:
        if d.weekday() != 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def parse_day(body, day):
    """伸張後のバイト列 → (UTC の秒, [o h l c v])"""
    if not body:
        return np.zeros(0, np.int64), np.zeros((0, 5))
    if len(body) % REC.itemsize:
        raise ValueError(f"{day}：長さ {len(body)} が {REC.itemsize} の倍数でない")
    a = np.frombuffer(body, dtype=REC)
    t = day_utc0(day) + a["t"].astype(np.int64)
    return t, np.column_stack([a["o"] * POINT, a["h"] * POINT, a["l"] * POINT, a["c"] * POINT, a["v"].astype(float)])


def join_sides(tb, b, ta, a):
    """売値と買値の両方がそろい、どちらかの量が0より大きい1分足 → (t, [bo bh bl bc ao ah al ac])"""
    if not len(tb) or not len(ta):
        return np.zeros(0, np.int64), np.zeros((0, 8))
    t, ib, ia = np.intersect1d(tb, ta, assume_unique=True, return_indices=True)
    keep = (b[ib, 4] > 0) | (a[ia, 4] > 0)
    return t[keep], np.column_stack([b[ib][keep, :4], a[ia][keep, :4]])


def to_bars(t, m, width=SLOT):
    """1分足 → width 秒の足（始値＝最初の1分・高値・安値・終値＝最後の1分。売値も買値も）"""
    if not len(t):
        return np.zeros(0, np.int64), np.zeros((0, 8))
    key = t - t % width
    first = np.r_[0, np.flatnonzero(np.diff(key)) + 1]
    last = np.r_[first[1:] - 1, len(key) - 1]
    out = np.empty((len(first), 8))
    for o, h, l, c in ((BO, BH, BL, BC), (AO, AH, AL, AC)):
        out[:, o] = m[first, o]
        out[:, h] = np.maximum.reduceat(m[:, h], first)
        out[:, l] = np.minimum.reduceat(m[:, l], first)
        out[:, c] = m[last, c]
    return key[first], out


def raw_path(root, side, day):
    return os.path.join(root, side, f"{day.isoformat()}.bi5")


def bars_path(root, year):
    return os.path.join(root, f"{PAIR}-{year}.npz")


def prep(year, raw="ic-raw", bars="ic-bars", workers=8, budget_min=None, log=print):
    """その年の1分足を取り（取った分は raw に残る＝次の実行で続きから）、全部そろったら5分足に。
    取れなかったファイルが残れば5分足は作らない（置き場に穴を残さない）→ もう一度回す"""
    import concurrent.futures as cf
    import time
    import gold_bars as G
    if os.path.exists(bars_path(bars, year)):
        log(f"{year}: 置き場にある")
        return 0
    days = utc_days(year)
    todo = [(s, d) for d in days for s in G.SIDES if not os.path.exists(raw_path(raw, s, d))]
    log(f"{year}: 取る {len(todo)} ファイル（全部で {len(days) * 2}）")
    errs, t0 = [], time.monotonic()

    def one(x):
        if budget_min is not None and (time.monotonic() - t0) / 60 > budget_min:
            return x, "時間切れ（予算）"
        s, d = x
        return x, G.get(s, d, sym=PAIR)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for i, ((s, d), body) in enumerate(ex.map(one, todo), 1):
            if isinstance(body, str):
                errs.append(f"{s} {d}: {body}")
                continue
            G.save(raw, s, d, body)
            if i % 100 == 0:
                log(f"  {i}/{len(todo)} 失敗 {len(errs)} {(time.monotonic() - t0) / 60:.1f}分")
    if errs:
        log("\n".join(errs[:5]))
        log(f"⏸ {year}: 残り {len(errs)} ファイル（取った分は残る・もう一度回す）")
        return 0
    ts, ms = [], []
    for d in days:
        sides = {}
        for s in G.SIDES:
            with open(raw_path(raw, s, d), "rb") as f:
                body = f.read()
            sides[s] = parse_day(lzma.decompress(body) if body else b"", d)
        t, m = join_sides(*sides["BID"], *sides["ASK"])
        ts.append(t)
        ms.append(m)
    t1, m1 = np.concatenate(ts), np.concatenate(ms)
    o = np.argsort(t1, kind="stable")
    t1, m1 = t1[o], m1[o]
    u = np.r_[True, np.diff(t1) > 0]
    t5, b5 = to_bars(t1[u], m1[u])
    if len(b5):
        med = float(np.median(b5[:, BC]))
        if not SANE[0] <= med <= SANE[1]:
            raise SystemExit(f"🚨 {year} の売値の中央値 {med} が想定の外（単位の取り違え？）")
    os.makedirs(bars, exist_ok=True)
    np.savez_compressed(bars_path(bars, year), t5=t5, b5=b5)
    log(f"  {year}: 5分足 {len(t5)} 本")
    return 0


def load_all(bars="ic-bars"):
    miss = [y for y in YEARS if not os.path.exists(bars_path(bars, y))]
    if miss:
        raise SystemExit(f"🚨 5分足のそろっていない年がある：{miss}（prep をもう一度）")
    ts, bs = [], []
    for y in YEARS:
        z = np.load(bars_path(bars, y))
        ts.append(z["t5"].astype(np.int64))
        bs.append(z["b5"].astype(float))
    t, b = np.concatenate(ts), np.concatenate(bs)
    o = np.argsort(t, kind="stable")
    t, b = t[o], b[o]
    u = np.r_[True, np.diff(t) > 0]
    return t[u], b[u]


# ════════════════════ 一目均衡表の線と合図 ════════════════════

def _roll(x, n, how):
    s = pd.Series(x).rolling(n, min_periods=n)
    return (s.max() if how == "max" else s.min()).to_numpy()


def _shift(x, k):
    out = np.full(len(x), np.nan)
    if k < len(x):
        out[k:] = x[:len(x) - k]
    return out


def _on(state, value, ok):
    """state が value になった最初の足（前の足も線がそろっていること）"""
    prev = np.r_[0, state[:-1]]
    prev_ok = np.r_[False, ok[:-1]]
    return ok & prev_ok & (state == value) & (prev != value)


def lines(B):
    """売値の5分足 → 線と状態。合図はすべて足の終値で決まる（先の値を使わない）"""
    h, l, c = B[:, BH], B[:, BL], B[:, BC]
    tk = (_roll(h, TENKAN, "max") + _roll(l, TENKAN, "min")) / 2
    kj = (_roll(h, KIJUN, "max") + _roll(l, KIJUN, "min")) / 2
    sa = _shift((tk + kj) / 2, SHIFT)
    sb = _shift((_roll(h, SPAN_B, "max") + _roll(l, SPAN_B, "min")) / 2, SHIFT)
    lag = _shift(c, SHIFT)
    top, bot = np.maximum(sa, sb), np.minimum(sa, sb)
    ok = ~(np.isnan(tk) | np.isnan(kj) | np.isnan(top) | np.isnan(lag))
    with np.errstate(invalid="ignore"):
        tri = np.where(ok & (tk > kj) & (c > top) & (c > lag), 1,
                       np.where(ok & (tk < kj) & (c < bot) & (c < lag), -1, 0))
        s_tk = np.where(ok, np.sign(tk - kj), 0).astype(int)
        s_cloud = np.where(ok & (c > top), 1, np.where(ok & (c < bot), -1, 0))
        s_lag = np.where(ok, np.sign(c - lag), 0).astype(int)
    return {"tk": tk, "kj": kj, "top": top, "bot": bot, "lag": lag, "c": c, "ok": ok,
            "tri": tri, "s_tk": s_tk, "s_cloud": s_cloud, "s_lag": s_lag}


def systems(L):
    """各決まりの (買いの合図, 売りの合図, 買いを出る, 売りを出る)。どれも足の終値で決まり、次の足の始値で動く"""
    ok, c, tk, kj = L["ok"], L["c"], L["tk"], L["kj"]
    bull, bear = _on(L["tri"], 1, ok), _on(L["tri"], -1, ok)
    with np.errstate(invalid="ignore"):              # Q1・Q2 も反対の三役が出たら出る（そのまま反対に入る）
        out = {"Q1": (bull, bear, (ok & (c < kj)) | bear, (ok & (c > kj)) | bull),
               "Q2": (bull, bear, (ok & (tk < kj)) | bear, (ok & (tk > kj)) | bull),
               "Q3": (bull, bear, bear, bull)}
    for r, key in (("R1", "s_tk"), ("R2", "s_cloud"), ("R3", "s_lag")):
        up, dn = _on(L[key], 1, ok), _on(L[key], -1, ok)
        out[r] = (up, dn, dn, up)
    return out


def flags(t):
    """week_last＝週（か長い休み）の最後の足＝その終値でかならず出る／can＝この足の合図で次の足に入れる"""
    gap = np.r_[np.diff(t), GAP_WEEK]
    week_last = gap >= GAP_WEEK
    ny = pd.to_datetime(t, unit="s", utc=True).tz_convert(NY)
    hour, wd = ny.hour.to_numpy(), ny.weekday.to_numpy()
    late = (wd == 4) & (hour >= FRI_LATE_NY)
    roll_next = np.r_[hour[1:] == ROLL_HOUR_NY, True]
    far = gap > GAP_FILL
    can = ~week_last & ~late & ~far & ~roll_next
    why = {"週の最後の足": int(week_last.sum()), "金曜の NY 16時以降": int((late & ~week_last).sum()),
           "次の足まで1時間より空く": int((far & ~week_last).sum()), "入る足が NY 17時台": int((roll_next & ~week_last).sum())}
    return week_last, can, why


# ════════════════════ 売買の再現 ════════════════════

def simulate(t, B, sig, week_last, can):
    """1度に1つだけ。sig＝(買いの合図, 売りの合図, 買いを出る, 売りを出る)。→ 取引の一覧（pips・費用後と費用前）"""
    L, S, XL, XS = (np.asarray(x, bool) for x in sig)
    fl = FLOOR_PIPS * PIP
    bo, bc = B[:, BO], B[:, BC]
    so, sc = np.maximum(B[:, AO] - bo, fl), np.maximum(B[:, AC] - bc, fl)
    n, pos, cur, out = len(t), 0, None, []

    def opened(side, i_sig):
        j = i_sig + 1
        fill = bo[j] + so[j] if side > 0 else bo[j]
        return {"side": side, "i_sig": i_sig, "i_in": j, "fill_in": fill, "mid_in": bo[j] + so[j] / 2}

    def closed(p, fill, mid, t_out, why, i_out):
        side = p["side"]
        net = round(side * (fill - p["fill_in"]) / PIP, 4)
        gross = round(side * (mid - p["mid_in"]) / PIP, 4)
        out.append({"side": side, "t_sig": int(t[p["i_sig"]]) + SLOT, "t_in": int(t[p["i_in"]]), "t_out": int(t_out),
                    "px_in": round(float(p["fill_in"]), 5), "px_out": round(float(fill), 5),
                    "gross": gross, "net": net, "cost": round(gross - net, 4), "why": why,
                    "bars": int(i_out - p["i_in"] + 1)})

    for i in range(n):
        if pos:
            if week_last[i]:
                fill = bc[i] if pos > 0 else bc[i] + sc[i]
                closed(cur, fill, bc[i] + sc[i] / 2, t[i] + SLOT, "week", i)
                pos, cur = 0, None
                continue
            if XL[i] if pos > 0 else XS[i]:
                j = i + 1
                fill = bo[j] if pos > 0 else bo[j] + so[j]
                closed(cur, fill, bo[j] + so[j] / 2, t[j], "signal", i)
                old, pos, cur = pos, 0, None
                if can[i] and old > 0 and S[i]:          # 反対の合図だけ同じ足で入る（同じ向きは入り直さない）
                    pos, cur = -1, opened(-1, i)
                elif can[i] and old < 0 and L[i]:
                    pos, cur = 1, opened(1, i)
                continue
        elif can[i]:
            if L[i]:
                pos, cur = 1, opened(1, i)
            elif S[i]:
                pos, cur = -1, opened(-1, i)
    return out


# ════════════════════ 件数・データの抜け ════════════════════

def coverage(t):
    d = pd.to_datetime(t, unit="s", utc=True).date
    cnt = pd.Series(1, index=d).groupby(level=0).sum().to_dict()
    days, missing = [], []
    x = FIRST
    while x <= LAST:
        if x.weekday() < 5 and (x.month, x.day) not in ((12, 25), (1, 1)):
            days.append(x)
            if cnt.get(x, 0) < MIN_DAY_BARS:
                missing.append(x)
        x += dt.timedelta(days=1)
    by_year = {}
    for m in missing:
        by_year[str(m.year)] = by_year.get(str(m.year), 0) + 1
    return {"bars": int(len(t)), "first": iso(t[0]) if len(t) else None, "last": iso(t[-1]) if len(t) else None,
            "weekdays": len(days), "missing_days": len(missing), "missing_ratio": round(len(missing) / max(1, len(days)), 5),
            "missing_by_year": by_year, "missing_examples": [m.isoformat() for m in missing[:10]]}


def iso(ts):
    return dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).isoformat().replace("+00:00", "Z")


def year_of(tr):
    return dt.datetime.fromtimestamp(tr["t_in"], dt.timezone.utc).year


def counts_of(tr):
    by_year = {}
    for x in tr:
        y = str(year_of(x))
        by_year[y] = by_year.get(y, 0) + 1
    why = {}
    for x in tr:
        why[x["why"]] = why.get(x["why"], 0) + 1
    bars = [x["bars"] for x in tr]
    return {"n": len(tr), "buy": sum(x["side"] > 0 for x in tr), "sell": sum(x["side"] < 0 for x in tr),
            "by_year": by_year, "exit": why, "hold_median_min": int(np.median(bars) * 5) if bars else None}


def ctx_sha(counts):
    s = "|".join(f"{k}:{c['n']}:{sorted(c['by_year'].items())}" for k, c in sorted(counts.items()))
    return hashlib.sha256(s.encode()).hexdigest()[:12]


# ════════════════════ 数字（run だけ） ════════════════════

def boot(vals, days, seed=SEED, n=N_BOOT, alpha=ALPHA):
    """平均と幅（入った日〔UTC〕ごとに引き直す・両側 1−alpha）"""
    v = np.asarray(vals, float)
    _, inv = np.unique(np.asarray(days), return_inverse=True)
    s, c = np.bincount(inv, weights=v), np.bincount(inv).astype(float)
    g = len(s)
    rng, m = np.random.default_rng(seed), np.empty(n)
    for a in range(0, n, 500):
        k = min(500, n - a)
        ix = rng.integers(0, g, (k, g))
        m[a:a + k] = s[ix].sum(1) / c[ix].sum(1)
    lo, hi = np.quantile(m, [alpha / 2, 1 - alpha / 2])
    return float(v.mean()), float(lo), float(hi)


def day_key(tr):
    return np.array([x["t_in"] // 86400 for x in tr])


def summary(tr, ci=True):
    if not tr:
        return {"n": 0}
    net = np.array([x["net"] for x in tr])
    gross = np.array([x["gross"] for x in tr])
    d = {"n": len(tr), "mean": round(float(net.mean()), 4), "gross": round(float(gross.mean()), 4),
         "cost": round(float(np.mean([x["cost"] for x in tr])), 4), "win": round(float((net > 0).mean()), 4),
         "sum": round(float(net.sum()), 1), "hold_median_min": int(np.median([x["bars"] for x in tr]) * 5)}
    if ci and len(tr) >= 2:
        k = day_key(tr)
        _, lo, hi = boot(net, k)
        _, glo, ghi = boot(gross, k)
        d.update(lo=round(lo, 4), hi=round(hi, 4), gross_lo=round(glo, 4), gross_hi=round(ghi, 4))
    return d


def halves(tr):
    cut = int(dt.datetime(HALF.year, HALF.month, HALF.day, tzinfo=dt.timezone.utc).timestamp())
    a, b = [x for x in tr if x["t_in"] < cut], [x for x in tr if x["t_in"] >= cut]
    return {"前半": summary(a, ci=False), "後半": summary(b, ci=False)}


def verdict_of(s, h):
    if s["n"] < MIN_N:
        return "stop", f"回数が足りない（{s['n']}回＜{MIN_N}回＝判定しない）"
    both = (h["前半"].get("mean") or 0) > 0 and (h["後半"].get("mean") or 0) > 0
    if s["lo"] > 0 and both:
        return "plus", "費用後プラス・前半も後半もプラス（実際のティックで数え直してからオーナーに諮る）"
    if s["lo"] > 0:
        return "stop", "費用後の平均は0より上だが、前半か後半の片方がマイナス（時期に寄る）"
    if s["hi"] < 0:
        return "stop", "費用後マイナス"
    return "stop", "0と区別できない"


def by_year(tr):
    out = {}
    for y in sorted({year_of(x) for x in tr}):
        v = [x["net"] for x in tr if year_of(x) == y]
        out[str(y)] = {"n": len(v), "mean": round(float(np.mean(v)), 3)}
    return out


def session_of(x):
    h = dt.datetime.fromtimestamp(x["t_in"], JST).hour
    return next(name for name, hs in SESSIONS if h in hs)


def by_session(tr):
    out = {}
    for name, _ in SESSIONS:
        v = [x["net"] for x in tr if session_of(x) == name]
        out[name] = {"n": len(v), "mean": round(float(np.mean(v)), 3) if v else None}
    return out


def months_span():
    return (LAST - FIRST).days / MONTH_DAYS


def yen_month(tr):
    """100万円の物差し（読むだけ）＝1回は100万円ぶん（レバレッジなし）・日本時間の月ごとに早い順に20回まで・複利なし"""
    seen, total, used = {}, 0.0, 0
    for x in sorted(tr, key=lambda x: x["t_in"]):
        m = dt.datetime.fromtimestamp(x["t_in"], JST).strftime("%Y-%m")
        if seen.get(m, 0) >= CAP_MONTH:
            continue
        seen[m] = seen.get(m, 0) + 1
        total += x["net"] * PIP * (YEN / x["px_in"])
        used += 1
    mon = months_span()
    return {"used": used, "total_yen": int(round(total)), "end_yen": int(round(YEN + total)),
            "per_month_yen": int(round(total / mon)), "months": round(mon, 1),
            "pips_per_month_all": round(float(sum(x["net"] for x in tr)) / mon, 1)}


# ════════════════════ 登録・check・run ════════════════════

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


def load_out(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def audit_rows(q, tr):
    return [{"study": f"{CID}-{q}", "market": "fx", "symbol": PAIR, "side": x["side"],
             "signal_time": iso(x["t_sig"]), "entry_time": iso(x["t_in"]), "exit_time": iso(x["t_out"]),
             "entry_price": x["px_in"], "exit_price": x["px_out"], "unit": "pips", "gross": x["gross"],
             "cost": x["cost"], "net": x["net"], "exit_reason": x["why"], "period": str(year_of(x))} for x in tr]


def count_all(t, B, log=print):
    L = lines(B)
    week_last, can, why = flags(t)
    sig = systems(L)
    trades = {k: simulate(t, B, sig[k], week_last, can) for k in QS + RS}
    for k in QS + RS:
        log(f"  {k}: {len(trades[k])} 回")
    return trades, why


def evaluate(mode, t, B, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done":
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(JST)
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    cov = coverage(t)
    trades, skip = count_all(t, B, log)
    counts = {k: counts_of(v) for k, v in trades.items()}
    d = {"kind": "backtest", "study": CID, "unit": "pips", "code_sha256": code_sha(), "prereg_sha256": pre_sha,
         "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"),
         "source": "Dukascopy の1分足（売値と買値）から作った5分足（線は売値・費用は max（買値−売値・1.1pips））",
         "data": f"{FIRST}〜{LAST}（UTC・土曜を除く）", "coverage": cov, "skipped_signal_bars": skip,
         "counts": counts, "ctx_sha": ctx_sha(counts), "titles": dict(TITLES)}
    if mode == "check":
        stops = []
        if cov["missing_ratio"] > MISSING_MAX:
            stops.append(f"足りない平日の割合 {cov['missing_ratio']:.2%}＞{MISSING_MAX:.0%}")
        for q in QS:
            if counts[q]["n"] < MIN_N:
                stops.append(f"{q} の回数 {counts[q]['n']}＜{MIN_N}")
        d.update(stage="check_stopped" if stops else "checked", stops=stops)
        save(d, out_json, out_md)
        return d
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != d["ctx_sha"]:
        raise SystemExit("🚨 回数が check のときと違う＝check からやり直す")
    import result_audit as RA
    fps = {}
    try:
        for q in QS:
            ctx = RA.Context(kind="trade", one_at_a_time=True, missing_ratio=cov["missing_ratio"],
                             min_cost=FLOOR_PIPS - 0.001)
            aud = RA.gate(audit_rows(q, trades[q]), ctx, f"{CID}-{q}", root=root, waivers=waivers)
            fps[q] = {"fingerprint": aud["fingerprint"][:12], "flags": [f["check"] for f in aud["findings"]]}
    except RA.AuditError as ex:
        d.update(stage="audit_stopped", note=str(ex))
        save(d, out_json, out_md)
        return d
    res, verdicts = {}, {}
    for q in QS:
        s, h = summary(trades[q]), halves(trades[q])
        status, reason = verdict_of(s, h)
        if "G1" in fps[q]["flags"]:
            reason += "・良すぎる印（G1）＝数え直しが必須"
        res[q] = {"pooled": s, "halves": h, "status": status, "reason": reason, "by_year": by_year(trades[q]),
                  "by_session": by_session(trades[q]), "yen": yen_month(trades[q]), "audit": fps[q]}
        verdicts[f"{CID}-{q}"] = {"status": status, "decided_on": now.date().isoformat(), "n": s["n"],
                                  "mean": s["mean"], "lo": s["lo"], "hi": s["hi"],
                                  "reason": f"{reason}（過去のデータで1回だけ数えた・費用後の1回あたりの pips・"
                                            f"費用前 {s['gross']:+.2f}pips・勝率 {s['win']:.1%}）"}
    reads = {r: {"pooled": summary(trades[r]), "halves": halves(trades[r]), "yen": yen_month(trades[r])} for r in RS}
    d.update(stage="done", results=res, reads=reads, verdicts=verdicts,
             titles={f"{CID}-{q}": TITLES[q] for q in QS})
    save(d, out_json, out_md)
    return d


def save(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _ci(s, a="lo", b="hi"):
    return f"{s[a]:+.2f}〜{s[b]:+.2f}" if a in s else "—"


def render_md(d):
    cov = d["coverage"]
    L = [f"# {CID} 一目均衡表の決まりどおりにドル円の5分足で数える（{d['generated_jst']}）", "",
         "オーナー「一目均衡表のルールに従って5分足でドル円で検証してみてください。」（2026-12-17）。事前登録＝`PILLAR_PREREG.md`「IC1」。",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"- データ：{d['source']}・{d['data']}・道具の指紋 `{d['code_sha256'][:12]}`・回数の指紋 `{d['ctx_sha']}`",
         f"- 5分足 {cov['bars']:,} 本（{cov['first']}〜{cov['last']}）・足りない平日 {cov['missing_days']}／{cov['weekdays']}"
         f"（{cov['missing_ratio']:.2%}）",
         "- 入らなかった合図の足（理由ごと）：" + "・".join(f"{k} {v:,}" for k, v in d["skipped_signal_bars"].items()), "",
         "## 回数（損益ではない）", ""]
    for k, c in d["counts"].items():
        name = TITLES.get(k) or READ_TITLES.get(k)
        L.append(f"- {k} {name}：{c['n']:,}回（買い {c['buy']:,}・売り {c['sell']:,}）・持つ時間の中央値 {c['hold_median_min']}分・"
                 "出た理由 " + "・".join(f"{w} {v:,}" for w, v in c["exit"].items()))
    L.append("")
    if d.get("stage") == "done":
        L += ["## 判定（1回だけ・1回あたりの pips・費用後）", "",
              f"幅＝入った日ごとに {N_BOOT:,}回引き直した両側 {1 - ALPHA:.2%}（3つの問いで 0.05 を分けた）。", ""]
        for q, r in d["results"].items():
            s, h, y = r["pooled"], r["halves"], r["yen"]
            mark = "✅" if r["status"] == "plus" else "✕"
            L += [f"### {mark} {q} {TITLES[q]}", "",
                  f"- **{r['reason']}**（点検の指紋 `{r['audit']['fingerprint']}`"
                  + (f"・印 {'・'.join(r['audit']['flags'])}" if r["audit"]["flags"] else "") + "）",
                  f"- {s['n']:,}回・費用後 {s['mean']:+.3f}pips（幅 {_ci(s)}）・費用前 {s['gross']:+.3f}pips（幅 {_ci(s, 'gross_lo', 'gross_hi')}）・"
                  f"費用 {s['cost']:.2f}pips・勝率 {s['win']:.1%}・持つ時間の中央値 {s['hold_median_min']}分",
                  f"- 前半（〜2017年）{h['前半'].get('n', 0):,}回 {h['前半'].get('mean', 0):+.3f}・後半（2018年〜）{h['後半'].get('n', 0):,}回 {h['後半'].get('mean', 0):+.3f}",
                  f"- 100万円の物差し（読むだけ・1回100万円ぶん・月20回まで）：100万円 → {y['end_yen']:,}円・1か月平均 {y['per_month_yen']:+,}円"
                  f"（{y['months']}か月）／全部の取引の合計は1か月 {y['pips_per_month_all']:+.1f}pips",
                  "- 年ごと（読むだけ）：" + "・".join(f"{k} {v['mean']:+.2f}（{v['n']}）" for k, v in r["by_year"].items()),
                  "- 時間帯ごと（入った時刻・日本時間・読むだけ）：" + "・".join(
                      f"{k} {v['mean']:+.2f}（{v['n']}）" if v["mean"] is not None else f"{k} —" for k, v in r["by_session"].items()), ""]
        L += ["## 読むだけ：一つずつの決まりのドテン（判定しない）", ""]
        for k, r in d["reads"].items():
            s, h, y = r["pooled"], r["halves"], r["yen"]
            L.append(f"- {k} {READ_TITLES[k]}：{s.get('n', 0):,}回・費用後 {s.get('mean', 0):+.3f}（幅 {_ci(s)}）・費用前 {s.get('gross', 0):+.3f}・"
                     f"勝率 {s.get('win', 0):.1%}・前半 {h['前半'].get('mean', 0):+.3f}・後半 {h['後半'].get('mean', 0):+.3f}・"
                     f"100万円の1か月平均 {y['per_month_yen']:+,}円")
        L.append("")
    elif d.get("stage") == "checked":
        L += ["## check：数える準備ができた（損益はまだ数えていない）", ""]
    else:
        L += [f"## 止まった：{d.get('note') or '・'.join(d.get('stops', []))}", ""]
    return "\n".join(L) + "\n"


# ════════════════════ CLI ════════════════════

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["prep", "check", "run"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--raw", default="ic-raw")
    ap.add_argument("--bars", default="ic-bars")
    ap.add_argument("--budget-min", type=float, default=None, help="prep：取りに行く時間の上限（分）")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    if a.mode == "prep":
        return prep(a.year, a.raw, a.bars, budget_min=a.budget_min)
    check_registered(os.path.join(HERE, PREREG))
    t, B = load_all(a.bars)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    d = evaluate(a.mode, t, B, w)
    print(f"{CID} {d.get('stage')}：5分足 {d['coverage']['bars']:,}・足りない平日 {d['coverage']['missing_ratio']:.2%}・"
          + "・".join(f"{k} {c['n']:,}回" for k, c in d["counts"].items()))
    if d.get("stage") == "done":
        for q, r in d["results"].items():
            print(f"{q}：{r['reason']}（{r['pooled']['n']:,}回・費用後 {r['pooled']['mean']:+.3f}pips・幅 {_ci(r['pooled'])}）")
    elif d.get("note") or d.get("stops"):
        print(d.get("note") or "・".join(d["stops"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
