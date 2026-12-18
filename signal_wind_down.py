# -*- coding: utf-8 -*-
"""SW1 シグナル研究の幕引き（2026-12-18 オーナー「シグナルトレードは完全自動の目標と行き先が違ってきてしまったので、完全自動売買の方に
目標シフトしてシグナルトレードは研究を終わらせる…プラスになっているものは自動売買の研究の方に加えて…細分化すればプラスになるパターンも
出てくると思うので、その辺も検証して慎重に外していって」）。決まり＝PILLAR_PREREG.md「SW1」（数える前にコミット）。

  A 今の仮説の仕分け … 研究中・昇格の仮説を、登録後の100万円の1か月平均（費用後）で「候補へ移す／終える／30回まで待つ」に分ける
  B 細分化           … シグナル全部を5つの軸（1つ・2つの組み合わせ）で分け、前の3分の2で探し（ボンフェローニ）、後ろの3分の1で確かめる

  python signal_wind_down.py check   … 回数だけ（損益は出さない）
  python signal_wind_down.py run     … 結果（1回だけ・登録の文に指紋が無ければ動かない）
何も書き換えない（結果は画面に出すだけ）。⚠️ 研究の記録で、投資助言ではない。
"""
import datetime as dt
import hashlib
import itertools
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CODE_FILES = ("signal_wind_down.py",)
TODAY = "2026-12-18"
AXES = ("group", "direction", "tf", "signal", "trend")
MIN_SEARCH = 100       # 探す期間で試す区画の最低回数
MIN_CONFIRM = 30       # 確かめる期間の最低回数
ALPHA = 0.05
A_MIN_N = 30           # 仕分けの最低回数（登録後）


def code_sha(root=ROOT):
    h = hashlib.sha256()
    for f in CODE_FILES:
        with open(os.path.join(root, f), "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()


def check_registered(root=ROOT):
    t = open(os.path.join(root, "PILLAR_PREREG.md"), encoding="utf-8").read()
    i = t.find("## SW1 ")
    sec = t[i:t.find("\n## ", i + 5)] if i >= 0 else ""
    if code_sha(root)[:12] not in sec:
        raise SystemExit(f"PILLAR_PREREG.md の「SW1」に道具の指紋 {code_sha(root)[:12]} がありません（数える前に登録する）")


def load(root=ROOT):
    s = json.load(open(os.path.join(root, "signals-log.json"), encoding="utf-8"))
    s = s if isinstance(s, list) else s.get("signals", [])
    tr = json.load(open(os.path.join(root, "signal-lab-tracker.json"), encoding="utf-8"))
    return s, tr


def norm_p(t):
    """片側 p（正規近似）"""
    return 0.5 * math.erfc(t / math.sqrt(2))


# ─────────────────────────── A 今の仮説の仕分け ───────────────────────────
def sort_hyps(tr, signals, money=True):
    import growth_yardstick as G
    import signal_lab_sweep as SW
    import signal_lab_verify as SV
    import signal_lab_tracker as T
    out = []
    for h in tr.get("hypotheses", []):
        if h.get("status") not in ("tracking", "promoted"):
            continue
        reg = (h.get("registered_at") or "")[:10]
        data = G._universe(h, signals)
        n = sum(1 for d in data if (SV.closed(d) or d.get("outcome") == "expired") and SV.match(d, h.get("filter") or {})
                and T.fired_date(d) >= reg and SW.r_used(d, net=True, itt=True) is not None)
        row = {"id": h["id"], "kind": h.get("kind"), "status": h.get("status"), "n": n}
        if h.get("kind") == "gate":
            row["to"] = "終える（避ける条件＝売買しない）"
        elif n < A_MIN_N:
            row["to"] = f"30回まで待つ（いま{n}回）"
        if money:
            m = G.signal_money(h, signals, TODAY)
            row["month"] = None if not m else round(m.get("month", 0))
            if h.get("kind") != "gate" and n >= A_MIN_N:
                row["to"] = "自動売買の候補へ移す" if (row["month"] or 0) > 0 else "終える（1か月平均がゼロ以下）"
        out.append(row)
    return out


# ─────────────────────────── B 細分化 ───────────────────────────
def pool(signals):
    import signal_lab_sweep as SW
    import signal_lab_verify as SV
    import signal_lab_tracker as T
    fr = T.freeze_universe(signals)
    return [d for d in fr if (SV.closed(d) or d.get("outcome") == "expired") and SW.r_used(d, net=True, itt=True) is not None]


def boundary(rows):
    import signal_lab_tracker as T
    ds = sorted(T.fired_date(d) for d in rows)
    return ds[len(ds) * 2 // 3]


def values(rows):
    import signal_lab_verify as SV
    v = {"group": [g for g in SV.GROUPS if not g.endswith("_x") and g != "rates"],
         "direction": ["long", "short"],
         "tf": sorted({d.get("timeframe") for d in rows if d.get("timeframe")}),
         "signal": sorted({d.get("primary_signal") for d in rows if d.get("primary_signal")}),
         "trend": sorted({SV.get_trend(d) for d in rows} - {None})}
    return v


def cells(rows):
    v = values(rows)
    out = []
    for k in (1, 2):
        for axes in itertools.combinations(AXES, k):
            for vals in itertools.product(*(v[a] for a in axes)):
                out.append(dict(zip(axes, vals)))
    return out


def split(rows, b):
    import signal_lab_tracker as T
    return [d for d in rows if T.fired_date(d) < b], [d for d in rows if T.fired_date(d) >= b]


def ctx_sha(rows):
    return hashlib.sha256("|".join(f"{d.get('id')}" for d in rows).encode()).hexdigest()[:12]


def subdivide(signals, money=True):
    import growth_yardstick as G
    import signal_lab_sweep as SW
    import signal_lab_verify as SV
    import signal_lab_tracker as T
    rows = pool(signals)
    b = boundary(rows)
    srch, conf = split(rows, b)
    tested = []
    for f in cells(rows):
        m = [d for d in srch if SV.match(d, f)]
        if len(m) >= MIN_SEARCH:
            tested.append((f, m))
    M = len(tested)
    res = {"boundary": b, "n_search": len(srch), "n_confirm": len(conf), "M": M, "ctx": ctx_sha(rows),
           "first": T.fired_date(min(rows, key=T.fired_date)), "last": T.fired_date(max(rows, key=T.fired_date))}
    if not money:
        return res
    found, passed = [], []
    for f, m in tested:
        mean, se, _ = SW.cluster_stats(m, net=True, itt=True)
        p = norm_p(mean / se) if se > 0 else 1.0
        if mean > 0 and p < ALPHA / M:
            c = [d for d in conf if SV.match(d, f)]
            cm, cse, _ = SW.cluster_stats(c, net=True, itt=True) if c else (0.0, 0.0, 0)
            ym = G.combine([G.part_dated([(T.fired_date(d), SW.r_used(d, net=True, itt=True)) for d in c], b, res["last"])])
            row = {"f": f, "n_s": len(m), "mean_s": round(mean, 3), "p_s": p, "n_c": len(c), "mean_c": round(cm, 3),
                   "month_c": round((ym or {}).get("month", 0))}
            row["ok"] = len(c) >= MIN_CONFIRM and cm > 0 and row["month_c"] > 0
            found.append(row)
            if row["ok"]:
                passed.append(row)
    # 参考（判定には使わない）：探す期間でいちばん良かった10区画
    top = sorted(((SW.cluster_stats(m, net=True, itt=True), f, len(m)) for f, m in tested), key=lambda x: -x[0][0])[:10]
    res.update(found=found, passed=passed,
               top=[{"f": f, "n": n, "mean": round(s[0], 3), "t": round(s[0] / s[1], 2) if s[1] else None} for s, f, n in top],
               all_mean=round(SW.cluster_stats(srch, net=True, itt=True)[0], 3))
    return res


def main(argv):
    mode = argv[1] if len(argv) > 1 else "check"
    signals, tr = load()
    print(f"道具の指紋 {code_sha()[:12]}")
    if mode == "run":
        check_registered()
    money = mode == "run"
    a = sort_hyps(tr, signals, money)
    print("■ A 今の仮説の仕分け（研究中・昇格）")
    for r in a:
        print(" ", r["id"], r["kind"], r["status"], f"登録後{r['n']}回", (f"1か月 {r['month']:+,}円" if money and r.get("month") is not None else ""),
              "→", r.get("to", "（run で決まる）"))
    b = subdivide(signals, money)
    print(f"■ B 細分化：{b['first']}〜{b['last']}・境目 {b['boundary']}・探す {b['n_search']}件・確かめる {b['n_confirm']}件・"
          f"試す区画 M={b['M']}・ctx {b['ctx']}")
    if money:
        print(f"  探す期間の全体の平均 {b['all_mean']:+.3f}R（費用後）")
        print(f"  探す期間で線（片側 p<{ALPHA}/{b['M']}）を越えた区画 {len(b['found'])}・確かめる期間も通った区画 {len(b['passed'])}")
        for r in b["found"]:
            print("   ", json.dumps(r["f"], ensure_ascii=False), f"探す{r['n_s']}回 {r['mean_s']:+.3f}R p={r['p_s']:.2g}",
                  f"確かめる{r['n_c']}回 {r['mean_c']:+.3f}R 1か月 {r['month_c']:+,}円", "✅" if r["ok"] else "✗")
        print("  参考（判定に使わない）探す期間の上位10:")
        for r in b["top"]:
            print("   ", json.dumps(r["f"], ensure_ascii=False), r["n"], f"{r['mean']:+.3f}R t={r['t']}")


if __name__ == "__main__":
    main(sys.argv)
