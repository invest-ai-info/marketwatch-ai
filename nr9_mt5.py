# -*- coding: utf-8 -*-
"""NR9-MT5 日経225：NR9 で選んだ「その日の引けに入り、次の東証の日に出る（1晩だけ持つ）」入口5つ（NR9F の腕 A1〜A5）を
MT5（BigBoss）のテスターの実際のティックで回した結果を読む（手元・読むだけ・判定しない）。

2026-12-12 登録・オーナー「NR9の5つのテスター用の道具も作ってください」。PILLAR_PREREG.md「NR9-MT5」。
売買は手元の EA（research/mt5/NR9NightEA.mq5）が MT5 の実際のティックで行い、ここは EA の CSV を読むだけ。
比べる相手は2つ：
  ①EA 自身が書いたその日の値（nr9_days.csv）と暦から、NR9 の day_entries で数え直した「入るはずの合図」＝EA の作りの確かめ（全部一致が条件）
  ②NR9 の道具（Dukascopy の1分足の売値・費用 14円）が同じ期間に入った取引の表 nr9-mt5-reference.csv（指紋に入れる）＝値段の出どころの違い
費用はテスターの約定（売り買いの差）＋業者のスワップ（1晩）と手数料＝ここでは足さない。
判定は前向きの NR9F だけ。ここで決めるのは「デモの EA に観察の腕として足すかどうか」だけ（決まりは事前登録のとおり）。

  python nr9_mt5.py calendar --out <MT5 の Common\\Files>\\nr9_calendar.csv   東証の日・前と次の東証の日・持てる晩か・曜日（NR9 と同じ Yahoo の暦）
  python nr9_mt5.py check --calendar … --signals nr9_signals.csv --days nr9_days.csv --ea …     数えるだけの回の合図を突き合わせる（損益なし）
  python nr9_mt5.py run --calendar … --signals … --trades nr9_trades.csv --days … --out research/mt5/nr9-mt5-result.md --ea …   1回だけ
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
import nikkei_entry_search5 as S
import nikkei_nr9_forward as F
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
REF = "nr9-mt5-reference.csv"
CODE_FILES = ("nr9_mt5.py", REF) + F.CODE_FILES
STUDY = "NR9-MT5"
PERIOD = (dt.date(2025, 1, 6), dt.date(2026, 11, 29))    # 入る日（業者の実際のティックがある東証の日〜出る日が NR9 の終わり 11-30 まで）
ARMS = F.ARMS
ARM = {a: (rule, ex) for a, rule, ex in ARMS}
EXIT_MIN = {"X0": 0, "X1": 60}                           # 次の日の 9:00・10:00 以降の最初のティックで出る（9:00 から何分目）
COST = S.COST                                           # NR9 の費用（14円）＝表の「NR9 の費用後」にだけ使う
CAL_COLS = ("date", "prev1", "next1", "hold", "wd")
SIG_COLS = ("strategy", "date", "entry_time", "side")
TRADE_COLS = ("strategy", "date", "entry_time", "exit_time", "side", "volume", "entry_price", "exit_price",
              "money_per_point", "swap", "commission", "reason")
DAY_COLS = ("date", "open0900", "open1000", "close1459", "spread0900", "spread1500", "minutes")
MIN_OK = N.N_MIN - int(N.N_MIN * N.MAX_MISSING)         # 353＝欠けた分が2％までの日（点検 A10 と同じ）
COUNT_DAY = N.MIN_LIVE                                  # 300＝NR9 の「数える日」（入る日も、出る日も、窓の前の日も）
ENTRY_MIN, ENTRY_LATE = N.N_MIN, N.N_MIN + 5            # 15:00 以降の最初のティックで入る・15:05:00 より前でなければ入らない
EXIT_LATE = 5                                           # 出るティックは決めた時刻から5分の中
# ── check で止める条件（件数を見る前に決めた・PILLAR_PREREG.md「NR9-MT5」）──
STOP_A1 = 1               # A1（暦で決まる＝月曜の晩）の回数が、どちらかの年で NR9 と 2回以上違う
STOP_COUNT = 0.25         # A2〜A5 の回数が、どちらかの年で NR9 と 25％より大きく違う
STOP_AGREE = 0.70         # 同じ日・同じ向きの取引が、多いほうの回数の 70％ より少ない
STOP_IMPL = 0             # EA の合図と、EA 自身の値から数え直した合図の食い違い（1つでもあれば止める）
STOP_THIN = N.MAX_MISSING  # 欠けた分が7を超えた日が 2％を超える
YEN_MINI = E.YEN["ミニ"]
WD_JA = "月火水木金土日"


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


def _date(s):
    return dt.date.fromisoformat(s.strip().replace(".", "-")[:10])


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


def _pc(x, k=0):
    return "—" if x is None else f"{x * 100:.{k}f}％"


def _years():
    return [str(y) for y in range(PERIOD[0].year, PERIOD[1].year + 1)]


# ════════════════════ 暦（EA に渡す） ════════════════════

def calendar_rows(tse):
    """東証の日ごとに、前と次の東証の日・持てる晩か（次の東証の日が次の暦の日＝NR9 の pairs と同じ）・曜日（0＝月曜）"""
    tl = sorted(tse)
    out = []
    for i, d in enumerate(tl):
        nx = tl[i + 1] if i + 1 < len(tl) else None
        out.append({"date": d.isoformat(), "prev1": tl[i - 1].isoformat() if i else "", "next1": nx.isoformat() if nx else "",
                    "hold": int(nx is not None and (nx - d).days == 1), "wd": d.weekday()})
    return out


def load_cal(rows):
    out = {}
    for r in rows:
        d = _date(r["date"])
        out[d] = {"prev1": _date(r["prev1"]) if r["prev1"].strip() else None, "next1": _date(r["next1"]) if r["next1"].strip() else None,
                  "hold": int(r["hold"]) == 1, "wd": int(r["wd"])}
        if out[d]["hold"] and out[d]["next1"] != d + dt.timedelta(1):
            raise SystemExit(f"🚨 暦がおかしい：{d} は持てる晩なのに次の東証の日が {out[d]['next1']}")
        if out[d]["wd"] != d.weekday():
            raise SystemExit(f"🚨 暦の曜日がおかしい：{d}")
    return dict(sorted(out.items()))


# ════════════════════ 読み込み ════════════════════

def load_ref(rows):
    """NR9 の取引の表 → [{arm, date, side, e, exit_date, x, gross}]（期間の中だけ・腕と日で1回まで）"""
    out, seen = [], set()
    for r in rows:
        a, d = _arm(r["arm"]), _date(r["date"])
        if (a, d) in seen:
            raise SystemExit(f"🚨 NR9 の表に同じ腕・同じ日が2回：{a} {d}")
        seen.add((a, d))
        s, e, g = int(r["side"]), float(r["entry_price"]), float(r["gross_points"])
        out.append({"arm": a, "date": d, "side": s, "e": e, "exit_date": _date(r["exit_date"]), "x": e + s * g, "gross": g,
                    "reason": r["reason"].strip()})
    return [x for x in out if _in_period(x["date"])]


def load_signals(rows):
    """EA の「数えるだけ」の合図 → [{arm, date, m, side}]。entry_time の日付が違う・向きがおかしい・腕と日が2回は止める"""
    out, seen = [], set()
    for r in rows:
        a, d = _arm(r["strategy"]), _date(r["date"])
        if _date(r["entry_time"]) != d:
            raise SystemExit(f"🚨 {a} {d} の entry_time の日付が違う：{r['entry_time']}")
        side = int(r["side"])
        if side not in (1, -1):
            raise SystemExit(f"🚨 {a} {d} の向きがおかしい：{r['side']}")
        if (a, d) in seen:
            raise SystemExit(f"🚨 {a} {d} の合図が2回ある（1晩1回まで）")
        seen.add((a, d))
        out.append({"arm": a, "date": d, "m": _minute(r["entry_time"]), "side": side})
    return out


def load_days(rows):
    """nr9_days.csv → {日付: {open, open10, close, sp9, sp15, minutes}}"""
    out = {}
    for r in rows:
        d = _date(r["date"])
        if d in out:
            raise SystemExit(f"🚨 nr9_days.csv に同じ日が2回ある：{d}")
        out[d] = {"open": float(r["open0900"]), "open10": float(r["open1000"]) if r["open1000"].strip() else None,
                  "close": float(r["close1459"]), "sp9": float(r["spread0900"]),
                  "sp15": float(r["spread1500"]) if r["spread1500"].strip() else None, "minutes": int(r["minutes"])}
    return dict(sorted(out.items()))


def _counting(days, d):
    return d is not None and d in days and days[d]["minutes"] >= COUNT_DAY


def expected(cal, days):
    """EA 自身の値（nr9_days.csv）と暦から、NR9 の day_entries で数え直した「入るはずの合図」→ [{arm, date, side}]。
    入る日＝期間の中・持てる晩・その日が数える日（300分以上）。窓の材料＝前の東証の日が数える日のときのその日の終値（無ければ窓の入口は入らない）"""
    out = []
    for d, c in cal.items():
        if not (_in_period(d) and c["hold"] and _counting(days, d)):
            continue
        v = days[d]
        st = {"op": v["open"], "cl": v["close"], "hi": v["close"], "lo": v["close"], "last": None, "mor": None, "aft": None}
        prev = {"cl": days[c["prev1"]]["close"]} if _counting(days, c["prev1"]) else None
        ent = S.day_entries(st, prev, d)
        for a, (rule, _) in ARM.items():
            if rule in ent:
                out.append({"arm": a, "date": d, "side": int(ent[rule][0])})
    return out


def counted(xs, cal, days):
    """NR9 と同じく、次の東証の日も数える日（300分以上）の晩だけ"""
    return [x for x in xs if x["date"] in cal and _counting(days, cal[x["date"]]["next1"])]


# ════════════════════ check（突き合わせ・損益なし） ════════════════════

def impl(sig, exp):
    """腕ごと：EA の合図と、EA 自身の値から数え直した合図（日と向き）の食い違い"""
    out = {}
    for a in ARM:
        s = {(x["date"], x["side"]) for x in sig if x["arm"] == a and _in_period(x["date"])}
        e = {(x["date"], x["side"]) for x in exp if x["arm"] == a}
        out[a] = {"n_ea": len(s), "n_exp": len(e), "only_ea": sorted(s - e)[:5], "only_exp": sorted(e - s)[:5], "diff": len(s ^ e)}
    return out


def match(ref, mine):
    """腕ごと：NR9 の取引と同じ日・同じ向きの数（多いほうの回数で割る）"""
    rk = {(x["arm"], x["date"]): x for x in ref}
    out = {}
    for a in ARM:
        m = [x for x in mine if x["arm"] == a]
        n_ref = sum(1 for x in ref if x["arm"] == a)
        day = sum(1 for x in m if (a, x["date"]) in rk and rk[(a, x["date"])]["side"] == x["side"])
        big = max(n_ref, len(m))
        out[a] = {"n_ref": n_ref, "n_mt5": len(m), "day": day, "agree": day / big if big else None}
    return out


def year_counts(ref, mine):
    return {a: {y: {"mt5": sum(1 for x in mine if x["arm"] == a and str(x["date"].year) == y),
                    "ref": sum(1 for x in ref if x["arm"] == a and str(x["date"].year) == y)} for y in _years()} for a in ARM}


def level(days, ref):
    """業者の値 − NR9 の値（中央値・点）：入る値（14:59 の終値 ↔ 業者の 15:00 より前の最後の売値）・出る値（次の日の 9:00 ↔ open0900・10:00 ↔ open1000）"""
    def med(xs):
        return {"n": len(xs), "median": statistics.median(xs)} if xs else None
    seen, ent, x0, x1 = set(), [], [], []
    for r in ref:
        if r["date"] in days and r["date"] not in seen:
            seen.add(r["date"])
            ent.append(days[r["date"]]["close"] - r["e"])
        nd = days.get(r["exit_date"])
        if nd and ARM[r["arm"]][1] == "X0":
            x0.append(nd["open"] - r["x"])
        elif nd and nd["open10"] is not None:
            x1.append(nd["open10"] - r["x"])
    return {"entry": med(ent), "x0": med(x0), "x1": med(x1)}


def day_info(days):
    ds = [d for d in days if _in_period(d)]
    thin = [d for d in ds if days[d]["minutes"] < MIN_OK]
    sp9, sp15 = {}, {}
    for d in ds:
        sp9.setdefault(str(d.year), []).append(days[d]["sp9"])
        if days[d]["sp15"] is not None:
            sp15.setdefault(str(d.year), []).append(days[d]["sp15"])
    return {"n": len(ds), "first": ds[0].isoformat() if ds else None, "last": ds[-1].isoformat() if ds else None,
            "thin": [d.isoformat() for d in thin], "thin_ratio": len(thin) / len(ds) if ds else None,
            "short": [d.isoformat() for d in ds if days[d]["minutes"] < COUNT_DAY],
            "spread0900": {y: statistics.median(v) for y, v in sorted(sp9.items())},
            "spread1500": {y: statistics.median(v) for y, v in sorted(sp15.items())}}


def stops(cc, mm, ii, info, late, no_day):
    """→ (腕ごとの止める理由, 全体の止める理由)"""
    arm = {a: [] for a in ARM}
    for a in ARM:
        if ii[a]["diff"] > STOP_IMPL:
            arm[a].append(f"EA の合図と EA 自身の値から数え直した合図が {ii[a]['diff']}回食い違う（EA の作りの誤り）")
        for y, v in cc[a].items():
            if a == "A1":
                if abs(v["mt5"] - v["ref"]) > STOP_A1:
                    arm[a].append(f"{y}年の回数 {v['mt5']}（NR9 {v['ref']}）が2回以上違う")
            elif v["ref"] and abs(v["mt5"] - v["ref"]) / v["ref"] > STOP_COUNT:
                arm[a].append(f"{y}年の回数 {v['mt5']}（NR9 {v['ref']}）が25％より大きく違う")
            elif not v["ref"] and v["mt5"]:
                arm[a].append(f"{y}年に NR9 は0回なのに {v['mt5']}回")
        g = mm[a]["agree"]
        if g is not None and g < STOP_AGREE:
            arm[a].append(f"同じ日・向きの一致 {_pc(g)} が70％より少ない")
    glob = []
    if info["thin_ratio"] is not None and info["thin_ratio"] > STOP_THIN:
        glob.append(f"欠けた分が7を超えた日 {len(info['thin'])}／{info['n']}＝{info['thin_ratio']:.1%} が2％を超える")
    if late:
        glob.append(f"15:00〜15:04 のほかの時刻に入る合図が {late}回（決まりの外）")
    if no_day:
        glob.append(f"nr9_days.csv に無い日の合図が {no_day}回")
    if not info["n"]:
        glob.append("期間の中の東証の日が nr9_days.csv に無い")
    return arm, glob


def check_all(sig_rows, day_rows, cal_rows, ref_rows):
    ref, sig, days, cal = load_ref(ref_rows), load_signals(sig_rows), load_days(day_rows), load_cal(cal_rows)
    inside = [x for x in sig if _in_period(x["date"])]
    exp = expected(cal, days)
    ii = impl(inside, exp)
    mine = counted(inside, cal, days)
    cc, mm, info = year_counts(ref, mine), match(ref, mine), day_info(days)
    late = sum(1 for x in inside if not ENTRY_MIN <= x["m"] < ENTRY_LATE)
    no_day = sum(1 for x in inside if x["date"] not in days)
    arm, glob = stops(cc, mm, ii, info, late, no_day)
    return {"counts": cc, "match": mm, "impl": ii, "days": info, "level": level(days, ref), "late": late,
            "outside": len(sig) - len(inside), "next_short": len(inside) - len(mine), "stops": {"arm": arm, "global": glob}}


def render_check(ck, note=""):
    years = _years()
    L = ["# NR9-MT5 check（数えるだけ・損益なし）", ""] + ([f"- {note}", ""] if note else [])
    L += ["| 腕 | 入口と出口 | " + " | ".join(f"{y}年（NR9）" for y in years)
          + " | 一致（日・向き） | EA の作り（EA の合図／数え直し・食い違い） | 止める理由 |",
          "|---|---|" + "---:|" * len(years) + "---:|---|---|"]
    for a, (rule, ex) in ARM.items():
        m, i = ck["match"][a], ck["impl"][a]
        L.append(f"| {a} | {rule}-{ex} | " + " | ".join(f"{v['mt5']}（{v['ref']}）" for v in ck["counts"][a].values())
                 + f" | {m['day']}／{max(m['n_ref'], m['n_mt5'])}＝{_pc(m['agree'])} | {i['n_ea']}／{i['n_exp']}・{i['diff']} | "
                 + ("・".join(ck["stops"]["arm"][a]) or "なし") + " |")
    d, lv = ck["days"], ck["level"]

    def _lv(x):
        return f"中央値 {x['median']:+.1f}点（{x['n']}）" if x else "—"
    L += ["", f"- 東証の日 {d['n']}（{d['first']}〜{d['last']}）・欠けた分が7を超えた日 {len(d['thin'])}（{_pc(d['thin_ratio'], 1)}）"
          + (f"＝{'・'.join(d['thin'][:10])}" if d["thin"] else "")
          + f"・値が動いた分が300より少ない日 {len(d['short'])}（その日は入らない・前の晩は数えない・次の日の窓の材料にしない）",
          "- 売り買いの差の中央値（点）：9:00＝" + "・".join(f"{y}年 {v:.1f}" for y, v in d["spread0900"].items())
          + "／15:00（入るとき）＝" + ("・".join(f"{y}年 {v:.1f}" for y, v in d["spread1500"].items()) or "—"),
          f"- 値段の水準（業者 − NR9）：入る値 {_lv(lv['entry'])}・次の日の 9:00 {_lv(lv['x0'])}・10:00 {_lv(lv['x1'])}",
          f"- 期間の外の合図 {ck['outside']}（数えない）・次の東証の日が数える日でない晩 {ck['next_short']}（NR9 と同じく数えない）・"
          f"15:00〜15:04 のほかの時刻の合図 {ck['late']}"]
    g = ck["stops"]["global"]
    bad = [a for a, v in ck["stops"]["arm"].items() if v]
    L += ["", "**止める条件**：" + ("全体＝" + "・".join(g) + "／" if g else "")
          + (f"腕＝{'・'.join(bad)}（理由を調べる。EA の作りの誤りなら損益を見る前に直して数え直す。値段の出どころの違いなら、その腕はデモに足さない）"
             if bad else "")
          + ("どれも当たらない" if not g and not bad else "")]
    return "\n".join(L) + "\n"


# ════════════════════ run（1回だけ） ════════════════════

def to_trades(trade_rows, cal, days=None):
    """EA の取引（期間の中だけ）→ [{arm, date, side, e, x, gross, swap, comm, fee, p, t0, t1}]
    （p＝費用後の点＝約定の差＋(スワップ＋手数料)÷1点あたりの金額）。出る日が次の東証の日でない・入る時刻と出る時刻が決まりの外は止める。
    🔧 2026-12-16（損益を見る前）：days を渡すと、次の東証の日が数える日でない晩（業者の CFD が休みの日＝counted があとで外す晩）だけは、
    出た日と時刻の確かめをしない（休みの日には値段が無く、次に動いた日に出るしかないため）"""
    out, seen = [], set()
    for r in trade_rows:
        a, d = _arm(r["strategy"]), _date(r["date"])
        if not _in_period(d):
            continue
        t0, t1 = r["entry_time"].strip(), r["exit_time"].strip()
        if _date(t0) != d:
            raise SystemExit(f"🚨 {a} {d} の入った日が違う：{t0}")
        c = cal.get(d)
        closed = days is not None and c is not None and not _counting(days, c["next1"])
        if not c or not c["hold"] or (_date(t1) != c["next1"] and not closed):
            raise SystemExit(f"🚨 {a} {d} の出た日 {t1[:10]} が次の東証の日でない（NR9 は1晩だけ持つ）")
        m0, m1, want = _minute(t0), _minute(t1), EXIT_MIN[ARM[a][1]]
        if not ENTRY_MIN <= m0 < ENTRY_LATE or not (closed or want <= m1 < want + EXIT_LATE):
            raise SystemExit(f"🚨 {a} {d} の入った時刻 {t0[11:16]}か出た時刻 {t1[11:16]} が決まりの外")
        side, e, x, mpp = int(r["side"]), float(r["entry_price"]), float(r["exit_price"]), float(r["money_per_point"])
        if mpp <= 0 or side not in (1, -1):
            raise SystemExit(f"🚨 {a} {d} の向きか1点あたりの金額がおかしい")
        if (a, d) in seen:
            raise SystemExit(f"🚨 {a} {d} の取引が2回ある（1晩1回まで）")
        seen.add((a, d))
        g = side * (x - e)
        sw, cm = float(r["swap"] or 0) / mpp, float(r["commission"] or 0) / mpp
        out.append({"arm": a, "date": d, "side": side, "e": e, "x": x, "gross": g, "swap": sw, "comm": cm, "fee": sw + cm,
                    "p": g + sw + cm, "t0": t0, "t1": t1})
    return sorted(out, key=lambda t: (t["date"], t["arm"]))


def same_as_signals(trades, sig):
    """売買の回の取引が、数えるだけの回の合図と腕・日・向きまで同じか（違えば止める・期間の中だけ）"""
    a = sorted((t["arm"], t["date"], t["side"]) for t in trades)
    b = sorted((x["arm"], x["date"], x["side"]) for x in sig if _in_period(x["date"]))
    if a != b:
        extra, miss = sorted(set(a) - set(b)), sorted(set(b) - set(a))
        raise SystemExit(f"🚨 売買の回の取引 {len(a)} が数えるだけの回の合図 {len(b)} と違う"
                         f"（合図に無い {len(extra)}：{extra[:3]}・取引に無い {len(miss)}：{miss[:3]}）＝結果は書かない")


def summarize(trades, ref, ck):
    rk = {(x["arm"], x["date"]): x for x in ref}
    res = {"arms": {}, "years": {}, "swap_by_wd": {}}
    for a, (rule, ex) in ARM.items():
        ts = [t for t in trades if t["arm"] == a]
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
            "mean": mean, "gross": _mean([t["gross"] for t in ts]), "swap": _mean([t["swap"] for t in ts]),
            "comm": _mean([t["comm"] for t in ts]), "t": _t(ps), "worst": min(ps) if ps else None, "sum_yen": sum(ps) * YEN_MINI,
            "years": {y: {"n": len(v), "mean": _mean(v), "sum_yen": sum(v) * YEN_MINI}
                      for y in _years() for v in [[t["p"] for t in ts if str(t["date"].year) == y]]},
            "ref": {"n": len(rs), "mean": _mean([x["gross"] - COST for x in rs]), "gross": _mean([x["gross"] for x in rs])},
            "paired": {"n": len(pairs), "cost": _mean([y["gross"] - t["p"] for t, y in pairs])},
            "demo": not why, "why": why}
    for y in _years():
        v = [t["p"] for t in trades if str(t["date"].year) == y]
        res["years"][y] = {"n": len(v), "sum_yen": sum(v) * YEN_MINI}
    for wd in range(5):
        v = [t["swap"] for t in trades if t["date"].weekday() == wd]
        res["swap_by_wd"][WD_JA[wd]] = {"n": len(v), "mean": _mean(v)}
    return res


def audit_rows(trades):
    """点検（result_audit）の共通の形。費用＝払ったスワップと手数料（受け取った分は約定の差に入れる）・スプレッドは約定の値の中。
    損切りは無い（夜は置かない・NR9 の5つは時刻で出る）＝stop_price と r は渡さない"""
    rows = []
    for t in trades:
        e, s = t["e"], t["side"]
        g = round((t["gross"] + max(t["fee"], 0.0)) / e * 100, 6)
        c = round(max(-t["fee"], 0.0) / e * 100, 6)
        rows.append({"study": STUDY, "market": "index", "symbol": f"JPN225-{t['arm']}", "side": s, "signal_time": _iso(t["t0"]),
                     "entry_time": _iso(t["t0"]), "exit_time": _iso(t["t1"]), "entry_price": e, "exit_price": t["x"], "unit": "pct",
                     "gross": g, "cost": c, "net": round(g - c, 6), "exit_reason": "END", "period": "2025〜2026"})
    return rows


def render_run(res, ck, sha, ea="—", aud=None):
    d = ck["days"]
    L = [f"# NR9-MT5 NR9 の1晩だけ持つ入口5つを MT5（BigBoss）のテスターで回した結果（{d['first']}〜{d['last']}・読むだけ）", "",
         f"- 道具の指紋 `{sha[:12]}`（NR9 の取引の表を含む）／EA の指紋 `{ea}`／東証の日 {d['n']}／費用＝テスターの約定（売り買いの差）＋業者のスワップ（1晩）と手数料",
         "- 15:00（入るとき）の売り買いの差の中央値（点）：" + ("・".join(f"{y}年 {v:.1f}" for y, v in d["spread1500"].items()) or "—")
         + f"／欠けた分が7を超えた日 {len(d['thin'])}（{_pc(d['thin_ratio'], 1)}）／次の東証の日が数える日でない晩 {ck['next_short']}（数えない）",
         f"- 点検の指紋 `{(aud or {}).get('fingerprint', '—')[:12]}`（result_audit の関門を通った・warning："
         f"{'・'.join(f['check'] for f in (aud or {}).get('findings', []) if f.get('level') == 'warning') or 'なし'}）", "",
         "## 腕ごと（ミニ1枚＝1点100円・費用はテスターの中）と NR9（Dukascopy の1分足・同じ期間）", "",
         "| 腕 | 入口と出口 | 回数 | 勝率 | 1回の平均（点・費用後） | 約定の差だけ | スワップ（1晩） | 手数料 | t | いちばん悪い1回 | 合計（ミニ1枚） "
         "| NR9 の回数 | NR9 の平均（14円後） | 同じ取引で差し引いた実際の費用 |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for a, v in res["arms"].items():
        r, pr = v["ref"], v["paired"]
        L.append(f"| {a} | {v['rule']}-{v['exit']} | {v['n']} | {_pc(v['win'])} | **{_f(v['mean'])}** | {_f(v['gross'])} | {_f(v['swap'])} "
                 f"| {_f(v['comm'])} | {_f(v['t'], 2)} | {_f(v['worst'])} | {v['sum_yen']:+,.0f}円 | {r['n']} | {_f(r['mean'])} | "
                 f"{_f(pr['cost'], 1, False)}点（{pr['n']}回） |")
    L += ["", "## 年ごと（ミニ1枚・費用後）", "", "| 腕 | " + " | ".join(f"{y}年" for y in res["years"]) + " |",
          "|---|" + "---:|" * len(res["years"])]
    for a, v in res["arms"].items():
        L.append(f"| {a} | " + " | ".join(f"{w['n']}回・{_f(w['mean'])}点・{w['sum_yen']:+,.0f}円" for w in v["years"].values()) + " |")
    L.append("| 5つの合計 | " + " | ".join(f"{w['n']}回・{w['sum_yen']:+,.0f}円" for w in res["years"].values()) + " |")
    L += ["", "- 入った曜日ごとのスワップ（1晩・点・5つ合わせて）：" + "・".join(
        f"{k} {_f(w['mean'], 2)}（{w['n']}回）" for k, w in res["swap_by_wd"].items() if w["n"]),
          "", "## デモの EA に観察の腕として足すか（事前登録の決まり＝check の止める条件に当たらず、費用後の平均がプラス）", "",
          "| 腕 | デモに足すか |", "|---|---|"]
    for a, v in res["arms"].items():
        L.append(f"| {a} | " + ("**足す候補**（観察の腕・成績は判定しない）" if v["demo"] else "足さない（" + "・".join(v["why"]) + "）") + " |")
    L += ["", "- 期間は NR9 が入口を選んだ期間の中＝**新しい証拠ではなく、業者の値段と費用で数え直した確認**。判定は前向きの NR9F だけ。"
          "夜の間は損切りを置かない決まりのまま数えた。本物のお金に使うのは NR9F で合格した腕だけ（決めるのはオーナー）。研究の記録で、投資助言ではありません"]
    return "\n".join(L) + "\n"


def main(argv=None, root=None, ref_path=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("calendar")
    c.add_argument("--out", required=True)
    k = sub.add_parser("check")
    k.add_argument("--calendar", required=True)
    k.add_argument("--signals", required=True)
    k.add_argument("--days", required=True)
    k.add_argument("--ea")
    r = sub.add_parser("run")
    r.add_argument("--calendar", required=True)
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
        print(f"東証の日 {len(rows)}（{rows[0]['date']}〜{rows[-1]['date']}）・持てる晩 {sum(r['hold'] for r in rows)}"
              f"・指紋 {code_sha()[:12]}")
        return 0
    ref_rows = read_csv(ref_path or os.path.join(HERE, REF), ("date", "arm", "side", "entry_price", "exit_date", "gross_points", "reason"))
    cal_rows = read_csv(a.calendar, CAL_COLS)
    sig_rows = read_csv(a.signals, SIG_COLS)
    day_rows = read_csv(a.days, DAY_COLS)
    ck = check_all(sig_rows, day_rows, cal_rows, ref_rows)
    if a.mode == "check":
        print(render_check(ck, f"EA の指紋 `{file_sha(a.ea)}`・道具 `{code_sha()[:12]}`"))
        return 0
    if os.path.exists(a.out):
        raise SystemExit(f"🚨 {a.out} がもうある＝1回だけ（回し直さない）")
    if ck["stops"]["global"]:
        raise SystemExit("🚨 全体の止める条件に当たった：" + "・".join(ck["stops"]["global"]) + "（結果は書いていない）")
    cal, days = load_cal(cal_rows), load_days(day_rows)
    trades = to_trades(read_csv(a.trades, TRADE_COLS), cal, days)
    same_as_signals(trades, load_signals(sig_rows))
    trades = counted(trades, cal, days)                                   # 次の東証の日が数える日でない晩は数えない（NR9 と同じ）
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
