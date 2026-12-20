# -*- coding: utf-8 -*-
"""J58 9:00〜9:30 の動きのあと、9:30 から前場の引け（11:30）・大引けまで続くか（出来高・値動きの形）。
2026-12-20 登録・オーナー「9時から9時半までにどんな動きをしたら、その後前場まででも引けまででも上がり続けるのか、
出来高なのかチャートの動きなのか、過去のデータで検証してみて」。PILLAR_PREREG.md「J58」。

主＝5分足の朝のうち 2026-10-08 以降（J22 で使っていない朝）・寄り→9:30 の動き → 9:30→11:30／9:30→大引け
確かめ＝1時間足の朝のうち 2026-10-07 以前・寄り→10:00 の動き → 10:00→11:30／10:00→大引け
6問 × 2つの結果＝12 の判定（99.58％の幅・日と銘柄で引き直した広いほう）。主と確かめで同じ向き＝✅ 法則。

⚠️ 決まりは PILLAR_PREREG.md「J58」と下の定数に固定。出力（open30-follow-lab.json / .md）は集計だけ・銘柄名なし（SYNC禁忌）。

実行: python open30_follow_lab.py --check   （点検だけ＝行数と組ごとの回数。損益は数えない・何も書き出さない）
      python open30_follow_lab.py           （本番。Actions の open30-follow-lab.yml から手動で・1回だけ）
      python open30_follow_lab.py --relist  （数え直さずに、書き出した結果へ検証済みリストの欄を足す）
"""
import datetime as dt
import json
import sys

import numpy as np

import gap_lab as GL
import highs_trap_lab as T
import jp_bars
import jp_m5_archive as M5A
import pillar_lab as P
import yori_lab as Y

OUT_JSON, OUT_MD = "open30-follow-lab.json", "open30-follow-lab.md"
ARCHIVE = "jp5m/jp5m.npz"          # 🆕 2026-12-20 check のあと・損益を見る前の追記＝5分足は保管庫から（置き場の60日は暦で切るので 10/21〜しか無い）
MAIN_FROM = "2026-10-08"          # 主＝5分足の朝のうちこの日以降
CONF_TO = "2026-10-07"            # 確かめ＝1時間足の朝のうちこの日以前
MIN_TURNOVER = 1.0                # 前の日の売買代金（億円）
BASE_DAYS = 20                    # 売買代金の平均を取る日数
MIN_ROWS = 500                    # その朝の行がこれ未満なら数えない
MAX_MOVE = 0.25
MAX_GAP_DAYS = 7
WIN_SLOTS = ((9, 5), (9, 10), (9, 15), (9, 20), (9, 25))   # 9:00 の足は使わない（Yahoo が値の無い行で返す日が多い）
MIN_WIN_BARS = 3
COST = T.COST                     # 往復 0.1％（読むだけ）
N_Q = 12
ALPHA = 0.05 / N_Q                # 99.58％
UP, DOWN = "上", "下"
COLS = ("day", "code", "sample", "m", "y1", "y2", "tvr", "pos", "turnover")
C = {k: i for i, k in enumerate(COLS)}
MAIN, CONF = 0, 1
OUTS = (("y1", "→11:30"), ("y2", "→大引け"))

# (名前, 説明, 続くときの向き, 組0, 組1)。それぞれ (A, idio, vq) → bool
QS = (
    ("Q1", "強く上げた（m ≥ +2％）− ふつう（|m| < 0.5％）", UP,
     lambda A, i, q: A[:, C["m"]] >= 0.02, lambda A, i, q: np.abs(A[:, C["m"]]) < 0.005),
    ("Q2", "強く下げた（m ≤ −2％）− ふつう（|m| < 0.5％）", DOWN,
     lambda A, i, q: A[:, C["m"]] <= -0.02, lambda A, i, q: np.abs(A[:, C["m"]]) < 0.005),
    ("Q3", "出来高を伴う上げ（m ≥ +2％・出来高 上の5分の1）− 伴わない上げ（m ≥ +2％・下の5分の3）", UP,
     lambda A, i, q: (A[:, C["m"]] >= 0.02) & (q == 4), lambda A, i, q: (A[:, C["m"]] >= 0.02) & (q >= 0) & (q <= 2)),
    ("Q4", "高値で終えた上げ（m ≥ +1％・pos ≥ 0.9）− 押して終えた上げ（m ≥ +1％・pos < 0.5）", UP,
     lambda A, i, q: (A[:, C["m"]] >= 0.01) & (A[:, C["pos"]] >= 0.9), lambda A, i, q: (A[:, C["m"]] >= 0.01) & (A[:, C["pos"]] < 0.5)),
    ("Q5", "相場より強い（idio ≥ +2％）− 相場なみ（|idio| < 0.5％）", UP,
     lambda A, i, q: i >= 0.02, lambda A, i, q: np.abs(i) < 0.005),
    ("Q6", "出来高を伴う下げ（m ≤ −2％・出来高 上の5分の1）− 伴わない下げ（m ≤ −2％・下の5分の3）", DOWN,
     lambda A, i, q: (A[:, C["m"]] <= -0.02) & (q == 4), lambda A, i, q: (A[:, C["m"]] <= -0.02) & (q >= 0) & (q <= 2)),
)
SHORT = {"Q1": "強く上げた（+2％以上）", "Q2": "強く下げた（−2％以下）", "Q3": "出来高を伴って +2％以上上げた",
         "Q4": "+1％以上上げて高値で終えた", "Q5": "相場より +2％以上強い", "Q6": "出来高を伴って −2％以下下げた"}
M_BANDS = (("−3％以下", -9, -0.03), ("−3〜−1％", -0.03, -0.01), ("−1〜−0.5％", -0.01, -0.005), ("±0.5％未満", -0.005, 0.005),
           ("+0.5〜+1％", 0.005, 0.01), ("+1〜+3％", 0.01, 0.03), ("+3％以上", 0.03, 9))


# ════════════════════ 行 ════════════════════

def _hm(t):
    return (t.hour, t.minute)


def window_5m(bars, op):
    """5分足 → (9:30 の値, 11:30 の値, 窓の高値, 窓の安値, 窓の売買代金)。数えられなければ None"""
    if not bars:
        return None
    b = sorted(bars)
    win = [x for x in b if _hm(x[0]) in WIN_SLOTS]
    if len(win) < MIN_WIN_BARS:
        return None
    p930, p1130 = Y.price_at(b, "09:30"), Y.price_at(b, "11:30")
    if not p930:
        return None
    # 11:30 の値は前場の終わりの足（11:00 以降に始まる足）から取れたときだけ
    am = [x for x in b if (10, 0) <= _hm(x[0]) < (11, 30)]
    if p1130 and (not am or _hm(am[-1][0]) < (11, 0)):
        p1130 = None
    hi = max([op] + [x[2] for x in win])
    lo = min([op] + [x[3] for x in win])
    tv = sum(x[5] * x[4] for x in win)
    return p930, p1130, hi, lo, tv


def window_1h(bars, op):
    """1時間足 → (10:00 の値, 11:30 の値, 窓の高値, 窓の安値, 窓の売買代金)。9:00 に始まる足が無ければ None"""
    if not bars:
        return None
    by = {_hm(x[0]): x for x in bars}
    f = by.get((9, 0))
    if not f:
        return None
    e = by.get((11, 0))
    return f[4], (e[4] if e else None), max(op, f[2]), min(op, f[3]), f[5] * f[4]


def stock_rows(ci, daily, m5, h1):
    """1銘柄の朝ごとの行（COLS の順）。daily＝[(日付, 始, 高, 安, 終, 出来高)]（日付順）"""
    out = []
    tv = [r[4] * r[5] for r in daily]
    for k in range(BASE_DAYS, len(daily)):
        d0, d1 = daily[k - 1], daily[k]
        day = d1[0]
        op, high, low, close = d1[1], d1[2], d1[3], d1[4]
        pc = d0[4]
        if not op or op <= 0 or not pc or pc <= 0 or not close or close <= 0:
            continue
        if (dt.date.fromisoformat(day) - dt.date.fromisoformat(d0[0])).days > MAX_GAP_DAYS:
            continue
        if not (low * (1 - 1e-9) <= op <= high * (1 + 1e-9)) or abs(close / op - 1) > MAX_MOVE:
            continue
        turnover = tv[k - 1] / 1e8
        if turnover < MIN_TURNOVER:
            continue
        base = [x for x in tv[k - BASE_DAYS:k] if x > 0]
        if len(base) < BASE_DAYS // 2:
            continue
        avg = sum(base) / len(base)
        if day >= MAIN_FROM:
            w, sample = window_5m(m5.get(day), op), MAIN
        elif day <= CONF_TO:
            w, sample = window_1h(h1.get(day), op), CONF
        else:
            w = None
        if not w:
            continue
        pw, p1130, hi, lo, wtv = w
        m = pw / op - 1
        y1 = p1130 / pw - 1 if p1130 else np.nan
        y2 = close / pw - 1
        if abs(m) > MAX_MOVE or abs(y2) > MAX_MOVE or (np.isfinite(y1) and abs(y1) > MAX_MOVE):
            continue
        pos = (pw - lo) / (hi - lo) if hi > lo else np.nan
        out.append((dt.date.fromisoformat(day).toordinal(), ci, sample, m, y1, y2, wtv / avg, pos, turnover))
    return np.array(out, float).reshape(-1, len(COLS))


def morning_stats(A):
    """→ (使う行, idio＝m − その朝の中央値, vq＝その朝・同じ標本の中の出来高の5分位 0〜4)。行が MIN_ROWS 未満の朝は除く"""
    if not len(A):
        return A, np.zeros(0), np.zeros(0, int)
    key = A[:, C["day"]] * 2 + A[:, C["sample"]]
    uniq, inv, counts = np.unique(key, return_inverse=True, return_counts=True)
    keep = counts[inv] >= MIN_ROWS
    A, inv = A[keep], inv[keep]
    idio = np.zeros(len(A))
    vq = np.zeros(len(A), int)
    for g in np.unique(inv):
        ix = np.where(inv == g)[0]
        m = A[ix, C["m"]]
        idio[ix] = m - np.median(m)
        r = A[ix, C["tvr"]].argsort(kind="stable").argsort(kind="stable")
        vq[ix] = np.minimum((r * 5) // len(ix), 4)
    return A, idio, vq


# ════════════════════ 判定 ════════════════════

def measure(A, v, g, alpha=ALPHA):
    """組0 − 組1 の平均の差（費用前）。日と銘柄で引き直した広いほう・前半と後半"""
    gg = np.where(np.isfinite(v), g, -1)
    ns = [int((gg == k).sum()) for k in range(2)]
    out = {"ns": ns, "value": None, "lo": None, "hi": None, "early": None, "late": None}
    if min(ns) == 0:
        return out
    pt, lo_d, hi_d = GL.boot(v, gg, 2, A[:, C["day"]], GL._diff2, alpha)
    _, lo_c, hi_c = GL.boot(v, gg, 2, A[:, C["code"]], GL._diff2, alpha)
    days = np.unique(A[gg >= 0, C["day"]])
    cut = days[len(days) // 2]
    halves = []
    for m in (A[:, C["day"]] < cut, A[:, C["day"]] >= cut):
        a, b = v[m & (gg == 0)], v[m & (gg == 1)]
        halves.append(float(a.mean() - b.mean()) if len(a) and len(b) else None)
    out.update(value=pt, early=halves[0], late=halves[1], by_day=[lo_d, hi_d], by_stock=[lo_c, hi_c])
    if None not in (lo_d, lo_c, hi_d, hi_c):
        out.update(lo=min(lo_d, lo_c), hi=max(hi_d, hi_c))
    return out


def direction(q, halves=True):
    if q.get("lo") is None or min(q["ns"]) < T.MIN_N:
        return None
    d = UP if q["lo"] > 0 else DOWN if q["hi"] < 0 else None
    if d and halves:
        s = 1 if d == UP else -1
        if q.get("early") is None or q.get("late") is None or q["early"] * s <= 0 or q["late"] * s <= 0:
            return None
    return d


def verdict(dm, dc, cont):
    """続く向き cont に対して、主と確かめの向きから一言"""
    word = lambda d: "続く" if d == cont else "戻る"  # noqa: E731
    if dm and dc:
        return f"✅ 法則：{word(dm)}" if dm == dc else "見えない（向きが逆）"
    if dm:
        return f"△ 主（9:30・約50朝）だけ：{word(dm)}"
    if dc:
        return f"△ 確かめ（10:00・約2年）だけ：{word(dc)}"
    return "見えない"


def _buy(v, m):
    x = v[m & np.isfinite(v)]
    if not len(x):
        return {"n": 0, "mean": None, "net": None, "win": None}
    return {"n": int(len(x)), "mean": float(x.mean()), "net": float(x.mean() - COST), "win": float((x > COST).mean())}


def analyze(A):
    A, idio, vq = morning_stats(A)
    smp = A[:, C["sample"]]
    res = {"sample": {}, "qs": {}, "summary": {}, "reading": {"bands": {}, "vol": {}, "overall": {}}}
    for s, tag in ((MAIN, "main"), (CONF, "conf")):
        mk = smp == s
        res["sample"][tag] = {"days": int(len(np.unique(A[mk, C["day"]]))), "rows": int(mk.sum()),
                              "first": dt.date.fromordinal(int(A[mk, C["day"]].min())).isoformat() if mk.any() else None,
                              "last": dt.date.fromordinal(int(A[mk, C["day"]].max())).isoformat() if mk.any() else None}
    for key, _, cont, f0, f1 in QS:
        g0, g1 = f0(A, idio, vq), f1(A, idio, vq) & ~f0(A, idio, vq)
        res["qs"][key] = {}
        for col, _ in OUTS:
            v = A[:, C[col]]
            qm = measure(A, v, GL.pair_grp((smp == MAIN) & g0, (smp == MAIN) & g1))
            qc = measure(A, v, GL.pair_grp((smp == CONF) & g0, (smp == CONF) & g1))
            dm, dc = direction(qm), direction(qc, halves=False)
            res["qs"][key][col] = {"main": qm, "conf": qc, "dir_main": dm, "dir_conf": dc,
                                   "buy_main": _buy(v, (smp == MAIN) & g0), "buy_conf": _buy(v, (smp == CONF) & g0)}
            res["summary"][f"{key}-{col}"] = verdict(dm, dc, cont)
    for col, _ in OUTS:
        v = A[:, C[col]]
        res["reading"]["overall"][col] = {t: _buy(v, smp == s) for s, t in ((MAIN, "main"), (CONF, "conf"))}
        res["reading"]["bands"][col] = {name: {t: _buy(v, (smp == s) & (A[:, C["m"]] > a) & (A[:, C["m"]] <= b))
                                               for s, t in ((MAIN, "main"), (CONF, "conf"))} for name, a, b in M_BANDS}
        up = A[:, C["m"]] >= 0.01
        res["reading"]["vol"][col] = {str(k + 1): {t: _buy(v, (smp == s) & up & (vq == k)) for s, t in ((MAIN, "main"), (CONF, "conf"))}
                                      for k in range(5)}
    return res


# ════════════════════ 読む ════════════════════

def m5_days(code, fetch, arc, daily):
    """その銘柄の5分足を日ごとに。保管庫があればそこから（分割の切れ目は日足の終値に合わせて直す）、無ければ置き場から"""
    if arc is not None:
        close = {r[0]: r[4] for r in daily}
        by = arc.by_day(code)
        return {d: M5A.scale_to_daily(b, close.get(d)) for d, b in by.items()}
    return T._by_day(T._first(fetch, code, "5m", T.M5_RANGES))


def load(codes, fetch, arc=None):
    parts, missing = [], {"daily": [], "h1": [], "m5": []}
    for i, code in enumerate(codes):
        d = fetch(code, "1d", "5y")
        h1 = T._first(fetch, code, "60m", T.H1_RANGES)
        if not d:
            missing["daily"].append(code)
            continue
        if not h1:
            missing["h1"].append(code)
        daily = sorted({t.date().isoformat(): (t.date().isoformat(), o, h, lo, c, v) for t, o, h, lo, c, v in d}.values())
        m5 = m5_days(code, fetch, arc, daily)
        if not m5:
            missing["m5"].append(code)
        parts.append(stock_rows(i, daily, m5, T._by_day(h1)))
        if (i + 1) % 500 == 0:
            print(f"  ...{i + 1}/{len(codes)}", flush=True)
    A = np.vstack(parts) if parts else np.zeros((0, len(COLS)))
    return A, missing


def check_summary(A, missing, n_codes, store):
    B, idio, vq = morning_stats(A)
    smp = B[:, C["sample"]]
    out = {"n_codes": n_codes, "missing": {k: len(v) for k, v in missing.items()}, "rows": int(len(A)), "store": store,
           "kept_rows": int(len(B)), "sizes": {}}
    for s, tag in ((MAIN, "main"), (CONF, "conf")):
        mk = smp == s
        out[tag] = {"days": int(len(np.unique(B[mk, C["day"]]))), "rows": int(mk.sum()),
                    "y1_ok": int((mk & np.isfinite(B[:, C["y1"]])).sum())}
    for key, _, _, f0, f1 in QS:
        g0, g1 = f0(B, idio, vq), f1(B, idio, vq) & ~f0(B, idio, vq)
        out["sizes"][key] = {"main": [int(((smp == MAIN) & g0).sum()), int(((smp == MAIN) & g1).sum())],
                             "conf": [int(((smp == CONF) & g0).sum()), int(((smp == CONF) & g1).sum())]}
    return out


def _p(x, d=2):
    return Y._pct(x, d)


def _w(x):
    return "—" if x is None else f"{x * 100:.0f}％"


def _b(b):
    return f"{_p(b['net'])}（勝ち {_w(b['win'])}・{b['n']:,}回）" if b["n"] else "—"


def render_md(res):
    L = ["# J58 9:00〜9:30 の動きのあと、前場の引け・大引けまで続くか", "",
         f"作成: {res['generated_at']}（GitHub Actions で計算）。事前登録＝`{P.PREREG}`「J58」（指紋 sha256 `{(res.get('prereg_sha256') or '')[:16]}…`）。",
         "銘柄名は出しません。前の日の売買代金1億円以上の株だけ。**主＝9:30 の時点（5分足・2026-10-08〜）／確かめ＝10:00 の時点（1時間足・〜2026-10-07）**。"
         "差は費用前。**売買の決まりではない**。", ""]
    r = res.get("result") or {}
    if r.get("error"):
        return "\n".join(L + [f"- ⚠️ 計算できず: {r['error']}", ""]) + "\n"
    s = r["sample"]
    L += [f"- 主：{s['main']['days']}朝・{s['main']['rows']:,}行（{s['main']['first']}〜{s['main']['last']}）／"
          f"確かめ：{s['conf']['days']}朝・{s['conf']['rows']:,}行（{s['conf']['first']}〜{s['conf']['last']}）", "",
          "## 判定（6問 × 2つの結果・99.58％の幅）", "",
          "| 問い | 結果 | 主の差（幅） | 確かめの差（幅） | 判定 | 組0を買うと（費用後・主／確かめ） |", "|---|---|---|---|---|---|"]
    for key, name, _, _, _ in QS:
        for col, lab in OUTS:
            q = r["qs"][key][col]
            qm, qc = q["main"], q["conf"]
            L.append(f"| {key} {name} | {lab} | {_p(qm['value'])}（{_p(qm['lo'])}〜{_p(qm['hi'])}） | "
                     f"{_p(qc['value'])}（{_p(qc['lo'])}〜{_p(qc['hi'])}） | **{r['summary'][f'{key}-{col}']}** | "
                     f"{_b(q['buy_main'])}／{_b(q['buy_conf'])} |")
    L += ["", "## 読むだけ：最初の30分（60分）の動きの区分ごと（その時点で買い、費用後）", "",
          "| 区分 | 主 →11:30 | 主 →大引け | 確かめ →11:30 | 確かめ →大引け |", "|---|---|---|---|---|"]
    bd = r["reading"]["bands"]
    for name, _, _ in M_BANDS:
        L.append(f"| {name} | {_b(bd['y1'][name]['main'])} | {_b(bd['y2'][name]['main'])} | {_b(bd['y1'][name]['conf'])} | {_b(bd['y2'][name]['conf'])} |")
    ov = r["reading"]["overall"]
    L.append(f"| 全体 | {_b(ov['y1']['main'])} | {_b(ov['y2']['main'])} | {_b(ov['y1']['conf'])} | {_b(ov['y2']['conf'])} |")
    L += ["", "## 読むだけ：+1％以上上げた株を、最初の30分（60分）の出来高の5段（その朝の中の順位）で", "",
          "| 出来高（1＝少ない・5＝多い） | 主 →11:30 | 主 →大引け | 確かめ →11:30 | 確かめ →大引け |", "|---|---|---|---|---|"]
    vo = r["reading"]["vol"]
    for k in map(str, range(1, 6)):
        L.append(f"| {k} | {_b(vo['y1'][k]['main'])} | {_b(vo['y2'][k]['main'])} | {_b(vo['y1'][k]['conf'])} | {_b(vo['y2'][k]['conf'])} |")
    L += ["", "- ⚠️ 主は約50朝だけ（幅が広い）。確かめは 10:00 で 9:30 そのものではない。いま上場している銘柄だけ。"
          "費用は往復0.1％で、小さい株では足りない。**使うなら前向きの登録（J58F）で確かめてから**。",
          "", "---", "", "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def listing(res, today):
    """検証済みリスト（verified_list.SOURCES）が読む欄。問いごとに1行＝組0 を窓の終わりに買い大引けで売る形。
    ✅ 法則で、その形の費用後の平均が主と確かめの両方でプラスのときだけ載せない（前向きの候補）。それ以外はストップ"""
    r = res.get("result") or {}
    out = {"kind": "backtest", "section": "J58", "titles": {}, "verdicts": {}}
    for key, name, _, _, _ in QS:
        cid = key
        out["titles"][cid] = f"9:30 の時点で「{SHORT[key]}」の株を 9:30 に買い、11:30／大引けで売る（主 約50朝＋確かめ 約2年）"
        q = (r.get("qs") or {}).get(key) or {}
        words = [(r.get("summary") or {}).get(f"{key}-{c}", "—") for c, _ in OUTS]
        nets = [(q.get(c) or {}).get(b, {}).get("net") for c, _ in OUTS for b in ("buy_main", "buy_conf")]
        if any(w.startswith("✅") for w in words) and all(x is not None and x > 0 for x in nets):
            continue
        conf = (q.get("y2") or {}).get("buy_conf") or {}
        out["verdicts"][cid] = {"status": "stop", "decided_on": today, "n": conf.get("n"), "mean": conf.get("net"), "lo": None, "hi": None,
                                "reason": f"過去のデータで1回だけ数えて、続く法則も費用後プラスも無い（→11:30 {words[0]}・→大引け {words[1]}・"
                                          f"9:30 に買い大引けで売ると費用後 主 {_p(nets[2])}・確かめ {_p(nets[3])}）"}
    return out


def relist(path=OUT_JSON):
    with open(path, encoding="utf-8") as fh:
        res = json.load(fh)
    res.update(listing(res, dt.datetime.now(P.JST).date().isoformat()))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    return res


def main(argv):
    if "--relist" in argv:
        print(json.dumps(relist().get("verdicts"), ensure_ascii=False, indent=1))
        return 0
    res = {"generated_at": dt.datetime.now(P.JST).isoformat(timespec="minutes"), "prereg_file": P.PREREG,
           "prereg_sha256": P.prereg_sha256()}
    try:
        stocks, list_date = jp_bars.load_universe()
        codes = sorted(stocks)
        import os
        arc = M5A.load(ARCHIVE) if os.path.exists(ARCHIVE) else None
        print(f"5分足：{'保管庫 ' + ARCHIVE if arc else '値段の置き場（60日）'}", flush=True)
        A, missing = load(codes, jp_bars.fetcher(), arc)
        store = jp_bars.info()
        res["price_store"] = store
        res["m5_source"] = json.load(open("jp-5m-archive.json", encoding="utf-8")) if arc and os.path.exists("jp-5m-archive.json") else "jp_bars"
        if "--check" in argv:
            print(json.dumps(check_summary(A, missing, len(codes), store), ensure_ascii=False, indent=1))
            return 0
        bad = set(missing["daily"]) | set(missing["h1"]) | set(missing["m5"])
        if len(bad) > T.MAX_MISSING * len(codes):
            raise RuntimeError(f"日足・1時間足・5分足のどれかを取れなかった銘柄が {len(bad)}/{len(codes)}＝5％超。偏った組で判定しない（取り直す）")
        res["result"] = dict(analyze(A), n_codes=len(codes), list_date=list_date, n_missing={k: len(v) for k, v in missing.items()})
        res.update(listing(res, dt.datetime.now(P.JST).date().isoformat()))
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        if "--check" in argv:
            return 1
        res["result"] = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    md = render_md(res)
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
