# -*- coding: utf-8 -*-
"""J58V 最初の30分（60分）の出来高がふだんの何倍か（open30_vol_lab.py）のテスト。2026-12-21 夜 新設。

値はすべて作り物（ネットワークに出ない）。確かめること＝①事前登録と定数の一致 ②v = 0 の行を除く ③組の作り方（0.5倍以上・0.1倍未満・
朝に上げた株／下げた株／全部）④多い組が強い（弱い）ときの言葉 ⑤出力に銘柄コードを出さない ⑥ワークフローと SYNC 禁忌。

実行:  python tests/test_open30_vol_lab.py     （pytest 不要。pytest でも動く）
"""
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import open30_follow_lab as J  # noqa: E402
import open30_vol_lab as O  # noqa: E402

C = J.C


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = text[text.index("## J58V "):]
    assert O.N_Q == 6 and abs(O.ALPHA - 0.05 / 6) < 1e-12 and "99.17％（0.05÷6）" in sec
    assert O.HIGH == 0.5 and O.LOW == 0.1 and "v ≥ 0.5倍" in sec and "0 < v < 0.1倍" in sec
    assert [k for k, *_ in O.QS] == ["V1", "V2", "V3"] and [c for *_, c in O.QS] == [O.UP, O.DOWN, O.UP]
    assert [b[0] for b in O.V_BANDS] == ["0.1倍未満", "0.1〜0.25倍", "0.25〜0.5倍", "0.5〜1倍", "1倍以上"]
    assert "0.1倍未満／0.1〜0.25倍／0.25〜0.5倍／0.5〜1倍／1倍以上" in sec and "v = 0" in sec
    assert "J54・J59（前向き）の決まりと判定は、この結果を見ても変えない" in sec


def _row(day, code, m, v, y2, sample=J.MAIN):
    a = np.zeros(len(J.COLS))
    a[C["day"]], a[C["code"]], a[C["sample"]], a[C["m"]], a[C["tvr"]], a[C["y2"]], a[C["y1"]] = day, code, sample, m, v, y2, y2
    return a


def test_keep_rows_drops_zero():
    A = np.array([_row(1, 0, 0.01, 0.0, 0), _row(1, 1, 0.01, 0.2, 0), _row(1, 2, 0.01, np.nan, 0)])
    assert list(O.keep_rows(A)[:, C["code"]]) == [1.0]


def test_groups():
    A = np.array([_row(1, i, m, v, 0) for i, (m, v) in enumerate(
        [(0.01, 0.05), (0.01, 0.2), (0.01, 0.6), (-0.01, 0.05), (-0.01, 1.5), (0.0, 0.7), (0.0, 0.09)])])
    g = O.groups(A)
    assert list(g["V1"]) == [1, -1, 0, -1, -1, -1, -1]
    assert list(g["V2"]) == [-1, -1, -1, 1, 0, -1, -1]
    assert list(g["V3"]) == [1, -1, 0, 1, 0, 0, 1]


def _world(sign_up, sign_down, days=80):
    rng = np.random.default_rng(2)
    rows = []
    for d in range(days):
        smp = J.MAIN if d < 40 else J.CONF
        for i in range(600):
            m = 0.01 if i % 2 == 0 else -0.01
            v = rng.choice([0.05, 0.3, 0.8])
            y = (sign_up if m > 0 else sign_down) * v * 0.02 + rng.normal(0, 0.001)
            rows.append(_row(700000 + d, i, m, v, y, smp))
    return np.array(rows)


def test_analyze_words():
    res = O.analyze(_world(1, -1))
    assert res["summary"]["V1-y2"] == "✅ 法則：続く" and res["summary"]["V2-y2"] == "✅ 法則：続く"
    assert res["qs"]["V2"]["y2"]["trade_main"]["net"] > 0
    res = O.analyze(_world(-1, 1))
    assert res["summary"]["V1-y2"] == "✅ 法則：戻る" and res["summary"]["V2-y2"] == "✅ 法則：戻る"
    assert res["reading"]["main"]["up"]["0.5〜1倍"]["n"] > 0


def test_render_and_listing():
    res = {"generated_at": "2026-12-21T21:00+09:00", "prereg_sha256": "x" * 64, "result": O.analyze(_world(-1, 1))}
    md = O.render_md(res)
    assert "J58V" in md and "投資助言ではありません" in md and "7203" not in md
    lst = O.listing(res, "2026-12-21")
    assert lst["section"] == "J58V" and set(lst["titles"]) == {"V1", "V2", "V3"}


def test_workflow_and_sync():
    wf = open(".github/workflows/open30-vol-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in wf and "schedule" not in wf and "open30_vol_lab.py --check" in wf
    assert "jp5m-archive-" in wf and "tests/test_open30_vol_lab.py" in wf
    import check_site_consistency as K
    assert "open30-vol-lab.json" in K.SYNC_FORBIDDEN and "open30-vol-lab.md" in K.SYNC_FORBIDDEN


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
    print("ok")
