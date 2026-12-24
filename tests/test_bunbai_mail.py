# -*- coding: utf-8 -*-
"""立会外分売のメール（bunbai_mail.py・bunbai-mail.yml）の試験。ネットには行かない。python tests/test_bunbai_mail.py"""
import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bunbai_mail as B  # noqa: E402

DO = "記 \n１．分売予定株式数    1 0 0 , 0 0 0 株  \n２．分売実施日      2 0 2 6 年 1 2 月 １ 日（火） \n３．分売値段       9 8 5 円  \n４．買付申込数量の限度  買付顧客１人につき2,000株（売買単位：100株） \n（ご参考） \n分売の算定基準日およびその価格 11月30日（月） 終値1,015円 \nディスカウント率                2 . 9 6 ％"
DO2 = "１ 分売予定株式数 1,483,600 株 \n２ 分売実施日 2026 年12 月８日(火) \n３ 分売の値段 802 円 \n４ 買付申込数量の限度 買付顧客一人につき 10,000 株（売買単位：100 株） \n＜ご参考＞ \n1 分売値段の算定基準日及びその価格 2026 年12 月７日（月）終値 823 円 \n2 ディスカウント率      2.55％"
PLAN = "2. 分売予定期間  2026年 12月 17日(木)～2026年 12月 18日(金) \n3. 分売値段   分売実施日前日の終値もしくは最終気配値を基準として決定する予 \n定です。 \n4. 買付申込数量の限度 買付顧客１人につき 4,500株(売買単位：100株)"
NOW = dt.datetime(2026, 11, 30, 18, 0, tzinfo=B.JST)


def row(code, title, doc):
    return {"time": "17:00", "code": code, "name": "社" + code, "title": title, "doc": doc, "place": ""}


def fetch(day):
    return {"2026-11-30": (3, [row("3024", "株式の立会外分売実施に関するお知らせ", "d1"), row("9999", "決算短信", "x")]),
            "2026-11-27": (2, [row("7064", "株式の立会外分売に関するお知らせ", "p1"), row("3024", "株式の立会外分売に関するお知らせ", "p2"),
                               row("1111", "株式の立会外分売実施に関するお知らせ", "old")])}.get(day.isoformat(), (0, []))


READ = {"d1": DO, "p1": PLAN, "p2": PLAN, "old": DO2}.get


def test_titles():
    k = B.kind
    assert k("株式の立会外分売実施に関するお知らせ") == "do" and k("株式の立会外分売実施についてのお知らせ") == "do" and k("株式の立会外分売に関するお知らせ") == "plan"
    assert k("株式の立会外分売終了に関するお知らせ") is None and k("立会外分売の中止に関するお知らせ") is None and k("自己株式の取得") is None


def test_numbers_with_odd_spaces():
    a, b, p = map(B.parse, (DO, DO2, PLAN))
    assert (a["date"], a["price"], a["base"], a["pct"], a["limit"], a["shares"]) == ("2026-12-01", 985, 1015, 2.96, 2000, 100000) and B.right(a)
    assert (b["date"], b["price"], b["base"], b["pct"], b["limit"]) == ("2026-12-08", 802, 823, 2.55, 10000) and B.right(b)
    assert (p["start"], p["end"], p["price"]) == ("2026-12-17", "2026-12-18", None)
    assert not B.right(dict(a, price=895.0)) and not B.right(B.parse(""))


def test_find_today_only_and_plans_still_ahead():
    z = B.find(NOW, fetch, READ)
    assert [e["code"] for e in z["do"]] == ["3024"] and [e["code"] for e in z["plan"]] == ["7064"]
    assert B.find(NOW, lambda d: None, READ) is None and B.key(None) == "" and B.key(dict(z, do=[])) == ""
    more = dict(z, do=z["do"] + [dict(z["do"][0], doc="d9")])
    assert B.key(z) == B.key(B.find(NOW, fetch, READ)) != B.key(more)


def test_mail_words_and_unreadable_pdf():
    s, b = B.build(B.find(NOW, fetch, READ))
    assert s.startswith("📦 12/1（火）の立会外分売 1件") and "985円（前の終値 1,015円より 2.96％安い）" in b and "98,500円" in b
    assert "7064" in b and "投資の助言ではありません" in b

    def broken(doc):
        raise ValueError(doc)
    s, b = B.build(B.find(NOW, fetch, broken))
    assert "自動で読めませんでした" in b and "d1.pdf" in b


def test_workflow_rides_and_keeps_private_things_out():
    def names(p):
        return re.findall(r'^\s+- "([^"]+)"', open(os.path.join(ROOT, p), encoding="utf-8").read().split("types:")[0], re.M)
    p = ".github/workflows/bunbai-mail.yml"
    w = open(os.path.join(ROOT, p), encoding="utf-8").read()
    assert names(p) == names(".github/workflows/indicator-alert.yml") and len(names(p)) == 5
    assert "-ge 1730" in w and B.OPEN == (17, 30) and "key: ${{ steps.f.outputs.key }}" in w and "git push" not in w
    h = open(os.path.join(ROOT, "check_automation_health.py"), encoding="utf-8").read()
    assert h.count('"bunbai-mail.yml"') == 2


def test_closed_days_are_read():
    assert "2026-01-01" in B.closed()


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
