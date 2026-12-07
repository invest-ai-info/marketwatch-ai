# -*- coding: utf-8 -*-
"""NR3 の売買をチャートで見るための書き出し（読むだけ・判定しない・何も書き換えない）。2026-12-07 オーナー「チャートで説明してください。
どこで入ってどこで利確してどこで損切りしたのか」。

NR3（nikkei_edge_lab.py）と同じ部品で、例の日の1分足と、その日の売買（入った足・出た足・向き・値・出口）をログに書き出す。
値段は Actions の actions/cache にしか無い（Dukascopy は Actions からしか届かない）ので、ログの行（先頭が CHART_）を読んで手元で描く。
表裏の腕は 1通り目の並び（種 20261207・0番）で、run と同じ引き方（日の順に引く）。累積の損益は run と同じ 200通りの平均。
🆕 同じ日 オーナー「一番初めのルールで買いのみでお願いします」＝NR1 のいつも買い（9:00 から・利確100・損切り50・30分休みあり）を腕 N1L として足した
（NR1 と同じ部品 W.day_table＋N.run_day・1日の売買は利確100円／損切り50円のときだけ）。
続けて「利幅と損切幅を変えてデータを出してください」＝日ごとの費用後は NR2 の25通りすべて（CHART_EQ の N1L）。
続けて「売りのみのデータも出してください」＝同じ形でいつも売り（NR1・NR2 の読むだけの腕 S）を腕 N1S として足した。

  python nikkei_edge_chart.py --bars nkr-bars [--days 2026-11-30,...] [--last 10] [--month 2023-11]
"""
import argparse
import datetime as dt
import json
import sys

import numpy as np

import nikkei_random_lab as N
import nikkei_width_lab as W
import nikkei_edge_lab as E

ARMS = ("Q1", "Q2", "Q3", "Q4", "Q5", "B")
WIDTHS = ((100.0, 50.0), (300.0, 300.0))


def r1(x):
    return [round(float(v), 1) for v in x]


def day_record(B, k, tp, sl, sides):
    o, h, lo, c, v = B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]
    T = E.day_tables(o, h, lo, c, v, tp, sl)
    out = {}
    if (tp, sl) == (100.0, 50.0):
        DT = W.day_table(o, h, lo, c, v, tp, sl)
        for name, side in (("N1L", 1), ("N1S", -1)):                         # いつも買い・いつも売り（NR1 と同じ部品）
            r, tr = N.run_day(DT, [side] * (N.N_MIN + 1), True, keep=True)
            out[name] = {"n": r["n"], "tp": r["tp"], "sl": r["sl"], "end": r["end"], "pauses": r["pauses"],
                         "net": round(r["pnl"] - N.COST * r["n"], 1),
                         "trades": [[int(j), int(x), int(s), round(float(o[j]), 1), round(float(p), 1), int(kind)]
                                    for j, x, s, p, kind in tr]}
    for a in ARMS:
        rule, order = E.arm_rule(a)
        r, tr = E.day_run(T, rule, order, sides=sides if rule == "R" else None, keep=True)
        cost = E.cost_of(a)
        out[a] = {"n": r["n"], "tp": r["tp"], "sl": r["sl"], "end": r["end"], "pauses": r["pauses"],
                  "net": round(r["pnl"] - cost * r["n"], 1),
                  "trades": [[int(j), int(x), int(s), round(float(o[j]), 1), round(float(p), 1), int(kind)]
                             for j, x, s, p, kind in tr]}
    return out


def dump(B, use, pick, log=print, n_seeds=E.N_SEEDS):
    """pick＝use の中の番号（日）の集まり。→ CHART_DAY（1日1行）と CHART_EQ（腕と幅ごとの日ごとの費用後）"""
    pick = set(pick)
    for tp, sl in WIDTHS:
        rng = np.random.default_rng([E.SEED, 0])
        for di, k in enumerate(use):
            sides = (rng.integers(0, 2, N.N_MIN + 1) * 2 - 1).tolist()     # run と同じ引き方（0番の並び・日の順）
            if di not in pick:
                continue
            o, c = B["o"][k], B["c"][k]
            dm, _ = E.directions(o, c)
            rec = {"date": N.to_date(B["dates"][k]).isoformat(), "tp": tp, "sl": sl, "morning": dm,
                   "o": r1(o), "h": r1(B["h"][k]), "l": r1(B["l"][k]), "c": r1(c),
                   "arms": day_record(B, k, tp, sl, sides)}
            log("CHART_DAY " + json.dumps(rec, ensure_ascii=False, separators=(",", ":")))
    dates = [N.to_date(B["dates"][k]).isoformat() for k in use]
    log("CHART_DATES " + json.dumps(dates, separators=(",", ":")))
    for tp, sl in W.COMBOS:                                                     # NR1・NR2 のいつも買い（L）・いつも売り（S）と同じ数え方・25通り
        sim = W.simulate_combo(B, use, tp, sl, n_seeds=0)["arms"]
        for name, key in (("N1L", "L"), ("N1S", "S")):
            x = sim[key]
            log("CHART_EQ " + json.dumps({"arm": name, "tp": tp, "sl": sl, "net": r1(x["pnl"] - N.COST * x["n"]), "n": r1(x["n"])},
                                         separators=(",", ":")))
    for tp, sl in WIDTHS:
        sim = E.simulate_combo(B, use, tp, sl, n_seeds=n_seeds, keep=False)
        for a in ARMS:
            x = sim["arms"][a]
            net = x["pnl"] - E.cost_of(a) * x["n"]
            log("CHART_EQ " + json.dumps({"arm": a, "tp": tp, "sl": sl, "net": r1(net), "n": r1(x["n"])},
                                         separators=(",", ":")))


def choose(B, use, days=(), last=0, month=None):
    dates = [N.to_date(B["dates"][k]) for k in use]
    pick = [i for i, d in enumerate(dates) if d.isoformat() in set(days)]
    if last:
        pick += list(range(max(0, len(use) - last), len(use)))
    if month:
        y, m = (int(x) for x in month.split("-"))
        pick += [i for i, d in enumerate(dates) if (d.year, d.month) == (y, m)][-last or None:]
    return sorted(set(pick))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bars", default="nkr-bars")
    ap.add_argument("--days", default="")
    ap.add_argument("--last", type=int, default=10)
    ap.add_argument("--month", default="2023-11")
    a = ap.parse_args(argv)
    B = N.load_bars(a.bars)
    use, info = N.select_days(B, N.tse_days())
    pick = choose(B, use, [d for d in a.days.split(",") if d], a.last, a.month or None)
    print(f"NR3 チャート用：日 {len(use)}・書き出す日 {len(pick)}", flush=True)
    dump(B, use, pick, log=lambda s: print(s, flush=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
