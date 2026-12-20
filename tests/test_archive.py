import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "dashboard"))

import archive  # noqa: E402


def make(root, *names):
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name)


def files(root):
    return sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())


def test_one_submission_moves_and_the_rest_stay(tmp_path):
    make(tmp_path, "marked/Mina-42/speaking/2026-01-02.json",
         "submissions/Mina-42/speaking/2026-01-02-a.mp4",
         "submissions/Mina-42/speaking/2026-01-09-b.mp4")
    archive.remove(tmp_path / "marked", "Mina-42/speaking/2026-01-02")
    kept = files(tmp_path / "submissions") + files(tmp_path / "marked")
    assert kept == ["Mina-42/speaking/2026-01-09-b.mp4"]
    [folder] = (tmp_path / "archive").iterdir()
    assert files(folder) == ["marked/Mina-42/speaking/2026-01-02.json",
                             "submissions/Mina-42/speaking/2026-01-02-a.mp4"]


def test_remove_all_keeps_a_copy_of_everything(tmp_path):
    make(tmp_path, "marked/Mina-42/reading/2026-01-02.json",
         "submissions/Mina-42/writing/2026-01-09-b.pdf")
    archive.remove_all(tmp_path / "marked")
    assert not (tmp_path / "marked").exists() and not (tmp_path / "submissions").exists()
    assert len(files(tmp_path / "archive")) == 2
