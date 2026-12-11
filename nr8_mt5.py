# -*- coding: utf-8 -*-
"""NR8-MT5 日経225：NR8 で選んだ入口5つ（NR8F の腕 A1〜A5）を MT5（BigBoss）のテスターの実際のティックで回した結果を読む（手元・読むだけ・判定しない）。

2026-12-12 登録・オーナー「それらはシステムトレードに組み込むことができますか？テスターで確認してから取り込みたいです」。PILLAR_PREREG.md「NR8-MT5」。
売買は手元の EA（research/mt5/NR8EntryEA.mq5）が MT5 の実際のティックで行い、ここは EA の CSV を読むだけ。
比べる相手＝NR8 の道具（Dukascopy の1分足の売値・費用 6円）が同じ期間に入った取引の表 nr8-mt5-reference.csv（指紋に入れる）。
費用はテスターの約定（売り買いの差）＋業者のスワップと手数料＝ここでは足さない。
判定は前向きの NR8F だけ。ここで決めるのは「デモの EA に観察の腕として足すかどうか」だけ（決まりは事前登録のとおり）。

  python nr8_mt5.py calendar --out <MT5 の Common\\Files>\\nr8_calendar.csv   東証の日・前の東証の日・週の最後の東証の日（NR8 と同じ Yahoo の暦）
  python nr8_mt5.py check --signals nr8_signals.csv --days nr8_days.csv --ea …     数えるだけの回の合図を NR8 の取引と1日ずつ突き合わせる（損益なし）
  python nr8_mt5.py run --signals nr8_signals.csv --trades nr8_trades.csv --days nr8_days.csv --out research/mt5/nr8-mt5-result.md --ea …   1回だけ
⚠️ 研究の記録で、投資助言ではありません。結果は手元の research/ に置く（送らない）。
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import statistics
import sys

import nikkei_entry_search as E
import nikkei_entry_search4 as S
import nikkei_nr8_forward as F
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
REF = "nr8-mt5-reference.csv"
CODE_FILES = ("nr8_mt5.py", REF) + F.CODE_FILES
STUDY = "NR8-MT5"
PERIOD = (dt.date(2025, 1, 6), dt.date(2026, 11, 30))    # 業者の実際のティックがある東証の日（NP1-MT5 で確かめた始まり）〜NR8 の終わり
ARMS = F.ARMS
ARM = {a: (rule, ex) for a, rule, ex in ARMS}
SL_OF = {e[0]: e[2] for e in E.EXITS}
COST = E.COST                                           # NR8 の費用（6円）＝表の「NR8 の費用後」にだけ使う
CAL_COLS = ("date", "prev1", "week_last")
SIG_COLS = ("strategy", "date", "entry_time", "side")
TRADE_COLS = ("strategy", "date", "entry_time", "exit_time", "side", "volume", "entry_price", "exit_price",
              "money_per_point", "swap", "commission", "reason")
DAY_COLS = ("date", "open0900", "am1129", "close1459", "spread0900", "minutes")
MIN_OK = N.N_MIN - int(N.N_MIN * N.MAX_MISSING)         # 353＝欠けた分が2％までの日（点検 A10 と同じ）
COUNT_DAY = N.MIN_LIVE                                  # 300＝前の日を材料に使える日（NR8 の「数える日」と同じ）
LAST_MIN = E.LAST_ENTRY                                 # 330＝14:30 の足まで（入るティックは 14:31:00 より前）
# ── check で止める条件（件数を見る前に決めた・PILLAR_PREREG.md「NR8-MT5」）──
STOP_A2 = 1               # A2（暦で決まる）の回数が、どちらかの年で NR8 と 2回以上違う
STOP_COUNT = 0.25         # A1・A3・A4・A5 の回数が、どちらかの年で NR8 と 25％より大きく違う
STOP_AGREE = 0.70         # 同じ日・同じ向き・入った分が ±1分の中の取引が、多いほうの回数の 70％ より少ない
TIME_TOL = 1
STOP_THIN = N.MAX_MISSING  # 欠けた分が7を超えた日が 2％を超える
YEN_MINI = E.YEN["ミニ"]


def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def file_sha(path):
    """EA の指紋（改行の違いは数えない）"""
    if not path:
        return "—"
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()[:12]


def write_csv(rows, cols, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in cols})


def read_csv(path, need=()):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    miss = [c for c in need if rows and c not in rows[0]]
    if miss:
        raise SystemExit(f"🚨 {path} に列が無い：{'・'.join(miss)}")
    return rows


def _minute(hhmm):
    """"HH:MM" か "YYYY-MM-DD HH:MM:SS"（日本時間）→ 9:00 から何分目か"""
    s = hhmm.strip().replace(".", "-")
    s = s[11:16] if len(s) >= 16 else s[:5]
    return (int(s[:2]) - 9) * 60 + int(s[3:5])


def _iso(s):
    """EA の日本時間 "YYYY-MM-DD HH:MM:SS" → ISO（+09:00）"""
    return dt.datetime.fromisoformat(s.strip().replace(".", "-")).strftime("%Y-%m-%dT%H:%M:%S+09:00")


def _arm(name):
    a = name.strip()
    if a not in ARM:
        raise SystemExit(f"🚨 腕の名前が違う：{a}（A1〜A5）")
    return a


def _in_period(d):
    return PERIOD[0] <= d <= PERIOD[1]


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def _t(xs):
    if len(xs) < 2:
        return None
    sd = statistics.stdev(xs)
    return _mean(xs) / (sd / math.sqrt(len(xs))) if sd > 0 else None


def _f(x, k=1, sign=True):
    return "—" if x is None else (f"{x:+,.{k}f}" if sign else f"{x:,.{k}f}")


# ════════════════════ 暦（EA に渡す） ════════════════════

def calendar_rows(tse):
    """東証の日ごとに、前の東証の日・週の最後の東証の日か（NR8 の week_flags と同じ＝並びの最後の日は 0）"""
    tl = sorted(tse)
    wf = S.week_flags(tl)
    return [{"date": d.isoformat(), "prev1": tl[i - 1].isoformat() if i else "", "week_last": int(wf[d][1])}
            for i, d in enumerate(tl)]


# ════════════════════ 読み込み ════════════════════

def load_ref(rows):
    """NR8 の取引の表 → [{arm, date, m, side, e, gross, reason}]（期間の中だけ・腕と日で1回まで）"""
    out, seen = [], set()
    for r in rows:
        a, d = _arm(r["arm"]), dt.date.fromisoformat(r["date"])
        if (a, d) in seen:
            raise SystemExit(f"🚨 NR8 の表に同じ腕・同じ日が2回：{a} {d}")
        seen.add((a, d))
        out.append({"arm": a, "date": d, "m": _minute(r["entry_time"]), "side": int(r["side"]), "e": float(r["entry_price"]),
                    "gross": float(r["gross_points"]), "reason": r["reason"].strip()})
    return [x for x in out if _in_period(x["date"])]


def load_signals(rows):
    """EA の「数えるだけ」の合図 → [{arm, date, m, side}]。入る日と entry_time の日付が違う・向きがおかしい・腕と日が2回は止める"""
    out, seen = [], set()
    for r in rows:
        a, d = _arm(r["strategy"]), dt.date.fromisoformat(r["date"].strip().replace(".", "-"))
        if r["entry_time"].strip().replace(".", "-")[:10] != d.isoformat():
            raise SystemExit(f"🚨 {a} {d} の entry_time の日付が違う：{r['entry_time']}")
        side = int(r["side"])
        if side not in (1, -1):
            raise SystemExit(f"🚨 {a} {d} の向きがおかしい：{r['side']}")
        if (a, d) in seen:
            raise SystemExit(f"🚨 {a} {d} の合図が2回ある（1日1回まで）")
        seen.add((a, d))
        out.append({"arm": a, "date": d, "m": _minute(r["entry_time"]), "side": side})
    return out


def load_days(rows):
    """nr8_days.csv → {日付: {open, close, spread, minutes}}"""
    out = {}
    for r in rows:
        d = dt.date.fromisoformat(r["date"].strip().replace(".", "-"))
        if d in out:
            raise SystemExit(f"🚨 nr8_days.csv に同じ日が2回ある：{d}")
        out[d] = {"open": float(r["open0900"]), "close": float(r["close1459"]), "spread": float(r["spread0900"]),
                  "minutes": int(r["minutes"])}
    return dict(sorted(out.items()))


def to_trades(trade_rows):
    """EA の取引 → [{arm, date, m, side, e, x, gross, p, fee, reason, t0, t1}]（p＝費用後の点＝約定の差＋(スワップ＋手数料)÷1点あたりの金額）"""
    out, seen = [], set()
    for r in trade_rows:
        a, d = _arm(r["strategy"]), dt.date.fromisoformat(r["date"].strip().replace(".", "-"))
        t0, t1 = r["entry_time"].strip(), r["exit_time"].strip()
        if t1.replace(".", "-")[:10] != d.isoformat() or t0.replace(".", "-")[:10] != d.isoformat():
            raise SystemExit(f"🚨 {a} {d} が日をまたいだ（NR8 は東京時間の中で入って出る）")
        side, e, x, mpp = int(r["side"]), float(r["entry_price"]), float(r["exit_price"]), float(r["money_per_point"])
        if mpp <= 0 or side not in (1, -1):
            raise SystemExit(f"🚨 {a} {d} の向きか1点あたりの金額がおかしい")
        if (a, d) in seen:
            raise SystemExit(f"🚨 {a} {d} の取引が2回ある（1日1回まで）")
        seen.add((a, d))
        g = side * (x - e)
        p = g + (float(r["swap"] or 0) + float(r["commission"] or 0)) / mpp
        reason = r["reason"].strip()
        out.append({"arm": a, "date": d, "m": _minute(t0), "side": side, "e": e, "x": x, "gross": g, "p": p, "fee": p - g,
                    "reason": reason if reason in ("TP", "SL", "TIME") else "TIME", "t0": t0, "t1": t1})
    return sorted(out, key=lambda t: (t["date"], t["arm"]))


# ════════════════════ check（突き合わせ・損益なし） ════════════════════

def match(ref, mt5):
    """腕ごと：同じ日・同じ向き・入った分が ±1分（exact）／同じ日・同じ向き（day）の数"""
    rk = {(x["arm"], x["date"]): x for x in ref}
    out = {}
    for a in ARM:
        mine = [x for x in mt5 if x["arm"] == a and _in_period(x["date"])]
        n_ref = sum(1 for x in ref if x["arm"] == a)
        day = exact = 0
        for x in mine:
            y = rk.get((a, x["date"]))
            if y and y["side"] == x["side"]:
                day += 1
                exact += abs(y["m"] - x["m"]) <= TIME_TOL
        big = max(n_ref, len(mine))
        out[a] = {"n_ref": n_ref, "n_mt5": len(mine), "exact": exact, "day": day,
                  "agree": exact / big if big else None, "agree_day": day / big if big else None}
    return out


def year_counts(ref, mt5):
    years = [str(y) for y in range(PERIOD[0].year, PERIOD[1].year + 1)]
    return {a: {y: {"mt5": sum(1 for x in mt5 if x["arm"] == a and str(x["date"].year) == y and _in_period(x["date"])),
                    "ref": sum(1 for x in ref if x["arm"] == a and str(x["date"].year) == y)} for y in years} for a in ARM}


def level(days, ref):
    """業者の 9:00 の売値 − NR8 の 9:00 の値（A3＝9:00 に入る腕の日だけ）→ 中央値（点と％）"""
    ds = [days[x["date"]]["open"] - x["e"] for x in ref if x["arm"] == "A3" and x["m"] == 0 and x["date"] in days]
    ps = [days[x["date"]]["open"] / x["e"] - 1 for x in ref if x["arm"] == "A3" and x["m"] == 0 and x["date"] in days]
    if not ds:
        return None
    return {"n": len(ds), "median": statistics.median(ds), "median_pct": statistics.median(ps),
            "p10": sorted(ds)[len(ds) // 10], "p90": sorted(ds)[(len(ds) * 9) // 10]}


def day_info(days):
    ds = [d for d in days if _in_period(d)]
    thin = [d for d in ds if days[d]["minutes"] < MIN_OK]
    sp = {}
    for d in ds:
        sp.setdefault(str(d.year), []).append(days[d]["spread"])
    return {"n": len(ds), "first": ds[0].isoformat() if ds else None, "last": ds[-1].isoformat() if ds else None,
            "thin": [d.isoformat() for d in thin], "thin_ratio": len(thin) / len(ds) if ds else None,
            "short": [d.isoformat() for d in ds if days[d]["minutes"] < COUNT_DAY],
            "spread": {y: statistics.median(v) for y, v in sorted(sp.items())}}


def stops(cc, mm, info, late):
    """→ (腕ごとの止める理由, 全体の止める理由)"""
    arm = {a: [] for a in ARM}
    for a, row in cc.items():
        for y, v in row.items():
            if a == "A2":
                if abs(v["mt5"] - v["ref"]) > STOP_A2:
                    arm[a].append(f"{y}年の回数 {v['mt5']}（NR8 {v['ref']}）が2回以上違う")
            elif v["ref"] and abs(v["mt5"] - v["ref"]) / v["ref"] > STOP_COUNT:
                arm[a].append(f"{y}年の回数 {v['mt5']}（NR8 {v['ref']}）が25％より大きく違う")
            elif not v["ref"] and v["mt5"]:
                arm[a].append(f"{y}年に NR8 は0回なのに {v['mt5']}回")
        g = mm[a]["agree"]
        if g is not None and g < STOP_AGREE:
            arm[a].append(f"同じ日・向き・時刻の一致 {_pc(g)} が70％より少ない")
    glob = []
    if info["thin_ratio"] is not None and info["thin_ratio"] > STOP_THIN:
        glob.append(f"欠けた分が7を超えた日 {len(info['thin'])}／{info['n']}＝{info['thin_ratio']:.1%} が2％を超える")
    if late:
        glob.append(f"14:31 より後に入る合図が {late}回（決まりの外）")
    if not info["n"]:
        glob.append("期間の中の東証の日が nr8_days.csv に無い")
    return arm, glob


def check_all(sig_rows, day_rows, ref_rows):
    ref, mt5, days = load_ref(ref_rows), load_signals(sig_rows), load_days(day_rows)
    cc, mm, info = year_counts(ref, mt5), match(ref, mt5), day_info(days)
    late = sum(1 for x in mt5 if x["m"] > LAST_MIN)
    outside = sum(1 for x in mt5 if not _in_period(x["date"]))
    no_day = sum(1 for x in mt5 if _in_period(x["date"]) and x["date"] not in days)
    arm, glob = stops(cc, mm, info, late)
    if no_day:
        glob.append(f"nr8_days.csv に無い日の合図が {no_day}回")
    return {"counts": cc, "match": mm, "days": info, "level": level(days, ref), "late": late, "outside": outside,
            "stops": {"arm": arm, "global": glob}}


def render_check(ck, note=""):
    years = list(next(iter(ck["counts"].values())).keys())
    L = ["# NR8-MT5 check（数えるだけ・損益なし）", ""] + ([f"- {note}", ""] if note else [])
    L += ["| 腕 | 入口と出口 | " + " | ".join(f"{y}年（NR8）" for y in years) + " | 一致（日・向き・±1分） | 一致（日・向き） | 止める理由 |",
          "|---|---|" + "---:|" * len(years) + "---:|---:|---|"]
    for a, (rule, ex) in ARM.items():
        m = ck["match"][a]
        L.append(f"| {a} | {rule}-{ex} | " + " | ".join(f"{v['mt5']}（{v['ref']}）" for v in ck["counts"][a].values())
                 + f" | {m['exact']}／{max(m['n_ref'], m['n_mt5'])}＝{_pc(m['agree'])} | {_pc(m['agree_day'])} | "
                 + ("・".join(ck["stops"]["arm"][a]) or "なし") + " |")
    d, lv = ck["days"], ck["level"]
    L += ["", f"- 東証の日 {d['n']}（{d['first']}〜{d['last']}）・欠けた分が7を超えた日 {len(d['thin'])}（{_pc(d['thin_ratio'], 1)}）"
          + (f"＝{'・'.join(d['thin'][:10])}" if d["thin"] else "")
          + f"・値が動いた分が300より少ない日 {len(d['short'])}（次の日の A1・A4 は入らない）",
          "- 9:00 の売り買いの差の中央値（点）：" + "・".join(f"{y}年 {v:.1f}" for y, v in d["spread"].items()),
          "- 値段の水準（業者の 9:00 の売値 − NR8 の 9:00 の値・A3 の日）：" + (
              f"中央値 {lv['median']:+.1f}点（{lv['median_pct'] * 100:+.3f}％）・10〜90％ {lv['p10']:+.1f}〜{lv['p90']:+.1f}点・{lv['n']}日" if lv else "—"),
          f"- 期間の外の合図 {ck['outside']}（数えない）・14:31 より後の合図 {ck['late']}"]
    g = ck["stops"]["global"]
    bad = [a for a, v in ck["stops"]["arm"].items() if v]
    L += ["", "**止める条件**：" + ("全体＝" + "・".join(g) + "／" if g else "")
          + (f"腕＝{'・'.join(bad)}（理由を調べる。EA の誤りなら損益を見る前に直して数え直す。値段の出どころの違いなら、その腕はデモに足さない）" if bad else "")
          + ("どれも当たらない" if not g and not bad else "")]
    return "\n".join(L) + "\n"


def _pc(x, k=0):
    return "—" if x is None else f"{x * 100:.{k}f}％"


# ════════════════════ run（1回だけ） ════════════════════

def same_as_signals(trades, sig):
    """売買の回の取引が、数えるだけの回の合図と腕・日・向きまで同じか（違えば止める）"""
    a = sorted((t["arm"], t["date"], t["side"]) for t in trades)
    b = sorted((x["arm"], x["date"], x["side"]) for x in sig)
    if a != b:
        extra, miss = sorted(set(a) - set(b)), sorted(set(b) - set(a))
        raise SystemExit(f"🚨 売買の回の取引 {len(a)} が数えるだけの回の合図 {len(b)} と違う"
                         f"（合図に無い {len(extra)}：{extra[:3]}・取引に無い {len(miss)}：{miss[:3]}）＝結果は書かない")


def summarize(trades, ref, ck):
    rk = {(x["arm"], x["date"]): x for x in ref}
    res = {"arms": {}, "years": {}}
    for a, (rule, ex) in ARM.items():
        ts = [t for t in trades if t["arm"] == a and _in_period(t["date"])]
        rs = [x for x in ref if x["arm"] == a]
        ps = [t["p"] for t in ts]
        pairs = [(t, rk[(a, t["date"])]) for t in ts if (a, t["date"]) in rk and rk[(a, t["date"])]["side"] == t["side"]]
        mean = _mean(ps)
        why = list(ck["stops"]["arm"][a])
        if mean is None:
            why.append("取引が無い")
        elif mean <= 0:
            why.append(f"費用後の平均 {mean:+.1f}点がプラスでない")
        res["arms"][a] = {
            "rule": rule, "exit": ex, "n": len(ts), "win": sum(p > 0 for p in ps) / len(ps) if ps else None,
            "mean": mean, "gross": _mean([t["gross"] for t in ts]), "fee": _mean([t["fee"] for t in ts]), "t": _t(ps),
            "sum_yen": sum(ps) * YEN_MINI,
            "years": {str(y): {"n": len(v), "mean": _mean(v), "sum_yen": sum(v) * YEN_MINI}
                      for y in range(PERIOD[0].year, PERIOD[1].year + 1)
                      for v in [[t["p"] for t in ts if t["date"].year == y]]},
            "reasons": {k: sum(t["reason"] == k for t in ts) for k in ("TP", "SL", "TIME")},
            "ref": {"n": len(rs), "mean": _mean([x["gross"] - COST for x in rs]), "gross": _mean([x["gross"] for x in rs])},
            "paired": {"n": len(pairs), "cost": _mean([y["gross"] - t["p"] for t, y in pairs]),
                       "same_reason": (sum(t["reason"] == y["reason"] for t, y in pairs) / len(pairs)) if pairs else None},
            "demo": not why, "why": why}
    for y in range(PERIOD[0].year, PERIOD[1].year + 1):
        v = [t["p"] for t in trades if t["date"].year == y and _in_period(t["date"])]
        res["years"][str(y)] = {"n": len(v), "sum_yen": sum(v) * YEN_MINI}
    return res


def audit_rows(trades):
    """点検（result_audit）の共通の形。費用＝払ったスワップと手数料（受け取った分は約定の差に入れる）・スプレッドは約定の値の中"""
    rows = []
    for t in trades:
        e, s = t["e"], t["side"]
        g = round((t["gross"] + max(t["fee"], 0.0)) / e * 100, 6)
        c = round(max(-t["fee"], 0.0) / e * 100, 6)
        row = {"study": STUDY, "market": "index", "symbol": f"JPN225-{t['arm']}", "side": s, "signal_time": _iso(t["t0"]),
               "entry_time": _iso(t["t0"]), "exit_time": _iso(t["t1"]), "entry_price": e, "exit_price": t["x"], "unit": "pct",
               "gross": g, "cost": c, "net": round(g - c, 6), "exit_reason": {"TIME": "END"}.get(t["reason"], t["reason"]),
               "period": "2025〜2026"}
        sl = SL_OF.get(ARM[t["arm"]][1])
        if sl:
            row.update(stop_price=round(e - s * e * sl, 3), r=round(t["p"] / (e * sl), 4))
        rows.append(row)
    return rows


def render_run(res, ck, sha, ea="—", aud=None):
    d = ck["days"]
    L = [f"# NR8-MT5 NR8 の入口5つを MT5（BigBoss）のテスターで回した結果（{d['first']}〜{d['last']}・読むだけ）", "",
         f"- 道具の指紋 `{sha[:12]}`（NR8 の取引の表を含む）／EA の指紋 `{ea}`／東証の日 {d['n']}／費用＝テスターの約定（売り買いの差）＋業者のスワップと手数料",
         "- 9:00 の売り買いの差の中央値（点）：" + "・".join(f"{y}年 {v:.1f}" for y, v in d["spread"].items())
         + f"／欠けた分が7を超えた日 {len(d['thin'])}（{_pc(d['thin_ratio'], 1)}）",
         f"- 点検の指紋 `{(aud or {}).get('fingerprint', '—')[:12]}`（result_audit の関門を通った・warning："
         f"{'・'.join(f['check'] for f in (aud or {}).get('findings', []) if f.get('level') == 'warning') or 'なし'}）", "",
         "## 腕ごと（ミニ1枚＝1点100円・費用はテスターの中）と NR8（Dukascopy の1分足・同じ期間）", "",
         "| 腕 | 入口と出口 | 回数 | 勝率 | 1回の平均（点・費用後） | 約定の差だけ | 手数料など | t | 合計（ミニ1枚） | NR8 の回数 | NR8 の平均（6円後） | 同じ取引で差し引いた実際の費用 |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for a, v in res["arms"].items():
        r, pr = v["ref"], v["paired"]
        L.append(f"| {a} | {v['rule']}-{v['exit']} | {v['n']} | {_pc(v['win'])} | **{_f(v['mean'])}** | {_f(v['gross'])} | {_f(v['fee'])} "
                 f"| {_f(v['t'], 2)} | {v['sum_yen']:+,.0f}円 | {r['n']} | {_f(r['mean'])} | {_f(pr['cost'], 1, False)}点（{pr['n']}回） |")
    L += ["", "## 年ごと（ミニ1枚・費用後）", "", "| 腕 | " + " | ".join(f"{y}年" for y in res["years"]) + " |",
          "|---|" + "---:|" * len(res["years"])]
    for a, v in res["arms"].items():
        L.append(f"| {a} | " + " | ".join(f"{w['n']}回・{_f(w['mean'])}点・{w['sum_yen']:+,.0f}円" for w in v["years"].values()) + " |")
    L.append("| 5つの合計 | " + " | ".join(f"{w['n']}回・{w['sum_yen']:+,.0f}円" for w in res["years"].values()) + " |")
    L += ["", "## 出たわけと、デモの EA に観察の腕として足すか（事前登録の決まり＝check の止める条件に当たらず、費用後の平均がプラス）", "",
          "| 腕 | 利確 | 損切り | 15時 | NR8 と同じ出たわけ | デモに足すか |", "|---|---:|---:|---:|---:|---|"]
    for a, v in res["arms"].items():
        L.append(f"| {a} | {v['reasons']['TP']} | {v['reasons']['SL']} | {v['reasons']['TIME']} | {_pc(v['paired']['same_reason'])} | "
                 + ("**足す候補**（観察の腕・成績は判定しない）" if v["demo"] else "足さない（" + "・".join(v["why"]) + "）") + " |")
    L += ["", "- 期間は NR8 が入口を選んだ期間の中＝**新しい証拠ではなく、業者の値段と費用で数え直した確認**。判定は前向きの NR8F だけ。"
          "本物のお金に使うのは NR8F で合格した腕だけ（決めるのはオーナー）。研究の記録で、投資助言ではありません"]
    return "\n".join(L) + "\n"


def main(argv=None, root=None, ref_path=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("calendar")
    c.add_argument("--out", required=True)
    k = sub.add_parser("check")
    k.add_argument("--signals", required=True)
    k.add_argument("--days", required=True)
    k.add_argument("--ea")
    r = sub.add_parser("run")
    r.add_argument("--signals", required=True)
    r.add_argument("--trades", required=True)
    r.add_argument("--days", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--ea")
    r.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    if a.mode == "calendar":
        rows = calendar_rows(N.tse_days())
        write_csv(rows, CAL_COLS, a.out)
        print(f"東証の日 {len(rows)}（{rows[0]['date']}〜{rows[-1]['date']}）・週の最後の東証の日 {sum(r['week_last'] for r in rows)}"
              f"・指紋 {code_sha()[:12]}")
        return 0
    ref_rows = read_csv(ref_path or os.path.join(HERE, REF), ("date", "arm", "entry_time", "side", "entry_price", "gross_points", "reason"))
    sig_rows = read_csv(a.signals, SIG_COLS)
    day_rows = read_csv(a.days, DAY_COLS)
    ck = check_all(sig_rows, day_rows, ref_rows)
    if a.mode == "check":
        print(render_check(ck, f"EA の指紋 `{file_sha(a.ea)}`・道具 `{code_sha()[:12]}`"))
        return 0
    if os.path.exists(a.out):
        raise SystemExit(f"🚨 {a.out} がもうある＝1回だけ（回し直さない）")
    if ck["stops"]["global"]:
        raise SystemExit("🚨 全体の止める条件に当たった：" + "・".join(ck["stops"]["global"]) + "（結果は書いていない）")
    trades = to_trades(read_csv(a.trades, TRADE_COLS))
    same_as_signals(trades, load_signals(sig_rows))
    trades = [t for t in trades if _in_period(t["date"])]                 # 期間の外（ティックの無い日・12月）は数えない
    res = summarize(trades, load_ref(ref_rows), ck)
    import result_audit as RA
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=ck["days"]["thin_ratio"])
    try:
        aud = RA.gate(audit_rows(trades), ctx, STUDY, root=root, waivers=w)
    except RA.AuditError as e:
        raise SystemExit(f"🚨 {e}（結果は書いていない＝理由を確かめてから --waive で進めるか、EA を直す）")
    text = render_run(res, ck, code_sha(), file_sha(a.ea), aud)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump({"code_sha256": code_sha(), "ea_sha": file_sha(a.ea), "audit_fingerprint": aud["fingerprint"][:12],
                   "check": {k: v for k, v in ck.items() if k != "counts"}, "counts": ck["counts"], "result": res},
                  f, ensure_ascii=False, indent=1, default=str)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
