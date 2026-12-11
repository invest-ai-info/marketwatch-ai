# -*- coding: utf-8 -*-
"""手元から送るテストが読み込むコードも、送る一覧（SYNC_FILES）にあるかの検査
（check_site_consistency.check_test_imports）のテスト。2026-12-11 新設（手元からの報告）。

動機＝11/27 の手元からの送りにテスト2本だけが入り、対の promotion_list.py・screen_judge.py が入らず、main で約2週間
落ちたままだった（#539）。12/11 の手元の点検で同じ形（テストは登録・テストが import するコードは未登録）が12本見つかった。

確かめること＝①未登録のコードは error（名前・どのテストか・直し方）②登録済みなら何も出さない ③たどった先のコードが
読み込むものもたどる ④_ 始まり・research/・手元に無いもの・外の部品は見ない ⑤送らないテストの読み込みは見ない
⑥importlib.import_module・spec_from_file_location・subprocess の "x.py" も数える ⑦TEST_IMPORT_NOT_SENT_OK で黙る
⑧tests/ の中の助けのファイルも数える ⑨本物のリポジトリで、手元の報告の13本をちょうど見つける ⑩main がこの検査を呼ぶ
（一覧が分からないクラウドでは呼ばない）⑪手元では足し忘れが無い。

実行:  python tests/test_test_imports.py     （pytest 不要。pytest でも動く）
"""
import glob
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import check_site_consistency as csc  # noqa: E402

# 12/11 の手元の報告にあった「テストは登録・コードは未登録」の13本
REPORTED = {"build_signals_recent.py", "momentum_lab.py", "j10b_records.py", "jp_taishaku.py",
            "send_indicator_digest.py", "taishaku_lab.py", "highs_trap_lab.py", "prevday_lab.py",
            "svg_layout_check.py", "open30_lab.py", "trade_twin.py", "analyze_youtube_video.py", "gemini_youtube.py"}


def _run_in(files, sync):
    """files＝{相対パス: 中身}。sync＝送る一覧。→ error の並び"""
    saved = csc.SD
    with tempfile.TemporaryDirectory() as d:
        for rel, body in files.items():
            p = os.path.join(d, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(body)
        csc.SD = d
        csc.errors.clear()
        csc.warnings.clear()
        try:
            csc.check_test_imports(sync)
            return list(csc.errors)
        finally:
            csc.SD = saved
            csc.errors.clear()
            csc.warnings.clear()


def test_unregistered_code_is_an_error_naming_the_file_the_test_and_the_fix():
    errs = _run_in({"tests/test_a.py": "import os\nimport a_lab\nfrom b_lab import x\n",
                    "a_lab.py": "", "b_lab.py": ""},
                   {"tests/test_a.py", "a_lab.py"})
    assert len(errs) == 1, errs
    assert errs[0].startswith("🚨 b_lab.py が SYNC_FILES に無い") and "tests/test_a.py" in errs[0]
    assert 'SYNC_FILES に "b_lab.py" を足す' in errs[0] and "mw sync --dry-run" in errs[0]


def test_registered_code_is_silent():
    assert _run_in({"tests/test_a.py": "import a_lab\n", "a_lab.py": ""}, {"tests/test_a.py", "a_lab.py"}) == []


def test_follows_what_the_imported_code_imports():
    errs = _run_in({"tests/test_a.py": "import a_lab\n", "a_lab.py": "import twin\n", "twin.py": "import deep\n",
                    "deep.py": ""},
                   {"tests/test_a.py", "a_lab.py"})
    assert len(errs) == 2, errs
    assert "twin.py" in errs[1] and "tests/test_a.py → a_lab.py" in errs[1]
    assert "deep.py" in errs[0] and "tests/test_a.py → twin.py" in errs[0]


def test_local_only_research_missing_and_outside_packages_are_ignored():
    errs = _run_in({"tests/test_a.py": "import _mine\nimport numpy\nimport json\nimport not_here\nimport research\n",
                    "_mine.py": "", "research/x.py": ""},
                   {"tests/test_a.py"})
    assert errs == [], errs


def test_tests_that_are_not_sent_are_not_followed():
    assert _run_in({"tests/test_local.py": "import a_lab\n", "a_lab.py": ""}, {"tests/test_other.py"}) == []


def test_dynamic_loads_count():
    body = ('import importlib, importlib.util, os, subprocess, sys\n'
            'm = importlib.import_module("dyn_a")\n'
            'spec = importlib.util.spec_from_file_location("dyn_b", os.path.join(ROOT, "dyn_b.py"))\n'
            'subprocess.run([sys.executable, "dyn_c.py", "--x"])\n'
            'TEXT = "not_loaded.py"\n')
    errs = _run_in({"tests/test_a.py": body, "dyn_a.py": "", "dyn_b.py": "", "dyn_c.py": "", "not_loaded.py": ""},
                   {"tests/test_a.py"})
    got = sorted(e.split(" が SYNC_FILES")[0].replace("🚨 ", "") for e in errs)
    assert got == ["dyn_a.py", "dyn_b.py", "dyn_c.py"], got


def test_allow_list_silences():
    assert "sync_to_github.py" in csc.TEST_IMPORT_NOT_SENT_OK
    assert _run_in({"tests/test_a.py": "import sync_to_github\n", "sync_to_github.py": ""}, {"tests/test_a.py"}) == []


def test_helper_files_inside_tests_count():
    errs = _run_in({"tests/test_a.py": "import run_all\n", "tests/run_all.py": ""}, {"tests/test_a.py"})
    assert len(errs) == 1 and errs[0].startswith("🚨 tests/run_all.py が SYNC_FILES に無い"), errs


def test_real_repository_finds_exactly_the_reported_thirteen():
    """本物のリポジトリで「13本だけ未登録・ほかは全部登録」とすると、ちょうど13本を挙げる（読み込みの見落としが無い）"""
    allpy = {os.path.relpath(p, ROOT).replace(os.sep, "/")
             for p in glob.glob(os.path.join(ROOT, "*.py")) + glob.glob(os.path.join(ROOT, "tests", "*.py"))}
    assert REPORTED <= allpy, sorted(REPORTED - allpy)
    csc.errors.clear()
    try:
        csc.check_test_imports(allpy - REPORTED)
        got = {e.split(" が SYNC_FILES")[0].replace("🚨 ", "") for e in csc.errors}
    finally:
        csc.errors.clear()
    assert got == REPORTED, (sorted(got - REPORTED), sorted(REPORTED - got))
    csc.check_test_imports(allpy)
    try:
        assert csc.errors == []
    finally:
        csc.errors.clear()


def test_real_repository_has_no_missing_code():
    sync = csc.get_sync_files()
    if sync is None:          # クラウド（sync_to_github.py がスタブ）では手元から送る一覧が分からない
        return
    csc.errors.clear()
    try:
        csc.check_test_imports(sync)
        assert csc.errors == [], csc.errors[:5]
    finally:
        csc.errors.clear()


def _main_with(sync):
    got, saved = [], (csc.check_test_imports, csc.get_sync_files)
    csc.check_test_imports = lambda s: got.append(s)
    csc.get_sync_files = lambda: sync
    out, argv = sys.stdout, sys.argv
    sys.stdout, sys.argv = open(os.devnull, "w", encoding="utf-8"), ["check_site_consistency.py", "--quiet"]
    try:
        csc.main()
    except SystemExit:
        pass
    finally:
        sys.stdout.close()
        sys.stdout, sys.argv = out, argv
        csc.check_test_imports, csc.get_sync_files = saved
        csc.errors.clear()
        csc.warnings.clear()
    return got


def test_main_runs_the_check_only_when_the_sync_list_is_known():
    assert _main_with({"tests/test_a.py"}) == [{"tests/test_a.py"}]
    assert _main_with(None) == []      # クラウドではスタブなので一覧が分からない＝自動公開を止めない


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
