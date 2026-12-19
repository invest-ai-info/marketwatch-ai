# -*- coding: utf-8 -*-
"""R12S 月末の年金のリバランスの逆（R12）に損切りを付けた形の、前向きの記録。2026-12-19 登録・オーナー「確かめて戻す」（R12F の戻し）。
注文は出さない＝紙の上の記録だけ。

決まり（月・信号・向き・費用は R12 のまま＝rebalance_lab.months() を呼ぶ。足したのは損切りだけ）
- 月の最後の取引日 T の4つ前の取引日 E の引けで入り、T の引けで出る。その月に S&P500 が IEF より勝っていれば売り、負けていれば買い
- 損切り＝入った値から STOP％ 逆（買いは下・売りは上）。E の次の日から T まで、日足の安値（売りは高値）が線に届いたら線の値で、
  線を飛び越えて始まった日は始値で出る。費用 往復 0.02％・損切りで出たら滑り 0.02％ を足す
- 数えるのは 2026-12 の月から（登録は 2026-12 の E＝2026-12-24 より前）。終わった月だけ・一度記録した月は書き換えない
- 判定は 36回（3年）で1回だけ：費用後の平均がプラスで片側 p < 0.05 → plus・それ以外 → stop

記録・判定・遅れの見張りは rebalance_forward.py（R12F）と同じ関数を使う。
⚠️ 決まりは PILLAR_PREREG.md「R12S」に固定（3つの道具を合わせた指紋が登録の文に無ければ数えない）。
⚠️ 出力 rebalance-stop-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python rebalance_stop_forward.py   （Actions の rebalance-stop-forward.yml から。毎月3日・5日・8日）
"""
import datetime as dt
import hashlib
import importlib.util
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CODE_FILES = ("rebalance_stop_forward.py", "rebalance_forward.py", "rebalance_lab.py")
_spec = importlib.util.spec_from_file_location("_r12f_base_for_r12s", os.path.join(HERE, "rebalance_forward.py"))
B = importlib.util.module_from_spec(_spec)      # R12F とは別の写し（下で差し替えても、R12F には触らない）
_spec.loader.exec_module(B)
R = B.R

REGISTERED = "2026-12-19"
OUT_JSON, OUT_MD, ARM = "rebalance-stop-forward.json", "rebalance-stop-forward.md", "Q1S"
STOP = 5.0                          # ％
SLIP = 0.02                         # ％（損切りで出たときだけ足す）
TITLES = {ARM: "その月に S&P500 が米国債（IEF）より勝っていたら月末の4取引日前の引けで売り、負けていたら買い、"
               "月の最後の取引日の引けで出る（5％の損切り付き・費用後）"}


def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path):
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    sec = text.split("\n## R12S ")[1].split("\n## ")[0] if "\n## R12S " in text else ""
    if code_sha()[:12] not in sec:
        raise SystemExit("🚨 登録の文（R12S の節）に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def fetch_bars(code=R.EQ, tries=3):
    """Yahoo の日足 → [(取引所の日付, 始, 高, 安, 終)]。取れなければ None"""
    p1 = int(dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(code)}?period1={p1}"
           f"&period2={int(time.time())}&interval=1d")
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                d = json.load(r)["chart"]["result"][0]
            off, q, out = int(d["meta"].get("gmtoffset") or 0), d["indicators"]["quote"][0], {}
            for t, *v in zip(d["timestamp"], q["open"], q["high"], q["low"], q["close"]):
                if v[3] and v[3] > 0:
                    out[dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()] = v
            return [(x, *out[x]) for x in sorted(out)]
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ {code} 取得失敗 {k + 1}/{tries}: {type(e).__name__}", file=sys.stderr)
            time.sleep(2 * (k + 1))
    return None


def with_stop(m, bars, stop, cost=R.COST):
    """月 m（向きあり）→ {gross, net, hit, out, out_day}（％）。stop=None は損切りなし（R12 と同じ）"""
    side, e, out, day, hit = m["side"], m["pE"], m["pT"], m["T"], False
    if stop is not None:
        line = e * (1 - side * stop / 100)
        for d, o, h, l, _c in bars:
            if not m["E"] < d <= m["T"]:
                continue
            if None in (o, h, l):
                raise SystemExit(f"🚨 {d} の始値・高値・安値が無い（何も記録しない・次の実行で取り直す）")
            if (l <= line) if side > 0 else (h >= line):
                out, day, hit = (min(o, line) if side > 0 else max(o, line)), d, True
                break
    gross = side * (out / e - 1) * 100
    return {"gross": gross, "net": gross - cost - SLIP * hit, "hit": hit, "out": out, "out_day": day}


def empty_state():
    return dict(B_EMPTY(), section="R12S", registered=REGISTERED, stop_pct=STOP, titles=dict(TITLES), progress={ARM: 0})


def update(state, bars, bond):
    """終わった月のうち、まだ記録していない月を足す（古い月は書き換えない）→ 足した月の数"""
    ms, _ = R.months([(b[0], b[4]) for b in bars], bond, first=B.FIRST_M, last=(2100, 12))
    last, added = max((m["m"] for m in state["months"]), default=""), 0
    for m in ms:
        if m["ym"] <= last or m["next"] is None:
            continue
        row = {"m": m["ym"], "t0": m["E"].isoformat(), "t1": m["T"].isoformat(), "side": m["side"], "sig": round(m["sig"], 6), "hit": False, "gross": None, "r": None}
        if m["side"]:
            t, plain = with_stop(m, bars, STOP), with_stop(m, bars, None)
            row.update(gross=round(t["gross"] / 100, 7), r=round(t["net"] / 100, 7), hit=t["hit"], hold=round(plain["net"] / 100, 7))
        state["months"].append(row)
        last, added = m["ym"], added + 1
    state["progress"] = {ARM: sum(1 for m in state["months"] if m.get("r") is not None)}
    return added


def render_md(state):
    n, v = state["progress"][ARM], state["verdicts"].get(ARM)
    return "\n".join([
        "# R12S 月末の年金のリバランスの逆（損切り付き）・前向きの記録", "", f"- {state['titles'][ARM]}",
        f"- 登録 {state['registered']}・数えるのは 2026-12 の月から・{B.GOAL}回（3年）で1回だけ判定", "",
        f"## いま：{n}回" + (f"・判定 {v['reason']}" if v else f"（判定まであと {max(0, B.GOAL - n)}回）"), "",
        "判定まで、途中の平均は出さない。紙の上の記録だけ（注文は出さない）。",
        "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", ""])


def load_prev(path):
    """前の記録。無ければ空から始める。壊れていたら止める（積み上げた記録を空で上書きしない）"""
    if not os.path.exists(path):
        return empty_state()
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(today=None, root=HERE, bars=fetch_bars, fetch=R.fetch):
    today = today or dt.datetime.now(B.JST).date().isoformat()
    check_registered(os.path.join(root, B.PREREG))
    oj = os.path.join(root, OUT_JSON)
    state = load_prev(oj)
    eq, bond = bars(), fetch(R.BOND, adj=True)
    if not eq or not bond:
        raise SystemExit("🚨 値段が取れない（記録は変えない・次の実行で取り直す）")
    added = update(state, eq, bond)
    v = B.judge(state, today)
    state["generated_jst"] = dt.datetime.now(B.JST).strftime("%Y-%m-%dT%H:%M+09:00")
    state["code_sha"] = code_sha()
    with open(oj, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    with open(os.path.join(root, OUT_MD), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_md(state))
    print(f"R12S 足した月 {added}・数えた回 {state['progress'][ARM]}" + (f"・判定 {v['reason']}" if v else ""))
    if B.late(state, today):
        raise SystemExit(f"🚨 {B.LATE_DAY}日を過ぎても先月の分がそろわない（Yahoo の値を確かめる）")
    return state


B_EMPTY, B.ARM = B.empty_state, ARM      # 判定・遅れの見張りは、この腕の名前で動く
GOAL, FWD_START = B.GOAL, B.FWD_START
judge, late = B.judge, B.late

if __name__ == "__main__":
    main()
