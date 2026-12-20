"""Download submissions from R2 that are not in work/ yet.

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


def main():
    """Save each new submission under work/submissions/<student>/<type>/."""
    token = login_token()
    account = json.loads(request(token, f"{API}/accounts"))["result"][0]["id"]
    objects = f"{API}/accounts/{account}/r2/buckets/{BUCKET}/objects"
    params = {"prefix": "submissions/"}
    while True:
        query = urllib.parse.urlencode(params)
        page = json.loads(request(token, f"{objects}?{query}"))
        for item in page["result"]:
            _, homework, student, name = item["key"].split("/")
            path = ROOT / "work" / "submissions" / student / homework / name
            if not path.exists():
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(request(token, f"{objects}/{urllib.parse.quote(item['key'])}"))
                print(path.relative_to(ROOT))
        info = page.get("result_info") or {}
        if not info.get("is_truncated"):
            return
        params["cursor"] = info["cursor"]


if __name__ == "__main__":
    main()
