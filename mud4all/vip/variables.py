"""Variáveis dos scripts: locais (de um mundo) e globais (de todas as abas).

Cada variável tem o valor atual e o padrão (`#var HP 50 100`; `#reset` volta ao padrão).
Os nomes não diferenciam maiúsculas. Tudo fica em `variables.json`:

    {"global": {"hp": {"name": "HP", "value": "50", "default": "100"}},
     "worlds": {"Nome do mundo": {...}}}
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple

from ..config import Broken, backup_broken, config_dir, read_json, write_json

MAX_VALUE = 100_000  # caracteres por variável
MAX_VARIABLES = 20_000  # por tabela


class VarTable:
    """Um conjunto de variáveis, sem diferenciar maiúsculas nos nomes."""

    def __init__(self) -> None:
        self._items: Dict[str, List[str]] = {}  # minúsculas → [nome, valor, padrão]
        self.dirty = False

    def __contains__(self, name: str) -> bool:
        return name.lower() in self._items

    def __len__(self) -> int:
        return len(self._items)

    def get(self, name: str) -> Optional[str]:
        """O valor da variável, ou None se não existir."""
        item = self._items.get(name.lower())
        return item[1] if item else None

    def default(self, name: str) -> Optional[str]:
        """O valor padrão da variável, ou None se ela não existir."""
        item = self._items.get(name.lower())
        return item[2] if item else None

    def set(self, name: str, value: str, default: Optional[str] = None) -> None:
        """Cria ou muda a variável, limitando o tamanho do valor e a quantidade de variáveis."""
        key = name.lower()
        value = value[:MAX_VALUE]
        item = self._items.get(key)
        if item is None:
            if len(self._items) >= MAX_VARIABLES:
                return
            self._items[key] = [name, value, value if default is None else default[:MAX_VALUE]]
        else:
            item[1] = value
            if default is not None:
                item[2] = default[:MAX_VALUE]
        self.dirty = True

    def remove(self, name: str) -> bool:
        """Apaga a variável. False se não existia."""
        found = self._items.pop(name.lower(), None) is not None
        self.dirty = self.dirty or found
        return found

    def clear(self) -> None:
        """Apaga todas."""
        if self._items:
            self._items.clear()
            self.dirty = True

    def reset(self) -> None:
        """Volta todas ao valor padrão."""
        for item in self._items.values():
            item[1] = item[2]
        self.dirty = True

    def items(self) -> Iterator[Tuple[str, str, str]]:
        """(nome, valor, padrão), em ordem alfabética."""
        for key in sorted(self._items):
            name, value, default = self._items[key]
            yield name, value, default

    def to_json(self) -> dict:
        """O formato gravado no variables.json."""
        return {key: {"name": n, "value": v, "default": d} for key, (n, v, d) in self._items.items()}

    @classmethod
    def from_json(cls, data) -> "VarTable":
        """Monta a tabela a partir do que foi gravado, ignorando o que estiver estragado."""
        table = cls()
        if isinstance(data, dict):
            for key, item in data.items():
                if isinstance(item, dict):
                    name = str(item.get("name", key))
                    table._items[name.lower()] = [name, str(item.get("value", "")),
                                                  str(item.get("default", item.get("value", "")))]
        return table


class VariableStore:
    """Os valores guardados entre uma sessão e outra."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or (config_dir() / "variables.json")
        self.shared = VarTable()
        self.worlds: Dict[str, VarTable] = {}
        self.backup: Optional[Path] = None
        self.load()

    def load(self) -> None:
        """Lê o variables.json. Se estiver com defeito, guarda uma cópia em `backup`."""
        try:
            raw = read_json(self.path)
        except Broken:
            self.backup = backup_broken(self.path)
            return
        if raw is None:
            return
        if not isinstance(raw, dict) or not isinstance(raw.get("worlds", {}), dict):
            self.backup = backup_broken(self.path)
            return
        self.shared = VarTable.from_json(raw.get("global", {}))
        self.worlds = {str(name): VarTable.from_json(data) for name, data in raw.get("worlds", {}).items()}

    def world(self, name: str) -> VarTable:
        """As variáveis do mundo, criando a tabela se for preciso."""
        return self.worlds.setdefault(name, VarTable())

    def save(self) -> None:
        """Grava o variables.json, sem os mundos que não têm variáveis."""
        data = {"global": self.shared.to_json(),
                "worlds": {name: t.to_json() for name, t in self.worlds.items() if len(t)}}
        write_json(self.path, data, private=True)

    def rename_world(self, old: str, new: str) -> None:
        """Passa as variáveis para o novo nome, se ele ainda não tiver as suas."""
        if old != new and old in self.worlds and new not in self.worlds:
            self.worlds[new] = self.worlds.pop(old)
            self.save()
