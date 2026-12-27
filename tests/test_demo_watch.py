# -*- coding: utf-8 -*-
"""観察日誌の書き直し（demo_watch.py）の確かめ。python tests/test_demo_watch.py"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import demo_watch as W, note_report as N

T = {"method": "round", "side": 1, "entry_time": "2026-12-14 09:00", "exit_time": "2026-12-14 15:00", "entry": 58456.8, "exit": 58647.1, "reason": "TIME", "yen": 1895}
D = {"asof": "2026-12-15", "trades": [T, dict(T, method="monday", reason="SL", yen=-5895)], "days": [{"date": "2026-12-15", "method": "gap", "text": "合図なし：<b>"}]}
P = {"days": {"2026-12-14": {"trades": {"A3": {"side": -1}}}}}
PAGE = "最終更新：2026年1月1日" + "".join(f"<!-- MW:{k} -->x<!-- /MW:{k} -->" for k in ("WATCH_SUMMARY", "WATCH_RESULTS", "WATCH_ANALYSIS", "WATCH_IDEAS"))


def test_build_twice_is_same_and_totals():
    a = W.build(PAGE, D, [], P)
    assert a == W.build(a, D, [], P)
    assert "−4,000円" in a and "最終更新：2026年12月15日" in a and "&lt;b&gt;" in a and "逆の向き" in a


def test_paper_side():
    assert W.paper_side(P, "2026-12-14", "A3") == -1 and W.paper_side(P, "2026-12-14", "A1") == 0
    assert W.paper_side(P, "2026-12-15", "A3") is None and W.paper_side(P, "2026-12-14", None) is None


def test_old_sentence_is_fixed():
    x, y = next(iter(W.FIXED.items())); b = W.build(PAGE + x, D, [], P)
    assert x not in b and y in b and b == W.build(b, D, [], P)


def test_missing_mark_stops():
    try:
        W.build("目印なし", D, [], P)
    except SystemExit:
        return
    raise AssertionError("止まらなかった")


def test_empty_record():
    assert "まだ売買はありません" in W.build(PAGE, {"asof": "2026-12-14", "trades": [], "days": []}, [], None)


def test_caution_stays_after_many_wins():
    s = W.summary({"asof": "2026-12-15", "trades": [T] * 35})
    assert "良い悪いは言えません" in s and "35回" in s


def test_off_methods_stay_with_a_note():
    """外した方法は消さずに、いつから止めたかを書く（2026-12-16 オーナー「デモから外す」）"""
    import note_report as N
    a = W.build(PAGE, D, [], P)
    assert "12月17日から、「週の最後の日の午後」・「500円の区切り」の2つを止めました" in a and a.count("12月17日から止めました") == 2
    assert "12月23日から、「月曜の晩」の1つを止めました" in a and "2011〜2018年" in a      # 2026-12-22 夜（火〜木の晩は記録が届いてから）
    assert "+1,895円" in a and "残りの1つ" in a
    assert {k: v for k, v in W.OFF.items()} == {k: v.isoformat() for k, v in N.OFF.items() if k in W.METHODS}


def test_added_methods_show_only_after_the_first_record():
    """あとから足した方法（OBD）は、記録が届いてからページに出す。紙の上の記録は NR9F と比べる"""
    a = W.build(PAGE, D, [], P)
    assert "大きな窓の逆の晩" not in a and "4つの方法を合わせて" in a
    n = dict(T, method="gapnight", side=-1, entry_time="2026-12-21 15:00", exit_time="2026-12-22 09:00", yen=-321)
    d2 = {"asof": "2026-12-22", "trades": D["trades"] + [n], "days": D["days"] + [{"date": "2026-12-21", "method": "movenight", "text": "合図なし：あ"}]}
    p9 = {"days": {"2026-12-21": {"trades": {}, "pending": {"A2": {"side": -1}}}}}
    b = W.build(PAGE, d2, [], P, p9)
    assert "7つの方法を合わせて" in b and "あとから足した3つの方法" in b and "「月曜の晩」・「火曜から木曜の晩」の2つを止めました" in b and "12月28日から、「大きく動いた日の逆の晩」の1つを止めました" in b and "2012〜2018年" in b and "残りの2つ" in b
    assert b.count("同じ向き") == 1 and "−321円" in b and b == W.build(b, d2, [], P, p9)


def test_dividend_day_is_shown_after_its_first_record():
    """🆕 2026-12-23 OBD 追記④＝年に4日ほどの O8 も、最初の記録が届いてから"""
    n = dict(T, method="dividend", side=1, entry_time="2027-03-29 09:00", exit_time="2027-03-29 15:30", yen=88)
    b = W.build(PAGE, {"asof": "2027-03-29", "trades": D["trades"] + [n], "days": D["days"]}, [], P, {})
    assert "年に4日ほどだけの方法" in b and "配当の日" in b and "夜の4つの方法" not in b
    assert "配当の日" not in W.build(PAGE, D, [], P, {}) and set(W.ADDED3) == N.DIVIDEND


def test_month_end_is_shown_after_its_first_record():
    """🆕 2026-12-24 OBD 追記⑤＝月に1回の O9 も、最初の記録が届いてから。損益の幅は円でなくポイント"""
    n = dict(T, method="monthend", side=1, entry_time="2027-01-29 05:55", exit_time="2027-02-04 05:55", entry=7000.4, exit=7030.4, yen=450)
    b = W.build(PAGE, {"asof": "2027-02-04", "trades": D["trades"] + [n], "days": D["days"]}, [], P, {})
    assert "月に1回だけの方法" in b and "月末のS&amp;P500" in b.replace("S&P500", "S&amp;P500") and "年に4日ほどだけの方法" not in b
    assert "月に1回だけの方法" not in W.build(PAGE, D, [], P, {}) and set(W.ADDED4) == N.MONTHEND and W.unit(n) == "ポイント"


def test_noise_is_shown_after_its_first_record():
    """🆕 2026-12-24 OBD 追記⑥＝1日に何度か見る O10 も、最初の記録が届いてから"""
    n = dict(T, method="noise", side=-1, entry_time="2027-01-05 23:30", exit_time="2027-01-06 01:00", entry=27000.4, exit=26950.0, yen=70)
    b = W.build(PAGE, {"asof": "2027-01-06", "trades": D["trades"] + [n], "days": D["days"]}, [], P, {})
    assert "1日に何度か見る方法" in b and "27,000ポイント" in b and "月に1回だけの方法" not in b
    assert "1日に何度か見る方法" not in W.build(PAGE, D, [], P, {}) and set(W.ADDED5) == N.NOISE and W.METHODS["noise"][1] > 300


def test_holiday_and_bitcoin_are_shown_after_their_first_record():
    """🆕 2026-12-25 OBD 追記⑦＝休みの日付の4つと、ビットコイン。それぞれ最初の記録が届いてから"""
    n = dict(T, method="chinaoff", side=1, entry_time="2027-02-04 16:58", exit_time="2027-02-12 16:58", entry=22000.4, exit=22100.0, yen=1900)
    b = W.build(PAGE, {"asof": "2027-02-12", "trades": D["trades"] + [n], "days": D["days"]}, [], P, {})
    assert "大きな市場が休みの日の方法" in b and "22,000ポイント" in b and "ビットコインの方法" not in b
    x = {"date": "2027-01-05", "method": "btchigh", "text": "合図なし：前の20の平日の最高値を超えなかった"}
    b = W.build(PAGE, {"asof": "2027-01-05", "trades": D["trades"], "days": D["days"] + [x]}, [], P, {})
    assert "ビットコインの方法" in b and "大きな市場が休みの日の方法" not in b and W.unit({"method": "btchigh"}) == "ドル"
    b = W.build(PAGE, D, [], P, {}); assert "ビットコインの方法" not in b and set(W.ADDED6) == N.HOLIDAY and set(W.ADDED7) == N.BTCHIGH


def test_dated_two_groups_are_shown_after_their_first_record():
    """🆕 2026-12-25 OBD 追記⑧＝英国の休み・金利発表の前。それぞれ最初の記録が届いてから"""
    n = dict(T, method="ukoffde", side=1, entry_time="2027-03-25 01:28", exit_time="2027-03-31 00:28", entry=24300.4, exit=24310.0, yen=1500)
    b = W.build(PAGE, {"asof": "2027-03-31", "trades": D["trades"] + [n], "days": D["days"]}, [], P, {})
    assert "イギリスの休みの方法" in b and "24,300ポイント" in b and "香港の第2週" not in b and "アメリカの金利発表の前の方法" not in b
    assert (set(W.ADDED9), set(W.ADDED10)) == (N.UKREST, N.FOMC) and W.unit({"method": "ukoffde"}) == "ポイント" and W.unit({"method": "fomcjp"}) == "円"


def test_gold_is_shown_after_its_first_record():
    """🆕 2026-12-26 OBD 追記⑨＝金の方法も、最初の記録が届いてから"""
    n = dict(T, method="goldtwo", side=1, entry_time="2027-01-06 11:00", exit_time="2027-01-06 13:10", entry=4300.4, exit=4288.0, yen=-1950, reason="SL")
    b = W.build(PAGE, {"asof": "2027-01-07", "trades": D["trades"] + [n], "days": D["days"]}, [], P, {})
    assert "金の方法" in b and "4,300ドル" in b and "ビットコインの方法" not in b
    assert "金の方法" not in W.build(PAGE, D, [], P, {}) and set(W.ADDED11) == N.GOLD2 and W.unit({"method": "goldtwo"}) == "ドル"


def test_open_five_is_shown_after_its_first_record():
    """🆕 2026-12-26 OBD 追記⑩＝アメリカの市場の最初の5分も、最初の記録が届いてから"""
    n = dict(T, method="openfive", side=-1, entry_time="2027-01-05 23:35", exit_time="2027-01-06 05:30", entry=27000.4, exit=26950.0, yen=70)
    b = W.build(PAGE, {"asof": "2027-01-06", "trades": D["trades"] + [n], "days": D["days"]}, [], P, {})
    assert "市場が開いた直後の方法" in b and "27,000ポイント" in b and "1日に何度か見る方法" not in b
    assert "市場が開いた直後の方法" not in W.build(PAGE, D, [], P, {}) and set(W.ADDED12) == N.OPEN5 and W.unit({"method": "openfive"}) == "ポイント"


def test_night_four_are_shown_after_their_own_first_record():
    """🆕 2026-12-23 OBD 追記③＝夜の4つは、その4つのどれかの記録が届いてから。ナスダックは円でなくポイント・持っている途中は一覧に出さない"""
    n = dict(T, method="ndxnight", side=1, entry_time="2027-01-06 06:00", exit_time="2027-01-06 23:30", entry=25000.4, exit=25100.0, yen=156)
    b = W.build(PAGE, {"asof": "2027-01-06", "trades": D["trades"] + [n], "days": D["days"] + [{"date": "2027-01-06", "method": "londown", "text": "持っている途中：あ"}]}, [], P, {})
    assert "夜の4つの方法" in b and "25,000ポイント" in b and "持っている途中" not in b and "大きな窓の逆の晩" not in b and "8つの方法を合わせて" in b
    assert set(W.ADDED2) == N.EARLY and set(W.METHODS) == set(N.WATCH) and {k: v[0] for k, v in W.METHODS.items()} == {k: v[0] for k, v in N.WATCH.items()}


def test_notes_have_no_pushy_words():
    s = "".join(x["title"] + "".join(x["text"]) for x in W.load(W.NOTES, []))
    for w in ("必ず", "勝てる", "おすすめ", "今が買い", "今が売り", "爆益", "稼げる", "チャンス"):
        assert w not in s, w


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("ok", k)
