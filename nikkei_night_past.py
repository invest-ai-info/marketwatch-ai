# -*- coding: utf-8 -*-
"""番付の「日経を夜に持つ」9本の過去の数字を、業者の実際の費用と 2019年からの1分足で数え直す（2026-12-16 オーナー「並べ直す」）。
決まり＝PILLAR_PREREG.md「100万円の物差し」の追記④。番付（edge_ranking.py）は、書き出した集計（edge-local-records.json の night）を読む。

  python nikkei_night_past.py --raw <1分足の置き場> --dir <ST1 のテスターの置き場> --out <結果.json>
⚠️ 研究の記録で、投資助言ではありません。
"""
import argparse
import datetime as dt
import json
import math
import os
import statistics
import sys

import rk_mt5 as R
import stop_width_lab as S

IDS = {"NR10": "NR10", "NR10F-Q2": "NR10F-Q2", "NR10F-Q3": "NR10F-Q3", "NR10F-Q4": "NR10F-Q4",
       "NR9F-A1": "A1", "NR9F-A2": "A2", "NR9F-A3": "A3", "NR9F-A4": "A4", "NR9F-A5": "A5"}      # 番付の行 → ST1 の手法
LO, HI = "2019-01-04", "2026-11-30"
NIGHT_ARMS = ("BUY", "THU", "A1", "A2", "A3", "A4", "A5")


def gross(b):
    """1分足（売値どうし）の、費用の前の損益（円）"""
    return b["side"] * (b["x"] - b["e"])


def cost(bases, trades):
    """同じ晩・同じ向きの取引どうしで、1分足の費用前 − テスターの費用後 ＝ 実際の費用（円）。全部の腕をまとめた平均（小数1桁）"""
    by, xs = {(b["arm"], b["day"], b["side"]): b for b in bases}, {}
    for t in trades:
        a, w = S.split(t["arm"])
        if t["symbol"] != "N225_JPY" or a not in NIGHT_ARMS or w:
            continue
        b = by.get((a, R.from_server(t["entry_time"]).astimezone(R.JST).date().isoformat(), int(t["side"])))
        if b:
            xs.setdefault(a, []).append(gross(b) - R.values(t)["net"] / 100 * float(t["entry_price"]))
    flat = [x for v in xs.values() for x in v]
    return round(statistics.mean(flat), 1), {a: [len(v), round(statistics.mean(v), 1)] for a, v in sorted(xs.items())}


def stat(rows):
    """rows＝[(日, ％)] → 回数・平均・勝率・t・年ごと"""
    v = [x for _d, x in rows]
    n, m = len(v), statistics.mean(v)
    ys = {}
    for d, x in rows:
        ys.setdefault(d[:4], []).append(x)
    return {"n": n, "mean": round(m, 6), "win": round(sum(x > 0 for x in v) / n, 4), "t": round(m / (statistics.stdev(v) / math.sqrt(n)), 3),
            "years": {y: [len(x), round(statistics.mean(x), 6)] for y, x in sorted(ys.items())}, "lo": LO, "hi": HI}


def rows_of(bases, mid, fee):
    return [(b["day"], (gross(b) - fee) / b["e"] * 100) for b in bases if S.in_method(mid, b["arm"], dt.date.fromisoformat(b["day"]).weekday())]


def audit_rows(bases, rid, mid, fee):
    out = []
    for b in bases:
        if S.in_method(mid, b["arm"], dt.date.fromisoformat(b["day"]).weekday()):
            late = 15 if mid.startswith("A") else 45
            t0 = R.at(b["day"], 14 if late == 15 else 15, 59 if late == 15 else 14, R.JST)
            t1 = R.at((dt.date.fromisoformat(b["day"]) + dt.timedelta(days=1)).isoformat(), 8 if mid[0] == "N" else 10 if mid in ("A4", "A5") else 9, 45 if mid[0] == "N" else 0, R.JST)
            g, c = round(gross(b) / b["e"] * 100, 6), round(fee / b["e"] * 100, 6)
            out.append({"study": f"NIGHT19-{rid}", "market": "index", "symbol": "N225", "side": b["side"], "signal_time": t0.isoformat(), "entry_time": t0.isoformat(), "exit_time": t1.isoformat(),
                        "entry_price": b["e"], "exit_price": b["x"], "unit": "pct", "gross": g, "cost": c, "net": round(g - c, 6), "exit_reason": "END", "period": "2019〜2026"})
    return out


def main(argv=None, root=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    import result_audit as RA
    tse, _us = S.market_days(a.dir)
    bases = S.nikkei_bases(S.load_raw(a.raw, "2018-12-28", "2026-12-01"), tse, LO, HI)
    _o, trades, _e = S.load_new(a.dir)
    fee, each = cost(bases, trades)
    out = {"cost": fee, "cost_each": each, "rows": {}, "audits": {}, "check": {}}
    for rid, mid in IDS.items():
        out["rows"][rid] = stat(rows_of(bases, mid, fee))
        out["check"][rid] = {"1円": stat([x for x in rows_of(bases, mid, 1.0) if x[0] >= "2021"]), "14円": stat([x for x in rows_of(bases, mid, 14.0) if x[0] >= "2021"])}
        out["audits"][rid] = RA.gate(audit_rows(bases, rid, mid, fee), RA.Context(kind="trade"), f"NIGHT19-{rid}", root=root,
                                     waivers={"A5": "ほかの手法と入った日が重なる", "A6": "2026年は11月まで・2019年は月曜の朝の値が無い週がある", "A7": "いつも決まった時刻なので入れ物が少ない"})["fingerprint"][:12]
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("実際の費用", fee, each)
    for rid, r in out["rows"].items():
        print(rid, r["n"], f"{r['mean']:+.4f}％", r["t"], {y: f"{v[1]:+.3f}" for y, v in r["years"].items()}, out["audits"][rid])
    return 0


if __name__ == "__main__":
    sys.exit(main())
