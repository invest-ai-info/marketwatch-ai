# -*- coding: utf-8 -*-
"""WB1 前の週の高値・安値ブレイク（為替12ペア・細かく分けた総当たり・古い期間で5つ選び、新しい期間で1回だけ確かめる）。

2026-12-16 オーナー「自動売買で効きそうな新しい手法…時間帯や銘柄、曜日利幅や損切りなど…細分化された手法」→「おすすめ通りに登録して進めてください。」
決まりは PILLAR_PREREG.md「WB1」と下の定数に固定（この道具と部品の指紋が登録の文に無ければ数えない）。

値段：為替の置き場（fx-bars-cache.yml・Dukascopy の1時間足・**売値と買値の両方**）。SR1 の教訓どおり、合図は中値（売値と買値の平均）で見て、
買いは買値・売りは売値で約定させる（売り買いの差はそのまま費用になる）。さらに逆指値で入る・損切りで出るときは 0.5pips 滑るとする。

1つの週（NY 17:00 の日曜〜金曜）・1つのペアで、前の週（同じ区切り）の中値の高値 H・安値 L・値幅 R＝H−L を使う。
- 順張り：今週はじめて中値の高値が H を超えた足（安値が L を下回った足）で、その向きに逆指値で入る（約定＝H か足の始値の悪いほう＋差の半分）。
  同じ足で両方を抜けたら、その週は見送り。
- だまし：今週はじめて H（か L）を抜けたあと、中値の終値が H の内側に戻った最初の足の次の足の始値で、抜けたのと逆の向きに入る。
  はじめて抜けた足で両方を抜けたら見送り。戻らなければ取引なし。
- どちらも「その週のはじめての合図」だけを数える（合図の足が、下の曜日・時間帯の外なら、その形ではその週は取引なし＝後の合図を探さない）。
- 入らない足：NY 17:00 に始まる足（毎日の開き直し）と、週の最初の2本（NY 日曜 17:00・18:00）。
- 出る：利確（入った値から R×利幅）・損切り（R×損切り幅）・どちらにも届かなければ金曜の NY 15:00 に始まる足の終値（週をまたがない）。
  1時間足の中で利確と損切りの両方に届いたら損切りが先とする。入った足の中は損切りだけ見る（利確は次の足から）。

分ける項目（12×2×2×4×3×3＝1,728通り）：
- ペア 12（fx_bars.PAIRS）× 入り方（順張り・だまし）× 曜日（月〜水だけ・全部）
- 時間帯（合図の足の始まりの日本時間）：東京 9〜14時台・ロンドン 16〜20時台・NY 21〜翌1時台・全部
- 利幅 R×（0.25・0.5・1.0）× 損切り R×（0.25・0.5・1.0）

選ぶ期間＝週の月曜が 2012-01-09〜2019-12-30・確かめる期間＝2020-01-06〜2026-11-23。
選び方：選ぶ期間で回数 80 以上・費用後の平均がプラスの形を t の大きい順に5つ。
判定（5つそれぞれ）：確かめる期間で回数 60 以上・費用後の平均がプラス・片側 p < 0.05÷5。
勝率・100万円あたりの月平均は読むだけ（判定に使わない）。

実行: python week_break_lab.py check|run   （Actions の week-break-lab.yml から）
⚠️ 出力（week-break-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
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
CID = "WB1"
CODE_FILES = ("week_break_lab.py", "fx_bars.py")
OUT_JSON, OUT_MD = "week-break-lab.json", "week-break-lab.md"
TOP = 5
ALPHA = 0.05 / TOP
YEN = 1_000_000

KINDS = ("順張り", "だまし")
DAYS = ("月〜水", "全部")
SESSIONS = {"東京": (9, 10, 11, 12, 13, 14), "ロンドン": (16, 17, 18, 19, 20), "NY": (21, 22, 23, 0, 1), "全部": None}
TPS = (0.25, 0.5, 1.0)
SLS = (0.25, 0.5, 1.0)
SLIP_PIPS = 0.5
SEL = (dt.date(2012, 1, 9), dt.date(2019, 12, 30))
CONF = (dt.date(2020, 1, 6), dt.date(2026, 11, 23))
MIN_SEL, MIN_CONF = 80, 60
MIN_BARS_PREV = 80                 # 前の週の足がこれより少なければ（祝日の週など）その週は数えない
MISSING_MAX = 0.02
NY = ZoneInfo("America/New_York")
JST = ZoneInfo("Asia/Tokyo")


# ════════════════════ 週と足 ════════════════════

def week_parts(ts_utc):
    """UTC の時刻 → (週の月曜, 週の中の曜日 0=月, NY の時, NY の曜日, 日本時間の時)。週は NY 17:00 の日曜に始まる"""
    ny = ts_utc.astimezone(NY)
    sh = ny + dt.timedelta(hours=7)
    d = sh.date()
    return d - dt.timedelta(days=d.weekday()), d.weekday(), ny.hour, ny.weekday(), ts_utc.astimezone(JST).hour


def frame(df):
    """fx_bars.load の DataFrame → 計算用の配列（UTC の時刻・中値・売値・買値・週の区切り）"""
    t = [x.to_pydatetime() for x in df.index]
    parts = [week_parts(x) for x in t]
    A = {k: df[k].to_numpy(float) for k in ("bo", "bh", "bl", "bc", "ao", "ah", "al", "ac")}
    A["mo"], A["mh"], A["ml"], A["mc"] = ((A["b" + k] + A["a" + k]) / 2 for k in ("o", "h", "l", "c"))
    A["t"] = t
    A["week"] = [p[0] for p in parts]
    A["wd"] = np.array([p[1] for p in parts])
    A["nyh"] = np.array([p[2] for p in parts])
    A["nywd"] = np.array([p[3] for p in parts])
    A["jsth"] = np.array([p[4] for p in parts])
    return A


def week_slices(A):
    """→ [(週の月曜, 始まりの添字, 終わりの添字)]（時刻の順）"""
    out, s = [], 0
    w = A["week"]
    for i in range(1, len(w) + 1):
        if i == len(w) or w[i] != w[s]:
            out.append((w[s], s, i))
            s = i
    return out


def blocked(A, i, s):
    """入らない足：NY 17:00 に始まる足・週の最初の2本"""
    return A["nyh"][i] == 17 or i - s < 2


def last_bar(A, s, e):
    """金曜の NY 15:00 に始まる足（無ければ金曜の NY 15:00 より前の最後の足）。無ければ None"""
    k = None
    for i in range(s, e):
        if A["nywd"][i] == 4 and A["nyh"][i] <= 15:
            k = i
    if k is None or A["nyh"][k] < 12:
        return None
    return k


# ════════════════════ 合図 ════════════════════

def events(A, pip):
    """→ [{週, 入り方, 向き, 入る足, 約定の値, R, 出る足の上限, 合図の曜日, 合図の日本時間}]（ペア1つ・週ごとに入り方ごと1つまで）"""
    out = []
    sl = week_slices(A)
    for j in range(1, len(sl)):
        w, s, e = sl[j]
        pw, ps, pe = sl[j - 1]
        if (w - pw).days != 7 or pe - ps < MIN_BARS_PREV:
            continue
        H, L = float(A["mh"][ps:pe].max()), float(A["ml"][ps:pe].min())
        R = H - L
        k_end = last_bar(A, s, e)
        if R <= 0 or k_end is None:
            continue
        first = None
        for i in range(s, k_end + 1):
            up, dn = A["mh"][i] > H, A["ml"][i] < L
            if up or dn:
                first = (i, up, dn)
                break
        if first is None:
            continue
        i, up, dn = first
        if up and dn:
            continue
        side = 1 if up else -1
        # 順張り
        if i < k_end:
            sp = max(A["ao"][i] - A["bo"][i], A["ac"][i] - A["bc"][i])
            lvl = H if side == 1 else L
            mid = max(lvl, A["mo"][i]) if side == 1 else min(lvl, A["mo"][i])
            fill = mid + side * (sp / 2 + SLIP_PIPS * pip)
            out.append({"week": w, "kind": "順張り", "side": side, "i": i, "fill": float(fill), "R": R, "k_end": k_end,
                        "wd": int(A["wd"][i]), "jsth": int(A["jsth"][i]), "blocked": blocked(A, i, s)})
        # だまし（逆向きに入る）
        lvl = H if side == 1 else L
        for r in range(i, k_end):
            back = A["mc"][r] < lvl if side == 1 else A["mc"][r] > lvl
            if back:
                q = r + 1
                if q >= k_end:
                    break
                fill = A["bo"][q] if side == 1 else A["ao"][q]          # 逆向き：上抜けのだましは売り（売値）
                out.append({"week": w, "kind": "だまし", "side": -side, "i": q, "fill": float(fill), "R": R, "k_end": k_end,
                            "wd": int(A["wd"][q]), "jsth": int(A["jsth"][q]), "blocked": blocked(A, q, s)})
                break
    return out


def exit_of(A, ev, tp, sl, pip):
    """→ (出る足, 出る値, 理由)。買いは売値・売りは買値で出る。損切りは 0.5pips 滑る"""
    side, fill, R, i, k_end = ev["side"], ev["fill"], ev["R"], ev["i"], ev["k_end"]
    TP, SL = fill + side * tp * R, fill - side * sl * R
    slip = SLIP_PIPS * pip
    for k in range(i, k_end + 1):
        if side == 1:
            o, h, l = A["bo"][k], A["bh"][k], A["bl"][k]
            if l <= SL:
                px = min(SL, o) if k > i else SL
                return k, float(px - slip), "SL"
            if k > i and h >= TP:
                return k, float(max(TP, o) if o >= TP else TP), "TP"
        else:
            o, h, l = A["ao"][k], A["ah"][k], A["al"][k]
            if h >= SL:
                px = max(SL, o) if k > i else SL
                return k, float(px + slip), "SL"
            if k > i and l <= TP:
                return k, float(min(TP, o) if o <= TP else TP), "TP"
    k = k_end
    return k, float(A["bc"][k] if side == 1 else A["ac"][k]), "TIME"


def in_cell(ev, days, sess):
    if ev["blocked"]:
        return False
    if days == "月〜水" and ev["wd"] > 2:
        return False
    hrs = SESSIONS[sess]
    return hrs is None or ev["jsth"] in hrs


def trades(pair, A, evs):
    """→ {(入り方, tp, sl): [(週, 損益％, 事件, 出る足, 出る値, 理由)]}"""
    import fx_bars as FB
    pip = FB.pip(pair)
    out = {}
    for ev in evs:
        for tp in TPS:
            for sl in SLS:
                k, px, why = exit_of(A, ev, tp, sl, pip)
                pnl = ev["side"] * (px - ev["fill"]) / ev["fill"] * 100
                out.setdefault((ev["kind"], tp, sl), []).append((ev["week"], pnl, ev, k, px, why))
    return out


def cell_name(pair, kind, days, sess, tp, sl):
    return f"{pair}・{kind}・{days}・{sess}・利幅{tp}R・損切り{sl}R"


def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else None, "t": None, "p": None, "win": float((x > 0).mean()) if n else None}
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": float(m), "t": float(t), "p": float(0.5 * math.erfc(t / math.sqrt(2))), "win": float((x > 0).mean())}


def cells_of(tr_by_pair):
    """tr_by_pair＝{ペア: trades()} → {名前: {key, sel, conf}}"""
    cells = {}
    for pair, tr in tr_by_pair.items():
        for (kind, tp, sl), rows in tr.items():
            for days in DAYS:
                for sess in SESSIONS:
                    sub = [(w, v) for w, v, ev, *_ in rows if in_cell(ev, days, sess)]
                    a = [v for w, v in sub if SEL[0] <= w <= SEL[1]]
                    b = [v for w, v in sub if CONF[0] <= w <= CONF[1]]
                    cells[cell_name(pair, kind, days, sess, tp, sl)] = {"key": [pair, kind, days, sess, tp, sl],
                                                                        "sel": stats(a), "conf": stats(b)}
    for pair in tr_by_pair:
        for kind in KINDS:
            for days in DAYS:
                for sess in SESSIONS:
                    for tp in TPS:
                        for sl in SLS:
                            nm = cell_name(pair, kind, days, sess, tp, sl)
                            cells.setdefault(nm, {"key": [pair, kind, days, sess, tp, sl], "sel": stats([]), "conf": stats([])})
    return cells


def pick(cells, top=TOP):
    ok = [(k, c) for k, c in cells.items() if c["sel"]["n"] >= MIN_SEL and (c["sel"]["mean"] or 0) > 0 and c["sel"]["t"] is not None]
    ok.sort(key=lambda kc: (-kc[1]["sel"]["t"], kc[0]))
    return [k for k, _ in ok[:top]]


def judge(c):
    s = c["conf"]
    if s["n"] < MIN_CONF:
        return "stop", f"✕ 確かめる期間の回数が足りない（{s['n']}＜{MIN_CONF}）"
    m = f"確かめる期間 {s['n']}回・費用後 {s['mean']:+.4f}％・t {s['t']:.2f}・片側 p {s['p']:.4f}・勝率 {s['win']:.0%}"
    if s["mean"] <= 0:
        return "stop", f"✕ 費用後マイナス（{m}）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（{m}≧{ALPHA:.3f}）"
    return "go", f"✅ 確かめる期間もプラス（{m}）"


def monthly_yen(s):
    if not s["n"] or s["mean"] is None:
        return None
    months = (CONF[1] - CONF[0]).days / 30.4375
    return round(s["mean"] / 100 * s["n"] / months * YEN)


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


def counts_of(cells):
    ns = np.array([c["sel"]["n"] for c in cells.values()])
    nc = np.array([c["conf"]["n"] for c in cells.values()])
    return {"cells": len(cells), "sel_n_min_med_max": [int(ns.min()), int(np.median(ns)), int(ns.max())],
            "conf_n_min_med_max": [int(nc.min()), int(np.median(nc)), int(nc.max())],
            "cells_enough_sel": int((ns >= MIN_SEL).sum()), "cells_enough_conf": int((nc >= MIN_CONF).sum())}


def ctx_sha(cells):
    s = "|".join(f"{k}:{c['sel']['n']}:{c['conf']['n']}" for k, c in sorted(cells.items()))
    return hashlib.sha256(s.encode()).hexdigest()[:12]


def audit_rows(picked, tr_by_pair, A_by_pair, cells):
    """選んだ形の確かめる期間の取引（点検に渡す）。形どうしは同じ取引を含むので、銘柄の名前に順位を付けて分ける"""
    out = []
    for rank, name in enumerate(picked, 1):
        pair, kind, days, sess, tp, sl = cells[name]["key"]
        A = A_by_pair[pair]
        for w, v, ev, k, px, why in tr_by_pair[pair][(kind, tp, sl)]:
            if not (CONF[0] <= w <= CONF[1] and in_cell(ev, days, sess)):
                continue
            ti = A["t"][ev["i"]]
            te = A["t"][k] + dt.timedelta(minutes=59)
            out.append({"study": CID, "market": "fx", "symbol": f"{pair}#{rank}", "side": ev["side"],
                        "signal_time": ti.isoformat(), "entry_time": ti.isoformat(), "exit_time": te.isoformat(),
                        "entry_price": ev["fill"], "exit_price": px, "unit": "pct", "gross": round(v, 6), "cost": 0.0,
                        "net": round(v, 6), "exit_reason": why, "period": str(w.year)})
    return out


def evaluate(mode, cells, coverage, audit=None, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done":
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    d = {"kind": "backtest", "study": CID, "code_sha256": code_sha(), "prereg_sha256": pre_sha,
         "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "ctx_sha": ctx_sha(cells), "counts": counts_of(cells),
         "coverage": coverage, "periods": {"sel": [str(SEL[0]), str(SEL[1])], "conf": [str(CONF[0]), str(CONF[1])]}}
    if mode == "check":
        stops = []
        if coverage["missing_ratio"] > MISSING_MAX:
            stops.append(f"置き場に無い月の割合 {coverage['missing_ratio']:.1%}＞{MISSING_MAX:.0%}")
        if d["counts"]["cells_enough_sel"] < TOP:
            stops.append(f"選ぶ期間で回数の足りる形が {d['counts']['cells_enough_sel']}＜{TOP}")
        d.update(stage="check_stopped" if stops else "checked", stops=stops)
        save(d, out_json, out_md)
        return d
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != d["ctx_sha"]:
        raise SystemExit("🚨 形ごとの回数が check のときと違う＝check からやり直す")
    picked = pick(cells)
    import result_audit as RA
    try:
        aud = RA.gate(audit(picked), RA.Context(kind="trade", one_at_a_time=False), CID, root=root, waivers=waivers) if audit else None
    except RA.AuditError as ex:
        d.update(stage="audit_stopped", note=str(ex))
        save(d, out_json, out_md)
        return d
    res = []
    for rank, name in enumerate(picked, 1):
        c = cells[name]
        status, reason = judge(c)
        res.append({"rank": rank, "name": name, "key": c["key"], "sel": c["sel"], "conf": c["conf"],
                    "status": status, "reason": reason, "yen_month_conf": monthly_yen(c["conf"])})
    allw = []
    for name, c in cells.items():
        if c["sel"]["n"] >= MIN_SEL and c["conf"]["n"] >= MIN_CONF:
            n = c["sel"]["n"] + c["conf"]["n"]
            allw.append(((c["sel"]["win"] * c["sel"]["n"] + c["conf"]["win"] * c["conf"]["n"]) / n, name, c))
    allw.sort(key=lambda x: (-x[0], x[1]))
    d.update(stage="done", picked=res, audit_fingerprint=(aud or {}).get("fingerprint", "")[:12],
             audit_flags=[f["check"] for f in (aud or {}).get("findings", [])],
             best_win_read=[{"name": n, "win_all": round(w, 4), "sel": c["sel"], "conf": c["conf"]} for w, n, c in allw[:5]],
             verdicts={f"WB{r['rank']}": {"status": r["status"], "decided_on": now.date().isoformat(), "n": r["conf"]["n"],
                                          "mean": None if r["conf"]["mean"] is None else round(r["conf"]["mean"] / 100, 7),
                                          "lo": None, "hi": None, "t": r["conf"]["t"], "p": r["conf"]["p"], "reason": r["reason"]}
                       for r in res},
             titles={f"WB{r['rank']}": r["name"] for r in res})
    save(d, out_json, out_md)
    return d


def save(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _f(x, fmt):
    return "—" if x is None else fmt.format(x)


def render_md(d):
    c = d.get("counts") or {}
    cov = d.get("coverage") or {}
    L = ["# WB1 前の週の高値・安値ブレイク（為替12ペア・1,728通り・古い期間で選び、新しい期間で1回だけ確かめる）", "",
         "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません",
         f"- 段階 {d.get('stage')}・形 {c.get('cells')}通り・選ぶ期間 {d['periods']['sel'][0]}〜{d['periods']['sel'][1]}・確かめる期間 {d['periods']['conf'][0]}〜{d['periods']['conf'][1]}",
         f"- 回数（最小・中央・最大）＝選ぶ期間 {c.get('sel_n_min_med_max')}・確かめる期間 {c.get('conf_n_min_med_max')}・回数の足りる形＝選ぶ {c.get('cells_enough_sel')}・確かめる {c.get('cells_enough_conf')}",
         f"- 置き場に無い月の割合 {cov.get('missing_ratio', 0):.2%}・データの終わり {cov.get('last')}・週の合図の数 {cov.get('events')}",
         f"- 値の単位：％／回（入った値に対して・売り買いの差と滑りを引いたあと）・道具の指紋 `{d['code_sha256'][:12]}`・形ごとの回数の指紋 `{d.get('ctx_sha')}`", ""]
    if d.get("stops"):
        L += ["## 🚨 check で止まった", ""] + [f"- {s}" for s in d["stops"]] + [""]
    if d.get("stage") == "audit_stopped":
        L += [f"## 🚨 点検で止まった：{d.get('note')}", ""]
    if d.get("stage") != "done":
        return "\n".join(L) + "\n"
    L += [f"## 選んだ5つと判定（片側 p < {ALPHA:.3f}）", "",
          "| 順 | 形 | 選ぶ期間 回・平均％・勝率 | 確かめる期間 回・平均％・t・勝率 | 100万円の月平均（確かめる期間・読むだけ） | 判定 |",
          "|---|---|---|---|---|---|"]
    for r in d["picked"]:
        s, k = r["sel"], r["conf"]
        L.append(f"| {r['rank']} | {r['name']} | {s['n']}・{_f(s['mean'], '{:+.4f}')}・{_f(s['win'], '{:.0%}')} | "
                 f"{k['n']}・{_f(k['mean'], '{:+.4f}')}・{_f(k['t'], '{:.2f}')}・{_f(k['win'], '{:.0%}')} | "
                 f"{_f(r['yen_month_conf'], '{:+,}円')} | {r['reason']} |")
    L += ["", f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", "",
          "## 読むだけ：全期間で勝率がいちばん高い形（後から見た値・判定には使わない）", "",
          "| 形 | 全期間の勝率 | 選ぶ期間 平均％ | 確かめる期間 平均％ |", "|---|---|---|---|"]
    for r in d["best_win_read"]:
        L.append(f"| {r['name']} | {r['win_all']:.1%} | {_f(r['sel']['mean'], '{:+.4f}')} | {_f(r['conf']['mean'], '{:+.4f}')} |")
    return "\n".join(L) + "\n"


def build(log=print):
    import fx_bars as FB
    cov = FB.coverage()
    tr_by_pair, A_by_pair, nev, last = {}, {}, 0, None
    for pair in FB.PAIRS:
        df = FB.load(pair)
        if df.empty:
            raise SystemExit(f"🚨 {pair} の値段が置き場に無い（fx-bars-cache.yml を先に）")
        A = frame(df)
        evs = events(A, FB.pip(pair))
        nev += len(evs)
        last = max(last or A["t"][-1], A["t"][-1])
        tr_by_pair[pair], A_by_pair[pair] = trades(pair, A, evs), A
        log(f"  {pair}: 足 {len(df)}・合図 {len(evs)}")
    miss = _missing_ratio(cov)
    return tr_by_pair, A_by_pair, {"missing_ratio": miss, "last": str(last), "events": nev}


def _missing_ratio(cov):
    """fx_bars.coverage() の戻り値 → 置き場に無い（ペア・月・売値買値）の割合"""
    try:
        tot = sum(v.get("want", 0) for v in cov.values())
        have = sum(v.get("have", 0) for v in cov.values())
        return 0.0 if not tot else round(1 - have / tot, 4)
    except AttributeError:
        return 0.0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    tr, A, cov = build(log=lambda s: print(s, flush=True))
    cells = cells_of(tr)
    d = evaluate(a.mode, cells, cov, audit=lambda picked: audit_rows(picked, tr, A, cells), waivers=w)
    print(f"{CID} {d.get('stage')}")
    if d.get("stops"):
        print("止まった：" + "／".join(d["stops"]))
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
