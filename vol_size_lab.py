# -*- coding: utf-8 -*-
"""VM1 日経225先物の夜持ち（NR10）で、直近の値動きの大きさに合わせて枚数を変えると、変えない場合より良くなるか
（Q1＝平日の晩ぜんぶ・Q2＝月曜の晩だけ・2021〜2026年・1回だけ）。

2026-12-15 オーナー「自動売買で効きそうな新しい手法を考えてください」→ 候補②「値動きの大きさで枚数を変える」→
「おすすめ通りに登録して進めてください」。決まりは PILLAR_PREREG.md「VM1」と下の定数に固定（この道具と部品
nikkei_overnight_lab.py・nikkei_random_lab.py を合わせた指紋が登録の文に無ければ数えない）。

決まり：
- 晩と値段＝NR10 とまったく同じ（nikkei_overnight_lab の measure／legs をそのまま呼ぶ・平日の晩・費用 1点）。晩の並びの指紋が
  NR10 の check（7a595de1e0f0）と違えば止まる。
- 値動きの大きさ σ＝その晩より前の、数えられる平日の晩 20晩の「費用前の1晩の動き（％）」の二乗の平均の平方根（その晩は入れない）。
  最初の 20晩は枚数が決まらないので、どちらの側にも入れない。
- 重み w＝min(2, 1.0 ÷ σ)（＝1晩 1.0％ の動きをねらう・上限 2倍）。変える側の1晩＝w × 費用後の損益率、変えない側＝費用後の損益率。
- 判定（問いごと）：変える側を変えない側に当てはめた直線の切片 α（＝同じ向きの賭けの分を引いた残り）がプラスで片側 p < 0.025、
  かつ 3つの2年のどれでも「平均÷ばらつき」が変えない側より大きい。
- 読むだけ：100万円から借りずに回す（持つ額＝口座の額 × w÷2／変えない側は口座の額 × w の平均÷2＝平均の持つ額をそろえる）・
  振り返る晩の数（10・40・60）・上限（1.5・3）。

実行: python vol_size_lab.py check|run --bars nkn-bars   （Actions の vol-size-lab.yml から）
⚠️ 出力（vol-size-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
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
CID = "VM1"
CODE_FILES = ("vol_size_lab.py", "nikkei_overnight_lab.py", "nikkei_random_lab.py")
OUT_JSON, OUT_MD = "vol-size-lab.json", "vol-size-lab.md"
NR10_CTX = "7a595de1e0f0"       # NR10 の check の晩の並びと値のある晩の指紋
LOOKBACK = 20
TARGET = 1.0                    # ねらう1晩の動き（％）
CAP = 2.0                       # 重みの上限
LOOKBACK_READ = (10, 40, 60)
CAP_READ = (1.5, 3.0)
COST = L.COST                   # 1点（先物の板寄せ・NR10 と同じ）
COST_READ = 14.0                # 読むだけ：CFD
ALPHA = 0.025                   # 問いが2つ＝0.05÷2
MIN_N = {"Q1": 500, "Q2": 200}
BLOCKS = L.BLOCKS
QS = ("Q1", "Q2")
TITLES = {
    "Q1": "日経225先物の夜持ち（日中の引けで買い、次の朝 8:45 の寄りで売る・平日の晩ぜんぶ）で、直近20晩の値動きの大きさに合わせて"
          "枚数を変えると、変えない場合より良くなるか（重み＝min(2, 1.0％÷直近の動き)・費用 1点・2021〜2026年・1回だけ）",
    "Q2": "同じことを月曜の晩だけで（値動きの大きさは直近の平日の晩 20晩から・費用 1点・2021〜2026年・1回だけ）",
}
START_YEN, YEN_PER_PT = 1_000_000, 10


# ════════════════════ 晩・重み ════════════════════

def series(g, tse, cost=COST):
    """NR10 と同じ平日の晩 → (晩の一覧, 費用前の点, 入った値, 費用前％, 費用後％)"""
    M = L.measure(g, L.nights(sorted(tse)))
    rows, p, e = L.legs(M, "E", "X")
    return M, rows, p, e, p / e * 100.0, (p - cost) / e * 100.0


def sigma(gross, lookback=LOOKBACK):
    """その晩より前の lookback 晩の動き（％）の二乗の平均の平方根（足りない晩は nan）"""
    out = np.full(len(gross), np.nan)
    sq = np.asarray(gross, float) ** 2
    cs = np.concatenate([[0.0], np.cumsum(sq)])
    for t in range(lookback, len(gross)):
        out[t] = math.sqrt((cs[t] - cs[t - lookback]) / lookback)
    return out


def weights(sig, target=TARGET, cap=CAP):
    with np.errstate(divide="ignore", invalid="ignore"):
        w = np.where(sig > 0, target / sig, cap)
    return np.where(np.isnan(sig), np.nan, np.minimum(cap, w))


def member(rows, w, q):
    """問いに入る晩（重みが決まっていて、Q2 は入る日が月曜）"""
    ok = ~np.isnan(w)
    if q == "Q2":
        ok &= np.array([r["d"].weekday() == 0 for r in rows], bool)
    return ok


# ════════════════════ 数える ════════════════════

def ratio(x):
    x = np.asarray(x, float)
    sd = float(np.std(x, ddof=1)) if len(x) > 1 else 0.0
    return float(np.mean(x)) / sd if sd > 0 else 0.0


def alpha_test(m, b):
    """変える側 m を変えない側 b に当てはめた直線 m = α + β b の α・その t・片側 p"""
    m, b = np.asarray(m, float), np.asarray(b, float)
    n = len(m)
    if n < 3:
        return {"n": n, "alpha": None, "beta": None, "t": None, "p": None}
    bm, sxx = float(np.mean(b)), float(np.sum((b - np.mean(b)) ** 2))
    if sxx <= 0:
        return {"n": n, "alpha": None, "beta": None, "t": None, "p": None}
    beta = float(np.sum((b - bm) * (m - np.mean(m)))) / sxx
    alpha = float(np.mean(m)) - beta * bm
    resid = m - alpha - beta * b
    s2 = float(np.sum(resid ** 2)) / (n - 2)
    se = math.sqrt(s2 * (1.0 / n + bm * bm / sxx))
    t = alpha / se if se > 0 else 0.0
    return {"n": n, "alpha": round(alpha, 5), "beta": round(beta, 4), "t": round(t, 3), "p": round(L.p_one(t), 5)}


def max_dd(x):
    cum = np.cumsum(np.asarray(x, float))
    return float(np.max(np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:] - cum)) if len(cum) else 0.0


def question(rows, net, w, q):
    ok = member(rows, w, q)
    b, m = net[ok], w[ok] * net[ok]
    a = alpha_test(m, b)
    wm = float(np.mean(w[ok])) if ok.any() else None
    blocks = {}
    for lo, hi, lab in BLOCKS:
        k = np.array([lo <= r["d"] < hi for r in rows], bool) & ok
        blocks[lab] = {"n": int(k.sum()), "managed": round(ratio(w[k] * net[k]), 4), "plain": round(ratio(net[k]), 4)}
    same = b * wm if wm else b            # 平均の持つ額をそろえた変えない側
    return {**a, "mean_w": None if wm is None else round(wm, 4), "share_cap": round(float(np.mean(w[ok] >= CAP - 1e-9)), 4) if ok.any() else None,
            "managed_mean": round(float(np.mean(m)), 5) if len(m) else None, "plain_mean": round(float(np.mean(b)), 5) if len(b) else None,
            "managed_ratio": round(ratio(m), 4), "plain_ratio": round(ratio(b), 4),
            "managed_dd": round(max_dd(m), 3), "plain_same_dd": round(max_dd(same), 3),
            "managed_worst": round(float(np.min(m)), 3) if len(m) else None, "plain_same_worst": round(float(np.min(same)), 3) if len(b) else None,
            "blocks": blocks}


def verdict(q, r):
    if r["n"] < MIN_N[q]:
        return "stop", f"✕ 数えられる晩が {r['n']}＜{MIN_N[q]}"
    if r["alpha"] is None or r["alpha"] <= 0:
        return "stop", f"✕ 枚数を変えても良くならない（残り α {L._f(r['alpha'], '{:+.4f}')}％／晩）"
    if r["p"] >= ALPHA:
        return "stop", f"✕ 差なし（残り α {r['alpha']:+.4f}％／晩・t {r['t']:.2f}・片側 p {r['p']:.3f}≧{ALPHA}）"
    neg = [k for k, b in r["blocks"].items() if not (b["n"] > 1 and b["managed"] > b["plain"])]
    if neg:
        return "stop", f"✕ 時期でそろわない（{'・'.join(neg)} で変えない側のほうが良い・全体は t {r['t']:.2f}）"
    return "plus", (f"✅ 枚数を変えるほうが良い（残り α {r['alpha']:+.4f}％／晩・t {r['t']:.2f}・片側 p {r['p']:.4f}・3つの2年とも良い）"
                    "＝同じデータの測り直しで新しい証拠ではない。数え直しの関門のあと、使うかはオーナーが決める")


def simulate(rows, p, e, frac, ok, cost):
    """100万円から借りずに回す。frac＝晩ごとの持つ額の割合（0〜1）。→ 最後の額・年あたり・いちばん深い落ち込み"""
    eq = peak = float(START_YEN)
    mdd, n, first, last = 0.0, 0, None, None
    for i, r in enumerate(rows):
        if not ok[i]:
            continue
        u = int(math.floor(eq * float(frac[i]) / (e[i] * YEN_PER_PT) + 1e-9))
        first, last = first or r["d"], r["n"]
        n += 1
        if u <= 0:
            continue
        eq += u * YEN_PER_PT * (p[i] - cost)
        peak = max(peak, eq)
        mdd = max(mdd, (peak - eq) / peak)
    yrs = ((last - first).days / 365.25) if first and last and last > first else None
    cagr = (eq / START_YEN) ** (1 / yrs) - 1 if yrs and eq > 0 else None
    return {"n": n, "end_yen": round(eq), "cagr": None if cagr is None else round(cagr, 5), "max_dd": round(mdd, 5),
            "cagr_per_dd": None if cagr is None or mdd <= 0 else round(cagr / mdd, 3)}


def tables(rows, p, e, gross, net, w):
    T = {"yen": {}, "lookback": {}, "cap": {}}
    for q in QS:
        ok = member(rows, w, q)
        wm = float(np.mean(w[ok]))
        f_m, f_b = np.nan_to_num(w / CAP), np.full(len(w), wm / CAP)
        T["yen"][q] = {name: {"managed": simulate(rows, p, e, f_m, ok, c), "plain_same": simulate(rows, p, e, f_b, ok, c)}
                       for name, c in (("fut", COST), ("cfd", COST_READ))}
    base_ok = ~np.isnan(sigma(gross, max(LOOKBACK_READ + (LOOKBACK,))))     # 振り返りを変えても同じ晩で比べる
    for lb in sorted(LOOKBACK_READ + (LOOKBACK,)):
        ww = np.where(base_ok, weights(sigma(gross, lb)), np.nan)
        T["lookback"][str(lb)] = {q: {k: v for k, v in question(rows, net, ww, q).items() if k != "blocks"} for q in QS}
    for cap in sorted(CAP_READ + (CAP,)):
        ww = weights(sigma(gross), cap=cap)
        T["cap"][f"{cap:g}"] = {q: {k: v for k, v in question(rows, net, ww, q).items() if k != "blocks"} for q in QS}
    return T


def audit_rows(rows, p, e, ok):
    out = [dict(a, study=CID) for a in L.audit_rows(rows, p, e)]
    return [a for a, k in zip(out, ok) if k]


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


def _pct(x, qs=(5, 50, 95)):
    x = x[~np.isnan(x)]
    return [round(float(v), 4) for v in np.percentile(x, qs)] if len(x) else None


def evaluate(mode, g, tse, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, nr10_ctx=NR10_CTX, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    M, rows, p, e, gross, net = series(g, tse)
    sig = sigma(gross)
    w = weights(sig)
    ctx = L.ctx_sha(M)
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1晩あたりの損益率（％・入った値に対して）。残り α＝枚数を変えた側から、変えない側と同じ向きの分を引いた残り",
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）を大阪の先物の時刻で読む（NR10 と同じ晩）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "ctx_sha": ctx, "data": f"{L.FIRST}〜{L.LAST} の東証の日・平日の晩", "titles": dict(TITLES)}
    counts = {"nights": len(rows), **{q: int(member(rows, w, q).sum()) for q in QS},
              "blocks": {q: {lab: int((np.array([lo <= r["d"] < hi for r in rows], bool) & member(rows, w, q)).sum()) for lo, hi, lab in BLOCKS} for q in QS},
              "sigma_pct_5_50_95": _pct(sig), "weight_5_50_95": _pct(w),
              "share_at_cap": round(float(np.mean(w[~np.isnan(w)] >= CAP - 1e-9)), 4) if (~np.isnan(w)).any() else None}
    if mode == "check":
        stops = []
        if ctx != nr10_ctx:
            stops.append(f"晩の並びの指紋 {ctx} が NR10 の check（{nr10_ctx}）と違う")
        stops += [f"{q}: 数えられる晩 {counts[q]}＜{MIN_N[q]}" for q in QS if counts[q] < MIN_N[q]]
        stops += [f"{q}: 晩が2つ未満の時期がある {counts['blocks'][q]}" for q in QS if min(counts["blocks"][q].values()) < 2]
        base.update(stage="check_stopped" if stops else "checked", stops=stops, counts=counts)
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != ctx:
        raise SystemExit("🚨 晩の並びか値のある晩が check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    import result_audit as RA
    try:
        aud = RA.gate(audit_rows(rows, p, e, member(rows, w, "Q1")), RA.Context(kind="trade", one_at_a_time=False), CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        base.update(stage="audit_stopped", note=str(ex))
        write(base, out_json, out_md)
        return base
    res, ver = {}, {}
    frac = lambda x: None if x is None else round(x / 100, 7)  # noqa: E731
    for q in QS:
        r = question(rows, net, w, q)
        status, reason = verdict(q, r)
        res[q] = r
        ver[q] = {"status": status, "decided_on": now.date().isoformat(), "n": r["n"], "mean": frac(r["alpha"]), "lo": None, "hi": None,
                  "t": r["t"], "p": r["p"], "reason": reason}
    res["tables"] = tables(rows, p, e, gross, net, w)
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result=res, verdicts=ver)
    write(base, out_json, out_md)
    return base


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


_f = L._f
QHEAD = ("| | 晩 | 残り α（％／晩） | 傾き β | t | 片側 p | 重みの平均 | 平均÷ばらつき（変える／変えない） | 落ち込み（変える／そろえた変えない・％の足し算） |\n"
         "|---|---|---|---|---|---|---|---|---|")


def _qrow(label, r):
    return (f"| {label} | {r['n']} | {_f(r['alpha'], '{:+.4f}')} | {_f(r['beta'], '{:.2f}')} | {_f(r['t'], '{:.2f}')} | {_f(r['p'], '{:.3f}')} | "
            f"{_f(r['mean_w'], '{:.2f}')} | {_f(r['managed_ratio'], '{:.3f}')}／{_f(r['plain_ratio'], '{:.3f}')} | "
            f"{_f(r['managed_dd'], '{:.1f}')}／{_f(r['plain_same_dd'], '{:.1f}')} |")


def _yen(s):
    return (f"{s['end_yen']:,}円（年 {_f(s['cagr'], '{:+.1%}')}・落ち込み {_f(s['max_dd'], '{:.1%}')}・"
            f"年÷落ち込み {_f(s['cagr_per_dd'], '{:.2f}')}・{s['n']}晩）")


def render_md(d):
    out = [f"# VM1 日経225先物の夜持ち：値動きの大きさに合わせて枚数を変える（{d.get('stage')}）", ""]
    out += [f"- {q}：{t}" for q, t in d["titles"].items()]
    out += [f"- 値段：{d['source']}", f"- 作った時刻：{d['generated_jst']}・道具の指紋 `{d['code_sha256'][:12]}`",
            "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    c = d.get("counts") or {}
    if d.get("stage") in ("checked", "check_stopped"):
        out += ["## check（件数と値動きの大きさだけ・損益は出さない）", "",
                f"- 平日の晩 {c.get('nights')}・Q1 {c.get('Q1')}晩・Q2（月曜）{c.get('Q2')}晩・3つの2年 {c.get('blocks')}",
                f"- 直近20晩の動きの大きさ（％・下から5％／まん中／95％）{c.get('sigma_pct_5_50_95')}・重み {c.get('weight_5_50_95')}・"
                f"上限 {CAP:g} に当たった晩の割合 {_f(c.get('share_at_cap'), '{:.1%}')}", f"- 晩の並びの指紋 `{d.get('ctx_sha')}`"]
        if d.get("stops"):
            out += ["", "## 🚨 check で止まった（run は数えない）", ""] + [f"- {s}" for s in d["stops"]]
        return "\n".join(out) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(out + [f"## 🚨 点検で止まった：{d.get('note')}"]) + "\n"
    r = d["result"]
    out += ["## 判定（1回だけ）", ""] + [f"- **{q}：{v['reason']}**" for q, v in d["verdicts"].items()]
    out += ["", f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", "", "## 主", "", QHEAD]
    out += [_qrow(q, r[q]) for q in QS]
    for q in QS:
        out += ["", f"- {q} の3つの2年（平均÷ばらつき・変える／変えない）：" + "・".join(
            f"{k} {b['managed']:.3f}／{b['plain']:.3f}（{b['n']}晩）" for k, b in r[q]["blocks"].items()),
            f"- {q} いちばん悪い晩：変える {_f(r[q]['managed_worst'], '{:+.2f}')}％／そろえた変えない {_f(r[q]['plain_same_worst'], '{:+.2f}')}％・"
            f"上限に当たった晩 {_f(r[q]['share_cap'], '{:.1%}')}"]
    T = r["tables"]
    out += ["", "## 読むだけ：100万円から借りずに回す（1単位＝1点10円・持つ額は口座の額まで）", ""]
    for q in QS:
        for name, lab in (("fut", "先物の費用 1点"), ("cfd", "CFD の費用 14点")):
            y = T["yen"][q][name]
            out += [f"- {q}・{lab}：変える {_yen(y['managed'])}／平均の持つ額をそろえた変えない {_yen(y['plain_same'])}"]
    out += ["", "## 読むだけ：振り返る晩の数を変える（同じ晩で比べる）", "", QHEAD]
    out += [_qrow(f"{lb}晩・{q}", x[q]) for lb, x in T["lookback"].items() for q in QS]
    out += ["", "## 読むだけ：重みの上限を変える", "", QHEAD]
    out += [_qrow(f"上限 {cp}・{q}", x[q]) for cp, x in T["cap"].items() for q in QS]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--bars", default="nkn-bars")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    d = evaluate(a.mode, L.load_grid(a.bars), N.tse_days(), waivers=w, log=lambda s: print(s, flush=True))
    print(f"{CID} {d.get('stage')}")
    for q, v in (d.get("verdicts") or {}).items():
        print(q, v["reason"])
    if d.get("stops"):
        print("止まった：" + "／".join(d["stops"]))
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
