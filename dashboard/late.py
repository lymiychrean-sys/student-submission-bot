"""Late work: sent after 1 pm, Cambodia time, on its due date."""

import json
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path

DEADLINE = time(13, tzinfo=timezone(timedelta(hours=7)))


def read(path):
    """Return a JSON file's content, or nothing if it does not exist yet."""
    return json.loads(path.read_text()) if path.exists() else {}


def is_late(work, key):
    """Whether a submission's first file arrived after its homework was due.

    work/due.json holds a due date per homework type, copied from the Google Sheet,
    and work/uploaded.json when each file reached storage.
    """
    student, homework, day = key.split("/")
    due = read(work / "due.json").get(homework)
    sent = [datetime.fromisoformat(when)
            for name, when in read(work / "uploaded.json").items()
            if name.startswith(f"{student}/{homework}/{day}-")]
    if not due or not sent:
        return False
    return min(sent) > datetime.combine(date.fromisoformat(due), DEADLINE)


if __name__ == "__main__":
    work = Path(__file__).parents[1] / "work"
    names = read(work / "uploaded.json")
    keys = {f"{name.rpartition('/')[0]}/{name.rpartition('/')[2][:10]}" for name in names}
    print("\n".join(sorted(key for key in keys if is_late(work, key))) or "Nothing late")
