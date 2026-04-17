from __future__ import annotations


def parse_header_value(value: str) -> tuple[str, dict[str, str]]:
    parts = [p.strip() for p in value.split(";") if p.strip()]
    if not parts:
        return "", {}
    main = parts[0].lower()
    params: dict[str, str] = {}
    for p in parts[1:]:
        if "=" not in p:
            continue
        k, v = p.split("=", 1)
        k = k.strip().lower()
        v = v.strip()
        if len(v) >= 2 and v[0] == v[-1] == '"':
            v = v[1:-1]
        params[k] = v
    return main, params


def parse_part_headers(raw: bytes) -> dict[str, str]:
    text = raw.decode("utf-8", "replace")
    out: dict[str, str] = {}
    for line in text.split("\r\n"):
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        out[k.strip().lower()] = v.strip()
    return out


class NullSink:
    def write(self, data: bytes) -> int:
        return len(data)


class BoundedReader:
    def __init__(self, rfile, length: int):
        self._rfile = rfile
        self._remaining = max(0, int(length))
        self._buf = bytearray()

    def _read_more(self) -> bool:
        if self._remaining <= 0:
            return False
        chunk = self._rfile.read(min(65536, self._remaining))
        if not chunk:
            self._remaining = 0
            return False
        self._remaining -= len(chunk)
        self._buf.extend(chunk)
        return True

    def peek(self, n: int) -> bytes:
        while len(self._buf) < n and self._remaining > 0:
            if not self._read_more():
                break
        return bytes(self._buf[:n])

    def read_exact(self, n: int) -> bytes:
        while len(self._buf) < n and self._remaining > 0:
            if not self._read_more():
                break
        if len(self._buf) < n:
            raise ValueError("Unexpected end of body")
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def read_until(self, marker: bytes) -> bytes:
        if not marker:
            raise ValueError("Empty marker")
        while True:
            idx = self._buf.find(marker)
            if idx != -1:
                out = bytes(self._buf[:idx])
                del self._buf[: idx + len(marker)]
                return out
            if self._remaining <= 0:
                raise ValueError("Marker not found")
            self._read_more()

    def read_line(self) -> bytes:
        line = self.read_until(b"\n")
        if line.endswith(b"\r"):
            line = line[:-1]
        return line

    def stream_until(self, marker: bytes, out) -> None:
        if not marker:
            raise ValueError("Empty marker")
        keep = len(marker) - 1
        while True:
            idx = self._buf.find(marker)
            if idx != -1:
                if idx:
                    out.write(self._buf[:idx])
                del self._buf[: idx + len(marker)]
                return
            if self._remaining <= 0:
                raise ValueError("Marker not found")
            if keep > 0 and len(self._buf) > keep:
                out.write(self._buf[:-keep])
                del self._buf[:-keep]
            self._read_more()

