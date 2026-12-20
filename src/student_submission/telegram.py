"""Minimal Telegram Bot API client for Cloudflare Workers."""

import json

from workers import fetch


class Telegram:
    """The Bot API calls the bot needs."""

    def __init__(self, token, api="https://api.telegram.org"):
        self.token = token
        self.api = api

    async def call(self, method, payload):
        """Call a Bot API method and return its result."""
        response = await fetch(
            f"{self.api}/bot{self.token}/{method}",
            method="POST",
            headers={"Content-Type": "application/json"},
            body=json.dumps(payload),
        )
        data = await response.json()
        if not data["ok"]:
            raise RuntimeError(f"Telegram {method} failed: {data.get('description')}")
        return data["result"]

    async def send(self, chat_id, text, buttons=(), keyboard=()):
        """Send a message with inline buttons or a persistent keyboard."""
        payload = {"chat_id": chat_id, "text": text}
        if buttons:
            rows = [[{"text": label, "callback_data": data}] for label, data in buttons]
            payload["reply_markup"] = {"inline_keyboard": rows}
        if keyboard:
            payload["reply_markup"] = {
                "keyboard": [[{"text": label}] for label in keyboard],
                "resize_keyboard": True,
                "is_persistent": True,
            }
        await self.call("sendMessage", payload)

    async def answer_callback(self, query_id):
        """Stop the loading spinner on a tapped button."""
        await self.call("answerCallbackQuery", {"callback_query_id": query_id})

    async def copy(self, to_chat_id, from_chat_id, message_id, caption):
        """Copy a message to another chat with a new caption."""
        await self.call(
            "copyMessage",
            {
                "chat_id": to_chat_id,
                "from_chat_id": from_chat_id,
                "message_id": message_id,
                "caption": caption,
            },
        )

    async def download(self, file_id):
        """Return a file's contents as a JavaScript ArrayBuffer."""
        file = await self.call("getFile", {"file_id": file_id})
        response = await fetch(f"{self.api}/file/bot{self.token}/{file['file_path']}")
        if not response.ok:
            raise RuntimeError(f"Telegram download failed: {response.status}")
        return await response.js_object.arrayBuffer()
