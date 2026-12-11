# -*- coding: utf-8 -*-
"""NR8F（nikkei_nr8_forward.py）のテスト。2026-12-12 新設。値動きは作り物。

確かめること＝①入る日・入る足・向き・出る足・損益は NR8 の contexts・simulate とまったく同じ数字（祝日の週・抜けた日を含む・
NR8 の 74 の入口ぜんぶで比べる）②腕は NR8 の run が選んだ5つ（出力があればそれと同じ）③登録の前の週は要約だけ記録して取引は数えない
④古い順に・一度記録した日は数え直さない・その日の1分足がまだ無ければ待つ（10日を過ぎたら「足りない日」）
⑤腕ごとに200回で1回だけ判定・50／100／150回ははっきりマイナスのときだけ止める・3年たったら判定（60回より少なければ回数が足りない）
⑥登録の文に指紋が無ければ数えない・開始日か腕が違う記録は上書きしない ⑦登録。

実行:  python tests/test_nikkei_nr8_forward.py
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
import nikkei_entry_search as E  # noqa: E402
import nikkei_entry_search4 as S  # noqa: E402
import nikkei_nr8_forward as F  # noqa: E402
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


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR8F 日経225" in text
    sec = text.split("## NR8F 日経225")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert F.CODE_FILES == ("nikkei_nr8_forward.py", "nikkei_entry_search4.py", "nikkei_entry_search.py", "nikkei_width_lab.py",
                            "nikkei_random_lab.py")
    assert F.ARMS == (("A1", "ZFo", "E0"), ("A2", "FFL", "E0"), ("A3", "RN500o", "E5"), ("A4", "ZC21010o", "E1"), ("A5", "RC1000o", "E4"))
    assert (F.FWD_START, F.GOAL_N, F.YEARS, F.MIN_N, F.CHECKS, F.RETRY_DAYS, F.COST) == ("2026-12-14", 200, 3, 60, (50, 100, 150), 10, 6.0)
    assert F.ZJ == S.FWD_Z == 2.3263 and F.ZS == S.FWD_STOP_Z and set(F.BACKTEST) == {a for a, _, _ in F.ARMS}
    for a, r, e in F.ARMS:
        assert f"{r}-{e}" in sec, (r, e)
    for w in ("2026-12-14", "200回", "3年", "60回", "0.05÷5", "50・100・150", "上の端", "10日", "6円", "デモ", "morning_brief",
              "12/7", "見込み"):
        assert w in sec, w
    if os.path.exists("nikkei-entry-search4.json"):                      # NR8 の run の出力と同じ腕
        d = json.load(open("nikkei-entry-search4.json", encoding="utf-8"))
        if d.get("stage") == "done":
            assert [f"{r}-{e}" for _, r, e in F.ARMS] == d["result"]["picks"]


def test_first_day_and_end():
    assert F.first_day(closed) == dt.date(2026, 12, 7) and F.end_day() == dt.date(2029, 12, 14)
    saved = F.FWD_START
    try:
        F.FWD_START = "2027-01-12"                                       # 1/11 が休み＝前の週は 1/4〜1/8
        assert F.first_day(closed) == dt.date(2027, 1, 4)
        F.FWD_START = "2027-01-05"                                       # 前の日は 1/4（同じ週の月曜）＝その週の最初から
        assert F.first_day(closed) == dt.date(2027, 1, 4)
    finally:
        F.FWD_START = saved


def test_same_numbers_as_nr8_for_every_entry():
    drop = (14,)                                                         # 12-21 の1分足が無い（NR8 では数える日に入らない日）
    days, files, grids = world(drop=drop)
    keep = [d for d in days if d in grids]
    B = {"dates": np.array([N.ymd(d) for d in keep], dtype=np.int64)}
    for i, f in enumerate(("o", "h", "l", "c", "v")):
        B[f] = np.array([grids[d][i] for d in keep])
    use = list(range(len(keep)))
    dates, xs = S.contexts(B, use, days)
    R = S.simulate(B, use, xs)
    every = tuple((f"X{k}", r, e) for k, (r, e) in enumerate((r[0], "E3" if k % 2 else "E5") for k, r in enumerate(S.RULES)))
    with arms(every, checks=(), goal=10 ** 6):
        st = F.empty_state()
        now = dt.datetime.combine(days[-1] + dt.timedelta(days=1), dt.time(3, 0), tzinfo=UTC)
        F.add_days(st, now, files.get, closed, log=lambda s: None)
        assert st["days"]["2026-12-21"]["missing"] == "値が無い" and st["days"]["2026-12-21"]["stats"] is None
        assert min(st["days"]) == "2026-12-07" and max(st["days"]) == days[-1].isoformat()
        n_cmp, fams = 0, set()
        for di, d in enumerate(dates[:-1]):                              # 最後の日は NR8 では「週の最後の日か」が決まらない
            rec = st["days"].get(d.isoformat())
            if d.isoformat() < F.FWD_START:
                assert rec is None or (rec.get("pre") and rec["trades"] == {})
                continue
            for a, r, e in every:
                rr, t = R[(r, e)], rec["trades"].get(a)
                if rr["side"][di] == 0:
                    assert t is None, (d, r)
                    continue
                n_cmp += 1
                fams.add(r[0])
                assert (t["j"], t["side"], t["x"], t["kind"]) == (rr["j"][di], rr["side"][di], rr["x"][di], rr["kind"][di]), (d, r)
                assert abs(t["p"] - rr["p"][di]) < 1e-3 and abs(t["e"] - rr["e"][di]) < 1e-3
        assert n_cmp > 500 and fams == {"Y", "R", "W", "Z", "F"}, (n_cmp, fams)
        # 12-21 が抜けたので、12-22 は「前の日」が無い（NR8 と同じ）・12-28（週の最初）の前の週の始まりは 12-21＝前の週の動きも無い
        assert st["days"]["2026-12-22"]["ctx"]["prev"] is False and st["days"]["2026-12-28"]["ctx"]["wk"] is None
        assert st["days"]["2027-01-04"]["ctx"]["fow"] and st["days"]["2027-01-04"]["ctx"]["wk"] is not None
        assert st["days"]["2026-12-30"]["ctx"]["low"] and st["days"]["2027-02-10"]["ctx"]["low"] is False   # 12-31 休み・2/11 は水曜


def test_pre_week_records_stats_but_never_trades():
    days, files, grids = world()
    with arms(F.ARMS):
        st = F.empty_state()
        now = dt.datetime(2026, 12, 15, 3, 0, tzinfo=UTC)                # 12-14 まで
        added = F.add_days(st, now, files.get, closed, log=lambda s: None)
        assert added == ["2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-14"]
        for d in added[:5]:
            assert st["days"][d]["pre"] and st["days"][d]["trades"] == {} and st["days"][d]["stats"] and "ctx" not in st["days"][d]
        g = grids[dt.date(2026, 12, 11)]
        assert abs(st["days"]["2026-12-11"]["stats"]["cl"] - float(g[3][-1])) < 1e-6
        c14 = st["days"]["2026-12-14"]["ctx"]
        assert c14["prev"] and c14["fow"] and not c14["low"] and c14["wk"] is not None
        w = st["days"]
        assert abs(c14["wk"] - (w["2026-12-11"]["stats"]["cl"] / w["2026-12-07"]["stats"]["op"] - 1)) < 1e-9


def test_add_days_in_order_waits_and_never_recounts():
    days, files, grids = world()
    with arms(F.ARMS):
        st = F.empty_state()
        asked = []
        late = lambda d: (asked.append(d), b"")[1]                      # noqa: E731  まだ出ていない
        now = dt.datetime(2026, 12, 17, 3, 0, tzinfo=UTC)
        assert F.add_days(st, now, late, closed, log=lambda s: None) == [] and asked == [dt.date(2026, 12, 7)]
        added = F.add_days(st, now, files.get, closed, log=lambda s: None)
        assert added[-3:] == ["2026-12-14", "2026-12-15", "2026-12-16"]
        assert F.add_days(st, now, files.get, closed, log=lambda s: None) == []          # 数え直さない
        snap = json.dumps(st["days"], sort_keys=True)
        assert F.add_days(st, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files.get, closed, log=lambda s: None) == ["2026-12-17"]
        assert json.dumps({k: v for k, v in st["days"].items() if k != "2026-12-17"}, sort_keys=True) == snap


def test_missing_after_ten_days_then_moves_on():
    days, files, grids = world()
    getter = lambda d: b"" if d == dt.date(2026, 12, 14) else files.get(d)   # noqa: E731
    with arms(F.ARMS):
        st = F.empty_state()
        F.add_days(st, dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC), getter, closed, log=lambda s: None)    # 12-24 まで＝12-14 から10日
        assert max(st["days"]) == "2026-12-11"
        added = F.add_days(st, dt.datetime(2026, 12, 26, 3, 0, tzinfo=UTC), getter, closed, log=lambda s: None)
        assert added[0] == "2026-12-14" and st["days"]["2026-12-14"]["missing"] == "値が無い" and added[-1] == "2026-12-25"
        assert st["days"]["2026-12-15"]["ctx"]["prev"] is False


def fake_trade(p, e=50000.0):
    return {"j": 0, "side": 1, "e": e, "x": 359, "p": float(p), "kind": N.END_K}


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
        feed(st, "A1", list(-120 + rng.normal(0, 200, 80)))
        vd = st["verdicts"]["A1"]
        assert vd["status"] == "stop" and vd["n"] == 50 and "見張り" in vd["reason"] and "A2" not in st["verdicts"]
        feed(st, "A2", [250.0, -270.0] * 80)                             # 少しマイナスでも幅が0をまたぐ → 続ける
        assert "A2" not in st["verdicts"] and [x["n"] for x in st["interim"] if x["arm"] == "A2"] == [50, 100, 150]
        assert not F.done(st)


def test_judged_once_at_two_hundred():
    rng = np.random.default_rng(4)
    with arms(F.ARMS):
        st = F.empty_state()
        feed(st, "A3", list(120 + rng.normal(0, 400, 260)))
        vd = st["verdicts"]["A3"]
        assert vd["n"] == 200 and vd["status"] == "plus" and vd["t"] > 2.3263 and vd["lo"] > 0 and vd["p"] < 0.01
        z = rng.normal(0, 1, 200)
        z = (z - z.mean()) / z.std(ddof=1)
        feed(st, "A4", list(6 + 500 * (2.0 / np.sqrt(200) + z)))         # t＝2.0（片側 p ≈ 0.023）＝0.05÷5 には届かない
        v4 = st["verdicts"]["A4"]
        assert v4["status"] == "stop" and abs(v4["t"] - 2.0) < 1e-6 and "偶然" in v4["reason"]
        feed(st, "A5", list(-6 + 500 * (-0.5 / np.sqrt(200) + z)))       # 50回の見張りでは止まらないが平均はマイナス
        assert st["verdicts"]["A5"]["reason"] == "✕ 費用後マイナス" or "見張り" in st["verdicts"]["A5"]["reason"]


def test_three_years_then_judged_with_what_is_there():
    days, files, grids = world()
    with arms(F.ARMS):
        st = F.empty_state()
        feed(st, "A1", [80.0, 120.0] * 40, start=dt.date(2027, 1, 4))    # 80回
        feed(st, "A2", [30.0] * 20, start=dt.date(2027, 1, 4))           # 20回
        for d in days:
            st["days"].setdefault(d.isoformat(), {"stats": None, "live": 360, "trades": {}})
        saved = F.FWD_START
        F.FWD_START = "2023-12-11"                                       # 3年たった日＝2026-12-11
        try:
            getter = lambda d: files.get(d) if d.isoformat() not in st["days"] else b""   # noqa: E731
            st["days"].pop("2026-12-11", None)
            F.add_days(st, dt.datetime(2026, 12, 12, 3, 0, tzinfo=UTC), getter, closed, log=lambda s: None)
        finally:
            F.FWD_START = saved
        v1, v2 = st["verdicts"]["A1"], st["verdicts"]["A2"]
        assert v1["decided_on"] == "2026-12-11" and v1["n"] == 80 and v1["status"] == "plus"
        assert v2["n"] == 20 and v2["status"] == "stop" and "回数が足りない" in v2["reason"]
        assert all(a in st["verdicts"] for a, _, _ in F.ARMS) and F.done(st) and "2026-12-11" not in st["days"]


def test_main_needs_the_fingerprint_and_writes_outputs():
    days, files, grids = world()
    with tempfile.TemporaryDirectory() as tmp:
        sj, sm = os.path.join(tmp, "f.json"), os.path.join(tmp, "f.md")
        kw = dict(now_utc=dt.datetime(2026, 12, 24, 3, 0, tzinfo=UTC), getter=files.get, closed=closed, state=sj, out_md=sm, root=tmp)
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write("## NR8F\n指紋なし\n")
        try:
            F.main([], **kw)
            raise AssertionError("指紋が無いのに数えた")
        except SystemExit:
            pass
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NR8F\n道具の指紋 `{F.code_sha()[:12]}`\n")
        F.main([], **kw)
        st = json.load(open(sj, encoding="utf-8"))
        assert st["registered"] == "NR8F" and st["kind"] == "forward" and st["unit"] == "pct" and st["goal"] == 200
        assert st["arms"] == {"A1": "ZFo-E0", "A2": "FFL-E0", "A3": "RN500o-E5", "A4": "ZC21010o-E1", "A5": "RC1000o-E4"}
        assert set(st["titles"]) == set(st["arms"]) and max(st["days"]) == "2026-12-23"
        assert st["progress"] == {a: F.measure(st, a)["n"] for a in st["arms"]} and sum(st["progress"].values()) >= 3
        md = open(sm, encoding="utf-8").read()
        assert "投資助言ではありません" in md and "観察中" in md and "紙の上で数えるだけ" in md and "A2" in md
        F.main([], **dict(kw, now_utc=dt.datetime(2026, 12, 24, 4, 0, tzinfo=UTC)))
        st2 = json.load(open(sj, encoding="utf-8"))
        assert st2["days"] == st["days"] and len(st2["runs"]) == 2
        for bad in (dict(st2, fwd_start="2026-12-01"), dict(st2, arms={"A1": "FFS-E0"})):
            json.dump(bad, open(sj, "w", encoding="utf-8"))
            try:
                F.main([], **kw)
                raise AssertionError("開始日か腕が違う記録を上書きした")
            except SystemExit:
                pass


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-nr8-forward.yml", encoding="utf-8").read()
    assert "python nikkei_nr8_forward.py" in wf and "python verified_list.py" in wf and "schedule:" in wf
    assert "nikkei-nr8-forward.json nikkei-nr8-forward.md verified-list.md" in wf and "tests/test_nikkei_nr8_forward.py" in wf
    import check_site_consistency as C
    assert {"nikkei-nr8-forward.json", "nikkei-nr8-forward.md"} <= set(C.SYNC_FORBIDDEN)
    assert '"nikkei-nr8-forward.yml", 24 * 4' in open("check_automation_health.py", encoding="utf-8").read()
    import verified_list as V
    assert any(s[0] == "nikkei-nr8-forward.json" and s[2] == "NR8F" for s in V.SOURCES)
    import research_map as R
    assert R.NR8_FWD == "nikkei-nr8-forward.json"
    assert "nikkei-nr8-forward.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
