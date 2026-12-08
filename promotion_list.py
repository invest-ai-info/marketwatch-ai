# -*- coding: utf-8 -*-
"""昇格リスト（promotion-list.md）を記録から組み立てる（2026-09-30 オーナー「成績の良いものは残して…昇格リスト登録する」）。

段は3つ（決まりは PILLAR_PREREG.md「M6」）:
  🥇 前向きでもプラス（使うかどうかはオーナーが決める）＝総当たりの前向きで1000回・幅がまるごと0より上／ほかの前向きの検証の「プラスを確認」
  👀 前向きで数えている（過去の関門と MT5 の実ティックの確かめを通った）
  🔬 昇格候補（過去のデータで関門を越えた・MT5 の確かめ待ち）
落ちたものは検証済みリスト（verified_list.py）へ。

🆕 2026-11-27 検算の関門（設計書 docs/superpowers/specs/2026-11-26-result-audit-design.md）：
  使い始めの日（recheck_status.GO_LIVE）より後に合格側になり、数え直しの記録（recheck/records.json・一致100%）が
  まだ無いものは 🥇 に載せない＝「🔍 数え直し待ち」の節に出す（verified_list.py と同じ分け方＝V.split_waiting）。
  総当たりの候補は 👀・🔬 の行に「🔍 数え直し待ち」の印を付ける（MT5 の段へ進むのは screen_judge.apply_mt5 が止める）。

⚠️ メールの「昇格エッジ」（signal-lab-tracker.json の status=promoted）とは別物。ここに載っても、自動でメールや売買にはつながらない。
⚠️ 手で書かない＝記録から毎回組み立てる。GitHub 側で生成＝手元から送らない（SYNC禁忌）。

実行: python promotion_list.py   （research-lists.yml・yori-forward.yml が verified_list.py のあとに回す）
"""
import datetime as dt
import sys

import recheck_status as RS   # 🆕 2026-11-27 検算の関門（数え直すまで 🥇 に載せない）
import screen_judge as J
import verified_list as V

OUT_MD = "promotion-list.md"


def _brief_line(x):
    if not x:
        return "—"
    s = f"{x['n']}回・期待値 {V._r(x.get('mean'))}［{V._r(x.get('lo'))}〜{V._r(x.get('hi'))}］"
    if x.get("win") is not None:
        s += f"・勝率 {V._p(x['win'])}"
    return s


def render(plus, screens, now=None, waiting=(), root=None, go_live=None):
    """plus＝🥇 に載せる行（main が V.split_waiting を通した残り）。waiting＝数え直し待ちの行（🥇 に載せない）。
    総当たりの段（screens の promoted）は、ここで recheck_status.is_waiting（名前＝id・合格の日＝since）を見る。
    root・go_live はテスト用（既定＝リポジトリ直下・recheck_status.GO_LIVE）"""
    now = now or dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="minutes")

    def _wait(it):
        return RS.is_waiting(it["id"], it.get("since"), root, go_live)

    def _mark(it):
        return f"・{RS.WAIT_MARK}" if _wait(it) else ""

    items = [(s, it) for s in screens for it in s.get("promoted", [])]
    top_all = [(s, it) for s, it in items if it["stage"] == "plus"]
    top = [(s, it) for s, it in top_all if not _wait(it)]
    top_wait = [(s, it) for s, it in top_all if _wait(it)]   # 数え直し待ち＝🥇 に載せない（ふつうは apply_mt5 で止まって来ない）
    fwd = [(s, it) for s, it in items if it["stage"] == "mt5_ok"]
    cand = [(s, it) for s, it in items if it["stage"] == "candidate"]
    L = ["# 昇格リスト", "",
         f"更新: {now}（GitHub Actions が記録から組み立てる。手で書かない）。",
         "決まり（2026-09-30 オーナー）：成績の良いものをここに載せる。過去のデータで関門を越えたもの（昇格候補）→ MT5 の実ティックでも残ったもの"
         "（前向きで数えている）→ 前向きの1000回でもプラス、と段を上がる。途中で落ちたものは `verified-list.md`（検証済みリスト）へ移る。",
         "⚠️ **メールの「昇格エッジ」（シグナル研究の promoted）とは別物**。ここに載っても、自動でメールや売買にはつながらない。", "",
         V.JP_PRIVATE_NOTE, "",   # 🆕 2026-11-20 J-Quants の数で数えた研究（F1-G など）は載せない（相談メモ⑪ の D）
         "## 🥇 前向きでもプラス（使うかどうかはオーナーが決める）", ""]
    if top or plus:
        L += ["| 検証 | 決まり | 判定日 | 前向きの成績 |", "|---|---|---|---|"]
        for s, it in top:
            f = it["forward"] or {}
            L.append(f"| {it['id']}（{it['round']}） | {s['src']}・{J.describe(s, it['id'])} | {f.get('decided_on', '—')} | {_brief_line(f)} |")
        for r in plus:
            v = r["v"]
            u = r.get("unit")
            L.append(f"| {V._label(r)} | {r['title']} | {v['decided_on']} | {v['n']}回・平均 {V._num(v['mean'], u)}［{V._num(v['lo'], u)}〜{V._num(v['hi'], u)}］ |")
    else:
        L.append("- まだ無い")
    if waiting or top_wait:
        L += ["", f"## {RS.WAIT_MARK}（数え直すまで合格として使わない）", "",
              "判定は合格側になったが、別の書き方での数え直し（`recheck/RECOUNT_GUIDE.md`）がまだのもの。🥇 には載せない。", ""]
        L += [f"- {it['id']}（{it['round']}） {s['src']}・{J.describe(s, it['id'])}（候補になった日 {it.get('since', '—')}）"
              for s, it in top_wait]
        L += [f"- {V._label(r)} {r['title']}（判定日 {(r.get('v') or {}).get('decided_on', '—')}）" for r in waiting]
    L += ["", "## 👀 前向きで数えている（過去の関門と MT5 の確かめを通った・まだ決めない）", ""]
    if fwd:
        L += ["| 組み合わせ | 中身 | 過去（ふるい分け） | MT5 の実ティック | 前向き（登録より後だけ） |", "|---|---|---|---|---|"]
        for s, it in fwd:
            f = it["forward"]
            fw = f"{_brief_line(f)}（{f['n']}/{J.GOAL}回）" if f else f"0/{J.GOAL}回"
            L.append(f"| {it['id']}（{it['round']}）{_mark(it)} | {J.describe(s, it['id'])} | {_brief_line(it['screen'])} | {_brief_line(it['mt5'])} | {fw} |")
    else:
        L.append("- まだ無い")
    L += ["", "## 🔬 昇格候補（過去のデータで関門を越えた・MT5 の確かめ待ち）", ""]
    if cand:
        L += ["| 組み合わせ | 中身 | 回数 | 勝率 | 期待値 | 95％の幅 | PF | 偽薬 p |", "|---|---|---:|---:|---:|---|---:|---:|"]
        for s, it in cand:
            x = it["screen"]
            pf = "—" if x.get("pf") is None else f"{x['pf']:.2f}"
            pp = "—" if x.get("placebo_p") is None else f"{x['placebo_p']:.3f}"
            L.append(f"| {it['id']}（{it['round']}）{_mark(it)} | {J.describe(s, it['id'])} | {x['n']} | {V._p(x['win'])} | {V._r(x['mean'])} | "
                     f"{V._r(x['lo'])}〜{V._r(x['hi'])} | {pf} | {pp} |")
        L += ["", "⚠️ 数千通りから選んだので、関門を越えても偶然の当たりが混ざりうる。MT5 の実ティックと前向きで確かめるまで、売買の決まりにはしない。"]
        if any(_wait(it) for _, it in cand):
            L += ["", f"{RS.WAIT_MARK}＝{RS.GO_LIVE} より後に候補になり、数え直し（`recheck/RECOUNT_GUIDE.md`）がまだのもの。"
                      "数え直すまで MT5 の段に進めない。"]
    else:
        L.append("- まだ無い")
    L += ["", "## 数えている総当たり", ""]
    if screens:
        for s in screens:
            c = sum(rd["n_combos"] for rd in s.get("rounds", []))
            L.append(f"- {s['src']}：これまで {c:,}通り（ラウンド {'・'.join(rd['round'] for rd in s.get('rounds', []))}）")
    else:
        L.append("- まだ無い（手元で数えた記録が届くと載る）")
    L += ["", "詳しい決まりは `PILLAR_PREREG.md`「M6」。落ちたものの内訳は `verified-list.md`。", "", "---", "",
          "※ 研究の記録です。投資助言ではありません。将来の成績を約束するものではありません。"]
    return "\n".join(L) + "\n"


def main():
    _, plus, _ = V.collect()
    plus, waiting = V.split_waiting(plus)   # 🆕 2026-11-27 数え直し待ちは 🥇 に載せない（verified_list.main と同じ分け方）
    md = render(plus, V.collect_screens(), waiting=waiting)
    with open(OUT_MD, "w", encoding="utf-8") as fh:
        fh.write(md)
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
