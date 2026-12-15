# -*- coding: utf-8 -*-
"""DC1F（intraday_disclosure_forward.py）のテスト。2026-12-15 新設。値段は作り物。

確かめること＝①出来事の選び方（12/16 以降・場中の 9:00〜14:55・上方/下方修正）②入る足＝開示の5分あと以降の最初の足（昼休みは後場の
最初・15:00 を過ぎたら入らない）③値＝終値÷入る値 − 1306 − 費用（下方修正は売り）④1回だけの判定 ⑤値段を置かない ⑥登録。

実行:  python tests/test_intraday_disclosure_forward.py
"""
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import intraday_disclosure_forward as I  # noqa: E402

JST = I.JST
DAY = "2026-12-16"


def bar(day, hh, mm, o, c, v=1e6):
    return (dt.datetime.fromisoformat(f"{day}T{hh:02d}:{mm:02d}").replace(tzinfo=JST), o, max(o, c), min(o, c), c, v)


def led(code, time, rev="上方", date=DAY, slot="場中"):
    return {"date": date, "code": code, "slot": slot, "time": time, "tags": "業績修正", "rev": rev, "diff": "", "ok": "1"}


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## DC1F " in text
    sec = text.split("## DC1F ")[1].split("\n## ")[0]
    assert (I.START, I.T_FIRST, I.T_LAST, I.WAIT_MIN, I.ENTRY_LAST) == ("2026-12-16", (9, 0), (14, 55), 5, (15, 0))
    assert (I.COST, I.GOAL_N, I.GOAL_DAYS, round(I.Z_NEED, 2)) == ({"U": 0.001, "D": 0.002}, {"U": 200, "D": 100}, 20, 2.24)
    for word in ("2026-12-16", "14:55", "5分あと", "200件", "100件", "20日", "2.24", "0.10％", "0.20％"):
        assert word in sec, word


def test_events():
    rows = [led("1111", "13:00"), led("2222", "14:56"), led("3333", "15:30", slot="引け後"), led("4444", "10:00", date="2026-12-15"),
            led("5555", "11:45", rev="下方"), dict(led("6666", "13:00"), tags="決算", rev="")]
    ev = I.events_from_ledger(rows)
    assert [(e["code"], e["kind"]) for e in ev] == [("1111", "U"), ("5555", "D")]


def test_entry_bar():
    b = [bar(DAY, 12, 55, 100, 101), bar(DAY, 13, 0, 101, 103), bar(DAY, 13, 5, 104, 105), bar(DAY, 13, 10, 106, 107)]
    ts, px, pre = I.entry_bar(b, DAY, (13, 0))
    assert (ts.hour, ts.minute, px, pre) == (13, 5, 104, 101)            # 13:00 の開示 → 13:05 の足の始値・前の足＝12:55 の終値
    ts, px, pre = I.entry_bar(b, DAY, (13, 2))
    assert (ts.hour, ts.minute) == (13, 10)                              # 13:02 → 13:07 以降＝13:10 の足
    lunch = [bar(DAY, 11, 25, 100, 100), bar(DAY, 12, 30, 110, 111)]
    assert I.entry_bar(lunch, DAY, (11, 45))[1] == 110                    # 昼休みの開示 → 後場の最初の足
    late = [bar(DAY, 14, 50, 100, 100), bar(DAY, 15, 5, 101, 101)]
    assert I.entry_bar(late, DAY, (14, 55)) is None                       # 15:00 を過ぎた足には入らない
    assert I.entry_bar([], DAY, (13, 0)) is None


def test_fill_and_value():
    daily = {"2026-12-15": (100.0, 100.0, 2e6), DAY: (100.0, 110.0, 2e6)}
    txd = {"2026-12-15": (300.0, 300.0, 1e6), DAY: (300.0, 303.0, 1e6)}
    b5 = [bar(DAY, 12, 55, 100, 100), bar(DAY, 13, 5, 104, 105)]
    tx5 = [bar(DAY, 13, 5, 300, 300)]
    r = I.fill(dict({k: "" for k in I.COLS}, **{"date": DAY, "code": "1111", "kind": "U", "time": "13:00"}), daily, txd, b5, tx5, "2026-12-15")
    assert r["ok"] == "1" and r["entry_at"] == "13:05" and r["pre"] == "1.04000"
    assert abs(I.value(r) - (110 / 104 - 303 / 300 - 0.001)) < 1e-4
    d = dict(r, kind="D")
    assert abs(I.value(d) - (303 / 300 - 110 / 104 - 0.002)) < 1e-4
    thin = I.fill(dict({k: "" for k in I.COLS}, **{"date": DAY, "code": "1", "kind": "U", "time": "13:00"}),
                  {"2026-12-15": (100.0, 100.0, 10.0), DAY: (100.0, 110.0, 10.0)}, txd, b5, tx5, "2026-12-15")
    assert thin["ok"] == "0" and I.value(thin) is None                    # 売買代金が1億円に届かない
    assert not any(float(r[k]) > 50 for k in ("c", "tc", "pre"))          # 値段は置かない（比だけ）


def test_judge_once():
    def rows(n, days, c, kind="U"):
        return [{"date": f"2027-01-{1 + i % days:02d}", "code": str(i), "kind": kind, "ok": "1", "c": f"{c + (i % 7) * 0.001:.5f}", "tc": "1.00000"}
                for i in range(n)]
    j = I.judge(rows(199, 25, 1.02), "2027-03-01")
    assert j["U"]["n"] == 199 and "status" not in j["U"]
    assert "status" not in I.judge(rows(300, 19, 1.02), "2027-03-01")["U"]
    assert I.judge(rows(300, 25, 1.02), "2027-03-01")["U"]["status"] == "go"
    assert I.judge(rows(300, 25, 0.99), "2027-03-01")["U"]["status"] == "stop"
    assert I.judge(rows(100, 25, 0.97, "D"), "2027-03-01")["D"]["status"] == "go"


def test_run_with_fake_getter():
    now = dt.datetime.fromisoformat("2026-12-16T19:00").replace(tzinfo=JST)

    def getter(code, iv, rng):
        if iv == "1d":
            p = 300.0 if code == I.TR.TOPIX else 100.0
            return [bar("2026-12-15", 9, 0, p, p, 5e6), bar(DAY, 9, 0, p, p * 1.02, 5e6)]
        p = 300.0 if code == I.TR.TOPIX else 100.0
        return [bar(DAY, 12, 55, p, p), bar(DAY, 13, 5, p, p)]
    out = I.run([led("1111", "13:00")], [], now, getter=getter, pause=0, log=lambda s: None)
    assert len(out) == 1 and out[0]["ok"] == "1" and out[0]["c"] == "1.02000"
    again = I.run([led("1111", "13:00")], out, now, getter=lambda *a: 1 / 0, pause=0, log=lambda s: None)
    assert again[0]["c"] == "1.02000"                                     # 埋まった行は取り直さない


def test_workflow_and_registrations():
    y = open(".github/workflows/tdnet-reaction.yml", encoding="utf-8").read()
    assert "python intraday_disclosure_forward.py" in y and "intraday-disclosure-forward.csv intraday-disclosure-forward.json" in y
    import check_site_consistency as C
    import verified_list as V
    assert {"intraday-disclosure-forward.json", "intraday-disclosure-forward.csv"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "intraday-disclosure-forward.json" for s in V.SOURCES)


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("ok", k)
    print("✅ all passed")
