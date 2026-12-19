# -*- coding: utf-8 -*-
"""LN5F ロンドンが上げ・米国が下げている日に、ニューヨークの14時に日経先物（CFD）を売り、次の東証の日の朝 9:00 に買い戻す形（3％の損切り付き）の前向きの記録。
2026-12-19 登録・オーナー「ロンドンだけ上げた日の形も損切りつきで前向き登録してください」。注文は出さない＝紙の上の記録だけ。

決まり（手元の LN5 の A・3％ の腕とまったく同じ・変えない）
- 東証の日 d ごとに、その前のいちばん新しい FTSE100 と S&P500 の日 n（同じ日・前の東証の日より前なら数えない）を見る
- 組＝FTSE100 の終値が前の取引日より上、かつ NY14:00 のダウ CFD が前の取引日の NY16:00 の値より下
- 入る＝NY14:00（5分の中の最初の値）に**売り**。出る＝東証の日 d の 9:00 に買い戻す。損切り＝入った値の 3％ **上**（1分足の高値が届いたら。飛び越えて始まったら始値。滑り 3円）
- 費用＝スプレッド (9.2+15.2)÷2 円＋NY17時を越えた平日ごとに 0.36円（売りの側）。値段は Dukascopy の1分足（売値）
- 決めた時刻の値が1つでも無い日（米国の短縮日など）は数えない。見るのは手じまいの 9:00 までの値だけ
- 数えるのは n が 2026-12-21 以後の日から。一度記録した日は書き換えない
- 判定は **150回で1回だけ**（1年に約34回＝約4年半）：費用後の平均がプラスで、週ごとにまとめた誤差からの片側 p < 0.05 → plus・それ以外 → stop

数え方（1分足の読み方・日付の突き合わせ・記録・判定）は london_us_forward.py（LN3F）と同じ関数を使う＝ちがうのは組・向き・時刻・費用だけ。
⚠️ 決まりは PILLAR_PREREG.md「LN5F」に固定（2つの道具を合わせた指紋が登録の文に無ければ数えない）。
⚠️ 出力 london-only-forward.json / .md は GitHub 側で生成＝手元から送らない（SYNC禁忌・積み上げた記録を持つ）。

実行: python london_only_forward.py   （Actions の london-only-forward.yml から・毎週土曜と日曜）
"""
import bisect
import hashlib
import importlib.util
import lzma
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
CODE_FILES = ("london_only_forward.py", "london_us_forward.py")
_spec = importlib.util.spec_from_file_location("_ln3f_base_for_ln5f", os.path.join(HERE, "london_us_forward.py"))
B = importlib.util.module_from_spec(_spec)      # LN3F とは別の写し（下で決まりを差し替えても、LN3F には触らない）
_spec.loader.exec_module(B)

REGISTERED = "2026-12-19"
OUT_JSON, OUT_MD, ARM = "london-only-forward.json", "london-only-forward.md", "S"
GOAL = 150
STOP = 3.0
SPREAD, SWAP = (9.2 + 15.2) / 2, 0.36      # 円・円（売り・NY17時を1回越えるごと）
TITLES = {ARM: "ロンドンが上げ・米国が下げている日に、ニューヨークの14時に日経先物を売り、次の東証の日の朝9時に買い戻す（3％の損切り付き・費用後）"}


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
    sec = text.split("\n## LN5F ")[1].split("\n## ")[0] if "\n## LN5F " in text else ""
    if code_sha()[:12] not in sec:
        raise SystemExit("🚨 登録の文（LN5F の節）に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


class Bars(B.Bars):
    """1分足の高値も持つ（売りの損切りは上側にあるため）＝[(時刻, 始, 終, 安, 高)]"""
    def day(self, sym, u):
        if (sym, u) not in self.mem:
            b = self.get(sym, u)
            if isinstance(b, str):
                raise B.NotYet(f"{sym} {u} の1分足が取れない（{b}）")
            if not b and u.weekday() < 5 and (self.today - u).days <= B.WAIT_DAYS:
                raise B.NotYet(f"{sym} {u} の1分足がまだ空")
            z = B.dt.datetime.combine(u, B.dt.time(0), B.UTC)
            self.mem[sym, u] = [(z + B.dt.timedelta(seconds=t), o / 1000, c / 1000, l / 1000, h / 1000)
                                for t, o, c, l, h, v in struct.iter_unpack(">5if", lzma.decompress(b) if b else b"") if v > 0 or h > l]
        return self.mem[sym, u]


def evaluate(p, d, x, uk, us, bars):
    """東証の日 p・d・x（続いた3日）→ (晩の日, 理由か "trade", 取引か None)"""
    kd, ks = sorted(uk), sorted(us)
    i, j = bisect.bisect_left(kd, d) - 1, bisect.bisect_left(ks, d) - 1
    n = kd[i]
    if n != ks[j] or n < p:
        return n, "英米の日が違うか、東京がもう見た晩", None
    if uk[n] <= uk[kd[i - 1]]:
        return n, "ロンドンが上げていない", None
    t0, t1 = B.at(n, 14, 0, B.NY), B.at(d, 9, 0, B.TOKYO)
    prev = B.at(ks[j - 1], 16, 0, B.NY)
    w0 = bars.between(B.DOW, prev - B.dt.timedelta(hours=4), prev)
    us_at = [B.at(n, 16, 40, B.LON), t0, B.at(n, 15, 55, B.NY)]
    w = [bars.first(B.DOW, t) for t in us_at]
    if not w0 or None in w or w0[-1][2] in w:
        return n, "ダウの値が無いか、変化なし", None
    if w[1] > w0[-1][2]:
        return n, "その時点で米国が下げていない", None
    rest = [us_at[0], us_at[2], B.at(d, 8, 45, B.TOKYO)]       # 手じまいより後の値は見ない
    e, last, *other = [bars.first(B.NK, t) for t in [t0, t1] + rest]
    if None in (e, last, *other):
        return n, "日経の値が無い時刻がある", None
    out, te, hit = last, t1, False
    level = e * (1 + STOP / 100)
    for t, o, _c, _l, high in bars.between(B.NK, t0, t1):
        if high >= level:
            out, te, hit = max(o, level), t, True
            break
    hold = (1 - last / e) * 100
    if abs(hold) > B.TOO_BIG:
        raise SystemExit(f"🚨 {d} の動きが {hold:+.1f}％＝値の誤りを疑う（何も記録しない・人が確かめる）")
    net = (1 - out / e) * 100 - (SPREAD + B.rolls(t0, te) * SWAP + B.SLIP * hit) / e * 100
    return n, "trade", {"d": d, "n": n, "x": x, "hit": hit, "r": round(net / 100, 7),
                        "hold": round((hold - (SPREAD + B.rolls(t0, t1) * SWAP) / e * 100) / 100, 7)}


def empty_state():
    return {"kind": "forward", "section": "LN5F", "registered": REGISTERED, "goal": GOAL, "unit": "pct", "stop_pct": STOP, "fwd_start": B.FWD_START,
            "titles": dict(TITLES), "progress": {ARM: 0}, "verdicts": {}, "days": [], "trades": []}


def render_md(state):
    n, v = state["progress"][ARM], state["verdicts"].get(ARM)
    return "\n".join([
        "# LN5F ロンドンが上げ・米国が下げている日の日経先物の売り・前向きの記録", "", f"- {state['titles'][ARM]}",
        f"- 登録 {state['registered']}・数えるのは {state['fwd_start']} の晩から・{GOAL}回（約4年半）で1回だけ判定", "",
        f"## いま：{n}回（見た日 {len(state['days'])}日）" + (f"・判定 {v['reason']}" if v else f"（判定まであと {max(0, GOAL - n)}回）"), "",
        "判定まで、途中の平均は出さない。紙の上の記録だけ（注文は出さない）。",
        "研究の記録で、投資助言ではありません。過去の成績は将来を約束しません。", ""])


for _k in ("OUT_JSON", "OUT_MD", "ARM", "GOAL", "STOP", "SPREAD", "SWAP", "Bars", "TITLES", "REGISTERED", "code_sha", "check_registered", "evaluate", "empty_state", "render_md"):
    setattr(B, _k, globals()[_k])
B.print = lambda x, **k: print(str(x).replace("LN3F", "LN5F"), **k)      # 画面の表示だけ
PREREG, FWD_START, ALPHA = B.PREREG, B.FWD_START, B.ALPHA
update, judge, late, main = B.update, B.judge, B.late, B.main

if __name__ == "__main__":
    main()
