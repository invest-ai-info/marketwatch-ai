# -*- coding: utf-8 -*-
"""BF1F 月末の5取引日だけ、7〜10年の米国債（IEF）を買う形の前向きの記録。2026-12-23 登録・オーナー「登録する」（BF1 の Q1 の続き）。
注文は出さない＝紙の上の記録だけ。

決まり（BF1 の Q1 と同じ形・銘柄だけ IEF）
- 月の最後の取引日 T の5取引日前 E の終値で買い、T の終値で売る（毎月1回・いつも買い）
- 値＝Yahoo の日足に配当を足し戻したもの。損切り＝入った値の STOP％ 下。E の次の日から T まで、安値が線に届いたら線の値、
  線を飛び越えて始まった日は始値で出る。費用 往復 0.05％
- 数えるのは 2026-12 の月から（登録は 2026-12 の E＝2026-12-23 の米国の引けより前）。終わった月だけ・一度記録した月は書き換えない
- 判定は 48回（4年）で1回だけ：費用後の平均がプラスで片側 p < 0.05 → plus・それ以外 → stop

記録の形・判定・遅れの見張りは rebalance_forward.py（R12F）と同じ関数を使う。
⚠️ 決まりは PILLAR_PREREG.md「BF1F」に固定（2つの道具を合わせた指紋が登録の文に無ければ数えない）。
⚠️ 出力 bond-month-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python bond_month_forward.py   （Actions の bond-month-forward.yml から。毎月3日・5日・8日）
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
CODE_FILES = ("bond_month_forward.py", "rebalance_forward.py")
_spec = importlib.util.spec_from_file_location("_r12f_base_for_bf1f", os.path.join(HERE, "rebalance_forward.py"))
B = importlib.util.module_from_spec(_spec)      # R12F とは別の写し（下で差し替えても、R12F には触らない）
_spec.loader.exec_module(B)

REGISTERED = "2026-12-23"
OUT_JSON, OUT_MD, ARM = "bond-month-forward.json", "bond-month-forward.md", "M"
BOND, DAYS = "IEF", "SPY"           # DAYS＝取引日の抜けを確かめる相手（同じ取引所）
HOLD, COST = 5, 0.05                # 取引日・往復の％
STOP = 3.0                          # ％（損切り）
TITLES = {ARM: "月の最後の取引日の5取引日前の引けで米国債（7〜10年・IEF）を買い、最後の取引日の引けで売る（3％の損切り付き・費用後）"}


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
    sec = text.split("\n## BF1F ")[1].split("\n## ")[0] if "\n## BF1F " in text else ""
    if code_sha()[:12] not in sec:
        raise SystemExit("🚨 登録の文（BF1F の節）に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def fetch_bars(code, tries=3):
    """Yahoo の日足（配当を足し戻す）→ [(取引所の日付, 始, 高, 安, 終)]。欠けた値は None のまま。取れなければ None"""
    p1 = int(dt.datetime(2026, 11, 1, tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.request.quote(code)}?period1={p1}"
           f"&period2={int(time.time())}&interval=1d")
    for k in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30) as r:
                d = json.load(r)["chart"]["result"][0]
            off, q, out = int(d["meta"].get("gmtoffset") or 0), d["indicators"]["quote"][0], {}
            for t, a, *v in zip(d["timestamp"], d["indicators"]["adjclose"][0]["adjclose"], q["open"], q["high"], q["low"], q["close"]):
                f = a / v[3] if a and v[3] else None
                out[dt.datetime.fromtimestamp(t + off, dt.timezone.utc).date()] = [x * f if x and f else None for x in v]
            return [(x, *out[x]) for x in sorted(out)]
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ {code} 取得失敗 {k + 1}/{tries}: {type(e).__name__}", file=sys.stderr)
            time.sleep(2 * (k + 1))
    return None


def trade(bars, i, j, stop=STOP):
    """bars[i] の終値で買い bars[j] の終値で売る → {gross, net, hit, out_day}（％）"""
    if any(None in b[1:] for b in bars[i:j + 1]):
        raise SystemExit(f"🚨 {bars[i][0]}〜{bars[j][0]} に欠けた値がある（何も記録しない・次の実行で取り直す）")
    e = bars[i][4]
    line, out, day, hit = e * (1 - stop / 100), bars[j][4], bars[j][0], False
    for d, o, _h, lo, _c in bars[i + 1:j + 1]:
        if lo <= line:
            out, day, hit = min(o, line), d, True
            break
    g = (out / e - 1) * 100
    return {"gross": g, "net": g - COST, "hit": hit, "out_day": day}


def empty_state():
    return dict(B_EMPTY(), section="BF1F", registered=REGISTERED, goal=GOAL, stop_pct=STOP, titles=dict(TITLES), progress={ARM: 0})


def update(state, bars, days):
    """終わった月（次の月の値がある月）のうち、まだ記録していない月を足す（古い月は書き換えない）→ 足した月の数"""
    last, added = max((m["m"] for m in state["months"]), default=""), 0
    for j in range(len(bars) - 1):
        d, nx = bars[j][0], bars[j + 1][0]
        ym = f"{d:%Y-%m}"
        if (d.year, d.month) == (nx.year, nx.month) or (d.year, d.month) < B.FIRST_M or ym <= last:
            continue
        i = j - HOLD
        if i < 0 or [b[0] for b in bars[i:j + 2]] != [x for x in days if bars[i][0] <= x <= nx]:
            raise SystemExit(f"🚨 {ym} の取引日が {DAYS} とそろわない（何も記録しない・次の実行で取り直す）")
        t = trade(bars, i, j)
        state["months"].append({"m": ym, "t0": bars[i][0].isoformat(), "t1": t["out_day"].isoformat(), "side": 1, "hit": t["hit"],
                                "gross": round(t["gross"] / 100, 7), "r": round(t["net"] / 100, 7)})
        last, added = ym, added + 1
    state["progress"] = {ARM: len(state["months"])}
    return added


def render_md(state):
    n, v = state["progress"][ARM], state["verdicts"].get(ARM)
    return "\n".join([
        "# BF1F 月末の5取引日だけ米国債を買う形・前向きの記録", "", f"- {state['titles'][ARM]}",
        f"- 登録 {state['registered']}・数えるのは 2026-12 の月から・{GOAL}回（4年）で1回だけ判定", "",
        f"## いま：{n}回" + (f"・判定 {v['reason']}" if v else f"（判定まであと {max(0, GOAL - n)}回）"), "",
        "判定まで、途中の平均は出さない。紙の上の記録だけ（注文は出さない）。",
        "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", ""])


def load_prev(path):
    """前の記録。無ければ空から始める。壊れていたら止める（積み上げた記録を空で上書きしない）"""
    if not os.path.exists(path):
        return empty_state()
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main(today=None, root=HERE, fetch=fetch_bars):
    today = today or dt.datetime.now(B.JST).date().isoformat()
    check_registered(os.path.join(root, B.PREREG))
    oj = os.path.join(root, OUT_JSON)
    state = load_prev(oj)
    bars, ref = fetch(BOND), fetch(DAYS)
    if not bars or not ref:
        raise SystemExit("🚨 値段が取れない（記録は変えない・次の実行で取り直す）")
    added = update(state, bars, [x[0] for x in ref])
    v = judge(state, today)
    state["generated_jst"] = dt.datetime.now(B.JST).strftime("%Y-%m-%dT%H:%M+09:00")
    state["code_sha"] = code_sha()
    with open(oj, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    with open(os.path.join(root, OUT_MD), "w", encoding="utf-8", newline="\n") as f:
        f.write(render_md(state))
    print(f"BF1F 足した月 {added}・数えた回 {state['progress'][ARM]}" + (f"・判定 {v['reason']}" if v else ""))
    if late(state, today):
        raise SystemExit(f"🚨 {B.LATE_DAY}日を過ぎても先月の分がそろわない（Yahoo の値を確かめる）")
    return state


B_EMPTY, B.ARM, B.GOAL = B.empty_state, ARM, 48      # 判定・遅れの見張りは、この腕の名前と回数で動く
GOAL, FWD_START = B.GOAL, B.FWD_START
judge, late = B.judge, B.late

if __name__ == "__main__":
    main()
