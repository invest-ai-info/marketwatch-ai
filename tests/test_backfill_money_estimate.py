# -*- coding: utf-8 -*-
"""研究日誌の過去の回に後から足した「100万円で使っていたら」の節（backfill_money_estimate.py）のテスト。2026-12-14 新設。
作り物の記録だけを使う（本物の成績は見ない）。

守ること（compliance-reviewer 2026-12-14 の黒1の直し）:
- 答えの数字＝取れるだけ長い期間（記録の全部）の損益の合計を月の数で割った1か月平均（オーナー 2026-12-14）。
- 記事の日までの記録は、その回がその条件を取り上げるきっかけになった記録＝良く見えやすい。
  内訳として「記事の日のあと」「記事の日まで」も出し、良く見えやすいとことわる。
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


def whole_of(pre, post):
    return B.Period(pre.trs + post.trs, pre.lo, post.hi)


def month_trades(y, m, n, r, pips=None):
    """y年m月の中に n 回（月の2日から等間隔）、損益 r の作り物の売買"""
    lo = dt.datetime(y, m, 2, tzinfo=JST)
    return [(lo + dt.timedelta(hours=10 * i), "4h", r, pips) for i in range(n)]


def test_cap_is_applied_month_by_month():
    """1か月20回までの上限は、月ごとにそろえてから足す（期間の平均の回数で決めない＝コンプラ 12/14 の黒2）。
    6月に40回（各 +1）、7〜9月に5回ずつ（各 −0.5）。期間の平均は約13.7回/月で20回に届かないが、6月は20回までしか数えない。"""
    lo, hi = dt.datetime(2026, 6, 1, tzinfo=JST), dt.datetime(2026, 10, 1, tzinfo=JST)
    trs = month_trades(2026, 6, 40, 1.0) + sum((month_trades(2026, m, 5, -0.5) for m in (7, 8, 9)), [])
    p = B.Period(trs, lo, hi)
    mo = (hi - lo).days / 30.4375
    assert p.pm < 20 and p.capped
    assert abs(p.tot - (20 * 1.0 + 15 * -0.5)) < 1e-9                  # 20回分＋7〜9月の15回分
    assert abs(p.mr - p.tot / mo) < 1e-9                                # 1か月平均＝合計÷月の数
    # 端の月（期間に半分だけ入る月）の上限は日数の割合で割り引く
    half = B.Period(month_trades(2026, 6, 40, 1.0), dt.datetime(2026, 6, 16, tzinfo=JST), dt.datetime(2026, 7, 1, tzinfo=JST))
    assert abs(half.tot - 20 * 0.5) < 1e-9


def test_whole_record_mostly_before_article_says_so():
    """答えの数字のほとんどが記事の日までの記録でできているときは、その割合と「良く見えやすい」をすぐあとに書く（黒1）。
    記事の日のあとが短すぎて円にしないときも、向き（損）と回数は書く。"""
    lo, asof, hi = dt.datetime(2026, 6, 1, tzinfo=JST), dt.datetime(2026, 8, 1, tzinfo=JST), dt.datetime(2026, 10, 1, tzinfo=JST)
    pre_trs = month_trades(2026, 6, 40, 1.0) + month_trades(2026, 7, 5, -0.5)
    post_trs = month_trades(2026, 8, 5, -0.5) + month_trades(2026, 9, 5, -0.5)
    cross = [(dt.datetime(2026, 7, 31, tzinfo=JST), "4h", 0.5, None)]       # 記事の日の前に出て後に決着＝記録の全部にだけ入る
    whole, pre, post = B.Period(pre_trs + post_trs + cross, lo, hi), B.Period(pre_trs, lo, asof), B.Period(post_trs, asof, hi)
    assert whole.ok and pre.ok and not post.ok and whole.mr > 0
    box = B.signal_box(whole, pre, post, dt.date(2026, 8, 1), dt.date(2026, 12, 14), "作り物の買い", hi)
    s = re.search(r'estimate-sum.*?</div>', box, re.S).group(0)
    assert "（2026年6月1日から2026年10月1日まで・約4.0か月・56回）を当てはめると、合計" in s
    assert "ただし、この56回のうち45回は記事の日までの記録です" in s
    assert "そのため、この1か月平均も良く見えやすい数字です（記事の日までだけでは1か月平均" in s
    assert ("記事を公開した日のあとは61日・10回と短すぎるので円にはしていませんが、この10回だけでは平均は損でした。"
            "記事の日のあとの記録では、この1か月平均のようにはなっていません。") in s
    assert s.index("約4.0か月で割った1か月平均") < s.index("ただし、この56回") < s.index("この10回だけでは平均は損")
    rows = re.findall(r"<tr><td[^>]*>(.*?)</td><td>(.*?)</td>", box)
    assert rows[0][0].startswith("記録の全部") and rows[1][0].startswith("うち記事の日のあと") and rows[2][0].startswith("うち記事の日まで")
    assert rows[1][1] == "出していません<br><small>短すぎるため（この10回だけでは、平均は損）</small>"
    assert "（売買は20回まで）" in box                                       # 6月は上限にかかった
    assert "記事の日までに出て、記事の日のあとに決着した売買（この回では1回）は、記録の全部にだけ入れています" in box
    assert "いちばん悪かった月" not in box and "1か月平均は、その期間の損益の合計を月の数で割った数です" in box
    assert "デモ口座" in box and "投資は自己責任です" in box and "すすめるものでもありません" in box
    assert not re.search(BANNED, box), box


def test_whole_record_mostly_after_article():
    """記事の日のあとが多いときは内訳を並べる。記事の日までが短すぎる（20日・20回）ときは円を出さない。"""
    pre = B.Period(trades(ASOF - dt.timedelta(days=20), 20, 20, [2.0]), ASOF - dt.timedelta(days=20), ASOF)
    post = B.Period(trades(ASOF, 160, 200, [-1.0, 0.8]), ASOF, END)
    whole = B.Period(pre.trs + post.trs, pre.lo, END)
    box = B.signal_box(whole, pre, post, dt.date(2026, 7, 1), dt.date(2026, 12, 14), "作り物の買い", END)
    s = re.search(r'estimate-sum.*?</div>', box, re.S).group(0)
    assert "ただし" not in s
    assert "このうち記事を公開した日のあと（約5.5か月）だけでは1か月平均" in s
    assert ("記事の日までは20日・20回と短すぎるので、分けた数字は出していませんが、記録の全部には入っています。"
            "記事の日までの記録は、この回がこの条件を取り上げるきっかけになった記録なので、良く見えやすい記録です。") in s
    assert whole.mr > 0 and post.mr < 0
    assert "記録の全部ではプラスでも、記事を公開した日のあとだけを見ると、元手は減っています" in box
    assert not re.search(BANNED, box), box


def test_post_article_direction_wording():
    """記事の日のあとが短すぎるときの向き：もうけ（回数が少なすぎるとことわる）・0・まだ無い。"""
    lo, asof, hi = dt.datetime(2026, 6, 1, tzinfo=JST), dt.datetime(2026, 8, 1, tzinfo=JST), dt.datetime(2026, 10, 1, tzinfo=JST)
    pre = B.Period(month_trades(2026, 6, 20, 0.5) + month_trades(2026, 7, 20, 0.5), lo, asof)
    for post_trs, want in ((month_trades(2026, 8, 9, 0.3), "この9回だけでは平均はもうけでしたが、回数が少なすぎて、これからも同じようになるかはわかりません"),
                           (month_trades(2026, 8, 4, 0.0), "この4回だけでは、平均は0でした"),
                           ([], "記事を公開した日のあとは、まだ決着した売買がありません")):
        post = B.Period(post_trs, asof, hi)
        box = B.signal_box(B.Period(pre.trs + post_trs, lo, hi), pre, post, dt.date(2026, 8, 1), dt.date(2026, 12, 14), "作り物", hi)
        assert want in box, want


def test_pips_follow_the_same_lines():
    """ピップスも円と同じ線と同じ上限：記事の日のあとが30回未満なら出さない。合図の多い月は20回までにそろえる。"""
    lo, asof, hi = dt.datetime(2026, 6, 1, tzinfo=JST), dt.datetime(2026, 8, 1, tzinfo=JST), dt.datetime(2026, 10, 1, tzinfo=JST)
    pre = B.Period(month_trades(2026, 6, 50, 0.1, 3.0) + month_trades(2026, 7, 50, 0.1, 3.0), lo, asof)
    post = B.Period(month_trades(2026, 8, 12, 0.1, 3.0), asof, hi)
    box = B.signal_box(B.Period(pre.trs + post.trs, lo, hi), pre, post, dt.date(2026, 8, 1), dt.date(2026, 12, 14), "作り物", hi)
    assert "このうち記事の日のあとの為替の売買は12回と少ないので、ピップスにした試算は出していません" in box
    mo_pre = (asof - lo).days / 30.4375
    want = 20 * 2 * 3.0 / mo_pre                                        # 6月・7月とも20回まで × 3ピップス ÷ 月の数
    assert f"記事の日までは100回で1回あたり平均+3.0ピップス（費用を引いたあと）、1か月に平均約{100 / mo_pre:.1f}回（売買は1か月20回まで）なので、1か月平均で約+{want:.0f}ピップスでした" in box


def test_plain_japanese():
    import check_plain_japanese as P
    pre = B.Period(trades(ASOF - dt.timedelta(days=60), 60, 50, [1.0, 0.2], pips=[5.0]), ASOF - dt.timedelta(days=60), ASOF)
    post = B.Period(trades(ASOF, 160, 200, [-1.0, 0.8], pips=[-2.0]), ASOF, END)
    box = B.signal_box(whole_of(pre, post), pre, post, dt.date(2026, 7, 1), dt.date(2026, 12, 14), "押し目買い", END)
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
