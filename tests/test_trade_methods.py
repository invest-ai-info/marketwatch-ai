# -*- coding: utf-8 -*-
"""trade_journal.py の手法（--method）のテスト（2026-12-03 夜 オーナー「今回の取引は今までの取引と別のもの」「取引手法は何種類かある」）。
手法ごとに数えて、手法ごとに判定する＝ほかの手法の取引は混ぜない。作り物の値だけ"""
import datetime as dt
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import trade_journal as T  # noqa: E402

J = dt.datetime


def sc(i=0, day=0, exit_=208.233, sl=None, start=J(2026, 12, 4, 17, 57), line=None):
    """SC の売り（ポンド円・逆指値なしが基本）。day＝12/4 から何日後か・line＝入った線（--sl-line）"""
    t0 = start + dt.timedelta(days=day, minutes=i)
    return T.make_trade(f"sc{day}-{i}", "GBPJPY", "sell", t0, 208.359, sl, None, t0 + dt.timedelta(minutes=7), exit_,
                        spread=1.8, method="SC", sl_line=line)


def oj(i=0, r_sl=207.469):
    t0 = J(2026, 12, 1, 16, 4) + dt.timedelta(minutes=i)
    return T.make_trade(f"oj{i}", "GBPJPY", "buy", t0, 207.605, r_sl, None, t0 + dt.timedelta(minutes=20), 207.734,
                        spread=1.8, method="OJ")


def test_registry_and_default():
    assert set(T.METHODS) >= {"OJ", "SC"}
    assert T.METHODS["OJ"]["metric"] == "r" and T.METHODS["SC"]["metric"] == "pips"
    assert T.METHODS["SC"]["count_from"] == T.METHODS["SC"]["since"] == "2026-12-03"   # 前からの手法＝12/3 の2件も数える
    assert T.METHODS["OJ"]["jp"].startswith("手法1") and T.METHODS["SC"]["jp"].startswith("手法2")
    t = T.make_trade("1", "GBPJPY", "buy", J(2026, 12, 1, 16), 207.6, 207.5, None, J(2026, 12, 1, 16, 20), 207.7)
    assert t["method"] == "OJ" and T.method_of({}) == "OJ"                  # 付けなければ OJ・手法を書く前の取引も OJ


def test_methods_are_not_mixed():
    st = T.empty_state()
    T.add(st, oj())
    T.add(st, sc())
    T.add(st, sc(i=1, start=J(2026, 12, 3, 17, 57)))                          # 12/3 の取引も数える
    assert [t["id"] for t in T.counted(st)] == ["oj0"]                        # OJ の R には SC を入れない
    assert [t["id"] for t in T.counted(st, "SC")] == ["sc0-1", "sc0-0"]       # 逆指値なしでも pips で数える（時刻順）
    txt = T.status_text(st)
    assert "R を出せない取引" not in txt                                       # SC の逆指値なしは OJ の警告に出さない
    assert "SC 手法2 最強通貨の2ペアの同時の当たり" in txt and "登録のもとになった" not in txt and "逆指値なし 2件" in txt


def test_sc_checkpoint_is_its_own_and_fixed():
    st = T.empty_state()
    for i in range(29):
        T.add(st, sc(i, day=i // 3))
    T.add(st, oj())
    T.run_checkpoints(st, n_boot=300)
    assert st["checkpoints"] == []
    assert "平均" not in T.status_text(st).replace("途中の平均は出さない", "")
    T.add(st, sc(29, day=10))
    T.run_checkpoints(st, n_boot=300)
    assert [(c["method"], c["n"]) for c in st["checkpoints"]] == [("SC", 30)]
    c = st["checkpoints"][0]
    assert c["mean_pips"] == pytest.approx(12.6) and c["lo"] > 0 and c["verdict"].startswith("機能している")
    assert "twin_touch=o" in c["reading"]
    T.add(st, sc(30, day=11, exit_=209.0))                                    # 判定は固定＝あとの取引で書き換わらない
    T.run_checkpoints(st, n_boot=300)
    assert st["checkpoints"] == [c]
    assert "SC" in T.status_text(st) and "+12.60pips" in T.status_text(st)


def test_add_checks_the_method_and_its_first_day():
    st = T.empty_state()
    with pytest.raises(SystemExit):
        T.add(st, sc(start=J(2026, 12, 2, 17, 57)))                           # SC の記録は 12/3 から
    bad = sc()
    bad["method"] = "XX"
    with pytest.raises(SystemExit):
        T.add(st, bad)                                                         # 登録していない手法は入れない


def test_other_methods_do_not_stop_on_oj_questions(monkeypatch, capsys):
    monkeypatch.setattr(T, "auto_fill", lambda *a: ([], set(), "読む文", ["型はどれ？"]))
    args = type("A", (), {"method": "SC"})()
    assert T.fill_text(args, J(2026, 12, 4, 18), {})[0] == 0
    assert "SC では聞かない" in capsys.readouterr().out
    args.method = "OJ"
    assert T.fill_text(args, J(2026, 12, 4, 18), {})[0] == 2                  # OJ は今までどおり聞いて止まる


def test_five_pip_stop_rule_is_watched_from_12_4():
    """12/3 夜 オーナー「損切りは5ピップス逆行したら損切り」→「線からにしてください」＝入った線の5pips 外の逆指値（sl5）"""
    line = 208.376                                                             # 売りで入った線（ポンド円の割った東京の安値）
    ok = sc(sl=208.426, line=line)                                             # 線の5pips 上
    near = sc(i=1, sl=208.430, line=line)                                      # 5.4pips＝幅の中
    tight = sc(i=2, sl=208.409, line=line)                                     # 入った値の5pips 上＝線の外 3.3pips＝×
    none = sc(i=3, line=line)                                                  # 逆指値なし
    noline = sc(i=4, sl=208.426)                                               # 線が書いていない＝確かめられない
    old = sc(i=5, sl=208.409, line=line, start=J(2026, 12, 3, 17, 57))         # 決まりの前（12/3）
    assert ok["flags"]["sl5"] is True and near["flags"]["sl5"] is True
    assert tight["flags"]["sl5"] is False and none["flags"]["sl5"] is False and old["flags"]["sl5"] is False
    assert noline["flags"]["sl5"] is None
    buy = T.make_trade("b", "GBPUSD", "buy", J(2026, 12, 4, 18), 1.2972, 1.2963, None, J(2026, 12, 4, 18, 10), 1.2980,
                       sl_line=1.2968, method="SC")
    assert buy["flags"]["sl5"] is True                                         # 買いは線の5pips 下
    st = T.empty_state()
    for t in (ok, near, tight, none, noline, old):
        T.add(st, t)
    txt = T.status_text(st)
    assert "損切りの決まり（入った線の5pips 外に逆指値・2026-12-04 から）から外れた取引 2件" in txt
    assert "線の外 3.3pips" in txt and "逆指値なし" in txt and "2026-12-03" not in txt.split("外れた取引")[1]
    assert "確かめられない取引 1件" in txt
    assert ok["r_net"] is not None and ok["pnl_pips"] == 12.6                  # 決まりを見張るだけ＝成績の数え方は変えない


def test_width_must_be_seven_spreads_for_every_method_from_12_12():
    """12/11 オーナー「はい、入れて」＝損切りの幅（入った値から逆指値まで）がスプレッドの7倍未満なら見送り。手法1・手法2・これからの手法すべて"""
    line = 208.376
    d = J(2026, 12, 14, 17, 57)
    thin = sc(sl=208.426, line=line, start=d)                                  # 線のすぐ近くで入った＝幅 6.7pips・スプレッド 1.8＝3.7倍
    wide = sc(i=1, sl=208.485, line=208.435, start=d)                          # 幅 12.6pips＝ちょうど7倍は入ってよい
    none = sc(i=2, line=line, start=d)                                         # 逆指値なし＝幅が無い
    old = sc(i=3, sl=208.426, line=line, start=J(2026, 12, 11, 17, 57))        # 決まりの前
    thin_oj = T.make_trade("o", "GBPJPY", "buy", J(2026, 12, 14, 16, 4), 207.605, 207.505, None, J(2026, 12, 14, 16, 20), 207.7,
                           spread=1.8, sl_line=207.555, method="OJ")           # 手法1 も同じ＝10.0pips・5.6倍
    st = T.empty_state()
    for t in (thin, wide, none, old, thin_oj):
        T.add(st, t)
    txt = T.status_text(st)
    row = [x for x in txt.split("\n") if "スプレッドの7倍" in x and x.startswith("⚠️")]
    assert len(row) == 1 and "2026-12-12 から" in row[0] and "2件" in row[0]
    assert "SC GBPJPY（幅 6.7pips・スプレッド 1.8pips＝3.7倍）" in row[0] and "OJ GBPJPY（幅 10.0pips・スプレッド 1.8pips＝5.6倍）" in row[0]
    assert "12.6pips" not in row[0] and "2026-12-11" not in row[0]
    blank = [x for x in txt.split("\n") if "スプレッドの7倍" in x and x.startswith("⬜")]
    assert len(blank) == 1 and "1件" in blank[0] and "2026-12-14 SC GBPJPY" in blank[0]
    assert thin["pnl_pips"] == 12.6 and len(T.counted(st, "SC")) == 4          # 見張るだけ＝成績の数え方は変えない


def test_exactly_seven_spreads_is_enough():
    """7倍ちょうどは「7倍以上」＝小数の誤差で × にしない（7×1.1 は計算機の中では 7.700000000000001）"""
    for s in [x / 10 for x in range(5, 26)]:
        assert T.wide_enough(round(7 * s, 1), s) is True
        assert T.wide_enough(round(7 * s - 0.1, 1), s) is False
    assert T.wide_enough(None, 1.2) is None and T.wide_enough(10.0, None) is None
    t = T.make_trade("e", "USDJPY", "buy", J(2026, 12, 14, 16), 150.077, 150.000, None, J(2026, 12, 14, 16, 20), 150.1, spread=1.1)
    assert t["risk_pips"] == 7.7 and t["flags"]["spread_ok"] is True


def test_checkpoint_also_shows_the_mean_without_the_example_trades():
    """「SC」追記①：判定の日に、手法を説明するのに使った取引（used_for_rule）を除いた平均も読む（判定はしない）"""
    st = T.empty_state()
    for i in range(2):
        t = sc(i, start=J(2026, 12, 3, 17, 57), exit_=208.059)                 # 説明に使った2件（+30pips）
        t["used_for_rule"], t["id"] = True, f"ex{i}"
        T.add(st, t)
    for i in range(28):
        T.add(st, sc(i, day=i // 3))                                           # +12.6pips
    T.run_checkpoints(st, n_boot=300)
    c = st["checkpoints"][0]
    assert c["n"] == 30 and c["mean_pips"] == pytest.approx((2 * 30.0 + 28 * 12.6) / 30, abs=0.001)
    assert c["mean_wo_used"] == pytest.approx(12.6) and "除いた平均 +12.60pips" in T.status_text(st)


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
