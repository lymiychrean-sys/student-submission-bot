# Student Submission

A Telegram bot for collecting and grading IELTS preparation homework. Students submit their work, Claude grades it, the teacher approves it, and the bot returns it.

**Status:** planning. Nothing is built yet.

## How it works

1. A student registers with the bot by giving their name.
2. The student picks a homework type and uploads a PDF, photos or video.
3. Files are stored in Cloudflare R2, tagged with name, homework type and date.
4. The teacher runs a grading skill in Claude Code, which produces a marked PDF, score and feedback for each submission.
5. The teacher reviews, edits and approves the results in a local dashboard.
6. The bot sends approved work to students, and scores are recorded in Google Sheets.

Nothing reaches a student without the teacher's approval.

## Videos

Videos are graded by the teacher. The bot forwards each one to the teacher on Telegram, who replies with either a score and notes or a feedback PDF. The bot delivers the result to the student.

The standard Telegram Bot API limits bot downloads to 20 MB, so larger videos can be forwarded but not copied to storage.

## Components

| Part | Tool |
| --- | --- |
| Submissions | Telegram bot, hosted on Cloudflare |
| File storage | Cloudflare R2 |
| Grading | Claude Code skill, with a rubric and answer key per homework type |
| Review | Local web dashboard |
| Records | Google Sheets |

## Configuration

Secrets (bot token, Cloudflare keys, Google service account) go in `.env`, which is not committed.
