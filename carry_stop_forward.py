# -*- coding: utf-8 -*-
"""CIS 金利の高い通貨と株価指数を半分ずつ持つ形（CI）に損切りを付けた形の、前向きの記録。2026-12-19 登録・オーナー「確かめて戻す」（CIF の戻し）。
注文は出さない＝紙の上の記録だけ。

決まり（組み合わせ・割合・入れ替え・VIX の休み・費用は CIF のまま。足したのは損切りだけ）
- 月末の終値で建て直し、次の月末まで持つ。最初に建てるのは 2026-12 の最後の取引日＝数えるのは 2027-01 から
- 損切り＝銘柄ごとに、建てた月末の終値から STOP％ 下。日足の安値が届いたら線の値で、線を飛び越えて始まった日は始値で出る
- 損切りになった銘柄は次の月末まで持たない（お金のまま）。次の月末に、いつもの割合で建て直す（線もその月末の値から引き直す）
- 損切りの費用＝出した大きさ×（売り買いの差＋同じ大きさの滑り）
- 為替の 12-25 と 1-1 は市場が閉まっていて、値段の配信に実在しない安値が混ざる＝この2日の高値・安値は見ない

月の数え方・36か月ごとの見張り・−35％ の止めは carry_index_forward.py（CIF）と同じ関数を使う。
⚠️ 決まりは PILLAR_PREREG.md「CIS」に固定（2つの道具を合わせた指紋が登録の文に無ければ数えない）。
⚠️ 出力 carry-stop-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python carry_stop_forward.py   （Actions の carry-stop-forward.yml から。毎月6日・9日・12日）
"""
import hashlib
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CODE_FILES = ("carry_stop_forward.py", "carry_index_forward.py")
_spec = importlib.util.spec_from_file_location("_cif_base_for_cis", os.path.join(HERE, "carry_index_forward.py"))
B = importlib.util.module_from_spec(_spec)      # CIF とは別の写し（下で差し替えても、CIF には触らない）
_spec.loader.exec_module(B)

REGISTERED = "2026-12-19"
OUT_JSON, OUT_MD, ARM = "carry-stop-forward.json", "carry-stop-forward.md", "MS"
STOP = 15.0                         # ％（銘柄ごと・建てた月末の終値から）
CLOSED = ("12-25", "01-01")         # 為替の高値・安値を見ない日
TITLES = {ARM: "金利の高い通貨（ドル円・ユーロ円・ポンド円・豪ドル円の買い）と株価指数（6つの買い）を半分ずつ持ち、月に1回だけ入れ替える"
               "（銘柄ごとに15％の損切り付き・VIX 30超の月は休む・費用後）"}
BARS = {}                           # {銘柄: {日付: (始値, 安値)}}＝parse_chart が入れる


def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path=B.PREREG):
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    text = raw.decode("utf-8").replace("\r\n", "\n")
    sec = text.split("\n## CIS ")[1].split("\n## ")[0] if "\n## CIS " in text else ""
    if code_sha()[:12] not in sec:
        raise SystemExit("🚨 登録の文（CIS の節）に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")
    return hashlib.sha256(raw).hexdigest()


def low_of(sym, day, o, l, c):
    """その日の（始値, 安値）。欠けていれば終値・為替の閉まっている日は終値だけ"""
    if sym in B.CARRY and day[5:] in CLOSED:
        return c, c
    return (o or c), min(l or c, c)


_parse = B.parse_chart


def parse_chart(j):
    out, blank = _parse(j)
    r = j["chart"]["result"][0]
    sym = {"JPY=X": "USDJPY=X"}.get(r["meta"]["symbol"], r["meta"]["symbol"])      # Yahoo はドル円だけ別の名前で返す
    tz, q, col = B.ZoneInfo(r["meta"]["exchangeTimezoneName"]), r["indicators"]["quote"][0], {}
    for t, o, l, c in zip(r.get("timestamp") or [], q.get("open") or [], q.get("low") or [], q.get("close") or []):
        d = B.dt.datetime.fromtimestamp(t, tz).date().isoformat()
        if c is not None and c > 0:
            col[d] = low_of(sym, d, o, l, c)
    BARS[sym] = col
    return out, blank


def one_month(v, held, rk, days, ff, t0, t1, stop=0.0, bars=None):
    """CIF の one_month に、銘柄ごとの損切りを足したもの（stop=None なら CIF と同じ数）"""
    stop, bars = STOP if stop == 0.0 else stop, BARS if bars is None else bars
    vix = ff[B.VIX][t0]
    flat = vix > B.VIX_LINE
    jpy = B.rate_on(rk, "JPY", t0)
    diff = {s: B.rate_on(rk, c, t0) - jpy for s, c in B.CARRY.items()}
    target = {}
    if not flat:
        target.update({s: B.CARRY_W / len(B.CARRY) * v for s in B.CARRY if diff[s] >= B.MIN_DIFF})
        target.update({s: B.INDEX_W / len(B.INDEX) * v for s in B.INDEX})
    cost = sum(abs(target.get(s, 0) - held.get(s, 0)) * B.SPREAD_BP[s] / 1e4 for s in set(target) | set(held))
    v0, now, curve, gone, new_held = v - cost, v - cost, [], {}, dict(target)
    for d in [x for x in days if t0 < x <= t1]:
        el, pnl = B._gap(t0, d), 0.0
        for s, n in target.items():
            p0, fee = ff[s][t0], ((diff[s] - B.MARKUP) if s in B.CARRY else -B.HOLD_FEE) / 100 / 365
            if s not in gone and stop is not None and d in bars[s] and bars[s][d][1] <= p0 * (1 - stop / 100):
                g = min(bars[s][d][0], p0 * (1 - stop / 100)) / p0
                gone[s] = {"d": d, "g": g, "pnl": n * (g - 1) + n * fee * el - n * g * 2 * B.SPREAD_BP[s] / 1e4}
                new_held[s] = 0.0
            if s in gone:
                pnl += gone[s]["pnl"]
                continue
            g = ff[s][d] / p0
            new_held[s] = n * g
            pnl += n * (g - 1) + n * fee * el
        now = v0 + pnl
        curve.append((d, now))
    return {"r": now / v - 1, "flat": flat, "pairs": [B.CARRY[s] for s in B.CARRY if s in target], "cost": cost / v, "vix": vix,
            "v": now, "held": new_held, "curve": curve, "gone": {s: [g["d"], round(g["g"] - 1, 6)] for s, g in gone.items()}}


_add, _empty = B.add_month, B.empty_state


def add_month(state, month, t0, t1, res):
    _add(state, month, t0, t1, res)
    state["months"][-1]["stopped"] = res["gone"]
    return state


def empty_state():
    return dict(_empty(), section="CIS", registered=REGISTERED, stop_pct=STOP, titles=dict(TITLES), progress={ARM: 0})


def load_prev(path=OUT_JSON):
    """前の記録。壊れていたら止める（新しく作り直すと、積み上げた記録が消えるため）"""
    if not os.path.exists(path):
        return empty_state()
    with open(path, encoding="utf-8") as f:
        d = B.json.load(f)
    if d.get("section") != "CIS":
        raise SystemExit(f"🚨 {path} が CIS の記録ではない")
    return d


_md = B.render_md


def render_md(state):
    md = _md(state).replace("# CIF 金利の高い通貨と株価指数を半分ずつ持つ形の", "# CIS 金利の高い通貨と株価指数を半分ずつ持つ形（銘柄ごとに損切り付き）の")
    md = md.replace("PILLAR_PREREG.md「CIF」（CI と同じ）", f"PILLAR_PREREG.md「CIS」（CI ＋ 銘柄ごとに {STOP:g}％ の損切り）")
    return md + f"- 損切りになった回数（銘柄×月）：{sum(len(m['stopped']) for m in state['months'])}\n"


for _k in ("OUT_JSON", "OUT_MD", "ARM", "TITLES", "code_sha", "check_registered", "parse_chart", "one_month", "add_month", "empty_state", "load_prev", "render_md"):
    setattr(B, _k, globals()[_k])
GOAL, FWD_START, FIRST_ENTRY, DD_STOP = B.GOAL, B.FWD_START, B.FIRST_ENTRY, B.DD_STOP
update, judge, main = B.update, B.judge, B.main

if __name__ == "__main__":
    sys.exit(main())
