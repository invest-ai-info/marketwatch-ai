# -*- coding: utf-8 -*-
"""sc_lab.py（SC1 手法2を昔の5分足で1回だけ数える・PILLAR_PREREG.md「SC1」）のテスト。足は作り物＝ネットにつながない"""
import datetime as dt
import json
import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sc_lab as S  # noqa: E402

DAY = dt.date(2025, 12, 3)                     # 水曜・冬＝ロンドンの始まり 17:00（L＝1020）
L = 1020
K = (L + 30) // 5                              # 合図の足 17:30
E = K + 1                                      # 入る足 17:35
END = (L + S.EXIT_AT) // 5                     # 19:00 の足


def slot(hm):
    h, m = map(int, hm.split(":"))
    return (h * 60 + m) // 5


def grid(px, spread_pips, pip, ma=None):
    """1日じゅう px の足（買値＝売値＋spread・MA＝ma か遠く）"""
    g = np.full((S.NS, 9), np.nan)
    g[:, S.BO:S.BC + 1] = px
    g[:, S.AO:S.AC + 1] = px + spread_pips * pip
    g[:, S.MA] = ma if ma is not None else px * 2
    return g


def put(g, k, o, h, l, c, spread_pips, pip):
    g[k, S.BO:S.BC + 1] = (o, h, l, c)
    g[k, S.AO:S.AC + 1] = (o + spread_pips * pip, h + spread_pips * pip, l + spread_pips * pip, c + spread_pips * pip)


def world():
    """ポンドの売り（12/3 の形）：ポンド円は東京の安値 208.50 まで戻って当たり、ポンドドルは MA 1.2970 まで戻って当たる。
    ユーロも同じ向きに下げているが小さい＝最強はポンド。16:00 に一度下げた安値（ポンド円 208.20・ポンドドル 1.2940）が利確の線"""
    gj = grid(208.80, 1.8, 0.01)
    put(gj, slot("09:00"), 208.80, 209.00, 208.80, 208.80, 1.8, 0.01)        # 東京の高値
    put(gj, slot("11:00"), 208.80, 208.80, 208.50, 208.80, 1.8, 0.01)        # 東京の安値
    gu = grid(1.3020, 1.3, 0.0001, ma=1.2970)
    put(gu, slot("10:00"), 1.3020, 1.3050, 1.3020, 1.3020, 1.3, 0.0001)
    put(gu, slot("12:00"), 1.3020, 1.3020, 1.2990, 1.3020, 1.3, 0.0001)
    for k in range(slot("15:00"), S.NS):
        put(gj, k, 208.45, 208.45, 208.45, 208.45, 1.8, 0.01)
        put(gu, k, 1.2985, 1.2985, 1.2985, 1.2985, 1.3, 0.0001)
    put(gj, slot("16:00"), 208.45, 208.45, 208.20, 208.45, 1.8, 0.01)
    put(gu, slot("16:00"), 1.2985, 1.2985, 1.2940, 1.2985, 1.3, 0.0001)
    for k in range(K - 1, S.NS):                                              # 合図の1本前から下げたまま
        put(gj, k, 208.35, 208.35, 208.35, 208.35, 1.8, 0.01)
        put(gu, k, 1.2961, 1.2961, 1.2961, 1.2961, 1.3, 0.0001)
    put(gj, K, 208.35, 208.48, 208.35, 208.40, 1.8, 0.01)                    # 線の 2pips 下まで戻って当たる
    put(gu, K, 1.2961, 1.2969, 1.2960, 1.2962, 1.3, 0.0001)                  # MA の 1pip 下まで
    for k in range(E, S.NS):
        put(gj, k, 208.40, 208.40, 208.40, 208.40, 1.8, 0.01)
        put(gu, k, 1.2962, 1.2962, 1.2962, 1.2962, 1.3, 0.0001)
    ej, eu = grid(180.00, 1.4, 0.01), grid(1.1000, 1.0, 0.0001)
    for k in range(K - 1, S.NS):
        put(ej, k, 179.98, 179.98, 179.98, 179.98, 1.4, 0.01)
        put(eu, k, 1.0999, 1.0999, 1.0999, 1.0999, 1.0, 0.0001)
    return {"GBPJPY": gj, "GBPUSD": gu, "EURJPY": ej, "EURUSD": eu}


def run(G):
    return S.eval_day(G, DAY, L)


def test_london_open_and_days():
    assert S.london_open_minute(DAY) == 1020 and S.london_open_minute(dt.date(2025, 7, 2)) == 960
    ds = S.jst_days(2010)
    assert ds[0] == dt.date(2010, 1, 4) and all(d.weekday() < 4 for d in ds)        # 金曜は数えない
    assert S.jst_days(2026)[-1] <= dt.date(2026, 11, 30)
    u = S.utc_days(2011)
    assert u[0] < dt.date(2011, 1, 3) and all(d.weekday() not in (4, 5) for d in u)  # EMA を温める日から・金曜と土曜は取らない


def test_parse_join_and_bars():
    rec = np.array([(0, 208400, 208410, 208390, 208420, 1.0), (60, 208410, 208450, 208400, 208460, 0.0),
                    (120, 208450, 208440, 208430, 208470, 2.0)], dtype=S.REC)
    d = dt.date(2025, 12, 3)
    tb, b = S.parse_day(rec.tobytes(), d, "GBPJPY")
    assert tb[0] == S.day_utc0(d) and b[0, 0] == pytest.approx(208.400) and b[0, 3] == pytest.approx(208.410)
    ask = rec.copy()
    for f in ("o", "c", "l", "h"):
        ask[f] += 18
    ask["v"] = [0.0, 0.0, 1.0]
    ta, a = S.parse_day(ask.tobytes(), d, "GBPJPY")
    t, m = S.join_sides(tb, b, ta, a)
    assert list(t - t[0]) == [0, 120]                                                 # 量が両方0の1分は使わない
    t5, b5 = S.to_bars(t, m, 300)
    assert len(t5) == 1 and b5[0, S.BO] == pytest.approx(208.400) and b5[0, S.BC] == pytest.approx(208.440)
    assert b5[0, S.BH] == pytest.approx(208.470) and b5[0, S.AO] == pytest.approx(208.418)
    with pytest.raises(ValueError):
        S.parse_day(b"123", d, "GBPJPY")


def test_prep_keeps_what_it_got_and_builds_bars_only_when_complete(monkeypatch, tmp_path):
    """Dukascopy は1台ずつ少しずつしか取らせない＝取った分を残し、次の実行で続きから。全部そろうまで5分足は作らない"""
    import lzma
    import gold_bars as G
    days = [dt.date(2025, 12, 1), dt.date(2025, 12, 2)]
    monkeypatch.setattr(S, "utc_days", lambda y: days)
    px = {"EURJPY": 160.0, "GBPJPY": 190.0, "EURUSD": 1.1, "GBPUSD": 1.3}
    calls, fail = [], {"on": True}

    def get(side, day, sym):
        calls.append((sym, side, day))
        if fail["on"] and sym == "GBPUSD" and side == "ASK":
            return "HTTP 503"
        v = int(round(px[sym] / S.POINT[sym])) + (20 if side == "ASK" else 0)
        rec = np.array([(m * 60, v, v, v, v, 1.0) for m in range(30)], dtype=S.REC)
        return lzma.compress(rec.tobytes())

    monkeypatch.setattr(G, "get", get)
    raw, bars = str(tmp_path / "raw"), str(tmp_path / "bars")
    S.prep(2025, raw, bars, workers=2, log=lambda *a: None)
    assert not os.path.exists(S.bars_path(bars, 2025, "EURJPY")) and len(calls) == 16
    assert os.path.exists(S.raw_path(raw, "EURJPY", "BID", days[0])) and not os.path.exists(S.raw_path(raw, "GBPUSD", "ASK", days[0]))
    fail["on"], calls[:] = False, []
    S.prep(2025, raw, bars, workers=2, log=lambda *a: None)
    assert sorted(set(c[0] for c in calls)) == ["GBPUSD"] and len(calls) == 2            # 続きだけ取る
    z = np.load(S.bars_path(bars, 2025, "GBPUSD"))
    assert len(z["t5"]) == 12 and z["b5"][0, S.BO] == pytest.approx(1.3) and z["b5"][0, S.AO] == pytest.approx(1.3002)


def test_floor_and_ma_use_only_finished_15m_bars():
    t5 = np.array([0, 300, 600, 900], dtype=np.int64)
    b5 = np.array([[1.3, 1.3, 1.3, 1.3, 1.30005, 1.30005, 1.30005, 1.30005]] * 4)
    x = S.with_ma(t5, b5, np.array([-900, 0], dtype=np.int64), np.array([1.0, 2.0]), "GBPUSD")
    assert x[0, S.AO] == pytest.approx(1.3 + 1.3 * 0.0001)                           # 買値を「売値＋下限 1.3pips」まで上げる
    assert x[0, S.MA] == pytest.approx(1.0) and x[2, S.MA] == pytest.approx(1.0)      # 0:00〜0:15 の足はまだ終わっていない
    assert x[3, S.MA] == pytest.approx(1.0 + 2 / 11 * (2.0 - 1.0))                    # 0:15 の足からは EMA10 が進む


def test_strongest_currency_and_both_pairs_touch():
    r = run(world())
    t = r["trade"]
    assert r["state"] == "ok" and t["lead"] == "GBP" and t["side"] == -1
    assert t["signal_time"] == "2025-12-03T08:35:00Z" and t["minute_after_open"] == 35
    gj, gu = t["legs"]
    assert (gj["pair"], gj["line"], gu["pair"], gu["line"]) == ("GBPJPY", "TL", "GBPUSD", "MA")
    assert gj["stop"] == pytest.approx(208.55) and gu["stop"] == pytest.approx(1.2975)   # 入った線の5pips 外
    assert gj["tp"] == pytest.approx(208.20) and gu["tp"] == pytest.approx(1.2940)       # 東京の安値は入った値より上＝その日の安値
    assert gj["entry"] == pytest.approx(208.40) and gu["entry"] == pytest.approx(1.2962)  # 売りは売値で入る


def test_time_exit_and_pips():
    t = run(world())["trade"]
    gj, gu = t["legs"]
    assert gj["why"] == gu["why"] == "time"
    assert gj["exit"] == pytest.approx(208.418) and gj["net"] == pytest.approx(-1.8)    # 買値で出る＝スプレッド分の負け
    assert gu["net"] == pytest.approx(-1.3) and t["net"] == pytest.approx(-3.1)
    assert gj["exit_time"] == "2025-12-03T10:00:00Z" and gj["cost"] == pytest.approx(1.8)


def test_take_profit_and_stop_first():
    G = world()
    put(G["GBPJPY"], E + 3, 208.40, 208.40, 208.18, 208.30, 1.8, 0.01)               # 買値の安値 208.198 ≦ 208.20
    put(G["GBPUSD"], E + 2, 1.2962, 1.2976, 1.2955, 1.2960, 1.3, 0.0001)             # 買値の高値 1.29773 ≧ 1.2975
    t = run(G)["trade"]
    gj, gu = t["legs"]
    assert (gj["why"], gj["net"]) == ("tp", pytest.approx(20.0))
    assert (gu["why"], gu["net"]) == ("stop", pytest.approx(-13.0)) and t["net"] == pytest.approx(7.0)
    assert gu["exit_time"] == "2025-12-03T08:50:00Z"                                  # 当たった足の終わり
    G = world()
    put(G["GBPJPY"], E + 1, 208.40, 208.60, 208.10, 208.40, 1.8, 0.01)               # 同じ足で両方 → 損切り
    assert run(G)["trade"]["legs"][0]["why"] == "stop"
    G = world()
    put(G["GBPJPY"], E + 1, 208.70, 208.80, 208.60, 208.70, 1.8, 0.01)               # 窓をあけて損切りの外で始まる
    assert run(G)["trade"]["legs"][0]["exit"] == pytest.approx(208.718)


def test_no_trade_without_the_conditions():
    G = world()
    put(G["GBPUSD"], K, 1.2961, 1.2964, 1.2960, 1.2962, 1.3, 0.0001)                  # ポンドドルが MA の 3pips 以内に来ない
    r = run(G)
    assert r["trade"] is None and r["stage"].get("touch_one") == 1 and "signal" not in r["stage"]
    G = world()
    for k in range(K - 1, S.NS):                                                      # ユーロが逆向き＝最強ではない
        put(G["EURJPY"], k, 180.02, 180.02, 180.02, 180.02, 1.4, 0.01)
        put(G["EURUSD"], k, 1.1001, 1.1001, 1.1001, 1.1001, 1.0, 0.0001)
    assert run(G)["trade"] is None and "strong" not in run(G)["stage"]
    G = world()
    put(G["GBPJPY"], K - 1, 208.35, 208.35, 208.35, 208.55, 1.8, 0.01)                # 前の足は線の上で終わった＝戻りではない
    assert run(G)["trade"] is None
    G = world()
    put(G["GBPJPY"], E, 208.54, 208.54, 208.54, 208.54, 1.8, 0.01)                    # 入る値の買値がもう損切りの外
    r = run(G)
    assert r["trade"] is None and r["stage"]["skip_beyond_stop"] == 1


def test_data_states():
    G = world()
    for p in S.PAIRS:
        G[p][(L // 5):END, :] = np.nan
    assert run(G)["state"] == "closed"
    G = world()
    G["EURUSD"][slot("08:00"):slot("09:00"), :] = np.nan                               # 東京の線の足が12本ない
    assert run(G)["state"] == "東京の線の足が足りない"
    G = world()
    G["GBPJPY"][K + 3:K + 6, :] = np.nan
    assert run(G)["state"] == "ロンドンの2時間の足が足りない"


def test_buy_side_mirror():
    g = grid(150.0, 1.4, 0.01, ma=149.80)
    put(g, 10, 149.85, 149.85, 149.85, 149.85, 1.4, 0.01)
    put(g, 11, 149.85, 149.86, 149.82, 149.84, 1.4, 0.01)                             # 安値が MA の 2pips 上・終値も前の終値も上
    assert S.touch(g, 11, 1, {"TH": 151.0, "TL": 149.0, "MA": 149.80}, 0.03) == ("MA", 149.80)
    assert S.touch(g, 11, -1, {"TH": 151.0, "TL": 149.0, "MA": 149.80}, 0.03) is None
    put(g, 12, 149.84, 149.84, 149.84, 149.84, 1.4, 0.01)
    put(g, 13, 149.84, 149.90, 149.74, 149.80, 1.4, 0.01)                             # 売値の安値が損切り 149.75 の下
    px, why, k = S.simulate(g, 1, 12, 149.75, 149.95, 20)
    assert (why, k, px) == ("stop", 13, pytest.approx(149.75))


# ════════════════════ 年ごと・判定 ════════════════════

def fake_trade(day, net_j, net_u, lead="GBP", side=-1):
    pj, pu = S.CUR[lead]
    s = dt.datetime(day.year, day.month, day.day, 8, 35, tzinfo=dt.timezone.utc)
    legs = []
    for p, net in ((pj, net_j), (pu, net_u)):
        px = 200.0 if p.endswith("JPY") else 1.25
        legs.append({"pair": p, "line": "TL", "line_px": px, "entry": px, "stop": px + 0.05 * S.PIP[p] * 100,
                     "tp": None, "exit": px - side * net * S.PIP[p], "why": "time", "net": net, "cost": 1.5,
                     "entry_time": s.isoformat().replace("+00:00", "Z"),
                     "exit_time": (s + dt.timedelta(minutes=85)).isoformat().replace("+00:00", "Z")})
    return {"day": day.isoformat(), "lead": lead, "side": side, "signal_time": legs[0]["entry_time"], "minute_after_open": 35,
            "legs": legs, "net": round(net_j + net_u, 4)}


def shards(mode, per_year=8, plus=True):
    out = []
    rng = np.random.default_rng(1)
    for y in S.YEARS:
        days = S.jst_days(y)[::20][:per_year]
        tr = []
        for i, d in enumerate(days):
            v = float(rng.normal(6.0 if plus else 0.0, 10.0))
            lead, side = ("GBP", -1) if i % 2 else ("EUR", 1)
            tr.append(fake_trade(d, round(v / 2, 2), round(v / 2, 2), lead, side))
        c = {"days": 200, "closed": 2, "missing": {"東京の線の足が足りない": 1}, "ok": 197, "strong": 150, "touch_one": 60,
             "signal": 20, "skip_beyond_stop": 1, "trades": len(tr), "lead_side": {}, "lines": {}, "no_tp": 0}
        s = {"year": y, "mode": mode, "code": S.code_sha()[:12], "counts": c}
        if mode == "run":
            s["trades"] = tr
        out.append(s)
    return out


def write_shards(path, items):
    os.makedirs(path, exist_ok=True)
    for s in items:
        with open(os.path.join(path, f"{s['year']}.json"), "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False)


@pytest.fixture
def root(tmp_path):
    (tmp_path / "PILLAR_PREREG.md").write_text(f"## SC1（2026-12-05 登録）\n道具の指紋 `{S.code_sha()[:12]}`\n", encoding="utf-8")
    return tmp_path


def test_check_shard_has_no_profit(monkeypatch):
    G = world()
    monkeypatch.setattr(S, "year_rows", lambda y, b: iter([S.eval_day(G, DAY, L)]))
    s = S.shard(2025, "check")
    assert "trades" not in s and s["counts"]["trades"] == 1 and s["counts"]["lines"] == {"GBPJPY TL": 1, "GBPUSD MA": 1}
    txt = json.dumps(s, ensure_ascii=False)
    assert "net" not in txt and "exit" not in txt and "why" not in txt                # 損益・出口の内訳は出さない
    assert "trades" in S.shard(2025, "run")


def test_judge_order_and_once(root, tmp_path):
    out_j, out_m = str(tmp_path / "sc-lab.json"), str(tmp_path / "sc-lab.md")
    run_dir, chk_dir = str(tmp_path / "run"), str(tmp_path / "chk")
    write_shards(run_dir, shards("run"))
    write_shards(chk_dir, shards("check"))
    with pytest.raises(SystemExit):
        S.judge("run", run_dir, root=str(root), out_json=out_j, out_md=out_m)          # check より先には数えない
    d = S.judge("check", chk_dir, root=str(root), out_json=out_j, out_md=out_m)
    assert d["stage"] == "checked" and "pooled" not in d and "verdicts" not in d
    assert d["counts"]["trades"] == 8 * len(S.YEARS) and d["counts"]["missing_ratio"] == pytest.approx(1 / 198, abs=1e-6)
    d = S.judge("run", run_dir, root=str(root), out_json=out_j, out_md=out_m)
    assert d["stage"] == "done" and d["verdicts"]["SC1"]["status"] == "plus" and d["pooled"]["n"] == 136
    assert d["pooled"]["lo"] > 0 and set(d["periods"]) == {"A", "B"} and len(d["audit_fingerprint"]) == 12
    rec = json.load(open(root / "recheck" / "audits.json", encoding="utf-8"))["SC1"]
    assert rec["passed"] and rec["fingerprint"].startswith(d["audit_fingerprint"]) and rec["n_rows"] == 272
    assert "点検の指紋" in open(out_m, encoding="utf-8").read()
    with pytest.raises(SystemExit):
        S.judge("run", run_dir, root=str(root), out_json=out_j, out_md=out_m)          # 1回だけ


def test_judge_refuses_missing_years_and_changed_code(root, tmp_path):
    d = str(tmp_path / "chk")
    write_shards(d, shards("check")[1:])
    with pytest.raises(SystemExit):
        S.judge("check", d, root=str(root), out_json=str(tmp_path / "o.json"), out_md=str(tmp_path / "o.md"))
    bad = shards("check")
    bad[0]["code"] = "000000000000"
    write_shards(str(tmp_path / "bad"), bad)
    with pytest.raises(SystemExit):
        S.judge("check", str(tmp_path / "bad"), root=str(root), out_json=str(tmp_path / "o.json"), out_md=str(tmp_path / "o.md"))
    (root / "PILLAR_PREREG.md").write_text("## SC1\n指紋なし\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        S.judge("check", str(tmp_path / "bad"), root=str(root), out_json=str(tmp_path / "o.json"), out_md=str(tmp_path / "o.md"))


def test_verdict_thresholds():
    assert S.verdict_of(99, 1.0, 5.0)[0] == "stop" and "回数が足りない" in S.verdict_of(99, 1.0, 5.0)[1]
    assert S.verdict_of(100, 0.1, 5.0) == ("plus", "費用後プラス（オーナーに諮る）")
    assert S.verdict_of(100, -5.0, -0.1) == ("stop", "費用後マイナス")
    assert S.verdict_of(100, -1.0, 1.0) == ("stop", "0と区別できない")
    m, lo, hi = S.boot([1.0, 2.0, 3.0, 4.0], ["a", "a", "b", "c"], n=2000)
    assert m == pytest.approx(2.5) and lo <= m <= hi and not math.isnan(lo)


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
