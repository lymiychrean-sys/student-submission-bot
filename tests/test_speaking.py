import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "dashboard"))

import results  # noqa: E402
import speaking  # noqa: E402

KEY = "Mina-42/speaking/2026-01-02"


def test_video_waits_until_scored_then_needs_approval(tmp_path):
    submissions, marked = tmp_path / "submissions", tmp_path / "marked"
    video = submissions / "Mina-42/speaking/2026-01-02-abc.mp4"
    video.parent.mkdir(parents=True)
    video.write_bytes(b"video")
    assert [item["id"] for item in speaking.waiting(submissions, marked)] == [KEY]

    bands = dict(zip(speaking.CRITERIA, [7, 6, 6, 6]))
    feedback = {name: f"Text for {name}" for name in speaking.CRITERIA}
    speaking.score(marked, KEY, bands, [1, 2], feedback, ["Well done, keep it up!"], "", [video.name])

    assert speaking.waiting(submissions, marked) == []
    result = results.load(marked)[KEY]
    assert (result["score"], result["out_of"], result["status"]) == (6.5, 9, "pending")
    assert result["parts"] == [1, 2]

    results.review(marked, KEY, "Good", approved=True)
    speaking.score(marked, KEY, bands, [3], feedback, [], "Try again", [video.name])
    edited = results.load(marked)[KEY]
    assert (edited["parts"], edited["status"]) == ([3], "pending")
    # The comment belongs to the report, so the message does not repeat it.
    assert edited["own"] == "Try again" and "Try again" not in edited["feedback"]
    speaking.score(marked, KEY, bands, [1, 2], feedback, ["Well done, keep it up!"], "", [video.name])
    result = results.load(marked)[KEY]
    assert result["feedback"].startswith("Nice work, Mina! You got band 6.5.")
    assert (marked / f"{KEY}.pdf").read_bytes().startswith(b"%PDF")

    video.with_name("2026-01-02-new.mp4").write_bytes(b"new version")
    assert [item["id"] for item in speaking.waiting(submissions, marked)] == [KEY]
    results.review(marked, KEY, "Good", approved=True)
    assert results.send_approved(marked, skip=[KEY]) == (0, 0)
