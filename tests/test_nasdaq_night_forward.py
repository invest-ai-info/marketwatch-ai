# -*- coding: utf-8 -*-
"""NYNF2（nasdaq_night_forward.py）のテスト。2026-12-19 新設。値動きは作り物。
確かめること＝①数え始めより前・まだ終わっていない日は数えない・書き換えない ②損益と損切りの式 ③日付の抜けと大きすぎる動きで止まる
④750回で1回だけ判定 ⑤遅れの見張り ⑥登録の指紋と、置き場・見張り番・番付・地図への登録
実行:  python tests/test_nasdaq_night_forward.py"""
import datetime as dt
import json
import lzma
import os
import struct
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import nasdaq_night_forward as F  # noqa: E402

B = {"2026-12-18": (90.0, 95.0), "2026-12-21": (99.0, 100.0), "2026-12-22": (101.0, 102.0), "2026-12-23": (102.0, 100.0),
     "2026-12-24": (99.0, 100.0), "2026-12-28": (102.0, 103.0)}


def _min(nk=lambda t: 20000.0, empty=(), today="2026-12-29"):
    """1分ごとに値のある作り物の1分足（nk＝時刻→値）"""
    def get(sym, u):
        assert sym == F.CFD
        if u.isoformat() in empty or u.weekday() == 5:
            return b""
        z, out = dt.datetime.combine(u, dt.time(0), dt.timezone.utc), b""
        for i in range(1440):
            o, c = (int(round(nk(z + dt.timedelta(minutes=k)) * 1000)) for k in (i, i + 1))
            out += struct.pack(">5if", i * 60, o, c, min(o, c), max(o, c), 1.0)
        return lzma.compress(out, format=lzma.FORMAT_ALONE)
    return F.L.Bars(get, dt.date.fromisoformat(today)) if today else get


def _up(st, q, n, today, m=None):
    return F.update(st, q, n, today, m or _min(today=today))[0]


def _stops(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def test_counts_only_finished_nights_and_never_rewrites():
    st = F.empty_state()
    assert _up(st, B, B, "2026-12-22") == 0                       # 22日の取引はまだ終わっていない
    assert _up(st, B, B, "2026-12-23") == 1
    n = st["nights"][0]
    assert (n["d"], n["x"]) == ("2026-12-21", "2026-12-22")            # 登録の前（18日）の晩は入らない
    assert abs(n["gross"] - 0.01) < 1e-9 and abs(n["r"] - (0.01 - 0.0002 - 0.006 / 365)) < 1e-6
    assert abs(n["hold"] - (0.02 - 0.006 / 365)) < 1e-6
    b2 = dict(B, **{"2026-12-22": (150.0, 102.0)})
    assert _up(st, b2, b2, "2026-12-29") == 3 and st["nights"][0] == n      # 記録済みの晩は書き換えない
    w = st["nights"][-1]
    assert w["d"] == "2026-12-24" and abs(w["r"] - (0.02 - 0.0002 - 4 * 0.006 / 365)) < 1e-6      # 週末をまたぐ＝4日ぶん
    assert _up(st, B, B, "2026-12-29") == 0 and st["progress"] == {"A": 4}


def test_stop_loss():
    at = lambda d, h, m: dt.datetime.fromisoformat(f"{d}T{h:02d}:{m:02d}:00+00:00")  # noqa: E731
    dip = lambda t: 20000.0 - (800.0 if at("2026-12-22", 3, 0) <= t < at("2026-12-22", 4, 0) else 0)  # noqa: E731
    st = F.empty_state()
    assert _up(st, B, B, "2026-12-29", _min(dip)) == 4
    n = st["nights"][0]                                                # 1分の足の安値で線に届く＝線の値・1日ぶん・滑り
    assert n["hit"] and abs(n["r"] - (-0.03 - 0.0002 - 0.0001 - 0.006 / 365)) < 1e-6 and abs(n["nostop"] - (0.01 - 0.0002 - 0.006 / 365)) < 1e-6
    assert [x["hit"] for x in st["nights"]] == [True, False, False, False]
    wk = lambda t: 20000.0 if t < at("2026-12-26", 0, 0) else 19000.0  # noqa: E731
    st = F.empty_state()
    _up(st, B, B, "2027-01-08", _min(wk, empty=("2026-12-25",), today="2027-01-08"))      # 祝日と週末をまたぎ、線を飛び越えて始まる＝始値
    w = st["nights"][-1]
    assert w["d"] == "2026-12-24" and w["hit"] and abs(w["r"] - (-0.05 - 0.0003 - 3 * 0.006 / 365)) < 1e-6
    early = lambda t: 20000.0 - (800.0 if at("2026-12-24", 19, 0) <= t < at("2026-12-24", 20, 0) else 0)  # noqa: E731
    st = F.empty_state()
    _up(st, B, B, "2026-12-29", _min(early))
    assert st["nights"][-1]["hit"] and not st["nights"][-2]["hit"]      # 短縮日は 13:00（UTC 18時）から見る


def test_half_days():
    short = [d for d in ("2025-07-03", "2025-11-28", "2025-12-24", "2026-11-27", "2026-12-24", "2027-11-26", "2028-07-03", "2028-11-24",
                         "2026-07-02", "2027-07-02", "2027-12-23", "2026-11-20", "2026-12-23") if F.close_at(d).astimezone(F.NY).hour == 13]
    assert short == ["2025-07-03", "2025-11-28", "2025-12-24", "2026-11-27", "2026-12-24", "2027-11-26", "2028-07-03", "2028-11-24"]


def test_waits_for_minutes_and_skips_nights_without_them():
    st = F.empty_state()
    n, why = F.update(st, B, B, "2026-12-29", _min(empty=("2026-12-23",)))
    assert n == 1 and "まだ空" in why and len(st["nights"]) == 1          # 届いていない晩から先は記録しない
    st = F.empty_state()
    assert _up(st, B, B, "2027-01-08", _min(empty=("2026-12-23",), today="2027-01-08")) == 3
    assert st["missed"] == ["2026-12-23"] and st["progress"] == {"A": 3}   # 引けの値が無い晩は数えず、残す
    assert _up(st, B, B, "2027-01-08", _min(today="2027-01-08")) == 0


def test_old_version_without_stop_is_replaced_only_when_empty():
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "x.json")
        for nights, ok in (([], True), ([{"d": "2026-12-21"}], False)):
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"section": "NYNF", "nights": nights}, f)
            assert _stops(lambda: F.load_prev(p)) is not ok
        with open(p, "w", encoding="utf-8") as f:
            json.dump({"section": "NYNF", "nights": []}, f)
        assert F.load_prev(p) == F.empty_state()


def test_stops_on_missing_day_or_bad_price():
    st = F.empty_state()
    miss = {k: v for k, v in B.items() if k != "2026-12-22"}
    for q, n in ((miss, B), (B, miss), (dict(B, **{"2026-12-28": (130.0, 130.0)}),) * 2):
        assert _stops(lambda: _up(st, q, n, "2026-12-29")) and st["nights"] == []
    _up(st, B, B, "2026-12-29")
    late = {"2027-01-05": (1.0, 1.0), "2027-01-06": (1.0, 1.0)}
    assert _stops(lambda: _up(st, late, late, "2027-01-07"))      # 記録済みの日につながらない


def _many(n, f):
    d, out = dt.date(2026, 12, 21), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append({"d": d.isoformat(), "x": d.isoformat(), "r": f(len(out)), "hold": 0.001, "nostop": 0.001, "hit": False})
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
    _up(st, B, B, "2026-12-29")
    assert not F.late(st, "2027-01-07") and F.late(st, "2027-01-08")


def test_main_and_registration():
    with tempfile.TemporaryDirectory() as tmp:
        pre, out = os.path.join(tmp, F.PREREG), os.path.join(tmp, F.OUT_JSON)
        for body, ok in (("# x\n\n## NYNF2 まだ\n", False), (f"# x\n\n## NYNF2 登録\n`{F.code_sha()[:12]}`\n", True)):
            with open(pre, "w", encoding="utf-8") as f:
                f.write(body)
            assert _stops(lambda: F.main("2026-12-29", tmp, lambda c: B, _min(today=None))) is not ok and os.path.exists(out) is ok
        with open(out, encoding="utf-8") as f:
            assert json.load(f)["progress"] == {"A": 4}
        with open(os.path.join(tmp, F.OUT_MD), encoding="utf-8") as f:
            md = f.read()
        assert "いま：4回" in md and "％／回" not in md                 # 途中の平均は出さない
        with open(out, "w", encoding="utf-8") as f:
            f.write("{こわれた")
        try:
            F.main("2026-12-29", tmp, lambda c: B, _min(today=None))
            raise AssertionError("壊れた記録を空で上書きした")
        except ValueError:
            pass


def test_registered_everywhere():
    read = lambda p: open(p, encoding="utf-8").read()  # noqa: E731
    sec = read("PILLAR_PREREG.md").split("\n## NYNF2 ")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec and "750" in sec and F.FWD_START in sec and "3％" in sec
    assert (F.GOAL, F.ALPHA, F.COST, F.STOP, F.FWD_START) == (750, 0.05, 0.02, 3.0, "2026-12-21")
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
