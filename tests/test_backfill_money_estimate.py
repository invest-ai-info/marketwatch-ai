# -*- coding: utf-8 -*-
"""研究日誌の過去の回に後から足した「100万円で使っていたら」の節（backfill_money_estimate.py）のテスト。2026-12-14 新設。
作り物の記録だけを使う（本物の成績は見ない）。

守ること（compliance-reviewer 2026-12-14 の黒1の直し）:
- 記事の日までの記録は、その回がその条件を取り上げるきっかけになった記録＝良く見えやすい。
  先頭の行と答えの1文は「記事の日のあと」から書く。
- 線1＝30日未満か30回未満の期間は円もピップスも出さない。線2＝90日未満か100回未満は答えの1文で「短い」とことわる。

実行:  python tests/test_backfill_money_estimate.py     （pytest 不要。pytest でも動く）
"""
import datetime as dt
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import backfill_money_estimate as B  # noqa: E402

JST = B.JST
ASOF = dt.datetime(2026, 7, 1, 6, 0, tzinfo=JST)
END = dt.datetime(2026, 12, 14, 12, 0, tzinfo=JST)
BANNED = r"稼げ|儲か|保証(?!するもの)|おすすめ|お勧め|推奨|予想|確実|勝てる"


def trades(lo, days, n, rs, pips=None):
    """lo から days 日のあいだに n 回、損益 rs を順に繰り返す作り物の売買"""
    out = []
    for i in range(n):
        fa = lo + dt.timedelta(days=days * (i + 0.5) / n)
        out.append((fa, "4h", rs[i % len(rs)], None if pips is None else pips[i % len(pips)]))
    return out


def rec(fired, resolved, outcome="sl"):
    return {"outcome": outcome, "ticker": "USDJPY=X", "entry": 150.0, "stop_loss": 149.5, "timeframe": "4h",
            "fired_at": fired.isoformat(), "outcome_resolved_at": resolved.isoformat()}


def test_trades_split_at_article_day():
    """記事の日まで＝記事の日までに出て決着したもの。記事の日のあと＝記事の日より後に出て、終わりまでに決着したもの。
    記事の日の前に出て後に決着したものは、どちらにも入れない。"""
    d = dt.timedelta(days=1)
    log = [rec(ASOF - 3 * d, ASOF - 2 * d),            # 記事の日まで
           rec(ASOF - d, ASOF + d, "tp2"),             # 前に出て後に決着＝どちらにも入れない
           rec(ASOF + d, ASOF + 2 * d, "tp2"),         # 記事の日のあと
           rec(END - d, END + d),                      # 終わりまでに決着していない＝入れない
           dict(rec(ASOF + d, ASOF + 2 * d), outcome="open")]
    pre = B._trades(log, {}, None, ASOF)
    post = B._trades(log, {}, ASOF, END)
    assert len(pre) == 1 and pre[0][2] < 0
    assert len(post) == 1 and post[0][2] > 0
    assert post[0][3] is not None and abs(post[0][3] - post[0][2] * 0.5 / 0.01) < 1e-9   # ピップス＝損益×損切り幅÷0.01
    assert len(B._trades(log, {}, None, END)) == 3


def test_after_article_comes_first_and_short_record_hides_yen():
    """記事の日までが短い（20日・20回）とき：円は出さず、答えの1文は記事の日のあとから書く。"""
    pre = B.Period(trades(ASOF - dt.timedelta(days=20), 20, 20, [2.0]), ASOF - dt.timedelta(days=20), ASOF)
    post = B.Period(trades(ASOF, 160, 200, [-1.0, 0.8]), ASOF, END)
    assert not pre.ok and post.ok and not post.short
    box = B.signal_box(pre, post, None, dt.date(2026, 7, 1), dt.date(2026, 12, 14), "作り物の買い", END)
    s = re.search(r'estimate-sum.*?</div>', box, re.S).group(0)
    assert "記事を公開した日のあと（2026年12月14日まで・200回）の記録を当てはめると、1か月あたり−20,000円でした" in s
    assert "記事の日までの記録は20日・20回と短すぎるので、円にした試算は出していません" in s
    assert "+40,000円" not in box and "+400,000円" not in box                  # 記事の日まで（平均+2）の円はどこにも出ない
    rows = re.findall(r"<tr><td>(.*?)</td>", box)
    assert rows[0].startswith("記事の日のあと") and rows[1].startswith("記事の日まで")   # 表の先頭の行は記事の日のあと
    assert "記事の日のあとの平均が損なので" in box
    assert "前と後に分けて数え、どちらもその期間の終わりまでに決着したものだけを数えました" in box
    assert "デモ口座" in box and "投資は自己責任です" in box and "すすめるものでもありません" in box
    assert not re.search(BANNED, box), box


def test_selected_record_is_flagged_as_looking_good():
    """記事の日までがプラスで短め（60日・50回）、記事の日のあとも短め（40日・40回）のとき：
    どちらも円は出すが、答えの1文で「短い」「良く見えている可能性」とことわる。"""
    pre = B.Period(trades(ASOF - dt.timedelta(days=60), 60, 50, [1.0, 0.2]), ASOF - dt.timedelta(days=60), ASOF)
    end = ASOF + dt.timedelta(days=40)
    post = B.Period(trades(ASOF, 40, 40, [-1.0, 1.2]), ASOF, end)
    assert pre.ok and pre.short and post.ok and post.short
    worst = (-2.5, 2026, 6, 12)
    box = B.signal_box(pre, post, worst, dt.date(2026, 7, 1), dt.date(2026, 12, 14), "作り物の買い", end)
    s = re.search(r'estimate-sum.*?</div>', box, re.S).group(0)
    i_post, i_pre = s.index("記事を公開した日のあと"), s.index("記事の日までの記録では")
    assert i_post < i_pre
    assert "記事の日のあとの記録も40日・40回と短いので、偶然の影響を大きく受けます" in s
    assert "ただし、この記録は60日・50回と短く、この回がこの条件を取り上げるきっかけになった記録でもあるため、良く見えている可能性があります" in s
    assert "記録の全部でいちばん悪かった2026年6月は、その1か月で−25,000円でした" in s
    assert "記事の日までの記録は、この回がこの条件を取り上げるきっかけになった記録です" in box   # 表の下の注にも
    assert not re.search(BANNED, box), box


def test_pips_follow_the_same_lines():
    """ピップスも円と同じ線：記事の日のあとが30回未満なら出さない。20回より多い月は20回まで。"""
    pre = B.Period(trades(ASOF - dt.timedelta(days=120), 120, 400, [0.1], pips=[3.0]), ASOF - dt.timedelta(days=120), ASOF)
    post = B.Period(trades(ASOF, 100, 12, [0.1], pips=[3.0]), ASOF, ASOF + dt.timedelta(days=100))
    box = B.signal_box(pre, post, None, dt.date(2026, 7, 1), dt.date(2026, 12, 14), "作り物の買い", ASOF + dt.timedelta(days=100))
    assert "記事の日のあとの為替の売買は12回と少ないので、ピップスにした試算は出していません" in box
    assert "記事の日までは400回で1回あたり平均+3.0ピップス（費用を引いたあと）" in box
    assert "（売買は20回まで）なので、1か月に約+60ピップスでした" in box


def test_plain_japanese():
    import check_plain_japanese as P
    pre = B.Period(trades(ASOF - dt.timedelta(days=60), 60, 50, [1.0, 0.2], pips=[5.0]), ASOF - dt.timedelta(days=60), ASOF)
    post = B.Period(trades(ASOF, 160, 200, [-1.0, 0.8], pips=[-2.0]), ASOF, END)
    box = B.signal_box(pre, post, (-2.5, 2026, 6, 12), dt.date(2026, 7, 1), dt.date(2026, 12, 14), "押し目買い", END)
    html = "<html><head><title>t</title></head><body><main>" + box + B.skip_box() + "</main></body></html>"
    assert P.check_html(html) == []


if __name__ == "__main__":
    fails = 0
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        try:
            fn()
            print(f"  ✅ {name}")
        except Exception as e:  # noqa: BLE001
            fails += 1
            print(f"  ❌ {name}: {type(e).__name__}: {e}")
    print(f"--- {len(tests) - fails}/{len(tests)} 合格 ---")
    sys.exit(1 if fails else 0)
