# -*- coding: utf-8 -*-
"""J58V J58 の過去のデータで、最初の30分（60分）の出来高が「ふだんの1日の何倍か」の帯で、引けまで上がり続けるか・下がり続けるか。
2026-12-21 夜 登録・オーナー「J58の過去データで出来高の何倍かも調べてください」→「ふだんの出来高の何倍」。PILLAR_PREREG.md「J58V」。

行は J58（open30_follow_lab.py）の load・stock_rows をそのまま使う。倍率 v＝J58 の tvr（窓の売買代金 ÷ 20営業日の平均）。
v = 0 の行は数えない。多い組＝v ≥ 0.5倍・少ない組＝0 < v < 0.1倍。
V1 朝に上げた株／V2 朝に下げた株／V3 全部 × →11:30・→大引け＝6 の判定（99.17％の幅）。主と確かめで同じ向き＝✅ 法則。

⚠️ 決まりは PILLAR_PREREG.md「J58V」と下の定数に固定。出力（open30-vol-lab.json / .md）は集計だけ・銘柄名なし（SYNC禁忌）。

実行: python open30_vol_lab.py --check   （点検だけ＝行数と組ごとの回数。損益は数えない・何も書き出さない）
      python open30_vol_lab.py           （本番。Actions の open30-vol-lab.yml から手動で・1回だけ）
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
import open30_prev_lab as PV
import pillar_lab as P

OUT_JSON, OUT_MD = "open30-vol-lab.json", "open30-vol-lab.md"
C = J.C
MAIN, CONF = J.MAIN, J.CONF
N_Q = 6
ALPHA = 0.05 / N_Q                # 99.17％
UP, DOWN = J.UP, J.DOWN
OUTS = J.OUTS
HIGH = 0.5                        # 多い組＝v ≥ 0.5倍
LOW = 0.1                         # 少ない組＝0 < v < 0.1倍
QS = (("V1", "朝に上げた株（m > 0）：ふだんの0.5倍以上 − 0.1倍未満", UP),
      ("V2", "朝に下げた株（m < 0）：ふだんの0.5倍以上 − 0.1倍未満", DOWN),
      ("V3", "全部：ふだんの0.5倍以上 − 0.1倍未満", UP))
SHORT = {"V1": "朝に上げて、出来高がふだんの1日の0.5倍以上", "V2": "朝に下げて、出来高がふだんの1日の0.5倍以上",
         "V3": "出来高がふだんの1日の0.5倍以上"}
V_BANDS = (("0.1倍未満", 0, 0.1), ("0.1〜0.25倍", 0.1, 0.25), ("0.25〜0.5倍", 0.25, 0.5), ("0.5〜1倍", 0.5, 1.0),
           ("1倍以上", 1.0, float("inf")))


def keep_rows(A):
    """v = 0（窓の売買代金が0）と数えられない行を除く"""
    A = np.asarray(A, float).reshape(-1, len(J.COLS))
    v = A[:, C["tvr"]]
    return A[np.isfinite(v) & (v > 0)]


def groups(A):
    """{問い: 組の番号の列（0＝多い組・1＝少ない組・−1＝入れない）}"""
    v, m = A[:, C["tvr"]], A[:, C["m"]]
    hi, lo = v >= HIGH, (v > 0) & (v < LOW)
    out = {}
    for key, sel in (("V1", m > 0), ("V2", m < 0), ("V3", np.ones(len(A), bool))):
        g = np.full(len(A), -1)
        g[sel & lo] = 1
        g[sel & hi] = 0
        out[key] = g
    return out


def _band(A, mk):
    m, y1, y2 = A[:, C["m"]], A[:, C["y1"]], A[:, C["y2"]]
    if not mk.any():
        return {"n": 0}
    ok1 = mk & np.isfinite(y1)
    return {"n": int(mk.sum()), "y2": float(y2[mk].mean()), "y1": float(y1[ok1].mean()) if ok1.any() else None,
            "cont_up": float(((m > 0) & (y2 > 0))[mk].mean()), "cont_down": float(((m < 0) & (y2 < 0))[mk].mean())}


def analyze(A):
    A, _, _ = J.morning_stats(keep_rows(A))
    smp = A[:, C["sample"]]
    g = groups(A)
    res = {"sample": {}, "qs": {}, "summary": {}, "reading": {}}
    for s, tag in ((MAIN, "main"), (CONF, "conf")):
        mk = smp == s
        v = A[mk, C["tvr"]]
        res["sample"][tag] = {"days": int(len(np.unique(A[mk, C["day"]]))), "rows": int(mk.sum()),
                              "first": dt.date.fromordinal(int(A[mk, C["day"]].min())).isoformat() if mk.any() else None,
                              "last": dt.date.fromordinal(int(A[mk, C["day"]].max())).isoformat() if mk.any() else None,
                              "v_median": float(np.median(v)) if len(v) else None}
    for key, _, cont in QS:
        res["qs"][key] = {}
        sign = -1 if cont == DOWN else 1
        for col, _ in OUTS:
            y = A[:, C[col]]
            gm = np.where(smp == MAIN, g[key], -1)
            gc = np.where(smp == CONF, g[key], -1)
            qm, qc = J.measure(A, y, gm, ALPHA), J.measure(A, y, gc, ALPHA)
            dm, dc = J.direction(qm), J.direction(qc, halves=False)
            res["qs"][key][col] = {"main": qm, "conf": qc, "dir_main": dm, "dir_conf": dc,
                                   "trade_main": PV._trade(y, gm == 0, sign), "trade_conf": PV._trade(y, gc == 0, sign)}
            res["summary"][f"{key}-{col}"] = J.verdict(dm, dc, cont)
    m, v = A[:, C["m"]], A[:, C["tvr"]]
    for s, tag in ((MAIN, "main"), (CONF, "conf")):
        res["reading"][tag] = {}
        for part, sel in (("all", np.ones(len(A), bool)), ("up", m > 0), ("down", m < 0)):
            res["reading"][tag][part] = {name: _band(A, (smp == s) & sel & (v >= a) & (v < b)) for name, a, b in V_BANDS}
    return res


def check_summary(A, missing, n_codes, store):
    B, _, _ = J.morning_stats(keep_rows(A))
    smp = B[:, C["sample"]]
    g = groups(B)
    out = {"n_codes": n_codes, "missing": {k: len(v) for k, v in missing.items()}, "rows": int(len(A)), "store": store,
           "kept_rows": int(len(B)), "zero_rows": int((np.asarray(A)[:, C["tvr"]] <= 0).sum()) if len(A) else 0,
           "sizes": {}, "v_bands": {}}
    for s, tag in ((MAIN, "main"), (CONF, "conf")):
        mk = smp == s
        out[tag] = {"days": int(len(np.unique(B[mk, C["day"]]))), "rows": int(mk.sum())}
        out["v_bands"][tag] = {name: int((mk & (B[:, C["tvr"]] >= a) & (B[:, C["tvr"]] < b)).sum()) for name, a, b in V_BANDS}
    for key, _, _ in QS:
        out["sizes"][key] = {t: [int(((smp == s) & (g[key] == k)).sum()) for k in (0, 1)] for s, t in ((MAIN, "main"), (CONF, "conf"))}
    return out


def render_md(res):
    _p, _w, _t = PV._p, PV._w, PV._t
    L = ["# J58V 最初の30分（60分）の出来高がふだんの1日の何倍か → 前場の引け・大引けまで上がり続ける／下がり続けるか", "",
         f"作成: {res['generated_at']}（GitHub Actions で計算）。事前登録＝`{P.PREREG}`「J58V」（指紋 sha256 `{(res.get('prereg_sha256') or '')[:16]}…`）。",
         "銘柄名は出しません。前の日の売買代金1億円以上の株だけ。倍率＝窓の売買代金 ÷ 前の日より前の20営業日の平均（出来高の倍率とほぼ同じ）。"
         "**主＝9:30 の時点（5分足 9:05〜9:30・2026-10-08〜）／確かめ＝10:00 の時点（1時間足 9:00〜10:00・〜2026-10-07）**。"
         "どちらも**寄りの板寄せの出来高は入っていない**。窓の出来高が0の行は数えない。差は費用前。**売買の決まりではない**。", ""]
    r = res.get("result") or {}
    if r.get("error"):
        return "\n".join(L + [f"- ⚠️ 計算できず: {r['error']}", ""]) + "\n"
    s = r["sample"]
    L += [f"- 主：{s['main']['days']}朝・{s['main']['rows']:,}行（{s['main']['first']}〜{s['main']['last']}・倍率の中央値 {s['main']['v_median']:.2f}倍）／"
          f"確かめ：{s['conf']['days']}朝・{s['conf']['rows']:,}行（{s['conf']['first']}〜{s['conf']['last']}・中央値 {s['conf']['v_median']:.2f}倍）", "",
          "## 判定（3問 × 2つの結果・99.17％の幅）", "",
          "| 問い | 結果 | 主の差（幅） | 確かめの差（幅） | 判定 | 多い組を持つと（費用後・主／確かめ・V2 は売り） |", "|---|---|---|---|---|---|"]
    for key, name, _ in QS:
        for col, lab in OUTS:
            q = r["qs"][key][col]
            qm, qc = q["main"], q["conf"]
            L.append(f"| {key} {name} | {lab} | {_p(qm['value'])}（{_p(qm['lo'])}〜{_p(qm['hi'])}） | "
                     f"{_p(qc['value'])}（{_p(qc['lo'])}〜{_p(qc['hi'])}） | **{r['summary'][f'{key}-{col}']}** | "
                     f"{_t(q['trade_main'])}／{_t(q['trade_conf'])} |")
    for tag, lab in (("main", "主（9:05〜9:30 の出来高がふだんの何倍か・9:30→大引け）"), ("conf", "確かめ（9:00〜10:00 の出来高がふだんの何倍か・10:00→大引け）")):
        L += ["", f"## 読むだけ：{lab}", "",
              "| ふだんの何倍 | 全部：件数・→大引け | 朝に上げた株：件数・→大引け・上がり続けた | 朝に下げた株：件数・→大引け・下がり続けた |", "|---|---|---|---|"]
        rd = r["reading"][tag]
        for name, _, _ in V_BANDS:
            a, u, d = rd["all"][name], rd["up"][name], rd["down"][name]
            fa = f"{a['n']:,}・{_p(a['y2'])}" if a["n"] else "—"
            fu = f"{u['n']:,}・{_p(u['y2'])}・{_w(u['cont_up'])}" if u["n"] else "—"
            fd = f"{d['n']:,}・{_p(d['y2'])}・{_w(d['cont_down'])}" if d["n"] else "—"
            L.append(f"| {name} | {fa} | {fu} | {fd} |")
    L += ["", "- ⚠️ 主は約50朝だけ（幅が広い）。確かめは 10:00 で 9:30 そのものではなく、窓の長さも違う。板寄せの出来高が入らない＝オーナーの 9:30 の画面（J54）とは中身が違う。"
          "いま上場している銘柄だけ。費用は往復0.1％で、小さい株では足りない。**使うなら前向きの登録で確かめてから**。",
          "", "---", "", "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def listing(res, today):
    r = res.get("result") or {}
    out = {"kind": "backtest", "section": "J58V", "titles": {}, "verdicts": {}}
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
                                          f"9:30 に持ち大引けで手じまうと費用後 主 {PV._p(nets[2])}・確かめ {PV._p(nets[3])}）"}
    return out


def main(argv):
    res = {"generated_at": dt.datetime.now(P.JST).isoformat(timespec="minutes"), "prereg_file": P.PREREG,
           "prereg_sha256": P.prereg_sha256()}
    try:
        stocks, list_date = jp_bars.load_universe()
        codes = sorted(stocks)
        arc = M5A.load(J.ARCHIVE) if os.path.exists(J.ARCHIVE) else None
        print(f"5分足：{'保管庫 ' + J.ARCHIVE if arc else '値段の置き場（60日）'}", flush=True)
        A, missing = J.load(codes, jp_bars.fetcher(), arc)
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
