# Student Submission

A Telegram bot where IELTS preparation students submit homework. Claude grades it, the teacher reviews it, and the bot returns it to the student.

Status: the bot (registration, submission, storage) is deployed at `student-submission-bot.student-submission.workers.dev` (@hwsubmission_bot). Listening and reading grading is the `grade-submissions` skill (keys in `answer-keys/`, output in `work/`, both ignored by git). Writing is marked by the same skill against the official band descriptors in `rubrics/` (also ignored). Review and sending are in `dashboard/` (`uv run python dashboard/app.py`). The grading skill records sent scores in the Google Sheet. Speaking videos are scored by the teacher in the dashboard (`dashboard/speaking.py` builds the report from `dashboard/band_sentences.json`, a copy of the teacher's speaking marking sheet); results for other videos are not built.

The bot is a Python Worker: `src/entry.py` and `src/student_submission/`. Test with `uv run pytest`. The teacher edits homework types with bot commands; each type's id names its rubric folder.

## Background

- The teacher currently grades with a Claude Project that knows how to grade and upload results to a Google Sheet. This project replaces that with an end-to-end pipeline in Claude Code.
- The goal is to remove manual file handling: no saving PDFs to the computer and sending them out one by one.
- Short feedback is currently pre-written in the Google Sheet and sent with each file. Claude will write it instead.

## Flow

1. **Register**: the student gives their name once; it is linked to their Telegram account ID, so every upload is tagged automatically.
2. **Submit**: the student picks a homework type with buttons and uploads a PDF, photos or video, at any time. Buttons are preferred over typed captions.
3. **Store**: files go to Cloudflare (R2), tagged with student name, homework type and date.
4. **Grade**: the teacher runs a grading skill in Claude Code ("grade new submissions"). It fetches new files directly from R2, loads the rubric and answer key matching each tag, and produces a marked PDF, score and short feedback, all marked pending review.
5. **Review**: the teacher checks and edits in the dashboard and approves.
6. **Send**: the bot sends the marked PDF with the feedback as its message to each approved student, and the score is recorded in a Google Sheet.

## Decisions

### Grading

- Grading runs in Claude Code under the teacher's Claude subscription, in batches, not through the API. It does not need to be instant.
- A grading skill holds the steps; small scripts handle Cloudflare, Telegram and Google Sheets.
- One folder per homework type holds its rubric (Markdown) and answer key (Markdown, PDF or image). Adding a type means adding a folder.
- Claude writes the feedback itself from the work, using past feedback messages as style examples.

### Delivery

- Nothing reaches a student without the teacher's approval. Approved work can be sent in bulk.
- The bot can message a registered student at any time, and they get a normal Telegram notification.
- If a send fails because a student blocked the bot, flag it to the teacher.

### Hosting

- The bot runs on Cloudflare so it can receive submissions while the computer is off.

## Scores

- Students see reading and listening out of 40 and writing tasks as a band out of 9.
- The late penalty applies to all assignments.

## Videos

- Claude does not grade videos; the teacher does.
- The bot forwards each video to one plain Telegram chat with the teacher, captioned with student name, homework type and date. A group with one topic per student was considered and not chosen.
- To return results, try both and keep whichever works better:
  - Reply with a score and rough notes; Claude turns them into a feedback PDF in the teacher's usual format.
  - Reply with the teacher's own PDF; the bot forwards it.
- Video results are sent to the student and recorded without manual file handling.

## Dashboard

A local web page, part of the core plan. The teacher wants a clean UI and otherwise works in the terminal or VS Code.

- Overview of all graded students
- Preview of each marked PDF with its editable feedback
- Approve, and send all approved

It is a thin layer over the pipeline and uses the same send command.

## Setup and secrets

- Secrets go in `.env`, which is not committed: Telegram bot token, Cloudflare access key and Google service account key.
- The Google Sheet is shared with the service account once, so Claude can add rows.

## Costs

- Telegram and Google Sheets are free.
- Cloudflare's free tier covers storage and hosting at first; videos could eventually exceed the free storage for a small monthly cost.
- Grading uses the existing Claude subscription, so there is no API cost.

## Constraints

- The standard Telegram Bot API lets a bot download files up to 20 MB and upload up to 50 MB. Larger videos can be forwarded to the teacher but not copied to R2 this way.

## Open items

- Import the grading instructions from the teacher's existing Claude Project.
- Google Sheet layout: columns and how rows are matched (likely student name and homework type).
- List of homework types.
- How to handle videos over 20 MB.
- How video replies that arrive while the computer is off get processed.
- Whether to ask students to resend blurry photos.
- Number of students and weekly submissions.
