# -*- coding: utf-8 -*-
"""SW2F シグナル研究の幕引き（SW2）で「自動売買の研究へ」になったSW2 で残った区画の前向きの記録（2026-12-18 登録・オーナー「SW2 で残った区画を前向きに登録」）。
決まり＝PILLAR_PREREG.md「SW2F」（道具の指紋が登録の文に無ければ数えない）。

  ・区画の設定（銘柄・条件・損切り・利確・重要指標の扱い）は sw2f_cells.json に固定（SW2 の run の出力そのまま）
  ・登録した日より後に出たシグナルだけ。値動きのたどり方・費用・朝のスプレッドの時間の扱いは SW2（signal_wind_down2.simulate）をそのまま呼ぶ
  ・一度記録した取引は書き換えない。区画ごとに 30回そろった最初の実行で1回だけ判定（最初の30回・費用後の平均がプラスで片側 p < 0.05）
  ・2027-12-31 までに30回に届かない区画は「回数が足りない」で止める
  ・偽薬（同じシグナルを逆向きに売買した R）も並べて記録し、同じ線で数える（参考・判定に使わない）

実行: python sw2_forward.py   → sw2-forward.json / sw2-forward.md（GitHub 側で生成＝SYNC禁忌）
⚠️ 紙の上の記録だけ（注文は出さない）。研究の記録で、投資助言ではない。
"""
import datetime as dt
import hashlib
import json
import math
import os
import sys
import time

import signal_wind_down2 as SW2

ROOT = os.path.dirname(os.path.abspath(__file__))
CODE_FILES = ("sw2_forward.py", "signal_wind_down2.py", "sw2f_cells.json")
CELLS = "sw2f_cells.json"
OUT, MD, PREREG = "sw2-forward.json", "sw2-forward.md", "PILLAR_PREREG.md"
REGISTERED = "2026-12-18"
FWD_START = "2026-12-19"          # この日（日本時間）より後に出たシグナルから
GOAL = 30
ALPHA = 0.05
DEADLINE = "2027-12-31"

NAMES = {"GC=F": "金", "SI=F": "銀", "CL=F": "原油", "NKD=F": "日経平均（CME）", "ES=F": "S&P500", "NQ=F": "ナスダック100",
         "YM=F": "NYダウ", "^FTSE": "英FTSE100", "BTC-USD": "ビットコイン", "USDJPY=X": "ドル円", "EURJPY=X": "ユーロ円",
         "GBPJPY=X": "ポンド円", "AUDJPY=X": "豪ドル円", "EURUSD=X": "ユーロドル", "GBPUSD=X": "ポンドドル", "AUDUSD=X": "豪ドル米ドル",
         "EURAUD=X": "ユーロ豪ドル", "GBPAUD=X": "ポンド豪ドル"}
SIG = {"bb_lower_touch": "ボリンジャーの−2σに触れた", "bb_upper_break": "ボリンジャーの+2σを抜けた", "macd_golden": "MACDが上に交差",
       "macd_dead": "MACDが下に交差", "rsi_oversold_bounce": "RSIの売られすぎからの戻り", "rsi_overbought": "RSIの買われすぎ",
       "support_bounce": "支えの線で跳ね返った", "high_break": "高値を抜けた", "low_break": "安値を割った",
       "triangle_squeeze": "三角持ち合い", "ma_golden": "移動平均が上に交差", "ma_dead": "移動平均が下に交差",
       "first_pullback_short": "最初の戻り売り"}
TF = {"1h": "1時間足", "4h": "4時間足", "1d": "日足"}


def code_sha(root=ROOT):
    h = hashlib.sha256()
    for f in CODE_FILES:
        with open(os.path.join(root, f), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


def check_registered(root=ROOT):
    t = open(os.path.join(root, PREREG), encoding="utf-8").read()
    i = t.find("## SW2F ")
    sec = t[i:t.find("\n## ", i + 5)] if i >= 0 else ""
    if code_sha(root)[:12] not in sec:
        raise SystemExit(f"{PREREG} の「SW2F」に道具の指紋 {code_sha(root)[:12]} がありません（数える前に登録する）")


def title(c):
    f = c["f"]
    parts = [NAMES.get(f["ticker"], f["ticker"])]
    if "direction" in f:
        parts.append("買い" if f["direction"] == "long" else "売り")
    if "tf" in f:
        parts.append(TF.get(f["tf"], f["tf"]))
    if "signal" in f:
        parts.append(SIG.get(f["signal"], f["signal"]))
    if "trend" in f:
        parts.append(f"上の足が{f['trend']}")
    if c["kind"].startswith("仮説:"):
        parts.append("仮説 " + c["kind"][3:])
    rest = {k: v for k, v in f.items() if k not in ("ticker", "direction", "tf", "signal", "trend")}
    if rest and not c["kind"].startswith("仮説:"):
        parts.append(json.dumps(rest, ensure_ascii=False))
    ev = "重要指標の前は入らない" if c["event"] == "skip" else "重要指標でも入る"
    return f"{'・'.join(parts)}のシグナル（損切り ATR の{c['sl']:g}倍・利確 {c['tp']:g}倍・{ev}）"


def arm_id(c):
    return f"S{c['no']:02d}"


def load_state(root=ROOT):
    try:
        return json.load(open(os.path.join(root, OUT), encoding="utf-8"))
    except (OSError, ValueError):
        cells = json.load(open(os.path.join(root, CELLS), encoding="utf-8"))["cells"]
        return {"kind": "forward", "unit": "R", "registered": REGISTERED, "fwd_start": FWD_START, "goal": GOAL, "deadline": DEADLINE,
                "titles": {arm_id(c): title(c) for c in cells}, "progress": {arm_id(c): 0 for c in cells}, "verdicts": {},
                "placebo": {}, "trades": [], "last_day": None}


# ════════════════ 数える ════════════════
def jst_date(iso):
    return dt.datetime.fromisoformat(iso).astimezone(dt.timezone(dt.timedelta(hours=9))).date().isoformat()


def update(state, signals, fetch=SW2.fetch_1h, now=None):
    import signal_lab_verify as SV
    cells = {arm_id(c): c for c in json.load(open(os.path.join(ROOT, CELLS), encoding="utf-8"))["cells"]}
    rows = [d for d in SW2.candidates(signals) if jst_date(d["fired_at"]) >= FWD_START]
    done = {(t["c"], t["id"]) for t in state["trades"]}
    added = 0
    if rows:
        p1 = int(min(SW2.ts(d["fired_at"]) for d in rows)) - 86400
        p2 = int(now or time.time())
        for tk in sorted({d["ticker"] for d in rows}):
            mine = [d for d in rows if d["ticker"] == tk]
            if not any(SV.match(d, c["f"]) for d in mine for c in cells.values()):
                continue
            bars = fetch(tk, p1, p2)
            for d in sorted(mine, key=lambda x: x["fired_at"]):
                hits = [a for a, c in cells.items() if a not in state["verdicts"] and SV.match(d, c["f"])
                        and (c["event"] == "all" or not SW2.event_flag(d)) and (a, d["id"]) not in done]
                if not hits:
                    continue
                s, fl = SW2.simulate(d, bars), SW2.simulate(d, bars, flip=True)
                if not s or not fl:
                    continue              # 期限まで値段がそろっていない＝次の実行で数える
                m = int(s["t0"] // 60)
                for a in hits:
                    if any(t["c"] == a and t.get("m") == m for t in state["trades"]):
                        continue          # 同じ区画で同じ入り時刻（分）は先に記録した1つだけ（SW2 追記①と同じ・点検 A8）
                    k = (cells[a]["sl"], cells[a]["tp"])
                    state["trades"].append({"c": a, "id": d["id"], "d": jst_date(d["fired_at"]), "m": m, "r": round(s["r"][k], 5),
                                            "rf": round(fl["r"][k], 5), "moved": s["moved"]})
                    added += 1
    for a in state["titles"]:
        state["progress"][a] = sum(1 for t in state["trades"] if t["c"] == a)
    if state["trades"]:
        state["last_day"] = max(t["d"] for t in state["trades"])
    return added


def stats(trades, key="r"):
    """最初の GOAL 回の平均・日付ごとにまとめた誤差からの t・片側 p"""
    xs = [t[key] for t in trades]
    n, m = len(xs), sum(xs) / len(xs)
    g = {}
    for t in trades:
        g.setdefault(t["d"], []).append(t[key])
    G = len(g)
    var = sum((sum(v) - len(v) * m) ** 2 for v in g.values()) * G / (G - 1) / (n * n) if G > 1 else 0.0
    se = math.sqrt(var)
    tt = m / se if se > 0 else 0.0
    return {"n": n, "mean": m, "t": tt, "p": 0.5 * math.erfc(tt / math.sqrt(2)) if se > 0 else 1.0}


def judge(state, today):
    out = []
    for a in state["titles"]:
        if a in state["verdicts"]:
            continue
        tr = sorted((t for t in state["trades"] if t["c"] == a), key=lambda t: (t["d"], t["id"]))
        if len(tr) >= GOAL:
            s, pf = stats(tr[:GOAL]), stats(tr[:GOAL], "rf")
            ok = s["mean"] > 0 and s["p"] < ALPHA
            state["verdicts"][a] = {"status": "plus" if ok else "stop", "decided_on": today, "n": s["n"], "mean": round(s["mean"], 4),
                                    "t": round(s["t"], 3), "p": round(s["p"], 5),
                                    "reason": f"{'✅ 前向きでもプラス' if ok else '✕ 前向きでは確かめられない'}（{s['n']}回・費用後 {s['mean']:+.3f}R／回・t {s['t']:.2f}・片側 p {s['p']:.4f}）"}
            state["placebo"][a] = {"mean": round(pf["mean"], 4), "p": round(pf["p"], 5), "plus": pf["mean"] > 0 and pf["p"] < ALPHA}
            out.append(a)
        elif today > DEADLINE:
            state["verdicts"][a] = {"status": "stop", "decided_on": today, "n": len(tr),
                                    "reason": f"✕ {DEADLINE} までに{GOAL}回に届かなかった（{len(tr)}回）"}
            out.append(a)
    return out


# ════════════════ 書く ════════════════
def render_md(state):
    vs = state["verdicts"]
    plus = sum(1 for v in vs.values() if v["status"] == "plus")
    pp = sum(1 for v in state["placebo"].values() if v["plus"])
    L = ["# SW2F シグナル研究の幕引きで残ったSW2 で残った区画・前向きの記録", "",
         f"- 登録 {state['registered']}・{state['fwd_start']} より後に出たシグナルだけ・区画ごとに{GOAL}回で1回だけ判定・{DEADLINE} までに届かなければ止める",
         "- 紙の上の記録だけ（注文は出さない）。研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", "",
         f"- 判定が出た区画 {len(vs)}（✅ {plus}）・偽薬（逆向き）で同じ線を越えた区画 {pp}（参考）", "",
         "| 区画 | 中身 | 回数 | 判定 |", "|---|---|---:|---|"]
    for a, t in state["titles"].items():
        v = vs.get(a)
        L.append(f"| {a} | {t} | {state['progress'][a]} | {v['reason'] if v else '数えている'} |")
    return "\n".join(L) + "\n"


def main(today=None, root=ROOT, fetch=SW2.fetch_1h):
    check_registered(root)
    today = today or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date().isoformat()
    s = json.load(open(os.path.join(root, "signals-log.json"), encoding="utf-8"))
    s = s if isinstance(s, list) else s.get("signals", [])
    state = load_state(root)
    added = update(state, s, fetch)
    new = judge(state, today)
    with open(os.path.join(root, OUT), "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(root, MD), "w", encoding="utf-8") as fh:
        fh.write(render_md(state))
    print(f"SW2F 足した取引 {added}・数えた区画 {sum(1 for v in state['progress'].values() if v)}・判定 {len(new)}")


if __name__ == "__main__":
    main()
