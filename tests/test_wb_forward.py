# -*- coding: utf-8 -*-
"""WBF（wb_forward.py）のテスト＝作った値段で、①1分足→1時間足のまとめ ②合図と出口が WB1 と同じ計算になる
③ロンドンの外の合図は数えない ④取れなかった週は取り直す・一度記録した週は書き換えない ⑤判定（20回の見込み・40回）
⑥登録の文・置き場の登録（SYNC禁忌・検証済みリスト・研究の地図・番付・100万円の物差し）。

実行:  python tests/test_wb_forward.py     （pytest 不要。pytest でも動く）
"""
import datetime as dt
import lzma
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import fx_bars as FB  # noqa: E402
import wb_forward as W  # noqa: E402

UTC = dt.timezone.utc
PIP = 0.0001
HALF = 0.00005           # 売り買いの差の半分


def _path(signal_hour_utc=8):
    """UTC の時 → 中値の (o, h, l, c)。前の週は 1.9000〜1.9100 を行き来・今週は火曜の signal_hour に上に抜けて水曜に利確まで上げる"""
    out = {}
    t = dt.datetime(2026, 12, 13, 22, tzinfo=UTC)
    end = dt.datetime(2026, 12, 25, 20, tzinfo=UTC)
    i = 0
    while t <= end:
        if t.weekday() == 5 or (t.weekday() == 4 and t.hour > 20) or (t.weekday() == 6 and t.hour < 22):
            t += dt.timedelta(hours=1)
            continue
        if t < dt.datetime(2026, 12, 20, 22, tzinfo=UTC):          # 前の週
            lo = 1.9000 if i % 2 else 1.9040
            out[t] = (lo + 0.003, lo + (0.006 if i % 7 else 0.0060), lo, lo + 0.003)
            if i == 10:
                out[t] = (1.9050, 1.9100, 1.9000, 1.9050)
        else:
            sig = dt.datetime(2026, 12, 22, signal_hour_utc, tzinfo=UTC)
            if t < sig:
                out[t] = (1.9050, 1.9060, 1.9040, 1.9050)
            elif t == sig:
                out[t] = (1.9090, 1.9110, 1.9085, 1.9105)
            elif t == dt.datetime(2026, 12, 23, 10, tzinfo=UTC):
                out[t] = (1.9105, 1.9140, 1.9100, 1.9130)
            else:
                out[t] = (1.9105, 1.9110, 1.9095, 1.9105)
        i += 1
        t += dt.timedelta(hours=1)
    return out


def _bytes(path, side, day):
    """その日の1分足（各時の0分に1本・取引量1）のバイト列（伸張前＝lzma で縮めたもの）"""
    k = FB.point("GBPAUD")
    sh = -HALF if side == "BID" else HALF
    rows = []
    for t, (o, h, l, c) in sorted(path.items()):
        if t.date() == day:
            sec = (t - dt.datetime(day.year, day.month, day.day, tzinfo=UTC)).seconds
            rows.append((sec, round((o + sh) / k), round((c + sh) / k), round((l + sh) / k), round((h + sh) / k), 1.0))
    if not rows:
        return b""
    return lzma.compress(np.array(rows, dtype=FB.REC).tobytes())


def _getter(path, fail=()):
    def g(side, day):
        if day in fail:
            return "HTTP 503"
        return _bytes(path, side, day)
    return g


def test_hourly_aggregates_minutes():
    t0 = dt.datetime(2026, 12, 22, 8, tzinfo=UTC)
    bid = [(t0, 1.0, 1.2, 0.9, 1.1, 1.0), (t0 + dt.timedelta(minutes=1), 1.1, 1.5, 1.0, 1.4, 2.0),
           (t0 + dt.timedelta(minutes=70), 2.0, 2.0, 2.0, 2.0, 1.0)]
    ask = [(m[0], m[1] + 0.1, m[2] + 0.1, m[3] + 0.1, m[4] + 0.1, m[5]) for m in bid]
    df = W.hourly(bid, ask)
    assert len(df) == 2
    r = df.iloc[0]
    assert (r["bo"], r["bh"], r["bl"], r["bc"], r["v"]) == (1.0, 1.5, 0.9, 1.4, 3.0)
    assert abs(r["ao"] - 1.1) < 1e-12 and abs(r["ah"] - 1.6) < 1e-12 and abs(r["ac"] - 1.5) < 1e-12


def test_week_trade_matches_week_break_rules():
    p = _path(8)                       # 08:00 UTC＝日本時間 17時＝ロンドン
    m = W.FWD_START
    got, errs = W.fetch_days(W.utc_days(m), _getter(p))
    assert not errs
    rec = W.week_trade(m, W.week_df(m, got))
    assert rec["status"] == "trade" and rec["side"] == 1 and rec["why"] == "TP", rec
    fill = 1.9100 + HALF + 0.5 * PIP
    tp = fill + 0.25 * 0.0100
    assert abs(rec["pnl"] - (tp - fill) / fill * 100) < 1e-6
    assert rec["entry"].startswith("2026-12-22T08:00") and rec["exit"].startswith("2026-12-23T10:00")
    assert rec["R_pips"] == 100.0
    assert "fill" not in rec           # 値段そのものは置かない


def test_signal_outside_london_is_not_counted():
    p = _path(2)                       # 02:00 UTC＝日本時間 11時＝東京
    m = W.FWD_START
    got, _ = W.fetch_days(W.utc_days(m), _getter(p))
    rec = W.week_trade(m, W.week_df(m, got))
    assert rec["status"] == "outside" and rec["jsth"] == 11


def test_update_retries_and_never_rewrites():
    p = _path(8)
    today = dt.date(2026, 12, 26)
    d1 = W.update({}, today, _getter(p, fail={dt.date(2026, 12, 22)}), log=lambda *_: None)   # 3回とも取れない
    assert d1["weeks"] == [] and d1["progress"]["L"] == 0          # 取れなかった→記録しない（次の回に取り直す）
    d2 = W.update(d1, today, _getter(p), log=lambda *_: None)
    assert [w["status"] for w in d2["weeks"]] == ["trade"] and d2["progress"]["L"] == 1
    d2["weeks"][0]["pnl"] = 9.9
    d3 = W.update(d2, today, _getter({}), log=lambda *_: None)    # 値段が無くても、記録した週は書き換えない
    assert d3["weeks"][0]["pnl"] == 9.9
    late = W.update({}, dt.date(2027, 1, 20), _getter(p, fail={dt.date(2026, 12, 22)}), log=lambda *_: None)
    assert late["weeks"][0]["status"] == "missing"                  # 14日を過ぎたら欠けとして記録
    assert d1["titles"] == {"L": W.TITLE} and d1["kind"] == "forward" and d1["fwd_start"] == "2026-12-21"


def test_fetch_retries_only_failed_files():
    calls = {}

    def g(side, day):
        calls[(side, day)] = calls.get((side, day), 0) + 1
        return "URLError" if (side, day) == ("BID", dt.date(2026, 12, 13)) and calls[(side, day)] < 3 else b""
    waits = []
    got, errs = W.fetch_days([dt.date(2026, 12, 13), dt.date(2026, 12, 14)], g, sleep=waits.append, log=lambda *_: None)
    assert not errs and len(got) == 4 and calls[("BID", dt.date(2026, 12, 13))] == 3 and calls[("ASK", dt.date(2026, 12, 14))] == 1
    assert waits == [W.ROUND_PAUSE, W.ROUND_PAUSE]
    got, errs = W.fetch_days([dt.date(2026, 12, 13)], lambda s, d: "HTTP 503", sleep=waits.append, log=lambda *_: None)
    assert len(errs) == 2 and not got


def test_done_weeks_waits_for_friday():
    assert W.done_weeks(dt.date(2026, 12, 25)) == []
    assert W.done_weeks(dt.date(2026, 12, 26)) == [dt.date(2026, 12, 21)]


def test_judge_rules():
    assert W.judge([0.1] * 19, "x") is None
    v = W.judge([-0.1] * 10 + [0.05] * 10, "2028-01-01")
    assert v["status"] == "stop" and v["n"] == 20                    # 20回で平均が0以下
    assert W.judge([0.2, -0.1] * 10, "x") is None                    # 20回でプラス→続ける
    xs = [0.2, 0.1] * 20
    assert W.judge(xs, "d")["status"] == "plus"
    xs = [0.5, -0.45] * 20
    assert W.judge(xs, "d")["status"] == "stop"                      # プラスでも t が足りない
    assert (W.GOAL_N, W.EARLY_N, W.T_NEED) == (40, 20, 1.685)


def test_registration_and_wiring():
    import check_site_consistency as C
    import edge_ranking as E
    import growth_yardstick as G
    import research_map as R
    import verified_list as V
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## WBF " in text and W.code_sha()[:12] in text
    assert {"wb-forward.json", "wb-forward.md"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "wb-forward.json" and s[2] == "WBF" for s in V.SOURCES)
    assert ("wb-forward.json", "L") in E.NOT_LISTED
    assert "wb-forward.json" in G.READERS
    assert getattr(R, "WBF_FWD", None) == "wb-forward.json"
    y = open(".github/workflows/wb-forward.yml", encoding="utf-8").read()
    assert "wb_forward.py run" in y and "wb-forward.json wb-forward.md" in y and "python tests/test_wb_forward.py" in y


def test_yardstick_reader_matches_records():
    import growth_yardstick as G
    d = {"fwd_start": "2026-12-21", "weeks": [{"week": "2026-12-21", "status": "trade", "pnl": 0.13, "exit": "2026-12-23T10:00:00+00:00"},
                                              {"week": "2026-12-28", "status": "no_signal"}]}
    rows, last = G.READERS["wb-forward.json"](d, "L", "2026-12-21")
    assert rows == [("2026-12-23", 0.13)] and last == "2027-01-01"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("ok", fn.__name__)
    print(f"all {len(fns)} passed")
