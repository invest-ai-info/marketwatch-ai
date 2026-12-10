# -*- coding: utf-8 -*-
"""trade_twin.py（同じ通貨の2ペアの同時の当たり・PILLAR_PREREG.md「OJ」追記⑱）のテスト。足は作り物＝ネットにつながない"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import trade_journal as T  # noqa: E402
import trade_twin as TW  # noqa: E402

JST = dt.timezone(dt.timedelta(hours=9))
T_OPEN = dt.datetime(2026, 12, 3, 17, 55, 30)          # 日本時間（tz なし）＝入る足は 17:55


def ts(day, hm):
    h, m = map(int, hm.split(":"))
    return int(dt.datetime(2026, 12, day, h, m, tzinfo=JST).timestamp())


def bars(px, edits=None):
    """12/2 0:00〜12/3 18:00 の5分足（ずっと px）。edits＝{(日, "時:分"): (始, 高, 安, 終)}"""
    out, t, end = [], ts(2, "00:00"), ts(3, "18:00")
    edits = {ts(d, hm): v for (d, hm), v in (edits or {}).items()}
    while t <= end:
        out.append((t, *edits.get(t, (px, px, px, px))))
        t += 300
    return out


def world(usd_high=1.2999):
    """ポンドの売り：ポンド円は 17:45 に東京の安値 208.50 を割り、17:50 に線まで戻した（上ヒゲ 208.56）。
    ポンドドルは東京の安値（10:00 の 1.2950）を割っていない＝当たりは MA（1.3000）だけ。17:50 と入った足（17:55）の高値＝usd_high
    （1分足は渡さない＝入った足は「境目」としてだけ使われるので、入った足も同じ形にしておく）"""
    gj = bars(208.50, {(3, "17:45"): (208.50, 208.50, 208.20, 208.25), (3, "17:50"): (208.25, 208.56, 208.25, 208.45)})
    gu = bars(1.3000, {(3, "10:00"): (1.3000, 1.3000, 1.2950, 1.3000), (3, "17:45"): (1.3000, 1.3000, 1.2985, 1.2990),
                       (3, "17:50"): (1.2990, usd_high, 1.2988, 1.2988), (3, "17:55"): (1.2988, usd_high, 1.2988, 1.2988)})
    return {"GBPJPY": gj, "GBPUSD": gu}


def test_both_pairs_touch_at_the_same_time():
    r = TW.analyze(world(), {}, "GBPJPY", "sell", T_OPEN)
    assert r["cur"] == "GBP" and r["flags_twin"]["twin_touch"] is True
    gj, gu = r["pairs"]["GBPJPY"], r["pairs"]["GBPUSD"]
    assert "line" in gj["by"] and gj["line"] == 208.5 and gj["gaps"]["line"] == 0.0
    assert gu["by"] == ["ema15"] and gu["line"] is None and gu["gaps"]["ema15"] == 1.0      # ドルストは 0.0001＝1pip（100倍して数える）
    assert "同時 ○" in TW.report(r)


def test_dollar_far_from_its_line_is_false():
    r = TW.analyze(world(usd_high=1.2990), {}, "GBPJPY", "sell", T_OPEN)
    assert r["pairs"]["GBPUSD"]["lm"] is False and r["pairs"]["GBPUSD"]["gaps"]["ema15"] == 10.0
    assert r["flags_twin"]["twin_touch"] is False


def test_same_answer_from_the_dollar_side():
    assert TW.analyze(world(), {}, "GBPUSD", "sell", T_OPEN)["flags_twin"]["twin_touch"] is True


def test_usdjpy_and_missing_bars_are_blank():
    assert TW.analyze(world(), {}, "USDJPY", "sell", T_OPEN) == {"cur": None, "pairs": {}, "strength": None,
                                                                 "flags_twin": {"twin_touch": None, "sc1_strong": None}}
    r = TW.analyze({"GBPJPY": world()["GBPJPY"]}, {}, "GBPJPY", "sell", T_OPEN)       # ドルストの足が取れなかった＝× にせず空
    assert r["pairs"]["GBPUSD"]["lm"] is None and r["flags_twin"]["twin_touch"] is None
    assert TW.record(TW.analyze(world(), {}, "USDJPY", "sell", T_OPEN)) is None


def test_load_fetches_only_the_missing_pair(monkeypatch):
    got = []
    monkeypatch.setattr(TW, "fetch_bars", lambda p, t: (got.append(p), ([], []))[1])
    b5, b1 = TW.load("GBPJPY", T_OPEN, {"GBPJPY": world()["GBPJPY"]}, {})
    assert got == ["EURJPY", "EURUSD", "GBPUSD"] and b5["GBPJPY"] and b5["GBPUSD"] == []   # 強さはユーロとポンドの4つとも要る
    TW.load("USDJPY", T_OPEN, {}, {})
    assert got == ["EURJPY", "EURUSD", "GBPUSD"]                                          # ドル円の取引は取りに行かない


def test_journal_writes_the_flag_and_the_pairs():
    assert T.TWIN_FLAGS == TW.FLAGS
    r = TW.analyze(world(), {}, "GBPJPY", "sell", T_OPEN)
    t = T.make_trade("1", "GBPJPY", "sell", T_OPEN, 208.47, None, None, dt.datetime(2026, 12, 3, 18, 4), 208.30, spread=1.8, twin=r)
    assert t["flags"]["twin_touch"] is True and t["twin"]["cur"] == "GBP" and set(t["twin"]["pairs"]) == {"GBPJPY", "GBPUSD"}
    assert all(t[f"fits_{v}_entry"] is not True for v in ("v4", "v5", "v6"))           # 書くだけ＝どの入口にも入れない
    plain = T.make_trade("2", "GBPJPY", "sell", T_OPEN, 208.47, 208.55, None, dt.datetime(2026, 12, 3, 18, 4), 208.30, spread=1.8)
    assert plain["flags"]["twin_touch"] is None and plain["twin"] is None
    rows = T.reading_table([dict(plain, r_net=1.0, flags=dict(plain["flags"], twin_touch=True))])
    assert rows["twin_touch=o"] == {"n": 1, "mean": 1.0} and rows["twin_touch=x"]["n"] == 0


# ── 最強通貨の強さ（strength・sc1_strong・2026-12-06「完全自動化のための記録」・書くだけ） ──

def world4(eur_close=(179.98, 1.1598)):
    """world()（ポンドの売り）に、ユーロ円・ユーロドルを足す。12 月＝L は 17:00。合図の足＝17:50（入る足 17:55 の1本前）。
    ポンド：ポンド円 208.50→208.45・ポンドドル 1.3000→1.2988＝どちらも下げ。ユーロは eur_close まで"""
    w = world()
    ej, eu = eur_close
    w["EURJPY"] = bars(180.00, {(3, "17:50"): (180.00, 180.00, ej, ej)})
    w["EURUSD"] = bars(1.1600, {(3, "17:50"): (1.1600, 1.1600, eu, eu)})
    return w


def test_strength_matches_sc1_and_marks_the_trade():
    r = TW.analyze(world4(), {}, "GBPJPY", "sell", T_OPEN)
    st = r["strength"]
    assert st["bar"] == "17:50" and st["lead"] == "GBP" and st["dir"] == -1 and st["same"] == {"EUR": True, "GBP": True}
    assert st["GBP"] < st["EUR"] < 0 and st["pairs"]["GBPUSD"] == -9.2
    assert r["flags_twin"]["sc1_strong"] is True and "機械の最強＝ポンドの売り" in TW.report(r)
    assert TW.analyze(world4(), {}, "GBPJPY", "buy", T_OPEN)["flags_twin"]["sc1_strong"] is False      # 向きが逆
    assert TW.analyze(world4(), {}, "EURJPY", "sell", T_OPEN)["flags_twin"]["sc1_strong"] is False     # 機械の最強はポンド


def test_strength_without_the_sc1_condition_is_false():
    r = TW.analyze(world4(eur_close=(180.05, 1.1603)), {}, "GBPJPY", "sell", T_OPEN)       # ユーロは上げ＝もう片方が逆向き
    assert r["strength"]["lead"] is None and r["flags_twin"]["sc1_strong"] is False
    assert "条件がそろわない" in TW.report(r)


def test_strength_is_blank_before_london_or_without_bars():
    early = dt.datetime(2026, 12, 3, 17, 3, 0)                  # 入る足 17:00・その前の足 16:55＝L より前
    r = TW.analyze(world4(), {}, "GBPJPY", "sell", early)
    assert r["strength"] is None and r["flags_twin"]["sc1_strong"] is None
    w = world4()
    del w["EURUSD"]
    r = TW.analyze(w, {}, "GBPJPY", "sell", T_OPEN)
    assert r["strength"] is None and r["flags_twin"]["sc1_strong"] is None and "足が足りない（空）" in TW.report(r)


def test_london_open_same_as_oj6():
    import oj6
    for d in (dt.date(2026, 12, 3), dt.date(2026, 7, 1), dt.date(2026, 3, 30), dt.date(2026, 3, 27), dt.date(2026, 10, 26), dt.date(2026, 10, 23)):
        assert TW.london_open_minute(d) == oj6.london_open_minute(d)


def test_journal_keeps_the_strength():
    r = TW.analyze(world4(), {}, "GBPJPY", "sell", T_OPEN)
    t = T.make_trade("1", "GBPJPY", "sell", T_OPEN, 208.47, None, None, dt.datetime(2026, 12, 3, 18, 4), 208.30, spread=1.8, twin=r)
    assert t["flags"]["sc1_strong"] is True and t["twin"]["strength"]["lead"] == "GBP"
    assert TW.record(r)["strength"]["GBP"] == r["strength"]["GBP"]


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    import pytest
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
