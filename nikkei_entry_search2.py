# -*- coding: utf-8 -*-
"""NR6 日経225の「勝てる入口」をほかの材料で総当たり（暦・前の日の東京の形・トレンドの位置・前の晩のほかの市場）。
2021〜2024年で選び、2025〜2026年で1回だけ確かめる・1日1回まで・東京時間・1分足。

2026-12-10 登録・オーナー「他の勝てる入り口のパターンも探してください」（NR5 の続き）。PILLAR_PREREG.md「NR6」。
入口 152通り × 出口 6通り（NR5 と同じ）＝912通り。探し方・確かめ方・費用・出口・1回の取引の決まりは NR5 とまったく同じ
（NR5 の関数をそのまま呼ぶ）＝道具の指紋は4つのファイルを合わせて取る。NR5 で使った材料（時刻と向き・朝の窓・寄りのレンジ・
前の晩のダウ／ナスダック／ドル円・直近の勢い）は入れない。
⚠️ 出力（nikkei-entry-search2.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-entry-search2.yml から・手動）:
  python nikkei_entry_search2.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_entry_search2.py run --bars nkr-bars [--waive A6=理由]   1回だけ（同じ道具・同じ材料の並びの check のあと）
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

import nikkei_entry_search as E
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "nikkei-entry-search2.json", "nikkei-entry-search2.md"
CODE_FILES = ("nikkei_entry_search2.py",) + E.CODE_FILES

CID = "NR6"
SPLIT, HALF = E.SPLIT, E.HALF                      # NR5 と同じ（探す 2021〜2024・前半 2021〜22・後半 2023〜24／確かめる 2025〜2026）
COST, MIN_N, MIN_N_CONF, TOP = E.COST, E.MIN_N, E.MIN_N_CONF, E.TOP
ALPHA_CONF, Z_CONF, Q_BH = E.ALPHA_CONF, E.Z_CONF, E.Q_BH
EXITS, EXIT_JA = E.EXITS, E.EXIT_JA
LAST_ENTRY, EPS = E.LAST_ENTRY, N.EPS
SIDESETS, WAYS, SET_JA, WAY_JA = E.SIDESETS, E.WAYS, E.SET_JA, E.WAY_JA
WEEKDAY_JA = ("月", "火", "水", "木", "金")
PREV_MOVES = (0.0, 0.005, 0.01)                    # 前の東京の日の 9:00→14:59 の動き
CLOSE_POS = 0.2                                    # 前の日の引けが高値・安値の上下 20％ の中
RANGE_LOOK, RANGE_NARROW, RANGE_WIDE = 20, 0.7, 1.5   # 前の日の値幅 ÷ その前20日の値幅の中央値
OR_BREAK = 30                                      # 値幅の入口は最初の30分のレンジを終値で抜けたら次の足
STREAKS = (2, 3)
MAS = (5, 20, 60)
MA_DIST = (0.0, 0.02)
HIGHS = (20, 60)
MKT = (("SOX", "^SOX", (0.0, 0.01, 0.02), "pct"), ("VIX", "^VIX", (0.0, 0.05, 0.10), "pct"),
       ("TNX", "^TNX", (0.0, 0.05, 0.10), "diff"), ("HSI", "^HSI", (0.0, 0.01, 0.02), "pct"))
MKT_JA = {"SOX": "フィラデルフィア半導体株指数", "VIX": "VIX（恐怖指数）", "TNX": "米10年金利", "HSI": "香港ハンセン指数"}
MKT_OK = {"SOX": (1000.0, 30000.0), "VIX": (8.0, 60.0), "TNX": (0.3, 10.0), "HSI": (10000.0, 50000.0)}
MKT_START = "2020-11-01"
MAX_AGE, MAX_MKT_MISS = E.MAX_AGE, 0.02
FAMILY_JA = {"K": "暦", "P": "前の日の東京の形", "T": "トレンドの位置", "U": "前の晩のほかの市場"}
PASS = E.PASS
MAX_JUMP = math.log(3.0)                           # 前の日から3倍（3分の1）を超える終値の飛び＝桁の取り違え（VIX の最大は 2021〜26年で約1.7倍）


# ════════════════════ 入口の一覧 ════════════════════

def entry_rules():
    """→ [(入口の名前, 家族, 中身)]（152通り）"""
    out = []
    side_ja = {1: "買い", -1: "売り"}
    for wd in range(5):
        for s in (1, -1):
            out.append((f"KW{wd}{'L' if s > 0 else 'S'}", "K", {"kind": "cal", "key": f"wd{wd}", "side": s,
                        "ja": f"{WEEKDAY_JA[wd]}曜の 9:00 に{side_ja[s]}"}))
    for key, ja in (("mf", "月の初めの3営業日"), ("ml", "月の終わりの3営業日"), ("sq", "SQ の日（第2金曜・休みなら前の営業日）"),
                    ("sqw", "SQ の週の SQ より前の日"), ("pre", "連休の前の日"), ("post", "連休明けの日")):
        for s in (1, -1):
            out.append((f"K{key.upper()}{'L' if s > 0 else 'S'}", "K", {"kind": "cal", "key": key, "side": s,
                        "ja": f"{ja}の 9:00 に{side_ja[s]}"}))
    for t in PREV_MOVES:
        for ss in SIDESETS:
            for way in WAYS:
                out.append((f"PM{int(round(t * 1000)):02d}{ss[0]}{way[1]}", "P", {"kind": "prev", "thr": t, "set": ss, "way": way,
                            "ja": f"前の日の東京（9:00→14:59）{t * 100:.1f}%超・{SET_JA[ss]}・{WAY_JA[way]}に 9:00"}))
    for pos, ja in (("h", "高値の近く（上20%）"), ("l", "安値の近く（下20%）")):
        for way in WAYS:
            out.append((f"PC{pos.upper()}{way[1]}", "P", {"kind": "closepos", "pos": pos, "way": way,
                        "ja": f"前の日の引けが{ja}・{WAY_JA[way]}に 9:00"}))
    for rk, ja in (("n", f"狭い（その前20日の中央値の{RANGE_NARROW}倍より小さい）"), ("w", f"広い（{RANGE_WIDE}倍より大きい）")):
        for way in WAYS:
            out.append((f"PR{rk.upper()}{way[1]}", "P", {"kind": "range", "rk": rk, "way": way,
                        "ja": f"前の日の値幅が{ja}・最初の30分のレンジを抜けたら{WAY_JA[way]}に次の足"}))
    for n in STREAKS:
        for ud, ja in (("u", "上げ"), ("d", "下げ")):
            for way in WAYS:
                out.append((f"PS{n}{ud}{way[1]}", "P", {"kind": "streak", "n": n, "ud": ud, "way": way,
                            "ja": f"前の{n}日とも東京時間が{ja}・{WAY_JA[way]}に 9:00"}))
    for n in MAS:
        for dd in MA_DIST:
            for way in WAYS:
                out.append((f"TM{n:02d}D{int(dd * 100)}{way[1]}", "T", {"kind": "ma", "n": n, "dist": dd, "way": way,
                            "ja": f"9:00 の値が前の{n}日の終値の平均より {dd * 100:.0f}%超 上か下・{WAY_JA[way]}に 9:00"}))
    for n in HIGHS:
        for ss in SIDESETS:
            for way in WAYS:
                sj = {"both": "高値より上か安値より下", "up": "高値より上だけ", "down": "安値より下だけ"}[ss]
                out.append((f"TH{n}{ss[0]}{way[1]}", "T", {"kind": "hl", "n": n, "set": ss, "way": way,
                            "ja": f"9:00 の値が前の{n}日の東京時間の{sj}・{WAY_JA[way]}に 9:00"}))
    for key, _, thrs, unit in MKT:
        for t in thrs:
            for ss in SIDESETS:
                for way in WAYS:
                    tj = f"{t * 100:.1f}%" if unit == "pct" else f"{t:.2f}ポイント"
                    out.append((f"U{key[0]}{int(round(t * 100)):02d}{ss[0]}{way[1]}", "U", {"kind": "mkt", "key": key, "thr": t, "set": ss,
                                "way": way, "ja": f"前の取引日の{MKT_JA[key]}の動き {tj}超・{SET_JA[ss]}・{WAY_JA[way]}（上げ＝買い）に 9:00"}))
    return out


RULES = entry_rules()
CANDS = [(r[0], e[0]) for r in RULES for e in EXITS]
RULE_JA = {r[0]: r[2]["ja"] for r in RULES}


# ════════════════════ 暦 ════════════════════

def calendar_info(tse):
    """東証の日の並び → {日付: {"wd0".."wd4","mf","ml","sq","sqw","pre","post": bool}}（暦だけで決まる＝値段は見ない）"""
    tl = sorted(tse)
    ts = set(tl)
    months = {}
    for d in tl:
        months.setdefault((d.year, d.month), []).append(d)
    sq_of = {}
    for (y, m), days in months.items():
        first = dt.date(y, m, 1)
        fri = first + dt.timedelta((4 - first.weekday()) % 7) + dt.timedelta(7)       # 第2金曜
        cands = [d for d in days if d <= fri]
        sq_of[(y, m)] = None if fri > tl[-1] else (fri if fri in ts else (cands[-1] if cands else None))   # 並びの外の SQ は決めない
    out = {}
    for i, d in enumerate(tl):
        md = months[(d.year, d.month)]
        k = md.index(d)
        sq = sq_of[(d.year, d.month)]
        nxt = tl[i + 1] if i + 1 < len(tl) else None
        prv = tl[i - 1] if i > 0 else None
        x = {f"wd{w}": d.weekday() == w for w in range(5)}
        x.update(mf=k < 3, ml=k >= len(md) - 3, sq=d == sq,
                 sqw=sq is not None and d < sq and d.isocalendar()[:2] == sq.isocalendar()[:2],
                 pre=nxt is not None and (nxt - d).days > (3 if d.weekday() == 4 else 1),
                 post=prv is not None and (d - prv).days > (3 if d.weekday() == 0 else 1))
        out[d] = x
    return out


# ════════════════════ ほかの市場 ════════════════════

def fetch_mkt(fetch=None):
    import pandas as pd
    if fetch is None:
        import pillar_lab as P
        fetch = P.fetch
    out = {}
    for key, tk, _, _ in MKT:
        df = fetch(tk, "1d", start=MKT_START)
        if df is None or not len(df):
            raise RuntimeError(f"{tk} の日足を取れない")
        out[key] = sorted((x.date(), float(cv)) for x, cv in zip(pd.to_datetime(df.index), df["Close"]) if cv == cv)
    return out


def last_changes(dates, rows, unit):
    """東京の日ごとに、その日より前の最後の日の終値の変化（pct＝割合・diff＝差）。MAX_AGE 日より古い・無いなら None"""
    rows = sorted(rows)
    mv = [(d1, (c1 - c0) / c0 if unit == "pct" else c1 - c0) for (d0, c0), (d1, c1) in zip(rows, rows[1:])]
    ds = [m[0] for m in mv]
    out = []
    for d in dates:
        i = bisect.bisect_left(ds, d) - 1
        out.append(None if i < 0 or (d - ds[i]).days > MAX_AGE else float(mv[i][1]))
    return out


def mkt_problem(raw, xs):
    for key, _, _, _ in MKT:
        rows = raw.get(key) or []
        if len(rows) < 200:
            return f"{key} の日足が {len(rows)} 日しか無い"
        cl = np.array([c for _, c in rows], float)
        med = float(np.median(cl))
        lo, hi = MKT_OK[key]
        if not (lo <= med <= hi):
            return f"{key} の終値の中央値 {med:,.2f} が {lo:,.1f}〜{hi:,.1f} の外"
        if np.min(cl) <= 0:
            return f"{key} に 0 以下の終値がある"
        jump = float(np.max(np.abs(np.diff(np.log(cl)))))
        if jump > MAX_JUMP:
            return f"{key} の終値が前の日から {math.exp(jump):.1f}倍 飛んだ日がある（桁の取り違えの疑い）"
        miss = sum(1 for x in xs if x["mkt"].get(key) is None) / max(len(xs), 1)
        if miss > MAX_MKT_MISS:
            return f"{key} の前の晩の値が無い日が {miss:.1%}（{MAX_MKT_MISS:.0%} より多い）"
    return None


# ════════════════════ その日の材料 ════════════════════

def day_shape(B, k):
    """1日の 9:00 の始値・14:59 の終値・高値・安値"""
    o, h, lo, c = B["o"][k], B["h"][k], B["l"][k], B["c"][k]
    return float(o[0]), float(c[-1]), float(np.max(h)), float(np.min(lo))


def contexts(B, use, tse, mk_raw):
    """数える日ごとの材料（その日の 9:00 より前に分かることだけ）。前の日の形・トレンドは、前の数える日の値段だけで決める"""
    dates = [N.to_date(B["dates"][k]) for k in use]
    cal = calendar_info(tse)
    tl = sorted(tse)
    pos = {d: i for i, d in enumerate(dates)}
    shapes = [day_shape(B, k) for k in use]
    mv = [(cl / op - 1) for op, cl, _, _ in shapes]
    rng = [((hi - lw) / op if op else None) for op, _, hi, lw in shapes]
    mk = {key: last_changes(dates, mk_raw.get(key) or [], unit) for key, _, _, unit in MKT}
    out = []
    for di, k in enumerate(use):
        d = dates[di]
        x = {"cal": cal.get(d, {}), "mkt": {key: mk[key][di] for key in mk}}
        i = bisect.bisect_left(tl, d)
        prev_days = [tl[i - m] for m in (1, 2, 3) if i - m >= 0]
        pp = [pos.get(p) for p in prev_days]                 # 1つ前・2つ前・3つ前の東証の日（数える日でなければ None）
        if pp and pp[0] is not None:
            p0 = pp[0]
            op, cl, hi, lw = shapes[p0]
            x["prev"] = mv[p0]
            x["closepos"] = (cl - lw) / (hi - lw) if hi > lw + EPS else None
            if p0 >= RANGE_LOOK:
                med = float(np.median(rng[p0 - RANGE_LOOK:p0]))
                x["range"] = rng[p0] / med if med > 0 else None
            for n in STREAKS:
                if len(pp) >= n and all(q is not None for q in pp[:n]):
                    ss = {int(np.sign(mv[q])) for q in pp[:n]}
                    x[f"streak{n}"] = ss.pop() if len(ss) == 1 else 0
        j0 = N.next_live(B["h"][k], B["l"][k], B["v"][k])[0]
        open0 = float(B["o"][k][min(j0, len(B["o"][k]) - 1)])
        for n in MAS:
            if di >= n:
                x[f"ma{n}"] = open0 / float(np.mean([shapes[q][1] for q in range(di - n, di)])) - 1
        for n in HIGHS:
            if di >= n:
                hh = max(shapes[q][2] for q in range(di - n, di))
                ll = min(shapes[q][3] for q in range(di - n, di))
                x[f"hl{n}"] = 1 if open0 > hh + EPS else (-1 if open0 < ll - EPS else 0)
        out.append(x)
    return dates, out


def _way(sig, way):
    return sig if way == "follow" else -sig


def day_entries(o, h, lo, c, v, x):
    """1日の入口ごとの (入る足, 向き)。入らない入口は入れない"""
    NL = N.next_live(h, lo, v)
    n = len(o)
    j0 = NL[0]
    out = {}
    for name, fam, r in RULES:
        k, j, s = r["kind"], j0, 0
        if k == "cal":
            s = r["side"] if x["cal"].get(r["key"]) else 0
        elif k == "prev":
            s = E._dir(x.get("prev"), r["thr"], r["set"], r["way"])
        elif k == "closepos":
            cp = x.get("closepos")
            if cp is not None:
                sig = 1 if (r["pos"] == "h" and cp >= 1 - CLOSE_POS) else (-1 if (r["pos"] == "l" and cp <= CLOSE_POS) else 0)
                s = _way(sig, r["way"])
        elif k == "range":
            rr = x.get("range")
            if rr is not None and ((r["rk"] == "n" and rr < RANGE_NARROW) or (r["rk"] == "w" and rr > RANGE_WIDE)):
                hi, lw = float(np.max(h[:OR_BREAK])), float(np.min(lo[:OR_BREAK]))
                j = None
                for t in range(OR_BREAK, LAST_ENTRY):
                    if c[t] > hi + EPS or c[t] < lw - EPS:
                        j, s = (NL[t + 1] if t + 1 < n else n), _way(1 if c[t] > hi + EPS else -1, r["way"])
                        break
        elif k == "streak":
            st = x.get(f"streak{r['n']}")
            if st:
                want = 1 if r["ud"] == "u" else -1
                s = _way(want, r["way"]) if st == want else 0
        elif k == "ma":
            m = x.get(f"ma{r['n']}")
            if m is not None and abs(m) > r["dist"] and m != 0:
                s = _way(1 if m > 0 else -1, r["way"])
        elif k == "hl":
            sig = x.get(f"hl{r['n']}") or 0
            if (r["set"] == "up" and sig < 0) or (r["set"] == "down" and sig > 0):
                sig = 0
            s = _way(sig, r["way"]) if sig else 0
        elif k == "mkt":
            s = E._dir(x["mkt"].get(r["key"]), r["thr"], r["set"], r["way"])
        if j is not None and s != 0 and j <= LAST_ENTRY and j < n:
            out[name] = (int(j), int(s))
    return out


def ctx_sha(xs):
    """材料の並びの指紋（Yahoo の値が後から変わって入口が変わったら run で止めるため）"""
    rows = []
    for x in xs:
        row = [sorted(kk for kk, vv in x["cal"].items() if vv)]
        for key, _, thrs, _ in MKT:
            v = x["mkt"].get(key)
            row.append(None if v is None else [int(np.sign(v))] + [int(abs(v) > t) for t in thrs])
        rows.append(row)
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


# ════════════════════ 数える ════════════════════

def simulate(B, use, xs):
    nd = len(use)
    R = {cid: {"j": np.full(nd, -1), "x": np.full(nd, -1), "side": np.zeros(nd, int), "p": np.zeros(nd),
               "kind": np.full(nd, -1), "e": np.zeros(nd)} for cid in CANDS}
    for di, k in enumerate(use):
        o, h, lo, c, v = B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]
        cache = {}
        for name, (j, s) in day_entries(o, h, lo, c, v, xs[di]).items():
            if (j, s) not in cache:
                cache[(j, s)] = E.exit_all(o, h, lo, c, j, s)
            for (en, _, _), (xx, p, kind) in zip(EXITS, cache[(j, s)]):
                r = R[(name, en)]
                r["j"][di], r["x"][di], r["side"][di], r["p"][di], r["kind"][di], r["e"][di] = j, xx, s, p, kind, o[j]
    return R


def search(R, dates):
    """探す期間だけで数える（NR5 と同じ決まり）→ (候補ごとの記録, 選んだ入口の並び)"""
    d = np.array(dates)
    ms, m1, m2 = d < SPLIT, d < HALF, (d >= HALF) & (d < SPLIT)
    rows = {}
    for cid in CANDS:
        s, h1, h2 = E.stat(R[cid], ms), E.stat(R[cid], m1), E.stat(R[cid], m2)
        rows[cid] = {"s": s, "h1": h1, "h2": h2, "ok": E.eligible(s, h1, h2)}
    best = {}
    for (name, en), x in rows.items():
        if x["ok"] and (name not in best or x["s"]["t"] > rows[(name, best[name])]["s"]["t"]):
            best[name] = en
    ranked = sorted(best.items(), key=lambda kv: (-rows[(kv[0], kv[1])]["s"]["t"], kv[0]))
    return rows, ranked[:TOP]


def audit_rows(B, use, picks, R):
    rows = []
    for name, en in picks:
        r = R[(name, en)]
        sl = dict((e[0], e[2]) for e in EXITS)[en]
        for di in np.nonzero(r["side"] != 0)[0]:
            d = N.to_date(B["dates"][use[di]])
            j, xx, s, p, kind, e = int(r["j"][di]), int(r["x"][di]), int(r["side"][di]), float(r["p"][di]), int(r["kind"][di]), float(r["e"][di])
            t0 = dt.datetime(d.year, d.month, d.day, 9, 0)
            ent = (t0 + dt.timedelta(minutes=j)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
            ext = (t0 + dt.timedelta(minutes=xx + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
            gross, cost = round(p / e * 100, 6), round(COST / e * 100, 6)
            row = {"study": CID, "market": "index", "symbol": f"JPN225-{name}-{en}", "side": s, "signal_time": ent,
                   "entry_time": ent, "exit_time": ext, "entry_price": e, "exit_price": round(e + s * p, 3),
                   "unit": "pct", "gross": gross, "cost": cost, "net": round(gross - cost, 6),
                   "exit_reason": ("TP", "SL", "END")[kind], "period": "探す" if d < SPLIT else "確かめる"}
            if sl:                                 # 損切りの無い出口（E0）は損切りの値と R を書かない（NR5 追記①と同じ）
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


def counts(R, dates, xs):
    d = np.array(dates)
    ms, mc = d < SPLIT, d >= SPLIT
    per_rule = {}
    for name, _, _ in RULES:
        r = R[(name, "E0")]
        per_rule[name] = {"search": int(((r["side"] != 0) & ms).sum()), "confirm": int(((r["side"] != 0) & mc).sum())}
    a2 = 0
    for cid in CANDS:
        r = R[cid]
        sl = dict((e[0], e[2]) for e in EXITS)[cid[1]]
        if sl:
            m = (r["side"] != 0) & (r["kind"] == N.SL_K)
            a2 += int(np.sum((r["p"][m] - COST) / (r["e"][m] * sl) < -E.A2_K))
    return {"days_search": int(ms.sum()), "days_confirm": int(mc.sum()), "rules": len(RULES), "candidates": len(CANDS),
            "per_rule": per_rule, "few_rules": sorted(n for n, v in per_rule.items() if v["search"] < MIN_N), "a2_shape": a2,
            "mkt_missing": {key: int(sum(1 for x in xs if x["mkt"].get(key) is None)) for key, _, _, _ in MKT},
            "no_prev": int(sum(1 for x in xs if "prev" not in x))}


def evaluate(mode, B, tse, mk_raw, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print, chart=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("verdicts"):
        raise SystemExit("🚨 もう判定した（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回あたりの費用後の損益率（％・入った値に対して）。表には円（日経225 の点）も並べる",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）＋ Yahoo の ^SOX・^VIX・^TNX・^HSI の日足（終値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{N.FIRST}〜{N.LAST} の東証の日・日本時間 9:00〜14:59 の1分足。探す＝{SPLIT} より前・確かめる＝{SPLIT} から",
            "titles": {"Q1": "日経225（CFD の1分足）の東京時間に1日1回まで入る入口 152通り（暦・前の日の東京の形・トレンドの位置・"
                             "前の晩のほかの市場）× 出口 6通りを 2021〜2024年で選び、上位5つの入口を 2025〜2026年で1回だけ確かめる（費用 6円／回）"}}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    dates, xs = contexts(B, use, tse, mk_raw)
    bad = mkt_problem(mk_raw, xs)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    base["ctx_sha"] = ctx_sha(xs)[:12]
    if mode == "check":
        R = simulate(B, use, xs)
        base.update(stage="checked", counts=N.counts_of(B, use, info), search_counts=counts(R, dates, xs))
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if prev.get("ctx_sha") != base["ctx_sha"]:
        raise SystemExit("🚨 材料（暦・前の晩のほかの市場）の並びが check のときと違う（Yahoo の値が変わった）＝check からやり直す")
    base["counts"] = N.counts_of(B, use, info)
    if info["missing_ratio"] is not None and info["missing_ratio"] > N.MAX_MISSING:
        base.update(stage="stopped_data", note=f"足りない日が {info['missing_ratio']:.1%}＞{N.MAX_MISSING:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    R = simulate(B, use, xs)
    rows, picks = search(R, dates)
    pv = [x["s"]["p"] if x["s"]["p"] is not None else 1.0 for x in rows.values()]
    res = {"search": {f"{a}-{b}": E.compact(x) for (a, b), x in rows.items()}, "picks": [f"{a}-{b}" for a, b in picks],
           "bh": E.bh_count(pv), "eligible": int(sum(x["ok"] for x in rows.values())),
           "eligible_rules": len({a for (a, b), x in rows.items() if x["ok"]})}
    res["confirm"] = E.confirm(R, dates, picks) if picks else []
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
    if chart:                                      # 図用の日ごとの数字は点検を通ったあとだけ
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
    frac = lambda v: None if v is None else v / 100.0          # 検証済みリストは割合（0.01＝1％）で読む
    return {"status": "plus" if ok else "stop", "decided_on": today, "n": int(s["n"]), "mean": frac(s["mean"]), "lo": frac(b["lo"]),
            "hi": frac(b["hi"]),
            "reason": f"{head}（{len(CANDS)}通りから探す期間の条件を満たしたのは入口 {res['eligible_rules']}・選んだ{len(conf)}つ・"
                      f"いちばん良い {b['rule']}-{b['exit']}＝{RULE_JA[b['rule']]}・{EXIT_JA[b['exit']]}：確かめる期間 {s['n']}回 "
                      f"費用後 {E._f(s['yen'])}円／回（{E._f(s['mean'], 3)}%・98％の幅 {E._f(b['lo'], 3)}〜{E._f(b['hi'], 3)}%）・費用 {COST:g}円／回・1回だけ）"}


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def render_md(d):
    _f, _pc = E._f, E._pc
    L = [f"# {CID} 日経225の勝てる入口をほかの材料で総当たり（暦・前の日の東京の形・トレンドの位置・前の晩のほかの市場）", "",
         f"更新: {d['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「NR6」・道具の指紋 `{d['code_sha256'][:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"決まり：東京時間 9:00〜14:59 に1日1回まで。入口 {len(RULES)}通り × 出口 {len(EXITS)}通り＝{len(CANDS)}通り。"
         f"選び方・確かめ方・費用（6円／回）・出口は NR5 と同じ（探す 2021〜2024・確かめる 2025〜2026・上位{TOP}つ・片側 p < 0.05÷{TOP}）。", ""]
    c = d.get("counts") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}＝{_pc(c.get('missing_ratio'), 2)}）", ""]
    sc = d.get("search_counts")
    if sc:
        L += [f"- 探す期間 {sc['days_search']}日・確かめる期間 {sc['days_confirm']}日・入口 {sc['rules']}・候補 {sc['candidates']}・"
              f"前の東証の日が数える日でない日 {sc['no_prev']}・前の晩の値が無い日 {sc['mkt_missing']}・A2 の形（4R より悪い）{sc['a2_shape']}",
              f"- 探す期間の回数が {MIN_N}回に届かない入口 {len(sc['few_rules'])}：{'・'.join(sc['few_rules']) or 'なし'}", "",
              "| 入口 | 中身 | 探す期間の回数 | 確かめる期間の回数 |", "|---|---|---:|---:|"]
        for name, v in sc["per_rule"].items():
            L.append(f"| {name} | {RULE_JA[name]} | {v['search']} | {v['confirm']} |")
        L += ["", "（check＝件数だけ。損益は run で1回だけ数える）"]
    if d.get("stage") in ("stopped_data", "audit_stopped"):
        L += [f"## 止まった：{d.get('note')}"]
    if d.get("stage") == "done":
        res = d["result"]
        L += ["## 判定（1回だけ）", "", f"- **Q1**：{d['verdicts']['Q1']['reason']}",
              f"- 点検の指紋 `{d.get('audit_fingerprint')}`・点検の印 {d.get('audit_flags')}", "",
              "## 探す期間（2021〜2024）", "",
              f"- 条件を満たした候補 {res['eligible']}（入口 {res['eligible_rules']}）。{len(CANDS)}通りの p で偶然を超えた数（ベンヤミニ・ホッホベルク q=0.05・読むだけ）＝**{res['bh']}**",
              "", "**t の大きい順の上位30（条件を満たさないものも並べる）**", "",
              "| 候補 | 入口 | 出口 | 回数 | 費用後（円） | 費用後（%） | t | 前半 | 後半 | 勝ち | 条件 |", "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
        S = res["search"]
        top = sorted(S.items(), key=lambda kv: -(kv[1]["t"] if kv[1]["t"] is not None else -1e9))[:30]
        for cid, x in top:
            name, en = cid.split("-")
            L.append(f"| {cid} | {RULE_JA[name]} | {EXIT_JA[en]} | {x['n']} | {_f(x['yen'])} | {_f(x['mean'], 3)} | {_f(x['t'], 2)} "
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
                s, ys = x["s"], x["years"]
                pv = "—" if s["p"] is None else f"{s['p']:.4f}"
                L.append(f"| {x['rule']}-{x['exit']} | {RULE_JA[x['rule']]} | {EXIT_JA[x['exit']]} | {s['n']} | {_f(s['yen'])} | {_f(s['mean'], 3)} "
                         f"| {_f(x['lo'], 3)}〜{_f(x['hi'], 3)} | {pv} "
                         f"| {_f(ys.get('2025', {}).get('yen'))} | {_f(ys.get('2026', {}).get('yen'))} | {_f(x['cost0']['yen'])} | {_f(x['cost11']['yen'])} | {x['verdict']} |")
        else:
            L.append("（探す期間で条件を満たした入口が無いので、確かめる期間は数えていない）")
        L += ["", "## 注意", "",
              "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。前の晩の値は Yahoo の日足の終値",
              "- 1分の中の動きの順は分からない＝同じ足で利確と損切りの両方に届いたら損切り（悪いほう）",
              f"- 探す期間で {len(CANDS)}通りを見比べたので、上位は偶然の当たりを含みやすい。だから確かめる期間で、選んだ{TOP}つだけを 0.05÷{TOP} で確かめた",
              "- 確かめる期間（2025〜2026）は NR1〜NR5 で一部の数字（いつも買い・いつも売り・NR5 の5つ）をもう見ている。この材料の数字は見ていない",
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
    d = evaluate(a.mode, B, N.tse_days(), fetch_mkt(), waivers=w, log=lambda s: print(s, flush=True),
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
    sys.exit(main(sys.argv[1:]))
