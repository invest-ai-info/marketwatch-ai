# -*- coding: utf-8 -*-
"""立会外分売のメール（bunbai_mail.py・bunbai-mail.yml）の試験。ネットには行かない。python tests/test_bunbai_mail.py"""
import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import bunbai_mail as B  # noqa: E402

TOP = "<p>過去2週間の立会外分売情報を掲載しています。<br/></p><table><tr><th>実施日</th><th>銘柄名（コード）</th></tr><tr><th>分売値段</th></tr>"
NOW = dt.datetime(2026, 12, 18, 18, 0, tzinfo=B.JST)


def pair(date, name, code, base, price, limit="買付顧客1人につき3,000株", done=""):
    return (f'<tr><td rowspan="2">{date}</td><td rowspan="2">（株）{name}　株式<br>（{code}）</td><td>{base}円</td><td>455,000株</td><td rowspan="2">{limit}</td>'
            f'<td rowspan="2">流動性の向上</td><td rowspan="2">なし</td></tr>\n<tr><td>{price}円</td><td>{done}株</td></tr>')


PAGE = TOP + pair("2026/12/21", "ポールＨＤ", "3657", "337", "327") + pair("2026/12/17", "ハウテレビジョン", "7064", "775", "748", "顧客1人につき4,500株", "135,000") + "</table>"


def test_rows_from_the_page():
    a, b = B.rows(PAGE)
    assert a == {"date": "2026-12-21", "code": "3657", "name": "ポールHD", "base": 337, "shares": 455000, "limit": 3000, "price": 327, "pct": 2.97}
    assert (b["code"], b["limit"], b["price"]) == ("7064", 4500, 748) and B.right(a) and B.right(b)
    assert B.rows(TOP + pair("2026/12/08", "れい", "296A", "1,823.5", "1,802") + "</table>")[0]["base"] == 1823.5


def test_empty_page_is_fine_but_a_changed_page_is_not():
    assert B.rows(TOP + "</table>") == []
    for bad in (None, "", "<html>404</html>", TOP + "<tr><td>2026/12/21</td><td>名前だけ</td></tr></table>"):
        assert B.rows(bad) is None
    assert B.find(NOW, lambda: None) is None and B.key(None) == ""


def test_only_days_ahead():
    z = B.find(NOW, lambda: PAGE)
    assert [e["code"] for e in z["do"]] == ["3657"] and B.key(z).startswith("bunbai-2026-12-21-")
    late = B.find(NOW + dt.timedelta(days=3), lambda: PAGE)
    assert late["do"] == [] and B.key(late) == ""
    # 休みの日をはさんで次の晩にまた載っていても、同じ中身なら同じ印＝2通送らない
    assert B.key(B.find(NOW + dt.timedelta(days=1), lambda: PAGE)) == B.key(z)
    assert B.key(B.find(NOW, lambda: PAGE.replace("327円", "326円"))) != B.key(z)


def test_mail_words_and_missing_price():
    s, b = B.build(B.find(NOW, lambda: PAGE))
    assert s == "📦 12/21（月）の立会外分売 1件：3657 ポールHD"
    assert "327円（前の終値 337円より 2.97％安い）" in b and "32,700円" in b and "1人 3,000株" in b and B.URL in b and "投資の助言ではありません" in b and "tdnet" not in b
    s, b = B.build(B.find(NOW, lambda: PAGE.replace("327円", "円")))
    assert "自動で読めませんでした" in b and B.URL in b
    assert not B.right(dict(pct=None)) and not B.right(dict(pct=-1.0)) and not B.right(dict(pct=30.0))


def test_does_not_read_tdnet():
    c = open(os.path.join(ROOT, "bunbai_mail.py"), encoding="utf-8").read()
    assert "import tdnet" not in c and "release.tdnet" not in c and "www.jpx.co.jp" in B.URL


def test_workflow_rides_and_looks_only_a_few_times():
    def names(p):
        return re.findall(r'^\s+- "([^"]+)"', open(os.path.join(ROOT, p), encoding="utf-8").read().split("types:")[0], re.M)
    p = ".github/workflows/bunbai-mail.yml"
    w = open(os.path.join(ROOT, p), encoding="utf-8").read()
    assert names(p) == names(".github/workflows/indicator-alert.yml") and len(names(p)) == 5
    assert "-ge 1730" in w and B.OPEN == (17, 30) and "key: ${{ steps.f.outputs.key }}" in w and "git push" not in w and "pip" not in w
    assert "bunbai-done-${{ steps.s.outputs.d }}" in w and "bunbai-look-${{ steps.s.outputs.d }}-${{ steps.s.outputs.n }}" in w
    assert w.index("Look now?") < w.index("Read the page") and w.count("if: steps.go.outputs.on != ''") == 3
    h = open(os.path.join(ROOT, "check_automation_health.py"), encoding="utf-8").read()
    assert h.count('"bunbai-mail.yml"') == 2


def test_closed_days_are_read():
    assert "2026-01-01" in B.closed()


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f()
            print("ok", k)
