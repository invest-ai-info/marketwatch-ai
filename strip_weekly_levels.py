#!/usr/bin/env python3
"""公開済みの週次戦略（guide-weekly-YYYY-MM-DD.html）から Yahoo の値段の水準を外す（2026-12-24・冪等）。

「📌 執筆時点の水準（出典 weekly-levels.json）」の箱を消し、シナリオの節を
auto_weekly_strategy.build_scenario_section_html（これから作る記事と同じ決まり）で組み直す。
使い方: python strip_weekly_levels.py [--apply]
"""
import glob
import os
import re
import sys

from auto_weekly_strategy import build_scenario_section_html

SD = os.path.dirname(os.path.abspath(__file__))
NOTE = "値段の水準と売買の構え方に触れた文は 2026-12-24 に外しました。"
REMOVED = ('<h2>🎯 3つのメインシナリオ</h2>\n    <div class="info-box">\n'
           '      この週のシナリオは、値段の水準を使った説明だったため 2026-12-24 に外しました'
           '（サイトに載せてよいと確かめられた数字だけを残しています）。\n    </div>\n\n    ')
KIND = {"リスクオン": "bull", "レンジ": "base", "リスクオフ": "bear"}
OLD_BOX = re.compile(r"<strong>📊 シナリオ別の詳細水準はリニューアル中です。</strong>.*?</div>", re.S)
NEW_BOX = ('<strong>📊 この週はシナリオを載せていません。</strong><br>\n'
           '      今後の予定は <a href="calendar.html">📅 経済カレンダー</a> をご参照ください。\n    </div>')


def strip(html):
    """シナリオの節を読み取り、これから作る記事と同じ関数で組み直す。"""
    html = OLD_BOX.sub(NEW_BOX, html)
    html = re.sub(r"(介入リスク</strong>)（ドル円\d+円超で警戒）", r"\1（円相場の急な動きに警戒）", html)
    a, b = html.find("<h2>🎯 3つのメインシナリオ</h2>"), html.find("<h2>⚠️ 注意すべきリスク</h2>")
    if a < 0 or b < a:
        return html
    if re.search(r"介入警戒帯|ドル円は?\d{3}", html[a:b]) and "weekly-levels.json" not in html[a:b]:
        return html[:a] + REMOVED + html[b:]          # 5月の4本（決まり文句の水準＋売買の目安）
    if "weekly-levels.json" not in html[a:b]:
        return html
    sec, scs = html[a:b], []
    for title, body in re.findall(r'<div class="scenario-title">(.*?)</div>\s*<p>(.*?)</p>', sec, flags=re.S):
        prob = re.search(r"想定確度 ([^<]*)", title)
        kind, _, name = re.sub(r"<span.*", "", title, flags=re.S).strip().partition("：")
        scs.append({"type": KIND[kind.split()[-1]], "title": name.strip(), "prob": prob and prob.group(1), "body": body})
    assets = [{"name": n.rstrip("："), "text": t} for n, t in
              re.findall(r"<li><strong>([^<]*)</strong>(.*?)</li>", sec[sec.find("💼"):] if "💼" in sec else "", flags=re.S)]
    new = build_scenario_section_html({"scenarios": scs, "asset_strategies": assets}).strip()
    new = new.replace("投資判断は自己責任で。</p>", NOTE + "投資判断は自己責任で。</p>") + "\n\n    " if new else REMOVED
    return html[:a] + new + html[b:]


def main():
    n = 0
    for p in sorted(glob.glob(os.path.join(SD, "guide-weekly-2*.html"))):
        old = open(p, encoding="utf-8").read()
        new = strip(old)
        if new != old:
            n += 1
            if "--apply" in sys.argv:
                open(p, "w", encoding="utf-8").write(new)
    print(f"{n} 本" + ("を直しました" if "--apply" in sys.argv else "が対象（--apply で書き込み）"))


if __name__ == "__main__":
    main()
