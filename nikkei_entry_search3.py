# -*- coding: utf-8 -*-
"""NR7 日経225の「勝てる入口」を、NR5・NR6 で使っていない材料で総当たり（日本の暦・前場と後場の形・前の日の値幅と今朝の位置・相場の荒さ）。
2021〜2024年で選び、2025〜2026年で1回だけ確かめる・1日1回まで・東京時間・1分足。

2026-12-10 登録・オーナー「他の勝てる入り口のパターンも探してください」（NR6 の続き）。PILLAR_PREREG.md「NR7」。
入口 84通り × 出口 6通り（NR5 と同じ）＝504通り。探し方・費用・出口・1回の取引の決まりは NR5 と同じ（NR5 の関数を呼ぶ）。
**確かめる期間（2025〜2026）を使うのは NR5・NR6 に続いて3回目**＝NR5〜NR7 の 15回の確かめを1つの家族とみて、関門を
片側 p < 0.05÷15（約 0.0033）に厳しくする（NR5・NR6 は 0.05÷5）。道具の指紋は4つのファイルを合わせて取る。
NR5・NR6 で使った材料（時刻と向き・朝の窓・寄りのレンジ・前の晩のダウ／ナスダック／ドル円・直近の勢い・曜日／月初月末／SQ／連休・
前の日の動きと引けの位置と値幅・続けて上げ下げ・移動平均と高値安値・SOX／VIX の変化／米金利／香港）と、R10 の昼休みの窓は入れない。
⚠️ 出力（nikkei-entry-search3.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-entry-search3.yml から・手動）:
  python nikkei_entry_search3.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_entry_search3.py run --bars nkr-bars [--waive A6=理由]   1回だけ（同じ道具・同じ材料の並びの check のあと）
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
OUT_JSON, OUT_MD = "nikkei-entry-search3.json", "nikkei-entry-search3.md"
CODE_FILES = ("nikkei_entry_search3.py",) + E.CODE_FILES

CID = "NR7"
SPLIT, HALF = E.SPLIT, E.HALF                      # NR5 と同じ（探す 2021〜2024・前半 2021〜22・後半 2023〜24／確かめる 2025〜2026）
COST, MIN_N, MIN_N_CONF, TOP = E.COST, E.MIN_N, E.MIN_N_CONF, E.TOP
FAMILY_TESTS = 15                                  # NR5・NR6・NR7 の確かめの数（5つずつ）＝同じ確かめる期間で
ALPHA_CONF = 0.05 / FAMILY_TESTS                   # 片側の関門（約 0.0033）＝NR5・NR6 の 0.01 より厳しい
Z_CONF = 2.7131                                    # 片側 0.0033 ＝ 両側 99.3% の幅
EXITS, EXIT_JA = E.EXITS, E.EXIT_JA
LAST_ENTRY, EPS = E.LAST_ENTRY, N.EPS
SIDESETS, WAYS, SET_JA, WAY_JA = E.SIDESETS, E.WAYS, E.SET_JA, E.WAY_JA
GOTOBI = (5, 10, 15, 20, 25)                       # ＋月末
EARN = (((1, 25), (2, 14)), ((4, 25), (5, 15)), ((7, 25), (8, 14)), ((10, 25), (11, 14)))   # 決算発表が集まる時期（両端を含む）
WINTER = (11, 12, 1, 2, 3, 4)
FIX_BAR = 60                                       # 10:00（9:55 の仲値のあと）
MORNING_END, AFTERNOON = 150, 210                  # 前場＝9:00〜11:29 の足（11:29 の終値まで）・後場の寄り＝12:30
SOFAR = 300                                        # 14:00
MOVES = (0.0, 0.005, 0.01)                         # 前場の動き・14時までの動き
DAYPOS = 0.2                                       # 値幅の上下 20％
MB_LOOK, MB_NARROW = 20, 0.7                       # 前場の値幅 ÷ 前の20の数える日の前場の値幅の中央値
FIRSTS = (5, 10)                                   # 最初の5分・10分
FIRST_MOVES = (0.0, 0.002)
VOL_SHORT, VOL_LONG, VOL_CALM, VOL_STORM = 5, 60, 0.7, 1.3
VIX_RULES = (("15", "15以下", lambda v: v <= 15.0), ("LO", "20より下", lambda v: v < 20.0),
             ("HI", "20以上", lambda v: v >= 20.0), ("25", "25以上", lambda v: v >= 25.0))
VIX_TK, VIX_OK, VIX_START = "^VIX", (8.0, 60.0), "2020-11-01"
MAX_AGE, MAX_VIX_MISS = E.MAX_AGE, 0.02
MAX_JUMP = math.log(3.0)
FAMILY_JA = {"J": "日本の暦", "M": "前場・後場と1日の途中の形", "G": "前の日の値幅と今朝の位置", "V": "相場の荒さ"}
OVERLAP = {"GOuo": "NR5F", "GObo": "NR5F"}         # ✅ でも新しい前向きは足さない形（前の晩の NY の上げ→翌朝売りと重なる）
PASS, FAIL_P, FAIL_N, FAIL_NEG = E.PASS, E.FAIL_P, E.FAIL_N, E.FAIL_NEG


# ════════════════════ 入口の一覧 ════════════════════

def entry_rules():
    """→ [(入口の名前, 家族, 中身)]（84通り）"""
    out = []
    sj = {1: "買い", -1: "売り"}
    sl = lambda s: "L" if s > 0 else "S"
    for t, tj in ((0, "9:00"), (FIX_BAR, "10:00（9:55 の仲値のあと）")):
        for s in (1, -1):
            out.append((f"JG{1 if t else 0}{sl(s)}", "J", {"kind": "cal", "key": "gotobi", "t": t, "side": s,
                        "ja": f"五十日（5・10・15・20・25日と月末。休みなら前の営業日）の {tj} に{sj[s]}"}))
    for key, nm, ja in (("earn", "E", "決算発表が集まる時期（1/25〜2/14・4/25〜5/15・7/25〜8/14・10/25〜11/14）"),
                        ("winter", "W", "11〜4月（冬の半年）"), ("summer", "S", "5〜10月（夏の半年）")):
        for s in (1, -1):
            out.append((f"J{nm}{sl(s)}", "J", {"kind": "cal", "key": key, "t": 0, "side": s, "ja": f"{ja}の 9:00 に{sj[s]}"}))
    for kind, nm, ja, at in (("morning", "MA", "前場（9:00→11:29）の動き", "12:30（後場の寄り）"),
                             ("sofar", "MD", "9:00→13:59 の動き", "14:00")):
        for t in MOVES:
            for ss in SIDESETS:
                for way in WAYS:
                    out.append((f"{nm}{int(round(t * 1000)):02d}{ss[0]}{way[1]}", "M", {"kind": kind, "thr": t, "set": ss, "way": way,
                                "ja": f"{ja} {t * 100:.1f}%超・{SET_JA[ss]}・{WAY_JA[way]}に {at}"}))
    for pos, ja in (("h", "上20%（高値の近く）"), ("l", "下20%（安値の近く）")):
        for way in WAYS:
            out.append((f"MP{pos.upper()}{way[1]}", "M", {"kind": "daypos", "pos": pos, "way": way,
                        "ja": f"13:59 の終値がその日のここまでの値幅の{ja}・{WAY_JA[way]}（高値の近く＝買い）に 14:00"}))
    for v, ja in (("a", ""), ("n", f"前場の値幅が前の{MB_LOOK}日の中央値の{MB_NARROW}倍より狭い日だけ・")):
        for way in WAYS:
            out.append((f"MB{v.upper()}{way[1]}", "M", {"kind": "mbreak", "narrow": v == "n", "way": way,
                        "ja": f"{ja}12:30 からの足の終値が前場の高値・安値を初めて抜けたら{WAY_JA[way]}に次の足"}))
    for m in FIRSTS:
        for t in FIRST_MOVES:
            for way in WAYS:
                out.append((f"MF{m:02d}{int(round(t * 1000))}{way[1]}", "M", {"kind": "first", "m": m, "thr": t, "way": way,
                            "ja": f"最初の{m}分（9:00→9:{m - 1:02d} の終値）の動き {t * 100:.1f}%超へ{WAY_JA[way]}に 9:{m:02d}"}))
    for ss in SIDESETS:
        for way in WAYS:
            sjx = {"both": "高値より上か安値より下", "up": "高値より上だけ", "down": "安値より下だけ"}[ss]
            out.append((f"GO{ss[0]}{way[1]}", "G", {"kind": "gapr", "set": ss, "way": way,
                        "ja": f"9:00 の始値が前の日の東京時間の{sjx}・{WAY_JA[way]}（上＝買い）に 9:00"}))
    for way in WAYS:
        out.append((f"GP{way[1]}", "G", {"kind": "gpos", "way": way,
                    "ja": f"9:00 の始値が前の日の値幅の中の上20%か下20%・{WAY_JA[way]}（上＝買い）に 9:00"}))
    for way in WAYS:
        out.append((f"GB{way[1]}", "G", {"kind": "pbreak", "way": way,
                    "ja": f"9:00 の始値が前の日の値幅の中の日に、終値が前の日の高値・安値を初めて抜けたら{WAY_JA[way]}に次の足"}))
    for vk, ja in (("C", f"直近{VOL_SHORT}日の値幅の平均が前の{VOL_LONG}日の平均の{VOL_CALM}倍より小さい（落ち着き）"),
                   ("S", f"直近{VOL_SHORT}日の値幅の平均が前の{VOL_LONG}日の平均の{VOL_STORM}倍より大きい（荒れ）")):
        for s in (1, -1):
            out.append((f"VR{vk}{sl(s)}", "V", {"kind": "volr", "vk": vk, "side": s, "ja": f"{ja}日の 9:00 に{sj[s]}"}))
    for vk, ja, _ in VIX_RULES:
        for s in (1, -1):
            out.append((f"VX{vk}{sl(s)}", "V", {"kind": "vix", "vk": vk, "side": s,
                        "ja": f"VIX（前の取引日の終値）が{ja}の日の 9:00 に{sj[s]}"}))
    return out


RULES = entry_rules()
CANDS = [(r[0], e[0]) for r in RULES for e in EXITS]
RULE_JA = {r[0]: r[2]["ja"] for r in RULES}
VIX_TEST = {vk: f for vk, _, f in VIX_RULES}


# ════════════════════ 暦 ════════════════════

def month_end(y, m):
    return dt.date(y + m // 12, m % 12 + 1, 1) - dt.timedelta(1)


def calendar_info(tse):
    """東証の日の並び → {日付: {"gotobi","earn","winter","summer": bool}}（暦だけで決まる＝値段は見ない）。
    五十日＝5・10・15・20・25日（休みなら前の東証の日・前の月になることもある）と月末の東証の日。並びの外の日は決めない"""
    tl = sorted(tse)
    first, last = tl[0], tl[-1]
    got = set()
    for y, m in sorted({(d.year, d.month) for d in tl}):
        for t in GOTOBI:
            day = dt.date(y, m, t)
            if first <= day <= last:
                got.add(tl[bisect.bisect_right(tl, day) - 1])
        if month_end(y, m) <= last:
            got.add(max(d for d in tl if (d.year, d.month) == (y, m)))
    out = {}
    for d in tl:
        md = (d.month, d.day)
        out[d] = {"gotobi": d in got, "earn": any(a <= md <= b for a, b in EARN),
                  "winter": d.month in WINTER, "summer": d.month not in WINTER}
    return out


# ════════════════════ VIX ════════════════════

def fetch_vix(fetch=None):
    import pandas as pd
    if fetch is None:
        import pillar_lab as P
        fetch = P.fetch
    df = fetch(VIX_TK, "1d", start=VIX_START)
    if df is None or not len(df):
        raise RuntimeError(f"{VIX_TK} の日足を取れない")
    return sorted((x.date(), float(cv)) for x, cv in zip(pd.to_datetime(df.index), df["Close"]) if cv == cv)


def last_levels(dates, rows):
    """東京の日ごとに、その日より前の最後の日の終値。MAX_AGE 日より古い・無いなら None"""
    rows = sorted(rows)
    ds = [r[0] for r in rows]
    out = []
    for d in dates:
        i = bisect.bisect_left(ds, d) - 1
        out.append(None if i < 0 or (d - ds[i]).days > MAX_AGE else float(rows[i][1]))
    return out


def vix_problem(rows, xs):
    if len(rows) < 200:
        return f"VIX の日足が {len(rows)} 日しか無い"
    cl = np.array([c for _, c in rows], float)
    med = float(np.median(cl))
    if not (VIX_OK[0] <= med <= VIX_OK[1]):
        return f"VIX の終値の中央値 {med:,.2f} が {VIX_OK[0]:g}〜{VIX_OK[1]:g} の外"
    if np.min(cl) <= 0:
        return "VIX に 0 以下の終値がある"
    jump = float(np.max(np.abs(np.diff(np.log(cl)))))
    if jump > MAX_JUMP:
        return f"VIX の終値が前の日から {math.exp(jump):.1f}倍 飛んだ日がある（桁の取り違えの疑い）"
    miss = sum(1 for x in xs if x.get("vix") is None) / max(len(xs), 1)
    if miss > MAX_VIX_MISS:
        return f"VIX の前の晩の値が無い日が {miss:.1%}（{MAX_VIX_MISS:.0%} より多い）"
    return None


# ════════════════════ その日の材料 ════════════════════

def live_mask(h, lo, v):
    return (np.asarray(v) > 0) | (np.asarray(h) > np.asarray(lo) + EPS)


def day_shape(B, k):
    """1日の (始値＝最初に動いた足の始値, 14:59 の終値, 動いた足の高値, 安値, 前場の高値, 前場の安値)"""
    o, h, lo, c, v = B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]
    lv = live_mask(h, lo, v)
    j0 = N.next_live(h, lo, v)[0]
    if not lv.any() or j0 >= len(o):
        return None
    mm = lv & (np.arange(len(o)) < MORNING_END)
    mh, ml = (float(np.max(h[mm])), float(np.min(lo[mm]))) if mm.any() else (None, None)
    return float(o[j0]), float(c[-1]), float(np.max(h[lv])), float(np.min(lo[lv])), mh, ml


def contexts(B, use, tse, vix_rows):
    """数える日ごとの材料（その日の 9:00 より前に分かることだけ）。前の日の値幅は前の東証の日が数える日のときだけ"""
    dates = [N.to_date(B["dates"][k]) for k in use]
    cal = calendar_info(tse)
    tl = sorted(tse)
    pos = {d: i for i, d in enumerate(dates)}
    shapes = [day_shape(B, k) for k in use]
    rng = [((s[2] - s[3]) / s[0]) if s else None for s in shapes]
    mrng = [((s[4] - s[5]) / s[0]) if s and s[4] is not None else None for s in shapes]
    vix = last_levels(dates, vix_rows)
    out = []
    for di, d in enumerate(dates):
        x = {"cal": cal.get(d, {}), "vix": vix[di]}
        i = bisect.bisect_left(tl, d)
        p0 = pos.get(tl[i - 1]) if i >= 1 else None
        if p0 is not None and shapes[p0]:
            x["phi"], x["plo"] = shapes[p0][2], shapes[p0][3]
        if di >= VOL_LONG and all(r is not None for r in rng[di - VOL_LONG:di]):
            lg = float(np.mean(rng[di - VOL_LONG:di]))
            x["volr"] = float(np.mean(rng[di - VOL_SHORT:di])) / lg if lg > 0 else None
        if di >= MB_LOOK and all(r is not None for r in mrng[di - MB_LOOK:di]):
            x["mr_med"] = float(np.median(mrng[di - MB_LOOK:di]))
        out.append(x)
    return dates, out


def _way(sig, way):
    return sig if way == "follow" else -sig


def day_entries(o, h, lo, c, v, x):
    """1日の入口ごとの (入る足, 向き)。入らない入口は入れない。足の番号は 9:00＝0"""
    NL = N.next_live(h, lo, v)
    n = len(o)
    j0 = NL[0]
    if j0 >= n:
        return {}
    at = lambda t: NL[t] if t < n else n
    op = float(o[j0])
    lv = live_mask(h, lo, v)
    idx = np.arange(n)
    mm = lv & (idx < MORNING_END)
    sm = lv & (idx < SOFAR)
    phi, plo = x.get("phi"), x.get("plo")
    inside = phi is not None and phi > plo + EPS and plo - EPS <= op <= phi + EPS
    out = {}
    for name, fam, r in RULES:
        k, j, s = r["kind"], j0, 0
        if k == "cal":
            j, s = at(r["t"]), (r["side"] if x["cal"].get(r["key"]) else 0)
        elif k == "morning":
            if j0 < MORNING_END:
                j, s = at(AFTERNOON), E._dir(float(c[MORNING_END - 1]) / op - 1, r["thr"], r["set"], r["way"])
        elif k == "sofar":
            if j0 < SOFAR:
                j, s = at(SOFAR), E._dir(float(c[SOFAR - 1]) / op - 1, r["thr"], r["set"], r["way"])
        elif k == "daypos":
            if j0 < SOFAR:
                hi, lw = float(np.max(h[sm])), float(np.min(lo[sm]))
                if hi > lw + EPS:
                    p = (float(c[SOFAR - 1]) - lw) / (hi - lw)
                    sig = 1 if (r["pos"] == "h" and p >= 1 - DAYPOS) else (-1 if (r["pos"] == "l" and p <= DAYPOS) else 0)
                    j, s = at(SOFAR), _way(sig, r["way"])
        elif k == "mbreak":
            if j0 < MORNING_END:
                mh, ml = float(np.max(h[mm])), float(np.min(lo[mm]))
                med = x.get("mr_med")
                ok = not r["narrow"] or (med is not None and med > 0 and (mh - ml) / op < MB_NARROW * med)
                j = None
                if ok:
                    for t in range(AFTERNOON, LAST_ENTRY):
                        if c[t] > mh + EPS or c[t] < ml - EPS:
                            j, s = at(t + 1), _way(1 if c[t] > mh + EPS else -1, r["way"])
                            break
        elif k == "first":
            m = r["m"]
            if j0 < m - 1:
                j, s = at(m), E._dir(float(c[m - 1]) / op - 1, r["thr"], "both", r["way"])
        elif k == "gapr":
            if phi is not None:
                sig = 1 if op > phi + EPS else (-1 if op < plo - EPS else 0)
                if (r["set"] == "up" and sig < 0) or (r["set"] == "down" and sig > 0):
                    sig = 0
                s = _way(sig, r["way"])
        elif k == "gpos":
            if inside:
                p = (op - plo) / (phi - plo)
                s = _way(1 if p >= 1 - DAYPOS else (-1 if p <= DAYPOS else 0), r["way"])
        elif k == "pbreak":
            j = None
            if inside:
                for t in range(j0, LAST_ENTRY):
                    if c[t] > phi + EPS or c[t] < plo - EPS:
                        j, s = at(t + 1), _way(1 if c[t] > phi + EPS else -1, r["way"])
                        break
        elif k == "volr":
            vr = x.get("volr")
            if vr is not None and ((r["vk"] == "C" and vr < VOL_CALM) or (r["vk"] == "S" and vr > VOL_STORM)):
                s = r["side"]
        elif k == "vix":
            vx = x.get("vix")
            if vx is not None and VIX_TEST[r["vk"]](vx):
                s = r["side"]
        if j is not None and s != 0 and j <= LAST_ENTRY and j < n:
            out[name] = (int(j), int(s))
    return out


def ctx_sha(xs):
    """材料の並びの指紋（Yahoo の値〔東証の日・VIX〕が後から変わって入口が変わったら run で止めるため）"""
    rows = []
    for x in xs:
        v = x.get("vix")
        rows.append([sorted(kk for kk, vv in x["cal"].items() if vv),
                     None if v is None else [int(VIX_TEST[vk](v)) for vk, _, _ in VIX_RULES]])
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


def confirm(R, dates, picks):
    """確かめる期間で、選んだ入口だけを数える（NR5 の confirm と同じ形・関門だけ 0.05÷15）"""
    d = np.array(dates)
    mc = d >= SPLIT
    out = []
    for name, en in picks:
        r = R[(name, en)]
        s = E.stat(r, mc)
        ys = {str(y): E.stat(r, mc & np.array([x.year == y for x in dates])) for y in sorted({x.year for x in dates if x >= SPLIT})}
        c11, c0 = E.stat(r, mc, 11.0), E.stat(r, mc, 0.0)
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
            "vix_missing": int(sum(1 for x in xs if x.get("vix") is None)), "no_prev": int(sum(1 for x in xs if "phi" not in x)),
            "no_volr": int(sum(1 for x in xs if x.get("volr") is None)), "no_mr": int(sum(1 for x in xs if "mr_med" not in x))}


def evaluate(mode, B, tse, vix_rows, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print, chart=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("verdicts"):
        raise SystemExit("🚨 もう判定した（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回あたりの費用後の損益率（％・入った値に対して）。表には円（日経225 の点）も並べる",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）＋ Yahoo の ^VIX の日足（終値）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "data": f"{N.FIRST}〜{N.LAST} の東証の日・日本時間 9:00〜14:59 の1分足。探す＝{SPLIT} より前・確かめる＝{SPLIT} から",
            "titles": {"Q1": f"日経225（CFD の1分足）の東京時間に1日1回まで入る入口 {len(RULES)}通り（日本の暦・前場と後場の形・"
                             f"前の日の値幅と今朝の位置・相場の荒さ）× 出口 6通りを 2021〜2024年で選び、上位5つの入口を 2025〜2026年で"
                             f"1回だけ確かめる（関門 0.05÷15・費用 6円／回）"}}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    dates, xs = contexts(B, use, tse, vix_rows)
    bad = vix_problem(vix_rows, xs)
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
        raise SystemExit("🚨 材料（暦・VIX）の並びが check のときと違う（Yahoo の値が変わった）＝check からやり直す")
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
    res["confirm"] = confirm(R, dates, picks) if picks else []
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
    ov = [c["rule"] for c in ok if c["rule"] in OVERLAP]
    head = (f"✅ {'・'.join(c['rule'] + '-' + c['exit'] for c in ok)} が確かめる期間でも費用後プラス（関門 0.05÷{FAMILY_TESTS}）"
            + (f"（{'・'.join(ov)} は {OVERLAP[ov[0]]} と重なる形＝新しい前向きは足さない）" if ov else "") if ok
            else f"✕ 選んだ{len(conf)}つの入口とも、確かめる期間（2025〜2026）で費用後プラスと言えない（関門 0.05÷{FAMILY_TESTS}）")
    frac = lambda v: None if v is None else v / 100.0          # 検証済みリストは割合（0.01＝1％）で読む
    return {"status": "plus" if ok else "stop", "decided_on": today, "n": int(s["n"]), "mean": frac(s["mean"]), "lo": frac(b["lo"]),
            "hi": frac(b["hi"]),
            "reason": f"{head}（{len(CANDS)}通りから探す期間の条件を満たしたのは入口 {res['eligible_rules']}・選んだ{len(conf)}つ・"
                      f"いちばん良い {b['rule']}-{b['exit']}＝{RULE_JA[b['rule']]}・{EXIT_JA[b['exit']]}：確かめる期間 {s['n']}回 "
                      f"費用後 {E._f(s['yen'])}円／回（{E._f(s['mean'], 3)}%・99.3％の幅 {E._f(b['lo'], 3)}〜{E._f(b['hi'], 3)}%）・"
                      f"費用 {COST:g}円／回・1回だけ）"}


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def render_md(d):
    _f, _pc = E._f, E._pc
    L = [f"# {CID} 日経225の勝てる入口をまだ使っていない材料で総当たり（日本の暦・前場と後場の形・前の日の値幅と今朝の位置・相場の荒さ）", "",
         f"更新: {d['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「NR7」・道具の指紋 `{d['code_sha256'][:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"決まり：東京時間 9:00〜14:59 に1日1回まで。入口 {len(RULES)}通り × 出口 {len(EXITS)}通り＝{len(CANDS)}通り。"
         f"選び方・費用（6円／回）・出口は NR5 と同じ（探す 2021〜2024・確かめる 2025〜2026・上位{TOP}つ）。"
         f"**確かめる期間を使うのは3回目なので、関門は片側 p < 0.05÷{FAMILY_TESTS}（NR5・NR6 は 0.05÷5）**", ""]
    c = d.get("counts") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}＝{_pc(c.get('missing_ratio'), 2)}）", ""]
    sc = d.get("search_counts")
    if sc:
        L += [f"- 探す期間 {sc['days_search']}日・確かめる期間 {sc['days_confirm']}日・入口 {sc['rules']}・候補 {sc['candidates']}・"
              f"前の東証の日が数える日でない日 {sc['no_prev']}・VIX の値が無い日 {sc['vix_missing']}・"
              f"荒さの比が分からない日 {sc['no_volr']}・前場の値幅の中央値が分からない日 {sc['no_mr']}・A2 の形（4R より悪い）{sc['a2_shape']}",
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
            L += ["| 候補 | 入口 | 出口 | 回数 | 費用後（円） | 費用後（%） | 99.3％の幅（%） | 片側 p | 2025 | 2026 | 費用0円 | 費用11円 | 判定 |",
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
              "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。VIX は Yahoo の日足の終値",
              "- 1分の中の動きの順は分からない＝同じ足で利確と損切りの両方に届いたら損切り（悪いほう）",
              f"- 探す期間で {len(CANDS)}通りを見比べたので、上位は偶然の当たりを含みやすい。だから確かめる期間で、選んだ{TOP}つだけを確かめた",
              f"- 確かめる期間（2025〜2026）は NR1〜NR6 で一部の数字をもう見ている（NR5・NR6 で選んだ10の入口など）＝関門を 0.05÷{FAMILY_TESTS} に厳しくした",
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
    d = evaluate(a.mode, B, N.tse_days(), fetch_vix(), waivers=w, log=lambda s: print(s, flush=True),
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
