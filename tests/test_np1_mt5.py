# -*- coding: utf-8 -*-
"""NP1-MT5（np1_mt5.py）のテスト。2026-12-11 新設。値も CSV も作り物。

確かめること＝①登録の文に道具の指紋 ②暦：前の3つの東証の日・B の合図（ダウかナスダックが +1％より大きい・ちょうどは入らない）・
月末月初（月の最後から6日目に買い・翌月2日目に売る＝NP1 の D と同じ日）③check は回数だけ（NP1 の年ごとの回数と並べる）
④run：約定の差＋(スワップ＋手数料)÷1点あたりの金額＝費用後の点・口座の回し方は NP1 の関数のまま・1回だけ ⑤CSV の列と日のずれで止まる。

実行:  python tests/test_np1_mt5.py
"""
import contextlib
import datetime as dt
import io
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_portfolio_lab as P  # noqa: E402
import np1_mt5 as M  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402


def test_prereg_has_the_fingerprint():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = text.split("## NP1 日経225")[1].split("\n## ")[0]
    assert "追記①" in sec and M.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert M.CODE_FILES[0] == "np1_mt5.py" and M.CODE_FILES[1:] == P.CODE_FILES and M.B_THR == 0.01
    for w in ("NP1PortfolioEA.mq5", "BigBoss", "実際のティック", "数えるだけ", "1回だけ", "日本時間", "ニューヨーク時間＋7時間", "np1_calendar.csv"):
        assert w in sec, w


def test_calendar_rows():
    days = T.weekdays(dt.date(2021, 1, 4), 45)
    ny = {"DJI": [(days[0] - dt.timedelta(days=3), 30000.0), (days[0] - dt.timedelta(days=1), 30300.0001),   # +1.0000003％
                  (days[1] - dt.timedelta(days=1), 30603.0)],                                              # +1％にわずかに届かない
          "IXIC": [(days[0] - dt.timedelta(days=3), 13000.0), (days[0] - dt.timedelta(days=1), 13000.0), (days[1] - dt.timedelta(days=1), 12000.0)]}
    rows = M.calendar_rows(days, ny)
    assert [r["date"] for r in rows] == [d.isoformat() for d in days]
    assert rows[0]["prev1"] == "" and rows[3]["prev1"] == days[2].isoformat() and rows[3]["prev3"] == days[0].isoformat()
    assert rows[1]["prev1"] == days[0].isoformat() and rows[1]["prev2"] == "" and rows[2]["prev2"] == days[0].isoformat()
    assert rows[3]["prev2"] == days[1].isoformat() and rows[2]["prev3"] == "" and rows[0]["ixic"] == "0.000000"
    assert rows[0]["b_sig"] == 1 and rows[1]["b_sig"] == 0 and rows[0]["dji"].startswith("0.0100")
    assert rows[10]["dji"] == "" and rows[10]["b_sig"] == 0                                    # 5日より古い値は使わない
    buy, sell = M.tom_days(days)
    ref, _ = P.tom_trades(T.fake_bars(days, seed=1), list(range(len(days))), days)
    assert sorted(buy) == sorted(days[t["di0"]] for t in ref) and sorted(sell) == sorted(days[t["di1"]] for t in ref)
    jan = [d for d in days if d.month == 1]
    assert rows[days.index(jan[-6])]["tom_buy"] == 1 and sum(r["tom_buy"] for r in rows) == len(buy) == 2
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "cal.csv")
        keep = (M.N.tse_days, M.E.fetch_ny)
        M.N.tse_days, M.E.fetch_ny = (lambda: days), (lambda: ny)
        try:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                assert M.main(["calendar", "--out", p]) == 0
        finally:
            M.N.tse_days, M.E.fetch_ny = keep
        assert buf.getvalue().strip() == (f"東証の日 45（2021-01-04〜{days[-1]}）・B の合図 1・月末月初 買い 2・売り 2・指紋 {M.code_sha()[:12]}")
        assert M.read_csv(p, M.CAL_COLS) == [{k: str(v) for k, v in r.items()} for r in rows]
        back = M.read_csv(p, M.CAL_COLS)
        assert len(back) == len(rows) and back[0]["b_sig"] == "1" and open(p, encoding="utf-8").readline().strip() == ",".join(M.CAL_COLS)


def test_tom_days_edges():
    d = dt.date
    jan6 = [d(2021, 1, k) for k in (4, 5, 6, 7, 8, 12)]
    assert M.tom_days(jan6 + [d(2021, 2, 1), d(2021, 2, 2)]) == ({d(2021, 1, 4)}, {d(2021, 2, 2)})   # ちょうど6日と2日
    assert M.tom_days(jan6[1:] + [d(2021, 2, 1), d(2021, 2, 2)]) == (set(), set())                 # 5日しかない
    assert M.tom_days(jan6 + [d(2021, 2, 1)]) == (set(), set())                                     # 翌月が1日
    assert M.tom_days(jan6 + [d(2021, 3, 1), d(2021, 3, 2)]) == (set(), set())                     # 月が飛んだ
    dec = [d(2021, 12, k) for k in (20, 21, 22, 23, 24, 27, 28)]
    assert M.tom_days(dec + [d(2022, 1, 4), d(2022, 1, 5), d(2022, 1, 6)]) == ({d(2021, 12, 21)}, {d(2022, 1, 5)})   # 年をまたぐ


def test_check_counts_only():
    sig = [{"date": "2025-01-06", "strategy": "A"}, {"date": "2025-02-03", "strategy": "A"}, {"date": "2026-03-02", "strategy": "D"}]
    np1 = {"trade_counts": {"per_year": {"A": {"2025": 24, "2026": 14}, "B": {"2025": 53}}}}
    cc = M.check_counts(sig, np1)
    assert cc["A"]["2025"] == {"mt5": 2, "np1": 24} and cc["A"]["2026"] == {"mt5": 0, "np1": 14} and cc["D"]["2026"]["mt5"] == 1
    assert cc["C"]["2025"] == {"mt5": 0, "np1": None}
    text = M.render_check(cc)
    assert "2（NP1 24）" in text and "円" not in text and "- 東証" not in text
    days = [{"date": d, "open0900": "1", "am1129": "1", "close1459": "1", "spread0900": "5", "minutes": m}
            for d, m in (("2025-01-07", "360"), ("2025-01-06", "352"), ("2025-01-08", "353"))]
    note = M.day_note(days)
    assert note == "東証の日 3（2025-01-06〜2025-01-08）・欠けた分が 7 を超えた日 1（2025-01-06）" and M.MIN_OK == 353
    many = [dict(days[0], date=(dt.date(2025, 2, 3) + dt.timedelta(days=k)).isoformat(), minutes="0") for k in range(11)]
    assert M.day_note(many).endswith("・2025-02-12 ほか）") and "ほか" not in M.day_note(many[:10])
    assert f"- {note}" in M.render_check(cc, note)
    assert M.file_sha(None) == "—"
    with tempfile.TemporaryDirectory() as tmp:
        ps, pd_ = os.path.join(tmp, "s.csv"), os.path.join(tmp, "d.csv")
        M.write_csv(sig, ("date", "strategy"), ps)
        M.write_csv(days, M.DAY_COLS, pd_)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            assert M.main(["check", "--signals", ps, "--days", pd_]) == 0
        assert f"- {note}（EA の指紋 `—`・道具 `{M.code_sha()[:12]}`）" in buf.getvalue()
        ea = os.path.join(tmp, "ea.mq5")
        open(ea, "wb").write(b"int x;\r\nint y;\n")
        assert M.file_sha(ea) == __import__("hashlib").sha256(b"int x;\nint y;\n").hexdigest()[:12]
    try:
        M.check_counts([{"date": "2025-01-06", "strategy": "Z"}], np1)
        raise AssertionError("知らない手法を数えた")
    except SystemExit:
        pass


def _write(path, cols, rows):
    M.write_csv(rows, cols, path)


def test_run_uses_the_np1_book_and_runs_once():
    dates = [dt.date(2024, 12, 27), dt.date(2024, 12, 30), dt.date(2025, 1, 6), dt.date(2025, 1, 7)]
    days = [{"date": d.isoformat(), "open0900": "40000", "am1129": "40000", "close1459": c, "spread0900": "7", "minutes": m}
            for d, c, m in zip(dates, ("40000", "40100", "40300", "40200"), ("360", "360", "300", "360"))]
    trades = [
        {"strategy": "A", "date": "2024-12-27", "entry_time": "2024-12-27 09:00:01", "exit_time": "2024-12-27 15:00:00", "side": "-1",
         "volume": "1", "entry_price": "40000", "exit_price": "39950", "money_per_point": "100", "swap": "0", "commission": "-100", "reason": "TIME"},
        {"strategy": "D", "date": "2024-12-30", "entry_time": "2024-12-30 15:00:00", "exit_time": "2025-01-07 15:00:00", "side": "1",
         "volume": "1", "entry_price": "40100", "exit_price": "40200", "money_per_point": "100", "swap": "-500", "commission": "0", "reason": "TIME"},
        {"strategy": "B", "date": "2025-01-06", "entry_time": "2025-01-06 09:00:01", "exit_time": "2025-01-06 09:30:00", "side": "-1",
         "volume": "1", "entry_price": "40000", "exit_price": "40100", "money_per_point": "100", "swap": "0", "commission": "0", "reason": "SL"}]
    with tempfile.TemporaryDirectory() as tmp:
        pd_, pt, out = os.path.join(tmp, "d.csv"), os.path.join(tmp, "t.csv"), os.path.join(tmp, "r.md")
        _write(pd_, M.DAY_COLS, days)
        _write(pt, M.TRADE_COLS, trades)
        ds, closes, minutes = M.load_days(M.read_csv(pd_, M.DAY_COLS))
        assert minutes == [360, 360, 300, 360] and closes[2] == 40300.0
        book = M.to_book(M.read_csv(pt, M.TRADE_COLS), ds)
        assert [t["s"] for t in book] == ["A", "D", "B"] and [t["p"] for t in book] == [49.0, 95.0, -100.0]
        assert book[1]["di0"] == 1 and book[1]["di1"] == 3 and book[1]["days"] == 8 and book[2]["kind"] == 1
        assert [t["kind"] for t in book] == [2, 2, 1] and [t["gross"] for t in book] == [50.0, 100.0, -100.0]
        more = [dict(trades[2], reason="TP", exit_price="39900", swap="", commission=""), dict(trades[2], reason="END")]
        assert [(t["kind"], t["p"]) for t in M.to_book(more, ds)] == [(0, 100.0), (2, -100.0)]
        usd = dict(trades[0], money_per_point="0.5", commission="-0.25")                      # ドルの口座・小さい枚数でも数える
        assert M.to_book([usd], ds)[0]["p"] == 49.5
        for bad in (dict(trades[2], money_per_point="0"), dict(trades[2], side="2"), dict(trades[2], strategy="C2")):
            try:
                M.to_book([bad], ds)
                raise AssertionError(f"おかしな行を数えた：{bad}")
            except SystemExit:
                pass
        res = M.summarize(book, ds, closes, minutes)
        assert res["thin"] == {"days": 1, "trades": 1} and "thin" not in M.summarize(book, ds, closes)
        assert M.summarize(book, ds, closes, [360, 360, 353, 352])["thin"] == {"days": 1, "trades": 0}
        b = res["books"]["mini1"]
        assert b["final"] == 1_000_000 + 4_900 + 9_500 - 10_000 and b["per_strat"] == {"A": 4_900, "B": -10_000, "C": 0, "D": 9_500}
        eq, _, _, _ = P.run_book(book, closes, ("fixed", 100, 1), 0.0, 0.0)
        assert eq[2] == 1_004_900 + 20_000 - 10_000                                          # D の評価は 14:59 の終値
        assert res["costs"]["A"] == {"n": 1, "gross": 50.0, "net": 49.0} and res["strategies"]["A"]["all"]["n"] == 1
        np1 = {"result": {"strategies": {"A": {"all": {"n": 142, "yen": 77.8}, "2025〜2026": {"yen": 121.4}}}}}
        text = M.render_run(res, ds, np1, M.code_sha())
        assert "点検の指紋 `—`（result_audit の関門を通った・warning：なし）" in text
        aud = {"fingerprint": "abcdef0123456789", "findings": [{"check": "A6", "level": "warning"}, {"check": "A5", "level": "flag"}]}
        assert "点検の指紋 `abcdef012345`（result_audit の関門を通った・warning：A6）" in M.render_run(res, ds, np1, M.code_sha(), "—", aud)
        assert "**1,004,400円**" in text and "| +4,900円 | 142 | +77.8 | +121.4 |" in text and "投資助言ではありません" in text
        assert "ティックの欠けた分が 7 を超えた日 1・その日に入った取引 1" in text and "（2024-12-27〜2025-01-07・読むだけ）" in text
        assert f"道具の指紋 `{M.code_sha()[:12]}`／EA の指紋 `—`／東証の日 4" in text and "| 10,500円（1.0%） | 2025-01-06→2025-01-07 | 3 |" in text
        assert "| A 3日続けて上げた翌朝に売り（NR6） | 1 | 100% | +49.0 | +50.0 | — | +4,900円 |" in text and "| 2025 | -500円 | 1,004,400円 |" in text and "| C 昼休みの窓と同じ向きに後場（R10F F1） | 0 | — | — | — | — | — | — | — | — |" in text
        rows = M.audit_rows(book, ds)
        assert rows[0] == {"study": "NP1-MT5", "market": "index", "symbol": "JPN225-A", "side": -1, "signal_time": "2024-12-27T09:00:01+09:00",
                           "entry_time": "2024-12-27T09:00:01+09:00", "exit_time": "2024-12-27T15:00:00+09:00", "entry_price": 40000.0,
                           "exit_price": 39950.0, "unit": "pct", "gross": 0.125, "cost": 0.0025, "net": 0.1225, "exit_reason": "END",
                           "period": "2022〜2024", "stop_price": 40200.0, "r": round(49 / 200, 4)}
        assert rows[1]["cost"] == 0.012469 and "stop_price" not in rows[1] and rows[2]["exit_reason"] == "SL" and rows[2]["period"] == "2025〜2026"
        assert rows[2]["stop_price"] == 40100.0 and rows[2]["r"] == -1.0
        credit = M.audit_rows(M.to_book([dict(trades[1], swap="300")], ds), ds)[0]                    # 受け取ったスワップは約定の差へ
        assert credit["cost"] == 0.0 and credit["gross"] == round(103 / 40100 * 100, 6) == credit["net"]
        assert M._iso("2025.01.06 09:00:01") == "2025-01-06T09:00:01+09:00"
        edge = [dt.date(2024, 12, 31), dt.date(2025, 1, 1)]                                     # 期間の境目＝2025-01-01 から後半
        assert [r["period"] for r in M.audit_rows([dict(book[0], di0=0), dict(book[0], di0=1)], edge)] == ["2022〜2024", "2025〜2026"]
        open(os.path.join(tmp, "ea.mq5"), "w").write("// EA")
        late = os.path.join(tmp, "late.csv")
        _write(late, M.TRADE_COLS, [dict(trades[0], exit_time="2024-12-27 08:00:00")])            # 出た時刻が入る前＝点検で止まる
        try:
            M.main(["run", "--trades", late, "--days", pd_, "--out", out], root=tmp)
            raise AssertionError("点検で止まらなかった")
        except SystemExit as e:
            assert "結果は書いていない" in str(e) and not os.path.exists(out)
        try:
            M.main(["run", "--trades", pt, "--days", pd_, "--out", out], root=tmp)                # 欠けた日 1／4＝25％＞2％（A10）
            raise AssertionError("欠けた日が多いのに書いた")
        except SystemExit as e:
            assert "A10" in str(e) and not os.path.exists(out)
        _write(pd_, M.DAY_COLS, [dict(r, minutes="360") for r in days])
        assert M.main(["run", "--trades", pt, "--days", pd_, "--out", out, "--ea", os.path.join(tmp, "ea.mq5")], root=tmp) == 0 and os.path.exists(out)
        audits = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))["NP1-MT5"]
        assert audits["passed"] is True and audits["n_rows"] == 3
        saved = json.load(open(os.path.splitext(out)[0] + ".json", encoding="utf-8"))
        assert saved["days"] == ["2024-12-27", "2025-01-07", 4] and saved["ea_sha"] == M.file_sha(os.path.join(tmp, "ea.mq5"))
        assert f"EA の指紋 `{saved['ea_sha']}`" in open(out, encoding="utf-8").read() and saved["result"]["books"]["mini1"]["final"] == 1_004_400
        assert saved["audit_fingerprint"] == audits["fingerprint"][:12] and f"点検の指紋 `{saved['audit_fingerprint']}`" in open(out, encoding="utf-8").read()
        try:
            M.main(["run", "--trades", pt, "--days", pd_, "--out", out], root=tmp)
            raise AssertionError("2回数えた")
        except SystemExit:
            pass
        _write(pt, M.TRADE_COLS, [dict(trades[0], exit_time="2024-12-28 15:00:00")])         # 出る日が東証の日に無い
        try:
            M.to_book(M.read_csv(pt, M.TRADE_COLS), ds)
            raise AssertionError("日のずれを数えた")
        except SystemExit:
            pass
        _write(pd_, ("date", "close1459"), [{"date": "2025-01-06", "close1459": "1"}])
        try:
            M.read_csv(pd_, M.DAY_COLS)
            raise AssertionError("列が足りないのに読んだ")
        except SystemExit:
            pass


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"✅ {name}")
            except AssertionError as e:
                fails += 1
                print(f"❌ {name}: {e}")
    sys.exit(1 if fails else 0)
