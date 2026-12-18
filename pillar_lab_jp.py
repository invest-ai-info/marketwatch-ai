# -*- coding: utf-8 -*-
"""新しい柱・第2波＝日本株（2026-09-27 オーナー決定「2つを並行して進めてください」）。

J1 大量保有報告書（新しく5%を超えた届出）のあとの株価
J2 権利付き最終日に向けた日経平均の上がりやすさ（指数）
J3 信用取引の買い残（まずは日本取引所グループの資料の形を調べるだけ）
J1c 誰が・何%・どう取ったか と 値動きの形（2026-12-18 オーナー依頼）

⚠️ 物差しと判定の基準は PILLAR_PREREG.md の「第2波・日本株」と下の定数に固定。結果を見てから動かさない。
⚠️ 出力（pillar-lab-jp.json / .md）には**個別の銘柄名・証券コードを出さない**（統計だけ）。GitHub 側で生成＝手元から送らない。
⚠️ EDINET の書類一覧は、Actions の中で `EDINET_API_KEY`（GitHub Secrets）を使って取る。取った一覧は actions/cache に置き
   （リポジトリには入れない＝毎時のワークフローの取得を重くしないため）、次の実行で足りない日だけ取り足す。

実行: python pillar_lab_jp.py --part collect,j1,j2,j3   （Actions の pillar-lab-jp.yml から手動で）
"""
import argparse
import csv
import datetime as dt
import json
import math
import os
import re
import sys
import time

import numpy as np
import pandas as pd

import pillar_lab as P

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON, OUT_MD = "pillar-lab-jp.json", "pillar-lab-jp.md"
HIST_DIR = os.environ.get("EDINET_HIST_DIR", os.path.join(HERE, "edinet-hist"))   # actions/cache の置き場所
SEED, N_PERM = P.SEED, P.N_PERM

# ── 取得 ──
HIST_START = "2016-01-04"        # EDINET の書類一覧が取れる範囲の手前から。取れない日は記録して先へ
COLLECT_MAX_MIN = 150            # 1回の実行で取りに行く時間の上限（分）。残りは次の実行で
HIST_FIELDS = ["date", "dt", "id", "desc", "filer", "filer_code", "issuer", "isec", "doc_type"]

# ── J1 大量保有 ──
J1_HOLD, J1_HOLD_SUB = 60, 20    # 60営業日（主）・20営業日（読むための表）
J1_GAP = 60                      # 同じ会社への届出が60営業日以内に重なったら最初の1件だけ
J1_COST_BPS = 20.0               # 往復0.2%
J1_MIN_N = 200
J1_BENCH = "1306.T"              # TOPIX 連動 ETF
J1_MAX_ENTRY_LAG_DAYS = 10       # 提出日から入る足まで10日を超える（値段が欠けている）ものは数えない

# ── J2 権利付き最終日 ──
J2_TICKER = "^N225"
J2_START = "1990-01-01"
J2_WINDOW = 10                   # 権利付き最終日の10営業日前の終値 → 権利付き最終日の終値
J2_T2_FROM = dt.date(2019, 7, 16)   # この日以降の権利確定日は2営業日前、それより前は3営業日前
J2_MONTHS = (3, 9)
J2_SPLIT = "2008-01-01"

# ── J3 信用残（形だけ）──
J3_URLS = ["https://www.jpx.co.jp/markets/statistics-equities/margin/index.html",
           "https://www.jpx.co.jp/markets/statistics-equities/margin/05.html",
           "https://www.jpx.co.jp/markets/statistics-equities/margin/06.html"]


# ════════════════════ EDINET の一覧を取り足す ════════════════════

def _state_path():
    return os.path.join(HIST_DIR, "state.json")


def load_state():
    try:
        with open(_state_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"done": [], "errors": {}}


def business_days(start, end):
    import holidays
    jp = holidays.Japan(years=range(start.year, end.year + 1))
    d, out = start, []
    while d <= end:
        if d.weekday() < 5 and d not in jp and (d.month, d.day) not in P.BANK_HOLIDAYS:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def collect(max_minutes=COLLECT_MAX_MIN, today=None, sleep=time.sleep):
    """取っていない営業日だけ書類一覧を取り、大量保有関連（変更・訂正も含む）を年ごとの CSV に足す"""
    import build_edinet_holdings as E
    key = E.get_api_key()
    if not key:
        return {"error": "EDINET_API_KEY が無い"}
    os.makedirs(HIST_DIR, exist_ok=True)
    state = load_state()
    done = set(state.get("done") or [])
    today = today or dt.datetime.now(P.JST).date()
    todo = [d for d in business_days(dt.date.fromisoformat(HIST_START), today - dt.timedelta(days=1))
            if d.isoformat() not in done]
    code_map = E.fetch_code_map()
    t0, n_new, n_days = time.time(), 0, 0
    for d in todo:
        if (time.time() - t0) / 60 > max_minutes:
            break
        ds = d.isoformat()
        try:
            body = E.api_get(ds, key)
        except E.EdinetError as ex:
            state.setdefault("errors", {})[ds] = str(ex)[:120]
            done.add(ds)             # 範囲外などで返らない日は、何度も取りに行かない
            sleep(E.REQUEST_WAIT)
            continue
        except Exception as ex:  # noqa: BLE001
            state.setdefault("errors", {})[ds] = f"通信: {type(ex).__name__}"
            sleep(E.REQUEST_WAIT)
            continue
        rows = []
        for doc in body.get("results") or []:
            if not E.is_large_holding(doc):
                continue
            r = E.normalize(doc, ds, code_map)
            if not r:
                continue
            rows.append({"date": ds, "dt": r["dt"], "id": r["id"], "desc": r["desc"], "filer": r["filer"],
                         "filer_code": (doc.get("edinetCode") or "").strip(), "issuer": r["issuer"],
                         "isec": r["isec"], "doc_type": doc.get("docTypeCode") or ""})
        path = os.path.join(HIST_DIR, f"{d.year}.csv")
        new_file = not os.path.exists(path)
        with open(path, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=HIST_FIELDS)
            if new_file:
                w.writeheader()
            w.writerows(rows)
        done.add(ds)
        state.get("errors", {}).pop(ds, None)
        n_new += len(rows)
        n_days += 1
        sleep(E.REQUEST_WAIT)
    state["done"] = sorted(done)
    state["updated"] = dt.datetime.now(P.JST).isoformat(timespec="minutes")
    with open(_state_path(), "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
    left = len([d for d in todo if d.isoformat() not in done])
    return {"days_fetched": n_days, "rows_added": n_new, "days_left": left, "days_done": len(done),
            "errors": len(state.get("errors") or {}), "first_error_dates": sorted(state.get("errors") or {})[:5]}


def load_history():
    rows = []
    if not os.path.isdir(HIST_DIR):
        return rows
    for fn in sorted(os.listdir(HIST_DIR)):
        if re.fullmatch(r"\d{4}\.csv", fn):
            with open(os.path.join(HIST_DIR, fn), encoding="utf-8", newline="") as f:
                rows += list(csv.DictReader(f))
    seen, out = set(), []
    for r in rows:
        if r["id"] not in seen:
            seen.add(r["id"])
            out.append(r)
    return out


# ════════════════════ J1 大量保有 ════════════════════

def is_new_report(desc):
    """新しく5%を超えた届出（大量保有報告書）。変更報告書・訂正は除く"""
    d = (desc or "").strip()
    return d.startswith("大量保有報告書") and "訂正" not in d and "変更" not in d


def yahoo_code(isec):
    s = (isec or "").strip()
    if len(s) == 5 and s.endswith("0"):
        s = s[:4]
    return f"{s}.T" if re.fullmatch(r"[0-9A-Z]{4}", s) else None


def j1_events(hist):
    ev = []
    for r in hist:
        if not is_new_report(r.get("desc")):
            continue
        tk = yahoo_code(r.get("isec"))
        if not tk:
            continue
        try:
            d = dt.date.fromisoformat((r.get("dt") or r["date"])[:10])
        except ValueError:
            continue
        ev.append({"ticker": tk, "date": d, "id": r.get("id", "")})
    return sorted(ev, key=lambda x: (x["ticker"], x["date"]))


def excess_path(close, bench):
    """同じ日付に並べた（銘柄, 市場全体）の対数の終値。bench は前の値で埋める"""
    b = bench.reindex(close.index, method="ffill")
    ok = close.notna() & b.notna() & (close > 0) & (b > 0)
    return np.log(close[ok].astype(float)), np.log(b[ok].astype(float))


def j1_rows(events, prices, bench, hold=J1_HOLD):
    """events: [{ticker, date}]（ticker 順）。prices: {ticker: 終値の Series}。1件＝60営業日の超過（対数）"""
    rows, by = [], {}
    for e in events:
        by.setdefault(e["ticker"], []).append((e["date"], e.get("id", "")))
    for tk, dates in by.items():
        c = prices.get(tk)
        if c is None or len(c) < hold + 5:
            continue
        lc, lb = excess_path(c, bench)
        days = np.array([x.date() for x in lc.index])
        last_i = -10 ** 9
        for d, doc_id in sorted(dates):
            i0 = int(np.searchsorted(days, d, side="right"))      # 提出日の翌営業日
            if i0 >= len(days) or (days[i0] - d).days > J1_MAX_ENTRY_LAG_DAYS:
                continue
            if i0 - last_i < J1_GAP:
                continue
            last_i = i0
            if i0 + hold >= len(days):
                continue
            x = (lc.iloc[i0 + hold] - lc.iloc[i0]) - (lb.iloc[i0 + hold] - lb.iloc[i0])
            row = {"ticker": tk, "date": days[i0].isoformat(), "i0": i0, "x": float(x), "id": doc_id}
            if i0 + J1_HOLD_SUB < len(days):
                row["x20"] = float((lc.iloc[i0 + J1_HOLD_SUB] - lc.iloc[i0]) - (lb.iloc[i0 + J1_HOLD_SUB] - lb.iloc[i0]))
            rows.append(row)
    return rows


def j1_placebo(rows, prices, bench, n_perm=N_PERM, seed=SEED, hold=J1_HOLD):
    """偽薬：同じ銘柄で、届出の前後60営業日を避けたランダムな日に入った場合の平均（件数は同じ）"""
    rng = np.random.default_rng(seed)
    pools, by = {}, {}
    for r in rows:
        by.setdefault(r["ticker"], []).append(r["i0"])
    for tk, starts in by.items():
        lc, lb = excess_path(prices[tk], bench)
        ex = (lc.values[hold:] - lc.values[:-hold]) - (lb.values[hold:] - lb.values[:-hold])
        bad = np.zeros(len(ex), bool)
        for i0 in starts:
            bad[max(0, i0 - J1_GAP): i0 + J1_GAP + 1] = True
        pool = ex[~bad[:len(ex)]]
        if len(pool):
            pools[tk] = (pool, len(starts))
    if not pools:
        return None
    total = sum(k for _, k in pools.values())
    sims = np.empty(n_perm)
    for j in range(n_perm):
        s = 0.0
        for pool, k in pools.values():
            s += float(pool[rng.integers(0, len(pool), k)].sum())
        sims[j] = s / total
    return sims


def judge_j1(r):
    if r.get("n", 0) < J1_MIN_N:
        return "件数不足"
    lo, hi, e, l, p, net = (r.get(k) for k in ("lo", "hi", "early", "late", "p_placebo", "net_bps"))
    if None in (lo, hi, e, l, p, net):
        return "差なし（偶然の範囲）"
    if lo > 0 and e > 0 and l > 0 and p < 0.05 and net > 0:
        return "届出のあと上がりやすい兆し"
    if hi < 0 and e < 0 and l < 0 and p < 0.05:
        return "届出のあと下がりやすい兆し"
    return "差なし（偶然の範囲）"


def j1_stats(rows, sims=None):
    if not rows:
        return {"n": 0, "verdict": "件数不足"}
    res = P.mean_ci([r["x"] for r in rows], [(r["ticker"], r["date"][:7]) for r in rows])
    mid = sorted(r["date"] for r in rows)[len(rows) // 2]
    res.update({"split": mid, "early": P._mean(r["x"] for r in rows if r["date"] < mid),
                "late": P._mean(r["x"] for r in rows if r["date"] >= mid),
                "n_early": sum(r["date"] < mid for r in rows), "n_late": sum(r["date"] >= mid for r in rows),
                "stocks": len({r["ticker"] for r in rows}),
                "first": min(r["date"] for r in rows), "last": max(r["date"] for r in rows)})
    res["net_bps"] = res["mean"] * 1e4 - J1_COST_BPS
    x20 = [r["x20"] for r in rows if "x20" in r]
    res["hold20"] = {"n": len(x20), "mean": P._mean(x20)}
    if sims is not None and len(sims):
        c = float(np.mean(sims))
        res["placebo_mean"] = c
        res["p_placebo"] = float((np.sum(np.abs(sims - c) >= abs(res["mean"] - c)) + 1) / (len(sims) + 1))
    res["by_year"] = {y: {"n": len(v), "mean": P._mean(v)} for y in sorted({r["date"][:4] for r in rows})
                      for v in [[r["x"] for r in rows if r["date"][:4] == y]]}
    res["verdict"] = judge_j1(res)
    return res


def fetch_many(tickers, start, batch=80):
    """Yahoo の日足の終値をまとめて取る → {ticker: Series}
    🆕 2026-11-19 日本株（.T）は生の値段で取り、株式分割の直しもれ・単位のずれを直してから配当の調整をかける（P.jp_fix_frame）"""
    import yfinance as yf
    out = {}
    tickers = sorted(set(tickers))
    for k in range(0, len(tickers), batch):
        part = tickers[k:k + batch]
        for attempt in range(3):
            try:
                df = yf.download(part, start=start, interval="1d", progress=False, auto_adjust=False,
                                 actions=True, group_by="ticker", threads=True)
                break
            except Exception as e:  # noqa: BLE001
                print(f"  ⚠️ 取得失敗 {k}: {type(e).__name__}", file=sys.stderr)
                df = None
                time.sleep(3 * (attempt + 1))
        if df is None or df.empty:
            continue
        for tk in part:
            try:
                sub = (df[tk] if isinstance(df.columns, pd.MultiIndex) else df).dropna(subset=["Close"])
                if str(tk).endswith(".T") and len(sub):
                    sub, _ = P.jp_fix_frame(sub)
                elif "Adj Close" in sub.columns:
                    sub = sub.assign(Close=sub["Adj Close"])
                s = sub["Close"].dropna()
            except KeyError:
                continue
            if len(s) > 30:
                ix = pd.to_datetime(s.index)
                s.index = ix.tz_localize(None) if ix.tz is not None else ix
                out[tk] = s.sort_index()
        time.sleep(1)
    return out


def run_j1():
    hist = load_history()
    if not hist:
        return {"error": "EDINET の一覧がまだ無い（collect を先に）"}
    ev = j1_events(hist)
    if not ev:
        return {"error": "新規の大量保有報告書が0件", "history_rows": len(hist)}
    start = (min(e["date"] for e in ev) - dt.timedelta(days=400)).isoformat()
    prices = fetch_many([e["ticker"] for e in ev] + [J1_BENCH], start)
    bench = prices.pop(J1_BENCH, None)
    if bench is None:
        return {"error": "TOPIX 連動 ETF の値段を取得できず"}
    rows = j1_rows(ev, prices, bench)
    sims = j1_placebo(rows, prices, bench) if rows else None
    out = j1_stats(rows, sims)
    out.update({"history_rows": len(hist), "new_reports": len(ev), "tickers_asked": len({e["ticker"] for e in ev}),
                "tickers_priced": len(prices),
                "history_first": min(r["date"] for r in hist), "history_last": max(r["date"] for r in hist)})
    return out


# ════════════════════ J2 権利付き最終日 ════════════════════

def j2_rows(close):
    """close: 日付の添字の終値。月ごとに（権利確定日＝その月の最終の取引日, 権利付き最終日, 上がりやすさ, 落ち日の1日）"""
    days = [x.date() for x in close.index]
    c = np.asarray(close.values, float)
    last_of_month = {}
    for i, d in enumerate(days):
        last_of_month[(d.year, d.month)] = i
    rows = []
    for (y, m), k in sorted(last_of_month.items()):
        if k == len(days) - 1 and (days[k] + dt.timedelta(days=1)).month == m:
            continue                                             # 月の途中で終わっている最後の月
        lag = 2 if days[k] >= J2_T2_FROM else 3
        j = k - lag                                              # 権利付き最終日
        if j - J2_WINDOW < 0 or j + 1 >= len(c):
            continue
        rows.append({"month": m, "date": days[k].isoformat(),
                     "run": math.log(c[j] / c[j - J2_WINDOW]) * 1e4,
                     "ex": math.log(c[j + 1] / c[j]) * 1e4})
    return rows


def judge_j2(r):
    lo, hi, e, l = r.get("lo"), r.get("hi"), r.get("early"), r.get("late")
    if None in (lo, hi, e, l):
        return "見えない（偶然の範囲）"
    if lo > 0 and e > 0 and l > 0:
        return "権利取りの上昇が見える"
    if hi < 0 and e < 0 and l < 0:
        return "逆向き"
    return "見えない（偶然の範囲）"


def j2_stats(rows):
    tgt = [r for r in rows if r["month"] in J2_MONTHS]
    oth = [r for r in rows if r["month"] not in J2_MONTHS]
    res = P.diff_ci([r["run"] for r in tgt], [r["run"] for r in oth])
    halves = []
    for part in ([r for r in rows if r["date"] < J2_SPLIT], [r for r in rows if r["date"] >= J2_SPLIT]):
        d = P.diff_ci([r["run"] for r in part if r["month"] in J2_MONTHS],
                      [r["run"] for r in part if r["month"] not in J2_MONTHS])
        halves.append(d.get("diff"))
    res["early"], res["late"] = halves
    res["ex_target"] = P._mean(r["ex"] for r in tgt)
    res["ex_other"] = P._mean(r["ex"] for r in oth)
    res["by_month"] = {m: {"n": len(v), "run": P._mean(v)} for m in range(1, 13)
                       for v in [[r["run"] for r in rows if r["month"] == m]] if v}
    res["first"], res["last"] = (rows[0]["date"], rows[-1]["date"]) if rows else (None, None)
    res["verdict"] = judge_j2(res)
    return res


def run_j2():
    s = P.fetch(J2_TICKER, "1d", start=J2_START)
    if s is None:
        return {"error": "日経平均の値段を取得できず"}
    return j2_stats(j2_rows(s["Close"]))


# ════════════════════ J3 信用残（形だけ）════════════════════

def run_j3():
    out = []
    for url in J3_URLS:
        try:
            html = P.http_get(url)
        except Exception as e:  # noqa: BLE001
            out.append({"url": url, "ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"})
            continue
        links = re.findall(r'href="([^"]+)"[^>]*>([^<]{0,80})<', html)
        keep = [(h, t.strip()) for h, t in links
                if re.search(r"csv|xls|zip|pdf|銘柄別|週末|残高|margin", h + t, re.I)]
        text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))
        out.append({"url": url, "ok": True, "chars": len(html), "links": keep[:80],
                    "keywords": {w: text.count(w) for w in ("銘柄別", "週末", "信用取引残高", "買残", "売残", "CSV", "Excel")}})
    return out


# 2026-09-27 の1回目の調べ：銘柄別の週末残高は直近数週の PDF だけ（過去分を機械で集められない）。
# 市場全体の「信用取引現在高 過去推移表」は xls があるので、その中身の形（列・先頭の数行・行数）だけを見る。
J3_FILES_PAGE = "https://www.jpx.co.jp/markets/statistics-equities/margin/06.html"


def run_j3f():
    html = P.http_get(J3_FILES_PAGE)
    urls = sorted({"https://www.jpx.co.jp" + h for h in re.findall(r'href="(/markets/statistics-equities/margin/[^"]+\.xls)"', html)})
    files = []
    for url in urls[:6]:
        try:
            st, raw = P.http_get_bytes(url)
            if st != 200 or not raw:
                files.append({"url": url, "ok": False, "error": f"HTTP {st}"})
                continue
            files.append(dict(P.summarize_table(raw, P.file_kind(raw)), url=url, ok=True))
        except Exception as e:  # noqa: BLE001
            files.append({"url": url, "ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}"})
    return {"files": files}


# ── J3w 市場全体の信用倍率（2026-09-27 午後に PILLAR_PREREG.md へ追記して登録）──
J3W_SHEET = "信用取引現在高"      # 委託・自己・合計の売残高／買残高（株数・金額）
J3W_WEEKLY_GAP = 20              # 月ごとの部分との境＝間が20日を超えたところ（🔧 2026-09-27 訂正：10日では祝日の14日の間で切れた）
J3W_WINDOW = 156                 # 直前156週（その週は含まない）の中での順位
J3W_MIN_HIST = 104
J3W_TAIL = 0.2
J3W_LAG = 4                      # データの日付（金曜）から4営業日後の終値で入る
J3W_HOLD, J3W_HOLD_SUB = 20, 60
J3W_SPLIT = "2015-01-01"
J3W_MIN_N = 100


def _to_date(v):
    if isinstance(v, (dt.date, pd.Timestamp)):
        return pd.Timestamp(v).date()
    try:
        return pd.Timestamp(str(v).strip()[:10]).date()
    except (ValueError, TypeError):
        return None


def parse_margin_sheet(df):
    """「信用取引現在高」の表 → [(日付, 委託の売残株数, 委託の買残株数)]。
    形（2026-09-27 に確認）：「月日」の行に 委託／自己／合計 の見出し、次の行に 売残高・買残高（各2列＝株数・金額）"""
    vals = df.values.tolist()
    hi = next(i for i, r in enumerate(vals) if str(r[0]).strip() == "月日")
    base = next(c for c, v in enumerate(vals[hi]) if str(v).strip().startswith("委託"))
    sub = [str(x).strip() for x in vals[hi + 1]]
    if not (sub[base].startswith("売残") and sub[base + 2].startswith("買残")):
        raise ValueError(f"見出しの並びが想定と違う: {sub[base:base + 4]}")
    out = []
    for r in vals[hi + 2:]:
        d = _to_date(r[0])
        if d is None:
            continue
        try:
            sell, buy = float(str(r[base]).replace(",", "")), float(str(r[base + 2]).replace(",", ""))
        except ValueError:
            continue
        if sell > 0 and buy > 0:
            out.append((d, sell, buy))
    out.sort()
    # 週ごとに続く部分だけ（最後に20日を超えて空いた所＝月ごとの部分との境より後）
    start = 0
    for i in range(1, len(out)):
        if (out[i][0] - out[i - 1][0]).days > J3W_WEEKLY_GAP:
            start = i
    return out[start:]


def j3w_signals(series):
    """[(日付, 売残, 買残)] → [(日付, ＋1 か −1)]。信用倍率が直前156週の中で上位2割なら −1、下位2割なら ＋1"""
    ratios = [(d, b / s) for d, s, b in series]
    out = []
    for i, (d, x) in enumerate(ratios):
        past = [y for _, y in ratios[max(0, i - J3W_WINDOW):i]]
        if len(past) < J3W_MIN_HIST:
            continue
        rank = sum(1 for y in past if y < x) / len(past)
        if rank >= 1 - J3W_TAIL:
            out.append((d, -1))
        elif rank <= J3W_TAIL:
            out.append((d, 1))
    return out


def j3w_rows(signals, close):
    days = [x.date() for x in close.index]
    c = np.asarray(close.values, float)
    dd = np.array(days, dtype="datetime64[D]")
    rows = []
    for d, s in signals:
        k = int(np.searchsorted(dd, np.datetime64(d), side="right")) - 1   # データの日付（その日か直前の取引日）
        i0 = k + J3W_LAG
        if k < 0 or i0 < 21 or i0 + J3W_HOLD >= len(c):
            continue
        v = float(np.std(np.diff(np.log(c[i0 - 20:i0 + 1])), ddof=1))
        if not v > 0:
            continue
        raw = math.log(c[i0 + J3W_HOLD] / c[i0]) / (v * math.sqrt(J3W_HOLD))
        row = {"ticker": "N225", "date": days[i0].isoformat(), "sign": s, "raw": raw, "z": s * raw, "conv": ""}
        if i0 + J3W_HOLD_SUB < len(c):
            row["z60"] = s * math.log(c[i0 + J3W_HOLD_SUB] / c[i0]) / (v * math.sqrt(J3W_HOLD_SUB))
        rows.append(row)
    return rows


def judge_j3w(r):
    if r.get("n", 0) < J3W_MIN_N:
        return "件数不足"
    lo, hi, e, l, p = (r.get(k) for k in ("lo", "hi", "early", "late", "p_perm"))
    if None in (lo, hi, e, l, p):
        return "差なし（偶然の範囲）"
    if lo > 0 and e > 0 and l > 0 and p < 0.05:
        return "個人の信用の偏りの逆の兆し"
    if hi < 0 and e < 0 and l < 0 and p < 0.05:
        return "個人と同じ向きの兆し"
    return "差なし（偶然の範囲）"


def _quarter(date_iso):
    y, m = int(date_iso[:4]), int(date_iso[5:7])
    return f"{y}Q{(m - 1) // 3 + 1}"


def j3w_stats(rows, n_perm=N_PERM, seed=SEED):
    if not rows:
        return {"n": 0, "verdict": "件数不足"}
    res = P.mean_ci([r["z"] for r in rows], [(_quarter(r["date"]), _quarter(r["date"])) for r in rows])
    early = [r["z"] for r in rows if r["date"] < J3W_SPLIT]
    late = [r["z"] for r in rows if r["date"] >= J3W_SPLIT]
    res.update({"early": P._mean(early), "late": P._mean(late), "n_early": len(early), "n_late": len(late),
                "p_perm": P.perm_p(rows, n_perm, seed), "first": rows[0]["date"], "last": rows[-1]["date"],
                "n_long_side": sum(r["sign"] > 0 for r in rows), "n_short_side": sum(r["sign"] < 0 for r in rows)})
    z60 = [r["z60"] for r in rows if "z60" in r]
    res["hold60"] = {"n": len(z60), "mean": P._mean(z60)}
    res["verdict"] = judge_j3w(res)
    return res


def run_j3w():
    import io
    html = P.http_get(J3_FILES_PAGE)
    urls = sorted({"https://www.jpx.co.jp" + h for h in re.findall(r'href="(/markets/statistics-equities/margin/[^"]+\.xls)"', html)})
    series = None
    for url in urls:
        st, raw = P.http_get_bytes(url)
        if st != 200 or not raw:
            continue
        sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None, header=None, engine="xlrd")
        if J3W_SHEET in sheets:
            series = parse_margin_sheet(sheets[J3W_SHEET])
            src = url
            break
    if not series:
        return {"error": "「信用取引現在高」の表が見つからない"}
    s = P.fetch("^N225", "1d", start=(series[0][0] - dt.timedelta(days=60)).isoformat())
    if s is None:
        return {"error": "日経平均の値段を取得できず"}
    out = j3w_stats(j3w_rows(j3w_signals(series), s["Close"]))
    out.update({"source": src, "weeks": len(series), "weeks_first": series[0][0].isoformat(),
                "weeks_last": series[-1][0].isoformat()})
    return out


# ── J1b 届出の中身（保有目的・取得資金）で分ける（2026-09-27 夜 オーナー「進めてください」）──
# まず中身の形だけを見る（j1probe）。要素の名前が分かってから、分け方と判定を PILLAR_PREREG.md に登録して数える。

def fetch_doc_csv(doc_id, key):
    """書類取得API（type=5＝XBRL の CSV・タブ区切り・UTF-16）の本文。取れなければ None"""
    import io
    import urllib.parse
    import urllib.request
    import zipfile
    url = (f"https://api.edinet-fsa.go.jp/api/v2/documents/{urllib.parse.quote(doc_id)}"
           f"?type=5&Subscription-Key={urllib.parse.quote(key)}")
    req = urllib.request.Request(url, headers={"User-Agent": "marketwatch-jp/1.0"})
    with urllib.request.urlopen(req, timeout=40) as r:
        raw = r.read()
    if raw[:2] != b"PK":
        return None
    z = zipfile.ZipFile(io.BytesIO(raw))
    names = [n for n in z.namelist() if n.lower().endswith(".csv")]
    return z.read(names[0]).decode("utf-16", errors="replace") if names else None


def run_j1probe(n_docs=6, sleep=time.sleep):
    """新規の大量保有報告書を数件だけ取り、要素の名前と値の先頭（60字）を並べる（値動きは見ない）"""
    import build_edinet_holdings as E
    key = E.get_api_key()
    if not key:
        return {"error": "EDINET_API_KEY が無い"}
    hist = [r for r in load_history() if is_new_report(r.get("desc"))]
    hist.sort(key=lambda r: r.get("dt") or r["date"], reverse=True)
    picks = hist[:: max(1, len(hist) // n_docs)][:n_docs]
    docs = []
    for r in picks:
        try:
            txt = fetch_doc_csv(r["id"], key)
        except Exception as e:  # noqa: BLE001
            docs.append({"desc": r.get("desc"), "error": f"{type(e).__name__}"})
            continue
        rows = []
        for line in (txt or "").splitlines()[1:]:
            f = [c.strip('"') for c in line.split("\t")]
            if len(f) >= 9:
                rows.append([f[0], f[1][:30], f[2][:30], f[8].replace("\n", " ")[:60]])
        # ⚠️ 値（会社名などを含む）は結果のファイルに残さず、実行の記録（ログ）にだけ出す
        print(f"--- doc {r['date']} {r.get('desc')}")
        for x in rows[:160]:
            print("   " + " | ".join(x))
        docs.append({"desc": r.get("desc"), "date": r["date"], "n_rows": len(rows),
                     "elements": sorted({(x[0], x[1]) for x in rows})})
        sleep(E.RATIO_FETCH_WAIT)
    return {"docs": docs}


J1B_MIN_N = 50
J1B_GROUPS = ["物言う", "潜在株あり", "経営参加・支配", "政策・提携", "純投資", "その他"]
EL_PURPOSE = "jplvh_cor:PurposeOfHolding"
EL_PROPOSAL = "jplvh_cor:ActOfMakingImportantProposalEtc"
EL_RESIDUAL = ("jplvh_cor:NumberOfResidualStocksHeld", "jplvh_cor:NumberOfResidualStocksEtcHeldByFilersAndJointHolders")
EL_FUND_TOTAL = "jplvh_cor:TotalAmountOfFundingForAcquisition"
EL_FUND_OWN = "jplvh_cor:AmountOfOwnFund"
EL_FUND_BORROW = "jplvh_cor:TotalAmountOfBorrowings"
DOCS_FILE = "docs.jsonl"
NEG_PROPOSAL = re.compile(r"^(該当事項|該当)?(は)?(なし|無し|ありません|ない)[。．]?$")
NEG_AFTER = re.compile(r"重要提案行為[^。]{0,40}?(行わ|行う予定は|予定はな|予定はあり|ことはな|ことはあり|意図はな|考えていな)")


def _num(v):
    import unicodedata
    t = unicodedata.normalize("NFKC", str(v or "")).replace(",", "").strip()
    m = re.search(r"-?\d+(?:\.\d+)?", t)
    return float(m.group(0)) if m else None


def parse_doc_fields(csv_text):
    """届出の CSV → {purpose, proposal, residual, fund_total, fund_own, fund_borrow}（共同保有者がいれば足し合わせ・文は重ねる）"""
    purpose, proposal = [], []
    residual = fund_total = fund_own = fund_borrow = None
    for line in (csv_text or "").splitlines()[1:]:
        f = [c.strip('"') for c in line.split("\t")]
        if len(f) < 9:
            continue
        eid, val = f[0], f[8].strip()
        if not val or val in ("－", "-"):
            continue
        if eid == EL_PURPOSE and val not in purpose:
            purpose.append(val)
        elif eid == EL_PROPOSAL and val not in proposal:
            proposal.append(val)
        elif eid in EL_RESIDUAL:
            x = _num(val)
            if x is not None:
                residual = max(residual or 0.0, x)
        elif eid in (EL_FUND_TOTAL, EL_FUND_OWN, EL_FUND_BORROW):
            x = _num(val)
            if x is not None:
                if eid == EL_FUND_TOTAL:
                    fund_total = (fund_total or 0.0) + x
                elif eid == EL_FUND_OWN:
                    fund_own = (fund_own or 0.0) + x
                else:
                    fund_borrow = (fund_borrow or 0.0) + x
    return {"purpose": " / ".join(purpose)[:600], "proposal": " / ".join(proposal)[:300], "residual": residual,
            "fund_total": fund_total, "fund_own": fund_own, "fund_borrow": fund_borrow}


def classify(f):
    """事前登録（J1b）の分け方。上から順に最初に当てはまったもの"""
    pur, prop = f.get("purpose") or "", (f.get("proposal") or "").strip()
    has_prop = bool(prop) and not all(NEG_PROPOSAL.match(p.strip()) for p in prop.split(" / "))
    if has_prop or ("重要提案行為" in pur and not NEG_AFTER.search(pur)):
        return "物言う"
    if (f.get("residual") or 0) > 0 or any(w in pur for w in ("新株予約権", "転換社債", "第三者割当", "引受")):
        return "潜在株あり"
    if any(w in pur for w in ("経営参加", "経営権", "支配", "子会社")):
        return "経営参加・支配"
    if any(w in pur for w in ("政策", "提携", "取引関係", "安定株主")):
        return "政策・提携"
    if "純投資" in pur:
        return "純投資"
    return "その他"


def load_docs():
    out = {}
    path = os.path.join(HIST_DIR, DOCS_FILE)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                    out[d["id"]] = d
                except (ValueError, KeyError):
                    continue
    return out


def collect_docs(max_minutes=COLLECT_MAX_MIN, sleep=time.sleep):
    """新規の届出（証券コードが分かるもの）の中身を1件ずつ取り足す（1.5秒おき・取った分は docs.jsonl）"""
    import build_edinet_holdings as E
    key = E.get_api_key()
    if not key:
        return {"error": "EDINET_API_KEY が無い"}
    have = load_docs()
    todo = [e for e in j1_events(load_history()) if e.get("id") and e["id"] not in have]
    t0, n_ok, n_fail = time.time(), 0, 0
    with open(os.path.join(HIST_DIR, DOCS_FILE), "a", encoding="utf-8") as f:
        for e in todo:
            if (time.time() - t0) / 60 > max_minutes:
                break
            try:
                txt = fetch_doc_csv(e["id"], key)
                rec = dict(parse_doc_fields(txt), id=e["id"], ok=txt is not None)
            except Exception as ex:  # noqa: BLE001
                rec = {"id": e["id"], "ok": False, "error": type(ex).__name__}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n_ok += rec.get("ok", False)
            n_fail += not rec.get("ok", False)
            sleep(E.RATIO_FETCH_WAIT)
    have = load_docs()
    left = len([e for e in j1_events(load_history()) if e.get("id") and e["id"] not in have])
    return {"fetched_ok": n_ok, "fetched_fail": n_fail, "docs_total": len(have), "docs_left": left}


def stock_baseline(prices, bench, rows, hold=J1_HOLD):
    """銘柄ごとの「ふだんの60営業日の対 TOPIX 超過」の平均（届出の前後60営業日を除いた全部の日）"""
    by, out = {}, {}
    for r in rows:
        by.setdefault(r["ticker"], []).append(r["i0"])
    for tk, starts in by.items():
        lc, lb = excess_path(prices[tk], bench)
        ex = (lc.values[hold:] - lc.values[:-hold]) - (lb.values[hold:] - lb.values[:-hold])
        bad = np.zeros(len(ex), bool)
        for i0 in starts:
            bad[max(0, i0 - J1_GAP): i0 + J1_GAP + 1] = True
        pool = ex[~bad[:len(ex)]]
        if len(pool) >= 20:
            out[tk] = float(pool.mean())
    return out


def judge_j1b(group, r):
    if r.get("n", 0) < J1B_MIN_N:
        return "件数不足"
    lo, hi, e, l = r.get("lo"), r.get("hi"), r.get("early"), r.get("late")
    if None in (lo, hi, e, l):
        return "見えない"
    if group == "物言う" and lo > 0 and e > 0 and l > 0:
        return "物言う株主の届出のあと上がりやすい兆し"
    if group == "潜在株あり" and hi < 0 and e < 0 and l < 0:
        return "資金調達の引受先の届出のあと下がりやすい兆し"
    return "見えない" if group in ("物言う", "潜在株あり") else "読むための表"


def j1b_stats(rows, docs, base):
    """rows（J1 の件）に 分け方・ふだんとの差 を付けて、グループごとに数える"""
    items = []
    for r in rows:
        d = docs.get(r.get("id"))
        if not d or not d.get("ok") or r["ticker"] not in base:
            continue
        ft, fb = d.get("fund_total"), d.get("fund_borrow")
        items.append({"ticker": r["ticker"], "date": r["date"], "v": r["x"] - base[r["ticker"]],
                      "g": classify(d), "borrow": bool(ft and fb and ft > 0 and fb / ft > 0.5)})
    if not items:
        return {"n": 0}
    mid = sorted(x["date"] for x in items)[len(items) // 2]
    out = {"n": len(items), "split": mid, "groups": {}, "by_borrow": {}}

    def one(xs):
        r = P.mean_ci([x["v"] for x in xs], [(x["ticker"], x["date"][:7]) for x in xs])
        r["early"] = P._mean(x["v"] for x in xs if x["date"] < mid)
        r["late"] = P._mean(x["v"] for x in xs if x["date"] >= mid)
        return r
    for g in J1B_GROUPS:
        xs = [x for x in items if x["g"] == g]
        r = one(xs) if xs else {"n": 0}
        r["verdict"] = judge_j1b(g, r)
        out["groups"][g] = r
    for k, name in ((True, "借入が半分超"), (False, "それ以外")):
        xs = [x for x in items if x["borrow"] == k]
        out["by_borrow"][name] = one(xs) if xs else {"n": 0}
    out["all"] = one(items)
    return out


def run_j1b():
    hist = load_history()
    docs = load_docs()
    if not hist or not docs:
        return {"error": "EDINET の一覧か届出の中身がまだ無い（collect・docs を先に）"}
    ev = j1_events(hist)
    start = (min(e["date"] for e in ev) - dt.timedelta(days=400)).isoformat()
    prices = fetch_many([e["ticker"] for e in ev] + [J1_BENCH], start)
    bench = prices.pop(J1_BENCH, None)
    if bench is None:
        return {"error": "TOPIX 連動 ETF の値段を取得できず"}
    rows = j1_rows(ev, prices, bench)
    base = stock_baseline(prices, bench, rows)
    out = j1b_stats(rows, docs, base)
    out.update({"rows_j1": len(rows), "docs_ok": sum(1 for d in docs.values() if d.get("ok")),
                "docs_total": len(docs)})
    return out


# ── J1c 誰が・何%・どう取ったか と 値動きの形（2026-12-18 オーナー依頼・PILLAR_PREREG.md「J1c」）──
# 届出の中身を取り直す（docs2.jsonl）。名前・住所は actions/cache の中だけに置き、出力には分けた結果の統計だけを出す。

DOCS2_FILE = "docs2.jsonl"
J1C_MIN_N = 50
J1C_CI_MULT = 2.7 / 2.0          # 99%の幅＝安全側の標準誤差×2.7（まとまりが少ないときは t の補正を同じ割合で）
J1C_E2_DAYS = 180                # 最初の届出から180日以内の変更報告書
J1C_E2_MAX_FETCH = 3             # 1つの最初の届出につき、中身は日付順に最大3件まで取って探す
J1C_R1_BIG = 0.05                # 初日の反応 +5%（対数ではなく単純な率で判定）
J1C_TX_MAX = 4000                # 最近60日の取引の文は先頭4000字まで残す
J1C_HORIZONS = (5, 20, 60, 120)
J1C_FILERS = ["物言う株主の名簿", "物言う（名簿の外）", "海外・ヘッジファンド型", "海外・大手の運用会社や証券（特例報告）",
              "海外・事業会社など", "国内・特例報告（銀行・証券・運用会社）", "国内・運用会社やファンド", "国内・事業会社",
              "国内・個人", "その他"]
J1C_METHODS = ["公開買付け", "第三者割当・新株予約権・転換", "組織再編・相続・贈与", "市場内と市場外の両方",
               "市場内だけ", "市場外（相対など）だけ", "60日の取引なし・読めない"]
J1C_RATIO_BINS = [(5.0, 7.0, "5〜7%"), (7.0, 10.0, "7〜10%"), (10.0, 20.0, "10〜20%"), (20.0, 1e9, "20%以上")]
ACTIVIST_PATTERNS = [
    r"エリオット", r"elliott", r"バリューアクト", r"valueact", r"オアシス", r"oasis", r"ダルトン", r"dalton",
    r"ニッポン・?アクティブ・?バリュー", r"nippon active value", r"パリサー", r"palliser", r"ファラロン", r"farallon",
    r"3d ?インベストメント", r"3d investment", r"スリーディー", r"エフィッシモ", r"effissimo",
    r"ストラテジック・?キャピタル", r"strategic capital", r"アセット・?バリュー・?インベスターズ", r"asset value investors",
    r"タイヨウ・?パシフィック", r"taiyo pacific", r"サード・?ポイント", r"third point", r"スターボード", r"starboard",
    r"ひびき・?パース", r"hibiki path", r"カナメ・?キャピタル", r"kaname capital",
    r"シティインデックスイレブンス", r"^株式会社レノ$", r"エスグラントコーポレーション", r"南青山不動産", r"オフィスサポート",
    r"c&iホールディングス", r"村上世彰", r"野村絢", r"村上貴輝"]
INVEST_WORDS = ["投資", "運用", "ファンド", "組合", "アセット", "キャピタル", "パートナーズ", "アドバイザー", "investment",
                "capital", "partners", "fund", "management", "advisors", "advisers", "asset"]
PREFS = ["北海道", "青森", "岩手", "宮城", "秋田", "山形", "福島", "茨城", "栃木", "群馬", "埼玉", "千葉", "東京", "神奈川",
         "新潟", "富山", "石川", "福井", "山梨", "長野", "岐阜", "静岡", "愛知", "三重", "滋賀", "京都", "大阪", "兵庫", "奈良",
         "和歌山", "鳥取", "島根", "岡山", "広島", "山口", "徳島", "香川", "愛媛", "高知", "福岡", "佐賀", "長崎", "熊本", "大分",
         "宮崎", "鹿児島", "沖縄"]
CITIES = ["札幌市", "仙台市", "さいたま市", "千葉市", "横浜市", "川崎市", "相模原市", "新潟市", "静岡市", "浜松市", "名古屋市",
          "京都市", "大阪市", "堺市", "神戸市", "岡山市", "広島市", "北九州市", "福岡市", "熊本市"]
EL_TX60 = "jplvh_cor:DetailsOfAcquisitionsAndDisposalsOfStocksEtcIssuedByIssuerOfSaidStocksEtcDuringLast60DaysTextBlock"
EL_RATIO_C = "jplvh_cor:HoldingRatioOfShareCertificatesEtc"
EL_PREV_C = "jplvh_cor:HoldingRatioOfShareCertificatesEtcPerLastReport"
_DATE_RE = re.compile(r"(?:19|20)\d{2}\s*[年/／.\-]\s*\d{1,2}\s*[月/／.\-]\s*\d{1,2}|令和\s*\d{1,2}\s*年\s*\d{1,2}\s*月\s*\d{1,2}")


def _nfkc(s):
    import unicodedata
    return unicodedata.normalize("NFKC", str(s or "")).strip()


def _pct(v):
    """割合の値（0.0525 または 5.25）→ %"""
    x = _num(v)
    if x is None:
        return None
    return x * 100.0 if x <= 1.0 else x


def _strip_tags(s):
    s = re.sub(r"(?i)</(tr|p|div|li)>|<br\s*/?>", "\n", s or "")
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    return re.sub(r"[ \t\u3000]+", " ", s).strip()


def parse_doc_fields2(csv_text):
    """届出の CSV → J1b の要素 ＋ 提出者（個人・法人／住所／事業内容／名前）・割合・直前の割合・最近60日の取引の文"""
    out = parse_doc_fields(csv_text)
    first = {}
    names, addrs, tx = [], [], []
    ratio_tot = prev_tot = None
    ratio_max = prev_max = None
    for line in (csv_text or "").splitlines()[1:]:
        f = [c.strip('"') for c in line.split("\t")]
        if len(f) < 9:
            continue
        eid, ctx, val = f[0], f[2], f[8].strip()
        if not val or val in ("－", "-"):
            continue
        if eid in ("jplvh_cor:IndividualOrCorporation", "jplvh_cor:DescriptionOfBusiness"):
            first.setdefault(eid, val)
        elif eid in ("jplvh_cor:Name", "jplvh_cor:FilerNameInEnglishDEI", "jplvh_cor:FilerNameInJapaneseDEI"):
            if val not in names:
                names.append(val)
        elif eid == "jplvh_cor:ResidentialAddressOrAddressOfRegisteredHeadquarter":
            if val not in addrs:
                addrs.append(val)
        elif eid == EL_TX60:
            tx.append(_strip_tags(val))
        elif eid == EL_RATIO_C:
            x = _pct(val)
            if x is not None:
                if ctx == "FilingDateInstant":
                    ratio_tot = x
                ratio_max = max(ratio_max or 0.0, x)
        elif eid == EL_PREV_C:
            x = _pct(val)
            if x is not None:
                if ctx == "FilingDateInstant":
                    prev_tot = x
                prev_max = max(prev_max or 0.0, x)
    out.update({"ind_corp": first.get("jplvh_cor:IndividualOrCorporation", ""),
                "business": first.get("jplvh_cor:DescriptionOfBusiness", "")[:200],
                "names": names[:12], "address": addrs[0][:200] if addrs else "",
                "addresses": [a[:200] for a in addrs[:12]],
                "ratio": ratio_tot if ratio_tot is not None else ratio_max,
                "prev": prev_tot if prev_tot is not None else prev_max,
                "tx60": "\n".join(tx)[:J1C_TX_MAX]})
    return out


def is_foreign(address):
    """住所が海外か（都道府県名・政令指定都市・「日本」を含まない。空なら国内扱い）"""
    a = _nfkc(address)
    if not a:
        return False
    if "日本" in a or "japan" in a.lower():
        return False
    return not any(p in a for p in PREFS) and not any(c in a for c in CITIES)


def is_activist(names):
    for n in names or []:
        s = _nfkc(n).lower()
        for pat in ACTIVIST_PATTERNS:
            if re.search(pat, s):
                return True
    return False


def _invest_like(d):
    s = (_nfkc(d.get("business")) + " " + " ".join(_nfkc(n) for n in d.get("names") or [])).lower()
    return any(w in s for w in INVEST_WORDS)


def is_tokurei(desc):
    return "特例対象株券等" in (desc or "")


def classify_filer(d, desc):
    """事前登録（J1c）の提出者の分け方。上から順に最初に当てはまったもの"""
    if is_activist(d.get("names")):
        return "物言う株主の名簿"
    if classify(d) == "物言う":
        return "物言う（名簿の外）"
    corp = "法人" in (d.get("ind_corp") or "")
    indiv = "個人" in (d.get("ind_corp") or "")
    tok = is_tokurei(desc)
    if is_foreign(d.get("address")):
        if corp and not tok and _invest_like(d):
            return "海外・ヘッジファンド型"
        if tok:
            return "海外・大手の運用会社や証券（特例報告）"
        return "海外・事業会社など"
    if tok:
        return "国内・特例報告（銀行・証券・運用会社）"
    if corp and _invest_like(d):
        return "国内・運用会社やファンド"
    if corp:
        return "国内・事業会社"
    if indiv:
        return "国内・個人"
    return "その他"


def classify_method(tx):
    """最近60日の取引の文 → 取得方法（上から順に）"""
    t = _nfkc(tx).replace("市場内外取引の別", "").replace("市場内外", "")
    if not t or not _DATE_RE.search(t):
        return "60日の取引なし・読めない"
    if "公開買付" in t:
        return "公開買付け"
    if any(w in t for w in ("第三者割当", "割当", "新株予約権", "行使", "転換", "引受")):
        return "第三者割当・新株予約権・転換"
    if any(w in t for w in ("株式交換", "合併", "会社分割", "株式移転", "相続", "贈与")):
        return "組織再編・相続・贈与"
    inside, outside = "市場内" in t, "市場外" in t
    if inside and outside:
        return "市場内と市場外の両方"
    if inside:
        return "市場内だけ"
    if outside:
        return "市場外（相対など）だけ"
    return "60日の取引なし・読めない"


def buy_days(tx):
    """表の中の日付の数（取引の行の数の目安）→ 区分"""
    n = len(_DATE_RE.findall(_nfkc(tx)))
    return "0〜2回" if n <= 2 else ("3〜9回" if n <= 9 else "10回以上")


def ratio_bin(r):
    if r is None:
        return None
    for lo, hi, name in J1C_RATIO_BINS:
        if lo <= r < hi:
            return name
    return None


def load_docs2():
    out = {}
    path = os.path.join(HIST_DIR, DOCS2_FILE)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    d = json.loads(line)
                    out[d["id"]] = d
                except (ValueError, KeyError):
                    continue
    return out


def e2_candidates(hist, events):
    """最初の届出ごとに、同じ提出者・同じ会社の変更報告書（180日以内・日付順）→ {最初の届出の id: [変更報告書の行]}"""
    first = {r["id"]: r for r in hist if r.get("id")}
    by_key = {}
    for r in hist:
        d = (r.get("desc") or "")
        if "変更報告書" not in d or "訂正" in d or not r.get("filer_code"):
            continue
        by_key.setdefault((r["filer_code"], r.get("issuer") or ""), []).append(r)
    for v in by_key.values():
        v.sort(key=lambda r: r.get("dt") or r["date"])
    out = {}
    for e in events:
        h = first.get(e.get("id"))
        if not h or not h.get("filer_code"):
            continue
        d0 = e["date"]
        cands = [r for r in by_key.get((h["filer_code"], h.get("issuer") or ""), [])
                 if d0 < dt.date.fromisoformat(r["date"][:10]) <= d0 + dt.timedelta(days=J1C_E2_DAYS)]
        if cands:
            out[e["id"]] = cands
    return out


def collect_docs2(max_minutes=COLLECT_MAX_MIN, sleep=time.sleep):
    """J1c の中身を取る：①新規の届出 ②その続報の変更報告書（増えた1件が見つかるまで・最大3件）。1.5秒おき"""
    import build_edinet_holdings as E
    key = E.get_api_key()
    if not key:
        return {"error": "EDINET_API_KEY が無い"}
    os.makedirs(HIST_DIR, exist_ok=True)
    hist = load_history()
    ev = j1_events(hist)
    have = load_docs2()
    t0, n_ok, n_fail = time.time(), 0, 0
    path = os.path.join(HIST_DIR, DOCS2_FILE)

    def fetch(doc_id, f):
        nonlocal n_ok, n_fail
        try:
            txt = fetch_doc_csv(doc_id, key)
            rec = dict(parse_doc_fields2(txt), id=doc_id, ok=txt is not None)
        except Exception as ex:  # noqa: BLE001
            rec = {"id": doc_id, "ok": False, "error": type(ex).__name__}
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        have[doc_id] = rec
        n_ok += bool(rec.get("ok"))
        n_fail += not rec.get("ok")
        sleep(E.RATIO_FETCH_WAIT)

    def over():
        return (time.time() - t0) / 60 > max_minutes

    with open(path, "a", encoding="utf-8") as f:
        for e in ev:
            if over():
                break
            if e.get("id") and e["id"] not in have:
                fetch(e["id"], f)
        cands = e2_candidates(hist, ev)
        for eid, rows in cands.items():
            if over():
                break
            for r in rows[:J1C_E2_MAX_FETCH]:
                if over():
                    break
                if r["id"] not in have:
                    fetch(r["id"], f)
                d = have.get(r["id"]) or {}
                if d.get("ok") and d.get("ratio") is not None and d.get("prev") is not None and d["ratio"] > d["prev"]:
                    break
    left1 = sum(1 for e in ev if e.get("id") and e["id"] not in have)
    left2 = sum(1 for rows in e2_candidates(hist, ev).values() for r in rows[:J1C_E2_MAX_FETCH] if r["id"] not in have)
    return {"fetched_ok": n_ok, "fetched_fail": n_fail, "docs2_total": len(have),
            "new_reports_left": left1, "change_reports_left_upper": left2, "e2_events_with_candidates": len(cands)}


def first_increase(cand_rows, docs2):
    """候補（日付順・最大3件）のうち、中身の割合が直前より上がった最初の1件"""
    for r in cand_rows[:J1C_E2_MAX_FETCH]:
        d = docs2.get(r["id"]) or {}
        if d.get("ok") and d.get("ratio") is not None and d.get("prev") is not None and d["ratio"] > d["prev"]:
            return r
    return None


def _ex(lc, lb, a, b):
    return float((lc.iloc[b] - lc.iloc[a]) - (lb.iloc[b] - lb.iloc[a]))


def j1c_paths(events, prices, bench):
    """J1 と同じ入り方・重なりの除き方で、1件ごとに値動きの形（調整前の対 TOPIX 超過）を付ける"""
    rows, by = [], {}
    for e in events:
        by.setdefault(e["ticker"], []).append(e)
    for tk, es in by.items():
        c = prices.get(tk)
        if c is None or len(c) < J1_HOLD + 70:
            continue
        lc, lb = excess_path(c, bench)
        days = np.array([x.date() for x in lc.index])
        last_i = -10 ** 9
        for e in sorted(es, key=lambda x: x["date"]):
            d = e["date"]
            i0 = int(np.searchsorted(days, d, side="right"))
            if i0 >= len(days) or (days[i0] - d).days > J1_MAX_ENTRY_LAG_DAYS:
                continue
            if not e.get("e2") and i0 - last_i < J1_GAP:
                continue
            if not e.get("e2"):
                last_i = i0
            if i0 + J1_HOLD >= len(days):
                continue
            iF = int(np.searchsorted(days, d, side="right")) - 1      # 提出日（か、その前の最後の営業日）
            iB = iF - 1 if iF >= 1 and days[iF] == d else iF          # 提出日の前営業日
            if iB - 60 < 0:
                continue
            row = {"ticker": tk, "date": days[i0].isoformat(), "i0": i0, "id": e.get("id", ""),
                   "pre60": _ex(lc, lb, iB - 60, iB), "r1": _ex(lc, lb, iB, i0)}
            for k in J1C_HORIZONS:
                if i0 + k < len(days):
                    row[f"d{k}"] = _ex(lc, lb, i0, i0 + k)
            rows.append(row)
    return rows


def baseline_k(prices, bench, starts_by_tk, hold):
    out = {}
    for tk, starts in starts_by_tk.items():
        lc, lb = excess_path(prices[tk], bench)
        if len(lc) <= hold + 20:
            continue
        ex = (lc.values[hold:] - lc.values[:-hold]) - (lb.values[hold:] - lb.values[:-hold])
        bad = np.zeros(len(ex), bool)
        for i0 in starts:
            bad[max(0, i0 - J1_GAP): i0 + J1_GAP + 1] = True
        pool = ex[~bad[:len(ex)]]
        if len(pool) >= 20:
            out[tk] = float(pool.mean())
    return out


def ci99(vals, groups):
    if len(vals) < 2:
        return {"n": len(vals), "mean": float(vals[0]) if vals else None, "lo": None, "hi": None}
    from exit_rule_backtest import _mean_se_safe
    m, se, t = _mean_se_safe(vals, groups)
    if not math.isfinite(se):
        return {"n": len(vals), "mean": m, "lo": None, "hi": None}
    w = se * t * J1C_CI_MULT
    return {"n": len(vals), "mean": m, "lo": m - w, "hi": m + w}


def judge_j1c(r, two_sided_names=("上がりやすい兆し", "下がりやすい兆し"), need_cost=True):
    if r.get("n", 0) < J1C_MIN_N:
        return "件数不足"
    lo, hi, e, l, m = (r.get(k) for k in ("lo", "hi", "early", "late", "mean"))
    if None in (lo, hi, e, l, m):
        return "見えない"
    if lo > 0 and e > 0 and l > 0 and (not need_cost or m - J1_COST_BPS / 1e4 > 0):
        return two_sided_names[0]
    if hi < 0 and e < 0 and l < 0:
        return two_sided_names[1]
    return "見えない"


def _summ(xs, mid, key="v"):
    vals = [x[key] for x in xs if x.get(key) is not None]
    sub = [x for x in xs if x.get(key) is not None]
    r = ci99(vals, [(x["ticker"], x["date"][:7]) for x in sub])
    r["early"] = P._mean(x[key] for x in sub if x["date"] < mid)
    r["late"] = P._mean(x[key] for x in sub if x["date"] >= mid)
    return r


def _shape(xs):
    """値動きの形（調整前）：届出前・初日・その後の平均と、上げ続けた／1回で終わった割合"""
    def m(k):
        return P._mean(x[k] for x in xs if x.get(k) is not None)
    full = [x for x in xs if all(x.get(k) is not None for k in ("d20", "d60", "d120"))]
    cont = sum(1 for x in full if x["d20"] > 0 and x["d60"] > x["d20"] and x["d120"] > x["d60"])
    once_base = [x for x in xs if x.get("r1") is not None and x["r1"] >= math.log(1.03) and x.get("d60") is not None]
    once = sum(1 for x in once_base if x["d60"] < 0)
    return {"n": len(xs), "pre60": m("pre60"), "r1": m("r1"), "d5": m("d5"), "d20": m("d20"), "d60": m("d60"),
            "d120": m("d120"), "v": m("v"), "v120": m("v120"),
            "cont_share": cont / len(full) if full else None, "n_full": len(full),
            "once_share": once / len(once_base) if once_base else None, "n_jump": len(once_base),
            "win120": (sum(1 for x in xs if x.get("v120") is not None and x["v120"] > 0) /
                       max(1, sum(1 for x in xs if x.get("v120") is not None))) if any(x.get("v120") is not None for x in xs) else None}


def _r1_bin(r1):
    p = math.exp(r1) - 1
    return "−3%以下" if p <= -0.03 else ("−3〜+3%" if p < 0.03 else ("+3〜+5%" if p < J1C_R1_BIG else ("+5〜+10%" if p < 0.10 else "+10%以上")))


def j1c_stats(items, e2_items):
    """items: J1c の件（v＝調整後60日・v120・分け方つき）。e2_items: 買い増しの続報の件"""
    if not items:
        return {"n": 0}
    mid = sorted(x["date"] for x in items)[len(items) // 2]
    out = {"n": len(items), "split": mid, "first": min(x["date"] for x in items), "last": max(x["date"] for x in items)}
    out["all"] = dict(_summ(items, mid), shape=_shape(items))
    hyp = {}
    h1 = [x for x in items if x["filer"] == "海外・ヘッジファンド型" or (x["filer"] == "物言う株主の名簿" and x["foreign"])]
    h2 = [x for x in items if x["filer"] == "物言う株主の名簿"]
    h3 = [x for x in items if x["method"] == "市場内だけ"]
    h5 = [x for x in items if x.get("r1") is not None and math.exp(x["r1"]) - 1 >= J1C_R1_BIG]
    for name, xs, names, cost in (
            ("H1 海外のヘッジファンド型", h1, ("海外のヘッジファンド型の届出のあと上がりやすい兆し", "海外のヘッジファンド型の届出のあと下がりやすい兆し"), True),
            ("H2 物言う株主の名簿", h2, ("物言う株主の名簿の届出のあと上がりやすい兆し", "物言う株主の名簿の届出のあと下がりやすい兆し"), True),
            ("H3 市場内だけで買い集めた", h3, ("市場内だけで買い集めた届出のあと上がりやすい兆し", "市場内だけで買い集めた届出のあと下がりやすい兆し"), True),
            ("H4 買い増しの続報のあと", e2_items, ("買い増しの続報のあと上がりやすい兆し", "買い増しの続報のあと下がりやすい兆し"), True),
            ("H5 初日+5%以上のあと", h5, ("大きく上がったあとも続く兆し", "大きく上がったあと戻る兆し"), False)):
        r = _summ(xs, mid) if xs else {"n": 0}
        r["verdict"] = judge_j1c(r, names, cost)
        r["shape"] = _shape(xs) if xs else None
        hyp[name] = r
    out["hyp"] = hyp

    def table(keyf, order):
        t = {}
        for g in order:
            xs = [x for x in items if keyf(x) == g]
            if xs:
                t[g] = dict(_summ(xs, mid), shape=_shape(xs))
        return t
    out["by_filer"] = table(lambda x: x["filer"], J1C_FILERS)
    out["by_ratio"] = table(lambda x: x["rbin"], [b[2] for b in J1C_RATIO_BINS])
    out["by_method"] = table(lambda x: x["method"], J1C_METHODS)
    out["by_buydays"] = table(lambda x: x["buydays"], ["0〜2回", "3〜9回", "10回以上"])
    out["by_r1"] = table(lambda x: _r1_bin(x["r1"]), ["−3%以下", "−3〜+3%", "+3〜+5%", "+5〜+10%", "+10%以上"])
    out["by_borrow"] = table(lambda x: "借入が半分超" if x["borrow"] else "それ以外", ["借入が半分超", "それ以外"])
    pre = sorted(x["pre60"] for x in items)
    q1, q2 = pre[len(pre) // 3], pre[2 * len(pre) // 3]
    out["by_pre60"] = table(lambda x: "届出前に下げていた（下位3分の1）" if x["pre60"] < q1 else
                            ("届出前に上げていた（上位3分の1）" if x["pre60"] >= q2 else "その間"),
                            ["届出前に下げていた（下位3分の1）", "その間", "届出前に上げていた（上位3分の1）"])
    # 海外のヘッジファンド型 × 取得方法（読むための表）
    out["hf_by_method"] = {g: dict(_summ(xs, mid), shape=_shape(xs)) for g in J1C_METHODS
                           for xs in [[x for x in h1 if x["method"] == g]] if xs}
    # 上げ続けた株（調整後120日が上位2割）に多かった特徴（読むための表・売買の決まりにしない）
    w = [x for x in items if x.get("v120") is not None]
    if len(w) >= 50:
        cut = sorted(x["v120"] for x in w)[int(len(w) * 0.8)]
        top = [x for x in w if x["v120"] >= cut]
        feat = {}
        for fname, keyf, order in (("提出者", lambda x: x["filer"], J1C_FILERS),
                                   ("取得方法", lambda x: x["method"], J1C_METHODS),
                                   ("割合", lambda x: x["rbin"], [b[2] for b in J1C_RATIO_BINS]),
                                   ("初日の反応", lambda x: _r1_bin(x["r1"]), ["−3%以下", "−3〜+3%", "+3〜+5%", "+5〜+10%", "+10%以上"])):
            feat[fname] = {g: {"top": sum(1 for x in top if keyf(x) == g) / len(top),
                               "all": sum(1 for x in w if keyf(x) == g) / len(w)} for g in order}
        out["top20"] = {"n_all": len(w), "n_top": len(top), "cut": cut, "features": feat}
    if e2_items:
        out["e2_shape"] = _shape(e2_items)
    return out


def run_j1c():
    hist = load_history()
    docs2 = load_docs2()
    if not hist or not docs2:
        return {"error": "EDINET の一覧か J1c の中身（docs2）がまだ無い（collect・docs2 を先に）"}
    ev = j1_events(hist)
    cands = e2_candidates(hist, ev)
    hist_by_id = {r["id"]: r for r in hist}
    e2_ev = []
    for e in ev:
        r = first_increase(cands.get(e["id"], []), docs2)
        if r:
            e2_ev.append({"ticker": e["ticker"], "date": dt.date.fromisoformat(r["date"][:10]), "id": r["id"],
                          "e2": True, "parent": e["id"]})
    start = (min(e["date"] for e in ev) - dt.timedelta(days=400)).isoformat()
    prices = fetch_many([e["ticker"] for e in ev] + [J1_BENCH], start)
    bench = prices.pop(J1_BENCH, None)
    if bench is None:
        return {"error": "TOPIX 連動 ETF の値段を取得できず"}
    rows = j1c_paths(ev, prices, bench)
    kept_parents = {r["id"] for r in rows}
    rows2 = j1c_paths([e for e in e2_ev if e["parent"] in kept_parents], prices, bench)
    starts = {}
    for r in rows + rows2:
        starts.setdefault(r["ticker"], []).append(r["i0"])
    base60 = baseline_k(prices, bench, starts, J1_HOLD)
    base120 = baseline_k(prices, bench, starts, 120)
    items = []
    for r in rows:
        d = docs2.get(r["id"])
        if not d or not d.get("ok") or r["ticker"] not in base60 or r.get("d60") is None:
            continue
        desc = (hist_by_id.get(r["id"]) or {}).get("desc", "")
        ft, fb = d.get("fund_total"), d.get("fund_borrow")
        items.append(dict(r, v=r["d60"] - base60[r["ticker"]],
                          v120=(r["d120"] - base120[r["ticker"]]) if r.get("d120") is not None and r["ticker"] in base120 else None,
                          filer=classify_filer(d, desc), foreign=is_foreign(d.get("address")),
                          method=classify_method(d.get("tx60")), buydays=buy_days(d.get("tx60")),
                          rbin=ratio_bin(d.get("ratio")), borrow=bool(ft and fb and ft > 0 and fb / ft > 0.5)))
    e2_items = [dict(r, v=r["d60"] - base60[r["ticker"]],
                     v120=(r["d120"] - base120[r["ticker"]]) if r.get("d120") is not None and r["ticker"] in base120 else None)
                for r in rows2 if r["ticker"] in base60 and r.get("d60") is not None]
    out = j1c_stats(items, e2_items)
    out.update({"rows_events": len(rows), "docs2_ok": sum(1 for d in docs2.values() if d.get("ok")),
                "docs2_total": len(docs2), "e2_found": len(e2_ev), "e2_rows": len(e2_items),
                "e2_with_candidates": len(cands), "method_unread": sum(1 for x in items if x["method"] == J1C_METHODS[-1])})
    return out


def _render_j1c(c, f):
    L = ["## J1c 誰が・何%・どう取ったか と 値動きの形", ""]
    if c.get("error"):
        return L + [f"- ⚠️ 計算できず: {c['error']}", ""]
    a = c.get("all") or {}
    L += [f"- 値＝届出の翌営業日に入ってからの対 TOPIX 超過 − その銘柄のふだん（判定は60営業日・幅は99%）",
          f"- 全体 {c.get('n', 0)}件（{c.get('first')}〜{c.get('last')}）・平均 {f(a.get('mean'), 4)}（99%の幅 {f(a.get('lo'), 4)}〜{f(a.get('hi'), 4)}）・境 {c.get('split')}",
          f"- 買い増しの続報 {c.get('e2_rows', 0)}件（見つかった {c.get('e2_found', 0)}・候補のあった最初の届出 {c.get('e2_with_candidates', 0)}）・"
          f"取引の文が読めなかった {c.get('method_unread', 0)}件・中身 {c.get('docs2_ok')}/{c.get('docs2_total')}", "",
          "### 判定（事前登録の5つ）", "",
          "| 問い | 件数 | 平均 | 99%の幅 | 前半 | 後半 | 判定 |", "|---|---:|---:|---|---:|---:|---|"]
    for k, r in (c.get("hyp") or {}).items():
        L.append(f"| {k} | {r.get('n', 0)} | {f(r.get('mean'), 4)} | {f(r.get('lo'), 4)}〜{f(r.get('hi'), 4)} | "
                 f"{f(r.get('early'), 4)} | {f(r.get('late'), 4)} | {r.get('verdict')} |")
    hdr = ["| 区分 | 件数 | 調整後60日 | 99%の幅 | 前半 | 後半 | 届出前60日 | 初日 | 5日 | 20日 | 60日 | 120日 | 調整後120日 | 上げ続けた | 1回で終わった |",
           "|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]

    def rowl(g, r):
        s = r.get("shape") or {}
        pc = (lambda v: "—" if v is None else f"{v * 100:.0f}%")
        return (f"| {g} | {r.get('n', 0)} | {f(r.get('mean'), 4)} | {f(r.get('lo'), 4)}〜{f(r.get('hi'), 4)} | {f(r.get('early'), 4)} | "
                f"{f(r.get('late'), 4)} | {f(s.get('pre60'), 4)} | {f(s.get('r1'), 4)} | {f(s.get('d5'), 4)} | {f(s.get('d20'), 4)} | "
                f"{f(s.get('d60'), 4)} | {f(s.get('d120'), 4)} | {f(s.get('v120'), 4)} | {pc(s.get('cont_share'))} | {pc(s.get('once_share'))}（{s.get('n_jump', 0)}） |")
    L += ["", "### 読むための表（形の列は調整前の対 TOPIX 超過の平均・対数）", "", "全体と5つの問い", ""] + hdr
    L.append(rowl("全体", a | {"shape": a.get("shape")}))
    for k, r in (c.get("hyp") or {}).items():
        L.append(rowl(k, r))
    for title, key in (("提出者", "by_filer"), ("保有割合", "by_ratio"), ("取得方法", "by_method"),
                       ("買った日の回数（最近60日）", "by_buydays"), ("初日の反応", "by_r1"), ("届出前60日の値動き", "by_pre60"),
                       ("取得資金の借入", "by_borrow"), ("海外のヘッジファンド型 × 取得方法", "hf_by_method")):
        t = c.get(key) or {}
        if t:
            L += ["", title, ""] + hdr + [rowl(g, r) for g, r in t.items()]
    tp = c.get("top20")
    if tp:
        L += ["", f"### 上げ続けた株（調整後120日が上位2割＝{f(tp['cut'], 3)} 以上・{tp['n_top']}/{tp['n_all']}件）に多かった特徴（読むための表・売買の決まりにしない）", "",
              "| 特徴 | 区分 | 上位2割での割合 | 全体での割合 |", "|---|---|---:|---:|"]
        for fname, d in tp["features"].items():
            for g, v in d.items():
                L.append(f"| {fname} | {g} | {v['top'] * 100:.1f}% | {v['all'] * 100:.1f}% |")
    L += ["", "- 「上げ続けた」＝20日後>0・60日後>20日後・120日後>60日後の割合。「1回で終わった」＝初日 +3% 以上のうち60日後<0 の割合（かっこ内はその件数）",
          "- ⚠️ 上場廃止（TOB・MBO など）になった会社は入らない＝物言う株主の狙った会社の上振れが抜けやすい", ""]
    return L


# ════════════════════ 出力 ════════════════════

def render_md(res):
    f = P._f
    L = ["# 新しい柱・第2波（日本株）の結果", "",
         f"作成: {res['generated_at']}（GitHub Actions で計算）。事前登録＝`{P.PREREG}` の「第2波・日本株」（指紋 sha256 `{(res.get('prereg_sha256') or '')[:16]}…`）。",
         "**個別の銘柄名は載せない**（統計だけ）。どれも売買の決まりではない。", ""]
    c = res.get("collect")
    if c:
        L += ["## EDINET の一覧の取り足し", "",
              f"- {json.dumps(c, ensure_ascii=False)}", ""]
    j1 = res.get("j1")
    if j1:
        L += ["## J1 大量保有報告書（新しく5%を超えた届出）のあとの株価", ""]
        if j1.get("error"):
            L += [f"- ⚠️ 計算できず: {j1['error']}", ""]
        else:
            L += [f"- **判定（60営業日）：{j1['verdict']}**",
                  f"- 値＝その株の値動き−TOPIX 連動 ETF の値動き（60営業日・対数）。プラスなら市場全体を上回った",
                  f"- 件数 {j1.get('n', 0)}（{j1.get('stocks', 0)}銘柄・{j1.get('first')}〜{j1.get('last')}）・平均 {f(j1.get('mean'), 4)}"
                  f"（95%の幅 {f(j1.get('lo'), 4)}〜{f(j1.get('hi'), 4)}）",
                  f"- 前半 {f(j1.get('early'), 4)}（{j1.get('n_early', 0)}件）／後半 {f(j1.get('late'), 4)}（{j1.get('n_late', 0)}件）・境 {j1.get('split')}",
                  f"- 偽薬（同じ銘柄のランダムな日）の平均 {f(j1.get('placebo_mean'), 4)}・偽薬との比較 p={f(j1.get('p_placebo'), 3, False)}",
                  f"- 費用（往復0.2%）を引いた平均＝{f(j1.get('net_bps'), 1)} ベーシスポイント／20営業日（読むための表）{f((j1.get('hold20') or {}).get('mean'), 4)}",
                  f"- データ：EDINET の一覧 {j1.get('history_rows')} 件（{j1.get('history_first')}〜{j1.get('history_last')}）・新規の届出 {j1.get('new_reports')} 件・"
                  f"値段が取れた銘柄 {j1.get('tickers_priced')}/{j1.get('tickers_asked')}（上場廃止は入らない）", ""]
            if j1.get("by_year"):
                L += ["| 入った年 | 件数 | 平均 |", "|---|---:|---:|"]
                L += [f"| {y} | {v['n']} | {f(v['mean'], 4)} |" for y, v in j1["by_year"].items()]
                L.append("")
    j2 = res.get("j2")
    if j2:
        L += ["## J2 権利付き最終日に向けた日経平均", ""]
        if j2.get("error"):
            L += [f"- ⚠️ 計算できず: {j2['error']}", ""]
        else:
            L += [f"- **判定：{j2['verdict']}**（{j2.get('first')}〜{j2.get('last')}）",
                  f"- 権利付き最終日の10営業日前→当日（ベーシスポイント）：3月・9月 {f(j2.get('mean_a'), 1)}（{j2.get('n_a')}回）／ほかの月 {f(j2.get('mean_b'), 1)}（{j2.get('n_b')}回）",
                  f"- 差 {f(j2.get('diff'), 1)}（95%の幅 {f(j2.get('lo'), 1)}〜{f(j2.get('hi'), 1)}）・前半（2007年まで）{f(j2.get('early'), 1)}／後半（2008年から）{f(j2.get('late'), 1)}",
                  f"- 読むための表：権利落ち日の1日 3月・9月 {f(j2.get('ex_target'), 1)}／ほかの月 {f(j2.get('ex_other'), 1)}（指数は配当の分だけ機械的に下がる）", "",
                  "| 月 | 回数 | 10営業日の平均 |", "|---|---:|---:|"]
            L += [f"| {m}月 | {v['n']} | {f(v['run'], 1)} |" for m, v in (j2.get("by_month") or {}).items()]
            L.append("")
    j3 = res.get("j3")
    if j3:
        L += ["## J3 信用残（資料の形を調べただけ）", ""]
        for p in j3:
            if not p.get("ok"):
                L.append(f"- {p['url']}：取得できず（{p.get('error', '')}）")
            else:
                kw = ", ".join(f"{k}={v}" for k, v in p["keywords"].items() if v)
                L.append(f"- {p['url']}：資料らしいリンク {len(p['links'])} 件／キーワード {kw or 'なし'}")
        L.append("")
    b = res.get("j1b")
    if b:
        L += ["## J1b 届出の中身で分ける（その銘柄のふだんとの差）", ""]
        if b.get("error"):
            L += [f"- ⚠️ 計算できず: {b['error']}", ""]
        else:
            a = b.get("all") or {}
            L += [f"- 値＝届出のあと60営業日の対 TOPIX 超過 − その銘柄のふだんの60営業日の対 TOPIX 超過の平均（プラス＝その銘柄にしては上）",
                  f"- 全体 {a.get('n', 0)}件・平均 {f(a.get('mean'), 4)}（95%の幅 {f(a.get('lo'), 4)}〜{f(a.get('hi'), 4)}）・前半 {f(a.get('early'), 4)}／後半 {f(a.get('late'), 4)}（境 {b.get('split')}）", "",
                  "| 分け方 | 件数 | 平均 | 95%の幅 | 前半 | 後半 | 判定 |", "|---|---:|---:|---|---:|---:|---|"]
            for g, r in (b.get("groups") or {}).items():
                L.append(f"| {g} | {r.get('n', 0)} | {f(r.get('mean'), 4)} | {f(r.get('lo'), 4)}〜{f(r.get('hi'), 4)} | "
                         f"{f(r.get('early'), 4)} | {f(r.get('late'), 4)} | {r.get('verdict', '—')} |")
            L += ["", "読むための表（取得資金に占める借入）", "", "| 区分 | 件数 | 平均 | 95%の幅 |", "|---|---:|---:|---|"]
            for g, r in (b.get("by_borrow") or {}).items():
                L.append(f"| {g} | {r.get('n', 0)} | {f(r.get('mean'), 4)} | {f(r.get('lo'), 4)}〜{f(r.get('hi'), 4)} |")
            L += ["", f"- 中身が取れた届出 {b.get('docs_ok')}/{b.get('docs_total')}・J1 の件 {b.get('rows_j1')}", ""]
    c1c = res.get("j1c")
    if c1c:
        L += _render_j1c(c1c, f)
    d2 = res.get("docs2")
    if d2:
        L += ["## J1c の中身の取り足し", "", f"- {json.dumps(d2, ensure_ascii=False)}", ""]
    dc = res.get("docs")
    if dc:
        L += ["## 届出の中身の取り足し", "", f"- {json.dumps(dc, ensure_ascii=False)}", ""]
    w = res.get("j3w")
    if w:
        L += ["## J3w 市場全体の信用倍率（お客さんの口座）と、その後の日経平均", ""]
        if w.get("error"):
            L += [f"- ⚠️ 計算できず: {w['error']}", ""]
        else:
            L += [f"- **判定（20営業日）：{w.get('verdict')}**（週ごとのデータ {w.get('weeks')} 週・{w.get('weeks_first')}〜{w.get('weeks_last')}）",
                  "- 値＝（買いに偏った週は−1・売りに偏った週は＋1）×その後の日経平均の値動き÷普段のばらつき。**プラスなら個人の逆が当たり**",
                  f"- 件数 {w.get('n', 0)}（上を予想 {w.get('n_long_side', 0)}・下を予想 {w.get('n_short_side', 0)}）・平均 {f(w.get('mean'))}"
                  f"（95%の幅 {f(w.get('lo'))}〜{f(w.get('hi'))}）",
                  f"- 前半（2014年まで）{f(w.get('early'))}（{w.get('n_early', 0)}件）／後半（2015年から）{f(w.get('late'))}（{w.get('n_late', 0)}件）・偽薬との比較 p={f(w.get('p_perm'), 3, False)}",
                  f"- 60営業日（読むための表）{f((w.get('hold60') or {}).get('mean'))}（{(w.get('hold60') or {}).get('n', 0)}件）",
                  "- 生の残高の数字は載せない（二次利用の決まりが未確認のため）", ""]
    j3f = res.get("j3f")
    if isinstance(j3f, dict) and j3f.get("files"):
        L += ["### J3 市場全体の信用残の資料の中身の形", ""]
        for x in j3f["files"]:
            if not x.get("ok"):
                L.append(f"- {x['url']}：取得できず（{x.get('error', '')}）")
            else:
                sh = "、".join(f"{k}（{v['rows']}行×{v['cols']}列）" for k, v in (x.get("sheets") or {}).items())
                L.append(f"- {x['url']}：{x['kind']}・{sh or x.get('rows')}")
        L.append("")
    L += ["---", "", "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


PARTS = {"collect": collect, "j1": run_j1, "j2": run_j2, "j3": run_j3, "j3f": run_j3f, "j3w": run_j3w,
         "j1probe": run_j1probe, "docs": collect_docs, "j1b": run_j1b,
         "docs2": collect_docs2, "j1c": run_j1c}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", default="j2,j3", help="collect,j1,j2,j3 をカンマ区切り")
    ap.add_argument("--max-minutes", type=float, default=COLLECT_MAX_MIN)
    a = ap.parse_args(argv)
    parts = [x.strip() for x in a.part.split(",") if x.strip()]
    bad = [x for x in parts if x not in PARTS]
    if bad:
        ap.error(f"知らない part: {bad}")
    res = {}
    if os.path.exists(OUT_JSON):
        try:
            with open(OUT_JSON, encoding="utf-8") as f:
                res = {k: v for k, v in json.load(f).items() if k in PARTS}
        except (OSError, ValueError):
            res = {}
    res.update({"generated_at": dt.datetime.now(P.JST).isoformat(timespec="minutes"),
                "prereg_file": P.PREREG, "prereg_sha256": P.prereg_sha256()})
    for part in parts:
        print(f"▶ {part}", flush=True)
        try:
            res[part] = PARTS[part](max_minutes=a.max_minutes) if part in ("collect", "docs", "docs2") else PARTS[part]()
        except Exception as e:  # noqa: BLE001
            res[part] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
            print(f"  ⚠️ {part} 失敗: {res[part]['error']}", file=sys.stderr)
    if isinstance(res.get("j3f"), dict):
        print(json.dumps(res["j3f"], ensure_ascii=False)[:12000])
    if isinstance(res.get("j3"), list):
        for p in res["j3"]:
            print(json.dumps(p, ensure_ascii=False)[:6000])
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1, default=str)
    md = render_md(res)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
