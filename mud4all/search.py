"""Busca no texto da saída (Ctrl+F, F3 e Shift+F3), linha por linha."""

from __future__ import annotations

import unicodedata
from typing import NamedTuple, Optional


class Match(NamedTuple):
    """Uma linha encontrada pela busca."""

    start: int  # posição do começo da linha no controle
    line: str


def fold(text: str) -> str:
    """Sem diferença de maiúsculas nem de acentos: "voce" acha "Você"."""
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def utf16_length(text: str) -> int:
    """Tamanho como o macOS e o Windows contam as posições (um emoji vale 2)."""
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def find_line(text: str, query: str, cursor: Optional[int] = None, older: bool = True,
              length=len) -> Optional[Match]:
    """Próxima linha com `query`, a partir da linha onde está o cursor (sem contá-la).

    `older` procura para cima (texto mais antigo); senão, para baixo. Sem cursor, a busca
    começa depois da última linha. `length` mede o texto na unidade das posições.
    """
    wanted = fold(query.strip())
    if not wanted:
        return None
    lines = text.split("\n")
    starts = []
    position = 0
    for line in lines:
        starts.append(position)
        position += length(line) + 1
    if cursor is None:
        current = len(lines)
    else:
        current = max((i for i, start in enumerate(starts) if start <= cursor), default=0)
    order = range(current - 1, -1, -1) if older else range(current + 1, len(lines))
    for i in order:
        if wanted in fold(lines[i]):
            return Match(starts[i], lines[i].strip())
    return None
