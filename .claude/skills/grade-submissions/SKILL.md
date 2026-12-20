---
name: grade-submissions
description: Fetch new IELTS homework from the Telegram bot's storage, mark it against the answer keys or writing band descriptors and prepare marked PDFs and feedback for the teacher to review. Use when the teacher says "grade new submissions" or asks to mark homework.
---

# Grade submissions

Prepares work for the teacher to review. Never send anything to a student, and
write to the Google Sheet only as described under Recording scores.

Run commands from the project root. `SKILL` is `.claude/skills/grade-submissions`.

## Steps

1. Fetch: `uv run python SKILL/scripts/fetch.py`, then update `work/due.json`
   as described under Late work.
2. Find work to mark: files in `work/submissions/<student>/<type>/` with no
   matching `work/marked/<student>/<type>/<date>.json`. Files from one student,
   type and date are pages of one submission.
3. Find the key in `answer-keys/`. The type `week-1-listening` uses
   `Week 1 Listening.pdf`. No key: skip it and tell the teacher. For writing,
   see Writing below.
4. Read the submission and the key. If the work does not match its type, skip it
   and tell the teacher.
5. Get positions: `uv run --group grading python SKILL/scripts/mark.py words FILE...`
   For photos and scans there is no text; estimate each box from the image,
   using the printed page size.
6. Write `work/marked/<student>/<type>/<date>.json`:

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

10. Record scores for work already sent (see below).

## Recording scores

Use the Google Sheets connector on the sheet "IELTS Club Tracker: Attendance and
Scores" (id `1GwMn9oWkW9IPv0xNFsUnZmb4gzk-krrhSBapuCNR8aU`).

- Record only marks with `"status": "sent"` and no `"logged"` field. The
  teacher's approval of the send covers it.
- Read the `Homework` and `Weekly feedback` tabs first.
- `Homework`: put the raw score (or band) where the student's row meets the
  column for that assignment. Leave the other columns alone.
- `Weekly feedback`: append Week, Homework, Student name, Skill, Score
  ("31/40"), Strength, To work on, Trainer's comment (the message sent) and Date
  marked.
- Ask the teacher instead of writing if the name is not in the sheet, the
  assignment has no clear column, a score is already there, or the column's
  "Max score" differs from what was marked.
- After writing, read the cells back, then set `"logged": "<date>"` in the marks
  file.

## Late work

Work is late after 1 pm (Cambodia time) on its due date. Due dates are on the
sheet's `Settings` tab under "Homework due dates".

- On every run, copy them to `work/due.json` as `{type: "YYYY-MM-DD"}`, using the
  homework type ids: `reading` is Week 2 Reading, `writing-task-1` is Week 3
  Writing task 1, `writing-task-2` is Week 4 Writing task 2 and `speaking` is
  Speaking part 3. A type with no date is never late.
- `uv run python dashboard/late.py` lists the late submissions.
- When recording a score, tick the matching `late?` box on the `Homework` tab for
  late work. For speaking, compare each part with its own due date. Leave a box
  the teacher has already ticked. Record the raw score; the sheet applies the
  penalty (4 points for submitting instead of 7).

## Reading and listening

- Mark only wrong answers. Blank answers are wrong: box the question number.
- Spelling and plurals must match the key.
- Accept equivalent date and number forms: "10 July" for "July 10", "two weeks"
  for "2 weeks", "850" for "$850".

## Writing

- Read `rubrics/IELTS Writing band descriptors.pdf` (official, May 2023): pages
  3-5 for Task 1, pages 7-9 for Task 2.
- The task question must be in the submission or in `answer-keys/<Label>.pdf`.
  Without it, skip the work and ask the teacher for the question.
- Give each of the four criteria a whole band from 0 to 9. The script averages
  them to the nearest half band, with .25 and .75 going up.
- Under 150 words (Task 1) or 250 (Task 2): count the words and reflect it in
  the task criterion.
- Comment on the errors and weak points that matter most. Box the exact words;
  keep each comment short, in simple English, with plain characters.
- The JSON has `bands` and `comments` instead of `total` and `wrong`:

  ```json
  {"student": "Name", "type": "writing-task-2",
   "bands": {"Task Response": 6, "Coherence and Cohesion": 6,
             "Lexical Resource": 7, "Grammatical Range and Accuracy": 6},
   "comments": [{"page": 1, "box": [72, 100, 130, 114], "text": "'peoples' -> 'people'"}],
   "feedback": "..."}
  ```

- Include 2-3 fixes in the feedback.

## Feedback

Calm, supportive and personal, in the teacher's own style.

```
Nice work, <first name>! You got 28/40.

- Section 3 was all correct, so you can clearly follow a conversation closely.
- Just remember to write the full phrase, for example "whistling sounds" and not only "whistles".
- Maps can be tricky. Find the starting point first and take it slowly.
```

- Open with praise matched to the score, the first name and the score: out of 40
  for reading and listening, a band out of 9 for writing.
- Then short bullets in simple English: what went well first, then what to
  remember, with examples from their own answers. A strong sheet needs fewer.
- Encourage rather than instruct. No teasing and no slang.
- Vary the wording between students and weeks. Check earlier feedback in
  `work/marked/` so openers are not repeated.
- If they have earlier results, mention progress or a mistake that keeps coming
  back. Never invent class memories or promise things for the teacher.
- No question numbers.
- No closing line such as "Keep up the great work", and no emojis.

## Speaking

Skip speaking videos. The teacher scores them in the dashboard, which writes the
report. Speaking results have `bands` and `parts`: when recording scores, put the
score in the `Speaking part N` column of each listed part. Their Trainer's comment
is `comments` and `own` from the marks file; the message does not repeat it.

## Not supported yet

Videos for other homework types (the teacher scores them).
