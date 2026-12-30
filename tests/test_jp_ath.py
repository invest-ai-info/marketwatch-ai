# -*- coding: utf-8 -*-
"""朝のメールの「上場来高値を更新した株」（jp_ath.py）と新しい節の並び。実行: python tests/test_jp_ath.py"""
import datetime as dt
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import jp_ath as A  # noqa: E402
import mail_html  # noqa: E402
import send_indicator_digest as S  # noqa: E402

DAY = dt.date(2027, 1, 4)


def _r(code, tv, record=True, listed=True):
    return {"code": code, "name": "社" + code, "pct": 0.05, "ext": 4070.0, "record_prev": 3810.5, "turnover": tv, "record": record, "listed": listed}


DATA = {"asof": "2026-12-30", "universe": 3669, "highs": [_r("1111", 5.0), _r("2222", 90.0, listed=None), _r("3333", 999.0, record=False)],
        "markers": {"asof": "2026-12-30", "rows": [{"code": "1111", "c": True, "b": True}]}}


def test_only_records_by_turnover():
    t = "\n".join(A.section(DATA, DAY))
    assert "1. 2222 社2222  高値 4,070円・それまでの高値 3,810.5円・前の日 +5.0%・売買代金 90.0億円 〔記録上〕" in t
    assert "2. 1111 社1111" in t and "〔C・B候補〕" in t and "3333" not in t and "2銘柄が更新" in t
    many = dict(DATA, highs=[_r(str(1000 + i), i) for i in range(20)])
    assert "…ほか 5銘柄" in "\n".join(A.section(many, DAY))
    assert "（なし）" in "\n".join(A.section(dict(DATA, highs=[]), DAY))


def test_stale_missing_weekend():
    assert "今朝は使わない" in "\n".join(A.section(DATA, dt.date(2027, 1, 12)))
    assert "読めなかった" in "\n".join(A.section({}, DAY)) and A.load("/no/file") is None
    assert A.section(DATA, dt.date(2027, 1, 9)) == []


def test_in_the_mail_and_size():
    keep = A.load, S.load_markers
    rows = [{"code": str(1000 + i), "name": "長い名前の会社ホールディングス", "p": .55, "ret": .01, "tv": 50.0} for i in range(10)]
    t = {"days": 65, "top": .5, "all": .5, "diff": 0, "lo": -.01, "hi": .01, "net": 0}
    pr = {"asof": "2026-12-30", "universe": 700, "lists": {k: rows for k in ("U1", "U2", "D")}, "test": {k: t for k in ("U1", "U2", "D")},
          "period": ["2026-09-18", "2026-12-29"]}
    try:
        A.load = lambda: dict(DATA, prob=pr, highs=[_r(str(1000 + i), i) for i in range(20)])
        body = S.build(dt.datetime(2027, 1, 4, 6, 15, tzinfo=S.JST))[1]
        hol = S.build(dt.datetime(2026, 12, 31, 6, 15, tzinfo=S.JST))[1]
    finally:
        A.load, S.load_markers = keep
    ix = [body.index(x) for x in ("出来高急増の上位20", A.TITLE, "寄りから上がる確率の高い順", "9時半から上がる確率の高い順", "下がる確率の高い順（9:00")]
    assert ix == sorted(ix) and "地雷" not in body and A.TITLE not in hol
    assert len(mail_html.to_html(body).encode()) < 100_000            # Gmail は約102KB で切る
    for f in os.listdir(ROOT):                                        # サイトを作る側から呼ばない（build_jp_highs は jp-highs.json〔配信停止〕だけ）
        if f.startswith(("generate_", "build_")) and f.endswith(".py"):
            src = open(os.path.join(ROOT, f), encoding="utf-8").read()
            assert "jp_ath" not in src and ("jp_prob" not in src or f == "build_jp_highs.py"), f


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("OK", k)
