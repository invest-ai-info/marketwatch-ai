# -*- coding: utf-8 -*-
"""朝のメール用「出来高急増の上位20」。2026-12-25 オーナー「朝メールに載せる」。

12/23 にサイトのランキングを外した（Yahoo 由来の値を公開面に出さない）ので、同じ一覧を**自分用のメールだけ**で届ける。
中身は build_jp_rankings.py が夕方に作る jp-rankings.json の "hot" をそのまま使う（ここで選び直さない・取りに行かない）。
楽天の画面に登録する順＝この順位（朝の板の記録の一覧の番号 slot になる）。楽天の1画面は20件なので、登録用の行は
上位19＋1306（全体の窓）＝これまでの朝の板の記録と同じ形（21件にすると最後の1件が別のタブへ押し出される・11/11）。

⚠️ サイトには出さない（生成スクリプトから呼ばない）。
⚠️ 買いの候補ではない＝「寄りで買わない」目印 C・B候補（jp_markers）に当てはまる株には印を付ける。
"""
import datetime as dt
import json
import os

import jp_markers

HERE = os.path.dirname(os.path.abspath(__file__))
RANKINGS = os.path.join(HERE, "jp-rankings.json")
REGISTER_TOP = 19         # 登録用の行に入れる数（＋1306 で20件＝楽天の1画面）
TITLE = "【🇯🇵 日本株：出来高急増の上位20（朝の板に登録する銘柄）】"


def load(path=RANKINGS):
    """jp-rankings.json。無い・壊れているときは None"""
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _mark(code, flags):
    r = flags.get(code) or {}
    names = [n for k, n in (("c", "C"), ("b", "B候補")) if r.get(k)]
    return f" 〔{'・'.join(names)}〕" if names else ""


def _fmt(r, flags):
    vol = "—" if r.get("relvol") is None else f"{r['relvol']:.1f}倍"
    tv = "—" if r.get("turnover_d1") is None else f"{r['turnover_d1']:.1f}億円"
    pct = "—" if r.get("pct") is None else f"{r['pct'] * 100:+.1f}%"
    return f"{r['code']} {r['name']}  出来高 {vol}・売買代金 {tv}・前の日 {pct}{_mark(r['code'], flags)}"


def section(rankings, markers, today):
    """朝のメールの節（行のリスト）。today＝date。平日でなければ空。一覧が無い・古いときはそう書く。純関数。"""
    if today.weekday() >= 5:
        return []
    if not rankings or not rankings.get("asof") or not rankings.get("hot"):
        return [TITLE, "  ⚠️ 一覧を読めなかった（jp-rankings.json）＝今朝は証券会社の画面のランキングで探す", ""]
    if not jp_markers.fresh(rankings, today):
        return [TITLE, f"  ⚠️ 一覧の日付が {rankings['asof']}（今朝の前の取引日ではない）＝今朝は使わない", ""]
    asof = dt.date.fromisoformat(rankings["asof"])
    hot = rankings["hot"]
    # 印は同じ日の引けで作った目印だけを使う（日付が違えば付けずに、そう書く）
    same = bool(markers) and markers.get("asof") == rankings["asof"]
    flags = {r["code"]: r for r in (markers.get("rows") or [])} if same else {}
    L = [TITLE,
         f"  {asof} の引け・主要な約{rankings.get('universe', 0)}銘柄のうち売買代金10億円以上から、出来高がふだん（20営業日の平均）の何倍かの順", ""]
    L += [f"     {i}. {_fmt(r, flags)}" for i, r in enumerate(hot, 1)]
    L += ["", "  登録用（上位19＋全体を見る 1306＝楽天の1画面20件）：", "     " + " ".join([r["code"] for r in hot[:REGISTER_TOP]] + ["1306"]), ""]
    if not same:
        L.append("  ※ C・B候補の印は今回なし（目印の一覧の日付が合わない）")
    L += ["  ※ 注目が集まった株の一覧で、買いの候補ではない。〔C〕〔B候補〕の意味は上の「寄りで買わない目印」の節", ""]
    return L
