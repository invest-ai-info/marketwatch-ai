# -*- coding: utf-8 -*-
"""CKU（candle_usdjpy_exit_lab.py）のテスト。本物の値段は使わない＝作った足だけ。

要の確かめ：
  ① 足の組み方：4時間足は MT4 と同じ区切り（ニューヨーク17時＝0時・夏時間も）・半分未満の足は作らない・土日の5分足は使わない
  ② 並び：4時間足だけ週末（金曜20時→月曜0時）をつないで形と ATR を数え、持つのは週末をまたがない・週の途中の欠けではつながない
  ③ 出口：利確・損切り・同じ5分足で両方なら損切り・始値が線を越えたら悪いほう・時間切れ（48本）・売りは買値（CKX と同じ動き）
  ④ 選び方：B で200回以上の形だけ・m は2つの足を合わせた数・節の m と違えば run は止まる
  ⑤ 埋め込んだ形は見つけ、でたらめな値動きでは何も残らない
"""
import json
import os
import sys

import numpy as np
import pandas as pd
import pytest
import talib  # noqa: F401

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import candle_usdjpy_exit_lab as X  # noqa: E402
import candle1h_exit_lab as CKX  # noqa: E402
import candle1h_lab as H  # noqa: E402

PAIR = "USDJPY"
PP = 0.01


def five(start, periods, px=150.0, spread=1.0):
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=periods, freq="5min")
    o = np.full(periods, px)
    return pd.DataFrame({"open": o, "high": o + 0.02, "low": o - 0.02, "close": o.copy(), "so": spread * PP}, index=idx)


def week5(sunday_open_utc):
    """日曜のニューヨーク17時から金曜のニューヨーク17時まで（5日＝1,440本）"""
    return five(sunday_open_utc, 5 * 288)


# ════════════════════ 足の組み方・並び ════════════════════

def test_four_hour_bars_follow_the_mt4_server_clock_in_winter_and_summer():
    B, _, rep = X.to_bars(week5("2020-01-05 22:00"), 4)        # 冬時間：ニューヨーク17時＝UTC 22時
    assert len(B) == 30 and rep["bins_short"] == 0
    assert B.index[0] == pd.Timestamp("2020-01-05 22:00", tz="UTC") and B.index[-1] == pd.Timestamp("2020-01-10 18:00", tz="UTC")
    assert (np.diff(B.index.asi8) == 4 * X.HOUR_NS).all()
    B, _, _ = X.to_bars(week5("2020-07-05 21:00"), 4)          # 夏時間：ニューヨーク17時＝UTC 21時
    assert len(B) == 30 and B.index[0] == pd.Timestamp("2020-07-05 21:00", tz="UTC")
    B, _, _ = X.to_bars(week5("2020-01-05 22:00"), 1)
    assert len(B) == 120 and B.index[0] == pd.Timestamp("2020-01-05 22:00", tz="UTC")


def test_short_bins_and_weekend_bars_are_not_used():
    df = week5("2020-01-05 22:00")
    df = df.drop(df.index[48 * 3 + 0: 48 * 3 + 25])              # 4本目の4時間足は5分足が23本だけ
    sat = five("2020-01-11 10:00", 12)                             # 土曜（サーバー時間も土曜）
    B, b, rep = X.to_bars(pd.concat([df, sat]), 4)
    assert rep["bins_short"] == 1 and len(B) == 29 and rep["weekend5"] == 12
    assert not (b.index >= pd.Timestamp("2020-01-11", tz="UTC")).any()
    B1, _, rep1 = X.to_bars(df, 1)
    assert rep1["bins_short"] == 0 and len(B1) == 118               # 1時間足は2時間分が丸ごと無い（11本残る時間は作る）


def test_bars_take_open_high_low_close_from_the_5m_bars():
    df = week5("2020-01-05 22:00")
    df.iloc[5, df.columns.get_loc("high")] = 151.0
    df.iloc[7, df.columns.get_loc("low")] = 149.0
    df.iloc[47, df.columns.get_loc("close")] = 150.5
    df.iloc[0, df.columns.get_loc("so")] = 0.03
    B, _, _ = X.to_bars(df, 4)
    r = B.iloc[0]
    assert (r["open"], r["high"], r["low"], r["close"], r["so"]) == (150.0, 151.0, 149.0, 150.5, 0.03)


def test_only_the_four_hour_chart_links_the_weekend():
    two = pd.concat([week5("2020-01-05 22:00"), week5("2020-01-12 22:00")])
    P4 = X.prepare(two, 4, X.SPLIT_B)
    assert len(P4["bounds"]) == 1 and len(P4["hold_bounds"]) == 2
    assert np.isfinite(P4["atr"][30]) and np.isnan(P4["atr"][13])  # 月曜の最初の足にも ATR がある（前の週から）
    assert not P4["valid"][28] and not P4["valid"][29] and P4["valid"][27]   # 金曜の終わりの形では入らない（週末をまたぐ）
    assert P4["x"][20] == 29 and P4["x"][30] == 59                 # 48本より先に週の最後の足で出る
    P1 = X.prepare(two, 1, X.SPLIT_B)
    assert len(P1["bounds"]) == 2 and np.isnan(P1["atr"][120 + 13]) and np.isfinite(P1["atr"][120 + 14])


def test_weekend_link_needs_friday_20h_to_monday_0h():
    L = 4 * X.HOUR_NS
    k = lambda s: pd.Timestamp(s).value // L
    assert k("2020-01-13 00:00") - k("2020-01-10 20:00") == 13
    _, b = X.segments(np.array([k("2020-01-10 20:00"), k("2020-01-13 00:00")]), 4, True)
    assert len(b) == 1
    _, b = X.segments(np.array([k("2020-01-07 00:00"), k("2020-01-09 04:00")]), 4, True)   # 週の途中の13本分の欠け
    assert len(b) == 2
    _, b = X.segments(np.array([k("2020-01-10 20:00"), k("2020-01-13 00:00")]), 4, False)
    assert len(b) == 2


# ════════════════════ 出口（1時間足） ════════════════════

def flat5(hours=30, start="2020-03-02 00:00", spread=1.0):
    """1時間ごとに 5分足12本：始値＝終値＝150.00・3本目の高値 150.10・8本目の安値 149.90（ATR＝20pips）"""
    n = hours * 12
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=n, freq="5min")
    o = np.full(n, 150.0)
    h, l = o.copy(), o.copy()
    j = np.arange(n) % 12
    h[j == 3] = 150.10
    l[j == 8] = 149.90
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": o.copy(), "so": spread * PP}, index=idx)


def at(hour, sub):
    return hour * 12 + sub


def sim(df, side, hours=1):
    P = X.prepare(df, hours, X.SPLIT_B)
    ix, pnl, how = X.simulate(P, side)
    return P, ix, pnl, how


K11 = X.EXITS.index((1.0, 1.0))
K34 = X.EXITS.index((3.0, 4.0))


def val(ix, arr, t, k):
    return arr[k, int(np.searchsorted(ix, t))]


def test_atr_valid_and_hold():
    P = X.prepare(flat5(), 1, X.SPLIT_B)
    assert P["n"] == 30 and P["atr"][20] == pytest.approx(0.20) and not P["valid"][13]
    assert P["valid"][27] and not P["valid"][28] and P["x"][20] == 29
    P = X.prepare(flat5(hours=80), 1, X.SPLIT_B)
    assert P["x"][20] == 21 + 48 and P["x"][70] == 79


def test_take_profit_stop_and_same_bar():
    df = flat5()
    df.iloc[at(23, 5), df.columns.get_loc("high")] = 150.25
    _, ix, pnl, how = sim(df, 1)
    assert val(ix, pnl, 20, K11) == pytest.approx(20.0) and val(ix, how, 20, K11) == 1
    _, ix, pnl, how = sim(df, -1)
    assert val(ix, pnl, 20, K11) == pytest.approx(-20.0) and val(ix, how, 20, K11) == 0
    df.iloc[at(23, 5), df.columns.get_loc("low")] = 149.70
    _, ix, pnl, how = sim(df, 1)
    assert val(ix, pnl, 20, K11) == pytest.approx(-20.0) and val(ix, how, 20, K11) == 0


def test_stop_through_a_gap_and_time_exit():
    df = flat5()
    for col in ("open", "low"):
        df.iloc[at(24, 0), df.columns.get_loc(col)] = 149.70
    _, ix, pnl, _ = sim(df, 1)
    assert val(ix, pnl, 20, K11) == pytest.approx(-31.0)
    _, ix, pnl, how = sim(flat5(), 1)
    assert val(ix, pnl, 20, K34) == pytest.approx(-1.0) and val(ix, how, 20, K34) == 2
    _, ix, pnl, how = sim(flat5(), -1)
    assert val(ix, pnl, 20, K34) == pytest.approx(-1.0) and val(ix, how, 20, K34) == 2


def test_short_side_uses_the_ask():
    df = flat5()
    df.iloc[at(23, 5), df.columns.get_loc("high")] = 150.195
    _, ix, _, how = sim(df, -1)
    assert val(ix, how, 20, K11) == 0
    df = flat5()
    df.iloc[at(23, 5), df.columns.get_loc("low")] = 149.795
    _, ix, _, how = sim(df, -1)
    assert val(ix, how, 20, K11) == 2
    df.iloc[at(23, 5), df.columns.get_loc("low")] = 149.75
    _, ix, pnl, how = sim(df, -1)
    assert val(ix, pnl, 20, K11) == pytest.approx(20.0) and val(ix, how, 20, K11) == 1


def test_first_5m_bar_of_the_entry_hour_and_spread_cap():
    df = flat5()
    df.iloc[at(21, 0), df.columns.get_loc("high")] = 150.25
    _, ix, pnl, how = sim(df, 1)
    assert val(ix, how, 20, K11) == 1
    df = flat5()
    df.iloc[at(21, 0), df.columns.get_loc("so")] = 3.0 * PP
    P = X.prepare(df, 1, X.SPLIT_B)
    assert not P["valid"][20] and P["valid"][21]


def test_four_hour_exit_watches_5m_bars_inside_the_bar():
    df = week5("2020-01-05 22:00")
    rng = np.random.default_rng(1)
    hi = 150.0 + np.abs(rng.normal(0, 0.05, len(df)))
    df["high"] = hi
    df["low"] = 150.0 - np.abs(rng.normal(0, 0.05, len(df)))
    P = X.prepare(df, 4, X.SPLIT_B)
    t = 20
    j = int(P["s5"][t + 1]) + 30                                   # 入った4時間足の31本目の5分足
    tp = P["o"][t + 1] + P["so"][t + 1] + P["atr"][t] + 0.001
    df.iloc[j, df.columns.get_loc("high")] = tp
    P = X.prepare(df, 4, X.SPLIT_B)
    ix, pnl, how = X.simulate(P, 1)
    assert val(ix, how, t, K11) == 1 and val(ix, pnl, t, K11) == pytest.approx(P["atr"][t] / PP)


# ════════════════════ 選び方・決まり ════════════════════

def test_selection_uses_counts_only_and_m_adds_both_frames():
    names = ["CDLDOJI", "CDLHAMMER"]
    sel = X.select(names, {"CDLDOJI+": 200, "CDLDOJI-": 199, "CDLHAMMER+": 500})
    assert sel == ["CDLDOJI+", "CDLHAMMER+"]
    assert X.m_of({"1H": sel, "4H": ["CDLDOJI+"]}) == (2 + 1) * 2 * 20


def test_run_refuses_without_the_registered_m(monkeypatch, tmp_path):
    p = tmp_path / "prereg.md"
    p.write_text("x\n" + X.SECTION + " てすと\n本文\n", encoding="utf-8")
    monkeypatch.setattr(X, "PREREG", str(p))
    assert X.registered_m() is None
    with pytest.raises(SystemExit):
        X.check_registered(80)
    p.write_text("x\n" + X.SECTION + " てすと\n本文\n**選ばれた形と m**：登録した m＝1,240\n\n## 次の節\n登録した m＝9\n", encoding="utf-8")
    assert X.registered_m() == 1240
    X.check_registered(1240)
    with pytest.raises(SystemExit):
        X.check_registered(1200)


def _st(n, mean, p1, half):
    return {"n": n, "mean": mean, "lo": mean - 1, "hi": mean + 1, "t": 5.0, "p1": p1, "win": 0.5, "half": half,
            "avg_win": 1.0, "avg_loss": -1.0, "how": [0.3, 0.3, 0.4]}


def test_judge_divides_by_k_across_both_frames():
    sel = {"1H": ["CDLDOJI+"], "4H": ["CDLHAMMER+"]}
    SB_ = {"1H": {("CDLDOJI+", "順", 0): _st(400, 5.0, 1e-12, [4.0, 6.0]),
                  ("CDLDOJI+", "順", 1): _st(400, 5.0, 1e-12, [-1.0, 9.0])},       # 前半がマイナス
           "4H": {("CDLHAMMER+", "逆", 3): _st(300, 5.0, 1e-12, [5.0, 5.0])}}
    SA_ = {"1H": {("CDLDOJI+", "順", 0): _st(150, 2.0, 0.03, [1.0, 1.0])},       # 0.05 より小さいが 0.05÷2 より大きい
           "4H": {("CDLHAMMER+", "逆", 3): _st(150, 2.0, 0.001, [1.0, 1.0])}}
    zero = (np.arange(500), np.zeros((20, 500)), np.zeros((20, 500), np.int8))
    SIMB = {"1H": {1: zero, -1: zero}, "4H": {1: zero, -1: zero}}
    q = X.judge(SB_, SA_, SIMB, sel, n_perm=50)
    st = {r["id"]: r["stage"] for r in q["rows"]}
    assert q["m"] == 80 and q["k1"] == 2
    assert st["1H:CDLDOJI+:順:0"] == "最近の期間で消えた"
    assert st["1H:CDLDOJI+:順:1"] == "前半と後半で割れた"
    assert st["4H:CDLHAMMER+:逆:3"] == "両方の期間で残った"
    assert q["frames"]["4H"]["survivors"] == ["4H:CDLHAMMER+:逆:3"] and q["frames"]["1H"]["survivors"] == []
    titles, v = X.verdicts_of(q, "2026-12-13")
    assert v["CKU1H"]["status"] == "stop" and v["CKU4H"]["status"] == "stop"
    assert v["CKU4H-CDLHAMMER+逆-SL1TP3"]["status"] == "plus" and "CKU4H-CDLHAMMER+逆-SL1TP3" in titles


def test_constants_are_the_registered_values():
    assert X.EXITS == CKX.EXITS and len(X.EXITS) == 20
    assert (X.HOLD_MAX, X.ATR_N, X.SPREAD_MAX, X.N_MIN_B, X.N_MIN_A, X.Q, X.ALPHA, X.N_PERM) == (48, 14, 2.5, 200, 100, 0.05, 0.05, 1000)
    assert (X.SPLIT_B, X.SPLIT_A, X.PAIRS, X.TAG, X.WEEKEND_LINK) == ("2019-10-01", "2024-08-01", ("USDJPY",), "CKU", 13)
    assert X.FRAMES == (("1H", 1), ("4H", 4)) and X.SERVER_SHIFT_NS == 7 * X.HOUR_NS


def test_ckx_is_untouched():
    assert CKX.PAIR == "GBPJPY" and len(CKX.CANDS) == 34 and CKX.M == 1360 and CKX.TAG == "CKX"


def test_prereg_section_has_the_same_numbers_as_the_code():
    assert X.OK.section_sha256(os.path.join(ROOT, X.PREREG), X.SECTION), "PILLAR_PREREG.md に「CKU」の節が無い"
    text = open(os.path.join(ROOT, X.PREREG), encoding="utf-8").read()
    i = text.find("\n" + X.SECTION)
    j = text.find("\n## ", i + 1)
    sec = text[i:(j if j >= 0 else len(text))]
    for s in ("ドル円の1時間足と4時間足", "ニューヨークの17時", "13本分", "金曜20時", "半分以上", "1時間足は6本・4時間足は24本",
              "土曜・日曜", "200回以上", "48本", "2.5pips", "1.0・1.5・2.0・3.0 倍", "1.0・1.5・2.0・3.0・4.0 倍", "損切りが先",
              "ATR（14本", "2019-10-01", "2024-08-01", "1,000 回", "100 未満", "1つのベンヤミニ・ホッホベルク"):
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
    px, parts = 150.0, []
    t = pd.Timestamp(start, tz="UTC")
    while t < pd.Timestamp(end, tz="UTC"):
        o, h, l, c = (planted_seg if kind == "planted" else random_seg)(rng, seg_len, px, PP)
        idx = pd.date_range(t, periods=seg_len, freq="1h")
        parts.append(expand(pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "so": spread * PP}, index=idx)))
        px = c[-1]
        t += pd.Timedelta(weeks=step_weeks)
    return {PAIR: pd.concat(parts)}


def use(monkeypatch, kind, seed=1, spread=1.0):
    old = synth(kind, "2017-01-02", "2022-05-25", seed, spread=spread)
    seen = synth(kind, "2022-06-06", "2026-09-15", seed + 50, spread=spread)
    monkeypatch.setattr(X, "load_all", lambda a, b: (seen, old))
    return seen, old


def test_planted_engulfing_survives_on_the_hourly_chart(monkeypatch):
    use(monkeypatch, "planted", spread=0.2)                           # 埋め込んだ動き（9pips）がスプレッドより十分大きいように
    res = X.run_all("x", "y", n_perm=100, log=lambda *a: None, require_registered=False)
    q = res["q"]
    surv = {s.rsplit(":", 1)[0] for s in q["survivors"]}
    assert {"1H:CDLENGULFING+:順", "1H:CDLENGULFING-:順"} <= surv, q["frames"]["1H"]["counts"]
    assert not any(s.startswith(("1H:CDLENGULFING+:逆", "1H:CDLENGULFING-:逆")) for s in q["survivors"])
    assert "CDLENGULFING+" in res["sel"]["1H"] and q["m"] == X.m_of(res["sel"])


def test_random_walk_leaves_nothing(monkeypatch):
    use(monkeypatch, "random", seed=7)
    res = X.run_all("x", "y", n_perm=50, log=lambda *a: None, require_registered=False)
    assert res["q"]["survivors"] == [] and res["q"]["k1"] == 0
    assert res["sel"]["1H"] and res["sel"]["4H"]
    for k in range(len(X.EXITS)):
        for lb in ("全部の足で買い", "全部の足で売り"):
            b = res["base"]["1H"]["B"][lb][k]
            assert b["n"] > 10000 and b["mean"] == pytest.approx(-1.0, abs=0.5), (k, lb, b["mean"])
            b4 = res["base"]["4H"]["B"][lb][k]
            assert b4["n"] > 2000 and b4["mean"] == pytest.approx(-1.0, abs=2.0), (k, lb, b4["mean"])


def test_check_counts_only(monkeypatch):
    use(monkeypatch, "random", seed=3)
    rep = X.check("x", "y")
    text = json.dumps(X.OK._clean(rep), ensure_ascii=False)
    assert rep["missing"] == [] and rep["talib"]["n_patterns"] == 61
    assert rep["m"] == sum(rep["frames"][fr]["m"] for fr in ("1H", "4H")) > 0
    assert rep["frames"]["4H"]["B"]["countable"] > 1000 and rep["frames"]["1H"]["A"]["atr_median_pips"] > 0
    for word in ("mean", "pnl", "verdict", "win"):
        assert word not in text, word


def test_run_writes_once(monkeypatch, tmp_path):
    use(monkeypatch, "random", seed=4)
    monkeypatch.setattr(X, "PREREG", os.path.join(ROOT, X.PREREG))
    monkeypatch.setattr(X, "N_PERM", 20)
    monkeypatch.setattr(X, "check_registered", lambda m: None)
    monkeypatch.chdir(tmp_path)
    assert X.main(["run", "--dir", "x", "--duka", "y"]) == 0
    rec = json.load(open(X.OUT_JSON, encoding="utf-8"))
    assert rec["kind"] == "backtest" and rec["unit"] == "pips"
    assert rec["verdicts"]["CKU1H"]["status"] == "stop" and rec["verdicts"]["CKU4H"]["status"] == "stop"
    assert set(rec["titles"]) == {"CKU1H", "CKU4H"} and len(rec["frames"]["4H"]["by_exit"]) == 20
    md = open(X.OUT_MD, encoding="utf-8").read()
    assert "## 4時間足" in md and "投資助言ではありません" in md
    with pytest.raises(SystemExit):
        X.main(["run", "--dir", "x", "--duka", "y"])


def test_run_stops_on_a_wrong_m_or_no_bars(monkeypatch):
    seen, old = use(monkeypatch, "random", seed=5)
    monkeypatch.setattr(X, "registered_m", lambda path=None: 7)
    with pytest.raises(SystemExit):
        X.run_all("x", "y", n_perm=5, log=lambda *a: None)
    old[PAIR] = old[PAIR].iloc[:0]
    with pytest.raises(SystemExit):
        X.run_all("x", "y", n_perm=5, log=lambda *a: None, require_registered=False)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
