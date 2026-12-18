# -*- coding: utf-8 -*-
"""SW2 シグナル研究の幕引き・やり直し（2026-12-18 オーナー「銘柄はグループではなく必ず個別で…利幅の段階、損切りの段階もすべて最適なものを
見つけてから…重要な指標で外した方がいいのか、外さない方がいいのかも…朝方のスプレッドの大きい時間帯の取引も避ける…今までに検証した細分化の
やり方をすべてパスしたものだけを外して…一か月平均がプラスになるものは自動売買の研究へ、マイナスになるものは研究を終えて」）。
決まり＝PILLAR_PREREG.md「SW2」（数える前にコミット）。

  1 シグナルごとに、Yahoo の1時間足で入ったあとの値動きをたどり、損切り6段階×利確7段階＝42通りの決着を出す（同じ足で両方なら損切り）
  2 区画（銘柄は必ず個別）ごとに、前の3分の2の期間で「42通り×重要指標で外す・外さない」の84通りから1回あたり平均R（費用後）が最大のものを選ぶ
  3 その設定を後ろの3分の1の期間に当て、100万円からの1か月平均がプラス → 自動売買の研究へ／ゼロ以下 → 終える／回数が足りない → 待つ

  python signal_wind_down2.py check   … 回数だけ（損益は出さない）
  python signal_wind_down2.py run     … 結果（1回だけ・登録の文に指紋が無ければ動かない）→ signal-wind-down2.json（生成物）
⚠️ 研究の記録で、投資助言ではない。
"""
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
CODE_FILES = ("signal_wind_down2.py",)
OUT = "signal-wind-down2.json"
SL_STEPS = (0.5, 0.75, 1.0, 1.5, 2.0, 3.0)          # 損切り＝ATR の何倍
TP_STEPS = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0)      # 利確＝ATR の何倍
EVENT_OPTS = ("all", "skip")                          # 重要指標を外さない／外す
EVENT_HOURS = 24                                      # 発火のときに見えていた重要指標（impact=high）がこの時間以内なら「指標あり」
BOUNDARY = "2026-09-03"                               # SW1 と同じ境目（前＝探す・後ろ＝確かめる）
MIN_SEARCH = 20                                       # 探す期間で設定を選べる最低回数
MIN_CONFIRM = 10                                      # 確かめる期間で判定できる最低回数
EXPIRY_DAYS = {"1h": 7, "4h": 7, "1d": 21}            # evaluate_signal_outcomes と同じ期限（期限の足の終値で手じまう）
NY_AVOID = (16 * 60 + 45, 19 * 60)                    # ニューヨーク 16:45〜19:00 の入りは避け、19:00 の足の始値で入る
AXES = ("direction", "tf", "signal", "trend")         # 今までの細分化の軸（グループは個別の銘柄に置き換える）


def code_sha(root=ROOT):
    h = hashlib.sha256()
    for f in CODE_FILES:
        with open(os.path.join(root, f), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


def check_registered(root=ROOT):
    t = open(os.path.join(root, "PILLAR_PREREG.md"), encoding="utf-8").read()
    i = t.find("## SW2 ")
    sec = t[i:t.find("\n## ", i + 5)] if i >= 0 else ""
    if code_sha(root)[:12] not in sec:
        raise SystemExit(f"PILLAR_PREREG.md の「SW2」に道具の指紋 {code_sha(root)[:12]} がありません（数える前に登録する）")


# ─────────────────────────── 値段 ───────────────────────────
def fetch_1h(sym, p1, p2):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1h&period1={p1}&period2={p2}"
    for k in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            r = json.load(urllib.request.urlopen(req, timeout=30))["chart"]["result"][0]
            q = r["indicators"]["quote"][0]
            out = [(t, o, h, l, c) for t, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"])
                   if None not in (o, h, l, c)]
            return out
        except Exception:
            time.sleep(2 * (k + 1))
    raise SystemExit(f"{sym} の1時間足が取れない")


# ─────────────────────────── シグナル ───────────────────────────
def ts(s):
    return dt.datetime.fromisoformat(s).timestamp()


def ny_minutes(t):
    from zoneinfo import ZoneInfo
    x = dt.datetime.fromtimestamp(t, dt.timezone.utc).astimezone(ZoneInfo("America/New_York"))
    return x.hour * 60 + x.minute


def event_flag(d):
    ev = (d.get("environment") or {}).get("upcoming_events") or []
    return any((e.get("impact") == "high") and (e.get("hours_until") is not None) and e["hours_until"] <= EVENT_HOURS for e in ev)


def candidates(signals):
    import signal_lab_tracker as T
    out = []
    for d in signals:
        if d.get("ticker") not in T.LEGACY_UNIVERSE or d.get("timeframe") not in EXPIRY_DAYS:
            continue
        dr = d.get("direction") or ""
        side = 1 if "ロング" in dr else (-1 if "ショート" in dr else 0)
        if not side or not d.get("entry") or not d.get("atr") or not d.get("fired_at"):
            continue
        if d["ticker"] != "BTC-USD" and dt.datetime.fromisoformat(d["fired_at"]).astimezone(dt.timezone.utc).weekday() == 5:
            continue              # 追記①：市場が閉まっている土曜（UTC）に出たシグナルは数えない（点検 A9）
        out.append(d)
    return out


def spread_price(t, entry):
    import signal_lab_sweep as SW
    if t in SW.SPREAD_PCT:
        return entry * SW.SPREAD_PCT[t]
    if t.endswith("=X"):
        return 0.008 if "JPY" in t.upper() else 0.00012
    return 0.0


def simulate(d, bars, flip=False):
    """1シグナル → {(sl,tp): R（費用後）} と入った時刻。期限まで値段がそろっていなければ None。flip＝向きを逆にした偽薬（参考・判定に使わない）"""
    side, atr = (1 if "ロング" in d["direction"] else -1) * (-1 if flip else 1), float(d["atr"])
    t0 = ts(d["fired_at"])
    end = t0 + EXPIRY_DAYS[d["timeframe"]] * 86400
    if not bars or bars[-1][0] < end:
        return None
    i = next((k for k, b in enumerate(bars) if b[0] >= t0), None)
    if i is None:
        return None
    entry, moved = float(d["entry"]), False
    if NY_AVOID[0] <= ny_minutes(t0) < NY_AVOID[1]:                   # 朝のスプレッドの広い時間は入らず、19:00 の足の始値で入る
        while i < len(bars) and NY_AVOID[0] <= ny_minutes(bars[i][0]) < NY_AVOID[1] + 0:
            i += 1
        if i >= len(bars):
            return None
        entry, moved, t0 = bars[i][1], True, bars[i][0]
        end = t0 + EXPIRY_DAYS[d["timeframe"]] * 86400
        if bars[-1][0] < end:
            return None
    path = [b for b in bars[i:] if b[0] < end]
    if not path:
        return None
    sp = spread_price(d["ticker"], entry) * 1.5
    res = {}
    for s in SL_STEPS:
        for tpm in TP_STEPS:
            sl_d, tp_d, r = s * atr, tpm * atr, None
            for _, o, h, l, c in path:
                fav, adv = (h - entry, entry - l) if side > 0 else (entry - l, h - entry)
                if adv >= sl_d:
                    r = -1.0
                    break
                if fav >= tp_d:
                    r = tpm / s
                    break
            if r is None:
                r = side * (path[-1][4] - entry) / sl_d
            res[(s, tpm)] = r - sp / sl_d
    return {"t0": t0, "moved": moved, "r": res}


# ─────────────────────────── 区画 ───────────────────────────
def cells(rows, tracker):
    """区画＝銘柄（必ず個別）×今までの細分化の軸（なし・1つ）＋銘柄×今の仮説（売買する条件）"""
    import signal_lab_verify as SV
    tickers = sorted({d["ticker"] for d in rows})
    vals = {"direction": ["long", "short"], "tf": ["1h", "4h", "1d"],
            "signal": sorted({d.get("primary_signal") for d in rows if d.get("primary_signal")}),
            "trend": sorted({SV.get_trend(d) for d in rows} - {None})}
    out = []
    for t in tickers:
        out.append(("銘柄", {"ticker": t}))
        for a in AXES:
            for v in vals[a]:
                out.append((a, {"ticker": t, a: v}))
        for h in tracker.get("hypotheses", []):
            if h.get("status") in ("tracking", "promoted") and h.get("kind") != "gate":
                f = {k: v for k, v in (h.get("filter") or {}).items() if k not in ("fired_from", "group")}
                if (h.get("filter") or {}).get("group") and t not in SV.GROUPS.get(h["filter"]["group"], set()):
                    continue
                out.append(("仮説:" + h["id"], dict(f, ticker=t)))
    return out


def one_entry(pairs):
    """追記①：同じ銘柄・同じ向き・同じ入り時刻（分）の取引は、先に出たシグナルの1つだけ（点検 A8）"""
    seen, out = set(), []
    for d, s in sorted(pairs, key=lambda x: x[0]["fired_at"]):
        k = (d["ticker"], "ロング" in d["direction"], int(s["t0"] // 60))
        if k not in seen:
            seen.add(k)
            out.append((d, s))
    return out


def mean(xs):
    return sum(xs) / len(xs) if xs else 0.0


def month_yen(items, lo, hi):
    import growth_yardstick as G
    p = G.part_dated(items, lo, hi)
    return (p["yen"] / p["months"]) if p and p.get("months") else 0.0


def load(root=ROOT):
    s = json.load(open(os.path.join(root, "signals-log.json"), encoding="utf-8"))
    s = s if isinstance(s, list) else s.get("signals", [])
    tr = json.load(open(os.path.join(root, "signal-lab-tracker.json"), encoding="utf-8"))
    return s, tr


def build(signals, fetch=fetch_1h):
    rows = candidates(signals)
    p1 = int(min(ts(d["fired_at"]) for d in rows)) - 86400
    p2 = int(time.time())
    sims, flips = [], []
    for t in sorted({d["ticker"] for d in rows}):
        bars = fetch(t, p1, p2)
        for d in rows:
            if d["ticker"] == t:
                s = simulate(d, bars)
                if s:
                    sims.append((d, s))
                    flips.append((d, simulate(d, bars, flip=True)))
    return sims, flips


def evaluate(sims, tracker, money=True):
    import signal_lab_verify as SV
    import signal_lab_tracker as T
    last = max(T.fired_date(d) for d, _ in sims)
    first = min(T.fired_date(d) for d, _ in sims)
    out = []
    for kind, f in cells([d for d, _ in sims], tracker):
        m = [(d, s) for d, s in sims if SV.match(d, f)]
        srch = [(d, s) for d, s in m if T.fired_date(d) < BOUNDARY]
        conf = [(d, s) for d, s in m if T.fired_date(d) >= BOUNDARY]
        row = {"kind": kind, "f": f, "n_s": len(srch), "n_c": len(conf)}
        if money:
            best = None
            for ev in EVENT_OPTS:
                use = one_entry([(d, s) for d, s in srch if ev == "all" or not event_flag(d)])
                if len(use) < MIN_SEARCH:
                    continue
                for k in [(a, b) for a in SL_STEPS for b in TP_STEPS]:
                    mu = mean([s["r"][k] for _, s in use])
                    if best is None or mu > best[0]:
                        best = (mu, k, ev, len(use))
            if best is None:
                row["to"] = "待つ（探す期間の回数が足りない）"
            else:
                mu, k, ev, n = best
                use_c = one_entry([(d, s) for d, s in conf if ev == "all" or not event_flag(d)])
                row.update(sl=k[0], tp=k[1], event=ev, mean_s=round(mu, 3),
                           month_s=round(month_yen([(T.fired_date(d), s["r"][k]) for d, s in
                                                    one_entry([(d, s) for d, s in srch if ev == "all" or not event_flag(d)])], first, BOUNDARY)),
                           n_cu=len(use_c), mean_c=round(mean([s["r"][k] for _, s in use_c]), 3),
                           month_c=round(month_yen([(T.fired_date(d), s["r"][k]) for d, s in use_c], BOUNDARY, last)))
                if len(use_c) < MIN_CONFIRM:
                    row["to"] = "待つ（確かめる期間の回数が足りない）"
                else:
                    row["to"] = "自動売買の研究へ" if row["month_c"] > 0 else "終える"
        out.append(row)
    return out, first, last


def main(argv):
    mode = argv[1] if len(argv) > 1 else "check"
    print(f"道具の指紋 {code_sha()[:12]}")
    if mode == "run":
        check_registered()
    signals, tr = load()
    sims, flips = build(signals)
    moved = sum(1 for _, s in sims if s["moved"])
    ctx = hashlib.sha256("|".join(str(d.get("id")) for d, _ in sims).encode()).hexdigest()[:12]
    rows, first, last = evaluate(sims, tr, money=(mode == "run"))
    print(f"シグナル {len(sims)}件（{first}〜{last}・朝の時間をずらした {moved}件・指標あり {sum(1 for d, _ in sims if event_flag(d))}件）・区画 {len(rows)}・ctx {ctx}")
    print(f"探す期間 {sum(1 for d, _ in sims if d['fired_at'][:10] < BOUNDARY)}件・確かめる期間 {sum(1 for d, _ in sims if d['fired_at'][:10] >= BOUNDARY)}件")
    print(f"探す期間で{MIN_SEARCH}回以上の区画 {sum(1 for r in rows if r['n_s'] >= MIN_SEARCH)}・確かめる期間で{MIN_CONFIRM}回以上 "
          f"{sum(1 for r in rows if r['n_c'] >= MIN_CONFIRM)}")
    if mode != "run":
        return
    from collections import Counter
    print("行き先:", dict(Counter(r["to"] for r in rows)))
    frows, _, _ = evaluate(flips, tr, money=True)
    print("偽薬（向きを逆にして同じ手順・参考）の行き先:", dict(Counter(r["to"] for r in frows)))
    with open(os.path.join(ROOT, OUT), "w", encoding="utf-8") as fh:
        json.dump({"sha": code_sha()[:12], "ctx": ctx, "first": first, "last": last, "rows": rows, "placebo": dict(Counter(r["to"] for r in frows))}, fh, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv)
