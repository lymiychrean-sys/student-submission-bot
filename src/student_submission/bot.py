"""Registration and submission handling, independent of Cloudflare."""

import json
import re
from datetime import datetime, timedelta, timezone

from student_submission.homework import edit_types, load_types

# The standard Bot API refuses to download anything larger.
MAX_DOWNLOAD_BYTES = 20 * 1024 * 1024
MAX_NAME_LENGTH = 60
EDIT_BUTTON = "Edit homework types"
# Set while the bot waits for the teacher to type a new type's name.
ADDING_KEY = "config/adding_type"
CAMBODIA_TIME = timezone(timedelta(hours=7))


async def handle_update(update, store, telegram, teacher_chat_id):
    """Process one Telegram update."""
    if "callback_query" in update:
        query = update["callback_query"]
        data = query["data"]
        if data.startswith("homework:"):
            await choose_homework(query, store, telegram)
        elif str(query["from"]["id"]) == str(teacher_chat_id):
            await edit_from_button(query, store, telegram)
        return

    message = update.get("message")
    if not message or message["chat"]["type"] != "private":
        return

    chat_id = message["chat"]["id"]
    student = await load_student(store, chat_id)
    text = message.get("text", "").strip()
    command, _, argument = text.partition(" ")
    is_teacher = str(chat_id) == str(teacher_chat_id)
    if is_teacher and text and await store.get(ADDING_KEY):
        await store.put(ADDING_KEY, "")
        if not text.startswith("/") and text != EDIT_BUTTON:
            reply = await edit_types(store, "/addtype", text)
            await telegram.send(chat_id, reply)
            return
    if is_teacher and text == "/start":
        await telegram.send(chat_id, "Teacher menu is below.", keyboard=[EDIT_BUTTON])

    if text == "/id":
        await telegram.send(chat_id, f"Chat ID: {chat_id}")
    elif is_teacher and (text == EDIT_BUTTON or command == "/types"):
        await show_editor(store, telegram, chat_id)
    elif is_teacher and command in ("/addtype", "/removetype"):
        await telegram.send(chat_id, await edit_types(store, command, argument.strip()))
    elif text == "/start":
        if student and student["name"]:
            await ask_homework(store, telegram, chat_id)
        else:
            await save_student(store, chat_id, {"name": None, "homework": None})
            await telegram.send(chat_id, "Welcome! What is your full name?")
    elif student is None:
        await telegram.send(chat_id, "Please send /start to register.")
    elif not student["name"]:
        await register(store, telegram, chat_id, text)
    else:
        await receive_file(message, student, store, telegram, teacher_chat_id)


async def register(store, telegram, chat_id, name):
    """Save the student's name."""
    if not name or name.startswith("/") or len(name) > MAX_NAME_LENGTH:
        await telegram.send(chat_id, "Please type your full name.")
        return
    await save_student(store, chat_id, {"name": name, "homework": None})
    await telegram.send(chat_id, f"Thanks, {name}. You are registered.")
    await ask_homework(store, telegram, chat_id)


async def ask_homework(
    store, telegram, chat_id, text="Which homework are you submitting?"
):
    """Show one button per homework type."""
    types = await load_types(store)
    buttons = [(label, f"homework:{key}") for key, label in types.items()]
    await telegram.send(chat_id, text, buttons)


async def choose_homework(query, store, telegram):
    """Remember the homework type picked with a button."""
    await telegram.answer_callback(query["id"])
    chat_id = query["from"]["id"]
    key = query["data"].removeprefix("homework:")
    student = await load_student(store, chat_id)
    types = await load_types(store)
    if not student or not student["name"] or key not in types:
        await telegram.send(chat_id, "Please send /start first.")
        return
    await save_student(store, chat_id, {**student, "homework": key})
    await telegram.send(
        chat_id, f"Now send your {types[key]} as a PDF, photo or video."
    )


async def show_editor(store, telegram, chat_id):
    """Show the teacher a remove button per type and an add button."""
    types = await load_types(store)
    buttons = [(f"Remove {label}", f"remove:{key}") for key, label in types.items()]
    buttons.append(("Add a type", "add"))
    await telegram.send(chat_id, "Edit homework types:", buttons)


async def edit_from_button(query, store, telegram):
    """Handle the teacher's add and remove buttons."""
    await telegram.answer_callback(query["id"])
    chat_id = query["from"]["id"]
    if query["data"] == "add":
        await store.put(ADDING_KEY, "yes")
        await telegram.send(chat_id, "Type the name of the new homework type.")
        return
    key = query["data"].removeprefix("remove:")
    await telegram.send(chat_id, await edit_types(store, "/removetype", key))
    await show_editor(store, telegram, chat_id)


def find_file(message):
    """Return (file, extension, is_video) for an upload, or None."""
    if "photo" in message:
        return message["photo"][-1], "jpg", False  # last size is the largest
    if "video" in message:
        return message["video"], "mp4", True
    if "document" in message:
        document = message["document"]
        mime = document.get("mime_type", "")
        extension = document.get("file_name", "").rpartition(".")[2].lower()
        is_video = mime.startswith("video/")
        if is_video or mime == "application/pdf" or mime.startswith("image/"):
            return document, extension or "bin", is_video
    return None


async def receive_file(message, student, store, telegram, teacher_chat_id):
    """Store an upload, and forward videos to the teacher."""
    chat_id = message["chat"]["id"]
    types = await load_types(store)
    # Albums arrive as separate messages; they all belong to one submission.
    album = message.get("media_group_id")
    same_album = album is not None and album == student.get("album")
    homework = student["album_homework"] if same_album else student["homework"]

    if homework not in types:
        await ask_homework(
            store, telegram, chat_id,
            "Choose the homework type first, then send your file.",
        )
        return
    found = find_file(message)
    if not found:
        await telegram.send(chat_id, "Please send a PDF, photo or video.")
        return

    file, extension, is_video = found
    label = types[homework]
    sent = datetime.fromtimestamp(message["date"], CAMBODIA_TIME)
    too_large = file.get("file_size", 0) > MAX_DOWNLOAD_BYTES

    if too_large and not (is_video and teacher_chat_id):
        await telegram.send(chat_id, "That file is over 20 MB. Please send a smaller one.")
        return

    if not too_large:
        name = re.sub(r"[\s/\\]+", "-", student["name"])
        key = (
            f"submissions/{homework}/{name}-{chat_id}/"
            f"{sent:%Y-%m-%d}-{file['file_unique_id']}.{extension}"
        )
        await store.put(key, await telegram.download(file["file_id"]))

    if is_video and teacher_chat_id:
        caption = f"{student['name']} | {label} | {sent:%d %b %Y %H:%M}"
        await telegram.copy(teacher_chat_id, chat_id, message["message_id"], caption)

    if same_album:
        return
    # The next submission needs a fresh choice.
    used = {"homework": None, "album": album, "album_homework": homework}
    await save_student(store, chat_id, {**student, **used})
    await ask_homework(
        store, telegram, chat_id,
        f"Received your {label}. To send another, choose its type.",
    )


async def load_student(store, chat_id):
    """Return the student's record, or None."""
    record = await store.get(f"students/{chat_id}.json")
    return json.loads(record) if record else None


async def save_student(store, chat_id, student):
    """Write the student's record."""
    await store.put(f"students/{chat_id}.json", json.dumps(student))
