from __future__ import annotations

import json
import shutil
import sys
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional

from jinja2 import Environment, FileSystemLoader, select_autoescape

from lanshare_multipart import BoundedReader, NullSink, parse_header_value, parse_part_headers
from lanshare_service import LanShareService
from lanshare_util import human_size, now_local_str

_env = Environment(
    loader=FileSystemLoader(Path(__file__).parent / "templates"),
    autoescape=select_autoescape(["html"])
)


def render_index_page(base_url: str, shared_dir: Path, entries: list[dict[str, str]]) -> bytes:
    tmpl = _env.get_template("index.html")
    return tmpl.render(
        title="LanShare",
        base_url=base_url,
        shared_dir=str(shared_dir),
        now=now_local_str(),
        entries=entries
    ).encode("utf-8")


class LanShareServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, server_address, RequestHandlerClass, shared_dir: Path):
        super().__init__(server_address, RequestHandlerClass)
        self.service = LanShareService(shared_dir)


class LanShareHandler(BaseHTTPRequestHandler):
    server: LanShareServer

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in {"/", "/index.html"}:
            self._handle_index()
            return

        if path == "/api/files":
            self._handle_api_files()
            return

        if path.startswith("/files/"):
            name = urllib.parse.unquote(path[len("/files/"):])
            self._handle_download(name)
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def do_HEAD(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path.startswith("/files/"):
            name = urllib.parse.unquote(path[len("/files/"):])
            self._handle_download(name, head_only=True)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path == "/upload":
            self._handle_upload()
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not Found")

    def _base_url(self) -> str:
        host = self.headers.get("Host")
        if host:
            return f"http://{host}"
        addr = self.server.server_address
        if isinstance(addr, tuple) and len(addr) >= 2:
            return f"http://{addr[0]}:{addr[1]}"
        return "http://127.0.0.1"

    def _handle_index(self) -> None:
        base_url = self._base_url()
        entries = self.server.service.list_files()
        data = render_index_page(base_url, self.server.service.shared_dir, entries)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _handle_api_files(self) -> None:
        entries = self.server.service.list_files()
        data = json.dumps({"entries": entries}).encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _handle_download(self, name: str, head_only: bool = False) -> None:
        range_hdr = self.headers.get("Range")
        start = 0
        if range_hdr and range_hdr.startswith("bytes="):
            try:
                start = int(range_hdr[6:].split("-")[0])
            except (ValueError, IndexError):
                pass

        try:
            path = self.server.service.resolve_download(name)
        except ValueError:
            self.send_error(HTTPStatus.BAD_REQUEST, "Bad filename")
            return
        if path is None:
            self.send_error(HTTPStatus.NOT_FOUND, "File not found")
            return

        st = path.stat()
        file_size = st.st_size

        if start > 0:
            if start >= file_size:
                self.send_error(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE, "Range not satisfiable")
                return
            self.send_response(HTTPStatus.PARTIAL_CONTENT)
            self.send_header("Content-Range", f"bytes {start}-{file_size-1}/{file_size}")
            self.send_header("Content-Length", str(file_size - start))
        else:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Length", str(file_size))

        self.send_header("Content-Type", "application/octet-stream")
        quoted = urllib.parse.quote(path.name)
        self.send_header("Content-Disposition", f"attachment; filename*=UTF-8''{quoted}")
        self.end_headers()
        if head_only:
            return
        with path.open("rb") as f:
            if start > 0:
                f.seek(start)
            try:
                shutil.copyfileobj(f, self.wfile, length=256 * 1024)
            except (ConnectionResetError, BrokenPipeError):
                pass

    def _handle_upload(self) -> None:
        content_type = self.headers.get("Content-Type", "")
        main, params = parse_header_value(content_type)
        if main != "multipart/form-data":
            self.send_error(HTTPStatus.BAD_REQUEST, "Expected multipart/form-data")
            return
        boundary = params.get("boundary", "").encode("utf-8", "ignore")
        if not boundary:
            self.send_error(HTTPStatus.BAD_REQUEST, "Missing boundary")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0:
            self.send_error(HTTPStatus.BAD_REQUEST, "Missing Content-Length")
            return

        r = BoundedReader(self.rfile, length)
        first = r.read_line()
        expected = b"--" + boundary
        if not first.startswith(expected):
            self.send_error(HTTPStatus.BAD_REQUEST, "Bad multipart preamble")
            return
        if first == expected + b"--":
            self.send_response(HTTPStatus.SEE_OTHER)
            self.send_header("Location", "/")
            self.end_headers()
            return

        saved = 0
        marker = b"\r\n--" + boundary
        while True:
            header_raw = r.read_until(b"\r\n\r\n")
            headers = parse_part_headers(header_raw)
            cd_main, cd_params = parse_header_value(headers.get("content-disposition", ""))
            filename = cd_params.get("filename", "")
            field_name = cd_params.get("name", "")
            content_range = headers.get("content-range", "")

            sink = NullSink()
            dst_path: Optional[Path] = None
            if cd_main == "form-data" and field_name == "file" and filename:
                from lanshare_service import safe_filename
                safe = safe_filename(filename)
                existing = self.server.service.shared_dir / safe

                if content_range and existing.exists():
                    dst_path = existing
                    sink = existing.open("ab")
                else:
                    dst_path = self.server.service.open_new_upload_target(filename)
                    sink = dst_path.open("wb")

            try:
                r.stream_until(marker, sink)
            finally:
                if dst_path is not None and hasattr(sink, "close"):
                    sink.close()

            if dst_path is not None:
                saved += 1

            tail = r.read_exact(2)
            if tail == b"--":
                if r.peek(2) == b"\r\n":
                    r.read_exact(2)
                break
            if tail == b"\r\n":
                continue
            self.send_error(HTTPStatus.BAD_REQUEST, "Bad multipart boundary")
            return

        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers()
        self.wfile.write(json.dumps({"saved": saved}).encode("utf-8"))

    def log_message(self, format: str, *args) -> None:
        sys.stdout.write("%s - %s\n" % (self.address_string(), format % args))
