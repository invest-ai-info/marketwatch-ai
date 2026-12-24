#!/usr/bin/env python3
"""公開済みの週の投資戦略の「今週の重要スケジュール」と件数を、正しい発表日で作り直す（2026-12-24・冪等）。

2026-12-23 までの記事は手書きの古い表から作られ、FOMC・日銀・PCE などの日付が違う・抜けていた。
RELEASES は公式の公表文などで1件ずつ確かめた日本時間の日時（この期間だけの表。これからの記事は economic-events.json を読む）。
使い方: python fix_weekly_schedule.py [--apply]
"""
import datetime as dt
import glob
import os
import re
import sys

from auto_indicator_preview import INDICATOR_SCHEDULE

SD = os.path.dirname(os.path.abspath(__file__))
RELEASES = {
    "us_cpi": ["2026-06-10 21:30", "2026-07-14 21:30", "2026-08-12 21:30", "2026-09-11 21:30", "2026-10-14 21:30",
               "2026-11-10 22:30", "2026-12-10 22:30"],
    "us_jobs": ["2026-06-05 21:30", "2026-07-02 21:30", "2026-08-07 21:30", "2026-09-04 21:30", "2026-10-02 21:30",
                "2026-11-06 22:30", "2026-12-04 22:30"],
    "us_pce": ["2026-05-28 21:30", "2026-06-25 21:30", "2026-07-30 21:30", "2026-08-26 21:30", "2026-09-30 21:30",
               "2026-10-29 21:30", "2026-11-25 22:30", "2026-12-23 22:30"],
    "us_gdp": ["2026-05-28 21:30", "2026-06-25 21:30", "2026-07-30 21:30", "2026-09-30 21:30",
               "2026-10-29 21:30", "2026-11-25 22:30", "2026-12-23 22:30"],
    "fomc": ["2026-06-18 3:00", "2026-07-30 3:00", "2026-09-17 3:00", "2026-10-29 3:00", "2026-12-10 4:00"],
    "boj": ["2026-06-16 12:00頃", "2026-07-31 12:00頃", "2026-09-18 12:00頃", "2026-10-30 12:00頃", "2026-12-18 12:00頃"],
    "jp_gdp": ["2026-05-19 8:50", "2026-08-17 8:50", "2026-11-16 8:50"],
}
MARK = 'data-correction="weekly-schedule"'


def week_events(monday):
    out = []
    for key, times in RELEASES.items():
        for x in times:
            day, t = x.split(" ")
            d = dt.date.fromisoformat(day)
            if monday <= d <= monday + dt.timedelta(days=4):
                out.append((d, dt.time(*map(int, t.rstrip("頃").split(":"))), t, key))
    return sorted(out)


def fix(html, monday):
    a, b = html.find("<h2>📆 今週の重要スケジュール</h2>"), html.find("<h2>🌐")
    if b < a:
        b = html.find("<h2>🎯", a)
    if a < 0 or b < 0 or MARK in html:
        return html
    ev = week_events(monday)
    sec = html[a:b]
    shown = set(re.findall(r'schedule-day">(\d+/\d+)[^<]*</div>.*?schedule-title">\S+ (\S+) <.*?発表時刻：([^<]*)<', sec, flags=re.S))
    # FOMC は「米国の日付・翌3:00」という書き方だった＝同じ時刻を指すので誤りに数えない
    norm = set()
    for d, name, t in shown:
        if t.startswith("翌"):
            m, dd = map(int, d.split("/"))
            n = dt.date(monday.year, m, dd) + dt.timedelta(days=1)
            d, t = f"{n.month}/{n.day}", t[1:]
        norm.add((d, name, t))
    want = {(f"{d.month}/{d.day}", INDICATOR_SCHEDULE[k]["name_short"], t) for d, _, t, k in ev}
    if norm == want:
        return html
    cards = "".join(
        f'''    <div class="schedule-card">
      <div class="schedule-day">{d.month}/{d.day}({"月火水木金土日"[d.weekday()]})</div>
      <div class="schedule-body">
        <div class="schedule-title">{INDICATOR_SCHEDULE[k]["emoji"]} {INDICATOR_SCHEDULE[k]["name_short"]} <span style="color:#cf222e;font-size:.8rem">{"★" * INDICATOR_SCHEDULE[k]["importance"]}</span></div>
        <div class="schedule-desc">{INDICATOR_SCHEDULE[k]["description"]} ／ 発表時刻：{t}</div>
      </div>
    </div>
''' for d, _, t, k in ev) or '    <div class="info-box">この週は、当サイトが追っている重要指標の発表はありませんでした。</div>\n'
    note = (f'    <div {MARK} style="background:#fff8c5;color:#5c4400;border-left:4px solid #9a6700;border-radius:6px;'
            'padding:12px 16px;margin:12px 0;font-size:.92rem;line-height:1.7"><b>訂正（2026年12月24日）</b>：'
            '公開時の予定欄は、発表日や時刻の誤り・抜けがありました。確かめた日程に直しています。'
            'ほかの節の文章は公開時のままなので、予定に触れた部分は、この欄と合わないことがあります。</div>\n')
    html = html[:a] + "<h2>📆 今週の重要スケジュール</h2>\n" + cards + note + "\n    " + html[b:]
    hi = sum(INDICATOR_SCHEDULE[k]["importance"] >= 3 for *_, k in ev)
    nums = iter([hi, len(ev) - hi, len(ev)])
    html = re.sub(r'(class="summary-num">)\d+', lambda m: m.group(1) + str(next(nums)), html, count=3)
    return re.sub(r"注目指標\d+本、重要度高\d+件", f"注目指標{len(ev)}本、重要度高{hi}件", html)


def main():
    n = 0
    for p in sorted(glob.glob(os.path.join(SD, "guide-weekly-2026-*.html"))):
        monday = dt.date.fromisoformat(os.path.basename(p)[13:23])
        if monday > dt.date(2026, 12, 21):
            continue
        old = open(p, encoding="utf-8").read()
        new = fix(old, monday)
        if new != old:
            n += 1
            print(monday, [(f"{d.month}/{d.day}", t, k) for d, _, t, k in week_events(monday)])
            if "--apply" in sys.argv:
                open(p, "w", encoding="utf-8").write(new)
    print(f"{n} 本" + ("を直しました" if "--apply" in sys.argv else "が対象（--apply で書き込み）"))


if __name__ == "__main__":
    main()
