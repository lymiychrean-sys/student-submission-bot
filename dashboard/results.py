"""The marked work on disk: list it, update it and send what is approved."""

import json
from pathlib import Path

import httpx

ROOT = Path(__file__).parents[1]
CAPTION_LIMIT = 1024


def load(folder):
    """Return every marked submission in the folder, keyed by its relative path."""
    results = {}
    for path in sorted(folder.glob("*/*/*.json")):
        student_folder, homework, _ = path.relative_to(folder).parts
        key = path.relative_to(folder).with_suffix("").as_posix()
        marks = json.loads(path.read_text())
        results[key] = marks | {
            "id": key,
            "homework": homework.replace("-", " ").title(),
            "chat_id": int(student_folder.rpartition("-")[2]),
            "filename": f"{marks['student']} {homework.replace('-', ' ').title()} marked.pdf",
            "out_of": 9 if "bands" in marks else marks["total"],
        }
    return results


def update(folder, key, **changes):
    """Change fields of one submission's marks file."""
    path = folder / f"{key}.json"
    marks = json.loads(path.read_text()) | changes
    path.write_text(json.dumps(marks, indent=2))


def review(folder, key, feedback, approved):
    """Save the teacher's feedback and decision; sent work cannot change."""
    if load(folder)[key]["status"] == "sent":
        raise ValueError("Already sent")
    status = "approved" if approved else "pending"
    update(folder, key, feedback=feedback, status=status, error=None)


def bot_token():
    """Read the bot token from .env."""
    for line in (ROOT / ".env").read_text().splitlines():
        name, _, value = line.partition("=")
        if name.strip() == "BOT_TOKEN":
            return value.strip().strip("\"'")
    raise SystemExit("BOT_TOKEN is missing from .env")


def telegram_send(chat_id, pdf, filename, text):
    """Send the marked PDF with its feedback; return an error message or None."""
    api = f"https://api.telegram.org/bot{bot_token()}"
    caption = text if len(text) <= CAPTION_LIMIT else ""
    try:
        reply = httpx.post(
            f"{api}/sendDocument",
            data={"chat_id": chat_id, "caption": caption},
            files={"document": (filename, pdf, "application/pdf")},
            timeout=60,
        ).json()
        if reply["ok"] and not caption:
            reply = httpx.post(
                f"{api}/sendMessage", data={"chat_id": chat_id, "text": text}
            ).json()
    except httpx.HTTPError as error:
        # The exception text can contain the URL, which holds the token.
        return f"Could not reach Telegram ({type(error).__name__})"
    return None if reply["ok"] else reply["description"]


def send_approved(folder, send=telegram_send, skip=()):
    """Send every approved submission and return (sent, failed) counts."""
    sent = failed = 0
    for key, result in load(folder).items():
        if result["status"] != "approved" or key in skip:
            continue
        pdf = (folder / f"{key}.pdf").read_bytes()
        error = send(result["chat_id"], pdf, result["filename"], result["feedback"])
        if error:
            failed += 1
            update(folder, key, error=error)
        else:
            sent += 1
            update(folder, key, status="sent", error=None)
    return sent, failed
