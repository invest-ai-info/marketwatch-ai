# -*- coding: utf-8 -*-
"""NR10F（nikkei_nr10_forward.py）のテスト。2026-12-13 新設。値動きは作り物。

確かめること＝①1晩のファイル（UTC の日 d）から取った入る値・出る値が、NR10 の point を何日分もの置き場で読んだ値とまったく同じ
（15:15／15:45 の引け・動いていない足を飛ばす）②平日の晩だけ数える（金曜と連休の前は持たない）・登録より前の晩は数えない
③値がまだ無ければ待ち、10日を過ぎたら「数えなかった晩」・一度記録した晩は数え直さない ④3年で1回だけ判定・250／500晩は
はっきりマイナスのときだけ止める・プラスの側で早く決めない ⑤登録の文に指紋が無ければ数えない・開始日の違う記録は上書きしない
⑥出力の形 ⑦登録（事前登録・ワークフロー・SYNC禁忌・検証済みリスト・研究の地図・見張り番）
⑧（2026-12-13 追記①）1％ の損切りの線（読むだけ）が NR11 の window／first_hit を何日分もの置き場で読んだ値と同じ・窓は始値で・
夜間立会の外の下げには当たらない・損益は 値−滑り5点−入る値−費用・数えた晩のある古い記録には線を足さない
⑨（2026-12-13 追記②）Q2＝月曜の晩だけ：月曜の晩だけを数える・50／100晩の見張りで Q2 だけ止まる・止まった判定は止まった晩までで固める・
片方が止まっても晩は数え続ける・両方決まったら数えない・3年で両方を判定・数えた晩のある Q1 だけの記録には Q2 を足さない
⑩（2026-12-13 追記③）Q3＝木曜の晩を外す（月・火・水曜の晩）：その晩だけを数える・200／400晩の見張りで Q3 だけ止まる・
すべて決まるまで数え続ける・Q1・Q2 の記録に数えた晩が無ければ Q3 を足す
⑪（2026-12-13 追記④）Q4＝月・火・水曜は買い・木曜だけ売り：木曜の晩は 入る値−出る値−費用・売りの損切りの線（1％ 上）は高値が届いた
最初の足（窓なら始値）で、何日分もの置き場を1分ずつ見た値と同じ・夜間立会の外の上げには当たらない・読むだけの「木曜の売りだけ」。

実行:  python tests/test_nikkei_nr10_forward.py
"""
import contextlib
import datetime as dt
import json
import lzma
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_overnight_lab as O  # noqa: E402
import nikkei_overnight_stop_lab as S  # noqa: E402
import nikkei_nr10_forward as F  # noqa: E402

UTC = dt.timezone.utc
HOL = {dt.date(2026, 12, 31), dt.date(2027, 1, 1), dt.date(2027, 1, 11)}


def closed(d):
    return d.weekday() >= 5 or (d.month, d.day) in ((12, 31), (1, 1), (1, 2), (1, 3)) or d in HOL


def day_arrays(seed, dead=(), drop=None):
    """1つの UTC の日の作り物の 1440本（dead の分は値が無い）。drop＝(UTC の分, 下げ幅, 窓か)：その分から先を下げる
    （窓＝その足の始値から下・窓でない＝前の足の終値で始まって足の中で下げる）"""
    r = np.random.default_rng(seed)
    c = 50000 + np.cumsum(r.normal(0, 8, O.M_DAY)).round(1)
    if drop:
        c[drop[0]:] -= drop[1]
    o = np.concatenate([[c[0]], c[:-1]])
    if drop and drop[2]:
        o[drop[0]] -= drop[1]
    h = np.maximum(o, c) + 3
    lo = np.minimum(o, c) - 3
    v = np.full(O.M_DAY, 1.0)
    for m in dead:
        o[m] = h[m] = lo[m] = c[m] = np.nan
        v[m] = 0
    return o, h, lo, c, v


def bi5(o, h, lo, c, v):
    """1440本 → Dukascopy の形（lzma で縮めたバイト列）。値の無い分は書かない"""
    keep = [m for m in range(O.M_DAY) if not np.isnan(c[m])]
    a = np.zeros(len(keep), dtype=N.DT_BI5)
    for k, m in enumerate(keep):
        a[k] = (m * 60, round(o[m] * N.DIV), round(c[m] * N.DIV), round(lo[m] * N.DIV), round(h[m] * N.DIV), v[m])
    return lzma.compress(a.tobytes(), format=lzma.FORMAT_ALONE)


def world(first, n, dead=None, skip=(), drops=None):
    """first からの UTC の日（土曜は無い）の作り物 → (ファイル, 何日分もの Grid)"""
    dead, drops = dead or {}, drops or {}
    files, rows = {}, []
    d = first
    while len(rows) < n:
        if d.weekday() != 5:
            arr = day_arrays(N.ymd(d), dead.get(d, ()), drops.get(d))
            rows.append((d, arr))
            if d not in skip:
                files[d] = bi5(*arr)
        d += dt.timedelta(1)
    B = {"dates": np.array([N.ymd(d) for d, _ in rows], dtype=np.int64)}
    for k, key in enumerate("ohlcv"):
        B[key] = np.array([a[k] for _, a in rows])
    return files, O.Grid(B)


def getter_of(files):
    return lambda d: files.get(d, "まだ無い")


@contextlib.contextmanager
def registered():
    """登録の文の代わり（指紋を入れた一時の PILLAR_PREREG.md）"""
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, F.PREREG), "w", encoding="utf-8") as f:
            f.write(f"NR10F 指紋 {F.code_sha()[:12]}\n")
        yield tmp


def run(tmp, now, files, state=None):
    state = state or os.path.join(tmp, "st.json")
    F.main(now_utc=now, getter=getter_of(files), closed=closed, state=state, out_md=os.path.join(tmp, "out.md"), root=tmp)
    with open(state, encoding="utf-8") as f:
        return json.load(f)


def test_same_prices_as_nr10():
    # 15:45 の引け（2024-11-05 から）と 15:15 の引け（それより前）・引けの直前と 8:45 に動いていない足を混ぜる
    for first, close in ((dt.date(2026, 12, 13), O.CLOSE_NEW), (dt.date(2024, 10, 27), O.CLOSE_OLD)):
        d = first + dt.timedelta(1)                                  # 月曜
        u_close = close - O.JST - 1                                  # 引けの1分前（UTC の分）
        dead = {d: (u_close, u_close - 1, 23 * 60 + 45)}             # 引けの1・2分前と 8:45 は値が無い
        files, g = world(first, 6, dead)
        got = F.night_prices(d, getter_of(files))
        n = d + dt.timedelta(1)
        e, x = O.point(g, "E", d, n), O.point(g, "X", d, n)
        assert got[:4] == (e[0], e[1], x[0], x[1]), (got, e, x)
        assert got[4] == S.first_hit(S.window(g, d), e[0] * 0.99)    # 1％ の損切りの線も NR11 と同じ
        assert e[1] == close - 3 and x[1] == O.OPEN + 1              # 動いた足まで戻る・進む


def test_stop_line_same_as_nr11():
    first = dt.date(2026, 12, 13)
    mon, tue, wed = (first + dt.timedelta(k) for k in (1, 2, 3))
    # 月＝19:00 に足の中で下げる・火＝20:40 に窓で下げる・水＝夜間立会が終わった後の 6:40 に下げる（線は守れない）
    drops = {mon: (600, 1000.0, False), tue: (700, 1000.0, True), wed: (1300, 1000.0, False)}
    files, g = world(first, 8, drops=drops)
    hits = {}
    for d in (mon, tue, wed):
        got = F.night_prices(d, getter_of(files))
        e, x = O.point(g, "E", d, d + dt.timedelta(1)), O.point(g, "X", d, d + dt.timedelta(1))
        line = e[0] * (1 - F.STOP_PCT / 100)
        assert got[:4] == (e[0], e[1], x[0], x[1]) and got[4] == S.first_hit(S.window(g, d), line), (d, got)
        hits[d] = (got[4], e[0], x[0], line)
    (hm, em, _, lm), (ht, et, _, lt), (hw, ew, xw, lw) = hits[mon], hits[tue], hits[wed]
    assert hm[1] == 600 + O.JST and not hm[2] and hm[0] == lm                    # 足の中＝線の値で
    k = g.pos[N.ymd(tue)]
    assert ht[1] == 700 + O.JST and ht[2] and ht[0] == g.B["o"][k, 700] < lt     # 窓＝その足の始値で（線より悪い）
    assert hw is None and xw < lw                                                  # 夜間立会の外の下げ＝当たらず朝に線より下で寄る
    with registered() as tmp:
        st = run(tmp, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files)
    r = {d: st["nights"][d.isoformat()] for d in (mon, tue, wed)}
    assert r[mon]["s1"][1:] == [600 + O.JST, False] and r[tue]["s1"][1:] == [700 + O.JST, True] and r[wed]["s1"] is None
    assert abs(F.night_pts(r[tue], stop=True) - (round(ht[0], 3) - 5.0 - round(et, 3) - 1.0)) < 1e-9
    assert F.night_pts(r[wed], stop=True) == F.night_pts(r[wed]) < -400               # 守れなかった晩は損切りなしと同じ損
    m0, m1 = F.measure(st), F.measure(st, stop=True)
    assert m0["n"] == m1["n"] and m1["stopped"] == sum(1 for v in st["nights"].values() if v.get("s1")) >= 2
    assert m0["stopped"] == 0 and m1["worst"] > m0["worst"] and not st["verdicts"]    # 線は判定に入らない


def test_missing_prices():
    d = dt.date(2026, 12, 14)
    all_close = range(O.CLOSE_NEW - O.JST - 15, O.CLOSE_NEW - O.JST)
    files, _ = world(dt.date(2026, 12, 13), 4, {d: tuple(all_close)})
    assert F.night_prices(d, getter_of(files)) == "入る値が無い"
    files, _ = world(dt.date(2026, 12, 13), 4, {d: tuple(range(23 * 60 + 45, 23 * 60 + 50))})
    assert F.night_prices(d, getter_of(files)) == "出る値が無い"
    assert F.night_prices(d, lambda _: "HTTP 404") == "HTTP 404"


def test_weekday_nights_only_and_order():
    files, _ = world(dt.date(2026, 12, 6), 50)
    with registered() as tmp:
        st = run(tmp, dt.datetime(2027, 1, 13, 3, 0, tzinfo=UTC), files)
    nt = st["nights"]
    assert min(nt) == "2026-12-14"                                   # 登録より前の晩は数えない
    assert nt["2026-12-18"] == {"skip": "weekend"}                   # 金曜
    assert nt["2026-12-30"] == {"skip": "holiday"}                   # 次の日が休み（年末）
    assert nt["2027-01-08"] == {"skip": "weekend"}                   # 金曜（次の月曜も休み）
    assert "e" in nt["2027-01-07"] and "e" in nt["2026-12-14"]
    last = F.ready_until(dt.datetime(2027, 1, 13, 3, 0, tzinfo=UTC))
    assert max(nt) <= last.isoformat()
    counted = [k for k, r in nt.items() if "e" in r]
    for k in counted:
        d = dt.date.fromisoformat(k)
        assert not closed(d) and not closed(d + dt.timedelta(1)) and d.weekday() <= 3
    assert st["progress"]["Q1"] == len(counted)


def test_wait_then_missing_and_no_recount():
    d = dt.date(2026, 12, 16)
    files, _ = world(dt.date(2026, 12, 13), 30, skip={d})
    with registered() as tmp:
        st = run(tmp, dt.datetime(2026, 12, 19, 3, 0, tzinfo=UTC), files)
        assert "2026-12-16" not in st["nights"] and "2026-12-15" in st["nights"]   # 待つ（そこで止める）
        st = run(tmp, dt.datetime(2026, 12, 28, 3, 0, tzinfo=UTC), files)
        assert st["nights"]["2026-12-16"] == {"missing": "まだ無い"}               # 10日を過ぎたら数えなかった晩
        before = json.dumps(st["nights"]["2026-12-15"])
        files2 = dict(files)
        files2[dt.date(2026, 12, 15)] = bi5(*day_arrays(99))
        st = run(tmp, dt.datetime(2026, 12, 29, 3, 0, tzinfo=UTC), files2)
        assert json.dumps(st["nights"]["2026-12-15"]) == before                     # 一度記録した晩は数え直さない


def _state(vals, start=F.FWD_START):
    st = F.empty_state()
    d = dt.date.fromisoformat(start)
    for v in vals:
        st["nights"][d.isoformat()] = {"e": 50000.0, "em": 944, "x": 50000.0 + v + F.COST, "xm": 525}
        d += dt.timedelta(1)
    return st


def test_judge_rules():
    m = F.measure(_state([10, -5, 20, 0, 7]))
    assert m["n"] == 5 and abs(m["pts"] - 6.4) < 1e-9 and abs(m["mean"] - 6.4 / 50000) < 1e-12
    assert F.judge(F.measure(_state([100] * 30 + [90] * 30)), "2029-12-14")["status"] == "plus"
    assert F.judge(F.measure(_state([-10, 5, -20])), "2029-12-14")["reason"].startswith("✕ 費用後マイナス")
    assert F.judge(F.measure(_state([10, -9, 12, -11])), "2029-12-14")["reason"].startswith("✕ 偶然")
    # 途中の見張り：250晩で上の端がマイナスなら止める・プラスなら止めない（早く決めない）
    st = _state([-30 + (k % 3) for k in range(250)])
    F.after_night(st, max(st["nights"]))
    assert st["verdicts"]["Q1"]["status"] == "stop" and st["interim"][0]["n"] == 250
    st = _state([30 + (k % 3) for k in range(250)])
    F.after_night(st, max(st["nights"]))
    assert not st["verdicts"] and st["interim"][0]["n"] == 250
    st = _state([30 + (k % 3) for k in range(249)])
    F.after_night(st, max(st["nights"]))
    assert not st["interim"]


def _grow(st, start, n, pts_of):
    """start から暦の日を1日ずつ足し、そのたびに after_night（本番と同じ順）。pts_of(日付)＝費用後の点"""
    d = dt.date.fromisoformat(start)
    for _ in range(n):
        k = d.isoformat()
        st["nights"][k] = {"e": 50000.0, "em": 944, "x": 50000.0 + pts_of(d) + F.COST, "xm": 525, "s1": None}
        F.after_night(st, k)
        d += dt.timedelta(1)
    return st


def test_monday_q2():
    mon = lambda d: d.weekday() == 0                                                     # noqa: E731
    st = _state([10, -5, 20, 0, 7, 3, 1, 8, 9])                                         # 12-14（月）から9日＝月曜は 12-14・12-21
    m2, m3 = F.measure(st, q="Q2"), F.measure(st, q="Q3")
    assert m2["n"] == 2 and abs(m2["pts"] - (10 + 8) / 2) < 1e-9 and F.measure(st)["n"] == 9
    assert m3["n"] == 5 and abs(m3["pts"] - (10 - 5 + 20 + 8 + 9) / 5) < 1e-9          # 月・火・水（12-14〜16・21・22）
    # 月曜だけマイナス・ほかはプラス：月曜の晩 50晩で Q2 だけ止まる・Q1 は 250晩の見張りを通って続く
    st = _grow(F.empty_state(), F.FWD_START, 7 * 50, lambda d: (-30 + d.day % 3) if mon(d) else (40 + d.day % 3))
    assert set(st["verdicts"]) == {"Q2"} and st["verdicts"]["Q2"]["n"] == 50 and not F.done(st)
    assert [(x["q"], x["n"]) for x in st["interim"] if x["q"] != "Q4"] == [("Q1", 250), ("Q2", 50)]   # Q3 は 350日で 150晩＝まだ届かない
    assert [x["n"] for x in st["interim"] if x["q"] == "Q4"] == [250] and "Q4" not in st["verdicts"]
    frozen = F.measure(st, q="Q2")
    _grow(st, "2027-12-01", 14, lambda d: 900.0)                                        # 止まった後の晩は Q2 に入らない
    assert F.measure(st, q="Q2") == frozen and F.measure(st)["n"] == 7 * 50 + 14
    # 月曜がプラスなら 50・100晩で止めない（早く決めない）
    st = _grow(F.empty_state(), F.FWD_START, 7 * 100, lambda d: 30 + d.day % 3)
    assert not st["verdicts"] and [x["n"] for x in st["interim"] if x["q"] == "Q2"] == [50, 100]


def test_no_thursday_q3():
    # 月・火・水がマイナス・ほかはプラス：Q2 は 50晩・Q3 は 200晩で止まり、Q1 は続く
    st = _grow(F.empty_state(), F.FWD_START, 7 * 67, lambda d: (-30 + d.day % 3) if d.weekday() <= 2 else 200.0)
    assert set(st["verdicts"]) == {"Q2", "Q3"} and st["verdicts"]["Q3"]["n"] == 200 and not F.done(st)
    assert [(x["q"], x["n"]) for x in st["interim"] if x["q"] != "Q4"] == [("Q1", 250), ("Q2", 50), ("Q3", 200)]
    assert all(dt.date.fromisoformat(k).weekday() <= 2 for k, *_ in F.values(st, q="Q3"))
    assert not any(dt.date.fromisoformat(k).weekday() == 3 for k, *_ in F.values(st, q="Q3"))


def _first_high(g, d, line):
    """売りの損切りの当たりを、何日分もの置き場で1分ずつ見て求める（道具とは別の書き方）"""
    a, b = S.session(d)
    for jm in range(a, b):
        u, m = O.slot(d, jm)
        k = g.pos[N.ymd(u)]
        if g.live[k, m] and g.B["h"][k, m] >= line - 1e-9:
            o = g.B["o"][k, m]
            return (float(o) if o >= line - 1e-9 else float(line)), jm, bool(o >= line - 1e-9)
    return None


def test_short_stop_line():
    first = dt.date(2026, 12, 13)
    thu1, thu2, late = dt.date(2026, 12, 17), dt.date(2026, 12, 24), dt.date(2026, 12, 30)   # 木・木・水（12-31 は休み）
    # 木 12-17＝21:00 に足の中で上げる・木 12-24＝23:20 に窓で上げる・水 12-30＝夜間立会の後の 7:00 に上げる（線は守れない）
    drops = {thu1: (720, -1000.0, False), thu2: (860, -1000.0, True), late: (1320, -1000.0, False)}
    files, g = world(first, 20, drops=drops)
    for d, (m, _, gap) in drops.items():
        got = F.night_prices(d, getter_of(files))
        e, x = O.point(g, "E", d, d + dt.timedelta(1)), O.point(g, "X", d, d + dt.timedelta(1))
        line = e[0] * (1 + F.STOP_PCT / 100)
        want = _first_high(g, d, line)
        assert got[:4] == (e[0], e[1], x[0], x[1]) and got[5] == want, (d, got, want)
        if d == late:
            assert want is None and x[0] > line                                     # 朝に線より上で寄る＝売りの線は効かない
        else:
            assert want[1] == m + O.JST and want[2] == gap and (want[0] == line) != gap
    with registered() as tmp:
        st = run(tmp, dt.datetime(2026, 12, 26, 3, 0, tzinfo=UTC), files)
    r1, r2 = st["nights"]["2026-12-17"], st["nights"]["2026-12-24"]
    assert r1["s1s"][1:] == [720 + O.JST, False] and r2["s1s"][1:] == [860 + O.JST, True]
    assert "s1s" not in st["nights"]["2026-12-16"]                                  # 売りの記録は木曜の晩だけ
    assert abs(F.night_pts(r2, stop=True, short=True) - (r2["e"] - (r2["s1s"][0] + 5.0) - 1.0)) < 1e-9
    assert F.night_pts(r1, short=True) == r1["e"] - r1["x"] - 1.0 < -500             # 上げた晩は売りが負ける


def test_thursday_short_q4():
    st = _state([10, -5, 20, 30, 7, 3, 1, 8, 9, 4, -40])          # 12-14（月）〜12-24（木）
    for k in ("2026-12-17", "2026-12-24"):
        st["nights"][k]["s1s"] = None
    st["nights"]["2026-12-24"]["s1s"] = [50500.0, 1200, False]
    q4, th = {k: pc for k, pc, *_ in F.values(st, q="Q4")}, F.measure(st, q="thu_short")
    assert abs(q4["2026-12-17"] * 50000 - (-30 - 2 * F.COST)) < 1e-6 and abs(q4["2026-12-14"] * 50000 - 10) < 1e-6
    assert th["n"] == 2 and abs(th["pts"] - ((-30 - 2) + (40 - 2)) / 2) < 1e-9
    ths = F.measure(st, stop=True, q="thu_short")
    assert ths["stopped"] == 1 and abs(ths["pts"] - ((-32) + (50000 - 50505 - 1)) / 2) < 1e-9
    assert F.measure(st, q="Q4")["n"] == F.measure(st)["n"] == 11


def test_keep_counting_until_all_decided():
    files, _ = world(dt.date(2026, 12, 6), 30)
    with registered() as tmp:
        p = os.path.join(tmp, "st.json")
        v = {"decided_on": "2026-12-13", "status": "stop", "reason": "✕ 試し", "n": 0, "mean": None, "lo": None, "hi": None}
        one = dict(F.empty_state(), verdicts={"Q1": v})
        with open(p, "w", encoding="utf-8") as f:
            json.dump(one, f)
        st = run(tmp, dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC), files, state=p)
        assert st["progress"] == {"Q1": 0, "Q2": 2, "Q3": 6, "Q4": 8} and len([k for k in st["nights"] if "e" in st["nights"][k]]) == 8
        two = dict(one, verdicts={"Q1": v, "Q2": v})                     # Q3 だけ残っていても数え続ける
        with open(p, "w", encoding="utf-8") as f:
            json.dump(two, f)
        st = run(tmp, dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC), files, state=p)
        assert st["progress"] == {"Q1": 0, "Q2": 0, "Q3": 6, "Q4": 8}
        three = dict(one, verdicts={"Q1": v, "Q2": v, "Q3": v})         # Q4 だけ残っていても数え続ける
        with open(p, "w", encoding="utf-8") as f:
            json.dump(three, f)
        st = run(tmp, dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC), files, state=p)
        assert st["progress"] == {"Q1": 0, "Q2": 0, "Q3": 0, "Q4": 8}
        three = dict(one, verdicts={"Q1": v, "Q2": v, "Q3": v, "Q4": v})  # すべて決まったら数えない
        with open(p, "w", encoding="utf-8") as f:
            json.dump(three, f)
        st = run(tmp, dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC), files, state=p)
        assert not st["nights"] and st["progress"] == {"Q1": 0, "Q2": 0, "Q3": 0, "Q4": 0}


def test_time_up_once():
    files, _ = world(dt.date(2026, 12, 6), 30)
    saved = F.YEARS
    try:
        F.YEARS = 0                                                  # 開始の日に3年が来た形
        with registered() as tmp:
            st = run(tmp, dt.datetime(2027, 1, 5, 3, 0, tzinfo=UTC), files)
            assert st["verdicts"]["Q1"]["decided_on"] == st["verdicts"]["Q2"]["decided_on"] == st["verdicts"]["Q3"]["decided_on"] == st["verdicts"]["Q4"]["decided_on"] == F.FWD_START
            assert not [k for k in st["nights"] if "e" in st["nights"][k]]
            again = run(tmp, dt.datetime(2027, 1, 6, 3, 0, tzinfo=UTC), files)
            assert again["verdicts"] == st["verdicts"]
    finally:
        F.YEARS = saved


def test_guards():
    files, _ = world(dt.date(2026, 12, 6), 10)
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, F.PREREG), "w", encoding="utf-8") as f:
            f.write("指紋なし\n")
        try:
            run(tmp, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files)
            raise AssertionError("指紋が無いのに数えた")
        except SystemExit:
            pass
    with registered() as tmp:
        p = os.path.join(tmp, "st.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(dict(F.empty_state(), fwd_start="2026-12-01"), f)
        try:
            run(tmp, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files, state=p)
            raise AssertionError("開始日の違う記録を上書きした")
        except SystemExit:
            pass
        # 追記①の前の記録（損切りの線が無い）：数えた晩が無ければ線を足して続ける・あれば上書きしない
        old = F.empty_state()
        for k in ("stop_read_pct", "slip_pts"):
            old.pop(k)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(dict(old, nights={"2026-12-12": {"skip": "土曜"}}), f)
        st = run(tmp, dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC), files, state=p)
        assert st["stop_read_pct"] == F.STOP_PCT and st["slip_pts"] == F.SLIP and "s1" in st["nights"]["2026-12-14"]
        with open(p, "w", encoding="utf-8") as f:
            json.dump(dict(old, nights={"2026-12-14": {"e": 1.0, "em": 1, "x": 1.0, "xm": 1}}), f)
        try:
            run(tmp, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files, state=p)
            raise AssertionError("数えた晩のある古い記録に損切りの線を足した")
        except SystemExit:
            pass
        # 追記②の前の記録（Q1 だけ）：数えた晩が無ければ Q2 を足す・あれば上書きしない
        q1 = dict(F.empty_state(), titles={"Q1": F.TITLES["Q1"]})
        with open(p, "w", encoding="utf-8") as f:
            json.dump(q1, f)
        st = run(tmp, dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC), files, state=p)
        assert st["titles"] == F.TITLES and st["progress"] == {"Q1": 2, "Q2": 1, "Q3": 2, "Q4": 2}   # 月曜 12-14 と火曜 12-15
        # 追記③の前の記録（Q1・Q2）：数えた晩が無ければ Q3 を足す
        q12 = dict(F.empty_state(), titles={"Q1": F.TITLES["Q1"], "Q2": F.TITLES["Q2"]})
        with open(p, "w", encoding="utf-8") as f:
            json.dump(q12, f)
        st = run(tmp, dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC), files, state=p)
        assert st["titles"] == F.TITLES and st["progress"]["Q3"] == 2
        q123 = dict(F.empty_state(), titles={k: F.TITLES[k] for k in ("Q1", "Q2", "Q3")})   # 追記④の前の記録（Q1〜Q3）
        with open(p, "w", encoding="utf-8") as f:
            json.dump(q123, f)
        st = run(tmp, dt.datetime(2026, 12, 16, 3, 0, tzinfo=UTC), files, state=p)
        assert st["titles"] == F.TITLES and st["progress"]["Q4"] == 2
        with open(p, "w", encoding="utf-8") as f:
            json.dump(dict(q12, nights={"2026-12-14": {"e": 1.0, "em": 1, "x": 1.0, "xm": 1, "s1": None}}), f)
        try:
            run(tmp, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files, state=p)
            raise AssertionError("数えた晩のある Q1・Q2 の記録に Q3 を足した")
        except SystemExit:
            pass
        with open(p, "w", encoding="utf-8") as f:
            json.dump(dict(q1, nights={"2026-12-14": {"e": 1.0, "em": 1, "x": 1.0, "xm": 1, "s1": None}}), f)
        try:
            run(tmp, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files, state=p)
            raise AssertionError("数えた晩のある Q1 だけの記録に Q2 を足した")
        except SystemExit:
            pass
        with open(p, "w", encoding="utf-8") as f:
            json.dump(dict(F.empty_state(), stop_read_pct=2.0), f)
        try:
            run(tmp, dt.datetime(2026, 12, 18, 3, 0, tzinfo=UTC), files, state=p)
            raise AssertionError("損切りの線の違う記録を上書きした")
        except SystemExit:
            pass


def test_render():
    files, _ = world(dt.date(2026, 12, 6), 20)
    with registered() as tmp:
        run(tmp, dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC), files)
        md = open(os.path.join(tmp, "out.md"), encoding="utf-8").read()
    for w in ("NR10F", "投資助言ではありません", "紙の上で数えるだけ", "2029-12-14", "250・500晩", "費用14点", "2026-12-14",
              "1％ の損切り（読むだけ）", "判定しない", "切られた晩", "サーキットブレーカー", "4,908点", "いちばん深い落ち込み",
              "## Q2 月曜の晩だけ", "50・100晩", "4,088点", "| 月（Q2・Q3） |", "| 火（Q3） |", "| 木（Q4 は売り） |", "売り（Q4・", "NR9F の腕 A1", "追記②",
              "## Q3 木曜の晩を外す", "200・400晩", "+12.8点", "追記③",
              "## Q4 木曜の晩だけ売り", "木曜の晩の売りだけ（読むだけ）", "1％ **上**", "+10.1点", "追記④"):
        assert w in md, w


def test_registration():
    text = open(os.path.join(ROOT, "PILLAR_PREREG.md"), encoding="utf-8").read()
    i = text.find("## NR10F ")
    assert i >= 0 and F.code_sha()[:12] in text[i:], "PILLAR_PREREG.md に NR10F の節と道具の指紋"
    import re
    last = max(re.findall(r"### NR10F 追記([①②③④⑤⑥⑦⑧⑨])", text))       # 出力の1行目の案内が、いちばん新しい追記まで書いてある
    assert F.ADDENDA.endswith(f"「NR10F 追記{last}」"), (F.ADDENDA, last)
    wf = open(os.path.join(ROOT, ".github", "workflows", "nikkei-nr10-forward.yml"), encoding="utf-8").read()
    for w in ("nikkei_nr10_forward.py", "tests/test_nikkei_nr10_forward.py", "nikkei-nr10-forward.json", "verified_list.py", "schedule"):
        assert w in wf, w
    import check_site_consistency as C
    import verified_list as V
    import check_automation_health as H
    assert {"nikkei-nr10-forward.json", "nikkei-nr10-forward.md"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "nikkei-nr10-forward.json" for s in V.SOURCES)
    assert "nikkei-nr10-forward.yml" in open(H.__file__, encoding="utf-8").read()
    assert "NR10_FWD" in open(os.path.join(ROOT, "research_map.py"), encoding="utf-8").read()
    assert "nikkei-nr10-forward.yml" in open(os.path.join(ROOT, "RESEARCH_LABS.md"), encoding="utf-8").read()


if __name__ == "__main__":
    bad = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except Exception as ex:  # noqa: BLE001
                bad += 1
                print("FAIL", name, repr(ex))
    sys.exit(1 if bad else 0)
