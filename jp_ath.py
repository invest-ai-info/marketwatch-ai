# -*- coding: utf-8 -*-
"""朝のメール用「上場来高値を更新した株」。2026-12-30 オーナー「上場来高値更新ランキングも入れてください」。

中身は build_jp_highs.py が夕方に作る jp-highs.json の "highs"（年初来・昨年来高値の更新）のうち record＝記録上の最高値を更新したもの。
売買代金の大きい順。上場日まで確かめられたもの（listed）だけ「上場来」と言い切り、ほかは〔記録上〕と書く（Yahoo の記録が途中から始まる株がある）。
⚠️ サイトには出さない。買いの候補ではない（高値の罠の目印は jp_markers の参考の欄）。純関数＋読むだけ。
"""
import json
import os

import jp_markers

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jp-highs.json")
SHOW_TOP = 15
TITLE = "【🇯🇵 日本株：上場来高値を更新した株（売買代金の大きい順）】"


def load(path=PATH):
    """jp-highs.json 全体。無い・壊れているときは None"""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def section(data, today):
    """朝のメールの節（行のリスト）。平日でなければ空。一覧が無い・古いときはそう書く。純関数"""
    if today.weekday() >= 5:
        return []
    if not data or not data.get("asof") or data.get("highs") is None:
        return [TITLE, "  ⚠️ 一覧を読めなかった（jp-highs.json）＝今朝は証券会社の画面で確かめる", ""]
    if not jp_markers.fresh(data, today):
        return [TITLE, f"  ⚠️ 一覧の日付が {data['asof']}（今朝の前の取引日ではない）＝今朝は使わない", ""]
    rows = sorted((r for r in data["highs"] if r.get("record")), key=lambda r: -(r.get("turnover") or 0))
    mk = data.get("markers") or {}
    flags = {r["code"]: r for r in mk.get("rows") or []} if mk.get("asof") == data["asof"] else {}
    L = [TITLE, f"  {data['asof']}・東証の全上場 {data.get('universe', 0):,}銘柄のうち {len(rows)}銘柄が更新（取引時間中の高値で判定）", ""]
    for i, r in enumerate(rows[:SHOW_TOP], 1):
        f = flags.get(r["code"]) or {}
        names = [n for k, n in (("c", "C"), ("b", "B候補")) if f.get(k)]
        prev = f"・それまでの高値 {r['record_prev']:,.10g}円" if r.get("record_prev") else ""
        L.append(f"     {i}. {r['code']} {r['name']}  高値 {r['ext']:,.10g}円{prev}・前の日 {r['pct'] * 100:+.1f}%・売買代金 {r['turnover']:.1f}億円"
                 + ("" if r.get("listed") else " 〔記録上〕") + (f" 〔{'・'.join(names)}〕" if names else ""))
    if not rows:
        L.append("     （なし）")
    if len(rows) > SHOW_TOP:
        L.append(f"     …ほか {len(rows) - SHOW_TOP}銘柄（売買代金の小さいもの）")
    L += ["", "  ※ 〔記録上〕＝手元の値段の記録の中では最高値だが、上場した日からの記録かは確かめられていない。買いの候補ではない", ""]
    return L
