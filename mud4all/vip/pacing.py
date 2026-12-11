"""Fila de envio dos scripts: no máximo 20 comandos por segundo por aba.

Um alias de caminho manda 150 direções de uma vez; sem fila, o MUD descarta comandos
ou desconecta. Os primeiros 20 saem na hora; o resto segue no ritmo.
"""

from __future__ import annotations

from collections import deque
from typing import Callable, Deque, Optional

RATE = 20.0
MAX_QUEUE = 2000


class SendQueue:
    """Limita o ritmo de envio: o que passa do limite espera na fila."""

    def __init__(self, send: Callable[[str], None], schedule: Callable[[float, Callable[[], None]], object],
                 cancel: Callable[[object], None], now: Callable[[], float], rate: float = RATE) -> None:
        self._send, self._schedule, self._cancel, self._now = send, schedule, cancel, now
        self.rate = rate
        self.tokens = rate
        self._last = now()
        self.queue: Deque[str] = deque()
        self._timer: Optional[object] = None
        self.dropped = 0

    def _refill(self) -> None:
        now = self._now()
        self.tokens = min(self.rate, self.tokens + (now - self._last) * self.rate)
        self._last = now

    def put(self, command: str) -> None:
        """Envia já, se o ritmo permitir, ou põe na fila. Com a fila cheia, o comando é descartado."""
        self._refill()
        if not self.queue and self.tokens >= 1:
            self.tokens -= 1
            self._send(command)
            return
        if len(self.queue) >= MAX_QUEUE:
            self.dropped += 1
            return
        self.queue.append(command)
        self._arm()

    def _arm(self) -> None:
        if self._timer is None:
            self._timer = self._schedule(1.0 / self.rate, self._drain)

    def _drain(self) -> None:
        self._timer = None
        self._refill()
        while self.queue and self.tokens >= 1:
            self.tokens -= 1
            self._send(self.queue.popleft())
        if self.queue:
            self._arm()

    def clear(self) -> int:
        """Esvazia a fila e devolve quantos comandos deixaram de ser enviados."""
        count = len(self.queue)
        self.queue.clear()
        if self._timer is not None:
            self._cancel(self._timer)
            self._timer = None
        return count
