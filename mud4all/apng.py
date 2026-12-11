"""Separa os quadros de um PNG animado (APNG): o wx só mostra o primeiro."""

from __future__ import annotations

import struct
import zlib

SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _chunks(data: bytes):
    i = len(SIGNATURE)
    while i + 8 <= len(data):
        size, kind = struct.unpack(">I4s", data[i:i + 8])
        yield kind, data[i + 8:i + 8 + size]
        i += size + 12


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def frames(data: bytes) -> list[tuple[bytes, int]]:
    """Devolve cada quadro como um PNG comum, com a duração em milissegundos.

    Só trata quadros do tamanho da imagem inteira, que substituem o anterior. Um PNG sem
    animação, ou com quadros parciais, devolve a própria imagem com duração 0.
    """
    still = [(data, 0)]
    if not data.startswith(SIGNATURE):
        return still
    header, shared, found = b"", b"", []  # found: [duração, dados da imagem]
    for kind, body in _chunks(data):
        if kind == b"IHDR":
            header = body
        elif kind in (b"PLTE", b"tRNS"):
            shared += _chunk(kind, body)
        elif kind == b"fcTL":
            _seq, w, h, x, y, num, den, _dispose, blend = struct.unpack(">IIIIIHHBB", body)
            if (w, h) != struct.unpack(">II", header[:8]) or x or y or blend:
                return still
            found.append([round(1000 * num / (den or 100)), b""])
        elif kind == b"IDAT" and found:
            found[-1][1] += body
        elif kind == b"fdAT" and found:
            found[-1][1] += body[4:]  # os 4 primeiros bytes são o número de sequência
    if len(found) < 2:
        return still
    return [(SIGNATURE + _chunk(b"IHDR", header) + shared + _chunk(b"IDAT", pixels) + _chunk(b"IEND", b""), delay)
            for delay, pixels in found]
