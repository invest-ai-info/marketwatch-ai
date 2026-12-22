# -*- coding: utf-8 -*-
"""100万円の物差し（2026-12-16 オーナー「新しい研究を一つ足したら、成績の悪い研究を一つを終えるに。すべての手法は100万円から
どのくらい増えるか、月平均でどのくらい増えるかを基準に」）。決まり＝PILLAR_PREREG.md「100万円の物差し」（計算の前に登録・結果を見て変えない）。

  ・元手100万円・増えたぶんは次に回さない・費用を引いたあと・税は引かない
  ・1回の大きさ＝損切り幅で数える手法（R）は1回の損切り＝1万円／％で数える手法は100万円ぶん（借りない）／同じ日に何銘柄もなら等分
    → どちらも「1％＝1万円」「1R＝1万円」になる（PER_UNIT）
  ・1か月に20回まで（日付があれば月ごとに・無ければ期間の平均の回数で抑える）・月の数＝日数÷30.4375
  ・期間＝過去の記録（選ぶのに使っていない期間があればそれだけ）＋登録した日より後の記録
  ・比べる数字＝上の1か月平均と、実際の値段でのテストの1か月平均の、少ないほう

使う所：番付（edge_ranking.py）・シグナルの条件の表（generate_track_record_page.py）・毎日の入れ替え（research_rotation.py）・
研究の入れ替え（このファイルを動かすと、動いている前向きを成績の悪い順に並べ、種類の数が上限（30）を超えた分だけ「終えるもの」を出す。何も書き換えない）。
実行: python growth_yardstick.py
⚠️ 研究の記録で、投資助言ではない。合格・ストップの判定はこの数字では決めない（登録のときの線のまま）。
"""
import datetime as dt
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
CAPITAL = 1_000_000          # 元手（円）
PER_UNIT = CAPITAL * 0.01    # 1％ ＝ 1R ＝ 1万円
MAX_PER_MONTH = 20           # 1か月に売買するのは多くても20回
MIN_N = 30                   # これより少ない回数では計算しない（月に1回だけの形は30か月）
DAYS = 30.4375


def _load(name, root=ROOT):
    try:
        with open(os.path.join(root, name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


# ─────────────────────────── 計算 ───────────────────────────
def months(lo, hi):
    """lo〜hi の月の数（日数÷30.4375）。日付が読めなければ None"""
    try:
        return max((dt.date.fromisoformat(hi[:10]) - dt.date.fromisoformat(lo[:10])).days, 0) / DAYS
    except (TypeError, ValueError):
        return None


def part_mean(n, mean, lo, hi, mo=None):
    """集計だけの記録（回数・1回の平均〔％か R〕・期間）→ 1つ分。20回までは期間の平均の回数で抑える"""
    mo = months(lo, hi) if mo is None else mo
    if mo is None or not n or mean is None:
        return {"n": 0, "used": 0, "months": mo or 0.0, "yen": 0.0}
    used = min(n, MAX_PER_MONTH * mo) if mo else n
    return {"n": n, "used": used, "months": mo, "yen": mean * used * PER_UNIT}


def part_dated(rows, lo, hi):
    """取引の日付がある記録 [(日付, ％か R)] → 1つ分。20回までは月ごとに抑えてから足す（途中から始まった月・今月は日割り＝追記②）"""
    g = {}
    for d, v in rows:
        g.setdefault(d[:7], []).append(v)
    used = yen = 0.0
    for ym, v in g.items():
        k = min(len(v), MAX_PER_MONTH * _cover(ym, lo, hi))
        used += k
        yen += sum(v) / len(v) * k * PER_UNIT
    return {"n": len(rows), "used": used, "months": months(lo, hi) or 0.0, "yen": yen}


def _cover(ym, lo, hi):
    """その月のうち、期間 lo〜hi（両はしを含む）に入っている日の割合 0〜1"""
    y, m = int(ym[:4]), int(ym[5:7])
    first, nxt = dt.date(y, m, 1), dt.date(y + (m == 12), m % 12 + 1, 1)
    a, b = max(first, dt.date.fromisoformat(lo[:10])), min(nxt, dt.date.fromisoformat(hi[:10]) + dt.timedelta(days=1))
    return max((b - a).days, 0) / (nxt - first).days


def combine(parts, min_n=MIN_N):
    """期間の違う記録を足す → {"n","months","yen"(合計),"month"(1か月平均),"final"(100万円→いくら)}。回数が足りなければ None"""
    parts = [p for p in parts if p]
    n, mo, yen = sum(p["n"] for p in parts), sum(p["months"] for p in parts), sum(p["yen"] for p in parts)
    if n < min_n or mo <= 0:
        return None
    return {"n": n, "used": sum(p["used"] for p in parts), "months": mo, "yen": yen, "month": yen / mo, "final": CAPITAL + yen}


def compare(*ms):
    """比べる数字＝1か月平均の少ないほう（過去と実際の値段の2つがあるとき）。どれも無ければ None"""
    xs = [m["month"] for m in ms if m]
    return min(xs) if xs else None


# ─────────────────────────── 前向きの記録の読み方（費用後の％・日付つき） ───────────────────────────
# 式は各 *_forward.py の values と同じ（tests/test_growth_yardstick.py が突き合わせる）。道具そのものを import しないのは、
# 4時間ごとの成績ページから読むため（重い部品や通信の部品を持ち込まない）。
def _points(cost):
    def g(d, arm, start, fee=None):
        return [(k, (t["p"] - (cost if fee is None else fee)) / t["e"] * 100) for k in sorted(d.get("days") or {}) if k >= start
                for t in [((d["days"][k].get("trades") or {}).get(arm))] if t], max(d.get("days") or {}, default=None)
    return g


def _nights(d, arm, start, fee=1.0):
    wd = {"Q1": None, "Q2": (0,), "Q3": (0, 1, 2), "Q4": None}[arm]
    out = []
    for k in sorted(d.get("nights") or {}):
        r, w = d["nights"][k], dt.date.fromisoformat(k).weekday()
        if "e" not in r or k < start or (wd is not None and w not in wd):
            continue
        out.append((k, ((r["e"] - r["x"]) if arm == "Q4" and w == 3 else (r["x"] - r["e"])) / r["e"] * 100 - fee * 100 / r["e"]))
    return out, max(d.get("nights") or {}, default=None)


def _lunch(d, arm, start, fee=0.01):          # fee＝1回の費用（この記録だけ％）
    out = []
    for k in sorted(d.get("days") or {}):
        g, a = d["days"][k]["g"], d["days"][k]["a"]
        if k < start or g == 0 or (arm == "F1" and abs(g) < 0.002):
            continue
        out.append((k, (1 if g > 0 else -1) * a * 100 - fee))
    return out, max(d.get("days") or {}, default=None)


def _calendar(d, arm, start):
    return [(t["sell"], t["net"] * 100) for t in d.get("trades") or [] if t["c"] == arm], (d.get("generated_jst") or "")[:10] or None


def _months(d, arm, start):
    ms = d.get("months") or []
    return [(m["t1"][:10], m["r"] * 100) for m in ms if m["r"] is not None], ms[-1]["t1"][:10] if ms else None


def _day_means(d, arm, start):
    """同じ日に何銘柄も＝その日の平均を1回と数える（yori-forward の r は費用後）"""
    g = {}
    for t in d.get("trades") or []:
        if t["c"] == arm:
            g.setdefault(t["d"], []).append(t["r"])
    return [(k, sum(v) / len(v) * 100) for k, v in sorted(g.items())], max(d.get("days") or {}, default=None)


def _gap_b(d, arm, start):
    out = []
    for k in sorted(d.get("days") or {}):
        n, s = d["days"][k]["g"]["dn3"][:2]
        if n:
            out.append((k, (s / n - 0.001) * 100))
    return out, max(d.get("days") or {}, default=None)


def _disclosure(d, arm, start, root=ROOT):
    import csv
    try:
        with open(os.path.join(root, "intraday-disclosure-forward.csv"), encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
    except OSError:
        return [], None
    g, cost = {}, {"U": 0.001, "D": 0.002}[arm]
    for r in rows:
        if r.get("kind") == arm and str(r.get("ok")) == "1" and r.get("c") and r.get("tc"):
            x = float(r["c"]) - float(r["tc"])
            g.setdefault(r["date"], []).append((x if arm == "U" else -x) - cost)
    return [(k, sum(v) / len(v) * 100) for k, v in sorted(g.items())], max(g, default=None)


def _r_trades(d, arm, start):
    """SW2F：1取引ずつの費用後の R（1R＝1万円）。最後の日＝記録した最後の取引の日"""
    return [(t["d"], t["r"]) for t in d.get("trades") or [] if t["c"] == arm and t["d"] >= start], d.get("last_day")


def _oc(d, arm, start):
    """NR13F：合図の出た日の費用後の％（net は割合）。最後の日＝記録した最後の東証の日"""
    return [(t["d"], t["net"] * 100) for t in d.get("trades") or [] if t["arm"] == arm and t["d"] >= start], max(d.get("days") or {}, default=None)


def _weeks(d, arm, start):
    """WBF：1週に多くても1回・出た日の費用後の％（wb_forward の pnl）。最後の日＝記録した最後の週の金曜"""
    ws = d.get("weeks") or []
    rows = [(w["exit"][:10], w["pnl"]) for w in ws if w.get("status") == "trade" and w["week"] >= start]
    last = (dt.date.fromisoformat(ws[-1]["week"]) + dt.timedelta(days=4)).isoformat() if ws else None
    return rows, last


def _ndx_nights(d, arm, start):
    """NYNF2：ナスダックの夜だけ持つ形・1晩ずつの費用後の％（r は割合）"""
    ns = [x for x in d.get("nights") or [] if x["d"] >= start]
    return [(x["d"], x["r"] * 100) for x in ns], ns[-1]["d"] if ns else None


def _london_us(d, arm, start):
    """LN3F・LN4F・LN5F：組に当てはまった日の費用後の％（r は割合）。最後の日＝見た日の最後"""
    ds = [x["d"] for x in d.get("days") or [] if x["d"] >= start]
    return [(t["d"], t["r"] * 100) for t in d.get("trades") or [] if t["d"] >= start], ds[-1] if ds else None


# 🆕 2026-12-19 デモの観察の腕（PILLAR_PREREG.md「OBD」の O1・O3）の元＝入れ替えで終えない（決まり9 の (b)）。腕を足し引きしたらここも直す
OBS_DEMO = {("nikkei-nr9-forward.json", "A2")}          # 2026-12-22 夜 NR10F の Q4 はデモから外した（OBD 追記②）
READERS = {"nikkei-nyup-forward.json": _points(6), "nikkei-streak-forward.json": _points(6), "nikkei-nr8-forward.json": _points(6),
           "nikkei-nr9-forward.json": _points(14), "nikkei-nr10-forward.json": _nights, "lunch-gap-forward.json": _lunch,
           "calendar-forward.json": _calendar, "carry-index-forward.json": _months, "rebalance-forward.json": _months, "carry-stop-forward.json": _months, "rebalance-stop-forward.json": _months, "bond-month-forward.json": _months, "sw2-forward.json": _r_trades, "yori-forward.json": _day_means,
           "gap-forward.json": _gap_b, "intraday-disclosure-forward.json": _disclosure, "wb-forward.json": _weeks,
           "nikkei-oc-forward.json": _oc, "nasdaq-night-forward.json": _ndx_nights, "london-us-forward.json": _london_us, "both-down-forward.json": _london_us,
           "london-only-forward.json": _london_us}
START = {"nikkei-nyup-forward.json": "2026-12-11", "nikkei-streak-forward.json": "2026-12-11"}     # 記録に数え始めの日が無いもの


def forward_part(f, arm, root=ROOT, after=None, fee=None):
    """登録した日より後の記録 → 1つ分（まだ0回でも、たった月の数は入れる）。読めない記録なら None。
    after＝過去の記録の最後の日。それより後だけを足す（過去の記録と期間が重なる手法で二重に数えない）。
    fee＝1回の費用（円・昼休みの記録だけ％）。日経225を時刻で売買する手法は、番付の中では業者の実際の費用で数える（追記④⑤・前向きの判定の費用は変えない）"""
    d = _load(f, root)
    if f not in READERS or not d:
        return None
    start = (d.get("fwd_start") or START.get(f) or "")[:10]
    rows, last = READERS[f](d, arm, start) if fee is None else READERS[f](d, arm, start, fee)
    if not start or not last:
        return None
    if after and after >= start:
        start, rows = after, [x for x in rows if x[0] > after]
    return part_dated(rows, start, last)


# ─────────────────────────── シグナルの条件・毎日の新しい方法 ───────────────────────────
def real_money(x):
    """実際の値段でのテスト（edge-local-records.json の1行）→ 1か月平均など。単位が R の行は mean、％の行は pct を使う。無ければ None"""
    q = re.match(r"(\d{4}-\d\d-\d\d)〜(\d{4}-\d\d-\d\d)", (x or {}).get("period") or "")
    v = None if not q else x.get("mean") if x.get("unit") == "R" else x.get("pct")
    return None if v is None else combine([part_mean(x["n"], v, q.group(1), q.group(2))], min_n=1)


def method_month(m, today=None, root=ROOT):
    """毎日の新しい方法の比べる数字（円）＝「2018年から＋登録後」と「実際の値段のテスト」（あれば）の1か月平均の少ないほう（追記③）"""
    past = method_money(m, today)
    return compare(past, real_money((_load("edge-local-records.json", root).get("real") or {}).get(m["id"]))) if past else None


def method_money(m, today=None):
    """毎日の新しい方法＝2018年から（確かめる期間）＋登録後。単位は R"""
    c, f = ((m.get("past") or {}).get("confirm") or {}), (m.get("forward") or {})
    reg = (m.get("registered_at") or "")[:10]
    past = part_mean(c.get("n"), c.get("mean"), c.get("from") or "2018-01-01", c.get("to"))
    return combine([past, part_mean(f.get("n"), f.get("avgR"), reg, today or dt.date.today().isoformat())])


_FROZEN = {}


def _universe(h, signals):
    """採点（signal_lab_tracker.pick_data）と同じ銘柄の範囲。同じ記録で何度も呼ぶので1回だけ絞る"""
    import signal_lab_tracker as T
    if _FROZEN.get("of") is not signals:
        _FROZEN.update(of=signals, frozen=T.freeze_universe(signals))
    return T.pick_data(h, _FROZEN["frozen"], signals)


def signal_money(h, signals=None, today=None):
    """シグナルの条件＝登録後・往復の費用を引く。避けるはずの条件（gate）は「全部売買していたら」の額の符号を変えたもの（避けて守れた額）で、
    費用は入れない（避ければ費用も払わないので、入れると効きが無くても費用のぶん得に見える＝PILLAR_PREREG 追記①）。
    signals（signals-log の中身）が無ければ、仮説の一覧にある平均（費用を引く前）で計算し gross=True を付ける"""
    today = today or dt.date.today().isoformat()
    reg = (h.get("registered_at") or "")[:10]
    sign, gross = (-1 if h.get("kind") == "gate" else 1), False
    if signals:
        import signal_lab_sweep as SW
        import signal_lab_verify as SV
        import signal_lab_tracker as T
        # 期限までにどちらにも届かなかったもの（expired）は 0 から費用を引く＝研究日誌の試算（12/14）と同じ
        rows = [(T.fired_date(d), SW.r_used(d, net=sign > 0, itt=True)) for d in _universe(h, signals)
                if (SV.closed(d) or d.get("outcome") == "expired") and SV.match(d, h.get("filter") or {}) and T.fired_date(d) >= reg]
        p = part_dated([(d, sign * r) for d, r in rows if r is not None], reg, today)
    else:
        f = h.get("forward") or {}
        p, gross = part_mean(f.get("n"), None if f.get("avgR") is None else sign * f["avgR"], reg, today), True
    out = combine([p])
    return dict(out, gross=gross) if out else None


# ─────────────────────────── 書き方 ───────────────────────────
def yen(v):
    """+1.2万円／−300円（100円単位）"""
    r = round(v / 100) * 100
    if r == 0:
        return "ほぼ0円"
    s = "+" if r > 0 else "−"
    return f"{s}{abs(v) / 10000:.1f}万円" if abs(r) >= 10000 else f"{s}{abs(r):,.0f}円"


def man(v):
    """100万円→いくら（万円・整数）"""
    return f"{v / 10000:,.0f}万円"


def span(mo):
    """期間の長さの言葉（約5年11か月・約8か月）"""
    m = max(1, round(mo))
    return f"約{m // 12}年{f'{m % 12}か月' if m % 12 else ''}" if m >= 12 else f"約{m}か月"


# ─────────────────────────── 研究の入れ替え：成績の悪い順 ───────────────────────────
LIMIT = 30                   # 🆕 2026-12-19 オーナー「上限を30種類までに決めましょう」＝これを超えた分だけ、成績の悪い順に終える
ONE_KIND = {"sw2-forward.json"}   # 腕が95区画あるが、まとめて1つの登録＝1種類と数える
NEAR_END = 0.9               # 最後の判定まで残り1割以内
MARKS = {"weekly-reversal-forward.json"}     # 記録の kind は forward だが中身は「買わない目印」＝0円
# 番付に載せていない手法（過去の数字で費用後プラスと言えない・過去の数字が無い）。前向きの記録だけで計算する
EXTRA = {("yori-forward.json", "F5"): "前の日に出来高が急に増えた株を寄りで買い、9時30分に売る",
         ("gap-forward.json", "B"): "大きく安く寄った株を寄りで買い、9時30分に売る",
         ("intraday-disclosure-forward.json", "U"): "取引時間中の上方修正を5分あとに買い、引けで売る",
         ("intraday-disclosure-forward.json", "D"): "取引時間中の下方修正を5分あとに売り、引けで買い戻す"}


def _progress(f, d, arm):
    """最後の判定までの進み（0〜1）。分からなければ 0"""
    import verified_list as V
    n, goal = V._count(d, arm), d.get("goal")
    if isinstance(goal, int) and isinstance(n, int):
        return n / goal
    g = str(goal or "")
    m, now = re.search(r"(\d+)営業日で判定", g) or re.search(re.escape(arm) + r" は(\d+)(回|日)", g), re.search(r"いま (\d+)(営業)?日", g)
    if not m or not now:
        return 0.0
    done = n if m.lastindex == 2 and m.group(2) == "回" and isinstance(n, int) else int(now.group(1))
    return done / int(m.group(1))


def pool(root=ROOT, today=None):
    """動いている前向きの腕を全部 → [{"file","arm","name","month","money","real","why"(選ばない理由),"mark"}]（成績の悪い順）"""
    import edge_ranking as E
    import verified_list as V
    today = today or dt.date.today().isoformat()
    cand = {(c["fwd"][0], c["fwd"][1]): c for c in E.CANDIDATES if c.get("fwd")}
    m = E.model(root)
    by_id = {r["id"]: r for r in m["rows"] + m["out"]}
    out = []
    for path in sorted(glob.glob(os.path.join(root, "*-forward.json"))):
        f, d = os.path.basename(path), _load(os.path.basename(path), root)
        arms = [(a, t, d.get("kind") == "marker" or f in MARKS, d.get("verdicts")) for a, t in (d.get("titles") or {}).items()]
        arms += [(a, t, True, d.get("marker_verdicts")) for a, t in (d.get("marker_titles") or {}).items()]
        for arm, title, mark, vd in arms:
            if (vd or {}).get(arm) or V.retired(f, arm) or V.closed(f, arm):
                continue
            c = cand.get((f, arm))
            r = {"file": f, "arm": arm, "name": title, "mark": mark, "money": None, "real": None, "month": None, "why": "",
                 "since": (d.get("registered") or d.get("fwd_start") or START.get(f) or "")[:10], "n": V._count(d, arm)}
            if mark:
                r["month"] = 0.0
            elif c:
                x = by_id.get(c["id"]) or {}
                r.update(name=c["name"], money=x.get("money"), real=x.get("money_real"), month=x.get("month"))
            else:
                r["money"] = combine([forward_part(f, arm, root)])
                r.update(name=EXTRA.get((f, arm), title), month=r["money"] and r["money"]["month"])
            r["why"] = ("過去のデータで確かめた決まり（昇格リスト）の前向き" if c and c.get("plus") else
                        "デモ口座で回している手法の元" if (c and c.get("demo")) or (f, arm) in OBS_DEMO else
                        "今日登録したもの" if r["since"] and r["since"] == today else
                        "最後の判定まで残り1割以内" if _progress(f, d, arm) >= NEAR_END else
                        "まだ計算できない（回数が足りない）" if r["month"] is None else "")
            out.append(r)
    num = lambda n: n if isinstance(n, int) else 0  # noqa: E731
    out.sort(key=lambda r: (r["month"] is None, r["month"] or 0.0, -num(r["n"]) if not r["mark"] else 0, r["since"]))
    return out


def kinds(rows):
    """動いている前向きの種類の数（腕1つ＝1種類・ONE_KIND は記録1つで1種類）"""
    return len({r["file"] if r["file"] in ONE_KIND else (r["file"], r["arm"]) for r in rows})


def main():
    rows = pool()
    print("■ 動いている前向き（100万円からの1か月平均が少ない順・◎＝終える対象になる）")
    for r in rows:
        mon = "—" if r["month"] is None else "0円（売買しない目印）" if r["mark"] else yen(r["month"])
        det = "" if not r["money"] else f"｜{man(r['money']['final'])}・{span(r['money']['months'])}・{r['money']['n']}回・1か月 {yen(r['money']['month'])}"
        det += "" if not r["real"] else f"｜実際の値段 1か月 {yen(r['real']['month'])}（{r['real']['n']}回）"
        print(f"{'  ' if r['why'] else '◎ '}{mon:<12} {r['file']} {r['arm']} {r['name'][:46]}{det}{'｜選ばない：' + r['why'] if r['why'] else ''}")
    k = kinds(rows)
    print(f"\n動いている前向き：{k}種類（上限 {LIMIT}種類）")
    nx = [r for r in rows if not r["why"] and r["file"] not in ONE_KIND][:max(k - LIMIT, 1)]
    if k < LIMIT:
        print(f"→ あと {LIMIT - k}種類まで足せる＝いまは何も終えない")
        return
    print("→ " + ("上限を超えた＝今日終えるもの：" if k > LIMIT else "ちょうど上限＝次に1つ足したら終えるもの：") +
          ("・".join(f"{r['file']} の {r['arm']}（{r['name']}）" for r in nx) or "選べるものが無い＝デモの手法の元を終えてよいかオーナーに聞く"))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
