import os, sys, tempfile, csv, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import recount

def mkday(base, drift, v=1.0):
    o = np.full(360, base); c = o + np.linspace(0, drift, 360)
    o = np.concatenate([[base], c[:-1]])
    h = np.maximum(o, c) + 1; l = np.minimum(o, c) - 1
    return o, h, l, c, np.full(360, v)

def main():
    d = tempfile.mkdtemp()
    dates = [20210104, 20210105, 20210106, 20210107, 20210108, 20210112]
    # 1-3 上げ、4日目=入る日、5日目: 3日前に下げの日が含まれる、6日目: 動かない日
    spec = [(100, 5), (100, 5), (100, 5), (100, 5), (100, 5), (100, 5)]
    arr = [mkday(1000.0, 10)] * 3
    # 4日目: 最初の足は動かない(v=0,h==l)→次の足から。2本目で損切り(+0.5%=1005)を越える
    o, h, l, c, v = mkday(1000.0, 0)
    o[:] = 1000.0; h[:] = 1001; l[:] = 999; c[:] = 1000.0
    v[0] = 0; h[0] = l[0] = o[0] = c[0] = 1000.0
    h[3] = 1010.0  # 3本目で損切り
    arr.append((o, h, l, c, v))
    arr.append(mkday(1000.0, -10))   # 5日目: 入らない(4日目は上げでない/ 3日前に下げ無し? 下記)
    arr.append(mkday(1000.0, 10))
    # 4日目の c[359]=1000 = o[0] → 上げでない → 5日目は入らない
    z = {k: np.array([x[i] for x in arr]) for i, k in enumerate("ohlcv")}
    np.savez(os.path.join(d, "2021.npz"), dates=np.array(dates, dtype=np.int64), **z)
    tse = os.path.join(d, "tse.csv")
    open(tse, "w").write("\n".join("%s-%s-%s" % (str(x)[:4], str(x)[4:6], str(x)[6:]) for x in dates) + "\n")
    out = os.path.join(d, "o.csv")
    subprocess.check_call([sys.executable, os.path.join(HERE, "recount.py"), "--bars", d, "--tse", tse, "--out", out])
    rows = list(csv.DictReader(open(out, encoding="utf-8")))
    assert len(rows) == 1, rows
    r = rows[0]
    assert r["entry_time"] == "2021-01-07T09:01:00+09:00", r["entry_time"]
    assert r["side"] == "-1" and r["exit_reason"] == "SL" and r["period"] == "探す"
    assert r["exit_time"] == "2021-01-07T09:04:00+09:00", r["exit_time"]
    assert abs(float(r["stop_price"]) - 1005.0) < 1e-9 and abs(float(r["exit_price"]) - 1005.0) < 1e-9
    assert abs(float(r["gross"]) + 0.5) < 1e-9
    assert abs(float(r["r"]) - (-5 - 6) / 5.0) < 1e-9
    assert abs(float(r["net"]) - (-0.5 - 0.6)) < 1e-9
    print("OK")

main()
