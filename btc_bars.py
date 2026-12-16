# -*- coding: utf-8 -*-
"""ビットコインの値段の置き場（Dukascopy の BTCUSD 1時間足・売値と買値）。2026-12-16 新設（候補③ CME の窓の研究のため）。

為替の置き場（fx_bars.py）と同じ月ごとのファイルを、`btc-bars/raw/BTCUSD/<BID|ASK>/<YYYY-MM>.bi5` に置く（actions/cache・鍵 btc-bars-<実行番号>）。
取り方は fx_bars.Fetcher をそのまま使う（取りに行く手順の細部）。値は整数で届く＝POINT をかけて米ドルにする（probe で確かめた値）。

使い方（Actions の btc-bars-cache.yml から）:
  python btc_bars.py probe      # 届くか・値の単位（POINT の候補ごとの中央値）・売り買いの差だけ（何も置かない）
  python btc_bars.py fetch      # 置き場に無い月だけ取る（取れなかった月は置かない＝次の実行で取り直す）
ラボ側:  import btc_bars;  df = btc_bars.load()   # 列＝bo bh bl bc（売値）・ao ah al ac（買値）・v
⚠️ リポジトリには入れない（btc-bars/ は .gitignore）。研究の記録で、投資助言ではありません。
"""
import argparse
import datetime as dt
import lzma
import os
import sys

import numpy as np
import pandas as pd

import fx_bars as FB

SYM = "BTCUSD"
SIDES = ("BID", "ASK")
START = (2017, 5)
ROOT = os.environ.get("BTC_BARS", "btc-bars")
POINT = 0.1                         # 届く整数 × POINT＝米ドル（probe で確かめる）
SANE = (1000.0, 300000.0)


def raw_path(root, side, y, m):
    return os.path.join(root, "raw", SYM, side, f"{y}-{m:02d}.bi5")


def parse(data, y, m, point=POINT):
    if not data:
        return pd.DataFrame(columns=["o", "h", "l", "c", "v"], dtype=float)
    a = np.frombuffer(data, dtype=FB.REC)
    t0 = pd.Timestamp(year=y, month=m, day=1, tz="UTC")
    idx = t0 + pd.to_timedelta(a["t"].astype(np.int64), unit="s")
    return pd.DataFrame({"o": a["o"] * point, "h": a["h"] * point, "l": a["l"] * point, "c": a["c"] * point,
                         "v": a["v"].astype(float)}, index=idx)


def check_month(df):
    live = df[df["v"] > 0]
    if len(live) and not (SANE[0] <= live["c"].median() <= SANE[1]):
        return f"値の中央値 {live['c'].median():.6g} が {SANE} の外（単位の取り違え）"
    if (live["h"] < live["l"]).any():
        return "高値が安値より下の足がある"
    return None


def months(end=None):
    return FB.months(START, end)


def coverage(root=None, end=None):
    root = root or ROOT
    ms = months(end)
    out = {}
    for s in SIDES:
        miss = [f"{y}-{m:02d}" for (y, m) in ms if not os.path.exists(raw_path(root, s, y, m))]
        out[f"{SYM}/{s}"] = {"have": len(ms) - len(miss), "want": len(ms), "missing": miss}
    return out


def load(root=None):
    root = root or ROOT
    parts = []
    for (y, m) in months():
        sides = {}
        for s in SIDES:
            p = raw_path(root, s, y, m)
            if not os.path.exists(p):
                break
            with open(p, "rb") as f:
                body = f.read()
            sides[s] = parse(lzma.decompress(body) if body else b"", y, m)
        if len(sides) < 2 or sides["BID"].empty or sides["ASK"].empty:
            continue
        b = sides["BID"].add_prefix("b")
        a = sides["ASK"][["o", "h", "l", "c"]].add_prefix("a")
        j = b.join(a, how="inner")
        parts.append(j[j["bv"] > 0])
    if not parts:
        return pd.DataFrame(columns=["bo", "bh", "bl", "bc", "v", "ao", "ah", "al", "ac"])
    df = pd.concat(parts).sort_index()
    df = df[~df.index.duplicated(keep="first")]
    return df.rename(columns={"bv": "v"})


def fetch(root=None, fetcher=None, log=print):
    root = root or ROOT
    f = fetcher or FB.Fetcher()
    todo = [(s, y, m) for s in SIDES for (y, m) in months() if not os.path.exists(raw_path(root, s, y, m))]
    bad = []
    for i, (s, y, m) in enumerate(todo, 1):
        body = f.get(SYM, s, y, m)
        if body is None:
            continue
        if body:
            prob = check_month(parse(lzma.decompress(body), y, m))
            if prob:
                bad.append(f"{s} {y}-{m:02d}：{prob}")
                continue
        p = raw_path(root, s, y, m)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fo:
            fo.write(body)
        if i % 20 == 0:
            log(f"  {i}/{len(todo)}")
    for e in f.errors + bad:
        log(f"  ⚠️ {e}")
    cov = coverage(root)
    miss = sum(len(v["missing"]) for v in cov.values())
    log(f"取る月 {len(todo)}・取れなかった {len(f.errors)}・点検で落とした {len(bad)}・置き場に無い月 {miss}")
    return miss


def probe(fetcher=None, when=((2017, 6), (2019, 6), (2022, 6), (2026, 10))):
    """届くか・値の単位・売り買いの差だけ。何も置かない・値動きは数えない"""
    f = fetcher or FB.Fetcher()
    for (y, m) in when:
        got = {}
        for s in SIDES:
            body = f.get(SYM, s, y, m)
            if body is None:
                print(f"❌ {s} {y}-{m:02d}：{f.errors[-1]}", flush=True)
                continue
            raw = parse(lzma.decompress(body) if body else b"", y, m, point=1.0)
            live = raw[raw["v"] > 0]
            med = live["c"].median() if len(live) else float("nan")
            print(f"{s} {y}-{m:02d}：{len(raw)}本（取引量あり {len(live)}本）・届いた整数の終値の中央値 {med:.6g}"
                  f"・×0.1＝{med * 0.1:.6g}・×0.01＝{med * 0.01:.6g}・×0.001＝{med * 0.001:.6g}", flush=True)
            got[s] = live
        if len(got) == 2 and len(got["BID"]) and len(got["ASK"]):
            j = got["BID"].join(got["ASK"], lsuffix="_b", rsuffix="_a", how="inner")
            spr = (j["c_a"] - j["c_b"]) / j["c_b"] * 100
            print(f"   売り買いの差（終値に対する％）：中央値 {spr.median():.4f}・90%点 {spr.quantile(.9):.4f}", flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["probe", "fetch"])
    a = ap.parse_args(argv)
    if a.cmd == "probe":
        return probe()
    return 1 if fetch() else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
