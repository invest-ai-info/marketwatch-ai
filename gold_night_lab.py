# -*- coding: utf-8 -*-
"""GN1 金（XAUUSD）の時間帯の癖：Q1＝アジアの時間だけ買って持つ（NY 19:00 に買い、次の日のロンドン 10:30 の前に売る）／
Q2＝ロンドンの午前と午後の値決めの間だけ売って持つ（ロンドン 10:30 に売り、15:00 の前に買い戻す）は、
費用（1回 0.30ドル）のあとも残るか（2016〜2026年・1回だけ・1分足）。

2026-12-15 オーナー「自動売買で効きそうな新しい手法を考えてください」→ 候補①「金の夜持ち」→「おすすめ通りに登録して進めてください」。
決まりは PILLAR_PREREG.md「GN1」と下の定数に固定（この道具と部品 nikkei_overnight_lab.py・nikkei_random_lab.py を合わせた指紋が
登録の文に無ければ数えない）。

値段＝Dukascopy の XAUUSD（金の現物・ドル）の1分足・売値を UTC の日ごとに丸ごと（日〜金曜）取り、1日 1440本
  （値の無い分は空のまま＝埋めない）の置き場 xau-bars/<年>.npz にする。
時刻＝ニューヨークとロンドンのその土地の時刻（夏時間は zoneinfo が決める）。
  Q1：入る値＝NY 19:00〜19:14 で最初に値が動いた1分足の始値（NY 17:00 の切り替わり＝スワップの時刻と 18:00 の再開のあと）／
      出る値＝次の日のロンドン 10:15〜10:29 で最後に値が動いた1分足の終値。晩＝NY の日・月〜木と日曜（金・土は入らない）。
  Q2：入る値＝ロンドン 10:30〜10:44 で最初に動いた足の始値（売り）／出る値＝同じ日の 14:45〜14:59 で最後に動いた足の終値。月〜金。
  どちらも NY 17:00 をまたがない＝スワップを払わない。値が動いた足＝取引量が 0 より大きいか、高値が安値より上の足。

実行（Actions の gold-night-lab.yml から・手動）:
  python gold_night_lab.py prep --year 2016 [--budget-min 160]   その年の1分足を取り、そろったら xau-bars/2016.npz を作る
  python gold_night_lab.py check --bars xau-bars    件数と値のある時刻だけ（損益は出さない）
  python gold_night_lab.py run --bars xau-bars      1回だけ数えて判定（同じ道具の check のあと）
⚠️ 出力（gold-night-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from zoneinfo import ZoneInfo

import numpy as np

import nikkei_overnight_lab as L
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "GN1"
CODE_FILES = ("gold_night_lab.py", "nikkei_overnight_lab.py", "nikkei_random_lab.py")
OUT_JSON, OUT_MD = "gold-night-lab.json", "gold-night-lab.md"
SYM = "XAUUSD"
FIRST, LAST = dt.date(2016, 1, 4), dt.date(2026, 11, 30)   # ロンドンの日（出る日）の範囲
YEARS = tuple(range(FIRST.year, LAST.year + 1))
UTC = dt.timezone.utc
NY, LON = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
Q1_IN = (19, 0)            # NY の時刻：ここから 15分の中で最初に動いた足の始値で買う
Q1_OUT = (10, 30)          # ロンドンの時刻：この前の 15分の中で最後に動いた足の終値で売る
Q2_IN = (10, 30)           # ロンドン：ここから 15分の中で最初に動いた足の始値で売る
Q2_OUT = (15, 0)           # ロンドン：この前の 15分の中で最後に動いた足の終値で買い戻す
SPAN = 15
COST = 0.30                # 1回（入って出る）の費用（ドル／1オンス）＝BigBoss の金の売り買いの差の控え 0.24ドルに余裕を足した
COST_READ = (0.0, 0.24, 0.50, 1.00)
MIN_N = 1000
ALPHA = 0.025              # 問いが2つ＝0.05÷2
MAX_MISSING = 0.02         # 市場が開いていた回のうち、入る値か出る値が無い回の割合の上限（result_audit の A10 と同じ）
MAX_CLOSED = 0.03          # 「市場が休み」とした回の割合の上限（多すぎればデータの欠け）
PRICE_OK = (900.0, 6000.0)
N_BOOT, SEED = 10000, 20261215
BLOCKS = ((dt.date(2016, 1, 1), dt.date(2020, 1, 1), "2016〜19"), (dt.date(2020, 1, 1), dt.date(2024, 1, 1), "2020〜23"),
          (dt.date(2024, 1, 1), dt.date(2027, 1, 1), "2024〜26"))
QS = ("Q1", "Q2")
SIDE = {"Q1": 1, "Q2": -1}
TITLES = {
    "Q1": "金（XAUUSD）：ニューヨーク 19:00 に買い、次の日のロンドン 10:30 の前に売る（アジアの時間だけ持つ・日曜と月〜木の晩・"
          f"スワップの時刻をまたがない・費用 {COST:.2f}ドル／回）は費用後プラスか（2016〜2026年・1回だけ）",
    "Q2": "金（XAUUSD）：ロンドン 10:30 に売り、同じ日の 15:00 の前に買い戻す（午前と午後の値決めの間だけ売って持つ・月〜金・"
          f"費用 {COST:.2f}ドル／回）は費用後プラスか（2016〜2026年・1回だけ）",
}
WD_JA = "月火水木金土日"
# 読むだけ：1晩を分ける（NY の日 d が月〜木の晩だけ）。名前 → (土地, 日のずれ, 時, 分, first／last)
LEG_POINTS = {"PM0": (LON, 0, 15, 0, "last"), "C17": (NY, 0, 17, 0, "last"), "E": (NY, 0, 19, 0, "first"),
              "X": (LON, 1, 10, 30, "last"), "PM1": (LON, 1, 15, 0, "last")}
LEGS = (("前のロンドン 15:00 → NY 17:00 の前", "PM0", "C17"), ("NY 17:00 の前 → 19:00（切り替わりをまたぐ＝スワップがかかる）", "C17", "E"),
        ("NY 19:00 → 次のロンドン 10:30（主 Q1）", "E", "X"), ("ロンドン 10:30 → 15:00（Q2 の逆＝買いの向き）", "X", "PM1"),
        ("ただ持つ：ロンドン 15:00 → 次の 15:00", "PM0", "PM1"))


# ════════════════════ 値段（Dukascopy の1分足・UTC の日ごとに丸ごと） ════════════════════

def utc_days(year):
    """その年の UTC の日（日〜金曜）。最初の晩（日曜）の入る値は FIRST の前の日のファイルにある"""
    d, end, out = max(dt.date(year, 1, 1), FIRST - dt.timedelta(days=1)), min(dt.date(year, 12, 31), LAST), []
    while d <= end:
        if d.weekday() != 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def prep(year, raw="xau-raw", bars="xau-bars", workers=6, budget_min=None, log=print, getter=None):
    """その年の1分足を取り（取った分は raw に残る＝次の実行で続きから）、全部そろったら xau-bars/<年>.npz を作る"""
    import concurrent.futures as cf
    import time
    import gold_bars as G
    if os.path.exists(L.bars_path(bars, year)):
        log(f"{year}: 置き場にある")
        return 0
    days = utc_days(year)
    todo = [d for d in days if not os.path.exists(L.raw_path(raw, d))]
    log(f"{year}: 取る {len(todo)} ファイル（全部で {len(days)}）")
    get = getter or (lambda d: G.get("BID", d, sym=SYM))
    errs, t0 = [], time.monotonic()

    def one(d):
        if budget_min is not None and (time.monotonic() - t0) / 60 > budget_min:
            return d, "時間切れ（予算）"
        return d, get(d)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for i, (d, body) in enumerate(ex.map(one, todo), 1):
            if isinstance(body, str):
                errs.append(f"{d}: {body}")
                continue
            G.save(raw, "BID", d, body)
            if i % 50 == 0:
                log(f"  {i}/{len(todo)} 失敗 {len(errs)} {(time.monotonic() - t0) / 60:.1f}分")
    if errs:
        log("\n".join(errs[:5]))
        log(f"⏸ {year}: 残り {len(errs)} ファイル（取った分は残る・もう一度回す）")
        return 0
    L.build_year(year, raw, bars, days, log)
    return 0


# ════════════════════ 時刻と回 ════════════════════

def at(tz, d, hm):
    """その土地の日 d の hm（時, 分）→ UTC の時刻"""
    return dt.datetime(d.year, d.month, d.day, hm[0], hm[1], tzinfo=tz).astimezone(UTC)


def _cell(g, t):
    k = g.pos.get(N.ymd(t.date()))
    return (None, None) if k is None else (k, t.hour * 60 + t.minute)


def first_live(g, t0, span=SPAN):
    """UTC の時刻 t0 から span 分の中で最初に動いた足 → (始値, その足の時刻) か None"""
    for x in range(span):
        t = t0 + dt.timedelta(minutes=x)
        k, m = _cell(g, t)
        if k is not None and g.live[k, m]:
            return float(g.B["o"][k, m]), t
    return None


def last_live(g, t0, span=SPAN):
    """UTC の時刻 t0 より前 span 分の中で最後に動いた足 → (終値, その足の時刻) か None"""
    for x in range(1, span + 1):
        t = t0 - dt.timedelta(minutes=x)
        k, m = _cell(g, t)
        if k is not None and g.live[k, m]:
            return float(g.B["c"][k, m]), t
    return None


def any_live(g, t0, t1):
    """UTC の t0 から t1 の前までに動いた足が1本でもあるか"""
    t = t0
    while t < t1:
        day0 = dt.datetime(t.year, t.month, t.day, tzinfo=UTC)
        end = min(t1, day0 + dt.timedelta(days=1))
        k = g.pos.get(N.ymd(t.date()))
        lo, hi = int((t - day0).total_seconds() // 60), int((end - day0).total_seconds() // 60)
        if k is not None and g.live[k, lo:hi].any():
            return True
        t = end
    return False


def slots(q):
    """問いの回の一覧 → [(入る日〔その土地の日〕, 出る日〔ロンドンの日〕)]"""
    out, d = [], FIRST - dt.timedelta(days=1)
    while d <= LAST:
        if q == "Q1":
            x = d + dt.timedelta(days=1)
            if d.weekday() in (6, 0, 1, 2, 3) and FIRST <= x <= LAST:
                out.append((d, x))
        elif d.weekday() < 5 and FIRST <= d <= LAST:
            out.append((d, d))
        d += dt.timedelta(days=1)
    return out


def measure(g, q):
    """回ごとに入る値・出る値（(値, 足の時刻) か None）と、市場が休みか（出る日のロンドンの朝に動いた足が1本も無い）"""
    rows = []
    for d, x in slots(q):
        if q == "Q1":
            t_in, t_out = at(NY, d, Q1_IN), at(LON, x, Q1_OUT)
            E, X = first_live(g, t_in), last_live(g, t_out)
            closed = not any_live(g, at(LON, x, (0, 0)), at(LON, x, (12, 0)))
        else:
            t_in, t_out = at(LON, d, Q2_IN), at(LON, d, Q2_OUT)
            E, X = first_live(g, t_in), last_live(g, t_out)
            closed = not any_live(g, at(LON, d, (8, 0)), at(LON, d, (16, 0)))
        rows.append({"q": q, "d": d, "n": x, "E": E, "X": X, "closed": closed})
    return rows


def counted(rows):
    return [r for r in rows if not r["closed"] and r["E"] is not None and r["X"] is not None]


def pnl(rows, q):
    """費用前の値幅（ドル・向きを入れた）と入った値"""
    s = SIDE[q]
    return np.array([s * (r["X"][0] - r["E"][0]) for r in rows], float), np.array([r["E"][0] for r in rows], float)


def ctx_sha(M):
    s = "|".join(f"{r['q']},{r['d']},{int(r['closed'])},{int(r['E'] is not None)},{int(r['X'] is not None)}" for q in QS for r in M[q])
    return hashlib.sha256(s.encode()).hexdigest()[:12]


# ════════════════════ check（件数と値のある時刻だけ・損益は出さない） ════════════════════

def coverage(rows):
    op = [r for r in rows if not r["closed"]]
    ok = counted(rows)
    miss = [r for r in op if r["E"] is None or r["X"] is None]
    q = rows[0]["q"] if rows else "Q1"
    t_in = lambda r: at(NY, r["d"], Q1_IN) if q == "Q1" else at(LON, r["d"], Q2_IN)      # noqa: E731
    t_out = lambda r: at(LON, r["n"], Q1_OUT) if q == "Q1" else at(LON, r["n"], Q2_OUT)  # noqa: E731
    return {"slots": len(rows), "closed": len(rows) - len(op), "closed_ratio": (len(rows) - len(op)) / len(rows) if rows else None,
            "open": len(op), "both": len(ok), "no_entry": sum(r["E"] is None for r in op), "no_exit": sum(r["X"] is None for r in op),
            "missing_ratio": len(miss) / len(op) if op else None,
            "closed_examples": [r["n"].isoformat() for r in rows if r["closed"]][:12],
            "missing_examples": [r["d"].isoformat() for r in miss][:12],
            "entry_minutes_after": L._hist([int((r["E"][1] - t_in(r)).total_seconds() // 60) for r in ok]),
            "exit_minutes_before": L._hist([int((t_out(r) - r["X"][1]).total_seconds() // 60) for r in ok]),
            "entry_utc_hours": L._hist([r["E"][1].hour for r in ok]),
            "blocks": {lab: sum(a <= r["n"] < b for r in ok) for a, b, lab in BLOCKS},
            "price_median": float(np.median([r["E"][0] for r in ok])) if ok else None}


def check_stops(cov):
    s = []
    for q in QS:
        c = cov[q]
        if not (PRICE_OK[0] <= (c["price_median"] or 0) <= PRICE_OK[1]):
            s.append(f"{q}: 値段の中央値 {c['price_median']} が {PRICE_OK[0]:,.0f}〜{PRICE_OK[1]:,.0f} ドルの外")
        if c["closed_ratio"] is None or c["closed_ratio"] > MAX_CLOSED + 1e-12:
            s.append(f"{q}: 市場が休みとした回の割合 {c['closed_ratio']}＞{MAX_CLOSED:.0%}")
        if c["missing_ratio"] is None or c["missing_ratio"] > MAX_MISSING + 1e-12:
            s.append(f"{q}: 市場が開いていたのに入る値か出る値が無い割合 {c['missing_ratio']}＞{MAX_MISSING:.0%}")
        if c["both"] < MIN_N:
            s.append(f"{q}: 数えられる回 {c['both']}＜{MIN_N}")
        if any(n == 0 for n in c["blocks"].values()):
            s.append(f"{q}: 回が1つも無い時期がある {c['blocks']}")
    return s


# ════════════════════ 数える（run だけ） ════════════════════

def verdict(q, s, blocks):
    unit = "晩" if q == "Q1" else "日"
    if s["n"] < MIN_N:
        return "stop", f"✕ 数えられる回が {s['n']}＜{MIN_N}"
    if s["mean"] <= 0:
        return "stop", f"✕ 費用後マイナス（{s['pts']:+.2f}ドル／{unit}・{s['mean']:+.4f}％）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（費用後 {s['pts']:+.2f}ドル／{unit}・{s['mean']:+.4f}％・t {s['t']:.2f}・片側 p {s['p']:.3f}≧{ALPHA}）"
    neg = [k for k, b in blocks.items() if not (b["n"] > 0 and b["mean"] is not None and b["mean"] > 0)]
    if neg:
        return "stop", f"✕ 時期でそろわない（{'・'.join(neg)} が費用後プラスでない・全体は t {s['t']:.2f}）"
    return "plus", (f"✅ 残っている（費用後 {s['pts']:+.2f}ドル／{unit}・{s['mean']:+.4f}％・t {s['t']:.2f}・片側 p {s['p']:.4f}・3つの時期ともプラス）"
                    "＝過去のデータで1回数えただけ。数え直しの関門と前向き GN1F で確かめる")


def legs_table(g):
    """読むだけ：月〜木の晩を5つの時刻で分ける（同じ晩だけ・費用前・ドルと％）"""
    rows = []
    for d, x in slots("Q1"):
        if d.weekday() > 3:
            continue
        pt = {}
        for name, (tz, off, hh, mm, how) in LEG_POINTS.items():
            t = at(tz, d + dt.timedelta(days=off), (hh, mm))
            pt[name] = (first_live if how == "first" else last_live)(g, t)
        if all(v is not None for v in pt.values()):
            rows.append(pt)
    out = {"n": len(rows)}
    for label, a, b in LEGS:
        p = np.array([r[b][0] - r[a][0] for r in rows])
        e = np.array([r[a][0] for r in rows])
        out[label] = L.stat(p, e, 0.0)
    return out


def tables(rows, q):
    p, e = pnl(rows, q)
    T = {"cost": {f"{c:g}": L.stat(p, e, c) for c in sorted(set(COST_READ + (COST,)))}, "weekday": {}, "year": {}}
    for w in range(7):
        m = np.array([r["d"].weekday() == w for r in rows], bool)
        if m.any():
            T["weekday"][WD_JA[w]] = L.stat(p[m], e[m], COST)
    for y in YEARS:
        m = np.array([r["n"].year == y for r in rows], bool)
        T["year"][str(y)] = L.stat(p[m], e[m], COST)
    T["risk"] = L.risk([{"d": r["n"]} for r in rows], p, e, COST)
    T["month_ci"] = L.month_ci(p, e, [r["n"].strftime("%Y-%m") for r in rows], COST, N_BOOT, SEED)
    return T


def audit_rows(rows, q):
    p, e = pnl(rows, q)
    iso = lambda t: t.strftime("%Y-%m-%dT%H:%M:%S+00:00")  # noqa: E731
    out = []
    for r, pp, ee in zip(rows, p, e):
        ent, ext = r["E"][1], r["X"][1] + dt.timedelta(minutes=1)
        gross = round(float(pp) / float(ee) * 100, 6)
        c = round(COST / float(ee) * 100, 6)
        out.append({"study": f"{CID}-{q}", "market": "commodity", "symbol": SYM, "side": SIDE[q], "signal_time": iso(ent),
                    "entry_time": iso(ent), "exit_time": iso(ext), "entry_price": round(float(ee), 3),
                    "exit_price": round(float(r["X"][0]), 3), "unit": "pct", "gross": gross, "cost": c, "net": round(gross - c, 6),
                    "exit_reason": "TIME", "period": next(lab for a, b, lab in BLOCKS if a <= r["n"] < b)})
    return out


# ════════════════════ check・run ════════════════════

def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    if code_sha()[:12] not in text:
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def evaluate(mode, g, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None, log=print):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    M = {q: measure(g, q) for q in QS}
    cov = {q: coverage(M[q]) for q in QS}
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回あたりの費用後の損益率（％・入った値に対して）。表にはドル（1オンス）も並べる",
            "source": "Dukascopy の1分足（XAUUSD＝金の現物・売値）をニューヨークとロンドンの時刻で読む",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "ctx_sha": ctx_sha(M), "data": f"{FIRST}〜{LAST}（出る日）・UTC の日ごとに丸ごとの1分足", "titles": dict(TITLES)}
    if mode == "check":
        stops = check_stops(cov)
        base.update(stage="check_stopped" if stops else "checked", stops=stops,
                    counts={"coverage": cov, "dukascopy_days": int(len(g.B["dates"]))})
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != base["ctx_sha"]:
        raise SystemExit("🚨 回の並びか値のある回が check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    import result_audit as RA
    res, ver, fps, flags = {}, {}, [], []
    frac = lambda x: None if x is None else round(x / 100, 7)  # noqa: E731  検証済みリストは割合で持つ
    for q in QS:
        rows = counted(M[q])
        ctx = RA.Context(kind="trade", one_at_a_time=True, missing_ratio=cov[q]["missing_ratio"])
        try:
            aud = RA.gate(audit_rows(rows, q), ctx, f"{CID}-{q}", root=root, waivers=waivers)
        except RA.AuditError as ex:
            base.update(stage="audit_stopped", note=f"{q}: {ex}")
            write(base, out_json, out_md)
            return base
        fps.append(aud["fingerprint"][:12])
        flags += [f"{q}:{f['check']}" for f in aud["findings"]]
        p, e = pnl(rows, q)
        s = L.stat(p, e, COST)
        blocks = {}
        for a, b, lab in BLOCKS:
            m = np.array([a <= r["n"] < b for r in rows], bool)
            blocks[lab] = L.stat(p[m], e[m], COST)
        status, reason = verdict(q, s, blocks)
        T = tables(rows, q)
        res[q] = {"main": s, "blocks": blocks, "tables": T}
        ver[q] = {"status": status, "decided_on": now.date().isoformat(), "n": s["n"], "mean": frac(s["mean"]),
                  "lo": frac(T["month_ci"][0]), "hi": frac(T["month_ci"][1]), "pts": s["pts"], "t": s["t"], "p": s["p"], "reason": reason}
    res["legs"] = legs_table(g)
    base.update(stage="done", audit_fingerprint="・".join(fps), audit_flags=flags, result=res, verdicts=ver)
    write(base, out_json, out_md)
    return base


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _f(x, fmt="{:+.4f}"):
    return "—" if x is None else fmt.format(x)


def _row(label, s):
    return (f"| {label} | {s['n']} | {_f(s['gross_pts'], '{:+.2f}')} | {_f(s['pts'], '{:+.2f}')} | {_f(s['mean'])} | "
            f"{_f(s['t'], '{:.2f}')} | {_f(s['p'], '{:.3f}')} | {_f(s['win'], '{:.0%}')} |")


HEAD = "| | 回 | 費用前（ドル） | 費用後（ドル） | 費用後（％） | t | 片側 p | 勝ち |\n|---|---|---|---|---|---|---|---|"


def render_md(d):
    out = [f"# GN1 金（XAUUSD）の時間帯の癖：アジアの時間の買い・ロンドンの値決めの間の売り（{d.get('stage')}）", ""]
    out += [f"- {q}：{t}" for q, t in d["titles"].items()]
    out += [f"- 値段：{d['source']}", f"- 作った時刻：{d['generated_jst']}・道具の指紋 `{d['code_sha256'][:12]}`",
            "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    if d.get("stage") in ("checked", "check_stopped"):
        out += ["## check（件数と値のある時刻だけ・損益は出さない）", "", f"- Dukascopy の UTC の日 {d['counts'].get('dukascopy_days')}"]
        for q, c in d["counts"]["coverage"].items():
            out += [f"- **{q}**：回 {c['slots']}・市場が休み {c['closed']}（{_f(c['closed_ratio'], '{:.2%}')}）・開いていた {c['open']}・"
                    f"数えられる **{c['both']}**・入る値が無い {c['no_entry']}・出る値が無い {c['no_exit']}・無い割合 {_f(c['missing_ratio'], '{:.2%}')}",
                    f"  - 3つの時期 {c['blocks']}・入る値の中央値 {_f(c['price_median'], '{:,.1f}')}ドル",
                    f"  - 入る値を取った足（決めた時刻の何分後）{c['entry_minutes_after']}・出る値を取った足（何分前）{c['exit_minutes_before']}",
                    f"  - 入る足の UTC の時 {c['entry_utc_hours']}・休みの例 {', '.join(c['closed_examples'][:8])}・無い例 {', '.join(c['missing_examples'][:8])}"]
        if d.get("stops"):
            out += ["", "## 🚨 check で止まった（run は数えない）", ""] + [f"- {s}" for s in d["stops"]]
        return "\n".join(out) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(out + [f"## 🚨 点検で止まった：{d.get('note')}"]) + "\n"
    out += ["## 判定（1回だけ）", ""] + [f"- **{q}：{v['reason']}**" for q, v in d["verdicts"].items()]
    out += ["", f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}"]
    for q in QS:
        r = d["result"][q]
        T = r["tables"]
        out += ["", f"## {q}：主（費用 {COST:.2f}ドル）と3つの時期", "", HEAD, _row("全部", r["main"])]
        out += [_row(k, s) for k, s in r["blocks"].items()]
        out += ["", f"- 月を単位に引き直した費用後の平均の 95％の幅（読むだけ）：{_f(T['month_ci'][0])}〜{_f(T['month_ci'][1])}％", "",
                f"### {q} 読むだけ：費用を変える", "", HEAD] + [_row(f"{k}ドル", s) for k, s in T["cost"].items()]
        out += ["", f"### {q} 読むだけ：曜日（入る日）と年", "", HEAD] + [_row(f"{k}曜", s) for k, s in T["weekday"].items()]
        out += [_row(k, s) for k, s in T["year"].items()]
        rk = T["risk"]
        out += ["", f"### {q} 読むだけ：損の大きさ（1オンス・費用後）", "",
                "- いちばん悪い5回：" + "・".join(f"{x['date']} {x['pct']:+.2f}％（{x['pts']:+.1f}ドル）" for x in rk["worst"]),
                f"- −2％より悪い回 {rk['loss_2pct']}・合計 {rk['sum_pts']:+,.1f}ドル・いちばん深い落ち込み {rk['max_dd_pts']:,.1f}ドル・続けて負けた回の最長 {rk['max_losing_streak']}"]
    lg = d["result"]["legs"]
    out += ["", f"## 読むだけ：1日を分ける（月〜木の同じ {lg['n']}晩・費用前・スワップは入れていない）", "", HEAD]
    out += [_row(k, s) for k, s in lg.items() if k != "n"]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["prep", "check", "run"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--budget-min", type=float)
    ap.add_argument("--raw", default="xau-raw")
    ap.add_argument("--bars", default="xau-bars")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    if a.mode == "prep":
        if a.year is None:
            ap.error("prep は --year が要る")
        return prep(a.year, raw=a.raw, bars=a.bars, budget_min=a.budget_min, log=lambda s: print(s, flush=True))
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    d = evaluate(a.mode, L.load_grid(a.bars), waivers=w, log=lambda s: print(s, flush=True))
    print(f"{CID} {d.get('stage')}")
    for q, v in (d.get("verdicts") or {}).items():
        print(q, v["reason"])
    if d.get("stops"):
        print("止まった：" + "／".join(d["stops"]))
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
