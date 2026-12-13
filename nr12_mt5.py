# -*- coding: utf-8 -*-
"""NR12-MT5 日経225：NR12 で選んだ形（Q2＝月曜の晩だけ買い・損切りなし・毎晩「口座の額÷（入る値×10円）」を切り捨てた単位）を
MT5（BigBoss）のテスターの実際のティックで 100万円から回した結果を読む（手元・読むだけ・判定しない）。

2026-12-13 登録・オーナー「一番リスクが低く資産が一番増える形でテスターにかけて検証してみてください。100万がどこまで増えるか教えてください」。
PILLAR_PREREG.md「NR12-MT5」。売買は手元の EA（research/mt5/NR12MondayEA.mq5）が MT5 の実際のティックで行い、ここは EA の CSV を読むだけ。
比べる相手は2つ：
  ①暦（Yahoo の ^N225＝NR12 と同じ）から決まる「月曜で、次の東証の日が火曜」の晩＝EA の作りの確かめ
  ②NR12 の道具（Dukascopy の1分足の売値）が同じ期間に入った晩の表 nr12-mt5-reference.csv（Actions が1回だけ作る・指紋に入れる）
費用はテスターの約定（売り買いの差）＋業者のスワップと手数料＝ここでは足さない。NR12 の見込み（CFD 14点）と同じ晩で比べる。
読むだけでもう1つ：同じ EA を 1％ の損切り（夜間立会の間だけ・NR11 と同じ置き方）で回した結果（`--trades-sl`）。

  python nr12_mt5.py reference --bars nkn-bars --out nr12-mt5-reference.csv   （Actions だけ・1回だけ）
  python nr12_mt5.py calendar --out <MT5 の Common\\Files>\\nr12_calendar.csv
  python nr12_mt5.py check --calendar … --signals nr12_signals.csv --ea …      数えるだけの回の合図を突き合わせる（損益なし）
  python nr12_mt5.py run --calendar … --signals … --trades nr12_trades.csv [--trades-sl nr12_trades_sl1.csv]
                         --out research/mt5/nr12-mt5-result.md --ea …            1回だけ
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

import nikkei_nr10_forward as F
import nikkei_overnight_size_lab as Z
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
REF = "nr12-mt5-reference.csv"
STUDY = "NR12-MT5"
Q = F.KEY_MON                                     # NR12 が選んだ形（Q2＝月曜の晩だけ買い・損切りなし）
PICK = "Q2"                                       # NR12 の結果の pick（違えば reference は作らない）
START_YEN = Z.START_YEN                           # 100万円
YEN_PER_PT = Z.YEN_PER_PT                         # 1単位＝1点10円＝N225_JPY 0.01ロット
LOT_PER_UNIT = 0.01
YEN_PER_LOT_PT = YEN_PER_PT / LOT_PER_UNIT        # 1ロット＝1点1,000円
COST = Z.COSTS["cfd"]                             # NR12 の見込みの費用（14点）＝表の比べ相手にだけ使う
COST_FUT = Z.COSTS["fut"]
STOP_PCT = Z.STOP_PCT                             # 読むだけの 1％ の損切り
PERIOD = (Z.MT5_FROM, dt.date(2026, 11, 27))      # 入る日（業者の実際のティックがある東証の日〜NR12 の値の最後の日）
EXIT_BY = Z.MT5_TO                                # 出る日の上限（NR12 の MT5 の期間の終わり）
ENTRY_MIN, ENTRY_LATE = 15 * 60 + 44, 15 * 60 + 45   # 15:44:00 以降の最初のティックで入る・15:45:00 より前でなければ入らない
EXIT_MIN, EXIT_LATE = 8 * 60 + 45, 8 * 60 + 50       # 次の東証の日の 8:45:00 以降の最初のティックで出る・8:50:00 より前
NIGHT_FROM, NIGHT_TO = 17 * 60, 6 * 60            # 損切りを見る夜間立会（入る日 17:00 〜 次の日 6:00・2024-11-05 から）
CAL_COLS = ("date", "next1", "hold", "wd")
SIG_COLS = ("date", "entry_time", "side", "entry_bid", "entry_ask", "exit_time", "exit_bid", "exit_ask")
TRADE_COLS = ("date", "entry_time", "exit_time", "side", "volume", "entry_price", "exit_price", "entry_bid", "entry_ask",
              "exit_bid", "exit_ask", "money_per_point", "profit", "swap", "commission", "balance_before", "reason")
REF_COLS = ("date", "next", "entry_price", "entry_min", "exit_price", "exit_min", "gross_points",
            "sl1_reason", "sl1_exit_price", "sl1_gross_points")
CODE_FILES = ("nr12_mt5.py", REF) + Z.CODE_FILES
# ── check で止める条件（件数を見る前に決めた・PILLAR_PREREG.md「NR12-MT5」）──
STOP_IMPL = 0         # (a) 暦で決まる晩でない日の合図（1つでもあれば止める＝EA の作りの誤り）
STOP_MISS = 2         # (b) 暦で決まる晩なのに合図が無い晩が 2 を超える
STOP_REF = 2          # (c) NR12 の晩と EA の晩の食い違い（どちらかにしかない晩）が、どちらかの年で 2 を超える
MPP_TOL = 0.01        # 1点あたりの金額が ロット×1,000円 から 1％ より大きくずれたら止める（1単位＝1点10円でない）
YEN_TOL = 1.0         # 残高のつながり・損益の計算の差（円）
WD_JA = "月火水木金土日"


def code_sha():
    """道具の指紋。比べる相手の表がまだ無い間（Actions の mode=reference の前）は「無い」として数える＝表ができると指紋が変わる"""
    h = hashlib.sha256()
    for name in CODE_FILES:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            h.update(b"missing:" + name.encode())
            continue
        with open(path, "rb") as f:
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


def _date(s):
    return dt.date.fromisoformat(s.strip().replace(".", "-")[:10])


def _dt(s):
    """EA の日本時間 "YYYY-MM-DD HH:MM:SS"（"." 区切りも可）→ datetime"""
    return dt.datetime.fromisoformat(s.strip().replace(".", "-"))


def _jm(t):
    return t.hour * 60 + t.minute


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%S+09:00")


def _in_period(d):
    return PERIOD[0] <= d <= PERIOD[1]


def _mean(xs):
    return sum(xs) / len(xs) if xs else None


def _med(xs):
    return statistics.median(xs) if xs else None


def _t(xs):
    if len(xs) < 2:
        return None
    sd = statistics.stdev(xs)
    return _mean(xs) / (sd / math.sqrt(len(xs))) if sd > 0 else None


def _f(x, k=1, sign=True):
    return "—" if x is None else (f"{x:+,.{k}f}" if sign else f"{x:,.{k}f}")


def _pc(x, k=1):
    return "—" if x is None else f"{x * 100:.{k}f}％"


def _yen(x):
    return "—" if x is None else f"{x:,.0f}円"


# ════════════════════ 比べる相手の表（Actions だけ・1回だけ） ════════════════════

def reference_rows(g, tse):
    """NR12 の道具が MT5 の期間に Q2 で入った晩（Dukascopy の値・損切りなしと 1％ の損切りの点）"""
    out = []
    for r in Z.nights(g, tse):
        d = r["d"]
        if not F.in_q(d.isoformat(), Q) or not _in_period(d) or r["n"] > EXIT_BY:
            continue
        g0, why0, _ = Z.gross(r, Q, False, {})
        g1, why1, px1 = Z.gross(r, Q, True, {})
        if why0 != "TIME":
            raise RuntimeError(f"損切りなしの晩が時刻で出ていない: {d}")
        out.append({"date": d.isoformat(), "next": r["n"].isoformat(), "entry_price": r["E"][0], "entry_min": r["E"][1],
                    "exit_price": r["X"][0], "exit_min": r["X"][1], "gross_points": g0,
                    "sl1_reason": why1, "sl1_exit_price": px1, "sl1_gross_points": g1})
    return out


def load_ref(rows):
    out = []
    for r in rows:
        out.append({"d": _date(r["date"]), "n": _date(r["next"]), "E": float(r["entry_price"]), "X": float(r["exit_price"]),
                    "g": float(r["gross_points"]), "why1": r["sl1_reason"].strip(), "px1": float(r["sl1_exit_price"]),
                    "g1": float(r["sl1_gross_points"])})
    return sorted(out, key=lambda x: x["d"])


def ref_sim(ref, cost, stop=False):
    """比べる相手の表を NR12 の simulate でそのまま回す（入る日が期間の中・出る日が EXIT_BY まで）"""
    k = Z.STOP_K
    rows = []
    for x in ref:
        hits = [None] * len(Z.S.LEVELS)
        if x["why1"] in ("SL", "GAP"):
            hits[k] = (x["px1"], 0, x["why1"] == "GAP")
        rows.append({"d": x["d"], "n": x["n"], "E": (x["E"],), "X": (x["X"],), "hits": hits})
    return Z.simulate(rows, Q, stop, {}, cost, d0=PERIOD[0], d1=EXIT_BY)


def check_reference(ref, lab):
    """作った表が NR12 の結果（MT5 の期間・cfd と fut の終わりの額と晩の数）と同じか → 違いの一覧（空なら同じ）"""
    bad = []
    if lab.get("stage") != "done" or (lab.get("result") or {}).get("pick") != PICK:
        bad.append(f"NR12 の結果が done でないか、選んだ形が {PICK} でない")
        return bad
    if lab.get("ctx_sha") != Z.NR11_CTX:
        bad.append("NR12 の晩の並びの指紋が NR11 と違う")
    mt5 = lab["result"]["extra"]["mt5"]
    for name, cost in (("cfd", COST), ("fut", COST_FUT)):
        s = ref_sim(ref, cost)
        for key in ("final", "nights", "mdd"):
            if s[key] != mt5[name][key]:
                bad.append(f"{name} の {key}：表 {s[key]}・NR12 {mt5[name][key]}")
    return bad


# ════════════════════ 暦（EA に渡す） ════════════════════

def calendar_rows(tse):
    """東証の日ごとに、次の東証の日・持てる晩か（次の東証の日が次の暦の日＝NR10 の weekday の晩）・曜日（0＝月曜）"""
    tl = sorted(tse)
    out = []
    for i, d in enumerate(tl):
        nx = tl[i + 1] if i + 1 < len(tl) else None
        out.append({"date": d.isoformat(), "next1": nx.isoformat() if nx else "",
                    "hold": int(nx is not None and (nx - d).days == 1), "wd": d.weekday()})
    return out


def load_cal(rows):
    out = {}
    for r in rows:
        d = _date(r["date"])
        out[d] = {"next1": _date(r["next1"]) if r["next1"].strip() else None, "hold": int(r["hold"]), "wd": int(r["wd"])}
        if out[d]["wd"] != d.weekday():
            raise SystemExit(f"🚨 暦の曜日が違う：{d}")
    return out


def expected(cal):
    """暦で決まる晩＝月曜・持てる晩（次の東証の日が火曜）・入る日が期間の中・出る日が EXIT_BY まで"""
    return sorted(d for d, c in cal.items()
                  if c["wd"] == 0 and c["hold"] and _in_period(d) and c["next1"] and c["next1"] <= EXIT_BY)


# ════════════════════ check（損益は出さない） ════════════════════

def load_signals(rows):
    out = []
    for r in rows:
        d = _date(r["date"])
        t0, t1 = _dt(r["entry_time"]), _dt(r["exit_time"]) if r["exit_time"].strip() else None
        out.append({"d": d, "t0": t0, "t1": t1, "side": int(r["side"]),
                    "eb": float(r["entry_bid"]), "ea": float(r["entry_ask"]),
                    "xb": float(r["exit_bid"]) if r["exit_bid"].strip() else None,
                    "xa": float(r["exit_ask"]) if r["exit_ask"].strip() else None})
    return sorted(out, key=lambda s: s["d"])


def check_all(sig_rows, cal_rows, ref_rows):
    cal = load_cal(cal_rows)
    sig = [s for s in load_signals(sig_rows) if _in_period(s["d"])]
    ref = load_ref(ref_rows)
    exp = expected(cal)
    sd, ed, rd = [s["d"] for s in sig], set(exp), {x["d"] for x in ref}
    dup = sorted({d for d in sd if sd.count(d) > 1})
    not_exp = sorted(set(sd) - ed)
    missing = sorted(ed - set(sd))
    only_ea, only_ref = sorted(set(sd) - rd), sorted(rd - set(sd))
    late, bad_exit, not_buy = [], [], []
    for s in sig:
        c = cal.get(s["d"])
        if s["t0"].date() != s["d"] or not ENTRY_MIN <= _jm(s["t0"]) < ENTRY_LATE:
            late.append(s["d"])
        if s["t1"] is None or not c or s["t1"].date() != c["next1"] or not EXIT_MIN <= _jm(s["t1"]) < EXIT_LATE:
            bad_exit.append(s["d"])
        if s["side"] != 1:
            not_buy.append(s["d"])
    years = sorted({str(d.year) for d in exp} | {str(x["d"].year) for x in ref})
    by_year = {y: {"calendar": sum(str(d.year) == y for d in exp), "ea": sum(str(d.year) == y for d in sd),
                   "nr12": sum(str(x["d"].year) == y for x in ref),
                   "diff": sum(str(d.year) == y for d in only_ea) + sum(str(d.year) == y for d in only_ref)} for y in years}
    rk = {x["d"]: x for x in ref}
    lv_e = [s["eb"] - rk[s["d"]]["E"] for s in sig if s["d"] in rk]
    lv_x = [s["xb"] - rk[s["d"]]["X"] for s in sig if s["d"] in rk and s["xb"] is not None]
    sp_e = [s["ea"] - s["eb"] for s in sig]
    sp_x = [s["xa"] - s["xb"] for s in sig if s["xb"] is not None and s["xa"] is not None]
    stops = []
    if len(not_exp) + len(dup) > STOP_IMPL:
        stops.append(f"(a) 暦で決まる晩でない日の合図か、同じ日の合図が2つ：{len(not_exp) + len(dup)}（{[str(d) for d in (not_exp + dup)[:5]]}）")
    if len(missing) > STOP_MISS:
        stops.append(f"(b) 暦で決まる晩なのに合図が無い：{len(missing)}（{STOP_MISS} を超える・{[str(d) for d in missing[:5]]}）")
    over = [y for y, v in by_year.items() if v["diff"] > STOP_REF]
    if over:
        stops.append(f"(c) NR12 の晩と EA の晩の食い違いが {STOP_REF} を超える年：{'・'.join(over)}")
    if late or bad_exit or not_buy:
        stops.append(f"(d) 入る時刻が 15:44 台の外 {len(late)}・出る時刻が次の東証の日の 8:45〜8:49 の外 {len(bad_exit)}・買いでない {len(not_buy)}")
    return {"n_signals": len(sig), "n_expected": len(exp), "n_ref": len(ref), "by_year": by_year,
            "missing": [str(d) for d in missing], "not_expected": [str(d) for d in not_exp], "dup": [str(d) for d in dup],
            "only_ea": [str(d) for d in only_ea], "only_ref": [str(d) for d in only_ref],
            "late": [str(d) for d in late], "bad_exit": [str(d) for d in bad_exit],
            "level_entry": _med(lv_e), "level_exit": _med(lv_x), "spread_entry": _med(sp_e), "spread_exit": _med(sp_x),
            "spread_entry_max": max(sp_e) if sp_e else None, "spread_exit_max": max(sp_x) if sp_x else None,
            "stops": stops}


def render_check(ck, note=""):
    L = [f"# NR12-MT5 check（数えるだけ・損益は出さない）", "", f"- {note}" if note else "",
         f"- 合図 {ck['n_signals']}／暦で決まる晩 {ck['n_expected']}／NR12 の晩 {ck['n_ref']}", "",
         "| 年 | 暦で決まる晩 | EA の合図 | NR12 の晩 | 食い違い（どちらかにしかない晩） |", "|---|---:|---:|---:|---:|"]
    for y, v in ck["by_year"].items():
        L.append(f"| {y} | {v['calendar']} | {v['ea']} | {v['nr12']} | {v['diff']} |")
    L += ["", f"- 暦の晩なのに合図が無い：{len(ck['missing'])}（{'・'.join(ck['missing'][:8]) or 'なし'}）",
          f"- EA にだけある晩：{'・'.join(ck['only_ea'][:8]) or 'なし'}／NR12 にだけある晩：{'・'.join(ck['only_ref'][:8]) or 'なし'}",
          f"- 値の水準の差（業者の売値 − Dukascopy・中央値・点）：入る {_f(ck['level_entry'])}・出る {_f(ck['level_exit'])}",
          f"- 売り買いの差（買値 − 売値・中央値〔いちばん大きい〕・点）：15:44 {_f(ck['spread_entry'], 1, False)}"
          f"（{_f(ck['spread_entry_max'], 1, False)}）・8:45 {_f(ck['spread_exit'], 1, False)}（{_f(ck['spread_exit_max'], 1, False)}）",
          "", "**止める条件**：" + ("／".join(ck["stops"]) if ck["stops"] else "どれも当たらない")]
    return "\n".join(x for x in L if x is not None) + "\n"


# ════════════════════ run（1回だけ） ════════════════════

def to_trades(trade_rows, cal, stop):
    """EA の取引（期間の中だけ・入った順）→ 確かめた取引。作りの誤り（時刻・出た日・単位・残高のつながり・1点あたりの金額）は止める"""
    out = []
    for r in trade_rows:
        d = _date(r["date"])
        if not _in_period(d):
            continue
        t0, t1 = _dt(r["entry_time"]), _dt(r["exit_time"])
        c = cal.get(d)
        why = r["reason"].strip().upper()
        if t0.date() != d or not ENTRY_MIN <= _jm(t0) < ENTRY_LATE:
            raise SystemExit(f"🚨 {d} の入った時刻 {t0} が 15:44 台の外")
        if not c or not c["hold"] or c["wd"] != 0:
            raise SystemExit(f"🚨 {d} は暦で決まる晩（月曜・次の東証の日が火曜）でない")
        side, e, x = int(r["side"]), float(r["entry_price"]), float(r["exit_price"])
        vol, mpp = float(r["volume"]), float(r["money_per_point"])
        eb, ea = float(r["entry_bid"]), float(r["entry_ask"])
        if side != 1:
            raise SystemExit(f"🚨 {d} が買いでない")
        if why == "TIME":
            if t1.date() != c["next1"] or not EXIT_MIN <= _jm(t1) < EXIT_LATE:
                raise SystemExit(f"🚨 {d} の出た時刻 {t1} が次の東証の日の 8:45〜8:49 の外")
        elif why == "SL" and stop:
            night = (t1.date() == d and _jm(t1) >= NIGHT_FROM) or (t1.date() == c["next1"] and _jm(t1) < NIGHT_TO)
            if not night:
                raise SystemExit(f"🚨 {d} の損切り {t1} が夜間立会（17:00〜次の日 6:00）の外")
            if float(r["exit_bid"]) > eb * (1 - STOP_PCT / 100) + 1e-6:
                raise SystemExit(f"🚨 {d} の損切りの売値 {r['exit_bid']} が入った売値の 1％ 下より上")
        else:
            raise SystemExit(f"🚨 {d} の出たわけ {why} が決まりに無い")
        if mpp <= 0 or abs(mpp - vol * YEN_PER_LOT_PT) > vol * YEN_PER_LOT_PT * MPP_TOL:
            raise SystemExit(f"🚨 {d} の1点あたりの金額 {mpp} が ロット×1,000円 と違う＝1単位が1点10円でない")
        prof, sw, cm = float(r["profit"]), float(r["swap"] or 0), float(r["commission"] or 0)
        if abs(prof - (x - e) * mpp) > max(YEN_TOL, abs(prof) * 1e-6):
            raise SystemExit(f"🚨 {d} の損益 {prof} が（出た値−入った値）×1点あたりの金額と違う")
        out.append({"d": d, "t0": t0, "t1": t1, "side": side, "e": e, "x": x, "eb": eb, "ea": ea,
                    "xb": float(r["exit_bid"]), "xa": float(r["exit_ask"]), "vol": vol, "mpp": mpp,
                    "profit": prof, "swap": sw, "comm": cm, "net": prof + sw + cm, "bal": float(r["balance_before"]),
                    "why": why})
    out.sort(key=lambda t: t["t0"])
    bal = float(START_YEN)
    for t in out:
        if abs(t["bal"] - bal) > YEN_TOL:
            raise SystemExit(f"🚨 {t['d']} の入る前の残高 {t['bal']:,.0f} が 100万円＋それまでの損益 {bal:,.0f} と違う")
        units = int(math.floor(bal / (t["e"] * YEN_PER_PT) + 1e-9))
        if abs(t["vol"] - units * LOT_PER_UNIT) > 1e-6:
            raise SystemExit(f"🚨 {t['d']} のロット {t['vol']} が 残高÷（入った値×10円）の切り捨て {units}単位×0.01 と違う")
        t["units"] = units
        bal += t["net"]
    return out


def same_as_signals(trades, sig):
    """売買の回の取引が、数えるだけの回の合図と日・向きまで同じか（違えば止める・期間の中だけ）"""
    a = sorted((t["d"], t["side"]) for t in trades)
    b = sorted((s["d"], s["side"]) for s in sig if _in_period(s["d"]))
    if a != b:
        extra, miss = sorted(set(a) - set(b)), sorted(set(b) - set(a))
        raise SystemExit(f"🚨 売買の回の取引 {len(a)} が数えるだけの回の合図 {len(b)} と違う"
                         f"（合図に無い {len(extra)}：{extra[:3]}・取引に無い {len(miss)}：{miss[:3]}）＝結果は書かない")


def money(trades):
    """100万円からの残高の流れ（入った晩ごと）→ NR12 の simulate と同じ数え方の表"""
    eq = peak = float(START_YEN)
    mdd = worst_pct = worst_yen = 0.0
    year_end, wins = {}, 0
    for t in trades:
        pnl = t["net"]
        worst_pct, worst_yen = min(worst_pct, pnl / eq), min(worst_yen, pnl)
        eq += pnl
        peak = max(peak, eq)
        mdd = max(mdd, (peak - eq) / peak)
        wins += pnl > 0
        year_end[str(t["t1"].year)] = round(eq)
    n = len(trades)
    years = (trades[-1]["t1"].date() - trades[0]["d"]).days / 365.25 if n else 0.0
    cagr = (eq / START_YEN) ** (1 / years) - 1 if n and years > 0 and eq > 0 else None
    return {"final": round(eq), "mult": round(eq / START_YEN, 4), "cagr": cagr, "mdd": mdd,
            "mar": None if cagr is None or mdd <= 0 else cagr / mdd, "worst_pct": worst_pct, "worst_yen": worst_yen,
            "nights": n, "win": wins / n if n else None, "units_min": min((t["units"] for t in trades), default=0),
            "units_max": max((t["units"] for t in trades), default=0), "years": years, "year_end": year_end,
            "from": trades[0]["d"].isoformat() if n else None, "to": trades[-1]["t1"].date().isoformat() if n else None}


def points(trades, ref, sl=False):
    """1単位（1点）あたりの点：約定の差・スワップ・手数料・費用後／同じ晩の NR12（Dukascopy・費用の前）との差＝実際の費用"""
    rk = {x["d"]: x for x in ref}
    gross = [t["x"] - t["e"] for t in trades]
    sw = [t["swap"] / t["mpp"] for t in trades]
    cm = [t["comm"] / t["mpp"] for t in trades]
    net = [g + s + c for g, s, c in zip(gross, sw, cm)]
    pair = [(rk[t["d"]]["g1" if sl else "g"] - n) for t, n in zip(trades, net) if t["d"] in rk]
    return {"n": len(trades), "gross": _mean(gross), "swap": _mean(sw), "comm": _mean(cm), "net": _mean(net), "t": _t(net),
            "worst": min(net) if net else None, "cost_paired": _mean(pair), "cost_paired_med": _med(pair), "n_paired": len(pair),
            "spread_entry": _med([t["ea"] - t["eb"] for t in trades]), "spread_exit": _med([t["xa"] - t["xb"] for t in trades]),
            "stops": sum(t["why"] == "SL" for t in trades)}


def summarize(trades, ref, trades_sl=None):
    res = {"main": {"money": money(trades), "pts": points(trades, ref)},
           "nr12": {"cfd": ref_sim(ref, COST), "fut": ref_sim(ref, COST_FUT), "cfd_sl1": ref_sim(ref, COST, stop=True)}}
    if trades_sl is not None:
        res["sl1"] = {"money": money(trades_sl), "pts": points(trades_sl, ref, sl=True),
                      "nr12_stops": sum(x["why1"] in ("SL", "GAP") for x in ref)}
    p = res["main"]["pts"]
    why = []
    if p["net"] is None:
        why.append("取引が無い")
    elif p["net"] <= 0:
        why.append(f"費用後の平均 {p['net']:+.1f}点がプラスでない")
    res["demo"], res["why"] = not why, why
    return res


def audit_rows(trades):
    """点検（result_audit）の共通の形。費用＝払ったスワップと手数料（約定の差は値の中）。損切りなし＝stop_price と r は渡さない"""
    rows = []
    for t in trades:
        e = t["e"]
        fee = (t["swap"] + t["comm"]) / t["mpp"]
        g = round(((t["x"] - e) + max(fee, 0.0)) / e * 100, 6)
        c = round(max(-fee, 0.0) / e * 100, 6)
        rows.append({"study": STUDY, "market": "index", "symbol": "JPN225-Q2", "side": 1, "signal_time": _iso(t["t0"]),
                     "entry_time": _iso(t["t0"]), "exit_time": _iso(t["t1"]), "entry_price": e, "exit_price": t["x"],
                     "unit": "pct", "gross": g, "cost": c, "net": round(g - c, 6), "exit_reason": "END", "period": "2025〜2026"})
    return rows


def _money_line(name, m):
    return (f"| {name} | **{_yen(m['final'])}** | {m['mult']:.2f}倍 | {_pc(m['cagr'])} | {_pc(m['mdd'])} | "
            f"{_f(m['mar'], 2, False)} | {_pc(m['worst_pct'], 2)}（{_yen(m['worst_yen'])}） | {m['nights']} | {_pc(m['win'], 0)} | "
            f"{m['units_min']}〜{m['units_max']} |")


def render_run(res, ck, sha, ea="—", aud=None):
    m, p, r = res["main"]["money"], res["main"]["pts"], res["nr12"]
    L = [f"# NR12-MT5 月曜の晩だけ買い（NR12 の Q2）を MT5（BigBoss）のテスターで 100万円から回した結果（{m['from']}〜{m['to']}・読むだけ）", "",
         f"- 道具の指紋 `{sha[:12]}`（NR12 の晩の表を含む）／EA の指紋 `{ea}`／暦で決まる晩 {ck['n_expected']}・EA の合図 {ck['n_signals']}・NR12 の晩 {ck['n_ref']}",
         f"- 点検の指紋 `{(aud or {}).get('fingerprint', '—')[:12]}`（result_audit の関門を通った・warning："
         f"{'・'.join(f['check'] for f in (aud or {}).get('findings', []) if f.get('level') == 'warning') or 'なし'}）", "",
         "## 100万円がどこまで増えたか", "",
         "| 形 | 終わりの額 | 何倍 | 年あたり | いちばん深い落ち込み | 年あたり÷落ち込み | いちばん悪い晩 | 晩 | 勝ち | 単位 |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
         _money_line("**テスター（業者の値段と費用）**", m),
         _money_line("NR12（Dukascopy・費用 14点）", r["cfd"]),
         _money_line("NR12（Dukascopy・費用 1点＝先物）", r["fut"])]
    if "sl1" in res:
        L.append(_money_line("読むだけ：テスター・1％ の損切り", res["sl1"]["money"]))
        L.append(_money_line("読むだけ：NR12・1％ の損切り（費用 14点）", r["cfd_sl1"]))
    L += ["", "- 年末ごとの額（テスター）：" + "・".join(f"{y}年 {_yen(v)}" for y, v in m["year_end"].items()), "",
          "## 1単位（1点）あたり", "",
          "| 形 | 晩 | 約定の差 | スワップ | 手数料 | 費用後 | t | いちばん悪い晩 | 同じ晩で差し引いた実際の費用（平均・中央値） | 15:44 の差 | 8:45 の差 | 損切りで出た晩 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    rows = [("テスター", p)] + ([("読むだけ：1％ の損切り", res["sl1"]["pts"])] if "sl1" in res else [])
    for name, v in rows:
        L.append(f"| {name} | {v['n']} | {_f(v['gross'])} | {_f(v['swap'], 2)} | {_f(v['comm'], 2)} | **{_f(v['net'])}** | {_f(v['t'], 2)} "
                 f"| {_f(v['worst'])} | {_f(v['cost_paired'], 1, False)}・{_f(v['cost_paired_med'], 1, False)}点（{v['n_paired']}晩・NR12 の見込み 14点） "
                 f"| {_f(v['spread_entry'], 1, False)} | {_f(v['spread_exit'], 1, False)} | {v['stops']} |")
    if "sl1" in res:
        L.append(f"- NR12 の表で 1％ の損切りに当たった晩：{res['sl1']['nr12_stops']}")
    L += ["", "## デモの EA に観察の形として足すか（事前登録の決まり＝check の止める条件に当たらず、費用後の平均がプラス）", "",
          ("**足す候補**（観察の形・成績は判定しない・足すときは別に登録）" if res["demo"] else "足さない（" + "・".join(res["why"]) + "）"),
          "", "- 期間は NR12 が形を選んだ期間の中（2025〜2026年）＝**新しい証拠ではなく、業者の値段と費用で数え直した確認**。判定は前向きの NR10F（Q2）だけ。"
          "テスターは今の銘柄の設定（スワップ・手数料）を過去の全部の日に当て、約定の滑りや断られることは入らない。研究の記録で、投資助言ではありません"]
    return "\n".join(L) + "\n"


def main(argv=None, root=None, ref_path=None, lab_path=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    f = sub.add_parser("reference")
    f.add_argument("--bars", default="nkn-bars")
    f.add_argument("--out", default=REF)
    c = sub.add_parser("calendar")
    c.add_argument("--out", required=True)
    k = sub.add_parser("check")
    k.add_argument("--calendar", required=True)
    k.add_argument("--signals", required=True)
    k.add_argument("--ea")
    r = sub.add_parser("run")
    r.add_argument("--calendar", required=True)
    r.add_argument("--signals", required=True)
    r.add_argument("--trades", required=True)
    r.add_argument("--trades-sl")
    r.add_argument("--out", required=True)
    r.add_argument("--ea")
    r.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    if a.mode == "reference":
        if os.path.exists(a.out):
            raise SystemExit(f"🚨 {a.out} がもうある＝1回だけ（作り直さない）")
        import nikkei_overnight_lab as L
        with open(lab_path or os.path.join(HERE, Z.OUT_JSON), encoding="utf-8") as fh:
            lab = json.load(fh)
        rows = reference_rows(L.load_grid(a.bars), N.tse_days())
        bad = check_reference(load_ref([{k: str(v) for k, v in x.items()} for x in rows]), lab)
        if bad:
            raise SystemExit("🚨 作った表が NR12 の結果と合わない＝書かない：" + "／".join(bad))
        write_csv(rows, REF_COLS, a.out)
        ys = {}
        for x in rows:
            ys[x["date"][:4]] = ys.get(x["date"][:4], 0) + 1
        print(f"NR12-MT5 の比べる相手の表 {len(rows)}晩（{rows[0]['date']}〜{rows[-1]['next']}・年ごと {ys}）＝NR12 の MT5 の期間の数字と同じ")
        return 0
    if a.mode == "calendar":
        rows = calendar_rows(N.tse_days())
        write_csv(rows, CAL_COLS, a.out)
        cal = load_cal([{k: str(v) for k, v in x.items()} for x in rows])
        print(f"東証の日 {len(rows)}（{rows[0]['date']}〜{rows[-1]['date']}）・暦で決まる晩（月曜・次の日が火曜） {len(expected(cal))}"
              f"・指紋 {code_sha()[:12]}")
        return 0
    ref_rows = read_csv(ref_path or os.path.join(HERE, REF), REF_COLS)
    cal_rows = read_csv(a.calendar, CAL_COLS)
    sig_rows = read_csv(a.signals, SIG_COLS)
    ck = check_all(sig_rows, cal_rows, ref_rows)
    if a.mode == "check":
        print(render_check(ck, f"EA の指紋 `{file_sha(a.ea)}`・道具 `{code_sha()[:12]}`"))
        return 0
    if os.path.exists(a.out):
        raise SystemExit(f"🚨 {a.out} がもうある＝1回だけ（回し直さない）")
    if ck["stops"]:
        raise SystemExit("🚨 check の止める条件に当たった：" + "／".join(ck["stops"]) + "（結果は書いていない）")
    cal = load_cal(cal_rows)
    sig = load_signals(sig_rows)
    trades = to_trades(read_csv(a.trades, TRADE_COLS), cal, stop=False)
    same_as_signals(trades, sig)
    trades_sl = None
    if a.trades_sl:
        trades_sl = to_trades(read_csv(a.trades_sl, TRADE_COLS), cal, stop=True)
        same_as_signals(trades_sl, sig)
    res = summarize(trades, load_ref(ref_rows), trades_sl)
    import result_audit as RA
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    ctx = RA.Context(kind="trade", one_at_a_time=True, no_friday=True,
                     missing_ratio=len(ck["missing"]) / ck["n_expected"] if ck["n_expected"] else 0.0)
    try:
        aud = RA.gate(audit_rows(trades), ctx, STUDY, root=root, waivers=w)
    except RA.AuditError as e:
        raise SystemExit(f"🚨 {e}（結果は書いていない＝理由を確かめてから --waive で進めるか、EA を直す）")
    text = render_run(res, ck, code_sha(), file_sha(a.ea), aud)
    with open(a.out, "w", encoding="utf-8") as fh:
        fh.write(text)
    with open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8") as fh:
        json.dump({"code_sha256": code_sha(), "ea_sha": file_sha(a.ea), "audit_fingerprint": aud["fingerprint"][:12],
                   "check": ck, "result": res}, fh, ensure_ascii=False, indent=1, default=str)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
