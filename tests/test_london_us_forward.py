# -*- coding: utf-8 -*-
"""LN3F（london_us_forward.py）のテスト。2026-12-19 新設。値動きは作り物。
確かめること＝①組の決め方（ロンドンが下げ・その時点で米国が上げ）②損切りと費用の式 ③数え始め・書き換えない・届いていない値では止まる
④150回で1回だけ判定 ⑤遅れの見張り ⑥登録の指紋と、置き場・見張り番・番付・地図への登録
実行:  python tests/test_london_us_forward.py"""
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
import london_us_forward as F  # noqa: E402

TSE = ["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-25"]
UK = {"2026-12-18": 100.0, "2026-12-21": 99.0, "2026-12-22": 98.0, "2026-12-23": 99.0, "2026-12-24": 98.0}
US = {d: 1.0 for d in UK}
AT = lambda d, h, m: dt.datetime.combine(dt.date.fromisoformat(d), dt.time(h, m), F.UTC)  # noqa: E731


def _get(nk=lambda t: 50000.0, dow=lambda t: 100.0 + (t - AT("2026-12-01", 0, 0)).total_seconds() / 1e6, empty=()):
    """1分ごとに値のある作り物の1分足（nk・dow＝時刻→値）"""
    def get(sym, u):
        if (sym, u.isoformat()) in empty:
            return b""
        z, f = dt.datetime.combine(u, dt.time(0), F.UTC), nk if sym == F.NK else dow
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
    st, _ = _run(uk=dict(UK, **{"2026-12-21": 101.0}))
    assert [x["s"] for x in st["days"]] == ["ロンドンが下げていない", "trade"]
    st, _ = _run(_get(dow=lambda t: 200.0 - (t - AT("2026-12-01", 0, 0)).total_seconds() / 1e6))
    assert {x["s"] for x in st["days"]} == {"その時点で米国が上げていない"} and st["progress"] == {"U": 0}


def test_profit_and_cost():
    up = lambda t: 50000.0 if t < AT("2026-12-22", 20, 0) else 50500.0  # noqa: E731
    t = _run(_get(up))[0]["trades"][0]
    assert abs(t["r"] - (0.01 - (11.85 + 2 * 1.25) / 50000)) < 1e-6 and t["hold"] == t["r"] and not t["hit"]      # NY17時を2回越える


def test_stop_at_line_and_at_gap():
    dip = lambda t: 50000.0 - (2000.0 if AT("2026-12-22", 1, 0) <= t < AT("2026-12-22", 2, 0) else 0)  # noqa: E731
    t = _run(_get(dip))[0]["trades"][0]
    assert t["hit"] and abs(t["r"] - (-0.03 - (11.85 + 1.25 + 3) / 50000)) < 1e-6      # 線の値で出る・NY17時は1回・滑り3円
    assert abs(t["hold"] + (11.85 + 2.5) / 50000) < 1e-6                             # 損切りが無ければ戻っていた
    gap = _get(dip)

    def jump(sym, u):      # 安くなる直前の1分を消す＝線を飛び越えて始まる
        b = gap(sym, u)
        if sym != F.NK or u.isoformat() != "2026-12-22":
            return b
        raw = lzma.decompress(b)
        return lzma.compress(raw[:59 * 24] + raw[60 * 24:], format=lzma.FORMAT_ALONE)
    t = _run(jump)[0]["trades"][0]
    assert t["hit"] and abs(t["r"] - (-0.04 - (11.85 + 1.25 + 3) / 50000)) < 1e-6


def test_never_rewrites_and_waits_for_late_prices():
    st, _ = _run(today="2026-12-24")
    first = json.dumps(st["days"] + st["trades"])
    assert len(st["days"]) == 1
    _run(_get(lambda t: 60000.0), st=st)
    assert len(st["days"]) == 2 and json.dumps(st["days"][:1] + st["trades"][:1]) == first
    assert _run(st=st)[1] == (0, None)
    st, (k, why) = _run(_get(empty={(F.NK, "2026-12-23")}))
    assert k == 1 and "まだ空" in why                                                  # 届いていない日から先は記録しない
    st, (k, why) = _run(lambda s, u: "HTTP 503")
    assert k == 0 and "503" in why and st["days"] == []
    st, (k, why) = _run(cover="2026-12-22")
    assert k == 1 and "そろっていない" in why


def test_two_sources_of_days():
    assert F.same_days("x", {"a": 1, "b": 1, "c": 1}, {"a": 1, "b": 1}) == "b"          # 片方が遅いだけ
    assert _stops(lambda: F.same_days("x", {"a": 1, "c": 1}, {"a": 1, "b": 1, "c": 1}))  # 途中の日が抜けている
    assert _stops(lambda: _run(_get(lambda t: 50000.0 if t < AT("2026-12-22", 20, 0) else 60000.0)))      # 20％の動き＝値の誤りを疑う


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


def test_late():
    st = F.empty_state()
    assert not F.late(st, "2027-01-02") and F.late(st, "2027-01-03")


def test_main_and_registration():
    q = {"^FTSE": UK, "ISF.L": UK, "^GSPC": US, "^DJI": US, "^N225": dict.fromkeys(TSE, 1.0), "1321.T": dict.fromkeys(TSE, 1.0)}
    with tempfile.TemporaryDirectory() as tmp:
        pre, out = os.path.join(tmp, F.PREREG), os.path.join(tmp, F.OUT_JSON)
        for body, ok in (("# x\n\n## LN3F まだ\n", False), (f"# x\n\n## LN3F 登録\n`{F.code_sha()[:12]}`\n", True)):
            with open(pre, "w", encoding="utf-8") as f:
                f.write(body)
            assert _stops(lambda: F.main("2026-12-26", tmp, q.get, _get())) is not ok and os.path.exists(out) is ok
        with open(out, encoding="utf-8") as f:
            d = json.load(f)
        assert d["progress"] == {"U": 2} and d["stop_pct"] == 3.0 and [x["d"] for x in d["days"]] == TSE[2:5]      # 24日＝ロンドンが上げた翌日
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
    sec = read("PILLAR_PREREG.md").split("\n## LN3F ")[1].split("\n## ")[0]
    assert F.code_sha()[:12] in sec and "150回" in sec and F.FWD_START in sec and "3％" in sec
    assert (F.GOAL, F.ALPHA, F.STOP, F.FWD_START) == (150, 0.05, 3.0, "2026-12-21")
    wf = read(".github/workflows/london-us-forward.yml")
    assert "schedule:" in wf and "python london_us_forward.py" in wf and "python tests/test_london_us_forward.py" in wf
    import check_site_consistency as C
    import edge_ranking as E
    import growth_yardstick as G
    import verified_list as V
    assert {F.OUT_JSON, F.OUT_MD} <= set(C.SYNC_FORBIDDEN) and any(s[0] == F.OUT_JSON for s in V.SOURCES)
    assert '"london-us-forward.yml"' in read("check_automation_health.py") and "LN3_FWD" in read("research_map.py")
    assert any(c.get("fwd") and c["fwd"][:2] == (F.OUT_JSON, "U") for c in E.CANDIDATES)
    d = {"days": [{"d": "2026-12-22"}, {"d": "2026-12-23"}], "trades": [{"d": "2026-12-22", "r": 0.01}]}
    assert G.READERS[F.OUT_JSON](d, "U", F.FWD_START) == ([("2026-12-22", 1.0)], "2026-12-23")


def test_every_new_forward_must_have_a_stop():
    """2026-12-19 オーナー「損切りは必ず入れてください」＝見張りが、損切りの無い前向きの道具を見つける"""
    import check_site_consistency as C
    body = 'REGISTERED = "2026-12-20"\n'
    for text, bad in ((body, True), (body + "STOP = 0\n", True), (body + "STOP = 1.5\n", False), (body + "NO_TRADE = True\n", False),
                      ('REGISTERED = "2026-12-18"\n', False)):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "x_forward.py"), "w", encoding="utf-8") as f:
                f.write(text)
            sd, n = C.SD, len(C.errors)
            C.SD = tmp
            try:
                C.check_forward_has_stop()
            finally:
                C.SD = sd
            assert (len(C.errors) > n) is bad, text
            del C.errors[n:]
    n = len(C.errors)
    C.check_forward_has_stop()
    assert len(C.errors) == n                                          # いまある前向きは通る


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
