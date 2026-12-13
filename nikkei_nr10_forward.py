# -*- coding: utf-8 -*-
"""NR10F 日経225先物：日中の引けで買い、次の東証の日の 8:45 の寄りで売る（平日の晩だけ）を、登録した日より後の晩だけで確かめる
前向きの記録（デモ＝紙の上で数えるだけ・実際の注文ではない）。
2026-12-13 登録・オーナー「日経平均先物を引けで買って翌朝の寄りで売るパターンを検証してください」。
PILLAR_PREREG.md「NR10」（前向き NR10F の決まりを結果の前に固定）と「NR10F」（道具の指紋）。

決まり（NR10 とまったく同じ数え方＝nikkei_overnight_lab.py の関数をそのまま呼ぶ）：東証の日 d の次の暦の日が東証の日のときだけ
（月〜木の引け・金曜と連休の前は持たない）、d の日中の引け（15:15・2024-11-05 から 15:45）の直前15分で最後に動いた1分足の終値で買い、
次の東証の日の 8:45〜8:49 で最初に動いた1分足の始値で売る。費用 1点／回。値段は Dukascopy の JPN.IDX/JPY の1分足（売値）。
入る値と出る値は、どちらも **UTC の日 d のファイル**にある（15:44 JST＝6:44 UTC・次の日の 8:45 JST＝23:45 UTC）＝1晩に1ファイル。
- 数えるのは **FWD_START 以降の東証の日の引けに入る晩**だけ。一度記録した晩は数え直さない。
- 判定：始めて **3年**たった日に1回だけ（費用後の平均がプラスで片側 p < 0.05）。途中 **250晩・500晩**で、費用後の平均の
  95％の幅の上の端がマイナスなら「✕ 費用後マイナス」で止める。プラスの側で早く決めることはしない。
- その晩のファイルが取れない・入る値か出る値が無いときは、RETRY_DAYS までは待って取り直し、過ぎたら「数えなかった晩」（NR10 と同じ）。
- 🆕 追記①（2026-12-13・最初の晩を数える前・オーナー「10年に一度の大暴落で死ぬ可能性があるので損切りは必要」）：**1％ の損切りの線**を
  読むだけ（判定しない）で並べる。入る値の 1％ 下・夜間立会の間だけ・NR11（nikkei_overnight_stop_lab.py）の window／first_hit
  をそのまま呼ぶ（窓なら始値・滑り 5点）。判定と途中の止めは損切りなしのまま何も変えない。
- 🆕 追記②（2026-12-13 夜・最初の晩を数える前・オーナー「月曜日の晩だけ持つパターンも前向きで検証してください」）：**Q2＝月曜の晩だけ**
  （入る日が月曜で、次の暦の日〔火曜〕が東証の日の晩）を、同じ晩・同じ値段の記録から別に判定する。判定の仕方は Q1 と同じ
  （3年で1回・片側 p < 0.05）・途中の見張りは月曜の晩 50・100晩（はっきりマイナスのときだけ止める）。どちらかが止まっても、
  もう一方の判定が出るまで晩は数え続ける（止まった側の数字は止まった晩までで固める）。1％ の損切りの線は Q2 でも読むだけ。
- 🆕 追記③（2026-12-13 夜・最初の晩を数える前・オーナー「木曜日の晩を外したパターンも前向きで検証してください」）：**Q3＝木曜の晩を外す**
  （入る日が月・火・水曜の晩）を、同じ記録から別に判定する。判定の仕方は Q1 と同じ・途中の見張りは 200・400晩。
  すべての判定（Q1〜Q3）が出るまで晩は数え続ける。
- 🆕 追記④（2026-12-13 夜・最初の晩を数える前・オーナー「木曜日だけ条件を逆にして買い売りを逆にして。検証してみてください」）：
  **Q4＝月・火・水曜の晩は買い、木曜の晩だけ売り**（木曜の引けで売り、次の東証の日の 8:45 の寄りで買い戻す）を、同じ記録から
  別に判定する。判定の仕方は Q1 と同じ・途中の見張りは 250・500晩。売りの晩の 1％ の損切りの線（読むだけ）は入る値の 1％ 上
  （夜間立会の間に高値が届いた最初の足・窓なら始値・滑り 5点。NR11 の window／first_hit を値の向きを裏返した置き場で呼ぶ）。

⚠️ 決まりは PILLAR_PREREG.md「NR10」「NR10F」「NR10F 追記①」〜「NR10F 追記④」と下の定数に固定。道具の指紋（このファイル＋NR11 の1つ＋NR10 の2つ）が
登録の文に無ければ数えない。
⚠️ 出力（nikkei-nr10-forward.json / .md）は GitHub 側で生成＝手元から送らない（SYNC禁忌）。積み上げた記録と判定を持つ＝古い版で上書きしない。
研究の記録で、投資助言ではありません。

実行: python nikkei_nr10_forward.py   （Actions の nikkei-nr10-forward.yml から平日に）
"""
import datetime as dt
import hashlib
import json
import lzma
import math
import os
import sys

import numpy as np

import nikkei_overnight_lab as L
import nikkei_overnight_stop_lab as S
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "NR10F"
KEY = "Q1"                         # 判定の名前（検証済みリストでは NR10F-Q1）＝平日の晩ぜんぶ
KEY_MON = "Q2"                     # 🆕 追記② 月曜の晩だけ（検証済みリストでは NR10F-Q2）
KEY_NOTHU = "Q3"                   # 🆕 追記③ 木曜の晩を外す＝月・火・水曜の晩（検証済みリストでは NR10F-Q3）
KEY_REV = "Q4"                     # 🆕 追記④ 月・火・水曜の晩は買い・木曜の晩だけ売り（検証済みリストでは NR10F-Q4）
THU_SHORT = "thu_short"            # 読むだけの欄：木曜の晩の売りだけ（判定しない・Q4 の判定の日で固める）
TITLES = {KEY: "日経225先物：日中の引けで買い、次の東証の日の 8:45 の寄りで売る（平日の晩だけ・費用 1点）",
          KEY_MON: "日経225先物：月曜の日中の引けで買い、火曜の 8:45 の寄りで売る（月曜の晩だけ・火曜が休みなら持たない・費用 1点）",
          KEY_NOTHU: "日経225先物：月・火・水曜の日中の引けで買い、次の東証の日の 8:45 の寄りで売る（木曜の晩を外す・次の日が休みなら持たない・費用 1点）",
          KEY_REV: "日経225先物：月・火・水曜の晩は引けで買い・木曜の晩だけ引けで売り、次の東証の日の 8:45 の寄りで手じまう（次の日が休みなら持たない・費用 1点）"}
Q_DAYS = {KEY: None, KEY_MON: (0,), KEY_NOTHU: (0, 1, 2), KEY_REV: None, THU_SHORT: (3,)}   # 入る日の曜日（None＝平日の晩ぜんぶ）
SHORT_DAYS = {KEY_REV: (3,), THU_SHORT: (3,)}                # 売りで数える曜日（ほかは買い）
FREEZE_WITH = {THU_SHORT: KEY_REV}                            # 読むだけの欄を、どの判定の日で固めるか
STATE, OUT_MD = "nikkei-nr10-forward.json", "nikkei-nr10-forward.md"
CODE_FILES = ("nikkei_nr10_forward.py",) + S.CODE_FILES   # 2026-12-13 追記①で NR11 の道具（損切りの当たり方）を足した
FWD_START = "2026-12-14"           # 登録（2026-12-13・日曜）の次の東証の日の引けに入る晩から
COST = L.COST                      # 1点／回（板寄せと手数料＝NR10 と同じ）
YEARS = 3                          # 判定は始めて3年で1回だけ
CHECKS = (250, 500)                # 途中の見張り（はっきりマイナスのときだけ止める）
CHECKS_MON = (50, 100)             # 🆕 追記② Q2（月曜の晩だけ）の途中の見張り（3年で約140晩）
CHECKS_NOTHU = (200, 400)          # 🆕 追記③ Q3（木曜の晩を外す）の途中の見張り（3年で約430晩）
Q_CHECKS = {KEY: CHECKS, KEY_MON: CHECKS_MON, KEY_NOTHU: CHECKS_NOTHU, KEY_REV: CHECKS}   # 🆕 追記④ Q4 は Q1 と同じ 250・500晩
Z_ONE = 1.6448536269514722         # 片側 p < 0.05
Z_CI = 1.959963984540054           # 95％の幅
STOP_PCT = 1.0                     # 🆕 追記① 読むだけの損切りの線（入る値の 1％ 下・夜間立会の間だけ・NR11 の window／first_hit）
SLIP = S.SLIP                      # 損切りで出たときの滑り 5点（NR11 と同じ）
ADDENDA = "「NR10F 追記①」〜「NR10F 追記④」"   # 出力の1行目の案内（追記を足したらここも直す＝テストが見張る）
RETRY_DAYS = 10                    # その晩のファイルか値が無ければ、この日数までは待って取り直す（過ぎたら「数えなかった晩」）
BACKTEST = ("NR10（2021〜2026年・同じデータの測り直し）：平日の晩 1,097晩・費用後 +21.0点／晩（+0.056％・t 1.70・片側 p 0.045）・"
            "2年ごと +0.029／+0.026／+0.118％・曜日では月曜の晩 +106.6点（t 4.22）・火〜木の晩は合わせて約 −5点")
BACKTEST_MON = ("NR10 の曜日の表（読むだけ・5つの曜日から見て選んだ）：月曜の晩 253晩・費用後 +106.6点／晩（+0.285％・t 4.22）・勝ち 63％・"
                "いちばん悪い晩 −2.19％・いちばん深い落ち込み 4,088点（火〜木は合わせて約 −5点）。NR11 の 1％ の損切りでは +98.9点・いちばん悪い晩 −1.11％・"
                "落ち込み 4,993点（月曜の晩は損切りで落ち込みが小さくならない）。ほぼ同じ形を NR9F の腕 A1（CFD の月曜 14:59→次の日 9:00・費用 14円）でも数えている＝独立ではない")
BACKTEST_NOTHU = ("NR10 の曜日の表を合わせた数字（読むだけ・木曜がいちばん悪いのを見てから外した）：月・火・水曜の晩 817晩・費用後 +41.9点／晩"
                  "（+0.101％・t 2.63）・勝ち 54％・いちばん悪い晩 −4.77％。ただし**火・水曜だけでは +12.8点（t 0.41）＝強さのほとんどは月曜**。"
                  "外した木曜の晩は 280晩・−39.9点（t −1.14＝偶然と区別できない大きさ）・NR10 のいちばん悪い晩 −6.38％ は木曜。"
                  "NR11 の 1％ の損切りでは +35.7点・いちばん悪い晩 −1.58％・切られた晩 154")
BACKTEST_REV = ("NR10 の曜日の表からの見積もり（読むだけ・木曜が悪いのを見てから売りにした）：木曜の晩の売りは 280晩・費用後 約 +37.9点／晩"
                "（約 +0.069％・t 約 1.05＝偶然と区別できない）。**木曜の晩の真ん中の値は買いで +10.1点＝ふつうの木曜は売りが負け**、"
                "平均がマイナスなのは大きく下げた晩（2026-11-05 の −6.38％＝−3,880点だけで木曜の損の約35％）のため。"
                "月・火・水曜の買いと合わせると 1,097晩・約 +40.8点／晩（約 +0.093％・t 約 2.80）。"
                "**売りは上の窓に弱い**（NR10 のいちばん良かった晩は +10.31％。木曜の晩なら売りでその分負ける）")
BACKTEST_STOP = ("NR11（同じ 1,097晩・7段階から見て選んだ）：1％ の損切りで費用後 +20.0点／晩（なし +21.0）・いちばん深い落ち込み 4,908点"
                 "（なし 9,682）・いちばん悪い晩 −1.58％（なし −6.38％）・切られた晩 22％")


# ════════════════════ 記録 ════════════════════

def empty_state():
    return {"registered": CID, "kind": "forward", "fwd_start": FWD_START, "unit": "pct", "cost_pts": COST,
            "goal": f"{YEARS}年＝{end_day().isoformat()} に判定", "titles": dict(TITLES),
            "stop_read_pct": STOP_PCT, "slip_pts": SLIP, "verdicts": {}, "nights": {}, "interim": [], "runs": []}


def load_state(path=STATE):
    try:
        with open(path, encoding="utf-8") as fh:
            st = json.load(fh)
    except FileNotFoundError:
        return empty_state()
    if st.get("fwd_start") != FWD_START or st.get("registered") != CID or st.get("cost_pts") != COST:
        raise SystemExit(f"🚨 {path} の開始日か費用が登録と違う＝上書きしない")
    if "stop_read_pct" not in st:                  # 追記①の前の記録：まだ数えた晩が無いときだけ、損切りの線を足してよい
        if any("e" in r for r in st.get("nights", {}).values()):
            raise SystemExit(f"🚨 {path} に損切りの線を足す前に数えた晩がある＝上書きしない")
        st.update(stop_read_pct=STOP_PCT, slip_pts=SLIP)
    if st.get("stop_read_pct") != STOP_PCT or st.get("slip_pts") != SLIP:
        raise SystemExit(f"🚨 {path} の損切りの線が登録と違う＝上書きしない")
    have = set(st.get("titles") or {})
    if have != set(TITLES):                        # 追記②〜④の前の記録：まだ数えた晩が無いときだけ、判定（Q2・Q3）を足してよい
        if any("e" in r for r in st.get("nights", {}).values()) or KEY not in have or not have <= set(TITLES) or st["verdicts"]:
            raise SystemExit(f"🚨 {path} の判定の種類が登録と違う（数えた晩のあとで判定は足さない）＝上書きしない")
    st["titles"] = dict(TITLES)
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


# ════════════════════ 晩 ════════════════════

def _closed(closed):
    if closed is None:
        import morning_brief as MB
        closed = MB.tse_closed
    return closed


def end_day():
    s = dt.date.fromisoformat(FWD_START)
    try:
        return s.replace(year=s.year + YEARS)
    except ValueError:                             # 2月29日
        return s.replace(year=s.year + YEARS, day=28)


def ready_until(now_utc):
    """UTC の日のファイルが締まって1時間たった、いちばん新しい UTC の日（＝その日の引けに入った晩の出口まである）"""
    return (now_utc - dt.timedelta(hours=1)).date() - dt.timedelta(days=1)


def night_prices(d, getter=None):
    """東証の日 d の晩（d の引け → 次の暦の日の 8:45）の (入る値, 入った分, 出る値, 出た分, 1％ の損切り) ／ 文字列（取れない・値が無い理由）。
    1％ の損切り＝NR11 の first_hit（夜間立会の間の動いた足で安値が入る値の 1％ 下以下になった最初の足 → (値〔滑りの前〕, 分, 窓か)）か None"""
    if getter is None:
        import gold_bars as G
        getter = lambda day: G.get("BID", day, sym=N.SYM)   # noqa: E731
    body = getter(d)
    if isinstance(body, str):
        return body
    try:
        g = L.day_full(lzma.decompress(body) if body else b"")
    except (lzma.LZMAError, ValueError):
        return "読めないファイル"
    if g is None:
        return "値が無い"
    grid = L.Grid({"dates": np.array([N.ymd(d)], dtype=np.int64), **{k: a.reshape(1, L.M_DAY) for k, a in zip("ohlcv", g)}})
    n = d + dt.timedelta(1)
    e, x = L.point(grid, "E", d, n), L.point(grid, "X", d, n)
    if e is None:
        return "入る値が無い"
    if x is None:
        return "出る値が無い"
    return (e[0], e[1], x[0], x[1], S.first_hit(S.window(grid, d), e[0] * (1 - STOP_PCT / 100)),
            short_hit(grid, d, e[0] * (1 + STOP_PCT / 100)))


def short_hit(grid, d, line):
    """売りの損切り（入る値の 1％ 上）に当たった最初の足 → (値〔滑りの前〕, 日本時間の分, 窓か) ／ None。
    値の向きを裏返した置き場（始値→−始値・安値→−高値）で NR11 の window／first_hit をそのまま呼ぶ＝高値が線以上になった最初の動いた足・
    その足の始値が線以上なら始値（窓）・そうでなければ線の値"""
    B = grid.B
    flip = L.Grid({"dates": B["dates"], "o": -B["o"], "h": -B["l"], "l": -B["h"], "c": -B["c"], "v": B["v"]})
    h = S.first_hit(S.window(flip, d), -line)
    return None if h is None else (-h[0], h[1], h[2])


def add_nights(st, now_utc, getter=None, closed=None, log=print):
    """FWD_START からの東証の日のうち、まだ記録していない晩を古い順に足す。値がまだ無ければそこで止める → 足した晩"""
    closed = _closed(closed)
    last = ready_until(now_utc)
    d, added = dt.date.fromisoformat(FWD_START), []
    while d <= last and not done(st):
        key = d.isoformat()
        if closed(d) or key in st["nights"]:
            d += dt.timedelta(1)
            continue
        if d >= end_day():
            time_up(st, key)
            break
        nxt = d + dt.timedelta(1)
        if closed(nxt):
            st["nights"][key] = {"skip": "weekend" if d.weekday() == 4 else "holiday"}
            added.append(key)
            d = nxt
            continue
        got = night_prices(d, getter)
        if isinstance(got, str):
            if (last - d).days <= RETRY_DAYS:
                log(f"⏸ {key}：1分足を待つ（{got}）")
                break
            st["nights"][key] = {"missing": got}
        else:
            e, em, x, xm, h, hs = got
            st["nights"][key] = {"e": round(float(e), 3), "em": int(em), "x": round(float(x), 3), "xm": int(xm),
                                 "s1": None if h is None else [round(float(h[0]), 3), int(h[1]), bool(h[2])]}
            if d.weekday() in SHORT_DAYS[KEY_REV]:          # 売りで数える晩（木曜）だけ、売りの損切りの当たりも残す
                st["nights"][key]["s1s"] = None if hs is None else [round(float(hs[0]), 3), int(hs[1]), bool(hs[2])]
        added.append(key)
        after_night(st, key)
        d = nxt
    return added


# ════════════════════ 数える・判定 ════════════════════

def night_pts(r, cost=COST, stop=False, slip=SLIP, short=False):
    """1晩の費用後の点。stop＝1％ の損切りの線（買い：切られた晩は 値−滑り−入る値−費用／売り：入る値−（値＋滑り）−費用・
    切られなければ寄りで）。short＝売りで数える（入る値−出る値−費用）"""
    if short:
        if stop and "s1s" not in r:
            raise ValueError("売りの損切りの記録が無い晩")
        h = r.get("s1s") if stop else None
        return (r["e"] - r["x"] - cost) if not h else (r["e"] - (h[0] + slip) - cost)
    h = r.get("s1") if stop else None
    return (r["x"] - r["e"] - cost) if not h else (h[0] - slip - r["e"] - cost)


def is_short(key, q):
    return dt.date.fromisoformat(key).weekday() in SHORT_DAYS.get(q, ())


def in_q(key, q):
    """その晩が判定 q に入るか（Q1＝平日の晩ぜんぶ・Q2＝入る日が月曜の晩だけ・Q3＝入る日が月・火・水曜の晩）"""
    days = Q_DAYS[q]
    return days is None or dt.date.fromisoformat(key).weekday() in days


def done(st):
    return all(q in st["verdicts"] for q in TITLES)


def values(st, cost=COST, stop=False, q=KEY):
    """判定 q に入る晩の順に（日付, 費用後の損益率, 費用後の点, 切られたか）。判定が出た q は、判定の晩までで固める"""
    vd, out = st["verdicts"].get(FREEZE_WITH.get(q, q)), []
    for k in sorted(st["nights"]):
        r = st["nights"][k]
        if "e" in r and k >= FWD_START and in_q(k, q) and (vd is None or k <= vd["decided_on"]):
            sh = is_short(k, q)
            pts = night_pts(r, cost, stop, short=sh)
            out.append((k, pts / r["e"], pts, bool(stop and r.get("s1s" if sh else "s1"))))
    return out


def measure(st, cost=COST, stop=False, q=KEY):
    vals = values(st, cost, stop, q)
    pc = np.array([v[1] for v in vals])
    pts = np.array([v[2] for v in vals])
    n = len(pc)
    cum = np.cumsum(pts) if n else np.array([])
    dd = float(np.max(np.maximum.accumulate(np.concatenate([[0.0], cum]))[1:] - cum)) if n else 0.0
    out = {"n": n, "mean": float(pc.mean()) if n else None, "pts": float(pts.mean()) if n else None, "se": None, "t": None,
           "p": None, "win": float(np.mean(pts > 0)) if n else None, "worst": float(pc.min()) if n else None,
           "sum_pts": float(pts.sum()) if n else 0.0, "max_dd_pts": dd,
           "stopped": sum(1 for v in vals if v[3])}
    if n >= 2:
        se = float(pc.std(ddof=1)) / math.sqrt(n)
        t = (out["mean"] / se) if se > 0 else 0.0
        out.update(se=se, t=t, p=0.5 * math.erfc(t / math.sqrt(2)))
    return out


def judge(m, day, why=None):
    """→ 判定。why＝"interim"（途中の見張り）／None（3年）"""
    se = m["se"]
    base = {"decided_on": day, "n": m["n"], "mean": m["mean"], "pts": m["pts"], "t": m["t"], "p": m["p"],
            "lo": None if se is None else m["mean"] - Z_CI * se, "hi": None if se is None else m["mean"] + Z_CI * se}
    if why == "interim":
        return dict(base, status="stop", reason=f"✕ 費用後マイナス（途中の見張り {m['n']}晩で95％の幅の上の端がマイナス）")
    if m["t"] is not None and m["mean"] > 0 and m["t"] > Z_ONE:
        return dict(base, status="plus", reason="✅ 前向きでも費用後プラス（片側 p < 0.05）")
    if m["mean"] is None:
        return dict(base, status="stop", reason="✕ 数えた晩が無い")
    if m["mean"] <= 0:
        return dict(base, status="stop", reason="✕ 費用後マイナス")
    return dict(base, status="stop", reason="✕ 偶然と区別できない（片側 p ≥ 0.05）")


def after_night(st, day):
    """判定 q に入る晩が途中の見張りの数（Q1＝250・500晩／Q2＝50・100晩／Q3＝200・400晩）に届いた晩：
    95％の幅の上の端がマイナスならその q だけ止める"""
    if "e" not in st["nights"].get(day, {}):
        return
    for q, checks in Q_CHECKS.items():
        if q in st["verdicts"] or not in_q(day, q):
            continue
        m = measure(st, q=q)
        if m["n"] in checks:
            hi = None if m["se"] is None else m["mean"] + Z_CI * m["se"]
            st["interim"].append({"q": q, "day": day, "n": m["n"], "mean": m["mean"], "hi": hi})
            if hi is not None and hi < 0:
                st["verdicts"][q] = judge(m, day, "interim")


def time_up(st, day):
    """始めて3年たった日：そこまでの晩で1回だけ判定（まだ判定の無い q ごと）"""
    for q in TITLES:
        if q not in st["verdicts"]:
            st["verdicts"][q] = judge(measure(st, q=q), day)


# ════════════════════ 出力 ════════════════════

def _p(x, d=3):
    return "—" if x is None else f"{x * 100:+.{d}f}％"


def _hm(jm):
    return f"{jm // 60}:{jm % 60:02d}"


WD = "月火水木金土日"


def _line(name, x, state):
    tt = "—" if x["t"] is None else f"{x['t']:+.2f}"
    win = "—" if x["win"] is None else f"{x['win'] * 100:.0f}%"
    pts = "—" if x["pts"] is None else f"{x['pts']:+.1f}点"
    return (f"| {name} | {x['n']} | {pts} | {_p(x['mean'])} | {tt} | {win} | {_p(x['worst'], 2)} | {x['sum_pts']:+,.0f} | "
            f"{x['max_dd_pts']:,.0f} | {state} |")


def _block(st, q, extra=()):
    """判定 q の2行の表（損切りなし＝判定・1％ の損切り＝読むだけ）と、判定・途中の見張り・費用を変えた数字。
    extra＝(名前, 読むだけの欄の q) を表に足す"""
    m, ms, vd = measure(st, q=q), measure(st, stop=True, q=q), st["verdicts"].get(q)
    state = ("✅ 前向きでもプラス" if vd["status"] == "plus" else "⏹ ストップ") if vd else "観察中"
    out = ["| 線 | 数えた晩 | 費用後（点／晩） | 費用後（％） | t | 勝ち | いちばん悪い晩 | 合計（点） | いちばん深い落ち込み（点・1枚） | 状態 |",
           "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
           _line("損切りなし（判定）", m, state),
           _line(f"{STOP_PCT:g}％ の損切り（読むだけ）", ms, f"切られた晩 {ms['stopped']}")]
    for name, rq in extra:
        out += [_line(f"{name}（読むだけ）", measure(st, q=rq), "—"),
                _line(f"{name}・{STOP_PCT:g}％ の損切り（読むだけ）", measure(st, stop=True, q=rq), f"切られた晩 {measure(st, stop=True, q=rq)['stopped']}")]
    out.append("")
    c0, c14 = measure(st, 0.0, q=q), measure(st, 14.0, q=q)
    s0 = "—" if c0["pts"] is None else f"{c0['pts']:+.1f}点"
    s14 = "—" if c14["pts"] is None else f"{c14['pts']:+.1f}点"
    out.append(f"- 読むだけ：費用0点 {s0}／晩・費用14点（CFD の見込み） {s14}／晩")
    if vd:
        out.append(f"- **判定**（{vd['decided_on']}）：{vd['reason']}・{vd['n']}晩・費用後 {_p(vd['mean'])}（{_p(vd['lo'])}〜{_p(vd['hi'])}）")
    seen = [x for x in st.get("interim") or [] if x.get("q", KEY) == q]
    if seen:
        out.append("- 途中の見張り：" + "／".join(f"{x['n']}晩 {_p(x['mean'])}（{x['day']}）" for x in seen))
    return out


def render_md(st, now):
    nights = {k: r for k, r in st["nights"].items() if k >= FWD_START}
    miss = sorted(k for k, r in nights.items() if r.get("missing"))
    L_ = ["# NR10F 日経225先物：日中の引けで買い、次の朝の寄り（8:45）で売る・前向きの記録（デモ）", "",
          f"更新: {now}（GitHub Actions）。事前登録＝`{PREREG}`「NR10」「NR10F」{ADDENDA}（道具の指紋 `{code_sha()[:12]}`）。",
          f"数えるのは **{FWD_START} 以降の東証の日の引けに入る平日の晩**だけ（一度数えた晩は数え直さない）。値段は Dukascopy の日経225 の CFD の"
          "1分足（売値）を大阪の先物の時刻で読む。**紙の上で数えるだけ＝実際の注文ではない**。**金曜と連休の前の晩は持たない**。", "",
          f"- 判定：Q1（平日の晩ぜんぶ）・Q2（月曜の晩だけ）・Q3（木曜の晩を外す）をそれぞれ、始めて3年（**{end_day().isoformat()}**）に1回だけ"
          f"（費用 {COST:g}点／回のあとの平均がプラスで片側 p < 0.05）。途中は Q1 が {'・'.join(str(c) for c in CHECKS)}晩・"
          f"Q2 が月曜の晩 {'・'.join(str(c) for c in CHECKS_MON)}晩・Q3 が {'・'.join(str(c) for c in CHECKS_NOTHU)}晩で、"
          "はっきりマイナス（95％の幅の上の端 < 0）のときだけその判定を止める。Q2 の晩は Q3 の、Q3 の晩は Q1 の一部＝3つは独立ではない。"
          "Q4（木曜の晩だけ売り）は Q3 と同じ買いの晩に、木曜の売りを足したもの（途中の見張りは 250・500晩）",
          f"- 🛡️ **{STOP_PCT:g}％ の損切りの線（読むだけ・判定しない）**：同じ晩・同じ入る値で、夜間立会の間（17:00〜翌 6:00）に入る値の {STOP_PCT:g}％ 下に"
          f"当たったらそこで手じまう（窓なら始値・滑り {SLIP:g}点）。夜間立会の外（引け〜17:00・6:00〜8:45）の下げは守れない", "",
          f"## Q1 平日の晩ぜんぶ（{TITLES[KEY]}）", ""]
    L_ += _block(st, KEY)
    L_ += [f"- {BACKTEST}", f"- {BACKTEST_STOP}", "",
           f"## Q2 月曜の晩だけ（{TITLES[KEY_MON]}・2026-12-13 追記②）", ""]
    L_ += _block(st, KEY_MON)
    L_ += [f"- {BACKTEST_MON}", "- 3年で数えられる月曜の晩は約140晩（月曜か火曜が祝日の週は持たない）", "",
           f"## Q3 木曜の晩を外す（{TITLES[KEY_NOTHU]}・2026-12-13 追記③）", ""]
    L_ += _block(st, KEY_NOTHU)
    L_ += [f"- {BACKTEST_NOTHU}", "- 3年で数えられる月・火・水曜の晩は約430晩", "",
           f"## Q4 木曜の晩だけ売り（{TITLES[KEY_REV]}・2026-12-13 追記④）", "",
           f"- 売りの晩の 🛡️ 損切りの線は入る値の {STOP_PCT:g}％ **上**（夜間立会の間に高値が届いたら買い戻す・窓なら始値・滑り {SLIP:g}点）", ""]
    L_ += _block(st, KEY_REV, extra=(("木曜の晩の売りだけ", THU_SHORT),))
    L_ += [f"- {BACKTEST_REV}", "- 3年で数えられる晩は約580晩（うち木曜の晩 約145晩）",
           "", "## 晩の記録（新しい順・最大40件）", "",
           f"| 引けの日 | 曜日 | 入った値 | 入った時刻 | 出た値 | 出た時刻 | 損益（費用後・点） | {STOP_PCT:g}％ の損切り |",
           "|---|---|---:|---|---:|---|---:|---|"]
    rows = [(k, r) for k, r in sorted(nights.items(), reverse=True) if "e" in r][:40]
    for k, r in rows:
        h = r.get("s1")
        when = "" if not h else (("次の日 " if h[1] >= 1440 else "") + _hm(h[1] % 1440))
        cut = "当たらず" if not h else f"{'窓で ' if h[2] else ''}{when} に {h[0]:,.0f} で切られた（{night_pts(r, stop=True):+.1f}点）"
        wd = WD[dt.date.fromisoformat(k).weekday()]
        tag = "・".join(q for q in (KEY_MON, KEY_NOTHU) if in_q(k, q)) or ("Q4 は売り" if is_short(k, KEY_REV) else "")
        if is_short(k, KEY_REV) and "s1s" in r:
            hs = r["s1s"]
            ws = "" if not hs else (("次の日 " if hs[1] >= 1440 else "") + _hm(hs[1] % 1440))
            cs = "当たらず" if not hs else f"{'窓で ' if hs[2] else ''}{ws} に {hs[0]:,.0f} で切られた（{night_pts(r, stop=True, short=True):+.1f}点）"
            cut = f"買い：{cut}／売り（Q4・{night_pts(r, short=True):+.1f}点）：{cs}"
        L_.append(f"| {k} | {wd}{f'（{tag}）' if tag else ''} | {r['e']:,.0f} | {_hm(r['em'])} | {r['x']:,.0f} | 次の朝 {_hm(r['xm'])} | "
                  f"{r['x'] - r['e'] - COST:+.1f} | {cut} |")
    if not rows:
        L_.append("| — | — | — | — | — | — | まだ数えた晩が無い | — |")
    if miss:
        L_ += ["", "- 値が取れず数えなかった晩：" + "・".join(f"{k}（{nights[k]['missing']}）" for k in miss)]
    L_ += ["", "- 値段は CFD の売値で、大阪の先物の板寄せの約定値ではない（引けの直前の値と 8:45 の最初の値で代える）",
           f"- 判定の線は夜の間に損切りを置かない決まり＝出る時刻まで何％でも動きうる（NR10 のいちばん悪い晩は −6.38％）。{STOP_PCT:g}％ の損切りの線も、"
           "夜間立会の外の下げ・急落で売買が止まったとき（サーキットブレーカー）・値幅制限に張りついたときは守れない",
           "- NR10 の数字は同じデータの測り直しで、R7・NR9 を見たあとのもの。Q2 の月曜・Q3 で外した木曜・Q4 で売りにした木曜は NR10 の曜日の表を見てから選んだ。判定はこの前向きの数字だけ",
           "", "---", "",
           "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L_) + "\n"


def finalize(st):
    st["progress"] = {q: measure(st, q=q)["n"] for q in TITLES}
    return st


def main(argv=None, now_utc=None, getter=None, closed=None, state=STATE, out_md=OUT_MD, root=None):
    check_registered(os.path.join(root or HERE, PREREG))
    st = load_state(state)
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    if not done(st):
        added = add_nights(st, now_utc, getter, closed)
        st["runs"] = (st.get("runs") or [])[-30:] + [{"at": now_utc.isoformat(timespec="minutes"), "added": added}]
        print(f"足した晩：{added or 'なし'}")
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
