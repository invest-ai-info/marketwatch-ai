# -*- coding: utf-8 -*-
"""IC1（ichimoku_lab.py）のテスト。2026-12-17 新設。値動きは作り物。

確かめること＝①1分足→5分足（売値と買値）②線の計算（転換線・基準線・雲は26本先・遅行スパン）と三役の合図
③約定（買いは買値・売りは売値・下限 1.1pips）と費用前・費用後 ④週の最後の足で出る ⑤入らない足（NY 17時台・金曜の夕方・空き）
⑥ドテンと同じ向きの入り直しなし ⑦1度に1つ（点検 A8）⑧check は損益を出さない → run を1回だけ ⑨判定の決まり ⑩登録の文に指紋。
実行:  python tests/test_ichimoku_lab.py
"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import ichimoku_lab as I  # noqa: E402

UTC = dt.timezone.utc


def ts(y, m, d, h, mi=0):
    return int(dt.datetime(y, m, d, h, mi, tzinfo=UTC).timestamp())


def flat_bars(start, n, bid=110.0, spread=0.008):
    """start（UTC の秒）から5分ごと n 本。売値は動かない・買値＝売値＋spread"""
    t = start + np.arange(n, dtype=np.int64) * I.SLOT
    B = np.zeros((n, 8))
    B[:, [I.BO, I.BH, I.BL, I.BC]] = bid
    B[:, [I.AO, I.AH, I.AL, I.AC]] = bid + spread
    return t, B


def no_sig(n):
    z = np.zeros(n, bool)
    return [z.copy(), z.copy(), z.copy(), z.copy()]


def walk(weeks=3, seed=1):
    """日曜 22:00 UTC〜金曜 21:55 UTC の5分足を weeks 週。売値は乱歩・買値＝売値＋0.8pips"""
    rng = np.random.default_rng(seed)
    ts_, rows = [], []
    p = 110.0
    for w in range(weeks):
        s = ts(2015, 3, 1, 22) + w * 7 * 86400         # 2015-03-01 は日曜
        for k in range((5 * 24) * 12):
            o = p
            c = o + rng.normal(0, 0.03)
            h, l = max(o, c) + abs(rng.normal(0, 0.01)), min(o, c) - abs(rng.normal(0, 0.01))
            rows.append([o, h, l, c, o + 0.008, h + 0.008, l + 0.008, c + 0.008])
            ts_.append(s + k * I.SLOT)
            p = c
    return np.array(ts_, np.int64), np.array(rows)


def test_minute_to_5min_bars():
    t = ts(2015, 3, 2, 0) + np.arange(10, dtype=np.int64) * 60
    m = np.column_stack([np.arange(10) + 100.0, np.arange(10) + 100.5, np.arange(10) + 99.5, np.arange(10) + 100.2,
                         np.arange(10) + 100.01, np.arange(10) + 100.51, np.arange(10) + 99.51, np.arange(10) + 100.21])
    k, b = I.to_bars(t, m)
    assert list(k) == [t[0], t[5]]
    assert b[0, I.BO] == 100.0 and b[0, I.BH] == 104.5 and b[0, I.BL] == 99.5 and b[0, I.BC] == 104.2
    assert abs(b[1, I.AC] - 109.21) < 1e-9 and abs(b[1, I.AO] - 105.01) < 1e-9
    tb = np.array([1, 2, 3], np.int64)
    bid = np.array([[1, 1, 1, 1, 0], [2, 2, 2, 2, 5], [3, 3, 3, 3, 0]], float)
    ta = np.array([2, 3], np.int64)
    ask = np.array([[2.1, 2.1, 2.1, 2.1, 0], [3.1, 3.1, 3.1, 3.1, 0]], float)
    tj, mj = I.join_sides(tb, bid, ta, ask)
    assert list(tj) == [2], "両方そろい・どちらかの量が0より大きい分だけ"
    assert mj[0, I.BC] == 2 and mj[0, I.AC] == 2.1


def test_lines_and_cloud_shift():
    n = 120
    t, B = flat_bars(ts(2015, 3, 2, 0), n)
    hi = 100 + np.arange(n) * 0.01
    B[:, I.BH], B[:, I.BL], B[:, I.BC] = hi + 0.02, hi - 0.02, hi
    L = I.lines(B)
    i = 100
    tk = (B[i - 8:i + 1, I.BH].max() + B[i - 8:i + 1, I.BL].min()) / 2
    kj = (B[i - 25:i + 1, I.BH].max() + B[i - 25:i + 1, I.BL].min()) / 2
    assert abs(L["tk"][i] - tk) < 1e-12 and abs(L["kj"][i] - kj) < 1e-12
    j = i - 26                                           # 雲＝26本前に計算した値
    sa = ((B[j - 8:j + 1, I.BH].max() + B[j - 8:j + 1, I.BL].min()) / 2
          + (B[j - 25:j + 1, I.BH].max() + B[j - 25:j + 1, I.BL].min()) / 2) / 2
    sb = (B[j - 51:j + 1, I.BH].max() + B[j - 51:j + 1, I.BL].min()) / 2
    assert abs(L["top"][i] - max(sa, sb)) < 1e-12 and abs(L["bot"][i] - min(sa, sb)) < 1e-12
    assert L["lag"][i] == B[i - 26, I.BC]
    assert not L["ok"][76] and L["ok"][77], "線がそろうのは 52＋26−1 本目から"
    assert (L["tri"][77:] == 1).all(), "上がり続ける値は三役好転のまま"
    sig = I.systems(L)
    assert sig["Q1"][0].sum() == 0, "前の足も線がそろっていないと合図にしない（最初の足は合図にならない）"


def test_triple_signal_fires_once_when_it_appears():
    n = 200
    t, B = flat_bars(ts(2015, 3, 2, 0), n)
    p = np.r_[np.full(100, 100.0), 100 + np.arange(1, 101) * 0.02]   # 平らのあと上げる
    B[:, I.BH], B[:, I.BL], B[:, I.BC] = p + 0.01, p - 0.01, p
    L = I.lines(B)
    bull, bear = I.systems(L)["Q3"][:2]
    assert bull.sum() == 1 and bear.sum() == 0
    k = int(np.flatnonzero(bull)[0])
    assert L["tri"][k] == 1 and L["tri"][k - 1] != 1


def test_long_fill_cost_floor_and_exit():
    n = 20
    t, B = flat_bars(ts(2015, 3, 3, 1), n, bid=110.0, spread=0.004)   # 0.4pips → 下限 1.1pips
    B[6, [I.BO]] = 110.20
    B[6, [I.AO]] = 110.204
    sig = no_sig(n)
    sig[0][2] = True          # 2本目の終値で買いの合図 → 3本目の始値で買う
    sig[2][5] = True          # 5本目の終値で出る合図 → 6本目の始値で売る
    wl, can, _ = I.flags(t)
    tr = I.simulate(t, B, sig, wl, can)
    assert len(tr) == 1
    x = tr[0]
    assert x["t_in"] == t[3] and x["t_out"] == t[6] and x["t_sig"] == t[2] + I.SLOT
    assert abs(x["px_in"] - 110.011) < 1e-9, "買いは売値＋max（差・1.1pips）"
    assert abs(x["px_out"] - 110.20) < 1e-9, "売りは売値"
    assert abs(x["net"] - (110.20 - 110.011) / 0.01) < 1e-6
    assert abs(x["cost"] - 1.1) < 1e-6 and abs(x["gross"] - x["cost"] - x["net"]) < 1e-6
    assert x["why"] == "signal" and x["bars"] == 3, "3本目の始値〜6本目の始値＝3本"


def test_short_uses_wide_spread_when_wider():
    n = 12
    t, B = flat_bars(ts(2015, 3, 3, 1), n, bid=110.0, spread=0.03)   # 3pips（下限より広い）
    sig = no_sig(n)
    sig[1][1] = True
    sig[3][4] = True
    wl, can, _ = I.flags(t)
    x = I.simulate(t, B, sig, wl, can)[0]
    assert x["side"] == -1 and abs(x["px_in"] - 110.0) < 1e-9 and abs(x["px_out"] - 110.03) < 1e-9
    assert abs(x["net"] + 3.0) < 1e-6 and abs(x["cost"] - 3.0) < 1e-6 and abs(x["gross"]) < 1e-6


def test_week_close_and_no_entry_on_last_bars():
    a = ts(2015, 3, 6, 20)                                     # 金曜 20:00 UTC＝NY 15:00（3/6 は冬時間）
    t1, B1 = flat_bars(a, 24)                                  # 〜金曜 21:55 UTC＝NY 16:55
    t2, B2 = flat_bars(ts(2015, 3, 8, 22), 6)                  # 日曜 22:00 UTC（夏時間に入った＝NY 18:00）
    t, B = np.r_[t1, t2], np.r_[B1, B2]
    B[23, I.BC] = 109.5
    sig = no_sig(len(t))
    sig[0][2] = True
    wl, can, _ = I.flags(t)
    assert wl[23] and not wl[22] and wl[-1]
    tr = I.simulate(t, B, sig, wl, can)
    assert len(tr) == 1 and tr[0]["why"] == "week" and tr[0]["t_out"] == t[23] + I.SLOT
    assert abs(tr[0]["px_out"] - 109.5) < 1e-9
    can_ = I.flags(t)[1]
    k16 = list(t).index(ts(2015, 3, 6, 21))                    # NY 16:00 の足
    assert can_[k16 - 1] and not can_[k16], "金曜の NY 16時以降の合図では入らない（15:55 の足までは入れる）"


def test_no_entry_into_ny17_bar_and_after_gap():
    a = ts(2015, 3, 3, 21, 50)                                 # 冬時間＝NY 16:50
    t, B = flat_bars(a, 6)
    wl, can, why = I.flags(t)
    assert can[0] and not can[1], "入る足が NY 17:00 の足なら入らない"
    t2 = np.r_[t[:3], t[3:] + 2 * 3600]
    assert not I.flags(t2)[1][2], "次の足まで1時間より空けば入らない"
    assert set(why) == {"週の最後の足", "金曜の NY 16時以降", "次の足まで1時間より空く", "入る足が NY 17時台"}


def test_reverse_on_opposite_and_no_same_direction_reentry():
    n = 30
    t, B = flat_bars(ts(2015, 3, 3, 1), n)
    sig = no_sig(n)
    sig[0][2] = True
    sig[2][6] = sig[1][6] = True        # 出る合図と売りの合図が同じ足 → 7本目で売りに入れ替える
    sig[3][12] = True
    sig[1][12] = True                   # 売りを出る足に売りの合図 → 入り直さない
    wl, can, _ = I.flags(t)
    tr = I.simulate(t, B, sig, wl, can)
    assert [x["side"] for x in tr] == [1, -1]
    assert tr[0]["t_out"] == tr[1]["t_in"] == t[7]
    assert tr[1]["t_out"] == t[13]


def test_simulation_is_one_at_a_time_and_passes_audit():
    import result_audit as RA
    t, B = walk(weeks=3)
    trades, _ = I.count_all(t, B, log=lambda *_: None)
    tmp = tempfile.mkdtemp()
    try:
        for q in I.QS:
            assert len(trades[q]) > 10
            rows = I.audit_rows(q, trades[q])
            fs = RA.audit(rows, RA.Context(kind="trade", one_at_a_time=True, min_cost=I.FLOOR_PIPS - 0.001))
            assert not [f for f in fs if f.level == "error"], [(f.check, f.note) for f in fs]
            ends = [(x["t_in"], x["t_out"]) for x in trades[q]]
            assert all(b <= c for (_, b), (c, _) in zip(ends, ends[1:])), "重ならない"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_verdict_rules():
    h_pp = {"前半": {"mean": 0.1}, "後半": {"mean": 0.2}}
    h_pm = {"前半": {"mean": 0.1}, "後半": {"mean": -0.2}}
    assert I.verdict_of({"n": 299, "lo": 1, "hi": 2}, h_pp)[0] == "stop"
    assert I.verdict_of({"n": 500, "lo": 0.01, "hi": 2}, h_pp)[0] == "plus"
    assert I.verdict_of({"n": 500, "lo": 0.01, "hi": 2}, h_pm)[0] == "stop"
    assert "マイナス" in I.verdict_of({"n": 500, "lo": -2, "hi": -0.1}, h_pp)[1]
    assert "区別" in I.verdict_of({"n": 500, "lo": -0.1, "hi": 0.1}, h_pp)[1]
    assert abs(I.ALPHA - 0.05 / 3) < 1e-12 and I.N_BOOT == 10_000 and I.MIN_N == 300


def test_boot_is_deterministic():
    v = np.r_[np.ones(50), -np.ones(50)] + 0.1
    d = np.arange(100) // 2
    a, b = I.boot(v, d, n=2000), I.boot(v, d, n=2000)
    assert a == b and a[1] < a[0] < a[2]


def test_yen_month_caps_twenty_a_month():
    base = int(dt.datetime(2015, 3, 2, 1, tzinfo=UTC).timestamp())
    tr = [{"t_in": base + k * 600, "net": 10.0, "px_in": 100.0} for k in range(25)]
    y = I.yen_month(tr)
    assert y["used"] == 20 and y["total_yen"] == 20 * 10 * 0.01 * 10_000


def test_check_then_run_once():
    t, B = walk(weeks=3)
    tmp = tempfile.mkdtemp()
    old = (I.MIN_N, I.MISSING_MAX, I.FIRST, I.LAST)
    try:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## IC1 テスト\n指紋 `{I.code_sha()[:12]}`\n")
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        try:
            I.evaluate("run", t, B, root=tmp, out_json=oj, out_md=om, log=lambda *_: None)
            raise AssertionError("check の前に run できてはいけない")
        except SystemExit:
            pass
        d = I.evaluate("check", t, B, root=tmp, out_json=oj, out_md=om, log=lambda *_: None)
        assert d["stage"] == "check_stopped", "回数・データの抜けが足りない作り物では止まる"
        I.MIN_N, I.FIRST, I.LAST = 1, dt.date(2015, 3, 2), dt.date(2015, 3, 20)   # 作り物の3週間だけ
        d = I.evaluate("check", t, B, root=tmp, out_json=oj, out_md=om, log=lambda *_: None)
        assert d["stage"] == "checked" and d["coverage"]["missing_ratio"] == 0
        text = json.dumps(d, ensure_ascii=False)
        for k in ('"mean"', '"net"', '"win"', '"lo"', "per_month_yen"):
            assert k not in text, f"check に損益（{k}）が出ている"
        d = I.evaluate("run", t, B, root=tmp, out_json=oj, out_md=om, log=lambda *_: None)
        assert d["stage"] == "done" and set(d["verdicts"]) == {"IC1-Q1", "IC1-Q2", "IC1-Q3"}
        assert set(d["titles"]) == set(d["verdicts"])
        assert os.path.exists(os.path.join(tmp, "recheck", "audits.json"))
        try:
            I.evaluate("run", t, B, root=tmp, out_json=oj, out_md=om, log=lambda *_: None)
            raise AssertionError("2回目の run はできてはいけない")
        except SystemExit:
            pass
        md = open(om, encoding="utf-8").read()
        assert "IC1" in md and "投資助言ではありません" in md
    finally:
        I.MIN_N, I.MISSING_MAX, I.FIRST, I.LAST = old
        shutil.rmtree(tmp, ignore_errors=True)


def test_unregistered_tool_refuses():
    tmp = tempfile.mkdtemp()
    try:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write("## IC1 指紋なし\n")
        try:
            I.check_registered(os.path.join(tmp, "PILLAR_PREREG.md"))
            raise AssertionError("指紋が無ければ数えない")
        except SystemExit:
            pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## IC1 " in text
    sec = text.split("## IC1 ")[1].split("\n## ")[0]
    assert I.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert (I.TENKAN, I.KIJUN, I.SPAN_B, I.SHIFT, I.FLOOR_PIPS, I.HALF) == (9, 26, 52, 26, 1.1, dt.date(2018, 1, 1))
    assert (I.FIRST, I.LAST) == (dt.date(2010, 1, 1), dt.date(2026, 11, 27))


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_") and (len(sys.argv) < 2 or k != "test_prereg_matches_the_code" or sys.argv[1] != "--no-prereg"):
            f()
            print("ok", k)
