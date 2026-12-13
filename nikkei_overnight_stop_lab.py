# -*- coding: utf-8 -*-
"""NR11 日経225先物：NR10（日中の引けで買い、次の東証の日の 8:45 の寄りで売る）に損切りを7段階で足すと、損失と期待値はどう変わるか（曜日ごと）。
2026-12-13 登録・オーナー「損切りを何段階か設定して、どの損切りが一番損失が低くなるか、期待値が多くなるかを検証して曜日ごとに結果を分けて検証してください」。
PILLAR_PREREG.md「NR11」。

決まり（NR10 の晩・入る値・出る値・費用をそのまま使う＝nikkei_overnight_lab.py の関数を呼ぶ）：
- 損切り＝入る値の 0.25・0.5・0.75・1・1.5・2・3％ 下（7段階）と「なし」。**大阪の夜間立会の間だけ**効く
  （16:30〜翌 5:30。2021-09-21 の晩から終わりが 6:00・2024-11-05 の晩から始まりが 17:00。2021-09-17 の晩は立会なし）。
  日中の引けから夜間立会の始まりまでと、夜間立会の終わりから 8:45 までは先物が止まっている＝損切りは効かない。
- 夜間立会の間の1分足（値が動いた足だけ）を古い順に見て、安値が損切りの値以下になった最初の足で手じまう。
  その足の始値がすでに損切りの値以下なら始値で（窓）、そうでなければ損切りの値で。どちらも滑り 5点（ミニの呼値1つ）を引く。
  損切りに当たらなければ NR10 と同じく次の朝 8:45 の寄りで手じまう（8:45 に損切りより下で寄っても、寄りで手じまうのは同じ）。
- 費用：入りと出の手数料 1点（NR10 と同じ）＋損切りで出たときだけ滑り 5点。読むだけで滑り 0・10点。
- 問い Q1（期待値）：平日の晩（月〜木の引け）で、どれかの損切りの費用後の平均が「なし」より大きいか
  （晩ごとの差の片側 p < 0.05÷7・3つの2年どれも差がプラス）。Q2（損失）：いちばん深い落ち込み（晩ごとの％を足した線）が
  いちばん小さい損切り（読むだけ・判定しない）。曜日ごと（月・火・水・木・金曜＝週末をまたぐ晩）の表は読むだけ。

⚠️ 決まりは PILLAR_PREREG.md「NR11」と下の定数に固定。道具の指紋（このファイル＋NR10 の2つ）が登録の文に無ければ数えない。
⚠️ 出力（nikkei-overnight-stop-lab.json / .md）は GitHub 側で生成＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行: python nikkei_overnight_stop_lab.py check|run --bars nkn-bars   （Actions の nikkei-overnight-stop-lab.yml から）
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys

import numpy as np

import nikkei_overnight_lab as L
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "NR11"
CODE_FILES = ("nikkei_overnight_stop_lab.py",) + L.CODE_FILES
OUT_JSON, OUT_MD = "nikkei-overnight-stop-lab.json", "nikkei-overnight-stop-lab.md"

LEVELS = (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)   # 損切り（入る値の何％下）
FEE = L.COST                                     # 入りと出の手数料（1点）
SLIP = 5.0                                       # 損切りで出たときの滑り（ミニの呼値1つ）
SLIP_READ = (0.0, 10.0)                          # 読むだけ
N_START_OLD, N_START_NEW = 16 * 60 + 30, 17 * 60                # 夜間立会の始まり（2024-11-05 の晩から 17:00）
N_END_OLD, N_END_NEW = 24 * 60 + 5 * 60 + 30, 24 * 60 + 6 * 60  # 終わり（2021-09-21 の晩から翌 6:00）
END_SWITCH = dt.date(2021, 9, 21)
NO_SESSION = {dt.date(2021, 9, 17)}              # 売買の仕組みの入れ替えで夜間立会が無かった晩
MIN_N = 500
ALPHA = 0.05
MAX_EMPTY = 0.02                                 # 夜間立会の間に値が動いた足が1本も無い平日の晩の割合の上限（check で止める）
NR10_CTX = "7a595de1e0f0"                        # NR10 の check・run の晩の並びと値のある晩の指紋（同じ置き場で読む）
WD_JA = ("月", "火", "水", "木", "金")
LV_NAMES = ("なし",) + tuple(f"{x:g}％" for x in LEVELS)
EPS = 1e-9


# ════════════════════ 時刻 ════════════════════

def session(d):
    """入る日 d の晩の夜間立会（日本時間 d の分・終わりは含まない）／None（立会なし）"""
    if d in NO_SESSION:
        return None
    return (N_START_OLD if d < L.SWITCH else N_START_NEW), (N_END_OLD if d < END_SWITCH else N_END_NEW)


def window(g, d):
    """夜間立会の間の (始値, 安値, 動いた足か, 始まりの分) ／ None。夜間立会は UTC の日 d のファイルの中にある"""
    s = session(d)
    if s is None:
        return None
    a, b = s
    u0, m0 = L.slot(d, a)
    u1, m1 = L.slot(d, b - 1)
    if u0 != u1:
        raise RuntimeError(f"夜間立会が UTC の日をまたぐ: {d}")
    k = g.pos.get(N.ymd(u0))
    if k is None:
        return None
    sl = slice(m0, m1 + 1)
    return g.B["o"][k, sl], g.B["l"][k, sl], g.live[k, sl], a


def first_hit(win, stop):
    """損切りに当たった最初の足 → (手じまいの値〔滑りの前〕, 日本時間の分, 窓か) ／ None"""
    if win is None:
        return None
    o, lo, live, a = win
    with np.errstate(invalid="ignore"):
        hit = live & (lo <= stop + EPS)
    if not hit.any():
        return None
    i = int(np.argmax(hit))
    gap = bool(o[i] <= stop + EPS)
    return (float(o[i]) if gap else float(stop)), a + i, gap


# ════════════════════ 晩 ════════════════════

def build(g, tse):
    """数える晩（平日の晩と金曜の晩＝週末をまたぐ晩・入る値と出る値がある晩だけ）→ 晩ごとの記録"""
    out = []
    for d, n, kind in L.nights(sorted(tse)):
        if kind == "holiday":
            continue
        e, x = L.point(g, "E", d, n), L.point(g, "X", d, n)
        if e is None or x is None:
            continue
        win = window(g, d)
        live = 0 if win is None else int(win[2].sum())
        hits = []
        for lv in LEVELS:
            h = first_hit(win, e[0] * (1 - lv / 100))
            hits.append(h)
        out.append({"d": d, "n": n, "kind": kind, "wd": d.weekday(), "E": e, "X": x, "live": live, "hits": hits})
    return out


def nets(rows, k, slip=SLIP):
    """段階 k（0＝なし・1〜7＝LEVELS）の晩ごとの費用後の点"""
    out = np.empty(len(rows))
    for i, r in enumerate(rows):
        h = None if k == 0 else r["hits"][k - 1]
        out[i] = (r["X"][0] - r["E"][0] - FEE) if h is None else (h[0] - slip - r["E"][0] - FEE)
    return out


def entries(rows):
    return np.array([r["E"][0] for r in rows], float)


def p_one(t):
    return 0.5 * math.erfc(t / math.sqrt(2))


def summary(net, e):
    """費用後の点と入る値 → 期待値と損失の数字（％は入る値に対して・落ち込みは晩ごとの％を足した線）"""
    n = len(net)
    if n == 0:
        return {"n": 0}
    pc = net / e * 100
    mean = float(pc.mean())
    sd = float(pc.std(ddof=1)) if n > 1 else 0.0
    t = mean / sd * math.sqrt(n) if sd > 0 else 0.0

    def dd(x):
        cum = np.cumsum(x)
        return float(np.max(np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:] - cum))

    k5 = max(1, int(math.ceil(0.05 * n)))
    streak = best = 0
    for x in net:
        streak = streak + 1 if x < 0 else 0
        best = max(best, streak)
    losses = pc[pc < 0]
    return {"n": n, "mean": round(mean, 5), "pts": round(float(net.mean()), 2), "t": round(t, 3), "p": round(p_one(t), 5),
            "sd": round(sd, 4), "win": round(float(np.mean(net > 0)), 4), "worst": round(float(pc.min()), 3),
            "cvar5": round(float(np.sort(pc)[:k5].mean()), 4), "avg_loss": round(float(losses.mean()), 4) if len(losses) else 0.0,
            "loss_1pct": int(np.sum(pc < -1)), "loss_2pct": int(np.sum(pc < -2)), "max_dd_pct": round(dd(pc), 3),
            "max_dd_pts": round(dd(net), 1), "sum_pts": round(float(net.sum()), 1), "max_losing_streak": int(best)}


def paired(a, b):
    """晩ごとの差 a−b（％）の平均・t・片側 p・95％の幅"""
    d = np.asarray(a, float) - np.asarray(b, float)
    n = len(d)
    if n < 2:
        return {"n": n, "mean": None, "t": None, "p": None, "lo": None, "hi": None}
    m, sd = float(d.mean()), float(d.std(ddof=1))
    se = sd / math.sqrt(n)
    t = m / se if se > 0 else 0.0
    return {"n": n, "mean": round(m, 5), "t": round(t, 3), "p": round(p_one(t), 5), "lo": round(m - 1.959964 * se, 5),
            "hi": round(m + 1.959964 * se, 5)}


def stop_detail(rows, k, slip=SLIP):
    """段階 k で損切りに当たった晩：回数・窓の回数・そのまま持っていたら朝の方が良かった晩（切られて戻った）・
    損切りに当たらず朝に損切りより下で寄った晩（夜間立会の外で下げて損切りが効かなかった）"""
    hit = [(r, r["hits"][k - 1]) for r in rows if r["hits"][k - 1] is not None]
    back = [r["X"][0] - (h[0] - slip) for r, h in hit]
    lv = LEVELS[k - 1]
    below = sum(1 for r in rows if r["hits"][k - 1] is None and r["X"][0] < r["E"][0] * (1 - lv / 100))
    return {"stopped": len(hit), "rate": round(len(hit) / len(rows), 4) if rows else None, "gap": sum(1 for _, h in hit if h[2]),
            "recovered": int(sum(1 for x in back if x > 0)), "giveback_pts": round(float(np.mean(back)), 1) if back else None,
            "morning_below": int(below)}


def by_level(rows, slip=SLIP):
    e = entries(rows)
    base = nets(rows, 0, slip) / e * 100 if len(rows) else np.array([])
    out = []
    for k, name in enumerate(LV_NAMES):
        net = nets(rows, k, slip)
        s = summary(net, e)
        s["name"] = name
        if k:
            s["vs_none"] = paired(net / e * 100, base)
            s.update(stop_detail(rows, k, slip))
        out.append(s)
    return out


def best_names(table):
    """期待値がいちばん大きい段階・落ち込みがいちばん小さい段階・下位5％の平均がいちばん浅い段階（同じなら広い方＝なし側）"""
    if not table or not table[0].get("n"):
        return {}
    order = [0] + list(range(len(table) - 1, 0, -1))      # なし → 3％ → … → 0.25％

    def pick(key, big):
        b = order[0]
        for k in order[1:]:
            if (table[k][key] > table[b][key]) if big else (table[k][key] < table[b][key]):
                b = k
        return table[b]["name"]
    return {"mean": pick("mean", True), "max_dd": pick("max_dd_pct", False), "cvar5": pick("cvar5", True)}


def judge_q1(rows):
    """Q1：平日の晩で「なし」より期待値が上がる損切りがあるか（片側 p < 0.05÷7・3つの2年どれも差がプラス）"""
    e = entries(rows)
    base = nets(rows, 0) / e * 100
    res = []
    for k in range(1, len(LV_NAMES)):
        pc = nets(rows, k) / e * 100
        pr = paired(pc, base)
        blocks = {}
        for a, b, lab in L.BLOCKS:
            m = np.array([a <= r["d"] < b for r in rows], bool)
            blocks[lab] = round(float((pc[m] - base[m]).mean()), 5) if m.any() else None
        ok = (pr["mean"] is not None and pr["mean"] > 0 and pr["p"] < ALPHA / len(LEVELS)
              and all(v is not None and v > 0 for v in blocks.values()))
        res.append({"k": k, "name": LV_NAMES[k], **pr, "blocks": blocks, "pass": bool(ok)})
    passed = [r for r in res if r["pass"]]
    top = max(passed or res, key=lambda r: (r["t"] if r["t"] is not None else -1e9))
    if passed:
        status = "plus"
        reason = (f"✅ 損切り {top['name']} で期待値が上がる（「なし」との差 {top['mean']:+.3f}％／晩・t {top['t']:.2f}・"
                  f"片側 p {top['p']:.4f}＜0.05÷{len(LEVELS)}・3つの2年とも差がプラス）＝同じデータで7つから選んだ。数え直しの関門と前向きで確かめる")
    else:
        status = "stop"
        reason = (f"✕ どの損切りも「なし」より期待値を上げない（いちばん近いのは {top['name']}：差 {top['mean']:+.3f}％／晩・"
                  f"t {top['t']:.2f}・片側 p {top['p']:.4f}・関門 0.05÷{len(LEVELS)}）")
    return status, reason, top, res


def tables(rows):
    wk = [r for r in rows if r["kind"] == "weekday"]
    main = by_level(wk)
    T = {"main": main, "best": best_names(main)}
    T["slip"] = {f"{s:g}": [{"name": x["name"], "mean": x.get("mean"), "pts": x.get("pts"), "max_dd_pct": x.get("max_dd_pct")}
                            for x in by_level(wk, s)] for s in SLIP_READ}
    T["blocks"] = {}
    for a, b, lab in L.BLOCKS:
        sub = [r for r in wk if a <= r["d"] < b]
        T["blocks"][lab] = [{"name": x["name"], "n": x.get("n"), "mean": x.get("mean"), "max_dd_pct": x.get("max_dd_pct")}
                            for x in by_level(sub)]
    T["weekday"] = {}
    for w in range(5):
        sub = [r for r in rows if r["wd"] == w and r["kind"] == ("weekend" if w == 4 else "weekday")]
        tb = by_level(sub)
        T["weekday"][WD_JA[w]] = {"table": tb, "best": best_names(tb)}
    return T


# ════════════════════ check（件数と値のある時刻だけ・損益は出さない） ════════════════════

SLOTS = tuple((h % 24, m) for h, m in ((16, 30), (17, 0), (18, 0), (20, 0), (22, 0), (24, 0), (26, 0), (28, 0), (29, 0), (29, 30), (29, 45)))


def counts(g, rows):
    out = {}
    for kind in ("weekday", "weekend"):
        sub = [r for r in rows if r["kind"] == kind]
        lv = np.array([r["live"] for r in sub]) if sub else np.array([0])
        empty = [r["d"].isoformat() for r in sub if r["live"] == 0]
        out[kind] = {"nights": len(sub), "empty": len(empty), "empty_ratio": round(len(empty) / len(sub), 4) if sub else None,
                     "empty_examples": empty[:8], "live_median": float(np.median(lv)), "live_min": int(lv.min()),
                     "by_weekday": {WD_JA[w]: sum(1 for r in sub if r["wd"] == w) for w in range(5)}}
    prof = {}
    wk = [r for r in rows if r["kind"] == "weekday"]
    for h, m in SLOTS:
        jm = (h + (24 if h < 12 else 0)) * 60 + m
        lab = f"{'次の朝 ' if h < 12 else ''}{h}:{m:02d}〜{h}:{m + 14:02d}"
        ok = 0
        for r in wk:
            ok += any(L.any_live(g, r["d"], jm + j, 1) for j in range(15))
        prof[lab] = round(ok / len(wk), 4) if wk else None
    out["slots"] = prof
    out["sessions"] = {"16:30〜5:30（〜2021-09-17 の晩）": sum(1 for r in wk if r["d"] < END_SWITCH),
                       "16:30〜6:00（2021-09-21〜2024-11-01 の晩）": sum(1 for r in wk if END_SWITCH <= r["d"] < L.SWITCH),
                       "17:00〜6:00（2024-11-05 からの晩）": sum(1 for r in wk if r["d"] >= L.SWITCH)}
    return out


def check_stops(c, ctx_nr10):
    stops = []
    if c["weekday"]["nights"] < MIN_N:
        stops.append(f"(a) 数えられる平日の晩が {c['weekday']['nights']}（{MIN_N} 未満）")
    if (c["weekday"]["empty_ratio"] or 0) > MAX_EMPTY:
        stops.append(f"(b) 夜間立会の間に値が動いた足が無い平日の晩が {c['weekday']['empty_ratio']:.2%}（{MAX_EMPTY:.0%} 超）")
    if ctx_nr10 != NR10_CTX:
        stops.append(f"(c) 晩の並びと値のある晩が NR10 と違う（{ctx_nr10} ≠ {NR10_CTX}）")
    return stops


def ctx_sha(rows, ctx_nr10):
    s = ctx_nr10 + "|" + "|".join(f"{r['d']},{r['kind']},{r['live']}" for r in rows)
    return hashlib.sha256(s.encode()).hexdigest()[:12]


# ════════════════════ 点検に渡す取引 ════════════════════

def audit_rows(rows, k, slip=SLIP):
    """Q1 でいちばん t の大きい段階 k の平日の晩。損切りの値で出た晩だけ stop_price と r を書く
    （窓で出た晩と朝の寄りで出た晩は、夜間立会の外で動いた分が損切りの幅を超えうる＝点検 A2 の形ではない）"""
    out, lv = [], LEVELS[k - 1]
    for r in rows:
        d, n, E = r["d"], r["n"], r["E"][0]
        ent = (dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=r["E"][1] + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        h = r["hits"][k - 1]
        stop = E * (1 - lv / 100)
        if h is None:
            px, why, cost = r["X"][0], "TIME", FEE
            ext = dt.datetime(n.year, n.month, n.day) + dt.timedelta(minutes=r["X"][1])
        else:
            px, why, cost = h[0], ("GAP" if h[2] else "SL"), FEE + slip
            ext = dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=h[1])
        gross = round((px - E) / E * 100, 6)
        c = round(cost / E * 100, 6)
        row = {"study": CID, "market": "index", "symbol": "JPN225", "side": 1, "signal_time": ent, "entry_time": ent,
               "exit_time": ext.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "entry_price": round(E, 3), "exit_price": round(px, 3),
               "unit": "pct", "gross": gross, "cost": c, "net": round(gross - c, 6), "exit_reason": why,
               "period": next(lab for a, b, lab in L.BLOCKS if a <= d < b)}
        if why == "SL":
            row["stop_price"] = round(stop, 3)
            row["r"] = round((px - slip - E - FEE) / (E - stop), 4)
        out.append(row)
    return out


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
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わった（数えない）")


def evaluate(mode, g, tse, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    tse = sorted(tse)
    ctx10 = L.ctx_sha(L.measure(g, L.nights(tse)))
    rows = build(g, tse)
    base = {"kind": "backtest", "unit": "pct",
            "unit_note": "「なし」との晩ごとの費用後の損益率（％・入った値に対して）の差。表には点（日経225 の円）と落ち込みも並べる",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）を大阪の先物の時刻で読む（NR10 と同じ置き場）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "ctx_sha": ctx_sha(rows, ctx10), "ctx_nr10": ctx10, "levels": list(LEVELS), "slip": SLIP, "fee": FEE,
            "titles": {"Q1": "日経225先物の引け買い→翌朝 8:45 の寄り売り（NR10・平日の晩）に、夜間立会の間だけ効く損切りを7段階"
                             "（0.25〜3％）で足すと、費用後の期待値は「なし」より上がるか（2021〜2026年・1回だけ）"}}
    c = counts(g, rows)
    if mode == "check":
        stops = check_stops(c, ctx10)
        base.update(stage="check_stopped" if stops else "checked", stops=stops, counts=c)
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != base["ctx_sha"]:
        raise SystemExit("🚨 晩の並びか値のある晩が check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    wk = [r for r in rows if r["kind"] == "weekday"]
    status, reason, top, q1 = judge_q1(wk)
    import result_audit as RA
    ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=c["weekday"]["empty_ratio"])
    try:
        aud = RA.gate(audit_rows(wk, top["k"]), ctx, CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        base.update(stage="audit_stopped", note=str(ex))
        write(base, out_json, out_md)
        return base
    T = tables(rows)
    frac = lambda x: None if x is None else round(x / 100, 7)  # noqa: E731  検証済みリストは割合で持つ
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result={"Q1": q1, "top": top["name"], "tables": T},
                verdicts={"Q1": {"status": status, "decided_on": now.date().isoformat(), "n": len(wk), "mean": frac(top["mean"]),
                                 "lo": frac(top["lo"]), "hi": frac(top["hi"]), "t": top["t"], "p": top["p"], "level": top["name"],
                                 "reason": reason}})
    write(base, out_json, out_md)
    return base


# ════════════════════ 出力 ════════════════════

def _f(x, fmt):
    return "—" if x is None else format(x, fmt)


def _level_table(tb, vs=True):
    L_ = ["| 損切り | 晩 | 費用後（点） | 費用後（％） | t | 勝ち | 切られた晩 | いちばん悪い晩 | 下位5％の平均 | いちばん深い落ち込み（％・点） |"
          + (" 「なし」との差（％・t） |" if vs else ""),
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|" + ("---|" if vs else "")]
    for x in tb:
        if not x.get("n"):
            L_.append(f"| {x['name']} | 0 | — | — | — | — | — | — | — | — |" + (" — |" if vs else ""))
            continue
        cut = "—" if "stopped" not in x else f"{x['stopped']}（{x['rate'] * 100:.0f}%）"
        row = (f"| {x['name']} | {x['n']} | {x['pts']:+.1f} | {x['mean']:+.3f} | {x['t']:.2f} | {x['win'] * 100:.0f}% | {cut} | "
               f"{x['worst']:+.2f}％ | {x['cvar5']:+.2f}％ | {x['max_dd_pct']:.1f}％・{x['max_dd_pts']:,.0f}点 |")
        if vs:
            v = x.get("vs_none")
            row += " — |" if not v or v.get("mean") is None else f" {v['mean']:+.3f}（{v['t']:+.2f}） |"
        L_.append(row)
    return L_


def render_md(d):
    L_ = [f"# NR11 日経225先物の夜持ち（NR10）に損切りを7段階で足す・曜日ごと（{d.get('stage')}）", "",
          f"- 問い：{d['titles']['Q1']}",
          f"- 損切り＝入る値の {'・'.join(f'{x:g}' for x in d['levels'])}％ 下と「なし」。大阪の夜間立会の間だけ効く（16:30〜5:30・"
          "2021-09-21 の晩から〜6:00・2024-11-05 の晩から 17:00〜）。損切りで出たら滑り "
          f"{d['slip']:g}点、入りと出の手数料 {d['fee']:g}点",
          f"- 値段：{d['source']}",
          f"- 作った時刻：{d['generated_jst']}・道具の指紋 `{d['code_sha256'][:12]}`",
          "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    c = d.get("counts") or {}
    if d.get("stage") in ("checked", "check_stopped"):
        L_ += ["## check（件数と値のある時刻だけ・損益は出さない）", ""]
        for kind, lab in (("weekday", "平日の晩（月〜木の引け）"), ("weekend", "金曜の晩（週末をまたぐ・読むだけ）")):
            x = c.get(kind) or {}
            L_.append(f"- {lab}：{x.get('nights')}晩（曜日 {x.get('by_weekday')}）・夜間立会の間に値が動いた足が無い晩 {x.get('empty')}"
                      f"（{(x.get('empty_ratio') or 0) * 100:.2f}％・例 {', '.join(x.get('empty_examples') or [])}）・"
                      f"動いた足の数の中央値 {x.get('live_median')}・いちばん少ない晩 {x.get('live_min')}")
        L_.append(f"- 夜間立会の時刻ごとの平日の晩：{c.get('sessions')}")
        L_.append(f"- 15分ごとに値が動いた足があった平日の晩の割合：{c.get('slots')}")
        L_.append(f"- NR10 の晩の並びの指紋：{d.get('ctx_nr10')}（NR10 は {NR10_CTX}）")
        if d.get("stops"):
            L_ += ["", "**止まった（run は数えない）**：" + "／".join(d["stops"])]
        return "\n".join(L_) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(L_ + ["## 点検で止まった", "", d.get("note", "")]) + "\n"
    v = d["verdicts"]["Q1"]
    T = d["result"]["tables"]
    L_ += ["## 判定（Q1・1回だけ）", "", f"**{v['reason']}**", "",
           f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}（点検に渡したのは {d['result']['top']} の取引）", "",
           "| 損切り | 「なし」との差（％／晩） | t | 片側 p | 2021〜22 | 2023〜24 | 2025〜26 | 関門 |", "|---|---:|---:|---:|---:|---:|---:|---|"]
    for q in d["result"]["Q1"]:
        b = q["blocks"]
        L_.append(f"| {q['name']} | {_f(q['mean'], '+.4f')} | {_f(q['t'], '+.2f')} | {_f(q['p'], '.4f')} | "
                  + " | ".join(_f(b.get(lab), '+.4f') for _, _, lab in L.BLOCKS) + f" | {'✅' if q['pass'] else '—'} |")
    b = T["best"]
    L_ += ["", "## 平日の晩（月〜木の引け）の損切りごと", "",
           f"- **期待値がいちばん大きい**：{b.get('mean')}／**いちばん深い落ち込みがいちばん小さい**：{b.get('max_dd')}／"
           f"**下位5％の平均がいちばん浅い**：{b.get('cvar5')}（読むだけ）", ""]
    L_ += _level_table(T["main"])
    L_ += ["", "### 損切りで切られた晩のなかみ（平日の晩）", "",
           "| 損切り | 切られた晩 | うち窓（始値がすでに下） | 朝まで持てば良かった晩 | 朝まで持った場合との差（点／切られた晩） | 損切りに当たらず朝に損切りより下で寄った晩 |",
           "|---|---:|---:|---:|---:|---:|"]
    for x in T["main"][1:]:
        L_.append(f"| {x['name']} | {x['stopped']} | {x['gap']} | {x['recovered']} | {_f(x['giveback_pts'], '+.1f')} | {x['morning_below']} |")
    L_ += ["", "## 曜日ごと（読むだけ・判定しない・5曜日×7段階＝35通りを見比べる＝偶然の当たりを含む）", ""]
    for w, x in T["weekday"].items():
        bb = x["best"]
        lab = f"{w}曜の晩（金曜の引け → 次の東証の日の 8:45・週末をまたぐ＝NR10 の主では持たない）" if w == "金" else f"{w}曜の晩"
        L_ += [f"### {lab}", "", f"- 期待値がいちばん大きい：**{bb.get('mean')}**／落ち込みがいちばん小さい：**{bb.get('max_dd')}**／"
               f"下位5％の平均がいちばん浅い：**{bb.get('cvar5')}**", ""]
        L_ += _level_table(x["table"])
        L_.append("")
    L_ += ["## 読むだけ：滑りを変える（平日の晩・費用後の点／晩・いちばん深い落ち込み％）", "",
           "| 損切り | " + " | ".join(f"滑り {s}点" for s in T["slip"]) + " |", "|---|" + "---|" * len(T["slip"])]
    for i, name in enumerate(LV_NAMES):
        L_.append(f"| {name} | " + " | ".join(f"{T['slip'][s][i]['pts']:+.1f}点・{T['slip'][s][i]['max_dd_pct']:.1f}％" for s in T["slip"]) + " |")
    L_ += ["", "## 読むだけ：3つの2年（平日の晩・費用後の％／晩・いちばん深い落ち込み％）", "",
           "| 損切り | " + " | ".join(T["blocks"]) + " |", "|---|" + "---|" * len(T["blocks"])]
    for i, name in enumerate(LV_NAMES):
        L_.append(f"| {name} | " + " | ".join(f"{_f(T['blocks'][k][i]['mean'], '+.3f')}・{_f(T['blocks'][k][i]['max_dd_pct'], '.1f')}％"
                                              for k in T["blocks"]) + " |")
    L_ += ["", "## 正直な限界", "",
           "- CFD の1分足で先物の夜間立会を代える。損切りの約定は1分足の安値と始値からの見込み（滑り 5点）",
           "- 日中の引けから夜間立会の始まりまで（15:15／15:45〜16:30／17:00）と、夜間立会の終わりから 8:45 までは損切りが効かない＝その間の下げは守れない",
           "- 2021〜2026年の上げ相場の中の数字。同じデータで7段階×曜日を見比べている＝いちばん良く見える段階は良く見えすぎる",
           "", "---", "", "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L_) + "\n"


def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--bars", default="nkn-bars")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    g = L.load_grid(a.bars)
    d = evaluate(a.mode, g, N.tse_days(), waivers=w, log=lambda s: print(s, flush=True))
    print(f"{CID} {d.get('stage')}")
    if d.get("verdicts"):
        print(d["verdicts"]["Q1"]["reason"])
    elif d.get("stops"):
        print("止まった：" + "／".join(d["stops"]))
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
