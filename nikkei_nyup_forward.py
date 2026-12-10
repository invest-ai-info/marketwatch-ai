# -*- coding: utf-8 -*-
"""NR5F 前の晩にNYが大きく上げた翌朝、日経225を 9:00 に売る・前向きの記録（デモ＝紙の上で数えるだけ）。
2026-12-10 登録・オーナー「ニューヨークが大きく上げた翌朝の売りをデモで粘り強く記録してください」。PILLAR_PREREG.md「NR5F」。

NR5（nikkei_entry_search.py）で選んで 2025〜2026年でもプラスのまま（ただし0と区別できない）だった2つを、**2026-12-11 以降の東京の日だけ**で数える。
- 腕 D（NR5 の CD10ua-E1）＝前の晩のダウ（^DJI の終値）が前の日より 1％ より大きく上げた日だけ、9:00 に売り。利確・損切りとも入った値の 0.25％。
- 腕 N（NR5 の CI10ua-E1）＝前の晩のナスダック（^IXIC）で同じ。
入る足・出る足・同じ足で両方＝損切り・窓は始値・14:59 の終値で手じまう・費用 6円／回は、NR5 の関数（day_entries・exit_all）をそのまま呼ぶ＝過去の検証と同じ決まり。
- 判定：腕ごとに **100回で1回だけ**（95％の幅の下の端 > 0・費用後の平均が円でもプラス・前半も後半もプラス）。
  25・50・75回では、95％の幅の上の端が0より下（はっきりマイナス）のときだけ止める＝粘り強く数える。

⚠️ 決まりは PILLAR_PREREG.md「NR5F」と下の定数に固定。道具の指紋（このファイル＋NR5 の3つ）が登録の文に無ければ数えない。途中の数字を見て動かさない。
⚠️ 出力（nikkei-nyup-forward.json / .md）は GitHub 側で生成＝手元から送らない（SYNC禁忌）。積み上げた記録と判定を持つ＝古い版で上書きしない。
研究の記録で、投資助言ではありません。

実行: python nikkei_nyup_forward.py   （Actions の nikkei-nyup-forward.yml から平日に）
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
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
STATE, OUT_MD = "nikkei-nyup-forward.json", "nikkei-nyup-forward.md"
CODE_FILES = ("nikkei_nyup_forward.py",) + E.CODE_FILES
FWD_START = "2026-12-11"           # 登録（2026-12-10）の次の東京の日から
ARMS = {"D": ("CD10ua", "E1", "DJI", "^DJI"), "N": ("CI10ua", "E1", "IXIC", "^IXIC")}
EXIT_I = [e[0] for e in E.EXITS].index("E1")
COST = E.COST                      # 6円／回（NR1〜NR5 と同じ）
GOAL_N = 100                       # 腕ごとに 100回で1回だけ判定
CHECKS = (25, 50, 75)              # 途中の見張り（はっきりマイナスのときだけ止める）
N_Q = 2
Z = 1.959964                       # 片側 0.05÷2＝0.025（＝95％の幅の下の端）
RETRY_DAYS = 10                    # 合図の日の1分足が取れなければ、この日数までは待って取り直す（過ぎたら「足りない日」）
NY_START = "2026-06-01"          # 追記①：pillar_lab.fetch は日足が50本より多いときだけ返す＝始まりを早めて余裕を持たせる（前の晩の値の決め方は変えない）
TITLES = {"D": "前の晩のダウが +1％より大きく上げた日だけ、日経225 を 9:00 に売る（利確・損切りとも 0.25％・14:59 で手じまう・費用 6円／回）",
          "N": "前の晩のナスダックが +1％より大きく上げた日だけ、日経225 を 9:00 に売る（利確・損切りとも 0.25％・14:59 で手じまう・費用 6円／回）"}
NAME_JA = {"D": "ダウ +1％超の翌朝に売り", "N": "ナスダック +1％超の翌朝に売り"}
BACKTEST = {"D": "2021〜24年 +19.4円・2025〜26年 +27.9円（55回）", "N": "2021〜24年 +13.7円・2025〜26年 +20.3円（94回）"}
KIND_JA = ("利確", "損切り", "15時")


# ════════════════════ 記録 ════════════════════

def empty_state():
    return {"registered": "NR5F", "kind": "forward", "fwd_start": FWD_START, "unit": "pct", "goal": GOAL_N,
            "titles": dict(TITLES), "verdicts": {}, "days": {}, "interim": [], "runs": []}


def load_state(path=STATE):
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
    except FileNotFoundError:
        return empty_state()
    if st.get("fwd_start") != FWD_START or st.get("registered") != "NR5F":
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


# ════════════════════ 1日 ════════════════════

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


def trades_of(g, ny):
    """1日の1分足と前の晩の変化 → {腕: 取引}（NR5 の day_entries・exit_all をそのまま使う）"""
    o, h, lo, c, v = g
    ent = E.day_entries(o, h, lo, c, v, None, ny)
    out = {}
    for arm, (rule, _, key, _) in ARMS.items():
        if rule in ent:
            j, s = ent[rule]
            x, p, kind = E.exit_all(o, h, lo, c, j, s)[EXIT_I]
            out[arm] = {"j": j, "side": s, "e": round(float(o[j]), 3), "x": x, "p": round(float(p), 3), "kind": kind,
                        "chg": round(float(ny[key]), 6)}
    return out


def signals(ny):
    """前の晩の変化だけで、合図が出る腕（1分足を取る前に決まる）"""
    out = []
    for arm, (rule, _, key, _) in ARMS.items():
        r = dict((x[0], x[2]) for x in E.RULES)[rule]
        if E._dir(ny.get(key), r["thr"], r["set"], r["way"]) != 0:
            out.append(arm)
    return out


def tse_days(first, last, closed=None):
    if closed is None:
        import morning_brief as MB
        closed = MB.tse_closed
    d, out = dt.date.fromisoformat(first), []
    while d <= last:
        if not closed(d):
            out.append(d)
        d += dt.timedelta(1)
    return out


def ready_until(now_utc):
    """Dukascopy の1日の1分足（UTC の日）が締まって1時間たった、いちばん新しい東京の日"""
    return (now_utc - dt.timedelta(hours=1)).date() - dt.timedelta(days=1)


def add_days(st, days, ny_raw, now_utc, getter=None, log=print):
    """days（東京の日の並び）のうち、まだ数えていない日を古い順に足す。合図の日の1分足がまだ無ければそこで止める
    （RETRY_DAYS を過ぎたら「足りない日」にして先へ）→ 足した日"""
    last = ready_until(now_utc)
    todo = [d for d in days if d.isoformat() >= FWD_START and d <= last and d.isoformat() not in st["days"]]
    if not todo or done(st):
        return []
    moves = {key: E.last_moves(todo, ny_raw.get(key) or []) for _, _, key, _ in ARMS.values()}
    added = []
    for i, d in enumerate(todo):
        if done(st):
            break
        key_d = d.isoformat()
        ny = {key: moves[key][i] for key in moves}
        rec = {"ny": {k: (None if v is None else round(float(v), 6)) for k, v in ny.items()}, "trades": {}}
        sig = signals(ny)
        if sig:
            g = day_bars(d, getter)
            if isinstance(g, str) or g is None or live_bars(g) < N.MIN_LIVE:
                why = g if isinstance(g, str) else ("値が無い" if g is None else f"動いた足 {live_bars(g)} 本")
                if (last - d).days <= RETRY_DAYS:
                    log(f"⏸ {key_d}：合図 {sig} の日の1分足を待つ（{why}）")
                    break
                rec["missing"] = why
            else:
                rec["trades"] = trades_of(g, ny)
        st["days"][key_d] = rec
        after_day(st, key_d, list(rec["trades"]))
        added.append(key_d)
    return added


# ════════════════════ 数える・判定 ════════════════════

def values(st, arm):
    """数えた順に（日付, 費用後の損益率, 費用後の円, 取引）"""
    out = []
    for d in sorted(st["days"]):
        t = st["days"][d]["trades"].get(arm)
        if t:
            out.append((d, (t["p"] - COST) / t["e"], t["p"] - COST, t))
    return out


def measure(st, arm, cost_add=0.0):
    vals = values(st, arm)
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
    """その日に取引があった腕だけ：100回なら判定・25／50／75回なら見張り（はっきりマイナスなら止める）"""
    for arm in traded:
        if arm in st["verdicts"]:
            continue
        m = measure(st, arm)
        if m["n"] >= GOAL_N:
            st["verdicts"][arm] = judge(m, day)
        elif m["n"] in CHECKS:
            st["interim"].append({"day": day, "arm": arm, "n": m["n"], "mean": m["mean"], "hi": m["hi"]})
            if m["hi"] is not None and m["hi"] < 0:
                st["verdicts"][arm] = judge(m, day, interim=True)


def done(st):
    return all(arm in st["verdicts"] for arm in ARMS)


# ════════════════════ 出力 ════════════════════

def _p(x, d=3):
    return "—" if x is None else f"{x * 100:+.{d}f}％"


def _y(x, d=1):
    return "—" if x is None else f"{x:+.{d}f}円"


def render_md(st, now):
    days = sorted(st["days"])
    miss = [d for d in days if st["days"][d].get("missing")]
    L = ["# NR5F 前の晩にNYが大きく上げた翌朝、日経225を 9:00 に売る・前向きの記録（デモ）", "",
         f"更新: {now}（GitHub Actions）。事前登録＝`{PREREG}`「NR5F」（道具の指紋 `{code_sha()[:12]}`）。",
         f"数えるのは **{FWD_START} 以降の東京の日**だけ（一度数えた日は数え直さない）。値段は Dukascopy の日経225 の CFD の1分足（売値）、"
         "前の晩は Yahoo の日足の終値。**紙の上で数えるだけ＝実際の注文ではない**。", "",
         f"- 数えた東京の日：{len(days)}日（合図の日に1分足が足りず数えなかった日 {len(miss)}）",
         f"- 判定：腕ごとに **{GOAL_N}回で1回だけ**（95％の幅の下の端 > 0・円でもプラス・前半も後半もプラス）。25・50・75回では、はっきりマイナス（幅の上の端 < 0）のときだけ止める", "",
         "| 腕 | 回数 | 費用後（円／回） | 費用後（％） | 95％の幅 | 勝ち | 前半／後半 | ミニ1枚の合計 | 判定まで | 状態 |",
         "|---|---:|---:|---:|---|---:|---|---:|---|---|"]
    for arm in ARMS:
        m, vd = measure(st, arm), st["verdicts"].get(arm)
        state = ("✅ 前向きでもプラス" if vd["status"] == "plus" else "⏹ ストップ") if vd else "観察中"
        band = "—" if m["lo"] is None else f"{_p(m['lo'])}〜{_p(m['hi'])}"
        tot = sum(y for _, _, y, _ in values(st, arm)) * 100
        win = "—" if m["win"] is None else f"{m['win'] * 100:.0f}%"
        L.append(f"| {arm} {NAME_JA[arm]} | {m['n']} | {_y(m['yen'])} | {_p(m['mean'])} | {band} | {win} | "
                 f"{_p(m['early'])}／{_p(m['late'])} | {tot:+,.0f}円 | {m['n']}/{GOAL_N}回 | {state} |")
    L += ["", "## 読むための欄（判定しない）", ""]
    for arm in ARMS:
        c0, c11 = measure(st, arm, -COST), measure(st, arm, 5.0)
        vals = values(st, arm)
        big = [y for _, _, y, t in vals if t["chg"] > 0.02]
        L.append(f"- {arm}：費用0円 {_y(c0['yen'])}／回・費用11円 {_y(c11['yen'])}／回・前の晩が +2％より大きい日 {len(big)}回 "
                 f"{_y(float(np.mean(big)) if big else None)}／回・過去の検証（NR5）{BACKTEST[arm]}")
    both = [d for d in days if len(st["days"][d]["trades"]) == 2]
    L.append(f"- 2つの腕が同じ日に入った日：{len(both)}日（同じ取引を2回数えている＝2つを足して読まない）")
    if st.get("interim"):
        L.append("- 途中の見張り：" + "／".join(f"{x['arm']} {x['n']}回 {_p(x['mean'])}（{x['day']}）" for x in st["interim"]))
    for arm in ARMS:
        vd = st["verdicts"].get(arm)
        if vd:
            L.append(f"- **{arm} の判定**（{vd['decided_on']}）：{'✅ 前向きでもプラス' if vd['status'] == 'plus' else '⏹ ストップ'}・{vd['n']}回・"
                     f"費用後 {_y(vd['yen'])}（{_p(vd['mean'])}・{_p(vd['lo'])}〜{_p(vd['hi'])}）・{vd['reason']}")
    L += ["", "## 取引の記録（新しい順・最大40件）", "",
          "| 東京の日 | 腕 | 前の晩 | 入り | 入った値 | 出口 | 出た足 | 損益（費用後・円） |", "|---|---|---:|---|---:|---|---|---:|"]
    rows = []
    for d in days:
        for arm, t in sorted(st["days"][d]["trades"].items()):
            rows.append((d, arm, t))
    for d, arm, t in list(reversed(rows))[:40]:
        L.append(f"| {d} | {arm} | {t['chg'] * 100:+.2f}％ | {E.hm(t['j'])} 売り | {t['e']:,.0f} | {KIND_JA[t['kind']]} | "
                 f"{E.hm(t['x'])} | {t['p'] - COST:+.1f} |")
    if not rows:
        L.append("| — | — | — | — | — | — | — | まだ合図の日が無い |")
    if miss:
        L += ["", "- 数えなかった合図の日：" + "・".join(f"{d}（{st['days'][d]['missing']}）" for d in miss)]
    L += ["", "- 値段は CFD の売値で、大阪の先物の約定ではない。1分の中の順は分からない（同じ足で両方は損切り）",
          "- 2つの腕は1日に1回まで。15時より前に利確か損切りに届かなければ 14:59 の終値で手じまう", "", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def finalize(st):
    st["progress"] = {arm: measure(st, arm)["n"] for arm in ARMS}
    return st


def fetch_ny(fetch=None):
    import pandas as pd
    if fetch is None:
        import pillar_lab as P
        fetch = P.fetch
    out = {}
    for _, _, key, tk in ARMS.values():
        df = fetch(tk, "1d", start=NY_START)
        out[key] = [] if df is None or not len(df) else sorted(
            (x.date(), float(cv)) for x, cv in zip(pd.to_datetime(df.index), df["Close"]) if cv == cv)
    return out


def main(argv=None, now_utc=None, ny_raw=None, getter=None, closed=None, state=STATE, out_md=OUT_MD, root=None):
    check_registered(os.path.join(root or HERE, PREREG))
    st = load_state(state)
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    if not done(st):
        ny_raw = ny_raw if ny_raw is not None else fetch_ny()
        if any(len(v) < 20 for v in ny_raw.values()):
            print("🚨 前の晩の日足を取れなかった＝今回は数えない")
        else:
            days = tse_days(FWD_START, ready_until(now_utc), closed)
            added = add_days(st, days, ny_raw, now_utc, getter)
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
