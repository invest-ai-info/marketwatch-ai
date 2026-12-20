# -*- coding: utf-8 -*-
"""J58R（open30_follow_r.py）のテスト。2026-12-20 夜 新設。値動きはすべて作り物。
確かめること＝①事前登録と定数 ②判定の言葉（J58 の確かめと同じ向き＝✅・逆＝✕・前が無い＝△）③主の朝が 2026-12-21 以降だけ・確かめは作らない
④J58 の定数を元に戻す ⑤ワークフロー（1回だけ・保管庫120日で起こす）と SYNC 禁忌。

実行:  python tests/test_open30_follow_r.py
"""
import datetime as dt
import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import open30_follow_lab as O  # noqa: E402
import open30_follow_r as R  # noqa: E402
import test_open30_follow_lab as TO  # noqa: E402


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## J58R J58 の数え直し：保管庫が120日になったら" in text
    assert R.R_FROM == "2026-12-21" and "2026-12-21 以降の朝だけ" in text
    assert R.NEED_DAYS == 120 and "n_days が **120 以上**" in text and R.MIN_MAIN_DAYS == 50 and "50朝以上" in text
    assert set(R.PREV_DIR) == {"Q1-y2", "Q3-y1", "Q5-y1", "Q5-y2"} and all(v == O.DOWN for v in R.PREV_DIR.values())
    d = json.load(open("open30-follow-lab.json", encoding="utf-8"))["result"]["qs"]          # J58 の出力と合っている
    got = {f"{k}-{c}": d[k][c]["dir_conf"] for k in d for c in d[k] if d[k][c]["dir_conf"]}
    assert got == R.PREV_DIR


def test_verdict_r():
    assert R.verdict_r(O.DOWN, O.DOWN, O.UP) == "✅ 確かめられた：戻る"
    assert R.verdict_r(O.UP, O.DOWN, O.UP).startswith("✕ 向きが逆")
    assert R.verdict_r(O.UP, None, O.UP) == "△ 新しい朝だけ：続く" and R.verdict_r(None, O.DOWN, O.UP) == "見えない"


def test_load_only_new_mornings_and_restores_constants():
    days = TO._weekdays("2026-11-20", 40)

    def fetch(code, iv, rng):
        assert iv == "1d"
        return [(dt.datetime.combine(dt.date.fromisoformat(d), dt.time(0), TO.JST), 100.0, 103.0, 97.0, 100.0, 5e6) for d in days]

    class Arc:
        def by_day(self, code):
            return {d: TO._bars5(d, [(100, 101, 99, 100.5)] * 5) for d in days}

    A, miss = R.load(["1301"], fetch, Arc())
    dd = [dt.date.fromordinal(int(x)).isoformat() for x in A[:, O.C["day"]]]
    assert dd and min(dd) >= R.R_FROM and (A[:, O.C["sample"]] == O.MAIN).all()
    assert (O.MAIN_FROM, O.CONF_TO) == ("2026-10-08", "2026-10-07")


def test_workflows_and_sync_forbidden():
    wf = open(".github/workflows/open30-follow-r.yml", encoding="utf-8").read()
    assert "python tests/test_open30_follow_r.py" in wf and "options: [check, auto, run, relist]" in wf
    assert "もう数えた" in wf and "restore-keys: jp5m-archive-" in wf
    arc = open(".github/workflows/jp-5m-archive.yml", encoding="utf-8").read()
    assert '"$n" -ge 120' in arc and "open30-follow-r.yml/dispatches" in arc and "inputs[mode]=auto" in arc
    assert '"open30-follow-lab-r.json", "open30-follow-lab-r.md"' in open("check_site_consistency.py", encoding="utf-8").read()
    assert '"open30-follow-lab-r.json"' in open("verified_list.py", encoding="utf-8").read()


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
