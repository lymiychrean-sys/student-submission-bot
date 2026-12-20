"""Local page for reviewing marked work: uv run python dashboard/app.py"""

import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

import archive
import late
import results
import speaking

PORT = 8765
PAGE = Path(__file__).with_name("page.html")


class Handler(BaseHTTPRequestHandler):
    """Serve the page, the marked PDFs and the review actions."""

    folder = results.ROOT / "work" / "marked"
    lock = threading.Lock()

    def reply(self, body, content_type="application/json", status=200, filename=None):
        if content_type == "application/json" and not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        if filename:
            name = quote(filename)
            self.send_header("Content-Disposition", f"inline; filename*=UTF-8''{name}")
        self.end_headers()
        self.wfile.write(body)

    def submissions(self):
        """The fetched files that the marked folder was made from."""
        return self.folder.parent / "submissions"

    def reply_video(self, path):
        """Send a video, or the part of it that the player asks for."""
        key, _, number = path.rpartition("/")
        video = speaking.videos(self.submissions(), key)[int(number)]
        size = video.stat().st_size
        start, _, end = self.headers.get("Range", "bytes=0-").partition("=")[2].partition("-")
        start = int(start or 0)
        end = min(int(end or size - 1), size - 1)
        self.send_response(206)
        self.send_header("Content-Type", "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.end_headers()
        with video.open("rb") as file:
            file.seek(start)
            try:
                self.wfile.write(file.read(end - start + 1))
            except (BrokenPipeError, ConnectionResetError):
                pass  # the player stops a download when it seeks

    def waiting(self):
        """Speaking work still to be scored, keyed by its relative path."""
        return {w["id"]: w for w in speaking.waiting(self.submissions(), self.folder)}

    def speaking_done(self):
        """Speaking reports already made, with their videos, keyed by path."""
        done = {k: r for k, r in results.load(self.folder).items() if "parts" in r}
        for key, result in done.items():
            stored = speaking.videos(self.submissions(), key)
            result["videos"] = [file.suffix.lower() != ".large" for file in stored]
        return done

    def is_local(self):
        """Refuse requests that reach this server under another host name."""
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        path = unquote(self.path.split("?")[0])
        if not self.is_local():
            self.reply({}, status=403)
        elif path == "/":
            self.reply(PAGE.read_bytes(), "text/html; charset=utf-8")
        elif path in ("/lumi.png", "/tab.png"):
            self.reply(PAGE.with_name(path[1:]).read_bytes(), "image/png")
        elif path == "/sentences":
            self.reply(speaking.SENTENCES.read_bytes(), "application/json; charset=utf-8")
        elif path == "/results":
            done = results.load(self.folder) | self.speaking_done() | self.waiting()
            for key, result in done.items():
                result["late"] = late.is_late(self.folder.parent, key)
            self.reply(list(done.values()))
        elif path.startswith("/video/") and path[7:].rpartition("/")[0] in (
                self.waiting() | self.speaking_done()):
            self.reply_video(path[7:])
        elif path.startswith("/pdf/") and path[5:] in results.load(self.folder):
            pdf = self.folder / f"{path[5:]}.pdf"
            filename = results.load(self.folder)[path[5:]]["filename"]
            self.reply(pdf.read_bytes(), "application/pdf", filename=filename)
        else:
            self.reply({}, status=404)

    def do_POST(self):
        # Another website cannot send JSON here without permission we never give.
        if not self.is_local() or self.headers.get("Content-Type") != "application/json":
            self.reply({}, status=403)
            return
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        with self.lock:
            if self.path == "/score" and data["id"] in self.waiting() | self.speaking_done():
                stored = speaking.videos(self.submissions(), data["id"])
                speaking.score(self.folder, data["id"], data["bands"], data["parts"],
                               data["sentences"], data["comments"], data["own"],
                               [file.name for file in stored])
                self.reply({})
            elif self.path == "/review" and data["id"] in results.load(self.folder):
                results.review(self.folder, data["id"], data["feedback"], data["approved"])
                self.reply({})
            elif self.path == "/remove" and data.get("all") is True:
                archive.remove_all(self.folder)
                self.reply({})
            elif self.path == "/remove" and data.get("id") in (
                    results.load(self.folder) | self.waiting()):
                archive.remove(self.folder, data["id"])
                self.reply({})
            elif self.path == "/send":
                sent, failed = results.send_approved(self.folder, skip=self.waiting())
                self.reply({"sent": sent, "failed": failed})
            else:
                self.reply({}, status=404)


def main():
    """Start the dashboard and open it in the browser."""
    if len(sys.argv) > 1:
        Handler.folder = Path(sys.argv[1]).resolve()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    address = f"http://127.0.0.1:{PORT}"
    print(f"Dashboard at {address} (Ctrl+C to stop)")
    if len(sys.argv) == 1:
        webbrowser.open(address)
    server.serve_forever()


if __name__ == "__main__":
    main()
