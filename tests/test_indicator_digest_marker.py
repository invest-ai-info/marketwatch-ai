# -*- coding: utf-8 -*-
"""朝の【東京前の戦術メモ】の「送った印」は、本当に送れた回だけ置く。2026-12-03 新設。

🚨 2026-12-03 の不達：cron の保険が20時間遅れて 01:13 JST に動き、send_indicator_digest.py は
「朝の窓（4-10時）の外＝送らない」で 0 を返したのに、ワークフローが印（.digest-marker）を置いた。
06:05 JST の本番（routine の push 起動）は「今日は送信済み」と判断して何も送らなかった。

ここで固定すること:
  - 窓の外・送信設定なしで「送らない」に終わった回は GITHUB_OUTPUT に sent=1 を書かない
  - ワークフローは sent=1 を見た回だけ印を置く（送信のステップ自身は印を置かない）

実行:  python tests/test_indicator_digest_marker.py     （pytest 不要。pytest でも動く）
"""
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import send_indicator_digest as S  # noqa: E402

WF = os.path.join(ROOT, ".github", "workflows", "indicator-digest.yml")


def _run_main(argv, env_out):
    """main() を引数つきで回し、GITHUB_OUTPUT に書かれた中身を返す（送信の設定は外す）。"""
    saved_argv = sys.argv
    saved = {k: os.environ.get(k) for k in ("GITHUB_OUTPUT", "GMAIL_USER", "GMAIL_APP_PASSWORD")}
    try:
        sys.argv = ["send_indicator_digest.py"] + argv
        os.environ["GITHUB_OUTPUT"] = env_out
        os.environ.pop("GMAIL_USER", None)
        os.environ.pop("GMAIL_APP_PASSWORD", None)
        rc = S.main()
    finally:
        sys.argv = saved_argv
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    with open(env_out, encoding="utf-8") as f:
        return rc, f.read()


def _tmp_out():
    fd, path = tempfile.mkstemp(suffix=".out")
    os.close(fd)
    return path


def test_outside_morning_window_does_not_report_sent():
    # 12-03 の実例：01:13 JST に動いた回
    rc, out = _run_main(["--now", "2026-12-03T01:13"], _tmp_out())
    assert rc == 0
    assert "sent=1" not in out, "窓の外で送っていないのに sent=1 を返した"


def test_no_mail_settings_does_not_report_sent():
    # 窓の中でも、送信の設定が無くて送らなかった回は sent=1 を返さない
    rc, out = _run_main(["--now", "2026-12-03T06:10"], _tmp_out())
    assert rc == 0
    assert "sent=1" not in out


def test_workflow_marks_only_after_real_send():
    with open(WF, encoding="utf-8") as f:
        text = f.read()
    steps = re.split(r"\n      - ", text)
    send = [s for s in steps if re.search(r"run:.*send_indicator_digest\.py", s)]
    assert len(send) == 1, "送信のステップが見つからない"
    assert re.search(r"\bid:\s*send\b", send[0]), "送信のステップに id: send が無い"
    assert not re.search(r"^\s*[^#\s].*\.digest-marker", send[0], re.M), "送信のステップが自分で印を置いている（送らなかった回も印が残る）"
    marks = [s for s in steps if re.search(r"run:.*> \.digest-marker", s)]
    assert len(marks) == 1, "印を置くステップが1つではない"
    assert "steps.send.outputs.sent == '1'" in marks[0], "印を置く条件が「送れた回だけ」になっていない"


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("all ok")
