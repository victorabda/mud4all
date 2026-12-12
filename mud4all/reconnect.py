"""Reconexão automática: decide se e quando conectar de novo depois de uma queda.

Só vale para quedas: quem desconecta pelo programa, ou sai do jogo com um comando
como "quit", não é reconectado. São três tentativas, cada vez mais
espaçadas, para não insistir num servidor fora do ar nem brigar com outra sessão
do mesmo personagem.
"""

from __future__ import annotations

import time
from typing import Callable, Optional

DELAYS = (10, 30, 60)  # segundos antes de cada tentativa; depois da última, desiste
STABLE_AFTER = 60.0  # conexão que durou isto zera a contagem de tentativas
QUIT_WINDOW = 15.0  # queda até este tempo depois de um comando de saída é de propósito
# "0" é a opção de sair no menu dos MUDs da família Diku.
QUIT_COMMANDS = ("quit", "sair", "salir", "logout", "logoff", "0")


class Reconnector:
    """O estado de uma conexão (uma aba)."""

    def __init__(self, now: Callable[[], float] = time.monotonic) -> None:
        self.now = now
        self.reset()

    def reset(self) -> None:
        """O usuário conectou ou desconectou: começa do zero."""
        self.attempts = 0
        self.retrying = False  # há uma tentativa marcada ou em andamento
        self._connected_at: Optional[float] = None
        self._quit_at: Optional[float] = None

    def connected(self) -> None:
        """Avisa que a conexão foi feita: encerra as tentativas e passa a contar o tempo ligado."""
        self.retrying = False
        self._connected_at = self.now()
        self._quit_at = None

    def sent(self, command: str) -> None:
        """Guarda quando o jogador pediu para sair do jogo."""
        word = command.strip().lower()
        if word:
            self._quit_at = self.now() if word in QUIT_COMMANDS else None

    def lost(self) -> Optional[int]:
        """A conexão caiu. Devolve em quantos segundos tentar, ou None para não tentar."""
        now = self.now()
        if self._quit_at is not None and now - self._quit_at <= QUIT_WINDOW:
            self.reset()
            return None
        if self._connected_at is not None and now - self._connected_at >= STABLE_AFTER:
            self.attempts = 0
        self._connected_at = None
        return self._next()

    def failed(self) -> Optional[int]:
        """Uma tentativa de reconexão não conseguiu conectar."""
        return self._next()

    def _next(self) -> Optional[int]:
        if self.attempts >= len(DELAYS):
            self.retrying = False
            return None
        delay = DELAYS[self.attempts]
        self.attempts += 1
        self.retrying = True
        return delay
