# -*- coding: utf-8 -*-
"""R12 Q1 の数え直し（登録の文だけを読んで書いた道具）。
月末の最後の4日（E→T）に、前月末→E の「株の上げ − 債券の上げ」の逆を取る。損益の集計はしない。
実行: python recheck/R12/recount.py --out recount-rows.csv
"""
import argparse
import csv
import datetime as dt
import json
import ssl
import sys
import time
import urllib.request

COST = 0.02            # ％（往復）
FIRST_MONTH = (2002, 9)
LAST_MONTH = (2026, 11)
FIELDS = ["study", "market", "symbol", "side", "signal_time", "entry_time", "exit_time", "entry_price",
          "exit_price", "stop_price", "unit", "gross", "cost", "net", "r", "exit_reason", "period"]


def parse_chart(js, field):
    """Yahoo の戻り → {日付: 値}。日付＝時刻＋gmtoffset。null／0以下は捨てる"""
    res = js["chart"]["result"][0]
    off = int(res.get("meta", {}).get("gmtoffset", 0) or 0)
    ts = res.get("timestamp") or []
    if field == "adjclose":
        vals = res["indicators"]["adjclose"][0]["adjclose"]
    else:
        vals = res["indicators"]["quote"][0]["close"]
    out = {}
    for t, v in zip(ts, vals):
        if v is None or not (v > 0):
            continue
        d = dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()
        out[d] = float(v)
    return out


def fetch(symbol, field):
    p2 = int(time.time()) + 86400
    p1 = int(dt.datetime(2000, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/%s?period1=%d&period2=%d&interval=1d"
           % (symbol.replace("^", "%5E"), p1, p2))
    last = None
    for _ in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=60, context=ssl.create_default_context()) as r:
                return parse_chart(json.loads(r.read().decode("utf-8")), field)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2)
    raise RuntimeError("fetch failed %s: %s" % (symbol, last))


def period_of(y, m):
    if (y, m) <= (2009, 12):
        return "2002-09〜2009"
    if (y, m) <= (2017, 12):
        return "2010〜2017"
    return "2018〜2026-11"


def month_plan(spx_dates):
    """取引日の昇順リスト → [(月, P, E, T)]。T＝月の最後の取引日・E＝その4つ前・P＝前月の最後の取引日"""
    ds = sorted(spx_dates)
    by = {}
    for d in ds:
        by.setdefault((d.year, d.month), []).append(d)
    out = []
    for ym in sorted(by):
        if not (FIRST_MONTH <= ym <= LAST_MONTH):
            continue
        prev = [k for k in by if k < ym]
        if not prev or len(by[ym]) < 5:
            continue
        P = by[max(prev)][-1]
        days = by[ym]
        out.append((ym, P, days[-5], days[-1]))
    return out


def iso21(d):
    return dt.datetime(d.year, d.month, d.day, 21, 0, tzinfo=dt.timezone.utc).isoformat().replace("+00:00", "Z")


def build_rows(spx, ief):
    """spx・ief＝{日付: 値}。IEF の値が P か E に無い月は数えない（日付はぴったり一致）"""
    rows = []
    for ym, P, E, T in month_plan(list(spx)):
        if P not in ief or E not in ief:
            continue
        sig = (spx[E] / spx[P] - 1) * 100 - (ief[E] / ief[P] - 1) * 100
        if sig == 0:
            continue
        side = -1 if sig > 0 else 1
        gross = side * (spx[T] / spx[E] - 1) * 100
        rows.append({
            "study": "R12-Q1", "market": "index", "symbol": "SPX", "side": side,
            "signal_time": iso21(E), "entry_time": iso21(E), "exit_time": iso21(T),
            "entry_price": spx[E], "exit_price": spx[T], "stop_price": "", "unit": "pct",
            "gross": gross, "cost": COST, "net": gross - COST, "r": "", "exit_reason": "TIME",
            "period": period_of(*ym),
        })
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    spx = fetch("^GSPC", "close")
    ief = fetch("IEF", "adjclose")
    rows = build_rows(spx, ief)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print("rows=%d" % len(rows))


if __name__ == "__main__":
    sys.exit(main())
