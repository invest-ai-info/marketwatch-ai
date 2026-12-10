# -*- coding: utf-8 -*-
"""取引の記録（trade_journal.py）の、決まりの紙 v6 の項目（PILLAR_PREREG.md「OJ」追記⑰）のテスト。作り物の足だけ・ネットは使わない"""
import datetime as dt
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import oj6  # noqa: E402
import trade_fill as F  # noqa: E402
import trade_journal as T  # noqa: E402
import trade_twin as TW  # noqa: E402
import trade_v4 as V  # noqa: E402
import trade_v6 as V6  # noqa: E402
from test_oj6 import UP, frame  # noqa: E402
from test_trade_v4 import ALL, THREE, trade, v4  # noqa: E402

AT = dict(t_open=dt.datetime(2026, 12, 1, 17, 31, 8), t_close=dt.datetime(2026, 12, 1, 18, 0))
SIX = {k: True for k in oj6.V6_FLAGS}


def v5(**kw):
    x = v4(usd_ldn=11.0, eg_ldn=12.3, strong_ldn="EURJPY", kata5="push", flags5={"usd_dir5": True, "pick_eg5": True})
    x.update(kw)
    return x


def t6(flags6=None, after6=None, kata5="push", **kw):
    base = dict(kata="push", far_min=10, flags=THREE, **AT)
    base.update(kw)
    return trade(v5(kata5=kata5), v6={"flags6": dict(SIX if flags6 is None else flags6)}, after6=after6, **base)


# ── 記録（trade_journal）：入口 ─────────────────────────────

def test_both_tools_have_the_same_words():
    assert T.V6_FLAGS == oj6.V6_FLAGS == V6.FLAGS
    assert T.V6_ENTRY == T.V5_ENTRY + T.V6_FLAGS and "v6" in T.PAPERS


def test_fits_v6_is_the_v5_entry_and_all_six():
    t = t6()
    assert t["fits_v5_entry"] is True and t["fits_v6_entry"] is True
    assert all(t["flags"][k] is True for k in oj6.V6_FLAGS)


@pytest.mark.parametrize("k", oj6.V6_FLAGS)
def test_fits_v6_needs_every_new_mark(k):
    assert t6(dict(SIX, **{k: False}))["fits_v6_entry"] is False
    assert t6(dict(SIX, **{k: None}))["fits_v6_entry"] is None
    assert t6(dict(SIX, **{k: False}))["fits_v5_entry"] is True               # v5 は変わらない


def test_fits_v6_needs_the_v5_entry():
    assert t6(t_open=dt.datetime(2026, 12, 1, 17, 2), t_close=dt.datetime(2026, 12, 1, 17, 20))["fits_v6_entry"] is False   # 入らない時間
    assert t6(far_min=35)["fits_v6_entry"] is False                           # 30分で30pips でない
    assert t6(flags=T.parse_flags("event_clear=1,strongest=1,tokyo_break=0"))["fits_v6_entry"] is False
    assert t6(kata5="fade")["fits_v6_entry"] is None                          # ①押し目だけ（②④は紙に入口が無い）・型は v5 の型
    assert t6(kata5="other")["fits_v6_entry"] is False


def test_v1_to_v5_are_unchanged_by_v6():
    a = trade(v5(), kata="push", far_min=10, flags=THREE, **AT)
    b = t6(dict(SIX, run3=False))
    for k in ("fits_v1_entry", "fits_v2_entry", "fits_v3_entry", "fits_v4_entry", "fits_v5_entry", "r_net", "pnl_pips", "v4_exit"):
        assert a[k] == b[k]


def test_record_without_v6_is_unknown():
    t = trade(v5(), kata="push", far_min=10, flags=THREE, **AT)
    assert t["fits_v6_entry"] is None and all(t["flags"][k] is None for k in oj6.V6_FLAGS)
    assert all(t[k] is None for k in T.AFTER6_KEYS)


def test_record_keeps_v6_after_items():
    a = {"v6_exit": "tp2", "v6_exit_min": 12, "v6_exit_pips": 18.5, "v6_add": True, "v6_add_min": 6}
    t = t6(after6=a)
    assert all(t[k] == a[k] for k in T.AFTER6_KEYS)


def test_reading_table_has_v6_rows():
    ts_ = [t6(after6={"v6_exit": "tp2"}), t6(dict(SIX, hl_ok=False), {"v6_exit": "own_hold"}, exit_=170.0), t6(dict(SIX, hl_ok=None))]
    r = T.reading_table(ts_)
    assert r["hl_ok=o"]["n"] == 1 and r["hl_ok=x"]["n"] == 1 and r["run3=o"]["n"] == 3
    assert r["fits_v6_entry=o"]["n"] == 1 and r["fits_v6_entry=x"]["n"] == 1
    assert r["v6_exit=tp2"]["n"] == 1 and r["v6_exit=own_hold"]["n"] == 1 and r["v6_exit=none"] == {"n": 0, "mean": None}


def test_status_counts_v6_without_average():
    st = T.empty_state()
    t = t6()
    t["r_net"] = 2.345
    T.add(st, t)
    s = T.status_text(st)
    assert "決まりの紙 v6 の入口に全部当てはまった取引 1件" in s and "2.345" not in s


def test_old_records_still_work():
    st = T.empty_state()
    t = trade()
    for k in ("fits_v6_entry",) + T.AFTER6_KEYS:
        t.pop(k)
    for k in oj6.V6_FLAGS:
        t["flags"].pop(k)
    T.add(st, t)
    assert "決まりの紙 v6 の入口に全部当てはまった取引 0件" in T.status_text(st)
    assert T.reading_table([t])["run3=o"]["n"] == 0


# ── Yahoo の足から v6 の6つ（trade_v6.analyze） ──────────────────────

def tuples(moves, side=1, skip=()):
    out = {}
    for p in oj6.PAIRS:
        f = frame(p, moves.get(p), side, skip=skip)
        out[p] = [(int(ts.timestamp()), o, h, l, c) for ts, (o, h, l, c) in zip(f.index, f[["open", "high", "low", "close"]].to_numpy())]
    return out


def world(side=1, **kw):
    mv = {"EURJPY": UP, "USDJPY": UP, "GBPJPY": UP}
    mv.update(kw)
    return tuples(mv, side)


def ana(b5=None, pair="EURJPY", side="buy", hm=(15, 55, 8)):
    b5 = world() if b5 is None else b5
    return V6.analyze(b5, pair, side, dt.datetime(2026, 12, 1, *hm))


def test_analyze_clean_push_has_all_six():
    r = ana()
    assert r["flags6"] == SIX
    assert r["own_line"] == pytest.approx(170.02) and r["own_ext"] == pytest.approx(170.40) and r["watch"] == "GBPJPY"
    assert r["watch_line"] == pytest.approx(200.02) and r["watch_ext"] == pytest.approx(200.40)


def test_analyze_uses_only_bars_before_the_entry_bar():
    later = world(EURJPY=dict(UP, **{"15:55": (18, 18, -20, -19)}))          # 入った足のあとで線の内へ戻っても
    assert ana(later)["flags6"] == SIX


def test_analyze_border_is_unknown():
    r = ana(world(EURJPY=dict(UP, **{"15:10": (-6, 25.5, -6, 10)})))        # ヒゲ 15.5＞実体 16 ではないが 0.5pips 差
    assert r["flags6"]["wick_ok"] is None and r["flags6"]["run3"] is True
    r = ana(world(EURJPY=dict(UP, **{"15:10": (-6, 30, -6, 10)})))          # ヒゲ 20＞実体 16＝はっきり ×
    assert r["flags6"]["wick_ok"] is False


def test_analyze_line_shift_border_is_unknown():
    g = {"15:10": (-6, 3, -6, 2.5), "15:15": (2.5, 3, 2, 2.5), "15:20": (2.5, 3, 2, 2.5), "15:25": (2.5, 40, 2, 38)}
    r = ana(world(GBPJPY=dict(UP, **g)))
    assert r["flags6"]["sync10"] is None                                    # 線が1pip 違うと 15:10 か 15:25 か


def test_analyze_only_for_the_cross_pairs_and_full_days():
    assert all(v is None for v in ana(pair="USDJPY")["flags6"].values())
    b5 = tuples({"EURJPY": UP, "USDJPY": UP, "GBPJPY": UP}, skip=tuple(f"{h:02d}:{m:02d}" for h in (9, 10) for m in range(0, 60, 5)))
    assert all(v is None for v in ana(b5)["flags6"].values())              # 線の足が10本より多く欠けた日


def test_analyze_missing_signal_bar_is_unknown():
    """合図の足＝入る足（15:55）の1本前（15:50）。Yahoo で3ペアとも欠けたら、時刻がずれるので6つとも空"""
    b5 = tuples({"EURJPY": UP, "USDJPY": UP, "GBPJPY": UP}, skip=("15:50",))
    r = ana(b5)
    assert all(v is None for v in r["flags6"].values()) and r["own_line"] is None
    assert ana(tuples({"EURJPY": UP, "USDJPY": UP, "GBPJPY": UP}, skip=("15:45",)))["own_line"] is not None   # 合図の足があれば数える


def test_analyze_unbroken_pair_is_no_but_sync_is_measured():
    r = ana(world(EURJPY={}))
    assert r["flags6"]["run3"] is False and r["flags6"]["age90"] is False and r["flags6"]["sync10"] is False and r["own_line"] is None


def test_analyze_for_sells():
    r = V6.analyze(world(side=-1), "EURJPY", "sell", dt.datetime(2026, 12, 1, 15, 55, 8))
    assert r["flags6"] == SIX and r["own_line"] == pytest.approx(169.98)


# ── 入ったあと（trade_v6.after）＝v6 ならどう出たか（書くだけ） ─────────────────

def aft(eur=None, gbp=None, close=(18, 30), entry=170.21, spread=1.0, side="buy", hm=(17, 40, 20)):
    flat = {"17:00": (20, 20, 20, 20)}
    b5 = tuples({"EURJPY": dict(UP, **flat, **(eur or {})), "USDJPY": UP, "GBPJPY": dict(UP, **flat, **(gbp or {}))})
    rec = {"own_line": 170.10, "own_ext": 170.40, "watch": "GBPJPY", "watch_line": 200.10, "watch_ext": 200.40}
    return V6.after(b5, "EURJPY", side, entry, spread, dt.datetime(2026, 12, 1, *hm), dt.datetime(2026, 12, 1, *close), rec, events=oj6.NO_EVENTS)


def test_after_tp_on_the_entered_pair_counts_from_the_next_bar():
    a = aft(eur={"17:40": (20, 41, 19, 20), "17:50": (20, 41, 19, 30)})      # 入った足の 41 は数えない・17:50 の 41 で 17:55 の始値 30
    assert a["v6_exit"] == "tp2" and a["v6_exit_min"] == 15
    # 入ったとき EMA10（16.5）から 3.5pips＝足せる → 17:45 の安値 20 が EMA10＋3（20.1）以下＝始値 20 で買い増し（スプレッド 1）
    assert a["v6_add"] is True and a["v6_add_min"] == 5 and a["v6_exit_pips"] == pytest.approx((30 - 21) + (30 - 21))


def test_after_none_when_the_owner_left_first():
    a = aft(eur={"17:50": (20, 41, 19, 30)}, close=(17, 52))
    assert a["v6_exit"] == "none" and a["v6_exit_pips"] is None


def test_after_ma_hold_and_add():
    a = aft(eur={"17:45": (20, 21, 5, 8), "17:50": (8, 9, 5, 7), "17:55": (7, 8, 3, 4)})
    assert a["v6_exit"] in ("own", "own_hold") and a["v6_add"] in (True, False)


def sell_after(spread):
    b5 = tuples({"EURJPY": dict(UP, **{"17:00": (20, 20, 20, 20)}), "USDJPY": UP, "GBPJPY": dict(UP, **{"17:00": (20, 20, 20, 20)})})
    rec = {"own_line": 170.30, "own_ext": 170.00, "watch": "GBPJPY", "watch_line": 200.30, "watch_ext": 200.00}
    return V6.after(b5, "EURJPY", "sell", 170.20, spread, dt.datetime(2026, 12, 1, 17, 40, 20), dt.datetime(2026, 12, 1, 18, 50), rec, events=oj6.NO_EVENTS)


def test_after_sell_pays_the_spread_and_without_it_has_no_pips():
    a = sell_after(1.0)
    assert a["v6_exit"] == "time" and a["v6_exit_min"] == 60 and a["v6_exit_pips"] == pytest.approx(-1.0) and a["v6_add"] is False
    a = sell_after(None)
    assert a["v6_exit"] == "time" and a["v6_exit_pips"] is None


def test_after_without_lines_is_unknown():
    b5 = tuples({"EURJPY": UP, "USDJPY": UP, "GBPJPY": UP})
    a = V6.after(b5, "EURJPY", "buy", 170.21, 1.0, dt.datetime(2026, 12, 1, 17, 40, 20), dt.datetime(2026, 12, 1, 18, 0), {"own_line": None}, events=oj6.NO_EVENTS)
    assert all(a[k] is None for k in T.AFTER6_KEYS)


# ── コマンド（add --auto） ─────────────────────────────────

def test_add_auto_fills_v6(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    b5 = world()
    monkeypatch.setattr(F, "load", lambda t: (b5, {}))
    monkeypatch.setattr(V, "load_after", lambda *a: ([], [], 60))
    monkeypatch.setattr(V6, "load_after", lambda *a: b5)
    monkeypatch.setattr(V6, "load_events", lambda *a: oj6.NO_EVENTS)
    monkeypatch.setattr(TW, "fetch_bars", lambda p, t: ([], []))     # ドルストの足は取りに行かない（同時の当たりは空）
    a = ["add", "--id", "901", "--pair", "EURJPY", "--side", "buy", "--open", "2026.12.01 15:55:08", "--entry", "170.19", "--sl", "169.98",
         "--close", "2026.12.01 16:20:00", "--exit", "170.30", "--spread", "1.0", "--flags", "event_clear=1,strongest=1", "--kata", "push", "--auto"]
    assert T.main(a) == 0
    t = T.load()["trades"][0]
    assert all(t["flags"][k] is True for k in oj6.V6_FLAGS)
    assert t["v6_exit"] is not None


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
