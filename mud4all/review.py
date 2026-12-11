"""Releitura das últimas linhas recebidas do MUD (Alt+1 a Alt+9)."""

from __future__ import annotations

from collections import deque
from typing import Optional

MAX_LINES = 9


class RecentLines:
    """Guarda as últimas linhas com texto; as vazias não contam."""

    def __init__(self) -> None:
        self._lines: deque = deque(maxlen=MAX_LINES)

    def add(self, text: str) -> None:
        """Guarda a linha recebida; linhas em branco não contam."""
        text = text.strip()
        if text:
            self._lines.append(text)

    def get(self, number: int) -> Optional[str]:
        """A linha `number` contando de trás para frente (1 = a última), ou None."""
        if 1 <= number <= len(self._lines):
            return self._lines[-number]
        return None
