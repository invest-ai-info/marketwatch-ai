# -*- coding: utf-8 -*-
"""research_map.py（いま検証中のこと＝研究の地図）の約束ごとのテスト。2026-09-26 新設。

固定すること: 追っている仮説は漏れなく1回ずつ載る／終わった仮説は「終わった検証」へ／登録したがまだ集計に
入っていない仮説も「登録したばかり」で載る（翌朝の集計を待たずに一覧へ）／データが無くてもタブは落ちない／
文字はエスケープする／成績ページにタブと #map の直リンクがある／地図が壊れても成績ページは作れる。

実行:  python tests/test_research_map.py     （pytest 不要。pytest でも動く）
"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import check_plain_japanese as C  # noqa: E402
import generate_track_record_page as G  # noqa: E402
import research_map as R  # noqa: E402
import signal_lab_tracker as T  # noqa: E402


def _all_rows(m):
    return [r for th in m["themes"] for r in th["rows"]]


def test_every_live_hypothesis_listed_exactly_once():
    t = json.load(open(R.TRACKER_FILE, encoding="utf-8"))
    m = R.collect()
    ids = [r["id"] for r in _all_rows(m)]
    live = [h["id"] for h in t["hypotheses"] if h.get("status") in ("tracking", "promoted")]
    assert len(ids) == len(set(ids))
    assert set(live) <= set(ids)
    ended = [h for h in t["hypotheses"] if h.get("status") not in ("tracking", "promoted")]
    assert len(m["ended"]) == len(ended)
    assert m["n_active"] == len(ids)


def test_theme_follows_filter_keys():
    assert R.theme_of({"family": "tf", "adx_band": "weak"}) == "env"
    assert R.theme_of({"fbias": "mismatch"}) == "env"
    assert R.theme_of({"rsi_band": "mid", "signal": "bb_lower_touch"}) == "state"
    assert R.theme_of({"family": "tf", "blocked": True}) == "wall"
    assert R.theme_of({"group": "metal", "direction": "long"}) == "basic"


def test_next_checkpoint_matches_tracker_rule():
    h = {"holdout_pass": False, "last_eval_n": 170}
    assert R.next_checkpoint(h) == 240                      # 80 の倍数で次
    h = {"holdout_pass": True, "last_eval_n": 60}
    assert R.next_checkpoint(h) == 90                       # 昇格の候補は 30 ごと
    assert R.next_checkpoint({}) == T.PROMOTE_MIN_N


def test_registered_but_not_yet_counted_is_shown_as_new():
    t = json.load(open(R.TRACKER_FILE, encoding="utf-8"))
    reg = T.REGISTER_ENVPROFILE_2026_09_26["register"]
    ids = {s["id"] for s in reg}
    t2 = dict(t, hypotheses=[h for h in t["hypotheses"] if h.get("id") not in ids])
    pend = {s["id"] for s in R.registered_not_yet_tracked(t2)}
    assert ids <= pend
    # 集計に入った後（同じ id か同じ条件がある）は「登録したばかり」に出さない
    t3 = dict(t2, hypotheses=t2["hypotheses"] + [dict(s, status="tracking") for s in reg])
    assert not ids & {s["id"] for s in R.registered_not_yet_tracked(t3)}
    moved = [dict(s, id=s["id"] + "_x", status="tracking") for s in reg]   # id が違っても条件が同じなら登録済み
    t4 = dict(t2, hypotheses=t2["hypotheses"] + moved)
    assert not ids & {s["id"] for s in R.registered_not_yet_tracked(t4)}


def test_missing_data_does_not_break_the_tab():
    empty = tempfile.mkdtemp()
    html = R.build_pane(root=empty)
    assert 'id="pane-map"' in html and "まだ集計がありません" in html


def test_text_is_escaped():
    m = R.collect()
    m["themes"] = [{"key": "basic", "title": "t", "desc": "d", "rows": [dict(
        _all_rows(R.collect())[0], name="<script>alert(1)</script>", pair_name=None)]}]
    html = R.build_pane(model=m)
    assert "<script>alert(1)</script>" not in html and "&lt;script&gt;" in html


def test_track_record_page_has_tab_and_direct_link():
    sig = [s for s in G.load_json(G.SIGNALS_LOG_FILE) if not G.is_weekend_closed_fire(s)][:50]
    html = G.build_html(sig, G.load_json(G.TRACKER_FILE) or None)
    assert html.count('data-tab="map"') == 1 and html.count('id="pane-map"') == 1
    assert "location.hash" in html and "hashchange" in html
    assert html.index('data-tab="map"') < html.index('data-tab="banzuke"')


def test_track_record_page_survives_broken_map():
    orig = R.build_pane

    def boom(*a, **k):
        raise RuntimeError("壊れた")
    R.build_pane = boom
    try:
        pane = G.build_research_map_section()
    finally:
        R.build_pane = orig
    assert 'id="pane-map"' in pane and "作れませんでした" in pane


def test_post_hoc_notes_point_at_real_ids_and_are_shown():
    # 注記の id の打ち間違いで注記が黙って消えないように（2026-09-26 法務チェック G3）
    reg = {s["id"] for name in dir(T) if name.isupper() for v in [getattr(T, name)]
           if isinstance(v, dict) and isinstance(v.get("register"), list) for s in v["register"]}
    wall = set((json.load(open(R.WALL_LAB, encoding="utf-8")).get("forward") or {}))
    wall |= set((json.load(open(R.STOP_LAB, encoding="utf-8")).get("forward") or {}))   # 損切りラボ（4h|mr|A30 など）
    assert set(R.POST_HOC_NOTES) <= reg | wall
    # 🔁 2026-12-15 注記の付いた仮説が終わる（週1回の番付の見直しで ep_fbias_* が検証済みへ）と、本物の記録では注記が出なくなる
    #    ＝本物の記録のいまの状態に頼らず、注記の付いた仮説を採点中にした写しで確かめる
    t = json.load(open(R.TRACKER_FILE, encoding="utf-8-sig"))
    for h in t["hypotheses"]:
        if h.get("id") == "ep_fbias_mismatch":
            h["status"] = "tracking"
    with tempfile.TemporaryDirectory() as d:
        json.dump(t, open(os.path.join(d, R.TRACKER_FILE), "w", encoding="utf-8"), ensure_ascii=False)
        html = R.build_pane(root=d)
    assert "約50の区分を調べて見つかった1つ" in html


def test_wording_avoids_assertive_labels():
    # 法務チェック（2026-09-26）: 断定に読める「確かめられた」「避けたほうがよい」を表示に出さない
    html = R.build_pane()
    assert "確かめられた" not in html and "避けたほうがよい" not in html
    assert R.verdict_plain("確かめられた・効きやすい").startswith("厳しい基準を満たした")
    assert "確かめられた" not in R.verdict_plain("確かめられた・効きにくい")


def test_plain_japanese_only_indicator_names_remain():
    # やさしい日本語の検査で残してよいのは、説明を付けた指標名 ADX だけ（ほかの規則の指摘は 0 件）
    found = C.check_html("<html><head><title>いま検証中のこと</title></head><body><main>"
                         + R.build_pane() + "</main></body></html>")
    others = [f for f in found if not (f[0] == "英字の略語" and "ADX" in f[1])]
    assert not others, others



def _dump(d, name, obj):
    with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)


def _unexplained(pane):
    found = C.check_html("<html><head><title>いま検証中のこと</title></head><body><main>"
                         + pane + "</main></body></html>")
    return [f for f in found if f[0] == "用語の説明が無い"]


_MACD_RETIRED = {"hypotheses": [
    {"id": "state_macdg_below", "status": "retired", "registered_at": "2026-07-20",
     "retired_at": "2026-08-01", "filter": {"signal": "macd_golden", "ma_pos": "below_both"}}]}


def test_terms_explained_when_first_seen_in_exit_section():
    # 2026-11-27: ②に MACD の仮説が無くなり（終わって⑤へ）、③の出口の表で初めて「MACD」が出たのに説明が付かなかった
    d = tempfile.mkdtemp()
    _dump(d, R.TRACKER_FILE, _MACD_RETIRED)          # 記録に無いと、登録だけの仮説として②に載ってしまう
    _dump(d, R.EXIT_LAB, {"is_until": "2026-09-25", "flagged_forward": [
        {"tf": "4h", "entry": "macd_dead", "side": "short", "group": "index", "sl": "be", "tp": "none",
         "vs_base": {"n": 35}, "state": "🟡蓄積中"}]})
    pane = R.build_pane(root=d)
    assert "MACDのデッドクロス" in pane
    assert not _unexplained(pane), _unexplained(pane)


def test_terms_explained_when_first_seen_in_ended_section():
    # 同じ日: 終わった仮説（⑤）にだけ MACD が出るときも、初めて出たところで説明する
    # 🔁 2026-12-15 オーナー「シグナル品質トラッキングの内容も検証済みのものは外して」＝成績のページの⑤は一覧を出さず、
    #    本数と検証中リストへのリンクだけ（一覧は検証中リストの「⏹ 検証済みリストへ移したもの」に残る）
    d = tempfile.mkdtemp()
    _dump(d, R.TRACKER_FILE, _MACD_RETIRED)
    pane = R.build_pane(root=d)
    assert "⑤ 終わった検証（1本）＝検証済みリストへ移しました" in pane and "⏹ 見込みなし 1本" in pane
    assert 'href="research-list.html"' in pane and "MACDのゴールデンクロス" not in pane
    assert not _unexplained(pane), _unexplained(pane)
    page = R.build_list_page(root=d)                    # 一覧は検証中リストに残る
    assert "MACDのゴールデンクロス" in page


def test_study_lists_read_forward_records_and_drop_judged():
    # 2026-10-01 オーナー「今進めている研究はすべて…研究中一覧、検証中一覧に簡潔に短くまとめて」
    d = tempfile.mkdtemp()
    _dump(d, R.YORI_FWD, {"fwd_start": "2026-09-29", "goal": 1000, "titles": {"F1": "a", "F5": "b"}, "verdicts": {},   # F2 は見込みなしで止めた・F3 は入れ替えで終了（RETIRED）
                          "trades": [{"c": "F1"}, {"c": "F1"}]})
    _dump(d, R.COMBO_FWD, {"result": {"now": {"n": 3}, "checkpoints": {}}})
    paused = R._ea_paused
    R._ea_paused = lambda root=".": None                                            # 動いているときの表示を確かめる
    try:
        head = R.build_pane(root=d).split("① 定期的に回している研究")[0]
    finally:
        R._ea_paused = paused
    assert "📋 研究中・検証中の一覧" in head and "🧪 検証中" in head and "🔬 研究中" in head
    assert "形1 2回・形2 0回（それぞれ1000回で1回だけ判定）" in head and "向きだけ残った" not in head   # 🔁 2026-12-15 組み合わせの前向きは研究の入れ替えで終了
    assert "10月31日までに届いた合図を数え、11月8日以降に1回だけ判定" in head   # 記録ができる前から載る
    assert "株主優待" not in head                                                  # データ集めのフォルダが無ければ出さない
    assert "手元だけで進めている研究があります" in head
    for private in ("見張り番", "5分足", "取引の記録から", "MT5", "AT3", "J4F"):   # 個人の取引・記号は出さない
        assert private not in head, private
    # 判定が出たら一覧から外れる
    _dump(d, R.YORI_FWD, {"fwd_start": "2026-09-29", "goal": 1000, "titles": {"F1": "a"}, "verdicts": {"F1": {"status": "stop"}}, "trades": []})
    _dump(d, R.AUTO_FWD, {"kind": "forward", "cut_end": "2026-10-31", "decide_on": "2026-11-08", "summary": {"n": 30},
                          "verdicts": {"AT3": {"status": "stop"}}})
    _dump(d, R.COMBO_FWD, {"result": {"now": {"n": 150}, "checkpoints": {"50": {}, "100": {}, "150": {}}}})
    os.makedirs(os.path.join(d, "yutai-edinet"))
    head = R.build_pane(root=d).split("① 定期的に回している研究")[0]
    assert "寄り付き" not in head and "練習用の口座" not in head and "向きだけ残った" not in head
    assert "株主優待" not in head   # 🔁 2026-11-20 J9 は J-Quants の数で数える研究＝準備中でも出さない（相談メモ⑪ の D）


def test_study_list_shows_progress_from_the_ea_record():
    d = tempfile.mkdtemp()
    _dump(d, R.AUTO_FWD, {"kind": "forward", "fwd_start": "2026-10-01", "cut_end": "2026-10-31", "decide_on": "2026-11-08",
                          "summary": {"n": 12}, "verdicts": {}})
    paused = R._ea_paused
    R._ea_paused = lambda root=".": None
    try:
        assert "12回（10月31日までに届いた合図を数え、11月8日以降に1回だけ判定）" in R.build_pane(root=d)
    finally:
        R._ea_paused = paused
    assert R._ea_dates(ROOT) == ("2026-10-01", "2026-10-31", "2026-11-08")       # ea_ledger.py の決まりと同じ日


def test_paused_ea_study_is_not_shown_as_ongoing():
    # 2026-10-01 夜 オーナー決定で自動で建てる検証は止めている＝「検証中」に出さない（ea_ledger.py の PAUSED_SINCE が単一の真実）
    assert R._ea_paused(ROOT) == "2026-10-01"
    d = tempfile.mkdtemp()
    _dump(d, R.AUTO_FWD, {"kind": "forward", "summary": {"n": 3}, "verdicts": {}})
    assert "練習用の口座" not in R.build_pane(root=d)


def test_month_turn_forward_is_listed_until_both_are_stopped():
    d = tempfile.mkdtemp()
    head = R.build_pane(root=d).split("① 定期的に回している研究")[0]
    assert "株価指数の月末月初（米国・日本）" in head and "2026-10-06 から" in head      # 記録ができる前から載る
    assert "米国 0回・日本 0回" in head and "最初の記録は11月上旬" in head
    _dump(d, R.CAL_FWD, {"section": "R3F", "fwd_start": "2026-10-06", "goal": 36, "verdicts": {"Q3": {"status": "stop"}},
                         "trades": [{"c": "Q1"}, {"c": "Q1"}, {"c": "Q3"}]})
    head = R.build_pane(root=d).split("① 定期的に回している研究")[0]
    assert "株価指数の月末月初（米国）" in head and "米国 2回" in head and "日本" not in head.split("株価指数の月末月初")[1][:40]
    assert "最初の記録は" not in head
    _dump(d, R.CAL_FWD, {"section": "R3F", "fwd_start": "2026-10-06", "goal": 36,
                         "verdicts": {"Q1": {"status": "stop"}, "Q3": {"status": "stop"}}, "trades": []})
    assert "株価指数の月末月初" not in R.build_pane(root=d)



# ── 🆕 2026-10-07 検証中リスト（市場ごとに仕分けた公開ページ・research-list.html）
def test_market_of_filter():
    assert R.market_of({"group": "jpy_fx"}) == R.market_of({"group": "other_fx"}) == R.market_of({"asset_class": "fx"}) == "fx"
    assert R.market_of({"ticker": "USDJPY"}) == R.market_of({"ticker": "EURUSD=X"}) == "fx"
    assert R.market_of({"group": "index"}) == R.market_of({"ticker": "NKD=F"}) == R.market_of({"group": "rates"}) == "index"
    assert R.market_of({"group": "metal"}) == R.market_of({"group": "btc"}) == R.market_of({"ticker": "CL=F"}) == "commodity"
    assert R.market_of({}) == R.market_of({"group": "all", "direction": "long"}) == "all"
    assert [k for k, *_ in R.MARKETS] == ["jp", "fx", "index", "commodity", "all"]


def _list_root():
    d = tempfile.mkdtemp()
    hyps = [{"id": "zz_fx", "filter": {"group": "jpy_fx", "direction": "long"}, "status": "tracking",
             "registered_at": "2026-09-01", "forward": {"n": 3}},
            {"id": "zz_ix", "filter": {"group": "index", "direction": "short"}, "status": "tracking",
             "registered_at": "2026-09-02", "forward": {"n": 4}},
            {"id": "zz_all", "filter": {"direction": "long", "tf": "4h"}, "status": "tracking",
             "registered_at": "2026-09-03", "forward": {"n": 5}}]
    _dump(d, R.TRACKER_FILE, {"updated_at": "2026-10-07", "hypotheses": hyps})
    _dump(d, R.GAP_FWD, {"fwd_start": "2026-10-07", "goal_days": 250, "verdicts": {}, "marker_verdicts": {}, "summary": {"days": 3}})
    _dump(d, R.MARKET_DIP_FWD, {"fwd_start": "2026-10-08", "goal_down_days": 30, "titles": {"X5": "a"}, "verdicts": {},
                                "summary": {"days": 2, "down_days": 1}})
    _dump(d, R.J10B_RECORDS, {"registered": "J10b", "start": "2026-10-07", "goal_days": 20, "records": [], "verdict": None})
    _dump(d, R.J46_RSS, {"registered": "J46R", "start": "2026-10-27", "records": [], "days": {}, "verdict": None})
    _dump(d, R.CAL_FWD, {"fwd_start": "2026-10-06", "goal": 36, "verdicts": {}, "trades": []})
    return d


def _section(page, key):
    after = page.split(f'<h2 id="{key}">', 1)[1]
    return after.split("<h2 ", 1)[0]


def test_list_page_sorts_everything_by_market():
    page = R.build_list_page(root=_list_root())
    jp, fx, ix, al = (_section(page, k) for k in ("jp", "fx", "index", "all"))
    assert "前の日の終わりの値段から離れて始まった日本株" in jp and "寄り付きの前の気配" in jp
    assert "相場全体が安く始まった朝" not in jp                               # J25F は 2026-12-15 の入れ替えで終了
    assert "その週にいちばん上げた日本株は、次の1週間に弱いか" not in jp                           # WR1F は 2026-12-19 の入れ替えで終了
    assert "寄り付きの前の注文の多さ" in jp and "寄り付きの前の注文の多さ" not in fx      # J46（2026-10-22）
    assert "流動性の高い約400銘柄を自動で記録" in jp and "2026-10-27 から" in jp            # J46R
    assert "株価指数の月末月初" in ix and "株価指数の月末月初" not in jp
    names = {h: R.T.plain_name(f) for h, f in (("fx", {"group": "jpy_fx", "direction": "long"}),
                                                ("ix", {"group": "index", "direction": "short"}))}
    assert names["fx"] in fx and names["fx"] not in jp and names["ix"] in ix
    assert "為替だけを対象にした前向きの確かめは、いまはありません" in fx
    assert "シグナルが出た場面の条件（仮説）の採点" not in page               # 仮説は市場ごとの表に分けて載せる
    for private in ("J4F", "J10b", "J13F", "J25F", "AT3", "MT5", "5分足", "見張り番"):   # 記号・個人の取引は出さない
        assert private not in page, private


def test_nasdaq_night_forward_is_listed():
    """2026-12-19 NYNF：記録ができたら株価指数の表に載り、やさしい日本語の検査を通る・判定が出たら外れる"""
    import nasdaq_night_forward as F
    d = _list_root()
    for v, shown in (({}, True), ({"A": {"status": "stop"}}, False)):
        with open(os.path.join(d, R.NYN_FWD), "w", encoding="utf-8") as f:
            json.dump(dict(F.empty_state(), verdicts=v), f, ensure_ascii=False)
        page = R.build_list_page(root=d)
        assert ("ナスダック100を、夜のあいだだけ持つ" in _section(page, "index")) is shown
        assert not [x for x in C.check_html(page) if not (x[0] == "英字の略語" and "ADX" in x[1])]


def test_london_us_forward_is_listed():
    """2026-12-19 LN3F：記録ができたら株価指数の表に載り、やさしい日本語の検査を通る・判定が出たら外れる"""
    import london_us_forward as F
    d = _list_root()
    for v, shown in (({}, True), ({"U": {"status": "stop"}}, False)):
        with open(os.path.join(d, R.LN3_FWD), "w", encoding="utf-8") as f:
            json.dump(dict(F.empty_state(), verdicts=v), f, ensure_ascii=False)
        page = R.build_list_page(root=d)
        assert ("ロンドンが下げ、米国が上げている日に" in _section(page, "index")) is shown
        assert not [x for x in C.check_html(page) if not (x[0] == "英字の略語" and "ADX" in x[1])]


def test_both_down_forward_is_listed():
    """2026-12-19 LN4F：記録ができたら株価指数の表に載り、やさしい日本語の検査を通る・判定が出たら外れる"""
    import both_down_forward as F
    d = _list_root()
    for v, shown in (({}, True), ({"D": {"status": "stop"}}, False)):
        with open(os.path.join(d, R.LN4_FWD), "w", encoding="utf-8") as f:
            json.dump(dict(F.empty_state(), verdicts=v), f, ensure_ascii=False)
        page = R.build_list_page(root=d)
        assert ("ロンドンも米国も下げている日に" in _section(page, "index")) is shown
        assert not [x for x in C.check_html(page) if not (x[0] == "英字の略語" and "ADX" in x[1])]


def test_london_only_forward_is_listed():
    """2026-12-19 LN5F：記録ができたら株価指数の表に載り、やさしい日本語の検査を通る・判定が出たら外れる"""
    import london_only_forward as F
    d = _list_root()
    for v, shown in (({}, True), ({"S": {"status": "stop"}}, False)):
        with open(os.path.join(d, R.LN5_FWD), "w", encoding="utf-8") as f:
            json.dump(dict(F.empty_state(), verdicts=v), f, ensure_ascii=False)
        page = R.build_list_page(root=d)
        assert ("ロンドンだけ上げて米国が下げている日に" in _section(page, "index")) is shown
        assert not [x for x in C.check_html(page) if not (x[0] == "英字の略語" and "ADX" in x[1])]


def test_the_two_returned_with_stops_are_listed():
    """2026-12-19 R12S・CIS：記録ができたら載り、やさしい日本語の検査を通る・判定が出たら外れる"""
    import carry_stop_forward as A
    import rebalance_stop_forward as B
    d = _list_root()
    for F, f, sec, word in ((A, R.CIS_FWD, "all", "それだけ損切りします"), (B, R.REBS_FWD, "index", "5％逆に動いたら")):
        for v, shown in (({}, True), ({F.ARM: {"status": "stop"}}, False)):
            with open(os.path.join(d, f), "w", encoding="utf-8") as fh:
                json.dump(dict(F.empty_state(), verdicts=v), fh, ensure_ascii=False)
            page = R.build_list_page(root=d)
            assert (word in _section(page, sec)) is shown
            assert not [x for x in C.check_html(page) if not (x[0] == "英字の略語" and "ADX" in x[1])]


def test_bond_month_forward_is_listed():
    """2026-12-23 BF1F：記録ができたら載り、やさしい日本語の検査を通る・判定が出たら外れる"""
    import bond_month_forward as F
    d = _list_root()
    for v, shown in (({}, True), ({"M": {"status": "stop"}}, False)):
        with open(os.path.join(d, R.BOND_FWD), "w", encoding="utf-8") as f:
            json.dump(dict(F.empty_state(), verdicts=v), f, ensure_ascii=False)
        page = R.build_list_page(root=d)
        assert ("米国債を買って持つ" in _section(page, "all")) is shown
        assert not [x for x in C.check_html(page) if not (x[0] == "英字の略語" and "ADX" in x[1])]


def test_list_page_is_plain_framed_and_has_disclaimers():
    page = R.build_list_page(root=_list_root())
    found = [f for f in C.check_html(page) if not (f[0] == "英字の略語" and "ADX" in f[1])]
    assert not found, found
    import re
    import apply_site_frame as F
    navs = set(re.findall(r'class="nav-btn[^"]*"\s+href="([^"]+)"', page))
    assert navs == {h for h, _ in F.NAV_BUTTONS} and 'class="nav-btn current" href="track-record.html"' in page
    assert page.count('data-disclaimer="kinsho-v1"') >= 2 and "<title>いま検証中の一覧（日本株・為替・株価指数など）｜時短投資ラボ</title>" in page
    assert "<style data-mw-frame>" in page and 'href="track-record.html#map"' in page
    empty = tempfile.mkdtemp()
    assert "いまはありません" in R.build_list_page(root=empty)                # データが無くてもページは作る


def test_list_page_is_written_committed_sitemapped_and_linked():
    import generate_market_news as M
    orig = R.write_list_page

    def boom(*a, **k):
        raise RuntimeError("壊れた")
    R.write_list_page = boom
    try:
        G.write_research_list()                                               # 作れなくても成績ページは止めない
    finally:
        R.write_list_page = orig
    wf = open(".github/workflows/technical-alerts.yml", encoding="utf-8").read()
    assert "track-record.html research-list.html" in wf
    assert '"research-list.html",' in open("check_site_consistency.py", encoding="utf-8").read()
    assert '("research-list.html",' in open("generate_market_news.py", encoding="utf-8").read()
    assert 'href="research-list.html"' in R.build_pane() and 'href="research-list.html"' in M.build_research_band()


# ── トップの「このサイトがしていること」の帯・はじめての方へ・ナビの名前（2026-09-26 オーナー判断「研究を主軸に」）
def test_research_band_counts_published_journal_and_picks_latest():
    import glob
    import re
    import generate_market_news as M
    n, latest = M._latest_signal_lab()
    pub = []
    for p in glob.glob("guide-signal-lab-*.html"):
        mm = re.match(r"guide-signal-lab-(\d+)\.html$", p)
        if mm and '<meta name="robots" content="noindex' not in open(p, encoding="utf-8").read():
            pub.append((int(mm.group(1)), p))
    assert n == len(pub) and latest[0] == max(pub)[1]
    band = M.build_research_band()
    assert 'href="track-record.html#map"' in band and 'href="guide-how-we-research.html"' in band
    assert "勝率" not in band                      # トップに成績の数字は出さない（法務チェック）


def test_research_band_never_breaks_the_top_page():
    import generate_market_news as M
    orig = R.collect

    def boom(*a, **k):
        raise RuntimeError("壊れた")
    R.collect = boom
    try:
        assert M.build_research_band() == ""
    finally:
        R.collect = orig


def test_start_page_is_linked_ad_free_and_plain():
    import inject_ads as I
    name = "guide-how-we-research.html"
    assert name in I.DENY_EXACT
    assert f'href="{name}"' in open("guides.html", encoding="utf-8").read()
    assert f'href="{name}"' in R.build_pane()
    page = open(name, encoding="utf-8").read()
    assert page.count('data-disclaimer="kinsho-v1"') >= 3
    assert not C.check_html(page), C.check_html(page)


def test_nav_label_for_track_record_is_the_same_everywhere():
    # ナビの名前の単一の真実は apply_site_frame.NAV_BUTTONS。生成スクリプトのナビも同じ名前であること
    import glob
    import re
    import apply_site_frame as F
    # 2026-11-15〜 静的ページはトップと同じ新しいナビ（apply_site_frame.NAV_V2）になる＝その名前と比べる
    label = dict(F.NAV_BUTTONS)["track-record.html"]
    label_v2 = dict(F.NAV_V2)["track-record.html"]
    bad = []
    # 手元だけにある GitHub 側の古い写し（`_gmn_remote.py` など）は動かないので見ない
    pys = [p for p in glob.glob("*.py") if not re.fullmatch(r"_.+_remote\.py", p)]
    for p in pys + ["guides.html", "about.html", "contact.html", "privacy.html", "holdings.html"]:
        text = open(p, encoding="utf-8").read()
        want = label_v2 if (p.endswith(".html") and "nav-bar mwf-nav mwf-v2" in text) else label
        for m in re.finditer(r'<a class="nav-btn(?: current)?" href="track-record\.html"(?: aria-current="page")?>([^<]*)</a>',
                             text):
            if m.group(1) != want:
                bad.append((p, m.group(1)))
    assert not bad, bad


def test_top_band_title_never_shows_win_rates():
    # 法務チェック（2026-09-26 グレー1）: トップ（広告のあるページ）に研究日誌の題名の勝率を出さない
    import re
    import generate_market_news as M
    cases = {
        "4時間足だけ63.9%で優位？ 時間足の比較【研究日誌 #086】": "研究日誌 #086",
        "株価指数68.6%から38.8%に急落【研究日誌 #100】": "研究日誌 #100",
        "ゴールデンクロスは買いの合図？ 勝率の比較【研究日誌 #008】": "ゴールデンクロスは買いの合図？【研究日誌 #008】",
    }
    for title, want in cases.items():
        assert M.research_band_title(title) == want, (title, M.research_band_title(title))
    import glob
    for p in glob.glob("guide-signal-lab-*.html"):
        t = re.search(r"<title>(.*?)</title>", open(p, encoding="utf-8").read(), re.S)
        if t:
            shown = M.research_band_title(t.group(1), p)
            assert not re.search(r"\d+(?:\.\d+)?\s*[%％]|勝率|ポイント", shown), (p, shown)


def test_track_record_hides_ai_lessons_and_repeatability():
    # 法務チェック（2026-09-26 黒）: AI が書いた「教訓」「再現性」は公開ページに出さない（データは残す）
    sig = [s for s in G.load_json(G.SIGNALS_LOG_FILE) if not G.is_weekend_closed_fire(s)]
    pane = G.build_outcome_analysis_section(sig)
    for w in ("教訓", "再現性", "積極的", "サイズアップ"):
        assert w not in pane, w


def test_oj6_forward_moved_after_owner_stopped_it():
    # 2026-12-02 オーナー「OJ6F を止める」＝検証中から外し、為替の「検証済みリストへ移したもの」に言葉の理由だけで残す
    d = _list_root()
    _dump(d, R.OJ6_FWD, {"fwd_start": "2026-12-02", "goal": 150, "verdicts": {}, "trades": []})
    assert R.V.retired(R.OJ6_FWD, "OJ6")
    fx = _section(R.build_list_page(root=d), "fx")
    live = fx.split("⏹ 検証済みリストへ移したもの", 1)[0]
    assert "決まりの紙 v6" not in live
    moved = fx.split("⏹ 検証済みリストへ移したもの", 1)[1]
    assert "決まりの紙 v6" in moved and "見込みなしで止めました" in moved
    for private in ("5分足", "OJ6", "OJ7", "/150", "平均", "pips", "MT5"):
        assert private not in moved, private
    found = [f for f in C.check_html(R.build_list_page(root=d)) if not (f[0] == "英字の略語" and "ADX" in f[1])]
    assert not found, found


def test_oj6_forward_listed_under_fx_once_records_exist():
    # 2026-12-01 OJ6F（決まりの紙 v6 の押し目の前向き）＝記録ができたら為替の節に載る。判定の前は回数だけ・記号や分数は出さない
    # （12/02 に止めた＝止める前の載り方を確かめるため、この中だけ止めた行を外す）
    keep = R.V.RETIRED
    R.V.RETIRED = [r for r in keep if r["src"] != R.OJ6_FWD]
    try:
        _oj6_forward_listed()
    finally:
        R.V.RETIRED = keep


def _oj6_forward_listed():
    d = _list_root()
    _dump(d, R.OJ6_FWD, {"fwd_start": "2026-12-02", "goal": 150, "verdicts": {}, "trades": [{"c": "OJ6"}, {"c": "OJ6"}]})
    page = R.build_list_page(root=d)
    fx = _section(page, "fx")
    assert "1回目の押し目（決まりの紙 v6）" in fx and "数えた回数 2回" in fx and "2026-12-02 から" in fx
    assert "為替だけを対象にした前向きの確かめは、いまはありません" not in fx
    card = fx.split("1回目の押し目（決まりの紙 v6）", 1)[1].split('<div class="card">', 1)[0].split("<table", 1)[0]
    for private in ("5分足", "OJ6", "/150", "平均", "pips"):
        assert private not in card, private
    found = [f for f in C.check_html(page) if not (f[0] == "英字の略語" and "ADX" in f[1])]
    assert not found, found
    _dump(d, R.OJ6_FWD, {"fwd_start": "2026-12-02", "goal": 150, "verdicts": {"OJ6": {"status": "stop"}}, "trades": []})
    assert "決まりの紙 v6" not in R.build_list_page(root=d)          # 判定が出たら外す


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
