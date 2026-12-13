# -*- coding: utf-8 -*-
"""NR12（nikkei_overnight_size_lab.py）のテスト。2026-12-13 新設。値動きは作り物。

確かめること＝①1晩の損益（費用の前）が NR10F の night_pts と同じ（買い・木曜の売り・1％ の損切り）②売りの 1％ 上の損切りの当たりが、
何日分もの置き場を1分ずつ見た値と同じ（足の中・窓）③100万円から回す計算（単位の切り捨て・増えた分を回す・落ち込み・2倍・1単位のまま・
期間の区切り）④選び方（増え方÷落ち込み・同じなら落ち込みの小さいほう・プラスの形だけ）⑤check → run を1回だけ・check は損益を出さない
⑥登録（事前登録・ワークフロー・SYNC禁忌）。

実行:  python tests/test_nikkei_overnight_size_lab.py
"""
import contextlib
import datetime as dt
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_overnight_lab as O  # noqa: E402
import nikkei_overnight_stop_lab as S  # noqa: E402
import nikkei_nr10_forward as F  # noqa: E402
import nikkei_overnight_size_lab as M  # noqa: E402
import test_nikkei_overnight_lab as T  # noqa: E402

D = dt.date


@contextlib.contextmanager
def patched(mod, **kw):
    saved = {k: getattr(mod, k) for k in kw}
    for k, v in kw.items():
        setattr(mod, k, v)
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(mod, k, v)


@contextlib.contextmanager
def raises(exc):
    try:
        yield
    except exc:
        return
    raise AssertionError(f"{exc.__name__} が出なかった")


def flow():
    days = T.utc_range(D(2024, 9, 1), D(2025, 1, 31))
    g = T.make_grid(days, seed=11)
    tse = T.tse_between(D(2024, 9, 2), D(2025, 1, 31), holidays={D(2024, 9, 16), D(2024, 9, 23), D(2024, 10, 14), D(2024, 11, 4),
                                                                 D(2024, 12, 31), D(2025, 1, 1), D(2025, 1, 2), D(2025, 1, 3)})
    return g, sorted(tse)


def scan_high(g, d, line):
    """売りの損切りの当たりを1分ずつ見て求める（道具とは別の書き方）"""
    a, b = S.session(d)
    for jm in range(a, b):
        u, m = O.slot(d, jm)
        k = g.pos.get(N.ymd(u))
        if k is not None and g.live[k, m] and g.B["h"][k, m] >= line - 1e-9:
            o = g.B["o"][k, m]
            return (float(o) if o >= line - 1e-9 else float(line)), jm, bool(o >= line - 1e-9)
    return None


def test_prereg_and_constants():
    text = open(os.path.join(ROOT, "PILLAR_PREREG.md"), encoding="utf-8").read()
    i = text.find("## NR12 ")
    assert i >= 0 and M.code_sha()[:12] in text[i:], "PILLAR_PREREG.md に NR12 の節と道具の指紋"
    assert M.START_YEN == 1_000_000 and M.YEN_PER_PT == 10 and M.LEV == 1.0 and M.COSTS == {"cfd": 14.0, "fut": 1.0}
    assert M.PICK_COST == "cfd" and S.LEVELS[M.STOP_K] == 1.0 and M.SLIP == 5.0 and M.NR11_CTX == "995f4e450c4d"
    assert len(M.FORMS) == 8 and M.CODE_FILES[1:] == F.CODE_FILES


def test_same_nights_and_pts_as_nr10f():
    g, tse = flow()
    rows = M.nights(g, tse)
    thu = [r for r in rows if r["wd"] == 3]
    # 2つの木曜の晩に上げを入れる：足の中（20:00 に高値が 2％ 上）・窓（21:00 の始値が 2％ 上）
    for r, m_jst, gap in ((thu[2], 20 * 60, False), (thu[5], 21 * 60, True)):
        u, m = O.slot(r["d"], m_jst)
        k = g.pos[N.ymd(u)]
        up = r["E"][0] * 1.02
        g.B["h"][k, m] = up
        if gap:
            g.B["o"][k, m] = up
        g.live[k, m] = True
    sh = M.short_hits(g, rows)
    assert set(sh) == {r["d"] for r in thu}
    for r in thu:
        assert sh[r["d"]] == scan_high(g, r["d"], r["E"][0] * 1.01), r["d"]
    assert sh[thu[2]["d"]][2] is False and sh[thu[5]["d"]][2] is True and sh[thu[5]["d"]][0] > thu[5]["E"][0] * 1.01
    n = 0
    for r in rows:
        rec = {"e": r["E"][0], "x": r["X"][0], "s1": r["hits"][M.STOP_K]}
        if r["wd"] == 3:
            rec["s1s"] = sh[r["d"]]
        for q, stop in M.FORMS:
            if not F.in_q(r["d"].isoformat(), q):
                continue
            want = F.night_pts(rec, cost=0.0, stop=stop, short=F.is_short(r["d"].isoformat(), q))
            assert abs(M.gross(r, q, stop, sh)[0] - want) < 1e-9, (r["d"], q, stop)
            n += 1
    assert n > 300


def _row(d, e, x, hit=None):
    hits = [None] * len(S.LEVELS)
    hits[M.STOP_K] = hit
    return {"d": d, "n": d + dt.timedelta(1), "wd": d.weekday(), "kind": "weekday", "E": (e, 944), "X": (x, 525), "hits": hits}


def test_simulate_math():
    rows = [_row(D(2025, 1, 6), 40000.0, 40400.0), _row(D(2025, 1, 7), 40000.0, 39800.0), _row(D(2025, 1, 9), 40000.0, 39600.0)]
    a = M.simulate(rows, "Q1", False, {}, 0.0)
    # 100万÷(4万×10)＝2単位：+400点×20円＝+8,000 → 2単位：−200点 → −4,000 → 2単位：−400点 → −8,000
    assert a["final"] == 996_000 and a["units_min"] == a["units_max"] == 2 and a["nights"] == 3
    assert abs(a["mdd"] - 12_000 / 1_008_000) < 1e-5 and a["year_end"] == {"2025": 996_000} and a["win"] == round(1 / 3, 4)
    b = M.simulate(rows, "Q4", False, {}, 0.0)                     # 木曜（1-9）は売り＝+8,000
    assert b["final"] == 1_012_000
    c = M.simulate(rows, "Q1", False, {}, 14.0)                    # 費用 14点×20円×3晩
    assert c["final"] == 996_000 - 3 * 2 * 10 * 14
    assert M.simulate(rows, "Q1", False, {}, 0.0, lev=2.0)["units_min"] == 5
    assert M.simulate(rows, "Q1", False, {}, 0.0, compound=False)["final"] == 1_000_000 + 10 * (400 - 200 - 400)
    assert M.simulate(rows, "Q2", False, {}, 0.0)["nights"] == 1   # 月曜だけ
    assert M.simulate(rows, "Q1", False, {}, 0.0, d0=D(2025, 1, 7), d1=D(2025, 1, 8))["nights"] == 1
    stop = [_row(D(2025, 1, 6), 40000.0, 39000.0, hit=(39600.0, 1200, False))]
    assert M.simulate(stop, "Q1", True, {}, 0.0)["final"] == 1_000_000 + 2 * 10 * (39600 - 5 - 40000)
    assert M.simulate(stop, "Q1", False, {}, 0.0)["final"] == 1_000_000 - 2 * 10 * 1000


def test_pick():
    t = {"Q1": {"cagr": 0.10, "mdd": 0.20, "mar": 0.5}, "Q2": {"cagr": 0.06, "mdd": 0.10, "mar": 0.6},
         "Q3": {"cagr": 0.12, "mdd": 0.20, "mar": 0.6}, "Q4": {"cagr": -0.01, "mdd": 0.001, "mar": -10.0}}
    assert M.pick(t) == "Q2"                                       # 同じ 0.6 なら落ち込みの小さいほう
    assert M.pick({"Q1": {"cagr": -0.1, "mdd": 0.3, "mar": -0.3}}) is None
    assert M.unkey(M.key("Q4", True)) == ("Q4", True) and M.unkey(M.key("Q2", False)) == ("Q2", False)


def write_prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## NR12 日経225（2026-12-13 登録）\n道具の指紋 `{M.code_sha()[:12]}`\n")


def test_check_then_run_once():
    g, tse = flow()
    ctx10 = O.ctx_sha(O.measure(g, O.nights(tse)))
    ctx11 = S.ctx_sha(S.build(g, tse), ctx10)
    with tempfile.TemporaryDirectory() as tmp, patched(M, NR11_CTX=ctx11, MIN_NIGHTS=10):
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        kw = dict(root=tmp, out_json=oj, out_md=om)
        with raises(SystemExit):
            M.evaluate("check", g, tse, **kw)                       # 登録の文が無い
        write_prereg(tmp)
        with raises(SystemExit):
            M.evaluate("run", g, tse, **kw)                         # check がまだ
        d = M.evaluate("check", g, tse, **kw)
        assert d["stage"] == "checked", d.get("stops")
        txt = json.dumps(d, ensure_ascii=False)
        for w in ('"final"', '"cagr"', '"mdd"', '"result"'):
            assert w not in txt, w                                  # check は損益を出さない
        c = d["counts"]
        assert c["Q1"]["nights"] == c["Q3"]["nights"] + c["Q4"]["short"] and c["Q4"]["nights"] == c["Q1"]["nights"]
        assert c["Q2"]["short"] == c["Q3"]["short"] == 0 and c["Q1"]["first_units"] >= 1
        d = M.evaluate("run", g, tse, **kw)
        assert d["stage"] == "done", d.get("note")
        res = d["result"]
        assert set(res["table"]) == {"cfd", "fut"} and len(res["table"]["cfd"]) == 8
        assert res["pick"] is None or res["pick"] in res["table"]["cfd"]
        md = open(om, encoding="utf-8").read()
        for w in ("8通り：費用 14点（CFD）", "8通り：費用 1点", "選ばれた形", "投資助言ではありません", "借りない"):
            assert w in md, w
        with raises(SystemExit):
            M.evaluate("run", g, tse, **kw)                         # 1回だけ
    with tempfile.TemporaryDirectory() as tmp:
        write_prereg(tmp)
        d = M.evaluate("check", g, tse, root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"))
        assert d["stage"] == "check_stopped" and any(s.startswith("(a)") for s in d["stops"])   # NR11 と晩の並びが違う


def test_registration():
    wf = open(os.path.join(ROOT, ".github", "workflows", "nikkei-overnight-size-lab.yml"), encoding="utf-8").read()
    for w in ("nikkei_overnight_size_lab.py", "tests/test_nikkei_overnight_size_lab.py", "nkn-bars-", "nikkei-overnight-size-lab.json",
              "workflow_dispatch", "group: nikkei-overnight-size-lab"):
        assert w in wf, w
    import check_site_consistency as C
    assert {"nikkei-overnight-size-lab.json", "nikkei-overnight-size-lab.md"} <= set(C.SYNC_FORBIDDEN)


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
