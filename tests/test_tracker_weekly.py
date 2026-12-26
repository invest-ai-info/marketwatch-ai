# -*- coding: utf-8 -*-
"""週1回の番付の見直し（signal_lab_tracker.weekly_review）のテスト。2026-12-15 新設
（オーナー「エッジ番付も更新していってください。成績の悪いエッジはどんどん検証済みにして外していってください。週に一回更新していってください」）。

確かめること＝①週の区切りは土曜・同じ週に2回は動かない ②前向き30回以上で、1回あたりの損益か全体との差が期待と逆の向きだけ外す
③幕内・昇格の連続の途中・30回未満は外さない ④ゲートが平均プラスで外れたら逆向きで登録し直す ⑤毎朝の update の中で週1回動き、戻さない（🛑 2026-12-26 に止めた＝WEEKLY_AUTO）
⑥番付のタブ・検証済みリスト・検証中リスト・週次レビューに理由つきで載る ⑦事前登録の文と手順書にある

実行:  python tests/test_tracker_weekly.py     （pytest 不要。pytest でも動く）
"""
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import signal_lab_tracker as T  # noqa: E402
import verified_list as V  # noqa: E402
import research_map as R  # noqa: E402
from test_tracker_focus import _days, _run, _sig  # noqa: E402


def _h(hid, kind="edge", n=40, avg=-0.05, ex=None, status="tracking", **kw):
    h = {"id": hid, "label": hid, "kind": kind, "filter": {"signal": hid}, "registered_at": "2026-09-01",
         "status": status, "forward": {"k": 0, "n": n, "pct": 0.0, "avgR": avg, "rci_lo": avg - 0.3, "rci_hi": avg + 0.3},
         "baseline": {"excess": ex}}
    h.update(kw)
    return h


def test_week_starts_on_saturday():
    assert T.week_key("2026-12-15") == "2026-12-12"      # 火曜 → その前の土曜
    assert T.week_key("2026-12-18") == "2026-12-12"      # 金曜まで同じ週
    assert T.week_key("2026-12-19") == "2026-12-19"      # 土曜から次の週
    assert T.week_key("2026-12-20") == "2026-12-19"


def test_reasons_follow_the_two_directions():
    assert T.weekly_reasons(_h("e", avg=-0.01)) == ["sign"]
    assert T.weekly_reasons(_h("e0", avg=0.0)) == ["sign"]                       # エッジは平均0でも外す
    assert T.weekly_reasons(_h("e2", avg=0.05, ex=-0.02)) == ["baseline"]          # プラスでも全体より下
    assert T.weekly_reasons(_h("e3", avg=-0.05, ex=-0.02)) == ["sign", "baseline"]
    assert T.weekly_reasons(_h("e4", avg=0.05, ex=0.0)) == []                      # 差がちょうど0は外さない
    assert T.weekly_reasons(_h("e5", avg=0.05, ex=None)) == []                     # 差が計算できない＝見ない
    assert T.weekly_reasons(_h("g", kind="gate", avg=0.0)) == ["sign"]
    assert T.weekly_reasons(_h("g2", kind="gate", avg=-0.2, ex=0.03)) == ["baseline"]
    assert T.weekly_reasons(_h("g3", kind="gate", avg=-0.2, ex=-0.03)) == []
    # 外さないもの
    assert T.weekly_reasons(_h("few", n=29, avg=-0.9)) == []                       # 30回未満
    assert T.weekly_reasons(_h("streak", avg=-0.1, promote_strikes=1)) == []        # 昇格の連続の途中
    assert T.weekly_reasons(_h("top", avg=-0.1, status="promoted")) == []           # 幕内
    assert T.weekly_reasons(_h("done", avg=-0.1, status="retired")) == []
    assert T.weekly_reasons(_h("pair", avg=-0.1, pair="x")) == ["sign"]             # 対の登録も対象


def test_review_runs_once_a_week_and_flips_positive_gates():
    t = {"hypotheses": [_h("bad_edge", avg=-0.1), _h("good_edge", avg=0.1, ex=0.05),
                        _h("bad_gate", kind="gate", avg=0.2, ex=0.1), _h("few", n=10, avg=-1.0)]}
    e = T.weekly_review(t, "2026-12-15")
    by = {h["id"]: h for h in t["hypotheses"]}
    assert [r["id"] for r in e["retired"]] == ["bad_edge", "bad_gate"]
    assert by["bad_edge"]["status"] == "retired" and by["bad_edge"]["retire_reason"] == "weekly"
    assert by["bad_edge"]["retired_at"] == "2026-12-15" and by["bad_edge"]["weekly_why"] == ["sign"]
    assert by["good_edge"]["status"] == "tracking" and by["few"]["status"] == "tracking"
    fl = by["bad_gate__flip"]                                       # 避けるはずが平均プラス＝逆向き（勝ちやすいはず）で数え直す
    assert fl["kind"] == "edge" and fl["status"] == "tracking" and fl["registered_at"] == "2026-12-16"
    assert fl["filter"]["fired_from"] == "2026-12-16" and e["retired"][1]["flip_id"] == "bad_gate__flip"
    assert (e["tracking_before"], e["tracking_after"]) == (4, 3)   # 4本 − 2本 ＋ 逆向き1本
    assert t["weekly_review"]["last_week"] == "2026-12-12"
    t["hypotheses"].append(_h("late_bad", avg=-0.2))
    assert T.weekly_review(t, "2026-12-18") is None                 # 同じ週（金曜まで）は動かない
    assert next(h for h in t["hypotheses"] if h["id"] == "late_bad")["status"] == "tracking"
    e2 = T.weekly_review(t, "2026-12-19")                           # 土曜＝次の週
    assert [r["id"] for r in e2["retired"]] == ["late_bad"]
    assert len(t["weekly_review"]["history"]) == 2
    for i in range(20):                                             # 記録は12週ぶんだけ残す
        T.weekly_review(t, (dt.date(2026, 12, 26) + dt.timedelta(days=7 * i)).isoformat())
    assert len(t["weekly_review"]["history"]) == T.WEEKLY_KEEP


def test_update_runs_it_once_a_week_and_never_brings_back():
    """止める前（WEEKLY_AUTO=True）の動き。戻すときに同じ動きになるよう、決まりそのものは確かめ続ける"""
    orig = T.WEEKLY_AUTO
    T.WEEKLY_AUTO = True
    try:
        _update_runs_it_once_a_week_and_never_brings_back()
    finally:
        T.WEEKLY_AUTO = orig


def test_stopped_on_2026_12_26_update_no_longer_retires():
    """2026-12-26 オーナー「見直しを止める」＝毎朝の update でも、手動の weekly でも外さない（PILLAR_PREREG.md 追記②）"""
    assert T.WEEKLY_AUTO is False and T.WEEKLY_STOPPED == "2026-12-26"
    days = _days(40, start="2026-10-01")
    data = [_sig(d, "x_lose", outcome="tp1" if i % 3 == 0 else "sl") for i, d in enumerate(days)]
    hyps = [{"id": "e_lose", "label": "負ける", "kind": "edge", "filter": {"signal": "x_lose"}, "registered_at": "2026-09-30"}]
    out = {h["id"]: h for h in _run(hyps, data, today="2027-01-02")}          # 土曜＝止める前なら動いた日
    assert out["e_lose"].get("retire_reason") != "weekly", out["e_lose"]
    pre = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "追記②（2026-12-26・オーナー「見直しを止める」）" in pre
    sop = open("AUTOTRADE_LAB_SOP.md", encoding="utf-8").read()
    assert "週1回の番付の見直しは 2026-12-26 の回で止めた" in sop


def _update_runs_it_once_a_week_and_never_brings_back():
    days = _days(60, start="2026-10-01")
    data = [_sig(d, "x_lose", outcome="tp1" if i % 3 == 0 else "sl") for i, d in enumerate(days)]   # 平均マイナス
    data += [_sig(d, "x_win", outcome="tp1" if i % 4 else "sl") for i, d in enumerate(days)]       # 平均プラス
    hyps = [{"id": "e_lose", "label": "負ける", "kind": "edge", "filter": {"signal": "x_lose"}, "registered_at": "2026-09-30"},
            {"id": "e_win", "label": "勝つ", "kind": "edge", "filter": {"signal": "x_win"}, "registered_at": "2026-09-30"}]
    out = {h["id"]: h for h in _run(hyps, data, today="2026-12-15")}
    assert out["e_lose"]["status"] == "retired" and out["e_lose"]["retire_reason"] == "weekly", out["e_lose"]["forward"]
    assert out["e_win"]["status"] == "tracking", out["e_win"]["forward"]
    more = data + [_sig(d, "x_lose") for d in _days(40, start="2026-12-16")]          # そのあと勝ち続けても戻さない
    again = {h["id"]: h for h in _run(list(out.values()), more, today="2027-02-01")}
    assert again["e_lose"]["status"] == "retired" and again["e_lose"]["retired_at"] == "2026-12-15"


def test_lists_and_pages_say_why():
    import generate_track_record_page as G
    import auto_weekly_review as A
    t = {"updated_at": "2026-12-15", "hypotheses": [_h("bad_edge", avg=-0.1), _h("ok", avg=0.1, ex=0.1)]}
    T.weekly_review(t, "2026-12-15")
    html = G.build_banzuke_section(t)
    assert "📅 週1回の番付の見直し" in html and "最後の見直し: <strong>2026-12-15</strong>" in html
    assert "外したもの：bad_edge" in html
    assert "採点中1本の公開リーグ戦" in html
    # 🔁 2026-12-15 検証済みへ移したものは一覧を出さず、理由ごとの本数とリンクだけ
    assert "⚰️ 検証済みへ移したもの（1本）" in html and "📅 週1回の見直し 1本" in html and 'href="research-list.html"' in html
    assert "<th>外した理由" not in html and "登録したあとの成績の数字" in html
    assert "まだ1回も動いていません" in G.build_weekly_box({"hypotheses": []})
    md = "\n".join(V.render_tracker([{"id": "bad_edge", "name": "x", "kind": "edge", "status": "retired", "reason": "weekly",
                                       "registered": "2026-09-01", "on": "2026-12-15", "n": 40, "mean": -0.1, "lo": -0.4,
                                       "hi": 0.2, "why": T.RETIRE_WORDS["weekly"]}]))
    assert "📅 週1回の見直しで外した" in md and "週1回の番付の見直し" in md
    assert "週1回の番付の見直し" in R._ended_why({"status": "retired", "retire_reason": "weekly"})
    b = A.summarize_banzuke(t, dt.datetime(2026, 12, 14), dt.datetime(2026, 12, 21))
    assert [h["id"] for h in b["outs"]] == ["bad_edge"] and (b["n_active"], b["n_ended"]) == (1, 1)
    sec = A.render_banzuke_section(b)
    assert "📅 週1回の見直し" in sec and "採点中 1 本" in sec


def _row(day, ticker="GC=F", tf="4h", outcome="tp1", signal="x_a", long=True):
    r = _sig(day, signal, long=long, outcome=outcome, tf=tf)
    r["ticker"] = ticker
    return r


def test_active_union_counts_each_signal_once_after_registration():
    data = [_row("2026-10-01", signal="x_a"),                          # 登録前＝数えない
            _row("2026-11-02", signal="x_a"), _row("2026-11-03", signal="x_a", outcome="sl"),
            _row("2026-11-04", signal="x_b", tf="1h"),                 # 2つのエッジに当てはまる → 1回だけ
            _row("2026-11-05", signal="x_c"),                          # 終わったエッジだけに当てはまる → 数えない
            _row("2026-11-06", signal="x_a", long=False)]              # 昇格したゲート（ショート）→ 除く
    data[3]["confirming_signals"] = ["x_a"]
    hyps = [{"id": "ea", "kind": "edge", "status": "tracking", "filter": {"signal": "x_a"}, "registered_at": "2026-11-01"},
            {"id": "eb", "kind": "edge", "status": "promoted", "filter": {"signal": "x_b"}, "registered_at": "2026-11-01"},
            {"id": "ec", "kind": "edge", "status": "retired", "filter": {"signal": "x_c"}, "registered_at": "2026-11-01"},
            {"id": "g", "kind": "gate", "status": "promoted", "filter": {"direction": "short"}, "registered_at": "2026-11-01"},
            {"id": "g2", "kind": "gate", "status": "tracking", "filter": {"signal": "x_a"}, "registered_at": "2026-11-01"}]
    u = T.active_union({"hypotheses": hyps}, data, data)
    assert (u["n_edges"], u["n_gates"], u["from"]) == (2, 1, "2026-11-01")
    assert u["all"]["n"] == 3 and u["all"]["k"] == 2, u["all"]          # 11/02・11/03・11/04
    assert u["by_tf"]["1h"]["all"]["n"] == 1 and u["by_tf"]["4h"]["all"]["n"] == 2
    assert u["base"]["n"] == 5                                         # 同じ期間（11/01〜）の全シグナル
    b = T.union_brief(u)
    assert (b["n_edges"], b["n"], b["base_n"]) == (2, 3, 5)


def test_weekly_review_keeps_the_union_before_and_after():
    t = {"hypotheses": [_h("bad_edge", avg=-0.1), _h("ok", avg=0.1, ex=0.1)]}
    seen = []
    e = T.weekly_review(t, "2026-12-15", union=lambda tt: seen.append(
        sum(1 for h in tt["hypotheses"] if h["status"] == "tracking")) or {"n_edges": seen[-1]})
    assert seen == [2, 1] and e["union_before"] == {"n_edges": 2} and e["union_after"] == {"n_edges": 1}


def test_page_shows_the_union_with_its_caveat():
    import generate_track_record_page as G
    u = {"n_edges": 2, "n_gates": 1, "from": "2026-11-01",
         "all": {"k": 2, "n": 3, "pct": 66.7, "avgR": 0.25, "rci_lo": -0.5, "rci_hi": 1.0},
         "base": {"k": 3, "n": 5, "pct": 60.0, "avgR": 0.1, "rci_lo": -0.4, "rci_hi": 0.6},
         "by_tf": {k: {"all": {"n": 0}, "base": {"n": 0}} for k, _ in T.UNION_TFS}}
    top = G.build_union_top(u)
    assert "いま研究中の条件に当てはまるシグナルの成績" in top and "3回・勝率 66.7%" in top and "+0.250R" in top
    assert "実力より良く見えやすい" in top and 'href="#banzuke"' in top
    # 2026-12-15 法務チェック：片方だけ太字にしない・95%の幅・仮想で手数料の前・0との関係は数字から
    assert "<b>+0.250R</b>" not in top and "（95%の幅 -0.50〜+1.00）" in top and "手数料やスプレッドを引く前" in top
    assert "損益なし（0）と区別できません" in top
    assert G._zero_word({"rci_lo": 0.01, "rci_hi": 0.2}).startswith("平均の幅は0より上ですが")
    assert G._zero_word({"rci_lo": -0.3, "rci_hi": -0.01}) == "平均の幅は0より下です。"
    t = {"hypotheses": [_h("ok", avg=0.1, ex=0.1)], "weekly_review": {"history": [
        {"date": "2026-12-15", "retired": [{"id": "x"}], "union_before": {"n_edges": 3, "n": 10, "avgR": -0.1},
         "union_after": {"n_edges": 2, "n": 3, "avgR": 0.25, "base_n": 5, "base_avgR": 0.1}}]}}
    sec = G.build_banzuke_section(t, u)
    assert "📈 いま研究中の条件に当てはまるシグナルの成績" in sec and "まだ無し" in sec     # 時間足ごと（0回の行）
    assert "週ごとの移り変わり" in sec and "-0.100R（10回）→ <strong>+0.250R</strong>（3回）" in sec
    assert G.UNION_CAVEAT in sec and "生き残ったものだけを見る偏り" in G.UNION_CAVEAT
    assert G.build_union_top(None) == "" and G.build_union_section(None, t) == ""
    assert G.compute_union({"hypotheses": []}) is None
    html = G.build_html([], t, u)                                    # タブの前に1行
    assert html.index("いま研究中の条件に当てはまるシグナルの成績") < html.index('class="tab-bar"')


def test_list_page_keeps_the_numbers_of_what_moved():
    # 2026-12-15 法務チェック：成績のページから一覧を外したので、終わった仮説の数字は検証中リストに残す
    assert R.fwd_result({"n": 212, "avgR": -0.153, "rci_lo": -0.388, "rci_hi": 0.083}) == \
        "登録したあと 212回・1回あたりの損益は損切りの幅の −0.15倍（95％の幅 −0.39倍〜+0.08倍）"
    assert R.fwd_result({"n": 0}) == "登録したあとの決済 0回" and R.fwd_result(None) == "登録したあとの決済 0回"
    table = R._moved_table([{"name": "a", "why": "b", "on": "2026-12-15", "result": R.fwd_result({"n": 3, "avgR": 0.1,
                                                                                               "rci_lo": -0.2, "rci_hi": 0.4})},
                            {"name": "c", "why": "d", "on": ""}])
    assert "<th>登録したあとの成績</th>" in table and "3回・1回あたりの損益" in table and "<td>—</td>" in table
    import check_plain_japanese as C
    assert not C.check_html(table), C.check_html(table)


def test_prereg_and_sop_say_so():
    pre = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## 週1回の番付の見直し" in pre
    for s in ("**前向き30回以上**", "**土曜**", "**平均が0以下**", "**平均が0以上**", "**差がマイナス**", "**差がプラス**", "**戻さない**"):
        assert s in pre, s
    assert (T.WEEKLY_MIN_N, T.WEEKLY_ANCHOR) == (30, 5)
    sop = open("SIGNAL_LAB_SOP.md", encoding="utf-8").read()
    assert "週1回の番付の見直し" in sop and "signal_lab_tracker.py weekly" in sop
    wf = open(".github/workflows/research-lists.yml", encoding="utf-8").read()
    assert "'signal-lab-tracker.json'" in wf                     # 外したら検証済みリストを作り直す


if __name__ == "__main__":
    fails = 0
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        try:
            fn()
            print(f"  ✅ {name}")
        except AssertionError as e:
            fails += 1
            print(f"  ❌ {name}: {e}")
    print(f"--- {len(tests) - fails}/{len(tests)} 合格 ---")
    sys.exit(1 if fails else 0)
