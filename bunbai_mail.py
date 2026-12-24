# -*- coding: utf-8 -*-
"""立会外分売の「あすの分売」を前の晩にメールで知らせる（2026-12-24 オーナー「作ってください」・PILLAR_PREREG.md「BB1F」）。

- 元＝TDnet の開示「立会外分売実施に関するお知らせ」（前の日の夕方に出る）。分売の値段・割引・申し込みの上限を PDF から読む
- 送る＝平日 17:30〜23:59 JST。分売が無い日は送らない。同じ内容は1通だけ（あとから増えたら、もう1通）
- 当たり外れは自分の記録（手元の research/bunbai_record.py）。このリポジトリには置かない
⚠️ 読むだけ・申し込みはしない。自分用のメール。投資助言ではない。

  python bunbai_mail.py --find bunbai-tomorrow.json   # 取る（印の名前を GITHUB_OUTPUT に書く）
  python bunbai_mail.py --send bunbai-tomorrow.json   # 送る（--dry-run で表示だけ）
"""
import argparse, datetime as dt, hashlib, io, json, os, re, smtplib, sys, time, unicodedata      # noqa: E401

import tdnet_events as T

HERE = os.path.dirname(os.path.abspath(__file__))
JST = dt.timezone(dt.timedelta(hours=9))
WD = "月火水木金土日"
OPEN, LATE, BACK = (17, 30), 21, 10      # 送り始め・この時を過ぎても開示が読めなければ失敗にする・予定の開示をさかのぼる暦日


def kind(title):
    """開示の題名 → do＝あすの実施／plan＝これからの予定／None＝終了・中止・ほか"""
    s = unicodedata.normalize("NFKC", title or "")
    if "分売" not in s or re.search(r"終了|結果|中止|延期|取りやめ|訂正", s): return None
    return "do" if "実施に" in s or "実施の" in s or "実施決定" in s or "条件決定" in s else "plan"


def flat(text): return re.sub(r"\s+", "", unicodedata.normalize("NFKC", text or ""))


def num(m): return float(m.group(1).replace(",", "")) if m else None


def ymd(m, k=1): return f"{int(m[k])}-{int(m[k + 1]):02d}-{int(m[k + 2]):02d}" if m else None


def parse(text):
    """PDF の文字 → {date, price, base, pct, limit, shares, start, end}。読めない所は None"""
    s = flat(text); s = s[s.find("分売予定株"):] if "分売予定株" in s else s; D = r"(20\d\d)年(\d{1,2})月(\d{1,2})日"
    span = re.search(r"予定(?:期間|日).{0,6}?" + D + r"(?:\(.\))?[~〜～から\-－―]+(?:(20\d\d)年)?(?:(\d{1,2})月)?(\d{1,2})日", s)
    base = re.search(r"(?:基準|ご参考|参考).{0,60}?日(?:\(.\))?(?:の?終値)?(?:金)?([\d,]+(?:\.\d+)?)円", s)
    o = {"date": ymd(re.search(r"分売実施日.{0,4}?" + D, s)), "price": num(re.search(r"分売の?(?:値段|価格).{0,4}?([\d,]+(?:\.\d+)?)円", s)), "base": num(base), "pct": num(re.search(r"ディスカウント率.{0,3}?([\d.]+)%", s)),
         "limit": num(re.search(r"(?:1人|一人|1名|一名)につき([\d,]+)株", s)), "shares": num(re.search(r"株式数.{0,2}?([\d,]+)株", s)), "start": ymd(span), "end": None}
    if span: o["end"] = f"{int(span[4] or span[1])}-{int(span[5] or span[2]):02d}-{int(span[6]):02d}"
    return o


def right(e):
    """値段・基準の値・割引率が、たがいに合っているか（読み違いの見張り）"""
    return bool(e["price"] and e["base"] and e["pct"]) and abs(1 - e["price"] / e["base"] - e["pct"] / 100) < .003


def pdf(doc, getter=T.get):
    import pypdf
    b = getter(f"{T.BASE}{doc}.pdf", binary=True); return "\n".join(p.extract_text() or "" for p in pypdf.PdfReader(io.BytesIO(b)).pages)


def closed(path=os.path.join(HERE, "economic-events.json")):
    """東証が休みの日"""
    try: ev = json.load(open(path, encoding="utf-8")).get("events", [])
    except (OSError, ValueError): return set()
    return {str(e.get("datetime"))[:10] for e in ev if e.get("category") == "market_holiday" and "日本" in str(e.get("name", ""))}


def find(now, fetch=T.fetch_day, read=pdf, back=BACK):
    """→ {day, do: きょう出た実施の開示, plan: まだ始まっていない予定}・きょうの一覧が読めなければ None"""
    day = now.date(); got = fetch(day)
    if got is None: return None
    do, plan, seen = [], [], set()
    for k in range(back + 1):
        d = day - dt.timedelta(days=k); z = got if not k else (fetch(d) if d.weekday() < 5 else None)
        for r in (z[1] if z else []):
            w = kind(r["title"])
            if not w or r["doc"] in seen or (w == "do" and k): continue
            seen.add(r["doc"])
            try: e = parse(read(r["doc"]))
            except Exception as x: print("  ⚠️ PDF を読めない", r["code"], type(x).__name__); e = parse("")      # noqa: BLE001
            e.update(code=r["code"], name=r["name"], doc=r["doc"], out=f"{d} {r['time']}"); (do if w == "do" else plan).append(e)
    did = {e["code"] for e in do}; plan = [e for e in plan if e["code"] not in did and (e["end"] or "") > day.isoformat()]
    return {"day": day.isoformat(), "do": sorted(do, key=lambda e: e["code"]), "plan": sorted(plan, key=lambda e: e["start"])}


def key(z): return "bunbai-" + z["day"] + "-" + hashlib.sha256("|".join(e["doc"] for e in z["do"]).encode()).hexdigest()[:10] if z and z["do"] else ""


def jp(d): x = dt.date.fromisoformat(d); return f"{x.month}/{x.day}（{WD[x.weekday()]}）"


def build(z):
    """→ (件名, 本文)"""
    L = []
    for e in z["do"]:
        L += [f"■ {e['code']} {e['name']}"]
        if e["price"]:
            L += [f"・分売の値段　{e['price']:,.0f}円" + (f"（前の終値 {e['base']:,.0f}円より {e['pct']:.2f}％安い）" if right(e) else "（割引は開示で確かめてください）"), f"・100株の代金　{e['price'] * 100:,.0f}円"]
        else: L += ["・値段を自動で読めませんでした。下の開示で確かめてください"]
        L += [f"・分売の日　{jp(e['date'])}" if e["date"] else "・分売の日　開示で確かめてください"] + ([f"・申し込みの上限　1人 {e['limit']:,.0f}株" + (f"（全部で {e['shares']:,.0f}株）" if e["shares"] else "")] if e["limit"] else []) + [f"・開示　{T.BASE}{e['doc']}.pdf", ""]
    if z["plan"]:
        L += ["■ これからの予定（値段は前の日の夕方に決まります）"] + [f"・{e['code']} {e['name']}　{jp(e['start'])}〜{jp(e['end'])}のどこか" + (f"・上限 {e['limit']:,.0f}株" if e["limit"] else "") for e in z["plan"] if e["start"]] + [""]
    L += ["■ することの順番", "1. 申し込むかを決める（扱っているか・締め切りは、証券会社の画面で確かめる）", "2. 当たったら、分売の日の寄りで売る（決まりは「全部申し込む・寄りで売る」）", "3. 当たり外れを Claude に伝える（例：「3657 楽天 100株申し込み 外れ」）。外れと、申し込まなかった分も大事な記録です", "",
          "自分用の記録のためのメールで、投資の助言ではありません。中止や延期になることもあります。"]
    days = sorted({e["date"] for e in z["do"] if e["date"]}); when = "・".join(jp(d) for d in days) or "あす"
    return f"📦 {when}の立会外分売 {len(z['do'])}件：" + "・".join(f"{e['code']} {e['name']}" for e in z["do"]), "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--find"); ap.add_argument("--send"); ap.add_argument("--now"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args(argv)
    now = dt.datetime.fromisoformat(a.now).replace(tzinfo=JST) if a.now else dt.datetime.now(JST)
    if a.find:
        z = find(now); k = key(z); json.dump(z or {}, open(a.find, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("実施", len(z["do"]) if z else "一覧が読めない", "予定", len(z["plan"]) if z else "-", k)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f: f.write(f"key={k}\n")
        return 1 if z is None and now.hour >= LATE and now.weekday() < 5 and now.date().isoformat() not in closed() else 0
    z = json.load(open(a.send, encoding="utf-8"))
    if not z.get("do"): print("分売なし＝送らない"); return 0
    subject, body = build(z); sender, pw = os.environ.get("GMAIL_USER", ""), os.environ.get("GMAIL_APP_PASSWORD", "")
    if a.dry_run: print(f"Subject: {subject}\n\n{body}"); return 0
    if not sender or not pw: print("⚠️ 送信の設定が無い"); return 1
    import mail_html
    msg = mail_html.message(subject, body, sender, os.environ.get("ALERT_RECIPIENT", "") or sender)
    for n in range(3):
        try:
            with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as s: s.login(sender, pw); s.send_message(msg)
            print("✅ 送信しました"); return 0
        except (OSError, smtplib.SMTPException) as x: print("  ⚠️ 送れない", type(x).__name__); time.sleep(5 * (n + 1))
    return 1


if __name__ == "__main__": sys.exit(main())
