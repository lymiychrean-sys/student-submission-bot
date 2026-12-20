import asyncio

import pytest

from student_submission.bot import MAX_DOWNLOAD_BYTES, handle_update

STUDENT, TEACHER = 111, 999


class FakeStore(dict):
    async def get(self, key):
        return super().get(key)

    async def put(self, key, data):
        self[key] = data


class FakeTelegram:
    def __init__(self):
        self.sent, self.copies, self.keyboards = [], [], []
        self.to_teacher = []

    async def send(self, chat_id, text, buttons=(), keyboard=()):
        self.sent.append(text)
        if chat_id == TEACHER:
            self.to_teacher.append(text)
        self.keyboards += keyboard

    async def answer_callback(self, query_id):
        pass

    async def copy(self, to_chat_id, from_chat_id, message_id, caption):
        self.copies.append((to_chat_id, caption))

    async def download(self, file_id):
        return b"data"


@pytest.fixture
def bot():
    store, telegram = FakeStore(), FakeTelegram()

    def send(**content):
        message = {"message_id": 1, "date": 1797670800, "chat": {"id": STUDENT, "type": "private"}}
        update = {"message": message | content}
        asyncio.run(handle_update(update, store, telegram, TEACHER))

    def tap(data):
        update = {"callback_query": {"id": "q", "from": {"id": STUDENT}, "data": data}}
        asyncio.run(handle_update(update, store, telegram, TEACHER))

    return send, tap, store, telegram


def register(send, tap):
    send(text="/start")
    send(text="Sok Dara")
    tap("homework:reading")


def submissions(store):
    return [key for key in store if key.startswith("submissions/")]


def pdf(size=100):
    return {"file_id": "f", "file_unique_id": "u", "file_size": size,
            "file_name": "a.pdf", "mime_type": "application/pdf"}


def test_unregistered_upload_is_not_stored(bot):
    send, _, store, telegram = bot
    send(document=pdf())
    assert not store
    assert "/start" in telegram.sent[-1]


def test_pdf_is_stored_with_name_type_and_date(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    send(document=pdf())
    assert submissions(store) == ["submissions/reading/Sok-Dara-111/2026-12-19-u.pdf"]
    assert not telegram.copies


def test_video_is_stored_and_copied_to_teacher(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    send(video={"file_id": "f", "file_unique_id": "v", "file_size": 100})
    assert len(submissions(store)) == 1
    assert telegram.copies[0][0] == TEACHER
    assert "Sok Dara | Reading" in telegram.copies[0][1]


def test_large_video_is_only_copied(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    send(video={"file_id": "f", "file_unique_id": "v", "file_size": MAX_DOWNLOAD_BYTES + 1})
    stored = submissions(store)
    assert [name.rpartition(".")[2] for name in stored] == ["large"]
    assert len(telegram.copies) == 1


def teacher(store, telegram, text):
    message = {"message_id": 2, "date": 0, "text": text,
               "chat": {"id": TEACHER, "type": "private"}}
    asyncio.run(handle_update({"message": message}, store, telegram, str(TEACHER)))
    return telegram.sent[-1]


def test_teacher_can_add_and_remove_types(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    assert "Mock Test" in teacher(store, telegram, "/addtype Mock Test")
    tap("homework:mock-test")
    send(document=pdf())
    assert submissions(store)[0].startswith("submissions/mock-test/")
    assert "Mock Test" not in teacher(store, telegram, "/removetype Mock Test")


def test_removed_type_asks_student_to_choose_again(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    teacher(store, telegram, "/removetype Reading")
    send(document=pdf())
    assert not submissions(store)
    assert telegram.sent[-1].startswith("Tap your homework type first")


def test_only_teacher_gets_types_button(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    send(text="/start")
    assert not telegram.keyboards
    teacher(store, telegram, "/start")
    assert telegram.keyboards == ["Edit homework types", "Add answer key"]
    assert teacher(store, telegram, "Edit homework types") == "Edit homework types:"


def press(store, telegram, who, data):
    update = {"callback_query": {"id": "q", "from": {"id": who}, "data": data}}
    asyncio.run(handle_update(update, store, telegram, str(TEACHER)))


def test_teacher_edits_types_with_buttons(bot):
    _, _, store, telegram = bot
    press(store, telegram, TEACHER, "add")
    assert "Mock Test" in teacher(store, telegram, "Mock Test")
    press(store, telegram, TEACHER, "remove:mock-test")
    assert "mock-test" not in store["config/homework.json"]


def test_students_cannot_use_edit_buttons(bot):
    _, _, store, telegram = bot
    press(store, telegram, STUDENT, "remove:reading")
    assert not store


def test_students_cannot_edit_types(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    send(text="/addtype Free Marks")
    assert "config/homework.json" not in store


def test_works_before_teacher_is_set(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    message = {"message_id": 1, "date": 0, "chat": {"id": STUDENT, "type": "private"},
               "video": {"file_id": "f", "file_unique_id": "v", "file_size": 100}}
    asyncio.run(handle_update({"message": message}, store, telegram, None))
    assert len(submissions(store)) == 1
    assert not telegram.copies


def test_each_submission_needs_a_new_choice(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    send(document=pdf())
    send(document=pdf() | {"file_unique_id": "second"})
    assert len(submissions(store)) == 1
    assert telegram.sent[-1].startswith("Tap your homework type first")


def test_album_counts_as_one_submission(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    for photo_id in ("one", "two"):
        send(media_group_id="a", photo=[{"file_id": "f", "file_unique_id": photo_id}])
    assert len(submissions(store)) == 2
    assert sum(text.startswith("Got your") for text in telegram.sent) == 1


def test_teacher_is_told_once_about_new_work(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    for photo_id in ("one", "two"):
        send(media_group_id="a", photo=[{"file_id": "f", "file_unique_id": photo_id}])
    [notice] = telegram.to_teacher
    assert notice.startswith("Sok Dara sent Reading (")


def test_large_pdf_is_rejected(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    send(document=pdf(MAX_DOWNLOAD_BYTES + 1))
    assert not submissions(store)
    assert "20 MB" in telegram.sent[-1]


def teacher_update(store, telegram, data=None, **content):
    if data:
        update = {"callback_query": {"id": "q", "from": {"id": TEACHER}, "data": data}}
    else:
        message = {"message_id": 1, "date": 1797670800, "chat": {"id": TEACHER, "type": "private"}}
        update = {"message": message | content}
    asyncio.run(handle_update(update, store, telegram, TEACHER))


def test_teacher_adds_an_answer_key(bot):
    _, _, store, telegram = bot
    teacher_update(store, telegram, text="Add answer key")
    teacher_update(store, telegram, data="key:reading")
    teacher_update(store, telegram, document=pdf())
    assert store["keys/Reading.pdf"] == b"data"
    assert "Saved" in telegram.sent[-1]
    assert not submissions(store)


def test_text_cancels_waiting_for_a_key(bot):
    _, _, store, telegram = bot
    teacher_update(store, telegram, data="key:reading")
    teacher_update(store, telegram, text="/types")
    teacher_update(store, telegram, document=pdf())
    assert not [key for key in store if key.startswith("keys/")]


def test_students_cannot_add_answer_keys(bot):
    send, tap, store, telegram = bot
    register(send, tap)
    tap("key:reading")
    send(document=pdf())
    assert not [key for key in store if key.startswith("keys/")]
