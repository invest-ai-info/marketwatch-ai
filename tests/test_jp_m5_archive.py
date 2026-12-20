# -*- coding: utf-8 -*-
"""日本株の5分足の保管庫（jp_m5_archive.py）のテスト。2026-12-20 新設。

値動きはすべて作り物。確かめること＝①新しく取った (銘柄, 日) は新しい方で置き換え、保管庫にしか無い日は残す
②縮める上書きを止める（日が欠ける・保管庫が戻らないのに状態ファイルは日数あり）③読み方（日ごと）と分割の直し
④ワークフロー（古い鍵は新しい鍵を確かめてから消す）と SYNC 禁忌。

実行:  python tests/test_jp_m5_archive.py     （pytest 不要。pytest でも動く）
"""
import datetime as dt
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import jp_m5_archive as A  # noqa: E402

JST = A.JST


def _rows(day, price, n=3):
    t = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(9, 5), JST)
    return [(t + dt.timedelta(minutes=5 * i), price, price, price, price, 100.0) for i in range(n)]


def _part(by_code):
    codes = sorted(by_code)
    ci, t, v = A.pack(by_code, codes)
    return {"codes": np.array(codes), "code": ci, "t": t, "v": v}


def test_merge_replaces_new_days_and_keeps_old():
    old = _part({"1001": _rows("2026-10-01", 10) + _rows("2026-10-02", 11), "1002": _rows("2026-10-01", 20)})
    new = _part({"1001": _rows("2026-10-02", 99) + _rows("2026-10-05", 12), "1003": _rows("2026-10-05", 30)})
    m = A.merge(old, [new])
    arc = {c: {} for c in ("1001", "1002", "1003")}
    for ci, t, v in zip(m["code"], m["t"], m["v"]):
        code = str(m["codes"][ci])
        d = dt.datetime.fromtimestamp(int(t), JST).date().isoformat()
        arc[code].setdefault(d, []).append(float(v[3]))
    assert arc["1001"] == {"2026-10-01": [10.0] * 3, "2026-10-02": [99.0] * 3, "2026-10-05": [12.0] * 3}
    assert arc["1002"] == {"2026-10-01": [20.0] * 3} and arc["1003"] == {"2026-10-05": [30.0] * 3}
    # 同じものを2回足しても増えない
    m2 = A.merge(m, [new])
    assert len(m2["t"]) == len(m["t"])
    # 時刻の順（銘柄の中で）
    for c in range(len(m["codes"])):
        ts = m["t"][m["code"] == c]
        assert (np.diff(ts) > 0).all()


def test_full_days_and_guard():
    many = {f"{1000 + i}": _rows("2026-10-01", 10) + _rows("2026-10-02", 10) for i in range(5)}
    old = _part(many)
    assert A.full_days(old, min_codes=5) == [dt.date(2026, 10, 1), dt.date(2026, 10, 2)]
    shrunk = _part({k: _rows("2026-10-02", 10) for k in many})
    A_min = A.FULL_DAY_MIN_CODES
    try:
        A.FULL_DAY_MIN_CODES = 5
        A.full_days.__defaults__ = (5,)
        assert "欠ける" in A.guard(old, shrunk, None)
        assert A.guard(old, A.merge(old, [shrunk]), None) is None
        assert "見つからない" in A.guard(None, shrunk, {"n_days": 40})
        assert A.guard(None, shrunk, None) is None and A.guard(None, shrunk, {"n_days": 0}) is None
    finally:
        A.FULL_DAY_MIN_CODES = A_min
        A.full_days.__defaults__ = (A_min,)


def test_cli_merge_roundtrip_and_reader():
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "part-0.npz")
        np.savez_compressed(p, **_part({"7203": _rows("2026-12-21", 3000, 6)}), missing="[]")
        arc, st = os.path.join(d, "jp5m", "jp5m.npz"), os.path.join(d, "s.json")
        assert A.main(["merge", "--archive", arc, "--out", arc, "--status", st, p]) == 0
        r = A.load(arc).by_day("7203")
        assert list(r) == ["2026-12-21"] and len(r["2026-12-21"]) == 6 and r["2026-12-21"][0][0].hour == 9
        import json
        s = json.load(open(st, encoding="utf-8"))
        assert s["n_bars"] == 6 and "値段" in s["note"] and "close" not in json.dumps(s)
        # 保管庫を消して状態ファイルだけ残すと、上書きしない（日数0なら通る）
        os.remove(arc)
        json.dump({"n_days": 3}, open(st, "w"))
        assert A.main(["merge", "--archive", arc, "--out", arc, "--status", st, p]) == 1 and not os.path.exists(arc)


def test_scale_to_daily():
    bars = _rows("2026-11-04", 2000, 2)
    assert A.scale_to_daily(bars, 2010) == bars
    s = A.scale_to_daily(bars, 1000)                  # 1:2 の分割の前の足
    assert s[0][4] == 1000 and s[0][5] == 200


def test_workflow_and_sync_forbidden():
    wf = open(".github/workflows/jp-5m-archive.yml", encoding="utf-8").read()
    assert "python tests/test_jp_m5_archive.py" in wf and "restore-keys: jp5m-archive-" in wf
    assert "key: jp5m-archive-${{ github.run_id }}" in wf and "grep -qx \"$new\"" in wf
    assert "git add jp-5m-archive.json" in wf and "retention-days: 90" in wf
    assert '"jp-5m-archive.json"' in open("check_site_consistency.py", encoding="utf-8").read()


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"✅ {name}")
            except AssertionError as e:
                fails += 1
                print(f"❌ {name}: {e}")
            except Exception as e:  # noqa: BLE001
                fails += 1
                print(f"💥 {name}: {type(e).__name__}: {e}")
    sys.exit(1 if fails else 0)
