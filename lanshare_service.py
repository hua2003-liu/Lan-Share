from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Optional

from lanshare_util import human_size


def safe_filename(name: str) -> str:
    name = name.replace("\\", "/").split("/")[-1].strip()
    name = "".join(ch for ch in name if ch not in "\x00")
    if not name or name in {".", ".."}:
        return "file"
    return name


def ensure_unique_path(dst_dir: Path, filename: str) -> Path:
    base = safe_filename(filename)
    candidate = dst_dir / base
    if not candidate.exists():
        return candidate
    stem = candidate.stem
    suffix = candidate.suffix
    for i in range(1, 10_000):
        candidate = dst_dir / f"{stem} ({i}){suffix}"
        if not candidate.exists():
            return candidate
    raise RuntimeError("无法生成不冲突的文件名")


def list_shared_files(shared_dir: Path) -> list[dict[str, str]]:
    entries: list[dict[str, str]] = []
    for p in sorted(shared_dir.iterdir(), key=lambda x: (not x.is_file(), x.name.lower())):
        if not p.is_file():
            continue
        st = p.stat()
        entries.append(
            {
                "name": p.name,
                "size": human_size(st.st_size),
                "mtime": dt.datetime.fromtimestamp(st.st_mtime).astimezone().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
    return entries


def resolve_shared_file(shared_dir: Path, name: str) -> tuple[Optional[Path], bool]:
    safe = safe_filename(name)
    root = shared_dir.resolve()
    path = (root / safe).resolve()
    if path == root or root not in path.parents:
        return None, True
    if not path.exists() or not path.is_file():
        return None, False
    return path, False


class LanShareService:
    def __init__(self, shared_dir: Path):
        self._shared_dir = shared_dir.resolve()

    @property
    def shared_dir(self) -> Path:
        return self._shared_dir

    def list_files(self) -> list[dict[str, str]]:
        return list_shared_files(self._shared_dir)

    def resolve_download(self, name: str) -> Optional[Path]:
        path, bad_request = resolve_shared_file(self._shared_dir, name)
        if bad_request:
            raise ValueError("bad filename")
        return path

    def open_new_upload_target(self, filename: str) -> Path:
        return ensure_unique_path(self._shared_dir, safe_filename(filename))

