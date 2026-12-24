# -*- coding: utf-8 -*-
"""build_po_edinet の試験（作り物だけ。EDINET には行かない）"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import build_po_edinet as B  # noqa: E402


def doc(i, t, day, sec="12340", ec="E1"):
    return {"docID": i, "docTypeCode": t, "secCode": sec, "edinetCode": ec, "submitDateTime": day + " 15:30", "filerName": "x"}


def test_list_keeps_listed_and_three_types():
    r = B.rows_from_list([doc("a", "030", "2025-01-06"), doc("b", "120", "2025-01-06"), doc("c", "030", "2025-01-06", sec=None), doc("d", "100", "2025-01-06")])
    assert [x["id"] for x in r] == ["a", "d"]


def test_wanted_needs_an_amendment_in_window():
    L = [doc("a", "030", "2025-01-06"), doc("a2", "040", "2025-01-15"), doc("b", "030", "2025-01-06", ec="E2"), doc("b2", "040", "2025-01-07", ec="E2"), doc("c", "100", "2025-01-06", ec="E3"), doc("z", "030", "2025-03-06")]
    ipo = dict(doc("i", "030", "2025-01-06", ec="E4"), docDescription="有価証券届出書（新規公開時）")
    L += [ipo, doc("i2", "040", "2025-01-15", ec="E4")]
    i = {r["id"]: r for r in B.rows_from_list(L)}
    assert B.wanted(i) == ["a", "a2", "c"]


def test_snips():
    v = "<p>受渡期日は、２０２５年１月２０日（月）である。</p>"
    s = B.snips({"x.csv": '"a"\t"b"\t"c"\t"d"\t"e"\t"f"\t"g"\t"h"\t"%s"\n' % v})
    assert "2025年1月20日(月)" in s["受渡期日"][0] and set(s) == {"受渡期日"}


def test_collect_resumes(tmp_path):
    days, calls, o = [dt.date(2025, 1, 6), dt.date(2025, 1, 15)], [], str(tmp_path / "o")

    def lst(d, k):
        calls.append(d)
        return [doc("a", "030", d)] if d.endswith("06") else [doc("a2", "040", d)]

    def body(i, k):
        if i == "a2" and calls.count("x") < 1:
            calls.append("x")
            raise OSError
        return {"x.csv": ""}

    kw = dict(days=days, out=o, list_fn=lst, doc_fn=body, sleep=lambda s: None)
    assert B.collect("k", 10, **kw)["読んだ書類"] == 1
    r = B.collect("k", 10, **kw)
    assert r["読んだ書類"] == 2 and r["一覧の残り日"] == 0 and calls.count("2025-01-06") == 1


if __name__ == "__main__":
    import pytest
    raise SystemExit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
