# -*- coding: utf-8 -*-
"""NR8 日経225の「勝てる入口」の候補を、まだ使っていない材料で 2021〜2026年の全部から探す（確かめは前向き＝NR8F のデモ）。
1日1回まで・東京時間・1分足。

2026-12-11 登録・オーナー「他の勝てる入り口のパターンも探してください」→ 確かめ方の問いに「全期間で探し、デモで確かめる」。
2025〜2026年はもう NR5〜NR7 で3回確かめに使った（4回目は関門 0.05÷20 で見つけにくい）・2020年より前の1分足は欠けが多い。
だから **過去のデータは「候補を選ぶ」ことだけに使い、確かめは登録した日より後の日（前向き）でする**。PILLAR_PREREG.md「NR8」。
入口 74通り（Y 前の日の後場と引け前・R キリのいい数字・W その日の平均値と高値安値の順・Z 前日比・F 週と金曜）× 出口 6通り
（NR5 と同じ）＝444通り。NR5〜NR7 と R10 で使った材料は入れない。費用・出口・1回の取引の決まりは NR5 と同じ（NR5 の関数を呼ぶ）。
選んだ上位5つの入口は、そのまま NR8F（前向き）の腕になる＝前向きの決まり（回数・関門・途中で止める線）もここで先に決める。
⚠️ 出力（nikkei-entry-search4.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行（Actions の nikkei-entry-search4.yml から・手動）:
  python nikkei_entry_search4.py check --bars nkr-bars                  件数だけ（損益は出さない）→ stage=checked
  python nikkei_entry_search4.py run --bars nkr-bars [--waive A6=理由]   1回だけ（同じ道具・同じ暦の並びの check のあと）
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
OUT_JSON, OUT_MD = "nikkei-entry-search4.json", "nikkei-entry-search4.md"
CODE_FILES = ("nikkei_entry_search4.py",) + E.CODE_FILES

CID = "NR8"
BLOCKS = ((dt.date(2021, 1, 1), dt.date(2023, 1, 1), "2021〜22"), (dt.date(2023, 1, 1), dt.date(2025, 1, 1), "2023〜24"),
          (dt.date(2025, 1, 1), dt.date(2027, 1, 1), "2025〜26"))
COST, TOP = E.COST, E.TOP
MIN_N = 150                                        # 6年で150回（年に約25回）より少ない入口は選ばない
EXITS, EXIT_JA = E.EXITS, E.EXIT_JA
LAST_ENTRY, EPS = E.LAST_ENTRY, N.EPS
SIDESETS, WAYS, SET_JA, WAY_JA = E.SIDESETS, E.WAYS, E.SET_JA, E.WAY_JA
MORNING_END, AFTERNOON, LAST_HOUR = 150, 210, 300   # 前場＝9:00〜11:29 の足・後場の寄り 12:30・引け前1時間 14:00
AFT_MOVES = (0.0, 0.005)                           # 前の日の後場（12:30→14:59）の動き
LAST_MOVES = (0.0, 0.003)                          # 前の日の引け前1時間（14:00→14:59）の動き
ROUNDS = (1000, 500)                               # キリのいい数字（円）
ROUND_NEAR = 0.0025                                # 9:00 の始値がキリのいい数字から 0.25％ の中
VWAP_TIMES, VWAP_MOVES = (120, 240, 300), (0.0, 0.002)   # 11:00・13:00・14:00 に、その日の平均値（取引量で重み）から
ORDER_TIMES = (120, 300)                           # 11:00・14:00 に、その日の高値と安値のどちらが先か
RANGE_TIME = 120                                   # 11:00 にその日の値幅が前の日の値幅に届いたか
PCT_TIMES, PCT_MOVES = (210, 300), (0.0, 0.005, 0.01)    # 12:30・14:00 の前日比（前の日の 14:59 の終値から）
FILL_GAP, FILL_END = 0.002, 120                    # 窓 0.2％ より大きい日に、11:00 までに前の日の終値まで戻ったら
WEEK_MOVES = (0.0, 0.02)                           # 前の週の動き（週の最初の東証の日に）
FAMILY_JA = {"Y": "前の日の後場と引け前", "R": "キリのいい数字", "W": "その日の平均値と高値安値の順", "Z": "前日比", "F": "週と金曜"}
# ── 前向き（NR8F）の決まり＝ここで先に決める（NR8F の道具はこの値を読む）──
FWD_ARMS = TOP                                     # 選んだ上位5つの入口（それぞれいちばん良い出口と組で）
FWD_GOAL_N = 200                                   # 腕ごとに200回で1回だけ判定
FWD_YEARS = 3                                      # 200回に届かなくても、始めて3年たったら判定（60回より少なければ「回数が足りない」）
FWD_MIN_N = 60
FWD_ALPHA = 0.05 / FWD_ARMS                        # 片側 0.01（5つの腕で割る）
FWD_Z = 2.3263
FWD_CHECKS = (50, 100, 150)                        # 途中の見張り：95％の幅の上の端 < 0（はっきりマイナス）ならその腕だけ止める
FWD_STOP_Z = 1.959964


# ════════════════════ 入口の一覧 ════════════════════

def entry_rules():
    """→ [(入口の名前, 家族, 中身)]（74通り）"""
    out = []
    sj = {1: "買い", -1: "売り"}
    for key, nm, moves, ja in (("aft", "YA", AFT_MOVES, "前の日の後場（12:30→14:59）の動き"),
                               ("last", "YL", LAST_MOVES, "前の日の引け前1時間（14:00→14:59）の動き")):
        for t in moves:
            for ss in SIDESETS:
                for way in WAYS:
                    out.append((f"{nm}{int(round(t * 1000)):02d}{ss[0]}{way[1]}", "Y", {"kind": "prevpart", "key": key, "thr": t,
                                "set": ss, "way": way, "ja": f"{ja} {t * 100:.1f}%超・{SET_JA[ss]}・{WAY_JA[way]}に 9:00"}))
    for kk, ja in (("d", "前場と後場が逆向き（後場の向きを「向き」とする）"), ("s", "前場と後場が同じ向き")):
        for way in WAYS:
            out.append((f"YX{kk.upper()}{way[1]}", "Y", {"kind": "split", "k": kk, "way": way,
                        "ja": f"前の日の{ja}・{WAY_JA[way]}に 9:00"}))
    for u in ROUNDS:
        for way in WAYS:
            out.append((f"RN{u}{way[1]}", "R", {"kind": "rnear", "u": u, "way": way,
                        "ja": f"9:00 の始値が{u:,}円の区切り（{u:,}の倍数）から {ROUND_NEAR * 100:.2f}% の中・区切りより上なら上向き・{WAY_JA[way]}に 9:00"}))
    for u in ROUNDS:
        for way in WAYS:
            out.append((f"RC{u}{way[1]}", "R", {"kind": "rcross", "u": u, "way": way,
                        "ja": f"始値の上と下の{u:,}円の区切りのどちらかを終値が初めて越えたら{WAY_JA[way]}に次の足"}))
    for t in VWAP_TIMES:
        for m in VWAP_MOVES:
            for way in WAYS:
                out.append((f"WV{t:03d}{int(round(m * 1000))}{way[1]}", "W", {"kind": "vwap", "t": t, "thr": m, "way": way,
                            "ja": f"{E.hm(t)} の前の足の終値が、その日のここまでの平均値（取引量で重み）より {m * 100:.1f}%超 上か下・{WAY_JA[way]}に {E.hm(t)}"}))
    for t in ORDER_TIMES:
        for way in WAYS:
            out.append((f"WO{t:03d}{way[1]}", "W", {"kind": "order", "t": t, "way": way,
                        "ja": f"{E.hm(t)} までのその日の高値と安値で、安値が先（上向き）か高値が先（下向き）か・{WAY_JA[way]}に {E.hm(t)}"}))
    for way in WAYS:
        out.append((f"WR{way[1]}", "W", {"kind": "wrange", "way": way,
                    "ja": f"{E.hm(RANGE_TIME)} までの値幅が前の日の値幅に届いた日に、始値からの向きへ{WAY_JA[way]}に {E.hm(RANGE_TIME)}"}))
    for t in PCT_TIMES:
        for m in PCT_MOVES:
            for way in WAYS:
                out.append((f"ZC{t:03d}{int(round(m * 1000)):02d}{way[1]}", "Z", {"kind": "pct", "t": t, "thr": m, "way": way,
                            "ja": f"{E.hm(t)} の前の足の終値が前日比（前の日の 14:59 の終値から）{m * 100:.1f}%超 上か下・{WAY_JA[way]}に {E.hm(t)}"}))
    for way in WAYS:
        out.append((f"ZF{way[1]}", "Z", {"kind": "fill", "way": way,
                    "ja": f"窓（前の日の終値→9:00 の始値）が {FILL_GAP * 100:.1f}%より大きい日に、{E.hm(FILL_END)} までに終値が前の日の終値まで戻ったら、"
                          f"戻った向きへ{WAY_JA[way]}に次の足"}))
    for m in WEEK_MOVES:
        for way in WAYS:
            out.append((f"FW{int(round(m * 100)):02d}{way[1]}", "F", {"kind": "week", "thr": m, "way": way,
                        "ja": f"週の最初の東証の日に、前の週（始値→終値）の動き {m * 100:.0f}%超へ{WAY_JA[way]}に 9:00"}))
    for s in (1, -1):
        out.append((f"FF{'L' if s > 0 else 'S'}", "F", {"kind": "friday", "side": s,
                    "ja": f"週の最後の東証の日の 14:00 に{sj[s]}"}))
    return out


RULES = entry_rules()
CANDS = [(r[0], e[0]) for r in RULES for e in EXITS]
RULE_JA = {r[0]: r[2]["ja"] for r in RULES}


# ════════════════════ 1日の要約と材料 ════════════════════

def live_mask(h, lo, v):
    return (np.asarray(v) > 0) | (np.asarray(h) > np.asarray(lo) + EPS)


def day_stats(o, h, lo, c, v):
    """1日の要約（次の日からの材料）。値が動いた足が無ければ None。前向き（NR8F）も同じ関数で作る"""
    NL = N.next_live(h, lo, v)
    n = len(o)
    j0 = NL[0]
    if j0 >= n:
        return None
    lv = live_mask(h, lo, v)
    op = float(o[j0])
    a0, l0 = NL[AFTERNOON], NL[LAST_HOUR]
    return {"op": op, "cl": float(c[-1]), "hi": float(np.max(h[lv])), "lo": float(np.min(lo[lv])),
            "mor": float(c[MORNING_END - 1]) / op - 1 if j0 < MORNING_END else None,
            "aft": float(c[-1]) / float(o[a0]) - 1 if a0 < n else None,
            "last": float(c[-1]) / float(o[l0]) - 1 if l0 < n else None}


def week_flags(tse):
    """東証の日 → (週の最初の東証の日か, 週の最後の東証の日か)。並びの端は分からない＝False"""
    tl = sorted(tse)
    wk = [d.isocalendar()[:2] for d in tl]
    return {d: (i > 0 and wk[i - 1] != wk[i], i + 1 < len(tl) and wk[i + 1] != wk[i]) for i, d in enumerate(tl)}


def context_of(prev, week_first, week_last, first_of_week, last_of_week):
    """前の東証の日の要約（数える日でなければ None）・前の週の最初と最後の東証の日の要約 → その日の材料"""
    x = {"prev": prev, "fow": bool(first_of_week), "low": bool(last_of_week), "wk": None}
    if first_of_week and week_first and week_last:
        x["wk"] = week_last["cl"] / week_first["op"] - 1
    return x


def contexts(B, use, tse):
    """数える日ごとの材料（その日の 9:00 より前に分かることだけ＝前の日々の要約と暦）"""
    dates = [N.to_date(B["dates"][k]) for k in use]
    tl = sorted(tse)
    pos = {d: i for i, d in enumerate(dates)}
    stats = [day_stats(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]) for k in use]
    wf = week_flags(tse)
    out = []
    for d in dates:
        i = bisect.bisect_left(tl, d)
        p = pos.get(tl[i - 1]) if i >= 1 else None
        fow, low = wf.get(d, (False, False))
        f0 = l0 = None
        if fow:
            pw = tl[i - 1].isocalendar()[:2]
            days = [q for q in tl[:i] if q.isocalendar()[:2] == pw]
            f0, l0 = pos.get(days[0]), pos.get(days[-1])
        out.append(context_of(stats[p] if p is not None else None, stats[f0] if f0 is not None else None,
                              stats[l0] if l0 is not None else None, fow, low))
    return dates, out


def _way(sig, way):
    return sig if way == "follow" else -sig


def day_entries(o, h, lo, c, v, x):
    """1日の入口ごとの (入る足, 向き)。入らない入口は入れない。足の番号は 9:00＝0。前向き（NR8F）も同じ関数を呼ぶ"""
    NL = N.next_live(h, lo, v)
    n = len(o)
    j0 = NL[0]
    if j0 >= n:
        return {}
    at = lambda t: NL[t] if t < n else n
    op = float(o[j0])
    lv = live_mask(h, lo, v)
    pv = x.get("prev")
    out = {}
    for name, fam, r in RULES:
        k, j, s = r["kind"], j0, 0
        if k == "prevpart":
            s = E._dir(pv.get(r["key"]) if pv else None, r["thr"], r["set"], r["way"])
        elif k == "split":
            if pv and pv.get("mor") and pv.get("aft"):
                sm, sa = int(np.sign(pv["mor"])), int(np.sign(pv["aft"]))
                if (r["k"] == "d" and sm != sa) or (r["k"] == "s" and sm == sa):
                    s = _way(sa, r["way"])
        elif k == "rnear":
            u = r["u"]
            dd = op - round(op / u) * u
            if dd != 0 and abs(dd) / op < ROUND_NEAR:
                s = _way(1 if dd > 0 else -1, r["way"])
        elif k == "rcross":
            u = r["u"]
            dn = math.floor(op / u) * u
            up = dn + u
            j = None
            for t in range(j0, LAST_ENTRY):
                if c[t] > up + EPS or c[t] < dn - EPS:
                    j, s = at(t + 1), _way(1 if c[t] > up + EPS else -1, r["way"])
                    break
        elif k == "vwap":
            t = r["t"]
            m = lv[:t]
            w = np.asarray(v[:t], float)[m]
            if j0 < t and w.sum() > 0:
                tp = ((np.asarray(h[:t]) + np.asarray(lo[:t]) + np.asarray(c[:t])) / 3.0)[m]
                vw = float(np.sum(tp * w) / np.sum(w))
                j, s = at(t), E._dir(float(c[t - 1]) / vw - 1, r["thr"], "both", r["way"])
        elif k == "order":
            t = r["t"]
            if j0 < t:
                idx = np.nonzero(lv[:t])[0]
                ih, il = idx[int(np.argmax(np.asarray(h)[idx]))], idx[int(np.argmin(np.asarray(lo)[idx]))]
                sig = 1 if il < ih else (-1 if ih < il else 0)
                j, s = at(t), _way(sig, r["way"])
        elif k == "wrange":
            t = RANGE_TIME
            if pv and j0 < t:
                m = lv[:t]
                if float(np.max(np.asarray(h[:t])[m])) - float(np.min(np.asarray(lo[:t])[m])) >= pv["hi"] - pv["lo"] - EPS:
                    j, s = at(t), _way(int(np.sign(float(c[t - 1]) - op)), r["way"])
        elif k == "pct":
            t = r["t"]
            if pv and j0 < t:
                j, s = at(t), E._dir(float(c[t - 1]) / pv["cl"] - 1, r["thr"], "both", r["way"])
        elif k == "fill":
            j = None
            if pv:
                g = op / pv["cl"] - 1
                if abs(g) > FILL_GAP:
                    for t in range(j0, FILL_END):
                        if (g > 0 and c[t] < pv["cl"] - EPS) or (g < 0 and c[t] > pv["cl"] + EPS):
                            j, s = at(t + 1), _way(-1 if g > 0 else 1, r["way"])
                            break
        elif k == "week":
            s = E._dir(x.get("wk"), r["thr"], "both", r["way"]) if x.get("fow") else 0
        elif k == "friday":
            j, s = at(LAST_HOUR), (r["side"] if x.get("low") else 0)
        if j is not None and s != 0 and j <= LAST_ENTRY and j < n:
            out[name] = (int(j), int(s))
    return out


def ctx_sha(xs):
    """暦（週の最初と最後の東証の日）の並びの指紋（Yahoo の ^N225 の日付が後から変わったら run で止めるため）"""
    return hashlib.sha256(json.dumps([[int(x["fow"]), int(x["low"])] for x in xs]).encode()).hexdigest()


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


def eligible(s, bs):
    return (s["n"] >= MIN_N and s["mean"] is not None and s["mean"] > 0 and s["yen"] > 0
            and all(b["n"] > 0 and b["mean"] > 0 for b in bs))


def search(R, dates):
    """2021〜2026年の全部で数える → (候補ごとの記録, 選んだ入口の並び)。3つの2年（21〜22・23〜24・25〜26）どれもプラスが条件"""
    d = np.array(dates)
    allm = np.ones(len(d), bool)
    masks = [(d >= a) & (d < b) for a, b, _ in BLOCKS]
    rows = {}
    for cid in CANDS:
        s = E.stat(R[cid], allm)
        bs = [E.stat(R[cid], m) for m in masks]
        rows[cid] = {"s": s, "b": bs, "ok": eligible(s, bs)}
    best = {}
    for (name, en), x in rows.items():
        if x["ok"] and (name not in best or x["s"]["t"] > rows[(name, best[name])]["s"]["t"]):
            best[name] = en
    ranked = sorted(best.items(), key=lambda kv: (-rows[(kv[0], kv[1])]["s"]["t"], kv[0]))
    return rows, ranked[:TOP]


def compact(x):
    s = x["s"]
    rd = lambda v, k: None if v is None else round(float(v), k)
    return {"n": s["n"], "yen": rd(s["yen"], 2), "mean": rd(s["mean"], 4), "t": rd(s["t"], 3), "p": rd(s["p"], 5),
            "win": rd(s.get("win"), 3), "gross_yen": rd(s.get("gross_yen"), 2), "b": [rd(b["mean"], 4) for b in x["b"]],
            "bn": [b["n"] for b in x["b"]], "ok": bool(x["ok"])}


def pick_detail(R, dates, picks):
    """選んだ入口の読むための数字（年ごと・費用0円と11円・年あたりの回数・前向きで200回までのおよその年数）"""
    d = np.array(dates)
    allm = np.ones(len(d), bool)
    years = (d[-1] - d[0]).days / 365.25 if len(d) > 1 else 1.0
    out = []
    for name, en in picks:
        r = R[(name, en)]
        s = E.stat(r, allm)
        ys = {str(y): E.stat(r, np.array([x.year == y for x in dates])) for y in sorted({x.year for x in dates})}
        per_year = s["n"] / years if years > 0 else None
        out.append({"rule": name, "exit": en, "s": s, "years": ys, "cost0": E.stat(r, allm, 0.0), "cost11": E.stat(r, allm, 11.0),
                    "per_year": per_year, "years_to_goal": (FWD_GOAL_N / per_year) if per_year else None})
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
                   "exit_reason": ("TP", "SL", "END")[kind], "period": "探す"}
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
    masks = [(d >= a) & (d < b) for a, b, _ in BLOCKS]
    per_rule = {}
    for name, _, _ in RULES:
        r = R[(name, "E0")]
        on = r["side"] != 0
        per_rule[name] = {"all": int(on.sum()), "blocks": [int((on & m).sum()) for m in masks]}
    a2 = 0
    for cid in CANDS:
        r = R[cid]
        sl = dict((e[0], e[2]) for e in EXITS)[cid[1]]
        if sl:
            m = (r["side"] != 0) & (r["kind"] == N.SL_K)
            a2 += int(np.sum((r["p"][m] - COST) / (r["e"][m] * sl) < -E.A2_K))
    return {"days": len(dates), "days_blocks": [int(m.sum()) for m in masks], "rules": len(RULES), "candidates": len(CANDS),
            "per_rule": per_rule, "few_rules": sorted(n for n, v in per_rule.items() if v["all"] < MIN_N), "a2_shape": a2,
            "no_prev": int(sum(1 for x in xs if not x["prev"])), "week_first": int(sum(1 for x in xs if x["fow"])),
            "week_first_no_move": int(sum(1 for x in xs if x["fow"] and x["wk"] is None)),
            "week_last": int(sum(1 for x in xs if x["low"]))}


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
            "data": f"{N.FIRST}〜{N.LAST} の東証の日・日本時間 9:00〜14:59 の1分足（全部を候補選びに使う・確かめは前向き NR8F）",
            "titles": {"Q1": f"日経225（CFD の1分足）の東京時間に1日1回まで入る入口 {len(RULES)}通り（前の日の後場と引け前・キリのいい数字・"
                             f"その日の平均値と高値安値の順・前日比・週と金曜）× 出口 6通りから、2021〜2026年の全部で候補を5つ選ぶ"
                             f"（確かめは前向き NR8F・費用 6円／回）"}}
    bad = N.price_problem(B)
    if bad:
        raise SystemExit(f"🚨 {bad}")
    use, info = N.select_days(B, tse)
    dates, xs = contexts(B, use, tse)
    base["ctx_sha"] = ctx_sha(xs)[:12]
    if mode == "check":
        R = simulate(B, use, xs)
        base.update(stage="checked", counts=N.counts_of(B, use, info), search_counts=counts(R, dates, xs))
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
    R = simulate(B, use, xs)
    rows, picks = search(R, dates)
    pv = [x["s"]["p"] if x["s"]["p"] is not None else 1.0 for x in rows.values()]
    res = {"search": {f"{a}-{b}": compact(x) for (a, b), x in rows.items()}, "picks": [f"{a}-{b}" for a, b in picks],
           "bh": E.bh_count(pv), "eligible": int(sum(x["ok"] for x in rows.values())),
           "eligible_rules": len({a for (a, b), x in rows.items() if x["ok"]}), "detail": pick_detail(R, dates, picks)}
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
    if not picks:                                  # 候補が無い＝前向きは始めない＝ここで止める（検証済みリストへ）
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
    L = [f"# {CID} 日経225の勝てる入口の候補を、まだ使っていない材料で 2021〜2026年の全部から探す（確かめは前向き NR8F）", "",
         f"更新: {d['generated_jst']}（事前登録＝`PILLAR_PREREG.md`「NR8」・道具の指紋 `{d['code_sha256'][:12]}`）", "",
         "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"決まり：東京時間 9:00〜14:59 に1日1回まで。入口 {len(RULES)}通り × 出口 {len(EXITS)}通り＝{len(CANDS)}通り。"
         f"{MIN_N}回以上・費用後プラス・3つの2年（{'・'.join(b[2] for b in BLOCKS)}）どれもプラスの入口から、入口ごとにいちばん良い出口で、"
         f"t の大きい順に上位{TOP}つ。**ここの数字は選ぶのに使った数字＝良く見えすぎる。確かめは前向き（NR8F）で、腕ごとに {FWD_GOAL_N}回"
         f"（または {FWD_YEARS}年）で1回だけ・片側 p < 0.05÷{FWD_ARMS}**", ""]
    c = d.get("counts") or {}
    if c:
        L += ["## 件数（損益ではない）", "",
              f"- 数える日 {c.get('days')}（東証の日 {c.get('tse_days')}・足りない日 {c.get('missing_days')}＝{_pc(c.get('missing_ratio'), 2)}）", ""]
    sc = d.get("search_counts")
    if sc:
        L += [f"- 数える日 {sc['days']}（{'・'.join(f'{b[2]} {n}日' for b, n in zip(BLOCKS, sc['days_blocks']))}）・入口 {sc['rules']}・"
              f"候補 {sc['candidates']}・前の東証の日が数える日でない日 {sc['no_prev']}・週の最初の東証の日 {sc['week_first']}"
              f"（前の週の動きが分からない {sc['week_first_no_move']}）・週の最後の東証の日 {sc['week_last']}・A2 の形（4R より悪い）{sc['a2_shape']}",
              f"- {MIN_N}回に届かない入口 {len(sc['few_rules'])}：{'・'.join(sc['few_rules']) or 'なし'}", "",
              "| 入口 | 中身 | 回数（全部） | " + " | ".join(b[2] for b in BLOCKS) + " |", "|---|---|---:|" + "---:|" * len(BLOCKS)]
        for name, v in sc["per_rule"].items():
            L.append(f"| {name} | {RULE_JA[name]} | {v['all']} | " + " | ".join(str(n) for n in v["blocks"]) + " |")
        L += ["", "（check＝件数だけ。損益は run で1回だけ数える）"]
    if d.get("stage") in ("stopped_data", "audit_stopped"):
        L += [f"## 止まった：{d.get('note')}"]
    if d.get("stage") == "done":
        res = d["result"]
        L += ["## 選んだ候補（前向き NR8F の腕になる）", ""]
        if d.get("verdicts"):
            L += [f"- **Q1**：{d['verdicts']['Q1']['reason']}"]
        else:
            L += [f"- 条件を満たした候補 {res['eligible']}（入口 {res['eligible_rules']}）。{len(CANDS)}通りの p で偶然を超えた数"
                  f"（ベンヤミニ・ホッホベルク q=0.05・読むだけ）＝**{res['bh']}**",
                  f"- 点検の指紋 `{d.get('audit_fingerprint')}`・点検の印 {d.get('audit_flags')}", "",
                  "| 候補 | 入口 | 出口 | 回数 | 費用後（円） | 費用後（%） | t | " + " | ".join(b[2] for b in BLOCKS) + " | 勝ち | 費用0円 | 費用11円 | 年あたり | 200回まで |",
                  "|---|---|---|---:|---:|---:|---:|" + "---:|" * len(BLOCKS) + "---:|---:|---:|---:|---:|"]
            for x in res["detail"]:
                cid = f"{x['rule']}-{x['exit']}"
                cs = res["search"][cid]
                L.append(f"| {cid} | {RULE_JA[x['rule']]} | {EXIT_JA[x['exit']]} | {cs['n']} | {_f(cs['yen'])} | {_f(cs['mean'], 3)} | {_f(cs['t'], 2)} | "
                         + " | ".join(_f(b, 3) for b in cs["b"]) + f" | {_pc(cs.get('win'))} | {_f(x['cost0']['yen'])} | {_f(x['cost11']['yen'])} | "
                         f"{_f(x['per_year'], 0)}回 | 約{_f(x['years_to_goal'], 1)}年 |")
        L += ["", "**t の大きい順の上位30（条件を満たさないものも並べる）**", "",
              "| 候補 | 入口 | 出口 | 回数 | 費用後（円） | 費用後（%） | t | " + " | ".join(b[2] for b in BLOCKS) + " | 勝ち | 条件 |",
              "|---|---|---|---:|---:|---:|---:|" + "---:|" * len(BLOCKS) + "---:|---|"]
        S = res["search"]
        top = sorted(S.items(), key=lambda kv: -(kv[1]["t"] if kv[1]["t"] is not None else -1e9))[:30]
        for cid, x in top:
            name, en = cid.split("-")
            L.append(f"| {cid} | {RULE_JA[name]} | {EXIT_JA[en]} | {x['n']} | {_f(x['yen'])} | {_f(x['mean'], 3)} | {_f(x['t'], 2)} | "
                     + " | ".join(_f(b, 3) for b in x["b"]) + f" | {_pc(x.get('win'))} | {'○' if x['ok'] else '✕'} |")
        fam = {}
        for cid, x in S.items():
            f_ = cid[0]
            if x["t"] is not None and (f_ not in fam or x["t"] > fam[f_][1]["t"]):
                fam[f_] = (cid, x)
        L += ["", "**材料ごとのいちばん良い候補**", "", "| 材料 | 候補 | 回数 | 費用後（円） | t | 条件 |", "|---|---|---:|---:|---:|---|"]
        for f_, (cid, x) in sorted(fam.items()):
            L.append(f"| {FAMILY_JA[f_]} | {cid} | {x['n']} | {_f(x['yen'])} | {_f(x['t'], 2)} | {'○' if x['ok'] else '✕'} |")
        L += ["", "## 注意", "",
              "- 値段は日経225 の CFD（Dukascopy）の売値の1分足で、大阪の先物そのものではない。取引量は Dukascopy の値（CFD の取引の数の目安）",
              "- 1分の中の動きの順は分からない＝同じ足で利確と損切りの両方に届いたら損切り（悪いほう）",
              f"- {len(CANDS)}通りを見比べて選んだので、上の数字は偶然の当たりを含む（良く見えすぎる）。**勝てるかどうかは前向き（NR8F）の数字だけで決める**",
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
