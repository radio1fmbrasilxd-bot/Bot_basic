import os
import sys
import subprocess

from http.server import BaseHTTPRequestHandler, HTTPServer


bot_process = subprocess.Popen(
    [sys.executable, "-u", "main.py"]
)


class HealthHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        self.check_health()

    def do_HEAD(self):
        self.check_health()

    def check_health(self):

        if self.path != "/health":
            self.send_response(404)
            self.end_headers()
            return

        running = bot_process.poll() is None

        self.send_response(200 if running else 503)
        self.end_headers()

        if self.command != "HEAD":
            self.wfile.write(
                b"Bot is running" if running
                else b"Bot is offline"
            )

    def log_message(self, format, *args):
        pass


port = int(os.getenv("PORT", "10000"))

server = HTTPServer(
    ("0.0.0.0", port),
    HealthHandler
)

server.timeout = 1

print(f"Health server started on port {port}", flush=True)

try:
    while bot_process.poll() is None:
        server.handle_request()

finally:
    server.server_close()

    if bot_process.poll() is None:
        bot_process.terminate()
        bot_process.wait()
