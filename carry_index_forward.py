# -*- coding: utf-8 -*-
"""CIF 金利の高い通貨と株価指数を半分ずつ持つ形（CI）の前向きの記録。2026-12-16 登録・オーナー「記録だけ始める」。

CI（2026-11-14 登録・過去 2004〜2026年で1回数えて ◯ 前向きの候補）と**同じ決まり**を、登録より後の月だけで数える。
注文は出さない（デモ口座も本番の口座も使わない）＝紙の上の記録だけ。

決まり（CI のまま・変えない）
- 月の最後の取引日の終値で入れ替え、次の月末まで持つ。最初に建てるのは 2026-12 の最後の取引日＝数えるのは 2027-01 から
- 資金の50％＝ドル円・ユーロ円・ポンド円・豪ドル円の買い（1つ 12.5％）。政策金利の差（その通貨 − 円）が 0.25ポイント以上のペアだけ
- 資金の50％＝S&P500・ナスダック100・ダウ・日経平均・DAX・FTSE100 の買い（1つ 8.33％）・いつも持つ
- 守り＝月末の VIX の終値が 30 を超えたら、次の1か月は何も持たない
- 費用＝動かした大きさ×売り買いの差・通貨は（金利差 − 1.0ポイント）を日割りで受け取る・指数は年 0.6％ を日割りで払う・配当は受け取らない

⚠️ 決まりは PILLAR_PREREG.md「CIF」と下の定数に固定（道具の指紋が登録の文に無ければ数えない）。
⚠️ 月に1回なので、前向きだけで「プラスを確認」とは言わない（十数年かかる）。役目は**崩れていないかを見張る**こと：
   36か月ごとに費用後の増え方が 0 以下なら止める／最高からの落ち込みが −35％ に届いたら止める。
⚠️ 一度記録した月は書き換えない（あとで Yahoo や BIS の値が直っても固定）。
⚠️ 出力 carry-index-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python carry_index_forward.py   （Actions の carry-index-forward.yml から。毎月6日・9日・12日）
"""
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from bisect import bisect_right
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
OUT_JSON, OUT_MD = "carry-index-forward.json", "carry-index-forward.md"
CODE_FILES = ("carry_index_forward.py",)
JST = dt.timezone(dt.timedelta(hours=9))
ARM = "M"
FIRST_ENTRY = "2026-12"            # 最初に建てる月末（登録 2026-12-16 より後）。数える最初の月は 2027-01
FWD_START = "2026-12-31"
GOAL = 36                          # 36か月ごとの見張り
DD_STOP = -0.35                    # 最高からの落ち込みがここに届いたら止める（CI の登録の線と同じ）
TITLES = {ARM: "金利の高い通貨（ドル円・ユーロ円・ポンド円・豪ドル円の買い）と株価指数（6つの買い）を半分ずつ持ち、月に1回だけ入れ替える"
               "（VIX 30超の月は休む・費用後）"}

# ── CI（research/ci_lab.py）と同じ数字 ──
CARRY = {"USDJPY=X": "USD", "EURJPY=X": "EUR", "GBPJPY=X": "GBP", "AUDJPY=X": "AUD"}
INDEX = ("^GSPC", "^NDX", "^DJI", "^N225", "^GDAXI", "^FTSE")
VIX = "^VIX"
SYMBOLS = tuple(CARRY) + INDEX + (VIX,)
SPREAD_BP = {"USDJPY=X": 0.9, "EURJPY=X": 1.0, "GBPJPY=X": 1.9, "AUDJPY=X": 2.3,          # 2026-11-14 に測った値
             "^GSPC": 2.1, "^NDX": 0.7, "^DJI": 0.4, "^N225": 1.5, "^GDAXI": 3.4, "^FTSE": 2.0}
CARRY_W, INDEX_W = 0.5, 0.5
MIN_DIFF, MARKUP, HOLD_FEE, VIX_LINE = 0.25, 1.0, 0.6, 30.0

# ── データの確かめ（合わなければ数えない） ──
MAX_JUMP = 0.25                    # 1日でこれを超えて動いた値はデータの誤り（VIX は除く）
MAX_STALE = 7                      # 月末の値が何日前のものまでなら使うか（年末年始・大型連休）
MAX_RATE_STALE = 40                # 政策金利の最後の値がこれより古ければ使わない
LATE_DAY = 9                       # この日を過ぎても先月の分がそろわなければ失敗にする（見張り番が気づく）
AREA = {"USD": "US", "EUR": "XM", "GBP": "GB", "JPY": "JP", "AUD": "AU"}
BIS_URLS = ("https://stats.bis.org/api/v1/data/WS_CBPOL/D.{areas}?startPeriod={start}&format=csv",
            "https://stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/D.{areas}?startPeriod={start}&format=csv")
UA = "Mozilla/5.0"


# ════════════════ 登録の確かめ ════════════════
def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path=PREREG):
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    if code_sha()[:12] not in raw.decode("utf-8"):
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わった（数えない）")
    return hashlib.sha256(raw).hexdigest()


# ════════════════ データ ════════════════
def _get(url, accept="*/*", timeout=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept}), timeout=timeout).read()


def parse_chart(j):
    """Yahoo の日足 → ({その市場の日付: 終値}, 値がまだ空欄の日)。日付は市場の時差（夏時間を含む）で付ける"""
    r = j["chart"]["result"][0]
    tz = ZoneInfo(r["meta"]["exchangeTimezoneName"])
    out, blank = {}, set()
    for t, c in zip(r.get("timestamp") or [], r["indicators"]["quote"][0].get("close") or []):
        d = dt.datetime.fromtimestamp(t, tz).date().isoformat()
        if c is not None and c > 0:
            out[d] = float(c)
        else:
            blank.add(d)
    return out, blank - set(out)


def fetch_prices(start, get=_get, pause=3):
    """→ ({銘柄: {日付: 終値}}, {銘柄: 空欄の日})。1つでも取れなければ (None, None)"""
    p1 = int(dt.datetime.fromisoformat(start).replace(tzinfo=dt.timezone.utc).timestamp())
    p2 = int(time.time())
    px, blank = {}, {}
    for s in SYMBOLS:
        for k in range(6):
            host = ("query1", "query2")[k % 2]
            try:
                v, empty = parse_chart(json.loads(get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}"
                                               f"?period1={p1}&period2={p2}&interval=1d")))
                if v:
                    px[s], blank[s] = v, empty
                    break
            except Exception as e:  # noqa: BLE001
                print(f"  ⚠️ {s} 取得失敗 {k + 1}/6: {type(e).__name__}", file=sys.stderr)
            time.sleep(pause * (k + 1))
        if s not in px:
            return None, None
    return px, blank


def parse_bis(text):
    """BIS の CSV → {通貨: ([日付…], [年率％…])}"""
    back = {v: k for k, v in AREA.items()}
    raw = {}
    for r in csv.DictReader(io.StringIO(text)):
        try:
            c, d, x = back[r["REF_AREA"]], r["TIME_PERIOD"], float(r["OBS_VALUE"])
        except (KeyError, TypeError, ValueError):
            continue
        if math.isfinite(x) and len(d) == 10:
            raw.setdefault(c, {})[d] = x
    return {c: (sorted(v), [v[d] for d in sorted(v)]) for c, v in raw.items()}


def fetch_rates(start, get=_get):
    """BIS の政策金利（日ごと）。5つの通貨がそろわなければ None"""
    for u in BIS_URLS:
        try:
            rk = parse_bis(get(u.format(areas="+".join(AREA.values()), start=start), accept="text/csv").decode("utf-8", "replace"))
            if set(rk) == set(AREA):
                return rk
            print(f"  ⚠️ BIS：そろわない {sorted(rk)}", file=sys.stderr)
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ BIS に届かない：{type(e).__name__}", file=sys.stderr)
    return None


def rate_on(rk, ccy, day):
    ds, xs = rk[ccy]
    i = bisect_right(ds, day) - 1
    return xs[i] if i >= 0 else None


def calendar(px):
    """平日の日付の一覧と、前の値で埋めた値（CI と同じ）"""
    days = sorted(set().union(*[set(v) for v in px.values()]))
    days = [d for d in days if dt.date.fromisoformat(d).weekday() < 5]
    ff = {}
    for s, v in px.items():
        last, col = None, {}
        for d in days:
            last = v.get(d, last)
            col[d] = last
        ff[s] = col
    return days, ff


def month_end(days, month):
    ds = [d for d in days if d[:7] == month]
    return ds[-1] if ds else None


def next_month(m):
    y, k = int(m[:4]), int(m[5:7])
    return f"{y + k // 12:04d}-{k % 12 + 1:02d}"


def _gap(a, b):
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def problems(px, rk, t0, t1, blank=None):
    """この月を数えてよいか。だめな理由の一覧（空なら数えてよい）"""
    out = []
    for s in SYMBOLS:
        ds = sorted(px[s])
        if ds[-1] <= t1:
            out.append(f"{s} の値がまだ {ds[-1]} まで")
        for t in (t0, t1):
            p = [d for d in ds if d <= t]
            if not p or _gap(p[-1], t) > MAX_STALE:
                out.append(f"{s} の {t} の値が無い")
            # 月末の日がまだ空欄＝あとで埋まる（前の日の値で固定しない）。VIX は米国の休みの日も空欄が付くので、S&P500 の足がある日だけ見る
            elif t in (blank or {}).get(s, ()) and (s != VIX or t in px["^GSPC"] or t in blank.get("^GSPC", ())):
                out.append(f"{s} の {t} の値がまだ空欄")
        if s != VIX:
            use = [d for d in ds if d <= t1 and _gap(d, t0) <= MAX_STALE]
            for a, b in zip(use, use[1:]):
                if abs(px[s][b] / px[s][a] - 1) > MAX_JUMP:
                    out.append(f"{s} が {b} に1日で {(px[s][b] / px[s][a] - 1) * 100:+.1f}％")
    for c in AREA:
        ds = rk[c][0]
        before = [d for d in ds if d <= t0]
        if not before or _gap(before[-1], t0) > MAX_RATE_STALE:
            out.append(f"{c} の {t0} の政策金利が無い")
        elif ds[-1] < t0:                                   # 建てた日までの値がまだ出ていない（BIS は1〜2週間遅れる）
            out.append(f"{c} の政策金利がまだ {ds[-1]} まで")
    return out


# ════════════════ 数える ════════════════
def one_month(v, held, rk, days, ff, t0, t1):
    """t0（月末）に建て直して t1（次の月末）まで。v＝始めを1とした資産・held＝前の月から持ち越した大きさ。
    → {r, flat, pairs, cost, vix, v, held, curve}。計算は research/ci_lab.py の simulate と同じ"""
    vix = ff[VIX][t0]
    flat = vix > VIX_LINE
    jpy = rate_on(rk, "JPY", t0)
    diff = {s: rate_on(rk, c, t0) - jpy for s, c in CARRY.items()}
    target = {}
    if not flat:
        target.update({s: CARRY_W / len(CARRY) * v for s in CARRY if diff[s] >= MIN_DIFF})
        target.update({s: INDEX_W / len(INDEX) * v for s in INDEX})
    cost = sum(abs(target.get(s, 0) - held.get(s, 0)) * SPREAD_BP[s] / 1e4 for s in set(target) | set(held))
    v0 = v - cost
    curve, new_held, now = [], dict(target), v0
    for d in [x for x in days if t0 < x <= t1]:
        el = _gap(t0, d)
        pnl = 0.0
        for s, n in target.items():
            g = ff[s][d] / ff[s][t0]
            new_held[s] = n * g
            fee = (diff[s] - MARKUP) if s in CARRY else -HOLD_FEE
            pnl += n * (g - 1) + n * fee / 100 * el / 365
        now = v0 + pnl
        curve.append((d, now))
    return {"r": now / v - 1, "flat": flat, "pairs": [CARRY[s] for s in CARRY if s in target], "cost": cost / v, "vix": vix,
            "v": now, "held": new_held, "curve": curve}


def empty_state():
    return {"kind": "forward", "section": "CIF", "registered": "2026-12-16", "goal": GOAL, "unit": "pct", "fwd_start": FWD_START,
            "titles": dict(TITLES), "progress": {ARM: 0}, "verdicts": {}, "checks": [], "months": [],
            "v": 1.0, "held": {}, "peak": 1.0, "mdd": 0.0}


def load_prev(path=OUT_JSON):
    """前の記録。壊れていたら止める（新しく作り直すと、積み上げた記録が消えるため）"""
    if not os.path.exists(path):
        return empty_state()
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    if d.get("section") != "CIF":
        raise SystemExit(f"🚨 {path} が CIF の記録ではない")
    return d


def add_month(state, month, t0, t1, res):
    peak, mdd = state["peak"], state["mdd"]
    for _, v in res["curve"]:
        peak = max(peak, v)
        mdd = min(mdd, v / peak - 1)
    state.update(v=res["v"], held=res["held"], peak=peak, mdd=mdd)
    state["months"].append({"m": month, "t0": t0, "t1": t1, "r": res["r"], "flat": res["flat"], "pairs": res["pairs"],
                            "vix": res["vix"], "cost": res["cost"], "v": res["v"], "mdd": mdd})
    state["progress"] = {ARM: len(state["months"])}
    return state


def stats(months):
    """数えた月の、年率・シャープレシオ・月の平均と95％の幅"""
    rs = [m["r"] for m in months]
    n = len(rs)
    g = math.prod(1 + r for r in rs)
    mu = sum(rs) / n
    sd = math.sqrt(sum((r - mu) ** 2 for r in rs) / (n - 1)) if n > 1 else 0.0
    se = sd / math.sqrt(n)
    return {"n": n, "growth": g, "cagr": g ** (12 / n) - 1, "mean": mu, "lo": mu - 1.96 * se, "hi": mu + 1.96 * se,
            "sharpe": mu / sd * math.sqrt(12) if sd > 0 else None}


def judge(state, today):
    """見張り。区切りの数字は一度出たら固定。止めたあとは数えない"""
    n = len(state["months"])
    if not n or ARM in state["verdicts"]:
        return state
    s = stats(state["months"])
    why = None
    if n % GOAL == 0 and n not in [c["n"] for c in state["checks"]]:
        state["checks"].append({"n": n, "on": today, "mdd": state["mdd"], **{k: s[k] for k in ("growth", "cagr", "mean", "lo", "hi", "sharpe")}})
        if s["growth"] <= 1:
            why = f"{GOAL}か月ごとの見張りで、費用後の増え方が 0 以下"
    if state["mdd"] <= DD_STOP:
        why = f"最高からの落ち込みが {DD_STOP * 100:.0f}％ に届いた"
    if why:
        state["verdicts"][ARM] = {"status": "stop", "decided_on": today, "n": n, "mean": s["mean"], "lo": s["lo"], "hi": s["hi"],
                                  "reason": f"{why}（{n}か月・年率 {s['cagr'] * 100:+.2f}％・いちばん深い落ち込み {state['mdd'] * 100:.1f}％）"}
    return state


def due_months(state, today):
    """まだ数えていない、もう終わった月（古い順）"""
    m = next_month(state["months"][-1]["m"] if state["months"] else FIRST_ENTRY)
    out = []
    while m < today.isoformat()[:7]:
        out.append(m)
        m = next_month(m)
    return out


def update(state, px, rk, today, blank=None):
    """数えられる月を古い順に足す → (state, 数えられなかった理由)"""
    days, ff = calendar(px)
    for m in due_months(state, today):
        if ARM in state["verdicts"]:
            break
        t0 = state["months"][-1]["t1"] if state["months"] else month_end(days, FIRST_ENTRY)
        t1 = month_end(days, m)
        if not t0 or not t1 or t0 not in days:
            return state, [f"{m} の月末の日付が決められない"]
        bad = problems(px, rk, t0, t1, blank)
        if bad:
            return state, bad
        add_month(state, m, t0, t1, one_month(state["v"], state["held"], rk, days, ff, t0, t1))
        judge(state, str(today))
    return state, []


# ════════════════ 読む版 ════════════════
def _p(x, k=2):
    return "—" if x is None else f"{x * 100:+.{k}f}％"


def render_md(state):
    n = len(state["months"])
    v = state["verdicts"].get(ARM)
    L = ["# CIF 金利の高い通貨と株価指数を半分ずつ持つ形の、前向きの記録", "",
         f"- 生成: {state['generated_jst']}　事前登録の指紋（PILLAR_PREREG.md の sha256）: `{state['prereg_sha256']}`　道具の指紋: `{state['code_sha'][:12]}`",
         f"- 決まり＝PILLAR_PREREG.md「CIF」（CI と同じ）。**{FWD_START} の終値から後の月だけ**を数え、一度記録した月は書き換えない",
         "- **紙の上の記録だけ**（注文は出さない・デモ口座も本番の口座も使わない）",
         f"- 役目＝崩れていないかを見張る（{GOAL}か月ごとに費用後の増え方が 0 以下なら止める／最高からの落ち込みが {DD_STOP * 100:.0f}％ に届いたら止める）。"
         "月に1回なので、前向きだけで「プラスを確認」とは言わない", ""]
    nxt = (n // GOAL + 1) * GOAL
    L += [f"- 状態：{'⏹ 止めた（' + v['decided_on'] + '・' + v['reason'] + '）' if v else f'👀 観察中（数えた月 {n}／{nxt}）'}"]
    if not n:
        L += [f"- まだ始まっていない。最初に建てるのは {FIRST_ENTRY} の最後の取引日の終値・最初の記録は 2027年2月上旬"]
    L.append("")
    if n:
        L += ["| 月 | 建てた日 | 持った通貨 | その月の増え方（費用後） | ここまでのいちばん深い落ち込み |", "|---|---|---|---|---|"]
        L += [f"| {m['m']} | {m['t0']} | {'休み（VIX 30超）' if m['flat'] else '・'.join(m['pairs']) or 'なし（指数だけ）'} | {_p(m['r'])} | {_p(m['mdd'], 1)} |"
              for m in state["months"][-36:]]
        L.append("")
    for c in state["checks"]:
        L.append(f"- 見張り {c['n']}か月（{c['on']}）：年率 {_p(c['cagr'])}・シャープレシオ {c['sharpe'] or 0:.2f}・いちばん深い落ち込み {_p(c['mdd'], 1)}")
    L += ["---", "", "※ 研究の記録です。投資助言ではありません。過去・前向きの成績は将来を約束しません。"]
    return "\n".join(L) + "\n"


def main():
    now = dt.datetime.now(JST)
    today = now.date()
    sha = check_registered()
    state = load_prev()
    if ARM in state["verdicts"]:
        print("止めた記録＝何もしない")
        return 0
    base = state["months"][-1]["t1"] if state["months"] else FWD_START
    start = min(dt.date.fromisoformat(base), today) - dt.timedelta(days=45)
    px, blank = fetch_prices(str(start))
    rk = fetch_rates(str(start - dt.timedelta(days=45)))
    if px is None or rk is None:
        print("値段か政策金利が取れない＝何も書き換えない", file=sys.stderr)
        return 1
    state["data"] = {"on": str(today), "prices": {s: max(v) for s, v in px.items()}, "rates": {c: v[0][-1] for c, v in rk.items()}}
    print("値段の最後の日", state["data"]["prices"])
    print("政策金利の最後の日", state["data"]["rates"])
    before = len(state["months"])
    state, bad = update(state, px, rk, today, blank)
    if bad:
        print("まだ数えられない月がある：" + "／".join(bad), file=sys.stderr)
        if today.day >= LATE_DAY and len(state["months"]) == before:
            return 1
    state.update({"generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "prereg_sha256": sha, "code_sha": code_sha()})
    with open(OUT_JSON, "w", encoding="utf-8", newline="\n") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    md = render_md(state)
    with open(OUT_MD, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
