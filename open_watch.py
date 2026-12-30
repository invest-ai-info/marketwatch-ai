# -*- coding: utf-8 -*-
"""朝のメールの「🕘 9:00〜9:30 の途中経過（買い側）」の欄。2026-12-20 オーナー
「朝一の30分、9時30分までに上がる確率の高い銘柄を教えてください。途中経過でもいいので…メールで戦略メモの中でもいい」。

🆕 2026-12-30 銘柄の順位はオーナーの指示で別の節（jp_prob.py・J60・答え合わせの数字つき）に出す。この欄は研究の進み具合だけ。
⚠️ 銘柄の名前はここでは出さない：9:00→9:30 で費用を引いてもプラスと確かめられた買いの決まりがまだ無いため
（J22・J23・J27・J29・J4F）。確かめられていない形で銘柄を並べると「上がりやすい株」と読めてしまう。
決まりが前向きで確かめられたら（昇格リストに載ったら）、そのときに銘柄の一覧をこの欄に足す。
ここでは毎朝、研究の記録（GitHub 側で作るファイル）を読み直して、いま分かっていることと進み具合を数字で渡すだけ。純関数＋読むだけ。
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
YORI = os.path.join(HERE, "yori-forward.json")             # J4F・J4G（前向き）
FOLLOW = os.path.join(HERE, "open30-follow-lab.json")      # J58（9:30 のあと続くか・1回だけ）
ARCHIVE = os.path.join(HERE, "jp-5m-archive.json")         # 5分足の保管庫（数だけ）
RECOUNT = os.path.join(HERE, "open30-follow-lab-r.json")   # 🆕 2026-12-20 夜 J58R（保管庫120日での数え直し）
RECOUNT_DAYS = 120

# 1回だけ数えた研究の結論（数字は各ラボの出力・RESEARCH_LABS.md のまま。変わらないので固定の文）
KNOWN = (
    "上がりやすい形：その銘柄だけ −1％以下安く寄った株は 9:30 まで上がりやすい（J22 ✅・費用前 +0.27％・上がった52％）。"
    "ただし最近の時代は売り買いの差を引くとほぼ0〜マイナス（J29）＝寄りで買う決まりにはならない",
    "下がりやすい形（避ける）：その銘柄だけ +1％以上高く寄る（−0.29％）・前の日の売買代金が20日平均の5倍以上（−0.28％）・"
    "前の日が高値引け＝下の「寄りで買わない目印」の欄（J22 ✅）",
    "最初の5分で大きく下げた株の戻りは、ほとんどが売り買いの差の見かけ（J27）。−2〜−8％の指値で拾うのも費用後マイナス（J23）",
)


SHORT = {"Q1": "強く上げた（+2％以上）", "Q2": "強く下げた（−2％以下）", "Q3": "出来高を伴って +2％以上上げた",
         "Q4": "+1％以上上げて高値で終えた", "Q5": "相場より +2％以上強い", "Q6": "出来高を伴って −2％以下下げた"}   # open30_follow_lab.SHORT と同じ


def _load(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _pct(x):
    return "—" if x is None else f"{x * 100:+.2f}％"


def yori_line(d, arm="F5"):
    """J4F の腕（前の日の人気上位20を寄りで買い 9:30 で売る）の進み具合。判定が出ていればそれ"""
    if not d:
        return None
    title = (d.get("titles") or {}).get(arm, arm)
    v = (d.get("verdicts") or {}).get(arm)
    if v:
        word = "✅ プラスを確認" if v.get("status") == "plus" else "⏹ ストップ（費用後プラスと言えない）"
        return f"前向き J4F {arm}「{title}」：{v.get('n')}回で判定＝{word}・平均 {_pct(v.get('mean'))}（費用後）"
    r = [t["r"] for t in d.get("trades") or [] if t.get("c") == arm and t.get("r") is not None]
    if not r:
        return None
    goal = d.get("goal") or 1000
    return f"前向き J4F {arm}「{title}」：{len(r)}/{goal}回・平均 {_pct(sum(r) / len(r))}（費用後・途中の数字）"


def follow_lines(d):
    """J58 の結果（✅ と △ の問いだけ・1行ずつ）。まだ数えていなければ1行"""
    if not d:
        return ["J58（9:30 の動きのあと前場・大引けまで続くか）：これから数える（結果が出たらここに載る）"]
    r = d.get("result") or {}
    if r.get("error") or not r.get("summary"):
        return ["J58：計算できなかった（open30-follow-lab.md を見る）"]
    out = []
    lab = {"y1": "→11:30", "y2": "→大引け"}
    for key, word in r["summary"].items():
        if not (word.startswith("✅") or word.startswith("△")):
            continue
        q, col = key.split("-")
        b = ((r.get("qs") or {}).get(q) or {}).get(col) or {}
        bm, bc = b.get("buy_main") or {}, b.get("buy_conf") or {}
        name = SHORT.get(q, q)
        out.append(f"9:30 に「{name}」株 {lab.get(col, col)}：{word}（9:30 に買うと費用後 主 {_pct(bm.get('net'))}・確かめ {_pct(bc.get('net'))}）")
    s = r.get("sample") or {}
    head = (f"J58（9:30 の動き → そのあと・主 {((s.get('main') or {}).get('days'))}朝・確かめ {((s.get('conf') or {}).get('days'))}朝）："
            + ("法則の候補なし（12の問いすべて「見えない」）" if not out
               else f"続く法則（✅）は {sum(1 for x in out if '✅' in x)}つ・向きが見えたのは{len(out)}つ"))
    return [head] + out[:6]


def archive_line(d, recount=None):
    if not d or not d.get("n_days"):
        return "5分足の保管庫：これから貯める（平日の引けのあと・60日より前の朝も残るように）"
    n = d["n_days"]
    tail = ("＝J58R の数え直しは済み" if recount else
            f"＝{RECOUNT_DAYS}日で J58 を見ていない朝だけで数え直す（あと {RECOUNT_DAYS - n} 営業日）" if n < RECOUNT_DAYS else
            f"＝{RECOUNT_DAYS}日に届いた・J58R の数え直しを待っている")
    return f"5分足の保管庫：{n}日分（{d.get('first_day')}〜{d.get('last_day')}）{tail}"


def recount_lines(d):
    """J58R の結果（✅・✕・△ の問いだけ）。まだなら何も出さない"""
    r = (d or {}).get("result") or {}
    summ = r.get("summary_r") or {}
    if not summ:
        return []
    lab = {"y1": "→11:30", "y2": "→大引け"}
    out = [f"{('9:30 に「' + SHORT.get(k.split('-')[0], k) + '」株 ' + lab.get(k.split('-')[1], ''))}：{w}"
           for k, w in summ.items() if w[:1] in ("✅", "✕", "△")]
    days = ((r.get("sample") or {}).get("main") or {}).get("days")
    return [f"J58R（J58 で見ていない {days}朝で数え直し）：" + ("向きが付いた問いなし" if not out else f"✅ {sum(1 for x in out if '✅' in x)}つ")] + out[:6]


def section(today=None, yori=None, follow=None, archive=None, recount=None):
    """メールの欄（行のリスト）。引数を渡さなければファイルから読む"""
    yori = _load(YORI) if yori is None else yori
    follow = _load(FOLLOW) if follow is None else follow
    archive = _load(ARCHIVE) if archive is None else archive
    recount = _load(RECOUNT) if recount is None else recount
    L = ["【🕘 9:00〜9:30 の途中経過（買い側・自分用）】",
         "  ・結論：9:30 までに「上がる確率が高い」と言える銘柄の決まりは、まだ1つも確かめられていない（費用後プラスの確認 0）。"
         "上の「上がる・下がる確率の高い順」は、答え合わせの数字と一緒に見る参考の順位"]
    L += [f"  ・{x}" for x in KNOWN]
    y = yori_line(yori)
    if y:
        L.append(f"  ・{y}")
    L += [f"  ・{x}" for x in follow_lines(follow)]
    L += [f"  ・{x}" for x in recount_lines(recount)]
    L.append(f"  ・{archive_line(archive, recount)}")
    L.append("")
    return L
