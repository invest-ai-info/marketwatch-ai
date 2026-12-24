# -*- coding: utf-8 -*-
"""立会外分売の「あすの分売」を前の晩にメールで知らせる（2026-12-24 オーナー「作ってください」・PILLAR_PREREG.md「BB1F」）。

- 元＝東証の公式ページ「立会外分売情報」（前の晩の 16:33〜17:09 に載る・過去2週間分）。2026-12-24 に TDnet から切り替えた
  （TDnet は自動の読み取りを断っているため・オーナー「切り替える」）。東証のページは「高頻度・高負荷の自動取得は遠慮」＝1晩に3回まで（bunbai-mail.yml）
- 送る＝平日 17:30〜23:59 JST。分売が無い日は送らない。同じ内容は1通だけ
- 載らないもの：これからの予定（何日から何日のどこか）・名古屋だけに上場する株
- 当たり外れは自分の記録（手元の research/bunbai_record.py）。このリポジトリには置かない
⚠️ 読むだけ・申し込みはしない。自分用のメール。投資助言ではない。

  python bunbai_mail.py --find bunbai-tomorrow.json   # 取る（印の名前を GITHUB_OUTPUT に書く）
  python bunbai_mail.py --send bunbai-tomorrow.json   # 送る（--dry-run で表示だけ）
"""
import argparse, datetime as dt, hashlib, html, json, os, re, smtplib, sys, time, unicodedata, urllib.request      # noqa: E401

HERE = os.path.dirname(os.path.abspath(__file__))
JST = dt.timezone(dt.timedelta(hours=9))
WD = "月火水木金土日"
URL = "https://www.jpx.co.jp/markets/equities/off-auction-distro/index.html"
OPEN, LATE = (17, 30), 21      # 送り始め・この時を過ぎてもページが読めなければ失敗にする


def get(url=URL, tries=2):
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; page-reader/1.0)"}), timeout=30).read().decode("utf-8")
        except (OSError, ValueError) as x: print("  ⚠️ ページを読めない", type(x).__name__); time.sleep(3)
    return None


def num(s): m = re.search(r"[\d,]+(?:\.\d+)?", s or ""); return float(m.group(0).replace(",", "")) if m and re.search(r"\d", m.group(0)) else None


def rows(page):
    """ページ → 分売の一覧（新しい順のまま）。0件の時は []・ページの形が変わっていれば None"""
    if not page or "立会外分売情報を掲載しています" not in page: return None
    T = [[unicodedata.normalize("NFKC", re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", c)))).strip() for c in re.findall(r"(?s)<td[^>]*>(.*?)</td>", r)] for r in re.findall(r"(?s)<tr.*?</tr>", page)]
    out = []
    for a, b in zip(T, T[1:] + [[]]):
        d = re.fullmatch(r"(20\d\d)/(\d\d)/(\d\d)", a[0]) if a else None
        if not d: continue
        n = re.search(r"^(.*)\((\w{4})\)$", a[1]) if len(a) >= 5 else None
        if not n or len(b) < 1: return None
        e = {"date": "-".join(d.groups()), "code": n[2], "name": re.sub(r"\(株\)|株式$", "", n[1].strip()).strip(), "base": num(a[2]), "shares": num(a[3]), "limit": num(a[4].split("につき")[-1]), "price": num(b[0])}
        e["pct"] = round((1 - e["price"] / e["base"]) * 100, 2) if e["price"] and e["base"] else None; out.append(e)
    return None if not out and re.search(r"<td[^>]*>\s*20\d\d/", page) else out


def right(e):
    """値段が前の終値より安く、割引が大きすぎないか（読み違いの見張り）"""
    return e["pct"] is not None and 0 < e["pct"] < 15


def closed(path=os.path.join(HERE, "economic-events.json")):
    """東証が休みの日"""
    try: ev = json.load(open(path, encoding="utf-8")).get("events", [])
    except (OSError, ValueError): return set()
    return {str(e.get("datetime"))[:10] for e in ev if e.get("category") == "market_holiday" and "日本" in str(e.get("name", ""))}


def find(now, page=get):
    """→ {day, do: あすからあとの日付の分売}・ページが読めなければ None"""
    R = rows(page()); day = now.date().isoformat()
    return None if R is None else {"day": day, "do": sorted((e for e in R if e["date"] > day), key=lambda e: (e["date"], e["code"]))}


def key(z): return "bunbai-" + z["do"][0]["date"] + "-" + hashlib.sha256("|".join(f"{e['date']}{e['code']}{e['price']}" for e in z["do"]).encode()).hexdigest()[:10] if z and z["do"] else ""


def jp(d): x = dt.date.fromisoformat(d); return f"{x.month}/{x.day}（{WD[x.weekday()]}）"


def build(z):
    """→ (件名, 本文)"""
    L = []
    for e in z["do"]:
        L += [f"■ {e['code']} {e['name']}"]
        if e["price"]:
            L += [f"・分売の値段　{e['price']:,.0f}円" + (f"（前の終値 {e['base']:,.0f}円より {e['pct']:.2f}％安い）" if right(e) else "（割引は下のページで確かめてください）"), f"・100株の代金　{e['price'] * 100:,.0f}円"]
        else: L += ["・値段を自動で読めませんでした。下のページで確かめてください"]
        L += [f"・分売の日　{jp(e['date'])}"] + ([f"・申し込みの上限　1人 {e['limit']:,.0f}株" + (f"（全部で {e['shares']:,.0f}株）" if e["shares"] else "")] if e["limit"] else []) + [""]
    L += [f"■ 元のページ（東証）　{URL}", ""]
    L += ["■ することの順番", "1. 申し込むかを決める（扱っているか・締め切りは、証券会社の画面で確かめる）", "2. 当たったら、分売の日の寄りで売る（決まりは「全部申し込む・寄りで売る」）", "3. 当たり外れを Claude に伝える（例：「3657 楽天 100株申し込み 外れ」）。外れと、申し込まなかった分も大事な記録です", "",
          "自分用の記録のためのメールで、投資の助言ではありません。中止や延期になることもあります。"]
    when = "・".join(jp(d) for d in sorted({e["date"] for e in z["do"]}))
    return f"📦 {when}の立会外分売 {len(z['do'])}件：" + "・".join(f"{e['code']} {e['name']}" for e in z["do"]), "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--find"); ap.add_argument("--send"); ap.add_argument("--now"); ap.add_argument("--dry-run", action="store_true"); a = ap.parse_args(argv)
    now = dt.datetime.fromisoformat(a.now).replace(tzinfo=JST) if a.now else dt.datetime.now(JST)
    if a.find:
        z = find(now); k = key(z); json.dump(z or {}, open(a.find, "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("実施", len(z["do"]) if z else "一覧が読めない", k)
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
