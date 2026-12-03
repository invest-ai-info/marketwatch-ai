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


def sc(i=0, day=0, exit_=208.233, sl=None, start=J(2026, 12, 4, 17, 57)):
    """SC の売り（ポンド円・逆指値なしが基本）。day＝12/4 から何日後か"""
    t0 = start + dt.timedelta(days=day, minutes=i)
    return T.make_trade(f"sc{day}-{i}", "GBPJPY", "sell", t0, 208.359, sl, None, t0 + dt.timedelta(minutes=7), exit_,
                        spread=1.8, method="SC")


def oj(i=0, r_sl=207.469):
    t0 = J(2026, 12, 1, 16, 4) + dt.timedelta(minutes=i)
    return T.make_trade(f"oj{i}", "GBPJPY", "buy", t0, 207.605, r_sl, None, t0 + dt.timedelta(minutes=20), 207.734,
                        spread=1.8, method="OJ")


def test_registry_and_default():
    assert set(T.METHODS) >= {"OJ", "SC"}
    assert T.METHODS["OJ"]["metric"] == "r" and T.METHODS["SC"]["metric"] == "pips"
    assert T.METHODS["SC"]["count_from"] > T.METHODS["SC"]["since"]          # 登録のもとになった 12/3 の2件は数えない
    t = T.make_trade("1", "GBPJPY", "buy", J(2026, 12, 1, 16), 207.6, 207.5, None, J(2026, 12, 1, 16, 20), 207.7)
    assert t["method"] == "OJ" and T.method_of({}) == "OJ"                  # 付けなければ OJ・手法を書く前の取引も OJ


def test_methods_are_not_mixed():
    st = T.empty_state()
    T.add(st, oj())
    T.add(st, sc())
    T.add(st, sc(i=1, start=J(2026, 12, 3, 17, 57)))                          # 登録のもと（12/3）
    assert [t["id"] for t in T.counted(st)] == ["oj0"]                        # OJ の R には SC を入れない
    assert [t["id"] for t in T.counted(st, "SC")] == ["sc0-0"]                # SC は 12/4 から・逆指値なしでも pips で数える
    txt = T.status_text(st)
    assert "R を出せない取引" not in txt                                       # SC の逆指値なしは OJ の警告に出さない
    assert "SC 最強通貨の2ペアの同時の当たり" in txt and "登録のもとになった取引 1件" in txt and "逆指値なし 1件" in txt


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
