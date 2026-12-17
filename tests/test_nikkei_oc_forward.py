# -*- coding: utf-8 -*-
"""NR13F（nikkei_oc_forward.py）のテスト。2026-12-17 新設。値動きは作り物。

確かめること＝①決まりが NR13 の5番と同じ（同じ日に同じ損益）②数え始めより前と、まだ書けない時刻の日は書かない
③一度書いた日は書き換えない（あとで値段が変わっても）④判定（50回か3年・途中で止める・20回未満は判定できない）
⑤もう判定したら数えない ⑥登録の文に指紋。
実行:  python tests/test_nikkei_oc_forward.py
"""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import nikkei_oc_forward as F  # noqa: E402
import nikkei_oc_lab as X  # noqa: E402
from test_nikkei_oc_lab import frames  # noqa: E402

JST = X.JST


def _tmp():
    tmp = tempfile.mkdtemp()
    with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
        f.write(f"## NR13F テスト\n指紋 `{F.code_sha()[:12]}`\n")
    return tmp


def test_key_is_the_nr13_pick():
    assert X.cell_name(F.KEY_A) == "窓 +1％より上・前の日の昼 下げた・損切り0.5％"
    assert X.cell_name(F.KEY_B) == "窓 +1％より上・前の日の昼 下げた・損切りなし"


def test_same_numbers_as_nr13():
    df, us = frames(seed=5)
    st = F.empty_state()
    st["fwd_start"], st["end"] = "2015-01-01", "2016-12-31"
    F.add_days(st, df, us, dt.datetime(2026, 12, 20, 18, tzinfo=JST), log=lambda *_: None)
    d = X.features(df, us)
    M, R = X.masks(d), X.returns(d)
    k = X.mask_of(M, F.KEY_A) & (d.index >= "2015-01-01") & (d.index <= "2016-12-31")
    want = [(ts.date().isoformat(), round(float(r), 6)) for ts, r in zip(d.index[k], R[1][k])]
    got = [(t["d"], t["net"]) for t in st["trades"]]
    assert got == want and len(got) > 3, (len(got), len(want))


def test_only_days_after_start_and_after_close():
    df, us = frames(seed=6, end="2027-01-08")
    st = F.empty_state()
    F.add_days(st, df, us, dt.datetime(2026, 12, 22, 16, 59, tzinfo=JST), log=lambda *_: None)
    assert min(st["days"]) == "2026-12-18" and max(st["days"]) == "2026-12-21"      # 22日は 17時より前＝まだ書かない
    F.add_days(st, df, us, dt.datetime(2026, 12, 22, 17, 0, tzinfo=JST), log=lambda *_: None)
    assert max(st["days"]) == "2026-12-22"


def test_written_days_are_frozen():
    df, us = frames(seed=7, end="2027-03-31")
    st = F.empty_state()
    F.add_days(st, df, us, dt.datetime(2027, 3, 31, 18, tzinfo=JST), log=lambda *_: None)
    before = json.dumps(st, sort_keys=True)
    df2 = df.copy()
    df2["Close"] = df2["Close"] * 1.01
    assert F.add_days(st, df2, us, dt.datetime(2027, 3, 31, 18, tzinfo=JST), log=lambda *_: None) == 0
    assert json.dumps(st, sort_keys=True) == before


def _with(n, val, sd=0.0):
    st = F.empty_state()
    rng = np.random.default_rng(1)
    st["trades"] = [{"d": f"2027-01-{i % 28 + 1:02d}", "arm": "A", "net": val + (rng.normal(0, sd) if sd else 0.0), "net_nostop": 0.0}
                    for i in range(n)]
    return st


def test_decide_rules():
    early = dt.date(2028, 1, 1)
    assert F.decide(_with(49, 0.002, 0.007), early) is None
    assert F.decide(_with(50, 0.003, 0.007), early)[0] == "plus"
    assert F.decide(_with(50, -0.001, 0.007), early)[0] == "stop"
    assert F.decide(_with(25, -0.005, 0.003), early)[0] == "stop"           # 25回ではっきりマイナス
    assert F.decide(_with(30, 0.002, 0.007), early) is None
    end = dt.date(2029, 12, 18)
    assert "判定できない" in F.decide(_with(19, 0.01, 0.007), end)[1]
    assert F.decide(_with(40, 0.004, 0.007), end)[0] == "plus"


def test_main_writes_and_stops_after_verdict():
    df, us = frames(seed=8, end="2027-01-08")
    tmp = _tmp()
    try:
        sj, sm = os.path.join(tmp, "s.json"), os.path.join(tmp, "s.md")
        assert F.main(now_jst=dt.datetime(2027, 1, 8, 18, tzinfo=JST), frames=(df, us), state=sj, out_md=sm, root=tmp) == 0
        st = json.load(open(sj, encoding="utf-8"))
        assert st["titles"] == {"A": F.TITLE} and len(st["days"]) > 5 and st["code_sha256"] == F.code_sha()
        assert "投資助言ではありません" in open(sm, encoding="utf-8").read()
        st["verdicts"]["A"] = {"status": "stop", "reason": "テスト", "decided_on": "2027-01-08"}
        json.dump(st, open(sj, "w", encoding="utf-8"))
        F.main(now_jst=dt.datetime(2027, 1, 9, 18, tzinfo=JST), frames=(df, us), state=sj, out_md=sm, root=tmp)
        assert json.load(open(sj, encoding="utf-8")) == st
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_unregistered_tool_refuses():
    tmp = tempfile.mkdtemp()
    try:
        with open(os.path.join(tmp, "PILLAR_PREREG.md"), "w", encoding="utf-8") as f:
            f.write("## NR13F 指紋なし\n")
        try:
            F.check_registered(os.path.join(tmp, "PILLAR_PREREG.md"))
            raise AssertionError("指紋が無ければ数えない")
        except SystemExit:
            pass
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_prereg_matches_the_code():
    F.check_registered(os.path.join(ROOT, F.PREREG))


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"✅ {name}")
            except (Exception, SystemExit) as e:  # noqa: BLE001
                fails += 1
                print(f"❌ {name}: {type(e).__name__}: {e}")
    sys.exit(1 if fails else 0)
