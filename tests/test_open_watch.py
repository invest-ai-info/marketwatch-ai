# -*- coding: utf-8 -*-
"""朝のメールの「9:00〜9:30 の途中経過」欄（open_watch.py）のテスト。2026-12-20 新設。

確かめること＝①確かめられた決まりが無いうちは銘柄を出さない ②J4F の途中の数字と判定の出し分け
③J58 の ✅・△ だけを拾う ④保管庫の行 ⑤朝のメールに入っている。

実行:  python tests/test_open_watch.py     （pytest 不要。pytest でも動く）
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import open_watch as O  # noqa: E402


def test_no_codes_and_plain_text():
    L = O.section(yori={}, follow={}, archive={}, recount={})
    text = "\n".join(L)
    assert "まだ1つも確かめられていない" in text and "**" not in text and L[-1] == ""
    assert "これから数える" in text and "これから貯める" in text


def test_yori_line():
    d = {"titles": {"F5": "前の日の上位20を寄りで買い、9:30 で手仕舞う"}, "goal": 1000,
         "trades": [{"c": "F5", "r": 0.001}, {"c": "F5", "r": -0.003}, {"c": "F1", "r": 0.5}], "verdicts": {}}
    assert "2/1000回・平均 -0.10％" in O.yori_line(d)
    d["verdicts"] = {"F5": {"status": "stop", "n": 1001, "mean": -0.0008}}
    assert "1001回で判定＝⏹ ストップ" in O.yori_line(d)
    d["verdicts"] = {"F5": {"status": "plus", "n": 1001, "mean": 0.0012}}
    assert "✅ プラスを確認" in O.yori_line(d)
    assert O.yori_line(None) is None


def test_follow_lines():
    res = {"result": {"sample": {"main": {"days": 50}, "conf": {"days": 480}},
                      "summary": {"Q1-y1": "✅ 法則：続く", "Q1-y2": "見えない", "Q2-y1": "△ 主（9:30・約50朝）だけ：戻る"},
                      "qs": {"Q1": {"y1": {"buy_main": {"net": 0.002}, "buy_conf": {"net": 0.001}}}, "Q2": {"y1": {}}}}}
    L = O.follow_lines(res)
    assert "続く法則（✅）は 1つ・向きが見えたのは2つ" in L[0] and "50朝" in L[0] and len(L) == 3
    assert "「強く上げた（+2％以上）」株 →11:30：✅ 法則：続く" in L[1] and "+0.20％" in L[1] and "強く下げた" in L[2]
    import open30_follow_lab as F
    assert O.SHORT == F.SHORT
    assert "法則の候補なし" in O.follow_lines({"result": {"summary": {"Q1-y1": "見えない"}, "sample": {}}})[0]
    assert "計算できなかった" in O.follow_lines({"result": {"error": "x"}})[0]


def test_archive_line_and_digest_wiring():
    a = {"n_days": 40, "first_day": "2026-10-01", "last_day": "2026-12-21"}
    assert "40日分（2026-10-01〜2026-12-21）" in O.archive_line(a) and "あと 80 営業日" in O.archive_line(a)
    assert "待っている" in O.archive_line(dict(a, n_days=121)) and "済み" in O.archive_line(a, {"x": 1})
    assert O.recount_lines({}) == []
    R = {"result": {"sample": {"main": {"days": 61}}, "summary_r": {"Q1-y2": "✅ 確かめられた：戻る", "Q2-y1": "見えない"}}}
    L = O.recount_lines(R)
    assert "61朝" in L[0] and "✅ 1つ" in L[0] and len(L) == 2 and "強く上げた" in L[1] and "→大引け" in L[1]
    src = open("send_indicator_digest.py", encoding="utf-8").read()
    assert "import open_watch" in src and 'open_watch.section, today' in src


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
