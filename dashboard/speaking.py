"""Speaking: videos waiting for the teacher's bands, and the report made from them."""

import json
from pathlib import Path

import pymupdf

# The band points, student sentences and comments from the teacher's marking sheet.
SENTENCES = Path(__file__).with_name("band_sentences.json")
CRITERIA = [
    "Fluency & coherence",
    "Lexical resource",
    "Grammatical range & accuracy",
    "Pronunciation",
]
# A .large file stands for a video too big to store; it is only in Telegram.
VIDEO_TYPES = {".mp4", ".mov", ".m4v", ".webm", ".large"}
PLAIN = str.maketrans({"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"',
                       "\u2013": "-", "\u2014": "-", "\u2026": "..."})
BLUE = (0.79, 0.85, 0.97)
GREY = (0.55, 0.55, 0.55)


def videos(submissions, key):
    """Return the video files of one speaking submission."""
    student, homework, date = key.split("/")
    files = sorted((submissions / student / homework).glob(f"{date}-*"))
    return [file for file in files if file.suffix.lower() in VIDEO_TYPES]


def waiting(submissions, marked):
    """Return the speaking submissions with a video that no report covers."""
    found = {}
    for file in sorted(submissions.glob("*/speaking*/*")):
        if file.suffix.lower() not in VIDEO_TYPES:
            continue
        student, homework, _ = file.relative_to(submissions).parts
        key = f"{student}/{homework}/{file.name[:10]}"
        report_file = marked / f"{key}.json"
        if report_file.exists():
            # A video sent after the report was made is a new version to score.
            scored = json.loads(report_file.read_text()).get("scored")
            if scored is None or file.name in scored:
                continue
        found[key] = {
            "id": key,
            "student": student.rpartition("-")[0].replace("-", " "),
            "homework": homework.replace("-", " ").title(),
            "status": "score",
            "videos": [f.suffix.lower() != ".large" for f in videos(submissions, key)],
        }
    return list(found.values())


def overall_band(bands):
    """Average the four bands to the nearest half band, as the marking sheet does."""
    return int(sum(bands.values()) / len(bands) * 2 + 0.5) / 2


def summary(bands, overall):
    """The one-line summary at the top of the report."""
    best, weakest = max(bands, key=bands.get), min(bands, key=bands.get)
    if bands[best] == bands[weakest]:
        return f"Overall band {overall}. Your performance is even across all four criteria."
    return (f"Overall band {overall}. Your strongest area is {best.lower()}, "
            f"and your main focus for improvement is {weakest.lower()}.")


def message(student, overall):
    """The short note sent with the report; the teacher's comment is only in the PDF."""
    praise = ("Excellent work" if overall >= 7
              else "Nice work" if overall >= 5.5 else "Thank you for your effort")
    return f"{praise}, {student}! You got band {overall}.\n\nYour feedback is in the PDF."


def height(text, width, font, size):
    """How tall a cell must be to hold the text."""
    page = pymupdf.open().new_page(width=width, height=2000)
    area = pymupdf.Rect(6, 6, width - 6, 2000)
    spare = page.insert_textbox(area, text, fontname=font, fontsize=size)
    return 2000 - 6 - spare + 8


def cell(page, rect, text, font="helv", size=10, fill=None, centre=False):
    """Draw a bordered cell with its text."""
    page.draw_rect(rect, color=GREY, fill=fill, width=0.7)
    page.insert_textbox(rect + (6, 6, -6, 0), text.translate(PLAIN), fontname=font,
                        fontsize=size, align=1 if centre else 0)


def report(path, student, bands, overall, written, comment):
    """Save the report PDF in the teacher's layout."""
    document = pymupdf.open()
    page = document.new_page()
    page.insert_textbox((50, 50, 545, 90), "IELTS Speaking Feedback",
                        fontname="tibo", fontsize=20, align=1)
    cell(page, pymupdf.Rect(50, 105, 195, 170), "Student\n\nOverall band", "tibo")
    cell(page, pymupdf.Rect(195, 105, 545, 170), f"{student}\n{overall}", "hebo", 14)
    top = 185
    low = top + height(written["summary"], 495, "heit", 11)
    cell(page, pymupdf.Rect(50, top, 545, low), written["summary"], "heit", 11)
    top = low + 15
    for x0, x1, title in ((50, 180, "Criterion"), (180, 230, "Band"), (230, 545, "Feedback")):
        cell(page, pymupdf.Rect(x0, top, x1, top + 24), title, "tibo")
    top += 24
    for name in CRITERIA:
        text = written[name].translate(PLAIN)
        low = top + max(40, height(text, 315, "helv", 10))
        cell(page, pymupdf.Rect(50, top, 180, low), name, "tibo")
        cell(page, pymupdf.Rect(180, top, 230, low), str(bands[name]), "hebo", 13,
             fill=BLUE, centre=True)
        cell(page, pymupdf.Rect(230, top, 545, low), text)
        top = low
    if comment:
        top += 15
        low = top + max(40, height(comment.translate(PLAIN), 365, "helv", 10))
        cell(page, pymupdf.Rect(50, top, 180, low), "Teacher's comment", "tibo")
        cell(page, pymupdf.Rect(180, top, 545, low), comment)
        top = low
    page.insert_textbox((50, top + 15, 545, top + 45),
                        "Bands follow the official IELTS Speaking band descriptors (0-9).",
                        fontname="heit", fontsize=8, align=1)
    document.save(path)


def score(marked, key, bands, parts, sentences, comments, own, scored):
    """Write the report and its marks file, pending the teacher's approval."""
    student = key.split("/")[0].rpartition("-")[0].replace("-", " ")
    overall = overall_band(bands)
    comment = " ".join(filter(None, [*comments, own]))
    written = sentences | {"summary": summary(bands, overall)}
    path = marked / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    report(path.with_suffix(".pdf"), student, bands, overall, written, comment)
    path.write_text(json.dumps({
        "student": student, "type": key.split("/")[1], "bands": bands, "score": overall,
        "parts": parts, "feedback": message(student, overall), "status": "pending",
        # Kept so that the scores can be edited later.
        "sentences": sentences, "comments": comments, "own": own,
        "scored": scored,
    }, indent=2))
