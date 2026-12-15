# -*- coding: utf-8 -*-
"""NTR1 日経平均と TOPIX の差（NT倍率）の行き過ぎは戻るか：日経225 の ETF（1321）と TOPIX の ETF（1306）の比が
直近20日の平均から 2σ 以上離れたら、次の日の引けで逆向きに2本を建て、5営業日あとの引けで手じまう（2015〜2026年・1回だけ）。

2026-12-15 オーナー「自動売買で効きそうな新しい手法を考えてください」→ 候補⑥「NT倍率の戻り」→「すべて進めてください」。
決まりは PILLAR_PREREG.md「NTR1」と下の定数に固定（この道具の指紋が登録の文に無ければ数えない）。

決まり：
- 値段＝Yahoo の日足の「調整後の終値」（分配金と分割を直した値）。2本とも足のある日だけを使う。
- r＝ln(1321 ÷ 1306)。z＝（今日の r − その前の20日の r の平均）÷ その前の20日の r のばらつき（今日は入れない）。
- 合図＝引けで z ≥ +2（日経が上に行き過ぎ）→ 1321 を売り 1306 を買う／z ≤ −2 → 1321 を買い 1306 を売る。
  **入るのは合図の次の取引日の引け**（合図の日の引けの値は引けたあとでないと分からないため）。5営業日あとの引けで手じまう。
  持っている間の合図は見送る（1度に1組）。
- （2026-12-15 check のあとで直した：期間 2015-09-01〜・時期の区切り・大きく動いた日は分配金の時期の外だけ数える。損益は見ていない）
- 分配金の落ちる時期（合図の日が 6月25日〜8月10日）は入らない（2本の落ちる日が2日ずれ、比が見かけで動くため）。
  1日で r が 5％ 以上動いた日（データの誤りの見込み）が、振り返りの20日か持っている間にある回も入らない。
- 1回の値＝向き ×（1321 の騰落 − 1306 の騰落）− 費用 0.12％（2本 × 往復 0.05％ ＋ 売る側の貸株料 年1.15％ の7日分）。
- 判定：100回以上・費用後の平均がプラスで片側 p < 0.025・3つの時期（2015〜18／2019〜22／2023〜26）ともプラス。
- 読むだけ：合図の日の引けで入る・z の線 1.5／2.5・持つ日数 3／10・費用 0。

実行: python nt_ratio_lab.py check|run   （Actions の nt-ratio-lab.yml から）
⚠️ 出力（nt-ratio-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
import time
import urllib.request

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "NTR1"
CODE_FILES = ("nt_ratio_lab.py",)
OUT_JSON, OUT_MD = "nt-ratio-lab.json", "nt-ratio-lab.md"
NK, TP = "1321", "1306"
FIRST, LAST = dt.date(2015, 9, 1), dt.date(2026, 11, 30)   # 🔁 2026-12-15 check で2回止まった＝1321 の調整後の終値は 2013-07-08 から・2014-07-08〜2015-07-07 が丸ごと無い
DATA_FROM = dt.date(2015, 7, 8)   # これより前の足は使わない（1321 の抜けの次の日）
LOOK, Z_IN, HOLD, DELAY = 20, 2.0, 5, 1
COST = 0.12                     # ％・1回（2本の往復と貸株料）
SKIP = ((6, 25), (8, 10))       # 分配金の落ちる時期（合図の日）
JUMP = 0.05                     # 1日の r の動きがこれ以上＝データの誤りの見込み
MAX_JUMPS = 5
MIN_N, MIN_BLOCK = 100, 20
ALPHA = 0.025
MAX_ONE_SIDED = 0.02            # 片方だけ足のある日の割合の上限
BLOCKS = ((dt.date(2015, 1, 1), dt.date(2019, 1, 1), "2015〜18"), (dt.date(2019, 1, 1), dt.date(2023, 1, 1), "2019〜22"),
          (dt.date(2023, 1, 1), dt.date(2027, 1, 1), "2023〜26"))
READ = {"同じ日の引けで入る": dict(delay=0), "z 1.5": dict(z_in=1.5), "z 2.5": dict(z_in=2.5), "持つ 3日": dict(hold=3),
        "持つ 10日": dict(hold=10), "費用 0": dict(cost=0.0)}
TITLE = ("日経225 の ETF（1321）と TOPIX の ETF（1306）の比が直近20日の平均から 2σ 以上離れたら、次の日の引けで逆向きに2本を建て、"
         "5営業日あとの引けで手じまう（NT倍率の戻り・費用 0.12％／回・2015〜2026年・1回だけ）")
JST = dt.timezone(dt.timedelta(hours=9))


# ════════════════════ データ ════════════════════

def fetch_adj(code, tries=3):
    """Yahoo の日足 → [(日付, 調整後の終値)]。取れなければ None"""
    p1 = int(dt.datetime(2008, 1, 1, tzinfo=dt.timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{code}.T?period1={p1}&period2={int(time.time())}"
           "&interval=1d&events=div%7Csplit")
    for k in range(tries):
        try:
            d = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
            d = d["chart"]["result"][0]
            adj = d["indicators"]["adjclose"][0]["adjclose"]
            return [(dt.datetime.fromtimestamp(t, JST).date(), float(a)) for t, a in zip(d["timestamp"], adj) if a and a > 0]
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠️ {code} 取得失敗 {k + 1}/{tries}: {type(e).__name__}", file=sys.stderr)
            time.sleep(2 * (k + 1))
    return None


def align(a, b, first=FIRST, last=LAST):
    """→ (日の並び, 1321 の値, 1306 の値, 片方だけ足のある日の数)。振り返りの分として first の前の足も残す"""
    da, db = dict(a), dict(b)
    both = sorted(d for d in da if d in db and d <= last)
    one = sum(1 for d in set(da) ^ set(db) if first <= d <= last)
    return both, np.array([da[d] for d in both]), np.array([db[d] for d in both]), one


def in_skip(d):
    return SKIP[0] <= (d.month, d.day) <= SKIP[1]


def zscores(r, look=LOOK):
    z = np.full(len(r), np.nan)
    for i in range(look, len(r)):
        w = r[i - look:i]
        sd = w.std(ddof=1)
        if sd > 1e-12:
            z[i] = (r[i] - w.mean()) / sd
    return z


def trades(days, a, b, first=FIRST, z_in=Z_IN, hold=HOLD, delay=DELAY, cost=COST, look=LOOK):
    """→ (取引の並び, 見送った数の内訳)。1度に1組"""
    r = np.log(a / b)
    jump = np.r_[False, np.abs(np.diff(r)) >= JUMP]
    z = zscores(r, look)
    out, skip, free = [], {"season": 0, "jump": 0, "busy": 0}, 0
    for i in range(look, len(days) - delay - hold):
        if days[i] < first or np.isnan(z[i]) or abs(z[i]) < z_in:
            continue
        if i < free:
            skip["busy"] += 1
            continue
        if in_skip(days[i]):
            skip["season"] += 1
            continue
        e, x = i + delay, i + delay + hold
        if jump[i - look + 1:x + 1].any():
            skip["jump"] += 1
            continue
        side = -1 if z[i] > 0 else 1
        ra, rb = a[x] / a[e] - 1, b[x] / b[e] - 1
        gross = side * (ra - rb) * 100
        out.append({"sig": days[i], "in": days[e], "out": days[x], "side": side, "z": float(z[i]), "gross": float(gross),
                    "net": float(gross - cost), "pa": float(a[e]), "pb": float(b[e])})
        free = x
    return out, skip


# ════════════════════ 判定 ════════════════════

def stats(x):
    x = np.asarray(x, float)
    n = len(x)
    if n < 2:
        return {"n": n, "mean": float(x.mean()) if n else None, "t": None, "p": None, "win": None}
    m, sd = x.mean(), x.std(ddof=1)
    t = m / (sd / math.sqrt(n)) if sd > 0 else 0.0
    p = 0.5 * math.erfc(t / math.sqrt(2))
    return {"n": n, "mean": float(m), "t": float(t), "p": float(p), "win": float((x > 0).mean())}


def block_of(d):
    return next(lab for lo, hi, lab in BLOCKS if lo <= d < hi)


def summary(tr):
    s = stats([t["net"] for t in tr])
    s["gross"] = float(np.mean([t["gross"] for t in tr])) if tr else None
    s["blocks"] = {lab: stats([t["net"] for t in tr if block_of(t["sig"]) == lab]) for _, _, lab in BLOCKS}
    s["sides"] = {"日経を売る（z≥+2）": stats([t["net"] for t in tr if t["side"] < 0]),
                  "日経を買う（z≤−2）": stats([t["net"] for t in tr if t["side"] > 0])}
    eq = np.cumsum([t["net"] for t in tr]) if tr else np.zeros(1)
    s["max_dd"] = float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())
    s["worst"] = float(min(t["net"] for t in tr)) if tr else None
    return s


def verdict(s):
    if s["n"] < MIN_N:
        return "hold", f"― 回数が足りない（{s['n']}回＜{MIN_N}）"
    m = f"費用後 {s['mean']:+.3f}％／回・t {s['t']:.2f}・片側 p {s['p']:.3f}"
    if s["mean"] <= 0:
        return "stop", f"✕ 費用後マイナス（{m}）"
    if s["p"] >= ALPHA:
        return "stop", f"✕ 差なし（{m}≧{ALPHA}）"
    bad = [lab for lab, b in s["blocks"].items() if b["mean"] is None or b["mean"] <= 0]
    if bad:
        return "stop", f"✕ 時期でそろわない（{m}・マイナスの時期 {'・'.join(bad)}）"
    return "go", f"✅ 費用後もプラス（{m}・3つの時期ともプラス）"


def audit_rows(tr):
    iso = lambda d: f"{d.isoformat()}T15:30:00+09:00"  # noqa: E731
    return [{"study": CID, "market": "index", "symbol": "1321-1306", "side": t["side"], "signal_time": iso(t["sig"]),
             "entry_time": iso(t["in"]), "exit_time": iso(t["out"]), "entry_price": round(t["pa"] / t["pb"], 6),
             "exit_price": round(t["pa"] / t["pb"] * (1 + t["side"] * t["gross"] / 100), 6), "unit": "pct",
             "gross": round(t["gross"], 6), "cost": COST, "net": round(t["net"], 6), "exit_reason": "TIME",
             "period": block_of(t["sig"])} for t in tr]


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


def load_out(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def ctx_sha(days, tr):
    h = hashlib.sha256(json.dumps([[t["sig"].isoformat(), t["side"]] for t in tr]).encode())
    return h.hexdigest()[:12]


def evaluate(mode, a, b, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = load_out(out_json)
    if prev.get("stage") == "done" or prev.get("verdicts"):
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(JST)
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    days, A, B, one = align([x for x in a if x[0] >= DATA_FROM], [x for x in b if x[0] >= DATA_FROM])
    tr, skip = trades(days, A, B)
    n_days = sum(1 for d in days if d >= FIRST)
    r = np.log(A / B)
    jumps = int(sum(1 for d, x in zip(days[1:], np.abs(np.diff(r))) if x >= JUMP and not in_skip(d)))   # 分配金の時期の外だけ数える
    ctx = ctx_sha(days, tr)
    base = {"kind": "backtest", "unit": "pct", "unit_note": "1回あたりの損益率（％・2本を同じ金額ずつ建てたときの1本ぶんの金額に対して）",
            "source": "Yahoo の日足の調整後の終値（1321＝日経225 の ETF・1306＝TOPIX の ETF）", "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"),
            "code_sha256": code_sha(), "prereg_sha256": pre_sha, "ctx_sha": ctx, "data": f"{FIRST}〜{LAST}", "titles": {"Q1": TITLE}}
    counts = {"days": n_days, "first_day": days[0].isoformat() if days else None, "last_day": days[-1].isoformat() if days else None,
              "one_sided_days": one, "jumps": jumps, "trades": len(tr), "skipped": skip,
              "blocks": {lab: sum(1 for t in tr if block_of(t["sig"]) == lab) for _, _, lab in BLOCKS},
              "sides": {"sell_nk": sum(1 for t in tr if t["side"] < 0), "buy_nk": sum(1 for t in tr if t["side"] > 0)},
              "per_year": round(len(tr) / max(n_days / 245, 1e-9), 1)}
    if mode == "check":
        stops = []
        if len(tr) < MIN_N:
            stops.append(f"回数 {len(tr)}＜{MIN_N}")
        if min(counts["blocks"].values()) < MIN_BLOCK:
            stops.append(f"回数が {MIN_BLOCK} 未満の時期がある {counts['blocks']}")
        if n_days and one / n_days > MAX_ONE_SIDED:
            stops.append(f"片方だけ足のある日 {one}日＝{one / n_days:.1%}＞{MAX_ONE_SIDED:.0%}")
        if jumps > MAX_JUMPS:
            stops.append(f"1日で比が {JUMP:.0%} 以上動いた日 {jumps}＞{MAX_JUMPS}")
        if not days or days[0] > FIRST or days[-1] < LAST - dt.timedelta(days=10):
            stops.append(f"期間が足りない（{counts['first_day']}〜{counts['last_day']}）")
        base.update(stage="check_stopped" if stops else "checked", stops=stops, counts=counts)
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != ctx:
        raise SystemExit("🚨 合図の並びが check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    import result_audit as RA
    try:
        aud = RA.gate(audit_rows(tr), RA.Context(kind="trade", one_at_a_time=True), CID, root=root, waivers=waivers)
    except RA.AuditError as ex:
        base.update(stage="audit_stopped", note=str(ex))
        write(base, out_json, out_md)
        return base
    s = summary(tr)
    status, reason = verdict(s)
    read = {}
    for lab, kw in READ.items():
        t2, _ = trades(days, A, B, **kw)
        read[lab] = summary(t2)
    base.update(stage="done", audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]],
                result={"Q1": s, "read": read},
                verdicts={"Q1": {"status": status, "decided_on": now.date().isoformat(), "n": s["n"],
                                 "mean": None if s["mean"] is None else round(s["mean"] / 100, 7), "lo": None, "hi": None,
                                 "t": s["t"], "p": s["p"], "reason": reason}})
    write(base, out_json, out_md)
    return base


# ════════════════════ 書く ════════════════════

def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def _f(x, fmt):
    return "—" if x is None else fmt.format(x)


HEAD = "| | 回 | 費用後（％／回） | t | 片側 p | 勝ち |\n|---|---|---|---|---|---|"


def _row(lab, s):
    return f"| {lab} | {s['n']} | {_f(s['mean'], '{:+.3f}')} | {_f(s['t'], '{:.2f}')} | {_f(s['p'], '{:.3f}')} | {_f(s['win'], '{:.0%}')} |"


def render_md(d):
    out = [f"# NTR1 日経平均と TOPIX の差（NT倍率）の行き過ぎは戻るか（{d.get('stage')}）", "", f"- {d['titles']['Q1']}",
           f"- 値段：{d['source']}", f"- 作った時刻：{d['generated_jst']}・道具の指紋 `{d['code_sha256'][:12]}`",
           "- 研究の記録で、投資助言ではありません。過去の成績は将来を約束しません", ""]
    c = d.get("counts") or {}
    if d.get("stage") in ("checked", "check_stopped"):
        out += ["## check（件数だけ・損益は出さない）", "",
                f"- 2本とも足のある日 {c.get('days')}（{c.get('first_day')}〜{c.get('last_day')}）・片方だけの日 {c.get('one_sided_days')}・"
                f"1日で比が5％以上動いた日 {c.get('jumps')}",
                f"- **数えられる回 {c.get('trades')}**（1年に約 {c.get('per_year')}回）・3つの時期 {c.get('blocks')}・向き {c.get('sides')}",
                f"- 見送った合図 {c.get('skipped')}（season＝分配金の時期・jump＝比が大きく動いた日・busy＝持っている間）",
                f"- 合図の並びの指紋 `{d.get('ctx_sha')}`"]
        if d.get("stops"):
            out += ["", "## 🚨 check で止まった（run は数えない）", ""] + [f"- {s}" for s in d["stops"]]
        return "\n".join(out) + "\n"
    if d.get("stage") == "audit_stopped":
        return "\n".join(out + [f"## 🚨 点検で止まった：{d.get('note')}"]) + "\n"
    s = d["result"]["Q1"]
    out += ["## 判定（1回だけ）", "", f"- **{d['verdicts']['Q1']['reason']}**",
            f"- 費用前 {_f(s['gross'], '{:+.3f}')}％／回・いちばん悪い回 {_f(s['worst'], '{:+.2f}')}％・いちばん深い落ち込み {_f(s['max_dd'], '{:.2f}')}％（足し算）",
            f"- 点検の指紋 `{d.get('audit_fingerprint')}`・印 {d.get('audit_flags')}", "", "## 主と3つの時期・向き", "", HEAD, _row("全部", s)]
    out += [_row(lab, b) for lab, b in s["blocks"].items()] + [_row(lab, b) for lab, b in s["sides"].items()]
    out += ["", "## 読むだけ：決まりを1つだけ変える（判定には使わない）", "", HEAD]
    out += [_row(lab, x) for lab, x in d["result"]["read"].items()]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    nk, tp = fetch_adj(NK), fetch_adj(TP)
    if not nk or not tp:
        raise SystemExit("🚨 値段が取れない（数えない・同じ mode で回し直す）")
    d = evaluate(a.mode, nk, tp, waivers=w)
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
