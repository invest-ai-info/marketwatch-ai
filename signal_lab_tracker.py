# -*- coding: utf-8 -*-
"""
signal_lab_tracker.py — 前向きトラッカー（登録→out-of-sample で蓄積→自動昇格判定）。

考え方:
- 発見スイープ(signal_lab_sweep.py)は in-sample の「候補出し」。ここに登録したら、以後は
  「登録日(registered_at)以降に発火したシグナルだけ」で勝率を測る＝定義上アウトオブサンプル。
  これにより「たくさん試しても p-hacking で自滅しない」を構造的に担保する。
- 昇格はコード化した事前宣言ルールで自動判定（方向対応）:
    edge（順＝損益分岐超を期待）: forward N≥min_n かつ forward CI下限 > breakeven → ✅昇格（本物のエッジ確認）
    gate（逆＝回避を期待）      : forward N≥min_n かつ forward CI上限 < breakeven → ✅昇格（回避ゲート確認）
    反証（期待と逆に確定）した場合は rejected。どちらも未達なら tracking（蓄積中）。
  🆕 2026-07-19 昇格入口の対称化（オーナー承認・以後の新規昇格に適用＝既存昇格へは不遡及）:
    (1) 昇格は基準合格がチェックポイント2回連続（promote_strikes）ではじめて確定
        ＝降格の2ストライクと対称。1回のラッキーCPによる winner's curse 昇格を防ぐ
        （実例: 指数×ロングは N43-60 の初期好調1回で昇格→N212 で R+0.05 まで平均回帰）。
    (2) holdout_pass=False（時間分割ホールドアウトで不合格が確定）の仮説はライブCIのみで昇格しない
        （holdout 未評価=None はブロックしない＝ライブ専用仮説を永久昇格不能にしないため）。
    反証(rejected)は従来どおり1CPで確定（エッジに不利方向＝保守側なので非対称のまま）。
- ⚠️ 昇格はあくまで「ライブ配信フィルタ/信頼度へ反映する“候補”」を旗立てするだけ。
  発火エンジンや配信条件には絶対に自動で触れない（CLAUDE.md の鉄則）。人間が最終反映。

使い方:
    python signal_lab_tracker.py update                 # 最新signals-logで全件再計算＋昇格判定＋表示
    python signal_lab_tracker.py register --from sweep.json   # FDR通過候補を登録（重複は無視）
    python signal_lab_tracker.py table [--html]         # 記事用トラッカー表を出力
    python signal_lab_tracker.py weekly [--dry-run]     # 🆕 2026-12-15 週1回の番付の見直しだけ（ふだんは update の中で自動）
    共通オプション: --date YYYY-MM-DD（基準日。既定は今日／routineでは固定日を渡す）

データ: signal-lab-tracker.json（GitHub側でroutineが更新・commit＝SYNC禁忌にする）
"""
import argparse
import datetime
import html
import json
import os
import sys

from signal_lab_verify import wilson, closed, win, match
from signal_lab_sweep import BREAKEVEN, load_log, r_of, _mean_std
import recheck_status as RS  # 🆕 2026-11-27 検算の関門（昇格は数え直すまで表に「🔍数え直し待ち」）

ROOT = os.path.dirname(os.path.abspath(__file__))
TRACKER = os.path.join(ROOT, "signal-lab-tracker.json")
PROMOTE_MIN_N = 80          # 昇格に必要な前向きN（既存基準 N≥80）

# 🆕 2026-07-21 ユニバース凍結（1d拡張と同時導入・オーナー承認）:
#   generate_technical_alerts.py の SYMBOLS_1D_EXTRA（銅/プラチナ/天然ガス/米10年債/ETH/DAX/HSI/SOX）は
#   記録専用レーン。既存仮説は「18銘柄ユニバース」を前提に事前登録されているため、拡張銘柄が
#   direction/state 等の group 無しフィルタ経由で前向きNに混入すると母集団が途中で変わる＝前向き検証の汚染。
#   → トラッカーの全集計はこの凍結ユニバースに限定する（生ログ signals-log は全銘柄を記録し続ける）。
#   拡張銘柄を含む仮説を検証したくなったら、人間が GROUPS 正式拡張＋新Q事前登録をしてから。
LEGACY_UNIVERSE = frozenset({
    "GC=F", "SI=F", "CL=F", "NKD=F", "ES=F", "NQ=F", "YM=F", "^FTSE", "BTC-USD",
    "USDJPY=X", "EURJPY=X", "GBPJPY=X", "AUDJPY=X",
    "EURUSD=X", "GBPUSD=X", "AUDUSD=X", "EURAUD=X", "GBPAUD=X",
})


def freeze_universe(data):
    """トラッカー集計用に凍結ユニバース（18銘柄）へ絞る。除外件数を表示（沈黙の欠落防止）。"""
    kept = [d for d in data if d.get("ticker") in LEGACY_UNIVERSE]
    dropped = len(data) - len(kept)
    if dropped:
        print(f"🧊 ユニバース凍結: 1d拡張銘柄の {dropped} 件を集計から除外（記録は signals-log に残存）")
    return kept


# 🆕 2026-07-23 Q23 拡張ユニバース正式組入れ（人間による正式拡張・事前登録済み）:
#   signal_lab_verify.GROUPS に新設した拡張 group（既存 group と非重複）を filter に持つ仮説だけ、
#   凍結を迂回して全量データで集計する。既存仮説（group 無し含む）は従来どおり18銘柄凍結＝汚染なし。
EXTENDED_GROUPS = frozenset({"metal_x", "energy_x", "rates", "crypto_x", "index_x"})


def pick_data(h, frozen, full):
    """仮説ごとの集計データ選択: 拡張group仮説=全量 / それ以外=凍結ユニバース。"""
    return full if (h.get("filter") or {}).get("group") in EXTENDED_GROUPS else frozen
# 🕰️ 事前登録ルール（2026-07-02 宣言・以後変更しない）:
#   時間分割ホールドアウト（sweep --split。発見に一切使っていない直近数年で同方向に有意）を
#   合格した仮説は、擬似out-of-sampleを既に数百〜数千件通過しているため、ライブ前向きNの
#   要求を 80→30 に緩和する。ホールドアウト情報が無い仮説は従来どおり N≥80。
PROMOTE_MIN_N_HOLDOUT = 30
BE_PCT = BREAKEVEN * 100    # 43.0


def min_n_of(h):
    """仮説ごとの昇格に必要な前向きN（ホールドアウト合格なら緩和）。"""
    return PROMOTE_MIN_N_HOLDOUT if h.get("holdout_pass") else PROMOTE_MIN_N

# 初期登録（トラッカー未作成時のシード）。
# registered_at: 既に過去記事で宣言済みの仮説はその宣言日、新規発見は今日。
SEED = [
    # ── 20年バックテスト(日足)で FDR 通過した頑健な順エッジ＝tf=1d で前向き登録 ──
    #    （ライブの日足ストリームで out-of-sample に検証。()内は20年backtest勝率）
    {"id": "index_long_1d", "label": "指数×ロング(日足)", "filter": {"group": "index", "direction": "long", "tf": "1d"},
     "kind": "edge", "registered_at": "2026-06-16"},          # 44.7% N3699
    {"id": "metal_long_1d", "label": "メタル×ロング(日足)", "filter": {"group": "metal", "direction": "long", "tf": "1d"},
     "kind": "edge", "registered_at": "2026-06-16"},          # 52.9% N1557
    {"id": "btc_long_1d", "label": "BTC×ロング(日足)", "filter": {"group": "btc", "direction": "long", "tf": "1d"},
     "kind": "edge", "registered_at": "2026-06-16"},          # 52.1% N589
    {"id": "index_revL_1d", "label": "指数×逆張り買い(日足)", "filter": {"group": "index", "reversal_long": True, "tf": "1d"},
     "kind": "edge", "registered_at": "2026-06-16"},          # 47.6% N1127
    # ── 20年で頑健な回避ゲート（tf=1d） ──
    {"id": "other_fx_1d", "label": "other_fxクロス(日足・回避)", "filter": {"group": "other_fx", "tf": "1d"},
     "kind": "gate", "registered_at": "2026-06-16"},          # 38.0% N4032
    {"id": "short_1d", "label": "ショート全般(日足・回避)", "filter": {"direction": "short", "tf": "1d"},
     "kind": "gate", "registered_at": "2026-06-16"},          # 39.3% N4085
    {"id": "dntrend_1d", "label": "下降トレンド発火(日足・回避)", "filter": {"trend": "下降", "tf": "1d"},
     "kind": "gate", "registered_at": "2026-06-16"},          # 40.5% N4088
    # ── ライブ1か月でも20年でも一貫して強い（足を絞らない＝全足ライブ） ──
    {"id": "index_long_live", "label": "指数×ロング(全足ライブ)", "filter": {"group": "index", "direction": "long"},
     "kind": "edge", "registered_at": "2026-06-12"},
    # ── FX2年intradayで唯一FDRを生き残ったエッジ＝コア仮説「売られすぎの逆張り買い」を前向き検証 ──
    {"id": "rsi_oversold_edge", "label": "売られすぎ逆張り買い(rsi_oversold_bounce・全足)", "filter": {"signal": "rsi_oversold_bounce"},
     "kind": "edge", "registered_at": "2026-06-16"},   # FX intraday 47.4%（q=0.06）
    # 注: 旧SEEDの「メタル＝回避ゲート」「全逆張り買い」はライブ1か月(主に時間足・極小N)由来で
    #     20年日足エビデンス(メタル×ロング勝ち/逆張りは指数限定)と矛盾するため不採用。
    # ── Q35 全数探索スイープ(2026-07-27)の新規3件 ─────────────────────────
    #   宣言グリッド61,913セル/評価5,993→train FDR通過858→holdout生存168→
    #   hourアーティファクト54件除去→観測集合で統合すると実質7系統。うち既知(metal/other_fx/btc/tf=1d)を
    #   除いた**新規3件**をここに登録する。⚠️BT合格は前向き入りの資格でしかない(DOCTRINE §0-2)。
    #   registered_at=登録日以降の発火のみ計上＝遡及しない。
    {"id": "bb_lower_1d_gate", "label": "BB下限タッチ(日足・回避)",
     "filter": {"tf": "1d", "signal": "bb_lower_touch"},
     "kind": "gate", "registered_at": "2026-07-27"},   # Q35 train-0.131→holdout-0.121 (N1772→765)
    {"id": "jpyfx_rsimid_gate", "label": "JPYクロス×RSI中立帯(回避)",
     "filter": {"group": "jpy_fx", "rsi_band": "mid"},
     "kind": "gate", "registered_at": "2026-07-27"},   # Q35 train-0.191→holdout-0.111 (N474→930)
    {"id": "long_up_above_edge", "label": "ロング×上昇トレンド×MA両線の上",
     "filter": {"direction": "long", "trend": "上昇", "ma_pos": "above_both"},
     "kind": "edge", "registered_at": "2026-07-27"},   # Q35 train+0.110→holdout+0.073 (N1606→4396)
    # ── Q44 BTC×1h 回避ゲート（2026-07-27 事前登録・hypothesis_queue.md Q44・SHA256凍結）──
    {"id": "btc_1h_gate", "label": "BTC×1時間足(回避)", "filter": {"group": "btc", "tf": "1h"},
     "kind": "gate", "registered_at": "2026-07-27"},   # 遡及 N91 勝率31.9% グロス-0.2564 CI[-0.452,-0.060]
]
# ⚠️ **SEED は「トラッカー未作成時」にしか使われない**（load_tracker は既存 JSON があればそれを返す）。
#    signal-lab-tracker.json は GitHub 側で routine が生成済み＝**SEED に足しただけの仮説は永久に登録されない**。
#    実際 2026-07-27 に Q35 の3件を SEED に足したが、同日のリモート tracker（51件）に**入っていなかった**。
#    新規登録は必ず下の「日付つき register 定数」経由にすること（COMBO/STATE と同じ経路）。


# 🕰️ 2026-07-02 時間分割ホールドアウト検証の確定結果（コードが単一ソース・以後変更しない）。
#   実行: python signal_lab_sweep.py --log signals-log-backtest.json --min-n 50 --split 2021-01-01
#   発見=2006〜2020（決済済11,754件）／ホールドアウト=2021〜2026-06（決済済4,468件・探索に未使用）。
#   in-sample FDR通過26本 → ホールドアウト合格11本（15本は直近5年で有意性消失＝過学習を検出）。
#   tracker.json は GitHub 側で routine が更新するため、結果をここに固定し cmd_update が冪等に適用する。
#   annotate: 既存仮説への注記（pass=True なら昇格N基準 80→30）。register: 新規に前向き登録する合格仮説。
#   ※ index_long_live と dir=long 系は日足バックテスト由来の証拠（時間足は未検証）である点に留意。
HOLDOUT_2026_07_02 = {
    "annotate": {
        "metal_long_1d":   {"pass": True,  "holdout": {"k": 228, "n": 416,  "pct": 54.8, "avgR": 0.345,  "rci_lo": 0.226,  "rci_hi": 0.463}},
        "btc_long_1d":     {"pass": True,  "holdout": {"k": 128, "n": 272,  "pct": 47.1, "avgR": 0.164,  "rci_lo": 0.016,  "rci_hi": 0.313}},
        # index_revL_1d: 2026-07-03 クラスタ補正SEで再検定→FDR段階で脱落＝pass取消（旧CIは独立扱いの過小SE）
        "index_revL_1d":   {"pass": False, "holdout": {"k": 151, "n": 312,  "pct": 48.4, "avgR": 0.142,  "rci_lo": 0.011,  "rci_hi": 0.274}},
        "other_fx_1d":     {"pass": True,  "holdout": {"k": 390, "n": 1041, "pct": 37.5, "avgR": -0.113, "rci_lo": -0.183, "rci_hi": -0.043}},
        "index_long_1d":   {"pass": False, "holdout": {"k": 457, "n": 1028, "pct": 44.5, "avgR": 0.05,   "rci_lo": -0.022, "rci_hi": 0.122}},
        "index_long_live": {"pass": False, "holdout": {"k": 457, "n": 1028, "pct": 44.5, "avgR": 0.05,   "rci_lo": -0.022, "rci_hi": 0.122}},
        # short_1d / dntrend_1d / rsi_oversold_edge は 2020年以前だけの発見スイープでは FDR を通らず＝注記なし（N≥80のまま）
    },
    "register": [
        {"id": "btc_all_1d", "label": "BTC全方向(日足)", "filter": {"group": "btc"}, "kind": "edge", "registered_at": "2026-07-02",
         "holdout_pass": True, "holdout": {"k": 166, "n": 363, "pct": 45.7, "avgR": 0.137, "rci_lo": 0.008, "rci_hi": 0.266}},
        {"id": "metal_all_1d", "label": "メタル全方向(日足)", "filter": {"group": "metal"}, "kind": "edge", "registered_at": "2026-07-02",
         "holdout_pass": True, "holdout": {"k": 290, "n": 591, "pct": 49.1, "avgR": 0.201, "rci_lo": 0.102, "rci_hi": 0.301}},
        {"id": "other_fx_revL", "label": "other_fx×逆張り買い(回避)", "filter": {"group": "other_fx", "reversal_long": True}, "kind": "gate", "registered_at": "2026-07-02",
         "holdout_pass": True, "holdout": {"k": 148, "n": 427, "pct": 34.7, "avgR": -0.183, "rci_lo": -0.29, "rci_hi": -0.077}},
        {"id": "other_fx_long", "label": "other_fx×ロング(回避)", "filter": {"group": "other_fx", "direction": "long"}, "kind": "gate", "registered_at": "2026-07-02",
         "holdout_pass": True, "holdout": {"k": 293, "n": 796, "pct": 36.8, "avgR": -0.126, "rci_lo": -0.206, "rci_hi": -0.046}},
        # ↓3本: 2026-07-03 クラスタ補正SEで holdout 不合格に転落＝holdout_pass=False（登録は維持・N=80の通常仮説として前向き蓄積）
        {"id": "unblocked_long", "label": "runway非阻害×ロング", "filter": {"blocked": False, "direction": "long"}, "kind": "edge", "registered_at": "2026-07-02",
         "holdout_pass": False, "holdout": {"k": 1150, "n": 2611, "pct": 44.0, "avgR": 0.053, "rci_lo": 0.007, "rci_hi": 0.099}},
        {"id": "long_all", "label": "ロング全般(全足)", "filter": {"direction": "long"}, "kind": "edge", "registered_at": "2026-07-02",
         "holdout_pass": False, "holdout": {"k": 1467, "n": 3324, "pct": 44.1, "avgR": 0.056, "rci_lo": 0.015, "rci_hi": 0.096}},
        {"id": "long_1d", "label": "ロング全般(日足)", "filter": {"tf": "1d", "direction": "long"}, "kind": "edge", "registered_at": "2026-07-02",
         "holdout_pass": False, "holdout": {"k": 1467, "n": 3324, "pct": 44.1, "avgR": 0.056, "rci_lo": 0.015, "rci_hi": 0.096}},
    ],
}

# 2026-07-03 方法論監査（クラスタ補正SE）による再スイープ＝FDR通過26→20・holdout合格11→7。
# 不合格に転じた4仮説の「N=30緩和」を剥奪し N=80 に戻す（オーナー決定 2026-07-03・冪等）。
# 旧合格は独立扱いの過小SEによる見せかけ＝剥奪はエッジに不利方向の保守化なので事前登録の精神に反しない。
HOLDOUT_REVOKE_2026_07_03 = ("index_revL_1d", "unblocked_long", "long_all", "long_1d")

# 🆕 2026-07-27 Q35（全数探索の新規3件）＋ Q44（BTC×1h回避）の**実登録**（確定後は変更しない）。
#   ⚠️ 発端＝**登録漏れの実バグ**。7/27 に Q35 の3件を SEED に足したが、SEED は
#   「トラッカー未作成時のシード」であり `load_tracker()` は既存 JSON を返す＝**一度も登録されなかった**
#   （同日のリモート tracker 51件に3件とも不在を実測）。SESSION_HANDOFF / DOCTRINE §5 は
#   「7/27から観測開始」と書いていたが**実体が無かった**。ここに移して初めて有効になる。
#   registered_at は当初宣言と同じ 2026-07-27＝**同日中の修正なので遡及は発生しない**。
#   Q35 の3件は 20年BT の holdout 生存（BT合格は前向き入りの資格でしかない＝DOCTRINE §0-2）。
#   Q44 は hypothesis_queue.md Q44 で SHA256 凍結済み（非盲検・13通りの分母を登録文に明記）。
REGISTER_2026_07_27 = {"register": [
    {"id": "bb_lower_1d_gate", "label": "BB下限タッチ(日足・回避)",
     "filter": {"tf": "1d", "signal": "bb_lower_touch"},
     "kind": "gate", "registered_at": "2026-07-27"},   # Q35 train-0.131→holdout-0.121 (N1772→765)
    {"id": "jpyfx_rsimid_gate", "label": "JPYクロス×RSI中立帯(回避)",
     "filter": {"group": "jpy_fx", "rsi_band": "mid"},
     "kind": "gate", "registered_at": "2026-07-27"},   # Q35 train-0.191→holdout-0.111 (N474→930)
    {"id": "long_up_above_edge", "label": "ロング×上昇トレンド×MA両線の上",
     "filter": {"direction": "long", "trend": "上昇", "ma_pos": "above_both"},
     "kind": "edge", "registered_at": "2026-07-27"},   # Q35 train+0.110→holdout+0.073 (N1606→4396)
    {"id": "btc_1h_gate", "label": "BTC×1時間足(回避)", "filter": {"group": "btc", "tf": "1h"},
     "kind": "gate", "registered_at": "2026-07-27"},   # Q44 遡及 N91 31.9% グロス-0.2564 CI[-0.452,-0.060]
]}

# 🆕 2026-08-11 Q24（注目度エッジ・news次元）の**実登録**（オーナー決定 2026-08-11・確定後は変更しない）。
#   経緯: 7/31 の着手前チェックで第1段「BT全量探索」が**実行不能**と確定（BTログ2本とも `news_count`
#   保有 0.0%＝発火時にしか記録されず遡及復元不可）。第2段の時間分割もライブ73日分しかなく、
#   それは Q21 H-V2 の**発見窓そのもの**＝覗き見。⇒ 残る唯一の道が前向き tracker 登録。
#   オーナー判断（2026-08-11）＝**変種9本ではなく主張1本**（3バンド×{単独/×long/×short}を全部登録すると
#   分母9でFDRが重くなり、6.48件/日では到達しない）。分母＝**1本**に固定する。
#   ⚠️⚠️ **検出力の開示（登録前に実測・`research/_q24_power.py`）**:
#      news=0 は決済済 499件/77日＝**6.48件/日**、**σ=1.165R**。
#      トラッカー標準の N=80 では **MDE=0.365R**（素朴・日クラスタ補正前）。
#      ところが本仮説の出どころ Q21 H-V2 の効果量は **−0.20R** ＝
#      **最初のチェックポイント(N=80)は、期待される規模の効果を構造的に確認できない。**
#      N=160→MDE 0.258R（25日）／N=240→MDE 0.211R（37日）でようやく境界。
#      ⇒ **N=80 で非有意でも「効果なし」と読まない**（棄却の根拠にしない）。実質的な判断は N≥240 以降。
#      この開示を凍結側に残すのが登録の条件（Q28/Q29/Q31 は検出力不足を"実行後"に発見して失った）。
REGISTER_2026_08_11 = {"register": [
    {"id": "news_zero_edge", "label": "注目度ゼロ(news=0)", "filter": {"news": "0"},
     "kind": "edge", "registered_at": "2026-08-11"},   # Q24 主張1本・σ=1.165R・6.48件/日・N80のMDE=0.365R
]}

# 🆕 2026-09-26 環境の相性ラボ（regime_lab.py）の候補3つを前向きに追う（**オーナー指示 2026-09-26**
#   「3つともトラッカーに登録して前向きに追跡して」・確定後は変更しない）。
#   出どころ: regime_lab.py（事前登録 2026-09-25・日足2006〜・18銘柄・いまの方式のコスト後R）。
#     主の14比較で基準（ボンフェローニ＋差0.10R以上＋前後半で同じ向き）を満たしたものは0。以下は「候補」。
#     ① 順張り×ADX: 弱(<20) +0.040R（n6166）／強(≥25) −0.037R（n5042）。差 −0.077R p=0.0066・前後半とも同じ向き・
#        差が0.10R未満で基準外。4時間足（直近2年）では再現せず（−0.006R）。実シグナル（5/20〜）は同じ向き（−0.051R）。
#        ⇒ 教科書（ADXが強いほど順張り）と逆向きの候補。「弱」を edge、「強」を gate として**対で**登録する。
#     ② 逆張り×VIX: 高(≥25) +0.052R（n1246）／低(<15) −0.077R（n1215）。差 +0.129R p=0.22（基準外）。
#        4時間足では同じ向きで大きい（高 +0.151R n294）。文献（Nagel 2012: 短期の逆張りの取り分は VIX とともに増える）と同じ向き。
#        ⇒「高」を edge、「低」を gate として対で登録する。
#     ③ FX×逆張り買い×日足: −0.148R [−0.19, −0.11]（n2918）。前半 −0.181R・後半 −0.119R（どちらも0をまたがない）・
#        9通貨ペアすべてマイナス。ただし資産クラス別の「読むための表」から出たもので事前登録の比較ではない。
#        4時間足と実シグナル（大半が1h/4h）ではほぼ0＝日足に限った現象の可能性。⇒ tf=1d の gate として登録する。
#   ①② は「差」の主張だが、トラッカーは1本ずつ（平均Rの95%幅が0の上か下か）で判定する仕組みなので、
#     両端を edge / gate の対で登録し、**差は2行を並べて読む**（新しい種類の判定を足すと記事・メール・番人の
#     読み手が全部影響を受けるため、既存の意味のまま使う）。①② は全足、③ は日足（証拠の範囲に合わせる）。
#   ⚠️⚠️ **検出力の開示（登録前に実測・signals-log 5/20〜9/25 の決済済み・凍結ユニバース）**:
#     σ≈1.15R。トラッカー標準の N=80 では **MDE≈0.36R**（素朴・日クラスタ補正前）。
#     期待される効果は ±0.04〜0.15R ＝**最初のチェックポイント(N=80)では、どれも期待される規模の効果を構造的に確認できない**。
#       順張り×ADX弱 6.4件/日（+0.040R に要る N≈6,600＝約2.8年）／順張り×ADX強 8.3件/日（N≈7,600＝約2.5年）
#       逆張り×VIX高 **0件**（5/20以降 VIX≥25 が一度も無い＝VIX が上がるまで溜まらない）
#       逆張り×VIX低 1.2件/日（−0.077R に要る N≈1,800＝約4年）／FX×逆張り日足 0.22件/日（−0.148R に要る N≈480＝約6年）
#     ⇒ **N=80 で非有意でも「効果なし」と読まない**（Q24 と同じ扱い）。①② の実質の読みは「対の2行の差」。
#   ⚠️ 新しい条件キー（family / adx_band / vix_band / asset_class）はエンジンのメール照合
#      （generate_technical_alerts.GATE_PROBE_SUPPORTED_KEYS）に入っていない＝昇格しても配信には反映されない（人間が別途判断）。
REGISTER_2026_09_26 = {"register": [
    {"id": "rl_tf_adx_weak", "label": "順張り×ADX弱(20未満)", "filter": {"family": "tf", "adx_band": "weak"},
     "kind": "edge", "registered_at": "2026-09-26",
     "pair": "rl_tf_adx_strong"},   # 日足BT +0.040R n6166（強との差 −0.077R p=0.0066・基準外）
    {"id": "rl_tf_adx_strong", "label": "順張り×ADX強(25以上)(回避)", "filter": {"family": "tf", "adx_band": "strong"},
     "kind": "gate", "registered_at": "2026-09-26",
     "pair": "rl_tf_adx_weak"},     # 日足BT −0.037R n5042
    {"id": "rl_mr_vix_high", "label": "逆張り買い×VIX高(25以上)", "filter": {"family": "mr", "vix_band": "high"},
     "kind": "edge", "registered_at": "2026-09-26",
     "pair": "rl_mr_vix_low"},      # 日足BT +0.052R n1246（低との差 +0.129R p=0.22・基準外）
    {"id": "rl_mr_vix_low", "label": "逆張り買い×VIX低(15未満)(回避)", "filter": {"family": "mr", "vix_band": "low"},
     "kind": "gate", "registered_at": "2026-09-26",
     "pair": "rl_mr_vix_high"},     # 日足BT −0.077R n1215
    {"id": "rl_fx_mr_1d", "label": "FX×逆張り買い(日足)(回避)",
     "filter": {"asset_class": "fx", "family": "mr", "tf": "1d"},
     "kind": "gate", "registered_at": "2026-09-26"},   # 日足BT −0.148R [−0.19,−0.11] n2918・前後半とも負・9ペア全て負
]}

# 🆕 2026-09-26（2本目）出口の壁ラボ（exit_wall_lab.py）の付随の発見を前向きに追う（**オーナー指示 2026-09-26**
#   「4つとも登録して前向きに検証して」の②）。確定後は変更しない。
#   出どころ: 出口の壁ラボ（日足2006〜・順張り）で、利確までの道の途中（0.67〜1.33R）に壁がある取引は、どの出口でも
#     最も悪いマス（いまの方式 −0.098R〔〜2015・n773〕／−0.112R〔2016〜・n827〕／4時間足 −0.050R〔n1280〕）。
#   条件はエンジンが発火時に記録する sr_runway.blocked（直近20本の高値〔売りは安値〕が入値と利確1の間にある）を使う。
#   ⚠️ **ラボの「壁」とは定義が違う**（ラボ＝20/60本の高値・山・25/75/200本線・+2σ のいちばん近いもの・0.67〜1.33R）。
#      エンジンの blocked は「直近20本の高値」1本だけで、距離は0〜1.33R 全部＝実際に使える形に寄せた。全足で追う。
#   ⚠️ **実シグナル（6/3〜9/25・全足）では逆向き**: 順張り×blocked +0.058R（n732）／非blocked −0.021R（n1502）。
#      エンジンの注記（過去集計 blocked −0.337R vs clear +0.110R）とも向きが食い違う＝だからこそ前向きで白黒をつける。
#   ⚠️ 検出力: 6.4件/日・σ≈1.16R。N=80 の MDE≈0.36R。−0.10R を確かめるには N≈1,060（約5.5か月）。N80で非有意でも
#      「効果なし」と読まない。条件キーはすべて既存（family・blocked）＝ family はエンジンのメール照合に未対応（上と同じ）。
REGISTER_EXIT_2026_09_26 = {"register": [
    {"id": "rl_tf_blocked", "label": "順張り×利確の手前に壁(回避)", "filter": {"family": "tf", "blocked": True},
     "kind": "gate", "registered_at": "2026-09-26"},   # 出口の壁ラボ 日足 −0.098R/−0.112R（道の途中に壁）・実シグナルは +0.058R（逆向き）
]}

# 🆕 2026-09-26（3本目）シグナルの環境の統計（signal_env_profile.py）の「傾向あり」を前向きに追う
#   （**オーナー指示 2026-09-26「一と二両方進めてください」**の①）。確定後は変更しない。
#   出どころ: 実シグナル 4,785件（5/21〜9/25・全足）で、ファンダの見立て（朝夕のブリーフィング）とシグナルの向きが
#     **逆**のとき、同じ種類のシグナルの平均より勝率 +5.7 ポイント（幅 +0.0〜+11.5・700件・前半 +4.5／後半 +6.8）。
#     **同じ向き**は −0.2 ポイント（596件・差なし）。見立てが中立・記録なしは 3,489件（どちらにも入らない）。
#   ⚠️ **結果を見たあとの登録**＝51区分を調べて「傾向あり」になった唯一の区分。事前登録の厳しい基準
#      （ボンフェローニ）は満たしていない＝偶然の可能性が十分ある。直感（ファンダに沿うほうが勝つ）とも逆向き。
#   ⚠️ 読み方: トラッカーは平均Rの 95% の幅を 0 と比べる（絶対値）。今回の発見は「同じ種類の平均より上」（相対）なので、
#      実質の読みは**対の2行（逆向き−同じ向き）の差**（REGISTER_2026_09_26 の ADX 強弱と同じ）。
#   ⚠️ 検出力: 逆向き 約5.6件/日・σ≈1.16R。N=80 の MDE≈0.36R。見つかった規模（相対 +5.7 ポイント≈+0.13R）を確かめるには
#      N≈620（約4か月）が要る＝N80 で非有意でも「効果なし」と読まない。
REGISTER_ENVPROFILE_2026_09_26 = {"register": [
    {"id": "ep_fbias_mismatch", "label": "ファンダの見立てと逆向き", "filter": {"fbias": "mismatch"},
     "kind": "edge", "registered_at": "2026-09-26",
     "pair": "ep_fbias_aligned"},   # 実シグナル 勝率49%・超過 +5.7pt [+0.0,+11.5] n700
    {"id": "ep_fbias_aligned", "label": "ファンダの見立てと同じ向き(対照)", "filter": {"fbias": "aligned"},
     "kind": "gate", "registered_at": "2026-09-26",
     "pair": "ep_fbias_mismatch"},  # 実シグナル 勝率43%・超過 −0.2pt [−6.7,+6.4] n596（対の差を読むための相手）
]}

# 🆕 2026-09-26（4本目）**オーナー決定「成績を上げる」の①③**（拾い損ね防止・押し目買いに集中）。確定後は変更しない。
#   診断: 合図は「でたらめな入口」と差が無く（stop-lab の偽薬）、昇格0本＝7/22 を最後にメール0通。
#   一方、前向きで押し目買いの系統だけがプラス。
#   ① 「避けるはず（gate）」で登録した仮説のうち、前向きで**逆にはっきりプラス**だった2本を「勝ち筋（edge）」として
#      登録し直す。却下の判定に使ったデータを使わないよう fired_from で 2026-09-27 以降の発火だけを数える（真っさらな前向き）。
#      根拠（6/25〜9/26・却下の棚にあった値）: 下降中の逆張り買い +0.190R［+0.038,+0.342］n349／
#      環境ランク good +0.163R［+0.045,+0.281］n706。
#      ⚠️ 却下の棚には同じ系統（下降トレンド全体・下降×買い・good×買い・逆張り買い全体）もあるが、重なりが大きいので
#         代表の2本に絞る（多重比較を増やさない）。以後の自動の登録し直しは cmd_update の make_flip が行う。
#   ③ 押し目買いを4時間足・日足に絞る（1時間足は損切り幅の中央値0.31%＝手数料が重く、RSI売られすぎ買いでも
#      +0.088R［−0.12,+0.30］と弱い）。根拠（6/16〜9/26）: RSI売られすぎ買い 4h +0.247R［−0.033,+0.527］n116／
#      1d +0.750R［+0.29,+1.21］n20。逆張り買い×日足は登録済み（auto_reversal_long-True_tf-1d）なので足さない。
#   ⚠️ 押し目買いが良かったのは主に7〜8月（6月・9月はほぼ0）＝今年の相場頼みの可能性がある。だからこそ前向きで確かめる。
#   watch=True は「👀観察中（未確定）」として4時間足のメールで届く（generate_technical_alerts.load_watch_hypotheses）。
#   昇格すれば通常のメールへ、却下されれば自動で対象外になる。
#   watch は押し目買いの2本（RSI売られすぎ買い×4時間足・下降中の逆張り買い）だけ＝直近60日の4時間足で約2.1通/日。
#   環境ランク good にも付けると約4.7通/日（good だけで3.9通）＝多すぎるので付けない（前向きの検証は続ける）。
FOCUS_FROM = "2026-09-27"
REGISTER_FOCUS_2026_09_26 = {"register": [
    {"id": "auto_reversal_long-True_trend-下降__flip", "label": "下降トレンド中の逆張り買い（逆向きで再登録）",
     "kind": "edge", "filter": {"trend": "下降", "reversal_long": True, "fired_from": FOCUS_FROM},
     "registered_at": FOCUS_FROM, "flipped_from": "auto_reversal_long-True_trend-下降", "watch": True,
     "flip_evidence": {"n": 349, "avgR": 0.19, "rci_lo": 0.038, "rci_hi": 0.342, "window": "2026-06-25〜2026-09-26"}},
    {"id": "auto_tier-good__flip", "label": "環境ランク good（逆向きで再登録）",
     "kind": "edge", "filter": {"tier": "good", "fired_from": FOCUS_FROM},
     "registered_at": FOCUS_FROM, "flipped_from": "auto_tier-good",
     "flip_evidence": {"n": 706, "avgR": 0.163, "rci_lo": 0.045, "rci_hi": 0.281, "window": "2026-06-25〜2026-09-26"}},
    {"id": "rsi_oversold_4h", "label": "売られすぎ逆張り買い×4時間足", "kind": "edge",
     "filter": {"signal": "rsi_oversold_bounce", "tf": "4h"}, "registered_at": FOCUS_FROM, "watch": True,
     "watch_evidence": {"n": 116, "avgR": 0.247, "rci_lo": -0.033, "rci_hi": 0.527, "window": "2026-06-16〜2026-09-26"}},
    {"id": "rsi_oversold_1d", "label": "売られすぎ逆張り買い×日足", "kind": "edge",
     "filter": {"signal": "rsi_oversold_bounce", "tf": "1d"}, "registered_at": FOCUS_FROM},
    {"id": "revL_4h", "label": "逆張り買い×4時間足", "kind": "edge",
     "filter": {"reversal_long": True, "tf": "4h"}, "registered_at": FOCUS_FROM},
]}

# 🆕 2026-09-27 通貨の強弱とシグナルの向き（**オーナー了承 2026-09-27「1で進めてください」**）。確定後は変更しない。
#   出どころ: FXの実用書100冊（2019-10〜2026-08）の下調べ（research/fx-books・非公開）で、7冊が「強い通貨を買い、
#     弱い通貨を売る」を勧めているのに正式な検定が無い。エンジンは FX のシグナルごとに fx_alignment を記録している
#     （2026-09-27 時点：一致 804件・逆 808件・中立 787件）。memory/03_initiatives の CS-5 検証（5月予定）は未完了のまま。
#   ⚠️ **開示＝結果を見る前の登録ではない**: 公開ページ track-record の「CS-5」表に、一致（順張り）・中立・逆（逆張り）別の
#      勝率がすでに出ている（境目は 0.05 で数え直した別物）。この登録を書いたセッションは数字を見ていないが、人の目には
#      触れている。だから **fired_from で登録の翌日以降の発火だけ**を数える（過去のぶんは判定に使わない＝真っさらな前向き）。
#   ⚠️ 読み方: トラッカーは平均Rの 95% の幅を 0 と比べる（絶対値）。本の主張は「一致のほうが逆より良い」（相対）なので、
#      実質の読みは**対の2行（同じ向き−逆向き）の差**（REGISTER_ENVPROFILE_2026_09_26 の fbias と同じ）。
#   ⚠️ 検出力: 一致・逆それぞれ 約7件/日（8月の件数だけ）・σ≈1.16R。N=80（約2週間）の MDE≈0.36R。
#      0.13R ほどの差を確かめるには各 N≈620（約3か月）が要る＝N80 で非有意でも「効果なし」と読まない。
#   条件キー cs_align は signal_lab_verify.cs_align_of（fx_alignment.aligned をそのまま読む・境目 0.2）。
#   エンジンのメール照合には未対応＝メールは変わらない。
CS_FROM = "2026-09-28"
REGISTER_FXBOOKS_2026_09_27 = {"register": [
    {"id": "cs_aligned", "label": "通貨の強弱と同じ向き", "kind": "edge",
     "filter": {"cs_align": "aligned", "fired_from": CS_FROM}, "registered_at": CS_FROM,
     "pair": "cs_against"},
    {"id": "cs_against", "label": "通貨の強弱と逆向き(対照)", "kind": "gate",
     "filter": {"cs_align": "against", "fired_from": CS_FROM}, "registered_at": CS_FROM,
     "pair": "cs_aligned"},
]}

# 🆕 2026-07-27 tf スコープ補正（**オーナー決定 2026-07-27**「1d と 1h を分離する」・冪等）。
#   btc_all_1d は id も label も「日足」を名乗り、証拠も 20年**日足**BT（signals-log-backtest.json）
#   なのに filter に tf が無く、ライブでは 1h/4h の発火まで前向きNに算入していた＝**レーンの混在**。
#   Q44 で BTC×1h を回避ゲートとして別登録するにあたり、filter を id/label/証拠と一致させる。
#   ⚠️ **開示**: この不整合に気づいたのは 1h のライブを見た後＝**結果を見てからの変更**である。
#   ただし変更理由は出目ではなく「id/label/証拠と filter を一致させる」であり、しかも
#   **エッジ側に不利な方向（母集団を絞る＝Nが減る）**なので事前登録の精神には反しない（7/03 剥奪と同型）。
#   ⚠️ **同型の不整合が metal_all_1d / other_fx_revL / other_fx_long にも残っている**
#   （id/labelが日足や特定条件を名乗るのに filter に tf 無し）。今回の対象外＝オーナー判断が
#   BTC についてのみ出ているため。**棚卸しは別途**（SESSION_HANDOFF の宿題に記載）。
TF_SCOPE_FIX_2026_07_27 = {"btc_all_1d": "1d"}

# 🆕 2026-07-19 コンフルエンス（2指標同時発火）発見スイープの確定結果（オーナー依頼・確定後は変更しない）。
#   実行: python signal_lab_sweep.py --log signals-log-backtest.json --min-n 50 --split 2021-01-01
#   ペア次元 signals_all（train内共起 support≥40）。tracker.json はGitHub側でroutine更新のため冪等適用。
#   ⚠️ 1dバックテスト由来の証拠で全足ライブを前向き追跡する点は index_long_live 等と同じ留意。
#   結果: ペア14本中 train-FDR通過3本（ITT/ITT+netでも上位2本は頑健）→ 3本とも holdout(2021+)で
#   有意性消失＝holdout_pass=False で登録（2026-07-19昇格ルールにより live CI のみでの昇格は不可＝
#   前向き蓄積と定点観測のみ。ライブ現在値も high_break+rsi_overbought は R-0.26/n44 と逆向き）。
#   なお直感に反し「ダブル売られすぎ」bb_lower_touch+rsi_oversold_bounce は train R-0.153（q=0.15・FDR落ち）。
COMBO_2026_07_19 = {"register": [
    {"id": "combo_hb_rsiob", "label": "コンボ 高値ブレイク×RSI買われすぎ", "kind": "edge",
     "filter": {"signals_all": ["high_break", "rsi_overbought"]}, "registered_at": "2026-07-19",
     "holdout_pass": False,
     "holdout": {"k": 107, "n": 233, "pct": 45.9, "avgR": 0.112, "rci_lo": -0.05, "rci_hi": 0.27}},
    {"id": "combo_bbub_rsiob", "label": "コンボ +2σ突破×RSI買われすぎ", "kind": "edge",
     "filter": {"signals_all": ["bb_upper_break", "rsi_overbought"]}, "registered_at": "2026-07-19",
     "holdout_pass": False,
     "holdout": {"k": 66, "n": 141, "pct": 46.8, "avgR": 0.139, "rci_lo": -0.07, "rci_hi": 0.35}},
    {"id": "combo_db_hb", "label": "コンボ ダブルボトム×高値ブレイク", "kind": "edge",
     "filter": {"signals_all": ["double_bottom", "high_break"]}, "registered_at": "2026-07-19",
     "holdout_pass": False,
     "holdout": {"k": 14, "n": 31, "pct": 45.2, "avgR": 0.097, "rci_lo": -0.34, "rci_hi": 0.53}},
]}

# 🆕 2026-07-20 指標ステート組み合わせ発見スイープの確定結果（オーナー依頼「指標の組み合わせ研究」・確定後は変更しない）。
#   実行: python signal_lab_sweep.py --log signals-log-backtest.json --split 2021-01-01
#   新filterキー rsi_band/ma_pos（verify.py 2026-07-20拡張・数式ロック）。1dバックテスト由来の留意は COMBO と同じ。
#   結果: 新ステート族から holdout(2021+)合格4本（ma=above_both単体は above_both×long の上位集合のため登録は3本に絞る）＋
#   「RSI中立での逆張り」2本は train-FDR有意赤字→holdout方向維持だがCI 0跨ぎ＝holdout_pass=False の gate 定点観測。
#   ⚠️ ライブ直近窓(5/20-7/20)では過熱系合格2本（rsi=ob×上昇・above_both×long）が逆向き＝metal_longと同じ
#   「20年は本物・今は機能不全」パターンの可能性＝前向きトラッカーが最終法廷（昇格は2CP連続ルール）。
STATE_2026_07_20 = {"register": [
    {"id": "state_macdg_below", "label": "ステート MACDゴールデン×両MA下（底値圏転換）", "kind": "edge",
     "filter": {"signal": "macd_golden", "ma_pos": "below_both"}, "registered_at": "2026-07-20",
     "holdout_pass": True,
     "holdout": {"k": 125, "n": 254, "pct": 49.2, "avgR": 0.167, "rci_lo": 0.01, "rci_hi": 0.323}},
    {"id": "state_rsiob_uptrend", "label": "ステート RSI≥70×上昇トレンド（強さは続く）", "kind": "edge",
     "filter": {"rsi_band": "ob", "trend": "上昇"}, "registered_at": "2026-07-20",
     "holdout_pass": True,
     "holdout": {"k": 189, "n": 405, "pct": 46.7, "avgR": 0.151, "rci_lo": 0.017, "rci_hi": 0.286}},
    {"id": "state_maup_long", "label": "ステート 上昇配置（>MA25&75）×ロング", "kind": "edge",
     "filter": {"ma_pos": "above_both", "direction": "long"}, "registered_at": "2026-07-20",
     "holdout_pass": True,
     "holdout": {"k": 791, "n": 1747, "pct": 45.3, "avgR": 0.092, "rci_lo": 0.028, "rci_hi": 0.157}},
    {"id": "state_bblt_rsimid", "label": "ステート BB下限タッチ×RSI中立（弱い逆張り＝回避）", "kind": "gate",
     "filter": {"signal": "bb_lower_touch", "rsi_band": "mid"}, "registered_at": "2026-07-20",
     "holdout_pass": False,
     "holdout": {"k": 66, "n": 181, "pct": 36.5, "avgR": -0.134, "rci_lo": -0.308, "rci_hi": 0.039}},
    {"id": "state_sb_rsimid", "label": "ステート サポート反発×RSI中立（弱い逆張り＝回避）", "kind": "gate",
     "filter": {"signal": "support_bounce", "rsi_band": "mid"}, "registered_at": "2026-07-20",
     "holdout_pass": False,
     "holdout": {"k": 81, "n": 215, "pct": 37.7, "avgR": -0.096, "rci_lo": -0.265, "rci_hi": 0.072}},
]}


def _filter_key(f):
    """filter dict の同一性キー。🆕 2026-07-19: signals_all のリスト値でも壊れないよう JSON 化。"""
    return json.dumps(f, sort_keys=True, ensure_ascii=False)


def apply_holdout_bootstrap(t):
    """HOLDOUT_2026_07_02 / COMBO_2026_07_19 / STATE_2026_07_20 / REGISTER_2026_07_27 / 08_11 / 09_26 を tracker に
    冪等適用（注記は未設定の仮説のみ・登録は filter 非重複のみ）＋ TF_SCOPE_FIX の適用。"""
    changed = 0
    for h in t["hypotheses"]:
        ann = HOLDOUT_2026_07_02["annotate"].get(h.get("id"))
        if ann and "holdout_pass" not in h:
            h["holdout_pass"], h["holdout"] = ann["pass"], ann["holdout"]
            changed += 1
    # 2026-07-27 tf スコープ補正は**登録の重複判定より前**に適用する
    # （btc_all_1d が {group:btc} のままだと、後続の登録側と filter キーが噛み合わなくなるため）
    for h in t["hypotheses"]:
        tf = TF_SCOPE_FIX_2026_07_27.get(h.get("id"))
        if tf and (h.get("filter") or {}).get("tf") != tf:
            h["filter"]["tf"] = tf
            h["scope_note"] = ("2026-07-27 tfスコープ補正: id/label/証拠(20年日足BT)に合わせ tf=1d に限定。"
                               "1h は Q44 btc_1h_gate で別登録（オーナー決定）")
            changed += 1
    existing = {_filter_key(h["filter"]) for h in t["hypotheses"]}
    # 🆕 2026-07-27: **id でも重複判定する**。filter だけで見ていると、TF_SCOPE_FIX で
    #    btc_all_1d の filter が {group:btc}→{group:btc,tf:1d} に変わった瞬間に旧キー {group:btc} が空き、
    #    HOLDOUT_2026_07_02 の btc_all_1d が「未登録」と誤認されて**毎回 重複登録され続ける**
    #    （その重複にまた scope fix が当たって filter が変わり、また旧キーが空く＝無限振動）。
    #    dry-run で実際に発生（2回目以降の changed が 0 にならない）。id 重複でも弾けば止まる。
    existing_ids = {h.get("id") for h in t["hypotheses"]}
    for s in (HOLDOUT_2026_07_02["register"] + COMBO_2026_07_19["register"]
              + STATE_2026_07_20["register"] + REGISTER_2026_07_27["register"]
              + REGISTER_2026_08_11["register"] + REGISTER_2026_09_26["register"]
              + REGISTER_EXIT_2026_09_26["register"] + REGISTER_ENVPROFILE_2026_09_26["register"]
              + REGISTER_FOCUS_2026_09_26["register"] + REGISTER_FXBOOKS_2026_09_27["register"]):
        if _filter_key(s["filter"]) in existing or s["id"] in existing_ids:
            continue
        t["hypotheses"].append(json.loads(json.dumps(s)))  # deep copy
        existing.add(_filter_key(s["filter"]))
        existing_ids.add(s["id"])
        changed += 1
    # 2026-07-03 剥奪の冪等適用（GitHub側 tracker.json には旧 pass=True が既に書かれているため）
    for h in t["hypotheses"]:
        if h.get("id") in HOLDOUT_REVOKE_2026_07_03 and h.get("holdout_pass"):
            h["holdout_pass"] = False
            h["holdout_note"] = "2026-07-03 クラスタ補正SEで再検定→不合格＝N30緩和を剥奪（N80に復帰）"
            changed += 1
    return changed


def fired_date(d):
    return (d.get("fired_at") or "")[:10]


def stats(data, f, since=None):
    rows = [d for d in data if closed(d) and match(d, f) and (since is None or fired_date(d) >= since)]
    n = len(rows)
    k = sum(1 for d in rows if win(d))
    lo, hi = wilson(k, n)
    pct = (100 * k / n) if n else 0.0
    # 2026-07-03: R の SE を日付クラスタ補正に変更（同日発火の相関＝実効N過大を是正。
    # CR0×G/(G-1)・決定論。各日1件なら従来の sd/√n に一致）
    groups = {}
    for d in rows:
        r = r_of(d)
        if r is not None:
            groups.setdefault(fired_date(d), []).append(r)
    Rs = [x for g in groups.values() for x in g]
    nR, G = len(Rs), len(groups)
    meanR = sum(Rs) / nR if nR else 0.0
    if G >= 2:
        seR = (sum((sum(g) - len(g) * meanR) ** 2 for g in groups.values()) * G / (G - 1)) ** 0.5 / nR
    else:
        seR = 0.0
    return {"k": k, "n": n, "pct": round(pct, 1), "ci_lo": round(lo, 1), "ci_hi": round(hi, 1),
            "avgR": round(meanR, 3), "rci_lo": round(meanR - 1.96 * seR, 3), "rci_hi": round(meanR + 1.96 * seR, 3)}


def judge(kind, fwd, min_n=PROMOTE_MIN_N):
    """方向対応の昇格判定（期待値ベース：前向き平均R の95%CIが0を跨がないか）。"""
    if fwd["n"] < min_n:
        return "tracking"
    if kind == "edge":
        if fwd["rci_lo"] > 0:   # 期待値プラスが有意＝本物のエッジ確認
            return "promoted"
        if fwd["rci_hi"] < 0:
            return "rejected"
    else:  # gate（回避）
        if fwd["rci_hi"] < 0:   # 期待値マイナスが有意＝回避確定
            return "promoted"
        if fwd["rci_lo"] > 0:
            return "rejected"
    return "tracking"


# 🆕 2026-09-26 ② 物差し（**オーナー決定**「成績を上げる」の②）。
#   judge は「平均Rが0より上か」しか見ない。ところが相場全体が上げた時期は、買いならどこで入っても平均Rが
#   プラスになる＝**相場の上げを合図の実力と見誤る**（stop-lab の偽薬＝でたらめな入口と本物の差がほぼ0）。
#   そこで「同じ時期・同じ向き（・同じ時間足）のシグナル全体」の平均Rを並べ、その差（excess）を毎回記録する。
#   新しく昇格するときは、この差が edge ならプラス・gate ならマイナスであることも条件にする（既存の昇格は無い＝不遡及）。
#   ⚠️ 仮説は比べる相手の一部なので、差の幅（誤差）はここでは出さない＝差の向きだけを条件にする軽い歯止め。
#   ⚠️ 比べる相手に銘柄の群は入れない（群そのものの上げ＝たとえば金の上昇も差に残る）。
BASELINE_KEYS = ("tf", "fired_from", "fired_before")


def baseline_filter(f, rows=()):
    """比べる相手の条件＝時間足・期間はそのまま、向きは 指定→逆張り買いは買い→当てはまった行の95%以上が片方ならその向き。"""
    b = {k: f[k] for k in BASELINE_KEYS if k in f}
    d = f.get("direction")
    if not d and f.get("reversal_long"):
        d = "long"
    rows = list(rows)
    if not d and rows:
        n_long = sum(1 for r in rows if "ロング" in (r.get("direction") or ""))
        n_short = sum(1 for r in rows if "ショート" in (r.get("direction") or ""))
        if n_long >= 0.95 * len(rows):
            d = "long"
        elif n_short >= 0.95 * len(rows):
            d = "short"
    if d in ("long", "short"):
        b["direction"] = d
    return b


def baseline_excess(data, h, fwd):
    """同じ時期・同じ向きの全体の平均Rと、仮説の前向き平均Rとの差。"""
    since = h["registered_at"]
    rows = [d for d in data if closed(d) and match(d, h["filter"]) and fired_date(d) >= since]
    bf = baseline_filter(h["filter"], rows)
    base = stats(data, bf, since=since)
    return {"filter": bf, "n": base["n"], "avgR": base["avgR"],
            "excess": round(fwd["avgR"] - base["avgR"], 3) if fwd["n"] and base["n"] else None}


def beats_baseline(kind, base):
    """新しい昇格の追加条件：edge は差がプラス、gate は差がマイナス（差が計算できないときは不合格＝保守側）。"""
    ex = (base or {}).get("excess")
    if ex is None:
        return False
    return ex > 0 if kind == "edge" else ex < 0


# 🆕 2026-09-26 ① 拾い損ね防止（**オーナー決定**「成績を上げる」の①）。
#   「避けるはず（gate）」で登録した仮説が前向きで逆にはっきりプラス（CI下限>0）だと judge は rejected を返すが、
#   それは「勝ち筋が見つかった」という意味でもある。2026-09-26 まで、それを勝ち筋として登録し直す仕組みが無く、
#   前向きで最も成績の良い仮説が「却下」の棚に眠っていた（下降中の逆張り買い +0.19R・環境ランク good +0.16R）。
#   → 却下が決まった瞬間に、同じ条件の逆向きの仮説を登録する。**却下の判定に使ったデータは使わない**
#     （fired_from＝翌日以降の発火だけ・registered_at も翌日）。edge が逆にはっきりマイナスなら回避(gate)として登録する。
def _next_day(today):
    return (datetime.date.fromisoformat(today) + datetime.timedelta(days=1)).isoformat()


def make_flip(h, fwd, today):
    start = _next_day(today)
    to_edge = h["kind"] == "gate"
    label = h["label"].replace("(回避)", "").replace("（回避）", "").strip()
    label = label + ("（逆向きで再登録）" if to_edge else "(回避)（逆向きで再登録）")
    f = {k: v for k, v in h["filter"].items() if k not in ("fired_from", "fired_before")}
    f["fired_from"] = start
    return {"id": h["id"] + "__flip", "label": label, "kind": "edge" if to_edge else "gate",
            "filter": f, "registered_at": start, "flipped_from": h["id"],
            "flip_evidence": {"n": fwd["n"], "avgR": fwd["avgR"], "rci_lo": fwd["rci_lo"], "rci_hi": fwd["rci_hi"],
                              "window": f"{h['registered_at']}〜{today}"}}


# 🆕 2026-10-07 見込みなしで止める（**オーナー決定**「検証中リストは増えすぎても見づらくなるので、見込みがないと思ったら
#   検証済みリストに移動させてください」）。事前登録＝PILLAR_PREREG.md「見込みなしで止める決まり」。
#   ① 効きが小さすぎる：前向き N≥300 なのに、平均R の95%の幅の「良い側の端」でも 0.10R に届かない
#      （edge＝上の端 < +0.10R／gate＝下の端 > −0.10R）。0.10R はこれまでの比較の「意味のある差」の基準（上の Q 系と同じ）。
#   ② 時間がかかりすぎる：登録から60日以上たち、いまの速さでは最初の判定（min_n）まで2年（730日）より長くかかる。
#   status="retired"（反証と同じく戻さない・逆向きの登録もしない）。止めるだけで昇格には使わない＝偶然の昇格は増えない。
#   昇格の連続の途中（promote_strikes≥1）と、対で登録したもの（pair＝比べる相手つき）は止めない。
RETIRE_MIN_N = 300
RETIRE_EFFECT_R = 0.10
RETIRE_MIN_DAYS = 60
RETIRE_MAX_DAYS = 730
RETIRE_WORDS = {"small": "効きが小さすぎる（件数が十分なのに、良い側の端でも 0.10R に届かない）",
                "slow": "時間がかかりすぎる（いまの速さでは最初の判定まで2年を超える）",
                # 🆕 2026-11-17 毎日の入れ替え（research_rotation.py・オーナー決定「成績の悪いものは一つ消す」）
                "culled": "毎日の入れ替えで外れた（研究中の中で、成績がいちばん悪かった）",
                # 🆕 2026-12-15 週1回の番付の見直し（下の WEEKLY_*・オーナー決定「成績の悪いエッジはどんどん検証済みに」）
                "weekly": "週1回の番付の見直しで外した（前向き30回以上で、1回あたりの損益か同じ時期の全体との差が期待と逆の向き）",
                # 🆕 2026-12-18 シグナル研究の幕引き（オーナー「外して止める」・PILLAR_PREREG.md「SW2」）
                "winddown": "シグナル研究の幕引き（SW2）で終えた（銘柄ごと・損切りと利確の段階・重要な指標・朝の時間帯まで細かく分けても、確かめの期間の1か月平均がプラスの区画が残らなかったか、プラスの区画は自動売買の前向き SW2F へ移した）"}

# 🆕 2026-12-18 シグナル研究の幕引き（オーナー「シグナルトレードは研究を終わらせる」→「外して止める」）。
#   SW2（signal_wind_down2.py・点検の指紋 ebe90c1f4e69）で行き先が決まった仮説だけを外す＝終えるのは
#   ①全区画の行き先が決まったエッジ5本（プラスの区画は SW2F の前向きへ移した）②入らない条件（gate）13本（昇格の1本を含む）。
#   「待つ」区画が残るエッジ7本は外さない（2027-03-31 に SW2 の決まりで決め直す）。止めるだけで昇格には使わない。
WIND_DOWN_DATE = "2026-12-18"
WIND_DOWN_IDS = (
    "rl_tf_blocked__flip", "auto_group-metal_reversal_long-True__flip", "btc_1h_gate__flip",
    "auto_group-btc_reversal_long-True__flip", "auto_direction-long_group-btc__flip",
    "other_fx_1d", "short_1d", "dntrend_1d", "auto_direction-long_group-other_fx", "other_fx_revL",
    "state_bblt_rsimid", "bb_lower_1d_gate", "jpyfx_rsimid_gate", "auto_rsi_band-ob_trend-下降",
    "rl_tf_adx_strong", "rl_mr_vix_low", "rl_fx_mr_1d", "cs_against",
)
WIND_DOWN_KEEP = (   # 待つ＝外さない（テストが「外す」と重ならないことを見る）
    "rsi_oversold_edge", "auto_reversal_long-True_trend-上昇", "auto_rsi_band-os_trend-上昇",
    "rl_mr_vix_high", "rsi_oversold_1d", "btc_long_1d", "btc_all_1d",
)


def wind_down(t, today=WIND_DOWN_DATE):
    """WIND_DOWN_IDS のうち研究中（tracking・promoted）のものを retired（winddown）にする。何度動かしてもよい。
    戻り値＝今回外した id のリスト。見つからない id は外さずに印字だけする（黙って数を減らさない）。"""
    by = {h.get("id"): h for h in t["hypotheses"]}
    done = []
    for i in WIND_DOWN_IDS:
        h = by.get(i)
        if h is None:
            print(f"⚠️ 幕引き: {i} が tracker に無い")
            continue
        if h.get("status") in ("tracking", "promoted", "pending"):
            h["status"], h["retired_at"], h["retire_reason"] = "retired", today, "winddown"
            done.append(i)
    return done


def futility(h, fwd, today):
    """見込みなしなら理由のキー（small／slow）、そうでなければ None。"""
    if h.get("promote_strikes") or h.get("pair"):
        return None
    n = fwd.get("n") or 0
    if n >= min_n_of(h) and ((h.get("kind") == "edge" and fwd["rci_lo"] > 0) or (h.get("kind") == "gate" and fwd["rci_hi"] < 0)):
        return None                       # 判定できる件数で、期待した向きにはっきり出ている＝昇格の判定に任せる（小さくても止めない）
    if n >= RETIRE_MIN_N:
        if h.get("kind") == "edge" and fwd["rci_hi"] < RETIRE_EFFECT_R:
            return "small"
        if h.get("kind") == "gate" and fwd["rci_lo"] > -RETIRE_EFFECT_R:
            return "small"
    days = (datetime.date.fromisoformat(today) - datetime.date.fromisoformat(h["registered_at"][:10])).days
    mn = min_n_of(h)
    if days >= RETIRE_MIN_DAYS and n < mn and (n == 0 or (mn - n) * days / n > RETIRE_MAX_DAYS):
        return "slow"
    return None


# 🆕 2026-12-15 週1回の番付の見直し（**オーナー決定**「エッジ番付も更新していってください。成績の悪いエッジはどんどん
#   検証済みにして外していってください。週に一回更新していってください」）。事前登録＝PILLAR_PREREG.md「週1回の番付の見直し」。
#   いつ：週の区切りは土曜。土曜から次の金曜までの間の最初の update で1回だけ動く（土曜の朝の回が抜けても、日曜以降の回で動く）。
#   対象：採点中（tracking）で前向き30回以上の仮説。対で登録したもの（pair）も対象にする（オーナーの「どんどん」）。
#     外さないもの＝幕内（promoted・昇格のあとの降格の決まりが受け持つ）／昇格の連続の途中（promote_strikes≥1＝期待した向きに合格したばかり）。
#   外す条件：昇格に要る2つの向きのどちらかが、いま逆になっている
#     ① 1回あたりの損益の向き：edge は平均 ≤ 0／gate は平均 ≥ 0
#     ② 同じ時期・同じ向きの全体との差（baseline.excess・9/26 の物差し）：edge は差 < 0／gate は差 > 0（計算できないときは見ない）
#   外したら status="retired"・retire_reason="weekly"（反証・見込みなしと同じく戻さない）。止めるだけで昇格には使わない＝偶然の昇格は増えない。
#   gate が①で平均プラスのまま外れたときは、毎日の入れ替えと同じく逆向き（edge）で登録し直す（9/26 の①＝拾い損ね防止・次の日から数える）。
#   正直な限界：いまの数字で外すので、続けていれば向きが戻って合格したものを外すことがある（見落とし）。その分は、番付を絞ることの代わりに受け入れる。
WEEKLY_MIN_N = 30
WEEKLY_ANCHOR = 5            # 週の区切りの曜日（datetime.date.weekday：5＝土曜）
WEEKLY_KEEP = 12             # 見直しの記録を何週ぶん残すか
# 🛑 2026-12-26 オーナー「見直しを止める」（12/19「番付は読むだけにする」の続き・PILLAR_PREREG.md「週1回の番付の見直し」追記②）
#   12/18 にシグナル研究を幕引き（SW2）し、番付に残る7本は 2027-03-31 に SW2 の決まりで決め直す。毎日の update の中で
#   週1回自動に外すと、その予定より先に外れてしまうので止める。最後に動いたのは 2026-12-26 の回（外したもの無し）。
#   weekly_review の関数・外す決まりの数字は変えない（戻すときは True にするだけ）。手動の `weekly` も止めてある
WEEKLY_AUTO = False
WEEKLY_STOPPED = "2026-12-26"
WEEKLY_WHY = {"sign": "1回あたりの損益が期待と逆の向き",
              "baseline": "同じ時期の全体との差が期待と逆の向き"}


def week_key(today):
    """その日を含む週（土曜はじまり）の土曜の日付。"""
    d = datetime.date.fromisoformat(today[:10])
    return (d - datetime.timedelta(days=(d.weekday() - WEEKLY_ANCHOR) % 7)).isoformat()


def weekly_reasons(h):
    """週1回の見直しで外す理由のキーの並び（空なら外さない）。"""
    if h.get("status") != "tracking" or h.get("promote_strikes"):
        return []
    f = h.get("forward") or {}
    avg = f.get("avgR")
    if (f.get("n") or 0) < WEEKLY_MIN_N or avg is None:
        return []
    gate = h.get("kind") == "gate"
    out = []
    if (avg >= 0) if gate else (avg <= 0):
        out.append("sign")
    ex = (h.get("baseline") or {}).get("excess")
    if ex is not None and ((ex > 0) if gate else (ex < 0)):
        out.append("baseline")
    return out


# 🆕 2026-12-15 研究中の条件に当てはまるシグナルの成績（オーナー「シグナル品質トラッキングの内容も検証済みのものは外して
#   更新していってください。成績も変わってくると思うので」→ 選んだ形「一覧を外す＋研究中の成績」）。
#   研究中＝番付に残っている（✅昇格・🟡蓄積中）⚔️エッジのどれかに、その仮説を登録した日より後に当てはまった決済済みのシグナル
#   （同じシグナルは1回だけ数える）。✅昇格した🛡ゲート（避ける側）に当てはまるものは除く。比べる相手＝同じ期間
#   （研究中のエッジのいちばん古い登録日から）の全シグナル（番付と同じ18銘柄）。
#   ⚠️ 成績の悪い条件を外したあとに残ったものだけを数える＝**実力より良く見える方向にゆがむ**（生き残りの偏り）。表示には必ずその断りを付ける。
UNION_TFS = (("4h", "4時間足"), ("1h", "1時間足"), ("1d", "日足"))


def rows_stats(rows):
    """シグナルの行の並び → stats と同じ形（勝ち数・勝率・平均R・日付でまとめた95%の幅）。"""
    n = len(rows)
    k = sum(1 for d in rows if win(d))
    groups = {}
    for d in rows:
        r = r_of(d)
        if r is not None:
            groups.setdefault(fired_date(d), []).append(r)
    Rs = [x for g in groups.values() for x in g]
    nR, G = len(Rs), len(groups)
    meanR = sum(Rs) / nR if nR else 0.0
    seR = ((sum((sum(g) - len(g) * meanR) ** 2 for g in groups.values()) * G / (G - 1)) ** 0.5 / nR) if G >= 2 else 0.0
    return {"k": k, "n": n, "pct": round(100 * k / n, 1) if n else 0.0, "avgR": round(meanR, 3),
            "rci_lo": round(meanR - 1.96 * seR, 3), "rci_hi": round(meanR + 1.96 * seR, 3)}


def active_union(t, frozen, full=None):
    """研究中の⚔️エッジに当てはまるシグナルの成績と、同じ期間の全シグナル（全体と時間足ごと）。"""
    full = frozen if full is None else full
    hyps = t.get("hypotheses") or []
    edges = [h for h in hyps if h.get("status") in ("tracking", "promoted") and h.get("kind") == "edge"]
    gates = [h for h in hyps if h.get("status") == "promoted" and h.get("kind") == "gate"]
    seen, rows = set(), []
    for h in edges:
        since = (h.get("registered_at") or "")[:10]
        for d in pick_data(h, frozen, full):
            if id(d) in seen or not closed(d) or fired_date(d) < since or not match(d, h.get("filter") or {}):
                continue
            seen.add(id(d))
            rows.append(d)
    rows = [d for d in rows if not any(match(d, g.get("filter") or {}) for g in gates)]
    start = min(((h.get("registered_at") or "")[:10] for h in edges), default=None)
    base = [d for d in frozen if closed(d) and start and fired_date(d) >= start]
    tf = lambda rs, k: [d for d in rs if (d.get("timeframe") or "4h") == k]
    return {"n_edges": len(edges), "n_gates": len(gates), "from": start,
            "all": rows_stats(rows), "base": rows_stats(base),
            "by_tf": {k: {"all": rows_stats(tf(rows, k)), "base": rows_stats(tf(base, k))} for k, _ in UNION_TFS}}


def union_brief(u):
    """週1回の見直しの記録に残す短い形。"""
    a = u["all"]
    return {"n_edges": u["n_edges"], "n": a["n"], "pct": a["pct"], "avgR": a["avgR"],
            "rci_lo": a["rci_lo"], "rci_hi": a["rci_hi"], "base_n": u["base"]["n"], "base_avgR": u["base"]["avgR"]}


def weekly_review(t, today, force=False, union=None):
    """週1回の番付の見直し（t を書き換える）。→ その回の記録。今週もう動いていれば None（force で動かし直す）。
    union＝t を受け取って active_union の短い形を返す関数（渡せば、外す前と後の「研究中の成績」を記録に残す）。"""
    wk = week_key(today)
    rec = t.setdefault("weekly_review", {})
    if rec.get("last_week") == wk and not force:
        return None
    before_union = union(t) if union else None
    hyps = t.setdefault("hypotheses", [])
    existing = {x.get("id") for x in hyps}
    before = sum(1 for h in hyps if h.get("status") == "tracking")
    rows, flips = [], []
    for h in hyps:
        why = weekly_reasons(h)
        if not why:
            continue
        f = h.get("forward") or {}
        h["status"], h["retired_at"], h["retire_reason"] = "retired", today, "weekly"
        h["weekly_why"] = why
        row = {"id": h.get("id"), "label": h.get("label"), "kind": h.get("kind"), "n": f.get("n"),
               "avgR": f.get("avgR"), "rci_lo": f.get("rci_lo"), "rci_hi": f.get("rci_hi"),
               "excess": (h.get("baseline") or {}).get("excess"), "why": why}
        if h.get("kind") == "gate" and (f.get("avgR") or 0) > 0:
            fl = make_flip(h, f, today)
            if fl["id"] not in existing:
                empty = stats([], fl["filter"])          # 次の朝の update で数え直される（それまでの表示用）
                fl.update({"status": "tracking", "forward": empty, "alltime": dict(empty), "history": [],
                           "baseline": {"filter": {}, "n": 0, "avgR": 0.0, "excess": None}})
                flips.append(fl)
                existing.add(fl["id"])
                row["flip_id"] = fl["id"]
        rows.append(row)
    hyps.extend(flips)
    entry = {"date": today, "week": wk, "tracking_before": before, "retired": rows,
             "tracking_after": sum(1 for h in hyps if h.get("status") == "tracking")}
    if union:
        entry["union_before"], entry["union_after"] = before_union, union(t)
    rec["last_week"], rec["last_date"] = wk, today
    rec["history"] = ((rec.get("history") or []) + [entry])[-WEEKLY_KEEP:]
    return entry


# 🆕 2026-12-15 終わった仮説の数を理由ごとに（成績のページは一覧を出さず、この数とリンクだけにする）
END_LABELS = (("rejected", None, "⛔ 反証"), ("retired", ("small", "slow"), "⏹ 見込みなし"),
              ("retired", ("culled",), "🔄 毎日の入れ替え"), ("retired", ("weekly",), "📅 週1回の見直し"),
              ("retired", ("winddown",), "🏁 シグナル研究の幕引き"))


def ended_counts(hyps):
    """終わった仮説（⛔反証・⏹見込みなし・🔄入れ替え・📅週1回の見直し・🏁幕引き）の [(言葉, 本数)]（0本は省く）と合計。"""
    out, total = [], 0
    for st, reasons, word in END_LABELS:
        n = sum(1 for h in hyps if h.get("status") == st
                and (reasons is None or (h.get("retire_reason") or "small") in reasons))
        total += n
        if n:
            out.append((word, n))
    other = sum(1 for h in hyps if h.get("status") not in ("tracking", "promoted", "pending")) - total
    if other > 0:
        out.append(("その他", other))
    return out, total + max(other, 0)


def print_weekly(entry):
    if entry is None:
        return
    print(f"📅 週1回の番付の見直し（{entry['date']}・{entry['week']} からの週）: 採点中 {entry['tracking_before']}本"
          f" → 検証済みへ {len(entry['retired'])}本 → 採点中 {entry['tracking_after']}本")
    for r in entry["retired"]:
        ex = r.get("excess")
        print(f"   - {r['label']}（{r['kind']}・前向き {r['n']}回・平均R {r['avgR']:+.3f}"
              + (f"・全体差 {ex:+.3f}" if ex is not None else "") + f"）: "
              + "／".join(WEEKLY_WHY[w] for w in r["why"])
              + (f" → 逆向きで登録し直した {r['flip_id']}" if r.get("flip_id") else ""))
    if not entry["retired"]:
        print("   - 外すものは無かった（前向き30回以上で、期待と逆の向きのものが無い）")
    b, a = entry.get("union_before"), entry.get("union_after")
    if b and a:
        print(f"   研究中の⚔️エッジに当てはまるシグナル（登録後）: 外す前 {b['n_edges']}本・{b['n']}回・平均R {b['avgR']:+.3f}"
              f" → 外した後 {a['n_edges']}本・{a['n']}回・平均R {a['avgR']:+.3f}（同じ期間の全シグナル {a['base_n']}回・{a['base_avgR']:+.3f}）")


def load_tracker():
    if os.path.exists(TRACKER):
        return json.load(open(TRACKER, encoding="utf-8-sig"))
    return {"updated_at": None, "breakeven_pct": BE_PCT, "promote_min_n": PROMOTE_MIN_N,
            "hypotheses": [dict(s) for s in SEED]}


def save_tracker(t):
    with open(TRACKER, "w", encoding="utf-8", newline="") as f:
        json.dump(t, f, ensure_ascii=False, indent=2)


def cmd_update(args, data, today, data_full=None):
    t = load_tracker()
    boot = apply_holdout_bootstrap(t)
    if boot:
        print(f"🕰️ ホールドアウト検証(2026-07-02)を適用: 注記/新規登録 {boot}件")
    newly = []
    flips = []
    existing_ids = {x.get("id") for x in t["hypotheses"]}
    for h in t["hypotheses"]:
        dat = pick_data(h, data, data_full if data_full is not None else data)  # Q23: 拡張group仮説のみ全量
        fwd = stats(dat, h["filter"], since=h["registered_at"])
        allt = stats(dat, h["filter"])
        base = baseline_excess(dat, h, fwd)     # 🆕 2026-09-26 ② 同じ時期・同じ向きの全体との差
        h["baseline"] = base
        prev = h.get("status", "tracking")
        # 🆕 2026-07-03 チェックポイント検定: 毎日CIを覗く逐次検定は「たまたま越えた日」に
        #    昇格が確定してしまい実質αが膨張する。判定は前向きNが min_n の倍数
        #    （例 30/60/90…）を新たに越えたときだけ実施（look回数を日次→数回に削減）。
        mn = min_n_of(h)
        next_cp = ((h.get("last_eval_n", 0) // mn) + 1) * mn
        if prev in ("rejected", "retired"):
            st = prev                       # 反証・見込みなしはラチェット維持（終了扱い）
        elif prev == "promoted":
            # 🆕 2026-07-18 降格ルール（事前登録・オーナー承認＝案A）: 昇格後もチェック
            #    ポイントごとに再判定し、昇格基準を満たさない判定が【2回連続】したら
            #    tracking へ降格（＝昇格限定メールも自動停止。基準を再び満たせば再昇格可）。
            #    1回のCI揺れでは往復しないヒステリシス。従来の永久ラチェットは
            #    「期待値が減衰しても昇格が残る」非対称（7/18に3本とも基準割れで発覚）のため廃止。
            st = prev
            if fwd["n"] >= next_cp:
                h["last_eval_n"] = fwd["n"]
                if judge(h["kind"], fwd, mn) == "promoted":
                    h["demote_strikes"] = 0
                else:
                    h["demote_strikes"] = h.get("demote_strikes", 0) + 1
                    if h["demote_strikes"] >= 2:
                        st = "tracking"
                        h["demote_strikes"] = 0
                        h["demoted_at"] = today
                        newly.append((h, "demoted（降格＝基準割れ2回連続）"))
        elif fwd["n"] >= next_cp:
            h["last_eval_n"] = fwd["n"]
            verdict = judge(h["kind"], fwd, mn)
            st = "tracking"
            if verdict == "rejected":
                st = "rejected"              # 反証は従来どおり1CPで確定（保守側）
                h["rejected_at"] = today     # 🆕 2026-10-07 検証済みリストに止めた日を出すため
                newly.append((h, st))
                # 🆕 2026-09-26 ① 逆にはっきり出た＝逆向きの勝ち筋（回避）候補として登録し直す
                fl = make_flip(h, fwd, today)
                if fl["id"] not in existing_ids:
                    flips.append(fl)
                    existing_ids.add(fl["id"])
            elif verdict == "promoted":
                # 🆕 2026-07-19 昇格入口の対称化（詳細は冒頭docstring）
                if h.get("holdout_pass") is False:
                    h["promote_block"] = "holdout_fail"   # ライブCIのみでの昇格を禁止
                elif not beats_baseline(h["kind"], base):
                    # 🆕 2026-09-26 ② 相場全体の上げ下げと区別できない＝この回は不合格扱い（連続要件もリセット）
                    h["promote_block"] = "below_baseline"
                    h["promote_strikes"] = 0
                else:
                    h.pop("promote_block", None)
                    h["promote_strikes"] = h.get("promote_strikes", 0) + 1
                    if h["promote_strikes"] >= 2:
                        st = "promoted"
                        h["promote_strikes"] = 0
                        h["promoted_at"] = today
                        newly.append((h, st))
            else:
                h["promote_strikes"] = 0     # 連続要件＝不合格CPでリセット
                h.pop("promote_block", None)
        else:
            st = "tracking"                 # チェックポイント未到達＝判定しない（蓄積のみ）
        if st == "tracking" and prev == "tracking":
            why = futility(h, fwd, today)   # 🆕 2026-10-07 見込みなしで止める（上の RETIRE_*）
            if why:
                st = "retired"
                h["retired_at"], h["retire_reason"] = today, why
                newly.append((h, f"retired（見込みなし＝{RETIRE_WORDS[why]}）"))
        h["forward"], h["alltime"], h["status"] = fwd, allt, st
        h.setdefault("history", [])
        h["history"].append({"date": today, "fwd_n": fwd["n"], "fwd_avgR": fwd["avgR"], "fwd_rci_lo": fwd["rci_lo"]})
        h["history"] = h["history"][-30:]  # 直近30点キープ
    for fl in flips:                           # 🆕 2026-09-26 ① 逆向きの登録（翌日以降の発火だけを数える）
        dat = pick_data(fl, data, data_full if data_full is not None else data)
        fwd = stats(dat, fl["filter"], since=fl["registered_at"])
        fl["forward"], fl["alltime"], fl["status"] = fwd, stats(dat, fl["filter"]), "tracking"
        fl["baseline"] = baseline_excess(dat, fl, fwd)
        fl["history"] = [{"date": today, "fwd_n": fwd["n"], "fwd_avgR": fwd["avgR"], "fwd_rci_lo": fwd["rci_lo"]}]
        t["hypotheses"].append(fl)
        newly.append((fl, f"逆向きで再登録（{fl['flipped_from']} の却下を受けて・{fl['registered_at']} 以降を数える）"))
    full = data_full if data_full is not None else data
    weekly = (weekly_review(t, today,           # 🆕 2026-12-15 週1回の番付の見直し（土曜はじまりの週に1回だけ）
                            union=lambda tt: union_brief(active_union(tt, data, full)))
              if WEEKLY_AUTO else None)         # 🛑 2026-12-26 止めた（WEEKLY_AUTO の説明）
    if weekly:
        by_id = {x.get("id"): x for x in t["hypotheses"]}
        for r in weekly["retired"]:
            newly.append((by_id[r["id"]], "retired（週1回の見直し＝" + "／".join(WEEKLY_WHY[w] for w in r["why"]) + "）"))
    t["updated_at"] = today
    save_tracker(t)

    print(f"=== 前向きトラッカー update（基準日 {today} / signals決済済 {sum(1 for d in data if closed(d))}件） ===")
    print(f"昇格基準（期待値ベース）: forward N≥{PROMOTE_MIN_N}（🏁ホールドアウト合格はN≥{PROMOTE_MIN_N_HOLDOUT}） "
          f"／ edge=平均RのCI下限>0 ／ gate=平均RのCI上限<0"
          f"\n判定方式（2026-07-03〜）: 日付クラスタ補正SE＋チェックポイント検定（Nがmin_nの倍数を越えた時のみ判定＝覗き見バイアス抑制）"
          f"\n降格（2026-07-18〜）: 昇格後もチェックポイントごとに再判定し、基準割れ2回連続で tracking へ降格（再昇格可・反証⛔のみラチェット）"
          f"\n昇格（2026-07-19〜）: 基準合格2回連続(promote_strikes)ではじめて昇格＝降格と対称。holdout不合格(False)確定の仮説はライブCIのみで昇格しない"
          f"\n物差し（2026-09-26〜）: 同じ時期・同じ向き（・同じ時間足）の全体との差（全体差）も見て、edge は差がプラス・gate は差がマイナスでないと新しく昇格しない"
          f"\n拾い損ね防止（2026-09-26〜）: 却下が決まった仮説は、逆向き（gate→edge／edge→gate）で翌日以降の発火だけを数える形に自動で登録し直す"
          f"\n見込みなし（2026-10-07〜）: N≥{RETIRE_MIN_N} で良い側の端が {RETIRE_EFFECT_R:.2f}R に届かない／登録{RETIRE_MIN_DAYS}日以上で最初の判定まで{RETIRE_MAX_DAYS}日超 → ⏹（戻さない）"
          f"\n週1回の見直し（2026-12-15〜・土曜はじまりの週に1回）: 採点中で前向き{WEEKLY_MIN_N}回以上・平均か全体差が期待と逆 → 検証済みへ（戻さない）")
    print_weekly(weekly)
    print(f"{'仮説':<26}{'種別':>5}{'登録日':>12}{'前向きk/n':>11}{'勝率':>6}{'平均R':>8}{'  R 95%CI':>17}  状態")
    print("-" * 108)
    order = {"promoted": 0, "tracking": 1, "rejected": 2, "retired": 3}
    for h in sorted(t["hypotheses"], key=lambda x: (order.get(x["status"], 9), -x["forward"]["n"])):
        fwd = h["forward"]
        rci = f"[{fwd['rci_lo']:+.2f}~{fwd['rci_hi']:+.2f}]"
        icon = {"promoted": "✅昇格", "tracking": "🟡蓄積中", "rejected": "⛔反証", "retired": "⏹見込みなし"}[h["status"]]
        ho = f" 🏁N≥{PROMOTE_MIN_N_HOLDOUT}" if h.get("holdout_pass") else ""
        ex = (h.get("baseline") or {}).get("excess")
        exs = f" 全体差{ex:+.2f}" if ex is not None else ""
        print(f"{h['label']:<26}{h['kind']:>5}{h['registered_at']:>12}"
              f"{str(fwd['k'])+'/'+str(fwd['n']):>11}{fwd['pct']:>5.0f}%{fwd['avgR']:>+8.3f}{rci:>17}  {icon}"
              f"  (全期間R {h['alltime']['avgR']:+.2f}){exs}{ho}")
    if newly:
        print("-" * 108)
        print("🚩 今回ステータス変化（人間レビュー＝ライブ配信/信頼度への反映を検討）:")
        for h, st in newly:
            print(f"   - {h['label']}: {st}（前向き 平均R {h['forward']['avgR']:+.3f} / N={h['forward']['n']}）")
    print("\n※ 昇格＝ライブ配信フィルタ/信頼度へ反映する“候補”の旗立てのみ。発火エンジンには自動で触れない（人間が最終反映）。")
    # 2026-07-04: 7/3・7/4 に routine が tracker.json のコミットを2日連続で漏らした（8-1 の add 例に
    # 本ファイルが無く、注記が見落とされた）。実行主体への明示リマインドをコード側から出す。
    print("⚠️ 必須（routine向け）: signal-lab-tracker.json を更新した。8-1 のコミットに必ず含めること："
          "`git add drafts/ signal-lab-ledger.md signal-lab-tracker.json` → `git show --stat HEAD` で本ファイルが"
          "入ったことを確認。未コミットのままだと finalize_signal_lab.py が公開を拒否する。")


def cmd_register(args, data, today):
    t = load_tracker()
    by_key = {_filter_key(h["filter"]): h for h in t["hypotheses"]}
    src = json.load(open(args.src, encoding="utf-8-sig"))
    uniform_tf = src.get("uniform_tf")  # 例: 日足バックテスト由来なら "1d"
    added = annotated = 0
    for c in src.get("candidates", []):
        # 単一時間足ログ由来の候補は tf 付き登録済み仮説（例 SEED の tf=1d）とも同一視する
        keys = [_filter_key(c["filter"])]
        if uniform_tf and "tf" not in c["filter"]:
            keys.append(_filter_key(dict(c["filter"], tf=uniform_tf)))
        hit = next((by_key[k] for k in keys if k in by_key), None)
        if hit is not None:
            # 既存仮説＝登録はスキップ。ただしホールドアウト結果があれば注記（昇格基準の緩和に使う）
            if "holdout" in c:
                hit["holdout"], hit["holdout_pass"] = c["holdout"], bool(c.get("holdout_pass"))
                annotated += 1
                mark = "🏁合格" if hit["holdout_pass"] else "❌不合格"
                print(f"  ~ ホールドアウト注記: {hit['label']} {mark}"
                      f"（holdout R{c['holdout']['avgR']:+.2f} N={c['holdout']['n']}・前向きN基準 {min_n_of(hit)}）")
            continue
        # 期待値ベース：avgR>0 なら edge、<0 なら gate（avgR無しは勝率で代替）
        metric = c["avgR"] if c.get("avgR") is not None else (c.get("pct", 0) - BE_PCT)
        kind = "edge" if metric > 0 else "gate"
        hid = "auto_" + "_".join(
            f"{k}-{'+'.join(map(str, v)) if isinstance(v, list) else v}" for k, v in sorted(c["filter"].items()))
        h = {
            "id": hid[:60], "label": c["label"], "filter": c["filter"], "kind": kind,
            "registered_at": today,
        }
        if "holdout" in c:
            h["holdout"], h["holdout_pass"] = c["holdout"], bool(c.get("holdout_pass"))
        t["hypotheses"].append(h)
        by_key[keys[0]] = h
        added += 1
        ho = "・🏁ホールドアウト合格" if h.get("holdout_pass") else ""
        print(f"  + 登録: {c['label']}（{kind}・registered_at={today}{ho}）")
    save_tracker(t)
    print(f"登録 {added}本／ホールドアウト注記 {annotated}本"
          f"（重複スキップ {len(src.get('candidates', [])) - added - annotated}本）。次に update で前向き計測。")


# 🆕 2026-09-24 表の「仮説」をやさしい日本語に（オーナー指示「慣れていない人が見ると何の機構か全くわからない」）。
#   スイープが自動登録した仮説の label は「group=metal×dir=long」のような機械名のまま＝読者に意味が通じない。
#   label は台帳・REVIEW.md・番人 §⑥ が参照するので書き換えず、表を描くときに filter から名前を組み立てる
#   （filter が真実＝自動登録の新仮説も自動で日本語になる）。意味は signal_lab_verify.match() に合わせる:
#   reversal_long=True は「買い かつ RSI売られすぎ反発 / −2σタッチ」で direction より優先、False は条件にならない。
PLAIN_GROUP = {
    "all": "全銘柄", "index": "株価指数", "metal": "金・銀", "btc": "ビットコイン", "oil": "原油",
    "jpy_fx": "円の通貨ペア", "other_fx": "円以外の通貨ペア",
    "metal_x": "銅・プラチナ", "energy_x": "天然ガス", "rates": "米国債先物",
    "crypto_x": "イーサリアム", "index_x": "独DAX・香港ハンセン・半導体SOX",
}
PLAIN_SIGNAL = {
    "rsi_oversold_bounce": "RSI売られすぎからの反発", "rsi_overbought": "RSI買われすぎ",
    "macd_golden": "MACDのゴールデンクロス", "macd_dead": "MACDのデッドクロス",
    "ma_golden": "移動平均線のゴールデンクロス", "ma_dead": "移動平均線のデッドクロス",
    "bb_lower_touch": "ボリンジャーバンド−2σタッチ", "bb_upper_break": "ボリンジャーバンド+2σ突破",
    "high_break": "直近20本の高値を上抜け", "low_break": "直近20本の安値を下抜け",
    "support_bounce": "サポート（下値の支え）での反発",
    "double_bottom": "ダブルボトム（二番底）", "double_top": "ダブルトップ（二番天井）",
    "fib_pullback_long": "フィボナッチ押し目", "triangle_squeeze": "三角もちあい",
    "volume_climax_bounce": "出来高急増からの反発",
}
PLAIN_TF = {"1h": "1時間足", "4h": "4時間足", "1d": "日足"}
PLAIN_SITUATION = {  # filter キー → 値 → 場面を表す名詞句（後ろに「の」が付く）
    "trend": {"上昇": "上昇トレンド中", "下降": "下降トレンド中", "中立・もみあい": "もみあい中",
              "unknown": "トレンド判定なし"},
    "ma_pos": {"above_both": "値段が2本の移動平均線より上", "below_both": "値段が2本の移動平均線より下",
               "above25_only": "値段が25本の移動平均線より上・75本の線より下",
               "above75_only": "値段が75本の移動平均線より上・25本の線より下"},
    "rsi_band": {"os": "RSI30以下（売られすぎ）", "low": "RSI30〜45", "mid": "RSI45〜55（中立）",
                 "high": "RSI55〜70", "ob": "RSI70以上（買われすぎ）"},
    "macd_side": {"pos": "MACDが0より上", "neg": "MACDが0以下"},
    "blocked": {True: "目標の手前に壁あり", False: "目標の手前に壁なし"},
    "tier": {"elite": "選別ランク「最上位」", "good": "選別ランク「良」", "neutral": "選別ランク「普通」",
             "avoid": "選別ランク「避けたい」"},
    "env": {k: f"環境警戒スコア{k}" for k in "ABCD"},
    "regime": {"RISK_ON": "リスクオン（強気ムード）", "RISK_OFF": "リスクオフ（弱気ムード）", "NEUTRAL": "ムード中立"},
    "regime4": {"UP_LOW": "上昇相場・値動き小", "UP_HIGH": "上昇相場・値動き大",
                "DOWN_LOW": "下落相場・値動き小", "DOWN_HIGH": "下落相場・値動き大"},
    "news": {"0": "関連ニュースなし", "1-2": "関連ニュース1〜2本", "3+": "関連ニュース3本以上"},
    # 🆕 2026-09-26 環境の相性ラボの次元（signal_lab_verify の adx_band / vix_band と同じ境界）
    "adx_band": {"weak": "トレンドが弱いとき（ADX20未満）", "mid": "ADX20〜25のとき",
                 "strong": "トレンドが強いとき（ADX25以上）"},
    "vix_band": {"low": "市場が落ち着いているとき（VIX15未満）", "mid": "VIX15〜25のとき",
                 "high": "市場が不安なとき（VIX25以上）"},
    # 🆕 2026-09-26 ファンダの見立てとの向き（signal_lab_verify.fbias_of と同じ）
    "fbias": {"mismatch": "ファンダの見立てと逆向き", "aligned": "ファンダの見立てと同じ向き"},
    # 🆕 2026-09-27 通貨の強弱との向き（signal_lab_verify.cs_align_of と同じ）
    "cs_align": {"aligned": "通貨の強弱と同じ向き", "against": "通貨の強弱と逆向き"},
}
PLAIN_ASSET_CLASS = {"index": "株価指数", "fx": "為替（FX）", "commodity": "金・銀・原油", "crypto": "ビットコイン"}
PLAIN_FAMILY = {"tf": "順張り", "mr": "逆張り買い"}
PLAIN_KIND = {"edge": "勝ちやすいか", "gate": "負けやすいか"}
# 名前に出てきた言葉だけ表の上で説明する（出てこない言葉の説明は載せない＝表の上を短く保つ）
PLAIN_TERMS = [
    ("全銘柄", "全銘柄＝このシグナルが見張っている18銘柄（金・銀・原油・株価指数・為替・ビットコイン）"),
    ("株価指数", "株価指数＝日経平均・S&P500・ナスダック100・NYダウ・英FTSE100"),
    ("円の通貨ペア", "円の通貨ペア＝ドル円・ユーロ円・ポンド円・豪ドル円"),
    ("円以外の通貨ペア", "円以外の通貨ペア＝ユーロドル・ポンドドル・豪ドル米ドル・ユーロ豪ドル・ポンド豪ドル"),
    ("逆張り買い", "逆張り買い＝下がったところで買うこと（ここでは「RSI売られすぎからの反発」か"
                  "「ボリンジャーバンド−2σタッチ」で買ったもの）"),
    ("壁", "壁＝利益確定の目標までの間にある直近の高値（売りなら安値）"),
    ("選別ランク", "選別ランク＝過去の成績をもとにシグナルを「最上位・良・普通・避けたい」に分けた目安"),
    ("移動平均線", "移動平均線＝直近25本・75本の値段の平均をつないだ線（日足なら25日・75日）"),
    ("RSI", "RSI＝値動きの勢いを0〜100で表す指標（30以下は売られすぎ、70以上は買われすぎの目安）"),
    ("MACD", "MACD＝2本の移動平均の差で勢いの変わり目を見る指標"),
    ("ボリンジャーバンド", "ボリンジャーバンド＝平均からのばらつきで引いた帯（−2σは下の線、+2σは上の線）"),
    ("クロス", "ゴールデンクロス＝短い期間の線が長い期間の線を下から上へ抜けること（デッドクロスはその逆）"),
    ("環境警戒スコア", "環境警戒スコア＝重要な指標の発表や相場の荒れ具合から決める警戒度（A＝穏やか〜D＝最も警戒）"),
    ("関連ニュース", "関連ニュース＝シグナルが出たときに集まっていた、その銘柄のニュースの本数"),
    ("順張り", "順張り＝値動きの向きに乗るシグナル（直近20本の高値・安値の抜け、MACD・移動平均線のクロス）"),
    ("ADX", "ADX＝トレンドの強さを表す指標（20未満は弱い、25以上は強いの目安。上げか下げかは表さない）"),
    ("VIX", "VIX＝米国株の「恐怖指数」（市場の不安が大きいほど高い）"),
    ("ファンダの見立て", "ファンダの見立て＝毎日朝夕のまとめ（経済指標・ニュース・金融政策）から出す、その銘柄の上げ下げの見立て"),
]


def _plain_date(s):
    """"2026-09-27" → 「9月27日」（読めない値はそのまま）"""
    try:
        d = datetime.date.fromisoformat(str(s)[:10])
        return f"{d.month}月{d.day}日"
    except ValueError:
        return str(s)


def plain_name(f):
    """filter dict → 読者向けの日本語の名前（例 {"group":"metal","direction":"long"} → 「金・銀の買い」）。
    知らないキー・値は「キー=値」のまま残す（黙って消さない）。"""
    scope = (PLAIN_GROUP.get(f["group"], f["group"]) if "group" in f else
             PLAIN_ASSET_CLASS.get(f["asset_class"], f["asset_class"]) if "asset_class" in f else f.get("ticker"))
    situ = []
    for k, table in PLAIN_SITUATION.items():
        if k in f:
            situ.append(table.get(f[k], f"{k}={f[k]}"))
    known = {"group", "ticker", "tf", "direction", "reversal_long", "signal", "signals_all", "asset_class", "family",
             "fired_from", "fired_before", *PLAIN_SITUATION}
    situ += [f"{k}={v}" for k, v in f.items() if k not in known]
    ctx = "、".join(([scope] if scope else []) + situ)
    side = ("逆張り買い" if f.get("reversal_long") else PLAIN_FAMILY.get(f.get("family"))
            or {"long": "買い", "short": "売り"}.get(f.get("direction")))
    sigs = f.get("signals_all") or ([f["signal"]] if "signal" in f else [])
    trig = "と".join(f"「{PLAIN_SIGNAL.get(s, s)}」" for s in sigs)
    if len(sigs) >= 2:
        core = f"{trig}が同時に出たときの{side}" if side else f"{trig}が同時に出たシグナル"
        name = f"{ctx}で{core}" if ctx else core
    elif trig:
        if side:
            name = f"{ctx}、{trig}が出たときの{side}" if ctx else f"{trig}が出たときの{side}"
        else:
            name = f"{ctx}で出た{trig}" if ctx else f"{trig}のシグナル"
    elif side:
        name = f"{ctx}の{side}" if ctx else f"{side}全般"
    else:
        name = f"{ctx}のシグナル" if ctx else "シグナル全般"
    note = [f"{PLAIN_TF.get(f['tf'], f['tf'])}のみ"] if "tf" in f else []
    # 🆕 2026-09-26 期間の条件（逆向きで登録し直した仮説などが持つ）を日本語に
    if "fired_from" in f:
        note.append(f"{_plain_date(f['fired_from'])}以降に出たもの")
    if "fired_before" in f:
        note.append(f"{_plain_date(f['fired_before'])}より前に出たもの")
    if not side and not trig:
        note.append("買いも売りも")
    return name + (f"（{'／'.join(note)}）" if note else "")


def plain_legend(names, note=""):
    """表の直前に置く「表の見方」の要素（HTML）。names＝表に出る日本語の名前（使われた言葉だけ説明する）。
    言葉の説明は折りたたむ＝表が見出しから遠くならないように。class="meta-line" は check_plain_japanese が飛ばす。
    note＝「表の見方」の後ろに足す一文（HTML・table_html が省いた行の案内に使う）。"""
    text = ("表の見方：「仮説」は、どんな場面で出たシグナルかを表します（小さな文字は研究用の管理名）。"
            "「種別」は、その場面のシグナルが「勝ちやすいか」「負けやすいか（避けたほうがよいか）」のどちらを確かめているかです。"
            "「平均R」は1回あたりの損益を、損切りになったときの損を1として表した数字で、「CI」はその数字のぶれの幅（95%）です。"
            "「CI下限&gt;0」は、ぶれの幅がまるごと0より上＝偶然ではなくプラスと言える、という意味です。"
            "時間足の指定がない仮説は、1時間足・4時間足・日足を合わせた数字です。") + note
    joined = "".join(names)
    terms = [html.escape(d) for w, d in PLAIN_TERMS if w in joined]
    if terms:
        items = "".join(f"<li>{d}</li>" for d in terms)
        text += (f'<details><summary>言葉の意味（{len(terms)}語・タップで開く）</summary>'
                 f'<ul style="margin:6px 0 0;padding-left:1.2em">{items}</ul></details>')
    return f'<div class="meta-line" data-mw-tracker-legend>{text}</div>'


def plain_cell(f, label, extra=""):
    """表の「仮説」セル＝日本語の名前＋小さな管理名（label）。extra＝記事側で足された印（「★本回」など）。"""
    return (f'{html.escape(plain_name(f))}{extra}'
            f'<br><small style="opacity:.7">{html.escape(label)}</small>')


def plain_kind_cell(kind):
    # nowrap＝PC幅で「負けや／すいか」と途中で折れないように
    return (f'<span style="white-space:nowrap">{PLAIN_KIND.get(kind, kind)}</span>'
            f'<br><small style="opacity:.7">{kind}</small>')


NOWRAP = '<span style="white-space:nowrap">{}</span>'
STATE_WORDS = ("🟡蓄積中", "⛔反証", "✅昇格", "⏹見込みなし")


def crit_cell(kind, mn, holdout=False):
    """「宣言基準」セル＝件数の条件と平均Rの条件を2行に（2026-09-25 オーナー指示「改行をうまく使って見やすく」）。"""
    side = "平均RのCI下限&gt;0" if kind == "edge" else "平均RのCI上限&lt;0"
    return f'{NOWRAP.format(f"前向きN≥{mn}" + ("🏁" if holdout else ""))}<br>{NOWRAP.format(side)}'


def value_cell(avg, lo, hi, k, n, rest, sep="~"):
    """「前向き現在値」セル＝平均R／CI／件数・勝率 の3行。数字の文字（符号・区切り）は受け取ったまま使う。"""
    return (f'{NOWRAP.format(f"平均R {avg}")}<br>{NOWRAP.format(f"CI[{lo}{sep}{hi}]")}'
            f'<br><small style="opacity:.8;white-space:nowrap">{k}/{n}・{rest}</small>')


def state_cell(text):
    """「状態」セル＝「🟡蓄積中」などが途中で折れないように（後ろの注記はそのまま）。"""
    if 'style="white-space:nowrap"' in text:      # 整え済み＝何もしない（2回目以降・冪等）
        return text
    hits = [(text.find(w), w) for w in STATE_WORDS if w in text]
    if not hits:
        return text
    _pos, w = min(hits)                           # 先頭に近い1語だけ（注記の中の「⛔反証接近」などは包まない）
    return text.replace(w, NOWRAP.format(w), 1)


# 🆕 2026-10-17 記事の表を短くする（オーナー「順番に進めてください」＝原因調べの直し方3）。
#   表には ✅昇格・🟡蓄積中だけを載せ、⛔反証・⏹見込みなしは件数と「エッジ番付」へのリンクにする。
#   原因＝表が73本で約4万字（約1万6千トークン）になり、routine signal-lab-daily が下書きを1回で書くと
#   出力の上限（32,000トークン）を超えて 10/16・10/17 の朝に止まった。
#   ただし終わってから RECENT_END_DAYS 日以内の仮説は残す（その日の記事の主役＝「⛔反証が出た」回を表から消さないため）。
RECENT_END_DAYS = 7
TABLE_MARK = "<!-- MW:TRACKER_TABLE -->"      # --into で表を差し込む目印（無ければ前の表を置き換える）
TABLE_END = "<!-- /MW:TRACKER_TABLE -->"      # 🆕 2026-11-17 表の終わりの目印（枠の </div> まで置き換えるため）

# 🆕 2026-11-17 表の見た目を表の中に持たせる（オーナー「このリストの文字がごちゃごちゃしていて見づらい」）。
#   原因＝10/17 に表を道具で差し込む形（--into）にしたとき、手で書いていた枠 <div class="tracker-wrap"> が
#   出力に無く、#128〜#152 の表は飾りの無い素の <table> になった（余白・区切り線・見出しの色が無く、
#   列どうしの文字がくっついて見えた）。記事のひな形の CSS に頼ると、ひな形が変わるたびに同じことが起きる
#   → 表の枠と CSS を出力に含める（どの記事に差し込んでも同じ見た目）。
#   ⚠️ 素の <table> と見出し「前向き現在値(平均R)」は変えない（check_plain_japanese.py がこの2つで表を見分ける）。
TRACKER_CSS = (
    ".mw-tracker{overflow-x:auto;margin:12px 0 22px;border:1px solid var(--c-border,#e2e6ed);border-radius:8px;"
    "background:var(--c-surface,#fff)}"
    ".mw-tracker table{width:100%;border-collapse:collapse;font-size:13.5px;line-height:1.55;margin:0}"
    ".mw-tracker th{background:var(--c-tag,#eff6ff);color:var(--c-tag-text,#1d4ed8);font-weight:700;text-align:left;"
    "padding:9px 12px;white-space:nowrap;border-bottom:2px solid var(--c-border,#e2e6ed)}"
    ".mw-tracker td{padding:10px 12px;border-bottom:1px solid var(--c-border,#e2e6ed);vertical-align:top;"
    "white-space:nowrap}"
    ".mw-tracker tr:nth-child(odd) td{background:rgba(127,127,127,.045)}"
    ".mw-tracker tr:last-child td{border-bottom:none}"
    ".mw-tracker td:first-child{white-space:normal;min-width:12em;font-weight:600}"
    ".mw-tracker small{display:inline-block;margin-top:3px;font-size:11.5px;font-weight:400;"
    "color:var(--c-muted,#5a6072);opacity:1!important}"
    ".mw-tracker td:nth-child(3){font-size:12.5px;color:var(--c-muted,#5a6072)}"
    ".mw-tracker td:nth-child(4)>span:first-child{font-weight:700;font-size:14px}"
    ".mw-tracker td:nth-child(4)>span:nth-of-type(2){font-size:12.5px;color:var(--c-muted,#5a6072)}"
    ".mw-st>span:first-child{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12.5px;"
    "font-weight:700}"
    ".mw-st-promoted>span:first-child{background:#dcfce7;color:#166534}"
    ".mw-st-tracking>span:first-child{background:#fef3c7;color:#854d0e}"
    ".mw-st-rejected>span:first-child{background:#fee2e2;color:#991b1b}"
    ".mw-st-retired>span:first-child{background:#e2e8f0;color:#334155}"
    "@media(max-width:600px){.mw-tracker table{font-size:.8rem}.mw-tracker td:first-child{min-width:10em}"
    ".mw-tracker th,.mw-tracker td{padding:8px 8px}}"
)
STATE_CLASS = {"✅昇格": "promoted", "🟡蓄積中": "tracking", "⛔反証": "rejected", "⏹見込みなし": "retired"}


def wrap_table(table):
    """素の <table>…</table> を、見た目つきの枠で包む（新しい表・過去の記事の両方で使う＝単一ソース）。"""
    return (f'<div class="mw-tracker"><style data-mw-tracker-style>{TRACKER_CSS}</style>\n'
            f'{table}\n</div>\n{TABLE_END}')


def state_td(cell):
    """「状態」セルの <td> に色分けの class を付ける（先頭の状態の言葉で決める）。"""
    hits = [(cell.find(w), c) for w, c in STATE_CLASS.items() if w in cell]
    return f'<td class="mw-st mw-st-{min(hits)[1]}">' if hits else "<td>"


def _ended_on(h):
    return (h.get("retired_at") or h.get("rejected_at") or h.get("demoted_at") or "")[:10]


def table_rows(hyps, today):
    """記事の表に載せる仮説（並び順つき）と、省いた仮説の件数 {status: 件数}。"""
    order = {"promoted": 0, "tracking": 1, "rejected": 2, "retired": 3}
    rows = sorted(hyps, key=lambda x: (order.get(x.get("status", "tracking"), 9), -x.get("forward", {}).get("n", 0)))
    try:
        cut = (datetime.date.fromisoformat(today[:10]) - datetime.timedelta(days=RECENT_END_DAYS)).isoformat()
    except ValueError:
        cut = "9999"
    shown, hidden = [], {}
    for h in rows:
        st = h.get("status", "tracking")
        if st in ("promoted", "tracking") or _ended_on(h) >= cut:
            shown.append(h)
        else:
            hidden[st] = hidden.get(st, 0) + 1
    return shown, hidden


def table_html(t, today):
    """記事用トラッカー表（HTML の文字列）。"""
    rows, hidden = table_rows(t["hypotheses"], today)
    note = ""
    if hidden:
        parts = "・".join(f"{w}{hidden[s]}本" for s, w in (("rejected", "⛔反証"), ("retired", "⏹見込みなし")) if hidden.get(s))
        # ⚠️ 載せた本数は書かない（2026-10-18 #127：書き手が表をさらに削り、「53本を載せています」が6行の表に残った）
        note = (f"表は、いま確かめている途中と昇格した仮説が中心です（確かめ終えて{RECENT_END_DAYS}日以内のものも載せます）。"
                f"確かめ終えた{sum(hidden.values())}本（{parts}）を含む全部の一覧は、"
                f'<a href="track-record.html#banzuke">シグナル研究のページの「エッジ番付」</a>で見られます。')
    out = ['<h2 id="tracker">📡 前向きトラッカー定点観測（期待値ベース）</h2>',
           f'<p class="meta-line">基準日 {t.get("updated_at", today)}／昇格＝前向きN≥{PROMOTE_MIN_N}'
           f'（🏁ホールドアウト合格はN≥{PROMOTE_MIN_N_HOLDOUT}）・平均R(期待値)の95%CIが0を跨がない'
           f'・基準合格2回連続で確定（2026-07-19〜）'
           f'／降格＝昇格後の再判定で基準割れ2回連続→🟡へ（2026-07-18〜・再昇格可）</p>',
           # ⚠️ 省いた件数の一文は「表の見方」の中に置く＝exit_lab_verify が「表の見方〜表の終わり」を表として数字の出どころから外す
           plain_legend([plain_name(h["filter"]) for h in rows], note),
           # ⚠️ 見出しの「前向き現在値(平均R)」と素の <table> は変えない＝check_plain_japanese.py がこの2つで表を見分けている
           '<table><tr><th>仮説</th><th>種別</th><th>宣言基準</th><th>前向き現在値(平均R)</th><th>状態</th></tr>']
    icon = {"promoted": "✅昇格", "tracking": "🟡蓄積中", "rejected": "⛔反証", "retired": "⏹見込みなし"}
    for h in rows:
        fwd = h.get("forward", {"k": 0, "n": 0, "pct": 0, "avgR": 0, "rci_lo": 0, "rci_hi": 0})
        mn = min_n_of(h)
        ho = "🏁" if h.get("holdout_pass") else ""
        crit = crit_cell(h["kind"], mn, bool(ho))
        val = value_cell(f"{fwd.get('avgR',0):+.2f}", f"{fwd.get('rci_lo',0):+.2f}", f"{fwd.get('rci_hi',0):+.2f}",
                         fwd["k"], fwd["n"], f"勝率{fwd['pct']:.0f}%")
        st = state_cell("🔍数え直し待ち" if RS.promoted_waiting(h) else icon[h.get("status", "tracking")])   # 🆕 2026-11-27 検算の関門
        out.append(f'<tr><td>{plain_cell(h["filter"], h["label"])}</td><td>{plain_kind_cell(h["kind"])}</td>'
                   f'<td>{crit}</td><td>{val}</td>{state_td(st)}{st}</td></tr>')
    out.append("</table>")
    head, table = out[:3], "\n".join(out[3:])
    return "\n".join(head + [wrap_table(table)])


def insert_table(path, block):
    """下書き path の目印（TABLE_MARK）か、前に差し込んだ表（<h2 id="tracker"> 〜 その後の最初の </table>）を block で置き換える。
    🆕 2026-10-17（原因調べの直し方2）＝表を手で書き写さない＝書き手の1回の出力を約1万6千トークン減らす。
    戻り値＝"mark"（目印を置き換えた）／"replaced"（前の表を置き換えた）。どちらも無ければ ValueError（黙って足さない）。"""
    with open(path, encoding="utf-8") as fh:
        doc = fh.read()
    if TABLE_MARK in doc:
        doc, how = doc.replace(TABLE_MARK, block, 1), "mark"
    else:
        i = doc.find('<h2 id="tracker">')
        j = doc.find("</table>", i) if i >= 0 else -1
        if j < 0:
            raise ValueError(f"{path} に {TABLE_MARK} も前の表（<h2 id=\"tracker\">）も無い")
        k = doc.find(TABLE_END, j)
        nxt = doc.find('<h2', j)
        # 枠つきの表（2026-11-17〜）は終わりの目印まで＝枠の </div> を残さない
        end = k + len(TABLE_END) if k >= 0 and (nxt < 0 or k < nxt) else j + len("</table>")
        doc, how = doc[:i] + block + doc[end:], "replaced"
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(doc)
    return how


def cmd_table(args, data, today):
    t = load_tracker()
    if args.html:
        block = table_html(t, today)
        if args.into:
            try:
                how = insert_table(args.into, block)
            except (OSError, ValueError) as e:
                print(f"🚨 表を差し込めない: {e}")
                sys.exit(2)
            print(f"✅ {args.into} に前向きトラッカー表を差し込みました（{'目印' if how == 'mark' else '前の表'}を置き換え・"
                  f"{block.count('<tr>') - 1}行・{len(block)}字）")
        else:
            print(block)
    else:
        print(f"# 前向きトラッカー（基準日 {t.get('updated_at', today)}）")
        rows, _hidden = table_rows(t["hypotheses"], today)
        for h in rows:
            fwd = h.get("forward", {"k": 0, "n": 0, "avgR": 0})
            print(f"- [{h.get('status','tracking')}] {h['label']}（{h['kind']}）: 前向き 平均R {fwd.get('avgR',0):+.3f} / N={fwd['n']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["update", "register", "table", "weekly", "winddown"])
    ap.add_argument("--from", dest="src", help="register: スイープのJSON")
    ap.add_argument("--date", help="基準日 YYYY-MM-DD（既定=今日）")
    ap.add_argument("--html", action="store_true", help="table: HTMLで出力")
    ap.add_argument("--into", help="table --html: 下書きの目印 <!-- MW:TRACKER_TABLE -->（か前の表）に直接差し込む")
    ap.add_argument("--dry-run", action="store_true", help="weekly: 外すものを表示するだけ（保存しない）")
    args = ap.parse_args()
    today = args.date or datetime.date.today().isoformat()
    if args.cmd == "winddown":
        # 🆕 2026-12-18 シグナル研究の幕引き（SW2）で終える仮説を外す。何度動かしてもよい
        t = load_tracker()
        done = wind_down(t, args.date or WIND_DOWN_DATE)
        print(f"🏁 シグナル研究の幕引き: 今回外した {len(done)}本: {', '.join(done) or 'なし'}")
        left = [h["id"] for h in t["hypotheses"] if h.get("status") in ("tracking", "promoted")]
        print(f"   研究中に残る {len(left)}本: {', '.join(left)}")
        if done and not args.dry_run:
            save_tracker(t)
        return
    if args.cmd == "weekly":
        # 🆕 2026-12-15 週1回の番付の見直しだけを、いま保存されている数字で行う（各仮説の採点は数え直さない）。
        #    ふだんは update の中で週1回自動で動く。これは初回の適用と、update が止まった週の手当て用。
        if not WEEKLY_AUTO:                      # 🛑 2026-12-26 止めた＝手動でも動かさない（WEEKLY_AUTO の説明）
            print(f"週1回の番付の見直しは {WEEKLY_STOPPED} の回で止めてある（オーナー「見直しを止める」・"
                  "PILLAR_PREREG.md「週1回の番付の見直し」追記②）。番付は読むだけ")
            return
        t = load_tracker()
        full = load_log()
        frozen = freeze_universe(full)
        entry = weekly_review(t, today, union=lambda tt: union_brief(active_union(tt, frozen, full)))
        if entry is None:
            print(f"今週（{week_key(today)} からの週）の見直しは {t['weekly_review'].get('last_date')} に済んでいる")
            return
        print_weekly(entry)
        if args.dry_run:
            print("（試しに動かしただけ・保存しない）")
        else:
            save_tracker(t)
        return
    data_full = load_log()
    data = freeze_universe(data_full)
    if args.cmd == "update":
        cmd_update(args, data, today, data_full)
    elif args.cmd == "register":
        if not args.src:
            print("register には --from sweep.json が必要"); sys.exit(2)
        cmd_register(args, data, today)
    elif args.cmd == "table":
        cmd_table(args, data, today)


if __name__ == "__main__":
    main()
