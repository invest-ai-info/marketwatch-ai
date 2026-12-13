# -*- coding: utf-8 -*-
"""CK（candle5_lab.py）のテスト。本物の値段は使わない＝作った足だけで、決まりどおりに動くかを見る。

要の確かめ：
  ① 効く形をわざと埋め込む（包み線の次から6本上がる）と、主の問い（費用後）と副の問い（費用前）の両方で見つける
  ② でたらめな値動き（スプレッド1pips）では、費用後に残る形は出ない
  ③ 形は途切れない並び（5分ちょうどの間）の中だけで作る＝週末や欠けをまたいだ形は作らない
"""
import json
import math
import os
import sys

import numpy as np
import pandas as pd
import pytest
import talib  # noqa: F401  （無ければ落とす＝黙って飛ばさない。tests.yml で入れる）

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import candle5_lab as C  # noqa: E402
import screen_judge as J  # noqa: E402



def frame(o, h, l, c, start="2019-01-07 00:00", spread=1.0, pair="USDJPY", freq="5min"):
    pp = C.pip(pair)
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=len(o), freq=freq)
    return pd.DataFrame({"open": np.asarray(o, float), "high": np.asarray(h, float), "low": np.asarray(l, float),
                         "close": np.asarray(c, float), "so": spread * pp}, index=idx)


def random_seg(rng, n, px, pp, noise=2.0):
    c = px + np.cumsum(rng.normal(0, noise, n)) * pp
    o = np.r_[px, c[:-1]]
    h = np.maximum(o, c) + np.abs(rng.normal(0, 1.0, n)) * pp
    l = np.minimum(o, c) - np.abs(rng.normal(0, 1.0, n)) * pp
    return o, h, l, c


def planted_seg(rng, n, px, pp, every=30):
    """静かな値動き（1本 0.3pips）の中に、30本ごとに「陰線 → 包み線の陽線 → 6本続けて 1.5pips ずつ上げる」を埋め込む"""
    o, h, l, c = (np.empty(n) for _ in range(4))
    x = px
    k = 0
    while k < n:
        if k % every == 5 and k + 9 < n:
            # 陰線（x+2 → x）・包み線の陽線（x−0.5 → x+3）
            o[k], c[k] = x + 2 * pp, x
            h[k], l[k] = x + 2.3 * pp, x - 0.3 * pp
            o[k + 1], c[k + 1] = x - 0.5 * pp, x + 3 * pp
            h[k + 1], l[k + 1] = x + 3.2 * pp, x - 0.7 * pp
            y = x + 3 * pp
            for j in range(k + 2, k + 9):
                o[j], c[j] = y, y + 1.5 * pp
                h[j], l[j] = y + 1.7 * pp, y - 0.2 * pp
                y += 1.5 * pp
            x = y
            k += 9
            continue
        d = rng.normal(0, 0.3) * pp
        o[k], c[k] = x, x + d
        h[k], l[k] = max(o[k], c[k]) + abs(rng.normal(0, 0.2)) * pp, min(o[k], c[k]) - abs(rng.normal(0, 0.2)) * pp
        x = c[k]
        k += 1
    return o, h, l, c


def synth(kind, start, end, seed, seg_len=600, step_weeks=6, spread=1.0):
    """ペアごとの5分足（途切れない並びを step_weeks 週ごとに1つ・並びの間は空く）"""
    out = {}
    for pi, p in enumerate(C.PAIRS):
        rng = np.random.default_rng(seed * 100 + pi)
        pp = C.pip(p)
        px = 100.0 if p.endswith("JPY") else 1.1
        parts = []
        t = pd.Timestamp(start, tz="UTC")
        while t < pd.Timestamp(end, tz="UTC"):
            o, h, l, c = (planted_seg if kind == "planted" else random_seg)(rng, seg_len, px, pp)
            idx = pd.date_range(t, periods=seg_len, freq="5min")
            parts.append(pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "so": spread * pp}, index=idx))
            px = c[-1]
            t += pd.Timedelta(weeks=step_weeks)
        out[p] = pd.concat(parts)
    return out


def use(monkeypatch, kind, seed=1):
    old = synth(kind, "2017-01-02", "2022-05-25", seed)
    seen = synth(kind, "2022-06-06", "2026-09-15", seed + 50)
    monkeypatch.setattr(C, "load_all", lambda a, b: (seen, old))
    return seen, old


# ════════════════════ 部品 ════════════════════

def test_talib_has_61_patterns_and_every_name_has_a_japanese_label():
    names = C.pattern_names()
    assert len(names) == 61 == C.N_PATTERNS
    assert set(names) == set(C.JA)
    cids = C.all_cids(names)
    assert len(cids) == 122 == C.M_Q2 and len(cids) * 2 == 244 == C.M_Q1
    assert C.ja_of("CDLENGULFING+") == "包み線（抱き線）（買いの形）" and C.ja_of("BASE_UP") == "陽線の次に買い"


def test_segment_bounds_split_on_any_gap():
    base = pd.Timestamp("2020-01-06", tz="UTC").value
    T = np.array([0, 5, 10, 20, 25, 35], np.int64) * 60 * 10 ** 9 + base
    last, bounds = C.segment_bounds(T)
    assert bounds == [(0, 3), (3, 5), (5, 6)]
    assert last.tolist() == [2, 2, 2, 4, 4, 5]
    assert C.segment_bounds(np.zeros(0, np.int64))[1] == []


def test_band_of_jst_hours():
    assert C.band_of([8, 14, 15, 20, 21, 0, 1, 2, 7]).tolist() == [0, 0, 1, 1, 2, 2, 2, 3, 3]


def test_engulfing_is_not_made_across_a_gap():
    """陰線 → 陽線の包み線。並びがつながっていれば出る・2本の間が空いていれば出ない"""
    rng = np.random.default_rng(3)
    o, h, l, c = random_seg(rng, 40, 100.0, 0.01, noise=0.3)
    o, h, l, c = (np.r_[a, np.zeros(2)] for a in (o, h, l, c))
    x = c[39]
    o[40], c[40], h[40], l[40] = x + 0.02, x, x + 0.023, x - 0.003
    o[41], c[41], h[41], l[41] = x - 0.005, x + 0.03, x + 0.032, x - 0.007
    df = frame(o, h, l, c)
    P = C.prepare(df, "USDJPY", C.SPLIT_B)
    s = C.pattern_sign(talib.CDLENGULFING, P)
    assert s[41] == 1
    gapped = df.copy()
    gapped.index = gapped.index.where(np.arange(len(df)) < 41, gapped.index + pd.Timedelta(minutes=5))
    Pg = C.prepare(gapped, "USDJPY", C.SPLIT_B)
    assert len(Pg["bounds"]) == 2 and C.pattern_sign(talib.CDLENGULFING, Pg)[41] == 0


def test_prepare_returns_and_costs():
    """入る＝次の足の始値・出る＝6本後の始値。買い＝買値で入る・売り＝買値で出る。スプレッド 2.5pips 超・並びの最後の13本は数えない"""
    n = 40
    o = 100.0 + 0.01 * np.arange(n)            # 1本ごとに +1pip
    c = o + 0.01
    h, l = c + 0.001, o - 0.001
    df = frame(o, h, l, c, spread=1.0)
    df.iloc[10, df.columns.get_loc("so")] = 3.0 * 0.01      # 10本目の始まりのスプレッドが 3pips
    df.iloc[8, df.columns.get_loc("so")] = 0.5 * 0.01        # 8本目は 0.5pips（売りの出口の費用）
    P = C.prepare(df, "USDJPY", C.SPLIT_B)
    assert P["valid"][0] and abs(P["before"][6][0] - 6.0) < 1e-4 and abs(P["before"][1][0] - 1.0) < 1e-4
    assert abs(P["before"][12][0] - 12.0) < 1e-4
    assert abs(P["after_long"][0] - (6.0 - 1.0)) < 1e-4          # 費用＝入る足（1本目）のスプレッド
    assert abs(P["after_short"][1] - (-6.0 - 0.5)) < 1e-4         # 費用＝出る足（8本目）のスプレッド
    assert not P["valid"][9]                                       # 入る足（10本目）のスプレッドが 3pips
    assert P["valid"][n - 14] and not P["valid"][n - 13]          # t+1+12 が最後の足まで
    assert np.isnan(P["after_long"][n - 1])


def test_prepare_halves_weeks_and_empty():
    df = frame(np.full(30, 1.1), np.full(30, 1.1001), np.full(30, 1.0999), np.full(30, 1.1), start="2019-09-30 14:00", pair="EURUSD")
    P = C.prepare(df, "EURUSD", C.SPLIT_B)
    # 2019-09-30 14:00 UTC＝日本時間 23:00（前半）／15:00 UTC 以降＝10-01（後半）
    assert P["first"][0] and not P["first"][-1]
    assert len(set(P["week"].tolist())) == 1
    empty = pd.DataFrame({k: pd.Series(dtype=float) for k in ("open", "high", "low", "close", "so")}, index=pd.DatetimeIndex([], tz="UTC"))
    E = C.prepare(empty, "EURUSD", C.SPLIT_B)
    assert E["n"] == 0 and E["bounds"] == [] and not E["valid"].any()


def test_cstats_is_the_same_as_screen_judge():
    rng = np.random.default_rng(5)
    days = pd.date_range("2020-01-01", periods=300, freq="D")
    dates = [str(d.date()) for d in days for _ in range(3)]
    r = rng.normal(0.1, 1.0, len(dates))
    wk = [int(J.week_of(d).replace("-W", "")) for d in dates]
    a, b = C.cstats(r, wk), J.cluster_stats(r, dates)
    for k in ("n", "mean", "se", "lo", "hi", "t", "win"):
        assert a[k] == pytest.approx(b[k])
    assert a["p1"] == pytest.approx(b["p"]) and a["p2"] == pytest.approx(2 * min(b["p"], 1 - b["p"]))
    assert C.cstats([], [])["n"] == 0 and C.cstats([], [])["p1"] == 1.0


def test_placebo_is_reproducible_and_sane():
    old = synth("random", "2017-01-02", "2018-01-01", 2)
    P = {p: C.prepare(old[p], p, C.SPLIT_B) for p in C.PAIRS}
    counts = {"USDJPY": 50, "EURUSD": 30}
    a = C.placebo(P, counts, 1, 100.0, "X:順", n_perm=50)
    b = C.placebo(P, counts, 1, 100.0, "X:順", n_perm=50)
    assert a == b and a[0] == 0.0 and a[1] < 0            # 費用のぶんマイナス・本物 +100 にはどれも届かない
    assert C.placebo(P, counts, -1, -100.0, "X:逆", n_perm=50)[0] == 1.0
    assert C.placebo(P, {}, 1, 0.0, "Y", n_perm=50) == (None, None)


def test_judge_refuses_a_different_number_of_tests():
    with pytest.raises(SystemExit):
        C.judge_q1({}, {}, {}, ["CDLDOJI+"], n_perm=1)
    with pytest.raises(SystemExit):
        C.judge_q2({}, {}, ["CDLDOJI+"])


def test_verdicts_rows():
    best = {"cid": "CDLDOJI+", "dir": "逆", "n": 500, "mean": -0.4, "lo": -0.9, "hi": 0.1}
    titles, v = C.verdicts_of({"survivors": [], "rows": [], "best": best}, "2026-12-14")
    assert list(v) == ["CK"] and v["CK"]["status"] == "stop" and v["CK"]["n"] == 500 and "十字線" in v["CK"]["reason"]
    row = dict(best, id="CDLDOJI+:逆", stage="両方の期間で残った", A={"n": 300, "mean": 0.5, "lo": 0.1, "hi": 0.9})
    titles, v = C.verdicts_of({"survivors": ["CDLDOJI+:逆"], "rows": [row], "best": best}, "2026-12-14")
    assert v["CK-CDLDOJI+逆"]["status"] == "plus" and v["CK-CDLDOJI+逆"]["n"] == 300 and v["CK"]["status"] == "stop"
    assert set(titles) == {"CK", "CK-CDLDOJI+逆"}


def test_prereg_section_has_the_same_numbers_as_the_code():
    sha = C.OK.section_sha256(os.path.join(ROOT, C.PREREG), C.SECTION)
    assert sha, "PILLAR_PREREG.md に「CK」の節が無い"
    text = open(os.path.join(ROOT, C.PREREG), encoding="utf-8").read()
    i = text.find("\n" + C.SECTION)
    j = text.find("\n## ", i + 1)
    sec = text[i:(j if j >= 0 else len(text))]
    for s in ("61", "m＝244", "m＝122", "2.5pips", "200 未満", "100 未満", "2019-10-01", "2024-08-01", "1,000 回", "6本", "t+1+12"):
        assert s in sec, s


def test_constants_are_the_registered_values():
    assert (C.H_MAIN, C.HORIZONS, C.H_MAX, C.SPREAD_MAX) == (6, (1, 3, 6, 12), 12, 2.5)
    assert (C.N_MIN_B, C.N_MIN_A, C.Q, C.ALPHA, C.N_PERM) == (200, 100, 0.05, 0.05, 1000)
    assert (C.SPLIT_B, C.SPLIT_A, C.SEEN_START, C.OLD) == ("2019-10-01", "2024-08-01", "2022-06-01", ("2017-01-01", "2022-05-31"))
    assert (C.M_Q1, C.M_Q2, C.BAR_NS) == (244, 122, 300 * 10 ** 9)
    assert C.PAIRS == ("USDJPY", "EURUSD", "GBPUSD", "EURJPY", "GBPJPY", "AUDJPY", "AUDUSD")


def _st(n, mean, t):
    se = abs(mean / t) if t else math.inf
    return {"n": n, "mean": mean, "se": se, "lo": mean - 1.96 * se, "hi": mean + 1.96 * se, "t": t,
            "p1": 0.5 * math.erfc(t / math.sqrt(2)), "p2": math.erfc(abs(t) / math.sqrt(2)), "win": 0.5}


def _fake(n, d=1, f=(0.0, 0.1, (0.0, 0.0)), r=(0.0, 0.1, (0.0, 0.0)), q2=(0.01, 0.1, (0.01, 0.01))):
    return {"n": n, "d": d, "counts": {"USDJPY": n}, "before": {}, "by_pair": {}, "by_band": {},
            "順": _st(n, f[0], f[1]), "順_half": list(f[2]), "逆": _st(n, r[0], r[1]), "逆_half": list(r[2]),
            "q2": _st(n, q2[0], q2[1]), "q2_half": list(q2[2])}


def test_judge_paths(monkeypatch):
    """前半後半の割れ・A は 0.05÷k・偽薬の向き（逆は反対）・副の問いは両側"""
    calls = {}

    def fake_placebo(P, counts, side, real_mean, tid, n_perm=C.N_PERM):
        calls[tid] = side
        return 0.0, -1.0
    monkeypatch.setattr(C, "placebo", fake_placebo)
    cids = C.all_cids(C.pattern_names())
    SBs = {"CDLENGULFING+": _fake(1000, 1, f=(2.0, 8.0, (1.5, 2.5))),
           "CDLHAMMER+": _fake(1000, 1, f=(2.0, 8.0, (-0.5, 3.0))),
           "CDLDOJI+": _fake(1000, 1, r=(2.0, 7.0, (2.0, 2.0))),
           "CDLSHOOTINGSTAR-": _fake(1000, -1, q2=(-0.5, -6.0, (-0.4, -0.6))),
           "CDLTAKURI+": _fake(150, 1, f=(5.0, 9.0, (5.0, 5.0)), q2=(3.0, 9.0, (3.0, 3.0)))}
    SAs = {"CDLENGULFING+": _fake(500, 1, f=(1.0, 2.2, (0.8, 1.2))),        # 片側 p≈0.014 < 0.05÷2
           "CDLDOJI+": _fake(500, 1, r=(1.0, 1.8, (1.0, 1.0))),             # 片側 p≈0.036 ≥ 0.05÷2
           "CDLSHOOTINGSTAR-": _fake(500, -1, q2=(-0.4, -5.0, (-0.3, -0.5)))}
    q1 = C.judge_q1(SBs, SAs, {}, cids, n_perm=10)
    st = {r["id"]: r["stage"] for r in q1["rows"]}
    assert q1["k1"] == 2 and q1["survivors"] == ["CDLENGULFING+:順"]
    assert st["CDLHAMMER+:順"] == "前半と後半で割れた" and st["CDLDOJI+:逆"] == "最近の期間で消えた"
    assert st["CDLTAKURI+:順"] == "件数不足" and st["CDL2CROWS-:順"] == "件数不足"
    tak = next(r for r in q1["rows"] if r["id"] == "CDLTAKURI+:順")
    assert tak["p"] == 1.0 and not tak["bh"]                   # 200 未満は多重検定の順位にも入れない（p＝1）
    assert calls == {"CDLENGULFING+:順": 1, "CDLDOJI+:逆": -1}
    q2 = C.judge_q2(SBs, SAs, cids)
    assert q2["confirmed"] == ["CDLSHOOTINGSTAR-"] and q2["k2"] == 1
    tak2 = next(r for r in q2["rows"] if r["id"] == "CDLTAKURI+")
    assert tak2["p"] == 1.0 and not tak2["bh"] and tak2["stage"] == "件数不足"


# ════════════════════ 通しの確かめ ════════════════════

def test_planted_engulfing_is_found_in_both_questions(monkeypatch):
    use(monkeypatch, "planted")
    res = C.run_all("x", "y", n_perm=100, log=lambda *a: None)
    q1, q2 = res["q1"], res["q2"]
    assert "CDLENGULFING+:順" in q1["survivors"], q1["counts"]
    assert "CDLENGULFING+:逆" not in q1["stage1"]
    assert "CDLENGULFING+" in q2["confirmed"]
    row = next(r for r in q1["rows"] if r["id"] == "CDLENGULFING+:順")
    # 埋め込んだ分（+9pips − スプレッド 1pips）と、静かな足の中で TA-Lib が見つけたでたらめな包み線（−1pips 前後）が混ざる
    assert row["mean"] > 1 and row["placebo_p"] == 0.0 and row["A"]["mean"] > 1
    assert res["SB"]["CDLENGULFING+"]["counts"]["USDJPY"] >= 30


def test_random_walk_leaves_nothing_after_costs(monkeypatch):
    use(monkeypatch, "random", seed=7)
    res = C.run_all("x", "y", n_perm=50, log=lambda *a: None)
    assert res["q1"]["survivors"] == [] and res["q1"]["k1"] == 0
    assert res["q2"]["confirmed"] == []
    base = res["base"]["B"]["BASE_ALL"]
    assert base["n"] > 10000 and base["順"]["mean"] == pytest.approx(-1.0, abs=0.3)    # でたらめに買う＝スプレッドのぶん負ける
    assert sum(res["q1"]["counts"].values()) == 244 and sum(res["q2"]["counts"].values()) == 122


def test_check_counts_only(monkeypatch):
    use(monkeypatch, "random", seed=3)
    rep = C.check("x", "y")
    text = json.dumps(C.OK._clean(rep), ensure_ascii=False)
    assert rep["missing"] == [] and rep["talib"]["n_patterns"] == 61
    assert rep["B"]["fired"] > 10 and rep["B"]["signals_total"] > 1000 and rep["A"]["countable"]["USDJPY"] > 0
    for word in ("mean", "after", "before", "verdict"):
        assert word not in text, word                                    # 損益は数えない


def test_run_writes_once(monkeypatch, tmp_path):
    use(monkeypatch, "random", seed=4)
    monkeypatch.setattr(C, "PREREG", os.path.join(ROOT, C.PREREG))
    monkeypatch.setattr(C, "N_PERM", 20)
    monkeypatch.chdir(tmp_path)
    assert C.main(["run", "--dir", "x", "--duka", "y"]) == 0
    rec = json.load(open(C.OUT_JSON, encoding="utf-8"))
    assert rec["kind"] == "backtest" and rec["unit"] == "pips" and rec["verdicts"]["CK"]["status"] == "stop"
    assert rec["prereg_sha256"] and rec["talib"]["n_patterns"] == 61 and len(rec["table"]) == 122
    assert os.path.exists(C.OUT_MD) and os.path.exists(C.OUT_CSV)
    md = open(C.OUT_MD, encoding="utf-8").read()
    assert "主の問い（費用後）" in md and "投資助言ではありません" in md
    with pytest.raises(SystemExit):
        C.main(["run", "--dir", "x", "--duka", "y"])                    # 1回だけ


def test_run_stops_when_a_pair_has_no_bars(monkeypatch):
    seen, old = use(monkeypatch, "random", seed=5)
    old["AUDUSD"] = old["AUDUSD"].iloc[:0]
    with pytest.raises(SystemExit):
        C.run_all("x", "y", n_perm=5, log=lambda *a: None)


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
