# -*- coding: utf-8 -*-
"""LN5F（london_only_forward.py）のテスト。2026-12-19 新設。値動きは作り物。
確かめること＝①組の決め方（ロンドンが上げ・米国が下げ）②損切りと費用の式 ③数え始め・書き換えない・届いていない値では止まる
④150回で1回だけ判定 ⑤遅れの見張り ⑥登録の指紋と、置き場・見張り番・番付・地図への登録
実行:  python tests/test_london_only_forward.py"""
import datetime as dt
import json
import lzma
import os
import struct
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import london_only_forward as F  # noqa: E402

TSE = ["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"]
UK = {"2026-12-18": 100.0, "2026-12-21": 101.0, "2026-12-22": 102.0, "2026-12-23": 101.0, "2026-12-24": 102.0}
US = {d: 1.0 for d in UK}
AT = lambda d, h, m: dt.datetime.combine(dt.date.fromisoformat(d), dt.time(h, m), F.B.UTC)  # noqa: E731


def _get(nk=lambda t: 50000.0, dow=lambda t: 200.0 - (t - AT("2026-12-01", 0, 0)).total_seconds() / 1e6, empty=()):
    """1分ごとに値のある作り物の1分足（nk・dow＝時刻→値）"""
    def get(sym, u):
        if (sym, u.isoformat()) in empty:
            return b""
        z, f = dt.datetime.combine(u, dt.time(0), F.B.UTC), nk if sym == F.B.NK else dow
        out = b""
        for i in range(1440):
            o, c = (int(round(f(z + dt.timedelta(minutes=k)) * 1000)) for k in (i, i + 1))
            out += struct.pack(">5if", i * 60, o, c, min(o, c), max(o, c), 1.0)
        return lzma.compress(out, format=lzma.FORMAT_ALONE)
    return get


def _run(get=None, today="2026-12-25", uk=UK, cover="2026-12-24", st=None):
    st = st or F.empty_state()
    return st, F.update(st, uk, US, TSE, F.Bars(get or _get(), dt.date.fromisoformat(today)), today, cover)


def _stops(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def test_groups_and_start():
    st, (k, why) = _run()
    assert (k, why) == (2, None) and [(x["d"], x["n"], x["x"], x["s"]) for x in st["days"]] == [
        ("2026-12-22", "2026-12-21", "2026-12-23", "trade"), ("2026-12-23", "2026-12-22", "2026-12-24", "trade")]     # 18日の晩は登録の前
    st, _ = _run(uk=dict(UK, **{"2026-12-21": 99.0}))
    assert [x["s"] for x in st["days"]] == ["ロンドンが上げていない", "trade"]
    st, _ = _run(_get(dow=lambda t: 100.0 + (t - AT("2026-12-01", 0, 0)).total_seconds() / 1e6))
    assert {x["s"] for x in st["days"]} == {"その時点で米国が下げていない"} and st["progress"] == {"S": 0}


def test_profit_and_cost():
    down = lambda t: 50000.0 if t < AT("2026-12-21", 20, 0) else 49500.0  # noqa: E731
    t = _run(_get(down))[0]["trades"][0]
    assert abs(t["r"] - (0.01 - (12.2 + 0.36) / 50000)) < 1e-6 and t["hold"] == t["r"] and not t["hit"]      # 下がればもうけ・NY17時を1回越える


def test_stop_at_line_and_at_gap():
    up = lambda t: 50000.0 + (2000.0 if AT("2026-12-21", 20, 0) <= t < AT("2026-12-21", 20, 30) else 0)  # noqa: E731
    t = _run(_get(up))[0]["trades"][0]
    assert t["hit"] and abs(t["r"] - (-0.03 - (12.2 + 3) / 50000)) < 1e-6      # 売りの損切りは上側・NY17時の前に出る・滑り3円
    assert abs(t["hold"] + (12.2 + 0.36) / 50000) < 1e-6                       # 損切りが無ければ戻っていた
    gap = _get(up)

    def jump(sym, u):      # 高くなる直前の1分を消す＝線を飛び越えて始まる
        b = gap(sym, u)
        if sym != F.B.NK or u.isoformat() != "2026-12-21":
            return b
        raw = lzma.decompress(b)
        return lzma.compress(raw[:1199 * 24] + raw[1200 * 24:], format=lzma.FORMAT_ALONE)
    t = _run(jump)[0]["trades"][0]
    assert t["hit"] and abs(t["r"] - (-0.04 - (12.2 + 3) / 50000)) < 1e-6
    drop = lambda t: 50000.0 - (2000.0 if AT("2026-12-21", 20, 0) <= t < AT("2026-12-21", 20, 30) else 0)  # noqa: E731
    assert not _run(_get(drop))[0]["trades"][0]["hit"]                         # 下がっても損切りにはならない


def test_never_rewrites_and_waits_for_late_prices():
    st, _ = _run(today="2026-12-24")
    first = json.dumps(st["days"] + st["trades"])
    assert len(st["days"]) == 1
    _run(_get(lambda t: 60000.0), st=st)
    assert len(st["days"]) == 2 and json.dumps(st["days"][:1] + st["trades"][:1]) == first
    assert _run(st=st)[1] == (0, None)
    st, (k, why) = _run(_get(empty={(F.B.NK, "2026-12-23")}))
    assert k == 1 and "まだ空" in why                                                  # 届いていない日から先は記録しない
    st, (k, why) = _run(lambda s, u: "HTTP 503")
    assert k == 0 and "503" in why and st["days"] == []
    st, (k, why) = _run(cover="2026-12-22")
    assert k == 1 and "そろっていない" in why


def test_two_sources_of_days():
    assert F.B.same_days("x", {"a": 1, "b": 1, "c": 1}, {"a": 1, "b": 1}) == "b"          # 片方が遅いだけ
    assert _stops(lambda: F.B.same_days("x", {"a": 1, "c": 1}, {"a": 1, "b": 1, "c": 1}))  # 途中の日が抜けている
    assert _stops(lambda: _run(_get(lambda t: 50000.0 if t < AT("2026-12-21", 20, 0) else 60000.0)))      # 20％の動き＝値の誤りを疑う


def _many(n, f):
    d, out = dt.date(2026, 12, 22), []
    while len(out) < n:
        out.append({"d": d.isoformat(), "r": f(len(out)), "hold": 0.001})
        d += dt.timedelta(days=7)
    return out


def test_judge_once_at_150():
    up, flat = (lambda i: 0.002 + (0.003 if i % 2 else -0.003)), (lambda i: 0.0101 if i % 2 else -0.01)
    st = F.empty_state()
    st["trades"] = _many(149, up)
    assert F.judge(st, "x") is None
    st["trades"] = _many(155, up)
    v = F.judge(st, "2031-12-29")
    assert v["status"] == "plus" and v["n"] == 150 and v["lo"] < v["mean"] < v["hi"] and F.judge(st, "y") is None
    st = F.empty_state()
    st["trades"] = _many(150, flat)
    assert F.judge(st, "x")["status"] == "stop"


def test_the_copy_does_not_touch_ln3f():
    import london_us_forward as L
    assert (L.GOAL, L.ARM, L.OUT_JSON) == (150, "U", "london-us-forward.json") and L.evaluate is not F.evaluate
    assert L.empty_state()["section"] == "LN3F" and F.B.empty_state()["section"] == "LN5F" and F.B.code_sha() == F.code_sha() != L.code_sha()


def test_late():
    st = F.empty_state()
    assert not F.late(st, "2027-01-02") and F.late(st, "2027-01-03")


def test_main_and_registration():
    q = {"^FTSE": UK, "ISF.L": UK, "^GSPC": US, "^DJI": US, "^N225": dict.fromkeys(TSE, 1.0), "1321.T": dict.fromkeys(TSE, 1.0)}
    with tempfile.TemporaryDirectory() as tmp:
        pre, out = os.path.join(tmp, F.PREREG), os.path.join(tmp, F.OUT_JSON)
        for body, ok in (("# x\n\n## LN5F まだ\n", False), (f"# x\n\n## LN5F 登録\n`{F.code_sha()[:12]}`\n", True)):
            with open(pre, "w", encoding="utf-8") as f:
                f.write(body)
            assert _stops(lambda: F.main("2026-12-26", tmp, q.get, _get())) is not ok and os.path.exists(out) is ok
        with open(out, encoding="utf-8") as f:
            d = json.load(f)
        assert d["progress"] == {"S": 2} and d["stop_pct"] == 3.0 and [x["d"] for x in d["days"]] == TSE[2:5]      # 24日＝ロンドンが下げた翌日
        with open(os.path.join(tmp, F.OUT_MD), encoding="utf-8") as f:
            md = f.read()
        assert "いま：2回" in md and "％／回" not in md                 # 途中の平均は出さない
        with open(out, "w", encoding="utf-8") as f:
            f.write("{こわれた")
        try:
            F.main("2026-12-26", tmp, q.get, _get())
            raise AssertionError("壊れた記録を空で上書きした")
        except ValueError:
            pass


def test_registered_everywhere():
    read = lambda p: open(p, encoding="utf-8").read()  # noqa: E731
    sec = read("PILLAR_PREREG.md").split("\n## LN5F ")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec and "150回" in sec and F.FWD_START in sec and "3％" in sec
    assert (F.GOAL, F.ALPHA, F.STOP, F.FWD_START) == (150, 0.05, 3.0, "2026-12-21")
    wf = read(".github/workflows/london-only-forward.yml")
    assert "schedule:" in wf and "python london_only_forward.py" in wf and "python tests/test_london_only_forward.py" in wf
    import check_site_consistency as C
    import edge_ranking as E
    import growth_yardstick as G
    import verified_list as V
    assert {F.OUT_JSON, F.OUT_MD} <= set(C.SYNC_FORBIDDEN) and any(s[0] == F.OUT_JSON for s in V.SOURCES)
    assert '"london-only-forward.yml"' in read("check_automation_health.py") and "LN5_FWD" in read("research_map.py")
    assert any(c.get("fwd") and c["fwd"][:2] == (F.OUT_JSON, "S") for c in E.CANDIDATES)
    d = {"days": [{"d": "2026-12-22"}, {"d": "2026-12-23"}], "trades": [{"d": "2026-12-22", "r": 0.01}]}
    assert G.READERS[F.OUT_JSON](d, "S", F.FWD_START) == ([("2026-12-22", 1.0)], "2026-12-23")


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
