# -*- coding: utf-8 -*-
"""R12F 月末の年金のリバランスの逆（R12）の前向きの記録。2026-12-18 登録・オーナー「R12Fを登録」。

R12（過去 2002-09〜2026-11 で1回数えて ✅・数え直し 291件一致）と**同じ決まり**を、登録より後の月だけで数える。
注文は出さない（デモ口座も本番の口座も使わない）＝紙の上の記録だけ。

決まり（R12 のまま・変えない＝rebalance_lab.py の months()・trades() をそのまま呼ぶ）
- 月の最後の取引日 T・その4つ前の取引日 E・前の月の最後の取引日 P（^GSPC の日足がある日）
- 信号＝（S&P500 の E÷P − 1）−（IEF の配当を足し戻した終値の E÷P − 1）。> 0 なら売り・< 0 なら買い・0 は入らない
- E の終値で入り T の終値で出る。費用 往復 0.02％
- 数えるのは **2026-12 の月から**（登録 2026-12-18 は 2026-12 の E＝2026-12-24 より前）。月が終わった（T の次の取引日の値がある）月だけ
- 判定は **36回（3年）で1回だけ**：費用後の平均がプラスで片側 p < 0.05 → plus・それ以外 → stop。途中で早く決めない

⚠️ 決まりは PILLAR_PREREG.md「R12F」と rebalance_lab.py に固定（2つ合わせた道具の指紋が登録の文に無ければ数えない）。
⚠️ 一度記録した月は書き換えない（あとで Yahoo の値が直っても固定）。
⚠️ 出力 rebalance-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python rebalance_forward.py   （Actions の rebalance-forward.yml から。毎月3日・5日・8日）
"""
import datetime as dt
import hashlib
import json
import math
import os
import sys

import rebalance_lab as R

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "rebalance-forward.json", "rebalance-forward.md"
CODE_FILES = ("rebalance_forward.py", "rebalance_lab.py")
JST = dt.timezone(dt.timedelta(hours=9))
ARM = "Q1"
REGISTERED = "2026-12-18"
FIRST_M = (2026, 12)
FWD_START = "2026-12-01"
GOAL = 36
ALPHA = 0.05
LATE_DAY = 9                       # この日を過ぎても先月の分がそろわなければ失敗にする（見張り番が気づく）
TITLES = {ARM: "その月に S&P500 が米国債（IEF）より勝っていたら月末の4取引日前の引けで売り、負けていたら買い、"
               "月の最後の取引日の引けで出る（月末の年金のリバランスの逆・費用後）"}


# ════════════════ 登録の確かめ ════════════════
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
    sec = text.split("## R12F ")[1].split("\n## ")[0] if "## R12F " in text else ""
    if code_sha()[:12] not in sec:
        raise SystemExit("🚨 登録の文（R12F の節）に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


# ════════════════ 記録 ════════════════
def empty_state():
    return {"kind": "forward", "section": "R12F", "registered": REGISTERED, "goal": GOAL, "unit": "pct", "fwd_start": FWD_START,
            "titles": dict(TITLES), "progress": {ARM: 0}, "verdicts": {}, "months": []}


def load_prev(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return empty_state()


def update(state, eq, bond):
    """終わった月のうち、まだ記録していない月を足す（古い月は書き換えない）。→ 足した月の数"""
    ms, _ = R.months(eq, bond, first=FIRST_M, last=(2100, 12))
    done = {m["m"] for m in state["months"]}
    last = max(done) if done else ""
    added = 0
    for m in ms:
        if m["ym"] in done or m["ym"] <= last or m["next"] is None:     # 記録済み・それより前・まだ終わっていない月
            continue
        row = {"m": m["ym"], "t0": m["E"].isoformat(), "t1": m["T"].isoformat(), "side": m["side"], "sig": round(m["sig"], 6)}
        if m["side"]:
            t = R.trades([m])[0]
            row.update(gross=round(t["gross"] / 100, 7), r=round(t["net"] / 100, 7))
        else:
            row.update(gross=None, r=None)
        state["months"].append(row)
        last = m["ym"]
        added += 1
    state["progress"] = {ARM: sum(1 for m in state["months"] if m.get("r") is not None)}
    return added


def stats(rs):
    n = len(rs)
    if n < 2:
        return {"n": n, "mean": rs[0] if n else None, "t": None, "p": None, "lo": None, "hi": None}
    m = sum(rs) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in rs) / (n - 1))
    se = sd / math.sqrt(n)
    t = m / se if se > 0 else 0.0
    return {"n": n, "mean": m, "t": t, "p": 0.5 * math.erfc(t / math.sqrt(2)), "lo": m - 1.96 * se, "hi": m + 1.96 * se}


def judge(state, today):
    """36回そろった最初の実行で1回だけ判定。それまでは何もしない"""
    rs = [m["r"] for m in state["months"] if m.get("r") is not None]
    if ARM in state["verdicts"] or len(rs) < GOAL:
        return None
    s = stats(rs[:GOAL])
    ok = s["mean"] > 0 and s["p"] < ALPHA
    v = {"status": "plus" if ok else "stop", "decided_on": today, "n": s["n"], "mean": round(s["mean"], 7),
         "lo": round(s["lo"], 7), "hi": round(s["hi"], 7), "t": round(s["t"], 3), "p": round(s["p"], 5),
         "reason": (f"{'✅ 前向きでもプラス' if ok else '✕ 前向きでは確かめられない'}（{s['n']}回・費用後 {s['mean'] * 100:+.3f}％／回・"
                    f"t {s['t']:.2f}・片側 p {s['p']:.4f}）")}
    state["verdicts"][ARM] = v
    return v


def late(state, today):
    """LATE_DAY を過ぎても先月の分が無ければ True（先月が 2026-12 より前なら見ない）"""
    d = dt.date.fromisoformat(today)
    prev = (d.year - (d.month == 1), 12 if d.month == 1 else d.month - 1)
    if prev < FIRST_M or d.day < LATE_DAY or ARM in state["verdicts"]:
        return False
    return f"{prev[0]}-{prev[1]:02d}" not in {m["m"] for m in state["months"]}


# ════════════════ 書く ════════════════
def render_md(state):
    n = state["progress"][ARM]
    v = state["verdicts"].get(ARM)
    out = ["# R12F 月末の年金のリバランスの逆・前向きの記録", "", f"- {state['titles'][ARM]}",
           f"- 登録 {state['registered']}・数えるのは 2026-12 の月から・{GOAL}回で1回だけ判定（途中で決めない）",
           "- 紙の上の記録だけ（注文は出さない）。研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", "",
           f"## いま：{n}回" + (f"・判定 {v['reason']}" if v else f"（判定まであと {max(0, GOAL - n)}回）"), "",
           "| 月 | 入る（E） | 出る（T） | 向き | 費用後（％） |", "|---|---|---|---|---|"]
    for m in state["months"][-36:]:
        side = {1: "買い", -1: "売り", 0: "入らない"}[m["side"]]
        r = "—" if m.get("r") is None else f"{m['r'] * 100:+.2f}"
        out.append(f"| {m['m']} | {m['t0']} | {m['t1']} | {side} | {r} |")
    return "\n".join(out) + "\n"


def main(today=None, root=HERE, fetch=R.fetch):
    today = today or dt.datetime.now(JST).date().isoformat()
    check_registered(os.path.join(root, PREREG))
    oj, om = os.path.join(root, OUT_JSON), os.path.join(root, OUT_MD)
    state = load_prev(oj)
    eq, bond = fetch(R.EQ), fetch(R.BOND, adj=True)
    if not eq or not bond:
        raise SystemExit("🚨 値段が取れない（記録は変えない・次の実行で取り直す）")
    added = update(state, eq, bond)
    v = judge(state, today)
    state["generated_jst"] = dt.datetime.now(JST).strftime("%Y-%m-%dT%H:%M+09:00")
    state["code_sha"] = code_sha()
    with open(oj, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    with open(om, "w", encoding="utf-8") as f:
        f.write(render_md(state))
    print(f"R12F 足した月 {added}・数えた回 {state['progress'][ARM]}" + (f"・判定 {v['reason']}" if v else ""))
    if late(state, today):
        raise SystemExit(f"🚨 {LATE_DAY}日を過ぎても先月の分がそろわない（Yahoo の値を確かめる）")
    return state


if __name__ == "__main__":
    main()
    sys.exit(0)
