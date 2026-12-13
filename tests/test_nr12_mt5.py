# -*- coding: utf-8 -*-
"""NR12-MT5（nr12_mt5.py）のテスト。2026-12-13 新設。値も CSV も作り物（比べる相手の表があれば、それだけは本物を読む）。

確かめること＝①登録の文（節・道具の指紋）②比べる相手の表＝NR12 の道具の晩そのまま（表から NR12 の simulate で回すと、晩から回した値と同じ・
損切りの晩も）・NR12 の結果と合わなければ作らない・本物の表は NR12 の MT5 の期間の数字と同じ ③暦：持てる晩（次の東証の日が次の暦の日）・
月曜だけ・期間 ④check：暦にない日の合図・合図の無い晩・NR12 との食い違い・時刻の窓・損益を出さない ⑤run：時刻・出た日・単位の切り捨て・
残高のつながり・1点あたりの金額・損切りは夜間立会の間だけ・数えるだけの回と同じ取引・100万円からの流れ・実際の費用・1回だけ ⑥登録。

実行:  python tests/test_nr12_mt5.py
"""
import contextlib
import csv
import datetime as dt
import io
import json
import math
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_overnight_size_lab as Z  # noqa: E402
import nr12_mt5 as M  # noqa: E402

D = dt.date
HOL = {D(2025, 1, 13), D(2025, 2, 11), D(2026, 1, 12)}     # 月曜の休み・火曜の休み（2-10 の月曜は持てない）・月曜の休み


@contextlib.contextmanager
def patched(mod, **kw):
    saved = {k: getattr(mod, k) for k in kw}
    for k, v in kw.items():
        setattr(mod, k, v)
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(mod, k, v)


def _days(start, end):
    out, d = [], start
    while d <= end:
        if d.weekday() < 5 and d not in HOL:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


TSE = _days(D(2025, 1, 6), D(2025, 3, 31)) + _days(D(2026, 1, 5), D(2026, 3, 31))


def _cal():
    return [{k: str(v) for k, v in r.items()} for r in M.calendar_rows(set(TSE))]


def _nights():
    return M.expected(M.load_cal(_cal()))


def _ref(stop_on=()):
    rows = []
    for i, d in enumerate(_nights()):
        n = d + dt.timedelta(days=1)
        e = 40000.0 + 150 * i
        x = e + (120.0 if i % 3 else -260.0)
        why, px, g1 = "TIME", x, x - e
        if d in stop_on:
            why, px = "SL", e * 0.99
            g1 = px - 5.0 - e
        rows.append({"date": d.isoformat(), "next": n.isoformat(), "entry_price": repr(e), "entry_min": "944",
                     "exit_price": repr(x), "exit_min": "525", "gross_points": repr(x - e),
                     "sl1_reason": why, "sl1_exit_price": repr(px), "sl1_gross_points": repr(g1)})
    return rows


def _sig(ref):
    out = []
    for r in ref:
        e, x = float(r["entry_price"]), float(r["exit_price"])
        out.append({"date": r["date"], "entry_time": f"{r['date']} 15:44:01", "side": "1", "entry_bid": repr(e + 3),
                     "entry_ask": repr(e + 10), "exit_time": f"{r['next']} 08:45:02", "exit_bid": repr(x + 3),
                     "exit_ask": repr(x + 12)})
    return out


def _trades(sig, stop_on=(), swap_pts=-0.9):
    rows, bal = [], 1_000_000.0
    for s in sig:
        d = M._date(s["date"])
        e, eb = float(s["entry_ask"]), float(s["entry_bid"])
        x, xb, t1, why = float(s["exit_bid"]), float(s["exit_bid"]), s["exit_time"], "TIME"
        if d in stop_on:
            xb = x = eb * 0.99 - 2.0
            t1, why = f"{s['date']} 22:10:00", "SL"
        units = int(math.floor(bal / (e * 10) + 1e-9))
        vol = units * 0.01
        mpp = vol * 1000
        prof, sw = (x - e) * mpp, swap_pts * mpp
        rows.append({"date": s["date"], "entry_time": s["entry_time"], "exit_time": t1, "side": "1", "volume": f"{vol:.2f}",
                     "entry_price": repr(e), "exit_price": repr(x), "entry_bid": repr(eb), "entry_ask": repr(e),
                     "exit_bid": repr(xb), "exit_ask": repr(xb + 9), "money_per_point": repr(mpp), "profit": repr(prof),
                     "swap": repr(sw), "commission": "0", "balance_before": repr(bal), "reason": why})
        bal += prof + sw
    return rows, bal


def _write(path, cols, rows):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r[k] for k in cols})


def _raises(fn, *a, word="", **kw):
    try:
        fn(*a, **kw)
    except SystemExit as e:
        assert word in str(e), (word, str(e))
        return
    raise AssertionError(f"止まらなかった：{word}")


def test_prereg_and_constants():
    text = open(os.path.join(ROOT, "PILLAR_PREREG.md"), encoding="utf-8").read()
    i = text.find("## NR12-MT5 ")
    assert i >= 0, "PILLAR_PREREG.md に NR12-MT5 の節"
    if os.path.exists(os.path.join(ROOT, M.REF)):
        assert M.code_sha()[:12] in text[i:], "比べる相手の表ができたら、道具の指紋を NR12-MT5 の節に書く"
    assert M.Q == "Q2" and M.PICK == "Q2" and M.START_YEN == 1_000_000 and M.YEN_PER_PT == 10 and M.YEN_PER_LOT_PT == 1000
    assert M.COST == 14.0 and M.COST_FUT == 1.0 and M.STOP_PCT == 1.0
    assert M.PERIOD == (D(2025, 1, 6), D(2026, 11, 27)) and M.EXIT_BY == D(2026, 11, 30)
    assert (M.ENTRY_MIN, M.ENTRY_LATE, M.EXIT_MIN, M.EXIT_LATE) == (944, 945, 525, 530)
    assert (M.STOP_IMPL, M.STOP_MISS, M.STOP_REF) == (0, 2, 2)
    assert M.CODE_FILES == ("nr12_mt5.py", "nr12-mt5-reference.csv") + Z.CODE_FILES


def test_reference_is_nr12_itself():
    import test_nikkei_overnight_size_lab as T
    g, tse = T.flow()
    p0, p1 = D(2024, 9, 2), D(2025, 1, 31)
    with patched(M, PERIOD=(p0, p1), EXIT_BY=p1):
        rows = M.reference_rows(g, tse)
        assert rows and all(D.fromisoformat(r["date"]).weekday() == 0 for r in rows)
        assert all((D.fromisoformat(r["next"]) - D.fromisoformat(r["date"])).days == 1 for r in rows)
        ref = M.load_ref([{k: str(v) for k, v in r.items()} for r in rows])
        nights = Z.nights(g, tse)
        for cost in (14.0, 1.0):
            for stop in (False, True):
                a = M.ref_sim(ref, cost, stop=stop)
                b = Z.simulate(nights, "Q2", stop, {}, cost, d0=p0, d1=p1)
                assert a == b, (cost, stop, a, b)
        lab = {"stage": "done", "ctx_sha": Z.NR11_CTX,
               "result": {"pick": "Q2", "extra": {"mt5": {"cfd": Z.simulate(nights, "Q2", False, {}, 14.0, d0=p0, d1=p1),
                                                          "fut": Z.simulate(nights, "Q2", False, {}, 1.0, d0=p0, d1=p1)}}}}
        assert M.check_reference(ref, lab) == []
        bad = json.loads(json.dumps(lab))
        bad["result"]["extra"]["mt5"]["cfd"]["final"] += 1
        assert M.check_reference(ref, bad) and M.check_reference(ref, dict(lab, result=dict(lab["result"], pick="Q4")))
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "ref.csv")
        open(out, "w").write("x")
        _raises(M.main, ["reference", "--out", out], word="1回だけ")


def test_real_reference_matches_nr12():
    path = os.path.join(ROOT, M.REF)
    if not os.path.exists(path):
        print("  （比べる相手の表はまだ無い＝Actions の mode=reference で作る）")
        return
    ref = M.load_ref(M.read_csv(path, M.REF_COLS))
    lab = json.load(open(os.path.join(ROOT, Z.OUT_JSON), encoding="utf-8"))
    assert M.check_reference(ref, lab) == []
    assert len(ref) == lab["result"]["extra"]["mt5"]["cfd"]["nights"]
    assert all(x["d"].weekday() == 0 and (x["n"] - x["d"]).days == 1 and M._in_period(x["d"]) for x in ref)


def test_calendar_and_expected_nights():
    cal = M.load_cal(_cal())
    assert cal[D(2025, 1, 10)]["hold"] == 0 and cal[D(2025, 2, 10)]["hold"] == 0 and cal[D(2025, 2, 17)]["hold"] == 1
    assert D(2025, 1, 13) not in cal and cal[D(2025, 1, 20)]["wd"] == 0
    ex = M.expected(cal)
    assert ex[0] == D(2025, 1, 6) and D(2025, 2, 10) not in ex and D(2026, 1, 12) not in ex
    assert all(d.weekday() == 0 and cal[d]["next1"] == d + dt.timedelta(days=1) for d in ex)
    with patched(M, PERIOD=(D(2025, 1, 7), D(2026, 3, 20))):
        assert D(2025, 1, 6) not in M.expected(cal) and D(2026, 3, 23) not in M.expected(cal)
    bad = _cal()
    bad[0]["wd"] = "3"
    _raises(M.load_cal, bad, word="曜日")


def test_check_counts_and_stops():
    ref, cal = _ref(), _cal()
    sig = _sig(ref)
    ck = M.check_all(sig, cal, ref)
    assert ck["stops"] == [] and ck["n_signals"] == ck["n_expected"] == ck["n_ref"] == len(_nights())
    assert abs(ck["level_entry"] - 3) < 1e-9 and abs(ck["level_exit"] - 3) < 1e-9
    assert abs(ck["spread_entry"] - 7) < 1e-9 and abs(ck["spread_exit"] - 9) < 1e-9
    text = M.render_check(ck)
    assert "円" not in text and "終わりの額" not in text and "どれも当たらない" in text
    tue = dict(sig[0], date="2025-01-07", entry_time="2025-01-07 15:44:01", exit_time="2025-01-08 08:45:02")
    assert any(s.startswith("(a)") for s in M.check_all(sig + [tue], cal, ref)["stops"])
    assert any(s.startswith("(a)") for s in M.check_all(sig + [sig[0]], cal, ref)["stops"])
    two = M.check_all(sig[2:], cal, ref)["stops"]
    assert not any(s.startswith("(b)") for s in two) and not any(s.startswith("(c)") for s in two)
    three = M.check_all(sig[3:], cal, ref)["stops"]
    assert any(s.startswith("(b)") for s in three) and any(s.startswith("(c)") for s in three)
    assert any(s.startswith("(c)") for s in M.check_all(sig, cal, ref[3:])["stops"])
    for k, v in (("entry_time", f"{sig[1]['date']} 15:45:00"), ("entry_time", f"{sig[1]['date']} 15:43:59"),
                 ("exit_time", sig[1]["exit_time"][:11] + "08:50:00"), ("exit_time", f"{sig[1]['date']} 23:00:00"), ("side", "-1")):
        assert any(s.startswith("(d)") for s in M.check_all(sig[:1] + [dict(sig[1], **{k: v})] + sig[2:], cal, ref)["stops"]), k


def test_trades_are_checked():
    ref, cal = _ref(), _cal()
    sig = _sig(ref)
    rows, bal = _trades(sig)
    c = M.load_cal(cal)
    ts = M.to_trades(rows, c, stop=False)
    assert len(ts) == len(sig) and all(t["units"] >= 2 for t in ts)
    m = M.money(ts)
    assert m["final"] == round(bal) and m["nights"] == len(sig) and m["mdd"] > 0
    first = rows[0]
    p30 = repr((float(first["exit_price"]) - float(first["entry_price"])) * 30.0)
    for bad, word in ((dict(first, volume="0.03", money_per_point="30.0", profit=p30), "切り捨て"),
                      (dict(first, balance_before="1000100.0"), "残高"),
                      (dict(first, money_per_point="30.0"), "1点10円"),
                      (dict(first, profit=repr(float(first["profit"]) + 50)), "損益"),
                      (dict(first, entry_time=f"{first['date']} 15:46:00"), "15:44"),
                      (dict(first, exit_time=first["exit_time"][:11] + "08:52:00"), "8:45"),
                      (dict(first, exit_time=f"{first['date']} 23:00:00"), "8:45"),
                      (dict(first, side="-1"), "買い"),
                      (dict(first, reason="SL"), "決まりに無い"),
                      (dict(first, date="2025-01-07", entry_time="2025-01-07 15:44:01"), "暦で決まる晩")):
        _raises(M.to_trades, [bad], c, False, word=word)
    _raises(M.to_trades, rows[1:2], c, False, word="残高")                  # 2つめの晩から始まる＝つながらない
    stop_d = M._date(sig[2]["date"])
    sl, _ = _trades(sig, stop_on=(stop_d,))
    tsl = M.to_trades(sl, c, stop=True)
    assert sum(t["why"] == "SL" for t in tsl) == 1
    _raises(M.to_trades, sl, c, False, word="決まりに無い")
    out_night = [dict(r, exit_time=f"{(stop_d + dt.timedelta(days=1)).isoformat()} 07:00:00") if r["reason"] == "SL" else r for r in sl]
    _raises(M.to_trades, out_night, c, True, word="夜間立会")
    early = [dict(r, exit_time=f"{stop_d.isoformat()} 16:30:00") if r["reason"] == "SL" else r for r in sl]
    _raises(M.to_trades, early, c, True, word="夜間立会")
    high = [dict(r, exit_bid=repr(float(r["entry_bid"]) * 0.995)) if r["reason"] == "SL" else r for r in sl]
    _raises(M.to_trades, high, c, True, word="1％ 下")


def test_run_once_and_summary():
    stop_d = M._date(_sig(_ref())[2]["date"])
    ref, cal = _ref(stop_on=(stop_d,)), _cal()
    sig = _sig(ref)
    rows, bal = _trades(sig)
    sl, bal_sl = _trades(sig, stop_on=(stop_d,))
    w = ["--waive", "A7=入る時刻はどれも15:44・月曜の買いだけ（決まりの作り）", "--waive", "A6=2年だけ"]
    with tempfile.TemporaryDirectory() as tmp:
        pr, pc, ps, pt, psl, out = (os.path.join(tmp, n) for n in ("ref.csv", "c.csv", "s.csv", "t.csv", "tsl.csv", "r.md"))
        _write(pr, M.REF_COLS, ref)
        _write(pc, M.CAL_COLS, cal)
        _write(ps, M.SIG_COLS, sig)
        _write(pt, M.TRADE_COLS, rows)
        _write(psl, M.TRADE_COLS, sl)
        open(os.path.join(tmp, "ea.mq5"), "w").write("// EA")
        base = ["--calendar", pc, "--signals", ps]
        with contextlib.redirect_stdout(io.StringIO()):
            assert M.main(["check"] + base, ref_path=pr) == 0
            short = os.path.join(tmp, "t2.csv")
            r2, _ = _trades(sig[1:])
            _write(short, M.TRADE_COLS, r2)
            _raises(M.main, ["run"] + base + ["--trades", short, "--out", out] + w, word="売買の回の取引", root=tmp, ref_path=pr)
            assert not os.path.exists(out)
            ps3 = os.path.join(tmp, "s3.csv")
            _write(ps3, M.SIG_COLS, sig[3:])
            _raises(M.main, ["run", "--calendar", pc, "--signals", ps3, "--trades", pt, "--out", out] + w, word="止める条件",
                    root=tmp, ref_path=pr)
            assert not os.path.exists(out)
            assert M.main(["run"] + base + ["--trades", pt, "--trades-sl", psl, "--out", out,
                                            "--ea", os.path.join(tmp, "ea.mq5")] + w, root=tmp, ref_path=pr) == 0
            _raises(M.main, ["run"] + base + ["--trades", pt, "--out", out] + w, word="1回だけ", root=tmp, ref_path=pr)
        res = json.load(open(os.path.splitext(out)[0] + ".json", encoding="utf-8"))["result"]
        m, p = res["main"]["money"], res["main"]["pts"]
        assert m["final"] == round(bal) and res["sl1"]["money"]["final"] == round(bal_sl)
        assert abs(p["swap"] + 0.9) < 1e-9 and p["comm"] == 0 and abs(p["cost_paired"] - 7.9) < 1e-6, p
        assert p["n_paired"] == len(sig) and abs(p["spread_entry"] - 7) < 1e-9 and abs(p["spread_exit"] - 9) < 1e-9
        assert res["sl1"]["pts"]["stops"] == 1 and res["sl1"]["nr12_stops"] == 1
        nr = res["nr12"]["cfd"]
        assert nr["nights"] == len(ref) and res["demo"] == (p["net"] > 0) and (res["demo"] or res["why"])
        text = open(out, encoding="utf-8").read()
        assert "100万円がどこまで増えたか" in text and "投資助言ではありません" in text and "NR10F" in text and "1％ の損切り" in text
        assert os.path.exists(os.path.join(tmp, "recheck", "audits.json"))


def test_registration():
    labs = open("RESEARCH_LABS.md", encoding="utf-8").read()
    assert "NR12-MT5" in labs and "nr12_mt5.py" in labs and "research/mt5/NR12MondayEA.mq5" in labs
    wf = open(".github/workflows/nikkei-overnight-size-lab.yml", encoding="utf-8").read()
    assert "reference" in wf and "nr12_mt5.py reference" in wf and "tests/test_nr12_mt5.py" in wf and "nr12-mt5-reference.csv" in wf
    import check_site_consistency as C
    assert "nr12-mt5-reference.csv" not in C.SYNC_FORBIDDEN and "nr12_mt5.py" not in C.SYNC_FORBIDDEN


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
