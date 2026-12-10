# -*- coding: utf-8 -*-
"""oj6_forward.py（OJ6F 決まりの紙 v6 の押し目・機械の前向き）のテスト。作り物の足だけ・ネットは使わない"""
import datetime as dt
import json
import lzma
import os
import sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))
import oj6  # noqa: E402
import oj6_forward as W  # noqa: E402
from test_oj6 import DAY, frame  # noqa: E402

D0 = dt.date(2026, 12, 1)


# ── 日の選び方 ─────────────────────────────────────

def test_target_days_are_mon_to_thu_from_the_start_and_before_today():
    got = W.target_days(dt.date(2026, 12, 8), "2026-12-02", done=set())
    assert got == ["2026-12-02", "2026-12-03", "2026-12-07"]                 # 金土日と、今日（火）は数えない
    assert W.target_days(dt.date(2026, 12, 8), "2026-12-02", done={"2026-12-02"}) == ["2026-12-03", "2026-12-07"]
    assert W.target_days(dt.date(2026, 12, 2), "2026-12-02", done=set()) == []


def test_utc_days_skip_saturday_and_reach_back_four_days():
    assert W.utc_days("2026-12-07") == ["2026-12-03", "2026-12-04", "2026-12-06", "2026-12-07"]   # 月曜：木・金・日・月
    assert W.utc_days("2026-12-02") == ["2026-11-28", "2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02"][1:]


# ── Dukascopy の1分足 → 5分足（OJ5 の C・B と同じ） ───────────────────────

def bi5(rows):
    """[(秒, 始, 終, 安, 高, 量)]（値は 0.001 円の整数）→ 圧縮したバイト列"""
    a = np.array(rows, dtype=W.REC)
    return lzma.compress(a.tobytes(), format=lzma.FORMAT_ALONE)


def test_parse_day_reads_the_dukascopy_record():
    m = W.parse_day(lzma.decompress(bi5([(0, 150000, 150010, 149990, 150020, 1.5), (60, 150010, 150005, 150000, 150015, 0.0)])), dt.date(2026, 12, 1))
    assert list(m.index) == [pd.Timestamp("2026-12-01 00:00", tz="UTC"), pd.Timestamp("2026-12-01 00:01", tz="UTC")]
    assert (m["o"].iloc[0], m["c"].iloc[0], m["l"].iloc[0], m["h"].iloc[0]) == pytest.approx((150.0, 150.01, 149.99, 150.02))
    assert W.parse_day(b"", dt.date(2026, 12, 1)).empty


def test_minutes_need_both_sides_and_some_volume():
    bid = W.parse_day(lzma.decompress(bi5([(0, 150000, 150010, 149990, 150020, 1.0), (60, 150010, 150010, 150010, 150010, 0.0), (120, 150010, 150020, 150000, 150030, 1.0)])), D0)
    ask = W.parse_day(lzma.decompress(bi5([(0, 150012, 150022, 150002, 150032, 1.0), (60, 150022, 150022, 150022, 150022, 0.0)])), D0)
    m = W.join_sides(bid, ask)
    assert len(m) == 1 and m["ao"].iloc[0] == pytest.approx(150.012)       # 2本目は量が0・3本目は買値が無い


def test_to_5m_uses_the_bid_and_the_first_minute_spread_with_a_floor():
    idx = pd.date_range("2026-12-01 06:00", periods=6, freq="1min", tz="UTC")
    m = pd.DataFrame({"bo": [150.00, 150.01, 150.02, 150.03, 150.04, 150.05], "bh": [150.01, 150.05, 150.03, 150.04, 150.05, 150.06],
                      "bl": [149.99, 150.00, 149.95, 150.02, 150.03, 150.04], "bc": [150.01, 150.02, 150.03, 150.04, 150.05, 150.06],
                      "ao": [150.03, 150.02, 150.03, 150.04, 150.05, 150.055]}, index=idx)
    b = W.to_5m(m, 0.011)
    assert list(b.index) == [pd.Timestamp("2026-12-01 06:00", tz="UTC"), pd.Timestamp("2026-12-01 06:05", tz="UTC")]
    r = b.iloc[0]
    assert (r["open"], r["high"], r["low"], r["close"], r["so"]) == pytest.approx((150.00, 150.05, 149.95, 150.05, 0.03))   # 終値＝5本目の1分の終値
    assert b.iloc[1]["so"] == pytest.approx(0.011)                          # 0.005 は下限 1.1pips まで上げる


def test_complete_day_needs_bars_until_2055_for_every_pair():
    D = oj6.build({p: frame(p) for p in oj6.PAIRS}, DAY, DAY)
    assert W.complete(D, D["days"][DAY]) is True
    cut = {p: frame(p)[lambda x: x.index < pd.Timestamp(f"{DAY} 20:00", tz="Asia/Tokyo")] for p in oj6.PAIRS}
    D = oj6.build(cut, DAY, DAY)
    assert W.complete(D, D["days"][DAY]) is False


# ── 1日を数える ─────────────────────────────────────

def scene_frames():
    from test_oj6 import UP  # noqa: F401
    eur = {"15:40": (-6, 12, -6, 10), "15:45": (10, 25, 9, 24), "15:50": (24, 40, 23, 38), "15:55": (38, 39, 30, 32), "16:00": (32, 33, 20, 22), "16:05": (22, 23, 16, 18)}
    usd = {"15:40": (-6, 12, -6, 10), "15:45": (10, 25, 9, 24), "15:50": (24, 40, 23, 38), "15:55": (38, 39, 30, 32), "16:00": (32, 33, 10, 10), "16:05": (10, 11, 4, 6)}
    gbp = {"15:40": (-6, 12, -6, 10), "15:45": (10, 12, 9, 11), "15:50": (11, 12, 10, 11)}
    return {"EURJPY": frame("EURJPY", eur), "USDJPY": frame("USDJPY", usd), "GBPJPY": frame("GBPJPY", gbp)}


def test_count_day_records_the_trade_with_exit_and_add(monkeypatch):
    monkeypatch.setattr(oj6, "flags6", lambda *a, **k: {x: True for x in oj6.V6_FLAGS})
    st, tr = W.count_day(scene_frames(), DAY, oj6.NO_EVENTS)
    assert st["status"] == "counted" and st["n"] == 1 and st["stage"]["in"] == 1
    t = tr[0]
    assert (t["c"], t["day"], t["jst"], t["pair"], t["side"], t["win"]) == ("OJ6", DAY, "2026-12-01 16:10", "EURJPY", "buy", "before")
    assert t["exit"] in oj6.EXITS and isinstance(t["pips"], float) and isinstance(t["add"], bool)
    assert t["w_pips"] == pytest.approx(21.0) and t["cost_pips"] == pytest.approx(1.0)


def test_count_day_with_the_real_six_finds_nothing_here():
    st, tr = W.count_day(scene_frames(), DAY, oj6.NO_EVENTS)
    assert st["status"] == "counted" and st["n"] == 0 and tr == [] and "run3" not in st["stage"]


def test_count_day_short_day_is_not_counted():
    f = {p: frame(p, skip=tuple(f"{h:02d}:{m:02d}" for h in (9, 10) for m in range(0, 60, 5))) for p in oj6.PAIRS}
    st, tr = W.count_day(f, DAY, oj6.NO_EVENTS)
    assert st["status"] == "short" and tr == []


# ── 積み上げと判定 ───────────────────────────────────

def moved(f, day):
    g = f.copy()
    g.index = g.index + pd.Timedelta(days=(dt.date.fromisoformat(day) - D0).days)
    return g


def fake_loader(ready):
    def load(day):
        return {p: moved(frame(p), day) for p in oj6.PAIRS} if day in ready else None
    return load


def test_update_counts_each_day_once_and_waits_for_data(monkeypatch):
    monkeypatch.setattr(W, "START", "2026-12-01")
    st = W.empty_state()
    W.update(st, dt.date(2026, 12, 3), fake_loader({"2026-12-01"}), events=oj6.NO_EVENTS)
    assert set(st["days"]) == {"2026-12-01"} and st["days"]["2026-12-01"]["status"] == "counted"   # 12/02 はまだ足がそろわない＝待つ
    W.update(st, dt.date(2026, 12, 4), fake_loader({"2026-12-01", "2026-12-02"}), events=oj6.NO_EVENTS)
    assert set(st["days"]) == {"2026-12-01", "2026-12-02"}
    W.update(st, dt.date(2026, 12, 9), fake_loader(set()), events=oj6.NO_EVENTS)
    assert st["days"]["2026-12-03"]["status"] == "nodata" and "2026-12-07" not in st["days"]       # 5日待っても無い日は数えない・12/07 はまだ待つ


def trades(n, mean, days=None):
    rng = np.random.default_rng(1)
    xs = rng.normal(mean, 5.0, n)
    return [{"c": "OJ6", "day": (days or (lambda i: f"2027-{1 + i // 28:02d}-{1 + i % 28:02d}"))(i), "pips": float(x), "r": float(x / 10), "exit": "time", "win": "after", "add": False}
            for i, x in enumerate(xs)]


def test_judge_once_at_150():
    st = W.empty_state()
    st["trades"] = trades(149, 3.0)
    W.judge(st, dt.date(2027, 6, 1))
    assert st["verdicts"] == {}
    st["trades"] = trades(150, 3.0)
    W.judge(st, dt.date(2027, 6, 1))
    v = st["verdicts"]["OJ6"]
    assert v["status"] == "plus" and v["n"] == 150 and v["lo"] > 0 and v["decided_on"] == "2027-06-01"
    st["trades"] = trades(160, -3.0)
    W.judge(st, dt.date(2027, 7, 1))
    assert st["verdicts"]["OJ6"]["status"] == "plus"                       # 1回だけ（あとから変えない）


def test_judge_stop_when_the_range_touches_zero():
    st = W.empty_state()
    st["trades"] = trades(150, 0.0)
    W.judge(st, dt.date(2027, 6, 1))
    assert st["verdicts"]["OJ6"]["status"] == "stop"


def test_md_shows_counts_and_exits_but_no_average():
    st = W.empty_state()
    st["trades"] = trades(12, 3.0)
    st["days"] = {"2026-12-02": {"status": "counted", "n": 2, "stage": {"win": 2}}, "2026-12-03": {"status": "nodata"}}
    md = W.render_md(st)
    assert "12/150" in md and "60分" in md and "平均" not in md and "pips" not in md.split("## ")[1]
    st["verdicts"] = {"OJ6": {"status": "stop", "decided_on": "2027-06-01", "n": 150, "mean": -1.0, "lo": -2.0, "hi": 0.5, "reason": "x"}}
    assert "−1.00" in W.render_md(st) or "-1.00" in W.render_md(st)


def test_the_tool_stops_when_the_code_is_not_the_registered_one(tmp_path):
    p = tmp_path / "PILLAR_PREREG.md"
    p.write_text("登録の文（指紋なし）", encoding="utf-8")
    with pytest.raises(SystemExit):
        W.check_registered(str(p))
    p.write_text(f"道具の指紋 {W.code_sha('oj6.py')[:12]}・{W.code_sha('oj6_forward.py')[:12]}・数え始め {W.START}", encoding="utf-8")
    W.check_registered(str(p))


def test_state_file_round_trip(tmp_path):
    st = W.empty_state()
    st["trades"] = trades(2, 1.0)
    path = tmp_path / "x.json"
    W.save(st, str(path))
    back = W.load(str(path))
    assert back["trades"] == json.loads(json.dumps(st["trades"])) and back["fwd_start"] == W.START and back["goal"] == 150


def test_fetch_day_needs_the_day_and_the_day_before_but_not_the_warm_up(monkeypatch, tmp_path):
    import gold_bars as G
    rec = bi5([(k * 60, 150000, 150000, 150000, 150000, 1.0) for k in range(1440)])
    missing = set()

    def get(side, day, sym="X", **kw):
        return b"" if day.isoformat() in missing else rec
    monkeypatch.setattr(G, "get", get)
    out = W.fetch_day("2026-12-02", str(tmp_path / "a"))
    assert set(out) == set(oj6.PAIRS) and len(out["USDJPY"]) == 4 * 288 and out["EURJPY"]["so"].min() == pytest.approx(0.014)
    missing.add("2026-11-29")                                               # 温めるだけの日が無くても数える
    assert W.fetch_day("2026-12-02", str(tmp_path / "b")) is not None
    missing.add("2026-12-01")                                               # 前の日（日本時間の 8 時台）が無い＝まだ数えない
    assert W.fetch_day("2026-12-02", str(tmp_path / "c")) is None
    missing.discard("2026-12-01")
    missing.add("2026-12-02")
    assert W.fetch_day("2026-12-02", str(tmp_path / "d")) is None


if __name__ == "__main__":
    # pytest の形（tmp_path・monkeypatch などを使う）＝python で動かしても pytest で回す。.pytest_cache は書かない
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
