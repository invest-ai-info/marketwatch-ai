# -*- coding: utf-8 -*-
"""
tests/run_all.py — tests/test_*.py を1本ずつ別のプロセスで全部回し、1本でも落ちたら exit 1。

2026-12-11 新設（`.github/workflows/tests.yml` が回す）。11/27 の手元からの送り（`866952b`）にテスト2本だけが入り、
対になるコード（`promotion_list.py`・`screen_judge.py`）が入らなかった。main でその2本が約2週間落ちたまま
誰も気づかなかった（テストを全部回す Actions が無かった・invest-ai-info/marketwatch-ai#539）。

テストの多くはふつうの Python の台本＝ `PYTHONUTF8=1 python tests/<file>.py` と同じ形で、リポジトリの一番上から
1本ずつ別のプロセスで回す（あるテストの chdir や書き換えが、ほかのテストに漏れない）。
⚠️ `if __name__ == "__main__":` の節が無いファイルは、台本として回すと関数を作るだけで**何も確かめずに exit 0 になる**
   ＝そういうファイルは `python -m pytest -q` で回す（pytest が要る）。2026-12-11 に、節が無かった21本に節を足した
   （pytest の形の17本は節の中で pytest.main を呼ぶ・ほかの4本はふつうの台本）。いまは全部が台本として回り、
   節が無いファイルは tests/test_tests_layout.py が落とす。pytest で回す道は決まりを破ったファイルのための安全策。
落ちた＝終わりのコードが 0 以外（pytest でテストが1つも集まらない＝5 も含む）、または時間切れ。テストが1本も見つからない
のも失敗（「回せなかった」を「全部通った」と取り違えない）。

実行:
  python tests/run_all.py                                       # 全部（4本ずつ並べて回す）
  python tests/run_all.py -j 1                                  # 1本ずつ順番に
  python tests/run_all.py test_screen_judge test_recheck_display  # 名前で絞る（.py は付けても付けなくてもよい）

落ちたテストは最後に出力の末尾を出す。GitHub Actions の中では、落ちたテストごとに注記（::error）を出し
（失敗の巡回 `failure_patrol.py` はログを読まずに注記を読む）、ジョブのまとめ（GITHUB_STEP_SUMMARY）に表を書く。
読むだけ＝ファイルを書かない（まとめは Actions が用意したファイルにだけ書く）。テストには Actions だけの変数
（GITHUB_*・RUNNER_*・ACTIONS_*・CI）を渡さない＝手元と同じ条件で回す（`child_env`）。
"""
import argparse
import concurrent.futures as cf
import glob
import importlib.util
import os
import re
import subprocess
import sys
import time

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

DEFAULT_JOBS = 4         # GitHub の ubuntu-latest は 4 コア。2026-12-11 の実測＝198本を順番に 454秒・4本ずつ 140秒
DEFAULT_TIMEOUT = 300    # 1本の上限（秒）。いちばん重い test_auction_forward で約1分
TAIL_LINES = 40          # 落ちたテストの出力の末尾を何行出すか
# Actions の中だけに付く変数は、テストの子プロセスに渡さない（テストは手元の PC で回す前提で書いてある）。
#  ・auto_pull.is_local_folder はわざと GITHUB_ACTIONS=true で False を返す＝渡すと test_auto_pull が CI でだけ落ちる
#  ・テストが GITHUB_STEP_SUMMARY／GITHUB_OUTPUT／GITHUB_ENV に書くと、ジョブのまとめやあとの段階を汚す
#    （2026-12-11 に test_youtube_live_and_analyze の分析の見本がまとめに混ざった）
ACTIONS_ENV_PREFIXES = ("GITHUB_", "RUNNER_", "ACTIONS_")
ACTIONS_ENV_NAMES = ("CI",)
MAIN_RE = re.compile(r"""(?m)^if\s+__name__\s*==\s*['"]__main__['"]\s*:""")


def stem(name):
    """'tests/test_x.py'・'test_x.py'・'test_x' → 'test_x'。"""
    base = os.path.basename(name)
    return base[:-3] if base.endswith(".py") else base


def find_tests(names=(), tests_dir=HERE):
    """回すテストのパスの並び（名前順）と、見つからなかった名前の並び。"""
    files = sorted(glob.glob(os.path.join(tests_dir, "test_*.py")))
    if not names:
        return files, []
    by_stem = {stem(f): f for f in files}
    want = [stem(n) for n in names]
    return [by_stem[w] for w in want if w in by_stem], [w for w in want if w not in by_stem]


def mode_of(path):
    """'script'＝`if __name__ == "__main__":` の節がある（台本として回す）／'pytest'＝無い（pytest で回す）。"""
    with open(path, encoding="utf-8", errors="replace") as fh:
        return "script" if MAIN_RE.search(fh.read()) else "pytest"


def command(path, mode):
    if mode == "script":
        return [sys.executable, path]
    # -p no:cacheprovider＝.pytest_cache を書かない（読むだけ・並べて回しても書き込みがぶつからない）
    return [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", path]


def repro(r):
    """手元で同じように回すコマンド。"""
    rel = f"tests/{r['name']}.py"
    return f"PYTHONUTF8=1 python {rel}" if r["mode"] == "script" else f"PYTHONUTF8=1 python -m pytest -q {rel}"


def child_env(base=None):
    """テストに渡す環境＝今の環境から Actions だけの変数を外し、PYTHONUTF8=1 を付けたもの。"""
    base = os.environ if base is None else base
    env = {k: v for k, v in base.items()
           if not (k.upper().startswith(ACTIONS_ENV_PREFIXES) or k.upper() in ACTIONS_ENV_NAMES)}
    env["PYTHONUTF8"] = "1"
    return env


def run_one(path, timeout=DEFAULT_TIMEOUT, cwd=ROOT):
    """1本を別のプロセスで回す。戻り値 {name, path, mode, rc（時間切れは None）, secs, out}。"""
    env = child_env()
    mode = mode_of(path)
    t0 = time.monotonic()
    try:
        p = subprocess.run(command(path, mode), cwd=cwd, env=env, timeout=timeout,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        rc, out = p.returncode, p.stdout
    except subprocess.TimeoutExpired as e:
        rc, out = None, e.stdout
    if isinstance(out, bytes):
        out = out.decode("utf-8", errors="replace")
    return {"name": stem(path), "path": path, "mode": mode, "rc": rc, "secs": time.monotonic() - t0,
            "out": out or ""}


def ok(r):
    return r["rc"] == 0


def why(r, timeout=DEFAULT_TIMEOUT):
    return f"時間切れ（{timeout}秒）" if r["rc"] is None else f"exit {r['rc']}"


def last_line(out):
    """出力の最後の空でない行（ふつうは例外の行＝原因の手がかり）。"""
    for ln in reversed((out or "").splitlines()):
        if ln.strip():
            return ln.strip()
    return "（出力なし）"


def tail(out, n=TAIL_LINES):
    lines = (out or "").rstrip().splitlines()
    return "\n".join(lines[-n:]) if lines else "（出力なし）"


def run_all(paths, jobs=DEFAULT_JOBS, timeout=DEFAULT_TIMEOUT, cwd=ROOT, echo=print):
    """全部回して、結果を名前順で返す。終わった順に1行ずつ echo する。"""
    results = []
    with cf.ThreadPoolExecutor(max_workers=max(1, jobs)) as ex:
        futs = [ex.submit(run_one, p, timeout, cwd) for p in paths]
        for i, fut in enumerate(cf.as_completed(futs), 1):
            r = fut.result()
            results.append(r)
            mark = "✅" if ok(r) else f"❌ {why(r, timeout)}"
            echo(f"[{i}/{len(paths)}] {mark} {r['name']}（{r['secs']:.1f}秒）")
    return sorted(results, key=lambda r: r["name"])


def gh_escape(s, prop=False):
    """GitHub Actions のコマンド（::error）用のエスケープ。"""
    s = s.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    if prop:
        s = s.replace(":", "%3A").replace(",", "%2C")
    return s


def annotations(results, timeout=DEFAULT_TIMEOUT, root=ROOT):
    """落ちたテストごとの ::error の行（Actions の注記になる）。"""
    out = []
    for r in results:
        if ok(r):
            continue
        rel = os.path.relpath(r["path"], root).replace(os.sep, "/")
        msg = f"{r['name']} が落ちた（{why(r, timeout)}）: {last_line(r['out'])[:250]}"
        out.append(f"::error file={gh_escape(rel, True)},title={gh_escape(r['name'] + ' failed', True)}::{gh_escape(msg)}")
    return out


def summary_md(results, total_secs, jobs, timeout=DEFAULT_TIMEOUT, missing=()):
    """ジョブのまとめ（GITHUB_STEP_SUMMARY）に書く Markdown。"""
    bad = [r for r in results if not ok(r)]
    head = "✅ 全部通った" if results and not bad and not missing else "❌ 落ちたテストがある"
    if not results and not missing:
        head = "❌ テストが1本も見つからない"
    n_py = sum(1 for r in results if r.get("mode") == "pytest")
    lines = [f"## 🧪 tests/ を全部回した：{head}", "",
             f"- {len(results)}本中 {len(results) - len(bad)}本 OK・{len(bad)}本 失敗"
             f"（台本 {len(results) - n_py}本・pytest {n_py}本・所要 {total_secs:.0f}秒・{jobs}本ずつ・1本の上限 {timeout}秒）"]
    if missing:
        lines.append(f"- 見つからない名前: {', '.join(missing)}")
    for r in bad:
        lines += ["", f"### ❌ `{r['name']}`（{why(r, timeout)}・{r['secs']:.1f}秒）", "",
                  f"手元で再現＝`{repro(r)}`", "",
                  "````text", tail(r["out"]), "````"]
    if results:
        slow = sorted(results, key=lambda r: -r["secs"])[:5]
        lines += ["", "<details><summary>時間のかかった5本</summary>", ""]
        lines += [f"- `{r['name']}` {r['secs']:.1f}秒" for r in slow]
        lines += ["", "</details>"]
    return "\n".join(lines) + "\n"


def exit_code(results, missing=()):
    """1本でも落ちた・見つからない名前がある・1本も無い → 1。全部通った → 0。"""
    if not results or missing:
        return 1
    return 0 if all(ok(r) for r in results) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="tests/test_*.py を1本ずつ別のプロセスで全部回す")
    ap.add_argument("names", nargs="*", help="回すテストの名前（省略＝全部）")
    ap.add_argument("-j", "--jobs", type=int, default=DEFAULT_JOBS, help=f"同時に回す本数（既定 {DEFAULT_JOBS}）")
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help=f"1本の上限の秒数（既定 {DEFAULT_TIMEOUT}）")
    a = ap.parse_args(argv)

    paths, missing = find_tests(a.names)
    n_py = sum(1 for p in paths if mode_of(p) == "pytest")
    print(f"🧪 {len(paths)}本を回す（台本 {len(paths) - n_py}本・pytest {n_py}本・{a.jobs}本ずつ・"
          f"1本の上限 {a.timeout}秒・{sys.executable}）", flush=True)
    if n_py and importlib.util.find_spec("pytest") is None:
        print("⚠️ pytest が入っていない＝pytest で回す分は落ちる（pip install pytest）", flush=True)
    t0 = time.monotonic()
    results = run_all(paths, a.jobs, a.timeout, echo=lambda s: print(s, flush=True))
    total = time.monotonic() - t0

    bad = [r for r in results if not ok(r)]
    for r in bad:
        print(f"\n--- ❌ {r['name']}（{why(r, a.timeout)}・再現＝{repro(r)}）出力の末尾 {TAIL_LINES}行 ---")
        print(tail(r["out"]))
    print()
    if missing:
        print(f"❌ 見つからない名前: {', '.join(missing)}")
    if not paths and not missing:
        print("❌ テストが1本も見つからない")
    print(f"{'✅' if exit_code(results, missing) == 0 else '❌'} {len(results)}本中 {len(results) - len(bad)}本 OK・"
          f"{len(bad)}本 失敗（所要 {total:.0f}秒）")

    if os.environ.get("GITHUB_ACTIONS") == "true":
        for line in annotations(results, a.timeout):
            print(line)
    sp = os.environ.get("GITHUB_STEP_SUMMARY")
    if sp:
        with open(sp, "a", encoding="utf-8") as fh:
            fh.write(summary_md(results, total, a.jobs, a.timeout, missing))
    return exit_code(results, missing)


if __name__ == "__main__":
    sys.exit(main())
