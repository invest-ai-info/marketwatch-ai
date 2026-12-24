# -*- coding: utf-8 -*-
"""エッジ番付の「🤖 自動化の候補くらべ」（edge_ranking.py）と、検証済みリストの「📚 そのほかの終わった検証」のテスト。2026-12-16 新設

確かめること＝①前向きで数えている腕は、番付（CANDIDATES）か「載せない理由」（NOT_LISTED）のどちらかに必ずある
②過去の平均が0以下・実際の値段で0以下・前向きでストップは番付に残らない ③位の決まり ④あとから「✅」になった研究は自動で入る
⑤前向きの途中の平均を出さない ⑥業者名・J-Quants の結果を出さない ⑦SR1 の金の3形は検証済みリストに ✕ の理由で載る
⑧壊れても成績ページを止めない

実行:  python tests/test_edge_ranking.py     （pytest 不要。pytest でも動く）
"""
import json
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import edge_ranking as E  # noqa: E402
import verified_list as V  # noqa: E402

FILES = ["nikkei-entry-search.json", "nikkei-entry-search2.json", "nikkei-entry-search4.json", "nikkei-entry-search5.json",
         "nikkei-overnight-lab.json", "nikkei-portfolio-lab.json", "calendar-lab.json", "taishaku-lab.json", "nikkei-streak-forward.json",
         "nikkei-nr10-forward.json", "nikkei-nr8-forward.json", "edge-local-records.json"]


def _tmp():
    d = tempfile.mkdtemp()
    for f in FILES:
        shutil.copy(f, d)
    os.makedirs(os.path.join(d, "recheck"))
    shutil.copy(os.path.join("recheck", "records.json"), os.path.join(d, "recheck"))
    return d


def _edit(d, f, fn):
    p = os.path.join(d, f)
    with open(p, encoding="utf-8") as fh:
        x = json.load(fh)
    fn(x)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(x, fh, ensure_ascii=False)


def _by(m, rid):
    return next((r for r in m["rows"] if r["id"] == rid), None)


def test_every_forward_arm_has_a_place():
    """新しい前向きを足したら CANDIDATES か NOT_LISTED に1行（足し忘れをここで止める）"""
    have = {(c["fwd"][0], c["fwd"][1]) for c in E.CANDIDATES if c.get("fwd")}
    for path, _name, _sec in V.SOURCES:
        try:
            with open(path, encoding="utf-8") as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            continue
        if d.get("kind") == "backtest":
            continue
        for cid in d.get("titles", {}):
            if (d.get("verdicts") or {}).get(cid) or V.retired(path, cid) or V.closed(path, cid):
                continue
            assert (path, cid) in have or (path, cid) in E.NOT_LISTED or (path, "*") in E.NOT_LISTED, \
                f"{path} の {cid} が番付（CANDIDATES）にも載せない理由（NOT_LISTED）にも無い"


def test_only_positive_ones_are_listed():
    m = E.model()
    assert len(m["rows"]) >= 10
    for r in m["rows"]:
        assert r.get("ci") or r["past"]["mean"] > 0, r["id"]
        assert not r.get("real") or r["real"]["mean"] > 0, r["id"]
        assert r["fwd"][0] != "stop", r["id"]
    assert {"NR8F-A4", "NR8F-A5"} <= {r["id"] for r in m["out"]}           # 実際の値段でマイナスだった2つ
    assert not any("SR1" in r["id"] for r in m["rows"])                    # 金の朝7時は番付に載せない


def test_rank_rules():
    for r in E.model()["rows"]:
        want = "幕内" if r["fwd"][0] == "pass" and r["gates"] >= 2 else "十両" if r["gates"] >= 2 else "幕下"
        assert r["rank"] == want
    ids = [r["id"] for r in E.model()["rows"]]
    assert len(ids) == len(set(ids))


def test_order_is_monthly_yen():
    """🆕 2026-12-16 並べる順＝100万円からの1か月平均（過去と実際の値段の少ないほう）の多い順・計算できないものは最後"""
    rows = E.model()["rows"]
    ms = [r["month"] for r in rows]
    known = [m for m in ms if m is not None]
    assert known == sorted(known, reverse=True) and ms[:len(known)] == known and len(known) >= 15
    for r in rows:
        if r["money"]:
            assert abs(r["money"]["final"] - 1_000_000 - r["money"]["yen"]) < 1e-6
            assert abs(r["money"]["yen"] / r["money"]["months"] - r["money"]["month"]) < 1e-6
            assert r["month"] == min(x["month"] for x in (r["money"], r["money_real"]) if x)
        else:
            assert r["no_money"], r["id"]                    # 計算できない理由を必ず書く
    by = {r["id"]: r for r in rows}
    # 入れ替えで表から消えた行があっても落ちないように、ある行だけ確かめる
    chk = {"NR5-D": lambda r: r["money_real"] is None,         # 2つの条件を合わせた数字は比べる数字に使わない
           "NR10F-Q2": lambda r: r["past"]["same"], "NR10": lambda r: not r["past"].get("same"),
           "NR6": lambda r: not r["past"]["same"] and r["money"]["n"] < 400,        # 確かめる期間（2025年〜）だけで数える
           "CI": lambda r: r["worst"][0] == "2008" and r["early"] is None,
           "R3-Q3": lambda r: r["past"]["same"],              # 結果を見たあとで選んだ2つ（登録文 R3F）
           "NR10F-Q4": lambda r: r["past"]["lo"] == "2019-01-04" and r["early"][1] < r["month"]}
    assert any(k in by for k in chk)
    for k, f in chk.items():
        assert k not in by or f(by[k]), k


def test_night_rows_use_real_cost_from_2019():
    """🆕 2026-12-16 追記④ 日経を夜に持つ9本＝同じ1つの実際の費用・2019年から・登録後の記録も同じ費用・①は片側 p < 0.05 のときだけ"""
    with open(E.LOCAL, encoding="utf-8") as fh:
        night = json.load(fh)["night"]
    ids = [c["id"] for c in E.CANDIDATES if c["id"] in night["rows"]]
    assert len(ids) == len(night["rows"]) == 9 and 8 < night["cost"] < 16
    for c in E.CANDIDATES:
        if c["id"] in ids:
            p = c["past"](E.ROOT)
            assert p["fee"] == night["cost"] and p["lo"] == "2019-01-04" and len(p["years"]) == 8 and sum(n for n, _m in p["years"].values()) == p["n"]
            assert abs(sum(n * m for n, m in p["years"].values()) / p["n"] - p["mean"]) < 1e-4
    d = _tmp()
    for t, want in ((1.5, False), (1.7, True)):
        _edit(d, "edge-local-records.json", lambda x: x["night"]["rows"]["NR10"].update(t=t))
        r = _by(E.model(d), "NR10")
        assert r["g1"] is want and r["early"] is not None
    _edit(d, "edge-local-records.json", lambda x: x["night"]["rows"]["NR10F-Q4"].update(mean=-0.001))
    assert not _by(E.model(d), "NR10F-Q4")                  # 過去の平均が0以下なら外れる


def test_day_rows_use_real_cost_from_2019():
    """🆕 2026-12-16 追記⑤ 日経を昼に持つ8本＝実際の費用（朝・昼の2つ）・2019年から・NR5 と NR6 は選ぶのに使った年を数えない・0以下なら外れる"""
    with open(E.LOCAL, encoding="utf-8") as fh:
        day = json.load(fh)["day"]
    assert len(day["rows"]) == 8 and set(day["cost"]) == {"朝", "昼"} and all(8 < v < 18 for v in day["cost"].values())
    m = E.model()
    for c in E.CANDIDATES:
        if c["id"] not in day["rows"]:
            continue
        p, pick = c["past"](E.ROOT), c["id"] in ("NR6", "NR5-D", "NR5-N")
        assert p["fee"] in day["cost"].values() and p["lo"] == "2019-01-04" and p["same"] is (not pick), c["id"]
        assert (set(p["years"]) == {"2019", "2020", "2025", "2026"} and 46 < p["mo"] < 48) if pick else (len(p["years"]) == 8 and 94 < p["mo"] < 96), c["id"]
        r = _by(m, c["id"])
        assert bool(r) is (p["mean"] > 0), c["id"]          # いまの記録では、実際の値段のテストは8本ともプラス
        if r:
            assert r["early"][0] == ("2019〜2020年だけなら" if pick else "2024年までだけなら") and abs(r["money"]["months"] - p["mo"]) < 1
        else:
            assert any(x["id"] == c["id"] and "2019年から数え直すと費用後マイナス" in x["why"] for x in m["out"])
    d = _tmp()
    for t, want in ((2.2, False), (2.4, True)):             # NR6 の線は登録のときと同じ片側 p < 0.01
        _edit(d, "edge-local-records.json", lambda x: x["day"]["rows"]["NR6"].update(t=t))
        assert _by(E.model(d), "NR6")["g1"] is want


def test_moves_by_itself():
    d = _tmp()
    # 前向きで ✅ → 幕内／前向きでストップ → 外れる／実際の値段でマイナス → 外れる／数え直しの記録が無い → ② が「まだ」
    _edit(d, "nikkei-streak-forward.json", lambda x: x["verdicts"].update(S={"status": "plus"}))
    _edit(d, "nikkei-nr10-forward.json", lambda x: x["verdicts"].update(Q2={"status": "stop"}))
    _edit(d, "edge-local-records.json", lambda x: x["real"]["NR8F-A1"].update(mean=-3.0))
    m = E.model(d)
    assert _by(m, "NR6")["rank"] == "幕内"
    assert not _by(m, "NR10F-Q2") and not _by(m, "NR8F-A1")
    assert {"NR10F-Q2", "NR8F-A1"} <= {r["id"] for r in m["out"]}
    _edit(d, "recheck/records.json", lambda x: x.pop("NR6-Q1"))
    assert _by(E.model(d), "NR6")["g2"] is False


def test_method_rows_use_real_prices():
    """🆕 2026-12-16 毎日の新しい方法も、実際の値段のテスト（単位 R）があれば③と比べる数字に入れ、マイナスなら番付から外す"""
    d = _tmp()
    for f in ("method-lab-registry.json", "method-lab.json"):
        shutil.copy(f, d)
    mid = next(m["id"] for m in E._load("method-lab-registry.json", d)["methods"] if m["status"] == "tracking")
    rec = {"n": 150, "win": 0.5, "mean": 0.01, "t": 0.2, "unit": "R", "period": "2025-01-06〜2026-11-30", "date": "2026-12-16", "audit": "x", "note": "", "pct": 0.02}
    _edit(d, "edge-local-records.json", lambda x: x["real"].update({mid: rec}))
    r = _by(E.model(d), mid)
    assert r["g3"] is True and r["gates"] == 2 and r["money_real"]["n"] == 150 and r["month"] == min(r["money"]["month"], r["money_real"]["month"])
    assert abs(r["money_real"]["yen"] - 150 * 0.01 * 10_000) < 1e-6
    _edit(d, "edge-local-records.json", lambda x: x["real"][mid].update(mean=-0.05))
    m = E.model(d)
    assert not _by(m, mid) and any(r["id"] == mid and "損切り幅の" in r["why"] for r in m["out"])


def test_new_plus_enters_automatically():
    real = V.collect
    row = {"src": "x", "sec": "ZZ1", "id": "Q1", "title": "あたらしい研究", "goal": None, "unit": "pct", "n": 500,
           "v": {"status": "plus", "decided_on": "2027-01-01", "n": 500, "mean": 0.002, "lo": 0.001, "hi": 0.003}}
    V.collect = lambda *a, **k: (real()[0], real()[1] + [row], real()[2])
    try:
        r = _by(E.model(), "ZZ1-Q1")
    finally:
        V.collect = real
    assert r and r["g1"] and not r["g2"] and abs(r["past"]["mean"] - 0.2) < 1e-9
    assert len([x for x in E.model()["rows"] if x["id"] in ("NR10-Q1", "NR6-Q1")]) == 0     # すでにある2つは二重に入らない


def test_page_text():
    h = E.build_section()
    for w in ("自動化の候補くらべ", "数え直し", "実際の値段", "前向き", "売買のおすすめではなく", "過去に弱かった場面",
              "投資助言・代理業の登録もしていません", "実際のお金は使っていない", "1か月平均", "100万円がいくらになった計算か", "増えたぶんは次に回さない",
              "良さの順でも、おすすめの順でもありません", "費用の見込み", "本物の値段で測った費用", "2024年までだけなら", "年ごとの記録なし", "（過去の計算）", "本は、たくさん試した中から良いものを選んだ",
              "投資は自己責任", "デモ口座", "約束するものではありません", "落ち込み", "良く見えすぎ", "いちばん悪かった"):
        assert w in h, w
    for ng in ("BigBoss", "J-Quants", "合格", "エッジ確定", "必ず", "勝てる", "None", "nan"):
        assert ng.lower() not in h.replace("その前に必ずデモ口座", "").lower(), ng
    with open(E.LOCAL, encoding="utf-8") as fh:
        assert not re.search(r"bigboss|j-quants|口座番号", fh.read(), re.I)
    # 前向きの途中は回数だけ（％や円の平均を書かない）
    for r in E.model()["rows"]:
        if r["fwd"][0] == "run":
            assert re.match(r"^\d+(回|か月)(（.*）)?$", r["fwd"][1]), r["fwd"]


def test_page_never_breaks():
    real = E.model
    E.model = lambda *a, **k: 1 / 0
    try:
        assert E.build_section() == ""
    finally:
        E.model = real
    import generate_track_record_page as G
    tab = G.build_banzuke_section({"hypotheses": []})
    assert "自動化の候補くらべ" in tab and tab.count("<div") == tab.count("</div>")
    full = G.build_banzuke_section({"hypotheses": [{"id": "a", "label": "a", "status": "tracking", "filter": {}, "forward": {"n": 1}}]})
    assert full.count("<div") == full.count("</div>") and "サイトのシグナルの条件" in full


def test_sr1_gold_is_in_verified_list():
    stop, plus, _w = V.collect()
    g = {r["id"]: r for r in stop if r["sec"] == "SR1"}
    for cid in ("G1", "G2", "G5"):
        assert cid in g and "数え直すと残らない" in g[cid]["v"]["reason"] and "✅ 確かめる期間も" not in g[cid]["v"]["reason"]
    assert not any(r["sec"] == "SR1" for r in plus)
    with open(E.LOCAL, encoding="utf-8") as fh:
        real = json.load(fh)["real"]
    for cid in ("G1", "G2", "G5"):                       # 理由の文の数字と記録が同じ
        x = real[f"SR1-{cid}"]
        assert f"本物のティック {x['n']}回 {x['mean']:+.3f}％・t {x['t']:.2f}" in g[cid]["v"]["reason"] and x["p"] >= x["line"]


def test_old_results_table():
    ids = [r[0] for r in V.OLD_RESULTS]
    assert len(ids) == len(set(ids)) >= 30
    for r in V.OLD_RESULTS:
        assert len(r) == 5 and re.match(r"^2026-\d\d-\d\d$", r[2]) and r[1] and r[4] and "|" not in "".join(r), r
        assert not re.match(r"^(F1|J9|J47|J50|J52|JM1|NS1)\b", r[0]), r          # J-Quants で数えた研究は載せない
    stop, plus, watching = V.collect()
    md = V.render(stop, plus, watching)
    assert "## 📚 そのほかの終わった検証" in md and "自動化の候補くらべ" in md



def test_every_finished_study_is_listed():
    """🆕 2026-12-24 数え終わった検証は全部リストに載る。日本株の有料データの分は名前だけ（結果の言葉を書かない）"""
    with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "RESEARCH_LABS.md"), encoding="utf-8") as fh:
        assert V.unlisted_studies(fh.read()) == []
    row = "| **ZZ9 新しい検証**（手元） | **2026-12-24 に run 済み＝✕** | 決まり |"
    assert V.unlisted_studies(row) == ["ZZ9"] and V.unlisted_studies(row, 'x = "ZZ9"') == []
    assert V.unlisted_studies(row.replace("run 済み＝✕", "登録")) == []
    for r in V.PRIVATE_DONE:
        assert len(r) == 2 and not re.search(r"[✅✕△％%|]", "".join(r)), r


def test_percent_verdicts_are_shown_as_fractions():
    """🆕 2026-12-18 NR13・NR13F の判定は ％ の数で書かれている＝検証済みリストと番付では 1/100 にそろえる（100倍で出ていた）"""
    v = V._as_fraction({"mean": 0.179, "lo": 0.025, "hi": 0.334, "n": 126})
    assert abs(v["mean"] - 0.00179) < 1e-12 and v["n"] == 126
    _stop, plus, _w = V.collect([("nikkei-oc-lab.json", "NR13", "NR13")])
    for x in plus:
        assert abs(x["v"]["mean"]) < 0.05, x["v"]                 # 1回 +0.18％ ＝ 割合 0.0018
    rows = [r for r in E.model()["rows"] if r["id"] == "NR13-NR13-5"]
    if rows:
        assert rows[0]["past"]["mean"] < 1 and rows[0]["fwd"][0] in ("run", "pass", "stop")   # ％ 表示で 0.18・前向き NR13F とつながる



def test_watch_rows_cover_every_active_arm_not_in_the_ranking():
    """2026-12-18 オーナー「残りの八本も表示してください」＝終了していない前向きは、番付か「番付に入らない検証中」のどちらかに必ず出る"""
    import growth_yardstick as G
    shown = {(c["fwd"][0], c["fwd"][1]) for c in E.CANDIDATES if c.get("fwd")} | {(f, a) for f, a, _g in E.PLUS_FWD.values()}
    watch = {(r["file"], r["arm"]) for r in E.watch_rows()}
    for p in G.pool("."):
        key = (p["file"], p["arm"])
        assert key in shown or key in watch, key
    assert not (shown & watch)
    for r in E.watch_rows():
        assert r["kind"] in E.WATCH_WHY and r["why"] and r["name"]
        assert isinstance(r["n"], int)


def test_section_shows_the_watching_table_with_counts_only():
    html = E.build_section()
    assert 'id="auto-watching"' in html and "番付に入らない検証中" in html
    part = html.split('id="auto-watching"', 1)[1].split("🛡", 1)[0]
    for r in E.watch_rows():
        assert r["name"] in html or E._e(r["name"]) in html
    # 「日経平均」は指数の名前（SW2F の腕の名前に入る・2026-12-18）＝途中の平均の数字ではない
    assert "平均" not in part.replace("途中の平均は出さず", "").replace("日経平均", "")

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    bad = 0
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            try:
                f()
                print("OK ", k)
            except Exception as e:  # noqa: BLE001
                bad += 1
                print("NG ", k, type(e).__name__, str(e)[:300])
    sys.exit(1 if bad else 0)
