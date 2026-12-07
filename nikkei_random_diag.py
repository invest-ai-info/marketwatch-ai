"""NR1 のデータの形を調べる（件数と値段の形だけ・取引も損益も数えない）。

2026-12-07 の check で「足りない日」が 18.6%（上限 2%）になり、2017年は 24日しか残らなかった。
登録（PILLAR_PREREG.md「NR1」）は「超えたら損益を見ずに check の件数だけで期間の始まりを変える追記を書いてから run」と決めている。
どこから始めるかを決める前に、足りない日が何から来るか（昼休みに値が止まる年がある・値の刻みが粗い・データが途切れる）と、
値段の大きさが日経平均（^N225）と合っているかを確かめる。nikkei_random_lab.py（指紋つき）は変えない＝ここは読むだけの別の道具。

使い方（Actions の nikkei-random-lab.yml mode=diag）: python -u nikkei_random_diag.py --bars nkr-bars
研究の記録で、投資助言ではありません。
"""
import argparse
import sys

import numpy as np

import nikkei_random_lab as N

BUCKET = 30                          # 30分ごとに分ける（9:00〜14:30 の12区切り）
THRESH = (360, 330, 300, 270, 240, 180)


def live_mask(B):
    """値が動いた足（取引量 > 0 か 高値 > 安値）＝nikkei_random_lab.select_days と同じ見方"""
    return (B["v"] > 0) | (B["h"] > B["l"] + N.EPS)


def longest_run(flat_row):
    """1日の中で、動かない足がいちばん長く続いた本数と、その始まりの分（9:00 から何分目）"""
    best, start, cur, cur_start = 0, -1, 0, 0
    for k, f in enumerate(flat_row):
        if f:
            if cur == 0:
                cur_start = k
            cur += 1
            if cur > best:
                best, start = cur, cur_start
        else:
            cur = 0
    return best, start


def hhmm(k):
    return f"{9 + k // 60}:{k % 60:02d}"


def q(x, p):
    return float(np.percentile(x, p)) if len(x) else float("nan")


def year_rows(B, tse):
    live = live_mask(B)
    n_live = live.sum(axis=1)
    years = B["dates"] // 10000
    tse_set = {N.ymd(d) for d in tse}
    rows = []
    for y in sorted(set(int(v) for v in years)):
        k = np.where((years == y) & np.isin(B["dates"], list(tse_set)))[0]
        n_tse = sum(1 for d in tse if d.year == y)
        nl = n_live[k]
        r = {"year": y, "tse": n_tse, "have": len(k),
             "q": [int(nl.min()), q(nl, 10), q(nl, 25), q(nl, 50), q(nl, 75), int(nl.max())] if len(k) else [],
             "ge": {t: int((nl >= t).sum()) for t in THRESH},
             "bucket": [float(live[k][:, b:b + BUCKET].mean()) for b in range(0, N.N_MIN, BUCKET)] if len(k) else [],
             "v_pos": float((B["v"][k] > 0).mean()) if len(k) else float("nan"),
             "h_gt_l": float((B["h"][k] > B["l"][k] + N.EPS).mean()) if len(k) else float("nan")}
        # 動かない足がいちばん長く続いた所（足りない日と残る日で分けて）
        for name, sel in (("short", k[nl < N.MIN_LIVE]), ("ok", k[nl >= N.MIN_LIVE])):
            runs = [longest_run(~live[i]) for i in sel]
            r[f"run_{name}"] = (q([a for a, _ in runs], 50), _mode_start([s for a, s in runs if a >= 10]))
        # 値の刻み：終値の端数（1円未満）がある足の割合・いちばん小さい動き
        c = B["c"][k].ravel()
        d = np.abs(np.diff(B["c"][k], axis=1)).ravel()
        d = d[d > N.EPS]
        r["frac"] = float((np.abs(c - np.round(c)) > 1e-6).mean()) if len(c) else float("nan")
        r["min_step"] = float(d.min()) if len(d) else float("nan")
        r["step_q10"] = q(d, 10)
        rows.append(r)
    return rows


def _mode_start(starts):
    """長い止まりがどこで始まるかの最頻値（10本以上続いたものだけ）"""
    if not starts:
        return None
    v, c = np.unique(starts, return_counts=True)
    i = int(np.argmax(c))
    return f"{hhmm(int(v[i]))}（{int(c[i])}日）"


def month_table(B, tse):
    live = live_mask(B).sum(axis=1)
    have = {int(x): int(n) for x, n in zip(B["dates"], live)}
    out = {}
    for d in tse:
        y, m = d.year, d.month
        t = out.setdefault(y, {}).setdefault(m, [0, 0])
        t[1] += 1
        if have.get(N.ymd(d), 0) >= N.MIN_LIVE:
            t[0] += 1
    return out


def price_rows(B, n225):
    """CFD の 9:00 の始値・14:59 の終値と、^N225 の始値・終値の比（%）。値段の大きさ（÷1000）が合っているかを見る"""
    import pandas as pd
    idx = {N.ymd(x.date()): i for i, x in enumerate(pd.to_datetime(n225.index))}
    o_n, c_n = n225["Open"].to_numpy(float), n225["Close"].to_numpy(float)
    years = B["dates"] // 10000
    rows = []
    for y in sorted(set(int(v) for v in years)):
        po, pc = [], []
        for k in np.where(years == y)[0]:
            i = idx.get(int(B["dates"][k]))
            if i is None:
                continue
            if o_n[i] > 0:
                po.append(B["o"][k, 0] / o_n[i] - 1)
            if c_n[i] > 0:
                pc.append(B["c"][k, -1] / c_n[i] - 1)
        po, pc = np.array(po) * 100, np.array(pc) * 100
        rows.append({"year": y, "n": len(pc), "open_med": q(po, 50), "close_med": q(pc, 50),
                     "close_p5": q(pc, 5), "close_p95": q(pc, 95), "close_far": int((np.abs(pc) > 3).sum()),
                     "n225_close_med": float(np.median([c_n[idx[int(x)]] for x in B["dates"][years == y]
                                                         if int(x) in idx])) if len(pc) else float("nan")})
    return rows


def _n(x):
    return "-" if x != x else f"{x:.0f}"


def render(rows, months, prices):
    L = ["# NR1 のデータの形（取引も損益も数えない）", "",
         f"値が動いた足＝取引量 > 0 か 高値 > 安値。数える日の下限 {N.MIN_LIVE}本／360本。", "",
         "## 1. 1日の「動いた足」の本数（年ごと）", "",
         "| 年 | 東証の日 | 値がある日 | 最小 | 10% | 25% | 中央 | 75% | 最大 | "
         + " | ".join(f"≥{t}" for t in THRESH) + " |",
         "|---|" + "---:|" * (8 + len(THRESH))]
    for r in rows:
        qq = r["q"] or [float("nan")] * 6
        L.append(f"| {r['year']} | {r['tse']} | {r['have']} | " + " | ".join(f"{x:.0f}" for x in qq) + " | "
                 + " | ".join(str(r["ge"][t]) for t in THRESH) + " |")
    L += ["", "## 2. 時間帯ごとの「動いた足」の割合（%）", "",
          "| 年 | " + " | ".join(hhmm(b) for b in range(0, N.N_MIN, BUCKET)) + " | 取引量>0 | 高値>安値 |",
          "|---|" + "---:|" * (N.N_MIN // BUCKET + 2)]
    for r in rows:
        L.append(f"| {r['year']} | " + " | ".join(f"{x * 100:.0f}" for x in r["bucket"])
                 + f" | {r['v_pos'] * 100:.0f} | {r['h_gt_l'] * 100:.0f} |")
    L += ["", "## 3. 動かない足がいちばん長く続いた所", "",
          "| 年 | 足りない日：長さの中央 | 足りない日：よく始まる時刻 | 残る日：長さの中央 | 残る日：よく始まる時刻 |",
          "|---|---:|---|---:|---|"]
    for r in rows:
        a, b = r["run_short"], r["run_ok"]
        L.append(f"| {r['year']} | {_n(a[0])} | {a[1] or '-'} | {_n(b[0])} | {b[1] or '-'} |")
    L += ["", "## 4. 値の刻み", "", "| 年 | 終値に1円未満の端数がある足 | いちばん小さい動き | 動きの10% 点 |",
          "|---|---:|---:|---:|"]
    for r in rows:
        L.append(f"| {r['year']} | {r['frac'] * 100:.1f}% | {r['min_step']:.3f} | {r['step_q10']:.3f} |")
    L += ["", f"## 5. 月ごとの「数える日／東証の日」（下限 {N.MIN_LIVE}本）", "",
          "| 年 | " + " | ".join(f"{m}月" for m in range(1, 13)) + " |", "|---|" + "---:|" * 12]
    for y in sorted(months):
        L.append(f"| {y} | " + " | ".join(f"{months[y][m][0]}/{months[y][m][1]}" if m in months[y] else "-"
                                           for m in range(1, 13)) + " |")
    if prices:
        L += ["", "## 6. 値段の大きさ：CFD ÷ ^N225 − 1（%・日ごと）", "",
              "（^N225 の終値は 2024-11-05 から 15:30・CFD は 14:59 の足の終値＝時刻が少しずれる）", "",
              "| 年 | 日数 | 始値の差の中央 | 終値の差の中央 | 終値 5% | 終値 95% | 3% より離れた日 | ^N225 終値の中央 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for p in prices:
            L.append(f"| {p['year']} | {p['n']} | {p['open_med']:+.2f} | {p['close_med']:+.2f} | {p['close_p5']:+.2f} "
                     f"| {p['close_p95']:+.2f} | {p['close_far']} | {p['n225_close_med']:,.0f} |")
    L += ["", "（読むだけ。取引と損益は数えていない）"]
    return "\n".join(L)


def q1_trades(B, use):
    """Q1（いつも買い・休みあり）の取引を、nikkei_random_lab.audit_rows と同じ順に並べる（損益の合計は出さない）"""
    ones = [1] * (N.N_MIN + 1)
    out = []
    for di, k in enumerate(use):
        tab = N.day_table(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k])
        _, tr = N.run_day(tab, ones, True, False, keep=True)
        out += [(di, k, *t) for t in tr]
    return out


def gap_rows(B, use, rows):
    """点検で名指しされた取引（番号）の中身と、その前後の1分足。窓の損切り（足が損切りの外で始まった）の件数も数える"""
    tr = q1_trades(B, use)
    L = ["## 7. 点検で名指しされた取引（中身だけ・損益の合計は出さない）", "",
         f"Q1 の取引 {len(tr)} 回のうち、損切りが窓（足が損切りの外で始まった）で約定した回数："
         f"{sum(1 for _, _, i, j, s, p, kind in tr if kind == N.SL_K and p < -N.SL - N.EPS)}"
         f"（そのうち 2R＝100円より悪い {sum(1 for _, _, i, j, s, p, kind in tr if kind == N.SL_K and p < -2 * N.SL)}・"
         f"4R より悪い {sum(1 for _, _, i, j, s, p, kind in tr if kind == N.SL_K and (p - N.COST) / N.SL < -4)}）", ""]
    for r in rows:
        if not 0 <= r < len(tr):
            L.append(f"- 番号 {r} は範囲の外")
            continue
        di, k, i, j, s, p, kind = tr[r]
        d = N.to_date(B["dates"][k])
        o, h, lo, c, v = (B[x][k] for x in ("o", "h", "l", "c", "v"))
        live = (v > 0) | (h > lo + N.EPS)
        flat = 0
        for m in range(j - 1, -1, -1):
            if live[m]:
                break
            flat += 1
        L += [f"### 番号 {r}：{d}（{['月', '火', '水', '木', '金', '土', '日'][d.weekday()]}）",
              f"- 入った足 {D_hhmm(i)} 始値 {o[i]:,.3f}・損切りの値 {o[i] - N.SL:,.3f}・出た足 {D_hhmm(j)}・"
              f"出口 {('利確', '損切り', '15時')[kind]}・点 {p:+.3f}（R {(p - N.COST) / N.SL:+.2f}）",
              f"- 出た足の直前に値が止まっていた本数 {flat}・その日の動いた足 {int(live.sum())}／360",
              "", "| 時刻 | 始値 | 高値 | 安値 | 終値 | 取引量 |", "|---|---:|---:|---:|---:|---:|"]
        for m in range(max(0, min(i, j - 6)), min(N.N_MIN, j + 4)):
            L.append(f"| {D_hhmm(m)} | {o[m]:,.3f} | {h[m]:,.3f} | {lo[m]:,.3f} | {c[m]:,.3f} | {v[m]:g} |")
        L.append("")
    return "\n".join(L)


D_hhmm = hhmm


def audit_examples(path="recheck/audits.json"):
    import json
    import os
    p = os.path.join(os.path.dirname(os.path.abspath(N.__file__)), path)
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        rec = json.load(f).get(N.CID) or {}
    return sorted({int(x) for fd in rec.get("findings", []) for x in fd.get("examples", [])})


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bars", default="nkr-bars")
    ap.add_argument("--row", type=int, action="append", default=[],
                    help="点検（result_audit）で名指しされた Q1 の取引の番号")
    ap.add_argument("--from-audit", action="store_true",
                    help="recheck/audits.json の NR1 の点検で名指しされた番号（examples）を全部見る")
    a = ap.parse_args(argv)
    if a.from_audit:
        a.row += audit_examples()
    B = N.load_bars(a.bars)
    import pillar_lab as P
    n225 = P.fetch("^N225", "1d", start="2015-12-01")
    tse = N.tse_days(fetch=lambda *x, **k: n225)
    print(render(year_rows(B, tse), month_table(B, tse), price_rows(B, n225)))
    if a.row:
        use, _ = N.select_days(B, tse)
        print()
        print(gap_rows(B, use, a.row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
