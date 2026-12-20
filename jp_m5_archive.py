# -*- coding: utf-8 -*-
"""日本株の5分足の保管庫（60日より前を失わないために貯め続ける）。2026-12-20 オーナー
「9時から9時30分までのデータ…検証できなければ明日から蓄積していってどういう動きをするのか検証していって」。

Yahoo の5分足は直近約60日しか取れない。研究ラボの値段の置き場（`jp_bars`・jp-bars-cache）は都度60日を取り直すだけで、
それより前の朝は消えていた。ここで **平日の引けのあとに東証の全上場（約3,700）の5分足60日を取り、前の保管庫に足して保存**する。

- 置き方：`jp_bars` と同じ「銘柄の番号（int32）・時刻（秒・int64）・始高安終出来高（float32）」＋銘柄の一覧
- 足し方：新しく取った (銘柄, 日) はまるごと新しい方で置き換える（最近の分割の直しは新しい方が正しい）。保管庫にしか無い日はそのまま残す
- 🛡️ **縮めない**：前の保管庫にあった日が新しい保管庫から消えるなら止める。保管庫が見つからないのに状態ファイルが「貯めた日がある」と言うなら止める
  （キャッシュの戻しの失敗で60日だけの保管庫に置き換え、古い分を消してしまう事故を防ぐ）
- ⚠️ 株式分割：60日より前の足は取った時点の単位のまま。使う側で日足の終値と比べて直す（`scale_to_daily`）
- ⚠️ リポジトリには値段を入れない（Pages で配信されてしまう）。値段は actions/cache と artifact だけ。
  リポジトリに入れるのは状態ファイル `jp-5m-archive.json`（日数・銘柄数・本数だけ＝値段なし・GitHub 側生成＝push 禁止）

使い方（Actions の jp-5m-archive.yml から）:
  python jp_m5_archive.py fetch --shard 0 --of 8 --out part-0.npz
  python jp_m5_archive.py merge --archive jp5m/jp5m.npz --out jp5m/jp5m.npz --status jp-5m-archive.json parts/part-*.npz
ラボ側:  import jp_m5_archive as A;  arc = A.load("jp5m/jp5m.npz");  arc.by_day("7203")  → {日付: [(時刻, 始, 高, 安, 終, 出来高)]}
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import time

import numpy as np

JST = dt.timezone(dt.timedelta(hours=9))
RANGES = ("60d", "1mo")
STATUS = "jp-5m-archive.json"
FULL_DAY_MIN_CODES = 500          # この数以上の銘柄の足がある日を「そろった日」と数える


# ════════════════════ 取る ════════════════════

def pack(rows_by_code, codes):
    """{code: [(datetime, o, h, l, c, v)]} → (銘柄番号 int32, 時刻 int64, 値 float32[n,5])"""
    idx, ts, vals = [], [], []
    for i, code in enumerate(codes):
        rows = rows_by_code.get(code) or []
        if not rows:
            continue
        idx.append(np.full(len(rows), i, np.int32))
        ts.append(np.fromiter((int(r[0].timestamp()) for r in rows), np.int64, len(rows)))
        vals.append(np.array([r[1:6] for r in rows], np.float32))
    if not idx:
        return np.zeros(0, np.int32), np.zeros(0, np.int64), np.zeros((0, 5), np.float32)
    return np.concatenate(idx), np.concatenate(ts), np.vstack(vals)


def fetch_shard(codes, fetch, pause=0.03):
    got, missing = {}, []
    for n, code in enumerate(codes):
        rows = None
        for rg in RANGES:
            rows = fetch(code, "5m", rg)
            if rows:
                break
        if rows:
            got[code] = rows
        else:
            missing.append(code)
        if (n + 1) % 100 == 0:
            print(f"  ...{n + 1}/{len(codes)}", flush=True)
        time.sleep(pause)
    ci, t, v = pack(got, codes)
    return {"codes": np.array(codes), "code": ci, "t": t, "v": v, "missing": json.dumps(missing)}


# ════════════════════ 足す ════════════════════

def _day(t):
    """秒 → JST の日の番号"""
    return (np.asarray(t, np.int64) + 9 * 3600) // 86400


def merge(archive, parts):
    """archive（dict か None）と parts（dict のリスト）→ 新しい保管庫（dict）。新しく取った (銘柄, 日) は新しい方で置き換える"""
    srcs = ([archive] if archive is not None else []) + list(parts)
    codes = sorted({str(c) for s in srcs for c in s["codes"]})
    pos = {c: i for i, c in enumerate(codes)}

    def remap(s):
        local = np.array([pos[str(c)] for c in s["codes"]], np.int32)
        return (local[s["code"]] if len(s["code"]) else np.zeros(0, np.int32)), s["t"].astype(np.int64), s["v"].astype(np.float32)

    new = [remap(p) for p in parts]
    nc = np.concatenate([x[0] for x in new]) if new else np.zeros(0, np.int32)
    nt = np.concatenate([x[1] for x in new]) if new else np.zeros(0, np.int64)
    nv = np.vstack([x[2] for x in new]) if new else np.zeros((0, 5), np.float32)
    if archive is not None:
        ac, at, av = remap(archive)
        new_keys = np.unique(nc.astype(np.int64) * 100000 + _day(nt))
        keep = ~np.isin(ac.astype(np.int64) * 100000 + _day(at), new_keys)
        ac, at, av = ac[keep], at[keep], av[keep]
        ci, ts, vs = np.concatenate([ac, nc]), np.concatenate([at, nt]), np.vstack([av, nv])
    else:
        ci, ts, vs = nc, nt, nv
    order = np.lexsort((ts, ci))
    ci, ts, vs = ci[order], ts[order], vs[order]
    if len(ci):                                   # 同じ銘柄・同じ時刻は1本だけ
        dup = np.r_[False, (ci[1:] == ci[:-1]) & (ts[1:] == ts[:-1])]
        ci, ts, vs = ci[~dup], ts[~dup], vs[~dup]
    return {"codes": np.array(codes), "code": ci.astype(np.int32), "t": ts, "v": vs}


def full_days(arc, min_codes=FULL_DAY_MIN_CODES):
    """そろった日（min_codes 以上の銘柄の足がある日）の日付の一覧"""
    if not len(arc["t"]):
        return []
    d = _day(arc["t"])
    key = np.unique(arc["code"].astype(np.int64) * 100000 + d)
    days, n = np.unique(key % 100000, return_counts=True)
    return [dt.date(1970, 1, 1) + dt.timedelta(days=int(x)) for x in days[n >= min_codes]]


def guard(old, new, prev_status):
    """縮めない検査。問題があれば理由の文、なければ None"""
    if old is None:
        if prev_status and prev_status.get("n_days", 0) > 0:
            return f"保管庫が見つからないのに、状態ファイルは {prev_status['n_days']} 日分あると言っている（キャッシュの戻しの失敗？）＝上書きしない"
        return None
    lost = sorted(set(full_days(old)) - set(full_days(new)))
    if lost:
        return f"前の保管庫にあった {len(lost)} 日（{lost[0]}〜{lost[-1]}）が新しい保管庫で欠ける＝上書きしない"
    return None


def status(arc, size_mb, added, prev_status=None):
    days = full_days(arc)
    return {"updated_at": dt.datetime.now(JST).isoformat(timespec="minutes"),
            "first_day": days[0].isoformat() if days else None, "last_day": days[-1].isoformat() if days else None,
            "n_days": len(days), "n_codes": int(len(np.unique(arc["code"]))) if len(arc["code"]) else 0,
            "n_bars": int(len(arc["t"])), "size_mb": round(size_mb, 1), "days_added": [d.isoformat() for d in added],
            "note": "日本株の5分足の保管庫（値段は actions/cache の jp5m-archive-*。ここには数だけ）。jp_m5_archive.py"}


# ════════════════════ 読む ════════════════════

class Archive:
    def __init__(self, path):
        z = np.load(path, allow_pickle=False)
        self.codes = [str(c) for c in z["codes"]]
        self.pos = {c: i for i, c in enumerate(self.codes)}
        self.ci, self.t, self.v = z["code"], z["t"], z["v"]
        self.starts = np.searchsorted(self.ci, np.arange(len(self.codes) + 1))

    def rows(self, code):
        if code not in self.pos:
            return []
        a, b = self.starts[self.pos[code]], self.starts[self.pos[code] + 1]
        return [(dt.datetime.fromtimestamp(int(t), JST), *map(float, v)) for t, v in zip(self.t[a:b], self.v[a:b])]

    def by_day(self, code):
        out = {}
        for r in self.rows(code):
            out.setdefault(r[0].date().isoformat(), []).append(r)
        return out


def load(path):
    return Archive(path)


def scale_to_daily(day_bars, daily_close):
    """その日の5分足を、日足（分割を直した値）の終値に合わせて直す。終値の比が 1.5倍超・1/1.5 未満のとき（分割の切れ目）だけ"""
    if not day_bars or not daily_close:
        return day_bars
    last = day_bars[-1][4]
    if not last:
        return day_bars
    k = daily_close / last
    if 1 / 1.5 <= k <= 1.5:
        return day_bars
    return [(t, o * k, h * k, lo * k, c * k, v / k) for t, o, h, lo, c, v in day_bars]


# ════════════════════ コマンド ════════════════════

def _npz(path):
    return dict(np.load(path, allow_pickle=False))


def main(argv):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("--shard", type=int, required=True)
    f.add_argument("--of", type=int, required=True)
    f.add_argument("--out", required=True)
    m = sub.add_parser("merge")
    m.add_argument("--archive", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--status", default=STATUS)
    m.add_argument("parts", nargs="+")
    args = ap.parse_args(argv)
    if args.cmd == "fetch":
        import build_jp_highs as H
        import jp_bars
        import yori_lab as Y
        stocks, _ = H.load_universe()
        codes = jp_bars.shard_codes(stocks, args.shard, args.of)
        print(f"台 {args.shard}/{args.of}：{len(codes)}銘柄")
        out = fetch_shard(codes, Y.fetch_chart)
        np.savez_compressed(args.out, **out)
        print(f"保存 {args.out}：{len(out['t']):,}本・取れなかった {len(json.loads(out['missing']))}銘柄")
        return 0
    prev = json.load(open(args.status, encoding="utf-8")) if os.path.exists(args.status) else None
    old = _npz(args.archive) if os.path.exists(args.archive) else None
    paths = sorted(p for pat in args.parts for p in glob.glob(pat))
    parts = [_npz(p) for p in paths]
    new = merge(old, parts)
    why = guard(old, new, prev)
    if why:
        print(f"🛑 {why}")
        return 1
    added = sorted(set(full_days(new)) - set(full_days(old) if old is not None else []))
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    tmp = args.out + ".tmp.npz"
    np.savez_compressed(tmp, **new)
    os.replace(tmp, args.out)
    st = status(new, os.path.getsize(args.out) / 1e6, added, prev)
    with open(args.status, "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
    print(f"保管庫 {args.out}：{st['n_days']}日（{st['first_day']}〜{st['last_day']}）・{st['n_codes']}銘柄・"
          f"{st['n_bars']:,}本・{st['size_mb']}MB・新しく足した日 {len(added)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
