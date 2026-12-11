# -*- coding: utf-8 -*-
"""NR8F NR8 で選んだ日経225 の入口の候補を、登録した日より後の東京の日だけで確かめる・前向きの記録（デモ＝紙の上で数えるだけ）。
2026-12-12 登録・オーナー「他の勝てる入り口のパターンも探してください」→ 確かめ方の問いに「全期間で探し、デモで確かめる」。
PILLAR_PREREG.md「NR8」（前向きの決まりを先に固定）と「NR8F」（腕の中身と道具の指紋）。

決まり（NR8 とまったく同じ数え方）：腕＝NR8 の run が選んだ入口と出口の組（下の ARMS）。前の東証の日の要約・週の最初と最後の東証の日・
前の週の動きから、NR8 の day_entries がその日の入る足と向きを決め、NR5 の exit_all が出口を決める（1日1回まで・14:30 の足まで・
14:59 で手じまう・同じ足で利確と損切りの両方に届いたら損切り・費用 6円／回）。週の最後の東証の日は、前もって分かっている東証の休み
（morning_brief.tse_closed＝economic-events.json の日本市場休場・年末年始）で決める。
- 数えるのは **FWD_START 以降の東京の日**だけ。前の日と前の週の要約を作るために、その前の週の東証の日の動きだけは記録する（取引は数えない）。
- 判定：腕ごとに **200回**目で1回だけ（費用後の平均が片側 p < 0.05÷5）。200回に届かなくても始めて **3年**たったらそこで判定
  （60回より少なければ「回数が足りない」）。**50・100・150回**目に、95％の幅の上の端がマイナスならその腕だけ止める。

⚠️ 決まりは PILLAR_PREREG.md「NR8」「NR8F」と下の定数（＋NR8 の FWD_ の値）に固定。道具の指紋（このファイル＋NR8 の4つ）が登録の文に無ければ数えない。
⚠️ 出力（nikkei-nr8-forward.json / .md）は GitHub 側で生成＝手元から送らない（SYNC禁忌）。積み上げた記録と判定を持つ＝古い版で上書きしない。
研究の記録で、投資助言ではありません。

実行: python nikkei_nr8_forward.py   （Actions の nikkei-nr8-forward.yml から平日に）
"""
import datetime as dt
import hashlib
import json
import lzma
import math
import os
import sys

import numpy as np

import nikkei_entry_search as E
import nikkei_entry_search4 as S
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
STATE, OUT_MD = "nikkei-nr8-forward.json", "nikkei-nr8-forward.md"
CODE_FILES = ("nikkei_nr8_forward.py",) + S.CODE_FILES
FWD_START = "2026-12-14"           # 登録（2026-12-12）の次の東証の日から
# (腕, 入口, 出口)＝NR8 の run（2026-12-12・実行 48892578437・点検の指紋 1b7cdc3d79f5）が選んだ順＝t の大きい順
ARMS = (("A1", "ZFo", "E0"), ("A2", "FFL", "E0"), ("A3", "RN500o", "E5"), ("A4", "ZC21010o", "E1"), ("A5", "RC1000o", "E4"))
BACKTEST = {                       # 腕 → NR8（2021〜2026年・選ぶのに使った数字＝良く見えすぎる）の読むための一行
    "A1": "255回 +45.2円／回（+0.123％・t 2.60・2年ごと +0.173／+0.126／+0.065％）",
    "A2": "299回 +7.5円／回（+0.023％・t 1.40・2年ごと +0.003／+0.034／+0.035％）",
    "A3": "511回 +18.2円／回（+0.036％・t 1.14・2年ごと +0.021／+0.029／+0.049％）",
    "A4": "531回 +5.0円／回（+0.011％・t 1.07・2年ごと +0.003／+0.021／+0.010％）",
    "A5": "598回 +7.6円／回（+0.017％・t 0.73・2年ごと +0.009／+0.026／+0.016％）",
}
COST = E.COST                      # 6円／回（NR1〜NR8 と同じ）
GOAL_N, YEARS, MIN_N = S.FWD_GOAL_N, S.FWD_YEARS, S.FWD_MIN_N
ZJ, CHECKS, ZS = S.FWD_Z, S.FWD_CHECKS, S.FWD_STOP_Z
RETRY_DAYS = 10                    # その日の1分足が取れなければ、この日数までは待って取り直す（過ぎたら「足りない日」）
AHEAD = 21                         # 週の最後の東証の日を決めるのに先まで見る日数（休みは前もって分かっている）
KIND_JA = ("利確", "損切り", "15時")


def titles():
    return {a: f"{S.RULE_JA[r]}・{E.EXIT_JA[e]}（{r}-{e}）" for a, r, e in ARMS}


# ════════════════════ 記録 ════════════════════

def empty_state():
    return {"registered": "NR8F", "kind": "forward", "fwd_start": FWD_START, "unit": "pct", "goal": GOAL_N,
            "arms": {a: f"{r}-{e}" for a, r, e in ARMS}, "titles": titles(), "verdicts": {}, "days": {}, "interim": [], "runs": []}


def load_state(path=STATE):
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
    except FileNotFoundError:
        return empty_state()
    if st.get("fwd_start") != FWD_START or st.get("registered") != "NR8F" or st.get("arms") != {a: f"{r}-{e}" for a, r, e in ARMS}:
        raise SystemExit(f"🚨 {path} の開始日か腕が登録と違う＝上書きしない")
    return st


def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    if code_sha()[:12] not in text:
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わった（数えない）")


# ════════════════════ 日 ════════════════════

def day_bars(d, getter=None):
    """東京の日 d の 9:00〜14:59 の1分足 → (o, h, l, c, v)／None（その日の値が無い）／文字列（取れなかった理由）"""
    if getter is None:
        import gold_bars as G
        getter = lambda day: G.get("BID", day, sym=N.SYM)   # noqa: E731
    body = getter(d)
    if isinstance(body, str):
        return body
    try:
        return N.day_grid(lzma.decompress(body) if body else b"")
    except (lzma.LZMAError, ValueError):
        return "読めないファイル"


def live_bars(g):
    o, h, lo, c, v = g
    return int(((np.asarray(v) > 0) | (np.asarray(h) > np.asarray(lo) + N.EPS)).sum())


def _closed(closed):
    if closed is None:
        import morning_brief as MB
        closed = MB.tse_closed
    return closed


def tse_days(first, last, closed=None):
    closed = _closed(closed)
    d, out = first, []
    while d <= last:
        if not closed(d):
            out.append(d)
        d += dt.timedelta(1)
    return out


def first_day(closed=None):
    """FWD_START の前の東証の日がある ISO の週のうち、いちばん古い東証の日（ここから動きを記録する＝前の日と前の週の要約に要る）"""
    closed = _closed(closed)
    d = dt.date.fromisoformat(FWD_START) - dt.timedelta(1)
    while closed(d):
        d -= dt.timedelta(1)
    wk, first = d.isocalendar()[:2], d
    while (d - dt.timedelta(1)).isocalendar()[:2] == wk:
        d -= dt.timedelta(1)
        if not closed(d):
            first = d
    return first


def ready_until(now_utc):
    """Dukascopy の1日の1分足（UTC の日）が締まって1時間たった、いちばん新しい東京の日"""
    return (now_utc - dt.timedelta(hours=1)).date() - dt.timedelta(days=1)


def end_day():
    s = dt.date.fromisoformat(FWD_START)
    try:
        return s.replace(year=s.year + YEARS)
    except ValueError:                             # 2月29日
        return s.replace(year=s.year + YEARS, day=28)


def context(st, tse, i, wf):
    """tse[i] の日の材料（記録した前の日々の要約だけから・NR8 の contexts と同じ形）"""
    d = tse[i]
    stat = lambda q: (st["days"].get(q.isoformat()) or {}).get("stats")   # noqa: E731
    prev = stat(tse[i - 1]) if i >= 1 else None
    fow, low = wf.get(d, (False, False))
    f0 = l0 = None
    if fow and i >= 1:
        pw = tse[i - 1].isocalendar()[:2]
        days = [q for q in tse[:i] if q.isocalendar()[:2] == pw]
        f0, l0 = stat(days[0]), stat(days[-1])
    return S.context_of(prev, f0, l0, fow, low)


def add_days(st, now_utc, getter=None, closed=None, log=print):
    """first_day からの東証の日のうち、まだ記録していない日を古い順に足す。その日の1分足がまだ無ければそこで止める
    （RETRY_DAYS を過ぎたら「足りない日」＝要約は無し・その日は数えない）→ 足した日"""
    closed = _closed(closed)
    last = ready_until(now_utc)
    tse = tse_days(first_day(closed), last + dt.timedelta(AHEAD), closed)
    wf = S.week_flags(tse)
    added = []
    for i, d in enumerate(tse):
        key_d = d.isoformat()
        if d > last:
            break
        if key_d in st["days"]:
            continue
        if done(st):
            break
        pre = key_d < FWD_START
        if not pre and d >= end_day():
            time_up(st, key_d)
            if done(st):
                break
        g = day_bars(d, getter)
        rec = {"stats": None, "live": 0, "trades": {}}
        if pre:
            rec["pre"] = True
        if isinstance(g, str) or g is None or live_bars(g) < N.MIN_LIVE:
            why = g if isinstance(g, str) else ("値が無い" if g is None else f"動いた足 {live_bars(g)} 本")
            if (last - d).days <= RETRY_DAYS:
                log(f"⏸ {key_d}：1分足を待つ（{why}）")
                break
            rec["missing"] = why
            if g is not None and not isinstance(g, str):
                rec["live"] = live_bars(g)
        else:
            o, h, lo, c, v = g
            stats = S.day_stats(o, h, lo, c, v)
            rec.update(stats={k: (None if x is None else float(x)) for k, x in stats.items()}, live=live_bars(g))   # 丸めない（JSON は float をそのまま戻せる）
            if not pre:
                x = context(st, tse, i, wf)
                rec["ctx"] = {"prev": bool(x["prev"]), "fow": x["fow"], "low": x["low"], "wk": x["wk"]}
                ent = S.day_entries(o, h, lo, c, v, x)
                for a, r, e in ARMS:
                    if a in st["verdicts"] or r not in ent:
                        continue
                    j, s = ent[r]
                    xx, p, kind = E.exit_all(o, h, lo, c, j, s)[[q[0] for q in E.EXITS].index(e)]
                    rec["trades"][a] = {"j": int(j), "side": int(s), "e": round(float(o[j]), 3), "x": int(xx), "p": round(float(p), 3),
                                        "kind": int(kind)}
        st["days"][key_d] = rec
        if not pre:
            after_day(st, key_d, list(rec["trades"]))
        added.append(key_d)
    return added


# ════════════════════ 数える・判定 ════════════════════

def values(st, arm):
    """数えた順に（日付, 費用後の損益率, 費用後の円, 取引）"""
    out = []
    for d in sorted(st["days"]):
        t = st["days"][d]["trades"].get(arm)
        if t and d >= FWD_START:
            out.append((d, (t["p"] - COST) / t["e"], t["p"] - COST, t))
    return out


def measure(st, arm, cost_add=0.0):
    vals = values(st, arm)
    pc = np.array([v - cost_add / t["e"] for _, v, _, t in vals])
    yen = np.array([y - cost_add for _, _, y, _ in vals])
    n = len(pc)
    out = {"n": n, "mean": float(pc.mean()) if n else None, "yen": float(yen.mean()) if n else None, "se": None, "t": None,
           "win": float(np.mean(yen > 0)) if n else None}
    if n >= 2:
        se = float(pc.std(ddof=1)) / math.sqrt(n)
        out.update(se=se, t=(out["mean"] / se) if se > 0 else 0.0)
    return out


def judge(m, day, why=None):
    """→ 判定。why＝"interim"（途中の見張り）／"time"（3年）／None（200回）"""
    se = m["se"]
    base = {"decided_on": day, "n": m["n"], "mean": m["mean"], "yen": m["yen"], "t": m["t"],
            "lo": None if se is None else m["mean"] - ZJ * se, "hi": None if se is None else m["mean"] + ZJ * se,
            "p": None if m["t"] is None else 0.5 * math.erfc(m["t"] / math.sqrt(2))}
    if why == "interim":
        return dict(base, status="stop", reason=f"✕ 途中の見張り（{m['n']}回）で95％の幅の上の端がマイナス＝はっきりマイナス")
    if why == "time" and m["n"] < MIN_N:
        return dict(base, status="stop", reason=f"✕ 回数が足りない（始めて{YEARS}年で {m['n']}回＜{MIN_N}回）")
    if m["t"] is not None and m["t"] > ZJ:
        return dict(base, status="plus", reason=f"✅ 前向きでも費用後プラス（片側 p < 0.05÷{S.FWD_ARMS}）")
    if m["mean"] is not None and m["mean"] <= 0:
        return dict(base, status="stop", reason="✕ 費用後マイナス")
    return dict(base, status="stop", reason=f"✕ 偶然と区別できない（片側 p ≥ 0.05÷{S.FWD_ARMS}）")


def after_day(st, day, traded):
    """取引があった腕だけ：200回なら判定・50／100／150回なら見張り（はっきりマイナスならその腕だけ止める）"""
    for a, _, _ in ARMS:
        if a not in traded or a in st["verdicts"]:
            continue
        m = measure(st, a)
        if m["n"] >= GOAL_N:
            st["verdicts"][a] = judge(m, day)
        elif m["n"] in CHECKS:
            hi = None if m["se"] is None else m["mean"] + ZS * m["se"]
            st["interim"].append({"day": day, "arm": a, "n": m["n"], "mean": m["mean"], "hi": hi})
            if hi is not None and hi < 0:
                st["verdicts"][a] = judge(m, day, "interim")


def time_up(st, day):
    """始めて3年たった日：まだ判定していない腕をそこまでの回数で1回だけ判定"""
    for a, _, _ in ARMS:
        if a not in st["verdicts"]:
            st["verdicts"][a] = judge(measure(st, a), day, "time")


def done(st):
    return bool(ARMS) and all(a in st["verdicts"] for a, _, _ in ARMS)


# ════════════════════ 出力 ════════════════════

def _p(x, d=3):
    return "—" if x is None else f"{x * 100:+.{d}f}％"


def _y(x, d=1):
    return "—" if x is None else f"{x:+.{d}f}円"


def render_md(st, now):
    days = sorted(d for d in st["days"] if d >= FWD_START)
    miss = [d for d in days if st["days"][d].get("missing")]
    L = ["# NR8F 日経225 の入口の候補（NR8 で選んだ5つ）・前向きの記録（デモ）", "",
         f"更新: {now}（GitHub Actions）。事前登録＝`{PREREG}`「NR8」「NR8F」（道具の指紋 `{code_sha()[:12]}`）。",
         f"数えるのは **{FWD_START} 以降の東京の日**だけ（一度数えた日は数え直さない）。値段は Dukascopy の日経225 の CFD の1分足（売値）。"
         "**紙の上で数えるだけ＝実際の注文ではない**。", "",
         f"- 数えた東京の日：{len(days)}日（1分足が足りず数えなかった日 {len(miss)}）",
         f"- 判定：腕ごとに **{GOAL_N}回で1回だけ**（費用後の平均が片側 p < 0.05÷{S.FWD_ARMS}）。{GOAL_N}回に届かなくても {end_day().isoformat()} に判定"
         f"（{MIN_N}回より少なければ「回数が足りない」）。{'・'.join(str(c) for c in CHECKS)}回では、はっきりマイナス（95％の幅の上の端 < 0）のときだけ止める", "",
         "| 腕 | 入口と出口 | 回数 | 費用後（円／回） | 費用後（％） | t | 勝ち | 判定まで | 状態 |", "|---|---|---:|---:|---:|---:|---:|---|---|"]
    for a, r, e in ARMS:
        m, vd = measure(st, a), st["verdicts"].get(a)
        state = ("✅ 前向きでもプラス" if vd["status"] == "plus" else "⏹ ストップ") if vd else "観察中"
        win = "—" if m["win"] is None else f"{m['win'] * 100:.0f}%"
        tt = "—" if m["t"] is None else f"{m['t']:+.2f}"
        L.append(f"| {a} | {st['titles'].get(a, r + '-' + e)} | {m['n']} | {_y(m['yen'])} | {_p(m['mean'])} | {tt} | {win} | {m['n']}/{GOAL_N}回 | {state} |")
    L += ["", "## 読むための欄（判定しない）", ""]
    for a, r, e in ARMS:
        c0, c11 = measure(st, a, -COST), measure(st, a, 5.0)
        L.append(f"- {a}：費用0円 {_y(c0['yen'])}／回・費用11円 {_y(c11['yen'])}／回・NR8（選ぶのに使った数字）{BACKTEST.get(a, '—')}")
        vd = st["verdicts"].get(a)
        if vd:
            L.append(f"  - **判定**（{vd['decided_on']}）：{vd['reason']}・{vd['n']}回・費用後 {_y(vd['yen'])}（{_p(vd['mean'])}・"
                     f"{_p(vd['lo'])}〜{_p(vd['hi'])}）")
    if st.get("interim"):
        L.append("- 途中の見張り：" + "／".join(f"{x['arm']} {x['n']}回 {_p(x['mean'])}（{x['day']}）" for x in st["interim"]))
    L += ["", "## 取引の記録（新しい順・最大40件）", "",
          "| 東京の日 | 腕 | 入り | 入った値 | 出口 | 出た足 | 損益（費用後・円） |", "|---|---|---|---:|---|---|---:|"]
    rows = [(d, a, st["days"][d]["trades"][a]) for d in days for a, _, _ in ARMS if a in st["days"][d]["trades"]]
    for d, a, t in list(reversed(rows))[:40]:
        L.append(f"| {d} | {a} | {E.hm(t['j'])} {'買い' if t['side'] > 0 else '売り'} | {t['e']:,.0f} | {KIND_JA[t['kind']]} | "
                 f"{E.hm(t['x'])} | {t['p'] - COST:+.1f} |")
    if not rows:
        L.append("| — | — | — | — | — | — | まだ取引が無い |")
    if miss:
        L += ["", "- 1分足が足りず数えなかった日（その日は要約が無い＝次の日の「前の日」にも使わない）："
              + "・".join(f"{d}（{st['days'][d]['missing']}）" for d in miss)]
    L += ["", "- 値段は CFD の売値で、大阪の先物の約定ではない。1分の中の順は分からない（同じ足で利確と損切りの両方に届いたら損切り）",
          "- 1日に1回まで（腕ごと）。どの腕も 14:59 の終値までに手じまう。腕どうしは同じ日に入ることがあり、独立ではない",
          "- NR8 の数字は 444通りから選ぶのに使った数字で、良く見えすぎる。判定はこの前向きの数字だけ", "", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def finalize(st):
    st["progress"] = {a: measure(st, a)["n"] for a, _, _ in ARMS}
    return st


def main(argv=None, now_utc=None, getter=None, closed=None, state=STATE, out_md=OUT_MD, root=None):
    check_registered(os.path.join(root or HERE, PREREG))
    if not ARMS:
        raise SystemExit("🚨 腕（ARMS）がまだ無い＝NR8 の run のあとで登録する")
    st = load_state(state)
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    if not done(st):
        added = add_days(st, now_utc, getter, closed)
        st["runs"] = (st.get("runs") or [])[-30:] + [{"at": now_utc.isoformat(timespec="minutes"), "added": added}]
        print(f"足した日：{added or 'なし'}")
    finalize(st)
    with open(state, "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=0)
        fh.write("\n")
    jst = now_utc.astimezone(dt.timezone(dt.timedelta(hours=9)))
    md = render_md(st, jst.strftime("%Y-%m-%dT%H:%M+09:00"))
    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
