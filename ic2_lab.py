# -*- coding: utf-8 -*-
"""IC2 一目均衡表 × ほかの指標を細かく分けた総当たり（ドル円・5分足・19,008通り）から古い期間で勝率の上位5つを選び、
新しい期間で1回だけ確かめる（PILLAR_PREREG.md「IC2」）。

2026-12-17 オーナー「他のテクニカル指標と組み合わせて勝率の良いものを選んでください。なるべく細分化して成績の良いものだけ探してください」
→ 設計の案 →「Run IC2 as proposed」（テクニカルの区切りの例外）。

- 値段＝IC1 と同じ置き場（Dukascopy の1分足から作った5分足・ic-bars・2010-01-01〜2026-11-27）・線は売値・費用 max（差・1.1pips）
- 入口4（一目）×RSI 3×ADX 3×1時間足の雲 2×MACD 2×時間帯4×向き3×出口11＝19,008通り
- 合図ごとに1回（形の中で取引が重なってよい）。合図の足の次の足の始値で入る。入らない足は IC1 と同じ（NY 17時台・金曜 NY 16時以降・空き）
- 選ぶ＝2010〜2019年に入った取引で回数200以上・費用後の平均＞0 の形を勝率の高い順に5つ
- 確かめ＝2020-01-01〜に入った取引で 回数100以上・平均＞0・片側 p＜0.01（入った日ごとにまとめた t）・勝率が選ぶ期間より5ポイント超下がらない → ✅
⚠️ check（回数だけ）→ run（1回だけ）。出力（ic2-lab.json・.md）は GitHub 側で作る（SYNC禁忌）。研究の記録で、投資助言ではありません。

  python ic2_lab.py check --bars ic-bars
  python ic2_lab.py run   --bars ic-bars [--waive A7=理由]
"""
import argparse
import datetime as dt
import hashlib
import itertools
import json
import math
import os

import numpy as np
import pandas as pd

import ichimoku_lab as I

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "IC2"
CODE_FILES = ("ic2_lab.py", "ichimoku_lab.py", "gold_bars.py")
OUT_JSON, OUT_MD = "ic2-lab.json", "ic2-lab.md"
PIP, FLOOR = I.PIP, I.FLOOR_PIPS
CONF_FROM = dt.date(2020, 1, 1)
TOP = 5
ALPHA = 0.05 / TOP                   # 5つ選ぶので 0.05÷5＝0.01（片側）
Z_ALPHA = 2.3263                     # 片側 0.01 の境（幅の表示に使う）
MIN_SEL, MIN_CONF = 200, 100
WIN_DROP = 0.05
MAX_HOLD = 288                       # 利確・損切りの出口は 288本（24時間）で手じまう
ATR_N, RSI_N, ADX_N = 14, 14, 14

ENTRIES = {"三役": "tri", "転換線と基準線": "s_tk", "雲抜け": "s_cloud", "遅行スパン": "s_lag"}
RSI_SET = ("なし", "50の側", "行き過ぎ除く")          # 買い RSI>50／売り <50 ・ 買い RSI<70／売り >30
ADX_SET = ("なし", "20超", "25超")
H1_SET = ("なし", "1時間足の雲と同じ側")
MACD_SET = ("なし", "同じ向き")
SESS_SET = ("全部", "東京", "ロンドン", "NY")          # 入る足の日本時間：東京 8〜15時台・ロンドン 16〜21時台・NY 22〜翌7時台
SIDE_SET = ("両方", "買いだけ", "売りだけ")
EXITS = [f"利確{tp}×ATR・損切り{sl}×ATR" for tp in (0.5, 1.0, 2.0) for sl in (1.0, 1.5, 2.0)] + ["基準線", "転換線と基準線"]
EXIT_TP = np.array([tp for tp in (0.5, 1.0, 2.0) for _ in (1.0, 1.5, 2.0)] + [0.0, 0.0])
EXIT_SL = np.array([sl for _ in (0.5, 1.0, 2.0) for sl in (1.0, 1.5, 2.0)] + [0.0, 0.0])
EXIT_KIND = np.array([0] * 9 + [1, 2])           # 0＝利確・損切り 1＝基準線 2＝転換線と基準線
N_COMBOS = len(ENTRIES) * len(RSI_SET) * len(ADX_SET) * len(H1_SET) * len(MACD_SET) * len(SESS_SET) * len(SIDE_SET) * len(EXITS)


# ════════════════════ 指標（どれも足の終値までの値だけ） ════════════════════

def rma(x, n):
    out = np.full(len(x), np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.nanmean(x[:n])
    a = 1.0 / n
    for i in range(n, len(x)):
        out[i] = out[i - 1] + a * (x[i] - out[i - 1])
    return out


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def indicators(B):
    h, l, c = B[:, I.BH], B[:, I.BL], B[:, I.BC]
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    atr = rma(tr, ATR_N)
    d = np.diff(c, prepend=c[0])
    up, dn = rma(np.maximum(d, 0), RSI_N), rma(np.maximum(-d, 0), RSI_N)
    with np.errstate(divide="ignore", invalid="ignore"):
        rsi = np.where(dn == 0, 100.0, 100 - 100 / (1 + up / dn))
    ph, pl = np.r_[h[0], h[:-1]], np.r_[l[0], l[:-1]]
    um, dm = h - ph, pl - l
    pdm = np.where((um > dm) & (um > 0), um, 0.0)
    mdm = np.where((dm > um) & (dm > 0), dm, 0.0)
    atr_a = rma(tr, ADX_N)
    with np.errstate(divide="ignore", invalid="ignore"):
        pdi, mdi = 100 * rma(pdm, ADX_N) / atr_a, 100 * rma(mdm, ADX_N) / atr_a
        dx = 100 * abs(pdi - mdi) / (pdi + mdi)
    dx = np.where(np.isfinite(dx), dx, 0.0)
    adx = np.full(len(c), np.nan)
    st = ADX_N - 1
    if len(c) > 2 * ADX_N:
        adx[st:] = rma(dx[st:], ADX_N)
    macd = ema(c, 12) - ema(c, 26)
    sig = ema(macd, 9)
    return {"atr": atr, "rsi": rsi, "adx": adx, "macd_up": macd > sig}


def h1_side(t, B):
    """各5分足の終値の時点で、閉じ終わった1時間足の一目の雲に対して 5分足の終値が上（+1）・下（−1）・中（0）"""
    key = t // 3600
    first = np.r_[0, np.flatnonzero(np.diff(key)) + 1]
    last = np.r_[first[1:] - 1, len(key) - 1]
    H = np.empty((len(first), 8))
    H[:, I.BO] = B[first, I.BO]
    H[:, I.BH] = np.maximum.reduceat(B[:, I.BH], first)
    H[:, I.BL] = np.minimum.reduceat(B[:, I.BL], first)
    H[:, I.BC] = B[last, I.BC]
    L = I.lines(H)
    hk = key[first]
    done = (t + I.SLOT) // 3600 - 1                     # この足の終値の時点で閉じ終わっている時（1時間足の始まりの時）
    j = np.searchsorted(hk, done, side="right") - 1
    top = np.where(j >= 0, L["top"][np.maximum(j, 0)], np.nan)
    bot = np.where(j >= 0, L["bot"][np.maximum(j, 0)], np.nan)
    c = B[:, I.BC]
    with np.errstate(invalid="ignore"):
        return np.where(c > top, 1, np.where(c < bot, -1, 0))


def session_id(t_in):
    h = ((t_in + 9 * 3600) // 3600) % 24
    return np.where((h >= 8) & (h <= 15), 1, np.where((h >= 16) & (h <= 21), 2, 3))


# ════════════════════ 合図ごとの取引（出口11通り） ════════════════════

def _sim_py(bo, bh, bl, bc, ao, ah, al, ac, tk, kj, wl, ev_i, ev_s, ev_atr, kind, tp, sl, max_hold):
    """合図ごと・出口ごとに1つの取引。買い＝買値で入り売値で出る／売り＝売値で入り買値で出る（買値は売値＋差・差は1.1pips以上）。
    利確・損切りは足の中の値で（同じ足で両方に届いたら損切りを先）。一目の出口は足の終値で決まり次の足の始値で出る。
    週の最後の足の終値でかならず出る。→ (費用後 pips, 費用前 pips, 出た足, 終値で出たか, 出た値, 入った値)"""
    n, ne, nx = len(bo), len(ev_i), len(kind)
    net = np.zeros((ne, nx))
    gross = np.zeros((ne, nx))
    k_out = np.zeros((ne, nx), np.int64)
    at_close = np.zeros((ne, nx), np.bool_)
    px_out = np.zeros((ne, nx))
    px_in = np.zeros(ne)
    for e in range(ne):
        i, s, a = ev_i[e], ev_s[e], ev_atr[e]
        j = i + 1
        fin = ao[j] if s > 0 else bo[j]
        mid_in = (ao[j] + bo[j]) / 2
        px_in[e] = fin
        for x in range(nx):
            k = j
            fx, mx, ko, cl = 0.0, 0.0, j, False
            while True:
                done = False
                if kind[x] == 0:
                    if s > 0:
                        T, S = fin + tp[x] * a, fin - sl[x] * a
                        if bl[k] <= S:
                            fx = min(S, bo[k]) if k > j else S
                            done = True
                        elif bh[k] >= T:
                            fx = max(T, bo[k]) if k > j else T
                            done = True
                        if done:
                            mx = fx + (ac[k] - bc[k]) / 2
                    else:
                        T, S = fin - tp[x] * a, fin + sl[x] * a
                        if ah[k] >= S:
                            fx = max(S, ao[k]) if k > j else S
                            done = True
                        elif al[k] <= T:
                            fx = min(T, ao[k]) if k > j else T
                            done = True
                        if done:
                            mx = fx - (ac[k] - bc[k]) / 2
                    if done:
                        ko, cl = k, True
                        break
                    if k - j + 1 >= max_hold:
                        done = True
                elif kind[x] == 1:
                    if (bc[k] < kj[k]) if s > 0 else (bc[k] > kj[k]):
                        if k + 1 < n and not wl[k]:
                            fx = bo[k + 1] if s > 0 else ao[k + 1]
                            mx = (bo[k + 1] + ao[k + 1]) / 2
                            ko, cl = k + 1, False
                            break
                else:
                    if (tk[k] < kj[k]) if s > 0 else (tk[k] > kj[k]):
                        if k + 1 < n and not wl[k]:
                            fx = bo[k + 1] if s > 0 else ao[k + 1]
                            mx = (bo[k + 1] + ao[k + 1]) / 2
                            ko, cl = k + 1, False
                            break
                if done or wl[k] or k + 1 >= n:
                    fx = bc[k] if s > 0 else ac[k]
                    mx = (bc[k] + ac[k]) / 2
                    ko, cl = k, True
                    break
                k += 1
            net[e, x] = s * (fx - fin) / 0.01
            gross[e, x] = s * (mx - mid_in) / 0.01
            k_out[e, x] = ko
            at_close[e, x] = cl
            px_out[e, x] = fx
    return net, gross, k_out, at_close, px_out, px_in


try:
    import numba
    _sim = numba.njit(cache=False)(_sim_py)
except ImportError:                                   # テストの小さい値動きは numba なしでも回る
    _sim = _sim_py


def build(t, B, log=print):
    """→ 合図の一覧（入口ごと）と、出口11通りの損益（pips・費用後）"""
    L = I.lines(B)
    wl, can, _ = I.flags(t)
    ind = indicators(B)
    h1 = h1_side(t, B)
    fl = FLOOR * PIP
    bo, bh, bl, bc = (np.ascontiguousarray(B[:, k]) for k in (I.BO, I.BH, I.BL, I.BC))
    ao = bo + np.maximum(B[:, I.AO] - bo, fl)       # 差が 1.1pips より狭い足は 1.1pips にする
    ah = np.maximum(B[:, I.AH], bh + fl)
    al = np.maximum(B[:, I.AL], bl + fl)
    ac = bc + np.maximum(B[:, I.AC] - bc, fl)
    tk, kj = np.nan_to_num(L["tk"]), np.nan_to_num(L["kj"])
    out = {}
    for name, key in ENTRIES.items():
        st, ok = L[key], L["ok"]
        up, dn = I._on(st, 1, ok), I._on(st, -1, ok)
        good = can & np.isfinite(ind["atr"]) & (ind["atr"] > 0) & np.isfinite(ind["adx"]) & np.isfinite(ind["rsi"])
        idx = np.flatnonzero((up | dn) & good)
        side = np.where(up[idx], 1, -1)
        net, gross, k_out, cl, pxo, pxi = _sim(bo, bh, bl, bc, ao, ah, al, ac, tk, kj, wl, idx.astype(np.int64),
                                               side.astype(np.int64), ind["atr"][idx], EXIT_KIND, EXIT_TP, EXIT_SL, MAX_HOLD)
        t_out = np.where(cl, t[k_out] + I.SLOT, t[k_out])
        t_in = t[idx + 1]
        rsi, adx = ind["rsi"][idx], ind["adx"][idx]
        out[name] = {
            "i": idx, "side": side, "t_in": t_in, "t_out": t_out, "px_in": pxi, "px_out": pxo,
            "net": net, "cost": gross - net, "day": t_in // 86400,
            "conf": t_in >= int(dt.datetime(CONF_FROM.year, 1, 1, tzinfo=dt.timezone.utc).timestamp()),
            "rsi": [np.ones(len(idx), bool), np.where(side > 0, rsi > 50, rsi < 50), np.where(side > 0, rsi < 70, rsi > 30)],
            "adx": [np.ones(len(idx), bool), adx > 20, adx > 25],
            "h1": [np.ones(len(idx), bool), h1[idx] == side],
            "macd": [np.ones(len(idx), bool), ind["macd_up"][idx] == (side > 0)],
            "sess": session_id(t_in),
        }
        log(f"  {name}: 合図 {len(idx):,}")
    return out


# ════════════════════ 形ごとの集計 ════════════════════

def combos():
    return itertools.product(ENTRIES, range(3), range(3), range(2), range(2), range(4), range(3))


def cell_name(e, r, a, h, m, s, d, x):
    return f"{e}｜RSI {RSI_SET[r]}｜ADX {ADX_SET[a]}｜1時間足 {H1_SET[h]}｜MACD {MACD_SET[m]}｜{SESS_SET[s]}｜{SIDE_SET[d]}｜{EXITS[x]}"


def mask_of(ev, r, a, h, m, s, d):
    k = ev["rsi"][r] & ev["adx"][a] & ev["h1"][h] & ev["macd"][m]
    if s:
        k = k & (ev["sess"] == s)
    if d == 1:
        k = k & (ev["side"] > 0)
    elif d == 2:
        k = k & (ev["side"] < 0)
    return k


def table(E, with_pnl=True):
    """全部の形の (選ぶ期間の n・平均・勝率, 確かめる期間の n・平均・勝率)"""
    rows = []
    for e, r, a, h, m, s, d in combos():
        ev = E[e]
        k = mask_of(ev, r, a, h, m, s, d)
        ks, kc = k & ~ev["conf"], k & ev["conf"]
        ns, nc = int(ks.sum()), int(kc.sum())
        if with_pnl:
            Ns, Nc = ev["net"][ks], ev["net"][kc]
            ms = Ns.mean(0) if ns else np.full(len(EXITS), np.nan)
            mc = Nc.mean(0) if nc else np.full(len(EXITS), np.nan)
            ws = (Ns > 0).mean(0) if ns else np.full(len(EXITS), np.nan)
            wc = (Nc > 0).mean(0) if nc else np.full(len(EXITS), np.nan)
        for x in range(len(EXITS)):
            row = {"key": (e, r, a, h, m, s, d, x), "ns": ns, "nc": nc}
            if with_pnl:
                row.update(ms=float(ms[x]), mc=float(mc[x]), ws=float(ws[x]), wc=float(wc[x]))
            rows.append(row)
    return rows


def cluster_t(v, day):
    """入った日ごとにまとめた t（同じ日の取引は一緒に動く・重なる取引も同じ日でまとめる）"""
    v = np.asarray(v, float)
    n = len(v)
    if n < 2:
        return None, None, None
    m = v.mean()
    _, inv = np.unique(day, return_inverse=True)
    g = np.bincount(inv, weights=v - m)
    G = len(g)
    if G < 2:
        return None, None, None
    se = math.sqrt((g ** 2).sum() * G / (G - 1)) / n
    t = m / se if se > 0 else 0.0
    p = 0.5 * math.erfc(t / math.sqrt(2))
    return round(t, 3), p, se


def pick(rows, top=TOP):
    ok = [r for r in rows if r["ns"] >= MIN_SEL and r["ms"] > 0]
    ok.sort(key=lambda r: (-r["ws"], -r["ms"], cell_name(*r["key"])))
    return ok[:top]


def judge(r, v, day):
    t, p, se = cluster_t(v, day)
    z = Z_ALPHA
    lohi = (None, None) if se is None else (round(float(np.mean(v)) - z * se, 4), round(float(np.mean(v)) + z * se, 4))
    if r["nc"] < MIN_CONF:
        return "stop", f"確かめる期間の回数が足りない（{r['nc']}＜{MIN_CONF}）", t, p, lohi
    if r["mc"] <= 0:
        return "stop", "確かめる期間で費用後マイナス", t, p, lohi
    if p is None or p >= ALPHA:
        return "stop", f"確かめる期間はプラスだが偶然の範囲（片側 p {p:.3f}≧{ALPHA}）", t, p, lohi
    if r["wc"] < r["ws"] - WIN_DROP:
        return "stop", f"勝率が {r['ws']:.1%} → {r['wc']:.1%} に下がった", t, p, lohi
    return "plus", "確かめる期間でも費用後プラス・偶然を超える・勝率も保った（実際のティックで数え直してからオーナーに諮る）", t, p, lohi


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


def counts_of(E, rows):
    ns = np.array([r["ns"] for r in rows])
    nc = np.array([r["nc"] for r in rows])
    return {"combos": len(rows), "signals": {e: int(len(v["i"])) for e, v in E.items()},
            "signals_conf": {e: int(v["conf"].sum()) for e, v in E.items()},
            "combos_enough_sel": int((ns >= MIN_SEL).sum()), "combos_enough_both": int(((ns >= MIN_SEL) & (nc >= MIN_CONF)).sum()),
            "sel_n_min_med_max": [int(ns.min()), int(np.median(ns)), int(ns.max())]}


def ctx_sha(E):
    s = "|".join(f"{e}:{len(v['i'])}:{int(v['conf'].sum())}:{int(v['side'].sum())}" for e, v in sorted(E.items()))
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def load_out(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


iso = I.iso


def audit_rows(E, picked):
    out = []
    for rank, r in enumerate(picked, 1):
        e, rr, a, h, m, s, d, x = r["key"]
        ev = E[e]
        k = np.flatnonzero(mask_of(ev, rr, a, h, m, s, d) & ev["conf"])
        for q in k:
            net, cost = round(float(ev["net"][q, x]), 4), round(float(ev["cost"][q, x]), 4)
            out.append({"study": CID, "market": "fx", "symbol": f"USDJPY#{rank}", "side": int(ev["side"][q]),
                        "signal_time": iso(int(ev["t_in"][q])), "entry_time": iso(int(ev["t_in"][q])),
                        "exit_time": iso(int(ev["t_out"][q, x])), "entry_price": round(float(ev["px_in"][q]), 5),
                        "exit_price": round(float(ev["px_out"][q, x]), 5), "unit": "pips",
                        "gross": round(net + cost, 4), "cost": cost, "net": net, "period": str(iso(int(ev["t_in"][q]))[:4])})
    return out


def r_out(r):
    return {"name": cell_name(*r["key"]), "sel": {"n": r["ns"], "mean": round(r["ms"], 4), "win": round(r["ws"], 4)},
            "conf": {"n": r["nc"], "mean": None if math.isnan(r["mc"]) else round(r["mc"], 4),
                     "win": None if math.isnan(r["wc"]) else round(r["wc"], 4)}}


def evaluate(mode, t, B, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done":
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(I.JST)
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    cov = I.coverage(t)
    E = build(t, B, log)
    d = {"kind": "backtest", "study": CID, "unit": "pips", "code_sha256": code_sha(), "prereg_sha256": pre_sha,
         "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "coverage": cov, "ctx_sha": ctx_sha(E),
         "periods": {"sel": f"{I.FIRST}〜2019-12-31", "conf": f"{CONF_FROM}〜{I.LAST}"}}
    if mode == "check":
        rows = table(E, with_pnl=False)
        d["counts"] = counts_of(E, rows)
        stops = []
        if cov["missing_ratio"] > I.MISSING_MAX:
            stops.append(f"足りない平日 {cov['missing_ratio']:.2%}")
        if d["counts"]["combos_enough_both"] < TOP:
            stops.append(f"回数の足りる形が {d['counts']['combos_enough_both']}＜{TOP}")
        d.update(stage="check_stopped" if stops else "checked", stops=stops)
        save(d, out_json, out_md)
        return d
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if prev.get("ctx_sha") != d["ctx_sha"]:
        raise SystemExit("🚨 合図の数が check のときと違う＝check からやり直す")
    rows = table(E)
    d["counts"] = counts_of(E, rows)
    picked = pick(rows)
    import result_audit as RA
    try:
        aud = RA.gate(audit_rows(E, picked), RA.Context(kind="trade", one_at_a_time=False, missing_ratio=cov["missing_ratio"],
                                                        min_cost=FLOOR - 0.001), CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        d.update(stage="audit_stopped", note=str(ex))
        save(d, out_json, out_md)
        return d
    res = []
    for rank, r in enumerate(picked, 1):
        e, rr, a, h, m, s, dd, x = r["key"]
        ev = E[e]
        k = mask_of(ev, rr, a, h, m, s, dd) & ev["conf"]
        status, reason, tt, p, (lo, hi) = judge(r, ev["net"][k, x], ev["day"][k])
        res.append(dict(r_out(r), rank=rank, status=status, reason=reason, t=tt, p=None if p is None else round(p, 5), lo=lo, hi=hi))
    both = [r for r in rows if r["ns"] >= MIN_SEL and r["nc"] >= MIN_CONF]
    pos_sel = [r for r in both if r["ms"] > 0]
    allr = []
    for r in both:
        n = r["ns"] + r["nc"]
        allr.append((((r["ws"] * r["ns"]) + (r["wc"] * r["nc"])) / n, ((r["ms"] * r["ns"]) + (r["mc"] * r["nc"])) / n, r))
    top_win = sorted(allr, key=lambda z: (-z[0], -z[1]))[:20]
    top_win_pos = sorted([z for z in allr if z[1] > 0], key=lambda z: (-z[0], -z[1]))[:20]
    d.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
             picked=res,
             reads={"combos_with_both": len(both), "sel_positive": len(pos_sel),
                    "sel_and_conf_positive": sum(1 for r in pos_sel if r["mc"] > 0),
                    "top_win_all": [dict(r_out(z[2]), win_all=round(z[0], 4), mean_all=round(z[1], 4)) for z in top_win],
                    "top_win_all_positive": [dict(r_out(z[2]), win_all=round(z[0], 4), mean_all=round(z[1], 4)) for z in top_win_pos]},
             verdicts={f"IC2-{r['rank']}": {"status": r["status"], "decided_on": now.date().isoformat(), "n": r["conf"]["n"],
                                            "mean": r["conf"]["mean"], "lo": r["lo"], "hi": r["hi"], "t": r["t"], "p": r["p"],
                                            "reason": f"{r['reason']}（選ぶ期間 勝率 {r['sel']['win']:.1%}・平均 {r['sel']['mean']:+.2f}pips → 確かめる期間 勝率 "
                                                      f"{(r['conf']['win'] or 0):.1%}・平均 {(r['conf']['mean'] or 0):+.2f}pips）"} for r in res},
             titles={f"IC2-{r['rank']}": r["name"] for r in res})
    save(d, out_json, out_md)
    return d


def save(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _fmt(s):
    if s.get("mean") is None:
        return f"{s['n']}回"
    return f"{s['n']:,}回・勝率 {s['win']:.1%}・平均 {s['mean']:+.2f}pips"


def render_md(d):
    c = d["counts"]
    L = [f"# {CID} 一目均衡表×ほかの指標の総当たり（ドル円・5分足・{N_COMBOS:,}通り）（{d['generated_jst']}）", "",
         "事前登録＝`PILLAR_PREREG.md`「IC2」。研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"- 道具の指紋 `{d['code_sha256'][:12]}`・合図の指紋 `{d['ctx_sha']}`・選ぶ期間 {d['periods']['sel']}・確かめる期間 {d['periods']['conf']}",
         f"- 足りない平日 {d['coverage']['missing_ratio']:.2%}・合図 " + "・".join(f"{k} {v:,}" for k, v in c["signals"].items()),
         f"- 形 {c['combos']:,}・選ぶ期間で回数{MIN_SEL}以上 {c['combos_enough_sel']:,}・両方の期間で足りる {c['combos_enough_both']:,}", ""]
    if d.get("stage") == "done":
        L += [f"## 判定（選んだ5つ・1回だけ・点検の指紋 `{d['audit_fingerprint']}`）", ""]
        for r in d["picked"]:
            L += [f"### {'✅' if r['status'] == 'plus' else '✕'} {r['rank']}. {r['name']}", "",
                  f"- **{r['reason']}**",
                  f"- 選ぶ期間：{_fmt(r['sel'])} → 確かめる期間：{_fmt(r['conf'])}（t {r['t']}・片側 p {r['p']}）", ""]
        rd = d["reads"]
        L += ["## 読むだけ（判定しない・後から見た値）", "",
              f"- 両方の期間で回数の足りる形 {rd['combos_with_both']:,}のうち、選ぶ期間でプラス {rd['sel_positive']:,}・両方の期間でプラス {rd['sel_and_conf_positive']:,}", "",
              "### 全期間で勝率の高い20（平均がマイナスでも）", ""]
        L += [f"- 勝率 {z['win_all']:.1%}・平均 {z['mean_all']:+.2f}pips｜{z['name']}" for z in rd["top_win_all"]]
        L += ["", "### 全期間で平均がプラスの形のうち勝率の高い20", ""]
        L += [f"- 勝率 {z['win_all']:.1%}・平均 {z['mean_all']:+.2f}pips｜{z['name']}（選ぶ {_fmt(z['sel'])}／確かめ {_fmt(z['conf'])}）"
              for z in rd["top_win_all_positive"]] or ["- なし"]
        L.append("")
    elif d.get("stage") == "checked":
        L += ["## check：数える準備ができた（損益はまだ数えていない）", ""]
    else:
        L += [f"## 止まった：{d.get('note') or '・'.join(d.get('stops', []))}", ""]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--bars", default="ic-bars")
    ap.add_argument("--waive", action="append", default=[])
    a = ap.parse_args(argv)
    check_registered(os.path.join(HERE, PREREG))
    t, B = I.load_all(a.bars)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    d = evaluate(a.mode, t, B, w)
    print(f"{CID} {d.get('stage')}：形 {d['counts']['combos']:,}・両方の期間で足りる {d['counts']['combos_enough_both']:,}")
    for r in d.get("picked", []):
        print(f"{r['rank']}. {r['status']} {r['name']}：{r['reason']}")
    if d.get("note") or d.get("stops"):
        print(d.get("note") or "・".join(d["stops"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
