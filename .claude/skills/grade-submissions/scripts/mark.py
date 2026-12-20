"""Find text in a submission and draw red marking on it.

Marks with "bands" are writing; marks with "wrong" are reading or listening.

mark.py words FILE...             list each line of text with its position
mark.py mark OUT MARKS FILE...    write the marked PDF and fill in the score
"""

import json
import sys
from pathlib import Path

import pymupdf

RED = (0.85, 0, 0)
FONT_SIZE = 11


def load(files):
    """Join PDFs and images into one document."""
    document = pymupdf.open()
    for file in files:
        source = pymupdf.open(file)
        if not source.is_pdf:
            source = pymupdf.open("pdf", source.convert_to_pdf())
        document.insert_pdf(source)
    return document


def words(files):
    """Print page sizes and the box around every line of text."""
    for number, page in enumerate(load(files), start=1):
        print(f"page {number} size {page.rect.width:.0f}x{page.rect.height:.0f}")
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                text = "".join(span["text"] for span in line["spans"]).strip()
                if text:
                    print([round(value) for value in line["bbox"]], text)


def scale_of(page):
    """How much larger than A4 the page is, so that marking stays readable."""
    return page.rect.width / 595


def circle_wrong(document, marks):
    """Circle each wrong answer, write the correct one and return the score."""
    for wrong in marks["wrong"]:
        page = document[wrong["page"] - 1]
        scale = scale_of(page)
        size = FONT_SIZE * scale
        box = pymupdf.Rect(wrong["box"]) + (-4 * scale, -2 * scale, 4 * scale, 2 * scale)
        page.draw_oval(box, color=RED, width=1.2 * scale)
        answer = wrong["correct"]
        x, y = box.x1 + 6 * scale, box.y1 - 4 * scale
        if x + pymupdf.get_text_length(answer, fontsize=size) > page.rect.width:
            x, y = box.x0, box.y0 - 2 * scale
        x, y = wrong.get("at", (x, y))
        page.insert_text((x, y), answer, fontsize=size, color=RED)

    marks["score"] = marks["total"] - len(marks["wrong"])
    return f"Score: {marks['score']}/{marks['total']}"


def band(criteria):
    """Average the criterion bands to the nearest half band; .25 and .75 go up."""
    return int(sum(criteria.values()) / len(criteria) * 2 + 0.5) / 2


def annotate_writing(document, marks):
    """Underline and number each comment, list them at the end and return the band."""
    for number, comment in enumerate(marks["comments"], start=1):
        page = document[comment["page"] - 1]
        box = pymupdf.Rect(comment["box"])
        scale = scale_of(page)
        page.draw_line(box.bl, box.br, color=RED, width=1.2 * scale)
        corner = (box.x1 + scale, box.y0 + 4 * scale)
        page.insert_text(corner, str(number), fontsize=8 * scale, color=RED)

    marks["score"] = band(marks["bands"])
    note = f"Band: {marks['score']}/9"
    lines = [note]
    lines += [f"{criterion}: {value}" for criterion, value in marks["bands"].items()]
    lines += [f"{n}. {c['text']}" for n, c in enumerate(marks["comments"], start=1)]
    add_text_pages(document, lines)
    return note


def add_text_pages(document, lines):
    """Append the lines as wrapped paragraphs on as many new pages as needed."""
    page, top = document.new_page(), 50
    for line in lines:
        area = pymupdf.Rect(50, top, page.rect.width - 50, page.rect.height - 50)
        spare = page.insert_textbox(area, line, fontsize=FONT_SIZE, color=RED)
        if spare < 0:
            page, top = document.new_page(), 50
            area = pymupdf.Rect(50, top, page.rect.width - 50, page.rect.height - 50)
            spare = page.insert_textbox(area, line, fontsize=FONT_SIZE, color=RED)
        top = area.y1 - spare + 8


def mark(out, marks_file, files):
    """Write the marked PDF and fill in the score."""
    marks_path = Path(marks_file)
    marks = json.loads(marks_path.read_text())
    document = load(files)

    add_marking = annotate_writing if "bands" in marks else circle_wrong
    note = add_marking(document, marks)
    marks["status"] = "pending"
    scale = scale_of(document[0])
    document[0].insert_text((36 * scale, 30 * scale), note, fontsize=16 * scale, color=RED)

    Path(out).parent.mkdir(parents=True, exist_ok=True)
    document.save(out)
    marks_path.write_text(json.dumps(marks, indent=2))
    print(note, "->", out)


if __name__ == "__main__":
    command, *arguments = sys.argv[1:]
    if command == "words":
        words(arguments)
    else:
        mark(arguments[0], arguments[1], arguments[2:])
