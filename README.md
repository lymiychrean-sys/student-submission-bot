<p align="center"><img src="docs/lumi.png" alt="Lumi, a yellow star" width="120"></p>

# Lumi, your AI teaching assistant

**They send. Lumi marks. You approve.**

No more marking IELTS answer sheets by hand. Students send homework on Telegram, AI marks reading, listening and writing, and you send it all back in one click. Speaking stays your call. Nothing goes out without your yes.

![The dashboard: the list of submissions, a marked PDF and its message](docs/review.png)

_Screenshots use made-up students._

## They send

- Register once, with a name.
- Tap the homework type, then send a PDF, photo or video.
- Get the marked work back in the same chat.

<img src="docs/student.png" alt="A student choosing a homework type and sending a file to Lumi in Telegram" width="520">

## Lumi marks

- Reading and listening, against your answer key.
- Writing, against the official IELTS band descriptors.
- Speaking is yours: score it beside the video, and the report writes itself.

## You approve

- Read, edit, approve. Send everything in one click.
- Change a speaking score any time.
- Delete one assignment, or clear the lot for a new term. A copy is kept.
- Sent scores land in your Google Sheet on the next marking run.
- Get a Telegram notification when work comes in.
- Work sent after 1 pm on its due date is marked **Late**. Set the dates on the sheet's **Settings** tab.

To start marking, double-click `start.command`.

## What you need

- A Claude subscription, which does the marking. No separate API bill.
- Telegram, for you and your students.
- A Cloudflare account. The first 10 GB of storage is free.
- A computer to run the marking and review.

![How homework travels, and what the student and teacher do](docs/flow.png)

## Homework types

The teacher adds or removes types with the **Edit homework types** button (shown after `/start`). `/addtype Name` and `/removetype Name` also work. To rename a type, remove it and add the new name.

## Notifications

Lumi messages the teacher when work arrives, for example `Sok Dara sent Reading (25 Dec, 14:10).` A PDF or photo sends only that line, once per album. A video is forwarded with the student's name, homework type and time.

## Late penalty

Work is late after 1 pm (Cambodia time) on its due date, set under **Homework due dates** on the sheet's **Settings** tab. A homework with no date is never late.

| Submitted | For submitting | For accuracy | Highest score |
| --- | --- | --- | --- |
| On time | 7 | up to 3 | 10 |
| Late | 4 | up to 3 | 7 |

The dashboard labels late work, and the next marking run ticks the late box in the sheet. The sheet applies the penalty.

## Videos

Videos are graded by the teacher, and the bot forwards each one to the teacher on Telegram. The standard Telegram Bot API limits bot downloads to 20 MB, so larger videos are forwarded but not copied to storage.

## Speaking

![Speaking scoring: the video beside the marking sheet](docs/speaking.png)

Speaking videos appear in the dashboard under **To score**, with the video beside the marking sheet.

1. Pick a band for each of the four criteria. The reasons and the feedback sentences fill in, and can be edited.
2. Choose which parts (1, 2, 3) the score counts for.
3. Tick ready-made comments or write your own. They appear in the report, not in the message.
4. Click **Create report**, then review and approve it like other work.

The overall band is the average of the four, to the nearest half band, with .25 and .75 going up. **Edit scores** reopens a report; if it was already sent, approve and send it again.

The sentences and comments are in `dashboard/band_sentences.json`, a copy of the teacher's marking sheet.

## Dashboard

| Feature | How it works |
| --- | --- |
| Tabs with badges | Red badges count work waiting on the teacher. Scroll sideways to reach **Sent**. |
| Status colours | Sent work is green; other work is grey. |
| Resize panels | Drag the inner edge of the list or the score panel. Double-click to reset. |
| Hide the list | Click the arrow at the top of the list. |
| Edit feedback | Change the message before approving. |
| Remove work | **Remove this assignment**, or click Lumi for **Remove all**. |

The dashboard is a local page at `http://127.0.0.1:8765`. To start it without grading, run `uv run python dashboard/app.py`.

## Limits

- Built for IELTS: writing and speaking use the IELTS criteria.
- Files over 20 MB are not stored. Videos that size are forwarded to the teacher; other files are refused.
- Voice messages and audio files are not accepted.

## Components

| Part | Tool |
| --- | --- |
| Submissions | Telegram bot, hosted on Cloudflare |
| File storage | Cloudflare R2 |
| Grading | Claude Code skill, with a rubric and answer key per homework type |
| Review | Local web dashboard |
| Records | Google Sheets |

## Setup

Requirements: [uv](https://docs.astral.sh/uv/), Node.js, a Telegram account and a Cloudflare account with R2 enabled.

### 1. Create the bot

In Telegram, message `@BotFather`, send `/newbot` and copy the token.

### 2. Add secrets

Put these in `.env`. It is ignored by git; never commit or share it.

```
BOT_TOKEN=token-from-botfather
WEBHOOK_SECRET=a-long-random-string
```

Generate the secret with `openssl rand -hex 32`.

### 3. Deploy

```sh
uv run pywrangler login
uv run pywrangler r2 bucket create student-submissions
uv run pywrangler deploy
uv run pywrangler secret put BOT_TOKEN
uv run pywrangler secret put WEBHOOK_SECRET
```

Each `secret put` asks for the value; paste the one from `.env`. Deploy prints the bot's URL.

### 4. Connect Telegram to the bot

Replace `YOUR_WORKER_URL` with that URL:

```sh
set -a; source .env; set +a
curl "https://api.telegram.org/bot$BOT_TOKEN/setWebhook" \
  -d "url=YOUR_WORKER_URL" \
  -d "secret_token=$WEBHOOK_SECRET"
```

### 5. Set the teacher account

Send `/id` to your bot, then save the number:

```sh
uv run pywrangler secret put TEACHER_CHAT_ID
```

Do this before students use the bot. Until then, videos are not forwarded and videos over 20 MB are refused.

### 6. Connect Google Sheets

Scores are recorded by Claude Code through the Google Sheets connector, so no key or `.env` entry is needed.

1. In [claude.ai](https://claude.ai), open **Settings > Connectors** and connect **Google Sheets** and **Google Drive** with the Google account that can edit your sheet.
2. Sign in to Claude Code with the same Claude account. `/mcp` lists the connectors.
3. Put your sheet's name and ID under **Recording scores** in `.claude/skills/grade-submissions/SKILL.md`. The ID is the part of the sheet's address between `/d/` and `/edit`.

To start from a working copy, open the [sample sheet](https://docs.google.com/spreadsheets/d/1olcOLieGWNPRfmSJMzcjh62liBb8QKH43tWxi02eedU/edit?usp=sharing) and choose **File > Make a copy**. It has made-up students, the score formulas and the late penalty.

The marking run needs these two tabs:

| Tab | Holds |
| --- | --- |
| `Homework` | One row per student and one column per assignment, with speaking as `Speaking part 1` to `3` |
| `Weekly feedback` | Week, Homework, Student name, Skill, Score, Strength, To work on, Trainer's comment, Date marked |

Sent scores are recorded on the next "grade new submissions". Claude asks first if a name or column is missing, or a score is already there.

## Everyday use

| Task | How |
| --- | --- |
| Register (student, once) | `/start`, then type their name |
| Submit (student) | Tap a homework type, then send the file |
| Add or remove a type (teacher) | **Edit homework types** button |
| Update the live bot after code changes | `uv run pywrangler deploy` |
| View live logs | `uv run pywrangler tail` |

## Grading and sending

1. Double-click `start.command`. It opens the dashboard and asks Claude Code to
   mark new submissions.
2. When Claude finishes, return to the dashboard.
3. Check each PDF, edit its feedback and click **Approve**.
4. Click **Send all approved**. Sending cannot be undone.
5. The next marking run records sent scores in the Google Sheet.

To add an answer key from Telegram, tap **Add answer key**, choose the homework
type and send the PDF.

The dashboard reads `BOT_TOKEN` from `.env`. A failed send stays approved and shows the reason.

## New term

1. In Claude Code, say "grade new submissions". This fetches the last work and records sent scores.
2. Send anything still waiting.
3. Click Lumi, then **Remove all**.

Removed work moves to `work/archive/` and is not fetched again; move it back to restore it. Students stay registered, and homework types, answer keys and the Google Sheet are unchanged.

## Storage and costs

Cloudflare R2 keeps every file until it is deleted, including work removed from the dashboard. The first 10 GB is free and there is no hard spending limit, so set a budget alert under **Manage Account > Billing > Billable Usage** in Cloudflare.

## Development

```sh
uv run pytest              # tests
uv run pywrangler dev      # run the bot locally, using .env
```
