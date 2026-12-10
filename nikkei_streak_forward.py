# -*- coding: utf-8 -*-
"""NR6F 前の3日とも東京時間が上げたら、次の日の 9:00 に日経225を売る・前向きの記録（デモ＝紙の上で数えるだけ）。
2026-12-10 登録・オーナー「デモで記録してください」（NR6 の ✅ PS3ua-E5 を、使う前にこれからの日で確かめる）。PILLAR_PREREG.md「NR6F」。

決まり（NR6 の PS3ua-E5 とまったく同じ）：前の3つの東証の日がそろって「東京時間に上げ」（その日の 9:00 の足の始値 → 14:59 の足の終値が
0 より大きい・3日とも動いた足が300本以上の日）なら、次の東証の日に、最初に値が動いた足（14:30 まで）の始値で売る。損切りは入った値の 0.5％だけ
（利確なし）・届かなければ 14:59 の終値で手じまう・同じ足で届いたら損切りの値（その足が損切りより悪い所で始まったら始値）・費用 6円／回。
入口は NR6 の day_entries、出口は NR5 の exit_all をそのまま呼ぶ＝過去の検証と同じ数字になる（テストで NR6 の simulate と比べる）。
- 数えるのは **2026-12-11 以降の東京の日**だけ。合図を決めるために、その前の3つの東証の日（12/8〜12/10）の動きだけは記録する（取引は数えない）。
- 判定：**50回で1回だけ**（95％の幅の下の端 > 0・費用後の平均が円でもプラス・前半も後半もプラス）。25回では、95％の幅の上の端が0より下
  （はっきりマイナス）のときだけ止める＝粘り強く数える。

⚠️ 決まりは PILLAR_PREREG.md「NR6F」と下の定数に固定。道具の指紋（このファイル＋NR6 の4つ）が登録の文に無ければ数えない。途中の数字を見て動かさない。
⚠️ 出力（nikkei-streak-forward.json / .md）は GitHub 側で生成＝手元から送らない（SYNC禁忌）。積み上げた記録と判定を持つ＝古い版で上書きしない。
研究の記録で、投資助言ではありません。

実行: python nikkei_streak_forward.py   （Actions の nikkei-streak-forward.yml から平日に）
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
import nikkei_entry_search2 as S
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
STATE, OUT_MD = "nikkei-streak-forward.json", "nikkei-streak-forward.md"
CODE_FILES = ("nikkei_streak_forward.py",) + S.CODE_FILES
FWD_START = "2026-12-11"           # 登録（2026-12-10）の次の東京の日から
HIST = 3                           # 合図を決めるのに要る前の東証の日の数（その前の日の動きだけ記録・取引は数えない）
ARM, RULE, EXIT = "S", "PS3ua", "E5"
EXIT_I = [e[0] for e in E.EXITS].index(EXIT)
COST = E.COST                      # 6円／回（NR1〜NR6 と同じ）
GOAL_N = 50                        # 50回で1回だけ判定
CHECKS = (25,)                     # 途中の見張り（はっきりマイナスのときだけ止める）
Z = 1.959964                       # 片側 0.025（＝95％の幅の下の端）
RETRY_DAYS = 10                    # その日の1分足が取れなければ、この日数までは待って取り直す（過ぎたら「足りない日」）
TITLES = {ARM: "前の3日とも東京時間（9:00→14:59）が上げたら、次の日の 9:00 に日経225 を売る（損切り 0.5％だけ・利確なし・14:59 で手じまう・費用 6円／回）"}
NAME_JA = "3日続けて上げた翌朝に売り"
BACKTEST = "NR6：2021〜24年 104回 +33.3円／回・2025〜26年 38回 +199.4円／回（+0.381％・98％の幅 +0.041〜+0.721％）"
KIND_JA = ("利確", "損切り", "15時")


# ════════════════════ 記録 ════════════════════

def empty_state():
    return {"registered": "NR6F", "kind": "forward", "fwd_start": FWD_START, "unit": "pct", "goal": GOAL_N,
            "titles": dict(TITLES), "verdicts": {}, "days": {}, "interim": [], "runs": []}


def load_state(path=STATE):
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
    except FileNotFoundError:
        return empty_state()
    if st.get("fwd_start") != FWD_START or st.get("registered") != "NR6F":
        raise SystemExit(f"🚨 {path} の開始日が登録と違う＝上書きしない")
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


def tse_days(first, last, closed=None):
    if closed is None:
        import morning_brief as MB
        closed = MB.tse_closed
    d, out = first, []
    while d <= last:
        if not closed(d):
            out.append(d)
        d += dt.timedelta(1)
    return out


def first_day(closed=None):
    """FWD_START の前の HIST 個の東証の日のうち、いちばん古い日（ここから動きを記録する）"""
    if closed is None:
        import morning_brief as MB
        closed = MB.tse_closed
    d, n = dt.date.fromisoformat(FWD_START), 0
    while n < HIST:
        d -= dt.timedelta(1)
        if not closed(d):
            n += 1
    return d


def ready_until(now_utc):
    """Dukascopy の1日の1分足（UTC の日）が締まって1時間たった、いちばん新しい東京の日"""
    return (now_utc - dt.timedelta(hours=1)).date() - dt.timedelta(days=1)


def streak(moves):
    """前の日々の動き → +1（そろって上げ）／−1（そろって下げ）／0（そろわない）／None（どれかの日が数える日でない）＝NR6 の contexts と同じ"""
    if len(moves) < HIST or any(m is None for m in moves):
        return None
    ss = {int(np.sign(m)) for m in moves}
    return ss.pop() if len(ss) == 1 else 0


def trade_of(g, st3):
    """1日の1分足と前の3日のそろい → 取引（NR6 の day_entries・NR5 の exit_all をそのまま使う）か None"""
    o, h, lo, c, v = g
    ent = S.day_entries(o, h, lo, c, v, {"cal": {}, "mkt": {}, f"streak{HIST}": st3})
    if RULE not in ent:
        return None
    j, s = ent[RULE]
    x, p, kind = E.exit_all(o, h, lo, c, j, s)[EXIT_I]
    return {"j": j, "side": s, "e": round(float(o[j]), 3), "x": x, "p": round(float(p), 3), "kind": kind}


def add_days(st, days, now_utc, getter=None, log=print):
    """days（first_day からの東証の日の並び）のうち、まだ記録していない日を古い順に足す。その日の1分足がまだ無ければそこで止める
    （RETRY_DAYS を過ぎたら「足りない日」＝動きは無し・その日は数えない）→ 足した日"""
    last = ready_until(now_utc)
    added = []
    for i, d in enumerate(days):
        key_d = d.isoformat()
        if d > last or key_d in st["days"]:
            continue
        if done(st):
            break
        pre = key_d < FWD_START
        prev = [days[k].isoformat() for k in range(max(0, i - HIST), i)]
        st3 = None if pre else streak([(st["days"].get(p) or {}).get("move") for p in prev])
        rec = {"move": None, "live": 0, "trades": {}}
        if pre:
            rec["pre"] = True
        if st3 == 1:
            rec["signal"] = True
        g = day_bars(d, getter)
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
            rec.update(move=round(float(c[-1] / o[0] - 1), 8), live=live_bars(g))
            if not pre and st3 is not None:
                t = trade_of(g, st3)
                if t:
                    t["prev"] = prev
                    rec["trades"][ARM] = t
        st["days"][key_d] = rec
        if not pre:
            after_day(st, key_d, list(rec["trades"]))
        added.append(key_d)
    return added


# ════════════════════ 数える・判定 ════════════════════

def values(st):
    """数えた順に（日付, 費用後の損益率, 費用後の円, 取引）"""
    out = []
    for d in sorted(st["days"]):
        t = st["days"][d]["trades"].get(ARM)
        if t and d >= FWD_START:
            out.append((d, (t["p"] - COST) / t["e"], t["p"] - COST, t))
    return out


def measure(st, cost_add=0.0):
    vals = values(st)
    pc = np.array([v - cost_add / t["e"] for _, v, _, t in vals])
    yen = np.array([y - cost_add for _, _, y, _ in vals])
    n = len(pc)
    out = {"n": n, "mean": float(pc.mean()) if n else None, "yen": float(yen.mean()) if n else None, "lo": None, "hi": None,
           "early": None, "late": None, "win": float(np.mean(yen > 0)) if n else None}
    if n >= 2:
        se = float(pc.std(ddof=1)) / math.sqrt(n)
        half = n // 2
        out.update(lo=out["mean"] - Z * se, hi=out["mean"] + Z * se, early=float(pc[:half].mean()), late=float(pc[half:].mean()))
    return out


def judge(m, day, interim=False):
    base = {"decided_on": day, "n": m["n"], "mean": m["mean"], "lo": m["lo"], "hi": m["hi"], "yen": m["yen"],
            "early": m["early"], "late": m["late"]}
    if interim:
        return dict(base, status="stop", reason=f"途中の見張り（{m['n']}回）で95％の幅の上の端が0より下＝はっきりマイナス")
    ok = (m["lo"] is not None and m["lo"] > 0 and (m["yen"] or 0) > 0 and (m["early"] or 0) > 0 and (m["late"] or 0) > 0)
    return dict(base, status="plus" if ok else "stop",
                reason="前向きでも費用後プラス" if ok else "95％の幅が0をまたぐ／円でマイナス／前半か後半がプラスでない")


def after_day(st, day, traded):
    """取引があった日だけ：50回なら判定・25回なら見張り（はっきりマイナスなら止める）"""
    if ARM not in traded or ARM in st["verdicts"]:
        return
    m = measure(st)
    if m["n"] >= GOAL_N:
        st["verdicts"][ARM] = judge(m, day)
    elif m["n"] in CHECKS:
        st["interim"].append({"day": day, "arm": ARM, "n": m["n"], "mean": m["mean"], "hi": m["hi"]})
        if m["hi"] is not None and m["hi"] < 0:
            st["verdicts"][ARM] = judge(m, day, interim=True)


def done(st):
    return ARM in st["verdicts"]


def runs_of(st):
    """続いた上げのまとまり（前の東証の日にも取引があれば同じまとまり）ごとの費用後の損益率の合計"""
    days = sorted(d for d in st["days"] if d >= FWD_START)
    out, prev_traded = [], False
    for d in days:
        t = st["days"][d]["trades"].get(ARM)
        if t:
            v = (t["p"] - COST) / t["e"]
            if prev_traded:
                out[-1] += v
            else:
                out.append(v)
        prev_traded = bool(t)
    return out


# ════════════════════ 出力 ════════════════════

def _p(x, d=3):
    return "—" if x is None else f"{x * 100:+.{d}f}％"


def _y(x, d=1):
    return "—" if x is None else f"{x:+.{d}f}円"


def render_md(st, now):
    days = sorted(d for d in st["days"] if d >= FWD_START)
    miss = [d for d in days if st["days"][d].get("missing")]
    miss_sig = [d for d in miss if st["days"][d].get("signal")]
    sig = [d for d in days if st["days"][d].get("signal")]
    L = ["# NR6F 3日続けて上げた翌朝、日経225を 9:00 に売る・前向きの記録（デモ）", "",
         f"更新: {now}（GitHub Actions）。事前登録＝`{PREREG}`「NR6F」（道具の指紋 `{code_sha()[:12]}`）。",
         f"数えるのは **{FWD_START} 以降の東京の日**だけ（一度数えた日は数え直さない）。値段は Dukascopy の日経225 の CFD の1分足（売値）。"
         "**紙の上で数えるだけ＝実際の注文ではない**。", "",
         f"- 決まり：{TITLES[ARM]}",
         f"- 数えた東京の日：{len(days)}日・合図の日 {len(sig)}日（1分足が足りず数えなかった日 {len(miss)}・うち合図の日 {len(miss_sig)}）",
         f"- 判定：**{GOAL_N}回で1回だけ**（95％の幅の下の端 > 0・円でもプラス・前半も後半もプラス）。25回では、はっきりマイナス（幅の上の端 < 0）のときだけ止める", "",
         "| 回数 | 費用後（円／回） | 費用後（％） | 95％の幅 | 勝ち | 前半／後半 | ミニ1枚の合計 | 判定まで | 状態 |",
         "|---:|---:|---:|---|---:|---|---:|---|---|"]
    m, vd = measure(st), st["verdicts"].get(ARM)
    state = ("✅ 前向きでもプラス" if vd["status"] == "plus" else "⏹ ストップ") if vd else "観察中"
    band = "—" if m["lo"] is None else f"{_p(m['lo'])}〜{_p(m['hi'])}"
    tot = sum(y for _, _, y, _ in values(st)) * 100
    win = "—" if m["win"] is None else f"{m['win'] * 100:.0f}%"
    L.append(f"| {m['n']} | {_y(m['yen'])} | {_p(m['mean'])} | {band} | {win} | {_p(m['early'])}／{_p(m['late'])} | {tot:+,.0f}円 | "
             f"{m['n']}/{GOAL_N}回 | {state} |")
    c0, c11 = measure(st, -COST), measure(st, 5.0)
    rs = runs_of(st)
    L += ["", "## 読むための欄（判定しない）", "",
          f"- 費用0円 {_y(c0['yen'])}／回・費用11円（損切りの滑り1呼値を足す）{_y(c11['yen'])}／回",
          f"- 続いた上げのまとまり：{len(rs)}（プラスのまとまり {sum(1 for x in rs if x > 0)}）＝合図は上げが続くあいだ毎日出るので、回数どうしは独立ではない",
          f"- 過去の検証：{BACKTEST}"]
    if st.get("interim"):
        L.append("- 途中の見張り：" + "／".join(f"{x['n']}回 {_p(x['mean'])}（{x['day']}）" for x in st["interim"]))
    if vd:
        L.append(f"- **判定**（{vd['decided_on']}）：{'✅ 前向きでもプラス' if vd['status'] == 'plus' else '⏹ ストップ'}・{vd['n']}回・"
                 f"費用後 {_y(vd['yen'])}（{_p(vd['mean'])}・{_p(vd['lo'])}〜{_p(vd['hi'])}）・{vd['reason']}")
    L += ["", "## 取引の記録（新しい順・最大40件）", "",
          "| 東京の日 | 前の3日の動き | 入り | 入った値 | 出口 | 出た足 | 損益（費用後・円） |", "|---|---|---|---:|---|---|---:|"]
    rows = [(d, st["days"][d]["trades"][ARM]) for d in days if st["days"][d]["trades"].get(ARM)]
    for d, t in list(reversed(rows))[:40]:
        pm = "・".join(_p((st["days"].get(p) or {}).get("move"), 2) for p in t.get("prev") or [])
        L.append(f"| {d} | {pm} | {E.hm(t['j'])} 売り | {t['e']:,.0f} | {KIND_JA[t['kind']]} | {E.hm(t['x'])} | {t['p'] - COST:+.1f} |")
    if not rows:
        L.append("| — | — | — | — | — | — | まだ合図の日が無い |")
    if miss:
        L += ["", "- 1分足が足りず数えなかった日（その日は動きが無い＝次の3日のそろいにも入らない）："
              + "・".join(f"{d}（{st['days'][d]['missing']}）" for d in miss)]
    L += ["", "- 値段は CFD の売値で、大阪の先物の約定ではない。1分の中の順は分からない（同じ足で損切りに届いたら損切りの値）",
          "- 1日に1回まで。15時より前に損切りに届かなければ 14:59 の終値で手じまう", "", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def finalize(st):
    st["progress"] = {ARM: measure(st)["n"]}
    return st


def main(argv=None, now_utc=None, getter=None, closed=None, state=STATE, out_md=OUT_MD, root=None):
    check_registered(os.path.join(root or HERE, PREREG))
    st = load_state(state)
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    if not done(st):
        days = tse_days(first_day(closed), ready_until(now_utc), closed)
        added = add_days(st, days, now_utc, getter)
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
