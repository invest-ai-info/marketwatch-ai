# -*- coding: utf-8 -*-
"""J60 朝のメールの「上がる確率・下がる確率」の重みを過去で決め、使っていない期間で1回だけ答え合わせする。
決まり＝PILLAR_PREREG.md「J60」。特徴と区切りは jp_prob.py（メールと同じもの）。

重みを決める期間＝2026-09-17 まで（U1・U2＝1時間足のある約2年〔寄り→10:00／10:00→大引けで代用〕・D＝2019年から）
答え合わせ＝2026-09-18〜（5分足の保管庫のある日・9:30 の値はここにしか無い）

実行: python jp_prob_lab.py --check（行数だけ）／ python jp_prob_lab.py（1回だけ・jp-prob-model.json と jp-prob-lab.md を書く）
"""
import datetime as dt
import json
import sys

import numpy as np

import jp_bars
import jp_m5_archive as M5A
import jp_prob as J
import pillar_lab as P
import yori_lab as Y

ARCHIVE = "jp5m/jp5m.npz"
OUT_JSON, OUT_MD = "jp-prob-model.json", "jp-prob-lab.md"
D_FROM, SPLIT = "2019-01-01", "2026-09-18"
LAM, COST, TOP, MAX_MOVE, MIN_DAY = 200.0, 0.001, 10, 0.35, 100
N_BOOT, ALPHA = 4000, 0.05 / 3
NAMES = list(J.BINS)
SIZES = [len(J.BINS[k]) + 1 for k in NAMES]
OFF = np.cumsum([0] + SIZES)


def stock_rows(ci, daily, h1, m5):
    """→ [(日, 銘柄, 標本 0＝重み 1＝答え合わせ, U1の損益, U2の損益, Dの損益〔寄り→大引け〕, 段10個)]"""
    out = []
    hl = [(r[0], r[2], r[3], r[4], r[5]) for r in daily]
    for k in range(J.NEED, len(daily)):
        day, op, high, low, cl = daily[k][:5]
        pc, pv = daily[k - 1][4], daily[k - 1][5]
        if day < D_FROM or not op or not cl or op <= 0 or cl <= 0 or pc * (pv or 0) / 1e8 < J.MIN_TV:
            continue
        if not low * (1 - 1e-6) <= op <= high * (1 + 1e-6) or abs(cl / op - 1) > MAX_MOVE or abs(op / pc - 1) > MAX_MOVE:
            continue
        test = day >= SPLIT
        mid = Y.price_at(m5.get(day) or [], "09:30") if test else (h1.get(day) or None)
        if test and not mid:
            continue
        if mid and (abs(mid / op - 1) > MAX_MOVE or abs(cl / mid - 1) > MAX_MOVE):
            continue
        f = J.features(hl[k - J.NEED:k])
        if not f:
            continue
        out.append((dt.date.fromisoformat(day).toordinal(), ci, int(test), mid / op - 1 if mid else np.nan,
                    cl / mid - 1 if mid else np.nan, cl / op - 1, *[J.bucket(n, f[n]) for n in NAMES]))
    return out


def load(codes, fetch, arc):
    rows = []
    for ci, code in enumerate(codes):
        d = fetch(code, "1d", "10y")
        if not d:
            continue
        daily = [(r[0].date().isoformat(), *r[1:6]) for r in d]
        h = {r[0].date().isoformat(): r[4] for r in fetch(code, "60m", "729d") or [] if (r[0].hour, r[0].minute) == (9, 0)}
        cl = {r[0]: r[4] for r in daily}
        m5 = {day: M5A.scale_to_daily(b, cl.get(day)) for day, b in arc.by_day(code).items()}
        rows += stock_rows(ci, daily, h, m5)
        if ci % 500 == 0:
            print(f"  ...{ci}/{len(codes)}・{len(rows):,}行", flush=True)
    return np.array(rows, float)


def target(A, k):
    """→ (損益の向きをそろえた値〔上がる＝+・D は下がる＝+〕, 当たり 0/1)"""
    r = {"U1": A[:, 3], "U2": A[:, 4], "D": -A[:, 5]}[k]
    return r, (r > 0).astype(float)


def fit(A, y):
    """日ごとの上がった割合を差し引いた（offset）ロジスティック回帰・ridge。→ {"b0", "w"}"""
    idx = A[:, 6:].astype(int) + OFF[:-1]
    _, inv = np.unique(A[:, 0], return_inverse=True)
    share = np.clip(np.bincount(inv, y) / np.bincount(inv), 0.02, 0.98)
    off = np.log(share / (1 - share))[inv]
    n = OFF[-1]
    w = np.zeros(n)
    for _ in range(25):
        p = 1 / (1 + np.exp(-(off + w[idx].sum(1))))
        g = -LAM * w
        H = np.eye(n) * LAM
        v = p * (1 - p)
        for a in range(idx.shape[1]):
            g += np.bincount(idx[:, a], y - p, n)
            for b in range(idx.shape[1]):
                H += np.bincount(idx[:, a] * n + idx[:, b], v, n * n).reshape(n, n)
        step = np.linalg.solve(H, g)
        w += step
        if np.abs(step).max() < 1e-7:
            break
    z = w[idx].sum(1)                        # 全体の割合に合わせて切片を決める
    lo, hi = -5.0, 5.0
    for _ in range(60):
        b0 = (lo + hi) / 2
        lo, hi = (b0, hi) if (1 / (1 + np.exp(-(b0 + z)))).mean() < y.mean() else (lo, b0)
    return {"b0": float(b0), "w": {k: [round(float(x), 5) for x in w[OFF[i]:OFF[i + 1]]] for i, k in enumerate(NAMES)}}


def predict(A, m):
    w = np.concatenate([m["w"][k] for k in NAMES])
    return 1 / (1 + np.exp(-(m["b0"] + w[A[:, 6:].astype(int) + OFF[:-1]].sum(1))))


def evaluate(A, r, y, p):
    """日ごとに確率の上位10 と 対象ぜんぶ を比べる。幅は日で引き直す"""
    T = []
    for d in np.unique(A[:, 0]):
        ix = np.where(A[:, 0] == d)[0]
        if len(ix) < MIN_DAY:
            continue
        t = ix[np.lexsort((A[ix, 1], -p[ix]))[:TOP]]
        T.append((y[t].mean(), y[ix].mean(), r[t].mean(), r[ix].mean(), p[t].mean()))
    T = np.array(T)
    rng = np.random.default_rng(60)
    bs = T[rng.integers(0, len(T), (N_BOOT, len(T)))].mean(1)
    q = [100 * ALPHA / 2, 100 * (1 - ALPHA / 2)]
    lo, hi = np.percentile(bs[:, 0] - bs[:, 1], q)
    nlo, nhi = np.percentile(bs[:, 2] - COST, q)
    m = T.mean(0)
    return {"days": len(T), "top": m[0], "all": m[1], "diff": m[0] - m[1], "lo": lo, "hi": hi, "pred": m[4],
            "gross": m[2], "all_ret": m[3], "net": m[2] - COST, "net_lo": nlo, "net_hi": nhi}


def analyze(A):
    out = {}
    for k in J.KINDS:
        r, y = target(A, k)
        ok = np.isfinite(r)
        tr, te = ok & (A[:, 2] == 0), ok & (A[:, 2] == 1)
        m = fit(A[tr], y[tr])
        m["train"] = {"rows": int(tr.sum()), "days": len(np.unique(A[tr, 0])), "base": float(y[tr].mean())}
        m["test"] = {a: round(float(b), 6) if a != "days" else b
                     for a, b in evaluate(A[te], r[te], y[te], predict(A[te], m)).items()}
        out[k] = m
    return out


def render(res):
    pc = lambda x: f"{x * 100:+.2f}％"
    L = ["# J60 上がる確率・下がる確率の高い順（朝のメール用）の答え合わせ", "",
         f"生成 {res['generated_at']}・答え合わせ {res['test_period'][0]}〜{res['test_period'][1]}（重みを決めるのに使っていない期間）・"
         "集計だけ・銘柄名なし・投資助言ではない", "",
         "| 確率 | 重みを決めた行 | 答え合わせの日数 | 上位10が当たった | 対象ぜんぶ | 差（98.33％の幅） | 言っていた確率 | 上位10の費用後の平均（幅） | 判定 |",
         "|---|---|---|---|---|---|---|---|---|"]
    for k, (title, what, _) in J.KINDS.items():
        m, t = res["models"][k], res["models"][k]["test"]
        L.append(f"| {k} {title}（{what}） | {m['train']['rows']:,}（{m['train']['days']}日） | {t['days']} | {t['top'] * 100:.1f}％ | {t['all'] * 100:.1f}％ | "
                 f"{t['diff'] * 100:+.1f}（{t['lo'] * 100:+.1f}〜{t['hi'] * 100:+.1f}） | {t['pred'] * 100:.1f}％ | {pc(t['net'])}（{pc(t['net_lo'])}〜{pc(t['net_hi'])}） | "
                 f"{'✅ 当たる回数は多い' if t['lo'] > 0 else '見えない'}／{'✅ 費用後プラス' if t['net_lo'] > 0 else '費用後プラスとは言えない'} |")
    return "\n".join(L) + "\n"


def main(argv):
    stocks, _ = jp_bars.load_universe()
    codes = sorted(stocks)
    arc = M5A.load(ARCHIVE)
    A = load(codes, jp_bars.fetcher(), arc)
    te = A[A[:, 2] == 1]
    period = [dt.date.fromordinal(int(x)).isoformat() for x in (te[:, 0].min(), te[:, 0].max())]
    print(f"行 {len(A):,}・1時間足つき {int((np.isfinite(A[:, 3]) & (A[:, 2] == 0)).sum()):,}・答え合わせ {len(te):,}行 "
          f"{len(np.unique(te[:, 0]))}日 {period}・銘柄 {len(np.unique(A[:, 1]))}")
    if "--check" in argv:
        return 0
    res = {"generated_at": dt.datetime.now(P.JST).isoformat(timespec="minutes"), "prereg": "PILLAR_PREREG.md J60",
           "prereg_sha256": P.prereg_sha256(), "test_period": period, "store": jp_bars.info(), "models": analyze(A)}
    with open(OUT_JSON, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(render(res))
    print(render(res))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
