# -*- coding: utf-8 -*-
"""J58P 最初の30分（60分）の売買代金を前の日の売買代金で割る（open30_prev_lab.py）のテスト。2026-12-21 夜 新設。

値はすべて作り物（ネットワークに出ない）。確かめること＝①事前登録と定数の一致 ②r＝窓の売買代金 ÷ 前の日の売買代金
③組の作り方（朝に上げた株・下げた株の半分・全部の3分の1・同じ朝と同じ標本の中で）④多い組が強い（弱い）ときの言葉
⑤出力に銘柄コードを出さない ⑥ワークフローと SYNC 禁忌。

実行:  python tests/test_open30_prev_lab.py     （pytest 不要。pytest でも動く）
"""
import datetime as dt
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import open30_follow_lab as J  # noqa: E402
import open30_prev_lab as O  # noqa: E402

C = O.C


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = text[text.index("## J58P "):]
    assert O.N_Q == 6 and abs(O.ALPHA - 0.05 / 6) < 1e-12 and "99.17％（0.05÷6）" in sec
    assert [k for k, *_ in O.QS] == ["P1", "P2", "P3"] and [c for *_, c in O.QS] == [O.UP, O.DOWN, O.UP]
    assert [b[0] for b in O.R_BANDS] == ["10％未満", "10〜25％", "25〜50％", "50〜100％", "100％以上"]
    assert "10％未満／10〜25％／25〜50％／50〜100％／100％以上" in sec
    for frag in ("上位半分 − 下位半分", "上位3分の1 − 下位3分の1", "m > 0", "m < 0", "J59（前向き）の決まりと判定は、この結果を見ても変えない"):
        assert frag in sec, frag
    assert O.OUT_JSON == "open30-prev-lab.json"


def test_add_prev_ratio():
    days = [(dt.date(2026, 9, 1) + dt.timedelta(days=i)).isoformat() for i in range(25)]
    daily = [(d, 100.0, 101.0, 99.0, 100.0, 1000.0 * (2 if i == 23 else 1)) for i, d in enumerate(days)]
    # 24番目（k=24）の行：20日平均＝(19×100000 + 200000)/20＝105000・前の日＝200000
    row = [dt.date.fromisoformat(days[24]).toordinal(), 0, J.MAIN, 0.01, 0.0, 0.0, 0.5, 0.5, 2.0]
    out = O.add_prev_ratio([row], daily)
    assert out.shape == (1, len(O.COLS))
    assert abs(out[0, C["r"]] - 0.5 * 105000 / 200000) < 1e-12
    assert O.add_prev_ratio([], daily).shape == (0, len(O.COLS))


def _row(day, code, m, r, y2, sample=J.MAIN):
    a = np.zeros(len(O.COLS))
    a[C["day"]], a[C["code"]], a[C["sample"]], a[C["m"]], a[C["r"]], a[C["y2"]], a[C["y1"]] = day, code, sample, m, r, y2, y2
    return a


def test_groups_halves_and_thirds():
    A = np.array([_row(1, i, (0.01 if i < 5 else -0.01), i / 10, 0.0) for i in range(10)])
    g = O.groups(A)
    assert list(np.where(g["P1"] == 0)[0]) == [3, 4] and list(np.where(g["P1"] == 1)[0]) == [0, 1]   # 上げ5＝真ん中は入れない
    assert list(np.where(g["P2"] == 0)[0]) == [8, 9] and list(np.where(g["P2"] == 1)[0]) == [5, 6]
    assert list(np.where(g["P3"] == 0)[0]) == [7, 8, 9] and list(np.where(g["P3"] == 1)[0]) == [0, 1, 2]
    B = np.vstack([A, np.array([_row(1, i, 0.01, i / 10, 0.0, J.CONF) for i in range(4)])])
    assert set(np.where(O.groups(B)["P1"] == 0)[0]) == {3, 4, 12, 13}                              # 標本ごとに別に並べる


def _world(sign_up, sign_down, days=80):
    rng = np.random.default_rng(1)
    rows = []
    for d in range(days):
        smp = J.MAIN if d < 40 else J.CONF
        for i in range(600):
            m = 0.01 if i % 2 == 0 else -0.01
            r = rng.uniform(0, 1)
            y = (sign_up if m > 0 else sign_down) * r * 0.02 + rng.normal(0, 0.001)
            rows.append(_row(700000 + d, i, m, r, y, smp))
    return np.array(rows)


def test_analyze_words():
    res = O.analyze(_world(1, -1))
    assert res["summary"]["P1-y2"] == "✅ 法則：続く" and res["summary"]["P2-y2"] == "✅ 法則：続く"
    assert res["qs"]["P2"]["y2"]["trade_main"]["net"] > 0                      # 売りで数える
    res = O.analyze(_world(-1, 1))
    assert res["summary"]["P1-y2"] == "✅ 法則：戻る" and res["summary"]["P2-y2"] == "✅ 法則：戻る"
    assert res["reading"]["main"]["up"]["10％未満"]["n"] > 0


def test_render_has_no_codes_and_listing():
    res = {"generated_at": "2026-12-21T20:00+09:00", "prereg_sha256": "x" * 64, "result": O.analyze(_world(-1, 1))}
    md = O.render_md(res)
    assert "J58P" in md and "投資助言ではありません" in md and "7203" not in md
    lst = O.listing(res, "2026-12-21")
    assert lst["section"] == "J58P" and set(lst["titles"]) == {"P1", "P2", "P3"}


def test_workflow_and_sync():
    wf = open(".github/workflows/open30-prev-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "schedule" not in wf and "open30_prev_lab.py --check" in wf
    assert "jp5m-archive-" in wf and "tests/test_open30_prev_lab.py" in wf
    import check_site_consistency as K
    assert "open30-prev-lab.json" in K.SYNC_FORBIDDEN and "open30-prev-lab.md" in K.SYNC_FORBIDDEN


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("ok")
