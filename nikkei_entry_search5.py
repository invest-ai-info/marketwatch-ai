# -*- coding: utf-8 -*-
"""NR9 日経225の「勝てる入口」の候補を、夜をまたいで1晩だけ持つ形で 2021〜2026年の全部から探す（確かめは前向き＝NR9F のデモ）。

2026-12-12 登録・オーナー「その他にもシステムトレードは入り口が多いほど有利だと思うのでさらに勝てる入り口のパターンを探してください」。
NR1〜NR8 は東京時間の中で入って出る入口だけを見た。ここは**その日の 14:59 の引け（か 14:30）に入り、次の東証の日に出る**＝
まだ使っていない「夜の間の動き」。**週末と連休はまたがない**（次の東証の日が次の暦の日のときだけ＝月〜木で、次の日が休みでない）＝
金曜の大引けで持ち越さない決まり（risk-manager）と同じ。PILLAR_PREREG.md「NR9」。
入口 42通り（O 毎晩・D その日の動き・L 引け前1時間・K 引けの位置・G その日の窓・W 曜日）× 出口 5通り（次の日の 9:00・10:00・11:30・15:00・
15:00 まで持って損切り 1％）＝210通り。費用＝1回 14円（売り買いの差の見込み 12円＋1晩の金利 2円）。選び方は NR8 と同じ。
選んだ上位5つの入口は、そのまま NR9F（前向き）の腕になる＝前向きの決まりもここで先に決める。
⚠️ 出力（nikkei-entry-search5.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-entry-search5.yml から・手動）:
  python nikkei_entry_search5.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_entry_search5.py run --bars nkr-bars [--waive A6=理由]   1回だけ（同じ道具・同じ暦の並びの check のあと）
"""
import argparse
import bisect
import datetime as dt
import hashlib
import json
import os
import sys

import numpy as np

import nikkei_entry_search as E
import nikkei_entry_search4 as S
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "nikkei-entry-search5.json", "nikkei-entry-search5.md"
CODE_FILES = ("nikkei_entry_search5.py",) + S.CODE_FILES
CID = "NR9"
BLOCKS = S.BLOCKS
MIN_N, TOP = 150, 5
COST_SPREAD, COST_NIGHT = 12.0, 2.0                 # 9:00 の売り買いの差は広い（BigBoss の中央値 11.7〜16.7点）＋1晩の金利の見込み
COST = COST_SPREAD + COST_NIGHT                     # 1回 14円
COST_READ = (0.0, 8.0, 20.0)                        # 読むだけ：費用なし・NR8 と同じ 6円＋1晩・厳しめ
EPS = N.EPS
LAST_HOUR, H_ENTRY = S.LAST_HOUR, 330               # 引け前1時間＝14:00・もう一つの入る時刻＝14:30 の足の始値
DAY_MOVES = (0.0, 0.005, 0.01)                      # その日の動き（9:00 の始値 → 14:59 の終値）
LAST_MOVES = (0.0, 0.003)                           # 引け前1時間（14:00 → 14:59）
POS_ZONE = 0.2                                      # 引けがその日の値幅の上の 20％・下の 20％
GAP_MOVES = (0.0, 0.005)                            # その日の窓（前の日の 14:59 の終値 → 9:00 の始値）
SL_NIGHT = 0.01
EXITS = (("X0", 0, None), ("X1", 60, None), ("X2", 150, None), ("X3", N.N_MIN, None), ("X4", N.N_MIN, SL_NIGHT))
EXIT_JA = {"X0": "次の日の 9:00 の始値", "X1": "次の日の 10:00", "X2": "次の日の 11:30（前場の終わり）", "X3": "次の日の 15:00",
           "X4": "次の日の 15:00・損切り 1％（次の日の 9:00 から見る）"}
FAMILY_JA = {"O": "毎晩（条件なし）", "D": "その日の動き", "L": "引け前1時間の動き", "K": "引けの位置", "G": "その日の窓", "W": "曜日"}
TIME_JA = {"C": "14:59 の引け", "H": "14:30"}
SIDESETS, WAYS, SET_JA, WAY_JA = E.SIDESETS, E.WAYS, E.SET_JA, E.WAY_JA
# ── 前向き（NR9F）の決まり＝ここで先に決める（NR9F の道具はこの値を読む）──
FWD_ARMS = TOP
FWD_GOAL_N = 200
FWD_YEARS = 3
FWD_MIN_N = 60
FWD_ALPHA = 0.05 / FWD_ARMS                         # 片側 0.01
FWD_Z = 2.3263
FWD_CHECKS = (50, 100, 150)
FWD_STOP_Z = 1.959964


def entry_rules():
    """→ [(入口の名前, 家族, 中身)]（42通り）"""
    out = []
    sj = {1: "買い", -1: "売り"}
    for tc in ("C", "H"):
        for s in (1, -1):
            out.append((f"O{tc}{'L' if s > 0 else 'S'}", "O", {"kind": "always", "time": tc, "side": s,
                        "ja": f"毎晩 {TIME_JA[tc]}に{sj[s]}"}))
    for t in DAY_MOVES:
        for ss in SIDESETS:
            for way in WAYS:
                out.append((f"D{int(round(t * 1000)):02d}{ss[0]}{way[1]}", "D", {"kind": "move", "key": "day", "thr": t, "set": ss, "way": way,
                            "ja": f"その日の動き（9:00→14:59）{t * 100:.1f}%超・{SET_JA[ss]}・{WAY_JA[way]}に 14:59 の引け"}))
    for t in LAST_MOVES:
        for way in WAYS:
            out.append((f"L{int(round(t * 1000)):02d}{way[1]}", "L", {"kind": "move", "key": "last", "thr": t, "set": "both", "way": way,
                        "ja": f"引け前1時間（14:00→14:59）の動き {t * 100:.1f}%超・{WAY_JA[way]}に 14:59 の引け"}))
    for zone, sig, ja in (("T", 1, "上の"), ("B", -1, "下の")):
        for way in WAYS:
            out.append((f"K{zone}{way[1]}", "K", {"kind": "pos", "zone": zone, "sig": sig, "way": way,
                        "ja": f"引けがその日の値幅の{ja}{POS_ZONE * 100:.0f}％（上なら上向き）・{WAY_JA[way]}に 14:59 の引け"}))
    for t in GAP_MOVES:
        for way in WAYS:
            out.append((f"G{int(round(t * 1000)):02d}{way[1]}", "G", {"kind": "move", "key": "gap", "thr": t, "set": "both", "way": way,
                        "ja": f"その日の窓（前の日の終値→9:00）{t * 100:.1f}%超・{WAY_JA[way]}に 14:59 の引け"}))
    for wd, ja in enumerate("月火水木"):
        for s in (1, -1):
            out.append((f"W{wd + 1}{'L' if s > 0 else 'S'}", "W", {"kind": "weekday", "wd": wd, "side": s,
                        "ja": f"{ja}曜の 14:59 の引けに{sj[s]}"}))
    return out


RULES = entry_rules()
CANDS = [(r[0], e[0]) for r in RULES for e in EXITS]
RULE_JA = {r[0]: r[2]["ja"] for r in RULES}


# ════════════════════ 暦・材料・入口 ════════════════════

def pairs(dates_use, tse):
    """数える日ごとに (次の東証の日の添字 or None, 持てない理由, 前の東証の日の添字 or None)。
    持てる＝次の東証の日が次の暦の日（週末・連休をまたがない）で、その日も数える日"""
    tl = sorted(tse)
    pos = {d: i for i, d in enumerate(dates_use)}
    out = []
    for d in dates_use:
        i = bisect.bisect_left(tl, d)
        p = pos.get(tl[i - 1]) if i >= 1 else None
        if i + 1 >= len(tl):
            out.append((None, "end", p))
            continue
        nx = tl[i + 1]
        if (nx - d).days != 1:
            out.append((None, "weekend" if d.weekday() == 4 else "holiday", p))
        elif nx not in pos:
            out.append((None, "next_missing", p))
        else:
            out.append((pos[nx], "", p))
    return out


def ctx_sha(dates_use, pr):
    """暦（次の東証の日・前の東証の日）の並びの指紋（Yahoo の ^N225 の日付が後から変わったら run で止めるため）"""
    s = "|".join(f"{d.isoformat()},{a},{b},{c}" for d, (a, b, c) in zip(dates_use, pr))
    return hashlib.sha256(s.encode()).hexdigest()


def day_entries(st, prev, d):
    """その日の要約（S.day_stats）・前の東証の日の要約（無ければ None）・日付 → {入口: (向き, 入る時刻 C／H)}"""
    out = {}
    rng = st["hi"] - st["lo"]
    for name, fam, r in RULES:
        k, s, tc = r["kind"], 0, "C"
        if k == "always":
            s, tc = r["side"], r["time"]
        elif k == "move":
            if r["key"] == "day":
                x = st["cl"] / st["op"] - 1
            elif r["key"] == "last":
                x = st.get("last")
            else:
                x = st["op"] / prev["cl"] - 1 if prev else None
            s = E._dir(x, r["thr"], r["set"], r["way"])
        elif k == "pos":
            if rng > EPS:
                p = (st["cl"] - st["lo"]) / rng
                if (r["zone"] == "T" and p >= 1 - POS_ZONE - 1e-12) or (r["zone"] == "B" and p <= POS_ZONE + 1e-12):
                    s = S._way(r["sig"], r["way"])
        elif k == "weekday":
            s = r["side"] if d.weekday() == r["wd"] else 0
        if s != 0:
            out[name] = (int(s), tc)
    return out


def entry_price(o, h, lo, c, v, tc):
    """C＝14:59 の足の終値・H＝14:30 以降の最初の値が動いた足の始値（無ければ None）"""
    if tc == "C":
        return float(c[-1])
    NL = N.next_live(h, lo, v)
    j = NL[H_ENTRY] if H_ENTRY < len(o) else len(o)
    return float(o[j]) if j < len(o) else None


def night_exits(o, h, lo, c, v, e, s):
    """次の日の1分足・入った値 e・向き s → 出口ごとの (出た足, 損益の点, 出口の種類)。
    時刻 b で出る＝b より前の最後の終値（b より前に値が動いた足が無ければ、その日の最初の値が動いた足の始値）。
    X4＝9:00 から損切り（始値で飛び越えたら始値）・届かなければ 15:00"""
    NL = N.next_live(h, lo, v)
    j0 = NL[0]
    n = len(o)
    res = []
    for _, b, sl in EXITS:
        if sl is None:
            if b == 0 or j0 >= b:
                res.append((int(j0), s * (float(o[j0]) - e), N.END_K))
            else:
                res.append((b - 1, s * (float(c[b - 1]) - e), N.END_K))
            continue
        lvl = e * (1 - s * sl)
        hit = None
        for t in range(j0, n):
            if (s > 0 and o[t] <= lvl) or (s < 0 and o[t] >= lvl):
                hit = (t, float(o[t]))
                break
            if (s > 0 and lo[t] <= lvl) or (s < 0 and h[t] >= lvl):
                hit = (t, lvl)
                break
        if hit:
            res.append((hit[0], s * (hit[1] - e), N.SL_K))
        else:
            res.append((n - 1, s * (float(c[n - 1]) - e), N.END_K))
    return res


def simulate(B, use, tse):
    """→ (R, 日付の並び, 暦の並び)。R[(入口, 出口)]＝数える日ごとの向き・損益の点・入った値・出た足・出口の種類・入る時刻（0=C, 1=H）"""
    dates = [N.to_date(B["dates"][k]) for k in use]
    pr = pairs(dates, tse)
    stats = [S.day_stats(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]) for k in use]
    nd = len(use)
    R = {cid: {"side": np.zeros(nd, int), "p": np.zeros(nd), "e": np.zeros(nd), "x": np.full(nd, -1), "kind": np.full(nd, -1),
               "t": np.zeros(nd, int)} for cid in CANDS}
    for di, k in enumerate(use):
        nxt, _, pv = pr[di]
        if nxt is None or stats[di] is None:
            continue
        ents = day_entries(stats[di], stats[pv] if pv is not None else None, dates[di])
        k2 = use[nxt]
        cache = {}
        for name, (s, tc) in ents.items():
            if (s, tc) not in cache:
                e = entry_price(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k], tc)
                cache[(s, tc)] = (e, None if e is None else night_exits(B["o"][k2], B["h"][k2], B["l"][k2], B["c"][k2], B["v"][k2], e, s))
            e, ex = cache[(s, tc)]
            if e is None:
                continue
            for (en, _, _), (xx, p, kind) in zip(EXITS, ex):
                r = R[(name, en)]
                r["side"][di], r["p"][di], r["e"][di], r["x"][di], r["kind"][di], r["t"][di] = s, p, e, xx, kind, tc == "H"
    return R, dates, pr


# ════════════════════ 選ぶ ════════════════════

def stat(r, mask, cost=COST):
    return E.stat(r, mask, cost)


def eligible(s, bs):
    """NR8 と同じ条件（回数の下限はこの道具の MIN_N）"""
    return (s["n"] >= MIN_N and s["mean"] is not None and s["mean"] > 0 and s["yen"] > 0
            and all(b["n"] > 0 and b["mean"] > 0 for b in bs))


def search(R, dates):
    """2021〜2026年の全部で数える → (候補ごとの記録, 選んだ入口の並び)。NR8 と同じ選び方（費用だけ 14円）"""
    d = np.array(dates)
    allm = np.ones(len(d), bool)
    masks = [(d >= a) & (d < b) for a, b, _ in BLOCKS]
    rows = {}
    for cid in CANDS:
        s = stat(R[cid], allm)
        bs = [stat(R[cid], m) for m in masks]
        rows[cid] = {"s": s, "b": bs, "ok": eligible(s, bs)}
    best = {}
    for (name, en), x in rows.items():
        if x["ok"] and (name not in best or x["s"]["t"] > rows[(name, best[name])]["s"]["t"]):
            best[name] = en
    ranked = sorted(best.items(), key=lambda kv: (-rows[(kv[0], kv[1])]["s"]["t"], kv[0]))
    return rows, ranked[:TOP]


def compact(x):
    return S.compact(x)


def pick_detail(R, dates, picks):
    """選んだ入口の読むための数字（年ごと・費用 0・8・20円・年あたりの回数・200回までのおよその年数・毎晩の買いとの差）"""
    d = np.array(dates)
    allm = np.ones(len(d), bool)
    years = (d[-1] - d[0]).days / 365.25 if len(d) > 1 else 1.0
    out = []
    for name, en in picks:
        r = R[(name, en)]
        s = stat(r, allm)
        ys = {str(y): stat(r, np.array([x.year == y for x in dates])) for y in sorted({x.year for x in dates})}
        per_year = s["n"] / years if years > 0 else None
        base = R[("OCL", en)]                         # 同じ出口の「毎晩 14:59 に買い」の全部の晩の平均（相場の上げの分）
        on, bm = r["side"] != 0, base["side"] != 0
        diff = None
        if on.any() and bm.any():
            mu = float(np.mean(base["p"][bm] / base["e"][bm] * 100))
            diff = float(np.mean(r["p"][on] / r["e"][on] * 100)) - mu * float(np.mean(r["side"][on]))
        pc = (r["p"][on] - COST) / r["e"][on] * 100
        gap = int(np.sum((r["kind"] == N.SL_K) & on & (r["p"] / np.where(r["e"] > 0, r["e"], 1.0) < -SL_NIGHT - 1e-9)))
        out.append({"rule": name, "exit": en, "s": s, "years": ys, "cost0": stat(r, allm, 0.0), "cost8": stat(r, allm, 8.0),
                    "worst": float(pc.min()) if len(pc) else None, "gap_sl": gap,
                    "cost20": stat(r, allm, 20.0), "per_year": per_year, "years_to_goal": (FWD_GOAL_N / per_year) if per_year else None,
                    "buy": int(np.sum(r["side"] > 0)), "sell": int(np.sum(r["side"] < 0)), "vs_buy": diff})
    return out


def audit_rows(dates, pr, picks, R):
    rows = []
    for name, en in picks:
        r = R[(name, en)]
        for di in np.nonzero(r["side"] != 0)[0]:
            d, d2 = dates[di], dates[pr[di][0]]
            s, p, e, xx, kind = int(r["side"][di]), float(r["p"][di]), float(r["e"][di]), int(r["x"][di]), int(r["kind"][di])
            ent = dt.datetime(d.year, d.month, d.day, 14, 30) if r["t"][di] else dt.datetime(d.year, d.month, d.day, 15, 0)
            x0 = dt.datetime(d2.year, d2.month, d2.day, 9, 0)
            b = dict((e_[0], e_[1]) for e_ in EXITS)[en]
            at_close = kind == N.END_K and xx == b - 1           # 時刻 b より前の最後の終値で出た＝その足の終わり（ほかは足の始め）
            ext = x0 + dt.timedelta(minutes=xx + (1 if at_close else 0))
            fmt = "%Y-%m-%dT%H:%M:%S+09:00"
            gross, cost = round(p / e * 100, 6), round(COST / e * 100, 6)
            row = {"study": CID, "market": "index", "symbol": f"JPN225-{name}-{en}", "side": s, "signal_time": ent.strftime(fmt),
                   "entry_time": ent.strftime(fmt), "exit_time": ext.strftime(fmt), "entry_price": e, "exit_price": round(e + s * p, 3),
                   "unit": "pct", "gross": gross, "cost": cost, "net": round(gross - cost, 6),
                   "exit_reason": ("TP", "SL", "END")[kind], "period": "探す"}
            # X4 の損切りは夜には置かない（次の日の 9:00 から見る・窓で越えていたら始値）＝窓で 4R を越える損は決まりどおり。
            # 点検 A2（損切りの作りの誤りの形）には r を渡さない（NR8 の E0 と同じ扱い・追記①）。窓で越えた数は表に出す
            rows.append(row)
    return rows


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


def counts(R, dates, pr):
    d = np.array(dates)
    masks = [(d >= a) & (d < b) for a, b, _ in BLOCKS]
    per_rule = {}
    for name, _, _ in RULES:
        on = R[(name, "X0")]["side"] != 0
        per_rule[name] = {"all": int(on.sum()), "blocks": [int((on & m).sum()) for m in masks]}
    r = R[("OCL", "X4")]
    m = (r["side"] != 0) & (r["kind"] == N.SL_K)                 # 毎晩の買いが損切りに当たった数（読むだけ）
    a2 = 0
    for name, _, _ in RULES:
        x = R[(name, "X4")]
        mm = (x["side"] != 0) & (x["kind"] == N.SL_K)
        a2 += int(np.sum((x["p"][mm] - COST) / (x["e"][mm] * SL_NIGHT) < -E.A2_K))
    why = {}
    for _, w, _ in pr:
        if w:
            why[w] = why.get(w, 0) + 1
    return {"days": len(dates), "days_blocks": [int(x.sum()) for x in masks], "rules": len(RULES), "candidates": len(CANDS),
            "nights": int(sum(1 for x in pr if x[0] is not None)), "no_night": why,
            "nights_blocks": [int(sum(1 for i, x in enumerate(pr) if x[0] is not None and mk[i])) for mk in masks],
            "no_prev": int(sum(1 for x in pr if x[2] is None)), "per_rule": per_rule,
            "few_rules": sorted(n for n, v in per_rule.items() if v["all"] < MIN_N), "a2_shape": a2, "sl_ocl": int(m.sum())}


def evaluate(mode, B, tse, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print, chart=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回あたりの費用後の損益率（％・入った値に対して）。表には円（日経225 の点）も並べる",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{N.FIRST}〜{N.LAST} の東証の日・日本時間 9:00〜14:59 の1分足（全部を候補選びに使う・確かめは前向き NR9F）",
            "titles": {"Q1": f"日経225（CFD の1分足）で、その日の 14:59 の引け（か 14:30）に入り次の東証の日に出る入口 {len(RULES)}通り"
                             f"（毎晩・その日の動き・引け前1時間・引けの位置・その日の窓・曜日）× 出口 {len(EXITS)}通りから、"
                             f"2021〜2026年の全部で候補を5つ選ぶ（週末と連休はまたがない・確かめは前向き NR9F・費用 {COST:.0f}円／回）"}}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    dates = [N.to_date(B["dates"][k]) for k in use]
    pr = pairs(dates, tse)
    base["ctx_sha"] = ctx_sha(dates, pr)[:12]
    if mode == "check":
        R, _, _ = simulate(B, use, tse)
        base.update(stage="checked", counts=N.counts_of(B, use, info), search_counts=counts(R, dates, pr))
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if prev.get("ctx_sha") != base["ctx_sha"]:
        raise SystemExit("🚨 暦（東証の日）の並びが check のときと違う＝check からやり直す")
    base["counts"] = N.counts_of(B, use, info)
    if info["missing_ratio"] is not None and info["missing_ratio"] > N.MAX_MISSING:
        base.update(stage="stopped_data", note=f"足りない日が {info['missing_ratio']:.1%}＞{N.MAX_MISSING:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    R, _, _ = simulate(B, use, tse)
    rows, picks = search(R, dates)
    pv = [x["s"]["p"] if x["s"]["p"] is not None else 1.0 for x in rows.values()]
    res = {"search": {f"{a}-{b}": compact(x) for (a, b), x in rows.items()}, "picks": [f"{a}-{b}" for a, b in picks],
           "bh": E.bh_count(pv), "eligible": int(sum(x["ok"] for x in rows.values())),
           "eligible_rules": len({a for (a, b), x in rows.items() if x["ok"]}), "detail": pick_detail(R, dates, picks)}
    if picks:
        import result_audit as RA
        ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=info["missing_ratio"])
        try:
            aud = RA.gate(audit_rows(dates, pr, picks, R), ctx, CID, root=root, waivers=waivers)
        except RA.AuditError as e:
            base.update(stage="audit_stopped", note=str(e))
            write(base, out_json, out_md)
            return base
        base.update(audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]])
    if chart:                                      # 図用の日ごとの数字は点検を通ったあとだけ
        chart("CHART_DATES " + json.dumps([x.isoformat() for x in dates], separators=(",", ":")))
        for name, en in picks:
            r = R[(name, en)]
            chart("CHART_PICK " + json.dumps({"rule": name, "exit": en, "side": r["side"].tolist(), "x": r["x"].tolist(),
                                              "p": [round(float(v), 1) for v in r["p"]], "kind": r["kind"].tolist(),
                                              "e": [round(float(v), 1) for v in r["e"]], "t": r["t"].tolist()},
                                             separators=(",", ":")))
    base.update(stage="done", result=res)
    if not picks:
        base["verdicts"] = {"Q1": {"status": "stop", "decided_on": now.date().isoformat(), "n": 0, "mean": None, "lo": None, "hi": None,
                                   "reason": f"✕ 2021〜2026年で条件（{MIN_N}回以上・費用後プラス・3つの2年どれもプラス）を満たす入口が無い"
                                             f"（{len(CANDS)}通り）＝前向きは始めない"}}
    write(base, out_json, out_md)
    return base


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def render_md(d):
    _f, _pc = E._f, E._pc
    L = [f"# {CID} 日経225の勝てる入口の候補を、夜をまたいで1晩だけ持つ形で 2021〜2026年の全部から探す（確かめは前向き NR9F）", "",
         f"更新: {d['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「NR9」・道具の指紋 `{d['code_sha256'][:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"決まり：その日の 14:59 の引け（か 14:30）に入り、次の東証の日に出る。**週末と連休はまたがない**（次の東証の日が次の暦の日のときだけ）。"
         f"入口 {len(RULES)}通り × 出口 {len(EXITS)}通り＝{len(CANDS)}通り・費用 {COST:.0f}円／回。"
         f"{MIN_N}回以上・費用後プラス・3つの2年（{'・'.join(b[2] for b in BLOCKS)}）どれもプラスの入口から、入口ごとにいちばん良い出口で、"
         f"t の大きい順に上位{TOP}つ。**ここの数字は選ぶのに使った数字＝良く見えすぎる。確かめは前向き（NR9F）で、腕ごとに {FWD_GOAL_N}回"
         f"（または {FWD_YEARS}年）で1回だけ・片側 p < 0.05÷{FWD_ARMS}**", ""]
    c = d.get("counts") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}＝{_pc(c.get('missing_ratio'), 2)}）", ""]
    sc = d.get("search_counts")
    if sc:
        nn = sc["no_night"]
        L += [f"- 数える日 {sc['days']}（{'・'.join(f'{b[2]} {n}日' for b, n in zip(BLOCKS, sc['days_blocks']))}）・持てる晩 {sc['nights']}"
              f"（{'・'.join(f'{b[2]} {n}' for b, n in zip(BLOCKS, sc['nights_blocks']))}）・持てない晩：週末 {nn.get('weekend', 0)}・"
              f"連休 {nn.get('holiday', 0)}・次の日が数える日でない {nn.get('next_missing', 0)}・最後の日 {nn.get('end', 0)}",
              f"- 入口 {sc['rules']}・候補 {sc['candidates']}・前の東証の日が数える日でない日 {sc['no_prev']}・A2 の形（4R より悪い）{sc['a2_shape']}",
              f"- {MIN_N}回に届かない入口 {len(sc['few_rules'])}：{'・'.join(sc['few_rules']) or 'なし'}", "",
              "| 入口 | 中身 | 回数（全部） | " + " | ".join(b[2] for b in BLOCKS) + " |", "|---|---|---:|" + "---:|" * len(BLOCKS)]
        for name, v in sc["per_rule"].items():
            L.append(f"| {name} | {RULE_JA[name]} | {v['all']} | " + " | ".join(str(n) for n in v["blocks"]) + " |")
        L += ["", "（check＝件数だけ。損益は run で1回だけ数える）"]
    if d.get("stage") in ("stopped_data", "audit_stopped"):
        L += [f"## 止まった：{d.get('note')}"]
    if d.get("stage") == "done":
        res = d["result"]
        L += ["## 選んだ候補（前向き NR9F の腕になる）", ""]
        if d.get("verdicts"):
            L += [f"- **Q1**：{d['verdicts']['Q1']['reason']}"]
        else:
            L += [f"- 条件を満たした候補 {res['eligible']}（入口 {res['eligible_rules']}）。{len(CANDS)}通りの p で偶然を超えた数"
                  f"（ベンヤミニ・ホッホベルク q=0.05・読むだけ）＝**{res['bh']}**",
                  f"- 点検の指紋 `{d.get('audit_fingerprint')}`・点検の印 {d.get('audit_flags')}", "",
                  "| 候補 | 入口 | 出口 | 回数（買い・売り） | 費用後（円） | 費用後（%） | t | " + " | ".join(b[2] for b in BLOCKS)
                  + " | 勝ち | 費用0円 | 費用8円 | 費用20円 | 毎晩の買いとの差（%） | いちばん悪い1回（%） | 窓で損切りを越えた回 | 年あたり | 200回まで |",
                  "|---|---|---|---:|---:|---:|---:|" + "---:|" * len(BLOCKS) + "---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
            for x in res["detail"]:
                cid = f"{x['rule']}-{x['exit']}"
                cs = res["search"][cid]
                L.append(f"| {cid} | {RULE_JA[x['rule']]} | {EXIT_JA[x['exit']]} | {cs['n']}（{x['buy']}・{x['sell']}） | {_f(cs['yen'])} | "
                         f"{_f(cs['mean'], 3)} | {_f(cs['t'], 2)} | " + " | ".join(_f(b, 3) for b in cs["b"])
                         + f" | {_pc(cs.get('win'))} | {_f(x['cost0']['yen'])} | {_f(x['cost8']['yen'])} | {_f(x['cost20']['yen'])} | "
                         f"{_f(x['vs_buy'], 3)} | {_f(x['worst'], 2)} | {x['gap_sl'] if x['exit'] == 'X4' else '—'} | "
                         f"{_f(x['per_year'], 0)}回 | 約{_f(x['years_to_goal'], 1)}年 |")
        L += ["", "**t の大きい順の上位30（条件を満たさないものも並べる）**", "",
              "| 候補 | 入口 | 出口 | 回数 | 費用後（円） | 費用後（%） | t | " + " | ".join(b[2] for b in BLOCKS) + " | 勝ち | 条件 |",
              "|---|---|---|---:|---:|---:|---:|" + "---:|" * len(BLOCKS) + "---:|---|"]
        SR = res["search"]
        top = sorted(SR.items(), key=lambda kv: -(kv[1]["t"] if kv[1]["t"] is not None else -1e9))[:30]
        for cid, x in top:
            name, en = cid.split("-")
            L.append(f"| {cid} | {RULE_JA[name]} | {EXIT_JA[en]} | {x['n']} | {_f(x['yen'])} | {_f(x['mean'], 3)} | {_f(x['t'], 2)} | "
                     + " | ".join(_f(b, 3) for b in x["b"]) + f" | {_pc(x.get('win'))} | {'○' if x['ok'] else '✕'} |")
        fam = {}
        for cid, x in SR.items():
            f_ = cid[0]
            if x["t"] is not None and (f_ not in fam or x["t"] > fam[f_][1]["t"]):
                fam[f_] = (cid, x)
        L += ["", "**材料ごとのいちばん良い候補**", "", "| 材料 | 候補 | 回数 | 費用後（円） | t | 条件 |", "|---|---|---:|---:|---:|---|"]
        for f_, (cid, x) in sorted(fam.items()):
            L.append(f"| {FAMILY_JA[f_]} | {cid} | {x['n']} | {_f(x['yen'])} | {_f(x['t'], 2)} | {'○' if x['ok'] else '✕'} |")
        L += ["", "## 注意", "",
              "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。夜の間の値は無い＝夜の損切りは数えられない"
              "（X4 の損切りは次の日の 9:00 から見る・夜に損切りを置くと、ここより早く切られることがある）",
              "- 夜の間の動きは、その晩の米国株の動きにほぼ決まる。**毎晩の買いは「相場が上がった期間」の分を含む**＝下げ相場が続けば負ける"
              "（表の「毎晩の買いとの差」がその分を引いた数字）",
              f"- {len(CANDS)}通りを見比べて選んだので、上の数字は偶然の当たりを含む（良く見えすぎる）。**勝てるかどうかは前向き（NR9F）の数字だけで決める**",
              "- 過去の成績は将来を約束しない"]
    L += ["", "---", "", "※ 研究の記録です。投資助言ではありません。", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--bars", default="nkr-bars")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    B = N.load_bars(a.bars)
    d = evaluate(a.mode, B, N.tse_days(), waivers=w, log=lambda s: print(s, flush=True),
                 chart=lambda s: print(s, file=sys.stderr, flush=True))
    c = d.get("counts") or {}
    print(f"{CID} {d.get('stage')}：日 {c.get('days')}・足りない {c.get('missing_ratio')}")
    if d.get("stage") == "done":
        print("選んだ候補：" + "・".join(d["result"]["picks"]) if d["result"]["picks"] else d["verdicts"]["Q1"]["reason"])
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
