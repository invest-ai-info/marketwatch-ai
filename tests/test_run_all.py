"""tests/run_all.py（tests/ を全部回す台本）と .github/workflows/tests.yml のテスト。pytest 不要・pytest でも動く。

  PYTHONUTF8=1 python tests/test_run_all.py

本物のテスト全部は回さない（一時フォルダに小さな台本を作って回す＝数秒で終わる）。
"""
import importlib.util
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import run_all as R  # noqa: E402
import check_automation_health as H  # noqa: E402

WF = os.path.join(ROOT, ".github", "workflows", "tests.yml")
MAIN = 'if __name__ == "__main__":\n'   # 偽のテストを台本の形にする（無いと pytest で回る）


def _fake_tests(files):
    d = tempfile.mkdtemp()
    for name, body in files.items():
        with open(os.path.join(d, name), "w", encoding="utf-8") as fh:
            fh.write(body)
    return d


def test_pass_fail_and_timeout():
    d = _fake_tests({
        "test_ok.py": MAIN + "    print('ok 1')\n",
        "test_bad.py": MAIN + "    assert 1 == 2, 'わざと落とす'\n",
        "test_exit3.py": "import sys\n" + MAIN + "    sys.exit(3)\n",
        "test_slow.py": "import time\n" + MAIN + "    time.sleep(30)\n",
        "helper.py": "raise SystemExit(9)\n",   # test_ で始まらない＝回さない
    })
    try:
        paths, missing = R.find_tests(tests_dir=d)
        assert [R.stem(p) for p in paths] == ["test_bad", "test_exit3", "test_ok", "test_slow"] and missing == []
        res = R.run_all(paths, jobs=4, timeout=2, cwd=d, echo=lambda s: None)
        by = {r["name"]: r for r in res}
        assert by["test_ok"]["rc"] == 0 and R.ok(by["test_ok"])
        assert by["test_bad"]["rc"] == 1 and "わざと落とす" in by["test_bad"]["out"]
        assert by["test_exit3"]["rc"] == 3
        assert by["test_slow"]["rc"] is None and "時間切れ" in R.why(by["test_slow"], 2)
        assert R.exit_code(res) == 1
        assert R.exit_code([by["test_ok"]]) == 0
        # 注記（失敗の巡回が読む）は落ちた3本だけ・ファイルの場所と最後の行が入る
        ann = R.annotations(res, timeout=2, root=d)
        assert len(ann) == 3 and all(a.startswith("::error file=test_") for a in ann)
        assert any("AssertionError: わざと落とす" in a for a in ann)
        md = R.summary_md(res, 3.0, 4, timeout=2)
        assert "❌ 落ちたテストがある" in md and "4本中 1本 OK・3本 失敗（台本 4本・pytest 0本" in md
        assert "### ❌ `test_bad`" in md and "PYTHONUTF8=1 python tests/test_bad.py" in md
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_mode_follows_the_main_block():
    """`if __name__ == "__main__":` の節があれば台本・無ければ pytest（台本で回すと何も確かめずに通るため）。"""
    d = _fake_tests({
        "test_s.py": "def test_a():\n    pass\n\n\nif __name__ == \"__main__\":\n    test_a()\n",
        "test_s2.py": "if __name__ == '__main__':\n    pass\n",
        "test_p.py": "def test_a():\n    pass\n",
        "test_p2.py": "# if __name__ == \"__main__\": はコメントの中なので数えない\ndef test_a():\n    pass\n",
    })
    try:
        modes = {R.stem(p): R.mode_of(p) for p in R.find_tests(tests_dir=d)[0]}
        assert modes == {"test_p": "pytest", "test_p2": "pytest", "test_s": "script", "test_s2": "script"}
        assert R.command(os.path.join(d, "test_s.py"), "script")[1:] == [os.path.join(d, "test_s.py")]
        assert R.command("x.py", "pytest")[1:4] == ["-m", "pytest", "-q"]
        assert R.repro({"name": "test_p", "mode": "pytest"}) == "PYTHONUTF8=1 python -m pytest -q tests/test_p.py"
        assert R.repro({"name": "test_s", "mode": "script"}) == "PYTHONUTF8=1 python tests/test_s.py"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # 本物：2026-12-11 から全部のファイルに `__main__` の節がある（tests/test_tests_layout.py が見張る）＝全部が台本として回る。
    #   pytest の形のファイルは節の中で pytest.main を呼ぶ。pytest で回す道（上の偽のファイルで確かめた）は、決まりを破った
    #   ファイルが来ても「何も確かめずに通る」にしないための安全策として残す
    real = {R.stem(p): R.mode_of(p) for p in R.find_tests()[0]}
    assert real["test_run_all"] == "script" and set(real.values()) == {"script"}


def test_pytest_files_really_run():
    """pytest の形のファイルの中の失敗を見逃さない・テストが1つも無いファイルも落とす（pytest の exit 5）。"""
    if importlib.util.find_spec("pytest") is None:
        print("（pytest が無いので test_pytest_files_really_run は飛ばした）")
        return
    d = _fake_tests({
        "test_p_ok.py": "def test_a():\n    assert 1 + 1 == 2\n",
        "test_p_bad.py": "def test_a():\n    assert 1 + 1 == 3, 'わざと落とす'\n",
        "test_p_empty.py": "X = 1\n",
    })
    try:
        res = R.run_all(R.find_tests(tests_dir=d)[0], jobs=3, timeout=60, cwd=d, echo=lambda s: None)
        by = {r["name"]: r for r in res}
        assert all(r["mode"] == "pytest" for r in res)
        assert by["test_p_ok"]["rc"] == 0
        assert by["test_p_bad"]["rc"] == 1 and "わざと落とす" in by["test_p_bad"]["out"]
        assert by["test_p_empty"]["rc"] == 5
        assert not os.path.exists(os.path.join(d, ".pytest_cache"))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_utf8_is_forced():
    """テストは PYTHONUTF8=1 で回す（手元の Windows の cp932 で日本語の print が落ちない）。"""
    d = _fake_tests({"test_enc.py": "import sys\n" + MAIN + "    assert sys.flags.utf8_mode == 1\n    print('日本語')\n"})
    try:
        res = R.run_all(R.find_tests(tests_dir=d)[0], jobs=1, timeout=30, cwd=d, echo=lambda s: None)
        assert R.exit_code(res) == 0 and "日本語" in res[0]["out"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_actions_env_is_not_passed_to_tests():
    """テストは手元と同じ条件で回す＝Actions だけの変数を渡さない（auto_pull は GITHUB_ACTIONS=true で動きを変える）。"""
    env = R.child_env({"GITHUB_ACTIONS": "true", "GITHUB_STEP_SUMMARY": "/s", "GITHUB_OUTPUT": "/o",
                       "GITHUB_TOKEN": "x", "RUNNER_OS": "Linux", "ACTIONS_STEP_DEBUG": "1", "CI": "true",
                       "PATH": "/bin", "PYTHONUTF8": "0"})
    assert env == {"PATH": "/bin", "PYTHONUTF8": "1"}
    d = _fake_tests({"test_env.py": "import os\n" + MAIN +
                     "    assert not [k for k in os.environ if k.startswith(('GITHUB_', 'RUNNER_')) or k == 'CI'], 'Actions'\n"})
    keep = {k: os.environ.get(k) for k in ("GITHUB_ACTIONS", "CI")}
    try:
        os.environ["GITHUB_ACTIONS"] = "true"
        os.environ["CI"] = "true"
        res = R.run_all(R.find_tests(tests_dir=d)[0], jobs=1, timeout=30, cwd=d, echo=lambda s: None)
        assert R.exit_code(res) == 0, res[0]["out"]
    finally:
        for k, v in keep.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(d, ignore_errors=True)


def test_nothing_to_run_is_a_failure():
    """1本も無い・名前が見つからない＝「全部通った」と取り違えない。"""
    d = _fake_tests({"test_ok.py": MAIN + "    pass\n"})
    try:
        assert R.find_tests(tests_dir=os.path.join(d, "nai"))[0] == []
        assert R.exit_code([]) == 1
        assert "1本も見つからない" in R.summary_md([], 0.0, 4)
        paths, missing = R.find_tests(["test_ok.py", "tests/test_nai"], tests_dir=d)
        assert [R.stem(p) for p in paths] == ["test_ok"] and missing == ["test_nai"]
        res = R.run_all(paths, jobs=1, timeout=30, cwd=d, echo=lambda s: None)
        assert R.exit_code(res) == 0 and R.exit_code(res, missing) == 1
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_gh_escape():
    assert R.gh_escape("a%b\nc") == "a%25b%0Ac"
    assert R.gh_escape("x:y,z", prop=True) == "x%3Ay%2Cz"


def test_real_tests_are_found():
    paths, _ = R.find_tests()
    names = {R.stem(p) for p in paths}
    assert "test_run_all" in names and "run_all" not in names and len(paths) >= 150


def _wf():
    return open(WF, encoding="utf-8").read()


def _block(text, key):
    """`  key:` から次の同じ深さの行までの中身（yml を読む部品を足さずに見る）。"""
    lines = text.splitlines()
    i = next(n for n, ln in enumerate(lines) if ln.rstrip() == key)
    ind = len(key) - len(key.lstrip())
    out = []
    for ln in lines[i + 1:]:
        if ln.strip() and len(ln) - len(ln.lstrip()) <= ind:
            break
        out.append(ln)
    return "\n".join(out)


def test_workflow_triggers():
    s = _wf()
    assert "\non:\n  pull_request:\n" in s and "  workflow_dispatch:" in s and "  schedule:" in s
    push = _block(s, "  push:")
    assert "branches: [main]" in push
    # routine の生成データの push では回さない＝paths で絞る（コード・テスト・ワークフロー）
    for p in ("'**.py'", "'tests/**'", "'.github/workflows/**'"):
        assert p in push, p


def test_workflow_only_reads():
    s = _wf()
    assert "permissions:\n  contents: read\n" in s and "contents: write" not in s
    for bad in ("git push", "git commit", "git add", "secrets."):
        assert bad not in s, bad


def test_workflow_runs_everything_with_the_parts():
    s = _wf()
    assert "run: python tests/run_all.py" in s and "python-version: '3.11'" in s
    pip = next(ln for ln in s.splitlines() if "pip install" in ln).split()
    for pkg in ("numpy", "pandas", "yfinance", "openpyxl", "xlrd", "holidays", "certifi", "pandas_market_calendars",
                "pytest"):
        assert pkg in pip, pkg


def test_health_watches_main_only():
    assert any(w[1] == "tests.yml" for w in H.WORKFLOW_CHECKS)
    assert H.WORKFLOW_BRANCH.get("tests.yml") == "main"
    seen = []
    orig = H.api
    try:
        H.api = lambda url, token: seen.append(url) or {"workflow_runs": []}
        H.check_workflow("o", "r", "t", "tests.yml", 72, None, "main")
        H.check_workflow("o", "r", "t", "news-ticker.yml", 16, None)
    finally:
        H.api = orig
    assert seen[0].endswith("/actions/workflows/tests.yml/runs?per_page=20&branch=main")
    assert seen[1].endswith("/actions/workflows/news-ticker.yml/runs?per_page=20")


def test_mw_sync_reminds_to_look_at_tests():
    """mw sync が送れたら、最後に「Tests（tests.yml）の結果を見る」の一言を出す（失敗・--dry-run では出さない）。"""
    import contextlib
    import inspect
    import io
    import mw
    orig = mw._run
    try:
        for code, argv, want in ((0, [], True), (0, ["--batch"], True), (1, [], False), (0, ["--dry-run"], False)):
            mw._run = lambda args, c=code: c
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                assert mw.cmd_sync(argv) == code
            assert (mw.TESTS_REMINDER in buf.getvalue()) is want, (code, argv)
    finally:
        mw._run = orig
    assert "python mw.py status tests.yml" in mw.TESTS_REMINDER
    # publish・deploy も中で同じ送り（sync_to_github.py）をする＝送れたあとに同じ一言
    for fn in (mw.cmd_publish, mw.cmd_deploy):
        assert "_tests_reminder()" in inspect.getsource(fn), fn.__name__


if __name__ == "__main__":
    n = 0
    for k, fn in list(globals().items()):
        if k.startswith("test_") and callable(fn):
            fn()
            n += 1
    print(f"ok {n}")
