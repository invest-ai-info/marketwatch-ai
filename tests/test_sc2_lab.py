# -*- coding: utf-8 -*-
"""sc2_lab.py（SC2 手法2をオーナーの説明どおりに昔の5分足で1回だけ・PILLAR_PREREG.md「SC2」）のテスト。足は作り物＝ネットにつながない"""
import datetime as dt
import json
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import sc2_lab as S  # noqa: E402
import sc_lab as S1  # noqa: E402

DAY = dt.date(2026, 12, 3)                  # 木曜・冬＝L は 17:00
L = 1020
K = S.OFF + L // 5 + 6                      # 判断する足＝17:30
BASE = {"EURJPY": 180.40, "EURUSD": 1.1650, "GBPJPY": 208.40, "GBPUSD": 1.2950, "EURGBP": 0.8500,
        "EURAUD": 1.7650, "GBPAUD": 2.0750, "AUDJPY": 102.40, "AUDUSD": 0.6650, "USDJPY": 155.40}


def fl(p):
    return S.FLOOR_PIPS.get(p, 1.0) * S.PIP[p]


def grid(p, px):
    g = np.full((S.NS2, 10), np.nan)
    g[:, :4] = px
    g[:, 4:8] = px + fl(p)
    g[:, S.RS] = 0.5 * S.PIP[p]
    return g


def bar(G, p, k, o, h, lo, c, ma=None, rs=None):
    G[p][k, :8] = [o, h, lo, c, o + fl(p), h + fl(p), lo + fl(p), c + fl(p)]
    if ma is not None:
        G[p][k, S.MA] = ma
    if rs is not None:
        G[p][k, S.RS] = rs * S.PIP[p]


def far_pivots(p):
    s = S.STEP[p]
    b = BASE[p]
    return {"P": b - 2 * s, "R1": b + 3 * s, "R2": b + 4 * s, "R3": b + 5 * s, "S1": b - 3 * s, "S2": b - 4 * s, "S3": b - 5 * s}


def world(usd_close=None, gj_low=208.51, gj_close=208.58):
    """ポンド最強（17:00〜17:30 でポンド円・ポンドドル・ポンド豪ドルが上げ・ユーロポンドが下げ）。17:30 の足でポンド円は MA 208.50、
    ポンドドルは MA 1.2960 まで下がって当たり、実体は上に残る。そのあとポンド円は 209.00（キリのいい数字）、ポンドドルは 1.3000 に着く"""
    G = {p: grid(p, BASE[p]) for p in S.PAIRS}
    bar(G, "GBPJPY", K, 208.56, 208.60, gj_low, gj_close, ma=208.50)
    bar(G, "GBPUSD", K, 1.2965, 1.2968, 1.2961, 1.2966, ma=1.2960)
    bar(G, "GBPAUD", K, 2.0750, 2.0775, 2.0750, 2.0770)
    bar(G, "EURGBP", K, 0.8500, 0.8500, 0.8488, 0.8490)
    for k in range(K + 1, S.NS2):
        bar(G, "GBPJPY", k, 208.58, 208.70, 208.55, 208.65)
        bar(G, "GBPUSD", k, 1.2966, 1.2975, 1.2963, 1.2970)
    bar(G, "GBPJPY", K + 3, 208.65, 209.02, 208.60, 208.95)
    bar(G, "GBPUSD", K + 4, 1.2970, 1.3001, 1.2968, 1.2995)
    if usd_close is not None:
        bar(G, "USDJPY", K, 155.40, max(155.40, usd_close), min(155.40, usd_close), usd_close)
    pv = {p: far_pivots(p) for p in S.PAIRS}
    return G, pv


# ── 日と時刻・ピボット ──

def test_days_keep_friday_and_drop_saturday():
    ds = S.utc_days(2025)
    assert all(d.weekday() != 5 for d in ds) and any(d.weekday() == 4 for d in ds)
    assert set(ds) - set(S1.utc_days(2025)) == {d for d in ds if d.weekday() == 4}       # SC1 から足すのは金曜だけ
    assert S.ny17(dt.date(2026, 12, 1)) == int(dt.datetime(2026, 12, 1, 22, tzinfo=dt.timezone.utc).timestamp())   # 冬
    assert S.ny17(dt.date(2026, 7, 1)) == int(dt.datetime(2026, 7, 1, 21, tzinfo=dt.timezone.utc).timestamp())     # 夏


def pivot_bars():
    """木曜の NY17時〜金曜の NY17時（金曜の1日）と、日曜の NY17時〜月曜の NY17時（月曜の1日）の5分足"""
    out = []
    for a, b, hi, lo, close in ((dt.date(2026, 12, 3), dt.date(2026, 12, 4), 1.31, 1.29, 1.30),
                                (dt.date(2026, 12, 6), dt.date(2026, 12, 7), 1.33, 1.30, 1.32)):
        t = np.arange(S.ny17(a), S.ny17(b), 300)
        x = np.full((len(t), 10), 1.30)
        x[:, S.BC] = 1.30
        x[5, S.BH], x[9, S.BL], x[-1, S.BC] = hi, lo, close
        out.append((t, x))
    return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])


def test_pivots_use_the_previous_server_day():
    t5, x = pivot_bars()
    p = S.pivots(t5, x, dt.date(2026, 12, 7))                 # 月曜＝金曜の1日（H 1.31・L 1.29・C 1.30）
    assert p["P"] == pytest.approx(1.30) and p["R1"] == pytest.approx(1.31) and p["S1"] == pytest.approx(1.29)
    assert p["R2"] == pytest.approx(1.32) and p["S2"] == pytest.approx(1.28) and p["R3"] == pytest.approx(1.33) and p["S3"] == pytest.approx(1.27)
    q = S.pivots(t5, x, dt.date(2026, 12, 8))                 # 火曜＝月曜の1日（H 1.33・L 1.30・C 1.32）
    assert q["P"] == pytest.approx((1.33 + 1.30 + 1.32) / 3)
    assert S.pivots(t5[:50], x[:50], dt.date(2026, 12, 7)) is None      # 100本に届かない日はピボットにしない


def test_round_numbers_and_swings():
    assert S.round_lines(208.40, "GBPJPY") == (208.0, 209.0)            # 208.50 は数えない
    assert S.round_lines(1.2966, "GBPUSD") == (1.29, 1.30)
    g = grid("GBPJPY", 208.40)
    g[300, S.BH] = 208.80                                               # 山
    g[310, S.BL] = 208.00                                               # 谷
    assert S.swings(g, 320) == (208.80, 208.00)
    assert S.swings(g, 311) == (208.80, None)                           # 谷のあと2本がまだ＝確かめられない


def test_floor_raw_spread_and_ma():
    t5 = np.arange(0, 3600, 300, dtype=np.int64)                        # 1時間＝15分足4本
    b5 = np.zeros((len(t5), 8))
    b5[:, :4] = np.arange(len(t5))[:, None] + 100.0
    b5[:, 4:] = b5[:, :4] + 0.002
    x = S.with_ma(t5, b5, "GBPJPY")
    assert x[0, S.RS] == pytest.approx(0.002) and x[0, S.AO] == pytest.approx(100.016)     # 素のスプレッドを残して下限まで上げる
    y = S.with_ma(t5, b5, "EURGBP")
    assert y[0, S.AO] == pytest.approx(100.002)                                           # 取引しないペアは上げない
    assert np.isnan(x[2, S.MA]) and x[3, S.MA] == pytest.approx(102.0)                    # 終わった15分足（終値 102）だけ
    assert x[6, S.MA] == pytest.approx(102.0 + 2 / 11 * (105.0 - 102.0))


# ── 最強・最弱とペア ──

def ch_of(**kw):
    ch = {p: 0.0 for p in S.PAIRS}
    ch.update(kw)
    return ch


def test_currency_state_and_pair_choice():
    gbp_up = ch_of(GBPJPY=0.001, GBPUSD=0.001, GBPAUD=0.001, EURGBP=-0.001)
    assert S.cur_state(gbp_up, "GBP") == 1 and S.cur_state(gbp_up, "EUR") == 0
    assert S.pick(gbp_up, "range") == ("GBP", 1, [("GBPJPY", 1), ("GBPUSD", 1)])
    assert S.pick(gbp_up, "up") == ("GBP", 1, [("GBPJPY", 1)])                 # 円安＝円の側だけ
    assert S.pick(gbp_up, "down") == ("GBP", 1, [("GBPUSD", 1)])
    gbp_dn = {p: -v for p, v in gbp_up.items()}
    assert S.pick(gbp_dn, "up") == ("GBP", -1, [("GBPUSD", -1)])              # 最弱は逆（ドル高＝ポンドドルを売る）
    assert S.pick(gbp_dn, "down") == ("GBP", -1, [("GBPJPY", -1)])
    both = ch_of(EURJPY=0.001, EURUSD=0.001, EURAUD=0.001, EURGBP=0.001, GBPJPY=-0.001, GBPUSD=-0.001, GBPAUD=-0.001)
    assert S.pick(both, "range") == ("both", 0, [])                             # ユーロ最強・ポンド最弱＝見送る
    assert S.pick(gbp_up, "range")[0] == "GBP" and S.cur_state(ch_of(GBPJPY=0.001, GBPUSD=0.001, GBPAUD=0.001), "GBP") == 0   # ユーロポンドが動かない


def test_aud_uses_eur_or_gbp_cross():
    aud_up = ch_of(AUDJPY=0.001, AUDUSD=0.001, EURAUD=-0.001, GBPAUD=-0.002, EURGBP=0.0005)
    assert S.pick(aud_up, "range") == ("AUD", 1, [("GBPAUD", -1)])            # ユーロが強い＝弱いポンドの豪ドルを売る
    aud_dn = ch_of(AUDJPY=-0.001, AUDUSD=-0.001, EURAUD=0.002, GBPAUD=0.001, EURGBP=0.0005)
    assert S.pick(aud_dn, "range") == ("AUD", -1, [("EURAUD", 1)])            # 強いユーロの豪ドルを買う
    assert S.pick(dict(aud_dn, EURGBP=-0.0005, GBPAUD=0.003), "range") == ("AUD", -1, [("GBPAUD", 1)])
    assert S.pick(dict(aud_up, EURGBP=0.0), "range") is None


# ── 1日を数える ──

def test_trade_both_pairs_to_the_next_line():
    G, pv = world()
    r = S.eval_day(G, pv, DAY, L)
    t = r["trade"]
    assert t["cur"] == "GBP" and t["cur_side"] == 1 and t["usdjpy"] == "range" and t["minute_after_open"] == 35
    gj, gu = t["legs"]
    assert (gj["pair"], gj["line"], gj["why"]) == ("GBPJPY", "MA", "tp") and gj["tp"] == pytest.approx(209.0)
    assert gj["entry"] == pytest.approx(208.596) and gj["stop"] == pytest.approx(208.45) and gj["net"] == pytest.approx(40.4)
    assert gj["room"] == pytest.approx(42.0) and gj["cost"] == pytest.approx(1.6) and gj["tokyo_break"] is True
    assert (gu["pair"], gu["why"]) == ("GBPUSD", "tp") and gu["net"] == pytest.approx(32.7)
    assert t["net"] == pytest.approx(73.1) and t["follow"] is False          # ユーロは釣られていない（必須ではない）
    assert r["stage"]["signal"] == 1 and r["stage"]["trade"] == 1


def test_usdjpy_decides_the_pairs():
    t = S.eval_day(*world(usd_close=155.70), DAY, L)["trade"]
    assert t["usdjpy"] == "up" and [x["pair"] for x in t["legs"]] == ["GBPJPY"]
    t = S.eval_day(*world(usd_close=155.10), DAY, L)["trade"]
    assert t["usdjpy"] == "down" and [x["pair"] for x in t["legs"]] == ["GBPUSD"]


def test_no_trade_without_room_or_body():
    G, pv = world()
    pv["GBPJPY"] = dict(pv["GBPJPY"], R1=208.70)                             # 12pips 先に邪魔な線
    r = S.eval_day(G, pv, DAY, L)
    assert r["trade"] is None and r["stage"].get("no_room") == 1 and r["stage"].get("touch") == 1
    r = S.eval_day(*world(gj_low=208.48, gj_close=208.49), DAY, L)          # 終値が MA の下＝実体が抜けた
    assert r["trade"] is None and r["stage"].get("touch") is None
    t = S.eval_day(*world(gj_low=208.45), DAY, L)["trade"]                  # ヒゲは抜けても実体が残ればよい
    assert t and t["legs"][0]["line"] == "MA"


def test_spread_and_beyond_stop_are_skipped():
    G, pv = world()
    G["GBPJPY"][K + 1, S.RS] = 3.5 * S.PIP["GBPJPY"]                         # 下限 1.6 の2倍を超える
    r = S.eval_day(G, pv, DAY, L)
    assert r["trade"] is None and r["stage"]["skip_spread"] == 1
    G, pv = world()
    bar(G, "GBPJPY", K + 1, 208.40, 208.42, 208.38, 208.40)                  # 入る足の始値がもう損切り（208.45）の下
    r = S.eval_day(G, pv, DAY, L)
    assert r["trade"] is None and r["stage"]["skip_beyond_stop"] == 1


def test_stop_first_and_time_exit():
    g = grid("GBPJPY", 208.60)
    bar({"GBPJPY": g}, "GBPJPY", 10, 208.60, 209.10, 208.40, 208.60)
    assert S.simulate(g, 1, 10, 208.45, 209.0, 20)[:2] == (208.45, "stop")   # 同じ足で両方＝損切り
    px, why, k = S.simulate(g, 1, 11, 208.45, 209.0, 20)
    assert (px, why, k) == (pytest.approx(208.60), "time", 20)               # 時間切れ＝その足の始値（売値）
    bar({"GBPJPY": g}, "GBPJPY", 12, 208.30, 208.35, 208.20, 208.30)
    assert S.simulate(g, 1, 11, 208.45, 209.0, 20)[0] == pytest.approx(208.30)   # 窓をあけたら始値


def test_data_states():
    G, pv = world()
    assert S.data_state(G, L, pv) is None
    H = {p: g.copy() for p, g in G.items()}
    for g in H.values():
        g[S.OFF + L // 5:S.OFF + (L + S.SIG_TO) // 5 + 1, :] = np.nan
    assert S.data_state(H, L, pv) == "closed"
    H = {p: g.copy() for p, g in G.items()}
    H["EURAUD"][S.OFF + 100:S.OFF + 112, :] = np.nan
    assert S.data_state(H, L, pv) == "東京の線の足が足りない"
    assert S.data_state(G, L, dict(pv, AUDUSD=None)) == "ピボットの前の1日が無い"
    H = {p: g.copy() for p, g in G.items()}
    H["USDJPY"][K + 10:K + 15, :] = np.nan
    assert S.data_state(H, L, pv) == "ロンドンの4時間の足が足りない"


# ── 値段を取る（prep） ──

def test_prep_adds_only_fridays_to_sc1_bars_and_resumes(monkeypatch, tmp_path):
    import lzma
    import gold_bars as G
    thu, fri = dt.date(2025, 12, 4), dt.date(2025, 12, 5)
    monkeypatch.setattr(S, "utc_days", lambda y: [thu, fri])
    monkeypatch.setattr(S1, "utc_days", lambda y: [thu])
    sc1 = str(tmp_path / "sc1")
    for p in S.OLD:                                                        # SC1 の置き場（木曜の5分足6本）
        t = np.arange(S1.day_utc0(thu), S1.day_utc0(thu) + 1800, 300, dtype=np.int64)
        b = np.full((6, 8), BASE[p])
        os.makedirs(os.path.join(sc1, "2025"), exist_ok=True)
        np.savez_compressed(S1.bars_path(sc1, 2025, p), t5=t, b5=b, t15=t[::3], c15=b[::3, 3])
    calls, fail = [], {"on": True}

    def get(side, day, sym):
        calls.append((sym, side, day))
        if fail["on"] and sym == "AUDUSD" and side == "ASK" and day == fri:
            return "HTTP 503"
        v = int(round(BASE[sym] / S.POINT[sym])) + (20 if side == "ASK" else 0)
        rec = np.array([(m * 60, v, v, v, v, 1.0) for m in range(30)], dtype=S1.REC)
        return lzma.compress(rec.tobytes())

    monkeypatch.setattr(G, "get", get)
    raw, bars = str(tmp_path / "raw"), str(tmp_path / "bars")
    S.prep(2025, raw, bars, sc1, workers=2, log=lambda *a: None)
    assert len(calls) == 4 * 2 + 6 * 2 * 2                                  # 4ペアは金曜だけ・6ペアは両方の日
    assert {c[2] for c in calls if c[0] in S.OLD} == {fri}
    assert not os.path.exists(S.done_path(bars, 2025))
    fail["on"], calls[:] = False, []
    S.prep(2025, raw, bars, sc1, workers=2, log=lambda *a: None)
    assert calls == [("AUDUSD", "ASK", fri)] and os.path.exists(S.done_path(bars, 2025))   # 続きだけ取る
    z = np.load(S1.bars_path(bars, 2025, "GBPJPY"))
    assert len(z["t5"]) == 12 and np.all(np.diff(z["t5"]) > 0)              # 木曜（SC1）＋金曜
    z = np.load(S1.bars_path(bars, 2025, "USDJPY"))
    assert len(z["t5"]) == 12 and z["b5"][0, S.AO] == pytest.approx(155.42)


# ── 年ごと・判定 ──

def test_check_shard_has_no_profit(monkeypatch):
    G, pv = world()
    monkeypatch.setattr(S, "year_rows", lambda y, b: iter([S.eval_day(G, pv, DAY, L)]))
    s = S.shard(2025, "check")
    c = s["counts"]
    assert "trades" not in s and c["trades"] == 1 and c["lines"] == {"GBPJPY 15分足の EMA10": 1, "GBPUSD 15分足の EMA10": 1}
    assert c["legs"] == {"2": 1} and c["cur_side"] == {"GBP 最強": 1} and c["usdjpy"] == {"ドル円レンジ": 1}
    txt = json.dumps(s, ensure_ascii=False)
    assert "net" not in txt and "exit" not in txt and "why" not in txt
    assert "trades" in S.shard(2025, "run")


def fake_trade(day, nets, cur="GBP", side=1):
    s = dt.datetime(day.year, day.month, day.day, 8, 35, tzinfo=dt.timezone.utc)
    legs = []
    for p, net in zip((cur + "JPY", cur + "USD"), nets):
        px = 200.0 if p.endswith("JPY") else 1.25
        legs.append({"pair": p, "side": side, "line": "MA", "line_px": px, "entry": px, "stop": px - side * 5 * S.PIP[p],
                     "tp": None, "room": None, "tokyo_break": True, "exit": px + side * net * S.PIP[p], "why": "time",
                     "net": net, "cost": 1.5, "entry_time": s.isoformat().replace("+00:00", "Z"),
                     "exit_time": (s + dt.timedelta(minutes=150)).isoformat().replace("+00:00", "Z")})
    return {"day": day.isoformat(), "cur": cur, "cur_side": side, "usdjpy": "range", "follow": True,
            "signal_time": legs[0]["entry_time"], "minute_after_open": 35, "legs": legs, "net": round(sum(nets), 4)}


def shards(mode, per_year=8):
    out = []
    rng = np.random.default_rng(1)
    for y in S.YEARS:
        tr = []
        for i, d in enumerate(S1.jst_days(y)[::20][:per_year]):
            v = float(rng.normal(6.0, 10.0))
            cur, side = ("GBP", -1) if i % 2 else ("EUR", 1)
            tr.append(fake_trade(d, (round(v / 2, 2), round(v / 2, 2)), cur, side))
        c = {"days": 200, "closed": 2, "missing": {"東京の線の足が足りない": 1}, "ok": 197, "trades": len(tr), "no_tp": 0,
             "legs": {"2": len(tr)}, "cur_side": {}, "usdjpy": {}, "lines": {}, **{k: 1 for k in S.STAGES}}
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
    (tmp_path / "PILLAR_PREREG.md").write_text(
        f"## SC2（2026-12-06 登録）\n道具の指紋 `{S.code_sha()[:12]}`・SC1 の道具 `{S.code_sha('sc_lab.py')[:12]}`\n", encoding="utf-8")
    return tmp_path


def test_judge_order_and_once(root, tmp_path):
    out_j, out_m = str(tmp_path / "sc2-lab.json"), str(tmp_path / "sc2-lab.md")
    run_dir, chk_dir = str(tmp_path / "run"), str(tmp_path / "chk")
    write_shards(run_dir, shards("run"))
    write_shards(chk_dir, shards("check"))
    with pytest.raises(SystemExit):
        S.judge("run", run_dir, root=str(root), out_json=out_j, out_md=out_m)          # check より先には数えない
    d = S.judge("check", chk_dir, root=str(root), out_json=out_j, out_md=out_m)
    assert d["stage"] == "checked" and "pooled" not in d and d["counts"]["trades"] == 8 * len(S.YEARS)
    d = S.judge("run", run_dir, root=str(root), out_json=out_j, out_md=out_m)
    assert d["stage"] == "done" and d["verdicts"]["SC2"]["status"] == "plus" and d["pooled"]["n"] == 136
    assert set(d["pooled"]["by_cur_side"]) == {"EUR 最強", "GBP 最弱"} and d["pooled"]["by_legs"]["2ペア"]["n"] == 136
    rec = json.load(open(root / "recheck" / "audits.json", encoding="utf-8"))["SC2"]
    assert rec["passed"] and rec["fingerprint"].startswith(d["audit_fingerprint"])
    assert "点検の指紋" in open(out_m, encoding="utf-8").read()
    with pytest.raises(SystemExit):
        S.judge("run", run_dir, root=str(root), out_json=out_j, out_md=out_m)          # 1回だけ


def test_judge_needs_both_fingerprints(root, tmp_path):
    d = str(tmp_path / "chk")
    write_shards(d, shards("check"))
    (root / "PILLAR_PREREG.md").write_text(f"## SC2\n道具の指紋 `{S.code_sha()[:12]}`\n", encoding="utf-8")   # SC1 の道具の指紋が無い
    with pytest.raises(SystemExit):
        S.judge("check", d, root=str(root), out_json=str(tmp_path / "o.json"), out_md=str(tmp_path / "o.md"))
    write_shards(str(tmp_path / "short"), shards("check")[1:])
    (root / "PILLAR_PREREG.md").write_text(f"`{S.code_sha()[:12]}` `{S.code_sha('sc_lab.py')[:12]}`\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        S.judge("check", str(tmp_path / "short"), root=str(root), out_json=str(tmp_path / "o.json"), out_md=str(tmp_path / "o.md"))


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
