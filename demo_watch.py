# -*- coding: utf-8 -*-
"""観察日誌（guide-nikkei-watch.html）の成績・分析・改善の候補を、記録から書き直す（2026-12-15 オーナー
「観察中の手法の結果と分析と改善もしたいので研究日誌の方で公開して蓄積していってください」）。

  python demo_watch.py            # guide-nikkei-watch.html の目印の間だけを書き直す（何度動かしても同じ）

読むもの:
  demo-watch.json        手元の research/ea/demo_watch_export.py が平日の夕方に送る記録（デモ口座の取引と、毎日の判定）
  demo-watch-notes.json  人か Claude が書く分析と改善の候補（日付つき・消さずに足す）
  nikkei-nr8-forward.json・nikkei-nr9-forward.json  紙の上の記録（NR8F・NR9F）。同じ日に同じ向きで入ったかを並べる
動かすところ＝.github/workflows/demo-watch.yml（記録が届いたとき）。ページは GitHub 側で書き直す＝手元から push しない（SYNC禁忌）。
⚠️ 成績は判定しない（PILLAR_PREREG.md「NR8D」「NR12D」「OBD」）。業者名・口座の番号・注文の番号は書かない。
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
PAGE, DATA, NOTES, PAPER = "guide-nikkei-watch.html", "demo-watch.json", "demo-watch-notes.json", "nikkei-nr8-forward.json"
PAPER9 = "nikkei-nr9-forward.json"
# 月曜の晩＝+106.6点（先物の費用1点）を CFD の費用14点に直した +93.6点。先物のままの数字を並べない（2026-12-15 点検）
# 名前・過去の計算（回数・最小の枚数での1回の平均の円。1点＝10円）・紙の上の記録の腕
METHODS = {
    "gap": ("朝の窓うめ", 255, 452, "A1"),
    "weekend": ("週の最後の日の午後", 299, 75, "A2"),
    "round": ("500円の区切り", 511, 182, "A3"),
    "monday": ("月曜の晩", 253, 936, None),
    # OBD（2026-12-19 登録）の O1・O2・O3。過去の計算＝NR9（費用14円）・火〜木の晩は NR10 の曜日ごとの平均（火 +13.2・水 +12.4・木の買い −39.9点）を CFD の費用14点に直し、木を売りにした回数つきの平均 +8.1点
    "gapnight": ("大きな窓の逆の晩", 603, 527, "A2"),
    "movenight": ("大きく動いた日の逆の晩", 233, 601, "A5"),
    "midweek": ("火曜から木曜の晩", 844, 81, None),
    # OBD 追記③（2026-12-23）の O4〜O7。過去の計算＝業者の実際の値段で動かしたテスター（2025-01〜2026-11・費用後・最小の枚数の円）
    "londown": ("ロンドンだけ下げた晩", 64, 1454, None),
    "bothdown": ("どちらも下げた晩", 123, 653, None),
    "lonup": ("ロンドンだけ上げた晩", 78, 977, None),
    "ndxnight": ("ナスダックの夜持ち", 479, 186, None),
    # OBD 追記④（2026-12-23）の O8。過去の計算＝同じ数え方のテスター（2025-01〜2026-11 の8回）
    "dividend": ("配当の日", 8, 467, None),
    # OBD 追記⑤（2026-12-24）の O9。過去の計算＝同じ数え方のテスター（2025-01〜2026-11 の22回・最後の1回はテスターの終わりの値）
    "monthend": ("月末のS&P500", 22, 597, None),
    # OBD 追記⑥（2026-12-24）の O10。過去の計算＝同じ数え方のテスター（2025-01〜2026-11）
    "noise": ("ナスダックの日中のぶれ", 404, 112, None),
    # OBD 追記⑦（2026-12-25）の O11〜O15。過去の計算＝同じ数え方のテスター（2025-01〜2026-11）
    "usoffjp": ("米国の休みの日経", 14, 3275, None),
    "usoffuk": ("米国の休みの英国株", 12, 133, None),
    "usoffde": ("米国の休みのドイツ株", 14, 1423, None),
    "chinaoff": ("中国の休みの香港株", 6, 3100, None),
    "btchigh": ("ビットコインの新高値", 24, 458, None),
    # OBD 追記⑧（2026-12-25）の O17・O20（ほかは外した）。過去の計算＝同じ数え方のテスター（2025-01〜2026-11）
    "ukoffde": ("英国の休みのドイツ株", 8, 2690, None),
    "fomcjp": ("米国の金利発表の前の日経", 14, 2804, None),
    # OBD 追記⑨（2026-12-26）の O23。過去の計算＝同じ数え方のテスター（2025-01〜2026-11）
    "goldtwo": ("金の大きな上げのあと", 18, 7212, None),
    # OBD 追記⑩（2026-12-26）の O24。過去の計算＝同じ数え方のテスター（2025-01〜2026-11）
    "openfive": ("ナスダックの最初の5分", 173, 704, None),
}
# あとから足した方法＝記録が1件でも届いてから、ページに出す（EA を付ける前に「動かしている」と書かない）。入るとき・向き・出るとき
ADDED = {
    "gapnight": ("前の日の終値と朝9時の値段の差（窓）が0.5%より大きい日の15時", "窓と逆", "次の日の朝9時。5%の損で損切り"),
    "movenight": ("朝9時から15時までに1%より大きく動いた日の15時", "動いた向きと逆", "次の日の朝10時。5%の損で損切り"),
    "midweek": ("火曜・水曜・木曜の15時44分", "火曜と水曜は買い、木曜は売り", "次の日の朝8時45分。1%の損で損切り"),
}
# 🆕 2026-12-23 OBD 追記③＝日本の夜中から早朝に入る4つ（これも最初の記録が届いてから出す）
ADDED2 = {
    "londown": ("ロンドンの株が下げ、アメリカの株が上げている晩の、ロンドンの引け（日本の夜中）", "日経225を買い", "次の営業日の朝8時45分。3%の損で損切り"),
    "bothdown": ("ロンドンの株もアメリカの株も下げている晩の、アメリカの引け前（日本の早朝）", "日経225を買い", "次の営業日の朝8時45分。3%の損で損切り"),
    "lonup": ("ロンドンの株が上げ、アメリカの株が下げている晩の、アメリカの午後2時（日本の早朝）", "日経225を売り", "その朝の9時。3%の損で損切り"),
    "ndxnight": ("アメリカの市場が開いた日の引け（日本の早朝）", "ナスダック100を買い", "次に市場が開く時刻。3%の損で損切り"),
}
# 🆕 2026-12-23 OBD 追記④＝年に4日ほどだけ（最初の記録が届いてから出す）
ADDED3 = {
    "dividend": ("7月8日と10日・3月と9月の配当の権利が付く最後の日の、朝9時", "7月は日経225を売り、3月と9月は買い", "その日の15時30分。3%の損で損切り"),
}
# 🆕 2026-12-24 OBD 追記⑤＝月に1回だけ（最初の記録が届いてから出す）
ADDED4 = {
    "monthend": ("月の最後から2日目の、アメリカの引けの5分前（日本の早朝）", "S&P500を買い", "次の月の3日目の、アメリカの引けの5分前。5%の損で損切り"),
}
# 🆕 2026-12-24 OBD 追記⑥＝アメリカの市場が開いている間（最初の記録が届いてから出す）
ADDED5 = {
    "noise": ("アメリカの市場が開いている間、30分ごと（日本の夜から早朝）。ナスダック100が、その時刻の普段の動きより大きく動いていたとき", "動いている向き", "向きが変わったときか、アメリカの引け。2%の損で損切り"),
}
# 🆕 2026-12-25 OBD 追記⑦＝休みの日付で入る4つと、ビットコイン（それぞれ最初の記録が届いてから出す）
ADDED6 = {
    "usoffjp": ("アメリカの株だけが休みの日の、前の日の15時28分", "日経225を買い", "休みの日の15時28分。5%の損で損切り"),
    "usoffuk": ("アメリカの株だけが休みの日の、前の日のロンドンの引けの2分前（日本の夜中）", "英国の株価指数を買い", "休みの日の同じ時刻。5%の損で損切り"),
    "usoffde": ("アメリカの株だけが休みの日の、前の日のドイツの引けの2分前（日本の夜中）", "ドイツの株価指数を買い", "休みの日の同じ時刻。5%の損で損切り"),
    "chinaoff": ("中国の市場が平日3日以上休む前の、香港の引けの2分前", "香港の株価指数を買い", "休みの間の、香港の最後の取引日の同じ時刻。10%の損で損切り"),
}
ADDED7 = {
    "btchigh": ("平日の終わりの値段が、前の20の平日の最高値を超えた朝9時", "ビットコインを買い", "平日の終わりの値段が新高値でなくなった朝9時。15%の損で損切り"),
}
# 🆕 2026-12-25 OBD 追記⑧＝日付の決まった2つ（それぞれ最初の記録が届いてから出す）
_S5 = "5%の損で損切り"
ADDED9 = {
    "ukoffde": ("イギリスが休む日の2営業日前の、ドイツの引けの2分前（日本の夜中）", "ドイツの株価指数を買い", "2営業日あとの同じ時刻。" + _S5),
}
ADDED10 = {
    "fomcjp": ("アメリカの金利が発表される前の日の15時28分", "日経225を買い", "次の日の15時28分（発表の前）。" + _S5),
}
# 🆕 2026-12-26 OBD 追記⑨＝金の2時間ごとの判断（最初の記録が届いてから出す）
ADDED11 = {
    "goldtwo": ("2時間ごとに見て、値段が普段の値動きの2倍より大きく上がったとき。1日ごとの値段が20日の平均より上の間だけ", "金を買い", "4営業日ほどあと。普段の2時間の値動き1回分（0.3%ほど）の損で損切り"),
}
# 🆕 2026-12-26 OBD 追記⑩＝アメリカの市場の最初の5分（最初の記録が届いてから出す）
ADDED12 = {
    "openfive": ("アメリカの市場が開いてからの5分で、ナスダック100が0.2%より大きく動いたとき（日本の夜中）", "動いた向き", "アメリカの引けの30分前（日本の早朝）。2%の損で損切り"),
}
HOLD = "持っている途中"        # まだ手じまっていない分の印（ページには出さない）
# 途中でデモから外した方法（その日から新しく入らない・それまでの記録は残す）＝2026-12-16 オーナー「デモから外す」。note_report.py の OFF と同じ日
OFF = {"weekend": "2026-12-17", "round": "2026-12-17", "monday": "2026-12-23", "midweek": "2026-12-23", "movenight": "2026-12-28"}
OFF_WHY = {"2026-12-17": "実際の費用で数え直すと、平均がほぼ0（わずかにマイナス）になったためです",
           "2026-12-23": "方法を選ぶときに見ていなかった2011〜2018年の値段で数えると、平均がマイナスか、ほぼ0だったためです",
           "2026-12-28": "方法を選ぶときに見ていなかった2012〜2018年の値段で数えると、平均がマイナスだったためです"}      # 12/28＝OBD 追記⑪（「OCN1」）・12/23＝2026-12-22 夜（PILLAR_PREREG.md「OT1」）
# 手で書いた文のうち、外したあとに合わなくなったもの → 直した文（ページは GitHub 側で組み立てるので、ここで直す）
FIXED = {"<li>月曜の晩は、<strong>2027年3月12日</strong>か、<strong>12回</strong>入ったときの、遅いほうで一度見直します。</li>":
         "<li>月曜の晩と火曜から木曜の晩は、<strong>12月23日</strong>からデモ口座での売買を止めました。注文を出さない紙の上の記録は続けて、<strong>2029年12月</strong>に判定します。</li>"}
OUT = {"SL": "損切り", "TP": "利確", "TIME": "決めた時刻", "HAND": "手で閉じた"}
ROWS = 60


def load(name, default=None):
    p = os.path.join(ROOT, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def yen(v):
    return f"{'−' if v < 0 else '+'}{abs(v):,.0f}円"


def unit(t):
    return "ドル" if t["method"] in ("btchigh", "goldtwo") else "ポイント" if t["method"] in ("ndxnight", "monthend", "noise", "openfive", "usoffuk", "usoffde", "chinaoff", "ukoffde") else "円"


def jday(s):
    return f"{int(s[5:7])}月{int(s[8:10])}日"


def shown(data):
    """ページに出す方法（あとから足したものは、どれか1つの記録が届いてから）"""
    got = {x["method"] for x in data["trades"] + data.get("days", [])}
    return {k: v for k, v in METHODS.items() if all(k not in g or got & set(g) for g in (ADDED, ADDED2, ADDED3, ADDED4, ADDED5, ADDED6, ADDED7, ADDED9, ADDED10, ADDED11, ADDED12))}


def table(head, rows):
    return ('<div class="s-table-wrap"><table class="s-table dw"><thead><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table></div>")


def paper_side(paper, day, arm):
    """紙の上の記録がその日に入った向き（+1／-1）。その日がまだ無ければ None・入っていなければ 0"""
    d = ((paper or {}).get("days") or {}).get(day)
    if not arm or d is None or d.get("pre"):
        return None
    t = (d.get("trades") or {}).get(arm) or (d.get("pending") or {}).get(arm)
    if not t:
        return 0
    s = t.get("side", t.get("dir")) if isinstance(t, dict) else None
    return None if s is None else (1 if s in (1, "buy", "long", "買い") else -1)


def summary(data):
    M = shown(data); T = data["trades"]; n = len(T); win = sum(t["yen"] > 0 for t in T)
    L = [f"<li>記録は<strong>{jday(data['asof'])}</strong>の分まで。{len(M)}つの方法を合わせて<strong>{n}回</strong>売買し、勝ちは<strong>{win}回</strong>、損益の合計は<strong>{yen(sum(t['yen'] for t in T))}</strong>です（デモ口座・いちばん小さい枚数あたりに直した金額・手数料を引いたあと）。</li>"]
    # 回数が増えても必ず出す（成績は判定しない＝事前登録）
    L.append(f"<li><strong>{n}回</strong>の結果は、プラスでもマイナスでも偶然のことがあり、方法の良い悪いは言えません。見ているのは「決めたとおりに動くか」「計算と実際でどこがずれるか」です。</li>")
    if OFF:
        off = [k for k in M if k in OFF]
        for d in sorted({OFF[k] for k in off}):
            ks = [k for k in off if OFF[k] == d]
            L.append(f"<li><strong>{jday(d)}から、" + "・".join(f"「{METHODS[k][0]}」" for k in ks) + f"の{len(ks)}つを止めました</strong>。{OFF_WHY[d]}（くわしくは下の「分析」）。</li>")
        L.append(f"<li>いま動かしているのは残りの{len(M) - len(off)}つです。止めた方法の記録は、消さずに残します。</li>")
    return "\n".join(L)


def results(data, paper, paper9=None):
    M = shown(data); T = data["trades"]; rows = []
    for k, (name, pn, py, _) in M.items():
        g = [t for t in T if t["method"] == k]; s = sum(t["yen"] for t in g)
        if k in OFF:
            name += f"<br><small>（{jday(OFF[k])}から止めました）</small>"
        rows.append([name, f"{len(g)}回", f"{sum(t['yen'] > 0 for t in g)}回" if g else "まだなし", yen(s) if g else "まだなし", yen(s / len(g)) if g else "まだなし", f"{yen(py)}<br><small>（過去{pn}回の平均）</small>"])
    h = ""
    if set(ADDED) <= set(M):
        h = ("<h3>あとから足した3つの方法</h3><p>どれも、その日の夕方に入って次の日の朝に手じまいます。次の日が東証の休みのとき（金曜を含む）は持ちません。売買の量は、いつもいちばん小さい枚数です。</p>"
             + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED.items()])
             + '<p class="s-chart-note">上の2つは210通り、火曜から木曜の晩は曜日ごとの過去の成績を見て選んだ形です。偶然良く見えたものが混じっているかもしれません。上の2つの損切りは、めったにない大きな値動きに備えるための広い幅です。夜の間に大きく動くと、損も大きくなります。</p>')
    if set(ADDED2) <= set(M):
        h += ("<h3>そのあとに足した、夜の4つの方法</h3><p>どれも、日本の夜中から早朝に入ります。売買の量は、いつもいちばん小さい枚数です。</p>"
              + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED2.items()])
              + '<p class="s-chart-note">過去の計算は、2025年1月から2026年11月までの実際の値段で数えたものです。平均はプラスでしたが、偶然の差と区別できるほどではありません。日経225を買う2つは1日以上持つので、大きく下げる日は一緒に負けます。</p>')
    if set(ADDED3) <= set(M):
        h += ("<h3>年に4日ほどだけの方法</h3><p>配当のお金が大きく動く日だけ、その日のうちに売買を終えます。売買の量は、いつもいちばん小さい枚数です。</p>"
              + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED3.items()])
              + '<p class="s-chart-note">2010年からの65回では、費用を引いた平均が+0.24%でした。ただし2018年からは+0.11%に小さくなり、その期間だけでは偶然の差と区別できません。下の表の「過去の計算」は、2025年からの実際の値段で数えた8回だけの平均です。</p>')
    if set(ADDED4) <= set(M):
        h += ("<h3>月に1回だけの方法</h3><p>月の終わりから次の月のはじめにかけて、4日ほど持ちます。12月は年末の休みなので入りません。売買の量は、いつもいちばん小さい枚数です。</p>"
              + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED4.items()])
              + '<p class="s-chart-note">月末から月初に株が上がりやすいという、昔から知られた形です。過去の平均はプラスでしたが、最近の約2年の回数では偶然の差と区別できません。</p>')
    if set(ADDED5) <= set(M):
        h += ("<h3>1日に何度か見る方法</h3><p>アメリカの市場が開いている間だけ持ち、夜はまたぎません（アメリカの時計で）。売買の量は、いつもいちばん小さい枚数です。</p>"
              + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED5.items()])
              + '<p class="s-chart-note">2022年6月からの値段では、費用を引いた平均がプラスでした。ただし、2024年6月からの分や、2025年からの実際の値段だけでは、偶然の差と区別できません。同じ決まりを日経平均に当てるとマイナスでした。</p>')
    if set(ADDED6) <= set(M):
        h += ("<h3>大きな市場が休みの日の方法</h3><p>アメリカの株だけが休みの日（年に6〜7日）と、中国の長い休みの間（年に3回ほど）だけ持ちます。日付は前もって決まっています。売買の量は、いつもいちばん小さい枚数です。</p>"
              + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED6.items()])
              + '<p class="s-chart-note">たくさんの形を数えた中から見つけたものなので、過去の数字は良く見えすぎているかもしれません。下の表の「過去の計算」は、2025年からの実際の値段で数えた少ない回数の平均で、偶然の差と区別できません。利食いの線は、置かないほうが良かったので置きません。</p>')
    if set(ADDED7) <= set(M):
        h += ("<h3>ビットコインの方法</h3><p>毎朝9時に見て、新高値の日だけ持ちます。売買の量は、いつもいちばん小さい枚数です。</p>"
              + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED7.items()])
              + '<p class="s-chart-note">勝つのは10回のうち4回ほどで、少ない大勝ちに頼る形です。2022年からは弱くなっていて、過去と同じようになるとは限りません。値動きがとても大きい商品です。</p>')
    for g, title, lead, weak in ((ADDED9, "イギリスの休みの方法", "イギリスが休む日の前後だけ持ちます。年末年始の休みは入れません。", "年に4回ほどで、回数が少ないです。"),
                                 (ADDED10, "アメリカの金利発表の前の方法", "年に8回ほど、発表の前の1日だけ持ちます。", "2010年からは小さくなっています。")):
        if set(g) <= set(M):
            h += (f"<h3>{title}</h3><p>{lead}日付は前もって決まっています。売買の量は、いつもいちばん小さい枚数です。</p>" + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in g.items()])
                  + f'<p class="s-chart-note">{weak}たくさんの形を数えた中から見つけたものなので、過去の数字は良く見えすぎているかもしれません。下の表の「過去の計算」は、2025年からの実際の値段で数えた少ない回数の平均で、偶然の差と区別できません。</p>')
    if set(ADDED11) <= set(M):
        h += ("<h3>金の方法</h3><p>平日は1日中、2時間ごとに見ます。売買は1か月に1〜2回ほどです。売買の量は、いつもいちばん小さい枚数です。</p>"
              + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED11.items()])
              + '<p class="s-chart-note">勝つのは4回に1回ほどで、負けが10回より多く続いたこともあります。少ない大勝ちに頼る形です。たくさんの形を数えた中から見つけたもので、偶然の可能性が残ります。銀や株価指数など、ほかの市場では同じようになりませんでした。</p>')
    if set(ADDED12) <= set(M):
        h += ("<h3>市場が開いた直後の方法</h3><p>アメリカの市場が開く日に1回だけ見ます。売買は1か月に7〜8回ほどです。売買の量は、いつもいちばん小さい枚数です。</p>"
              + table(["方法", "入るとき", "向き", "出るとき"], [[METHODS[k][0], *v] for k, v in ADDED12.items()])
              + '<p class="s-chart-note">2012年からの値段では、費用を引いた平均がプラスでした。ただし、同じ決まりをほかの6つの株価指数に当てると、はっきりプラスになったものは1つもありませんでした。偶然の可能性が残ります。</p>')
    h += "<h3>方法ごとの合計（デモ口座）</h3>" + table(["方法", "売買", "勝ち", "損益の合計", "1回の平均", "参考：過去の計算<br>（デモの成績ではない）"], rows)
    h += '<p class="s-chart-note">過去の計算は、たくさんの形の中から成績の良いものを選んだときの数字なので、実際より良く見えすぎています。はじめの3つは費用を1回60円と少なく見ていて、実際の口座ではその2〜4倍ほどかかることがあります。500円の区切りのほかは、損切りを付けずに数えた数字です。デモの平均がこれを上回っても、下回っても、方法の良い悪いは分かりません。</p>'
    rows = []
    for t in sorted(T, key=lambda t: t["entry_time"], reverse=True)[:ROWS]:
        p = paper_side(paper9 if t["method"] in ADDED else paper, t["entry_time"][:10], METHODS[t["method"]][3])
        rows.append([jday(t["entry_time"]), METHODS[t["method"]][0], "買い" if t["side"] > 0 else "売り", f"{t['entry_time'][11:16]}に {t['entry']:,.0f}{unit(t)}", f"{jday(t['exit_time'])} {t['exit_time'][11:16]}に {t['exit']:,.0f}{unit(t)}", OUT.get(t["reason"], "その他"), yen(t["yen"]),
                     "くらべる記録なし" if p is None else "紙の上では入らず" if p == 0 else "同じ向き" if p == t["side"] else "<strong>逆の向き</strong>"])
    h += "<h3>売買の一覧（デモ口座・新しい順）</h3>" + (table(["日", "方法", "向き", "入った", "出た", "出たわけ", "損益", "紙の上の記録と"], rows) if rows else "<p>まだ売買はありません。</p>")
    h += '<p class="s-chart-note">「紙の上の記録」は、同じ決まりを別の会社の値段で数えている記録です。注文は出していません。</p>'
    rows = [[jday(d["date"]), METHODS[d["method"]][0], html.escape(d["text"])] for d in sorted((d for d in data["days"] if not d["text"].startswith(HOLD)), key=lambda d: (d["date"], list(METHODS).index(d["method"])), reverse=True)[:ROWS]]
    h += "<h3>売買しなかった日の判定（新しい順）</h3>" + (table(["日", "方法", "判定"], rows) if rows else "<p>まだありません。</p>")
    if len(T) > ROWS or len(data["days"]) > ROWS:
        h += f'<p class="s-chart-note">一覧は新しい{ROWS}件までです。合計は全部の記録で数えています。</p>'
    return h


def notes(items, kind):
    g = [x for x in items if x["kind"] == kind]
    return "".join(f"<h3>{html.escape(x['title'])}</h3><p><small>{jday(x['date'])}に書いたもの{('・いまの状態：' + html.escape(x['state'])) if x.get('state') else ''}</small></p>" + "".join(f"<p>{html.escape(p)}</p>" for p in x["text"])
                   for x in sorted(g, key=lambda x: x["date"], reverse=True)) or "<p>まだありません。</p>"


def put(page, key, body):
    a, b = f"<!-- MW:{key} -->", f"<!-- /MW:{key} -->"
    if page.count(a) != 1 or page.count(b) != 1:
        raise SystemExit(f"目印 {key} がページに1組ない＝書き直さずに止まる")
    i, j = page.index(a) + len(a), page.index(b)
    return page[:i] + "\n" + body + "\n" + page[j:]


def build(page, data, note, paper, paper9=None):
    for k, v in (("WATCH_SUMMARY", summary(data)), ("WATCH_RESULTS", results(data, paper, paper9)), ("WATCH_ANALYSIS", notes(note, "分析")), ("WATCH_IDEAS", notes(note, "改善の候補"))):
        page = put(page, k, v)
    for x, y in FIXED.items():
        page = page.replace(x, y)
    last = max([data["asof"]] + [x["date"] for x in note])
    page = re.sub(r'("dateModified": ")[\d-]+', rf"\g<1>{last}", page)
    return re.sub(r"(最終更新：)\d+年\d+月\d+日", rf"\g<1>{int(last[:4])}年{jday(last)}", page)


def main():
    p = os.path.join(ROOT, PAGE); data = load(DATA)
    if not data:
        print("記録（demo-watch.json）が無い"); return 1
    with open(p, encoding="utf-8") as f:
        old = f.read()
    new = build(old, data, load(NOTES, []), load(PAPER), load(PAPER9))
    if new != old:
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(new)
    print("書き直した" if new != old else "変わりなし", PAGE); return 0


if __name__ == "__main__":
    sys.exit(main())
