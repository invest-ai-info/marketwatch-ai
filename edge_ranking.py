# -*- coding: utf-8 -*-
"""エッジ番付の「🤖 自動化の候補くらべ」（2026-12-16 オーナー「今まで検証したすべてのものをエッジ番付に登録…後で見返して自動売買に
組み込むかどうかを確認するため。成績の悪いものは検証済みリストに移動して、成績の良いものだけを比べて」）。

いまの番付（signal-lab-tracker.json）はサイトのシグナルの条件だけ。ここは、それ以外の研究（日経の時刻の手法・月末月初・持つ形・
日本株の空売り・毎日の新しい方法）のうち【過去のデータで費用を引いた平均がプラスのもの】を、4つの関門で並べて比べる。

  ① 過去のデータ … 先に決めた線を越えたか（◯）・平均はプラスだがまだはっきりしない（△）
  ② 数え直し     … 別の書き方で数え直して全部一致したか（recheck/records.json）
  ③ 実際の値段   … 本物のティック（売り買いの差・手数料こみ）のテスターでもプラスか（edge-local-records.json の real）
  ④ 前向き       … 登録した日より後のデータだけで確かめたか

🔁 2026-12-16 夜：並べる順＝**100万円からの1か月平均の多い順**（オーナー「すべての手法は100万円からどのくらい増えるか、月平均でどのくらい
増えるかを基準に」・計算＝growth_yardstick.py・決まり＝PILLAR_PREREG「100万円の物差し」）。過去の記録と実際の値段でのテストの少ないほうで比べる。
位の決まり（コードが毎回決める・手で動かさない）＝幕内：④まで通った／十両：①〜③のうち2つ以上／幕下：それ以外。
番付から自動で外れるもの＝過去の平均が0以下・実際の値段で平均が0以下・前向きでストップ・見込みなしで終了（どれも検証済みリストへ）。
あとから「✅ プラスを確認」になった研究は、ここに書かなくても自動で入る（verified_list.collect の plus）。
新しい前向きを足したら CANDIDATES か NOT_LISTED（理由つき）に1行（tests/test_edge_ranking.py が見張る）。

⚠️ J-Quants で数えた研究は載せない（公開しない決まり）。⚠️ 前向きの途中の平均は出さない（回数だけ）。
⚠️ 研究の記録で、投資助言ではない。ここに載っても、自動で売買やメールにはつながらない。
実行: python edge_ranking.py   （番付を文字で出すだけ・何も書かない）
"""
import html
import json
import math
import os
import re
import sys

import growth_yardstick as G      # 🆕 2026-12-16 100万円の物差し（100万円→いくら・1か月平均）
import recheck_status as RS
import verified_list as V

ROOT = os.path.dirname(os.path.abspath(__file__))
LOCAL = "edge-local-records.json"


def _load(name, root=ROOT):
    try:
        with open(os.path.join(root, name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def _span(d, key=None):
    """記録の data の文から期間を読む（"2021-01-04〜2026-11-30 …"）。key="confirm" は確かめる期間（…確かめる＝2025-01-01 から）"""
    s = str(d.get("data") or "")
    m, c = re.search(r"(\d{4}-\d\d-\d\d)〜(\d{4}-\d\d-\d\d)", s), re.search(r"確かめる＝(\d{4}-\d\d-\d\d) から", s)
    if not m:
        return {}
    return {"lo": c.group(1) if key == "confirm" and c else m.group(1), "hi": m.group(2)}


# ── 過去の数字の読み方（どれも {"n","mean"(％か R),"win","t"} と期間 lo・hi を返す。same＝選んだ期間と同じ（良く見えすぎる）。
#    記録が読めなければ None＝その行は出さない） ──
def _p_verdict(f, cid):
    def g(root):
        v = (_load(f, root).get("verdicts") or {}).get(cid)
        if not v:
            return None
        m = v["mean"] * 100
        return {"n": v["n"], "mean": m, "win": v.get("win"), "t": v.get("t") or _t(v["mean"], v.get("lo"), v.get("hi"))}
    return g


def _p_detail(f, key, rule):
    def g(root):
        d = _load(f, root)
        for x in (d.get("result") or {}).get(key) or []:
            if x["rule"] == rule:
                s = x["s"]
                return dict({"n": s["n"], "mean": s["mean"], "win": s["win"], "t": s["t"], "same": key != "confirm",
                             "years": {y: (v["n"], v["mean"]) for y, v in (x.get("years") or {}).items()}}, **_span(d, key))
        return None
    return g


def _p_cal(q):
    def g(root):
        r = (_load("calendar-lab.json", root).get("results") or {}).get(q)
        return {"n": r["n"], "mean": r["mean"] * 100, "win": r["win_rate"], "t": _t(r["mean"], r["lo"], r["hi"]),
                "lo": r["first_trade"], "hi": r["last_trade"], "same": True} if r else None    # 結果を見たあとで選んだ2つ（登録文 R3F）
    return g


def _p_night(rid):
    """日経を夜に持つ9本（🔁 2026-12-16 追記④⑤）：業者の実際の費用・2019年からの1分足で数え直した集計（nikkei_night_past.py・nikkei_day_past.py → edge-local-records.json の night）"""
    def g(root):
        n = _load(LOCAL, root).get("night") or {}
        r = (n.get("rows") or {}).get(rid)
        return dict({k: r[k] for k in ("n", "mean", "win", "t", "lo", "hi")}, years={y: tuple(v) for y, v in r["years"].items()},
                    same=rid != "NR10", fee=n["cost"]) if r else None
    return g


def _p_day(rid):
    """日経を昼に持つ8本（🔁 2026-12-16 追記⑤・nikkei_day_past.py → edge-local-records.json の day）。segs＝数えた期間（NR5・NR6 は選ぶのに使った年を抜く）"""
    def g(root):
        r = ((_load(LOCAL, root).get("day") or {}).get("rows") or {}).get(rid)
        return dict({k: r[k] for k in ("n", "mean", "win", "t", "lo", "hi", "fee", "segs")}, years={y: tuple(v) for y, v in r["years"].items()},
                    same=len(r["segs"]) == 1, fee_fw=r.get("fee_fw", r["fee"]), mo=sum(G.months(a, b) for a, b in r["segs"])) if r else None
    return g


def _p_ndx(rid):
    """🆕 2026-12-19 ナスダック100の夜だけ（NYN）・昼だけ（NYO）：ETF の日足 1999年〜・今の費用（手元で数えた集計 → edge-local-records.json の ndx）"""
    def g(root):
        r = ((_load(LOCAL, root).get("ndx") or {}).get("rows") or {}).get(rid)
        return dict({k: r[k] for k in ("n", "mean", "win", "t", "lo", "hi")}, years={y: tuple(v) for y, v in r["years"].items()},
                    same=True) if r else None         # 夜だけの形は、費用なしの平均を見たあとで登録した＝良く見えすぎの側に置く
    return g


def _p_tai():
    def g(root):
        k = ((_load("taishaku-lab.json", root).get("result") or {}).get("groups") or {}).get("K2")
        if not k:
            return None
        e = k["eras"]["e3"]
        return {"n": e["n"], "mean": e["value"] * 100, "win": (k.get("read") or {}).get("e3", {}).get("tai", {}).get("win"),
                "t": _t(e["value"], e["lo"], e["hi"])}
    return g


def _t(mean, lo, hi):
    return mean / ((hi - lo) / 3.92) if lo is not None and hi is not None and hi > lo else None


LINE_T = 1.645     # 片側 p < 0.05
N = "日経225"
# id … 番付の行／line … ①で先に決めた線を越えた（True）か／real … edge-local-records.json の real の鍵／recount … recheck の記録の名前
# fwd … (前向きの記録, 腕, 目標の言葉)／demo … デモ口座で動かしている（demo_when＝その名前の記録が demo-watch.json に届いたら）／no_money … 100万円に直せない理由
# real_mix … 実際の値段の数字がほかの条件と合わせたもの＝100万円の「比べる数字」には使わない
CANDIDATES = [
    {"id": "NR10F-Q2", "market": N, "name": "月曜の夕方に買い、火曜の朝8時45分に売る", "past": _p_night("NR10F-Q2"), "recount": "NR10-Q1",
     "real": "NR10F-Q2", "fwd": ("nikkei-nr10-forward.json", "Q2", "2029-12-14 に判定"),
     "note": "5つの曜日から一番良いものを選んだ形＝過去の数字は良く見えすぎている"},
    {"id": "NR6", "market": N, "name": "3日続けて昼間に上げた翌朝、9時に売り、15時まで持つ（損切り0.5％）", "line": True,
     "past": _p_day("NR6"), "recount": "NR6-Q1", "plus": "NR6-Q1", "real": "NR6",
     "fwd": ("nikkei-streak-forward.json", "S", "50回で判定"), "demo": True, "line_t": 2.3263,
     "note": "選ぶのに使った2021〜2024年は数えていない。前に決めた線は軽い費用の見込みで越えたもので、実際の費用で2019年から数え直すと届かない（①は△に戻した）"},
    {"id": "NR10", "market": N, "name": "平日の夕方に買い、次の朝8時45分に売る（金曜は持たない）", "line": True, "past": _p_night("NR10"),
     "recount": "NR10-Q1", "plus": "NR10-Q1", "real": "NR10", "fwd": ("nikkei-nr10-forward.json", "Q1", "2029-12-14 に判定"),
     "note": "もうけの大半は月曜の晩の分。前に決めた線は先物の安い費用で越えたもので、実際の費用で数え直すと届かない（①は△に戻した）"},
    {"id": "CI", "market": "為替＋株価指数", "name": "金利の高い通貨と株価指数を半分ずつ持ち、月に1回だけ入れ替える（銘柄ごとに15％の損切り付き）", "line": True, "ci": True,
     "fwd": ("carry-stop-forward.json", "MS", "36か月ごとに見張り"),
     "note": "いつも持つ形なので、ほかの行と数字の意味がちがう。月に1回だけなので、前向きは崩れていないかの見張り。小さな口座では最小の枚数が大きすぎる（目安1,000万円）。実際の値段のテストは、損切りを付ける前の形のもの"},
    {"id": "J36-B", "no_money": "1日に何銘柄も出る形で、日ごとの記録が無い", "market": "日本株（空売り）", "name": "前の日に5％以上上げ、今朝もその株だけ高く寄った株を、寄りで売り引けで買い戻す", "line": True,
     "past": _p_tai(), "recount": "J36", "fwd": ("auction-forward.json", "B0", ""),
     "note": "数字は2023年10月からの分。1回の負けが25％になった例がある。制度で空売りできる株だけの数字で、売り禁や逆日歩は入っていない"},
    {"id": "NR5-D", "market": N, "name": "前の晩にNYダウが1％より上げた翌朝、9時に売る（利確・損切り0.25％）",
     "past": _p_day("NR5-D"), "real": "NR5",
     "fwd": ("nikkei-nyup-forward.json", "D", "100回で判定"), "demo": True, "real_mix": True},
    {"id": "NR5-N", "market": N, "name": "前の晩にナスダックが1％より上げた翌朝、9時に売る（利確・損切り0.25％）",
     "past": _p_day("NR5-N"), "real": "NR5",
     "fwd": ("nikkei-nyup-forward.json", "N", "100回で判定"), "demo": True, "real_mix": True},
    {"id": "R10F-F1", "market": N, "name": "昼休みの間に0.2％以上動いた日、同じ向きに午後を持つ", "past": _p_day("R10F-F1"), "real": "R10F-F1",
     "fwd": ("lunch-gap-forward.json", "F1", "100回で判定")},   # デモは 2026-12-17 に外した（オーナー）
    {"id": "R10F-F2", "market": N, "name": "毎日、昼休みの動きと同じ向きに午後を持つ", "past": _p_day("R10F-F2"),
     "real": "R10F-F2", "fwd": ("lunch-gap-forward.json", "F2", "250日で判定")},
    {"id": "R3-Q3", "market": N, "name": "月の最後の5日から翌月の2日目まで買って持つ", "past": _p_cal("Q3"), "real": "R3-Q3",
     "fwd": ("calendar-forward.json", "Q3", "36回で判定"), "demo": True, "note": "後半の時代は弱い"},
    {"id": "R3-Q1", "market": "米国株価指数", "name": "S&P500を月の最後の日から翌月の3日目まで買って持つ", "past": _p_cal("Q1"),
     "real": "R3-Q1", "fwd": ("calendar-forward.json", "Q1", "36回で判定")},
    {"id": "NR8F-A1", "market": N, "name": "朝の窓が11時までに埋まったら、戻った向きに15時まで持つ",
     "past": _p_day("NR8F-A1"), "real": "NR8F-A1",
     "fwd": ("nikkei-nr8-forward.json", "A1", "200回で判定"), "demo": True},
    {"id": "NR8F-A2", "market": N, "name": "週の最後の日の14時に買い、15時に売る",
     "past": _p_day("NR8F-A2"), "real": "NR8F-A2",
     "fwd": ("nikkei-nr8-forward.json", "A2", "200回で判定")},   # デモは 2026-12-17 に外した（オーナー）
    {"id": "NR8F-A3", "market": N, "name": "500円の区切りの近くで始まった日、区切りから離れる向きに15時まで持つ（損切り0.5％）",
     "past": _p_day("NR8F-A3"), "real": "NR8F-A3",
     "fwd": ("nikkei-nr8-forward.json", "A3", "200回で判定")},   # デモは 2026-12-17 に外した（オーナー）
    {"id": "NR8F-A4", "market": N, "name": "12時30分に前の日より1％以上動いていたら、その向きに入る（利確・損切り0.25％）",
     "past": _p_detail("nikkei-entry-search4.json", "detail", "ZC21010o"), "real": "NR8F-A4",
     "fwd": ("nikkei-nr8-forward.json", "A4", "200回で判定")},
    {"id": "NR8F-A5", "market": N, "name": "1,000円の区切りを越えたら、その向きに入る（利確1％・損切り0.5％）",
     "past": _p_detail("nikkei-entry-search4.json", "detail", "RC1000o"), "real": "NR8F-A5",
     "fwd": ("nikkei-nr8-forward.json", "A5", "200回で判定")},
    {"id": "NR9F-A1", "market": N, "name": "月曜の14時59分に買い、火曜の朝9時に売る",
     "past": _p_night("NR9F-A1"), "real": "NR9F-A1", "fwd": ("nikkei-nr9-forward.json", "A1", "200回で判定"),
     "note": "上の「月曜の夕方に買い」とほとんど同じ取引（時刻だけちがう）"},
    {"id": "NR9F-A2", "market": N, "name": "朝の窓が0.5％より大きい日、14時59分に窓と逆向きに入り、次の朝9時に出る",
     "past": _p_night("NR9F-A2"), "real": "NR9F-A2", "fwd": ("nikkei-nr9-forward.json", "A2", "200回で判定")},
    {"id": "NR9F-A3", "market": N, "name": "毎日、14時59分に朝の窓と逆向きに入り、次の朝9時に出る",
     "past": _p_night("NR9F-A3"), "real": "NR9F-A3", "fwd": ("nikkei-nr9-forward.json", "A3", "200回で判定")},
    {"id": "NR9F-A4", "market": N, "name": "昼間に0.5％より下げた日、14時59分に買い、次の朝10時に売る",
     "past": _p_night("NR9F-A4"), "real": "NR9F-A4", "fwd": ("nikkei-nr9-forward.json", "A4", "200回で判定")},
    {"id": "NR9F-A5", "market": N, "name": "昼間に1％より動いた日、14時59分に逆向きに入り、次の朝10時に出る",
     "past": _p_night("NR9F-A5"), "real": "NR9F-A5", "fwd": ("nikkei-nr9-forward.json", "A5", "200回で判定")},
    {"id": "NR10F-Q3", "market": N, "name": "月・火・水の夕方に買い、次の朝8時45分に売る", "past": _p_night("NR10F-Q3"), "recount": "NR10-Q1",
     "real": "NR10F-Q3", "fwd": ("nikkei-nr10-forward.json", "Q3", "2029-12-14 に判定"), "note": "「平日の夕方に買い」から木曜を外した形"},
    {"id": "NR10F-Q4", "market": N, "name": "月・火・水の夕方は買い、木曜の夕方だけ売り、次の朝に出る", "past": _p_night("NR10F-Q4"),
     "recount": "NR10-Q1", "real": "NR10F-Q4", "fwd": ("nikkei-nr10-forward.json", "Q4", "2029-12-14 に判定"), "note": "「平日の夕方に買い」の木曜を逆にした形"},
    {"id": "R12-5", "market": "米国株価指数", "name": "その月にS&P500が米国債より勝っていたら月末の4日前に売り、負けていたら買い、月の最後の日に出る（5％の損切り付き）",
     "line": True, "past": _p_ndx("R12-5"), "recount": "R12-Q1", "fwd": ("rebalance-stop-forward.json", "Q1S", "36回で判定"),   # 🆕 2026-12-19 R12S（番付の R12〔損切りなし〕を置き換え）
     "note": "論文の期間とほぼ重なる測り直し。効いたのは買いの月だけ（売りの月はほぼ0）で、いつも買うだけでも近い数字。2018年からは小さい。前に決めた線と数え直しの印は、損切りを付ける前の形のもの"},
    # 🆕 2026-12-19 オーナー「今回の検証もエッジ番付に登録」＝昼だけ（NYO）と夜だけ（NYN）。0以下のものは下の「外れたもの」に自動で入る
    {"id": "NYN-A", "market": "米国株価指数", "name": "ナスダック100をニューヨークの引けで買い、次の取引日の寄りで売る（すべての晩・3％の損切り付き）", "line": True,
     "past": _p_ndx("NYN-A"), "recount": "NYN-A", "real": "NYN-A", "fwd": ("nasdaq-night-forward.json", "A", "750回で判定"), "demo_when": "ndxnight",   # 🆕 2026-12-19 NYNF2（損切り付きで登録し直し）
     "note": "1999年からの数字は損切りなし（日足では夜の途中の値が分からない）。2025年からの実際の値段のテストは3％の損切り付きで、478晩のうち6晩が損切りになり、平均は損切りなしと同じだった。登録する前に、費用を引かない平均を見ていた形。同じ期間は、ずっと持つだけのほうが増え方が大きい。2021年からは増え方が小さく、2022年は大きく減った"},
    {"id": "NYN-B", "market": "米国株価指数", "name": "ナスダック100をニューヨークの引けで買い、次の日の寄りで売る（週末と祝日の前は持たない）",
     "past": _p_ndx("NYN-B"), "real": "NYN-B"},
    {"id": "NYO", "market": "米国株価指数", "name": "ナスダック100をニューヨークの寄りで買い、引けで売る（損切りなし。0.3〜3％の損切り7段階を付けても同じ）",
     "past": _p_ndx("NYO"), "real": "NYO"},
    # 🆕 2026-12-24 NOA1＝日中の値動きが普段のぶれを越えたら乗る（ナスダックだけ ✅・日経は ✕ で検証済みリスト）。1件＝売り買いのあった1日
    {"id": "NOA1", "market": "米国株価指数", "name": "ナスダック100の日中の動きが、その時刻の普段のぶれを越えたら同じ向きに入り、ニューヨークの引けで閉じる（夜は持たない・30分ごとに判断・2％の損切り付き）",
     "line": True, "line_t": 1.96, "past": _p_ndx("NOA1"), "real": "NOA1",
     "note": "過去の数字は2022年6月からだけ。ほかの人の数え直しでは、それより前の2010〜2017年にマイナスだった市場もある。論文が出たあとの2024年6月からと、2025年からの実際の値段では、偶然と区別できない。同じ決まりを日経平均に当てるとマイナスだった"},
    # 🆕 2026-12-24 YORU＝夜の連続検証58本のうち ✅ で、1990年からもプラスの3本（1990年からマイナスの1本と、2023年から大きくマイナスの1本は検証済みリスト）
    {"id": "YORU7-A", "market": "米国株価指数", "name": "6つの株価指数で、その日の値幅の下1割で引けた日に買い、次の日の引けで売る（資金を6つに分ける・損切りなし）", "past": _p_ndx("YORU7-A"),
     "note": "同じ引けの値段で買えたとする数え方＝少し甘い。米国と日本の指数はプラス、ヨーロッパの2つはマイナス。2021年からは1年に約1％しか増えていない。一晩に58通り試したうちの1つ"},
    {"id": "YORU5-A", "market": "米国株価指数", "name": "米国の市場が休みになる前の日だけ、S&P500を持つ（1年に約9回・損切りなし）", "past": _p_ndx("YORU5-A"),
     "note": "もうけの多くは1980年代まで。1990年からは1回およそ＋0.07％で、偶然と区別できない。一晩に58通り試したうちの1つ"},
    {"id": "YORU4-A", "market": "米国株価指数", "name": "S&P500が先週下げていたら買い、上げていたら売る（1週間ごとに入れ替え・損切りなし）", "past": _p_ndx("YORU4-A"),
     "note": "いちばん大きい落ち込みは資金の約9割。売る側は合計でマイナスで、2023年からは1年に約2％しか増えていない。このままでは使えない。一晩に58通り試したうちの1つ"},
    # 🆕 2026-12-19 LN2＝ロンドンと米国の向き×入る時刻の総当たり。2019〜2022年で選び、過去の数字は確かめた 2023年からだけ
    {"id": "LN3-3", "market": N, "name": "ロンドンが下げ、米国が上げている日に、ロンドンの引け（日本の深夜）で買い、次の日の朝8時45分に売る（3％の損切り付き）",
     "past": _p_ndx("LN3-3"), "real": "LN3-3", "fwd": ("london-us-forward.json", "U", "150回で判定"), "demo_when": "londown",   # 🆕 2026-12-19 LN3F（番付の LN2-1〔損切りなし〕を置き換え）
     "note": "288通りから選んだ5つの1つに、損切りを付けた形。過去の数字は2023年からだけ。毎日同じように買うだけでもプラスなので、組を見る分の上乗せは約半分。損切りなしより少し減るが、いちばん悪い1回は小さくなる"},
    {"id": "LN5-3", "market": N, "name": "ロンドンが上げ、米国が下げている日に、ニューヨークの14時に売り、次の朝9時に買い戻す（3％の損切り付き）",
     "past": _p_ndx("LN5-3"), "real": "LN5-3", "fwd": ("london-only-forward.json", "S", "150回で判定"), "demo_when": "lonup",   # 🆕 2026-12-19 LN5F（番付の LN2-5〔損切りなし〕を置き換え）
     "note": "288通りから選んだ5つの1つ。過去の数字は、選ぶのに使っていない2023年からだけ。もうけは2026年に集まっていて、2023〜2025年はほぼ0。3％の損切りには2023年から一度も当たっていない"},
    {"id": "LN4-3", "market": N, "name": "ロンドンも米国も下げている日に、ニューヨークの引けの前で買い、次の日の朝8時45分に売る（3％の損切り付き）",
     "past": _p_ndx("LN4-3"), "real": "LN4-3", "fwd": ("both-down-forward.json", "D", "300回で判定"), "demo_when": "bothdown",   # 🆕 2026-12-19 LN4F（番付の LN4-A〔損切りなし〕を置き換え）
     "note": "2019〜2022年だけで選んだ形に、損切りを付けた形。過去の数字は2023年からだけ。急落の途中に買うことがあり、3％の損切りでも値が飛んで5.9％負けた日がある（2020年3月）。2022年と2025年はマイナス"},
]
# 🆕 2026-12-18 あとから「✅ プラスを確認」で自動で入る行のうち、前向きを登録したもの（行の ④ に前向きの回数を出す）
PLUS_FWD = {"NR13-NR13-5": ("nikkei-oc-forward.json", "A", "50回か3年で判定")}
# 前向きで数えているが番付に載せないもの（過去の費用後がプラスと言えない、または過去の数字が無い）
NOT_LISTED = {
    ("bond-month-forward.json", "M"): "過去は偶然と区別できない（BF1 の Q1 は △・この銘柄は読むだけだった）",   # 🆕 2026-12-23 BF1F 月末の米国債の前向き
    ("sw2-forward.json", "*"): "過去の数字で費用後プラスと言えない（最適を選んだ設定・偽薬のほうがプラスの区画が多かった＝SW2）",
    ("yori-forward.json", "F5"): "過去の数字で費用後プラスと言えない",
    ("gap-forward.json", "B"): "過去の数字では、実際の売り買いの差を引くとプラスと言えない",
    ("intraday-disclosure-forward.json", "U"): "過去の数字が無い（前向きだけ）",
    ("intraday-disclosure-forward.json", "D"): "過去の数字が無い（前向きだけ）",
    ("calendar-forward.json", "Q3S"): "番付の R3-Q3（月末月初）の中の決まり（夏は枚数を減らす）を確かめる腕＝別のもうけではない",
    ("oj6-forward.json", "*"): "過去の数字で費用後プラスと言えない",
    ("wb-forward.json", "L"): "過去の数字は結果を見たあとで拾った形＝数えない（前向きだけ）",
    ("weekly-reversal-forward.json", "F1"): "買わない目印＝お金を増やす候補ではない（growth_yardstick.MARKS で0円扱い）",
    ("nikkei-oc-forward.json", "A"): "番付には NR13 の ✅ の行（NR13-NR13-5）として載る＝前向きの回数はその行の ④ に出る（PLUS_FWD）",   # 🆕 2026-12-17 NR13F
}
# 🆕 2026-12-18 オーナー「残りの八本も表示してください」＝番付に入らない前向き（目印・過去でプラスと言えない・過去の数字が無い）も、
# 終了していなければ「👀 番付に入らない検証中」の表に出す（途中の平均は出さない＝回数だけ）。名前はやさしい日本語に直したもの
WATCH_NAMES = {
    ("bond-month-forward.json", "M"): "月の最後の5取引日だけ、米国債（7〜10年）を買って持つ",   # 🆕 2026-12-23 BF1F 月末の米国債の前向き
    ("highs-trap-forward.json", "B"): "1％以上高く寄って高値を更新した株は、寄りから9時30分まで、ほかの株より弱いか",
    ("highs-trap-forward.json", "A"): "1％以上高く寄って高値を更新した株（よく売買される約400銘柄）は、寄りから9時30分まで弱いか",
    ("highs-shape-forward.json", "F1"): "急に上げて付けた上場来高値は、そのあと大きく下げる「罠」になりやすいか（罠の割合）",
    ("highs-shape-forward.json", "F2"): "急に上げて付けた上場来高値は、そのあと大きく下げる「罠」になりやすいか（下げの深さ）",
    ("gap-forward.json", "A"): "1％以上高く寄った株は、9時30分までに値を戻されやすいか",
    ("weekly-reversal-forward.json", "F1"): "同じ業種の中でその週にいちばん上げた株は、次の1週間ほかの株より弱いか",
    ("yori-forward.json", "F5"): "前の日に出来高が急に増えた株を寄りで買い、9時30分に売る",
    ("gap-forward.json", "B"): "大きく安く寄った株（3％以上安い）を寄りで買い、9時30分に売る",
    ("intraday-disclosure-forward.json", "U"): "取引時間中に出た上方修正を5分あとに買い、引けで売る",
    ("intraday-disclosure-forward.json", "D"): "取引時間中に出た下方修正を5分あとに売り、引けで買い戻す",
    ("calendar-forward.json", "Q3S"): "日本の早い月末月初の買いで、夏（7・8・9月）はほかの月より弱いか（夏は枚数を減らす決まり）",
}
WATCH_GROUP_MIN = 5     # 🆕 2026-12-18 1つの記録の腕がこれより多ければ、表では1行にまとめる（SW2F の95区画）
# 腕ごとに記録の goal・fwd_start と違うもの（Q3S は R3F に後から足した腕＝夏18回で判定・数えるのは 12-18 の登録の次の日から）
WATCH_OVERRIDE = {("calendar-forward.json", "Q3S"): {"goal": "夏18回で判定", "since": "2026-12-18"}}
WATCH_WHY = {"mark": "売り買いをしない目印（入らないほうがいい場面かを確かめる）＝もうけで比べられない",
             "minus": "過去のデータでは、費用を引くとプラスと言えなかった",
             "weak": "過去のデータではプラスだったが、偶然と区別できなかった",
             "none": "過去のデータが無く、登録した日より後の記録だけで確かめている",
             "rule": "番付にある方法の中の決まり（いつ枚数を減らすか）を確かめている＝それだけでもうけは出ない"}


def watch_rows(root=ROOT):
    """番付（rows）に入らないが、終了していない前向きの腕 → [{"file","arm","name","kind","why","n","goal","since"}]"""
    import glob
    shown = {(c["fwd"][0], c["fwd"][1]) for c in CANDIDATES if c.get("fwd")} | {(f, a) for f, a, _g in PLUS_FWD.values()}
    out = []
    for path in sorted(glob.glob(os.path.join(root, "*-forward.json"))):
        f = os.path.basename(path)
        d = _load(f, root)
        arms = [(a, t, d.get("kind") == "marker" or f in G.MARKS, d.get("verdicts")) for a, t in (d.get("titles") or {}).items()]
        arms += [(a, t, True, d.get("marker_verdicts")) for a, t in (d.get("marker_titles") or {}).items()]
        for arm, title, mark, vd in arms:
            if (f, arm) in shown or (vd or {}).get(arm) or V.retired(f, arm) or V.closed(f, arm):
                continue
            why = NOT_LISTED.get((f, arm)) or NOT_LISTED.get((f, "*")) or ""
            kind = ("mark" if mark or "目印" in why else "none" if "過去の数字が無い" in why
                    else "rule" if "中の決まり" in why else "weak" if "偶然と区別できない" in why else "minus")
            n = V._count(d, arm)
            goal = d.get("goal")
            ov = WATCH_OVERRIDE.get((f, arm), {})
            out.append({"file": f, "arm": arm, "name": WATCH_NAMES.get((f, arm)) or G.EXTRA.get((f, arm)) or title, "kind": kind,
                        "why": WATCH_WHY[kind], "n": n if isinstance(n, int) else 0,
                        "goal": ov.get("goal") or (f"{goal}回で判定" if isinstance(goal, int) else str(goal or "")),
                        "since": ov.get("since") or str(d.get("fwd_start") or d.get("registered") or G.START.get(f) or "")[:10]})
    out.sort(key=lambda r: ({"weak": 0, "none": 0, "rule": 1, "minus": 2, "mark": 3}[r["kind"]], r["since"], r["file"], r["arm"]))
    return out


# 🛡 買う・売るではなく「入らないほうがいい場面」で残ったもの（数字は終わった記録＝もう変わらない。出どころは RESEARCH_LABS.md の各行）
GUARDS = [
    ("前の日に5％以上上げ、今朝もその株だけ1％以上高く寄った日本株", "寄りのあと、その日のうちに下げることが多かった", "2006年からの3つの時代とも、ほかの朝より弱い（差の平均 −0.5〜−0.9％）"),
    ("前の日の売買代金が、いつもの5倍以上になった日本株", "寄りのあと、その日のうちに下げることが多かった", "2006年からの3つの時代とも、ほかの朝より弱い（差の平均 −0.3〜−0.5％）"),
    ("その週に、同じ業種の中でいちばん上げた日本株", "次の1週間は、ほかの株より弱かった", "1,215週の平均で 0.25％弱い"),
    ("急に上げて付けた、上場来高値", "そのあと大きく下げる「罠」になる割合が高かった", "3つの時代とも罠の割合が約2倍（41〜50％と24〜25％）"),
]


def _forward(c, root):
    """④ の状態 → (印, 言葉)。印＝pass／run／pause／none／stop。途中の平均は出さない"""
    if not c.get("fwd"):
        return "none", "まだ始めていない"
    f, cid, goal = c["fwd"]
    r = V.retired(f, cid)
    if r:
        swap = "入れ替え" in (r.get("lead") or "")
        return ("pause", "研究の入れ替えで止めた") if swap else ("stop", "見込みなしで止めた")
    d = _load(f, root)
    v = (d.get("verdicts") or {}).get(cid)
    if v:
        return ("pass", "前向きでもプラス") if v.get("status") == "plus" else ("stop", "前向きでストップ")
    n = V._count(d, cid)
    n = n if isinstance(n, int) else 0
    u = "か月" if c.get("ci") else "回"
    return "run", f"{n}{u}（{goal}）" if goal else f"{n}{u}"


def _money(c, p, real, ci, root):
    """100万円の物差し（growth_yardstick.py）→ {"money"(過去＋前向き),"money_real"(実際の値段),"month"(比べる数字),"no_money","worst"(悪かった年)}"""
    fw = G.forward_part(c["fwd"][0], c["fwd"][1], root, after=(p or {}).get("hi"), fee=(p or {}).get("fee_fw", (p or {}).get("fee"))) if c.get("fwd") else None
    if ci:
        past = G.part_mean(ci["months"], ci["sum_pct"] / ci["months"], None, None, mo=ci["months"])
        x = ci["real"]
        rm = G.combine([G.part_mean(x["months"], x["sum_pct"] / x["months"], None, None, mo=x["months"])])
    else:
        past = None if c.get("no_money") or not p.get("lo") else G.part_mean(p["n"], p["mean"], p["lo"], p["hi"], mo=p.get("mo"))
        rm = None if c.get("real_mix") else G.real_money(real)
    m = G.combine([past, fw]) if past else None
    ys = {y: (1, v) for y, v in (ci.get("years") or {}).items()} if ci else (p.get("years") or {})
    return {"money": m, "money_real": rm, "month": G.compare(m, rm) if m else None, "no_money": c.get("no_money") or "", "worst": _worst(ys), "early": _early(p)}


EARLY = "2024"      # 実際の値段のテスト（2025年から）より前


def _early(p):
    """日経225を時刻で売買する手法だけ：2024年までの (言葉, 1か月平均〔円〕)。利益が 2025年からに偏っているかが見えるように（追記④⑤）"""
    if not p or p.get("fee") is None:
        return None
    end = min(f"{EARLY}-12-31", (p.get("segs") or [[0, "9"]])[0][1])
    yen = sum(n * m for y, (n, m) in p["years"].items() if y <= end[:4]) * G.PER_UNIT / G.months(p["lo"], end)
    return ("2024年までだけなら" if end[:4] == EARLY else f"{p['lo'][:4]}〜{end[:4]}年だけなら"), yen


def _worst(years):
    """年ごとの（回数, 1回の平均）→ (いちばん悪かった年, その1年の合計〔円・100万円の物差し〕, 何年分か)。年の記録が1年分しか無ければ None"""
    xs = [(min(n, 12 * G.MAX_PER_MONTH) * m * G.PER_UNIT, y) for y, (n, m) in years.items() if n and m is not None]
    return (min(xs)[1], min(xs)[0], len(xs)) if len(xs) >= 2 else None


def _recount(name, root):
    return bool(name) and (_load("recheck/records.json", root).get(name) or {}).get("agreement") == 1.0


def _real_why(x):
    """実際の値段でマイナスだったときの、番付から外した理由"""
    return f"実際の値段で数えると費用後マイナス（{x['n']}回・1回 {_per(x)}）"


def _per(x):
    """実際の値段のテストの1回の平均を、その行の単位で"""
    return f"損切り幅の{x['mean']:+.3f}倍" if x.get("unit") == "R" else f"{x['mean']:+.3f}％" if x.get("unit") == "％" else f"{x['mean']:+.1f}円"


def _method_rows(root, local):
    """毎日の新しい方法のうち前向きで採点中のもの（過去の2つの期間の線を越えて登録されたもの）"""
    out = []
    by = {x.get("id"): x.get("by_year") or {} for b in (_load("method-lab.json", root).get("batches") or {}).values()
          for x in b.get("registered") or [] if isinstance(x, dict)}
    for m in _load(V.METHOD_REG, root).get("methods") or []:
        p = (m.get("past") or {}).get("confirm") or {}
        if m.get("status") not in ("tracking", "promoted") or not p.get("n") or (p.get("mean") or 0) <= 0:
            continue
        n = (m.get("forward") or {}).get("n") or 0
        mm, real = G.method_money(m), (local.get("real") or {}).get(m["id"])
        rm = G.real_money(real)
        nm = m["name"].replace("」かつ「", "、さらに").replace("「", "").replace("」", "")
        out.append({"id": m["id"], "market": m.get("universe_ja") or "", "name": f"{nm}（{(m.get('exit_ja') or '').split('（')[0]}）", "unit": "R",
                    "past": {"n": p["n"], "mean": p["mean"], "win": p.get("win"), "t": _t(p["mean"], p.get("lo"), p.get("hi"))},
                    "g1": True, "g2": False, "g3": None if not real else real["mean"] > 0, "real": real,
                    "why": _real_why(real) if real and real["mean"] <= 0 else "",
                    "fwd": ("pass", "前向きでもプラス") if m["status"] == "promoted" else ("run", f"{n}回"),
                    "money": mm, "money_real": rm, "month": G.compare(mm, rm) if mm else None, "no_money": "",
                    "worst": _worst({y: v for y, v in by.get(m["id"], {}).items() if y >= "2018"}),
                    "demo": False, "note": "数千の組み合わせから残ったもの＝過去の数字は良く見えすぎている"})
    return out


def _past_why(p):
    if p.get("fee") is None:
        return "過去の平均が費用後マイナス"
    return f"実際の費用（1回 約{p['fee']:.0f}円）で{p['lo'][:4]}年から数え直すと費用後マイナス（{p['n']:,}回・1回 {p['mean']:+.3f}％）"


def model(root=ROOT):
    local = _load(LOCAL, root); dw = _load("demo-watch.json", root) or {}
    running = {x["method"] for x in dw.get("trades", []) + [d for d in dw.get("days", []) if not d["text"].startswith("見送り：年末の休み")]}
    rows, out = [], []
    for c in CANDIDATES:
        r = {"id": c["id"], "market": c["market"], "name": c["name"], "unit": "％", "g1": bool(c.get("line")), "demo": bool(c.get("demo")) or c.get("demo_when") in running,
             "note": c.get("note", ""), "g2": _recount(c.get("recount"), root), "ci": None}
        if c.get("ci"):
            ci = local.get("CI")
            if not ci:
                continue
            r.update(past=None, ci=ci, g3=ci["real"]["total_pct"] > 0, real=None)
        else:
            p = c["past"](root)
            if not p:
                continue
            real = (local.get("real") or {}).get(c.get("real")) if c.get("real") else None
            r.update(past=p, real=real, g3=None if not real else real["mean"] > 0)
            if p.get("fee") is not None:                   # 追記④⑤：線を越えた印は、数え直した数字でも片側 p < 0.05（NR6 は登録のときの 0.01）のときだけ
                r["g1"] = r["g1"] and p["t"] >= c.get("line_t", LINE_T)
        r["fwd"] = _forward(c, root)
        r.update(_money(c, r["past"], r["real"], r["ci"], root))
        why = (_past_why(r["past"]) if r["past"] and r["past"]["mean"] <= 0 else
               _real_why(r["real"]) if r["g3"] is False and r["real"] else
               r["fwd"][1] if r["fwd"][0] == "stop" else "")
        (out if why else rows).append(dict(r, why=why))
    for r in _method_rows(root, local):
        (out if r["why"] else rows).append(r)
    # あとから「✅ プラスを確認」になった研究（上の表に名前が無いもの）も自動で入れる
    known = {c.get("plus") for c in CANDIDATES}
    arms = {(c["fwd"][0], c["fwd"][1]) for c in CANDIDATES if c.get("fwd")}
    cwd = os.getcwd()
    try:
        os.chdir(root)
        plus = V.collect()[1]
    finally:
        os.chdir(cwd)
    for x in plus:
        lab = V._label(x)
        if lab in known or (x.get("file"), x["id"]) in arms:
            continue
        v = x["v"]
        fw = PLUS_FWD.get(lab)
        rows.append({"id": lab, "market": "", "name": x["title"], "unit": "R" if x.get("unit") == "R" else "％", "g1": True,
                     "g2": _recount(lab, root), "g3": None, "real": None, "ci": None, "demo": False, "note": "", "why": "",
                     "money": None, "money_real": None, "month": None, "no_money": "期間の記録をまだ足していない", "worst": None,
                     "past": {"n": v["n"], "mean": v["mean"] * (1 if x.get("unit") == "R" else 100), "win": None,
                              "t": v.get("t") or _t(v["mean"], v.get("lo"), v.get("hi"))},
                     "fwd": _forward({"fwd": fw}, root) if fw else ("none", "まだ始めていない")})
    for r in rows:
        r["gates"] = int(r["g1"]) + int(r["g2"]) + int(bool(r["g3"]))
        r["rank"] = "幕内" if r["fwd"][0] == "pass" and r["gates"] >= 2 else "十両" if r["gates"] >= 2 else "幕下"
    # 🆕 2026-12-16 並べる順＝100万円からの1か月平均（比べる数字）の多い順。計算できないものは最後。位は関門の数のまま
    rows.sort(key=lambda r: (r["month"] is None, -(r["month"] or 0), -((r["past"] or {}).get("t") or 0)))
    return {"rows": rows, "out": out}


# ── 表示 ──
_e = lambda s: html.escape(str(s), quote=True)  # noqa: E731


def _past_txt(r):
    """1回あたりの平均（％か、損切り幅の何倍か）"""
    if r.get("ci"):
        c = r["ci"]
        return f"1年あたり {c['cagr']:+.1f}％<br><small>いちばん深い落ち込み {c['dd']:.0f}％</small>"
    p = r["past"]
    win = f"勝率 {p['win'] * 100:.0f}％" if p.get("win") is not None else ""
    t = f"t値 {p['t']:.1f}" if p.get("t") is not None else ""
    x = f"{p['mean']:+.2f}％" if r["unit"] == "％" else f"損切り幅の{p['mean']:+.2f}倍"
    return f"1回 {x}<br><small>{'<br>'.join(x for x in (win, t) if x)}</small>"


def _final_txt(r):
    """100万円→いくら（期間・回数・いちばん悪かった年）"""
    m = r.get("money")
    if not m:
        return f'<span style="opacity:.65">計算できない<br><small>{_e(r.get("no_money") or "記録が足りない")}</small></span>'
    w = r.get("worst")
    worst = (f"いちばん悪かった{w[0]}年は {G.yen(w[1])}" + (f"（{w[2]}年分だけ）" if w[2] < 4 else "") if w
             else "年ごとの記録なし（悪い年が無かったという意味ではありません）")
    cnt = f"{m['n']:,}か月持った" if r.get("ci") else f"{m['n']:,}回"
    x = r.get("money_real")
    # 🔁 2026-12-18 見やすく（オーナー「エッジ番付の方も見やすく整理」）＝期間と回数は金額の横に小さく・1行に1つの数字
    real = f"<br>実際の値段で <strong>{G.man(x['final'])}</strong> <small>{G.span(x['months'])}</small>" if x else ""
    return (f"{'過去の記録で ' if x else ''}<strong>{G.man(m['final'])}</strong> <small>{G.span(m['months'])}・{cnt}</small>{real}"
            f'<br><small style="opacity:.75">{worst}</small>')


def _month_txt(r):
    """1か月平均（比べる数字＝過去と実際の値段の少ないほう）"""
    if r["month"] is None:
        return "—"
    s = f'<strong style="font-size:1.05rem">{G.yen(r["month"])}</strong>'
    if (r["past"] or {}).get("same"):                  # 金額のすぐ横に置く（スマホでも見える・意味は「📖 表の読み方」）
        s += (' <span title="たくさん試して良かったものを選んだ、その同じ期間の数字" style="display:inline-block;background:rgba(210,153,34,.22);'
              'border-radius:6px;padding:0 6px;font-size:.74rem">⚠️ 良く見えすぎ</span>')
    if r["money_real"]:
        s += f"<br><small>過去 {G.yen(r['money']['month'])}／実際の値段 {G.yen(r['money_real']['month'])}</small>"
    if r.get("early") is not None:
        s += f"<br><small>{r['early'][0]} <strong>{G.yen(r['early'][1])}</strong></small>"
    return s


def _gate_txt(r):
    g3 = "◯" if r["g3"] else "まだ"
    return (f"①{'◯' if r['g1'] else '△'} ②{'◯' if r['g2'] else 'まだ'} ③{g3}<br>"
            f"<small>④ {_FWD[r['fwd'][0]]} {_e(r['fwd'][1])}</small>")


_FWD = {"pass": "✅", "run": "👀", "pause": "⏸", "none": "—"}


_RANK = {"幕内": "🏆 幕内", "十両": "🌟 十両", "幕下": "🌱 幕下"}


def _tr(i, r):
    tag = lambda c, t: f'<span style="display:inline-block;background:{c};border-radius:6px;padding:1px 7px;font-size:.76rem">{t}</span>'  # noqa: E731
    demo = " " + tag("rgba(128,138,150,.20)", "🎮 デモで記録中（実際のお金は使っていない）") if r["demo"] else ""
    note = f'<br><span style="font-size:.78rem;opacity:.75">{_e(r["note"])}</span>' if r["note"] else ""
    return (f'<tr><td style="text-align:center">{i}</td>'
            f'<td style="min-width:165px"><strong>{_e(r["name"])}</strong><br><span style="font-size:.78rem;opacity:.65">{_e(r["market"])}・{_e(r["id"])}</span>'
            f'<br>{tag("rgba(84,174,255,.20)", _RANK[r["rank"]])}{demo}{note}</td>'
            f'<td style="min-width:150px">{_month_txt(r)}</td><td style="min-width:190px">{_final_txt(r)}</td>'
            f'<td style="white-space:nowrap">{_gate_txt(r)}</td><td style="white-space:nowrap">{_past_txt(r)}</td></tr>')


def counts(root=ROOT):
    """検証済みリストへ移したものの数（決まりの数・シグナルの条件・毎日の新しい方法・昔の検証）"""
    cwd = os.getcwd()
    try:
        os.chdir(root)
        stop = V.collect()[0]
        return len(stop) + len(V.collect_tracker()) + len(V.collect_methods()) + len(V.OLD_RESULTS)
    finally:
        os.chdir(cwd)


def build_section(root=ROOT, signal_n=None):
    """番付のタブに入れる節（HTML）。組み立てに失敗しても成績ページを止めない。
    signal_n＝下の「📡 サイトのシグナルの条件」の本数（目次に出す・無ければ本数なし）"""
    try:
        m, dead = model(root), counts(root)
    except Exception as e:  # noqa: BLE001 — 成績ページは4時間ごとの本番出力
        print(f"  ⚠️ 自動化の候補くらべを作れませんでした: {e}")
        return ""
    rows = m["rows"]
    if not rows:
        return ""
    head = ("<tr><th></th><th>調べた形<br><small>こう売買したと仮定した計算</small></th><th>1か月平均（過去の計算）<br><small>元手100万円・合計÷月の数</small></th>"
            "<th>100万円がいくらになった計算か<br><small>増えたぶんは次に回さない</small></th><th>どこまで確かめたか<br><small>①〜④</small></th>"
            "<th>1回あたり<br><small>費用を引いた平均</small></th></tr>")
    body = f'<div class="scroll-x"><table>{head}{"".join(_tr(i, r) for i, r in enumerate(rows, 1))}</table></div>'
    num = {k: sum(r["rank"] == k for r in rows) for k in _RANK}
    loc = _load(LOCAL, root)
    fees = sorted([(loc.get("night") or {}).get("cost") or 0, *((loc.get("day") or {}).get("cost") or {}).values()])
    fee = f"{fees[0]:.0f}〜{fees[-1]:.0f}"
    top = rows[:5]
    picked = sum(bool((r["past"] or {}).get("same")) for r in top)
    warn = (f'<p style="font-size:.88rem;margin:0 0 8px"><strong>⚠️ 上から{len(top)}本のうち{picked}本は、たくさん試した中から良いものを選んだ、その同じ期間の数字です。</strong>'
            f"実力より良く見えています。前向き（④）を通ったものは、{'まだ0本です' if not num['幕内'] else str(num['幕内']) + '本です'}。</p>") if picked else ""
    outs = "".join(f'<li>{_e(r["name"])} … {_e(r["why"])}</li>' for r in m["out"])
    outs = (f'<details style="font-size:.86rem;margin:14px 0 4px"><summary style="cursor:pointer"><strong>番付から外れたもの（{len(m["out"])}本）</strong>'
            '（費用を引くとマイナスだったもの・関門で落ちたもの）</summary>'
            f'<ul style="font-size:.84rem;margin:6px 0 8px;padding-left:1.3em">{outs}</ul></details>') if outs else ""
    guards = "".join(f"<tr><td><strong>{_e(a)}</strong></td><td>{_e(b)}</td><td>{_e(c)}</td></tr>" for a, b, c in GUARDS)
    try:
        wr = watch_rows(root)
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠️ 番付に入らない検証中を作れませんでした: {e}")
        wr = []
    one = lambda r: (f'<tr><td><strong>{_e(r["name"])}</strong></td><td>{_e(r["why"])}</td>'  # noqa: E731
                     f'<td>{r["n"]:,}回{"（" + _e(r["goal"]) + "）" if r["goal"] else ""}</td><td>{_e(r["since"])}</td></tr>')
    # 🔁 2026-12-18 見やすく：同じ記録の腕が多いもの（SW2F の95区画）は1行にまとめ、名前は開くと見える一覧に（回数の合計だけ・途中の平均は出さない）
    by = {}
    for r in wr:
        by.setdefault(r["file"], []).append(r)
    big = {f for f, xs in by.items() if len(xs) > WATCH_GROUP_MIN}
    names = {src: name for src, name, _sec in V.SOURCES}
    watch, done = "", set()
    for r in wr:
        if r["file"] not in big:
            watch += one(r)
            continue
        if r["file"] in done:
            continue
        done.add(r["file"])
        xs = by[r["file"]]
        lis = "".join(f"<li>{_e(x['name'])}（{x['n']:,}回）</li>" for x in xs)
        goal = "・".join(sorted({x["goal"] for x in xs if x["goal"]}))
        watch += (f'<tr><td><strong>{_e(names.get(r["file"]) or r["file"])}</strong>'
                  f'<details style="font-size:.8rem;margin-top:4px"><summary style="cursor:pointer">{len(xs)}区画の名前を見る</summary>'
                  f'<ul style="margin:4px 0 0;padding-left:1.2em">{lis}</ul></details></td>'
                  f'<td>{_e(r["why"])}</td><td>{len(xs)}区画で合わせて {sum(x["n"] for x in xs):,}回{"（区画ごとに" + _e(goal) + "）" if goal else ""}</td>'
                  f'<td>{_e(min(x["since"] for x in xs))}</td></tr>')
    n_watch = len(wr) - sum(len(by[f]) for f in big) + len(big)      # 目次と見出しの本数（まとめた記録は1本）
    watch = (f'<h4 id="auto-watching" style="margin:22px 0 4px">👀 番付に入らない検証中（{n_watch}本）</h4>'
             '<p style="font-size:.84rem;opacity:.75;margin:0 0 8px">まだ終わっていない前向きの検証のうち、上の番付の決まり（過去のデータで費用を引いてもプラス）に当てはまらないものです。'
             '登録した日より後の記録で数え続けています。途中の平均は出さず、回数だけを出します。判定が出たら、プラスなら番付へ、そうでなければ検証済みリストへ移ります。</p>'
             f'<div class="scroll-x"><table><tr><th>調べている形</th><th>番付に入らない理由</th><th>数えた回数</th><th>始めた日</th></tr>{watch}</table></div>') if wr else ""
    chip = lambda href, t: (f'<a href="{href}" style="display:inline-block;margin:0 6px 6px 0;padding:4px 12px;border:1px solid #54aeff66;'  # noqa: E731
                            f'border-radius:16px;font-size:.86rem">{t}</a>')
    toc = ('<nav id="banzuke-toc" style="margin:4px 0 14px">'
           + chip("#auto-candidates", f"🤖 自動化の候補くらべ {len(rows)}本")
           + (chip("#auto-watching", f"👀 番付に入らない検証中 {n_watch}本") if wr else "")
           + chip("#auto-guards", f"🛡 過去に弱かった場面 {len(GUARDS)}つ")
           + chip("#signal-banzuke", "📡 サイトのシグナルの条件" + (f" {signal_n}本" if signal_n is not None else ""))
           + "</nav>")
    return f"""
  {toc}
  <h3 id="auto-candidates" style="margin-top:8px">🤖 自動化の候補くらべ（運営者の研究用・{len(rows)}本）</h3>
  <div style="background:rgba(84,174,255,.14);border:1px solid #54aeff66;border-radius:8px;padding:14px 16px;font-size:.9rem;margin-bottom:12px">
    これまでに検証したものの中から、<strong>過去のデータで費用を引いた平均がプラスだったものだけ</strong>を並べています。
    プラスと言えなかったもの・途中で止めたもの（{dead:,}本）は、検証済みリストに移しました。運営者が自分の研究のために付けている記録です。<strong>上にあるものほど、すすめるという意味ではありません</strong>。
    並べる順は1か月平均の多い順で、<strong>良さの順でも、おすすめの順でもありません</strong>。位は 🏆幕内 {num['幕内']}本・🌟十両 {num['十両']}本・🌱幕下 {num['幕下']}本。
    <details style="margin:10px 0 0"><summary style="cursor:pointer"><strong>📖 表の読み方</strong>（1か月平均・100万円の計算・費用・⚠️良く見えすぎ・①〜④・位・t値）</summary>
    <p style="margin:10px 0 0"><strong>並べる順＝1か月平均の多い順</strong>。どの手法も「元手100万円で、過去の記録のとおりに売買していたら」という計算です。元手と1か月の回数の上限はそろえましたが、費用の見込みと1回の危なさは手法ごとにちがいます。<strong>良さの順でも、おすすめの順でもありません</strong>。売買の回数が多い手法ほど、金額は大きくなりやすくなります。</p>
    <ul style="margin:6px 0 0;padding-left:1.3em">
      <li><strong>1か月平均</strong>：期間ぜんぶの損益の合計を、月の数で割ったもの。実際の値段でのテストもある手法は、2つのうち<strong>少ないほう</strong>で比べます</li>
      <li><strong>1回の大きさ</strong>：いつも100万円ぶんを売買（お金は借りない）。「損切り幅の◯倍」で数える手法は、1回の損切りで失う額を1万円にそろえます。1か月に20回まで</li>
      <li>費用（売り買いの差や手数料）は引いたあと、税金は引く前。日経225を決まった時刻に売買する手法は、2019年からの値動きを、本物の値段で測った費用（1回 約{fee}円）で数えています（2026年12月16日に直しました。前は2021年からで、費用は1回1円〜14円の見込みでした）。日経225の月末から月初に持つ形だけは、前の数え方のままです。<strong>途中でどれだけ減ったか（落ち込み）は入っていません</strong></li>
      <li><strong>⚠️「良く見えすぎ」</strong>：たくさん試して良かったものを選んだ、その同じ期間の数字。実力より良く見えています</li>
    </ul>
    <p style="margin:10px 0 0"><strong>どこまで確かめたか</strong>（位は、通った関門の数で決まります。幕内 {num['幕内']}本・十両 {num['十両']}本・幕下 {num['幕下']}本）</p>
    <ul style="margin:6px 0 0;padding-left:1.3em">
      <li><strong>① 過去のデータ</strong>：◯＝先に決めた線を越えた／△＝平均はプラスだが、まだはっきりしない</li>
      <li><strong>② 数え直し</strong>：別の書き方で数え直して、全部の取引が一致した</li>
      <li><strong>③ 実際の値段でのテスト</strong>：本物の値動きと売り買いの差を使った計算でもプラスだった（実際に売買した成績ではありません）。2025年1月からの約2年だけで、ほとんどは形を選んだ期間と重なっています。<strong>「費用で消えなかった」という意味で、新しい証拠ではありません</strong></li>
      <li><strong>④ 前向き</strong>：登録した日より後のデータだけで確かめる。ここが本番の試験です。途中の平均は出しません</li>
      <li><strong>位</strong>：🏆幕内＝④まで通った／🌟十両＝①〜③を2つ以上通った／🌱幕下＝まだ偶然と区別がつかない</li>
    </ul>
    <span style="opacity:.75">「t値」は、平均がばらつきに比べてどれだけ大きいかの数字。2を超えると偶然では出にくくなりますが、
    たくさん試した中から選んだものは、2を超えても偶然のことがよくあります。位は決まりに沿って毎回自動で決まります。</span>
    </details>
    <p style="margin:10px 0 0;font-size:.84rem" data-disclaimer="kinsho-v1">⚠️ 当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。過去のデータの計算で、売買をすすめるものではありません。負けの大きさは、この表だけではわかりません。空売り・先物・CFD は、預けたお金より大きく負けることがあります。買って持つ形は、上げ相場の時期だと良く見えやすくなります。これからの成績を約束するものではありません。投資は自己責任です。実際のお金で売買するときは、その前に必ずデモ口座（お金を使わずに練習できる口座）で試してください。</p>
  </div>
  {warn}
  {body}
  {outs}
  {watch}
  <h4 id="auto-guards" style="margin:22px 0 4px">🛡 過去に弱かった場面（{len(GUARDS)}つ）</h4>
  <p style="font-size:.84rem;opacity:.75;margin:0 0 8px">もうけを狙う形ではなく、その場面のあとの値動きが、ほかより弱かったという過去の記録です。</p>
  <div class="scroll-x"><table><tr><th>場面</th><th>過去にどうなったか</th><th>くわしい数字</th></tr>{guards}</table></div>
  <p style="font-size:.82rem;color:#c2640c;margin:10px 0 26px">⚠️ 過去の数字は、たくさん試した中から良いものを選んだあとの数字なので、これからの成績より良く見えています。
  同じ日経225の似た取引が多く、全部を足してももうけが足し算になるわけではありません。売買のおすすめではなく、研究の記録です。</p>
"""


def render_text(m):
    L = []
    for i, r in enumerate(m["rows"], 1):
        p = r["past"]
        s = f"1か月 {'—' if r['month'] is None else G.yen(r['month'])}・100万円→{G.man(r['money']['final']) if r['money'] else '—'}｜"
        s += (f"1年 {r['ci']['cagr']:+.2f}％・落ち込み {r['ci']['dd']}％" if r.get("ci") else
             f"{p['n']}回・1回 {p['mean']:+.3f}{r['unit']}・確かさ {p['t']:.2f}" if p.get("t") is not None else f"{p['n']}回・1回 {p['mean']:+.3f}{r['unit']}")
        real = f"{_per(r['real'])}（{r['real']['n']}回・{r['real']['t']:.1f}）" if r.get("real") else "◯" if r["g3"] else "まだ"
        L.append(f"{i:2} {r['rank']} 関門{r['gates']} {r['id']:<12} {r['name'][:38]}｜{s}｜数え直し {'◯' if r['g2'] else 'まだ'}｜実際の値段 {real}｜{r['fwd'][1]}{'｜デモ' if r['demo'] else ''}")
    L += [f"-- 外れた {r['id']} {r['name'][:38]}：{r['why']}" for r in m["out"]]
    L += [f"-- 検証中（番付に入らない） {r['file']} {r['arm']} {r['name'][:38]}：{r['why']}・{r['n']}回" for r in watch_rows()]
    return "\n".join(L)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(render_text(model()))
