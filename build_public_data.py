# -*- coding: utf-8 -*-
"""サイトに載せる為替・金・原油の数字を、載せてよいと確かめられた公式の出どころから集めて public-data.json に書く。

🆕 2026-12-23 オーナー「問題がありそうなものは全部外す」→「おすすめの形で進めて」＝Yahoo の数字をページに出すのをやめた代わり。
  - 為替＝ECB（欧州中央銀行）の参照レート。1日1回（中央ヨーロッパ時間16時ごろ）。
      条件: 出典を書けば商用でも無料で再利用できる・加工したらそう書く
      https://www.ecb.europa.eu/stats/ecb_statistics/governance_and_quality_framework/html/usage_policy.en.html
  - 金・原油＝世界銀行 Pink Sheet（月の平均・月1回）。CC BY 4.0・出典を書く
      https://www.worldbank.org/ext/en/legal/terms-conditions/datasets
⚠️ Yahoo・CNN・東証・日経などの数字をここに足さない（tests/test_public_data.py が見張る）。
取れなかった部分は前の中身を残す（日付つき＝古くなったらページ側が出さない）。

実行: python build_public_data.py
"""
import datetime as dt
import io
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "public-data.json")
LONG = os.path.join(ROOT, "historical-long.json")
ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
WB_PAGE = "https://www.worldbank.org/en/research/commodity-markets"
CURRENCIES = ("USD", "JPY", "GBP", "AUD")          # 1ユーロあたり
PAIRS = (("USD", "JPY", "ドル円", 2), ("EUR", "JPY", "ユーロ円", 2), ("GBP", "JPY", "ポンド円", 2),
         ("AUD", "JPY", "豪ドル円", 2), ("EUR", "USD", "ユーロドル", 4), ("GBP", "USD", "ポンドドル", 4),
         ("AUD", "USD", "豪ドル米ドル", 4), ("EUR", "AUD", "ユーロ豪ドル", 4), ("GBP", "AUD", "ポンド豪ドル", 4))
COMMODITIES = {"Gold": "gold", "Crude oil, average": "oil"}
FX_STALE_DAYS = 7            # クリスマス・復活祭の休みを見込む
COMMODITY_STALE_DAYS = 75    # 月の平均は翌月の初めに出る
JST = dt.timezone(dt.timedelta(hours=9))


def _get(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def parse_ecb(xml):
    """ECB の XML -> [[日付, {通貨: 1ユーロあたり}]]（古い順）。4通貨そろわない日は飛ばす。"""
    out = []
    for day in ET.fromstring(xml).iter():
        t = day.attrib.get("time")
        if not t:
            continue
        rates = {c.attrib.get("currency"): c.attrib.get("rate") for c in day}
        try:
            row = {c: float(rates[c]) for c in CURRENCIES}
        except (KeyError, TypeError, ValueError):
            continue
        if all(v > 0 for v in row.values()):
            out.append([t, row])
    return sorted(out, key=lambda x: x[0])


_NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def read_xlsx_sheet(raw, sheet_name):
    """xlsx の1枚を [{列の記号: 値}] で読む（標準ライブラリだけ＝Actions に部品を足さない）。"""
    z = zipfile.ZipFile(io.BytesIO(raw))
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", _NS):
            shared.append("".join(t.text or "" for t in si.iter("{%s}t" % _NS["m"])))
    rid = next(s.attrib["{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"]
               for s in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", _NS) if s.attrib["name"] == sheet_name)
    target = next(r.attrib["Target"] for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")) if r.attrib["Id"] == rid)
    path = target.lstrip("/") if target.startswith("/") else "xl/" + target
    rows = []
    for row in ET.fromstring(z.read(path)).iter("{%s}row" % _NS["m"]):
        r = {}
        for c in row.findall("m:c", _NS):
            v = c.find("m:v", _NS)
            if v is None or v.text is None:
                continue
            r[re.match(r"[A-Z]+", c.attrib["r"]).group()] = shared[int(v.text)] if c.attrib.get("t") == "s" else v.text
        rows.append(r)
    return rows


def parse_pink_sheet(rows):
    """月の平均の表 -> {"months": [YYYY-MM], "gold": [...], "oil": [...]}。そろわない月は飛ばす。"""
    cols = {}
    out = {"months": [], **{k: [] for k in COMMODITIES.values()}}
    for r in rows:
        if len(cols) < len(COMMODITIES):
            for col, v in r.items():
                if str(v).strip() in COMMODITIES:
                    cols[COMMODITIES[str(v).strip()]] = col
            continue
        m = re.fullmatch(r"(\d{4})M(\d{2})", str(r.get("A", "")).strip())
        if not m:
            continue
        try:
            vals = {k: float(r[c]) for k, c in cols.items()}
        except (KeyError, ValueError):
            continue
        out["months"].append(f"{m.group(1)}-{m.group(2)}")
        for k, v in vals.items():
            out[k].append(round(v, 2))
    return out


def fetch_commodities():
    page = _get(WB_PAGE).decode("utf-8", "replace")
    m = re.search(r'https://thedocs\.worldbank\.org/[^"\']*CMO-Historical-Data-Monthly\.xlsx', page)
    if not m:
        raise ValueError("月次の表のリンクが見つからない")
    d = parse_pink_sheet(read_xlsx_sheet(_get(m.group(0)), "Monthly Prices"))
    if len(d["months"]) < 700:
        raise ValueError(f"月の数が少なすぎる（{len(d['months'])}）")
    return d


def load(path=OUT):
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


# ── ページ側が使う計算（出どころはどれも public-data.json）──
def pair(row, base, quote):
    return (1.0 if quote == "EUR" else row[quote]) / (1.0 if base == "EUR" else row[base])


def fresh_fx(doc, today):
    """ページに出してよい為替の点 [[日付, {通貨: 値}]]。古い・2日分ない ときは []。"""
    pts = (doc.get("fx") or {}).get("points") or []
    if len(pts) < 2 or (today - dt.date.fromisoformat(pts[-1][0])).days >= FX_STALE_DAYS:
        return []
    return pts


def _change(pts, base, quote, days):
    """days 日前（暦日。その日が休みなら、その前の日）と比べた変化率%。無ければ None。"""
    target = (dt.date.fromisoformat(pts[-1][0]) - dt.timedelta(days=days)).isoformat()
    old = [p for p in pts if p[0] <= target]
    if not old:
        return None
    return (pair(pts[-1][1], base, quote) / pair(old[-1][1], base, quote) - 1) * 100


def fx_table(doc, today):
    """9つの通貨ペア [{name, digits, value, prev, d1, w1, m1}]。d1＝1つ前の発表日と比べた変化率%。"""
    pts = fresh_fx(doc, today)
    out = []
    for b, q, name, digits in (PAIRS if pts else ()):
        now, prev = pair(pts[-1][1], b, q), pair(pts[-2][1], b, q)
        out.append({"name": name, "key": (b + q).lower(), "digits": digits, "value": now, "prev": prev,
                    "d1": (now / prev - 1) * 100, "w1": _change(pts, b, q, 7), "m1": _change(pts, b, q, 30)})
    return out


def currency_strength(doc, today):
    """通貨の強弱＝1つ前の発表日から、ほかの4通貨に対して平均で何%動いたか。"""
    pts = fresh_fx(doc, today)
    if not pts:
        return {}
    cur = ("EUR",) + CURRENCIES
    return {c: sum((pair(pts[-1][1], c, o) / pair(pts[-2][1], c, o) - 1) * 100 for o in cur if o != c) / (len(cur) - 1)
            for c in cur}


def commodity_table(doc, today):
    """金・原油の月の平均 [{name, unit, value, mom, yoy}] と月（YYYY-MM）。古ければ ([], None)。"""
    c = doc.get("commodity") or {}
    months = c.get("months") or []
    if len(months) < 13:
        return [], None
    y, m = map(int, months[-1].split("-"))
    if (today - dt.date(y, m, 1)).days >= COMMODITY_STALE_DAYS:
        return [], None
    rows = [{"name": n, "unit": u, "value": c[k][-1], "mom": (c[k][-1] / c[k][-2] - 1) * 100,
             "yoy": (c[k][-1] / c[k][-13] - 1) * 100}
            for k, n, u in (("gold", "金", "ドル／オンス"), ("oil", "原油（3つの平均）", "ドル／バレル"))]
    return rows, months[-1]


def long_series(doc, long_doc):
    """長期チャート {gold, usdjpy, oil: ([年], [値])}。
    金＝1959年まで米国の公定価格・1960年から世界銀行の年平均。ドル円＝固定相場→FRB の年末値→今年は ECB の最新。原油＝世界銀行の年平均。"""
    c = doc.get("commodity") or {}
    years = {}
    for i, mo in enumerate(c.get("months") or []):
        years.setdefault(mo[:4], []).append(i)
    avg = {k: ([y for y in sorted(years)], [round(sum(c[k][i] for i in years[y]) / len(years[y]), 2) for y in sorted(years)])
           for k in ("gold", "oil")} if years else {"gold": ([], []), "oil": ([], [])}
    s = long_doc.get("series") or {}
    g, u = s.get("gold") or {"dates": [], "prices": []}, s.get("usdjpy") or {"dates": [], "prices": []}
    first = avg["gold"][0][0] if avg["gold"][0] else "9999"
    head = [(d, p) for d, p in zip(g["dates"], g["prices"]) if d < first]
    fx_d, fx_p = list(u["dates"]), list(u["prices"])
    pts = (doc.get("fx") or {}).get("points") or []
    if pts and fx_d and pts[-1][0][:4] > fx_d[-1]:
        # 年をまたいだら、前の年の最後の点も ECB の90日分から補う
        for y in sorted({p[0][:4] for p in pts if p[0][:4] > fx_d[-1]}):
            row = [p for p in pts if p[0][:4] == y][-1][1]
            fx_d.append(y)
            fx_p.append(round(pair(row, "USD", "JPY"), 2))
    return {"gold": ([d for d, _ in head] + avg["gold"][0], [p for _, p in head] + avg["gold"][1]),
            "usdjpy": (fx_d, fx_p), "oil": avg["oil"]}


def main():
    doc, ok = load(), True
    try:
        pts = parse_ecb(_get(ECB_URL))
        if len(pts) < 30:
            raise ValueError(f"日の数が少なすぎる（{len(pts)}）")
        doc["fx"] = {"source": "ECB（欧州中央銀行）ユーロの参照レート", "points": pts}
        print(f"  OK 為替: {len(pts)}日・最新 {pts[-1][0]}")
    except Exception as e:
        ok = False
        print(f"  NG 為替（前の値を残す）: {type(e).__name__}: {str(e)[:120]}")
    try:
        doc["commodity"] = {"source": "世界銀行 Commodity Price Data（The Pink Sheet）", **fetch_commodities()}
        print(f"  OK 金・原油: 最新 {doc['commodity']['months'][-1]}")
    except Exception as e:
        ok = False
        print(f"  NG 金・原油（前の値を残す）: {type(e).__name__}: {str(e)[:120]}")
    if not doc:
        return 1
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
