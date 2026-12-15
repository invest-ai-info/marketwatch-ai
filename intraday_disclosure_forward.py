# -*- coding: utf-8 -*-
"""DC1F：取引時間中に出た業績予想の修正のあと、引けまで同じ向きに動き続けるか（前向き・PILLAR_PREREG.md「DC1F」）。

2026-12-15 オーナー「自動売買で効きそうな新しい手法を考えてください」→ 候補③「場中の開示のあと、引けまで持つ」→「すべて進めてください」。

- 出来事：J51 の台帳（`tdnet-reaction.csv`）のうち **2026-12-16 以降の開示**で、取引時間中（場中）の 9:00〜14:55 に出た
  上方修正（U）・下方修正（D）。前の取引日の売買代金 1億円以上
- 入る値＝開示の時刻の5分あと以降に始まる最初の5分足の始値（15:00 までに始まる足・昼休みの開示は後場の最初の足）。
  出る値＝その日の終値。同じ時間の TOPIX の ETF（1306）を引く
- 値＝U：（終値÷入る値）−（1306 の同じ比）− 0.10％（買い）／D：（1306 の比）−（終値÷入る値）− 0.20％（売り＝買わない目印）
- 判定：U は 200件・D は 100件、どちらも開示の日が20日に届いた日に1回だけ（平均がプラス・開示の日でまとめた z ≥ 2.24・
  前半と後半がともにプラス）。一度決めたら変えない。途中の平均は出さない（件数だけ）
- 記録（値段は置かない＝入る値を 1 とした比だけ）：終値の比・1306 の比・開示の前の足の終値から入る値までの比（読むだけ）

⚠️ 5分足は約16分遅れで届く＝この記録は後から数えたもので、実際にその値で買えたとは限らない。
⚠️ 出力（intraday-disclosure-forward.csv／.json）は GitHub 側で生成＝ローカルから push しない（SYNC禁忌）。

実行: python intraday_disclosure_forward.py      （tdnet-reaction.yml の中・J52F のあと）
"""
import csv
import datetime as dt
import statistics
import sys
import time

import disclosure_timing_forward as F
import tdnet_reaction as TR

JST = TR.JST
START = "2026-12-16"
OUT_CSV, OUT_JSON = "intraday-disclosure-forward.csv", "intraday-disclosure-forward.json"
T_FIRST, T_LAST = (9, 0), (14, 55)          # 開示の時刻
WAIT_MIN = 5
ENTRY_LAST = (15, 0)                        # 入る足はこの時刻までに始まる
MIN_TV = 1e8
COST = {"U": 0.001, "D": 0.002}
GOAL_N = {"U": 200, "D": 100}
GOAL_DAYS = 20
Z_NEED = statistics.NormalDist().inv_cdf(1 - 0.025 / 2)      # 問いが2つ＝片側 0.0125 → 2.24
INTRA_DAYS = 4                              # 開示の日からこの暦日以内に5分足を取る
PAUSE = 0.15
COLS = ("date", "code", "kind", "time", "tv_prev", "entry_at", "c", "tc", "pre", "ok")
KINDS = {"U": "上方修正（買い）", "D": "下方修正（売り）"}
TITLES = {"U": "取引時間中に出た上方修正を、開示の5分あとの5分足の始値で買い、その日の引けで売る（TOPIX の ETF を引く・費用 0.10％）",
          "D": "取引時間中に出た下方修正を、開示の5分あとの5分足の始値で売り、その日の引けで買い戻す（TOPIX の ETF を引く・費用 0.20％・買わない目印）"}


def hm(s):
    try:
        h, m = str(s).split(":")[:2]
        return int(h), int(m)
    except ValueError:
        return None


def events_from_ledger(rows, start=START):
    out = []
    for r in rows:
        t = hm(r.get("time"))
        if r.get("date", "") < start or r.get("slot") != "場中" or t is None or not (T_FIRST <= t <= T_LAST):
            continue
        k = F.kind_of(r)
        if k:
            out.append({"date": r["date"], "code": r["code"], "kind": k, "time": r["time"]})
    return out


def entry_bar(bars5, day, t):
    """→ (入る足の時刻, 始値, 開示の前の最後の足の終値)。入れなければ None"""
    xs = sorted((b[0], b[1], b[4]) for b in bars5 or [] if b[0].date().isoformat() == day)
    h, m = t
    lim = dt.time(h, m)
    go = (dt.datetime.combine(dt.date.fromisoformat(day), lim) + dt.timedelta(minutes=WAIT_MIN)).time()
    pre = [c for ts, o, c in xs if (ts + dt.timedelta(minutes=5)).time() <= lim]
    for ts, o, c in xs:
        if ts.time() >= go:
            if (ts.hour, ts.minute) > ENTRY_LAST:
                return None
            return ts, o, (pre[-1] if pre else None)
    return None


def fill(row, daily, tx_daily, b5, tx5, prev_day):
    """1件を値段で埋める。→ 行（ok＝1 数える／0 数えない／空＝まだ）"""
    day, t = row["date"], hm(row["time"])
    if day not in daily or day not in tx_daily or not daily[day][1] or not tx_daily[day][1]:
        return row
    if prev_day and prev_day in daily and daily[prev_day][1]:
        row["tv_prev"] = f"{daily[prev_day][1] * daily[prev_day][2] / 1e8:.2f}"
    e = entry_bar(b5, day, t)
    if not e or not e[1]:
        row["ok"] = "0"
        return row
    ts, px, pre = e
    te = next((o for tt, o, *_ in sorted(tx5 or []) if tt >= ts and tt.date() == ts.date() and o), None)
    if not te:
        row["ok"] = "0"
        return row
    row["entry_at"] = ts.strftime("%H:%M")
    row["c"] = f"{daily[day][1] / px:.5f}"
    row["tc"] = f"{tx_daily[day][1] / te:.5f}"
    row["pre"] = f"{px / pre:.5f}" if pre else ""
    tv = TR.num(row.get("tv_prev"))
    row["ok"] = "1" if tv is not None and tv * 1e8 >= MIN_TV else "0"
    return row


def value(row):
    c, tc = TR.num(row.get("c")), TR.num(row.get("tc"))
    if c is None or tc is None or str(row.get("ok")) != "1":
        return None
    return (c - tc - COST["U"]) if row["kind"] == "U" else (tc - c - COST["D"])


def judge(rows, today):
    out = {}
    for kind in KINDS:
        vals = sorted((r["date"], v) for r in rows if r.get("kind") == kind for v in [value(r)] if v is not None)
        days = len({d for d, _ in vals})
        res = {"n": len(vals), "days": days}
        if len(vals) >= GOAL_N[kind] and days >= GOAL_DAYS:
            mean, z, _ = TR.cluster_z(vals)
            h = len(vals) // 2
            m1 = sum(v for _, v in vals[:h]) / h
            m2 = sum(v for _, v in vals[h:]) / (len(vals) - h)
            ok = bool(mean > 0 and z is not None and z >= Z_NEED and m1 > 0 and m2 > 0)
            res.update(decided_on=today, mean=round(mean, 6), z=round(z, 3) if z is not None else None, first_half=round(m1, 6),
                       second_half=round(m2, 6), status="go" if ok else "stop", lo=None, hi=None,
                       reason=("✅ 費用後もプラス" if ok else "✕ 見えない") + f"（{len(vals)}件・平均 {mean * 100:+.2f}％・z {z:.2f}）")
        out[kind] = res
    return out


def run(ledger_rows, old_rows, now, getter=None, pause=PAUSE, log=print):
    getter = getter or TR.fetch_chart
    rows = {(r["date"], r["code"]): r for r in old_rows}
    for ev in events_from_ledger(ledger_rows):
        rows.setdefault((ev["date"], ev["code"]), dict({k: "" for k in COLS}, **ev))
    todo = [r for r in rows.values() if r.get("ok") not in ("0", "1") and TR.matured(r["date"], now)]
    if not todo:
        return list(rows.values())
    tx_daily = F.bar_map(getter(TR.TOPIX, "1d", "1mo") or [])
    days = sorted(tx_daily)
    tx5 = getter(TR.TOPIX, "5m", "5d") or []
    n = 0
    for r in todo:
        if (now.date() - dt.date.fromisoformat(r["date"])).days > INTRA_DAYS:
            r["ok"] = "0"                                    # 5分足の窓を過ぎた＝数えない
            continue
        if r["date"] not in days:
            continue
        time.sleep(pause)
        daily = F.bar_map(getter(r["code"], "1d", "1mo") or [])
        time.sleep(pause)
        b5 = getter(r["code"], "5m", "5d") or []
        i = days.index(r["date"])
        fill(r, daily, tx_daily, b5, tx5, days[i - 1] if i > 0 else None)
        n += 1
    log(f"  DC1F：出来事 {len(rows)}件・今回うめた {n}件")
    return list(rows.values())


def read_csv(path=OUT_CSV):
    try:
        with open(path, encoding="utf-8-sig") as fh:
            return list(csv.DictReader(fh))
    except OSError:
        return []


def save_csv(rows, path=OUT_CSV):
    rows = sorted(rows, key=lambda r: (r["date"], r["time"], r["code"]))
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})


def status_lines(js):
    L = []
    for kind, name in KINDS.items():
        v = (js.get("verdicts") or {}).get(kind) or (js.get("progress") or {}).get(kind) or {}
        L.append(f"・{name}：{v.get('n', 0)}件・開示の日 {v.get('days', 0)}日（{GOAL_N[kind]}件・{GOAL_DAYS}日で1回だけ判定）"
                 + (f"・{v['reason']}" if v.get("reason") else ""))
    return L


def main(argv=None):
    now = dt.datetime.now(JST)
    rows = run(TR.read_ledger(), read_csv(), now)
    save_csv(rows)
    prev = TR.read_json(OUT_JSON, {})
    cells = judge(rows, now.date().isoformat())
    verdicts = dict(prev.get("verdicts") or {})                 # 一度決めた判定は変えない
    for k, v in cells.items():
        if v.get("status") and k not in verdicts:
            verdicts[k] = v
    js = {"registered": "DC1F（2026-12-15）", "kind": "forward", "fwd_start": START, "updated": now.isoformat(timespec="minutes"),
          "goal_n": GOAL_N, "goal_days": GOAL_DAYS, "titles": dict(TITLES), "events": len(rows),
          "progress": {k: {"n": v["n"], "days": v["days"]} for k, v in cells.items()}, "verdicts": verdicts}
    TR.save_json(js, OUT_JSON)
    print("\n".join(status_lines(js)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
