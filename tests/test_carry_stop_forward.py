# -*- coding: utf-8 -*-
"""CIS（carry_stop_forward.py）のテスト。2026-12-19 新設。値動きは作り物。
確かめること＝①損切りに当たらなければ CIF と同じ数 ②損切りの式（線の値・飛び越え・費用・利息は出た日まで・次の月に建て直す）③為替の休みの日と、ドル円の別の名前
④登録より後の月だけ・書き換えない ⑤登録の指紋と、置き場・見張り番・番付・地図への登録
実行:  python tests/test_carry_stop_forward.py"""
import datetime as dt
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import carry_index_forward as O  # noqa: E402
import carry_stop_forward as F  # noqa: E402

RATES = {"USD": 4.0, "EUR": 2.5, "GBP": 4.0, "JPY": 1.25, "AUD": 4.5}
T0, T1 = "2026-12-31", "2027-01-29"


def _world(b="2027-03-10"):
    d, ds = dt.date(2026, 12, 1), []
    while d <= dt.date.fromisoformat(b):
        if d.weekday() < 5:
            ds.append(d.isoformat())
        d += dt.timedelta(days=1)
    px = {s: {x: 100 * 1.001 ** i for i, x in enumerate(ds)} for s in F.B.SYMBOLS}
    px[F.B.VIX] = {x: 18.0 for x in ds}
    return px, {c: (ds, [x] * len(ds)) for c, x in RATES.items()}, {s: {x: (c, c) for x, c in v.items()} for s, v in px.items()}


def test_same_as_cif_until_a_stop_is_hit():
    px, rk, bars = _world()
    days, ff = F.B.calendar(px)
    a, b = O.one_month(1.0, {}, rk, days, ff, T0, T1), F.one_month(1.0, {}, rk, days, ff, T0, T1, bars=bars)
    assert abs(a["r"] - b["r"]) < 1e-15 and b["gone"] == {} and a["held"] == b["held"]


def test_stop_by_hand():
    px, rk, bars = _world()
    days, ff = F.B.calendar(px)
    day = "2027-01-15"
    p0, base = ff["^NDX"][T0], F.one_month(1.0, {}, rk, days, ff, T0, T1, bars=bars)
    own = lambda g, el: (g - 1 - 0.6 / 100 * el / 365) / 12  # noqa: E731
    for o, want in ((p0, 0.85), (p0 * 0.8, 0.80)):                       # 線の値／飛び越えたら始値
        bars["^NDX"][day] = (o, p0 * 0.79)
        r = F.one_month(1.0, {}, rk, days, ff, T0, T1, bars=bars)
        diff = own(want, 15) - want / 12 * 2 * 0.7 / 1e4 - own(ff["^NDX"][T1] / p0, 29)
        assert abs(r["r"] - base["r"] - diff) < 1e-12 and r["gone"] == {"^NDX": [day, round(want - 1, 6)]} and r["held"]["^NDX"] == 0.0
    q = F.one_month(r["v"], r["held"], rk, days, ff, T1, "2027-02-26", bars=bars)
    assert q["gone"] == {} and q["held"]["^NDX"] > 0.07                  # 次の月末に建て直す
    bars["^NDX"][day] = (p0, p0 * 0.8501)
    assert F.one_month(1.0, {}, rk, days, ff, T0, T1, bars=bars)["gone"] == {}
    bars["^NDX"][T0] = (p0, p0 * 0.5)
    assert F.one_month(1.0, {}, rk, days, ff, T0, T1, bars=bars)["gone"] == {}      # 建てた日の安値は見ない


def test_closed_days_and_the_name_of_usdjpy():
    assert F.low_of("USDJPY=X", "2026-12-25", 150, 100, 151) == (151, 151) and F.low_of("^GSPC", "2026-12-25", 150, 100, 151) == (150, 100)
    assert F.low_of("USDJPY=X", "2026-12-28", None, None, 151) == (151, 151)
    ts = int(dt.datetime(2026, 12, 28, 12, tzinfo=dt.timezone.utc).timestamp())
    for name, key in (("JPY=X", "USDJPY=X"), ("^FTSE", "^FTSE")):
        j = {"chart": {"result": [{"meta": {"symbol": name, "exchangeTimezoneName": "Europe/London"}, "timestamp": [ts],
                                   "indicators": {"quote": [{"open": [150.0], "low": [149.0], "close": [151.0]}]}}]}}
        assert F.parse_chart(j)[0] == {"2026-12-28": 151.0} and F.BARS.pop(key) == {"2026-12-28": (150.0, 149.0)}


def test_update_counts_only_after_registration():
    px, rk, bars = _world()
    F.BARS.update(bars)
    try:
        st, bad = F.update(F.empty_state(), px, rk, dt.date(2027, 1, 31))
        assert st["months"] == [] and not bad
        st, bad = F.update(st, px, rk, dt.date(2027, 2, 6))
        assert not bad and st["progress"] == {"MS": 1} and st["months"][0]["stopped"] == {} and st["months"][0]["t0"] == T0
        first = json.dumps(st["months"][0])
        st, bad = F.update(st, px, rk, dt.date(2027, 3, 6))
        assert len(st["months"]) == 2 and json.dumps(st["months"][0]) == first
    finally:
        F.BARS.clear()
    st.update(generated_jst="x", prereg_sha256="y", code_sha=F.code_sha())
    md = F.render_md(st)
    assert "「CIS」" in md and "CIF" not in md and "投資助言ではありません" in md and "年率" not in md
    assert O.ARM == "M" and O.empty_state()["section"] == "CIF" and O.one_month is not F.one_month      # 元の道具には触らない


def test_registered_everywhere():
    read = lambda p: open(p, encoding="utf-8").read()  # noqa: E731
    sec = read("PILLAR_PREREG.md").split("\n## CIS ")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec and "15％" in sec and (F.STOP, F.GOAL, F.FIRST_ENTRY, F.REGISTERED) == (15.0, 36, "2026-12", "2026-12-19")
    F.check_registered()
    wf = read(".github/workflows/carry-stop-forward.yml")
    assert wf.count("- cron:") == 3 and "python carry_stop_forward.py" in wf and "tests/test_carry_stop_forward.py" in wf and "carry-index" not in wf
    import check_site_consistency as C
    import edge_ranking as E
    import growth_yardstick as G
    import verified_list as V
    assert {F.OUT_JSON, F.OUT_MD} <= set(C.SYNC_FORBIDDEN) and any(s[0] == F.OUT_JSON for s in V.SOURCES) and F.OUT_JSON in G.READERS
    assert '"carry-stop-forward.yml"' in read("check_automation_health.py") and "carry-stop-forward.yml" in read("RESEARCH_LABS.md")
    assert [c["fwd"][:2] for c in E.CANDIDATES if c["id"] == "CI"] == [(F.OUT_JSON, "MS")]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
