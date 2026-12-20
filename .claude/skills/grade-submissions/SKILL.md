---
name: grade-submissions
description: Fetch new IELTS homework from the Telegram bot's storage, mark it against the answer keys and prepare marked PDFs and feedback for the teacher to review. Use when the teacher says "grade new submissions" or asks to mark homework.
---

# Grade submissions

Prepares work for the teacher to review. Never write to the Google Sheet or send
anything to a student.

Run commands from the project root. `SKILL` is `.claude/skills/grade-submissions`.

## Steps

1. Fetch: `uv run python SKILL/scripts/fetch.py`
2. Find work to mark: files in `work/submissions/<type>/<student>/` with no
   matching `work/marked/<type>/<student>/<date>.json`. Files from one student,
   type and date are pages of one submission.
3. Find the key in `answer-keys/`. The type `week-1-listening` uses
   `Week 1 Listening.pdf`. No key: skip it and tell the teacher.
4. Read the submission and the key. If the work does not match its type, skip it
   and tell the teacher.
5. Get positions: `uv run --group grading python SKILL/scripts/mark.py words FILE...`
   For photos and scans there is no text; estimate each box from the image,
   using the printed page size.
6. Write `work/marked/<type>/<student>/<date>.json`:

   ```json
   {"student": "Name", "type": "week-1-listening", "total": 40,
    "wrong": [{"question": 9, "page": 1, "box": [72, 100, 90, 114], "correct": "B"}],
    "feedback": "..."}
   ```

   Box only the student's answer, not the whole printed line. Add `"at": [x, y]`
   to place the correction if the default spot would cover text.

7. Mark: `uv run --group grading python SKILL/scripts/mark.py mark OUT.pdf MARKS.json FILE...`
   with `OUT.pdf` beside the JSON.
8. Read the marked PDF and check every circle sits on the right answer.
9. Report a table of student, type, score and file, then anything skipped or
   unclear (unreadable answers, doubtful marks).

## Reading and listening

- Mark only wrong answers. Blank answers are wrong: box the question number.
- Spelling and plurals must match the key.
- Accept equivalent date and number forms: "10 July" for "July 10", "two weeks"
  for "2 weeks", "850" for "$850".

## Feedback

- Bullet points in simple English, covering strengths and things to work on.
- No question numbers.
- End with a short line of encouragement and an emoji.

## Not supported yet

Writing (waiting for the rubric) and speaking (the teacher scores it).
