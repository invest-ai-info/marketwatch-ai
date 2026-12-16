# -*- coding: utf-8 -*-
"""CG1 ビットコインの「CME の窓」は埋まるか（細かく分けた 324通りから古い期間で5つ選び、新しい期間で1回だけ確かめる）。

2026-12-16 オーナー「自動売買で効きそうな新しい手法…細分化された手法を考えてください」→「おすすめ通りに登録して進めてください。」→「進めてください。」
決まりは PILLAR_PREREG.md「CG1」と下の定数に固定（この道具と部品の指紋が登録の文に無ければ数えない）。

値段：Dukascopy の BTCUSD 1時間足（売値と買値・btc_bars.py・actions/cache の btc-bars-*）。合図は中値、約定は買いは買値・売りは売値。
CME のビットコイン先物は金曜 16:00（シカゴ時間）に閉まり、日曜 17:00 に開く。その間もビットコインは動くので、開いたときに値の「窓」ができる。
- F＝金曜のシカゴ 15:00 に始まる足の中値の終値（無ければその週は数えない）
- S＝日曜のシカゴ 17:00 以降で最初に動いた足の中値の始値（月曜のシカゴ 17:00 までに無ければ数えない）。窓 g＝(S−F)/F
- 入る＝日曜 17:00 から「待つ時間」たった後で最初に動いた足の始値（買いは買値・売りは売値）
- 向き：埋める（g と逆）／乗る（g と同じ）
- 利確の値＝S から窓の幅 |S−F| の k 倍だけ、入る向きに進んだところ（埋める・k＝1 なら F に戻ったところ）。入るときにもう利確の値を越えていれば、その週は取引なし
- 損切りの値＝入った値から |S−F| の m 倍だけ逆に進んだところ（買いは売値・売りは買値で判定・1時間足の中で両方なら損切りが先・入った足の中は損切りだけ）
- 最長の持ち時間に届いたら、その前の最後の足の終値で出る（買いは売値・売りは買値）
- 費用＝売り買いの差（約定の値に入っている）＋持ち越しの費用 1日 0.05％（持った時間で日割り）

分ける項目（3×3×2×2×3×3＝324通り）：窓の大きさ（1％未満・1〜3％・3％以上）× 待つ時間（1・4・12時間）× 向き（埋める・乗る）
× 利確 k（0.5・1.0）× 損切り m（0.5・1.0・1.5）× 最長（24時間・72時間・その週の金曜のシカゴ 15:00）。
選ぶ期間＝日曜が 2017-12-17〜2021-12-26・確かめる期間＝2022-01-02〜2026-11-22。
選び方：選ぶ期間で回数 40 以上・費用後の平均がプラスの形を t の大きい順に5つ。判定：確かめる期間で回数 30 以上・平均プラス・片側 p < 0.05÷5。

実行: python cme_gap_lab.py check|run   （Actions の cme-gap-lab.yml から）
⚠️ 出力（cme-gap-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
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
CID = "CG1"
CODE_FILES = ("cme_gap_lab.py", "btc_bars.py")
OUT_JSON, OUT_MD = "cme-gap-lab.json", "cme-gap-lab.md"
TOP = 5
ALPHA = 0.05 / TOP
YEN = 1_000_000

SIZES = {"1％未満": (0.0, 0.01), "1〜3％": (0.01, 0.03), "3％以上": (0.03, None)}
WAITS = (1, 4, 12)
DIRS = ("埋める", "乗る")
TPK = (0.5, 1.0)
SLM = (0.5, 1.0, 1.5)
HOLDS = ("24時間", "72時間", "金曜まで")
FIN_DAY = 0.0005                  # 持ち越しの費用（1日・割合）
SEL = (dt.date(2017, 12, 17), dt.date(2021, 12, 26))
CONF = (dt.date(2022, 1, 2), dt.date(2026, 11, 22))
MIN_SEL, MIN_CONF = 40, 30
MISSING_MAX = 0.02
CT = ZoneInfo("America/Chicago")
UTC = dt.timezone.utc


def frame(df):
    A = {k: df[k].to_numpy(float) for k in ("bo", "bh", "bl", "bc", "ao", "ah", "al", "ac")}
    A["mo"], A["mc"] = (A["bo"] + A["ao"]) / 2, (A["bc"] + A["ac"]) / 2
    A["t"] = [x.to_pydatetime() for x in df.index]
    A["ts"] = np.array([x.timestamp() for x in A["t"]])
    return A


def ct(d, h):
    """シカゴの日 d・時 h → UTC の時刻"""
    return dt.datetime(d.year, d.month, d.day, h, tzinfo=CT).astimezone(UTC)


def first_at(A, when, until=None):
    """when 以降（until より前）で最初の足の添字"""
    i = int(np.searchsorted(A["ts"], when.timestamp()))
    if i >= len(A["ts"]) or (until is not None and A["ts"][i] >= until.timestamp()):
        return None
    return i


def last_before(A, when):
    """when より前に始まった最後の足の添字（その足の終わりは when 以前）"""
    i = int(np.searchsorted(A["ts"], when.timestamp() - 3600, side="right")) - 1
    return i if i >= 0 else None


def weeks(A):
    """→ [{日曜, F, S, g, 開いた足, 週の終わりの時刻}]"""
    out = []
    if not A["t"]:
        return out
    d = A["t"][0].astimezone(CT).date()
    d += dt.timedelta(days=(6 - d.weekday()) % 7)                     # 最初の日曜
    last = A["t"][-1].astimezone(CT).date()
    while d <= last:
        fri = d - dt.timedelta(days=2)
        kf = first_at(A, ct(fri, 15), ct(fri, 16))
        ks = first_at(A, ct(d, 17), ct(d + dt.timedelta(days=1), 17))
        if kf is not None and ks is not None:
            F, S = A["mc"][kf], A["mo"][ks]
            if F > 0 and S != F:
                out.append({"sun": d, "F": float(F), "S": float(S), "g": float((S - F) / F), "ks": ks,
                            "open": ct(d, 17), "fri_end": ct(d + dt.timedelta(days=5), 15) + dt.timedelta(hours=1)})
        d += dt.timedelta(days=7)
    return out


def size_of(g):
    a = abs(g)
    for k, (lo, hi) in SIZES.items():
        if a >= lo and (hi is None or a < hi):
            return k
    return None


def trade(A, w, wait, dname, k, m, hold):
    """→ (損益の割合, 入る足, 出る足, 入った値, 出た値, 理由) か None（入らない）"""
    sg = 1 if w["g"] > 0 else -1
    side = -sg if dname == "埋める" else sg
    i = first_at(A, w["open"] + dt.timedelta(hours=wait), w["fri_end"])
    if i is None:
        return None
    width = abs(w["S"] - w["F"])
    tp = w["S"] + side * k * width
    fill = A["ao"][i] if side == 1 else A["bo"][i]
    if (side == 1 and fill >= tp) or (side == -1 and fill <= tp):
        return None                                                  # もう利確の値を越えている
    sl = fill - side * m * width
    end = w["fri_end"] if hold == "金曜まで" else min(w["fri_end"], A["t"][i] + dt.timedelta(hours=24 if hold == "24時間" else 72))
    kmax = last_before(A, end)
    if kmax is None or kmax < i:
        return None
    for j in range(i, kmax + 1):
        if side == 1:
            o, h, l = A["bo"][j], A["bh"][j], A["bl"][j]
            if l <= sl:
                px, why = (min(sl, o) if j > i else sl), "SL"
                break
            if j > i and h >= tp:
                px, why = (max(tp, o) if o >= tp else tp), "TP"
                break
        else:
            o, h, l = A["ao"][j], A["ah"][j], A["al"][j]
            if h >= sl:
                px, why = (max(sl, o) if j > i else sl), "SL"
                break
            if j > i and l <= tp:
                px, why = (min(tp, o) if o <= tp else tp), "TP"
                break
    else:
        j = kmax
        px, why = (A["bc"][j] if side == 1 else A["ac"][j]), "TIME"
    days = (A["ts"][j] + 3600 - A["ts"][i]) / 86400
    pnl = side * (px - fill) / fill - FIN_DAY * days
    return float(pnl), i, j, float(fill), float(px), why, side


def name_of(sz, wait, dname, k, m, hold):
    return f"窓{sz}・{wait}時間待つ・{dname}・利確{k}倍・損切り{m}倍・最長{hold}"


def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else None, "t": None, "p": None, "win": float((x > 0).mean()) if n else None}
    mu, sd = x.mean(), x.std(ddof=1)
    t = mu / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": float(mu), "t": float(t), "p": float(0.5 * math.erfc(t / math.sqrt(2))), "win": float((x > 0).mean())}


def all_trades(A, ws):
    """→ {名前: [(日曜, 損益％, 記録)]}"""
    out = {}
    for sz in SIZES:
        for wait in WAITS:
            for dn in DIRS:
                for k in TPK:
                    for m in SLM:
                        for hold in HOLDS:
                            out[name_of(sz, wait, dn, k, m, hold)] = []
    for w in ws:
        sz = size_of(w["g"])
        for wait in WAITS:
            for dn in DIRS:
                for k in TPK:
                    for m in SLM:
                        for hold in HOLDS:
                            r = trade(A, w, wait, dn, k, m, hold)
                            if r:
                                out[name_of(sz, wait, dn, k, m, hold)].append((w["sun"], r[0] * 100, r))
    return out


def cells_of(tr):
    cells = {}
    for nm, rows in tr.items():
        a = [v for d, v, _ in rows if SEL[0] <= d <= SEL[1]]
        b = [v for d, v, _ in rows if CONF[0] <= d <= CONF[1]]
        cells[nm] = {"sel": stats(a), "conf": stats(b)}
    return cells


def pick(cells, top=TOP):
    ok = [(k, c) for k, c in cells.items() if c["sel"]["n"] >= MIN_SEL and (c["sel"]["mean"] or 0) > 0 and c["sel"]["t"] is not None]
    ok.sort(key=lambda kc: (-kc[1]["sel"]["t"], kc[0]))
    return [k for k, _ in ok[:top]]


def judge(c):
    s = c["conf"]
    if s["n"] < MIN_CONF:
        return "stop", f"✕ 確かめる期間の回数が足りない（{s['n']}＜{MIN_CONF}）"
    msg = f"確かめる期間 {s['n']}回・費用後 {s['mean']:+.3f}％・t {s['t']:.2f}・片側 p {s['p']:.4f}・勝率 {s['win']:.0%}"
    if s["mean"] <= 0:
        return "stop", f"✕ 費用後マイナス（{msg}）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（{msg}≧{ALPHA:.3f}）"
    return "go", f"✅ 確かめる期間もプラス（{msg}）"


def monthly_yen(s):
    if not s["n"] or s["mean"] is None:
        return None
    return round(s["mean"] / 100 * s["n"] / ((CONF[1] - CONF[0]).days / 30.4375) * YEN)


def code_sha():
    h = hashlib.sha256()
    for nm in CODE_FILES:
        with open(os.path.join(HERE, nm), "rb") as f:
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


def audit_rows(picked, tr, A):
    out = []
    for rank, nm in enumerate(picked, 1):
        for d, v, r in tr[nm]:
            if not (CONF[0] <= d <= CONF[1]):
                continue
            pnl, i, j, fill, px, why, side = r
            out.append({"study": CID, "market": "crypto", "symbol": f"BTCUSD#{rank}", "side": side,
                        "signal_time": A["t"][i].isoformat(), "entry_time": A["t"][i].isoformat(),
                        "exit_time": (A["t"][j] + dt.timedelta(minutes=59)).isoformat(), "entry_price": fill, "exit_price": px,
                        "unit": "pct", "gross": round(v, 6), "cost": 0.0, "net": round(v, 6), "exit_reason": why, "period": str(d.year)})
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
    for rank, nm in enumerate(picked, 1):
        c = cells[nm]
        st, why = judge(c)
        res.append({"rank": rank, "name": nm, "sel": c["sel"], "conf": c["conf"], "status": st, "reason": why,
                    "yen_month_conf": monthly_yen(c["conf"])})
    allw = []
    for nm, c in cells.items():
        if c["sel"]["n"] >= MIN_SEL and c["conf"]["n"] >= MIN_CONF:
            n = c["sel"]["n"] + c["conf"]["n"]
            allw.append(((c["sel"]["win"] * c["sel"]["n"] + c["conf"]["win"] * c["conf"]["n"]) / n, nm, c))
    allw.sort(key=lambda x: (-x[0], x[1]))
    d.update(stage="done", picked=res, audit_fingerprint=(aud or {}).get("fingerprint", "")[:12],
             audit_flags=[f["check"] for f in (aud or {}).get("findings", [])],
             best_win_read=[{"name": n, "win_all": round(w, 4), "sel": c["sel"], "conf": c["conf"]} for w, n, c in allw[:5]],
             verdicts={f"CG{r['rank']}": {"status": r["status"], "decided_on": now.date().isoformat(), "n": r["conf"]["n"],
                                          "mean": None if r["conf"]["mean"] is None else round(r["conf"]["mean"] / 100, 7),
                                          "lo": None, "hi": None, "t": r["conf"]["t"], "p": r["conf"]["p"], "reason": r["reason"]}
                       for r in res},
             titles={f"CG{r['rank']}": r["name"] for r in res})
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
    c, cov = d.get("counts") or {}, d.get("coverage") or {}
    L = ["# CG1 ビットコインの CME の窓は埋まるか（324通り・古い期間で選び、新しい期間で1回だけ確かめる）", "",
         "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません",
         f"- 段階 {d.get('stage')}・形 {c.get('cells')}通り・選ぶ期間 {d['periods']['sel'][0]}〜{d['periods']['sel'][1]}・確かめる期間 {d['periods']['conf'][0]}〜{d['periods']['conf'][1]}",
         f"- 回数（最小・中央・最大）＝選ぶ期間 {c.get('sel_n_min_med_max')}・確かめる期間 {c.get('conf_n_min_med_max')}・回数の足りる形＝選ぶ {c.get('cells_enough_sel')}・確かめる {c.get('cells_enough_conf')}",
         f"- 置き場に無い月の割合 {cov.get('missing_ratio', 0):.2%}・数えた週 {cov.get('weeks')}（窓の大きさ別 {cov.get('by_size')}）・データの終わり {cov.get('last')}",
         f"- 値の単位：％／回（売り買いの差と持ち越しの費用を引いたあと）・道具の指紋 `{d['code_sha256'][:12]}`・形ごとの回数の指紋 `{d.get('ctx_sha')}`", ""]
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
        L.append(f"| {r['rank']} | {r['name']} | {s['n']}・{_f(s['mean'], '{:+.3f}')}・{_f(s['win'], '{:.0%}')} | "
                 f"{k['n']}・{_f(k['mean'], '{:+.3f}')}・{_f(k['t'], '{:.2f}')}・{_f(k['win'], '{:.0%}')} | "
                 f"{_f(r['yen_month_conf'], '{:+,}円')} | {r['reason']} |")
    L += ["", f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", "",
          "## 読むだけ：全期間で勝率がいちばん高い形（後から見た値・判定には使わない）", "",
          "| 形 | 全期間の勝率 | 選ぶ期間 平均％ | 確かめる期間 平均％ |", "|---|---|---|---|"]
    for r in d["best_win_read"]:
        L.append(f"| {r['name']} | {r['win_all']:.1%} | {_f(r['sel']['mean'], '{:+.3f}')} | {_f(r['conf']['mean'], '{:+.3f}')} |")
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[])
    a = ap.parse_args(argv)
    wv = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    import btc_bars as BB
    df = BB.load()
    if df.empty:
        raise SystemExit("🚨 BTC の値段が置き場に無い（btc-bars-cache.yml を先に）")
    cov = BB.coverage()
    tot = sum(v["want"] for v in cov.values())
    miss = 1 - sum(v["have"] for v in cov.values()) / tot if tot else 1.0
    A = frame(df)
    ws = [w for w in weeks(A) if SEL[0] <= w["sun"] <= CONF[1]]
    by = {k: sum(1 for w in ws if size_of(w["g"]) == k) for k in SIZES}
    tr = all_trades(A, ws)
    cells = cells_of(tr)
    d = evaluate(a.mode, cells, {"missing_ratio": round(miss, 4), "weeks": len(ws), "by_size": by, "last": str(A["t"][-1])},
                 audit=lambda p: audit_rows(p, tr, A), waivers=wv)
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
