from __future__ import annotations

import socket


def best_lan_ips() -> list[str]:
    ips: list[str] = []

    def _add(ip: str) -> None:
        if not ip:
            return
        if ip.startswith("127.") or ip == "0.0.0.0":
            return
        if ip.startswith("169.254."):
            return
        if ip not in ips:
            ips.append(ip)

    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            _add(s.getsockname()[0])
        finally:
            s.close()
    except OSError:
        pass

    try:
        hostname = socket.gethostname()
        for fam, _, _, _, sockaddr in socket.getaddrinfo(hostname, None):
            if fam == socket.AF_INET:
                _add(sockaddr[0])
    except OSError:
        pass

    if not ips:
        ips.append("127.0.0.1")
    return ips

