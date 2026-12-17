# -*- coding: utf-8 -*-
"""NR13F 日経平均（1321.T）を、大きく高く寄った日（窓 +1％より上）で前の日の昼が下げていたら、寄りで買って大引けで売る
（損切り 0.5％）・前向きの記録（デモ＝紙の上で数えるだけ）。PILLAR_PREREG.md「NR13F」。

2026-12-17 登録・オーナー「前向きを登録する」（NR13 の ✅＝5番を、使う前にこれからの日で確かめる）。
決まりは NR13（nikkei_oc_lab.py）とまったく同じ＝分け方（features・masks）と損益（returns）は NR13 の関数をそのまま呼ぶ。
- 腕 A（判定する）：窓 +1％より上・前の日の昼が下げた・損切り 0.5％（NR13 の5番）
- 読むだけ（判定しない）：同じ日の損切りなし（安値の判定が甘い側なので並べる）
- 数えるのは **2026-12-18 以降の東証の日**だけ。日の記録は一度書いたら書き換えない（Yahoo の値段があとで変わっても）
- 判定：**50回か 2029-12-18（3年）の早いほうで1回だけ**＝費用後の平均＞0 かつ片側 p＜0.05 → ✅。3年で20回に満たなければ「判定できない」。
  25回で、95％の幅の上の端が0より下（はっきりマイナス）なら止める

⚠️ 決まりは PILLAR_PREREG.md「NR13F」と下の定数に固定。道具の指紋（このファイル＋nikkei_oc_lab.py）が登録の文に無ければ数えない。
⚠️ 出力（nikkei-oc-forward.json / .md）は GitHub 側で生成＝手元から送らない（SYNC禁忌）。積み上げた記録と判定を持つ＝古い版で上書きしない。
研究の記録で、投資助言ではありません。

実行: python nikkei_oc_forward.py   （Actions の nikkei-oc-forward.yml から平日の夕方に）
"""
import datetime as dt
import hashlib
import json
import math
import os
import sys

import numpy as np

import nikkei_oc_lab as X

HERE = os.path.dirname(os.path.abspath(__file__))
PREREG = "PILLAR_PREREG.md"
STATE, OUT_MD = "nikkei-oc-forward.json", "nikkei-oc-forward.md"
CODE_FILES = ("nikkei_oc_forward.py", "nikkei_oc_lab.py")
CID = "NR13F"
FWD_START = "2026-12-18"           # 登録（2026-12-17）の次の東証の日から
END = "2029-12-18"                 # 3年
TARGET, MIN_AT_END, INTERIM = 50, 20, 25
ALPHA = 0.05
ARM = "A"
TITLE = "日経平均（1321.T）が窓 +1％より上で寄り、前の日の昼が下げていた日に、寄りで買って大引けで売る（損切り0.5％・費用 往復0.03％）"
KEY_A = (0, 5, 2, 0, 0, 0, 0, 1)   # NR13 の形の番号（曜日 全部・窓 +1％より上・前の日の昼 下げた・…・損切り0.5％）
KEY_B = KEY_A[:-1] + (0,)          # 読むだけ：損切りなし
READY_HOUR = 17                    # その日の行は日本時間 17時より後に書く（大引け 15:30 のあと Yahoo がそろうのを待つ）


def empty_state():
    return {"kind": "forward", "study": CID, "registered": "2026-12-17", "fwd_start": FWD_START, "end": END, "unit": "pct",
            "goal": f"{TARGET}回か {END} の早いほうで1回だけ判定", "titles": {ARM: TITLE}, "verdicts": {},
            "days": {}, "trades": [], "progress": {ARM: 0}, "runs": []}


def load_state(path=STATE):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return empty_state()


def code_sha():
    h = hashlib.sha256()
    for name in CODE_FILES:
        with open(os.path.join(HERE, name), "rb") as f:
            h.update(f.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()


def check_registered(path):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        raise SystemExit(f"🚨 {path} が無い")
    if code_sha()[:12] not in text:
        raise SystemExit("🚨 登録の文に道具の指紋が無い＝登録のあとで道具が変わったか、まだ登録していない（数えない）")


def features_all(df, us):
    """NR13 の features を、期間の切り取りだけ外して呼ぶ（決まりは同じ）"""
    old = (X.FIRST, X.LAST)
    X.FIRST, X.LAST = dt.date(2000, 1, 1), dt.date(2100, 1, 1)
    try:
        return X.features(df, us)
    finally:
        X.FIRST, X.LAST = old


def add_days(st, df, us, now_jst, log=print):
    """まだ書いていない日（数え始めより後・書いてよい時刻を過ぎた日）を記録に足す。→ 足した日の数"""
    d = features_all(df, us)
    if not len(d):
        return 0
    M = X.masks(d)
    R = X.returns(d)
    sig = X.mask_of(M, KEY_A)
    today = now_jst.date()
    added = 0
    for i, ts in enumerate(d.index):
        day = ts.date()
        k = day.isoformat()
        if k < st["fwd_start"] or k in st["days"] or k > st["end"]:
            continue
        if day > today or (day == today and now_jst.hour < READY_HOUR):
            continue
        row = {"gap": round(float(d["gap"].iloc[i]), 6), "prev_day": round(float(d["prev_day"].iloc[i]), 6), "sig": bool(sig[i])}
        if sig[i]:
            row.update(o=round(float(d["o"].iloc[i]), 3), l=round(float(d["l"].iloc[i]), 3), c=round(float(d["c"].iloc[i]), 3),
                       net=round(float(R[KEY_A[-1]][i]), 6), net_nostop=round(float(R[KEY_B[-1]][i]), 6))
            st["trades"].append({"d": k, "arm": ARM, "net": row["net"], "net_nostop": row["net_nostop"]})
            log(f"  {k}：合図あり（窓 {row['gap']:+.2%}・前の日の昼 {row['prev_day']:+.2%}）→ 費用後 {row['net']:+.3%}")
        st["days"][k] = row
        added += 1
    st["trades"].sort(key=lambda t: t["d"])
    st["progress"] = {ARM: sum(1 for t in st["trades"] if t["arm"] == ARM)}
    return added


def measure(v):
    v = np.asarray(v, float)
    n = len(v)
    if n < 2:
        return {"n": n, "mean": float(v.mean()) if n else None}
    m, se = float(v.mean()), float(v.std(ddof=1) / math.sqrt(n))
    t = m / se if se > 0 else 0.0
    return {"n": n, "mean": m, "se": se, "t": t, "p": 0.5 * math.erfc(t / math.sqrt(2)),
            "lo95": m - 1.96 * se, "hi95": m + 1.96 * se, "win": float((v > 0).mean())}


def decide(st, today):
    """→ (判定の状態, 理由) か None（まだ）"""
    v = [t["net"] for t in st["trades"] if t["arm"] == ARM]
    m = measure(v)
    n = m["n"]
    if n >= INTERIM and n < TARGET and m.get("hi95") is not None and m["hi95"] < 0 and not st.get("interim_done"):
        return "stop", f"{n}回で 95％の幅の上の端が0より下（はっきりマイナス）＝途中で止める"
    if n >= INTERIM:
        st["interim_done"] = True
    at_end = today.isoformat() >= st["end"]
    if n < TARGET and not at_end:
        return None
    if n < MIN_AT_END:
        return "stop", f"3年で {n}回＝{MIN_AT_END}回に満たず判定できない"
    if m["mean"] > 0 and m["p"] < ALPHA:
        return "plus", f"費用後プラス・片側 p {m['p']:.3f}＜{ALPHA}（{n}回）"
    return "stop", f"費用後 {m['mean'] * 100:+.3f}％・片側 p {m['p']:.3f}（{n}回）"


def render_md(st, now):
    v = [t["net"] for t in st["trades"] if t["arm"] == ARM]
    vb = [t["net_nostop"] for t in st["trades"] if t["arm"] == ARM]
    m, mb = measure(v), measure(vb)
    f = lambda x: "—" if x is None else f"{x * 100:+.3f}％"  # noqa: E731
    L = [f"# {CID} 日経平均の寄り→大引けの買い（窓 +1％超・前の日の昼が下げ）・前向き（{now.strftime('%Y-%m-%d %H:%M')} JST）", "",
         "事前登録＝`PILLAR_PREREG.md`「NR13F」。紙の上で数えるだけの記録で、投資助言ではありません。過去の成績は将来を約束しません。", "",
         f"- 決まり：{TITLE}",
         f"- 数え始め {st['fwd_start']}・判定 {st['goal']}・記録した東証の日 {len(st['days'])}",
         f"- **腕 A（損切り0.5％）**：{m['n']}回・平均 {f(m.get('mean'))}" + (f"・勝率 {m['win']:.1%}・t {m['t']:.2f}" if m.get("t") is not None else ""),
         f"- 読むだけ（損切りなし）：{mb['n']}回・平均 {f(mb.get('mean'))}", ""]
    vd = st["verdicts"].get(ARM)
    if vd:
        L += [f"## 判定：{'✅' if vd['status'] == 'plus' else '✕'} {vd['reason']}（{vd['decided_on']}）", ""]
    if st["trades"]:
        L += ["## 合図の出た日", ""] + [f"- {t['d']}：費用後 {t['net'] * 100:+.3f}％（損切りなし {t['net_nostop'] * 100:+.3f}％）"
                                    for t in st["trades"][-30:]] + [""]
    return "\n".join(L) + "\n"


def save(st, now, state, out_md):
    with open(state, "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write(render_md(st, now))


def main(argv=None, now_jst=None, frames=None, state=STATE, out_md=OUT_MD, root=None):
    root = root or HERE
    check_registered(os.path.join(root, PREREG))
    now_jst = now_jst or dt.datetime.now(X.JST)
    st = load_state(state)
    if st["verdicts"].get(ARM):
        print(f"{CID} はもう判定した：{st['verdicts'][ARM]['reason']}")
        return 0
    df, us = frames if frames else (X.fetch(X.TICKER), X.fetch(X.US))
    if df is None or us is None:
        print("🚨 Yahoo から値段が取れない＝今回は何も書かない")
        return 1
    added = add_days(st, df, us, now_jst)
    res = decide(st, now_jst.date())
    if res:
        v = measure([t["net"] for t in st["trades"] if t["arm"] == ARM])
        st["verdicts"][ARM] = {"status": res[0], "decided_on": now_jst.date().isoformat(), "n": v["n"],
                               "mean": None if v.get("mean") is None else round(v["mean"] * 100, 4),
                               "lo": None if v.get("lo95") is None else round(v["lo95"] * 100, 4),
                               "hi": None if v.get("hi95") is None else round(v["hi95"] * 100, 4),
                               "t": None if v.get("t") is None else round(v["t"], 3),
                               "p": None if v.get("p") is None else round(v["p"], 5), "reason": res[1]}
    st["code_sha256"] = code_sha()
    st["generated_jst"] = now_jst.strftime("%Y-%m-%dT%H:%M+09:00")
    st["runs"] = (st.get("runs") or [])[-30:] + [{"at": st["generated_jst"], "added": added}]
    save(st, now_jst, state, out_md)
    print(f"{CID}：足した日 {added}・記録した日 {len(st['days'])}・合図 {st['progress'][ARM]}回")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
