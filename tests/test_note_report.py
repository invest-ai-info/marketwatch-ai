# -*- coding: utf-8 -*-
"""note 連載「完全自動売買への挑戦」の文と画像を作る道具（note_report.py）のテスト（2026-12-14）。

  PYTHONUTF8=1 python tests/test_note_report.py
"""
import os
import sys
from datetime import date, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
import note_report as N  # noqa: E402


def _row(day, m, pnl, ex="time", side="sell", o="09:00", c="15:00", risk="20000", slip="", late="", ver=""):
    return {"open_time": f"{day} {o}", "close_time": f"{day} {c}", "method": m, "side": side, "lots": "1",
            "open_price": "0", "close_price": "0", "profit_yen": str(pnl), "exit_reason": ex, "risk_yen": risk,
            "slip_pts": slip, "late": late, "version": ver, "memo": ""}


BOJ = [(datetime(2026, 12, 18, 12, 0), "日銀金融政策決定会合（結果発表）")]


def test_ledger_and_drawdown():
    ts = N.parse_trades([_row("2026-12-15", "B", 20000, "tp"), _row("2026-12-16", "A", -30000, "sl"),
                         _row("2026-12-17", "C", 5000)])
    days = N.business_days(date(2026, 12, 14), date(2026, 12, 17), set())
    eq = N.equity_by_day(ts, days)
    assert [v for _, v in eq] == [1_000_000, 1_020_000, 990_000, 995_000]
    dd = N.drawdown([v for _, v in eq])
    assert round(min(dd), 3) == round(-30000 / 1_020_000 * 100, 3)


def test_business_days_skip_weekend_and_holiday():
    d = N.business_days(date(2026, 12, 28), date(2027, 1, 5), {date(2026, 12, 31), date(2027, 1, 1)})
    assert d == [date(2026, 12, 28), date(2026, 12, 29), date(2026, 12, 30), date(2027, 1, 4), date(2027, 1, 5)]


def test_classify_three_kinds():
    rule, slip, wide, late, manual = N.parse_trades([
        _row("2026-12-15", "A", -19800, "sl", slip="6"),
        _row("2026-12-15", "B", -15000, "sl", slip="15", c="15:01"),
        _row("2026-12-15", "C", -26000, "sl", c="15:02"),
        _row("2026-12-15", "A", -5000, "time", late="1", c="15:03"),
        _row("2026-12-15", "C", -3000, "manual", c="15:04"),
    ])
    assert N.classify(rule) == (N.RULE, [])
    assert N.classify(slip)[0] == N.EXEC and "15点" in N.classify(slip)[1][0]
    assert N.classify(wide)[0] == N.EXEC and "130％" in N.classify(wide)[1][0]
    assert N.classify(late)[0] == N.EXEC
    assert N.classify(manual)[0] == N.OUTSIDE


def test_daily_text_loss_first_and_safe():
    ts = N.parse_trades([_row("2026-12-17", "A", -6200), _row("2026-12-18", "A", -19800, "sl", c="12:41", slip="6"),
                         _row("2026-12-18", "B", -26100, "sl", c="09:12", slip="15")])
    txt = N.daily_text(ts, date(2026, 12, 18), BOJ, set())
    first = txt.splitlines()[0]
    assert first.startswith("【−") and "】日経225の自動売買 5日目｜12/18（金）｜完全自動売買への挑戦" in first
    assert "デモ" not in first
    assert txt.splitlines()[3].startswith("口座：デモ口座")  # 題名に入れない代わりに本文の最初に書く
    assert first.startswith("【−45,900円】")
    # 負けの反省は結果のすぐあと・点検より前
    assert txt.index("■ 負けの反省") < txt.index("■ 今日の点検")
    assert "日銀金融政策決定会合" in txt and "実行の負け" in txt and "決まりどおりの負け" in txt
    assert "この手法の負けは 2回続いています" in txt
    assert "D（月末から月初の買い）：" + N.D_FIXED in txt  # D は持っているかが読めない決まった文
    assert N.SHORT_DISCLAIMER in txt and not N.banned_words(txt)
    # サイトへの案内は、ここまで の後・おことわりの前（行き先は広告のない検証中リスト）
    assert txt.index("■ ここまで") < txt.index(N.SITE_SHORT) < txt.index(N.SHORT_DISCLAIMER)
    assert N.SITE_URL == "https://marketwatch-jp.com/research-list.html#index"
    assert "|" not in txt  # note は表が使えない＝表は画像で出す


def test_d_closed_trade_is_shown():
    ts = N.parse_trades([_row("2026-12-02", "D", 31000, "time", side="buy", o="15:00", c="15:00")])
    txt = N.daily_text(ts, date(2026, 12, 2), [], set())
    assert "D（月末から月初の買い）：買い" in txt and N.D_FIXED not in txt.split("■ 負けの反省")[0]


def test_daily_table_has_today_total():
    """日誌の表の最後に「今日の合計」（回数と損益）＝2026-12-14 オーナー「収益抜けてませんか？」。
    表はスマホで読めるよう「名前と額を1行・下に中身」の並び（同日「字が見えづらい」）"""
    ts = N.parse_trades([_row("2026-12-14", "B", 19565, "tp", o="09:00", c="09:01"),
                         _row("2026-12-14", "C", -2010, o="12:30")])
    rows = N._daily_rows(ts, [])
    assert rows[-1] == N._lrow("今日の合計（2回）", "+17,555円", total=True)
    assert [r["label"][0] for r in rows[:-1]] == ["A", "B", "C", "D"]
    assert rows[1] == N._lrow("B 米国株高の翌朝に売り", "+19,565円", "売り 09:00 → 09:01・利確")
    assert rows[0]["value"] == "合図なし" and rows[0]["muted"]
    assert N._daily_rows([], [])[-1] == N._lrow("今日の合計（0回）", "±0円", total=True)


def test_method_rows_for_week_and_month():
    ts = N.parse_trades([_row("2026-12-15", "B", 20000, "tp"), _row("2026-12-16", "B", -8000, "sl"),
                         _row("2026-12-17", "C", 5000)])
    rows = N._method_rows(ts)
    assert rows[0] == N._lrow("A 3日上げの翌朝に売り", "取引なし", muted=True)
    assert rows[1]["value"] == "+12,000円" and rows[1]["sub"] == "2回（勝ち1・負け1）・負けの合計 −8,000円"
    assert rows[-1]["label"] == "合計（3回）" and rows[-1]["total"] and rows[-1]["value"] == "+17,000円"


def test_title_starts_with_amount():
    """題名の頭に損益の額（note の一覧で切れずに見える）＝2026-12-14 オーナー「タイトルにマイナスいくらとかプラスいくら」"""
    ts = N.parse_trades([_row("2026-12-14", "B", 19565, "tp", o="09:00", c="09:01"),
                         _row("2026-12-14", "C", -2010, o="12:30")])
    first = N.daily_text(ts, date(2026, 12, 14), [], set()).splitlines()[0]
    assert first == "【+17,555円】日経225の自動売買 1日目｜12/14（月）｜完全自動売買への挑戦"
    none = N.daily_text(ts, date(2026, 12, 15), [], set()).splitlines()[0]
    assert none.startswith("【取引なし】日経225の自動売買 2日目｜12/15（火）")


def _skip(day, m, kind, reason=""):
    return {"date": date.fromisoformat(day), "method": m, "kind": kind, "reason": reason}


def test_quiet_day_is_short_with_reasons(tmp_path):
    """取引のない日は短い日誌（合図がなかった理由・点検・ここまで）＝2026-12-15 オーナー「短い日誌を毎日出す形で」"""
    ts = N.parse_trades([_row("2026-12-14", "B", 19565, "tp", o="09:00", c="09:01")])
    sk = [_skip("2026-12-15", "B", "合図なし", "前の晩のダウ −0.3％・ナスダック +0.6％で、+1％に届かず"),
          _skip("2026-12-15", "D", "見送り", "帳簿が足りない")]
    txt = N.daily_text(ts, date(2026, 12, 15), [], set(), sk)
    lines = txt.splitlines()
    assert lines[0] == "【取引なし】日経225の自動売買 2日目｜12/15（火）｜完全自動売買への挑戦"
    assert "帳簿：1,019,565円（変わらず）" in txt and "■ 合図がなかった理由" in txt
    assert "B（米国株高の翌朝に売り）：合図なし（前の晩のダウ −0.3％・ナスダック +0.6％で、+1％に届かず）" in txt
    assert "A（3日上げの翌朝に売り）：合図なし" in txt and "D（月末から月初の買い）：見送り（帳簿が足りない）" in txt
    other = N.daily_text(ts, date(2026, 12, 15), [], set(), sk[:1])  # D の記録がない日は「月末の1日だけ」と書く
    assert "D（月末から月初の買い）：" + N.D_QUIET in other and N.D_FIXED not in other
    assert "■ 負けの反省" not in txt and "［画像" not in txt and "［スクショ" not in txt
    assert "・自動売買は動いていたか：はい" in txt and "・入るはずなのに入れなかった手法：なし" in txt
    assert txt.index("■ ここまで") < txt.index(N.SITE_SHORT) < txt.index(N.SHORT_DISCLAIMER)
    assert len(txt) < 1000
    assert N._eye_sub(N.summarize([]), ts, date(2026, 12, 15)) == "帳簿 1,019,565円（変わらず）"
    # 記録がない日は「動いていたか」を書かない
    assert "動いていたか" not in N.daily_text(ts, date(2026, 12, 15), [], set(), [])
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        return
    files = N.build("daily", ts, date(2026, 12, 15), str(tmp_path), [], set(), sk)
    assert [os.path.basename(f) for f in files] == ["daily-2026-12-15.txt", "daily-2026-12-15-0-eyecatch.png"]


def test_quiet_day_with_missed_entry_needs_a_fix_written(tmp_path):
    ts = N.parse_trades([_row("2026-12-14", "B", 19565, "tp", o="09:00", c="09:01")])
    sk = [_skip("2026-12-15", "C", "入れなかった", "12:30 に MT5 が止まっていた")]
    txt = N.daily_text(ts, date(2026, 12, 15), [], set(), sk)
    assert "■ 4つの手法の今日" in txt and "入るはずだった手法に入れなかったもの" in txt
    assert "・入るはずなのに入れなかった手法：C（12:30 に MT5 が止まっていた）" in txt
    assert "■ 直したこと" in txt and N.TODO_FIX in txt
    f = tmp_path / "d.txt"
    f.write_text(txt, encoding="utf-8")
    assert N.main(["check", str(f)]) == 1                     # 書く欄が残ったままでは通さない
    f.write_text(txt.replace(N.TODO_FIX, "EA を起動し直し、止まったら知らせる設定を足した"), encoding="utf-8")
    assert N.main(["check", str(f)]) == 0


# ---------------------------------------------------------------- ほかに観察中の手法（2026-12-16 オーナー「今日の日誌からデモで回しているすべての取引を公開」）
def _w(method, entry, exit_, yen, side=1, reason="TIME"):
    return {"method": method, "side": side, "entry_time": entry, "exit_time": exit_, "entry": 58000.0, "exit": 58100.0,
            "reason": reason, "yen": yen}


WATCH = {"trades": [_w("round", "2026-12-14 09:00", "2026-12-14 15:00", 1895),
                    _w("monday", "2026-12-14 15:44", "2026-12-15 02:17", -5895, reason="SL")],
         "days": [{"date": "2026-12-16", "method": "gap", "text": "合図なし：朝の窓は −1.98％。11時までに前の日の終値まで戻らなかった"},
                  {"date": "2026-12-16", "method": "round", "text": "合図なし：9時の値段は500円の区切りから 244円離れていた"}]}


def _watch_part(txt):
    if N.WATCH_HEAD not in txt:                          # 12/23〜は全部を「今日の結果」に書く
        a = txt.index("■ 今日の結果")
        return txt[a:min(txt.index(x) for x in ("■ 今日から外した手法", "■ 負けの反省", "■ 今日の点検") if x in txt)]
    return txt[txt.index(N.WATCH_HEAD):txt.index(N.SITE_SHORT)]


def test_watch_section_lists_all_four_and_the_total():
    ts = N.parse_trades([_row("2026-12-16", "C", -130, side="buy", o="12:30")])
    txt = N.daily_text(ts, date(2026, 12, 16), [], set(), (), watch=WATCH)
    part = _watch_part(txt)
    assert txt.index("■ ここまで") < txt.index(N.WATCH_HEAD) < txt.index(N.SITE_SHORT)
    assert [x.split("（")[0] for x in part.splitlines() if x.startswith("・")] == ["・朝の窓うめ", "・週の最後の日の午後", "・500円の区切り", "・月曜の晩"]
    assert part.count("：合図なし\n") == 4                                  # 細かい数字は書かない（観察日誌にある）
    assert "始めてから：2回（勝ち1・負け1）　−4,000円" in part              # 載せ始める前の負けも合計に入れる
    assert N.WATCH_URL in part and N.WATCH_URL.endswith("/guide-nikkei-watch.html")
    assert "帳簿：1,000,000円 → 999,870円" in txt                           # A〜D の帳簿には混ぜない
    assert not N.banned_words(txt)


def test_watch_is_not_added_to_past_diaries():
    """過去の日誌は直さない（2026-12-16 オーナー）＝作り直しても 12/15 までは欄が付かない"""
    ts = N.parse_trades([_row("2026-12-14", "B", 19564, "tp", c="09:01")])
    for d in (date(2026, 12, 14), date(2026, 12, 15)):
        assert N.daily_text(ts, d, [], set(), (), watch=WATCH) == N.daily_text(ts, d, [], set(), ())
    assert N.WATCH_HEAD not in N.daily_text(ts, date(2026, 12, 16), [], set(), ())       # 記録を渡さないときも付かない


def test_watch_overnight_goes_to_the_next_business_day():
    """月曜の晩は、月曜の日誌には書かず火曜に書く（持っている途中を出さない）。月曜の夜のうちに損切りになっても火曜"""
    for out in ("2026-12-21 22:05", "2026-12-22 08:45"):
        w = {"trades": [_w("monday", "2026-12-21 15:44", out, -5900, reason="SL")], "days": []}
        mon = _watch_part(N.daily_text([], date(2026, 12, 21), [], set(), (), watch=w))
        tue = _watch_part(N.daily_text([], date(2026, 12, 22), [], set(), (), watch=w))
        assert N.WATCH_LATER in mon and "始めてから：0回" in mon and "5,900" not in mon
        assert f"：買い 12/21 15:44 → {int(out[5:7])}/{int(out[8:10])} {out[11:]}・損切り　−5,900円" in tue and "始めてから：1回（勝ち0・負け1）　−5,900円" in tue


def test_watch_missing_record_is_not_called_no_signal():
    """記録が無い日に「合図なし」と書かない"""
    part = _watch_part(N.daily_text([], date(2026, 12, 18), [], set(), (), watch={"trades": [], "days": []}))   # 外したあと＝残りは朝の窓うめと月曜の晩
    assert part.count("：" + N.WATCH_NONE) == 1 and part.count("：合図なし\n") == 1                             # 合図なしと言えるのは月曜の晩だけ
    part = _watch_part(N.daily_text([], date(2026, 12, 22), [], set(), (), watch={"trades": [], "days": []}))   # 火曜＝月曜の分の記録が無い
    assert part.count("：" + N.WATCH_NONE) == 2 and "週の最後の日の午後（14時" not in part
    part = _watch_part(N.daily_text([], date(2026, 12, 16), [], set(), (), watch={"trades": [], "days": []}))   # 外す前の水曜
    assert part.count("：" + N.WATCH_NONE) == 2 and "・週の最後の日の午後（14時に買って15時に手じまう）：合図なし" in part
    part = _watch_part(N.daily_text([], date(2026, 12, 16), [], {date(2026, 12, 17), date(2026, 12, 18)}, (), watch={"trades": [], "days": []}))
    assert part.count("：" + N.WATCH_NONE) == 3                                                                # 木金が休み＝水曜が週の最後の日
    skip = {"trades": [], "days": [{"date": "2026-12-17", "method": "gap", "text": "見送り：今月の損が −10％に届いた"}]}
    assert "：見送り（今月の損が −10％に届いた）" in _watch_part(N.daily_text([], date(2026, 12, 17), [], set(), (), watch=skip))


def test_watch_trade_on_a_quiet_day_is_not_hidden(tmp_path):
    """A〜D に取引がない日でも、観察中の手法に取引があれば題名と本文の初めで分かるようにする"""
    w = {"trades": [_w("monday", "2026-12-21 15:44", "2026-12-22 02:17", -5895, reason="SL")], "days": []}
    txt = N.daily_text([], date(2026, 12, 22), [], set(), (), watch=w)
    assert txt.startswith("【A・B・Dは取引なし】") and "A・B・D のどれにも合図がなく、この3つは" in txt and "自動売買は注文を出しませんでした" not in txt
    assert txt.index(N.WATCH_POINTER) < txt.index("■ 合図がなかった理由")
    quiet = N.daily_text([], date(2026, 12, 17), [], set(), (), watch=WATCH)
    assert quiet.startswith("【取引なし】") and N.WATCH_POINTER not in quiet


WEEK = {"trades": WATCH["trades"],
        "days": [{"date": f"2026-12-{d}", "method": m, "text": "合図なし：あ"} for d in (14, 15, 16, 17, 18) for m in ("gap", "round")
                 if (d, m) != (14, "round")] + [{"date": "2026-12-18", "method": "weekend", "text": "合図なし：あ"}]}


def test_weekly_and_monthly_have_the_watch_section():
    """週と月のまとめにも欄を足す（2026-12-16 オーナー）＝手法ごとの回数と額・合計。A〜D の帳簿には混ぜない"""
    ts = N.parse_trades([_row("2026-12-16", "C", -130, side="buy", o="12:30")])
    w = N.weekly_text(ts, date(2026, 12, 19), [], set(), (), watch=WEEK, today=date(2026, 12, 19))
    part = w[w.index(N.WATCH_HEAD):w.index(N.SITE_FULL)]
    assert w.index("■ ここまで") < w.index(N.WATCH_HEAD)
    assert "・朝の窓うめ（朝の値飛びが戻ったら、戻った向きに入る）：取引なし" in part
    assert "に近い日に入る）：1回（勝ち1・負け0）　+1,895円" in part and "火曜の朝に手じまう）：1回（勝ち0・負け1）　−5,895円" in part
    assert "今週の合計：2回（勝ち1・負け1）　−4,000円／始めてから：2回（勝ち1・負け1）　−4,000円" in part
    assert N.WATCH_URL in part and "そろっていない" not in part
    assert "帳簿：1,000,000円 → 999,870円" in w and w.startswith("【今週 −130円】")
    nxt = N.weekly_text(ts, date(2026, 12, 26), [], set(), (), watch=WEEK, today=date(2026, 12, 19))
    assert "取引 0回" in nxt and "始めてから：3回　−4,130円" in nxt and "今週の合計" not in nxt     # 12/23〜は1つの合計
    m = N.monthly_text(ts, 2026, 12, [], set(), (), watch=WEEK, today=date(2026, 12, 18))
    assert m.startswith("【12月 −4,130円】") and "月末 995,870円" in m and "今月の合計" not in m and N.WATCH_HEAD not in m
    assert not N.banned_words(w + m)
    for txt in (N.weekly_text(ts, date(2026, 12, 19), [], set()), N.monthly_text(ts, 2026, 12, [], set())):
        assert N.WATCH_HEAD not in txt                                     # 記録を渡さないときは付かない


def test_watch_summary_tells_days_without_a_record():
    """記録が無い日を「取引なし」に紛れ込ませない。まだ来ていない日は数えない"""
    days = [d for d in WEEK["days"] if d["date"] != "2026-12-17"]
    w = N.weekly_text([], date(2026, 12, 19), [], set(), (), watch={"trades": WEEK["trades"], "days": days}, today=date(2026, 12, 19))
    assert "記録がそろっていない日：12/17（朝の窓うめ）" in w                # 外した手法の日は「記録がない」に数えない
    w = N.weekly_text([], date(2026, 12, 16), [], set(), (), watch={"trades": WEEK["trades"], "days": days}, today=date(2026, 12, 16))
    assert "記録がそろっていない日" not in w


def test_all_methods_are_one_total_from_dec_23(tmp_path):
    """2026-12-23 オーナー「すべてが観察中なんですから、全部公開してください」＝題名・帳簿・画像・反省に全部の手法を入れる"""
    ts = N.parse_trades([_row("2026-12-21", "B", -18781, "sl", c="09:03")])
    w = {"trades": [_w("gapnight", "2026-12-21 15:00", "2026-12-22 09:00", -418, side=-1), _w("midweek", "2026-12-22 15:44", "2026-12-22 21:41", -6125, reason="SL")],
         "days": [{"date": "2026-12-22", "method": "gapnight", "text": "合図なし：あ"}, {"date": "2026-12-22", "method": "movenight", "text": "合図なし：あ"}, {"date": "2026-12-23", "method": "gap", "text": "合図なし：あ"}]}
    d = date(2026, 12, 23); txt = N.daily_text(ts, d, [], set(), (), watch=w)
    assert txt.startswith("【−6,125円】") and "帳簿：980,801円 → 974,676円" in txt and N.WATCH_HEAD not in txt and "取引なし】" not in txt
    assert "買い 12/22 15:44 → 12/22 21:41・損切り　−6,125円（帳簿の" in txt and "始めてから：3回　−25,324円" in txt and "A〜D の見直しまで：あと29回" in txt
    assert txt.count("：前の晩は合図なし") == 2 and "■ 書き方を変えました" in txt and "全部入れたか：はい" in txt
    q = N.daily_text(ts, date(2026, 12, 24), [], set(), [_skip("2026-12-24", "D", "見送り", "あ")], watch=w)
    assert q.startswith("【取引なし】") and "帳簿：974,676円（変わらず）" in q and "D は合図が出ましたが、決まりで見送りました" in q and "書き方を変えました" not in q
    assert N.daily_text(ts, date(2026, 12, 22), [], set(), (), watch=w).startswith("【A・B・Dは取引なし】")      # 前の日誌はそのまま
    lost = N.daily_text(ts, d, [], set(), (), watch=dict(w, days=[]))
    assert "全部入れたか：記録がまだそろっていない手法があります" in lost                                       # 記録が無いのに「はい」と書かない
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        return
    files = [os.path.basename(f) for f in N.build("daily", ts, d, str(tmp_path), [], set(), (), watch=w)]
    assert "daily-2026-12-23-1-table.png" in files and "daily-2026-12-23-2-equity.png" in files


def test_added_night_methods():
    """あとから足した3つ（OBD）＝最初の記録の次の日から欄に出す・前の晩の分を次の日に書く・業者の休みで遅れたら手じまった日に書く"""
    new = {"trades": WATCH["trades"] + [_w("gapnight", "2026-12-21 15:00", "2026-12-22 09:00", -321, side=-1), _w("midweek", "2026-12-24 15:44", "2026-12-28 08:45", 250, side=-1)],
           "days": [{"date": "2026-12-21", "method": "movenight", "text": "合図なし：あ"}, {"date": "2026-12-22", "method": "gapnight", "text": "見送り：今月の損が −10％に届いた"}]}
    p = lambda d: _watch_part(N.daily_text([], date(2026, 12, d), [], set(), (), watch=new))
    assert "大きな窓" not in p(21) and "始めてから：2回" in p(21)
    x = p(22)
    assert "次の朝9時に手じまう）：売り 12/21 15:00 → 12/22 09:00・" in x and "−321円" in x and "次の朝10時に手じまう）：合図なし" in x and "次の朝に手じまう）：合図なし" in x
    assert "次の朝9時に手じまう）：見送り（今月の損が −10％に届いた）" in p(23) and "・火曜から木曜の晩（" not in p(23)      # 12/23 から外した＝「記録がそろっていない」と書かない
    assert "+250円" not in p(25) and "売り 12/24 15:44 → 12/28 08:45・" in p(28)
    w = N.weekly_text([], date(2026, 12, 26), [], set(), (), watch=new, today=date(2026, 12, 26))
    assert "・大きな窓の逆の晩（" in w and not N.banned_words(x + w)


def test_added_methods_are_announced_once():
    """足した手法のお知らせ＝初めて欄に出る日の日誌と、その週・月のまとめだけ（休みの日は飛ばす）"""
    w = {"trades": [], "days": [{"date": "2026-12-21", "method": "movenight", "text": "合図なし：あ"}]}
    d = lambda n: date(2026, 12, n)
    new = lambda a, b, hol=(): "\n".join(N._new_block(w, d(a), d(b), hol, "今日から"))
    assert new(21, 21) == new(23, 23) == "" and "今日から載せる手法（3つ足しました）" in new(22, 22)
    assert all(N.WATCH[m][0] in new(22, 22) for m in N.ADDED) and "損切りは3つとも置きます" in new(22, 22) and "置きません" not in new(22, 22)
    assert new(21, 25) and new(1, 31) and not new(22, 22, {d(22)}) and new(23, 23, {d(22)})
    assert N._new_block({"trades": [], "days": []}, d(1), d(31), (), "今日から") == []
    assert "載せる手法" in N.daily_text([], d(22), watch=w) and "載せる手法" not in N.daily_text([], d(23), watch=w)


def test_early_morning_methods():
    """🆕 2026-12-23 OBD 追記③の夜の4つ＝手じまった日の日誌に書く・夕方より後の手じまいと土曜の朝の分は次の営業日・先に足した3つとは別にお知らせ"""
    d = lambda n: date(2027, 1, n)
    w = {"trades": [_w("lonup", "2027-01-06 04:00", "2027-01-06 09:00", 120, side=-1), _w("ndxnight", "2027-01-06 06:00", "2027-01-06 23:30", 210), _w("bothdown", "2027-01-07 05:55", "2027-01-08 08:45", -900)],
         "days": [{"date": "2027-01-06", "method": "bothdown", "text": "合図なし：あ"}, {"date": "2027-01-07", "method": "ndxnight", "text": "持っている途中：手じまったあとに書きます"},
                  {"date": "2027-01-09", "method": "londown", "text": "見送り：今月の損が −10％に届いた"}]}
    p = lambda n: _watch_part(N.daily_text([], d(n), [], set(), (), watch=w))
    assert N._watch_day(w["trades"][0], set()) == d(6) and N._watch_day(w["trades"][1], set()) == d(7) and N._watch_day(w["trades"][2], set()) == d(8)
    assert "ロンドンだけ上げた晩（" not in p(6) and "買い 1/6 06:00 → 1/6 23:30" in p(7) and "−900円" in p(8) and "−900円" not in p(7)
    assert "手じまう）：持っている途中（手じまったあとに書きます）" in _watch_part(N.daily_text([], d(7), [], set(), (), watch=dict(w, trades=w["trades"][:1])))
    assert "ロンドンだけ下げた晩（" in p(11) and "手じまう）：見送り（今月の損が −10％に届いた）" in p(11)      # 土曜の朝の分を月曜に
    new = "\n".join(N._new_block(w, d(7), d(7), (), "今日から"))
    assert "4つ足しました" in new and "3％の所" in new and "大きな窓" not in new and N._new_block(w, d(8), d(8), (), "今日から") == []
    assert not N.banned_words(new + p(7) + p(11)) and "大きな窓の逆の晩（" not in p(7)


def test_off_methods_leave_the_diary_with_the_reason():
    """2026-12-16 オーナー「デモから外す」＝12/17 から C・週の最後の日・500円の区切りは欄に出さず、外した日にわけを書く"""
    sk = [_skip("2026-12-17", "A", "合図なし", "あ"), _skip("2026-12-17", "B", "合図なし", "あ")]
    q = N.daily_text([], date(2026, 12, 17), [], set(), sk, watch=WATCH)
    assert "■ 今日から外した手法" in q and "C（昼休みのあとの値飛びに乗る）：12/17 から外しました" in q
    assert q.count("・週の最後の日の午後（") == 1 and q.count("・500円の区切り（") == 1 and "入れなかった手法：なし" in q     # 外したわけの欄だけ
    assert "始めてから：2回（勝ち1・負け1）　−4,000円（外した週の最後の日の午後・500円の区切りの分も入れています）" in q
    ts = N.parse_trades([_row("2026-12-17", "A", -4000)])
    t = N.daily_text(ts, date(2026, 12, 17), [], set(), sk, watch=WATCH)
    assert "■ 今日から外した手法" in t and t.index("■ 今日から外した手法") < t.index("■ 負けの反省")
    nxt = N.daily_text([], date(2026, 12, 18), [], set(), (), watch=WATCH)
    assert "外した手法\n" not in nxt and "今日は A・B・D のどれにも" in nxt and "C（昼休みのあとの値飛びに乗る）：12/17 から外しました" in nxt
    before = N.daily_text([], date(2026, 12, 16), [], set(), (), watch=WATCH)
    assert "外し" not in before and "A〜D のどれにも合図がなく、この4つは" in before
    w = N.weekly_text(ts, date(2026, 12, 18), [], set(), (), watch=WEEK, today=date(2026, 12, 18))
    assert "■ 今週外した手法" in w and "+1,895円（12/17 から外しました）" in w
    assert "今週外した手法" in N.weekly_text([], date(2026, 12, 23), [], set(), (), watch=WEEK, today=date(2026, 12, 23))
    assert "■ 今月外した手法" in N.monthly_text(ts, 2026, 12, [], set(), (), watch=WEEK, today=date(2026, 12, 18))
    e = N.daily_text([], date(2026, 12, 23), [], set(), (), watch=WATCH)      # 2026-12-22 夜「デモから外す」＝月曜の晩・火〜木の晩（わけは12/17 と別）
    assert "■ 今日から外した手法" in e and "・月曜の晩（" in e and "・火曜から木曜の晩（" in e and "2011〜2018年" in e and "実際にかかる費用を入れて" not in e
    m = N.monthly_text(ts, 2026, 12, [], set(), (), watch=WEEK, today=date(2026, 12, 24))
    assert m.count("わけ：") >= 2 and m.count("始めてからの成績が良かった") == 1 and not N.banned_words(e + m)
    rows = N._daily_rows([], sk, date(2026, 12, 17))
    assert any("外しました" in str(r) for r in rows) and not any("外しました" in str(r) for r in N._daily_rows([], [], date(2026, 12, 16)))
    assert not N.banned_words(q + t + nxt + w)


def test_slip_is_named_as_entry_only():
    """EA が書くずれは入るときの分だけ＝「入りと出の合計」と書かず、往復の見込み 6点と並べない"""
    ts = N.parse_trades([_row("2026-12-16", "C", -130, side="buy", o="12:30", slip="-26")])
    txt = N.daily_text(ts, date(2026, 12, 16), [], set())
    assert "入りと出の合計" not in txt and "見込み" not in txt
    assert "・入るときの値段のずれ（＋が損）：平均 -26.0点" in txt


def test_eyecatch_number_is_in_the_middle_of_the_box(tmp_path):
    """見出し画像の大きな数字は、色の四角の真ん中（上下の余白の差が四角の高さの4％まで）＝2026-12-16 オーナー"""
    try:
        import matplotlib.image as mi
        import numpy as np
    except ImportError:
        return
    for i, (big, tone, rgb) in enumerate([("−130円", "down", N.DOWN), ("+17,554円", "up", N.UP), ("取引なし", "flat", N.EYE_FLAT), ("A〜Dは取引なし", "flat", N.EYE_FLAT)]):
        p = N.eyecatch_png(str(tmp_path / f"e{i}.png"), "3日目｜12/16（水）｜デモ口座", "日経225の自動売買", big, tone, "取引1回", tail="今日の損益")
        im = mi.imread(p)[:, :, :3]
        c = np.array([int(rgb[k:k + 2], 16) / 255 for k in (1, 3, 5)])
        box = np.where((np.abs(im - c).max(axis=2) < 0.02).sum(axis=1) > 60)[0]
        top, bottom = box.min(), box.max()
        cols = np.where((np.abs(im[top + 2] - c).max(axis=1) < 0.02))[0]
        ink = np.where((im[top:bottom + 1, cols.min():cols.max() + 1].min(axis=2) > 0.9).sum(axis=1) > 14)[0]     # コンマのしっぽは数えない
        above, below = ink.min(), (bottom - top) - ink.max()
        assert abs(above - below) <= 0.04 * (bottom - top), f"{big}: 上 {above}px・下 {below}px"


def test_weekly_and_monthly_text():
    ts = N.sample_trades()
    ev, hol = BOJ, set()
    w = N.weekly_text(ts, date(2026, 12, 19), ev, hol)
    assert w.splitlines()[0].startswith("【今週 ") and "】日経225の自動売買 第1週のまとめ（12/14〜12/18）｜" in w.splitlines()[0]
    assert "口座：デモ口座" in w
    assert "■ 今週の負けの分析" in w and "（これからの売買の予定は書きません）" in w
    assert "月末の手法D" not in w and N.FULL_DISCLAIMER in w
    m = N.monthly_text(ts, 2026, 12, ev, hol)
    assert m.splitlines()[0].startswith("【12月 ") and "】日経225の自動売買 2026年12月のまとめ（" in m.splitlines()[0]
    assert "口座：デモ口座" in m
    assert "※回数が少ないうちの勝率は偶然で大きく動き" in m and "■ 改善候補をどうするか" in m
    assert N.SITE_FULL in w and N.SITE_FULL in m and w.index(N.SITE_FULL) < w.index(N.FULL_DISCLAIMER)
    assert not N.banned_words(w + m)


def test_real_account_switch():
    """本番口座に移ったら、口座の行・おことわり・帳簿の始まりが切り替わる（終わったら戻す）"""
    try:
        N.set_account("real", 300_000, date(2027, 1, 5))
        ts = N.parse_trades([_row("2027-01-05", "A", -4000)])
        txt = N.daily_text(ts, date(2027, 1, 5), (), set())
        assert "口座：本番口座" in txt and "デモ" not in txt
        assert "帳簿：300,000円 → 296,000円" in txt
        assert "本番口座の結果で、税金は含みません" in txt and N.SHORT_DISCLAIMER in txt
        assert N.equity_by_day(ts, [date(2027, 1, 5)]) == [(date(2027, 1, 5), 296_000)]
        assert not N.banned_words(N.FULL_DISCLAIMER + N.SHORT_DISCLAIMER)
        for bad in [("paper", 1), ("real", 0)]:
            try:
                N.set_account(*bad)
            except ValueError:
                pass
            else:
                raise AssertionError(f"通ってしまった: {bad}")
    finally:
        N.set_account()
    assert N.ACCOUNT == "demo" and N.START_LEDGER == 1_000_000 and "デモ口座" in N.SHORT_DISCLAIMER


def test_versions_listed_when_rules_change():
    ts = N.parse_trades([_row("2026-12-15", "A", 1000), _row("2026-12-16", "A", -2000, ver="v2")])
    assert "■ 版ごとの成績" in N.monthly_text(ts, 2026, 12)


def test_banned_words_stop_output():
    assert N.banned_words("不労所得で爆益") == ["不労所得", "爆益"]
    try:
        N.assert_clean("毎月稼げる")
    except ValueError as e:
        assert "稼げ" in str(e)
    else:
        raise AssertionError("止まらなかった")
    assert not N.banned_words(N.FULL_DISCLAIMER + N.SHORT_DISCLAIMER)


def test_bad_rows_are_refused():
    for bad in ({"method": "E"}, {"exit_reason": "win"}, {"side": "long"}):
        r = _row("2026-12-15", "A", 100)
        r.update(bad)
        try:
            N.parse_trades([r])
        except ValueError as e:
            assert "2 行目" in str(e)
        else:
            raise AssertionError(f"通ってしまった: {bad}")


def test_sample_writes_text_and_images(tmp_path):
    files = N.run_sample(str(tmp_path), os.path.join(ROOT, "economic-events.json"))
    txts = [f for f in files if f.endswith(".txt")]
    assert len(txts) == 3
    for p in txts:
        with open(p, encoding="utf-8") as f:
            assert f.read().startswith("【見本：架空の数字です")
    try:
        import matplotlib  # noqa: F401
    except ImportError:
        return
    pngs = [f for f in files if f.endswith(".png")]
    assert len(pngs) == 12 and all(os.path.getsize(p) > 10_000 for p in pngs)
    assert sum(p.endswith("-0-eyecatch.png") for p in pngs) == 3       # 日・週・月の見出し画像


def test_watch_dividend_day_starts_on_its_own_day():
    """🆕 2026-12-23 OBD 追記④＝配当の日はその日の日誌に書く・お知らせも同じ日・ほかの日は「合図なし」（記録なしと書かない）"""
    w = {"trades": [_w("dividend", "2027-03-29 09:00", "2027-03-29 15:30", 88)], "days": []}
    p = lambda n: _watch_part(N.daily_text([], date(2027, 3, n), [], set(), (), watch=w))
    assert "配当の日（" not in p(26) and "買い 09:00 → 15:30" in p(29) and "+88円" in p(29) and "配当の日（" in p(30)
    assert "手じまう）：合図なし" in p(30)
    assert "今日から載せる手法（1つ足しました）" in N.daily_text([], date(2027, 3, 29), [], set(), (), watch=w)
    assert "今日から載せる手法" not in N.daily_text([], date(2027, 3, 30), [], set(), (), watch=w)


def test_watch_month_end_is_written_on_the_day_it_closes():
    """🆕 2026-12-24 OBD 追記⑤＝月末のS&P500は手じまった日に書く・持っている間は「持っている途中」・ほかの日は「合図なし」"""
    hold = {"trades": [_w("dividend", "2027-01-15 09:00", "2027-01-15 15:30", 1)], "days": [{"date": "2027-01-29", "method": "monthend", "text": "持っている途中：時間が来たら手じまう"}]}
    done = {"trades": [_w("monthend", "2027-01-29 05:55", "2027-02-04 05:55", 450)], "days": []}
    p = lambda d, w: _watch_part(N.daily_text([], d, [], set(), (), watch=w))      # noqa: E731
    line = lambda s: [x for x in s.splitlines() if "月末のS&P500（" in x]      # noqa: E731
    assert not line(p(date(2027, 1, 28), hold))
    assert "持っている途中" in line(p(date(2027, 1, 29), hold))[0] and "持っている途中" in line(p(date(2027, 2, 2), hold))[0]
    assert "+450円" in p(date(2027, 2, 4), done) and "合図なし" in line(p(date(2027, 2, 5), done))[0]



def test_watch_noise_is_written_on_the_morning_after():
    """🆕 2026-12-24 OBD 追記⑥＝夜中の前と後の取引を、引けた朝の日誌にまとめて書く・お知らせもその日・取引の無い日は「合図なし」"""
    w = {"trades": [_w("noise", "2027-01-05 23:30", "2027-01-05 23:58", -30), _w("noise", "2027-01-06 01:00", "2027-01-06 06:00", 120)], "days": [{"date": "2027-01-07", "method": "noise", "text": "合図なし：動きは普段のぶれの中だった"}]}
    p = lambda n: _watch_part(N.daily_text([], date(2027, 1, n), [], set(), (), watch=w))      # noqa: E731
    line = lambda s: [x for x in s.splitlines() if "ナスダックの日中のぶれ（" in x]      # noqa: E731
    assert not line(p(5)) and "−30円" in line(p(6))[0] and "+120円" in line(p(6))[0] and "合図なし" in line(p(7))[0]
    assert "今日から載せる手法（1つ足しました）" in N.daily_text([], date(2027, 1, 6), [], set(), (), watch=w) and "今日から載せる手法" not in N.daily_text([], date(2027, 1, 7), [], set(), (), watch=w)


if __name__ == "__main__":
    # pytest の形（tmp_path を使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    import pytest
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
