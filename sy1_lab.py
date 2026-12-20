"""SY1 システムトレードの「まだ試していない5つ」をまとめて数える（事前登録＝PILLAR_PREREG.md「SY1」・1回だけ）

  A 株価指数の短期の押し目買い（日経・S&P500・ナスダック100）
  B 資産をまたいだ乗り換え（相対モメンタム・SPY/EFA/TLT/GLD と現金 SHY）
  C 値動きの大きさでそろえて分散して持つ（リスクパリティ）
  D 季節で持つ／持たない（ハロウィン効果など・日経と S&P500）
  E ビットコインの曜日・週末の癖

使い方（この順・1回ずつ）:
    python sy1_lab.py fetch   # Yahoo の日足を sy1-data/ に置く（データの指紋を出す）
    python sy1_lab.py check   # 損益を見ない回（回数・抜け・止める条件だけ）
    python sy1_lab.py run     # 点検（result_audit.gate）を通してから、1回だけ数える
"""
import hashlib
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "sy1-data")
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "sy1-lab.json", "sy1-lab.md"
END = "2026-11-30"
IDX = {"^N225": "日経平均", "^GSPC": "S&P500", "^NDX": "ナスダック100"}
ETF = ("SPY", "EFA", "TLT", "GLD", "SHY")
BTC = "BTC-USD"
FIN_YEAR = 0.03
SEED = 20261220
N_BOOT = 10000
MAX_MISSING = 0.02

# A 押し目買い
A_IS_END, A_OOS = "2004-12-31", "2005-01-01"
A_START = "1970-01-01"
A_COST_RT = 0.0005          # 往復 0.05％
A_TOP, A_MIN_IS = 5, 50
# B 乗り換え・C 分散
BC_IS_END, BC_OOS = "2014-12-31", "2015-01-01"
BC_COST = 0.001             # 入れ替えた額 × 0.1％
B_TOP, C_TOP = 3, 3
# D 季節
D_IS_END, D_OOS = "2004-12-31", "2005-01-01"
D_COST_SIDE = 0.00025
# E ビットコイン
E_IS_END, E_OOS = "2020-12-31", "2021-01-01"
E_COST_RT = 0.0015
WD = "月火水木金土日"


# ════════════════ データ ════════════════
def fetch():
    import yfinance as yf
    os.makedirs(DATA, exist_ok=True)
    a = yf.download(list(IDX), start="1965-01-01", end="2026-12-01", progress=False, auto_adjust=False)["Close"]
    b = yf.download(list(ETF), start="2002-01-01", end="2026-12-01", progress=False, auto_adjust=True)["Close"]
    c = yf.download([BTC, "JPY=X"], start="1996-01-01", end="2026-12-01", progress=False, auto_adjust=False)["Close"]
    a.to_csv(os.path.join(DATA, "idx.csv"))
    b.to_csv(os.path.join(DATA, "etf.csv"))
    c.to_csv(os.path.join(DATA, "btc.csv"))
    print("データの指紋", data_sha())


def data_sha():
    m = hashlib.sha256()
    for f in ("idx.csv", "etf.csv", "btc.csv"):
        m.update(open(os.path.join(DATA, f), "rb").read())
    return m.hexdigest()[:12]


def load(f):
    x = pd.read_csv(os.path.join(DATA, f), index_col=0)
    x.index = pd.to_datetime(x.index)
    return x[x.index <= END]


def code_sha():
    return hashlib.sha256(open(os.path.abspath(__file__), "rb").read().replace(b"\r\n", b"\n")).hexdigest()


# ════════════════ 共通の部品 ════════════════
def nw_t(v, lag):
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    n = len(v)
    if n < 10 or v.std() == 0:
        return 0.0
    e = v - v.mean()
    s = e @ e / n
    for k in range(1, lag + 1):
        s += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return float(v.mean() / math.sqrt(s / n)) if s > 0 else 0.0


def p_one(t):
    return 0.5 * math.erfc(t / math.sqrt(2))


def sharpe(v, k=252):
    v = np.asarray(v, float)
    return float(v.mean() / v.std() * math.sqrt(k)) if len(v) > 1 and v.std() > 0 else 0.0


def halves(v):
    h = len(v) // 2
    return float(np.mean(v[:h])) if h else 0.0, float(np.mean(v[h:])) if h else 0.0


def rsi(close, n):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def long_machine(enter, exit_now, hold=None):
    """買いだけ。enter・exit_now はその日の終値で分かる真偽。返り値＝その日の終値で決めた持ち（0/1）"""
    n = len(enter)
    out = np.zeros(n)
    pos = held = 0
    for i in range(n):
        if pos:
            held += 1
            if (hold is not None and held >= hold) or (hold is None and exit_now[i]):
                pos = held = 0
        if not pos and enter[i]:
            pos, held = 1, 0
        out[i] = pos
    return out


def segments(p):
    """持っている続きの区間（i〜j）"""
    out, i, n = [], 0, len(p)
    while i < n:
        if p[i] == 0:
            i += 1
            continue
        j = i
        while j + 1 < n and p[j + 1] == p[i]:
            j += 1
        out.append((i, j))
        i = j + 1
    return out


# ════════════════ A 押し目買い ════════════════
def a_variants():
    V = []
    for kind, ths in (("rsi", (5, 10, 20)), ("down", (3, 4, 5))):
        for th in ths:
            for filt in ("なし", "200日線より上"):
                for ex in ("5日線を越えたら", "RSI70", 3, 5):
                    V.append((kind, th, filt, ex))
    return V


def a_series(close, v):
    kind, th, filt, ex = v
    r2 = rsi(close, 2)
    up = close.diff() > 0
    if kind == "rsi":
        en = (r2 < th).values
    else:
        dn = close.diff() < 0
        en = dn.rolling(th).sum().eq(th).values
    if filt != "なし":
        en = en & (close > close.rolling(200).mean()).values
    en = en & close.rolling(200).count().ge(200).values
    if ex == "5日線を越えたら":
        exn = (close > close.rolling(5).mean()).values
    elif ex == "RSI70":
        exn = (r2 > 70).values
    else:
        exn = None
    del up
    return long_machine(en, exn, hold=ex if isinstance(ex, int) else None)


def a_pnl(pos, close, delay=2):
    r = np.log(close).diff().fillna(0).values
    p = pd.Series(pos).shift(delay).fillna(0).values
    cost = np.abs(np.diff(np.r_[0, p])) * A_COST_RT / 2 + p * FIN_YEAR / 252
    return p * r - cost, p, r, cost


def a_name(sym, v):
    kind, th, filt, ex = v
    e = f"{ex}日持つ" if isinstance(ex, int) else ex
    c = f"RSI(2)<{th}" if kind == "rsi" else f"{th}日続けて下げ"
    return f"A {IDX[sym]} {c}・{filt}・{e}"


# ════════════════ B 乗り換え・C 分散 ════════════════
def month_first_days(idx):
    """各月の最初の取引日の位置（その日の終値で入れ替える＝月末に決めて1日遅らせる）"""
    s = pd.Series(range(len(idx)), index=idx)
    return s.groupby([idx.year, idx.month]).first().values


def run_weights(px, decide):
    """decide(i_end) → 重みの辞書（月末 i_end の終値までで決める）。次の取引日の終値で入れ替える。返り値＝日々の損益・入れ替えた額"""
    r = np.log(px).diff().fillna(0)
    sr = np.exp(r.values) - 1
    cols = list(px.columns)
    firsts = month_first_days(px.index)
    w = np.zeros(len(cols))
    port = np.zeros(len(px))
    turn = np.zeros(len(px))
    change = {int(f): int(f) - 1 for f in firsts if f > 0}
    for i in range(1, len(px)):
        port[i] = float(w @ sr[i])
        drift = w * (1 + sr[i])
        w = drift / drift.sum() if drift.sum() > 0 else drift
        if i in change:
            nw = decide(change[i])
            if nw is not None:
                tgt = np.array([nw.get(c, 0.0) for c in cols])
                turn[i] = np.abs(tgt - w).sum()
                w = tgt
    return port, turn


def b_variants():
    return [(L, k, ab) for L in (1, 3, 6, 9, 12) for k in (1, 2) for ab in (False, True)]


def b_decide(px, v):
    L, k, ab = v
    risky = ["SPY", "EFA", "TLT", "GLD"]
    days = int(round(L * 21))

    def f(i):
        if i - days < 0 or px[risky + ["SHY"]].iloc[i - days].isna().any():
            return None
        sc = px.iloc[i] / px.iloc[i - days] - 1
        top = sorted(risky, key=lambda c: -sc[c])[:k]
        w = {}
        for c in top:
            dst = c if (not ab or sc[c] > sc["SHY"]) else "SHY"
            w[dst] = w.get(dst, 0) + 1 / k
        return w
    return f


def eq_decide(px, cols):
    def f(i):
        return {c: 1 / len(cols) for c in cols}
    return f


def c_variants():
    return [(S, n, tv) for S in ("株・債券・金", "米株・外国株・債券・金") for n in (60, 120, 250) for tv in (False, True)]


def c_decide(px, v):
    S, n, tv = v
    cols = ["SPY", "TLT", "GLD"] if S == "株・債券・金" else ["SPY", "EFA", "TLT", "GLD"]
    r = np.log(px[cols]).diff()

    def f(i):
        if i - n < 1:
            return None
        rr = r.iloc[i - n + 1:i + 1]
        if rr.isna().any().any():
            return None
        sd = rr.std().values
        w = (1 / sd) / (1 / sd).sum()
        if tv:
            pv = float(np.sqrt(w @ rr.cov().values @ w) * math.sqrt(252))
            w = w * min(2.0, 0.10 / pv)
        return dict(zip(cols, w))
    return f


def sixty_forty(px):
    return lambda i: {"SPY": 0.6, "TLT": 0.4}


def bc_net(port, turn, w_sum=None):
    cost = turn * BC_COST
    if w_sum is not None:   # 1倍を超えた分の借り入れの費用
        cost = cost + np.clip(w_sum - 1, 0, None) * FIN_YEAR / 252
    return port - cost


def lev_series(px, decide):
    """重みの合計（1倍を超えた分＝借り入れ）を日ごとに持つ"""
    firsts = month_first_days(px.index)
    out = np.zeros(len(px))
    cur = 0.0
    change = {int(f): int(f) - 1 for f in firsts if f > 0}
    for i in range(1, len(px)):
        if i in change:
            nw = decide(change[i])
            if nw is not None:
                cur = sum(nw.values())
        out[i] = cur
    return out


def max_dd(v):
    c = np.cumsum(np.log1p(np.asarray(v)))
    return float(np.max(np.maximum.accumulate(c) - c)) if len(c) else 0.0


def block_boot_sharpe_diff(a, b, block=63, n=N_BOOT, seed=SEED):
    """a と b のシャープの差（obs）と、日々の損益を 63日のかたまりで引き直したときに差が 0 以下になる割合（p）"""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a), np.asarray(b)
    T = len(a)
    nb = int(math.ceil(T / block))
    obs = sharpe(a) - sharpe(b)
    cnt = 0
    for _ in range(n):
        st = rng.integers(0, T - block, nb)
        ix = (st[:, None] + np.arange(block)).ravel()[:T]
        d = sharpe(a[ix]) - sharpe(b[ix])
        cnt += d <= 0            # 引き直した差が 0 以下になった割合＝p
    return obs, cnt / n


# ════════════════ D 季節 ════════════════
D_RULES = {"11〜4月だけ持つ": {11, 12, 1, 2, 3, 4}, "9月だけ持たない": set(range(1, 13)) - {9}, "11〜1月だけ持つ": {11, 12, 1}}


def d_month(close):
    m = close.resample("ME").last().dropna()
    return np.log(m).diff().dropna()


# ════════════════ E ビットコイン ════════════════
E_RULES = {**{f"{WD[d]}曜日だけ持つ": {d} for d in range(7)}, "土日だけ持つ": {5, 6}, "月〜金だけ持つ": {0, 1, 2, 3, 4}}


def e_pnl(close, days):
    r = np.log(close).diff().fillna(0).values
    p = np.isin(close.index.dayofweek, list(days)).astype(float)   # その日の値動き（前の日の 0時 UTC → その日の終わり）
    cost = np.abs(np.diff(np.r_[0, p])) * E_COST_RT / 2
    return p * r - cost, p, r, cost


# ════════════════ 数える ════════════════
def split_mask(idx, is_end, oos):
    return idx <= pd.Timestamp(is_end), idx >= pd.Timestamp(oos)


def excess(v, p, r, m):
    mu = r[m].mean()
    return v[m] - p[m] * mu


def build():
    I = load("idx.csv")
    E = load("etf.csv")
    B = load("btc.csv")
    out = {"A": [], "B": [], "C": [], "D": [], "E": []}
    # A
    for sym in IDX:
        c = I[sym].dropna()
        c = c[c.index >= A_START]
        im, om = split_mask(c.index, A_IS_END, A_OOS)
        for v in a_variants():
            pos = a_series(c, v)
            val, p, r, cost = a_pnl(pos, c)
            out["A"].append(dict(name=a_name(sym, v), sym=sym, v=v, idx=c.index, val=val, p=p, r=r, cost=cost, im=im, om=om))
    # B・C
    px = E[list(ETF)].dropna()
    im, om = split_mask(px.index, BC_IS_END, BC_OOS)
    ew_port, ew_turn = run_weights(px, eq_decide(px, ["SPY", "EFA", "TLT", "GLD"]))
    ew = bc_net(ew_port, ew_turn)
    sf_port, sf_turn = run_weights(px, sixty_forty(px))
    sf = bc_net(sf_port, sf_turn)
    cash = np.r_[0, np.exp(np.log(px["SHY"]).diff().fillna(0).values[1:]) - 1]
    spy = np.r_[0, np.exp(np.log(px["SPY"]).diff().fillna(0).values[1:]) - 1]
    for v in b_variants():
        port, turn = run_weights(px, b_decide(px, v))
        net = bc_net(port, turn)
        L, k, ab = v
        out["B"].append(dict(name=f"B 過去{L}か月で強い{k}つ・{'現金より弱ければ現金' if ab else '必ず持つ'}", v=v, idx=px.index, net=net, turn=turn, im=im, om=om))
    for v in c_variants():
        dec = c_decide(px, v)
        port, turn = run_weights(px, dec)
        net = bc_net(port, turn, lev_series(px, dec) if v[2] else None)
        S, n, tv = v
        out["C"].append(dict(name=f"C {S}・{n}日の値動き・{'年10％に合わせる（2倍まで）' if tv else 'そのまま'}", v=v, idx=px.index, net=net, turn=turn, im=im, om=om))
    bench = dict(ew=ew, sf=sf, cash=cash, spy=spy, idx=px.index, im=im, om=om)
    # D
    for sym in ("^N225", "^GSPC"):
        cd = I[sym].dropna()[I[sym].dropna().index >= A_START]
        mr = d_month(cd)
        last_day = cd.groupby([cd.index.year, cd.index.month]).apply(lambda s: s.index[-1])   # その月の最後の取引日（点検の行だけに使う）
        for nm, months in D_RULES.items():
            hold = np.isin(mr.index.month, list(months))
            out["D"].append(dict(name=f"D {IDX[sym]} {nm}", sym=sym, mr=mr, hold=hold, last_day=last_day))
    # E
    bc = B[BTC].dropna()
    im_e, om_e = split_mask(bc.index, E_IS_END, E_OOS)
    for nm, days in E_RULES.items():
        val, p, r, cost = e_pnl(bc, days)
        out["E"].append(dict(name=f"E ビットコイン {nm}", idx=bc.index, val=val, p=p, r=r, cost=cost, im=im_e, om=om_e))
    return out, bench, dict(I=I, E=E, B=B)


def coverage(raw):
    """平日のうち値の無い日の割合（その銘柄の最初の日から）"""
    res = {}
    for key, df in (("idx", raw["I"]), ("etf", raw["E"]), ("btc", raw["B"])):
        for c in df.columns:
            s = df[c].dropna()
            if s.empty:
                res[c] = None
                continue
            wd = pd.bdate_range(s.index[0], s.index[-1])
            miss = 1 - len(s.index.intersection(wd)) / len(wd)
            res[c] = round(float(miss), 4)
    return res


def check_stops(cov, out):
    stops = []
    for c, m in cov.items():
        if c in ("^N225",):          # 日本の祝日・年末年始は平日でも休み（年15〜18日＝約6％）＝上限 8％
            if m is None or m > 0.08:
                stops.append(f"{c} の抜けが多すぎる（{m}）")
        elif c in ("BTC-USD",):
            continue                   # 土日も動く（平日の抜けはほぼ0のはず）
        elif c == "JPY=X":
            continue
        elif m is None or m > 0.05:    # 米国の祝日（年9日前後＝約3.5％）を含む
            stops.append(f"{c} の抜けが多すぎる（{m}）")
    for f in ("A", "B", "C", "D", "E"):
        if not out[f]:
            stops.append(f"{f} の通りが0")
    for x in out["A"]:
        n_is = len([s for s in segments(x["p"][x["im"]])])
        if n_is == 0:
            stops.append(f"{x['name']} の選ぶ期間の取引が0")
    return stops


def counts(out):
    c = {}
    for x in out["A"] + out["E"]:
        c[x["name"]] = dict(is_n=len(segments(x["p"][x["im"]])), oos_n=len(segments(x["p"][x["om"]])))
    for x in out["B"] + out["C"]:
        c[x["name"]] = dict(is_turn=round(float(x["turn"][x["im"]].sum()), 2), oos_turn=round(float(x["turn"][x["om"]].sum()), 2))
    for x in out["D"]:
        c[x["name"]] = dict(months=int(len(x["mr"])), held=int(x["hold"].sum()))
    return c


def check_registered():
    t = open(os.path.join(HERE, PREREG), encoding="utf-8").read()
    if code_sha()[:12] not in t:
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def load_out():
    try:
        return json.load(open(os.path.join(HERE, OUT_JSON), encoding="utf-8"))
    except OSError:
        return {}


def check():
    check_registered()
    if load_out().get("stage") == "done":
        raise SystemExit("🚨 もう数えた（1回だけ）")
    out, bench, raw = build()
    cov = coverage(raw)
    stops = check_stops(cov, out)
    res = dict(prereg="SY1", stage="check_stopped" if stops else "checked", code_sha256=code_sha(), data_sha=data_sha(),
               coverage=cov, stops=stops, counts=counts(out),
               n_variants={f: len(out[f]) for f in out})
    json.dump(res, open(os.path.join(HERE, OUT_JSON), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: res[k] for k in ("stage", "data_sha", "stops", "n_variants", "coverage")}, ensure_ascii=False))


# ════════════════ 点検の行 ════════════════
def _iso(t, hour):
    return (pd.Timestamp(t) + pd.Timedelta(hours=hour)).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def trade_rows_daily(x, study, market, symbol, hour):
    rows = []
    idx, p, r, cost = x["idx"], x["p"], x["r"], x["cost"]
    for i, j in segments(p):
        k = min(j + 1, len(p) - 1)
        g = float(r[i:j + 1].sum()) * 100
        c = float(cost[i:k + 1].sum()) * 100
        ent = idx[i - 1] if i > 0 else idx[i]
        rows.append({"study": study, "market": market, "symbol": symbol, "side": 1,
                     "signal_time": _iso(idx[max(i - 2, 0)], hour), "entry_time": _iso(ent, hour), "exit_time": _iso(idx[j], hour),
                     "unit": "pct", "gross": round(g, 6), "cost": round(c, 6), "net": round(g - c, 6), "exit_reason": "RULE",
                     "period": "選ぶ期間" if x["im"][j] else "確かめる期間"})
    return rows


def month_rows(idx, net, study, symbol, im):
    s = pd.Series(net, index=idx)
    rows = []
    for (y, m), g in s.groupby([idx.year, idx.month]):
        if len(g) < 2:
            continue
        val = float(np.log1p(g).sum()) * 100
        rows.append({"study": study, "market": "index", "symbol": symbol, "side": 1,
                     "signal_time": _iso(g.index[0], 21), "entry_time": _iso(g.index[0], 21), "exit_time": _iso(g.index[-1], 21),
                     "unit": "pct", "gross": round(val, 6), "cost": 0.0, "net": round(val, 6), "exit_reason": "MONTH",
                     "period": "選ぶ期間" if g.index[-1] <= pd.Timestamp(BC_IS_END) else "確かめる期間"})
    return rows


def d_rows(x, study):
    mr, hold = x["mr"], x["hold"]
    rows = []
    ld = x["last_day"]
    for t, v, h in zip(mr.index, mr.values, hold):
        if not h:
            continue
        pm = t - pd.offsets.MonthEnd(1)
        st, en = ld.loc[(pm.year, pm.month)], ld.loc[(t.year, t.month)]   # 入る＝前の月の最後の取引日の終値・出る＝その月の最後の取引日の終値
        hh = 6 if x["sym"] == "^N225" else 21
        rows.append({"study": study, "market": "index", "symbol": x["sym"], "side": 1, "signal_time": _iso(st, hh), "entry_time": _iso(st, hh),
                     "exit_time": _iso(en, hh), "unit": "pct", "gross": round(float(v) * 100, 6), "cost": 0.0, "net": round(float(v) * 100, 6),
                     "exit_reason": "MONTH", "period": "選ぶ期間" if t <= pd.Timestamp(D_IS_END) else "確かめる期間"})
    return rows


# ════════════════ 本番 ════════════════
def run(waivers=None):
    check_registered()
    prev = load_out()
    if prev.get("stage") == "done":
        raise SystemExit("🚨 もう数えた（1回だけ）")
    if prev.get("stage") != "checked" or prev.get("code_sha256") != code_sha() or prev.get("data_sha") != data_sha():
        raise SystemExit("🚨 同じ道具・同じデータの check がまだ（check → run の順・check で止まっていれば数えない）")
    import result_audit as RA
    out, bench, raw = build()
    res = dict(prereg="SY1", code_sha256=code_sha(), data_sha=data_sha(), coverage=prev["coverage"], counts=prev["counts"])
    fps, flags = [], []

    def gate(rows, study):
        ctx = RA.Context(kind="trade", one_at_a_time=True, missing_ratio=0.0)
        a = RA.gate(rows, ctx, study, root=HERE, waivers=waivers or {})
        fps.append(a["fingerprint"][:12])
        flags.extend(f"{study}:{f['check']}" for f in a["findings"])

    # ---- A
    rowsA = []
    for x in out["A"]:
        ex_is = excess(x["val"], x["p"], x["r"], x["im"])
        ex_oos = excess(x["val"], x["p"], x["r"], x["om"])
        x.update(is_sh=sharpe(ex_is), is_n=len(segments(x["p"][x["im"]])), oos_sh=sharpe(ex_oos), oos_n=len(segments(x["p"][x["om"]])),
                 oos_t=nw_t(ex_oos, 10), oos_half=halves(ex_oos), oos_mean_trade_bp=None)
        rowsA.append(dict(name=x["name"], is_sh=x["is_sh"], is_n=x["is_n"], oos_sh=x["oos_sh"], oos_n=x["oos_n"], oos_t=x["oos_t"]))
    selA = sorted([x for x in out["A"] if x["is_n"] >= A_MIN_IS], key=lambda x: -x["is_sh"])[:A_TOP]
    for k, x in enumerate(selA, 1):
        hour = 6 if x["sym"] == "^N225" else 21
        gate(trade_rows_daily(x, f"SY1-A{k}", "index", x["sym"], hour), f"SY1-A{k}")
    # ---- B
    ewm = bench["ew"]
    rowsB = []
    for x in out["B"]:
        d = x["net"] - ewm
        x.update(is_sh=sharpe(d[x["im"]]), oos_sh=sharpe(d[x["om"]]), oos_t=nw_t(d[x["om"]], 20), oos_half=halves(d[x["om"]]),
                 oos_raw_sh=sharpe(x["net"][x["om"]] - bench["cash"][x["om"]]), oos_mdd=max_dd(x["net"][x["om"]]))
        rowsB.append(dict(name=x["name"], is_sh=x["is_sh"], oos_sh=x["oos_sh"], oos_t=x["oos_t"]))
    selB = sorted(out["B"], key=lambda x: -x["is_sh"])[:B_TOP]
    for k, x in enumerate(selB, 1):
        gate(month_rows(x["idx"], x["net"], f"SY1-B{k}", "ROT", x["im"]), f"SY1-B{k}")
    # ---- C
    sfm = bench["sf"]
    rowsC = []
    cash = bench["cash"]
    for x in out["C"]:
        a_is, b_is = x["net"][x["im"]] - cash[x["im"]], sfm[x["im"]] - cash[x["im"]]
        x.update(is_d=sharpe(a_is) - sharpe(b_is), oos_sh=sharpe(x["net"][x["om"]] - cash[x["om"]]), oos_mdd=max_dd(x["net"][x["om"]]))
        rowsC.append(dict(name=x["name"], is_d=x["is_d"], oos_sh=x["oos_sh"]))
    selC = sorted(out["C"], key=lambda x: -x["is_d"])[:C_TOP]
    om = bench["om"]
    spy_mdd = max_dd(bench["spy"][om])
    for k, x in enumerate(selC, 1):
        a_o, b_o = x["net"][om] - cash[om], sfm[om] - cash[om]
        obs, p = block_boot_sharpe_diff(a_o, b_o)
        h = len(a_o) // 2
        x.update(oos_d=obs, oos_p=p, oos_half=(sharpe(a_o[:h]) - sharpe(b_o[:h]), sharpe(a_o[h:]) - sharpe(b_o[h:])))
        gate(month_rows(x["idx"], x["net"], f"SY1-C{k}", "RP", x["im"]), f"SY1-C{k}")
    # ---- D
    rowsD = []
    for k, x in enumerate(out["D"], 1):
        mr, hold = x["mr"], x["hold"]
        isd, oosd = mr.index <= pd.Timestamp(D_IS_END), mr.index >= pd.Timestamp(D_OOS)

        def diff(m):
            a, b = mr.values[m & hold], mr.values[m & ~hold]
            d = a.mean() - b.mean()
            se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
            return float(d), float(d / se)
        x.update(is_d=diff(isd), oos_d=diff(oosd))
        gate(d_rows(x, f"SY1-D{k}"), f"SY1-D{k}")
        rowsD.append(dict(name=x["name"], is_diff_pct=round(x["is_d"][0] * 100, 3), is_t=round(x["is_d"][1], 2),
                          oos_diff_pct=round(x["oos_d"][0] * 100, 3), oos_t=round(x["oos_d"][1], 2)))
    # ---- E
    rowsE = []
    for k, x in enumerate(out["E"], 1):
        ex_is = excess(x["val"], x["p"], x["r"], x["im"])
        ex_oos = excess(x["val"], x["p"], x["r"], x["om"])
        x.update(is_mean=float(ex_is.mean()), is_t=nw_t(ex_is, 5), oos_mean=float(ex_oos.mean()), oos_t=nw_t(ex_oos, 5), oos_half=halves(ex_oos),
                 oos_sh=sharpe(ex_oos, 365))
        gate(trade_rows_daily(x, f"SY1-E{k}", "crypto", BTC, 23), f"SY1-E{k}")
        rowsE.append(dict(name=x["name"], is_bp_day=round(x["is_mean"] * 1e4, 2), is_t=round(x["is_t"], 2),
                          oos_bp_day=round(x["oos_mean"] * 1e4, 2), oos_t=round(x["oos_t"], 2)))

    # ---- 判定
    V = {}
    for x in selA:
        ok = p_one(x["oos_t"]) < 0.05 / A_TOP and min(x["oos_half"]) > 0 and x["oos_n"] >= 20
        V[x["name"]] = "✅" if ok else ("△" if x["oos_sh"] > 0 else "✕")
    for x in selB:
        ok = p_one(x["oos_t"]) < 0.05 / B_TOP and min(x["oos_half"]) > 0
        V[x["name"]] = "✅" if ok else ("△" if x["oos_sh"] > 0 else "✕")
    for x in selC:
        ok = x["oos_p"] < 0.05 / C_TOP and min(x["oos_half"]) > 0 and x["oos_mdd"] < spy_mdd
        V[x["name"]] = "✅" if ok else ("△" if x["oos_d"] > 0 else "✕")
    for x in out["D"]:
        ok = x["is_d"][0] > 0 and p_one(x["oos_d"][1]) < 0.05 / len(out["D"])
        V[x["name"]] = "✅" if ok else ("△" if x["oos_d"][0] > 0 else "✕")
    for x in out["E"]:
        ok = x["is_mean"] > 0 and p_one(x["oos_t"]) < 0.05 / len(out["E"]) and min(x["oos_half"]) > 0
        V[x["name"]] = "✅" if ok else ("△" if x["oos_mean"] > 0 else "✕")

    def pick(x, keys):
        return {k: (round(x[k], 4) if isinstance(x[k], float) else x[k]) for k in keys if k in x}
    res.update(
        stage="done", audit_fingerprint="・".join(fps), audit_flags=flags, verdicts=V,
        A=dict(selected=[pick(x, ("name", "is_sh", "is_n", "oos_sh", "oos_n", "oos_t", "oos_half")) | read_a(x) for x in selA],
               oos_positive_share=round(float(np.mean([r["oos_sh"] > 0 for r in rowsA])), 3), all=rowsA),
        B=dict(selected=[pick(x, ("name", "is_sh", "oos_sh", "oos_t", "oos_half", "oos_raw_sh", "oos_mdd")) for x in selB],
               bench_oos=dict(ew_sh=sharpe(ewm[om] - cash[om]), spy_sh=sharpe(bench["spy"][om] - cash[om]), ew_mdd=max_dd(ewm[om]), spy_mdd=spy_mdd),
               oos_positive_share=round(float(np.mean([r["oos_sh"] > 0 for r in rowsB])), 3), all=rowsB),
        C=dict(selected=[pick(x, ("name", "is_d", "oos_sh", "oos_d", "oos_p", "oos_half", "oos_mdd")) for x in selC],
               bench_oos=dict(sf_sh=sharpe(sfm[om] - cash[om]), sf_mdd=max_dd(sfm[om]), spy_sh=sharpe(bench["spy"][om] - cash[om]), spy_mdd=spy_mdd),
               all=rowsC),
        D=dict(all=rowsD), E=dict(all=rowsE),
        any_ok=[k for k, v in V.items() if v == "✅"])
    json.dump(res, open(os.path.join(HERE, OUT_JSON), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    write_md(res)
    print(json.dumps({k: res[k] for k in ("verdicts", "any_ok", "audit_flags")}, ensure_ascii=False, default=float))


def read_a(x):
    """読むだけ：遅らせない・費用0／2倍・1回の平均（費用後・bp）"""
    out = {}
    c = pd.Series(np.exp(np.cumsum(x["r"])), index=x["idx"])
    pos_raw = pd.Series(x["p"]).shift(-2).fillna(0).values
    for nm, kw in (("遅らせない", dict(delay=1)),):
        v, p, r, _ = a_pnl(pos_raw, c, **kw)
        out[nm] = round(sharpe(excess(v, p, r, x["om"])), 3)
    segs = [s for s in segments(x["p"]) if x["om"][s[1]]]
    if segs:
        tr = [(x["r"][i:j + 1].sum() - x["cost"][i:min(j + 1, len(x["p"]) - 1) + 1].sum()) * 1e4 for i, j in segs]
        out["確かめる期間の1回の平均bp"] = round(float(np.mean(tr)), 2)
        out["持っていた日の割合"] = round(float(x["p"][x["om"]].mean()), 3)
    return out


def write_md(res):
    V = res["verdicts"]
    L = ["# SY1 システムトレードの「まだ試していない5つ」（事前登録＝PILLAR_PREREG.md「SY1」）", "",
         f"- データの指紋 `{res['data_sha']}`・道具の指紋 `{res['code_sha256'][:12]}`・点検の指紋 {res['audit_fingerprint']}",
         f"- **✅：{'・'.join(res['any_ok']) if res['any_ok'] else 'なし'}**", "",
         "## A 株価指数の短期の押し目買い（選ぶ期間〜2004・確かめる期間 2005〜・ふだんの値動きとの差）", "",
         "| やり方 | 選ぶ期間のシャープ（回数） | 確かめる期間のシャープ（回数） | t | 前半／後半（日の平均） | 1回の平均bp | 判定 |", "|---|---|---|---|---|---|---|"]
    for r in res["A"]["selected"]:
        L.append(f"| {r['name']} | {r['is_sh']:+.2f}（{r['is_n']}） | {r['oos_sh']:+.2f}（{r['oos_n']}） | {r['oos_t']:+.2f} | "
                 f"{r['oos_half'][0]*1e4:+.2f}／{r['oos_half'][1]*1e4:+.2f}bp | {r.get('確かめる期間の1回の平均bp')} | {V[r['name']]} |")
    L += [f"- 確かめる期間でプラスだった割合（144通り）：{res['A']['oos_positive_share']:.0%}", "",
          "## B 資産をまたいだ乗り換え（選ぶ期間 2005〜2014・確かめる期間 2015〜・4つ均等との差）", "",
          "| やり方 | 選ぶ期間のシャープ（差） | 確かめる期間のシャープ（差） | t | 前半／後半 | 確かめる期間のシャープ（そのもの） | 最大の下落 | 判定 |", "|---|---|---|---|---|---|---|---|"]
    for r in res["B"]["selected"]:
        L.append(f"| {r['name']} | {r['is_sh']:+.2f} | {r['oos_sh']:+.2f} | {r['oos_t']:+.2f} | {r['oos_half'][0]*1e4:+.2f}／{r['oos_half'][1]*1e4:+.2f}bp | "
                 f"{r['oos_raw_sh']:+.2f} | {r['oos_mdd']:.0%} | {V[r['name']]} |")
    b = res["B"]["bench_oos"]
    L += [f"- 比べる相手（確かめる期間）：4つ均等 シャープ {b['ew_sh']:+.2f}・最大の下落 {b['ew_mdd']:.0%}／SPY だけ {b['spy_sh']:+.2f}・{b['spy_mdd']:.0%}",
          f"- 確かめる期間でプラスだった割合（20通り）：{res['B']['oos_positive_share']:.0%}", "",
          "## C 値動きでそろえて分散して持つ（選ぶ期間 2005〜2014・確かめる期間 2015〜・株6割債券4割とのシャープの差）", "",
          "| やり方 | 選ぶ期間の差 | 確かめる期間のシャープ | 差 | p | 前半／後半の差 | 最大の下落 | 判定 |", "|---|---|---|---|---|---|---|---|"]
    for r in res["C"]["selected"]:
        L.append(f"| {r['name']} | {r['is_d']:+.2f} | {r['oos_sh']:+.2f} | {r['oos_d']:+.2f} | {r['oos_p']:.3f} | {r['oos_half'][0]:+.2f}／{r['oos_half'][1]:+.2f} | {r['oos_mdd']:.0%} | {V[r['name']]} |")
    c = res["C"]["bench_oos"]
    L += [f"- 比べる相手（確かめる期間）：株6割債券4割 シャープ {c['sf_sh']:+.2f}・最大の下落 {c['sf_mdd']:.0%}／SPY だけ {c['spy_sh']:+.2f}・{c['spy_mdd']:.0%}", "",
          "## D 季節で持つ／持たない（選ぶ期間〜2004・確かめる期間 2005〜・持つ月と持たない月の1か月の平均の差）", "",
          "| やり方 | 選ぶ期間の差 | t | 確かめる期間の差 | t | 判定 |", "|---|---|---|---|---|---|"]
    for r in res["D"]["all"]:
        L.append(f"| {r['name']} | {r['is_diff_pct']:+.2f}％ | {r['is_t']:+.2f} | {r['oos_diff_pct']:+.2f}％ | {r['oos_t']:+.2f} | {V[r['name']]} |")
    L += ["", "## E ビットコインの曜日（選ぶ期間〜2020・確かめる期間 2021〜・ふだんの1日との差）", "",
          "| やり方 | 選ぶ期間 bp／日 | t | 確かめる期間 bp／日 | t | 判定 |", "|---|---|---|---|---|---|"]
    for r in res["E"]["all"]:
        L.append(f"| {r['name']} | {r['is_bp_day']:+.2f} | {r['is_t']:+.2f} | {r['oos_bp_day']:+.2f} | {r['oos_t']:+.2f} | {V[r['name']]} |")
    L += ["", "## A の144通りの全部（読むだけ）", "", "| やり方 | 選ぶ期間のシャープ | 回数 | 確かめる期間のシャープ | 回数 | t |", "|---|---|---|---|---|---|"]
    for r in res["A"]["all"]:
        L.append(f"| {r['name']} | {r['is_sh']:+.2f} | {r['is_n']} | {r['oos_sh']:+.2f} | {r['oos_n']} | {r['oos_t']:+.2f} |")
    L += ["", "## B・C の全部（読むだけ）", ""]
    for r in res["B"]["all"]:
        L.append(f"- {r['name']}：選ぶ {r['is_sh']:+.2f}・確かめる {r['oos_sh']:+.2f}（t {r['oos_t']:+.2f}）")
    for r in res["C"]["all"]:
        L.append(f"- {r['name']}：選ぶ期間の差 {r['is_d']:+.2f}・確かめる期間のシャープ {r['oos_sh']:+.2f}")
    L += ["", "研究の記録で、投資助言ではない。"]
    open(os.path.join(HERE, OUT_MD), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "run":
        run(dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a))
    else:
        {"fetch": fetch, "check": check}[cmd]()
