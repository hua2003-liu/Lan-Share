from __future__ import annotations

import qrcode


def render_terminal_qr(text: str) -> str:
    q = qrcode.QRCode(border=2)
    q.add_data(text)
    q.make(fit=True)
    matrix = q.get_matrix()
    return "\n".join("".join("██" if cell else "  " for cell in row) for row in matrix)

