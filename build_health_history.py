# -*- coding: utf-8 -*-
"""市場健康度の日次履歴を集めて market-health-history.json を更新する。

責務はデータ収集と JSON 更新だけ。HTML は一切触らない（描画は generate_market_news.py）。

⚠️ 閾値の単一の真実はこのファイルの ZONES。JSON の "zones" も、
   generate_market_news.py のカードの色分けも、ここから引く（同じ数字を2箇所に書かない）。

実行:
  python build_health_history.py             # 当日ぶんを追記
  python build_health_history.py --backfill  # 直近1年を遡って埋める（初回1回だけ）
"""
import datetime as dt
import json
import os
import sys
import urllib.request

JST = dt.timezone(dt.timedelta(hours=9))
ROOT = os.path.dirname(os.path.abspath(__file__))
HISTORY_PATH = os.path.join(ROOT, "market-health-history.json")

# (下端, 上端, ラベル, 色)。下端は「以上」、上端は「未満」。両端は None で開放。
# 色は既存の意味色（🟢#1a7f37 / 🔵#0969da / 🟡#9a6700 / 桃#bf3989 / 🔴#da3633）をそのまま使う。
ZONES = {
    "vix": [
        (None, 15, "落ち着き", "#1a7f37"),
        (15, 20, "通常", "#1a7f37"),
        (20, 30, "中位", "#9a6700"),
        (30, 40, "警戒", "#bf3989"),
        (40, None, "パニック", "#da3633"),
    ],
    # alternative.me 自身の区分（2026-08-19 に全公開値で境界を実測）。CNN の区分とは違う
    "crypto_fg": [
        (None, 26, "極度の恐怖", "#1a7f37"),
        (26, 47, "恐怖", "#0969da"),
        (47, 55, "中立", "#9a6700"),
        (55, 76, "強欲", "#bf3989"),
        (76, None, "極度の強欲", "#da3633"),
    ],
    # 🆕 2026-08-22。既存 generate_market_news.py の analyze_touraku() が持っていた閾値を
    #    そのまま移設した（数値は不変＝表示挙動は変えない）。ここが単一の真実になったので
    #    analyze_touraku() 側は classify_zone("touraku_ratio", ...) を呼ぶだけに置き換える。
    "touraku_ratio": [
        (None, 60, "底値圏", "#238636"),
        (60, 80, "売られすぎ", "#9a6700"),
        (80, 120, "通常", "#1a7f37"),
        (120, 140, "買われすぎ", "#bf3989"),
        (140, None, "過熱圏", "#da3633"),
    ],
}


def classify_zone(series, value):
    """戻り値 (色, ラベル)。value が None なら灰色の「取得不可」。"""
    if value is None:
        return "#57606a", "取得不可"
    for lo, hi, label, color in ZONES[series]:
        if (lo is None or value >= lo) and (hi is None or value < hi):
            return color, label
    return "#57606a", "取得不可"


def merge_points(existing, new):
    """純関数。日付キーで上書きし、日付昇順で返す。

    - 同じ日付が来たら新しい値で上書き（何度流しても増えない＝冪等）
    - 値が None の点は**捨てる**。欠測日は点を打たない（0埋め・前日値埋めをしない）
    """
    merged = {d: v for d, v in (existing or []) if v is not None}
    for d, v in (new or []):
        if v is None:
            continue
        merged[d] = v
    return [[d, merged[d]] for d in sorted(merged)]


def _get_json(url, headers=None, timeout=25):
    req = urllib.request.Request(url, headers=headers or {"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read())


def _jst_date(epoch_sec):
    return dt.datetime.fromtimestamp(float(epoch_sec), JST).strftime("%Y-%m-%d")


def parse_crypto_fg(payload):
    """alternative.me の JSON -> [[日付, 値]]。降順で返ってくるので昇順に直す。"""
    rows = payload.get("data") or []
    out = [[_jst_date(r["timestamp"]), float(r["value"])] for r in rows]
    return sorted(out)


def fetch_crypto_fg(limit=30):
    return parse_crypto_fg(_get_json(
        "https://api.alternative.me/fng/?limit=" + str(limit) + "&format=json"))


def latest_point(doc, key, today):
    """カードに出す最新の点。戻り値 (日付 or None, 値 or None)。
    古すぎる（stale_days 以上あいた）ときは値を None にする＝古い数字を今の数字のように出さない。"""
    pts = doc["series"][key]["points"]
    if not pts:
        return None, None
    day, val = pts[-1]
    if (today - dt.date.fromisoformat(day)).days >= SERIES_META[key]["stale_days"]:
        return day, None
    return day, val


# 🔁 2026-12-23 オーナー「問題がありそうなものは全部外す」＝CNN・Yahoo（VIX・米バフェット指数・騰落レシオの元）・
#    BIS（政策金利）の系列をやめた。掲載してよいと確かめられない数字を、公開の JSON にもページにも戻さない。
#    ここにない系列は load_history が読み捨てる＝次に回ったとき market-health-history.json からも消える。
SERIES_META = {
    # stale_days＝この日数以上あいたら「取得が止まっている」とみなす（毎日ある系列＝3日）。
    # since＝その系列の監視を始めた日。「一度も取れていない」の経過日数の起点（下の PENDING_GRACE_DAYS 参照）。
    "crypto_fg":  {"label": "Crypto 恐怖&強欲", "unit": "", "stale_days": 3,  # 24時間365日＝毎日ある
                   "since": "2026-08-19",
                   "source": "alternative.me"},
}


def _meta_note(key):
    return SERIES_META[key].get("note", "")


def empty_history():
    return {
        "updated_at": None,
        "series": {k: {"label": m["label"], "source": m["source"], "unit": m["unit"],
                       "note": m.get("note", ""),
                       "zones": [list(z) for z in ZONES[k]], "points": []}
                   for k, m in SERIES_META.items()},
        "health": {k: {"last_ok": None, "points": 0} for k in SERIES_META},
    }


def load_history(path=HISTORY_PATH):
    """壊れていても・無くても、必ず正しい形の器を返す。"""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception:
        return empty_history()
    base = empty_history()
    if not isinstance(doc, dict):
        return base
    base["updated_at"] = doc.get("updated_at")
    for k in SERIES_META:
        old = (doc.get("series") or {}).get(k) or {}
        base["series"][k]["points"] = [list(p) for p in (old.get("points") or [])]
        oldh = (doc.get("health") or {}).get(k) or {}
        base["health"][k]["last_ok"] = oldh.get("last_ok")
        base["health"][k]["points"] = len(base["series"][k]["points"])
    return base


def collect(doc, fetchers, now_jst_date):
    """系列ごとに独立して取得し doc を更新して返す。1系列の失敗が他に波及しない。"""
    for key, fn in fetchers.items():
        try:
            pts = fn()
        except Exception as e:
            print("  NG %s: %s: %s" % (key, type(e).__name__, str(e)[:80]))
            continue
        merged = merge_points(doc["series"][key]["points"], pts)
        doc["series"][key]["points"] = merged
        doc["health"][key]["points"] = len(merged)
        if merged:
            doc["health"][key]["last_ok"] = merged[-1][0]
        print("  OK %s: %d点（最新 %s）" % (key, len(merged), merged[-1] if merged else "-"))
    doc["updated_at"] = now_jst_date
    return doc


def save_history(doc, path=HISTORY_PATH):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))


# 「観測開始前（last_ok=None）は鳴らさない」は新設初日に赤くしないための猶予だが、
# 上限が無いと**一度も取れない系列が永久に🟢のまま隠れる**。
# 実際に起きた（2026-08-29 に発見）: touraku_ratio は 08-22 に追加してから7日間
# last_ok=null・points=0 のままだったのに、番人 §⑩ は毎朝
# 「✅ 🟢 監視 5 系列すべて閾値内（観測開始前 1 本）」と報告し続けていた
# （原因は JQUANTS_API_KEY 未登録＝下の pending_hint）。ライブは「取得不可」表示のまま。
# ＝「壊れたのにアラートが鳴らない」経路そのもの。
# 猶予3日の根拠: 自己修復（SELF_HEAL_MIN_POINTS）は最初の成功runで1年ぶん埋めるので、
# 正常なら新設翌日には点が入る。update-market-news は1日2回＝3日で6回走る。
PENDING_GRACE_DAYS = 3

# 点がこれ未満の系列は、--backfill を付けなくても自動で1年ぶん取りに行く。
SELF_HEAL_MIN_POINTS = 30


def series_range(doc, key, backfill):
    """その系列を何点ぶん取りに行くか（alternative.me の limit）。"""
    if backfill or len(doc["series"][key]["points"]) < SELF_HEAL_MIN_POINTS:
        return 400
    return 30


def _pending_overdue(key, today, grace_days=None):
    """一度も取れていない系列が、監視開始からどれだけ経っても空のままかを見る。

    戻り値 (系列, 新設からの経過日, 猶予日) または None（猶予内 / since 未設定）。
    """
    since = SERIES_META[key].get("since")
    if not since:
        return None
    grace = PENDING_GRACE_DAYS if grace_days is None else grace_days
    try:
        age = (today - dt.date.fromisoformat(since)).days
    except ValueError:
        return None
    return (key, age, grace) if age >= grace else None


def eval_series_health(health, now, stale_days=None, grace_days=None):
    """純関数。戻り値: (停止 [(系列, 経過日, 閾値)], 観測開始前 [系列], 監視対象数,
    未開始超過 [(系列, 新設からの経過日, 猶予日)])。

    閾値は系列ごと（SERIES_META の stale_days）。市場データは土日・祝日で必ず空くので
    一律にすると毎週鳴る＝実データの間隔を測って決めてある（上の SERIES_META のコメント）。
    stale_days を渡すと全系列をその値で上書きする（テスト用）。

    一度も取れていない系列（last_ok が None）は「観測開始前」として鳴らさない
    ＝新しい系列を足した初日に赤くしない（news-ticker の feed_health と同じ方針）。
    ⚠️ ただし猶予は PENDING_GRACE_DAYS 日まで。それを超えても空のままなら
    「未開始超過」として別に返す（永久に無音にしない＝2026-08-29 の実害の再発防止）。
    pending は従来どおり全件を返す（未開始超過はその部分集合）。
    """
    today = now.astimezone(JST).date()
    stale, pending, overdue = [], [], []
    for key, meta in SERIES_META.items():
        limit = stale_days if stale_days is not None else meta["stale_days"]
        rec = health.get(key) or {}
        last = rec.get("last_ok")
        if not last:
            pending.append(key)
            od = _pending_overdue(key, today, grace_days)
            if od:
                overdue.append(od)
            continue
        try:
            age = (today - dt.date.fromisoformat(last)).days
        except ValueError:
            pending.append(key)
            continue
        if age >= limit:
            stale.append((key, age, limit))
    stale.sort(key=lambda x: -x[1])
    overdue.sort(key=lambda x: -x[1])
    return stale, pending, len(SERIES_META), overdue


def main():
    backfill = "--backfill" in sys.argv
    doc = load_history()

    now_jst_date = dt.datetime.now(JST).strftime("%Y-%m-%d")
    lim_crypto = series_range(doc, "crypto_fg", backfill)
    doc = collect(doc, {"crypto_fg": lambda: fetch_crypto_fg(lim_crypto)}, now_jst_date)

    # 直近1年だけ残す。
    # 毎回かけるのでファイルが無限に伸びない（1年より古い点は落ちていく）。
    cutoff = (dt.datetime.now(JST) - dt.timedelta(days=366)).strftime("%Y-%m-%d")
    for k in doc["series"]:
        doc["series"][k]["points"] = [p for p in doc["series"][k]["points"] if p[0] >= cutoff]
        doc["health"][k]["points"] = len(doc["series"][k]["points"])

    save_history(doc)
    print("saved: %s" % HISTORY_PATH)
    for k, h in doc["health"].items():
        print("  %-11s %4d点  last_ok=%s" % (k, h["points"], h["last_ok"]))


if __name__ == "__main__":
    main()
