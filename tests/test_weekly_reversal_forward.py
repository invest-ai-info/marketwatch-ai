# -*- coding: utf-8 -*-
"""WR1F（weekly_reversal_forward.py）のテスト。2026-12-15 新設。値動きは作り物。

確かめること＝①数え方は WR1 と同じ（同じ関数）・登録の日より後の週だけ ②一度記録した週は書き換えない ③104週で1回だけ判定・
途中の数字は出さない ④取れない銘柄が5％超なら数えない ⑤出力に銘柄のコードが無い ⑥登録。

実行:  python tests/test_weekly_reversal_forward.py
"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import weekly_reversal_forward as F  # noqa: E402
import weekly_reversal_lab as W  # noqa: E402
import test_weekly_reversal_lab as TW  # noqa: E402

D = dt.date
JST = F.JST


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## WR1F " in text
    sec = text.split("## WR1F ")[1].split("\n## ")[0]
    assert (F.START, F.GOAL, F.ALPHA, F.MAX_MISSING, F.RANGE) == (D(2026, 12, 18), 104, 0.05, 0.05, "1y")
    for word in ("2026-12-18", "104週", "0.05", "前半と後半", "WR1-Q2"):
        assert word in sec, word


def test_same_ruler_and_only_after_start():
    T, *_ = TW.make(n_days=400, start=D(2026, 9, 7))
    now = dt.datetime(2028, 6, 1, tzinfo=JST)
    res = F.update({}, T, 120, 0, now)
    recs = W.records(T, first=F.START, last=now.date())
    assert res["weeks"] and min(res["weeks"]) >= "2026-12-18"
    assert res["weeks"][recs[0]["day"]]["q2"] == round(W.value(recs[0], "Q2"), 7)
    assert res["progress"] == {"F1": len(res["weeks"])} and "F1" not in res["verdicts"]


def test_recorded_weeks_never_change():
    old = {"2026-12-18": {"q2": 0.5, "n_u": 1, "k": 1}}
    out, added = F.merge(old, {"2026-12-18": {"q2": -9, "n_u": 2, "k": 2}, "2026-12-25": {"q2": 0.1, "n_u": 3, "k": 3}})
    assert out["2026-12-18"]["q2"] == 0.5 and added == ["2026-12-25"]


def test_judge_once_at_104_weeks():
    def weeks(n, v):
        return {(D(2027, 1, 1) + dt.timedelta(days=7 * i)).isoformat(): {"q2": v + (i % 5 - 2) * 0.001, "n_u": 300, "k": 30} for i in range(n)}
    assert F.judge(weeks(103, 0.01), "x") is None
    assert F.judge(weeks(104, 0.01), "2029-01-01")["status"] == "go"
    assert F.judge(weeks(104, -0.01), "2029-01-01")["status"] == "stop"
    w = weeks(104, 0.01)
    for k in sorted(w)[52:]:
        w[k]["q2"] = -0.0001                                     # 後半がマイナス
    assert F.judge(w, "x")["status"] == "stop"
    more = weeks(150, 0.01)
    assert F.judge(more, "x")["n"] == 104                        # 最初の 104週で判定
    T, *_ = TW.make(n_days=100, start=D(2026, 9, 7))
    res = F.update({"weeks": weeks(104, 0.01), "verdicts": {"F1": {"status": "stop", "reason": "前の判定"}}}, T, 120, 0, dt.datetime(2029, 1, 1, tzinfo=JST))
    assert res["verdicts"]["F1"]["reason"] == "前の判定"           # 一度決めた判定は変えない


def test_skip_when_too_many_missing_and_no_numbers_before_goal():
    T, *_ = TW.make(n_days=400, start=D(2026, 9, 7))
    now = dt.datetime(2028, 6, 1, tzinfo=JST)
    res = F.update({}, T, 120, 7, now)
    assert not res["weeks"] and "error" in res
    ok = F.update({}, T, 120, 0, now)
    md = F.render_md(ok)
    assert "途中の数字は出さない" in md and "％／週" not in md and "投資助言ではありません" in md
    assert "1000" not in json.dumps(ok["weeks"].get(min(ok["weeks"])))   # 銘柄のコードは出さない


def test_registrations():
    wf = open(".github/workflows/weekly-reversal-forward.yml", encoding="utf-8").read()
    assert "python weekly_reversal_forward.py" in wf and "schedule:" not in wf and "weekly-reversal-forward.json weekly-reversal-forward.md verified-list.md" in wf
    import check_site_consistency as C
    import verified_list as V
    assert {"weekly-reversal-forward.json", "weekly-reversal-forward.md"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "weekly-reversal-forward.json" for s in V.SOURCES)
    assert '"weekly-reversal-forward.yml"' not in open("check_automation_health.py", encoding="utf-8").read()   # 2026-12-19 入れ替えで終了
    assert V.retired("weekly-reversal-forward.json", "F1")
    assert "WR1_FWD" in open("research_map.py", encoding="utf-8").read()


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("ok", k)
    print("✅ all passed")
