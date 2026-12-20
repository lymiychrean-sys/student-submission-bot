"""Local page for reviewing marked work: uv run python dashboard/app.py"""

import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote

import results

PORT = 8765
PAGE = Path(__file__).with_name("page.html")


class Handler(BaseHTTPRequestHandler):
    """Serve the page, the marked PDFs and the review actions."""

    folder = results.ROOT / "work" / "marked"
    lock = threading.Lock()

    def reply(self, body, content_type="application/json", status=200, filename=None):
        if content_type == "application/json":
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

    def is_local(self):
        """Refuse requests that reach this server under another host name."""
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        path = unquote(self.path.split("?")[0])
        if not self.is_local():
            self.reply({}, status=403)
        elif path == "/":
            self.reply(PAGE.read_bytes(), "text/html; charset=utf-8")
        elif path == "/results":
            self.reply(list(results.load(self.folder).values()))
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
            if self.path == "/review" and data["id"] in results.load(self.folder):
                results.review(self.folder, data["id"], data["feedback"], data["approved"])
                self.reply({})
            elif self.path == "/send":
                sent, failed = results.send_approved(self.folder)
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
