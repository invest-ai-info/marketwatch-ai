# -*- coding: utf-8 -*-
"""NYNF（nasdaq_night_forward.py）のテスト。2026-12-19 新設。値動きは作り物。
確かめること＝①数え始めより前・まだ終わっていない日は数えない・書き換えない ②損益の式 ③日付の抜けと大きすぎる動きで止まる
④750回で1回だけ判定 ⑤遅れの見張り ⑥登録の指紋と、置き場・見張り番・番付・地図への登録
実行:  python tests/test_nasdaq_night_forward.py"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import nasdaq_night_forward as F  # noqa: E402

B = {"2026-12-18": (90.0, 95.0), "2026-12-21": (99.0, 100.0), "2026-12-22": (101.0, 102.0), "2026-12-23": (102.0, 100.0),
     "2026-12-24": (99.0, 100.0), "2026-12-28": (102.0, 103.0)}


def _stops(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def test_counts_only_finished_nights_and_never_rewrites():
    st = F.empty_state()
    assert F.update(st, B, B, "2026-12-22") == 0                       # 22日の取引はまだ終わっていない
    assert F.update(st, B, B, "2026-12-23") == 1
    n = st["nights"][0]
    assert (n["d"], n["x"]) == ("2026-12-21", "2026-12-22")            # 登録の前（18日）の晩は入らない
    assert abs(n["gross"] - 0.01) < 1e-9 and abs(n["r"] - (0.01 - 0.0002 - 0.006 / 365)) < 1e-6
    assert abs(n["hold"] - (0.02 - 0.006 / 365)) < 1e-6
    b2 = dict(B, **{"2026-12-22": (150.0, 102.0)})
    assert F.update(st, b2, b2, "2026-12-29") == 3 and st["nights"][0] == n      # 記録済みの晩は書き換えない
    w = st["nights"][-1]
    assert w["d"] == "2026-12-24" and abs(w["r"] - (0.02 - 0.0002 - 4 * 0.006 / 365)) < 1e-6      # 週末をまたぐ＝4日ぶん
    assert F.update(st, B, B, "2026-12-29") == 0 and st["progress"] == {"A": 4}


def test_stops_on_missing_day_or_bad_price():
    st = F.empty_state()
    miss = {k: v for k, v in B.items() if k != "2026-12-22"}
    for q, n in ((miss, B), (B, miss), (dict(B, **{"2026-12-28": (130.0, 130.0)}),) * 2):
        assert _stops(lambda: F.update(st, q, n, "2026-12-29")) and st["nights"] == []
    F.update(st, B, B, "2026-12-29")
    late = {"2027-01-05": (1.0, 1.0), "2027-01-06": (1.0, 1.0)}
    assert _stops(lambda: F.update(st, late, late, "2027-01-07"))      # 記録済みの日につながらない


def _many(n, f):
    import datetime as dt
    d, out = dt.date(2026, 12, 21), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append({"d": d.isoformat(), "x": d.isoformat(), "r": f(len(out)), "hold": 0.001})
        d += dt.timedelta(days=1)
    return out


def test_judge_once_at_750():
    up, flat = (lambda i: 0.001 + (0.002 if i % 2 else -0.002)), (lambda i: 0.0101 if i % 2 else -0.01)
    st = F.empty_state()
    st["nights"] = _many(749, up)
    assert F.judge(st, "x") is None
    st["nights"] = _many(760, up)
    v = F.judge(st, "2029-12-29")
    assert v["status"] == "plus" and v["n"] == 750 and v["lo"] < v["mean"] < v["hi"] and v["hold"] == 0.001
    assert F.judge(st, "y") is None
    st = F.empty_state()
    st["nights"] = _many(750, flat)
    assert F.judge(st, "x")["status"] == "stop"


def test_late():
    st = F.empty_state()
    assert not F.late(st, "2026-12-31") and F.late(st, "2027-01-01")
    F.update(st, B, B, "2026-12-29")
    assert not F.late(st, "2027-01-07") and F.late(st, "2027-01-08")


def test_main_and_registration():
    with tempfile.TemporaryDirectory() as tmp:
        pre, out = os.path.join(tmp, F.PREREG), os.path.join(tmp, F.OUT_JSON)
        for body, ok in (("# x\n\n## NYNF まだ\n", False), (f"# x\n\n## NYNF 登録\n`{F.code_sha()[:12]}`\n", True)):
            with open(pre, "w", encoding="utf-8") as f:
                f.write(body)
            assert _stops(lambda: F.main("2026-12-29", tmp, lambda c: B)) is not ok and os.path.exists(out) is ok
        with open(out, encoding="utf-8") as f:
            assert json.load(f)["progress"] == {"A": 4}
        with open(os.path.join(tmp, F.OUT_MD), encoding="utf-8") as f:
            md = f.read()
        assert "いま：4回" in md and "％／回" not in md                 # 途中の平均は出さない
        with open(out, "w", encoding="utf-8") as f:
            f.write("{こわれた")
        try:
            F.main("2026-12-29", tmp, lambda c: B)
            raise AssertionError("壊れた記録を空で上書きした")
        except ValueError:
            pass


def test_registered_everywhere():
    read = lambda p: open(p, encoding="utf-8").read()  # noqa: E731
    sec = read("PILLAR_PREREG.md").split("\n## NYNF ")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec and "750" in sec and F.FWD_START in sec
    assert (F.GOAL, F.ALPHA, F.COST, F.FWD_START) == (750, 0.05, 0.02, "2026-12-21")
    wf = read(".github/workflows/nasdaq-night-forward.yml")
    assert "schedule:" in wf and "python nasdaq_night_forward.py" in wf and "python tests/test_nasdaq_night_forward.py" in wf
    import check_site_consistency as C
    import edge_ranking as E
    import growth_yardstick as G
    import verified_list as V
    assert {F.OUT_JSON, F.OUT_MD} <= set(C.SYNC_FORBIDDEN) and any(s[0] == F.OUT_JSON for s in V.SOURCES)
    assert '"nasdaq-night-forward.yml"' in read("check_automation_health.py") and "NYN_FWD" in read("research_map.py")
    assert any(c.get("fwd") and c["fwd"][:2] == (F.OUT_JSON, "A") for c in E.CANDIDATES)
    d = {"nights": [{"d": "2026-12-21", "r": 0.01}, {"d": "2026-12-22", "r": -0.02}]}
    assert G.READERS[F.OUT_JSON](d, "A", F.FWD_START) == ([("2026-12-21", 1.0), ("2026-12-22", -2.0)], "2026-12-22")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
