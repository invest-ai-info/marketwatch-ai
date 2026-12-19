# -*- coding: utf-8 -*-
"""LN4F ロンドンも米国も下げている日に、ニューヨークの引け前（15:55）で日経先物（CFD）を買い、次の東証の日の朝 8:45 に売る形（3％の損切り付き）の前向きの記録。
2026-12-19 登録・オーナー「両方下げた時の形も損切り付きで前向き登録してください」。注文は出さない＝紙の上の記録だけ。

決まり（手元の LN4 の A・3％ の腕とまったく同じ・変えない）
- 東証の日 d ごとに、その前のいちばん新しい FTSE100 と S&P500 の日 n（同じ日・前の東証の日より前なら数えない）を見る
- 組＝FTSE100 の終値が前の取引日より下、かつ NY15:55 のダウ CFD が前の取引日の NY16:00 の値より下
- 入る＝NY15:55（5分の中の最初の値）に買い。出る＝d の次の東証の日 x の 8:45。損切り＝入った値の 3％ 下（1分足の安値が届いたら。飛び越えて始まったら始値。滑り 3円）
- 費用＝スプレッド (8.6+15.0)÷2 円＋NY17時を越えた平日ごとに 1.25円。値段は Dukascopy の1分足（売値）
- 決めた時刻の値が1つでも無い日（米国の短縮日など）は数えない（LN2・LN4 と同じ）
- 数えるのは n が 2026-12-21 以後の日から。一度記録した日は書き換えない
- 判定は **300回で1回だけ**（1年に約64回＝約5年）：費用後の平均がプラスで、週ごとにまとめた誤差からの片側 p < 0.05 → plus・それ以外 → stop

数え方（1分足の読み方・日付の突き合わせ・記録・判定）は london_us_forward.py（LN3F）と同じ関数を使う＝ちがうのは組・入る時刻・スプレッド・回数だけ。
⚠️ 決まりは PILLAR_PREREG.md「LN4F」に固定（2つの道具を合わせた指紋が登録の文に無ければ数えない）。
⚠️ 出力 both-down-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python both_down_forward.py   （Actions の both-down-forward.yml から・毎週土曜と日曜）
"""
import bisect
import hashlib
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CODE_FILES = ("both_down_forward.py", "london_us_forward.py")
_spec = importlib.util.spec_from_file_location("_ln3f_base_for_ln4f", os.path.join(HERE, "london_us_forward.py"))
B = importlib.util.module_from_spec(_spec)      # LN3F とは別の写し（下で決まりを差し替えても、LN3F には触らない）
_spec.loader.exec_module(B)

REGISTERED = "2026-12-19"
OUT_JSON, OUT_MD, ARM = "both-down-forward.json", "both-down-forward.md", "D"
GOAL = 300
STOP = 3.0
SPREAD = (8.6 + 15.0) / 2
TITLES = {ARM: "ロンドンも米国も下げている日に、ニューヨークの引け前で日経先物を買い、次の東証の日の朝8時45分に売る（3％の損切り付き・費用後）"}


def code_sha():
    h = hashlib.sha256()
    for p in CODE_FILES:
        with open(os.path.join(HERE, p), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path):
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    sec = text.split("\n## LN4F ")[1].split("\n## ")[0] if "\n## LN4F " in text else ""
    if code_sha()[:12] not in sec:
        raise SystemExit("🚨 登録の文（LN4F の節）に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def evaluate(p, d, x, uk, us, bars):
    """東証の日 p・d・x（続いた3日）→ (晩の日, 理由か "trade", 取引か None)"""
    kd, ks = sorted(uk), sorted(us)
    i, j = bisect.bisect_left(kd, d) - 1, bisect.bisect_left(ks, d) - 1
    n = kd[i]
    if n != ks[j] or n < p:
        return n, "英米の日が違うか、東京がもう見た晩", None
    if uk[n] >= uk[kd[i - 1]]:
        return n, "ロンドンが下げていない", None
    t0, t1 = B.at(n, 15, 55, B.NY), B.at(x, 8, 45, B.TOKYO)
    prev = B.at(ks[j - 1], 16, 0, B.NY)
    w0 = bars.between(B.DOW, prev - B.dt.timedelta(hours=4), prev)
    us_at = [B.at(n, 16, 40, B.LON), B.at(n, 14, 0, B.NY), t0]
    w = [bars.first(B.DOW, t) for t in us_at]
    if not w0 or None in w or w0[-1][2] in w:
        return n, "ダウの値が無いか、変化なし", None
    if w[2] > w0[-1][2]:
        return n, "その時点で米国が下げていない", None
    mid = us_at[:2] + [B.at(d, h, m, B.TOKYO) for h, m in ((8, 45), (9, 0), (9, 30), (11, 30), (12, 30), (15, 40))]
    e, *rest, last = [bars.first(B.NK, t) for t in [t0] + mid + [t1]]
    if None in (e, last, *rest):
        return n, "日経の値が無い時刻がある", None
    out, te, hit = last, t1, False
    level = e * (1 - STOP / 100)
    for t, o, _c, low in bars.between(B.NK, t0, t1):
        if low <= level:
            out, te, hit = min(o, level), t, True
            break
    hold = (last / e - 1) * 100
    if abs(hold) > B.TOO_BIG:
        raise SystemExit(f"🚨 {d} の動きが {hold:+.1f}％＝値の誤りを疑う（何も記録しない・人が確かめる）")
    net = (out / e - 1) * 100 - (SPREAD + B.rolls(t0, te) * B.SWAP + B.SLIP * hit) / e * 100
    return n, "trade", {"d": d, "n": n, "x": x, "hit": hit, "r": round(net / 100, 7),
                        "hold": round((hold - (SPREAD + B.rolls(t0, t1) * B.SWAP) / e * 100) / 100, 7)}


def empty_state():
    return {"kind": "forward", "section": "LN4F", "registered": REGISTERED, "goal": GOAL, "unit": "pct", "stop_pct": STOP, "fwd_start": B.FWD_START,
            "titles": dict(TITLES), "progress": {ARM: 0}, "verdicts": {}, "days": [], "trades": []}


def render_md(state):
    n, v = state["progress"][ARM], state["verdicts"].get(ARM)
    return "\n".join([
        "# LN4F ロンドンも米国も下げている日の日経先物の買い・前向きの記録", "", f"- {state['titles'][ARM]}",
        f"- 登録 {state['registered']}・数えるのは {state['fwd_start']} の晩から・{GOAL}回（約5年）で1回だけ判定", "",
        f"## いま：{n}回（見た日 {len(state['days'])}日）" + (f"・判定 {v['reason']}" if v else f"（判定まであと {max(0, GOAL - n)}回）"), "",
        "判定まで、途中の平均は出さない。紙の上の記録だけ（注文は出さない）。",
        "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", ""])


for _k in ("OUT_JSON", "OUT_MD", "ARM", "GOAL", "STOP", "SPREAD", "TITLES", "REGISTERED", "code_sha", "check_registered", "evaluate", "empty_state", "render_md"):
    setattr(B, _k, globals()[_k])
B.print = lambda x, **k: print(str(x).replace("LN3F", "LN4F"), **k)      # 画面の表示だけ
PREREG, FWD_START, ALPHA = B.PREREG, B.FWD_START, B.ALPHA
update, judge, late, main, Bars = B.update, B.judge, B.late, B.main, B.Bars

if __name__ == "__main__":
    main()
