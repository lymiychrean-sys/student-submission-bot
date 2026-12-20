"""Download new submissions and the teacher's answer keys from R2.

Uses the Cloudflare login from `uv run pywrangler login`.
"""

import json
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.cloudflare.com/client/v4"
BUCKET = "student-submissions"
ROOT = Path(__file__).parents[4]


def login_token():
    """Return the token of the current Wrangler login."""
    command = ["npx", "--yes", "wrangler", "auth", "token"]
    result = subprocess.run(command, capture_output=True, text=True, check=True)
    return result.stdout.split()[-1]


def request(token, url):
    """Return the body of an authorised GET request."""
    headers = {"Authorization": f"Bearer {token}"}
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers)) as response:
        return response.read()


def list_keys(token, objects, prefix):
    """Yield every stored object whose name starts with the prefix."""
    params = {"prefix": prefix}
    while True:
        query = urllib.parse.urlencode(params)
        page = json.loads(request(token, f"{objects}?{query}"))
        yield from page["result"]
        info = page.get("result_info") or {}
        if not info.get("is_truncated"):
            return
        params["cursor"] = info["cursor"]


def save(token, objects, key, path):
    """Download one object, and report it if the local file changed."""
    data = request(token, f"{objects}/{urllib.parse.quote(key)}")
    if not path.exists() or path.read_bytes() != data:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(path.relative_to(ROOT))


def archived():
    """Files the teacher removed in the dashboard; they are not downloaded again."""
    files = (ROOT / "work" / "archive").glob("*/submissions/*/*/*")
    return {file.parts[-3:] for file in files}


def main():
    """Save new submissions under work/ and current answer keys in answer-keys/."""
    token = login_token()
    account = json.loads(request(token, f"{API}/accounts"))["result"][0]["id"]
    objects = f"{API}/accounts/{account}/r2/buckets/{BUCKET}/objects"
    removed = archived()
    uploaded = {}
    for item in list_keys(token, objects, "submissions/"):
        key = item["key"]
        _, homework, student, name = key.split("/")
        uploaded[f"{student}/{homework}/{name}"] = item["last_modified"]
        path = ROOT / "work" / "submissions" / student / homework / name
        if not path.exists() and (student, homework, name) not in removed:
            save(token, objects, key, path)
    # The dashboard needs these to tell which work is late.
    (ROOT / "work").mkdir(exist_ok=True)
    (ROOT / "work" / "uploaded.json").write_text(json.dumps(uploaded, indent=2))
    # A key may be replaced, so each one is compared again.
    for item in list_keys(token, objects, "keys/"):
        key = item["key"]
        save(token, objects, key, ROOT / "answer-keys" / key.removeprefix("keys/"))


if __name__ == "__main__":
    main()
