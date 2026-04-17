from __future__ import annotations

import argparse
import threading
import webbrowser
from pathlib import Path
from typing import Iterable, Optional

from lanshare_http import LanShareHandler, LanShareServer
from lanshare_net import best_lan_ips
from lanshare_qr import render_terminal_qr
from lanshare_util import now_local_str


def print_startup_info(urls: Iterable[str], show_qr: bool) -> None:
    urls = list(urls)
    print(f"[LanShare] {now_local_str()}", flush=True)
    for u in urls:
        print(f"[LanShare] {u}", flush=True)
    if show_qr and urls:
        print(render_terminal_qr(urls[0]), flush=True)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="局域网文件共享：浏览器下载 + 上传保存到电脑")
    parser.add_argument("--dir", default=".", help="共享目录（默认当前目录）")
    parser.add_argument("--host", default="0.0.0.0", help="监听地址（默认 0.0.0.0）")
    parser.add_argument("--port", type=int, default=8000, help="端口（默认 8000，传 0 自动分配）")
    parser.add_argument("--no-open", action="store_true", help="不自动打开浏览器")
    parser.add_argument("--no-qr", action="store_true", help="不在终端输出二维码")
    args = parser.parse_args(argv)

    shared_dir = Path(args.dir).expanduser().resolve()
    shared_dir.mkdir(parents=True, exist_ok=True)

    httpd = LanShareServer((args.host, args.port), LanShareHandler, shared_dir=shared_dir)
    bind_host, bind_port = httpd.server_address[:2]

    ips = best_lan_ips()
    urls = [f"http://{ip}:{bind_port}/" for ip in ips] if bind_host == "0.0.0.0" else [f"http://{bind_host}:{bind_port}/"]
    print_startup_info(urls, show_qr=not args.no_qr)

    if not args.no_open and urls:
        def _open() -> None:
            try:
                webbrowser.open(urls[0])
            except Exception:
                pass

        threading.Thread(target=_open, daemon=True).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0

