# Student Submission

A Telegram bot where IELTS preparation students submit homework. Claude grades it, the teacher reviews it, and the bot returns it to the student.

Status: planning. Nothing is built yet.

## Flow

1. **Register**: the student gives their name once; it is linked to their Telegram account.
2. **Submit**: the student picks a homework type with buttons and uploads a PDF, photos or video, at any time.
3. **Store**: files go to Cloudflare (R2), tagged with student name, homework type and date.
4. **Grade**: the teacher runs a grading skill in Claude Code. It fetches new files, grades them, and produces a marked PDF, score and short feedback, all marked pending review.
5. **Review**: the teacher checks and edits in the dashboard and approves.
6. **Send**: the bot sends the marked PDF and feedback to each approved student, and the score is recorded in a Google Sheet.

## Decisions

- Grading runs in Claude Code under the teacher's Claude subscription, in batches, not through the API.
- The bot runs on Cloudflare so it can receive submissions while the computer is off.
- Nothing reaches a student without the teacher's approval. Approved work can be sent in bulk.
- Claude writes the feedback itself from the work, matching the style of past feedback.
- One folder per homework type holds its rubric (Markdown) and answer key (Markdown, PDF or image). Adding a type means adding a folder.
- The teacher works in the terminal or VS Code, plus the dashboard.

## Videos

- Claude does not grade videos; the teacher does.
- The bot forwards each video to one plain Telegram chat with the teacher, captioned with student name, homework type and date.
- To return results, try both:
  - Reply with a score and rough notes; Claude turns them into a feedback PDF.
  - Reply with the teacher's own PDF; the bot forwards it.
- Video results also need to be sent to the student and recorded without manual file handling.

## Dashboard

A local web page, part of the core plan:

- Overview of all graded students
- Preview of each marked PDF with its editable feedback
- Approve, and send all approved

## Constraints

- The standard Telegram Bot API lets a bot download files up to 20 MB and upload up to 50 MB. Larger videos can be forwarded to the teacher but not copied to R2 this way.
- Secrets (bot token, Cloudflare keys, Google service account) go in `.env`, which must not be committed.

## Open items

- Import the grading instructions from the teacher's existing Claude Project.
- Google Sheet layout: columns and how rows are matched.
- List of homework types.
- How to handle videos over 20 MB.
- How video replies that arrive while the computer is off get processed.
- Number of students and weekly submissions.
