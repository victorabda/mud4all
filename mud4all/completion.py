"""Completar palavras na linha de comando (Ctrl+Espaço; Option+Espaço no macOS) e as palavras
guardadas pelo jogador. Sem wx.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, Iterable, List, NamedTuple, Optional

from .config import Broken, backup_broken, config_dir, read_json, write_json
from .search import fold

MIN_LENGTH = 3  # palavras menores que isto, vindas do texto do MUD, não são oferecidas
MAX_SAVED = 1000  # por mundo
MAX_SAVED_LENGTH = 100

_WORD = re.compile(r"[^\W_]+(?:['\-][^\W_]+)*")
_PREFIX = re.compile(r"[^\W_]+(?:['\-][^\W_]*)*$")


def candidates(prefix: str, saved: Iterable[str], lines: Iterable[str]) -> List[str]:
    """As palavras que começam com `prefix`: primeiro as guardadas, depois as do texto, da mais
    recente para a mais antiga. `lines` vem na ordem em que chegou.
    """
    wanted = fold(prefix)
    found: List[str] = []
    seen = set()

    def add(word: str) -> None:
        key = fold(word)
        if key.startswith(wanted) and key not in seen and word != prefix:
            seen.add(key)
            found.append(word)

    for word in saved:
        add(word)
    for line in reversed(list(lines)):
        for word in reversed(_WORD.findall(line)):
            if len(word) >= MIN_LENGTH:
                add(word)
    return found


class Completion(NamedTuple):
    """O que mudar na linha de comando para completar a palavra."""

    remove: int  # quantos caracteres apagar antes do cursor
    insert: str  # o que escrever no lugar
    original: bool  # a volta ao que o jogador tinha digitado


class Completer:
    """Lembra a última troca, para a tecla repetida passar à próxima candidata."""

    def __init__(self) -> None:
        self._before: Optional[str] = None  # o texto até o cursor depois da última troca
        self._choices: List[str] = []  # as candidatas e, no fim, o que foi digitado
        self._index = 0

    def complete(self, before: str, saved: Iterable[str], lines: Iterable[str]) -> Optional[Completion]:
        """`before` é o texto da linha de comando até o cursor. None = nada para completar."""
        if before == self._before:
            current = self._choices[self._index]
            self._index = (self._index + 1) % len(self._choices)
        else:
            match = _PREFIX.search(before)
            if match is None:
                self._before = None
                return None
            current = match.group(0)
            found = candidates(current, saved, lines)
            if not found:
                self._before = None
                return None
            self._choices = found + [current]
            self._index = 0
        word = self._choices[self._index]
        self._before = before[:len(before) - len(current)] + word
        return Completion(len(current), word, self._index == len(self._choices) - 1)


def word_at(line: str, column: int) -> str:
    """A palavra em que o cursor está (ou que acabou de terminar), ou ""."""
    for match in _WORD.finditer(line):
        if match.start() <= column <= match.end():
            return match.group(0)
    return ""


class WordStore:
    """As palavras e frases guardadas, por mundo ("" = abas sem mundo salvo)."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or (config_dir() / "words.json")
        self.worlds: Dict[str, List[str]] = {}
        self.backup: Optional[Path] = None
        self.load()

    def load(self) -> None:
        """Lê o words.json. Se estiver com defeito, guarda uma cópia em `backup` e começa vazio."""
        self.worlds = {}
        try:
            raw = read_json(self.path)
        except Broken:
            self.backup = backup_broken(self.path)
            return
        if raw is None:
            return
        worlds = raw.get("worlds") if isinstance(raw, dict) else None
        if not isinstance(worlds, dict):
            self.backup = backup_broken(self.path)
            return
        for name, words in worlds.items():
            if isinstance(words, list):
                self.worlds[name] = [w for w in words if isinstance(w, str) and w]

    def save(self) -> None:
        """Grava o words.json, sem os mundos que ficaram sem palavras."""
        write_json(self.path, {"worlds": {n: w for n, w in self.worlds.items() if w}}, private=True)

    def words(self, world: Optional[str]) -> List[str]:
        """Cópia das palavras guardadas do mundo; None é a aba sem mundo salvo."""
        return list(self.worlds.get(world or "", []))

    def add(self, world: Optional[str], word: str) -> bool:
        """Guarda no começo da lista (as mais novas são oferecidas antes). False se não couber."""
        word = " ".join(word.split())
        if not word or len(word) > MAX_SAVED_LENGTH:
            return False
        words = self.worlds.setdefault(world or "", [])
        if word in words:
            words.remove(word)
        elif len(words) >= MAX_SAVED:
            return False
        words.insert(0, word)
        self.save()
        return True

    def remove(self, world: Optional[str], word: str) -> bool:
        """Apaga a palavra, sem diferenciar maiúsculas, e grava. False se ela não estava guardada."""
        words = self.worlds.get(world or "", [])
        wanted = " ".join(word.split()).casefold()
        kept = [w for w in words if w.casefold() != wanted]
        if len(kept) == len(words):
            return False
        self.worlds[world or ""] = kept
        self.save()
        return True

    def rename_world(self, old: str, new: str) -> None:
        """Passa as palavras para o novo nome do mundo, juntando com as que já houver, e grava."""
        if old == new or old not in self.worlds:
            return
        moved = self.worlds.pop(old)
        target = self.worlds.setdefault(new, [])
        target.extend(w for w in moved if w not in target)
        self.save()
