# -*- coding: utf-8 -*-
"""NR12 日経225：NR10F の4つの形（Q1〜Q4）×損切り（なし・1％）の8通りを、2021〜2026年の夜で 100万円から回すと
いくらになるか・どれがいちばん「落ち込みが小さく、増え方が大きい」か（読むだけ＝判定しない・1回だけ）。
2026-12-13 登録・オーナー「一番リスクが低く資産が一番増える形でテスターにかけて検証してみてください。100万がどこまで増えるか教えてください」。
PILLAR_PREREG.md「NR12」（結果の前に固定）。

決まり：
- 晩と値段＝NR11 の build（NR10 と同じ平日の晩・引けの直前の値で入り、次の東証の日の 8:45 の寄りで出る・Dukascopy の1分足）。
  形＝NR10F の Q1〜Q4（nikkei_nr10_forward の in_q／is_short をそのまま呼ぶ）。買いの 1％ の損切り＝NR11 の 1％ の当たり、
  売り（Q4 の木曜）の 1％ の損切り＝入る値の 1％ 上（値の向きを裏返した置き場で NR11 の window／first_hit）。損切りで出たら滑り 5点。
- 費用（往復・点）：cfd 14点（BigBoss の CFD の見込み＝選ぶのはこちら）・fut 1点（先物の板寄せ・読むだけ）。
- 持つ量：1単位＝1点10円（マイクロ先物1枚・BigBoss の N225_JPY 0.01ロット）。**毎晩、口座の額 ÷（入る値×10円）を切り捨てた単位**
  （＝持つ額が口座の額を超えない・借りない）。100万円から、増えた分も次の晩に回す。
- 選び方：8通りのうち、費用 cfd・上の持つ量で、**年あたりの増え方（CAGR）÷ いちばん深い落ち込み（％）がいちばん大きい形**
  （増え方がプラスの形だけ・同じならば落ち込みの小さいほう）。
- 読むだけ：費用 fut・持つ量を2倍と3倍・1単位のまま（増えた分を回さない）・MT5 のテスターと同じ期間（2025-01-06〜2026-11-30）に
  100万円から始めた場合・年末ごとの額。

⚠️ 決まりは PILLAR_PREREG.md「NR12」と下の定数に固定。道具の指紋（このファイル＋NR10F の道具の4つ）が登録の文に無ければ数えない。
⚠️ 出力（nikkei-overnight-size-lab.json / .md）は GitHub 側で作る＝手元から送らない（SYNC禁忌）。研究の記録で、投資助言ではありません。

実行: python nikkei_overnight_size_lab.py check|run --bars nkn-bars   （Actions の nikkei-overnight-size-lab.yml から）
"""
import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys

import numpy as np

import nikkei_nr10_forward as F
import nikkei_overnight_lab as L
import nikkei_overnight_stop_lab as S
import nikkei_random_lab as N

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
CID = "NR12"
CODE_FILES = ("nikkei_overnight_size_lab.py",) + F.CODE_FILES
OUT_JSON = "nikkei-overnight-size-lab.json"
OUT_MD = "nikkei-overnight-size-lab.md"

START_YEN = 1_000_000
YEN_PER_PT = 10                      # 1単位＝1点10円
LEV = 1.0                            # 持つ額 ≦ 口座の額
LEV_READ = (2.0, 3.0)                # 読むだけ
COSTS = {"cfd": 14.0, "fut": 1.0}    # 往復の費用（点）
PICK_COST = "cfd"
STOP_PCT = 1.0
STOP_K = S.LEVELS.index(STOP_PCT)    # NR11 の hits の何番目が 1％ か
SLIP = S.SLIP
QS = (F.KEY, F.KEY_MON, F.KEY_NOTHU, F.KEY_REV)
FORMS = tuple((q, st) for q in QS for st in (False, True))
QNAME = {F.KEY: "Q1 平日の晩ぜんぶ買い", F.KEY_MON: "Q2 月曜の晩だけ買い", F.KEY_NOTHU: "Q3 月〜水の晩を買い",
         F.KEY_REV: "Q4 月〜水は買い・木曜は売り"}
MT5_FROM, MT5_TO = dt.date(2025, 1, 6), dt.date(2026, 11, 30)
NR11_CTX = "995f4e450c4d"            # NR11 の check の晩の並びと値のある晩の指紋
MIN_NIGHTS = 100


def fname(q, stop):
    return f"{QNAME[q]}・{'1％ の損切り' if stop else '損切りなし'}"


# ════════════════════ 晩 ════════════════════

def nights(g, tse):
    """NR11 と同じ平日の晩（入る値と出る値がある晩）"""
    return [r for r in S.build(g, tse) if r["kind"] == "weekday"]


def short_hits(g, rows):
    """売りで数える晩（木曜）の 1％ 上の損切りの当たり {日: (値〔滑りの前〕, 分, 窓か)／None}"""
    B = g.B
    flip = L.Grid({"dates": B["dates"], "o": -B["o"], "h": -B["l"], "l": -B["h"], "c": -B["c"], "v": B["v"]})
    out = {}
    for r in rows:
        if F.is_short(r["d"].isoformat(), F.KEY_REV):
            h = S.first_hit(S.window(flip, r["d"]), -r["E"][0] * (1 + STOP_PCT / 100))
            out[r["d"]] = None if h is None else (-h[0], h[1], h[2])
    return out


def gross(r, q, stop, sh):
    """1単位・費用の前の点（損切りで出た晩は滑り 5点を引く）と、出たわけ（TIME／SL／GAP）と出た値"""
    E, X = r["E"][0], r["X"][0]
    if F.is_short(r["d"].isoformat(), q):
        h = sh.get(r["d"]) if stop else None
        if h is None:
            return E - X, "TIME", X
        return E - h[0] - SLIP, ("GAP" if h[2] else "SL"), h[0]
    h = r["hits"][STOP_K] if stop else None
    if h is None:
        return X - E, "TIME", X
    return h[0] - SLIP - E, ("GAP" if h[2] else "SL"), h[0]


# ════════════════════ 100万円から回す ════════════════════

def simulate(rows, q, stop, sh, cost, lev=LEV, start=START_YEN, d0=None, d1=None, compound=True):
    eq = peak = float(start)
    mdd = 0.0
    worst_pct, worst_yen, n, wins, units, year_end, first, last = 0.0, 0.0, 0, 0, [], {}, None, None
    for r in rows:
        d = r["d"]
        if not F.in_q(d.isoformat(), q) or (d0 and d < d0) or (d1 and r["n"] > d1):
            continue
        E = r["E"][0]
        u = int(math.floor(eq * lev / (E * YEN_PER_PT) + 1e-9)) if compound else 1
        if u <= 0:
            continue
        pnl = u * YEN_PER_PT * (gross(r, q, stop, sh)[0] - cost)
        worst_pct, worst_yen = min(worst_pct, pnl / eq), min(worst_yen, pnl)
        eq += pnl
        peak = max(peak, eq)
        mdd = max(mdd, (peak - eq) / peak)
        n, wins = n + 1, wins + (pnl > 0)
        units.append(u)
        first, last = first or d, r["n"]
        year_end[str(r["n"].year)] = round(eq)
    years = (last - first).days / 365.25 if n else 0.0
    cagr = (eq / start) ** (1 / years) - 1 if n and years > 0 and eq > 0 else None
    return {"final": round(eq), "mult": round(eq / start, 4), "cagr": None if cagr is None else round(cagr, 5),
            "mdd": round(mdd, 5), "mar": None if cagr is None or mdd <= 0 else round(cagr / mdd, 4),
            "worst_pct": round(worst_pct, 5), "worst_yen": round(worst_yen), "nights": n,
            "win": round(wins / n, 4) if n else None, "units_min": min(units) if units else 0,
            "units_max": max(units) if units else 0, "from": first.isoformat() if first else None,
            "to": last.isoformat() if last else None, "years": round(years, 3), "year_end": year_end}


def pick(table):
    """増え方がプラスの形のうち CAGR÷落ち込み がいちばん大きい形（同じなら落ち込みの小さいほう）"""
    ok = [(k, v) for k, v in table.items() if v["cagr"] is not None and v["cagr"] > 0 and v["mar"] is not None]
    if not ok:
        return None
    return max(ok, key=lambda kv: (kv[1]["mar"], -kv[1]["mdd"]))[0]


def key(q, stop):
    return f"{q}{'-SL1' if stop else ''}"


def unkey(k):
    return k[:2], k.endswith("-SL1")


# ════════════════════ 点検に渡す取引 ════════════════════

def audit_rows(rows, q, stop, sh, cost):
    out = []
    for r in rows:
        if not F.in_q(r["d"].isoformat(), q):
            continue
        d, n, E = r["d"], r["n"], r["E"][0]
        side = -1 if F.is_short(d.isoformat(), q) else 1
        g, why, px = gross(r, q, stop, sh)
        ent = (dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=r["E"][1] + 1)).strftime("%Y-%m-%dT%H:%M:%S+09:00")
        if why == "TIME":
            ext = dt.datetime(n.year, n.month, n.day) + dt.timedelta(minutes=r["X"][1])
        else:
            h = (sh.get(d) if side < 0 else r["hits"][STOP_K])
            ext = dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=h[1])
        gp, cp = round(g / E * 100, 6), round(cost / E * 100, 6)
        row = {"study": CID, "market": "index", "symbol": "JPN225", "side": side, "signal_time": ent, "entry_time": ent,
               "exit_time": ext.strftime("%Y-%m-%dT%H:%M:%S+09:00"), "entry_price": round(E, 3), "exit_price": round(px, 3),
               "unit": "pct", "gross": gp, "cost": cp, "net": round(gp - cp, 6), "exit_reason": why,
               "period": next(lab for a, b, lab in L.BLOCKS if a <= d < b)}
        if why == "SL":
            stop_px = E * (1 + side * -STOP_PCT / 100)
            row["stop_price"] = round(stop_px, 3)
            row["r"] = round((g - cost) / abs(E - stop_px), 4)
        out.append(row)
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
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わった（数えない）")


def counts(rows, sh):
    """損益を出さない数え：形ごとの晩・売りの晩・MT5 の期間の晩・最初の晩に持つ単位"""
    c = {"nights": len(rows), "first": rows[0]["d"].isoformat() if rows else None, "last": rows[-1]["n"].isoformat() if rows else None}
    for q in QS:
        sub = [r for r in rows if F.in_q(r["d"].isoformat(), q)]
        c[q] = {"nights": len(sub), "short": sum(1 for r in sub if F.is_short(r["d"].isoformat(), q)),
                "mt5_period": sum(1 for r in sub if r["d"] >= MT5_FROM and r["n"] <= MT5_TO),
                "first_units": int(START_YEN * LEV // (sub[0]["E"][0] * YEN_PER_PT)) if sub else 0}
    return c


def check_stops(c, ctx11):
    stops = []
    if ctx11 != NR11_CTX:
        stops.append(f"(a) 晩の並びと値のある晩が NR11 と違う（{ctx11} ≠ {NR11_CTX}）")
    for q in QS:
        if c[q]["nights"] < MIN_NIGHTS:
            stops.append(f"(b) {QNAME[q]} の晩が {c[q]['nights']}（{MIN_NIGHTS} 未満）")
    return stops


def evaluate(mode, g, tse, waivers=None, root=None, out_json=OUT_JSON, out_md=OUT_MD, now=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    prev = N.load_out(out_json)
    if prev.get("stage") == "done":
        raise SystemExit("🚨 もう数えた（1回だけ）")
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9)))
    with open(os.path.join(root, PREREG), "rb") as f:
        pre_sha = hashlib.sha256(f.read()).hexdigest()
    tse = sorted(tse)
    ctx10 = L.ctx_sha(L.measure(g, L.nights(tse)))
    allrows = S.build(g, tse)
    ctx11 = S.ctx_sha(allrows, ctx10)
    rows = [r for r in allrows if r["kind"] == "weekday"]
    sh = short_hits(g, rows)
    base = {"kind": "backtest", "unit": "yen", "registered": CID,
            "source": "Dukascopy の1分足（JPN.IDX/JPY＝日経225 の CFD・売値）を大阪の先物の時刻で読む（NR10・NR11 と同じ置き場）",
            "generated_jst": now.strftime("%Y-%m-%dT%H:%M+09:00"), "code_sha256": code_sha(), "prereg_sha256": pre_sha,
            "ctx_sha": ctx11, "start_yen": START_YEN, "yen_per_pt": YEN_PER_PT, "lev": LEV, "costs": COSTS, "pick_cost": PICK_COST}
    c = counts(rows, sh)
    if mode == "check":
        stops = check_stops(c, ctx11)
        base.update(stage="check_stopped" if stops else "checked", stops=stops, counts=c)
        write(base, out_json, out_md)
        return base
    if prev.get("stage") not in ("checked", "audit_stopped") or prev.get("code_sha256") != code_sha():
        raise SystemExit("🚨 同じ道具の check がまだ（check → run の順・check で止まっていれば数えない）")
    if prev.get("ctx_sha") != ctx11:
        raise SystemExit("🚨 晩の並びか値のある晩が check のときと違う＝check からやり直す")
    base["counts"] = prev.get("counts")
    table = {cn: {key(q, st): simulate(rows, q, st, sh, cost) for q, st in FORMS} for cn, cost in COSTS.items()}
    best = pick(table[PICK_COST])
    extra = {}
    if best:
        q, st = unkey(best)
        import result_audit as RA
        ctx = RA.Context(kind="trade", one_at_a_time=True, no_friday=True, missing_ratio=0.0)
        try:
            aud = RA.gate(audit_rows(rows, q, st, sh, COSTS[PICK_COST]), ctx, CID, root=root, waivers=waivers)
        except RA.AuditError as ex:
            base.update(stage="audit_stopped", note=str(ex))
            write(base, out_json, out_md)
            return base
        base.update(audit_fingerprint=aud["fingerprint"][:12], audit_flags=[f["check"] for f in aud["findings"]])
        extra = {"lev": {str(lv): simulate(rows, q, st, sh, COSTS[PICK_COST], lev=lv) for lv in LEV_READ},
                 "one_unit": {cn: simulate(rows, q, st, sh, cost, compound=False) for cn, cost in COSTS.items()},
                 "mt5": {cn: simulate(rows, q, st, sh, cost, d0=MT5_FROM, d1=MT5_TO) for cn, cost in COSTS.items()}}
    base.update(stage="done", result={"table": table, "pick": best, "pick_fut": pick(table["fut"]), "extra": extra})
    write(base, out_json, out_md)
    return base


# ════════════════════ 出力 ════════════════════

def _yen(x):
    return f"{x:,.0f}円"


def _pc(x, d=1):
    return "—" if x is None else f"{x * 100:+.{d}f}％"


def render_md(d):
    L_ = [f"# NR12 日経225の夜：100万円から回すとどこまで増えるか（8通り・読むだけ）", "",
          f"更新: {d['generated_jst']}（GitHub Actions）。事前登録＝`{PREREG}`「NR12」（道具の指紋 `{d['code_sha256'][:12]}`）。"
          f"段階：**{d['stage']}**", "",
          "- 晩と値段＝NR10・NR11 と同じ（平日の晩・引けの直前に入り、次の東証の日の 8:45 の寄りで出る・Dukascopy の1分足）。"
          "形＝NR10F の Q1〜Q4。1単位＝1点10円（マイクロ先物1枚・BigBoss の 0.01ロット）。**毎晩、口座の額÷（入る値×10円）の単位だけ持つ"
          "（持つ額が口座の額を超えない＝借りない）**。選び方＝費用 14点（CFD）で「年あたりの増え方 ÷ いちばん深い落ち込み」がいちばん大きい形", ""]
    if d.get("stops"):
        L_ += ["**止まった**：" + "／".join(d["stops"]), ""]
    c = d.get("counts") or {}
    if c:
        L_ += ["## 数え（損益なし）", "", f"- 平日の晩 {c['nights']}（{c['first']}〜{c['last']}）"]
        L_ += [f"- {QNAME[q]}：{c[q]['nights']}晩（うち売り {c[q]['short']}）・MT5 の期間 {c[q]['mt5_period']}晩・最初の晩の単位 {c[q]['first_units']}"
               for q in QS if q in c]
        L_.append("")
    res = d.get("result")
    if res:
        for cn, title in (("cfd", "費用 14点（CFD）"), ("fut", "費用 1点（先物・読むだけ）")):
            L_ += [f"## 8通り：{title}・100万円から", "",
                   "| 形 | 晩 | 終わりの額 | 何倍 | 年あたり | いちばん深い落ち込み | 増え方÷落ち込み | いちばん悪い晩 | 勝ち | 単位 |",
                   "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|"]
            for q, st in FORMS:
                v = res["table"][cn][key(q, st)]
                mark = " ⭐" if cn == "cfd" and key(q, st) == res["pick"] else ""
                mar = "—" if v["mar"] is None else format(v["mar"], ".2f")
                win = "—" if v["win"] is None else format(v["win"] * 100, ".0f") + "%"
                L_.append(f"| {fname(q, st)}{mark} | {v['nights']} | {_yen(v['final'])} | {v['mult']:.2f} | {_pc(v['cagr'])} | "
                          f"{_pc(-v['mdd'])} | {mar} | {_pc(v['worst_pct'], 2)}（{_yen(v['worst_yen'])}） | {win} | {v['units_min']}〜{v['units_max']} |")
            L_.append("")
        if res["pick"]:
            q, st = unkey(res["pick"])
            v, ex = res["table"]["cfd"][res["pick"]], res["extra"]
            L_ += [f"## 選ばれた形：{fname(q, st)}", "",
                   f"- 費用 14点・借りない持ち方：**100万円 → {_yen(v['final'])}**（{v['from']}〜{v['to']}・{v['years']:.1f}年・"
                   f"年あたり {_pc(v['cagr'])}・いちばん深い落ち込み {_pc(-v['mdd'])}）",
                   "- 年末ごとの額：" + "・".join(f"{y} {_yen(x)}" for y, x in v["year_end"].items()),
                   "- 費用 1点（先物）なら：" + _yen(res["table"]["fut"][res["pick"]]["final"]) + f"（費用 1点でいちばん良い形は {fname(*unkey(res['pick_fut'])) if res['pick_fut'] else '無し'}）",
                   "- 1単位のまま（増えた分を回さない）：" + "・".join(f"{cn} {_yen(x['final'])}" for cn, x in ex["one_unit"].items()),
                   "- 持つ量を増やした場合（読むだけ・借りて持つ＝落ち込みも大きくなる）："
                   + "／".join(f"{lv}倍 {_yen(x['final'])}（落ち込み {_pc(-x['mdd'])}・いちばん悪い晩 {_pc(x['worst_pct'], 2)}）" for lv, x in ex["lev"].items()),
                   "- MT5 のテスターと同じ期間（2025-01-06〜2026-11-30）に100万円から："
                   + "・".join(f"{cn} {_yen(x['final'])}（落ち込み {_pc(-x['mdd'])}）" for cn, x in ex["mt5"].items()), ""]
        else:
            L_ += ["## 選ばれた形：無し（費用 14点でどの形も増えない）", ""]
        if d.get("audit_fingerprint"):
            L_.append(f"- 点検の指紋 `{d['audit_fingerprint']}`・印 {d.get('audit_flags') or 'なし'}")
    if d.get("note"):
        L_ += ["", f"- {d['note']}"]
    L_ += ["", "## 正直な限界", "",
           "- 同じデータ（2021〜2026年）を何度も見たあとの数え直しで、8通りから良いものを選んだ数字＝これから同じに増える証拠ではない（確かめは前向きの NR10F）",
           "- 値段は CFD の売値の1分足。費用は決めた値（CFD 14点・先物 1点）で、本当の売り買いの差・スワップは MT5 のテスターで確かめる",
           "- 夜間立会の外の窓・急落のときの売買の停止（サーキットブレーカー）・値幅制限は、損切りがあっても守れない",
           "", "---", "", "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L_) + "\n"


def write(d, out_json, out_md):
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=float)
        f.write("\n")
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(render_md(d))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mode", choices=["check", "run"])
    ap.add_argument("--bars", default="nkn-bars")
    ap.add_argument("--waive", action="append", default=[], help="点検の warning に理由を付ける（名前=理由）")
    a = ap.parse_args(argv)
    w = dict(x.split("=", 1) for x in a.waive if "=" in x and x.split("=", 1)[1].strip())
    g = L.load_grid(a.bars)
    d = evaluate(a.mode, g, N.tse_days(), waivers=w)
    print(f"{CID} {d.get('stage')}")
    if d.get("stops"):
        print("止まった：" + "／".join(d["stops"]))
    elif d.get("note"):
        print(d["note"])
    with open(OUT_MD, encoding="utf-8") as f:
        print(f.read())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
