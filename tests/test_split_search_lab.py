# -*- coding: utf-8 -*-
"""SR1（split_search_lab.py）のテスト。2026-12-15 新設。値動きは作り物。

確かめること＝①金：時ごとの入る値・出る値・NY 17:00 をまたぐ形は数えない・次の日にまたがる形 ②日本株：WR1 と同じ数え方の
1つ（10％・10億円以上・業種の中・1週・下げ買い）が WR1 の値と一致 ③NT：NTR1 と同じ取引（戻る向き）と逆向き ④選び方は選ぶ期間だけ
⑤判定 ⑥check は損益を出さない → run を1回だけ ⑦登録。

実行:  python tests/test_split_search_lab.py
"""
import datetime as dt
import json
import os
import sys
import tempfile

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.chdir(ROOT)
import split_search_lab as S  # noqa: E402
import nikkei_overnight_lab as L  # noqa: E402
import weekly_reversal_lab as W  # noqa: E402

D = dt.date


def raises(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


def grid(days, price_fn):
    """UTC の日ごとの 1440本。price_fn(日, 分) → 値（None＝動いていない）"""
    n = len(days)
    B = {k: np.full((n, 1440), np.nan) for k in ("o", "h", "l", "c")}
    B["v"] = np.zeros((n, 1440))
    for k, d in enumerate(days):
        for m in range(1440):
            p = price_fn(d, m)
            if p is not None:
                B["o"][k, m] = B["c"][k, m] = p
                B["h"][k, m], B["l"][k, m] = p + 0.1, p
                B["v"][k, m] = 1
    B["dates"] = np.array([d.year * 10000 + d.month * 100 + d.day for d in days])
    return L.Grid(B)


def test_prereg_matches_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## SR1 " in text
    sec = text.split("## SR1 ")[1].split("\n## ")[0]
    assert S.code_sha()[:12] in sec, "登録の文に道具の指紋が無い"
    assert (S.TOP, round(S.ALPHA, 6), S.G_COST, len(S.G_HOURS) * len(S.G_HOLDS) * 2 * len(S.G_WDS)) == (5, round(0.05 / 15, 6), 0.30, 2016)
    assert len(S.W_FRACS) * len(S.W_BANDS) * len(S.W_REFS) * len(S.W_HOLDS) * 2 == 72
    assert len(S.N_LOOKS) * len(S.N_ZS) * len(S.N_HOLDS) * 2 == 160
    for word in ("2,016通り", "72通り", "160通り", "0.05÷15", "2016〜2022年", "2003〜2014年", "2015-09〜2021年", "t の大きい順に5つ"):
        assert word in sec, word


def test_gold_hours_rollover_and_next_day():
    days = [D(2023, 1, 9), D(2023, 1, 10)]                       # 月・火（1月＝NY 17:00 は UTC 22時）
    g = grid(days, lambda d, m: 2000.0 + (d - days[0]).days * 1440 + m)
    tr = S.g_trades(g)
    E, X = next((E, X) for dd, w, E, X in tr[(3, 2)] if dd == days[0])
    assert E == 2000.0 + 180 and X == 2000.0 + 299                 # 3:00 の始値 → 4:59 の終値
    assert not any(dd == days[0] for dd, *_ in tr.get((21, 2), []))   # 21〜23時は 22時（NY 17:00）をまたぐ
    assert any(dd == days[0] for dd, *_ in tr[(20, 2)])           # 20〜22時はまたがない（22時の前に出る）
    E, X = next((E, X) for dd, w, E, X in tr[(23, 6)] if dd == days[0])
    assert X == 2000.0 + 1440 + 299                                # 次の日の 4:59
    assert not any(dd == days[1] for dd, *_ in tr.get((23, 6), []))   # 次の日の行が無い＝数えない
    assert S.roll_hour(D(2023, 7, 10)) == 21 and S.roll_hour(D(2023, 1, 9)) == 22


def test_gold_cells_and_base():
    days = [D(2023, 1, 9)]
    g = grid(days, lambda d, m: 2000.0 + m)
    tr = S.g_trades(g)
    cells, _ = S.g_cells(tr)
    assert len(cells) == 2016 - sum(1 for h in S.G_HOURS for H in S.G_HOLDS if (h, H) not in tr) * 12
    c = cells[S.g_name(3, 2, 1, "all")]
    assert c["conf"]["n"] == 1 and abs(c["conf"]["mean"] - (119 - 0.30) / 2180 * 100) < 1e-9
    assert cells[S.g_name(3, 2, -1, "all")]["conf"]["mean"] < 0
    assert cells[S.g_name(3, 2, 1, 1)]["conf"]["n"] == 0             # 火曜だけ＝この日は月曜
    assert S.g_base(tr, 2, 1, "all", S.G_CONF) > 0


def test_weekly_one_cell_matches_wr1():
    import test_weekly_reversal_lab as TW
    T, *_ = TW.make(n_days=400)
    rows = S.w_rows(T, first=D(2012, 1, 1), last=D(2013, 6, 1))
    recs = W.records(T, first=D(2012, 1, 1), last=D(2013, 6, 1))
    mine = dict(rows[(0.10, "10億円以上", "業種の中", 1, "下げた株を買う")])
    assert len(mine) == len(recs) > 10
    for r in recs:
        assert abs(mine[D.fromisoformat(r["day"])] - W.value(r, "Q1")) < 1e-12
    up = dict(rows[(0.10, "10億円以上", "業種の中", 1, "上げた株を売る")])
    assert abs(up[D.fromisoformat(recs[0]["day"])] - (W.value(recs[0], "Q2") - 0.002)) < 1e-12
    assert (0.10, "50億円以上", "業種の中", 1, "下げた株を買う") not in rows   # 売買代金 20億円の作り物＝組が無い
    two = rows[(0.10, "10億円以上", "業種の中", 2, "下げた株を買う")]
    assert 0 < len(two) < len(mine) * 0.6                          # 2週は1週おき


def test_nt_rows_match_ntr1_and_flip():
    import nt_ratio_lab as NT
    import test_nt_ratio_lab as TN
    a, b = TN.series(n=600, start=D(2015, 7, 8), spikes=tuple(range(60, 560, 25)))
    rows = S.n_rows(a, b)
    days, A, B, _ = NT.align(a, b, first=S.N_SEL[0], last=S.N_CONF[1])
    tr, _ = NT.trades(days, A, B, first=S.N_SEL[0], z_in=2.0, hold=5, delay=1, cost=S.n_cost(5), look=20)
    mine = rows[(20, 2.0, 5, "戻る")]
    assert [x[0] for x in mine] == [t["sig"] for t in tr] and abs(mine[0][1] - tr[0]["net"]) < 1e-12
    flip = rows[(20, 2.0, 5, "続く")]
    assert abs(flip[0][1] - (-tr[0]["gross"] - S.n_cost(5))) < 1e-12
    assert len(rows) == 160


def cells_of(sel_means, conf_mean, n_sel=300, n_conf=300, seed=1):
    rng = np.random.default_rng(seed)
    out = {}
    for i, m in enumerate(sel_means):
        a = rng.normal(m, 1.0, n_sel)
        b = rng.normal(conf_mean if i == 0 else 0.0, 1.0, n_conf)
        out[f"X|形{i:02d}"] = {"key": [i], "sel": S.stats(a), "conf": S.stats(b)}
    return out


def test_pick_uses_selection_only_and_judge():
    cells = cells_of([0.5, 0.3, -0.4, 0.2, 0.25, 0.1, 0.05], 0.5)
    for c in cells.values():
        c["conf"] = S.stats([9.0, 9.1, 9.2])                       # 確かめる期間の値を変えても選ぶ形は同じ
    assert S.pick(cells, 100) == S.pick(cells_of([0.5, 0.3, -0.4, 0.2, 0.25, 0.1, 0.05], 0.5), 100)
    assert "X|形02" not in S.pick(cells, 100) and len(S.pick(cells, 100)) == 5
    good = {"conf": S.stats(np.random.default_rng(2).normal(0.5, 1.0, 400))}
    assert S.judge(good, 100)[0] == "go"
    assert S.judge(good, 100, base=9.0)[1].startswith("✕ 相場全体")
    assert S.judge({"conf": S.stats([1.0] * 5)}, 100)[1].startswith("✕ 確かめる期間の回数")
    assert S.judge({"conf": S.stats(np.random.default_rng(3).normal(-0.5, 1, 300))}, 100)[1].startswith("✕ 費用後マイナス")
    assert S.monthly_yen({"n": 10, "mean": 0.5}, 10.0, 1.0, 100.0) == 5000


def test_check_then_run_once_per_part():
    cells = cells_of([0.5, 0.3, 0.2, 0.25, 0.1, 0.05], 0.5)
    rows = lambda name: []  # noqa: E731
    with tempfile.TemporaryDirectory() as tmp:
        pre = os.path.join(tmp, S.PREREG)
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        open(pre, "w", encoding="utf-8").write("まだ")
        assert raises(lambda: S.evaluate("N", "check", cells, root=tmp, out_json=oj, out_md=om))
        open(pre, "w", encoding="utf-8").write(S.code_sha()[:12])
        assert raises(lambda: S.evaluate("N", "run", cells, root=tmp, out_json=oj, out_md=om))     # check がまだ
        d = S.evaluate("N", "check", cells, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "checked" and "picked" not in d and "verdicts" not in json.load(open(oj, encoding="utf-8"))
        md = open(om, encoding="utf-8").read()
        assert "選んだ5つ" not in md and "勝率" not in md
        d = S.evaluate("N", "run", cells, extra=rows, root=tmp, out_json=oj, out_md=om)
        assert d["stage"] == "done" and [r["rank"] for r in d["picked"]] == [1, 2, 3, 4, 5]
        out = json.load(open(oj, encoding="utf-8"))
        assert set(out["verdicts"]) == {"N1", "N2", "N3", "N4", "N5"} and out["verdicts"]["N1"]["status"] == "go"
        assert raises(lambda: S.evaluate("N", "run", cells, root=tmp, out_json=oj, out_md=om))     # 1回だけ
        d = S.evaluate("W", "check", cells, root=tmp, out_json=oj, out_md=om)                        # ほかの部分は別に数える
        assert d["stage"] == "checked" and json.load(open(oj, encoding="utf-8"))["parts"]["N"]["stage"] == "done"
        changed = dict(cells)
        changed.pop("X|形05")
        assert raises(lambda: S.evaluate("W", "run", changed, root=tmp, out_json=oj, out_md=om))  # 形の回数が違う


def test_audit_rows_keep_shapes_apart():
    row = {"symbol": "X", "entry_time": "2023-01-09T00:00:00+00:00"}
    out = S.audit_rows("N", ["a", "b"], lambda name: [dict(row)])
    assert [r["symbol"] for r in out] == ["X#1", "X#2"]           # 同じ取引でも形が違えば別の行（点検 A8）


def test_check_stops_when_too_few():
    cells = cells_of([0.5, 0.3], 0.5, n_sel=10, n_conf=10)
    with tempfile.TemporaryDirectory() as tmp:
        open(os.path.join(tmp, S.PREREG), "w", encoding="utf-8").write(S.code_sha()[:12])
        oj, om = os.path.join(tmp, "o.json"), os.path.join(tmp, "o.md")
        assert S.evaluate("G", "check", cells, root=tmp, out_json=oj, out_md=om)["stage"] == "check_stopped"
        assert raises(lambda: S.evaluate("G", "run", cells, root=tmp, out_json=oj, out_md=om))


def test_workflow_and_registrations():
    y = open(".github/workflows/split-search-lab.yml", encoding="utf-8").read()
    assert "workflow_dispatch" in y and "schedule" not in y and "split_search_lab.py ${{ inputs.mode }} --part ${{ inputs.part }}" in y
    for yr in range(2016, 2027):
        assert f"xau-bars-{yr}-v1" in y
    import check_site_consistency as C
    import verified_list as V
    assert {"split-search-lab.json", "split-search-lab.md"} <= set(C.SYNC_FORBIDDEN)
    assert any(s[0] == "split-search-lab.json" for s in V.SOURCES)


if __name__ == "__main__":
    for k, f in sorted(globals().items()):
        if k.startswith("test_") and callable(f):
            f()
            print("ok", k)
    print("✅ all passed")
