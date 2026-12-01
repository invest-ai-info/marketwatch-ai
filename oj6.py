# -*- coding: utf-8 -*-
"""決まりの紙 v6 の押し目（PILLAR_PREREG.md「OJ」追記⑰）を5分足で探して、紙の上で手じまうまでを数える部品（純関数だけ）。

2026-12-01 オーナー「登録に進む」→ 数え方は「両方」（取引の記録＝trade_v6.py／機械の前向き＝oj6_forward.py）。
決まりは追記⑰と、その続き（細かい読み方）が唯一の正しいもの＝下の定数は写しただけ。

中身
- v5 の部品＝OJ5 の道具（手元の research/oikawa/oj5_lab.py・oj3_lab.py・oj_lab.py）を**そのまま写した**もの
  （線・抜け・3ペアのそろい・30分で30pips・50% の押し・当たり・入る時間・向き・強いほう・命綱・見るペアの線と端・見送り・手じまい）。
  v6=False で呼べば OJ5 と同じ答え（手元で OJ5 の取引 198回と1回ずつ突き合わせる＝v6 の答えは出さない）
- v6 で足した9つ＝入口6つ（run3・sync10・first_pull・age90・hl_ok・wick_ok）と出口3つ（ma_hold・add1・tp_either）
- 足は「売値の5分足＋足の始まりのスプレッド（so）」。時刻は UTC のナノ秒・日本時間の日で区切る

⚠️ 研究の記録のための計算で、投資助言ではない。売買はしない。
"""
import datetime as dt

import numpy as np
import pandas as pd

PAIRS = ("USDJPY", "EURJPY", "GBPJPY")
CROSS = ("EURJPY", "GBPJPY")
OTHER = {"EURJPY": "GBPJPY", "GBPJPY": "EURJPY"}
PIP = {p: 0.01 for p in PAIRS}
JST, LON = "Asia/Tokyo", "Europe/London"
EPS = 1e-7
MIN = 60 * 10 ** 9
BAR = 5 * MIN
Q15 = 15 * MIN

# ════════════════════ v5 の値（OJ・OJ3・OJ5 の登録の写し） ════════════════════
EMA_N = 10
LAST_AFTER_LONDON = 115                                            # ロンドンの始まりの115分後に始まる足まで
LINE_FROM, LINE_TO = 8 * 60, 15 * 60                               # 東京の線＝8:00〜15:00 に始まる足
S1_FROM, S2_FROM = 12 * 60, 15 * 60 + 5
OLD = 6
SLOPE_BARS, USD_MIN, EG_MIN = 12, 2.0, 0.5
FAR, MOM, AGE, AGO, DEP, TOUCH_N, TOL = 20.0, 6, 24, 6, 0.5, 3, 3.0
ENTRY_FROM = 15 * 60
OUT_PIPS = 4.0
SPREAD_MAX, WIDTH_MULT = 2.5, 7.0
FLOW_FROM_BAR, HOLD_BARS = 6, 12
MAX_MISSING = 10
FAR30, FAR_BARS = 30.0, 6
BEFORE, AFTER = (-60, -10), (30, 115)
FLAT_AT = -5
EV_BEFORE_S, EV_AFTER_S, EV_CLOSE_S = 3600, 1800, 300              # 発表の60分前〜30分後は入らない・5分前に手じまう
NS = 10 ** 9
FLOOR_PIPS = {"USDJPY": 1.1, "EURJPY": 1.4, "GBPJPY": 1.6}         # スプレッドの下限（OJ5 の C・B と同じ）
REASONS = ("event", "spread", "stop", "width", "watch")

# ════════════════════ v6 の値（追記⑰） ════════════════════
RUN_BARS = 3                                                       # 勢い＝15分足で3本
SYNC_MIN = 10                                                      # 同時＝3つの最初の抜けが10分以内
AGE_MIN = 90                                                       # 抜けた足の始まりから90分以内
HL_GAP = 2                                                         # 押しのまとまり：EMA10 に届かない足が2本までのすき間は同じ押し（3本続いたら終わり）
NEAR_MA = 3.0                                                      # ma_hold・add1：EMA10 から3pips
V6_FLAGS = ("run3", "sync10", "first_pull", "age90", "hl_ok", "wick_ok")
OPEN_EXITS = ("sl", "tp", "tp2", "own_hold", "sl_hold", "ldn", "time", "event", "flow")   # 足の始値で出るもの（own は始値か線）
PRICE_PENDS = ("sl", "tp", "tp2", "own_hold", "sl_hold")
EXITS = ("tp", "tp2", "sl", "sl_hold", "own", "own_hold", "flow", "time", "ldn", "event")
EXIT_JP = {"tp": "見るペアが端に着いた", "tp2": "入るペアが入る前のいちばん遠い値に着いた", "sl": "見るペアが線の外（ヒゲ）",
           "sl_hold": "見るペアが線と MA の外で確定（待ったあと）", "own": "命綱（ヒゲ）", "own_hold": "命綱の線と MA の外で確定（待ったあと）",
           "flow": "流れ", "time": "60分", "ldn": "始まりの5分前", "event": "発表"}


# ════════════════════ 足・EMA・向き ════════════════════

def london_open_minute(day):
    """その日の英国の朝8時を日本時間の分で（冬 1020＝17:00・夏 960＝16:00）"""
    t = pd.Timestamp(dt.datetime(day.year, day.month, day.day, 8, 0), tz=LON).tz_convert(JST)
    return t.hour * 60 + t.minute


def prev_ema(bucket, close, n=EMA_N):
    """足ごとの「いま動いている15分足の1本前までで確定した EMA」。15分足の終値＝その中で最後に値のある5分足の終値"""
    bucket, close = np.asarray(bucket), np.asarray(close, float)
    N = len(bucket)
    out = np.full(N, np.nan)
    if not N:
        return out
    starts = np.r_[0, np.flatnonzero(bucket[1:] != bucket[:-1]) + 1]
    ends = np.r_[starts[1:], N]
    a, ema = 2.0 / (n + 1), np.nan
    for s0, e0 in zip(starts, ends):
        out[s0:e0] = ema
        seg = close[s0:e0]
        fin = seg[np.isfinite(seg)]
        if len(fin):
            x = float(fin[-1])
            ema = x if np.isnan(ema) else ema + a * (x - ema)
    return out


def shift_diff(x, n=SLOPE_BARS):
    out = np.full(len(x), np.nan)
    out[n:] = x[n:] - x[:-n]
    return out


def dir3(x, lo):
    """向き＝+1（lo 以上）・−1（−lo 以下）・0（その間・計算できない）"""
    with np.errstate(invalid="ignore"):
        return np.where(x >= lo - 1e-9, 1, np.where(x <= -lo + 1e-9, -1, 0)).astype(np.int8)


def build(bars, first, last):
    """ペアごとの5分足（UTC の DatetimeIndex・open high low close＝売値・so＝足の始まりのスプレッド）→ そろえた配列。
    first〜last（日本時間の日付の文字）の平日を数える日にする。OJ・OJ3・OJ5 の build を1つにした写し"""
    idx = None
    for p in PAIRS:
        idx = bars[p].index if idx is None else idx.union(bars[p].index)
    P = {}
    for p in PAIRS:
        r = bars[p].reindex(idx)
        P[p] = {k: r[col].to_numpy(float) for k, col in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("so", "so"))}
    t = idx.as_unit("ns").asi8.copy()
    j = idx.tz_convert(JST)
    minute, wd, day = np.asarray(j.hour * 60 + j.minute), np.asarray(j.weekday), np.asarray(j.strftime("%Y-%m-%d"))
    b15 = t // Q15
    if len(t):
        ud, inv = np.unique(day, return_inverse=True)
        wend = np.array([london_open_minute(dt.date.fromisoformat(str(d))) + LAST_AFTER_LONDON for d in ud], dtype=int)[inv]
    else:
        wend = np.zeros(0, int)
    E = {p: prev_ema(b15, P[p]["c"]) for p in PAIRS}
    ok = np.ones(len(t), bool)
    for p in PAIRS:
        for k in ("o", "h", "l", "c", "so"):
            ok &= np.isfinite(P[p][k])
    days = {}
    if len(t):
        cut = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1, len(t)]
        for a, b in zip(cut[:-1], cut[1:]):
            if wd[a] < 5 and first <= day[a] <= last:
                days[str(day[a])] = np.arange(a, b)
    D = {"P": P, "t": t, "minute": minute, "wd": wd, "day": day, "wend": wend, "jst": j.tz_localize(None), "ok": ok, "days": days, "E": E, "b15": b15}
    with np.errstate(invalid="ignore", divide="ignore"):
        D["eg"] = P["EURJPY"]["c"] / P["GBPJPY"]["c"]
    D["Eg"] = prev_ema(b15, D["eg"])
    D["SU"] = shift_diff(E["USDJPY"]) / PIP["USDJPY"]
    D["SG"] = shift_diff(D["Eg"]) * 1e4
    D["DU"], D["DG"] = dir3(D["SU"], USD_MIN), dir3(D["SG"], EG_MIN)
    n = len(t)
    D["lo"] = D["wend"] - LAST_AFTER_LONDON
    LU, LG = np.full(n, np.nan), np.full(n, np.nan)
    U, E_, G_ = P["USDJPY"], P["EURJPY"], P["GBPJPY"]
    for rows in D["days"].values():
        hit = np.flatnonzero(minute[rows] == D["lo"][rows[0]])
        if not len(hit):
            continue
        r0 = int(rows[hit[0]])
        after = rows[rows >= r0]
        with np.errstate(invalid="ignore", divide="ignore"):
            LU[after] = (U["c"][after] - U["o"][r0]) / PIP["USDJPY"]
            LG[after] = (E_["c"][after] / G_["c"][after] - E_["o"][r0] / G_["o"][r0]) * 1e4
    D["LU"], D["LG"] = LU, LG
    D["LDU"], D["LDG"] = dir3(LU, USD_MIN), dir3(LG, EG_MIN)
    return D


def stamp(D, i):
    return str(D["jst"][i])[:16]


# ════════════════════ 発表（入らない足・5分前に手じまう足） ════════════════════

def blocked_rows(t_ns, fr, to):
    """入らない足＝足の始まりが「発表の60分前〜30分後」（両端を含む）"""
    b = np.zeros(len(t_ns), bool)
    lo = np.searchsorted(t_ns, fr - EV_BEFORE_S * NS, side="left")
    hi = np.searchsorted(t_ns, to + EV_AFTER_S * NS, side="right")
    for a, z in zip(lo, hi):
        b[a:z] = True
    return b


def close_row(t_ns, j, fr):
    """入った足 j のあと最初に来る「発表の5分前」以降に始まる最初の足の番号（先に発表が無ければ None）"""
    c = fr - EV_CLOSE_S * NS
    i = int(np.searchsorted(c, t_ns[j], side="right"))
    if i >= len(c):
        return None
    k = int(np.searchsorted(t_ns, c[i], side="left"))
    return k if k < len(t_ns) else None


def prep_events(D, pev):
    """pev＝{pair: (from_ns, to_ns)}（from の順）→ ペアごとの入らない足と発表の時刻"""
    return {"block": {p: blocked_rows(D["t"], *pev[p]) for p in PAIRS}, "from": {p: pev[p][0] for p in PAIRS}}


NO_EVENTS = {p: (np.array([], np.int64), np.array([], np.int64)) for p in PAIRS}


def events_of(cal):
    """サイトの指標カレンダー（economic-events.json の中身）→ {pair: (from_ns, to_ns)}。
    市場休場（category＝market_holiday）は入れない。affected_assets に all かそのペア（USDJPY=X など）があれば、そのペアの発表"""
    out = {p: [] for p in PAIRS}
    for e in (cal or {}).get("events") or []:
        if e.get("category") == "market_holiday" or not e.get("datetime"):
            continue
        assets = e.get("affected_assets") or []
        t = int(pd.Timestamp(e["datetime"]).tz_convert("UTC").value)
        for p in PAIRS:
            if "all" in assets or f"{p}=X" in assets:
                out[p].append(t)
    res = {}
    for p, ts in out.items():
        a = np.array(sorted(set(ts)), np.int64)
        res[p] = (a, a.copy())
    return res


# ════════════════════ 線・抜け・当たり（OJ3 の写し＋線をずらす shift） ════════════════════

def leg_path(D, p, rows, s, shift=0.0):
    """その日の足ごとの「続いている抜け」。S2（15時までの東京の線）を先に、無ければ S1（12時から見る線）。
    shift＝線を外へずらす pips（記録の境目を調べるときだけ。機械は 0）→ {L, ex, age, t20, ago, touch}"""
    m = D["minute"][rows]
    A = D["P"][p]
    c = A["c"][rows]
    x, y = (A["h"][rows], A["l"][rows]) if s > 0 else (A["l"][rows], A["h"][rows])
    n, pv = len(rows), PIP[p]
    inline = (m >= LINE_FROM) & (m <= LINE_TO)
    top, bot = np.full(n, np.nan), np.full(n, np.nan)
    a = b = np.nan
    for i in range(n):
        if inline[i] and np.isfinite(x[i]):
            a = x[i] if np.isnan(a) else s * max(s * a, s * x[i])
            b = y[i] if np.isnan(b) else s * min(s * b, s * y[i])
        top[i], bot[i] = a, b
    per = []
    for first, lag in ((S2_FROM, 0), (S1_FROM, OLD)):
        Ls, ex, age, t20, ago = (np.full(n, np.nan) for _ in range(5))
        L, br, best, kb, t2 = np.nan, -1, 0.0, -1, np.nan
        for i in range(n):
            if m[i] < first or not np.isfinite(c[i]):
                pass
            else:
                if br >= 0 and s * (c[i] - L) <= 0:
                    L, br, best, kb, t2 = np.nan, -1, 0.0, -1, np.nan
                line = top[i - lag] + s * shift * pv if i >= lag else np.nan
                if br < 0 and i > 0 and np.isfinite(line) and np.isfinite(c[i - 1]) and s * (c[i] - line) > 0 and s * (c[i - 1] - line) <= 0:
                    L, br, best, kb, t2 = line, i, -np.inf, i, np.nan
                if br >= 0:
                    v = s * (x[i] - L) / pv
                    if v > best:
                        best, kb = v, i
                    if np.isnan(t2) and max(best, 0.0) >= FAR - 1e-6:
                        t2 = i - br
            if br >= 0:
                Ls[i], ex[i], age[i], t20[i], ago[i] = L, max(best, 0.0), i - br, t2, i - kb
        per.append((Ls, ex, age, t20, ago))
    s2, s1 = per
    use2 = np.isfinite(s2[0]) & (s2[1] > 0)
    use1 = ~use2 & np.isfinite(s1[0]) & (s1[1] > 0)
    out = {k: np.where(use2, s2[i], np.where(use1, s1[i], np.nan)) for i, k in enumerate(("L", "ex", "age", "t20", "ago"))}
    e = D["E"][p][rows]
    touch = np.zeros(n, bool)
    for i in range(1, n):
        if m[i] < S1_FROM or not np.isfinite(y[i]) or not np.isfinite(c[i - 1]):
            continue
        lv = [e[i], s2[0][i - 1], s1[0][i - 1], np.floor(c[i - 1]) if s > 0 else np.ceil(c[i - 1])]
        if m[i] >= ENTRY_FROM and i >= OLD:
            lv.append(bot[i - OLD])
        touch[i] = any(np.isfinite(v) and s * (c[i - 1] - v) > 0 and s * (y[i] - v) <= TOL * pv + 1e-9 for v in lv)
    out["touch"] = touch
    return out


def short_day(D, rows):
    """8:00〜14:55 の84本のうち欠けが10本を超えるペアがある日（使わない）"""
    m = D["minute"][rows]
    w = (m >= LINE_FROM) & (m <= 14 * 60 + 55)
    return any(84 - int(np.isfinite(D["P"][p]["c"][rows][w]).sum()) > MAX_MISSING for p in PAIRS)


def tokyo_line(D, rows, z, s, shift=0.0):
    """その日の東京の線（8:00〜15:00 に始まる足の高値の最大・売りは安値の最小）。無ければ NaN"""
    m = D["minute"][rows]
    A = D["P"][z]
    x = (A["h"] if s > 0 else A["l"])[rows]
    w = (m >= LINE_FROM) & (m <= LINE_TO) & np.isfinite(x)
    if not w.any():
        return np.nan
    return (np.max(x[w]) if s > 0 else np.min(x[w])) + s * shift * PIP[z]


def three_out(D, rows, s):
    """足ごと：3ペアとも、終値がその日の東京の線の外か（15:05 から）"""
    m = D["minute"][rows]
    out = m >= S2_FROM
    for p in PAIRS:
        T = tokyo_line(D, rows, p, s)
        if not np.isfinite(T):
            return np.zeros(len(rows), bool)
        with np.errstate(invalid="ignore"):
            out &= s * (D["P"][p]["c"][rows] - T) > 0
    return out


def far_pips(D, rows, leg, p, s, k):
    """入るペア p のいまの抜けで、抜けた足から6本以内（足 k まで）のヒゲの、割った線からのいちばん遠く（pips）"""
    age = leg[p]["age"][k]
    if not np.isfinite(age):
        return float("nan")
    br = int(k - age)
    A = D["P"][p]
    x = (A["h"] if s > 0 else A["l"])[rows][br:min(br + FAR_BARS, k) + 1]
    x = x[np.isfinite(x)]
    return float(np.max(s * (x - leg[p]["L"][k])) / PIP[p]) if len(x) else float("nan")


def win_of(mj, lo):
    if lo + BEFORE[0] <= mj <= lo + BEFORE[1]:
        return "before"
    if lo + AFTER[0] <= mj <= lo + AFTER[1]:
        return "after"
    return None


def plan(D, E_, p, q, s, j, leg, k):
    """入る値・命綱・見るペアの2つの線（OJ3 の写し）。→ dict か、見送りの理由"""
    A, B = D["P"][p], D["P"][q]
    o, so, qo = A["o"][j], A["so"][j], B["o"][j]
    if not (np.isfinite(o) and np.isfinite(so) and np.isfinite(qo)):
        return None
    if E_["block"][p][j]:
        return "event"
    if so > SPREAD_MAX * PIP[p] + 1e-12:
        return "spread"
    entry = o + (so if s > 0 else 0.0)
    stop = leg[p]["L"][k] - s * OUT_PIPS * PIP[p]
    w = s * (entry - stop)
    if w <= EPS:
        return "stop"
    if w < WIDTH_MULT * so - 1e-12:
        return "width"
    qs = leg[q]["L"][k] - s * OUT_PIPS * PIP[q]
    qt = leg[q]["L"][k] + s * leg[q]["ex"][k] * PIP[q]
    q_sl, q_tp = s * (qo - qs), s * (qt - qo)
    if q_sl <= EPS or q_tp <= EPS:
        return "watch"
    return {"entry": float(entry), "stop": float(stop), "w": float(w), "q_stop": float(qs), "q_ext": float(qt), "q_sl": float(q_sl), "q_tp": float(q_tp), "cost": float(so)}


# ════════════════════ v6 の入口6つ（追記⑰と続き） ════════════════════

def _three(d, tol, strict):
    """差 d（pips）→ True・False・None（境目）。strict＝0ちょうどは ×（tol=0 のとき）"""
    if d > tol or (tol == 0 and not strict and d >= 0):
        return True
    if d < -tol or tol == 0:
        return False
    return None


def _and(vals):
    vals = list(vals)
    if False in vals:
        return False
    return None if None in vals else True


def break_bar(leg_p, k):
    """入るペアのいまの抜けの、抜けた足（その日の何本目）。抜けていなければ None"""
    age = leg_p["age"][k]
    return None if not np.isfinite(age) else int(k - age)


def run3(D, rows, leg_p, p, s, k, tol=0.0):
    """勢い：抜けた5分足を含む15分足から3本とも抜けた向きで終わり、3本目が確定してから入る"""
    b = break_bar(leg_p, k)
    if b is None:
        return False
    a = int(rows[0])
    B1 = D["b15"][a + b]
    if D["t"][a + k] + BAR < (B1 + RUN_BARS) * Q15:
        return False                                               # 3本目がまだ確定していない
    A, bk = D["P"][p], D["b15"][rows]
    out = []
    for B in range(B1, B1 + RUN_BARS):
        ix = np.flatnonzero((bk == B) & np.isfinite(A["o"][rows]) & np.isfinite(A["c"][rows]))
        if not len(ix):
            return False
        out.append(_three(s * (A["c"][rows][ix[-1]] - A["o"][rows][ix[0]]) / PIP[p], tol, True))
    return _and(out)


def first_out(D, rows, z, s, k, shift=0.0):
    """ペア z で、15:05 に始まる足から足 k までに、終値が初めて東京の線の外（入る向き）で終わった足の時刻（無ければ None）"""
    T = tokyo_line(D, rows, z, s, shift)
    if not np.isfinite(T):
        return None
    m, c = D["minute"][rows], D["P"][z]["c"][rows]
    with np.errstate(invalid="ignore"):
        hit = np.flatnonzero((m >= S2_FROM) & (np.arange(len(rows)) <= k) & np.isfinite(c) & (s * (c - T) > EPS))   # 線と同じ値は外ではない（ずらした線との小数の誤差も同じ値）
    return None if not len(hit) else int(D["t"][int(rows[0]) + hit[0]])


def sync10(D, rows, s, k, shift=0.0):
    """同時：ドル円・ユーロ円・ポンド円の最初の抜けの足の始まりの差が10分以内"""
    ts = [first_out(D, rows, z, s, k, shift) for z in PAIRS]
    if None in ts:
        return False
    return max(ts) - min(ts) <= SYNC_MIN * MIN


def first_pull(D, rows, leg, p, s, k):
    """1回目の押し：抜けた足から合図の足の1本前までのどの足でも、OJ5 の押しの合図（次の足の始値で、伸び20pips 以上のユーロ円か
    ポンド円が 50% 以上押した）が出ていない"""
    b = break_bar(leg[p], k)
    if b is None:
        return False
    a = int(rows[0])
    for x in range(b, k):
        for z in CROSS:
            L, ex = leg[z]["L"][x], leg[z]["ex"][x]
            if not np.isfinite(L) or not ex >= FAR - 1e-6:
                continue
            dep = 1 - s * (D["P"][z]["o"][a + x + 1] - L) / (ex * PIP[z])
            if np.isfinite(dep) and dep >= DEP - 1e-9:
                return False
    return True


def age90(D, rows, leg_p, k):
    """時間の上限：入る足の始まりが、抜けた足の始まりから90分以内"""
    b = break_bar(leg_p, k)
    if b is None:
        return False
    a = int(rows[0])
    return bool(D["t"][a + k] + BAR - D["t"][a + b] <= AGE_MIN * MIN)


def pushes(low_up, e_up, b, k, ema_shift=0.0, pv=0.01):
    """押しの足＝抜けた足の次の足から合図の足までで、EMA10 に届いた足（上向きの形：安値 ≤ EMA）。
    すき間が2本までなら同じ押し → [(最初の足, 最後の足)]（その日の何本目）"""
    out = []
    for i in range(b + 1, k + 1):
        if not (np.isfinite(low_up[i]) and np.isfinite(e_up[i]) and low_up[i] <= e_up[i] + ema_shift * pv + 1e-9):
            continue
        if out and i - out[-1][1] - 1 <= HL_GAP:
            out[-1] = (out[-1][0], i)
        else:
            out.append((i, i))
    return out


def hl_ok(D, rows, leg_p, p, s, k, ema_shift=0.0, tol=0.0):
    """直近の安値・高値（上向きの形＝買い。売りは上下が逆）：いちばん新しい「終わった押し」P について
    (a) P のあと（合図の足まで）の高値が、P が始まる前まで（抜けた足から）の高値を超えた
    (b) P のあとの安値が、P の安値を下回っていない。終わった押し＝そのあと EMA10 に届かない足が3本以上続いた押し。無ければ ○"""
    b = break_bar(leg_p, k)
    if b is None:
        return False
    A = D["P"][p]
    hi, lo, e = (A["h"][rows], A["l"][rows], D["E"][p][rows]) if s > 0 else (-A["l"][rows], -A["h"][rows], -D["E"][p][rows])
    gs = pushes(lo, e, b, k, ema_shift, PIP[p])
    done = [g for g in gs if k - g[1] > HL_GAP]
    if not done:
        return True
    f, l = done[-1]
    if l >= k:
        return True
    pv = PIP[p]
    up_after, up_before = np.nanmax(hi[l + 1:k + 1]), np.nanmax(hi[b:f])
    lo_after, lo_push = np.nanmin(lo[l + 1:k + 1]), np.nanmin(lo[f:l + 1])
    return _and([_three((up_after - up_before) / pv, tol, True), _three((lo_after - lo_push) / pv, tol, False)])


def wick_ok(D, rows, leg_p, p, k, tol=0.0):
    """ヒゲ：抜けた5分足の上ヒゲと下ヒゲの長いほうが、実体より長くない"""
    b = break_bar(leg_p, k)
    if b is None:
        return False
    i = int(rows[0]) + b
    A = D["P"][p]
    o, h, l, c = A["o"][i], A["h"][i], A["l"][i], A["c"][i]
    wick = max(h - max(o, c), min(o, c) - l)
    return _three(round((abs(c - o) - wick) / PIP[p], 6), tol, False)          # 同じ長さは ○（0.001円きざみの値の小数の誤差は丸める）


def flags6(D, rows, leg, p, s, k, tol=0.0, ema_shift=0.0, shift=0.0):
    """入口に足した6つ（leg は線を shift だけずらして作ったもの）"""
    return {"run3": run3(D, rows, leg[p], p, s, k, tol), "sync10": sync10(D, rows, s, k, shift), "first_pull": first_pull(D, rows, leg, p, s, k),
            "age90": age90(D, rows, leg[p], k), "hl_ok": hl_ok(D, rows, leg[p], p, s, k, ema_shift, tol), "wick_ok": wick_ok(D, rows, leg[p], p, k, tol)}


# ════════════════════ 入口（OJ5 の scan_day5 の写し＋v6） ════════════════════

def scan_day(D, day, E_, v6=True):
    """1日の取引（向き・窓ごとに1回）と見送り・どこで落ちたか（stage）。v6=False＝OJ5 と同じ"""
    rows = D["days"][day]
    res = {"trades": [], "skips": [], "stage": {}, "noleg": 0}
    m, a = D["minute"][rows], int(rows[0])
    if D["wd"][a] >= 4:
        return res
    lo = int(D["lo"][a])
    for s in (1, -1):
        leg = {p: leg_path(D, p, rows, s) for p in PAIRS}
        out3 = np.cumsum(three_out(D, rows, s)) > 0
        seen, done = set(), set()
        for k in range(SLOPE_BARS, len(rows) - 1):
            w = win_of(m[k] + 5, lo)
            if w is None or w in done or D["t"][a + k + 1] - D["t"][a + k] != BAR:
                continue
            seen.add("win")
            u, g = (D["DU"][a + k], int(D["DG"][a + k])) if w == "before" else (D["LDU"][a + k], int(D["LDG"][a + k]))
            if u != s or g == 0:
                continue
            seen.add("dir")
            p = "EURJPY" if g == s else "GBPJPY"
            q = OTHER[p]
            if not np.isfinite(leg[p]["L"][k]):
                continue
            seen.add("own")
            if not out3[k]:
                continue
            seen.add("three")
            far = far_pips(D, rows, leg, p, s, k)
            if not far >= FAR30 - 1e-6:
                continue
            seen.add("far30")
            if leg[p]["age"][k] > AGE or leg[p]["ago"][k] > AGO:
                continue
            seen.add("fresh")
            j = a + k + 1
            dep = {z: (1 - s * (D["P"][z]["o"][j] - leg[z]["L"][k]) / (leg[z]["ex"][k] * PIP[z])) if np.isfinite(leg[z]["L"][k]) else np.nan for z in CROSS}
            if not np.isfinite(dep[p]):
                continue
            trig = [z for z in CROSS if np.isfinite(dep[z]) and leg[z]["ex"][k] >= FAR - 1e-6 and dep[z] >= DEP - 1e-9]
            if not trig:
                continue
            seen.add("pull")
            if not any(leg[z]["touch"][max(0, k - TOUCH_N + 1):k + 1].any() for z in PAIRS):
                continue
            seen.add("touch")
            if v6:
                f = flags6(D, rows, leg, p, s, k)
                bad = next((x for x in V6_FLAGS if not f[x]), None)
                for x in V6_FLAGS[:V6_FLAGS.index(bad) if bad else len(V6_FLAGS)]:
                    seen.add(x)
                if bad:
                    continue
            if not np.isfinite(leg[q]["L"][k]):
                res["noleg"] += 1
                res["skips"].append({"day": day, "s": s, "reason": "noleg"})
                continue
            x = plan(D, E_, p, q, s, j, leg, k)
            if x is None:
                continue
            if isinstance(x, str):
                res["skips"].append({"day": day, "s": s, "reason": x})
                continue
            seen.add("in")
            done.add(w)
            res["trades"].append(dict(x, day=day, s=s, pair=p, watch=q, j=j, jst=stamp(D, j), hour=int(m[k] + 5) // 60, win=w, far=far,
                                      trig="両方" if len(trig) == 2 else ("見るペア" if trig[0] == q else "入るペア"),
                                      own_ext=float(leg[p]["L"][k] + s * leg[p]["ex"][k] * PIP[p]),
                                      eg=float(D["SG"][a + k] if w == "before" else D["LG"][a + k]), usd=float(D["SU"][a + k] if w == "before" else D["LU"][a + k])))
        for z in seen:
            res["stage"][z] = res["stage"].get(z, 0) + 1
    return res


# ════════════════════ 手じまい（OJ5 の exit5 の写し＋v6 の ma_hold・tp_either） ════════════════════

def _near(e, x, pv):
    return bool(np.isfinite(e) and np.isfinite(x) and abs(e - x) <= NEAR_MA * pv + 1e-9)


def _beyond(c, line, e, s):
    """終値が線と EMA10 の両方の外（損の側）。EMA が無ければ線だけ。同じ値は外ではない（計算した損切りの線との小数の誤差も同じ値）"""
    if not np.isfinite(c):
        return False
    return s * (c - line) < -EPS and (not np.isfinite(e) or s * (c - e) < -EPS)


def exit6(D, tr, E_, v6=True, start=None, until=None):
    """1回分の手じまい → {exit, px, k, at, pips, r, jst_out}。出る値が取れなければ None。
    v6=False＝OJ5 の exit5 と同じ。start＝見始める足（記録では入った足の次）・until＝この時刻（ns）までにまるごと入る足だけ見る（記録）→ 出ていなければ exit="none\""""
    p, q, s, j = tr["pair"], tr["watch"], tr["s"], tr["j"]
    A, B, t = D["P"][p], D["P"][q], D["t"]
    EA, EB, pp, pq = D["E"][p], D["E"][q], PIP[p], PIP[q]
    entry, S = tr["entry"], tr["stop"]
    SU, SG = (D["DU"], D["DG"]) if tr["win"] == "before" else (D["LDU"], D["LDG"])
    u0, g0 = SU[j - 1], SG[j - 1]
    t_flow, t_end = t[j] + FLOW_FROM_BAR * BAR, t[j] + HOLD_BARS * BAR
    t_flat = t[j] + (int(D["lo"][j]) + FLAT_AT - int(D["minute"][j])) * MIN if tr["win"] == "before" else None
    ev = close_row(t, j, E_["from"][p])
    pend, hold_own, hold_q = None, False, False

    def done(px, why, k, at="open"):
        return {"exit": why, "px": float(px), "k": int(k), "at": at, "pips": float(s * (px - entry) / pp), "r": float(s * (px - entry) / tr["w"]), "jst_out": stamp(D, k)}

    for k in range(j if start is None else start, len(t)):
        if until is not None and t[k] + BAR > until:
            return {"exit": "none", "px": None, "k": int(k), "at": None, "pips": None, "r": None, "jst_out": None}
        if t[k] > t_end + 60 * MIN:
            return None
        if np.isfinite(A["o"][k]) and np.isfinite(A["h"][k]) and np.isfinite(A["l"][k]) and np.isfinite(A["so"][k]):
            ask = A["so"][k] if s < 0 else 0.0
            low = A["l"][k] if s > 0 else A["h"][k]
            if k > j:
                px = A["o"][k] + ask
                if not hold_own and s * (px - S) < 0:
                    if v6 and _near(EA[k], low, pp):
                        hold_own = True
                    else:
                        return done(px, "own", k)
                if pend in PRICE_PENDS:
                    return done(px, pend, k)
                if t_flat is not None and t[k] >= t_flat:
                    return done(px, "ldn", k)
                if t[k] >= t_end:
                    return done(px, "time", k)
                if ev is not None and k >= ev:
                    return done(px, "event", k)
                if pend == "flow":
                    return done(px, "flow", k)
            if not hold_own and ((A["l"][k] <= S + EPS) if s > 0 else (A["h"][k] + ask >= S - EPS)):
                if v6 and _near(EA[k], low, pp):
                    hold_own = True
                else:
                    return done(S, "own", k, "bar")
            if hold_own and pend not in PRICE_PENDS and _beyond(A["c"][k], S, EA[k], s):
                pend = "own_hold"
        if np.isfinite(B["h"][k]) and np.isfinite(B["l"][k]) and pend not in PRICE_PENDS:
            if not hold_q and ((B["l"][k] <= tr["q_stop"] + EPS) if s > 0 else (B["h"][k] >= tr["q_stop"] - EPS)):
                if v6 and _near(EB[k], B["l"][k] if s > 0 else B["h"][k], pq):
                    hold_q = True
                else:
                    pend = "sl"
            if hold_q and pend not in PRICE_PENDS and _beyond(B["c"][k], tr["q_stop"], EB[k], s):
                pend = "sl_hold"
            if pend not in PRICE_PENDS and ((B["h"][k] >= tr["q_ext"] - EPS) if s > 0 else (B["l"][k] <= tr["q_ext"] + EPS)):
                pend = "tp"
        if v6 and pend not in PRICE_PENDS and np.isfinite(A["h"][k]) and np.isfinite(A["l"][k]) and \
                ((A["h"][k] >= tr["own_ext"] - EPS) if s > 0 else (A["l"][k] <= tr["own_ext"] + EPS)):
            pend = "tp2"
        if pend is None and t[k] + BAR >= t_flow and (SU[k] != u0 or SG[k] != g0):
            pend = "flow"
    return None


# ════════════════════ 買い増し（add1） ════════════════════

def add_of(D, tr, out, bid_entry=None, start=None):
    """入った足の次の足から、出るまでに、入るペアの値段が EMA10 から3pips 以内に来たか → {m, t, px（費用込みの値）} か None。
    入った時点ですでに3pips 以内なら足さない。足すのは EMA10＋3pips（売りは −3pips）・その足の始値がもう越えていれば始値。
    買いはその足のスプレッドを払う（最初と同じ）。出た足の中では、命綱より先にその値に着くときだけ足す。bid_entry＝入った値（売値・記録用）"""
    if out is None or out.get("exit") in (None,):
        return None
    p, s, j = tr["pair"], tr["s"], tr["j"]
    A, E, pv, t = D["P"][p], D["E"][p], PIP[p], D["t"]
    o = A["o"][j] if bid_entry is None else bid_entry
    if not (np.isfinite(o) and np.isfinite(E[j])) or s * (o - (E[j] + s * NEAR_MA * pv)) <= 1e-9:
        return None
    end = out["k"]
    for m in range(j + 1 if start is None else start, end + 1):
        if m == end and out["exit"] != "own":
            break                                                  # 始値で出た足（と、まだ出ていない記録の足）では足さない
        if m == end and out.get("at") == "open":
            break
        if not (np.isfinite(A["l"][m]) and np.isfinite(A["h"][m]) and np.isfinite(A["o"][m]) and np.isfinite(E[m])):
            continue
        lvl = E[m] + s * NEAR_MA * pv
        if not ((A["l"][m] <= lvl + EPS) if s > 0 else (A["h"][m] >= lvl - EPS)):
            continue
        if m == end and s * (lvl - tr["stop"]) < 0:
            return None                                            # 命綱に先に着いた
        fill = min(A["o"][m], lvl) if s > 0 else max(A["o"][m], lvl)
        so = A["so"][m] if s > 0 else 0.0
        if not np.isfinite(so):
            return None
        return {"m": int(m), "t": int(t[m]), "px": float(fill + so)}
    return None


def settle(trades, adds):
    """その日の取引（exit 済み）と、それぞれの買い増しの候補 → 1日1回だけ（いちばん早いもの）足して、合計 pips と R を付ける"""
    first = min((a["t"], i) for i, a in enumerate(adds) if a) if any(adds) else None
    out = []
    for i, (tr, a) in enumerate(zip(trades, adds)):
        use = a if (first is not None and first[1] == i) else None
        pv = PIP[tr["pair"]]
        add_pips = float(tr["s"] * (tr["px"] - use["px"]) / pv) if use else 0.0
        total = tr["pips"] + add_pips
        out.append(dict(tr, add=bool(use), add_px=use["px"] if use else None, add_t=use["t"] if use else None,
                        pips_first=tr["pips"], pips_add=add_pips if use else None, pips=total, r=float(total * pv / tr["w"])))
    return out
