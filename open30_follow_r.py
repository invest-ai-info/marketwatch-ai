# -*- coding: utf-8 -*-
"""J58R J58 の数え直し：5分足の保管庫が120日になったら、J58 で見ていない朝（2026-12-21 以降）だけで同じ12の判定。
2026-12-20 夜 登録・オーナー「120日で数え直す」。PILLAR_PREREG.md「J58R」。

行の作り方・問い・幅・向きの付け方は J58（`open30_follow_lab.py`）の関数のまま。違うのは
①主の朝＝2026-12-21 以降だけ（確かめの1時間足は使わない）②判定＝新しい朝の向きが J58 の確かめ（約2年）の向きと同じなら ✅。

起こし方：jp-5m-archive.yml が保存のあと、n_days ≥ 120 で出力がまだ無ければ open30-follow-r.yml を mode=auto で起こす。
auto＝点検（損益なし）で主の朝を数え、50朝以上なら本番を1回、足りなければ何も書かない。

⚠️ 出力（open30-follow-lab-r.json / .md）は集計だけ・銘柄名なし（SYNC禁忌）。
実行: python open30_follow_r.py --check ／ --auto ／（引数なし＝本番）／ --relist
"""
import datetime as dt
import json
import os
import sys

import numpy as np

import jp_bars
import jp_m5_archive as M5A
import open30_follow_lab as O
import pillar_lab as P
import yori_lab as Y

OUT_JSON, OUT_MD = "open30-follow-lab-r.json", "open30-follow-lab-r.md"
R_FROM = "2026-12-21"              # J58 の主は 〜2026-12-18
NEED_DAYS = 120                    # 保管庫の日数がこれ以上で起こす
MIN_MAIN_DAYS = 50                 # 新しい朝がこれ未満なら本番をしない
DAILY_RANGE = "1y"
# J58 の確かめ（1時間足・約2年）で向きが付いた問い（2026-12-20 の出力から・事前登録に書いた4つ）
PREV_DIR = {"Q1-y2": O.DOWN, "Q3-y1": O.DOWN, "Q5-y1": O.DOWN, "Q5-y2": O.DOWN}


def verdict_r(dm, prev, cont):
    word = lambda d: "続く" if d == cont else "戻る"  # noqa: E731
    if not dm:
        return "見えない"
    if prev and dm == prev:
        return f"✅ 確かめられた：{word(dm)}"
    if prev:
        return f"✕ 向きが逆（J58 の確かめは{word(prev)}）"
    return f"△ 新しい朝だけ：{word(dm)}"


def load(codes, fetch, arc):
    """日足（Yahoo の1年）と保管庫の5分足 → 行。主＝R_FROM 以降・確かめは作らない"""
    parts, missing = [], {"daily": [], "m5": []}
    saved = (O.MAIN_FROM, O.CONF_TO)
    O.MAIN_FROM, O.CONF_TO = R_FROM, "0000-00-00"          # J58 の stock_rows を、主の始まりだけ変えて使う
    try:
        for i, code in enumerate(codes):
            d = fetch(code, "1d", DAILY_RANGE)
            if not d:
                missing["daily"].append(code)
                continue
            daily = sorted({t.date().isoformat(): (t.date().isoformat(), o, h, lo, c, v) for t, o, h, lo, c, v in d}.values())
            m5 = O.m5_days(code, fetch, arc, daily)
            if not m5:
                missing["m5"].append(code)
                continue
            parts.append(O.stock_rows(i, daily, m5, {}))
            if (i + 1) % 500 == 0:
                print(f"  ...{i + 1}/{len(codes)}", flush=True)
    finally:
        O.MAIN_FROM, O.CONF_TO = saved
    A = np.vstack(parts) if parts else np.zeros((0, len(O.COLS)))
    return A, missing


def main_days(A):
    B, _, _ = O.morning_stats(A)
    return int(len(np.unique(B[B[:, O.C["sample"]] == O.MAIN, O.C["day"]])))


def analyze(A):
    res = O.analyze(A)
    res["summary_r"] = {}
    for key, _, cont, _, _ in O.QS:
        for col, _ in O.OUTS:
            k = f"{key}-{col}"
            res["summary_r"][k] = verdict_r(res["qs"][key][col]["dir_main"], PREV_DIR.get(k), cont)
    return res


def listing(res, today):
    """検証済みリストの欄。✅ で 9:30 に買う形が新しい朝でも費用後プラスのものだけ載せない（前向きの候補）"""
    r = res.get("result") or {}
    out = {"kind": "backtest", "section": "J58R", "titles": {}, "verdicts": {}}
    for key, _, _, _, _ in O.QS:
        out["titles"][key] = f"9:30 の時点で「{O.SHORT[key]}」の株を 9:30 に買い、11:30／大引けで売る（J58R・J58 で見ていない朝だけ）"
        q = (r.get("qs") or {}).get(key) or {}
        words = [(r.get("summary_r") or {}).get(f"{key}-{c}", "—") for c, _ in O.OUTS]
        nets = [((q.get(c) or {}).get("buy_main") or {}).get("net") for c, _ in O.OUTS]
        if any(w.startswith("✅") for w in words) and all(x is not None and x > 0 for x in nets):
            continue
        b = (q.get("y2") or {}).get("buy_main") or {}
        out["verdicts"][key] = {"status": "stop", "decided_on": today, "n": b.get("n"), "mean": b.get("net"), "lo": None, "hi": None,
                                "reason": f"J58 で見ていない朝で数え直して、続く法則も費用後プラスも無い（→11:30 {words[0]}・→大引け {words[1]}・"
                                          f"9:30 に買うと費用後 →11:30 {O._p(nets[0])}・→大引け {O._p(nets[1])}）"}
    return out


def relist(path=OUT_JSON):
    with open(path, encoding="utf-8") as fh:
        res = json.load(fh)
    res.update(listing(res, dt.datetime.now(P.JST).date().isoformat()))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1, default=str)
    return res


def render_md(res):
    L = ["# J58R 9:30 までの動きのあと続くか：J58 で見ていない朝だけで数え直す", "",
         f"作成: {res['generated_at']}（GitHub Actions で計算）。事前登録＝`{P.PREREG}`「J58R」（指紋 sha256 `{(res.get('prereg_sha256') or '')[:16]}…`）。",
         "銘柄名は出しません。前の日の売買代金1億円以上の株だけ。差は費用前。✅＝新しい朝の向きが J58 の確かめ（1時間足・約2年）と同じ。**売買の決まりではない**。", ""]
    r = res.get("result") or {}
    if r.get("error"):
        return "\n".join(L + [f"- ⚠️ 計算できず: {r['error']}", ""]) + "\n"
    s = r["sample"]["main"]
    L += [f"- 新しい朝：{s['days']}朝・{s['rows']:,}行（{s['first']}〜{s['last']}）・5分足の保管庫 {((res.get('m5_source') or {}).get('n_days'))}日", "",
          "| 問い | 結果 | 新しい朝の差（幅） | 判定 | 9:30 に買うと（費用後） |", "|---|---|---|---|---|"]
    for key, name, _, _, _ in O.QS:
        for col, lab in O.OUTS:
            q = r["qs"][key][col]
            m = q["main"]
            L.append(f"| {key} {name} | {lab} | {O._p(m['value'])}（{O._p(m['lo'])}〜{O._p(m['hi'])}） | **{r['summary_r'][f'{key}-{col}']}** | {O._b(q['buy_main'])} |")
    L += ["", "- ⚠️ 新しい朝は約60朝だけ（年末年始を含む）。いま上場している銘柄だけ。9:30 の値は 9:25〜9:30 の足の終値。",
          "", "---", "", "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def main(argv):
    if "--relist" in argv:
        print(json.dumps(relist().get("verdicts"), ensure_ascii=False, indent=1))
        return 0
    res = {"generated_at": dt.datetime.now(P.JST).isoformat(timespec="minutes"), "prereg_file": P.PREREG,
           "prereg_sha256": P.prereg_sha256()}
    st = json.load(open(M5A.STATUS, encoding="utf-8")) if os.path.exists(M5A.STATUS) else {}
    if not os.path.exists(O.ARCHIVE):
        print("🛑 5分足の保管庫が無い（jp5m/jp5m.npz）＝数えない")
        return 1
    try:
        stocks, list_date = jp_bars.load_universe()
        codes = sorted(stocks)
        A, missing = load(codes, Y.fetch_chart, M5A.load(O.ARCHIVE))
        n_main = main_days(A)
        if "--check" in argv or "--auto" in argv:
            print(json.dumps({"archive_days": st.get("n_days"), "main_days": n_main, "rows": int(len(A)),
                              "missing": {k: len(v) for k, v in missing.items()},
                              "sizes": O.check_summary(A, {"daily": missing["daily"], "h1": [], "m5": missing["m5"]}, len(codes), None)["sizes"]},
                             ensure_ascii=False, indent=1))
            if "--check" in argv:
                return 0
            if (st.get("n_days") or 0) < NEED_DAYS or n_main < MIN_MAIN_DAYS:
                print(f"まだ数えない：保管庫 {st.get('n_days')}日（{NEED_DAYS}日で）・新しい朝 {n_main}朝（{MIN_MAIN_DAYS}朝で）")
                return 0
        bad = set(missing["daily"]) | set(missing["m5"])
        if len(bad) > 0.05 * len(codes):
            raise RuntimeError(f"日足・5分足を取れなかった銘柄が {len(bad)}/{len(codes)}＝5％超。偏った組で判定しない（取り直す）")
        res["m5_source"] = st
        res["result"] = dict(analyze(A), n_codes=len(codes), list_date=list_date, n_missing={k: len(v) for k, v in missing.items()})
        res.update(listing(res, dt.datetime.now(P.JST).date().isoformat()))
    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        if "--check" in argv or "--auto" in argv:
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
