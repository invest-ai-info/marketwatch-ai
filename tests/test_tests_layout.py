"""tests/ の書き方の決まりのテスト（2026-12-11）。pytest 不要・pytest でも動く。

  PYTHONUTF8=1 python tests/test_tests_layout.py

決まり：`if __name__ == "__main__":` の段は、ファイルの一番最後に置く。
理由：python tests/x.py で動かすと、その段が sys.exit で終わるので、段のあとに足した test_ は一度も動かない。
2026-12-11 に7本・10件がそうなっていた（pytest では動くので tests.yml では見えていたが、手元で python で回すと抜けていた）。
"""
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN = re.compile(r"""^if __name__ == ["']__main__["']\s*:""", re.M)
TEST_DEF = re.compile(r"^(?:async\s+)?def (test_\w+)", re.M)


def tests_after_main(src):
    """__main__ の段より後ろで定義している test_ の名前（段が無ければ空）"""
    m = MAIN.search(src)
    return TEST_DEF.findall(src[m.end():]) if m else []


def test_helper_finds_tests_after_main():
    src = 'def test_a():\n    pass\n\nif __name__ == "__main__":\n    test_a()\n\n\ndef test_b():\n    pass\n'
    assert tests_after_main(src) == ["test_b"]
    assert tests_after_main("def test_a():\n    pass\n") == []
    assert tests_after_main('def test_a():\n    pass\n\nif __name__ == "__main__":\n    test_a()\n') == []


def test_main_block_is_last_in_every_test_file():
    bad = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "tests", "test_*.py"))):
        with open(p, encoding="utf-8") as fh:
            names = tests_after_main(fh.read())
        if names:
            bad[os.path.basename(p)] = names
    assert not bad, ("__main__ の段のあとに test_ がある（python で動かすと実行されない）。"
                     f"段をファイルの最後へ移す: {bad}")


if __name__ == "__main__":
    fails = 0
    tests = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for name, fn in tests:
        try:
            fn()
            print(f"  ✅ {name}")
        except AssertionError as e:
            fails += 1
            print(f"  ❌ {name}: {e}")
    print(f"--- {len(tests) - fails}/{len(tests)} 合格 ---")
    sys.exit(1 if fails else 0)
