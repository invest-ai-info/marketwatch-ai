"""検算の記録（recheck/audits.json・recheck/records.json）を研究の名前ごとに合わせる git の merge driver（2026-12-18）

なぜ: 研究ラボのワークフローはそれぞれ別の concurrency の組なので、2本が同時に終わることがある。
後から押す側は `git pull --rebase -X theirs` で自分の版のファイルを丸ごと採るので、
先に押した側が足した鍵が黙って消えた（2026-12-18 R12 rebalance-lab と R13 vix-turn-lab＝R13 の記録が消え、PR #660 で手で戻した）。

どう直す: `.gitattributes` で recheck/*.json をこの driver に回す（git が -X theirs より driver を優先する）。
ワークフローは Commit の手前で次の1行を実行して driver を登録する（登録が無いと git は黙って元の行ごとの合わせ方に戻る）:
    git config merge.recheck-json.driver "python recheck_merge.py %O %A %B"
`tests/test_recheck_merge.py` が、recheck/*.json をコミットするワークフローが全部この1行を持つかを見張る。

合わせ方（3方向・鍵ごと）:
  - 片方にしか無い鍵 → 残す（両方の新しい記録が残る）
  - 片方だけ変えた鍵 → 変えた側
  - 両方が変えた鍵 → date が新しい方。同じなら %B（rebase では今まさに載せ直している＝この実行の側。旧 -X theirs と同じ）
  - 片方が消し、もう片方が変えていない鍵 → 消す
書き方は recheck_status.put と同じ（indent=1・sort_keys・末尾改行）。読めない JSON があれば 1 で終わる＝git は衝突として止まる。

使い方（git が呼ぶ）: python recheck_merge.py BASE OURS THEIRS   → 結果を OURS に書く
"""
import json
import sys

_MISSING = object()


def _load(path):
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    if not txt.strip():
        return {}
    d = json.loads(txt)
    if not isinstance(d, dict):
        raise ValueError(f"{path}: 一番外が dict ではない")
    return d


def _date(entry):
    return str(entry.get("date", "")) if isinstance(entry, dict) else ""


def merge(base: dict, ours: dict, theirs: dict) -> dict:
    out = {}
    for key in sorted(set(base) | set(ours) | set(theirs)):
        b = base.get(key, _MISSING)
        o = ours.get(key, _MISSING)
        t = theirs.get(key, _MISSING)
        if o == t:
            v = o
        elif o == b:
            v = t
        elif t == b:
            v = o
        elif o is _MISSING:
            v = t                      # 片方が消し、もう片方が変えた → 変えた記録を残す
        elif t is _MISSING:
            v = o
        else:
            v = o if _date(o) > _date(t) else t
        if v is not _MISSING:
            out[key] = v
    return out


def dumps(d: dict) -> str:
    return json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def main(argv):
    if len(argv) != 3:
        print("使い方: python recheck_merge.py BASE OURS THEIRS", file=sys.stderr)
        return 2
    base_p, ours_p, theirs_p = argv
    try:
        base, ours, theirs = _load(base_p), _load(ours_p), _load(theirs_p)
    except (OSError, ValueError) as e:
        print(f"recheck_merge: 読めない JSON があるので合わせない（衝突として止める）: {e}", file=sys.stderr)
        return 1
    with open(ours_p, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(merge(base, ours, theirs)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
