# -*- coding: utf-8 -*-
"""取引の記録（trade_journal.py）の、決まりの紙 v6 の項目を Yahoo の5分足から計算する（PILLAR_PREREG.md「OJ」追記⑰）。
2026-12-01 オーナー「登録に進む」→ 数え方は「両方」＝取引の記録に v6 の ○×6つと「v6 ならどう出たか」を足す（判定は変えない）。

計算は機械の前向きと同じ部品（oj6.py）を使う＝入口の6つと出口の決まりは1か所だけに書いてある。
- 入口の6つ（run3・sync10・first_pull・age90・hl_ok・wick_ok）＝入る足より前に確定した足だけで見る（合図の足＝入る前の最後の足）
- 境目（None）＝Yahoo と業者の足のずれで答えが変わるとき：線を ±1pip ずらす・EMA10 を ±1pip ずらす・
  比べる値の差（15分足の実体・ヒゲと実体・高値と安値の更新）が 1pip 以内（11/24 に測った＝Yahoo と業者の足は9割が1pips 以内）
  線を作る足が10本より多く欠ける日・入るペアがユーロ円とポンド円でない取引は、6つとも空
- 入ったあと＝v6 の出口（命綱と見るペアの損切りの ma_hold・どちらかの端で利確・流れ・60分・始まりの5分前・発表）と
  買い増し（add1）が、オーナーが出るまでに来ていたか。入った足の次の足から、まるごと入っている足だけを見る（v4 の出口と同じ扱い）
  **書くだけ**＝足すときに見せない・平均は判定の日に読む表だけ。費用はオーナーが渡したスプレッド（無ければ売りと買い増しの pips は空）
しないもの: 入る所を知らせる・売買する
"""
import json

import numpy as np
import pandas as pd

import oj6

FLAGS = oj6.V6_FLAGS
FLAG_JP = {"run3": "勢い（15分足3本）", "sync10": "同時（10分以内）", "first_pull": "1回目の押し", "age90": "抜けて90分まで", "hl_ok": "直近の安値・高値", "wick_ok": "抜けた足のヒゲ"}
AFTER6 = ("v6_exit", "v6_exit_min", "v6_exit_pips", "v6_add", "v6_add_min")
TOL = 1.0
SHIFTS = (0.0, -1.0, 1.0)
EMA_SHIFTS = (0.0, -1.0, 1.0)
CAL = "economic-events.json"
JST = "Asia/Tokyo"


def to_ns(t):
    """日本時間（tz なし）→ UTC のナノ秒"""
    return int(pd.Timestamp(t).tz_localize(JST).tz_convert("UTC").value)


def frames(b5, so=None):
    """{ペア: [(秒, 始, 高, 安, 終)]} → oj6.build に渡す表（so＝足の始まりのスプレッド・値段の単位）"""
    out = {}
    for p in oj6.PAIRS:
        rows = sorted(b5.get(p) or [])
        idx = pd.DatetimeIndex(pd.to_datetime([r[0] for r in rows], unit="s", utc=True))
        df = pd.DataFrame([list(r[1:5]) for r in rows], columns=["open", "high", "low", "close"], index=idx, dtype=float)
        df["so"] = np.nan if so is None else so
        out[p] = df[~df.index.duplicated(keep="last")]
    return out


def _day(b5, t_open, so=None):
    day = t_open.strftime("%Y-%m-%d")
    D = oj6.build(frames(b5, so), day, day)
    return D, D["days"].get(day)


def _line(leg, z, k, s):
    if leg[z]["L"][k] is None or not np.isfinite(leg[z]["L"][k]):
        return None, None
    L = float(leg[z]["L"][k])
    return round(L, 5), round(L + s * float(leg[z]["ex"][k]) * oj6.PIP[z], 5)


def analyze(b5, pair, side, t_open):
    """5分足（入る足より前だけを使う）と注文の行 → {flags6, own_line, own_ext, watch, watch_line, watch_ext}。純関数"""
    pair, s = pair.upper(), 1 if side.lower() == "buy" else -1
    out = {"flags6": {k: None for k in FLAGS}, "own_line": None, "own_ext": None, "watch": oj6.OTHER.get(pair), "watch_line": None, "watch_ext": None}
    if pair not in oj6.CROSS:
        return out
    j0 = to_ns(t_open)
    j0 -= j0 % oj6.BAR
    past = {p: [b for b in (b5.get(p) or []) if b[0] * 10 ** 9 < j0] for p in oj6.PAIRS}
    D, rows = _day(past, t_open)
    if rows is None or len(rows) < 2 or oj6.short_day(D, rows):
        return out
    if int(D["t"][int(rows[-1])]) + oj6.BAR != j0:
        return out                                     # 合図の足（入る足の1本前）が3ペアとも欠けた＝時刻がずれるので空
    k = len(rows) - 1
    vals = {x: set() for x in FLAGS}
    leg0 = None
    for sh in SHIFTS:
        leg = {z: oj6.leg_path(D, z, rows, s, sh) for z in oj6.PAIRS}
        leg0 = leg0 or leg
        for es in EMA_SHIFTS:
            f = oj6.flags6(D, rows, leg, pair, s, k, tol=TOL, ema_shift=es, shift=sh)
            for x in FLAGS:
                vals[x].add(f[x])
    out["flags6"] = {x: (next(iter(v)) if len(v) == 1 else None) for x, v in vals.items()}
    out["own_line"], out["own_ext"] = _line(leg0, pair, k, s)
    out["watch_line"], out["watch_ext"] = _line(leg0, out["watch"], k, s)
    return out


def after(b5, pair, side, entry, spread, t_open, t_close, rec, events=None):
    """入ってから出るまで → v6 の出口（種類・分・pips〔買い増しを合わせた合計・費用後〕）と買い増し。書くだけ。取れなければ空"""
    out = {k: None for k in AFTER6}
    rec = rec or {}
    if rec.get("own_line") is None or rec.get("watch_line") is None or rec.get("watch_ext") is None or rec.get("own_ext") is None:
        return out
    import trade_journal as T          # ロンドンの始まりの時刻は記録の道具が持つ（読み込みが輪にならないよう、使うときに読む）
    pair, s, pv = pair.upper(), 1 if side.lower() == "buy" else -1, oj6.PIP[pair.upper()]
    so = None if spread is None else spread * pv
    D, rows = _day(b5, t_open, 0.0 if so is None else so)
    if rows is None:
        return out
    j0 = to_ns(t_open)
    j0 -= j0 % oj6.BAR
    hit = np.flatnonzero(D["t"] == j0)
    if not len(hit) or hit[0] < 1:
        return out
    j = int(hit[0])
    stop = rec["own_line"] - s * oj6.OUT_PIPS * pv
    tr = {"pair": pair, "watch": oj6.OTHER[pair], "s": s, "j": j, "win": "before" if T.london_phase(t_open) == "before" else "after",
          "entry": entry, "stop": stop, "w": s * (entry - stop), "q_stop": rec["watch_line"] - s * oj6.OUT_PIPS * oj6.PIP[oj6.OTHER[pair]],
          "q_ext": rec["watch_ext"], "own_ext": rec["own_ext"]}
    if tr["w"] <= 0:
        return out
    E_ = oj6.prep_events(D, oj6.NO_EVENTS if events is None else events)
    x = oj6.exit6(D, tr, E_, start=j + 1, until=to_ns(t_close))
    if x is None:
        return out
    a = oj6.add_of(D, tr, x, bid_entry=entry - (so or 0.0) if s > 0 else entry, start=j + 1)
    m0 = to_ns(t_open) // 10 ** 9
    m0 -= m0 % 60
    out.update(v6_exit=x["exit"], v6_add=a is not None, v6_add_min=None if a is None else int((a["t"] // 10 ** 9 - m0) // 60))
    if x["exit"] != "none":
        out["v6_exit_min"] = int((int(D["t"][x["k"]]) // 10 ** 9 - m0) // 60)
        pips = x["pips"] + (s * (x["px"] - a["px"]) / pv if a else 0.0)
        out["v6_exit_pips"] = None if (spread is None and (s < 0 or a)) else round(pips, 1)
    return out


def report(r):
    return "  v6 の項目（空＝境目か足が足りない）：" + "・".join(f"{FLAG_JP[k]} {mark(r['flags6'][k])}" for k in FLAGS)


def mark(v):
    return "○" if v is True else "×" if v is False else "空"


def load_after(pair, t_open, t_close):
    """入る4日前から出た足まで、3ペアの5分足（Yahoo）。取れなければ空"""
    import trade_fill as F
    a, b = to_ns(t_open) // 10 ** 9 - 4 * 86400, to_ns(t_close) // 10 ** 9 + oj6.BAR // 10 ** 9
    try:
        return {p: F.fetch(p, "5m", a, b, tries=2) for p in oj6.PAIRS}
    except F.FillError:
        return {}


def load_events(path=CAL):
    """サイトの指標カレンダー → 発表（機械の前向きと同じ）。読めなければ発表なし"""
    try:
        with open(path, encoding="utf-8") as fh:
            return oj6.events_of(json.load(fh))
    except (OSError, ValueError):
        return oj6.NO_EVENTS
