# -*- coding: utf-8 -*-
"""NR8-MT5（nr8_mt5.py）のテスト。2026-12-12 新設。値も CSV も作り物（NR8 の取引の表だけは本物を読む）。

確かめること＝①登録の文に道具の指紋 ②NR8 の取引の表（腕ごとの回数・期間・出口の幅と出たわけが合う）③暦：前の東証の日・週の最後の東証の日
④check：腕・年ごとの回数と、同じ日・同じ向き・±1分の一致／止める条件（A2 は2回以上・ほかは25％・一致70％・欠けた日2％・14:31 より後）
⑤run：数えるだけの回と同じ取引か・費用後の点・デモに足すかの決まり・点検の関門・1回だけ。

実行:  python tests/test_nr8_mt5.py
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
os.chdir(ROOT)
import nikkei_nr8_forward as F  # noqa: E402
import nr8_mt5 as M  # noqa: E402


def _days(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


DAYS = _days(dt.date(2025, 1, 6), 40) + _days(dt.date(2026, 1, 5), 40)
HM = {"A1": "09:15", "A2": "14:00", "A3": "09:00", "A4": "12:30", "A5": "10:12"}


def _ref():
    rows = []
    for i, d in enumerate(DAYS):
        for a in ("A1", "A2", "A3", "A4", "A5"):
            if a == "A2" and d.weekday() != 4:
                continue
            if a in ("A1", "A4") and i % 3:
                continue
            if a == "A3" and d.weekday() > 2:
                continue
            rows.append({"date": d.isoformat(), "arm": a, "rule": M.ARM[a][0], "exit": M.ARM[a][1], "entry_time": HM[a],
                         "side": str(1 if i % 2 else -1), "entry_price": "40000", "exit_bar": "14:59", "reason": "TIME",
                         "gross_points": "30"})
    return rows


def _sig(ref):
    return [{"strategy": r["arm"], "date": r["date"], "entry_time": f"{r['date']} {r['entry_time']}:04", "side": r["side"]} for r in ref]


def _dayrows(minutes=None):
    minutes = minutes or {}
    return [{"date": d.isoformat(), "open0900": "40020", "am1129": "40000", "close1459": "40100",
             "spread0900": "12" if d.year == 2025 else "16", "minutes": str(minutes.get(d, 360))} for d in DAYS]


def _write(path, cols, rows):
    M.write_csv(rows, cols, path)


def test_prereg_has_the_fingerprint():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = text.split("## NR8-MT5 ")[1].split("\n## ")[0]
    assert M.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert M.CODE_FILES[:2] == ("nr8_mt5.py", "nr8-mt5-reference.csv") and M.CODE_FILES[2:] == F.CODE_FILES
    for w in ("NR8EntryEA.mq5", "BigBoss", "実際のティック", "数えるだけ", "1回だけ", "日本時間", "nr8_calendar.csv", "70％", "25％",
              "2回以上", "観察の腕", "NR8F", "オーナー"):
        assert w in sec, w


def test_reference_table_matches_nr8_exits():
    ref = M.load_ref(M.read_csv(M.REF))
    n = {a: {y: sum(1 for x in ref if x["arm"] == a and x["date"].year == y) for y in (2025, 2026)} for a in M.ARM}
    assert n == {"A1": {2025: 38, 2026: 46}, "A2": {2025: 50, 2026: 46}, "A3": {2025: 93, 2026: 135},
                 "A4": {2025: 90, 2026: 115}, "A5": {2025: 107, 2026: 175}}
    assert min(x["date"] for x in ref) == dt.date(2025, 1, 6) and max(x["date"] for x in ref) == dt.date(2026, 11, 30)
    assert all(x["m"] == 0 for x in ref if x["arm"] == "A3") and all(x["m"] == 210 for x in ref if x["arm"] == "A4")
    assert sum(x["m"] == 300 for x in ref if x["arm"] == "A2") == 95 and all(x["side"] == 1 for x in ref if x["arm"] == "A2")
    assert all(x["m"] <= M.LAST_MIN for x in ref)
    tp = {e[0]: e[1] for e in M.E.EXITS}
    for x in ref:                                                   # 出口の幅：利確はちょうど・損切りは幅か、窓で飛べばもっと悪い
        ex = M.ARM[x["arm"]][1]
        if x["reason"] == "TP":
            assert abs(x["gross"] - x["e"] * tp[ex]) < 0.11, x
        elif x["reason"] == "SL":
            assert x["gross"] <= -x["e"] * M.SL_OF[ex] + 0.11, x
        assert x["reason"] in ("TP", "SL", "TIME") and (ex != "E0" or x["reason"] == "TIME") and (ex != "E5" or x["reason"] != "TP")


def test_calendar_and_minutes():
    tse = [dt.date(2025, 4, 28), dt.date(2025, 4, 30), dt.date(2025, 5, 1), dt.date(2025, 5, 2), dt.date(2025, 5, 7),
           dt.date(2025, 5, 8), dt.date(2025, 5, 9), dt.date(2025, 5, 12)]
    rows = M.calendar_rows(set(tse))
    assert [r["prev1"] for r in rows[:3]] == ["", "2025-04-28", "2025-04-30"]
    assert [r["week_last"] for r in rows] == [0, 0, 0, 1, 0, 0, 1, 0]          # 最後の日は分からない＝0（NR8 と同じ）
    assert M._minute("09:00") == 0 and M._minute("2025-01-06 14:30:59") == 330 and M._minute("2025.01.06 12:30:00") == 210


def test_check_counts_agreement_and_stops():
    ref = _ref()
    sig = _sig(ref)
    ck = M.check_all(sig, _dayrows(), ref)
    assert ck["stops"] == {"arm": {a: [] for a in M.ARM}, "global": []}
    assert all(v["agree"] == 1.0 and v["agree_day"] == 1.0 for v in ck["match"].values())
    assert ck["counts"]["A2"] == {"2025": {"mt5": 8, "ref": 8}, "2026": {"mt5": 8, "ref": 8}}
    assert ck["level"]["median"] == 20.0 and ck["level"]["n"] == sum(1 for r in ref if r["arm"] == "A3")
    assert ck["days"]["spread"] == {"2025": 12.0, "2026": 16.0} and ck["days"]["n"] == 80
    text = M.render_check(ck, "メモ")
    assert "**止める条件**：どれも当たらない" in text and "| A2 | FFL-E0 | 8（8） | 8（8） | 16／16＝100％ | 100％ | なし |" in text
    assert "中央値 +20.0点（+0.050％）" in text and "2025年 12.0・2026年 16.0" in text

    a2 = [i for i, s in enumerate(sig) if s["strategy"] == "A2" and s["date"] < "2026"]
    one = [s for i, s in enumerate(sig) if i != a2[0]]
    two = [s for i, s in enumerate(sig) if i not in a2[:2]]
    assert M.check_all(one, _dayrows(), ref)["stops"]["arm"]["A2"] == []          # 1回の違いは止めない
    assert "2回以上" in M.check_all(two, _dayrows(), ref)["stops"]["arm"]["A2"][0]

    late3 = [dict(s, entry_time=s["entry_time"].replace("09:00:", "09:02:")) if s["strategy"] == "A3" else s for s in sig]
    ck3 = M.check_all(late3, _dayrows(), ref)
    assert ck3["match"]["A3"]["agree"] == 0.0 and ck3["match"]["A3"]["agree_day"] == 1.0 and "70％" in ck3["stops"]["arm"]["A3"][0]
    near = [dict(s, entry_time=s["entry_time"].replace("09:00:", "09:01:")) if s["strategy"] == "A3" else s for s in sig]
    assert M.check_all(near, _dayrows(), ref)["match"]["A3"]["agree"] == 1.0                            # ±1分は同じ
    flip = [dict(s, side=str(-int(s["side"]))) if s["strategy"] == "A1" else s for s in sig]
    assert M.check_all(flip, _dayrows(), ref)["match"]["A1"]["agree_day"] == 0.0

    a5 = [i for i, s in enumerate(sig) if s["strategy"] == "A5" and s["date"] >= "2026"]
    cut = set(a5[:int(len(a5) * 0.3)])
    ck5 = M.check_all([s for i, s in enumerate(sig) if i not in cut], _dayrows(), ref)
    assert any("25％" in w for w in ck5["stops"]["arm"]["A5"]) and ck5["stops"]["global"] == []

    assert M.check_all(sig, _dayrows({DAYS[0]: 340}), ref)["stops"]["global"] == []                      # 1／80＝1.25％
    assert "2％" in M.check_all(sig, _dayrows({DAYS[0]: 340, DAYS[1]: 352}), ref)["stops"]["global"][0]   # 2／80＝2.5％
    late = sig + [{"strategy": "A5", "date": DAYS[5].isoformat(), "entry_time": f"{DAYS[5]} 14:31:00", "side": "1"}]
    late = [s for s in late if not (s["strategy"] == "A5" and s["date"] == DAYS[5].isoformat() and s["entry_time"].endswith(":04"))]
    assert "14:31" in M.check_all(late, _dayrows(), ref)["stops"]["global"][0]
    out = sig + [{"strategy": "A3", "date": "2025-01-03", "entry_time": "2025-01-03 09:00:00", "side": "1"}]
    ck_o = M.check_all(out, _dayrows(), ref)
    assert ck_o["outside"] == 1 and ck_o["stops"]["arm"]["A3"] == []
    gone = M.check_all(sig, [r for r in _dayrows() if r["date"] != DAYS[0].isoformat()], ref)
    assert any("nr8_days.csv に無い日" in w for w in gone["stops"]["global"])
    for bad in (sig + [sig[0]], [dict(sig[0], entry_time="2025-01-07 09:15:00")] + sig[1:], [dict(sig[0], side="0")] + sig[1:],
                [dict(sig[0], strategy="A6")] + sig[1:]):
        try:
            M.check_all(bad, _dayrows(), ref)
            raise AssertionError("おかしな合図を数えた")
        except SystemExit:
            pass


def _trades(sig, price=None):
    price = price or {}
    out = []
    for s in sig:
        side = int(s["side"])
        g = price.get(s["strategy"], 40.0)
        out.append({"strategy": s["strategy"], "date": s["date"], "entry_time": s["entry_time"], "exit_time": f"{s['date']} 15:00:00",
                    "side": s["side"], "volume": "1", "entry_price": "40000", "exit_price": str(40000 + side * g),
                    "money_per_point": "100", "swap": "0", "commission": "-50", "reason": "TIME"})
    return out


def test_run_compares_and_runs_once():
    ref = _ref()
    sig = [dict(s, entry_time=s["entry_time"].replace("09:00:", "09:02:")) if s["strategy"] == "A3" else s for s in _sig(ref)]
    with tempfile.TemporaryDirectory() as tmp:
        pr, ps, pt, pd_, out = (os.path.join(tmp, n) for n in ("ref.csv", "s.csv", "t.csv", "d.csv", "r.md"))
        _write(pr, tuple(ref[0].keys()), ref)
        _write(ps, M.SIG_COLS, sig)
        _write(pd_, M.DAY_COLS, _dayrows())
        _write(pt, M.TRADE_COLS, _trades(sig, {"A4": -10.0}))
        trades = M.to_trades(M.read_csv(pt, M.TRADE_COLS))
        assert trades[0]["p"] == 39.5 and trades[0]["fee"] == -0.5 and trades[0]["gross"] == 40.0
        open(os.path.join(tmp, "ea.mq5"), "w").write("// EA")
        with contextlib.redirect_stdout(io.StringIO()):
            assert M.main(["check", "--signals", ps, "--days", pd_], ref_path=pr) == 0
            miss = os.path.join(tmp, "t2.csv")
            _write(miss, M.TRADE_COLS, _trades(sig)[1:])
            try:
                M.main(["run", "--signals", ps, "--trades", miss, "--days", pd_, "--out", out], root=tmp, ref_path=pr)
                raise AssertionError("合図と違う取引で書いた")
            except SystemExit as e:
                assert "売買の回の取引" in str(e) and not os.path.exists(out)
            thin = os.path.join(tmp, "d2.csv")
            _write(thin, M.DAY_COLS, _dayrows({DAYS[0]: 300, DAYS[1]: 300}))
            try:
                M.main(["run", "--signals", ps, "--trades", pt, "--days", thin, "--out", out], root=tmp, ref_path=pr)
                raise AssertionError("欠けた日が多いのに書いた")
            except SystemExit as e:
                assert "全体の止める条件" in str(e) and not os.path.exists(out)
            assert M.main(["run", "--signals", ps, "--trades", pt, "--days", pd_, "--out", out, "--ea", os.path.join(tmp, "ea.mq5")],
                          root=tmp, ref_path=pr) == 0
            try:
                M.main(["run", "--signals", ps, "--trades", pt, "--days", pd_, "--out", out], root=tmp, ref_path=pr)
                raise AssertionError("2回数えた")
            except SystemExit:
                pass
        text = open(out, encoding="utf-8").read()
        saved = json.load(open(os.path.splitext(out)[0] + ".json", encoding="utf-8"))
        audits = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))["NR8-MT5"]
        assert audits["passed"] is True and audits["n_rows"] == len(sig) and saved["audit_fingerprint"] == audits["fingerprint"][:12]
        arms = saved["result"]["arms"]
        assert [a for a, v in arms.items() if v["demo"]] == ["A1", "A2", "A5"]
        assert "70％" in arms["A3"]["why"][0] and "プラスでない" in arms["A4"]["why"][0]
        assert arms["A1"]["mean"] == 39.5 and arms["A1"]["ref"]["mean"] == 24.0 and arms["A1"]["paired"]["cost"] == -9.5
        assert arms["A4"]["mean"] == -10.5 and arms["A2"]["sum_yen"] == 16 * 39.5 * 100
        assert "| A1 | 0 | 0 | 27 | 100％ | **足す候補**（観察の腕・成績は判定しない） |" in text
        assert "足さない（同じ日・向き・時刻の一致 0％ が70％より少ない）" in text and "足さない（費用後の平均 -10.5点がプラスでない）" in text
        assert f"EA の指紋 `{M.file_sha(os.path.join(tmp, 'ea.mq5'))}`" in text and "投資助言ではありません" in text and "NR8F" in text
        rows = M.audit_rows(trades)
        assert rows[0]["exit_reason"] == "END" and rows[0]["period"] == "2025〜2026" and rows[0]["symbol"] == "JPN225-" + trades[0]["arm"]
        a1 = next(r for r, t in zip(rows, trades) if t["arm"] == "A1")                   # E0＝損切りなし
        a3 = next(r for r, t in zip(rows, trades) if t["arm"] == "A3")                   # E5＝損切り0.5%
        a4 = next(r for r, t in zip(rows, trades) if t["arm"] == "A4")                   # E1＝損切り0.25%
        assert "stop_price" not in a1 and a3["stop_price"] == round(40000 - a3["side"] * 200, 3) and a3["r"] == round(39.5 / 200, 4)
        assert a4["stop_price"] == round(40000 - a4["side"] * 100, 3) and a4["r"] == round(-10.5 / 100, 4)
        over = os.path.join(tmp, "t3.csv")
        _write(over, M.TRADE_COLS, [dict(_trades(sig)[0], exit_time=f"{DAYS[1]} 09:30:00")])
        try:
            M.to_trades(M.read_csv(over, M.TRADE_COLS))
            raise AssertionError("日をまたいだ取引を数えた")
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
