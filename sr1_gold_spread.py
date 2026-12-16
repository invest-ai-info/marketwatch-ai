# -*- coding: utf-8 -*-
"""SR1-G の ✅ の確かめ（読むだけ）：金を UTC 22時に買う形は、売り買いの差（買値 ASK − 売値 BID）を入れても残るか。

2026-12-16 SR1 の G で ✅ になった3つの形（UTC 22時に買い・1／2／3時間持つ・月〜金）は、夏時間の NY 18:00＝毎日の休みのあと
市場が開き直す時刻に入る。開き直しは売り買いの差が大きく、SR1 は売値（BID）の1分足と決めた費用 0.30ドルで数えたので、
「売値が開き直しの直後に下がって戻るだけ」を利益と数えた見込みがある。決まりは PILLAR_PREREG.md「SR1」の「G の ✅ の確かめ」。

数え方：SR1 と同じ回（確かめる期間 2023-01-01〜2026-11-27・入る足は売値の 22:00〜22:14 で最初に動いた足）について、
Dukascopy の買値（ASK）の1分足の同じ分の始値で買ったとして、出る値（売値の終値）は SR1 と同じ。費用は足さない（差がそのまま費用）。
読むだけ：入る時刻を 22:15・22:30 にずらした形（同じ出る時刻）。

実行: python sr1_gold_spread.py --bars xau-bars   （Actions の sr1-gold-spread.yml から・手動）
⚠️ 出力（sr1-gold-spread.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import json
import lzma
import math
import sys

import numpy as np

import gold_bars as GB
import nikkei_overnight_lab as L
import split_search_lab as S

OUT_JSON, OUT_MD = "sr1-gold-spread.json", "sr1-gold-spread.md"
HOUR, HOLDS = 22, (1, 2, 3)
SHIFTS = (0, 15, 30)                # 入る時刻を何分ずらすか（0＝SR1 と同じ・ほかは読むだけ）
ALPHA = S.ALPHA


def first_live_min(live_row, m0, span=S.G_SPAN):
    sub = live_row[m0:m0 + span]
    return int(m0 + sub.argmax()) if sub.any() else None


def last_live_min(live_row, m1, span=S.G_SPAN):
    sub = live_row[m1 - span:m1][::-1]
    return int(m1 - 1 - sub.argmax()) if sub.any() else None


def trades(g, ask, hold, shift=0, conf=S.G_CONF):
    """→ [(日, 入る買値, 入る売値, 出る売値)]。ask＝{日: (o, ...)}（None＝入る日だけ (日, None, None, None)）。SR1 と同じ回（NY 17:00 をまたがない・次の日の行があるときだけ）"""
    pos = {int(x): k for k, x in enumerate(g.B["dates"])}
    out = []
    for k, x in enumerate(g.B["dates"]):
        d = dt.date(int(x) // 10000, int(x) // 100 % 100, int(x) % 100)
        if d.weekday() > 4 or not (conf[0] <= d <= conf[1]):
            continue
        r0, e = S.roll_hour(d), HOUR + hold
        r1 = S.roll_hour(d + dt.timedelta(days=1)) + 24
        if HOUR <= r0 < e or HOUR <= r1 < e:
            continue
        m = first_live_min(g.live[k], HOUR * 60 + shift)
        if m is None:
            continue
        if ask is None:
            out.append((d, None, None, None))
            continue
        if d not in ask:
            continue
        a = ask[d][0][m]
        if e <= 24:
            kk, me = k, e * 60
        else:
            nd = d + dt.timedelta(days=1)
            kk, me = pos.get(nd.year * 10000 + nd.month * 100 + nd.day), (e - 24) * 60
            if kk is None:
                continue
        mx = last_live_min(g.live[kk], me)
        if mx is None or not np.isfinite(a):
            continue
        out.append((d, float(a), float(g.B["o"][k, m]), float(g.B["c"][kk, mx])))
    return out


def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": None, "t": None, "p": None, "win": None}
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    return {"n": n, "mean": float(m), "t": float(t), "p": float(0.5 * math.erfc(t / math.sqrt(2))), "win": float((x > 0).mean())}


def summarize(tr):
    spread = [a - b for _, a, b, _ in tr]
    real = [(x - a) / a * 100 for _, a, b, x in tr]                  # 買値で入り売値で出る（費用は足さない）
    sr1 = [(x - b - S.G_COST) / b * 100 for _, a, b, x in tr]         # SR1 の数え方（売値で入り 0.30ドル）
    s = stats(real)
    s.update(spread_median=float(np.median(spread)) if spread else None, spread_mean=float(np.mean(spread)) if spread else None,
             spread_p90=float(np.percentile(spread, 90)) if spread else None, sr1_mean=float(np.mean(sr1)) if sr1 else None)
    return s


def verdict(s):
    if s["n"] < S.G_MIN_CONF:
        return "stop", f"✕ 回数が足りない（{s['n']}）"
    m = f"買値で入る 費用後 {s['mean']:+.4f}％・t {s['t']:.2f}・片側 p {s['p']:.4f}・勝率 {s['win']:.0%}・入る足の差の中央値 {s['spread_median']:.2f}ドル"
    if s["mean"] <= 0:
        return "stop", f"✕ 売り買いの差を入れるとマイナス（{m}）＝SR1 の ✅ は費用の見落とし"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 売り買いの差を入れると差なし（{m}）＝SR1 の ✅ は費用の見落とし"
    return "go", f"✅ 売り買いの差を入れても残る（{m}）"


RAW = "xau-ask-raw"                 # 取れた日の買値の生のバイト列（actions/cache に残す＝次の実行は続きから）


def fetch_ask(days, workers=4, log=print, root=RAW, getter=None, rounds=3):
    """→ ({日: 1日の足}, 取れなかった日)。取れた日は root に残し、取れなかった日は rounds 回まで取り直す（数え方は変えない）"""
    import os
    getter = getter or (lambda d: GB.get("ASK", d))
    os.makedirs(root, exist_ok=True)
    out, raw = {}, {}

    def path(d):
        return os.path.join(root, d.strftime("%Y%m%d") + ".bi5")

    for d in days:
        if os.path.exists(path(d)):
            with open(path(d), "rb") as f:
                raw[d] = f.read()
    todo = [d for d in days if d not in raw]
    log(f"  置き場から {len(raw)} 日・これから取る {len(todo)} 日")
    for r in range(rounds):
        if not todo:
            break
        errs = []
        with cf.ThreadPoolExecutor(max_workers=max(1, workers >> r)) as ex:
            for i, (d, body) in enumerate(ex.map(lambda d: (d, getter(d)), todo), 1):
                if isinstance(body, str):
                    errs.append(d)
                    continue
                raw[d] = body
                with open(path(d), "wb") as f:
                    f.write(body)
                if i % 100 == 0:
                    log(f"  {r + 1}回目 {i}/{len(todo)} 取れなかった {len(errs)}")
        log(f"  {r + 1}回目のあと 取れなかった {len(errs)} 日")
        todo = errs
    for d, body in raw.items():
        g = L.day_full(lzma.decompress(body) if body else b"")
        if g is not None:
            out[d] = g
    return out, todo


def render_md(d):
    L_ = ["# SR1-G の ✅ の確かめ：金を UTC 22時に買う形は、売り買いの差を入れても残るか（読むだけ）", "",
          "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません",
          f"- 買値の1分足を取れた日 {d['ask_days']}・取れなかった日 {d['ask_missing']}", "",
          "| 持つ時間 | 入る時刻 | 回 | 入る足の差 中央値・平均・上位10％（ドル） | SR1 の数え方 | 買値で入る（費用後） | t | 勝率 | 判定 |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in d["rows"]:
        s = r["s"]
        f = lambda x, fm: "—" if x is None else fm.format(x)  # noqa: E731
        L_.append(f"| {r['hold']}時間 | 22:{r['shift']:02d} | {s['n']} | {f(s['spread_median'], '{:.2f}')}・{f(s['spread_mean'], '{:.2f}')}・{f(s['spread_p90'], '{:.2f}')} | "
                  f"{f(s['sr1_mean'], '{:+.4f}')}％ | {f(s['mean'], '{:+.4f}')}％ | {f(s['t'], '{:.2f}')} | {f(s['win'], '{:.0%}')} | {r.get('reason', '読むだけ')} |")
    return "\n".join(L_) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars", default="xau-bars")
    a = ap.parse_args(argv)
    g = L.load_grid(a.bars)
    days = sorted({d for H in HOLDS for sh in SHIFTS for d, *_ in trades(g, None, H, sh)})
    ask, errs = fetch_ask(days, log=lambda s: print(s, flush=True))
    if len(errs) > 0.02 * max(len(days), 1):
        raise SystemExit(f"🚨 買値を取れなかった日が多い（{len(errs)}／{len(days)}）＝数えない・回し直す")
    rows = []
    for H in HOLDS:
        for sh in SHIFTS:
            s = summarize(trades(g, ask, H, sh))
            row = {"hold": H, "shift": sh, "s": s}
            if sh == 0:
                row["status"], row["reason"] = verdict(s)
            rows.append(row)
    d = {"kind": "read", "study": "SR1-G-spread", "ask_days": len(ask), "ask_missing": len(errs), "rows": rows}
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(render_md(d))
    print(render_md(d))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
