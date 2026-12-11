# -*- coding: utf-8 -*-
"""NP1-MT5 日経225の検証中の4つの手法を MT5 のテスターで回した結果を、NP1 と同じ口座の回し方で数える（手元・読むだけ・判定しない）。

2026-12-11 登録・オーナー「MT5のテスターで回す指示文をお願いします」。PILLAR_PREREG.md「NP1」の追記①。
売買は手元の EA（research/mt5/NP1PortfolioEA.mq5）が MT5（BigBoss）の実際のティックで行い、ここは EA の CSV を読むだけ。
口座の回し方（ミニ1枚ずつ・複利1倍・複利3倍）と手法ごとの数字は nikkei_portfolio_lab.py（NP1）の関数をそのまま呼ぶ。
費用はテスターの約定（売り買いの差）＋業者のスワップと手数料＝ここでは足さない（cost 0）。

  python np1_mt5.py calendar --out <MT5 の Common\\Files>\\np1_calendar.csv   東証の日・前の3つの東証の日・B の合図・月末月初の日（Yahoo）
  python np1_mt5.py check --signals np1_signals.csv --days np1_days.csv      EA の「数えるだけ」の回数を年ごとに（NP1 と並べる・損益なし）
  python np1_mt5.py run --trades np1_trades.csv --days np1_days.csv --out research/mt5/np1-mt5-result.md   1回だけ
⚠️ 研究の記録で、投資助言ではありません。結果は手元の research/ に置く（送らない）。
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import sys

import nikkei_entry_search as E
import nikkei_portfolio_lab as P
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
CODE_FILES = ("np1_mt5.py",) + P.CODE_FILES
NP1_JSON = "nikkei-portfolio-lab.json"
STUDY = "NP1-MT5"
B_THR = 0.01
CAL_COLS = ("date", "prev1", "prev2", "prev3", "dji", "ixic", "b_sig", "tom_buy", "tom_sell")
TRADE_COLS = ("strategy", "date", "entry_time", "exit_time", "side", "volume", "entry_price", "exit_price",
              "money_per_point", "swap", "commission", "reason")
DAY_COLS = ("date", "open0900", "am1129", "close1459", "spread0900", "minutes")
MIN_OK = N.N_MIN - int(N.N_MIN * N.MAX_MISSING)   # 353＝NP1 と同じ「欠けた分が2％まで」の日
REASON_KIND = {"TP": 0, "SL": 1, "TIME": 2}


def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def file_sha(path):
    """EA の指紋（改行の違いは数えない・UTF-16 で保存されていてもそのままの中身で数える）"""
    if not path:
        return "—"
    with open(path, "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()[:12]


# ════════════════════ 暦（EA に渡す） ════════════════════

def tom_days(tse):
    """月の最後から6日目（買う）・翌月の2日目（売る）＝NP1 の D と同じ数え方（値があるかは EA が見る）"""
    months = {}
    for d in sorted(tse):
        months.setdefault((d.year, d.month), []).append(d)
    keys = sorted(months)
    buy, sell = set(), set()
    for a, b in zip(keys, keys[1:]):
        if (b[0] * 12 + b[1]) - (a[0] * 12 + a[1]) != 1:
            continue
        m0, m1 = months[a], months[b]
        if len(m0) < P.TOM_PRE + 1 or len(m1) < P.TOM_POST:
            continue
        buy.add(m0[-(P.TOM_PRE + 1)])
        sell.add(m1[P.TOM_POST - 1])
    return buy, sell


def calendar_rows(tse, ny_raw):
    """東証の日ごと：前の3つの東証の日・前の晩のダウ／ナスダックの変化・B の合図（どちらかが +1％より大きい）・月末月初の日"""
    tl = sorted(tse)
    moves = {key: E.last_moves(tl, ny_raw.get(key) or []) for key in ("DJI", "IXIC")}
    buy, sell = tom_days(tl)
    out = []
    for i, d in enumerate(tl):
        prev = [tl[i - k].isoformat() if i - k >= 0 else "" for k in (1, 2, 3)]
        dji, ixic = moves["DJI"][i], moves["IXIC"][i]
        b = any(E._dir(x, B_THR, "up", "fade") != 0 for x in (dji, ixic))
        out.append({"date": d.isoformat(), "prev1": prev[0], "prev2": prev[1], "prev3": prev[2],
                    "dji": "" if dji is None else f"{dji:.6f}", "ixic": "" if ixic is None else f"{ixic:.6f}",
                    "b_sig": int(b), "tom_buy": int(d in buy), "tom_sell": int(d in sell)})
    return out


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


# ════════════════════ check（回数だけ） ════════════════════

def check_counts(sig_rows, np1):
    """EA の「数えるだけ」の合図（date,strategy）→ 手法ごと・年ごとの回数と NP1 の回数（損益なし）"""
    per = {}
    for r in sig_rows:
        s, y = r["strategy"].strip(), r["date"][:4]
        if s not in P.STRATS:
            raise SystemExit(f"🚨 手法の名前が違う：{s}")
        per.setdefault(s, {}).setdefault(y, 0)
        per[s][y] += 1
    ref = ((np1 or {}).get("trade_counts") or {}).get("per_year") or {}
    years = sorted({y for v in per.values() for y in v} | {y for v in ref.values() for y in v})
    return {s: {y: {"mt5": per.get(s, {}).get(y, 0), "np1": ref.get(s, {}).get(y)} for y in years} for s in P.STRATS}


def day_note(rows):
    """np1_days.csv → 東証の日の数・始めと終わり・ティックの欠けた分が多い日"""
    dates, _, minutes = load_days(rows)
    thin = [d.isoformat() for d, m in zip(dates, minutes) if m < MIN_OK]
    return (f"東証の日 {len(dates)}（{dates[0]}〜{dates[-1]}）・欠けた分が {N.N_MIN - MIN_OK} を超えた日 {len(thin)}"
            + (f"（{'・'.join(thin[:10])}{' ほか' if len(thin) > 10 else ''}）" if thin else ""))


def render_check(cc, note=""):
    years = sorted(next(iter(cc.values())).keys())
    L = ["# NP1-MT5 check（回数だけ・損益なし）", ""] + ([f"- {note}", ""] if note else []) + [
        "| 手法 | " + " | ".join(years) + " |", "|---|" + "---:|" * len(years)]
    for s, row in cc.items():
        L.append(f"| {s} {P.STRAT_JA[s]} | " + " | ".join(f"{v['mt5']}（NP1 {v['np1'] if v['np1'] is not None else '—'}）" for v in row.values()) + " |")
    return "\n".join(L) + "\n"


# ════════════════════ run（1回だけ） ════════════════════

def load_days(rows):
    """→ (東証の日の並び, 14:59 の終値の並び, ティックのあった分の数)。日付の順に並べる"""
    rows = sorted(rows, key=lambda r: r["date"])
    dates = [dt.date.fromisoformat(r["date"]) for r in rows]
    if len(set(dates)) != len(dates):
        raise SystemExit("🚨 np1_days.csv に同じ日が2回ある")
    return dates, [float(r["close1459"]) for r in rows], [int(r["minutes"]) for r in rows]


def to_book(trade_rows, dates):
    """EA の取引 → NP1 の取引の形（p＝費用後の点＝約定の差＋(スワップ＋手数料)÷1点あたりの金額）"""
    idx = {d: i for i, d in enumerate(dates)}
    out = []
    for r in trade_rows:
        s = r["strategy"].strip()
        if s not in P.STRATS:
            raise SystemExit(f"🚨 手法の名前が違う：{s}")
        d0 = dt.date.fromisoformat(r["date"])
        d1 = dt.date.fromisoformat(r["exit_time"][:10])
        if d0 not in idx or d1 not in idx:
            raise SystemExit(f"🚨 {s} {r['date']} の入る日か出る日が np1_days.csv に無い")
        side, e, x = int(r["side"]), float(r["entry_price"]), float(r["exit_price"])
        mpp = float(r["money_per_point"])
        if mpp <= 0 or side not in (1, -1):
            raise SystemExit(f"🚨 {s} {r['date']} の向きか1点あたりの金額がおかしい")
        p = side * (x - e) + (float(r["swap"] or 0) + float(r["commission"] or 0)) / mpp
        t = P._t(s, idx[d0], idx[d1], 0, 0, side, e, p, REASON_KIND.get(r["reason"].strip(), 2), (d1 - d0).days)
        t.update(gross=side * (x - e), fee=p - side * (x - e), xp=x, t0=r["entry_time"].strip(), t1=r["exit_time"].strip())
        out.append(t)
    return sorted(out, key=lambda t: (t["di0"], P.STRATS.index(t["s"])))


def _iso(s):
    """EA の日本時間 "YYYY-MM-DD HH:MM:SS" → ISO（+09:00）"""
    return dt.datetime.fromisoformat(s.replace(".", "-")).strftime("%Y-%m-%dT%H:%M:%S+09:00")


def audit_rows(book, dates):
    """点検（result_audit）の共通の形。費用＝払ったスワップと手数料（受け取ったスワップは約定の差に入れる）・スプレッドは約定の値の中"""
    rows = []
    for t in book:
        e, s = t["e"], t["side"]
        g = round((t["gross"] + max(t["fee"], 0.0)) / e * 100, 6)
        c = round(max(-t["fee"], 0.0) / e * 100, 6)
        row = {"study": STUDY, "market": "index", "symbol": f"JPN225-{t['s']}", "side": s, "signal_time": _iso(t["t0"]),
               "entry_time": _iso(t["t0"]), "exit_time": _iso(t["t1"]), "entry_price": e, "exit_price": t["xp"], "unit": "pct",
               "gross": g, "cost": c, "net": round(g - c, 6), "exit_reason": ("TP", "SL", "END")[t["kind"]],
               "period": "2022〜2024" if dates[t["di0"]] < P.SPLIT else "2025〜2026"}
        sl = P.SL_OF.get(t["s"])
        if sl:
            row.update(stop_price=round(e - s * e * sl, 3), r=round(t["p"] / (e * sl), 4))
        rows.append(row)
    return rows


def summarize(trades, dates, closes, minutes=None):
    res = {"books": {}, "strategies": P.per_strategy(trades, dates, cost=0.0)}
    if minutes is not None:
        thin = {i for i, m in enumerate(minutes) if m < MIN_OK}
        res["thin"] = {"days": len(thin), "trades": sum(1 for t in trades if t["di0"] in thin)}
    for key, _, sizing in P.VARIANTS:
        summ, eq = P.book_summary(trades, dates, closes, sizing, 0.0, 0.0)
        res["books"][key] = summ
    res["costs"] = {s: {"n": len(ts), "gross": sum(t["gross"] for t in ts) / len(ts) if ts else None,
                        "net": sum(t["p"] for t in ts) / len(ts) if ts else None}
                    for s in P.STRATS for ts in [[t for t in trades if t["s"] == s]]}
    return res


def render_run(res, dates, np1, sha, ea="—", aud=None):
    L = [f"# NP1-MT5 日経の4つの手法を MT5（BigBoss）のテスターで回した結果（{dates[0]}〜{dates[-1]}・読むだけ）", "",
         f"- 道具の指紋 `{sha[:12]}`／EA の指紋 `{ea}`／東証の日 {len(dates)}／費用＝テスターの約定（売り買いの差）＋業者のスワップと手数料",
         f"- ティックの欠けた分が {N.N_MIN - MIN_OK} を超えた日 {res.get('thin', {}).get('days', '—')}・その日に入った取引 "
         f"{res.get('thin', {}).get('trades', '—')}（NP1 はこの日を数えないが、ここは外さない＝前もって分からないため）",
         f"- 点検の指紋 `{(aud or {}).get('fingerprint', '—')[:12]}`（result_audit の関門を通った・warning："
         f"{'・'.join(f['check'] for f in (aud or {}).get('findings', []) if f.get('level') == 'warning') or 'なし'}）", "",
         "## 100万円がいくらになったか", "", "| 口座の回し方 | 最後の額 | 年率 | 最大の落ち込み | 時期 | 取引 |", "|---|---:|---:|---:|---|---:|"]
    for key, ja, _ in P.VARIANTS:
        b = res["books"][key]
        L.append(f"| {ja} | **{P._yen(b['final'])}** | {P._pc(b['cagr'])} | {P._yen(b['dd']['yen'])}（{P._pc(b['dd']['pct'], 1, False)}） "
                 f"| {b['dd']['peak']}→{b['dd']['trough']} | {b['trades']} |")
    L += ["", "## 年ごと（ミニ1枚）", "", "| 年 | 損益 | 年末 |", "|---|---:|---:|"]
    for y, v in res["books"]["mini1"]["years"].items():
        L.append(f"| {y} | {P._sy(v['pnl'])} | {P._yen(v['end'])} |")
    L += ["", "## 手法ごと（ミニ1枚・費用はテスターの中）と NP1（Dukascopy の1分足・費用 6円・2021-01〜2026-11）", "",
          "| 手法 | 回数 | 勝率 | 1回の平均（点） | 約定の差だけ | t | 合計（ミニ1枚） | NP1 の回数 | NP1 の平均 | NP1 2025〜26 の平均 |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    ref = ((np1 or {}).get("result") or {}).get("strategies") or {}
    for s in P.STRATS:
        a = res["strategies"][s]["all"]
        r = (ref.get(s) or {}).get("all") or {}
        r2 = (ref.get(s) or {}).get("2025〜2026") or {}
        tail = f"| {r.get('n', '—')} | {P._f(r.get('yen'))} | {P._f(r2.get('yen'))} |"
        if not a.get("n"):
            L.append(f"| {s} {P.STRAT_JA[s]} | 0 | — | — | — | — | — {tail}")
            continue
        L.append(f"| {s} {P.STRAT_JA[s]} | {a['n']} | {P._pc(a['win'], 0, False)} | {P._f(a['yen'])} | {P._f(res['costs'][s]['gross'])} "
                 f"| {P._f(a['t'], 2)} | {P._sy(a['sum_mini'])} {tail}")
    L += ["", "- 期間が NP1 と違えば、回数と合計は比べられない（1回の平均だけを比べる）。判定はしない。研究の記録で、投資助言ではありません"]
    return "\n".join(L) + "\n"


def main(argv=None, root=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="mode", required=True)
    c = sub.add_parser("calendar")
    c.add_argument("--out", required=True)
    k = sub.add_parser("check")
    k.add_argument("--signals", required=True)
    k.add_argument("--days")
    k.add_argument("--ea")
    r = sub.add_parser("run")
    r.add_argument("--trades", required=True)
    r.add_argument("--days", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--ea")
    r.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    np1 = N.load_out(os.path.join(HERE, NP1_JSON))
    if a.mode == "calendar":
        rows = calendar_rows(N.tse_days(), E.fetch_ny())
        write_csv(rows, CAL_COLS, a.out)
        print(f"東証の日 {len(rows)}（{rows[0]['date']}〜{rows[-1]['date']}）・B の合図 {sum(r['b_sig'] for r in rows)}"
              f"・月末月初 買い {sum(r['tom_buy'] for r in rows)}・売り {sum(r['tom_sell'] for r in rows)}・指紋 {code_sha()[:12]}")
        return 0
    if a.mode == "check":
        note = (day_note(read_csv(a.days, DAY_COLS)) if a.days else "") + f"（EA の指紋 `{file_sha(a.ea)}`・道具 `{code_sha()[:12]}`）"
        print(render_check(check_counts(read_csv(a.signals, ("date", "strategy")), np1), note))
        return 0
    if os.path.exists(a.out):
        raise SystemExit(f"🚨 {a.out} がもうある＝1回だけ（回し直さない）")
    dates, closes, minutes = load_days(read_csv(a.days, DAY_COLS))
    trades = to_book(read_csv(a.trades, TRADE_COLS), dates)
    res = summarize(trades, dates, closes, minutes)
    import result_audit as RA
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    ctx = RA.Context(kind="trade", one_at_a_time=False, missing_ratio=res["thin"]["days"] / len(dates))
    try:
        aud = RA.gate(audit_rows(trades, dates), ctx, STUDY, root=root, waivers=w)
    except RA.AuditError as e:
        raise SystemExit(f"🚨 {e}（結果は書いていない＝理由を確かめてから --waive で進めるか、EA を直す）")
    text = render_run(res, dates, np1, code_sha(), file_sha(a.ea), aud)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(text)
    with open(os.path.splitext(a.out)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump({"code_sha256": code_sha(), "ea_sha": file_sha(a.ea), "audit_fingerprint": aud["fingerprint"][:12], "days": [dates[0].isoformat(), dates[-1].isoformat(), len(dates)], "result": res},
                  f, ensure_ascii=False, indent=1, default=float)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
