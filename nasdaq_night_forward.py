# -*- coding: utf-8 -*-
"""NYNF ナスダック100を、ニューヨークの引けで買って次の取引日の寄りで売る「夜だけ持つ形」（NYN の腕A）の前向きの記録。
2026-12-19 登録・オーナー「登録して入れ替える」。注文は出さない（デモ口座も本番の口座も使わない）＝紙の上の記録だけ。

決まり（NYN の腕A・Q1 と同じ・変えない）
- QQQ の日足（分割だけ直した値・配当は足さない）。終値で買い、次の取引日の始値で売る。すべての晩（週末と祝日も持つ）・損切りなし
- 費用＝往復 0.02％＋スワップ 年0.6％ を持った暦日ぶん
- 数えるのは **2026-12-21 の引けで買う晩から**。寄りの日の取引が終わってから1回だけ記録し、あとで書き換えない
- 判定は **750晩（約3年）で1回だけ**：費用後の平均がプラスで、週ごとにまとめた誤差からの片側 p < 0.05 → plus・それ以外 → stop
- 読むだけ＝同じ晩の間ずっと持っていた場合（終値→次の終値・スワップだけ引く）

⚠️ 日足が1日でも抜けると「夜だけ」に昼の動きが混ざる＝^NDX の日付と突き合わせ、合わなければ何も記録せずに失敗させる。
⚠️ 決まりは PILLAR_PREREG.md「NYNF」に固定（道具の指紋が登録の文に無ければ数えない）。
⚠️ 出力 nasdaq-night-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python nasdaq_night_forward.py   （Actions の nasdaq-night-forward.yml から・毎週土曜と日曜）
"""
import datetime as dt
import hashlib
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "nasdaq-night-forward.json", "nasdaq-night-forward.md"
NY, JST = ZoneInfo("America/New_York"), dt.timezone(dt.timedelta(hours=9))
ARM = "A"
REGISTERED, FWD_START = "2026-12-19", "2026-12-21"
GOAL, ALPHA = 750, 0.05
COST, SWAP_DAY = 0.02, 0.6 / 365          # ％（往復・暦日1日ぶん）
TOO_BIG = 12.0                            # ％。これより大きい夜の動きは値の誤りを疑って止める
LATE_DAYS = 10                            # いちばん新しい記録がこれより古ければ失敗にする（見張り番が気づく）
TITLES = {ARM: "ナスダック100（QQQ）をニューヨークの引けで買い、次の取引日の寄りで売る（すべての晩・損切りなし・費用後）"}


def code_sha():
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def check_registered(path):
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    sec = text.split("\n## NYNF ")[1].split("\n## ")[0] if "\n## NYNF " in text else ""
    if code_sha()[:12] not in sec:
        raise SystemExit("🚨 登録の文（NYNF の節）に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def fetch(code, start="2026-12-01", tries=3):
    """Yahoo の日足 → {日付(NY): (始値, 終値)}。値の欠けた日は入れない。取れなければ None"""
    p1 = int(dt.datetime.fromisoformat(start).replace(tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(code)}?period1={p1}"
           f"&period2={int(time.time())}&interval=1d&events=split")
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                d = json.load(r)["chart"]["result"][0]
            q = d["indicators"]["quote"][0]
            return {dt.datetime.fromtimestamp(t, NY).date().isoformat(): (float(o), float(c))
                    for t, o, c in zip(d["timestamp"], q["open"], q["close"]) if o and c and o > 0 and c > 0}
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ {code} 取得失敗 {k + 1}/{tries}: {type(e).__name__}", file=sys.stderr)
            time.sleep(2 * (k + 1))
    return None


def empty_state():
    return {"kind": "forward", "section": "NYNF", "registered": REGISTERED, "goal": GOAL, "unit": "pct", "fwd_start": FWD_START,
            "titles": dict(TITLES), "progress": {ARM: 0}, "verdicts": {}, "nights": []}


def load_prev(path):
    """前の記録。無ければ空から始める。壊れていたら止める（積み上げた記録を空で上書きしない）"""
    if not os.path.exists(path):
        return empty_state()
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def night(a, b, pa, pb):
    """a の終値で買い b の始値で売る → (費用前, 費用後, ずっと持った場合)。どれも割合"""
    n = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
    g = (pb[0] / pa[1] - 1) * 100
    return g / 100, (g - COST - SWAP_DAY * n) / 100, ((pb[1] / pa[1] - 1) * 100 - SWAP_DAY * n) / 100


def update(state, bars, check, today_ny):
    """寄りの日の取引が終わった晩のうち、まだ記録していない晩を足す → 足した晩の数"""
    done = state["nights"][-1]["d"] if state["nights"] else ""
    if done and done not in bars:
        raise SystemExit(f"🚨 記録済みの日 {done} が日足に無い（何も記録しない）")
    days = sorted(d for d in set(bars) | set(check) if FWD_START <= d < today_ny and d >= done)
    gap = [d for d in days if d not in bars or d not in check]
    if gap:
        raise SystemExit(f"🚨 QQQ と ^NDX の日付が合わない（何も記録しない・次の実行で取り直す）: {gap[:5]}")
    new = []
    for a, b in zip(days, days[1:]):
        if a <= done:
            continue
        g, r, h = night(a, b, bars[a], bars[b])
        if abs(g) * 100 > TOO_BIG:
            raise SystemExit(f"🚨 {a} の晩の動きが {g * 100:+.1f}％＝値の誤りを疑う（何も記録しない・人が確かめる）")
        new.append({"d": a, "x": b, "gross": round(g, 7), "r": round(r, 7), "hold": round(h, 7)})
    state["nights"] += new
    state["progress"] = {ARM: len(state["nights"])}
    return len(new)


def stats(rows):
    """rows＝[(日付, 割合)] → 平均と、週ごとにまとめた誤差からの t・片側 p・95％の幅"""
    n, m, g = len(rows), sum(x for _, x in rows) / len(rows), {}
    for d, x in rows:
        k = dt.date.fromisoformat(d).isocalendar()[:2]
        g[k] = g.get(k, 0.0) + x - m
    se = math.sqrt(sum(v * v for v in g.values()) * len(g) / (len(g) - 1)) / n
    t = m / se if se > 0 else 0.0
    return {"n": n, "mean": m, "t": t, "p": 0.5 * math.erfc(t / math.sqrt(2)), "lo": m - 1.96 * se, "hi": m + 1.96 * se}


def judge(state, today):
    """750晩そろった最初の実行で1回だけ判定。それまでは何もしない"""
    if ARM in state["verdicts"] or len(state["nights"]) < GOAL:
        return None
    xs = state["nights"][:GOAL]
    s, hold = stats([(x["d"], x["r"]) for x in xs]), sum(x["hold"] for x in xs) / GOAL
    ok = s["mean"] > 0 and s["p"] < ALPHA
    v = {"status": "plus" if ok else "stop", "decided_on": today, "n": s["n"], **{k: round(s[k], 7) for k in ("mean", "lo", "hi")},
         "t": round(s["t"], 3), "p": round(s["p"], 5), "hold": round(hold, 7),
         "reason": (f"{'✅ 前向きでもプラス' if ok else '✕ 前向きでは確かめられない'}（{s['n']}回・費用後 {s['mean'] * 100:+.3f}％／回・"
                    f"t {s['t']:.2f}・片側 p {s['p']:.4f}・ずっと持った場合 {hold * 100:+.3f}％／日）")}
    state["verdicts"][ARM] = v
    return v


def late(state, today_ny):
    """いちばん新しい記録（まだ無ければ数え始めの日）が LATE_DAYS 日より古ければ True"""
    last = state["nights"][-1]["x"] if state["nights"] else FWD_START
    return ARM not in state["verdicts"] and (dt.date.fromisoformat(today_ny) - dt.date.fromisoformat(last)).days > LATE_DAYS


def render_md(state):
    n, v = state["progress"][ARM], state["verdicts"].get(ARM)
    return "\n".join([
        "# NYNF ナスダックの夜だけ持つ形・前向きの記録", "", f"- {state['titles'][ARM]}",
        f"- 登録 {state['registered']}・数えるのは {state['fwd_start']} の引けから・{GOAL}回（約3年）で1回だけ判定", "",
        f"## いま：{n}回" + (f"・判定 {v['reason']}" if v else f"（判定まであと {max(0, GOAL - n)}回）"), "",
        "判定まで、途中の平均は出さない。紙の上の記録だけ（注文は出さない）。",
        "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", ""])


def main(today_ny=None, root=HERE, fetch=fetch):
    today_ny = today_ny or dt.datetime.now(NY).date().isoformat()
    check_registered(os.path.join(root, PREREG))
    oj, om = os.path.join(root, OUT_JSON), os.path.join(root, OUT_MD)
    state = load_prev(oj)
    bars, check = fetch("QQQ"), fetch("^NDX")
    if not bars or not check:
        raise SystemExit("🚨 値段が取れない（記録は変えない・次の実行で取り直す）")
    added = update(state, bars, check, today_ny)
    v = judge(state, dt.datetime.now(JST).date().isoformat())
    state["generated_jst"] = dt.datetime.now(JST).strftime("%Y-%m-%dT%H:%M+09:00")
    state["code_sha"] = code_sha()
    with open(oj, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    with open(om, "w", encoding="utf-8", newline="\n") as f:
        f.write(render_md(state))
    print(f"NYNF 足した晩 {added}・数えた回 {state['progress'][ARM]}" + (f"・判定 {v['reason']}" if v else ""))
    if late(state, today_ny):
        raise SystemExit(f"🚨 {LATE_DAYS}日より長く新しい晩が足されていない（Yahoo の値を確かめる）")
    return state


if __name__ == "__main__":
    main()
