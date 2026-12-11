"""Os comandos do VipMud (manual, seção 5.2): nome, abreviação e o que o MUD4all faz com cada um."""

from __future__ import annotations

from functools import lru_cache
from typing import Dict, Optional, Tuple

# O que o MUD4all faz com o comando.
SUPPORTED = "supported"
IGNORED = "ignored"  # reconhecido, mas sem efeito: só existe no VipMud ou é feito de outro jeito

# Posição dos argumentos que são blocos de script (para conferir o que há dentro deles).
# -1 = o último argumento.
COMMANDS: Dict[str, Tuple[str, Tuple[int, ...]]] = {
    "abort": (SUPPORTED, ()),
    "additem": (SUPPORTED, ()),
    "alarm": (SUPPORTED, (-1,)),
    "alias": (SUPPORTED, (1,)),
    "automenu": (IGNORED, ()),
    "bell": (SUPPORTED, ()),
    "break": (IGNORED, ()),
    "character": (IGNORED, ()),
    "class": (SUPPORTED, ()),
    "clipboard": (SUPPORTED, ()),
    "close": (SUPPORTED, ()),
    "configure": (SUPPORTED, ()),
    "connect": (IGNORED, ()),
    "delclass": (SUPPORTED, ()),
    "delfile": (SUPPORTED, ()),
    "direction": (SUPPORTED, ()),
    "edit": (IGNORED, ()),
    "endrecord": (SUPPORTED, ()),
    "erase": (SUPPORTED, ()),
    "execute": (SUPPORTED, (0,)),
    "file": (SUPPORTED, ()),
    "find": (SUPPORTED, ()),
    "forall": (SUPPORTED, (1,)),
    "gagline": (SUPPORTED, ()),
    "gagon": (SUPPORTED, ()),
    "if": (SUPPORTED, (1, 2)),
    "ignore": (SUPPORTED, ()),
    "key": (SUPPORTED, (1,)),
    "killall": (SUPPORTED, ()),
    "load": (SUPPORTED, ()),
    "math": (SUPPORTED, ()),
    "offline": (IGNORED, ()),
    "ok": (SUPPORTED, ()),
    "passthru": (SUPPORTED, ()),
    "pause": (SUPPORTED, ()),
    "pick": (SUPPORTED, ()),
    "pc": (SUPPORTED, ()),
    "play": (SUPPORTED, ()),
    "playloop": (SUPPORTED, ()),
    "prompt": (SUPPORTED, ()),
    "quiet": (SUPPORTED, ()),
    "quit": (IGNORED, ()),
    "read": (SUPPORTED, ()),
    "record": (SUPPORTED, ()),
    "reload": (SUPPORTED, ()),
    "reset": (SUPPORTED, ()),
    "save": (IGNORED, ()),
    "say": (SUPPORTED, ()),
    "send": (SUPPORTED, ()),
    "setspeech": (SUPPORTED, ()),
    "stop": (SUPPORTED, ()),
    "substitute": (SUPPORTED, ()),
    "syskey": (IGNORED, ()),
    "tab": (SUPPORTED, ()),
    "trigger": (SUPPORTED, (1,)),
    "unalarm": (SUPPORTED, ()),
    "unalias": (SUPPORTED, ()),
    "unclass": (SUPPORTED, ()),
    "ungagline": (SUPPORTED, ()),
    "ungagon": (SUPPORTED, ()),
    "unkey": (SUPPORTED, ()),
    "unload": (SUPPORTED, ()),
    "unpause": (SUPPORTED, ()),
    "untab": (SUPPORTED, ()),
    "until": (SUPPORTED, (1,)),
    "untrigger": (SUPPORTED, ()),
    "unvariable": (SUPPORTED, ()),
    "variable": (SUPPORTED, ()),
    "wait": (SUPPORTED, ()),
    "while": (SUPPORTED, (1,)),
    "window": (IGNORED, ()),
    "write": (SUPPORTED, ()),
}

# Os que têm versão "global" (#gvar, #galias...): valem para todas as abas.
GLOBAL_CAPABLE = {
    "variable", "alias", "trigger", "key", "math", "unvariable", "unalias", "untrigger", "unkey", "class",
    "additem",
}

NO_ABBREVIATION = {"killall"}  # o manual diz que não pode ser abreviado

# Abreviações usadas no manual e nos exemplos que não são prefixo único.
ABBREVIATIONS = {"var": "variable", "unvar": "unvariable", "sub": "substitute", "conf": "configure",
                 "char": "character", "exec": "execute", "dir": "direction", "end": "endrecord"}


class UnknownCommand(Exception):
    """Comando `#` que não existe, ou abreviação que serve para mais de um."""

    def __init__(self, name: str, ambiguous: bool = False) -> None:
        super().__init__(name)
        self.name, self.ambiguous = name, ambiguous


def _plain(name: str) -> Optional[str]:
    """Nome completo de um comando sem o "g" de global, ou None se não existe."""
    if name in COMMANDS:
        return name
    if name in ABBREVIATIONS:
        return ABBREVIATIONS[name]
    found = [c for c in COMMANDS if c.startswith(name) and c not in NO_ABBREVIATION]
    if len(found) == 1:
        return found[0]
    if len(found) > 1:
        raise UnknownCommand(name, ambiguous=True)
    return None


@lru_cache(maxsize=1024)
def resolve(name: str) -> Tuple[str, bool]:
    """(nome completo, é global). `name` vem sem o `#`, em minúsculas."""
    name = name.lower()
    if name in COMMANDS or name in ABBREVIATIONS:
        return _plain(name), False
    if name.startswith("g") and len(name) > 1:
        try:
            plain = _plain(name[1:])
        except UnknownCommand:
            plain = None
        if plain in GLOBAL_CAPABLE:
            return plain, True
    plain = _plain(name)
    if plain is None:
        raise UnknownCommand(name)
    return plain, False
