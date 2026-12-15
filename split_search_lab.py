# -*- coding: utf-8 -*-
"""SR1 候補①⑤⑥を細かく分けた総当たり：古い期間で一番良い形を5つずつ選び、新しい期間で1回だけ確かめる（1回だけ）。

2026-12-15 オーナー「1から6の手法をできるだけ細分化して一番勝率の良い利益が多く出るパターンを探し出してください。」
決まりは PILLAR_PREREG.md「SR1」と下の定数に固定（この道具と部品の指紋が登録の文に無ければ数えない）。

3つの部分（どれも「選ぶ期間」で形を選び、「確かめる期間」の数字だけで判定する。確かめる期間の数字は選ぶのに使わない）：
- G＝金（①）：入る時刻（UTC の 0〜23時）× 持つ時間（1・2・3・4・6・8・12時間）× 向き（買い・売り）× 曜日（全部・月〜金のそれぞれ）
  ＝2,016通り。1分足（GN1 と同じ置き場 xau-bars）。費用 0.30ドル／回。NY 17:00 をまたぐ形は数えない（スワップがかかるため）。
  選ぶ期間＝2016〜2022年・確かめる期間＝2023-01〜2026-11。
- W＝日本株の1週間（⑤）：選ぶ割合（5・10・20％）× 売買代金の組（10億円以上・50億円以上・1億〜10億円）× 比べ方（業種の中・全体の中）
  × 持つ週（1・2）× 向き（下げた株を買う・上げた株を売る）＝72通り。WR1 と同じ日足の置き場。費用＝買い 0.1％・売り 0.2％（貸株料を含む）。
  選ぶ期間＝2003〜2014年・確かめる期間＝2015-01〜2026-11。
- N＝NT倍率（⑥）：振り返り（10・20・40・60日）× 線（1.5・2・2.5・3σ）× 持つ日（1・3・5・10・20）× 向き（戻る・続く）＝160通り。
  NTR1 と同じ値段（1321・1306 の調整後の終値）と同じ見送りの決まり。費用＝0.10％＋貸株料（1営業日 0.0032％）。
  選ぶ期間＝2015-09〜2021年・確かめる期間＝2022-01〜2026-11。

選び方：選ぶ期間で回数が足り、費用後の平均がプラスの形を、t の大きい順に5つ（部分ごと）。
判定（選んだ15の形それぞれ）：確かめる期間で回数が足り・費用後の平均がプラス・片側 p < 0.05÷15。
金はさらに、確かめる期間の平均が「同じ向き・同じ時間・同じ曜日で、入る時刻をぜんぶ平均した値」より上（金の上げ相場の分を除く）。
勝率・100万円あたりの月平均は読むだけ（判定に使わない）。

実行: python split_search_lab.py check|run --part G|W|N   （Actions の split-search-lab.yml から）
⚠️ 出力（split-search-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "SR1"
CODE_FILES = ("split_search_lab.py", "gold_night_lab.py", "nikkei_overnight_lab.py", "nikkei_random_lab.py",
              "weekly_reversal_lab.py", "momentum_lab.py", "nt_ratio_lab.py")
OUT_JSON, OUT_MD = "split-search-lab.json", "split-search-lab.md"
PARTS = ("G", "W", "N")
TOP = 5
ALPHA = 0.05 / 15                 # 3つの部分 × 5つ
YEN = 1_000_000

# ── G 金 ──
G_HOURS = tuple(range(24))
G_HOLDS = (1, 2, 3, 4, 6, 8, 12)
G_SIDES = (1, -1)
G_WDS = ("all", 0, 1, 2, 3, 4)
G_COST = 0.30
G_SPAN = 15
G_PRICE = (900.0, 6000.0)
G_SEL = (dt.date(2016, 1, 4), dt.date(2022, 12, 31))
G_CONF = (dt.date(2023, 1, 1), dt.date(2026, 11, 27))
G_MIN_SEL, G_MIN_CONF = 200, 100
NY = ZoneInfo("America/New_York")

# ── W 日本株の1週間 ──
W_FRACS = (0.05, 0.10, 0.20)
W_BANDS = {"10億円以上": (10.0, None), "50億円以上": (50.0, None), "1億〜10億円": (1.0, 10.0)}
W_REFS = ("業種の中", "全体の中")
W_HOLDS = (1, 2)
W_SIDES = ("下げた株を買う", "上げた株を売る")
W_COST = {"下げた株を買う": 0.001, "上げた株を売る": 0.002}
W_SEL = (dt.date(2003, 1, 6), dt.date(2014, 12, 31))
W_CONF = (dt.date(2015, 1, 1), dt.date(2026, 11, 27))
W_MIN_UNIVERSE, W_MIN_IND = 100, 5
W_MIN_SEL, W_MIN_CONF = 150, 100

# ── N NT倍率 ──
N_LOOKS = (10, 20, 40, 60)
N_ZS = (1.5, 2.0, 2.5, 3.0)
N_HOLDS = (1, 3, 5, 10, 20)
N_MODES = ("戻る", "続く")
N_SEL = (dt.date(2015, 9, 1), dt.date(2021, 12, 31))
N_CONF = (dt.date(2022, 1, 1), dt.date(2026, 11, 30))
N_MIN_SEL, N_MIN_CONF = 40, 25

JST = dt.timezone(dt.timedelta(hours=9))


def n_cost(hold):
    return 0.10 + 0.0032 * hold


# ════════════════════ 共通 ════════════════════

def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else None, "t": None, "p": None, "win": float((x > 0).mean()) if n else None}
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": float(m), "t": float(t), "p": float(0.5 * math.erfc(t / math.sqrt(2))), "win": float((x > 0).mean())}


def split(rows, sel, conf):
    """rows＝[(日, 値)] → (選ぶ期間の値, 確かめる期間の値)"""
    a = [v for d, v in rows if sel[0] <= d <= sel[1]]
    b = [v for d, v in rows if conf[0] <= d <= conf[1]]
    return a, b


def pick(cells, min_sel, top=TOP):
    """cells＝{名前: {"sel": stats}} → 選ぶ期間で回数が足り・平均プラスの形を t の大きい順に top 個"""
    ok = [(k, c) for k, c in cells.items() if c["sel"]["n"] >= min_sel and (c["sel"]["mean"] or 0) > 0 and c["sel"]["t"] is not None]
    ok.sort(key=lambda kc: (-kc[1]["sel"]["t"], kc[0]))
    return [k for k, _ in ok[:top]]


def judge(c, min_conf, base=None):
    s = c["conf"]
    if s["n"] < min_conf:
        return "stop", f"✕ 確かめる期間の回数が足りない（{s['n']}＜{min_conf}）"
    m = f"確かめる期間 {s['n']}回・費用後 {s['mean']:+.4f}・t {s['t']:.2f}・片側 p {s['p']:.4f}・勝率 {s['win']:.0%}"
    if s["mean"] <= 0:
        return "stop", f"✕ 費用後マイナス（{m}）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（{m}≧{ALPHA:.4f}）"
    if base is not None and s["mean"] <= base:
        return "stop", f"✕ 相場全体の動きを超えない（{m}・同じ時間の平均 {base:+.4f}）"
    return "go", f"✅ 確かめる期間もプラス（{m}）"


def monthly_yen(s, months, scale=1.0, unit=1.0):
    """1回の平均（unit＝1 なら割合・100 なら％）× 月の回数 × 100万円 × scale"""
    if not s["n"] or s["mean"] is None:
        return None
    return round(s["mean"] / unit * s["n"] / months * YEN * scale)


def months_between(a, b):
    return (b - a).days / 30.4375


# ════════════════════ G 金 ════════════════════

def g_tables(g):
    """→ (日付の並び, 各時の最初に動いた足の始値 FO[k, h], 各時の直前15分で最後に動いた足の終値 LC[k, e]（e＝1..24）)"""
    o, c, live = g.B["o"], g.B["c"], g.live
    n = len(g.B["dates"])
    FO, LC = np.full((n, 24), np.nan), np.full((n, 25), np.nan)
    rows = np.arange(n)
    for h in range(24):
        a = h * 60
        sub = live[:, a:a + G_SPAN]
        has, i = sub.any(1), sub.argmax(1)
        FO[has, h] = o[rows[has], a + i[has]]
    for e in range(1, 25):
        b = e * 60
        sub = live[:, b - G_SPAN:b][:, ::-1]
        has, i = sub.any(1), sub.argmax(1)
        LC[has, e] = c[rows[has], b - 1 - i[has]]
    days = [dt.date(int(x) // 10000, int(x) // 100 % 100, int(x) % 100) for x in g.B["dates"]]
    return days, FO, LC


def roll_hour(d):
    """UTC の日 d の NY 17:00 の UTC の時（21 か 22）"""
    return dt.datetime(d.year, d.month, d.day, 17, 0, tzinfo=NY).astimezone(dt.timezone.utc).hour


def g_trades(g):
    """→ {(h, H): [(日, 曜日, 入る値, 出る値)]}（入る値と出る値のある回だけ・NY 17:00 をまたぐ形は無し）"""
    days, FO, LC = g_tables(g)
    pos = {d: k for k, d in enumerate(days)}
    out = {}
    for k, d in enumerate(days):
        if d.weekday() > 4 or not (G_SEL[0] <= d <= G_CONF[1]):
            continue
        r0 = roll_hour(d)
        nxt = d + dt.timedelta(days=1)
        k2 = pos.get(nxt)
        r1 = roll_hour(nxt) + 24
        for h in G_HOURS:
            E = FO[k, h]
            if not np.isfinite(E):
                continue
            for H in G_HOLDS:
                e = h + H
                if h <= r0 < e or h <= r1 < e:
                    continue
                if e <= 24:
                    X = LC[k, e]
                elif k2 is not None:
                    X = LC[k2, e - 24]
                else:
                    continue
                if not np.isfinite(X) or not (G_PRICE[0] < E < G_PRICE[1] and G_PRICE[0] < X < G_PRICE[1]):
                    continue
                out.setdefault((h, H), []).append((d, d.weekday(), float(E), float(X)))
    return out


def g_name(h, H, side, wd):
    w = "月〜金" if wd == "all" else "月火水木金"[wd] + "曜"
    return f"G|{h:02d}時（UTC）に{'買い' if side > 0 else '売り'}・{H}時間持つ・{w}"


def g_cells(tr):
    cells, raw = {}, {}
    for (h, H), rows in tr.items():
        for side in G_SIDES:
            for wd in G_WDS:
                sel = [(d, (side * (X - E) - G_COST) / E * 100) for d, w, E, X in rows if wd == "all" or w == wd]
                raw[(h, H, side, wd)] = sel
                a, b = split(sel, G_SEL, G_CONF)
                cells[g_name(h, H, side, wd)] = {"key": [h, H, side, wd], "sel": stats(a), "conf": stats(b)}
    return cells, raw


def g_base(tr, H, side, wd, per):
    """同じ時間・同じ曜日で、入る時刻をぜんぶ平均した費用前の動き（％・向きを入れた）"""
    x = [side * (X - E) / E * 100 for (h, HH), rows in tr.items() if HH == H for d, w, E, X in rows
         if (wd == "all" or w == wd) and per[0] <= d <= per[1]]
    return float(np.mean(x)) if x else 0.0


# ════════════════════ W 日本株の1週間 ════════════════════

def w_band_mask(tv, band):
    lo, hi = W_BANDS[band]
    m = tv >= lo
    return m if hi is None else m & (tv < hi)


def w_rows(T, first=W_SEL[0], last=W_CONF[1]):
    """→ {(割合, 組, 比べ方, 持つ週, 向き): [(決める日, 値)]}"""
    import momentum_lab as M
    W, L = T["W"], T["last"]
    sec = T["sector"]
    out = {}
    for j in range(1, len(W) - 2):
        day = dt.date.fromordinal(int(L[j]))
        if not (first <= day <= last) or W[j] - W[j - 1] != 1:
            continue
        with np.errstate(invalid="ignore", divide="ignore"):
            ret = T["p_last"][:, j] / T["p_last"][:, j - 1] - 1
            q0 = T["q_first"][:, j + 1]
            holds = {}
            if W[j + 2] - W[j] == 2:
                ex = np.where(np.isfinite(T["q_first"][:, j + 2]), T["q_first"][:, j + 2], T["p_any"][:, j + 1])
                holds[1] = ex / q0 - 1
            if j + 3 < len(W) and W[j + 3] - W[j] == 3 and W[j] % 2 == 0:              # 2週は1週おきの週だけ（重ならない）
                ex = np.where(np.isfinite(T["q_first"][:, j + 3]), T["q_first"][:, j + 3], T["p_any"][:, j + 2])
                holds[2] = ex / q0 - 1
        tv = T["tv"][:, j]
        for hw, hold in holds.items():
            for band in W_BANDS:
                m = np.isfinite(ret) & np.isfinite(hold) & np.isfinite(tv) & w_band_mask(np.nan_to_num(tv), band) & (sec >= 0)
                for s in np.unique(sec[m]):
                    k = m & (sec == s)
                    if k.sum() < W_MIN_IND:
                        m = m & ~k
                idx = np.nonzero(m)[0]
                if len(idx) < W_MIN_UNIVERSE:
                    continue
                uni = float(hold[idx].mean())
                for ref in W_REFS:
                    res = np.full(len(ret), np.nan)
                    if ref == "業種の中":
                        for s in np.unique(sec[m]):
                            k = m & (sec == s)
                            res[k] = ret[k] - ret[k].mean()
                    else:
                        res[m] = ret[m] - ret[m].mean()
                    for frac in W_FRACS:
                        kk = max(1, int(round(frac * len(idx))))
                        lo = float(hold[M.rank_top(res, idx, kk, largest=False)].mean())
                        hi = float(hold[M.rank_top(res, idx, kk)].mean())
                        out.setdefault((frac, band, ref, hw, "下げた株を買う"), []).append((day, lo - uni - W_COST["下げた株を買う"]))
                        out.setdefault((frac, band, ref, hw, "上げた株を売る"), []).append((day, uni - hi - W_COST["上げた株を売る"]))
    return out


def w_name(frac, band, ref, hw, side):
    return f"W|{side}・{band}・{ref}の{'下' if side.startswith('下') else '上'}の{int(frac * 100)}％・{hw}週持つ"


def w_cells(rows):
    cells = {}
    for key, r in rows.items():
        a, b = split(r, W_SEL, W_CONF)
        cells[w_name(*key)] = {"key": list(key), "sel": stats(a), "conf": stats(b)}
    return cells


# ════════════════════ N NT倍率 ════════════════════

def n_rows(a, b):
    """→ {(振り返り, 線, 持つ日, 向き): [(合図の日, 費用後％, 入る日, 出る日)]}"""
    import nt_ratio_lab as NT
    days, A, B, _ = NT.align([x for x in a if x[0] >= NT.DATA_FROM], [x for x in b if x[0] >= NT.DATA_FROM],
                             first=N_SEL[0], last=N_CONF[1])
    out = {}
    for look in N_LOOKS:
        for z in N_ZS:
            for hold in N_HOLDS:
                c = n_cost(hold)
                tr, _ = NT.trades(days, A, B, first=N_SEL[0], z_in=z, hold=hold, delay=1, cost=c, look=look)
                out[(look, z, hold, "戻る")] = [(t["sig"], t["gross"] - c, t["in"], t["out"]) for t in tr]
                out[(look, z, hold, "続く")] = [(t["sig"], -t["gross"] - c, t["in"], t["out"]) for t in tr]
    return out


def n_name(look, z, hold, mode):
    return f"N|振り返り{look}日・{z}σ・{'戻る' if mode == '戻る' else '続く'}向き・{hold}日持つ"


def n_cells(rows):
    cells = {}
    for key, r in rows.items():
        a, b = split([(d, v) for d, v, _, _ in r], N_SEL, N_CONF)
        cells[n_name(*key)] = {"key": list(key), "sel": stats(a), "conf": stats(b)}
    return cells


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


def load_out(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def counts_of(cells, min_sel, min_conf):
    ns = np.array([c["sel"]["n"] for c in cells.values()])
    nc = np.array([c["conf"]["n"] for c in cells.values()])
    return {"cells": len(cells), "sel_n_min_med_max": [int(ns.min()), int(np.median(ns)), int(ns.max())],
            "conf_n_min_med_max": [int(nc.min()), int(np.median(nc)), int(nc.max())],
            "cells_enough_sel": int((ns >= min_sel).sum()), "cells_enough_conf": int((nc >= min_conf).sum())}


def ctx_sha(cells):
    s = "|".join(f"{k}:{c['sel']['n']}:{c['conf']['n']}" for k, c in sorted(cells.items()))
    return hashlib.sha256(s.encode()).hexdigest()[:12]


SETTINGS = {"G": (G_MIN_SEL, G_MIN_CONF, G_SEL, G_CONF), "W": (W_MIN_SEL, W_MIN_CONF, W_SEL, W_CONF),
            "N": (N_MIN_SEL, N_MIN_CONF, N_SEL, N_CONF)}
UNITS = {"G": ("％／回（入った値に対して）", 100.0, 1.0), "W": ("割合／回（1週間か2週間・同じ組の平均との差）", 1.0, 1.0),
         "N": ("％／回（2本を同じ金額ずつ・1本ぶんの金額に対して）", 100.0, 0.5)}


def audit_rows(part, picked, extra):
    """選んだ形の確かめる期間の取引（点検に渡す）。extra＝名前 → 行の一覧を返す関数。
    🔁 2026-12-16 形どうしは同じ取引を含む（線 2σ と 2.5σ など）＝点検 A8 が「同じ取引が2回」と止めた。
    形ごとに銘柄の名前に順位を付けて分ける（数え方は変えない）"""
    out = []
    for rank, name in enumerate(picked, 1):
        out.extend(dict(r, symbol=f"{r['symbol']}#{rank}") for r in extra(name))
    return out


def evaluate(part, mode, cells, extra=None, base=None, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    pp = (prev.get("parts") or {}).get(part) or {}
    if pp.get("stage") == "done":
        raise SystemExit(f"🚨 {part} はもう数えた（1回だけ）")
    now = now or dt.datetime.now(JST)
    min_sel, min_conf, sel, conf = SETTINGS[part]
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    d = {"code_sha256": code_sha(), "prereg_sha256": pre_sha, "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"),
         "ctx_sha": ctx_sha(cells), "counts": counts_of(cells, min_sel, min_conf), "unit": UNITS[part][0],
         "periods": {"sel": [str(sel[0]), str(sel[1])], "conf": [str(conf[0]), str(conf[1])]}}
    if mode == "check":
        stops = []
        if d["counts"]["cells_enough_sel"] < TOP:
            stops.append(f"選ぶ期間で回数の足りる形が {d['counts']['cells_enough_sel']}＜{TOP}")
        if d["counts"]["cells_enough_conf"] < d["counts"]["cells"] // 2:
            stops.append("確かめる期間で回数の足りる形が半分に届かない")
        d.update(stage="check_stopped" if stops else "checked", stops=stops)
        save(prev, part, d, out_json, out_md)
        return d
    if pp.get("stage") not in ("checked", "audit_stopped") or pp.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if pp.get("ctx_sha") != d["ctx_sha"]:
        raise SystemExit("🚨 形ごとの回数が check のときと違う＝check からやり直す")
    d["counts"] = pp.get("counts")
    picked = pick(cells, min_sel)
    import result_audit as RA
    try:
        aud = RA.gate(audit_rows(part, picked, extra), RA.Context(kind="trade", one_at_a_time=False),
                      f"{CID}-{part}", root=root, waivers=waivers) if extra else None
    except RA.AuditError as ex:
        d.update(stage="audit_stopped", note=str(ex))
        save(prev, part, d, out_json, out_md)
        return d
    months = months_between(*conf)
    unit, scale = UNITS[part][1], UNITS[part][2]
    res = []
    for rank, name in enumerate(picked, 1):
        c = cells[name]
        b = base(name) if base else None
        status, reason = judge(c, min_conf, b)
        res.append({"rank": rank, "name": name.split("|", 1)[1], "key": c["key"], "sel": c["sel"], "conf": c["conf"], "base": b,
                    "status": status, "reason": reason, "yen_month_conf": monthly_yen(c["conf"], months, scale, unit)})
    # 読むだけ：全期間で勝率がいちばん高い形（選ぶ期間で回数の足りるもの・後から見た値）
    allw = []
    for name, c in cells.items():
        if c["sel"]["n"] >= min_sel and c["conf"]["n"] >= min_conf:
            n = c["sel"]["n"] + c["conf"]["n"]
            w = (c["sel"]["win"] * c["sel"]["n"] + c["conf"]["win"] * c["conf"]["n"]) / n
            allw.append((w, name, c))
    allw.sort(key=lambda x: (-x[0], x[1]))
    d.update(stage="done", picked=res, audit_fingerprint=(aud or {}).get("fingerprint", "")[:12],
             audit_flags=[f["check"] for f in (aud or {}).get("findings", [])],
             best_win_read=[{"name": n.split("|", 1)[1], "win_all": round(w, 4), "sel": c["sel"], "conf": c["conf"]} for w, n, c in allw[:5]],
             verdicts={f"{part}{r['rank']}": {"status": r["status"], "decided_on": now.date().isoformat(), "n": r["conf"]["n"],
                                               "mean": None if r["conf"]["mean"] is None else round(r["conf"]["mean"] / unit, 7),
                                               "lo": None, "hi": None, "t": r["conf"]["t"], "p": r["conf"]["p"], "reason": r["reason"]}
                       for r in res},
             titles={f"{part}{r['rank']}": r["name"] for r in res})
    save(prev, part, d, out_json, out_md)
    return d


def save(prev, part, d, out_json, out_md):
    allp = dict(prev.get("parts") or {})
    allp[part] = d
    out = {"kind": "backtest", "study": CID, "parts": allp,
           "titles": {k: v for p in allp.values() for k, v in (p.get("titles") or {}).items()},
           "verdicts": {k: v for p in allp.values() for k, v in (p.get("verdicts") or {}).items()}}
    if not out["verdicts"]:
        out.pop("verdicts")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, default=str)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(out))


# ════════════════════ 書く ════════════════════

PART_JA = {"G": "金（①）の時間帯", "W": "日本株の1週間（⑤）", "N": "NT倍率（⑥）"}


def _f(x, fmt):
    return "—" if x is None else fmt.format(x)


def render_md(out):
    L = ["# SR1 候補①⑤⑥を細かく分けた総当たり（古い期間で選び、新しい期間で1回だけ確かめる）", "",
         "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    for part in PARTS:
        d = (out.get("parts") or {}).get(part)
        if not d:
            continue
        c = d.get("counts") or {}
        L += [f"## {part}：{PART_JA[part]}（{d.get('stage')}）", "",
              f"- 形 {c.get('cells')}通り・選ぶ期間 {d['periods']['sel'][0]}〜{d['periods']['sel'][1]}・確かめる期間 {d['periods']['conf'][0]}〜{d['periods']['conf'][1]}",
              f"- 回数（最小・中央・最大）＝選ぶ期間 {c.get('sel_n_min_med_max')}・確かめる期間 {c.get('conf_n_min_med_max')}・"
              f"回数の足りる形＝選ぶ {c.get('cells_enough_sel')}・確かめる {c.get('cells_enough_conf')}",
              f"- 値の単位：{d.get('unit')}・道具の指紋 `{d['code_sha256'][:12]}`・形ごとの回数の指紋 `{d.get('ctx_sha')}`", ""]
        if d.get("stops"):
            L += ["### 🚨 check で止まった", ""] + [f"- {s}" for s in d["stops"]] + [""]
        if d.get("stage") == "audit_stopped":
            L += [f"### 🚨 点検で止まった：{d.get('note')}", ""]
        if d.get("stage") != "done":
            continue
        L += [f"### 選んだ5つと判定（片側 p < {ALPHA:.4f}）", "",
              "| 順 | 形 | 選ぶ期間 回・平均・勝率 | 確かめる期間 回・平均・t・勝率 | 100万円の月平均（確かめる期間・読むだけ） | 判定 |",
              "|---|---|---|---|---|---|"]
        for r in d["picked"]:
            s, k = r["sel"], r["conf"]
            L.append(f"| {r['rank']} | {r['name']} | {s['n']}・{_f(s['mean'], '{:+.4f}')}・{_f(s['win'], '{:.0%}')} | "
                     f"{k['n']}・{_f(k['mean'], '{:+.4f}')}・{_f(k['t'], '{:.2f}')}・{_f(k['win'], '{:.0%}')} | "
                     f"{_f(r['yen_month_conf'], '{:+,}円')} | {r['reason']} |")
        L += ["", f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", "",
              "### 読むだけ：全期間で勝率がいちばん高い形（後から見た値・判定には使わない）", "",
              "| 形 | 全期間の勝率 | 選ぶ期間 平均 | 確かめる期間 平均 |", "|---|---|---|---|"]
        for r in d["best_win_read"]:
            L.append(f"| {r['name']} | {r['win_all']:.1%} | {_f(r['sel']['mean'], '{:+.4f}')} | {_f(r['conf']['mean'], '{:+.4f}')} |")
        L.append("")
    return "\n".join(L) + "\n"


# ════════════════════ 部分ごとの材料 ════════════════════

def build(part, args):
    """→ (cells, extra〔点検の行〕, base〔金の相場全体の分〕)"""
    if part == "G":
        import nikkei_overnight_lab as L
        g = L.load_grid(args.bars)
        tr = g_trades(g)
        cells, _ = g_cells(tr)

        def base(name):
            h, H, side, wd = cells[name]["key"]
            return g_base(tr, H, side, wd, G_CONF)

        def extra(name):
            h, H, side, wd = cells[name]["key"]
            src = [x for x in tr[(h, H)] if (wd == "all" or x[1] == wd) and G_CONF[0] <= x[0] <= G_CONF[1]]
            return [{"study": f"{CID}-G", "market": "commodity", "symbol": "XAUUSD", "side": side,
                            "signal_time": f"{d}T{h:02d}:00:00+00:00", "entry_time": f"{d}T{h:02d}:00:00+00:00",
                            "exit_time": (dt.datetime(d.year, d.month, d.day, tzinfo=dt.timezone.utc) + dt.timedelta(hours=h + H, minutes=-1)).isoformat(),
                            "entry_price": E, "exit_price": X, "unit": "pct", "gross": round(side * (X - E) / E * 100, 6),
                            "cost": round(G_COST / E * 100, 6), "net": round((side * (X - E) - G_COST) / E * 100, 6), "exit_reason": "TIME",
                            "period": str(d.year)} for d, w, E, X in src]
        return cells, extra, base
    if part == "W":
        import weekly_reversal_lab as WR
        T, _ = WR.load_panel()
        rows = w_rows(T)
        cells = w_cells(rows)
        keys = {w_name(*k): k for k in rows}

        def extra(name):
            key = keys[name]
            r, hw = rows[key], key[3]
            return [{"study": f"{CID}-W", "market": "jp", "symbol": "basket", "side": 1,
                            "signal_time": f"{d}T15:30:00+09:00", "entry_time": f"{_next_bday(d, 1)}T09:00:00+09:00",
                            "exit_time": f"{_next_bday(d, 1 + 5 * hw)}T09:00:00+09:00", "entry_price": 100.0,
                            "exit_price": round(100.0 + v * 100 + W_COST[key[4]] * 100, 6), "unit": "pct",
                            "gross": round(v * 100 + W_COST[key[4]] * 100, 6), "cost": W_COST[key[4]] * 100, "net": round(v * 100, 6),
                            "exit_reason": "TIME", "period": str(d.year)} for d, v in r if W_CONF[0] <= d <= W_CONF[1]]
        return cells, extra, None
    import nt_ratio_lab as NT
    a, b = NT.fetch_adj(NT.NK), NT.fetch_adj(NT.TP)
    if not a or not b:
        raise SystemExit("🚨 値段が取れない（数えない・同じ mode で回し直す）")
    rows = n_rows(a, b)
    cells = n_cells(rows)
    keys = {n_name(*k): k for k in rows}

    def extra(name):
        key = keys[name]
        r, c = rows[key], n_cost(key[2])
        return [{"study": f"{CID}-N", "market": "index", "symbol": "1321-1306", "side": 1,
                        "signal_time": f"{s}T15:30:00+09:00", "entry_time": f"{i}T15:30:00+09:00", "exit_time": f"{o}T15:30:00+09:00",
                        "entry_price": 100.0, "exit_price": round(100.0 + v + c, 6), "unit": "pct", "gross": round(v + c, 6),
                        "cost": round(c, 6), "net": round(v, 6), "exit_reason": "TIME", "period": str(s.year)}
                       for s, v, i, o in r if N_CONF[0] <= s <= N_CONF[1]]
    return cells, extra, None


def _next_bday(d, n):
    x, k = d, 0
    while k < n:
        x += dt.timedelta(days=1)
        if x.weekday() < 5:
            k += 1
    return x


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--part", choices=PARTS, required=True)
    ap.add_argument("--bars", default="xau-bars")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    cells, extra, base = build(a.part, a)
    d = evaluate(a.part, a.mode, cells, extra=extra, base=base, waivers=w)
    print(f"{CID}-{a.part} {d.get('stage')}")
    if d.get("stops"):
        print("止まった：" + "／".join(d["stops"]))
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
