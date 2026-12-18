# -*- coding: utf-8 -*-
"""SW2F（sw2_forward.py）のテスト＝作った値動きで、登録後だけ・二重に数えない・書き換えない・30回で1回だけ判定・期限で止める"""
import copy
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import sw2_forward as F  # noqa: E402


def _cells():
    return json.load(open(os.path.join(ROOT, F.CELLS), encoding="utf-8"))["cells"]


def _sig(i, ticker, when, side="ロング", entry=100.0, atr=1.0):
    return {"id": f"x{i}", "ticker": ticker, "timeframe": "4h", "direction": side, "entry": entry, "atr": atr,
            "fired_at": when, "primary_signal": "low_break", "environment": {"upcoming_events": []},
            "trend_alignment": {"higher_tf_trend": "下降"}}


def _bars(drift, start=100.0, noise=0.01):
    """2026-12-19〜 の1時間足。drift＝1本ごとの値動き（+で上げ）"""
    t0 = int(dt.datetime(2026, 12, 19, tzinfo=dt.timezone.utc).timestamp())
    out, p = [], start
    for k in range(24 * 60):
        o = p
        p = p + drift
        out.append((t0 + 3600 * k, o, max(o, p) + noise, min(o, p) - noise, p))
    return lambda sym, a, b: out


def test_cells_are_95_and_titles_are_plain():
    cs = _cells()
    assert len(cs) == 95 and len({F.arm_id(c) for c in cs}) == 95
    for c in cs:
        t = F.title(c)
        assert "損切り" in t and "利確" in t and ("重要指標" in t)


def test_prereg_has_fingerprint():
    F.check_registered(ROOT)


def _state():
    cs = _cells()
    return {"kind": "forward", "unit": "R", "registered": F.REGISTERED, "fwd_start": F.FWD_START, "goal": F.GOAL,
            "deadline": F.DEADLINE, "titles": {F.arm_id(c): F.title(c) for c in cs}, "progress": {F.arm_id(c): 0 for c in cs},
            "verdicts": {}, "placebo": {}, "trades": [], "last_day": None}


def test_only_after_registration_and_never_twice():
    cs = _cells()
    c = next(c for c in cs if c["f"] == {"ticker": "GBPUSD=X", "direction": "short"})
    a = F.arm_id(c)
    sigs = [_sig(1, "GBPUSD=X", "2026-12-18T20:00:00+09:00", "ショート", 1.3, 0.01),     # 登録の日＝数えない
            _sig(2, "GBPUSD=X", "2026-12-20T20:00:00+09:00", "ショート", 1.3, 0.01)]
    st = _state()
    fetch = _bars(-0.0008, 1.3, 0.00005)
    F.update(st, sigs, fetch, now=dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc).timestamp())
    mine = [t for t in st["trades"] if t["c"] == a]
    assert [t["id"] for t in mine] == ["x2"]
    assert mine[0]["r"] > 0 and mine[0]["rf"] < 0          # 下げ相場で売り＝プラス・偽薬（買い）はマイナス
    before = copy.deepcopy(st["trades"])
    F.update(st, sigs, _bars(+0.0008, 1.3, 0.00005), now=dt.datetime(2027, 3, 1, tzinfo=dt.timezone.utc).timestamp())
    assert st["trades"] == before                          # 一度書いた取引は書き換えない・二重に数えない


def test_judge_once_at_30_and_deadline():
    st = _state()
    a, b = "S01", "S02"
    for k in range(35):
        st["trades"].append({"c": a, "id": f"y{k}", "d": f"2027-01-{k % 28 + 1:02d}", "r": 0.5 + 0.01 * (k % 3), "rf": -0.6})
    for k in range(5):
        st["trades"].append({"c": b, "id": f"z{k}", "d": "2027-02-01", "r": -1.0, "rf": 1.0})
    new = F.judge(st, "2027-06-01")
    assert a in new and st["verdicts"][a]["status"] == "plus" and st["verdicts"][a]["n"] == 30
    assert b not in st["verdicts"]
    again = F.judge(st, "2027-07-01")
    assert a not in again                                   # 1回だけ
    F.judge(st, "2028-01-01")
    assert st["verdicts"][b]["status"] == "stop" and "届かなかった" in st["verdicts"][b]["reason"]


def test_refuses_when_unregistered(tmp_path):
    for f in F.CODE_FILES:
        (tmp_path / f).write_bytes(open(os.path.join(ROOT, f), "rb").read())
    (tmp_path / F.PREREG).write_text("## SW2F x\n指紋なし\n", encoding="utf-8")
    try:
        F.check_registered(str(tmp_path))
        assert False
    except SystemExit:
        pass


def test_workflow_and_registrations():
    wf = open(os.path.join(ROOT, ".github/workflows/sw2-forward.yml"), encoding="utf-8").read()
    assert "python sw2_forward.py" in wf and "schedule" in wf
    import check_site_consistency as C
    assert "sw2-forward.json" in C.SYNC_FORBIDDEN
    import verified_list as V
    assert any(s[0] == "sw2-forward.json" for s in V.SOURCES)
    import growth_yardstick as G
    assert "sw2-forward.json" in G.READERS
    txt = open(os.path.join(ROOT, "check_automation_health.py"), encoding="utf-8").read()
    assert "sw2-forward.yml" in txt


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
