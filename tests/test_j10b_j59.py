# -*- coding: utf-8 -*-
"""J59 9:30 までの売買代金が前の日1日の何％か → 引けまで上がり続けるか・下がり続けるか（j10b_records.py）のテスト。2026-12-21 新設。

値はすべて作り物（ネットワークに出ない・ファイルを書かない）。確かめること＝①事前登録と定数の一致 ②前の日の売買代金は前の取引日1日だけ
③あとから足す earlyprev は slot で当て、上書きしない ④上がり続けた・下がり続けたの作り方 ⑤12/22 より前と引けの無い記録は数えない
⑥同じ朝の組の作り方（上げ・下げの半分・全部の3分の1・4未満／6未満は比べない）⑦1000件に届くまで判定しない・届いたら1回だけ
⑧Q1・Q3 は多い組が強いと「上がり続けやすい」、Q2 は多い組が弱いと「下がり続けやすい」

実行:  python tests/test_j10b_j59.py     （pytest 不要。pytest でも動く）
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import j10b_records as B  # noqa: E402


def _rec(date, slot, ep, gap_open=0.0, r930=0.0, r_close=0.0):
    r = {"date": date, "slot": slot, "gap857": gap_open, "gap_open": gap_open, "r930": r930,
         "away_up": None, "away_down": None, "r_close": r_close}
    if ep is not None:
        r["early_prev"] = ep
    return r


def _state(recs):
    return {"registered": "J10b", "start": B.START, "goal_days": B.GOAL_DAYS, "records": recs, "verdict": None}


def test_constants_match_prereg():
    txt = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = txt[txt.index("## J59 "):]
    assert B.J59_START == "2026-12-22" and "2026-12-22 の朝から" in sec
    assert B.J59_GOAL == 1000 and "1000件に届いた日" in sec
    assert B.J59_MIN_DAY == 6 and "6未満の朝は比べない" in sec
    assert B.J59_MIN_SIDE == 4 and "4未満の朝は比べない" in sec
    assert abs(B.J59_LEVEL - (1 - 0.05 / 3)) < 1e-12 and "98.33％の幅" in sec
    assert [b[0] for b in B.J59_BANDS] == ["10％未満", "10〜25％", "25〜50％", "50〜100％", "100％以上"]
    assert "10％未満／10〜25％／25〜50％／50〜100％／100％以上" in sec


def test_prev_turnover_uses_only_previous_day():
    bars = [("2026-12-17", 100.0, 10), ("2026-12-18", 200.0, 30), ("2026-12-21", 999.0, 999)]
    assert B.prev_turnover(bars, "2026-12-21") == 6000.0
    assert B.prev_turnover(bars, "2026-12-17") is None
    assert B.prev_turnover([("2026-12-18", 200.0, 0)], "2026-12-21") is None


def test_make_record_keeps_only_ratio():
    r = B.make_record("2026-12-22", 1000, 1010, 1005, 1020, slot=3, early_prev=0.25)
    assert r["early_prev"] == 0.25
    assert not any(k in r for k in ("prev_tv", "tv930", "code", "name"))
    assert "early_prev" not in B.make_record("2026-12-22", 1000, 1010, 1005, 1020)


def test_set_early_prev_by_slot_no_overwrite():
    st = _state([_rec("2026-12-22", 1, None), _rec("2026-12-22", 2, None)])
    r = B.set_early_prev(st, "2026-12-22", 2, 300000, 1e9)
    assert r["early_prev"] == 0.3 and "early_prev" not in st["records"][0]
    for bad in ((2, 1, 1e9), (9, 1, 1e9)):
        try:
            B.set_early_prev(st, "2026-12-22", bad[0], bad[1], bad[2])
            assert False
        except SystemExit:
            pass


def test_values_up_and_down_continuation():
    up = _rec("2026-12-22", 1, 0.2, r930=0.01, r_close=0.03)       # 9:30→大引け ≈ +1.98％
    down = _rec("2026-12-22", 2, 0.2, r930=-0.01, r_close=-0.03)
    mixed = _rec("2026-12-22", 3, 0.2, r930=0.01, r_close=0.0)
    assert B.j59_values(up)[2:] == (1.0, 0.0)
    assert B.j59_values(down)[2:] == (0.0, 1.0)
    assert B.j59_values(mixed)[2:] == (0.0, 0.0)
    r = dict(up)
    r.pop("r_close")
    assert B.j59_values(r) is None


def test_records_start_and_close_required():
    recs = [_rec("2026-12-21", 1, 0.2), _rec("2026-12-22", 1, 0.2), _rec("2026-12-22", 2, None)]
    r = _rec("2026-12-22", 3, 0.2)
    r.pop("r_close")
    recs.append(r)
    assert [x["slot"] for x in B.j59_records(_state(recs))] == [1]


def test_groups():
    day = [_rec("d", i, i / 10, r930=(0.01 if i <= 5 else -0.01)) for i in range(1, 10)]
    a, b = B.j59_groups(day, 1)                                    # 上げ5 → 半分=2・真ん中は入れない
    assert [r["slot"] for r in a] == [4, 5] and [r["slot"] for r in b] == [1, 2]
    a, b = B.j59_groups(day, 2)                                    # 下げ4
    assert [r["slot"] for r in a] == [8, 9] and [r["slot"] for r in b] == [6, 7]
    a, b = B.j59_groups(day, 3)
    assert [r["slot"] for r in a] == [7, 8, 9] and [r["slot"] for r in b] == [1, 2, 3]
    assert B.j59_groups(day[:3], 1) is None and B.j59_groups(day[5:8], 2) is None and B.j59_groups(day[:5], 3) is None


def _days(n_days, up_sign, down_sign):
    """多い株ほど 9:30→大引け が up_sign（朝に上げた株）・down_sign（朝に下げた株）の向きに動く朝を作る"""
    recs = []
    for d in range(n_days):
        date = f"2027-01-{d + 1:02d}" if d < 31 else f"2027-02-{d - 30:02d}"
        for i in range(1, 11):
            ep = i / 10
            if i <= 5:
                r930, rest = 0.01, up_sign * ep * 0.01
            else:
                r930, rest = -0.01, down_sign * ep * 0.01
            r_close = (1 + r930) * (1 + rest) - 1
            recs.append(_rec(date, i, ep, r930=r930, r_close=r_close))
    return recs


def test_no_verdict_before_goal_then_fixed():
    st = _state(_days(50, 1, -1))                                   # 500件
    assert B.judge_j59(st, n_boot=200) is None and "verdict_j59q1" not in st
    st = _state(_days(100, 1, -1))                                  # 1000件
    v = B.judge_j59(st, n_boot=200)
    assert v[1]["n"] == 1000 and "上がり続けやすい" in v[1]["status"]
    assert "下がり続けやすい" in v[2]["status"]
    st["records"] += _days(5, -1, 1)
    assert B.judge_j59(st, n_boot=200)[1] == v[1]                   # 1回だけ・変えない
    assert "reading_j59" in st and st["reading_j59"]["all"][0]["band"] == "10％未満"


def test_reverse_words():
    st = _state(_days(100, -1, 1))
    v = B.judge_j59(st, n_boot=200)
    assert v[1]["status"] == "逆向き（兆し）" and v[2]["status"] == "逆向き（兆し）"


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("ok")
