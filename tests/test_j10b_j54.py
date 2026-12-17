# -*- coding: utf-8 -*-
"""J54 朝 9:30 までの売買代金の多さ → 引けまで上げ続けるか・前日比プラスで引けるか（j10b_records.py）のテスト。2026-12-17 新設。

値はすべて作り物（ネットワークに出ない・ファイルを書かない）。確かめること＝①事前登録と定数の一致 ②朝の多さの比（千円→円）
③あとから足す early は slot で当て、上書きしない ④値動きは今の欄から出す（9:30→大引け・前日比プラス・上げ続けた）
⑤12/18 より前と、引けの無い記録は数えない ⑥同じ朝の組の作り方（3分の1・朝に上げた株の半分・6未満／4未満の朝は比べない）
⑦1000件に届くまで判定しない・届いたら1回だけで変えない ⑧多い組が強いときに「上げやすい」、弱いときに「逆向き」になる。

実行:  python tests/test_j10b_j54.py     （pytest 不要。pytest でも動く）
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import j10b_records as B  # noqa: E402


def _rec(date, slot, early, gap_open=0.0, r930=0.0, r_close=0.0):
    r = {"date": date, "slot": slot, "gap857": gap_open, "gap_open": gap_open, "r930": r930,
         "away_up": None, "away_down": None, "r_close": r_close}
    if early is not None:
        r["early_tv"] = early
    return r


def _state(recs):
    return {"registered": "J10b", "start": B.START, "goal_days": B.GOAL_DAYS, "records": recs, "verdict": None}


def test_constants_match_prereg():
    txt = open("PILLAR_PREREG.md", encoding="utf-8").read()
    sec = txt[txt.index("## J54 "):]
    assert B.J54_START == "2026-12-18" and "2026-12-18 の朝から" in sec
    assert B.J54_GOAL == 1000 and "1000件に届いた日" in sec
    assert B.J54_MIN_DAY == 6 and "6未満の日は比べない" in sec
    assert B.J54_MIN_UP == 4 and "4未満の朝は比べない" in sec
    assert abs(B.J54_LEVEL - (1 - 0.05 / 3)) < 1e-12 and "98.33％の幅" in sec
    assert [b[0] for b in B.J54_BANDS] == ["0.1倍未満", "0.1〜0.25倍", "0.25〜0.5倍", "0.5〜1倍", "1倍以上"]
    assert "0.1未満／0.1〜0.25／0.25〜0.5／0.5〜1／1以上" in sec


def test_early_ratio_thousand_yen():
    assert abs(B.early_ratio(6430758, 7386271290) - 6430758 * 1000 / 7386271290) < 1e-12
    assert B.early_ratio(0, 1e9) is None and B.early_ratio(100, None) is None and B.early_ratio(100, 0) is None


def test_make_record_keeps_only_ratio():
    r = B.make_record("2026-12-18", 1000, 1010, 1005, 1020, slot=3, early_tv=B.early_ratio(500000, 1e9))
    assert r["early_tv"] == 0.5 and r["slot"] == 3
    assert not any(k in r for k in ("prev", "open", "close", "code", "name", "tv930"))
    r2 = B.make_record("2026-12-18", 1000, 1010, 1005, 1020)
    assert "early_tv" not in r2


def test_set_early_by_slot_no_overwrite():
    st = _state([_rec("2026-12-18", 1, None), _rec("2026-12-18", 2, None)])
    r = B.set_early(st, "2026-12-18", 2, 250000, 1e9)
    assert r["early_tv"] == 0.25 and "early_tv" not in st["records"][0]
    for bad in (lambda: B.set_early(st, "2026-12-18", 2, 1, 1e9),       # 上書きしない
                lambda: B.set_early(st, "2026-12-18", 9, 1, 1e9),       # 無い番号
                lambda: B.set_early(st, "2026-12-18", 1, 0, 1e9)):      # 0 の売買代金
        try:
            bad()
            raise AssertionError("止まらなかった")
        except SystemExit:
            pass


def test_values_from_existing_fields():
    r = _rec("2026-12-18", 1, 0.3, gap_open=0.02, r930=0.01, r_close=0.03)
    rest, plus, cont = B.j54_values(r)
    assert abs(rest - (1.03 / 1.01 - 1)) < 1e-12 and plus == 1.0 and cont == 1.0
    r = _rec("2026-12-18", 1, 0.3, gap_open=-0.03, r930=0.02, r_close=0.01)   # 寄りから上げても前日比はマイナス
    rest, plus, cont = B.j54_values(r)
    assert plus == 0.0 and rest < 0 and cont == 0.0
    r = _rec("2026-12-18", 1, 0.3)
    r.pop("r_close")
    assert B.j54_values(r) is None


def test_records_start_and_close_required():
    recs = [_rec("2026-12-17", 1, 0.5), _rec("2026-12-18", 1, 0.5), _rec("2026-12-18", 2, None)]
    no_close = _rec("2026-12-18", 3, 0.5)
    no_close.pop("r_close")
    st = _state(recs + [no_close])
    got = B.j54_records(st)
    assert len(got) == 1 and got[0]["date"] == "2026-12-18" and got[0]["slot"] == 1


def test_groups():
    rs = [_rec("2026-12-18", i, i / 10, r930=(0.01 if i % 2 else -0.01)) for i in range(1, 10)]
    a, b = B.j54_groups(rs, 1)
    assert [r["slot"] for r in a] == [7, 8, 9] and [r["slot"] for r in b] == [1, 2, 3]
    assert B.j54_groups(rs[:5], 1) is None                       # 6未満の朝
    a, b = B.j54_groups(rs, 3)                                   # 朝に上げた株＝1,3,5,7,9 → 真ん中の5は入れない
    assert [r["slot"] for r in a] == [7, 9] and [r["slot"] for r in b] == [1, 3]
    few = [_rec("2026-12-18", i, i / 10, r930=(0.01 if i <= 3 else -0.01)) for i in range(1, 10)]
    assert B.j54_groups(few, 3) is None                          # 朝に上げた株が4未満


def _days(n_days, per_day, strong=True):
    recs = []
    for d in range(n_days):
        date = f"2027-{1 + d // 28:02d}-{1 + d % 28:02d}"
        for i in range(per_day):
            early = (i + 1) / per_day
            edge = (0.01 if strong else -0.01) * (1 if i >= per_day * 2 // 3 else 0)
            r930 = 0.005
            rest = edge + (0.001 if d % 2 else -0.001)
            recs.append(_rec(date, i + 1, early, gap_open=0.0, r930=r930, r_close=(1 + r930) * (1 + rest) - 1))
    return recs


def test_no_verdict_before_goal_and_fixed_after():
    st = _state(_days(52, 19))                                   # 988件
    assert B.judge_j54(st) is None and not st.get("verdict_j54q1")
    st = _state(_days(54, 19))                                   # 1026件 → 1000件に届いた日で切る
    v = B.judge_j54(st, n_boot=2000)
    assert v[1]["n"] == 1007 and v[1]["decided_on"] == st["records"][1006]["date"]
    assert v[1]["status"].startswith("朝の売買代金が多い株は引けまで上げやすい")
    assert v[2]["status"] == "見えない" or v[2]["status"].startswith("多い株は")
    tbl = st["reading_j54"]
    assert sum(row["n"] for row in tbl["all"]) == 1007 and sum(row["n"] for row in tbl["r930_up"]) == 1007
    assert sum(row["n"] for row in tbl["r930_down"]) == 0 and tbl["mkt_rest"] is None
    st["records"] += _days(10, 19, strong=False)                 # 判定は変えない
    again = B.judge_j54(st, n_boot=2000)
    assert again[1]["mean_diff"] == v[1]["mean_diff"] and again[1]["n"] == 1007


def test_mkt_close_and_table_splits():
    recs = [_rec("2026-12-18", i, 0.05 + i * 0.1, gap_open=g, r930=r9, r_close=0.01)
            for i, (g, r9) in enumerate([(0.012, 0.01), (0.005, -0.01), (0.03, 0.02), (0.006, 0.0)], 1)]
    for r in recs:
        r.update({"mkt_gap_open": 0.005, "mkt_r930": 0.004})
    st = _state(recs + [_rec("2026-12-18", 9, None)])              # 1306 の欄の無い記録には入れない
    v, n = B.set_mkt_close(st, "2026-12-18", 400.0, 402.0, 404.0)
    assert n == 4 and abs(v - (404 / 402 - 1)) < 1e-6 and "mkt_r_close" not in st["records"][-1]
    for bad in (lambda: B.set_mkt_close(st, "2026-12-18", 400.0, 402.0, 405.0),     # 上書きしない
                lambda: B.set_mkt_close(_state([dict(recs[0], mkt_r_close=None)]), "2026-12-18", 400.0, 404.0, 405.0),  # 窓が違う
                lambda: B.set_mkt_close(st, "2026-12-19", 400.0, 402.0, 404.0)):    # その日の記録が無い
        try:
            bad()
            raise AssertionError("止まらなかった")
        except SystemExit:
            pass
    tbl = B.j54_table(recs)
    n = lambda key: sum(row["n"] for row in tbl[key])
    assert n("all") == 4 and n("r930_up") == 2 and n("r930_down") == 1          # 9:30 が0の株はどちらにも入れない
    assert n("near_mkt") == 3                                                 # 全体比 +2.5％ の株は入れない
    assert tbl["mkt_days"] == 1 and abs(tbl["mkt_rest"] - ((1 + v) / 1.004 - 1)) < 1e-9
    assert [row["band"] for row in tbl["all"]] == [b[0] for b in B.J54_BANDS]


def test_reverse_direction():
    st = _state(_days(54, 19, strong=False))
    v = B.judge_j54(st, n_boot=2000)
    assert v[1]["status"] == "逆向き（兆し）" and v[1]["hi"] < 0


def test_status_shows_counts_only_before_verdict():
    st = _state(_days(3, 19))
    txt = B.status_text(st)
    assert "J54（朝 9:30 までの売買代金の多さ）" in txt and "引けまでそろった 57件" in txt and "途中の平均は出さない" in txt
    assert "9:30→大引け" not in txt.split("J54（")[1]


def test_every_status_word_has_a_reading_in_the_verified_list():
    import verified_list as V
    src = {s["key"]: s for s in V.OBSERVE_SOURCES}
    words = {1: ["朝の売買代金が多い株は引けまで上げやすい（兆し）", "逆向き（兆し）", "見えない", "見えない（比べられる日が無い）"],
             2: ["多い株はプラスで引けやすい（兆し）", "多い株はプラスで引けにくい（兆し）", "見えない"],
             3: ["朝の売買代金が多い株は引けまで上げやすい（兆し）", "逆向き（兆し）", "見えない"]}
    for q, ws in words.items():
        means = src[f"verdict_j54q{q}"]["means"]
        for w in ws:
            assert any(w.startswith(k) for k in means), (q, w)
    src_code = open("j10b_records.py", encoding="utf-8").read()
    for w in ("朝の売買代金が多い株は引けまで上げやすい（兆し）", "多い株はプラスで引けやすい（兆し）", "多い株はプラスで引けにくい（兆し）"):
        assert w in src_code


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
