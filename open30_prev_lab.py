# -*- coding: utf-8 -*-
"""J58P J58 の過去のデータで、最初の30分（60分）の売買代金を「前の日1日の売買代金」で割って数え直す。
2026-12-21 夜 登録・オーナー「J58の過去データでも前日比で調べてください」。PILLAR_PREREG.md「J58P」。

行は J58（open30_follow_lab.py）の load・stock_rows をそのまま使い、列を1つ足す：
  r＝窓の売買代金 ÷ 前の日1日の売買代金（J58 の tvr＝窓 ÷ 20日平均 に、同じ作り方の20日平均を掛けて前の日で割る）
3つの問い（P1 朝に上げた株の上位半分 − 下位半分／P2 朝に下げた株の同じ／P3 全部の上位3分の1 − 下位3分の1）× 2つの結果
（→11:30・→大引け）＝6 の判定（99.17％の幅・日と銘柄で引き直した広いほう）。主と確かめで同じ向き＝✅ 法則。

⚠️ 決まりは PILLAR_PREREG.md「J58P」と下の定数に固定。出力（open30-prev-lab.json / .md）は集計だけ・銘柄名なし（SYNC禁忌）。

実行: python open30_prev_lab.py --check   （点検だけ＝行数と組ごとの回数。損益は数えない・何も書き出さない）
      python open30_prev_lab.py           （本番。Actions の open30-prev-lab.yml から手動で・1回だけ）
"""
import datetime as dt
import json
import os
import sys

import numpy as np

import highs_trap_lab as T
import jp_bars
import jp_m5_archive as M5A
import open30_follow_lab as J
import pillar_lab as P
import yori_lab as Y

OUT_JSON, OUT_MD = "open30-prev-lab.json", "open30-prev-lab.md"
COLS = J.COLS + ("r",)
C = {k: i for i, k in enumerate(COLS)}
MAIN, CONF = J.MAIN, J.CONF
N_Q = 6
ALPHA = 0.05 / N_Q                # 99.17％
UP, DOWN = J.UP, J.DOWN
OUTS = J.OUTS
COST = J.COST
QS = (("P1", "朝に上げた株（m > 0）の中で、前の日に対する売買代金の多い半分 − 少ない半分", UP),
      ("P2", "朝に下げた株（m < 0）の中で、前の日に対する売買代金の多い半分 − 少ない半分", DOWN),
      ("P3", "全部の中で、前の日に対する売買代金の多い3分の1 − 少ない3分の1", UP))
SHORT = {"P1": "朝に上げた株のうち前の日に対する売買代金が多い半分", "P2": "朝に下げた株のうち前の日に対する売買代金が多い半分",
         "P3": "前の日に対する売買代金が多い3分の1"}
R_BANDS = (("10％未満", 0, 0.1), ("10〜25％", 0.1, 0.25), ("25〜50％", 0.25, 0.5), ("50〜100％", 0.5, 1.0),
           ("100％以上", 1.0, float("inf")))


# ════════════════════ 行 ════════════════════

def add_prev_ratio(rows, daily):
    """J58 の行（J.COLS の順）に r＝窓の売買代金 ÷ 前の日の売買代金 を足す。daily＝[(日付, 始, 高, 安, 終, 出来高)]（日付順）"""
    rows = np.asarray(rows, float).reshape(-1, len(J.COLS))
    if not len(rows):
        return np.zeros((0, len(COLS)))
    tv = [r[4] * r[5] for r in daily]
    at = {dt.date.fromisoformat(r[0]).toordinal(): k for k, r in enumerate(daily)}
    out = np.full(len(rows), np.nan)
    for i, row in enumerate(rows):
        k = at.get(int(row[J.C["day"]]))
        if k is None or k < J.BASE_DAYS:
            continue
        base = [x for x in tv[k - J.BASE_DAYS:k] if x > 0]          # J58 の stock_rows と同じ20日平均
        prev = tv[k - 1]
        if len(base) < J.BASE_DAYS // 2 or not prev or prev <= 0:
            continue
        out[i] = row[J.C["tvr"]] * (sum(base) / len(base)) / prev
    return np.column_stack([rows, out])


def load(codes, fetch, arc=None):
    """J58 の load をそのまま使い、行ごとに r を足す（J58 の関数は書き換えない＝一時的に包むだけ）"""
    orig = J.stock_rows

    def rows(ci, daily, m5, h1):
        return add_prev_ratio(orig(ci, daily, m5, h1), daily)

    J.stock_rows = rows
    try:
        A, missing = J.load(codes, fetch, arc)
    finally:
        J.stock_rows = orig
    if A.shape[1] != len(COLS):
        A = np.zeros((0, len(COLS)))
    return A[np.isfinite(A[:, C["r"]])] if len(A) else A, missing


# ════════════════════ 組 ════════════════════

def groups(A):
    """{問い: 組の番号の列（0＝多い組・1＝少ない組・−1＝入れない）}。同じ朝・同じ標本の中で順位を付ける"""
    g = {k: np.full(len(A), -1) for k, _, _ in QS}
    if not len(A):
        return g
    key = A[:, C["day"]] * 2 + A[:, C["sample"]]
    m, r = A[:, C["m"]], A[:, C["r"]]
    for u in np.unique(key):
        ix = np.where(key == u)[0]
        for q, sel in (("P1", m[ix] > 0), ("P2", m[ix] < 0)):
            s = ix[sel]
            s = s[np.argsort(r[s], kind="stable")]
            h = len(s) // 2                                        # 奇数なら真ん中の1つは入れない
            if h:
                g[q][s[-h:]] = 0
                g[q][s[:h]] = 1
        s = ix[np.argsort(r[ix], kind="stable")]
        t = len(s) // 3
        if t:
            g["P3"][s[-t:]] = 0
            g["P3"][s[:t]] = 1
    return g


def _trade(v, m, sign):
    """組0 を窓の終わりに買う（sign=1）・売る（sign=−1）形の費用後"""
    x = sign * v[m & np.isfinite(v)]
    if not len(x):
        return {"n": 0, "mean": None, "net": None, "win": None}
    return {"n": int(len(x)), "mean": float(x.mean()), "net": float(x.mean() - COST), "win": float((x > COST).mean())}


def _band(A, mk):
    m, y1, y2 = A[:, C["m"]], A[:, C["y1"]], A[:, C["y2"]]
    if not mk.any():
        return {"n": 0}
    ok1 = mk & np.isfinite(y1)
    return {"n": int(mk.sum()), "y2": float(y2[mk].mean()), "y1": float(y1[ok1].mean()) if ok1.any() else None,
            "cont_up": float(((m > 0) & (y2 > 0))[mk].mean()), "cont_down": float(((m < 0) & (y2 < 0))[mk].mean())}


def analyze(A):
    A, _, _ = J.morning_stats(A)
    smp = A[:, C["sample"]]
    g = groups(A)
    res = {"sample": {}, "qs": {}, "summary": {}, "reading": {}}
    for s, tag in ((MAIN, "main"), (CONF, "conf")):
        mk = smp == s
        r = A[mk, C["r"]]
        res["sample"][tag] = {"days": int(len(np.unique(A[mk, C["day"]]))), "rows": int(mk.sum()),
                              "first": dt.date.fromordinal(int(A[mk, C["day"]].min())).isoformat() if mk.any() else None,
                              "last": dt.date.fromordinal(int(A[mk, C["day"]].max())).isoformat() if mk.any() else None,
                              "r_median": float(np.median(r)) if len(r) else None}
    for key, _, cont in QS:
        res["qs"][key] = {}
        sign = -1 if cont == DOWN else 1
        for col, _ in OUTS:
            v = A[:, C[col]]
            gm = np.where(smp == MAIN, g[key], -1)
            gc = np.where(smp == CONF, g[key], -1)
            qm, qc = J.measure(A, v, gm, ALPHA), J.measure(A, v, gc, ALPHA)
            dm, dc = J.direction(qm), J.direction(qc, halves=False)
            res["qs"][key][col] = {"main": qm, "conf": qc, "dir_main": dm, "dir_conf": dc,
                                   "trade_main": _trade(v, gm == 0, sign), "trade_conf": _trade(v, gc == 0, sign)}
            res["summary"][f"{key}-{col}"] = J.verdict(dm, dc, cont)
    m = A[:, C["m"]]
    for s, tag in ((MAIN, "main"), (CONF, "conf")):
        res["reading"][tag] = {}
        for part, sel in (("all", np.ones(len(A), bool)), ("up", m > 0), ("down", m < 0)):
            res["reading"][tag][part] = {name: _band(A, (smp == s) & sel & (A[:, C["r"]] >= a) & (A[:, C["r"]] < b))
                                         for name, a, b in R_BANDS}
    return res


def check_summary(A, missing, n_codes, store):
    B, _, _ = J.morning_stats(A)
    smp = B[:, C["sample"]]
    g = groups(B)
    out = {"n_codes": n_codes, "missing": {k: len(v) for k, v in missing.items()}, "rows": int(len(A)), "store": store,
           "kept_rows": int(len(B)), "sizes": {}, "r_bands": {}}
    for s, tag in ((MAIN, "main"), (CONF, "conf")):
        mk = smp == s
        out[tag] = {"days": int(len(np.unique(B[mk, C["day"]]))), "rows": int(mk.sum())}
        out["r_bands"][tag] = {name: int((mk & (B[:, C["r"]] >= a) & (B[:, C["r"]] < b)).sum()) for name, a, b in R_BANDS}
    for key, _, _ in QS:
        out["sizes"][key] = {t: [int(((smp == s) & (g[key] == k)).sum()) for k in (0, 1)] for s, t in ((MAIN, "main"), (CONF, "conf"))}
    return out


# ════════════════════ 書く ════════════════════

def _p(x, d=2):
    return Y._pct(x, d)


def _w(x):
    return "—" if x is None else f"{x * 100:.0f}％"


def _t(b):
    return f"{_p(b['net'])}（勝ち {_w(b['win'])}・{b['n']:,}回）" if b["n"] else "—"


def render_md(res):
    L = ["# J58P 最初の30分（60分）の売買代金が前の日の何％か → 前場の引け・大引けまで上がり続ける／下がり続けるか", "",
         f"作成: {res['generated_at']}（GitHub Actions で計算）。事前登録＝`{P.PREREG}`「J58P」（指紋 sha256 `{(res.get('prereg_sha256') or '')[:16]}…`）。",
         "銘柄名は出しません。前の日の売買代金1億円以上の株だけ。**主＝9:30 の時点（5分足 9:05〜9:30・2026-10-08〜）／"
         "確かめ＝10:00 の時点（1時間足・〜2026-10-07）**。どちらも**寄りの板寄せの売買代金は入っていない**。差は費用前。**売買の決まりではない**。", ""]
    r = res.get("result") or {}
    if r.get("error"):
        return "\n".join(L + [f"- ⚠️ 計算できず: {r['error']}", ""]) + "\n"
    s = r["sample"]
    L += [f"- 主：{s['main']['days']}朝・{s['main']['rows']:,}行（{s['main']['first']}〜{s['main']['last']}・割合の中央値 {_w(s['main']['r_median'])}）／"
          f"確かめ：{s['conf']['days']}朝・{s['conf']['rows']:,}行（{s['conf']['first']}〜{s['conf']['last']}・中央値 {_w(s['conf']['r_median'])}）", "",
          "## 判定（3問 × 2つの結果・99.17％の幅）", "",
          "| 問い | 結果 | 主の差（幅） | 確かめの差（幅） | 判定 | 多い組を持つと（費用後・主／確かめ・P2 は売り） |", "|---|---|---|---|---|---|"]
    for key, name, _ in QS:
        for col, lab in OUTS:
            q = r["qs"][key][col]
            qm, qc = q["main"], q["conf"]
            L.append(f"| {key} {name} | {lab} | {_p(qm['value'])}（{_p(qm['lo'])}〜{_p(qm['hi'])}） | "
                     f"{_p(qc['value'])}（{_p(qc['lo'])}〜{_p(qc['hi'])}） | **{r['summary'][f'{key}-{col}']}** | "
                     f"{_t(q['trade_main'])}／{_t(q['trade_conf'])} |")
    for tag, lab in (("main", "主（9:05〜9:30 の売買代金 ÷ 前の日・9:30→大引け）"), ("conf", "確かめ（9:00〜10:00 の売買代金 ÷ 前の日・10:00→大引け）")):
        L += ["", f"## 読むだけ：{lab}", "",
              "| 前の日に対する割合 | 全部：件数・→大引け | 朝に上げた株：件数・→大引け・上がり続けた | 朝に下げた株：件数・→大引け・下がり続けた |", "|---|---|---|---|"]
        rd = r["reading"][tag]
        for name, _, _ in R_BANDS:
            a, u, d = rd["all"][name], rd["up"][name], rd["down"][name]
            fa = f"{a['n']:,}・{_p(a['y2'])}" if a["n"] else "—"
            fu = f"{u['n']:,}・{_p(u['y2'])}・{_w(u['cont_up'])}" if u["n"] else "—"
            fd = f"{d['n']:,}・{_p(d['y2'])}・{_w(d['cont_down'])}" if d["n"] else "—"
            L.append(f"| {name} | {fa} | {fu} | {fd} |")
    L += ["", "- ⚠️ 主は約50朝だけ（幅が広い）。確かめは 10:00 で 9:30 そのものではない。板寄せの売買代金が入らない＝オーナーの 9:30 の画面（J59）とは中身が違う。"
          "いま上場している銘柄だけ。費用は往復0.1％で、小さい株では足りない。**使うなら前向きの登録で確かめてから**。",
          "", "---", "", "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def listing(res, today):
    """検証済みリスト（verified_list.SOURCES）が読む欄。✅ 法則で多い組の形が主と確かめの両方で費用後プラスのときだけ載せない"""
    r = res.get("result") or {}
    out = {"kind": "backtest", "section": "J58P", "titles": {}, "verdicts": {}}
    for key, _, cont in QS:
        out["titles"][key] = (f"9:30 の時点で「{SHORT[key]}」の株を 9:30 に{'売り' if cont == DOWN else '買い'}、"
                              f"11:30／大引けで手じまう（主 約50朝＋確かめ 約2年）")
        q = (r.get("qs") or {}).get(key) or {}
        words = [(r.get("summary") or {}).get(f"{key}-{c}", "—") for c, _ in OUTS]
        nets = [(q.get(c) or {}).get(b, {}).get("net") for c, _ in OUTS for b in ("trade_main", "trade_conf")]
        if any(w.startswith("✅") for w in words) and all(x is not None and x > 0 for x in nets):
            continue
        conf = (q.get("y2") or {}).get("trade_conf") or {}
        out["verdicts"][key] = {"status": "stop", "decided_on": today, "n": conf.get("n"), "mean": conf.get("net"), "lo": None, "hi": None,
                                "reason": f"過去のデータで1回だけ数えて、続く法則も費用後プラスも無い（→11:30 {words[0]}・→大引け {words[1]}・"
                                          f"9:30 に持ち大引けで手じまうと費用後 主 {_p(nets[2])}・確かめ {_p(nets[3])}）"}
    return out


def main(argv):
    res = {"generated_at": dt.datetime.now(P.JST).isoformat(timespec="minutes"), "prereg_file": P.PREREG,
           "prereg_sha256": P.prereg_sha256()}
    try:
        stocks, list_date = jp_bars.load_universe()
        codes = sorted(stocks)
        arc = M5A.load(J.ARCHIVE) if os.path.exists(J.ARCHIVE) else None
        print(f"5分足：{'保管庫 ' + J.ARCHIVE if arc else '値段の置き場（60日）'}", flush=True)
        A, missing = load(codes, jp_bars.fetcher(), arc)
        store = jp_bars.info()
        res["price_store"] = store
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
