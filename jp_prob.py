# -*- coding: utf-8 -*-
"""朝のメール用「上がる確率・下がる確率の高い順」（J60）。2026-12-30 オーナー「寄りから上がる確率の高いランキングと9時半から上がる確率の
高いランキング、下がる確率の高いランキングを入れてください」。

3つの確率（どれも**前の日の引けまでに分かること**だけで出す・今朝の気配や 9:30 までの動きは入っていない）:
  U1 寄りから上がる＝9:00 の寄り値より 9:30 の値が高い ／ U2 9時半から上がる＝9:30 の値より大引けが高い ／ D 下がる＝寄り値より大引けが安い
対象＝前の日の売買代金が10億円以上の株。特徴10個を決まった区切りで段に分け、ロジスティック回帰の重みを足して確率にする。

流れ: jp_prob_lab.py（1回だけ・過去で重みを決めて、使っていない期間で答え合わせ）→ jp-prob-model.json（重みと答え合わせの数字）
      → build_jp_highs.py（夕方の日足に相乗り）が compute() → jp-highs.json の "prob" → 朝のメールが section()

⚠️ 決まりは PILLAR_PREREG.md「J60」。区切り・対象・重みをあとから変えない（変えるなら新しい登録から）。標準ライブラリだけ。
⚠️ 銘柄名を出すのは自分用のメールだけ（サイトを作る側から呼ばない）。答え合わせの数字を必ず一緒に出す＝確率だけを独り歩きさせない。
"""
import datetime as dt
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "jp-prob-model.json")
MIN_TV = 10.0            # 前の日の売買代金（億円）
NEED = 61                # 要る日足の本数
SHOW_TOP = 10
# 特徴の名前 → 段の区切り（値が区切り以上なら次の段）
BINS = {
    "ret1": (-0.05, -0.02, -0.005, 0.005, 0.02, 0.05),       # 前の日の上げ下げ
    "ret5": (-0.10, -0.04, -0.01, 0.01, 0.04, 0.10),         # 5営業日の上げ下げ
    "dev25": (-0.10, -0.05, -0.02, 0.02, 0.05, 0.15),        # 25日線からの離れ
    "tvr": (0.6, 0.9, 1.2, 2.0, 5.0),                        # 売買代金 ÷ その前の20営業日の平均
    "pos": (0.2, 0.4, 0.6, 0.8, 0.95),                       # 前の日の値幅の中の終値の位置（1＝高値引け）
    "rng20": (0.015, 0.02, 0.03, 0.045, 0.07),               # 値幅÷終値の20営業日の平均
    "tv": (20, 50, 100, 300),                                # 前の日の売買代金（億円）
    "price": (300, 1000, 3000, 10000),                       # 前の日の終値
    "dist60": (-0.30, -0.20, -0.10, -0.05, -0.01),           # 60営業日の高値からの離れ
    "streak": (-3.5, -1.5, 1.5, 3.5),                        # 続けて上がった日数（下がったらマイナス）
}
KINDS = {
    "U1": ("寄りから上がる確率の高い順", "9:00 の寄り値 → 9:30 に上がっている", "上がった"),
    "U2": ("9時半から上がる確率の高い順", "9:30 の値 → 大引けに上がっている", "上がった"),
    "D": ("下がる確率の高い順", "9:00 の寄り値 → 大引けに下がっている", "下がった"),
}

# メールに出すもの。2026-12-31 オーナー「上がる確率2つは外す」（答え合わせで当たりが全体と変わらない・9時半からは下回った）。
# U1・U2 は研究の記録として KINDS に残す
SHOW = ("D",)


def features(bars):
    """bars＝[(日付, 高, 安, 終, 出来高)]（最後＝前の日）→ 特徴の dict。足りない・壊れているときは None。純関数"""
    if len(bars) < NEED:
        return None
    b = bars[-NEED:]
    h, lo, c = [x[1] for x in b], [x[2] for x in b], [x[3] for x in b]
    if min(lo) <= 0 or min(c) <= 0:
        return None
    pv = [x[3] * (x[4] or 0) for x in b]
    base = sum(pv[-21:-1]) / 20
    if base <= 0:
        return None
    up, dn = 0, 0
    for k in range(len(c) - 1, 0, -1):
        if c[k] > c[k - 1] and not dn:
            up += 1
        elif c[k] < c[k - 1] and not up:
            dn += 1
        else:
            break
    return {"ret1": c[-1] / c[-2] - 1, "ret5": c[-1] / c[-6] - 1, "dev25": c[-1] / (sum(c[-25:]) / 25) - 1,
            "tvr": pv[-1] / base, "pos": (c[-1] - lo[-1]) / (h[-1] - lo[-1]) if h[-1] > lo[-1] else 0.5,
            "rng20": sum((x - y) / z for x, y, z in zip(h[-20:], lo[-20:], c[-20:])) / 20,
            "tv": pv[-1] / 1e8, "price": c[-1], "dist60": c[-1] / max(h[-60:]) - 1, "streak": up - dn}


def bucket(name, v):
    return sum(v >= x for x in BINS[name])


def prob(feat, m):
    """m＝{"b0", "w": {特徴: [段ごとの重み]}} → 確率"""
    z = m["b0"] + sum(m["w"][k][bucket(k, feat[k])] for k in BINS)
    return 1 / (1 + math.exp(-z))


def load_model(path=MODEL):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def compute(daily, stocks, asof, model):
    """→ jp-highs.json の "prob"。model が無ければ {"asof", "error"}。純関数"""
    if not model or not model.get("models"):
        return {"asof": asof, "error": "jp-prob-model.json が無い"}
    fs = {}
    for code, bars in daily.items():
        if bars[-1][3] * (bars[-1][4] or 0) / 1e8 < MIN_TV:
            continue
        f = features(bars)
        if f:
            fs[code] = f
    lists = {}
    for k in SHOW:
        ps = sorted(((prob(f, model["models"][k]), c) for c, f in fs.items()), key=lambda x: (-x[0], x[1]))
        lists[k] = [{"code": c, "name": (stocks.get(c) or {}).get("name", ""), "p": round(p, 4),
                     "ret": round(fs[c]["ret1"], 4), "tv": round(fs[c]["tv"], 1)} for p, c in ps[:SHOW_TOP]]
    return {"asof": asof, "universe": len(fs), "lists": lists,
            "test": {k: model["models"][k].get("test") for k in SHOW}, "period": model.get("test_period")}


def compute_or_error(daily, stocks, asof):
    """build_jp_highs から呼ぶ。失敗しても高値・安値の一覧は止めない"""
    try:
        return compute(daily, stocks, asof, load_model())
    except Exception as e:  # noqa: BLE001
        return {"asof": asof, "error": f"{type(e).__name__}: {str(e)[:120]}"}


def test_lines(k, t, period):
    """答え合わせの数字（重みを決めるのに使っていない期間）。上位10の割合・ぜんぶの割合・費用後の平均"""
    word = KINDS[k][2]
    if not t:
        return ["  ⚠️ 答え合わせの数字が無い＝当てにしない"]
    ok = t["lo"] > 0
    cost = "売って買い戻す" if k == "D" else "買って売る"
    return [f"  答え合わせ（{period[0]}〜{period[1]}・{t['days']}日・重みを決めるのに使っていない期間）："
            f"この上位10は {t['top'] * 100:.1f}％ が{word}／対象の株ぜんぶでは {t['all'] * 100:.1f}％"
            + (f"（計算が言っていた確率は {t['pred'] * 100:.1f}％＝下の確率は高めに出やすい）" if t.get("pred", 0) - t["top"] >= 0.01 else ""),
            ("  ✅ 差は偶然の幅を超えている" if ok else "  ⚠️ 上位10のほうが当たりが少なかった＝この順位を買う理由にしない" if t["diff"] < 0
             else "  ⚠️ 差は偶然と見分けがつかない＝順位は参考まで")
            + f"（差 {t['diff'] * 100:+.1f}ポイント・幅 {t['lo'] * 100:+.1f}〜{t['hi'] * 100:+.1f}）。"
            f"上位10を{cost}と、往復の費用0.1％を引いて1回平均 {t['net'] * 100:+.2f}％"]


def section(pr, markers, today):
    """朝のメールの節（SHOW の順位）。平日でなければ空。一覧が無い・古いときはそう書く。純関数"""
    if today.weekday() >= 5:
        return []
    import jp_markers
    head = "【🇯🇵 日本株：下がる確率の高い順（前の日の引けまでの形から・自分用）】"
    if not pr or pr.get("error") or not pr.get("lists"):
        return [head, f"  ⚠️ 一覧を作れていない（{(pr or {}).get('error') or '夕方の jp-highs が次に回ったときから作る'}）", ""]
    if not jp_markers.fresh(pr, today):
        return [head, f"  ⚠️ 一覧の日付が {pr['asof']}（今朝の前の取引日ではない）＝今朝は使わない", ""]
    same = bool(markers) and markers.get("asof") == pr["asof"]
    flags = {r["code"]: r for r in (markers.get("rows") or [])} if same else {}
    L = [head, f"  {pr['asof']} の引けで計算・売買代金10億円以上の {pr['universe']}銘柄。似た形の株が過去にどれだけ下がったかの割合",
         "  今朝の気配と 9:30 までの動きは入っていない（どれも朝6時に分かることだけで決めた順）。50％に近いほどコイン投げと同じ", ""]
    for k in SHOW:
        title, what, _ = KINDS[k]
        L += [f"【🇯🇵 日本株：{title}（{what}）】", *test_lines(k, (pr.get("test") or {}).get(k), pr.get("period")), ""]
        for i, r in enumerate(pr["lists"][k], 1):
            f = flags.get(r["code"]) or {}
            names = [n for key, n in (("c", "C"), ("b", "B候補")) if f.get(key)]
            L.append(f"     {i}. {r['code']} {r['name']}  確率 {r['p'] * 100:.0f}％・前の日 {r['ret'] * 100:+.1f}%・売買代金 {r['tv']:.1f}億円"
                     + (f" 〔{'・'.join(names)}〕" if names else ""))
        L.append("")
    L += ["  ※ 確率が高い＝もうかる、ではない（平均の行を見る）。空売りの合図ではなく、寄りで買うのを避ける参考", ""]
    return L
