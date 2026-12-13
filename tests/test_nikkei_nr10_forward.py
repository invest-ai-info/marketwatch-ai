# -*- coding: utf-8 -*-
"""NR10F（nikkei_nr10_forward.py）のテスト。2026-12-13 新設。値動きは作り物。

確かめること＝①1晩のファイル（UTC の日 d）から取った入る値・出る値が、NR10 の point を何日分もの置き場で読んだ値とまったく同じ
（15:15／15:45 の引け・動いていない足を飛ばす）②平日の晩だけ数える（金曜と連休の前は持たない）・登録より前の晩は数えない
③値がまだ無ければ待ち、10日を過ぎたら「数えなかった晩」・一度記録した晩は数え直さない ④3年で1回だけ判定・250／500晩は
はっきりマイナスのときだけ止める・プラスの側で早く決めない ⑤登録の文に指紋が無ければ数えない・開始日の違う記録は上書きしない
⑥出力の形 ⑦登録（事前登録・ワークフロー・SYNC禁忌・検証済みリスト・研究の地図・見張り番）。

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
import nikkei_nr10_forward as F  # noqa: E402

UTC = dt.timezone.utc
HOL = {dt.date(2026, 12, 31), dt.date(2027, 1, 1), dt.date(2027, 1, 11)}


def closed(d):
    return d.weekday() >= 5 or (d.month, d.day) in ((12, 31), (1, 1), (1, 2), (1, 3)) or d in HOL


def day_arrays(seed, dead=()):
    """1つの UTC の日の作り物の 1440本（dead の分は値が無い）"""
    r = np.random.default_rng(seed)
    c = 50000 + np.cumsum(r.normal(0, 8, O.M_DAY)).round(1)
    o = np.concatenate([[c[0]], c[:-1]])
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


def world(first, n, dead=None, skip=()):
    """first からの UTC の日（土曜は無い）の作り物 → (ファイル, 何日分もの Grid)"""
    dead = dead or {}
    files, rows = {}, []
    d = first
    while len(rows) < n:
        if d.weekday() != 5:
            arr = day_arrays(N.ymd(d), dead.get(d, ()))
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
        assert got == (e[0], e[1], x[0], x[1]), (got, e, x)
        assert e[1] == close - 3 and x[1] == O.OPEN + 1              # 動いた足まで戻る・進む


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


def test_time_up_once():
    files, _ = world(dt.date(2026, 12, 6), 30)
    saved = F.YEARS
    try:
        F.YEARS = 0                                                  # 開始の日に3年が来た形
        with registered() as tmp:
            st = run(tmp, dt.datetime(2027, 1, 5, 3, 0, tzinfo=UTC), files)
            assert st["verdicts"]["Q1"]["decided_on"] == F.FWD_START and not [k for k in st["nights"] if "e" in st["nights"][k]]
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


def test_render():
    files, _ = world(dt.date(2026, 12, 6), 20)
    with registered() as tmp:
        run(tmp, dt.datetime(2026, 12, 25, 3, 0, tzinfo=UTC), files)
        md = open(os.path.join(tmp, "out.md"), encoding="utf-8").read()
    for w in ("NR10F", "投資助言ではありません", "紙の上で数えるだけ", "2029-12-14", "250・500晩", "費用14点", "2026-12-14"):
        assert w in md, w


def test_registration():
    text = open(os.path.join(ROOT, "PILLAR_PREREG.md"), encoding="utf-8").read()
    i = text.find("## NR10F ")
    assert i >= 0 and F.code_sha()[:12] in text[i:], "PILLAR_PREREG.md に NR10F の節と道具の指紋"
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
