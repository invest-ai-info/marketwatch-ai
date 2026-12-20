"""GS1 金銀比（金÷銀）の「離れたら戻る／続く」を 288通りで数える（事前登録＝PILLAR_PREREG.md「GS1」・1回だけ）。

使い方:
    python gs_ratio_lab.py fetch   # Yahoo から日足・1時間足を取って gs-ratio-data/ に置く（指紋を出す）
    python gs_ratio_lab.py run     # 288通りを数えて gs-ratio-lab.md・gs-ratio-lab.json を書く

取引の形：pos＝+1 は「比が上がる」に賭ける（金を買い・銀を売る・同じ金額）、−1 はその逆（銀を買い・金を売る）。
合図はその日の終値で決め、次の日の終値で入る（pos を2本ずらして日々の値動きに掛ける）。
"""
import hashlib
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "gs-ratio-data")
OUT_MD, OUT_JSON = "gs-ratio-lab.md", "gs-ratio-lab.json"
START, END = "2000-08-30", "2026-11-30"
IS_END, OOS_START = "2014-12-31", "2015-01-01"
COST_SIDE = 0.0005          # 片道 5bp（往復 10bp）＝pos が1変わるごと
FIN_YEAR = 0.03             # 持っている間 年3％
TOP_D, TOP_H = 5, 3
MIN_TRADES = 20
NW_D, NW_H = 20, 24


# ---------------------------------------------------------------- データ
def fetch():
    import yfinance as yf
    os.makedirs(DATA, exist_ok=True)
    d = yf.download(["GC=F", "SI=F"], start=START, end="2026-12-01", interval="1d", progress=False, auto_adjust=False)["Close"]
    h = yf.download(["GC=F", "SI=F"], period="730d", interval="1h", progress=False, auto_adjust=False)["Close"]
    h = h[h.index.tz_convert("Asia/Tokyo").date <= pd.Timestamp(END).date()]
    d.to_csv(os.path.join(DATA, "daily.csv"))
    h.to_csv(os.path.join(DATA, "hourly.csv"))
    print("指紋", data_sha())


def data_sha():
    m = hashlib.sha256()
    for f in ("daily.csv", "hourly.csv"):
        m.update(open(os.path.join(DATA, f), "rb").read())
    return m.hexdigest()[:12]


def load(f, tz=False):
    x = pd.read_csv(os.path.join(DATA, f), index_col=0)
    x.index = pd.to_datetime(x.index, utc=tz)
    x = x[["GC=F", "SI=F"]].dropna()
    x = x[(x > 0).all(axis=1)]
    x.columns = ["g", "s"]
    return x


# ---------------------------------------------------------------- 合図の部品（どれもその時点までの値だけ）
def zscore(s, n):
    return (s - s.rolling(n).mean()) / s.rolling(n).std()


def rsi(lr, n):
    d = lr.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def state_machine(enter, exit_rule, hold=None, allow=None):
    """enter: 各時点の入りたい向き（+1/−1/0）。exit_rule(i, d) が True なら出る。hold は持つ本数。
    返り値＝その時点の終値で決めた向き（まだずらしていない）"""
    n = len(enter)
    out = np.zeros(n)
    pos, held = 0, 0
    for i in range(n):
        if pos != 0:
            held += 1
            if (hold is not None and held >= hold) or (hold is None and exit_rule(i, pos)):
                pos, held = 0, 0
        if pos == 0:
            e = enter[i]
            if e != 0 and (allow is None or allow[i]):
                pos, held = int(e), 0
        out[i] = pos
    return out


def mr_enter(z, k):
    """平均から離れたら戻る向き：z＞k なら −1（比が下がる）・z＜−k なら +1"""
    zz = np.nan_to_num(z, nan=0.0)
    return np.where(zz > k, -1, np.where(zz < -k, 1, 0))


# ---------------------------------------------------------------- 288通り
def configs_daily(x):
    lr = np.log(x.g / x.s)
    r = x.g / x.s
    C = []
    # F1
    for N in (20, 60, 120, 250, 500):
        z = zscore(lr, N).values
        for k in (1.0, 1.5, 2.0, 2.5, 3.0):
            en = mr_enter(z, k)
            for ex in ("0", "0.5", 10, 20, 60, 120):
                C.append((f"F1 N{N} z{k} 出{ex}", "F1", en, z, ex, None))
    # F2
    for p in (80, 90, 95, 98):
        hi = lr.expanding(500).quantile(p / 100).values
        lo = lr.expanding(500).quantile(1 - p / 100).values
        med = lr.expanding(500).median().values
        v = lr.values
        en = np.where(np.isnan(hi), 0, np.where(v > hi, -1, np.where(v < lo, 1, 0)))
        dev = v - med
        for ex in ("med", 60, 120, 250):
            C.append((f"F2 p{p} 出{ex}", "F2", en, dev, "0" if ex == "med" else ex, None))
    # F3
    for N in (50, 100, 200):
        dev = (r / r.rolling(N).mean() - 1).values
        for th in (0.05, 0.10, 0.15, 0.20):
            en = mr_enter(dev, th)
            for ex in ("ma", 20, 60, 120):
                C.append((f"F3 N{N} {int(th*100)}% 出{ex}", "F3", en, dev, "0" if ex == "ma" else ex, None))
    # F4（回帰の残り）
    lg, ls = np.log(x.g), np.log(x.s)
    for W in (250, 500):
        cov = lg.rolling(W).cov(ls)
        b = cov / ls.rolling(W).var()
        a = lg.rolling(W).mean() - b * ls.rolling(W).mean()
        res = lg - a - b * ls
        sd = np.sqrt((lg.rolling(W).var() - b ** 2 * ls.rolling(W).var()).clip(lower=1e-12))
        z = (res / sd).values
        for k in (1.5, 2.0, 2.5):
            en = mr_enter(z, k)
            for ex in ("0", 20, 60):
                C.append((f"F4 W{W} z{k} 出{ex}", "F4", en, z, ex, b.values))
    # F5
    for n in (14, 30):
        R = rsi(lr, n).values
        for lo_, hi_ in ((30, 70), (20, 80)):
            Rn = np.nan_to_num(R, nan=50.0)
            en = np.where(Rn > hi_, -1, np.where(Rn < lo_, 1, 0))
            for ex in ("50", 10, 20):
                C.append((f"F5 RSI{n} {lo_}/{hi_} 出{ex}", "F5", en, Rn - 50, "0" if ex == "50" else ex, None))
    # F6（続く向き＝持ち続ける）
    for L in (5, 10, 20, 60, 120, 250):
        C.append((f"F6 過去{L}日と同じ向き", "F6", np.nan_to_num(np.sign((lr - lr.shift(L)).values)), None, "cont", None))
    for f, s in ((10, 50), (20, 100), (50, 200)):
        C.append((f"F6 平均の交差 {f}/{s}", "F6", np.nan_to_num(np.sign((lr.rolling(f).mean() - lr.rolling(s).mean()).values)), None, "cont", None))
    # F7
    vol = lr.diff().rolling(60).std()
    vmed = vol.expanding(250).median()
    for N in (60, 250):
        z = zscore(lr, N).values
        for k in (1.5, 2.0):
            en = mr_enter(z, k)
            for nm, allow in (("小", (vol < vmed).values), ("大", (vol > vmed).values)):
                C.append((f"F7 N{N} z{k} 値動き{nm} 出0", "F7", en, z, "0", allow))
    return C


def configs_hourly(x):
    lr = np.log(x.g / x.s)
    C = []
    for N in (24, 72, 240):
        z = zscore(lr, N).values
        for k in (1.5, 2.0, 2.5):
            en = mr_enter(z, k)
            for ex in ("0", 4, 24):
                C.append((f"F8 N{N}h z{k} 出{ex}", "F8", en, z, ex, None))
    return C


def positions(c):
    name, fam, en, sig, ex, extra = c
    if ex == "cont":
        return en.astype(float)
    allow = extra if fam == "F7" else None
    if isinstance(ex, int):
        return state_machine(en, None, hold=ex, allow=allow)
    lim = float(ex)

    def rule(i, d):
        v = sig[i]
        if np.isnan(v):
            return False
        return v * (-d) <= lim if lim == 0 else abs(v) < lim   # d=−1 で入った（sig が高い）→ sig が 0 以下で出る

    return state_machine(en, rule, allow=allow)


# ---------------------------------------------------------------- 損益
def pnl(pos, x, delay=2, cost_mult=1.0, legs="pair", b=None, bars_year=252):
    """pos＝終値で決めた向き。delay=2＝次の終値で入る。返り値＝各本の費用後の損益（log）と、ずらした向き"""
    rg = np.log(x.g).diff().fillna(0).values
    rs = np.log(x.s).diff().fillna(0).values
    p = pd.Series(pos).shift(delay).fillna(0).values
    if b is not None:   # F4：入った時の係数 b で銀の量をそろえる（金1・銀b）
        bb = pd.Series(np.where(pos != 0, b, np.nan)).ffill().shift(delay).fillna(1.0).values
        leg_ret = rg - bb * rs
    else:
        leg_ret = rg - rs
    if legs == "silver":
        leg_ret = -rs
    elif legs == "gold":
        leg_ret = rg
    gross = p * leg_ret
    cost = np.abs(np.diff(np.r_[0, p])) * COST_SIDE * cost_mult + np.abs(p) * FIN_YEAR / bars_year * cost_mult
    return gross - cost, p


def nw_t(v, lag):
    v = np.asarray(v, float)
    n = len(v)
    if n < 10 or v.std() == 0:
        return 0.0
    e = v - v.mean()
    s = e @ e / n
    for k in range(1, lag + 1):
        s += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return v.mean() / math.sqrt(s / n) if s > 0 else 0.0


def sharpe(v, bars_year):
    v = np.asarray(v, float)
    return float(v.mean() / v.std() * math.sqrt(bars_year)) if len(v) > 1 and v.std() > 0 else 0.0


def trades(p):
    p = np.asarray(p)
    return int(((p != 0) & (np.r_[0, p[:-1]] != p)).sum())


def p_one(t):
    return 0.5 * math.erfc(t / math.sqrt(2))


def evaluate(C, x, split, lag, bars_year, top):
    idx = x.index
    is_m = idx <= split[0]
    oos_m = idx >= split[1]
    rows = []
    for c in C:
        pos = positions(c)
        b = c[5] if c[1] == "F4" else None
        v, p = pnl(pos, x, b=b, bars_year=bars_year)
        vi, vo = v[is_m], v[oos_m]
        o = vo
        h = len(o) // 2
        rows.append(dict(name=c[0], fam=c[1], pos=pos, b=b,
                         is_sh=sharpe(vi, bars_year), is_n=trades(p[is_m]),
                         oos_sh=sharpe(vo, bars_year), oos_n=trades(p[oos_m]), oos_t=nw_t(vo, lag),
                         oos_h1=sharpe(o[:h], bars_year), oos_h2=sharpe(o[h:], bars_year),
                         all_sh=sharpe(v, bars_year), all_t=nw_t(v, lag), all_n=trades(p),
                         oos_ret=float(vo.sum()), is_ret=float(vi.sum())))
    elig = [r for r in rows if r["is_n"] >= MIN_TRADES]
    sel = sorted(elig, key=lambda r: -r["is_sh"])[:top]
    alpha = 0.05 / top
    for r in sel:
        ok = p_one(r["oos_t"]) < alpha and r["oos_h1"] > 0 and r["oos_h2"] > 0 and r["oos_n"] >= MIN_TRADES
        r["verdict"] = "✅" if ok else ("△" if r["oos_sh"] > 0 else "✕")
        r["oos_p"] = p_one(r["oos_t"])
    return rows, sel


def readings(r, x, split, bars_year):
    oos_m = x.index >= split[1]
    out = {}
    for nm, kw in (("費用0", dict(cost_mult=0.0)), ("費用2倍", dict(cost_mult=2.0)), ("遅らせない", dict(delay=1)),
                   ("銀だけ", dict(legs="silver")), ("金だけ", dict(legs="gold"))):
        v, _ = pnl(r["pos"], x, b=r["b"], bars_year=bars_year, **kw)
        out[nm] = round(sharpe(v[oos_m], bars_year), 2)
    v, _ = pnl(r["pos"], x, b=r["b"], bars_year=bars_year)
    yr = pd.Series(v, index=x.index).groupby(x.index.year).sum() * 100
    out["年ごと(％)"] = {int(k): round(float(val), 1) for k, val in yr.items()}
    return out


def run():
    sha = data_sha()
    xd = load("daily.csv")
    xd = xd[(xd.index >= START) & (xd.index <= END)]
    xh = load("hourly.csv", tz=True)
    Cd, Ch = configs_daily(xd), configs_hourly(xh)
    assert len(Cd) == 261 and len(Ch) == 27, (len(Cd), len(Ch))
    rd, sd = evaluate(Cd, xd, (pd.Timestamp(IS_END), pd.Timestamp(OOS_START)), NW_D, 252, TOP_D)
    n_h = len(xh)
    cut = xh.index[int(n_h * 0.6)]
    bars_year_h = n_h / ((xh.index[-1] - xh.index[0]).days / 365.25)
    rh, sh = evaluate(Ch, xh, (cut - pd.Timedelta(seconds=1), cut), NW_H, bars_year_h, TOP_H)
    for r in sd:
        r["read"] = readings(r, xd, (pd.Timestamp(IS_END), pd.Timestamp(OOS_START)), 252)
    for r in sh:
        r["read"] = readings(r, xh, (None, cut), bars_year_h)
    allr = rd + rh
    best = max(allr, key=lambda r: r["all_t"])
    pos_share_d = np.mean([r["oos_sh"] > 0 for r in rd])
    pos_share_h = np.mean([r["oos_sh"] > 0 for r in rh])
    fam_share = {f: round(float(np.mean([r["oos_sh"] > 0 for r in rd if r["fam"] == f])), 2) for f in sorted({r["fam"] for r in rd})}
    any_ok = any(r["verdict"] == "✅" for r in sd + sh)
    res = dict(prereg="GS1", data_sha=sha, code_sha=hashlib.sha256(open(__file__, "rb").read().replace(b"\r\n", b"\n")).hexdigest()[:12],
               daily=dict(start=str(xd.index[0].date()), end=str(xd.index[-1].date()), n=len(xd)),
               hourly=dict(start=str(xh.index[0]), end=str(xh.index[-1]), n=n_h, cut=str(cut)),
               selected_daily=[{k: v for k, v in r.items() if k not in ("pos", "b")} for r in sd],
               selected_hourly=[{k: v for k, v in r.items() if k not in ("pos", "b")} for r in sh],
               oos_positive_share_daily=round(float(pos_share_d), 3), oos_positive_share_hourly=round(float(pos_share_h), 3),
               oos_positive_share_by_family=fam_share,
               best_full=dict(name=best["name"], t=round(best["all_t"], 2), p_bonf=min(1.0, p_one(best["all_t"]) * 288)),
               verdict="✅ あり" if any_ok else "✅ なし＝金銀比の売買はここで区切る")
    json.dump(res, open(os.path.join(HERE, OUT_JSON), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
    write_md(res, rd, rh)
    print(json.dumps({k: res[k] for k in ("data_sha", "code_sha", "verdict", "oos_positive_share_daily", "oos_positive_share_hourly", "best_full")}, ensure_ascii=False, default=float))


def write_md(res, rd, rh):
    L = [f"# GS1 金銀比の288通り（事前登録＝PILLAR_PREREG.md「GS1」）", "",
         f"- データの指紋 `{res['data_sha']}`・道具の指紋 `{res['code_sha']}`",
         f"- 日足 {res['daily']['start']}〜{res['daily']['end']}（{res['daily']['n']}日）・選ぶ期間〜{IS_END}／確かめる期間 {OOS_START}〜",
         f"- 1時間足 {res['hourly']['start'][:16]}〜{res['hourly']['end'][:16]}（{res['hourly']['n']}本）・区切り {res['hourly']['cut'][:16]}",
         f"- **判定：{res['verdict']}**", "", "## 確かめる期間に進んだもの", "",
         "| 足 | やり方 | 選ぶ期間のシャープ（回数） | 確かめる期間のシャープ（回数） | t | p | 前半／後半 | 判定 | 費用0／2倍 | 遅らせない | 銀だけ／金だけ |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for lab, sel in (("日足", res["selected_daily"]), ("1時間足", res["selected_hourly"])):
        for r in sel:
            rd_ = r["read"]
            L.append(f"| {lab} | {r['name']} | {r['is_sh']:+.2f}（{r['is_n']}） | {r['oos_sh']:+.2f}（{r['oos_n']}） | {r['oos_t']:+.2f} | {r['oos_p']:.3f} | "
                     f"{r['oos_h1']:+.2f}／{r['oos_h2']:+.2f} | {r['verdict']} | {rd_['費用0']:+.2f}／{rd_['費用2倍']:+.2f} | {rd_['遅らせない']:+.2f} | {rd_['銀だけ']:+.2f}／{rd_['金だけ']:+.2f} |")
    L += ["", f"- 確かめる期間でシャープがプラスだった割合：日足 {res['oos_positive_share_daily']:.0%}（261通り）・1時間足 {res['oos_positive_share_hourly']:.0%}（27通り）",
          f"- 組ごとの割合（日足）：{res['oos_positive_share_by_family']}",
          f"- 全期間で t がいちばん大きいもの：{res['best_full']['name']}（t {res['best_full']['t']}・288通りの補正つき p {res['best_full']['p_bonf']:.3f}）", "",
          "## 288通りの全部（読むだけ）", "", "| やり方 | 選ぶ期間のシャープ | 回数 | 確かめる期間のシャープ | 回数 | 全期間のシャープ | 全期間の t |", "|---|---|---|---|---|---|---|"]
    for r in rd + rh:
        L.append(f"| {r['name']} | {r['is_sh']:+.2f} | {r['is_n']} | {r['oos_sh']:+.2f} | {r['oos_n']} | {r['all_sh']:+.2f} | {r['all_t']:+.2f} |")
    L += ["", "研究の記録で、投資助言ではない。"]
    open(os.path.join(HERE, OUT_MD), "w", encoding="utf-8").write("\n".join(L) + "\n")


# ---------------------------------------------------------------- ありえない数字の点検（result_audit.gate）
def trade_rows(r, x, study, split):
    """確かめる期間に進んだやり方の取引の一覧（共通の形）。入る＝入った終値の時刻・出る＝出た終値の時刻"""
    rg = np.log(x.g).diff().fillna(0).values
    rs = np.log(x.s).diff().fillna(0).values
    v, p = pnl(r["pos"], x, b=r["b"], bars_year=r["_by"])
    gross_bar = v + (np.abs(np.diff(np.r_[0, p])) * COST_SIDE + np.abs(p) * FIN_YEAR / r["_by"])
    cost_bar = gross_bar - v
    idx = x.index
    iso = lambda t: (t.tz_convert("UTC") if t.tzinfo else t.tz_localize("America/New_York").tz_convert("UTC") + pd.Timedelta(hours=17)).strftime("%Y-%m-%dT%H:%M:%S+00:00")  # noqa: E731
    out, i, n = [], 0, len(p)
    while i < n:
        if p[i] == 0:
            i += 1
            continue
        j = i
        while j + 1 < n and p[j + 1] == p[i]:
            j += 1
        k = min(j + 1, n - 1)          # 出た費用はその次の本に付く
        g = float(gross_bar[i:j + 1].sum()) * 100
        c = float(cost_bar[i:k + 1].sum()) * 100
        if k == j + 1 and p[k] != 0:   # そのまま向きを変えた（F6）＝次の本の費用の半分だけこの取引
            c -= float(np.abs(p[k] - p[j]) * COST_SIDE / 2) * 100
        ent, ext = idx[i - 1] if i > 0 else idx[i], idx[j]
        out.append({"study": study, "market": "commodity", "symbol": "GC=F/SI=F", "side": int(p[i]),
                    "signal_time": iso(idx[max(i - 2, 0)]), "entry_time": iso(ent), "exit_time": iso(ext),
                    "entry_price": round(float(x.g.iloc[max(i - 1, 0)] / x.s.iloc[max(i - 1, 0)]), 4),
                    "exit_price": round(float(x.g.iloc[j] / x.s.iloc[j]), 4), "unit": "pct",
                    "gross": round(g, 6), "cost": round(c, 6), "net": round(g - c, 6), "exit_reason": "RULE",
                    "period": "選ぶ期間" if ext < split else "確かめる期間"})
        i = j + 1
    return out


def audit(waive=()):
    import result_audit as RA
    waivers = dict(w.split("=", 1) for w in waive)
    xd = load("daily.csv")
    xd = xd[(xd.index >= START) & (xd.index <= END)]
    xh = load("hourly.csv", tz=True)
    Cd, Ch = configs_daily(xd), configs_hourly(xh)
    _, sd = evaluate(Cd, xd, (pd.Timestamp(IS_END), pd.Timestamp(OOS_START)), NW_D, 252, TOP_D)
    n_h = len(xh)
    cut = xh.index[int(n_h * 0.6)]
    byh = n_h / ((xh.index[-1] - xh.index[0]).days / 365.25)
    _, sh = evaluate(Ch, xh, (cut - pd.Timedelta(seconds=1), cut), NW_H, byh, TOP_H)
    fps = []
    for lab, sel, x, by, sp in (("D", sd, xd, 252, pd.Timestamp(OOS_START)), ("H", sh, xh, byh, cut)):
        for i, r in enumerate(sel, 1):
            r["_by"] = by
            rows = trade_rows(r, x, f"GS1-{lab}{i}", sp)
            ctx = RA.Context(kind="trade", one_at_a_time=True, missing_ratio=0.0)
            a = RA.gate(rows, ctx, f"GS1-{lab}{i}", root=HERE, waivers=waivers)
            fps.append(a["fingerprint"][:12])
            print(lab, i, r["name"], "取引", len(rows), "指紋", a["fingerprint"][:12], "印", [f["check"] for f in a["findings"]])
    print("点検の指紋", "・".join(fps))


if __name__ == "__main__":
    if sys.argv[1] == "audit":
        audit([a.split("--waive=", 1)[1] for a in sys.argv[2:] if a.startswith("--waive=")])
    else:
        {"fetch": fetch, "run": run}[sys.argv[1]]()
