"""recheck/*.json の鍵ごとの合わせ方（recheck_merge.py）の検査（2026-12-18）

事故: R12（rebalance-lab）と R13（vix-turn-lab）が同時に終わり、後から押した R12 の
`git pull --rebase -X theirs` が recheck/audits.json を丸ごと自分の版にして R13 の鍵が消えた（PR #660 で手で戻した）。
ここでは本物の git で同じ押し方を再現し、両方の鍵が残ることを確かめる。
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import recheck_merge  # noqa: E402
import recheck_status  # noqa: E402

DRIVER = f'"{sys.executable}" "{os.path.join(ROOT, "recheck_merge.py")}" %O %A %B'


# ---- 合わせ方そのもの ----

def test_merge_keeps_both_new_keys():
    base = {"A": {"date": "2026-12-01"}}
    ours = {"A": {"date": "2026-12-01"}, "R13": {"date": "2026-12-18"}}
    theirs = {"A": {"date": "2026-12-01"}, "R12": {"date": "2026-12-18"}}
    assert set(recheck_merge.merge(base, ours, theirs)) == {"A", "R12", "R13"}


def test_merge_same_key_newer_date_wins_either_side():
    base = {"A": {"date": "2026-12-01"}}
    new = {"date": "2026-12-18", "v": 1}
    old = {"date": "2026-12-10", "v": 2}
    assert recheck_merge.merge(base, {"A": new}, {"A": old})["A"] == new
    assert recheck_merge.merge(base, {"A": old}, {"A": new})["A"] == new


def test_merge_same_date_prefers_theirs_and_one_sided_change():
    base = {"A": {"date": "d", "v": 0}}
    o, t = {"A": {"date": "d", "v": 1}}, {"A": {"date": "d", "v": 2}}
    assert recheck_merge.merge(base, o, t)["A"]["v"] == 2      # 旧 -X theirs と同じ向き
    assert recheck_merge.merge(base, base, t)["A"]["v"] == 2   # 片方だけ変えた
    assert recheck_merge.merge(base, o, base)["A"]["v"] == 1


def test_merge_deletion_only_when_other_side_unchanged():
    base = {"A": {"date": "d"}, "B": {"date": "d"}}
    assert recheck_merge.merge(base, {"B": {"date": "d"}}, base) == {"B": {"date": "d"}}
    changed = {"A": {"date": "e"}, "B": {"date": "d"}}
    assert recheck_merge.merge(base, {"B": {"date": "d"}}, changed)["A"] == {"date": "e"}


def test_main_rejects_broken_json(tmp_path):
    good, bad = tmp_path / "g.json", tmp_path / "b.json"
    good.write_text("{}", encoding="utf-8")
    bad.write_text("{not json", encoding="utf-8")
    assert recheck_merge.main([str(good), str(good), str(bad)]) == 1


# ---- 本物の git で、2本のラボが同時に押す ----

def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


def _clone(origin, path):
    _git(os.path.dirname(path), "clone", "-q", origin, os.path.basename(path))
    _git(path, "config", "user.name", "t")
    _git(path, "config", "user.email", "t@example.com")
    _git(path, "config", "merge.recheck-json.driver", DRIVER)


@pytest.mark.skipif(shutil.which("git") is None, reason="git が無い")
def test_two_labs_finishing_together_both_keep_entries(tmp_path):
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    seed = tmp_path / "seed"
    _clone(str(origin), str(seed))
    _git(seed, "checkout", "-q", "-b", "main")
    shutil.copy(os.path.join(ROOT, ".gitattributes"), seed / ".gitattributes")
    recheck_status.put("audits", "CG1", {"date": "2026-12-16", "passed": True}, root=str(seed))
    _git(seed, "add", ".")
    _git(seed, "commit", "-q", "-m", "seed")
    _git(seed, "push", "-q", "origin", "HEAD:main")

    r12, r13 = tmp_path / "r12", tmp_path / "r13"
    _clone(str(origin), str(r12))
    _clone(str(origin), str(r13))
    recheck_status.put("audits", "R12", {"date": "2026-12-18", "fingerprint": "aaa"}, root=str(r12))
    recheck_status.put("audits", "R13", {"date": "2026-12-18", "fingerprint": "04fe5a4fa74a"}, root=str(r13))
    recheck_status.put("audits", "CG1", {"date": "2026-12-18", "passed": False}, root=str(r12))  # 既存の鍵の上書き（previous に積む）
    for repo, msg in ((r13, "R13"), (r12, "R12")):
        _git(repo, "add", "recheck/audits.json")
        _git(repo, "commit", "-q", "-m", msg)
    # ワークフローと同じ押し方: R13 が先、R12 が後から rebase して押す
    _git(r13, "pull", "-q", "--rebase", "-X", "theirs", "origin", "main")
    _git(r13, "push", "-q", "origin", "HEAD:main")
    _git(r12, "pull", "-q", "--rebase", "-X", "theirs", "origin", "main")
    _git(r12, "push", "-q", "origin", "HEAD:main")

    final = json.loads(_git(r12, "show", "origin/main:recheck/audits.json"))
    assert set(final) == {"CG1", "R12", "R13"}
    assert final["R13"]["fingerprint"] == "04fe5a4fa74a"
    assert final["CG1"]["passed"] is False and final["CG1"]["previous"][0]["date"] == "2026-12-16"
    # 書き方は put と同じ（次の put で余計な差分が出ない）
    assert _git(r12, "show", "origin/main:recheck/audits.json") == recheck_merge.dumps(final)


# ---- 見張り: 記録をコミットするワークフローは必ず driver を登録する ----

def test_gitattributes_routes_recheck_json_to_driver():
    with open(os.path.join(ROOT, ".gitattributes"), encoding="utf-8") as f:
        txt = f.read()
    for kind in recheck_status.KINDS:
        assert re.search(rf"^recheck/{kind}\.json\s+merge=recheck-json\s*$", txt, re.M), kind


def test_every_workflow_committing_recheck_json_registers_driver():
    hits = []
    for path in sorted(glob.glob(os.path.join(ROOT, ".github", "workflows", "*.yml"))):
        with open(path, encoding="utf-8") as f:
            s = f.read()
        if not re.search(r"git add[^\n]*recheck/(audits|records)\.json", s):
            continue
        hits.append(path)
        cfg = s.find('git config merge.recheck-json.driver "python recheck_merge.py %O %A %B"')
        pull = s.find("git pull")
        assert cfg != -1, f"{os.path.basename(path)}: merge driver の登録が無い"
        assert pull == -1 or cfg < pull, f"{os.path.basename(path)}: driver の登録が git pull より後"
    assert len(hits) >= 28   # 2026-12-18 時点で 31 本


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
