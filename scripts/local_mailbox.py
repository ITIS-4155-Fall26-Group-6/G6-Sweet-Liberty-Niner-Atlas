"""Small local-only SMTP inbox used by the Niner Atlas email test launcher."""

from __future__ import annotations

import argparse
import html
import json
import re
import socketserver
import threading
import uuid
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


MESSAGE_ID = re.compile(r"^[a-f0-9-]+$")


class MailStore:
    def __init__(self, directory: Path):
        self.directory = directory
        self.directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.Lock()

    def add(self, raw_message: bytes) -> str:
        message_id = str(uuid.uuid4())
        with self.lock:
            (self.directory / f"{message_id}.eml").write_bytes(raw_message)
        return message_id

    def paths(self) -> list[Path]:
        with self.lock:
            return sorted(
                self.directory.glob("*.eml"),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )

    def read(self, message_id: str):
        if not MESSAGE_ID.fullmatch(message_id):
            return None
        path = self.directory / f"{message_id}.eml"
        if not path.is_file():
            return None
        return BytesParser(policy=policy.default).parsebytes(path.read_bytes())


class LocalSMTPHandler(socketserver.StreamRequestHandler):
    store: MailStore

    def reply(self, message: bytes):
        self.wfile.write(message + b"\r\n")

    def handle(self):
        self.reply(b"220 Niner Atlas local mailbox")
        data_mode = False
        message_lines: list[bytes] = []

        while True:
            line = self.rfile.readline()
            if not line:
                return

            if data_mode:
                if line == b".\r\n":
                    self.store.add(b"".join(message_lines))
                    message_lines.clear()
                    data_mode = False
                    self.reply(b"250 Message stored locally")
                else:
                    message_lines.append(line[1:] if line.startswith(b"..") else line)
                continue

            command = line.decode("ascii", errors="replace").strip().upper()
            if command.startswith("EHLO"):
                self.wfile.write(b"250-localhost\r\n250 SIZE 33554432\r\n")
            elif command.startswith("HELO"):
                self.reply(b"250 localhost")
            elif command.startswith("MAIL FROM") or command.startswith("RCPT TO"):
                self.reply(b"250 OK")
            elif command == "DATA":
                data_mode = True
                self.reply(b"354 End data with <CR><LF>.<CR><LF>")
            elif command in {"RSET", "NOOP"}:
                self.reply(b"250 OK")
            elif command == "QUIT":
                self.reply(b"221 Bye")
                return
            else:
                self.reply(b"250 OK")


class LocalSMTPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def message_text(message) -> str:
    if message.is_multipart():
        part = message.get_body(preferencelist=("plain",))
        return part.get_content() if part else ""
    return message.get_content()


def message_html(message) -> str | None:
    if not message.is_multipart() and message.get_content_type() == "text/html":
        return message.get_content()
    part = message.get_body(preferencelist=("html",)) if message.is_multipart() else None
    return part.get_content() if part else None


def message_summary(path: Path) -> dict:
    message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    return {
        "id": path.stem,
        "from": str(message.get("From", "")),
        "to": str(message.get("To", "")),
        "subject": str(message.get("Subject", "(no subject)")),
        "received": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
    }


def page(title: str, body: str, refresh: bool = False) -> bytes:
    refresh_tag = '<meta http-equiv="refresh" content="2">' if refresh else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  {refresh_tag}
  <title>{html.escape(title)}</title>
  <style>
    :root {{ color-scheme: light dark; font-family: system-ui, sans-serif; }}
    body {{ margin: 0 auto; max-width: 1050px; padding: 2rem; }}
    a {{ color: #55b986; }}
    .message {{ border: 1px solid #7776; border-radius: .6rem; display: block; margin: .75rem 0; padding: 1rem; text-decoration: none; }}
    .message:hover {{ border-color: #55b986; }}
    .meta {{ color: #888; font-size: .9rem; }}
    iframe {{ background: white; border: 1px solid #7776; border-radius: .4rem; min-height: 320px; width: 100%; }}
    pre {{ border: 1px solid #7776; border-radius: .4rem; overflow: auto; padding: 1rem; white-space: pre-wrap; }}
  </style>
</head>
<body>{body}</body>
</html>""".encode("utf-8")


class InboxHandler(BaseHTTPRequestHandler):
    store: MailStore

    def send_body(self, body: bytes, content_type: str, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        route = urlparse(self.path).path
        if route == "/api/messages":
            messages = [message_summary(path) for path in self.store.paths()]
            body = json.dumps({"service": "niner-atlas-local-mailbox", "total": len(messages), "messages": messages}).encode()
            self.send_body(body, "application/json")
            return

        if route == "/":
            summaries = [message_summary(path) for path in self.store.paths()]
            cards = "".join(
                f'<a class="message" href="/message/{item["id"]}">'
                f'<strong>{html.escape(item["subject"])}</strong>'
                f'<div class="meta">To: {html.escape(item["to"])} | From: {html.escape(item["from"])}</div></a>'
                for item in summaries
            )
            if not cards:
                cards = "<p>No messages yet. Request verification or select <strong>Send test</strong> in Niner Atlas.</p>"
            body = page("Niner Atlas local inbox", f"<h1>Niner Atlas local inbox</h1><p>This page refreshes automatically.</p>{cards}", refresh=True)
            self.send_body(body, "text/html; charset=utf-8")
            return

        match = re.fullmatch(r"/message/([^/]+)(/html)?", unquote(route))
        if match:
            message_id, html_suffix = match.groups()
            message = self.store.read(message_id)
            if message is None:
                self.send_error(HTTPStatus.NOT_FOUND)
                return
            if html_suffix:
                rendered = (message_html(message) or f"<pre>{html.escape(message_text(message))}</pre>").encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; img-src data:")
                self.send_header("Content-Length", str(len(rendered)))
                self.end_headers()
                self.wfile.write(rendered)
                return
            subject = html.escape(str(message.get("Subject", "(no subject)")))
            metadata = (
                f"<p><strong>From:</strong> {html.escape(str(message.get('From', '')))}<br>"
                f"<strong>To:</strong> {html.escape(str(message.get('To', '')))}</p>"
            )
            text = html.escape(message_text(message))
            frame = f'<iframe sandbox src="/message/{message_id}/html" title="Rendered email"></iframe>'
            body = page(subject, f'<p><a href="/">Back to inbox</a></p><h1>{subject}</h1>{metadata}{frame}<h2>Plain text</h2><pre>{text}</pre>')
            self.send_body(body, "text/html; charset=utf-8")
            return

        self.send_error(HTTPStatus.NOT_FOUND)

    def log_message(self, format, *args):
        return


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--storage", required=True, type=Path)
    parser.add_argument("--smtp-port", type=int, default=1025)
    parser.add_argument("--http-port", type=int, default=8025)
    args = parser.parse_args()

    store = MailStore(args.storage)
    LocalSMTPHandler.store = store
    InboxHandler.store = store

    smtp_server = LocalSMTPServer(("127.0.0.1", args.smtp_port), LocalSMTPHandler)
    smtp_thread = threading.Thread(target=smtp_server.serve_forever, daemon=True)
    smtp_thread.start()
    try:
        print(f"Niner Atlas local inbox: http://127.0.0.1:{args.http_port}", flush=True)
        ThreadingHTTPServer(("127.0.0.1", args.http_port), InboxHandler).serve_forever()
    finally:
        smtp_server.shutdown()
        smtp_server.server_close()


if __name__ == "__main__":
    main()
