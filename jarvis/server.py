"""Local web server: serves the HUD dashboard and a small JSON API.
Run with:  python -m jarvis.server   then open http://127.0.0.1:8765"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import config, voice
from .brain import Brain

WEB_DIR = config.ROOT / "web"
brain = None  # created in main() so tests can inject their own


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep the console quiet
        pass

    def _json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        if self.path == "/api/state":
            m = brain.memory
            return self._json({"mode": brain.mode, "user": config.USER_NAME,
                               "premium_voice": voice.elevenlabs_available(),
                               "facts": m.facts(), "todos": m.todos(), "notes": m.search_notes(),
                               "history": m.history()})
        path = "index.html" if self.path in ("/", "") else self.path.lstrip("/").split("?")[0]
        file = (WEB_DIR / path).resolve()
        if WEB_DIR.resolve() not in file.parents or not file.is_file():
            return self._json({"error": "not found"}, 404)
        ctype = {"html": "text/html", "js": "text/javascript", "css": "text/css"}.get(file.suffix[1:], "application/octet-stream")
        data = file.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        if self.path == "/api/chat":
            return self._json(brain.respond(self._body().get("text", "")))
        if self.path == "/api/clear":
            brain.memory.clear_history()
            return self._json({"ok": True})
        if self.path == "/api/speak":
            if not voice.elevenlabs_available():
                return self._json({"error": "no premium voice"}, 400)
            try:
                audio = voice.synthesize(self._body().get("text", ""))
            except Exception as e:
                return self._json({"error": str(e)}, 502)
            self.send_response(200)
            self.send_header("Content-Type", "audio/mpeg")
            self.send_header("Content-Length", str(len(audio)))
            self.end_headers()
            self.wfile.write(audio)
            return
        self._json({"error": "not found"}, 404)


def main():
    global brain
    brain = Brain()
    server = ThreadingHTTPServer((config.HOST, config.PORT), Handler)
    print(f"J.A.R.V.I.S. online ({brain.mode} mode) at http://{config.HOST}:{config.PORT}")
    print("Open that link in Chrome or Edge for voice. Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nPowering down. Goodbye.")


if __name__ == "__main__":
    main()
