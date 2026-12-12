# -*- coding: utf-8 -*-
"""NR9F（nikkei_nr9_forward.py）のテスト。2026-12-12 新設。値動きは作り物。

確かめること＝①入る日・向き・入った値・出る足・損益は NR9 の simulate とまったく同じ数字（祝日・金曜・抜けた日を含む・
NR9 の 42 の入口ぜんぶ×出口5つで比べる）②腕は NR9 の run が選んだ5つ（出力があればそれと同じ）③登録の前の東証の日は要約だけ記録して取引は数えない
④金曜と次の日が休みの日は持たない・次の日が「足りない日」ならその晩は数えない ⑤古い順に・一度記録した日は数え直さない・
その日の1分足がまだ無ければ待つ（10日を過ぎたら「足りない日」）⑥腕ごとに200回で1回だけ判定・50／100／150回ははっきりマイナスのときだけ止める・
3年たったら（その前の晩の取引を出してから）判定 ⑦登録の文に指紋が無ければ数えない・開始日か腕が違う記録は上書きしない ⑧登録。

実行:  python tests/test_nikkei_nr9_forward.py
"""
import contextlib
import datetime as dt
import json
import lzma
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_entry_search5 as S  # noqa: E402
import nikkei_nr9_forward as F  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402
import test_nikkei_entry_search as TE  # noqa: E402
import test_nikkei_nyup_forward as TF  # noqa: E402

UTC = dt.timezone.utc
HOL = {dt.date(2026, 12, 31), dt.date(2027, 1, 1), dt.date(2027, 1, 11), dt.date(2027, 2, 11)}


def closed(d):
    return d.weekday() >= 5 or d in HOL


def world(n=70, seed=7, drop=()):
    """2026-12-01 からの東証の日（作り物の休み HOL）n 日の作り物の1分足 → (日の並び, Dukascopy の形のファイル, ファイルから読んだ1分足)"""
    days = [d for d in T.weekdays(dt.date(2026, 12, 1), n + 10) if not closed(d)][:n]
    B = TE.gapped_bars(days, seed=seed)
    files = {d: TF.bi5(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]) for k, d in enumerate(days) if k not in drop}
    grids = {d: N.day_grid(lzma.decompress(b)) for d, b in files.items()}
    return days, files, grids


@contextlib.contextmanager
def arms(a, checks=None, goal=None):
    saved = (F.ARMS, F.CHECKS, F.GOAL_N)
    F.ARMS = a
    F.CHECKS = F.CHECKS if checks is None else checks
    F.GOAL_N = F.GOAL_N if goal is None else goal
    try:
        yield
    finally:
        F.ARMS, F.CHECKS, F.GOAL_N = saved


def quiet(_):
    return None


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR9F 日経225" in text
    sec = text.split("## NR9F 日経225")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert F.CODE_FILES == ("nikkei_nr9_forward.py", "nikkei_entry_search5.py", "nikkei_entry_search4.py", "nikkei_entry_search.py",
                            "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert F.ARMS == (("A1", "W1L", "X0"), ("A2", "G05a", "X0"), ("A3", "G00a", "X0"), ("A4", "D05da", "X1"), ("A5", "D10ba", "X1"))
    assert (F.FWD_START, F.GOAL_N, F.YEARS, F.MIN_N, F.CHECKS, F.RETRY_DAYS, F.COST) == ("2026-12-14", 200, 3, 60, (50, 100, 150), 10, 14.0)
    assert F.ZJ == S.FWD_Z == 2.3263 and F.ZS == S.FWD_STOP_Z and set(F.BACKTEST) == {a for a, _, _ in F.ARMS}
    for a, r, e in F.ARMS:
        assert f"{r}-{e}" in sec, (r, e)
    for w in ("2026-12-14", "200回", "3年", "60回", "0.05÷5", "50・100・150", "上の端", "10日", "14円", "デモ", "morning_brief",
              "12/11", "見込み", "金曜", "次の日が休み", "足りない日", "夜"):
        assert w in sec, w
    if os.path.exists("nikkei-entry-search5.json"):                      # NR9 の run の出力と同じ腕
        d = json.load(open("nikkei-entry-search5.json", encoding="utf-8"))
        if d.get("stage") == "done":
            assert [f"{r}-{e}" for _, r, e in F.ARMS] == d["result"]["picks"]


def test_first_day_and_end():
    assert F.first_day(closed) == dt.date(2026, 12, 11) and F.end_day() == dt.date(2029, 12, 14)
    saved = F.FWD_START
    try:
        F.FWD_START = "2027-01-12"                                       # 1/11 が休み＝前の東証の日は 1/8（金）
        assert F.first_day(closed) == dt.date(2027, 1, 8)
    finally:
        F.FWD_START = saved


def every_arm():
    """NR9 の 42 の入口ぜんぶ（出口は順に X0〜X4）を腕にする"""
    return tuple((f"Z{k}", r[0], S.EXITS[k % len(S.EXITS)][0]) for k, r in enumerate(S.RULES))


def test_same_numbers_as_nr9_for_every_entry():
    drop = (14,)                                                         # 12-21 の1分足が無い（NR9 では数える日に入らない日）
    days, files, grids = world(drop=drop)
    keep = [d for d in days if d in grids]
    B = {"dates": np.array([N.ymd(d) for d in keep], dtype=np.int64)}
    for i, f in enumerate(("o", "h", "l", "c", "v")):
        B[f] = np.array([grids[d][i] for d in keep])
    use = list(range(len(keep)))
    R, dates, pr = S.simulate(B, use, days)
    every = every_arm()
    with arms(every, checks=(), goal=10 ** 6):
        st = F.empty_state()
        now = dt.datetime.combine(days[-1] + dt.timedelta(days=1), dt.time(3, 0), tzinfo=UTC)
        F.add_days(st, now, files.get, closed, log=quiet)
        assert st["days"]["2026-12-21"]["missing"] == "値が無い" and st["days"]["2026-12-21"]["stats"] is None
        assert st["days"]["2026-12-18"].get("night") == "weekend" and "pending" not in st["days"]["2026-12-18"]
        assert min(st["days"]) == "2026-12-11" and max(st["days"]) == days[-1].isoformat()
        n_cmp, fams, exits = 0, set(), set()
        for di, d in enumerate(dates):
            rec = st["days"].get(d.isoformat())
            if d.isoformat() < F.FWD_START:
                assert rec is None or (rec.get("pre") and rec["trades"] == {} and "pending" not in rec)
                continue
            for a, r, e in every:
                rr, t = R[(r, e)], rec["trades"].get(a)
                if rr["side"][di] == 0:
                    assert t is None, (d, r, e)
                    continue
                n_cmp += 1
                fams.add(r[0])
                exits.add(e)
                assert t is not None, (d, r, e)
                assert (t["side"], t["x"], t["kind"], t["tc"] == "H") == (rr["side"][di], rr["x"][di], rr["kind"][di], bool(rr["t"][di])), (d, r)
                assert abs(t["p"] - rr["p"][di]) < 2e-3 and abs(t["e"] - rr["e"][di]) < 1e-3, (d, r, t, rr["p"][di])
                assert t["out"] == dates[pr[di][0]].isoformat()
        assert n_cmp > 500 and fams == {"O", "D", "L", "K", "G", "W"} and exits == {"X0", "X1", "X2", "X3", "X4"}, (n_cmp, fams, exits)
        # 12-18（金）は週末・12-30 は次の日が休み・12-21 が抜けた＝12-18 の前の晩は無し・12-22 は「前の日」が無い（窓の入口は入らない）
        assert st["days"]["2026-12-30"]["night"] == "holiday" and st["days"]["2026-12-30"]["trades"] == {}
        assert st["days"]["2026-12-22"]["ctx"]["prev"] is False
        assert not any(a for a, r, _ in every if r[0] == "G" and a in st["days"]["2026-12-22"]["trades"])
        assert not any(st["days"][k].get("pending") for k in st["days"] if k < days[-1].isoformat())


def test_pre_day_records_stats_then_monday_night_is_held_and_settled():
    days, files, grids = world()
    with arms(F.ARMS):
        st = F.empty_state()
        added = F.add_days(st, dt.datetime(2026, 12, 15, 3, 0, tzinfo=UTC), files.get, closed, log=quiet)    # 12-14 まで
        assert added == ["2026-12-11", "2026-12-14"]
        p11 = st["days"]["2026-12-11"]
        assert p11["pre"] and p11["trades"] == {} and "pending" not in p11 and p11["stats"]
        g = grids[dt.date(2026, 12, 11)]
        assert abs(p11["stats"]["cl"] - float(g[3][-1])) < 1e-6
        r14 = st["days"]["2026-12-14"]
        c14 = float(grids[dt.date(2026, 12, 14)][3][-1])
        assert r14["night"] == "" and r14["pending"]["A1"] == {"side": 1, "tc": "C", "e": c14} and r14["trades"] == {}   # 月曜の 14:59 に買い
        assert F.measure(st, "A1")["n"] == 0
        added = F.add_days(st, dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC), files.get, closed, log=quiet)
        assert added == ["2026-12-15"] and "pending" not in st["days"]["2026-12-14"]
        t = st["days"]["2026-12-14"]["trades"]["A1"]
        o15 = grids[dt.date(2026, 12, 15)][0]
        assert t["out"] == "2026-12-15" and t["x"] == 0 and abs(t["p"] - (float(o15[0]) - c14)) < 2e-3
        assert "A1" not in st["days"]["2026-12-15"].get("pending", {})                                   # 火曜は入らない
        assert F.measure(st, "A1")["n"] == 1


def test_add_days_in_order_waits_and_never_recounts():
    days, files, grids = world()
    with arms(F.ARMS):
        st = F.empty_state()
        asked = []
        late = lambda d: (asked.append(d), b"")[1]                      # noqa: E731  まだ出ていない
        now = dt.datetime(2026, 12, 17, 3, 0, tzinfo=UTC)
        assert F.add_days(st, now, late, closed, log=quiet) == [] and asked == [dt.date(2026, 12, 11)]
        added = F.add_days(st, now, files.get, closed, log=quiet)
        assert added == ["2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16"]
        assert F.add_days(st, now, files.get, closed, log=quiet) == []                   # 数え直さない
        snap = json.dumps({k: v for k, v in st["days"].items() if k != "2026-12-16"}, sort_keys=True)
        assert F.add_days(st, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files.get, closed, log=quiet) == ["2026-12-17"]
        assert json.dumps({k: v for k, v in st["days"].items() if k not in ("2026-12-16", "2026-12-17")}, sort_keys=True) == snap


def test_missing_next_day_drops_the_night():
    days, files, grids = world()
    getter = lambda d: b"" if d == dt.date(2026, 12, 15) else files.get(d)   # noqa: E731
    with arms(F.ARMS):
        st = F.empty_state()
        F.add_days(st, dt.datetime(2026, 12, 26, 3, 0, tzinfo=UTC), getter, closed, log=quiet)        # 12-25 まで＝12-15 から10日
        assert max(st["days"]) == "2026-12-14" and st["days"]["2026-12-14"]["pending"]
        added = F.add_days(st, dt.datetime(2026, 12, 27, 3, 0, tzinfo=UTC), getter, closed, log=quiet)
        assert added[0] == "2026-12-15" and st["days"]["2026-12-15"]["missing"] == "値が無い"
        r14 = st["days"]["2026-12-14"]
        assert "pending" not in r14 and r14["trades"] == {} and "A1" in r14["dropped"]["arms"] and r14["dropped"]["why"] == "next_missing"
        assert "pending" not in st["days"]["2026-12-15"] and st["days"]["2026-12-16"]["ctx"]["prev"] is False
        assert not {"A2", "A3"} & set(st["days"]["2026-12-16"].get("pending", {})) | set(st["days"]["2026-12-16"]["trades"])


def fake_trade(p, e=50000.0):
    return {"side": 1, "tc": "C", "e": e, "out": "", "x": 0, "p": float(p), "kind": N.END_K}


def feed(st, arm, ps, start=dt.date(2027, 1, 4)):
    d = start
    for p in ps:
        key = d.isoformat()
        rec = st["days"].setdefault(key, {"stats": None, "live": 360, "trades": {}})
        rec["trades"][arm] = fake_trade(p)
        F.after_day(st, key, [arm])
        d += dt.timedelta(days=1)


def test_interim_stops_only_when_clearly_negative():
    rng = np.random.default_rng(3)
    with arms(F.ARMS):
        st = F.empty_state()
        feed(st, "A1", list(-300 + rng.normal(0, 400, 80)))
        vd = st["verdicts"]["A1"]
        assert vd["status"] == "stop" and vd["n"] == 50 and "見張り" in vd["reason"] and "A2" not in st["verdicts"]
        feed(st, "A2", [500.0, -520.0] * 80)                             # 少しマイナスでも幅が0をまたぐ → 続ける
        assert "A2" not in st["verdicts"] and [x["n"] for x in st["interim"] if x["arm"] == "A2"] == [50, 100, 150]
        assert not F.done(st)


def test_judged_once_at_two_hundred():
    rng = np.random.default_rng(4)
    with arms(F.ARMS):
        st = F.empty_state()
        feed(st, "A3", list(200 + rng.normal(0, 500, 260)))
        vd = st["verdicts"]["A3"]
        assert vd["n"] == 200 and vd["status"] == "plus" and vd["t"] > 2.3263 and vd["lo"] > 0 and vd["p"] < 0.01
        z = rng.normal(0, 1, 200)
        z = (z - z.mean()) / z.std(ddof=1)
        feed(st, "A4", list(14 + 500 * (2.0 / np.sqrt(200) + z)))        # t＝2.0（片側 p ≈ 0.023）＝0.05÷5 には届かない
        v4 = st["verdicts"]["A4"]
        assert v4["status"] == "stop" and abs(v4["t"] - 2.0) < 1e-6 and "偶然" in v4["reason"]
        feed(st, "A5", list(14 + 500 * (-0.5 / np.sqrt(200) + z)))       # 50回の見張りでは止まらないが平均はマイナス
        assert st["verdicts"]["A5"]["reason"] == "✕ 費用後マイナス" or "見張り" in st["verdicts"]["A5"]["reason"]


def test_three_years_settles_the_last_night_then_judges():
    days, files, grids = world()
    saved = F.end_day
    with arms(F.ARMS):
        st = F.empty_state()
        feed(st, "A1", [80.0, 120.0] * 40, start=dt.date(2030, 1, 6))    # 80回（日付は数える日の外＝並びだけ）
        feed(st, "A2", [30.0] * 20, start=dt.date(2030, 1, 6))           # 20回
        F.end_day = lambda: dt.date(2026, 12, 15)                        # noqa: E731  3年たった日＝12-15 とみなす
        try:
            F.add_days(st, dt.datetime(2026, 12, 20, 3, 0, tzinfo=UTC), files.get, closed, log=quiet)
        finally:
            F.end_day = saved
        v1, v2 = st["verdicts"]["A1"], st["verdicts"]["A2"]
        assert st["days"]["2026-12-14"]["trades"]["A1"]["out"] == "2026-12-15"      # 3年の日の前の晩（月曜の買い）を出してから判定
        assert v1["decided_on"] == "2026-12-15" and v1["n"] == 81 and v1["status"] == "plus"
        assert v2["status"] == "stop" and "回数が足りない" in v2["reason"]
        assert F.done(st) and max(k for k in st["days"] if k < "2030") == "2026-12-15" and "pending" not in st["days"]["2026-12-15"]


def test_main_needs_the_fingerprint_and_writes_outputs():
    days, files, grids = world()
    with tempfile.TemporaryDirectory() as tmp:
        sj, sm = os.path.join(tmp, "f.json"), os.path.join(tmp, "f.md")
        kw = dict(now_utc=dt.datetime(2026, 12, 24, 3, 0, tzinfo=UTC), getter=files.get, closed=closed, state=sj, out_md=sm, root=tmp)
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write("## NR9F\n指紋なし\n")
        try:
            F.main([], **kw)
            raise AssertionError("指紋が無いのに数えた")
        except SystemExit:
            pass
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NR9F\n道具の指紋 `{F.code_sha()[:12]}`\n")
        F.main([], **kw)
        st = json.load(open(sj, encoding="utf-8"))
        assert st["registered"] == "NR9F" and st["kind"] == "forward" and st["unit"] == "pct" and st["goal"] == 200
        assert st["arms"] == {"A1": "W1L-X0", "A2": "G05a-X0", "A3": "G00a-X0", "A4": "D05da-X1", "A5": "D10ba-X1"}
        assert set(st["titles"]) == set(st["arms"]) and max(st["days"]) == "2026-12-23"
        assert st["progress"] == {a: F.measure(st, a)["n"] for a in st["arms"]} and st["progress"]["A1"] == 2
        md = open(sm, encoding="utf-8").read()
        assert "投資助言ではありません" in md and "観察中" in md and "紙の上で数えるだけ" in md and "金曜" in md and "W1L-X0" in md
        F.main([], **dict(kw, now_utc=dt.datetime(2026, 12, 24, 4, 0, tzinfo=UTC)))
        st2 = json.load(open(sj, encoding="utf-8"))
        assert st2["days"] == st["days"] and len(st2["runs"]) == 2
        for bad in (dict(st2, fwd_start="2026-12-01"), dict(st2, arms={"A1": "OCL-X0"})):
            json.dump(bad, open(sj, "w", encoding="utf-8"))
            try:
                F.main([], **kw)
                raise AssertionError("開始日か腕が違う記録を上書きした")
            except SystemExit:
                pass


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-nr9-forward.yml", encoding="utf-8").read()
    assert "python nikkei_nr9_forward.py" in wf and "python verified_list.py" in wf and "schedule:" in wf
    assert "nikkei-nr9-forward.json nikkei-nr9-forward.md verified-list.md" in wf and "tests/test_nikkei_nr9_forward.py" in wf
    import check_site_consistency as C
    assert {"nikkei-nr9-forward.json", "nikkei-nr9-forward.md"} <= set(C.SYNC_FORBIDDEN)
    assert '"nikkei-nr9-forward.yml", 24 * 4' in open("check_automation_health.py", encoding="utf-8").read()
    import verified_list as V
    assert any(s[0] == "nikkei-nr9-forward.json" and s[2] == "NR9F" for s in V.SOURCES)
    import research_map as R
    assert R.NR9_FWD == "nikkei-nr9-forward.json"
    assert "nikkei-nr9-forward.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
