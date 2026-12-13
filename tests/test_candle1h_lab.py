# -*- coding: utf-8 -*-
"""CKH（candle1h_lab.py）のテスト。本物の値段は使わない＝作った足だけで、決まりどおりに動くかを見る。

要の確かめ：
  ① 5分足から1時間足を組む所（毎時0分で区切る・5分足が6本未満の時間は作らない・始値とスプレッドは最初の5分足）
  ② 効く形をわざと埋め込む（1時間足の包み線の次から6本上がる）と、主の問い（費用後）と副の問い（費用前）の両方で見つける
  ③ でたらめな値動き（スプレッド1pips）では、費用後に残る形は出ない
  ④ 形は途切れない並び（1時間ちょうどの間）の中だけで作る
  ⑤ CK（candle5_lab.py）の決まりは変わらない（写しを作っても元は動かない）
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
import candle1h_lab as C  # noqa: E402
import candle5_lab as C5  # noqa: E402
import screen_judge as J  # noqa: E402

PAIR = "GBPJPY"


def frame(o, h, l, c, start="2019-01-07 00:00", spread=1.0, pair=PAIR, freq="1h"):
    pp = C.pip(pair)
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=len(o), freq=freq)
    return pd.DataFrame({"open": np.asarray(o, float), "high": np.asarray(h, float), "low": np.asarray(l, float),
                         "close": np.asarray(c, float), "so": spread * pp}, index=idx)


def expand(H):
    """1時間足 → 5分足12本ずつ（to_hourly で元の1時間足にちょうど戻る形）"""
    O, Hh, L, Cc = (H[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    path = O[:, None] + (Cc - O)[:, None] * np.arange(13)[None, :] / 12
    op, cl = path[:, :12], path[:, 1:]
    hi, lo = np.maximum(op, cl), np.minimum(op, cl)
    hi[:, 3], lo[:, 8] = Hh, L
    t = H.index.as_unit("ns").asi8[:, None] + np.arange(12)[None, :] * 5 * 60 * 10 ** 9
    so = np.repeat(H["so"].to_numpy(float)[:, None], 12, axis=1)
    return pd.DataFrame({"open": op.ravel(), "high": hi.ravel(), "low": lo.ravel(), "close": cl.ravel(), "so": so.ravel()},
                        index=pd.DatetimeIndex(t.ravel(), tz="UTC"))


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
    """ポンド円の5分足（1時間足で seg_len 本の途切れない並びを step_weeks 週ごとに1つ → 5分足12本ずつに広げる）"""
    rng = np.random.default_rng(seed * 100)
    pp = C.pip(PAIR)
    px = 150.0
    parts = []
    t = pd.Timestamp(start, tz="UTC")
    while t < pd.Timestamp(end, tz="UTC"):
        o, h, l, c = (planted_seg if kind == "planted" else random_seg)(rng, seg_len, px, pp)
        idx = pd.date_range(t, periods=seg_len, freq="1h")
        parts.append(expand(pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "so": spread * pp}, index=idx)))
        px = c[-1]
        t += pd.Timedelta(weeks=step_weeks)
    return {PAIR: pd.concat(parts)}


def use(monkeypatch, kind, seed=1):
    old = synth(kind, "2017-01-02", "2022-05-25", seed)
    seen = synth(kind, "2022-06-06", "2026-09-15", seed + 50)
    monkeypatch.setattr(C, "load_all", lambda a, b: (seen, old))
    return seen, old


# ════════════════════ 1時間足の組み方 ════════════════════

def test_expand_then_to_hourly_gives_back_the_same_bars():
    rng = np.random.default_rng(11)
    o, h, l, c = random_seg(rng, 50, 150.0, 0.01)
    H = frame(o, h, l, c, start="2020-03-02 00:00", spread=1.3)
    back, rep = C.to_hourly(expand(H))
    assert rep == {"bars5": 600, "hours": 50, "hours_short": 0}
    pd.testing.assert_frame_equal(back, H.astype(float), check_freq=False, check_index_type=False)


def test_to_hourly_first_bar_spread_short_hours_and_boundaries():
    t0 = pd.Timestamp("2020-03-02 10:00", tz="UTC")
    idx = list(pd.date_range(t0 + pd.Timedelta(minutes=5), periods=11, freq="5min"))     # 10時台：:00 の足が欠けている（11本）
    idx += list(pd.date_range(t0 + pd.Timedelta(hours=1), periods=5, freq="5min"))      # 11時台：5本だけ＝作らない
    idx += list(pd.date_range(t0 + pd.Timedelta(hours=2), periods=12, freq="5min"))     # 12時台：12本
    n = len(idx)
    o = 150.0 + 0.01 * np.arange(n)
    df = pd.DataFrame({"open": o, "high": o + 0.05, "low": o - 0.05, "close": o + 0.005, "so": 0.01 * (1 + np.arange(n))},
                      index=pd.DatetimeIndex(idx))
    df.iloc[4, df.columns.get_loc("high")] = 151.0                                       # 10時台の高値
    H, rep = C.to_hourly(df)
    assert rep == {"bars5": 28, "hours": 3, "hours_short": 1}
    assert list(H.index) == [t0, t0 + pd.Timedelta(hours=2)]
    assert H["open"].iloc[0] == pytest.approx(150.0) and H["so"].iloc[0] == pytest.approx(0.01)   # 最初の5分足（:05）の始値とスプレッド
    assert H["high"].iloc[0] == pytest.approx(151.0) and H["close"].iloc[0] == pytest.approx(o[10] + 0.005)
    assert H["low"].iloc[1] == pytest.approx(o[16] - 0.05) and H["so"].iloc[1] == pytest.approx(0.01 * 17)
    P = C.prepare(H, PAIR, C.SPLIT_B)
    assert P["bounds"] == [(0, 1), (1, 2)]                                               # 作らなかった時間で並びが切れる
    E, er = C.to_hourly(df.iloc[:0])
    assert er["hours"] == 0 and len(E) == 0 and C.prepare(E, PAIR, C.SPLIT_B)["n"] == 0


def test_hourly_all_and_b_spread_floor(monkeypatch):
    """B のスプレッドの下限＝A の同じ時間（日本時間）の5分足の始まりのスプレッドの中央値（CK と同じ式）"""
    a5 = expand(frame(np.full(48, 150.0), np.full(48, 150.1), np.full(48, 149.9), np.full(48, 150.0), start="2023-01-02 00:00", spread=2.0))
    b5 = expand(frame(np.full(48, 150.0), np.full(48, 150.1), np.full(48, 149.9), np.full(48, 150.0), start="2018-01-01 00:00", spread=0.5))
    monkeypatch.setattr(C.K, "read_mt5", lambda folder, p: a5)
    monkeypatch.setattr(C.K, "read_duka", lambda root, p: b5)
    seen5, old5 = C.load_all("x", "y")
    assert old5[PAIR]["so"].to_numpy() == pytest.approx(np.full(len(b5), 0.02))
    seen, old, rep = C.hourly_all(seen5, old5)
    assert len(seen[PAIR]) == len(old[PAIR]) == 48 and rep["B"][PAIR]["hours_short"] == 0


# ════════════════════ 部品（CK と同じ） ════════════════════

def test_talib_has_61_patterns_and_every_name_has_a_japanese_label():
    names = C.pattern_names()
    assert len(names) == 61 == C.N_PATTERNS
    cids = C.all_cids(names)
    assert len(cids) == 122 == C.M_Q2 and len(cids) * 2 == 244 == C.M_Q1


def test_segment_bounds_split_on_any_gap():
    base = pd.Timestamp("2020-01-06", tz="UTC").value
    T = np.array([0, 1, 2, 4, 5, 7], np.int64) * 3600 * 10 ** 9 + base
    last, bounds = C.segment_bounds(T)
    assert bounds == [(0, 3), (3, 5), (5, 6)]
    assert last.tolist() == [2, 2, 2, 4, 4, 5]


def test_engulfing_is_not_made_across_a_gap():
    rng = np.random.default_rng(3)
    o, h, l, c = random_seg(rng, 40, 150.0, 0.01, noise=0.3)
    o, h, l, c = (np.r_[a, np.zeros(2)] for a in (o, h, l, c))
    x = c[39]
    o[40], c[40], h[40], l[40] = x + 0.02, x, x + 0.023, x - 0.003
    o[41], c[41], h[41], l[41] = x - 0.005, x + 0.03, x + 0.032, x - 0.007
    df = frame(o, h, l, c)
    P = C.prepare(df, PAIR, C.SPLIT_B)
    assert C.pattern_sign(talib.CDLENGULFING, P)[41] == 1
    gapped = df.copy()
    gapped.index = gapped.index.where(np.arange(len(df)) < 41, gapped.index + pd.Timedelta(hours=1))
    Pg = C.prepare(gapped, PAIR, C.SPLIT_B)
    assert len(Pg["bounds"]) == 2 and C.pattern_sign(talib.CDLENGULFING, Pg)[41] == 0


def test_prepare_returns_and_costs():
    """入る＝次の足の始値・出る＝6本（6時間）後の始値。買い＝買値で入る・売り＝買値で出る。スプレッド 2.5pips 超・並びの最後の13本は数えない"""
    n = 40
    o = 150.0 + 0.01 * np.arange(n)
    c = o + 0.01
    h, l = c + 0.001, o - 0.001
    df = frame(o, h, l, c, spread=1.0)
    df.iloc[10, df.columns.get_loc("so")] = 3.0 * 0.01
    df.iloc[8, df.columns.get_loc("so")] = 0.5 * 0.01
    P = C.prepare(df, PAIR, C.SPLIT_B)
    assert P["valid"][0] and abs(P["before"][6][0] - 6.0) < 1e-4 and abs(P["before"][12][0] - 12.0) < 1e-4
    assert abs(P["after_long"][0] - (6.0 - 1.0)) < 1e-4
    assert abs(P["after_short"][1] - (-6.0 - 0.5)) < 1e-4
    assert not P["valid"][9]
    assert P["valid"][n - 14] and not P["valid"][n - 13]


def test_prepare_halves_weeks():
    df = frame(np.full(30, 150.0), np.full(30, 150.1), np.full(30, 149.9), np.full(30, 150.0), start="2019-09-30 14:00")
    P = C.prepare(df, PAIR, C.SPLIT_B)
    # 2019-09-30 14:00 UTC＝日本時間 23:00（前半）／15:00 UTC 以降＝10-01（後半）・同じ ISO 週
    assert P["first"][0] and not P["first"][1] and len(set(P["week"].tolist())) == 1


def test_cstats_is_the_same_as_screen_judge():
    rng = np.random.default_rng(5)
    days = pd.date_range("2020-01-01", periods=300, freq="D")
    dates = [str(d.date()) for d in days for _ in range(3)]
    r = rng.normal(0.1, 1.0, len(dates))
    wk = [int(J.week_of(d).replace("-W", "")) for d in dates]
    a, b = C.cstats(r, wk), J.cluster_stats(r, dates)
    for k in ("n", "mean", "se", "lo", "hi", "t", "win"):
        assert a[k] == pytest.approx(b[k])


def test_placebo_is_reproducible_and_sane():
    old = synth("random", "2017-01-02", "2018-01-01", 2)
    P = {p: C.prepare(C.to_hourly(old[p])[0], p, C.SPLIT_B) for p in C.PAIRS}
    a = C.placebo(P, {PAIR: 50}, 1, 100.0, "X:順", n_perm=50)
    assert a == C.placebo(P, {PAIR: 50}, 1, 100.0, "X:順", n_perm=50) and a[0] == 0.0 and a[1] < 0
    assert C.placebo(P, {PAIR: 50}, -1, -100.0, "X:逆", n_perm=50)[0] == 1.0


def test_verdicts_rows():
    best = {"cid": "CDLDOJI+", "dir": "逆", "n": 500, "mean": -0.4, "lo": -0.9, "hi": 0.1}
    titles, v = C.verdicts_of({"survivors": [], "rows": [], "best": best}, "2026-12-14")
    assert list(v) == ["CKH"] and v["CKH"]["status"] == "stop" and "ポンド円の1時間足" in v["CKH"]["reason"]
    row = dict(best, id="CDLDOJI+:逆", stage="両方の期間で残った", A={"n": 300, "mean": 0.5, "lo": 0.1, "hi": 0.9})
    titles, v = C.verdicts_of({"survivors": ["CDLDOJI+:逆"], "rows": [row], "best": best}, "2026-12-14")
    assert v["CKH-CDLDOJI+逆"]["status"] == "plus" and set(titles) == {"CKH", "CKH-CDLDOJI+逆"}


def test_prereg_section_has_the_same_numbers_as_the_code():
    assert C.OK.section_sha256(os.path.join(ROOT, C.PREREG), C.SECTION), "PILLAR_PREREG.md に「CKH」の節が無い"
    text = open(os.path.join(ROOT, C.PREREG), encoding="utf-8").read()
    i = text.find("\n" + C.SECTION)
    j = text.find("\n## ", i + 1)
    sec = text[i:(j if j >= 0 else len(text))]
    for s in ("61", "m＝244", "m＝122", "2.5pips", "200 未満", "100 未満", "2019-10-01", "2024-08-01", "1,000 回", "6本", "t+1+12",
              "ポンド円だけ", "1時間足", "6本以上", "UTC の毎時0分"):
        assert s in sec, s


def test_constants_are_the_registered_values():
    assert (C.H_MAIN, C.HORIZONS, C.H_MAX, C.SPREAD_MAX) == (6, (1, 3, 6, 12), 12, 2.5)
    assert (C.N_MIN_B, C.N_MIN_A, C.Q, C.ALPHA, C.N_PERM) == (200, 100, 0.05, 0.05, 1000)
    assert (C.SPLIT_B, C.SPLIT_A, C.SEEN_START, C.OLD) == ("2019-10-01", "2024-08-01", "2022-06-01", ("2017-01-01", "2022-05-31"))
    assert (C.M_Q1, C.M_Q2, C.BAR_NS, C.MIN5_PER_H) == (244, 122, 3600 * 10 ** 9, 6)
    assert C.PAIRS == ("GBPJPY",) and C.TAG == "CKH" and C.OUT_JSON == "candle1h-lab.json"


def test_ck_is_untouched():
    """写しを作っても CK の決まりはそのまま（同じ実行の中で両方を読み込んでも）"""
    assert C5.PAIRS == ("USDJPY", "EURUSD", "GBPUSD", "EURJPY", "GBPJPY", "AUDJPY", "AUDUSD")
    assert (C5.BAR_NS, C5.TAG, C5.OUT_JSON) == (300 * 10 ** 9, "CK", "candle5-lab.json")
    assert C.JA == C5.JA and C.BANDS == C5.BANDS and C.BASELINES == C5.BASELINES


def _st(n, mean, t):
    se = abs(mean / t) if t else math.inf
    return {"n": n, "mean": mean, "se": se, "lo": mean - 1.96 * se, "hi": mean + 1.96 * se, "t": t,
            "p1": 0.5 * math.erfc(t / math.sqrt(2)), "p2": math.erfc(abs(t) / math.sqrt(2)), "win": 0.5}


def _fake(n, d=1, f=(0.0, 0.1, (0.0, 0.0)), r=(0.0, 0.1, (0.0, 0.0)), q2=(0.01, 0.1, (0.01, 0.01))):
    return {"n": n, "d": d, "counts": {PAIR: n}, "before": {}, "by_pair": {}, "by_band": {},
            "順": _st(n, f[0], f[1]), "順_half": list(f[2]), "逆": _st(n, r[0], r[1]), "逆_half": list(r[2]),
            "q2": _st(n, q2[0], q2[1]), "q2_half": list(q2[2])}


def test_judge_paths(monkeypatch):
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
    SAs = {"CDLENGULFING+": _fake(500, 1, f=(1.0, 2.2, (0.8, 1.2))),
           "CDLDOJI+": _fake(500, 1, r=(1.0, 1.8, (1.0, 1.0))),
           "CDLSHOOTINGSTAR-": _fake(500, -1, q2=(-0.4, -5.0, (-0.3, -0.5)))}
    q1 = C.judge_q1(SBs, SAs, {}, cids, n_perm=10)
    st = {r["id"]: r["stage"] for r in q1["rows"]}
    assert q1["k1"] == 2 and q1["survivors"] == ["CDLENGULFING+:順"]
    assert st["CDLHAMMER+:順"] == "前半と後半で割れた" and st["CDLDOJI+:逆"] == "最近の期間で消えた" and st["CDLTAKURI+:順"] == "件数不足"
    assert calls == {"CDLENGULFING+:順": 1, "CDLDOJI+:逆": -1}
    assert C.judge_q2(SBs, SAs, cids)["confirmed"] == ["CDLSHOOTINGSTAR-"]


# ════════════════════ 通しの確かめ ════════════════════

def test_planted_engulfing_is_found_in_both_questions(monkeypatch):
    use(monkeypatch, "planted")
    res = C.run_all("x", "y", n_perm=100, log=lambda *a: None)
    q1, q2 = res["q1"], res["q2"]
    assert "CDLENGULFING+:順" in q1["survivors"], q1["counts"]
    assert "CDLENGULFING+:逆" not in q1["stage1"]
    assert "CDLENGULFING+" in q2["confirmed"]
    row = next(r for r in q1["rows"] if r["id"] == "CDLENGULFING+:順")
    assert row["mean"] > 1 and row["placebo_p"] == 0.0 and row["A"]["mean"] > 1
    assert res["SB"]["CDLENGULFING+"]["counts"][PAIR] >= 200 and res["hourly"]["B"][PAIR]["hours_short"] == 0


def test_random_walk_leaves_nothing_after_costs(monkeypatch):
    use(monkeypatch, "random", seed=7)
    res = C.run_all("x", "y", n_perm=50, log=lambda *a: None)
    assert res["q1"]["survivors"] == [] and res["q1"]["k1"] == 0
    assert res["q2"]["confirmed"] == []
    base = res["base"]["B"]["BASE_ALL"]
    assert base["n"] > 10000 and base["順"]["mean"] == pytest.approx(-1.0, abs=0.3)
    assert sum(res["q1"]["counts"].values()) == 244 and sum(res["q2"]["counts"].values()) == 122


def test_check_counts_only(monkeypatch):
    use(monkeypatch, "random", seed=3)
    rep = C.check("x", "y")
    text = json.dumps(C.OK._clean(rep), ensure_ascii=False)
    assert rep["missing"] == [] and rep["talib"]["n_patterns"] == 61
    assert rep["B"]["fired"] > 10 and rep["A"]["countable"][PAIR] > 0 and rep["hourly"]["A"][PAIR]["hours"] > 0
    for word in ("mean", "after", "before", "verdict"):
        assert word not in text, word


def test_run_writes_once(monkeypatch, tmp_path):
    use(monkeypatch, "random", seed=4)
    monkeypatch.setattr(C, "PREREG", os.path.join(ROOT, C.PREREG))
    monkeypatch.setattr(C, "N_PERM", 20)
    monkeypatch.chdir(tmp_path)
    assert C.main(["run", "--dir", "x", "--duka", "y"]) == 0
    rec = json.load(open(C.OUT_JSON, encoding="utf-8"))
    assert rec["kind"] == "backtest" and rec["unit"] == "pips" and rec["verdicts"]["CKH"]["status"] == "stop"
    assert rec["prereg_sha256"] and rec["talib"]["n_patterns"] == 61 and len(rec["table"]) == 122 and rec["hourly"]["B"][PAIR]["hours"] > 0
    md = open(C.OUT_MD, encoding="utf-8").read()
    assert "6本＝6時間" in md and "ポンド円の1時間足" in md and "投資助言ではありません" in md
    with pytest.raises(SystemExit):
        C.main(["run", "--dir", "x", "--duka", "y"])


def test_run_stops_when_there_are_no_bars(monkeypatch):
    seen, old = use(monkeypatch, "random", seed=5)
    old[PAIR] = old[PAIR].iloc[:0]
    with pytest.raises(SystemExit):
        C.run_all("x", "y", n_perm=5, log=lambda *a: None)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
