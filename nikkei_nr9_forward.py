# -*- coding: utf-8 -*-
"""NR9F NR9 で選んだ日経225 の「その日の引けに入り、次の東証の日に出る（1晩だけ持つ）」入口の候補を、
登録した日より後の東京の日だけで確かめる・前向きの記録（デモ＝紙の上で数えるだけ）。
2026-12-12 登録・オーナー「その他にもシステムトレードは入り口が多いほど有利だと思うのでさらに勝てる入り口のパターンを探してください」。
PILLAR_PREREG.md「NR9」（前向きの決まりを先に固定）と「NR9F」（腕の中身と道具の指紋）。

決まり（NR9 とまったく同じ数え方）：腕＝NR9 の run が選んだ入口と出口の組（下の ARMS）。その日の要約と前の東証の日の要約から、
NR9 の day_entries がその日に入るかと向きを決め、entry_price が入る値（14:59 の終値）を決める。**次の東証の日が次の暦の日のときだけ**
（金曜と、次の日が休みの日は持たない）。次の東証の日の1分足が来たら、NR9 の night_exits が出口を決める（費用 14円／回）。
次の東証の日が「足りない日」なら、その晩の取引は数えない（NR9 と同じ）。東証の休みは morning_brief.tse_closed（economic-events.json の
日本市場休場・年末年始）で前もって決める。
- 数えるのは **FWD_START 以降の東京の日に入る取引**だけ。前の東証の日の要約（窓に要る）を作るため、その前の東証の日だけは要約を記録する。
- 判定：腕ごとに **200回**目で1回だけ（費用後の平均が片側 p < 0.05÷5）。200回に届かなくても始めて **3年**たったらそこで判定
  （60回より少なければ「回数が足りない」）。**50・100・150回**目に、95％の幅の上の端がマイナスならその腕だけ止める。

⚠️ 決まりは PILLAR_PREREG.md「NR9」「NR9F」と下の定数（＋NR9 の FWD_ の値）に固定。道具の指紋（このファイル＋NR9 の5つ）が登録の文に無ければ数えない。
⚠️ 出力（nikkei-nr9-forward.json / .md）は GitHub 側で生成＝手元から送らない（SYNC禁忌）。積み上げた記録と判定を持つ＝古い版で上書きしない。
研究の記録で、投資助言ではありません。

実行: python nikkei_nr9_forward.py   （Actions の nikkei-nr9-forward.yml から平日に）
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
import nikkei_entry_search4 as S4
import nikkei_entry_search5 as S
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
STATE, OUT_MD = "nikkei-nr9-forward.json", "nikkei-nr9-forward.md"
CODE_FILES = ("nikkei_nr9_forward.py",) + S.CODE_FILES
FWD_START = "2026-12-14"           # 登録（2026-12-12）の次の東証の日の引けに入る晩から
# (腕, 入口, 出口)＝NR9 の run（2026-12-12・実行 48901603161・点検の指紋 3332fc1a3ae8）が選んだ順＝t の大きい順
ARMS = (("A1", "W1L", "X0"), ("A2", "G05a", "X0"), ("A3", "G00a", "X0"), ("A4", "D05da", "X1"), ("A5", "D10ba", "X1"))
BACKTEST = {                       # 腕 → NR9（2021〜2026年・選ぶのに使った数字＝良く見えすぎる）の読むための一行
    "A1": "248回 +86.8円／回（+0.233％・t 3.64・2年ごと +0.153／+0.234／+0.323％・いちばん悪い1回 −2.21％）",
    "A2": "603回 +52.7円／回（+0.125％・t 2.53・2年ごと +0.075／+0.073／+0.214％・いちばん悪い1回 −4.05％）",
    "A3": "1061回 +22.9円／回（+0.062％・t 1.79・2年ごと +0.066／+0.031／+0.089％・いちばん悪い1回 −4.69％）",
    "A4": "271回 +42.1円／回（+0.142％・t 1.50・2年ごと +0.143／+0.199／+0.093％・いちばん悪い1回 −5.95％）",
    "A5": "233回 +60.1円／回（+0.164％・t 1.49・2年ごと +0.157／+0.138／+0.188％・いちばん悪い1回 −5.95％）",
}
COST = S.COST                      # 14円／回（売り買いの差の見込み 12円＋1晩の金利の見込み 2円＝NR9 と同じ）
GOAL_N, YEARS, MIN_N = S.FWD_GOAL_N, S.FWD_YEARS, S.FWD_MIN_N
ZJ, CHECKS, ZS = S.FWD_Z, S.FWD_CHECKS, S.FWD_STOP_Z
RETRY_DAYS = 10                    # その日の1分足が取れなければ、この日数までは待って取り直す（過ぎたら「足りない日」）
EXIT_IDX = {x[0]: k for k, x in enumerate(S.EXITS)}
KIND_JA = {N.SL_K: "損切り", N.END_K: "時刻"}


def titles():
    return {a: f"{S.RULE_JA[r]}・{S.EXIT_JA[e]}（{r}-{e}）" for a, r, e in ARMS}


# ════════════════════ 記録 ════════════════════

def empty_state():
    return {"registered": "NR9F", "kind": "forward", "fwd_start": FWD_START, "unit": "pct", "goal": GOAL_N,
            "arms": {a: f"{r}-{e}" for a, r, e in ARMS}, "titles": titles(), "verdicts": {}, "days": {}, "interim": [], "runs": []}


def load_state(path=STATE):
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
    except FileNotFoundError:
        return empty_state()
    if st.get("fwd_start") != FWD_START or st.get("registered") != "NR9F" or st.get("arms") != {a: f"{r}-{e}" for a, r, e in ARMS}:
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
    """FWD_START の前の東証の日（ここから要約を記録する＝FWD_START の日の窓に要る）"""
    closed = _closed(closed)
    d = dt.date.fromisoformat(FWD_START) - dt.timedelta(1)
    while closed(d):
        d -= dt.timedelta(1)
    return d


def ready_until(now_utc):
    """Dukascopy の1日の1分足（UTC の日）が締まって1時間たった、いちばん新しい東京の日"""
    return (now_utc - dt.timedelta(hours=1)).date() - dt.timedelta(days=1)


def end_day():
    s = dt.date.fromisoformat(FWD_START)
    try:
        return s.replace(year=s.year + YEARS)
    except ValueError:                             # 2月29日
        return s.replace(year=s.year + YEARS, day=28)


def settle(st, prev_key, g, key_d):
    """前の東証の日に入った取引（pending）を、この日の1分足 g で出す → 出した腕。g が None なら「次の日が足りない」＝数えない"""
    prev = st["days"].get(prev_key) if prev_key else None
    if not prev or not prev.get("pending"):
        return []
    pend, out = prev.pop("pending"), []
    if g is None:
        prev["dropped"] = {"why": "next_missing", "arms": sorted(pend)}
        return []
    o, h, lo, c, v = g
    for a, r, e in ARMS:
        q = pend.get(a)
        if q is None or a in st["verdicts"]:
            continue
        xx, p, kind = S.night_exits(o, h, lo, c, v, q["e"], q["side"])[EXIT_IDX[e]]
        prev["trades"][a] = {"side": int(q["side"]), "tc": q["tc"], "e": round(float(q["e"]), 3), "out": key_d, "x": int(xx),
                             "p": round(float(p), 3), "kind": int(kind)}
        out.append(a)
    return out


def add_days(st, now_utc, getter=None, closed=None, log=print):
    """first_day からの東証の日のうち、まだ記録していない日を古い順に足す。その日の1分足がまだ無ければそこで止める
    （RETRY_DAYS を過ぎたら「足りない日」＝要約は無し・前の晩の取引は数えない・その日は入らない）→ 足した日"""
    closed = _closed(closed)
    last = ready_until(now_utc)
    tse = tse_days(first_day(closed), last, closed)
    added = []
    for i, d in enumerate(tse):
        key_d = d.isoformat()
        if key_d in st["days"]:
            continue
        if done(st):
            break
        pre = key_d < FWD_START
        g = day_bars(d, getter)
        rec = {"stats": None, "live": 0, "trades": {}}
        if pre:
            rec["pre"] = True
        ok = not (isinstance(g, str) or g is None or live_bars(g) < N.MIN_LIVE)
        if not ok:
            why = g if isinstance(g, str) else ("値が無い" if g is None else f"動いた足 {live_bars(g)} 本")
            if (last - d).days <= RETRY_DAYS:
                log(f"⏸ {key_d}：1分足を待つ（{why}）")
                break
            rec["missing"] = why
            if g is not None and not isinstance(g, str):
                rec["live"] = live_bars(g)
        prev_key = tse[i - 1].isoformat() if i >= 1 else None
        settled = settle(st, prev_key, g if ok else None, key_d)
        stats = None
        if ok:
            o, h, lo, c, v = g
            stats = S4.day_stats(o, h, lo, c, v)
            rec["live"] = live_bars(g)
            if stats is not None:
                rec["stats"] = {k: (None if x is None else float(x)) for k, x in stats.items()}   # 丸めない（JSON は float をそのまま戻せる）
        st["days"][key_d] = rec
        added.append(key_d)
        if settled:
            after_day(st, key_d, settled)
        if pre:
            continue
        if d >= end_day():
            time_up(st, key_d)
            continue
        nxt = d + dt.timedelta(1)
        rec["night"] = "" if not closed(nxt) else ("weekend" if d.weekday() == 4 else "holiday")
        if stats is None or rec["night"]:
            continue
        prev = (st["days"].get(prev_key) or {}).get("stats") if prev_key else None
        ent = S.day_entries(stats, prev, d)
        rec["ctx"] = {"prev": prev is not None}
        pend = {}
        for a, r, e in ARMS:
            if a in st["verdicts"] or r not in ent:
                continue
            s, tc = ent[r]
            ep = S.entry_price(o, h, lo, c, v, tc)
            if ep is not None:
                pend[a] = {"side": int(s), "tc": tc, "e": float(ep)}
        if pend:
            rec["pending"] = pend
    return added


# ════════════════════ 数える・判定 ════════════════════

def values(st, arm):
    """入った日の順に（日付, 費用後の損益率, 費用後の円, 取引）"""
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
           "win": float(np.mean(yen > 0)) if n else None, "worst": float(pc.min()) if n else None}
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
    """取引が出た腕だけ：200回なら判定・50／100／150回なら見張り（はっきりマイナスならその腕だけ止める）"""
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
    """始めて3年たった日（その前の晩の取引を出したあと）：まだ判定していない腕をそこまでの回数で1回だけ判定"""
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
    drop = [d for d in days if st["days"][d].get("dropped")]
    held = [d for d in days if st["days"][d].get("pending")]
    L = ["# NR9F 日経225 の1晩だけ持つ入口の候補（NR9 で選んだ5つ）・前向きの記録（デモ）", "",
         f"更新: {now}（GitHub Actions）。事前登録＝`{PREREG}`「NR9」「NR9F」（道具の指紋 `{code_sha()[:12]}`）。",
         f"数えるのは **{FWD_START} 以降の東京の日の引けに入る取引**だけ（一度数えた日は数え直さない）。値段は Dukascopy の日経225 の CFD の1分足（売値）。"
         "**紙の上で数えるだけ＝実際の注文ではない**。**金曜と、次の日が休みの日は持たない**。", "",
         f"- 記録した東京の日：{len(days)}日（1分足が足りず数えなかった日 {len(miss)}・次の日が足りず数えなかった晩 {len(drop)}・"
         f"次の日の1分足を待っている晩 {len(held)}）",
         f"- 判定：腕ごとに **{GOAL_N}回で1回だけ**（費用 {COST:.0f}円／回のあとの平均が片側 p < 0.05÷{S.FWD_ARMS}）。{GOAL_N}回に届かなくても "
         f"{end_day().isoformat()} に判定（{MIN_N}回より少なければ「回数が足りない」）。{'・'.join(str(c) for c in CHECKS)}回では、"
         "はっきりマイナス（95％の幅の上の端 < 0）のときだけ止める", "",
         "| 腕 | 入口と出口 | 回数 | 費用後（円／回） | 費用後（％） | t | 勝ち | いちばん悪い1回 | 判定まで | 状態 |",
         "|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for a, r, e in ARMS:
        m, vd = measure(st, a), st["verdicts"].get(a)
        state = ("✅ 前向きでもプラス" if vd["status"] == "plus" else "⏹ ストップ") if vd else "観察中"
        win = "—" if m["win"] is None else f"{m['win'] * 100:.0f}%"
        tt = "—" if m["t"] is None else f"{m['t']:+.2f}"
        L.append(f"| {a} | {st['titles'].get(a, r + '-' + e)} | {m['n']} | {_y(m['yen'])} | {_p(m['mean'])} | {tt} | {win} | "
                 f"{_p(m['worst'], 2)} | {m['n']}/{GOAL_N}回 | {state} |")
    L += ["", "## 読むための欄（判定しない）", ""]
    for a, r, e in ARMS:
        c0, c20 = measure(st, a, -COST), measure(st, a, 6.0)
        L.append(f"- {a}：費用0円 {_y(c0['yen'])}／回・費用20円 {_y(c20['yen'])}／回・NR9（選ぶのに使った数字）{BACKTEST.get(a, '—')}")
        vd = st["verdicts"].get(a)
        if vd:
            L.append(f"  - **判定**（{vd['decided_on']}）：{vd['reason']}・{vd['n']}回・費用後 {_y(vd['yen'])}（{_p(vd['mean'])}・"
                     f"{_p(vd['lo'])}〜{_p(vd['hi'])}）")
    if st.get("interim"):
        L.append("- 途中の見張り：" + "／".join(f"{x['arm']} {x['n']}回 {_p(x['mean'])}（{x['day']}）" for x in st["interim"]))
    L += ["", "## 取引の記録（新しい順・最大40件）", "",
          "| 入った日 | 腕 | 入り | 入った値 | 出た日 | 出口 | 出た時刻 | 損益（費用後・円） |", "|---|---|---|---:|---|---|---|---:|"]
    rows = [(d, a, st["days"][d]["trades"][a]) for d in days for a, _, _ in ARMS if a in st["days"][d]["trades"]]
    for d, a, t in list(reversed(rows))[:40]:
        L.append(f"| {d} | {a} | {S.TIME_JA.get(t['tc'], t['tc'])} {'買い' if t['side'] > 0 else '売り'} | {t['e']:,.0f} | {t['out']} | "
                 f"{KIND_JA.get(t['kind'], '—')} | {E.hm(t['x'])} | {t['p'] - COST:+.1f} |")
    if not rows:
        L.append("| — | — | — | — | — | — | — | まだ取引が無い |")
    if held:
        L += ["", "- 次の日の1分足を待っている晩：" + "・".join(f"{d}（{'・'.join(sorted(st['days'][d]['pending']))}）" for d in held)]
    if miss:
        L += ["", "- 1分足が足りず数えなかった日（その日は入らない・前の晩の取引も数えない・次の日の「前の日」にも使わない）："
              + "・".join(f"{d}（{st['days'][d]['missing']}）" for d in miss)]
    L += ["", "- 値段は CFD の売値で、大阪の先物の約定ではない。夜の間（15:00〜翌 8:59）の値は無い＝夜の損切りは置けない（出る時刻まで何％でも動きうる）",
          "- 1晩に1回まで（腕ごと）。腕どうしは同じ晩に入ることがあり、独立ではない",
          "- NR9 の数字は 210通りから選ぶのに使った数字で、良く見えすぎる。判定はこの前向きの数字だけ", "", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def finalize(st):
    st["progress"] = {a: measure(st, a)["n"] for a, _, _ in ARMS}
    return st


def main(argv=None, now_utc=None, getter=None, closed=None, state=STATE, out_md=OUT_MD, root=None):
    check_registered(os.path.join(root or HERE, PREREG))
    if not ARMS:
        raise SystemExit("🚨 腕（ARMS）がまだ無い＝NR9 の run のあとで登録する")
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
