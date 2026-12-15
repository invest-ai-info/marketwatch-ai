# -*- coding: utf-8 -*-
"""IR1（n225_review_lab.py）のテスト。2026-12-15 新設。値動きは作り物。

確かめること＝①入る日は発表の次の取引日・出る日は入れ替えが効く日の前の取引日（銘柄ごとの日があればその日）
②値は 1306 との差・費用・売りは向きが逆 ③日足の無い銘柄は外す・回は銘柄の平均 ④t 分布の p ⑤判定
⑥check は損益を出さない → run を1回だけ ⑦登録（道具と一覧の指紋）。

実行:  python tests/test_n225_review_lab.py
"""
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import n225_review_lab as N  # noqa: E402

D = dt.date


def raises(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def bdays(start, end):
    out, d = [], start
    while d <= end:
        if d.weekday() < 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def flat(days, px=100.0):
    return {d: (px, px) for d in days}


def make(n=16, add_gain=0.05, del_gain=-0.05):
    """n 回の見直し（9月の最初の金曜に発表・10月1日に効く）。採用は入った日のあと add_gain、除外は del_gain だけ動く"""
    days = bdays(D(2010, 1, 4), D(2027, 1, 29))
    reviews, bars = [], {N.BENCH: flat(days)}
    for i in range(n):
        y = 2011 + i
        ann = next(d for d in days if d >= D(y, 9, 1) and d.weekday() == 4)
        eff = next(d for d in days if d >= D(y, 10, 1))
        a, x = f"1{i:03d}", f"2{i:03d}"
        reviews.append({"announce": ann.isoformat(), "effective": eff.isoformat(), "adds": [{"code": a, "name": "a"}],
                        "deletes": [{"code": x, "name": "x"}]})
        e = days[days.index(ann) + 1]
        g = 1 + (i % 4 - 1) * 0.004                                    # 回ごとに少しずつ違う（ばらつきを作る）
        bars[a] = {d: (100.0, 100.0 if d <= e else 100.0 * (1 + add_gain) * g) for d in days}
        bars[x] = {d: (100.0, 100.0 if d <= e else 100.0 * (1 + del_gain) / g) for d in days}
        bars[a][e] = bars[x][e] = (100.0, 100.0)
    return reviews, bars, days


def test_prereg_matches_the_code_and_the_list():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## IR1 " in text
    sec = text.split("## IR1 ")[1].split("\n## ")[0]
    assert N.code_sha()[:12] in sec, "登録の文に道具と一覧の指紋が無い"
    assert (N.COST, N.MIN_REVIEWS, N.ALPHA, N.SPLIT, N.N_REVIEWS, N.BENCH) == ({"Q1": 0.10, "Q2": 0.20}, 12, 0.025, D(2021, 1, 1), 16, "1306")
    assert N.LIST in N.CODE_FILES and len(N.load_list()) == N.N_REVIEWS
    for word in ("次の取引日の寄り", "前の取引日の引け", "0.10", "0.20", "12回", "0.025", "1306", "16回"):
        assert word in sec, word


def test_days_and_values():
    reviews, bars, days = make()
    evs = N.events(reviews)
    cal = sorted(bars[N.BENCH])
    ev = next(e for e in evs if e["q"] == "Q1" and e["rid"] == 0)
    e, x, eff = N.trade_days(ev, cal)
    assert e == days[days.index(ev["announce"]) + 1] and e.weekday() == 0          # 金曜の発表 → 月曜
    assert eff == ev["eff"] and x == days[days.index(eff) - 1]
    v = N.one_value(ev, bars, bars[N.BENCH], cal)
    assert abs(v["gross"] - (1.05 * (1 - 0.004) - 1) * 100) < 1e-9 and abs(v["net"] - (v["gross"] - 0.10)) < 1e-9
    sv = N.one_value(next(e for e in evs if e["q"] == "Q2" and e["rid"] == 0), bars, bars[N.BENCH], cal)
    assert sv["gross"] > 0 and abs(sv["net"] - (sv["gross"] - 0.20)) < 1e-9        # 除外は下げると売りがプラス
    bench = {d: (100.0, 100.0 if d <= e else 110.0) for d in cal}                  # 1306 が 10％ 上げた → 差はマイナス
    assert N.one_value(ev, bars, bench, cal)["gross"] < 0
    late = N.one_value(ev, bars, bars[N.BENCH], cal, exit_shift=0)
    assert late["out"] == eff


def test_per_stock_effective_missing_bars_and_review_mean():
    reviews, bars, days = make()
    r = reviews[3]
    r["adds"] = [{"code": "1003", "name": "a"}, {"code": "9998", "name": "b", "effective": days[days.index(D.fromisoformat(r["effective"])) + 2].isoformat()},
                 {"code": "9999", "name": "none"}]
    bars["9998"] = flat(days)
    evs = N.events(reviews)
    cal = sorted(bars[N.BENCH])
    rows = N.review_rows(evs, bars, bars[N.BENCH], cal, "Q1")
    row = next(x for x in rows if x["rid"] == 3)
    assert row["k"] == 2 and len(rows) == 16                                       # 日足の無い 9999 は外す
    a = N.one_value(next(e for e in evs if e["code"] == "1003"), bars, bars[N.BENCH], cal)
    b = N.one_value(next(e for e in evs if e["code"] == "9998"), bars, bars[N.BENCH], cal)
    assert b["out"] > a["out"] and abs(row["net"] - (a["net"] + b["net"]) / 2) < 1e-9
    del bars["1005"]
    assert len(N.review_rows(evs, bars, bars[N.BENCH], cal, "Q1")) == 15            # 銘柄が残らない回は数えない
    bad = dict(evs[0], eff=evs[0]["announce"])
    assert N.trade_days(bad, cal) is None                                          # 効く日が発表の次の日より前＝一覧の誤り


def test_t_distribution():
    assert abs(N.t_sf(2.131, 15) - 0.025) < 5e-4 and abs(N.t_sf(2.201, 11) - 0.025) < 5e-4
    assert abs(N.t_sf(0, 9) - 0.5) < 1e-9 and N.t_sf(-2.131, 15) > 0.97


def test_verdict():
    hv = lambda a, b: {"2015〜2020年": {"mean": a}, "2021年〜": {"mean": b}}  # noqa: E731
    assert N.verdict({"n": 11, "mean": 1, "t": 9, "p": 0.0, "halves": hv(1, 1)})[0] == "hold"
    assert N.verdict({"n": 16, "mean": -1, "t": -1, "p": 0.8, "halves": hv(1, 1)})[1].startswith("✕ 費用後マイナス")
    assert N.verdict({"n": 16, "mean": 1, "t": 2.0, "p": 0.032, "halves": hv(1, 1)})[1].startswith("✕ 差なし")
    assert N.verdict({"n": 16, "mean": 1, "t": 3, "p": 0.004, "halves": hv(1, -1)})[1].startswith("✕ 時期でそろわない")
    assert N.verdict({"n": 16, "mean": 1, "t": 3, "p": 0.004, "halves": hv(1, 1)})[0] == "go"


def test_check_then_run_once():
    reviews, bars, _ = make()
    with tempfile.TemporaryDirectory() as tmp:
        pre = os.path.join(tmp, N.PREREG)
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        open(pre, "w", encoding="utf-8").write("まだ")
        assert raises(lambda: N.evaluate("check", reviews, bars, root=tmp, out_json=oj, out_md=om))
        open(pre, "w", encoding="utf-8").write(N.code_sha()[:12])
        assert raises(lambda: N.evaluate("run", reviews, bars, root=tmp, out_json=oj, out_md=om))     # check がまだ
        d = N.evaluate("check", reviews, bars, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "checked", d.get("stops")
        md = open(om, encoding="utf-8").read()
        assert "判定（1回だけ）" not in md and "費用後" not in md.split("## check")[1] and "result" not in d and "verdicts" not in d
        assert d["counts"]["Q1"]["reviews_counted"] == 16 and d["counts"]["Q1"]["first_half"] == 10
        d = N.evaluate("run", reviews, bars, root=tmp, out_json=oj, out_md=om, waivers={"A6": "t", "A7": "t", "A5": "t"})
        assert d["stage"] == "done", d.get("note")
        assert d["verdicts"]["Q1"]["status"] == "go" and d["verdicts"]["Q2"]["status"] == "go"
        assert set(d["result"]["read"]["Q1"]) == set(N.READ) | {"銘柄を1つずつ数えた平均"}
        out = open(oj, encoding="utf-8").read() + open(om, encoding="utf-8").read()
        assert "1003" not in out                                                   # 出力に証券コードは出さない
        assert raises(lambda: N.evaluate("run", reviews, bars, root=tmp, out_json=oj, out_md=om))     # 1回だけ
        assert raises(lambda: N.evaluate("check", reviews, bars, root=tmp, out_json=oj, out_md=om))


def test_check_stops_on_wrong_count_or_no_bars():
    reviews, bars, _ = make(n=15)
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, N.PREREG), "w", encoding="utf-8").write(N.code_sha()[:12])
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        d = N.evaluate("check", reviews, bars, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "check_stopped"
        assert raises(lambda: N.evaluate("run", reviews, bars, root=tmp, out_json=oj, out_md=om))
    reviews, bars, _ = make()
    only = {N.BENCH: bars[N.BENCH]}
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, N.PREREG), "w", encoding="utf-8").write(N.code_sha()[:12])
        d = N.evaluate("check", reviews, only, root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"))
        assert d["stage"] == "check_stopped"


def test_workflow_and_registrations():
    y = open(".github/workflows/n225-review-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in y and "schedule" not in y and "n225_review_lab.py ${{ inputs.mode }}" in y
    import check_site_consistency as C
    import verified_list as V
    assert {"n225-review-lab.json", "n225-review-lab.md"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "n225-review-lab.json" for s in V.SOURCES)


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("ok", k)
    print("✅ all passed")
