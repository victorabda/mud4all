"""Junta os arquivos importados, as variáveis guardadas e os interpretadores das abas.

Usado pela janela e pelo modo terminal (sem wx).
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from ..config import config_dir
from .interpreter import Host, Interpreter, Runtime
from .library import Library, ScriptFile
from .variables import VariableStore, VarTable

SAVE_EVERY = 2.0  # segundos entre gravações das variáveis


class ScriptManager:
    """O que as abas dividem: arquivos importados, variáveis guardadas e o Runtime comum."""

    def __init__(self, root: Optional[Path] = None, variables_path: Optional[Path] = None,
                 now: Callable[[], float] = time.monotonic) -> None:
        self.library = Library(root or (config_dir() / "vipmud"))
        self.variables = VariableStore(variables_path or (config_dir() / "variables.json"))
        self.runtime = Runtime(self.variables.shared)
        self.errors: Dict[str, List[Tuple[int, str]]] = {}  # erros da última carga, por arquivo
        self.now = now
        self._last_save = now()
        self.sync_permissions()

    def sync_permissions(self) -> None:
        """Atualiza quais arquivos têm permissão para #exec com texto montado na hora."""
        self.runtime.exec_allowed = {f.source for f in self.library.files if f.allow_exec}

    def interpreter(self, host: Host, world: Optional[str], keep: Optional[VarTable] = None) -> Interpreter:
        """Interpretador de uma aba. As variáveis locais de um mundo salvo são guardadas; as de uma aba sem
        mundo salvo só duram enquanto ela estiver aberta (`keep` passa as dela adiante ao recarregar)."""
        table = self.variables.world(world) if world else (keep if keep is not None else VarTable())
        return Interpreter(self.runtime, host, table)

    def load_file(self, interp: Interpreter, f: ScriptFile) -> List[Tuple[int, str]]:
        """Carrega o arquivo no interpretador. Devolve os erros como (linha, mensagem)."""
        try:
            text = self.library.read(f)
        except OSError as e:
            errors = [(0, str(e))]
        else:
            errors = interp.load(text, f.source)
        self.errors[f.source] = errors
        return errors

    def load_for(self, interp: Interpreter, world: Optional[str]) -> List[ScriptFile]:
        """Carrega os arquivos que valem para o mundo. Devolve os que tiveram erro."""
        self.sync_permissions()
        broken = []
        for f in self.library.applicable(world):
            if self.load_file(interp, f):
                broken.append(f)
        return broken

    def load_named(self, interp: Interpreter, world: Optional[str], name: str) -> bool:
        """Carrega o arquivo chamado `name` (#load). False se não existir para este mundo."""
        f = self.library.find(name, world)
        if f is None:
            return False
        self.load_file(interp, f)
        return True

    def unload_named(self, interp: Interpreter, world: Optional[str], name: str) -> bool:
        """Tira o que o arquivo definiu (#unload). False se ele não existir."""
        f = self.library.find(name, world)
        if f is None:
            return False
        interp.unload(f.source)
        return True

    def files_dir(self, world: Optional[str]) -> Path:
        """A pasta de arquivos dos scripts do mundo."""
        return self.library.files_dir(world)

    def save_variables(self, force: bool = False) -> None:
        """Grava as variáveis, se mudaram, sem escrever no disco a toda hora; `force` grava já."""
        tables = [self.variables.shared] + list(self.variables.worlds.values())
        if not any(t.dirty for t in tables):
            return
        if not force and self.now() - self._last_save < SAVE_EVERY:
            return
        self._last_save = self.now()
        try:
            self.variables.save()
        except OSError:
            return
        for t in tables:
            t.dirty = False

    def rename_world(self, old: str, new: str) -> None:
        """Leva os arquivos e as variáveis para o novo nome do mundo."""
        self.library.rename_world(old, new)
        self.variables.rename_world(old, new)
        self.sync_permissions()
