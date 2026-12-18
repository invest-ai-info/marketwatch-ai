# -*- coding: utf-8 -*-
"""新しい柱・第2波＝日本株（pillar_lab_jp.py）のテスト。2026-09-27 新設。

値動き・届出はすべて作り物（ネットワークに出ない）。確かめること＝物差しが事前登録（PILLAR_PREREG.md の
「第2波・日本株」）どおりか、仕込んだ効果を見つけ・仕込まない効果を見つけないか。

実行:  python tests/test_pillar_lab_jp.py     （pytest 不要。pytest でも動く）
"""
import csv
import math
import datetime as dt
import os
import shutil
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import pillar_lab_jp as J  # noqa: E402

D = dt.date


def test_prereg_numbers_match_the_code():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "## 第2波・日本株" in text
    assert J.J1_HOLD == 60 and "60営業日後の終値" in text and "翌営業日の終値" in text
    assert J.J1_COST_BPS == 20.0 and "往復0.2%" in text and J.J1_MIN_N == 200 and "件数200未満" in text
    assert J.J1_GAP == 60 and "60営業日以内に重なったら最初の1件だけ" in text and J.J1_BENCH == "1306.T"
    assert J.J2_T2_FROM == D(2019, 7, 16) and "2019年7月16日" in text and "2営業日前" in text and "3営業日前" in text
    assert J.J2_WINDOW == 10 and "10営業日前の終値" in text and J.J2_SPLIT == "2008-01-01" and "2008年から" in text
    assert J.J1B_MIN_N == 50 and "50件未満" in text and all(g in text for g in J.J1B_GROUPS)
    assert J.J3W_WEEKLY_GAP == 20 and "間が20日を超えたところ" in text
    assert J.J3W_WINDOW == 156 and "直前156週" in text and J.J3W_MIN_HIST == 104 and "104週以上" in text
    assert J.J3W_LAG == 4 and "4営業日後" in text and J.J3W_HOLD == 20 and "20営業日後" in text
    assert J.J3W_SPLIT == "2015-01-01" and "2015年から" in text and J.J3W_MIN_N == 100 and "件数100未満" in text


def test_new_report_and_yahoo_code():
    assert J.is_new_report("大量保有報告書") and J.is_new_report("大量保有報告書（特例対象株券等）")
    assert not J.is_new_report("変更報告書") and not J.is_new_report("訂正報告書（大量保有報告書・変更報告書）")
    assert not J.is_new_report("大量保有報告書（訂正）")
    assert J.yahoo_code("72030") == "7203.T" and J.yahoo_code("130A0") == "130A.T" and J.yahoo_code("") is None


def _market(n_stocks, effect, seed=1, n_days=900, events_per=2):
    """作り物の日足。届出の翌営業日から60営業日、その株だけ effect（対数）だけ市場を上回る"""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2020-01-01", periods=n_days)
    bench = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.008, n_days))), index=days)
    prices, events = {}, []
    for s in range(n_stocks):
        tk = f"{1000 + s}.T"
        r = np.log(bench.values[1:] / bench.values[:-1])
        r = np.concatenate([[0.0], r]) + rng.normal(0, 0.015, n_days)
        for k in range(events_per):
            i = int(rng.integers(80 + k * 300, 300 + k * 300))
            d = days[i - 1].date()                      # 提出日（入るのは翌営業日）
            events.append({"ticker": tk, "date": d})
            r[i + 1:i + 1 + J.J1_HOLD] += effect / J.J1_HOLD
        prices[tk] = pd.Series(100 * np.exp(np.cumsum(r)), index=days)
    return sorted(events, key=lambda x: (x["ticker"], x["date"])), prices, bench


def test_j1_finds_planted_rise_and_not_nothing():
    ev, prices, bench = _market(150, 0.06)
    rows = J.j1_rows(ev, prices, bench)
    r = J.j1_stats(rows, J.j1_placebo(rows, prices, bench, n_perm=200))
    assert r["n"] >= J.J1_MIN_N and r["verdict"] == "届出のあと上がりやすい兆し", (r["n"], r["verdict"], r.get("mean"))
    ev, prices, bench = _market(150, 0.0, seed=2)
    rows = J.j1_rows(ev, prices, bench)
    assert J.j1_stats(rows, J.j1_placebo(rows, prices, bench, n_perm=200))["verdict"] == "差なし（偶然の範囲）"
    ev, prices, bench = _market(40, 0.06)
    rows = J.j1_rows(ev, prices, bench)
    assert J.j1_stats(rows, J.j1_placebo(rows, prices, bench, n_perm=50))["verdict"] == "件数不足"


def test_j1_enters_next_day_and_skips_repeats():
    days = pd.bdate_range("2021-01-04", periods=200)
    c = pd.Series(np.linspace(100, 120, 200), index=days)
    ev = [{"ticker": "X.T", "date": days[10].date()}, {"ticker": "X.T", "date": days[30].date()},   # 20営業日後＝重なり
          {"ticker": "X.T", "date": days[100].date()}]
    rows = J.j1_rows(ev, {"X.T": c}, c * 0 + 50.0)
    assert [r["date"] for r in rows] == [days[11].date().isoformat(), days[101].date().isoformat()]


def test_j2_uses_two_or_three_days_before_month_end():
    days = pd.bdate_range("2019-01-01", "2019-10-31")
    c = pd.Series(np.arange(len(days), dtype=float) + 1000.0, index=days)
    rows = {r["date"][:7]: r for r in J.j2_rows(c)}
    # 2019年3月の最終の取引日は29日（金）→ 3営業日前＝26日。9月は30日（月）→ 2営業日前＝26日
    i_mar = list(days.date).index(D(2019, 3, 26))
    assert abs(rows["2019-03"]["run"] - np.log(c.iloc[i_mar] / c.iloc[i_mar - 10]) * 1e4) < 1e-9
    i_sep = list(days.date).index(D(2019, 9, 26))
    assert abs(rows["2019-09"]["run"] - np.log(c.iloc[i_sep] / c.iloc[i_sep - 10]) * 1e4) < 1e-9
    assert "2019-10" in rows


def _n225(effect, seed=3):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("1990-01-01", "2026-08-31")
    r = rng.normal(0, 0.012, len(days))
    s = pd.Series(r, index=days)
    for (y, m), grp in s.groupby([s.index.year, s.index.month]):
        if m in (3, 9):
            k = s.index.get_loc(grp.index[-1])
            lag = 2 if grp.index[-1].date() >= J.J2_T2_FROM else 3
            r[k - lag - 9:k - lag + 1] += effect / 10
    return pd.Series(1000 * np.exp(np.cumsum(r)), index=days)


def test_j2_finds_planted_run_up_and_not_nothing():
    assert J.j2_stats(J.j2_rows(_n225(0.03)))["verdict"] == "権利取りの上昇が見える"
    assert J.j2_stats(J.j2_rows(_n225(0.0)))["verdict"] == "見えない（偶然の範囲）"


def test_history_is_read_back_without_duplicates():
    tmp = tempfile.mkdtemp()
    orig = J.HIST_DIR
    J.HIST_DIR = tmp
    try:
        for year, ids in (("2024", ["a", "b"]), ("2025", ["b", "c"])):
            with open(os.path.join(tmp, f"{year}.csv"), "w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=J.HIST_FIELDS)
                w.writeheader()
                for i in ids:
                    w.writerow({"date": f"{year}-01-05", "id": i, "desc": "大量保有報告書", "isec": "72030"})
        rows = J.load_history()
        assert [r["id"] for r in rows] == ["a", "b", "c"]
        assert J.j1_events(rows)[0]["ticker"] == "7203.T"
    finally:
        J.HIST_DIR = orig
        shutil.rmtree(tmp, ignore_errors=True)


def test_business_days_skip_weekends_and_holidays():
    bd = J.business_days(D(2026, 5, 1), D(2026, 5, 8))
    assert bd == [D(2026, 5, 1), D(2026, 5, 7), D(2026, 5, 8)]           # 連休（4〜6日）と土日を飛ばす


def _margin_sheet(weeks, ratio_of):
    """「信用取引現在高」と同じ形の表（月日の行＋委託/自己/合計、次の行に 売残高/買残高・各2列）"""
    rows = [["信用取引現在高"] + ["nan"] * 12, ["Outstanding"] + ["nan"] * 12, ["nan"] * 13,
            ["月日", "委託", "nan", "nan", "nan", "自己", "nan", "nan", "nan", "合計", "nan", "nan", "nan"],
            ["nan", "売残高", "nan", "買残高", "nan", "売残高", "nan", "買残高", "nan", "売残高", "nan", "買残高", "nan"]]
    rows.append([D(2001, 1, 31), "100", "1", "300", "1"] + ["1"] * 8)      # 古い月ごとの部分（使わない）
    rows.append([D(2001, 3, 31), "100", "1", "300", "1"] + ["1"] * 8)
    for k, d in enumerate(weeks):
        rows.append([d, "1000", "1", str(1000 * ratio_of(k)), "1"] + ["1"] * 8)
    rows.append(["注:", "nan"] + ["nan"] * 11)
    return pd.DataFrame(rows)


def test_parse_margin_sheet_keeps_weekly_part_only():
    weeks = [D(2002, 1, 4) + dt.timedelta(days=7 * k) for k in range(30)]
    ser = J.parse_margin_sheet(_margin_sheet(weeks, lambda k: 3.0))
    assert len(ser) == 30 and ser[0][0] == D(2002, 1, 4) and ser[0][1] == 1000 and ser[0][2] == 3000
    # 祝日で1週抜けた（間が14日）ところで切らない（2026-09-27 の1回目はここで切れて19週しか残らなかった）
    holiday = weeks[:10] + weeks[11:]
    assert len(J.parse_margin_sheet(_margin_sheet(holiday, lambda k: 3.0))) == 29


def _j3w_data(effect, seed=7, n_weeks=1100):
    rng = np.random.default_rng(seed)
    weeks = [D(2003, 1, 3) + dt.timedelta(days=7 * k) for k in range(n_weeks)]
    ratio = np.exp(np.cumsum(rng.normal(0, 0.05, n_weeks)))
    ser = J.parse_margin_sheet(_margin_sheet(weeks, lambda k: ratio[k]))
    sig = dict(J.j3w_signals(ser))
    days = pd.bdate_range("2002-11-01", "2024-12-31")
    r = rng.normal(0, 0.012, len(days))
    dd = days.values.astype("datetime64[D]")
    for d, sgn in sig.items():                                        # 入る日から20営業日、予想の向きに動かす
        k = int(np.searchsorted(dd, np.datetime64(d), side="right")) - 1
        i0 = k + J.J3W_LAG
        r[i0 + 1:i0 + 1 + J.J3W_HOLD] += effect * sgn / J.J3W_HOLD
    close = pd.Series(10000 * np.exp(np.cumsum(r)), index=days)
    return ser, close


def test_j3w_finds_planted_contrarian_and_not_nothing():
    ser, close = _j3w_data(0.05)
    r = J.j3w_stats(J.j3w_rows(J.j3w_signals(ser), close), n_perm=300)
    assert r["n"] >= J.J3W_MIN_N and r["verdict"] == "個人の信用の偏りの逆の兆し", (r["n"], r["verdict"], r.get("mean"))
    ser, close = _j3w_data(0.0, seed=8)
    assert J.j3w_stats(J.j3w_rows(J.j3w_signals(ser), close), n_perm=300)["verdict"] == "差なし（偶然の範囲）"
    ser, close = _j3w_data(-0.05, seed=9)
    assert J.j3w_stats(J.j3w_rows(J.j3w_signals(ser), close), n_perm=300)["verdict"] == "個人と同じ向きの兆し"


def test_j1b_classify_follows_the_registered_order():
    C = J.classify
    assert C({"proposal": "取締役の選任について株主提案を行う", "purpose": "純投資"}) == "物言う"
    assert C({"proposal": "該当事項なし", "purpose": "純投資"}) == "純投資"
    assert C({"purpose": "純投資及び状況に応じて重要提案行為等を行うこと"}) == "物言う"
    assert C({"purpose": "純投資。重要提案行為等を行うことはない"}) == "純投資"
    assert C({"purpose": "純投資", "residual": 1000000.0}) == "潜在株あり"
    assert C({"purpose": "第三者割当の引受による保有"}) == "潜在株あり"
    assert C({"purpose": "経営参加を目的とする"}) == "経営参加・支配"
    assert C({"purpose": "資本業務提携に基づく保有"}) == "政策・提携"
    assert C({"purpose": "資産運用"}) == "その他"


def test_parse_doc_fields_reads_the_elements():
    head = "要素ID\t項目名\tコンテキストID\t相対年度\t連結・個別\t期間・時点\tユニットID\t単位\t値\n"
    rows = [("jplvh_cor:PurposeOfHolding", "FilingDateInstant_A", "純投資"),
            ("jplvh_cor:PurposeOfHolding", "FilingDateInstant_B", "純投資"),
            ("jplvh_cor:ActOfMakingImportantProposalEtc", "FilingDateInstant_A", "該当事項なし"),
            ("jplvh_cor:NumberOfResidualStocksHeld", "FilingDateInstant_A", "１，２００"),
            ("jplvh_cor:TotalAmountOfFundingForAcquisition", "FilingDateInstant_A", "1000"),
            ("jplvh_cor:TotalAmountOfBorrowings", "FilingDateInstant_A", "600")]
    txt = head + "".join(f"{e}\tx\t{c}\t当期\tその他\t時点\tJPY\t円\t{v}\n" for e, c, v in rows)
    f = J.parse_doc_fields(txt)
    assert f["purpose"] == "純投資" and f["proposal"] == "該当事項なし" and f["residual"] == 1200.0
    assert f["fund_total"] == 1000.0 and f["fund_borrow"] == 600.0 and J.classify(f) == "潜在株あり"


def _j1b_rows(effect_by_group, n=120, seed=11):
    rng = np.random.default_rng(seed)
    rows, docs, base = [], {}, {}
    purpose = {"物言う": {"purpose": "重要提案行為等を行うこと"}, "潜在株あり": {"purpose": "純投資", "residual": 5.0},
               "純投資": {"purpose": "純投資"}}
    k = 0
    for g, eff in effect_by_group.items():
        for i in range(n):
            tk = f"{2000 + k}.T"
            k += 1
            d = D(2022, 1, 3) + dt.timedelta(days=int(rng.integers(0, 1400)))
            base[tk] = -0.03
            rows.append({"ticker": tk, "date": d.isoformat(), "i0": 100, "x": -0.03 + eff + rng.normal(0, 0.05), "id": f"S{k}"})
            docs[f"S{k}"] = dict(purpose[g], ok=True)
    return rows, docs, base


def test_j1b_judges_each_group_against_its_own_baseline():
    rows, docs, base = _j1b_rows({"物言う": 0.05, "潜在株あり": -0.05, "純投資": 0.0})
    out = J.j1b_stats(rows, docs, base)
    assert out["groups"]["物言う"]["verdict"] == "物言う株主の届出のあと上がりやすい兆し"
    assert out["groups"]["潜在株あり"]["verdict"] == "資金調達の引受先の届出のあと下がりやすい兆し"
    assert out["groups"]["純投資"]["verdict"] == "読むための表" and out["groups"]["その他"]["verdict"] == "件数不足"
    rows, docs, base = _j1b_rows({"物言う": 0.0, "潜在株あり": 0.0}, seed=12)
    out = J.j1b_stats(rows, docs, base)
    assert out["groups"]["物言う"]["verdict"] == "見えない" and out["groups"]["潜在株あり"]["verdict"] == "見えない"


def test_render_md_runs_on_partial_results():
    md = J.render_md({"generated_at": "x", "prereg_sha256": "a" * 64, "j1": {"error": "e"},
                      "j2": {"verdict": "見えない（偶然の範囲）", "by_month": {3: {"n": 1, "run": 1.0}}},
                      "j3": [{"url": "u", "ok": False, "error": "e"}], "collect": {"days_left": 3},
                      "j3f": {"files": [{"url": "f", "ok": True, "kind": "xls", "sheets": {"s": {"rows": 9, "cols": 4}}}]},
                      "j3w": {"verdict": "差なし（偶然の範囲）", "n": 120, "hold60": {"n": 1, "mean": 0.1}}})
    assert "投資助言ではありません" in md and "J3" in md and "計算できず" in md and "s（9行×4列）" in md


# ── J1c（2026-12-18）──

def _csv(rows):
    head = "要素ID\t項目名\tコンテキストID\t相対年度\t連結・個別\t期間・時点\tユニットID\t単位\t値\n"
    return head + "".join(f"{e}\tx\t{c}\t当期\tその他\t時点\tJPY\t円\t{v}\n" for e, c, v in rows)


def test_prereg_has_j1c():
    text = open("PILLAR_PREREG.md", encoding="utf-8").read()
    assert "### J1c" in text and "99%" in text and "180日以内" in text and "+5% 以上" in text
    assert J.J1C_E2_DAYS == 180 and J.J1C_R1_BIG == 0.05 and J.J1C_MIN_N == 50 and J.J1C_E2_MAX_FETCH == 3


def test_parse_doc_fields2_reads_filer_ratio_and_trades():
    tx = ("<table><tr><td>年月日</td><td>市場内外取引の別</td></tr>"
          "<tr><td>2026年9月1日</td><td>普通株式</td><td>市場内</td><td>取得</td></tr>"
          "<tr><td>2026年9月2日</td><td>普通株式</td><td>市場内</td><td>取得</td></tr></table>")
    txt = _csv([("jplvh_cor:IndividualOrCorporation", "FilingDateInstant_jplvh010000-01", "法人（有限責任事業組合）"),
                ("jplvh_cor:Name", "FilingDateInstant_jplvh010000-01", "エリオット・インターナショナル・エルピー"),
                ("jplvh_cor:ResidentialAddressOrAddressOfRegisteredHeadquarter", "FilingDateInstant_jplvh010000-01", "ケイマン諸島グランドケイマン"),
                ("jplvh_cor:DescriptionOfBusiness", "FilingDateInstant_jplvh010000-01", "投資運用業"),
                ("jplvh_cor:HoldingRatioOfShareCertificatesEtc", "FilingDateInstant_jplvh010000-01", "0.0410"),
                ("jplvh_cor:HoldingRatioOfShareCertificatesEtc", "FilingDateInstant", "0.0612"),
                ("jplvh_cor:HoldingRatioOfShareCertificatesEtcPerLastReport", "FilingDateInstant", "0.0500"),
                (J.EL_TX60, "FilingDateInstant_jplvh010000-01", tx)])
    f = J.parse_doc_fields2(txt)
    assert abs(f["ratio"] - 6.12) < 1e-9 and abs(f["prev"] - 5.0) < 1e-9
    assert f["ind_corp"].startswith("法人") and f["address"].startswith("ケイマン") and "取得" in f["tx60"] and "<" not in f["tx60"]
    assert J.is_foreign(f["address"]) and J.classify_filer(f, "大量保有報告書") == "物言う株主の名簿"
    assert J.classify_method(f["tx60"]) == "市場内だけ" and J.buy_days(f["tx60"]) == "0〜2回" and J.ratio_bin(f["ratio"]) == "5〜7%"


def test_is_foreign_uses_prefectures_and_designated_cities():
    assert not J.is_foreign("名古屋市昭和区") and not J.is_foreign("東京都港区") and not J.is_foreign("")
    assert not J.is_foreign("大阪府大阪市") and J.is_foreign("アメリカ合衆国ニューヨーク州") and J.is_foreign("英国ロンドン市")
    assert J.is_foreign("Singapore 048624") and not J.is_foreign("日本国東京都")


def test_classify_filer_follows_the_registered_order():
    C = J.classify_filer
    hf = {"ind_corp": "法人", "address": "香港中環", "business": "資産運用業", "names": ["XYZ Capital Ltd"], "purpose": "純投資"}
    assert C(hf, "大量保有報告書") == "海外・ヘッジファンド型"
    assert C(hf, "大量保有報告書（特例対象株券等）") == "海外・大手の運用会社や証券（特例報告）"
    assert C(dict(hf, business="自動車の製造", names=["ABC Motors Inc."]), "大量保有報告書") == "海外・事業会社など"
    assert C(dict(hf, purpose="純投資及び重要提案行為等を行うこと"), "大量保有報告書") == "物言う（名簿の外）"
    jp = {"ind_corp": "法人", "address": "東京都千代田区", "business": "投資事業", "names": ["〇〇投資事業有限責任組合"], "purpose": "純投資"}
    assert C(jp, "大量保有報告書（特例対象株券等）") == "国内・特例報告（銀行・証券・運用会社）"
    assert C(jp, "大量保有報告書") == "国内・運用会社やファンド"
    assert C(dict(jp, business="食品の製造販売", names=["〇〇食品株式会社"]), "大量保有報告書") == "国内・事業会社"
    assert C({"ind_corp": "個人", "address": "福井県坂井市", "names": ["山田太郎"]}, "大量保有報告書") == "国内・個人"
    assert C({"ind_corp": "法人", "names": ["株式会社レノ"], "address": "東京都渋谷区"}, "大量保有報告書") == "物言う株主の名簿"
    assert C({"ind_corp": "法人", "names": ["株式会社レノバ"], "address": "東京都中央区", "business": "発電"}, "大量保有報告書") == "国内・事業会社"


def test_classify_method_order():
    M = J.classify_method
    assert M("") == "60日の取引なし・読めない" and M("該当事項なし") == "60日の取引なし・読めない"
    assert M("2026年1月5日 普通株式 市場外 取得 公開買付けによる") == "公開買付け"
    assert M("2026年1月5日 普通株式 市場外 取得 第三者割当") == "第三者割当・新株予約権・転換"
    assert M("2026/01/05 普通株式 市場外 取得 相続") == "組織再編・相続・贈与"
    assert M("市場内外取引の別\n2026年1月5日 市場内 取得\n2026年1月6日 市場外 取得") == "市場内と市場外の両方"
    assert M("市場内外取引の別\n2026年1月5日 市場外 取得 相対取引") == "市場外（相対など）だけ"
    assert J.buy_days("\n".join(f"2026年1月{d}日 市場内 取得" for d in range(1, 13))) == "10回以上"


def test_e2_picks_first_increase_by_the_same_filer():
    hist = [{"id": "N1", "date": "2024-01-10", "dt": "2024-01-10 15:30", "desc": "大量保有報告書", "filer_code": "F1", "issuer": "E1", "isec": "12340"},
            {"id": "C1", "date": "2024-02-01", "dt": "2024-02-01 15:00", "desc": "変更報告書", "filer_code": "F1", "issuer": "E1", "isec": "12340"},
            {"id": "C2", "date": "2024-03-01", "dt": "2024-03-01 15:00", "desc": "変更報告書", "filer_code": "F1", "issuer": "E1", "isec": "12340"},
            {"id": "C3", "date": "2024-03-02", "dt": "2024-03-02 15:00", "desc": "変更報告書", "filer_code": "F9", "issuer": "E1", "isec": "12340"},
            {"id": "C4", "date": "2024-12-01", "dt": "2024-12-01 15:00", "desc": "変更報告書", "filer_code": "F1", "issuer": "E1", "isec": "12340"}]
    ev = J.j1_events(hist)
    c = J.e2_candidates(hist, ev)
    assert [r["id"] for r in c["N1"]] == ["C1", "C2"]
    docs2 = {"C1": {"ok": True, "ratio": 5.5, "prev": 6.0}, "C2": {"ok": True, "ratio": 7.2, "prev": 5.5}}
    assert J.first_increase(c["N1"], docs2)["id"] == "C2"


def _j1c_items(eff_by, n=150, seed=21):
    rng = np.random.default_rng(seed)
    items = []
    k = 0
    for (filer, method, foreign), eff in eff_by.items():
        for i in range(n):
            k += 1
            d = D(2022, 1, 3) + dt.timedelta(days=int(rng.integers(0, 1400)))
            v = eff + rng.normal(0, 0.05)
            items.append({"ticker": f"{3000 + k}.T", "date": d.isoformat(), "v": v, "v120": v * 1.5, "pre60": rng.normal(0, 0.1),
                          "r1": float(rng.normal(0, 0.04)), "d5": 0.0, "d20": v / 2, "d60": v, "d120": v * 1.5,
                          "filer": filer, "method": method, "foreign": foreign, "rbin": "5〜7%", "buydays": "3〜9回", "borrow": False})
    return items


def test_j1c_finds_planted_effect_and_not_nothing():
    items = _j1c_items({("海外・ヘッジファンド型", "市場内だけ", True): 0.05, ("国内・個人", "市場外（相対など）だけ", False): 0.0})
    out = J.j1c_stats(items, [])
    assert out["hyp"]["H1 海外のヘッジファンド型"]["verdict"] == "海外のヘッジファンド型の届出のあと上がりやすい兆し"
    assert out["hyp"]["H3 市場内だけで買い集めた"]["verdict"].endswith("上がりやすい兆し")
    assert out["hyp"]["H4 買い増しの続報のあと"]["verdict"] == "件数不足"
    assert out["by_filer"]["国内・個人"]["mean"] is not None and "top20" in out
    items = _j1c_items({("海外・ヘッジファンド型", "市場内だけ", True): 0.0}, seed=22)
    out = J.j1c_stats(items, items[:80])
    assert out["hyp"]["H1 海外のヘッジファンド型"]["verdict"] == "見えない"
    md = J.render_md({"generated_at": "x", "prereg_sha256": "a" * 64, "j1c": out, "docs2": {"docs2_total": 1}})
    assert "J1c" in md and "上げ続けた" in md and "投資助言ではありません" in md


def test_j1c_paths_measure_shape_from_the_day_before_filing():
    idx = pd.bdate_range("2023-01-02", periods=400)
    bench = pd.Series(100.0, index=idx)
    px = pd.Series(100.0, index=idx)
    d0 = idx[200].date()                       # 提出日
    px.iloc[200:] = 110.0                       # 提出日に +10%（初日の反応）
    px.iloc[230:] = 121.0                       # その後 +10%
    rows = J.j1c_paths([{"ticker": "1111.T", "date": d0, "id": "N1"}], {"1111.T": px}, bench)
    r = rows[0]
    assert r["i0"] == 201 and abs(r["r1"] - math.log(1.1)) < 1e-9 and abs(r["pre60"]) < 1e-12
    assert abs(r["d20"]) < 1e-12 and abs(r["d60"] - math.log(1.1)) < 1e-9


if __name__ == "__main__":
    fails = 0
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        try:
            fn()
            print(f"  ✅ {name}")
        except AssertionError as e:
            fails += 1
            print(f"  ❌ {name}: {e}")
    print(f"--- {len(tests) - fails}/{len(tests)} 合格 ---")
    sys.exit(1 if fails else 0)
