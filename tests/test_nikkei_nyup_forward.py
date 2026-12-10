# -*- coding: utf-8 -*-
"""NR5F（nikkei_nyup_forward.py）のテスト。2026-12-10 新設。値動きも前の晩の値も作り物。

確かめること＝①決まりは NR5 の CD10ua-E1・CI10ua-E1 とまったく同じ数字（NR5 の simulate と比べる）
②合図は前の晩の変化が +1％ より大きいときだけ ③登録の次の日から・古い順に・一度数えた日は数え直さない・
合図の日の1分足がまだ無ければ待つ（10日を過ぎたら「足りない日」） ④100回で判定・途中ははっきりマイナスのときだけ止める
⑤登録の文に指紋が無ければ数えない ⑥登録。

実行:  python tests/test_nikkei_nyup_forward.py
"""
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
import nikkei_nyup_forward as F  # noqa: E402
import test_nikkei_random_lab as T  # noqa: E402
import test_nikkei_entry_search as TE  # noqa: E402

UTC = dt.timezone.utc


def bi5(o, h, lo, c, v):
    """作り物の1日（360本）→ Dukascopy の1分足のファイルの形（圧縮したバイト列）"""
    a = np.zeros(N.N_MIN, dtype=N.DT_BI5)
    a["t"] = np.arange(N.N_MIN) * 60
    for k, x in (("o", o), ("h", h), ("l", lo), ("c", c)):
        a[k] = np.round(np.asarray(x) * N.DIV).astype(np.uint32)
    a["v"] = np.asarray(v, dtype=np.float32)
    return lzma.compress(a.tobytes())


def weekdays_closed(d):
    return d.weekday() >= 5


def ny_rows(first, last, jumps):
    """平日の終値（ふだんは +0.1％ずつ・jumps＝{日付: 変化}）"""
    rows, d, c = [], first, 30000.0
    while d <= last:
        if d.weekday() < 5:
            c *= 1 + jumps.get(d, 0.001)
            rows.append((d, round(c, 4)))
        d += dt.timedelta(days=1)
    return rows


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR5F 日経225" in text
    sec = text.split("## NR5F 日経225")[1]
    assert F.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert F.CODE_FILES == ("nikkei_nyup_forward.py", "nikkei_entry_search.py", "nikkei_width_lab.py", "nikkei_random_lab.py")
    assert (F.FWD_START, F.GOAL_N, F.CHECKS, F.RETRY_DAYS, F.COST) == ("2026-12-11", 100, (25, 50, 75), 10, 6.0)
    assert abs(F.Z - 1.959964) < 1e-6 and F.N_Q == 2
    assert {a: v[:2] for a, v in F.ARMS.items()} == {"D": ("CD10ua", "E1"), "N": ("CI10ua", "E1")}
    for w in ("2026-12-11", "^DJI", "^IXIC", "+1％", "0.25％", "9:00", "14:59", "100回", "25・50・75", "上の端", "10日", "6円",
              "デモ", "粘り強く", "CD10ua-E1", "CI10ua-E1"):
        assert w in sec, w


def test_same_numbers_as_nr5():
    days = T.weekdays(dt.date(2021, 1, 4), 12)
    B = TE.gapped_bars(days, seed=8)
    use = list(range(len(days)))
    ny = [{"DJI": (0.012 if i % 3 == 0 else 0.002), "IXIC": (0.015 if i % 4 == 1 else -0.004)} for i in use]
    R = E.simulate(B, use, [None] * len(use), ny)
    for di, k in enumerate(use):
        g = (B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k])
        tr = F.trades_of(g, ny[di])
        assert sorted(tr) == sorted(F.signals(ny[di]))
        for arm, (rule, ex, key, _) in F.ARMS.items():
            r = R[(rule, ex)]
            if r["side"][di] == 0:
                assert arm not in tr
                continue
            t = tr[arm]
            assert (t["j"], t["x"], t["kind"], t["side"]) == (r["j"][di], r["x"][di], r["kind"][di], -1)
            assert abs(t["p"] - r["p"][di]) < 1e-3 and abs(t["e"] - r["e"][di]) < 1e-3 and t["chg"] == ny[di][key]


def test_signals_need_more_than_one_percent_up():
    assert F.signals({"DJI": 0.01, "IXIC": 0.0101}) == ["N"]
    assert F.signals({"DJI": 0.02, "IXIC": None}) == ["D"]
    assert F.signals({"DJI": -0.03, "IXIC": -0.02}) == [] and F.signals({}) == []


def test_day_bars_reads_the_file_and_waits_for_it():
    o, h, lo, c, v = TE.one_day()
    g = F.day_bars(dt.date(2026, 12, 11), getter=lambda d: bi5(o, h, lo, c, v))
    assert np.allclose(g[0], o) and np.allclose(g[3], c) and F.live_bars(g) == 359
    assert F.day_bars(dt.date(2026, 12, 11), getter=lambda d: b"") is None
    assert F.day_bars(dt.date(2026, 12, 11), getter=lambda d: "HTTP 503") == "HTTP 503"


def setup_world():
    first, last = dt.date(2026, 10, 1), dt.date(2027, 1, 29)
    jumps = {dt.date(2026, 12, 10): 0.015, dt.date(2026, 12, 3): 0.02}      # 12-11（金）の東京は合図・登録より前の 12-04 は数えない
    ny = {"DJI": ny_rows(first, last, jumps), "IXIC": ny_rows(first, last, {dt.date(2026, 12, 14): 0.013})}   # 12-15 は N
    days = T.weekdays(dt.date(2026, 12, 1), 40)
    B = TE.gapped_bars(days, seed=5)
    files = {d: bi5(B["o"][k], B["h"][k], B["l"][k], B["c"][k], B["v"][k]) for k, d in enumerate(days)}
    return ny, files


def test_add_days_in_order_waits_and_never_recounts():
    ny, files = setup_world()
    tse = F.tse_days("2026-12-01", dt.date(2027, 1, 20), weekdays_closed)
    st = F.empty_state()
    asked = []
    late = lambda d: (asked.append(d), b"")[1]                          # まだ出ていない
    added = F.add_days(st, tse, ny, dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC), late, log=lambda s: None)
    assert added == [] and st["days"] == {} and asked == [dt.date(2026, 12, 11)]   # 合図の 12-11 で待つ（先へ進まない）
    added = F.add_days(st, tse, ny, dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC), files.get, log=lambda s: None)
    assert added == ["2026-12-11", "2026-12-14", "2026-12-15"]          # 12-16 は Dukascopy の日がまだ締まっていない
    assert list(st["days"]["2026-12-11"]["trades"]) == ["D"] and st["days"]["2026-12-14"]["trades"] == {}
    assert list(st["days"]["2026-12-15"]["trades"]) == ["N"]
    assert abs(st["days"]["2026-12-11"]["ny"]["DJI"] - 0.015) < 1e-9
    again = F.add_days(st, tse, ny, dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC), files.get, log=lambda s: None)
    assert again == []                                                  # 数え直さない
    later = F.add_days(st, tse, ny, dt.datetime(2026, 12, 17, 1, 30, tzinfo=UTC), files.get, log=lambda s: None)
    assert later == ["2026-12-16"]
    assert all(d >= F.FWD_START for d in st["days"])


def test_missing_after_ten_days_then_moves_on():
    ny, files = setup_world()
    tse = F.tse_days("2026-12-01", dt.date(2027, 1, 20), weekdays_closed)
    st = F.empty_state()
    F.add_days(st, tse, ny, dt.datetime(2026, 12, 22, 3, 0, tzinfo=UTC), lambda d: b"", log=lambda s: None)
    assert st["days"] == {}                                             # 12-21 まで＝10日以内は待つ
    added = F.add_days(st, tse, ny, dt.datetime(2026, 12, 23, 3, 0, tzinfo=UTC), lambda d: b"", log=lambda s: None)
    assert added[0] == "2026-12-11" and st["days"]["2026-12-11"]["missing"] == "値が無い"
    assert st["days"]["2026-12-11"]["trades"] == {} and "2026-12-15" not in st["days"]   # 12-15（合図）はまだ待つ


def fake_trade(p):
    return {"j": 0, "side": -1, "e": 50000.0, "x": 30, "p": float(p), "kind": N.END_K, "chg": 0.012}


def feed(st, ps, arm="D", start=dt.date(2027, 1, 4)):
    d = start
    for p in ps:
        key = d.isoformat()
        st["days"][key] = {"ny": {}, "trades": {arm: fake_trade(p)}}
        F.after_day(st, key, [arm])
        d += dt.timedelta(days=1)


def test_interim_stops_only_when_clearly_negative():
    rng = np.random.default_rng(3)
    st = F.empty_state()
    feed(st, list(-60 + rng.normal(0, 60, 30)))                         # はっきりマイナス → 25回で止める
    vd = st["verdicts"]["D"]
    assert vd["status"] == "stop" and vd["n"] == 25 and vd["hi"] < 0 and "見張り" in vd["reason"]
    st2 = F.empty_state()
    feed(st2, [110.0, -126.0] * 49 + [110.0])                           # 少しマイナスでも幅が0をまたぐ → 続ける
    assert "D" not in st2["verdicts"] and [x["n"] for x in st2["interim"]] == [25, 50, 75]


def test_judged_once_at_one_hundred():
    rng = np.random.default_rng(4)
    st = F.empty_state()
    feed(st, list(40 + rng.normal(0, 100, 130)))
    vd = st["verdicts"]["D"]
    assert vd["n"] == 100 and vd["status"] == "plus" and vd["lo"] > 0 and vd["reason"] == "前向きでも費用後プラス"
    assert abs(vd["yen"] - np.mean([st["days"][d]["trades"]["D"]["p"] - 6 for d in sorted(st["days"])[:100]])) < 1e-9
    st2 = F.empty_state()
    feed(st2, list(2 + rng.normal(0, 100, 100)))
    assert st2["verdicts"]["D"]["status"] == "stop" and st2["verdicts"]["D"]["n"] == 100
    assert "N" not in st2["verdicts"] and not F.done(st2)


def test_main_needs_the_fingerprint_and_writes_outputs():
    ny, files = setup_world()
    with tempfile.TemporaryDirectory() as tmp:
        sj, sm = os.path.join(tmp, "f.json"), os.path.join(tmp, "f.md")
        kw = dict(now_utc=dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), ny_raw=ny, getter=files.get, closed=weekdays_closed,
                  state=sj, out_md=sm, root=tmp)
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write("## NR5F\n指紋なし\n")
        try:
            F.main([], **kw)
            raise AssertionError("指紋が無いのに数えた")
        except SystemExit:
            pass
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write(f"## NR5F\n道具の指紋 `{F.code_sha()[:12]}`\n")
        F.main([], **kw)
        st = json.load(open(sj, encoding="utf-8"))
        assert st["registered"] == "NR5F" and st["kind"] == "forward" and st["unit"] == "pct" and st["progress"] == {"D": 1, "N": 1}
        assert sorted(st["days"]) == ["2026-12-11", "2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17"] and len(st["runs"]) == 1
        md = open(sm, encoding="utf-8").read()
        assert "投資助言ではありません" in md and "| 2026-12-15 | N |" in md and "観察中" in md and "紙の上で数えるだけ" in md
        F.main([], **dict(kw, now_utc=dt.datetime(2026, 12, 18, 4, 0, tzinfo=UTC)))
        st2 = json.load(open(sj, encoding="utf-8"))
        assert st2["days"] == st["days"] and len(st2["runs"]) == 2       # 2回目は何も足さない
        bad = dict(st2, fwd_start="2026-12-01")
        json.dump(bad, open(sj, "w", encoding="utf-8"))
        try:
            F.main([], **kw)
            raise AssertionError("開始日が違う記録を上書きした")
        except SystemExit:
            pass


def test_ny_history_is_long_enough_for_the_fetch_helper():
    """追記①：pillar_lab.fetch は日足が50本より多いときだけ返す＝登録の日までに平日が十分ある始まりにする"""
    import pillar_lab as P
    import inspect
    assert "len(df) > 50" in inspect.getsource(P.fetch)
    n = len(T.weekdays(dt.date.fromisoformat(F.NY_START), 400))
    days = [d for d in T.weekdays(dt.date.fromisoformat(F.NY_START), 400) if d < dt.date(2026, 12, 10)]
    assert len(days) > 100 and n == 400


def test_workflow_and_registrations():
    wf = open(".github/workflows/nikkei-nyup-forward.yml", encoding="utf-8").read()
    assert "python nikkei_nyup_forward.py" in wf and "python verified_list.py" in wf and "schedule:" in wf
    assert "nikkei-nyup-forward.json nikkei-nyup-forward.md verified-list.md" in wf and "tests/test_nikkei_nyup_forward.py" in wf
    import check_site_consistency as C
    assert {"nikkei-nyup-forward.json", "nikkei-nyup-forward.md"} <= set(C.SYNC_FORBIDDEN)
    assert '"nikkei-nyup-forward.yml", 24 * 4' in open("check_automation_health.py", encoding="utf-8").read()
    import verified_list as V
    assert any(s[0] == "nikkei-nyup-forward.json" and s[2] == "NR5F" for s in V.SOURCES)
    import research_map as R
    assert R.NYUP_FWD == "nikkei-nyup-forward.json"
    assert "nikkei-nyup-forward.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
