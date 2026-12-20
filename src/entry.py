"""Cloudflare Worker that receives the Telegram webhook."""

from workers import Response, WorkerEntrypoint

from student_submission.bot import handle_update
from student_submission.telegram import Telegram


class Storage:
    """Text and file storage in the R2 bucket."""

    def __init__(self, bucket):
        self.bucket = bucket

    async def get(self, key):
        found = await self.bucket.get(key)
        return await found.text() if found else None

    async def put(self, key, data):
        await self.bucket.put(key, data)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if request.method != "POST" or secret != self.env.WEBHOOK_SECRET:
            return Response("Forbidden", status=403)
        await handle_update(
            await request.json(),
            Storage(self.env.BUCKET),
            Telegram(self.env.BOT_TOKEN, self.env.TELEGRAM_API),
            # Unset until the teacher gets it from the bot with /id.
            getattr(self.env, "TEACHER_CHAT_ID", None),
        )
        return Response("OK")
