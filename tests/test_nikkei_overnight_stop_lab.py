# -*- coding: utf-8 -*-
"""NR11（nikkei_overnight_stop_lab.py）のテスト。2026-12-13 新設。値動きは作り物。

確かめること＝①登録の文と定数 ②夜間立会の時刻（16:30／17:00 の始まり・5:30／6:00 の終わり・立会の無かった晩）と UTC のファイルの分
③損切りは夜間立会の間の動いた足だけで当たる（引けのあと・立会の前と終わったあとの下げでは当たらない）・窓なら始値・そうでなければ損切りの値
④費用後の点（なし＝NR10 と同じ・損切り＝値−滑り−入る値−手数料）⑤期待値と損失の数字（落ち込み・下位5％）⑥Q1 の関門（0.05÷7・3つの2年）
⑦check は損益を出さず・NR10 と晩の並びが違えば止まる → run は1回だけ ⑧点検に渡す取引（r は損切りの値で出た晩だけ）⑨ワークフローと登録。

実行:  python tests/test_nikkei_overnight_stop_lab.py
"""
import contextlib
import datetime as dt
import json
import math
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_random_lab as N  # noqa: E402
import nikkei_overnight_lab as O  # noqa: E402
import nikkei_overnight_stop_lab as S  # noqa: E402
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


def flat_grid(days, price=40000.0):
    """UTC の日ごとに 1440本・全部動いた足・値は一定（始値＝終値＝price・高値＋1・安値−1）"""
    g = T.make_grid(days, price=lambda base: np.full(base.shape, price))
    return g


def set_bar(g, d_utc, m, o=None, lo=None, c=None):
    k = g.pos[N.ymd(d_utc)]
    if o is not None:
        g.B["o"][k, m] = o
    if c is not None:
        g.B["c"][k, m] = c
    if lo is not None:
        g.B["l"][k, m] = lo
        g.B["h"][k, m] = max(g.B["h"][k, m], lo + 1)
    g.live[k, m] = True


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## NR11 " in text
    sec = text.split("## NR11 ")[1].split("\n## ")[0]
    assert S.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert S.CODE_FILES == ("nikkei_overnight_stop_lab.py", "nikkei_overnight_lab.py", "nikkei_random_lab.py")
    assert S.LEVELS == (0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0)
    assert (S.FEE, S.SLIP, S.SLIP_READ, S.MIN_N, S.ALPHA, S.MAX_EMPTY) == (1.0, 5.0, (0.0, 10.0), 500, 0.05, 0.02)
    assert (S.N_START_OLD, S.N_START_NEW, S.N_END_OLD, S.N_END_NEW) == (990, 1020, 1770, 1800)
    assert S.END_SWITCH == D(2021, 9, 21) and S.NO_SESSION == {D(2021, 9, 17)} and S.NR10_CTX == "7a595de1e0f0"
    for w in ("0.25", "0.5", "0.75", "1.5", "3％", "なし", "夜間立会", "16:30", "17:00", "5:30", "6:00", "2021-09-21", "2024-11-05",
              "2021-09-17", "窓", "滑り", "5点", "呼値", "0.05÷7", "3つの2年", "いちばん深い落ち込み", "下位5％", "曜日", "月", "金曜",
              "NR10", "NR10F", "数え直し", "check", "1回だけ", "読むだけ", "A2", "Dukascopy", "35", "前向き"):
        assert w in sec, w


def test_session_hours_and_utc_minutes():
    assert S.session(D(2021, 9, 16)) == (990, 1770)          # 16:30〜5:30
    assert S.session(D(2021, 9, 17)) is None                 # 立会なし
    assert S.session(D(2021, 9, 21)) == (990, 1800)          # 16:30〜6:00
    assert S.session(D(2024, 11, 1)) == (990, 1800)
    assert S.session(D(2024, 11, 5)) == (1020, 1800)         # 17:00〜6:00
    g = flat_grid(T.utc_range(D(2024, 11, 3), D(2024, 11, 7)))
    o, lo, live, a = S.window(g, D(2024, 11, 5))
    assert a == 1020 and len(o) == 1800 - 1020                 # 17:00 JST＝8:00 UTC（480分）〜 5:59 JST＝20:59 UTC
    k = g.pos[N.ymd(D(2024, 11, 5))]
    g.B["o"][k, 480] = 1.0
    g.B["o"][k, 1259] = 2.0
    o, lo, live, a = S.window(g, D(2024, 11, 5))
    assert o[0] == 1.0 and o[-1] == 2.0
    g = flat_grid(T.utc_range(D(2021, 9, 12), D(2021, 9, 18)))
    o, lo, live, a = S.window(g, D(2021, 9, 16))
    assert a == 990 and len(o) == 1770 - 990


def test_stop_hits_only_inside_the_night_session():
    days = T.utc_range(D(2024, 11, 3), D(2024, 11, 8))
    d = D(2024, 11, 6)                                        # 水曜（新しい時刻：引け 15:45・夜間立会 17:00〜6:00）
    g = flat_grid(days, 40000.0)
    stop = 40000.0 * (1 - 0.5 / 100)                          # 39,800
    set_bar(g, d, 16 * 60 + 30 - 540, lo=39000.0)             # 16:30 JST（引けのあと・立会の前）の下げ＝当たらない
    assert S.first_hit(S.window(g, d), stop) is None
    set_bar(g, d, 1260, lo=39000.0)                           # 次の朝 6:00 JST の足（21:00 UTC）＝立会の後＝当たらない
    assert S.first_hit(S.window(g, d), stop) is None
    set_bar(g, d, 20 * 60 - 540, lo=39790.0)                  # 20:00 JST に安値が損切りより下＝損切りの値で
    assert S.first_hit(S.window(g, d), stop) == (stop, 20 * 60, False)
    set_bar(g, d, 19 * 60 - 540, o=39500.0, lo=39400.0)       # その前の 19:00 に始値がすでに下＝窓＝始値で
    assert S.first_hit(S.window(g, d), stop) == (39500.0, 19 * 60, True)
    T.dead(g, d, 19 * 60 - 540, nan=True)                     # 値の無い足は飛ばす
    assert S.first_hit(S.window(g, d), stop) == (stop, 20 * 60, False)
    assert S.first_hit(None, stop) is None                    # 立会の無かった晩は当たらない
    old = flat_grid(T.utc_range(D(2021, 9, 12), D(2021, 9, 18)), 40000.0)
    set_bar(old, D(2021, 9, 16), 1235, lo=39000.0)
    assert S.first_hit(S.window(old, D(2021, 9, 16)), stop) is None        # 5:35 JST（20:35 UTC）＝5:30 で終わった頃の晩
    set_bar(old, D(2021, 9, 16), 1229, lo=39000.0)                         # 5:29 JST＝当たる
    assert S.first_hit(S.window(old, D(2021, 9, 16)), stop) == (stop, 1769, False)
    assert S.window(old, D(2021, 9, 17)) is None


def _rows(spec):
    """(入る日, 入る値, 出る値, [段階ごとの (値, 分, 窓) か None]) → build と同じ形"""
    out = []
    for d, e, x, hits in spec:
        out.append({"d": d, "n": d + dt.timedelta(1), "kind": "weekday" if d.weekday() < 4 else "weekend", "wd": d.weekday(),
                    "E": (e, 944), "X": (x, 525), "live": 780, "hits": hits})
    return out


def test_nets_and_numbers():
    none7 = [None] * 7
    hit = [(39800.0, 1200, False)] + [None] * 6               # 0.25％ だけ当たる（ほかは当たらない）
    rows = _rows([(D(2025, 1, 6), 40000.0, 40100.0, none7), (D(2025, 1, 7), 40000.0, 39500.0, hit)])
    assert list(S.nets(rows, 0)) == [99.0, -501.0]                                   # なし＝NR10 と同じ
    assert list(S.nets(rows, 1)) == [99.0, 39800.0 - 5.0 - 40000.0 - 1.0]            # 損切り＝値−滑り−入る値−手数料
    assert list(S.nets(rows, 1, slip=0.0)) == [99.0, -201.0]
    sm = S.summary(np.array([100.0, -200.0, 50.0, -300.0]), np.full(4, 10000.0))
    assert sm["n"] == 4 and abs(sm["mean"] - (-0.875)) < 1e-9 and sm["worst"] == -3.0
    assert abs(sm["max_dd_pct"] - 4.5) < 1e-9 and abs(sm["max_dd_pts"] - 450.0) < 1e-9          # +1 → −1 → −0.5 → −3.5（山 1 から 4.5）
    assert sm["cvar5"] == -3.0 and sm["loss_2pct"] == 1 and sm["max_losing_streak"] == 1
    pr = S.paired([1.0, 2.0, 3.0], [0.0, 0.0, 0.0])
    assert pr["mean"] == 2.0 and abs(pr["t"] - 2.0 / (1.0 / math.sqrt(3))) < 1e-3
    det = S.stop_detail(rows, 1)
    assert det["stopped"] == 1 and det["gap"] == 0 and det["recovered"] == 0 and det["giveback_pts"] == -295.0
    det7 = S.stop_detail(rows, 7)
    assert det7["stopped"] == 0 and det7["morning_below"] == 0
    tb = S.by_level(rows)
    assert [x["name"] for x in tb] == list(S.LV_NAMES) and "vs_none" not in tb[0] and tb[1]["stopped"] == 1
    assert S.best_names(tb)["mean"] == "0.25％" and S.best_names(tb)["max_dd"] == "0.25％"


def _years(n_per, better_k=None, worse=False, seed=1):
    """3つの2年に晩を並べる。better_k の段階だけ、下げた晩を浅く切る（期待値が上がる形）"""
    rng = np.random.default_rng(seed)
    spec = []
    for y in (2021, 2022, 2023, 2024, 2025, 2026):
        d = D(y, 1, 5)
        for i in range(n_per):
            while d.weekday() > 3:
                d += dt.timedelta(1)
            mv = float(rng.normal(0, 300))
            hits = [None] * 7
            if better_k and mv < -150:
                hits[better_k - 1] = (40000.0 - 100.0, 1200, False)
            if worse and mv > 0:
                hits[0] = (40000.0 - 100.0, 1200, False)
            spec.append((d, 40000.0, 40000.0 + mv, hits))
            d += dt.timedelta(1)
    return _rows(spec)


def test_q1_gate():
    st, reason, top, res = S.judge_q1(_years(60, better_k=4))
    assert st == "plus" and top["name"] == "1％" and res[3]["pass"] and "✅" in reason and "0.05÷7" in reason
    st, reason, top, res = S.judge_q1(_years(60, worse=True))
    assert st == "stop" and not any(r["pass"] for r in res) and "✕" in reason
    assert len(res) == 7 and set(res[0]["blocks"]) == {"2021〜22", "2023〜24", "2025〜26"}


def flow():
    days = T.utc_range(D(2024, 9, 1), D(2025, 1, 31))
    g = T.make_grid(days, seed=11)
    tse = T.tse_between(D(2024, 9, 2), D(2025, 1, 31), holidays={D(2024, 9, 16), D(2024, 9, 23), D(2024, 10, 14), D(2024, 11, 4),
                                                                 D(2024, 12, 31), D(2025, 1, 1), D(2025, 1, 2), D(2025, 1, 3)})
    return g, tse


def write_prereg(tmp):
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## NR11 日経225先物（2026-12-13 登録）\n道具の指紋 `{S.code_sha()[:12]}`\n")


def test_check_then_run_once():
    g, tse = flow()
    ctx10 = O.ctx_sha(O.measure(g, O.nights(sorted(tse))))
    with tempfile.TemporaryDirectory() as tmp, patched(S, MIN_N=50, NR10_CTX=ctx10):
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        kw = dict(root=tmp, out_json=oj, out_md=om, log=lambda s: None)
        with raises(SystemExit):
            S.evaluate("check", g, tse, **kw)                       # 登録の文が無い
        write_prereg(tmp)
        with raises(SystemExit):
            S.evaluate("run", g, tse, **kw)                         # check がまだ
        d = S.evaluate("check", g, tse, **kw)
        assert d["stage"] == "checked", d.get("stops")
        txt = json.dumps(d, ensure_ascii=False)
        for w in ('"mean"', '"pts"', '"verdicts"', "max_dd"):
            assert w not in txt, w                                  # check は損益を出さない
        c = d["counts"]
        assert c["weekday"]["nights"] > 50 and c["weekday"]["empty"] == 0 and c["weekend"]["nights"] > 10
        assert set(c["weekday"]["by_weekday"]) == set("月火水木金") and c["weekday"]["by_weekday"]["金"] == 0
        md = open(om, encoding="utf-8").read()
        assert "check" in md and "損益は出さない" in md
        g2, _ = flow()
        k = g2.pos[N.ymd(tse[20])]
        g2.live[k, 600] = False                                     # 夜間立会の動いた足の数が check のときと違う
        with raises(SystemExit):
            S.evaluate("run", g2, tse, **kw)
        d = S.evaluate("run", g, tse, **kw)
        assert d["stage"] == "done", d.get("note")
        v = d["verdicts"]["Q1"]
        assert v["status"] in ("plus", "stop") and v["level"] in S.LV_NAMES[1:] and v["lo"] <= v["mean"] <= v["hi"]
        T_ = d["result"]["tables"]
        assert [x["name"] for x in T_["main"]] == list(S.LV_NAMES) and T_["main"][0]["n"] == v["n"]
        assert sum(T_["weekday"][w]["table"][0]["n"] for w in "月火水木") == v["n"]
        assert T_["weekday"]["金"]["table"][0]["n"] == c["weekend"]["nights"]
        assert set(T_["slip"]) == {"0", "10"} and set(T_["blocks"]) == {"2021〜22", "2023〜24", "2025〜26"}
        assert all(T_["main"][i]["stopped"] >= T_["main"][i + 1]["stopped"] for i in range(1, 7))   # 狭いほど多く切られる
        md = open(om, encoding="utf-8").read()
        for w in ("判定（Q1・1回だけ）", "曜日ごと", "月曜の晩", "金曜の晩", "滑りを変える", "投資助言ではありません"):
            assert w in md, w
        with raises(SystemExit):
            S.evaluate("run", g, tse, **kw)                         # 1回だけ
        aud = json.load(open(os.path.join(tmp, "recheck", "audits.json"), encoding="utf-8"))
        assert any("NR11" in k for k in aud)


def test_check_stops():
    g, tse = flow()
    with tempfile.TemporaryDirectory() as tmp, patched(S, MIN_N=50):
        write_prereg(tmp)
        d = S.evaluate("check", g, tse, root=tmp, out_json=os.path.join(tmp, "o.json"), out_md=os.path.join(tmp, "o.md"))
        assert d["stage"] == "check_stopped" and any(s.startswith("(c)") for s in d["stops"])   # NR10 と晩の並びが違う
    rows = [{"kind": "weekday", "live": 0 if i < 3 else 500, "wd": i % 4, "d": D(2025, 1, 6)} for i in range(100)]
    st = S.check_stops({"weekday": {"nights": 100, "empty_ratio": 0.03}}, S.NR10_CTX)
    assert any(s.startswith("(a)") for s in st) and any(s.startswith("(b)") for s in st)
    assert rows


def test_audit_rows():
    rows = _rows([(D(2025, 1, 6), 40000.0, 40100.0, [None] * 7),
                  (D(2025, 1, 7), 40000.0, 39500.0, [(39900.0, 20 * 60, False)] + [None] * 6),
                  (D(2025, 1, 8), 40000.0, 39500.0, [(39700.0, 17 * 60, True)] + [None] * 6)])
    a = S.audit_rows(rows, 1)
    assert [r["exit_reason"] for r in a] == ["TIME", "SL", "GAP"]
    assert a[0]["exit_time"] == "2025-01-07T08:45:00+09:00" and a[0]["entry_time"] == "2025-01-06T15:45:00+09:00"
    assert a[1]["exit_time"] == "2025-01-07T20:00:00+09:00" and a[1]["stop_price"] == 39900.0
    assert abs(a[1]["r"] - (39900.0 - 5 - 40000.0 - 1) / 100.0) < 1e-9
    assert "r" not in a[0] and "r" not in a[2] and "stop_price" not in a[2]
    assert abs(a[1]["net"] - ((39900 - 40000) / 40000 * 100 - 6 / 40000 * 100)) < 1e-6


def test_workflow_and_registrations():
    wf = open(os.path.join(ROOT, ".github", "workflows", "nikkei-overnight-stop-lab.yml"), encoding="utf-8").read()
    for w in ("nikkei_overnight_stop_lab.py", "tests/test_nikkei_overnight_stop_lab.py", "nkn-bars-", "check", "run",
              "nikkei-overnight-stop-lab.json", "verified_list.py", "workflow_dispatch"):
        assert w in wf, w
    import check_site_consistency as C
    import verified_list as V
    assert {"nikkei-overnight-stop-lab.json", "nikkei-overnight-stop-lab.md"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "nikkei-overnight-stop-lab.json" and s[2] == "NR11" for s in V.SOURCES)
    assert "nikkei-overnight-stop-lab.yml" in open(os.path.join(ROOT, "RESEARCH_LABS.md"), encoding="utf-8").read()


if __name__ == "__main__":
    bad = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except Exception as ex:  # noqa: BLE001
                bad += 1
                import traceback
                traceback.print_exc()
                print("FAIL", name, repr(ex))
    sys.exit(1 if bad else 0)
