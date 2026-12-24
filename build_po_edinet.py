# -*- coding: utf-8 -*-
"""上場会社の公募増資の一覧と日付（発表・値決め・受渡）を EDINET の有価証券届出書から集める（2026-12-24 オーナー「件数を集めて数える」）。

⚠️ 値動きは一切読まない（事前登録の前の、件数の確かめ）。手動の実行だけ（定時の予約なし）。
拾うもの＝証券コードのある会社の 有価証券届出書(030)・その訂正(040)・発行登録追補書類(100)。
本文を読むもの＝100 の全部と、出してから3〜25日のあいだに訂正が出た 030（値決めのある公募の形。第三者割当の多くはここで落ちる）と、その訂正。
残すもの＝日付のまわりの短い抜き書きだけ（読み方をあとで直せるように）。

置き場（GitHub 側で生成＝ローカルから push しない）：
  po-edinet/state.json   取り終えた日・失敗  ／ po-edinet/index.csv  一覧  ／ po-edinet/docs.jsonl.gz  抜き書き
EDINET への間隔は edinet-yuho と同じ（一覧 1.2秒・書類 1.5秒）・1本ずつ順番に。

実行: python build_po_edinet.py [--max-minutes 150] [--probe-days 2025-06-02,2025-06-03]
"""
import argparse
import csv
import datetime as dt
import gzip
import json
import os
import re
import time
import unicodedata

import build_edinet_yuho as Y

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "po-edinet")
START = dt.date(2021, 8, 2)                # これより前は一覧に該当の書類が残っていない（2017・2019・2021年2月の試し読みで0件）
OLD = [dt.date(2017, 6, 1), dt.date(2019, 6, 3), dt.date(2021, 6, 1)]   # その証拠を残す日（一覧の件数と、種類が空の件数）
TYPES = {"030", "040", "100"}
FIELDS = ["id", "submit", "type", "ord", "form", "sec", "edinet", "filer", "desc", "parent", "csv", "withdrawn"]
KEYS = ("受渡期日", "受渡年月日", "発行価格等決定日", "価格等決定日", "払込期日", "申込期間", "第三者割当", "一般募集", "引受人の買取引受", "新規上場", "上場予定日", "安定操作")
WIDTH, HITS, MAX_FAIL = 170, 4, 3


def rows_from_list(res):
    """1日分の一覧 → 拾う行。証券コードが無いもの（未上場・投信など）は落とす"""
    out = []
    for d in res:
        if str(d.get("docTypeCode") or "") in TYPES and (d.get("secCode") or "").strip():
            out.append({"id": d["docID"], "submit": d.get("submitDateTime") or "", "type": d["docTypeCode"], "ord": d.get("ordinanceCode") or "", "form": d.get("formCode") or "", "sec": d["secCode"].strip(),
                        "edinet": d.get("edinetCode") or "", "filer": d.get("filerName") or "", "desc": d.get("docDescription") or "", "parent": d.get("parentDocID") or "", "csv": d.get("csvFlag") or "", "withdrawn": d.get("withdrawalStatus") or ""})
    return out


def day(s):
    return dt.date.fromisoformat(s[:10])


def wanted(index):
    """本文を読む書類の番号。先に 030（3〜25日のあいだに同じ会社の訂正があるもの）とその訂正、社債がほとんどの 100 は最後。新規公開時の届出は読まない"""
    rows = sorted((r for r in index.values() if len(r["submit"]) >= 10 and "新規公開時" not in r["desc"]), key=lambda r: (r["submit"], r["id"]))
    am = {}
    for r in rows:
        if r["type"] == "040":
            am.setdefault(r["edinet"], []).append(r)
    out, late = [], []
    for r in rows:
        if r["type"] == "100":
            late.append(r["id"])
        elif r["type"] == "030":
            k = [a["id"] for a in am.get(r["edinet"], []) if 3 <= (day(a["submit"]) - day(r["submit"])).days <= 25]
            if k:
                out += [r["id"]] + k
    return list(dict.fromkeys(out + late))


def snips(texts):
    """本文（XBRL→CSV）→ {言葉: [まわりの抜き書き]}"""
    out = {}
    for _n, t in sorted(texts.items()):
        for f in csv.reader(t.splitlines(True), delimiter="\t"):
            if len(f) < 9 or not f[8]:
                continue
            s = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", Y.strip_html(f[8]) if "<" in f[8] else f[8]))
            for k in KEYS:
                for m in re.finditer(k, s):
                    h = out.setdefault(k, [])
                    x = s[max(0, m.start() - 60): m.end() + WIDTH]
                    if len(h) < HITS and x not in h:
                        h.append(x)
    return out


def load(p, d):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else d


def read_index(o=OUT):
    p = os.path.join(o, "index.csv")
    return {r["id"]: r for r in csv.DictReader(open(p, encoding="utf-8", newline=""))} if os.path.exists(p) else {}


def read_docs(o=OUT):
    p = os.path.join(o, "docs.jsonl.gz")
    return {r["id"]: r for r in map(json.loads, gzip.open(p, "rt", encoding="utf-8"))} if os.path.exists(p) else {}


def save(o, state, index, docs):
    os.makedirs(o, exist_ok=True)
    with open(os.path.join(o, "index.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(index.values(), key=lambda r: (r["submit"], r["id"])))
    with open(os.path.join(o, "docs.jsonl.gz"), "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as g:
        for r in sorted(docs.values(), key=lambda r: r["id"]):
            g.write((json.dumps(r, ensure_ascii=False) + "\n").encode("utf-8"))
    json.dump(state, open(os.path.join(o, "state.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)


def collect(key, minutes, days=None, out=OUT, list_fn=Y.api_list, doc_fn=Y.api_doc_csv, sleep=time.sleep, clock=time.time, today=None):
    t0 = clock()
    left = lambda: minutes - (clock() - t0) / 60   # noqa: E731
    state, index, docs = load(os.path.join(out, "state.json"), {"done": [], "fail": {}}), read_index(out), read_docs(out)
    done, today = set(state["done"]), today or dt.datetime.now(Y.JST).date()
    todo = days or OLD + [d for d in (START + dt.timedelta(i) for i in range((today - START).days)) if d.weekday() < 5]
    todo = [d for d in todo if d.isoformat() not in done]
    err = 0
    for n, d in enumerate(todo):                      # ① 一覧。日が抜けたまま②に進んでも、次の実行で取り直す
        if left() <= 0:
            break
        try:
            res = list_fn(d.isoformat(), key)
            state.setdefault("raw", {})[d.isoformat()] = [len(res), sum(not x.get("docTypeCode") for x in res)]
            for r in rows_from_list(res):
                index[r["id"]] = r
            done.add(d.isoformat())
        except Exception as ex:  # noqa: BLE001
            err += 1
            state.setdefault("list_errors", {})[d.isoformat()] = type(ex).__name__
        sleep(Y.LIST_WAIT)
        if n % 300 == 299:
            state["done"] = sorted(done)
            save(out, state, index, docs)
    state["done"] = sorted(done)
    pend = [i for i in wanted(index) if i not in docs and state["fail"].get(i, 0) < MAX_FAIL]
    n = 0
    for i in pend:                                    # ② 本文
        if left() <= 0:
            break
        try:
            t = doc_fn(i, key)
            docs[i] = {"id": i, "files": len(t), "snips": snips(t)}
        except Exception as ex:  # noqa: BLE001
            state["fail"][i] = state["fail"].get(i, 0) + 1
            state["last_doc_error"] = type(ex).__name__
        n += 1
        sleep(Y.DOC_WAIT)
        if n % 300 == 0:
            save(out, state, index, docs)
    save(out, state, index, docs)
    return {"一覧の残り日": len([d for d in todo if d.isoformat() not in done]), "一覧の失敗": err, "一覧の書類": len(index), "読む書類": len(wanted(index)), "読んだ書類": len(docs), "中身なし": sum(not r["files"] for r in docs.values())}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-minutes", type=float, default=150)
    ap.add_argument("--probe-days", default="")
    a = ap.parse_args(argv)
    key = os.environ.get("EDINET_API_KEY", "").strip()
    if not key:
        raise SystemExit("❌ EDINET_API_KEY が未設定です（Actions の Secrets）")
    print(json.dumps(collect(key, a.max_minutes, [dt.date.fromisoformat(x) for x in a.probe_days.split(",") if x] or None), ensure_ascii=False))


if __name__ == "__main__":
    main()
