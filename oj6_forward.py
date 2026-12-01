# -*- coding: utf-8 -*-
"""OJ6F 決まりの紙 v6 の押し目を、機械が毎日（月〜木）の5分足で探して紙の上で数える前向き（PILLAR_PREREG.md「OJ」追記⑰と続き）。

2026-12-01 オーナー「登録に進む」→ 数え方は「両方」（取引の記録＋機械の前向き）。決まりの部品は oj6.py（OJ5 の道具の写し＋v6 の9つ）。
- データ：Dukascopy の1分足（ドル円・ユーロ円・ポンド円の売値と買値）→ 5分足（OJ5 の C・B と同じ作り方）。
  費用＝足の始まりの1分の「買値−売値」（下限 ドル円 1.1・ユーロ円 1.4・ポンド円 1.6pips＝OJ5 と同じ）。買いは入るときに・売りは出るときに払う
- 発表：サイトの指標カレンダー（economic-events.json）。そのペアか all に当たる発表の60分前〜30分後は入らない・5分前に手じまう
- 数える日：数え始め（START）から、日本時間の月〜木。その日の 20:55 の足まで3ペアともそろってから数える（そろわなければ次の朝にもう一度・
  5日待っても無ければ「足が取れなかった日」で数えない）。**一度数えた日は数え直さない**。それより前の日（2010〜2026年の過去）は数えない
- 判定：150回に届いた日に1回だけ（費用後の平均の95%の幅〔日本時間の日ごとに10,000回引き直す〕の下限＞0 → オーナーに諮る／ほか → ストップ）。
  **途中の平均は出さない**（回数と出口の内訳だけ）
⚠️ 道具の指紋（oj6.py・このファイル）と数え始めの日が PILLAR_PREREG.md に無ければ数えない（登録のあとで道具が変わっていたら止まる）。
⚠️ 出力（oj6-forward.json・.md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

  python oj6_forward.py            （まだ数えていない日を数える＝Actions の oj6-forward.yml が毎朝回す）
  python oj6_forward.py status
"""
import argparse
import datetime as dt
import hashlib
import json
import lzma
import os
import sys
import tempfile

import numpy as np
import pandas as pd

import oj6

HERE = os.path.dirname(os.path.abspath(__file__))
START = "2026-12-02"                                               # 数え始め（追記⑰の続きを main に入れた日の次の取引日）
GOAL = 150
ALPHA, N_BOOT, SEED = 0.05, 10000, 20261201
CID = "OJ6"
OUT_JSON, OUT_MD = "oj6-forward.json", "oj6-forward.md"
PREREG, CAL = "PILLAR_PREREG.md", "economic-events.json"
LOOKBACK = 4                                                       # EMA を温めるため、その日の4日前（UTC）から取る
WAIT_DAYS = 5                                                      # 足がそろわない日を待つ日数
READY_MIN = 20 * 60 + 55                                           # その日の 20:55 の足まで3ペアともあれば数える
POINT = 0.001                                                      # Dukascopy の円のペアの整数 × 0.001 ＝円
SANE = {"USDJPY": (80.0, 250.0), "EURJPY": (90.0, 280.0), "GBPJPY": (100.0, 330.0)}   # 売値の中央値がこの外なら単位の取り違え＝数えない
REC = np.dtype([("t", ">u4"), ("o", ">u4"), ("c", ">u4"), ("l", ">u4"), ("h", ">u4"), ("v", ">f4")])
TITLE = ("決まりの紙 v6 の押し目：ドル円・ユーロ円・ポンド円の3つが10分以内にそろって東京の線を抜け、抜けた足を含む15分足から3本が同じ向きで終わり、"
         "抜けて90分までの初めての50%の押しで、直近の安値（高値）を更新した押しのときだけ、ユーロポンドで強いほうへ入る"
         "（MA の近くでは終値まで損切りを待つ・MA の近くで1回だけ買い増す・どちらかの端で利確・5分足・Dukascopy・2026-12-02 からの前向き・150回で1回だけ判定）")


# ════════════════════ 日の選び方 ════════════════════

def target_days(today, start, done):
    """数え始めから、今日（日本時間）より前の月〜木で、まだ数えていない日"""
    d, out = dt.date.fromisoformat(start), []
    while d < today:
        if d.weekday() < 4 and d.isoformat() not in done:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def utc_days(day):
    """その日（日本時間）を数えるのに取る UTC の日（4日前から・土曜は市場が閉じている）"""
    d = dt.date.fromisoformat(day)
    return [x.isoformat() for x in (d - dt.timedelta(days=k) for k in range(LOOKBACK, -1, -1)) if x.weekday() != 5]


# ════════════════════ Dukascopy の1分足 → 5分足（OJ5 の C・B と同じ作り方） ════════════════════

def parse_day(body, day):
    """伸張後のバイト列 → UTC の1分足（o h l c v）"""
    cols = ["o", "h", "l", "c", "v"]
    if not body:
        return pd.DataFrame(columns=cols, dtype=float)
    if len(body) % REC.itemsize:
        raise ValueError(f"{day}：長さ {len(body)} が {REC.itemsize} の倍数でない")
    a = np.frombuffer(body, dtype=REC)
    idx = pd.Timestamp(day.isoformat(), tz="UTC") + pd.to_timedelta(a["t"].astype(np.int64), unit="s")
    return pd.DataFrame({"o": a["o"] * POINT, "h": a["h"] * POINT, "l": a["l"] * POINT, "c": a["c"] * POINT, "v": a["v"].astype(float)}, index=idx)


def join_sides(b, a):
    """売値と買値の両方がそろい、どちらかの量が0より大きい1分足 → bo bh bl bc ao"""
    if not len(b) or not len(a):
        return pd.DataFrame(columns=["bo", "bh", "bl", "bc", "ao"], dtype=float)
    j = b.join(a, how="inner", lsuffix="_b", rsuffix="_a")
    j = j[(j["v_b"] > 0) | (j["v_a"] > 0)]
    return pd.DataFrame({"bo": j["o_b"], "bh": j["h_b"], "bl": j["l_b"], "bc": j["c_b"], "ao": j["o_a"]}, index=j.index)


def to_5m(m, floor):
    """1分足 → UTC の5分足（売値の open high low close・so＝最初の1分の買値の始値−売値の始値。floor より小さければ floor）"""
    m = m.sort_index()
    m = m[~m.index.duplicated(keep="first")]
    if not len(m):
        return pd.DataFrame(columns=["open", "high", "low", "close", "so"], dtype=float)
    key = np.asarray(m.index.floor("5min"))
    codes = pd.factorize(key)[0]
    first = np.r_[0, np.flatnonzero(np.diff(codes)) + 1]
    last = np.r_[first[1:] - 1, len(codes) - 1]
    bo, bh, bl, bc, ao = (m[c].to_numpy(float) for c in ("bo", "bh", "bl", "bc", "ao"))
    so = (ao - bo)[first]
    return pd.DataFrame({"open": bo[first], "high": np.maximum.reduceat(bh, first), "low": np.minimum.reduceat(bl, first), "close": bc[last],
                         "so": np.maximum(so, floor)}, index=pd.DatetimeIndex(m.index[first]).floor("5min"))


def need_days(day):
    """その日を数えるのに無いと困る UTC の日＝その日（日本時間の 9:00〜）と前の日（日本時間の 8:00〜8:59 の線の足）"""
    d = dt.date.fromisoformat(day)
    return {day, (d - dt.timedelta(days=1)).isoformat()}


def fetch_day(day, cache, workers=8):
    """日本時間の1日 → {pair: 5分足} か None（その日か前の日の分が取れない＝まだ出ていない・混んでいる → 次の朝にもう一度）。
    取り方は gold_bars.py と同じ（Dukascopy の1分足・売値と買値）。4日前からの分は EMA を温めるだけ＝無くても数える"""
    import concurrent.futures as cf
    import gold_bars as G
    want = [(p, side, u) for p in oj6.PAIRS for u in utc_days(day) for side in G.SIDES]
    path = lambda p, side, u: os.path.join(cache, p, side, f"{u}.bi5")
    todo = [x for x in want if not os.path.exists(path(*x))]

    def one(x):
        p, side, u = x
        return x, G.get(side, dt.date.fromisoformat(u), sym=p)

    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for (p, side, u), body in ex.map(one, todo):
            if isinstance(body, (bytes, bytearray)) and body:
                os.makedirs(os.path.dirname(path(p, side, u)), exist_ok=True)
                with open(path(p, side, u), "wb") as f:
                    f.write(body)
    out, need = {}, need_days(day)
    for p in oj6.PAIRS:
        parts = []
        for u in utc_days(day):
            got = {side: path(p, side, u) for side in G.SIDES if os.path.exists(path(p, side, u))}
            if len(got) < 2:
                if u in need:
                    return None
                continue
            d = dt.date.fromisoformat(u)
            sides = {side: parse_day(lzma.decompress(open(f, "rb").read()), d) for side, f in got.items()}
            parts.append(join_sides(sides["BID"], sides["ASK"]))
        m = pd.concat([x for x in parts if len(x)]) if any(len(x) for x in parts) else pd.DataFrame(columns=["bo", "bh", "bl", "bc", "ao"], dtype=float)
        out[p] = to_5m(m, oj6.FLOOR_PIPS[p] * oj6.PIP[p])
        if not len(out[p]):
            return None
        if not SANE[p][0] <= float(np.median(out[p]["close"])) <= SANE[p][1]:
            raise SystemExit(f"🚨 {p} の値段が想定の外（単位の取り違え？）：{day}")
    return out


# ════════════════════ 1日を数える ════════════════════

def complete(D, rows):
    """その日の 20:55 の足まで、3ペアとも終値がある"""
    m = D["minute"][rows]
    return all(bool(np.any((m >= READY_MIN) & np.isfinite(D["P"][p]["c"][rows]))) for p in oj6.PAIRS)


def count_day(frames, day, pev):
    """5分足（その日と前の数日）→ (その日の記録, 取引)。決まりは oj6（v5 の部品＋v6 の9つ）"""
    D = oj6.build(frames, day, day)
    rows = D["days"].get(day)
    if rows is None or not complete(D, rows):
        return {"status": "wait"}, []
    if oj6.short_day(D, rows):
        return {"status": "short"}, []
    E_ = oj6.prep_events(D, pev)
    r = oj6.scan_day(D, day, E_)
    done, adds = [], []
    for x in sorted(r["trades"], key=lambda z: z["j"]):
        out = oj6.exit6(D, x, E_)
        if out is None:
            continue
        done.append(dict(x, **out))
        adds.append(oj6.add_of(D, x, out))
    trades = []
    for x in oj6.settle(done, adds):
        pv, qv = oj6.PIP[x["pair"]], oj6.PIP[x["watch"]]
        trades.append({"c": CID, "day": day, "jst": x["jst"], "jst_out": x["jst_out"], "win": x["win"], "pair": x["pair"], "watch": x["watch"],
                       "side": "buy" if x["s"] > 0 else "sell", "trig": x["trig"], "exit": x["exit"], "add": x["add"],
                       "add_jst": None if not x["add"] else str(pd.Timestamp(x["add_t"], tz="UTC").tz_convert(oj6.JST))[:16],
                       "pips": round(x["pips"], 2), "pips_first": round(x["pips_first"], 2), "pips_add": None if x["pips_add"] is None else round(x["pips_add"], 2),
                       "r": round(x["r"], 4), "cost_pips": round(x["cost"] / pv, 2), "w_pips": round(x["w"] / pv, 2),
                       "q_sl_pips": round(x["q_sl"] / qv, 2), "q_tp_pips": round(x["q_tp"] / qv, 2)})
    skips = {}
    for s_ in r["skips"]:
        skips[s_["reason"]] = skips.get(s_["reason"], 0) + 1
    return {"status": "counted", "n": len(trades), "stage": r["stage"], "skips": skips, "no_exit": len(r["trades"]) - len(done)}, trades


# ════════════════════ 積み上げ・判定 ════════════════════

def empty_state():
    return {"kind": "forward", "unit": "pips", "registered": "PILLAR_PREREG.md「OJ」追記⑰（2026-12-01）と続き", "fwd_start": START, "goal": GOAL,
            "titles": {CID: TITLE}, "data": "Dukascopy の1分足（売値と買値）→ 5分足・費用は足の始まりの買値−売値（下限 ドル円1.1・ユーロ円1.4・ポンド円1.6pips）",
            "days": {}, "trades": [], "verdicts": {}}


def load(path=OUT_JSON):
    try:
        with open(path, encoding="utf-8") as f:
            st = json.load(f)
    except FileNotFoundError:
        return empty_state()
    if st.get("fwd_start") != START:
        raise SystemExit(f"🚨 {path} の数え始め {st.get('fwd_start')} が {START} と違う＝上書きしない")
    return st


def save(st, path=OUT_JSON):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
        f.write("\n")


def update(st, today, load_day, events):
    """まだ数えていない日を数える（足がそろった日だけ・一度数えた日は数え直さない）"""
    if st.get("verdicts", {}).get(CID):
        return st
    for day in target_days(today, START, set(st["days"])):
        frames = load_day(day)
        rec, tr = count_day(frames, day, events) if frames is not None else ({"status": "wait"}, [])
        if rec["status"] == "wait":
            if (today - dt.date.fromisoformat(day)).days > WAIT_DAYS:
                st["days"][day] = {"status": "nodata"}
            continue
        st["days"][day] = rec
        st["trades"] += tr
        if len(st["trades"]) >= GOAL:
            judge(st, today)
            break
    return st


def boot(vals, days, seed=SEED, n=N_BOOT):
    """平均と95%の幅（日本時間の日ごとに引き直す）"""
    v = np.asarray(vals, float)
    _, inv = np.unique(np.asarray(days), return_inverse=True)
    s, c = np.bincount(inv, weights=v), np.bincount(inv).astype(float)
    g = len(s)
    rng, m = np.random.default_rng(seed), np.empty(n)
    for a in range(0, n, 1000):
        k = min(1000, n - a)
        ix = rng.integers(0, g, (k, g))
        m[a:a + k] = s[ix].sum(1) / c[ix].sum(1)
    lo, hi = np.quantile(m, [ALPHA / 2, 1 - ALPHA / 2])
    return float(v.mean()), float(lo), float(hi)


def judge(st, today):
    """150回に届いたら1回だけ"""
    tr = [t for t in st["trades"] if t["c"] == CID]
    if len(tr) < GOAL or st["verdicts"].get(CID):
        return st
    mean, lo, hi = boot([t["pips"] for t in tr], [t["day"] for t in tr])
    win = sum(t["pips"] > 0 for t in tr) / len(tr)
    plus = lo > 0
    word = "費用後の平均の95%の幅がまるごと0より上＝オーナーに諮る" if plus else ("費用後マイナス" if hi < 0 else "0と区別できない")
    st["verdicts"][CID] = {"status": "plus" if plus else "stop", "decided_on": today.isoformat(), "n": len(tr), "mean": mean, "lo": lo, "hi": hi,
                           "reason": f"{word}（前向き {len(tr)}回・勝率 {win * 100:.1f}%・単位は pips・機械の決まりは裁量の一部だけ）"}
    return st


# ════════════════════ 読む版（判定の前は回数と出口の内訳だけ） ════════════════════

def render_md(st):
    tr = [t for t in st["trades"] if t["c"] == CID]
    days = st.get("days") or {}
    cnt = lambda s: sum(1 for d in days.values() if d.get("status") == s)
    L = ["# OJ6F 決まりの紙 v6 の押し目・機械の前向き", "",
         f"更新: {st.get('updated', '')}（事前登録＝`PILLAR_PREREG.md`「OJ」追記⑰と続き・数え始め {st['fwd_start']}）。データ＝{st['data']}", "",
         "## 数えた回数（判定は150回に届いた日に1回だけ・判定の前は回数と出口の内訳だけを出す）", "",
         f"- 回数 **{len(tr)}/{GOAL}**（入った日 {len({t['day'] for t in tr})}日）",
         f"- 数えた日 {cnt('counted')}日（月〜木）・線の足が欠けた日 {cnt('short')}日・足が取れなかった日 {cnt('nodata')}日",
         f"- 前の窓（始まりの前） {sum(t['win'] == 'before' for t in tr)}回・後の窓（始まりの30分後から） {sum(t['win'] == 'after' for t in tr)}回・買い増しした回 {sum(bool(t['add']) for t in tr)}回",
         "", "### 出口の内訳（回数）", "", "| 出口 | 回数 |", "|---|---:|"]
    L += [f"| {oj6.EXIT_JP[k]} | {sum(t['exit'] == k for t in tr)} |" for k in oj6.EXITS]
    stage = {}
    for d in days.values():
        for k, v in (d.get("stage") or {}).items():
            stage[k] = stage.get(k, 0) + v
    order = ["win", "dir", "own", "three", "far30", "fresh", "pull", "touch", *oj6.V6_FLAGS, "in"]
    jp = {"win": "窓", "dir": "向き", "own": "入るペアの抜け", "three": "3ペアのそろい", "far30": "30分で30pips", "fresh": "新しさ", "pull": "50%の押し", "touch": "当たり",
          "run3": "勢い", "sync10": "同時", "first_pull": "1回目の押し", "age90": "90分まで", "hl_ok": "直近の安値高値", "wick_ok": "ヒゲ", "in": "入った"}
    L += ["", "### どこまで来たか（その日・その向きで、ここまで来た数）", "", "／".join(f"{jp[k]} {stage.get(k, 0)}" for k in order)]
    v = (st.get("verdicts") or {}).get(CID)
    if v:
        L += ["", f"## 判定（{v['decided_on']}）：{'オーナーに諮る' if v['status'] == 'plus' else 'ストップ（検証済みリストへ）'}", "",
              f"- {v['n']}回・費用後の平均 {v['mean']:+.2f}pips〔95%の幅 {v['lo']:+.2f}〜{v['hi']:+.2f}〕・{v['reason']}"]
    L += ["", "---", "", "機械の決まりは裁量の一部だけ。「ストップ」でも、オーナーの裁量が否定されたとは書かない。研究の記録で、投資助言ではありません。"]
    return "\n".join(L) + "\n"


# ════════════════════ 登録の見張り ════════════════════

def code_sha(name):
    with open(os.path.join(HERE, name), "rb") as f:
        return hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest()


def check_registered(path=PREREG):
    """道具の指紋（oj6.py・oj6_forward.py）と数え始めの日が登録の文に無ければ止まる"""
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    for need in (code_sha("oj6.py")[:12], code_sha("oj6_forward.py")[:12], START):
        if need not in text:
            raise SystemExit(f"🚨 登録の文に {need} が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def load_events(path=CAL):
    try:
        with open(path, encoding="utf-8") as f:
            return oj6.events_of(json.load(f))
    except (OSError, ValueError):
        raise SystemExit(f"🚨 発表の一覧 {path} が読めない（数えない）")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", nargs="?", default="run", choices=["run", "status"])
    ap.add_argument("--cache", default=None, help="Dukascopy の取ったファイルを置く所（既定＝一時フォルダ）")
    a = ap.parse_args(argv)
    st = load()
    if a.mode == "status":
        print(render_md(st))
        return 0
    check_registered()
    today = pd.Timestamp.now(tz=oj6.JST).date()
    cache = a.cache or tempfile.mkdtemp(prefix="oj6-duka-")
    update(st, today, lambda d: fetch_day(d, cache), load_events())
    st["updated"] = pd.Timestamp.now(tz=oj6.JST).strftime("%Y-%m-%d %H:%M JST")
    save(st)
    md = render_md(st)
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
