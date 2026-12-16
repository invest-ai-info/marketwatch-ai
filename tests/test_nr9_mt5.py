# -*- coding: utf-8 -*-
"""NR9-MT5（nr9_mt5.py）のテスト。2026-12-12 新設。値も CSV も作り物（NR9 の取引の表だけは本物を読む）。

確かめること＝①登録の文に道具の指紋 ②NR9 の取引の表（腕と年ごとの回数・月曜・出る日は次の暦の日・出る時刻）
③暦：前と次の東証の日・持てる晩（金曜と休みの前は持たない）・曜日 ④入るはずの合図の数え直し＝NR9 の day_entries と同じ
（窓は前の日が300分以上のときだけ・その日が300分より少なければ入らない）⑤check：EA の作りの食い違い・腕と年ごとの回数・同じ日と向きの一致・
止める条件（A1 は2回以上・ほかは25％・一致70％・作りの食い違い1つ・欠けた日2％・15:00〜15:04 のほか）・次の日が足りない晩は数えない
⑥run：数えるだけの回と同じ取引か・出る日は次の東証の日・時刻の窓・費用後の点とスワップ・デモに足すかの決まり・点検の関門・1回だけ。

実行:  python tests/test_nr9_mt5.py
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
import nikkei_entry_search5 as S  # noqa: E402
import nikkei_nr9_forward as F  # noqa: E402
import nr9_mt5 as M  # noqa: E402

HOL = {dt.date(2025, 1, 13), dt.date(2025, 2, 11), dt.date(2026, 1, 12)}


def _days(start, n):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5 and d not in HOL:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


TSE = _days(dt.date(2025, 1, 6), 45) + _days(dt.date(2026, 1, 5), 45)
GAPS = (0.006, -0.003, 0.0, 0.008, -0.0006, -0.007)
MOVES = (0.012, -0.007, -0.002, 0.003, -0.015, 0.0045, -0.006)


def _cal():
    return [{k: str(v) for k, v in r.items()} for r in M.calendar_rows(set(TSE))]


def _dayrows(minutes=None):
    minutes = minutes or {}
    rows, cl = [], 40000.0
    for i, d in enumerate(TSE):
        op = cl * (1 + GAPS[i % len(GAPS)])
        cl = op * (1 + MOVES[i % len(MOVES)])
        rows.append({"date": d.isoformat(), "open0900": f"{op:.1f}", "open1000": f"{op * 1.001:.1f}", "close1459": f"{cl:.1f}",
                     "spread0900": "12" if d.year == 2025 else "16", "spread1500": "10", "minutes": str(minutes.get(d, 360))})
    return rows


def _exit_px(days, a, nd):
    return days[nd]["open"] if M.ARM[a][1] == "X0" else days[nd]["open10"]


def _ref(dayrows=None):
    """作り物の値から、NR9 がそう数えたはずの取引の表（次の日も数える日の晩だけ）"""
    dayrows = dayrows or _dayrows()
    cal, days = M.load_cal(_cal()), M.load_days(dayrows)
    rows = []
    for x in M.counted(M.expected(cal, days), cal, days):
        nd, a = cal[x["date"]]["next1"], x["arm"]
        e = days[x["date"]]["close"]
        rows.append({"date": x["date"].isoformat(), "arm": a, "rule": M.ARM[a][0], "exit": M.ARM[a][1], "entry_time": "14:59",
                     "side": str(x["side"]), "entry_price": str(e), "exit_date": nd.isoformat(),
                     "exit_bar": "09:00" if M.ARM[a][1] == "X0" else "09:59", "reason": "TIME",
                     "gross_points": str(round(x["side"] * (_exit_px(days, a, nd) - e), 3))})
    return rows


def _sig(dayrows=None):
    """作りの正しい EA の合図（EA 自身の値から数え直した合図と同じ）"""
    dayrows = dayrows or _dayrows()
    exp = M.expected(M.load_cal(_cal()), M.load_days(dayrows))
    return [{"strategy": x["arm"], "date": x["date"].isoformat(), "entry_time": f"{x['date']} 15:00:02", "side": str(x["side"])} for x in exp]


def _write(path, cols, rows):
    M.write_csv(rows, cols, path)


def test_prereg_has_the_fingerprint():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = text.split("## NR9-MT5 ")[1].split("\n## ")[0]
    assert M.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert M.CODE_FILES == ("nr9_mt5.py", "nr9-mt5-reference.csv") + F.CODE_FILES and M.ARMS == F.ARMS
    assert (M.PERIOD, M.COST, M.EXIT_MIN, M.ENTRY_MIN, M.ENTRY_LATE, M.EXIT_LATE) == (
        (dt.date(2025, 1, 6), dt.date(2026, 11, 29)), 14.0, {"X0": 0, "X1": 60}, 360, 365, 5)
    assert (M.STOP_A1, M.STOP_COUNT, M.STOP_AGREE, M.STOP_IMPL, M.STOP_THIN, M.COUNT_DAY, M.MIN_OK) == (1, 0.25, 0.70, 0, 0.02, 300, 353)
    for w in ("N225_JPY", "実際のティック", "ヘッジ口座", "15:00", "15:05", "9:00", "10:00", "スワップ", "サーバー時刻＋7時間", "nr9_calendar.csv",
              "nr9_days.csv", "nr9_signals.csv", "nr9_trades.csv", "2回以上", "25％", "70％", "数え直", "2％", "観察の腕", "NR9F", "オーナー",
              "選んだ期間の中", "300", "損切り", "金曜", "result_audit"):
        assert w in sec, w


def test_reference_table_matches_nr9():
    ref = M.load_ref(M.read_csv(M.REF))
    n = {a: {y: sum(1 for x in ref if x["arm"] == a and x["date"].year == y) for y in (2025, 2026)} for a in M.ARM}
    assert n == {"A1": {2025: 40, 2026: 38}, "A2": {2025: 98, 2026: 120}, "A3": {2025: 181, 2026: 166},
                 "A4": {2025: 46, 2026: 57}, "A5": {2025: 32, 2026: 63}}
    assert min(x["date"] for x in ref) == dt.date(2025, 1, 6) and max(x["exit_date"] for x in ref) <= dt.date(2026, 11, 30)
    assert all(x["exit_date"] == x["date"] + dt.timedelta(1) and x["date"].weekday() <= 3 for x in ref)
    assert all(x["date"].weekday() == 0 and x["side"] == 1 for x in ref if x["arm"] == "A1")
    assert all(x["side"] == 1 for x in ref if x["arm"] == "A4") and all(x["reason"] == "TIME" for x in ref)
    rows = M.read_csv(M.REF)
    assert {(r["exit"], r["exit_bar"]) for r in rows} == {("X0", "09:00"), ("X1", "09:59")} and {r["entry_time"] for r in rows} == {"14:59"}
    same = {}
    for x in ref:                                                    # 同じ日の X0 の腕は入る値も出る値も同じ（同じ 14:59 と次の 9:00）
        if M.ARM[x["arm"]][1] == "X0":
            assert same.setdefault(x["date"], (x["e"], x["side"] * x["gross"])) == (x["e"], x["side"] * x["gross"]), x
    if os.path.exists("nikkei-entry-search5.json"):                  # NR9 の run の数字と同じ（年ごとの回数と費用後の平均）
        d = json.load(open("nikkei-entry-search5.json", encoding="utf-8"))
        if d.get("stage") == "done":
            det = {f"{x['rule']}-{x['exit']}": x for x in d["result"]["detail"]}
            for a, (rule, ex) in M.ARM.items():
                for y in (2025, 2026):
                    v = det[f"{rule}-{ex}"]["years"][str(y)]
                    rs = [x["gross"] - M.COST for x in ref if x["arm"] == a and x["date"].year == y]
                    assert v["n"] == len(rs) and abs(v["yen"] - sum(rs) / len(rs)) < 0.06, (a, y)


def test_calendar_holds_only_to_the_next_day():
    tse = [dt.date(2025, 4, 28), dt.date(2025, 4, 30), dt.date(2025, 5, 1), dt.date(2025, 5, 2), dt.date(2025, 5, 7),
           dt.date(2025, 5, 8), dt.date(2025, 5, 9), dt.date(2025, 5, 12)]
    rows = M.calendar_rows(set(tse))
    assert [r["hold"] for r in rows] == [0, 1, 1, 0, 1, 1, 0, 0]          # 4/28→4/30 は休みをはさむ・金曜と最後の日は持たない
    assert [r["wd"] for r in rows] == [0, 2, 3, 4, 2, 3, 4, 0] and rows[0]["prev1"] == "" and rows[-1]["next1"] == ""
    assert rows[1]["prev1"] == "2025-04-28" and rows[1]["next1"] == "2025-05-01"
    cal = M.load_cal([{k: str(v) for k, v in r.items()} for r in rows])
    assert cal[dt.date(2025, 5, 7)]["hold"] and not cal[dt.date(2025, 5, 9)]["hold"]
    bad = [{k: str(v) for k, v in r.items()} for r in rows]
    bad[0]["hold"] = "1"
    try:
        M.load_cal(bad)
        raise AssertionError("持てない晩を持てるとした暦を読んだ")
    except SystemExit:
        pass
    assert M._minute("15:00") == 360 and M._minute("2025-01-06 15:04:59") == 364 and M._minute("2025.01.07 10:00:00") == 60


def test_expected_follows_nr9_day_entries():
    cal, days = M.load_cal(_cal()), M.load_days(_dayrows())
    exp = M.expected(cal, days)
    by = {}
    for x in exp:
        by.setdefault(x["date"], {})[x["arm"]] = x["side"]
    n = 0
    for d, c in cal.items():
        if not (M._in_period(d) and c["hold"]):
            assert d not in by
            continue
        v, pv = days[d], days.get(c["prev1"])
        g = v["open"] / pv["close"] - 1 if pv else None
        mv = v["close"] / v["open"] - 1
        want = {}
        if d.weekday() == 0:
            want["A1"] = 1
        if g is not None and abs(g) > 0.005:
            want["A2"] = -1 if g > 0 else 1
        if g is not None and g != 0:
            want["A3"] = -1 if g > 0 else 1
        if mv < -0.005:
            want["A4"] = 1
        if abs(mv) > 0.01:
            want["A5"] = -1 if mv > 0 else 1
        assert by.get(d, {}) == want, (d, by.get(d), want)
        n += len(want)
    assert n == len(exp) and {x["arm"] for x in exp} == set(M.ARM) and not any(x["date"].weekday() == 4 for x in exp)
    short = TSE[10]                                                 # その日が300分より少ない＝入らない・次の日の窓の材料にしない
    days2 = M.load_days(_dayrows({short: 299}))
    exp2 = M.expected(cal, days2)
    assert not any(x["date"] == short for x in exp2)
    nxt = cal[short]["next1"]
    assert not any(x["date"] == nxt and x["arm"] in ("A2", "A3") for x in exp2)
    prev = TSE[9]
    assert cal[prev]["next1"] == short and any(x["date"] == prev for x in exp2)
    assert not any(x["date"] == prev for x in M.counted(exp2, cal, days2))          # 次の日が足りない晩は数えない（NR9 と同じ）


def test_check_impl_counts_agreement_and_stops():
    ref, sig, dr, cal = _ref(), _sig(), _dayrows(), _cal()
    ck = M.check_all(sig, dr, cal, ref)
    assert ck["stops"] == {"arm": {a: [] for a in M.ARM}, "global": []}, ck["stops"]
    assert all(v["agree"] == 1.0 for v in ck["match"].values()) and all(v["diff"] == 0 for v in ck["impl"].values())
    assert ck["level"]["entry"]["median"] == 0.0 and ck["level"]["x0"]["median"] == 0.0 and ck["level"]["x1"]["median"] == 0.0
    assert ck["days"]["spread0900"] == {"2025": 12.0, "2026": 16.0} and ck["days"]["spread1500"] == {"2025": 10.0, "2026": 10.0}
    assert ck["next_short"] == 0 and ck["outside"] == 0 and ck["late"] == 0
    text = M.render_check(ck, "メモ")
    assert "**止める条件**：どれも当たらない" in text and "＝100％" in text and "入る値 中央値 +0.0点" in text

    a2 = [i for i, s in enumerate(sig) if s["strategy"] == "A2"]
    ck2 = M.check_all([s for i, s in enumerate(sig) if i != a2[0]], dr, cal, ref)
    assert ck2["impl"]["A2"]["diff"] == 1 and "EA の作りの誤り" in ck2["stops"]["arm"]["A2"][0] and ck2["stops"]["global"] == []

    a1 = [i for i, s in enumerate(sig) if s["strategy"] == "A1" and s["date"] < "2026"]
    ref1 = [r for r in ref if not (r["arm"] == "A1" and r["date"] in {sig[i]["date"] for i in a1[:1]})]
    assert not any("回数" in w for w in M.check_all(sig, dr, cal, ref1)["stops"]["arm"]["A1"])     # 1回の違いは止めない
    ref2 = [r for r in ref if not (r["arm"] == "A1" and r["date"] in {sig[i]["date"] for i in a1[:2]})]
    assert any("2回以上" in w for w in M.check_all(sig, dr, cal, ref2)["stops"]["arm"]["A1"])

    flip = [dict(r, side=str(-int(r["side"]))) if r["arm"] == "A5" else r for r in ref]
    ck5 = M.check_all(sig, dr, cal, flip)
    assert ck5["match"]["A5"]["agree"] == 0.0 and any("70％" in w for w in ck5["stops"]["arm"]["A5"]) and ck5["impl"]["A5"]["diff"] == 0
    a3 = [r for r in ref if r["arm"] == "A3" and r["date"] >= "2026"]
    cut = {(r["date"]) for r in a3[:int(len(a3) * 0.3)]}
    ck3 = M.check_all(sig, dr, cal, [r for r in ref if not (r["arm"] == "A3" and r["date"] in cut)])
    assert any("25％" in w for w in ck3["stops"]["arm"]["A3"])

    late = [dict(s, entry_time=f"{s['date']} 15:06:00") if i == 0 else s for i, s in enumerate(sig)]
    assert "15:00〜15:04" in M.check_all(late, dr, cal, ref)["stops"]["global"][0]
    thin = _dayrows({TSE[3]: 340, TSE[4]: 352})                      # 2／90＝2.2％
    assert any("2％" in w for w in M.check_all(_sig(thin), thin, cal, _ref(thin))["stops"]["global"])
    one = _dayrows({TSE[3]: 340})                                    # 1／90＝1.1％
    assert M.check_all(_sig(one), one, cal, _ref(one))["stops"]["global"] == []
    short = _dayrows({TSE[10]: 299})                                 # 次の日が足りない晩は数えない
    cks = M.check_all(_sig(short), short, cal, _ref(short))
    assert cks["next_short"] >= 1 and cks["stops"] == {"arm": {a: [] for a in M.ARM}, "global": []}
    out = sig + [{"strategy": "A1", "date": "2026-11-30", "entry_time": "2026-11-30 15:00:01", "side": "1"}]
    assert M.check_all(out, dr, cal, ref)["outside"] == 1
    for bad in (sig + [sig[0]], [dict(sig[0], entry_time="2025-01-07 15:00:00")] + sig[1:], [dict(sig[0], side="0")] + sig[1:],
                [dict(sig[0], strategy="A6")] + sig[1:]):
        try:
            M.check_all(bad, dr, cal, ref)
            raise AssertionError("おかしな合図を数えた")
        except SystemExit:
            pass


def _trades(sig, dayrows=None, slip=5.0, swap="-300"):
    """合図どおりの取引（入る値＝その日の終値から向きに slip 点悪い・出る値＝次の日の 9:00／10:00・スワップ −3点）"""
    cal, days = M.load_cal(_cal()), M.load_days(dayrows or _dayrows())
    out = []
    for s in sig:
        d, a, side = M._date(s["date"]), s["strategy"], int(s["side"])
        nd = cal[d]["next1"]
        e, x = days[d]["close"] + side * slip, _exit_px(days, a, nd)
        out.append({"strategy": a, "date": s["date"], "entry_time": s["entry_time"],
                    "exit_time": f"{nd} {'09:00:01' if M.ARM[a][1] == 'X0' else '10:00:01'}", "side": s["side"], "volume": "1",
                    "entry_price": str(e), "exit_price": str(x), "money_per_point": "100", "swap": swap, "commission": "0", "reason": "TIME"})
    return out


def test_run_compares_and_runs_once():
    ref, sig, dr, cal = _ref(), _sig(), _dayrows(), _cal()
    with tempfile.TemporaryDirectory() as tmp:
        pr, pc, ps, pt, pd_, out = (os.path.join(tmp, n) for n in ("ref.csv", "c.csv", "s.csv", "t.csv", "d.csv", "r.md"))
        _write(pr, tuple(ref[0].keys()), ref)
        _write(pc, M.CAL_COLS, cal)
        _write(ps, M.SIG_COLS, sig)
        _write(pd_, M.DAY_COLS, dr)
        _write(pt, M.TRADE_COLS, _trades(sig))
        trades = M.to_trades(M.read_csv(pt, M.TRADE_COLS), M.load_cal(cal))
        assert all(abs(t["swap"] + 3.0) < 1e-9 and t["comm"] == 0 and abs(t["fee"] + 3.0) < 1e-9 for t in trades)
        for bad in (dict(_trades(sig)[0], exit_time=f"{sig[0]['date']} 15:30:00"),            # 同じ日に出た
                    dict(_trades(sig)[0], exit_time=_trades(sig)[0]["exit_time"][:11] + "09:07:00"),   # 9:00 の5分の外
                    dict(_trades(sig)[0], entry_time=f"{sig[0]['date']} 14:58:00")):            # 15:00 より前に入った
            try:
                M.to_trades([bad], M.load_cal(cal))
                raise AssertionError("決まりの外の取引を数えた")
            except SystemExit:
                pass
        # 次の東証の日に業者の値段が無い晩（CFD の休み）＝止めずに、数えるところ（counted）で外す
        c0, t0 = M.load_cal(cal), _trades(sig)[0]
        days = M.load_days([r for r in dr if r["date"] != c0[M._date(t0["date"])]["next1"].isoformat()])
        away = dict(t0, exit_time=f"{c0[M._date(t0['date'])]['next1'] + dt.timedelta(days=3)} 07:00:05")
        got = M.to_trades([away], c0, days)
        assert len(got) == 1 and M.counted(got, c0, days) == []
        open(os.path.join(tmp, "ea.mq5"), "w").write("// EA")
        base = ["--calendar", pc, "--signals", ps, "--days", pd_]
        with contextlib.redirect_stdout(io.StringIO()):
            assert M.main(["check"] + base, ref_path=pr) == 0
            miss = os.path.join(tmp, "t2.csv")
            _write(miss, M.TRADE_COLS, _trades(sig)[1:])
            try:
                M.main(["run"] + base + ["--trades", miss, "--out", out], root=tmp, ref_path=pr)
                raise AssertionError("合図と違う取引で書いた")
            except SystemExit as e:
                assert "売買の回の取引" in str(e) and not os.path.exists(out)
            thin = os.path.join(tmp, "d2.csv")
            _write(thin, M.DAY_COLS, _dayrows({TSE[3]: 300, TSE[4]: 300}))
            try:
                M.main(["run", "--calendar", pc, "--signals", ps, "--days", thin, "--trades", pt, "--out", out], root=tmp, ref_path=pr)
                raise AssertionError("欠けた日が多いのに書いた")
            except SystemExit as e:
                assert "全体の止める条件" in str(e) and not os.path.exists(out)
            w = ["--waive", "A7=入る時刻はどれも15:00（決まりの作り）", "--waive", "A6=2年だけ"]
            assert M.main(["run"] + base + ["--trades", pt, "--out", out, "--ea", os.path.join(tmp, "ea.mq5")] + w, root=tmp, ref_path=pr) == 0
            try:
                M.main(["run"] + base + ["--trades", pt, "--out", out] + w, root=tmp, ref_path=pr)
                raise AssertionError("2回目を書いた")
            except SystemExit as e:
                assert "1回だけ" in str(e)
        res = json.load(open(os.path.splitext(out)[0] + ".json", encoding="utf-8"))["result"]
        for a, v in res["arms"].items():
            assert v["n"] == v["ref"]["n"] == v["paired"]["n"] and abs(v["paired"]["cost"] - 8.0) < 1e-6, (a, v["paired"])
            assert abs(v["swap"] + 3.0) < 1e-9 and abs(v["mean"] - (v["gross"] - 3.0)) < 1e-6
            assert v["demo"] == (v["mean"] > 0) and (v["demo"] or v["why"])
        assert res["swap_by_wd"]["金"]["n"] == 0 and res["swap_by_wd"]["月"]["n"] > 0
        text = open(out, encoding="utf-8").read()
        assert "投資助言ではありません" in text and "スワップ（1晩）" in text and "NR9F" in text and "足す" in text
        assert os.path.exists(os.path.join(tmp, "recheck", "audits.json"))


def test_registrations():
    labs = open("RESEARCH_LABS.md", encoding="utf-8").read()
    assert "NR9-MT5" in labs and "nr9_mt5.py" in labs and "research/mt5/NR9NightEA.mq5" in labs
    import check_site_consistency as C
    assert "nr9-mt5-reference.csv" not in C.SYNC_FORBIDDEN and "nr9_mt5.py" not in C.SYNC_FORBIDDEN
    assert S.COST == M.COST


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
