# -*- coding: utf-8 -*-
"""NR13 日経平均を寄り（始値）で買って大引け（終値）で売る形を、寄りの前に分かる条件で細かく分けた総当たり（34,992通り）。
古い期間（2011〜2018）で上位5つを選び、新しい期間（2019〜2026-11）で1回だけ確かめる（PILLAR_PREREG.md「NR13」）。

2026-12-17 オーナー「日経平均をよりつきで買って引けで売るこのパターンをできるだけ細分化させて検証してみてください。」
（テクニカルの区切りの例外＝オーナーが頼んだ）

- 値段＝1321.T（日経225連動型上場投信）の日足の始値・高値・安値・終値（Yahoo・R7 と同じ取り方）。指数（^N225）の始値は
  まだ寄っていない銘柄の前の日の値を含むので使わない（R8 の点検で止まった）。前の晩の米国＝^GSPC の終値
- 1回の損益＝終値÷始値−1−費用 0.03％（R3・R7 と同じ）。損切りの形は、安値が始値から x％下に届いた日は −x％−費用
- 分け方＝曜日 6 × 窓 6 × 前の日の昼 3 × 前の晩の米国 3 × 流れ 3 × 月の中の時期 4 × 前の日の値幅 3 × 損切り 3
- 選ぶ＝2011〜2018年で 回数100以上・費用後の平均＞0 の形を t（平均÷ばらつき）の大きい順に5つ（選ぶ期間の取引がまったく同じ形は1つに数える）
- 確かめ＝2019〜2026-11 で 回数50以上・平均＞0・片側 p＜0.01（0.05÷5）→ ✅
⚠️ check（回数だけ）→ run（1回だけ）。出力（nikkei-oc-lab.json・.md）は GitHub 側で作る（SYNC禁忌）。研究の記録で、投資助言ではありません。

  python nikkei_oc_lab.py check
  python nikkei_oc_lab.py run [--waive A7=理由]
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

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "NR13"
CODE_FILES = ("nikkei_oc_lab.py",)
OUT_JSON, OUT_MD = "nikkei-oc-lab.json", "nikkei-oc-lab.md"
JST = dt.timezone(dt.timedelta(hours=9))
TICKER, US = "1321.T", "^GSPC"
FETCH_START = "2010-06-01"
FIRST, CONF_FROM, LAST = dt.date(2011, 1, 1), dt.date(2019, 1, 1), dt.date(2026, 11, 30)
COST = 0.0003                      # 往復 0.03％（R3・R7 と同じ）
TOP = 5
ALPHA = 0.05 / TOP
MIN_SEL, MIN_CONF, MIN_ALL = 100, 50, 150
MAX_ROW_GAP = 12                   # 前の行との間がこれより長い日は数えない（データの穴）
MAX_DAILY, MAX_SAME_OPEN = 0.25, 0.30
CLOSE_1530 = dt.date(2024, 11, 5)  # 東証の大引けが 15:30 になった日

DIMS = {
    "曜日": ("全部", "月", "火", "水", "木", "金"),
    "窓": ("全部", "−1％より下", "−1〜−0.3％", "±0.3％の中", "+0.3〜+1％", "+1％より上"),
    "前の日の昼": ("全部", "上げた", "下げた"),
    "前の晩の米国": ("全部", "上げた", "下げた"),
    "流れ": ("全部", "25日平均より上", "25日平均より下"),
    "月の中の時期": ("全部", "月初の3日", "月末の3日", "それ以外の日"),
    "前の日の値幅": ("全部", "ふだんより広い", "ふだんより狭い"),
}
STOPS = (None, 0.005, 0.01)
STOP_NAMES = ("損切りなし", "損切り0.5％", "損切り1％")
N_COMBOS = int(np.prod([len(v) for v in DIMS.values()])) * len(STOPS)


# ════════════════════ データ ════════════════════

def fetch(ticker, tries=3):
    """Yahoo の日足（生の値段・配当の調整なし）。寄り→大引けは同じ日の中の比なので調整は要らない"""
    import yfinance as yf
    for _ in range(tries):
        try:
            df = yf.download(ticker, start=FETCH_START, interval="1d", auto_adjust=False, actions=True, progress=False)
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            df = df.dropna(subset=["Open", "Close"])
            if len(df) > 500:
                ix = pd.to_datetime(df.index)
                df.index = ix.tz_localize(None) if ix.tz is not None else ix
                return df
        except Exception as e:  # noqa: BLE001
            print(f"  {ticker}: {e}")
    return None


def unit_fix(df):
    """値段の単位のずれ（Yahoo の 1321.T は 2026-10-05・06 の2日だけ 1/100 で載る）を、終値どうしの比が 1/5 未満か 5 倍超の
    ところで10の累乗に丸めて、それより前の行に掛けてつなぐ。→ (直した表, 直した日の一覧)"""
    df = df.copy()
    c = df["Close"].astype(float).to_numpy().copy()
    fixes = []
    for i in range(len(df) - 1, 0, -1):
        k = c[i] / c[i - 1]
        if k > 5 or k < 0.2:
            f = 10.0 ** round(math.log10(k))
            for col in ("Open", "High", "Low", "Close"):
                df.iloc[:i, df.columns.get_loc(col)] = df.iloc[:i][col].astype(float) * f
            c[:i] = c[:i] * f
            fixes.append((str(df.index[i].date()), f))
    return df, fixes


def data_ok(df):
    """R7 と同じ点検：終値の変化が25％超・始値＝前日終値の日が30％超はデータの失敗"""
    c, o = df["Close"].astype(float), df["Open"].astype(float)
    ch = c.pct_change().abs().dropna()
    if ch.empty:
        return False, "行が足りない"
    if ch.max() > MAX_DAILY:
        return False, f"1日の終値の変化 {ch.max() * 100:.1f}%（{pd.Timestamp(ch.idxmax()).date()}）"
    same = float((o.iloc[1:].to_numpy() == c.shift(1).iloc[1:].to_numpy()).mean())
    if same > MAX_SAME_OPEN:
        return False, f"始値が前日終値とちょうど同じ日が {same * 100:.0f}%"
    return True, f"始値＝前日終値の日 {same * 100:.1f}%"


def features(df, us):
    """→ 数える日の表（日付・損益の材料・分け方の番号）。どれも寄りの時点で分かる値（窓は寄り前の気配で分かる大きさの代わり）"""
    df = df[(df["Open"] > 0) & (df["Close"] > 0)].copy()
    df, _ = unit_fix(df)
    div = df["Dividends"].fillna(0).to_numpy() > 0 if "Dividends" in df else np.zeros(len(df), bool)
    d = pd.DataFrame(index=pd.to_datetime(df.index).normalize())
    o, h, l, c = (df[k].astype(float).to_numpy() for k in ("Open", "High", "Low", "Close"))
    d["o"], d["h"], d["l"], d["c"] = o, h, l, c
    dates = d.index
    gapd = np.r_[999, (dates[1:] - dates[:-1]).days]
    stale = (o == h) & (h == l) & (l == c)
    po, pc, ph, pl = (np.r_[np.nan, x[:-1]] for x in (o, c, h, l))
    pstale = np.r_[True, stale[:-1]]
    d["gap"] = o / pc - 1
    d["prev_day"] = pc / po - 1
    ma = pd.Series(c).rolling(25).mean().to_numpy()
    d["trend"] = pc / np.r_[np.nan, ma[:-1]] - 1
    rng = (h - l) / c
    med = pd.Series(rng).rolling(20).median().to_numpy()
    d["vol"] = np.r_[np.nan, rng[:-1]] / np.r_[np.nan, np.r_[np.nan, med[:-1]][:-1]]
    ym = dates.year * 12 + dates.month
    first = np.r_[True, ym[1:] != ym[:-1]]
    last = np.r_[ym[1:] != ym[:-1], False]
    pos = np.zeros(len(d), int)
    rev = np.zeros(len(d), int)
    for i in range(len(d)):
        pos[i] = 1 if first[i] else pos[i - 1] + 1
    for i in range(len(d) - 1, -1, -1):
        rev[i] = 1 if (last[i] or i == len(d) - 1) else rev[i + 1] + 1
    d["mpos"], d["mrev"] = pos, rev
    # 前の晩の米国：その日より前の、いちばん新しい米国の日の終値の変化（4暦日以内）
    u = us[(us["Close"] > 0)]
    ud = pd.to_datetime(u.index).normalize()
    uc = u["Close"].astype(float).to_numpy()
    uch = np.r_[np.nan, uc[1:] / uc[:-1] - 1]
    j = np.searchsorted(ud.values, dates.values, side="left") - 1
    ok = j >= 0
    lag = np.where(ok, (dates.values - ud.values[np.maximum(j, 0)]).astype("timedelta64[D]").astype(int), 99)
    d["us"] = np.where(ok & (lag <= 4), uch[np.maximum(j, 0)], np.nan)
    keep = (~stale) & (~pstale) & (~div) & (gapd <= MAX_ROW_GAP) & np.isfinite(d["gap"].to_numpy())
    d = d[keep & (dates.date >= FIRST) & (dates.date <= LAST)]
    return d


def masks(d):
    """各分け方の値ごとの当てはまり（0番＝全部）"""
    n = len(d)
    al = np.ones(n, bool)
    wd = d.index.weekday.to_numpy()
    g = d["gap"].to_numpy()
    pdy, us, tr, vol = (d[k].to_numpy() for k in ("prev_day", "us", "trend", "vol"))
    mp, mr = d["mpos"].to_numpy(), d["mrev"].to_numpy()
    with np.errstate(invalid="ignore"):
        return {
            "曜日": [al] + [wd == k for k in range(5)],
            "窓": [al, g < -0.01, (g >= -0.01) & (g < -0.003), (g >= -0.003) & (g <= 0.003), (g > 0.003) & (g <= 0.01), g > 0.01],
            "前の日の昼": [al, pdy > 0, pdy < 0],
            "前の晩の米国": [al, us > 0, us < 0],
            "流れ": [al, tr > 0, tr < 0],
            "月の中の時期": [al, mp <= 3, (mr <= 3) & (mp > 3), (mp > 3) & (mr > 3)],
            "前の日の値幅": [al, vol > 1, vol < 1],
        }


def returns(d, cost=COST):
    """損切りの形ごとの1回の損益（割合・費用後）"""
    o, l, c = d["o"].to_numpy(), d["l"].to_numpy(), d["c"].to_numpy()
    base = c / o - 1
    out = []
    for s in STOPS:
        r = base.copy() if s is None else np.where(l <= o * (1 - s), -s, base)
        out.append(r - cost)
    return out


# ════════════════════ 形ごとの集計 ════════════════════

def combos():
    return itertools.product(*[range(len(v)) for v in DIMS.values()], range(len(STOPS)))


def cell_name(key):
    parts = [f"{k} {DIMS[k][i]}" for k, i in zip(DIMS, key[:-1]) if i]
    return "・".join(parts + [STOP_NAMES[key[-1]]]) if parts else f"毎日・{STOP_NAMES[key[-1]]}"


def mask_of(M, key):
    k = None
    for name, i in zip(DIMS, key[:-1]):
        if i:
            k = M[name][i] if k is None else (k & M[name][i])
    return np.ones(len(M["曜日"][0]), bool) if k is None else k


def tstat(v):
    v = np.asarray(v, float)
    n = len(v)
    if n < 2:
        return None, None, None
    sd = v.std(ddof=1)
    if sd == 0:
        return None, None, None
    se = sd / math.sqrt(n)
    t = v.mean() / se
    return t, 0.5 * math.erfc(t / math.sqrt(2)), se


def table(d, with_pnl=True):
    M = masks(d)
    conf = (d.index.date >= CONF_FROM)
    R = returns(d)
    rows = []
    for key in itertools.product(*[range(len(v)) for v in DIMS.values()]):
        k = mask_of(M, key + (0,))
        ks, kc = k & ~conf, k & conf
        ns, nc = int(ks.sum()), int(kc.sum())
        for si in range(len(STOPS)):
            row = {"key": key + (si,), "ns": ns, "nc": nc}
            if with_pnl:
                vs, vc = R[si][ks], R[si][kc]
                ts_, _, _ = tstat(vs)
                row.update(ms=float(vs.mean()) if ns else float("nan"), mc=float(vc.mean()) if nc else float("nan"),
                           ws=float((vs > 0).mean()) if ns else float("nan"), wc=float((vc > 0).mean()) if nc else float("nan"),
                           ts=ts_, sig=hashlib.sha1(np.round(vs, 10).tobytes() + ks.tobytes()).hexdigest()[:16])
            rows.append(row)
    return rows, M, conf, R


def pick(rows, top=TOP):
    ok = [r for r in rows if r["ns"] >= MIN_SEL and r["ms"] > 0 and r["ts"] is not None]
    ok.sort(key=lambda r: (-r["ts"], -r["ms"], cell_name(r["key"])))
    out, seen = [], set()
    for r in ok:
        if r["sig"] in seen:
            continue
        seen.add(r["sig"])
        out.append(r)
        if len(out) == top:
            break
    return out


def judge(r, v):
    t, p, se = tstat(v)
    lo = None if se is None else round(float(np.mean(v) - 2.3263 * se) * 100, 4)
    hi = None if se is None else round(float(np.mean(v) + 2.3263 * se) * 100, 4)
    if r["nc"] < MIN_CONF:
        return "stop", f"確かめる期間の回数が足りない（{r['nc']}＜{MIN_CONF}）", t, p, lo, hi
    if r["mc"] <= 0:
        return "stop", "確かめる期間で費用後マイナス", t, p, lo, hi
    if p is None or p >= ALPHA:
        return "stop", f"確かめる期間はプラスだが偶然の範囲（片側 p {p:.3f}≧{ALPHA}）", t, p, lo, hi
    return "plus", "確かめる期間でも費用後プラス・偶然を超える（前向きの登録をしてからオーナーに諮る）", t, p, lo, hi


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


def ctx_sha(d):
    s = f"{len(d)}|{d.index[0].date() if len(d) else ''}|{d.index[-1].date() if len(d) else ''}|" + \
        ",".join(f"{x:.6f}" for x in d["o"].to_numpy()[::97])
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def counts_of(d, rows, M, conf):
    ns = np.array([r["ns"] for r in rows])
    nc = np.array([r["nc"] for r in rows])
    single = {}
    for name, vals in DIMS.items():
        single[name] = {vals[i]: [int((M[name][i] & ~conf).sum()), int((M[name][i] & conf).sum())] for i in range(1, len(vals))}
    return {"days": int(len(d)), "days_sel": int((~conf).sum()), "days_conf": int(conf.sum()),
            "first": str(d.index[0].date()), "last": str(d.index[-1].date()),
            "us_missing": int(np.isnan(d["us"].to_numpy()).sum()),
            "combos": len(rows), "combos_enough_sel": int((ns >= MIN_SEL).sum()),
            "combos_enough_both": int(((ns >= MIN_SEL) & (nc >= MIN_CONF)).sum()),
            "single_counts_sel_conf": single}


def iso(day, hh, mm):
    return dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=JST).astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def audit_rows(d, picked, M, conf, R):
    out = []
    o, c = d["o"].to_numpy(), d["c"].to_numpy()
    for rank, r in enumerate(picked, 1):
        k = np.flatnonzero(mask_of(M, r["key"]) & conf)
        si = r["key"][-1]
        for q in k:
            day = d.index[q].date()
            net = round(float(R[si][q]) * 100, 5)
            close_hm = (15, 30) if day >= CLOSE_1530 else (15, 0)
            out.append({"study": CID, "market": "index", "symbol": f"1321.T#{rank}", "side": 1,
                        "signal_time": iso(day, 9, 0), "entry_time": iso(day, 9, 0), "exit_time": iso(day, *close_hm),
                        "entry_price": round(float(o[q]), 3), "exit_price": round(float(c[q]), 3), "unit": "pct",
                        "gross": round(net + COST * 100, 5), "cost": COST * 100, "net": net, "period": str(day.year)})
    return out


def pct(x, nd=3):
    return None if x is None or (isinstance(x, float) and math.isnan(x)) else round(x * 100, nd)


def r_out(r):
    return {"name": cell_name(r["key"]), "sel": {"n": r["ns"], "mean_pct": pct(r["ms"]), "win": None if math.isnan(r["ws"]) else round(r["ws"], 4)},
            "conf": {"n": r["nc"], "mean_pct": pct(r["mc"]), "win": None if math.isnan(r["wc"]) else round(r["wc"], 4)}}


def summary(v):
    v = np.asarray(v, float)
    if not len(v):
        return {"n": 0}
    t, p, _ = tstat(v)
    return {"n": int(len(v)), "mean_pct": pct(float(v.mean())), "win": round(float((v > 0).mean()), 4),
            "t": None if t is None else round(t, 2)}


def reads(d, rows, M, conf, R):
    plain = {"費用後": {"sel": summary(R[0][~conf]), "conf": summary(R[0][conf]), "all": summary(R[0])},
             "費用なし": {"all": summary(R[0] + COST)}}
    single = {}
    for name, vals in DIMS.items():
        single[name] = {vals[i]: {"sel": summary(R[0][M[name][i] & ~conf]), "conf": summary(R[0][M[name][i] & conf]),
                                  "all": summary(R[0][M[name][i]])} for i in range(1, len(vals))}
    years = {str(y): summary(R[0][d.index.year == y]) for y in sorted(set(d.index.year))}
    full = []
    for r in rows:
        n = r["ns"] + r["nc"]
        if n < MIN_ALL or r["nc"] < 1 or r["ns"] < 1:
            continue
        v = R[r["key"][-1]][mask_of(M, r["key"])]
        t, _, _ = tstat(v)
        if t is not None:
            full.append((t, float(v.mean()), r))
    full.sort(key=lambda z: -z[0])
    seen, top = set(), []
    for t, m, r in full:
        s = r["sig"] + str(r["nc"]) + f"{r['mc']:.10f}"
        if s in seen:
            continue
        seen.add(s)
        top.append(dict(r_out(r), t_all=round(t, 2), mean_all_pct=pct(m)))
        if len(top) == 20:
            break
    both = [r for r in rows if r["ns"] >= MIN_SEL and r["nc"] >= MIN_CONF]
    return {"plain": plain, "single": single, "years": years, "top_t_all": top,
            "combos_with_both": len(both), "sel_positive": sum(1 for r in both if r["ms"] > 0),
            "sel_and_conf_positive": sum(1 for r in both if r["ms"] > 0 and r["mc"] > 0),
            "conf_positive": sum(1 for r in both if r["mc"] > 0)}


def evaluate(mode, df, us, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done":
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(JST)
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    fixed, fixes = unit_fix(df[(df["Open"] > 0) & (df["Close"] > 0)])
    ok, why = data_ok(fixed[(fixed.index >= pd.Timestamp(FIRST)) & (fixed.index <= pd.Timestamp(LAST))])
    why += "・単位のずれを直した日 " + ("、".join(f"{a}（×{b:g}）" for a, b in fixes) if fixes else "なし")
    d = features(df, us)
    out = {"kind": "backtest", "study": CID, "unit": "pct", "code_sha256": code_sha(), "prereg_sha256": pre_sha,
           "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "source": f"Yahoo の {TICKER}（日足）と {US}（終値）",
           "data_check": why, "ctx_sha": ctx_sha(d), "periods": {"sel": f"{FIRST}〜2018-12-31", "conf": f"{CONF_FROM}〜{LAST}"},
           "cost_pct": COST * 100}
    if mode == "check":
        rows, M, conf, _ = table(d, with_pnl=False)
        out["counts"] = counts_of(d, rows, M, conf)
        stops = []
        if not ok:
            stops.append(f"データの点検：{why}")
        if out["counts"]["combos_enough_both"] < TOP:
            stops.append(f"回数の足りる形が {out['counts']['combos_enough_both']}＜{TOP}")
        if out["counts"]["us_missing"] > 0.05 * len(d):
            stops.append(f"前の晩の米国が分からない日 {out['counts']['us_missing']}")
        out.update(stage="check_stopped" if stops else "checked", stops=stops)
        save(out, out_json, out_md)
        return out
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if prev.get("ctx_sha") != out["ctx_sha"]:
        raise SystemExit("🚨 値段が check のときと違う＝check からやり直す")
    rows, M, conf, R = table(d)
    out["counts"] = counts_of(d, rows, M, conf)
    picked = pick(rows)
    import result_audit as RA
    try:
        aud = RA.gate(audit_rows(d, picked, M, conf, R), RA.Context(kind="trade", one_at_a_time=False, missing_ratio=0.0,
                                                                     min_cost=COST * 100 - 1e-6), CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        out.update(stage="audit_stopped", note=str(ex))
        save(out, out_json, out_md)
        return out
    res = []
    for rank, r in enumerate(picked, 1):
        v = R[r["key"][-1]][mask_of(M, r["key"]) & conf]
        status, reason, t, p, lo, hi = judge(r, v)
        res.append(dict(r_out(r), rank=rank, status=status, reason=reason, t_sel=round(r["ts"], 2),
                        t=None if t is None else round(t, 3), p=None if p is None else round(p, 5), lo=lo, hi=hi))
    out.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
               picked=res, reads=reads(d, rows, M, conf, R),
               verdicts={f"NR13-{r['rank']}": {"status": r["status"], "decided_on": now.date().isoformat(), "n": r["conf"]["n"],
                                               "mean": r["conf"]["mean_pct"], "lo": r["lo"], "hi": r["hi"], "t": r["t"], "p": r["p"],
                                               "reason": f"{r['reason']}（選ぶ期間 {r['sel']['n']}回・平均 {r['sel']['mean_pct']:+.3f}％ → 確かめる期間 "
                                                         f"{r['conf']['n']}回・平均 {(r['conf']['mean_pct'] or 0):+.3f}％・1回あたり・費用後）"} for r in res},
               titles={f"NR13-{r['rank']}": f"日経平均（1321.T）を寄りで買い大引けで売る：{r['name']}" for r in res})
    save(out, out_json, out_md)
    return out


def save(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _s(s):
    if not s.get("n"):
        return "0回"
    return f"{s['n']:,}回・平均 {s['mean_pct']:+.3f}％・勝率 {s['win']:.1%}" + (f"・t {s['t']}" if s.get("t") is not None else "")


def _f(s):
    if s.get("mean_pct") is None:
        return f"{s['n']}回"
    return f"{s['n']:,}回・平均 {s['mean_pct']:+.3f}％・勝率 {s['win']:.1%}"


def render_md(d):
    c = d["counts"]
    L = [f"# {CID} 日経平均を寄りで買って大引けで売る・細かく分けた総当たり（{N_COMBOS:,}通り）（{d['generated_jst']}）", "",
         "事前登録＝`PILLAR_PREREG.md`「NR13」。研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"- 値段 {d['source']}・費用 往復 {d['cost_pct']:.2f}％・道具の指紋 `{d['code_sha256'][:12]}`・値段の指紋 `{d['ctx_sha']}`",
         f"- 数える日 {c['days']:,}（{c['first']}〜{c['last']}・選ぶ期間 {c['days_sel']:,}・確かめる期間 {c['days_conf']:,}）・データの点検 {d['data_check']}",
         f"- 形 {c['combos']:,}・選ぶ期間で回数{MIN_SEL}以上 {c['combos_enough_sel']:,}・両方の期間で足りる {c['combos_enough_both']:,}", ""]
    if d.get("stage") == "done":
        L += [f"## 判定（選んだ5つ・1回だけ・点検の指紋 `{d['audit_fingerprint']}`）", ""]
        for r in d["picked"]:
            L += [f"### {'✅' if r['status'] == 'plus' else '✕'} {r['rank']}. {r['name']}", "",
                  f"- **{r['reason']}**",
                  f"- 選ぶ期間：{_f(r['sel'])}（t {r['t_sel']}）→ 確かめる期間：{_f(r['conf'])}（t {r['t']}・片側 p {r['p']}）", ""]
        rd = d["reads"]
        pl = rd["plain"]
        L += ["## 読むだけ（判定しない）", "",
              f"- **ただ毎日、寄りで買って大引けで売る**：選ぶ期間 {_s(pl['費用後']['sel'])}／確かめる期間 {_s(pl['費用後']['conf'])}／全部 {_s(pl['費用後']['all'])}（費用なしなら全部 {_s(pl['費用なし']['all'])}）",
              f"- 両方の期間で回数の足りる形 {rd['combos_with_both']:,}のうち、選ぶ期間でプラス {rd['sel_positive']:,}・確かめる期間でプラス {rd['conf_positive']:,}・両方でプラス {rd['sel_and_conf_positive']:,}", "",
              "### 1つの条件だけで分けたとき（損切りなし・費用後）", ""]
        for name, vals in rd["single"].items():
            L.append(f"- **{name}**")
            L += [f"  - {k}：選ぶ {_s(v['sel'])}／確かめ {_s(v['conf'])}" for k, v in vals.items()]
        L += ["", "### 年ごと（毎日・損切りなし・費用後）", ""]
        L += [f"- {y}：{_s(v)}" for y, v in rd["years"].items()]
        L += ["", f"### 全期間で t の大きい20（回数{MIN_ALL}以上・後から見た値）", ""]
        L += [f"- t {z['t_all']}・平均 {z['mean_all_pct']:+.3f}％｜{z['name']}（選ぶ {_f(z['sel'])}／確かめ {_f(z['conf'])}）" for z in rd["top_t_all"]]
        L.append("")
    elif d.get("stage") == "checked":
        L += ["## check：数える準備ができた（損益はまだ数えていない）", ""]
        for name, vals in c["single_counts_sel_conf"].items():
            L.append(f"- {name}：" + "・".join(f"{k} {a}/{b}" for k, (a, b) in vals.items()))
        L.append("")
    else:
        L += [f"## 止まった：{d.get('note') or '・'.join(d.get('stops', []))}", ""]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[])
    a = ap.parse_args(argv)
    check_registered(os.path.join(HERE, PREREG))
    df, us = fetch(TICKER), fetch(US)
    if df is None or us is None:
        raise SystemExit("🚨 Yahoo から値段が取れない")
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    d = evaluate(a.mode, df, us, w)
    print(f"{CID} {d.get('stage')}：日 {d['counts']['days']:,}・形 {d['counts']['combos']:,}・両方の期間で足りる {d['counts']['combos_enough_both']:,}")
    for r in d.get("picked", []):
        print(f"{r['rank']}. {r['status']} {r['name']}：{r['reason']}")
    if d.get("note") or d.get("stops"):
        print(d.get("note") or "・".join(d["stops"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
