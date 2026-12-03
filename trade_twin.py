# -*- coding: utf-8 -*-
"""取引の記録（trade_journal.py）に「同じ通貨の2ペアの同時の当たり」（twin_touch）を足す（PILLAR_PREREG.md「OJ」追記⑱）。

2026-12-03 オーナー「今回のケースはポンド円とポンドドルで同時に重要な線に当たったのがポイントです。ユーロとポンドどちらかで
動いているかを確認してからポンドが連動するタイミングで入りました」→「すべて記録しておいてください。大事なのは、ロンドン時間で
最強通貨はどれなのかを探すことで、最強通貨であれば、正しい方向に入っていれば、相場が味方をしてくれるという理屈です」

項目 twin_touch（**書くだけ**・決まりの紙と判定は変えない・過去のデータでは数えない）：
- 入った通貨（ユーロ・ポンドの取引の左の通貨）の**クロス円とドルスト**（ポンドならポンド円とポンドドル・ユーロならユーロ円とユーロドル）の
  **両方**が、入ったとき**割った東京の線か15分足 EMA10 の 3pips 以内**に来ていたか
  ＝物差しは v3 の当たりと同じ（trade_fill.pair_state の lm＝線・MA・3pips・50% は入れない・線は ±4pips ずらしても同じ答えのときだけ決める）
- ○＝両方とも当たり・×＝どちらかが当たっていない・空＝どちらかが境目か足が足りない／ドル円の取引（通貨がユーロでもポンドでもない）
- 「最強通貨か」は別の項目（strongest・pick_eg5＝v5 の強いほう）がもう見ている＝この項目は「同じ通貨の2ペアが同時に線に当たったか」だけ
- ドルストの値段は 100 倍して trade_fill の部品（1pip＝0.01）にそのまま渡す（ドルストは 0.0001 が 1pip）＝新しい計算の部品を作らない
しないもの: 入る所を知らせる・売買する
"""
import datetime as dt

import trade_fill as F

CUR_PAIRS = {"EUR": ("EURJPY", "EURUSD"), "GBP": ("GBPJPY", "GBPUSD")}     # 通貨 → (クロス円, ドルスト)
ALL_PAIRS = tuple(p for ps in CUR_PAIRS.values() for p in ps)
SCALE = {"EURUSD": 100.0, "GBPUSD": 100.0}                                   # ドルストの 0.0001＝クロス円の 0.01
FLAGS = ("twin_touch",)
CUR_JP = {"EUR": "ユーロ", "GBP": "ポンド"}
PAIR_JP = {"EURJPY": "ユーロ円", "GBPJPY": "ポンド円", "EURUSD": "ユーロドル", "GBPUSD": "ポンドドル"}
BY_JP = {"line": "割った線", "ema15": "MA"}


def scaled(bars, k):
    """足の値段を k 倍（時刻はそのまま）"""
    return [(b[0], *(v * k for v in b[1:5])) for b in bars] if k != 1.0 else list(bars)


def fetch_bars(p, t_open):
    """1ペアの5分足と1分足（Yahoo・入る前の6日から）。5分足が取れなければ ([], [])＝その項目は空・1分足は取れなければ無しで続ける"""
    t0 = F.to_ts(t_open)
    try:
        b5 = F.fetch(p, "5m", t0 - 6 * 86400, t0 + F.BAR)
    except F.FillError:
        return [], []
    try:
        b1 = F.fetch(p, "1m", t0 - 3600, t0 + 60, tries=2)
    except F.FillError:
        b1 = []
    return b5, b1


def load(pair, t_open, b5, b1):
    """入った通貨のクロス円・ドルストの足をそろえる。auto_fill が読んだ足（クロス円）はそのまま使い、無いペア（ドルスト）だけ取りに行く"""
    cur = pair.upper()[:3]
    b5, b1 = dict(b5 or {}), dict(b1 or {})
    for p in CUR_PAIRS.get(cur, ()):
        if not b5.get(p):
            b5[p], b1[p] = fetch_bars(p, t_open)
    return b5, b1


def analyze(b5, b1, pair, side, t_open):
    """5分足・1分足（{ペア: [(秒, 始, 高, 安, 終)]}）と注文の行 → {cur, pairs, flags_twin}。入ったあとの値動きは使わない（当たりは入った分まで）。純関数"""
    pair = pair.upper()
    cur = pair[:3]
    out = {"cur": None, "pairs": {}, "flags_twin": {k: None for k in FLAGS}}
    if cur not in CUR_PAIRS or pair not in CUR_PAIRS[cur]:
        return out
    s = 1 if side.lower() == "buy" else -1
    t0 = F.to_ts(t_open)
    j0, m0 = t0 - t0 % F.BAR, t0 - t0 % 60
    d0 = F.to_ts(dt.datetime(t_open.year, t_open.month, t_open.day))
    out["cur"] = cur
    for p in CUR_PAIRS[cur]:
        k = SCALE.get(p, 1.0)
        try:
            x = F.pair_state(scaled(b5.get(p) or [], k), scaled(b1.get(p) or [], k), s, d0, j0, m0, None, None, f"{PAIR_JP[p]}の {t_open:%Y-%m-%d} ")
        except F.FillError:
            x = None
        if x is None:
            out["pairs"][p] = {"lm": None, "by": [], "gaps": {}, "line": None}
            continue
        out["pairs"][p] = {"lm": x["lm"], "by": [n for n in F.LM if x["state"].get(n) is True],
                           "gaps": {n: x["hits"][n] for n in F.LM if n in x["hits"]},
                           "line": None if x["line"] is None else round(x["line"] / k, 3 if k == 1.0 else 5)}
    states = [v["lm"] for v in out["pairs"].values()]
    out["flags_twin"]["twin_touch"] = False if False in states else (True if all(v is True for v in states) else None)
    return out


def record(r):
    """analyze の答え → 記録（trade_journal.make_trade の twin）。ドル円の取引は None"""
    if not r or r.get("cur") is None:
        return None
    return {"cur": r["cur"], "pairs": {p: dict(v) for p, v in r["pairs"].items()}}


def report(r):
    """読む文（1行）"""
    if not r or r.get("cur") is None:
        return "  同じ通貨の2ペアの当たり：ユーロかポンドの取引だけ（空）"
    parts = []
    for p, x in r["pairs"].items():
        g = "・".join(f"{BY_JP[n]}まで {v:.1f}pips" for n, v in x["gaps"].items() if v is not None)
        parts.append(f"{PAIR_JP[p]} {F.mark(x['lm'])}（{g or '足が足りない'}）")
    return (f"  同じ通貨の2ペアの当たり（{CUR_JP[r['cur']]}・割った線か MA の3pips 以内）：" + "／".join(parts)
            + f" → 同時 {F.mark(r['flags_twin']['twin_touch'])}")
