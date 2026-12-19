# -*- coding: utf-8 -*-
"""LN3F ロンドンが下げ・米国が上げている日に、ロンドンの引けで日経先物（CFD）を買い、次の東証の日の朝 8:45 に売る形（3％の損切り付き）の前向きの記録。
2026-12-19 登録・オーナー「米国だけ上げた日の形を前向きに登録してください…損切りは必ず入れてください」。注文は出さない＝紙の上の記録だけ。

決まり（手元の LN3 の 3％ の腕とまったく同じ・変えない）
- 東証の日 d ごとに、その前のいちばん新しい FTSE100 と S&P500 の日 n（同じ日・前の東証の日より前なら数えない）を見る
- 組＝FTSE100 の終値が前の取引日より下、かつロンドン 16:40 のダウ CFD が前の取引日の NY16:00 の値より上
- 入る＝ロンドン 16:40（5分の中の最初の値）に買い。出る＝d の次の東証の日 x の 8:45。損切り＝入った値の 3％ 下（1分足の安値が届いたら。飛び越えて始まったら始値。滑り 3円）
- 費用＝スプレッド (8.7+15.0)÷2 円＋NY17時を越えた平日ごとに 1.25円。値段は Dukascopy の1分足（売値）
- 決めた時刻の値が1つでも無い日（米国の短縮日など）は数えない（LN2・LN3 と同じ）
- 数えるのは n が **2026-12-21 以後** の日から。一度記録した日は書き換えない
- 判定は **150回で1回だけ**（1年に約32回＝約5年）：費用後の平均がプラスで、週ごとにまとめた誤差からの片側 p < 0.05 → plus・それ以外 → stop

⚠️ 決まりは PILLAR_PREREG.md「LN3F」に固定（道具の指紋が登録の文に無ければ数えない）。
⚠️ 出力 london-us-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python london_us_forward.py   （Actions の london-us-forward.yml から・毎週土曜と日曜）
"""
import bisect
import datetime as dt
import hashlib
import json
import lzma
import math
import os
import struct
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "london-us-forward.json", "london-us-forward.md"
LON, NY, TOKYO, UTC = ZoneInfo("Europe/London"), ZoneInfo("America/New_York"), ZoneInfo("Asia/Tokyo"), dt.timezone.utc
ARM = "U"
REGISTERED, FWD_START = "2026-12-19", "2026-12-21"
GOAL, ALPHA = 150, 0.05
STOP, SLIP, SPREAD, SWAP = 3.0, 3.0, (8.7 + 15.0) / 2, 1.25      # ％・円・円・円（NY17時を1回越えるごと）
TOO_BIG = 15.0                            # ％。損切りなしの動きがこれより大きければ値の誤りを疑って止める
WAIT_DAYS = 7                             # 平日の1分足が空のとき、この日数までは「まだ届いていない」とみて記録しない
LATE_DAYS = 12                            # いちばん新しい記録がこれより古ければ失敗にする（見張り番が気づく）
TITLES = {ARM: "ロンドンが下げ・米国が上げている日に、ロンドンの引けで日経先物を買い、次の東証の日の朝8時45分に売る（3％の損切り付き・費用後）"}
NK, DOW = "JPNIDXJPY", "USA30IDXUSD"


class NotYet(Exception):
    """値段がまだ届いていない＝この日から先は記録しない（次の実行で数える）"""


def code_sha():
    with open(os.path.abspath(__file__), "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def check_registered(path):
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    sec = text.split("\n## LN3F ")[1].split("\n## ")[0] if "\n## LN3F " in text else ""
    if code_sha()[:12] not in sec:
        raise SystemExit("🚨 登録の文（LN3F の節）に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def fetch(code, start="2026-12-01", tries=3):
    """Yahoo の日足の終値 → {取引所の日付: 終値}。取れなければ None"""
    p1 = int(dt.datetime.fromisoformat(start).replace(tzinfo=UTC).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(code)}?period1={p1}"
           f"&period2={int(time.time())}&interval=1d")
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                d = json.load(r)["chart"]["result"][0]
            z = ZoneInfo(d["meta"]["exchangeTimezoneName"])
            return {dt.datetime.fromtimestamp(t, z).date().isoformat(): float(c)
                    for t, c in zip(d["timestamp"], d["indicators"]["quote"][0]["close"]) if c and c > 0}
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ {code} 取得失敗 {k + 1}/{tries}: {type(e).__name__}", file=sys.stderr)
            time.sleep(2 * (k + 1))
    return None


class Bars:
    """Dukascopy の1分足（売値）。get(sym, day) → 中身のバイト列（無い日は b""）か失敗の理由の文字列"""
    def __init__(self, get, today):
        self.get, self.today, self.mem = get, today, {}

    def day(self, sym, u):
        if (sym, u) not in self.mem:
            b = self.get(sym, u)
            if isinstance(b, str):
                raise NotYet(f"{sym} {u} の1分足が取れない（{b}）")
            if not b and u.weekday() < 5 and (self.today - u).days <= WAIT_DAYS:
                raise NotYet(f"{sym} {u} の1分足がまだ空")
            z = dt.datetime.combine(u, dt.time(0), UTC)
            self.mem[sym, u] = [(z + dt.timedelta(seconds=t), o / 1000, c / 1000, l / 1000)
                                for t, o, c, l, h, v in struct.iter_unpack(">5if", lzma.decompress(b) if b else b"") if v > 0 or h > l]
        return self.mem[sym, u]

    def between(self, sym, a, b):
        """a 以上 b 未満の、値が動いた足 [(時刻, 始, 終, 安)]"""
        out, u = [], a.date()
        while u <= b.date():
            if dt.datetime.combine(u, dt.time(0), UTC) < b:
                out += [x for x in self.day(sym, u) if a <= x[0] < b]
            u += dt.timedelta(days=1)
        return out

    def first(self, sym, t):
        r = self.between(sym, t, t + dt.timedelta(minutes=5))
        return r[0][1] if r else None


def at(day, h, m, z):
    return dt.datetime.combine(dt.date.fromisoformat(day), dt.time(h, m), z).astimezone(UTC)


def rolls(t0, t1):
    """NY17時を越えた平日の数"""
    a, b = t0.astimezone(NY), t1.astimezone(NY)
    k, q = 0, a.date()
    while q <= b.date():
        k += q.weekday() < 5 and a < dt.datetime.combine(q, dt.time(17), NY) <= b
        q += dt.timedelta(days=1)
    return k


def evaluate(p, d, x, uk, us, bars):
    """東証の日 p・d・x（続いた3日）→ (晩の日, 理由か "trade", 取引か None)"""
    kd, ks = sorted(uk), sorted(us)
    i, j = bisect.bisect_left(kd, d) - 1, bisect.bisect_left(ks, d) - 1
    n = kd[i]
    if n != ks[j] or n < p:
        return n, "英米の日が違うか、東京がもう見た晩", None
    if uk[n] >= uk[kd[i - 1]]:
        return n, "ロンドンが下げていない", None
    t0, t1 = at(n, 16, 40, LON), at(x, 8, 45, TOKYO)
    prev = at(ks[j - 1], 16, 0, NY)
    w0 = bars.between(DOW, prev - dt.timedelta(hours=4), prev)
    w = [bars.first(DOW, t) for t in (t0, at(n, 14, 0, NY), at(n, 15, 55, NY))]
    if not w0 or None in w or w0[-1][2] in w:
        return n, "ダウの値が無いか、変化なし", None
    if w[0] < w0[-1][2]:
        return n, "その時点で米国が上げていない", None
    mid = [t0, at(n, 14, 0, NY), at(n, 15, 55, NY)] + [at(d, h, m, TOKYO) for h, m in ((8, 45), (9, 0), (9, 30), (11, 30), (12, 30), (15, 40))]
    v = [bars.first(NK, t) for t in mid + [t1]]
    if None in v:
        return n, "日経の値が無い時刻がある", None
    e, out, te, hit = v[0], v[-1], t1, False
    level = e * (1 - STOP / 100)
    for t, o, c, l in bars.between(NK, t0, t1):
        if l <= level:
            out, te, hit = min(o, level), t, True
            break
    hold = (v[-1] / e - 1) * 100
    if abs(hold) > TOO_BIG:
        raise SystemExit(f"🚨 {d} の動きが {hold:+.1f}％＝値の誤りを疑う（何も記録しない・人が確かめる）")
    net = (out / e - 1) * 100 - (SPREAD + rolls(t0, te) * SWAP + SLIP * hit) / e * 100
    return n, "trade", {"d": d, "n": n, "x": x, "hit": hit, "r": round(net / 100, 7),
                        "hold": round((hold - (SPREAD + rolls(t0, t1) * SWAP) / e * 100) / 100, 7)}


def empty_state():
    return {"kind": "forward", "section": "LN3F", "registered": REGISTERED, "goal": GOAL, "unit": "pct", "stop_pct": STOP, "fwd_start": FWD_START,
            "titles": dict(TITLES), "progress": {ARM: 0}, "verdicts": {}, "days": [], "trades": []}


def load_prev(path):
    """前の記録。無ければ空から始める。壊れていたら止める（積み上げた記録を空で上書きしない）"""
    if not os.path.exists(path):
        return empty_state()
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def same_days(name, a, b):
    """2つの出どころの日付が合うか（1日でも抜けると組の決め方がずれる）→ 両方にある最後の日。
    片方だけが新しい日を持つのは、届くのが遅いだけ＝その日より前までを数える"""
    lo, hi = max(min(a), min(b)), min(max(a), max(b))
    gap = sorted(d for d in set(a) ^ set(b) if lo <= d <= hi)
    if gap:
        raise SystemExit(f"🚨 {name} の2つの出どころの日付が合わない（何も記録しない・次の実行で取り直す）: {gap[:5]}")
    return hi


def update(state, uk, us, tse, bars, today, cover):
    """出る日 x が終わった東証の日のうち、まだ記録していない日を古い順に足す → (足した日の数, 止まった理由か None)。
    cover＝英米の日足が2つの出どころでそろった最後の日（d がこれより後なら、前の晩の日が抜けているかもしれない＝次の実行で）"""
    done, k = state["days"][-1]["d"] if state["days"] else "", 0
    if done and done not in tse:
        raise SystemExit(f"🚨 記録済みの日 {done} が東証の日の一覧に無い（何も記録しない）")
    for p, d, x in zip(tse, tse[1:], tse[2:]):
        if d <= done or x >= today or max(a for a in uk if a < d) < FWD_START:
            continue
        if d > cover:
            return k, f"英米の日足が {cover} までしかそろっていない"
        try:
            n, s, t = evaluate(p, d, x, uk, us, bars)
        except NotYet as e:
            return k, str(e)
        state["days"].append({"d": d, "n": n, "x": x, "s": s})
        if t:
            state["trades"].append(t)
        k += 1
        state["progress"] = {ARM: len(state["trades"])}
    return k, None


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
    """150回そろった最初の実行で1回だけ判定。それまでは何もしない"""
    if ARM in state["verdicts"] or len(state["trades"]) < GOAL:
        return None
    xs = state["trades"][:GOAL]
    s, hold = stats([(x["d"], x["r"]) for x in xs]), sum(x["hold"] for x in xs) / GOAL
    ok = s["mean"] > 0 and s["p"] < ALPHA
    v = {"status": "plus" if ok else "stop", "decided_on": today, "n": s["n"], **{k: round(s[k], 7) for k in ("mean", "lo", "hi")},
         "t": round(s["t"], 3), "p": round(s["p"], 5), "hold": round(hold, 7),
         "reason": (f"{'✅ 前向きでもプラス' if ok else '✕ 前向きでは確かめられない'}（{s['n']}回・費用後 {s['mean'] * 100:+.3f}％／回・"
                    f"t {s['t']:.2f}・片側 p {s['p']:.4f}・損切りなしなら {hold * 100:+.3f}％／回）")}
    state["verdicts"][ARM] = v
    return v


def late(state, today):
    """いちばん新しい記録の出る日（まだ無ければ数え始めの日）が LATE_DAYS 日より古ければ True"""
    last = state["days"][-1]["x"] if state["days"] else FWD_START
    return ARM not in state["verdicts"] and (dt.date.fromisoformat(today) - dt.date.fromisoformat(last)).days > LATE_DAYS


def render_md(state):
    n, v = state["progress"][ARM], state["verdicts"].get(ARM)
    return "\n".join([
        "# LN3F ロンドンが下げ・米国が上げている日の日経先物の買い・前向きの記録", "", f"- {state['titles'][ARM]}",
        f"- 登録 {state['registered']}・数えるのは {state['fwd_start']} の晩から・{GOAL}回（約5年）で1回だけ判定", "",
        f"## いま：{n}回（見た日 {len(state['days'])}日）" + (f"・判定 {v['reason']}" if v else f"（判定まであと {max(0, GOAL - n)}回）"), "",
        "判定まで、途中の平均は出さない。紙の上の記録だけ（注文は出さない）。",
        "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", ""])


def duka(sym, day):
    import gold_bars
    return gold_bars.get("BID", day, tries=4, sym=sym)


def main(today=None, root=HERE, fetch=fetch, get=duka):
    today = today or dt.datetime.now(TOKYO).date().isoformat()
    check_registered(os.path.join(root, PREREG))
    oj, om = os.path.join(root, OUT_JSON), os.path.join(root, OUT_MD)
    state = load_prev(oj)
    q = {c: fetch(c) for c in ("^FTSE", "ISF.L", "^GSPC", "^DJI", "^N225", "1321.T")}
    if not all(q.values()):
        raise SystemExit("🚨 日足が取れない（記録は変えない・次の実行で取り直す）")
    e = {name: same_days(name, q[a], q[b]) for name, a, b in (("ロンドン", "^FTSE", "ISF.L"), ("米国", "^GSPC", "^DJI"), ("東京", "^N225", "1321.T"))}
    added, why = update(state, q["^FTSE"], q["^GSPC"], sorted(d for d in q["^N225"] if d <= e["東京"]), Bars(get, dt.date.fromisoformat(today)), today,
                        min(e["ロンドン"], e["米国"]))
    v = judge(state, today)
    state["generated_jst"] = dt.datetime.now(TOKYO).strftime("%Y-%m-%dT%H:%M+09:00")
    state["code_sha"] = code_sha()
    with open(oj, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    with open(om, "w", encoding="utf-8", newline="\n") as f:
        f.write(render_md(state))
    print(f"LN3F 見た日 +{added}・数えた回 {state['progress'][ARM]}" + (f"・判定 {v['reason']}" if v else "") + (f"・続きは次の実行（{why}）" if why else ""))
    if late(state, today):
        raise SystemExit(f"🚨 {LATE_DAYS}日より長く新しい日が足されていない（値段の出どころを確かめる）")
    return state


if __name__ == "__main__":
    main()
