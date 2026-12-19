# -*- coding: utf-8 -*-
"""CIF（carry_index_forward.py）のテスト。2026-12-16 新設。値動きは作り物。

確かめること＝①決まりの数字が CI と同じ・登録の文と同じ ②1か月の計算（手で計算した値と一致・守り・金利差の線・費用）
③手元に過去の道具があれば、その数え方と一致 ④登録より後の月だけ・途中の月は数えない・二重に数えない・記録した月は変えない
⑤データがおかしい・そろわないときは数えない ⑥見張り（36か月・−35％）と、止めたあとは数えない ⑦日付は市場の時差で付ける
⑧自動実行・見張り番・研究の地図・検証済みリスト・番付・送ってはいけない一覧

実行:  python tests/test_carry_index_forward.py
"""
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import carry_index_forward as F  # noqa: E402

RATES = {"USD": 4.0, "EUR": 2.5, "GBP": 4.0, "JPY": 1.25, "AUD": 4.5}


def _days(a, b):
    d, out = dt.date.fromisoformat(a), []
    while d <= dt.date.fromisoformat(b):
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def _world(a="2026-12-01", b="2027-03-10", drift=0.001, vix=18.0):
    """全部の銘柄が毎日 drift だけ動く作り物"""
    ds = _days(a, b)
    px = {s: {d: 100 * (1 + drift) ** i for i, d in enumerate(ds)} for s in F.SYMBOLS}
    px[F.VIX] = {d: vix for d in ds}
    rk = {c: (ds, [x] * len(ds)) for c, x in RATES.items()}
    return px, rk


def test_rules_are_the_same_as_ci_and_registered():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    i = text.find("## CIF ")
    assert i >= 0 and F.code_sha()[:12] in text[i:], f"PILLAR_PREREG.md に CIF の節と道具の指紋（{F.code_sha()[:12]}）"
    sec = text[i:]
    for w in ("0.25ポイント以上", "12.5％", "8.33％", "30 を超え", "1.0ポイント", "年 0.6％", "36か月", "−35％", "2026-12 の最後の取引日", "記録だけ始める",
              "注文は出さない", "書き換えない", "変えて数え直さない", "投資助言ではありません"):
        assert w in sec, w
    assert (F.CARRY_W, F.INDEX_W, F.MIN_DIFF, F.MARKUP, F.HOLD_FEE, F.VIX_LINE) == (0.5, 0.5, 0.25, 1.0, 0.6, 30.0)
    assert (len(F.CARRY), len(F.INDEX), F.GOAL, F.DD_STOP, F.FIRST_ENTRY) == (4, 6, 36, -0.35, "2026-12")
    assert F.SPREAD_BP == {"USDJPY=X": 0.9, "EURJPY=X": 1.0, "GBPJPY=X": 1.9, "AUDJPY=X": 2.3, "^GSPC": 2.1, "^NDX": 0.7, "^DJI": 0.4,
                           "^N225": 1.5, "^GDAXI": 3.4, "^FTSE": 2.0}


def test_one_month_by_hand():
    px, rk = _world()
    days, ff = F.calendar(px)
    t0, t1 = "2026-12-31", "2027-01-29"
    r = F.one_month(1.0, {}, rk, days, ff, t0, t1)
    n = len([d for d in days if t0 < d <= t1])
    g = 1.001 ** n - 1
    cost = sum(0.125 * F.SPREAD_BP[s] for s in F.CARRY) / 1e4 + sum(0.5 / 6 * F.SPREAD_BP[s] for s in F.INDEX) / 1e4
    carry = sum(0.125 * (RATES[c] - 1.25 - 1.0) / 100 * 29 / 365 for c in ("USD", "EUR", "GBP", "AUD"))
    want = g - cost + carry - 0.5 * 0.6 / 100 * 29 / 365
    assert abs(r["r"] - want) < 1e-12, (r["r"], want)
    assert r["pairs"] == ["USD", "EUR", "GBP", "AUD"] and not r["flat"] and len(r["curve"]) == n
    # 次の月：動いたぶんだけ戻す＝費用は動かした大きさだけ
    q = F.one_month(r["v"], r["held"], rk, days, ff, t1, "2027-02-26")
    assert 0 < q["cost"] < cost / 5


def test_defense_and_rate_line():
    px, rk = _world(vix=30.0)
    days, ff = F.calendar(px)
    assert not F.one_month(1.0, {}, rk, days, ff, "2026-12-31", "2027-01-29")["flat"]          # 30 ちょうどは持つ
    px, rk = _world(vix=30.01)
    days, ff = F.calendar(px)
    r = F.one_month(1.0, {"^GSPC": 0.5}, rk, days, ff, "2026-12-31", "2027-01-29")
    assert r["flat"] and r["pairs"] == [] and abs(r["r"] + 0.5 * 2.1 / 1e4) < 1e-15             # 手じまいの費用だけ
    px, rk = _world()
    days, ff = F.calendar(px)
    rk["EUR"] = (rk["EUR"][0], [1.5] * len(days))                                               # 差 0.25 ちょうど＝持つ
    rk["AUD"] = (rk["AUD"][0], [1.49] * len(days))                                              # 差 0.24＝持たない
    r = F.one_month(1.0, {}, rk, days, ff, "2026-12-31", "2027-01-29")
    assert r["pairs"] == ["USD", "EUR", "GBP"] and "AUDJPY=X" not in r["held"]


def test_same_numbers_as_the_past_tool_when_available():
    lab = os.path.join("research", "ci_lab.py")
    if not (os.path.exists(lab) and os.path.exists(os.path.join("research", "ci-prices.json"))):
        print("  （手元の過去の道具が無い＝飛ばす）")
        return
    sys.path.insert(0, "research")
    import ci_lab as L
    px, rk = L.load()
    days, ff = F.calendar(px)
    mes = L.month_ends(days)[-40:]
    _, past, _ = L.simulate(px, rk, days, ff, mes)
    st = F.empty_state()
    for a, b in zip(mes, mes[1:]):
        F.add_month(st, b[:7], a, b, F.one_month(st["v"], st["held"], rk, days, ff, a, b))
    assert len(past) == 39 and all(abs(x[1] - y["r"]) < 1e-12 and x[2] == y["flat"] for x, y in zip(past, st["months"]))


def test_only_finished_months_after_registration_and_no_double_count():
    px, rk = _world()
    st, bad = F.update(F.empty_state(), px, rk, dt.date(2026, 12, 16))
    assert st["months"] == [] and not bad                                                        # 登録の日＝まだ何も数えない
    assert F.due_months(F.empty_state(), dt.date(2027, 1, 31)) == [] and F.due_months(F.empty_state(), dt.date(2027, 2, 6)) == ["2027-01"]
    st, bad = F.update(st, px, rk, dt.date(2027, 2, 6))
    assert not bad and [m["m"] for m in st["months"]] == ["2027-01"] and st["progress"] == {"M": 1}
    assert (st["months"][0]["t0"], st["months"][0]["t1"]) == ("2026-12-31", "2027-01-29")
    first = json.dumps(st["months"][0])
    px2, _ = _world(drift=0.002)                                                                 # あとで値が直っても、記録した月は変えない
    st, bad = F.update(st, px2, rk, dt.date(2027, 2, 9))
    assert len(st["months"]) == 1 and json.dumps(st["months"][0]) == first
    st, bad = F.update(st, px, rk, dt.date(2027, 3, 6))
    assert [m["m"] for m in st["months"]] == ["2027-01", "2027-02"] and st["months"][1]["t0"] == "2027-01-29" and not st["verdicts"]
    once, _ = F.update(F.empty_state(), px, rk, dt.date(2027, 3, 6))                             # 2か月まとめて数えても同じ
    assert once["months"] == st["months"] and once["v"] == st["v"]


def test_bad_or_missing_data_is_not_counted():
    today = dt.date(2027, 2, 6)

    def why(change):
        px, rk = _world()
        change(px, rk)
        st, bad = F.update(F.empty_state(), px, rk, today)
        assert not st["months"], bad
        return "／".join(bad)

    def cut(px, rk):
        px["^N225"] = {d: v for d, v in px["^N225"].items() if d <= "2027-01-29"}

    def old(px, rk):
        px["^FTSE"] = {d: v for d, v in px["^FTSE"].items() if not "2027-01-20" <= d <= "2027-01-31"}

    def jump(px, rk):
        px["^DJI"]["2027-01-15"] *= 1.4

    def rate(px, rk):
        rk["AUD"] = ([d for d in rk["AUD"][0] if d < "2026-12-30"], [4.5] * 21)
    assert "^N225 の値がまだ" in why(cut) and "^FTSE の 2027-01-29 の値が無い" in why(old) and "^DJI が 2027-01-15" in why(jump)
    assert "AUD の政策金利がまだ" in why(rate)
    px, rk = _world()                                                                            # 月末の日がまだ空欄＝待つ
    px["^N225"].pop("2027-01-29")
    st, bad = F.update(F.empty_state(), px, rk, today, {"^N225": {"2027-01-29"}})
    assert not st["months"] and "^N225 の 2027-01-29 の値がまだ空欄" in "／".join(bad)
    px, rk = _world()                                                                            # 米国の休みの日の VIX の空欄は、前の値を使う
    for s in (F.VIX, "^GSPC", "^NDX", "^DJI"):
        px[s].pop("2027-01-29")
    st, bad = F.update(F.empty_state(), px, rk, today, {F.VIX: {"2027-01-29"}})
    assert not bad and len(st["months"]) == 1
    px, rk = _world()                                                                            # 年末年始の休み（日本は 12/31〜1/3）は前の値を使う
    for d in ("2026-12-31", "2027-01-01"):
        px["^N225"].pop(d)
    st, bad = F.update(F.empty_state(), px, rk, today)
    assert not bad and len(st["months"]) == 1


def _months(rs):
    st = F.empty_state()
    for i, r in enumerate(rs):
        v = st["v"] * (1 + r)
        F.add_month(st, f"m{i}", "a", "b", {"r": r, "flat": False, "pairs": [], "cost": 0, "vix": 15, "v": v, "held": {}, "curve": [("d", v)]})
        F.judge(st, "2030-01-06")
    return st


def test_watch_every_36_months_and_drawdown_line():
    assert not _months([-0.001] * 35)["verdicts"]                                                # 36か月までは止めない
    st = _months([-0.001] * 36)
    assert st["verdicts"]["M"]["status"] == "stop" and "36か月ごと" in st["verdicts"]["M"]["reason"] and st["verdicts"]["M"]["n"] == 36
    st = _months([0.004, -0.002] * 18)
    assert not st["verdicts"] and [c["n"] for c in st["checks"]] == [36]                         # プラスでも「確認」とは言わず、続ける
    assert not _months([0.1] + [-0.1] * 4)["verdicts"]                                           # −34.4％
    st = _months([0.1] + [-0.1] * 5)
    assert st["verdicts"]["M"]["n"] == 6 and "−35" in st["verdicts"]["M"]["reason"].replace("-", "−")
    px, rk = _world()
    n = len(st["months"])
    st["months"][-1].update(m="2026-12", t1="2026-12-31")
    F.update(st, px, rk, dt.date(2027, 3, 6))
    assert len(st["months"]) == n                                                                # 止めたあとは数えない


def test_dates_follow_the_market_clock():
    """夏時間のロンドンの為替は、世界標準時では前の日の 23:00 に始まる＝前の日と数えない"""
    ts = lambda *a: int(dt.datetime(*a, tzinfo=dt.timezone.utc).timestamp())  # noqa: E731
    j = {"chart": {"result": [{"meta": {"gmtoffset": 0, "exchangeTimezoneName": "Europe/London"},
                               "timestamp": [ts(2026, 9, 29, 23), ts(2026, 11, 2)], "indicators": {"quote": [{"close": [150.0, None]}]}}]}}
    assert F.parse_chart(j) == ({"2026-09-30": 150.0}, {"2026-11-02"})
    csvt = "REF_AREA,TIME_PERIOD,OBS_VALUE\nUS,2026-12-09,4.125\nUS,2026-12-10,NaN\nXM,2026-12-10,2.5\n"
    assert F.parse_bis(csvt) == {"USD": (["2026-12-09"], [4.125]), "EUR": (["2026-12-10"], [2.5])}


def test_text_and_lists():
    import research_map as R
    import verified_list as V
    st, _ = F.update(F.empty_state(), *_world(), dt.date(2027, 2, 6))
    st.update(generated_jst="x", prereg_sha256="y", code_sha=F.code_sha())
    md = F.render_md(st)
    assert "紙の上の記録だけ" in md and "2027-01" in md and "投資助言ではありません" in md and "年率" not in md       # 途中の年率は出さない
    for w in ("BigBoss", "合格", "確定"):
        assert w not in md
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, F.OUT_JSON)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(st, fh, ensure_ascii=False)
        _, _, watching = V.collect([(path, "CIF", "CIF")])
        assert [(r["id"], r["n"], r["goal"]) for r in watching] == []                  # 2026-12-19 入れ替えで終了＝検証中には出ない
        row = [r for r in R.collect_studies(tmp, R.collect(tmp))["verify"] if "株価指数を半分ずつ" in r["name"]]
        assert row == []
        st["verdicts"]["M"] = {"status": "stop", "decided_on": "2030-01-06", "n": 36, "mean": 0.0, "lo": 0.0, "hi": 0.0, "reason": "x"}
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(st, fh, ensure_ascii=False)
        assert not [r for r in R.collect_studies(tmp, R.collect(tmp))["verify"] if "株価指数を半分ずつ" in r["name"]]


def test_wiring():
    import check_site_consistency as C
    import edge_ranking as E
    import verified_list as V
    wf = open(".github/workflows/carry-index-forward.yml", encoding="utf-8").read()
    assert "python carry_index_forward.py" in wf and "python verified_list.py" in wf and "schedule:" not in wf and "workflow_dispatch" in wf
    assert "pip install numpy" in wf                                         # verified_list → screen_judge が使う（12/16 の1回目はこれで止まった）
    assert "carry-index-forward.json carry-index-forward.md verified-list.md" in wf and "tests/test_carry_index_forward.py" in wf
    assert {F.OUT_JSON, F.OUT_MD} <= set(C.SYNC_FORBIDDEN)
    assert '"carry-index-forward.yml"' not in open("check_automation_health.py", encoding="utf-8").read()   # 2026-12-19 入れ替えで終了
    assert V.retired(F.OUT_JSON, "M")
    assert any(s[0] == F.OUT_JSON and s[2] == "CIF" for s in V.SOURCES)
    assert [c["fwd"][:2] for c in E.CANDIDATES if c["id"] == "CI"] == [("carry-stop-forward.json", "MS")]      # 2026-12-19 損切り付き（CIS）に置き換え
    assert "carry-index-forward.yml" in open("RESEARCH_LABS.md", encoding="utf-8").read()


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
