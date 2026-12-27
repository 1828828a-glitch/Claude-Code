"""エニアグラム判定の Web版（streamlit_app.py）が、回答を採点に使っているかのテスト"""

from pathlib import Path
import re

import pytest

from enneagram_tool.engine.questionnaire import (
    COGNITIVE_QUESTIONS, CROSS_SYSTEM_QUESTIONS, ENNEAGRAM_QUESTIONS, NARDI_QUESTIONS,
)

ROOT = Path(__file__).resolve().parents[1]
FULL, QUICK = "🎯 フル判定", "⚡ クイック判定"
# タイプ → センターの記号、詳細質問の記号
TYPES = {1: "AA", 8: "AB", 9: "AC", 2: "BA", 3: "BB", 4: "BC", 5: "CA", 6: "CB", 7: "CC"}
STRESS = "ABCDEFGHI"


def assess(mode, letters):
    """subcategory ごとに選ぶ記号を渡して判定する。指定のない質問は先頭の選択肢のまま送る"""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    at.sidebar.radio[0].set_value(mode).run()
    questions = {q.id: q for q in ENNEAGRAM_QUESTIONS + COGNITIVE_QUESTIONS + NARDI_QUESTIONS + CROSS_SYSTEM_QUESTIONS}
    for radio in at.radio:
        q = questions.get(re.sub(r"^(q|quick)_", "", radio.key or ""))
        if q and q.subcategory in letters:
            radio.set_value(next(o for o in radio.options if o.startswith(letters[q.subcategory] + ")")))
    next(b for b in at.button if b.label in ("🔮 判定する", QUICK)).click().run()
    assert not at.exception
    return at


def type_letters(type_num):
    center, detail = TYPES[type_num]
    return {"center": center, "gut_detail": detail, "heart_detail": detail, "head_detail": detail,
            "stress_direction": STRESS[type_num - 1]}


@pytest.mark.parametrize("type_num", TYPES)
def test_full_assessment_follows_the_answers(type_num):
    at = assess(FULL, type_letters(type_num))
    enneagram = at.session_state.report["enneagram"]
    assert enneagram["core_type"] == type_num
    assert enneagram["confidence"] == "高"


@pytest.mark.parametrize("type_num", TYPES)
def test_quick_assessment_follows_the_answers(type_num):
    at = assess(QUICK, type_letters(type_num))
    assert at.session_state.quick_report["top_types"][0] == (f"type_{type_num}", 2.0)


@pytest.mark.parametrize("perceiving, judging, expected", [
    ("A", "B", {"Se", "Ti"}), ("B", "C", {"Si", "Fe"}), ("C", "D", {"Ne", "Fi"}), ("D", "A", {"Ni", "Te"}),
])
def test_quick_assessment_uses_cognitive_answers(perceiving, judging, expected):
    at = assess(QUICK, {"perceiving": perceiving, "judging": judging})
    assert {name for name, _ in at.session_state.quick_report["top_funcs"]} == expected


def test_full_assessment_uses_cognitive_and_instinct_answers():
    reports = [assess(FULL, {"perceiving": p, "judging": j, "instinctual": i}).session_state.report
               for p, j, i in (("A", "B", "A"), ("D", "C", "C"))]
    assert reports[0]["cognitive"]["probable_mbti"] != reports[1]["cognitive"]["probable_mbti"]
    assert [r["enneagram"]["instinct_stack"][:2] for r in reports] == ["sp", "so"]


def test_every_choice_starts_with_its_letter():
    for q in ENNEAGRAM_QUESTIONS + COGNITIVE_QUESTIONS + NARDI_QUESTIONS + CROSS_SYSTEM_QUESTIONS:
        if q.id == "wing_check":
            continue  # 画面に出していない質問
        letters = re.findall(r"(?m)^\s*([A-Z])\)", q.text)
        assert letters == [chr(ord("A") + i) for i in range(len(letters))] and len(letters) >= 2, q.id
