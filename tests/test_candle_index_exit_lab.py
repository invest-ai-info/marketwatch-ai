# -*- coding: utf-8 -*-
"""CKI（candle_index_exit_lab.py）のテスト。本物の値段は使わない＝作った足だけ。

要の確かめ：
  ① 読み込み：Dukascopy の指数の値は 1/1000・売値と買値がそろい取引量のある分だけで5分足・スプレッド＝買値−売値
  ② 足と並び：MT4 と同じ区切り・足の間が4日未満なら形と ATR はつなぐ・24時間以上なら持たない（毎日の休みはまたいで持つ）
  ③ 出口：利確・損切り・同じ5分足で両方なら損切り・始値が線を越えたら悪いほう・時間切れ・売りは買値（CKU と同じ動き）・スプレッドの上限＝中央値×2.5
  ④ 選び方：B で200回以上の形だけ・m は4つ（銘柄×足）を合わせた数・節の m と違えば run は止まる
  ⑤ 埋め込んだ形は見つけ、でたらめな値動きでは何も残らない
"""
import json
import lzma
import os
import sys

import numpy as np
import pandas as pd
import pytest
import talib  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import candle_index_exit_lab as X  # noqa: E402
import candle_usdjpy_exit_lab as CKU  # noqa: E402

PP = 1.0
PX = 20000.0


def five(start, periods, px=PX, spread=1.0):
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=periods, freq="5min")
    o = np.full(periods, px)
    return pd.DataFrame({"open": o, "high": o + 2.0, "low": o - 2.0, "close": o.copy(), "so": spread * PP}, index=idx)


def week5(sunday_open_utc):
    """日曜のニューヨーク17時から金曜のニューヨーク17時まで（5日＝1,440本）"""
    return five(sunday_open_utc, 5 * 288)


# ════════════════════ 読み込み ════════════════════

REC = np.dtype([("t", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")])


def bi5(path, recs):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(lzma.compress(recs.tobytes()))


def test_reader_scales_by_1000_and_builds_5m_bars(tmp_path):
    n = 10
    bid = np.zeros(n, REC)
    bid["t"] = np.arange(n) * 60
    bid["o"] = 20_000_000 + np.arange(n) * 1000                 # 20,000.000 点 + 1点ずつ
    bid["c"] = bid["o"] + 500
    bid["l"] = bid["o"] - 1000
    bid["h"] = bid["o"] + 1000
    bid["v"] = 1.0
    bid["v"][9] = 0.0                                            # 10分目は売値も買値も取引量0＝使わない
    ask = bid.copy()
    for k in ("o", "c", "l", "h"):
        ask[k] = bid[k] + 5000                                   # 買値は5点上
    ask["v"][9] = 0.0
    bi5(str(tmp_path / "JPNIDXJPY" / "BID" / "2020-03-02.bi5"), bid)
    bi5(str(tmp_path / "JPNIDXJPY" / "ASK" / "2020-03-02.bi5"), ask)
    b = X.read_idx(str(tmp_path), "JPNIDXJPY", "2020-03-01", "2020-03-03")
    assert len(b) == 2 and b.index[0] == pd.Timestamp("2020-03-02 00:00", tz="UTC")
    r = b.iloc[0]
    assert (r["open"], r["high"], r["low"], r["close"], r["so"]) == pytest.approx((20000.0, 20005.0, 19999.0, 20004.5, 5.0))
    assert b.iloc[1]["close"] == pytest.approx(20008.5)          # 10分目を使わない
    assert X.read_idx(str(tmp_path), "USA30IDXUSD", "2020-03-01", "2020-03-03").empty


def test_spread_cap_is_the_median_times_2_5():
    b = five("2020-03-02 00:00", 4)
    b["so"] = [1.0, 1.0, 2.0, 9.0]
    assert X.spread_cap(b) == pytest.approx(1.5 * 2.5)


# ════════════════════ 足の組み方・並び ════════════════════

def test_four_hour_bars_follow_the_mt4_server_clock_in_winter_and_summer():
    B, _, rep = X.to_bars(week5("2020-01-05 22:00"), 4)        # 冬時間：ニューヨーク17時＝UTC 22時
    assert len(B) == 30 and rep["bins_short"] == 0
    assert B.index[0] == pd.Timestamp("2020-01-05 22:00", tz="UTC") and B.index[-1] == pd.Timestamp("2020-01-10 18:00", tz="UTC")
    B, _, _ = X.to_bars(week5("2020-07-05 21:00"), 4)          # 夏時間：ニューヨーク17時＝UTC 21時
    assert len(B) == 30 and B.index[0] == pd.Timestamp("2020-07-05 21:00", tz="UTC")
    df = week5("2020-01-05 22:00")
    df = df.drop(df.index[48 * 3 + 0: 48 * 3 + 25])              # 4本目の4時間足は5分足が23本だけ
    sat = five("2020-01-11 10:00", 12)
    B, b, rep = X.to_bars(pd.concat([df, sat]), 4)
    assert rep["bins_short"] == 1 and len(B) == 29 and rep["weekend5"] == 12


def test_segments_link_daily_breaks_and_weekends_but_not_four_days():
    seg = lambda keys, hours, gap: len(X.segments(np.array(keys), hours, gap)[1])
    assert seg([0, 11], 1, X.CHAIN_GAP_H) == 1 and seg([0, 11], 1, X.HOLD_GAP_H) == 1     # 毎日の休み10時間
    assert seg([0, 59], 1, X.CHAIN_GAP_H) == 1 and seg([0, 59], 1, X.HOLD_GAP_H) == 2     # 週末58時間
    assert seg([0, 24], 1, X.HOLD_GAP_H) == 1 and seg([0, 25], 1, X.HOLD_GAP_H) == 2      # 23時間はまたぐ・24時間は切る
    assert seg([0, 96], 1, X.CHAIN_GAP_H) == 1 and seg([0, 97], 1, X.CHAIN_GAP_H) == 2    # 95時間はつなぐ・96時間は切る
    assert seg([0, 3], 4, X.HOLD_GAP_H) == 1 and seg([0, 7], 4, X.HOLD_GAP_H) == 2        # 4時間足：8時間はまたぐ・24時間は切る


def days5(first, ndays, h0=7, h1=21, px=PX, spread=1.0):
    """平日だけ UTC h0〜h1 時に5分足（1時間ごとに4本目の高値＋10・9本目の安値−10＝ATR 20点）"""
    parts = []
    d = pd.Timestamp(first, tz="UTC")
    for _ in range(ndays):
        if d.weekday() < 5:
            n = (h1 - h0) * 12
            idx = pd.date_range(d + pd.Timedelta(hours=h0), periods=n, freq="5min")
            o = np.full(n, px)
            h, l = o.copy(), o.copy()
            j = np.arange(n) % 12
            h[j == 3], l[j == 8] = px + 10, px - 10
            parts.append(pd.DataFrame({"open": o, "high": h, "low": l, "close": o.copy(), "so": spread * PP}, index=idx))
        d += pd.Timedelta(days=1)
    return pd.concat(parts)


def test_limited_hours_hold_through_the_daily_break_but_not_the_weekend():
    P = X.prepare(days5("2020-01-06", 12), 1, X.SPLIT_B, 2.5)    # 月曜から2週（1日14本）
    assert P["n"] == 140 and len(P["bounds"]) == 1 and len(P["hold_bounds"]) == 2
    assert P["x"][5] == 54                                       # 48本先＝毎日の休みを3回またいで持つ
    assert P["x"][60] == 69                                      # 金曜は週の最後の足で出る
    assert P["valid"][67] and not P["valid"][68] and not P["valid"][69]
    assert np.isfinite(P["atr"][70]) and P["atr"][70] == pytest.approx(20.0)   # 月曜の最初の足にも ATR（前の週から）
    P4 = X.prepare(days5("2020-01-06", 12), 4, X.SPLIT_B, 2.5)
    assert len(P4["bounds"]) == 1 and len(P4["hold_bounds"]) == 2


def test_a_long_holiday_breaks_the_chain():
    a = days5("2020-01-06", 5)                                   # 月〜金
    b = days5("2020-01-14", 5)                                   # 翌週の月曜が休み＝金曜21時→火曜7時（82時間）
    c = days5("2020-01-23", 2)                                   # 月火水が休み＝金曜21時→木曜7時（130時間）
    P = X.prepare(pd.concat([a, b, c]), 1, X.SPLIT_B, 2.5)
    assert len(P["bounds"]) == 2 and len(P["hold_bounds"]) == 3


# ════════════════════ 出口（1時間足） ════════════════════

def flat5(hours=30, start="2020-03-02 00:00", spread=1.0):
    """1時間ごとに 5分足12本：始値＝終値＝20,000・4本目の高値 20,010・9本目の安値 19,990（ATR＝20点）"""
    n = hours * 12
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=n, freq="5min")
    o = np.full(n, PX)
    h, l = o.copy(), o.copy()
    j = np.arange(n) % 12
    h[j == 3] = PX + 10
    l[j == 8] = PX - 10
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": o.copy(), "so": spread * PP}, index=idx)


def at(hour, sub):
    return hour * 12 + sub


def sim(df, side, hours=1):
    P = X.prepare(df, hours, X.SPLIT_B, 2.5)
    ix, pnl, how = X.simulate(P, side)
    return P, ix, pnl, how


K11 = X.EXITS.index((1.0, 1.0))
K34 = X.EXITS.index((3.0, 4.0))


def val(ix, arr, t, k):
    return arr[k, int(np.searchsorted(ix, t))]


def test_atr_valid_and_hold():
    P = X.prepare(flat5(), 1, X.SPLIT_B, 2.5)
    assert P["n"] == 30 and P["atr"][20] == pytest.approx(20.0) and not P["valid"][13]
    assert P["valid"][27] and not P["valid"][28] and P["x"][20] == 29
    P = X.prepare(flat5(hours=80), 1, X.SPLIT_B, 2.5)
    assert P["x"][20] == 21 + 48 and P["x"][70] == 79


def test_take_profit_stop_and_same_bar():
    df = flat5()
    df.iloc[at(23, 5), df.columns.get_loc("high")] = PX + 25
    _, ix, pnl, how = sim(df, 1)
    assert val(ix, pnl, 20, K11) == pytest.approx(20.0) and val(ix, how, 20, K11) == 1
    _, ix, pnl, how = sim(df, -1)
    assert val(ix, pnl, 20, K11) == pytest.approx(-20.0) and val(ix, how, 20, K11) == 0
    df.iloc[at(23, 5), df.columns.get_loc("low")] = PX - 30
    _, ix, pnl, how = sim(df, 1)
    assert val(ix, pnl, 20, K11) == pytest.approx(-20.0) and val(ix, how, 20, K11) == 0


def test_stop_through_a_gap_and_time_exit():
    df = flat5()
    for col in ("open", "low"):
        df.iloc[at(24, 0), df.columns.get_loc(col)] = PX - 30
    _, ix, pnl, _ = sim(df, 1)
    assert val(ix, pnl, 20, K11) == pytest.approx(-31.0)
    _, ix, pnl, how = sim(flat5(), 1)
    assert val(ix, pnl, 20, K34) == pytest.approx(-1.0) and val(ix, how, 20, K34) == 2
    _, ix, pnl, how = sim(flat5(), -1)
    assert val(ix, pnl, 20, K34) == pytest.approx(-1.0) and val(ix, how, 20, K34) == 2


def test_short_side_uses_the_ask():
    df = flat5()
    df.iloc[at(23, 5), df.columns.get_loc("high")] = PX + 19.5
    _, ix, _, how = sim(df, -1)
    assert val(ix, how, 20, K11) == 0
    df = flat5()
    df.iloc[at(23, 5), df.columns.get_loc("low")] = PX - 20.5
    _, ix, _, how = sim(df, -1)
    assert val(ix, how, 20, K11) == 2
    df.iloc[at(23, 5), df.columns.get_loc("low")] = PX - 25
    _, ix, pnl, how = sim(df, -1)
    assert val(ix, pnl, 20, K11) == pytest.approx(20.0) and val(ix, how, 20, K11) == 1


def test_first_5m_bar_of_the_entry_hour_and_spread_cap():
    df = flat5()
    df.iloc[at(21, 0), df.columns.get_loc("high")] = PX + 25
    _, ix, pnl, how = sim(df, 1)
    assert val(ix, how, 20, K11) == 1
    df = flat5()
    df.iloc[at(21, 0), df.columns.get_loc("so")] = 3.0 * PP
    P = X.prepare(df, 1, X.SPLIT_B, 2.5)
    assert not P["valid"][20] and P["valid"][21]


def test_four_hour_exit_watches_5m_bars_inside_the_bar():
    df = week5("2020-01-05 22:00")
    rng = np.random.default_rng(1)
    df["high"] = PX + np.abs(rng.normal(0, 5.0, len(df)))
    df["low"] = PX - np.abs(rng.normal(0, 5.0, len(df)))
    P = X.prepare(df, 4, X.SPLIT_B, 2.5)
    t = 20
    j = int(P["s5"][t + 1]) + 30                                   # 入った4時間足の31本目の5分足
    tp = P["o"][t + 1] + P["so"][t + 1] + P["atr"][t] + 0.001
    df.iloc[j, df.columns.get_loc("high")] = tp
    P = X.prepare(df, 4, X.SPLIT_B, 2.5)
    ix, pnl, how = X.simulate(P, 1)
    assert val(ix, how, t, K11) == 1 and val(ix, pnl, t, K11) == pytest.approx(P["atr"][t] / PP)


# ════════════════════ 選び方・決まり ════════════════════

def test_selection_uses_counts_only_and_m_adds_all_four_parts():
    names = ["CDLDOJI", "CDLHAMMER"]
    sel = X.select(names, {"CDLDOJI+": 200, "CDLDOJI-": 199, "CDLHAMMER+": 500})
    assert sel == ["CDLDOJI+", "CDLHAMMER+"]
    assert X.m_of({"N225-1H": sel, "DOW-4H": ["CDLDOJI+"]}) == (2 + 1) * 2 * 20
    assert [X.part_key(c, fr) for c, fr, _ in X.PARTS] == ["N225-1H", "N225-4H", "DOW-1H", "DOW-4H"]


def test_run_refuses_without_the_registered_m(monkeypatch, tmp_path):
    p = tmp_path / "prereg.md"
    p.write_text("x\n" + X.SECTION + " てすと\n本文\n", encoding="utf-8")
    monkeypatch.setattr(X, "PREREG", str(p))
    assert X.registered_m() is None
    with pytest.raises(SystemExit):
        X.check_registered(80)
    p.write_text("x\n" + X.SECTION + " てすと\n本文\n**選ばれた形と m**：登録した m＝2,480\n\n## 次の節\n登録した m＝9\n", encoding="utf-8")
    assert X.registered_m() == 2480
    X.check_registered(2480)
    with pytest.raises(SystemExit):
        X.check_registered(2400)


def _st(n, mean, p1, half):
    return {"n": n, "mean": mean, "lo": mean - 1, "hi": mean + 1, "t": 5.0, "p1": p1, "win": 0.5, "half": half,
            "avg_win": 1.0, "avg_loss": -1.0, "how": [0.3, 0.3, 0.4]}


def test_judge_divides_by_k_across_all_parts():
    sel = {"N225-1H": ["CDLDOJI+"], "DOW-4H": ["CDLHAMMER+"]}
    SB_ = {"N225-1H": {("CDLDOJI+", "順", 0): _st(400, 5.0, 1e-12, [4.0, 6.0]),
                       ("CDLDOJI+", "順", 1): _st(400, 5.0, 1e-12, [-1.0, 9.0])},     # 前半がマイナス
           "DOW-4H": {("CDLHAMMER+", "逆", 3): _st(300, 5.0, 1e-12, [5.0, 5.0])}}
    SA_ = {"N225-1H": {("CDLDOJI+", "順", 0): _st(150, 2.0, 0.03, [1.0, 1.0])},     # 0.05 より小さいが 0.05÷2 より大きい
           "DOW-4H": {("CDLHAMMER+", "逆", 3): _st(150, 2.0, 0.001, [1.0, 1.0])}}
    zero = (np.arange(500), np.zeros((20, 500)), np.zeros((20, 500), np.int8))
    SIMB = {"N225-1H": {1: zero, -1: zero}, "DOW-4H": {1: zero, -1: zero}}
    q = X.judge(SB_, SA_, SIMB, sel, n_perm=50)
    st = {r["id"]: r["stage"] for r in q["rows"]}
    assert q["m"] == 80 and q["k1"] == 2
    assert st["N225-1H:CDLDOJI+:順:0"] == "最近の期間で消えた"
    assert st["N225-1H:CDLDOJI+:順:1"] == "前半と後半で割れた"
    assert st["DOW-4H:CDLHAMMER+:逆:3"] == "両方の期間で残った"
    assert q["parts"]["DOW-4H"]["survivors"] == ["DOW-4H:CDLHAMMER+:逆:3"] and q["parts"]["N225-1H"]["survivors"] == []
    assert q["parts"]["N225-4H"]["best"] is None and q["parts"]["N225-4H"]["m"] == 0
    titles, v = X.verdicts_of(q, "2026-12-13")
    assert {k for k in v if k.count("-") == 2} == {"CKI-N225-1H", "CKI-N225-4H", "CKI-DOW-1H", "CKI-DOW-4H"}
    assert all(v[k]["status"] == "stop" for k in ("CKI-N225-1H", "CKI-N225-4H", "CKI-DOW-1H", "CKI-DOW-4H"))
    assert v["CKI-DOW-4H-CDLHAMMER+逆-SL1TP3"]["status"] == "plus" and "CKI-DOW-4H-CDLHAMMER+逆-SL1TP3" in titles


def test_constants_are_the_registered_values():
    assert X.EXITS == CKU.EXITS and len(X.EXITS) == 20
    assert (X.HOLD_MAX, X.ATR_N, X.SPREAD_X, X.N_MIN_B, X.N_MIN_A, X.Q, X.ALPHA, X.N_PERM) == (48, 14, 2.5, 200, 100, 0.05, 0.05, 1000)
    assert (X.SPLIT_B, X.SPLIT_A, X.TAG, X.CHAIN_GAP_H, X.HOLD_GAP_H, X.POINT) == ("2019-10-01", "2024-08-01", "CKI", 96, 24, 0.001)
    assert X.INSTRUMENTS == (("N225", "JPNIDXJPY"), ("DOW", "USA30IDXUSD"))
    assert (X.FIRST, X.OLD_LAST, X.SEEN_FIRST, X.LAST) == ("2017-01-01", "2022-05-31", "2022-06-01", "2026-09-24")
    assert X.FRAMES == (("1H", 1), ("4H", 4)) and X.SERVER_SHIFT_NS == 7 * X.HOUR_NS


def test_cku_is_untouched():
    assert CKU.PAIRS == ("USDJPY",) and CKU.TAG == "CKU" and CKU.SPREAD_MAX == 2.5 and CKU.WEEKEND_LINK == 13


def test_prereg_section_has_the_same_numbers_as_the_code():
    assert X.OK.section_sha256(os.path.join(ROOT, X.PREREG), X.SECTION), "PILLAR_PREREG.md に「CKI」の節が無い"
    text = open(os.path.join(ROOT, X.PREREG), encoding="utf-8").read()
    i = text.find("\n" + X.SECTION)
    j = text.find("\n## ", i + 1)
    sec = text[i:(j if j >= 0 else len(text))]
    for s in ("JPNIDXJPY", "USA30IDXUSD", "1/1000", "ニューヨークの17時", "半分以上", "4日（96時間）未満ならつなぐ",
              "24時間以上なら切る", "2.5 倍", "200回以上", "48本", "1.0・1.5・2.0・3.0 倍", "1.0・1.5・2.0・3.0・4.0 倍",
              "損切りが先", "ATR（14本", "2019-10-01", "2024-08-01", "1,000 回", "100 未満", "1つのベンヤミニ・ホッホベルク",
              "先物そのものではない", "2026-09-24"):
        assert s in sec, s


# ════════════════════ 通しの確かめ ════════════════════

def expand(Hd):
    O, Hh, L, Cc = (Hd[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    path = O[:, None] + (Cc - O)[:, None] * np.arange(13)[None, :] / 12
    op, cl = path[:, :12], path[:, 1:]
    hi, lo = np.maximum(op, cl), np.minimum(op, cl)
    hi[:, 3], lo[:, 8] = Hh, L
    t = Hd.index.as_unit("ns").asi8[:, None] + np.arange(12)[None, :] * 5 * 60 * 10 ** 9
    so = np.repeat(Hd["so"].to_numpy(float)[:, None], 12, axis=1)
    return pd.DataFrame({"open": op.ravel(), "high": hi.ravel(), "low": lo.ravel(), "close": cl.ravel(), "so": so.ravel()},
                        index=pd.DatetimeIndex(t.ravel(), tz="UTC"))


def random_seg(rng, n, px, pp, noise=2.0):
    c = px + np.cumsum(rng.normal(0, noise, n)) * pp
    o = np.r_[px, c[:-1]]
    h = np.maximum(o, c) + np.abs(rng.normal(0, 1.0, n)) * pp
    l = np.minimum(o, c) - np.abs(rng.normal(0, 1.0, n)) * pp
    return o, h, l, c


def planted_seg(rng, n, px, pp, every=30):
    """静かな値動きの中に、30本ごとに交互に「陰線 → 包み線の陽線 → 6本続けて上げる」とその鏡を埋め込む（全体の向きは打ち消す）"""
    o, h, l, c = (np.empty(n) for _ in range(4))
    x = px
    k = 0
    up = True
    while k < n:
        if k % every == 5 and k + 9 < n:
            s = 1 if up else -1
            o[k], c[k] = x + s * 2 * pp, x
            o[k + 1], c[k + 1] = x - s * 0.5 * pp, x + s * 3 * pp
            y = x + s * 3 * pp
            for j in range(k + 2, k + 9):
                o[j], c[j] = y, y + s * 1.5 * pp
                y += s * 1.5 * pp
            for j in range(k, k + 9):
                h[j], l[j] = max(o[j], c[j]) + 0.2 * pp, min(o[j], c[j]) - 0.2 * pp
            x = y
            k += 9
            up = not up
            continue
        d = rng.normal(0, 0.3) * pp
        o[k], c[k] = x, x + d
        h[k], l[k] = max(o[k], c[k]) + abs(rng.normal(0, 0.2)) * pp, min(o[k], c[k]) - abs(rng.normal(0, 0.2)) * pp
        x = c[k]
        k += 1
    return o, h, l, c


def synth(kind, start, end, seed, seg_len=600, step_weeks=6, spread=1.0):
    rng = np.random.default_rng(seed * 100)
    px, parts = PX, []
    t = pd.Timestamp(start, tz="UTC")
    while t < pd.Timestamp(end, tz="UTC"):
        o, h, l, c = (planted_seg if kind == "planted" else random_seg)(rng, seg_len, px, PP)
        idx = pd.date_range(t, periods=seg_len, freq="1h")
        parts.append(expand(pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "so": spread * PP}, index=idx)))
        px = c[-1]
        t += pd.Timedelta(weeks=step_weeks)
    out = pd.concat(parts)
    return out[out.index < pd.Timestamp("2026-09-25", tz="UTC")]


def use(monkeypatch, kind, seed=1, spread=1.0):
    data = {"N225": synth(kind, "2017-01-02", "2026-09-15", seed, spread=spread),
            "DOW": synth(kind, "2017-01-09", "2026-09-15", seed + 50, spread=spread)}
    monkeypatch.setattr(X, "load_all", lambda root: data)
    return data


def test_planted_engulfing_survives_on_the_hourly_chart(monkeypatch):
    use(monkeypatch, "planted", spread=0.2)                           # 埋め込んだ動き（9点）がスプレッドより十分大きいように
    res = X.run_all("x", n_perm=100, log=lambda *a: None, require_registered=False)
    q = res["q"]
    surv = {s.rsplit(":", 1)[0] for s in q["survivors"]}
    for code in ("N225", "DOW"):
        assert {f"{code}-1H:CDLENGULFING+:順", f"{code}-1H:CDLENGULFING-:順"} <= surv, q["parts"][f"{code}-1H"]["counts"]
        assert not any(s.startswith((f"{code}-1H:CDLENGULFING+:逆", f"{code}-1H:CDLENGULFING-:逆")) for s in q["survivors"])
    assert "CDLENGULFING+" in res["sel"]["N225-1H"] and q["m"] == X.m_of(res["sel"])


def test_random_walk_leaves_nothing(monkeypatch):
    use(monkeypatch, "random", seed=7)
    res = X.run_all("x", n_perm=50, log=lambda *a: None, require_registered=False)
    assert res["q"]["survivors"] == [] and res["q"]["k1"] == 0
    for pk in ("N225-1H", "N225-4H", "DOW-1H", "DOW-4H"):
        assert res["sel"][pk], pk
    for k in range(len(X.EXITS)):
        for lb in ("全部の足で買い", "全部の足で売り"):
            b = res["base"]["DOW-1H"]["B"][lb][k]
            assert b["n"] > 10000 and b["mean"] == pytest.approx(-1.0, abs=0.5), (k, lb, b["mean"])
            b4 = res["base"]["N225-4H"]["B"][lb][k]
            assert b4["n"] > 2000 and b4["mean"] == pytest.approx(-1.0, abs=2.0), (k, lb, b4["mean"])


def test_check_counts_only(monkeypatch):
    use(monkeypatch, "random", seed=3)
    rep = X.check("x")
    text = json.dumps(X.OK._clean(rep), ensure_ascii=False)
    assert rep["missing"] == [] and rep["talib"]["n_patterns"] == 61
    assert rep["m"] == sum(rep["parts"][pk]["m"] for pk in ("N225-1H", "N225-4H", "DOW-1H", "DOW-4H")) > 0
    assert rep["parts"]["DOW-4H"]["B"]["countable"] > 1000 and rep["parts"]["N225-1H"]["A"]["atr_median"] > 0
    assert rep["instruments"]["N225"]["spread_cap"] == pytest.approx(2.5) and rep["instruments"]["DOW"]["hours_utc"]["B"]
    for word in ("mean", "pnl", "verdict", "win"):
        assert word not in text, word


def test_run_writes_once(monkeypatch, tmp_path):
    use(monkeypatch, "random", seed=4)
    monkeypatch.setattr(X, "PREREG", os.path.join(ROOT, X.PREREG))
    monkeypatch.setattr(X, "N_PERM", 20)
    monkeypatch.setattr(X, "check_registered", lambda m: None)
    monkeypatch.chdir(tmp_path)
    assert X.main(["run", "--duka", "y"]) == 0
    rec = json.load(open(X.OUT_JSON, encoding="utf-8"))
    assert rec["kind"] == "backtest" and rec["unit"] == "points"
    assert set(rec["titles"]) == {"CKI-N225-1H", "CKI-N225-4H", "CKI-DOW-1H", "CKI-DOW-4H"}
    assert all(rec["verdicts"][k]["status"] == "stop" for k in rec["titles"])
    assert len(rec["parts"]["DOW-4H"]["by_exit"]) == 20
    md = open(X.OUT_MD, encoding="utf-8").read()
    assert "## ダウの4時間足" in md and "## 日経225の1時間足" in md and "投資助言ではありません" in md
    with pytest.raises(SystemExit):
        X.main(["run", "--duka", "y"])


def test_run_stops_on_a_wrong_m_or_no_bars(monkeypatch):
    data = use(monkeypatch, "random", seed=5)
    monkeypatch.setattr(X, "registered_m", lambda path=None: 7)
    with pytest.raises(SystemExit):
        X.run_all("x", n_perm=5, log=lambda *a: None)
    data["DOW"] = data["DOW"][data["DOW"].index >= pd.Timestamp(X.SEEN_FIRST, tz="UTC")]
    with pytest.raises(SystemExit):
        X.run_all("x", n_perm=5, log=lambda *a: None, require_registered=False)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
