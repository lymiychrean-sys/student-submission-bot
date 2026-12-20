"""The homework types students can choose from, editable by the teacher."""

import json
import re

CONFIG_KEY = "config/homework.json"
# Telegram limits button data to 64 bytes, including the "homework:" prefix.
MAX_ID_BYTES = 50

DEFAULT_TYPES = {
    "writing-task-1": "Writing Task 1",
    "writing-task-2": "Writing Task 2",
    "reading": "Reading",
    "listening": "Listening",
    "speaking": "Speaking",
}


async def load_types(store):
    """Return {id: label}; each id also names its rubric folder."""
    saved = await store.get(CONFIG_KEY)
    return json.loads(saved) if saved else dict(DEFAULT_TYPES)


async def edit_types(store, command, label):
    """Apply /types, /addtype or /removetype and return the reply."""
    types = await load_types(store)
    key = re.sub(r"[\s/\\]+", "-", label.lower())

    if command == "/addtype":
        if not key or len(key.encode()) > MAX_ID_BYTES:
            return "Usage: /addtype Name (keep it short)"
        types[key] = label
    elif command == "/removetype":
        if key not in types:
            return "No such type. Send /types to see the list."
        if len(types) == 1:
            return "Keep at least one type."
        del types[key]

    if command != "/types":
        await store.put(CONFIG_KEY, json.dumps(types))
    return "Homework types:\n" + "\n".join(types.values())
