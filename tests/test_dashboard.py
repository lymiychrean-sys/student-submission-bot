import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "dashboard"))

import results  # noqa: E402

KEY = "Mina-42/week-1-listening/2026-01-02"


@pytest.fixture
def folder(tmp_path):
    marks = tmp_path / f"{KEY}.json"
    marks.parent.mkdir(parents=True)
    marks.write_text(json.dumps(
        {"student": "Mina", "total": 40, "score": 30, "status": "pending", "feedback": "Good"}
    ))
    marks.with_suffix(".pdf").write_bytes(b"%PDF")
    return tmp_path


def outbox(error=None):
    sent = []

    def send(chat_id, pdf, filename, text):
        sent.append((chat_id, pdf, filename, text))
        return error

    return sent, send


def test_nothing_is_sent_before_approval(folder):
    sent, send = outbox()
    assert results.send_approved(folder, send) == (0, 0)
    assert sent == []


def test_approved_work_is_sent_once_with_edited_feedback(folder):
    sent, send = outbox()
    results.review(folder, KEY, "Well done", approved=True)
    assert results.send_approved(folder, send) == (1, 0)
    assert results.send_approved(folder, send) == (0, 0)
    assert sent == [(42, b"%PDF", "Mina Week 1 Listening marked.pdf", "Well done")]
    with pytest.raises(ValueError):
        results.review(folder, KEY, "Changed", approved=True)


def test_failed_send_stays_approved_and_is_flagged(folder):
    _, send = outbox("Forbidden: bot was blocked by the user")
    results.review(folder, KEY, "Good", approved=True)
    assert results.send_approved(folder, send) == (0, 1)
    result = results.load(folder)[KEY]
    assert result["status"] == "approved"
    assert "blocked" in result["error"]


def test_every_action_on_the_page_has_a_handler():
    page = (Path(__file__).parents[1] / "dashboard" / "page.html").read_text()
    for handler in ["approve\").onclick", "send\").onclick", "feedback\").onchange",
                    "edit\").onclick", "cancel\").onclick", "scoring\").onsubmit"]:
        assert f'$("{handler}' in page
