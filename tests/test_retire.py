# -*- coding: utf-8 -*-
"""見込みなしで止める決まり（2026-10-07 オーナー「検証中リストは増えすぎても見づらくなるので、見込みがないと思ったら
検証済みリストに移動させてください」）のテスト。決まり＝PILLAR_PREREG.md「見込みなしで止める決まり」。

確かめること＝①事前登録と定数の一致 ②仮説の見込みなし（効きが小さすぎる／時間がかかりすぎる）と、止めないもの
③トラッカーの集計で ⏹（retired）になり戻らない・逆向きの登録はしない・反証に止めた日が残る
④前向きの腕の RETIRED（本当の判定が優先・検証済みリストの「⏹ ストップ」）⑤検証中リスト・研究の地図から外れ、
公開ページの「検証済みリストへ移したもの」に理由が載る（やさしい日本語・番号を出さない）。

実行:  python tests/test_retire.py     （pytest 不要。pytest でも動く）
"""
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import check_plain_japanese as C  # noqa: E402
import research_map as R  # noqa: E402
import signal_lab_tracker as T  # noqa: E402
import verified_list as V  # noqa: E402
from test_tracker_focus import _days, _run, _sig  # noqa: E402


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## 見込みなしで止める決まり（検証中リストの整理）" in text
    assert (T.RETIRE_MIN_N, T.RETIRE_EFFECT_R, T.RETIRE_MIN_DAYS, T.RETIRE_MAX_DAYS) == (300, 0.10, 60, 730)
    assert "**300回以上**なのに" in text and "**良い側の端でも 0.10R に届かない**" in text
    assert "**60日以上**たち" in text and "**2年（730日）より長く**" in text
    assert "**根拠にその前向き自身の途中の数字は使わない**" in text
    for r in V.RETIRED:                                    # 止めた腕は、どれも登録の文に名前がある
        sec = {"F2": "J4F F2", "F4": "J4F F4", "F6": "J4G F6",
               "ME": "ME を終了した（2026-12-22・オーナー「終了にして移す」）",   # 記録は0回
               "OJ6": "OJ6F を止めた（2026-12-02 午後・オーナー「OJ6F を止める」）",   # 2026-12-02 為替の前向きを止めた
               # 2026-12-15 研究の入れ替え（新しい研究を1つ足したら古い研究を1つ終える）で終了した2つ
               "CF1": "前向きの観察（一目均衡表の三役 × ボリンジャー下限 × 追いかける損切り・2026-09-28〜）",
               "F7": "J4F の形7（9:15 に寄りから +2％ 以上の上位を 9:15 で買い、9:30 で手仕舞う・2026-10-06〜）",
               # 2026-12-15 午後 NTR1・WR1・DC1F の登録の分
               "F3": "J4F の形3（9:15 に寄りから +2％ 以上の上位を 9:15 で買い、大引けで手仕舞う・2026-09-29〜）",
               "F1": "J42F（過去12か月で一番上げた10銘柄は翌月弱いか・月1回・2026-10〜）",
               "A": "J10F の腕A（高値更新の翌朝・窓 +1％ 以上・よく売買される約400銘柄・2026-10-07〜）",
               # 2026-12-15 夜 WR1F の登録の分（J25F の3つの腕）
               "X5": "J25F（相場全体が安く寄った朝に −5・−8・−10％ の指値で拾い 9:30 に売る・2026-10-08〜）",
               "X8": "J25F（相場全体が安く寄った朝に −5・−8・−10％ の指値で拾い 9:30 に売る・2026-10-08〜）",
               "X10": "J25F（相場全体が安く寄った朝に −5・−8・−10％ の指値で拾い 9:30 に売る・2026-10-08〜）",
               # 2026-12-15 夜(2) IR1 の登録の分（J31F の4つの腕）
               "B0": "J31F（目印 B・C の付いた株を寄り成行で売り、引け成行で買い戻す・2026-10-09〜）",
               "B10": "J31F（目印 B・C の付いた株を寄り成行で売り、引け成行で買い戻す・2026-10-09〜）",
               "C0": "J31F（目印 B・C の付いた株を寄り成行で売り、引け成行で買い戻す・2026-10-09〜）",
               "C10": "J31F（目印 B・C の付いた株を寄り成行で売り、引け成行で買い戻す・2026-10-09〜）"}.get(r["id"])
        if r["src"] == "prevgap-forward.json":                   # 2026-12-15 夜(3) SR1 の登録の分（J17F の2つの目印・id が J10F と重なる）
            sec = "J17F（「寄りで買わない」目印＝その銘柄だけ +1％ 以上高く寄った株・前の日 +5％ 以上との重なりは 9:30 までに戻されるか・2026-10-08〜）"
        if r["src"] == "tvsurge-forward.json":                   # 2026-12-16 CIF の登録の分（J26F の2つの目印）
            sec = "J26F（目印C＝前の日の売買代金が20営業日平均の5倍以上の株は 9:30 までに下げやすいか・2026-10-08〜）"
        if r["src"] == "highs-entry-forward.json":               # 2026-12-16 夜(3) WBF の登録の分（100万円の物差し）
            sec = {"T1F": "J49F の T1F（上場来高値の罠の目印・急騰の重なり3つ以上・2026-10-28〜）",
                   # 2026-12-17 NR13F の登録の分
                   "T3F": "J49F の T3F（上場来高値の罠の目印・5本以内に終値が記録の日の −10％以下になった・2026-10-08〜）"}[r["id"]]
        # 2026-12-18 夜 NR14・NR15・R12・R13 の登録の分（100万円の物差しで小さい順に4つ）
        sec = {("carry-index-forward.json", "M"): "CIF の M（金利の高い通貨〔円売りの買い4ペア〕と株価指数6つを半分ずつ持ち、月に1回だけ入れ替える・2026-12-31 の終値〜）",   # 2026-12-19 LN4F の登録の分
               ("rebalance-forward.json", "Q1"): "R12F 月末の年金のリバランスの逆（Q1＝その月に S&P500 が米国債より勝っていたら月末の4取引日前に売り、負けていたら買い、月の最後の取引日に出る・2026-12〜）",   # 2026-12-19 LN3F の登録の分
               ("weekly-reversal-forward.json", "F1"): "WR1F（同じ業種の中でその週にいちばん上げた株は、次の1週間に全銘柄の平均より弱いか・2026-12-18〜）",   # 2026-12-19 NYNF の登録の分
               ("highs-shape-forward.json", "F2"): "J48F の F2（上場来高値の急騰型 − ふつうの形：60取引日の間のいちばん深い下げの中央値・2026-10-08〜）",
               ("gap-forward.json", "A"): "J13F の腕A（高く寄った〔窓 +1％ 以上〕株は 9:30 までに戻されるか・ふつうの朝との差・2026-10-07〜）",
               ("calendar-forward.json", "Q1"): "R3F の Q1（米国の月末月初＝S&P500 を月の最後の日から翌月の3日目まで・CFD の費用・2026-10-06〜）",
               ("nikkei-nr9-forward.json", "A3"): "NR9F の A3（日経225 の朝の窓〔前の日の 15:15→9:00〕と逆の向きに、毎日 14:59 の引けで入り次の日の 9:00 に出る・2026-12-14〜）",   # SW2F の登録の分
               ("nikkei-nr9-forward.json", "A4"): "NR9F の A4（日経225 のその日の動き〔9:00→14:59〕が 0.5％超下げた日だけ、14:59 の引けで買い次の日の 10:00 に売る・2026-12-14〜）",   # R12F の登録の分
               ("nikkei-nr9-forward.json", "A5"): "NR9F の A5（日経225 のその日の動き〔9:00→14:59〕が 1.0％超なら、逆向きに 14:59 の引けで入り次の日の 10:00 に出る・2026-12-14〜）",
               }.get((r["src"], r["id"]), sec)
        if r["src"] == "lunch-gap-forward.json" and r["id"] == "F1":   # 2026-12-17 NR13 の登録の分（100万円の物差し）
            sec = "R10F の F1（昼休みの窓が 0.20％以上の日に、窓と同じ向きに後場〔12:30→大引け〕を持つ・2026-10-09〜）"
        if r["src"] == "nikkei-nr8-forward.json":                # 2026-12-16 夜 WB1 の登録の分（100万円の物差し）
            sec = {"A5": "NR8F の A5（日経225 が1,000円の区切りを越えたら、その向きに入る・利確1％・損切り0.5％・2026-12-14〜）",
                   "A4": "NR8F の A4（日経225 が12:30 に前日比1％超動いていたら、その向きに入る・利確・損切り0.25％・2026-12-14〜）",
                   # 2026-12-17 J54 の登録の分（同じ日の IC1 の分で R10F の F2 が先に終わったので、その次）
                   "A3": "NR8F の A3（日経225 の 9:00 の始値が500円の区切りの近くなら、区切りから離れる向きに15時まで持つ・損切り0.5％・2026-12-14〜）",
                   # 2026-12-17 IC2 の登録の分
                   "A2": "NR8F の A2（週の最後の東証の日の 14:00 に買い・15時まで持つ・2026-12-14〜）"}[r["id"]]
        assert f"**{sec}**" in text, sec


def _fwd(n, lo, hi, avg=0.0):
    return {"n": n, "avgR": avg, "rci_lo": lo, "rci_hi": hi}


def test_futility_rules_and_what_is_not_stopped():
    g = {"kind": "gate", "registered_at": "2026-06-25"}
    e = {"kind": "edge", "registered_at": "2026-06-25"}
    today = "2026-10-07"
    assert T.futility(g, _fwd(400, -0.08, 0.12), today) == "small"           # 良い側の端（下）でも −0.10R に届かない
    assert T.futility(g, _fwd(400, -0.12, 0.08), today) is None
    assert T.futility(g, _fwd(299, -0.05, 0.20), today) is None              # 300回未満は「小さすぎる」で止めない
    assert T.futility(e, _fwd(500, -0.10, 0.09), today) == "small"
    assert T.futility(e, _fwd(500, -0.05, 0.11), today) is None
    assert T.futility(e, _fwd(3000, 0.01, 0.09), today) is None              # 期待した向きにはっきり＝昇格の判定に任せる
    assert T.futility(g, _fwd(3000, -0.09, -0.01), today) is None
    assert T.futility(dict(g, promote_strikes=1), _fwd(400, -0.08, 0.12), today) is None
    assert T.futility(dict(g, pair="x"), _fwd(400, -0.08, 0.12), today) is None
    # 時間：104日で6回＝80回まで (80−6)×104÷6≒1283日 → 止める。60日未満はまだ速さが分からない
    assert T.futility(dict(e, registered_at="2026-06-25"), _fwd(6, -1, 1.4), today) == "slow"
    assert T.futility(dict(e, registered_at="2026-08-15"), _fwd(0, 0, 0), today) is None
    assert T.futility(dict(e, registered_at="2026-08-08"), _fwd(0, 0, 0), today) == "slow"
    assert T.futility(dict(e, registered_at="2026-07-19"), _fwd(1, 1.333, 1.333), today) == "slow"   # 1回だけの幅は当てにしない
    assert T.futility(dict(e, registered_at="2026-06-25"), _fwd(60, -0.3, 0.4), today) is None       # 80回まで約1か月
    ho = dict(e, registered_at="2026-06-25", holdout_pass=True)              # ホールドアウト合格は30回で判定
    assert T.futility(ho, _fwd(12, -0.5, 0.6), today) is None and T.futility(ho, _fwd(3, -0.5, 0.6), today) == "slow"   # (30−3)×104÷3≒936日


def test_tracker_update_retires_once_and_keeps_it():
    days = _days(400, start="2025-07-01")
    data = [_sig(d, "x_small", outcome="tp1" if (i + 1) * 177 // 400 > i * 177 // 400 else "sl")
            for i, d in enumerate(days)]                                     # 平均 +0.03R・幅 ±0.11R ほど
    data += [_sig(d, "x_rare") for d in ("2026-07-01", "2026-08-01")]         # 2回だけ
    hyps = [{"id": "g_small", "label": "小さすぎる(回避)", "kind": "gate", "filter": {"signal": "x_small"},
             "registered_at": "2025-06-30"},
            {"id": "e_rare", "label": "まれ", "kind": "edge", "filter": {"signal": "x_rare"}, "registered_at": "2026-06-01"},
            {"id": "e_new", "label": "新しい", "kind": "edge", "filter": {"signal": "x_rare"}, "registered_at": "2026-09-01"}]
    out = {h["id"]: h for h in _run(hyps, data, today="2026-09-26")}
    s = out["g_small"]
    assert s["status"] == "retired" and s["retired_at"] == "2026-09-26" and s["retire_reason"] == "small", s["forward"]
    assert -0.10 < s["forward"]["rci_lo"] < 0 < s["forward"]["rci_hi"]
    assert out["e_rare"]["status"] == "retired" and out["e_rare"]["retire_reason"] == "slow"
    assert out["e_new"]["status"] == "tracking"                                # 登録から60日未満
    assert not any(h["id"].endswith("__flip") for h in out.values())          # 逆向きの登録はしない
    more = data + [_sig(d, "x_small") for d in _days(200, start="2026-09-27")]   # そのあと勝ち続けても戻さない
    again = {h["id"]: h for h in _run(list(out.values()), more, today="2027-04-20")}
    assert again["g_small"]["status"] == "retired" and again["g_small"]["retired_at"] == "2026-09-26"


def test_rejection_keeps_the_day():
    data = [_sig(d, "bb_lower_touch", outcome="tp1" if i % 4 else "sl") for i, d in enumerate(_days(90, start="2026-06-26"))]
    out = {h["id"]: h for h in _run([{"id": "g1", "label": "BB(回避)", "kind": "gate", "filter": {"signal": "bb_lower_touch"},
                                      "registered_at": "2026-06-25"}], data)}
    assert out["g1"]["status"] == "rejected" and out["g1"]["rejected_at"] == "2026-09-26"


def test_table_and_state_words_know_retired():
    assert "⏹見込みなし" in T.STATE_WORDS
    assert T.state_cell("⏹見込みなし").count("white-space:nowrap") == 1


def _dump(d, name, obj):
    with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False)


def _root():
    d = tempfile.mkdtemp()
    titles = {f"F{i}": f"形{i}" for i in range(1, 8)}
    _dump(d, R.YORI_FWD, {"fwd_start": "2026-09-29", "goal": 1000, "titles": titles, "verdicts": {},
                          "trades": [{"c": c} for c in ("F1", "F1", "F2", "F3", "F6")]})
    _dump(d, R.GAP_FWD, {"fwd_start": "2026-10-07", "goal_days": 250, "titles": {"B": "b"}, "verdicts": {},
                         "marker_titles": {"A": "a"}, "marker_verdicts": {}, "summary": {"days": 3}, "progress": {"A": 5, "B": 2}})
    hyps = [{"id": "zz_small", "kind": "gate", "filter": {"group": "metal"}, "status": "retired", "retire_reason": "small",
             "retired_at": "2026-10-08", "registered_at": "2026-06-17", "forward": {"n": 484, "avgR": 0.06, "rci_lo": -0.07, "rci_hi": 0.2}},
            {"id": "zz_rej", "kind": "gate", "filter": {"direction": "long"}, "status": "rejected",
             "registered_at": "2026-06-20", "forward": {"n": 900, "avgR": 0.1, "rci_lo": 0.02, "rci_hi": 0.2}},
            {"id": "zz_rej__flip", "kind": "edge", "filter": {"direction": "long", "fired_from": "2026-09-27"}, "status": "tracking",
             "flipped_from": "zz_rej", "flip_evidence": {"window": "2026-06-20〜2026-09-26"}, "registered_at": "2026-09-27",
             "forward": {"n": 10}},
            {"id": "zz_live", "kind": "edge", "filter": {"group": "metal", "direction": "long"}, "status": "tracking",
             "registered_at": "2026-09-01", "forward": {"n": 3}}]
    _dump(d, R.TRACKER_FILE, {"updated_at": "2026-10-08", "hypotheses": hyps})
    return d


def test_retired_arms_leave_the_lists():
    d = _root()
    m = R.collect(d)
    st = {r["name"]: r for r in R.collect_studies(d, m)["verify"]}
    yori = st["前の日に出来高が急に増えた日本株の、次の日の寄り付き"]["progress"]
    assert "形1 2回" in yori and "形3" not in yori and "形5 0回" in yori and "形7" not in yori   # 🔁 2026-12-15 形7・形3 は研究の入れ替えで終了
    assert "形2" not in yori and "形4" not in yori and "形6" not in yori and "止めた形 5つ" in yori
    gap = st["前の日の終わりの値段から離れて始まった日本株の、9時30分までの値動き"]["what"]
    assert "1パーセント以上高く始まった" not in gap and "安く始まった銘柄をその値段で買う" in gap   # 腕B は J28 のあと取り消した・🔁 2026-12-18 腕A（目印）は研究の入れ替えで終了
    ids = [r["id"] for th in m["themes"] for r in th["rows"]]
    assert "zz_small" not in ids and "zz_live" in ids                       # ⏹ は仮説の表から外れる
    ended = {r["name"]: r for r in m["ended"]}
    small = ended[T.plain_name({"group": "metal"})]
    assert small["ended"] == "2026-10-08" and "見込みなしで止めました" in small["why"]
    assert ended[T.plain_name({"direction": "long"})]["ended"] == "2026-09-26"   # 古い反証は逆向きの登録の日から


def test_list_page_shows_what_moved_in_plain_words():
    d = _root()
    page = R.build_list_page(root=d)
    jp = page.split('<h2 id="jp">', 1)[1].split("<h2 ", 1)[0]
    com = page.split('<h2 id="commodity">', 1)[1].split("<h2 ", 1)[0]
    assert "⏹ 検証済みリストへ移したもの：24件" in jp and all(r["name"] in jp for r in V.RETIRED if r["cat"] == "jp")
    fx = page.split('<h2 id="fx">', 1)[1].split("<h2 ", 1)[0]                 # 2026-12-02 為替の前向き（OJ6F）を止めた
    assert "⏹ 検証済みリストへ移したもの：1件" in fx and all(r["name"] in fx for r in V.RETIRED if r["cat"] == "fx")
    assert "⏹ 検証済みリストへ移したもの：1件" in com and "損切りの幅の1割に届かない" in com
    found = [f for f in C.check_html(page) if not (f[0] == "英字の略語" and "ADX" in f[1])]
    assert not found, found
    for code in ("J4F", "J4G", "J13F", "J19", "F2", "0.10R"):                 # 番号・記号は出さない
        assert code not in page, code
    for r in V.RETIRED:                                                     # 名前と理由はやさしい日本語
        assert not C.check_text(r["name"] + "。" + r["reason"], [], "x") if hasattr(C, "check_text") else True


def test_verified_list_shows_retired_arms_and_tracker_endings():
    d = _root()
    path = os.path.join(d, R.YORI_FWD)
    stop, plus, watching = V.collect([(path, "J4F", "J4F")])
    assert sorted(r["id"] for r in stop) == ["F2", "F3", "F4", "F6", "F7"] and len(watching) == 2   # 🔁 2026-12-15 形7・形3 は研究の入れ替えで終了
    v = {r["id"]: r["v"] for r in stop}["F2"]
    assert v["decided_on"] == "2026-10-07" and v["n"] == 4 and v["mean"] is None and "見込みなし" in v["reason"]
    data = json.load(open(path, encoding="utf-8"))                          # 本当の判定が出たら、そちらを優先
    data["verdicts"] = {"F2": {"status": "plus", "decided_on": "2031-01-05", "n": 1000, "mean": 0.002, "lo": 0.001, "hi": 0.003}}
    _dump(d, R.YORI_FWD, data)
    stop2, plus2, _ = V.collect([(path, "J4F", "J4F")])
    assert [r["id"] for r in plus2] == ["F2"] and "F2" not in [r["id"] for r in stop2]
    gstop, _, gw = V.collect([(os.path.join(d, R.GAP_FWD), "J13F", "J13F")])
    assert not gstop and [r["id"] for r in gw] == ["B"]                     # 腕B は J28 のあと検証中に戻した
    marks = V.collect_markers([(os.path.join(d, R.GAP_FWD), "J13F", "J13F")])
    assert [r["id"] for r in marks] == ["A"] and marks[0]["v"]["status"] == "stop"   # 🔁 2026-12-18 目印の腕Aは研究の入れ替えで終了
    rows = V.collect_tracker(os.path.join(d, R.TRACKER_FILE))
    assert [r["id"] for r in rows] == ["zz_small", "zz_rej"]
    assert rows[1]["on"] == "2026-09-26" and "zz_rej__flip" in rows[1]["why"]
    md = V.render(stop, plus, watching, now="x", tracker=rows)
    assert "## 🧪 シグナルの条件（仮説）の採点で終わったもの" in md and "⏹ 見込みなし" in md and "⛔ 反証" in md
    assert "見込みなしで途中で止めた" in md and "J4F-F2" in md


def test_retired_registry_is_consistent():
    srcs = {s[0] for s in V.SOURCES} | {s[0] for s in V.MARKER_SOURCES}
    for r in V.RETIRED:
        assert r["src"] in srcs and r["cat"] in {k for k, *_ in R.MARKETS} and r["on"] and r["evidence"]
        assert isinstance(r["n"], int) and r["name"] and r["reason"]
        for w in ("J1", "J2", "F1", "→", "×", "R"):
            assert w not in r["name"] + r["reason"], (r["id"], w)
        if os.path.exists(r["src"]):                                         # いまの記録にその腕がある
            data = json.load(open(r["src"], encoding="utf-8"))
            names = {**(data.get("titles") or {}), **(data.get("marker_titles") or {})}
            assert not names or r["id"] in names          # 🆕 2026-12-15 titles の無い記録（combo-forward）は RETIRED の行だけで載る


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
