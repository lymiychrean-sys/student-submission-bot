# Student Submission

A Telegram bot for collecting and grading IELTS preparation homework. Students submit their work, Claude grades it, the teacher approves it, and the bot returns it.

**Status:** in development. Registration, submission and storage are deployed and working. Grading, review and sending run on the teacher's computer. Video results and Google Sheets logging are not built.

## How it works

1. A student registers with the bot by giving their name.
2. The student picks a homework type, then uploads a PDF, photos or video. Each submission needs a new choice; photos sent together as one album count once.
3. Files are stored in Cloudflare R2, tagged with name, homework type and date.
4. The teacher runs a grading skill in Claude Code, which produces a marked PDF, score and feedback for each submission.
5. The teacher reviews, edits and approves the results in a local dashboard.
6. The bot sends approved work to students, and scores are recorded in Google Sheets.

Nothing reaches a student without the teacher's approval.

![How homework travels, and what the student and teacher do](docs/flow.png)

## Homework types

The teacher adds or removes types with the **Edit homework types** button (shown after `/start`). `/addtype Name` and `/removetype Name` also work. To rename a type, remove it and add the new name.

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

## Everyday use

| Task | How |
| --- | --- |
| Register (student, once) | `/start`, then type their name |
| Submit (student) | Tap a homework type, then send the file |
| Add or remove a type (teacher) | **Edit homework types** button |
| Update the live bot after code changes | `uv run pywrangler deploy` |
| View live logs | `uv run pywrangler tail` |

## Grading and sending

1. In Claude Code, say "grade new submissions".
2. Run `uv run python dashboard/app.py`. The dashboard opens in the browser.
3. Check each PDF, edit its feedback and click **Approve**.
4. Click **Send all approved**. Sending cannot be undone.

The dashboard reads `BOT_TOKEN` from `.env`. A failed send stays approved and shows the reason.

## Development

```sh
uv run pytest              # tests
uv run pywrangler dev      # run the bot locally, using .env
```
