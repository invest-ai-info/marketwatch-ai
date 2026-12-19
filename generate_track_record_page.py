"""
generate_track_record_page.py
───────────────────────────────────────
signals-log.json から統計を集計し、track-record.html を生成する。

出力:
- /track-record.html  ... メインの統計ページ
  - 全体勝率・R:R 達成率
  - シグナル種別ブレイクダウン
  - 銘柄ブレイクダウン
  - エクイティカーブ（模擬：等額 $1000 ずつ取引と仮定）
  - 直近 30 件のシグナル詳細テーブル

※ 実取引ログ（my-trades.json）の表示は 2026-09-26 に廃止（オーナー判断「続けて記録できないので消す」）。
   ファイル自体は週次の自己レビュー等で使うので残す。このページには載せない。
"""
import os
import sys
import json
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import recheck_status as RS  # 🆕 2026-11-27 検算の関門（昇格は数え直すまで「🔍 数え直し待ち」）
from apply_site_frame import FRAME_STYLE_TAG, SUBBRAND_HTML  # サイト共通の枠（ナビ2段・広告の余白）の単一の真実
from apply_site_frame import finish_page  # 🆕 2026-11-15 トップと同じ見た目（新しいヘッダー・ナビ・共通の見た目）

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

JST = timezone(timedelta(hours=9))
SIGNALS_LOG_FILE = "signals-log.json"
TRACKER_FILE = "signal-lab-tracker.json"  # 🏆エッジ番付タブ用（なくても OK＝タブは案内文のみ）
OUTPUT_FILE = "track-record.html"

# 曜日マッピング
WEEKDAY_JP = ["月", "火", "水", "木", "金", "土", "日"]


def is_weekend_closed_fire(sig):
    """週末閉場中（土07:00〜月06:00 JST）に発火したシグナルか（BTC=24h市場は対象外）。
    非24h市場の閉場中は塩漬けデータでの発火＝古いレートでエントリー記録→週明けギャップでSL直撃
    という測定アーティファクト（実測: 該当214件の勝率33% vs 全体41.6%）。
    2026-07-11 オーナー指示により勝率集計から除外。生ログ signals-log.json は不変（除外は集計側のみ）。
    ※同じ関数を auto_weekly_review.py / generate_monthly_report.py にも複製（定義を変える時は3か所同時に）"""
    if "BTC" in (sig.get("ticker") or ""):
        return False
    try:
        t = datetime.fromisoformat(sig.get("fired_at", ""))
    except (ValueError, TypeError):
        return False
    wd, hr = t.weekday(), t.hour
    return (wd == 5 and hr >= 7) or wd == 6 or (wd == 0 and hr < 6)


def get_time_session(hour):
    """JST 時刻 → 市場セッション"""
    if 0 <= hour < 6:
        return "深夜 (0-6)"
    elif 6 <= hour < 9:
        return "早朝 (6-9)"
    elif 9 <= hour < 15:
        return "東京 (9-15)"
    elif 15 <= hour < 17:
        return "欧州オープン (15-17)"
    elif 17 <= hour < 22:
        return "欧州 (17-22)"
    else:
        return "NY (22-24)"


SESSION_ORDER = ["深夜 (0-6)", "早朝 (6-9)", "東京 (9-15)", "欧州オープン (15-17)", "欧州 (17-22)", "NY (22-24)"]

# シグナルタイプの日本語ラベル（generate_technical_alerts.py と一致させる）
SIGNAL_LABELS = {
    "rsi_oversold_bounce": "🟢 RSI 過売り反発",
    "rsi_overbought": "🟡 RSI 過買い警戒",
    "macd_golden": "🟢 MACD ゴールデンクロス",
    "macd_dead": "🔴 MACD デッドクロス",
    "ma_golden": "🟢 移動平均ゴールデンクロス",
    "ma_dead": "🔴 移動平均デッドクロス",
    "bb_lower_touch": "🟢 ボリンジャー -2σ タッチ",
    "bb_upper_break": "🟡 ボリンジャー +2σ 突破",
    "high_break": "🟢 直近 20 本高値ブレイク",
    "low_break": "🔴 直近 20 本安値割れ",
}

# R:R リワード倍率（generate_technical_alerts.py の calc_entry_sl_tp と一致）
SL_RR = 1.5   # SL = ATR * 1.5
TP1_RR = 2.0  # TP1 = ATR * 2.0 → R:R 1.33
TP2_RR = 3.0  # TP2 = ATR * 3.0 → R:R 2.0


def load_json(path):
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def calc_stats(entries):
    """確定済みシグナルから勝率・R:R 期待値を計算"""
    closed = [e for e in entries if e.get("outcome") in ("tp1", "tp2", "sl", "expired")]
    if not closed:
        return {
            "total": 0, "wins": 0, "losses": 0, "expired": 0,
            "tp1_count": 0, "tp2_count": 0, "sl_count": 0,
            "win_rate": 0.0, "tp1_rate": 0.0, "tp2_rate": 0.0,
            "expected_R": 0.0, "avg_mfe": 0.0, "avg_mae": 0.0,
        }
    tp1 = sum(1 for e in closed if e["outcome"] == "tp1")
    tp2 = sum(1 for e in closed if e["outcome"] == "tp2")
    sl = sum(1 for e in closed if e["outcome"] == "sl")
    exp = sum(1 for e in closed if e["outcome"] == "expired")
    wins = tp1 + tp2

    # 期待 R（リスク 1 単位あたり何 R の期待値か）
    # tp1 = +1.33R, tp2 = +2.0R, sl = -1.0R, expired = 0R（近似）
    total_r = tp1 * (TP1_RR / SL_RR) + tp2 * (TP2_RR / SL_RR) + sl * (-1.0) + exp * 0
    expected_r = total_r / len(closed) if closed else 0

    mfes = [e["max_favorable_excursion_pct"] for e in closed if e.get("max_favorable_excursion_pct") is not None]
    maes = [e["max_adverse_excursion_pct"] for e in closed if e.get("max_adverse_excursion_pct") is not None]

    return {
        "total": len(closed),
        "wins": wins,
        "losses": sl,
        "expired": exp,
        "tp1_count": tp1,
        "tp2_count": tp2,
        "sl_count": sl,
        "win_rate": wins / len(closed) * 100 if closed else 0,
        "tp1_rate": tp1 / len(closed) * 100 if closed else 0,
        "tp2_rate": tp2 / len(closed) * 100 if closed else 0,
        "expected_R": expected_r,
        "avg_mfe": sum(mfes) / len(mfes) if mfes else 0,
        "avg_mae": sum(maes) / len(maes) if maes else 0,
    }


def group_stats(entries, key_fn):
    """key_fn(entry) でグルーピングして各グループの統計を返す"""
    groups = defaultdict(list)
    for e in entries:
        if e.get("outcome") in ("tp1", "tp2", "sl", "expired"):
            k = key_fn(e)
            if k:
                groups[k].append(e)
    return {k: calc_stats(v) for k, v in groups.items()}


def render_stat_row(label, stats, link=None):
    if stats["total"] == 0:
        return ""
    win_color = "#1a7f37" if stats["win_rate"] >= 60 else "#9a6700" if stats["win_rate"] >= 45 else "#cf222e"
    er_color = "#1a7f37" if stats["expected_R"] > 0.3 else "#9a6700" if stats["expected_R"] > 0 else "#cf222e"
    label_html = f'<a href="{link}" style="color:#0969da;text-decoration:none">{label}</a>' if link else label
    return f"""
    <tr>
      <td>{label_html}</td>
      <td style="text-align:right">{stats['total']}</td>
      <td style="text-align:right;color:{win_color};font-weight:700">{stats['win_rate']:.1f}%</td>
      <td style="text-align:right">{stats['tp1_rate']:.1f}%</td>
      <td style="text-align:right">{stats['tp2_rate']:.1f}%</td>
      <td style="text-align:right">{stats['sl_count']}</td>
      <td style="text-align:right;color:{er_color};font-weight:700">{stats['expected_R']:+.2f}R</td>
    </tr>"""


def _fmt_num(v, decimals=2, suffix=""):
    """None を "—" にフォールバックする数値フォーマッタ"""
    if v is None:
        return "—"
    try:
        return f"{v:.{decimals}f}{suffix}"
    except (ValueError, TypeError):
        return "—"


def _fmt_pct(v, decimals=2):
    """符号付き % フォーマッタ。None は "—" """
    if v is None:
        return "—"
    try:
        return f"{v:+.{decimals}f}%"
    except (ValueError, TypeError):
        return "—"


def render_recent_table(entries, limit=30):
    rows = []
    for e in sorted(entries, key=lambda x: x.get("fired_at", ""), reverse=True)[:limit]:
        outcome = e.get("outcome") or "pending"
        outcome_emoji = {
            "tp1": "✅ TP1", "tp2": "🎯 TP2", "sl": "❌ SL",
            "expired": "⏰ 期限切れ", "no_plan": "—", "pending": "⏳"
        }.get(outcome, outcome)
        outcome_color = {
            "tp1": "#1a7f37", "tp2": "#1a7f37", "sl": "#cf222e",
            "expired": "#6e7781", "no_plan": "#6e7781", "pending": "#9a6700"
        }.get(outcome, "#6e7781")

        fired = e.get("fired_at", "")[:16].replace("T", " ")
        ticker = e.get("ticker", "")
        signal_label = SIGNAL_LABELS.get(e.get("primary_signal", ""), e.get("primary_signal_label", ""))
        direction = e.get("direction", "")
        direction_short = "L" if "ロング" in (direction or "") else "S" if "ショート" in (direction or "") else "-"
        dir_color = "#1a7f37" if direction_short == "L" else "#cf222e" if direction_short == "S" else "#6e7781"

        rows.append(f"""
        <tr>
          <td style="white-space:nowrap">{fired}</td>
          <td><b>{ticker}</b></td>
          <td style="font-size:.82rem">{signal_label}</td>
          <td style="text-align:center;font-weight:700;color:{dir_color}">{direction_short}</td>
          <td style="text-align:right">{_fmt_num(e.get("entry"))}</td>
          <td style="text-align:right;color:#cf222e">{_fmt_num(e.get("stop_loss"))}</td>
          <td style="text-align:right;color:#1a7f37">{_fmt_num(e.get("take_profit_1"))}</td>
          <td style="text-align:right">{_fmt_pct(e.get("max_favorable_excursion_pct"))}</td>
          <td style="text-align:right">{_fmt_pct(e.get("max_adverse_excursion_pct"))}</td>
          <td style="color:{outcome_color};font-weight:700;white-space:nowrap">{outcome_emoji}</td>
        </tr>""")
    return "\n".join(rows)


def render_equity_curve_data(entries):
    """Chart.js 用にエクイティ推移を JSON で返す（等額 $1000 / シグナル、R:R 基準）"""
    closed = sorted([e for e in entries if e.get("outcome") in ("tp1", "tp2", "sl", "expired")],
                    key=lambda x: x.get("outcome_resolved_at", ""))
    if not closed:
        return [], []
    risk_per_trade = 100  # 1 シグナル $100 リスク
    labels, values = [], []
    equity = 1000  # 初期残高 $1000
    for e in closed:
        outcome = e.get("outcome")
        if outcome == "tp1":
            equity += risk_per_trade * (TP1_RR / SL_RR)
        elif outcome == "tp2":
            equity += risk_per_trade * (TP2_RR / SL_RR)
        elif outcome == "sl":
            equity -= risk_per_trade
        # expired は 0
        labels.append(e.get("outcome_resolved_at", "")[:10])
        values.append(round(equity, 2))
    return labels, values


def build_dashboard_section(signals, tab_id, tab_label, chart_canvas_id, note=""):
    """timeframe ごとに同じ構造のダッシュボードセクションを生成。
    note: 指定時、見出し直下に説明バナーを表示（1H=実験的データ収集の注記など）"""
    overall = calc_stats(signals)
    by_signal = group_stats(signals, lambda e: e.get("primary_signal"))
    by_ticker = group_stats(signals, lambda e: e.get("ticker"))
    by_direction = group_stats(signals, lambda e: e.get("direction"))

    def _filtered_sorted(stats_dict, min_total=1):
        return sorted(
            [(k, v) for k, v in stats_dict.items() if v["total"] >= min_total],
            key=lambda x: x[1]["win_rate"], reverse=True,
        )

    signal_rows = "\n".join(
        render_stat_row(SIGNAL_LABELS.get(k, k), v)
        for k, v in _filtered_sorted(by_signal)
    ) or '<tr><td colspan="7" style="text-align:center;color:#6e7781;padding:16px">データ蓄積中</td></tr>'
    ticker_rows = "\n".join(
        render_stat_row(k, v) for k, v in _filtered_sorted(by_ticker)
    ) or '<tr><td colspan="7" style="text-align:center;color:#6e7781;padding:16px">データ蓄積中</td></tr>'
    direction_rows = "\n".join(
        render_stat_row(k, v) for k, v in _filtered_sorted(by_direction)
    ) or '<tr><td colspan="7" style="text-align:center;color:#6e7781;padding:16px">データ蓄積中</td></tr>'
    recent_rows = render_recent_table(signals, limit=30)

    pending_count = sum(1 for e in signals if not e.get("outcome"))
    win_color = "#1a7f37" if overall["win_rate"] >= 60 else "#9a6700" if overall["win_rate"] >= 45 else "#cf222e"
    er_color = "#1a7f37" if overall["expected_R"] > 0.3 else "#9a6700" if overall["expected_R"] > 0 else "#cf222e"

    note_html = (
        f'<div style="background:#fff8e6;border:1px solid #f0c36d;border-radius:8px;'
        f'padding:10px 14px;margin:6px 0 14px;font-size:.86rem;color:#664d03;line-height:1.5">{note}</div>'
        if note else ""
    )

    return f"""
<div class="tab-pane" id="pane-{tab_id}">
  <h2>📈 全体パフォーマンス（{tab_label}）</h2>
  {note_html}
  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">確定シグナル総数</div>
      <div class="kpi-value">{overall['total']}</div>
      <div class="kpi-sub">うち未確定 {pending_count} 件</div>
    </div>
    <div class="kpi-card" style="border-left-color:{win_color}">
      <div class="kpi-label">勝率（TP1+TP2 / 全確定）</div>
      <div class="kpi-value" style="color:{win_color}">{overall['win_rate']:.1f}%</div>
      <div class="kpi-sub">勝ち {overall['wins']} / 負け {overall['losses']} / 期限切れ {overall['expired']}</div>
    </div>
    <div class="kpi-card" style="border-left-color:#1a7f37">
      <div class="kpi-label">TP2 到達率</div>
      <div class="kpi-value" style="color:#1a7f37">{overall['tp2_rate']:.1f}%</div>
      <div class="kpi-sub">R:R 1:2.0 達成</div>
    </div>
    <div class="kpi-card" style="border-left-color:{er_color}">
      <div class="kpi-label">期待 R</div>
      <div class="kpi-value" style="color:{er_color}">{overall['expected_R']:+.2f}R</div>
      <div class="kpi-sub">+0.3R 以上で安定</div>
    </div>
    <div class="kpi-card" style="border-left-color:#1a7f37">
      <div class="kpi-label">平均最大含み益</div>
      <div class="kpi-value" style="color:#1a7f37">{overall['avg_mfe']:+.2f}%</div>
      <div class="kpi-sub">MFE 指標</div>
    </div>
    <div class="kpi-card" style="border-left-color:#cf222e">
      <div class="kpi-label">平均最大含み損</div>
      <div class="kpi-value" style="color:#cf222e">{overall['avg_mae']:+.2f}%</div>
      <div class="kpi-sub">MAE 指標</div>
    </div>
  </div>

  <h2>💹 模擬エクイティカーブ</h2>
  <div class="chart-box"><canvas id="{chart_canvas_id}"></canvas></div>

  <h2>🎯 シグナル種別ブレイクダウン</h2>
  <div class="scroll-x"><table>
    <thead><tr><th>シグナル</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{signal_rows}</tbody>
  </table></div>

  <h2 style="margin-top:24px">🏷️ 銘柄ブレイクダウン</h2>
  <div class="scroll-x"><table>
    <thead><tr><th>銘柄</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{ticker_rows}</tbody>
  </table></div>

  <h2 style="margin-top:24px">📐 方向別ブレイクダウン</h2>
  <div class="scroll-x"><table>
    <thead><tr><th>方向</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{direction_rows}</tbody>
  </table></div>

  <h2 style="margin-top:24px">📒 直近 30 件のシグナル詳細</h2>
  <div class="scroll-x"><table style="font-size:.82rem">
    <thead><tr>
      <th>発火時刻</th><th>銘柄</th><th>シグナル</th><th>L/S</th>
      <th style="text-align:right">エントリー</th><th style="text-align:right">SL</th><th style="text-align:right">TP1</th>
      <th style="text-align:right">MFE</th><th style="text-align:right">MAE</th><th>結果</th>
    </tr></thead>
    <tbody>{recent_rows or '<tr><td colspan="10" style="text-align:center;color:#6e7781;padding:16px">シグナル蓄積中</td></tr>'}</tbody>
  </table></div>
</div>"""


def _parse_iso(s):
    try:
        return datetime.fromisoformat(s) if s else None
    except Exception:
        return None


def build_analytics_section(signals):
    """曜日別 / 時間帯別 / 月別 / セッション別の勝率分析タブ"""

    def _by_key(signals, key_fn):
        """key_fn(entry) でグルーピング → 各グループで勝率計算"""
        groups = defaultdict(list)
        for e in signals:
            if e.get("outcome") not in ("tp1", "tp2", "sl", "expired"):
                continue
            dt = _parse_iso(e.get("fired_at"))
            if dt is None:
                continue
            k = key_fn(e, dt)
            if k is not None:
                groups[k].append(e)
        return {k: calc_stats(v) for k, v in groups.items()}

    by_weekday = _by_key(signals, lambda e, dt: WEEKDAY_JP[dt.weekday()])
    by_session = _by_key(signals, lambda e, dt: get_time_session(dt.hour))
    by_month = _by_key(signals, lambda e, dt: f"{dt.year}-{dt.month:02d}")
    by_hour = _by_key(signals, lambda e, dt: dt.hour)

    # 曜日テーブル（月→日の固定順）
    weekday_rows = []
    for day in WEEKDAY_JP:
        stats = by_weekday.get(day)
        if stats and stats["total"] > 0:
            weekday_rows.append(render_stat_row(day + "曜", stats))
    weekday_html = "\n".join(weekday_rows) or '<tr><td colspan="7" style="text-align:center;color:#6e7781;padding:16px">データ蓄積中</td></tr>'

    # セッションテーブル（時系列固定順）
    session_rows = []
    for sess in SESSION_ORDER:
        stats = by_session.get(sess)
        if stats and stats["total"] > 0:
            session_rows.append(render_stat_row(sess, stats))
    session_html = "\n".join(session_rows) or '<tr><td colspan="7" style="text-align:center;color:#6e7781;padding:16px">データ蓄積中</td></tr>'

    # 月別テーブル（時系列ソート）
    month_rows = []
    for m in sorted(by_month.keys()):
        stats = by_month[m]
        if stats["total"] > 0:
            month_rows.append(render_stat_row(m, stats))
    month_html = "\n".join(month_rows) or '<tr><td colspan="7" style="text-align:center;color:#6e7781;padding:16px">データ蓄積中</td></tr>'

    # 時間別ヒートマップデータ（0-23 時 × 勝率）
    hour_labels = list(range(24))
    hour_win_rates = []
    hour_counts = []
    for h in hour_labels:
        s = by_hour.get(h)
        if s and s["total"] > 0:
            hour_win_rates.append(round(s["win_rate"], 1))
            hour_counts.append(s["total"])
        else:
            hour_win_rates.append(None)
            hour_counts.append(0)

    return f"""
<div class="tab-pane" id="pane-analytics">
  <h2>📅 曜日別勝率</h2>
  <div class="scroll-x"><table>
    <thead><tr><th>曜日</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{weekday_html}</tbody>
  </table></div>
  <p style="font-size:.82rem;color:#6e7781;margin-top:8px">
    💡 <b>使い方</b>: 「月曜は勝率高い、金曜は要注意」みたいな傾向が見えてきます。最低 10 件あれば信頼性高。
  </p>

  <h2 style="margin-top:32px">🕐 時間帯（セッション）別勝率</h2>
  <div class="scroll-x"><table>
    <thead><tr><th>セッション</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{session_html}</tbody>
  </table></div>
  <p style="font-size:.82rem;color:#6e7781;margin-top:8px">
    💡 <b>使い方</b>: 「東京セッションは騙し多い、NY オープンは強い」など、自分の取引時間帯を最適化できます。
  </p>

  <h2 style="margin-top:32px">📊 月別勝率</h2>
  <div class="scroll-x"><table>
    <thead><tr><th>月</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{month_html}</tbody>
  </table></div>
  <p style="font-size:.82rem;color:#6e7781;margin-top:8px">
    💡 <b>使い方</b>: 月末（例: 12 月）の勝率パターン、長期トレンドの変化が見えます。
  </p>

  <h2 style="margin-top:32px">⏱️ 時間帯ヒートマップ（24 時間）</h2>
  <div class="chart-box" style="height:280px"><canvas id="hourlyChart"></canvas></div>
  <p style="font-size:.82rem;color:#6e7781;margin-top:8px">
    💡 <b>使い方</b>: 1 時間単位で見たいときに。FOMC や ECB の発言時刻周辺で勝率が変動するパターンを発見できます。
  </p>

</div>"""


def build_quality_analysis_section(signals):
    """WS-5 + EW-6 + CS-5 統合：シグナル品質を多面的に分析するタブ

    - WS-5: 往復ビンタ防止（反転検知別 × 勝率、トレンド整合性 × 勝率）
    - EW-6: 環境スコア × 勝率（A/B/C/D、VIX 帯、ATR レジーム）
    - CS-5: 通貨強弱マトリクス（FX のみ、整合性別勝率 + 直近 30 件詳細）
    """

    # === WS-5-A: 反転検知別 ===
    def _reversal_label(e):
        wc = e.get("whipsaw_check") or {}
        if wc.get("is_reversal") is True:
            return "🔄 反転検知あり"
        if wc.get("is_reversal") is False:
            return "✅ 反転なし"
        return None
    reversal_groups = group_stats(signals, _reversal_label)

    # === WS-5-B: マルチタイムフレーム整合性別 ===
    def _trend_label(e):
        return {
            True: "✅ 順張り（上位足と一致）",
            False: "⚠️ 逆張り（上位足と逆）",
            None: "〜 中立・判定不能",
        }.get((e.get("trend_alignment") or {}).get("aligned"))
    trend_groups = group_stats(signals, _trend_label)

    # === B2: 信頼度スコア別 ===
    CONFIDENCE_LABELS = {
        "HIGH": "⭐⭐⭐ HIGH（強）",
        "MID": "⭐⭐ MID（中）",
        "LOW": "⭐ LOW（弱）",
    }
    conf_groups = group_stats(
        signals,
        lambda e: CONFIDENCE_LABELS.get((e.get("confidence") or {}).get("label")),
    )

    # === EW-6-A: 環境スコア別 ===
    env_groups = group_stats(signals, lambda e: (e.get("environment") or {}).get("env_score"))

    # === EW-6-B: VIX 帯別 ===
    def _vix_bucket(e):
        v = ((e.get("environment") or {}).get("vix") or {}).get("current")
        if v is None:
            return None
        if v < 15:
            return "VIX 低 (< 15)"
        elif v < 20:
            return "VIX 平常 (15-20)"
        elif v < 25:
            return "VIX 高め (20-25)"
        elif v < 30:
            return "VIX 警戒 (25-30)"
        else:
            return "VIX 危険 (30+)"
    vix_groups = group_stats(signals, _vix_bucket)

    # === EW-6-C: ATR レジーム別 ===
    ATR_LABELS = {"low": "🟢 低 ATR", "normal": "🟡 通常 ATR", "high": "🟠 高 ATR", "extreme": "🔴 異常 ATR"}
    atr_groups = group_stats(
        signals,
        lambda e: ATR_LABELS.get(((e.get("environment") or {}).get("atr_regime") or {}).get("regime")),
    )

    # === CS-5: 通貨強弱マトリクス（FX のみ） ===
    def _parse_fx_pair(ticker):
        """USDJPY=X → ('USD','JPY'), AUDUSD=X → ('AUD','USD')、それ以外は (None, None)"""
        if not ticker or not ticker.endswith("=X"):
            return None, None
        sym = ticker[:-2]
        if len(sym) != 6:
            return None, None
        return sym[:3], sym[3:]

    closed = [s for s in signals if s.get("outcome") in ("tp1", "tp2", "sl", "expired")]
    fx_rows = []
    for s in closed:
        base, quote = _parse_fx_pair(s.get("ticker", ""))
        if base is None:
            continue
        strengths = s.get("currency_strength") or {}
        base_s = strengths.get(base)
        quote_s = strengths.get(quote)
        if base_s is None or quote_s is None:
            continue
        direction = s.get("direction") or ""
        is_long = ("ロング" in direction) or ("買い" in direction)
        diff = base_s - quote_s
        # ロング = 買い通貨が強く、売り通貨が弱い ⇒ diff > 0 で順張り
        # ショート = 逆
        signed_diff = diff if is_long else -diff
        # 閾値 ±0.05: 現状のシグナル発火時の強弱差は ±0.1 未満が大半のため、
        # ±0.1 だと「中立」に偏る。±0.05 で順張り/逆張りの分離を確保する。
        if signed_diff > 0.05:
            alignment = "順張り"
        elif signed_diff < -0.05:
            alignment = "逆張り"
        else:
            alignment = "中立"
        fx_rows.append({
            "ticker": s.get("ticker"),
            "direction_short": "L" if is_long else "S",
            "base": base, "quote": quote,
            "base_s": base_s, "quote_s": quote_s,
            "diff": diff,
            "alignment": alignment,
            "outcome": s.get("outcome"),
            "fired_at": (s.get("fired_at") or "")[:16].replace("T", " "),
        })

    # CS-5 クロス集計
    fx_align_stats = defaultdict(lambda: defaultdict(int))
    for r in fx_rows:
        fx_align_stats[r["alignment"]][r["outcome"]] += 1

    def _fx_alignment_row(label, counts):
        total = sum(counts.values())
        if total == 0:
            return ""
        tp1 = counts.get("tp1", 0)
        tp2 = counts.get("tp2", 0)
        sl = counts.get("sl", 0)
        wins = tp1 + tp2
        wr = wins / (wins + sl) * 100 if (wins + sl) else 0
        color = "#1a7f37" if wr >= 60 else "#9a6700" if wr >= 45 else "#cf222e"
        return f"""
        <tr>
          <td><b>{label}</b></td>
          <td style="text-align:right">{total}</td>
          <td style="text-align:right">{tp1}</td>
          <td style="text-align:right">{tp2}</td>
          <td style="text-align:right">{sl}</td>
          <td style="text-align:right;color:{color};font-weight:700">{wr:.1f}%</td>
        </tr>"""

    fx_align_html = "\n".join(
        _fx_alignment_row(k, fx_align_stats.get(k, {})) for k in ("順張り", "中立", "逆張り")
    ) or '<tr><td colspan="6" style="text-align:center;color:#6e7781;padding:16px">FX シグナル蓄積中</td></tr>'

    # CS-5 直近 30 件詳細
    fx_detail_rows = []
    for r in sorted(fx_rows, key=lambda x: x["fired_at"], reverse=True)[:30]:
        outcome = r["outcome"] or "—"
        out_emoji = {"tp1": "✅ TP1", "tp2": "🎯 TP2", "sl": "❌ SL", "expired": "⏰ 期限"}.get(outcome, outcome)
        out_color = {"tp1": "#1a7f37", "tp2": "#1a7f37", "sl": "#cf222e", "expired": "#6e7781"}.get(outcome, "#6e7781")
        align_color = {"順張り": "#1a7f37", "逆張り": "#cf222e", "中立": "#6e7781"}.get(r["alignment"], "#6e7781")
        dir_color = "#1a7f37" if r["direction_short"] == "L" else "#cf222e"
        fx_detail_rows.append(f"""
        <tr>
          <td style="white-space:nowrap">{r['fired_at']}</td>
          <td><b>{r['ticker']}</b></td>
          <td style="text-align:center;font-weight:700;color:{dir_color}">{r['direction_short']}</td>
          <td style="text-align:right">{r['base']}: {r['base_s']:+.3f}</td>
          <td style="text-align:right">{r['quote']}: {r['quote_s']:+.3f}</td>
          <td style="text-align:right">{r['diff']:+.3f}</td>
          <td style="color:{align_color};font-weight:700">{r['alignment']}</td>
          <td style="color:{out_color};font-weight:700;white-space:nowrap">{out_emoji}</td>
        </tr>""")

    # 汎用テーブルレンダラ（既存の render_stat_row を流用）
    def _render_groups(groups_dict, key_order=None):
        if key_order:
            keys = [k for k in key_order if k in groups_dict]
        else:
            keys = sorted(
                groups_dict.keys(),
                key=lambda k: -(groups_dict[k].get("win_rate", 0)),
            )
        rows = []
        for k in keys:
            s = groups_dict.get(k)
            if s and s.get("total", 0) > 0:
                rows.append(render_stat_row(k, s))
        return "\n".join(rows) or '<tr><td colspan="7" style="text-align:center;color:#6e7781;padding:16px">データ蓄積中</td></tr>'

    reversal_html = _render_groups(reversal_groups, key_order=["✅ 反転なし", "🔄 反転検知あり"])
    trend_html = _render_groups(
        trend_groups,
        key_order=["✅ 順張り（上位足と一致）", "〜 中立・判定不能", "⚠️ 逆張り（上位足と逆）"],
    )
    conf_html = _render_groups(
        conf_groups,
        key_order=["⭐⭐⭐ HIGH（強）", "⭐⭐ MID（中）", "⭐ LOW（弱）"],
    )
    env_html = _render_groups(env_groups, key_order=["A", "B", "C", "D"])
    vix_html = _render_groups(
        vix_groups,
        key_order=["VIX 低 (< 15)", "VIX 平常 (15-20)", "VIX 高め (20-25)", "VIX 警戒 (25-30)", "VIX 危険 (30+)"],
    )
    atr_html = _render_groups(
        atr_groups,
        key_order=["🟢 低 ATR", "🟡 通常 ATR", "🟠 高 ATR", "🔴 異常 ATR"],
    )

    fx_detail_html = "".join(fx_detail_rows) or \
        '<tr><td colspan="8" style="text-align:center;color:#6e7781;padding:16px">FX シグナル蓄積中</td></tr>'

    return f"""
<div class="tab-pane" id="pane-quality">
  <h2>🔄 往復ビンタ防止：反転検知別 勝率（WS-5）</h2>
  <p style="font-size:.88rem;color:#57606a;margin-bottom:12px">
    💡 直近 12 時間以内に反対方向シグナルが出たケース（反転検知あり）と、なかったケースで実際の勝率に差があるかを検証します。
    反転検知ありの勝率が低ければ「反転後の見送り推奨」が有効である裏付けになります。
  </p>
  <div class="scroll-x"><table>
    <thead><tr><th>反転検知</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{reversal_html}</tbody>
  </table></div>

  <h2 style="margin-top:32px">📐 マルチタイムフレーム整合性別 勝率（WS-5）</h2>
  <p style="font-size:.88rem;color:#57606a;margin-bottom:12px">
    💡 上位足（4H シグナルなら日足、1H シグナルなら 4H）のトレンドと整合する「順張り」と、逆らう「逆張り」で勝率を比較。
    順張りが 60% を超えれば「上位足整合性チェック」が勝率向上に寄与している証拠です。
  </p>
  <div class="scroll-x"><table>
    <thead><tr><th>整合性</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{trend_html}</tbody>
  </table></div>

  <h2 style="margin-top:32px">💯 信頼度スコア別 勝率（B2）</h2>
  <p style="font-size:.88rem;color:#57606a;margin-bottom:12px">
    💡 シグナル発火時の信頼度（複数シグナル × 環境 × トレンド整合 × 反転 × FX 強弱を統合）別の勝率を集計。
    HIGH の勝率が LOW より明確に高ければ、信頼度スコアの計算ロジックが機能していることの裏付けになります。
  </p>
  <div class="scroll-x"><table>
    <thead><tr><th>信頼度</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{conf_html}</tbody>
  </table></div>

  <h2 style="margin-top:32px">🛡️ 環境警戒スコア別 勝率（EW-6）</h2>
  <p style="font-size:.88rem;color:#57606a;margin-bottom:12px">
    💡 環境スコア A（平常）→ D（取引非推奨）の各スコアで実際の勝率を検証。
    理想は <b>A &gt; B &gt; C &gt; D</b> と順序が保たれること。D が高勝率なら「警告閾値が厳しすぎる」可能性も示唆。
  </p>
  <div class="scroll-x"><table>
    <thead><tr><th>スコア</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{env_html}</tbody>
  </table></div>

  <h2 style="margin-top:32px">📊 VIX 帯別 勝率（EW-6 補足）</h2>
  <p style="font-size:.88rem;color:#57606a;margin-bottom:12px">
    💡 シグナル発火時の VIX レベル別に勝率を集計。VIX 25 超で取引推奨度を下げているのが妥当か検証できます。
  </p>
  <div class="scroll-x"><table>
    <thead><tr><th>VIX 帯</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{vix_html}</tbody>
  </table></div>

  <h2 style="margin-top:32px">⚡ ATR レジーム別 勝率（EW-6 補足）</h2>
  <p style="font-size:.88rem;color:#57606a;margin-bottom:12px">
    💡 過去 30 日平均との比率で測ったボラ環境別の勝率。3 倍超（異常 ATR）では取引推奨度を最低まで下げているのが妥当か検証。
  </p>
  <div class="scroll-x"><table>
    <thead><tr><th>レジーム</th><th style="text-align:right">確定数</th><th style="text-align:right">勝率</th>
      <th style="text-align:right">TP1率</th><th style="text-align:right">TP2率</th>
      <th style="text-align:right">SL</th><th style="text-align:right">期待 R</th></tr></thead>
    <tbody>{atr_html}</tbody>
  </table></div>

  <h2 style="margin-top:32px">💱 通貨強弱マトリクス（CS-5）</h2>
  <p style="font-size:.88rem;color:#57606a;margin-bottom:12px">
    💡 FX シグナル発火時の通貨強弱と方向の整合性を集計。<br>
    <b>順張り</b>: 強い通貨を買い・弱い通貨を売り（強弱差が ±0.05% を超え方向と一致）<br>
    <b>逆張り</b>: 弱い通貨を買い・強い通貨を売り<br>
    <b>中立</b>: 強弱差が ±0.05% 以内
  </p>
  <div class="scroll-x"><table>
    <thead><tr><th>整合性</th><th style="text-align:right">FX 確定数</th><th style="text-align:right">TP1</th>
      <th style="text-align:right">TP2</th><th style="text-align:right">SL</th><th style="text-align:right">勝率</th></tr></thead>
    <tbody>{fx_align_html}</tbody>
  </table></div>

  <h3 style="margin-top:24px">📒 FX シグナル × 通貨強弱 直近 30 件</h3>
  <div class="scroll-x"><table style="font-size:.82rem">
    <thead><tr>
      <th>発火時刻</th><th>ペア</th><th>L/S</th>
      <th style="text-align:right">買い側 通貨強弱</th><th style="text-align:right">売り側 通貨強弱</th>
      <th style="text-align:right">差</th><th>整合性</th><th>結果</th>
    </tr></thead>
    <tbody>{fx_detail_html}</tbody>
  </table></div>
</div>"""


def build_outcome_analysis_section(signals):
    """勝因 (TP1/TP2) + 敗因 (SL) を統合分析するタブ（R4 で勝因追加）。
    ⚠️ 2026-09-26 法務チェック（黒）: AI が書いた「教訓」と「再現性」の表示は公開ページに出さない
    （「積極的なエントリーやサイズアップを検討すべき」等が売買をすすめる言い方になっていた）。データは signals-log に残す。"""
    # 勝因対象: TP1/TP2 + win_analysis あり
    win_signals = [
        s for s in signals
        if s.get("outcome") in ("tp1", "tp2") and s.get("win_analysis", {}).get("ai_result")
    ]
    # 敗因対象: SL + loss_analysis あり
    sl_signals = [
        s for s in signals
        if s.get("outcome") == "sl" and s.get("loss_analysis", {}).get("ai_result")
    ]

    # 両方なければ空ページ
    if not win_signals and not sl_signals:
        return """
<div class="tab-pane" id="pane-loss">
  <h2>🔬 勝因・敗因分析</h2>
  <div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;padding:32px;text-align:center;color:#57606a">
    <div style="font-size:1.6rem;margin-bottom:8px">🌱</div>
    <div style="font-size:1rem;margin-bottom:6px">確定シグナルが蓄積されるとここに分析が表示されます</div>
    <div style="font-size:.85rem;color:#6e7781">
      ✨ <b>勝因分析</b>: TP1/TP2 到達時に AI（Gemini）が「主な要因・カテゴリ」を自動で分類<br>
      🔬 <b>敗因分析</b>: SL ヒット時に AI（Gemini）が「主な要因・カテゴリ」を自動で分類<br>
      ※ 結果が出たあとの説明の記録で、次の取引をすすめるものではありません
    </div>
  </div>
</div>"""

    # カテゴリ別集計
    cat_counts = defaultdict(int)
    for s in sl_signals:
        ai = s.get("loss_analysis", {}).get("ai_result", {})
        cat = ai.get("primary_category") or "未分類"
        cat_counts[cat] += 1

    # カテゴリ別バーチャート用データ
    cat_labels = list(cat_counts.keys())
    cat_values = [cat_counts[k] for k in cat_labels]

    # カテゴリ別テーブル
    cat_rows = []
    total_sl = len(sl_signals)
    for cat in sorted(cat_counts.keys(), key=lambda k: -cat_counts[k]):
        pct = cat_counts[cat] / total_sl * 100
        cat_rows.append(f"""
        <tr>
          <td><b>{cat}</b></td>
          <td style="text-align:right">{cat_counts[cat]}</td>
          <td style="text-align:right">{pct:.1f}%</td>
        </tr>""")

    # 直近 SL 案件詳細
    detail_cards = []
    for s in sorted(sl_signals, key=lambda x: x.get("outcome_resolved_at", ""), reverse=True)[:10]:
        ai = s.get("loss_analysis", {}).get("ai_result", {})
        vix = s.get("loss_analysis", {}).get("vix_data") or {}
        fired = s.get("fired_at", "")[:16].replace("T", " ")
        resolved = s.get("outcome_resolved_at", "")[:16].replace("T", " ")
        cat = ai.get("primary_category") or "—"
        cause = ai.get("primary_cause") or "—"
        diag = ai.get("ai_diagnosis") or "—"
        vix_html = ""
        if vix:
            vix_html = f"<span style='font-size:.82rem;color:#cf222e'>VIX: {vix.get('start')} → {vix.get('end')} ({vix.get('change_pct'):+.1f}%)</span>"

        news_html = ""
        news = s.get("loss_analysis", {}).get("news_during_holding") or []
        if news:
            news_html = "<div style='margin-top:10px;font-size:.82rem;color:#57606a'><b>期間中のニュース:</b><ul style='margin:6px 0 0 20px'>" + \
                "".join([f"<li>{n[:100]}</li>" for n in news[:3]]) + "</ul></div>"

        detail_cards.append(f"""
        <div class="loss-card">
          <div style="display:flex;justify-content:space-between;align-items:start;gap:12px;margin-bottom:8px;flex-wrap:wrap">
            <div>
              <span class="loss-cat-tag">{cat}</span>
              <b style="margin-left:8px">{s.get('asset_name')}</b>
              <span style="color:#6e7781;font-size:.85rem;margin-left:6px">({s.get('timeframe','4h').upper()})</span>
            </div>
            <div style="font-size:.78rem;color:#6e7781">
              {fired} → {resolved}
            </div>
          </div>
          <div style="font-weight:600;color:#cf222e;font-size:.95rem;margin-bottom:6px">❌ {cause}</div>
          <div style="font-size:.88rem;color:#424a53;margin-bottom:8px">{diag}</div>
          {vix_html}
          {news_html}
        </div>""")

    # === R4: 勝因セクションの構築 ===
    win_cat_counts = defaultdict(int)
    for s in win_signals:
        ai = s.get("win_analysis", {}).get("ai_result", {})
        cat = ai.get("primary_category") or "未分類"
        win_cat_counts[cat] += 1

    total_win = len(win_signals)
    win_cat_rows = []
    for cat in sorted(win_cat_counts.keys(), key=lambda k: -win_cat_counts[k]):
        pct = win_cat_counts[cat] / total_win * 100 if total_win else 0
        win_cat_rows.append(f"""
        <tr>
          <td><b>{cat}</b></td>
          <td style="text-align:right">{win_cat_counts[cat]}</td>
          <td style="text-align:right">{pct:.1f}%</td>
        </tr>""")
    win_cat_html = "".join(win_cat_rows) or '<tr><td colspan="3" style="text-align:center;color:#6e7781;padding:16px">勝因データ蓄積中</td></tr>'

    # 勝因 直近 10 件詳細カード
    win_detail_cards = []
    for s in sorted(win_signals, key=lambda x: x.get("outcome_resolved_at", ""), reverse=True)[:10]:
        ai = s.get("win_analysis", {}).get("ai_result", {})
        fired = s.get("fired_at", "")[:16].replace("T", " ")
        resolved = s.get("outcome_resolved_at", "")[:16].replace("T", " ")
        outcome_label = (s.get("outcome") or "tp1").upper()
        cat = ai.get("primary_category") or "—"
        cause = ai.get("primary_cause") or "—"
        diag = ai.get("ai_diagnosis") or "—"

        win_detail_cards.append(f"""
        <div class="win-card">
          <div style="display:flex;justify-content:space-between;align-items:start;gap:12px;margin-bottom:8px;flex-wrap:wrap">
            <div>
              <span class="win-cat-tag">{cat}</span>
              <b style="margin-left:8px">{s.get('asset_name')}</b>
              <span style="color:#6e7781;font-size:.85rem;margin-left:6px">({s.get('timeframe','4h').upper()}, {outcome_label})</span>
            </div>
            <div style="font-size:.78rem;color:#6e7781">
              {fired} → {resolved}
            </div>
          </div>
          <div style="font-weight:600;color:#1a7f37;font-size:.95rem;margin-bottom:6px">✨ {cause}</div>
          <div style="font-size:.88rem;color:#424a53;margin-bottom:8px">{diag}</div>
        </div>""")
    win_detail_html = "".join(win_detail_cards) or '<div style="color:#6e7781;padding:16px;text-align:center">勝因分析の蓄積待ち</div>'


    return f"""
<div class="tab-pane" id="pane-loss">
  <h2>🔬 勝因・敗因分析</h2>
  <p style="font-size:.92rem;color:#57606a;margin-bottom:18px">
    TP1/TP2 到達時の <b>勝因</b> と SL ヒット時の <b>敗因</b> を、AI（Gemini）が結果のあとに自動で分類した記録です。
    AI の説明は結果が出たあとの見立てで、正しいとは限りません。次の取引をすすめるものではありません。
  </p>

  <h2 style="margin-top:32px;color:#1a7f37;border-bottom-color:#1a7f37">✨ 勝因分析（TP1/TP2 到達: {total_win} 件）</h2>
  <h3 style="margin-top:20px">🏷️ カテゴリ別の集計</h3>
  <div class="scroll-x"><table>
    <thead><tr>
      <th>カテゴリ</th><th style="text-align:right">件数</th><th style="text-align:right">割合</th>
    </tr></thead>
    <tbody>{win_cat_html}</tbody>
  </table></div>

  <h3 style="margin-top:24px">📒 直近 10 件の勝因詳細</h3>
  <div>{win_detail_html}</div>

  <h2 style="margin-top:48px;color:#cf222e;border-bottom-color:#cf222e">🔬 敗因分析（SL ヒット案件: {total_sl} 件）</h2>
  <p style="font-size:.92rem;color:#57606a;margin-bottom:18px">
    SL に達したシグナルについて、AI（Gemini）が「カテゴリ・主な要因・詳細」を結果のあとに自動で分類した記録です。
  </p>

  <h3 style="margin-top:24px">📊 カテゴリ別分布</h3>
  <div class="chart-box" style="height:280px"><canvas id="lossCategoryChart"></canvas></div>

  <h3 style="margin-top:32px">🏷️ カテゴリ別の集計</h3>
  <div class="scroll-x"><table>
    <thead><tr>
      <th>カテゴリ</th><th style="text-align:right">件数</th><th style="text-align:right">割合</th>
    </tr></thead>
    <tbody>{''.join(cat_rows)}</tbody>
  </table></div>

  <h3 style="margin-top:32px">📒 直近 10 件の敗因詳細</h3>
  <div>{''.join(detail_cards)}</div>
</div>"""


#=== 🏆 エッジ番付（signal-lab 前向き検証のリーダーボード） ================
def _bz_esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _bz_filter_str(f):
    return " × ".join(f"{k}={v}" for k, v in (f or {}).items())


def _bz_kind(h):
    if h.get("kind") == "gate":
        return '<span style="color:#cf222e;font-weight:600">🛡ゲート（避ける側）</span>'
    return '<span style="color:#1a7f37;font-weight:600">⚔️エッジ（乗る側）</span>'


def _bz_money(h, signals):
    """🆕 2026-12-16 100万円の物差し（growth_yardstick.py）＝元手100万円・1回の損切り1万円で、登録後の {month・n・months…}。回数が足りなければ None"""
    try:
        import growth_yardstick as G
        return G.signal_money(h, signals)
    except Exception as e:  # noqa: BLE001 — 成績ページは4時間ごとの本番出力。この列の不具合で止めない
        print(f"  ⚠️ 100万円の1か月平均を計算できませんでした（{h.get('id')}）: {e}")
        return None


def _bz_money_cell(h):
    m = h.get("_money")
    if m is None:
        return '<td><span style="color:#8b949e">まだ少ない</span></td>'
    import growth_yardstick as G
    small = lambda t: f'<br><span style="font-size:.78rem;color:#8b949e">{t}</span>'  # noqa: E731
    span = f"{G.span(m['months'])}・{m['n']:,}回"
    short = small(span + ("＝短い（偶然で大きく動きます）" if m["months"] * 30.4375 < 90 or m["n"] < 100 else ""))
    if h.get("kind") != "gate":
        return f"<td>{G.yen(m['month'])}{short}</td>"
    tail = "避けていれば出なかった損（計算）" if m["month"] > 0 else "避けないほうが良かった（計算）"
    return f"<td>売買していたら {G.yen(-m['month'])}{small(tail)}{short}</td>"


def _bz_fwd_cells(h):
    fwd = h.get("forward") or {}
    n = fwd.get("n") or 0
    if n <= 0:
        return "<td>まだ発火なし</td><td>—</td>"
    pct = fwd.get("pct")
    avg = fwd.get("avgR")
    lo, hi = fwd.get("rci_lo"), fwd.get("rci_hi")
    pct_s = "—" if pct is None else f"{pct:.1f}%"
    if avg is None:
        avg_s = "—"
    else:
        ci = "" if lo is None or hi is None else f' <span style="font-size:.78rem;color:#8b949e">[{lo:+.2f}, {hi:+.2f}]</span>'
        color = "#1a7f37" if (lo is not None and lo > 0) else ("#cf222e" if (hi is not None and hi < 0) else "#57606a")
        avg_s = f'<span style="color:{color}">{avg:+.3f}R</span>{ci}'
    return f"<td>{fwd.get('k', 0)}/{n}（{pct_s}）</td><td>{avg_s}</td>"


# 🆕 2026-12-15 研究中の条件に当てはまるシグナルの成績（オーナー「シグナル品質トラッキングの内容も検証済みのものは外して
#   更新していってください。成績も変わってくると思うので」→「一覧を外す＋研究中の成績」）。数え方は signal_lab_tracker.active_union
#   ＝番付と同じ（登録した日より後・18銘柄・日付でまとめた95%の幅）。終わった仮説の一覧はこのページに載せず、本数とリンクだけ。
UNION_CAVEAT = ("⚠️ この数字は、成績が悪かった条件を外したあとに残った条件だけを数えたものです。外すかどうかを決めるときに同じ記録を見ているので、"
                "実力より良く見える方向にゆがみます（生き残ったものだけを見る偏り）。週ごとの表の「前 → 後」の変化も、条件を外したことによるもので、"
                "相場で成績が良くなったことを示すものではありません。番付から条件が外れたり加わったりするたびに数字は変わります。"
                "決まったルールで機械的に記録した仮想の結果で、手数料やスプレッド・価格の滑りは反映しておらず、実際の取引ではありません。"
                "これからの成績を約束するものでも、売買をすすめるものでもありません。")


def compute_union(tracker):
    """研究中の条件に当てはまるシグナルの成績（signal_lab_tracker.active_union）。作れなければ None＝その節を出さない。"""
    if not (tracker or {}).get("hypotheses"):
        return None
    try:
        import signal_lab_tracker as T
        full = T.load_log()
        return T.active_union(tracker, T.freeze_universe(full), full)
    except Exception as e:  # noqa: BLE001 — 成績ページは4時間ごとの本番出力。この節の不具合で止めない
        print(f"  ⚠️ 研究中の成績を作れませんでした: {e}")
        return None


def _u_cell(st, ci=True):
    if not st or not st.get("n"):
        return "<td>まだ無し</td>"
    rng = f' <span style="font-size:.78rem;color:#8b949e">[{st["rci_lo"]:+.2f}, {st["rci_hi"]:+.2f}]</span>' if ci else ""
    return (f'<td>{st["n"]:,}回・勝率 {st["pct"]:.1f}%・平均 <strong>{st["avgR"]:+.3f}R</strong>{rng}</td>')


def _zero_word(st):
    """95%の幅と0の関係のひとこと（数字は毎週変わるので、決まった文にしない）。"""
    lo, hi = st.get("rci_lo"), st.get("rci_hi")
    if lo is None or hi is None:
        return ""
    if lo <= 0 <= hi:
        return "平均の幅は0をまたいでいて、損益なし（0）と区別できません。"
    if lo > 0:
        return "平均の幅は0より上ですが、下の偏りがあるので、勝てると確かめた数字ではありません。"
    return "平均の幅は0より下です。"


def build_union_top(union):
    """ページの上（タブの前）に出す、研究中の成績の1行。union が無ければ空。
    2026-12-15 法務チェック：片方だけ太字にしない・95%の幅を出す・仮想で手数料の前・注意書きを同じ濃さで。"""
    if not union or not union["all"].get("n"):
        return ""
    a, b = union["all"], union["base"]
    rng = lambda st: f'（95%の幅 {st["rci_lo"]:+.2f}〜{st["rci_hi"]:+.2f}）'
    return ('<div style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:8px;padding:12px 16px;font-size:.88rem;margin:14px 0;line-height:1.7">'
            f'<b>🧪 いま研究中の条件に当てはまるシグナルの成績</b>（番付に残っている⚔️エッジ {union["n_edges"]}本・それぞれ登録した日より後だけ・{_bz_esc(union["from"])}〜）：'
            f'{a["n"]:,}回・勝率 {a["pct"]:.1f}%・1回あたり平均 {a["avgR"]:+.3f}R{rng(a)}'
            f'　／　同じ期間の全シグナル：{b["n"]:,}回・勝率 {b["pct"]:.1f}%・平均 {b["avgR"]:+.3f}R{rng(b)}'
            '　→ <a href="#banzuke">くわしくは 🏆 エッジ番付のタブ</a><br>'
            f'⚠️ {_zero_word(a)}成績の悪い条件を外したあとに残ったものだけを数えているので、実力より良く見えやすい記録です。'
            '手数料やスプレッドを引く前の、決まったルールで記録した仮想の結果で、売買をすすめるものではありません。'
            '週1回の見直しで条件が外れるたびに変わります。下のタブの成績は、外した条件も含む全シグナルの記録です。</div>')


def build_union_section(union, tracker):
    """番付のタブの中の「研究中の条件に当てはまるシグナルの成績」（時間足ごと＋週ごとの移り変わり）。"""
    if not union:
        return ""
    rows = [("全体", union["all"], union["base"])]
    try:
        import signal_lab_tracker as T
        tfs = T.UNION_TFS
    except Exception:  # noqa: BLE001
        tfs = (("4h", "4時間足"), ("1h", "1時間足"), ("1d", "日足"))
    rows += [(word, union["by_tf"][k]["all"], union["by_tf"][k]["base"]) for k, word in tfs if k in union["by_tf"]]
    body = "".join(f"<tr><td><strong>{w}</strong></td>{_u_cell(a)}{_u_cell(b)}</tr>" for w, a, b in rows)
    hist = [e for e in ((tracker or {}).get("weekly_review") or {}).get("history") or [] if e.get("union_after")]
    trend = ""
    if hist:
        tr = "".join(
            f'<tr><td>{_bz_esc(e["date"])}</td><td style="text-align:right">{len(e.get("retired") or [])}本</td>'
            f'<td>{e["union_before"]["n_edges"]}本 → {e["union_after"]["n_edges"]}本</td>'
            f'<td>{e["union_before"]["avgR"]:+.3f}R（{e["union_before"]["n"]:,}回）→ <strong>{e["union_after"]["avgR"]:+.3f}R</strong>（{e["union_after"]["n"]:,}回）</td>'
            f'<td>{e["union_after"]["base_avgR"]:+.3f}R（{e["union_after"]["base_n"]:,}回）</td></tr>'
            for e in reversed(hist))
        trend = ('<h4 style="margin:16px 0 6px">週ごとの移り変わり（週1回の見直しの前と後）</h4>'
                 '<div class="scroll-x"><table><tr><th>見直しの日</th><th>外した数</th><th>研究中の⚔️エッジ</th>'
                 '<th>当てはまるシグナルの1回あたり平均（前 → 後）</th><th>同じ期間の全シグナル</th></tr>'
                 f'{tr}</table></div>')
    return f"""
  <h3 style="margin-top:8px">📈 いま研究中の条件に当てはまるシグナルの成績</h3>
  <p style="font-size:.85rem;color:#57606a">番付に残っている（✅昇格・🟡蓄積中の）⚔️エッジ {union["n_edges"]}本のどれかに、その条件を登録した日より後に当てはまったシグナル
  （同じシグナルは1回だけ数える・✅昇格した🛡ゲート {union["n_gates"]}本に当てはまるものは除く）。比べる相手は、同じ期間（{_bz_esc(union["from"])}〜）の全シグナル。
  数え方は番付と同じ（監視18銘柄・決済済み・[ ] は95%の幅）。</p>
  <div class="scroll-x"><table><tr><th>区分</th><th>研究中の条件に当てはまる（登録後）</th><th>同じ期間の全シグナル</th></tr>{body}</table></div>
  {trend}
  <p style="font-size:.82rem;color:#bc4c00;margin:8px 0 22px">{UNION_CAVEAT}</p>"""


def build_weekly_box(tracker):
    """📅 週1回の番付の見直し（signal_lab_tracker.weekly_review の最後の回）の箱。記録が無ければ予告だけ。"""
    rec = (tracker or {}).get("weekly_review") or {}
    last = (rec.get("history") or [None])[-1]
    rule = ("毎週土曜（土曜の朝の採点が抜けた週は次の朝）に、採点中で前向き30回以上の仮説のうち、"
            "<strong>1回あたりの損益か、同じ時期のシグナル全体との差が期待と逆の向き</strong>のものを、まとめて検証済みリストへ移します"
            "（⚔️エッジは平均が0以下か全体より下／🛡ゲートは平均が0以上か全体より上）。幕内と、昇格の連続の途中のものは外しません。")
    if not last:
        body = "まだ1回も動いていません。"
    else:
        names = "、".join(_bz_esc(r.get("label") or r.get("id")) for r in last.get("retired") or [])
        body = (f"最後の見直し: <strong>{_bz_esc(last.get('date'))}</strong>／採点中（幕内を除く）{last.get('tracking_before')}本 → "
                f"検証済みへ <strong>{len(last.get('retired') or [])}本</strong> → {last.get('tracking_after')}本"
                + (f"（外したもの：{names}）" if names else "（外すものはありませんでした）"))
    return ('<div style="background:#fff8c5;border:1px solid #d4a72c66;border-radius:8px;padding:12px 16px;font-size:.88rem;margin-bottom:18px">'
            f'<strong>📅 週1回の番付の見直し</strong>　{body}<br><span style="color:#57606a">{rule}</span></div>')


def build_ended_pointer(hyps):
    """検証済みへ移した仮説は一覧を出さず、理由ごとの本数と検証中リストへのリンクだけ（2026-12-15〜）。"""
    try:
        import signal_lab_tracker as T
        parts, total = T.ended_counts(hyps)
    except Exception:  # noqa: BLE001
        parts, total = [], sum(1 for h in hyps if h.get("status") not in ("promoted", "tracking", "pending"))
    if not total:
        return ""
    detail = "・".join(f"{w} {n}本" for w, n in parts)
    return (f'<h3 style="margin-top:26px">⚰️ 検証済みへ移したもの（{total}本）</h3>'
            f'<p style="font-size:.88rem;color:#57606a">{detail}。この一覧はこのページには載せず、'
            '名前・外した理由・登録したあとの成績の数字は <a href="research-list.html">📋 検証中リスト</a> の市場ごとの'
            '「⏹ 検証済みリストへ移したもの」に残しています。一つひとつのシグナルの結果は、外した条件の分も含めて、'
            '「📥 データダウンロード」のタブの記録にすべて残っています（負けの記録も消していません）。</p>')


def build_auto_candidates(signal_n=None):
    """🤖 自動化の候補くらべ（edge_ranking.py・2026-12-16 オーナー「成績の良いものだけをエッジ番付の中で比べて」）。
    部品が無い・壊れたときは空（成績ページは4時間ごとの本番出力なので止めない）。"""
    try:
        import edge_ranking
        return edge_ranking.build_section(signal_n=signal_n)
    except Exception as e:  # noqa: BLE001
        print(f"  ⚠️ 自動化の候補くらべを作れませんでした: {e}")
        return ""


def build_banzuke_section(tracker, union=None, signals=None):
    """signal-lab-tracker.json の全仮説を番付形式で公開するタブ。
    幕内=昇格中 / 十両=ホールドアウト通過（昇格候補） / 幕下=前向き追跡中。
    終わった仮説（反証・見込みなし・入れ替え・週1回の見直し）は 2026-12-15 から一覧を出さず、本数と検証中リストへのリンクだけ。
    評価は「事前登録した日より後のデータ」だけ＝後出しの当てはめができない前向き検証。"""
    hyps = (tracker or {}).get("hypotheses") or []
    n_live = sum(1 for h in hyps if h.get("status") in ("promoted", "tracking"))
    auto = build_auto_candidates(n_live if hyps else None)
    if not hyps:
        return ('<div class="tab-pane" id="pane-banzuke"><h2>🏆 エッジ番付</h2>' + auto +
                "<p>番付データ（signal-lab-tracker.json）がまだありません。次回のワークフロー実行で表示されます。</p></div>")

    makuuchi = [h for h in hyps if h.get("status") == "promoted"]
    juryo = [h for h in hyps if h.get("status") == "tracking" and h.get("holdout_pass")]
    makushita = [h for h in hyps if h.get("status") == "tracking" and not h.get("holdout_pass")]
    _n = lambda h: (h.get("forward") or {}).get("n") or 0
    # 🆕 2026-12-16 並べる順＝100万円からの1か月平均の多い順（回数が足りないものは後ろに回数順）
    makuuchi, juryo, makushita = ([dict(h, _money=_bz_money(h, signals)) for h in g] for g in (makuuchi, juryo, makushita))
    for g in (makuuchi, juryo, makushita):
        g.sort(key=lambda h: (h["_money"] is None, -(h["_money"] or {"month": 0})["month"], -_n(h)))

    def _rows(hs, extra_fn=None):
        out = []
        for h in hs:
            extra = extra_fn(h) if extra_fn else ""
            out.append(
                "<tr>"
                f"<td><strong>{_bz_esc(h.get('label') or h.get('id'))}</strong>"
                + (f"<br><span style=\"color:#bc4c00\">{RS.WAIT_MARK}（数え直すまで使わない）</span>" if RS.promoted_waiting(h) else "")
                + f'<br><span style="font-size:.78rem;color:#8b949e">{_bz_esc(_bz_filter_str(h.get("filter")))}</span></td>'
                f"<td>{_bz_kind(h)}</td>"
                + _bz_money_cell(h)
                + _bz_fwd_cells(h)
                + extra
                + f"<td>{_bz_esc(h.get('registered_at') or '—')}</td>"
                "</tr>")
        return "\n".join(out) if out else '<tr><td colspan="7" style="color:#8b949e">該当なし</td></tr>'

    def _makuuchi_extra(h):
        st = h.get("demote_strikes") or 0
        return f'<td>{"⚠️" * st + f" {st}/2" if st else "—"}</td>'

    def _strike_extra(h):
        st = h.get("promote_strikes") or 0
        return f'<td>{"⚠️" * st if st else "—"}</td>'

    head = ("<tr><th>仮説（発火条件）</th><th>型</th><th>1か月平均（過去の計算）<br><small>元手100万円で</small></th><th>前向き 勝敗</th><th>前向き avgR [95%CI]</th>"
            "<th>警告</th><th>登録日</th></tr>")

    upd = _bz_esc((tracker or {}).get("updated_at") or "")
    # 🆕 2026-12-18 シグナル研究の幕引き（SW2・#670）＝外した本数と残りを1行で（PILLAR_PREREG.md「SW2 の幕引きの実行」）
    n_wind = sum(1 for h in hyps if h.get("retire_reason") == "winddown")
    wind = (f'<p style="font-size:.9rem;background:#fff8c5;border:1px solid #d4a72c66;border-radius:8px;padding:10px 14px;margin:0 0 12px">'
            f'🏁 <strong>シグナル研究は 2026-12-18 に幕引きしました</strong>（シグナルのメールは止め、研究日誌は 2026-12-19 から「自動売買の研究日誌」に変わりました）。'
            f'行き先が決まった {n_wind}本は検証済みリストへ移し、まだ決まっていない {n_live}本は 2027-03-31 に同じ決まりで決め直します。'
            '細かく分けて残った区画は、上の「👀 番付に入らない検証中」の SW2F で数えています。</p>') if n_wind else ""
    # 🔁 2026-12-18 見やすく：研究中の成績の表は畳む（偏りの注意書きも同じ中に入れる）
    union_body = build_union_section(union, tracker)
    union_html = (f'<details style="margin:0 0 18px"><summary style="cursor:pointer;font-weight:bold">📈 いま研究中の条件に当てはまるシグナルの成績を見る'
                  f'（⚠️ 残ったものだけを数えた、良く見えやすい数字）</summary>{union_body}</details>') if union_body else ""
    return f"""
<div class="tab-pane" id="pane-banzuke">
  <h2>🏆 エッジ番付</h2>
  {auto}
  <h3 id="signal-banzuke" style="margin-top:34px;padding-top:18px;border-top:2px solid #d0d7de">📡 サイトのシグナルの条件 — 採点中{len(makuuchi) + len(juryo) + len(makushita)}本の公開リーグ戦</h3>
  {wind}
  <div style="background:#ddf4ff;border:1px solid #54aeff66;border-radius:8px;padding:14px 16px;font-size:.9rem;margin-bottom:18px">
    ここに並ぶのは AI シグナル研究日誌が<strong>事前登録した仮説の「その後」</strong>です。
    評価に使うのは登録日より後に発火したシグナルだけ＝<strong>後出しの当てはめ（カンニング）が構造的にできない</strong>前向き検証。
    昇格も陥落も、すべて自動判定で毎日更新されます（最終更新: {upd}）。成績が期待と逆の向きのものは、週1回（土曜）まとめて検証済みリストへ移します。
    <details style="margin-top:8px"><summary style="cursor:pointer"><strong>📖 表の読み方</strong>（⚔️エッジ・🛡ゲート・R・95%CI・1か月平均）</summary>
    <span style="color:#57606a">⚔️エッジ＝その条件のシグナルに乗る価値を検証中。🛡ゲート＝その条件を<strong>避ける</strong>価値を検証中（負けやすい条件の特定も立派なエッジです）。
    R＝リスク1単位あたりの損益。avgRの95%CIが0をまたぐ間は「まだ偶然と区別できない」が正直な読み方です。<br>
    1か月平均＝元手100万円・1回の損切りで失う額を1万円にそろえ、登録したあとのシグナルを全部（1か月20回まで）売買していたらという計算（⚔️は費用を引いたあと・税金は引く前）。🛡は避ける側の条件なので、全部売買していたら減っていた額を出しています。もうけではありません。🛡は費用を入れていません。シグナルの多い月は20回ぶんに抑えるので、右の avgR とプラス・マイナスが逆になることがあります。過去の記録からの計算で、これからの成績を約束するものではありません。</span>
    </details>
  </div>
  {build_weekly_box(tracker)}
  {union_html}
  <h3>🏆 幕内（昇格中 {len(makuuchi)}本）— 検証を勝ち抜いた現役</h3>
  <p style="font-size:.85rem;color:#57606a">ホールドアウト検証を通過し、前向き成績でも生き残っている仮説。チェックポイント2連続失格（⚠️2/2）で自動的に陥落します。</p>
  <div class="scroll-x"><table>{head}{_rows(makuuchi, _makuuchi_extra)}</table></div>
  <h3 style="margin-top:26px">🌟 十両（昇格候補 {len(juryo)}本）— ホールドアウト通過・昇格待ち</h3>
  <div class="scroll-x"><table>{head}{_rows(juryo, _strike_extra)}</table></div>
  <h3 style="margin-top:26px">🌱 幕下（前向き追跡中 {len(makushita)}本）</h3>
  <p style="font-size:.85rem;color:#57606a">登録済みでデータ蓄積中の仮説。大半はここで消えます＝それが検証の正常な姿です。</p>
  <div class="scroll-x"><table>{head}{_rows(makushita, _strike_extra)}</table></div>
  {build_ended_pointer(hyps)}
  <p style="font-size:.82rem;color:#8b949e;margin-top:18px">
    ⚠️ この番付は検証の記録で、特定の取引や銘柄の売買をすすめるものではありません。成績の悪い条件を途中で外しているので、残ったものの数字は実力より良く見えます。金額は過去の記録からの計算で、これからの成績を約束するものではありません。実際のお金で売買するときは、その前に必ずデモ口座（お金を使わずに練習できる口座）で試してください。投資は自己責任です。
  </p>
</div>"""


def build_research_map_section():
    """🗺️ いま検証中のこと（research_map.py）。一覧の組み立てに失敗しても成績ページ全体は落とさない。"""
    try:
        import research_map
        return research_map.build_pane()
    except Exception as e:  # noqa: BLE001 — 成績ページは4時間ごとの本番出力。地図の不具合で止めない
        print(f"  ⚠️ 研究の地図を作れませんでした: {e}")
        return ('<div class="tab-pane" id="pane-map"><h2>🗺️ いま検証中のこと</h2>'
                "<p>一覧を作れませんでした。次回の更新で表示されます。</p></div>")


def build_html(signals, tracker=None, union=None, all_signals=None):
    # timeframe ごとに分割
    signals_4h = [s for s in signals if s.get("timeframe", "4h") == "4h"]
    signals_1h = [s for s in signals if s.get("timeframe") == "1h"]
    signals_1d = [s for s in signals if s.get("timeframe") == "1d"]

    # 4 タブそれぞれのダッシュボード
    pane_all = build_dashboard_section(
        signals, "all", "全体", "equityChartAll",
        note="ℹ️ この「全体」には、メール配信していない<strong>1H 足・日足の実験的シグナル（データ収集用）</strong>も含まれます。"
             "実際に配信しているシグナルの成績は <strong>「🕓 4H 足」タブ</strong>をご覧ください。",
    )
    pane_4h = build_dashboard_section(
        signals_4h, "4h", "4H 足のみ", "equityChart4h",
        note="✅ これがメールで配信している<strong>本番シグナル</strong>の成績です。",
    )
    pane_1h = build_dashboard_section(
        signals_1h, "1h", "1H 足のみ", "equityChart1h",
        note="⚠️ 1H 足は<strong>実験的なデータ収集用</strong>で、メール配信はしていません。"
             "ノイズが多く成績は参考値です（本番は 4H 足）。",
    )
    pane_1d = build_dashboard_section(
        signals_1d, "1d", "日足のみ", "equityChart1d",
        note="📆 日足は<strong>記録のみ（メール配信なし）</strong>のデータ収集用です（2026-06-11 開始・上位足＝週足で整合をみる検証段階）。"
             "勝率が確認できるまで配信はしません。サンプルはまだ少なめ＝参考値としてご覧ください。",
    )
    pane_analytics = build_analytics_section(signals)
    pane_quality = build_quality_analysis_section(signals)
    pane_loss = build_outcome_analysis_section(signals)
    # 仮説の採点（signal_lab_tracker）と毎日の入れ替えは、週末の発火を外す前の記録で数える＝1か月平均も同じ記録で計算する
    pane_banzuke = build_banzuke_section(tracker, union, all_signals or signals)
    union_top = build_union_top(union)   # 🆕 2026-12-15 研究中の条件に当てはまるシグナルの成績（タブの前に1行）
    pane_map = build_research_map_section()

    # 敗因カテゴリチャート用データ
    loss_cat_counts = defaultdict(int)
    for s in signals:
        if s.get("outcome") == "sl":
            ai = s.get("loss_analysis", {}).get("ai_result", {}) if s.get("loss_analysis") else {}
            cat = ai.get("primary_category") or "未分類"
            loss_cat_counts[cat] += 1
    loss_cat_labels = list(loss_cat_counts.keys())
    loss_cat_values = [loss_cat_counts[k] for k in loss_cat_labels]

    # 時間帯ヒートマップ用データ（全シグナル対象）
    def _hour_data(sigs):
        bucket = defaultdict(list)
        for e in sigs:
            if e.get("outcome") not in ("tp1", "tp2", "sl", "expired"):
                continue
            dt = _parse_iso(e.get("fired_at"))
            if dt:
                bucket[dt.hour].append(e)
        win_rates = []
        counts = []
        for h in range(24):
            s = calc_stats(bucket.get(h, []))
            win_rates.append(round(s["win_rate"], 1) if s["total"] > 0 else None)
            counts.append(s["total"])
        return win_rates, counts
    hour_win_rates, hour_counts = _hour_data(signals)

    # エクイティカーブ用データ（タブごと）
    eq_all_labels, eq_all_values = render_equity_curve_data(signals)
    eq_4h_labels, eq_4h_values = render_equity_curve_data(signals_4h)
    eq_1h_labels, eq_1h_values = render_equity_curve_data(signals_1h)
    eq_1d_labels, eq_1d_values = render_equity_curve_data(signals_1d)

    last_updated = datetime.now(JST).strftime("%Y-%m-%d %H:%M JST")
    count_all = len(signals)
    count_4h = len(signals_4h)
    count_1h = len(signals_1h)
    count_1d = len(signals_1d)

    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" type="image/png" sizes="32x32" href="favicon-32.png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  <title>📊 シグナル品質トラッキング - 時短投資ラボ</title>
  <meta name="description" content="時短投資ラボが配信する 4H テクニカルシグナルの的中率・期待 R を自動集計。登録した仮説の、その後の成績も公開。">
  <link rel="canonical" href="https://marketwatch-jp.com/track-record.html">
  <meta property="og:type" content="website">
  <meta property="og:title" content="📊 シグナル品質トラッキング - 時短投資ラボ">
  <meta property="og:description" content="4H テクニカルシグナルの的中率を完全公開。AI 投資の透明性を追求。">
  <meta property="og:url" content="https://marketwatch-jp.com/track-record.html">
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-FMVFEV7Q2E"></script>
  <script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-FMVFEV7Q2E');</script>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js" integrity="sha512-CQBWl4fJHWbryGE+Pc7UAxWMUMNMWzWxF4SQo9CgkJIN1kx6djDQZjh3Y8SZ1d+6I+1zze6Z7kHXO7q3UyZAWw==" crossorigin="anonymous" referrerpolicy="no-referrer"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Noto+Sans+JP:wght@400;500;600;700&display=swap" rel="stylesheet">
  <style>
    *{{margin:0;padding:0;box-sizing:border-box}}
    body{{font-family:'Noto Sans JP','Segoe UI','Hiragino Sans','Yu Gothic',sans-serif;background:#ffffff;color:#1f2328;min-height:100vh;line-height:1.7}}
    header{{background:linear-gradient(135deg,#f6f8fa,#ffffff);border-bottom:1px solid #d0d7de;padding:24px 32px}}
    .header-inner{{max-width:1200px;margin:0 auto}}
    .header-title{{font-size:1.6rem;font-weight:700;background:linear-gradient(90deg,#1E3A6E,#2C4F8F);-webkit-background-clip:text;-webkit-text-fill-color:transparent;background-clip:text}}
    .header-meta{{font-size:.85rem;color:#57606a;margin-top:4px}}
    main{{max-width:1200px;margin:0 auto;padding:32px 24px}}
    .nav-bar{{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;max-width:1000px;margin:0 auto 32px}}
    .nav-btn{{display:inline-flex;align-items:center;justify-content:center;gap:8px;padding:11px 20px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:10px;color:#57606a;text-decoration:none;font-size:.95rem;font-weight:600;min-width:170px;transition:all .2s}}
    .nav-btn:hover{{border-color:#0969da;color:#0969da}}
    .nav-btn.current{{background:#1E3A6E;border-color:#1E3A6E;color:#fff}}
    .breadcrumb{{font-size:.82rem;color:#57606a;margin-bottom:16px}}
    .breadcrumb a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
    .page-header{{background:#f6f8fa;border:1px solid #d0d7de;border-radius:12px;padding:28px 32px;margin-bottom:24px}}
    h1{{font-size:1.8rem;color:#1E3A6E;margin-bottom:8px}}
    h2{{font-size:1.25rem;color:#2C4F8F;margin:24px 0 14px}}
    .page-desc{{font-size:.92rem;color:#57606a}}
    .kpi-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin-bottom:32px}}
    .kpi-card{{background:#f6f8fa;border:1px solid #d0d7de;border-left:4px solid #0969da;border-radius:10px;padding:18px 22px}}
    .kpi-label{{font-size:.78rem;color:#57606a;letter-spacing:.04em;margin-bottom:6px}}
    .kpi-value{{font-size:1.8rem;font-weight:700;color:#1f2328}}
    .kpi-sub{{font-size:.75rem;color:#6e7781;margin-top:4px}}
    table{{width:100%;border-collapse:collapse;font-size:.88rem;background:#fff;border:1px solid #d0d7de;border-radius:8px;overflow:hidden}}
    table th{{background:#f6f8fa;padding:10px 12px;text-align:left;border-bottom:2px solid #d0d7de;font-size:.82rem;color:#424a53;font-weight:600}}
    table td{{padding:9px 12px;border-bottom:1px solid #eaeef2;color:#1f2328}}
    table tr:last-child td{{border-bottom:none}}
    .scroll-x{{overflow-x:auto;border:1px solid #d0d7de;border-radius:8px}}
    .scroll-x table{{border:none;border-radius:0}}
    .chart-box{{background:#fff;border:1px solid #d0d7de;border-radius:10px;padding:18px;margin-bottom:32px;height:340px}}
    .info-box{{background:#fff8c5;border-left:4px solid #d4a72c;border-radius:6px;padding:14px 18px;margin-bottom:24px;font-size:.85rem;color:#6e5d00}}
    .tab-bar{{display:flex;flex-wrap:wrap;gap:8px;margin:24px 0 18px;border-bottom:2px solid #d0d7de;padding-bottom:8px}}
    .tab-btn{{padding:9px 18px;background:#f6f8fa;border:1px solid #d0d7de;border-radius:8px 8px 0 0;font-size:.92rem;font-weight:600;color:#57606a;cursor:pointer;transition:all .15s}}
    .tab-btn:hover{{border-color:#0969da;color:#0969da}}
    .tab-btn.active{{background:#0969da;border-color:#0969da;color:#fff}}
    .tab-pane{{display:none}}
    .tab-pane.active{{display:block}}
    .dl-card{{display:block;background:#f6f8fa;border:1px solid #d0d7de;border-left:5px solid #0969da;border-radius:10px;padding:18px 22px;text-decoration:none;color:#1f2328;transition:all .2s}}
    .dl-card:hover{{border-color:#0969da;transform:translateY(-2px);box-shadow:0 4px 12px rgba(9,105,218,.15)}}
    .dl-card-icon{{font-size:1.8rem;margin-bottom:6px}}
    .dl-card-title{{font-weight:700;color:#0969da;font-size:1rem;margin-bottom:4px}}
    .dl-card-desc{{font-size:.82rem;color:#57606a;line-height:1.5}}
    .loss-card{{background:#ffffff;border:1px solid #d0d7de;border-left:5px solid #cf222e;border-radius:10px;padding:16px 20px;margin:12px 0}}
    .loss-cat-tag{{display:inline-block;background:#ffebe9;color:#cf222e;border:1px solid #cf222e;font-size:.72rem;font-weight:700;padding:3px 10px;border-radius:4px;letter-spacing:.04em}}
    .win-card{{background:#ffffff;border:1px solid #d0d7de;border-left:5px solid #1a7f37;border-radius:10px;padding:16px 20px;margin:12px 0}}
    .win-cat-tag{{display:inline-block;background:#dafbe1;color:#1a7f37;border:1px solid #1a7f37;font-size:.72rem;font-weight:700;padding:3px 10px;border-radius:4px;letter-spacing:.04em}}
    footer{{background:#f6f8fa;border-top:1px solid #d0d7de;padding:20px 32px;text-align:center;font-size:.78rem;color:#6e7781;margin-top:40px}}
    footer a{{color:#2C4F8F;text-decoration:underline;text-underline-offset:2px}}
    @media(max-width:600px){{.nav-bar{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.nav-btn{{min-width:0;width:100%;padding:10px 8px;font-size:.82rem}}.kpi-value{{font-size:1.4rem}}h1{{font-size:1.4rem}}}}
    body.dark{{background:#0d1117;color:#e6edf3}}
    body.dark [style*="background:#ddf4ff"],body.dark [style*="background:#fff8c5"],body.dark [style*="background:#dafbe1"]{{color:#1f2328}}
    body.dark header{{background:linear-gradient(135deg,#161b22,#0d1117);border-bottom-color:#30363d}}
    body.dark .header-meta{{color:#8b949e}}
    body.dark .nav-btn{{background:#161b22;border-color:#30363d;color:#8b949e}}
    body.dark .nav-btn:hover{{border-color:#58a6ff;color:#58a6ff}}
    body.dark .page-header{{background:#161b22;border-color:#30363d}}
    body.dark .page-desc{{color:#8b949e}}
    body.dark h1{{color:#79c0ff}}
    body.dark h2{{color:#79c0ff}}
    body.dark .kpi-card{{background:#161b22;border-color:#30363d}}
    body.dark .kpi-label{{color:#8b949e}}
    body.dark .kpi-value{{color:#e6edf3}}
    body.dark table{{background:#161b22;border-color:#30363d}}
    body.dark table th{{background:#0d1117;border-bottom-color:#30363d;color:#c9d1d9}}
    body.dark table td{{border-bottom-color:#21262d;color:#e6edf3}}
    body.dark .scroll-x{{border-color:#30363d}}
    body.dark .chart-box{{background:#161b22;border-color:#30363d}}
    body.dark .info-box{{background:#332700;border-left-color:#d4a72c;color:#f0d774}}
    body.dark .tab-bar{{border-bottom-color:#30363d}}
    body.dark .tab-btn{{background:#161b22;border-color:#30363d;color:#8b949e}}
    body.dark .tab-btn:hover{{border-color:#58a6ff;color:#58a6ff}}
    body.dark .tab-btn.active{{background:#1f6feb;border-color:#1f6feb;color:#fff}}
    body.dark .dl-card{{background:#161b22;border-color:#30363d;border-left-color:#58a6ff;color:#e6edf3}}
    body.dark .dl-card:hover{{border-color:#58a6ff}}
    body.dark .dl-card-title{{color:#79c0ff}}
    body.dark .dl-card-desc{{color:#8b949e}}
    body.dark .loss-card{{background:#161b22;border-color:#30363d;border-left-color:#cf222e}}
    body.dark .loss-cat-tag{{background:#3c0f10;color:#ff7b72;border-color:#cf222e}}
    body.dark .win-card{{background:#161b22;border-color:#30363d;border-left-color:#1a7f37}}
    body.dark .win-cat-tag{{background:#0a3014;color:#7ee787;border-color:#1a7f37}}
    body.dark footer{{background:#161b22;border-top-color:#30363d;color:#8b949e}}
  </style>
{FRAME_STYLE_TAG}
</head>
<body>
<button id="theme-toggle" onclick="toggleTheme()" aria-label="テーマ切替" style="position:fixed;top:16px;right:16px;width:42px;height:42px;border-radius:50%;border:1px solid #d0d7de;background:#fff;cursor:pointer;z-index:9999;box-shadow:0 2px 8px rgba(0,0,0,.1);font-size:18px;display:flex;align-items:center;justify-content:center">🌙</button>
<header>
  <div class="header-inner">
    <div class="header-title"><svg viewBox="0 0 96 96" style="width:27px;height:27px;vertical-align:-4px;margin-right:2px" aria-hidden="true"><rect x="2" y="2" width="92" height="92" rx="21" fill="#1E3A6E"/><polyline points="16,72 34,50 50,58 70,32" fill="none" stroke="#ffffff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><circle cx="74" cy="27" r="10.5" fill="#E8A317" stroke="#ffffff" stroke-width="4"/></svg> 時短投資ラボ</div>{SUBBRAND_HTML}
    <div class="header-meta">日本人投資家のためのマーケット情報サイト</div><div style="margin-top:11px;padding-top:11px;border-top:1px solid rgba(128,128,128,.22)"><div style="font-size:1.3rem;font-weight:700;color:#1E3A6E">🧪 シグナル研究</div></div>
  </div>
</header>
<main>
  <nav class="nav-bar">
    <a class="nav-btn" href="index.html">🏠 トップページ</a>
    <a class="nav-btn" href="political-feed.html">🚨 政治発言ライブ</a>
    <a class="nav-btn current" href="track-record.html">🧪 シグナル研究</a>
    <a class="nav-btn" href="calendar.html">📅 経済カレンダー</a>
    <a class="nav-btn" href="guides.html">📚 解説記事</a>
    <a class="nav-btn" href="guide-investment-books.html">📖 投資本</a>
    <a class="nav-btn" href="holdings.html">🏦 大量保有報告</a>
    <a class="nav-btn" href="market-health.html">🩺 市場健康度</a>
    <a class="nav-btn" href="hot-assets.html">🔥 出来高急増</a>
    <a class="nav-btn" href="charts.html">📈 150年チャート</a>
    <a class="nav-btn" href="youtube-summary.html">📺 YouTube要約</a>
  </nav>

  <div class="breadcrumb">
    <a href="index.html">ホーム</a> &gt; シグナル品質トラッキング
  </div>

  <div class="page-header">
    <h1>📊 シグナル品質トラッキング</h1>
    <div class="page-desc">
      時短投資ラボが配信する 4H テクニカルシグナルの的中率・期待 R を自動集計。
      AI シグナルの透明性を追求し、勝ちも負けもすべて記録しています（検証済みへ移した条件の記録は <a href="research-list.html">📋 検証中リスト</a> に残しています）。
      <span style="color:#6e7781">（最終更新: {last_updated}）</span>
    </div>
  </div>

  <div style="background:#ffebe9;border:2px solid #cf222e;border-left:6px solid #cf222e;border-radius:10px;padding:18px 22px;margin:18px 0;font-size:.93rem;color:#1f2328;line-height:1.75">
    <div style="font-weight:700;color:#cf222e;font-size:1rem;margin-bottom:8px">⚠️ 本ページに関する重要なお知らせ</div>
    <ul style="margin:6px 0 6px 22px;padding:0">
      <li>本ページの数値は過去シグナルを機械的に集計した <b>記録</b> であり、<b>将来の取引成績を保証するものではありません</b>。</li>
      <li>市場閉場中（土 07:00〜月 06:00 JST・24時間市場の暗号資産を除く）に発火したシグナルは、<b>古いレートに基づく記録のため集計から除外</b>しています（2026-07-11 導入・除外前の生データはページ下部のダウンロードに全件含まれます）。</li>
      <li>銘柄別・曜日別・時間帯別の勝率は <b>サンプル数（N）が少ないとブレが大きく、統計的信頼性は限定的</b> です（特に N&lt;10）。「勝率 100%」のような表示も同様です。</li>
      <li>本ページの「⭐⭐⭐ HIGH」等の表現は過去統計に基づく分類であり、<b>特定銘柄・時間帯への投資勧誘ではありません</b>。</li>
      <li>本ページは情報提供を目的としており、<b>投資助言ではありません</b>。<b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません</b>。投資判断はご自身の責任で行ってください。</li>
    </ul>
  </div>

  <div class="info-box">
    💡 <b>判定ルール</b>: シグナル発火後、ロングなら高値が TP1/TP2 に達したか、安値が SL に達したかをチェック。
    7 日経過してどれもヒットしなければ「期限切れ」。SL/TP は ATR(14) × 1.5/2.0/3.0 で機械算出。
    <b>R:R 期待値</b> は「リスク 1 単位あたり何倍リターンしたか」の指標で、+0.3R 以上が安定。
  </div>


  {union_top}
  <div class="tab-bar">
    <button class="tab-btn" data-tab="all">🌐 全体（{count_all}）</button>
    <button class="tab-btn active" data-tab="4h">🕓 4H 足（{count_4h}）</button>
    <button class="tab-btn" data-tab="1h">⏱️ 1H 足（{count_1h}）</button>
    <button class="tab-btn" data-tab="1d">📆 日足（{count_1d}）</button>
    <button class="tab-btn" data-tab="map">🗺️ いま検証中のこと</button>
    <button class="tab-btn" data-tab="banzuke">🏆 エッジ番付</button>
    <button class="tab-btn" data-tab="analytics">📅 時間・曜日分析</button>
    <button class="tab-btn" data-tab="quality">🧬 シグナル品質分析</button>
    <button class="tab-btn" data-tab="loss">🔬 勝因・敗因分析</button>
    <button class="tab-btn" data-tab="data">📥 データダウンロード</button>
  </div>

  {pane_all}
  {pane_4h}
  {pane_1h}
  {pane_1d}
  {pane_map}
  {pane_banzuke}
  {pane_analytics}
  {pane_quality}
  {pane_loss}

  <div class="tab-pane" id="pane-data">
    <h2>📥 生データのダウンロード</h2>
    <p style="font-size:.93rem;color:#57606a;margin-bottom:20px">
      シグナルログの生データを CSV / JSON でダウンロードできます。
      Excel / Google Sheets / Python pandas で自由に分析してください。
      <br>毎回のワークフロー実行で自動更新されています（最終更新: {last_updated}）。
    </p>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px">
      <a href="signals-log.csv" download class="dl-card">
        <div class="dl-card-icon">📊</div>
        <div class="dl-card-title">signals-log.csv</div>
        <div class="dl-card-desc">全シグナル発火履歴（曜日・時間帯フィールド付き）<br>Excel で開くだけで分析可能</div>
      </a>
      <a href="signals-log.json" download class="dl-card">
        <div class="dl-card-icon">🗃️</div>
        <div class="dl-card-title">signals-log.json</div>
        <div class="dl-card-desc">構造化生データ。プログラム処理向き</div>
      </a>
    </div>
    <h3 style="margin-top:32px">📦 月次バックアップ（GitHub Releases）</h3>
    <p style="font-size:.93rem;color:#57606a">
      毎月 1 日に snapshot を Release として公開しています。
      <a href="https://github.com/invest-ai-info/marketwatch-ai/releases" target="_blank" rel="noopener">
        過去のスナップショット一覧 →
      </a>
    </p>
    <h3 style="margin-top:24px">🛠️ 分析テンプレート（pandas）</h3>
    <pre style="background:#f6f8fa;border:1px solid #d0d7de;border-radius:8px;padding:16px;font-size:.85rem;overflow-x:auto"><code>import pandas as pd
df = pd.read_csv("https://marketwatch-jp.com/signals-log.csv")

# 曜日別勝率
df["win"] = df["outcome"].isin(["tp1", "tp2"])
df.groupby("発火_曜日")["win"].mean()

# 銘柄 × 曜日 マトリクス
df.pivot_table(values="win", index="ticker", columns="発火_曜日", aggfunc="mean")

# 月末勝率（毎月最終 3 営業日）
df["fired_at"] = pd.to_datetime(df["fired_at"])
df["is_month_end"] = df["fired_at"].dt.day >= 28
df.groupby("is_month_end")["win"].mean()</code></pre>
  </div>
</main>

<footer>
  <p>© 2026 時短投資ラボ | <a href="about.html">サイトについて</a> | <a href="privacy.html">プライバシーポリシー</a> | <a href="contact.html">お問い合わせ</a></p>
  <p style="margin-top:8px;font-size:.72rem;color:#8b949e">
    本ページの数値は yfinance の価格データを基に機械的に判定したものであり、実際の取引結果を保証するものではありません。
    投資判断は自己責任でお願いします。
  </p>
<p data-disclaimer="kinsho-v1" style="margin-top:10px;padding-top:10px;border-top:1px dashed #d0d7de;font-size:.78rem;color:#6e7781;line-height:1.6">⚠️ <b>当サイトは金融商品取引業者ではなく、投資助言・代理業の登録もしていません。</b> 本サイトの情報は投資助言ではなく、投資判断はご自身の責任で行ってください。</p>
</footer>

<script>
  // タブ切替
  function showTab(target) {{
    if (!document.getElementById(`pane-${{target}}`)) return false;
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === target));
    document.querySelectorAll('.tab-pane').forEach(p => p.classList.toggle('active', p.id === `pane-${{target}}`));
    // Chart.js は表示後に resize しないと canvas サイズが 0 のまま
    window.dispatchEvent(new Event('resize'));
    return true;
  }}
  document.querySelectorAll('.tab-btn').forEach(btn => {{
    btn.addEventListener('click', () => showTab(btn.dataset.tab));
  }});
  // 初期状態：4H 足タブ active（本番配信シグナルの成績を既定表示）。
  // track-record.html#map のようにタブ名が付いていれば、そのタブを開く（研究日誌の一覧などからの直リンク用）
  const _hashTab = () => {{ try {{ return decodeURIComponent(location.hash.slice(1)); }} catch (e) {{ return ''; }} }};
  if (!showTab(_hashTab())) document.getElementById('pane-4h').classList.add('active');
  window.addEventListener('hashchange', () => {{
    if (showTab(_hashTab())) document.querySelector('.tab-bar').scrollIntoView({{behavior: 'smooth'}});
  }});

  // エクイティカーブ生成ヘルパー
  function makeEquityChart(canvasId, labels, values, color) {{
    const el = document.getElementById(canvasId);
    if (!el) return;
    if (labels.length === 0) {{
      el.parentElement.innerHTML =
        '<div style="text-align:center;padding:60px 0;color:#6e7781">確定シグナルが揃ったらエクイティカーブが表示されます</div>';
      return;
    }}
    new Chart(el.getContext('2d'), {{
      type: 'line',
      data: {{
        labels: labels,
        datasets: [{{
          label: '模擬残高 ($1000 スタート / $100 リスク per シグナル)',
          data: values,
          borderColor: color,
          backgroundColor: color + '20',
          fill: true,
          tension: 0.2,
          pointRadius: 3,
        }}]
      }},
      options: {{
        responsive: true,
        maintainAspectRatio: false,
        plugins: {{ legend: {{ position: 'top' }} }},
        scales: {{ y: {{ ticks: {{ callback: v => '$' + v.toLocaleString() }} }} }}
      }}
    }});
  }}

  makeEquityChart('equityChartAll', {json.dumps(eq_all_labels, ensure_ascii=False)}, {json.dumps(eq_all_values)}, '#0969da');
  makeEquityChart('equityChart4h',  {json.dumps(eq_4h_labels, ensure_ascii=False)},  {json.dumps(eq_4h_values)},  '#1a7f37');
  makeEquityChart('equityChart1h',  {json.dumps(eq_1h_labels, ensure_ascii=False)},  {json.dumps(eq_1h_values)},  '#9a6700');
  makeEquityChart('equityChart1d',  {json.dumps(eq_1d_labels, ensure_ascii=False)},  {json.dumps(eq_1d_values)},  '#8250df');

  // 敗因カテゴリチャート
  (function() {{
    const catLabels = {json.dumps(loss_cat_labels, ensure_ascii=False)};
    const catValues = {json.dumps(loss_cat_values)};
    const el = document.getElementById('lossCategoryChart');
    if (!el) return;
    if (catLabels.length === 0) {{
      el.parentElement.innerHTML = '<div style="text-align:center;padding:80px 0;color:#6e7781">SL ヒット案件が蓄積されたらカテゴリ別分布が表示されます</div>';
      return;
    }}
    new Chart(el.getContext('2d'), {{
      type: 'doughnut',
      data: {{
        labels: catLabels,
        datasets: [{{
          data: catValues,
          backgroundColor: ['#cf222e', '#9a6700', '#0969da', '#1f6feb', '#6e7781', '#8250df'],
          borderWidth: 1,
        }}]
      }},
      options: {{
        responsive: true,
        maintainAspectRatio: false,
        plugins: {{ legend: {{ position: 'right' }} }}
      }}
    }});
  }})();

  // 時間帯ヒートマップ
  (function() {{
    const hourLabels = {json.dumps([f"{h:02d}時" for h in range(24)])};
    const hourWinRates = {json.dumps(hour_win_rates)};
    const hourCounts = {json.dumps(hour_counts)};
    const el = document.getElementById('hourlyChart');
    if (!el) return;
    if (hourCounts.every(c => c === 0)) {{
      el.parentElement.innerHTML = '<div style="text-align:center;padding:80px 0;color:#6e7781">確定シグナルが揃ったらヒートマップが表示されます</div>';
      return;
    }}
    new Chart(el.getContext('2d'), {{
      type: 'bar',
      data: {{
        labels: hourLabels,
        datasets: [{{
          label: '勝率 (%)',
          data: hourWinRates,
          backgroundColor: hourWinRates.map(v => v === null ? '#e6e8eb' : v >= 60 ? '#1a7f37' : v >= 45 ? '#9a6700' : '#cf222e'),
          borderColor: '#d0d7de',
          borderWidth: 1,
        }}]
      }},
      options: {{
        responsive: true,
        maintainAspectRatio: false,
        plugins: {{
          legend: {{ display: false }},
          tooltip: {{
            callbacks: {{
              afterLabel: ctx => `確定数: ${{hourCounts[ctx.dataIndex]}} 件`
            }}
          }}
        }},
        scales: {{
          y: {{ min: 0, max: 100, ticks: {{ callback: v => v + '%' }} }}
        }}
      }}
    }});
  }})();

  // ダークモードトグル
  function toggleTheme(){{
    document.body.classList.toggle('dark');
    localStorage.setItem('theme', document.body.classList.contains('dark') ? 'dark' : 'light');
    document.getElementById('theme-toggle').textContent = document.body.classList.contains('dark') ? '☀️' : '🌙';
  }}
  if (localStorage.getItem('theme') === 'dark') {{
    document.body.classList.add('dark');
    document.getElementById('theme-toggle').textContent = '☀️';
  }}
</script>
<script src="site-search.js" defer></script>
</body>
</html>
"""


def main():
    print("📊 track-record.html を生成中...")
    signals = load_json(SIGNALS_LOG_FILE)
    tracker = load_json(TRACKER_FILE) or None   # 🏆番付タブ用（Actions実行時はリポジトリ直下に必ずある）
    everything, n_all = signals, len(signals)
    signals = [s for s in signals if not is_weekend_closed_fire(s)]
    print(f"  シグナル: {len(signals)} 件（週末閉場中の発火 {n_all - len(signals)} 件を集計から除外）")

    union = compute_union(tracker)              # 🆕 2026-12-15 研究中の条件に当てはまるシグナルの成績
    html = finish_page(build_html(signals, tracker, union, everything), OUTPUT_FILE)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(html)
    size_kb = os.path.getsize(OUTPUT_FILE) / 1024
    print(f"✅ {OUTPUT_FILE} を生成 ({size_kb:.1f} KB)")
    write_research_list()


def write_research_list():
    """🆕 2026-10-07 検証中リスト（市場ごとに仕分けた公開ページ・research-list.html）を同じ回で書き出す。
    作れなくても成績ページは止めない（前回のページがそのまま残る）。"""
    try:
        import research_map
        path = research_map.write_list_page()
        print(f"✅ {path} を生成")
    except Exception as e:  # noqa: BLE001 — 成績ページは4時間ごとの本番出力。一覧の不具合で止めない
        print(f"  ⚠️ 検証中リストを作れませんでした: {e}")


if __name__ == "__main__":
    main()
