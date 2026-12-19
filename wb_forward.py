# -*- coding: utf-8 -*-
"""WBF：ポンド豪ドル（GBPAUD）の前の週の高値・安値ブレイク・順張り・ロンドンの時間帯（前向き・PILLAR_PREREG.md「WBF」）。

2026-12-16 オーナー「前向きの検証に登録して進めてください。」（WB1 の結果のあと、読むだけで勝率の高かった形を前向きで確かめる）。
WB1（week_break_lab.py）で、選ぶ期間でも確かめる期間でも平均がプラスだったが、偶然の範囲を出なかった形。
**結果を見たあとで拾った形**なので、ここまでの数字は数えない＝登録した日より後の週だけで判定する。

決まり（WB1 の計算をそのまま使う＝week_break_lab の events・exit_of・in_cell を呼ぶ。変えない）
- ペア GBPAUD・入り方「順張り」・曜日「全部」・時間帯「ロンドン」（合図の足の始まりが日本時間 16〜20時台）
- 利幅 0.25R・損切り 1.0R（R＝前の週の中値の高値−安値）。金曜の NY 15:00 に始まる足の終値で必ず出る
- 約定：買いは買値・売りは売値、逆指値で入る・損切りで出るときは 0.5pips 滑る（WB1 と同じ）
- 値段：Dukascopy の1分足（売値と買値）を1時間足にまとめる（取引量のある分だけ）。WB1 の1時間足とのずれは check で確かめる
- 数える週：2026-12-21（月曜）の週から。1週間に多くても1回
- 記録：週ごとに、合図の有無・向き・入った時刻・出た時刻・理由・費用後の損益（％）。値段そのものは置かない

判定（1回だけ・一度決めたら変えない）
- 取引が 40回 そろったら：費用後の平均がプラスで、t が 1.685 以上（片側 5％・自由度39）→ plus。それ以外 → stop
- 途中で止める：20回の時点で費用後の平均が 0 以下 → stop（見込みなし）

実行: python wb_forward.py check|run   （Actions の wb-forward.yml から・毎週土曜）
⚠️ 出力（wb-forward.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
"""
import argparse
import datetime as dt
import hashlib
import json
import lzma
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import week_break_lab as WB  # noqa: E402

PREREG = "PILLAR_PREREG.md"
CID = "WBF"
CODE_FILES = ("wb_forward.py", "week_break_lab.py", "fx_bars.py", "gold_bars.py")
OUT_JSON, OUT_MD = "wb-forward.json", "wb-forward.md"
PAIR = "GBPAUD"
KIND, DAYS, SESS, TP, SL = "順張り", "全部", "ロンドン", 0.25, 1.0
ARM = "L"
TITLE = ("ポンド豪ドルが前の週の高値（安値）を、日本時間16〜20時台にはじめて抜けたら、その向きに逆指値で入る"
         "（利確は前の週の値幅の0.25倍・損切りは1倍・金曜のNY15時の足で手じまう・費用後）")
FWD_START = dt.date(2026, 12, 21)        # 数える最初の週の月曜
GOAL_N, EARLY_N = 40, 20
T_NEED = 1.685                           # 片側 5％・自由度 39
GIVE_UP_DAYS = 14                        # 値段が取れないまま、週の終わりからこの日数を過ぎたら「欠け」として記録する
ROUNDS, ROUND_PAUSE = 3, 60                 # 取れなかったファイルの取り直し（回数・間の秒）
FRESH_DAYS = 3                           # 金曜の分が空のとき、金曜からこの日数より前なら待つ（それ以降は空のまま数える）
CHECK_WEEK = dt.date(2026, 11, 16)       # check で1時間足と突き合わせる週（WB1 の確かめる期間の中・前向きではない）


# ════════════════ 登録の確かめ ════════════════
def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path=PREREG):
    try:
        raw = open(path, "rb").read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    if code_sha()[:12] not in raw.decode("utf-8"):
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")
    return hashlib.sha256(raw).hexdigest()


# ════════════════ 値段 ════════════════
def minute_frame(raw, day):
    """1日の1分足（伸張後のバイト列・UTC の日）→ [(UTC の分の時刻, o, h, l, c, v)]（取引量のある分だけ）"""
    import fx_bars as FB
    if not raw:
        return []
    a = np.frombuffer(raw, dtype=FB.REC)
    k = FB.point(PAIR)
    t0 = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)
    return [(t0 + dt.timedelta(seconds=int(r["t"])), r["o"] * k, r["h"] * k, r["l"] * k, r["c"] * k, float(r["v"]))
            for r in a if r["v"] > 0]


def hourly(bid_min, ask_min):
    """売値と買値の1分足 → 1時間足の DataFrame（fx_bars.load と同じ列）。売値に取引量のある時間だけ・売値の分に合わせて買値をまとめる"""
    import pandas as pd
    ask = {m[0]: m for m in ask_min}
    rows = {}
    for t, o, h, l, c, v in sorted(bid_min):
        hr = t.replace(minute=0, second=0, microsecond=0)
        a = ask.get(t)
        r = rows.get(hr)
        if r is None:
            rows[hr] = r = {"bo": o, "bh": h, "bl": l, "bc": c, "v": v, "ao": None, "ah": -math.inf, "al": math.inf, "ac": None}
        else:
            r["bh"], r["bl"], r["bc"], r["v"] = max(r["bh"], h), min(r["bl"], l), c, r["v"] + v
        if a is not None:
            if r["ao"] is None:
                r["ao"] = a[1]
            r["ah"], r["al"], r["ac"] = max(r["ah"], a[2]), min(r["al"], a[3]), a[4]
    keep = {k: r for k, r in rows.items() if r["ao"] is not None}
    idx = pd.DatetimeIndex(sorted(keep), tz="UTC") if keep else pd.DatetimeIndex([], tz="UTC")
    cols = ["bo", "bh", "bl", "bc", "v", "ao", "ah", "al", "ac"]
    return pd.DataFrame([[keep[k][c] for c in cols] for k in sorted(keep)], index=idx, columns=cols, dtype=float)


def utc_days(monday):
    """その週（前の週を含む）の値段に要る UTC の日：前の週の日曜〜その週の金曜（土曜は市場が閉じている）"""
    first, last = monday - dt.timedelta(days=8), monday + dt.timedelta(days=4)
    d, out = first, []
    while d <= last:
        if d.weekday() != 5:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def fetch_days(days, getter=None, rounds=ROUNDS, pause=ROUND_PAUSE, sleep=None, log=print):
    """→ ({(向き,日): 伸張後のバイト列}, [取れなかった理由])。getter(向き, 日) はバイト列（無い日は b""）か理由の文字列。
    取れなかったものだけ、間をあけて rounds 回まで取り直す（2026-12-16 の check で1ファイルだけ通信が切れた）"""
    import time
    import gold_bars as G
    get = getter or (lambda side, day: G.get(side, day, sym=PAIR))
    sleep = sleep or time.sleep
    got, todo, errs = {}, [(s, d) for d in days for s in ("BID", "ASK")], {}
    for r in range(rounds):
        if r:
            log(f"  取り直し {r}回目：{len(todo)} ファイル")
            sleep(pause)
        left = []
        for side, day in todo:
            body = get(side, day)
            if isinstance(body, str):
                errs[(side, day)] = body
                left.append((side, day))
                continue
            try:
                got[(side, day)] = lzma.decompress(body) if body else b""
                errs.pop((side, day), None)
            except lzma.LZMAError as e:
                errs[(side, day)] = type(e).__name__
                left.append((side, day))
        todo = left
        if not todo:
            break
    return got, [f"{s} {d}: {e}" for (s, d), e in sorted(errs.items())]


def week_df(monday, got):
    bid, ask = [], []
    for (side, day), raw in got.items():
        (bid if side == "BID" else ask).extend(minute_frame(raw, day))
    df = hourly(bid, ask)
    if df.empty:
        return df
    wk = [WB.week_parts(x.to_pydatetime())[0] for x in df.index]
    want = {monday, monday - dt.timedelta(days=7)}
    return df[[w in want for w in wk]]


# ════════════════ 1週の取引 ════════════════
def week_trade(monday, df):
    """→ その週の記録（合図なしも記録する）。値段そのものは置かない"""
    import fx_bars as FB
    rec = {"week": monday.isoformat(), "bars": int(len(df))}
    if df.empty:
        return dict(rec, status="no_data")
    A = WB.frame(df)
    pip = FB.pip(PAIR)
    evs = [e for e in WB.events(A, pip) if e["week"] == monday and e["kind"] == KIND]
    prev = [i for i, w in enumerate(A["week"]) if w == monday - dt.timedelta(days=7)]
    if len(prev) < WB.MIN_BARS_PREV:
        return dict(rec, status="short_prev_week", prev_bars=len(prev))
    if not evs:
        return dict(rec, status="no_signal")
    ev = evs[0]
    if not WB.in_cell(ev, DAYS, SESS):
        return dict(rec, status="outside", jsth=ev["jsth"], blocked=bool(ev["blocked"]))
    k, px, why = WB.exit_of(A, ev, TP, SL, pip)
    pnl = ev["side"] * (px - ev["fill"]) / ev["fill"] * 100
    return dict(rec, status="trade", side=int(ev["side"]), entry=A["t"][ev["i"]].isoformat(), exit=A["t"][k].isoformat(),
                why=why, R_pips=round(ev["R"] / pip, 1), pnl=round(float(pnl), 6))


def done_weeks(today):
    """数え終えてよい週の月曜（FWD_START から、金曜が今日より前の週）"""
    out, m = [], FWD_START
    while m + dt.timedelta(days=4) < today:
        out.append(m)
        m += dt.timedelta(days=7)
    return out


# ════════════════ 判定 ════════════════
def stats(xs):
    n = len(xs)
    if n < 2:
        return {"n": n, "mean": xs[0] if xs else None, "t": None, "win": None}
    mu = sum(xs) / n
    sd = math.sqrt(sum((x - mu) ** 2 for x in xs) / (n - 1))
    return {"n": n, "mean": mu, "t": (mu / (sd / math.sqrt(n))) if sd > 0 else None, "win": sum(x > 0 for x in xs) / n}


def judge(pnls, today):
    """→ 判定（まだなら None）。決まりどおり 20回の見込み・40回の判定"""
    n = len(pnls)
    if n >= GOAL_N:
        s = stats(pnls[:GOAL_N])
        ok = s["mean"] > 0 and s["t"] is not None and s["t"] >= T_NEED
        return {"status": "plus" if ok else "stop", "decided_on": today, "n": GOAL_N, "mean": s["mean"], "t": s["t"], "win": s["win"],
                "reason": ("費用後もプラスで、偶然では出にくい差" if ok else "40回で、偶然を超える差が見えなかった") +
                          f"（40回・平均 {s['mean']:+.3f}％・勝率 {s['win'] * 100:.0f}％）"}
    if n >= EARLY_N:
        s = stats(pnls[:EARLY_N])
        if s["mean"] <= 0:
            return {"status": "stop", "decided_on": today, "n": EARLY_N, "mean": s["mean"], "t": s["t"], "win": s["win"],
                    "reason": f"20回の時点で費用後の平均が0以下（見込みなしで途中で止めた・平均 {s['mean']:+.3f}％）"}
    return None


def load_out(path=OUT_JSON):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def update(prev, today, getter=None, log=print):
    """前回の記録 → 新しい記録。まだの週だけ値段を取って足す（一度記録した週は書き換えない）"""
    weeks = {w["week"]: w for w in prev.get("weeks") or []}
    for m in done_weeks(today):
        if m.isoformat() in weeks:
            continue
        got, errs = fetch_days(utc_days(m), getter, sleep=(lambda _s: None) if getter else None, log=log)
        fri = m + dt.timedelta(days=4)
        empty = [d for d in utc_days(m) if d.weekday() < 5 and (got.get(("BID", d)) == b"" or got.get(("ASK", d)) == b"")]
        # 取れなかった日がある／金曜の分がまだ空（出たばかりの週は、値段の置き場に載るのが遅れることがある）→ 次の回に取り直す
        if errs or (fri in empty and (today - fri).days < FRESH_DAYS):
            late = (today - fri).days > GIVE_UP_DAYS
            log(f"  {m}: 取れなかった {len(errs)}・空の日 {len(empty)}" + ("→ 欠けとして記録" if late else "→ 次の回に取り直す"))
            if late:
                weeks[m.isoformat()] = {"week": m.isoformat(), "status": "missing", "errors": len(errs), "empty_days": len(empty)}
            continue
        rec = dict(week_trade(m, week_df(m, got)), empty_days=len(empty))   # 祝日などで空の日はそのまま数える（足が足りなければ WB1 の決まりで見送り）
        weeks[rec["week"]] = rec
        log(f"  {m}: {rec['status']}" + (f" {rec['pnl']:+.4f}％ {rec['why']}" if rec["status"] == "trade" else ""))
    ws = sorted(weeks.values(), key=lambda w: w["week"])
    pnls = [w["pnl"] for w in ws if w.get("status") == "trade"]
    verdicts = dict(prev.get("verdicts") or {})
    if ARM not in verdicts:
        v = judge(pnls, today.isoformat())
        if v:
            verdicts[ARM] = v
    return {"kind": "forward", "section": CID, "registered": "2026-12-16", "fwd_start": FWD_START.isoformat(), "unit": "pct",
            "goal": GOAL_N, "titles": {ARM: TITLE}, "progress": {ARM: len(pnls)}, "verdicts": verdicts, "weeks": ws}


# ════════════════ check：1分足からまとめた1時間足と、Dukascopy の1時間足を突き合わせる ════════════════
def check(getter=None, hour_getter=None, log=print):
    """CHECK_WEEK の前の週〜その週で、まとめた1時間足と月の1時間足の高値・安値・終値のずれ（pips）。前向きの数字は見ない"""
    import fx_bars as FB
    import urllib.request
    got, errs = fetch_days(utc_days(CHECK_WEEK), getter, sleep=(lambda _s: None) if getter else None, log=log)
    if errs:
        raise SystemExit(f"🚨 1分足が取れなかった {len(errs)}（{errs[:3]}）")
    mine = week_df(CHECK_WEEK, got)

    def hget(side, y, m):
        import time
        url = FB.URL.format(pair=PAIR, y=y, m0=m - 1, side=side)
        for k in range(5):                   # 2026-12-16 の2回目の check で、月の1時間足の取り込みが通信の切断で止まった
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research)"}), timeout=120) as r:
                    return r.read()
            except OSError as e:
                log(f"  月の1時間足 {side} {y}-{m:02d}：{type(e).__name__}（{k + 1}回目）")
                if k == 4:
                    raise
                time.sleep(30 * (k + 1))
    hget = hour_getter or hget
    parts = {}
    for side in ("BID", "ASK"):
        dfs = [FB.parse(lzma.decompress(hget(side, y, m)), y, m, PAIR) for (y, m) in sorted({(d.year, d.month) for d in utc_days(CHECK_WEEK)})]
        parts[side] = __import__("pandas").concat(dfs)
    ref = parts["BID"].add_prefix("b").join(parts["ASK"][["o", "h", "l", "c"]].add_prefix("a"), how="inner")
    ref = ref[ref["bv"] > 0]
    j = mine.join(ref, how="inner", rsuffix="_ref")
    pip = FB.pip(PAIR)
    diff = {c: float((j[c] - j[c + "_ref"]).abs().max() / pip) for c in ("bh", "bl", "bc", "ah", "al", "ac")}
    out = {"week": CHECK_WEEK.isoformat(), "mine_hours": int(len(mine)), "ref_hours": int(len(ref)), "joined": int(len(j)),
           "max_diff_pips": {k: round(v, 2) for k, v in diff.items()},
           "trade_mine": week_trade(CHECK_WEEK, mine),
           "trade_ref": week_trade(CHECK_WEEK, ref.rename(columns={"bv": "v"})[["bo", "bh", "bl", "bc", "v", "ao", "ah", "al", "ac"]])}
    log(json.dumps(out, ensure_ascii=False, indent=1))
    return out


# ════════════════ 書き出し ════════════════
def render_md(d):
    ws = d.get("weeks") or []
    tr = [w for w in ws if w.get("status") == "trade"]
    v = (d.get("verdicts") or {}).get(ARM)
    L = [f"# WBF ポンド豪ドルの前の週の高値・安値ブレイク（順張り・ロンドン）の前向き", "",
         f"- 生成: {d.get('generated_jst', '—')}　事前登録の指紋: `{d.get('prereg_sha256', '—')}`　道具の指紋: `{d.get('code_sha', '—')[:12]}`",
         f"- 決まり: {TITLE}", f"- 数え始め: {FWD_START}（月曜）の週から・{GOAL_N}回で1回だけ判定（{EARLY_N}回で平均が0以下なら途中で止める）",
         f"- 数えた週 {len(ws)}・取引 {len(tr)}回", ""]
    if v:
        L += [f"**判定（{v['decided_on']}）：{'✅ 費用後プラス' if v['status'] == 'plus' else '⏹ ストップ'}**　{v['reason']}", ""]
    else:
        L += ["途中の平均は出さない（回数だけ）。", ""]
    L += ["| 週（月曜） | 結果 |", "|---|---|"]
    for w in ws[-12:]:
        L.append(f"| {w['week']} | {'取引あり（' + w['why'] + '）' if w.get('status') == 'trade' and v else '取引あり' if w.get('status') == 'trade' else w.get('status')} |")
    L += ["", "⚠️ 研究の記録で、投資助言ではありません。"]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("check", "run"))
    a = ap.parse_args(argv)
    sha = check_registered()
    if a.mode == "check":
        check()
        return 0
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    d = update(load_out(), now.date())
    d.update(generated_jst=now.strftime("%Y-%m-%dT%H:%M+09:00"), prereg_sha256=sha, code_sha=code_sha())
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write(render_md(d))
    print(f"WBF: 取引 {d['progress'][ARM]}回・判定 {(d['verdicts'].get(ARM) or {}).get('status', 'まだ')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
