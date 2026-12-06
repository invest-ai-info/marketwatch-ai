# -*- coding: utf-8 -*-
"""SC2 手法2（オーナーの説明どおりの最強・最弱通貨）を、昔の5分足で1回だけ数える（PILLAR_PREREG.md「SC2」）。

2026-12-06 オーナー「今後も最終的な目標のシステムトレードができるように記録は続けていってください。完全自動化のための記録です」
→「なるべく詳細に説明したいと思います」→ 説明（「SC」追記④〜⑩）→ 決まりの案 →「これでお願いします」。
SC1（sc_lab.py＝2ペアの合計の動きで最強を決めた・費用後マイナス）とは別の道具。SC1 の道具は変えない（使えるところだけ借りる）。

- ロンドンの始まり（L）から2時間に確定した5分足で判断し、次の足の始値で入る。月〜木。1日1回まで
- 最強・最弱：主役＝ユーロ・ポンド・豪ドル。その通貨の4ペアが、判断する足までの30分（5分足6本）の始まりと終わりで全部その通貨の強い向き
  （＝最強）か全部弱い向き（＝最弱）。途中の上下と大きさは見ない。ユーロ・ポンドが先（両方そろったら見送る）・豪ドルはそのあと
- ペア：ユーロ・ポンド＝ドル円が東京の高値と安値の間（レンジ）ならクロス円とドルストの両方／ドル円が東京の高値の上なら、最強はクロス円・
  最弱はドルスト／東京の安値の下なら、最強はドルスト・最弱はクロス円。豪ドル＝ユーロ豪ドルかポンド豪ドル（ユーロポンドの30分の向きで
  豪ドル最強なら弱い側を売り・最弱なら強い側を買い）
- 線＝東京時間の高値・安値／15分足 EMA10／MT4 のピボット（P・R1〜R3・S1〜S3・前のサーバーの1日）／キリのいい数字（円のペア 1円・
  ほか 100pips）／5分足の直近の山と谷（前後2本より高い・低い）。入る線と邪魔な線は同じ
- 入る＝選んだペアが全部、同じ5分足で線に当たる（ヒゲが3pips 以内まで来る・抜けてもよい・実体は線の内側）・進む向きに20pips 以内に線が無い
- 損切り＝入った線の5pips 外／利確＝進む向きの最初の線／時間切れ＝L＋4時間／入る足の素のスプレッドが下限の2倍を超えたら見送る
- 費用：買値を「売値＋下限」まで上げる（ユーロ円 1.4・ポンド円 1.6・ユーロドル 1.0・ポンドドル 1.3・ユーロ豪ドル 2.5・ポンド豪ドル 2.5 pips）
- 判定：全部の年を合わせて1回だけ。1回＝入ったペアの費用後 pips の合計。95%の幅（日ごとに10,000回引き直す）の下限＞0 → オーナーに諮る／
  上限＜0 → 費用後マイナス／ほか → 0と区別できない。100回に届かなければ判定しない
⚠️ check（件数だけ）→ run（1回だけ）の順。このファイルと sc_lab.py の指紋が PILLAR_PREREG.md に無ければ数えない。
⚠️ 出力（sc2-lab.json・.md）は GitHub 側で作る＝手元から送らない（SYNC禁忌 *-lab.*）。研究の記録で、投資助言ではありません。

  python sc2_lab.py prep  --year 2015 --budget-min 290   （10ペアを sc2-bars/2015/ に。SC1 の4ペアの5分足〔sc-bars/2015/〕があれば金曜だけ足す）
  python sc2_lab.py check --year 2015 --out sc2-shard
  python sc2_lab.py run   --year 2015 --out sc2-shard
  python sc2_lab.py judge --judge-mode check|run --shards sc2-shard [--waive A6=理由]
"""
import argparse
import datetime as dt
import hashlib
import json
import lzma
import math
import os
import sys
import zoneinfo

import numpy as np

import sc_lab as S1

HERE = os.path.dirname(os.path.abspath(__file__))
CID = "SC2"
FIRST, LAST = S1.FIRST, S1.LAST
YEARS = S1.YEARS
PERIODS = S1.PERIODS
OLD = ("EURJPY", "EURUSD", "GBPJPY", "GBPUSD")                       # SC1 の置き場にある4ペア
NEW = ("EURGBP", "EURAUD", "GBPAUD", "AUDJPY", "AUDUSD", "USDJPY")
PAIRS = OLD + NEW
CURS = {"EUR": ("EURGBP", "EURJPY", "EURUSD", "EURAUD"),
        "GBP": ("EURGBP", "GBPJPY", "GBPUSD", "GBPAUD"),
        "AUD": ("AUDJPY", "AUDUSD", "EURAUD", "GBPAUD")}
PIP = {p: (0.01 if p.endswith("JPY") else 0.0001) for p in PAIRS}
POINT = {p: (0.001 if p.endswith("JPY") else 0.00001) for p in PAIRS}
STEP = {p: (1.0 if p.endswith("JPY") else 0.01) for p in PAIRS}        # キリのいい数字（円のペア 1円・ほか 100pips）
FLOOR_PIPS = {"EURJPY": 1.4, "GBPJPY": 1.6, "EURUSD": 1.0, "GBPUSD": 1.3, "EURAUD": 2.5, "GBPAUD": 2.5}
SANE = dict(S1.SANE, EURGBP=(0.6, 1.0), EURAUD=(1.0, 2.2), GBPAUD=(1.3, 2.6), AUDJPY=(50.0, 125.0),
            AUDUSD=(0.5, 1.15), USDJPY=(70.0, 170.0))
LINE_FROM, LINE_TO = S1.LINE_FROM, S1.LINE_TO                         # 東京の線＝8:00〜14:55 に始まる5分足
SIG_TO = 115                                                         # 判断する足＝L〜L＋115 に始まる足（確定は L＋2時間まで）
LOOK = 5                                                             # 30分＝判断する足とその前の5本（6本）
EXIT_AT = 240                                                        # L＋4時間の足の始値で手じまう
TOUCH, STOP, ROOM = 3.0, 5.0, 20.0                                   # pips
SPREAD_X = 2.0                                                       # 入る足の素のスプレッドが下限のこの倍を超えたら見送る
SWING_N, SWING_BACK = 2, 288                                         # 山と谷＝前後2本・さかのぼるのは24時間まで
PIVOT_MIN_BARS = 100                                                 # ピボットの前の1日＝5分足が100本以上ある日
MAX_MISSING_LINE, MAX_MISSING_WIN = 10, 4                            # 東京の線の足（84本）・L−30〜L＋240 の足（54本）の抜けの上限
MIN_TRADES, MAX_SKIP = S1.MIN_TRADES, S1.MAX_SKIP
SEED = 20261206
EPS = 1e-9
SLOT = 300
NS2 = 576                                                            # 前の日と当日（日本時間）の5分足
OFF = 288                                                            # 当日の 0:00 の足の番号
BO, BH, BL, BC, AO, AH, AL, AC, MA, RS = range(10)                   # RS＝素のスプレッド（始値・下限で上げる前）
OUT_JSON, OUT_MD, PREREG = "sc2-lab.json", "sc2-lab.md", "PILLAR_PREREG.md"
NY = zoneinfo.ZoneInfo("America/New_York")
PIVOTS = ("P", "R1", "R2", "R3", "S1", "S2", "S3")
LINE_JP = {"TH": "東京の高値", "TL": "東京の安値", "MA": "15分足の EMA10", "PV": "ピボット", "RN": "キリのいい数字",
           "SH": "直近の山", "SL": "直近の谷"}
EXIT_JP = {"stop": "損切り（線の5pips 外）", "tp": "利確（次の線）", "time": "時間切れ（L＋4時間）"}
USDJPY_JP = {"range": "ドル円レンジ", "up": "ドル円上げ", "down": "ドル円下げ"}
TITLE = ("手法2 最強・最弱通貨（オーナーの説明どおり）：ロンドンの始まりから2時間、ユーロ・ポンド・豪ドルのうち4ペアが30分そろって強い（弱い）"
         "通貨を見つけ、ドル円の様子でクロス円・ドルストを選び（豪ドルはユーロ豪ドルかポンド豪ドル）、選んだペアが全部同じ5分足で重要な線に当たって"
         "実体が線の内側に残り、進む向きに20pips 線が無ければ入る（損切り＝線の5pips 外・利確＝次の線・L＋4時間で手じまう・月〜木・1日1回・"
         "5分足・Dukascopy・2010〜2026年・1回だけ）")


# ════════════════════ 日と時刻 ════════════════════

def utc_days(year):
    """その年を数えるのに取る UTC の日＝土曜だけ取らない（月曜のピボットに金曜の1日が要る）。始まりは SC1 と同じ"""
    ds = S1.jst_days(year)
    if not ds:
        return []
    d, out = ds[0] - dt.timedelta(days=S1.WARM_DAYS + 1), []
    while d <= ds[-1]:
        if d.weekday() != 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def ny17(day):
    """ニューヨークの day の17時（サーバーの1日の区切り）を UTC の秒で"""
    return int(dt.datetime(day.year, day.month, day.day, 17, 0, tzinfo=NY).timestamp())


# ════════════════════ Dukascopy の1分足 → 5分足（prep） ════════════════════

def parse_day(body, day, pair):
    if not body:
        return np.zeros(0, np.int64), np.zeros((0, 5))
    if len(body) % S1.REC.itemsize:
        raise ValueError(f"{pair} {day}：長さ {len(body)} が {S1.REC.itemsize} の倍数でない")
    a = np.frombuffer(body, dtype=S1.REC)
    t = S1.day_utc0(day) + a["t"].astype(np.int64)
    k = POINT[pair]
    return t, np.column_stack([a["o"] * k, a["h"] * k, a["l"] * k, a["c"] * k, a["v"].astype(float)])


def bars_from_raw(raw, pair, days):
    import gold_bars as G
    ts, ms = [], []
    for d in days:
        sides = {}
        for s in G.SIDES:
            body = open(S1.raw_path(raw, pair, s, d), "rb").read()
            sides[s] = parse_day(lzma.decompress(body) if body else b"", d, pair)
        t, m = S1.join_sides(*sides["BID"], *sides["ASK"])
        ts.append(t)
        ms.append(m)
    if not ts:
        return np.zeros(0, np.int64), np.zeros((0, 8))
    return S1.to_bars(*_sorted(np.concatenate(ts), np.concatenate(ms)), SLOT)


def _sorted(t, m):
    o = np.argsort(t, kind="stable")
    t, m = t[o], m[o]
    u = np.r_[True, np.diff(t) > 0] if len(t) else np.zeros(0, bool)
    return t[u], m[u]


def merge_bars(t_a, b_a, t_b, b_b):
    """2つの5分足を時刻でまとめる（同じ時刻は前のほう）"""
    return _sorted(np.concatenate([np.asarray(t_a, np.int64), np.asarray(t_b, np.int64)]), np.concatenate([b_a, b_b]))


def sc1_bars(sc1, year, pair):
    path = S1.bars_path(sc1, year, pair)
    if not os.path.exists(path):
        return None
    z = np.load(path)
    return z["t5"].astype(np.int64), z["b5"]


def todo_files(year, raw, sc1):
    """取るファイル＝新しいペアは全部の日・SC1 の置き場にあるペアは金曜だけ（置き場が無ければ全部）"""
    import gold_bars as G
    days, old_days = utc_days(year), set(S1.utc_days(year))
    out = []
    for p in PAIRS:
        want = [d for d in days if d not in old_days] if (p in OLD and sc1_bars(sc1, year, p) is not None) else days
        out += [(p, s, d) for d in want for s in G.SIDES if not os.path.exists(S1.raw_path(raw, p, s, d))]
    return out


def done_path(bars, year):
    return os.path.join(bars, str(year), "_done")


def prep(year, raw="sc2-raw", bars="sc2-bars", sc1="sc-bars", workers=8, budget_min=None, log=print):
    """その年の10ペアを取り（取った分は raw に残る＝次の実行で続きから）、全部そろったら5分足に。最後に _done を置く"""
    import concurrent.futures as cf
    import time
    import gold_bars as G
    if os.path.exists(done_path(bars, year)):
        log(f"{year}: 置き場にある")
        return 0
    todo = todo_files(year, raw, sc1)
    log(f"{year}: 取る {len(todo)} ファイル")
    errs, t0 = [], time.monotonic()

    def one(x):
        if budget_min is not None and (time.monotonic() - t0) / 60 > budget_min:
            return x, "時間切れ（予算）"
        p, s, d = x
        return x, G.get(s, d, sym=p)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for i, ((p, s, d), body) in enumerate(ex.map(one, todo), 1):
            if isinstance(body, str):
                errs.append(f"{p} {s} {d}: {body}")
                continue
            G.save(os.path.join(raw, p), s, d, body)
            if i % 200 == 0:
                log(f"  {i}/{len(todo)} 失敗 {len(errs)} {(time.monotonic() - t0) / 60:.1f}分")
    if errs:
        log("\n".join(errs[:5]))
        log(f"⏸ {year}: 残り {len(errs)} ファイル（取った分は残る・もう一度回す）")
        return 0
    days, old_days = utc_days(year), set(S1.utc_days(year))
    for p in PAIRS:
        old = sc1_bars(sc1, year, p) if p in OLD else None
        if old is not None:
            tf, bf = bars_from_raw(raw, p, [d for d in days if d not in old_days])
            t5, b5 = merge_bars(old[0], old[1], tf, bf)
        else:
            t5, b5 = bars_from_raw(raw, p, days)
        if len(b5):
            med = float(np.median(b5[:, BC]))
            if not SANE[p][0] <= med <= SANE[p][1]:
                raise SystemExit(f"🚨 {p} {year} の値段の中央値 {med} が想定の外（単位の取り違え？）")
        path = S1.bars_path(bars, year, p)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez_compressed(path, t5=t5, b5=b5)
        log(f"  {p}: 5分足 {len(t5)} 本" + ("（SC1 の置き場＋金曜）" if old is not None else ""))
    open(done_path(bars, year), "w").write("ok\n")
    return 0


# ════════════════════ 数える形にそろえる ════════════════════

def with_ma(t5, b5, pair):
    """5分足 → (n, 10)：素のスプレッドを残し、買値を「売値＋下限」まで上げ（取引するペアだけ）、その足の始まりまでに終わった
    15分足の EMA10（売値の終値＝その15分の最後の5分足の終値）を足す"""
    t5 = np.asarray(t5, np.int64)
    out = np.full((len(t5), 10), np.nan)
    out[:, :8] = b5
    out[:, RS] = out[:, AO] - out[:, BO]
    if pair in FLOOR_PIPS:
        f = FLOOR_PIPS[pair] * PIP[pair]
        for a, b in ((AO, BO), (AH, BH), (AL, BL), (AC, BC)):
            out[:, a] = np.maximum(out[:, a], out[:, b] + f)
    if len(t5):
        key = t5 - t5 % 900
        last = np.r_[np.flatnonzero(np.diff(key)), len(key) - 1]
        t15, c15 = key[last], out[last, BC]
        e = S1.ema(c15)
        k = np.searchsorted(t15 + 900, t5, side="right") - 1
        ok = k >= 0
        out[ok, MA] = e[k[ok]]
    return out


def day_grid(t5, x, day):
    """前の日と当日（日本時間）の5分足 → (576, 10)（無い足は NaN）。当日の 0:00 の足＝OFF"""
    g = np.full((NS2, 10), np.nan)
    s0 = S1.day_start_utc(day) - 86400
    i0, i1 = np.searchsorted(t5, [s0, s0 + 2 * 86400])
    if i1 > i0:
        g[(t5[i0:i1] - s0) // SLOT] = x[i0:i1]
    return g


def pivots(t5, x, day):
    """MT4 のふつうのピボット（前のサーバーの1日＝ニューヨーク17時で区切る）→ {P, R1〜R3, S1〜S3} か None。
    いまのサーバーの1日＝ニューヨークの前の日の17時から。その前の、5分足が100本以上ある1日（月曜なら金曜）の高値・安値・終値で数える"""
    for k in range(1, 5):
        w0, w1 = ny17(day - dt.timedelta(days=1 + k)), ny17(day - dt.timedelta(days=k))
        i0, i1 = np.searchsorted(t5, [w0, w1])
        if i1 - i0 >= PIVOT_MIN_BARS:
            h, lo, c = float(np.nanmax(x[i0:i1, BH])), float(np.nanmin(x[i0:i1, BL])), float(x[i1 - 1, BC])
            p = (h + lo + c) / 3
            return {"P": p, "R1": 2 * p - lo, "S1": 2 * p - h, "R2": p + (h - lo), "S2": p - (h - lo),
                    "R3": h + 2 * (p - lo), "S3": lo - 2 * (h - p)}
    return None


def present(g, k):
    return 0 <= k < len(g) and math.isfinite(g[k, BC])


def tokyo_lines(g):
    s = slice(OFF + LINE_FROM // 5, OFF + LINE_TO // 5)
    return float(np.nanmax(g[s, BH])), float(np.nanmin(g[s, BL]))


def swings(g, k):
    """足 k までに確かめられた、いちばん新しい山（高値が前後2本より高い）と谷 → (山, 谷)（無ければ None）"""
    sh = sl = None
    for j in range(k - SWING_N, max(SWING_N - 1, k - SWING_BACK), -1):
        near = [j + i for i in range(-SWING_N, SWING_N + 1) if i]
        if not present(g, j) or not all(present(g, i) for i in near):
            continue
        if sh is None and all(g[j, BH] > g[i, BH] for i in near):
            sh = float(g[j, BH])
        if sl is None and all(g[j, BL] < g[i, BL] for i in near):
            sl = float(g[j, BL])
        if sh is not None and sl is not None:
            break
    return sh, sl


def round_lines(price, pair):
    s = STEP[pair]
    lo = math.floor(price / s + 1e-9) * s
    return round(lo, 6), round(lo + s, 6)


def pair_lines(g, k, tl, pv, pair):
    """足 k の線（名前 → 値）。名前の頭2文字が種類（LINE_JP）"""
    th, tlo = tl
    out = {"TH": th, "TL": tlo, "MA": float(g[k, MA])}
    for n, v in (pv or {}).items():
        out[f"PV{n}"] = v
    lo, hi = round_lines(g[k, BC], pair)
    out["RN-"], out["RN+"] = lo, hi
    sh, sl = swings(g, k)
    out["SH"], out["SL"] = sh, sl
    return {n: float(v) for n, v in out.items() if v is not None and math.isfinite(v)}


def touch(g, k, side, lines, tol):
    """足 k で当たった線（入った線＝足の端にいちばん近い線）→ (名前, 値) か None。
    買い：安値が線の tol 以内まで来て（抜けても可）、実体（始値と終値）が線の上。売りは逆"""
    hits = []
    for name, x in lines.items():
        if side > 0:
            ok = g[k, BL] <= x + tol and min(g[k, BO], g[k, BC]) >= x
            d = abs(x - g[k, BL])
        else:
            ok = g[k, BH] >= x - tol and max(g[k, BO], g[k, BC]) <= x
            d = abs(x - g[k, BH])
        if ok:
            hits.append((d, name, x))
    if not hits:
        return None
    _, name, x = min(hits)
    return name, x


def room(g, k, side, lines, pip):
    """進む向きにいちばん近い線（終値より先）→ (空いている pips か None, その線＝利確か None)"""
    c = g[k, BC]
    ahead = [x for x in lines.values() if (x > c + EPS if side > 0 else x < c - EPS)]
    if not ahead:
        return None, None
    x = min(ahead) if side > 0 else max(ahead)
    return abs(x - c) / pip, x


def moves(G, k):
    """判断する足 k までの30分（k−5 の始値 → k の終値・売値・log）"""
    return {p: math.log(G[p][k, BC] / G[p][k - LOOK, BO]) for p in PAIRS}


def cur_state(ch, cur):
    """通貨の4ペアが全部その通貨の強い向き＝+1・全部弱い向き＝−1・ほか＝0（ペアの左がその通貨なら上げが強い・右なら下げが強い）"""
    v = [ch[p] if p[:3] == cur else -ch[p] for p in CURS[cur]]
    return 1 if all(x > 0 for x in v) else (-1 if all(x < 0 for x in v) else 0)


def pick(ch, usd):
    """→ (通貨, 向き, [(ペア, 売買)]) ／ ("both", 0, []) ＝ユーロとポンドが両方そろった（見送る）／ None。
    usd＝ドル円の様子（range・up・down）"""
    e, g = cur_state(ch, "EUR"), cur_state(ch, "GBP")
    if e and g:
        return "both", 0, []
    if e or g:
        cur, s = ("EUR", e) if e else ("GBP", g)
        jp, us = cur + "JPY", cur + "USD"
        if usd == "range":
            legs = [jp, us]
        elif usd == "up":
            legs = [jp] if s > 0 else [us]
        else:
            legs = [us] if s > 0 else [jp]
        return cur, s, [(p, s) for p in legs]
    a = cur_state(ch, "AUD")
    if not a or ch["EURGBP"] == 0:
        return None
    eur_strong = ch["EURGBP"] > 0
    if a > 0:                               # 豪ドル最強＝ユーロとポンドの弱いほうの豪ドルのペアを売る
        p = "GBPAUD" if eur_strong else "EURAUD"
    else:                                   # 豪ドル最弱＝強いほうの豪ドルのペアを買う
        p = "EURAUD" if eur_strong else "GBPAUD"
    return "AUD", a, [(p, -a)]


def usd_state(g, k, tl):
    c, (th, tlo) = g[k, BC], tl
    return "up" if c > th else ("down" if c < tlo else "range")


def simulate(g, side, e, stop, tp, end):
    """入った足 e から end の手前まで。同じ足で損切りと利確の両方に届いたら損切り → (出た値, 理由, 足)"""
    for k in range(e, end):
        if not present(g, k):
            continue
        if side < 0:
            if g[k, AH] >= stop - EPS:
                return max(stop, g[k, AO]), "stop", k
            if tp is not None and g[k, AL] <= tp + EPS:
                return tp, "tp", k
        else:
            if g[k, BL] <= stop + EPS:
                return min(stop, g[k, BO]), "stop", k
            if tp is not None and g[k, BH] >= tp - EPS:
                return tp, "tp", k
    for k in range(end, min(end + 12, len(g))):
        if present(g, k):
            return (g[k, AO] if side < 0 else g[k, BO]), "time", k
    k = max(j for j in range(e, end) if present(g, j))
    return (g[k, AC] if side < 0 else g[k, BC]), "time", k


def data_state(G, L, pv):
    """休み（10ペアとも L〜L＋115 に足が無い）／足りない（理由）／None＝数える"""
    win = range(OFF + L // 5, OFF + (L + SIG_TO) // 5 + 1)
    if not any(present(G[p], k) for p in PAIRS for k in win):
        return "closed"
    full = range(OFF + (L - 30) // 5, OFF + (L + EXIT_AT) // 5)
    for p in PAIRS:
        g = G[p]
        if sum(not present(g, k) for k in range(OFF + LINE_FROM // 5, OFF + LINE_TO // 5)) > MAX_MISSING_LINE:
            return "東京の線の足が足りない"
        if not present(g, OFF + L // 5):
            return "ロンドンの始まりの足が無い"
        if sum(not present(g, k) for k in full) > MAX_MISSING_WIN:
            return "ロンドンの4時間の足が足りない"
        if pv.get(p) is None:
            return "ピボットの前の1日が無い"
    return None


def eval_day(G, pv, day, L=None):
    """日本時間の1日 → {"state", "stage": {...}, "trade": dict か None}。G＝{ペア: (576, 10)}・pv＝{ペア: ピボット}"""
    L = S1.london_open_minute(day) if L is None else L
    st = data_state(G, L, pv)
    out = {"day": day.isoformat(), "state": st or "ok", "stage": {}, "trade": None}
    if st:
        return out
    tl = {p: tokyo_lines(G[p]) for p in PAIRS}
    stage = out["stage"]
    s0 = S1.day_start_utc(day) - 86400
    for k in range(OFF + L // 5, OFF + (L + SIG_TO) // 5 + 1):
        e = k + 1
        if not all(present(G[p], k) and present(G[p], k - LOOK) for p in PAIRS):
            continue
        ch = moves(G, k)
        usd = usd_state(G["USDJPY"], k, tl["USDJPY"])
        got = pick(ch, usd)
        if got is None:
            continue
        cur, cs, spec = got
        if cur == "both":
            stage["both"] = 1
            continue
        stage["strong"] = 1
        if not all(present(G[p], e) for p, _ in spec):
            continue
        lines = {p: pair_lines(G[p], k, tl[p], pv[p], p) for p, _ in spec}
        hit = {p: touch(G[p], k, s, lines[p], TOUCH * PIP[p]) for p, s in spec}
        if any(hit.values()):
            stage["touch_one"] = 1
        if not all(hit.values()):
            continue
        stage["touch"] = 1
        rooms = {p: room(G[p], k, s, lines[p], PIP[p]) for p, s in spec}
        if any(r[0] is not None and r[0] < ROOM - EPS for r in rooms.values()):
            stage["no_room"] = 1
            continue
        stage["signal"] = 1
        if any(G[p][e, RS] > SPREAD_X * FLOOR_PIPS[p] * PIP[p] + EPS for p, _ in spec):
            stage["skip_spread"] = stage.get("skip_spread", 0) + 1
            continue
        legs, skip = [], False
        for p, s in spec:
            g, (name, x) = G[p], hit[p]
            stop = x - s * STOP * PIP[p]
            entry = g[e, BO] if s < 0 else g[e, AO]
            if (s < 0 and g[e, AO] >= stop - EPS) or (s > 0 and g[e, BO] <= stop + EPS):
                skip = True
                break
            th, tlo = tl[p]
            legs.append({"pair": p, "side": s, "line": name, "line_px": x, "entry": float(entry), "stop": float(stop),
                         "tp": None if rooms[p][1] is None else float(rooms[p][1]),
                         "room": None if rooms[p][0] is None else round(float(rooms[p][0]), 1),
                         "tokyo_break": bool(g[k, BC] > th if s > 0 else g[k, BC] < tlo)})
        if skip:
            stage["skip_beyond_stop"] = stage.get("skip_beyond_stop", 0) + 1
            continue
        end = OFF + (L + EXIT_AT) // 5
        for leg in legs:
            g, p, s = G[leg["pair"]], leg["pair"], leg["side"]
            px, why, kx = simulate(g, s, e, leg["stop"], leg["tp"], end)
            cross = kx if s < 0 else e
            cost = (g[cross, AO] - g[cross, BO]) / PIP[p]
            net = (leg["entry"] - px) / PIP[p] if s < 0 else (px - leg["entry"]) / PIP[p]
            leg.update({"exit": float(px), "why": why, "net": round(float(net), 4), "cost": round(float(cost), 4),
                        "entry_time": S1.iso(s0 + e * SLOT), "exit_time": S1.iso(s0 + kx * SLOT + (0 if why == "time" else SLOT))})
        other = {"EUR": ("GBPJPY", "GBPUSD"), "GBP": ("EURJPY", "EURUSD")}.get(cur)
        follow = None if other is None else bool(all(ch[q] * cs > 0 for q in other))
        out["trade"] = {"day": day.isoformat(), "cur": cur, "cur_side": cs, "usdjpy": usd, "follow": follow,
                        "signal_time": S1.iso(s0 + e * SLOT), "minute_after_open": (e - OFF) * 5 - L, "legs": legs,
                        "net": round(sum(x["net"] for x in legs), 4)}
        stage["trade"] = 1
        break
    return out


# ════════════════════ 年ごと（check・run） ════════════════════

def load_year(year, bars="sc2-bars"):
    out = {}
    for p in PAIRS:
        z = np.load(S1.bars_path(bars, year, p))
        t5 = z["t5"].astype(np.int64)
        out[p] = (t5, with_ma(t5, z["b5"], p))
    return out


def year_rows(year, bars="sc2-bars"):
    Y = load_year(year, bars)
    for day in S1.jst_days(year):
        G = {p: day_grid(Y[p][0], Y[p][1], day) for p in PAIRS}
        pv = {p: pivots(Y[p][0], Y[p][1], day) for p in PAIRS}
        yield eval_day(G, pv, day)


STAGES = ("both", "strong", "touch_one", "touch", "no_room", "signal", "skip_spread", "skip_beyond_stop")


def shard(year, mode, bars="sc2-bars"):
    """check＝件数だけ（損益・出口の内訳は出さない）／run＝取引も"""
    days = list(year_rows(year, bars))
    cnt = {"days": len(days), "closed": 0, "missing": {}, "ok": 0, "trades": 0, "legs": {}, "cur_side": {},
           "usdjpy": {}, "lines": {}, "no_tp": 0, **{k: 0 for k in STAGES}}
    trades = []
    for r in days:
        if r["state"] == "closed":
            cnt["closed"] += 1
            continue
        if r["state"] != "ok":
            cnt["missing"][r["state"]] = cnt["missing"].get(r["state"], 0) + 1
            continue
        cnt["ok"] += 1
        for k in STAGES:
            cnt[k] += r["stage"].get(k, 0)
        t = r["trade"]
        if t:
            cnt["trades"] += 1
            _inc(cnt["legs"], str(len(t["legs"])))
            _inc(cnt["cur_side"], f"{t['cur']} {'最強' if t['cur_side'] > 0 else '最弱'}")
            _inc(cnt["usdjpy"], USDJPY_JP[t["usdjpy"]])
            for x in t["legs"]:
                _inc(cnt["lines"], f"{x['pair']} {LINE_JP[x['line'][:2]]}")
                cnt["no_tp"] += x["tp"] is None
            trades.append(t)
    out = {"year": year, "mode": mode, "code": code_sha()[:12], "counts": cnt}
    if mode == "run":
        out["trades"] = trades
    return out


def _inc(d, k, n=1):
    d[k] = d.get(k, 0) + n


# ════════════════════ 判定（judge） ════════════════════

def code_sha(name="sc2_lab.py"):
    return S1.code_sha(name)


def check_registered(path=PREREG):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    for name in ("sc2_lab.py", "sc_lab.py"):
        if code_sha(name)[:12] not in text:
            raise SystemExit(f"🚨 登録の文に {name} の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def verdict_of(n, lo, hi):
    return S1.verdict_of(n, lo, hi)


def merge(shards, mode):
    by = {s["year"]: s for s in shards}
    miss = [y for y in YEARS if y not in by]
    if miss:
        raise SystemExit(f"🚨 年がそろっていない：{miss}")
    codes = {s["code"] for s in shards}
    if codes != {code_sha()[:12]} or any(s["mode"] != mode for s in shards):
        raise SystemExit(f"🚨 道具の指紋か mode が合わない：{codes}")
    nums = ("days", "closed", "ok", "trades", "no_tp") + STAGES
    tot = {**{k: 0 for k in nums}, "missing": {}, "legs": {}, "cur_side": {}, "usdjpy": {}, "lines": {}}
    for y in YEARS:
        c = by[y]["counts"]
        for k in nums:
            tot[k] += c[k]
        for k in ("missing", "legs", "cur_side", "usdjpy", "lines"):
            for a, b in c[k].items():
                _inc(tot[k], a, b)
    open_days = tot["days"] - tot["closed"]
    tot["missing_days"] = sum(tot["missing"].values())
    tot["missing_ratio"] = round(tot["missing_days"] / open_days, 6) if open_days else None
    tot["by_year"] = {str(y): by[y]["counts"]["trades"] for y in YEARS}
    trades = [t for y in YEARS for t in by[y].get("trades", [])]
    return tot, trades


def audit_rows(trades):
    rows = []
    for t in trades:
        for x in t["legs"]:
            rows.append({"study": CID, "market": "fx", "symbol": x["pair"], "side": x["side"], "signal_time": t["signal_time"],
                         "entry_time": x["entry_time"], "exit_time": x["exit_time"], "entry_price": x["entry"],
                         "exit_price": x["exit"], "stop_price": x["stop"], "unit": "pips",
                         "gross": round(x["net"] + x["cost"], 4), "cost": x["cost"], "net": x["net"],
                         "exit_reason": x["why"], "period": S1.period_of(t["day"])})
    return rows


def summary(trades):
    if not trades:
        return {"n": 0}
    v = [t["net"] for t in trades]
    mean, lo, hi = S1.boot(v, [t["day"] for t in trades], seed=SEED)
    legs = [x for t in trades for x in t["legs"]]

    def by(f, xs=trades):
        return {k: {"n": len(g), "mean": round(float(np.mean([x["net"] for x in g])), 4),
                    "win": round(float(np.mean([x["net"] > 0 for x in g])), 4)}
                for k, g in sorted(S1._group(xs, f).items())}

    return {"n": len(trades), "mean": round(mean, 4), "lo": round(lo, 4), "hi": round(hi, 4),
            "win": round(float(np.mean([x > 0 for x in v])), 4),
            "cost": round(float(np.mean([x["cost"] for x in legs])), 4),
            "exits": {EXIT_JP[k]: sum(x["why"] == k for x in legs) for k in EXIT_JP},
            "by_leg_exit": by(lambda x: EXIT_JP[x["why"]], legs),
            "by_cur_side": by(lambda t: f"{t['cur']} {'最強' if t['cur_side'] > 0 else '最弱'}"),
            "by_legs": by(lambda t: f"{len(t['legs'])}ペア"),
            "by_usdjpy": by(lambda t: USDJPY_JP[t["usdjpy"]]),
            "by_follow": by(lambda t: {True: "もう片方も同じ向き", False: "もう片方は違う", None: "豪ドル"}[t["follow"]]),
            "by_tokyo_break": by(lambda x: "東京の線の外" if x["tokyo_break"] else "東京の線の内側", legs),
            "by_year": by(lambda t: t["day"][:4]),
            "by_line": by(lambda x: LINE_JP[x["line"][:2]], legs)}


def judge(mode, shard_dir, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    shards = []
    for fn in sorted(os.listdir(shard_dir)):
        if fn.endswith(".json"):
            with open(os.path.join(shard_dir, fn), encoding="utf-8") as f:
                shards.append(json.load(f))
    prev = S1.load_out(out_json)
    if prev.get("verdicts"):
        raise SystemExit("🚨 もう判定した（1回だけ）")
    tot, trades = merge(shards, mode)
    now = now or dt.datetime.now(S1.JST)
    base = {"kind": "backtest", "unit": "pips", "source": "Dukascopy の1分足（売値と買値）から作った5分足（10ペア）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(),
            "sc1_code_sha256": code_sha("sc_lab.py"),
            "prereg_sha256": hashlib.sha256(open(os.path.join(root, PREREG), "rb").read()).hexdigest(),
            "data": f"{FIRST}〜{LAST} の日本時間の月〜木（2010〜2016＝B・2017〜2026＝A は読むだけ）",
            "titles": {CID: TITLE}, "counts": tot}
    if mode == "check":
        base["stage"] = "checked"
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順）")
    if tot["missing_ratio"] is not None and tot["missing_ratio"] > MAX_SKIP:
        base.update(stage="stopped_data", note=f"足りない日が {tot['missing_ratio']:.1%}＞{MAX_SKIP:.0%}＝数えない")
        write(base, out_json, out_md)
        return base
    import result_audit as RA
    rows = audit_rows(trades)
    try:
        aud = RA.gate(rows, RA.Context(kind="trade", no_friday=True), CID, root=root, waivers=waivers)
    except RA.AuditError as e:
        base.update(stage="audit_stopped", note=str(e))
        write(base, out_json, out_md)
        return base
    s = summary(trades)
    status, reason = verdict_of(s["n"], s.get("lo", 0.0), s.get("hi", 0.0))
    if any(f["check"] == "G1" for f in aud["findings"]):
        reason += "・良すぎる印（G1）＝数え直しが必須"
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                pooled=s, periods={k: summary([t for t in trades if S1.period_of(t["day"]) == k]) for k in PERIODS},
                verdict=reason, stopped=status == "stop")
    base["verdicts"] = {CID: {"status": status, "decided_on": now.date().isoformat(), "n": s["n"],
                              "mean": s.get("mean"), "lo": s.get("lo"), "hi": s.get("hi"),
                              "reason": f"{reason}（過去のデータで1回だけ数えた・1回＝入ったペアの pips の合計・"
                                        f"勝率 {s.get('win', 0):.1%}・指標の前後は数えに入っている）"}}
    write(base, out_json, out_md)
    return base


def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _join(d):
    return "・".join(f"{k} {v}" for k, v in sorted(d.items()))


def render_md(d):
    c = d["counts"]
    L = [f"# {CID} 手法2（オーナーの説明どおり）の過去のデータでの検証（{d['generated_jst']}）", "", TITLE, "",
         "研究の記録で、投資助言ではありません。", "", "## 件数（損益ではない）", "",
         f"- 数える日 {c['days']}（休み {c['closed']}・足りない {c['missing_days']}＝{(c['missing_ratio'] or 0):.2%}）",
         f"- 最強・最弱がそろった日 {c['strong']}（ユーロとポンドが両方そろって見送った日 {c['both']}）・選んだペアの1つが当たった日 "
         f"{c['touch_one']}・全部当たった日 {c['touch']}・前の空きが20pips 無かった日 {c['no_room']}・入る形がそろった日 {c['signal']}",
         f"- スプレッドで見送った合図 {c['skip_spread']}・入る値がもう損切りの外で見送った合図 {c['skip_beyond_stop']}・"
         f"取引 {c['trades']}（利確の線が無いペア {c['no_tp']}）",
         "- 年ごとの取引：" + "・".join(f"{y} {n}" for y, n in c["by_year"].items()),
         "- 通貨：" + _join(c["cur_side"]) + "／ペアの数：" + _join(c["legs"]) + "／ドル円：" + _join(c["usdjpy"]),
         "- 入った線：" + _join(c["lines"]), ""]
    if c["missing"]:
        L.insert(-1, "- 足りない日の理由：" + _join(c["missing"]))
    if d.get("stage") == "done":
        p = d["pooled"]
        L += ["## 判定（1回だけ）", "", f"**{d['verdict']}**（点検の指紋 `{d['audit_fingerprint']}`）", "",
              f"- {p['n']}回・費用後の平均 {p['mean']:+.2f}pips（95%の幅 {p['lo']:+.2f}〜{p['hi']:+.2f}）・勝率 {p['win']:.1%}・"
              f"1ペアあたりの費用 {p['cost']:.2f}pips", ""]
        for k, s in d["periods"].items():
            if s.get("n"):
                L.append(f"- 期間 {k}（読むだけ）：{s['n']}回・平均 {s['mean']:+.2f}（{s['lo']:+.2f}〜{s['hi']:+.2f}）")
        L.append("")
    elif d.get("stage") != "checked":
        L += [f"## 止まった：{d.get('note', '')}", ""]
    return "\n".join(L) + "\n"


# ════════════════════ CLI ════════════════════

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["prep", "check", "run", "judge"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--raw", default="sc2-raw")
    ap.add_argument("--bars", default="sc2-bars")
    ap.add_argument("--sc1-bars", dest="sc1", default="sc-bars")
    ap.add_argument("--budget-min", type=float, default=None, help="prep：取りに行く時間の上限（分）")
    ap.add_argument("--out", default="sc2-shard")
    ap.add_argument("--shards", default="sc2-shard")
    ap.add_argument("--judge-mode", dest="jmode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    if a.mode == "prep":
        return prep(a.year, a.raw, a.bars, a.sc1, budget_min=a.budget_min)
    if a.mode in ("check", "run"):
        check_registered(os.path.join(HERE, PREREG))
        s = shard(a.year, a.mode, a.bars)
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, f"{a.year}.json"), "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False)
        c = s["counts"]
        print(f"{a.year}: 日 {c['days']}・休み {c['closed']}・足りない {sum(c['missing'].values())}・取引 {c['trades']}")
        return 0
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    d = judge(a.jmode, a.shards, w)
    c = d["counts"]
    print(f"{CID} {d.get('stage')}：日 {c['days']}・足りない {c['missing_ratio']}・取引 {c['trades']}")
    if d.get("stage") == "done":
        print(f"判定：{d['verdict']}（点検の指紋 {d['audit_fingerprint']}）")
    elif d.get("note"):
        print(d["note"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
