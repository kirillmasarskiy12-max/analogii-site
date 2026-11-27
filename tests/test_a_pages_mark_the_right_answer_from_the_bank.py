"""Ломается молча: вариант, помеченный верным, разъехался с полем answer банка,
или текст задания попал в HTML без экранирования."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build

TASK = {
    "id": "an_00001",
    "difficulty": 2,
    "stem": "корень < знак",
    "options": ["первый", "второй & третий", "верный <ответ>", "четвёртый"],
    "answer": 2,
    "explanation": "Разбор про «кавычки» и знак < внутри.",
}


def test_right_answer_is_the_option_under_answer_index():
    out = build.task_html(TASK)
    assert "Верно: верный &lt;ответ&gt;" in out
    for wrong in ("Верно: первый", "Верно: второй", "Верно: четвёртый"):
        assert wrong not in out


def test_task_text_is_escaped_and_not_cut():
    out = build.task_html(TASK)
    assert "корень &lt; знак" in out
    assert "второй &amp; третий" in out
    assert "Разбор про «кавычки» и знак &lt; внутри." in out
    assert "<ответ>" not in out


def test_jsonld_accepted_answer_follows_the_same_index():
    data = json.loads(build.quiz_jsonld("тест", [TASK]))
    q = data["hasPart"][0]
    assert q["acceptedAnswer"]["text"] == TASK["options"][2]
    assert q["acceptedAnswer"]["position"] == 2
    assert len(q["suggestedAnswer"]) == 3
    assert TASK["options"][2] not in [a["text"] for a in q["suggestedAnswer"]]


def test_hardest_tasks_come_first_and_order_is_stable():
    bank = [
        {"id": "b", "difficulty": 2},
        {"id": "a", "difficulty": 4},
        {"id": "c", "difficulty": 4},
    ]
    assert [q["id"] for q in build.pick(bank, 2)] == ["a", "c"]
