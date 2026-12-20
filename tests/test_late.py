import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "dashboard"))

import late  # noqa: E402

KEY = "Mina-42/reading/2026-12-25"


def check(work, *times):
    (work / "due.json").write_text(json.dumps({"reading": "2026-12-25"}))
    uploaded = {f"{KEY}-{number}.pdf": when for number, when in enumerate(times)}
    (work / "uploaded.json").write_text(json.dumps(uploaded))
    return late.is_late(work, KEY)


def test_deadline_is_one_pm_in_cambodia(tmp_path):
    assert not check(tmp_path, "2026-12-25T05:59:00.000Z")
    assert check(tmp_path, "2026-12-25T06:01:00.000Z")


def test_first_file_counts_and_missing_dates_are_not_late(tmp_path):
    assert not check(tmp_path, "2026-12-24T01:00:00.000Z", "2026-12-26T01:00:00.000Z")
    assert not late.is_late(tmp_path, "Mina-42/listening/2026-12-26")
