# -*- coding: utf-8 -*-
"""WR1F：同じ業種の中でその週にいちばん上げた株（上の10％）は、次の1週間に全銘柄の平均より弱いか・前向き（PILLAR_PREREG.md「WR1F」）。

2026-12-15 登録・オーナー「進めてください」（WR1 の Q2 ✅ → 数え直しの関門 → 前向き）。数え方は WR1 とまったく同じ
（weekly_reversal_lab の records／value をそのまま呼ぶ）。違うのは、決める週の最後の取引日が 2026-12-18 以降の週だけを、
結果が出そろった週から1回ずつ記録すること（一度記録した週は書き換えない）。

- 週の値＝組の全銘柄の持った1週間の平均 − 上の10％の平均（買わない目印＝費用は引かない）
- 判定は1回だけ＝104週そろった日：平均がプラス・片側 t 検定の p < 0.05・前半と後半がともにプラス → ✅。それ以外は ✕
- 途中は週の数だけを出す（平均は出さない）

⚠️ いま上場している銘柄だけ・空売りの合図ではない（「買わない」側の目印の記録）。
⚠️ 出力（weekly-reversal-forward.json / .md）は集計だけ・銘柄名とコードなし。GitHub 側で生成＝ローカルから push しない（SYNC禁忌）。

実行: python weekly_reversal_forward.py [--check]   （Actions の weekly-reversal-forward.yml から・毎週火曜）
"""
import datetime as dt
import json
import sys

import jp_bars
import momentum_lab as M
import weekly_reversal_lab as W
import yori_lab as Y

OUT_JSON, OUT_MD = "weekly-reversal-forward.json", "weekly-reversal-forward.md"
FID = "F1"
START = dt.date(2026, 12, 18)       # 決める週の最後の取引日がこの日以降
GOAL = 104                          # 週
ALPHA = 0.05
RANGE, PAUSE = "1y", 0.03
MAX_MISSING = 0.05
TITLE = ("同じ業種の中でその週にいちばん上げた株（上の10％・売買代金10億円以上）は、次の1週間に同じ組の全銘柄の平均より弱いか"
         "（前向き・決める日 2026-12-18 以降・104週で1回だけ判定・買わない目印）")
JST = dt.timezone(dt.timedelta(hours=9))


def week_values(recs):
    return {r["day"]: {"q2": round(W.value(r, "Q2"), 7), "n_u": r["n_u"], "k": r["k"]} for r in recs}


def merge(old, new):
    """一度記録した週は書き換えない。→ (合わせたもの, 今回足した週)"""
    out = dict(old)
    added = sorted(k for k in new if k not in out)
    for k in added:
        out[k] = new[k]
    return out, added


def judge(weeks, today, goal=GOAL):
    """104週そろったら1回だけ（最初の 104週で判定）。そろう前は None"""
    keys = sorted(weeks)[:goal]
    if len(keys) < goal:
        return None
    x = [weeks[k]["q2"] for k in keys]
    s = W.stats(x)
    h = len(x) // 2
    m1, m2 = sum(x[:h]) / h, sum(x[h:]) / (len(x) - h)
    ok = bool(s["mean"] > 0 and s["p"] < ALPHA and m1 > 0 and m2 > 0)
    return {"status": "go" if ok else "stop", "decided_on": today, "n": len(x), "mean": round(s["mean"], 7), "lo": None, "hi": None,
            "t": round(s["t"], 3), "p": round(s["p"], 5), "first_half": round(m1, 7), "second_half": round(m2, 7),
            "reason": ("✅ 次の週に弱い" if ok else "✕ 見えない") + f"（{len(x)}週・平均 {s['mean'] * 100:+.3f}％／週・t {s['t']:.2f}・片側 p {s['p']:.4f}）"}


def render_md(res):
    L = ["# WR1F その週にいちばん上げた株は次の週に弱いか（前向き）", "", f"- {TITLE}", f"- 作った時刻：{res['generated_at']}",
         f"- **記録した週 {len(res['weeks'])}／{GOAL}**（最初の週 {min(res['weeks']) if res['weeks'] else '—'}・いちばん新しい週 {max(res['weeks']) if res['weeks'] else '—'}）", ""]
    v = (res.get("verdicts") or {}).get(FID)
    if v:
        L += ["## 判定（1回だけ）", "", f"- **{v['reason']}**・前半 {v['first_half'] * 100:+.3f}％・後半 {v['second_half'] * 100:+.3f}％", ""]
    else:
        L += [f"{GOAL}週そろうまで、途中の数字は出さない（事前登録のとおり）。", ""]
    if res.get("error"):
        L += [f"⚠️ 今回は数えられなかった：{res['error']}", ""]
    L += ["## 注意", "", "- いま上場している銘柄だけ・配当なし・空売りの合図ではない（「買わない」側の目印の記録）", "", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def read_prev(path=OUT_JSON):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def load_panel(fetch=None):
    stocks, _ = jp_bars.load_universe()
    codes = sorted(stocks)
    series, missing, cal = M.load(codes, fetch or Y.fetch_chart, rng=RANGE, pause=PAUSE)
    Wk, first, last = W.week_table(cal)
    T = W.panel(series, {c: (stocks[c] or {}).get("sector") or "" for c in series}, Wk, first, last)
    return T, len(codes), missing


def update(prev, T, n_codes, missing, now):
    res = {"generated_at": now.isoformat(timespec="minutes"), "kind": "forward", "fwd_start": START.isoformat(), "goal": GOAL,
           "titles": {FID: TITLE}, "weeks": dict(prev.get("weeks") or {}), "verdicts": dict(prev.get("verdicts") or {})}
    if n_codes and missing > MAX_MISSING * n_codes:
        res["error"] = "日足を取れなかった銘柄が5％超。偏った組で数えない（次の回で取り直す）"
    else:
        recs = W.records(T, first=START, last=now.date())
        res["weeks"], res["added"] = merge(res["weeks"], week_values(recs))
    res["progress"] = {FID: len(res["weeks"])}
    if FID not in res["verdicts"]:                       # 一度決めた判定は変えない
        j = judge(res["weeks"], now.date().isoformat())
        if j:
            res["verdicts"][FID] = j
    return res


def main(argv):
    now = dt.datetime.now(JST)
    prev = read_prev()
    try:
        T, n_codes, missing = load_panel()
        if "--check" in argv:
            recs = W.records(T, first=START, last=now.date())
            print(json.dumps({"n_codes": n_codes, "missing_daily": missing, "weeks_in_calendar": int(len(T["W"])),
                              "settled_weeks": [r["day"] for r in recs], "universe": [r["n_u"] for r in recs],
                              "bad_days_zeroed": int(T["bad_days"])}, ensure_ascii=False, indent=1))
            return 0
        res = update(prev, T, n_codes, missing, now)
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        if "--check" in argv:
            return 1
        res = {"generated_at": now.isoformat(timespec="minutes"), "kind": "forward", "fwd_start": START.isoformat(), "goal": GOAL,
               "titles": {FID: TITLE}, "weeks": dict(prev.get("weeks") or {}), "verdicts": dict(prev.get("verdicts") or {}),
               "error": f"{type(e).__name__}: {str(e)[:200]}"}
        res["progress"] = {FID: len(res["weeks"])}
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    md = render_md(res)
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
