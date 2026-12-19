"""2026-12-18 オーナー「外して止める」：シグナル研究の幕引き（SW2）の実行のテスト。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import signal_lab_tracker as T  # noqa: E402


def _t():
    hs = [{"id": i, "status": "tracking", "kind": "gate"} for i in T.WIND_DOWN_IDS]
    hs += [{"id": i, "status": "tracking", "kind": "edge"} for i in T.WIND_DOWN_KEEP]
    hs.append({"id": "old", "status": "rejected", "kind": "edge"})
    hs[0]["status"] = "promoted"
    return {"hypotheses": hs}


def test_lists_are_18_and_7_and_disjoint():
    assert len(T.WIND_DOWN_IDS) == 18 == len(set(T.WIND_DOWN_IDS))
    assert len(T.WIND_DOWN_KEEP) == 7 and not set(T.WIND_DOWN_IDS) & set(T.WIND_DOWN_KEEP)
    assert "rl_tf_adx_strong" in T.WIND_DOWN_IDS          # 昇格していた gate も外す


def test_wind_down_retires_only_listed_and_is_idempotent():
    t = _t()
    done = T.wind_down(t, "2026-12-18")
    assert len(done) == 18
    by = {h["id"]: h for h in t["hypotheses"]}
    for i in T.WIND_DOWN_IDS:
        assert by[i]["status"] == "retired" and by[i]["retire_reason"] == "winddown" and by[i]["retired_at"] == "2026-12-18"
    for i in T.WIND_DOWN_KEEP:
        assert by[i]["status"] == "tracking"
    assert by["old"]["status"] == "rejected"
    assert T.wind_down(t, "2026-12-19") == [] and by[T.WIND_DOWN_IDS[0]]["retired_at"] == "2026-12-18"
    words = dict(T.ended_counts(t["hypotheses"])[0])
    assert words["🏁 シグナル研究の幕引き"] == 18 and "winddown" in T.RETIRE_WORDS


def test_labels_for_pages():
    import research_map, verified_list, auto_weekly_review
    assert "winddown" in research_map.RETIRE_PLAIN and "winddown" in verified_list.RETIRE_RESULT
    assert "winddown" in auto_weekly_review.OUT_MARKS
    assert any(r[0] == "SW2" for r in verified_list.OLD_RESULTS)


def test_workflows_stop_mail_and_apply_wind_down():
    ta = open(".github/workflows/technical-alerts.yml", encoding="utf-8").read()
    assert "run: python generate_technical_alerts.py --no-email" in ta
    sw = open(".github/workflows/sw2-forward.yml", encoding="utf-8").read()
    assert "python signal_lab_tracker.py winddown" in sw
    add = next(l for l in sw.splitlines() if l.strip().startswith("git add"))
    assert "signal-lab-tracker.json" in add


def test_routine_stop_notice_is_where_the_routine_reads():
    # 🔁 2026-12-19 オーナー「研究日誌の内容は、シグナル研究ではなく、自動売買の研究にする」＝停止の文を
    #    「自動売買の研究日誌」への切り替えの文に書き替えた。routine が読む2か所で、新しい手順書を指していること
    assert "「自動売買の研究日誌」" in open("CLAUDE.md", encoding="utf-8").read()
    assert "AUTOTRADE_LAB_SOP.md" in open("CLAUDE.md", encoding="utf-8").read()
    sop = open("SIGNAL_LAB_SOP.md", encoding="utf-8").read()
    assert "AUTOTRADE_LAB_SOP.md" in sop[:3000]  # 冒頭で切り替えを伝える
    assert os.path.exists("AUTOTRADE_LAB_SOP.md")


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
