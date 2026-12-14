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


def test_whole_record_total_divided_by_months():
    """答えの数字＝取れるだけ長い期間（記録の全部）の損益の合計を月の数で割った1か月平均（オーナー「2年だったら24で割って」）。
    記事の日までが短い（20日・20回）ときは、内訳の円は出さない。"""
    pre = B.Period(trades(ASOF - dt.timedelta(days=20), 20, 20, [2.0]), ASOF - dt.timedelta(days=20), ASOF)
    post = B.Period(trades(ASOF, 160, 200, [-1.0, 0.8]), ASOF, END)
    whole = whole_of(pre, post)
    assert not pre.ok and post.ok and whole.ok
    mo = (END - pre.lo).total_seconds() / 86400 / 30.4375
    total = 20 * 2.0 + 200 * -0.1                                    # 20回まで／月には届かない（約39回/月）→ 上限で抑える
    capped = min(whole.n, 20 * mo)
    assert abs(whole.tot - whole.mean * capped) < 1e-9 and abs(whole.mr - whole.tot / mo) < 1e-9
    assert abs(whole.mean * whole.n - total) < 1e-9
    box = B.signal_box(whole, pre, post, dt.date(2026, 7, 1), dt.date(2026, 12, 14), "作り物の買い", END)
    s = re.search(r'estimate-sum.*?</div>', box, re.S).group(0)
    assert f"約{mo:.1f}か月・220回）を当てはめると、合計" in s and f"約{mo:.1f}か月で割った1か月平均は" in s
    assert "このうち記事を公開した日のあと（約5.5か月）だけでは1か月平均−20,000円でした" in s
    assert "記事の日までは20日・20回と短すぎるので、分けた数字は出していません" in s
    rows = re.findall(r"<tr><td[^>]*>(.*?)</td>", box)
    assert rows[0].startswith("記録の全部") and rows[1].startswith("うち記事の日のあと") and rows[2].startswith("うち記事の日まで")
    assert "いちばん悪かった月" not in box                                  # 1か月だけの計算はしない
    assert "1か月平均は、その期間の損益の合計を月の数で割った数です" in box
    assert "デモ口座" in box and "投資は自己責任です" in box and "すすめるものでもありません" in box
    assert not re.search(BANNED, box), box


def test_selected_record_is_flagged_as_looking_good():
    """記事の日までがプラスで短め（60日・50回）、記事の日のあとも短め（40日・40回）のとき：
    答えは記録の全部。内訳も出し、「短い」「良く見えやすい」「記事の日のあとの方が低い」とことわる。"""
    pre = B.Period(trades(ASOF - dt.timedelta(days=60), 60, 50, [1.0, 0.2]), ASOF - dt.timedelta(days=60), ASOF)
    end = ASOF + dt.timedelta(days=40)
    post = B.Period(trades(ASOF, 40, 40, [-1.0, 1.2]), ASOF, end)
    whole = whole_of(pre, post)
    assert pre.ok and pre.short and post.ok and post.short and whole.ok and whole.short     # 全部でも100日・90回
    box = B.signal_box(whole, pre, post, dt.date(2026, 7, 1), dt.date(2026, 12, 14), "作り物の買い", end)
    s = re.search(r'estimate-sum.*?</div>', box, re.S).group(0)
    assert s.index("記録の全部") < s.index("記事を公開した日のあと") < s.index("記事の日まで（")
    assert "記録の全部でも100日・90回と短いので、偶然の影響を大きく受けます" in s
    assert "記事の日のあとの記録は40日・40回と短いので、偶然の影響を大きく受けます" in s
    assert "きっかけになった記録なので、良く見えやすい記録です。実際に、記事の日のあとの方が低い成績でした。" in s
    assert "記事の日までの記録は、この回がこの条件を取り上げるきっかけになった記録です" in box   # 表の下の注にも
    assert not re.search(BANNED, box), box


def test_pips_follow_the_same_lines():
    """ピップスも円と同じ線：記事の日のあとが30回未満なら出さない。20回より多い月は20回まで。"""
    pre = B.Period(trades(ASOF - dt.timedelta(days=120), 120, 400, [0.1], pips=[3.0]), ASOF - dt.timedelta(days=120), ASOF)
    end = ASOF + dt.timedelta(days=100)
    post = B.Period(trades(ASOF, 100, 12, [0.1], pips=[3.0]), ASOF, end)
    box = B.signal_box(whole_of(pre, post), pre, post, dt.date(2026, 7, 1), dt.date(2026, 12, 14), "作り物の買い", end)
    assert "このうち記事の日のあとの為替の売買は12回と少ないので、ピップスにした試算は出していません" in box
    assert "記録の全部は412回で1回あたり平均+3.0ピップス（費用を引いたあと）" in box
    assert "（売買は20回まで）なので、1か月平均で約+60ピップスでした" in box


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
