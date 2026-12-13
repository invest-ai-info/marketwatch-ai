# -*- coding: utf-8 -*-
"""CKX（candle1h_exit_lab.py）のテスト。本物の値段は使わない＝作った足だけ。

要の確かめ：
  ① 出口：利確・損切り・同じ5分足で両方なら損切り・始値が線を越えていたら悪いほう・時間切れ・並びの最後（週末の前）・売りは買値（スプレッド込み）
  ② ATR は形の足までの1時間足14本（値幅が一定なら ATR＝その値幅）
  ③ 埋め込んだ形（1時間足の包み線の次に上がる）は見つけ、でたらめな値動きでは何も残らない（出口だけでは期待値が変わらない）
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
import candle1h_exit_lab as X  # noqa: E402
import candle1h_lab as H  # noqa: E402

PAIR = "GBPJPY"
PP = 0.01


def flat5(hours=30, start="2020-03-02 00:00", spread=1.0):
    """1時間ごとに 5分足12本：始値＝終値＝150.00・3本目の高値 150.10・8本目の安値 149.90（1時間足の値幅＝20pips・ATR＝20pips）"""
    n = hours * 12
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=n, freq="5min")
    o = np.full(n, 150.0)
    h, l = o.copy(), o.copy()
    j = np.arange(n) % 12
    h[j == 3] = 150.10
    l[j == 8] = 149.90
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": o.copy(), "so": spread * PP}, index=idx)


def at(df, hour, sub):
    return hour * 12 + sub


def sim(df, side):
    P = X.prepare(df, X.SPLIT_B)
    ix, pnl, how = X.simulate(P, side)
    return P, ix, pnl, how


K11 = X.EXITS.index((1.0, 1.0))
K34 = X.EXITS.index((3.0, 4.0))


def val(P, ix, arr, t, k):
    return arr[k, int(np.searchsorted(ix, t))]


# ════════════════════ 出口 ════════════════════

def test_atr_and_valid():
    P = X.prepare(flat5(), X.SPLIT_B)
    assert P["n"] == 30 and P["atr"][20] == pytest.approx(0.20)
    assert np.isnan(P["atr"][13]) and not P["valid"][13]
    assert P["valid"][27] and not P["valid"][28] and not P["valid"][29]    # 入る足の次に出る足が要る
    assert P["x"][20] == 29                                                  # 48時間より先に並びの最後（週末の前）


def test_long_take_profit_and_short_stop():
    df = flat5()
    df.iloc[at(df, 23, 5), df.columns.get_loc("high")] = 150.25
    P, ix, pnl, how = sim(df, 1)
    assert val(P, ix, pnl, 20, K11) == pytest.approx(20.0) and val(P, ix, how, 20, K11) == 1       # 買値 150.01 + 20pips
    P, ix, pnl, how = sim(df, -1)
    assert val(P, ix, pnl, 20, K11) == pytest.approx(-20.0) and val(P, ix, how, 20, K11) == 0      # 売り：買値の高値 150.26 ≥ 150.20


def test_same_5m_bar_both_hit_counts_as_stop():
    df = flat5()
    r = at(df, 23, 5)
    df.iloc[r, df.columns.get_loc("high")] = 150.25
    df.iloc[r, df.columns.get_loc("low")] = 149.70
    P, ix, pnl, how = sim(df, 1)
    assert val(P, ix, pnl, 20, K11) == pytest.approx(-20.0) and val(P, ix, how, 20, K11) == 0


def test_stop_through_a_gap_fills_at_the_worse_open():
    df = flat5()
    r = at(df, 24, 0)
    for col in ("open", "low"):
        df.iloc[r, df.columns.get_loc(col)] = 149.70
    P, ix, pnl, how = sim(df, 1)
    assert val(P, ix, pnl, 20, K11) == pytest.approx(-31.0)          # 線（−20）より悪い始値 149.70（買値 150.01 から −31）


def test_time_exit_and_short_spread():
    P, ix, pnl, how = sim(flat5(), 1)
    assert val(P, ix, pnl, 20, K34) == pytest.approx(-1.0) and val(P, ix, how, 20, K34) == 2   # 並びの最後の始値で出る＝スプレッドの分
    P, ix, pnl, how = sim(flat5(), -1)
    assert val(P, ix, pnl, 20, K34) == pytest.approx(-1.0) and val(P, ix, how, 20, K34) == 2
    df = flat5()
    df.iloc[at(df, 23, 5), df.columns.get_loc("high")] = 150.195     # 売値の高値は線の下・買値（+1pip）で線を越える
    P, ix, pnl, how = sim(df, -1)
    assert val(P, ix, how, 20, K11) == 0
    df = flat5()
    df.iloc[at(df, 23, 5), df.columns.get_loc("low")] = 149.75       # 売りの利確：買値の安値 149.76 ≤ 149.80
    P, ix, pnl, how = sim(df, -1)
    assert val(P, ix, pnl, 20, K11) == pytest.approx(20.0) and val(P, ix, how, 20, K11) == 1


def test_short_take_profit_needs_the_ask_to_reach_the_line():
    df = flat5()
    df.iloc[at(df, 23, 5), df.columns.get_loc("low")] = 149.795      # 売値は線（149.80）に届く・買値 149.805 は届かない
    P, ix, pnl, how = sim(df, -1)
    assert val(P, ix, how, 20, K11) == 2


def test_the_first_5m_bar_of_the_entry_hour_is_watched():
    df = flat5()
    df.iloc[at(df, 21, 0), df.columns.get_loc("high")] = 150.25      # 入った時間の最初の5分足で利確に届く
    P, ix, pnl, how = sim(df, 1)
    assert val(P, ix, how, 20, K11) == 1 and val(P, ix, pnl, 20, K11) == pytest.approx(20.0)


def test_no_holding_over_a_gap():
    a = flat5(hours=30)
    b = flat5(hours=30, start="2020-03-09 00:00")                     # 1週間あと＝別の並び
    P = X.prepare(pd.concat([a, b]), X.SPLIT_B)
    assert len(P["bounds"]) == 2 and P["x"][20] == 29 and P["x"][50] == 59


def test_hold_is_cut_at_48_hours():
    df = flat5(hours=80)
    P, ix, pnl, how = sim(df, 1)
    assert P["x"][20] == 21 + 48 and P["x"][70] == 79


def test_spread_cap_and_entry_on_next_bar():
    df = flat5()
    df.iloc[at(df, 21, 0), df.columns.get_loc("so")] = 3.0 * PP      # 入る足（21時台）の始まりのスプレッド 3pips
    P = X.prepare(df, X.SPLIT_B)
    assert not P["valid"][20] and P["valid"][21]


# ════════════════════ 部品・決まり ════════════════════

def test_constants_are_the_registered_values():
    assert X.SL_K == (1.0, 1.5, 2.0, 3.0) and X.TP_K == (1.0, 1.5, 2.0, 3.0, 4.0) and len(X.EXITS) == 20
    assert (X.HOLD_MAX, X.ATR_N, X.SPREAD_MAX, X.N_MIN_B, X.N_MIN_A, X.Q, X.ALPHA, X.N_PERM) == (48, 14, 2.5, 200, 100, 0.05, 0.05, 1000)
    assert len(X.CANDS) == 34 == len(set(X.CANDS)) and X.M == 1360 == len(X.test_ids())
    assert (X.SPLIT_B, X.SPLIT_A, X.PAIRS, X.TAG) == ("2019-10-01", "2024-08-01", ("GBPJPY",), "CKX")
    assert all(c[:-1] in H.JA and c[-1] in "+-" for c in X.CANDS)
    assert (1.5, 2.0) in X.EXITS and (1.5, 3.0) in X.EXITS                # サイトのシグナルの損切り・利確


def test_candle1h_is_untouched():
    assert H.PAIRS == ("GBPJPY",) and H.BAR_NS == 3600 * 10 ** 9 and H.TAG == "CKH" and H.H_MAIN == 6


def test_prereg_section_has_the_same_numbers_as_the_code():
    assert X.OK.section_sha256(os.path.join(ROOT, X.PREREG), X.SECTION), "PILLAR_PREREG.md に「CKX」の節が無い"
    text = open(os.path.join(ROOT, X.PREREG), encoding="utf-8").read()
    i = text.find("\n" + X.SECTION)
    j = text.find("\n## ", i + 1)
    sec = text[i:(j if j >= 0 else len(text))]
    for s in ("m＝1,360", "1.0・1.5・2.0・3.0 倍", "1.0・1.5・2.0・3.0・4.0 倍", "48時間", "2.5pips", "200 未満", "100 未満",
              "2019-10-01", "2024-08-01", "1,000 回", "損切りが先", "ATR（14本", "34 個"):
        assert s in sec, s
    for c in X.CANDS:
        assert c[:-1] in sec, c


def test_judge_refuses_a_different_number_of_tests(monkeypatch):
    monkeypatch.setattr(X, "M", 10)
    with pytest.raises(SystemExit):
        X.judge({}, {}, {}, n_perm=1)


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
    """静かな値動きの中に、30本ごとに交互に「陰線 → 包み線の陽線 → 6本続けて 1.5pips ずつ上げる」と、
    その鏡（陽線 → 包み線の陰線 → 6本続けて下げる）を埋め込む＝全体の向きは打ち消す（でたらめに買っても勝てない）"""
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


def use(monkeypatch, kind, seed=1):
    old = synth(kind, "2017-01-02", "2022-05-25", seed)
    seen = synth(kind, "2022-06-06", "2026-09-15", seed + 50)
    monkeypatch.setattr(X, "load_all", lambda a, b: (seen, old))
    return seen, old


def test_planted_engulfing_survives_with_some_exits(monkeypatch):
    use(monkeypatch, "planted")
    res = X.run_all("x", "y", n_perm=100, log=lambda *a: None)
    q = res["q"]
    surv = {s.rsplit(":", 1)[0] for s in q["survivors"]}
    assert "CDLENGULFING+:順" in surv, q["counts"]
    assert not any(s.startswith("CDLENGULFING+:逆") for s in q["survivors"])
    assert res["counts"]["B"]["CDLENGULFING+"] >= 200
    assert sum(q["counts"].values()) == 1360


def test_random_walk_leaves_nothing_and_exits_alone_do_not_change_the_mean(monkeypatch):
    use(monkeypatch, "random", seed=7)
    res = X.run_all("x", "y", n_perm=50, log=lambda *a: None)
    assert res["q"]["survivors"] == [] and res["q"]["k1"] == 0
    for k in range(len(X.EXITS)):
        for lb in ("全部の足で買い", "全部の足で売り"):
            b = res["base"]["B"][lb][k]
            assert b["n"] > 10000 and b["mean"] == pytest.approx(-1.0, abs=0.5), (k, lb, b["mean"])   # スプレッドの分だけ負ける


def test_check_counts_only(monkeypatch):
    use(monkeypatch, "random", seed=3)
    rep = X.check("x", "y")
    text = json.dumps(X.OK._clean(rep), ensure_ascii=False)
    assert rep["missing"] == [] and rep["talib"]["n_patterns"] == 61 and rep["m"] == 1360
    assert rep["B"]["countable"] > 10000 and rep["A"]["atr_median_pips"] > 0 and len(rep["B"]["counts"]) == 34
    for word in ("mean", "pnl", "verdict", "win"):
        assert word not in text, word


def test_run_writes_once(monkeypatch, tmp_path):
    use(monkeypatch, "random", seed=4)
    monkeypatch.setattr(X, "PREREG", os.path.join(ROOT, X.PREREG))
    monkeypatch.setattr(X, "N_PERM", 20)
    monkeypatch.chdir(tmp_path)
    assert X.main(["run", "--dir", "x", "--duka", "y"]) == 0
    rec = json.load(open(X.OUT_JSON, encoding="utf-8"))
    assert rec["kind"] == "backtest" and rec["unit"] == "pips" and rec["verdicts"]["CKX"]["status"] == "stop"
    assert rec["prereg_sha256"] and len(rec["table"]) == 1360 and len(rec["by_exit"]) == 20
    md = open(X.OUT_MD, encoding="utf-8").read()
    assert "出口ごとのまとめ" in md and "投資助言ではありません" in md
    with pytest.raises(SystemExit):
        X.main(["run", "--dir", "x", "--duka", "y"])


def test_run_stops_when_there_are_no_bars(monkeypatch):
    seen, old = use(monkeypatch, "random", seed=5)
    old[PAIR] = old[PAIR].iloc[:0]
    with pytest.raises(SystemExit):
        X.run_all("x", "y", n_perm=5, log=lambda *a: None)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
