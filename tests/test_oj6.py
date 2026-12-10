# -*- coding: utf-8 -*-
"""oj6.py（決まりの紙 v6 の押し目・PILLAR_PREREG.md「OJ」追記⑰）のテスト。作り物の足だけ・ネットは使わない"""
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import oj6  # noqa: E402

DAY, PREV = "2026-12-01", "2026-11-30"          # 火曜・冬（ロンドンの始まり 17:00）
BASE = {"USDJPY": 150.0, "EURJPY": 170.0, "GBPJPY": 200.0}


def frame(p, moves=None, side=1, so=1.0, skip=()):
    """前の日から平ら（線から −6pips・幅なし）。その日の 09:00 の足だけ高値 +2（＝東京の線 +2）。moves＝{"時刻": (始, 高, 安, 終)}（pips）"""
    idx = pd.date_range(f"{PREV} 00:00", f"{DAY} 23:55", freq="5min", tz="Asia/Tokyo")
    mv = {"09:00": (-6, 2, -8, -6), **(moves or {})}
    px, out, keep = -6.0, [], []
    for ts in idx:
        hm = ts.strftime("%H:%M")
        o, h, l, c = mv.get(hm, (px, px, px, px)) if str(ts.date()) == DAY else (px, px, px, px)
        px = c
        if str(ts.date()) == DAY and hm in skip:
            continue
        v = [BASE[p] + side * x * 0.01 for x in (o, h, l, c)]
        out.append((v[0], max(v[1], v[2]), min(v[1], v[2]), v[3], so * 0.01))
        keep.append(ts)
    return pd.DataFrame(out, columns=["open", "high", "low", "close", "so"], index=pd.DatetimeIndex(keep).tz_convert("UTC"))


def mk(side=1, skip=(), **moves):
    D = oj6.build({p: frame(p, moves.get(p), side, skip=skip) for p in oj6.PAIRS}, DAY, DAY)
    return D, D["days"][DAY]


def at(D, rows, hm):
    return int(np.flatnonzero(D["minute"][rows] == int(hm[:2]) * 60 + int(hm[3:]))[0])


# EURJPY：15:10 に抜け（線 +2・終値 10）→ 15:20 に +40 → 15:30〜15:40 も上で終わる → 15:45〜15:50 で押す
UP = {"15:10": (-6, 12, -6, 10), "15:15": (10, 25, 9, 24), "15:20": (24, 40, 23, 38), "15:25": (38, 39, 30, 32),
      "15:30": (32, 36, 31, 35), "15:35": (35, 37, 33, 34), "15:40": (34, 38, 33, 36), "15:45": (36, 36, 20, 22), "15:50": (22, 23, 17, 18)}


def clean(side=1, **kw):
    mv = {"EURJPY": UP, "USDJPY": UP, "GBPJPY": UP}
    mv.update(kw)
    D, rows = mk(side, **mv)
    leg = {p: oj6.leg_path(D, p, rows, side) for p in oj6.PAIRS}
    return D, rows, leg


# ── 勢い（run3） ─────────────────────────────────

def test_run3_three_15m_bars_from_the_break_bar_all_close_in_the_break_direction():
    D, rows, leg = clean()
    k = at(D, rows, "15:50")
    assert oj6.break_bar(leg["EURJPY"], k) == at(D, rows, "15:10")
    assert oj6.run3(D, rows, leg["EURJPY"], "EURJPY", 1, k) is True


def test_run3_fails_when_one_15m_bar_closes_against():
    up = dict(UP, **{"15:40": (34, 34, 30, 31)})                      # 15:30 の15分足＝始値 32・終値 31
    D, rows, leg = clean(EURJPY=up)
    assert oj6.run3(D, rows, leg["EURJPY"], "EURJPY", 1, at(D, rows, "15:50")) is False


def test_run3_flat_15m_bar_is_not_in_the_break_direction():
    up = dict(UP, **{"15:40": (34, 34, 30, 32)})                      # 始値 32・終値 32
    D, rows, leg = clean(EURJPY=up)
    assert oj6.run3(D, rows, leg["EURJPY"], "EURJPY", 1, at(D, rows, "15:50")) is False


def test_run3_waits_for_the_third_15m_bar_to_close():
    D, rows, leg = clean()
    assert oj6.run3(D, rows, leg["EURJPY"], "EURJPY", 1, at(D, rows, "15:35")) is False      # 入る足 15:40＜15:45
    assert oj6.run3(D, rows, leg["EURJPY"], "EURJPY", 1, at(D, rows, "15:40")) is True       # 入る足 15:45


def test_run3_border_is_unknown_with_a_tolerance():
    up = dict(UP, **{"15:40": (34, 34, 30, 32.5)})                    # 15:30 の15分足が +0.5pips だけ上
    D, rows, leg = clean(EURJPY=up)
    k = at(D, rows, "15:50")
    assert oj6.run3(D, rows, leg["EURJPY"], "EURJPY", 1, k) is True
    assert oj6.run3(D, rows, leg["EURJPY"], "EURJPY", 1, k, tol=1.0) is None


def test_run3_for_sells():
    D, rows, leg = clean(side=-1)
    assert oj6.run3(D, rows, leg["EURJPY"], "EURJPY", -1, at(D, rows, "15:50")) is True


def test_run3_no_break_is_no():
    D, rows = mk()
    leg = oj6.leg_path(D, "EURJPY", rows, 1)
    assert oj6.run3(D, rows, leg, "EURJPY", 1, at(D, rows, "15:50")) is False


# ── 同時（sync10） ────────────────────────────────

def test_sync10_same_bar_and_ten_minutes_are_ok():
    D, rows, _ = clean()
    k = at(D, rows, "15:50")
    assert oj6.sync10(D, rows, 1, k) is True
    D, rows, _ = clean(GBPJPY=dict(UP, **{"15:10": (-6, -6, -6, -6), "15:15": (-6, -6, -6, -6), "15:20": (-6, 12, -6, 10)}))
    assert oj6.sync10(D, rows, 1, k) is True                            # 15:10 と 15:20＝10分


def test_sync10_fifteen_minutes_is_not_together():
    g = {"15:10": (-6, -6, -6, -6), "15:15": (-6, -6, -6, -6), "15:20": (-6, -6, -6, -6), "15:25": (-6, 12, -6, 10)}
    D, rows, _ = clean(GBPJPY=dict(UP, **g))
    assert oj6.sync10(D, rows, 1, at(D, rows, "15:50")) is False


def test_sync10_uses_the_first_close_outside_even_if_it_came_back():
    u = dict(UP, **{"15:05": (-6, 5, -6, 4), "15:10": (4, 4, -6, -5), "15:15": (-5, -5, -5, -5), "15:20": (-5, -5, -5, -5), "15:25": (-5, 12, -6, 10)})
    D, rows, _ = clean(USDJPY=u)
    assert oj6.first_out(D, rows, "USDJPY", 1, at(D, rows, "15:50")) == int(D["t"][rows[0] + at(D, rows, "15:05")])
    assert oj6.sync10(D, rows, 1, at(D, rows, "15:50")) is True        # 15:05 と 15:10


def test_sync10_starts_at_1505_and_needs_all_three_before_the_signal():
    u = dict(UP, **{"15:00": (-6, 5, -6, 4)})                          # 15:00 の足は線を作る足（数えない・線は +5 になる）
    D, rows, _ = clean(USDJPY=u)
    assert oj6.first_out(D, rows, "USDJPY", 1, at(D, rows, "15:50")) == int(D["t"][rows[0] + at(D, rows, "15:10")])
    D, rows, _ = clean(GBPJPY={})
    assert oj6.sync10(D, rows, 1, at(D, rows, "15:50")) is False        # ポンド円は抜けていない
    D, rows, _ = clean()
    assert oj6.sync10(D, rows, 1, at(D, rows, "15:05")) is False        # 合図の足までにまだ抜けていない


def test_sync10_shift_moves_the_line():
    g = {"15:10": (-6, 3, -6, 2.5), "15:15": (2.5, 3, 2, 2.5), "15:20": (2.5, 3, 2, 2.5), "15:25": (2.5, 12, 2, 10)}
    D, rows, _ = clean(GBPJPY=dict(UP, **g))
    k = at(D, rows, "15:50")
    assert oj6.sync10(D, rows, 1, k) is True                            # 線 +2 なら 15:10 に外（+0.5）
    assert oj6.sync10(D, rows, 1, k, shift=1.0) is False                # 線を1pip 外へ＝15:25 に外＝15分


def test_sync10_close_on_the_line_is_not_outside():
    g = {"15:10": (-6, 2, -6, 2), "15:15": (2, 2, 2, 2), "15:20": (2, 2, 2, 2), "15:25": (2, 12, 2, 10)}   # 15:10〜15:20 の終値は線（+2）ちょうど
    D, rows, _ = clean(GBPJPY=dict(UP, **g))
    k = at(D, rows, "15:50")
    assert oj6.first_out(D, rows, "GBPJPY", 1, k) == int(D["t"][rows[0] + at(D, rows, "15:25")])   # 線と同じ値は外ではない
    assert oj6.sync10(D, rows, 1, k) is False                            # 15:10 と 15:25＝15分


@pytest.mark.parametrize("lx", [0.3, 0.4, 0.9])
def test_first_out_close_on_the_shifted_line_is_not_outside(lx):
    """記録の道具は線を ±1pip ずらす。ずらした線ちょうどの終値も、小数の誤差で外にしない"""
    g = {"09:00": (-6, lx, -8, -6), "15:10": (-6, lx + 1, -6, lx + 1), "15:15": (lx + 1,) * 4, "15:20": (lx + 1,) * 4, "15:25": (lx + 1, 12, lx, 10)}
    D, rows, _ = clean(GBPJPY=g)
    k = at(D, rows, "15:50")
    assert oj6.first_out(D, rows, "GBPJPY", 1, k, shift=1.0) == int(D["t"][rows[0] + at(D, rows, "15:25")])


# ── 1回目の押し（first_pull） ──────────────────────────

def test_first_pull_ok_when_this_is_the_first_50pct_signal():
    D, rows, leg = clean()
    assert oj6.first_pull(D, rows, leg, "EURJPY", 1, at(D, rows, "15:50")) is True   # 15:50 の始値 22＝47%（まだ）


def test_first_pull_no_when_an_earlier_bar_already_pulled_50pct():
    up = dict(UP, **{"15:45": (36, 36, 18, 19), "15:50": (19, 30, 18, 28), "15:55": (28, 29, 17, 18)})
    D, rows, leg = clean(EURJPY=up)
    assert oj6.first_pull(D, rows, leg, "EURJPY", 1, at(D, rows, "15:55")) is False  # 15:50 の始値 19＝55%


def test_first_pull_counts_the_other_cross_pair():
    g = dict(UP, **{"15:40": (34, 38, 18, 19), "15:45": (19, 25, 18, 22)})   # ポンド円が先に 50% 押した（15:45 の始値 19）
    D, rows, leg = clean(GBPJPY=g)
    assert oj6.first_pull(D, rows, leg, "EURJPY", 1, at(D, rows, "15:50")) is False


def test_first_pull_ignores_pairs_that_went_less_than_20_pips():
    g = {"15:10": (-6, 12, -6, 10), "15:15": (10, 12, 5, 6), "15:20": (6, 7, 5, 6)}       # ポンド円は 10pips だけ・6＝60% 押し
    D, rows, leg = clean(GBPJPY=g)
    assert oj6.first_pull(D, rows, leg, "EURJPY", 1, at(D, rows, "15:50")) is True


def test_first_pull_counts_the_break_bar_itself():
    up = dict(UP, **{"15:10": (-6, 30, -6, 10)})                       # 抜けた足で +28 → 次の足の始値 10＝71% 押し
    D, rows, leg = clean(EURJPY=up)
    assert oj6.first_pull(D, rows, leg, "EURJPY", 1, at(D, rows, "15:50")) is False


def test_first_pull_does_not_count_the_signal_bar_itself():
    up = dict(UP, **{"15:45": (36, 36, 18, 19)})                       # 合図の足 15:45 → 入る足の始値 19＝55%
    D, rows, leg = clean(EURJPY=up)
    assert oj6.first_pull(D, rows, leg, "EURJPY", 1, at(D, rows, "15:45")) is True


# ── 時間の上限（age90） ───────────────────────────────

def test_age90_counts_from_the_break_bar_to_the_entry_bar():
    D, rows, leg = clean()
    b = at(D, rows, "15:10")
    assert oj6.age90(D, rows, leg["EURJPY"], b + 17) is True            # 入る足 16:40＝90分
    assert oj6.age90(D, rows, leg["EURJPY"], b + 18) is False           # 入る足 16:45＝95分


# ── 直近の安値・高値（hl_ok）：作り物の足で直接 ───────────────────

def fake(h, l, e, age_at_k=None, k=None, o=None, c=None):
    n = len(h)
    k = n - 1 if k is None else k
    P = {"h": np.array(h, float), "l": np.array(l, float), "o": np.array(o if o else h, float), "c": np.array(c if c else l, float)}
    age = np.full(n, np.nan)
    age[k] = k if age_at_k is None else age_at_k
    return {"P": {"EURJPY": P}, "E": {"EURJPY": np.array(e, float)}}, np.arange(n), {"age": age}, k


def hl(h, l, e, **kw):
    D, rows, leg, k = fake(h, l, e)
    return oj6.hl_ok(D, rows, leg, "EURJPY", 1, k, **kw)


# 買いの形（値は pips を 0.01 にしたもの）。0＝抜けた足
H1 = [1.10, 1.20, 1.30, 1.25, 1.18, 1.22, 1.30, 1.35, 1.40, 1.38, 1.32]
L1 = [1.00, 1.10, 1.20, 1.15, 1.10, 1.15, 1.22, 1.30, 1.35, 1.33, 1.28]
E1 = [1.00, 1.05, 1.08, 1.12, 1.14, 1.15, 1.17, 1.20, 1.23, 1.26, 1.28]
# 3〜4 番で EMA に届かない・4 番の安値 1.10＜EMA 1.14 で押し（4〜5）→ 6〜8 で高値更新 1.40＞1.30 → 10 番で再び押し（今の押し）


def test_pushes_are_bars_whose_low_reached_the_ma_with_gaps_of_two_bridged():
    assert oj6.pushes(np.array(L1), np.array(E1), 0, 10) == [(4, 5), (10, 10)]
    lo = np.array([1.0, 0.9, 1.5, 1.5, 0.9, 1.5, 1.5, 1.5, 0.9])
    e = np.ones(9)
    assert oj6.pushes(lo, e, 0, 8) == [(1, 4), (8, 8)]                  # 2本のすき間は同じ押し・3本で別の押し


def test_hl_ok_new_high_after_the_previous_push_and_not_below_its_low():
    assert hl(H1, L1, E1) is True


def test_hl_ok_no_new_high_after_the_previous_push():
    h = H1[:6] + [1.24, 1.26, 1.28, 1.27, 1.26]                         # 押しのあと 1.30 を越えない
    assert hl(h, L1, E1) is False


def test_hl_ok_current_pull_went_below_the_previous_push_low():
    l = L1[:10] + [1.05]                                                # 今の押しが前の押しの安値 1.10 を割った
    assert hl(H1, l, E1) is False


def test_hl_ok_without_a_finished_push_is_ok():
    e = [0.5] * 11                                                     # EMA に一度も届かない
    assert hl(H1, L1, e) is True
    e = [0.5] * 8 + [2, 2, 2]                                          # 押しは 8 番から（合図の足までに終わっていない）
    assert hl(H1, L1, e) is True


def test_hl_ok_push_that_ended_two_bars_ago_is_still_the_current_push():
    h = H1[:9] + [1.38, 1.33, 1.32]
    l = L1[:9] + [1.36, 1.30, 1.30]
    e = E1[:9] + [1.37, 1.0, 1.0]                                      # 9 番で届いて 10・11 は離れた＝まだ今の押し（前の押しは 4〜5）
    D, rows, leg, k = fake(h, l, e)
    assert oj6.pushes(np.array(l), np.array(e), 0, 11) == [(4, 5), (9, 9)]
    assert oj6.hl_ok(D, rows, leg, "EURJPY", 1, k) is True             # 9 番を「前の押し」と読むと、そのあとの高値 1.33＜1.40 で × になる


def test_hl_ok_push_that_ended_three_bars_ago_is_a_finished_push():
    h = H1[:9] + [1.38, 1.33, 1.32, 1.31]
    l = L1[:9] + [1.36, 1.30, 1.30, 1.29]
    e = E1[:9] + [1.37, 1.0, 1.0, 1.0]                                 # 9 番で届いて 10・11・12 は離れた＝3本で終わった押し
    D, rows, leg, k = fake(h, l, e)
    assert oj6.hl_ok(D, rows, leg, "EURJPY", 1, k) is False            # 前の押し＝9 番・そのあとの高値 1.33＜押しの前の 1.40


def test_hl_ok_low_before_the_push_includes_the_break_bar():
    h = [1.33] + H1[1:6] + [1.24, 1.26, 1.32, 1.27, 1.26]               # 抜けた足の高値 1.33 がいちばん高い・押しのあとは 1.32 まで
    assert hl(h, L1, E1) is False


def test_hl_ok_needs_a_strictly_new_high():
    h = H1[:6] + [1.24, 1.26, 1.30, 1.27, 1.26]                         # 押しの前の高値 1.30 と同じ＝更新していない
    assert hl(h, L1, E1) is False


def test_hl_ok_push_low_is_the_lowest_of_the_whole_push():
    l = L1[:10] + [1.12]                                               # 前の押し（4〜5）の安値は 1.10（4 番）＝1.12 は割っていない
    assert hl(H1, l, E1) is True


def test_hl_ok_border_is_unknown_with_a_tolerance():
    h = H1[:6] + [1.24, 1.26, 1.3005, 1.27, 1.26]                       # 高値の更新が 0.05pips だけ
    assert hl(h, L1, E1) is True
    assert hl(h, L1, E1, tol=1.0) is None


def test_hl_ok_ema_shift_changes_what_reaches():
    h = H1[:6] + [1.24, 1.26, 1.28, 1.27, 1.26]                         # 押しのあと 1.30 を越えない
    e = [x - 0.0005 for x in E1]                                       # 4 番の安値 1.10 と EMA 1.1395：届く＝前の押しあり
    assert hl(h, L1, e) is False
    assert hl(h, L1, e, ema_shift=-5.0) is True                        # EMA を 5pips 内へずらすと届かない＝前の押しなし


def test_hl_ok_for_sells_is_the_mirror():
    D, rows, leg, k = fake([-x for x in L1], [-x for x in H1], [-x for x in E1])
    assert oj6.hl_ok(D, rows, leg, "EURJPY", -1, k) is True
    D, rows, leg, k = fake([-x for x in L1], [-x for x in (H1[:6] + [1.24, 1.26, 1.28, 1.27, 1.26])], [-x for x in E1])
    assert oj6.hl_ok(D, rows, leg, "EURJPY", -1, k) is False


# ── ヒゲ（wick_ok） ─────────────────────────────────

def wick(o, h, l, c, tol=0.0):
    D, rows, leg, k = fake([h, h], [l, l], [0, 0], age_at_k=1, k=1, o=[o, o], c=[c, c])
    return oj6.wick_ok(D, rows, leg, "EURJPY", k, tol)


def test_wick_longer_than_the_body_is_no():
    assert wick(1.00, 1.15, 0.99, 1.10) is True                         # 上ヒゲ 5pips・実体 10
    assert wick(1.00, 1.20, 0.99, 1.05) is False                        # 上ヒゲ 15pips＞実体 5
    assert wick(1.05, 1.06, 0.80, 1.00) is False                        # 下ヒゲ 20pips＞実体 5（向きは問わない）


def test_wick_equal_to_the_body_is_ok_and_doji():
    assert wick(1.00, 1.10, 0.95, 1.05) is True                         # 上ヒゲ 5＝実体 5
    assert wick(1.00, 1.01, 1.00, 1.00) is False                        # 実体 0・ヒゲあり
    assert wick(1.00, 1.00, 1.00, 1.00) is True                         # 実体 0・ヒゲなし


@pytest.mark.parametrize("o,h,l,c", [(170.1, 170.11, 170.1, 170.105), (170.101, 170.121, 170.101, 170.111), (170.102, 170.122, 170.102, 170.112),
                                     (170.1, 170.1, 170.046, 170.073), (170.101, 170.101, 170.081, 170.091)])
def test_wick_equal_to_the_body_with_real_price_steps_is_ok(o, h, l, c):
    """値段は 0.001円きざみ。ヒゲと実体がぴったり同じ長さなら、小数の誤差があっても ○（登録の文「同じ長さは ○」）"""
    assert wick(o, h, l, c) is True
    assert wick(o, h + (0.001 if h > max(o, c) else 0), l - (0.001 if l < min(o, c) else 0), c) is False   # 0.1pips 長ければ ×


def test_wick_border_is_unknown_with_a_tolerance():
    assert wick(1.00, 1.1050, 0.99, 1.10) is True
    assert wick(1.00, 1.1950, 0.99, 1.10) is True                       # 上ヒゲ 9.5＜実体 10
    assert wick(1.00, 1.1950, 0.99, 1.10, tol=1.0) is None



# ── 入口のつなぎ（scan_day：v5 の入口を通った足に v6 の6つを当てる） ──────────────

def scene():
    """15:40 に3ペアとも抜け、ユーロ円が 15:50 に +40 → 16:05 に 58% 押す（ドル円は線の 2pips 上まで戻る＝当たり）→ 16:10 に入る（v5）"""
    eur = {"15:40": (-6, 12, -6, 10), "15:45": (10, 25, 9, 24), "15:50": (24, 40, 23, 38), "15:55": (38, 39, 30, 32), "16:00": (32, 33, 20, 22), "16:05": (22, 23, 16, 18)}
    usd = {"15:40": (-6, 12, -6, 10), "15:45": (10, 25, 9, 24), "15:50": (24, 40, 23, 38), "15:55": (38, 39, 30, 32), "16:00": (32, 33, 10, 10), "16:05": (10, 11, 4, 6)}
    gbp = {"15:40": (-6, 12, -6, 10), "15:45": (10, 12, 9, 11), "15:50": (11, 12, 10, 11)}
    return mk(EURJPY=eur, USDJPY=usd, GBPJPY=gbp)


def test_scan_without_v6_is_the_v5_entry():
    D, rows = scene()
    r = oj6.scan_day(D, DAY, oj6.prep_events(D, oj6.NO_EVENTS), v6=False)
    assert [(x["jst"], x["pair"], x["s"], x["win"]) for x in r["trades"]] == [("2026-12-01 16:10", "EURJPY", 1, "before")]
    x = r["trades"][0]
    assert x["entry"] == pytest.approx(170.19) and x["stop"] == pytest.approx(169.98) and x["own_ext"] == pytest.approx(170.40)
    assert "run3" not in r["stage"] and r["stage"]["touch"] == 1 and r["stage"]["in"] == 1


def test_scan_with_v6_needs_all_six(monkeypatch):
    D, rows = scene()
    E_ = oj6.prep_events(D, oj6.NO_EVENTS)
    r = oj6.scan_day(D, DAY, E_)
    assert r["trades"] == [] and r["stage"]["touch"] == 1 and "run3" not in r["stage"]      # 16:10 は3本目の15分足（16:00〜）がまだ確定していない
    ok = {k: True for k in oj6.V6_FLAGS}
    monkeypatch.setattr(oj6, "flags6", lambda *a, **k: dict(ok))
    r = oj6.scan_day(D, DAY, E_)
    assert [x["jst"] for x in r["trades"]] == ["2026-12-01 16:10"] and all(r["stage"][k] == 1 for k in oj6.V6_FLAGS)
    for bad in oj6.V6_FLAGS:
        monkeypatch.setattr(oj6, "flags6", lambda *a, _b=bad, **k: dict(ok, **{_b: False}))
        r = oj6.scan_day(D, DAY, E_)
        assert r["trades"] == [] and bad not in r["stage"] and "in" not in r["stage"]
        assert all(r["stage"].get(k) == 1 for k in oj6.V6_FLAGS[:oj6.V6_FLAGS.index(bad)])


# ── 手じまい（exit6） ─────────────────────────────────

def ex_world(eur=None, gbp=None):
    """17:40 に入る買い（ユーロ円・見るペアはポンド円）。ユーロ円とポンド円は 17:00 から +20 で平ら"""
    flat = {"17:00": (20, 20, 20, 20)}
    D, rows = mk(EURJPY=dict(flat, **(eur or {})), GBPJPY=dict(flat, **(gbp or {})))
    j = int(rows[0]) + at(D, rows, "17:40")
    px = lambda p, x: BASE[p] + x * 0.01
    tr = {"pair": "EURJPY", "watch": "GBPJPY", "s": 1, "j": j, "win": "after", "entry": px("EURJPY", 21), "stop": px("EURJPY", 6), "w": 0.15,
          "q_stop": px("GBPJPY", 6), "q_ext": px("GBPJPY", 40), "own_ext": px("EURJPY", 40), "cost": 0.01}
    return D, rows, tr, oj6.prep_events(D, oj6.NO_EVENTS)


def setE(D, rows, p, hm, x):
    D["E"][p][int(rows[0]) + at(D, rows, hm)] = BASE[p] + x * 0.01


def test_exit_v5_lifeline_on_the_wick():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 20, 5, 8)})
    for v6 in (False, True):
        setE(D, rows, "EURJPY", "17:45", 12)                              # EMA は安値 5 から 7pips＝v5 のまま
        x = oj6.exit6(D, tr, E_, v6=v6)
        assert (x["exit"], x["at"], x["jst_out"]) == ("own", "bar", "2026-12-01 17:45") and x["px"] == pytest.approx(tr["stop"])


def test_exit_ma_hold_waits_until_a_close_beyond_the_line_and_the_ma():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 20, 5, 8), "17:50": (8, 9, 5, 7), "17:55": (7, 8, 3, 4), "18:00": (4, 5, 3, 4)})
    for hm in ("17:45", "17:50", "17:55"):
        setE(D, rows, "EURJPY", hm, 7)                                    # 当たった足の安値 5 から 2pips
    x = oj6.exit6(D, tr, E_)
    assert (x["exit"], x["jst_out"]) == ("own_hold", "2026-12-01 18:00") and x["px"] == pytest.approx(BASE["EURJPY"] + 0.04)
    assert oj6.exit6(D, tr, E_, v6=False)["exit"] == "own"                # v5 はヒゲで損切り


def test_exit_ma_hold_needs_both_the_line_and_the_ma():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 20, 5, 8), "17:50": (8, 9, 5, 5.5), "17:55": (5.5, 9, 5, 8)})
    for hm in ("17:45", "17:50", "17:55"):
        setE(D, rows, "EURJPY", hm, 5)                                    # 終値 5.5 は線（6）の外・MA（5）の内
    x = oj6.exit6(D, tr, E_)
    assert x["exit"] not in ("own", "own_hold")


def test_exit_ma_hold_exactly_three_pips_is_near():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 20, 5, 8)})
    setE(D, rows, "EURJPY", "17:45", 8)                                   # 安値 5 から ちょうど 3pips＝以内（待つ）
    assert oj6.exit6(D, tr, E_)["exit"] != "own"
    setE(D, rows, "EURJPY", "17:45", 8.1)                                 # 3.1pips＝v5 のまま
    assert oj6.exit6(D, tr, E_)["exit"] == "own"


def test_exit_ma_hold_checks_the_close_of_the_bar_that_hit():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 20, 3, 4)})
    setE(D, rows, "EURJPY", "17:45", 5)                                   # 安値 3 から 2pips で待つ・終値 4 は線（6）と MA（5）の外
    x = oj6.exit6(D, tr, E_)
    assert (x["exit"], x["jst_out"]) == ("own_hold", "2026-12-01 17:50")


def test_exit_ma_hold_close_equal_to_the_line_and_the_ma_is_not_beyond():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 20, 5, 8), "17:50": (8, 9, 5, 6), "17:55": (6, 9, 6, 8)})
    setE(D, rows, "EURJPY", "17:45", 7)
    setE(D, rows, "EURJPY", "17:50", 6)                                   # 17:50 の終値 6＝線（6）とも MA（6）とも同じ値＝外ではない
    setE(D, rows, "EURJPY", "17:55", 6)
    assert oj6.exit6(D, tr, E_)["exit"] not in ("own", "own_hold")


@pytest.mark.parametrize("s,line,c", [(1, 170.103, 170.063), (1, 170.109, 170.069), (-1, 170.105, 170.145)])
def test_close_exactly_on_the_stop_line_is_not_beyond(s, line, c):
    """損切りの線＝線∓4pips（計算した値）。終値がぴったりその値なら、小数の誤差があっても外ではない（登録の文「同じ値は外ではない」）"""
    stop = line - s * oj6.OUT_PIPS * 0.01
    assert not oj6._beyond(c, stop, float("nan"), s)
    assert oj6._beyond(round(c - s * 0.001, 3), stop, float("nan"), s)    # 0.1pips 外なら外


def test_exit_ma_hold_for_the_watch_pair():
    D, rows, tr, E_ = ex_world(gbp={"17:45": (20, 20, 5, 8), "17:50": (8, 10, 6, 9), "17:55": (9, 9, 3, 4)})
    for hm in ("17:45", "17:50", "17:55"):
        setE(D, rows, "GBPJPY", hm, 7)
    x = oj6.exit6(D, tr, E_)
    assert (x["exit"], x["jst_out"]) == ("sl_hold", "2026-12-01 18:00")
    y = oj6.exit6(D, tr, E_, v6=False)
    assert (y["exit"], y["jst_out"]) == ("sl", "2026-12-01 17:50")


def test_exit_tp_either_pair():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 41, 19, 30)})
    x = oj6.exit6(D, tr, E_)
    assert (x["exit"], x["jst_out"]) == ("tp2", "2026-12-01 17:50")
    assert oj6.exit6(D, tr, E_, v6=False)["exit"] != "tp2"
    D, rows, tr, E_ = ex_world(gbp={"17:45": (20, 41, 19, 30)})
    assert oj6.exit6(D, tr, E_)["exit"] == "tp"


def test_exit_watch_stop_comes_before_take_profit_in_the_same_bar():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 41, 19, 30)}, gbp={"17:45": (20, 20, 5, 8)})
    setE(D, rows, "GBPJPY", "17:45", 20)
    assert oj6.exit6(D, tr, E_)["exit"] == "sl"


def test_exit_time_after_60_minutes_is_unchanged():
    D, rows, tr, E_ = ex_world()
    x = oj6.exit6(D, tr, E_)
    assert (x["exit"], x["jst_out"]) == ("time", "2026-12-01 18:40")


def test_exit_until_stops_at_the_owners_close():
    D, rows, tr, E_ = ex_world(eur={"18:00": (20, 41, 19, 30)})
    until = int(D["t"][int(rows[0]) + at(D, rows, "17:55")]) + oj6.BAR
    x = oj6.exit6(D, tr, E_, start=tr["j"] + 1, until=until)
    assert x["exit"] == "none"
    x = oj6.exit6(D, tr, E_, start=tr["j"] + 1, until=until + 2 * oj6.BAR)
    assert x["exit"] == "tp2"


# ── 買い増し（add1）と1日1回 ─────────────────────────────

def test_add_at_ma_plus_3_pips_with_the_spread():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 21, 18, 19), "17:50": (19, 20, 12, 15)})
    for hm in ("17:40", "17:45", "17:50"):
        setE(D, rows, "EURJPY", hm, 10)
    out = oj6.exit6(D, tr, E_)
    a = oj6.add_of(D, tr, out)
    assert a["m"] == int(rows[0]) + at(D, rows, "17:50") and a["px"] == pytest.approx(BASE["EURJPY"] + 0.13 + 0.01)


def test_add_at_the_open_when_the_bar_opens_beyond():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 21, 18, 19), "17:50": (12, 14, 11, 13)})
    for hm in ("17:40", "17:45", "17:50"):
        setE(D, rows, "EURJPY", hm, 10)
    a = oj6.add_of(D, tr, oj6.exit6(D, tr, E_))
    assert a["px"] == pytest.approx(BASE["EURJPY"] + 0.12 + 0.01)


def test_no_add_when_already_within_3_pips_at_entry_or_in_the_entry_bar():
    D, rows, tr, E_ = ex_world(eur={"17:40": (20, 21, 12, 20)})
    for hm in ("17:40", "17:45"):
        setE(D, rows, "EURJPY", hm, 18)
    assert oj6.add_of(D, tr, oj6.exit6(D, tr, E_)) is None             # 入った時点で 20−18＝2pips（17:45 に 3pips 内でも足さない）
    D, rows, tr, E_ = ex_world(eur={"17:40": (20, 21, 12, 20)})
    for hm in ("17:40", "17:45"):
        setE(D, rows, "EURJPY", hm, 10)
    assert oj6.add_of(D, tr, oj6.exit6(D, tr, E_)) is None             # 入った足の中で 12＜13 でも足さない（次の足から）


def test_add_in_the_stop_bar_only_when_its_level_comes_first():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 21, 2, 3)})
    setE(D, rows, "EURJPY", "17:40", 4)
    setE(D, rows, "EURJPY", "17:45", 4)                                   # 足す値 7＞命綱 6＝先に足して、命綱で一緒に出る
    out = oj6.exit6(D, tr, E_, v6=False)
    assert out["exit"] == "own" and oj6.add_of(D, tr, out)["px"] == pytest.approx(BASE["EURJPY"] + 0.07 + 0.01)
    setE(D, rows, "EURJPY", "17:45", 1)                                   # 足す値 4＜命綱 6＝命綱が先
    out = oj6.exit6(D, tr, E_, v6=False)
    assert oj6.add_of(D, tr, out) is None


def test_no_add_in_the_bar_that_exits_at_its_open():
    D, rows, tr, E_ = ex_world(eur={"17:45": (20, 41, 19, 30), "17:50": (30, 30, 10, 12)})
    for hm in ("17:40", "17:45", "17:50"):
        setE(D, rows, "EURJPY", hm, 10)
    out = oj6.exit6(D, tr, E_)
    assert out["exit"] == "tp2" and oj6.add_of(D, tr, out) is None


def test_settle_one_add_per_day_and_totals():
    tr = {"pair": "EURJPY", "s": 1, "px": 170.30, "pips": 9.0, "w": 0.15}
    trs = [dict(tr), dict(tr, s=-1, px=170.10, pips=-2.0)]
    adds = [{"t": 200, "px": 170.14}, {"t": 100, "px": 170.20}]
    a, b = oj6.settle(trs, adds)
    assert a["add"] is False and a["pips"] == pytest.approx(9.0) and a["r"] == pytest.approx(9.0 * 0.01 / 0.15)
    assert b["add"] is True and b["pips_add"] == pytest.approx(10.0) and b["pips"] == pytest.approx(8.0) and b["pips_first"] == pytest.approx(-2.0)
    a, b = oj6.settle(trs, [None, None])
    assert not a["add"] and not b["add"] and b["pips"] == pytest.approx(-2.0)


def test_registered_numbers():
    assert (oj6.RUN_BARS, oj6.SYNC_MIN, oj6.AGE_MIN, oj6.NEAR_MA, oj6.HL_GAP) == (3, 10, 90, 3.0, 2)
    assert (oj6.FAR30, oj6.FAR_BARS, oj6.BEFORE, oj6.AFTER, oj6.FLAT_AT, oj6.OUT_PIPS, oj6.SPREAD_MAX, oj6.WIDTH_MULT) == (30.0, 6, (-60, -10), (30, 115), -5, 4.0, 2.5, 7.0)
    assert oj6.FLOOR_PIPS == {"USDJPY": 1.1, "EURJPY": 1.4, "GBPJPY": 1.6}


# ── 発表（サイトの指標カレンダー） ──────────────────────────

def test_events_of_the_site_calendar():
    cal = {"events": [
        {"datetime": "2026-12-04T22:30+09:00", "affected_assets": ["all"], "category": "economic_indicator"},
        {"datetime": "2026-12-16T16:00+09:00", "affected_assets": ["GBPUSD=X", "GBPJPY=X"], "category": "economic_indicator"},
        {"datetime": "2026-12-01T19:00:00+09:00", "affected_assets": ["EURUSD=X", "EURJPY=X"], "category": None},
        {"datetime": "2026-12-25T09:00:00+09:00", "affected_assets": ["all"], "category": "market_holiday"},
        {"datetime": "2026-12-09T10:30+09:00", "affected_assets": ["AUDJPY=X"], "category": "economic_indicator"}]}
    ev = oj6.events_of(cal)
    ts = lambda x: int(pd.Timestamp(x).tz_convert("UTC").value)
    assert list(ev["USDJPY"][0]) == [ts("2026-12-04T22:30+09:00")]
    assert list(ev["EURJPY"][0]) == [ts("2026-12-01T19:00+09:00"), ts("2026-12-04T22:30+09:00")]
    assert list(ev["GBPJPY"][0]) == [ts("2026-12-04T22:30+09:00"), ts("2026-12-16T16:00+09:00")]
    assert list(ev["GBPJPY"][1]) == list(ev["GBPJPY"][0])
    assert all(len(oj6.events_of({})[p][0]) == 0 for p in oj6.PAIRS)


def test_event_blocks_entries_from_60_minutes_before_to_30_after():
    D, rows = mk()
    t = lambda hm: int(D["t"][int(rows[0]) + at(D, rows, hm)])
    E_ = oj6.prep_events(D, {p: (np.array([t("19:00")]), np.array([t("19:00")])) for p in oj6.PAIRS})
    blk = lambda hm: bool(E_["block"]["EURJPY"][int(rows[0]) + at(D, rows, hm)])
    assert (blk("17:55"), blk("18:00"), blk("19:30"), blk("19:35")) == (False, True, True, False)
    assert oj6.close_row(D["t"], int(rows[0]) + at(D, rows, "18:20"), E_["from"]["EURJPY"]) == int(rows[0]) + at(D, rows, "18:55")


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
