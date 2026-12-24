#!/usr/bin/env python3
"""公開済みの指標プレビュー（guide-auto-*.html）の発表日・時刻の誤りを正す（2026-12-24・冪等）。

2026-12-23 までの記事は手書きの表の日付で作られていた。正しい日付は公式の公表文で1件ずつ確かめた
（CPI・雇用統計＝BLS、PCE・GDP＝BEA、FOMC＝FRB の会合日程、日銀＝議事要旨と会合の記録、日本GDP＝内閣府）。
ファイル名（URL）は変えない。使い方: python fix_preview_dates.py [--apply]
"""
import datetime as dt
import glob
import os
import re
import sys

SD = os.path.dirname(os.path.abspath(__file__))
# ファイル名の「指標-日付」→ 正しい発表の日時（日本時間）
FIX = {
    "boj-2026-06-17": "2026-06-16 12:00頃", "boj-2026-09-19": "2026-09-18 12:00頃", "boj-2026-12-19": "2026-12-18 12:00頃",
    "fomc-2026-11-04": "2026-10-29 3:00", "fomc-2026-12-16": "2026-12-10 4:00",
    "jp_gdp-2026-08-15": "2026-08-17 8:50", "jp_gdp-2026-11-14": "2026-11-16 8:50",
    "us_cpi-2026-05-14": "2026-05-12 21:30", "us_cpi-2026-07-10": "2026-07-14 21:30",
    "us_cpi-2026-09-10": "2026-09-11 21:30", "us_cpi-2026-11-12": "2026-11-10 22:30", "us_cpi-2026-12-10": "2026-12-10 22:30",
    "us_gdp-2026-10-30": "2026-10-29 21:30",
    "us_jobs-2026-07-03": "2026-07-02 21:30", "us_jobs-2026-11-06": "2026-11-06 22:30", "us_jobs-2026-12-04": "2026-12-04 22:30",
    "us_pce-2026-05-30": "2026-05-28 21:30", "us_pce-2026-06-27": "2026-06-25 21:30", "us_pce-2026-07-31": "2026-07-30 21:30",
    "us_pce-2026-08-29": "2026-08-26 21:30", "us_pce-2026-09-26": "2026-09-30 21:30", "us_pce-2026-10-31": "2026-10-29 21:30",
    "us_pce-2026-11-26": "2026-11-25 22:30", "us_pce-2026-12-19": "2026-12-23 22:30",
}


def fix(html, key):
    if 'data-correction="preview-date"' in html:
        return html
    old = dt.date.fromisoformat(key[-10:])
    day, time = FIX[key].split(" ")
    new = dt.date.fromisoformat(day)
    o, n = f"{old.month}/{old.day}", f"{new.month}/{new.day}"
    old_time = re.search(r'countdown-event">[^<]*日本時間 ([^<]+)<', html).group(1)
    pub = dt.date(*map(int, re.search(r"公開日：(\d+)年(\d+)月(\d+)日", html).groups()))
    html = re.sub(rf"発表迫る｜{o}{re.escape(old_time)}", f"｜{n} {time}", html)
    html = html.replace(f"{o} 日本時間 {old_time}", f"{n} 日本時間 {time}").replace(f"{o}発表", f"{n}発表")
    html = re.sub(r"(?:⏰|📅|🔥|🚨)?\s*【(?:あと\d+日|本日|明日)[^】]*】", "【発表済み】", html)
    html = re.sub(r'(class="countdown-num">)[^<]*', r"\1発表済み", html)
    if old != new:
        what = f"発表日を {o} と書いていましたが、正しくは日本時間 {new.year}年{n.replace('/', '月')}日 {time} でした"
        if new < pub:
            what += f"。記事を公開した {pub.month}/{pub.day} には、すでに発表が終わっていました"
    else:
        what = f"発表時刻を {old_time} と書いていましたが、米国が冬時間のため、正しくは日本時間 {time} でした"
    note = (f'\n    <div data-correction="preview-date" style="background:#fff8c5;color:#5c4400;border-left:4px solid #9a6700;'
            f'border-radius:6px;padding:12px 16px;margin:0 0 20px;font-size:.92rem;line-height:1.7">'
            f"<b>訂正（2026年12月24日）</b>：{what}。おわびして訂正します。</div>")
    return re.sub(r'(<div class="meta-line">[^\n]*</div>)', lambda m: m.group(1) + note, html, count=1)


def main():
    n = 0
    for p in sorted(glob.glob(os.path.join(SD, "guide-auto-*.html"))):
        key = os.path.basename(p)[len("guide-auto-"):-len(".html")]
        old = new = open(p, encoding="utf-8").read()
        if key in FIX:
            new = fix(old, key)
        # 日付と時刻がくっついて「12/1021:30」と読めていた見出しも直す（すべての記事）
        d = dt.date.fromisoformat(key[-10:])
        new = re.sub(rf"(発表迫る｜{d.month}/{d.day})(?=[翌\d])", r"\1 ", new)
        if new != old:
            n += 1
            if "--apply" in sys.argv:
                open(p, "w", encoding="utf-8").write(new)
    print(f"{n} 本" + ("を直しました" if "--apply" in sys.argv else "が対象（--apply で書き込み）"))


if __name__ == "__main__":
    main()
