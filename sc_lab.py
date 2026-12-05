# -*- coding: utf-8 -*-
"""SC1 手法2（最強通貨の2ペアの同時の当たり）を、昔の5分足で1回だけ数える（PILLAR_PREREG.md「SC1」）。

2026-12-04 オーナー「検証できますか」→ 決まりの案 →「あのままでお願いします」。手法2＝ロンドン時間に、ユーロとポンドのうち
クロス円とドルストの両方で同じ向きに強く動いているほう（最強通貨）を見つけ、その2ペアが同じ5分足で重要な線（東京時間の高値・安値、
15分足の EMA10）の3pips 以内まで戻って当たったら、次の足で2ペアとも最強の向きに入る。損切り＝入った線の5pips 外に逆指値、
利確＝東京の安値（買いは高値）とその日の入る前の最安値（最高値）の近いほう、時間切れ＝ロンドンの始まりの2時間後。

- データ：Dukascopy の1分足（ユーロ円・ユーロドル・ポンド円・ポンドドルの売値と買値）→ 5分足。Actions のランナーからだけ届く
  （このセッションと手元の外の箱からは届かない）。年ごとに actions/cache に置く＝check と run は同じ値段で数える
- 費用：売りは売値で入って買値で出る・買いは買値で入って売値で出る（Dukascopy の買値）。買値が「売値＋下限」より低い所は下限まで上げる
  （下限 ユーロ円 1.4・ポンド円 1.6〔OJ5 と同じ〕・ポンドドル 1.3〔12/3 のオーナーの記録〕・ユーロドル 1.0 pips）
- 数える日：2010-01-04〜2026-11-30 の日本時間の月〜木（オーナー「金曜日は取引しません」）。1日に1回まで
- 判定：全部の年を合わせて1回だけ。1回＝2ペアの pips の合計。費用後の平均の95%の幅（日ごとに10,000回引き直す）の
  下限＞0 → プラス（オーナーに諮る）／上限＜0 → 費用後マイナス／ほか → 0と区別できない。100回に届かなければ判定しない
⚠️ check（件数だけ・損益は出さない）→ run（1回だけ）の順。道具の指紋（このファイル）が PILLAR_PREREG.md に無ければ数えない。
⚠️ 出力（sc-lab.json・.md）は GitHub 側で作る＝手元から送らない（SYNC禁忌 *-lab.*）。研究の記録で、投資助言ではありません。

  python sc_lab.py prep  --year 2015 --budget-min 290   （Dukascopy から取って5分足に＝sc-bars/2015/・取り切れなければ続きは次の実行）
  python sc_lab.py check --year 2015 --out sc-shard      （その年の件数だけ）
  python sc_lab.py run   --year 2015 --out sc-shard      （その年の取引＝judge だけが読む）
  python sc_lab.py judge --mode check|run --shards sc-shard [--waive A6=理由]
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
CID = "SC1"
FIRST, LAST = dt.date(2010, 1, 4), dt.date(2026, 11, 30)
YEARS = tuple(range(FIRST.year, LAST.year + 1))
PERIODS = {"B": (2010, 2016), "A": (2017, 2026)}                   # 読むだけ（判定は合わせて1回）
PAIRS = ("EURJPY", "EURUSD", "GBPJPY", "GBPUSD")
CUR = {"EUR": ("EURJPY", "EURUSD"), "GBP": ("GBPJPY", "GBPUSD")}  # 通貨 → (クロス円, ドルスト)
OTHER = {"EUR": "GBP", "GBP": "EUR"}
PIP = {"EURJPY": 0.01, "GBPJPY": 0.01, "EURUSD": 0.0001, "GBPUSD": 0.0001}
POINT = {"EURJPY": 0.001, "GBPJPY": 0.001, "EURUSD": 0.00001, "GBPUSD": 0.00001}   # Dukascopy の整数 × これ＝値段
FLOOR_PIPS = {"EURJPY": 1.4, "GBPJPY": 1.6, "EURUSD": 1.0, "GBPUSD": 1.3}
SANE = {"EURJPY": (80.0, 250.0), "GBPJPY": (100.0, 330.0), "EURUSD": (0.8, 1.8), "GBPUSD": (0.9, 2.3)}
LINE_FROM, LINE_TO = 8 * 60, 15 * 60                                # 東京の線＝8:00〜14:55 に始まる5分足（OJ と同じ）
SIG_FROM, SIG_TO = 25, 110                                          # 合図の足＝ロンドンの始まり（L）の25〜110分後に始まる足
EXIT_AT = 120                                                       # L＋120分の足の始値で手じまう
TOUCH, STOP, TP_MIN = 3.0, 5.0, 5.0                                 # pips
EMA_N = 10
MAX_MISSING_LINE, MAX_MISSING_WIN = 10, 2                           # 東京の線の足（84本）・L〜L＋115 の足（24本）の抜けの上限
MIN_TRADES, MAX_SKIP = 100, 0.05
ALPHA, N_BOOT, SEED = 0.05, 10000, 20261205
WARM_DAYS = 4                                                       # EMA を温めるため、年の最初の日の4日前から取る
EPS = 1e-9
SLOT = 300
NS = 288
BO, BH, BL, BC, AO, AH, AL, AC, MA = range(9)
OUT_JSON, OUT_MD, PREREG = "sc-lab.json", "sc-lab.md", "PILLAR_PREREG.md"
REC = np.dtype([("t", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")])
JST = dt.timezone(dt.timedelta(hours=9))
LINE_JP = {"TH": "東京の高値", "TL": "東京の安値", "MA": "15分足の EMA10"}
EXIT_JP = {"stop": "損切り（線の5pips 外）", "tp": "利確（次の線）", "time": "時間切れ（L＋2時間）"}
TITLE = ("手法2 最強通貨の2ペアの同時の当たり：ロンドンの始まりから、ユーロとポンドのうちクロス円とドルストの両方で同じ向きに強く動いているほう"
         "（もう片方も同じ向き）の2ペアが、同じ5分足で東京時間の高値・安値か15分足の EMA10 の3pips 以内まで戻って当たったら、次の足で2ペアとも入る"
         "（損切り＝入った線の5pips 外・利確＝東京の安値か入る前の最安値の近いほう・L＋2時間で手じまう・月〜木・1日1回・5分足・Dukascopy・2010〜2026年・1回だけ）")


# ════════════════════ 日の選び方・時刻 ════════════════════

def london_open_minute(day):
    """その日の英国の朝8時を日本時間の分で（冬 1020＝17:00・夏 960＝16:00）＝oj6.london_open_minute と同じ"""
    import oj6
    return oj6.london_open_minute(day)


def jst_days(year):
    """その年の数える日（日本時間の月〜木・FIRST〜LAST）"""
    d, end, out = max(FIRST, dt.date(year, 1, 1)), min(LAST, dt.date(year, 12, 31)), []
    while d <= end:
        if d.weekday() < 4:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def utc_days(year):
    """その年を数えるのに取る UTC の日（年の最初の日の WARM_DAYS 日前から）。日本時間の月〜木に要るのは UTC の日〜木だけ＝
    土曜（市場が閉じている）と金曜は取らない（取る数を減らす・月曜の EMA は木曜の足から続く＝月曜の朝だけで15分足が40本以上あるので差は0.1pips 未満）"""
    ds = jst_days(year)
    if not ds:
        return []
    d, out = ds[0] - dt.timedelta(days=WARM_DAYS + 1), []
    while d <= ds[-1]:
        if d.weekday() not in (4, 5):
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def iso(ts):
    return dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).isoformat().replace("+00:00", "Z")


def day_start_utc(day):
    """日本時間のその日の 0:00 を UTC の秒で"""
    return int(dt.datetime(day.year, day.month, day.day, tzinfo=JST).timestamp())


# ════════════════════ Dukascopy の1分足 → 5分足（prep） ════════════════════

def parse_day(body, day, pair):
    """伸張後のバイト列 → (UTC の秒, o h l c v)"""
    if not body:
        return np.zeros(0, np.int64), np.zeros((0, 5))
    if len(body) % REC.itemsize:
        raise ValueError(f"{pair} {day}：長さ {len(body)} が {REC.itemsize} の倍数でない")
    a = np.frombuffer(body, dtype=REC)
    t = day_utc0(day) + a["t"].astype(np.int64)
    k = POINT[pair]
    return t, np.column_stack([a["o"] * k, a["h"] * k, a["l"] * k, a["c"] * k, a["v"].astype(float)])


def day_utc0(day):
    return int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())


def join_sides(tb, b, ta, a):
    """売値と買値の両方がそろい、どちらかの量が0より大きい1分足 → (t, [bo bh bl bc ao ah al ac])"""
    if not len(tb) or not len(ta):
        return np.zeros(0, np.int64), np.zeros((0, 8))
    t, ib, ia = np.intersect1d(tb, ta, assume_unique=True, return_indices=True)
    keep = (b[ib, 4] > 0) | (a[ia, 4] > 0)
    return t[keep], np.column_stack([b[ib][keep, :4], a[ia][keep, :4]])


def to_bars(t, m, width):
    """1分足 → width 秒の足（始値＝最初の1分・高値・安値・終値＝最後の1分。売値も買値も）"""
    if not len(t):
        return np.zeros(0, np.int64), np.zeros((0, 8))
    key = t - t % width
    first = np.r_[0, np.flatnonzero(np.diff(key)) + 1]
    last = np.r_[first[1:] - 1, len(key) - 1]
    out = np.empty((len(first), 8))
    for o, h, l, c in ((0, 1, 2, 3), (4, 5, 6, 7)):
        out[:, o] = m[first, o]
        out[:, h] = np.maximum.reduceat(m[:, h], first)
        out[:, l] = np.minimum.reduceat(m[:, l], first)
        out[:, c] = m[last, c]
    return key[first], out


def raw_path(root, pair, side, day):
    return os.path.join(root, pair, side, f"{day.isoformat()}.bi5")


def bars_path(root, year, pair):
    return os.path.join(root, str(year), f"{pair}.npz")


def prep(year, raw="sc-raw", bars="sc-bars", workers=8, budget_min=None, log=print):
    """その年の4ペアの1分足を取り（取った分は raw に残る＝次の実行で続きから）、全部そろったら5分足と15分足の終値に。
    取れなかったファイル・時間切れで残ったファイルがあれば5分足は作らない（置き場に穴を残さない）→ もう一度回す"""
    import concurrent.futures as cf
    import time
    import gold_bars as G
    days = utc_days(year)
    if all(os.path.exists(bars_path(bars, year, p)) for p in PAIRS):
        log(f"{year}: 置き場にある")
        return 0
    todo = [(p, s, d) for p in PAIRS for d in days for s in G.SIDES if not os.path.exists(raw_path(raw, p, s, d))]
    log(f"{year}: 取る {len(todo)} ファイル（全部で {len(days) * len(PAIRS) * 2}）")
    errs, t0 = [], time.monotonic()

    def one(x):
        if budget_min is not None and (time.monotonic() - t0) / 60 > budget_min:
            return x, "時間切れ（予算）"
        p, s, d = x
        return x, G.get(s, d, sym=p)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for i, ((p, s, d), body) in enumerate(ex.map(one, todo), 1):
            if isinstance(body, str):
                errs.append(f"{p} {s} {d}: {body}")
                continue
            G.save(os.path.join(raw, p), s, d, body)
            if i % 200 == 0:
                log(f"  {i}/{len(todo)} 失敗 {len(errs)} {(time.monotonic() - t0) / 60:.1f}分")
    if errs:
        log("\n".join(errs[:5]))
        log(f"⏸ {year}: 残り {len(errs)} ファイル（取った分は残る・もう一度回す）")
        return 0
    for p in PAIRS:
        ts, ms = [], []
        for d in days:
            sides = {}
            for s in G.SIDES:
                body = open(raw_path(raw, p, s, d), "rb").read()
                sides[s] = parse_day(lzma.decompress(body) if body else b"", d, p)
            t, m = join_sides(*sides["BID"], *sides["ASK"])
            ts.append(t)
            ms.append(m)
        t1, m1 = np.concatenate(ts), np.concatenate(ms)
        o = np.argsort(t1, kind="stable")
        t1, m1 = t1[o], m1[o]
        u = np.r_[True, np.diff(t1) > 0]
        t1, m1 = t1[u], m1[u]
        t5, b5 = to_bars(t1, m1, SLOT)
        t15, b15 = to_bars(t1, m1, 900)
        if len(b5):
            med = float(np.median(b5[:, BC]))
            if not SANE[p][0] <= med <= SANE[p][1]:
                raise SystemExit(f"🚨 {p} {year} の値段の中央値 {med} が想定の外（単位の取り違え？）")
        path = bars_path(bars, year, p)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez_compressed(path, t5=t5, b5=b5, t15=t15, c15=b15[:, BC] if len(b15) else np.zeros(0))
        log(f"  {p}: 5分足 {len(t5)} 本")
    return 0


# ════════════════════ 数える形にそろえる ════════════════════

def ema(x, n=EMA_N):
    out, a = np.empty(len(x)), 2.0 / (n + 1)
    for i, v in enumerate(x):
        out[i] = v if i == 0 else out[i - 1] + a * (v - out[i - 1])
    return out


def with_ma(t5, b5, t15, c15, pair):
    """5分足に、その足の始まりまでに終わった15分足の EMA10（売値の終値）を足し、買値を「売値＋下限」まで上げる → (n, 9)"""
    out = np.full((len(t5), 9), np.nan)
    out[:, :8] = b5
    f = FLOOR_PIPS[pair] * PIP[pair]
    for a, b in ((AO, BO), (AH, BH), (AL, BL), (AC, BC)):
        out[:, a] = np.maximum(out[:, a], out[:, b] + f)
    if len(t15):
        e = ema(np.asarray(c15, float))
        k = np.searchsorted(np.asarray(t15) + 900, t5, side="right") - 1
        ok = k >= 0
        out[ok, MA] = e[k[ok]]
    return out


def day_grid(t5, x, day):
    """その日（日本時間）の5分足 → (288, 9)（無い足は NaN）"""
    g = np.full((NS, 9), np.nan)
    s0 = day_start_utc(day)
    i0, i1 = np.searchsorted(t5, [s0, s0 + 86400])
    if i1 > i0:
        g[(t5[i0:i1] - s0) // SLOT] = x[i0:i1]
    return g


def load_year(year, bars="sc-bars"):
    out = {}
    for p in PAIRS:
        z = np.load(bars_path(bars, year, p))
        out[p] = (z["t5"].astype(np.int64), with_ma(z["t5"], z["b5"], z["t15"], z["c15"], p))
    return out


# ════════════════════ 1日を数える ════════════════════

def present(g, k):
    return 0 <= k < NS and math.isfinite(g[k, BC])


def data_state(G, L):
    """休み（4ペアとも L〜L＋115 に足が無い）／足りない（理由）／None＝数える"""
    win = range(L // 5, (L + EXIT_AT) // 5)
    if not any(present(G[p], k) for p in PAIRS for k in win):
        return "closed"
    for p in PAIRS:
        g = G[p]
        if sum(not present(g, k) for k in range(LINE_FROM // 5, LINE_TO // 5)) > MAX_MISSING_LINE:
            return "東京の線の足が足りない"
        if not present(g, L // 5):
            return "ロンドンの始まりの足が無い"
        if sum(not present(g, k) for k in win) > MAX_MISSING_WIN:
            return "ロンドンの2時間の足が足りない"
    return None


def tokyo_lines(g):
    s = slice(LINE_FROM // 5, LINE_TO // 5)
    return float(np.nanmax(g[s, BH])), float(np.nanmin(g[s, BL]))


def strength(G, L, k):
    """L の始値から合図の足の終値までの動き（log）→ (最強通貨, 向き) か None"""
    ch = {p: math.log(G[p][k, BC] / G[p][L // 5, BO]) for p in PAIRS}
    S = {}
    for c, (pj, pu) in CUR.items():
        same = ch[pj] * ch[pu] > 0
        S[c] = ((ch[pj] + ch[pu]) / 2, same)
    if abs(S["EUR"][0]) == abs(S["GBP"][0]):
        return None
    lead = "EUR" if abs(S["EUR"][0]) > abs(S["GBP"][0]) else "GBP"
    s, same = S[lead]
    o = S[OTHER[lead]][0]
    if not same or s * o <= 0:
        return None
    return lead, (1 if s > 0 else -1)


def touch(g, k, side, lines, tol):
    """合図の足 k で当たった線（入った線＝足の端に一番近い線）→ (名前, 値) か None。
    売り：高値が線の tol 以内まで戻り（抜けても可）、終値も前の足の終値も線より下。買いは逆"""
    hits = []
    for name, x in lines.items():
        if x is None or not math.isfinite(x):
            continue
        if side < 0:
            ok = g[k, BH] >= x - tol and g[k, BC] < x and g[k - 1, BC] < x
            d = abs(x - g[k, BH])
        else:
            ok = g[k, BL] <= x + tol and g[k, BC] > x and g[k - 1, BC] > x
            d = abs(x - g[k, BL])
        if ok:
            hits.append((d, name, x))
    if not hits:
        return None
    _, name, x = min(hits)
    return name, x


def pair_lines(g, k, tl):
    th, tlo = tl
    return {"TH": th, "TL": tlo, "MA": float(g[k, MA])}


def simulate(g, side, e, stop, tp, end):
    """入った足 e から L＋115 の足まで。同じ足で損切りと利確の両方に届いたら損切り → (出た値, 理由, 足)"""
    for k in range(e, end):
        if not present(g, k):
            continue
        if side < 0:
            if g[k, AH] >= stop - EPS:
                return max(stop, g[k, AO]), "stop", k
            if tp is not None and g[k, AL] <= tp + EPS:
                return tp, "tp", k
        else:
            if g[k, BL] <= stop + EPS:
                return min(stop, g[k, BO]), "stop", k
            if tp is not None and g[k, BH] >= tp - EPS:
                return tp, "tp", k
    for k in range(end, min(end + 12, NS)):
        if present(g, k):
            return (g[k, AO] if side < 0 else g[k, BO]), "time", k
    k = max(j for j in range(e, end) if present(g, j))
    return (g[k, AC] if side < 0 else g[k, BC]), "time", k


def eval_day(G, day, L=None):
    """日本時間の1日 → {"state", "stage": {...}, "trade": dict か None}。G＝{pair: (288, 9)}"""
    L = london_open_minute(day) if L is None else L
    st = data_state(G, L)
    out = {"day": day.isoformat(), "state": st or "ok", "stage": {}, "trade": None}
    if st:
        return out
    lines = {p: tokyo_lines(G[p]) for p in PAIRS}
    stage = out["stage"]
    for k in range((L + SIG_FROM) // 5, (L + SIG_TO) // 5 + 1):
        e = k + 1
        if not all(present(G[p], k) for p in PAIRS):
            continue
        s = strength(G, L, k)
        if not s:
            continue
        stage["strong"] = 1
        lead, side = s
        pj, pu = CUR[lead]
        if not all(present(G[p], k - 1) and present(G[p], e) for p in (pj, pu)):
            continue
        got = {}
        for p in (pj, pu):
            got[p] = touch(G[p], k, side, pair_lines(G[p], k, lines[p]), TOUCH * PIP[p])
        if any(got.values()):
            stage["touch_one"] = 1
        if not all(got.values()):
            continue
        stage["signal"] = 1
        legs, skip = [], False
        for p in (pj, pu):
            g, (name, x) = G[p], got[p]
            stop = x - side * STOP * PIP[p]
            entry = g[e, BO] if side < 0 else g[e, AO]
            if (side < 0 and g[e, AO] >= stop - EPS) or (side > 0 and g[e, BO] <= stop + EPS):
                skip = True
                break
            th, tlo = lines[p]
            lo, hi = np.nanmin(g[LINE_FROM // 5:k + 1, BL]), np.nanmax(g[LINE_FROM // 5:k + 1, BH])
            if side < 0:
                cand = [v for v in (tlo, lo) if v <= entry - TP_MIN * PIP[p] + EPS]
                tp = max(cand) if cand else None
            else:
                cand = [v for v in (th, hi) if v >= entry + TP_MIN * PIP[p] - EPS]
                tp = min(cand) if cand else None
            legs.append({"pair": p, "line": name, "line_px": x, "entry": float(entry), "stop": float(stop),
                         "tp": None if tp is None else float(tp)})
        if skip:
            stage["skip_beyond_stop"] = stage.get("skip_beyond_stop", 0) + 1
            continue
        s0 = day_start_utc(day)
        end = (L + EXIT_AT) // 5
        for leg in legs:
            g, p = G[leg["pair"]], leg["pair"]
            px, why, kx = simulate(g, side, e, leg["stop"], leg["tp"], end)
            cross = kx if side < 0 else e
            cost = (g[cross, AO] - g[cross, BO]) / PIP[p]
            net = (leg["entry"] - px) / PIP[p] if side < 0 else (px - leg["entry"]) / PIP[p]
            leg.update({"exit": float(px), "why": why, "net": round(float(net), 4), "cost": round(float(cost), 4),
                        "entry_time": iso(s0 + e * SLOT), "exit_time": iso(s0 + kx * SLOT + (0 if why == "time" else SLOT))})
        out["trade"] = {"day": day.isoformat(), "lead": lead, "side": side, "signal_time": iso(s0 + e * SLOT),
                        "minute_after_open": e * 5 - L, "legs": legs,
                        "net": round(sum(x["net"] for x in legs), 4)}
        stage["trade"] = 1
        break
    return out


# ════════════════════ 年ごと（check・run） ════════════════════

def year_rows(year, bars="sc-bars"):
    Y = load_year(year, bars)
    for day in jst_days(year):
        G = {p: day_grid(Y[p][0], Y[p][1], day) for p in PAIRS}
        yield eval_day(G, day)


def shard(year, mode, bars="sc-bars"):
    """check＝件数だけ（損益・出口の内訳は出さない）／run＝取引も"""
    days = list(year_rows(year, bars))
    cnt = {"days": len(days), "closed": 0, "missing": {}, "ok": 0, "strong": 0, "touch_one": 0, "signal": 0,
           "skip_beyond_stop": 0, "trades": 0, "lead_side": {}, "lines": {}, "no_tp": 0}
    trades = []
    for r in days:
        if r["state"] == "closed":
            cnt["closed"] += 1
            continue
        if r["state"] != "ok":
            cnt["missing"][r["state"]] = cnt["missing"].get(r["state"], 0) + 1
            continue
        cnt["ok"] += 1
        for k in ("strong", "touch_one", "signal", "skip_beyond_stop"):
            cnt[k] += r["stage"].get(k, 0)
        t = r["trade"]
        if t:
            cnt["trades"] += 1
            key = f"{t['lead']} {'買い' if t['side'] > 0 else '売り'}"
            cnt["lead_side"][key] = cnt["lead_side"].get(key, 0) + 1
            for x in t["legs"]:
                cnt["lines"][f"{x['pair']} {x['line']}"] = cnt["lines"].get(f"{x['pair']} {x['line']}", 0) + 1
                cnt["no_tp"] += x["tp"] is None
            trades.append(t)
    out = {"year": year, "mode": mode, "code": code_sha()[:12], "counts": cnt}
    if mode == "run":
        out["trades"] = trades
    return out


# ════════════════════ 判定（judge） ════════════════════

def code_sha(name="sc_lab.py"):
    with open(os.path.join(HERE, name), "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def check_registered(path=PREREG):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    if code_sha()[:12] not in text:
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def boot(vals, days, seed=SEED, n=N_BOOT):
    """平均と95%の幅（日本時間の日ごとに引き直す）"""
    v = np.asarray(vals, float)
    _, inv = np.unique(np.asarray(days), return_inverse=True)
    s, c = np.bincount(inv, weights=v), np.bincount(inv).astype(float)
    g = len(s)
    rng, m = np.random.default_rng(seed), np.empty(n)
    for a in range(0, n, 1000):
        k = min(1000, n - a)
        ix = rng.integers(0, g, (k, g))
        m[a:a + k] = s[ix].sum(1) / c[ix].sum(1)
    lo, hi = np.quantile(m, [ALPHA / 2, 1 - ALPHA / 2])
    return float(v.mean()), float(lo), float(hi)


def verdict_of(n, lo, hi):
    if n < MIN_TRADES:
        return "stop", f"回数が足りない（{n}回＜{MIN_TRADES}回＝判定しない）"
    if lo > 0:
        return "plus", "費用後プラス（オーナーに諮る）"
    if hi < 0:
        return "stop", "費用後マイナス"
    return "stop", "0と区別できない"


def period_of(day):
    y = int(day[:4])
    return next(k for k, (a, b) in PERIODS.items() if a <= y <= b)


def merge(shards, mode):
    by = {s["year"]: s for s in shards}
    miss = [y for y in YEARS if y not in by]
    if miss:
        raise SystemExit(f"🚨 年がそろっていない：{miss}")
    codes = {s["code"] for s in shards}
    if codes != {code_sha()[:12]} or any(s["mode"] != mode for s in shards):
        raise SystemExit(f"🚨 道具の指紋か mode が合わない：{codes}")
    tot = {"days": 0, "closed": 0, "ok": 0, "strong": 0, "touch_one": 0, "signal": 0, "skip_beyond_stop": 0,
           "trades": 0, "no_tp": 0, "missing": {}, "lead_side": {}, "lines": {}}
    for y in YEARS:
        c = by[y]["counts"]
        for k in ("days", "closed", "ok", "strong", "touch_one", "signal", "skip_beyond_stop", "trades", "no_tp"):
            tot[k] += c[k]
        for k in ("missing", "lead_side", "lines"):
            for a, b in c[k].items():
                tot[k][a] = tot[k].get(a, 0) + b
    open_days = tot["days"] - tot["closed"]
    tot["missing_days"] = sum(tot["missing"].values())
    tot["missing_ratio"] = round(tot["missing_days"] / open_days, 6) if open_days else None
    tot["by_year"] = {str(y): by[y]["counts"]["trades"] for y in YEARS}
    trades = [t for y in YEARS for t in by[y].get("trades", [])]
    return tot, trades


def audit_rows(trades):
    rows = []
    for t in trades:
        for x in t["legs"]:
            rows.append({"study": CID, "market": "fx", "symbol": x["pair"], "side": t["side"], "signal_time": t["signal_time"],
                         "entry_time": x["entry_time"], "exit_time": x["exit_time"], "entry_price": x["entry"],
                         "exit_price": x["exit"], "stop_price": x["stop"], "unit": "pips",
                         "gross": round(x["net"] + x["cost"], 4), "cost": x["cost"], "net": x["net"],
                         "exit_reason": x["why"], "period": period_of(t["day"])})
    return rows


def summary(trades):
    if not trades:
        return {"n": 0}
    v = [t["net"] for t in trades]
    mean, lo, hi = boot(v, [t["day"] for t in trades])
    legs = [x for t in trades for x in t["legs"]]
    by = lambda f: {k: {"n": len(g), "mean": round(float(np.mean([t["net"] for t in g])), 4),
                        "win": round(float(np.mean([t["net"] > 0 for t in g])), 4)}
                    for k, g in sorted(_group(trades, f).items())}
    return {"n": len(trades), "mean": round(mean, 4), "lo": round(lo, 4), "hi": round(hi, 4),
            "win": round(float(np.mean([x > 0 for x in v])), 4),
            "cost": round(float(np.mean([x["cost"] for x in legs])), 4),
            "exits": {EXIT_JP[k]: sum(x["why"] == k for x in legs) for k in EXIT_JP},
            "by_leg_exit": {EXIT_JP[k]: {"n": len(g), "mean": round(float(np.mean([x["net"] for x in g])), 4)}
                            for k, g in sorted(_group(legs, lambda x: x["why"]).items())},
            "by_lead_side": by(lambda t: f"{t['lead']} {'買い' if t['side'] > 0 else '売り'}"),
            "by_year": by(lambda t: t["day"][:4]),
            "by_line": {k: {"n": len(g), "mean": round(float(np.mean([x["net"] for x in g])), 4)}
                        for k, g in sorted(_group(legs, lambda x: LINE_JP[x["line"]]).items())}}


def _group(xs, f):
    out = {}
    for x in xs:
        out.setdefault(f(x), []).append(x)
    return out


def load_out(path=OUT_JSON):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def judge(mode, shard_dir, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    check_registered(os.path.join(root or HERE, PREREG))
    shards = []
    for fn in sorted(os.listdir(shard_dir)):
        if fn.endswith(".json"):
            with open(os.path.join(shard_dir, fn), encoding="utf-8") as f:
                shards.append(json.load(f))
    prev = load_out(out_json)
    if prev.get("verdicts"):
        raise SystemExit("🚨 もう判定した（1回だけ）")
    tot, trades = merge(shards, mode)
    now = now or dt.datetime.now(JST)
    base = {"kind": "backtest", "unit": "pips", "source": "Dukascopy の1分足（売値と買値）から作った5分足",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(),
            "prereg_sha256": hashlib.sha256(open(os.path.join(root or HERE, PREREG), "rb").read()).hexdigest(),
            "data": f"{FIRST}〜{LAST} の日本時間の月〜木（2010〜2016＝B・2017〜2026＝A は読むだけ）",
            "titles": {CID: TITLE}, "counts": tot}
    if mode == "check":
        base["stage"] = "checked"
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if tot["missing_ratio"] is not None and tot["missing_ratio"] > MAX_SKIP:
        base.update(stage="stopped_data", note=f"足りない日が {tot['missing_ratio']:.1%}＞{MAX_SKIP:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    import result_audit as RA
    rows = audit_rows(trades)
    ctx = RA.Context(kind="trade", no_friday=True)
    try:
        aud = RA.gate(rows, ctx, CID, root=root, waivers=waivers)
    except RA.AuditError as e:
        base.update(stage="audit_stopped", note=str(e))
        write(base, out_json, out_md)
        return base
    s = summary(trades)
    status, reason = verdict_of(s["n"], s.get("lo", 0.0), s.get("hi", 0.0))
    if any(f["check"] == "G1" for f in aud["findings"]):
        reason += "・良すぎる印（G1）＝数え直しが必須"
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                pooled=s, periods={k: summary([t for t in trades if period_of(t["day"]) == k]) for k in PERIODS},
                verdict=reason, stopped=status == "stop")
    base["verdicts"] = {CID: {"status": status, "decided_on": now.date().isoformat(), "n": s["n"],
                              "mean": s.get("mean"), "lo": s.get("lo"), "hi": s.get("hi"),
                              "reason": f"{reason}（過去のデータで1回だけ数えた・1回＝2ペアの pips の合計・"
                                        f"勝率 {s.get('win', 0):.1%}・機械の決まりは裁量の一部だけ）"}}
    write(base, out_json, out_md)
    return base


def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def render_md(d):
    c = d["counts"]
    L = [f"# {CID} 手法2の過去のデータでの検証（{d['generated_jst']}）", "", TITLE, "",
         "研究の記録で、投資助言ではありません。", "", "## 件数（損益ではない）", "",
         f"- 数える日 {c['days']}（休み {c['closed']}・足りない {c['missing_days']}＝{(c['missing_ratio'] or 0):.2%}）",
         f"- 最強通貨の条件がそろった日 {c['strong']}・片方だけ当たった日 {c['touch_one']}・2ペアとも当たった日 {c['signal']}",
         f"- 入る値がもう損切りの外で見送った合図 {c['skip_beyond_stop']}・取引 {c['trades']}（利確の線が無い足 {c['no_tp']}）",
         "- 年ごとの取引：" + "・".join(f"{y} {n}" for y, n in c["by_year"].items()),
         "- 最強通貨と向き：" + "・".join(f"{k} {v}" for k, v in sorted(c["lead_side"].items())),
         "- 入った線：" + "・".join(f"{k} {v}" for k, v in sorted(c["lines"].items())), ""]
    if c["missing"]:
        L.insert(-1, "- 足りない日の理由：" + "・".join(f"{k} {v}" for k, v in sorted(c["missing"].items())))
    if d.get("stage") == "done":
        p = d["pooled"]
        L += ["## 判定（1回だけ）", "", f"**{d['verdict']}**（点検の指紋 `{d['audit_fingerprint']}`）", "",
              f"- {p['n']}回・費用後の平均 {p['mean']:+.2f}pips（95%の幅 {p['lo']:+.2f}〜{p['hi']:+.2f}）・勝率 {p['win']:.1%}・"
              f"1ペアあたりの費用 {p['cost']:.2f}pips", ""]
        for k, s in d["periods"].items():
            if s.get("n"):
                L.append(f"- 期間 {k}（読むだけ）：{s['n']}回・平均 {s['mean']:+.2f}（{s['lo']:+.2f}〜{s['hi']:+.2f}）")
        L.append("")
    elif d.get("stage") != "checked":
        L += [f"## 止まった：{d.get('note', '')}", ""]
    return "\n".join(L) + "\n"


# ════════════════════ CLI ════════════════════

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["prep", "check", "run", "judge"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--raw", default="sc-raw")
    ap.add_argument("--bars", default="sc-bars")
    ap.add_argument("--budget-min", type=float, default=None, help="prep：取りに行く時間の上限（分）")
    ap.add_argument("--out", default="sc-shard")
    ap.add_argument("--shards", default="sc-shard")
    ap.add_argument("--judge-mode", dest="jmode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    if a.mode == "prep":
        return prep(a.year, a.raw, a.bars, budget_min=a.budget_min)
    if a.mode in ("check", "run"):
        check_registered(os.path.join(HERE, PREREG))
        s = shard(a.year, a.mode, a.bars)
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, f"{a.year}.json"), "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False)
        c = s["counts"]
        print(f"{a.year}: 日 {c['days']}・休み {c['closed']}・足りない {sum(c['missing'].values())}・取引 {c['trades']}")
        return 0
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    d = judge(a.jmode, a.shards, w)
    c = d["counts"]
    print(f"{CID} {d.get('stage')}：日 {c['days']}・足りない {c['missing_ratio']}・取引 {c['trades']}")
    if d.get("stage") == "done":
        print(f"判定：{d['verdict']}（点検の指紋 {d['audit_fingerprint']}）")
    elif d.get("note"):
        print(d["note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
