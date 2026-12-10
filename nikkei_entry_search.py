# -*- coding: utf-8 -*-
"""NR5 日経225の「勝てる入口」を総当たりで探す（2021〜2024年で選び、2025〜2026年で1回だけ確かめる・1日1回まで・東京時間・1分足）。

2026-12-10 登録・オーナー「勝てる入り口のパターンを探してください」→ 探し方「2021〜24年で探し25〜26年で確認」・入る回数「1日1回まで」・
入口の材料「時刻と向き・朝の窓と寄りのレンジ・前の晩のNYとドル円・直近の勢い」（NR1〜NR4 の続き）。PILLAR_PREREG.md「NR5」。

入口（138通り）× 出口（6通り）＝828通りの候補を、**探す期間（2021-01-04〜2024-12-30）だけ**で数えて並べ、条件を満たした入口の上位5つ
（入口ごとにいちばん良い出口）だけを、**確かめる期間（2025-01-06〜2026-11-30）**で1回だけ数える。確かめる期間の数字は、選んだ5つ
のほかは数えない（見ない）。値段・日の選び方・1回の取引の決まり（窓は始値・同じ足で両方＝損切り）は NR1・NR2 の部品をそのまま使う
＝道具の指紋は3つのファイルを合わせて取る。
⚠️ 出力（nikkei-entry-search.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-entry-search.yml から・手動）:
  python nikkei_entry_search.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_entry_search.py run --bars nkr-bars [--waive A6=理由]   1回だけ（同じ道具・同じ前の晩の並びの check のあと）
"""
import argparse
import bisect
import datetime as dt
import hashlib
import json
import math
import os
import sys

import numpy as np

import nikkei_random_lab as N
import nikkei_width_lab as W

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "nikkei-entry-search.json", "nikkei-entry-search.md"
CODE_FILES = ("nikkei_entry_search.py", "nikkei_width_lab.py", "nikkei_random_lab.py")

CID = "NR5"
SPLIT = dt.date(2025, 1, 1)        # これより前＝探す期間・これから後＝確かめる期間
HALF = dt.date(2023, 1, 1)         # 探す期間の前半（2021〜2022）・後半（2023〜2024）
COST = 6.0                         # 1回の費用＝NR1〜NR4 と同じ（売り買いの差1呼値 5円＋手数料 約1円）
COST_READ = (0.0, 6.0, 11.0)       # 読むだけ：費用なし・主・損切りの滑り1呼値（5円）を足す
MIN_N = 100                        # 探す期間の回数の下限
MIN_N_CONF = 30                    # 確かめる期間の回数の下限
TOP = 5                            # 確かめる期間に進める入口の数
ALPHA_CONF = 0.05 / TOP            # 確かめる期間の片側の p の関門（5つで割る）
Z_CONF = 2.3263                    # 片側 0.01 ＝ 両側 98% の幅
Q_BH = 0.05                        # 読むだけ：探す期間の 828通りで偶然を超えた数（ベンヤミニ・ホッホベルク）
MAX_AGE = 5                        # 前の晩の値が何日より古ければその日は使わない
MAX_NY_MISS = 0.02                 # 前の晩の値が無い日の割合の上限（超えたら数えない）
LAST_ENTRY = 330                   # 入るのは 14:30 の足まで
TIMES = (0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330)          # 9:00〜14:30 の30分ごと（足の番号）
GAPS = (0.0, 0.005, 0.01)          # 朝の窓（前の東京の日の 14:59 の終値 → 今朝の始値）の大きさ
OR_N = (15, 30, 60)                # 寄りのレンジ（最初の N 分の高値・安値）
NY = (("DJI", "^DJI", (0.0, 0.005, 0.01)), ("IXIC", "^IXIC", (0.0, 0.005, 0.01)), ("USDJPY", "JPY=X", (0.0, 0.003, 0.006)))
NY_START = "2020-11-01"
NY_OK = {"DJI": (15000.0, 80000.0), "IXIC": (5000.0, 40000.0), "USDJPY": (90.0, 200.0)}
MOM = ((30, 30), (60, 30), (60, 60), (120, 30), (120, 60), (240, 30), (240, 60), (300, 30), (300, 60))   # (見る足, 何分前と比べる)
MOM_MIN = (0.0, 0.003)
SIDESETS = ("both", "up", "down")
WAYS = ("follow", "fade")
EXITS = (("E0", None, None), ("E1", 0.0025, 0.0025), ("E2", 0.005, 0.0025), ("E3", 0.005, 0.005), ("E4", 0.01, 0.005),
         ("E5", None, 0.005))      # (名前, 利確の幅〔入った値の割合〕, 損切りの幅)・どれも 14:59 の足の終値で手じまう
BIG = 1e12
YEN = {"ミニ": 100, "マイクロ": 10}
EPS = N.EPS
A2_K = 4.0

FAMILY_JA = {"A": "時刻と向き", "B": "朝の窓", "O": "寄りのレンジ", "C": "前の晩のNYとドル円", "D": "直近の勢い"}
EXIT_JA = {"E0": "15時まで持つ", "E1": "利確0.25%・損切り0.25%", "E2": "利確0.5%・損切り0.25%", "E3": "利確0.5%・損切り0.5%",
           "E4": "利確1.0%・損切り0.5%", "E5": "損切り0.5%だけ（利確なし）"}
SET_JA = {"both": "上げ下げ両方", "up": "上げた日だけ", "down": "下げた日だけ"}
WAY_JA = {"follow": "同じ向き", "fade": "逆向き"}
NY_JA = {"DJI": "ダウ", "IXIC": "ナスダック", "USDJPY": "ドル円"}
PASS, FAIL_P, FAIL_N, FAIL_NEG = "✅ 確かめでも費用後プラス", "✕ 偶然と区別できない", "✕ 回数が足りない", "✕ 費用後マイナス"


def hm(i):
    return f"{9 + i // 60}:{i % 60:02d}"


# ════════════════════ 入口の一覧 ════════════════════

def entry_rules():
    """→ [(入口の名前, 家族, 中身の dict)]（138通り）"""
    out = []
    for t in TIMES:
        for s, w in ((1, "買い"), (-1, "売り")):
            out.append((f"A{t:03d}{'L' if s > 0 else 'S'}", "A", {"kind": "time", "t": t, "side": s,
                                                                 "ja": f"{hm(t)} に{w}"}))
    for g in GAPS:
        for ss in SIDESETS:
            for way in WAYS:
                out.append((f"B{int(g * 1000):02d}{ss[0]}{way[1]}", "B", {"kind": "gap", "thr": g, "set": ss, "way": way,
                            "ja": f"朝の窓 {g * 100:.1f}%超・{SET_JA[ss]}・{WAY_JA[way]}に 9:00"}))
    for n in OR_N:
        for way in WAYS:
            out.append((f"O{n:02d}{way[1]}", "O", {"kind": "or", "n": n, "way": way,
                        "ja": f"最初の{n}分の高値・安値を終値で抜けたら{WAY_JA[way]}に次の足"}))
    for key, _, thrs in NY:
        for t in thrs:
            for ss in SIDESETS:
                for way in WAYS:
                    out.append((f"C{key[0]}{int(t * 1000):02d}{ss[0]}{way[1]}", "C", {"kind": "ny", "key": key, "thr": t, "set": ss,
                                "way": way, "ja": f"前の晩の{NY_JA[key]} {t * 100:.1f}%超・{SET_JA[ss]}・{WAY_JA[way]}に 9:00"}))
    for t, lb in MOM:
        for m in MOM_MIN:
            for way in WAYS:
                out.append((f"D{t:03d}L{lb}M{int(m * 1000)}{way[1]}", "D", {"kind": "mom", "t": t, "lb": lb, "thr": m, "way": way,
                            "ja": f"{hm(t)} に直近{lb}分の上げ下げ {m * 100:.1f}%超へ{WAY_JA[way]}"}))
    return out


RULES = entry_rules()
CANDS = [(r[0], e[0]) for r in RULES for e in EXITS]


def _dir(x, thr, sset, way):
    """変化 x → 向き（+1／−1）か 0（入らない）"""
    if x is None:
        return 0
    if sset == "up":
        ok = x > thr
    elif sset == "down":
        ok = x < -thr
    else:
        ok = abs(x) > thr
    if not ok or x == 0:
        return 0
    s = 1 if x > 0 else -1
    return s if way == "follow" else -s


def day_entries(o, h, lo, c, v, prev_close, ny):
    """1日の入口ごとの (入る足, 向き)。入らない入口は入れない。NL＝値が動いた足（NR1 追記②）"""
    NL = N.next_live(h, lo, v)
    n = len(o)
    out = {}

    def at(t):
        return NL[t] if t < n else n

    j0 = at(0)
    for name, fam, r in RULES:
        k = r["kind"]
        j, s = None, 0
        if k == "time":
            j, s = at(r["t"]), r["side"]
        elif k == "gap":
            if prev_close and j0 < n:
                j, s = j0, _dir((o[j0] - prev_close) / prev_close, r["thr"], r["set"], r["way"])
        elif k == "ny":
            j, s = j0, _dir(ny.get(r["key"]), r["thr"], r["set"], r["way"])
        elif k == "or":
            m = r["n"]
            hi, lw = float(np.max(h[:m])), float(np.min(lo[:m]))
            for t in range(m, LAST_ENTRY):
                if c[t] > hi + EPS or c[t] < lw - EPS:
                    up = 1 if c[t] > hi + EPS else -1
                    j, s = at(t + 1), up if r["way"] == "follow" else -up
                    break
        elif k == "mom":
            t, lb = r["t"], r["lb"]
            base = o[t - lb]
            j, s = at(t), _dir((o[t] - base) / base, r["thr"], "both", r["way"])
        if j is not None and s != 0 and j <= LAST_ENTRY and j < n:
            out[name] = (int(j), int(s))
    return out


def exit_all(o, h, lo, c, j, s):
    """入った足 j・向き s → 出口ごとの (出た足, 損益の点, 出口)。幅は入った値の割合（W.trade と同じ決まり）"""
    e = o[j]
    res = []
    for _, tp, sl in EXITS:
        x, p, kind, _ = W.trade(o, h, lo, c, j, s, e * tp if tp else BIG, e * sl if sl else BIG)
        res.append((int(x), float(p), int(kind)))
    return res


# ════════════════════ 前の晩の値 ════════════════════

def fetch_ny(fetch=None):
    """→ {名前: [(日付, 終値)]}"""
    import pandas as pd
    if fetch is None:
        import pillar_lab as P
        fetch = P.fetch
    out = {}
    for key, tk, _ in NY:
        df = fetch(tk, "1d", start=NY_START)
        if df is None or not len(df):
            raise RuntimeError(f"{tk} の日足を取れない")
        out[key] = sorted((x.date(), float(cv)) for x, cv in zip(pd.to_datetime(df.index), df["Close"]) if cv == cv)
    return out


def last_moves(dates, rows):
    """東京の日ごとに、その日より前の最後の日の終値の変化の割合（MAX_AGE 日より古い・無いなら None）"""
    rows = sorted(rows)
    mv = [(d1, (c1 - c0) / c0) for (d0, c0), (d1, c1) in zip(rows, rows[1:])]
    ds = [m[0] for m in mv]
    out = []
    for d in dates:
        i = bisect.bisect_left(ds, d) - 1
        out.append(None if i < 0 or (d - ds[i]).days > MAX_AGE else float(mv[i][1]))
    return out


def ny_problem(raw, ny_days):
    for key, _, _ in NY:
        rows = raw.get(key) or []
        if len(rows) < 200:
            return f"{key} の日足が {len(rows)} 日しか無い"
        med = float(np.median([c for _, c in rows]))
        lo, hi = NY_OK[key]
        if not (lo <= med <= hi):
            return f"{key} の終値の中央値 {med:,.2f} が {lo:,.0f}〜{hi:,.0f} の外"
        miss = sum(1 for x in ny_days if x.get(key) is None) / max(len(ny_days), 1)
        if miss > MAX_NY_MISS:
            return f"{key} の前の晩の値が無い日が {miss:.1%}（{MAX_NY_MISS:.0%} より多い）"
    return None


def ny_sha(ny_days):
    """前の晩の向きとしきい値の並びの指紋（Yahoo の値が後から変わって入口が変わったら run で止めるため）"""
    rows = []
    for x in ny_days:
        row = []
        for key, _, thrs in NY:
            v = x.get(key)
            row.append(None if v is None else [int(np.sign(v))] + [int(abs(v) > t) for t in thrs])
        rows.append(row)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


# ════════════════════ 全部の日を数える ════════════════════

def prev_closes(B, use, tse):
    """東京の日ごとに、1つ前の東証の日の 14:59 の終値（その日の値が無ければ None）"""
    have = {int(B["dates"][k]): k for k in use}          # 前の日も数える日（値が十分に動いた日）だけ
    tl = sorted(tse)
    out = []
    for k in use:
        d = N.to_date(B["dates"][k])
        i = bisect.bisect_left(tl, d)
        kp = have.get(N.ymd(tl[i - 1])) if i > 0 else None
        out.append(float(B["c"][kp][-1]) if kp is not None else None)
    return out


def simulate(B, use, pcs, ny_days):
    """→ 候補ごとの日ごとの記録 {候補: {"j","x","side","p","kind","e"}}（入らない日は side 0）"""
    nd = len(use)
    R = {cid: {"j": np.full(nd, -1), "x": np.full(nd, -1), "side": np.zeros(nd, int), "p": np.zeros(nd),
               "kind": np.full(nd, -1), "e": np.zeros(nd)} for cid in CANDS}
    for di, k in enumerate(use):
        o, h, lo, c, v = B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]
        ent = day_entries(o, h, lo, c, v, pcs[di], ny_days[di])
        cache = {}
        for name, (j, s) in ent.items():
            if (j, s) not in cache:
                cache[(j, s)] = exit_all(o, h, lo, c, j, s)
            for (en, _, _), (x, p, kind) in zip(EXITS, cache[(j, s)]):
                r = R[(name, en)]
                r["j"][di], r["x"][di], r["side"][di], r["p"][di], r["kind"][di], r["e"][di] = j, x, s, p, kind, o[j]
    return R


# ════════════════════ 選ぶ・確かめる ════════════════════

def p_one(t):
    """片側の p（正規近似・回数は 30 回以上で使う）"""
    return 0.5 * math.erfc(t / math.sqrt(2))


def stat(r, mask, cost=COST):
    """mask の日のうち入った日の費用後（割合％と円）"""
    m = mask & (r["side"] != 0)
    n = int(m.sum())
    if n == 0:
        return {"n": 0, "mean": None, "yen": None, "t": None, "p": None, "sd": None}
    pt = r["p"][m] - cost
    pc = pt / r["e"][m] * 100.0
    mean, sd = float(np.mean(pc)), float(np.std(pc, ddof=1)) if n > 1 else 0.0
    t = mean / sd * math.sqrt(n) if sd > 0 else 0.0
    return {"n": n, "mean": mean, "yen": float(np.mean(pt)), "t": t, "p": p_one(t), "sd": sd,
            "win": float(np.mean(pt > 0)), "gross_yen": float(np.mean(r["p"][m]))}


def eligible(s, h1, h2):
    return (s["n"] >= MIN_N and s["mean"] is not None and s["mean"] > 0 and s["yen"] > 0
            and h1["n"] > 0 and h2["n"] > 0 and h1["mean"] > 0 and h2["mean"] > 0)


def bh_count(pvals, q=Q_BH):
    p = np.sort(np.asarray(pvals, float))
    m = len(p)
    ok = np.nonzero(p <= q * np.arange(1, m + 1) / m)[0]
    return int(ok[-1] + 1) if len(ok) else 0


def search(R, dates):
    """探す期間だけで数える → (候補ごとの記録, 選んだ入口の並び)"""
    d = np.array(dates)
    ms, m1, m2 = d < SPLIT, d < HALF, (d >= HALF) & (d < SPLIT)
    rows = {}
    for cid in CANDS:
        s, h1, h2 = stat(R[cid], ms), stat(R[cid], m1), stat(R[cid], m2)
        rows[cid] = {"s": s, "h1": h1, "h2": h2, "ok": eligible(s, h1, h2)}
    best = {}
    for (name, en), x in rows.items():
        if x["ok"] and (name not in best or x["s"]["t"] > rows[(name, best[name])]["s"]["t"]):
            best[name] = en
    ranked = sorted(best.items(), key=lambda kv: (-rows[(kv[0], kv[1])]["s"]["t"], kv[0]))
    return rows, ranked[:TOP]


def compact(x):
    """探す期間の1候補を短く（出力の大きさを抑える）"""
    s = x["s"]
    rd = lambda v, d: None if v is None else round(float(v), d)
    return {"n": s["n"], "yen": rd(s["yen"], 2), "mean": rd(s["mean"], 4), "t": rd(s["t"], 3), "p": rd(s["p"], 5),
            "win": rd(s.get("win"), 3), "gross_yen": rd(s.get("gross_yen"), 2), "h1": rd(x["h1"]["mean"], 4),
            "h2": rd(x["h2"]["mean"], 4), "n1": x["h1"]["n"], "n2": x["h2"]["n"], "ok": bool(x["ok"])}


def confirm(R, dates, picks):
    """確かめる期間で、選んだ入口だけを数える（ほかは数えない）"""
    d = np.array(dates)
    mc = d >= SPLIT
    out = []
    for name, en in picks:
        r = R[(name, en)]
        s = stat(r, mc)
        ys = {str(y): stat(r, mc & np.array([x.year == y for x in dates])) for y in sorted({x.year for x in dates if x >= SPLIT})}
        c11 = stat(r, mc, 11.0)
        c0 = stat(r, mc, 0.0)
        if s["n"] < MIN_N_CONF:
            v = FAIL_N
        elif s["mean"] <= 0 or s["yen"] <= 0:
            v = FAIL_NEG
        elif s["p"] < ALPHA_CONF:
            v = PASS
        else:
            v = FAIL_P
        se = s["sd"] / math.sqrt(s["n"]) if s["n"] and s["sd"] else None
        out.append({"rule": name, "exit": en, "s": s, "years": ys, "cost11": c11, "cost0": c0, "verdict": v,
                    "lo": None if se is None else s["mean"] - Z_CONF * se, "hi": None if se is None else s["mean"] + Z_CONF * se})
    return out


def audit_rows(B, use, picks, R):
    rows, nd = [], len(use)
    for name, en in picks:
        r = R[(name, en)]
        sl = dict((e[0], e[2]) for e in EXITS)[en]
        for di in np.nonzero(r["side"] != 0)[0]:
            d = N.to_date(B["dates"][use[di]])
            j, x, s, p, kind, e = int(r["j"][di]), int(r["x"][di]), int(r["side"][di]), float(r["p"][di]), int(r["kind"][di]), float(r["e"][di])
            t0 = dt.datetime(d.year, d.month, d.day, 9, 0)
            ent = (t0 + dt.timedelta(minutes=j)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
            ext = (t0 + dt.timedelta(minutes=x + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
            gross, cost = round(p / e * 100, 6), round(COST / e * 100, 6)
            row = {"study": CID, "market": "index", "symbol": f"JPN225-{name}-{en}", "side": s, "signal_time": ent,
                   "entry_time": ent, "exit_time": ext, "entry_price": e, "exit_price": round(e + s * p, 3),
                   "unit": "pct", "gross": gross, "cost": cost, "net": round(gross - cost, 6),
                   "exit_reason": ("TP", "SL", "END")[kind], "period": "探す" if d < SPLIT else "確かめる"}
            if sl:                                         # 追記①：損切りの無い出口（E0）は損切りの値と R を書かない＝A2 は損切りのある出口だけを見る
                row.update(stop_price=round(e - s * e * sl, 3), r=round((p - COST) / (e * sl), 4))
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


def counts(R, dates, ny_days, pcs):
    """件数だけ（損益は出さない）"""
    d = np.array(dates)
    ms, mc = d < SPLIT, d >= SPLIT
    per_rule = {}
    for name, fam, _ in RULES:
        r = R[(name, "E0")]
        per_rule[name] = {"search": int(((r["side"] != 0) & ms).sum()), "confirm": int(((r["side"] != 0) & mc).sum())}
    few = sorted(n for n, v in per_rule.items() if v["search"] < MIN_N)
    a2 = 0
    for cid in CANDS:
        r = R[cid]
        sl = dict((e[0], e[2]) for e in EXITS)[cid[1]]
        if sl:
            m = (r["side"] != 0) & (r["kind"] == N.SL_K)
            a2 += int(np.sum((r["p"][m] - COST) / (r["e"][m] * sl) < -A2_K))
    return {"days_search": int(ms.sum()), "days_confirm": int(mc.sum()), "rules": len(RULES), "candidates": len(CANDS),
            "per_rule": per_rule, "few_rules": few, "a2_shape": a2,
            "ny_missing": {key: int(sum(1 for x in ny_days if x.get(key) is None)) for key, _, _ in NY},
            "no_prev_close": int(sum(1 for x in pcs if x is None))}


def evaluate(mode, B, tse, ny_raw, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print, chart=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("verdicts"):
        raise SystemExit("🚨 もう判定した（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回あたりの費用後の損益率（％・入った値に対して）。表には円（日経225 の点）も並べる",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）＋ Yahoo の ^DJI・^IXIC・JPY=X の日足（終値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{N.FIRST}〜{N.LAST} の東証の日・日本時間 9:00〜14:59 の1分足。探す＝{SPLIT} より前・確かめる＝{SPLIT} から",
            "titles": {"Q1": "日経225（CFD の1分足）の東京時間に1日1回まで入る入口 138通り × 出口 6通りを 2021〜2024年で選び、上位5つの入口を"
                             "2025〜2026年で1回だけ確かめる（費用 6円／回）"}}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    dates = [N.to_date(B["dates"][k]) for k in use]
    ny_days = [{} for _ in dates]
    for key, _, _ in NY:
        for i, v in enumerate(last_moves(dates, ny_raw.get(key) or [])):
            ny_days[i][key] = v
    bad = ny_problem(ny_raw, ny_days)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    nsha = ny_sha(ny_days)[:12]
    base["ny_sha"] = nsha
    pcs = prev_closes(B, use, tse)
    if mode == "check":
        R = simulate(B, use, pcs, ny_days)
        base.update(stage="checked", counts=N.counts_of(B, use, info), search_counts=counts(R, dates, ny_days, pcs))
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if prev.get("ny_sha") != nsha:
        raise SystemExit("🚨 前の晩のNY・ドル円の並びが check のときと違う（Yahoo の値が変わった）＝check からやり直す")
    base["counts"] = N.counts_of(B, use, info)
    if info["missing_ratio"] is not None and info["missing_ratio"] > N.MAX_MISSING:
        base.update(stage="stopped_data", note=f"足りない日が {info['missing_ratio']:.1%}＞{N.MAX_MISSING:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    R = simulate(B, use, pcs, ny_days)
    rows, picks = search(R, dates)
    pv = [x["s"]["p"] if x["s"]["p"] is not None else 1.0 for x in rows.values()]
    res = {"search": {f"{a}-{b}": compact(x) for (a, b), x in rows.items()}, "picks": [f"{a}-{b}" for a, b in picks],
           "bh": bh_count(pv), "eligible": int(sum(x["ok"] for x in rows.values())),
           "eligible_rules": len({a for (a, b), x in rows.items() if x["ok"]})}
    conf = confirm(R, dates, picks) if picks else []
    res["confirm"] = conf
    if picks:
        import result_audit as RA
        ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=info["missing_ratio"])
        try:
            aud = RA.gate(audit_rows(B, use, picks, R), ctx, CID, root=root, waivers=waivers)
        except RA.AuditError as e:
            base.update(stage="audit_stopped", note=str(e))
            write(base, out_json, out_md)
            return base
        base.update(audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]])
    if chart:                                              # 追記①：図用の日ごとの数字は点検を通ったあとだけ（止まった run のログに結果を残さない）
        chart("CHART_DATES " + json.dumps([x.isoformat() for x in dates], separators=(",", ":")))
        for name, en in picks:
            r = R[(name, en)]
            chart("CHART_PICK " + json.dumps({"rule": name, "exit": en, "side": r["side"].tolist(), "j": r["j"].tolist(),
                                              "x": r["x"].tolist(), "p": [round(float(v), 1) for v in r["p"]],
                                              "kind": r["kind"].tolist(), "e": [round(float(v), 1) for v in r["e"]]},
                                             separators=(",", ":")))
    base.update(stage="done", result=res)
    base["verdicts"] = {"Q1": summary_verdict(res, now.date().isoformat())}
    write(base, out_json, out_md)
    return base


def summary_verdict(res, today):
    conf = res["confirm"]
    ok = [c for c in conf if c["verdict"] == PASS]
    if not conf:
        return {"status": "stop", "decided_on": today, "n": 0, "mean": None, "lo": None, "hi": None,
                "reason": f"✕ 探す期間（2021〜2024）で条件（{MIN_N}回以上・費用後プラス・前半も後半もプラス）を満たす入口が無い"
                          f"（{len(CANDS)}通り・確かめる期間は使っていない）"}
    b = max(ok or conf, key=lambda c: c["s"]["t"] if c["s"]["t"] is not None else -math.inf)
    s = b["s"]
    head = (f"✅ {'・'.join(c['rule'] + '-' + c['exit'] for c in ok)} が確かめる期間でも費用後プラス" if ok
            else f"✕ 選んだ{len(conf)}つの入口とも、確かめる期間（2025〜2026）で費用後プラスと言えない")
    rule = dict((r[0], r[2]) for r in RULES)[b["rule"]]
    frac = lambda v: None if v is None else v / 100.0          # 検証済みリストは割合（0.01＝1％）で読む
    return {"status": "plus" if ok else "stop", "decided_on": today, "n": int(s["n"]), "mean": frac(s["mean"]), "lo": frac(b["lo"]),
            "hi": frac(b["hi"]),
            "reason": f"{head}（{len(CANDS)}通りから探す期間の条件を満たしたのは入口 {res['eligible_rules']}・選んだ{len(conf)}つ・"
                      f"いちばん良い {b['rule']}-{b['exit']}＝{rule['ja']}・{EXIT_JA[b['exit']]}：確かめる期間 {s['n']}回 "
                      f"費用後 {_f(s['yen'])}円／回（{_f(s['mean'], 3)}%・98％の幅 {_f(b['lo'], 3)}〜{_f(b['hi'], 3)}%）・費用 {COST:g}円／回・1回だけ）"}


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _f(x, d=1):
    return "—" if x is None or (isinstance(x, float) and not math.isfinite(x)) else f"{x:+.{d}f}"


def _pc(x, d=1):
    return "—" if x is None else f"{x * 100:.{d}f}%"


def render_md(d):
    rj = dict((r[0], r[2]["ja"]) for r in RULES)
    L = [f"# {CID} 日経225の勝てる入口を総当たりで探す（2021〜2024年で選び、2025〜2026年で1回だけ確かめる）", "",
         f"更新: {d['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「NR5」・道具の指紋 `{d['code_sha256'][:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"決まり：東京時間 9:00〜14:59 に1日1回まで。入口 {len(RULES)}通り × 出口 {len(EXITS)}通り＝{len(CANDS)}通り。"
         f"探す期間で {MIN_N}回以上・費用後プラス・前半（2021〜2022）も後半（2023〜2024）もプラスの入口から、入口ごとにいちばん良い出口を取り、"
         f"t の大きい順に上位{TOP}つだけを確かめる期間で数える（片側 p < 0.05÷{TOP}）。費用 6円／回。", ""]
    c = d.get("counts") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}＝{_pc(c.get('missing_ratio'), 2)}）", ""]
    sc = d.get("search_counts")
    if sc:
        L += [f"- 探す期間 {sc['days_search']}日・確かめる期間 {sc['days_confirm']}日・入口 {sc['rules']}・候補 {sc['candidates']}・"
              f"前の東証の日の終値が無い日 {sc['no_prev_close']}・前の晩の値が無い日 {sc['ny_missing']}・A2 の形（4R より悪い）{sc['a2_shape']}",
              f"- 探す期間の回数が {MIN_N}回に届かない入口 {len(sc['few_rules'])}：{'・'.join(sc['few_rules']) or 'なし'}", "",
              "| 入口 | 中身 | 探す期間の回数 | 確かめる期間の回数 |", "|---|---|---:|---:|"]
        for name, v in sc["per_rule"].items():
            L.append(f"| {name} | {rj[name]} | {v['search']} | {v['confirm']} |")
        L += ["", "（check＝件数だけ。損益は run で1回だけ数える）"]
    if d.get("stage") in ("stopped_data", "audit_stopped"):
        L += [f"## 止まった：{d.get('note')}"]
    if d.get("stage") == "done":
        res = d["result"]
        L += ["## 判定（1回だけ）", "", f"- **Q1**：{d['verdicts']['Q1']['reason']}",
              f"- 点検の指紋 `{d.get('audit_fingerprint')}`・点検の印 {d.get('audit_flags')}", "",
              f"## 探す期間（2021〜2024）", "",
              f"- 条件を満たした候補 {res['eligible']}（入口 {res['eligible_rules']}）。{len(CANDS)}通りの p で偶然を超えた数（ベンヤミニ・ホッホベルク q=0.05・読むだけ）＝**{res['bh']}**",
              "", "**t の大きい順の上位30（条件を満たさないものも並べる）**", "",
              "| 候補 | 入口 | 出口 | 回数 | 費用後（円） | 費用後（%） | t | 前半 | 後半 | 勝ち | 条件 |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
        S = res["search"]
        top = sorted(S.items(), key=lambda kv: -(kv[1]["t"] if kv[1]["t"] is not None else -1e9))[:30]
        for cid, x in top:
            name, en = cid.split("-")
            L.append(f"| {cid} | {rj[name]} | {EXIT_JA[en]} | {x['n']} | {_f(x['yen'])} | {_f(x['mean'], 3)} | {_f(x['t'], 2)} "
                     f"| {_f(x['h1'], 3)} | {_f(x['h2'], 3)} | {_pc(x.get('win'))} | {'○' if x['ok'] else '✕'} |")
        fam = {}
        for cid, x in S.items():
            f_ = cid[0]
            if x["t"] is not None and (f_ not in fam or x["t"] > fam[f_][1]["t"]):
                fam[f_] = (cid, x)
        L += ["", "**材料ごとのいちばん良い候補（探す期間）**", "", "| 材料 | 候補 | 回数 | 費用後（円） | t | 条件 |", "|---|---|---:|---:|---:|---|"]
        for f_, (cid, x) in sorted(fam.items()):
            L.append(f"| {FAMILY_JA[f_]} | {cid} | {x['n']} | {_f(x['yen'])} | {_f(x['t'], 2)} | {'○' if x['ok'] else '✕'} |")
        L += ["", f"## 確かめる期間（2025〜2026・選んだ{len(res['confirm'])}つだけ）", ""]
        if res["confirm"]:
            L += ["| 候補 | 入口 | 出口 | 回数 | 費用後（円） | 費用後（%） | 98％の幅（%） | 片側 p | 2025 | 2026 | 費用0円 | 費用11円 | 判定 |",
                  "|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|"]
            for x in res["confirm"]:
                s = x["s"]
                ys = x["years"]
                pv = "—" if s["p"] is None else f"{s['p']:.4f}"
                L.append(f"| {x['rule']}-{x['exit']} | {rj[x['rule']]} | {EXIT_JA[x['exit']]} | {s['n']} | {_f(s['yen'])} | {_f(s['mean'], 3)} "
                         f"| {_f(x['lo'], 3)}〜{_f(x['hi'], 3)} | {pv} "
                         f"| {_f(ys.get('2025', {}).get('yen'))} | {_f(ys.get('2026', {}).get('yen'))} | {_f(x['cost0']['yen'])} | {_f(x['cost11']['yen'])} | {x['verdict']} |")
        else:
            L.append("（探す期間で条件を満たした入口が無いので、確かめる期間は数えていない＝次の探し方のために残る）")
        L += ["", "## 注意", "",
              "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。前の晩の値は Yahoo の日足の終値",
              "- 1分の中の動きの順は分からない＝同じ足で利確と損切りの両方に届いたら損切り（悪いほう）",
              f"- 探す期間で {len(CANDS)}通りを見比べたので、上位は偶然の当たりを含みやすい。だから確かめる期間で、選んだ{TOP}つだけを 0.05÷{TOP} で確かめた",
              "- 確かめる期間は約2年（約450日）で、小さな優位は見落としやすい。✅ でも前向き（デモ）で確かめるまでは使わない",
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
    d = evaluate(a.mode, B, N.tse_days(), fetch_ny(), waivers=w, log=lambda s: print(s, flush=True),
                 chart=lambda s: print(s, file=sys.stderr, flush=True))
    c = d.get("counts") or {}
    print(f"{CID} {d.get('stage')}：日 {c.get('days')}・足りない {c.get('missing_ratio')}")
    if d.get("stage") == "done":
        print(f"Q1：{d['verdicts']['Q1']['reason']}")
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main())
