# -*- coding: utf-8 -*-
"""SW1・SW2 の結果の点検（result_audit.gate）を、結果を書いたあとで通す（2026-12-18・登録の決まり「run は点検を通してから結果を書く」を
SW1・SW2 で落としていたため。PILLAR_PREREG.md「SW1・SW2 の点検の追記」）。SW1・SW2 の道具は変えない（指紋を保つ）＝ここで取引の一覧を組み立てる。

  SW1 … 細分化（B）で使った全シグナル（決着か期限切れ・18銘柄）の費用後の損益
  SW2 … 「自動売買の研究へ」の94区画が、確かめる期間に選んだ設定で入った取引（同じシグナル×設定は1回）。
        決済の時刻を出すため値動きをもう一度たどり、R が SW2 の simulate と一致することを確かめてから使う

  python sw_audit.py SW1|SW2 [--waive A6=理由 ...] [--dry]
"""
import datetime as dt
import json
import os
import sys

import result_audit as RA
import signal_wind_down2 as SW2

ROOT = os.path.dirname(os.path.abspath(__file__))
EXPIRY = {"1h": 7, "4h": 7, "1d": 21}


def market(t):
    if t.endswith("=X"):
        return "fx"
    if t == "BTC-USD":
        return "crypto"
    if t in ("GC=F", "SI=F", "CL=F"):
        return "commodity"
    return "index"


def iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat()


def sw1_rows(signals):
    import signal_lab_sweep as SW
    import signal_wind_down as S1
    out = []
    for d in S1.pool(signals):
        entry, sl = float(d["entry"]), float(d.get("stop_loss") or 0)
        if not sl or entry == sl:
            continue
        dist = abs(entry - sl)
        side = 1 if "ロング" in d["direction"] else -1
        g = SW.r_of(d)
        g = 0.0 if g is None else g
        c = SW.cost_r_of(d)
        oc = d.get("outcome")
        ex_t = (d.get("outcome_resolved_at") or d.get("hit_sl_at") or d.get("hit_tp1_at")
                or (dt.datetime.fromisoformat(d["fired_at"]) + dt.timedelta(days=EXPIRY.get(d["timeframe"], 7))).isoformat())
        f = dist / entry * 100
        out.append({"study": "SW1", "market": market(d["ticker"]), "symbol": d["ticker"], "side": side,
                    "signal_time": d["fired_at"], "entry_time": d["fired_at"], "exit_time": ex_t, "entry_price": entry,
                    "exit_price": entry + side * g * dist, "stop_price": sl, "unit": "pct", "gross": g * f, "cost": c * f,
                    "net": (g - c) * f, "r": g - c, "exit_reason": oc, "period": d["fired_at"][:7]})
    return out


def sim_exit(d, bars, s, tpm):
    """SW2.simulate と同じたどり方で、決済の時刻と値段も返す"""
    side, atr = (1 if "ロング" in d["direction"] else -1), float(d["atr"])
    t0 = SW2.ts(d["fired_at"])
    i = next((k for k, b in enumerate(bars) if b[0] >= t0), None)
    entry = float(d["entry"])
    if SW2.NY_AVOID[0] <= SW2.ny_minutes(t0) < SW2.NY_AVOID[1]:
        while i < len(bars) and SW2.NY_AVOID[0] <= SW2.ny_minutes(bars[i][0]) < SW2.NY_AVOID[1]:
            i += 1
        entry, t0 = bars[i][1], bars[i][0]
    end = t0 + SW2.EXPIRY_DAYS[d["timeframe"]] * 86400
    path = [b for b in bars[i:] if b[0] < end]
    sl_d, tp_d = s * atr, tpm * atr
    for b in path:
        _, o, h, l, c = b
        fav, adv = (h - entry, entry - l) if side > 0 else (entry - l, h - entry)
        if adv >= sl_d:
            return t0, entry, b[0] + 3600, entry - side * sl_d, -1.0, "sl"
        if fav >= tp_d:
            return t0, entry, b[0] + 3600, entry + side * tp_d, tpm / s, "tp"
    last = path[-1]
    return t0, entry, last[0] + 3600, last[4], side * (last[4] - entry) / sl_d, "expired"


def sw2_rows(signals, result_path=os.path.join(ROOT, SW2.OUT)):
    """判定が決まった区画（自動売買の研究へ・終える）が、選んだ設定で入った取引を探す期間・確かめる期間とも全部（SW2 追記①）"""
    import signal_lab_verify as SV
    import signal_lab_tracker as T
    cells = [r for r in json.load(open(result_path, encoding="utf-8"))["rows"] if r["to"] in ("自動売買の研究へ", "終える")]
    rows = SW2.candidates(signals)
    p1 = int(min(SW2.ts(d["fired_at"]) for d in rows)) - 86400
    p2 = int(dt.datetime(2026, 12, 18, 23, tzinfo=dt.timezone.utc).timestamp())
    out, seen = [], set()
    for tk in sorted({c["f"]["ticker"] for c in cells}):
        bars = SW2.fetch_1h(tk, p1, p2)
        sims = [(d, SW2.simulate(d, bars)) for d in rows if d["ticker"] == tk]
        sims = [(d, s) for d, s in sims if s]
        for c in [c for c in cells if c["f"]["ticker"] == tk]:
            for per in (lambda d: T.fired_date(d) < SW2.BOUNDARY, lambda d: T.fired_date(d) >= SW2.BOUNDARY):
                use = SW2.one_entry([(d, s) for d, s in sims if per(d) and SV.match(d, c["f"])
                                     and (c["event"] == "all" or not SW2.event_flag(d))])
                for d, s in use:
                    t0, entry, t1, px, g, why = sim_exit(d, bars, c["sl"], c["tp"])
                    key2 = (tk, c["sl"], c["tp"], "ロング" in d["direction"], int(t0 // 60))   # 区画をまたいで同じ設定・同じ入りは1件（一覧の重なり）
                    if (d["id"], c["sl"], c["tp"]) in seen or key2 in seen:
                        continue
                    seen.add(key2)
                    sp = SW2.spread_price(tk, entry) * 1.5
                    dist = c["sl"] * float(d["atr"])
                    net_r = g - sp / dist
                    if abs(net_r - s["r"][(c["sl"], c["tp"])]) > 1e-9:
                        raise SystemExit(f"SW2 の simulate と R が合わない: {d['id']} {c['sl']} {c['tp']}")
                    seen.add((d["id"], c["sl"], c["tp"]))
                    f = dist / entry * 100
                    side = 1 if "ロング" in d["direction"] else -1
                    out.append({"study": "SW2", "market": market(tk), "symbol": f"{tk}-SL{c['sl']:g}-TP{c['tp']:g}",   # 設定ごとに別の取引（nikkei_entry_search4 と同じ書き方）
                                "side": side, "signal_time": d["fired_at"], "entry_time": iso(t0), "exit_time": iso(t1),
                                "entry_price": entry, "exit_price": px, "stop_price": entry - side * dist, "unit": "pct",
                                "gross": g * f, "cost": sp / dist * f, "net": net_r * f, "r": net_r, "exit_reason": why,
                                "period": "探す" if T.fired_date(d) < SW2.BOUNDARY else "確かめる"})
    return out


def main(argv):
    study = argv[1]
    waivers = dict(a.split("=", 1) for a in argv[2:] if "=" in a and not a.startswith("--"))
    s = json.load(open(os.path.join(ROOT, "signals-log.json"), encoding="utf-8"))
    s = s if isinstance(s, list) else s.get("signals", [])
    rows = sw1_rows(s) if study == "SW1" else sw2_rows(s)
    dry = "--dry" in argv
    try:
        aud = RA.gate(rows, RA.Context(kind="trade"), study, ROOT, waivers, record=not dry)
        print(f"{study} 取引 {len(rows)}件・点検の指紋 {aud['fingerprint'][:12]}・印 {[f['check'] for f in aud['findings']]}")
    except RA.AuditError as e:
        fs = RA.audit(rows, RA.Context(kind="trade"))
        print(f"{study} 取引 {len(rows)}件・{e}")
        for f in fs:
            print(" ", f.check, f.level, f.count, f.note[:120], str(f.examples[:2])[:300])


if __name__ == "__main__":
    main(sys.argv)
