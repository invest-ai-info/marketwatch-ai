# -*- coding: utf-8 -*-
"""NR6F（nikkei_streak_forward.py）のテスト。2026-12-10 新設。値動きは作り物。

確かめること＝①入る日・入る足・出る足・損益は NR6 の PS3ua-E5 とまったく同じ数字（NR6 の contexts・simulate と比べる・抜けた日を含む）
②「そろって上げ」は前の3つの東証の日がどれも数える日で、動きが0より大きいときだけ ③登録の前の3日は動きだけ記録して取引は数えない
④古い順に・一度記録した日は数え直さない・その日の1分足がまだ無ければ待つ（10日を過ぎたら「足りない日」）
⑤50回で判定・25回ははっきりマイナスのときだけ止める ⑥登録の文に指紋が無ければ数えない ⑦登録。

実行:  python tests/test_nikkei_streak_forward.py
"""
import datetime as dt
import json
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_entry_search2 as S  # noqa: E402
import nikkei_streak_forward as F  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402
import test_nikkei_entry_search as TE  # noqa: E402
import test_nikkei_nyup_forward as TF  # noqa: E402

UTC = dt.timezone.utc
PATTERN = "UUUDUUUUDDUUUDUDUUUUUDDUUUDUUUUDUUDUUUUD"


def weekdays_closed(d):
    return d.weekday() >= 5


def world(n=40, seed=5, drop=()):
    """2026-12-01 からの平日 n 日。日ごとに上げ（U）・下げ（D）を決めた作り物の1分足 → (日の並び, 1分足, Dukascopy の形のファイル)"""
    days = T.weekdays(dt.date(2026, 12, 1), n)
    B = T.fake_bars(days, seed=seed, sigma=1.0)
    for k in range(n):
        tr = np.linspace(0, 400.0 if PATTERN[k % len(PATTERN)] == "U" else -400.0, N.N_MIN)
        for f in ("o", "h", "l", "c"):
            B[f][k] = B[f][k] + tr
    files = {d: TF.bi5(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]) for k, d in enumerate(days) if k not in drop}
    return days, B, files


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR6F 日経225" in text
    sec = text.split("## NR6F 日経225")[1]
    assert F.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert F.CODE_FILES == ("nikkei_streak_forward.py", "nikkei_entry_search2.py", "nikkei_entry_search.py", "nikkei_width_lab.py",
                            "nikkei_random_lab.py")
    assert (F.FWD_START, F.GOAL_N, F.CHECKS, F.RETRY_DAYS, F.COST, F.HIST) == ("2026-12-11", 50, (25,), 10, 6.0, 3)
    assert abs(F.Z - 1.959964) < 1e-6 and (F.RULE, F.EXIT) == ("PS3ua", "E5")
    for w in ("2026-12-11", "PS3ua-E5", "前の3", "9:00", "14:59", "0.5％", "50回", "25回", "上の端", "10日", "6円", "デモ", "12/8",
              "morning_brief"):
        assert w in sec, w


def test_streak():
    assert F.streak([0.01, 0.002, 0.0001]) == 1 and F.streak([-0.01, -0.002, -0.3]) == -1
    assert F.streak([0.01, 0.0, 0.02]) == 0 and F.streak([0.01, -0.01, 0.02]) == 0
    assert F.streak([0.01, None, 0.02]) is None and F.streak([0.01, 0.02]) is None


def test_same_numbers_as_nr6_with_a_missing_day():
    drop = (20,)                                                         # 12-29 の1分足が無い（NR6 では数える日に入らない日）
    days, B, files = world(drop=drop)
    keep = [k for k in range(len(days)) if k not in drop]
    B6 = {f: (B[f][keep] if f != "dates" else B["dates"][keep]) for f in B}
    use = list(range(len(keep)))
    dates, xs = S.contexts(B6, use, days, {})
    R = S.simulate(B6, use, xs)["PS3ua", "E5"]
    st = F.empty_state()
    now = dt.datetime.combine(days[-1] + dt.timedelta(days=1), dt.time(3, 0), tzinfo=UTC)
    tse = F.tse_days(F.first_day(weekdays_closed), F.ready_until(now), weekdays_closed)
    assert tse[0] == dt.date(2026, 12, 8) and tse[-1] == days[-1]
    F.add_days(st, tse, now, files.get, log=lambda s: None)
    assert st["days"]["2026-12-29"]["missing"] == "値が無い" and st["days"]["2026-12-29"]["move"] is None
    n_trades = 0
    for di, d in enumerate(dates):
        rec = st["days"].get(d.isoformat())
        if d.isoformat() < F.FWD_START:
            assert rec is None or (rec.get("pre") and rec["trades"] == {})
            continue
        t = rec["trades"].get("S")
        if R["side"][di] == 0:
            assert t is None, d
            continue
        n_trades += 1
        assert (t["j"], t["x"], t["kind"], t["side"]) == (R["j"][di], R["x"][di], R["kind"][di], -1), d
        assert abs(t["p"] - R["p"][di]) < 1e-3 and abs(t["e"] - R["e"][di]) < 1e-3
    assert n_trades >= 8 and F.measure(st)["n"] == n_trades
    # 12-29 が抜けたので、12-30・12-31・1-1 はそろいを決められない（NR6 と同じ）
    assert all(not st["days"][d.isoformat()]["trades"] for d in days[21:24] if d.isoformat() in st["days"])


def test_pre_days_record_moves_but_never_trade():
    days, B, files = world()
    st = F.empty_state()
    now = dt.datetime(2026, 12, 12, 3, 0, tzinfo=UTC)                   # 12-11 まで
    tse = F.tse_days(F.first_day(weekdays_closed), F.ready_until(now), weekdays_closed)
    added = F.add_days(st, tse, now, files.get, log=lambda s: None)
    assert added == ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11"]
    for d in added[:3]:
        assert st["days"][d]["pre"] and st["days"][d]["trades"] == {} and st["days"][d]["move"] is not None
    k = days.index(dt.date(2026, 12, 8))
    assert abs(st["days"]["2026-12-08"]["move"] - (B["c"][k][-1] / B["o"][k][0] - 1)) < 1e-7
    # 12-08・09・10 は U・U・U（PATTERN の 5・6・7 番目）＝12-11 は合図あり・登録の前の日は回数に入らない
    assert st["days"]["2026-12-11"]["signal"] and st["days"]["2026-12-11"]["trades"]["S"]["side"] == -1
    assert st["days"]["2026-12-11"]["trades"]["S"]["prev"] == ["2026-12-08", "2026-12-09", "2026-12-10"]
    assert F.measure(st)["n"] == 1 and [v[0] for v in F.values(st)] == ["2026-12-11"]


def test_add_days_in_order_waits_and_never_recounts():
    days, B, files = world()
    st = F.empty_state()
    asked = []
    late = lambda d: (asked.append(d), b"")[1]                          # まだ出ていない
    now = dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC)
    tse = F.tse_days(F.first_day(weekdays_closed), F.ready_until(now), weekdays_closed)
    assert F.add_days(st, tse, now, late, log=lambda s: None) == [] and asked == [dt.date(2026, 12, 8)]
    added = F.add_days(st, tse, now, files.get, log=lambda s: None)
    assert added == ["2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14", "2026-12-15"]
    assert F.add_days(st, tse, now, files.get, log=lambda s: None) == []          # 数え直さない
    snap = json.dumps(st["days"], sort_keys=True)
    now2 = dt.datetime(2026, 12, 17, 3, 0, tzinfo=UTC)
    tse2 = F.tse_days(F.first_day(weekdays_closed), F.ready_until(now2), weekdays_closed)
    assert F.add_days(st, tse2, now2, files.get, log=lambda s: None) == ["2026-12-16"]
    assert json.dumps({k: v for k, v in st["days"].items() if k != "2026-12-16"}, sort_keys=True) == snap


def test_missing_after_ten_days_then_moves_on():
    days, B, files = world()
    getter = lambda d: b"" if d == dt.date(2026, 12, 14) else files.get(d)   # noqa: E731
    st = F.empty_state()
    now = dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC)                   # 12-24 まで＝12-14 から10日
    tse = F.tse_days(F.first_day(weekdays_closed), F.ready_until(now), weekdays_closed)
    F.add_days(st, tse, now, getter, log=lambda s: None)
    assert max(st["days"]) == "2026-12-11"                              # 12-14 で待つ
    now = dt.datetime(2026, 12, 26, 3, 0, tzinfo=UTC)
    tse = F.tse_days(F.first_day(weekdays_closed), F.ready_until(now), weekdays_closed)
    added = F.add_days(st, tse, now, getter, log=lambda s: None)
    assert added[0] == "2026-12-14" and st["days"]["2026-12-14"]["missing"] == "値が無い" and added[-1] == "2026-12-25"


def fake_trade(p):
    return {"j": 0, "side": -1, "e": 50000.0, "x": 359, "p": float(p), "kind": N.END_K, "prev": []}


def feed(st, ps, start=dt.date(2027, 1, 4)):
    d = start
    for p in ps:
        key = d.isoformat()
        st["days"][key] = {"move": 0.001, "live": 360, "trades": {"S": fake_trade(p)}, "signal": True}
        F.after_day(st, key, ["S"])
        d += dt.timedelta(days=1)


def test_interim_stops_only_when_clearly_negative():
    rng = np.random.default_rng(3)
    st = F.empty_state()
    feed(st, list(-150 + rng.normal(0, 150, 30)))
    vd = st["verdicts"]["S"]
    assert vd["status"] == "stop" and vd["n"] == 25 and vd["hi"] < 0 and "見張り" in vd["reason"]
    st2 = F.empty_state()
    feed(st2, [250.0, -270.0] * 20)                                     # 少しマイナスでも幅が0をまたぐ → 続ける
    assert "S" not in st2["verdicts"] and [x["n"] for x in st2["interim"]] == [25]


def test_judged_once_at_fifty():
    rng = np.random.default_rng(4)
    st = F.empty_state()
    feed(st, list(220 + rng.normal(0, 300, 70)))
    vd = st["verdicts"]["S"]
    assert vd["n"] == 50 and vd["status"] == "plus" and vd["lo"] > 0 and F.done(st)
    assert abs(vd["yen"] - np.mean([st["days"][d]["trades"]["S"]["p"] - 6 for d in sorted(st["days"])[:50]])) < 1e-9
    st2 = F.empty_state()
    feed(st2, list(5 + rng.normal(0, 300, 50)))
    assert st2["verdicts"]["S"]["status"] == "stop" and st2["verdicts"]["S"]["n"] == 50


def test_runs_group_consecutive_days():
    st = F.empty_state()
    for d, p in (("2027-01-04", 100), ("2027-01-05", -200), ("2027-01-07", 300)):
        st["days"][d] = {"move": 0.0, "live": 360, "trades": {"S": fake_trade(p)}}
    st["days"]["2027-01-06"] = {"move": 0.0, "live": 360, "trades": {}}
    assert len(F.runs_of(st)) == 2


def test_main_needs_the_fingerprint_and_writes_outputs():
    days, B, files = world()
    with tempfile.TemporaryDirectory() as tmp:
        sj, sm = os.path.join(tmp, "f.json"), os.path.join(tmp, "f.md")
        kw = dict(now_utc=dt.datetime(2026, 12, 23, 3, 0, tzinfo=UTC), getter=files.get, closed=weekdays_closed,
                  state=sj, out_md=sm, root=tmp)
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write("## NR6F\n指紋なし\n")
        try:
            F.main([], **kw)
            raise AssertionError("指紋が無いのに数えた")
        except SystemExit:
            pass
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NR6F\n道具の指紋 `{F.code_sha()[:12]}`\n")
        F.main([], **kw)
        st = json.load(open(sj, encoding="utf-8"))
        assert st["registered"] == "NR6F" and st["kind"] == "forward" and st["unit"] == "pct" and st["goal"] == 50
        assert st["progress"] == {"S": F.measure(st)["n"]} and st["progress"]["S"] >= 1 and max(st["days"]) == "2026-12-22"
        md = open(sm, encoding="utf-8").read()
        assert "投資助言ではありません" in md and "観察中" in md and "紙の上で数えるだけ" in md and "売り" in md
        F.main([], **dict(kw, now_utc=dt.datetime(2026, 12, 23, 4, 0, tzinfo=UTC)))
        st2 = json.load(open(sj, encoding="utf-8"))
        assert st2["days"] == st["days"] and len(st2["runs"]) == 2
        json.dump(dict(st2, fwd_start="2026-12-01"), open(sj, "w", encoding="utf-8"))
        try:
            F.main([], **kw)
            raise AssertionError("開始日が違う記録を上書きした")
        except SystemExit:
            pass


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-streak-forward.yml", encoding="utf-8").read()
    assert "python nikkei_streak_forward.py" in wf and "python verified_list.py" in wf and "schedule:" in wf
    assert "nikkei-streak-forward.json nikkei-streak-forward.md verified-list.md" in wf and "tests/test_nikkei_streak_forward.py" in wf
    import check_site_consistency as C
    assert {"nikkei-streak-forward.json", "nikkei-streak-forward.md"} <= set(C.SYNC_FORBIDDEN)
    assert '"nikkei-streak-forward.yml", 24 * 4' in open("check_automation_health.py", encoding="utf-8").read()
    import verified_list as V
    assert any(s[0] == "nikkei-streak-forward.json" and s[2] == "NR6F" for s in V.SOURCES)
    import research_map as R
    assert R.STREAK_FWD == "nikkei-streak-forward.json"
    assert "nikkei-streak-forward.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
