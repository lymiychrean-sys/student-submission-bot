"""Take work off the dashboard by moving it into work/archive, so it can be restored."""

from datetime import datetime


def new_folder(marked):
    """Where one removal is kept."""
    return marked.parent / "archive" / datetime.now().strftime("%Y-%m-%d-%H%M%S-%f")


def remove(marked, key):
    """Archive one submission: its report and the files the student sent."""
    archive = new_folder(marked)
    student, homework, date = key.split("/")
    for source, pattern in ((marked, f"{date}.*"),
                            (marked.parent / "submissions", f"{date}-*")):
        for file in (source / student / homework).glob(pattern):
            target = archive / source.name / student / homework / file.name
            target.parent.mkdir(parents=True, exist_ok=True)
            file.rename(target)


def remove_all(marked):
    """Archive everything, including work that is not marked yet."""
    archive = new_folder(marked)
    archive.mkdir(parents=True)
    for source in (marked, marked.parent / "submissions"):
        if source.exists():
            source.rename(archive / source.name)
